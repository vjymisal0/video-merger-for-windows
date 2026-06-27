"""Main application window for VideoMerger."""
from __future__ import annotations

import os
import subprocess

from PySide6.QtCore import Qt
from PySide6.QtGui import QDragEnterEvent, QDropEvent
from PySide6.QtWidgets import (
    QAbstractItemView, QCheckBox, QComboBox, QFileDialog, QHBoxLayout, QLabel,
    QLineEdit, QListWidget, QListWidgetItem, QMessageBox, QProgressBar,
    QPushButton, QVBoxLayout, QWidget,
)

from ..core import probe
from .style import DARK_QSS
from .worker import start_merge

VIDEO_EXTS = {".mp4", ".mov", ".mkv", ".avi", ".wmv", ".flv", ".webm", ".m4v", ".mpg", ".mpeg", ".ts"}


def _fmt_duration(seconds: float) -> str:
    s = int(round(seconds))
    return f"{s // 60}:{s % 60:02d}"


class DropList(QListWidget):
    """A reorderable list that also accepts dropped video files."""

    def __init__(self, on_files):
        super().__init__()
        self._on_files = on_files
        self.setAcceptDrops(True)
        self.setDragDropMode(QAbstractItemView.InternalMove)
        self.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.setDefaultDropAction(Qt.MoveAction)

    def dragEnterEvent(self, e: QDragEnterEvent) -> None:
        if e.mimeData().hasUrls():
            e.acceptProposedAction()
        else:
            super().dragEnterEvent(e)

    def dragMoveEvent(self, e) -> None:
        if e.mimeData().hasUrls():
            e.acceptProposedAction()
        else:
            super().dragMoveEvent(e)

    def dropEvent(self, e: QDropEvent) -> None:
        if e.mimeData().hasUrls():
            paths = [u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()]
            self._on_files(paths)
            e.acceptProposedAction()
        else:
            super().dropEvent(e)  # internal reorder


