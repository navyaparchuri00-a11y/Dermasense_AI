"""Business logic helpers for doctor slot generation and GPS distance calculation."""

import math
from datetime import datetime, timedelta
from django.db import transaction
from .models import AppointmentSlot, DoctorAvailability


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Compute great-circle distance in kilometers between two GPS points."""
    earth_radius_km = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lam = math.radians(lon2 - lon1)
    a = (
        math.sin(d_phi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lam / 2) ** 2
    )
    return round(2 * earth_radius_km * math.atan2(math.sqrt(a), math.sqrt(1 - a)), 2)


def generate_slots_for_availability(availability: DoctorAvailability) -> int:
    """Split a DoctorAvailability window into concrete AppointmentSlot rows.

    Returns the number of newly created slots (skips any already-existing times).
    """
    base_date = availability.available_date
    cursor = datetime.combine(base_date, availability.start_time)
    window_end = datetime.combine(base_date, availability.end_time)
    step = timedelta(minutes=availability.slot_duration_minutes)

    created_count = 0
    with transaction.atomic():
        while cursor + step <= window_end:
            slot_start = cursor.time()
            slot_end = (cursor + step).time()
            _, created = AppointmentSlot.objects.get_or_create(
                doctor=availability.doctor,
                date=base_date,
                start_time=slot_start,
                defaults={
                    "availability": availability,
                    "end_time": slot_end,
                },
            )
            if created:
                created_count += 1
            cursor += step

    return created_count
