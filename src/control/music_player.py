"""In-app media control. All calls must run on the Qt GUI thread."""
import os
import sys
from pathlib import Path
from PySide6 import __version__ as pyside_version

# The pinned Qt 6.7 FFmpeg backend hangs in the Windows seek -> stop/next
# regression. The native backend passes it. Respect an explicit user override.
if sys.platform == 'win32' and pyside_version.startswith('6.7.'):
    os.environ.setdefault('QT_MEDIA_BACKEND', 'windows')

from PySide6.QtCore import QObject, Signal, QUrl
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput


class MusicPlayer(QObject):
    changed = Signal()
    failed = Signal(str)

    def __init__(self, parent=None, player=None, audio=None):
        super().__init__(parent)
        self.player = player if player is not None else QMediaPlayer(self)
        self.audio = audio if audio is not None else QAudioOutput(self)
        self.player.setAudioOutput(self.audio)
        self.audio.setVolume(0.5)
        self.tracks = []
        self.index = -1
        self.last_error = ""
        for signal in (self.player.playbackStateChanged, self.player.mediaStatusChanged,
                       self.player.positionChanged, self.player.durationChanged,
                       self.audio.volumeChanged):
            signal.connect(lambda *args: self.changed.emit())
        self.player.errorOccurred.connect(self._error)

    @property
    def title(self):
        return self.tracks[self.index].name if 0 <= self.index < len(self.tracks) else "Belum ada lagu"

    @property
    def ready(self):
        return bool(self.tracks and not self.last_error and self.player.mediaStatus() in (
            QMediaPlayer.LoadedMedia, QMediaPlayer.BufferedMedia,
            QMediaPlayer.BufferingMedia, QMediaPlayer.EndOfMedia,
        ))

    @property
    def state(self):
        if self.last_error:
            return "ERROR"
        if self.tracks and self.player.mediaStatus() == QMediaPlayer.LoadingMedia:
            return "LOADING"
        return {QMediaPlayer.PlayingState: "PLAYING", QMediaPlayer.PausedState: "PAUSED"}.get(
            self.player.playbackState(), "STOPPED")

    def load_files(self, paths):
        tracks = list(dict.fromkeys(Path(p).resolve() for p in paths))
        if not tracks:
            return False  # cancelling the file chooser preserves the playlist
        if any(not p.is_file() or p.suffix.lower() != ".mp3" for p in tracks):
            self.last_error = "Pilih berkas MP3 yang masih tersedia."
            self.failed.emit(self.last_error)
            return False
        self.player.stop()
        self.tracks, self.index = tracks, 0
        self._set_track(autoplay=False)
        return True

    def _set_track(self, autoplay):
        self.last_error = ""
        self.player.stop()
        self.player.setSource(QUrl.fromLocalFile(str(self.tracks[self.index])))
        if autoplay:
            self.player.play()
        self.changed.emit()

    def execute(self, command):
        if command in ("volume_up", "volume_down"):
            step = .1 if command == "volume_up" else -.1
            self.audio.setVolume(max(0., min(1., self.audio.volume() + step)))
            self.changed.emit()
            return True
        if command == "stop":
            self.player.stop()
            return True
        if not self.ready:
            return False
        if command == "play_pause":
            if self.player.playbackState() == QMediaPlayer.PlayingState:
                self.player.pause()
            else:
                if self.player.mediaStatus() == QMediaPlayer.EndOfMedia:
                    self.player.setPosition(0)
                self.player.play()
        elif command in ("next", "previous"):
            if len(self.tracks) < 2:
                return False
            self.index = (self.index + (1 if command == "next" else -1)) % len(self.tracks)
            self._set_track(autoplay=True)
        else:
            return False
        self.changed.emit()
        return True

    def _error(self, error, message):
        if error != QMediaPlayer.NoError:
            self.last_error = message or "Berkas audio tidak dapat diputar."
            self.failed.emit(self.last_error)
            self.changed.emit()

    def shutdown(self):
        self.player.stop()
