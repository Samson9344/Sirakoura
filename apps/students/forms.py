from django import forms

from apps.catalog.models import PathwayType
from apps.core.forms import CarnetFormMixin
from apps.feedback.models import Feedback

from .models import DeletionRequest, StudentPreferences, StudentProfile


class ProfileForm(CarnetFormMixin, forms.ModelForm):
    class Meta:
        model = StudentProfile
        fields = [
            "diploma",
            "school",
            "specialty",
            "level",
            "study_year",
            "track",
            "semesters_validated",
            "semesters_in_progress",
            "graduation_year",
            "other_details",
        ]

    def clean(self):
        data = super().clean()
        validated, current = data.get("semesters_validated"), data.get("semesters_in_progress")
        if validated is not None and validated > 12:
            self.add_error("semesters_validated", "Au plus 12 semestres.")
        if current is not None and current > 2:
            self.add_error("semesters_in_progress", "Au plus 2 semestres en cours.")
        return data


class PreferencesForm(CarnetFormMixin, forms.ModelForm):
    pathways = forms.MultipleChoiceField(
        label="Types de parcours recherchés",
        required=False,
        choices=[c for c in PathwayType.choices if c[0]],
        widget=forms.CheckboxSelectMultiple,
    )

    class Meta:
        model = StudentPreferences
        fields = ["domains", "specialties", "pathways", "cities", "sector", "other"]
        widgets = {
            "domains": forms.CheckboxSelectMultiple,
            "specialties": forms.CheckboxSelectMultiple,
            "cities": forms.CheckboxSelectMultiple,
            "sector": forms.RadioSelect,
        }
        help_texts = {
            "other": "Ces préférences servent seulement à mettre en avant ; "
            "elles ne deviennent jamais des conditions."
        }


class FeedbackForm(CarnetFormMixin, forms.ModelForm):
    class Meta:
        model = Feedback
        fields = ["category", "message"]
        widgets = {"message": forms.Textarea(attrs={"rows": 6, "maxlength": 3000})}


class DeletionRequestForm(CarnetFormMixin, forms.ModelForm):
    class Meta:
        model = DeletionRequest
        fields = ["reason"]
