"""Left-hand scrollable Configuration Workspace containing the 5 collapsible config sections."""

from __future__ import annotations

from typing import Literal, Optional

from PyQt6.QtCore import QTimer, Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QApplication,
    QCheckBox,
    QFrame,
    QGridLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from ..config import AppConfig, TransferPreset
from ..engine import (
    RsyncBinaryInfo,
    TransferOptions,
    build_rsync_command,
    compute_destination_preview,
    format_command_for_display,
)
from .collapsible import CollapsibleSection
from .folder_widgets import CopyModeSelector, UnifiedFoldersWidget


class ConfigWorkspace(QScrollArea):
    """Left workspace pane with 5 collapsible sections and live collapsed summaries."""

    inputsChanged = pyqtSignal()
    sectionToggled = pyqtSignal(str, bool)
    commandCopied = pyqtSignal(str)

    def __init__(
        self,
        config: AppConfig,
        rsync_binary: Optional[RsyncBinaryInfo],
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self._rsync_binary = rsync_binary
        self._current_command_str = ""

        self.setObjectName("LeftScroll")
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setMinimumWidth(480)

        canvas = QWidget()
        canvas.setObjectName("LeftCanvas")
        layout = QVBoxLayout(canvas)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)

        # 1. Folders
        self.folders_section = CollapsibleSection(
            "Folders",
            expanded=config.section_expanded("folders"),
            accent_color="#ff3b6b",
        )
        self.folders_widget = UnifiedFoldersWidget()
        self.folders_widget.pathsChanged.connect(self._on_any_change)
        self.folders_widget.swapRequested.connect(self.swap_folders)
        self.folders_section.body_layout.addWidget(self.folders_widget)
        self.folders_section.toggled.connect(lambda exp: self.sectionToggled.emit("folders", exp))
        layout.addWidget(self.folders_section)

        # 2. Copy Mode
        self.copy_mode_section = CollapsibleSection(
            "Copy Mode",
            expanded=config.section_expanded("copy_mode"),
            accent_color="#6366f1",
        )
        self.copy_mode_selector = CopyModeSelector()
        self.copy_mode_selector.modeChanged.connect(self._on_any_change)
        self.copy_mode_section.body_layout.addWidget(self.copy_mode_selector)
        self.copy_mode_section.toggled.connect(
            lambda exp: self.sectionToggled.emit("copy_mode", exp)
        )
        layout.addWidget(self.copy_mode_section)

        # 3. Transfer Options
        self.options_section = CollapsibleSection(
            "Transfer Options",
            expanded=config.section_expanded("options"),
            accent_color="#a855f7",
        )
        self._build_options_body()
        self.options_section.toggled.connect(lambda exp: self.sectionToggled.emit("options", exp))
        layout.addWidget(self.options_section)

        # 4. Filters & Speed
        self.filters_section = CollapsibleSection(
            "Filters & Speed",
            expanded=config.section_expanded("filters"),
            accent_color="#f59e0b",
        )
        self._build_filters_body()
        self.filters_section.toggled.connect(lambda exp: self.sectionToggled.emit("filters", exp))
        layout.addWidget(self.filters_section)

        # 5. rsync Command
        self.command_section = CollapsibleSection(
            "rsync Command",
            expanded=config.section_expanded("command"),
            accent_color="#10b981",
        )
        self.copy_cmd_btn = QPushButton("Copy")
        self.copy_cmd_btn.setObjectName("HeaderMiniBtn")
        self.copy_cmd_btn.setToolTip("Copy exact rsync command to clipboard")
        self.copy_cmd_btn.clicked.connect(self._on_copy_command)
        self.command_section.add_header_widget(self.copy_cmd_btn)

        self.cmd_preview_edit = QPlainTextEdit()
        self.cmd_preview_edit.setObjectName("CommandBox")
        self.cmd_preview_edit.setReadOnly(True)
        self.cmd_preview_edit.setLineWrapMode(QPlainTextEdit.LineWrapMode.WidgetWidth)
        self.cmd_preview_edit.setFixedHeight(62)
        self.command_section.body_layout.addWidget(self.cmd_preview_edit)
        self.command_section.toggled.connect(lambda exp: self.sectionToggled.emit("command", exp))
        layout.addWidget(self.command_section)

        layout.addStretch(1)
        self.setWidget(canvas)

    def _build_options_body(self) -> None:
        grid = QGridLayout()
        grid.setHorizontalSpacing(14)
        grid.setVerticalSpacing(6)

        self.chk_partial = QCheckBox("Keep partial files (--partial)")
        self.chk_partial.setToolTip("Keep partially copied files so interrupted transfers resume.")
        self.chk_macos_junk = QCheckBox("Skip macOS clutter (.DS_Store)")
        self.chk_macos_junk.setToolTip("Exclude .DS_Store, ._*, .Spotlight-V100, .Trashes, .fseventsd.")
        self.chk_caffeinate = QCheckBox("Prevent Mac sleep (caffeinate)")
        self.chk_caffeinate.setToolTip("Keep macOS awake while copying.")
        self.chk_checksum = QCheckBox("Verify checksum (--checksum)")
        self.chk_checksum.setToolTip("Compare files by checksum instead of size and timestamp.")
        self.chk_ignore_existing = QCheckBox("Skip existing files")
        self.chk_ignore_existing.setToolTip("Do not overwrite files already at destination.")
        self.chk_compress = QCheckBox("Compress in transit (-z)")
        self.chk_compress.setToolTip("Compress data in transit (best for slow network mounts).")
        self.chk_notify = QCheckBox("Notify when finished")
        self.chk_notify.setToolTip("Show macOS notification and sound on completion.")
        self.chk_xattrs = QCheckBox("Extended attributes (-X)")
        self.chk_delete = QCheckBox("Mirror: delete extra files (--delete)")
        self.chk_delete.setToolTip("Permanently remove destination files missing from source.")

        if self._rsync_binary is None or not self._rsync_binary.supports_xattrs:
            self.chk_xattrs.setEnabled(False)
            self.chk_xattrs.setToolTip(
                "Requires GNU rsync 3.x (install via `brew install rsync` to enable -X)."
            )

        for cb in (
            self.chk_partial,
            self.chk_macos_junk,
            self.chk_caffeinate,
            self.chk_checksum,
            self.chk_ignore_existing,
            self.chk_compress,
            self.chk_notify,
            self.chk_xattrs,
            self.chk_delete,
        ):
            cb.stateChanged.connect(self._on_any_change)

        grid.addWidget(self.chk_partial, 0, 0)
        grid.addWidget(self.chk_checksum, 0, 1)
        grid.addWidget(self.chk_macos_junk, 1, 0)
        grid.addWidget(self.chk_ignore_existing, 1, 1)
        grid.addWidget(self.chk_caffeinate, 2, 0)
        grid.addWidget(self.chk_compress, 2, 1)
        grid.addWidget(self.chk_notify, 3, 0)
        grid.addWidget(self.chk_xattrs, 3, 1)
        grid.addWidget(self.chk_delete, 4, 0, 1, 2)
        self.options_section.body_layout.addLayout(grid)

        self.delete_warning_lbl = QLabel(
            "Warning: Mirror mode (--delete) permanently deletes destination files missing from source."
        )
        self.delete_warning_lbl.setObjectName("DangerHint")
        self.delete_warning_lbl.setWordWrap(True)
        self.delete_warning_lbl.setVisible(False)
        self.options_section.body_layout.addWidget(self.delete_warning_lbl)

    def _build_filters_body(self) -> None:
        grid = QGridLayout()
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(8)

        excl_lbl = QLabel("Exclude patterns:")
        excl_lbl.setObjectName("MutedHint")
        self.excludes_edit = QLineEdit()
        self.excludes_edit.setPlaceholderText("Comma-separated, e.g. node_modules, .git, *.tmp")
        self.excludes_edit.textChanged.connect(self._on_any_change)

        bw_lbl = QLabel("Speed limit (KB/s):")
        bw_lbl.setObjectName("MutedHint")
        self.bwlimit_spin = QSpinBox()
        self.bwlimit_spin.setRange(0, 10_000_000)
        self.bwlimit_spin.setSingleStep(5000)
        self.bwlimit_spin.setSpecialValueText("Unlimited")
        self.bwlimit_spin.setMinimumWidth(130)
        self.bwlimit_spin.setToolTip("Cap transfer speed in KB/s (0 = Unlimited)")
        self.bwlimit_spin.valueChanged.connect(self._on_any_change)

        grid.addWidget(excl_lbl, 0, 0)
        grid.addWidget(self.excludes_edit, 0, 1)
        grid.addWidget(bw_lbl, 1, 0)
        grid.addWidget(self.bwlimit_spin, 1, 1, Qt.AlignmentFlag.AlignLeft)
        grid.setColumnStretch(1, 1)
        self.filters_section.body_layout.addLayout(grid)

    @property
    def source_picker(self):
        return self.folders_widget.source_picker

    @property
    def dest_picker(self):
        return self.folders_widget.dest_picker

    def current_copy_mode(self) -> Literal["folder", "contents"]:
        return self.copy_mode_selector.mode()

    def swap_folders(self) -> None:
        src = self.source_picker.path()
        dst = self.dest_picker.path()
        self.source_picker.set_path(dst)
        self.dest_picker.set_path(src)

    def set_inputs_enabled(self, enabled: bool) -> None:
        self.folders_widget.set_inputs_enabled(enabled)
        self.copy_mode_selector.set_inputs_enabled(enabled)
        for widget in (
            self.chk_partial,
            self.chk_macos_junk,
            self.chk_caffeinate,
            self.chk_checksum,
            self.chk_ignore_existing,
            self.chk_compress,
            self.chk_delete,
            self.excludes_edit,
            self.bwlimit_spin,
        ):
            widget.setEnabled(enabled)
        if self._rsync_binary and self._rsync_binary.supports_xattrs:
            self.chk_xattrs.setEnabled(enabled)

    def load_from_config(self, cfg: AppConfig) -> None:
        self.source_picker.set_path(cfg.last_source)
        self.dest_picker.set_path(cfg.last_destination)
        self.source_picker.set_recents(cfg.recent_sources)
        self.dest_picker.set_recents(cfg.recent_destinations)
        self.copy_mode_selector.set_mode(
            "contents" if cfg.copy_mode == "contents" else "folder",
            emit_signal=False,
        )
        self.chk_partial.setChecked(cfg.preserve_partial)
        self.chk_macos_junk.setChecked(cfg.exclude_macos_junk)
        self.chk_caffeinate.setChecked(cfg.prevent_sleep)
        self.chk_checksum.setChecked(cfg.checksum)
        self.chk_ignore_existing.setChecked(cfg.ignore_existing)
        self.chk_compress.setChecked(cfg.compress)
        self.chk_delete.setChecked(cfg.delete_extra)
        if self.chk_xattrs.isEnabled():
            self.chk_xattrs.setChecked(cfg.preserve_xattrs)
        self.chk_notify.setChecked(cfg.notify_on_complete)
        self.excludes_edit.setText(cfg.custom_excludes)
        self.bwlimit_spin.setValue(max(0, int(cfg.bwlimit_kbps)))
        self.refresh_summaries()

    def write_to_config(self, cfg: AppConfig) -> None:
        cfg.last_source = self.source_picker.path()
        cfg.last_destination = self.dest_picker.path()
        cfg.copy_mode = self.current_copy_mode()
        cfg.preserve_partial = self.chk_partial.isChecked()
        cfg.exclude_macos_junk = self.chk_macos_junk.isChecked()
        cfg.prevent_sleep = self.chk_caffeinate.isChecked()
        cfg.checksum = self.chk_checksum.isChecked()
        cfg.ignore_existing = self.chk_ignore_existing.isChecked()
        cfg.compress = self.chk_compress.isChecked()
        cfg.delete_extra = self.chk_delete.isChecked()
        cfg.preserve_xattrs = self.chk_xattrs.isChecked() if self.chk_xattrs.isEnabled() else False
        cfg.notify_on_complete = self.chk_notify.isChecked()
        cfg.custom_excludes = self.excludes_edit.text().strip()
        cfg.bwlimit_kbps = self.bwlimit_spin.value()

    def apply_preset(self, preset: TransferPreset) -> None:
        self.source_picker.set_path(preset.source)
        self.dest_picker.set_path(preset.destination)
        self.copy_mode_selector.set_mode(
            "contents" if preset.copy_mode == "contents" else "folder"
        )
        self.chk_partial.setChecked(preset.preserve_partial)
        self.chk_macos_junk.setChecked(preset.exclude_macos_junk)
        self.chk_caffeinate.setChecked(preset.prevent_sleep)
        self.chk_checksum.setChecked(preset.checksum)
        self.chk_ignore_existing.setChecked(preset.ignore_existing)
        self.chk_compress.setChecked(preset.compress)
        self.chk_delete.setChecked(preset.delete_extra)
        if self.chk_xattrs.isEnabled():
            self.chk_xattrs.setChecked(preset.preserve_xattrs)
        self.excludes_edit.setText(preset.custom_excludes)
        self.bwlimit_spin.setValue(max(0, int(preset.bwlimit_kbps)))
        self.refresh_summaries()

    def to_preset(self, name: str) -> TransferPreset:
        return TransferPreset(
            name=name,
            source=self.source_picker.path(),
            destination=self.dest_picker.path(),
            copy_mode=self.current_copy_mode(),
            preserve_partial=self.chk_partial.isChecked(),
            exclude_macos_junk=self.chk_macos_junk.isChecked(),
            custom_excludes=self.excludes_edit.text().strip(),
            checksum=self.chk_checksum.isChecked(),
            delete_extra=self.chk_delete.isChecked(),
            compress=self.chk_compress.isChecked(),
            preserve_xattrs=self.chk_xattrs.isChecked(),
            ignore_existing=self.chk_ignore_existing.isChecked(),
            bwlimit_kbps=self.bwlimit_spin.value(),
            prevent_sleep=self.chk_caffeinate.isChecked(),
        )

    def build_options(self) -> TransferOptions:
        raw_excludes = [p.strip() for p in self.excludes_edit.text().split(",") if p.strip()]
        return TransferOptions(
            source=self.source_picker.path(),
            destination=self.dest_picker.path(),
            copy_mode=self.current_copy_mode(),
            preserve_partial=self.chk_partial.isChecked(),
            exclude_macos_junk=self.chk_macos_junk.isChecked(),
            custom_excludes=raw_excludes,
            checksum=self.chk_checksum.isChecked(),
            delete_extra=self.chk_delete.isChecked(),
            compress=self.chk_compress.isChecked(),
            preserve_xattrs=self.chk_xattrs.isChecked() and self.chk_xattrs.isEnabled(),
            ignore_existing=self.chk_ignore_existing.isChecked(),
            bwlimit_kbps=self.bwlimit_spin.value(),
            prevent_sleep=self.chk_caffeinate.isChecked(),
            rsync_path=self._rsync_binary.path if self._rsync_binary else None,
        )

    def _on_any_change(self, *_args) -> None:
        self.refresh_summaries()
        self.inputsChanged.emit()

    def refresh_summaries(self) -> None:
        src = self.source_picker.path()
        dst = self.dest_picker.path()
        mode = self.current_copy_mode()
        mirror_on = self.chk_delete.isChecked()

        self.delete_warning_lbl.setVisible(mirror_on)
        self.options_section.set_warning_badge("⚠ Mirror" if mirror_on else None)

        f_sum, f_tip = self.folders_widget.summary_text()
        self.folders_section.set_summary(f_sum, tooltip=f_tip)

        preview = compute_destination_preview(src, dst, mode)
        if mode == "folder":
            self.copy_mode_selector.set_preview_text(f"Result: {preview}")
            self.copy_mode_section.set_summary(f"Entire folder  →  {preview}", tooltip=preview)
        else:
            self.copy_mode_selector.set_preview_text(f"Result (contents into): {preview}")
            self.copy_mode_section.set_summary(f"Contents only  →  {preview}", tooltip=preview)

        active: list[str] = []
        for cb, short in (
            (self.chk_partial, "Partial"),
            (self.chk_macos_junk, "Skip clutter"),
            (self.chk_caffeinate, "Awake"),
            (self.chk_checksum, "Checksum"),
            (self.chk_ignore_existing, "Skip existing"),
            (self.chk_compress, "Compress"),
            (self.chk_notify, "Notify"),
            (self.chk_xattrs, "xattrs"),
            (self.chk_delete, "Mirror"),
        ):
            if cb.isEnabled() and cb.isChecked():
                active.append(short)
        self.options_section.set_summary(
            f"{len(active)} active · {', '.join(active)}" if active else "Defaults only"
        )

        excludes = [p.strip() for p in self.excludes_edit.text().split(",") if p.strip()]
        excl_str = (
            "No custom excludes"
            if not excludes
            else f"{len(excludes)} exclude{'s' if len(excludes) != 1 else ''}"
        )
        bw = self.bwlimit_spin.value()
        bw_str = "Unlimited" if bw == 0 else f"{bw:,} KB/s"
        self.filters_section.set_summary(f"{excl_str} · {bw_str}")

        if self._rsync_binary and src and dst:
            cmd = build_rsync_command(self.build_options(), self._rsync_binary, dry_run=False)
            self._current_command_str = format_command_for_display(cmd)
            self.cmd_preview_edit.setPlainText(self._current_command_str)
            self.command_section.set_summary(self._current_command_str)
            self.copy_cmd_btn.setEnabled(True)
        else:
            self._current_command_str = ""
            self.cmd_preview_edit.setPlainText(
                "Select source and destination folders to preview the rsync command."
            )
            self.command_section.set_summary("Select folders to preview")
            self.copy_cmd_btn.setEnabled(False)

    def _on_copy_command(self) -> None:
        if not self._current_command_str:
            return
        clipboard = QApplication.clipboard()
        if clipboard is not None:
            clipboard.setText(self._current_command_str)
        self.commandCopied.emit(self._current_command_str)
        self.copy_cmd_btn.setText("Copied!")
        QTimer.singleShot(1400, lambda: self.copy_cmd_btn.setText("Copy"))
