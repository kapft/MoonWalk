# MoonWalk application entry point.
import sys

from PySide6.QtGui import QFont, QIcon
from PySide6.QtWidgets import QApplication

from moonwalk.config import ICON_FILE
from moonwalk.icons import load_fonts
from moonwalk.main_window import MainWindow


def main():
    app = QApplication(sys.argv)
    app.setWindowIcon(QIcon(str(ICON_FILE)))
    families = load_fonts()
    font = app.font()
    if families:
        font.setFamily(families[0])
    font.setPointSize(10)
    app.setFont(font)
    win = MainWindow()
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
