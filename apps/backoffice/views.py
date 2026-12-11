import io

import qrcode
import qrcode.image.svg
from django.contrib import messages
from django.contrib.auth.hashers import UNUSABLE_PASSWORD_PREFIX
from django.contrib.auth.models import Group
from django.core.paginator import Paginator
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.safestring import mark_safe
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST
from django_otp import login as otp_login
from django_otp.plugins.otp_totp.models import TOTPDevice

from apps.accounts.models import ActivationToken, User
from apps.audit.models import AuditEvent
from apps.catalog.models import AdmissionOpportunity
from apps.feedback.models import Feedback
from apps.monitoring.models import UpdateProposal
from apps.students.models import DeletionRequest

from .forms import AccountStatusForm, StaffCreateForm, StudentCreateForm, TotpConfirmForm
from .permissions import team_admin, team_member


@team_member
def dashboard(request):
    students = User.objects.filter(is_staff=False)
    context = {
        "stats": {
            "students_active": students.filter(status=User.Status.ACTIVE).count(),
            "students_suspended": students.filter(status=User.Status.SUSPENDED).count(),
            "students_never_activated": students.filter(
                password__startswith=UNUSABLE_PASSWORD_PREFIX
            ).count(),
        },
        "catalog": {
            "published": AdmissionOpportunity.objects.published().count(),
            "drafts": AdmissionOpportunity.objects.filter(status__in=["draft", "review"]).count(),
        },
        "feedback_new": Feedback.objects.filter(status=Feedback.Status.NEW).count(),
        "deletions": DeletionRequest.objects.filter(handled_at__isnull=True).count(),
        "proposals_pending": UpdateProposal.objects.filter(status="pending").count(),
        "recent_events": AuditEvent.objects.select_related("actor")[:8],
    }
    return render(request, "backoffice/dashboard.html", context)


@team_member
def account_list(request):
    kind = request.GET.get("type", "etudiants")
    qs = User.objects.filter(is_staff=(kind == "equipe")).order_by("-date_joined")
    if kind == "equipe" and not request.user.is_team_admin:
        qs = qs.none()
    page = Paginator(qs, 25).get_page(request.GET.get("page"))
    return render(request, "backoffice/account_list.html", {"page": page, "kind": kind})


def _issue_link(request, user, purpose):
    token, raw = ActivationToken.objects.issue(user, purpose, created_by=request.user)
    AuditEvent.record(request, f"account.link_issued.{purpose}", target=user)
    url = request.build_absolute_uri(reverse("accounts:activate", args=[raw]))
    # Le lien n'est montré qu'une fois, dans la page suivante, puis oublié.
    request.session["issued_link"] = {
        "user": user.pk,
        "url": url,
        "expires": token.expires_at.isoformat(),
    }


@team_member
def student_create(request):
    form = StudentCreateForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            user = User.objects.create_user(
                form.cleaned_data["email"],
                full_name=form.cleaned_data["full_name"],
                created_by=request.user,
            )
            AuditEvent.record(request, "account.student_created", target=user)
            _issue_link(request, user, ActivationToken.Purpose.ACTIVATION)
        messages.success(request, "Compte étudiant créé.")
        return redirect("backoffice:account_detail", pk=user.pk)
    return render(
        request, "backoffice/account_form.html", {"form": form, "title": "Nouveau compte étudiant"}
    )


@team_admin
def staff_create(request):
    form = StaffCreateForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            user = User.objects.create_user(
                form.cleaned_data["email"],
                full_name=form.cleaned_data["full_name"],
                is_staff=True,
                created_by=request.user,
            )
            user.groups.add(Group.objects.get(name=form.cleaned_data["role"]))
            AuditEvent.record(
                request,
                "account.staff_created",
                target=user,
                metadata={"role": form.cleaned_data["role"]},
            )
            _issue_link(request, user, ActivationToken.Purpose.ACTIVATION)
        messages.success(request, "Compte d'équipe créé.")
        return redirect("backoffice:account_detail", pk=user.pk)
    return render(
        request,
        "backoffice/account_form.html",
        {"form": form, "title": "Nouveau membre de l'équipe"},
    )


