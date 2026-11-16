import cv2
import numpy as np
from src.utils.logger import get_logger

logger = get_logger(__name__)


class HandDetector:
    def __init__(self, static_mode=False, max_hands=1, detection_confidence=0.5, tracking_confidence=0.5):
        import mediapipe as mp
        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            static_image_mode=static_mode,
            max_num_hands=max_hands,
            min_detection_confidence=detection_confidence,
            min_tracking_confidence=tracking_confidence,
        )
        self.mp_draw = mp.solutions.drawing_utils

    def find_hands(self, frame):
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.hands.process(rgb)
        return results

    def get_landmarks(self, frame, hand_results):
        if not hand_results.multi_hand_landmarks:
            return None

        h, w, _ = frame.shape
        landmarks = hand_results.multi_hand_landmarks[0]

        points = []
        for lm in landmarks.landmark:
            px, py = int(lm.x * w), int(lm.y * h)
            points.append((px, py))

        return landmarks, points, (h, w)

    def get_bounding_box(self, landmarks, margin=20, frame_shape=None):
        h, w = frame_shape[:2] if frame_shape else (480, 640)

        xs = [lm.x for lm in landmarks.landmark]
        ys = [lm.y for lm in landmarks.landmark]

        x_min = max(0, int(min(xs) * w) - margin)
        y_min = max(0, int(min(ys) * h) - margin)
        x_max = min(w, int(max(xs) * w) + margin)
        y_max = min(h, int(max(ys) * h) + margin)

        return (x_min, y_min, x_max, y_max)

    def draw_landmarks(self, frame, landmarks):
        self.mp_draw.draw_landmarks(
            frame, landmarks, self.mp_hands.HAND_CONNECTIONS
        )

    def draw_bounding_box(self, frame, bbox, color=(0, 255, 0), thickness=2):
        x_min, y_min, x_max, y_max = map(int, bbox)
        cv2.rectangle(frame, (x_min, y_min), (x_max, y_max), color, thickness)

    def close(self):
        self.hands.close()
