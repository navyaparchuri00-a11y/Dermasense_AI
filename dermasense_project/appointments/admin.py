from django.contrib import admin
from .models import Appointment, Notification


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = ("appointment_code", "patient", "doctor", "slot", "status", "created_at")
    list_filter = ("status",)
    search_fields = ("appointment_code", "patient__email", "doctor__user__full_name")


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ("recipient", "title", "channel", "is_read", "sent_at")
    list_filter = ("channel", "is_read")
