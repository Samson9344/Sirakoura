from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import ActivationToken, User

pytestmark = pytest.mark.django_db
NEW = "Nouveau-Mot-De-Passe-42"


@pytest.fixture
def fresh(db):
    return User.objects.create_user("nouveau@exemple.test", full_name="Nouveau Fictif")


def test_new_account_has_no_usable_password(fresh):
    assert not fresh.has_usable_password()


def test_only_hash_is_stored(fresh, issue_token):
    token, raw = issue_token(fresh)
    assert raw not in token.token_hash
    assert len(token.token_hash) == 64


def test_activation_sets_password_once(client, fresh, issue_token):
    _, raw = issue_token(fresh)
    url = reverse("accounts:activate", args=[raw])
    assert client.get(url).status_code == 200
    response = client.post(url, {"new_password1": NEW, "new_password2": NEW})
    assert response.status_code == 302
    fresh.refresh_from_db()
    assert fresh.check_password(NEW)
    assert client.get(url).status_code == 410


def test_expired_link_is_refused(client, fresh, issue_token):
    token, raw = issue_token(fresh)
    ActivationToken.objects.filter(pk=token.pk).update(
        expires_at=timezone.now() - timedelta(minutes=1)
    )
    assert client.get(reverse("accounts:activate", args=[raw])).status_code == 410


def test_new_link_invalidates_previous(client, fresh, issue_token):
    _, first = issue_token(fresh)
    _, second = issue_token(fresh)
    assert client.get(reverse("accounts:activate", args=[first])).status_code == 410
    assert client.get(reverse("accounts:activate", args=[second])).status_code == 200


def test_unknown_token_is_refused(client):
    assert client.get(reverse("accounts:activate", args=["inconnu"])).status_code == 410


def test_purge_removes_expired_tokens(fresh, issue_token):
    token, _ = issue_token(fresh)
    ActivationToken.objects.filter(pk=token.pk).update(
        expires_at=timezone.now() - timedelta(days=30)
    )
    ActivationToken.objects.purge()
    assert not ActivationToken.objects.filter(pk=token.pk).exists()
