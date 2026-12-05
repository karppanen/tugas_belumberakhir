import cv2
import hashlib
import time
from src.preprocessing.hand_detector import HandDetector
from src.preprocessing.roi_extractor import ROIExtractor
from src.utils.helpers import count_files_in_dir
from src.utils.logger import get_logger
from config.config import (
    ALL_PARTICIPANT_IDS, CAPTURE_MARGIN, CAPTURE_TARGET, DATASET_RAW_DIR,
    GESTURE_CLASSES, PARTICIPANT_IDS, participant_raw_dir, project_path,
)

logger = get_logger(__name__)


class DatasetCapture:
    def __init__(self, camera_index=0, target_per_class=CAPTURE_TARGET, participant_id="P01"):
        self.set_participant(participant_id)
        self.camera_index = camera_index
        self.target_per_class = target_per_class
        self.cap = None
        self.detector = HandDetector()
        self.roi_extractor = ROIExtractor(margin=CAPTURE_MARGIN)

        self.current_class = 0
        self.gesture_classes = GESTURE_CLASSES
        self.is_capturing = False
        self.is_paused = False
        self.last_capture_time = 0
        self.capture_interval = 0.04
        self.auto_mode = False
        self.saved_frame_hashes = set()

        self.frame = None
        self.roi = None
        self.bbox = None
        self.hand_detected = False

    def start_camera(self):
        self.cap = cv2.VideoCapture(self.camera_index)
        if not self.cap.isOpened():
            self.stop_camera()
            logger.error(f"Tidak dapat membuka kamera index {self.camera_index}")
            return False
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        self.cap.set(cv2.CAP_PROP_FPS, 30)
        logger.info(f"Kamera {self.camera_index} berhasil dibuka")
        return True

    def stop_camera(self):
        self.roi = None
        self.hand_detected = False
        self.frame = None
        if self.cap is not None:
            self.cap.release()
            self.cap = None
            logger.info("Kamera ditutup")

    def read_frame(self):
        if self.cap is None or not self.cap.isOpened():
            return None
        ret, frame = self.cap.read()
        if not ret:
            self.roi = None
            self.hand_detected = False
            return None
        return cv2.flip(frame, 1)

    def set_gesture_class(self, class_index):
        if not 0 <= class_index < len(self.gesture_classes):
            raise ValueError("Kelas gesture tidak valid")
        self.current_class = class_index
        self.roi = None
        self.hand_detected = False
        self._refresh_saved_frame_hashes()
        logger.info(f"Gesture class diubah ke: {self.gesture_classes[self.current_class]}")

    def set_gesture_by_name(self, name):
        if name in self.gesture_classes:
            self.current_class = self.gesture_classes.index(name)

    def process_frame(self, frame):
        self.frame = frame.copy()
        self.hand_detected = False
        self.roi = None
        self.bbox = None

        hand_results = self.detector.find_hands(frame)
        if hand_results.multi_hand_landmarks:
            self.hand_detected = True
            landmarks, points, shape = self.detector.get_landmarks(frame, hand_results)
            self.bbox = self.detector.get_bounding_box(landmarks, margin=CAPTURE_MARGIN, frame_shape=shape)
            self.detector.draw_bounding_box(frame, self.bbox, color=(0, 255, 0), thickness=2)

            self.roi = self.roi_extractor.extract(self.frame, self.bbox)

        return frame

    def capture_frame(self):
        if not self.hand_detected or self.roi is None:
            return False, "Tangan tidak terdeteksi"

        current_time = time.time()
        if current_time - self.last_capture_time < self.capture_interval:
            return False, "Tunggu sebentar..."

        class_name = self.gesture_classes[self.current_class]
        save_dir = project_path(participant_raw_dir(self.participant_id)) / self.participant_id / class_name
        save_dir.mkdir(parents=True, exist_ok=True)

        existing_count = self.get_current_class_count()
        if existing_count >= self.target_per_class:
            return False, f"Kelas {class_name} sudah penuh ({existing_count}/{self.target_per_class})"

        next_index = next(
            index for index in range(1, self.target_per_class + 1)
            if not (save_dir / f"{self.participant_id}_{class_name}_{index:02d}.jpg").exists()
        )
        filename = f"{self.participant_id}_{class_name}_{next_index:02d}.jpg"
        filepath = save_dir / filename

        if self.frame is None:
            return False, "Frame asli belum siap"
        ok, encoded = cv2.imencode(".jpg", self.frame)
        if not ok:
            return False, "Frame asli gagal dikodekan"
        frame_hash = hashlib.sha256(encoded.tobytes()).hexdigest()
        if frame_hash in self.saved_frame_hashes:
            return False, "Frame identik dilewati"
        if not cv2.imwrite(str(filepath), self.frame):
            return False, "Citra gagal disimpan ke disk"

        self.last_capture_time = current_time
        self.saved_frame_hashes.add(frame_hash)
        new_count = existing_count + 1
        logger.info(f"Disimpan: {filename} ({new_count}/{self.target_per_class})")

        return True, f"{self.participant_id} / {class_name} {new_count}/{self.target_per_class}"

    def get_class_counts(self):
        counts = {}
        for name in self.gesture_classes:
            counts[name] = sum(
                count_files_in_dir(project_path(DATASET_RAW_DIR) / participant / name)
                for participant in PARTICIPANT_IDS
            )
        return counts

    def get_current_class_count(self):
        class_name = self.gesture_classes[self.current_class]
        return self.participant_class_count(class_name)

    def participant_class_count(self, class_name):
        return count_files_in_dir(project_path(participant_raw_dir(self.participant_id)) / self.participant_id / class_name)

    def set_participant(self, participant_id):
        if participant_id not in ALL_PARTICIPANT_IDS:
            raise ValueError("Pilih ID partisipan P01 sampai P25")
        self.participant_id = participant_id
        self.roi = None
        self.hand_detected = False
        if hasattr(self, "current_class"):
            self._refresh_saved_frame_hashes()

    def _refresh_saved_frame_hashes(self):
        class_name = self.gesture_classes[self.current_class]
        folder = project_path(participant_raw_dir(self.participant_id)) / self.participant_id / class_name
        self.saved_frame_hashes = set()
        for path in folder.glob("*"):
            if path.suffix.lower() not in {".jpg", ".jpeg", ".png"}:
                continue
            image = cv2.imread(str(path))
            if image is None:
                continue
            ok, encoded = cv2.imencode(".jpg", image)
            if ok:
                self.saved_frame_hashes.add(hashlib.sha256(encoded.tobytes()).hexdigest())

    def close(self):
        self.stop_camera()
        self.detector.close()
