"""Entry point for Haraka Copy GUI application."""

from __future__ import annotations

import os
import sys

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QIcon, QImage, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap
from PyQt6.QtWidgets import QApplication

from . import APP_NAME
from .ui.main_window import MainWindow


def render_app_icon_image(size: int = 256) -> QImage:
    """Render a crisp macOS-style vector icon at exact pixel size (DPI-independent)."""
    image = QImage(size, size, QImage.Format.Format_ARGB32)
    image.fill(Qt.GlobalColor.transparent)

    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

    margin = size * 0.06
    rect_size = size - 2 * margin
    radius = rect_size * 0.22

    # Rounded macOS squircle background with vibrant blue gradient
    grad = QLinearGradient(0, margin, 0, size - margin)
    grad.setColorAt(0.0, QColor("#2fa4ff"))
    grad.setColorAt(1.0, QColor("#0059d6"))

    bg_path = QPainterPath()
    bg_path.addRoundedRect(margin, margin, rect_size, rect_size, radius, radius)
    painter.fillPath(bg_path, grad)

    # Subtle inner border highlight
    painter.setPen(QPen(QColor(255, 255, 255, 55), max(1.0, size * 0.012)))
    painter.drawPath(bg_path)

    # Stylized overlapping folders + fast double-chevron arrow in crisp white
    painter.setPen(Qt.PenStyle.NoPen)

    # Back folder (translucent)
    painter.setBrush(QColor(255, 255, 255, 110))
    back_folder = QPainterPath()
    back_folder.addRoundedRect(size * 0.20, size * 0.26, size * 0.44, size * 0.34, size * 0.05, size * 0.05)
    painter.drawPath(back_folder)

    # Front folder (bright white)
    painter.setBrush(QColor(255, 255, 255, 240))
    front_folder = QPainterPath()
    front_folder.addRoundedRect(size * 0.34, size * 0.40, size * 0.46, size * 0.34, size * 0.05, size * 0.05)
    painter.drawPath(front_folder)

    # Blue fast-forward / sync arrows inside front folder
    pen = QPen(QColor("#0066e6"), max(1.5, size * 0.045))
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    painter.setPen(pen)
    painter.setBrush(Qt.BrushStyle.NoBrush)

    cy = size * 0.57
    for offset in (0.47, 0.59):
        arrow = QPainterPath()
        arrow.moveTo(size * offset, cy - size * 0.08)
        arrow.lineTo(size * (offset + 0.08), cy)
        arrow.lineTo(size * offset, cy + size * 0.08)
        painter.drawPath(arrow)

    painter.end()
    return image


def create_app_icon(size: int = 256) -> QIcon:
    """Return a QIcon for the window & dock."""
    return QIcon(QPixmap.fromImage(render_app_icon_image(size)))


def main() -> int:
    # Ensure standard macOS paths (Homebrew + system) are on PATH even when launched from Finder .app
    extra_paths = ["/opt/homebrew/bin", "/usr/local/bin", "/usr/bin", "/bin"]
    current_path = os.environ.get("PATH", "")
    parts = [p for p in current_path.split(":") if p]
    for p in extra_paths:
        if p not in parts:
            parts.append(p)
    os.environ["PATH"] = ":".join(parts)

    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationDisplayName(APP_NAME)
    app.setOrganizationName("HarakaCopy")
    app.setWindowIcon(create_app_icon(256))

    window = MainWindow()
    window.show()
    window.raise_()
    window.activateWindow()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
