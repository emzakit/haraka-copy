#!/usr/bin/env python3
"""Render crisp Light Mode, Dark Mode, and App Icon PNGs into assets/ for README.md."""

from __future__ import annotations

import os
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from PyQt6.QtWidgets import QApplication

from haraka_copy import config as cfg_mod
from haraka_copy.engine import ProgressSnapshot, TransferState
from haraka_copy.main import render_app_icon_image
from haraka_copy.ui.main_window import MainWindow


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    assets = root / "assets"
    assets.mkdir(parents=True, exist_ok=True)

    # Save 256px app icon
    render_app_icon_image(256).save(str(assets / "app-icon.png"), "PNG")

    with tempfile.TemporaryDirectory() as tmp:
        cfg_mod.get_config_path = lambda: Path(tmp) / "shot_cfg.json"
        app = QApplication.instance() or QApplication(["screenshots"])

        # 1) Light Mode screenshot (active transfer)
        win_light = MainWindow()
        win_light._apply_theme(force_dark=False)
        win_light.source_picker.set_path("/Users/alex/Movies/SafariFootage_4K")
        win_light.dest_picker.set_path("/Volumes/JetDrive_SSD/Backups")
        win_light.sidebar.append_log("Using macOS openrsync 2.6.9 (/usr/bin/rsync)")
        win_light.sidebar.append_log("Scan complete: 48 file(s) (4.00 GB) of 56 entries.")
        win_light.sidebar.append_log("Copied: clips/serengeti_sunrise_01.mov (612.40 MB)")
        win_light.sidebar.append_log("Copied: clips/serengeti_sunrise_02.mov (540.80 MB)")
        win_light.sidebar.append_log("Copied: clips/kilimanjaro_drone_03.mov (788.20 MB)")
        win_light._on_progress_updated(
            ProgressSnapshot(
                state=TransferState.RUNNING,
                current_file="clips/kilimanjaro_drone_04.mov",
                current_file_pct=68,
                overall_bytes=2_791_728_742,
                total_bytes=4_294_967_296,
                overall_pct=65.0,
                files_transferred=31,
                total_files_to_transfer=48,
                speed_text="264.80MB/s",
                elapsed_seconds=11,
                eta_seconds=6,
                status_message="Transferring 48 file(s)…",
            )
        )
        win_light.show()
        app.processEvents()
        win_light.grab().save(str(assets / "screenshot-light.png"), "PNG")
        win_light.close()

        # 2) Dark Mode screenshot (with Transfer Options expanded + Completed / Paused vibe)
        win_dark = MainWindow()
        win_dark._apply_theme(force_dark=True)
        win_dark.source_picker.set_path("/Users/alex/Projects/HarakaStudio")
        win_dark.dest_picker.set_path("/Volumes/JetDrive_SSD/Archive")
        win_dark.workspace.copy_mode_selector.set_mode("contents")
        win_dark.workspace.options_section.set_expanded(True)
        win_dark.sidebar.append_log("Using GNU rsync 3.3.0 (/opt/homebrew/bin/rsync)")
        win_dark.sidebar.append_log("Scan complete: 142 file(s) (1.85 GB) of 160 entries.")
        win_dark.sidebar.append_log("Copied: assets/hero_render_08.exr (128.40 MB)")
        win_dark.sidebar.append_log("Transfer paused.")
        win_dark._on_progress_updated(
            ProgressSnapshot(
                state=TransferState.PAUSED,
                current_file="assets/hero_render_09.exr",
                current_file_pct=42,
                overall_bytes=1_073_741_824,
                total_bytes=1_986_422_374,
                overall_pct=54.1,
                files_transferred=78,
                total_files_to_transfer=142,
                speed_text="Paused",
                elapsed_seconds=9,
                eta_seconds=None,
                status_message="Taking a breather — click Continue to resume",
            )
        )
        win_dark.show()
        app.processEvents()
        win_dark.grab().save(str(assets / "screenshot-dark.png"), "PNG")
        win_dark.close()

    print(f"Saved screenshots to {assets}")


if __name__ == "__main__":
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    main()
