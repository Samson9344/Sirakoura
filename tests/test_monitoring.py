from datetime import date, timedelta

import pytest
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone

from apps.catalog.models import AdmissionEvent
from apps.monitoring import extract, services
from apps.monitoring.adapters import ProviderDisabled
from apps.monitoring.adapters.analyzers import DeepSeekAnalyzer
from apps.monitoring.adapters.fetchers import FakeFetcher, HttpFetcher
from apps.monitoring.models import (
    DiscoveryLead,
    DiscoveryQueryGroup,
    MonitoringJob,
    MonitoringSettings,
    PdfCandidate,
    SourceWatch,
    UpdateProposal,
)

from .factories import make_opportunity

pytestmark = pytest.mark.django_db
URL = "https://exemple.test/avis"
PAGE = """<html><head><script>var t=1</script></head><body><nav>Menu</nav>
<h1>Avis de concours d'admission 2027</h1>
<p>Candidature ouverte aux titulaires Bac+2 (DUT, BTS).</p>
<p>DATE_LIMITE: 2027-06-30</p><a href="/docs/avis-concours-2027.pdf">Avis officiel</a>
<a href="/docs/menu-cantine.pdf">Menu</a><footer>© 2026 Exemple</footer></body></html>"""


@pytest.fixture(autouse=True)
def fake_pages():
    FakeFetcher.pages = {}
    yield FakeFetcher.pages
    FakeFetcher.pages = {}


@pytest.fixture
def setup():
    config = MonitoringSettings.load()
    config.enabled = True
    config.analyzer_enabled = True
    config.save()
    opp = make_opportunity(acronym="VEI")
    source = opp.sources.get()
    watch = SourceWatch.objects.create(
        source=source,
        is_active=True,
        frequency_hours=24,
        next_check_at=timezone.now() - timedelta(minutes=1),
    )
    return opp, source, watch


def test_normalisation_ignores_cosmetic_changes():
    a = extract.normalise(extract.parse_html(b"<p>Concours</p><footer>(c) 1</footer>")[0])
    b = extract.normalise(
        extract.parse_html(b"<p>Concours</p><footer>autre pied</footer><p>Mis a jour : 12:30</p>")[
            0
        ]
    )
    assert extract.fingerprint(a) == extract.fingerprint(
        extract.normalise(extract.parse_html(b"<p>Concours</p>")[0])
    )
    assert "12:30" not in b


def test_scheduler_does_nothing_when_suspended(setup):
    config = MonitoringSettings.load()
    config.enabled = False
    config.save()
    calls = []
    assert services.schedule(enqueue=lambda *a: calls.append(a)) == 0 and calls == []


def test_scheduler_respects_frequency_activation_and_cooldown(setup):
    _, source, watch = setup
    calls = []
    assert services.schedule(enqueue=lambda sid, trig: calls.append(sid)) == 1
    watch.cooldown_until = timezone.now() + timedelta(hours=1)
    watch.save()
    assert services.schedule(enqueue=lambda sid, trig: calls.append(sid)) == 0
    watch.cooldown_until = None
    watch.frequency_hours = None  # sans fréquence : vérification manuelle seulement
    watch.save()
    assert services.schedule(enqueue=lambda sid, trig: calls.append(sid)) == 0


def test_check_creates_event_proposal_without_touching_calendar(setup, fake_pages):
    opp, source, watch = setup
    fake_pages[URL] = (200, PAGE, '"v1"')
    job = services.check_source(source.pk)
    assert job.status == MonitoringJob.Status.VALIDATION and job.analyzer_called
    proposal = UpdateProposal.objects.get(kind="event")
    assert proposal.new_value["date"] == "2027-06-30" and proposal.is_critical
    assert "DATE_LIMITE" in proposal.evidence
    assert not AdmissionEvent.objects.filter(opportunity=opp).exists()  # rien de publié
    watch.refresh_from_db()
    assert watch.etag == '"v1"' and watch.next_check_at > timezone.now()


def test_only_plausible_pdfs_become_candidates(setup, fake_pages):
    _, source, _ = setup
    fake_pages[URL] = (200, PAGE, "")
    services.check_source(source.pk)
    good = PdfCandidate.objects.get(url__endswith="avis-concours-2027.pdf")
    other = PdfCandidate.objects.get(url__endswith="menu-cantine.pdf")
    assert good.status == "candidate" and good.score > other.score
    assert other.status == "below"


def test_304_and_identical_content_skip_analysis(setup, fake_pages):
    _, source, _ = setup
    fake_pages[URL] = (200, PAGE, '"v1"')
    services.check_source(source.pk)
    assert services.check_source(source.pk).status == "no_change"  # ETag identique → 304
    fake_pages[URL] = (200, PAGE.replace("Menu</nav>", "Autre menu</nav>"), '"v2"')
    job = services.check_source(source.pk)
    assert job.status == "no_change" and not job.analyzer_called
    assert UpdateProposal.objects.count() == 1


def test_known_date_creates_no_duplicate(setup, fake_pages):
    opp, source, _ = setup
    AdmissionEvent.objects.create(
        opportunity=opp,
        category="application",
        kind="close",
        title="Limite",
        start=date(2027, 6, 30),
    )
    fake_pages[URL] = (200, PAGE, "")
    services.check_source(source.pk)
    assert not UpdateProposal.objects.filter(kind="event").exists()


