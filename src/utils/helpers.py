import time
from collections import Counter
from pathlib import Path
from config.config import GESTURE_CLASSES, PARTICIPANT_IDS, project_path


def get_timestamp():
    return time.strftime("%Y%m%d_%H%M%S")


def count_files_in_dir(directory):
    path = Path(directory)
    if not path.exists():
        return 0
    return len([f for f in path.iterdir() if f.is_file() and f.suffix.lower() in [".jpg", ".jpeg", ".png"]])


def get_dataset_summary(raw_dir):
    summary = {}
    path = project_path(raw_dir)
    for name in GESTURE_CLASSES:
        summary[name] = sum(count_files_in_dir(path / person / name) for person in PARTICIPANT_IDS)
    return summary


def most_common(lst):
    if not lst:
        return None
    return Counter(lst).most_common(1)[0][0]
