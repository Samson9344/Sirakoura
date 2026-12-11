"""Adaptateurs des fournisseurs externes.

En local, tout est factice par défaut : aucun appel réseau, aucun coût. Les adaptateurs réels
n'agissent que si une clé est configurée ET si SIRAKOURA_ALLOW_BILLABLE=true ET si l'option est
activée dans les paramètres de veille. Sans cela ils refusent explicitement.
"""

from django.conf import settings
from django.utils.module_loading import import_string


class ProviderDisabled(Exception):
    """Le fournisseur n'est pas autorisé dans cette configuration."""


def get_fetcher():
    return import_string(settings.MONITORING_FETCHER)()


def get_analyzer():
    return import_string(settings.MONITORING_ANALYZER)()


def get_search():
    return import_string(settings.MONITORING_SEARCH)()
