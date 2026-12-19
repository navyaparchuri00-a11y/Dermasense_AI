"""In-memory OpenCV face detection and preliminary visual skin appearance observations.

Educational prototype only:
- Does NOT diagnose skin diseases.
- Does NOT measure true oiliness, hydration, or clinical skin type.
- Does NOT save or store guest webcam images to disk or database.
"""

import base64
from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np

_FACE_CASCADE = cv2.CascadeClassifier(
    cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
)

MEDICAL_DISCLAIMER = (
    "Preliminary Educational Observations Only: Basic OpenCV webcam analysis cannot diagnose "
    "skin diseases, measure hydration/oiliness, or determine clinical skin type. "
    "Log in to use the trained DenseNet121 screening tool or consult a qualified dermatologist."
)


def decode_base64_image(data_url: str) -> Optional[np.ndarray]:
    """Decode a base64 data URL (e.g. data:image/jpeg;base64,...) into an OpenCV BGR image."""
    if not data_url or ";base64," not in data_url:
        return None
    try:
        _, b64_part = data_url.split(";base64,", 1)
        raw_bytes = base64.b64decode(b64_part)
        arr = np.frombuffer(raw_bytes, dtype=np.uint8)
        bgr = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        return bgr
    except Exception:
        return None


def detect_largest_face(image_bgr: np.ndarray) -> Tuple[Optional[Tuple[int, int, int, int]], int]:
    """Detect faces using OpenCV Haar Cascade and return (largest_box, total_count)."""
    gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
    gray_eq = cv2.equalizeHist(gray)

    faces = _FACE_CASCADE.detectMultiScale(
        gray_eq,
        scaleFactor=1.15,
        minNeighbors=5,
        minSize=(60, 60),
    )

    if len(faces) == 0:
        return None, 0

    largest = max(faces, key=lambda b: int(b[2]) * int(b[3]))
    box = (int(largest[0]), int(largest[1]), int(largest[2]), int(largest[3]))
    return box, int(len(faces))


def evaluate_lighting_and_quality(
    image_bgr: np.ndarray, face_box: Optional[Tuple[int, int, int, int]]
) -> Dict[str, Any]:
    """Check brightness, contrast, sharpness, and face visibility."""
    gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
    h, w = gray.shape

    if face_box is not None:
        fx, fy, fw, fh = face_box
        roi_gray = gray[fy : fy + fh, fx : fx + fw]
    else:
        roi_gray = gray

    brightness = float(np.mean(roi_gray))
    sharpness = float(cv2.Laplacian(roi_gray, cv2.CV_64F).var())

    if brightness < 55:
        lighting_label = "Too Dark"
        lighting_ok = False
    elif brightness > 215:
        lighting_label = "Overexposed / Too Bright"
        lighting_ok = False
    else:
        lighting_label = "Well Lit"
        lighting_ok = True

    sharpness_ok = sharpness >= 10.0
    sharpness_label = "Clear Focus" if sharpness_ok else "Slightly Blurry"

    face_visibility_ok = False
    visibility_note = "No clear face detected. Center your face in front of the camera."
    if face_box is not None:
        _, _, fw, fh = face_box
        area_ratio = (fw * fh) / float(max(1, w * h))
        if area_ratio < 0.05:
            visibility_note = "Face appears too far from the camera. Move closer."
        else:
            face_visibility_ok = True
            visibility_note = "Face clearly visible and centered."

    quality_passed = lighting_ok and sharpness_ok and face_visibility_ok
    return {
        "brightness_score": round(brightness, 1),
        "sharpness_score": round(sharpness, 1),
        "lighting_status": lighting_label,
        "sharpness_status": sharpness_label,
        "face_visibility_ok": face_visibility_ok,
        "visibility_note": visibility_note,
        "quality_passed": quality_passed,
    }


