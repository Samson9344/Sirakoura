"""Tâches asynchrones du socle (Procrastinate).

Deux files sont utilisées : « light » (worker léger, concurrence > 1) et « heavy »
(worker lourd, une tâche à la fois). Les tâches de veille arriveront au lot E.
"""

import logging

from procrastinate.contrib.django import app

logger = logging.getLogger(__name__)


def on_app_ready(app_):  # appelé par Procrastinate au démarrage de Django
    return app_


@app.periodic(cron="17 3 * * *")
@app.task(queue="light", queueing_lock="purge_expired_tokens", pass_context=False)
def purge_expired_tokens(timestamp: int | None = None) -> int:
    """Supprime chaque nuit les liens d'activation expirés ou déjà utilisés."""
    from apps.accounts.models import ActivationToken

    deleted = ActivationToken.objects.purge()
    logger.info("purge des liens d'activation", extra={"deleted": deleted})
    return deleted
