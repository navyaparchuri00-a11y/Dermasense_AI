"""Admin-facing model facade re-exporting platform management models."""

from accounts.models import CustomUser
from appointments.models import Appointment
from doctors.models import DoctorProfile, DoctorVerificationDoc
from scanner.models import PredictionResult, SkinScan
from wellness.models import Complaint

__all__ = [
    "CustomUser",
    "DoctorProfile",
    "DoctorVerificationDoc",
    "Appointment",
    "Complaint",
    "SkinScan",
    "PredictionResult",
]
