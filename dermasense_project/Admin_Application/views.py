"""Views for Admin_Application: login, dashboard, users, doctors, appointments, complaints, reports, platform info."""

import csv
from django.contrib import messages
from django.contrib.auth import login
from django.core.mail import send_mail
from django.conf import settings
from django.db import transaction
from django.db.models import Count
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.decorators import role_required
from accounts.models import CustomUser
from appointments.models import Appointment, Notification
from doctors.models import AppointmentSlot, DoctorProfile
from scanner.models import PredictionResult, SkinScan
from wellness.models import Complaint, Feedback, PlatformSetting
from .forms import AdminLoginForm


def admin_login_view(request):
    if request.user.is_authenticated and (
        request.user.is_superuser or request.user.role == CustomUser.Role.ADMIN
    ):
        return redirect("admin_app:admin_dashboard")

    if request.method == "POST":
        form = AdminLoginForm(request, data=request.POST)
        if form.is_valid():
            login(request, form.get_user())
            messages.success(request, "Signed in to DermaSense AI Admin Portal.")
            return redirect("admin_app:admin_dashboard")
    else:
        form = AdminLoginForm(request)
    return render(request, "admin_login.html", {"form": form})


@role_required(CustomUser.Role.ADMIN)
def admin_dashboard_view(request):
    context = {
        "total_users": CustomUser.objects.count(),
        "total_doctors": DoctorProfile.objects.count(),
        "pending_doctors": DoctorProfile.objects.filter(
            verification_status=DoctorProfile.VerificationStatus.PENDING
        ).count(),
        "total_appointments": Appointment.objects.count(),
        "open_complaints": Complaint.objects.filter(status=Complaint.Status.OPEN).count(),
        "total_scans": SkinScan.objects.count(),
        "unreviewed_feedback": Feedback.objects.filter(is_reviewed=False).count(),
        "recent_appointments": Appointment.objects.select_related(
            "patient", "doctor__user", "slot"
        )[:5],
        "recent_scans": SkinScan.objects.select_related("user", "prediction")[:5],
    }
    return render(request, "admin_dashboard.html", context)


@role_required(CustomUser.Role.ADMIN)
def manage_users_view(request):
    users = CustomUser.objects.all().order_by("-created_at")
    return render(request, "manage_users.html", {"users": users})


@role_required(CustomUser.Role.ADMIN)
@require_POST
def toggle_user_active_view(request, user_id: int):
    target_user = get_object_or_404(CustomUser, pk=user_id)
    if target_user.id == request.user.id:
        messages.error(request, "You cannot deactivate your own admin account.")
        return redirect("admin_app:manage_users")
    target_user.is_active = not target_user.is_active
    target_user.save(update_fields=["is_active"])
    state = "activated" if target_user.is_active else "deactivated"
    messages.info(request, f"Account {target_user.email} {state}.")
    return redirect("admin_app:manage_users")


@role_required(CustomUser.Role.ADMIN)
def manage_doctors_view(request):
    status_filter = (request.GET.get("status") or "ALL").upper()
    doctors = DoctorProfile.objects.select_related("user").prefetch_related("verification_docs").all()
    if status_filter in dict(DoctorProfile.VerificationStatus.choices):
        doctors = doctors.filter(verification_status=status_filter)
    return render(
        request,
        "manage_doctors.html",
        {
            "doctors": doctors,
            "status_filter": status_filter,
            "status_choices": DoctorProfile.VerificationStatus.choices,
        },
    )


@role_required(CustomUser.Role.ADMIN)
def verify_doctors_view(request):
    pending = (
        DoctorProfile.objects.filter(
            verification_status=DoctorProfile.VerificationStatus.PENDING
        )
        .select_related("user")
        .prefetch_related("verification_docs")
    )
    return render(request, "verify_doctors.html", {"pending_doctors": pending})


