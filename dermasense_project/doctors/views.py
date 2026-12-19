"""Doctor search, profile, and Doctor Portal views."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.decorators import role_required
from accounts.models import CustomUser
from appointments.models import Appointment
from .forms import DoctorAvailabilityForm, DoctorProfileForm, DoctorVerificationDocForm
from .models import AppointmentSlot, DoctorProfile, DoctorVerificationDoc
from .services import generate_slots_for_availability, haversine_km


def search_view(request):
    """Display ONLY admin-verified doctors with optional city, text, and GPS distance sorting."""
    city_q = (request.GET.get("city") or "").strip()
    text_q = (request.GET.get("q") or "").strip()
    lat_raw = (request.GET.get("lat") or "").strip()
    lng_raw = (request.GET.get("lng") or "").strip()

    user_lat = user_lng = None
    try:
        if lat_raw and lng_raw:
            user_lat = float(lat_raw)
            user_lng = float(lng_raw)
    except ValueError:
        user_lat = user_lng = None

    doctors_qs = DoctorProfile.objects.filter(
        verification_status=DoctorProfile.VerificationStatus.VERIFIED
    ).select_related("user")

    if not (city_q or text_q or (user_lat is not None and user_lng is not None)):
        doctors_qs = DoctorProfile.objects.none()
    if city_q:
        doctors_qs = doctors_qs.filter(city__icontains=city_q)
    if text_q:
        doctors_qs = doctors_qs.filter(
            Q(user__full_name__icontains=text_q)
            | Q(specialization__icontains=text_q)
            | Q(clinic_name__icontains=text_q)
        )

    doctors_list = list(doctors_qs)
    for doc in doctors_list:
        if (
            user_lat is not None
            and user_lng is not None
            and doc.latitude is not None
            and doc.longitude is not None
        ):
            doc.distance_km = haversine_km(
                user_lat, user_lng, float(doc.latitude), float(doc.longitude)
            )
        else:
            doc.distance_km = None

    if user_lat is not None and user_lng is not None:
        doctors_list.sort(
            key=lambda d: (d.distance_km is None, d.distance_km if d.distance_km is not None else 0)
        )

    return render(
        request,
        "doctors/search.html",
        {
            "doctors": doctors_list,
            "gps_active": user_lat is not None and user_lng is not None,
            "user_lat": lat_raw,
            "user_lng": lng_raw,
        },
    )


def detail_preview_view(request, doctor_id=None):
    """View a verified doctor's profile and real unbooked, unblocked slots."""
    doctor = None
    available_slots = []
    if doctor_id is not None:
        doctor = get_object_or_404(
            DoctorProfile.objects.select_related("user"),
            pk=doctor_id,
            verification_status=DoctorProfile.VerificationStatus.VERIFIED,
        )
        available_slots = doctor.slots.filter(is_booked=False, is_blocked=False)
    return render(
        request,
        "doctors/detail.html",
        {"doctor": doctor, "available_slots": available_slots},
    )


@role_required(CustomUser.Role.DOCTOR)
def doctor_dashboard_view(request):
    """Main Doctor Portal: profile setup, credential docs, slots, and appointments."""
    doctor_profile = DoctorProfile.objects.filter(user=request.user).first()

    if request.method == "POST":
        profile_form = DoctorProfileForm(request.POST, instance=doctor_profile)
        if profile_form.is_valid():
            profile = profile_form.save(commit=False)
            profile.user = request.user
            profile.save()
            messages.success(request, "Professional clinic profile saved.")
            return redirect("doctors:dashboard")
    else:
        profile_form = DoctorProfileForm(instance=doctor_profile)

    doc_form = DoctorVerificationDocForm()
    avail_form = DoctorAvailabilityForm()

    docs = doctor_profile.verification_docs.all() if doctor_profile else []
    slots = doctor_profile.slots.all()[:30] if doctor_profile else []
    appt_tab = (request.GET.get("tab") or "all").lower()
    if doctor_profile:
        appt_qs = Appointment.objects.filter(doctor=doctor_profile).select_related(
            "patient", "slot", "linked_scan"
        )
        if appt_tab == "requests":
            appt_qs = appt_qs.filter(
                status__in=[
                    Appointment.Status.PENDING,
                    Appointment.Status.RESCHEDULE_REQUESTED,
                ]
            )
        elif appt_tab == "confirmed":
            appt_qs = appt_qs.filter(status=Appointment.Status.CONFIRMED)
        elif appt_tab == "history":
            appt_qs = appt_qs.filter(
                status__in=[
                    Appointment.Status.COMPLETED,
                    Appointment.Status.CANCELLED,
                    Appointment.Status.REJECTED,
                ]
            )
        appointments = appt_qs
    else:
        appointments = []

    context = {
        "doctor_profile": doctor_profile,
        "profile_form": profile_form,
        "doc_form": doc_form,
        "avail_form": avail_form,
        "docs": docs,
        "slots": slots,
        "appointments": appointments,
        "appt_tab": appt_tab,
        "pending_count": (
            Appointment.objects.filter(
                doctor=doctor_profile, status=Appointment.Status.PENDING
            ).count()
            if doctor_profile
            else 0
        ),
        "confirmed_count": (
            Appointment.objects.filter(
                doctor=doctor_profile, status=Appointment.Status.CONFIRMED
            ).count()
            if doctor_profile
            else 0
        ),
        "open_slots_count": (
            doctor_profile.slots.filter(is_booked=False, is_blocked=False).count()
            if doctor_profile
            else 0
        ),
    }
    return render(request, "doctors/doctor_dashboard.html", context)


