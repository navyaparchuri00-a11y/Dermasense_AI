"""Train, progressively fine-tune, evaluate (Single + 8-View TTA), and export DenseNet121 CNN (.keras)."""

import json
import os
from pathlib import Path

os.environ["TF_CPP_MIN_LOG_LEVEL"] = "2"

import cv2
import matplotlib.pyplot as plt
import numpy as np
import seaborn as sns
import tensorflow as tf
from sklearn.metrics import classification_report, confusion_matrix

from preprocessing import (
    CONFIDENCE_THRESHOLD,
    CURATED_DATASET_DIR,
    IMAGENET_MEAN,
    IMAGENET_STD,
    IMG_SIZE,
    LABELS_PATH,
    LAST_CONV_LAYER,
    MODEL_PATH,
    MODELS_DIR,
    NUM_CHANNELS,
    OOD_INDEX_PATH,
    OUTPUTS_DIR,
    PREPROCESSING_MODE,
    RANDOM_SEED,
    SELECTED_CLASSES,
    apply_normalization,
    load_unit_rgb_path,
)

BATCH_SIZE = 16
HEAD_EPOCHS = 14
FINE_TUNE_STAGE2_EPOCHS = 18
FINE_TUNE_STAGE3_EPOCHS = 14

tf.keras.utils.set_random_seed(RANDOM_SEED)


def load_split_unit_arrays(split_name: str) -> tuple[np.ndarray, np.ndarray]:
    """Load [0, 1] resized RGB images and labels for a split."""
    split_dir = CURATED_DATASET_DIR / split_name
    if not split_dir.is_dir():
        raise FileNotFoundError(f"Split missing: {split_dir}. Run prepare_dataset.py first.")

    images = []
    labels = []
    for class_idx, class_name in enumerate(SELECTED_CLASSES):
        class_dir = split_dir / class_name
        for img_path in sorted(class_dir.glob("*.jpg")):
            images.append(load_unit_rgb_path(img_path))
            labels.append(class_idx)

    return np.asarray(images, dtype=np.float32), np.asarray(labels, dtype=np.int32)


def augment_and_normalize(unit_rgb: tf.Tensor, one_hot_label: tf.Tensor) -> tuple[tf.Tensor, tf.Tensor]:
    """Rich derm-safe augmentation in [0, 1] RGB space before ImageNet normalization."""
    img = tf.image.random_flip_left_right(unit_rgb)
    img = tf.image.random_flip_up_down(img)
    k = tf.random.uniform(shape=[], minval=0, maxval=4, dtype=tf.int32)
    img = tf.image.rot90(img, k=k)

    # Random scale/zoom crop (82% to 100%)
    crop_frac = tf.random.uniform(shape=[], minval=0.82, maxval=1.0, dtype=tf.float32)
    crop_h = tf.cast(tf.cast(IMG_SIZE[0], tf.float32) * crop_frac, tf.int32)
    crop_w = tf.cast(tf.cast(IMG_SIZE[1], tf.float32) * crop_frac, tf.int32)
    img = tf.image.random_crop(img, size=[crop_h, crop_w, NUM_CHANNELS])
    img = tf.image.resize(img, IMG_SIZE, method=tf.image.ResizeMethod.BILINEAR)

    # Mild photometric invariance
    img = tf.image.random_brightness(img, max_delta=0.10)
    img = tf.image.random_contrast(img, lower=0.88, upper=1.12)
    img = tf.image.random_saturation(img, lower=0.85, upper=1.15)
    img = tf.image.random_hue(img, max_delta=0.02)
    img = tf.clip_by_value(img, 0.0, 1.0)

    mean_t = tf.constant(IMAGENET_MEAN, dtype=tf.float32)
    std_t = tf.constant(IMAGENET_STD, dtype=tf.float32)
    img = (img - mean_t) / std_t
    return img, one_hot_label


