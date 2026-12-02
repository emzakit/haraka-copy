"""Data models and constants for the rsync transfer engine."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Literal, Optional


MACOS_JUNK_EXCLUDES = [
    ".DS_Store",
    "._*",
    ".Spotlight-V100",
    ".Trashes",
    ".fseventsd",
]


class TransferState(Enum):
    IDLE = "idle"
    SCANNING = "scanning"
    RUNNING = "running"
    PAUSED = "paused"
    CANCELLING = "cancelling"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    ERROR = "error"


@dataclass
class RsyncBinaryInfo:
    path: str
    version_text: str
    is_openrsync: bool
    version_tuple: tuple[int, int, int] = (2, 6, 9)

    @property
    def supports_xattrs(self) -> bool:
        return (not self.is_openrsync) and self.version_tuple >= (3, 0, 0)

    @property
    def short_name(self) -> str:
        ver = ".".join(str(x) for x in self.version_tuple)
        flavor = "openrsync" if self.is_openrsync else "GNU rsync"
        return f"{flavor} {ver}"

    @property
    def display_name(self) -> str:
        ver = ".".join(str(x) for x in self.version_tuple)
        flavor = "macOS openrsync" if self.is_openrsync else "GNU rsync"
        return f"{flavor} {ver} ({self.path})"


@dataclass
class TransferOptions:
    source: str
    destination: str
    copy_mode: Literal["folder", "contents"] = "folder"
    preserve_partial: bool = True
    exclude_macos_junk: bool = True
    custom_excludes: list[str] = field(default_factory=list)
    checksum: bool = False
    delete_extra: bool = False
    compress: bool = False
    preserve_xattrs: bool = False
    ignore_existing: bool = False
    bwlimit_kbps: int = 0
    prevent_sleep: bool = True
    rsync_path: Optional[str] = None


@dataclass
class DryRunSummary:
    total_files: int = 0
    files_to_transfer: int = 0
    total_file_size: int = 0
    total_transfer_size: int = 0
    files_to_delete: int = 0
    itemized_changes: list[str] = field(default_factory=list)
    raw_output: str = ""


@dataclass
class ProgressSnapshot:
    state: TransferState = TransferState.IDLE
    current_file: str = ""
    current_file_bytes: int = 0
    current_file_pct: int = 0
    overall_bytes: int = 0
    total_bytes: int = 0
    overall_pct: float = 0.0
    files_transferred: int = 0
    total_files_to_transfer: int = 0
    speed_text: str = "—"
    speed_bps: float = 0.0
    elapsed_seconds: float = 0.0
    eta_seconds: Optional[float] = None
    status_message: str = "Ready"
    return_code: Optional[int] = None
    error_message: str = ""
