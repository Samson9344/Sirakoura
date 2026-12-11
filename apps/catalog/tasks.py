import logging

from procrastinate.contrib.django import app

logger = logging.getLogger(__name__)


@app.periodic(cron="5 0 * * *")
@app.task(queue="light", queueing_lock="expire_past_events", pass_context=False)
def expire_past_events(timestamp: int | None = None) -> dict:
    """Chaque nuit : événements passés marqués expirés, opportunités terminées expirées."""
    from .services import expire_past

    result = expire_past()
    logger.info("expiration quotidienne", extra=result)
    return result
