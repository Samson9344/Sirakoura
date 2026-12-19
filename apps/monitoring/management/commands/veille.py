"""Lance la veille tout de suite, sans attendre l'ordonnanceur (utile en local)."""

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from apps.monitoring.models import MonitoringSettings, PdfCandidate, SourceWatch
from apps.monitoring.services import analyse_pdf, check_source, due_sources


class Command(BaseCommand):
    help = (
        "Vérifie maintenant les pages surveillées puis lit les PDF candidats. "
        "Rien n'est publié : les changements deviennent des propositions à valider dans /gestion/."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--toutes", action="store_true", help="toutes les sources actives, même pas encore dues"
        )
        parser.add_argument("--source", type=int, help="une seule source (identifiant)")
        parser.add_argument("--limite", type=int, default=30, help="nombre maximal de pages (30)")
        parser.add_argument(
            "--pdfs", type=int, default=20, help="nombre maximal de PDF à lire (20)"
        )

    def handle(self, *args, **opts):
        config = MonitoringSettings.load()
        if not config.enabled:
            raise CommandError(
                "La veille est éteinte. Activez-la dans /gestion/veille/ "
                "(interrupteur), puis relancez."
            )
        fetcher = settings.MONITORING_FETCHER.rsplit(".", 1)[-1]
        analyzer = settings.MONITORING_ANALYZER.rsplit(".", 1)[-1]
        self.stdout.write(f"Lecteur : {fetcher} · Analyse : {analyzer}")
        if fetcher.startswith("Fake"):
            self.stdout.write(
                self.style.WARNING(
                    "Lecteur factice : aucune page réelle ne sera lue. "
                    "Pour la veille réelle, mettez "
                    "MONITORING_FETCHER=apps.monitoring.adapters.fetchers.HttpFetcher dans .env."
                )
            )
        if opts["source"]:
            watches = SourceWatch.objects.filter(source_id=opts["source"])
            sources = [w.source_id for w in watches]
            if not sources:
                raise CommandError("Aucune surveillance pour cette source.")
        elif opts["toutes"]:
            sources = list(
                SourceWatch.objects.filter(is_active=True)
                .order_by("priority")
                .values_list("source_id", flat=True)[: opts["limite"]]
            )
        else:
            sources = [w.source_id for w in due_sources(timezone.now(), opts["limite"])]

        totals: dict = {}
        for source_id in sources:
            job = check_source(source_id, trigger="manual")
            totals[job.status] = totals.get(job.status, 0) + 1
            self.stdout.write(f"  [{job.get_status_display()}] {job.source} : {job.message}")

        pdfs = PdfCandidate.objects.filter(status=PdfCandidate.Status.CANDIDATE)[: opts["pdfs"]]
        for pdf in pdfs:
            job = analyse_pdf(pdf.pk)
            totals[job.status] = totals.get(job.status, 0) + 1
            self.stdout.write(f"  [{job.get_status_display()}] PDF {pdf.url} : {job.message}")

        summary = ", ".join(f"{n} {s}" for s, n in sorted(totals.items())) or "rien à vérifier"
        self.stdout.write(self.style.SUCCESS(f"Terminé : {summary}."))
        self.stdout.write("Les propositions attendent une relecture dans /gestion/veille/.")
