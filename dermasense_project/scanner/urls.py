from django.urls import path
from . import views

app_name = "scanner"

urlpatterns = [
    path("dashboard/", views.dashboard_view, name="dashboard"),
    path("upload/", views.upload_view, name="upload"),
    path("live/", views.live_scan_view, name="live_scan"),
    path("mobile-camera/", views.mobile_camera_view, name="mobile_camera"),
    path("mobile-camera/check/", views.mobile_camera_check_view, name="mobile_camera_check"),
    path("mobile-camera/stream/", views.mobile_camera_stream_view, name="mobile_camera_stream"),
    path("mobile-camera/capture/", views.mobile_camera_capture_view, name="mobile_camera_capture"),
    path("mobile-camera/switch/", views.mobile_camera_switch_view, name="mobile_camera_switch"),
    path("face-scan/", views.face_scan_view, name="face_scan"),
    path("face-scan/analyze/", views.face_scan_analyze_view, name="face_scan_analyze"),
    path("skin-advisor/", views.skin_advisor_view, name="skin_advisor"),
    path("results/", views.results_view, name="results_preview"),
    path("results/<int:scan_id>/", views.results_view, name="results"),
    path("media/<int:scan_id>/<str:kind>/", views.protected_image_view, name="protected_image"),
    path("gradcam/", views.gradcam_view, name="gradcam_preview"),
    path("gradcam/<int:scan_id>/", views.gradcam_view, name="gradcam"),
    path("recommendations/", views.recommendations_view, name="recommendations"),
    path(
        "recommendations/<int:scan_id>/",
        views.recommendations_view,
        name="recommendations_for_scan",
    ),
    path("report/<int:scan_id>/pdf/", views.download_pdf_view, name="download_pdf"),
    path("reports/", views.pdf_hub_view, name="pdf_hub"),
    path("history/", views.history_view, name="history"),
    path("history/<int:scan_id>/delete/", views.delete_scan_view, name="delete_scan"),
    path("reminders/create/", views.create_reminder_view, name="create_reminder"),
    path("reminders/<int:reminder_id>/toggle/", views.toggle_reminder_view, name="toggle_reminder"),
    path("reminders/<int:reminder_id>/delete/", views.delete_reminder_view, name="delete_reminder"),
    path("compare/", views.compare_view, name="compare"),
]