"""Reusable macOS-style collapsible card section with live collapsed summary."""

from __future__ import annotations

from typing import Optional

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QMouseEvent, QResizeEvent
from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)


class _ClickableHeader(QFrame):
    """Header frame emitting clicked() on left-click outside child buttons."""

    clicked = pyqtSignal()

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setObjectName("CollapsibleHeader")
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
        super().mouseReleaseEvent(event)


class CollapsibleSection(QFrame):
    """Card with clickable header, chevron indicator, live collapsed summary, and body."""

    toggled = pyqtSignal(bool)

    def __init__(
        self,
        title: str,
        expanded: bool = True,
        accent_color: Optional[str] = None,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("CollapsibleCard")
        self._expanded = bool(expanded)
        self._summary_full_text = ""

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        # Header row
        self.header = _ClickableHeader(self)
        self.header.setFixedHeight(36)
        self.header.clicked.connect(self.toggle)

        header_layout = QHBoxLayout(self.header)
        header_layout.setContentsMargins(12, 0, 10, 0)
        header_layout.setSpacing(7)

        self._chevron = QLabel()
        self._chevron.setObjectName("ChevronLabel")
        self._chevron.setFixedWidth(12)
        header_layout.addWidget(self._chevron)

        if accent_color:
            dot = QLabel()
            dot.setObjectName("SectionDot")
            dot.setStyleSheet(f"background-color: {accent_color}; border-radius: 4px;")
            header_layout.addWidget(dot, 0, Qt.AlignmentFlag.AlignVCenter)

        self._title_lbl = QLabel(title)
        self._title_lbl.setObjectName("SectionTitle")
        self._title_lbl.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Preferred)
        header_layout.addWidget(self._title_lbl)

        self._badge_lbl = QLabel()
        self._badge_lbl.setObjectName("WarningPill")
        self._badge_lbl.setVisible(False)
        header_layout.addWidget(self._badge_lbl)

        self._summary_lbl = QLabel()
        self._summary_lbl.setObjectName("SectionSummary")
        self._summary_lbl.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self._summary_lbl.setMinimumWidth(0)
        header_layout.addWidget(self._summary_lbl, stretch=1)

        self._actions_layout = QHBoxLayout()
        self._actions_layout.setContentsMargins(0, 0, 0, 0)
        self._actions_layout.setSpacing(6)
        header_layout.addLayout(self._actions_layout)

        outer.addWidget(self.header)

        # Divider (hidden when collapsed)
        self._divider = QFrame(self)
        self._divider.setObjectName("CollapsibleDivider")
        outer.addWidget(self._divider)

        # Body container
        self.body = QWidget(self)
        self.body_layout = QVBoxLayout(self.body)
        self.body_layout.setContentsMargins(12, 10, 12, 10)
        self.body_layout.setSpacing(8)
        outer.addWidget(self.body, stretch=1)

        self._apply_expanded_state()

    def is_expanded(self) -> bool:
        return self._expanded

    def set_expanded(self, expanded: bool, emit_signal: bool = True) -> None:
        new_val = bool(expanded)
        if self._expanded == new_val:
            return
        self._expanded = new_val
        self._apply_expanded_state()
        if emit_signal:
            self.toggled.emit(self._expanded)

    def toggle(self) -> None:
        self.set_expanded(not self._expanded, emit_signal=True)

    def add_header_widget(self, widget: QWidget) -> None:
        """Add an action widget (e.g. Copy / Clear / Save) right-aligned in the header."""
        widget.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self._actions_layout.addWidget(widget)

    def set_summary(self, text: str, tooltip: Optional[str] = None) -> None:
        """Update the collapsed summary text (automatically right-elided to fit header)."""
        self._summary_full_text = text.strip()
        self._summary_lbl.setToolTip(tooltip if tooltip is not None else self._summary_full_text)
        self._update_elided_summary()

    def set_warning_badge(self, text: Optional[str]) -> None:
        """Show or hide a compact warning pill in the header (visible even when collapsed)."""
        if text:
            self._badge_lbl.setText(text)
            self._badge_lbl.setVisible(True)
        else:
            self._badge_lbl.setVisible(False)

    def _apply_expanded_state(self) -> None:
        self._chevron.setText("▾" if self._expanded else "▸")
        self._divider.setVisible(self._expanded)
        self.body.setVisible(self._expanded)
        # Keep _summary_lbl visible as the flexible spacer so title stays left-aligned
        # and right-side action buttons never stretch.
        self._update_elided_summary()

    def _update_elided_summary(self) -> None:
        if self._expanded or not self._summary_full_text:
            self._summary_lbl.setText("")
            return
        avail = max(40, self._summary_lbl.width() - 12)
        elided = self._summary_lbl.fontMetrics().elidedText(
            self._summary_full_text,
            Qt.TextElideMode.ElideRight,
            avail,
        )
        self._summary_lbl.setText(elided)

    def resizeEvent(self, event: QResizeEvent) -> None:  # noqa: N802
        super().resizeEvent(event)
        self._update_elided_summary()
