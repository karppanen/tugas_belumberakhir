from PySide6.QtWidgets import QWidget, QLabel, QVBoxLayout, QPushButton, QButtonGroup
from PySide6.QtCore import Qt, Signal


class Sidebar(QWidget):
    itemClicked = Signal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("sidebar")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setFixedWidth(210)
        self.selected_index = 0
        self.buttons = []
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 28, 16, 24)
        layout.setSpacing(5)
        mark = QLabel("HG  /  VISION LAB")
        mark.setObjectName("eyebrow")
        layout.addWidget(mark)
        title = QLabel("Hand Gesture\nController")
        title.setStyleSheet("font-size: 21px; font-weight: 700; color: #f2f6fc;")
        layout.addWidget(title)
        layout.addSpacing(32)
        label = QLabel("WORKSPACE")
        label.setObjectName("subtitle")
        layout.addWidget(label)
        layout.addSpacing(8)
        self.group = QButtonGroup(self)
        for i, name in enumerate(["Beranda", "Dataset", "Preprocessing", "Evaluasi", "Sistem Kendali", "Tentang"]):
            button = QPushButton(f"{i + 1:02d}    {name}")
            button.setObjectName("nav")
            button.setCursor(Qt.PointingHandCursor)
            button.setCheckable(True)
            button.setChecked(i == 0)
            button.clicked.connect(lambda checked=False, index=i: self._on_item_click(index))
            self.group.addButton(button, i)
            self.buttons.append(button)
            layout.addWidget(button)
        layout.addStretch()
        footer = QLabel("STATIC GESTURE RECOGNITION\nMobileNetV3Small + MediaPipe")
        footer.setStyleSheet("color: #8095b2; font-size: 10px;")
        layout.addWidget(footer)

    def _on_item_click(self, index):
        self.selected_index = index
        self.buttons[index].setChecked(True)
        self.itemClicked.emit(index)
