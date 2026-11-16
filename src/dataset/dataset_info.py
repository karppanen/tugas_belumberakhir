from pathlib import Path
from src.utils.helpers import count_files_in_dir, get_dataset_summary
from config.config import DATASET_RAW_DIR, GESTURE_CLASSES, project_path


def get_dataset_info(raw_dir=DATASET_RAW_DIR):
    summary = get_dataset_summary(raw_dir)

    total_images = sum(summary.values())
    total_classes = len(GESTURE_CLASSES)
    min_count = min(summary.values()) if summary else 0
    max_count = max(summary.values()) if summary else 0
    avg_count = total_images / total_classes if total_classes > 0 else 0

    per_class = {}
    for gesture in GESTURE_CLASSES:
        per_class[gesture] = {
            "count": summary.get(gesture, 0),
            "percentage": (summary.get(gesture, 0) / max(total_images, 1)) * 100,
        }

    return {
        "total_images": total_images,
        "total_classes": total_classes,
        "min_count": min_count,
        "max_count": max_count,
        "avg_count": avg_count,
        "per_class": per_class,
    }


def get_split_info(splits_dir="data/splits"):
    info = {}
    for split in ["train", "val", "test"]:
        split_path = project_path(splits_dir) / split
        if not split_path.exists():
            info[split] = {"total": 0, "per_class": {}}
            continue

        total = 0
        per_class = {}
        for gesture in GESTURE_CLASSES:
            count = count_files_in_dir(split_path / gesture)
            per_class[gesture] = count
            total += count

        info[split] = {"total": total, "per_class": per_class}

    return info
