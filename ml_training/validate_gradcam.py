"""Validate the exported .keras model and Grad-CAM heatmaps on test images.

Generates side-by-side comparison panels (Original | Grad-CAM Heatmap | Overlay)
in ml_training/outputs/gradcam_samples/ to verify explainability before Django
integration.
"""

import json
import os
from pathlib import Path

os.environ["TF_CPP_MIN_LOG_LEVEL"] = "2"

import cv2
import matplotlib.pyplot as plt
import numpy as np
import tensorflow as tf

from preprocessing import (
    CURATED_DATASET_DIR,
    IMG_SIZE,
    LABELS_PATH,
    MODEL_PATH,
    OUTPUTS_DIR,
    preprocess_bgr_image,
)


def compute_gradcam_heatmap(
    model: tf.keras.Model,
    preprocessed_batch: np.ndarray,
    last_conv_layer_name: str,
    class_index: int,
) -> np.ndarray:
    """Compute a normalized [0, 1] Grad-CAM activation heatmap for class_index."""
    grad_model = tf.keras.Model(
        inputs=model.inputs,
        outputs=[model.get_layer(last_conv_layer_name).output, model.output],
    )

    with tf.GradientTape() as tape:
        conv_outputs, predictions = grad_model(preprocessed_batch, training=False)
        target_score = predictions[:, class_index]

    grads = tape.gradient(target_score, conv_outputs)
    pooled_grads = tf.reduce_mean(grads, axis=(0, 1, 2))
    conv_map = conv_outputs[0]

    heatmap = tf.reduce_sum(conv_map * pooled_grads, axis=-1)
    heatmap = tf.maximum(heatmap, 0)
    max_val = tf.reduce_max(heatmap)
    if max_val > 0:
        heatmap = heatmap / max_val
    return heatmap.numpy()


def render_gradcam_views(
    original_bgr: np.ndarray, heatmap: np.ndarray, alpha: float = 0.45
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return RGB original (224x224), RGB heatmap, and RGB blended overlay."""
    original_resized_bgr = cv2.resize(original_bgr, IMG_SIZE, interpolation=cv2.INTER_AREA)
    original_rgb = cv2.cvtColor(original_resized_bgr, cv2.COLOR_BGR2RGB)

    heatmap_resized = cv2.resize(heatmap, IMG_SIZE, interpolation=cv2.INTER_CUBIC)
    heatmap_uint8 = np.uint8(255 * heatmap_resized)
    heatmap_bgr = cv2.applyColorMap(heatmap_uint8, cv2.COLORMAP_JET)
    heatmap_rgb = cv2.cvtColor(heatmap_bgr, cv2.COLOR_BGR2RGB)

    overlay_rgb = cv2.addWeighted(original_rgb, 1.0 - alpha, heatmap_rgb, alpha, 0)
    return original_rgb, heatmap_rgb, overlay_rgb


def main() -> None:
    if not MODEL_PATH.exists() or not LABELS_PATH.exists():
        raise FileNotFoundError("Trained model or labels missing. Run train_cnn.py first.")

    metadata = json.loads(LABELS_PATH.read_text(encoding="utf-8"))
    classes = metadata["classes"]
    last_conv_layer = metadata["last_conv_layer"]
    prep_mode = metadata.get("preprocessing", "mobilenet_v2")
    threshold = metadata["confidence_threshold"]

    model = tf.keras.models.load_model(MODEL_PATH)
    samples_out_dir = OUTPUTS_DIR / "gradcam_samples"
    samples_out_dir.mkdir(parents=True, exist_ok=True)

    test_dir = CURATED_DATASET_DIR / "test"
    print(f"Validating Grad-CAM across {len(classes)} classes...")

    for class_name in classes:
        class_test_dir = test_dir / class_name
        sample_files = sorted(class_test_dir.glob("*.jpg"))
        if not sample_files:
            continue

        sample_path = sample_files[0]
        original_bgr = cv2.imread(str(sample_path))
        tensor = preprocess_bgr_image(original_bgr, mode=prep_mode)
        batch = np.expand_dims(tensor, axis=0)

        probs = model.predict(batch, verbose=0)[0]
        pred_idx = int(np.argmax(probs))
        pred_class = classes[pred_idx]
        confidence = float(probs[pred_idx])
        uncertain_flag = " [UNCERTAIN]" if confidence < threshold else ""

        heatmap = compute_gradcam_heatmap(model, batch, last_conv_layer, pred_idx)
        orig_rgb, heat_rgb, overlay_rgb = render_gradcam_views(original_bgr, heatmap)

        fig, axes = plt.subplots(1, 3, figsize=(12, 4))
        titles = [
            f"Original\nTrue: {class_name}",
            "Grad-CAM Heatmap",
            f"Overlay\nPred: {pred_class} ({confidence:.1%}){uncertain_flag}",
        ]
        for ax, img_arr, title in zip(axes, [orig_rgb, heat_rgb, overlay_rgb], titles):
            ax.imshow(img_arr)
            ax.set_title(title, fontsize=9)
            ax.axis("off")

        plt.tight_layout()
        out_file = samples_out_dir / f"gradcam_{class_name}.png"
        plt.savefig(out_file, dpi=140)
        plt.close(fig)
        print(f"  {class_name:<40} -> Pred: {pred_class:<40} ({confidence:.1%}){uncertain_flag}")

    print(f"\nSaved Grad-CAM validation panels to: {samples_out_dir}")


if __name__ == "__main__":
    main()
