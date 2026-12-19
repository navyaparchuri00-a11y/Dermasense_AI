"""OpenCV image validation, quality checks, and shared CNN preprocessing."""

from dataclasses import dataclass, field
import cv2
import numpy as np

IMG_SIZE = (224, 224)
MIN_DIMENSION_PX = 100
MIN_BLUR_VARIANCE = 4.0
MIN_BRIGHTNESS = 40.0
MAX_BRIGHTNESS = 230.0


@dataclass
class ImageQualityReport:
    is_valid: bool
    blur_score: float
    brightness_score: float
    width: int
    height: int
    issues: list[str] = field(default_factory=list)

    @property
    def summary(self) -> str:
        if self.is_valid:
            return (
                f"Quality passed (Resolution {self.width}x{self.height}, "
                f"Sharpness {self.blur_score:.1f}, Brightness {self.brightness_score:.1f})."
            )
        return " ".join(self.issues)


def decode_image_bytes(raw_bytes: bytes) -> np.ndarray | None:
    """Decode raw image bytes into an OpenCV BGR array."""
    if not raw_bytes:
        return None
    arr = np.frombuffer(raw_bytes, dtype=np.uint8)
    image_bgr = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    return image_bgr


def evaluate_image_quality(raw_bytes: bytes) -> tuple[ImageQualityReport, np.ndarray | None]:
    """Validate image integrity, resolution, sharpness (blur), and lighting."""
    image_bgr = decode_image_bytes(raw_bytes)
    if image_bgr is None or image_bgr.size == 0:
        report = ImageQualityReport(
            is_valid=False,
            blur_score=0.0,
            brightness_score=0.0,
            width=0,
            height=0,
            issues=["The uploaded file is not a valid readable JPG or PNG image."],
        )
        return report, None

    height, width = image_bgr.shape[:2]
    gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
    blur_score = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    brightness_score = float(np.mean(gray))

    issues: list[str] = []
    if width < MIN_DIMENSION_PX or height < MIN_DIMENSION_PX:
        issues.append(
            f"Image resolution ({width}x{height}) is too small; minimum is {MIN_DIMENSION_PX}x{MIN_DIMENSION_PX}px."
        )
    if blur_score < MIN_BLUR_VARIANCE:
        issues.append(
            f"Image appears too blurry (sharpness {blur_score:.1f} < {MIN_BLUR_VARIANCE:.0f}). Hold steady and focus clearly on the skin area."
        )
    if brightness_score < MIN_BRIGHTNESS:
        issues.append(
            f"Image is too dark (brightness {brightness_score:.1f} < {MIN_BRIGHTNESS:.0f}). Retake in brighter, even lighting."
        )
    elif brightness_score > MAX_BRIGHTNESS:
        issues.append(
            f"Image is overexposed or washed out by glare (brightness {brightness_score:.1f} > {MAX_BRIGHTNESS:.0f})."
        )

    report = ImageQualityReport(
        is_valid=len(issues) == 0,
        blur_score=round(blur_score, 2),
        brightness_score=round(brightness_score, 2),
        width=width,
        height=height,
        issues=issues,
    )
    return report, image_bgr


def preprocess_bgr_for_model(
    image_bgr: np.ndarray,
    target_size: tuple[int, int] = IMG_SIZE,
    mode: str = "mobilenet_v2",
) -> np.ndarray:
    """Apply the exact preprocessing contract used during CNN training."""
    image_rgb = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB)
    resized = cv2.resize(image_rgb, target_size, interpolation=cv2.INTER_AREA)
    if mode == "imagenet_std":
        unit = resized.astype(np.float32) / 255.0
        mean = np.array([0.485, 0.456, 0.406], dtype=np.float32)
        std = np.array([0.229, 0.224, 0.225], dtype=np.float32)
        return (unit - mean) / std
    return (resized.astype(np.float32) / 127.5) - 1.0


def analyze_skin_metrics(image_bgr: np.ndarray) -> dict:
    """Compute OpenCV educational visual skin telemetry metrics from a validated BGR image."""
    height, width = image_bgr.shape[:2]
    resized = cv2.resize(image_bgr, IMG_SIZE, interpolation=cv2.INTER_AREA)
    gray = cv2.cvtColor(resized, cv2.COLOR_BGR2GRAY)
    blur_score = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    brightness = float(np.mean(gray))

    lab = cv2.cvtColor(resized, cv2.COLOR_BGR2LAB)
    l_chan, a_chan, b_chan = cv2.split(lab)
    # Center focus region reduces outer background border influence
    margin = 28
    center_l = l_chan[margin:-margin, margin:-margin]
    center_a = a_chan[margin:-margin, margin:-margin]

    # OpenCV LAB a* is centered at 128; positive shift indicates red/erythema tones
    erythema_raw = max(0.0, float(np.mean(center_a)) - 128.0)
    redness_index = min(100, int(round((erythema_raw / 32.0) * 100.0)))

    # Luminance std captures pigmentation & texture contrast
    contrast_std = float(np.std(center_l))
    pigment_contrast = min(100, int(round((contrast_std / 55.0) * 100.0)))

    hsv = cv2.cvtColor(resized, cv2.COLOR_BGR2HSV)
    saturation_mean = float(np.mean(hsv[margin:-margin, margin:-margin, 1]))
    color_richness = min(100, int(round((saturation_mean / 170.0) * 100.0)))

    sharpness_label = "Crisp Focus" if blur_score >= 120 else "Adequate Focus"
    if brightness < 80:
        lighting_label = "Slightly Dim"
    elif brightness > 195:
        lighting_label = "Very Bright"
    else:
        lighting_label = "Well Lit"

    return {
        "resolution": f"{width} x {height} px",
        "sharpness_score": round(blur_score, 1),
        "sharpness_label": sharpness_label,
        "brightness_score": round(brightness, 1),
        "lighting_label": lighting_label,
        "redness_index": redness_index,
        "pigment_contrast": pigment_contrast,
        "color_richness": color_richness,
    }