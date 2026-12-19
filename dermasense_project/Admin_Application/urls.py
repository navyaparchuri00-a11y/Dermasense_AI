"""URL routes for Admin_Application."""

from django.urls import path
from . import views

app_name = "admin_app"

urlpatterns = [
    path("login/", views.admin_login_view, name="admin_login"),
    path("dashboard/", views.admin_dashboard_view, name="admin_dashboard"),
    path("users/", views.manage_users_view, name="manage_users"),
    path("users/<int:user_id>/toggle/", views.toggle_user_active_view, name="toggle_user_active"),
    path("doctors/", views.manage_doctors_view, name="manage_doctors"),
    path("verify-doctors/", views.verify_doctors_view, name="verify_doctors"),
    path(
        "verify-doctors/<int:doctor_id>/decide/",
        views.decide_doctor_verification_view,
        name="decide_doctor_verification",
    ),
    path("appointments/", views.manage_appointments_view, name="manage_appointments"),
    path(
        "appointments/<int:appointment_id>/update/",
        views.admin_update_appointment_view,
        name="update_appointment",
    ),
    path("complaints/", views.manage_complaints_view, name="manage_complaints"),
    path("complaints/<int:complaint_id>/update/", views.update_complaint_view, name="update_complaint"),
    path("feedback/", views.feedback_management_view, name="feedback_management"),
    path("feedback/<int:feedback_id>/review/", views.mark_feedback_reviewed_view, name="mark_feedback_reviewed"),
    path("reports/", views.reports_view, name="reports"),
    path("platform-info/", views.manage_platform_info_view, name="manage_platform_info"),
]