def normalize_only(unit_rgb: tf.Tensor, one_hot_label: tf.Tensor) -> tuple[tf.Tensor, tf.Tensor]:
    mean_t = tf.constant(IMAGENET_MEAN, dtype=tf.float32)
    std_t = tf.constant(IMAGENET_STD, dtype=tf.float32)
    return (unit_rgb - mean_t) / std_t, one_hot_label


def make_dataset(
    x_unit: np.ndarray, y_int: np.ndarray, num_classes: int, training: bool = False
) -> tf.data.Dataset:
    y_oh = tf.keras.utils.to_categorical(y_int, num_classes=num_classes).astype(np.float32)
    ds = tf.data.Dataset.from_tensor_slices((x_unit, y_oh))
    if training:
        ds = ds.shuffle(buffer_size=len(x_unit), seed=RANDOM_SEED, reshuffle_each_iteration=True)
        ds = ds.map(augment_and_normalize, num_parallel_calls=tf.data.AUTOTUNE)
    else:
        ds = ds.map(normalize_only, num_parallel_calls=tf.data.AUTOTUNE)
    return ds.batch(BATCH_SIZE).prefetch(tf.data.AUTOTUNE)


def build_cnn_model(num_classes: int) -> tuple[tf.keras.Model, tf.keras.Model]:
    """Build flat Functional DenseNet121 so final conv layer 'relu' stays directly accessible."""
    base_model = tf.keras.applications.DenseNet121(
        input_shape=(IMG_SIZE[0], IMG_SIZE[1], NUM_CHANNELS),
        include_top=False,
        weights="imagenet",
    )
    base_model.trainable = False

    reg = tf.keras.regularizers.l2(1e-4)
    x = base_model.output
    x = tf.keras.layers.GlobalAveragePooling2D(name="gap")(x)
    x = tf.keras.layers.Dropout(0.35, name="head_dropout_1")(x)
    x = tf.keras.layers.Dense(192, activation="relu", kernel_regularizer=reg, name="head_dense")(x)
    x = tf.keras.layers.Dropout(0.25, name="head_dropout_2")(x)
    outputs = tf.keras.layers.Dense(
        num_classes, activation="softmax", kernel_regularizer=reg, name="predictions"
    )(x)

    model = tf.keras.Model(
        inputs=base_model.input,
        outputs=outputs,
        name="DermaSense_DenseNet121",
    )
    return model, base_model


def _rotate_norm(tensor: np.ndarray, angle_deg: float) -> np.ndarray:
    h, w = tensor.shape[:2]
    mat = cv2.getRotationMatrix2D((w / 2.0, h / 2.0), angle_deg, 1.0)
    return cv2.warpAffine(tensor, mat, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)


def predict_tta_batch(model: tf.keras.Model, x_unit: np.ndarray) -> np.ndarray:
    """Predict with weighted 8-view Test-Time Augmentation."""
    h, w = IMG_SIZE
    mh1, mw1 = int(h * 0.08), int(w * 0.08)
    mh2, mw2 = int(h * 0.15), int(w * 0.15)
    tta_weights = np.array([1.4, 1.4, 1.2, 1.2, 1.0, 1.0, 0.9, 0.9], dtype=np.float32)
    tta_weights /= np.sum(tta_weights)

    all_probs = []
    for unit_img in x_unit:
        norm_img = apply_normalization(unit_img, PREPROCESSING_MODE)
        hflip = norm_img[:, ::-1, :]
        crop1 = apply_normalization(
            cv2.resize(unit_img[mh1 : h - mh1, mw1 : w - mw1], IMG_SIZE, interpolation=cv2.INTER_AREA),
            PREPROCESSING_MODE,
        )
        crop2 = apply_normalization(
            cv2.resize(unit_img[mh2 : h - mh2, mw2 : w - mw2], IMG_SIZE, interpolation=cv2.INTER_AREA),
            PREPROCESSING_MODE,
        )
        rot_p = _rotate_norm(norm_img, 6.0)
        rot_n = _rotate_norm(norm_img, -6.0)
        tta_batch = np.stack(
            [norm_img, hflip, crop1, crop1[:, ::-1, :], crop2, crop2[:, ::-1, :], rot_p, rot_n],
            axis=0,
        )
        probs = model.predict(tta_batch, verbose=0)
        all_probs.append(np.sum(probs * tta_weights[:, None], axis=0))
    return np.asarray(all_probs, dtype=np.float32)


