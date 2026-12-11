from django import forms

from apps.accounts.models import ROLE_ADMIN, ROLE_EDITOR, User
from apps.core.forms import CarnetFormMixin


class StudentCreateForm(CarnetFormMixin, forms.ModelForm):
    class Meta:
        model = User
        fields = ["email", "full_name"]
        labels = {"email": "Adresse e-mail de l'étudiant", "full_name": "Nom complet"}

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Un compte existe déjà avec cette adresse.")
        return email


class StaffCreateForm(StudentCreateForm):
    role = forms.ChoiceField(
        label="Rôle", choices=[(ROLE_EDITOR, "Éditeur"), (ROLE_ADMIN, "Administrateur")]
    )


class AccountStatusForm(CarnetFormMixin, forms.Form):
    status = forms.ChoiceField(label="État du compte", choices=User.Status.choices)


class TotpConfirmForm(CarnetFormMixin, forms.Form):
    token = forms.CharField(
        label="Code à 6 chiffres",
        min_length=6,
        max_length=6,
        widget=forms.TextInput(attrs={"inputmode": "numeric", "autocomplete": "one-time-code"}),
    )
