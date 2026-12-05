from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QGridLayout, QComboBox, QGroupBox, QFrame, QScrollArea, QProgressBar
)
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFont, QPixmap
from config.config import (
    ALL_PARTICIPANT_IDS, AUTO_CAPTURE_INTERVAL_MS, CAPTURE_TARGET, DATASET_RAW_DIR, DATASET_ROBUSTNESS_DIR,
    GESTURE_CLASSES, PARTICIPANT_IDS, ROBUSTNESS_PARTICIPANT_IDS, participant_raw_dir, project_path,
)
from src.dataset.capture_dataset import DatasetCapture
from src.dataset.dataset_info import get_dataset_info
from gui.widgets.camera_widget import CameraWidget
from src.utils.camera import detect_cameras


class DatasetPage(QWidget):
    def __init__(self):
        super().__init__()
        self.capture = None
        self.is_camera_active = False
        self.auto_capture_timer = QTimer(self)
        self.auto_capture_timer.timeout.connect(self._auto_capture_tick)

        self._init_ui()

    def _init_ui(self):
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(20)

        left_panel = self._build_left_panel()
        right_panel = self._build_right_panel()

        main_layout.addWidget(left_panel, 3)
        main_layout.addWidget(right_panel, 2)

    def _build_left_panel(self):
        panel = QWidget()
        panel.setObjectName("panel")
        panel.setAttribute(Qt.WA_StyledBackground, True)
        panel.setStyleSheet(
            "QWidget#panel { background-color: #132137; border-radius: 12px; "
            "border: 1px solid #263952; }"
        )
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(16, 16, 16, 16)

        title = QLabel("Pengambilan Dataset")
        title.setFont(QFont("Segoe UI", 14, QFont.Bold))
        title.setStyleSheet("color: white; background: transparent; border: none; padding: 0;")
        layout.addWidget(title)

        self.camera_widget = CameraWidget()
        self.camera_widget.cameraError.connect(self._camera_error)
        layout.addWidget(self.camera_widget, 1)

        controls = QWidget()
        ctrl_layout = QVBoxLayout(controls)
        ctrl_layout.setContentsMargins(0, 12, 0, 0)
        ctrl_layout.setSpacing(8)

        participant_row = QHBoxLayout()
        participant_row.addWidget(QLabel("Partisipan:"))
        self.participant_combo = QComboBox()
        self.participant_combo.addItems(ALL_PARTICIPANT_IDS)
        self.participant_combo.currentTextChanged.connect(self._on_participant_changed)
        participant_row.addWidget(self.participant_combo)
        participant_row.addStretch()
        participant_row.addWidget(QLabel(f"Target {CAPTURE_TARGET} citra / kelas"))
        ctrl_layout.addLayout(participant_row)

        row1 = QHBoxLayout()
        row1.addWidget(QLabel("Kamera:"))
        self.camera_combo = QComboBox()
        self.camera_combo.setToolTip("Daftar kamera yang terdeteksi oleh Windows")
        row1.addWidget(self.camera_combo)
        self.btn_refresh_cameras = QPushButton("Refresh")
        self.btn_refresh_cameras.setToolTip("Deteksi ulang kamera yang terhubung")
        self.btn_refresh_cameras.clicked.connect(lambda: self._refresh_camera_list(force=True))
        row1.addWidget(self.btn_refresh_cameras)
        row1.addStretch()
        ctrl_layout.addLayout(row1)

        row1 = QHBoxLayout()
        row1.addWidget(QLabel("Gesture:"))
        self.gesture_combo = QComboBox()
        self.gesture_combo.addItems(GESTURE_CLASSES)
        self.gesture_combo.setStyleSheet(
            "background-color: #192c43; color: white; border: 1px solid #5a789b; "
            "border-radius: 6px; padding: 6px 12px;"
        )
        self.gesture_combo.currentIndexChanged.connect(self._on_gesture_changed)
        row1.addWidget(self.gesture_combo)
        row1.addStretch()
        ctrl_layout.addLayout(row1)

        row2 = QHBoxLayout()
        self.btn_start_camera = QPushButton("  Buka Kamera")
        self.btn_start_camera.setObjectName("primary")
        self.btn_start_camera.setFont(QFont("Segoe UI", 10))
        self.btn_start_camera.setCursor(Qt.PointingHandCursor)
        self.btn_start_camera.clicked.connect(self._on_start_camera)
        row2.addWidget(self.btn_start_camera)

        self.btn_capture = QPushButton("  Ambil Citra")
        self.btn_capture.setFont(QFont("Segoe UI", 10))
        self.btn_capture.setCursor(Qt.PointingHandCursor)
        self.btn_capture.clicked.connect(self._on_capture)
        self.btn_capture.setEnabled(False)
        row2.addWidget(self.btn_capture)

        self.btn_auto = QPushButton("  Auto Capture")
        self.btn_auto.setFont(QFont("Segoe UI", 10))
        self.btn_auto.setCursor(Qt.PointingHandCursor)
        self.btn_auto.clicked.connect(self._on_auto_capture)
        self.btn_auto.setEnabled(False)
        row2.addWidget(self.btn_auto)

        ctrl_layout.addLayout(row2)
        self._refresh_camera_list()

        self.status_label = QLabel("Kamera belum aktif. Tekan 'Buka Kamera' untuk memulai.")
        self.status_label.setFont(QFont("Segoe UI", 9))
        self.status_label.setStyleSheet(
            "color: #9eafc6; background: #0c1422; border-radius: 6px; padding: 6px;"
        )
        self.status_label.setWordWrap(True)
        ctrl_layout.addWidget(self.status_label)

        self.capture_info_label = QLabel("")
        self.capture_info_label.setFont(QFont("Segoe UI", 11))
        self.capture_info_label.setWordWrap(True)
        self.capture_info_label.setStyleSheet(
            "color: #65dcc4; background: transparent; border: none; padding: 0; font-weight: bold;"
        )
        ctrl_layout.addWidget(self.capture_info_label)

        layout.addWidget(controls)
        return panel

    def _build_right_panel(self):
        panel = QWidget()
        panel.setObjectName("panel")
        panel.setAttribute(Qt.WA_StyledBackground, True)
        panel.setStyleSheet(
            "QWidget#panel { background-color: #132137; border-radius: 12px; "
            "border: 1px solid #263952; }"
        )
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(16, 16, 16, 16)

        title = QLabel("Statistik Dataset")
        title.setFont(QFont("Segoe UI", 14, QFont.Bold))
        title.setStyleSheet("color: white; background: transparent; border: none; padding: 0;")
        layout.addWidget(title)

        self.stats_scroll = QScrollArea()
        self.stats_scroll.setWidgetResizable(True)
        self.stats_scroll.setStyleSheet(
            "background: transparent; border: none; padding: 0; border: none;"
        )
        self.stats_widget = QWidget()
        self.stats_layout = QVBoxLayout(self.stats_widget)
        self.stats_layout.setSpacing(6)
        self.stats_scroll.setWidget(self.stats_widget)
        layout.addWidget(self.stats_scroll, 1)

        self._refresh_stats()

        refresh_btn = QPushButton("  Refresh Statistik")
        refresh_btn.setFont(QFont("Segoe UI", 10))
        refresh_btn.setCursor(Qt.PointingHandCursor)
        refresh_btn.clicked.connect(self._refresh_stats)
        layout.addWidget(refresh_btn)

        return panel

    def _on_gesture_changed(self, index):
        self.auto_capture_timer.stop()
        self._set_auto_button_active(False)
        if self.capture:
            self.capture.set_gesture_class(index)
        self._update_capture_info()
        self._refresh_stats()

    def _on_participant_changed(self, participant_id):
        self.auto_capture_timer.stop()
        self._set_auto_button_active(False)
        if self.capture:
            self.capture.set_participant(participant_id)
        self._update_capture_info()
        self._refresh_stats()

    def _on_start_camera(self):
        if self.is_camera_active:
            self._stop_camera()
        else:
            self._start_camera()

    def _start_camera(self):
        camera_index = self.camera_combo.currentData()
        if camera_index is None:
            self.status_label.setText("Tidak ada kamera terdeteksi. Sambungkan kamera lalu tekan Refresh.")
            return
        if self.capture is None or self.capture.camera_index != camera_index:
            if self.capture is not None:
                self.capture.close()
            self.capture = DatasetCapture(camera_index=camera_index)
        self.capture.set_participant(self.participant_combo.currentText())
        self.capture.set_gesture_class(self.gesture_combo.currentIndex())

        if self.capture.start_camera():
            self.is_camera_active = True
            self.camera_widget.start(self.capture)
            self.btn_capture.setEnabled(True)
            self.btn_auto.setEnabled(True)
            self.btn_start_camera.setText("  Tutup Kamera")
            self.camera_combo.setEnabled(False)
            self.btn_refresh_cameras.setEnabled(False)
            self.status_label.setText(f"Kamera {camera_index} aktif. Arahkan tangan ke kamera.")
            self.status_label.setStyleSheet(
                "color: #65dcc4; background: #0a1a0a; border-radius: 6px; padding: 6px;"
            )
            self.gesture_combo.setCurrentIndex(self.capture.current_class)
            self._update_capture_info()
        else:
            self.camera_combo.setEnabled(True)
            self.btn_refresh_cameras.setEnabled(True)
            self.status_label.setText(
                f"Gagal membuka Kamera {camera_index}. Coba indeks lain atau periksa koneksi kamera external."
            )
            self.status_label.setStyleSheet(
                "color: #ff4444; background: #1a0a0a; border-radius: 6px; padding: 6px;"
            )

    def _stop_camera(self):
        self.auto_capture_timer.stop()
        self._set_auto_button_active(False)
        if self.capture:
            self.capture.stop_camera()
            self.camera_widget.stop()
        self.is_camera_active = False
        self.btn_capture.setEnabled(False)
        self.btn_auto.setEnabled(False)
        self.btn_start_camera.setText("  Buka Kamera")
        self.camera_combo.setEnabled(True)
        self.btn_refresh_cameras.setEnabled(True)
        self.status_label.setText(
            "Kamera ditutup. Tekan 'Buka Kamera' untuk memulai."
        )
        self.status_label.setStyleSheet(
            "color: #9eafc6; background: #0c1422; border-radius: 6px; padding: 6px;"
        )
        self.capture_info_label.setText("")

    def _on_capture(self):
        if self.capture is None:
            return

        success, msg = self.capture.capture_frame()
        if success:
            self.status_label.setText(f"Berhasil: {msg}")
            self.status_label.setStyleSheet(
                "color: #65dcc4; background: #0a1a0a; border-radius: 6px; padding: 6px;"
            )
            self._update_capture_info()
            self._refresh_stats()
        else:
            self.status_label.setText(f"Gagal: {msg}")
            self.status_label.setStyleSheet(
                "color: #ffaa00; background: #1a1a0a; border-radius: 6px; padding: 6px;"
            )

    @classmethod
    def _detected_cameras(cls, force=False):
        return detect_cameras(force=force)

    def _refresh_camera_list(self, force=False):
        previous = self.camera_combo.currentData()
        self.camera_combo.clear()
        cameras = self._detected_cameras(force=force)
        for index, description in cameras:
            label = description.strip() or f"Kamera {index}"
            self.camera_combo.addItem(label, index)
        if not cameras:
            self.camera_combo.addItem("Tidak ada kamera terdeteksi", None)
        elif previous is not None:
            matched = self.camera_combo.findData(previous)
            if matched >= 0:
                self.camera_combo.setCurrentIndex(matched)
        self.btn_start_camera.setEnabled(bool(cameras))

    def _on_auto_capture(self):
        if self.auto_capture_timer.isActive():
            self.auto_capture_timer.stop()
            self._set_auto_button_active(False)
            self._refresh_stats()
            self.status_label.setText("Auto capture dihentikan.")
        else:
            self.auto_capture_timer.start(AUTO_CAPTURE_INTERVAL_MS)
            self._set_auto_button_active(True)
            rate = 1000 / AUTO_CAPTURE_INTERVAL_MS
            self.status_label.setText(
                f"Auto capture aktif (maks. {rate:g} citra/detik). Gerakkan posisi tangan perlahan."
            )

    def _set_auto_button_active(self, active):
        self.btn_auto.setText("  Stop Auto" if active else "  Auto Capture")
        self.btn_auto.setObjectName("danger" if active else "")
        self.btn_auto.style().unpolish(self.btn_auto)
        self.btn_auto.style().polish(self.btn_auto)

    def _auto_capture_tick(self):
        if self.capture and self.is_camera_active:
            if self.capture.get_current_class_count() >= CAPTURE_TARGET:
                self._on_auto_capture()
                return
            success, msg = self.capture.capture_frame()
            if success:
                self._update_capture_info()
                class_count = self.capture.get_current_class_count()
                if class_count >= CAPTURE_TARGET or class_count % 10 == 0:
                    self._refresh_stats()
                class_count = self.capture.get_current_class_count()
                if class_count >= CAPTURE_TARGET:
                    self._on_auto_capture()

    def _update_capture_info(self):
        if self.capture is None:
            self.capture_info_label.setText("")
            return

        gesture_name = GESTURE_CLASSES[self.capture.current_class]
        count = self.capture.get_current_class_count()
        self.capture_info_label.setText(
            f"{self.participant_combo.currentText()} / {gesture_name}: {count} / {CAPTURE_TARGET}\n"
            f"Lokasi: {participant_raw_dir(self.participant_combo.currentText())}/{self.participant_combo.currentText()}/{gesture_name}"
        )

    def _refresh_stats(self):
        while self.stats_layout.count():
            child = self.stats_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()

        info = get_dataset_info()
        participant = self.participant_combo.currentText()
        participant_root = project_path(participant_raw_dir(participant)) / participant
        is_robustness = participant in ROBUSTNESS_PARTICIPANT_IDS
        if is_robustness:
            rob_root = project_path(DATASET_ROBUSTNESS_DIR)
            total_images = sum(1 for person in ROBUSTNESS_PARTICIPANT_IDS for gesture in GESTURE_CLASSES for p in (rob_root / person / gesture).glob("*") if p.is_file() and p.suffix.lower() in {".jpg", ".jpeg", ".png"})
            dataset_target = CAPTURE_TARGET * len(ROBUSTNESS_PARTICIPANT_IDS) * len(GESTURE_CLASSES)
            total_text = f"Total Citra Robustness (P21-P25): {total_images} / {dataset_target}"
            group_tag = "Robustness"
        else:
            dataset_target = CAPTURE_TARGET * len(PARTICIPANT_IDS) * len(GESTURE_CLASSES)
            total_text = f"Total Citra Utama (P01-P20): {info['total_images']} / {dataset_target}"
            group_tag = "Utama"

        total_label = QLabel(total_text)
        total_label.setWordWrap(True)
        total_label.setFont(QFont("Segoe UI", 11, QFont.Bold))
        total_label.setStyleSheet("color: #55d7c0; background: transparent; border: none; padding: 0;")
        self.stats_layout.addWidget(total_label)

        self.stats_layout.addSpacing(10)

        class_label = QLabel(f"Kelas gesture - Partisipan {participant} ({group_tag})")
        class_label.setWordWrap(True)
        class_label.setFont(QFont("Segoe UI", 10, QFont.Bold))
        class_label.setStyleSheet("color: #dbe6f5; background: transparent; border: none; padding: 0;")
        self.stats_layout.addWidget(class_label)

        for gesture in GESTURE_CLASSES:
            count = sum(1 for path in (participant_root / gesture).glob("*")
                        if path.is_file() and path.suffix.lower() in {".jpg", ".jpeg", ".png"})

            row = QWidget()
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(0, 2, 0, 2)

            name_label = QLabel(gesture.replace("_", " ").title())
            name_label.setFont(QFont("Segoe UI", 10))
            name_label.setStyleSheet("color: white; background: transparent; border: none; padding: 0; min-width: 100px;")
            row_layout.addWidget(name_label)

            bar = QProgressBar()
            bar.setRange(0, CAPTURE_TARGET)
            bar.setValue(min(count, CAPTURE_TARGET))
            bar.setTextVisible(False)
            bar.setFixedHeight(8)
            bar.setMinimumWidth(20)
            bar.setStyleSheet(
                "QProgressBar { background: #314964; border: none; border-radius: 4px; }"
                "QProgressBar::chunk { background: #65dcc4; border-radius: 4px; }"
            )
            row_layout.addWidget(bar, 1)

            count_label = QLabel(f"{count}")
            count_label.setFont(QFont("Segoe UI", 10))
            count_label.setStyleSheet("color: #9eafc6; background: transparent; border: none; padding: 0;")
            count_label.setFixedWidth(34)
            count_label.setAlignment(Qt.AlignRight)
            row_layout.addWidget(count_label)

            self.stats_layout.addWidget(row)

        self.stats_layout.addSpacing(20)
        selected = self.gesture_combo.currentText()
        participant_total = sum(1 for gesture in GESTURE_CLASSES
                                for p in (participant_root / gesture).glob("*")
                                if p.is_file() and p.suffix.lower() in {".jpg", ".jpeg", ".png"})
        progress = QLabel(f"Partisipan {participant}: {participant_total} / {CAPTURE_TARGET * len(GESTURE_CLASSES)} citra")
        progress.setWordWrap(True)
        progress.setObjectName("subtitle")
        self.stats_layout.addWidget(progress)
        samples_title = QLabel(f"Contoh {participant}: " + selected.replace("_", " ").title())
        samples_title.setWordWrap(True)
        samples_title.setObjectName("subtitle")
        self.stats_layout.addWidget(samples_title)
        samples = sorted(p for p in (participant_root / selected).glob("*")
                         if p.suffix.lower() in {".jpg", ".jpeg", ".png"})[:3]
        if samples:
            previews = QWidget()
            previews.setStyleSheet("background: transparent; border: none;")
            row = QHBoxLayout(previews)
            row.setContentsMargins(0, 0, 0, 0)
            for path in samples:
                label = QLabel()
                label.setFixedSize(72, 72)
                label.setAlignment(Qt.AlignCenter)
                label.setPixmap(QPixmap(str(path)).scaled(72, 72, Qt.KeepAspectRatio, Qt.SmoothTransformation))
                row.addWidget(label)
            row.addStretch()
            self.stats_layout.addWidget(previews)
        else:
            empty = QLabel("Belum ada citra untuk gesture ini.")
            empty.setWordWrap(True)
            empty.setObjectName("subtitle")
            self.stats_layout.addWidget(empty)
        self.stats_layout.addStretch()

    def _camera_error(self, message):
        self._stop_camera()
        self.status_label.setText(message)

    def shutdown(self):
        self._stop_camera()
        if self.capture:
            self.capture.close()
            self.capture = None

    def closeEvent(self, event):
        self.shutdown()
        super().closeEvent(event)
