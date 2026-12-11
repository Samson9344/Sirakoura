"""Données synthétiques pour les tests (jamais de vraie école)."""

from datetime import date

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
from apps.provenance.models import SourceRecord


def make_opportunity(
    *,
    acronym="TST",
    sector="public",
    city="Ville Test",
    domain="Domaine Test",
    status="published",
    archived=False,
    year=2027,
    pathway="concours",
    levels=(2,),
    diploma="BTS",
    entry=3,
    title=None,
):
    city_obj, _ = City.objects.get_or_create(name=city)
    domain_obj, _ = Domain.objects.get_or_create(name=domain)
    campaign, _ = Campaign.objects.get_or_create(
        year=year, defaults={"label": f"Test {year}", "is_archived": archived}
    )
    inst, _ = Institution.objects.get_or_create(
        slug=f"test-{acronym.lower()}",
        defaults={
            "name": f"Établissement {acronym}",
            "acronym": acronym,
            "city": city_obj,
            "sector": sector,
            "is_demo": True,
        },
    )
    program = Program.objects.create(
        institution=inst, title=f"Formation {acronym}", level=3, domain=domain_obj
    )
    opp = AdmissionOpportunity.objects.create(
        program=program,
        campaign=campaign,
        official_title=title or f"Admission {acronym}",
        pathway=pathway,
        entry_level=entry,
        accepted_levels=list(levels),
        status=status,
    )
    opp.accepted_diplomas.add(Diploma.objects.get_or_create(name=diploma)[0])
    SourceRecord.objects.create(url="https://exemple.test/avis", opportunity=opp)
    return opp


def add_window(opp, opens: date | None, closes: date | None):
    if opens:
        AdmissionEvent.objects.create(
            opportunity=opp, category="application", kind="open", title="Ouverture", start=opens
        )
    if closes:
        AdmissionEvent.objects.create(
            opportunity=opp, category="application", kind="close", title="Clôture", start=closes
        )