def _get_manageable(request, pk):
    user = get_object_or_404(User, pk=pk)
    # Un éditeur ne gère que les étudiants ; les comptes d'équipe relèvent des administrateurs.
    if user.is_staff and not request.user.is_team_admin:
        from django.core.exceptions import PermissionDenied

        raise PermissionDenied
    return user


@never_cache
@team_member
def account_detail(request, pk):
    user = _get_manageable(request, pk)
    issued = request.session.pop("issued_link", None)
    if issued and issued.get("user") != user.pk:
        issued = None
    return render(
        request,
        "backoffice/account_detail.html",
        {
            "account": user,
            "status_form": AccountStatusForm(initial={"status": user.status}),
            "issued": issued,
            "never_activated": not user.has_usable_password(),
            "events": AuditEvent.objects.filter(
                target_type="accounts.user", target_id=str(user.pk)
            )[:10],
        },
    )


@require_POST
@team_member
def account_status(request, pk):
    user = _get_manageable(request, pk)
    if user == request.user:
        messages.error(request, "Vous ne pouvez pas modifier l'état de votre propre compte.")
        return redirect("backoffice:account_detail", pk=pk)
    form = AccountStatusForm(request.POST)
    if form.is_valid():
        old = user.status
        user.status = form.cleaned_data["status"]
        user.save(update_fields=["status"])
        AuditEvent.record(
            request,
            "account.status_changed",
            target=user,
            metadata={"avant": old, "après": user.status},
        )
        messages.success(request, "État du compte mis à jour.")
    return redirect("backoffice:account_detail", pk=pk)


@require_POST
@team_member
def account_issue_link(request, pk):
    user = _get_manageable(request, pk)
    if not user.is_active:
        messages.error(request, "Réactivez le compte avant de générer un lien.")
        return redirect("backoffice:account_detail", pk=pk)
    purpose = (
        ActivationToken.Purpose.RESET
        if user.has_usable_password()
        else ActivationToken.Purpose.ACTIVATION
    )
    _issue_link(request, user, purpose)
    return redirect("backoffice:account_detail", pk=pk)


def _qr_svg(data: str) -> str:
    image = qrcode.make(data, image_factory=qrcode.image.svg.SvgPathImage, box_size=8)
    buffer = io.BytesIO()
    image.save(buffer)
    return buffer.getvalue().decode()


@never_cache
def mfa_setup(request):
    user = request.user
    device = TOTPDevice.objects.filter(user=user, confirmed=False).first()
    if TOTPDevice.objects.filter(user=user, confirmed=True).exists():
        return redirect("backoffice:mfa_verify")
    if device is None:
        device = TOTPDevice.objects.create(
            user=user, name="Application d'authentification", confirmed=False
        )
    form = TotpConfirmForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        if device.verify_token(form.cleaned_data["token"]):
            device.confirmed = True
            device.save(update_fields=["confirmed"])
            otp_login(request, device)
            AuditEvent.record(request, "auth.mfa_enrolled", target=user)
            messages.success(request, "Double authentification activée.")
            return redirect("backoffice:dashboard")
        form.add_error("token", "Code incorrect ou expiré. Réessayez avec le code affiché.")
    return render(
        request,
        "backoffice/mfa_setup.html",
        # SVG généré par qrcode depuis l'URL otpauth : aucune saisie utilisateur.
        {"form": form, "qr": mark_safe(_qr_svg(device.config_url))},  # noqa: S308
    )


def _safe_next(request):
    target = request.GET.get("next", "")
    if target and url_has_allowed_host_and_scheme(
        target, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        return target
    return reverse("backoffice:dashboard")


@never_cache
def mfa_verify(request):
    form = TotpConfirmForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        for device in TOTPDevice.objects.filter(user=request.user, confirmed=True):
            if device.verify_token(form.cleaned_data["token"]):
                otp_login(request, device)
                AuditEvent.record(request, "auth.mfa_verified", target=request.user)
                return redirect(_safe_next(request))
        AuditEvent.record(request, "auth.mfa_failed", target=request.user)
        form.add_error("token", "Code incorrect ou expiré.")
    return render(request, "backoffice/mfa_verify.html", {"form": form})
