import pytest
from django.urls import reverse
from django.utils import timezone

from apps.audit.models import AuditEvent
from apps.catalog.models import AdmissionOpportunity
from apps.provenance.models import SourceRecord

from .factories import make_opportunity

pytestmark = pytest.mark.django_db


def test_catalog_admin_requires_team(client, student):
    client.force_login(student)
    assert client.get(reverse("backoffice:opportunity_list")).status_code == 403


def test_create_opportunity_starts_as_draft(editor_client):
    base = make_opportunity(acronym="BASE")
    data = {
        "program": base.program.pk,
        "campaign": base.campaign.pk,
        "official_title": "Concours d'accès en 3e année (test)",
        "pathway": "concours",
        "fee_kind": "unknown",
        "accepted_levels": ["2"],
    }
    response = editor_client.post(reverse("backoffice:opportunity_create"), data)
    opp = AdmissionOpportunity.objects.get(official_title__startswith="Concours d'accès")
    assert response.url == reverse("backoffice:opportunity_detail", args=[opp.pk])
    assert opp.status == "draft" and opp.accepted_levels == [2]


def test_fee_amount_required_when_amount_kind(editor_client):
    base = make_opportunity(acronym="FEE")
    data = {
        "program": base.program.pk,
        "campaign": base.campaign.pk,
        "official_title": "X",
        "fee_kind": "amount",
    }
    response = editor_client.post(reverse("backoffice:opportunity_create"), data)
    assert response.status_code == 200
    assert "Indiquez le montant" in response.content.decode()


def test_publish_requires_source(editor_client):
    opp = make_opportunity(acronym="NOSRC", status="draft")
    SourceRecord.objects.filter(opportunity=opp).delete()
    editor_client.post(reverse("backoffice:opportunity_action", args=[opp.pk, "publier"]))
    opp.refresh_from_db()
    assert opp.status == "draft"
    SourceRecord.objects.create(url="https://exemple.test/x", opportunity=opp)
    editor_client.post(reverse("backoffice:opportunity_action", args=[opp.pk, "publier"]))
    opp.refresh_from_db()
    assert opp.status == "published" and opp.published_at
    assert AuditEvent.objects.filter(action="catalog.opportunity_published").exists()


def test_events_formset_requires_source_when_verified(editor_client):
    opp = make_opportunity(acronym="EVT")
    url = reverse("backoffice:opportunity_events", args=[opp.pk])
    form = {
        "events-TOTAL_FORMS": "1",
        "events-INITIAL_FORMS": "0",
        "events-0-category": "exam",
        "events-0-kind": "other",
        "events-0-title": "Écrit",
        "events-0-start": "2027-05-10",
        "events-0-validation": "verified",
    }
    response = editor_client.post(url, form)
    assert response.status_code == 200
    assert "doit citer sa source" in response.content.decode()
    form["events-0-source"] = str(opp.sources.first().pk)
    assert editor_client.post(url, form).status_code == 302
    assert opp.events.count() == 1


def test_provenance_verified_records_author(editor_client, editor):
    opp = make_opportunity(acronym="PRV")
    url = reverse("backoffice:opportunity_provenance", args=[opp.pk, "conditions"])
    response = editor_client.post(
        url, {"status": "verified", "source": opp.sources.first().pk, "excerpt": "Extrait"}
    )
    assert response.status_code == 302
    from apps.provenance.models import provenance_map

    prov = provenance_map(opp)["conditions"]
    assert prov.verified_by == editor and prov.verified_at <= timezone.now()


def test_unknown_provenance_field_is_rejected(editor_client):
    opp = make_opportunity(acronym="UNK")
    url = reverse("backoffice:opportunity_provenance", args=[opp.pk, "password"])
    assert editor_client.get(url).status_code == 302


def test_backoffice_pages_render(editor_client):
    opp = make_opportunity(acronym="RND")
    for name, args in [
        ("opportunity_list", []),
        ("opportunity_detail", [opp.pk]),
        ("opportunity_edit", [opp.pk]),
        ("opportunity_events", [opp.pk]),
        ("institution_list", []),
        ("institution_create", []),
        ("program_list", []),
        ("program_create", []),
    ]:
        assert editor_client.get(reverse(f"backoffice:{name}", args=args)).status_code == 200, name
