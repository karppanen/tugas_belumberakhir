"""Video and frame storage for the five external-test participants (P21-P25)."""

import json
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np

from config.config import GESTURE_CLASSES, ROBUSTNESS_PARTICIPANT_IDS, project_path


ROOT = project_path("datasets/robustness")
PARTICIPANTS = tuple(ROBUSTNESS_PARTICIPANT_IDS)
TARGET_PER_CLASS = 100
FRAMES_PER_CONDITION = 20

ROBUSTNESS_CONDITIONS = (
    ("sedang_tegak", "Sedang, tegak di tengah"),
    ("rotasi", "Sedang, miring kiri-kanan (±30°-35°)"),
    ("menyamping", "Sedang, agak menyamping (~25°)"),
    ("dekat", "Dekat, tegak di tengah"),
    ("jauh", "Jauh, tegak di tengah"),
)
CONDITION_KEYS = tuple(key for key, _ in ROBUSTNESS_CONDITIONS)
CONDITION_LABELS = dict(ROBUSTNESS_CONDITIONS)


def _check_selection(participant, gesture, condition=None):
    if participant not in PARTICIPANTS or gesture not in GESTURE_CLASSES:
        raise ValueError("Partisipan atau kelas gesture tidak valid")
    if condition is not None and condition not in CONDITION_KEYS:
        raise ValueError("Kondisi perekaman tidak valid")


def video_dir(participant, gesture):
    _check_selection(participant, gesture)
    return ROOT / "videos" / participant / gesture


def image_dir(participant, gesture):
    _check_selection(participant, gesture)
    return ROOT / "images" / participant / gesture


def image_count(participant, gesture):
    return sum(1 for path in image_dir(participant, gesture).glob("*.jpg"))


def condition_image_count(participant, gesture, condition):
    _check_selection(participant, gesture, condition)
    prefix = f"{participant}_{gesture}_{condition}_"
    return sum(1 for path in image_dir(participant, gesture).glob(f"{prefix}*.jpg"))


def recording_path(participant, gesture, condition=None):
    _check_selection(participant, gesture, condition)
    folder = video_dir(participant, gesture)
    folder.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    if condition:
        return folder / f"{participant}_{gesture}_{condition}_{stamp}.avi"
    return folder / f"{participant}_{gesture}_{stamp}.avi"


def write_metadata(path, details):
    sidecar = Path(path).with_suffix(".json")
    data = dict(details, video_file=Path(path).name)
    temporary = sidecar.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    temporary.replace(sidecar)
    return sidecar


