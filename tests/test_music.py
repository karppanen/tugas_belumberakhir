import os
import shutil
import time
from pathlib import Path
from threading import Event
from unittest.mock import MagicMock
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
import pytest
from PySide6.QtCore import QThread, Signal
from PySide6.QtMultimedia import QMediaPlayer
from PySide6.QtWidgets import QApplication
from config.config import project_path
from src.control.music_player import MusicPlayer
from gui.controller_worker import CommandBridge, MediaCommandRequest
from gui.pages.controller_page import ControllerPage


@pytest.fixture(scope='module')
def app():
    return QApplication.instance() or QApplication([])


def wait_until(app, predicate, timeout=8):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        app.processEvents()
        if predicate():
            return
        time.sleep(.01)
    raise AssertionError('Qt media condition timed out')


def test_music_commands_playlist_and_volume_boundaries(app, tmp_path):
    player, audio = MagicMock(), MagicMock()
    player.mediaStatus.return_value = QMediaPlayer.LoadedMedia
    player.playbackState.return_value = QMediaPlayer.StoppedState
    audio.volume.return_value = .95
    media = MusicPlayer(player=player, audio=audio)
    files = [tmp_path / 'one.mp3', tmp_path / 'two.mp3']
    for file in files:
        file.write_bytes(b'fixture for mocked decoder')
    assert media.load_files(files)
    assert media.title == 'one.mp3'
    assert media.execute('play_pause')
    player.play.assert_called_once()
    player.playbackState.return_value = QMediaPlayer.PlayingState
    assert media.execute('play_pause')
    player.pause.assert_called_once()
    assert media.execute('next') and media.index == 1
    assert media.execute('next') and media.index == 0  # playlist loops
    assert media.execute('previous') and media.index == 1
    assert media.execute('volume_up')
    audio.setVolume.assert_called_with(1.)
    audio.volume.return_value = .03
    assert media.execute('volume_down')
    audio.setVolume.assert_called_with(0.)
    assert media.execute('stop')
    assert not media.execute('unknown')
    assert not media.load_files([]) and len(media.tracks) == 2


def test_invalid_media_and_single_track_skip(app, tmp_path):
    player = MagicMock()
    player.mediaStatus.return_value = QMediaPlayer.LoadedMedia
    media = MusicPlayer(player=player, audio=MagicMock())
    assert not media.load_files([tmp_path / 'missing.mp3'])
    path = tmp_path / 'one.mp3'
    path.write_bytes(b'mocked')
    assert media.load_files([path])
    assert not media.execute('next')
    media._error(QMediaPlayer.FormatError, 'format rusak')
    assert not media.ready and media.state == 'ERROR'


class BridgeWorker(QThread):
    command_requested = Signal(object)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.enabled = Event()
        self.enabled.set()
        self.result = None

    def set_enabled(self, enabled):
        self.enabled.set() if enabled else self.enabled.clear()

    def run(self):
        self.result = CommandBridge(self).execute('play_pause')


def test_worker_dispatches_once_on_gui_thread_and_acknowledges(app):
    page = ControllerPage()
    worker = BridgeWorker(page)
    page.worker = worker
    page.is_controller_active = True
    media = MagicMock()
    thread_checks = []
    media.execute.side_effect = lambda command: thread_checks.append(QThread.currentThread() == app.thread()) or True
    page.media = media
    worker.command_requested.connect(page._execute_media)
    worker.start()
    try:
        wait_until(app, lambda: not worker.isRunning())
        assert worker.result is True and thread_checks == [True]
        media.execute.assert_called_once_with('play_pause')
    finally:
        page.close()


def test_cancelled_or_disabled_request_never_executes(app):
    page = ControllerPage()
    worker = BridgeWorker(page)
    page.worker = worker
    page.media = MagicMock()
    worker.command_requested.connect(page._execute_media)
    request = MediaCommandRequest('play_pause')
    worker.command_requested.emit(request)
    assert request.done.is_set() and not request.accepted
    page.is_controller_active = True
    request = MediaCommandRequest('play_pause')
    request.cancelled = True
    worker.command_requested.emit(request)
    assert request.done.is_set() and not request.accepted
    page.media.execute.assert_not_called()
    page.close()


def test_real_mp3_decoder_muted(app, tmp_path):
    source = project_path('outputs/test-audio.mp3')
    if not source.exists():
        pytest.skip('Optional CC0 MP3 fixture not present; see documentation')
    second = tmp_path / 'second.mp3'
    shutil.copy2(source, second)
    media = MusicPlayer()
    media.audio.setMuted(True)
    try:
        assert media.load_files([source, second])
        wait_until(app, lambda: media.ready)
        assert media.player.duration() > 0
        assert media.execute('play_pause')
        wait_until(app, lambda: media.player.position() > 100)
        assert media.state == 'PLAYING'
        assert media.execute('play_pause')
        wait_until(app, lambda: media.state == 'PAUSED')
        media.player.setPosition(0)
        assert media.execute('next')
        wait_until(app, lambda: media.ready and media.player.position() > 50)
        assert media.title == 'second.mp3'
        assert media.execute('previous')
        wait_until(app, lambda: media.ready)
        assert media.title == source.name
        assert media.execute('stop')
        wait_until(app, lambda: media.state == 'STOPPED')
        assert media.player.position() == 0
    finally:
        media.shutdown()
