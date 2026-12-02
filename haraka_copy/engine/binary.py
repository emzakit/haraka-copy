"""Detection and capability probing for macOS openrsync and Homebrew GNU rsync."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from typing import Optional

from .models import RsyncBinaryInfo


def inspect_rsync_binary(path: str) -> Optional[RsyncBinaryInfo]:
    """Inspect a candidate rsync executable and return its metadata."""
    if not path or not os.path.isfile(path) or not os.access(path, os.X_OK):
        return None
    try:
        proc = subprocess.run(
            [path, "--version"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        out = (proc.stdout or "") + "\n" + (proc.stderr or "")
    except Exception:
        return None

    is_openrsync = "openrsync" in out.lower()
    ver_match = re.search(r"version\s+(\d+)\.(\d+)\.(\d+)", out)
    if ver_match:
        ver_tuple = (
            int(ver_match.group(1)),
            int(ver_match.group(2)),
            int(ver_match.group(3)),
        )
    else:
        ver_tuple = (2, 6, 9) if is_openrsync else (3, 0, 0)

    first_lines = [line.strip() for line in out.splitlines() if line.strip()][:2]
    return RsyncBinaryInfo(
        path=path,
        version_text=" | ".join(first_lines),
        is_openrsync=is_openrsync,
        version_tuple=ver_tuple,
    )


def detect_rsync_binary(preferred_path: Optional[str] = None) -> RsyncBinaryInfo:
    """Detect the best available rsync binary on macOS (prefers Homebrew GNU rsync 3.x)."""
    candidates: list[str] = []
    if preferred_path:
        candidates.append(preferred_path)
    candidates.extend([
        "/opt/homebrew/bin/rsync",
        "/usr/local/bin/rsync",
    ])
    which_rsync = shutil.which("rsync")
    if which_rsync and which_rsync not in candidates:
        candidates.append(which_rsync)
    if "/usr/bin/rsync" not in candidates:
        candidates.append("/usr/bin/rsync")

    seen: set[str] = set()
    for candidate in candidates:
        real = os.path.realpath(candidate) if os.path.exists(candidate) else candidate
        if real in seen:
            continue
        seen.add(real)
        info = inspect_rsync_binary(candidate)
        if info is not None:
            return info

    raise FileNotFoundError("Could not find an executable rsync binary on this Mac.")
