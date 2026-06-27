"""Background worker that runs the merge off the UI thread."""
from __future__ import annotations

from PySide6.QtCore import QObject, QThread, Signal

from ..core import merge_videos


class MergeWorker(QObject):
    progress = Signal(float)   # 0.0 .. 1.0
    log = Signal(str)          # human-readable status line
    finished = Signal(str)     # output path on success
    failed = Signal(str)       # error message

    def __init__(self, inputs: list[str], output: str, force_reencode: bool):
        super().__init__()
        self._inputs = inputs
        self._output = output
        self._force = force_reencode

    def run(self) -> None:
        try:
            out = merge_videos(
                self._inputs,
                self._output,
                progress=lambda p: self.progress.emit(p),
                log=lambda m: self.log.emit(m),
                force_reencode=self._force,
            )
            self.finished.emit(out)
        except Exception as exc:  # noqa: BLE001 - report any failure to UI
            self.failed.emit(str(exc))


def start_merge(inputs: list[str], output: str, force_reencode: bool,
                on_progress, on_log, on_finished, on_failed) -> tuple[QThread, MergeWorker]:
    """Wire a MergeWorker onto its own QThread and start it.

    Returns (thread, worker); keep references alive until the thread finishes.
    """
    thread = QThread()
    worker = MergeWorker(inputs, output, force_reencode)
    worker.moveToThread(thread)

    thread.started.connect(worker.run)
    worker.progress.connect(on_progress)
    worker.log.connect(on_log)
    worker.finished.connect(on_finished)
    worker.failed.connect(on_failed)

    # Tear the thread down once the job ends (either outcome).
    worker.finished.connect(thread.quit)
    worker.failed.connect(thread.quit)
    thread.finished.connect(worker.deleteLater)

    thread.start()
    return thread, worker