@role_required(CustomUser.Role.ADMIN)
@require_POST
def decide_doctor_verification_view(request, doctor_id: int):
    doctor = get_object_or_404(DoctorProfile.objects.select_related("user"), pk=doctor_id)
    decision = request.POST.get("decision")
    if decision == "verify":
        doctor.verification_status = DoctorProfile.VerificationStatus.VERIFIED
        doctor.verified_by = request.user
        doctor.verified_at = timezone.now()
        doctor.rejection_reason = ""
        doctor.save()
        Notification.objects.create(
            recipient=doctor.user,
            title="Doctor Account Verified",
            message="Your credentials were verified by Admin. Patients can now find and book your slots.",
            channel=Notification.Channel.IN_APP,
        )
        send_mail(
            subject="DermaSense AI - Doctor Verification Approved",
            message="Your dermatologist profile has been verified. You can now accept patient appointments.",
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[doctor.user.email],
            fail_silently=True,
        )
        messages.success(request, f"Verified Dr. {doctor.user.full_name}.")
    elif decision == "reject":
        reason = (request.POST.get("reason") or "Submitted credentials could not be verified.").strip()
        doctor.verification_status = DoctorProfile.VerificationStatus.REJECTED
        doctor.rejection_reason = reason
        doctor.save()
        Notification.objects.create(
            recipient=doctor.user,
            title="Doctor Verification Rejected",
            message=f"Reason: {reason}",
            channel=Notification.Channel.IN_APP,
        )
        messages.info(request, f"Rejected verification for Dr. {doctor.user.full_name}.")
    elif decision == "pending":
        doctor.verification_status = DoctorProfile.VerificationStatus.PENDING
        doctor.save(update_fields=["verification_status"])
        messages.info(request, f"Moved Dr. {doctor.user.full_name} back to Pending Verification.")
    next_url = request.POST.get("next")
    if next_url == "manage_doctors":
        return redirect("admin_app:manage_doctors")
    return redirect("admin_app:verify_doctors")


@role_required(CustomUser.Role.ADMIN)
def manage_appointments_view(request):
    status_filter = (request.GET.get("status") or "ALL").upper()
    appointments = Appointment.objects.select_related(
        "patient", "doctor__user", "slot"
    ).all()
    if status_filter in dict(Appointment.Status.choices):
        appointments = appointments.filter(status=status_filter)
    return render(
        request,
        "manage_appointments.html",
        {
            "appointments": appointments,
            "status_filter": status_filter,
            "status_choices": Appointment.Status.choices,
        },
    )


@role_required(CustomUser.Role.ADMIN)
@require_POST
def admin_update_appointment_view(request, appointment_id: int):
    decision = request.POST.get("decision")
    with transaction.atomic():
        appt = get_object_or_404(
            Appointment.objects.select_related("patient", "doctor__user", "slot"),
            pk=appointment_id,
        )
        slot = AppointmentSlot.objects.select_for_update().get(pk=appt.slot_id)
        if decision == "cancel" and appt.status in Appointment.ACTIVE_STATUSES:
            appt.status = Appointment.Status.CANCELLED
            appt.doctor_notes = (
                appt.doctor_notes + "\nCancelled by Platform Admin."
            ).strip()
            appt.save(update_fields=["status", "doctor_notes", "updated_at"])
            slot.is_booked = False
            slot.save(update_fields=["is_booked"])
            Notification.objects.create(
                recipient=appt.patient,
                title=f"Appointment {appt.appointment_code} Cancelled by Admin",
                message=f"Your booking with Dr. {appt.doctor.user.full_name} on {slot.date} was cancelled by Admin.",
                channel=Notification.Channel.IN_APP,
            )
            messages.info(request, f"Cancelled appointment {appt.appointment_code} and released slot.")
        elif decision == "complete" and appt.status == Appointment.Status.CONFIRMED:
            appt.status = Appointment.Status.COMPLETED
            appt.save(update_fields=["status", "updated_at"])
            messages.success(request, f"Marked {appt.appointment_code} as Completed.")
    return redirect("admin_app:manage_appointments")


@role_required(CustomUser.Role.ADMIN)
def manage_complaints_view(request):
    complaints = Complaint.objects.select_related("user", "appointment").all()
    return render(
        request,
        "manage_complaints.html",
        {"complaints": complaints, "status_choices": Complaint.Status.choices},
    )


