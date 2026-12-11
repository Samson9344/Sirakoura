from django import forms
from django.forms import inlineformset_factory

from apps.catalog.models import (
    AdmissionEvent,
    AdmissionOpportunity,
    Institution,
    Level,
    Program,
)
from apps.core.forms import CarnetFormMixin
from apps.provenance.models import FieldProvenance, SourceRecord


class InstitutionForm(CarnetFormMixin, forms.ModelForm):
    class Meta:
        model = Institution
        fields = ["name", "acronym", "slug", "city", "sector", "website", "recognition"]


class ProgramForm(CarnetFormMixin, forms.ModelForm):
    class Meta:
        model = Program
        fields = [
            "institution",
            "title",
            "level",
            "domain",
            "specialty",
            "accreditation",
            "accreditation_start",
            "accreditation_end",
        ]
        widgets = {
            "accreditation_start": forms.DateInput(attrs={"type": "date"}),
            "accreditation_end": forms.DateInput(attrs={"type": "date"}),
        }


class OpportunityForm(CarnetFormMixin, forms.ModelForm):
    accepted_levels = forms.TypedMultipleChoiceField(
        label="Niveaux acceptés",
        choices=[c for c in Level.choices if c[0] >= 1],
        coerce=int,
        required=False,
        widget=forms.CheckboxSelectMultiple,
    )

    class Meta:
        model = AdmissionOpportunity
        fields = [
            "program",
            "campaign",
            "official_title",
            "pathway",
            "entry_level",
            "accepted_levels",
            "accepted_diplomas",
            "accepted_specialties",
            "conditions",
            "selection_steps",
            "fee_kind",
            "fee_amount",
            "fee_note",
            "documents",
            "apply_url",
        ]
        widgets = {
            "accepted_diplomas": forms.CheckboxSelectMultiple,
            "accepted_specialties": forms.CheckboxSelectMultiple,
            "conditions": forms.Textarea(attrs={"rows": 4}),
            "selection_steps": forms.Textarea(attrs={"rows": 3}),
            "documents": forms.Textarea(attrs={"rows": 3}),
        }

    def clean(self):
        data = super().clean()
        if data.get("fee_kind") == AdmissionOpportunity.FeeKind.AMOUNT and not data.get(
            "fee_amount"
        ):
            self.add_error("fee_amount", "Indiquez le montant, ou choisissez « Non communiqué ».")
        return data


class EventForm(CarnetFormMixin, forms.ModelForm):
    class Meta:
        model = AdmissionEvent
        fields = [
            "category",
            "kind",
            "title",
            "start",
            "end",
            "at_time",
            "validation",
            "source",
            "details",
        ]
        widgets = {
            "start": forms.DateInput(attrs={"type": "date"}),
            "end": forms.DateInput(attrs={"type": "date"}),
            "at_time": forms.TimeInput(attrs={"type": "time"}),
            "details": forms.TextInput(),
        }

    def __init__(self, *args, opportunity=None, **kwargs):
        super().__init__(*args, **kwargs)
        if opportunity is not None:
            self.fields["source"].queryset = SourceRecord.objects.filter(opportunity=opportunity)

    def clean(self):
        data = super().clean()
        if data.get("validation") == AdmissionEvent.Validation.VERIFIED and not data.get("source"):
            self.add_error("source", "Une date vérifiée doit citer sa source.")
        return data


EventFormSet = inlineformset_factory(
    AdmissionOpportunity, AdmissionEvent, form=EventForm, extra=1, can_delete=True
)


class SourceForm(CarnetFormMixin, forms.ModelForm):
    class Meta:
        model = SourceRecord
        fields = ["url", "title", "kind", "is_official"]


class ProvenanceForm(CarnetFormMixin, forms.ModelForm):
    class Meta:
        model = FieldProvenance
        fields = ["status", "source", "excerpt", "page"]
        widgets = {"excerpt": forms.Textarea(attrs={"rows": 2})}

    def __init__(self, *args, opportunity=None, **kwargs):
        super().__init__(*args, **kwargs)
        if opportunity is not None:
            self.fields["source"].queryset = SourceRecord.objects.filter(opportunity=opportunity)

    def clean(self):
        data = super().clean()
        if data.get("status") == "verified" and not data.get("source"):
            self.add_error("source", "Un champ vérifié doit citer sa source.")
        return data
