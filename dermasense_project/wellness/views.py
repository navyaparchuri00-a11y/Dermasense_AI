"""Wellness, contact/complaints, environmental, and multilingual assistant views."""

from django.contrib import messages
from django.shortcuts import redirect, render

from appointments.models import Appointment
from .models import Complaint


def contact_view(request):
    """Persist real user inquiries/complaints into SQLite and show user ticket statuses."""
    user_appointments = (
        Appointment.objects.filter(patient=request.user).select_related("doctor__user")
        if request.user.is_authenticated
        else []
    )

    if request.method == "POST":
        name = (request.POST.get("name") or "").strip()
        email = (request.POST.get("email") or "").strip()
        category = request.POST.get("category", Complaint.Category.GENERAL)
        subject = (request.POST.get("subject") or "").strip()
        message_text = (request.POST.get("message") or "").strip()
        appointment_id = request.POST.get("appointment_id")

        if not name or not email or not message_text:
            messages.error(request, "Please fill in your name, email, and message.")
            return redirect("wellness:contact")

        if category not in dict(Complaint.Category.choices):
            category = Complaint.Category.GENERAL

        linked_appt = None
        if appointment_id and request.user.is_authenticated:
            linked_appt = Appointment.objects.filter(
                pk=appointment_id, patient=request.user
            ).first()

        complaint = Complaint.objects.create(
            user=request.user if request.user.is_authenticated else None,
            name=name[:150],
            email=email,
            category=category,
            appointment=linked_appt,
            subject=subject[:200],
            message=message_text,
        )
        messages.success(
            request,
            f"Ticket #{complaint.id} submitted successfully. Our Admin team will review it.",
        )
        return redirect("wellness:contact")

    my_complaints = (
        Complaint.objects.filter(user=request.user)
        if request.user.is_authenticated
        else []
    )
    return render(
        request,
        "core/contact.html",
        {
            "user_appointments": user_appointments,
            "my_complaints": my_complaints,
            "categories": Complaint.Category.choices,
        },
    )



import json as _json
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from .services.assistant import generate_assistant_reply


@require_POST
def assistant_ask_view(request):
    """JSON endpoint for English/Telugu educational skin-health assistant."""
    try:
        payload = _json.loads(request.body.decode("utf-8"))
    except Exception:
        payload = request.POST

    question = (payload.get("question") or "").strip()
    language = (payload.get("language") or "en").strip()
    result = generate_assistant_reply(question, language=language)
    return JsonResponse(result)


from .models import Feedback


def feedback_view(request):
    """Allow users to submit star ratings and platform feedback."""
    if request.method == "POST":
        name = (request.POST.get("name") or "").strip()
        email = (request.POST.get("email") or "").strip()
        comments = (request.POST.get("comments") or "").strip()
        try:
            rating = max(1, min(5, int(request.POST.get("rating", 5))))
        except ValueError:
            rating = 5

        if not name or not email or not comments:
            messages.error(request, "Please complete your name, email, and feedback comments.")
            return redirect("wellness:feedback")

        Feedback.objects.create(
            user=request.user if request.user.is_authenticated else None,
            name=name[:150],
            email=email,
            rating=rating,
            comments=comments,
        )
        messages.success(request, "Thank you! Your feedback has been submitted.")
        return redirect("wellness:feedback")

    my_feedback = (
        Feedback.objects.filter(user=request.user) if request.user.is_authenticated else []
    )
    return render(request, "core/feedback.html", {"my_feedback": my_feedback})
