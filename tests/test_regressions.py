"""Automated regressions; camera and media keys are mocked, never activated."""
import json
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import cv2
import numpy as np
import pytest

from config.config import GESTURE_CLASSES, STABLE_FRAMES
from src.preprocessing.hand_detector import HandDetector
from src.preprocessing.image_processor import ImageProcessor
from src.preprocessing.roi_extractor import ROIExtractor
from src.inference.gesture_validator import GestureValidator
from src.inference.realtime_engine import RealtimeEngine
from src.inference.predictor import GesturePredictor
from src.control.application_controller import ApplicationController
from src.dataset.capture_dataset import DatasetCapture
from src.dataset.split_dataset import DatasetSplitter


def test_rectangular_frame_coordinates_and_empty_roi():
    detector = HandDetector.__new__(HandDetector)
    landmarks = SimpleNamespace(landmark=[SimpleNamespace(x=.25, y=.25), SimpleNamespace(x=.75, y=.75)])
    frame = np.zeros((480, 640, 3), dtype=np.uint8)
    lm, _, shape = detector.get_landmarks(frame, SimpleNamespace(multi_hand_landmarks=[landmarks]))
    bbox = detector.get_bounding_box(lm, margin=0, frame_shape=shape)
    assert bbox == (160, 120, 480, 360)
    assert ROIExtractor().extract(frame, bbox).shape == (240, 320, 3)
    assert ROIExtractor().extract(frame, (700, 0, 800, 50)) is None


def test_model_input_is_rgb_float_in_mobilenet_range():
    bgr = np.full((40, 60, 3), (10, 80, 240), dtype=np.uint8)
    result = ImageProcessor().preprocess_for_model(bgr)
    assert result.shape == (1, 224, 224, 3)
    assert result.dtype == np.float32
    np.testing.assert_array_equal(result[0, 0, 0], [240, 80, 10])


def test_validation_requires_consecutive_frames_and_successful_execution():
    validator = GestureValidator(stable_frames=3)
    assert not validator.is_stable(['fist'])
    assert not validator.validate('fist', .99, ['fist', 'open_palm', 'fist'])
    assert not validator.validate('open_palm', .99, ['fist'] * 3)
    assert not validator.validate('fist', float('nan'), ['fist'] * 3)
    with patch('src.inference.gesture_validator.time.monotonic', return_value=10):
        assert validator.validate('fist', .99, ['fist'] * 3)
        assert validator.validate('fist', .99, ['fist'] * 3)
        validator.mark_executed()
        assert not validator.validate('fist', .99, ['fist'] * 3)
    with patch('src.inference.gesture_validator.time.monotonic', return_value=12):
        assert validator.validate('fist', .99, ['fist'] * 3)


@pytest.fixture
def engine():
    with patch('src.inference.realtime_engine.GesturePredictor') as predictor:
        predictor.return_value.model = object()
        predictor.return_value.predict_single.return_value = dict(gesture='thumb_up', confidence=.99)
        engine = RealtimeEngine()
    engine.cap = MagicMock()
    engine.cap.read.return_value = (True, np.zeros((480, 640, 3), np.uint8))
    engine.detector = MagicMock()
    engine.detector.find_hands.return_value = SimpleNamespace(multi_hand_landmarks=[object()])
    engine.detector.get_landmarks.return_value = (object(), [], (480, 640))
    engine.detector.get_bounding_box.return_value = (100, 100, 300, 300)
    engine.controller = MagicMock()
    engine.controller.execute.return_value = True
    engine.is_running = True
    return engine


def test_preview_never_executes_and_activation_requires_new_frames(engine):
    for _ in range(8):
        engine.process_frame()
    engine.controller.execute.assert_not_called()
    engine.set_controller_enabled(True)
    for _ in range(STABLE_FRAMES - 1):
        assert not engine.process_frame()['is_valid']
    assert engine.process_frame()['is_valid']
    engine.controller.execute.assert_called_once_with('volume_up')
    engine.process_frame()
    engine.controller.execute.assert_called_once()


@pytest.mark.parametrize('interruption', ['no_hand', 'low_confidence'])
def test_interrupted_gesture_does_not_reuse_stale_frames(engine, interruption):
    engine.set_controller_enabled(True)
    for _ in range(STABLE_FRAMES - 1):
        engine.process_frame()
    if interruption == 'no_hand':
        engine.detector.find_hands.return_value.multi_hand_landmarks = []
    else:
        engine.predictor.predict_single.return_value['confidence'] = .2
    engine.process_frame()
    engine.detector.find_hands.return_value.multi_hand_landmarks = [object()]
    engine.predictor.predict_single.return_value['confidence'] = .99
    engine.process_frame()
    engine.controller.execute.assert_not_called()


def test_failed_action_disables_controller_without_consuming_cooldown(engine):
    engine.controller.execute.return_value = False
    engine.set_controller_enabled(True)
    for _ in range(STABLE_FRAMES):
        result = engine.process_frame()
    assert result['controller_error']
    assert not result['is_valid']
    assert not engine.controller_enabled
    assert engine.validator.last_command_time is None


