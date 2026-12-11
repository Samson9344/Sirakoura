"""Supervision de la veille par l'équipe."""

from django import forms
from django.conf import settings
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.audit.models import AuditEvent
from apps.core.forms import CarnetFormMixin
from apps.monitoring import services
from apps.monitoring.models import (
    DiscoveryLead,
    DiscoveryQueryGroup,
    MonitoringJob,
    MonitoringSettings,
    PdfCandidate,
    ProviderUsage,
    SourceWatch,
    UpdateProposal,
)
from apps.provenance.models import SourceRecord

from .permissions import team_admin, team_member


class WatchForm(CarnetFormMixin, forms.ModelForm):
    class Meta:
        model = SourceWatch
        fields = ["is_active", "frequency_hours", "priority", "method"]

    def clean(self):
        data = super().clean()
        if data.get("is_active") and not data.get("frequency_hours"):
            self.add_error("frequency_hours", "Choisissez une fréquence pour activer la veille.")
        return data


class SettingsForm(CarnetFormMixin, forms.ModelForm):
    class Meta:
        model = MonitoringSettings
        fields = [
            "enabled",
            "max_checks_per_run",
            "failure_cooldown_after",
            "cooldown_hours",
            "page_relevance_threshold",
            "pdf_relevance_threshold",
            "analyzer_enabled",
            "analyzer_daily_call_limit",
            "discovery_enabled",
            "search_daily_call_limit",
            "auto_apply_non_critical",
        ]


class DiscoveryForm(CarnetFormMixin, forms.ModelForm):
    class Meta:
        model = DiscoveryQueryGroup
        fields = ["name", "queries", "is_active", "frequency_days", "max_results"]
        widgets = {"queries": forms.Textarea(attrs={"rows": 5})}


def enqueue(source_id, trigger):
    """Point d'entrée unique vers la file : la requête web ne collecte jamais elle-même."""
    services._enqueue_check(source_id, trigger)


@team_member
def overview(request):
    config = MonitoringSettings.load()
    jobs = MonitoringJob.objects.values("status").annotate(n=Count("pk"))
    return render(
        request,
        "backoffice/monitoring/overview.html",
        {
            "config": config,
            "job_counts": {j["status"]: j["n"] for j in jobs},
            "statuses": MonitoringJob.Status.choices,
            "watched": SourceWatch.objects.filter(is_active=True).count(),
            "in_error": SourceWatch.objects.filter(consecutive_failures__gt=0).count(),
            "disabled": SourceWatch.objects.filter(is_active=False).count(),
            "pending_proposals": UpdateProposal.objects.filter(status="pending").count(),
            "conflicts": UpdateProposal.objects.filter(status="pending", has_conflict=True).count(),
            "recent_jobs": MonitoringJob.objects.select_related("source")[:10],
            "usage": ProviderUsage.objects.all()[:10],
            "keys": {
                "DeepSeek": bool(settings.DEEPSEEK_API_KEY),
                "Recherche": bool(settings.SEARCH_API_KEY),
            },
            "billable_allowed": settings.ALLOW_BILLABLE_CALLS,
        },
    )


@team_admin
@require_POST
def toggle(request):
    config = MonitoringSettings.load()
    config.enabled = not config.enabled
    config.save(update_fields=["enabled", "updated_at"])
    AuditEvent.record(request, "monitoring.switched", metadata={"active": config.enabled})
    messages.success(request, "Veille activée." if config.enabled else "Veille suspendue.")
    return redirect("backoffice:monitoring")


@team_admin
def settings_view(request):
    config = MonitoringSettings.load()
    form = SettingsForm(request.POST or None, instance=config)
    if request.method == "POST" and form.is_valid():
        form.save()
        AuditEvent.record(
            request, "monitoring.settings_saved", metadata={"changed": form.changed_data}
        )
        messages.success(request, "Paramètres enregistrés.")
        return redirect("backoffice:monitoring")
    return render(
        request,
        "backoffice/catalog/form.html",
        {
            "form": form,
            "title": "Paramètres de veille",
            "back": "backoffice:monitoring",
            "subtitle": "Les clés d'API ne sont jamais affichées ici : elles restent dans "
            "l'environnement du serveur.",
        },
    )


@team_member
def sources(request):
    qs = SourceRecord.objects.select_related("watch", "opportunity").order_by("title")
    return render(request, "backoffice/monitoring/sources.html", {"sources": qs})


@team_member
def source_detail(request, pk):
    source = get_object_or_404(SourceRecord, pk=pk)
    watch, _ = SourceWatch.objects.get_or_create(source=source)
    form = WatchForm(request.POST or None, instance=watch)
    if request.method == "POST" and form.is_valid():
        watch = form.save(commit=False)
        if watch.is_active and watch.next_check_at is None:
            watch.next_check_at = timezone.now()
        watch.save()
        AuditEvent.record(
            request,
            "monitoring.watch_saved",
            target=source,
            metadata={"changed": form.changed_data},
        )
        messages.success(request, "Surveillance enregistrée.")
        return redirect("backoffice:monitoring_source", pk=pk)
    return render(
        request,
        "backoffice/monitoring/source_detail.html",
        {
            "source": source,
            "watch": watch,
            "form": form,
            "jobs": source.jobs.all()[:15],
            "pdfs": source.pdf_candidates.all()[:15],
        },
    )


