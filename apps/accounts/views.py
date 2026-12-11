from django.contrib import messages
from django.contrib.auth import views as auth_views
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters

from apps.audit.models import AuditEvent

from .forms import ActivationPasswordForm, CarnetPasswordChangeForm, EmailAuthenticationForm
from .models import ActivationToken


class LoginView(auth_views.LoginView):
    template_name = "accounts/login.html"
    authentication_form = EmailAuthenticationForm
    redirect_authenticated_user = True


@login_required
def after_login(request):
    if request.user.is_staff:
        return redirect("backoffice:dashboard")
    return redirect("accounts:space")


@never_cache
@sensitive_post_parameters("new_password1", "new_password2")
def activate(request, token):
    activation = ActivationToken.objects.find_valid(token)
    if activation is None or not activation.user.is_active:
        return render(request, "accounts/activation_invalid.html", status=410)
    user = activation.user
    form = ActivationPasswordForm(user, request.POST or None)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            form.save()
            activation.mark_used()
            AuditEvent.record(
                request, f"auth.password_set.{activation.purpose}", actor=user, target=user
            )
        messages.success(request, "Votre mot de passe est enregistré. Vous pouvez vous connecter.")
        return redirect("accounts:login")
    return render(request, "accounts/activation.html", {"form": form, "activation": activation})


@login_required
def space(request):
    # Le profil, les favoris et les retours arrivent au lot D.
    return render(request, "accounts/space.html")


class PasswordChangeView(auth_views.PasswordChangeView):
    template_name = "accounts/password_change.html"
    form_class = CarnetPasswordChangeForm
    success_url = "/mon-espace/"

    def form_valid(self, form):
        response = super().form_valid(form)
        AuditEvent.record(
            self.request, "auth.password_changed", actor=self.request.user, target=self.request.user
        )
        messages.success(self.request, "Votre mot de passe a été modifié.")
        return response
