"""Template context processor exposing Admin-managed platform information."""

from django.db import OperationalError, ProgrammingError

from .models import PlatformSetting


_FALLBACK_INFO = {
    "site_name": "DermaSense AI",
    "safety_banner_text": (
        "DermaSense AI does not provide medical diagnoses or prescriptions. "
        "Always consult a qualified dermatologist."
    ),
    "support_email": "support@dermasense.local",
    "support_phone": "+91-800-000-0000",
    "support_hours": "Monday - Saturday, 9:00 AM - 6:00 PM IST",
    "about_mission": (
        "DermaSense AI is a final-year B.Tech major project combining computer vision, "
        "explainable deep learning (Grad-CAM), and real two-sided appointment scheduling "
        "to bridge early skin-health awareness and verified specialist care."
    ),
    "maintenance_notice": "",
}


def platform_settings(request):
    """Attach singleton PlatformSetting safely to every template."""
    try:
        info = PlatformSetting.get_solo()
    except (OperationalError, ProgrammingError):
        info = _FALLBACK_INFO
    return {"platform_info": info}