@role_required(CustomUser.Role.DOCTOR)
@require_POST
def upload_verification_doc_view(request):
    doctor_profile = DoctorProfile.objects.filter(user=request.user).first()
    if not doctor_profile:
        messages.error(request, "Please save your professional clinic profile first.")
        return redirect("doctors:dashboard")

    form = DoctorVerificationDocForm(request.POST, request.FILES)
    if form.is_valid():
        doc = form.save(commit=False)
        doc.doctor = doctor_profile
        doc.save()
        messages.success(request, "Verification document uploaded for Admin review.")
    else:
        messages.error(request, "Invalid document upload. Supported: PDF, JPG, PNG.")
    return redirect("doctors:dashboard")


@role_required(CustomUser.Role.DOCTOR)
@require_POST
def create_availability_view(request):
    doctor_profile = DoctorProfile.objects.filter(user=request.user).first()
    if not doctor_profile:
        messages.error(request, "Please complete your clinic profile first.")
        return redirect("doctors:dashboard")

    form = DoctorAvailabilityForm(request.POST)
    if form.is_valid():
        availability = form.save(commit=False)
        availability.doctor = doctor_profile
        availability.save()
        count = generate_slots_for_availability(availability)
        messages.success(
            request,
            f"Published availability and generated {count} time slot(s).",
        )
    else:
        for err in form.errors.values():
            messages.error(request, " ".join(err))
    return redirect("doctors:dashboard")


@role_required(CustomUser.Role.DOCTOR)
@require_POST
def toggle_slot_block_view(request, slot_id: int):
    slot = get_object_or_404(AppointmentSlot, pk=slot_id, doctor__user=request.user)
    if slot.is_booked:
        messages.error(request, "Cannot block a slot that is already booked.")
    else:
        slot.is_blocked = not slot.is_blocked
        slot.save(update_fields=["is_blocked"])
        messages.info(request, "Slot availability updated.")
    return redirect("doctors:dashboard")


@role_required(CustomUser.Role.DOCTOR)
@require_POST
def delete_slot_view(request, slot_id: int):
    slot = get_object_or_404(AppointmentSlot, pk=slot_id, doctor__user=request.user)
    if slot.is_booked:
        messages.error(request, "Cannot delete a booked slot.")
    else:
        slot.delete()
        messages.info(request, "Time slot removed.")
    return redirect("doctors:dashboard")


@login_required
def protected_doc_view(request, doc_id: int):
    """Serve doctor verification documents only to the owning doctor or Admins."""
    doc = get_object_or_404(DoctorVerificationDoc.objects.select_related("doctor__user"), pk=doc_id)
    is_admin = request.user.is_superuser or request.user.role == CustomUser.Role.ADMIN
    is_owner = doc.doctor.user_id == request.user.id
    if not (is_admin or is_owner):
        raise Http404("Document not found.")
    if not doc.document_file or not doc.document_file.storage.exists(doc.document_file.name):
        raise Http404("File missing.")
    return FileResponse(doc.document_file.open("rb"))
