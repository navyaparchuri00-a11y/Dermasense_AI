"""Scanner views for image upload, live camera, OpenCV quality checks, and AI inference."""

import base64
import json
import uuid
from types import SimpleNamespace

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.files.base import ContentFile
from django.db import transaction
from django.http import (
    FileResponse,
    Http404,
    HttpResponse,
    JsonResponse,
    StreamingHttpResponse,
)
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.dateparse import parse_datetime
from django.views.decorators.http import require_POST

from accounts.models import CustomUser
from appointments.models import Appointment
from wellness.services.environment import fetch_environment_for_city
from .models import PredictionResult, Reminder, ScanHistory, SkinScan
from .services.face_analysis import (
    analyze_face_appearance,
    decode_base64_image,
    detect_largest_face,
)
from .services.gradcam import generate_gradcam_artifacts
from .services.image_quality import analyze_skin_metrics, decode_image_bytes, evaluate_image_quality
from .services.input_guard import assess_confidence, crop_black_bars, is_full_face_photo
from .services.ip_webcam import (
    capture_ip_webcam_snapshot,
    check_ip_webcam_connection,
    mjpeg_stream_generator,
    normalize_base_url,
    switch_ip_webcam_camera,
)
from .services.model_loader import format_class_label, predict_skin_image
from .services.pdf_report import generate_scan_pdf_bytes
from .services.recommendations import get_recommendation_for_class, list_all_recommendations

MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png"}


def _process_and_save_scan(
    user, raw_bytes: bytes, filename: str, source: str, body_site: str
):
    """Run OpenCV quality checks, input guards, CNN prediction, and atomic DB save."""
    report, image_bgr = evaluate_image_quality(raw_bytes)
    if not report.is_valid or image_bgr is None:
        return None, report

    # Remove pillarbox/letterbox black bars before inference
    image_bgr = crop_black_bars(image_bgr)

    # BLOCK full-face portraits: the CNN is trained on close-up lesions only
    if is_full_face_photo(image_bgr):
        return None, SimpleNamespace(
            summary=(
                "This looks like a full-face photo. Move the camera close to the "
                "affected patch (10-15 cm), or use Face Scan for general skin analysis."
            )
        )

    prediction_data = predict_skin_image(image_bgr)

    # Second layer: reject flat / low-margin / high-entropy predictions
    reliable, _conf = assess_confidence(prediction_data["all_probabilities"])
    is_uncertain = prediction_data["is_uncertain"] or not reliable

    gradcam_data = generate_gradcam_artifacts(
        image_bgr,
        class_index=prediction_data["predicted_index"],
        predicted_class=prediction_data["predicted_class"],
    )
    combined_explanation = (
        f"{prediction_data['explanation']} {gradcam_data['region_explanation']}"
    )

    with transaction.atomic():
        scan = SkinScan(
            user=user,
            source=source,
            body_site=body_site[:120],
            blur_score=report.blur_score,
            brightness_score=report.brightness_score,
            quality_passed=True,
            quality_notes=report.summary[:255],
        )
        scan.image.save(filename, ContentFile(raw_bytes), save=True)

        pred_result = PredictionResult(
            scan=scan,
            predicted_class=prediction_data["predicted_class"],
            confidence_score=prediction_data["confidence_score"],
            all_probabilities=prediction_data["all_probabilities"],
            is_uncertain=is_uncertain,
            gradcam_explanation=combined_explanation,
            model_version=prediction_data["model_version"],
        )
        base_token = uuid.uuid4().hex[:10]
        pred_result.gradcam_heatmap.save(
            f"heatmap_{base_token}.png", ContentFile(gradcam_data["heatmap_bytes"]), save=False
        )
        pred_result.gradcam_overlay.save(
            f"overlay_{base_token}.png", ContentFile(gradcam_data["overlay_bytes"]), save=False
        )
        pred_result.save()
        ScanHistory.objects.create(user=user, scan=scan)

    return scan, report


