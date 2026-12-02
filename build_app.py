#!/usr/bin/env python3
"""Build a double-clickable macOS Haraka Copy.app bundle with a crisp .icns icon."""

from __future__ import annotations

import os
from pathlib import Path
import shutil
import stat
import struct
import sys
import tempfile


def generate_icns(dest_icns: Path) -> bool:
    """Render icon sizes with PyQt6 and pack a valid macOS .icns container directly."""
    try:
        from PyQt6.QtCore import QBuffer, QIODevice
        from haraka_copy.main import render_app_icon_image
    except Exception as exc:
        print(f"Skipping .icns generation (PyQt6 unavailable): {exc}")
        return False

    # Modern macOS ICNS PNG chunk types mapped to exact pixel sizes
    icns_entries = [
        (b"icp4", 16),
        (b"icp5", 32),
        (b"icp6", 64),
        (b"ic07", 128),
        (b"ic08", 256),
        (b"ic09", 512),
        (b"ic10", 1024),
        (b"ic11", 32),   # 16x16@2x
        (b"ic12", 64),   # 32x32@2x
        (b"ic13", 256),  # 128x128@2x
        (b"ic14", 512),  # 256x256@2x
    ]

    png_cache: dict[int, bytes] = {}
    chunks: list[bytes] = []

    for ostype, px in icns_entries:
        if px not in png_cache:
            img = render_app_icon_image(px)
            buf = QBuffer()
            buf.open(QIODevice.OpenModeFlag.WriteOnly)
            img.save(buf, "PNG")
            png_cache[px] = bytes(buf.data())
            buf.close()
        payload = png_cache[px]
        chunks.append(ostype + struct.pack(">I", 8 + len(payload)) + payload)

    body = b"".join(chunks)
    icns_bytes = b"icns" + struct.pack(">I", 8 + len(body)) + body
    dest_icns.write_bytes(icns_bytes)
    return dest_icns.exists() and dest_icns.stat().st_size > 100


def build_bundle() -> Path:
    project_root = Path(__file__).resolve().parent
    app_dir = project_root / "Haraka Copy.app"
    contents = app_dir / "Contents"
    macos_dir = contents / "MacOS"
    resources_dir = contents / "Resources"

    if app_dir.exists():
        shutil.rmtree(app_dir)

    macos_dir.mkdir(parents=True, exist_ok=True)
    resources_dir.mkdir(parents=True, exist_ok=True)

    # Generate high-res .icns
    icns_path = resources_dir / "AppIcon.icns"
    has_icon = generate_icns(icns_path)

    # Info.plist
    icon_entry = "    <key>CFBundleIconFile</key>\n    <string>AppIcon</string>\n" if has_icon else ""
    info_plist = f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>CFBundleName</key>
    <string>Haraka Copy</string>
    <key>CFBundleDisplayName</key>
    <string>Haraka Copy</string>
    <key>CFBundleIdentifier</key>
    <string>com.emzakit.harakacopy</string>
    <key>CFBundleVersion</key>
    <string>1.0.0</string>
    <key>CFBundleShortVersionString</key>
    <string>1.0.0</string>
    <key>CFBundlePackageType</key>
    <string>APPL</string>
    <key>CFBundleExecutable</key>
    <string>HarakaCopy</string>
{icon_entry}    <key>NSHighResolutionCapable</key>
    <true/>
    <key>LSMinimumSystemVersion</key>
    <string>12.0</string>
</dict>
</plist>
"""
    (contents / "Info.plist").write_text(info_plist, encoding="utf-8")

    # Launcher executable — quotes project_root safely so paths with spaces work
    venv_python = project_root / ".venv" / "bin" / "python"
    launcher_script = f"""#!/bin/bash
set -euo pipefail
PROJECT_DIR="{project_root}"
PYTHON_BIN="{venv_python}"
if [ ! -x "$PYTHON_BIN" ]; then
    PYTHON_BIN="$(command -v python3)"
fi
export PYTHONPATH="$PROJECT_DIR${{PYTHONPATH:+:$PYTHONPATH}}"
cd "$PROJECT_DIR"
exec "$PYTHON_BIN" -m haraka_copy.main "$@"
"""
    launcher_path = macos_dir / "HarakaCopy"
    launcher_path.write_text(launcher_script, encoding="utf-8")
    launcher_path.chmod(launcher_path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)

    print(f"Built macOS app bundle: {app_dir}")
    return app_dir


if __name__ == "__main__":
    build_bundle()
