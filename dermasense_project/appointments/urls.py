from django.urls import path
from . import views

app_name = "appointments"

urlpatterns = [
    path("book/", views.book_view, name="book"),
    path("history/", views.history_view, name="history"),
    path("notifications/", views.notifications_view, name="notifications"),
    path("notifications/read-all/", views.mark_notifications_read_view, name="mark_read"),
    path("<int:appointment_id>/cancel/", views.cancel_appointment_view, name="cancel"),
    path(
        "<int:appointment_id>/reschedule/",
        views.request_reschedule_view,
        name="reschedule",
    ),
    path(
        "<int:appointment_id>/doctor-action/",
        views.doctor_update_appointment_view,
        name="doctor_action",
    ),
]
