"""User-facing model facade re-exporting patient, scan, and appointment models."""

from accounts.models import CustomUser, UserProfile
from appointments.models import Appointment, Notification
from scanner.models import PredictionResult, Reminder, ScanHistory, SkinScan
from wellness.models import Complaint

__all__ = [
    "CustomUser",
    "UserProfile",
    "SkinScan",
    "PredictionResult",
    "ScanHistory",
    "Reminder",
    "Appointment",
    "Notification",
    "Complaint",
]
