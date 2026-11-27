# -*- mode: python ; coding: utf-8 -*-
# Build with:   pyinstaller goli.spec --noconfirm
# Result:       dist/Goli/Goli.exe   (a folder - ship the whole folder via the installer)
import os
from PyInstaller.utils.hooks import collect_all

CONSOLE = False         # set True for one build to see errors in a console window
USE_MEDIAPIPE = False   # True = better face detection, but ~300 MB bigger and fiddlier

datas = []
binaries = []
hiddenimports = [
    "AppState", "AIEngine", "FaceTracker", "SpeechEngine", "STTEngine",
    "StartScreen", "PersonalityWindow", "ScenarioWindow", "MainIn",
    "WebSearcher", "config", "paths", "user_settings",
    # Third-party pieces PyInstaller sometimes misses.
    "win32com.client", "win32com.server", "pythoncom", "pywintypes",
    "keyring.backends.Windows",
]

# Image folders (config.py also accepts the misspelt 'assests', so include whichever exists).
for folder in ("assets", "assests"):
    asset_path = os.path.join("gui", folder)
    if os.path.isdir(asset_path):
        datas.append((asset_path, folder))

for pkg in ("speech_recognition", "certifi"):
    d, b, h = collect_all(pkg)
    datas += d
    binaries += b
    hiddenimports += h

excludes = ["tkinter", "pytest", "IPython", "scipy", "pandas", "torch", "tensorflow"]
if USE_MEDIAPIPE:
    d, b, h = collect_all("mediapipe")
    datas += d
    binaries += b
    hiddenimports += h
else:
    excludes += ["mediapipe", "matplotlib", "sounddevice"]

a = Analysis(
    ["main.py"],
    pathex=["gui", "."],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    runtime_hooks=[],
    excludes=excludes,
    noarchive=False,
)
pyz = PYZ(a.pure)

exe_kwargs = {}
if os.path.exists("assets/goli.ico"):
    exe_kwargs["icon"] = "assets/goli.ico"

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="Goli",
    console=CONSOLE,
    upx=False,
    **exe_kwargs,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name="Goli",
)
