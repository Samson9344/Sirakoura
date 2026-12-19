"""Catalogue : établissements, formations, campagnes, opportunités et événements.

Règles du cahier des charges encodées ici :
- une opportunité n'est publique que si elle est publiée ;
- aucune date n'est recopiée d'une campagne à l'autre (pas de duplication automatique) ;
- l'intitulé officiel est toujours conservé à côté du type de voie normalisé.
"""

from datetime import date, datetime, time

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.urls import reverse
from django.utils import timezone
from django.utils.text import slugify

# ---------------------------------------------------------------- Référentiels


class Reference(models.Model):
    name = models.CharField("libellé", max_length=120, unique=True)
    slug = models.SlugField(max_length=120, unique=True)
    order = models.PositiveSmallIntegerField("ordre", default=100)

    class Meta:
        abstract = True
        ordering = ["order", "name"]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)[:120]
        super().save(*args, **kwargs)


class Domain(Reference):
    class Meta(Reference.Meta):
        verbose_name = "domaine"


class Diploma(Reference):
    """BTS, DUT, DEUG, DEUST, Licence, Master…"""

    class Meta(Reference.Meta):
        verbose_name = "diplôme"


class Specialty(Reference):
    domain = models.ForeignKey(
        Domain,
        on_delete=models.PROTECT,
        related_name="specialties",
        null=True,
        blank=True,
        verbose_name="domaine",
    )

    class Meta(Reference.Meta):
        verbose_name = "spécialité"


class City(Reference):
    class Meta(Reference.Meta):
        verbose_name = "ville"
        verbose_name_plural = "villes"


class Level(models.IntegerChoices):
    """Niveaux d'études après le bac."""

    BAC = 0, "Bac"
    BAC1 = 1, "Bac+1"
    BAC2 = 2, "Bac+2"
    BAC3 = 3, "Bac+3"
    BAC4 = 4, "Bac+4"
    BAC5 = 5, "Bac+5"


# ---------------------------------------------------------------- Établissements et formations


