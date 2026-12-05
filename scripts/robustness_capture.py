"""Record five 3-second clips (one per condition) for each robustness participant P21-P25."""

import sys
import time
from datetime import datetime
from pathlib import Path

import cv2
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import (
    QApplication, QComboBox, QFormLayout, QHBoxLayout, QLabel, QMainWindow,
    QPushButton, QSizePolicy, QSpinBox, QVBoxLayout, QWidget,
)

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from config.config import GESTURE_CLASSES
from gui.theme import apply_theme
from src.dataset.robustness_video import (
    FRAMES_PER_CONDITION, PARTICIPANTS, ROBUSTNESS_CONDITIONS,
    condition_image_count, image_count, list_recordings, recording_path,
    write_metadata,
)
from src.utils.camera import detect_cameras, open_camera, read_frame


class CaptureWindow(QMainWindow):
    RECORD_SECONDS = 3.0

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Rekam Dataset Robustness P21-P25 (Per Kondisi)")
        self.resize(1280, 820)
        self.camera = None
        self.writer = None
        self.video_path = None
        self.details = None
        self.started = None
        self.frame_times = []
        self.latest_frame = None
        self.timer = QTimer(self)
        self.timer.setInterval(33)
        self.timer.timeout.connect(self._read_frame)

        root = QWidget()
        self.setCentralWidget(root)
        content = QHBoxLayout(root)
        content.setContentsMargins(16, 16, 16, 16)
        content.setSpacing(18)

        controls = QWidget()
        controls.setFixedWidth(340)
        left = QVBoxLayout(controls)
        left.setContentsMargins(0, 0, 0, 0)
        left.setSpacing(10)
        title = QLabel("Rekam Robustness")
        title.setObjectName("title")
        title.setWordWrap(True)
        left.addWidget(title)
        intro = QLabel(
            "Rekam 3 detik per kondisi (5 kondisi x 20 foto = 100 foto/kelas). "
            "Urutan bebas dan bisa ulang satu kondisi jika kurang jelas."
        )
        intro.setWordWrap(True)
        left.addWidget(intro)

        form = QFormLayout()
        form.setSpacing(8)
        self.participant = QComboBox()
        self.participant.addItems(PARTICIPANTS)
        self.gesture = QComboBox()
        self.gesture.addItems(GESTURE_CLASSES)
        self.condition = QComboBox()
        for key, label in ROBUSTNESS_CONDITIONS:
            self.condition.addItem(label, key)
        self.camera_choice = QComboBox()
        self.near = self._distance_spin(40)
        self.middle = self._distance_spin(55)
        self.far = self._distance_spin(75)
        form.addRow("Partisipan", self.participant)
        form.addRow("Gesture", self.gesture)
        form.addRow("Kondisi", self.condition)
        form.addRow("Kamera", self.camera_choice)
        form.addRow("Dekat", self.near)
        form.addRow("Sedang", self.middle)
        form.addRow("Jauh", self.far)
        left.addLayout(form)

        self.refresh_button = QPushButton("Cari kamera")
        self.refresh_button.clicked.connect(self._refresh_cameras)
        left.addWidget(self.refresh_button)
        self.camera_button = QPushButton("Buka kamera")
        self.camera_button.clicked.connect(self._toggle_camera)
        left.addWidget(self.camera_button)
        self.record_button = QPushButton("Rekam Kondisi (3 detik)")
        self.record_button.setObjectName("primary")
        self.record_button.setEnabled(False)
        self.record_button.clicked.connect(self._toggle_recording)
        left.addWidget(self.record_button)

        left.addWidget(QLabel("Progres 5 Kondisi (kelas aktif)"))
        self.checklist_label = QLabel()
        self.checklist_label.setWordWrap(True)
        self.checklist_label.setStyleSheet("font-size:13px; color:#dce6f4; line-height:1.4;")
        left.addWidget(self.checklist_label)

        self.phase_label = QLabel("Siap merekam kondisi terpilih.")
        self.phase_label.setWordWrap(True)
        self.phase_label.setStyleSheet("font-size:15px; font-weight:600; color:#65dcc4;")
        left.addWidget(self.phase_label)

        left.addStretch(1)
        self.count_label = QLabel()
        left.addWidget(self.count_label)
        self.status = QLabel("Pilih kamera, lalu buka pratinjau.")
        self.status.setWordWrap(True)
        left.addWidget(self.status)
        content.addWidget(controls)

        self.preview = QLabel("Kamera belum dibuka")
        self.preview.setAlignment(Qt.AlignCenter)
        self.preview.setMinimumSize(640, 480)
        self.preview.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.preview.setStyleSheet("background:#07111f; border:1px solid #42617b; border-radius:8px;")
        content.addWidget(self.preview, 1)

        self.participant.currentTextChanged.connect(self._refresh_progress)
        self.gesture.currentTextChanged.connect(self._refresh_progress)
        self.condition.currentIndexChanged.connect(self._update_phase_hint)
        self._refresh_cameras()
        self._refresh_progress()

    @staticmethod
    def _distance_spin(value):
        spin = QSpinBox()
        spin.setRange(1, 500)
        spin.setValue(value)
        spin.setSuffix(" cm")
        return spin

    def _condition_distance_cm(self, key):
        if key == "dekat":
            return self.near.value()
        if key == "jauh":
            return self.far.value()
        return self.middle.value()

    def _update_phase_hint(self):
        key = self.condition.currentData()
        label = self.condition.currentText()
        dist = self._condition_distance_cm(key)
        self.phase_label.setText(f"Target: {label} ({dist} cm)")

    def _refresh_progress(self):
        participant, gesture = self.participant.currentText(), self.gesture.currentText()
        if not participant or not gesture:
            return
        lines = []
        done_clips = 0
        for idx, (key, label) in enumerate(ROBUSTNESS_CONDITIONS, 1):
            extracted = condition_image_count(participant, gesture, key)
            clips = list_recordings(participant, gesture, condition=key)
            if extracted >= FRAMES_PER_CONDITION:
                mark = f"[OK {extracted}/20]"
                done_clips += 1
            elif clips:
                mark = f"[VIDEO {len(clips)}x]"
                done_clips += 1
            else:
                mark = "[BELUM]"
            lines.append(f"{idx}. {mark} {label}")
        self.checklist_label.setText("\n".join(lines))
        self.count_label.setText(
            f"Kondisi terekam: {done_clips}/5  |  Foto diekstrak: {image_count(participant, gesture)}/100"
        )
        self._update_phase_hint()

    def _advance_to_next_pending_condition(self):
        participant, gesture = self.participant.currentText(), self.gesture.currentText()
        for idx, (key, _) in enumerate(ROBUSTNESS_CONDITIONS):
            if condition_image_count(participant, gesture, key) < FRAMES_PER_CONDITION and not list_recordings(
                participant, gesture, condition=key
            ):
                self.condition.setCurrentIndex(idx)
                return

    def _refresh_cameras(self):
        previous = self.camera_choice.currentData()
        self.camera_choice.clear()
        for index, description in detect_cameras(force=True):
            self.camera_choice.addItem(description or f"Kamera {index}", index)
        if not self.camera_choice.count():
            self.camera_choice.addItem("Tidak ada kamera", None)
        else:
            match = self.camera_choice.findData(previous)
            if match >= 0:
                self.camera_choice.setCurrentIndex(match)

    def _toggle_camera(self):
        if self.camera is not None:
            self._close_camera()
            return
        index = self.camera_choice.currentData()
        if index is None:
            self.status.setText("Kamera belum tersedia. Sambungkan kamera, lalu tekan Cari kamera.")
            return
        camera = open_camera(index)
        if not camera.isOpened():
            camera.release()
            self.status.setText("Kamera gagal dibuka. Periksa apakah sedang dipakai aplikasi lain.")
            return
        self.camera = camera
        self.timer.start()
        self.camera_button.setText("Tutup kamera")
        self.record_button.setEnabled(True)
        self.camera_choice.setEnabled(False)
        self.refresh_button.setEnabled(False)
        self.status.setText("Kamera siap. Atur posisi tangan sesuai kondisi, lalu klik Rekam Kondisi.")

    def _read_frame(self):
        frame = read_frame(self.camera)
        if frame is None:
            self._close_camera()
            self.status.setText("Kamera terputus. Video yang sempat direkam tetap disimpan.")
            return
        self.latest_frame = frame
        if self.writer is not None:
            self.writer.write(frame)
            elapsed = time.monotonic() - self.started
            self.frame_times.append(elapsed)
            self.phase_label.setText(
                f"MEREKAM {min(elapsed, self.RECORD_SECONDS):.1f}/{self.RECORD_SECONDS:.0f} detik\n"
                f"{self.details['condition_label']}"
            )
            if elapsed >= self.RECORD_SECONDS:
                self._stop_recording()
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        height, width = rgb.shape[:2]
        image = QImage(rgb.data, width, height, width * 3, QImage.Format_RGB888).copy()
        pixmap = QPixmap.fromImage(image)
        self.preview.setPixmap(pixmap.scaled(self.preview.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))

    def _toggle_recording(self):
        if self.writer is not None:
            self._stop_recording()
            return
        if self.camera is None or self.latest_frame is None:
            self.status.setText("Tunggu sampai gambar kamera muncul.")
            return
        participant = self.participant.currentText()
        gesture = self.gesture.currentText()
        condition_key = self.condition.currentData()
        condition_label = self.condition.currentText()
        if condition_image_count(participant, gesture, condition_key) >= FRAMES_PER_CONDITION:
            self.status.setText(
                f"Kondisi '{condition_key}' sudah diekstrak 20 foto. Hapus foto kondisi ini dulu jika ingin merekam ulang."
            )
            return
        near, middle, far = self.near.value(), self.middle.value(), self.far.value()
        if not near < middle < far:
            self.status.setText("Atur jarak dekat < sedang < jauh.")
            return
        path = recording_path(participant, gesture, condition=condition_key)
        height, width = self.latest_frame.shape[:2]
        writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"MJPG"), 30.0, (width, height))
        if not writer.isOpened():
            writer.release()
            self.status.setText("Video tidak bisa disimpan. Periksa ruang penyimpanan.")
            return
        self.details = {
            "participant": participant,
            "gesture": gesture,
            "condition": condition_key,
            "condition_label": condition_label,
            "distance_cm": self._condition_distance_cm(condition_key),
            "near_distance_cm": near,
            "middle_distance_cm": middle,
            "far_distance_cm": far,
            "target_frames": FRAMES_PER_CONDITION,
            "duration_target_seconds": self.RECORD_SECONDS,
            "sample_from": 0.35,
            "sample_end": self.RECORD_SECONDS + 0.5,
            "camera_index": self.camera_choice.currentData(),
            "recorded_at": datetime.now().astimezone().isoformat(timespec="seconds"),
            "width": width,
            "height": height,
            "nominal_video_fps": 30,
        }
        self.video_path = path
        self.writer = writer
        self.frame_times = []
        self.started = time.monotonic()
        for control in (self.participant, self.gesture, self.condition, self.near, self.middle, self.far):
            control.setEnabled(False)
        self.record_button.setText("Hentikan")
        self.status.setText(f"Merekam kondisi '{condition_key}' selama 3 detik...")

    def _stop_recording(self):
        self.writer.release()
        self.writer = None
        details = dict(
            self.details,
            recorded_frames=len(self.frame_times),
            frame_times_seconds=self.frame_times,
            actual_duration_seconds=self.frame_times[-1] if self.frame_times else 0,
        )
        try:
            write_metadata(self.video_path, details)
            self.status.setText(
                f"Klip '{details['condition']}' tersimpan ({len(self.frame_times)} frame). "
                "Lanjut ke kondisi berikutnya, lalu jalankan scripts/extract_robustness_frames.py --all."
            )
        except OSError as exc:
            self.status.setText(f"Video tersimpan, tetapi metadata gagal dibuat: {exc}")
        for control in (self.participant, self.gesture, self.condition, self.near, self.middle, self.far):
            control.setEnabled(True)
        self.record_button.setText("Rekam Kondisi (3 detik)")
        self._refresh_progress()
        self._advance_to_next_pending_condition()

    def _close_camera(self):
        if self.writer is not None:
            self._stop_recording()
        self.timer.stop()
        if self.camera is not None:
            self.camera.release()
            self.camera = None
        self.latest_frame = None
        self.preview.setPixmap(QPixmap())
        self.preview.setText("Kamera belum dibuka")
        self.camera_button.setText("Buka kamera")
        self.record_button.setEnabled(False)
        self.camera_choice.setEnabled(True)
        self.refresh_button.setEnabled(True)

    def closeEvent(self, event):
        self._close_camera()
        super().closeEvent(event)


def main():
    app = QApplication(sys.argv)
    apply_theme(app)
    window = CaptureWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
