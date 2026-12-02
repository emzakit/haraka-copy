"""macOS native integration helpers: Finder reveal, notifications, sound."""

from __future__ import annotations

import os
import subprocess


def reveal_in_finder(path: str) -> bool:
    """Open or reveal a folder in macOS Finder."""
    cleaned = path.strip()
    if not cleaned or not os.path.exists(cleaned):
        return False
    try:
        subprocess.Popen(["/usr/bin/open", cleaned])
        return True
    except Exception:
        return False


def send_macos_notification(title: str, message: str, play_sound: bool = True) -> None:
    """Post a native macOS notification via AppleScript."""
    safe_title = title.replace("\\", "\\\\").replace('"', '\\"')
    safe_msg = message.replace("\\", "\\\\").replace('"', '\\"').replace("\n", " ")
    sound_clause = ' sound name "Glass"' if play_sound else ""
    script = f'display notification "{safe_msg}" with title "{safe_title}"{sound_clause}'
    try:
        subprocess.Popen(
            ["/usr/bin/osascript", "-e", script],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    except Exception:
        pass
