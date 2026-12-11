"""Tâches de veille. File « light » pour l'ordonnanceur, « heavy » pour la collecte."""

import logging

from procrastinate import RetryStrategy
from procrastinate.contrib.django import app

logger = logging.getLogger(__name__)


@app.periodic(cron="*/10 * * * *")
@app.task(queue="light", queueing_lock="monitoring_scheduler", pass_context=False)
def scheduler(timestamp: int | None = None) -> int:
    """Toutes les 10 minutes : confie aux workers les sources dont l'échéance est atteinte.

    Ce rythme n'est pas une fréquence métier : chaque source garde la fréquence choisie par
    l'équipe ; l'ordonnanceur ne fait que regarder qui est dû.
    """
    from .services import schedule, schedule_pdfs

    return schedule() + schedule_pdfs()


@app.task(
    queue="heavy", pass_context=False, retry=RetryStrategy(max_attempts=2, exponential_wait=30)
)
def check_source(source_id: int, trigger: str = "schedule") -> str:
    from .services import check_source as run

    return run(source_id, trigger).status


@app.task(
    queue="heavy", pass_context=False, retry=RetryStrategy(max_attempts=2, exponential_wait=30)
)
def analyse_pdf(pdf_id: int) -> str:
    from .services import analyse_pdf as run

    return run(pdf_id).status


@app.periodic(cron="30 4 * * *")
@app.task(queue="light", queueing_lock="monitoring_discovery", pass_context=False)
def discovery(timestamp: int | None = None) -> int:
    from django.utils import timezone

    from .models import DiscoveryQueryGroup
    from .services import run_discovery

    groups = DiscoveryQueryGroup.objects.filter(
        is_active=True, frequency_days__isnull=False, next_run_at__lte=timezone.now()
    )
    return sum(1 for g in groups if run_discovery(g.pk))
