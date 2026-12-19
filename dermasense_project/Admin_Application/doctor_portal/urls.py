"""URL routes for Admin_Application.doctor_portal."""

from django.urls import path
from . import views

app_name = "doctor_portal"

urlpatterns = [
    path("register/", views.doctor_register_view, name="register"),
    path("login/", views.doctor_login_view, name="login"),
    path("dashboard/", views.doctor_dashboard_view, name="dashboard"),
    path("profile/", views.doctor_dashboard_view, name="profile"),
    path("credentials/", views.doctor_dashboard_view, name="credentials"),
    path("availability/", views.doctor_dashboard_view, name="availability"),
    path("requests/", views.doctor_dashboard_view, name="requests"),
    path("confirmed/", views.doctor_dashboard_view, name="confirmed"),
    path("history/", views.doctor_dashboard_view, name="history"),
]
