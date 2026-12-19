"""Forms for Doctor profile registration, credential submission, and availability."""

from datetime import date
from django import forms
from .models import DoctorAvailability, DoctorProfile, DoctorVerificationDoc


class DoctorProfileForm(forms.ModelForm):
    class Meta:
        model = DoctorProfile
        fields = (
            "medical_license_number",
            "specialization",
            "qualifications",
            "experience_years",
            "clinic_name",
            "clinic_address",
            "city",
            "state",
            "pincode",
            "clinic_phone",
            "latitude",
            "longitude",
            "consultation_fee",
            "bio",
        )
        widgets = {
            "medical_license_number": forms.TextInput(attrs={"placeholder": "e.g., TSMC-2026-12345"}),
            "qualifications": forms.TextInput(attrs={"placeholder": "e.g., MBBS, MD (Dermatology)"}),
            "clinic_address": forms.Textarea(attrs={"rows": 2}),
            "latitude": forms.NumberInput(attrs={"step": "0.000001", "placeholder": "Optional e.g. 17.385044"}),
            "longitude": forms.NumberInput(attrs={"step": "0.000001", "placeholder": "Optional e.g. 78.486671"}),
            "bio": forms.Textarea(attrs={"rows": 3}),
        }


class DoctorVerificationDocForm(forms.ModelForm):
    class Meta:
        model = DoctorVerificationDoc
        fields = ("doc_type", "document_file", "notes")
        widgets = {
            "notes": forms.TextInput(attrs={"placeholder": "Optional issuing authority / year"}),
        }


class DoctorAvailabilityForm(forms.ModelForm):
    class Meta:
        model = DoctorAvailability
        fields = ("available_date", "start_time", "end_time", "slot_duration_minutes")
        widgets = {
            "available_date": forms.DateInput(attrs={"type": "date"}),
            "start_time": forms.TimeInput(attrs={"type": "time"}),
            "end_time": forms.TimeInput(attrs={"type": "time"}),
        }

    def clean_available_date(self):
        avail_date = self.cleaned_data["available_date"]
        if avail_date < date.today():
            raise forms.ValidationError("Availability date cannot be in the past.")
        return avail_date
