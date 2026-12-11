"""Les 9 filtres combinables du catalogue public. Ils n'agissent jamais sur le calendrier."""

from dataclasses import dataclass

from django.db.models import Max, Min, Q
from django.db.models.functions import Coalesce
from django.utils import timezone

from .models import (
    AdmissionEvent,
    AdmissionOpportunity,
    City,
    Diploma,
    Domain,
    Institution,
    Level,
    PathwayType,
    Specialty,
)

APP = AdmissionEvent.Category.APPLICATION


def with_window(qs):
    return qs.annotate(
        open_date=Min(
            "events__start", filter=Q(events__category=APP, events__kind=AdmissionEvent.Kind.OPEN)
        ),
        close_date=Max(
            Coalesce("events__end", "events__start"),
            filter=Q(events__category=APP, events__kind=AdmissionEvent.Kind.CLOSE),
        ),
    )


STATE_CHOICES = [("open", "Ouverte"), ("upcoming", "À venir"), ("closed", "Clôturée")]


@dataclass
class Filter:
    key: str
    label: str
    choices: list


def filter_definitions():
    refs = lambda model: [(o.slug, o.name) for o in model.objects.all()]  # noqa: E731
    levels = [(str(v), label) for v, label in Level.choices if v >= 1]
    return [
        Filter("domaine", "Domaine", refs(Domain)),
        Filter("niveau", "Niveau de parcours", levels),
        Filter("diplome", "Diplôme", refs(Diploma)),
        Filter("specialite", "Spécialité", refs(Specialty)),
        Filter("integration", "Année d'intégration", levels),
        Filter("voie", "Type d'admission", [c for c in PathwayType.choices if c[0]]),
        Filter("ville", "Ville", refs(City)),
        Filter("etat", "État de la campagne", STATE_CHOICES),
        Filter("statut", "Établissement", list(Institution.Sector.choices)),
    ]


def _int(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def apply_filters(qs, params, today=None):
    """Applique les filtres présents dans params ; les valeurs inconnues sont ignorées."""
    today = today or timezone.localdate()
    active = {}
    if v := params.get("domaine"):
        qs, active["domaine"] = qs.filter(program__domain__slug=v), v
    if (n := _int(params.get("niveau"))) is not None:
        qs, active["niveau"] = qs.filter(accepted_levels__contains=[n]), str(n)
    if v := params.get("diplome"):
        qs, active["diplome"] = qs.filter(accepted_diplomas__slug=v), v
    if v := params.get("specialite"):
        qs, active["specialite"] = qs.filter(accepted_specialties__slug=v), v
    if (n := _int(params.get("integration"))) is not None:
        qs, active["integration"] = qs.filter(entry_level=n), str(n)
    if (v := params.get("voie")) in PathwayType.values and v:
        qs, active["voie"] = qs.filter(pathway=v), v
    if v := params.get("ville"):
        qs, active["ville"] = qs.filter(program__institution__city__slug=v), v
    if (v := params.get("statut")) in Institution.Sector.values:
        qs, active["statut"] = qs.filter(program__institution__sector=v), v
    qs = with_window(qs)
    state = params.get("etat")
    if state == "closed":
        qs, active["etat"] = qs.filter(close_date__lt=today), state
    elif state == "upcoming":
        qs, active["etat"] = qs.filter(open_date__gt=today), state
    elif state == "open":
        qs = qs.filter(
            Q(open_date__lte=today) | Q(open_date__isnull=True, close_date__isnull=False)
        )
        qs, active["etat"] = qs.exclude(close_date__lt=today), state
    if q := params.get("q", "").strip()[:80]:
        qs = qs.filter(
            Q(official_title__icontains=q)
            | Q(program__title__icontains=q)
            | Q(program__institution__name__icontains=q)
            | Q(program__institution__acronym__iexact=q)
        )
        active["q"] = q
    return qs.distinct(), active


def base_queryset():
    return AdmissionOpportunity.objects.select_related(
        "program__institution__city", "program__domain", "program__specialty", "campaign"
    ).prefetch_related("events")
