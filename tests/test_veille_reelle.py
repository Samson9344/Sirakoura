"""Veille réelle en local : analyse par règles, PDF, robots.txt, commande « veille »."""

import io
import urllib.error
from datetime import timedelta

import pytest
from django.core.management import CommandError, call_command
from django.test import override_settings
from django.utils import timezone

from apps.catalog.models import AdmissionEvent
from apps.monitoring import extract, services
from apps.monitoring.adapters import fetchers
from apps.monitoring.adapters.fetchers import FakeFetcher
from apps.monitoring.adapters.rules import RuleAnalyzer, find_dates
from apps.monitoring.models import (
    MonitoringJob,
    MonitoringSettings,
    PdfCandidate,
    ProviderUsage,
    SourceWatch,
    UpdateProposal,
)

from .factories import make_opportunity

pytestmark = pytest.mark.django_db
RULES = "apps.monitoring.adapters.rules.RuleAnalyzer"
URL = "https://exemple.test/avis-passerelle"

# Texte synthétique, rédigé comme un avis officiel (établissement fictif).
AVIS = """Avis de concours d'accès en 1ère année du cycle ingénieur 2026-2027
Les candidats doivent être âgés de 24 ans ou moins au 31 décembre 2026.
Préinscription en ligne du 3 au 15 juillet 2026 sur la plateforme de l'école.
Date limite de dépôt des dossiers : le vendredi 17 juillet 2026.
L'épreuve écrite aura lieu le 09/09/2026 à 08h00.
Affichage de la liste des admis : 11 septembre 2026.
Inscription administrative des admis : 2026-09-21.
Diplôme obtenu le 30 juin 2026."""


def _events(text):
    return {
        (e["category"], e["kind"], e["date"])
        for e in RuleAnalyzer().analyse(text, {}).fields.get("events", [])
    }


def test_french_date_formats():
    days = [d.isoformat() for _, d in find_dates("le 1er août 2026, puis 03/08/2026 et 2026-08-04")]
    assert days == ["2026-08-01", "2026-08-03", "2026-08-04"]
    assert [d.isoformat() for _, d in find_dates("du 3 au 15 juillet 2026")] == [
        "2026-07-03",
        "2026-07-15",
    ]
    assert find_dates("le 31/02/2026") == []  # date impossible ignorée


def test_rules_classify_events_with_evidence():
    events = RuleAnalyzer().analyse(AVIS, {}).fields["events"]
    found = {(e["category"], e["kind"], e["date"]) for e in events}
    assert found == {
        ("application", "open", "2026-07-03"),
        ("application", "close", "2026-07-15"),
        ("application", "close", "2026-07-17"),
        ("exam", "other", "2026-09-09"),
        ("results", "other", "2026-09-11"),
        ("enrolment", "other", "2026-09-21"),
    }
    # l'âge et la date d'obtention du diplôme ne sont jamais pris pour des échéances
    assert all("âgés" not in e["evidence"] and "obtenu" not in e["evidence"] for e in events)
    assert all(e["evidence"] in AVIS for e in events)


def test_rules_ignore_dates_without_context_or_far_away():
    assert _events("Rabat, le 12 mars 2026.\nCréée en 1999, l'école, le 05/05/1999.") == set()
    assert _events("Date limite de dépôt : 30 juin 2021") == set()  # avis périmé


@pytest.fixture
def veille():
    config = MonitoringSettings.load()
    config.enabled = True
    config.analyzer_enabled = False  # l'analyse par règles ne dépend pas de l'option DeepSeek
    config.save()
    FakeFetcher.pages = {}
    opp = make_opportunity(acronym="VRL")
    source = opp.sources.get()
    source.url = URL
    source.save()
    watch = SourceWatch.objects.create(
        source=source, is_active=True, frequency_hours=168, next_check_at=timezone.now()
    )
    yield opp, source, watch
    FakeFetcher.pages = {}


def _html(text):
    return (
        "<html><body>" + "".join(f"<p>{line}</p>" for line in text.splitlines()) + "</body></html>"
    )


@override_settings(MONITORING_ANALYZER=RULES)
def test_rules_analyzer_runs_free_and_only_proposes(veille):
    opp, source, _ = veille
    FakeFetcher.pages[URL] = (200, _html(AVIS), "")
    job = services.check_source(source.pk)
    assert job.status == MonitoringJob.Status.VALIDATION
    assert UpdateProposal.objects.filter(kind="event", opportunity=opp).count() == 6
    assert not AdmissionEvent.objects.filter(opportunity=opp).exists()  # rien de publié
    assert not ProviderUsage.objects.exclude(provider="rules").exists()  # aucun fournisseur payant


