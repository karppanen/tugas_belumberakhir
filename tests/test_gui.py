import os
from pathlib import Path
from unittest.mock import MagicMock, patch

os.environ['QT_QPA_PLATFORM'] = 'offscreen'
import numpy as np
import pytest
from PySide6.QtCore import QObject, Signal
from PySide6.QtGui import QFontDatabase, QPixmap, QColor
from PySide6.QtWidgets import QApplication, QLabel, QProgressBar

from gui.theme import apply_theme
from gui.pages.controller_page import ControllerPage
from gui.pages.dataset_page import DatasetPage
from gui.pages.evaluation_page import EvaluationPage
from gui.pages.preprocessing_page import PreprocessingPage
from gui.main_window import MainWindow


@pytest.fixture(scope='module')
def app():
    app = QApplication.instance() or QApplication([])
    for name in ('segoeui.ttf', 'segoeuib.ttf', 'seguisb.ttf'):
        path = Path(os.environ.get('WINDIR', 'C:/Windows')) / 'Fonts' / name
        if path.exists():
            QFontDatabase.addApplicationFont(str(path))
    apply_theme(app)
    return app


class FakeWorker(QObject):
    ready = Signal(bool, str)
    failed = Signal(str)
    finished = Signal()
    command_requested = Signal(object)

    def __init__(self, parent):
        super().__init__(parent)
        self.start = MagicMock()
        self.set_enabled = MagicMock()
        self.requestInterruption = MagicMock()
        self.isInterruptionRequested = MagicMock(return_value=False)
        self.wait = MagicMock()
        self.take_result = MagicMock(return_value=None)


def test_controller_model_missing_disables_control(app):
    with patch('gui.pages.controller_page.ControllerWorker', FakeWorker):
        page = ControllerPage()
        page.btn_camera.click()
        page.worker.ready.emit(False, 'Model belum tersedia.')
        assert page.is_camera_active
        assert not page.btn_controller.isEnabled()
        assert 'Model belum tersedia' in page.message.text()
        assert not page.camera_widget.timer.isActive()  # no second camera reader
        page.close()


def test_controller_activation_feedback_stop_and_reopen(app):
    with patch('gui.pages.controller_page.ControllerWorker', FakeWorker):
        page = ControllerPage()
        page.media = MagicMock(ready=True)
        page.btn_camera.click()
        worker = page.worker
        worker.ready.emit(True, '')
        page.btn_controller.click()
        worker.set_enabled.assert_called_with(True)
        worker.take_result.return_value = dict(
            frame=np.zeros((100, 100, 3), np.uint8), gesture='thumb_up', confidence=.95,
            status='Perintah dijalankan', command='volume_up',
        )
        page._update_frame()
        assert page.confidence_bar.value() == 95
        assert 'volume up' in page.info_command.text()
        page.btn_stop.click()
        worker.requestInterruption.assert_called_once()
        worker.finished.emit()
        assert page.worker is None
        assert not page.is_controller_active
        assert page.btn_camera.isEnabled()
        page.btn_camera.click()
        assert page.worker is not worker
        page.close()


def test_camera_error_is_visible_and_controls_recover(app):
    with patch('gui.pages.controller_page.ControllerWorker', FakeWorker):
        page = ControllerPage()
        page.btn_camera.click()
        page.worker.failed.emit('Kamera tidak dapat dibuka')
        page.worker.finished.emit()
        assert 'tidak dapat dibuka' in page.message.text()
        assert page.btn_camera.isEnabled()
        assert not page.btn_controller.isEnabled()
        page.close()


def test_dataset_auto_capture_does_not_duplicate_timer_connections(app):
    page = DatasetPage()
    page.capture = MagicMock()
    page.capture.get_current_class_count.return_value = 0
    page.capture.capture_frame.return_value = (False, 'no hand')
    page.is_camera_active = True
    for _ in range(3):
        page._on_auto_capture()
        page._on_auto_capture()
    page._on_auto_capture()
    page.auto_capture_timer.timeout.emit()
    page.capture.capture_frame.assert_called_once()
    page._stop_camera()
    assert not page.auto_capture_timer.isActive()
    assert not page.btn_capture.isEnabled()
    page.close()


def test_dataset_preserves_selected_class_when_opening_camera(app):
    with patch.object(DatasetPage, '_detected_cameras', return_value=[(0, 'Kamera Internal')]), \
            patch('gui.pages.dataset_page.DatasetCapture') as factory:
        page = DatasetPage()
        page.gesture_combo.setCurrentIndex(3)
        factory.return_value.start_camera.return_value = True
        factory.return_value.camera_index = 0
        factory.return_value.current_class = 3
        factory.return_value.get_current_class_count.return_value = 0
        page._start_camera()
        factory.return_value.set_gesture_class.assert_called_with(3)
        page.close()


