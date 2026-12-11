"""Importe les admissions réelles relevées sur les sites officiels (reference_data).

Tout arrive « en vérification » : rien n'est publié par cette commande. Chaque date et chaque
champ porte sa source et un extrait, au statut « à vérifier ». Une personne de l'équipe confirme
sur la source, puis publie depuis /gestion/.

La commande est idempotente : la relancer met à jour sans créer de doublon.
"""

from datetime import date, timedelta

from django.contrib.contenttypes.models import ContentType
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from django.utils.text import slugify

from apps.catalog.models import (
    AdmissionEvent,
    AdmissionOpportunity,
    Campaign,
    City,
    Diploma,
    Domain,
    Institution,
    Program,
)
from apps.catalog.reference_data import admissions_2026_2027 as data
from apps.monitoring.models import DiscoveryLead, SourceWatch
from apps.provenance.models import FieldProvenance, FieldStatus, SourceRecord

WATCH_EVERY_HOURS = 24 * 7


class Command(BaseCommand):
    help = "Importe les admissions réelles 2026-2027 (sources officielles, statut à vérifier)."

    def handle(self, *args, **options):
        with transaction.atomic():
            counts = self._import()
        self.stdout.write(
            self.style.SUCCESS(
                "Import terminé : {institutions} établissements, {opportunities} opportunités "
                "en vérification, {events} dates à vérifier, {watches} pages surveillées, "
                "{leads} pistes.".format(**counts)
            )
        )

    def _import(self):
        today = timezone.localdate()
        counts = dict.fromkeys(("institutions", "opportunities", "events", "watches", "leads"), 0)
        campaign, _ = Campaign.objects.get_or_create(
            year=data.CAMPAIGN["year"],
            is_demo=False,
            defaults={"label": data.CAMPAIGN["label"]},
        )
        institutions = {}
        for key, name, acronym, city, website in data.INSTITUTIONS:
            inst, _ = Institution.objects.update_or_create(
                slug=key,
                defaults={
                    "name": name,
                    "acronym": acronym,
                    "city": City.objects.get_or_create(name=city)[0],
                    "sector": Institution.Sector.PUBLIC,
                    "website": website,
                    "recognition": Institution.Recognition.NOT_APPLICABLE,
                    "is_demo": False,
                },
            )
            institutions[key] = inst
            counts["institutions"] += 1

        opp_ct = ContentType.objects.get_for_model(AdmissionOpportunity)
        for item in data.OPPORTUNITIES:
            inst = institutions[item["institution"]]
            title, level, domain = item["program"]
            program, _ = Program.objects.get_or_create(
                institution=inst,
                title=title,
                defaults={"level": level, "domain": Domain.objects.get_or_create(name=domain)[0]},
            )
            slug = slugify(f"{inst.slug}-{item['title']}")[:190]
            opp, created = AdmissionOpportunity.objects.get_or_create(
                slug=slug,
                campaign=campaign,
                defaults={"program": program, "official_title": item["title"]},
            )
            if not created and opp.status == AdmissionOpportunity.Status.PUBLISHED:
                # Déjà vérifiée et publiée par l'équipe : on n'y touche plus.
                continue
            opp.program = program
            opp.official_title = item["title"]
            opp.pathway = item["pathway"]
            opp.entry_level = item["entry_level"]
            opp.accepted_levels = item["accepted_levels"]
            opp.conditions = item["conditions"]
            opp.selection_steps = item["selection_steps"]
            opp.documents = item["documents"]
            opp.apply_url = item["apply_url"]
            if item.get("apply_note"):
                opp.conditions = f"{opp.conditions}\n{item['apply_note']}"
            opp.fee_kind = AdmissionOpportunity.FeeKind.UNKNOWN
            opp.status = AdmissionOpportunity.Status.REVIEW
            opp.save()
            opp.accepted_diplomas.set(
                [
                    Diploma.objects.get_or_create(name=d, defaults={"order": 50})[0]
                    for d in item["diplomas"]
                ]
            )
            counts["opportunities"] += 1

            url, source_title, kind = item["source"]
            source, _ = SourceRecord.objects.update_or_create(
                url=url,
                opportunity=opp,
                defaults={
                    "title": source_title,
                    "kind": kind,
                    "is_official": True,
                    "institution": inst,
                },
            )
            self._watch(source)
            counts["watches"] += 1

            for field, excerpt in (
                ("conditions", item["conditions_evidence"]),
                ("accepted_diplomas", item["conditions_evidence"]),
                ("documents", item["documents"]),
                ("selection_steps", item["selection_steps"]),
            ):
                status = FieldStatus.TO_CHECK if excerpt else FieldStatus.NOT_PUBLISHED
                FieldProvenance.objects.update_or_create(
                    content_type=opp_ct,
                    object_id=opp.pk,
                    field_name=field,
                    defaults={
                        "status": status,
                        "source": source,
                        "excerpt": f"Relevé le {data.RETRIEVED_ON} : {excerpt}" if excerpt else "",
                    },
                )
            FieldProvenance.objects.update_or_create(
                content_type=opp_ct,
                object_id=opp.pk,
                field_name="fees",
                defaults={"status": FieldStatus.NOT_PUBLISHED, "source": source, "excerpt": ""},
            )

            opp.events.all().delete()
            for category, kind_, label, start, end, excerpt in item["events"]:
                day = date.fromisoformat(start)
                last = date.fromisoformat(end) if end else None
                AdmissionEvent.objects.create(
                    opportunity=opp,
                    category=category,
                    kind=kind_,
                    title=label,
                    start=day,
                    end=last,
                    validation=AdmissionEvent.Validation.TO_CHECK,
                    source=source,
                    details=f"Extrait de l'avis : « {excerpt} »",
                    is_expired=(last or day) < today,
                )
                counts["events"] += 1

        for key, url, title in data.WATCH_ONLY:
            source = SourceRecord.objects.filter(url=url, opportunity__isnull=True).first()
            if source is None:
                source = SourceRecord.objects.create(
                    url=url, title=title, kind=SourceRecord.Kind.PAGE, is_official=True
                )
            source.institution = institutions[key]
            source.title = title
            source.save()
            self._watch(source)
            counts["watches"] += 1

        for url, title, snippet in data.LEADS:
            DiscoveryLead.objects.update_or_create(
                url=url,
                defaults={
                    "title": title,
                    "snippet": snippet
                    or "Piste issue d'un site agrégateur : à confirmer sur "
                    "le site officiel de l'établissement.",
                    "query": "Relevé manuel du " + data.RETRIEVED_ON,
                },
            )
            counts["leads"] += 1
        return counts

    def _watch(self, source):
        SourceWatch.objects.get_or_create(
            source=source,
            defaults={
                "is_active": True,
                "frequency_hours": WATCH_EVERY_HOURS,
                "priority": 3,
                "next_check_at": timezone.now() + timedelta(hours=1),
            },
        )
