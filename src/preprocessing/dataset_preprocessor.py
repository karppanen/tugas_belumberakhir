import cv2

from config.config import CAPTURE_MARGIN, IMAGE_SIZE
from src.preprocessing.hand_detector import HandDetector
from src.preprocessing.roi_extractor import ROIExtractor


class DatasetImagePreprocessor:
    """Convert an original acquisition frame into the CNN ROI input."""

    def __init__(self):
        self.detector = HandDetector(static_mode=True)
        self.roi_extractor = ROIExtractor(margin=CAPTURE_MARGIN)

    def process(self, path):
        image = cv2.imread(str(path))
        if image is None:
            raise ValueError(f"Citra tidak dapat dibaca: {path}")
        results = self.detector.find_hands(image)
        if not results.multi_hand_landmarks:
            raise ValueError(f"Tangan tidak terdeteksi saat preprocessing: {path}")
        landmarks, _, shape = self.detector.get_landmarks(image, results)
        bbox = self.detector.get_bounding_box(
            landmarks, margin=CAPTURE_MARGIN, frame_shape=shape
        )
        roi = self.roi_extractor.extract(image, bbox)
        if roi is None or not roi.size:
            raise ValueError(f"ROI tidak valid saat preprocessing: {path}")
        final = cv2.resize(roi, IMAGE_SIZE, interpolation=cv2.INTER_AREA)
        return final, tuple(map(int, bbox)), (image.shape[1], image.shape[0])

    def close(self):
        self.detector.close()
