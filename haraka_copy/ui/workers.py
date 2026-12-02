"""Background QThread workers wrapping RsyncRunner for non-blocking UI updates."""

from __future__ import annotations

from typing import Optional

from PyQt6.QtCore import QThread, pyqtSignal
from PyQt6.QtWidgets import QWidget

from ..engine import RsyncRunner, TransferOptions


class TransferWorker(QThread):
    """Background QThread hosting RsyncRunner so the GUI stays responsive."""

    progressUpdated = pyqtSignal(object)  # ProgressSnapshot
    logEmitted = pyqtSignal(str)
    transferFinished = pyqtSignal(object)  # final ProgressSnapshot

    def __init__(self, options: TransferOptions, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.options = options
        self.runner = RsyncRunner(
            on_progress=self.progressUpdated.emit,
            on_log=self.logEmitted.emit,
        )

    def run(self) -> None:
        final_snap = self.runner.execute(self.options)
        self.transferFinished.emit(final_snap)

    def pause(self) -> bool:
        return self.runner.pause()

    def resume(self) -> bool:
        return self.runner.resume()

    def cancel(self) -> bool:
        return self.runner.cancel()


class DryRunWorker(QThread):
    """Background QThread running dry-run preview without blocking the UI."""

    previewReady = pyqtSignal(object)  # DryRunSummary
    previewFailed = pyqtSignal(str)

    def __init__(self, options: TransferOptions, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.options = options

    def run(self) -> None:
        runner = RsyncRunner()
        try:
            summary = runner.run_dry_run_preview(self.options)
            self.previewReady.emit(summary)
        except Exception as exc:
            self.previewFailed.emit(str(exc))
