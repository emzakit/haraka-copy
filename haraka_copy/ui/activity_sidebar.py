"""Right-hand Activity Sidebar hosting collapsible Transfer Progress and Transfer Log."""

from __future__ import annotations

from datetime import datetime
import os
from typing import Optional

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from ..engine import ProgressSnapshot, TransferState, format_bytes, format_duration
from .collapsible import CollapsibleSection


class MetricTile(QFrame):
    """Compact metric card with playful top accent tone for sidebar telemetry."""

    def __init__(
        self,
        title: str,
        initial_value: str = "—",
        tone: str = "",
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("MetricTile")
        if tone:
            self.setProperty("tone", tone)
        self.setMinimumHeight(46)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(9, 5, 9, 5)
        layout.setSpacing(1)

        self._title = QLabel(title)
        self._title.setObjectName("MetricLabel")
        self._value = QLabel(initial_value)
        self._value.setObjectName("MetricValue")
        if tone:
            self._value.setProperty("tone", tone)

        layout.addWidget(self._title)
        layout.addWidget(self._value)

    def set_value(self, value: str, accent: bool = False) -> None:
        self._value.setText(value)
        if bool(self._value.property("accent")) != accent:
            self._value.setProperty("accent", accent)
            self._value.style().unpolish(self._value)
            self._value.style().polish(self._value)


class ActivitySidebar(QFrame):
    """Dedicated right-hand sidebar containing collapsible Transfer Progress and Transfer Log."""

    sectionToggled = pyqtSignal(str, bool)

    def __init__(
        self,
        progress_expanded: bool = True,
        log_expanded: bool = True,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("ActivitySidebar")
        self.setMinimumWidth(340)
        self._log_count = 0

        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(12, 12, 12, 12)
        self._layout.setSpacing(10)

        # 1. Collapsible Transfer Progress section
        self.progress_section = CollapsibleSection(
            "Transfer Progress",
            expanded=progress_expanded,
            accent_color="#06b6d4",
        )
        self.progress_section.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        self.progress_section.set_summary("Ready")
        self.progress_section.toggled.connect(
            lambda exp: self.sectionToggled.emit("progress", exp)
        )
        self._build_progress_body()
        self._layout.addWidget(self.progress_section, stretch=0)

        # 2. Collapsible Transfer Log section
        self.log_section = CollapsibleSection(
            "Transfer Log",
            expanded=log_expanded,
            accent_color="#8b5cf6",
        )
        self.log_section.set_summary("Empty")

        self.clear_log_btn = QPushButton("Clear")
        self.clear_log_btn.setObjectName("HeaderMiniBtn")
        self.clear_log_btn.clicked.connect(self.clear_log)
        self.save_log_btn = QPushButton("Save…")
        self.save_log_btn.setObjectName("HeaderMiniBtn")
        self.save_log_btn.clicked.connect(self.save_log)
        self.log_section.add_header_widget(self.clear_log_btn)
        self.log_section.add_header_widget(self.save_log_btn)

        self.log_view = QPlainTextEdit()
        self.log_view.setObjectName("MonoLog")
        self.log_view.setReadOnly(True)
        self.log_view.setMaximumBlockCount(4000)
        self.log_view.setPlaceholderText(
            "Waiting for liftoff… copied files & milestones will appear here."
        )
        self.log_section.body_layout.setContentsMargins(8, 8, 8, 8)
        self.log_section.body_layout.addWidget(self.log_view, stretch=1)

        self.log_section.toggled.connect(self._on_log_section_toggled)
        self._layout.addWidget(self.log_section, stretch=1 if log_expanded else 0)

        # Bottom spacer active ONLY when log section is collapsed so it snaps neatly under Progress
        self._bottom_spacer = QWidget()
        self._bottom_spacer.setSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)
        self._bottom_spacer.setVisible(not log_expanded)
        self._layout.addWidget(self._bottom_spacer, stretch=0 if log_expanded else 1)

    def _build_progress_body(self) -> None:
        body = self.progress_section.body_layout
        body.setSpacing(8)

        # Top row: Status pill + concise status + hero overall %
        top_row = QHBoxLayout()
        top_row.setSpacing(6)
        self.status_badge = QLabel("Ready")
        self.status_badge.setObjectName("StatusBadge")
        self.status_text = QLabel("Ready to zoom your files across")
        self.status_text.setObjectName("MutedHint")
        self.status_text.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.hero_pct_lbl = QLabel("0.0%")
        self.hero_pct_lbl.setObjectName("HeroPct")
        top_row.addWidget(self.status_badge)
        top_row.addWidget(self.status_text, stretch=1)
        top_row.addWidget(self.hero_pct_lbl)
        body.addLayout(top_row)

        # Primary Overall Progress Bar
        self.overall_bar = QProgressBar()
        self.overall_bar.setObjectName("OverallBar")
        self.overall_bar.setRange(0, 1000)
        self.overall_bar.setValue(0)
        self.overall_bar.setFixedHeight(10)
        self.overall_bar.setTextVisible(False)
        body.addWidget(self.overall_bar)

        # Secondary Current File Row + Thin Bar
        file_hdr = QHBoxLayout()
        file_hdr.setSpacing(6)
        self.current_file_lbl = QLabel("No active file")
        self.current_file_lbl.setObjectName("MutedHint")
        self.current_file_lbl.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.file_pct_lbl = QLabel("0%")
        self.file_pct_lbl.setObjectName("MutedHint")
        file_hdr.addWidget(self.current_file_lbl, stretch=1)
        file_hdr.addWidget(self.file_pct_lbl)
        body.addLayout(file_hdr)

        self.file_bar = QProgressBar()
        self.file_bar.setObjectName("FileBar")
        self.file_bar.setRange(0, 100)
        self.file_bar.setValue(0)
        self.file_bar.setFixedHeight(6)
        self.file_bar.setTextVisible(False)
        body.addWidget(self.file_bar)

        # 2-over-3 Balanced Metric Tile Grid (prevents truncation in ~360-440px sidebar)
        row1 = QHBoxLayout()
        row1.setSpacing(6)
        self.tile_bytes = MetricTile("Transferred", tone="bytes")
        self.tile_speed = MetricTile("Speed", tone="speed")
        row1.addWidget(self.tile_bytes, stretch=1)
        row1.addWidget(self.tile_speed, stretch=1)
        body.addLayout(row1)

        row2 = QHBoxLayout()
        row2.setSpacing(6)
        self.tile_files = MetricTile("Files", tone="files")
        self.tile_elapsed = MetricTile("Elapsed", tone="elapsed")
        self.tile_eta = MetricTile("ETA", tone="eta")
        row2.addWidget(self.tile_files, stretch=1)
        row2.addWidget(self.tile_elapsed, stretch=1)
        row2.addWidget(self.tile_eta, stretch=1)
        body.addLayout(row2)

    def _on_log_section_toggled(self, expanded: bool) -> None:
        self._layout.setStretchFactor(self.log_section, 1 if expanded else 0)
        self._bottom_spacer.setVisible(not expanded)
        self._layout.setStretchFactor(self._bottom_spacer, 0 if expanded else 1)
        self.sectionToggled.emit("log", expanded)

    def set_status_badge(self, text: str, state_prop: str) -> None:
        self.status_badge.setText(text)
        self.status_badge.setProperty("state", state_prop)
        self.status_badge.style().unpolish(self.status_badge)
        self.status_badge.style().polish(self.status_badge)

        self.overall_bar.setProperty("state", state_prop)
        self.overall_bar.style().unpolish(self.overall_bar)
        self.overall_bar.style().polish(self.overall_bar)

    def set_scanning_preview_mode(self) -> None:
        self.progress_section.set_expanded(True)
        self.set_status_badge("Scanning…", "running")
        self.status_text.setText("Running dry-run preview…")
        self.hero_pct_lbl.setText("…")
        self.overall_bar.setRange(0, 0)
        self.progress_section.set_summary("Scanning…")

    def reset_for_new_transfer(self) -> None:
        self.progress_section.set_expanded(True)
        self.overall_bar.setRange(0, 0)
        self.hero_pct_lbl.setText("…")
        self.file_bar.setValue(0)
        self.file_pct_lbl.setText("0%")
        self.current_file_lbl.setText("Scanning files…")
        self.tile_files.set_value("—")
        self.tile_bytes.set_value("—")
        self.tile_speed.set_value("—")
        self.tile_elapsed.set_value("00:00")
        self.tile_eta.set_value("—", accent=False)
        self.progress_section.set_summary("Scanning…")

    def reset_idle(self, status_msg: str = "Ready to copy") -> None:
        self.overall_bar.setRange(0, 1000)
        self.overall_bar.setValue(0)
        self.hero_pct_lbl.setText("0.0%")
        self.set_status_badge("Ready", "idle")
        self.status_text.setText(status_msg)
        self.progress_section.set_summary("Ready")

    def update_progress(self, snap: ProgressSnapshot) -> None:
        badge_map = {
            TransferState.IDLE: ("Ready", "idle"),
            TransferState.SCANNING: ("Scanning…", "running"),
            TransferState.RUNNING: ("Copying", "running"),
            TransferState.PAUSED: ("Paused", "paused"),
            TransferState.CANCELLING: ("Cancelling", "paused"),
            TransferState.COMPLETED: ("Completed", "completed"),
            TransferState.CANCELLED: ("Cancelled", "idle"),
            TransferState.ERROR: ("Error", "error"),
        }
        badge_text, badge_prop = badge_map.get(snap.state, ("Ready", "idle"))
        self.set_status_badge(badge_text, badge_prop)
        self.status_text.setText(snap.status_message)
        self.status_text.setToolTip(snap.status_message)

        if snap.state == TransferState.SCANNING:
            if self.overall_bar.maximum() != 0:
                self.overall_bar.setRange(0, 0)
            self.hero_pct_lbl.setText("…")
        else:
            if self.overall_bar.maximum() != 1000:
                self.overall_bar.setRange(0, 1000)
            val = int(round(max(0.0, min(100.0, snap.overall_pct)) * 10))
            self.overall_bar.setValue(val)
            self.hero_pct_lbl.setText(f"{snap.overall_pct:.1f}%")

        self.file_bar.setValue(max(0, min(100, snap.current_file_pct)))
        self.file_pct_lbl.setText(f"{snap.current_file_pct}%")

        if snap.current_file:
            avail = max(140, self.current_file_lbl.width() - 4)
            elided = self.current_file_lbl.fontMetrics().elidedText(
                snap.current_file, Qt.TextElideMode.ElideMiddle, avail
            )
            self.current_file_lbl.setText(elided)
            self.current_file_lbl.setToolTip(snap.current_file)
        elif snap.state == TransferState.COMPLETED:
            self.current_file_lbl.setText("All files transferred")
            self.current_file_lbl.setToolTip("")

        if snap.total_files_to_transfer > 0:
            self.tile_files.set_value(
                f"{snap.files_transferred:,} / {snap.total_files_to_transfer:,}"
            )
        elif snap.files_transferred > 0:
            self.tile_files.set_value(f"{snap.files_transferred:,}")

        if snap.total_bytes > 0:
            self.tile_bytes.set_value(
                f"{format_bytes(snap.overall_bytes)} / {format_bytes(snap.total_bytes)}"
            )
        elif snap.overall_bytes > 0:
            self.tile_bytes.set_value(format_bytes(snap.overall_bytes))

        self.tile_speed.set_value(snap.speed_text)
        self.tile_elapsed.set_value(format_duration(snap.elapsed_seconds))
        eta_str = format_duration(snap.eta_seconds)
        self.tile_eta.set_value(eta_str, accent=(snap.state == TransferState.RUNNING and eta_str != "—"))

        # Concise summary when Progress section is collapsed
        if snap.state == TransferState.RUNNING:
            self.progress_section.set_summary(
                f"Copying · {snap.overall_pct:.1f}% · {snap.speed_text} · ETA {eta_str}"
            )
        elif snap.state == TransferState.PAUSED:
            self.progress_section.set_summary(f"Paused · {snap.overall_pct:.1f}%")
        elif snap.state == TransferState.COMPLETED:
            self.progress_section.set_summary(
                f"Completed · {snap.files_transferred:,} file(s)"
            )
        else:
            self.progress_section.set_summary(badge_text)

    def append_log(self, line: str) -> None:
        stamp = datetime.now().strftime("%H:%M:%S")
        self.log_view.appendPlainText(f"[{stamp}] {line}")
        self._log_count += 1
        noun = "entry" if self._log_count == 1 else "entries"
        self.log_section.set_summary(f"{self._log_count:,} {noun}")

    def clear_log(self) -> None:
        self.log_view.clear()
        self._log_count = 0
        self.log_section.set_summary("Empty")

    def save_log(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Save Transfer Log",
            os.path.expanduser("~/Desktop/haraka_copy_log.txt"),
            "Text Files (*.txt);;All Files (*)",
        )
        if path:
            try:
                with open(path, "w", encoding="utf-8") as fh:
                    fh.write(self.log_view.toPlainText())
                self.append_log(f"Saved log to {path}")
            except OSError as exc:
                QMessageBox.critical(self, "Save Failed", str(exc))
