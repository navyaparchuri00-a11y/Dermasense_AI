"""Prepare a stratified 70/15/15 train/val/test dataset from the 10 pure classes."""

import json
import shutil
import cv2
import matplotlib.pyplot as plt
from sklearn.model_selection import train_test_split

from preprocessing import (
    CURATED_DATASET_DIR,
    OUTPUTS_DIR,
    RANDOM_SEED,
    RAW_DATASET_DIR,
    SELECTED_CLASSES,
)


def is_valid_image(image_path) -> bool:
    img = cv2.imread(str(image_path))
    return img is not None and img.shape[0] > 0 and img.shape[1] > 0


def collect_valid_images() -> tuple[dict[str, list], list[str]]:
    if not RAW_DATASET_DIR.exists():
        raise FileNotFoundError(f"Raw dataset directory not found: {RAW_DATASET_DIR}")

    valid_by_class: dict[str, list] = {}
    corrupt_files: list[str] = []

    for class_name in SELECTED_CLASSES:
        class_dir = RAW_DATASET_DIR / class_name
        if not class_dir.is_dir():
            raise FileNotFoundError(f"Expected class folder missing: {class_dir}")

        valid_files = []
        for file_path in sorted(class_dir.glob("*.jpg")):
            if is_valid_image(file_path):
                valid_files.append(file_path)
            else:
                corrupt_files.append(str(file_path))

        valid_by_class[class_name] = valid_files

    return valid_by_class, corrupt_files


def create_stratified_splits(valid_by_class: dict[str, list]) -> dict[str, dict[str, list]]:
    splits: dict[str, dict[str, list]] = {"train": {}, "val": {}, "test": {}}

    for class_name, files in valid_by_class.items():
        train_files, temp_files = train_test_split(
            files, test_size=0.30, random_state=RANDOM_SEED, shuffle=True
        )
        val_files, test_files = train_test_split(
            temp_files, test_size=0.50, random_state=RANDOM_SEED, shuffle=True
        )
        splits["train"][class_name] = train_files
        splits["val"][class_name] = val_files
        splits["test"][class_name] = test_files

    return splits


def copy_splits_to_disk(splits: dict[str, dict[str, list]]) -> dict[str, dict[str, list[str]]]:
    if CURATED_DATASET_DIR.exists():
        shutil.rmtree(CURATED_DATASET_DIR)

    manifest: dict[str, dict[str, list[str]]] = {"train": {}, "val": {}, "test": {}}

    for split_name, class_map in splits.items():
        for class_name, files in class_map.items():
            dest_dir = CURATED_DATASET_DIR / split_name / class_name
            dest_dir.mkdir(parents=True, exist_ok=True)
            copied_names = []
            for src_path in files:
                shutil.copy2(src_path, dest_dir / src_path.name)
                copied_names.append(src_path.name)
            manifest[split_name][class_name] = copied_names

    manifest_path = OUTPUTS_DIR / "dataset_split_manifest.json"
    OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


def save_distribution_chart(splits: dict[str, dict[str, list]]) -> None:
    OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
    classes = SELECTED_CLASSES
    train_counts = [len(splits["train"][c]) for c in classes]
    val_counts = [len(splits["val"][c]) for c in classes]
    test_counts = [len(splits["test"][c]) for c in classes]

    fig, ax = plt.subplots(figsize=(12, 6))
    x = range(len(classes))
    ax.bar(x, train_counts, label="Train (70%)", color="#2a9d8f")
    ax.bar(x, val_counts, bottom=train_counts, label="Validation (15%)", color="#e9c46a")
    bottom_test = [t + v for t, v in zip(train_counts, val_counts)]
    ax.bar(x, test_counts, bottom=bottom_test, label="Test (15%)", color="#e76f51")

    ax.set_xticks(list(x))
    ax.set_xticklabels(classes, rotation=35, ha="right", fontsize=9)
    ax.set_ylabel("Number of Images")
    ax.set_title("DermaSense AI Curated Dataset Split (10 Pure Classes)")
    ax.legend()
    plt.tight_layout()
    plt.savefig(OUTPUTS_DIR / "class_distribution.png", dpi=150)
    plt.close(fig)


def main() -> None:
    print("Scanning raw dataset:", RAW_DATASET_DIR)
    valid_by_class, corrupt_files = collect_valid_images()
    print(f"Corrupt/unreadable files skipped: {len(corrupt_files)}")

    splits = create_stratified_splits(valid_by_class)
    copy_splits_to_disk(splits)
    save_distribution_chart(splits)

    print("\nPrepared curated dataset summary:")
    print(f"{'Class':<42} {'Train':>6} {'Val':>6} {'Test':>6} {'Total':>6}")
    print("-" * 70)
    totals = [0, 0, 0]
    for c in SELECTED_CLASSES:
        tr, va, te = len(splits["train"][c]), len(splits["val"][c]), len(splits["test"][c])
        totals[0] += tr
        totals[1] += va
        totals[2] += te
        print(f"{c:<42} {tr:>6} {va:>6} {te:>6} {tr + va + te:>6}")
    print("-" * 70)
    print(f"{'TOTAL':<42} {totals[0]:>6} {totals[1]:>6} {totals[2]:>6} {sum(totals):>6}")


if __name__ == "__main__":
    main()