def plot_training_history(
    hist_stage1: tf.keras.callbacks.History,
    hist_stage2: tf.keras.callbacks.History,
    hist_stage3: tf.keras.callbacks.History,
    save_path: Path,
) -> None:
    acc = hist_stage1.history["accuracy"] + hist_stage2.history["accuracy"] + hist_stage3.history["accuracy"]
    val_acc = hist_stage1.history["val_accuracy"] + hist_stage2.history["val_accuracy"] + hist_stage3.history["val_accuracy"]
    loss = hist_stage1.history["loss"] + hist_stage2.history["loss"] + hist_stage3.history["loss"]
    val_loss = hist_stage1.history["val_loss"] + hist_stage2.history["val_loss"] + hist_stage3.history["val_loss"]
    ft1 = len(hist_stage1.history["accuracy"])
    ft2 = ft1 + len(hist_stage2.history["accuracy"])

    fig, axes = plt.subplots(1, 2, figsize=(13, 5))
    axes[0].plot(acc, label="Train Accuracy", linewidth=2)
    axes[0].plot(val_acc, label="Val Accuracy", linewidth=2)
    axes[0].axvline(ft1 - 1, color="gray", linestyle="--", label="Stage 2 (conv5)")
    axes[0].axvline(ft2 - 1, color="purple", linestyle=":", label="Stage 3 (conv4+conv5)")
    axes[0].set_title("DenseNet121 Accuracy")
    axes[0].set_xlabel("Epoch")
    axes[0].set_ylabel("Accuracy")
    axes[0].legend()
    axes[0].grid(alpha=0.3)

    axes[1].plot(loss, label="Train Loss", linewidth=2)
    axes[1].plot(val_loss, label="Val Loss", linewidth=2)
    axes[1].axvline(ft1 - 1, color="gray", linestyle="--", label="Stage 2 (conv5)")
    axes[1].axvline(ft2 - 1, color="purple", linestyle=":", label="Stage 3 (conv4+conv5)")
    axes[1].set_title("DenseNet121 Loss")
    axes[1].set_xlabel("Epoch")
    axes[1].set_ylabel("Categorical Crossentropy")
    axes[1].legend()
    axes[1].grid(alpha=0.3)

    plt.tight_layout()
    plt.savefig(save_path, dpi=150)
    plt.close(fig)


def plot_confusion_matrix(
    y_true: np.ndarray, y_pred: np.ndarray, save_path: Path
) -> None:
    cm = confusion_matrix(y_true, y_pred)
    fig, ax = plt.subplots(figsize=(11, 9))
    sns.heatmap(
        cm,
        annot=True,
        fmt="d",
        cmap="Blues",
        xticklabels=SELECTED_CLASSES,
        yticklabels=SELECTED_CLASSES,
        ax=ax,
    )
    ax.set_xlabel("Predicted Class")
    ax.set_ylabel("True Class")
    ax.set_title("DermaSense AI DenseNet121 Test Confusion Matrix (8-View TTA)")
    plt.xticks(rotation=35, ha="right", fontsize=8)
    plt.yticks(rotation=0, fontsize=8)
    plt.tight_layout()
    plt.savefig(save_path, dpi=150)
    plt.close(fig)


