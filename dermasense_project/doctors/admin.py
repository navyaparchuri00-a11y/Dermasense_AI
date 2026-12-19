from django.contrib import admin
from .models import AppointmentSlot, DoctorAvailability, DoctorProfile, DoctorVerificationDoc


@admin.register(DoctorProfile)
class DoctorProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "medical_license_number", "city", "consultation_fee", "verification_status")
    list_filter = ("verification_status", "city")
    search_fields = ("user__full_name", "user__email", "medical_license_number", "clinic_name")


@admin.register(DoctorVerificationDoc)
class DoctorVerificationDocAdmin(admin.ModelAdmin):
    list_display = ("doctor", "doc_type", "uploaded_at")
    list_filter = ("doc_type",)


@admin.register(DoctorAvailability)
class DoctorAvailabilityAdmin(admin.ModelAdmin):
    list_display = ("doctor", "available_date", "start_time", "end_time", "slot_duration_minutes", "is_active")
    list_filter = ("available_date", "is_active")


@admin.register(AppointmentSlot)
class AppointmentSlotAdmin(admin.ModelAdmin):
    list_display = ("doctor", "date", "start_time", "end_time", "is_booked", "is_blocked")
    list_filter = ("date", "is_booked", "is_blocked")
