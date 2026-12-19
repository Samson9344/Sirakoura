"""Jeu de démonstration FICTIF.

Les établissements, formations, dates et frais créés ici sont inventés pour montrer l'interface.
Ils portent tous la mention « fictif » et le drapeau is_demo, et ne doivent jamais être publiés
en production. Les référentiels (diplômes, villes, domaines) sont des libellés génériques.
"""

from datetime import timedelta

from django.conf import settings
from django.contrib.contenttypes.models import ContentType
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from apps.catalog.models import (
    AdmissionEvent,
    AdmissionOpportunity,
    Campaign,
    City,
    Diploma,
    Domain,
    Institution,
    PathwayType,
    Program,
    Specialty,
)
from apps.provenance.models import FieldProvenance, FieldStatus, SourceRecord

DOMAINS = ["Ingénierie", "Gestion et commerce", "Informatique", "Santé", "Arts et design"]
DIPLOMAS = ["BTS", "DUT", "DEUG", "DEUST", "DTS", "Licence", "Licence professionnelle", "Master"]
CITIES = ["Casablanca", "Rabat", "Marrakech", "Fès", "Tanger", "Agadir", "Oujda", "Kénitra"]
SPECIALTIES = {
    "Ingénierie": ["Génie civil", "Génie électrique", "Génie mécanique"],
    "Gestion et commerce": ["Finance", "Marketing", "Logistique"],
    "Informatique": ["Développement logiciel", "Réseaux et systèmes", "Science des données"],
    "Santé": ["Soins infirmiers"],
    "Arts et design": ["Design graphique"],
}

# (sigle, nom, ville, secteur, domaine, formation, niveau délivré, spécialité)
INSTITUTIONS = [
    (
        "EFI",
        "École Fictive d'Ingénieurs",
        "Casablanca",
        "public",
        "Ingénierie",
        "Cycle ingénieur en génie civil",
        5,
        "Génie civil",
    ),
    (
        "IDG",
        "Institut de Démonstration en Gestion",
        "Rabat",
        "private",
        "Gestion et commerce",
        "Master en finance d'entreprise",
        5,
        "Finance",
    ),
    (
        "ESN",
        "École Supérieure du Numérique (fictive)",
        "Marrakech",
        "private",
        "Informatique",
        "Licence en développement logiciel",
        3,
        "Développement logiciel",
    ),
    (
        "FDT",
        "Faculté de Démonstration des Techniques",
        "Fès",
        "public",
        "Informatique",
        "Licence en réseaux et systèmes",
        3,
        "Réseaux et systèmes",
    ),
    (
        "ISE",
        "Institut Supérieur d'Exemple",
        "Tanger",
        "public",
        "Gestion et commerce",
        "Licence professionnelle en logistique",
        3,
        "Logistique",
    ),
    (
        "EAD",
        "École d'Arts et Design Fictive",
        "Agadir",
        "private",
        "Arts et design",
        "Bachelor en design graphique",
        3,
        "Design graphique",
    ),
]


