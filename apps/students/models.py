"""Profil académique et préférences : seulement ce qui sert à la personnalisation.

Aucune donnée d'identité, médicale, d'adresse ni de note détaillée (cahier, section 6.4).
"""

from django.conf import settings
from django.db import models

from apps.catalog.models import City, Diploma, Domain, Level, PathwayType, Specialty


class StudentProfile(models.Model):
    class Track(models.TextChoices):
        IN_PROGRESS = "in_progress", "En cours"
        OBTAINED = "obtained", "Diplôme obtenu"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile"
    )
    diploma = models.ForeignKey(
        Diploma,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        verbose_name="diplôme ou parcours",
    )
    school = models.CharField(
        "établissement actuel ou dernier fréquenté", max_length=200, blank=True
    )
    specialty = models.ForeignKey(
        Specialty,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        verbose_name="filière ou spécialité",
    )
    level = models.PositiveSmallIntegerField(
        "niveau d'études", choices=Level.choices, null=True, blank=True
    )
    study_year = models.PositiveSmallIntegerField(
        "année d'étude dans le parcours", null=True, blank=True
    )
    track = models.CharField("statut du parcours", max_length=12, choices=Track.choices, blank=True)
    semesters_validated = models.PositiveSmallIntegerField(
        "semestres validés", null=True, blank=True
    )
    semesters_in_progress = models.PositiveSmallIntegerField(
        "semestres en cours", null=True, blank=True
    )
    graduation_year = models.PositiveSmallIntegerField(
        "année d'obtention (prévue ou effective)", null=True, blank=True
    )
    other_details = models.CharField(
        "précision complémentaire",
        max_length=300,
        blank=True,
        help_text="Si votre parcours n'apparaît pas dans les listes.",
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "profil étudiant"

    def __str__(self):
        return f"Profil de {self.user}"

    @property
    def completeness(self) -> int:
        fields = [
            self.diploma_id,
            self.specialty_id,
            self.level is not None,
            self.track,
            self.school,
        ]
        return round(100 * sum(1 for f in fields if f) / len(fields))


class StudentPreferences(models.Model):
    class Sector(models.TextChoices):
        ANY = "any", "Public et privé"
        PUBLIC = "public", "Public"
        PRIVATE = "private", "Privé"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="preferences"
    )
    domains = models.ManyToManyField(Domain, blank=True, verbose_name="domaines d'intérêt")
    specialties = models.ManyToManyField(
        Specialty, blank=True, verbose_name="spécialités d'intérêt"
    )
    pathways = models.JSONField("types de parcours recherchés", default=list, blank=True)
    cities = models.ManyToManyField(City, blank=True, verbose_name="villes souhaitées")
    sector = models.CharField(
        "type d'établissement", max_length=8, choices=Sector.choices, default=Sector.ANY
    )
    other = models.CharField("autre préférence", max_length=300, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "préférences"
        verbose_name_plural = "préférences"

    def __str__(self):
        return f"Préférences de {self.user}"

    def pathway_labels(self):
        labels = dict(PathwayType.choices)
        return [labels.get(p, p) for p in self.pathways]


class SavedOpportunity(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="saved"
    )
    opportunity = models.ForeignKey(
        "catalog.AdmissionOpportunity", on_delete=models.CASCADE, related_name="saved_by"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "favori"
        constraints = [
            models.UniqueConstraint(fields=["user", "opportunity"], name="one_save_per_opportunity")
        ]

    def __str__(self):
        return f"{self.user} ♥ {self.opportunity}"


class DeletionRequest(models.Model):
    """Demande de suppression du compte, traitée par l'équipe (pas de suppression immédiate)."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="deletion_request"
    )
    reason = models.CharField("raison (facultatif)", max_length=300, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    handled_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "demande de suppression"

    def __str__(self):
        return f"Suppression demandée par {self.user}"
