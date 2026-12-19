from django.contrib import admin
from .models import Complaint, Feedback, PlatformSetting


@admin.register(Complaint)
class ComplaintAdmin(admin.ModelAdmin):
    list_display = ("id", "email", "category", "status", "created_at")
    list_filter = ("category", "status")
    search_fields = ("email", "name", "subject", "message")


@admin.register(Feedback)
class FeedbackAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "email", "rating", "is_reviewed", "created_at")
    list_filter = ("rating", "is_reviewed")
    search_fields = ("name", "email", "comments")


@admin.register(PlatformSetting)
class PlatformSettingAdmin(admin.ModelAdmin):
    list_display = ("site_name", "support_email", "support_phone", "updated_at")
