from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QGridLayout, QFrame, QComboBox
)
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFont
import cv2
from config.config import IMAGE_SIZE, CAPTURE_MARGIN
from src.preprocessing.hand_detector import HandDetector
from src.preprocessing.roi_extractor import ROIExtractor
from src.preprocessing.image_processor import ImageProcessor
from gui.widgets.camera_widget import CameraWidget
from gui.widgets.image_viewer import ImageViewer
from src.utils.camera import detect_cameras
import numpy as np


class PreprocessingPage(QWidget):
    def __init__(self):
        super().__init__()
        self.cap = None
        self.is_active = False
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._update_preview)
        self.detector = None
        self.roi_extractor = ROIExtractor(margin=CAPTURE_MARGIN)
        self.processor = ImageProcessor(target_size=IMAGE_SIZE)
        self._init_ui()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(20, 20, 20, 20)

        header = QLabel("Preprocessing")
        header.setFont(QFont("Segoe UI", 18, QFont.Bold))
        header.setStyleSheet("font-size: 28px; color: white; background: transparent; border: none; padding: 0;")
        main_layout.addWidget(header)

        desc = QLabel("Tampilkan proses preprocessing secara visual")
        desc.setFont(QFont("Segoe UI", 10))
        desc.setStyleSheet("color: #9eafc6; background: transparent; border: none; padding: 0;")
        main_layout.addWidget(desc)

        main_layout.addSpacing(10)

        grid = QGridLayout()
        grid.setSpacing(16)

        self.view_original = ImageViewer()

        self.view_detected = ImageViewer()

        self.view_roi = ImageViewer()

        self.view_final = ImageViewer()

        grid.addWidget(self._make_view_container("Original Frame", self.view_original), 0, 0)
        grid.addWidget(self._make_view_container("Hand Detection", self.view_detected), 0, 1)
        grid.addWidget(self._make_view_container("ROI / Crop", self.view_roi), 1, 0)
        grid.addWidget(self._make_view_container("Final Input (224x224)", self.view_final), 1, 1)

        main_layout.addLayout(grid, 1)

        controls = QHBoxLayout()
        self.btn_toggle = QPushButton("  Mulai Preview")
        self.btn_toggle.setFont(QFont("Segoe UI", 10))
        self.btn_toggle.setCursor(Qt.PointingHandCursor)
        self.btn_toggle.setStyleSheet(
            "QPushButton { background-color: #299e92; color: white; border: none; "
            "border-radius: 6px; padding: 10px 24px; font-weight: bold; }"
            "QPushButton:hover { border: 1px solid #7ab5b0; }"
        )
        self.btn_toggle.clicked.connect(self._on_toggle)
        controls.addWidget(self.btn_toggle)

        self.info_label = QLabel("Tekan 'Mulai Preview' untuk melihat alur preprocessing")
        self.info_label.setFont(QFont("Segoe UI", 9))
        self.info_label.setWordWrap(True)
        self.info_label.setStyleSheet("color: #9eafc6; background: transparent; border: none; padding: 0;")
        controls.addWidget(self.info_label)

        controls.addStretch()
        controls.addWidget(QLabel("Kamera:"))
        self.camera_combo = QComboBox()
        self.camera_combo.setMinimumWidth(190)
        self.camera_combo.setToolTip("Pilih kamera sebelum memulai preview")
        controls.addWidget(self.camera_combo)
        self.btn_refresh_cameras = QPushButton("Refresh")
        self.btn_refresh_cameras.setToolTip("Deteksi ulang kamera yang terhubung")
        self.btn_refresh_cameras.clicked.connect(lambda: self._refresh_camera_list(force=True))
        controls.addWidget(self.btn_refresh_cameras)
        self._refresh_camera_list()
        main_layout.addLayout(controls)

    def _make_view_container(self, title, viewer):
        group = QFrame()
        group.setObjectName("panel")
        layout = QVBoxLayout(group)
        layout.setContentsMargins(16, 14, 16, 16)
        layout.setSpacing(10)
        heading = QLabel(title)
        heading.setObjectName("section")
        heading.setWordWrap(True)
        layout.addWidget(heading)
        layout.addWidget(viewer, 1)
        return group

    def _on_toggle(self):
        if self.is_active:
            self._stop()
        else:
            self._start()

    def _start(self):
        camera_index = self.camera_combo.currentData()
        if camera_index is None:
            self.info_label.setText("Tidak ada kamera terdeteksi. Sambungkan kamera lalu tekan Refresh.")
            return
        self.cap = cv2.VideoCapture(camera_index)
        if not self.cap.isOpened():
            self.cap.release()
            self.cap = None
            self.info_label.setText("Gagal membuka kamera!")
            return

        if self.detector is None:
            self.detector = HandDetector()
        self.is_active = True
        self.btn_toggle.setText("  Stop Preview")
        self.camera_combo.setEnabled(False)
        self.btn_refresh_cameras.setEnabled(False)
        self.info_label.setText(f"Preview Kamera {camera_index} aktif - Proses preprocessing ditampilkan")
        self.timer.start(30)

    def _stop(self):
        self.timer.stop()
        if self.cap:
            self.cap.release()
            self.cap = None
        self.is_active = False
        self.btn_toggle.setText("  Mulai Preview")
        self.camera_combo.setEnabled(True)
        self.btn_refresh_cameras.setEnabled(True)
        self.info_label.setText("Tekan 'Mulai Preview' untuk melihat alur preprocessing")

        for v in [self.view_original, self.view_detected, self.view_roi, self.view_final]:
            v.setText("Tidak ada citra")

    def _refresh_camera_list(self, force=False):
        previous = self.camera_combo.currentData()
        cameras = detect_cameras(force=force)
        self.camera_combo.clear()
        for index, description in cameras:
            self.camera_combo.addItem(description.strip() or f"Kamera {index}", index)
        if not cameras:
            self.camera_combo.addItem("Tidak ada kamera terdeteksi", None)
        elif previous is not None:
            matched = self.camera_combo.findData(previous)
            if matched >= 0:
                self.camera_combo.setCurrentIndex(matched)
        self.btn_toggle.setEnabled(bool(cameras))

    def _update_preview(self):
        if not self.cap or not self.is_active:
            return

        ret, frame = self.cap.read()
        if not ret:
            self._stop()
            self.info_label.setText("Koneksi kamera terputus.")
            return

        frame = cv2.flip(frame, 1)
        original = frame.copy()

        hand_results = self.detector.find_hands(frame)
        detected = frame.copy()
        roi_crop = None

        if hand_results.multi_hand_landmarks:
            lm, pts, shape = self.detector.get_landmarks(frame, hand_results)
            bbox = self.detector.get_bounding_box(lm, margin=CAPTURE_MARGIN, frame_shape=shape)
            self.detector.draw_bounding_box(detected, bbox, color=(0, 255, 0), thickness=2)
            self.detector.draw_landmarks(detected, lm)

            roi_crop, _ = (self.roi_extractor.extract(frame, bbox), bbox)

        self._display_image(self.view_original, original)
        self._display_image(self.view_detected, detected)

        if roi_crop is not None:
            self._display_image(self.view_roi, roi_crop)
            tensor = self.processor.preprocess_for_model(roi_crop)
            final = cv2.cvtColor(tensor[0].astype(np.uint8), cv2.COLOR_RGB2BGR)
            self.info_label.setText("Input CNN: RGB float32 [0, 255]; normalisasi di dalam MobileNetV3.")
            self._display_image(self.view_final, final)
        else:
            placeholder = np.zeros((IMAGE_SIZE[1], IMAGE_SIZE[0], 3), dtype=np.uint8)
            cv2.putText(
                placeholder, "ROI Tidak Ditemukan",
                (30, IMAGE_SIZE[1] // 2), cv2.FONT_HERSHEY_SIMPLEX,
                0.7, (100, 100, 100), 2
            )
            self._display_image(self.view_roi, placeholder)
            self._display_image(self.view_final, placeholder)

    def _display_image(self, viewer, frame):
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        from PySide6.QtGui import QImage, QPixmap
        h, w, ch = rgb.shape
        qimg = QImage(rgb.data, w, h, ch * w, QImage.Format_RGB888)
        pixmap = QPixmap.fromImage(qimg)
        viewer.setPixmap(
            pixmap.scaled(viewer.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation)
        )

    def shutdown(self):
        self._stop()
        if self.detector is not None:
            self.detector.close()
            self.detector = None

    def closeEvent(self, event):
        self.shutdown()
        super().closeEvent(event)
