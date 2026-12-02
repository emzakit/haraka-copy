"""Main PyQt6 window orchestrating TopBar, ConfigWorkspace, ActivitySidebar, and BottomBar."""

from __future__ import annotations

import os
from typing import Literal, Optional

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QCloseEvent, QKeySequence, QPalette, QPixmap, QShortcut
from PyQt6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSizePolicy,
    QSplitter,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from .. import APP_NAME, __version__
from ..config import AppConfig, load_config, save_config
from ..engine import (
    DryRunSummary,
    ProgressSnapshot,
    RsyncBinaryInfo,
    TransferOptions,
    TransferState,
    build_rsync_command,
    compute_destination_preview,
    detect_rsync_binary,
    format_bytes,
    format_command_for_display,
    validate_options,
)
from ..notifications import send_macos_notification
from .activity_sidebar import ActivitySidebar
from .config_panel import ConfigWorkspace
from .preview_dialog import DryRunPreviewDialog
from .theme import build_palette, build_stylesheet
from .workers import DryRunWorker, TransferWorker


class MainWindow(QMainWindow):
    """Two-column macOS Haraka Copy window with collapsible sections and live activity sidebar."""

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(f"{APP_NAME} {__version__}")
        self.setMinimumSize(880, 580)
        self.resize(1060, 680)

        self.config: AppConfig = load_config()
        self.worker: Optional[TransferWorker] = None
        self.dry_run_worker: Optional[DryRunWorker] = None
        self._rsync_binary: Optional[RsyncBinaryInfo] = None
        self._rsync_error: Optional[str] = None
        self._dark_mode: bool = False

        try:
            self._rsync_binary = detect_rsync_binary()
        except Exception as exc:
            self._rsync_error = str(exc)

        self._apply_theme()
        self._build_ui()
        self._setup_shortcuts()
        self.workspace.load_from_config(self.config)
        self._refresh_presets_combo()
        self._sync_bottom_mirror_pill()
        self._set_ui_for_state(TransferState.IDLE)

        if self._rsync_error:
            self.sidebar.append_log(f"[ERROR] {self._rsync_error}")

    # Convenience accessors for clean ergonomics and testability
    @property
    def source_picker(self):
        return self.workspace.source_picker

    @property
    def dest_picker(self):
        return self.workspace.dest_picker

    @property
    def chk_entire_folder(self) -> QCheckBox:
        return self.workspace.copy_mode_selector.chk_entire_folder

    @property
    def chk_contents_only(self) -> QCheckBox:
        return self.workspace.copy_mode_selector.chk_contents_only

    @property
    def preview_banner(self) -> QLabel:
        return self.workspace.copy_mode_selector.preview_banner

    @property
    def cmd_preview_edit(self) -> QPlainTextEdit:
        return self.workspace.cmd_preview_edit

    def current_copy_mode(self) -> Literal["folder", "contents"]:
        return self.workspace.current_copy_mode()

    def _apply_theme(self, force_dark: Optional[bool] = None) -> None:
        if force_dark is None:
            app = QApplication.instance()
            dark_mode = False
            if app is not None:
                dark_mode = app.palette().color(QPalette.ColorRole.Window).lightness() < 128
        else:
            dark_mode = bool(force_dark)
        self._dark_mode = dark_mode
        palette = build_palette(dark_mode)
        self.setPalette(palette)
        app = QApplication.instance()
        if app is not None:
            app.setPalette(palette)
        self.setStyleSheet(build_stylesheet(dark_mode))
        if hasattr(self, "theme_toggle_btn"):
            self.theme_toggle_btn.setText("☀" if dark_mode else "☾")
            self.theme_toggle_btn.setToolTip(
                "Switch to Light Mode" if dark_mode else "Switch to Dark Mode"
            )

    # ---- Layout Assembly ----

    def _build_ui(self) -> None:
        root = QWidget()
        root.setObjectName("CentralRoot")
        self.setCentralWidget(root)

        outer = QVBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        # Vibrant 3px sunset-to-cyan brand ribbon across the very top edge
        ribbon = QFrame()
        ribbon.setObjectName("AccentRibbon")
        ribbon.setFixedHeight(3)
        outer.addWidget(ribbon)

        outer.addWidget(self._build_top_bar())
        outer.addWidget(self._build_splitter(), stretch=1)
        outer.addWidget(self._build_bottom_bar())

    def _build_top_bar(self) -> QFrame:
        bar = QFrame()
        bar.setObjectName("TopBar")
        bar.setFixedHeight(52)

        row = QHBoxLayout(bar)
        row.setContentsMargins(16, 0, 16, 0)
        row.setSpacing(10)

        # Mini Haraka Copy brand icon right in the toolbar
        from ..main import render_app_icon_image

        icon_lbl = QLabel()
        icon_pix = QPixmap.fromImage(render_app_icon_image(64)).scaled(
            26,
            26,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        icon_lbl.setPixmap(icon_pix)
        icon_lbl.setFixedSize(26, 26)
        row.addWidget(icon_lbl, 0, Qt.AlignmentFlag.AlignVCenter)

        title_lbl = QLabel(APP_NAME)
        title_lbl.setObjectName("AppTitle")
        row.addWidget(title_lbl)

        engine_pill = QLabel(
            self._rsync_binary.short_name if self._rsync_binary else "rsync missing"
        )
        engine_pill.setObjectName("EnginePill")
        engine_pill.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        engine_pill.setToolTip(
            self._rsync_binary.display_name
            if self._rsync_binary
            else (self._rsync_error or "rsync not found")
        )
        row.addWidget(engine_pill, 0, Qt.AlignmentFlag.AlignVCenter)
        row.addStretch()

        preset_lbl = QLabel("Presets:")
        preset_lbl.setObjectName("MutedHint")
        self.preset_combo = QComboBox()
        self.preset_combo.setMinimumWidth(155)
        self.preset_combo.currentIndexChanged.connect(self._on_preset_selected)

        self.save_preset_btn = QPushButton("Save…")
        self.save_preset_btn.setToolTip("Save current folders and options as a reusable preset")
        self.save_preset_btn.clicked.connect(self._on_save_preset)

        self.del_preset_btn = QPushButton("Delete")
        self.del_preset_btn.setToolTip("Delete selected preset")
        self.del_preset_btn.clicked.connect(self._on_delete_preset)

        self.theme_toggle_btn = QToolButton()
        self.theme_toggle_btn.setText("☀" if self._dark_mode else "☾")
        self.theme_toggle_btn.setToolTip(
            "Switch to Light Mode" if self._dark_mode else "Switch to Dark Mode"
        )
        self.theme_toggle_btn.clicked.connect(lambda: self._apply_theme(not self._dark_mode))

        self.sidebar_toggle_btn = QToolButton()
        self.sidebar_toggle_btn.setObjectName("SidebarToggleBtn")
        self.sidebar_toggle_btn.setText("◫ Activity")
        self.sidebar_toggle_btn.setCheckable(True)
        self.sidebar_toggle_btn.setChecked(self.config.sidebar_visible)
        self.sidebar_toggle_btn.setToolTip("Show or hide the Activity & Log sidebar (⌘\\)")
        self.sidebar_toggle_btn.toggled.connect(self._on_sidebar_toggled)

        row.addWidget(preset_lbl)
        row.addWidget(self.preset_combo)
        row.addWidget(self.save_preset_btn)
        row.addWidget(self.del_preset_btn)
        row.addSpacing(4)
        row.addWidget(self.theme_toggle_btn)
        row.addWidget(self.sidebar_toggle_btn)
        return bar

    def _build_splitter(self) -> QSplitter:
        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        self.splitter.setHandleWidth(1)
        self.splitter.setChildrenCollapsible(False)

        self.workspace = ConfigWorkspace(self.config, self._rsync_binary)
        self.workspace.inputsChanged.connect(self._sync_bottom_mirror_pill)
        self.workspace.sectionToggled.connect(self._on_section_toggled)
        self.workspace.commandCopied.connect(
            lambda _: self.sidebar.append_log("Copied rsync command to clipboard.")
        )

        self.sidebar = ActivitySidebar(
            progress_expanded=self.config.section_expanded("progress"),
            log_expanded=self.config.section_expanded("log"),
        )
        self.sidebar.sectionToggled.connect(self._on_section_toggled)
        self.sidebar.setVisible(self.config.sidebar_visible)

        self.splitter.addWidget(self.workspace)
        self.splitter.addWidget(self.sidebar)
        self.splitter.setStretchFactor(0, 58)
        self.splitter.setStretchFactor(1, 42)
        if len(self.config.splitter_sizes) == 2 and all(s > 100 for s in self.config.splitter_sizes):
            self.splitter.setSizes(self.config.splitter_sizes)
        else:
            self.splitter.setSizes([615, 445])
        return self.splitter

    def _build_bottom_bar(self) -> QFrame:
        bar = QFrame()
        bar.setObjectName("BottomBar")
        bar.setFixedHeight(54)

        row = QHBoxLayout(bar)
        row.setContentsMargins(16, 0, 16, 0)
        row.setSpacing(10)

        self.preview_btn = QPushButton("Preview Changes (Dry Run)")
        self.preview_btn.setToolTip("Inspect files to copy or delete without modifying anything (⌘P)")
        self.preview_btn.clicked.connect(self._on_preview_clicked)

        self.mirror_bar_pill = QLabel("⚠ Mirror (--delete) active")
        self.mirror_bar_pill.setObjectName("WarningPill")
        self.mirror_bar_pill.setVisible(False)

        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.setObjectName("CancelButton")
        self.cancel_btn.setToolTip("Cancel current transfer (⌘.)")
        self.cancel_btn.setEnabled(False)
        self.cancel_btn.clicked.connect(self._on_cancel_clicked)

        self.pause_btn = QPushButton("⏸ Pause")
        self.pause_btn.setObjectName("PauseButton")
        self.pause_btn.setEnabled(False)
        self.pause_btn.clicked.connect(self._on_pause_resume_clicked)

        self.start_btn = QPushButton("⚡ Start Copy")
        self.start_btn.setObjectName("PrimaryButton")
        self.start_btn.setToolTip("Start rsync copy (⌘↩)")
        self.start_btn.clicked.connect(self._on_start_clicked)

        row.addWidget(self.preview_btn)
        row.addWidget(self.mirror_bar_pill)
        row.addStretch()
        row.addWidget(self.cancel_btn)
        row.addWidget(self.pause_btn)
        row.addWidget(self.start_btn)
        return bar

    def _setup_shortcuts(self) -> None:
        QShortcut(QKeySequence("Ctrl+Return"), self).activated.connect(self._shortcut_start)
        QShortcut(QKeySequence("Ctrl+Enter"), self).activated.connect(self._shortcut_start)
        QShortcut(QKeySequence("Ctrl+P"), self).activated.connect(self._shortcut_preview)
        QShortcut(QKeySequence("Ctrl+Shift+S"), self).activated.connect(self._shortcut_swap)
        QShortcut(QKeySequence("Ctrl+\\"), self).activated.connect(self.sidebar_toggle_btn.toggle)
        QShortcut(QKeySequence("Ctrl+."), self).activated.connect(self._shortcut_cancel)

    def _shortcut_start(self) -> None:
        if self.start_btn.isEnabled():
            self._on_start_clicked()

    def _shortcut_preview(self) -> None:
        if self.preview_btn.isEnabled():
            self._on_preview_clicked()

    def _shortcut_swap(self) -> None:
        if self.workspace.folders_widget.swap_btn.isEnabled():
            self.workspace.swap_folders()

    def _shortcut_cancel(self) -> None:
        if self.cancel_btn.isEnabled():
            self._on_cancel_clicked()

    # ---- Config & Presets ----

    def _on_section_toggled(self, key: str, expanded: bool) -> None:
        self.config.set_section_expanded(key, expanded)

    def _on_sidebar_toggled(self, visible: bool) -> None:
        self.sidebar.setVisible(visible)
        self.config.sidebar_visible = visible

    def _sync_bottom_mirror_pill(self) -> None:
        self.mirror_bar_pill.setVisible(self.workspace.chk_delete.isChecked())

    def _persist_current_state(self) -> None:
        self.workspace.write_to_config(self.config)
        self.config.sidebar_visible = self.sidebar.isVisible()
        if self.sidebar.isVisible():
            sizes = self.splitter.sizes()
            if len(sizes) == 2 and all(s > 100 for s in sizes):
                self.config.splitter_sizes = sizes
        save_config(self.config)

    def _refresh_presets_combo(self, select_name: Optional[str] = None) -> None:
        self.preset_combo.blockSignals(True)
        self.preset_combo.clear()
        self.preset_combo.addItem("Load Preset…", None)
        for preset in self.config.get_presets():
            self.preset_combo.addItem(preset.name, preset.name)
        if select_name:
            idx = self.preset_combo.findData(select_name)
            if idx >= 0:
                self.preset_combo.setCurrentIndex(idx)
        self.preset_combo.blockSignals(False)
        self.del_preset_btn.setEnabled(self.preset_combo.currentData() is not None)

    def _on_preset_selected(self, index: int) -> None:
        name = self.preset_combo.itemData(index)
        self.del_preset_btn.setEnabled(name is not None)
        if not name:
            return
        for preset in self.config.get_presets():
            if preset.name == name:
                self.workspace.apply_preset(preset)
                self._sync_bottom_mirror_pill()
                self.sidebar.append_log(f"Loaded preset '{preset.name}'.")
                break

    def _on_save_preset(self) -> None:
        src = self.source_picker.path()
        default_name = f"{os.path.basename(os.path.normpath(src))} Backup" if src else ""
        name, ok = QInputDialog.getText(
            self, "Save Transfer Preset", "Preset name:", text=default_name
        )
        cleaned = name.strip()
        if not ok or not cleaned:
            return
        self.config.save_preset(self.workspace.to_preset(cleaned))
        save_config(self.config)
        self._refresh_presets_combo(select_name=cleaned)
        self.sidebar.append_log(f"Saved preset '{cleaned}'.")

    def _on_delete_preset(self) -> None:
        name = self.preset_combo.currentData()
        if not name:
            return
        reply = QMessageBox.question(
            self,
            "Delete Preset",
            f"Delete saved preset '{name}'?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.config.delete_preset(name)
            save_config(self.config)
            self._refresh_presets_combo()
            self.sidebar.append_log(f"Deleted preset '{name}'.")

    # ---- Transfer Lifecycle ----

    def _validate_before_run(self, options: TransferOptions) -> bool:
        if self._rsync_binary is None:
            QMessageBox.critical(
                self,
                "rsync Not Found",
                self._rsync_error or "Could not locate rsync on this Mac.",
            )
            return False
        errors = validate_options(options)
        if errors:
            QMessageBox.warning(self, "Invalid Transfer Setup", "\n\n".join(errors))
            return False
        return True

    def _ensure_sidebar_visible(self) -> None:
        if not self.sidebar.isVisible():
            self.sidebar_toggle_btn.setChecked(True)

    def _on_preview_clicked(self) -> None:
        options = self.workspace.build_options()
        if not self._validate_before_run(options):
            return

        self._ensure_sidebar_visible()
        self.preview_btn.setEnabled(False)
        self.start_btn.setEnabled(False)
        self.sidebar.set_scanning_preview_mode()

        self.dry_run_worker = DryRunWorker(options, self)
        self.dry_run_worker.previewReady.connect(
            lambda summary: self._on_preview_ready(summary, options)
        )
        self.dry_run_worker.previewFailed.connect(self._on_preview_failed)
        self.dry_run_worker.start()

    def _on_preview_ready(self, summary: DryRunSummary, options: TransferOptions) -> None:
        self._set_ui_for_state(TransferState.IDLE)
        self.sidebar.reset_idle(
            f"Preview: {summary.files_to_transfer:,} file(s), {format_bytes(summary.total_transfer_size)}"
        )
        self.sidebar.append_log(
            f"Dry run preview: {summary.files_to_transfer} file(s) ({format_bytes(summary.total_transfer_size)})"
            + (f", {summary.files_to_delete} to delete" if summary.files_to_delete else "")
        )

        assert self._rsync_binary is not None
        cmd_str = format_command_for_display(
            build_rsync_command(options, self._rsync_binary, dry_run=False)
        )
        dst_preview = compute_destination_preview(
            options.source, options.destination, options.copy_mode
        )
        dialog = DryRunPreviewDialog(summary, dst_preview, cmd_str, self)
        dialog.exec()
        if dialog.start_requested:
            self._on_start_clicked()

    def _on_preview_failed(self, err: str) -> None:
        self._set_ui_for_state(TransferState.IDLE)
        self.sidebar.reset_idle("Dry run failed")
        self.sidebar.append_log(f"[ERROR] Dry run failed: {err}")
        QMessageBox.critical(self, "Dry Run Failed", err)

    def _on_start_clicked(self) -> None:
        options = self.workspace.build_options()
        if not self._validate_before_run(options):
            return

        if options.delete_extra:
            dst_preview = compute_destination_preview(
                options.source, options.destination, options.copy_mode
            )
            reply = QMessageBox.warning(
                self,
                "Confirm Mirror Mode (--delete)",
                f"Mirror mode is enabled.\n\n"
                f"Any files in:\n{dst_preview}\n"
                f"that are NOT present in the source folder will be PERMANENTLY DELETED.\n\n"
                f"Continue with this copy?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
                QMessageBox.StandardButton.Cancel,
            )
            if reply != QMessageBox.StandardButton.Yes:
                return

        self.config.add_recent_source(options.source)
        self.config.add_recent_destination(options.destination)
        self.source_picker.set_recents(self.config.recent_sources)
        self.dest_picker.set_recents(self.config.recent_destinations)
        self._persist_current_state()

        self._ensure_sidebar_visible()
        self.sidebar.reset_for_new_transfer()
        self._set_ui_for_state(TransferState.SCANNING)
        self.sidebar.append_log("─" * 44)
        self.sidebar.append_log(
            f"Starting ({options.copy_mode}): {options.source} → {options.destination}"
        )

        self.worker = TransferWorker(options, self)
        self.worker.progressUpdated.connect(self._on_progress_updated)
        self.worker.logEmitted.connect(self.sidebar.append_log)
        self.worker.transferFinished.connect(self._on_transfer_finished)
        self.worker.start()

    def _on_pause_resume_clicked(self) -> None:
        if self.worker is None:
            return
        state = self.worker.runner.state
        if state == TransferState.PAUSED:
            if self.worker.resume():
                self._set_ui_for_state(TransferState.RUNNING)
        elif state in (TransferState.RUNNING, TransferState.SCANNING):
            if self.worker.pause():
                self._set_ui_for_state(TransferState.PAUSED)

    def _on_cancel_clicked(self) -> None:
        if self.worker is None or not self.worker.runner.is_active():
            return
        reply = QMessageBox.question(
            self,
            "Cancel Transfer",
            "Stop the current rsync transfer?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.cancel_btn.setEnabled(False)
            self.pause_btn.setEnabled(False)
            self.worker.cancel()

    def _set_ui_for_state(self, state: TransferState) -> None:
        active = state in (
            TransferState.SCANNING,
            TransferState.RUNNING,
            TransferState.PAUSED,
            TransferState.CANCELLING,
        )

        self.workspace.set_inputs_enabled(not active)
        self.preset_combo.setEnabled(not active)
        self.save_preset_btn.setEnabled(not active)
        self.del_preset_btn.setEnabled((not active) and self.preset_combo.currentData() is not None)

        self.preview_btn.setEnabled(not active)
        self.start_btn.setEnabled(not active)
        self.cancel_btn.setEnabled(active and state != TransferState.CANCELLING)

        if state == TransferState.PAUSED:
            self.pause_btn.setEnabled(True)
            self.pause_btn.setText("▶ Continue")
        elif state in (TransferState.RUNNING, TransferState.SCANNING):
            self.pause_btn.setEnabled(True)
            self.pause_btn.setText("⏸ Pause")
        else:
            self.pause_btn.setEnabled(False)
            self.pause_btn.setText("⏸ Pause")

    def _on_progress_updated(self, snap: ProgressSnapshot) -> None:
        self._set_ui_for_state(snap.state)
        self.sidebar.update_progress(snap)

    def _on_transfer_finished(self, snap: ProgressSnapshot) -> None:
        self._on_progress_updated(snap)
        self.worker = None

        if self.workspace.chk_notify.isChecked():
            if snap.state == TransferState.COMPLETED:
                send_macos_notification(APP_NAME, snap.status_message, play_sound=True)
            elif snap.state == TransferState.ERROR:
                send_macos_notification(f"{APP_NAME} — Error", snap.status_message, play_sound=True)

        if snap.state == TransferState.ERROR and snap.error_message:
            QMessageBox.warning(self, snap.status_message, snap.error_message)

    def closeEvent(self, event: QCloseEvent) -> None:  # noqa: N802
        self._persist_current_state()
        if self.worker is not None and self.worker.isRunning():
            reply = QMessageBox.warning(
                self,
                "Transfer In Progress",
                "A copy is currently running. Cancel the transfer and quit Haraka Copy?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if reply != QMessageBox.StandardButton.Yes:
                event.ignore()
                return
            self.worker.cancel()
            self.worker.wait(3000)
        event.accept()
