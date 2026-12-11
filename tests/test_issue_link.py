from io import StringIO

import pytest
from django.core.management import CommandError, call_command
from django_otp.plugins.otp_totp.models import TOTPDevice

from apps.accounts.models import ActivationToken, User

pytestmark = pytest.mark.django_db


def _run(*args):
    out = StringIO()
    call_command("issue_link", *args, stdout=out)
    return out.getvalue()


def _link(output):
    return next(line for line in output.splitlines() if "/activation/" in line)


def test_new_link_lets_a_blocked_admin_set_a_password(client, team_admin):
    old = ActivationToken.objects.issue(team_admin, ActivationToken.Purpose.ACTIVATION)[1]
    url = _link(_run(team_admin.email.upper()))
    path = url.replace("http://localhost:8000", "")
    assert client.get(f"/activation/{old}/").status_code == 410  # l'ancien lien est invalidé
    response = client.post(
        path, {"new_password1": "Nouveau-Mot-2026!", "new_password2": "Nouveau-Mot-2026!"}
    )
    assert response.status_code == 302
    team_admin.refresh_from_db()
    assert team_admin.check_password("Nouveau-Mot-2026!")


def test_reset_totp_removes_devices(team_admin):
    TOTPDevice.objects.create(user=team_admin, name="perdu", confirmed=True)
    assert "supprimée" in _run(team_admin.email, "--reset-totp")
    assert not TOTPDevice.objects.filter(user=team_admin).exists()


def test_refuses_unknown_or_suspended_accounts(student):
    with pytest.raises(CommandError):
        _run("inconnu@exemple.test")
    User.objects.filter(pk=student.pk).update(is_active=False)
    with pytest.raises(CommandError):
        _run(student.email)
