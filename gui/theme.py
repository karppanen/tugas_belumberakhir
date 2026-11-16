from PySide6.QtGui import QFont, QPalette, QColor

STYLE = """
QWidget { color: #dbe6f5; font-family: 'Segoe UI'; font-size: 13px; }
QMainWindow, QStackedWidget, QScrollArea { background: #0c1422; }
QLabel { background: transparent; border: none; padding: 0; }
QWidget#sidebar { background: #101c2e; border-right: 1px solid #24344c; }
QFrame#panel, QWidget#panel { background: #132137; border: 1px solid #263952; border-radius: 14px; }
QLabel#eyebrow { color: #55d7c0; font-size: 11px; font-weight: 700; }
QLabel#title { font-size: 28px; font-weight: 700; color: #f2f6fc; }
QLabel#subtitle { color: #9eafc6; font-size: 13px; }
QLabel#section { font-size: 16px; font-weight: 600; color: #f2f6fc; }
QLabel#value { font-size: 26px; font-weight: 700; color: #f2f6fc; }
QLabel#badge { color: #55d7c0; background: #173d40; border-radius: 6px; padding: 6px 10px; }
QPushButton { background: #203550; border: 1px solid #6884a6; border-radius: 8px; padding: 10px 16px; color: #e7effb; font-weight: 600; }
QPushButton:hover { background: #2b4564; border-color: #8caacb; }
QPushButton:pressed { background: #172a42; }
QPushButton:disabled { background: #192638; border-color: #24344c; color: #93a3b8; }
QPushButton#primary { background: #51d5bd; color: #092a2a; border: 1px solid #51d5bd; }
QPushButton#primary:hover { background: #7ae7d2; }
QPushButton#primary:disabled { background: #223f43; color: #a8c0c2; border-color: #223f43; }
QPushButton#danger { background: #422c3b; color: #ffb6c3; border-color: #765064; }
QPushButton#danger:disabled { background: #192638; color: #93a3b8; border-color: #24344c; }
QPushButton#nav { text-align: left; background: transparent; border: none; padding: 13px 14px; color: #a3b5cd; font-weight: 500; }
QPushButton#nav:hover { background: #1b2d46; color: white; }
QPushButton#nav:checked { background: #1e4148; color: #7ee8d4; font-weight: 700; }
QProgressBar { background: #22334b; border: none; border-radius: 4px; height: 8px; color: #a8b8cd; }
QProgressBar::chunk { background: #51d5bd; border-radius: 4px; }
QSlider::groove:horizontal { height: 6px; background: #293c54; border-radius: 3px; }
QSlider::sub-page:horizontal { background: #51d5bd; border-radius: 3px; }
QSlider::handle:horizontal { background: #74e2cc; width: 14px; margin: -4px 0; border-radius: 7px; }
QComboBox { background: #192c43; color: #e4edf9; border: 1px solid #5a789b; border-radius: 6px; padding: 8px; }
QComboBox QAbstractItemView { background: #192c43; color: #e4edf9; selection-background-color: #2a5961; }
QScrollArea { border: none; }
QScrollBar:vertical { background: #111d2f; width: 8px; margin: 0; }
QScrollBar::handle:vertical { background: #3d526e; min-height: 24px; border-radius: 4px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QToolTip { background: #203550; color: white; border: 1px solid #526a87; padding: 6px; }
"""


def apply_theme(app):
    app.setStyle("Fusion")
    palette = QPalette()
    palette.setColor(QPalette.Window, QColor("#0c1422"))
    palette.setColor(QPalette.WindowText, QColor("#dbe6f5"))
    palette.setColor(QPalette.Base, QColor("#132137"))
    palette.setColor(QPalette.Text, QColor("#dbe6f5"))
    palette.setColor(QPalette.Button, QColor("#203550"))
    palette.setColor(QPalette.ButtonText, QColor("#dbe6f5"))
    app.setPalette(palette)
    app.setFont(QFont("Segoe UI", 10))
    app.setStyleSheet(STYLE)
