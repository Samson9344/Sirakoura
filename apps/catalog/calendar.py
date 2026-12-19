"""Calendrier général : tous les événements publiés, sans filtrage par profil."""

import calendar as pycal
from dataclasses import dataclass, field
from datetime import date, timedelta

from django.utils import timezone

from .models import AdmissionEvent

MONTHS = [
    "janvier",
    "février",
    "mars",
    "avril",
    "mai",
    "juin",
    "juillet",
    "août",
    "septembre",
    "octobre",
    "novembre",
    "décembre",
]
WEEKDAYS = ["Lun", "Mar", "Mer", "Jeu", "Ven", "Sam", "Dim"]

CATEGORY_META = {
    "application": {"icon": "send", "short": "Candidatures"},
    "exam": {"icon": "pen", "short": "Examens"},
    "results": {"icon": "check", "short": "Résultats"},
    "enrolment": {"icon": "school", "short": "Inscriptions"},
}


@dataclass
class Day:
    date: date
    in_month: bool
    is_today: bool
    events: list = field(default_factory=list)


def parse_month(value, today=None):
    today = today or timezone.localdate()
    try:
        year, month = (int(x) for x in (value or "").split("-"))
        return date(year, month, 1)
    except (ValueError, TypeError):
        return today.replace(day=1)


def public_events(start, end):
    """Événements des opportunités publiées (campagnes courantes) qui touchent [start, end]."""
    return (
        AdmissionEvent.objects.filter(
            opportunity__status="published",
            opportunity__campaign__is_archived=False,
            start__lte=end,
        )
        .exclude(end__lt=start)
        .exclude(end__isnull=True, start__lt=start)
        .select_related("opportunity__program__institution", "opportunity__campaign")
        .prefetch_related("opportunity__accepted_diplomas", "opportunity__accepted_specialties")
        .order_by("start", "at_time", "pk")
    )


def month_grid(first: date, today=None, annotate=None):
    """annotate(events) peut enrichir les événements (personnalisation) sans en retirer aucun."""
    today = today or timezone.localdate()
    cal = pycal.Calendar(firstweekday=0)
    days = [
        Day(d, d.month == first.month, d == today)
        for d in cal.itermonthdates(first.year, first.month)
    ]
    by_date = {d.date: d for d in days}
    events = list(public_events(days[0].date, days[-1].date))
    if annotate:
        annotate(events)
    for event in events:
        current = max(event.start, days[0].date)
        last = min(event.end_or_start, days[-1].date)
        # Un intervalle n'est montré qu'à ses extrémités pour ne pas saturer la grille.
        for d in {current, last} if event.end else {current}:
            if d in by_date:
                by_date[d].events.append(event)
    weeks = [days[i : i + 7] for i in range(0, len(days), 7)]
    prev_month = (first - timedelta(days=1)).replace(day=1)
    next_month = (first + timedelta(days=32)).replace(day=1)
    return {
        "first": first,
        "label": f"{MONTHS[first.month - 1]} {first.year}",
        "weeks": weeks,
        "weekdays": WEEKDAYS,
        "prev": prev_month.strftime("%Y-%m"),
        "next": next_month.strftime("%Y-%m"),
        "current": first.strftime("%Y-%m"),
        "agenda": [d for d in days if d.in_month and d.events],
    }