def _build_facial_skin_mask(skin_roi_bgr: np.ndarray) -> np.ndarray:
    """Segment facial skin using YCrCb + HSV and exclude eye/brow and mouth bands."""
    rh, rw = skin_roi_bgr.shape[:2]

    ycrcb = cv2.cvtColor(skin_roi_bgr, cv2.COLOR_BGR2YCrCb)
    mask_ycrcb = cv2.inRange(
        ycrcb,
        np.array([20, 132, 75], dtype=np.uint8),
        np.array([250, 178, 132], dtype=np.uint8),
    )

    hsv = cv2.cvtColor(skin_roi_bgr, cv2.COLOR_BGR2HSV)
    mask_hsv_low = cv2.inRange(
        hsv,
        np.array([0, 20, 40], dtype=np.uint8),
        np.array([28, 225, 255], dtype=np.uint8),
    )
    mask_hsv_high = cv2.inRange(
        hsv,
        np.array([158, 20, 40], dtype=np.uint8),
        np.array([180, 225, 255], dtype=np.uint8),
    )
    mask_hsv = cv2.bitwise_or(mask_hsv_low, mask_hsv_high)
    skin_mask = cv2.bitwise_and(mask_ycrcb, mask_hsv)

    ey_1, ey_2 = int(rh * 0.14), int(rh * 0.44)
    ex_1, ex_2 = int(rw * 0.08), int(rw * 0.92)
    skin_mask[ey_1:ey_2, ex_1:ex_2] = 0

    my_1, my_2 = int(rh * 0.70), int(rh * 0.92)
    mx_1, mx_2 = int(rw * 0.24), int(rw * 0.76)
    skin_mask[my_1:my_2, mx_1:mx_2] = 0

    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    skin_mask = cv2.morphologyEx(skin_mask, cv2.MORPH_CLOSE, kernel)
    skin_mask = cv2.morphologyEx(skin_mask, cv2.MORPH_OPEN, kernel)
    return skin_mask


