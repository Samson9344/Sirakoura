import pytest
from django.contrib.auth.models import Group

from apps.accounts.models import ROLE_ADMIN, ROLE_EDITOR, ActivationToken, User

PASSWORD = "MotDePasse-Fictif-2026"


@pytest.fixture
def student(db):
    return User.objects.create_user("etudiant@exemple.test", PASSWORD, full_name="Étudiant Fictif")


def _staff(email, role):
    user = User.objects.create_user(email, PASSWORD, full_name=f"{role} fictif", is_staff=True)
    user.groups.add(Group.objects.get(name=role))
    return user


@pytest.fixture
def editor(db):
    return _staff("editeur@exemple.test", ROLE_EDITOR)


@pytest.fixture
def team_admin(db):
    return _staff("admin@exemple.test", ROLE_ADMIN)


def verified_client(client, user):
    """Connecte un membre de l'équipe avec un appareil TOTP confirmé et vérifié."""
    from django_otp import DEVICE_ID_SESSION_KEY
    from django_otp.plugins.otp_totp.models import TOTPDevice

    device = TOTPDevice.objects.create(user=user, name="test", confirmed=True)
    client.force_login(user)
    session = client.session
    session[DEVICE_ID_SESSION_KEY] = device.persistent_id
    session.save()
    return client


@pytest.fixture
def editor_client(client, editor):
    return verified_client(client, editor)


@pytest.fixture
def admin_client_verified(client, team_admin):
    return verified_client(client, team_admin)


@pytest.fixture
def issue_token():
    def _issue(user, purpose=ActivationToken.Purpose.ACTIVATION):
        return ActivationToken.objects.issue(user, purpose)

    return _issue
