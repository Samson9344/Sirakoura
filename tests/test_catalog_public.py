from datetime import date, timedelta

import pytest
from django.contrib.contenttypes.models import ContentType
from django.db import IntegrityError
from django.utils import timezone

from apps.catalog.models import AdmissionEvent, AdmissionOpportunity
from apps.catalog.services import expire_past
from apps.provenance.models import FieldProvenance

from .factories import add_window, make_opportunity

pytestmark = pytest.mark.django_db
TODAY = timezone.localdate()


def titles(response):
    return [o.official_title for o, _ in response.context["cards"]]


def test_only_published_current_opportunities_are_public(client):
    make_opportunity(acronym="PUB")
    make_opportunity(acronym="DRF", status="draft")
    make_opportunity(acronym="REV", status="review")
    make_opportunity(acronym="OLD", archived=True, year=2020)
    assert titles(client.get("/catalogue/")) == ["Admission PUB"]


def test_draft_detail_is_404(client):
    opp = make_opportunity(acronym="DRF", status="draft")
    assert client.get(opp.get_absolute_url()).status_code == 404


def test_published_detail_shows_source_and_unknown_markers(client):
    opp = make_opportunity(acronym="FCH")
    ct = ContentType.objects.get_for_model(opp)
    FieldProvenance.objects.create(
        content_type=ct, object_id=opp.pk, field_name="fees", status="not_published"
    )
    html = client.get(opp.get_absolute_url()).content.decode()
    assert "https://exemple.test/avis" in html
    assert "Non communiqué" in html
    assert "Dates non communiquées" in html
    assert "jamais une garantie d" in html


def test_filters_combine(client):
    make_opportunity(acronym="A", sector="public", pathway="concours", city="Alpha")
    make_opportunity(acronym="B", sector="private", pathway="concours", city="Alpha")
    make_opportunity(
        acronym="C",
        sector="public",
        pathway="dossier",
        city="Beta",
        levels=(3,),
        diploma="Licence",
        entry=4,
    )
    assert titles(client.get("/catalogue/?voie=concours&statut=public")) == ["Admission A"]
    assert set(titles(client.get("/catalogue/?ville=alpha"))) == {"Admission A", "Admission B"}
    assert titles(client.get("/catalogue/?niveau=3&diplome=licence&integration=4")) == [
        "Admission C"
    ]
    assert titles(client.get("/catalogue/?voie=transfert")) == []
    assert "Aucun résultat" in client.get("/catalogue/?voie=transfert").content.decode()


def test_invalid_filter_values_are_ignored(client):
    make_opportunity(acronym="A")
    response = client.get("/catalogue/?niveau=abc&statut=autre&voie=inconnue")
    assert response.status_code == 200
    assert titles(response) == ["Admission A"]


def test_state_filter(client):
    add_window(
        make_opportunity(acronym="OPEN"), TODAY - timedelta(days=2), TODAY + timedelta(days=5)
    )
    add_window(
        make_opportunity(acronym="SOON"), TODAY + timedelta(days=3), TODAY + timedelta(days=20)
    )
    add_window(
        make_opportunity(acronym="DONE"), TODAY - timedelta(days=30), TODAY - timedelta(days=1)
    )
    assert titles(client.get("/catalogue/?etat=open")) == ["Admission OPEN"]
    assert titles(client.get("/catalogue/?etat=upcoming")) == ["Admission SOON"]
    assert titles(client.get("/catalogue/?etat=closed")) == ["Admission DONE"]


def test_campaign_state_never_reuses_past_dates():
    opp = make_opportunity(acronym="X")
    assert opp.campaign_state(TODAY) == "unknown"
    add_window(opp, TODAY - timedelta(days=1), None)
    assert opp.campaign_state(TODAY) == "open"


