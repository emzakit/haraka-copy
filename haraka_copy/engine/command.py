"""Path preview, transfer option validation, and rsync CLI argument construction."""

from __future__ import annotations

import os
import shlex
from typing import Literal

from .models import MACOS_JUNK_EXCLUDES, RsyncBinaryInfo, TransferOptions


def compute_destination_preview(
    source: str,
    destination: str,
    copy_mode: Literal["folder", "contents"],
) -> str:
    """Return the human-readable effective destination path for the chosen copy mode."""
    src = source.strip()
    dst = destination.strip()
    if not dst:
        return "Select a destination folder"
    dst_clean = os.path.normpath(dst)
    if copy_mode == "contents":
        return f"{dst_clean}/"
    if not src:
        return f"{dst_clean}/<source folder>/"
    folder_name = os.path.basename(os.path.normpath(src))
    if not folder_name:
        return f"{dst_clean}/"
    return f"{os.path.join(dst_clean, folder_name)}/"


def validate_options(options: TransferOptions) -> list[str]:
    """Validate transfer options and return a list of error strings (empty if valid)."""
    errors: list[str] = []
    src = options.source.strip()
    dst = options.destination.strip()

    if not src:
        errors.append("Please select a source folder.")
    elif not os.path.exists(src):
        errors.append(f"Source folder does not exist:\n{src}")
    elif not os.path.isdir(src):
        errors.append(f"Source path is not a folder:\n{src}")
    elif not os.access(src, os.R_OK):
        errors.append(f"No read permission for source folder:\n{src}")

    if not dst:
        errors.append("Please select a destination folder.")
    elif os.path.exists(dst) and not os.path.isdir(dst):
        errors.append(f"Destination path exists and is a file, not a folder:\n{dst}")

    if options.copy_mode not in ("folder", "contents"):
        errors.append("Invalid copy mode. Choose 'folder' or 'contents'.")

    if options.bwlimit_kbps < 0:
        errors.append("Bandwidth limit cannot be negative.")

    if not errors:
        src_real = os.path.realpath(src)
        dst_real = os.path.realpath(dst)
        if dst_real == src_real:
            errors.append(
                "Source and destination are the same folder. Choose a different destination."
            )
        else:
            try:
                if os.path.commonpath([src_real, dst_real]) == src_real:
                    errors.append(
                        "Destination cannot be inside the source folder (this would cause recursive copying)."
                    )
            except ValueError:
                pass

    return errors


def build_rsync_command(
    options: TransferOptions,
    binary: RsyncBinaryInfo,
    dry_run: bool = False,
    itemize: bool = False,
) -> list[str]:
    """Build the exact rsync argument list for either a dry-run or live transfer."""
    cmd: list[str] = [binary.path, "-a"]

    if dry_run:
        cmd.extend(["--dry-run", "--stats"])
        if itemize:
            cmd.append("--itemize-changes")
    else:
        cmd.extend(["-v", "--progress", "--stats"])

    if options.preserve_partial and not dry_run:
        cmd.append("--partial")

    if options.checksum:
        cmd.append("--checksum")

    if options.delete_extra:
        cmd.append("--delete")

    if options.compress:
        cmd.append("-z")

    if options.ignore_existing:
        cmd.append("--ignore-existing")

    if options.preserve_xattrs and binary.supports_xattrs:
        cmd.append("-X")

    if options.bwlimit_kbps > 0 and not dry_run:
        cmd.append(f"--bwlimit={int(options.bwlimit_kbps)}")

    excludes: list[str] = []
    if options.exclude_macos_junk:
        excludes.extend(MACOS_JUNK_EXCLUDES)
    for pattern in options.custom_excludes:
        cleaned = pattern.strip()
        if cleaned and cleaned not in excludes:
            excludes.append(cleaned)

    for pattern in excludes:
        cmd.append(f"--exclude={pattern}")

    src_norm = os.path.normpath(options.source.strip())
    dst_norm = os.path.normpath(options.destination.strip())

    # Trailing slash on source copies ONLY contents; no trailing slash copies the folder itself.
    if options.copy_mode == "contents":
        src_arg = src_norm if src_norm.endswith("/") else f"{src_norm}/"
    else:
        src_arg = src_norm.rstrip("/") or "/"

    dst_arg = dst_norm if dst_norm.endswith("/") else f"{dst_norm}/"

    cmd.extend(["--", src_arg, dst_arg])
    return cmd


def format_command_for_display(cmd: list[str]) -> str:
    """Render an argv list into a copy-pasteable shell string."""
    return " ".join(shlex.quote(arg) for arg in cmd)
