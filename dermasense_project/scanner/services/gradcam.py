"""Grad-CAM explainable AI service for DermaSense AI."""

import cv2
import numpy as np

from .image_quality import preprocess_bgr_for_model
from .model_loader import format_class_label, load_model_and_metadata


def _describe_activation_region(heatmap: np.ndarray) -> str:
    """Compute human-readable spatial focus explanation from a [0, 1] heatmap."""
    high_mask = heatmap >= 0.55
    coverage_pct = float(np.mean(heatmap >= 0.50) * 100.0)

    if not np.any(high_mask):
        return (
            "Model attention was broadly distributed across the image without a sharp focal cluster. "
            "If the lesion is small, try capturing a closer, centered photo."
        )

    ys, xs = np.where(high_mask)
    cy = float(np.mean(ys)) / max(heatmap.shape[0], 1)
    cx = float(np.mean(xs)) / max(heatmap.shape[1], 1)

    v_pos = "upper" if cy < 0.36 else ("lower" if cy > 0.64 else "central")
    h_pos = "left" if cx < 0.36 else ("right" if cx > 0.64 else "middle")
    zone = "center" if (v_pos == "central" and h_pos == "middle") else f"{v_pos}-{h_pos}"

    border_note = ""
    if cy < 0.15 or cy > 0.85 or cx < 0.15 or cx > 0.85:
        border_note = (
            " Attention appears near the frame edge; verify that the skin lesion is centered."
        )

    return (
        f"Grad-CAM focused primarily on the {zone} region (covering ~{coverage_pct:.1f}% of the 224x224 frame). "
        f"Warm red/yellow pixels had the strongest positive influence on the prediction.{border_note}"
    )


def generate_gradcam_artifacts(
    image_bgr: np.ndarray, class_index: int, predicted_class: str, alpha: float = 0.45
) -> dict:
    """Generate Grad-CAM heatmap PNG bytes, overlay PNG bytes, and region explanation."""
    import tensorflow as tf

    model, metadata = load_model_and_metadata()
    target_size = tuple(metadata.get("input_size", [224, 224]))
    prep_mode = metadata.get("preprocessing", "mobilenet_v2")
    last_conv_layer = metadata.get("last_conv_layer", "Conv_1")

    tensor = preprocess_bgr_for_model(image_bgr, target_size=target_size, mode=prep_mode)
    batch = np.expand_dims(tensor, axis=0)

    grad_model = tf.keras.Model(
        inputs=model.inputs,
        outputs=[model.get_layer(last_conv_layer).output, model.output],
    )

    with tf.GradientTape() as tape:
        conv_outputs, predictions = grad_model(batch, training=False)
        target_score = predictions[:, class_index]

    grads = tape.gradient(target_score, conv_outputs)
    pooled_grads = tf.reduce_mean(grads, axis=(0, 1, 2))
    conv_map = conv_outputs[0]

    heatmap = tf.reduce_sum(conv_map * pooled_grads, axis=-1)
    heatmap = tf.maximum(heatmap, 0)
    max_val = tf.reduce_max(heatmap)
    if max_val > 0:
        heatmap = heatmap / max_val
    heatmap_np = heatmap.numpy()

    original_resized_bgr = cv2.resize(image_bgr, target_size, interpolation=cv2.INTER_AREA)
    heatmap_resized = cv2.resize(heatmap_np, target_size, interpolation=cv2.INTER_CUBIC)
    heatmap_uint8 = np.uint8(255 * np.clip(heatmap_resized, 0.0, 1.0))
    heatmap_bgr = cv2.applyColorMap(heatmap_uint8, cv2.COLORMAP_JET)
    overlay_bgr = cv2.addWeighted(original_resized_bgr, 1.0 - alpha, heatmap_bgr, alpha, 0)

    ok_heat, heat_buf = cv2.imencode(".png", heatmap_bgr)
    ok_over, over_buf = cv2.imencode(".png", overlay_bgr)
    if not ok_heat or not ok_over:
        raise RuntimeError("Failed to encode Grad-CAM visualizations as PNG.")

    region_text = _describe_activation_region(heatmap_resized)
    readable_cls = format_class_label(predicted_class)
    explanation = f"Visual evidence for {readable_cls}: {region_text}"

    return {
        "heatmap_bytes": heat_buf.tobytes(),
        "overlay_bytes": over_buf.tobytes(),
        "region_explanation": explanation,
    }