def rebuild_ood_index(
    model: tf.keras.Model, x_train_unit: np.ndarray, y_train: np.ndarray, x_test_unit: np.ndarray
) -> float:
    x_train_norm = apply_normalization(x_train_unit, PREPROCESSING_MODE)
    x_test_norm = apply_normalization(x_test_unit, PREPROCESSING_MODE)

    feat_model = tf.keras.Model(
        inputs=model.inputs,
        outputs=[model.get_layer("gap").output, model.output],
    )
    train_raw, _ = feat_model.predict(x_train_norm, batch_size=32, verbose=0)
    train_vec = train_raw / (np.linalg.norm(train_raw, axis=1, keepdims=True) + 1e-8)

    centroids = []
    for idx in range(len(SELECTED_CLASSES)):
        cls_vecs = train_vec[y_train == idx]
        c = np.mean(cls_vecs, axis=0)
        centroids.append(c / (np.linalg.norm(c) + 1e-8))

    test_raw, _ = feat_model.predict(x_test_norm, batch_size=32, verbose=0)
    test_vec = test_raw / (np.linalg.norm(test_raw, axis=1, keepdims=True) + 1e-8)
    sim_matrix = test_vec @ train_vec.T
    top5_means = np.mean(np.sort(sim_matrix, axis=1)[:, -5:], axis=1)
    calibrated_threshold = round(float(np.min(top5_means)) - 0.01, 3)

    np.savez(
        OOD_INDEX_PATH,
        centroids=np.stack(centroids).astype(np.float32),
        train_feats=train_vec.astype(np.float16),
        classes=np.array(SELECTED_CLASSES),
    )
    print(
        f"Rebuilt OOD index ({len(train_vec)} train embeddings). "
        f"Test Top-5 sim min={np.min(top5_means):.3f}, threshold={calibrated_threshold:.3f}, mean={np.mean(top5_means):.3f}"
    )
    return calibrated_threshold


def export_metadata(ood_threshold: float) -> None:
    metadata = {
        "model_name": "DermaSense_DenseNet121",
        "classes": SELECTED_CLASSES,
        "num_classes": len(SELECTED_CLASSES),
        "input_size": list(IMG_SIZE),
        "color_space": "RGB",
        "preprocessing": PREPROCESSING_MODE,
        "normalization": "(pixel_float32 / 255.0 - imagenet_mean) / imagenet_std",
        "last_conv_layer": LAST_CONV_LAYER,
        "confidence_threshold": CONFIDENCE_THRESHOLD,
        "ood_similarity_threshold": ood_threshold,
        "tta_enabled": True,
    }
    LABELS_PATH.write_text(json.dumps(metadata, indent=2), encoding="utf-8")


