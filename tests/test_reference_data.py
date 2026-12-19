"""Import des admissions réelles : sourcées, à vérifier, jamais publiées automatiquement."""

from io import StringIO
from urllib.parse import urlsplit

import pytest
from django.core.management import call_command

from apps.catalog.models import AdmissionEvent, AdmissionOpportunity, Campaign
from apps.catalog.reference_data import admissions_2026_2027 as data
from apps.monitoring.models import DiscoveryLead, SourceWatch
from apps.provenance.models import FieldProvenance, SourceRecord

pytestmark = pytest.mark.django_db
AGGREGATORS = ("orientation-chabab", "wadifapublic", "9rayti", "dreamjob", "tawjihnet")


def _import():
    call_command("import_reference_data", stdout=StringIO())


def test_aggregators_are_never_sources():
    official = [w for *_, w in data.INSTITUTIONS]
    official += [o["source"][0] for o in data.OPPORTUNITIES]
    official += [url for _, url, _ in data.WATCH_ONLY]
    for url in official:
        assert urlsplit(url).scheme == "https"
        assert not any(name in url for name in AGGREGATORS), url
    assert all(any(name in url for name in AGGREGATORS) for url, *_ in data.LEADS)


def test_every_date_quotes_its_notice():
    for item in data.OPPORTUNITIES:
        for *_, start, end, excerpt in item["events"]:
            assert excerpt.strip(), (item["title"], start)
            assert end is None or end >= start


def test_import_creates_reviewable_records_only():
    _import()
    opps = AdmissionOpportunity.objects.filter(campaign__is_demo=False)
    assert opps.count() == len(data.OPPORTUNITIES)
    assert not opps.exclude(status=AdmissionOpportunity.Status.REVIEW).exists()
    events = AdmissionEvent.objects.filter(opportunity__in=opps)
    assert events.exists()
    assert not events.exclude(validation=AdmissionEvent.Validation.TO_CHECK).exists()
    assert not events.filter(source__isnull=True).exists()
    assert not FieldProvenance.objects.filter(status="verified").exists()
    for opp in opps:
        assert opp.sources.filter(is_official=True).exists()
        assert not opp.is_demo


def test_import_is_idempotent_and_respects_published_work():
    _import()
    first = (
        AdmissionOpportunity.objects.count(),
        AdmissionEvent.objects.count(),
        SourceRecord.objects.count(),
        SourceWatch.objects.count(),
        DiscoveryLead.objects.count(),
    )
    opp = AdmissionOpportunity.objects.filter(campaign__is_demo=False).first()
    opp.status = AdmissionOpportunity.Status.PUBLISHED
    opp.conditions = "Corrigé par l'équipe"
    opp.save()
    _import()
    assert first == (
        AdmissionOpportunity.objects.count(),
        AdmissionEvent.objects.count(),
        SourceRecord.objects.count(),
        SourceWatch.objects.count(),
        DiscoveryLead.objects.count(),
    )
    opp.refresh_from_db()
    assert opp.status == "published" and opp.conditions == "Corrigé par l'équipe"


def test_real_and_demo_campaigns_can_share_a_year():
    Campaign.objects.create(year=data.CAMPAIGN["year"], label="Campagne démo", is_demo=True)
    _import()
    assert Campaign.objects.filter(year=data.CAMPAIGN["year"]).count() == 2


def test_imported_data_is_not_public_before_review(client):
    _import()
    opp = AdmissionOpportunity.objects.filter(campaign__is_demo=False).first()
    assert client.get(opp.get_absolute_url()).status_code == 404
