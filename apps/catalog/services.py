"""Opérations métier du catalogue, utilisées par l'administration et les tâches."""

from django.db import transaction
from django.db.models import Max
from django.db.models.functions import Coalesce
from django.utils import timezone

from .models import AdmissionEvent, AdmissionOpportunity


@transaction.atomic
def expire_past(now=None) -> dict:
    """Marque les événements passés et fait passer en « expirée » les opportunités terminées.

    Une opportunité expire quand son dernier événement est passé. Rien n'est recopié vers
    une autre campagne.
    """
    now = now or timezone.now()
    today = timezone.localdate(now)
    events = 0
    for event in AdmissionEvent.objects.filter(is_expired=False, start__lte=today):
        if event.is_past(now):
            event.is_expired = True
            event.save(update_fields=["is_expired"])
            events += 1
    finished = (
        AdmissionOpportunity.objects.published()
        .annotate(last_day=Max(Coalesce("events__end", "events__start")))
        .filter(last_day__lt=today)
        .exclude(events__is_expired=False)
    )
    opportunities = AdmissionOpportunity.objects.filter(pk__in=finished.values("pk")).update(
        status=AdmissionOpportunity.Status.EXPIRED
    )
    return {"events": events, "opportunities": opportunities}


def publish(opportunity, user):
    opportunity.status = AdmissionOpportunity.Status.PUBLISHED
    opportunity.published_at = opportunity.published_at or timezone.now()
    opportunity.save(update_fields=["status", "published_at", "updated_at"])


def mark_verified(opportunity, user):
    opportunity.last_verified_at = timezone.now()
    opportunity.last_verified_by = user
    opportunity.save(update_fields=["last_verified_at", "last_verified_by", "updated_at"])
