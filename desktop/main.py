import sys
from PyQt6.QtCore import QUrl
from PyQt6.QtWidgets import QApplication, QMainWindow
from PyQt6.QtWebEngineWidgets import QWebEngineView

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Учет кадров предприятия")
        self.resize(1280, 800)
        view = QWebEngineView()
        view.setUrl(QUrl("http://127.0.0.1:8000"))
        self.setCentralWidget(view)

app = QApplication(sys.argv)
window = MainWindow()
window.show()
sys.exit(app.exec())
