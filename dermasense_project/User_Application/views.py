"""User Application views connecting user routes to core domain views."""

from django.contrib.auth import views as auth_views
from django.shortcuts import render

from accounts.views import login_view, profile_view, register_view
from appointments.views import book_view, history_view as my_appointments_view
from doctors.views import detail_preview_view, search_view
from scanner.views import (
    compare_view,
    dashboard_view,
    gradcam_view,
    history_view as scan_history_view,
    live_scan_view,
    pdf_hub_view,
    recommendations_view,
    results_view,
    upload_view,
)
from wellness.views import contact_view, feedback_view


def home(request):
    return render(request, "home.html")


def about(request):
    return render(request, "about.html")


forgot_password_view = auth_views.PasswordResetView.as_view(
    template_name="forgot_password.html",
    email_template_name="accounts/password_reset_email.txt",
    subject_template_name="accounts/password_reset_subject.txt",
    success_url="/accounts/password-reset/done/",
)


__all__ = [
    "home",
    "about",
    "contact_view",
    "feedback_view",
    "forgot_password_view",
    "register_view",
    "login_view",
    "dashboard_view",
    "upload_view",
    "live_scan_view",
    "results_view",
    "gradcam_view",
    "pdf_hub_view",
    "recommendations_view",
    "scan_history_view",
    "compare_view",
    "search_view",
    "detail_preview_view",
    "book_view",
    "my_appointments_view",
    "profile_view",
]
