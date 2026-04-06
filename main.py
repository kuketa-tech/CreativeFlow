# main.py — точка входа
import sys

from PyQt6.QtWidgets import QApplication, QMainWindow
from PyQt6.QtGui import QColor

from palette import BG, TEXT
from feed import FeedView


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("CreativeFlow")
        self.setMinimumSize(1000, 680); self.resize(1300, 840)
        self.setStyleSheet(f"background:{BG};")
        self.setCentralWidget(FeedView())


def main():
    app = QApplication(sys.argv); app.setStyle("Fusion")
    pal = app.palette()
    pal.setColor(pal.ColorRole.Window,     QColor(BG))
    pal.setColor(pal.ColorRole.WindowText, QColor(TEXT))
    app.setPalette(pal)
    w = MainWindow(); w.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
