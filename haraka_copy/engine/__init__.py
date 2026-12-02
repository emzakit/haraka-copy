"""Public API for the Haraka Copy rsync engine."""

from .binary import detect_rsync_binary, inspect_rsync_binary
from .command import (
    build_rsync_command,
    compute_destination_preview,
    format_command_for_display,
    validate_options,
)
from .formatting import format_bytes, format_duration, parse_speed_to_bps
from .models import (
    MACOS_JUNK_EXCLUDES,
    DryRunSummary,
    ProgressSnapshot,
    RsyncBinaryInfo,
    TransferOptions,
    TransferState,
)
from .parser import RsyncProgressParser, parse_dry_run_output
from .runner import RsyncRunner

__all__ = [
    "DryRunSummary",
    "MACOS_JUNK_EXCLUDES",
    "ProgressSnapshot",
    "RsyncBinaryInfo",
    "RsyncProgressParser",
    "RsyncRunner",
    "TransferOptions",
    "TransferState",
    "build_rsync_command",
    "compute_destination_preview",
    "detect_rsync_binary",
    "format_bytes",
    "format_command_for_display",
    "format_duration",
    "inspect_rsync_binary",
    "parse_dry_run_output",
    "parse_speed_to_bps",
    "validate_options",
]
