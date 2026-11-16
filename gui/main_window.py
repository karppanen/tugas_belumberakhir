import sys
from PySide6.QtWidgets import QMainWindow, QWidget, QHBoxLayout, QStackedWidget, QScrollArea
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QIcon
from gui.widgets.sidebar import Sidebar

from gui.pages.home_page import HomePage
from gui.pages.dataset_page import DatasetPage
from gui.pages.preprocessing_page import PreprocessingPage
from gui.pages.evaluation_page import EvaluationPage
from gui.pages.controller_page import ControllerPage
from gui.pages.about_page import AboutPage


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Hand Gesture Controller")
        self.setMinimumSize(980, 640)
        self.resize(1280, 820)

        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QHBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        self.sidebar = Sidebar()
        self.sidebar.itemClicked.connect(self.on_sidebar_click)
        main_layout.addWidget(self.sidebar)

        self.pages = QStackedWidget()
        main_layout.addWidget(self.pages, 1)

        self.home_page = HomePage()
        self.dataset_page = DatasetPage()
        self.preprocessing_page = PreprocessingPage()
        self.evaluation_page = EvaluationPage()
        self.controller_page = ControllerPage()
        self.about_page = AboutPage()

        self.page_widgets = [self.home_page, self.dataset_page, self.preprocessing_page,
                             self.evaluation_page, self.controller_page, self.about_page]
        for page in self.page_widgets:
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setWidget(page)
            self.pages.addWidget(scroll)
        self.home_page.navigate.connect(self.sidebar._on_item_click)

        self.pages.setCurrentIndex(0)

    def on_sidebar_click(self, index):
        if index == self.pages.currentIndex():
            return
        # Release the shared webcam before another page can acquire it.
        current = self.page_widgets[self.pages.currentIndex()]
        if current is self.dataset_page:
            current._stop_camera()
        elif current is self.preprocessing_page:
            current._stop()
        elif current is self.controller_page:
            current.shutdown()
        self.pages.setCurrentIndex(index)
        if index == 0:
            self.home_page.refresh()
        elif index == 3:
            self.evaluation_page._load_evaluation()

    def closeEvent(self, event):
        self.controller_page.shutdown()
        self.dataset_page.shutdown()
        self.preprocessing_page.shutdown()
        event.accept()