def test_irrelevant_change_is_filtered(setup, fake_pages):
    _, source, _ = setup
    fake_pages[URL] = (200, "<p>Bienvenue sur notre site.</p>", "")
    assert services.check_source(source.pk).status == "filtered"


def test_failures_back_off_then_cool_down(setup, fake_pages):
    _, source, watch = setup
    for _ in range(3):
        assert services.check_source(source.pk).status == "failed"  # 404 factice
    watch.refresh_from_db()
    assert watch.consecutive_failures == 3 and watch.in_cooldown
    assert services.check_source(source.pk).status == "deferred"


def test_conflicting_proposals_are_flagged(setup, fake_pages):
    _, source, _ = setup
    fake_pages[URL] = (200, PAGE, "")
    services.check_source(source.pk)
    fake_pages[URL] = (200, PAGE.replace("2027-06-30", "2027-07-05"), "")
    services.check_source(source.pk)
    assert UpdateProposal.objects.filter(kind="event", has_conflict=True).count() == 2


def test_accepting_updates_calendar_with_source(setup, fake_pages, editor):
    opp, source, _ = setup
    fake_pages[URL] = (200, PAGE, "")
    services.check_source(source.pk)
    proposal = UpdateProposal.objects.get(kind="event")
    services.accept_proposal(proposal, editor)
    event = AdmissionEvent.objects.get(opportunity=opp)
    assert event.start == date(2027, 6, 30) and event.validation == "verified"
    assert event.source == source and proposal.decided_by == editor


def test_analyzer_disabled_means_no_call(setup, fake_pages):
    _, source, _ = setup
    config = MonitoringSettings.load()
    config.analyzer_enabled = False
    config.save()
    fake_pages[URL] = (200, PAGE, "")
    job = services.check_source(source.pk)
    assert not job.analyzer_called


@override_settings(DEEPSEEK_API_KEY="", ALLOW_BILLABLE_CALLS=False)
def test_deepseek_refuses_without_key():
    with pytest.raises(ProviderDisabled):
        DeepSeekAnalyzer().analyse("texte", {})


@override_settings(DEEPSEEK_API_KEY="cle-fictive", ALLOW_BILLABLE_CALLS=False)
def test_deepseek_refuses_without_explicit_authorisation():
    with pytest.raises(ProviderDisabled, match="non autorisés"):
        DeepSeekAnalyzer().analyse("texte", {})


def test_http_fetcher_refuses_local_schemes():
    assert HttpFetcher().fetch("file:///etc/passwd").error == "schéma d'URL refusé"


def test_discovery_creates_leads_once():
    config = MonitoringSettings.load()
    config.enabled = config.discovery_enabled = True
    config.save()
    group = DiscoveryQueryGroup.objects.create(
        name="Passerelles", queries="passerelle bac+2", is_active=True, frequency_days=7
    )
    services.run_discovery(group.pk)
    services.run_discovery(group.pk)
    assert DiscoveryLead.objects.count() == 2
    group.refresh_from_db()
    assert group.next_run_at > timezone.now()


def test_backoffice_pages_and_controls(admin_client_verified, setup, fake_pages, monkeypatch):
    _, source, _ = setup
    queued = []
    monkeypatch.setattr(
        "apps.backoffice.monitoring_views.enqueue", lambda sid, trig: queued.append((sid, trig))
    )
    for name, args in [
        ("monitoring", []),
        ("monitoring_sources", []),
        ("monitoring_source", [source.pk]),
        ("monitoring_jobs", []),
        ("monitoring_proposals", []),
        ("monitoring_discovery", []),
        ("monitoring_settings", []),
        ("monitoring_discovery_create", []),
    ]:
        assert (
            admin_client_verified.get(reverse(f"backoffice:{name}", args=args)).status_code == 200
        ), name
    admin_client_verified.post(reverse("backoffice:monitoring_check", args=[source.pk]))
    assert queued == [(source.pk, "manual")]  # mis en file, pas exécuté dans la requête
    admin_client_verified.post(reverse("backoffice:monitoring_toggle"))
    assert not MonitoringSettings.load().enabled
    page = admin_client_verified.get(reverse("backoffice:monitoring")).content.decode()
    assert "Clé configurée : non" in page and "cle" not in page.lower().split("clé")[0][-5:]


def test_proposal_decision_flow(editor_client, setup, fake_pages):
    opp, source, _ = setup
    fake_pages[URL] = (200, PAGE, "")
    services.check_source(source.pk)
    proposal = UpdateProposal.objects.get(kind="event")
    url = reverse("backoffice:monitoring_proposal", args=[proposal.pk])
    assert "2027-06-30" in editor_client.get(url).content.decode()
    editor_client.post(url, {"action": "correct", "date": "2027-07-01", "note": "avis rectifié"})
    proposal.refresh_from_db()
    assert proposal.status == "corrected"
    assert AdmissionEvent.objects.get(opportunity=opp).start == date(2027, 7, 1)


def test_editor_cannot_toggle_monitoring(editor_client):
    assert editor_client.post(reverse("backoffice:monitoring_toggle")).status_code == 403


def test_proposal_value_is_readable():
    from apps.catalog.templatetags.carnet import proposal_value

    assert (
        proposal_value({"date": "2027-02-15", "title": "Date limite"}) == "15/02/2027 · Date limite"
    )
    assert proposal_value({"date": "2027-02-15", "id": 3}) == "15/02/2027"
    assert proposal_value(["DUT", "BTS"]) == "DUT, BTS"
