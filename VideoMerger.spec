# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec for VideoMerger (one-folder, windowed)."""
import os

block_cipher = None

# Bundle the FFmpeg binaries into a "bin" subfolder of the build.
binaries = []
for exe in ("ffmpeg.exe", "ffprobe.exe"):
    path = os.path.join("bin", exe)
    if os.path.exists(path):
        binaries.append((path, "bin"))

a = Analysis(
    ["app.py"],
    pathex=[],
    binaries=binaries,
    datas=[],
    hiddenimports=[],
    hookspath=[],
    runtime_hooks=[],
    excludes=[
        # Trim unused heavy Qt modules to shrink the build.
        "PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets",
        "PySide6.Qt3DCore", "PySide6.QtCharts", "PySide6.QtDataVisualization",
        "PySide6.QtQuick", "PySide6.QtQml", "PySide6.QtNetwork",
        "tkinter", "unittest", "pydoc",
    ],
    cipher=block_cipher,
    noarchive=False,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="VideoMerger",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,                       # windowed GUI app (no console)
    icon="src/assets/app.ico" if os.path.exists("src/assets/app.ico") else None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=False,
    name="VideoMerger",
)
