"""
DermaSense AI - retraining script (TensorFlow / Keras)

Expected folder layout (class folder names = class labels):

data/
  train/  Acne_Vulgaris/ ... Tinea_Corporis/  Normal_Skin/  Other_NotSkin/
  val/    (same class folders)
  test/   (same class folders)

IMPORTANT: split train/val/test by PATIENT (or by source image), never by
random augmented copies, otherwise the test accuracy is inflated by leakage.

Run:  python train_dermasense.py
"""

import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import tensorflow as tf
from scipy.optimize import minimize_scalar
from sklearn.metrics import classification_report, confusion_matrix
from sklearn.utils.class_weight import compute_class_weight
from tensorflow import keras
from tensorflow.keras import layers
from tensorflow.keras.applications import DenseNet121
from tensorflow.keras.applications.densenet import preprocess_input

# ---------------- config ----------------
DATA_DIR = "data"
OUT_DIR = "model_out"
IMG_SIZE = (224, 224)
BATCH = 32
EPOCHS_STAGE1 = 10
EPOCHS_STAGE2 = 25
LR_STAGE1 = 1e-3
LR_STAGE2 = 1e-5
UNFREEZE_LAST = 120      # number of last layers to unfreeze in stage 2
LABEL_SMOOTHING = 0.1
SEED = 42

os.makedirs(OUT_DIR, exist_ok=True)
tf.keras.utils.set_random_seed(SEED)


# ---------------- data ----------------
def load(split, shuffle):
    return keras.utils.image_dataset_from_directory(
        os.path.join(DATA_DIR, split),
        image_size=IMG_SIZE,
        batch_size=BATCH,
        label_mode="categorical",
        shuffle=shuffle,
        seed=SEED,
    )


train_ds = load("train", True)
val_ds = load("val", False)
test_ds = load("test", False)

class_names = train_ds.class_names
num_classes = len(class_names)
print("Classes:", class_names)
with open(os.path.join(OUT_DIR, "class_names.json"), "w") as f:
    json.dump(class_names, f, indent=2)

# class weights (handles imbalance)
labels = np.concatenate([np.argmax(y, axis=1) for _, y in train_ds], axis=0)
weights = compute_class_weight("balanced", classes=np.arange(num_classes), y=labels)
class_weight = {i: float(w) for i, w in enumerate(weights)}
print("Class weights:", class_weight)

AUTOTUNE = tf.data.AUTOTUNE
train_ds = train_ds.prefetch(AUTOTUNE)
val_ds = val_ds.prefetch(AUTOTUNE)
test_ds = test_ds.prefetch(AUTOTUNE)

# ---------------- model ----------------
# Strong augmentation so webcam / phone photos work, not only clean dataset images.
augment = keras.Sequential(
    [
        layers.RandomFlip("horizontal_and_vertical"),
        layers.RandomRotation(0.15),
        layers.RandomZoom(0.2),
        layers.RandomContrast(0.25),
        layers.RandomBrightness(0.25),
    ],
    name="augment",
)

base = DenseNet121(include_top=False, weights="imagenet", input_shape=IMG_SIZE + (3,))
base.trainable = False

inputs = keras.Input(shape=IMG_SIZE + (3,))
x = augment(inputs)
# NOTE: must match the preprocessing used in scanner/services/model_loader.py
x = layers.Lambda(preprocess_input, name="densenet_preprocess")(x)
x = base(x, training=False)
x = layers.GlobalAveragePooling2D()(x)
x = layers.BatchNormalization()(x)
x = layers.Dropout(0.4)(x)
x = layers.Dense(256, activation="relu")(x)
x = layers.Dropout(0.3)(x)
outputs = layers.Dense(num_classes, activation="softmax")(x)
model = keras.Model(inputs, outputs)

loss = keras.losses.CategoricalCrossentropy(label_smoothing=LABEL_SMOOTHING)


