from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import User
from apps.catalog.models import AdmissionEvent, Diploma
from apps.feedback.models import Feedback
from apps.students.models import DeletionRequest, SavedOpportunity, StudentProfile

from .factories import make_opportunity

pytestmark = pytest.mark.django_db
TODAY = timezone.localdate()


@pytest.fixture
def student_client(client, student):
    client.force_login(student)
    return client


def _event(opp, title):
    return AdmissionEvent.objects.create(opportunity=opp, category="exam", title=title, start=TODAY)


def test_anonymous_has_no_personalise_switch(client):
    assert "Personnaliser selon mon profil" not in client.get("/calendrier/").content.decode()


def test_student_personalisation_highlights_and_dims_without_removing(student_client, student):
    good = make_opportunity(acronym="BON", diploma="BTS")
    bad = make_opportunity(acronym="AUT", diploma="Licence")
    _event(good, "Écrit bon")
    _event(bad, "Écrit autre")
    StudentProfile.objects.create(user=student, diploma=Diploma.objects.get(name="BTS"))
    normal = student_client.get("/calendrier/").content.decode()
    assert "Personnaliser selon mon profil" in normal and "chip--highlight" not in normal
    html = student_client.get("/calendrier/?perso=1").content.decode()
    assert "Mode personnalisé" in html
    assert "BON · Écrit bon" in html and "AUT · Écrit autre" in html  # rien n'est retiré
    assert html.count("chip--highlight") >= 1 and html.count("chip--dim") >= 1


def test_panel_explains_reasons(student_client, student):
    opp = make_opportunity(acronym="RSN", diploma="BTS")
    event = _event(opp, "Écrit")
    StudentProfile.objects.create(user=student, diploma=Diploma.objects.get(name="BTS"))
    html = student_client.get(f"/calendrier/?perso=1&evenement={event.pk}").content.decode()
    assert "pourquoi" in html and "Votre diplôme figure parmi les diplômes acceptés" in html
    assert "pas une décision d'admissibilité" in html


def test_staff_cannot_open_student_space(editor_client):
    assert editor_client.get(reverse("accounts:space")).status_code == 403


def test_profile_tabs_save_own_data(student_client, student):
    url = reverse("students:profile")
    assert student_client.get(url).status_code == 200
    diploma = Diploma.objects.create(name="DUT")
    response = student_client.post(
        url + "?onglet=parcours", {"diploma": diploma.pk, "level": 2, "track": "in_progress"}
    )
    assert response.status_code == 302
    assert StudentProfile.objects.get(user=student).diploma == diploma
    response = student_client.post(
        url + "?onglet=preferences", {"sector": "public", "pathways": ["dossier"]}
    )
    assert response.status_code == 302
    assert student.preferences.pathways == ["dossier"]


def test_profile_rejects_impossible_semesters(student_client):
    response = student_client.post(
        reverse("students:profile") + "?onglet=parcours", {"semesters_validated": 40}
    )
    assert response.status_code == 200
    assert "Au plus 12 semestres" in response.content.decode()


def test_favourites_toggle_and_listing(student_client, student):
    opp = make_opportunity(acronym="FAV")
    url = reverse("students:toggle_favourite", args=[opp.pk])
    student_client.post(url, {"next": "https://malveillant.example/"})
    assert SavedOpportunity.objects.filter(user=student, opportunity=opp).exists()
    assert "Admission FAV" in student_client.get(reverse("students:favourites")).content.decode()
    response = student_client.post(url)
    assert response.url == opp.get_absolute_url()
    assert not SavedOpportunity.objects.filter(user=student).exists()


def test_cannot_save_draft(student_client):
    opp = make_opportunity(acronym="DRF", status="draft")
    assert (
        student_client.post(reverse("students:toggle_favourite", args=[opp.pk])).status_code == 404
    )


def test_space_lists_upcoming_favourite_deadlines(student_client, student):
    opp = make_opportunity(acronym="UPC")
    AdmissionEvent.objects.create(
        opportunity=opp,
        category="application",
        kind="close",
        title="Date limite",
        start=TODAY + timedelta(days=3),
    )
    SavedOpportunity.objects.create(user=student, opportunity=opp)
    assert "UPC · Date limite" in student_client.get(reverse("accounts:space")).content.decode()


def test_feedback_is_linked_to_published_sheet(student_client, student):
    opp = make_opportunity(acronym="FB")
    student_client.post(
        reverse("students:feedback") + f"?fiche={opp.pk}",
        {"category": "problem", "message": "La date semble erronée."},
    )
    item = Feedback.objects.get()
    assert item.author == student and item.opportunity == opp and item.status == "new"


def test_team_triages_feedback(editor_client, student):
    item = Feedback.objects.create(author=student, category="question", message="?")
    assert "?" in editor_client.get(reverse("backoffice:feedback_list")).content.decode()
    editor_client.post(reverse("backoffice:feedback_status", args=[item.pk]), {"status": "done"})
    item.refresh_from_db()
    assert item.status == "done"


def test_deletion_request_then_admin_deletes(student, team_admin):
    from django.test import Client

    from .conftest import verified_client

    student_client = Client()
    student_client.force_login(student)
    student_client.post(reverse("students:account"), {"reason": ""})
    req = DeletionRequest.objects.get(user=student)
    Feedback.objects.create(author=student, category="praise", message="Merci")
    admin = verified_client(Client(), team_admin)
    admin.post(reverse("backoffice:deletion_handle", args=[req.pk]))
    assert not User.objects.filter(pk=student.pk).exists()
    assert Feedback.objects.get().author is None


def test_editor_cannot_handle_deletions(editor_client, student):
    req = DeletionRequest.objects.create(user=student)
    assert (
        editor_client.post(reverse("backoffice:deletion_handle", args=[req.pk])).status_code == 403
    )


def test_team_prefills_student_profile(editor_client, student):
    diploma = Diploma.objects.create(name="DEUG")
    editor_client.post(
        reverse("backoffice:student_profile", args=[student.pk]), {"diploma": diploma.pk}
    )
    assert StudentProfile.objects.get(user=student).diploma == diploma
