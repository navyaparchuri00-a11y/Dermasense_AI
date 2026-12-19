"""URL routes for User_Application."""

from django.urls import path
from . import views

app_name = "user_app"

urlpatterns = [
    path("", views.home, name="home"),
    path("about/", views.about, name="about"),
    path("contact/", views.contact_view, name="contact"),
    path("feedback/", views.feedback_view, name="feedback"),
    path("forgot-password/", views.forgot_password_view, name="forgot_password"),
    path("register/", views.register_view, name="register"),
    path("login/", views.login_view, name="login"),
    path("dashboard/", views.dashboard_view, name="dashboard"),
    path("upload/", views.upload_view, name="upload_image"),
    path("live-scan/", views.live_scan_view, name="live_scan"),
    path("prediction/", views.results_view, name="prediction_result"),
    path("gradcam/", views.gradcam_view, name="gradcam"),
    path("pdf-reports/", views.pdf_hub_view, name="pdf_reports"),
    path("recommendations/", views.recommendations_view, name="recommendations"),
    path("history/", views.scan_history_view, name="scan_history"),
    path("compare/", views.compare_view, name="compare_images"),
    path("doctors/", views.search_view, name="nearby_doctors"),
    path("doctor-profile/", views.detail_preview_view, name="doctor_profile"),
    path("book/", views.book_view, name="book_appointment"),
    path("appointments/", views.my_appointments_view, name="my_appointments"),
    path("profile/", views.profile_view, name="profile"),
]
