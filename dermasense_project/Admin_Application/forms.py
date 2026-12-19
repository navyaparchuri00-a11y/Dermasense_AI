"""Admin-facing forms for login, doctor verification, and complaint updates."""

from django import forms
from accounts.forms import EmailLoginForm
from wellness.models import Complaint


class AdminLoginForm(EmailLoginForm):
    """Authenticates Admin or superuser accounts only."""

    def clean(self):
        cleaned = super().clean()
        user = self.get_user()
        if user and not (user.is_superuser or user.role == "ADMIN"):
            raise forms.ValidationError("Admin privileges are required to sign in here.")
        return cleaned


class ComplaintResolutionForm(forms.ModelForm):
    class Meta:
        model = Complaint
        fields = ("status", "admin_response")
        widgets = {
            "status": forms.Select(attrs={"class": "form-control"}),
            "admin_response": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
        }
