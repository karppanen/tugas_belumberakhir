from PySide6.QtWidgets import QLabel, QSizePolicy
from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap, QFont


class ImageViewer(QLabel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAlignment(Qt.AlignCenter)
        self.setMinimumSize(200, 160)
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
        self.setStyleSheet(
            "background-color: #0a121f; border: 1px solid #344a65; "
            "border-radius: 8px; color: #91a5c0; font-size: 12px;"
        )
        self.setText("Tidak ada citra")
        self.setScaledContents(False)
