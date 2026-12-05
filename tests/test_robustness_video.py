import json

import cv2
import numpy as np
import pytest

from scripts import extract_robustness_frames
from src.dataset import robustness_video as video_store


def test_extract_video_keeps_original_and_enforces_class_limit(tmp_path, monkeypatch):
    monkeypatch.setattr(video_store, "ROOT", tmp_path)
    video = video_store.recording_path("P21", "open_palm")
    writer = cv2.VideoWriter(str(video), cv2.VideoWriter_fourcc(*"MJPG"), 30, (64, 48))
    assert writer.isOpened()
    for index in range(25):
        writer.write(np.full((48, 64, 3), index * 8, dtype=np.uint8))
    writer.release()
    sidecar = video_store.write_metadata(video, {
        "participant": "P21", "gesture": "open_palm", "distance_cm": 50,
        "tilt": "Tegak", "position": "Tengah", "target_frames": 5,
    })

    saved = video_store.extract_frames(sidecar)
    assert len(saved) == 5
    assert video.is_file()
    assert video_store.image_count("P21", "open_palm") == 5
    assert json.loads(sidecar.read_text(encoding="utf-8"))["sampled_frame_indices"] == [0, 6, 12, 18, 24]
    with pytest.raises(ValueError, match="sudah pernah"):
        video_store.extract_frames(sidecar)

    second_video = video_store.recording_path("P21", "open_palm")
    second_video.write_bytes(video.read_bytes())
    second_sidecar = video_store.write_metadata(second_video, {
        "participant": "P21", "gesture": "open_palm", "target_frames": 96,
    })
    with pytest.raises(ValueError, match="melebihi 100"):
        video_store.extract_frames(second_sidecar)


def test_extract_five_per_condition_3s_clips_reaches_100_and_uses_latest_retake(tmp_path, monkeypatch):
    monkeypatch.setattr(video_store, "ROOT", tmp_path)
    for condition in video_store.CONDITION_KEYS:
        takes = 2 if condition == "menyamping" else 1
        for take in range(takes):
            video = video_store.recording_path("P22", "fist", condition=condition)
            writer = cv2.VideoWriter(str(video), cv2.VideoWriter_fourcc(*"MJPG"), 30, (64, 48))
            assert writer.isOpened()
            for index in range(90):
                writer.write(np.full((48, 64, 3), (index + take * 10) % 255, dtype=np.uint8))
            writer.release()
            video_store.write_metadata(video, {
                "participant": "P22",
                "gesture": "fist",
                "condition": condition,
                "target_frames": 20,
                "sample_from": 0.35,
                "sample_end": 3.5,
                "frame_times_seconds": [index / 30 for index in range(90)],
            })

    assert extract_robustness_frames.main(["--participant", "P22", "--gesture", "fist"]) == 0
    assert video_store.image_count("P22", "fist") == 100
    for condition in video_store.CONDITION_KEYS:
        assert video_store.condition_image_count("P22", "fist", condition) == 20
