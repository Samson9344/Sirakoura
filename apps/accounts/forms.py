from django import forms
from django.contrib.auth.forms import AuthenticationForm, PasswordChangeForm, SetPasswordForm

from apps.core.forms import CarnetFormMixin


class EmailAuthenticationForm(CarnetFormMixin, AuthenticationForm):
    username = forms.EmailField(
        label="Adresse e-mail",
        widget=forms.EmailInput(attrs={"autocomplete": "email", "autofocus": True}),
    )
    error_messages = {
        "invalid_login": "Adresse e-mail ou mot de passe incorrect.",
        "inactive": "Ce compte n'est pas actif. Contactez l'équipe Minara.",
    }


class ActivationPasswordForm(CarnetFormMixin, SetPasswordForm):
    """Définition du mot de passe à partir d'un lien unique."""


class CarnetPasswordChangeForm(CarnetFormMixin, PasswordChangeForm):
    pass
