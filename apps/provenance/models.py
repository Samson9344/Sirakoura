"""Provenance des informations : sources et statut de chaque champ publié."""

from django.conf import settings
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.db import models


class SourceRecord(models.Model):
    class Kind(models.TextChoices):
        PAGE = "page", "Page web"
        NOTICE = "notice", "Avis / communiqué"
        PDF = "pdf", "Document PDF"
        FEED = "feed", "Flux"
        OTHER = "other", "Autre"

    url = models.URLField("adresse", max_length=600)
    title = models.CharField("titre", max_length=250, blank=True)
    kind = models.CharField("type", max_length=8, choices=Kind.choices, default=Kind.PAGE)
    is_official = models.BooleanField("source officielle", default=True)
    institution = models.ForeignKey(
        "catalog.Institution",
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="sources",
    )
    program = models.ForeignKey(
        "catalog.Program", null=True, blank=True, on_delete=models.CASCADE, related_name="sources"
    )
    opportunity = models.ForeignKey(
        "catalog.AdmissionOpportunity",
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="sources",
    )
    # La configuration de veille (fréquence, méthode) arrive au lot E.
    last_checked_at = models.DateTimeField("dernière consultation", null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["title", "url"]
        verbose_name = "source"

    def __str__(self):
        return self.title or self.url


class FieldStatus(models.TextChoices):
    VERIFIED = "verified", "Vérifié"
    TO_CHECK = "to_check", "À vérifier"
    CONFLICT = "conflict", "Contradictoire"
    NOT_PUBLISHED = "not_published", "Non communiqué"
    NOT_APPLICABLE = "na", "Non applicable"
    EXPIRED = "expired", "Expiré"


class FieldProvenance(models.Model):
    """Statut d'un champ précis d'un objet du catalogue, avec sa preuve.

    C'est ce modèle qui permet de distinguer « non communiqué », « non applicable » et
    « à vérifier », et de n'afficher comme vérifiée qu'une valeur réellement sourcée.
    """

    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    object_id = models.PositiveBigIntegerField()
    target = GenericForeignKey("content_type", "object_id")
    field_name = models.CharField("champ", max_length=60)
    status = models.CharField(
        "statut", max_length=14, choices=FieldStatus.choices, default=FieldStatus.TO_CHECK
    )
    source = models.ForeignKey(
        SourceRecord,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="provenances",
        verbose_name="source",
    )
    excerpt = models.TextField("extrait justificatif", blank=True)
    page = models.CharField("page / section", max_length=40, blank=True)
    verified_at = models.DateTimeField("vérifié le", null=True, blank=True)
    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "provenance d'un champ"
        constraints = [
            models.UniqueConstraint(
                fields=["content_type", "object_id", "field_name"], name="one_provenance_per_field"
            ),
            models.CheckConstraint(
                condition=~models.Q(status="verified") | models.Q(source__isnull=False),
                name="verified_requires_source",
            ),
        ]
        indexes = [models.Index(fields=["content_type", "object_id"])]

    def __str__(self):
        return f"{self.field_name} · {self.get_status_display()}"


def provenance_map(obj) -> dict[str, FieldProvenance]:
    ct = ContentType.objects.get_for_model(obj)
    return {
        p.field_name: p
        for p in FieldProvenance.objects.filter(content_type=ct, object_id=obj.pk).select_related(
            "source", "verified_by"
        )
    }
