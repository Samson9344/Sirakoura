from django.contrib.auth.signals import user_logged_in, user_logged_out, user_login_failed
from django.dispatch import receiver

from apps.audit.models import AuditEvent


@receiver(user_logged_in)
def on_login(sender, request, user, **kwargs):
    AuditEvent.record(request, "auth.login", actor=user, target=user)


@receiver(user_logged_out)
def on_logout(sender, request, user, **kwargs):
    if user is not None:
        AuditEvent.record(request, "auth.logout", actor=user, target=user)


@receiver(user_login_failed)
def on_login_failed(sender, credentials, request=None, **kwargs):
    # On ne conserve ni le mot de passe ni l'identifiant complet : seulement son domaine.
    username = (credentials or {}).get("username") or ""
    domain = username.rsplit("@", 1)[-1] if "@" in username else ""
    AuditEvent.record(request, "auth.login_failed", metadata={"domaine": domain})
