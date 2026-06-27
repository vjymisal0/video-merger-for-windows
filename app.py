"""Top-level launcher used as the PyInstaller entry point.

Default: launches the GUI.
Headless: ``VideoMerger.exe --cli OUTPUT IN1 IN2 [...]`` runs the merge engine
without the GUI (handy for scripting and for verifying the frozen build).
"""
import sys


def main() -> int:
    if len(sys.argv) > 1 and sys.argv[1] == "--cli":
        from src.cli import main as cli_main
        return cli_main(sys.argv[2:])
    from src.main import main as gui_main
    return gui_main()


if __name__ == "__main__":
    sys.exit(main())
