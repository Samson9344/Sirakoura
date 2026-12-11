import pytest
from django.urls import reverse

from apps.accounts.models import User
from apps.audit.models import AuditEvent

from .conftest import PASSWORD

pytestmark = pytest.mark.django_db


def login(client, email, password=PASSWORD):
    return client.post(reverse("accounts:login"), {"username": email, "password": password})


def test_login_page_renders(client):
    response = client.get(reverse("accounts:login"))
    assert response.status_code == 200
    assert "Se connecter" in response.content.decode()


def test_student_login_redirects_to_space(client, student):
    response = login(client, "ETUDIANT@exemple.test")
    assert response.status_code == 302
    assert client.get(reverse("accounts:after_login")).url == reverse("accounts:space")


def test_wrong_password_is_rejected_and_audited_without_email(client, student):
    response = login(client, student.email, "mauvais")
    assert response.status_code == 200
    assert "incorrect" in response.content.decode()
    event = AuditEvent.objects.get(action="auth.login_failed")
    assert "etudiant@" not in str(event.metadata)


def test_lockout_after_repeated_failures(client, student):
    for _ in range(3):
        login(client, student.email, "mauvais")
    response = login(client, student.email)
    assert response.status_code == 429
    assert "Trop de tentatives" in response.content.decode()


def test_suspended_user_cannot_login_and_is_logged_out(client, student):
    client.force_login(student)
    student.status = User.Status.SUSPENDED
    student.save()
    assert student.is_active is False
    response = client.get(reverse("accounts:space"))
    assert response.status_code == 302
    assert login(client, student.email).status_code == 200


def test_space_requires_login(client):
    response = client.get(reverse("accounts:space"))
    assert response.status_code == 302
    assert reverse("accounts:login") in response.url


def test_logout_is_post_only(client, student):
    client.force_login(student)
    assert client.get(reverse("accounts:logout")).status_code == 405
    assert client.post(reverse("accounts:logout")).status_code == 302
