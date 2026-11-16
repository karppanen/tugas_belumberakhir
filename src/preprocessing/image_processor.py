import cv2
import numpy as np


class ImageProcessor:
    def __init__(self, target_size=(224, 224)):
        self.target_size = target_size

    def resize(self, image):
        return cv2.resize(image, self.target_size)

    def normalize(self, image):
        return image.astype(np.float32) / 255.0

    def preprocess_for_model(self, image):
        """OpenCV BGR -> RGB float32 [0, 255]; MobileNet normalizes internally."""
        image = self.resize(image)
        image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB).astype(np.float32)
        return np.expand_dims(image, axis=0)

    def apply_gaussian_blur(self, image, kernel_size=5):
        return cv2.GaussianBlur(image, (kernel_size, kernel_size), 0)

    def adjust_brightness(self, image, factor=1.2):
        hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
        hsv = hsv.astype(np.float32)
        hsv[:, :, 2] = hsv[:, :, 2] * factor
        hsv[:, :, 2] = np.clip(hsv[:, :, 2], 0, 255)
        hsv = hsv.astype(np.uint8)
        return cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)
