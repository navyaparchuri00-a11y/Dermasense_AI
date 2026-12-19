from django.urls import path
from . import views

app_name = "doctors"

urlpatterns = [
    path("", views.search_view, name="search"),
    path("profile-preview/", views.detail_preview_view, name="detail_preview"),
    path("<int:doctor_id>/", views.detail_preview_view, name="detail"),
    path("dashboard/", views.doctor_dashboard_view, name="dashboard"),
    path("upload-doc/", views.upload_verification_doc_view, name="upload_doc"),
    path("availability/create/", views.create_availability_view, name="create_availability"),
    path("slots/<int:slot_id>/toggle/", views.toggle_slot_block_view, name="toggle_slot"),
    path("slots/<int:slot_id>/delete/", views.delete_slot_view, name="delete_slot"),
    path("doc/<int:doc_id>/", views.protected_doc_view, name="protected_doc"),
]
