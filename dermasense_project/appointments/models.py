"""Database models for atomic appointments and notifications."""

import uuid
from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone


def generate_appointment_code() -> str:
    """Generate a unique human-readable appointment ID (e.g., DSA-20261210-A1B2C3)."""
    date_part = timezone.now().strftime("%Y%m%d")
    rand_part = uuid.uuid4().hex[:6].upper()
    return f"DSA-{date_part}-{rand_part}"


class Appointment(models.Model):
    """Two-sided appointment linking a patient, verified doctor, and concrete slot."""

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending Doctor Confirmation"
        CONFIRMED = "CONFIRMED", "Confirmed"
        REJECTED = "REJECTED", "Rejected by Doctor"
        CANCELLED = "CANCELLED", "Cancelled by Patient"
        RESCHEDULE_REQUESTED = "RESCHEDULE_REQUESTED", "Reschedule Requested"
        COMPLETED = "COMPLETED", "Completed"

    ACTIVE_STATUSES = [
        Status.PENDING,
        Status.CONFIRMED,
        Status.RESCHEDULE_REQUESTED,
        Status.COMPLETED,
    ]

    appointment_code = models.CharField(
        max_length=24,
        unique=True,
        default=generate_appointment_code,
        editable=False,
    )
    patient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="patient_appointments",
    )
    doctor = models.ForeignKey(
        "doctors.DoctorProfile",
        on_delete=models.CASCADE,
        related_name="doctor_appointments",
    )
    slot = models.ForeignKey(
        "doctors.AppointmentSlot",
        on_delete=models.PROTECT,
        related_name="appointments",
    )
    linked_scan = models.ForeignKey(
        "scanner.SkinScan",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="appointments",
    )
    status = models.CharField(
        max_length=25,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )
    patient_notes = models.TextField(blank=True)
    doctor_notes = models.TextField(blank=True)
    reschedule_requested_note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["slot"],
                condition=Q(
                    status__in=[
                        "PENDING",
                        "CONFIRMED",
                        "RESCHEDULE_REQUESTED",
                        "COMPLETED",
                    ]
                ),
                name="unique_active_booking_per_slot",
            )
        ]

    def __str__(self) -> str:
        return f"{self.appointment_code} ({self.get_status_display()})"


class Notification(models.Model):
    """Tracks in-app, email, and SMS notification logs for users and doctors."""

    class Channel(models.TextChoices):
        IN_APP = "IN_APP", "In-App"
        EMAIL = "EMAIL", "Email"
        SMS = "SMS", "SMS"

    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
    )
    title = models.CharField(max_length=150)
    message = models.TextField()
    channel = models.CharField(
        max_length=20,
        choices=Channel.choices,
        default=Channel.IN_APP,
    )
    is_read = models.BooleanField(default=False)
    sent_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-sent_at"]

    def __str__(self) -> str:
        return f"{self.channel}: {self.title} -> {self.recipient.email}"
