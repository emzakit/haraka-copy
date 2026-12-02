"""Dry-run summary and streaming live PTY progress parsers for openrsync and GNU rsync."""

from __future__ import annotations

import re
from typing import Optional

from .formatting import format_bytes, parse_speed_to_bps
from .models import DryRunSummary


# Matches rsync --progress lines:
#   "       15400960  49%   14.68MB/s   00:00:01"
#   "       31457280 100%   14.61MB/s   00:00:02 (xfer#1, to-check=1/2)"
#   "      1,234,567 100%   12.34MB/s    0:00:01 (xfr#1, to-chk=0/2)"
PROGRESS_LINE_RE = re.compile(
    r"^\s*(?P<bytes>[\d,]+)\s+"
    r"(?P<pct>\d+)%\s+"
    r"(?P<speed>\S+/s)\s+"
    r"(?P<time>\d+:\d+:\d+)"
    r"(?:\s*\((?:xfer|xfr)#(?P<xfer>\d+),\s*(?:to-check|to-chk|ir-chk)=(?P<rem>\d+)/(?P<tot>\d+)\))?"
)

STATS_NOISE_PREFIXES = (
    "Transfer starting:",
    "building file list",
    "sending incremental file list",
    "Number of ",
    "Total ",
    "Unmatched data:",
    "Matched data:",
    "File list ",
    "Literal data:",
    "sent ",
    "total size is ",
    "created directory ",
)


def _parse_int_from_stat(value_str: str) -> int:
    """Extract leading integer from stat strings like '8,388,608 bytes' or '8388608 B'."""
    match = re.search(r"([\d,]+)", value_str)
    if not match:
        return 0
    return int(match.group(1).replace(",", ""))


def parse_dry_run_output(output: str) -> DryRunSummary:
    """Parse rsync --dry-run --stats (and optional --itemize-changes) output."""
    summary = DryRunSummary(raw_output=output)

    for raw_line in output.splitlines():
        line = raw_line.strip()
        if not line:
            continue

        if line.startswith("Number of files:"):
            summary.total_files = _parse_int_from_stat(line.split(":", 1)[1])
        elif line.startswith("Number of regular files transferred:") or line.startswith(
            "Number of files transferred:"
        ):
            summary.files_to_transfer = _parse_int_from_stat(line.split(":", 1)[1])
        elif line.startswith("Total file size:"):
            summary.total_file_size = _parse_int_from_stat(line.split(":", 1)[1])
        elif line.startswith("Total transferred file size:"):
            summary.total_transfer_size = _parse_int_from_stat(line.split(":", 1)[1])
        elif line.startswith("*deleting"):
            summary.files_to_delete += 1
            summary.itemized_changes.append(line)
        elif re.match(r"^[<>ch.*][fdLDS][.+a-zA-Z?]{9}\s+", line):
            summary.itemized_changes.append(line)

    return summary


class RsyncProgressParser:
    """Stateful parser turning streaming rsync PTY lines into progress metrics."""

    def __init__(self, expected_total_bytes: int = 0, expected_total_files: int = 0) -> None:
        self.expected_total_bytes = max(0, expected_total_bytes)
        self.expected_total_files = max(0, expected_total_files)
        self.completed_bytes: int = 0
        self.current_file: str = ""
        self.current_file_bytes: int = 0
        self.current_file_pct: int = 0
        self.current_file_counted: bool = False
        self.files_transferred: int = 0
        self.last_speed_text: str = "—"
        self.last_speed_bps: float = 0.0
        self.in_stats_section: bool = False

    def feed_line(self, line: str) -> tuple[bool, Optional[str]]:
        """Feed one CR/LF-delimited line; returns (progress_changed, log_message_or_none)."""
        stripped = line.strip()
        if not stripped:
            return False, None

        if stripped.startswith("Number of files:") or stripped.startswith("sent "):
            self.in_stats_section = True
            return False, None

        if self.in_stats_section:
            return False, None

        match = PROGRESS_LINE_RE.match(line)
        if match:
            cur_bytes = int(match.group("bytes").replace(",", ""))
            cur_pct = int(match.group("pct"))
            speed_str = match.group("speed")
            xfer_str = match.group("xfer")

            self.current_file_bytes = cur_bytes
            self.current_file_pct = min(100, max(0, cur_pct))
            self.last_speed_text = speed_str
            self.last_speed_bps = parse_speed_to_bps(speed_str)

            log_msg: Optional[str] = None
            if xfer_str is not None:
                xfer_num = int(xfer_str)
                self.files_transferred = max(self.files_transferred, xfer_num)
                if not self.current_file_counted:
                    self.completed_bytes += cur_bytes
                    self.current_file_counted = True
                if self.current_file:
                    log_msg = f"Copied: {self.current_file} ({format_bytes(cur_bytes)})"
            return True, log_msg

        if stripped.startswith("deleting "):
            return False, f"Deleted: {stripped[len('deleting '):]}"

        lower = stripped.lower()
        if (
            lower.startswith("rsync:")
            or lower.startswith("rsync(")
            or "error:" in lower
            or "permission denied" in lower
            or "failed:" in lower
        ):
            return False, f"[WARN] {stripped}"

        if stripped.startswith(STATS_NOISE_PREFIXES):
            return False, None

        if stripped == "./" or stripped.endswith("/"):
            return False, None

        self.current_file = stripped
        self.current_file_bytes = 0
        self.current_file_pct = 0
        self.current_file_counted = False
        return True, None

    def compute_overall(self, elapsed_seconds: float) -> tuple[int, float, Optional[float]]:
        """Compute (overall_bytes, overall_pct, eta_seconds)."""
        in_flight = 0 if self.current_file_counted else self.current_file_bytes
        overall_bytes = self.completed_bytes + in_flight

        if self.expected_total_bytes > 0:
            overall_pct = min(100.0, (overall_bytes / self.expected_total_bytes) * 100.0)
        elif self.expected_total_files > 0:
            overall_pct = min(100.0, (self.files_transferred / self.expected_total_files) * 100.0)
        else:
            overall_pct = float(self.current_file_pct)

        eta: Optional[float] = None
        if self.expected_total_bytes > 0 and overall_bytes < self.expected_total_bytes:
            remaining = self.expected_total_bytes - overall_bytes
            avg_bps = (
                overall_bytes / elapsed_seconds
                if elapsed_seconds > 0.5 and overall_bytes > 0
                else 0.0
            )
            if avg_bps > 0 and self.last_speed_bps > 0:
                effective_bps = 0.65 * avg_bps + 0.35 * self.last_speed_bps
            else:
                effective_bps = avg_bps or self.last_speed_bps
            if effective_bps > 0:
                eta = remaining / effective_bps
        elif self.expected_total_bytes > 0 and overall_bytes >= self.expected_total_bytes:
            eta = 0.0

        return overall_bytes, overall_pct, eta
