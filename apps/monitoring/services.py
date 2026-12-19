"""Pipeline de veille. Appelé uniquement par les workers, jamais dans une requête web."""

import logging
from datetime import date, timedelta

from django.db import transaction
from django.db.models import F
from django.utils import timezone

from apps.catalog.models import AdmissionEvent
from apps.catalog.rules import CRITICAL_FIELDS
from apps.provenance.models import SourceRecord

from . import extract
from .adapters import ProviderDisabled, get_analyzer, get_fetcher, get_search
from .models import (
    DiscoveryLead,
    DiscoveryQueryGroup,
    FetchSnapshot,
    MonitoringJob,
    MonitoringSettings,
    PdfCandidate,
    ProviderUsage,
    SourceWatch,
    UpdateProposal,
)

logger = logging.getLogger(__name__)
S = MonitoringJob.Status


# ---------------------------------------------------------------- Ordonnanceur


def due_sources(now=None, limit=None):
    """Sources actives, avec fréquence, échéance atteinte, hors refroidissement, par priorité."""
    now = now or timezone.now()
    qs = (
        SourceWatch.objects.filter(
            is_active=True, frequency_hours__isnull=False, next_check_at__lte=now
        )
        .exclude(cooldown_until__gt=now)
        .order_by("priority", "next_check_at")
    )
    return list(qs[:limit] if limit else qs)


def schedule(now=None, enqueue=None) -> int:
    """Choisit les sources dues et les confie aux workers. Ne fait rien si la veille est éteinte."""
    config = MonitoringSettings.load()
    if not config.enabled:
        return 0
    enqueue = enqueue or _enqueue_check
    count = 0
    for watch in due_sources(now, config.max_checks_per_run):
        enqueue(watch.source_id, "schedule")
        count += 1
    return count


def schedule_pdfs(enqueue=None) -> int:
    """Confie aux workers les PDF candidats pas encore lus (même plafond que les pages)."""
    config = MonitoringSettings.load()
    if not config.enabled:
        return 0
    enqueue = enqueue or _enqueue_pdf
    pdfs = PdfCandidate.objects.filter(status=PdfCandidate.Status.CANDIDATE)
    count = 0
    for pdf in pdfs[: config.max_checks_per_run]:
        enqueue(pdf.pk)
        count += 1
    return count


def _enqueue_pdf(pdf_id):
    from .tasks import analyse_pdf

    analyse_pdf.configure(queueing_lock=f"pdf-{pdf_id}").defer(pdf_id=pdf_id)


def _enqueue_check(source_id, trigger):
    from .tasks import check_source

    # Le verrou de file empêche deux vérifications simultanées d'une même source.
    check_source.configure(queueing_lock=f"source-{source_id}").defer(
        source_id=source_id, trigger=trigger
    )


# ---------------------------------------------------------------- Vérification d'une source


def _finish(job, status, message="", **fields):
    job.status = status
    job.message = message[:300]
    job.finished_at = timezone.now()
    for key, value in fields.items():
        setattr(job, key, value)
    job.save()
    return job


def _record_failure(watch, config, now):
    watch.consecutive_failures += 1
    backoff = timedelta(hours=min(2**watch.consecutive_failures, 48))
    if watch.frequency_hours:
        backoff = min(backoff, timedelta(hours=watch.frequency_hours))
    watch.next_check_at = now + backoff
    if watch.consecutive_failures >= config.failure_cooldown_after:
        watch.cooldown_until = now + timedelta(hours=config.cooldown_hours)


