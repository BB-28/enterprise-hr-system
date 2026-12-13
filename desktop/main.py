import os
import sys
from html import escape
from pathlib import Path

from dotenv import load_dotenv
from PyQt6.QtCore import QUrl
from PyQt6.QtWidgets import QApplication, QMainWindow
from PyQt6.QtWebEngineWidgets import QWebEngineView


ROOT_DIR = Path(__file__).resolve().parents[1]
load_dotenv(ROOT_DIR / ".env")


def get_web_url() -> QUrl:
    """Return the configured web application URL."""
    raw_port = os.getenv("APP_PORT", "8000")
    try:
        port = int(raw_port)
    except ValueError:
        port = 8000
    url = QUrl(os.getenv("WEB_URL", f"http://127.0.0.1:{port}").strip())
    if url.scheme() not in {"http", "https"} or not url.host():
        raise ValueError("WEB_URL должен быть полным адресом, например http://127.0.0.1:8000")
    return url


class MainWindow(QMainWindow):
    def __init__(self, web_url: QUrl):
        super().__init__()
        self.web_url = web_url
        self.setWindowTitle("Учет кадров предприятия")
        self.resize(1280, 800)
        self.view = QWebEngineView()
        self.view.loadFinished.connect(self.on_load_finished)
        self.view.setUrl(self.web_url)
        self.setCentralWidget(self.view)

    def on_load_finished(self, success: bool) -> None:
        if success:
            return
        target = escape(self.web_url.toString())
        self.view.setHtml(
            "<!doctype html><html lang='ru'><meta charset='utf-8'>"
            "<meta name='viewport' content='width=device-width,initial-scale=1'>"
            "<body style='font:16px Arial,sans-serif;max-width:680px;margin:12vh auto;"
            "padding:24px;color:#1f2937;background:#f3f4f6'>"
            "<h2>Не удалось открыть систему учёта кадров</h2>"
            f"<p>Проверьте, что веб-сервер запущен по адресу <a href='{target}'>{target}</a>.</p>"
            "<p>Адрес desktop-клиента задаётся параметром <code>WEB_URL</code> в файле .env.</p>"
            "</body></html>",
            self.web_url,
        )


def main() -> None:
    app = QApplication(sys.argv)
    try:
        url = get_web_url()
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        raise SystemExit(2) from exc
    window = MainWindow(url)
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
