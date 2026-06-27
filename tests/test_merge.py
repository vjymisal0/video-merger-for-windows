"""Engine test suite for VideoMerger.

Generates synthetic clips with FFmpeg, then exercises the merge engine across
edge cases: uniform vs mixed, many clips, mixed containers/codecs, missing
audio, special characters in paths, and error handling.

Run directly (no pytest needed):
    python -m tests.test_merge
Or with pytest:
    pytest tests/test_merge.py
"""
from __future__ import annotations

import json
import os
import subprocess
import tempfile

from src.core import merge_videos, probe
from src.core.ffmpeg_paths import ffmpeg_path, ffprobe_path
from src.core.merge import _all_uniform

_NO_WINDOW = 0x08000000
_WORK = os.path.join(tempfile.gettempdir(), "vm_tests")
os.makedirs(_WORK, exist_ok=True)


# --------------------------------------------------------------------------- helpers
def _gen(name: str, *, dur: float, size: str, rate: int,
         vcodec: str = "libx264", acodec: str | None = "aac",
         sample_rate: int = 44100, container: str | None = None) -> str:
    """Generate a synthetic clip and return its path (cached)."""
    path = os.path.join(_WORK, name)
    if os.path.exists(path):
        return path
    cmd = [ffmpeg_path(), "-y",
           "-f", "lavfi", "-i", f"testsrc=duration={dur}:size={size}:rate={rate}"]
    if acodec:
        cmd += ["-f", "lavfi", "-i", f"sine=frequency=440:duration={dur}:sample_rate={sample_rate}"]
    cmd += ["-c:v", vcodec]
    if vcodec == "libvpx":
        cmd += ["-deadline", "realtime", "-cpu-used", "8", "-b:v", "300k"]
    if vcodec == "libx264":
        cmd += ["-pix_fmt", "yuv420p", "-preset", "ultrafast"]
    if acodec:
        cmd += ["-c:a", acodec, "-shortest"]
    else:
        cmd += ["-an"]
    cmd += [path]
    r = subprocess.run(cmd, capture_output=True, text=True, creationflags=_NO_WINDOW)
    assert r.returncode == 0, f"fixture gen failed for {name}:\n{r.stderr[-800:]}"
    return path


def _duration(path: str) -> float:
    r = subprocess.run(
        [ffprobe_path(), "-v", "error", "-show_entries", "format=duration",
         "-of", "json", path],
        capture_output=True, text=True, creationflags=_NO_WINDOW,
    )
    return float(json.loads(r.stdout)["format"]["duration"])


def _assert_valid(out: str, expected: float, *, tol: float = 0.6, audio: bool = True):
    assert os.path.exists(out), f"output missing: {out}"
    info = probe(out)
    assert info.has_video, "merged output has no video stream"
    if audio:
        assert info.has_audio, "merged output has no audio stream"
    got = _duration(out)
    assert abs(got - expected) <= tol, f"duration {got:.2f}s != expected {expected:.2f}s (tol {tol})"


def _out(name: str) -> str:
    p = os.path.join(_WORK, name)
    if os.path.exists(p):
        os.remove(p)
    return p


# --------------------------------------------------------------------------- tests
def test_uniform_uses_stream_copy():
    a = _gen("u1.mp4", dur=2, size="1280x720", rate=30)
    b = _gen("u2.mp4", dur=2, size="1280x720", rate=30)
    assert _all_uniform([probe(a), probe(b)]) is True
    out = merge_videos([a, b], _out("m_uniform.mp4"))
    _assert_valid(out, 4.0)


def test_mixed_resolution_reencodes():
    a = _gen("r1.mp4", dur=2, size="1280x720", rate=30)
    b = _gen("r2.mp4", dur=2, size="640x480", rate=25)
    assert _all_uniform([probe(a), probe(b)]) is False
    out = merge_videos([a, b], _out("m_mixed.mp4"))
    _assert_valid(out, 4.0)


def test_many_clips():
    clips = [_gen(f"many{i}.mp4", dur=1, size="640x480", rate=30) for i in range(5)]
    out = merge_videos(clips, _out("m_many.mp4"))
    _assert_valid(out, 5.0, tol=1.0)


def test_mixed_containers_and_codecs():
    a = _gen("c1.mp4", dur=2, size="640x480", rate=30, vcodec="libx264", acodec="aac")
    b = _gen("c2.mkv", dur=2, size="640x480", rate=30, vcodec="libx264", acodec="aac")
    c = _gen("c3.webm", dur=2, size="640x480", rate=30, vcodec="libvpx", acodec="libopus")
    out = merge_videos([a, b, c], _out("m_containers.mp4"))
    _assert_valid(out, 6.0, tol=1.0)


def test_clip_without_audio():
    a = _gen("na1.mp4", dur=2, size="640x480", rate=30, acodec="aac")
    b = _gen("na2.mp4", dur=2, size="640x480", rate=30, acodec=None)  # no audio
    # Mismatched audio layout -> must re-encode and synthesize silence for b.
    assert _all_uniform([probe(a), probe(b)]) is False
    out = merge_videos([a, b], _out("m_noaudio.mp4"))
    _assert_valid(out, 4.0)  # output should still carry an audio track


def test_different_audio_sample_rate_reencodes():
    a = _gen("sr1.mp4", dur=2, size="640x480", rate=30, sample_rate=44100)
    b = _gen("sr2.mp4", dur=2, size="640x480", rate=30, sample_rate=48000)
    assert _all_uniform([probe(a), probe(b)]) is False
    out = merge_videos([a, b], _out("m_samplerate.mp4"))
    _assert_valid(out, 4.0)


def test_special_characters_in_paths():
    src = _gen("base_sp.mp4", dur=2, size="640x480", rate=30)
    weird_dir = os.path.join(_WORK, "weird dir (test) #1")
    os.makedirs(weird_dir, exist_ok=True)
    a = os.path.join(weird_dir, "clip a's.mp4")
    b = os.path.join(weird_dir, "clip b & c.mp4")
    for p in (a, b):
        if not os.path.exists(p):
            import shutil
            shutil.copy(src, p)
    out = merge_videos([a, b], _out("m_special.mp4"))
    _assert_valid(out, 4.0)


def test_force_reencode_on_uniform():
    a = _gen("f1.mp4", dur=2, size="1280x720", rate=30)
    b = _gen("f2.mp4", dur=2, size="1280x720", rate=30)
    out = merge_videos([a, b], _out("m_force.mp4"), force_reencode=True)
    _assert_valid(out, 4.0)


def test_single_input_raises():
    a = _gen("s1.mp4", dur=1, size="640x480", rate=30)
    try:
        merge_videos([a], _out("m_single.mp4"))
        raise AssertionError("expected ValueError for a single input")
    except ValueError:
        pass


def test_missing_file_raises():
    a = _gen("e1.mp4", dur=1, size="640x480", rate=30)
    try:
        merge_videos([a, os.path.join(_WORK, "does_not_exist.mp4")], _out("m_missing.mp4"))
        raise AssertionError("expected FileNotFoundError for a missing input")
    except FileNotFoundError:
        pass


# --------------------------------------------------------------------------- runner
def _run_all() -> int:
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    passed = failed = 0
    for t in tests:
        try:
            t()
            print(f"  PASS  {t.__name__}")
            passed += 1
        except Exception as exc:  # noqa: BLE001 - report each failure
            print(f"  FAIL  {t.__name__}: {exc}")
            failed += 1
    print(f"\n{passed} passed, {failed} failed ({len(tests)} total)")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(_run_all())