def compile_model(lr):
    model.compile(
        optimizer=keras.optimizers.Adam(lr),
        loss=loss,
        metrics=["accuracy", keras.metrics.TopKCategoricalAccuracy(k=3, name="top3")],
    )


def callbacks(tag):
    return [
        keras.callbacks.ModelCheckpoint(
            os.path.join(OUT_DIR, f"best_{tag}.keras"),
            monitor="val_accuracy", save_best_only=True, mode="max",
        ),
        keras.callbacks.EarlyStopping(
            monitor="val_loss", patience=6, restore_best_weights=True
        ),
        keras.callbacks.ReduceLROnPlateau(monitor="val_loss", factor=0.3, patience=3),
    ]


# ---------------- stage 1: train the new head ----------------
compile_model(LR_STAGE1)
model.fit(
    train_ds, validation_data=val_ds, epochs=EPOCHS_STAGE1,
    class_weight=class_weight, callbacks=callbacks("stage1"),
)

# ---------------- stage 2: fine-tune last blocks ----------------
base.trainable = True
for layer in base.layers[:-UNFREEZE_LAST]:
    layer.trainable = False
for layer in base.layers:  # keep BatchNorm frozen for stable fine-tuning
    if isinstance(layer, layers.BatchNormalization):
        layer.trainable = False

compile_model(LR_STAGE2)
model.fit(
    train_ds, validation_data=val_ds, epochs=EPOCHS_STAGE2,
    class_weight=class_weight, callbacks=callbacks("stage2"),
)

model.save(os.path.join(OUT_DIR, "dermasense_final.keras"))


# ---------------- evaluation ----------------
def predict_all(ds):
    probs, y_true = [], []
    for xb, yb in ds:
        probs.append(model.predict(xb, verbose=0))
        y_true.append(np.argmax(yb.numpy(), axis=1))
    return np.concatenate(probs), np.concatenate(y_true)


test_probs, y_true = predict_all(test_ds)
y_pred = np.argmax(test_probs, axis=1)

report = classification_report(
    y_true, y_pred, target_names=class_names, digits=3, zero_division=0
)
print(report)
with open(os.path.join(OUT_DIR, "classification_report.txt"), "w") as f:
    f.write(report)

cm = confusion_matrix(y_true, y_pred)
fig, ax = plt.subplots(figsize=(9, 8))
ax.imshow(cm, cmap="Blues")
ax.set_xticks(range(num_classes))
ax.set_yticks(range(num_classes))
ax.set_xticklabels(class_names, rotation=60, ha="right")
ax.set_yticklabels(class_names)
for i in range(num_classes):
    for j in range(num_classes):
        ax.text(j, i, cm[i, j], ha="center", va="center",
                color="white" if cm[i, j] > cm.max() / 2 else "black")
ax.set_xlabel("Predicted")
ax.set_ylabel("True")
ax.set_title("Confusion Matrix (test set)")
fig.tight_layout()
fig.savefig(os.path.join(OUT_DIR, "confusion_matrix.png"), dpi=150)

print("Test accuracy:", float((y_pred == y_true).mean()))

# ---------------- temperature scaling (calibration) ----------------
val_probs, val_true = predict_all(val_ds)
val_logits = np.log(val_probs + 1e-12)  # softmax is shift-invariant, so this works


def nll(T):
    z = val_logits / T
    z = z - z.max(axis=1, keepdims=True)
    p = np.exp(z)
    p = p / p.sum(axis=1, keepdims=True)
    return -np.mean(np.log(p[np.arange(len(val_true)), val_true] + 1e-12))


T = float(minimize_scalar(nll, bounds=(0.5, 5.0), method="bounded").x)
print("Optimal temperature:", T)
with open(os.path.join(OUT_DIR, "temperature.json"), "w") as f:
    json.dump({"temperature": T}, f)

print("Saved model, class_names.json, temperature.json, report and confusion matrix to", OUT_DIR)