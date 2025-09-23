import sys
from PyQt5.QtWidgets import QApplication
from ui.main_window import MainWindow
from PyQt5.QtGui import QIcon
from pathlib import Path   
from core.utils import get_base_path



if __name__ == '__main__':
    """
    Main entry point for the application.
    """
    app = QApplication(sys.argv)

    base_path = get_base_path()
    icon_path = base_path / 'app_icon.ico'
    if icon_path.exists():
        app.setWindowIcon(QIcon(str(icon_path)))

    # Always launch in normal batch converter mode
    window = MainWindow()
    
    window.show()
    sys.exit(app.exec_())