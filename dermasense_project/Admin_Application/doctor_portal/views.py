"""Dedicated Doctor Portal views for registration, login, and dashboard routing."""

from django.contrib import messages
from django.contrib.auth import login
from django.shortcuts import redirect, render

from accounts.forms import EmailLoginForm, UserRegistrationForm
from accounts.models import CustomUser
from accounts.tokens import send_verification_email
from doctors.views import doctor_dashboard_view


def doctor_register_view(request):
    if request.user.is_authenticated and request.user.role == CustomUser.Role.DOCTOR:
        return redirect("doctors:dashboard")

    if request.method == "POST":
        post_data = request.POST.copy()
        post_data["role"] = CustomUser.Role.DOCTOR
        form = UserRegistrationForm(post_data)
        if form.is_valid():
            user = form.save(commit=False)
            user.is_email_verified = False
            user.save()
            sent = send_verification_email(request, user)
            if sent:
                messages.success(
                    request,
                    f"Doctor account created! Verify your email via the link sent to {user.email} before signing in.",
                )
            else:
                messages.warning(
                    request,
                    "Doctor account created, but sending the verification email failed. Check SMTP settings in .env and click Resend.",
                )
            return redirect("accounts:verification_sent")
    else:
        form = UserRegistrationForm(initial={"role": CustomUser.Role.DOCTOR})

    return render(request, "doctor_register.html", {"form": form})


def doctor_login_view(request):
    if request.user.is_authenticated and request.user.role == CustomUser.Role.DOCTOR:
        return redirect("doctors:dashboard")

    if request.method == "POST":
        form = EmailLoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            if user.role != CustomUser.Role.DOCTOR and not user.is_superuser:
                messages.error(request, "This portal is for registered Doctor accounts.")
                return redirect("accounts:login")
            login(request, user)
            return redirect("doctors:dashboard")
    else:
        form = EmailLoginForm(request)

    return render(request, "doctor_login.html", {"form": form})


__all__ = ["doctor_register_view", "doctor_login_view", "doctor_dashboard_view"]
