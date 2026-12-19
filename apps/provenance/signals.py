from django.contrib.contenttypes.models import ContentType
from django.db.models.signals import post_delete, pre_delete
from django.dispatch import receiver

from .models import FieldProvenance, FieldStatus, SourceRecord


@receiver(pre_delete, sender=SourceRecord)
def downgrade_on_source_delete(sender, instance, **kwargs):
    """Une valeur ne reste pas « vérifiée » si sa source disparaît : elle redevient à vérifier."""
    FieldProvenance.objects.filter(source=instance).update(
        source=None, status=FieldStatus.TO_CHECK, verified_at=None, verified_by=None
    )


def _cleanup(sender, instance, **kwargs):
    FieldProvenance.objects.filter(
        content_type=ContentType.objects.get_for_model(sender), object_id=instance.pk
    ).delete()


def connect_cleanup():
    from apps.catalog.models import AdmissionOpportunity, Institution, Program

    for model in (AdmissionOpportunity, Program, Institution):
        post_delete.connect(_cleanup, sender=model, dispatch_uid=f"prov-cleanup-{model.__name__}")
