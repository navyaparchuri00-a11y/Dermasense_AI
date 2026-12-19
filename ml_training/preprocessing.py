"""Shared constants and OpenCV preprocessing contract for DermaSense AI."""

from pathlib import Path
import cv2
import numpy as np

# Project directory layout
TRAINING_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = TRAINING_DIR.parent
RAW_DATASET_DIR = (
    PROJECT_ROOT / "dataset"
    if (PROJECT_ROOT / "dataset").is_dir()
    else PROJECT_ROOT / "archive (8)"
)
CURATED_DATASET_DIR = TRAINING_DIR / "curated_dataset"
OUTPUTS_DIR = TRAINING_DIR / "outputs"
MODELS_DIR = PROJECT_ROOT / "ml_models"

MODEL_PATH = MODELS_DIR / "dermasense_model.keras"
LABELS_PATH = MODELS_DIR / "class_labels.json"
OOD_INDEX_PATH = MODELS_DIR / "ood_centroids.npz"

# 10 clinically pure, balanced skin-condition classes (60 images each)
SELECTED_CLASSES = [
    "Acne_Vulgaris",
    "Actinic_solar_Damage(Actinic_Keratosis)",
    "Alopecia_Areata",
    "Basal_Cell_Carcinoma",
    "Eczema",
    "Malignant_Melanoma",
    "Psoriasis",
    "Rosacea",
    "Seborrheic_Keratosis",
    "Tinea_Corporis",
]

IMG_SIZE = (224, 224)
NUM_CHANNELS = 3
PREPROCESSING_MODE = "imagenet_std"
LAST_CONV_LAYER = "relu"
CONFIDENCE_THRESHOLD = 0.60
RANDOM_SEED = 42

IMAGENET_MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)
IMAGENET_STD = np.array([0.229, 0.224, 0.225], dtype=np.float32)


def bgr_to_unit_rgb(image_bgr: np.ndarray) -> np.ndarray:
    """Convert BGR image to resized float32 RGB in [0.0, 1.0]."""
    if image_bgr is None or image_bgr.size == 0:
        raise ValueError("Input image is empty or unreadable.")
    image_rgb = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB)
    resized = cv2.resize(image_rgb, IMG_SIZE, interpolation=cv2.INTER_AREA)
    return resized.astype(np.float32) / 255.0


def apply_normalization(unit_rgb: np.ndarray, mode: str = PREPROCESSING_MODE) -> np.ndarray:
    """Normalize [0.0, 1.0] RGB array according to the target CNN backbone."""
    if mode == "imagenet_std":
        return (unit_rgb - IMAGENET_MEAN) / IMAGENET_STD
    return (unit_rgb * 2.0) - 1.0


def preprocess_bgr_image(image_bgr: np.ndarray, mode: str = PREPROCESSING_MODE) -> np.ndarray:
    """Full OpenCV preprocessing pipeline from BGR image to CNN input tensor."""
    return apply_normalization(bgr_to_unit_rgb(image_bgr), mode=mode)


def load_unit_rgb_path(image_path: Path) -> np.ndarray:
    """Load image from disk and return [0.0, 1.0] resized RGB array."""
    image_bgr = cv2.imread(str(image_path))
    if image_bgr is None:
        raise ValueError(f"OpenCV could not decode image: {image_path}")
    return bgr_to_unit_rgb(image_bgr)
