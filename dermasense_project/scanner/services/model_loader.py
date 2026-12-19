"""Thread-safe singleton loader and predictor with 8-view TTA and OOD reliability check."""

import json
import os
import threading
from pathlib import Path
import cv2
import numpy as np
from django.conf import settings

from .image_quality import preprocess_bgr_for_model

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")

_MODEL_LOCK = threading.Lock()
_CACHED_MODEL = None
_CACHED_FEAT_MODEL = None
_CACHED_METADATA = None
_CACHED_CENTROIDS = None
_CACHED_TRAIN_FEATS = None

DEFAULT_OOD_SIMILARITY_THRESHOLD = 0.58


def format_class_label(raw_label: str) -> str:
    """Format dataset folder class name into a human-readable condition title."""
    return raw_label.replace("_", " ")


def _center_square_crop(image_bgr: np.ndarray) -> np.ndarray:
    """Crop centered square so wide/tall phone photos don't squash lesion geometry."""
    h, w = image_bgr.shape[:2]
    if h == w:
        return image_bgr
    side = min(h, w)
    y0 = (h - side) // 2
    x0 = (w - side) // 2
    return image_bgr[y0 : y0 + side, x0 : x0 + side]


def _gentle_color_constancy(image_bgr: np.ndarray, strength: float = 0.35) -> np.ndarray:
    """Apply mild Gray-World white balance blended with original to preserve true redness."""
    img_f = image_bgr.astype(np.float32)
    means = np.mean(img_f, axis=(0, 1)) + 1e-6
    avg_gray = float(np.mean(means))
    scale = np.clip(avg_gray / means, 0.75, 1.35)
    balanced = np.clip(img_f * scale, 0, 255)
    blended = np.clip((1.0 - strength) * img_f + strength * balanced, 0, 255)
    return blended.astype(np.uint8)


def _rotate_tensor(tensor: np.ndarray, angle_deg: float) -> np.ndarray:
    """Rotate normalized tensor slightly around center with reflection border."""
    h, w = tensor.shape[:2]
    mat = cv2.getRotationMatrix2D((w / 2.0, h / 2.0), angle_deg, 1.0)
    return cv2.warpAffine(tensor, mat, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)


def load_model_and_metadata():
    """Load the exported .keras model, class_labels.json, and optional OOD index once."""
    global _CACHED_MODEL, _CACHED_FEAT_MODEL, _CACHED_METADATA, _CACHED_CENTROIDS, _CACHED_TRAIN_FEATS
    if _CACHED_MODEL is not None and _CACHED_METADATA is not None:
        return _CACHED_MODEL, _CACHED_METADATA

    with _MODEL_LOCK:
        if _CACHED_MODEL is None or _CACHED_METADATA is None:
            model_path = Path(settings.CNN_MODEL_PATH)
            labels_path = Path(settings.CNN_LABELS_PATH)

            if not model_path.exists():
                raise FileNotFoundError(f"Trained CNN model not found at {model_path}")
            if not labels_path.exists():
                raise FileNotFoundError(f"Class labels metadata not found at {labels_path}")

            import tensorflow as tf

            _CACHED_METADATA = json.loads(labels_path.read_text(encoding="utf-8"))
            _CACHED_MODEL = tf.keras.models.load_model(model_path)

            if any(layer.name == "gap" for layer in _CACHED_MODEL.layers):
                _CACHED_FEAT_MODEL = tf.keras.Model(
                    inputs=_CACHED_MODEL.inputs,
                    outputs=[_CACHED_MODEL.get_layer("gap").output, _CACHED_MODEL.output],
                )

            centroids_path = Path(settings.ML_MODELS_DIR) / "ood_centroids.npz"
            if centroids_path.exists():
                data = np.load(centroids_path)
                if "centroids" in data:
                    _CACHED_CENTROIDS = data["centroids"]
                if "train_feats" in data:
                    _CACHED_TRAIN_FEATS = data["train_feats"].astype(np.float32)

            sz = tuple(_CACHED_METADATA.get("input_size", [224, 224]))
            dummy = np.zeros((1, sz[1], sz[0], 3), dtype=np.float32)
            if _CACHED_FEAT_MODEL is not None:
                _CACHED_FEAT_MODEL(dummy, training=False)
            else:
                _CACHED_MODEL(dummy, training=False)

    return _CACHED_MODEL, _CACHED_METADATA