class Command(BaseCommand):
    help = "Charge un jeu de démonstration FICTIF (refusé hors mode démonstration)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--reset",
            action="store_true",
            help="Supprime d'abord les données de démonstration existantes.",
        )

    def handle(self, *args, reset, **options):
        if not settings.DEMO_MODE:
            raise CommandError("Activez SIRAKOURA_DEMO_MODE=true : les données sont fictives.")
        with transaction.atomic():
            if reset:
                Institution.objects.filter(is_demo=True).delete()
            if Institution.objects.filter(is_demo=True).exists():
                raise CommandError("Des données de démonstration existent déjà (--reset).")
            self._load()
        self.stdout.write(self.style.SUCCESS("Jeu de démonstration fictif chargé."))

    def _load(self):
        today = timezone.localdate()
        domains = {n: Domain.objects.get_or_create(name=n)[0] for n in DOMAINS}
        diplomas = {
            n: Diploma.objects.get_or_create(name=n, defaults={"order": i})[0]
            for i, n in enumerate(DIPLOMAS)
        }
        cities = {n: City.objects.get_or_create(name=n)[0] for n in CITIES}
        specialties = {}
        for domain, names in SPECIALTIES.items():
            for n in names:
                specialties[n] = Specialty.objects.get_or_create(
                    name=n, defaults={"domain": domains[domain]}
                )[0]
        current, _ = Campaign.objects.get_or_create(
            year=today.year + (1 if today.month >= 9 else 0),
            is_demo=True,
            defaults={"label": f"Campagne {today.year}-{today.year + 1} (démo)"},
        )
        past, _ = Campaign.objects.get_or_create(
            year=current.year - 1,
            is_demo=True,
            defaults={
                "label": f"Campagne {current.year - 2}-{current.year - 1} (démo)",
                "is_archived": True,
            },
        )
        pathways = [
            PathwayType.CONCOURS,
            PathwayType.DOSSIER,
            PathwayType.PASSERELLE,
            PathwayType.TITRE,
            PathwayType.DIRECTE,
            PathwayType.TRANSFERT,
        ]
        offsets = [-20, -5, 8, 15, 30, -45]
        prov_ct = ContentType.objects.get_for_model(AdmissionOpportunity)
        now = timezone.now()

        for i, (acr, name, city, sector, domain, title, level, spec) in enumerate(INSTITUTIONS):
            inst = Institution.objects.create(
                name=name,
                acronym=acr,
                slug=f"demo-{acr.lower()}",
                city=cities[city],
                sector=sector,
                website="https://exemple.test/",
                is_demo=True,
                recognition=(
                    Institution.Recognition.NOT_APPLICABLE
                    if sector == "public"
                    else Institution.Recognition.UNKNOWN
                ),
            )
            program = Program.objects.create(
                institution=inst,
                title=title,
                level=level,
                domain=domains[domain],
                specialty=specialties[spec],
            )
            for campaign, shift in ((current, 0), (past, -365)):
                is_past = campaign.is_archived
                entry = 4 if title.startswith("Master") else 3
                opp = AdmissionOpportunity.objects.create(
                    program=program,
                    campaign=campaign,
                    official_title=f"{pathways[i].label} — {title} (fictif)",
                    pathway=pathways[i],
                    entry_level=entry,
                    accepted_levels=[entry - 1],
                    conditions="Exemple fictif : diplôme de niveau Bac+2 validé, dossier "
                    "académique complet.",
                    selection_steps="Étude du dossier puis entretien (exemple fictif).",
                    fee_kind=AdmissionOpportunity.FeeKind.AMOUNT
                    if sector == "private"
                    else AdmissionOpportunity.FeeKind.UNKNOWN,
                    fee_amount=500 if sector == "private" else None,
                    fee_note="Frais de dossier (montant fictif)" if sector == "private" else "",
                    documents="Relevés de notes, copie du diplôme, CV (exemple fictif).",
                    apply_url="https://exemple.test/candidature",
                    status=(
                        AdmissionOpportunity.Status.EXPIRED
                        if is_past
                        else AdmissionOpportunity.Status.PUBLISHED
                    ),
                    published_at=now,
                    last_verified_at=now,
                )
                opp.accepted_diplomas.set(
                    [diplomas["BTS"], diplomas["DUT"]] if entry == 3 else [diplomas["Licence"]]
                )
                opp.accepted_specialties.set([specialties[spec]])
                source = SourceRecord.objects.create(
                    url=f"https://exemple.test/{acr.lower()}/avis",
                    opportunity=opp,
                    title=f"Avis fictif de {acr}",
                    kind=SourceRecord.Kind.NOTICE,
                )
                FieldProvenance.objects.create(
                    content_type=prov_ct,
                    object_id=opp.pk,
                    field_name="conditions",
                    status=FieldStatus.VERIFIED,
                    source=source,
                    excerpt="Texte d'exemple fictif.",
                    verified_at=now,
                )
                FieldProvenance.objects.create(
                    content_type=prov_ct,
                    object_id=opp.pk,
                    field_name="documents",
                    status=FieldStatus.TO_CHECK,
                )
                if sector == "public":
                    FieldProvenance.objects.create(
                        content_type=prov_ct,
                        object_id=opp.pk,
                        field_name="fees",
                        status=FieldStatus.NOT_PUBLISHED,
                    )
                base = today + timedelta(days=offsets[i] + shift)
                plan = [
                    (
                        AdmissionEvent.Category.APPLICATION,
                        AdmissionEvent.Kind.OPEN,
                        "Ouverture des candidatures",
                        0,
                    ),
                    (
                        AdmissionEvent.Category.APPLICATION,
                        AdmissionEvent.Kind.CLOSE,
                        "Date limite de dépôt",
                        21,
                    ),
                    (
                        AdmissionEvent.Category.EXAM,
                        AdmissionEvent.Kind.OTHER,
                        "Épreuves écrites",
                        32,
                    ),
                    (
                        AdmissionEvent.Category.RESULTS,
                        AdmissionEvent.Kind.OTHER,
                        "Résultats d'admissibilité",
                        45,
                    ),
                    (
                        AdmissionEvent.Category.ENROLMENT,
                        AdmissionEvent.Kind.OTHER,
                        "Inscription administrative",
                        55,
                    ),
                ]
                for category, kind, label, delta in plan:
                    day = base + timedelta(days=delta)
                    AdmissionEvent.objects.create(
                        opportunity=opp,
                        category=category,
                        kind=kind,
                        title=label,
                        start=day,
                        validation=AdmissionEvent.Validation.VERIFIED,
                        source=source,
                        details="Date fictive de démonstration.",
                        is_expired=day < today,
                    )
