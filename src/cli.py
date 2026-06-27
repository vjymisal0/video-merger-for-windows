"""Command-line entry for testing the merge engine without the GUI.

Usage:
    python -m src.cli out.mp4 a.mp4 b.mp4 [c.mp4 ...]
    python -m src.cli --reencode out.mp4 a.mp4 b.mp4
"""
from __future__ import annotations

import argparse
import sys

from .core import merge_videos


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Merge two or more videos.")
    parser.add_argument("output", help="Output file path (e.g. merged.mp4)")
    parser.add_argument("inputs", nargs="+", help="Two or more input videos, in order")
    parser.add_argument("--reencode", action="store_true",
                        help="Force re-encode even if clips match")
    args = parser.parse_args(argv)

    if len(args.inputs) < 2:
        parser.error("Provide at least two input videos.")

    # In a windowed (frozen) build sys.stdout/err can be None — guard all output.
    def out(msg: str = "") -> None:
        if sys.stdout:
            sys.stdout.write(msg)
            sys.stdout.flush()

    def progress(p: float) -> None:
        bar = "#" * int(p * 30)
        out(f"\r[{bar:<30}] {p*100:5.1f}%")

    try:
        merge_videos(
            args.inputs, args.output,
            progress=progress, log=lambda m: out("\n" + m),
            force_reencode=args.reencode,
        )
    except Exception as exc:  # noqa: BLE001 - surface any failure to the user
        if sys.stderr:
            sys.stderr.write(f"\nERROR: {exc}\n")
        return 1
    out("\nSuccess.\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
