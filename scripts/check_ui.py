"""Render all pages without opening a camera or sending media keys."""
import os
import sys
from pathlib import Path

os.environ['QT_QPA_PLATFORM'] = 'offscreen'
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QFontDatabase
from gui.theme import apply_theme
from gui.main_window import MainWindow
from config.config import project_path


def main():
    app = QApplication.instance() or QApplication([])
    # The Windows offscreen platform does not discover system fonts itself.
    for name in ('segoeui.ttf', 'segoeuib.ttf', 'seguisb.ttf'):
        font = Path(os.environ.get('WINDIR', 'C:/Windows')) / 'Fonts' / name
        if font.exists():
            QFontDatabase.addApplicationFont(str(font))
    apply_theme(app)
    window = MainWindow()
    window.show()
    folder = project_path('outputs/screenshots')
    folder.mkdir(parents=True, exist_ok=True)
    for width, height in [(1280, 820), (980, 640)]:
        window.resize(width, height)
        for index, name in enumerate(['home', 'dataset', 'preprocessing', 'evaluation', 'controller', 'about']):
            window.sidebar._on_item_click(index)
            app.processEvents()
            app.processEvents()
            window.grab().save(str(folder / f'{name}-{width}.png'))
            if name == 'controller':
                window.controller_page.grab().save(str(folder / f'controller-full-{width}.png'))
            scroll = window.pages.currentWidget()
            print(name, width, 'horizontal overflow:', scroll.horizontalScrollBar().maximum())
    window.close()
    app.processEvents()
    print('UI render complete')


if __name__ == '__main__':
    main()
