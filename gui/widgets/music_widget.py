from PySide6.QtWidgets import QFrame, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QSlider, QFileDialog
from PySide6.QtCore import Qt
from src.control.music_player import MusicPlayer


def time_text(milliseconds):
    seconds = max(0, int(milliseconds)) // 1000
    return f"{seconds // 60:02d}:{seconds % 60:02d}"


class MusicWidget(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("panel")
        self.media = MusicPlayer(self)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(12)
        header = QHBoxLayout()
        title_box = QVBoxLayout()
        title = QLabel("Pemutar Musik")
        title.setObjectName("section")
        title_box.addWidget(title)
        self.track_label = QLabel("Belum ada file dipilih")
        self.track_label.setObjectName("subtitle")
        self.track_label.setWordWrap(True)
        title_box.addWidget(self.track_label)
        header.addLayout(title_box, 1)
        self.state_label = QLabel("STOPPED")
        self.state_label.setObjectName("badge")
        header.addWidget(self.state_label)
        layout.addLayout(header)
        self.seek = QSlider(Qt.Horizontal)
        self.seek.setRange(0, 0)
        self.seek.sliderReleased.connect(lambda: self.media.player.setPosition(self.seek.value()))
        layout.addWidget(self.seek)
        times = QHBoxLayout()
        self.elapsed = QLabel("00:00")
        self.duration = QLabel("00:00")
        times.addWidget(self.elapsed)
        times.addStretch()
        times.addWidget(self.duration)
        layout.addLayout(times)
        controls = QHBoxLayout()
        controls.addStretch()
        self.previous = QPushButton("Sebelumnya")
        self.play = QPushButton("Putar")
        self.play.setObjectName("primary")
        self.stop = QPushButton("Stop")
        self.next = QPushButton("Berikutnya")
        for button, command in ((self.previous, "previous"), (self.play, "play_pause"),
                                (self.stop, "stop"), (self.next, "next")):
            button.clicked.connect(lambda checked=False, cmd=command: self.media.execute(cmd))
            controls.addWidget(button)
        controls.addStretch()
        layout.addLayout(controls)
        volume = QHBoxLayout()
        volume.addWidget(QLabel("Volume"))
        self.volume = QSlider(Qt.Horizontal)
        self.volume.setRange(0, 100)
        self.volume.setValue(50)
        self.volume.setMaximumWidth(200)
        self.volume.valueChanged.connect(lambda value: self.media.audio.setVolume(value / 100))
        volume.addWidget(self.volume)
        self.volume_label = QLabel("50%")
        volume.addWidget(self.volume_label)
        volume.addStretch()
        self.choose = QPushButton("Pilih file MP3")
        self.choose.clicked.connect(self.choose_files)
        volume.addWidget(self.choose)
        layout.addLayout(volume)
        hint = QLabel("Kontrol manual untuk pengujian. Pilih beberapa MP3 agar Berikutnya / Sebelumnya tersedia.")
        hint.setObjectName("subtitle")
        hint.setWordWrap(True)
        layout.addWidget(hint)
        self.media.changed.connect(self.refresh)
        self.refresh()

    def choose_files(self):
        files, _ = QFileDialog.getOpenFileNames(self, "Pilih satu atau beberapa lagu", "", "Audio MP3 (*.mp3)")
        if files:
            self.media.load_files(files)

    def refresh(self):
        media = self.media
        self.track_label.setText(media.title)
        self.state_label.setText(media.state)
        self.play.setText("Jeda" if media.state == "PLAYING" else "Putar")
        self.play.setEnabled(media.ready)
        self.stop.setEnabled(bool(media.tracks))
        self.previous.setEnabled(media.ready and len(media.tracks) > 1)
        self.next.setEnabled(media.ready and len(media.tracks) > 1)
        duration = media.player.duration()
        self.seek.setRange(0, max(0, duration))
        self.seek.setEnabled(media.ready and media.player.isSeekable())
        if not self.seek.isSliderDown():
            self.seek.setValue(media.player.position())
        self.elapsed.setText(time_text(media.player.position()))
        self.duration.setText(time_text(duration))
        value = round(media.audio.volume() * 100)
        self.volume.blockSignals(True)
        self.volume.setValue(value)
        self.volume.blockSignals(False)
        self.volume_label.setText(f"{value}%")
