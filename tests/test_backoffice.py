import pytest
from django.urls import reverse

from apps.accounts.models import ActivationToken, User
from apps.audit.models import AuditEvent

pytestmark = pytest.mark.django_db
DASH = "/gestion/"


def test_anonymous_redirected_to_login(client):
    response = client.get(DASH)
    assert response.status_code == 302
    assert response.url.startswith(reverse("accounts:login"))


def test_student_is_forbidden(client, student):
    client.force_login(student)
    assert client.get(DASH).status_code == 403
    assert client.get(reverse("backoffice:account_list")).status_code == 403


def test_staff_without_device_must_enrol(client, editor):
    client.force_login(editor)
    response = client.get(DASH)
    assert response.url == reverse("backoffice:mfa_setup")
    page = client.get(reverse("backoffice:mfa_setup"))
    assert page.status_code == 200
    assert b"<svg" in page.content


def test_staff_with_device_must_verify(client, editor):
    from django_otp.plugins.otp_totp.models import TOTPDevice

    TOTPDevice.objects.create(user=editor, name="t", confirmed=True)
    client.force_login(editor)
    assert client.get(DASH).url == reverse("backoffice:mfa_verify")


def test_mfa_verify_ignores_external_next(client, editor):
    from django_otp.oath import totp
    from django_otp.plugins.otp_totp.models import TOTPDevice

    device = TOTPDevice.objects.create(user=editor, name="t", confirmed=True)
    client.force_login(editor)
    code = f"{totp(device.bin_key):06d}"
    url = reverse("backoffice:mfa_verify") + "?next=https://malveillant.example/"
    response = client.post(url, {"token": code})
    assert response.status_code == 302
    assert response.url == DASH


def test_verified_editor_sees_dashboard(editor_client):
    response = editor_client.get(DASH)
    assert response.status_code == 200
    assert "Tableau de bord" in response.content.decode()


def test_editor_creates_student_and_sees_link_once(editor_client):
    response = editor_client.post(
        reverse("backoffice:student_create"),
        {"email": "Lina@Exemple.test", "full_name": "Lina Fictive"},
    )
    user = User.objects.get(email="lina@exemple.test")
    assert response.url == reverse("backoffice:account_detail", args=[user.pk])
    assert not user.is_staff and not user.has_usable_password()
    first = editor_client.get(response.url).content.decode()
    assert "/activation/" in first
    second = editor_client.get(response.url).content.decode()
    assert "/activation/" not in second
    assert ActivationToken.objects.filter(user=user).count() == 1
    assert AuditEvent.objects.filter(action="account.student_created").exists()


def test_duplicate_email_refused(editor_client, student):
    response = editor_client.post(
        reverse("backoffice:student_create"), {"email": student.email.upper(), "full_name": "X"}
    )
    assert response.status_code == 200
    assert "existe déjà" in response.content.decode()


def test_editor_cannot_manage_team(editor_client, team_admin):
    assert editor_client.get(reverse("backoffice:staff_create")).status_code == 403
    assert (
        editor_client.get(reverse("backoffice:account_detail", args=[team_admin.pk])).status_code
        == 403
    )
    listing = editor_client.get(
        reverse("backoffice:account_list") + "?type=equipe"
    ).content.decode()
    assert team_admin.email not in listing


def test_admin_creates_editor(admin_client_verified):
    admin_client_verified.post(
        reverse("backoffice:staff_create"),
        {"email": "ed2@exemple.test", "full_name": "Ed", "role": "editeur"},
    )
    user = User.objects.get(email="ed2@exemple.test")
    assert user.is_staff and user.has_role("editeur")


def test_status_change_and_self_protection(editor_client, editor, student):
    url = reverse("backoffice:account_status", args=[student.pk])
    editor_client.post(url, {"status": "suspended"})
    student.refresh_from_db()
    assert student.status == "suspended" and not student.is_active
    editor_client.post(
        reverse("backoffice:account_status", args=[editor.pk]), {"status": "disabled"}
    )
    editor.refresh_from_db()
    assert editor.status == "active"


def test_status_change_requires_post(editor_client, student):
    assert (
        editor_client.get(reverse("backoffice:account_status", args=[student.pk])).status_code
        == 405
    )
