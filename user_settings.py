"""Stores the user's own API key outside the app, plus a small dialog to enter it.

Lookup order for a key:
  1. environment variable (handy for development)
  2. Windows Credential Manager via `keyring`
  3. settings.json in %APPDATA%\\Goli   (fallback if keyring is unavailable)

No key is ever bundled with the app.
"""
import json
import os
import threading

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QCheckBox, QDialog, QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout,
)

from paths import user_data_dir

try:
    import keyring
    _HAS_KEYRING = True
except Exception:
    keyring = None
    _HAS_KEYRING = False

_SERVICE = "Goli"
_SETTINGS_FILE = os.path.join(user_data_dir(), "settings.json")
_lock = threading.Lock()

GROQ_KEYS_URL = "https://console.groq.com/keys"
GROQ_BASE_URL = "https://api.groq.com/openai/v1"


# ---------------------------------------------------------------- storage
def _read_file():
    try:
        with open(_SETTINGS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _write_file(data):
    tmp = _SETTINGS_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    os.replace(tmp, _SETTINGS_FILE)


def get_secret(name):
    """Return the stored secret called `name`, or '' if there is none."""
    value = os.getenv(name)
    if value and value.strip():
        return value.strip()

    if _HAS_KEYRING:
        try:
            value = keyring.get_password(_SERVICE, name)
            if value and value.strip():
                return value.strip()
        except Exception:
            pass

    with _lock:
        return (_read_file().get("secrets", {}).get(name) or "").strip()


def set_secret(name, value):
    """Save (or, with an empty value, remove) a secret."""
    value = (value or "").strip()
    in_keyring = False

    if _HAS_KEYRING:
        try:
            if value:
                keyring.set_password(_SERVICE, name, value)
            else:
                try:
                    keyring.delete_password(_SERVICE, name)
                except Exception:
                    pass
            in_keyring = True
        except Exception:
            in_keyring = False

    with _lock:
        data = _read_file()
        secrets = data.setdefault("secrets", {})
        if value and not in_keyring:
            secrets[name] = value
        else:
            secrets.pop(name, None)
        _write_file(data)


def has_groq_key():
    return bool(get_secret("GROQ_API_KEY"))


# ---------------------------------------------------------------- key check
def check_groq_key(key):
    """Blocking check. Returns (ok, message). Call from a worker thread."""
    try:
        from openai import AuthenticationError, OpenAI
        client = OpenAI(api_key=key, base_url=GROQ_BASE_URL, timeout=10, max_retries=0)
        client.models.list()
        return True, "Key works!"
    except AuthenticationError:
        return False, "Groq rejected that key. Check that you copied all of it."
    except Exception as e:
        return False, f"Could not reach Groq ({type(e).__name__}). Check your internet connection."


# ---------------------------------------------------------------- dialog
class ApiKeyDialog(QDialog):
    _test_done = pyqtSignal(bool, str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Connect Goli to Groq")
        self.setModal(True)
        self.setMinimumWidth(540)
        self._pending_key = ""

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        intro = QLabel(
            "Goli uses Groq to think and to understand your voice.<br>"
            f"Create your own key at <a href='{GROQ_KEYS_URL}'>console.groq.com/keys</a> "
            "and paste it below. It is stored on this computer only."
        )
        intro.setTextFormat(Qt.TextFormat.RichText)
        intro.setOpenExternalLinks(True)
        intro.setWordWrap(True)
        layout.addWidget(intro)

        self.key_edit = QLineEdit()
        self.key_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.key_edit.setPlaceholderText("gsk_...")
        self.key_edit.returnPressed.connect(self._save)
        layout.addWidget(self.key_edit)

        self.show_box = QCheckBox("Show key")
        self.show_box.toggled.connect(
            lambda on: self.key_edit.setEchoMode(
                QLineEdit.EchoMode.Normal if on else QLineEdit.EchoMode.Password
            )
        )
        layout.addWidget(self.show_box)

        self.status = QLabel("")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)

        buttons = QHBoxLayout()
        buttons.addStretch()
        self.skip_btn = QPushButton("Skip for now")
        self.save_btn = QPushButton("Save && test")
        self.save_btn.setDefault(True)
        self.skip_btn.clicked.connect(self.reject)
        self.save_btn.clicked.connect(self._save)
        buttons.addWidget(self.skip_btn)
        buttons.addWidget(self.save_btn)
        layout.addLayout(buttons)

        self._test_done.connect(self._on_test_done)

        existing = get_secret("GROQ_API_KEY")
        if existing:
            self.status.setText("A key is already saved. Paste a new one to replace it.")

    def _set_status(self, text, error=False):
        self.status.setStyleSheet("color: #B00020;" if error else "color: #2E4057;")
        self.status.setText(text)

    def _save(self):
        key = self.key_edit.text().strip()
        if not key:
            self._set_status("Please paste your key first.", error=True)
            return
        self._pending_key = key
        self.save_btn.setEnabled(False)
        self._set_status("Checking your key...")
        threading.Thread(
            target=lambda: self._test_done.emit(*check_groq_key(key)), daemon=True
        ).start()

    def _on_test_done(self, ok, message):
        self.save_btn.setEnabled(True)
        if ok:
            set_secret("GROQ_API_KEY", self._pending_key)
            self.accept()
        else:
            self._set_status(message, error=True)


def ensure_api_key(parent=None):
    """Ask for a key on first run. Returns True if a key is available.

    If the user skips, Goli still starts (without AI replies or voice input).
    """
    if has_groq_key():
        return True
    ApiKeyDialog(parent).exec()
    return has_groq_key()
