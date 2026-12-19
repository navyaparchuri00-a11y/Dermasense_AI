"""Database models for user complaints and support requests."""

from django.conf import settings
from django.db import models


class Complaint(models.Model):
    """Stores support inquiries and formal complaints for Admin resolution."""

    class Category(models.TextChoices):
        GENERAL = "GENERAL", "General Inquiry"
        APPOINTMENT = "APPOINTMENT", "Appointment Issue / Complaint"
        DOCTOR_VERIFICATION = "DOCTOR_VERIFICATION", "Doctor Verification Help"
        TECHNICAL = "TECHNICAL", "Technical Bug / AI Feedback"

    class Status(models.TextChoices):
        OPEN = "OPEN", "Open"
        IN_REVIEW = "IN_REVIEW", "In Review"
        RESOLVED = "RESOLVED", "Resolved"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="complaints",
    )
    name = models.CharField(max_length=150)
    email = models.EmailField()
    category = models.CharField(
        max_length=30,
        choices=Category.choices,
        default=Category.GENERAL,
    )
    appointment = models.ForeignKey(
        "appointments.Appointment",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="complaints",
    )
    subject = models.CharField(max_length=200, blank=True)
    message = models.TextField()
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.OPEN,
        db_index=True,
    )
    admin_response = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"Complaint #{self.pk} ({self.get_status_display()}) - {self.email}"



class Feedback(models.Model):
    """Stores user ratings and general platform feedback for Admin review."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="feedback_entries",
    )
    name = models.CharField(max_length=150)
    email = models.EmailField()
    rating = models.PositiveSmallIntegerField(default=5)
    comments = models.TextField()
    is_reviewed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"Feedback #{self.pk} ({self.rating}/5) - {self.email}"


class PlatformSetting(models.Model):
    """Singleton platform information managed by Admin and displayed across portals."""

    site_name = models.CharField(max_length=120, default="DermaSense AI")
    safety_banner_text = models.CharField(
        max_length=300,
        default="DermaSense AI does not provide medical diagnoses or prescriptions. Always consult a qualified dermatologist.",
    )
    support_email = models.EmailField(default="support@dermasense.local")
    support_phone = models.CharField(max_length=40, default="+91-800-000-0000")
    support_hours = models.CharField(
        max_length=120, default="Monday - Saturday, 9:00 AM - 6:00 PM IST"
    )
    about_mission = models.TextField(
        default=(
            "DermaSense AI is a final-year B.Tech major project combining computer vision, "
            "explainable deep learning (Grad-CAM), and real two-sided appointment scheduling "
            "to bridge early skin-health awareness and verified specialist care."
        )
    )
    maintenance_notice = models.CharField(max_length=255, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    @classmethod
    def get_solo(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    def __str__(self) -> str:
        return f"Platform Info ({self.site_name})"