def predict_skin_image(image_bgr: np.ndarray) -> dict:
    """Run weighted 8-view TTA CNN inference + multi-view OOD check on a validated BGR image."""
    model, metadata = load_model_and_metadata()
    classes: list[str] = metadata["classes"]
    target_size = tuple(metadata.get("input_size", [224, 224]))
    prep_mode = metadata.get("preprocessing", "mobilenet_v2")
    threshold = min(float(metadata.get("confidence_threshold", 0.50)), 0.50)
    ood_threshold = min(
        float(metadata.get("ood_similarity_threshold", DEFAULT_OOD_SIMILARITY_THRESHOLD)),
        DEFAULT_OOD_SIMILARITY_THRESHOLD,
    )

    clean_bgr = _gentle_color_constancy(_center_square_crop(image_bgr), strength=0.35)
    tensor = preprocess_bgr_for_model(clean_bgr, target_size=target_size, mode=prep_mode)

    if metadata.get("tta_enabled", False):
        h, w = target_size[1], target_size[0]
        mh1, mw1 = int(h * 0.08), int(w * 0.08)
        mh2, mw2 = int(h * 0.15), int(w * 0.15)
        hflip = tensor[:, ::-1, :]
        crop1 = cv2.resize(tensor[mh1 : h - mh1, mw1 : w - mw1], target_size, interpolation=cv2.INTER_AREA)
        crop2 = cv2.resize(tensor[mh2 : h - mh2, mw2 : w - mw2], target_size, interpolation=cv2.INTER_AREA)
        rot_p = _rotate_tensor(tensor, 6.0)
        rot_n = _rotate_tensor(tensor, -6.0)
        batch = np.stack(
            [tensor, hflip, crop1, crop1[:, ::-1, :], crop2, crop2[:, ::-1, :], rot_p, rot_n],
            axis=0,
        )
        tta_weights = np.array([1.4, 1.4, 1.2, 1.2, 1.0, 1.0, 0.9, 0.9], dtype=np.float32)
        tta_weights /= np.sum(tta_weights)
    else:
        batch = np.expand_dims(tensor, axis=0)
        tta_weights = np.array([1.0], dtype=np.float32)

    ood_similarity = None
    if _CACHED_FEAT_MODEL is not None and (
        _CACHED_TRAIN_FEATS is not None or _CACHED_CENTROIDS is not None
    ):
        feats_t, probs_t = _CACHED_FEAT_MODEL(batch, training=False)
        feats, probs_batch = feats_t.numpy(), probs_t.numpy()
        probs = np.sum(probs_batch * tta_weights[:, None], axis=0)

        core_feats = feats[: min(4, len(feats))]
        core_norms = core_feats / (np.linalg.norm(core_feats, axis=1, keepdims=True) + 1e-8)
        feat_norm = np.mean(core_norms, axis=0)
        feat_norm = feat_norm / (np.linalg.norm(feat_norm) + 1e-8)

        if _CACHED_TRAIN_FEATS is not None:
            sims = np.sort(_CACHED_TRAIN_FEATS @ feat_norm)[-5:]
            ood_similarity = float(np.mean(sims))
        else:
            sims = _CACHED_CENTROIDS @ feat_norm
            ood_similarity = float(np.max(sims))
    else:
        probs_batch = model(batch, training=False).numpy()
        probs = np.sum(probs_batch * tta_weights[:, None], axis=0)

    pred_idx = int(np.argmax(probs))
    predicted_class = classes[pred_idx]
    confidence_score = float(probs[pred_idx])

    sorted_pairs = sorted(
        ((cls, float(p)) for cls, p in zip(classes, probs)),
        key=lambda item: item[1],
        reverse=True,
    )
    all_probabilities = {cls: round(prob, 4) for cls, prob in sorted_pairs}
    margin = float(sorted_pairs[0][1] - sorted_pairs[1][1]) if len(sorted_pairs) > 1 else confidence_score

    is_out_of_scope = ood_similarity is not None and ood_similarity < ood_threshold
    is_uncertain = is_out_of_scope or not (
        (confidence_score >= threshold and margin >= 0.12)
        or (confidence_score >= 0.45 and margin >= 0.18)
    )

    top_readable = format_class_label(predicted_class)
    if is_out_of_scope:
        explanation = (
            f"Out-of-scope or non-close-up image detected (feature match {ood_similarity:.1%} < {ood_threshold:.0%} threshold). "
            f"Even though softmax favored {top_readable} ({confidence_score:.1%}), this photo does not closely match "
            f"clinical skin-lesion close-ups (it may show normal skin, room background, or an unsupported condition). "
            f"Capture a close-up of only the skin area inside the target frame."
        )
    elif is_uncertain:
        explanation = (
            f"Low confidence ({confidence_score:.1%}, below {threshold:.0%} threshold). "
            f"The image may be outside the 10 supported conditions or visually ambiguous. "
            f"Closest pattern: {top_readable}. Please retake in clear lighting or consult a dermatologist."
        )
    else:
        runner_up, runner_prob = sorted_pairs[1]
        explanation = (
            f"The CNN matched visual features most closely with {top_readable} "
            f"({confidence_score:.1%} relative model score across 10 trained classes; "
            f"next closest: {format_class_label(runner_up)} at {runner_prob:.1%}). "
            f"This is an educational screening insight, not a clinical diagnosis."
        )

    return {
        "predicted_class": predicted_class,
        "predicted_class_display": top_readable,
        "predicted_index": pred_idx,
        "confidence_score": round(confidence_score, 4),
        "ood_similarity": round(ood_similarity, 4) if ood_similarity is not None else None,
        "is_out_of_scope": is_out_of_scope,
        "all_probabilities": all_probabilities,
        "is_uncertain": is_uncertain,
        "explanation": explanation,
        "model_version": metadata.get("model_name", "DermaSense_MobileNetV2"),
    }