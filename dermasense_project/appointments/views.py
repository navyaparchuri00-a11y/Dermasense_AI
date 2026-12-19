"""Two-sided transactional appointment booking, management, and history views."""

from datetime import date
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.decorators import role_required
from accounts.models import CustomUser
from doctors.models import AppointmentSlot, DoctorProfile
from scanner.models import SkinScan
from .models import Appointment, Notification
from .services.notifications import notify_user


@login_required
def book_view(request):
    """Book a verified doctor's open time slot atomically without double-booking."""
    doctor_id = request.GET.get("doctor") or request.POST.get("doctor_id")
    preselected_slot_id = request.GET.get("slot") or request.POST.get("slot_id")

    selected_doctor = None
    if preselected_slot_id:
        slot_obj = AppointmentSlot.objects.filter(
            pk=preselected_slot_id,
            doctor__verification_status=DoctorProfile.VerificationStatus.VERIFIED,
        ).select_related("doctor__user").first()
        if slot_obj:
            selected_doctor = slot_obj.doctor
    if selected_doctor is None and doctor_id:
        selected_doctor = DoctorProfile.objects.filter(
            pk=doctor_id,
            verification_status=DoctorProfile.VerificationStatus.VERIFIED,
        ).select_related("user").first()

    if request.method == "POST":
        slot_id = request.POST.get("slot_id")
        patient_notes = (request.POST.get("notes") or "").strip()
        scan_id = request.POST.get("linked_scan_id")

        if not slot_id:
            messages.error(request, "Please select an available date and time slot.")
            return redirect(request.get_full_path())

        linked_scan = None
        if scan_id:
            linked_scan = SkinScan.objects.filter(pk=scan_id, user=request.user).first()

        try:
            with transaction.atomic():
                slot = (
                    AppointmentSlot.objects.select_for_update()
                    .select_related("doctor__user")
                    .get(pk=slot_id)
                )
                if not slot.doctor.is_verified:
                    messages.error(request, "This doctor is not currently verified.")
                    return redirect("doctors:search")
                if slot.doctor.user_id == request.user.id:
                    messages.error(request, "You cannot book an appointment with yourself.")
                    return redirect("doctors:search")
                if slot.date < date.today():
                    messages.error(request, "Cannot book a time slot in the past.")
                    return redirect("doctors:detail", doctor_id=slot.doctor_id)
                if slot.is_booked or slot.is_blocked:
                    messages.error(request, "Sorry, that slot was just booked or blocked. Please pick another.")
                    return redirect("doctors:detail", doctor_id=slot.doctor_id)

                appointment = Appointment.objects.create(
                    patient=request.user,
                    doctor=slot.doctor,
                    slot=slot,
                    linked_scan=linked_scan,
                    patient_notes=patient_notes,
                    status=Appointment.Status.PENDING,
                )
                slot.is_booked = True
                slot.save(update_fields=["is_booked"])
        except AppointmentSlot.DoesNotExist:
            messages.error(request, "Selected time slot no longer exists.")
            return redirect("doctors:search")
        except IntegrityError:
            messages.error(request, "This slot is already reserved. Please select another slot.")
            return redirect("doctors:search")

        notify_user(
            request.user,
            title=f"Appointment Request Sent ({appointment.appointment_code})",
            message=(
                f"Your appointment request ({appointment.appointment_code}) with "
                f"Dr. {appointment.doctor.user.full_name} on {appointment.slot.date} at "
                f"{appointment.slot.start_time.strftime('%H:%M')} has been submitted."
            ),
        )
        notify_user(
            appointment.doctor.user,
            title=f"New Appointment Request ({appointment.appointment_code})",
            message=(
                f"Patient {request.user.full_name} requested a consultation on "
                f"{appointment.slot.date} at {appointment.slot.start_time.strftime('%H:%M')}."
            ),
        )
        messages.success(
            request,
            f"Appointment requested! Your Booking ID is {appointment.appointment_code}.",
        )
        return redirect("appointments:history")

    available_slots = []
    if selected_doctor:
        available_slots = selected_doctor.slots.filter(
            date__gte=date.today(), is_booked=False, is_blocked=False
        )

    verified_doctors = DoctorProfile.objects.filter(
        verification_status=DoctorProfile.VerificationStatus.VERIFIED
    ).select_related("user")
    user_scans = SkinScan.objects.filter(user=request.user).select_related("prediction")[:10]

    return render(
        request,
        "appointments/book.html",
        {
            "selected_doctor": selected_doctor,
            "available_slots": available_slots,
            "verified_doctors": verified_doctors,
            "preselected_slot_id": str(preselected_slot_id or ""),
            "user_scans": user_scans,
        },
    )


@login_required
def history_view(request):
    appointments = Appointment.objects.filter(patient=request.user).select_related(
        "doctor__user", "slot", "linked_scan"
    )
    notifications = Notification.objects.filter(recipient=request.user)[:8]
    return render(
        request,
        "appointments/history.html",
        {"appointments": appointments, "notifications": notifications},
    )