def test_dataset_can_select_external_camera_and_uses_faster_auto_capture(app):
    cameras = [(0, 'Kamera Internal'), (1, 'NYK Nemesis Severus A96')]
    with patch.object(DatasetPage, '_detected_cameras', return_value=cameras), \
            patch('gui.pages.dataset_page.DatasetCapture') as factory:
        page = DatasetPage()
        page.camera_combo.setCurrentIndex(page.camera_combo.findData(1))
        factory.return_value.start_camera.return_value = True
        factory.return_value.camera_index = 1
        factory.return_value.current_class = 0
        factory.return_value.get_current_class_count.return_value = 0
        page._start_camera()
        factory.assert_called_once_with(camera_index=1)
        assert not page.camera_combo.isEnabled()
        page._on_auto_capture()
        assert page.auto_capture_timer.interval() == 100
        page._stop_camera()
        assert page.camera_combo.isEnabled()
        page.close()


def test_evaluation_displays_matrix_and_handles_malformed_json(app, tmp_path):
    (tmp_path / 'evaluation.json').write_text('{"accuracy": 0.9}')
    pixmap = QPixmap(40, 40)
    pixmap.fill(QColor('red'))
    pixmap.save(str(tmp_path / 'confusion_matrix.png'))
    with patch('gui.pages.evaluation_page.project_path', return_value=tmp_path):
        page = EvaluationPage()
        page._load_evaluation()
        assert not page.conf_matrix_label.pixmap().isNull()
        assert page.accuracy_card.value_label.text() == '90.00%'
        (tmp_path / 'evaluation.json').write_text('broken')
        page._load_evaluation()
        assert 'tidak dapat dimuat' in page.report_label.text()
        page.close()


def test_navigation_releases_camera_and_all_pages_fit_width(app):
    window = MainWindow()
    window.resize(980, 640)
    window.show()
    window.sidebar._on_item_click(1)
    with patch.object(window.dataset_page, '_stop_camera') as stop:
        window.sidebar._on_item_click(4)
        stop.assert_called_once()
    for index in range(6):
        window.sidebar._on_item_click(index)
        app.processEvents()
        app.processEvents()
        assert window.pages.currentWidget().horizontalScrollBar().maximum() == 0
    window.close()


def test_populated_dataset_statistics_fit_small_window(app, tmp_path):
    import cv2
    from config.config import GESTURE_CLASSES
    directory = tmp_path / 'P01' / GESTURE_CLASSES[0]
    directory.mkdir(parents=True)
    for index in range(100):
        cv2.imwrite(str(directory / f'P01_{index}.png'), np.zeros((8, 8, 3), np.uint8))
    info = {'total_images': 100, 'per_class': {GESTURE_CLASSES[0]: {'count': 100, 'percentage': 100}}}
    with patch('gui.pages.dataset_page.get_dataset_info', return_value=info), patch('gui.pages.dataset_page.project_path', return_value=tmp_path):
        window = MainWindow()
        window.resize(980, 640)
        window.show()
        window.sidebar._on_item_click(1)
        app.processEvents()
        app.processEvents()
        assert window.pages.currentWidget().horizontalScrollBar().maximum() == 0
        assert window.dataset_page.stats_scroll.horizontalScrollBar().maximum() == 0
        bars = window.dataset_page.stats_widget.findChildren(QProgressBar)
        assert bars[0].value() == bars[0].maximum() == 100
        assert not any('Pembagian data' in label.text()
                       for label in window.dataset_page.stats_widget.findChildren(QLabel))
        window.close()


def test_preprocessing_titles_are_inside_their_panels(app):
    from PySide6.QtWidgets import QLabel
    page = PreprocessingPage()
    page.resize(1000, 700)
    page.show()
    app.processEvents()
    headings = [label for label in page.findChildren(QLabel) if label.objectName() == 'section']
    assert {label.text() for label in headings} == {'Original Frame', 'Hand Detection', 'ROI / Crop', 'Final Input (224x224)'}
    for label in headings:
        assert label.parentWidget().objectName() == 'panel'
        assert label.parentWidget().rect().contains(label.geometry())
    page.close()


def test_preprocessing_uses_selected_detected_camera(app):
    cameras = [(1, 'NYK Nemesis Severus A96')]
    with patch('gui.pages.preprocessing_page.detect_cameras', return_value=cameras), \
            patch('gui.pages.preprocessing_page.cv2.VideoCapture') as video_capture, \
            patch('gui.pages.preprocessing_page.HandDetector'):
        video_capture.return_value.isOpened.return_value = True
        page = PreprocessingPage()
        assert page.camera_combo.currentData() == 1
        page._start()
        video_capture.assert_called_once_with(1)
        assert not page.camera_combo.isEnabled()
        assert not page.btn_refresh_cameras.isEnabled()
        page._stop()
        assert page.camera_combo.isEnabled()
        page.close()
