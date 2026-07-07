import sys
from pathlib import Path

import webview

from app_full import HTML_PAGE


BASE_DIR = Path(__file__).resolve().parent
if getattr(sys, "_MEIPASS", None):
    BASE_DIR = Path(sys._MEIPASS)
HTML_FILE = BASE_DIR / "Proyecto-Inversion.html"


def load_html_content() -> str:
    if HTML_FILE.exists():
        return HTML_FILE.read_text(encoding="utf-8")
    return HTML_PAGE


def main() -> None:
    html_content = load_html_content()
    webview.create_window(
        title="Analizador de Inventario",
        url="data:text/html;charset=utf-8," + html_content,
        width=1500,
        height=1000,
        resizable=True,
        fullscreen=False,
    )

    webview.start(debug=False)


if __name__ == "__main__":
    main()
