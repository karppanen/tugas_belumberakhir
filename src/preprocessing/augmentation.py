import cv2
import numpy as np


class ImageAugmentor:
    def __init__(self):
        pass

    def random_rotation(self, image, max_angle=15):
        h, w = image.shape[:2]
        angle = np.random.uniform(-max_angle, max_angle)
        M = cv2.getRotationMatrix2D((w / 2, h / 2), angle, 1.0)
        return cv2.warpAffine(image, M, (w, h), borderMode=cv2.BORDER_REFLECT)

    def random_zoom(self, image, zoom_range=(0.8, 1.2)):
        h, w = image.shape[:2]
        zoom = np.random.uniform(*zoom_range)
        new_h, new_w = int(h * zoom), int(w * zoom)
        resized = cv2.resize(image, (new_w, new_h))
        if zoom > 1:
            start_h = (new_h - h) // 2
            start_w = (new_w - w) // 2
            return resized[start_h:start_h + h, start_w:start_w + w]
        else:
            canvas = np.zeros_like(image)
            start_h = (h - new_h) // 2
            start_w = (w - new_w) // 2
            canvas[start_h:start_h + new_h, start_w:start_w + new_w] = resized
            return canvas

    def random_translation(self, image, max_shift=10):
        h, w = image.shape[:2]
        dx = np.random.randint(-max_shift, max_shift + 1)
        dy = np.random.randint(-max_shift, max_shift + 1)
        M = np.float32([[1, 0, dx], [0, 1, dy]])
        return cv2.warpAffine(image, M, (w, h), borderMode=cv2.BORDER_REFLECT)

    def random_brightness(self, image, factor_range=(0.7, 1.3)):
        factor = np.random.uniform(*factor_range)
        hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
        hsv = hsv.astype(np.float32)
        hsv[:, :, 2] = hsv[:, :, 2] * factor
        hsv[:, :, 2] = np.clip(hsv[:, :, 2], 0, 255)
        hsv = hsv.astype(np.uint8)
        return cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)

    def augment(self, image):
        if np.random.rand() < 0.5:
            image = self.random_rotation(image)
        if np.random.rand() < 0.5:
            image = self.random_zoom(image)
        if np.random.rand() < 0.5:
            image = self.random_translation(image)
        if np.random.rand() < 0.5:
            image = self.random_brightness(image)
        return image
