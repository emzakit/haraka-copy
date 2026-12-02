"""Folder drag-and-drop selector, inline swap control, and Copy Mode tickbox cards."""

from __future__ import annotations

import os
from typing import Literal, Optional

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QDragEnterEvent, QDropEvent, QMouseEvent
from PyQt6.QtWidgets import (
    QCheckBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMenu,
    QPushButton,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from ..notifications import reveal_in_finder


class FolderDropRow(QFrame):
    """Compact folder picker row supporting Finder drag & drop, Browse, Recent, and Finder reveal."""

    pathChanged = pyqtSignal(str)

    def __init__(
        self,
        label_text: str,
        placeholder: str,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("FolderDropRow")
        self.setAcceptDrops(True)
        self._label_text = label_text
        self._recents: list[str] = []
        self._dragging = False

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 3, 4, 3)
        layout.setSpacing(4)

        title = QLabel(label_text)
        title.setObjectName("SectionSubTitle")
        layout.addWidget(title)

        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(6)

        self.line_edit = QLineEdit()
        self.line_edit.setPlaceholderText(placeholder)
        self.line_edit.setClearButtonEnabled(True)
        self.line_edit.textChanged.connect(self._on_text_changed)
        row.addWidget(self.line_edit, stretch=1)

        self.recent_btn = QToolButton()
        self.recent_btn.setText("Recent")
        self.recent_btn.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
        self.recent_btn.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.recent_btn.setToolTip(f"Recent {label_text.lower()} folders")
        self._recent_menu = QMenu(self)
        self.recent_btn.setMenu(self._recent_menu)
        row.addWidget(self.recent_btn)

        self.browse_btn = QPushButton("Browse…")
        self.browse_btn.setToolTip(f"Choose {label_text.lower()} folder")
        self.browse_btn.clicked.connect(self._browse_folder)
        row.addWidget(self.browse_btn)

        self.finder_btn = QPushButton("Finder")
        self.finder_btn.setToolTip("Open folder in Finder")
        self.finder_btn.clicked.connect(lambda: reveal_in_finder(self.path()))
        self.finder_btn.setEnabled(False)
        row.addWidget(self.finder_btn)

        layout.addLayout(row)
        self._rebuild_recents_menu()

    def path(self) -> str:
        return self.line_edit.text().strip()

    def set_path(self, path: str) -> None:
        cleaned = path.strip()
        self.line_edit.setText(cleaned)
        self.line_edit.setToolTip(cleaned)

    def set_recents(self, recents: list[str]) -> None:
        self._recents = list(recents)
        self._rebuild_recents_menu()

    def set_inputs_enabled(self, enabled: bool) -> None:
        self.line_edit.setEnabled(enabled)
        self.browse_btn.setEnabled(enabled)
        self.recent_btn.setEnabled(enabled and bool(self._recents))
        self.setAcceptDrops(enabled)

    def _rebuild_recents_menu(self) -> None:
        self._recent_menu.clear()
        if not self._recents:
            action = self._recent_menu.addAction("(No recent folders)")
            action.setEnabled(False)
            self.recent_btn.setEnabled(False)
            return
        self.recent_btn.setEnabled(self.line_edit.isEnabled())
        for folder in self._recents:
            action = self._recent_menu.addAction(folder)
            action.triggered.connect(lambda checked=False, p=folder: self.set_path(p))

    def _on_text_changed(self, text: str) -> None:
        cleaned = text.strip()
        self.finder_btn.setEnabled(bool(cleaned) and os.path.exists(cleaned))
        self.pathChanged.emit(cleaned)

    def _browse_folder(self) -> None:
        start_dir = self.path()
        if not start_dir or not os.path.isdir(start_dir):
            start_dir = os.path.expanduser("~")
        chosen = QFileDialog.getExistingDirectory(
            self,
            f"Select {self._label_text} Folder",
            start_dir,
            QFileDialog.Option.ShowDirsOnly,
        )
        if chosen:
            self.set_path(chosen)

    def _extract_dropped_folder(self, event: QDragEnterEvent | QDropEvent) -> Optional[str]:
        mime = event.mimeData()
        if mime is None or not mime.hasUrls():
            return None
        for url in mime.urls():
            if url.isLocalFile():
                local = url.toLocalFile()
                if os.path.isdir(local):
                    return local
                parent = os.path.dirname(local)
                if parent and os.path.isdir(parent):
                    return parent
        return None

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:  # noqa: N802
        if self._extract_dropped_folder(event) is not None:
            event.acceptProposedAction()
            self._set_drag_highlight(True)
        else:
            event.ignore()

    def dragLeaveEvent(self, event) -> None:  # noqa: N802
        self._set_drag_highlight(False)
        super().dragLeaveEvent(event)

    def dropEvent(self, event: QDropEvent) -> None:  # noqa: N802
        self._set_drag_highlight(False)
        folder = self._extract_dropped_folder(event)
        if folder is not None:
            self.set_path(folder)
            event.acceptProposedAction()
        else:
            event.ignore()

    def _set_drag_highlight(self, active: bool) -> None:
        if self._dragging == active:
            return
        self._dragging = active
        self.setProperty("dragActive", active)
        self.style().unpolish(self)
        self.style().polish(self)


class UnifiedFoldersWidget(QWidget):
    """Unified Source + Destination rows with a space-saving inline Swap button."""

    pathsChanged = pyqtSignal()
    swapRequested = pyqtSignal()

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        grid = QGridLayout(self)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setHorizontalSpacing(8)
        grid.setVerticalSpacing(6)

        self.source_picker = FolderDropRow(
            "Source",
            "Drag & drop source folder here or click Browse…",
        )
        self.dest_picker = FolderDropRow(
            "Destination",
            "Drag & drop destination folder here or click Browse…",
        )
        self.source_picker.pathChanged.connect(lambda _: self.pathsChanged.emit())
        self.dest_picker.pathChanged.connect(lambda _: self.pathsChanged.emit())

        self.swap_btn = QToolButton()
        self.swap_btn.setObjectName("SwapInlineBtn")
        self.swap_btn.setText("⇅")
        self.swap_btn.setToolTip("Swap Source & Destination (⌘⇧S)")
        self.swap_btn.setFixedHeight(48)
        self.swap_btn.clicked.connect(self.swapRequested.emit)

        grid.addWidget(self.source_picker, 0, 0)
        grid.addWidget(self.dest_picker, 1, 0)
        grid.addWidget(self.swap_btn, 0, 1, 2, 1, Qt.AlignmentFlag.AlignVCenter)
        grid.setColumnStretch(0, 1)

    def set_inputs_enabled(self, enabled: bool) -> None:
        self.source_picker.set_inputs_enabled(enabled)
        self.dest_picker.set_inputs_enabled(enabled)
        self.swap_btn.setEnabled(enabled)

    def summary_text(self) -> tuple[str, str]:
        """Return (short_summary, full_tooltip) for the collapsed Folders header."""
        src = self.source_picker.path()
        dst = self.dest_picker.path()
        if not src and not dst:
            return "Select source & destination", "No folders selected"
        src_name = os.path.basename(os.path.normpath(src)) if src else "…"
        dst_name = os.path.basename(os.path.normpath(dst)) if dst else "…"
        return f"{src_name}  →  {dst_name}", f"Source: {src or '—'}\nDestination: {dst or '—'}"


class CopyModeOptionCard(QFrame):
    """Clickable card wrapping one copy-mode tickbox with a short explanatory subtitle."""

    cardClicked = pyqtSignal()

    def __init__(
        self,
        title: str,
        subtitle: str,
        tooltip: str,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("CopyModeOptionCard")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip(tooltip)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 7, 10, 7)
        layout.setSpacing(2)

        self.checkbox = QCheckBox(title)
        self.checkbox.setObjectName("SectionSubTitle")
        self.checkbox.setToolTip(tooltip)
        layout.addWidget(self.checkbox)

        sub = QLabel(subtitle)
        sub.setObjectName("MutedHint")
        sub.setContentsMargins(20, 0, 0, 0)
        layout.addWidget(sub)

    def set_selected(self, selected: bool) -> None:
        self.setProperty("selected", selected)
        self.style().unpolish(self)
        self.style().polish(self)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton and self.checkbox.isEnabled():
            self.cardClicked.emit()
        super().mouseReleaseEvent(event)


class CopyModeSelector(QWidget):
    """Mutually exclusive Copy Entire Folder vs Copy Contents Only tickbox cards + preview."""

    modeChanged = pyqtSignal(str)

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        cards_row = QHBoxLayout()
        cards_row.setSpacing(8)

        self.entire_card = CopyModeOptionCard(
            "Copy entire folder",
            "Creates folder inside destination",
            "Copies the source folder itself into the destination (rsync without trailing slash).",
        )
        self.contents_card = CopyModeOptionCard(
            "Copy contents only",
            "Copies items directly inside",
            "Copies only the files and subfolders inside source into destination (rsync trailing /).",
        )

        self.chk_entire_folder = self.entire_card.checkbox
        self.chk_contents_only = self.contents_card.checkbox

        self.chk_entire_folder.clicked.connect(self._on_entire_clicked)
        self.chk_contents_only.clicked.connect(self._on_contents_clicked)
        self.entire_card.cardClicked.connect(lambda: self.set_mode("folder"))
        self.contents_card.cardClicked.connect(lambda: self.set_mode("contents"))

        cards_row.addWidget(self.entire_card, stretch=1)
        cards_row.addWidget(self.contents_card, stretch=1)
        layout.addLayout(cards_row)

        self.preview_banner = QLabel()
        self.preview_banner.setObjectName("PreviewBanner")
        self.preview_banner.setWordWrap(True)
        self.preview_banner.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        layout.addWidget(self.preview_banner)

        self.set_mode("folder", emit_signal=False)

    def mode(self) -> Literal["folder", "contents"]:
        return "contents" if self.chk_contents_only.isChecked() else "folder"

    def set_mode(self, mode: Literal["folder", "contents"], emit_signal: bool = True) -> None:
        normalized: Literal["folder", "contents"] = "contents" if mode == "contents" else "folder"
        self.chk_entire_folder.blockSignals(True)
        self.chk_contents_only.blockSignals(True)
        self.chk_entire_folder.setChecked(normalized == "folder")
        self.chk_contents_only.setChecked(normalized == "contents")
        self.chk_entire_folder.blockSignals(False)
        self.chk_contents_only.blockSignals(False)

        self.entire_card.set_selected(normalized == "folder")
        self.contents_card.set_selected(normalized == "contents")
        if emit_signal:
            self.modeChanged.emit(normalized)

    def _on_entire_clicked(self, checked: bool) -> None:
        self.set_mode("folder" if checked else "contents")

    def _on_contents_clicked(self, checked: bool) -> None:
        self.set_mode("contents" if checked else "folder")

    def set_inputs_enabled(self, enabled: bool) -> None:
        self.chk_entire_folder.setEnabled(enabled)
        self.chk_contents_only.setEnabled(enabled)

    def set_preview_text(self, text: str) -> None:
        self.preview_banner.setText(text)
