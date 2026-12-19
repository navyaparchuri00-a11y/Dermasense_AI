"""Forms for user registration, email login, and profile management."""

from django import forms
from django.contrib.auth import authenticate
from django.contrib.auth.forms import UserCreationForm

from .models import CustomUser, UserProfile


class UserRegistrationForm(UserCreationForm):
    """Registration form allowing Patient or Doctor account creation via email."""

    REGISTRATION_ROLES = [
        (CustomUser.Role.PATIENT, "Patient (Skin Health Analysis & Appointments)"),
        (CustomUser.Role.DOCTOR, "Dermatologist / Doctor (Requires Admin Verification)"),
    ]

    full_name = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={"placeholder": "Full Name", "class": "form-control"}),
    )
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={"placeholder": "Email Address", "class": "form-control"})
    )
    role = forms.ChoiceField(
        choices=REGISTRATION_ROLES,
        initial=CustomUser.Role.PATIENT,
        widget=forms.Select(attrs={"class": "form-control"}),
    )

    class Meta:
        model = CustomUser
        fields = ("full_name", "email", "role", "password1", "password2")

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if CustomUser.objects.filter(email=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email


class EmailLoginForm(forms.Form):
    """Authenticate an existing user using email and password."""

    email = forms.EmailField(
        widget=forms.EmailInput(attrs={"placeholder": "Email Address", "class": "form-control"})
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={"placeholder": "Password", "class": "form-control"})
    )

    def __init__(self, request=None, *args, **kwargs):
        self.request = request
        self.user_cache = None
        super().__init__(*args, **kwargs)

    def clean(self):
        cleaned_data = super().clean()
        email = (cleaned_data.get("email") or "").strip().lower()
        password = cleaned_data.get("password")

        if email and password:
            self.user_cache = authenticate(self.request, email=email, password=password)
            if self.user_cache is None:
                raise forms.ValidationError("Invalid email or password.")
            if not self.user_cache.is_active:
                raise forms.ValidationError("This account has been deactivated.")
            if not self.user_cache.is_email_verified and not self.user_cache.is_superuser:
                raise forms.ValidationError(
                    "Please verify your email address first using the link sent to your inbox (or resend it below)."
                )
        return cleaned_data

    def get_user(self):
        return self.user_cache


class UserUpdateForm(forms.ModelForm):
    """Edit basic account fields on CustomUser."""

    class Meta:
        model = CustomUser
        fields = ("full_name",)
        widgets = {
            "full_name": forms.TextInput(attrs={"class": "form-control"}),
        }


class UserProfileForm(forms.ModelForm):
    """Edit personal profile information on UserProfile."""

    class Meta:
        model = UserProfile
        fields = (
            "phone",
            "date_of_birth",
            "gender",
            "city",
            "state",
            "preferred_language",
            "skin_type",
        )
        widgets = {
            "phone": forms.TextInput(attrs={"class": "form-control", "placeholder": "+91 ..."}),
            "date_of_birth": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
            "gender": forms.Select(attrs={"class": "form-control"}),
            "city": forms.TextInput(attrs={"class": "form-control"}),
            "state": forms.TextInput(attrs={"class": "form-control"}),
            "preferred_language": forms.Select(attrs={"class": "form-control"}),
            "skin_type": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "e.g., Combination, Sensitive"}
            ),
        }