@team_member
@require_POST
def source_check_now(request, pk):
    source = get_object_or_404(SourceRecord, pk=pk)
    if not MonitoringSettings.load().enabled:
        messages.error(request, "La veille est suspendue : activez-la d'abord.")
    else:
        enqueue(source.pk, "manual")
        AuditEvent.record(request, "monitoring.manual_check", target=source)
        messages.success(request, "Vérification ajoutée à la file.")
    return redirect("backoffice:monitoring_source", pk=pk)


@team_member
def jobs(request):
    qs = MonitoringJob.objects.select_related("source")
    status = request.GET.get("statut", "")
    if status in MonitoringJob.Status.values:
        qs = qs.filter(status=status)
    page = Paginator(qs, 50).get_page(request.GET.get("page"))
    return render(
        request,
        "backoffice/monitoring/jobs.html",
        {"page": page, "status": status, "statuses": MonitoringJob.Status.choices},
    )


@team_member
def proposals(request):
    status = request.GET.get("statut", "pending")
    qs = UpdateProposal.objects.select_related("opportunity", "source")
    if status in UpdateProposal.Status.values:
        qs = qs.filter(status=status)
    page = Paginator(qs, 25).get_page(request.GET.get("page"))
    return render(
        request,
        "backoffice/monitoring/proposals.html",
        {"page": page, "status": status, "statuses": UpdateProposal.Status.choices},
    )


class CorrectionForm(forms.Form):
    date = forms.DateField(
        label="Date corrigée",
        required=False,
        widget=forms.DateInput(attrs={"type": "date", "class": "field__input"}),
    )
    note = forms.CharField(
        label="Note",
        required=False,
        max_length=300,
        widget=forms.TextInput(attrs={"class": "field__input"}),
    )


@team_member
def proposal_detail(request, pk):
    proposal = get_object_or_404(
        UpdateProposal.objects.select_related("opportunity", "source", "decided_by"), pk=pk
    )
    form = CorrectionForm(request.POST or None)
    if request.method == "POST" and proposal.status == "pending" and form.is_valid():
        action = request.POST.get("action")
        note = form.cleaned_data["note"]
        if action == "reject":
            services.reject_proposal(proposal, request.user, note)
            messages.success(request, "Proposition rejetée.")
        elif action in {"accept", "correct"}:
            corrected = None
            if action == "correct":
                if proposal.kind != UpdateProposal.Kind.EVENT or not form.cleaned_data["date"]:
                    messages.error(request, "Indiquez la date corrigée.")
                    return redirect("backoffice:monitoring_proposal", pk=pk)
                corrected = dict(proposal.new_value, date=form.cleaned_data["date"].isoformat())
            if proposal.kind in (UpdateProposal.Kind.EVENT,):
                services.accept_proposal(proposal, request.user, corrected, note)
                messages.success(request, "Proposition acceptée : le calendrier est mis à jour.")
            else:
                services.accept_proposal(proposal, request.user, None, note)
                messages.success(
                    request,
                    "Proposition marquée comme traitée. Reportez la modification dans la fiche.",
                )
        AuditEvent.record(
            request,
            f"monitoring.proposal_{proposal.status}",
            target=proposal,
            metadata={"note": note},
        )
        return redirect("backoffice:monitoring_proposals")
    return render(
        request, "backoffice/monitoring/proposal_detail.html", {"p": proposal, "form": form}
    )


@team_member
def discovery(request):
    return render(
        request,
        "backoffice/monitoring/discovery.html",
        {
            "groups": DiscoveryQueryGroup.objects.annotate(n=Count("leads")),
            "leads": DiscoveryLead.objects.filter(status="new")[:30],
            "pdfs": PdfCandidate.objects.filter(status="candidate")[:20],
        },
    )


@team_member
def discovery_form(request, pk=None):
    instance = get_object_or_404(DiscoveryQueryGroup, pk=pk) if pk else None
    form = DiscoveryForm(request.POST or None, instance=instance)
    if request.method == "POST" and form.is_valid():
        group = form.save(commit=False)
        if group.is_active and group.frequency_days and group.next_run_at is None:
            group.next_run_at = timezone.now()
        group.save()
        AuditEvent.record(request, "monitoring.discovery_saved", target=group)
        messages.success(request, "Groupe enregistré.")
        return redirect("backoffice:monitoring_discovery")
    return render(
        request,
        "backoffice/catalog/form.html",
        {
            "form": form,
            "title": "Groupe de requêtes",
            "back": "backoffice:monitoring_discovery",
            "subtitle": "Une piste trouvée par un moteur de recherche n'est jamais une preuve : "
            "elle doit être vérifiée sur une source officielle.",
        },
    )


@team_member
@require_POST
def lead_status(request, pk):
    lead = get_object_or_404(DiscoveryLead, pk=pk)
    if (status := request.POST.get("status")) in {"kept", "ignored"}:
        lead.status = status
        lead.save(update_fields=["status"])
    return redirect("backoffice:monitoring_discovery")