@login_required
@require_POST
def cancel_appointment_view(request, appointment_id: int):
    with transaction.atomic():
        appointment = get_object_or_404(
            Appointment.objects.select_for_update().select_related("slot", "doctor__user"),
            pk=appointment_id,
            patient=request.user,
        )
        if appointment.status in (
            Appointment.Status.CANCELLED,
            Appointment.Status.REJECTED,
            Appointment.Status.COMPLETED,
        ):
            messages.warning(request, "This appointment can no longer be cancelled.")
            return redirect("appointments:history")

        appointment.status = Appointment.Status.CANCELLED
        appointment.save(update_fields=["status", "updated_at"])

        slot = AppointmentSlot.objects.select_for_update().get(pk=appointment.slot_id)
        slot.is_booked = False
        slot.save(update_fields=["is_booked"])

    notify_user(
        appointment.doctor.user,
        title=f"Appointment Cancelled ({appointment.appointment_code})",
        message=f"Patient {request.user.full_name} cancelled booking {appointment.appointment_code}.",
    )
    messages.info(request, f"Appointment {appointment.appointment_code} cancelled and slot released.")
    return redirect("appointments:history")


@login_required
@require_POST
def request_reschedule_view(request, appointment_id: int):
    note = (request.POST.get("reschedule_note") or "").strip()
    appointment = get_object_or_404(
        Appointment.objects.select_related("doctor__user"),
        pk=appointment_id,
        patient=request.user,
    )
    if appointment.status not in (Appointment.Status.PENDING, Appointment.Status.CONFIRMED):
        messages.warning(request, "Rescheduling can only be requested for pending or confirmed appointments.")
        return redirect("appointments:history")

    appointment.status = Appointment.Status.RESCHEDULE_REQUESTED
    appointment.reschedule_requested_note = note or "Patient requested a new time."
    appointment.save(update_fields=["status", "reschedule_requested_note", "updated_at"])

    notify_user(
        appointment.doctor.user,
        title=f"Reschedule Requested ({appointment.appointment_code})",
        message=f"Patient {request.user.full_name} requested rescheduling: {appointment.reschedule_requested_note}",
    )
    messages.success(request, f"Reschedule request sent for {appointment.appointment_code}.")
    return redirect("appointments:history")


@role_required(CustomUser.Role.DOCTOR)
@require_POST
def doctor_update_appointment_view(request, appointment_id: int):
    """Allow the assigned verified doctor to accept, reject, or complete an appointment."""
    action = request.POST.get("action")
    doctor_notes = (request.POST.get("doctor_notes") or "").strip()

    with transaction.atomic():
        appointment = get_object_or_404(
            Appointment.objects.select_for_update().select_related("patient", "slot", "doctor__user"),
            pk=appointment_id,
            doctor__user=request.user,
        )
        slot = AppointmentSlot.objects.select_for_update().get(pk=appointment.slot_id)

        if action == "confirm" and appointment.status in (
            Appointment.Status.PENDING,
            Appointment.Status.RESCHEDULE_REQUESTED,
        ):
            appointment.status = Appointment.Status.CONFIRMED
            if doctor_notes:
                appointment.doctor_notes = doctor_notes
            appointment.save()
            notify_user(
                appointment.patient,
                title=f"Appointment Confirmed ({appointment.appointment_code})",
                message=(
                    f"Dr. {appointment.doctor.user.full_name} confirmed your appointment on "
                    f"{slot.date} at {slot.start_time.strftime('%H:%M')}."
                ),
            )
            messages.success(request, f"Confirmed {appointment.appointment_code}.")

        elif action == "reject" and appointment.status in (
            Appointment.Status.PENDING,
            Appointment.Status.RESCHEDULE_REQUESTED,
            Appointment.Status.CONFIRMED,
        ):
            appointment.status = Appointment.Status.REJECTED
            if doctor_notes:
                appointment.doctor_notes = doctor_notes
            appointment.save()
            slot.is_booked = False
            slot.save(update_fields=["is_booked"])
            notify_user(
                appointment.patient,
                title=f"Appointment Declined ({appointment.appointment_code})",
                message=(
                    f"Dr. {appointment.doctor.user.full_name} could not accommodate "
                    f"{appointment.appointment_code}. {doctor_notes}"
                ),
            )
            messages.info(request, f"Rejected {appointment.appointment_code} and freed slot.")

        elif action == "complete" and appointment.status == Appointment.Status.CONFIRMED:
            appointment.status = Appointment.Status.COMPLETED
            if doctor_notes:
                appointment.doctor_notes = doctor_notes
            appointment.save()
            notify_user(
                appointment.patient,
                title=f"Consultation Completed ({appointment.appointment_code})",
                message=f"Your consultation {appointment.appointment_code} is marked completed.",
            )
            messages.success(request, f"Marked {appointment.appointment_code} as completed.")

    return redirect("doctors:dashboard")



@login_required
def notifications_view(request):
    """Display the user's notification inbox across In-App, Email, and SMS logs."""
    notifications = Notification.objects.filter(recipient=request.user)
    return render(
        request,
        "appointments/notifications.html",
        {"notifications": notifications},
    )


@login_required
@require_POST
def mark_notifications_read_view(request):
    Notification.objects.filter(recipient=request.user, is_read=False).update(is_read=True)
    messages.info(request, "All notifications marked as read.")
    return redirect("appointments:notifications")
