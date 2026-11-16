from PySide6.QtWidgets import QFrame, QVBoxLayout, QLabel


class MetricCard(QFrame):
    def __init__(self, title="", value="", parent=None):
        super().__init__(parent)
        self.setObjectName("panel")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(10)
        self.title_label = QLabel(title)
        self.title_label.setObjectName("subtitle")
        self.title_label.setWordWrap(True)
        self.value_label = QLabel(str(value))
        self.value_label.setObjectName("value")
        self.value_label.setWordWrap(True)
        layout.addWidget(self.title_label)
        layout.addWidget(self.value_label)

    def set_value(self, value):
        self.value_label.setText(str(value))
