"""Matrice des permissions : chaque route de /gestion/ et de l'espace étudiant, par profil.

La liste des routes est lue dans le routeur : une nouvelle page est couverte sans qu'on y pense.
"""

import pytest
from django.contrib.auth.models import Group
from django.test import Client
from django.urls import URLPattern, get_resolver, reverse

from apps.accounts.models import ROLE_ADMIN, User

from .conftest import PASSWORD, verified_client

pytestmark = pytest.mark.django_db

MFA_ROUTES = {"mfa_setup", "mfa_verify"}
ADMIN_ONLY = {
    "staff_create",
    "deletion_requests",
    "deletion_handle",
    "monitoring_toggle",
    "monitoring_settings",
}
SAMPLE_KWARGS = {"pk": 999_999, "field": "title", "action": "publish"}


def _routes(namespace):
    resolver = get_resolver().namespace_dict[namespace][1]
    for pattern in resolver.url_patterns:
        assert isinstance(pattern, URLPattern)
        kwargs = {k: SAMPLE_KWARGS[k] for k in pattern.pattern.converters}
        yield pattern.name, reverse(f"{namespace}:{pattern.name}", kwargs=kwargs)


BACKOFFICE = [(n, u) for n, u in _routes("backoffice") if n not in MFA_ROUTES]
STUDENT = list(_routes("students"))


def test_route_lists_are_not_empty():
    assert len(BACKOFFICE) > 30 and len(STUDENT) >= 5


@pytest.mark.parametrize("name,url", BACKOFFICE)
@pytest.mark.parametrize("method", ["get", "post"])
def test_backoffice_anonymous_goes_to_login(name, url, method):
    response = getattr(Client(), method)(url)
    assert response.status_code == 302 and reverse("accounts:login") in response["Location"]


@pytest.mark.parametrize("name,url", BACKOFFICE)
def test_backoffice_refuses_students(name, url, student):
    client = Client()
    client.force_login(student)
    assert client.get(url).status_code == 403
    assert client.post(url).status_code == 403


@pytest.mark.parametrize("name,url", BACKOFFICE)
def test_backoffice_requires_second_factor(name, url, editor):
    client = Client()
    client.force_login(editor)  # mot de passe seul, sans TOTP vérifié
    response = client.post(url)
    assert response.status_code == 302 and "/securite/" in response["Location"]


@pytest.mark.parametrize("name,url", BACKOFFICE)
def test_backoffice_refuses_staff_without_role(name, url):
    user = User.objects.create_user("sansrole@exemple.test", PASSWORD, is_staff=True)
    client = verified_client(Client(), user)
    assert client.get(url).status_code == 403
    assert client.post(url).status_code == 403


@pytest.mark.parametrize("name,url", [r for r in BACKOFFICE if r[0] in ADMIN_ONLY])
def test_admin_only_routes_refuse_editors(name, url, editor):
    client = verified_client(Client(), editor)
    assert client.get(url).status_code == 403
    assert client.post(url).status_code == 403


@pytest.mark.parametrize("name,url", [r for r in BACKOFFICE if r[0] in ADMIN_ONLY])
def test_admin_only_routes_open_to_admins(name, url, team_admin):
    client = verified_client(Client(), team_admin)
    assert client.get(url).status_code in {200, 302, 404, 405}


@pytest.mark.parametrize("name,url", [r for r in BACKOFFICE if r[0] not in ADMIN_ONLY])
def test_editors_reach_their_routes(name, url, editor):
    """Le contrôle de rôle n'est pas plus strict que prévu : un éditeur n'est jamais refusé."""
    client = verified_client(Client(), editor)
    assert client.get(url).status_code != 403


def test_admin_only_names_exist():
    assert ADMIN_ONLY <= {n for n, _ in BACKOFFICE}


@pytest.mark.parametrize("name,url", STUDENT)
def test_student_space_anonymous_goes_to_login(name, url):
    response = Client().get(url)
    assert response.status_code == 302 and reverse("accounts:login") in response["Location"]


@pytest.mark.parametrize("name,url", STUDENT)
def test_student_space_is_not_for_staff(name, url, team_admin):
    client = verified_client(Client(), team_admin)
    assert client.get(url).status_code in {302, 403}


def test_role_groups_exist():
    assert Group.objects.filter(name=ROLE_ADMIN).exists()
