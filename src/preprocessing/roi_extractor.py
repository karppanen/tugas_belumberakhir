import cv2
import numpy as np
from src.utils.image_utils import crop_roi, add_margin


class ROIExtractor:
    def __init__(self, margin=20):
        self.margin = margin

    def extract(self, frame, bbox):
        h, w = frame.shape[:2]
        x_min, y_min, x_max, y_max = map(int, bbox)
        x_min, x_max = max(0, x_min), min(w, x_max)
        y_min, y_max = max(0, y_min), min(h, y_max)
        if x_max <= x_min or y_max <= y_min:
            return None
        return frame[y_min:y_max, x_min:x_max].copy()

    def extract_with_margin(self, frame, bbox):
        bbox_with_margin = add_margin(bbox, self.margin, frame.shape)
        return self.extract(frame, bbox_with_margin), bbox_with_margin

    def square_crop(self, roi):
        h, w = roi.shape[:2]
        size = max(h, w)

        canvas = np.zeros((size, size, 3), dtype=np.uint8)

        y_offset = (size - h) // 2
        x_offset = (size - w) // 2

        canvas[y_offset:y_offset + h, x_offset:x_offset + w] = roi
        return canvas