def _pdf(lines):
    """Petit PDF texte, écrit à la main (une police standard, une ligne par instruction)."""
    ops = ["BT", "/F1 11 Tf", "50 800 Td", "14 TL"]
    for line in lines:
        safe = line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        ops.append(f"({safe}) Tj T*")
    ops.append("ET")
    stream = "\n".join(ops).encode("latin-1")
    objs = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R "
        b"/Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
    ]
    out, offsets = io.BytesIO(), []
    out.write(b"%PDF-1.4\n")
    for i, obj in enumerate(objs, 1):
        offsets.append(out.tell())
        out.write(f"{i} 0 obj\n".encode() + obj + b"\nendobj\n")
    xref = out.tell()
    out.write(f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode())
    for off in offsets:
        out.write(f"{off:010d} 00000 n \n".encode())
    out.write(
        f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF".encode()
    )
    return out.getvalue()


def test_pdf_text_extraction():
    body = _pdf(["Date limite de dépôt des dossiers : 22 juin 2026"])
    assert "22 juin 2026" in extract.pdf_text(body)
    assert extract.pdf_text(b"pas un pdf") == ""


@override_settings(MONITORING_ANALYZER=RULES)
def test_pdf_candidate_is_read_and_proposes(veille):
    opp, source, _ = veille
    pdf_url = "https://exemple.test/docs/avis-concours.pdf"
    pdf = PdfCandidate.objects.create(url=pdf_url, source=source, score=80)
    FakeFetcher.pages[pdf_url] = (200, _pdf(["Date limite de candidature : 22 juin 2026"]), "")
    job = services.analyse_pdf(pdf.pk)
    pdf.refresh_from_db()
    assert job.status == MonitoringJob.Status.VALIDATION and pdf.status == "analysed"
    proposal = UpdateProposal.objects.get(opportunity=opp, kind="event")
    assert proposal.new_value["date"] == "2026-06-22" and "22 juin 2026" in proposal.evidence
    assert services.analyse_pdf(pdf.pk).status == MonitoringJob.Status.NO_CHANGE


def test_pdf_scheduler_respects_switch(veille):
    _, source, _ = veille
    PdfCandidate.objects.create(url="https://exemple.test/a.pdf", source=source, score=80)
    calls = []
    assert services.schedule_pdfs(enqueue=calls.append) == 1
    config = MonitoringSettings.load()
    config.enabled = False
    config.save()
    assert services.schedule_pdfs(enqueue=calls.append) == 0


class _Resp:
    def __init__(self, body):
        self.body = body

    def read(self, *_):
        return self.body

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False


def test_robots_txt_is_respected(monkeypatch):
    fetchers._robots_cache.clear()
    robots = b"User-agent: *\nDisallow: /prive/\n"
    monkeypatch.setattr(fetchers.urllib.request, "urlopen", lambda *a, **k: _Resp(robots))
    assert fetchers.robots_allows("https://ecole.test/concours")
    assert not fetchers.robots_allows("https://ecole.test/prive/avis")
    result = fetchers.HttpFetcher().fetch("https://ecole.test/prive/avis")
    assert result.status == 0 and "robots" in result.error


def test_robots_missing_allows_but_forbidden_denies(monkeypatch):
    fetchers._robots_cache.clear()

    def raise_code(code):
        def opener(request, **_):
            raise urllib.error.HTTPError(request.full_url, code, "x", {}, None)

        return opener

    monkeypatch.setattr(fetchers.urllib.request, "urlopen", raise_code(404))
    assert fetchers.robots_allows("https://a.test/page")
    monkeypatch.setattr(fetchers.urllib.request, "urlopen", raise_code(403))
    assert not fetchers.robots_allows("https://b.test/page")
    fetchers._robots_cache.clear()


def test_command_refuses_when_switched_off():
    with pytest.raises(CommandError, match="éteinte"):
        call_command("veille", stdout=io.StringIO())


@override_settings(MONITORING_ANALYZER=RULES)
def test_command_checks_due_sources_and_pdfs(veille):
    opp, source, watch = veille
    FakeFetcher.pages[URL] = (200, _html(AVIS), "")
    out = io.StringIO()
    call_command("veille", stdout=out)
    text = out.getvalue()
    assert "Lecteur factice" in text and "Terminé" in text
    assert UpdateProposal.objects.filter(opportunity=opp).count() == 6
    watch.refresh_from_db()
    assert watch.next_check_at > timezone.now() + timedelta(days=6)
    out = io.StringIO()
    call_command("veille", stdout=out)  # rien de dû : aucune nouvelle lecture
    assert "rien à vérifier" in out.getvalue()
