"""Human-readable byte, duration, and transfer-speed formatting helpers."""

from __future__ import annotations

import re
from typing import Optional


def format_bytes(num_bytes: float) -> str:
    """Format byte count into human-readable string (B, KB, MB, GB, TB)."""
    if num_bytes < 0:
        num_bytes = 0
    units = ["B", "KB", "MB", "GB", "TB", "PB"]
    value = float(num_bytes)
    for unit in units:
        if value < 1024.0 or unit == units[-1]:
            if unit == "B":
                return f"{int(value)} B"
            return f"{value:.2f} {unit}"
        value /= 1024.0
    return f"{int(num_bytes)} B"


def format_duration(seconds: Optional[float]) -> str:
    """Format duration in seconds into H:MM:SS or MM:SS."""
    if seconds is None or seconds < 0:
        return "—"
    total = int(round(seconds))
    hours, rem = divmod(total, 3600)
    minutes, secs = divmod(rem, 60)
    if hours > 0:
        return f"{hours:d}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"


def parse_speed_to_bps(speed_str: str) -> float:
    """Parse rsync speed strings like '225.95MB/s', '14.6kB/s', '1.2GB/s', '500.00B/s'."""
    match = re.match(r"^\s*([\d.,]+)\s*([kKmMgGtT]?)[iI]?[bB]/s\s*$", speed_str)
    if not match:
        return 0.0
    val = float(match.group(1).replace(",", ""))
    unit = match.group(2).lower()
    multipliers = {
        "": 1.0,
        "k": 1024.0,
        "m": 1024.0 ** 2,
        "g": 1024.0 ** 3,
        "t": 1024.0 ** 4,
    }
    return val * multipliers.get(unit, 1.0)
