from django.contrib import admin
from .models import PredictionResult, Reminder, ScanHistory, SkinScan


@admin.register(SkinScan)
class SkinScanAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "source", "body_site", "quality_passed", "uploaded_at")
    list_filter = ("source", "quality_passed")
    search_fields = ("user__email", "body_site")


@admin.register(PredictionResult)
class PredictionResultAdmin(admin.ModelAdmin):
    list_display = ("id", "scan", "predicted_class", "confidence_score", "is_uncertain", "created_at")
    list_filter = ("predicted_class", "is_uncertain")


@admin.register(ScanHistory)
class ScanHistoryAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "scan", "is_flagged_for_doctor", "recorded_at")


@admin.register(Reminder)
class ReminderAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "title", "remind_at", "is_completed")
    list_filter = ("is_completed",)
