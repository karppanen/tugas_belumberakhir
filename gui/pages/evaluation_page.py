from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QGridLayout, QGroupBox, QScrollArea, QFileDialog, QSizePolicy
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QPixmap
from gui.widgets.metric_card import MetricCard
from pathlib import Path
import json
from config.config import EVALUATION_DIR, project_path


class EvaluationPage(QWidget):
    def __init__(self):
        super().__init__()
        self._init_ui()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(20, 20, 20, 20)

        header = QLabel("Evaluasi Model")
        header.setFont(QFont("Segoe UI", 18, QFont.Bold))
        header.setStyleSheet("font-size: 28px; color: white; background: transparent; border: none; padding: 0;")
        main_layout.addWidget(header)

        desc = QLabel("Evaluasi performa model klasifikasi hand gesture")
        desc.setFont(QFont("Segoe UI", 10))
        desc.setStyleSheet("color: #9eafc6; background: transparent; border: none; padding: 0;")
        main_layout.addWidget(desc)

        main_layout.addSpacing(10)

        metrics_layout = QHBoxLayout()

        self.accuracy_card = MetricCard("Accuracy", "-")
        self.precision_card = MetricCard("Precision", "-")
        self.recall_card = MetricCard("Recall", "-")
        self.f1_card = MetricCard("F1-Score", "-")

        metrics_layout.addWidget(self.accuracy_card)
        metrics_layout.addWidget(self.precision_card)
        metrics_layout.addWidget(self.recall_card)
        metrics_layout.addWidget(self.f1_card)

        main_layout.addLayout(metrics_layout)

        main_layout.addSpacing(10)

        content_layout = QHBoxLayout()

        conf_matrix_widget = QWidget()
        conf_matrix_widget.setObjectName("panel")
        conf_matrix_widget.setAttribute(Qt.WA_StyledBackground, True)
        conf_matrix_widget.setStyleSheet(
            "QWidget#panel { background-color: #132137; border-radius: 12px; "
            "border: 1px solid #263952; }"
        )
        conf_layout = QVBoxLayout(conf_matrix_widget)
        conf_title = QLabel("Confusion Matrix")
        conf_title.setFont(QFont("Segoe UI", 12, QFont.Bold))
        conf_title.setStyleSheet("color: white; background: transparent; border: none; padding: 0;")
        conf_layout.addWidget(conf_title)

        self.conf_matrix_label = QLabel()
        self.conf_matrix_label.setAlignment(Qt.AlignCenter)
        self.conf_matrix_label.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
        self.conf_matrix_label.setMinimumSize(280, 240)
        self.conf_matrix_label.setStyleSheet(
            "background-color: #192c43; border-radius: 8px; color: #9eafc6; "
            "font-size: 13px;"
        )
        self.conf_matrix_label.setText(
            "Confusion matrix akan ditampilkan\nsetelah model dievaluasi"
        )
        conf_layout.addWidget(self.conf_matrix_label, 1)
        content_layout.addWidget(conf_matrix_widget, 2)

        report_widget = QWidget()
        report_widget.setObjectName("panel")
        report_widget.setAttribute(Qt.WA_StyledBackground, True)
        report_widget.setStyleSheet(
            "QWidget#panel { background-color: #132137; border-radius: 12px; "
            "border: 1px solid #263952; }"
        )
        report_layout = QVBoxLayout(report_widget)
        report_title = QLabel("Classification Report")
        report_title.setFont(QFont("Segoe UI", 12, QFont.Bold))
        report_title.setStyleSheet("color: white; background: transparent; border: none; padding: 0;")
        report_layout.addWidget(report_title)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("background: transparent; border: none; padding: 0; border: none;")

        self.report_label = QLabel()
        self.report_label.setFont(QFont("Consolas", 9))
        self.report_label.setStyleSheet(
            "color: #b3c2d6; background: #192c43; border-radius: 8px; padding: 12px;"
        )
        self.report_label.setText(
            "Classification report akan ditampilkan\nsetelah model dievaluasi"
        )
        self.report_label.setWordWrap(False)
        self.report_label.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        scroll.setWidget(self.report_label)
        report_layout.addWidget(scroll)
        content_layout.addWidget(report_widget, 1)

        main_layout.addLayout(content_layout, 1)

        footer_layout = QHBoxLayout()
        footer_layout.addStretch()

        self.btn_load_report = QPushButton("  Muat Laporan")
        self.btn_load_report.setFont(QFont("Segoe UI", 10))
        self.btn_load_report.setCursor(Qt.PointingHandCursor)
        self.btn_load_report.clicked.connect(self._load_evaluation)
        footer_layout.addWidget(self.btn_load_report)

        main_layout.addLayout(footer_layout)

    def _load_evaluation(self):
        try:
            self._read_evaluation()
        except (OSError, ValueError, TypeError, AttributeError) as exc:
            for card in (self.accuracy_card, self.precision_card, self.recall_card, self.f1_card):
                card.set_value("-")
            self.report_label.setText(f"Laporan tidak dapat dimuat: {exc}")

    def _read_evaluation(self):
        for card in (self.accuracy_card, self.precision_card, self.recall_card, self.f1_card):
            card.set_value("-")
        self.conf_matrix_label.setText("Confusion matrix belum tersedia")
        eval_dir = project_path(EVALUATION_DIR)
        if not eval_dir.exists():
            self.report_label.setText(f"Direktori {EVALUATION_DIR} tidak ditemukan.\nJalankan evaluasi terlebih dahulu.")
            return

        conf_path = eval_dir / "confusion_matrix.png"
        report_path = eval_dir / "classification_report.txt"
        metrics_path = eval_dir / "evaluation.json"

        if conf_path.exists():
            pixmap = QPixmap(str(conf_path))
            scaled = pixmap.scaled(
                self.conf_matrix_label.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation
            )
            self.conf_matrix_label.setPixmap(scaled)

        if metrics_path.exists():
            with open(metrics_path) as f:
                metrics = json.load(f)
            for key, card in [("accuracy", self.accuracy_card), ("precision", self.precision_card),
                              ("recall", self.recall_card), ("f1_score", self.f1_card)]:
                value = metrics.get(key)
                if value is None:
                    card.set_value("-")
                elif isinstance(value, (int, float)) and 0 <= value <= 1:
                    card.set_value(f"{value:.2%}")
                else:
                    raise ValueError(f"Metrik {key} tidak valid")

        if report_path.exists():
            with open(report_path, encoding="utf-8") as f:
                content = f.read()
            self.report_label.setText(content)
        else:
            self.report_label.setText(
                "classification_report.txt tidak ditemukan.\nJalankan: python scripts/evaluate.py"
            )
