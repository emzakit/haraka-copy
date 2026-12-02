"""Modal dialog presenting rsync dry-run preview changes."""

from __future__ import annotations

from typing import Optional

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ..engine import DryRunSummary, format_bytes


class DryRunPreviewDialog(QDialog):
    """Modal dialog showing dry-run scan results with one-click Start Copy Now."""

    def __init__(
        self,
        summary: DryRunSummary,
        destination_preview: str,
        command_str: str,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Dry Run Preview — Changes to Apply")
        self.resize(680, 460)
        self.start_requested = False

        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        headline = QLabel(f"Destination: {destination_preview}")
        headline.setWordWrap(True)
        headline.setObjectName("SectionSubTitle")
        layout.addWidget(headline)

        stats_text = (
            f"<b>Files to transfer:</b> {summary.files_to_transfer:,}  •  "
            f"<b>Transfer size:</b> {format_bytes(summary.total_transfer_size)}  •  "
            f"<b>Total scanned:</b> {summary.total_files:,} ({format_bytes(summary.total_file_size)})"
        )
        if summary.files_to_delete > 0:
            stats_text += (
                f"  •  <b style='color:#e5534b;'>Files to delete: {summary.files_to_delete:,}</b>"
            )

        stats_label = QLabel(stats_text)
        stats_label.setWordWrap(True)
        layout.addWidget(stats_label)

        details = QPlainTextEdit()
        details.setReadOnly(True)
        details.setObjectName("MonoLog")
        if summary.itemized_changes:
            preview_lines = summary.itemized_changes[:2000]
            body = "\n".join(preview_lines)
            if len(summary.itemized_changes) > 2000:
                body += f"\n… ({len(summary.itemized_changes) - 2000:,} more entries omitted)"
            details.setPlainText(body)
        elif summary.files_to_transfer == 0 and summary.files_to_delete == 0:
            details.setPlainText("Everything is already up to date — no files need to be copied.")
        else:
            details.setPlainText(summary.raw_output.strip())
        layout.addWidget(details, stretch=1)

        cmd_label = QLabel(f"Command: {command_str}")
        cmd_label.setWordWrap(True)
        cmd_label.setObjectName("MutedHint")
        cmd_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        layout.addWidget(cmd_label)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        start_btn = QPushButton("Start Copy Now")
        start_btn.setObjectName("PrimaryButton")
        start_btn.clicked.connect(self._on_start)
        buttons.addButton(start_btn, QDialogButtonBox.ButtonRole.AcceptRole)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _on_start(self) -> None:
        self.start_requested = True
        self.accept()
