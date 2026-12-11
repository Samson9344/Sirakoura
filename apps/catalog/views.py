from django.core.paginator import Paginator
from django.http import Http404
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.views.decorators.http import require_GET

from apps.provenance.models import FieldStatus, provenance_map
from apps.students.relevance import relevance_for

from . import filters
from .calendar import CATEGORY_META, month_grid, parse_month, public_events
from .models import CAMPAIGN_STATES, AdmissionEvent, AdmissionOpportunity
from .rules import TRACKED_OPPORTUNITY_FIELDS


def _can_personalise(user):
    """Seuls les étudiants connectés voient l'interrupteur « Personnaliser »."""
    return user.is_authenticated and not user.is_staff


def _calendar_context(request):
    first = parse_month(request.GET.get("mois"))
    can_personalise = _can_personalise(request.user)
    personalised = can_personalise and request.GET.get("perso") == "1"
    scores = {}

    def annotate(events):
        if not personalised:
            return
        missing = {
            e.opportunity_id: e.opportunity for e in events if e.opportunity_id not in scores
        }
        scores.update(relevance_for(request.user, missing.values()))
        for e in events:
            e.relevance = scores.get(e.opportunity_id)

    grid = month_grid(first, annotate=annotate)
    selected = None
    if (event_id := request.GET.get("evenement", "")).isdigit():
        selected = (
            public_events(first.replace(year=first.year - 5), first.replace(year=first.year + 5))
            .filter(pk=int(event_id))
            .first()
        )
        if selected is not None:
            annotate([selected])
    return {
        "cal": grid,
        "selected_event": selected,
        "categories": AdmissionEvent.Category.choices,
        "category_meta": CATEGORY_META,
        "can_personalise": can_personalise,
        "personalised": personalised,
        "has_profile": bool(scores) or (personalised and _has_profile(request.user)),
    }


def _has_profile(user):
    return hasattr(user, "profile") or hasattr(user, "preferences")


def _cards(qs, today):
    return [(o, o.campaign_state(today)) for o in qs]


@require_GET
def home(request):
    today = timezone.localdate()
    upcoming = filters.with_window(filters.base_queryset().public()).order_by("-published_at")[:6]
    context = _calendar_context(request)
    context.update({"cards": _cards(upcoming, today), "states": CAMPAIGN_STATES})
    return render(request, "core/home.html", context)


@require_GET
def calendar_view(request):
    return render(request, "catalog/calendar.html", _calendar_context(request))


@require_GET
def catalogue(request):
    today = timezone.localdate()
    qs, active = filters.apply_filters(filters.base_queryset().public(), request.GET, today)
    page = Paginator(qs.order_by("close_date", "official_title"), 12).get_page(
        request.GET.get("page")
    )
    params = request.GET.copy()
    params.pop("page", None)
    return render(
        request,
        "catalog/catalogue.html",
        {
            "page": page,
            "cards": _cards(page.object_list, today),
            "states": CAMPAIGN_STATES,
            "filters": filters.filter_definitions(),
            "active": active,
            "querystring": params.urlencode(),
        },
    )


@require_GET
def history(request):
    today = timezone.localdate()
    qs = filters.with_window(filters.base_queryset().historic()).order_by(
        "-campaign__year", "official_title"
    )
    page = Paginator(qs, 12).get_page(request.GET.get("page"))
    return render(
        request,
        "catalog/history.html",
        {"page": page, "cards": _cards(page.object_list, today), "states": CAMPAIGN_STATES},
    )


@require_GET
def opportunity(request, slug, year):
    opp = get_object_or_404(
        filters.base_queryset().prefetch_related(
            "accepted_diplomas", "accepted_specialties", "sources"
        ),
        slug=slug,
        campaign__year=year,
    )
    if opp.status not in (
        AdmissionOpportunity.Status.PUBLISHED,
        AdmissionOpportunity.Status.EXPIRED,
    ):
        raise Http404
    provenance = provenance_map(opp)
    tracked = [(key, label, provenance.get(key)) for key, label in TRACKED_OPPORTUNITY_FIELDS]
    is_saved = request.user.is_authenticated and opp.saved_by.filter(user=request.user).exists()
    return render(
        request,
        "catalog/opportunity.html",
        {
            "opp": opp,
            "is_saved": is_saved,
            "state": opp.campaign_state(),
            "states": CAMPAIGN_STATES,
            "events": list(opp.events.all()),
            "tracked": tracked,
            "provenance": provenance,
            "FieldStatus": FieldStatus,
            "category_meta": CATEGORY_META,
            "levels": [
                lbl
                for v, lbl in AdmissionOpportunity._meta.get_field("entry_level").choices
                if v in (opp.accepted_levels or [])
            ],
        },
    )
