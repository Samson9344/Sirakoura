import json
import logging

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError

from apps.accounts.models import User
from apps.core.logging import JsonFormatter, redact


def test_redact_masks_secrets():
    text = "cle sk-abcdef1234567890abcd Authorization: Bearer abc.def.ghi password=hunter22"
    masked = redact(text)
    assert "sk-abcdef1234567890abcd" not in masked
    assert "abc.def.ghi" not in masked
    assert "hunter22" not in masked


def test_json_formatter_redacts():
    record = logging.LogRecord(
        "x", logging.INFO, __file__, 1, "api_key=secret-value-123", None, None
    )
    line = JsonFormatter().format(record)
    assert "secret-value-123" not in line
    assert json.loads(line)["level"] == "INFO"


@pytest.mark.django_db
def test_health(client):
    response = client.get("/sante/")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.django_db
def test_home_has_security_headers(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "default-src 'self'" in response["Content-Security-Policy"]
    assert response["X-Content-Type-Options"] == "nosniff"
    assert "Calendrier" in response.content.decode()


@pytest.mark.django_db
def test_demo_banner(client, settings):
    settings.DEMO_MODE = True
    assert "données affichées sont fictives" in client.get("/").content.decode()


@pytest.mark.django_db
def test_bootstrap_admin_once(capsys):
    call_command("bootstrap_admin", "chef@exemple.test", "--nom", "Chef Fictif")
    out = capsys.readouterr().out
    assert "/activation/" in out
    user = User.objects.get(email="chef@exemple.test")
    assert user.is_team_admin and not user.has_usable_password()
    with pytest.raises(CommandError):
        call_command("bootstrap_admin", "autre@exemple.test")


def test_health_reports_database_outage(client, monkeypatch):
    from django.db import DatabaseError, connection

    def broken_cursor(*args, **kwargs):
        raise DatabaseError("injoignable")

    monkeypatch.setattr(connection, "cursor", broken_cursor)
    response = client.get("/sante/")
    assert response.status_code == 503 and response.json()["status"] == "database_unavailable"
