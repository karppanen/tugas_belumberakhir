"""Extract 100 JPGs per gesture (5 conditions x 20 frames) from recorded P21-P25 videos."""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from config.config import GESTURE_CLASSES
from src.dataset.robustness_video import (
    CONDITION_KEYS, FRAMES_PER_CONDITION, PARTICIPANTS,
    condition_image_count, extract_frames, image_count, list_recordings,
)


def pending_videos(participant, gesture, condition=None):
    """Return latest unextracted sidecars for per-condition clips (or legacy single clip)."""
    if image_count(participant, gesture) >= 100:
        return []

    conditions = [condition] if condition else list(CONDITION_KEYS)
    selected = []
    for cond in conditions:
        if condition_image_count(participant, gesture, cond) >= FRAMES_PER_CONDITION:
            continue
        clips = list_recordings(participant, gesture, condition=cond)
        for sidecar in clips:
            data = json.loads(sidecar.read_text(encoding="utf-8"))
            if not data.get("extracted_files"):
                selected.append(sidecar)
                break  # always take the latest recording for that condition

    if selected or condition is not None:
        return selected

    # Fallback for legacy single-clip (non-condition) recordings
    candidates = []
    for sidecar in list_recordings(participant, gesture):
        data = json.loads(sidecar.read_text(encoding="utf-8"))
        if not data.get("condition") and not data.get("extracted_files"):
            candidates.append(sidecar)
    if len(candidates) > 1:
        raise ValueError(f"{participant}/{gesture}: ada beberapa video lama. Pilih satu dengan --video PATH")
    return candidates


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--all", action="store_true", help="Ekstrak seluruh klip kondisi untuk P21-P25")
    parser.add_argument("--participant", choices=PARTICIPANTS)
    parser.add_argument("--gesture", choices=GESTURE_CLASSES)
    parser.add_argument("--condition", choices=CONDITION_KEYS, help="Opsional: ekstrak satu kondisi saja")
    parser.add_argument("--video", type=Path, help="Path video .avi atau metadata .json tertentu")
    args = parser.parse_args(argv)
    modes = int(args.all) + int(args.video is not None) + int(args.participant is not None or args.gesture is not None)
    if modes != 1 or (args.participant is None) != (args.gesture is None):
        parser.error("Pakai --all, --video PATH, atau --participant ID --gesture KELAS [--condition KONDISI]")

    if args.video:
        jobs = [args.video.with_suffix(".json")]
    elif args.all:
        jobs = [(participant, gesture, None) for participant in PARTICIPANTS for gesture in GESTURE_CLASSES]
    else:
        jobs = [(args.participant, args.gesture, args.condition)]

    errors = 0
    for job in jobs:
        try:
            sidecars = [job] if isinstance(job, Path) else pending_videos(*job)
            if not sidecars:
                if not isinstance(job, Path):
                    print(f"Lewati {job[0]}/{job[1]}: tidak ada video baru atau sudah lengkap")
                continue
            for sidecar in sidecars:
                saved = extract_frames(sidecar)
                print(f"{len(saved)} foto ({sidecar.stem}): {saved[0].parent}")
        except (OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
            errors += 1
            print(f"Gagal {job}: {exc}", file=sys.stderr)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
