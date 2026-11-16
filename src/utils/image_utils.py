import cv2
import numpy as np


def resize_image(image, target_size):
    return cv2.resize(image, target_size)


def normalize_image(image):
    return image.astype(np.float32) / 255.0


def denormalize_image(image):
    return (image * 255).astype(np.uint8)


def add_margin(bbox, margin, frame_shape):
    x_min, y_min, x_max, y_max = bbox
    h, w = frame_shape[:2]

    x_min = max(0, x_min - margin)
    y_min = max(0, y_min - margin)
    x_max = min(w, x_max + margin)
    y_max = min(h, y_max + margin)

    return x_min, y_min, x_max, y_max


def crop_roi(image, bbox):
    x_min, y_min, x_max, y_max = map(int, bbox)
    return image[y_min:y_max, x_min:x_max]