def check_source(source_id: int, trigger="schedule", now=None) -> MonitoringJob:
    now = now or timezone.now()
    config = MonitoringSettings.load()
    source = SourceRecord.objects.get(pk=source_id)
    job = MonitoringJob.objects.create(
        kind=MonitoringJob.Kind.CHECK, source=source, trigger=trigger, started_at=now, attempts=1
    )
    if not config.enabled:
        return _finish(job, S.DEFERRED, "Veille globalement suspendue.")
    with transaction.atomic():
        watch = (
            SourceWatch.objects.select_for_update(skip_locked=True).filter(source=source).first()
        )
        if watch is None:
            exists = SourceWatch.objects.filter(source=source).exists()
            return _finish(
                job,
                S.DEFERRED,
                "Source déjà en cours de traitement."
                if exists
                else "Aucune configuration de surveillance.",
            )
        if watch.in_cooldown and trigger != "manual":
            return _finish(job, S.DEFERRED, "Source en refroidissement après des échecs.")
        job.status = S.RUNNING
        job.save(update_fields=["status"])
        result = get_fetcher().fetch(source.url, watch.etag, watch.last_modified)
        watch.last_checked_at = now
        watch.last_http_status = result.status or None
        source.last_checked_at = now
        source.save(update_fields=["last_checked_at"])

        if result.status == 304:
            watch.consecutive_failures = 0
            watch.schedule_next(now)
            watch.last_result = S.NO_CHANGE
            watch.save()
            return _finish(job, S.NO_CHANGE, "Réponse 304 : inchangée.", http_status=304)
        if result.error or result.status >= 400 or result.status == 0:
            _record_failure(watch, config, now)
            watch.last_result = S.FAILED
            watch.save()
            return _finish(
                job,
                S.FAILED,
                result.error or f"HTTP {result.status}",
                http_status=result.status or None,
            )

        watch.consecutive_failures = 0
        watch.cooldown_until = None
        watch.etag, watch.last_modified = result.etag[:300], result.last_modified[:100]
        is_pdf = "pdf" in result.content_type.lower()
        if is_pdf:
            text, links = extract.normalise(extract.pdf_text(result.body)), []
        else:
            raw, links = extract.parse_html(result.body)
            text = extract.normalise(raw)
        digest = (
            extract.fingerprint(text)
            if text
            else extract.fingerprint(result.body.decode("latin-1"))
        )
        job.bytes_received, job.http_status, job.content_hash = (
            len(result.body),
            result.status,
            digest,
        )
        watch.schedule_next(now)
        if digest == watch.content_hash:
            watch.last_result = S.NO_CHANGE
            watch.save()
            return _finish(job, S.NO_CHANGE, "Contenu identique après normalisation.")

        first_seen = not watch.content_hash
        watch.content_hash = digest
        FetchSnapshot.objects.create(
            source=source,
            http_status=result.status,
            etag=watch.etag,
            last_modified=watch.last_modified,
            content_hash=digest,
            size=len(result.body),
            text=text[:200_000],
        )
        score, reasons = extract.relevance_score(text)
        job.relevance_score = score
        _register_pdfs(source, links, score)
        if score < config.page_relevance_threshold:
            watch.last_result = S.FILTERED
            watch.save()
            return _finish(job, S.FILTERED, f"Changement peu pertinent (score {score}).")

        created = _analyse(job, source, text, config)
        if not created and not first_seen:
            UpdateProposal.objects.create(
                kind=UpdateProposal.Kind.PAGE_CHANGED,
                source=source,
                opportunity=source.opportunity,
                job=job,
                is_critical=False,
                summary=f"Page modifiée (score {score}) : à relire",
                evidence=text[:1500],
            )
            created = 1
        watch.last_result = S.VALIDATION if created else S.DONE
        watch.save()
        return _finish(
            job,
            S.VALIDATION if created else S.DONE,
            f"Score {score} ({', '.join(reasons[:5])}) ; {created} proposition(s).",
        )


def _register_pdfs(source, links, page_score):
    config = MonitoringSettings.load()
    for url, (score, reasons, context) in extract.pdf_candidates(
        source.url, links, page_score
    ).items():
        status = (
            PdfCandidate.Status.CANDIDATE
            if score >= config.pdf_relevance_threshold
            else PdfCandidate.Status.BELOW
        )
        # Déduplication par URL normalisée : un PDF déjà connu n'est pas recréé.
        PdfCandidate.objects.get_or_create(
            url=url,
            defaults={
                "source": source,
                "score": score,
                "reasons": reasons,
                "context": context,
                "status": status,
            },
        )


