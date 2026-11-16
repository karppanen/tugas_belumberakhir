import cv2
from PySide6.QtWidgets import QWidget, QLabel, QVBoxLayout, QSizePolicy
from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QImage, QPixmap


class CameraWidget(QWidget):
    cameraError = Signal(str)

    def __init__(self, capture_instance=None, parent=None):
        super().__init__(parent)
        self.capture = capture_instance
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_frame)
        self._pixmap = None
        self.label_video = QLabel()
        self.label_video.setAlignment(Qt.AlignCenter)
        self.label_video.setMinimumSize(280, 210)
        self.label_video.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
        self.label_video.setStyleSheet("background: #0a121f; color: #91a5c0; border: 1px dashed #344a65; border-radius: 12px; font-size: 14px;")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.label_video)
        self.stop()

    def start(self, capture_instance=None):
        if capture_instance is not None:
            self.capture = capture_instance
        if self.capture is not None:
            self.timer.start(30)

    def stop(self):
        self.timer.stop()
        self.capture = None
        self._pixmap = None
        self.label_video.clear()
        self.label_video.setText("KAMERA BELUM AKTIF\n\nBuka kamera untuk melihat preview tangan")

    def update_frame(self):
        if self.capture is None:
            return
        try:
            frame = self.capture.read_frame()
            if frame is None:
                raise RuntimeError("Koneksi kamera terputus.")
            self.display_frame(self.capture.process_frame(frame))
        except Exception as exc:
            self.timer.stop()
            self.cameraError.emit(str(exc))

    def display_frame(self, frame):
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w, channels = rgb.shape
        qimg = QImage(rgb.data, w, h, channels * w, QImage.Format_RGB888).copy()
        self._pixmap = QPixmap.fromImage(qimg)
        self._rescale()

    def _rescale(self):
        if self._pixmap is not None:
            self.label_video.setPixmap(self._pixmap.scaled(self.label_video.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._rescale()

    def show_roi(self, roi):
        if roi is None or not roi.size:
            return None
        rgb = cv2.cvtColor(roi, cv2.COLOR_BGR2RGB)
        h, w, channels = rgb.shape
        return QPixmap.fromImage(QImage(rgb.data, w, h, channels * w, QImage.Format_RGB888).copy())
