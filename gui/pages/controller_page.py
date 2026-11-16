from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFrame, QProgressBar, QGridLayout
from PySide6.QtCore import QTimer
from gui.widgets.camera_widget import CameraWidget
from gui.controller_worker import ControllerWorker
from gui.widgets.music_widget import MusicWidget
from src.control.command_mapper import load_command_map
from config.config import CONFIDENCE_THRESHOLD, STABLE_FRAMES, COMMAND_COOLDOWN


class ControllerPage(QWidget):
    def __init__(self):
        super().__init__()
        self.worker = None
        self.is_camera_active = False
        self.is_controller_active = False
        self.model_ready = False
        self.session_error = ""
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._update_frame)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)
        title = QLabel("Sistem Kendali")
        title.setObjectName("title")
        layout.addWidget(title)
        desc = QLabel("Pengenalan gesture tangan dan kendali musik")
        desc.setObjectName("subtitle")
        layout.addWidget(desc)
        content = QHBoxLayout()
        content.setSpacing(16)
        camera_panel = QFrame()
        camera_panel.setObjectName("panel")
        camera_panel.setMinimumHeight(490)
        camera_layout = QVBoxLayout(camera_panel)
        camera_layout.setContentsMargins(16, 16, 16, 16)
        header = QHBoxLayout()
        label = QLabel("Preview Kamera")
        label.setObjectName("section")
        header.addWidget(label)
        header.addStretch()
        self.info_camera = QLabel("OFFLINE")
        self.info_camera.setObjectName("badge")
        header.addWidget(self.info_camera)
        camera_layout.addLayout(header)
        self.camera_widget = CameraWidget()
        camera_layout.addWidget(self.camera_widget, 1)
        self.info_status = QLabel("Aktifkan kamera untuk mendeteksi gesture.")
        self.info_status.setObjectName("subtitle")
        self.info_status.setWordWrap(True)
        camera_layout.addWidget(self.info_status)
        content.addWidget(camera_panel, 3)
        panel = QFrame()
        panel.setObjectName("panel")
        info = QVBoxLayout(panel)
        info.setContentsMargins(16, 16, 16, 16)
        info.setSpacing(14)
        controls = QGridLayout()
        controls.setSpacing(6)
        self.btn_camera = QPushButton("Buka kamera")
        self.btn_camera.setObjectName("primary")
        self.btn_camera.clicked.connect(self._on_camera_toggle)
        self.btn_controller = QPushButton("Aktifkan kendali")
        self.btn_controller.setEnabled(False)
        self.btn_controller.clicked.connect(self._on_controller_toggle)
        self.btn_stop = QPushButton("Hentikan semua")
        self.btn_stop.setObjectName("danger")
        self.btn_stop.setEnabled(False)
        self.btn_stop.clicked.connect(self._stop_all)
        for button in (self.btn_camera, self.btn_controller, self.btn_stop):
            button.setStyleSheet("padding: 8px 10px; font-size: 12px;")
        controls.addWidget(self.btn_camera, 0, 0)
        controls.addWidget(self.btn_controller, 0, 1)
        controls.addWidget(self.btn_stop, 1, 0, 1, 2)
        info.addLayout(controls)
        label = QLabel("HASIL PENGENALAN")
        label.setObjectName("eyebrow")
        info.addWidget(label)
        self.info_gesture = QLabel("Belum ada gesture")
        self.info_gesture.setObjectName("section")
        self.info_gesture.setWordWrap(True)
        info.addWidget(self.info_gesture)
        self.info_confidence = QLabel("Confidence: -")
        self.info_confidence.setObjectName("subtitle")
        info.addWidget(self.info_confidence)
        self.confidence_bar = QProgressBar()
        self.confidence_bar.setTextVisible(False)
        self.confidence_bar.setRange(0, 100)
        self.confidence_bar.setValue(0)
        self.confidence_bar.setFixedHeight(8)
        info.addWidget(self.confidence_bar)
        self.info_command = QLabel("Perintah terakhir: -")
        self.info_command.setWordWrap(True)
        self.info_command.setObjectName("subtitle")
        info.addWidget(self.info_command)
        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        line.setStyleSheet("color: #344b67;")
        info.addWidget(line)
        label = QLabel("STATUS MEDIA")
        label.setObjectName("eyebrow")
        info.addWidget(label)
        self.media_title = QLabel("Belum ada lagu")
        self.media_title.setObjectName("section")
        self.media_title.setWordWrap(True)
        info.addWidget(self.media_title)
        self.media_status = QLabel("Pilih file MP3 untuk memulai")
        self.media_status.setObjectName("subtitle")
        self.media_status.setWordWrap(True)
        info.addWidget(self.media_status)
        self.file_button = QPushButton("Pilih file MP3\n\nTambahkan satu atau beberapa lagu")
        self.file_button.setMinimumHeight(90)
        self.file_button.setStyleSheet("QPushButton { border: 1px dashed #415c79; background: transparent; padding: 12px; } QPushButton:hover { background: #203550; }")
        info.addWidget(self.file_button)
        info.addStretch()
        content.addWidget(panel, 2)
        layout.addLayout(content)
        self.music_widget = MusicWidget()
        self.media = self.music_widget.media
        self.file_button.clicked.connect(self.music_widget.choose_files)
        self.media.changed.connect(self._refresh_media)
        self.media.failed.connect(self._media_error)
        layout.addWidget(self.music_widget)
        mapping = QFrame()
        mapping.setObjectName("panel")
        mapping_layout = QVBoxLayout(mapping)
        mapping_layout.setContentsMargins(20, 18, 20, 18)
        label = QLabel("Pemetaan Gesture")
        label.setObjectName("section")
        mapping_layout.addWidget(label)
        names = {"play_pause": "Play / Pause", "stop": "Stop", "volume_up": "Volume +",
                 "volume_down": "Volume -", "next": "Berikutnya", "previous": "Sebelumnya"}
        for gesture, command in load_command_map().items():
            row = QHBoxLayout()
            label = QLabel(gesture.replace("_", " ").title())
            label.setObjectName("subtitle")
            row.addWidget(label)
            row.addStretch()
            row.addWidget(QLabel(names.get(command, command)))
            mapping_layout.addLayout(row)
        layout.addWidget(mapping)
        self.message = QLabel("Mode preview tidak menjalankan perintah. Pilih MP3 dan siapkan model untuk mengaktifkan kendali.")
        self.message.setObjectName("subtitle")
        self.message.setWordWrap(True)
        layout.addWidget(self.message)
        rule = QLabel(f"Confidence minimal {CONFIDENCE_THRESHOLD:.0%} | {STABLE_FRAMES} frame stabil | Cooldown {COMMAND_COOLDOWN:g} detik. Lepaskan atau ganti gesture sebelum mengulang.")
        rule.setWordWrap(True)
        rule.setObjectName("subtitle")
        layout.addWidget(rule)

    def _on_camera_toggle(self):
        if self.worker is not None:
            self._stop_camera()
        else:
            self._start_camera()

    def _start_camera(self):
        self.session_error = ""
        self.worker = ControllerWorker(self)
        self.worker.ready.connect(self._on_ready)
        self.worker.command_requested.connect(self._execute_media)
        self.worker.failed.connect(self._on_error)
        self.worker.finished.connect(self._on_finished)
        self.btn_camera.setEnabled(False)
        self.btn_stop.setEnabled(True)
        self.btn_camera.setText("Membuka kamera...")
        self.message.setText("Menyiapkan kamera, detektor tangan, dan model...")
        self.worker.start()

    def _on_ready(self, model_ready, error):
        if self.worker is None or self.worker.isInterruptionRequested():
            return
        self.is_camera_active = True
        self.model_ready = model_ready
        self.btn_camera.setEnabled(True)
        self.btn_camera.setText("Tutup kamera")
        self.btn_stop.setEnabled(True)
        self.btn_controller.setEnabled(model_ready and self.media.ready)
        self.info_camera.setText("LIVE")
        self.message.setText("Preview aktif. Aktifkan kendali saat siap." if model_ready else error + " Preview deteksi tangan tetap tersedia.")
        self.timer.start(30)

    def _on_controller_toggle(self):
        if not self.worker or not self.model_ready or (not self.media.ready and not self.is_controller_active):
            return
        self.is_controller_active = not self.is_controller_active
        self.worker.set_enabled(self.is_controller_active)
        self.btn_controller.setText("Nonaktifkan kendali" if self.is_controller_active else "Aktifkan kendali")
        self.message.setText("Kendali musik aktif. Lepaskan atau ganti gesture untuk mengulang perintah." if self.is_controller_active else "Kendali nonaktif. Kamera tetap menampilkan preview.")

    def _update_frame(self):
        result = self.worker.take_result() if self.worker else None
        if result is None:
            return
        self.camera_widget.display_frame(result["frame"])
        gesture = result.get("gesture")
        confidence = result.get("confidence", 0)
        self.info_gesture.setText(gesture.replace("_", " ").title() if gesture else "Belum ada gesture")
        self.info_confidence.setText(f"Confidence  {confidence:.1%}" if gesture else "Confidence  -")
        self.confidence_bar.setValue(round(confidence * 100))
        self.info_status.setText(result["status"])
        if result.get("command"):
            self.info_command.setText("Perintah terakhir: " + result["command"].replace("_", " "))
        if result.get("controller_error"):
            self.is_controller_active = False
            self.btn_controller.setText("Aktifkan kendali")
            self.message.setText("Eksekusi perintah gagal. Kendali dihentikan; periksa log sebelum mengaktifkannya kembali.")

    def _on_error(self, message):
        self.session_error = message
        self.message.setText(message)

    def _stop_camera(self):
        self.is_controller_active = False
        self.timer.stop()
        if self.worker is not None:
            self.worker.set_enabled(False)
            self.worker.requestInterruption()
            self.btn_camera.setEnabled(False)
            self.btn_camera.setText("Menutup kamera...")
            self.btn_controller.setEnabled(False)
            self.btn_stop.setEnabled(False)

    def _on_finished(self):
        if self.worker is not None:
            self.worker.deleteLater()
            self.worker = None
        self.timer.stop()
        self.is_camera_active = self.is_controller_active = self.model_ready = False
        self.btn_camera.setText("Buka kamera")
        self.btn_camera.setEnabled(True)
        self.btn_controller.setEnabled(False)
        self.btn_controller.setText("Aktifkan kendali")
        self.btn_stop.setEnabled(bool(self.media.tracks))
        self.info_camera.setText("OFFLINE")
        self.info_status.setText("Kamera berhenti")
        self.info_gesture.setText("Belum ada gesture")
        self.info_confidence.setText("Confidence  -")
        self.info_command.setText("Perintah terakhir: -")
        self.confidence_bar.setValue(0)
        self.camera_widget.stop()
        if not self.session_error:
            self.message.setText("Kamera dan kendali berhenti. Buka kamera untuk memulai kembali.")

    def shutdown(self):
        self._stop_all()
        if self.worker is not None:
            self.worker.wait()

    def closeEvent(self, event):
        self.shutdown()
        super().closeEvent(event)

    def _stop_all(self):
        self._stop_camera()
        self.media.shutdown()

    def _refresh_media(self):
        self.media_title.setText(self.media.title)
        count = len(self.media.tracks)
        self.media_status.setText(f"{self.media.state} | {count} lagu | Volume {self.media.audio.volume():.0%}" if count else "Pilih file MP3 untuk memulai")
        self.btn_controller.setEnabled(self.is_camera_active and self.model_ready and (self.media.ready or self.is_controller_active))
        self.btn_stop.setEnabled(self.worker is not None or bool(self.media.tracks))
        if (self.media.last_error or not self.media.tracks) and self.is_controller_active:
            self.is_controller_active = False
            if self.worker:
                self.worker.set_enabled(False)
            self.btn_controller.setText("Aktifkan kendali")

    def _media_error(self, message):
        self.message.setText("Audio gagal: " + message)
        self._refresh_media()

    def _execute_media(self, request):
        try:
            valid = (self.sender() is self.worker and self.is_controller_active
                     and not request.cancelled and self.worker is not None
                     and not self.worker.isInterruptionRequested())
            request.accepted = bool(valid and self.media.execute(request.command))
            if request.accepted:
                self.info_command.setText("Perintah terakhir: " + request.command.replace("_", " "))
            elif valid:
                self.message.setText("Perintah belum dapat diproses. Pastikan MP3 siap; Berikutnya/Sebelumnya perlu minimal dua lagu.")
        finally:
            request.done.set()