def test_camera_failure_and_stop_release_resources(engine):
    engine.cap.read.return_value = (False, None)
    with pytest.raises(RuntimeError, match='kamera'):
        engine.process_frame()
    cap, detector = engine.cap, engine.detector
    engine.stop()
    cap.release.assert_called_once()
    detector.close.assert_called_once()
    engine.stop()  # idempotent


def test_stop_requested_during_inference_blocks_action(engine):
    engine.set_controller_enabled(True)
    engine.command_allowed = lambda: False
    for _ in range(STABLE_FRAMES + 1):
        engine.process_frame()
    engine.controller.execute.assert_not_called()


def test_media_action_success_failure_and_unknown():
    controller = ApplicationController()
    with patch('src.control.application_controller.pyautogui.press') as press:
        assert controller.execute('volume_up')
        press.assert_called_once_with('volumeup')
        assert not controller.execute('invalid')
        press.side_effect = RuntimeError('simulated failure')
        assert not controller.execute('stop')


def test_capture_keeps_clean_original_frame_separate_from_overlay():
    with patch('src.dataset.capture_dataset.HandDetector') as detector_type:
        capture = DatasetCapture()
    detector = detector_type.return_value
    detector.find_hands.return_value.multi_hand_landmarks = [object()]
    detector.get_landmarks.return_value = (object(), [], (200, 300))
    detector.get_bounding_box.return_value = (50, 50, 150, 150)
    detector.draw_bounding_box.side_effect = lambda image, *a, **k: image.fill(255)
    display = capture.process_frame(np.zeros((200, 300, 3), np.uint8))
    assert display.max() == 255
    assert capture.frame.max() == 0
    assert capture.roi.max() == 0
    capture.stop_camera()
    assert capture.roi is None and not capture.hand_detected


def test_capture_reports_disk_failure(tmp_path):
    with patch('src.dataset.capture_dataset.HandDetector'), patch('src.dataset.capture_dataset.project_path', return_value=tmp_path):
        capture = DatasetCapture()
        capture.roi = np.zeros((20, 20, 3), np.uint8)
        capture.frame = np.zeros((120, 160, 3), np.uint8)
        capture.hand_detected = True
        with patch('src.dataset.capture_dataset.cv2.imwrite', return_value=False):
            ok, message = capture.capture_frame()
        assert not ok and 'disk' in message


def test_split_is_disjoint_and_refuses_existing_output(tmp_path):
    raw, target = tmp_path / 'raw', tmp_path / 'splits'
    for name in GESTURE_CLASSES:
        (raw / name).mkdir(parents=True)
        for index in range(20):
            (raw / name / f'{index}.jpg').write_bytes(bytes([index]))
    splitter = DatasetSplitter(raw, target)
    splitter.split()
    groups = [{p.relative_to(target / split) for p in (target / split).rglob('*.jpg')} for split in ['train', 'val', 'test']]
    assert [len(g) for g in groups] == [84, 18, 18]
    assert not groups[0] & groups[1] and not groups[0] & groups[2] and not groups[1] & groups[2]
    with pytest.raises(ValueError, match='sudah berisi'):
        splitter.split()


def test_keras_loader_matches_inference_input_and_label_order(tmp_path):
    from src.dataset.dataset_loader import create_data_generators, load_test_dataset
    for split in ['train', 'val', 'test']:
        for name in GESTURE_CLASSES:
            directory = tmp_path / split / name
            directory.mkdir(parents=True)
            cv2.imwrite(str(directory / 'sample.png'), np.full((224, 224, 3), (10, 80, 240), np.uint8))
    train, val, test = create_data_generators(*(tmp_path / s for s in ['train', 'val', 'test']), batch_size=6)
    assert train.class_indices == {name: i for i, name in enumerate(GESTURE_CLASSES)}
    images, labels = load_test_dataset(tmp_path / 'test')
    batch, categorical = test[0]
    np.testing.assert_array_equal(batch, images)
    np.testing.assert_array_equal(categorical.argmax(axis=1), labels)
    np.testing.assert_array_equal(images[0], ImageProcessor().preprocess_for_model(np.full((224, 224, 3), (10, 80, 240), np.uint8))[0])


def test_real_keras_serialization_and_label_metadata(tmp_path):
    import tensorflow as tf
    names = list(reversed(GESTURE_CLASSES))
    model = tf.keras.Sequential([
        tf.keras.layers.Input((224, 224, 3)), tf.keras.layers.GlobalAveragePooling2D(),
        tf.keras.layers.Dense(6, activation='softmax', kernel_initializer='zeros',
                              bias_initializer=tf.keras.initializers.Constant([10, 0, 0, 0, 0, 0])),
    ])
    path = tmp_path / 'sample.keras'
    model.save(path)
    path.with_name('class_names.json').write_text(json.dumps(names))
    predictor = GesturePredictor(path)
    assert predictor.model is not None
    assert predictor.predict_single(np.zeros((1, 224, 224, 3), np.float32))['gesture'] == names[0]
    path.with_name('class_names.json').write_text('["one"]')
    assert GesturePredictor(path).model is None


