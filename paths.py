"""Where things live, both when running from source and when packaged.

resource_path()  -> read-only files shipped with the app (assets, images)
user_data_dir()  -> writable per-user folder (logs, settings) in %APPDATA%\\Goli
"""
import os
import sys

APP_NAME = "Goli"


def is_frozen():
    return bool(getattr(sys, "frozen", False))


def bundle_dir():
    if is_frozen():
        return getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


def resource_path(*parts):
    return os.path.join(bundle_dir(), *parts)


def user_data_dir():
    base = os.environ.get("APPDATA") or os.path.join(os.path.expanduser("~"), ".config")
    path = os.path.join(base, APP_NAME)
    os.makedirs(path, exist_ok=True)
    return path