def main() -> None:
    OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
    MODELS_DIR.mkdir(parents=True, exist_ok=True)

    print("Loading prepared dataset splits...")
    x_train_u, y_train = load_split_unit_arrays("train")
    x_val_u, y_val = load_split_unit_arrays("val")
    x_test_u, y_test = load_split_unit_arrays("test")
    print(f"Loaded shapes -> Train: {x_train_u.shape}, Val: {x_val_u.shape}, Test: {x_test_u.shape}")

    num_classes = len(SELECTED_CLASSES)
    train_ds = make_dataset(x_train_u, y_train, num_classes, training=True)
    val_ds = make_dataset(x_val_u, y_val, num_classes, training=False)
    test_ds = make_dataset(x_test_u, y_test, num_classes, training=False)

    model, base_model = build_cnn_model(num_classes)
    _ = model.get_layer(LAST_CONV_LAYER)

    loss_fn = tf.keras.losses.CategoricalCrossentropy(label_smoothing=0.05)

    checkpoint_cb = tf.keras.callbacks.ModelCheckpoint(
        filepath=str(MODEL_PATH),
        monitor="val_accuracy",
        mode="max",
        save_best_only=True,
        verbose=1,
    )
    early_stop_cb = tf.keras.callbacks.EarlyStopping(
        monitor="val_accuracy",
        mode="max",
        patience=7,
        restore_best_weights=True,
        verbose=1,
    )
    reduce_lr_cb = tf.keras.callbacks.ReduceLROnPlateau(
        monitor="val_loss",
        factor=0.5,
        patience=3,
        min_lr=1e-6,
        verbose=1,
    )

    print("\n--- Stage 1: DenseNet121 Head Training (Base Frozen) ---")
    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=1e-3),
        loss=loss_fn,
        metrics=["accuracy"],
    )
    hist1 = model.fit(
        train_ds,
        validation_data=val_ds,
        epochs=HEAD_EPOCHS,
        callbacks=[checkpoint_cb, early_stop_cb, reduce_lr_cb],
    )

    print("\n--- Stage 2: Fine-Tuning Top DenseNet121 Block (conv5_*) ---")
    for layer in base_model.layers:
        if layer.name.startswith("conv5_") and not isinstance(
            layer, tf.keras.layers.BatchNormalization
        ):
            layer.trainable = True

    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=6e-5),
        loss=loss_fn,
        metrics=["accuracy"],
    )
    hist2 = model.fit(
        train_ds,
        validation_data=val_ds,
        epochs=FINE_TUNE_STAGE2_EPOCHS,
        callbacks=[checkpoint_cb, early_stop_cb, reduce_lr_cb],
    )

    print("\n--- Stage 3: Deep Texture Fine-Tuning (conv4_* + conv5_*) ---")
    for layer in base_model.layers:
        if (layer.name.startswith("conv4_") or layer.name.startswith("conv5_")) and not isinstance(
            layer, tf.keras.layers.BatchNormalization
        ):
            layer.trainable = True

    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=1.5e-5),
        loss=loss_fn,
        metrics=["accuracy"],
    )
    hist3 = model.fit(
        train_ds,
        validation_data=val_ds,
        epochs=FINE_TUNE_STAGE3_EPOCHS,
        callbacks=[checkpoint_cb, early_stop_cb, reduce_lr_cb],
    )

    best_model = tf.keras.models.load_model(MODEL_PATH)
    single_loss, single_acc = best_model.evaluate(test_ds, verbose=0)
    print(f"\nSingle-view Test Loss: {single_loss:.4f} | Single-view Test Accuracy: {single_acc:.4f}")

    y_probs_tta = predict_tta_batch(best_model, x_test_u)
    y_pred_tta = np.argmax(y_probs_tta, axis=1)
    tta_acc = float(np.mean(y_pred_tta == y_test))
    print(f"8-View TTA Test Accuracy: {tta_acc:.4f}")

    report_text = classification_report(
        y_test,
        y_pred_tta,
        target_names=SELECTED_CLASSES,
        digits=4,
        zero_division=0,
    )
    report_dict = classification_report(
        y_test,
        y_pred_tta,
        target_names=SELECTED_CLASSES,
        output_dict=True,
        zero_division=0,
    )
    print("\nClassification Report (DenseNet121 + 8-View TTA):\n")
    print(report_text)

    (OUTPUTS_DIR / "classification_report.txt").write_text(report_text, encoding="utf-8")
    summary = {
        "backbone": "DenseNet121",
        "single_view_test_accuracy": float(single_acc),
        "tta_test_accuracy": tta_acc,
        "test_loss": float(single_loss),
        "macro_avg": report_dict["macro avg"],
        "weighted_avg": report_dict["weighted avg"],
    }
    (OUTPUTS_DIR / "metrics_summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )

    plot_training_history(hist1, hist2, hist3, OUTPUTS_DIR / "training_history.png")
    plot_confusion_matrix(y_test, y_pred_tta, OUTPUTS_DIR / "confusion_matrix.png")

    ood_threshold = rebuild_ood_index(best_model, x_train_u, y_train, x_test_u)
    export_metadata(ood_threshold)

    print(f"\nExported DenseNet121 model to: {MODEL_PATH}")
    print(f"Exported metadata to:          {LABELS_PATH}")


if __name__ == "__main__":
    main()