def test_mobilenet_fine_tune_updates_unfrozen_weights():
    import tensorflow as tf
    from src.training.build_model import build_model, unfreeze_top_layers
    model, base = build_model(input_shape=(32, 32, 3), weights=None)
    assert not base.trainable_weights
    unfreeze_top_layers(base, 20)
    assert base.trainable_weights
    assert all(not layer.trainable for layer in base.layers if isinstance(layer, tf.keras.layers.BatchNormalization))
    model.compile(optimizer=tf.keras.optimizers.Adam(1e-4), loss='categorical_crossentropy')
    previous = [w.numpy().copy() for w in base.trainable_weights]
    model.train_on_batch(np.random.default_rng(42).uniform(0, 255, (2, 32, 32, 3)).astype('float32'), np.eye(6)[[0, 1]])
    assert any(np.any(before != after.numpy()) for before, after in zip(previous, base.trainable_weights))


def test_evaluation_handles_missing_test_classes(tmp_path, monkeypatch):
    import src.evaluation.evaluate_model as module
    evaluator = module.EvaluateModel()
    evaluator.model = MagicMock()
    evaluator.model.predict.return_value = np.eye(6)[[0, 0]]
    monkeypatch.setattr(module, 'load_test_dataset', lambda *a, **kw: (np.zeros((2, 2, 2, 3)), np.array([0, 0]), ['P09_a.png', 'P09_b.png']))
    evaluator.output_dir = tmp_path
    results, report, cm = evaluator.evaluate('unused')
    assert cm.shape == (6, 6) and cm[0, 0] == 2
    assert results['accuracy'] == 1
    assert (tmp_path / 'confusion_matrix.png').is_file()
    assert json.loads((tmp_path / 'per_participant.json').read_text())['P09']['samples'] == 2
    assert (tmp_path / 'predictions.csv').read_text().count('P09') == 4


def test_empty_split_fails_before_creating_output(tmp_path):
    raw = tmp_path / 'raw'
    raw.mkdir()
    target = tmp_path / 'splits'
    with pytest.raises(ValueError, match='belum cukup'):
        DatasetSplitter(raw, target).split()
    assert not target.exists()


def test_project_paths_work_outside_repository(tmp_path, monkeypatch):
    from src.control.command_mapper import load_command_map
    from src.dataset.dataset_info import get_dataset_info
    monkeypatch.chdir(tmp_path)
    assert load_command_map()['thumb_up'] == 'volume_up'
    assert get_dataset_info()['total_classes'] == 6


def test_fine_tune_restores_better_transfer_weights_and_saves_history(tmp_path, monkeypatch):
    import src.training.train_model as module
    monkeypatch.setattr(module, 'project_path', lambda path: tmp_path / path)
    trainer = module.TrainModel(MagicMock(), MagicMock())
    trainer.model = MagicMock()
    trainer.base_model = MagicMock()
    trainer.model.evaluate.side_effect = [[.1, .95], [.2, .8]]
    trainer.model.get_weights.return_value = ['transfer weights']
    trainer.model.fit.return_value.history = {'accuracy': [.8], 'val_accuracy': [.8]}
    with patch.object(module, 'unfreeze_top_layers', return_value=trainer.base_model):
        trainer.fine_tune(epochs=1)
    trainer.model.set_weights.assert_called_once_with(['transfer weights'])
    trainer.model.compile.assert_called_once()
    assert json.loads((tmp_path / 'models/training_history.json').read_text())['val_accuracy'] == [.8]


def test_blank_frame_mediapipe_smoke():
    detector = HandDetector(static_mode=True)
    try:
        result = detector.find_hands(np.zeros((240, 320, 3), np.uint8))
        assert not result.multi_hand_landmarks
    finally:
        detector.close()


def test_held_gesture_never_repeats_after_cooldown_until_release(engine):
    engine.set_controller_enabled(True)
    engine.validator.set_cooldown(0)
    for _ in range(STABLE_FRAMES * 4):
        engine.process_frame()
    engine.controller.execute.assert_called_once()
    engine.detector.find_hands.return_value.multi_hand_landmarks = []
    for _ in range(STABLE_FRAMES):
        engine.process_frame()
    engine.detector.find_hands.return_value.multi_hand_landmarks = [object()]
    for _ in range(STABLE_FRAMES):
        engine.process_frame()
    assert engine.controller.execute.call_count == 2


def test_one_bad_frame_does_not_rearm_a_held_gesture(engine):
    engine.set_controller_enabled(True)
    engine.validator.set_cooldown(0)
    for _ in range(STABLE_FRAMES):
        engine.process_frame()
    engine.detector.find_hands.return_value.multi_hand_landmarks = []
    engine.process_frame()
    engine.detector.find_hands.return_value.multi_hand_landmarks = [object()]
    for _ in range(STABLE_FRAMES * 2):
        engine.process_frame()
    engine.controller.execute.assert_called_once()
