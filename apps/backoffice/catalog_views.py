"""Saisie du catalogue par l'équipe : établissements, formations, opportunités, événements."""

from django.contrib import messages
from django.contrib.contenttypes.models import ContentType
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.audit.models import AuditEvent
from apps.catalog import services
from apps.catalog.models import AdmissionOpportunity, Institution, Program
from apps.catalog.rules import TRACKED_OPPORTUNITY_FIELDS
from apps.provenance.models import FieldProvenance, provenance_map

from .catalog_forms import (
    EventFormSet,
    InstitutionForm,
    OpportunityForm,
    ProgramForm,
    ProvenanceForm,
    SourceForm,
)
from .permissions import team_member

STATUS_TABS = [("", "Toutes")] + list(AdmissionOpportunity.Status.choices)


@team_member
def opportunity_list(request):
    status = request.GET.get("statut", "")
    qs = AdmissionOpportunity.objects.select_related("program__institution", "campaign")
    if status in AdmissionOpportunity.Status.values:
        qs = qs.filter(status=status)
    counts = dict(AdmissionOpportunity.objects.values_list("status").annotate(n=Count("pk")))
    page = Paginator(qs.order_by("-updated_at"), 25).get_page(request.GET.get("page"))
    return render(
        request,
        "backoffice/catalog/opportunity_list.html",
        {"page": page, "status": status, "tabs": STATUS_TABS, "counts": counts},
    )


def _edit(request, instance=None):
    form = OpportunityForm(request.POST or None, instance=instance)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            opp = form.save(commit=False)
            if instance is None:
                opp.status = AdmissionOpportunity.Status.DRAFT
            opp.save()
            form.save_m2m()
            AuditEvent.record(
                request,
                "catalog.opportunity_saved",
                target=opp,
                metadata={"changed": form.changed_data},
            )
        messages.success(request, "Opportunité enregistrée.")
        return redirect("backoffice:opportunity_detail", pk=opp.pk)
    return render(
        request,
        "backoffice/catalog/form.html",
        {
            "form": form,
            "title": "Modifier l'opportunité" if instance else "Nouvelle opportunité",
            "back": "backoffice:opportunity_list",
        },
    )


@team_member
def opportunity_create(request):
    return _edit(request)


@team_member
def opportunity_edit(request, pk):
    return _edit(request, get_object_or_404(AdmissionOpportunity, pk=pk))


@team_member
def opportunity_detail(request, pk):
    opp = get_object_or_404(
        AdmissionOpportunity.objects.select_related(
            "program__institution", "campaign", "last_verified_by"
        ),
        pk=pk,
    )
    provenance = provenance_map(opp)
    return render(
        request,
        "backoffice/catalog/opportunity_detail.html",
        {
            "opp": opp,
            "events": opp.events.select_related("source"),
            "sources": opp.sources.all(),
            "source_form": SourceForm(),
            "tracked": [(k, label, provenance.get(k)) for k, label in TRACKED_OPPORTUNITY_FIELDS],
        },
    )


@team_member
def opportunity_events(request, pk):
    opp = get_object_or_404(AdmissionOpportunity, pk=pk)
    formset = EventFormSet(request.POST or None, instance=opp, form_kwargs={"opportunity": opp})
    if request.method == "POST" and formset.is_valid():
        with transaction.atomic():
            formset.save()
            AuditEvent.record(request, "catalog.events_saved", target=opp)
        messages.success(request, "Échéances enregistrées.")
        return redirect("backoffice:opportunity_detail", pk=pk)
    return render(request, "backoffice/catalog/events.html", {"opp": opp, "formset": formset})


