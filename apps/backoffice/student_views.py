"""Gestion par l'équipe : retours étudiants, préremplissage des profils, demandes de suppression."""

from django.contrib import messages
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.accounts.models import User
from apps.audit.models import AuditEvent
from apps.feedback.models import Feedback
from apps.students.forms import ProfileForm
from apps.students.models import DeletionRequest, StudentProfile

from .permissions import team_admin, team_member


@team_member
def feedback_list(request):
    status = request.GET.get("statut", "new")
    category = request.GET.get("categorie", "")
    qs = Feedback.objects.select_related("author", "opportunity")
    if status in Feedback.Status.values:
        qs = qs.filter(status=status)
    if category in Feedback.Category.values:
        qs = qs.filter(category=category)
    page = Paginator(qs, 25).get_page(request.GET.get("page"))
    return render(
        request,
        "backoffice/feedback_list.html",
        {
            "page": page,
            "status": status,
            "category": category,
            "statuses": Feedback.Status.choices,
            "categories": Feedback.Category.choices,
        },
    )


@require_POST
@team_member
def feedback_status(request, pk):
    item = get_object_or_404(Feedback, pk=pk)
    if (status := request.POST.get("status")) in Feedback.Status.values:
        item.status = status
        item.save(update_fields=["status", "updated_at"])
        AuditEvent.record(
            request, "feedback.status_changed", target=item, metadata={"statut": status}
        )
    return redirect(
        request.POST.get("back")
        if request.POST.get("back", "").startswith("/gestion/")
        else "backoffice:feedback_list"
    )


@team_member
def student_profile(request, pk):
    student = get_object_or_404(User, pk=pk, is_staff=False)
    profile, _ = StudentProfile.objects.get_or_create(user=student)
    form = ProfileForm(request.POST or None, instance=profile)
    if request.method == "POST" and form.is_valid():
        form.save()
        AuditEvent.record(
            request,
            "account.profile_prefilled",
            target=student,
            metadata={"changed": form.changed_data},
        )
        messages.success(request, "Profil enregistré. L'étudiant pourra le modifier lui-même.")
        return redirect("backoffice:account_detail", pk=pk)
    return render(
        request,
        "backoffice/catalog/form.html",
        {
            "form": form,
            "title": "Préremplir le profil",
            "subtitle": student.email,
            "back_url": f"/gestion/comptes/{pk}/",
        },
    )


@team_admin
def deletion_requests(request):
    pending = DeletionRequest.objects.filter(handled_at__isnull=True).select_related("user")
    return render(request, "backoffice/deletion_requests.html", {"pending": pending})


@require_POST
@team_admin
def deletion_handle(request, pk):
    """Supprime le compte et ses données personnelles. Les retours restent, sans auteur."""
    req = get_object_or_404(DeletionRequest, pk=pk, handled_at__isnull=True)
    user = req.user
    if user.is_staff:
        messages.error(request, "Les comptes d'équipe ne se suppriment pas ici.")
        return redirect("backoffice:deletion_requests")
    label = user.email.split("@")[-1]
    AuditEvent.record(
        request,
        "account.deleted_on_request",
        metadata={"domaine": label, "le": str(timezone.now())},
    )
    user.delete()
    messages.success(request, "Compte et données personnelles supprimés.")
    return redirect("backoffice:deletion_requests")