def analyse_pdf(pdf_id: int, now=None) -> MonitoringJob:
    """Télécharge un PDF candidat, en extrait le texte et prépare des propositions."""
    now = now or timezone.now()
    config = MonitoringSettings.load()
    pdf = PdfCandidate.objects.select_related("source").get(pk=pdf_id)
    job = MonitoringJob.objects.create(
        kind=MonitoringJob.Kind.CHECK, source=pdf.source, trigger="pdf", started_at=now, attempts=1
    )
    if not config.enabled:
        return _finish(job, S.DEFERRED, "Veille globalement suspendue.")
    result = get_fetcher().fetch(pdf.url)
    if result.error or result.status >= 400 or result.status == 0:
        return _finish(job, S.FAILED, result.error or f"HTTP {result.status}")
    text = extract.normalise(extract.pdf_text(result.body))
    digest = extract.fingerprint(text or result.body.decode("latin-1"))
    job.bytes_received, job.http_status, job.content_hash = len(result.body), result.status, digest
    unchanged = digest == pdf.content_hash
    pdf.content_hash, pdf.size, pdf.status = digest, len(result.body), PdfCandidate.Status.ANALYSED
    pdf.save(update_fields=["content_hash", "size", "status"])
    if unchanged:
        return _finish(job, S.NO_CHANGE, "PDF identique à la dernière lecture.")
    if not text:
        return _finish(job, S.DONE, "PDF sans texte lisible (scanné ?) : à lire à la main.")
    created = _analyse(job, pdf.source, text, config)
    return _finish(job, S.VALIDATION if created else S.DONE, f"PDF lu ; {created} proposition(s).")


# ---------------------------------------------------------------- Analyse et propositions


def _quota_available(config) -> bool:
    analyzer = get_analyzer()
    if getattr(analyzer, "local", False):
        return True  # analyse par règles : locale et gratuite, toujours permise
    if not config.analyzer_enabled:
        return False
    if getattr(analyzer, "name", "") == "fake":
        return True
    usage = ProviderUsage.objects.filter(provider=analyzer.name, day=timezone.localdate()).first()
    return (usage.calls if usage else 0) < config.analyzer_daily_call_limit


def _analyse(job, source, text, config) -> int:
    if not _quota_available(config):
        return 0
    analyzer = get_analyzer()
    try:
        result = analyzer.analyse(text, {"url": source.url, "title": source.title})
    except ProviderDisabled as exc:
        job.message = str(exc)
        return 0
    job.analyzer_called = True
    usage, _ = ProviderUsage.objects.get_or_create(provider=analyzer.name, day=timezone.localdate())
    ProviderUsage.objects.filter(pk=usage.pk).update(
        calls=F("calls") + 1,
        tokens_in=F("tokens_in") + result.tokens_in,
        tokens_out=F("tokens_out") + result.tokens_out,
    )
    return compare_and_propose(job, source, result.fields)


def _parse_date(value):
    try:
        return date.fromisoformat(str(value))
    except (TypeError, ValueError):
        return None


def compare_and_propose(job, source, fields: dict) -> int:
    """Compare l'extraction au catalogue. Rien n'est modifié : on prépare des propositions."""
    opp = source.opportunity
    created = 0
    if opp is None:
        if fields:
            UpdateProposal.objects.create(
                kind=UpdateProposal.Kind.NEW_OPPORTUNITY,
                source=source,
                job=job,
                new_value=fields,
                summary=f"Opportunité possible détectée sur {source}",
                evidence=str(fields)[:1500],
            )
            return 1
        return 0
    for event in fields.get("events") or []:
        day = _parse_date(event.get("date"))
        if day is None or not event.get("evidence"):
            continue  # une date sans preuve claire n'est pas proposée
        current = AdmissionEvent.objects.filter(
            opportunity=opp, category=event.get("category"), kind=event.get("kind", "other")
        ).first()
        if current and current.start == day:
            continue  # déjà connue : pas de doublon
        others = UpdateProposal.objects.filter(
            opportunity=opp,
            kind=UpdateProposal.Kind.EVENT,
            status="pending",
            field_name=f"{event.get('category')}:{event.get('kind', 'other')}",
        ).exclude(new_value__date=day.isoformat())
        conflict = others.exists()
        if conflict:
            others.update(has_conflict=True)
        UpdateProposal.objects.create(
            kind=UpdateProposal.Kind.EVENT,
            opportunity=opp,
            source=source,
            job=job,
            field_name=f"{event.get('category')}:{event.get('kind', 'other')}",
            old_value={"date": current.start.isoformat(), "id": current.pk} if current else None,
            new_value={
                "date": day.isoformat(),
                "title": event.get("title", "")[:200],
                "category": event.get("category"),
                "kind": event.get("kind", "other"),
            },
            is_critical=True,
            evidence=event["evidence"][:1500],
            has_conflict=conflict,
            summary=f"{event.get('title', 'Date')} : {day:%d/%m/%Y}",
        )
        created += 1
    for name, payload in fields.items():
        if name == "events" or not isinstance(payload, dict) or payload.get("value") is None:
            continue
        if not payload.get("evidence"):
            continue
        UpdateProposal.objects.create(
            kind=UpdateProposal.Kind.FIELD,
            opportunity=opp,
            source=source,
            job=job,
            field_name=name,
            new_value=payload.get("value"),
            is_critical=name in CRITICAL_FIELDS or name in {"fees", "specialties"},
            evidence=payload["evidence"][:1500],
            evidence_location=payload.get("location", "")[:60],
            summary=f"{name} : nouvelle valeur proposée",
        )
        created += 1
    return created


