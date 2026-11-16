from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame, QPushButton
from PySide6.QtCore import Signal
from gui.widgets.metric_card import MetricCard
from src.dataset.dataset_info import get_dataset_info
from config.config import MODEL_PATH, project_path


class HomePage(QWidget):
    navigate = Signal(int)

    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 28, 30, 28)
        layout.setSpacing(18)
        eyebrow = QLabel("OVERVIEW  /  HAND GESTURE CONTROLLER")
        eyebrow.setObjectName("eyebrow")
        layout.addWidget(eyebrow)
        title = QLabel("Kendali dimulai dari gerakan.")
        title.setObjectName("title")
        layout.addWidget(title)
        desc = QLabel("Kumpulkan citra, tinjau model, dan kendalikan media dengan enam gesture statis.")
        desc.setObjectName("subtitle")
        desc.setWordWrap(True)
        layout.addWidget(desc)
        metrics = QHBoxLayout()
        self.total_card = MetricCard("Citra dataset", "0")
        self.class_card = MetricCard("Kelas gesture", "6")
        self.model_card = MetricCard("File model", "Belum tersedia")
        for card in (self.total_card, self.class_card, self.model_card):
            metrics.addWidget(card)
        layout.addLayout(metrics)
        hero = QFrame()
        hero.setObjectName("panel")
        hero_layout = QVBoxLayout(hero)
        hero_layout.setContentsMargins(24, 22, 24, 22)
        hero_layout.setSpacing(12)
        tag = QLabel("LIVE CONTROLLER")
        tag.setObjectName("eyebrow")
        hero_layout.addWidget(tag)
        heading = QLabel("Enam gesture. Kontrol tanpa sentuhan.")
        heading.setObjectName("section")
        hero_layout.addWidget(heading)
        body = QLabel("Preview kamera, confidence prediksi, dan status validasi dalam satu layar.\nKendali dapat diaktifkan setelah kamera dan model siap.")
        body.setObjectName("subtitle")
        body.setWordWrap(True)
        hero_layout.addWidget(body)
        actions = QHBoxLayout()
        primary = QPushButton("Buka sistem kendali  >")
        primary.setObjectName("primary")
        primary.clicked.connect(lambda: self.navigate.emit(4))
        secondary = QPushButton("Kumpulkan dataset")
        secondary.clicked.connect(lambda: self.navigate.emit(1))
        actions.addWidget(primary)
        actions.addWidget(secondary)
        actions.addStretch()
        hero_layout.addLayout(actions)
        layout.addWidget(hero)
        title = QLabel("Alur pengenalan")
        title.setObjectName("section")
        layout.addWidget(title)
        flow = QHBoxLayout()
        for number, name, detail in [
            ("01", "Kamera", "Ambil frame tangan"),
            ("02", "Deteksi & ROI", "Temukan area tangan"),
            ("03", "CNN", "Klasifikasi gesture"),
            ("04", "Validasi", "Confidence & stabilitas"),
            ("05", "Perintah", "Kontrol aplikasi media"),
        ]:
            card = QFrame()
            card.setObjectName("panel")
            box = QVBoxLayout(card)
            box.setContentsMargins(14, 16, 14, 16)
            label = QLabel(number)
            label.setObjectName("eyebrow")
            box.addWidget(label)
            label = QLabel(name)
            label.setStyleSheet("font-weight: 600;")
            box.addWidget(label)
            label = QLabel(detail)
            label.setWordWrap(True)
            label.setObjectName("subtitle")
            box.addWidget(label)
            flow.addWidget(card, 1)
        layout.addLayout(flow)
        self.readiness = QLabel()
        self.readiness.setWordWrap(True)
        self.readiness.setObjectName("subtitle")
        layout.addWidget(self.readiness)
        layout.addStretch()
        self.refresh()

    def refresh(self):
        info = get_dataset_info()
        ready = project_path(MODEL_PATH).is_file()
        self.total_card.set_value(f"{info['total_images']:,}")
        self.class_card.set_value(str(info["total_classes"]))
        self.model_card.set_value("Tersedia" if ready else "Belum tersedia")
        self.readiness.setText("Model tersedia. Validitas model diperiksa saat membuka kamera." if ready else "Mulai dari dataset: kumpulkan citra setiap gesture, lalu latih dan evaluasi model untuk mengaktifkan kendali.")
