"""Veille : sources surveillées, tâches, instantanés, PDF candidats, propositions, consommation.

La veille est contrôlée par l'administration : interrupteur global éteint par défaut, fréquence
choisie par source (aucun intervalle universel codé en dur), plafonds de concurrence et de
consommation, et jamais de modification critique sans validation humaine.
"""

from datetime import timedelta

from django.conf import settings
from django.db import models
from django.utils import timezone


class MonitoringSettings(models.Model):
    """Paramètres non secrets de la veille (une seule ligne)."""

    enabled = models.BooleanField("veille active", default=False)
    max_checks_per_run = models.PositiveSmallIntegerField(
        "sources lancées par passage de l'ordonnanceur", default=5
    )
    failure_cooldown_after = models.PositiveSmallIntegerField(
        "échecs consécutifs avant refroidissement", default=3
    )
    cooldown_hours = models.PositiveSmallIntegerField("durée du refroidissement (h)", default=24)
    page_relevance_threshold = models.PositiveSmallIntegerField(
        "seuil de pertinence d'une page modifiée (0-100)", default=40
    )
    pdf_relevance_threshold = models.PositiveSmallIntegerField(
        "seuil de pertinence d'un PDF (0-100)", default=50
    )
    analyzer_enabled = models.BooleanField("analyse approfondie (DeepSeek) activée", default=False)
    analyzer_daily_call_limit = models.PositiveIntegerField("appels d'analyse par jour", default=0)
    discovery_enabled = models.BooleanField("découverte externe activée", default=False)
    search_daily_call_limit = models.PositiveIntegerField(
        "requêtes de recherche par jour", default=0
    )
    auto_apply_non_critical = models.BooleanField(
        "appliquer automatiquement les changements non critiques", default=False
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "paramètres de veille"

    def __str__(self):
        return "Paramètres de veille"

    @classmethod
    def load(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj


class SourceWatch(models.Model):
    """Configuration de surveillance d'une source enregistrée."""

    class Method(models.TextChoices):
        FEED = "feed", "API, flux RSS ou sitemap"
        HTTP = "http", "Page HTTP (requête conditionnelle)"
        BROWSER = "browser", "Navigateur automatisé (dernier recours)"

    source = models.OneToOneField(
        "provenance.SourceRecord", on_delete=models.CASCADE, related_name="watch"
    )
    is_active = models.BooleanField("surveillance active", default=False)
    frequency_hours = models.PositiveIntegerField(
        "fréquence (heures)",
        null=True,
        blank=True,
        help_text="Choisie par l'équipe. Sans fréquence, la source n'est vérifiée qu'à la main.",
    )
    priority = models.PositiveSmallIntegerField("priorité (1 = la plus haute)", default=5)
    method = models.CharField("méthode", max_length=8, choices=Method.choices, default=Method.HTTP)
    next_check_at = models.DateTimeField(
        "prochaine vérification", null=True, blank=True, db_index=True
    )
    last_checked_at = models.DateTimeField("dernière vérification", null=True, blank=True)
    last_result = models.CharField("dernier résultat", max_length=24, blank=True)
    last_http_status = models.PositiveSmallIntegerField(null=True, blank=True)
    consecutive_failures = models.PositiveSmallIntegerField(default=0)
    cooldown_until = models.DateTimeField(null=True, blank=True)
    etag = models.CharField(max_length=300, blank=True)
    last_modified = models.CharField(max_length=100, blank=True)
    content_hash = models.CharField(max_length=64, blank=True)
    suggested_frequency_hours = models.PositiveIntegerField(
        "fréquence suggérée (jamais appliquée seule)", null=True, blank=True
    )

    class Meta:
        ordering = ["priority", "next_check_at"]
        verbose_name = "surveillance de source"

    def __str__(self):
        return f"Veille · {self.source}"

    def schedule_next(self, now=None):
        now = now or timezone.now()
        self.next_check_at = (
            now + timedelta(hours=self.frequency_hours) if self.frequency_hours else None
        )

    @property
    def in_cooldown(self):
        return bool(self.cooldown_until and self.cooldown_until > timezone.now())


class MonitoringJob(models.Model):
    class Kind(models.TextChoices):
        CHECK = "check", "Vérification de source"
        PDF = "pdf", "Analyse de PDF"
        DISCOVERY = "discovery", "Découverte externe"

    class Status(models.TextChoices):
        PENDING = "pending", "En attente"
        RUNNING = "running", "En cours"
        DONE = "done", "Terminée"
        NO_CHANGE = "no_change", "Aucun changement"
        FILTERED = "filtered", "Filtrée / non pertinente"
        VALIDATION = "validation", "Validation requise"
        DEFERRED = "deferred", "Différée"
        FAILED = "failed", "En échec"

    kind = models.CharField(max_length=10, choices=Kind.choices)
    source = models.ForeignKey(
        "provenance.SourceRecord",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="jobs",
    )
    status = models.CharField(
        max_length=12, choices=Status.choices, default=Status.PENDING, db_index=True
    )
    trigger = models.CharField("déclenchement", max_length=12, default="schedule")
    attempts = models.PositiveSmallIntegerField(default=0)
    http_status = models.PositiveSmallIntegerField(null=True, blank=True)
    bytes_received = models.PositiveIntegerField(default=0)
    content_hash = models.CharField(max_length=64, blank=True)
    relevance_score = models.PositiveSmallIntegerField(null=True, blank=True)
    analyzer_called = models.BooleanField(default=False)
    message = models.CharField(max_length=300, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "tâche de veille"

    def __str__(self):
        return f"{self.get_kind_display()} · {self.get_status_display()}"

    @property
    def duration_ms(self):
        if self.started_at and self.finished_at:
            return int((self.finished_at - self.started_at).total_seconds() * 1000)
        return None


class FetchSnapshot(models.Model):
    source = models.ForeignKey(
        "provenance.SourceRecord", on_delete=models.CASCADE, related_name="snapshots"
    )
    fetched_at = models.DateTimeField(auto_now_add=True)
    http_status = models.PositiveSmallIntegerField()
    etag = models.CharField(max_length=300, blank=True)
    last_modified = models.CharField(max_length=100, blank=True)
    content_hash = models.CharField(max_length=64, blank=True)
    size = models.PositiveIntegerField(default=0)
    text = models.TextField("texte utile normalisé", blank=True)

    class Meta:
        ordering = ["-fetched_at"]
        verbose_name = "instantané"

    def __str__(self):
        return f"{self.source} · {self.fetched_at:%d/%m/%Y %H:%M}"


class PdfCandidate(models.Model):
    class Status(models.TextChoices):
        CANDIDATE = "candidate", "Candidat"
        BELOW = "below", "Sous le seuil"
        ANALYSED = "analysed", "Analysé"
        REVIEW = "review", "Revue légère"

    url = models.URLField(max_length=600, unique=True, help_text="URL normalisée")
    source = models.ForeignKey(
        "provenance.SourceRecord", on_delete=models.CASCADE, related_name="pdf_candidates"
    )
    context = models.CharField("contexte de découverte", max_length=300, blank=True)
    score = models.PositiveSmallIntegerField(default=0)
    reasons = models.JSONField(default=list, blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.CANDIDATE)
    content_hash = models.CharField(max_length=64, blank=True)
    size = models.PositiveIntegerField(null=True, blank=True)
    discovered_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-score", "-discovered_at"]
        verbose_name = "PDF candidat"

    def __str__(self):
        return self.url


class UpdateProposal(models.Model):
    class Kind(models.TextChoices):
        FIELD = "field", "Modification d'un champ"
        EVENT = "event", "Date du calendrier"
        NEW_OPPORTUNITY = "new_opportunity", "Nouvelle opportunité"
        NEW_SOURCE = "new_source", "Nouvelle source"
        PAGE_CHANGED = "page_changed", "Page modifiée à relire"

    class Status(models.TextChoices):
        PENDING = "pending", "À examiner"
        ACCEPTED = "accepted", "Acceptée"
        CORRECTED = "corrected", "Acceptée avec correction"
        REJECTED = "rejected", "Rejetée"
        AUTO = "auto", "Appliquée automatiquement (non critique)"

    kind = models.CharField(max_length=16, choices=Kind.choices)
    opportunity = models.ForeignKey(
        "catalog.AdmissionOpportunity",
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="proposals",
    )
    source = models.ForeignKey(
        "provenance.SourceRecord",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="proposals",
    )
    job = models.ForeignKey(
        MonitoringJob, null=True, blank=True, on_delete=models.SET_NULL, related_name="proposals"
    )
    field_name = models.CharField(max_length=60, blank=True)
    old_value = models.JSONField(null=True, blank=True)
    new_value = models.JSONField(null=True, blank=True)
    is_critical = models.BooleanField(default=True)
    evidence = models.TextField("extrait justificatif", blank=True)
    evidence_location = models.CharField("page / section", max_length=60, blank=True)
    has_conflict = models.BooleanField("contradiction entre sources", default=False)
    summary = models.CharField(max_length=300, blank=True)
    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.PENDING, db_index=True
    )
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    decided_at = models.DateTimeField(null=True, blank=True)
    decision_note = models.CharField(max_length=300, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-has_conflict", "-is_critical", "-created_at"]
        verbose_name = "proposition de mise à jour"

    def __str__(self):
        return self.summary or f"{self.get_kind_display()} · {self.field_name}"


class DiscoveryQueryGroup(models.Model):
    name = models.CharField("nom", max_length=120)
    queries = models.TextField("requêtes (une par ligne)")
    is_active = models.BooleanField("active", default=False)
    frequency_days = models.PositiveSmallIntegerField("fréquence (jours)", null=True, blank=True)
    max_results = models.PositiveSmallIntegerField("résultats par requête", default=5)
    next_run_at = models.DateTimeField(null=True, blank=True)
    last_run_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "groupe de requêtes de découverte"

    def __str__(self):
        return self.name

    def query_list(self):
        return [q.strip() for q in self.queries.splitlines() if q.strip()]


class DiscoveryLead(models.Model):
    """Piste trouvée par un moteur de recherche : jamais une preuve, toujours à vérifier."""

    group = models.ForeignKey(
        DiscoveryQueryGroup, null=True, on_delete=models.SET_NULL, related_name="leads"
    )
    url = models.URLField(max_length=600, unique=True)
    title = models.CharField(max_length=300, blank=True)
    snippet = models.TextField(blank=True)
    query = models.CharField(max_length=300, blank=True)
    status = models.CharField(
        max_length=10,
        default="new",
        choices=[("new", "Nouvelle"), ("kept", "Retenue"), ("ignored", "Ignorée")],
    )
    found_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-found_at"]
        verbose_name = "piste de découverte"

    def __str__(self):
        return self.title or self.url


class ProviderUsage(models.Model):
    provider = models.CharField(max_length=30)
    day = models.DateField(default=timezone.localdate)
    calls = models.PositiveIntegerField(default=0)
    tokens_in = models.PositiveIntegerField(default=0)
    tokens_out = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["-day", "provider"]
        verbose_name = "consommation fournisseur"
        constraints = [
            models.UniqueConstraint(fields=["provider", "day"], name="one_usage_row_per_day")
        ]

    def __str__(self):
        return f"{self.provider} · {self.day}"
