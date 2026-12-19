"""Database models for skin scans, AI predictions, scan history, and reminders."""

from django.conf import settings
from django.core.validators import FileExtensionValidator, MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models.signals import post_delete
from django.dispatch import receiver


def _delete_file_field(field_file) -> None:
    """Safely remove an uploaded file from storage when its DB record is deleted."""
    if field_file and field_file.name:
        storage = field_file.storage
        if storage.exists(field_file.name):
            storage.delete(field_file.name)


class SkinScan(models.Model):
    """Stores an uploaded or camera-captured skin image and OpenCV quality checks."""

    class Source(models.TextChoices):
        UPLOAD = "UPLOAD", "File Upload"
        CAMERA = "CAMERA", "Live Camera"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="skin_scans",
    )
    image = models.ImageField(
        upload_to="scans/%Y/%m/",
        validators=[FileExtensionValidator(["jpg", "jpeg", "png"])],
    )
    source = models.CharField(
        max_length=20,
        choices=Source.choices,
        default=Source.UPLOAD,
    )
    body_site = models.CharField(max_length=120, blank=True)
    blur_score = models.FloatField(null=True, blank=True)
    brightness_score = models.FloatField(null=True, blank=True)
    quality_passed = models.BooleanField(default=True)
    quality_notes = models.CharField(max_length=255, blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-uploaded_at"]

    def __str__(self) -> str:
        return f"Scan #{self.pk} by {self.user.email}"


class PredictionResult(models.Model):
    """Stores CNN prediction output, confidence score, and Grad-CAM visuals."""

    scan = models.OneToOneField(
        SkinScan,
        on_delete=models.CASCADE,
        related_name="prediction",
    )
    predicted_class = models.CharField(max_length=120, db_index=True)
    confidence_score = models.FloatField(
        validators=[MinValueValidator(0.0), MaxValueValidator(1.0)]
    )
    all_probabilities = models.JSONField(default=dict)
    is_uncertain = models.BooleanField(default=False)
    gradcam_heatmap = models.ImageField(upload_to="gradcam/heatmaps/%Y/%m/", blank=True)
    gradcam_overlay = models.ImageField(upload_to="gradcam/overlays/%Y/%m/", blank=True)
    gradcam_explanation = models.TextField(blank=True)
    model_version = models.CharField(max_length=80, default="DermaSense_MobileNetV2")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    @property
    def confidence_pct(self) -> float:
        return round(self.confidence_score * 100.0, 2)

    def __str__(self) -> str:
        return f"{self.predicted_class} ({self.confidence_pct}%) for Scan #{self.scan_id}"


class ScanHistory(models.Model):
    """Tracks patient scan history notes and follow-up flags."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="scan_histories",
    )
    scan = models.OneToOneField(
        SkinScan,
        on_delete=models.CASCADE,
        related_name="history_entry",
    )
    user_notes = models.TextField(blank=True)
    is_flagged_for_doctor = models.BooleanField(default=False)
    recorded_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-recorded_at"]
        verbose_name_plural = "Scan histories"

    def __str__(self) -> str:
        return f"History #{self.pk} (Scan #{self.scan_id})"


class Reminder(models.Model):
    """Personal skin-monitoring follow-up reminder for patients."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="reminders",
    )
    scan = models.ForeignKey(
        SkinScan,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="reminders",
    )
    title = models.CharField(max_length=150)
    notes = models.TextField(blank=True)
    remind_at = models.DateTimeField(db_index=True)
    is_completed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["remind_at"]

    def __str__(self) -> str:
        return f"{self.title} ({self.user.email})"


@receiver(post_delete, sender=SkinScan)
def cleanup_skin_scan_file(sender, instance, **kwargs):
    _delete_file_field(instance.image)


@receiver(post_delete, sender=PredictionResult)
def cleanup_prediction_files(sender, instance, **kwargs):
    _delete_file_field(instance.gradcam_heatmap)
    _delete_file_field(instance.gradcam_overlay)
