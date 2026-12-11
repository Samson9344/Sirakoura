import hashlib

from django.conf import settings
from django.db import models


def _ip_fingerprint(request) -> str:
    """Empreinte non réversible de l'adresse IP : utile pour corréler, sans la conserver."""
    if request is None:
        return ""
    ip = request.META.get("REMOTE_ADDR", "")
    if not ip:
        return ""
    return hashlib.sha256(f"{settings.SECRET_KEY}:{ip}".encode()).hexdigest()[:16]


class AuditEvent(models.Model):
    """Trace des actions sensibles. Ne contient jamais de secret ni de mot de passe."""

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    action = models.CharField(max_length=80, db_index=True)
    target_type = models.CharField(max_length=80, blank=True)
    target_id = models.CharField(max_length=64, blank=True)
    target_label = models.CharField(max_length=200, blank=True)
    metadata = models.JSONField(default=dict, blank=True)
    ip_fingerprint = models.CharField(max_length=16, blank=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "événement d'audit"

    def __str__(self):
        return f"{self.created_at:%Y-%m-%d %H:%M} {self.action}"

    @classmethod
    def record(cls, request, action, *, actor=None, target=None, metadata=None):
        if actor is None and request is not None:
            user = getattr(request, "user", None)
            actor = user if user is not None and user.is_authenticated else None
        return cls.objects.create(
            actor=actor,
            action=action,
            target_type=target._meta.label_lower if target is not None else "",
            target_id=str(target.pk) if target is not None else "",
            target_label=str(target)[:200] if target is not None else "",
            metadata=metadata or {},
            ip_fingerprint=_ip_fingerprint(request),
        )