@transaction.atomic
def accept_proposal(proposal, user, corrected_value=None, note=""):
    """Validation humaine : met à jour le catalogue et synchronise le calendrier."""
    value = corrected_value if corrected_value is not None else proposal.new_value
    if proposal.kind == UpdateProposal.Kind.EVENT:
        category, kind = proposal.field_name.split(":", 1)
        day = date.fromisoformat(value["date"])
        event = None
        if proposal.old_value and proposal.old_value.get("id"):
            event = AdmissionEvent.objects.filter(pk=proposal.old_value["id"]).first()
        if event is None:
            event = AdmissionEvent(
                opportunity=proposal.opportunity,
                category=category,
                kind=kind,
                title=value.get("title") or "Échéance",
            )
        event.start = day
        event.validation = AdmissionEvent.Validation.VERIFIED
        event.source = proposal.source
        event.is_expired = False
        event.save()
    proposal.status = (
        UpdateProposal.Status.CORRECTED
        if corrected_value is not None
        else UpdateProposal.Status.ACCEPTED
    )
    proposal.decided_by, proposal.decided_at, proposal.decision_note = user, timezone.now(), note
    proposal.save()
    return proposal


def reject_proposal(proposal, user, note=""):
    proposal.status = UpdateProposal.Status.REJECTED
    proposal.decided_by, proposal.decided_at, proposal.decision_note = user, timezone.now(), note
    proposal.save()
    return proposal


# ---------------------------------------------------------------- Découverte


def run_discovery(group_id: int, now=None) -> MonitoringJob:
    now = now or timezone.now()
    config = MonitoringSettings.load()
    group = DiscoveryQueryGroup.objects.get(pk=group_id)
    job = MonitoringJob.objects.create(
        kind=MonitoringJob.Kind.DISCOVERY, started_at=now, trigger="schedule", attempts=1
    )
    if not (config.enabled and config.discovery_enabled and group.is_active):
        return _finish(job, S.DEFERRED, "Découverte désactivée.")
    search = get_search()
    usage, _ = ProviderUsage.objects.get_or_create(
        provider=f"search:{search.name}", day=timezone.localdate()
    )
    found = 0
    try:
        for query in group.query_list():
            if search.name != "fake" and usage.calls >= config.search_daily_call_limit:
                break
            hits = search.search(query, group.max_results)
            usage.calls += 1
            for hit in hits:
                _, created = DiscoveryLead.objects.get_or_create(
                    url=hit.url,
                    defaults={
                        "group": group,
                        "title": hit.title[:300],
                        "snippet": hit.snippet,
                        "query": query[:300],
                    },
                )
                found += int(created)
    except ProviderDisabled as exc:
        usage.save()
        return _finish(job, S.DEFERRED, str(exc))
    usage.save()
    group.last_run_at = now
    group.next_run_at = now + timedelta(days=group.frequency_days) if group.frequency_days else None
    group.save(update_fields=["last_run_at", "next_run_at"])
    return _finish(job, S.DONE if found else S.NO_CHANGE, f"{found} nouvelle(s) piste(s).")