def list_recordings(participant, gesture, condition=None):
    _check_selection(participant, gesture, condition)
    sidecars = sorted(video_dir(participant, gesture).glob("*.json"), reverse=True)
    if condition is None:
        return sidecars
    matched = []
    for sidecar in sidecars:
        try:
            data = json.loads(sidecar.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if data.get("condition") == condition:
            matched.append(sidecar)
    return matched


def _select_indices(frame_count, target, data):
    phase_labels = {}
    if data.get("phases"):
        times = data.get("frame_times_seconds", [])
        if len(times) != frame_count:
            raise ValueError("Jumlah timestamp tidak sesuai dengan frame video")
        selected = []
        for phase in data["phases"]:
            eligible = [
                index for index, seconds in enumerate(times)
                if phase["sample_from"] <= seconds < phase["end"]
            ]
            count = int(phase["target_frames"])
            if len(eligible) < count:
                raise ValueError(f"Frame pada kondisi '{phase['name']}' kurang dari {count}")
            chosen = np.linspace(0, len(eligible) - 1, count, dtype=int)
            for position in chosen:
                index = eligible[int(position)]
                selected.append(index)
                phase_labels[index] = phase["name"]
        if len(selected) != target or len(set(selected)) != target:
            raise ValueError("Rancangan jumlah frame per kondisi tidak sesuai")
        return sorted(selected), phase_labels

    if data.get("condition"):
        times = data.get("frame_times_seconds", [])
        sample_from = float(data.get("sample_from", 0.35))
        sample_end = float(data.get("sample_end", 3.5))
        if len(times) == frame_count:
            eligible = [
                index for index, seconds in enumerate(times)
                if sample_from <= seconds <= sample_end
            ]
            if len(eligible) >= target:
                chosen = np.linspace(0, len(eligible) - 1, target, dtype=int)
                selected = [eligible[int(pos)] for pos in chosen]
                return sorted(selected), {idx: data["condition"] for idx in selected}
        selected = np.linspace(0, frame_count - 1, target, dtype=int).tolist()
        return sorted(selected), {idx: data["condition"] for idx in selected}

    selected = np.linspace(0, frame_count - 1, target, dtype=int).tolist()
    return sorted(selected), phase_labels


def extract_frames(sidecar):
    """Sample frames from a recorded clip (per-condition 3s clip or legacy clip)."""
    sidecar = Path(sidecar)
    data = json.loads(sidecar.read_text(encoding="utf-8"))
    participant, gesture = data["participant"], data["gesture"]
    condition = data.get("condition")
    _check_selection(participant, gesture, condition)
    if sidecar.parent.resolve() != video_dir(participant, gesture).resolve():
        raise ValueError("Metadata berada di folder yang salah")
    if data.get("extracted_files"):
        raise ValueError("Video ini sudah pernah diekstrak")
    target = int(data["target_frames"])
    if not 1 <= target <= TARGET_PER_CLASS:
        raise ValueError("Jumlah foto yang diminta tidak valid")
    if condition and condition_image_count(participant, gesture, condition) + target > FRAMES_PER_CONDITION:
        raise ValueError(f"Kondisi '{condition}' sudah memiliki foto cukup ({FRAMES_PER_CONDITION} foto)")
    if image_count(participant, gesture) + target > TARGET_PER_CLASS:
        raise ValueError("Ekstraksi akan melebihi 100 foto untuk kelas ini")
    video_name = Path(data["video_file"])
    if video_name.name != data["video_file"] or video_name.suffix.lower() != ".avi":
        raise ValueError("Nama video pada metadata tidak valid")
    video = sidecar.parent / video_name
    if not video.is_file() or video.stem != sidecar.stem:
        raise FileNotFoundError("Video yang sesuai metadata tidak ditemukan")

    capture = cv2.VideoCapture(str(video))
    if not capture.isOpened():
        raise ValueError("Video tidak dapat dibuka")
    try:
        frame_count = 0
        while capture.read()[0]:
            frame_count += 1
        if frame_count < target:
            raise ValueError(f"Video berisi {frame_count} frame, kurang dari target {target}")
        selected_sorted, phase_labels = _select_indices(frame_count, target, data)
        indices = set(selected_sorted)

        capture.release()
        capture = cv2.VideoCapture(str(video))
        if not capture.isOpened():
            raise ValueError("Video gagal dibuka ulang untuk ekstraksi")
        folder = image_dir(participant, gesture)
        folder.mkdir(parents=True, exist_ok=True)

        if condition:
            planned = [
                folder / f"{participant}_{gesture}_{condition}_{seq:02d}.jpg"
                for seq in range(1, target + 1)
            ]
        else:
            planned = [folder / f"{video.stem}_f{index:06d}.jpg" for index in selected_sorted]

        if any(path.exists() for path in planned):
            raise FileExistsError("Sebagian foto untuk kondisi/video ini sudah ada; tidak ada berkas yang ditimpa")

        index_to_path = dict(zip(selected_sorted, planned))
        saved = []
        try:
            for index in range(frame_count):
                ok, frame = capture.read()
                if not ok:
                    raise ValueError("Video terputus saat ekstraksi")
                if index in indices:
                    path = index_to_path[index]
                    if not cv2.imwrite(str(path), frame):
                        raise OSError(f"Gagal menyimpan {path.name}")
                    saved.append(path)
            if len(saved) != target:
                raise ValueError("Jumlah foto hasil ekstraksi tidak sesuai target")
            data["extracted_files"] = [path.name for path in saved]
            data["sampled_frame_indices"] = selected_sorted
            if phase_labels:
                data["sampled_conditions"] = [phase_labels[index] for index in selected_sorted]
            write_metadata(video, data)
        except Exception:
            for path in saved:
                path.unlink(missing_ok=True)
            raise
        return saved
    finally:
        capture.release()