def _user_can_access_scan(user, scan: SkinScan) -> bool:
    """Verify the requesting user owns the scan, is Admin, or is the linked doctor."""
    if user.is_superuser or user.role == CustomUser.Role.ADMIN:
        return True
    if scan.user_id == user.id:
        return True
    if user.role == CustomUser.Role.DOCTOR:
        return Appointment.objects.filter(
            doctor__user=user, linked_scan=scan
        ).exists()
    return False


@login_required
def dashboard_view(request):
    scans_qs = SkinScan.objects.filter(user=request.user).select_related("prediction")
    profile = getattr(request.user, "profile", None)
    env_city = (request.GET.get("env_city") or (profile.city if profile else "") or "").strip()
    env_data = fetch_environment_for_city(env_city, timeout_sec=2.5) if env_city else None

    context = {
        "total_scans": scans_qs.count(),
        "recent_scans": scans_qs[:5],
        "active_reminders_count": Reminder.objects.filter(
            user=request.user, is_completed=False
        ).count(),
        "reminders": Reminder.objects.filter(
            user=request.user, is_completed=False
        )[:4],
        "appointments_count": Appointment.objects.filter(patient=request.user).count(),
        "env_city": env_city,
        "env_data": env_data,
        "preferred_lang": profile.preferred_language if profile else "en",
    }
    return render(request, "scanner/dashboard.html", context)


@login_required
def upload_view(request):
    if request.method == "POST":
        uploaded = request.FILES.get("image")
        body_site = (request.POST.get("body_site") or "").strip()

        if not uploaded:
            messages.error(request, "Please select a JPG or PNG skin image to upload.")
            return render(request, "scanner/upload.html")

        ext = "." + uploaded.name.rsplit(".", 1)[-1].lower() if "." in uploaded.name else ""
        if ext not in ALLOWED_EXTENSIONS:
            messages.error(request, "Unsupported file format. Please upload a JPG or PNG image.")
            return render(request, "scanner/upload.html")

        if uploaded.size > MAX_UPLOAD_BYTES:
            messages.error(request, "Image exceeds the 10 MB size limit.")
            return render(request, "scanner/upload.html")

        raw_bytes = uploaded.read()
        safe_name = f"upload_{uuid.uuid4().hex[:10]}{ext}"
        scan, report = _process_and_save_scan(
            request.user, raw_bytes, safe_name, SkinScan.Source.UPLOAD, body_site
        )
        if scan is None:
            messages.error(request, f"Image check failed: {report.summary}")
            return render(request, "scanner/upload.html")

        messages.success(request, "Skin image validated and analyzed successfully.")
        return redirect("scanner:results", scan_id=scan.id)

    return render(request, "scanner/upload.html")


@login_required
def live_scan_view(request):
    if request.method == "POST":
        data_url = request.POST.get("captured_image_data", "")
        body_site = (request.POST.get("body_site") or "").strip()

        if ";base64," not in data_url:
            messages.error(request, "No captured camera snapshot received.")
            return render(request, "scanner/live_scan.html")

        try:
            header, b64_data = data_url.split(";base64,", 1)
            raw_bytes = base64.b64decode(b64_data)
        except Exception:
            messages.error(request, "Could not decode captured camera image.")
            return render(request, "scanner/live_scan.html")

        if len(raw_bytes) > MAX_UPLOAD_BYTES:
            messages.error(request, "Captured image exceeds 10 MB limit.")
            return render(request, "scanner/live_scan.html")

        ext = ".png" if "image/png" in header.lower() else ".jpg"
        safe_name = f"camera_{uuid.uuid4().hex[:10]}{ext}"
        scan, report = _process_and_save_scan(
            request.user, raw_bytes, safe_name, SkinScan.Source.CAMERA, body_site
        )
        if scan is None:
            messages.error(request, f"Camera check failed: {report.summary}")
            return render(request, "scanner/live_scan.html")

        messages.success(request, "Live camera frame validated and analyzed successfully.")
        return redirect("scanner:results", scan_id=scan.id)

    return render(request, "scanner/live_scan.html")


