"""Merge two or more video files, choosing the best strategy automatically.

Strategy:
  * If every clip shares the same codec/resolution/fps/audio layout -> use the
    fast ``concat`` demuxer with stream copy (instant, lossless).
  * Otherwise -> re-encode through the ``concat`` filter, normalizing every clip
    to a common resolution / fps / codec so the join is seamless.

Progress is reported via a callback receiving a float in [0.0, 1.0].
"""
from __future__ import annotations

import os
import re
import subprocess
import tempfile
from typing import Callable, Iterable

from .ffmpeg_paths import ffmpeg_path
from .probe import MediaInfo, probe

_NO_WINDOW = 0x08000000  # CREATE_NO_WINDOW
ProgressCb = Callable[[float], None]
LogCb = Callable[[str], None]


def _all_uniform(infos: list[MediaInfo]) -> bool:
    """True when clips can be concatenated without re-encoding."""
    if len(infos) < 2:
        return True
    first = infos[0].signature
    return all(i.signature == first for i in infos) and all(i.has_video for i in infos)


def _target_params(infos: list[MediaInfo]) -> tuple[int, int, float]:
    """Pick a common resolution/fps for re-encoding (largest area, highest fps)."""
    width = max((i.width for i in infos if i.width), default=1920)
    height = max((i.height for i in infos if i.height), default=1080)
    # Keep dimensions even (required by yuv420p / libx264).
    width -= width % 2
    height -= height % 2
    fps = max((i.fps for i in infos if i.fps), default=30.0)
    return width, height, round(fps, 3)


def _build_copy_cmd(paths: list[str], list_file: str, output: str) -> list[str]:
    return [
        ffmpeg_path(), "-y",
        "-f", "concat", "-safe", "0",
        "-i", list_file,
        "-c", "copy",
        "-movflags", "+faststart",
        "-progress", "pipe:1", "-nostats",
        output,
    ]


def _build_reencode_cmd(infos: list[MediaInfo], output: str) -> list[str]:
    w, h, fps = _target_params(infos)
    cmd = [ffmpeg_path(), "-y"]
    for info in infos:
        cmd += ["-i", info.path]

    parts: list[str] = []
    concat_inputs: list[str] = []
    for idx, info in enumerate(infos):
        # Scale with letterbox padding so mixed aspect ratios stay seamless.
        parts.append(
            f"[{idx}:v:0]scale={w}:{h}:force_original_aspect_ratio=decrease,"
            f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={fps},format=yuv420p[v{idx}]"
        )
        if info.has_audio:
            parts.append(f"[{idx}:a:0]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo[a{idx}]")
        else:
            # Synthesize silent audio matching the clip duration so concat stays aligned.
            parts.append(
                f"anullsrc=channel_layout=stereo:sample_rate=48000,atrim=0:{max(info.duration, 0.04)}[a{idx}]"
            )
        concat_inputs.append(f"[v{idx}][a{idx}]")

    n = len(infos)
    parts.append(f"{''.join(concat_inputs)}concat=n={n}:v=1:a=1[outv][outa]")
    filtergraph = ";".join(parts)

    cmd += [
        "-filter_complex", filtergraph,
        "-map", "[outv]", "-map", "[outa]",
        "-c:v", "libx264", "-preset", "medium", "-crf", "20",
        "-c:a", "aac", "-b:a", "192k",
        "-movflags", "+faststart",
        "-progress", "pipe:1", "-nostats",
        output,
    ]
    return cmd


def _write_concat_list(paths: list[str]) -> str:
    fd, name = tempfile.mkstemp(suffix=".txt", prefix="vm_concat_")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        for p in paths:
            # Absolute path with forward slashes: the concat demuxer resolves
            # relative entries against the list file's own directory, not cwd.
            abs = os.path.abspath(p).replace("\\", "/")
            safe = abs.replace("'", "'\\''")
            f.write(f"file '{safe}'\n")
    return name


_TIME_RE = re.compile(r"out_time_ms=(\d+)")


def _run_with_progress(cmd: list[str], total_seconds: float,
                       progress: ProgressCb | None, log: LogCb | None) -> None:
    if log:
        log("Running: " + " ".join(cmd))
    proc = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
        creationflags=_NO_WINDOW,
    )
    total_us = max(total_seconds, 0.001) * 1_000_000
    assert proc.stdout is not None
    for line in proc.stdout:
        line = line.strip()
        m = _TIME_RE.search(line)
        if m and progress:
            done = min(int(m.group(1)) / total_us, 0.999)
            progress(done)
        elif log and line and not line.startswith(("out_time", "frame=", "fps=", "bitrate=", "total_size", "speed", "progress=")):
            log(line)
    proc.wait()
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg exited with code {proc.returncode}")
    if progress:
        progress(1.0)


def merge_videos(paths: Iterable[str], output: str,
                 progress: ProgressCb | None = None,
                 log: LogCb | None = None,
                 force_reencode: bool = False) -> str:
    """Merge ``paths`` (in order) into ``output``. Returns the output path."""
    paths = list(paths)
    if len(paths) < 2:
        raise ValueError("Need at least two videos to merge.")
    for p in paths:
        if not os.path.isfile(p):
            raise FileNotFoundError(p)

    if log:
        log(f"Probing {len(paths)} clip(s)...")
    infos = [probe(p) for p in paths]
    total = sum(i.duration for i in infos)

    uniform = _all_uniform(infos)
    list_file = None
    try:
        if uniform and not force_reencode:
            if log:
                log("All clips match -> fast stream-copy merge (lossless).")
            list_file = _write_concat_list(paths)
            cmd = _build_copy_cmd(paths, list_file, output)
        else:
            if log:
                reason = "forced" if force_reencode else "clips differ"
                w, h, fps = _target_params(infos)
                log(f"Re-encoding ({reason}) -> normalizing to {w}x{h} @ {fps}fps.")
            cmd = _build_reencode_cmd(infos, output)
        _run_with_progress(cmd, total, progress, log)
    finally:
        if list_file and os.path.exists(list_file):
            os.remove(list_file)

    if log:
        log(f"Done -> {output}")
    return output
