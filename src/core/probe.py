"""Inspect a media file with ffprobe and return a normalized summary."""
from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass
from fractions import Fraction

from .ffmpeg_paths import ffprobe_path

# Hide the console window when launched from a windowed (GUI) build.
_NO_WINDOW = 0x08000000  # subprocess.CREATE_NO_WINDOW (Windows only)


@dataclass
class MediaInfo:
    path: str
    duration: float          # seconds
    width: int
    height: int
    fps: float               # frames per second (rounded)
    vcodec: str              # video codec name, "" if none
    acodec: str              # audio codec name, "" if none
    sample_rate: int         # audio sample rate, 0 if none
    has_video: bool
    has_audio: bool

    @property
    def signature(self) -> tuple:
        """Clips with an identical signature can be merged without re-encoding."""
        return (
            self.vcodec,
            self.acodec,
            self.width,
            self.height,
            round(self.fps, 2),
            self.sample_rate,
            self.has_audio,
        )


def _to_fps(rate: str | None) -> float:
    if not rate or rate in ("0/0", "N/A"):
        return 0.0
    try:
        return float(Fraction(rate))
    except (ZeroDivisionError, ValueError):
        return 0.0


def probe(path: str) -> MediaInfo:
    cmd = [
        ffprobe_path(),
        "-v", "error",
        "-print_format", "json",
        "-show_format",
        "-show_streams",
        path,
    ]
    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        creationflags=_NO_WINDOW,
    )
    if result.returncode != 0:
        raise RuntimeError(f"ffprobe failed for {path}:\n{result.stderr.strip()}")

    data = json.loads(result.stdout)
    streams = data.get("streams", [])
    fmt = data.get("format", {})

    v = next((s for s in streams if s.get("codec_type") == "video"), None)
    a = next((s for s in streams if s.get("codec_type") == "audio"), None)

    duration = 0.0
    try:
        duration = float(fmt.get("duration", 0.0))
    except (TypeError, ValueError):
        pass

    return MediaInfo(
        path=path,
        duration=duration,
        width=int(v["width"]) if v else 0,
        height=int(v["height"]) if v else 0,
        fps=_to_fps(v.get("r_frame_rate")) if v else 0.0,
        vcodec=v.get("codec_name", "") if v else "",
        acodec=a.get("codec_name", "") if a else "",
        sample_rate=int(a.get("sample_rate", 0)) if a else 0,
        has_video=v is not None,
        has_audio=a is not None,
    )
