from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont


class AboutPage(QWidget):
    def __init__(self):
        super().__init__()
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 30, 30, 30)

        header = QLabel("Tentang")
        header.setFont(QFont("Segoe UI", 18, QFont.Bold))
        header.setStyleSheet("font-size: 28px; color: white; background: transparent; border: none; padding: 0;")
        layout.addWidget(header)

        layout.addSpacing(10)

        card = QWidget()
        card.setObjectName("panel")
        card.setAttribute(Qt.WA_StyledBackground, True)
        card.setStyleSheet(
            "QWidget#panel { background-color: #132137; border-radius: 12px; "
            "border: 1px solid #263952; }"
        )
        card_layout = QVBoxLayout(card)
        card_layout.setSpacing(16)

        title = QLabel("Hand Gesture Controller")
        title.setFont(QFont("Segoe UI", 20, QFont.Bold))
        title.setStyleSheet("font-size: 23px; color: #65dcc4; background: transparent; border: none; padding: 0;")
        title.setAlignment(Qt.AlignCenter)
        card_layout.addWidget(title)

        subtitle = QLabel("Sistem Klasifikasi Hand Gesture Statis\nMenggunakan Convolutional Neural Network")
        subtitle.setFont(QFont("Segoe UI", 11))
        subtitle.setStyleSheet("color: #b3c2d6; background: transparent; border: none; padding: 0;")
        subtitle.setAlignment(Qt.AlignCenter)
        subtitle.setWordWrap(True)
        card_layout.addWidget(subtitle)

        card_layout.addSpacing(10)

        info_items = [
            ("Metode", "Convolutional Neural Network (CNN)"),
            ("Arsitektur", "MobileNetV3Small (Transfer Learning)"),
            ("Deteksi Tangan", "MediaPipe Hands (Solutions API)"),
            ("Framework GUI", "PySide6"),
            ("Bahasa", "Python"),
            ("Jumlah Kelas", "6 Gesture Classes"),
        ]

        for label_text, value_text in info_items:
            row = QWidget()
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(0, 4, 0, 4)

            label = QLabel(label_text)
            label.setFont(QFont("Segoe UI", 10))
            label.setStyleSheet("color: #9eafc6; background: transparent; border: none; padding: 0; min-width: 150px;")
            row_layout.addWidget(label)

            value = QLabel(value_text)
            value.setFont(QFont("Segoe UI", 10))
            value.setStyleSheet("color: white; background: transparent; border: none; padding: 0; font-weight: bold;")
            row_layout.addWidget(value)

            card_layout.addWidget(row)

        card_layout.addSpacing(10)

        tech_title = QLabel("Teknologi")
        tech_title.setFont(QFont("Segoe UI", 12, QFont.Bold))
        tech_title.setStyleSheet("color: white; background: transparent; border: none; padding: 0;")
        card_layout.addWidget(tech_title)

        techs = [
            "TensorFlow / Keras", "OpenCV", "MediaPipe",
            "PySide6", "NumPy", "scikit-learn", "Matplotlib",
        ]

        tech_label = QLabel("  |  ".join(techs))
        tech_label.setFont(QFont("Segoe UI", 9))
        tech_label.setStyleSheet("color: #9eafc6; background: transparent; border: none; padding: 0;")
        tech_label.setWordWrap(True)
        card_layout.addWidget(tech_label)

        card_layout.addStretch()

        layout.addWidget(card, 1)