@team_member
def opportunity_provenance(request, pk, field):
    opp = get_object_or_404(AdmissionOpportunity, pk=pk)
    labels = dict(TRACKED_OPPORTUNITY_FIELDS)
    if field not in labels:
        return redirect("backoffice:opportunity_detail", pk=pk)
    ct = ContentType.objects.get_for_model(opp)
    instance = FieldProvenance.objects.filter(
        content_type=ct, object_id=opp.pk, field_name=field
    ).first()
    form = ProvenanceForm(request.POST or None, instance=instance, opportunity=opp)
    if request.method == "POST" and form.is_valid():
        prov = form.save(commit=False)
        prov.content_type, prov.object_id, prov.field_name = ct, opp.pk, field
        if prov.status == "verified":
            prov.verified_at, prov.verified_by = timezone.now(), request.user
        prov.save()
        AuditEvent.record(
            request,
            "catalog.provenance_saved",
            target=opp,
            metadata={"champ": field, "statut": prov.status},
        )
        messages.success(request, "Provenance enregistrée.")
        return redirect("backoffice:opportunity_detail", pk=pk)
    return render(
        request,
        "backoffice/catalog/form.html",
        {
            "form": form,
            "title": f"Provenance · {labels[field]}",
            "subtitle": str(opp),
            "back_url": reverse("backoffice:opportunity_detail", args=[opp.pk]),
        },
    )


@require_POST
@team_member
def opportunity_source_add(request, pk):
    opp = get_object_or_404(AdmissionOpportunity, pk=pk)
    form = SourceForm(request.POST)
    if form.is_valid():
        source = form.save(commit=False)
        source.opportunity = opp
        source.save()
        AuditEvent.record(request, "catalog.source_added", target=opp, metadata={"url": source.url})
        messages.success(request, "Source ajoutée.")
    else:
        messages.error(request, "Adresse de source invalide.")
    return redirect("backoffice:opportunity_detail", pk=pk)


ACTIONS = {
    "publier": ("published", "Opportunité publiée."),
    "verification": ("review", "Opportunité passée en vérification."),
    "brouillon": ("draft", "Opportunité repassée en brouillon."),
    "archiver": ("archived", "Opportunité archivée."),
}


@require_POST
@team_member
def opportunity_action(request, pk, action):
    opp = get_object_or_404(AdmissionOpportunity, pk=pk)
    if action == "verifiee":
        services.mark_verified(opp, request.user)
        AuditEvent.record(request, "catalog.opportunity_verified", target=opp)
        messages.success(request, "Date de vérification mise à jour.")
    elif action in ACTIONS:
        status, message = ACTIONS[action]
        if status == "published":
            if opp.status not in ("draft", "review"):
                messages.error(request, "Seul un brouillon ou une fiche en vérification se publie.")
                return redirect("backoffice:opportunity_detail", pk=pk)
            if not opp.sources.exists():
                messages.error(request, "Ajoutez au moins une source avant de publier.")
                return redirect("backoffice:opportunity_detail", pk=pk)
            services.publish(opp, request.user)
        else:
            opp.status = status
            opp.save(update_fields=["status", "updated_at"])
        AuditEvent.record(request, f"catalog.opportunity_{status}", target=opp)
        messages.success(request, message)
    return redirect("backoffice:opportunity_detail", pk=pk)


def _simple_form(request, form_class, instance, title, list_name):
    form = form_class(request.POST or None, instance=instance)
    if request.method == "POST" and form.is_valid():
        obj = form.save()
        AuditEvent.record(request, f"catalog.{obj._meta.model_name}_saved", target=obj)
        messages.success(request, "Enregistré.")
        return redirect(f"backoffice:{list_name}")
    return render(
        request,
        "backoffice/catalog/form.html",
        {"form": form, "title": title, "back": f"backoffice:{list_name}"},
    )


@team_member
def institution_list(request):
    qs = Institution.objects.select_related("city").annotate(n=Count("programs"))
    return render(request, "backoffice/catalog/institution_list.html", {"institutions": qs})


@team_member
def institution_form(request, pk=None):
    instance = get_object_or_404(Institution, pk=pk) if pk else None
    return _simple_form(
        request,
        InstitutionForm,
        instance,
        "Modifier l'établissement" if pk else "Nouvel établissement",
        "institution_list",
    )


@team_member
def program_list(request):
    qs = Program.objects.select_related("institution", "domain").annotate(n=Count("opportunities"))
    return render(request, "backoffice/catalog/program_list.html", {"programs": qs})


@team_member
def program_form(request, pk=None):
    instance = get_object_or_404(Program, pk=pk) if pk else None
    return _simple_form(
        request,
        ProgramForm,
        instance,
        "Modifier la formation" if pk else "Nouvelle formation",
        "program_list",
    )
