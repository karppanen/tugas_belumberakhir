import math
import cv2
from config.config import CAMERA_INDEX, CONFIDENCE_THRESHOLD, STABLE_FRAMES, COMMAND_COOLDOWN, CAPTURE_MARGIN
from src.preprocessing.hand_detector import HandDetector
from src.preprocessing.roi_extractor import ROIExtractor
from src.preprocessing.image_processor import ImageProcessor
from src.inference.predictor import GesturePredictor
from src.inference.gesture_buffer import GestureBuffer
from src.inference.gesture_validator import GestureValidator
from src.control.command_mapper import load_command_map
from src.control.application_controller import ApplicationController
from src.utils.camera import open_camera


class RealtimeEngine:
    def __init__(self, camera_index=CAMERA_INDEX, controller=None):
        self.camera_index = camera_index
        self.cap = None
        self.detector = None
        self.processor = ImageProcessor()
        self.roi_extractor = ROIExtractor(margin=CAPTURE_MARGIN)
        self.predictor = GesturePredictor()
        self.gesture_buffer = GestureBuffer(buffer_size=STABLE_FRAMES)
        self.validator = GestureValidator(CONFIDENCE_THRESHOLD, STABLE_FRAMES)
        self.validator.set_cooldown(COMMAND_COOLDOWN)
        self.command_map = load_command_map()
        self.controller = controller if controller is not None else ApplicationController()
        self.is_running = False
        self.controller_enabled = False
        self.command_allowed = lambda: self.controller_enabled
        self.latched_gesture = None
        self.release_frames = 0

    def start(self):
        if self.is_running:
            return True
        self.cap = open_camera(self.camera_index)
        if not self.cap.isOpened():
            self.stop()
            return False
        self.detector = HandDetector()
        self.is_running = True
        return True

    def set_controller_enabled(self, enabled):
        enabled = bool(enabled and self.predictor.model is not None and self.is_running)
        if enabled != self.controller_enabled:
            self.gesture_buffer.clear()
            self.validator.reset()
            self.latched_gesture = None
            self.release_frames = 0
        self.controller_enabled = enabled

    def stop(self):
        self.is_running = False
        self.set_controller_enabled(False)
        self.gesture_buffer.clear()
        if self.cap is not None:
            self.cap.release()
            self.cap = None
        if self.detector is not None:
            self.detector.close()
            self.detector = None

    def process_frame(self):
        if not self.is_running or self.cap is None:
            return None
        ok, frame = self.cap.read()
        if not ok:
            self.gesture_buffer.clear()
            raise RuntimeError("Koneksi kamera terputus. Buka kembali kamera.")
        frame = cv2.flip(frame, 1)
        display = frame.copy()
        result = dict(frame=display, hand_detected=False, gesture=None, confidence=0.0,
                      is_valid=False, is_stable=False, command=None, status="Tangan tidak terdeteksi")
        hands = self.detector.find_hands(frame)
        if not hands.multi_hand_landmarks:
            self._release_gesture()
            return result
        result["hand_detected"] = True
        landmarks, _, shape = self.detector.get_landmarks(frame, hands)
        bbox = self.detector.get_bounding_box(landmarks, margin=CAPTURE_MARGIN, frame_shape=shape)
        roi = self.roi_extractor.extract(frame, bbox)
        self.detector.draw_bounding_box(display, bbox)
        self.detector.draw_landmarks(display, landmarks)
        if roi is None or self.predictor.model is None:
            self._release_gesture()
            result["status"] = "Model belum siap" if self.predictor.model is None else "ROI tidak valid"
            return result
        prediction = self.predictor.predict_single(self.processor.preprocess_for_model(roi))
        gesture, confidence = prediction["gesture"], prediction["confidence"]
        result.update(gesture=gesture, confidence=confidence)
        if not math.isfinite(confidence) or not CONFIDENCE_THRESHOLD <= confidence <= 1:
            self._release_gesture()
            result["status"] = "Confidence rendah"
            return result
        self.release_frames = 0
        self.gesture_buffer.add(gesture)
        recent = self.gesture_buffer.get_recent()
        result["is_stable"] = self.validator.is_stable(recent)
        result["status"] = "Gesture stabil" if result["is_stable"] else "Menstabilkan gesture"
        if self.controller_enabled and result["is_stable"] and gesture == self.latched_gesture:
            result["status"] = "Gesture sudah dipakai; lepaskan atau ganti gesture"
            return result
        if self.controller_enabled and self.command_allowed() and self.validator.validate(gesture, confidence, recent):
            command = self.command_map.get(gesture)
            if command is None:
                result["status"] = "Gesture belum dipetakan"
            elif self.controller.execute(command):
                self.validator.mark_executed()
                self.latched_gesture = gesture
                result.update(command=command, is_valid=True, status="Perintah dijalankan")
            else:
                self.set_controller_enabled(False)
                result.update(status="Perintah gagal; kendali dihentikan", controller_error=True)
        elif self.controller_enabled and result["is_stable"]:
            result["status"] = "Cooldown"
        return result

    def _release_gesture(self):
        self.gesture_buffer.clear()
        self.release_frames += 1
        if self.release_frames >= STABLE_FRAMES:
            self.latched_gesture = None
