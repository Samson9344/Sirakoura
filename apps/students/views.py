from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from apps.audit.models import AuditEvent
from apps.catalog.models import CAMPAIGN_STATES, AdmissionEvent, AdmissionOpportunity

from .forms import DeletionRequestForm, FeedbackForm, PreferencesForm, ProfileForm
from .models import DeletionRequest, SavedOpportunity, StudentPreferences, StudentProfile


def student_required(view):
    """Espace réservé aux étudiants : chacun ne voit que ses propres données."""

    @login_required
    def wrapper(request, *args, **kwargs):
        if request.user.is_staff:
            raise PermissionDenied
        return view(request, *args, **kwargs)

    wrapper.__name__ = view.__name__
    wrapper.__doc__ = view.__doc__
    return wrapper


@student_required
def space(request):
    today = timezone.localdate()
    saved_ids = request.user.saved.values_list("opportunity_id", flat=True)
    upcoming = AdmissionEvent.objects.filter(
        opportunity_id__in=saved_ids,
        opportunity__status="published",
        is_expired=False,
        start__gte=today,
    ).select_related("opportunity__program__institution")[:8]
    profile = StudentProfile.objects.filter(user=request.user).first()
    return render(
        request,
        "students/space.html",
        {"upcoming": upcoming, "profile": profile, "saved_count": len(saved_ids)},
    )


@student_required
def profile(request):
    tab = "preferences" if request.GET.get("onglet") == "preferences" else "parcours"
    prof, _ = StudentProfile.objects.get_or_create(user=request.user)
    prefs, _ = StudentPreferences.objects.get_or_create(user=request.user)
    posted = request.method == "POST"
    profile_form = ProfileForm(
        request.POST if posted and tab == "parcours" else None, instance=prof
    )
    prefs_form = PreferencesForm(
        request.POST if posted and tab == "preferences" else None, instance=prefs
    )
    form = profile_form if tab == "parcours" else prefs_form
    if posted and form.is_valid():
        form.save()
        AuditEvent.record(
            request,
            f"student.{tab}_updated",
            target=request.user,
            metadata={"changed": form.changed_data},
        )
        messages.success(request, "Enregistré.")
        return redirect(f"{request.path}?onglet={tab}")
    return render(
        request,
        "students/profile.html",
        {"tab": tab, "profile_form": profile_form, "prefs_form": prefs_form},
    )


@student_required
def favourites(request):
    today = timezone.localdate()
    saved = request.user.saved.select_related(
        "opportunity__program__institution__city", "opportunity__campaign"
    ).prefetch_related("opportunity__events")
    cards = [(s.opportunity, s.opportunity.campaign_state(today)) for s in saved]
    return render(request, "students/favourites.html", {"cards": cards, "states": CAMPAIGN_STATES})


@student_required
@require_POST
def toggle_favourite(request, pk):
    opp = get_object_or_404(AdmissionOpportunity, pk=pk, status__in=["published", "expired"])
    saved, created = SavedOpportunity.objects.get_or_create(user=request.user, opportunity=opp)
    if not created:
        saved.delete()
        messages.success(request, "Retiré de vos favoris.")
    else:
        messages.success(request, "Ajouté à vos favoris.")
    target = request.POST.get("next", "")
    if not url_has_allowed_host_and_scheme(target, allowed_hosts={request.get_host()}):
        target = opp.get_absolute_url()
    return redirect(target)


@student_required
def feedback(request):
    opp = None
    if (opp_id := request.GET.get("fiche", "")).isdigit():
        opp = AdmissionOpportunity.objects.published().filter(pk=int(opp_id)).first()
    form = FeedbackForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        item = form.save(commit=False)
        item.author, item.opportunity = request.user, opp
        item.save()
        messages.success(request, "Merci, votre retour a été transmis à l'équipe Minara.")
        return redirect("accounts:space")
    return render(request, "students/feedback.html", {"form": form, "opp": opp})


@student_required
def account(request):
    existing = DeletionRequest.objects.filter(user=request.user).first()
    form = DeletionRequestForm(request.POST or None)
    if request.method == "POST" and existing is None and form.is_valid():
        req = form.save(commit=False)
        req.user = request.user
        req.save()
        AuditEvent.record(request, "student.deletion_requested", target=request.user)
        messages.success(request, "Votre demande de suppression a été transmise à l'équipe.")
        return redirect("students:account")
    return render(request, "students/account.html", {"form": form, "existing": existing})