@login_required
def results_view(request, scan_id=None):
    scan = None
    if scan_id is not None:
        scan = get_object_or_404(SkinScan.objects.select_related("prediction"), pk=scan_id)
        if not _user_can_access_scan(request.user, scan):
            raise Http404("Scan not found.")
    else:
        scan = (
            SkinScan.objects.filter(user=request.user)
            .select_related("prediction")
            .first()
        )

    top_probabilities = []
    predicted_display = ""
    skin_metrics = None
    is_full_face_portrait = False

    if scan and hasattr(scan, "prediction"):
        predicted_display = format_class_label(scan.prediction.predicted_class)
        probs = scan.prediction.all_probabilities or {}
        for cls_name, prob in list(probs.items())[:5]:
            top_probabilities.append(
                {
                    "name": format_class_label(cls_name),
                    "raw_name": cls_name,
                    "pct": round(float(prob) * 100.0, 2),
                }
            )
    if scan and scan.image and scan.image.name and scan.image.storage.exists(scan.image.name):
        try:
            with scan.image.open("rb") as fh:
                bgr = decode_image_bytes(fh.read())
                if bgr is not None:
                    skin_metrics = analyze_skin_metrics(bgr)
                    # Same check as the upload guard, so old scans are also covered
                    is_full_face_portrait = is_full_face_photo(crop_black_bars(bgr))
        except Exception:
            skin_metrics = None

    # Hide the diagnosis-style result for full faces or unreliable predictions
    show_prediction = bool(
        scan
        and hasattr(scan, "prediction")
        and not is_full_face_portrait
        and not scan.prediction.is_uncertain
    )

    return render(
        request,
        "scanner/results.html",
        {
            "scan": scan,
            "predicted_display": predicted_display,
            "top_probabilities": top_probabilities,
            "skin_metrics": skin_metrics,
            "is_full_face_portrait": is_full_face_portrait,
            "show_prediction": show_prediction,
        },
    )


@login_required
def protected_image_view(request, scan_id: int, kind: str = "original"):
    """Serve uploaded scan or Grad-CAM images only to authorized users."""
    scan = get_object_or_404(SkinScan.objects.select_related("prediction"), pk=scan_id)
    if not _user_can_access_scan(request.user, scan):
        raise Http404("Image not found.")

    field_file = scan.image
    if kind == "heatmap" and hasattr(scan, "prediction"):
        field_file = scan.prediction.gradcam_heatmap
    elif kind == "overlay" and hasattr(scan, "prediction"):
        field_file = scan.prediction.gradcam_overlay

    if not field_file or not field_file.name or not field_file.storage.exists(field_file.name):
        raise Http404("Image file not found.")

    return FileResponse(field_file.open("rb"))


@login_required
def gradcam_view(request, scan_id=None):
    if scan_id is not None:
        scan = get_object_or_404(SkinScan.objects.select_related("prediction"), pk=scan_id)
        if not _user_can_access_scan(request.user, scan):
            raise Http404("Scan not found.")
    else:
        scan = (
            SkinScan.objects.filter(user=request.user)
            .select_related("prediction")
            .first()
        )

    predicted_display = ""
    if scan and hasattr(scan, "prediction"):
        predicted_display = format_class_label(scan.prediction.predicted_class)

    return render(
        request,
        "scanner/gradcam.html",
        {"scan": scan, "predicted_display": predicted_display},
    )


def recommendations_view(request, scan_id=None):
    selected_class = (request.GET.get("condition") or "").strip()
    scan = None

    if scan_id is not None and request.user.is_authenticated:
        scan = get_object_or_404(SkinScan.objects.select_related("prediction"), pk=scan_id)
        if not _user_can_access_scan(request.user, scan):
            raise Http404("Scan not found.")
        if hasattr(scan, "prediction") and not selected_class:
            selected_class = scan.prediction.predicted_class
    elif not selected_class and request.user.is_authenticated:
        latest = (
            SkinScan.objects.filter(user=request.user)
            .select_related("prediction")
            .first()
        )
        if latest and hasattr(latest, "prediction"):
            scan = latest
            selected_class = latest.prediction.predicted_class

    recommendation = get_recommendation_for_class(selected_class)
    all_conditions = list_all_recommendations()
    return render(
        request,
        "scanner/recommendations.html",
        {
            "scan": scan,
            "selected_class": selected_class,
            "recommendation": recommendation,
            "all_conditions": all_conditions,
        },
    )


