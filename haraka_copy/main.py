"""Entry point for Haraka Copy GUI application and vibrant vector icon renderer."""

from __future__ import annotations

import os
import sys

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QIcon, QImage, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap
from PyQt6.QtWidgets import QApplication

from . import APP_NAME
from .ui.main_window import MainWindow


def render_app_icon_image(size: int = 256) -> QImage:
    """Render a vibrant sunset-kinetic macOS squircle icon for Haraka Copy."""
    image = QImage(size, size, QImage.Format.Format_ARGB32)
    image.fill(Qt.GlobalColor.transparent)

    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

    margin = size * 0.06
    rect_size = size - 2 * margin
    radius = rect_size * 0.23

    # Vibrant sunset-to-violet gradient squircle (mango -> coral -> electric violet)
    grad = QLinearGradient(margin, margin, size - margin, size - margin)
    grad.setColorAt(0.0, QColor("#ff8a00"))
    grad.setColorAt(0.48, QColor("#ff3b6b"))
    grad.setColorAt(1.0, QColor("#6366f1"))

    bg_path = QPainterPath()
    bg_path.addRoundedRect(margin, margin, rect_size, rect_size, radius, radius)
    painter.fillPath(bg_path, grad)

    # Soft inner specular ring
    painter.setPen(QPen(QColor(255, 255, 255, 70), max(1.0, size * 0.014)))
    painter.drawPath(bg_path)

    # Overlapping playful folders (translucent back + crisp warm white front)
    painter.setPen(Qt.PenStyle.NoPen)

    # Back folder tab + body
    painter.setBrush(QColor(255, 255, 255, 115))
    back_tab = QPainterPath()
    back_tab.addRoundedRect(size * 0.19, size * 0.21, size * 0.18, size * 0.09, size * 0.03, size * 0.03)
    painter.drawPath(back_tab)
    back_folder = QPainterPath()
    back_folder.addRoundedRect(size * 0.19, size * 0.26, size * 0.44, size * 0.34, size * 0.055, size * 0.055)
    painter.drawPath(back_folder)

    # Front folder tab + body
    painter.setBrush(QColor(255, 255, 255, 246))
    front_tab = QPainterPath()
    front_tab.addRoundedRect(size * 0.33, size * 0.35, size * 0.19, size * 0.09, size * 0.03, size * 0.03)
    painter.drawPath(front_tab)
    front_folder = QPainterPath()
    front_folder.addRoundedRect(size * 0.33, size * 0.40, size * 0.48, size * 0.35, size * 0.055, size * 0.055)
    painter.drawPath(front_folder)

    # Electric gradient fast-forward chevrons inside front folder
    chevron_grad = QLinearGradient(size * 0.44, size * 0.50, size * 0.72, size * 0.66)
    chevron_grad.setColorAt(0.0, QColor("#ff3b6b"))
    chevron_grad.setColorAt(1.0, QColor("#6366f1"))
    pen = QPen(chevron_grad, max(1.6, size * 0.048))
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    painter.setPen(pen)
    painter.setBrush(Qt.BrushStyle.NoBrush)

    cy = size * 0.575
    for offset in (0.46, 0.59):
        arrow = QPainterPath()
        arrow.moveTo(size * offset, cy - size * 0.085)
        arrow.lineTo(size * (offset + 0.085), cy)
        arrow.lineTo(size * offset, cy + size * 0.085)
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