@role_required(CustomUser.Role.ADMIN)
@require_POST
def update_complaint_view(request, complaint_id: int):
    complaint = get_object_or_404(Complaint, pk=complaint_id)
    new_status = request.POST.get("status", complaint.status)
    admin_response = (request.POST.get("admin_response") or "").strip()
    if new_status in dict(Complaint.Status.choices):
        complaint.status = new_status
    complaint.admin_response = admin_response
    complaint.save()
    if complaint.email:
        send_mail(
            subject=f"DermaSense AI Ticket #{complaint.id} Update ({complaint.get_status_display()})",
            message=(
                f"Hello {complaint.name},\n\n"
                f"Your ticket #{complaint.id} status is now: {complaint.get_status_display()}.\n"
                f"Admin response: {complaint.admin_response or 'Updated by Admin.'}\n"
            ),
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[complaint.email],
            fail_silently=True,
        )
    messages.success(request, f"Updated Complaint #{complaint.id}.")
    return redirect("admin_app:manage_complaints")


@role_required(CustomUser.Role.ADMIN)
def reports_view(request):
    class_counts = list(
        PredictionResult.objects.values("predicted_class")
        .annotate(total=Count("id"))
        .order_by("-total")
    )
    appointment_stats = list(
        Appointment.objects.values("status").annotate(total=Count("id"))
    )
    total_scans = SkinScan.objects.count()
    uncertain_count = PredictionResult.objects.filter(is_uncertain=True).count()

    if request.GET.get("export") == "csv":
        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="dermasense_platform_report.csv"'
        writer = csv.writer(response)
        writer.writerow(["Section", "Metric / Category", "Count"])
        writer.writerow(["Overview", "Total Users", CustomUser.objects.count()])
        writer.writerow(["Overview", "Total Doctors", DoctorProfile.objects.count()])
        writer.writerow(["Overview", "Total Scans", total_scans])
        writer.writerow(["Overview", "Uncertain Predictions", uncertain_count])
        writer.writerow(["Overview", "Total Complaints", Complaint.objects.count()])
        writer.writerow(["Overview", "Total Feedback", Feedback.objects.count()])
        for row in class_counts:
            writer.writerow(["Prediction Class", row["predicted_class"], row["total"]])
        for row in appointment_stats:
            writer.writerow(["Appointment Status", row["status"], row["total"]])
        return response

    context = {
        "total_scans": total_scans,
        "uncertain_count": uncertain_count,
        "class_counts": class_counts,
        "appointment_stats": appointment_stats,
        "total_users": CustomUser.objects.count(),
        "total_doctors": DoctorProfile.objects.count(),
        "total_complaints": Complaint.objects.count(),
        "total_feedback": Feedback.objects.count(),
    }
    return render(request, "reports.html", context)



@role_required(CustomUser.Role.ADMIN)
def feedback_management_view(request):
    feedback_list = Feedback.objects.select_related("user").all()
    return render(request, "feedback_management.html", {"feedback_list": feedback_list})


@role_required(CustomUser.Role.ADMIN)
@require_POST
def mark_feedback_reviewed_view(request, feedback_id: int):
    fb = get_object_or_404(Feedback, pk=feedback_id)
    fb.is_reviewed = True
    fb.save(update_fields=["is_reviewed"])
    messages.success(request, f"Feedback #{fb.id} marked as reviewed.")
    return redirect("admin_app:feedback_management")


@role_required(CustomUser.Role.ADMIN)
def manage_platform_info_view(request):
    platform_setting = PlatformSetting.get_solo()
    if request.method == "POST":
        platform_setting.site_name = (
            request.POST.get("site_name") or platform_setting.site_name
        ).strip()[:120]
        platform_setting.safety_banner_text = (
            request.POST.get("safety_banner_text") or platform_setting.safety_banner_text
        ).strip()[:300]
        platform_setting.support_email = (
            request.POST.get("support_email") or platform_setting.support_email
        ).strip()
        platform_setting.support_phone = (
            request.POST.get("support_phone") or platform_setting.support_phone
        ).strip()[:40]
        platform_setting.support_hours = (
            request.POST.get("support_hours") or platform_setting.support_hours
        ).strip()[:120]
        platform_setting.about_mission = (
            request.POST.get("about_mission") or platform_setting.about_mission
        ).strip()
        platform_setting.maintenance_notice = (
            request.POST.get("maintenance_notice") or ""
        ).strip()[:255]
        platform_setting.save()
        messages.success(request, "Platform information updated across the site.")
        return redirect("admin_app:manage_platform_info")

    return render(
        request,
        "manage_platform_info.html",
        {"platform_setting": platform_setting},
    )