def analyze_face_appearance(data_url: str) -> Dict[str, Any]:
    """Run full in-memory OpenCV face detection + preliminary visual observations."""
    image_bgr = decode_base64_image(data_url)
    if image_bgr is None:
        return {
            "ok": False,
            "error": "Could not read the captured webcam image. Please retake the photo.",
            "disclaimer": MEDICAL_DISCLAIMER,
        }

    h, w, _ = image_bgr.shape
    face_box, face_count = detect_largest_face(image_bgr)
    quality = evaluate_lighting_and_quality(image_bgr, face_box)

    if face_box is None:
        return {
            "ok": True,
            "face_detected": False,
            "face_count": 0,
            "quality": quality,
            "observations": None,
            "message": "No face was detected. Please face the camera in good lighting and try again.",
            "disclaimer": MEDICAL_DISCLAIMER,
        }

    fx, fy, fw, fh = face_box
    pad_x = int(fw * 0.12)
    pad_y = int(fh * 0.08)
    x1 = max(0, fx + pad_x)
    y1 = max(0, fy + pad_y)
    x2 = min(w, fx + fw - pad_x)
    y2 = min(h, fy + fh - pad_y)
    skin_roi = image_bgr[y1:y2, x1:x2]

    if skin_roi.size == 0:
        skin_roi = image_bgr[fy : fy + fh, fx : fx + fw]

    skin_mask = _build_facial_skin_mask(skin_roi)
    skin_pixels_mask = skin_mask > 0
    skin_pixel_count = int(np.count_nonzero(skin_pixels_mask))

    roi_area = float(max(1, skin_roi.shape[0] * skin_roi.shape[1]))
    if skin_pixel_count < roi_area * 0.10:
        skin_pixels_mask = np.ones(skin_roi.shape[:2], dtype=bool)
        skin_pixel_count = int(roi_area)

    lab = cv2.cvtColor(skin_roi, cv2.COLOR_BGR2LAB)
    l_chan, a_chan, _ = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    l_norm = clahe.apply(l_chan)

    skin_a_vals = a_chan[skin_pixels_mask]
    skin_l_vals = l_norm[skin_pixels_mask]

    median_a = float(np.median(skin_a_vals))
    std_a = max(3.5, float(np.std(skin_a_vals)))
    red_thresh = max(8.5, 1.8 * std_a)
    red_diff = a_chan.astype(np.float32) - median_a
    red_binary = ((red_diff > red_thresh) & skin_pixels_mask & (l_norm > 35)).astype(np.uint8) * 255
    small_kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    red_binary = cv2.morphologyEx(red_binary, cv2.MORPH_OPEN, small_kernel)
    num_red, _, red_stats, red_cent = cv2.connectedComponentsWithStats(red_binary)

    acne_like_count = 0
    spots: List[Dict[str, Any]] = []
    for i in range(1, num_red):
        area = int(red_stats[i, cv2.CC_STAT_AREA])
        if 8 <= area <= skin_pixel_count * 0.025:
            acne_like_count += 1
            if len(spots) < 12:
                spots.append({"x": int(x1 + red_cent[i][0]), "y": int(y1 + red_cent[i][1]), "type": "red"})

    if acne_like_count == 0:
        acne_obs = "Minimal or no localized reddish marks visible on masked skin regions."
    elif acne_like_count <= 4:
        acne_obs = f"A few localized reddish/acne-like marks visually noted (~{acne_like_count} small regions)."
    else:
        acne_obs = f"Multiple localized reddish/acne-like marks visually noted (~{acne_like_count} small regions)."

    median_l = float(np.median(skin_l_vals))
    std_l = max(6.0, float(np.std(skin_l_vals)))
    dark_thresh = max(14.0, 1.6 * std_l)
    dark_diff = median_l - l_norm.astype(np.float32)
    dark_binary = ((dark_diff > dark_thresh) & skin_pixels_mask & (l_norm > 25)).astype(np.uint8) * 255
    dark_binary = cv2.morphologyEx(dark_binary, cv2.MORPH_OPEN, small_kernel)
    num_dark, _, dark_stats, dark_cent = cv2.connectedComponentsWithStats(dark_binary)

    dark_spot_count = 0
    for i in range(1, num_dark):
        area = int(dark_stats[i, cv2.CC_STAT_AREA])
        if 12 <= area <= skin_pixel_count * 0.035:
            dark_spot_count += 1
            if len(spots) < 22:
                spots.append({"x": int(x1 + dark_cent[i][0]), "y": int(y1 + dark_cent[i][1]), "type": "dark"})

    if dark_spot_count == 0:
        dark_obs = "Skin tone appears relatively even across forehead and cheeks."
    elif dark_spot_count <= 4:
        dark_obs = f"Some localized darker spot regions visually observed (~{dark_spot_count} areas)."
    else:
        dark_obs = f"Several uneven darker tone regions visually observed (~{dark_spot_count} areas)."

    blur_base = cv2.GaussianBlur(l_norm, (7, 7), 0)
    high_pass = cv2.absdiff(l_norm, blur_base)
    texture_score = float(np.mean(high_pass[skin_pixels_mask]))

    if texture_score < 3.5:
        texture_obs = "Visually smooth skin surface appearance."
    elif texture_score < 6.5:
        texture_obs = "Moderate visible skin texture contrast."
    else:
        texture_obs = "Higher visible surface texture or pore/shadow contrast."

    general_summary: List[str] = []
    if quality["quality_passed"]:
        general_summary.append("Lighting and focus are suitable for preliminary visual inspection.")
    else:
        general_summary.append(
            f"Image quality note: {quality['lighting_status']}, {quality['sharpness_status']}. "
            "Even front lighting can improve visual clarity."
        )
    general_summary.append(
        "For AI-assisted screening across 10 trained skin conditions and Grad-CAM heatmaps, "
        "please log in or register."
    )

    annotated = image_bgr.copy()
    cv2.rectangle(annotated, (fx, fy), (fx + fw, fy + fh), (15, 118, 110), 3)
    cv2.putText(
        annotated,
        "Face Detected",
        (fx, max(20, fy - 10)),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.65,
        (15, 118, 110),
        2,
    )
    ok_enc, buf = cv2.imencode(".jpg", annotated, [int(cv2.IMWRITE_JPEG_QUALITY), 88])
    annotated_b64 = (
        "data:image/jpeg;base64," + base64.b64encode(buf.tobytes()).decode("ascii")
        if ok_enc
        else ""
    )

    return {
        "ok": True,
        "face_detected": True,
        "face_count": face_count,
        "face_box": {"x": fx, "y": fy, "w": fw, "h": fh, "img_w": w, "img_h": h},
        "spots": spots,
        "metrics": {
            "skin_score": max(48, min(96, round(94 - acne_like_count * 2.4 - dark_spot_count * 1.9 - max(0.0, texture_score - 3.0) * 2.2))),
            "melasma_pct": min(92, max(12, round(16 + dark_spot_count * 7.5))),
            "uv_damage_pct": min(94, max(15, round(18 + dark_spot_count * 6.0 + texture_score * 3.2))),
            "dark_spots_pct": min(90, max(10, round(12 + dark_spot_count * 8.0))),
            "acne_pct": min(92, max(8, round(10 + acne_like_count * 9.0))),
            "lighting_pct": min(100, max(35, round(100 - abs(quality["brightness_score"] - 135) * 0.55))),
            "sharpness_pct": min(100, max(35, round(min(100, 45 + quality["sharpness_score"] * 0.45)))),
            "clarity_pct": max(40, min(96, round(95 - acne_like_count * 4.5))),
            "evenness_pct": max(40, min(96, round(94 - dark_spot_count * 4.0))),
            "smoothness_pct": max(40, min(96, round(95 - max(0.0, texture_score - 2.2) * 5.5))),
        },
        "quality": quality,
        "observations": {
            "acne_like_marks": acne_obs,
            "dark_spots": dark_obs,
            "skin_texture": texture_obs,
            "general_summary": " ".join(general_summary),
        },
        "annotated_image": annotated_b64,
        "disclaimer": MEDICAL_DISCLAIMER,
    }