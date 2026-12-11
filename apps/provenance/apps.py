from django.apps import AppConfig


class ProvenanceConfig(AppConfig):
    name = "apps.provenance"
    label = "provenance"
    verbose_name = "Provenance"

    def ready(self):
        from . import signals

        signals.connect_cleanup()
