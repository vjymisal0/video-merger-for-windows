"""Locate the bundled ffmpeg / ffprobe binaries.

Resolution order:
1. Frozen build (PyInstaller): binaries sit next to the executable in ``bin/``.
2. Dev run: ``<repo>/bin/ffmpeg.exe`` relative to this file.
3. Fallback: whatever is on PATH (so the app still runs if a system ffmpeg
   exists and the bundle is missing).
"""
from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path


def _candidate_dirs() -> list[Path]:
    dirs: list[Path] = []
    if getattr(sys, "frozen", False):
        # PyInstaller: bundled datas live under sys._MEIPASS (the _internal dir
        # for one-folder builds). Also check next to the executable.
        meipass = getattr(sys, "_MEIPASS", None)
        if meipass:
            dirs += [Path(meipass) / "bin", Path(meipass)]
        exe_dir = Path(sys.executable).parent
        dirs += [exe_dir / "bin", exe_dir]
    # Dev layout: repo_root/bin  (this file is repo_root/src/core/ffmpeg_paths.py)
    repo_root = Path(__file__).resolve().parents[2]
    dirs.append(repo_root / "bin")
    return dirs


def _find(name: str) -> str:
    exe = name + (".exe" if os.name == "nt" else "")
    for d in _candidate_dirs():
        p = d / exe
        if p.is_file():
            return str(p)
    # Fall back to PATH.
    found = shutil.which(name)
    if found:
        return found
    raise FileNotFoundError(
        f"Could not find '{exe}'. Place a static build in the project 'bin/' folder."
    )


def ffmpeg_path() -> str:
    return _find("ffmpeg")


def ffprobe_path() -> str:
    return _find("ffprobe")