@login_required
def download_pdf_view(request, scan_id: int):
    scan = get_object_or_404(SkinScan.objects.select_related("prediction", "user"), pk=scan_id)
    if not _user_can_access_scan(request.user, scan):
        raise Http404("Scan not found.")

    pdf_bytes = generate_scan_pdf_bytes(scan)
    response = HttpResponse(pdf_bytes, content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="DermaSense_Scan_{scan.id}.pdf"'
    return response


@login_required
def pdf_hub_view(request):
    """Dedicated PDF Report Downloader page listing all user skin analyses."""
    scans = SkinScan.objects.filter(user=request.user).select_related("prediction")
    return render(
        request,
        "scanner/pdf_hub.html",
        {"scans": scans, "latest_scan": scans.first()},
    )


@login_required
def history_view(request):
    scans = SkinScan.objects.filter(user=request.user).select_related("prediction", "history_entry")
    return render(request, "scanner/history.html", {"scans": scans})


@login_required
@require_POST
def delete_scan_view(request, scan_id: int):
    scan = get_object_or_404(SkinScan, pk=scan_id)
    if scan.user_id != request.user.id and not (
        request.user.is_superuser or request.user.role == CustomUser.Role.ADMIN
    ):
        raise Http404("Scan not found.")
    scan.delete()
    messages.success(request, "Skin scan and associated images were permanently deleted.")
    return redirect("scanner:history")


@login_required
@require_POST
def create_reminder_view(request):
    title = (request.POST.get("title") or "").strip()
    remind_raw = (request.POST.get("remind_at") or "").strip()
    notes = (request.POST.get("notes") or "").strip()
    scan_id = request.POST.get("scan_id")

    from datetime import datetime
    from django.utils import timezone

    remind_dt = parse_datetime(remind_raw)
    if not remind_dt and remind_raw:
        for fmt in ("%Y-%m-%dT%H:%M", "%Y-%m-%d"):
            try:
                remind_dt = datetime.strptime(remind_raw, fmt)
                break
            except ValueError:
                continue

    if remind_dt and timezone.is_naive(remind_dt):
        remind_dt = timezone.make_aware(remind_dt)

    if not title or not remind_dt:
        messages.error(request, "Please provide both a reminder title and valid date/time.")
        return redirect("scanner:dashboard")

    linked_scan = None
    if scan_id:
        linked_scan = SkinScan.objects.filter(pk=scan_id, user=request.user).first()

    Reminder.objects.create(
        user=request.user,
        scan=linked_scan,
        title=title[:150],
        notes=notes,
        remind_at=remind_dt,
    )
    messages.success(request, "Monitoring reminder scheduled.")
    return redirect("scanner:dashboard")


@login_required
@require_POST
def toggle_reminder_view(request, reminder_id: int):
    reminder = get_object_or_404(Reminder, pk=reminder_id, user=request.user)
    reminder.is_completed = not reminder.is_completed
    reminder.save(update_fields=["is_completed"])
    return redirect("scanner:dashboard")


@login_required
@require_POST
def delete_reminder_view(request, reminder_id: int):
    reminder = get_object_or_404(Reminder, pk=reminder_id, user=request.user)
    reminder.delete()
    messages.info(request, "Reminder deleted.")
    return redirect("scanner:dashboard")


@login_required
def compare_view(request):
    scans = SkinScan.objects.filter(user=request.user).select_related("prediction")
    return render(request, "scanner/compare.html", {"scans": scans})


def face_scan_view(request):
    """Public webcam face-scanning page (no login required, no image saved)."""
    return render(request, "scanner/face_scan.html")


def skin_advisor_view(request):
    """Public skin type + OTC cream advisor (no login, nothing saved)."""
    return render(request, "scanner/skin_advisor.html")


@require_POST
def face_scan_analyze_view(request):
    """In-memory OpenCV face detection and preliminary visual appearance analysis."""
    try:
        payload = json.loads(request.body.decode("utf-8"))
    except Exception:
        return JsonResponse({"ok": False, "error": "Invalid JSON request."}, status=400)

    image_data = payload.get("image_data") or payload.get("image") or ""
    mode = payload.get("mode", "analyze")

    if mode == "detect":
        image_bgr = decode_base64_image(image_data)
        if image_bgr is None:
            return JsonResponse({"ok": False, "face_detected": False})
        box, count = detect_largest_face(image_bgr)
        h, w, _ = image_bgr.shape
        return JsonResponse(
            {
                "ok": True,
                "face_detected": box is not None,
                "face_count": count,
                "face_box": (
                    {"x": box[0], "y": box[1], "w": box[2], "h": box[3], "img_w": w, "img_h": h}
                    if box is not None
                    else None
                ),
            }
        )

    result = analyze_face_appearance(image_data)
    return JsonResponse(result)


# ---------------- Mobile Phone Camera (Android IP Webcam) ----------------

@login_required
def mobile_camera_view(request):
    """Render the wireless Android IP Webcam capture page."""
    saved_url = request.session.get("ip_webcam_url", "")
    return render(request, "scanner/mobile_camera.html", {"saved_ip_webcam_url": saved_url})


@login_required
@require_POST
def mobile_camera_check_view(request):
    """Validate and test connectivity to the user's IP Webcam URL."""
    try:
        payload = json.loads(request.body.decode("utf-8"))
    except Exception:
        return JsonResponse({"ok": False, "error": "Invalid JSON request."}, status=400)

    raw_url = (payload.get("url") or "").strip()
    try:
        result = check_ip_webcam_connection(raw_url)
    except ValueError as exc:
        return JsonResponse({"ok": False, "error": str(exc)}, status=400)

    if result.get("ok"):
        request.session["ip_webcam_url"] = result["base_url"]
    return JsonResponse(result, status=200 if result.get("ok") else 502)


@login_required
def mobile_camera_stream_view(request):
    """Proxy the live MJPEG stream from the connected Android IP Webcam."""
    raw_url = request.GET.get("url") or request.session.get("ip_webcam_url", "")
    try:
        base_url = normalize_base_url(raw_url)
    except ValueError as exc:
        return JsonResponse({"ok": False, "error": str(exc)}, status=400)

    request.session["ip_webcam_url"] = base_url
    try:
        gen = mjpeg_stream_generator(base_url)
        first_chunk = next(gen)
    except StopIteration:
        return JsonResponse({"ok": False, "error": "Empty video stream from phone camera."}, status=502)
    except Exception as exc:
        return JsonResponse({"ok": False, "error": f"Stream disconnected: {exc}"}, status=502)

    def _stream():
        yield first_chunk
        yield from gen

    response = StreamingHttpResponse(
        _stream(),
        content_type="multipart/x-mixed-replace; boundary=frame",
    )
    response["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    response["Pragma"] = "no-cache"
    return response


@login_required
@require_POST
def mobile_camera_capture_view(request):
    """Capture a full-resolution frame from IP Webcam /shot.jpg for Face or Lesion Scan."""
    try:
        payload = json.loads(request.body.decode("utf-8"))
    except Exception:
        return JsonResponse({"ok": False, "error": "Invalid JSON request."}, status=400)

    raw_url = (payload.get("url") or request.session.get("ip_webcam_url", "")).strip()
    try:
        result, status_code = capture_ip_webcam_snapshot(raw_url)
    except ValueError as exc:
        return JsonResponse({"ok": False, "error": str(exc)}, status=400)

    return JsonResponse(result, status=status_code)


@login_required
@require_POST
def mobile_camera_switch_view(request):
    """Switch Android IP Webcam between front and back camera."""
    try:
        payload = json.loads(request.body.decode("utf-8"))
    except Exception:
        return JsonResponse({"ok": False, "error": "Invalid JSON request."}, status=400)

    raw_url = (payload.get("url") or request.session.get("ip_webcam_url", "")).strip()
    facing = (payload.get("facing") or "front").strip().lower()
    if facing not in ("front", "back"):
        return JsonResponse({"ok": False, "error": "facing must be 'front' or 'back'."}, status=400)

    try:
        result, status_code = switch_ip_webcam_camera(raw_url, facing=facing)
    except ValueError as exc:
        return JsonResponse({"ok": False, "error": str(exc)}, status=400)

    return JsonResponse(result, status=status_code)