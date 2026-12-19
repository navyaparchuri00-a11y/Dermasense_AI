"""Input-domain guards: keep full-face / out-of-domain images away from the lesion CNN."""

import cv2
import numpy as np

from .face_analysis import detect_largest_face

FACE_AREA_MIN_RATIO = 0.05  # face box >= 5% of image area => portrait, not a close-up
MIN_TOP1 = 0.45             # minimum top-1 probability (calibrated for 8-view TTA + label smoothing)
MIN_MARGIN = 0.18           # minimum (top1 - top2)
MAX_NORM_ENTROPY = 0.68     # 0 = very sure, 1 = completely confused
_ALT_FACE_CASCADE = cv2.CascadeClassifier(
    cv2.data.haarcascades + "haarcascade_frontalface_alt2.xml"
)
_EYE_CASCADE = cv2.CascadeClassifier(
    cv2.data.haarcascades + "haarcascade_eye.xml"
)


def crop_black_bars(image_bgr, thresh=12):
    """Remove pillarbox/letterbox black bars before inference."""
    gray = image_bgr.mean(axis=2)
    cols = np.where(gray.mean(axis=0) > thresh)[0]
    rows = np.where(gray.mean(axis=1) > thresh)[0]
    if len(cols) == 0 or len(rows) == 0:
        return image_bgr
    return image_bgr[rows[0]:rows[-1] + 1, cols[0]:cols[-1] + 1]


def is_full_face_photo(image_bgr) -> bool:
    """True if a face or close-up facial eye is detected (portrait, not a lesion close-up)."""
    img_h, img_w = image_bgr.shape[:2]
    total_area = float(max(1, img_w * img_h))

    # 1. Primary frontal face check
    box, _ = detect_largest_face(image_bgr)
    if box is not None:
        _, _, w, h = box
        if (w * h) / total_area >= FACE_AREA_MIN_RATIO:
            return True

    # 2. Secondary tilted/webcam face + strict eye check (catches half-face portraits)
    gray = cv2.equalizeHist(cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY))
    alt_faces = _ALT_FACE_CASCADE.detectMultiScale(
        gray, scaleFactor=1.12, minNeighbors=4, minSize=(50, 50)
    )
    for (_, _, w, h) in alt_faces:
        if (w * h) / total_area >= FACE_AREA_MIN_RATIO:
            return True

    eyes = _EYE_CASCADE.detectMultiScale(
        gray, scaleFactor=1.15, minNeighbors=10, minSize=(26, 26)
    )
    if len(eyes) >= 2:
        return True
    return False


def assess_confidence(probs: dict):
    """Return (is_reliable, details). Rejects flat / low-margin / high-entropy outputs."""
    p = np.array(sorted(probs.values(), reverse=True), dtype=float)
    p = p / p.sum()
    top1, top2 = float(p[0]), float(p[1])
    margin = top1 - top2
    entropy = float(-(p * np.log(p + 1e-12)).sum() / np.log(len(p)))
    reliable = top1 >= MIN_TOP1 and margin >= MIN_MARGIN and entropy <= MAX_NORM_ENTROPY
    return reliable, {"top1": top1, "margin": margin, "entropy": entropy}