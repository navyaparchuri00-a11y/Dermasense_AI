"""Database models for verified doctors, credentials, availability, and slots."""

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator, MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import F, Q


class DoctorProfile(models.Model):
    """Professional clinic profile for a dermatologist (requires Admin verification)."""

    class VerificationStatus(models.TextChoices):
        PENDING = "PENDING", "Pending Verification"
        VERIFIED = "VERIFIED", "Verified"
        REJECTED = "REJECTED", "Rejected"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="doctor_profile",
    )
    medical_license_number = models.CharField(max_length=80, unique=True)
    specialization = models.CharField(max_length=120, default="Dermatology")
    qualifications = models.CharField(max_length=200)
    experience_years = models.PositiveIntegerField(default=0)
    clinic_name = models.CharField(max_length=160)
    clinic_address = models.TextField()
    city = models.CharField(max_length=100, db_index=True)
    state = models.CharField(max_length=100, blank=True)
    pincode = models.CharField(max_length=15, blank=True)
    clinic_phone = models.CharField(max_length=20)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    consultation_fee = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        validators=[MinValueValidator(0)],
    )
    bio = models.TextField(blank=True)
    verification_status = models.CharField(
        max_length=20,
        choices=VerificationStatus.choices,
        default=VerificationStatus.PENDING,
        db_index=True,
    )
    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="verified_doctors",
    )
    verified_at = models.DateTimeField(null=True, blank=True)
    rejection_reason = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["user__full_name"]

    @property
    def is_verified(self) -> bool:
        return self.verification_status == self.VerificationStatus.VERIFIED

    def __str__(self) -> str:
        return f"Dr. {self.user.full_name} ({self.get_verification_status_display()})"


class DoctorVerificationDoc(models.Model):
    """Uploaded credential documents reviewed by Admin before verifying a doctor."""

    class DocumentType(models.TextChoices):
        LICENSE = "LICENSE", "Medical Council Registration"
        DEGREE = "DEGREE", "Dermatology Degree Certificate"
        ID_PROOF = "ID_PROOF", "Government ID Proof"
        CLINIC_REG = "CLINIC_REG", "Clinic Registration"

    doctor = models.ForeignKey(
        DoctorProfile,
        on_delete=models.CASCADE,
        related_name="verification_docs",
    )
    doc_type = models.CharField(max_length=30, choices=DocumentType.choices)
    document_file = models.FileField(
        upload_to="doctor_docs/%Y/%m/",
        validators=[FileExtensionValidator(["pdf", "jpg", "jpeg", "png"])],
    )
    notes = models.CharField(max_length=255, blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-uploaded_at"]

    def __str__(self) -> str:
        return f"{self.get_doc_type_display()} - {self.doctor}"


class DoctorAvailability(models.Model):
    """Date-based availability window published by a verified doctor."""

    doctor = models.ForeignKey(
        DoctorProfile,
        on_delete=models.CASCADE,
        related_name="availabilities",
    )
    available_date = models.DateField(db_index=True)
    start_time = models.TimeField()
    end_time = models.TimeField()
    slot_duration_minutes = models.PositiveIntegerField(
        default=30,
        validators=[MinValueValidator(10), MaxValueValidator(120)],
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["available_date", "start_time"]
        verbose_name_plural = "Doctor availabilities"
        constraints = [
            models.CheckConstraint(
                check=Q(end_time__gt=F("start_time")),
                name="availability_end_after_start",
            )
        ]

    def clean(self):
        if self.start_time and self.end_time and self.end_time <= self.start_time:
            raise ValidationError("End time must be after start time.")

    def __str__(self) -> str:
        return f"{self.doctor} | {self.available_date} {self.start_time}-{self.end_time}"


class AppointmentSlot(models.Model):
    """Individual bookable time slot belonging to a doctor."""

    doctor = models.ForeignKey(
        DoctorProfile,
        on_delete=models.CASCADE,
        related_name="slots",
    )
    availability = models.ForeignKey(
        DoctorAvailability,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="generated_slots",
    )
    date = models.DateField(db_index=True)
    start_time = models.TimeField()
    end_time = models.TimeField()
    is_booked = models.BooleanField(default=False, db_index=True)
    is_blocked = models.BooleanField(default=False)

    class Meta:
        ordering = ["date", "start_time"]
        constraints = [
            models.UniqueConstraint(
                fields=["doctor", "date", "start_time"],
                name="unique_doctor_slot_datetime",
            ),
            models.CheckConstraint(
                check=Q(end_time__gt=F("start_time")),
                name="slot_end_after_start",
            ),
        ]

    def clean(self):
        if self.start_time and self.end_time and self.end_time <= self.start_time:
            raise ValidationError("Slot end time must be after start time.")

    def __str__(self) -> str:
        state = "Booked" if self.is_booked else ("Blocked" if self.is_blocked else "Open")
        return f"{self.doctor} | {self.date} {self.start_time} [{state}]"
