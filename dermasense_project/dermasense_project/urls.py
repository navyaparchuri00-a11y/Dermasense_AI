"""Root URL configuration for DermaSense AI."""

from django.contrib import admin
from django.shortcuts import render
from django.urls import include, path


def home_view(request):
    return render(request, "core/home.html")


def about_view(request):
    return render(request, "core/about.html")


urlpatterns = [
    path("admin/", admin.site.urls),
    path("", home_view, name="home"),
    path("about/", about_view, name="about"),
    path("accounts/", include("accounts.urls")),
    path("scanner/", include("scanner.urls")),
    path("doctors/", include("doctors.urls")),
    path("appointments/", include("appointments.urls")),
    path("wellness/", include("wellness.urls")),
    path("adminpanel/", include("adminpanel.urls")),
    path("user/", include("User_Application.urls")),
    path("admin-portal/", include("Admin_Application.urls")),
    path("doctor-portal/", include("Admin_Application.doctor_portal.urls")),
]