class Institution(models.Model):
    class Sector(models.TextChoices):
        PUBLIC = "public", "Public"
        PRIVATE = "private", "Privé"

    class Recognition(models.TextChoices):
        UNKNOWN = "unknown", "À vérifier"
        RECOGNISED = "recognised", "Reconnu par l'État"
        NOT_RECOGNISED = "not_recognised", "Non reconnu"
        NOT_APPLICABLE = "na", "Non applicable (établissement public)"

    name = models.CharField("nom officiel", max_length=200)
    acronym = models.CharField("sigle", max_length=30, blank=True)
    slug = models.SlugField(max_length=200, unique=True)
    city = models.ForeignKey(City, on_delete=models.PROTECT, verbose_name="ville")
    sector = models.CharField("statut", max_length=10, choices=Sector.choices)
    website = models.URLField("site officiel", blank=True)
    recognition = models.CharField(
        "reconnaissance", max_length=16, choices=Recognition.choices, default=Recognition.UNKNOWN
    )
    is_demo = models.BooleanField("donnée fictive de démonstration", default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "établissement"

    def __str__(self):
        return f"{self.acronym} · {self.name}" if self.acronym else self.name

    @property
    def short_name(self):
        return self.acronym or self.name


class Program(models.Model):
    class Accreditation(models.TextChoices):
        UNKNOWN = "unknown", "À vérifier"
        ACCREDITED = "accredited", "Accréditée"
        NOT_ACCREDITED = "not_accredited", "Non accréditée"
        NOT_APPLICABLE = "na", "Non applicable"

    institution = models.ForeignKey(
        Institution, on_delete=models.CASCADE, related_name="programs", verbose_name="établissement"
    )
    title = models.CharField("intitulé", max_length=200)
    level = models.PositiveSmallIntegerField("niveau délivré", choices=Level.choices)
    domain = models.ForeignKey(Domain, on_delete=models.PROTECT, verbose_name="domaine")
    specialty = models.ForeignKey(
        Specialty, on_delete=models.PROTECT, null=True, blank=True, verbose_name="spécialité"
    )
    accreditation = models.CharField(
        "accréditation", max_length=16, choices=Accreditation.choices, default=Accreditation.UNKNOWN
    )
    accreditation_start = models.DateField("accréditée depuis", null=True, blank=True)
    accreditation_end = models.DateField("accréditée jusqu'au", null=True, blank=True)

    class Meta:
        ordering = ["institution__name", "title"]
        verbose_name = "formation"

    def __str__(self):
        return f"{self.title} ({self.institution.short_name})"


# ---------------------------------------------------------------- Campagnes et opportunités


class Campaign(models.Model):
    """Session d'admission d'une année. Les campagnes passées restent consultables."""

    label = models.CharField(
        "libellé", max_length=60, unique=True, help_text="Par exemple « 2026-2027 »."
    )
    year = models.PositiveSmallIntegerField("année de rentrée")
    is_archived = models.BooleanField(
        "historique",
        default=False,
        help_text="Une campagne historique n'apparaît plus dans le catalogue courant.",
    )
    is_demo = models.BooleanField(
        "campagne de démonstration",
        default=False,
        help_text="Les campagnes fictives ne partagent jamais l'année d'une campagne réelle.",
    )

    class Meta:
        ordering = ["-year"]
        verbose_name = "campagne"
        constraints = [
            models.UniqueConstraint(fields=["year", "is_demo"], name="campaign_year_demo"),
        ]

    def __str__(self):
        return self.label


class PathwayType(models.TextChoices):
    """Les six voies distinguées par le cahier des charges ; elles ne sont pas interchangeables."""

    CONCOURS = "concours", "Concours parallèle"
    DOSSIER = "dossier", "Admission sur dossier"
    TITRE = "titre", "Admission sur titre"
    PASSERELLE = "passerelle", "Passerelle"
    TRANSFERT = "transfert", "Transfert"
    DIRECTE = "directe", "Admission directe en année supérieure"
    NON_CLASSE = "", "Non classé (intitulé officiel seul)"


class OpportunityQuerySet(models.QuerySet):
    def published(self):
        return self.filter(status=AdmissionOpportunity.Status.PUBLISHED)

    def public(self):
        """Publiées et rattachées à une campagne courante."""
        return self.published().filter(campaign__is_archived=False)

    def historic(self):
        return self.filter(
            Q(campaign__is_archived=True) | Q(status=AdmissionOpportunity.Status.EXPIRED)
        ).exclude(
            status__in=[
                AdmissionOpportunity.Status.DRAFT,
                AdmissionOpportunity.Status.REVIEW,
                AdmissionOpportunity.Status.ARCHIVED,
            ]
        )


class AdmissionOpportunity(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "Brouillon"
        REVIEW = "review", "En vérification"
        PUBLISHED = "published", "Publiée"
        EXPIRED = "expired", "Expirée"
        ARCHIVED = "archived", "Archivée"

    class FeeKind(models.TextChoices):
        UNKNOWN = "unknown", "Non communiqué"
        NONE = "none", "Aucun frais"
        AMOUNT = "amount", "Montant indiqué"
        NOT_APPLICABLE = "na", "Non applicable"

    program = models.ForeignKey(
        Program, on_delete=models.CASCADE, related_name="opportunities", verbose_name="formation"
    )
    campaign = models.ForeignKey(
        Campaign, on_delete=models.PROTECT, related_name="opportunities", verbose_name="campagne"
    )
    official_title = models.CharField(
        "intitulé officiel", max_length=250, help_text="Tel qu'écrit par l'établissement."
    )
    pathway = models.CharField(
        "type de voie",
        max_length=12,
        choices=PathwayType.choices,
        blank=True,
        help_text="À n'attribuer que s'il est justifié.",
    )
    slug = models.SlugField(max_length=200)
    entry_level = models.PositiveSmallIntegerField(
        "année d'intégration", choices=Level.choices, null=True, blank=True
    )
    accepted_levels = models.JSONField(
        "niveaux acceptés", default=list, blank=True, help_text="Liste de niveaux (2 = Bac+2…)."
    )
    accepted_diplomas = models.ManyToManyField(
        Diploma, blank=True, verbose_name="diplômes acceptés"
    )
    accepted_specialties = models.ManyToManyField(
        Specialty,
        blank=True,
        related_name="accepting_opportunities",
        verbose_name="spécialités recevables",
    )
    conditions = models.TextField("conditions d'accès", blank=True)
    selection_steps = models.TextField("étapes de sélection", blank=True)
    fee_kind = models.CharField(
        "frais", max_length=8, choices=FeeKind.choices, default=FeeKind.UNKNOWN
    )
    fee_amount = models.DecimalField(
        "montant (MAD)", max_digits=9, decimal_places=2, null=True, blank=True
    )
    fee_note = models.CharField("nature des frais", max_length=200, blank=True)
    documents = models.TextField("pièces demandées", blank=True)
    apply_url = models.URLField("lien officiel de candidature", blank=True)
    status = models.CharField(
        "publication", max_length=10, choices=Status.choices, default=Status.DRAFT, db_index=True
    )
    last_verified_at = models.DateTimeField("dernière vérification", null=True, blank=True)
    last_verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    published_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = OpportunityQuerySet.as_manager()

    class Meta:
        ordering = ["program__institution__name", "official_title"]
        verbose_name = "opportunité d'admission"
        verbose_name_plural = "opportunités d'admission"
        constraints = [
            models.UniqueConstraint(fields=["slug", "campaign"], name="opportunity_slug_campaign"),
        ]

    def __str__(self):
        return f"{self.official_title} · {self.campaign}"

    def save(self, *args, **kwargs):
        if not self.slug:
            base = f"{self.program.institution.short_name}-{self.official_title}"
            self.slug = slugify(base)[:190]
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("catalog:opportunity", args=[self.slug, self.campaign.year])

    @property
    def institution(self):
        return self.program.institution

    @property
    def is_demo(self):
        return self.program.institution.is_demo

    @property
    def is_historic(self):
        return self.campaign.is_archived or self.status == self.Status.EXPIRED

    def application_window(self):
        """(ouverture, clôture) des candidatures, d'après les événements validés."""
        events = [e for e in self.events.all() if e.category == AdmissionEvent.Category.APPLICATION]
        opens = min((e.start for e in events if e.kind == AdmissionEvent.Kind.OPEN), default=None)
        closes = max(
            (e.end_or_start for e in events if e.kind == AdmissionEvent.Kind.CLOSE), default=None
        )
        return opens, closes

    def campaign_state(self, today=None):
        """ouverte, à venir, clôturée ou historique — jamais déduit d'une campagne passée."""
        if self.is_historic:
            return "historic"
        today = today or timezone.localdate()
        opens, closes = self.application_window()
        if closes and closes < today:
            return "closed"
        if opens and opens > today:
            return "upcoming"
        if opens or closes:
            return "open"
        return "unknown"


CAMPAIGN_STATES = {
    "open": "Candidatures ouvertes",
    "upcoming": "À venir",
    "closed": "Clôturée",
    "historic": "Historique",
    "unknown": "Dates non communiquées",
}


class AdmissionEvent(models.Model):
    class Category(models.TextChoices):
        APPLICATION = "application", "Candidatures"
        EXAM = "exam", "Examens et sélections"
        RESULTS = "results", "Résultats"
        ENROLMENT = "enrolment", "Inscriptions et confirmations"

    class Kind(models.TextChoices):
        OPEN = "open", "Ouverture"
        CLOSE = "close", "Clôture / date limite"
        OTHER = "other", "Autre"

    class Validation(models.TextChoices):
        VERIFIED = "verified", "Vérifié"
        TO_CHECK = "to_check", "À vérifier"

    opportunity = models.ForeignKey(
        AdmissionOpportunity,
        on_delete=models.CASCADE,
        related_name="events",
        verbose_name="opportunité",
    )
    category = models.CharField("catégorie", max_length=12, choices=Category.choices)
    kind = models.CharField("nature", max_length=6, choices=Kind.choices, default=Kind.OTHER)
    title = models.CharField("intitulé", max_length=200)
    start = models.DateField("date")
    end = models.DateField("jusqu'au", null=True, blank=True)
    at_time = models.TimeField(
        "heure précise", null=True, blank=True, help_text="Vide = échéance « jour entier »."
    )
    details = models.TextField("informations utiles", blank=True)
    validation = models.CharField(
        "validation", max_length=10, choices=Validation.choices, default=Validation.TO_CHECK
    )
    source = models.ForeignKey(
        "provenance.SourceRecord",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="events",
        verbose_name="source",
    )
    is_expired = models.BooleanField("expiré", default=False, db_index=True)

    class Meta:
        ordering = ["start", "at_time"]
        verbose_name = "événement"
        constraints = [
            models.CheckConstraint(
                condition=Q(end__isnull=True) | Q(end__gte=models.F("start")),
                name="event_end_after_start",
            ),
        ]

    def __str__(self):
        return f"{self.start:%d/%m/%Y} · {self.title}"

    @property
    def end_or_start(self) -> date:
        return self.end or self.start

    def deadline(self) -> datetime:
        """Instant après lequel l'événement est passé, dans le fuseau du site."""
        moment = self.at_time or time(23, 59, 59)
        return timezone.make_aware(datetime.combine(self.end_or_start, moment))

    def is_past(self, now=None) -> bool:
        return (now or timezone.now()) > self.deadline()