def test_filters_do_not_change_calendar(client):
    opp = make_opportunity(acronym="CAL", pathway="dossier")
    AdmissionEvent.objects.create(opportunity=opp, category="exam", title="Écrit", start=TODAY)
    plain = client.get("/calendrier/").content.decode()
    filtered = client.get("/calendrier/?voie=concours&statut=private").content.decode()
    assert "CAL · Écrit" in plain and "CAL · Écrit" in filtered


def test_calendar_hides_unpublished_and_shows_panel(client):
    pub = make_opportunity(acronym="PUB")
    drf = make_opportunity(acronym="DRF", status="draft")
    e1 = AdmissionEvent.objects.create(
        opportunity=pub, category="results", title="Résultats", start=TODAY
    )
    AdmissionEvent.objects.create(opportunity=drf, category="results", title="Secret", start=TODAY)
    html = client.get(f"/calendrier/?evenement={e1.pk}").content.decode()
    assert "Résultats" in html and "Secret" not in html
    assert pub.get_absolute_url() in html  # lien direct vers la fiche depuis le panneau


def test_home_puts_calendar_before_opportunities(client):
    make_opportunity(acronym="H")
    html = client.get("/").content.decode()
    assert html.index('id="titre-calendrier"') < html.index('id="titre-opportunites"')


def test_history_lists_archived_campaigns(client):
    make_opportunity(acronym="OLD", archived=True, year=2020)
    response = client.get("/catalogue/historique/")
    assert titles(response) == ["Admission OLD"]
    assert "Historique · 2020" in response.content.decode()


def test_expire_past_marks_events_and_opportunities():
    opp = make_opportunity(acronym="EXP")
    AdmissionEvent.objects.create(
        opportunity=opp, category="enrolment", title="Fin", start=TODAY - timedelta(days=2)
    )
    result = expire_past()
    opp.refresh_from_db()
    assert result["events"] == 1
    assert opp.status == AdmissionOpportunity.Status.EXPIRED


def test_event_end_must_follow_start():
    opp = make_opportunity(acronym="CHK")
    with pytest.raises(IntegrityError):
        AdmissionEvent.objects.create(
            opportunity=opp,
            category="exam",
            title="X",
            start=date(2027, 5, 2),
            end=date(2027, 5, 1),
        )


def test_verified_provenance_requires_source():
    opp = make_opportunity(acronym="PRV")
    ct = ContentType.objects.get_for_model(opp)
    with pytest.raises(IntegrityError):
        FieldProvenance.objects.create(
            content_type=ct, object_id=opp.pk, field_name="conditions", status="verified"
        )


def test_pwa_assets(client):
    manifest = client.get("/manifest.webmanifest")
    assert manifest.status_code == 200
    assert manifest.json()["display"] == "standalone"
    sw = client.get("/sw.js")
    assert sw["Content-Type"].startswith("application/javascript")
    body = sw.content.decode()
    assert "/hors-ligne/" in body and "__PRECACHE__" not in body
    assert "jamais de dates" in client.get("/hors-ligne/").content.decode()


def test_deleting_source_downgrades_verified_field():
    opp = make_opportunity(acronym="DEL")
    source = opp.sources.first()
    ct = ContentType.objects.get_for_model(opp)
    prov = FieldProvenance.objects.create(
        content_type=ct, object_id=opp.pk, field_name="conditions", status="verified", source=source
    )
    source.delete()
    prov.refresh_from_db()
    assert prov.status == "to_check" and prov.source is None


def test_deleting_opportunity_removes_its_provenance():
    opp = make_opportunity(acronym="ORP")
    ct = ContentType.objects.get_for_model(opp)
    FieldProvenance.objects.create(
        content_type=ct, object_id=opp.pk, field_name="fees", status="not_published"
    )
    opp.delete()
    assert not FieldProvenance.objects.filter(content_type=ct).exists()


def test_detail_pages_offer_a_back_link(client):
    opp = make_opportunity(acronym="RET")
    for url in (opp.get_absolute_url(), "/catalogue/historique/"):
        html = client.get(url).content.decode()
        assert 'class="back-link" href="/catalogue/" data-back' in html, url
