# VideoMerger

A free Windows app that merges two or more videos **seamlessly**, shipped as a
normal `.exe` with an installer wizard.

## How it merges (seamless)
- **Matching clips** (same codec / resolution / fps) → fast **stream copy**:
  instant and lossless.
- **Mismatched clips** → automatic **re-encode**: every clip is normalized to a
  common resolution / fps (letterboxed, no stretching) so the join is seamless.

The app decides automatically — the user just adds files and clicks Merge.

## Project layout
```
VideoMerger/
├─ src/
│  ├─ cli.py              # command-line tester (Phase 1)
│  ├─ core/
│  │  ├─ ffmpeg_paths.py  # locate bundled ffmpeg/ffprobe
│  │  ├─ probe.py         # ffprobe -> MediaInfo
│  │  └─ merge.py         # copy-vs-reencode logic + progress
│  └─ ui/                 # PySide6 GUI (Phase 2)
├─ bin/                   # bundled ffmpeg.exe + ffprobe.exe (static build)
├─ build/                 # PyInstaller spec/output (Phase 3)
├─ installer/             # Inno Setup script (Phase 4)
└─ requirements.txt
```

## Dev setup
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# FFmpeg binaries are not in the repo — fetch them once:
powershell -ExecutionPolicy Bypass -File scripts\fetch_ffmpeg.ps1
```

## Try the engine (Phase 1 — DONE)
```powershell
python -m src.cli merged.mp4 clip1.mp4 clip2.mp4
python -m src.cli --reencode merged.mp4 clip1.mp4 clip2.mp4
```

## Run the app (Phase 2 — DONE)
```powershell
python -m src.main
```

## Build the .exe (Phase 3 — DONE)
```powershell
pip install -r requirements.txt
powershell -ExecutionPolicy Bypass -File scripts\fetch_ffmpeg.ps1   # if bin/ empty
python -m PyInstaller --noconfirm --clean VideoMerger.spec
# -> dist\VideoMerger\VideoMerger.exe  (one-folder, windowed)
```
Headless/scriptable mode: `VideoMerger.exe --cli out.mp4 a.mp4 b.mp4`

## Roadmap
- [x] **Phase 1** — Project scaffold, bundled FFmpeg, merge engine + CLI (verified).
- [x] **Phase 2** — PySide6 GUI: drag-drop, reorderable list, progress bar, dark theme (verified).
- [x] **Phase 3** — Package into `VideoMerger.exe` with PyInstaller (verified, FFmpeg bundled).
- [ ] **Phase 4** — Build `VideoMergerSetup.exe` installer with Inno Setup.
- [ ] **Phase 5** — Testing matrix + optional code signing.

## License / FFmpeg note
FFmpeg is bundled (GPL essentials build). The app is free. If distributed,
include FFmpeg's license text per its GPL terms.
```
