"""Entry point for Goli.

Replaces the old main.py: no unused heavy imports (mediapipe, sounddevice, ...),
logging to a file (a windowed .exe has no console), and a first-run API-key prompt.
"""
import logging
import os
import sys
import threading
from logging.handlers import RotatingFileHandler

from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QApplication, QMessageBox

from paths import is_frozen, resource_path, user_data_dir

_error_dialog_shown = False


class _StreamToLog:
    """Lets existing print() calls end up in the log file when there is no console."""

    def write(self, message):
        message = message.strip()
        if message:
            logging.info(message)

    def flush(self):
        pass


def setup_logging():
    handlers = [
        RotatingFileHandler(
            os.path.join(user_data_dir(), "goli.log"),
            maxBytes=1_000_000, backupCount=2, encoding="utf-8",
        )
    ]
    if not is_frozen():
        handlers.append(logging.StreamHandler())
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        handlers=handlers,
    )
    if is_frozen():
        sys.stdout = sys.stderr = _StreamToLog()


def _excepthook(exc_type, exc, tb):
    global _error_dialog_shown
    logging.error("Unhandled exception", exc_info=(exc_type, exc, tb))
    if not _error_dialog_shown and QApplication.instance():
        _error_dialog_shown = True
        QMessageBox.warning(
            None, "Goli",
            "Something went wrong. Goli will try to carry on.\n\n"
            f"Details are in:\n{os.path.join(user_data_dir(), 'goli.log')}",
        )


def _thread_excepthook(args):
    logging.error(
        "Unhandled exception in thread %s", getattr(args.thread, "name", "?"),
        exc_info=(args.exc_type, args.exc_value, args.exc_traceback),
    )


def _apply_ui_scale():
    """The windows are laid out for a 2050x1100 canvas. On a smaller screen, shrink the
    whole UI so nothing is cut off. Qt reads QT_SCALE_FACTOR before the app starts.
    Set QT_SCALE_FACTOR yourself to override this."""
    if os.environ.get("QT_SCALE_FACTOR") or sys.platform != "win32":
        return
    try:
        import ctypes
        user32 = ctypes.windll.user32
        dpr = user32.GetDpiForSystem() / 96.0
        width = user32.GetSystemMetrics(0)    # screen width
        height = user32.GetSystemMetrics(1)   # screen height
        scale = min(width / (2050 * dpr), (height - 70 * dpr) / (1100 * dpr), 1.0)
        if scale < 0.98:
            os.environ["QT_SCALE_FACTOR"] = f"{max(scale, 0.4):.3f}"
    except Exception:
        pass


def main():
    setup_logging()
    sys.excepthook = _excepthook
    threading.excepthook = _thread_excepthook

    _apply_ui_scale()
    app = QApplication(sys.argv)
    app.setApplicationName("Goli")

    icon_path = resource_path("assets", "goli.ico")
    if os.path.exists(icon_path):
        app.setWindowIcon(QIcon(icon_path))

    # First run: ask for the user's own Groq key. Skipping is allowed.
    from user_settings import ensure_api_key
    ensure_api_key()

    from StartScreen import StartScreen
    window = StartScreen()
    window.showMaximized()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()