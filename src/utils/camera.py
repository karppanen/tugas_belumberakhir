import cv2
import numpy as np

_CAMERA_CACHE = None


def detect_cameras(force=False, max_indices=6):
    """Return only camera devices currently reported by Qt/OpenCV."""
    global _CAMERA_CACHE
    if _CAMERA_CACHE is not None and not force:
        return list(_CAMERA_CACHE)

    from PySide6.QtMultimedia import QMediaDevices
    devices = QMediaDevices.videoInputs()
    cameras = [(index, device.description()) for index, device in enumerate(devices)]
    if not cameras:
        previous_log_level = cv2.getLogLevel() if hasattr(cv2, "getLogLevel") else None
        if hasattr(cv2, "setLogLevel"):
            cv2.setLogLevel(0)
        try:
            for index in range(max_indices):
                capture = cv2.VideoCapture(index)
                try:
                    if capture.isOpened():
                        cameras.append((index, f"Kamera {index} (terdeteksi)"))
                finally:
                    capture.release()
        finally:
            if previous_log_level is not None:
                cv2.setLogLevel(previous_log_level)
    _CAMERA_CACHE = cameras
    return list(cameras)


def open_camera(index=0):
    cap = cv2.VideoCapture(index)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    cap.set(cv2.CAP_PROP_FPS, 30)
    return cap


def read_frame(cap):
    ret, frame = cap.read()
    if not ret:
        return None
    return cv2.flip(frame, 1)


def release_camera(cap):
    if cap is not None and cap.isOpened():
        cap.release()
        cap = None


def resize_frame(frame, width, height):
    return cv2.resize(frame, (width, height))


def frame_to_qpixmap(frame):
    import PySide6
    from PySide6.QtGui import QImage
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    h, w, ch = rgb.shape
    img = QImage(rgb.data, w, h, ch * w, QImage.Format_RGB888)
    return PySide6.QtGui.QPixmap.fromImage(img)
