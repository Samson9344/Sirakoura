from django.conf import settings
from django.db import models


class Feedback(models.Model):
    class Category(models.TextChoices):
        SUGGESTION = "suggestion", "Suggestion"
        PROBLEM = "problem", "Problème"
        QUESTION = "question", "Question"
        PRAISE = "praise", "Appréciation"

    class Status(models.TextChoices):
        NEW = "new", "Nouveau"
        IN_PROGRESS = "in_progress", "En cours"
        DONE = "done", "Traité"
        ARCHIVED = "archived", "Archivé"

    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="feedbacks"
    )
    category = models.CharField("catégorie", max_length=12, choices=Category.choices)
    message = models.TextField("message", max_length=3000)
    opportunity = models.ForeignKey(
        "catalog.AdmissionOpportunity",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="feedbacks",
        verbose_name="fiche concernée",
    )
    status = models.CharField(
        "statut", max_length=12, choices=Status.choices, default=Status.NEW, db_index=True
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "retour"

    def __str__(self):
        return f"{self.get_category_display()} · {self.created_at:%d/%m/%Y}"