class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setObjectName("Root")
        self.setWindowTitle("VideoMerger")
        self.setMinimumSize(640, 720)
        self._thread = None
        self._worker = None
        self._build_ui()
        self.setStyleSheet(DARK_QSS)

    # ---------------------------------------------------------------- UI build
    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 24, 28, 24)
        root.setSpacing(14)

        title = QLabel("VideoMerger")
        title.setObjectName("Title")
        subtitle = QLabel("Combine two or more videos into one — seamlessly.")
        subtitle.setObjectName("Subtitle")
        root.addWidget(title)
        root.addWidget(subtitle)

        clips_label = QLabel("Clips  (drag to reorder)")
        clips_label.setObjectName("SectionLabel")
        root.addWidget(clips_label)

        self.list = DropList(self._add_paths)
        root.addWidget(self.list, stretch=1)

        self.empty_hint = QLabel("Drop video files here, or click “Add Videos”.")
        self.empty_hint.setObjectName("Status")
        self.empty_hint.setAlignment(Qt.AlignCenter)
        root.addWidget(self.empty_hint)

        # Row of list-management buttons.
        btn_row = QHBoxLayout()
        self.btn_add = QPushButton("Add Videos")
        self.btn_up = QPushButton("Move Up")
        self.btn_down = QPushButton("Move Down")
        self.btn_remove = QPushButton("Remove")
        self.btn_clear = QPushButton("Clear")
        for b in (self.btn_add, self.btn_up, self.btn_down, self.btn_remove, self.btn_clear):
            btn_row.addWidget(b)
        root.addLayout(btn_row)

        # Output settings.
        out_label = QLabel("Output")
        out_label.setObjectName("SectionLabel")
        root.addWidget(out_label)

        out_row = QHBoxLayout()
        self.out_path = QLineEdit()
        self.out_path.setPlaceholderText("Choose where to save the merged video…")
        self.btn_browse = QPushButton("Browse…")
        self.fmt = QComboBox()
        self.fmt.addItems(["mp4", "mkv", "mov"])
        out_row.addWidget(self.out_path, stretch=1)
        out_row.addWidget(self.fmt)
        out_row.addWidget(self.btn_browse)
        root.addLayout(out_row)

        self.force = QCheckBox("Force re-encode (use if the fast merge looks wrong)")
        root.addWidget(self.force)

        # Progress + action.
        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        root.addWidget(self.progress)

        self.status = QLabel("Ready.")
        self.status.setObjectName("Status")
        root.addWidget(self.status)

        self.btn_merge = QPushButton("Merge Videos")
        self.btn_merge.setObjectName("Primary")
        root.addWidget(self.btn_merge)

        # Wire signals.
        self.btn_add.clicked.connect(self._browse_inputs)
        self.btn_up.clicked.connect(lambda: self._move(-1))
        self.btn_down.clicked.connect(lambda: self._move(1))
        self.btn_remove.clicked.connect(self._remove_selected)
        self.btn_clear.clicked.connect(self._clear)
        self.btn_browse.clicked.connect(self._browse_output)
        self.btn_merge.clicked.connect(self._start_merge)
        self.list.model().rowsInserted.connect(self._refresh_hint)
        self.list.model().rowsRemoved.connect(self._refresh_hint)
        self._refresh_hint()

    # ------------------------------------------------------------- list logic
    def _add_paths(self, paths: list[str]) -> None:
        added = 0
        for p in paths:
            if not os.path.isfile(p):
                continue
            if os.path.splitext(p)[1].lower() not in VIDEO_EXTS:
                continue
            label = os.path.basename(p)
            try:
                info = probe(p)
                res = f"{info.width}×{info.height}" if info.width else "audio?"
                label = f"{os.path.basename(p)}    ·    {res}  ·  {_fmt_duration(info.duration)}"
            except Exception:
                pass
            item = QListWidgetItem(label)
            item.setData(Qt.UserRole, p)
            item.setToolTip(p)
            self.list.addItem(item)
            added += 1
        if added:
            self.status.setText(f"Added {added} clip(s). Total: {self.list.count()}.")

    def _browse_inputs(self) -> None:
        files, _ = QFileDialog.getOpenFileNames(
            self, "Select videos", "",
            "Videos (*.mp4 *.mov *.mkv *.avi *.wmv *.flv *.webm *.m4v *.mpg *.mpeg *.ts);;All files (*.*)",
        )
        if files:
            self._add_paths(files)

    def _move(self, delta: int) -> None:
        row = self.list.currentRow()
        if row < 0:
            return
        new = row + delta
        if 0 <= new < self.list.count():
            item = self.list.takeItem(row)
            self.list.insertItem(new, item)
            self.list.setCurrentRow(new)

    def _remove_selected(self) -> None:
        for item in self.list.selectedItems():
            self.list.takeItem(self.list.row(item))

    def _clear(self) -> None:
        self.list.clear()

    def _refresh_hint(self, *args) -> None:
        self.empty_hint.setVisible(self.list.count() == 0)

    def _inputs(self) -> list[str]:
        return [self.list.item(i).data(Qt.UserRole) for i in range(self.list.count())]

    # ------------------------------------------------------------- output path
    def _browse_output(self) -> None:
        ext = self.fmt.currentText()
        path, _ = QFileDialog.getSaveFileName(
            self, "Save merged video as", f"merged.{ext}", f"Video (*.{ext})"
        )
        if path:
            self.out_path.setText(path)

    def _resolved_output(self) -> str:
        path = self.out_path.text().strip()
        ext = "." + self.fmt.currentText()
        if not path:
            return ""
        if not path.lower().endswith(ext):
            path = os.path.splitext(path)[0] + ext
        return path

    # ----------------------------------------------------------------- merge
    def _set_busy(self, busy: bool) -> None:
        for w in (self.btn_add, self.btn_up, self.btn_down, self.btn_remove,
                  self.btn_clear, self.btn_browse, self.btn_merge,
                  self.out_path, self.fmt, self.force, self.list):
            w.setEnabled(not busy)
        self.btn_merge.setText("Merging…" if busy else "Merge Videos")

    def _start_merge(self) -> None:
        inputs = self._inputs()
        if len(inputs) < 2:
            QMessageBox.warning(self, "Need more clips", "Add at least two videos to merge.")
            return
        output = self._resolved_output()
        if not output:
            self._browse_output()
            output = self._resolved_output()
            if not output:
                return
        if os.path.exists(output):
            if QMessageBox.question(self, "Overwrite?",
                                    f"{output}\nalready exists. Overwrite it?") != QMessageBox.Yes:
                return

        self._set_busy(True)
        self.progress.setValue(0)
        self.status.setText("Starting…")
        self._thread, self._worker = start_merge(
            inputs, output, self.force.isChecked(),
            on_progress=self._on_progress,
            on_log=self._on_log,
            on_finished=self._on_finished,
            on_failed=self._on_failed,
        )

    def _on_progress(self, p: float) -> None:
        self.progress.setValue(int(p * 100))

    def _on_log(self, msg: str) -> None:
        # Only surface short status lines, not raw ffmpeg noise.
        if len(msg) < 90:
            self.status.setText(msg)

    def _on_finished(self, output: str) -> None:
        self._set_busy(False)
        self.progress.setValue(100)
        self.status.setText(f"Done → {output}")
        box = QMessageBox(self)
        box.setWindowTitle("Merge complete")
        box.setText(f"Saved to:\n{output}")
        open_btn = box.addButton("Open Folder", QMessageBox.AcceptRole)
        box.addButton("Close", QMessageBox.RejectRole)
        box.exec()
        if box.clickedButton() == open_btn:
            subprocess.Popen(["explorer", "/select,", os.path.normpath(output)])

    def _on_failed(self, msg: str) -> None:
        self._set_busy(False)
        self.progress.setValue(0)
        self.status.setText("Failed.")
        QMessageBox.critical(self, "Merge failed", msg)
