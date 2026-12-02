"""Pausable, resumable, and cancellable rsync execution over a macOS PTY."""

from __future__ import annotations

import os
import pty
import select
import signal
import subprocess
import threading
import time
from typing import Callable, Optional

from .binary import detect_rsync_binary
from .command import build_rsync_command, format_command_for_display, validate_options
from .formatting import format_bytes, format_duration
from .models import (
    DryRunSummary,
    ProgressSnapshot,
    RsyncBinaryInfo,
    TransferOptions,
    TransferState,
)
from .parser import RsyncProgressParser, parse_dry_run_output
from .process import ProcessGroupController, extract_lines


class RsyncRunner:
    """Runs dry-run previews and live pausable/resumable rsync transfers."""

    def __init__(
        self,
        on_progress: Optional[Callable[[ProgressSnapshot], None]] = None,
        on_log: Optional[Callable[[str], None]] = None,
    ) -> None:
        self._on_progress = on_progress
        self._on_log = on_log

        self._lock = threading.RLock()
        self._state = TransferState.IDLE
        self._controller = ProcessGroupController()

        self._cancel_requested = False
        self._pause_started_at: Optional[float] = None
        self._paused_total_seconds: float = 0.0
        self._run_started_at: float = 0.0
        self._pre_pause_state: TransferState = TransferState.RUNNING
        self._last_snapshot = ProgressSnapshot()

    @property
    def state(self) -> TransferState:
        with self._lock:
            return self._state

    def is_active(self) -> bool:
        return self.state in (
            TransferState.SCANNING,
            TransferState.RUNNING,
            TransferState.PAUSED,
            TransferState.CANCELLING,
        )

    def _emit_log(self, msg: str) -> None:
        if self._on_log and msg:
            self._on_log(msg)

    def _emit_progress(self, snapshot: ProgressSnapshot) -> None:
        with self._lock:
            self._last_snapshot = snapshot
        if self._on_progress:
            self._on_progress(snapshot)

    def _active_elapsed(self) -> float:
        with self._lock:
            if self._run_started_at <= 0:
                return 0.0
            now = time.monotonic()
            extra = max(0.0, now - self._pause_started_at) if self._pause_started_at else 0.0
            return max(0.0, now - self._run_started_at - self._paused_total_seconds - extra)

    def run_dry_run_preview(self, options: TransferOptions) -> DryRunSummary:
        """Execute a synchronous dry-run preview with itemized changes."""
        errors = validate_options(options)
        if errors:
            raise ValueError("\n".join(errors))

        binary = detect_rsync_binary(options.rsync_path)
        cmd = build_rsync_command(options, binary, dry_run=True, itemize=True)
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
        combined = (proc.stdout or "") + ("\n" + proc.stderr if proc.stderr else "")
        if proc.returncode not in (0, 23, 24):
            raise RuntimeError(
                f"rsync dry-run failed (exit code {proc.returncode}):\n{combined.strip()}"
            )
        return parse_dry_run_output(combined)

    def pause(self) -> bool:
        """Pause the active rsync process group using SIGSTOP."""
        with self._lock:
            if self._state not in (TransferState.RUNNING, TransferState.SCANNING):
                return False
            if not self._controller.signal_group(signal.SIGSTOP):
                return False
            self._pre_pause_state = self._state
            self._state = TransferState.PAUSED
            self._pause_started_at = time.monotonic()
            prev = self._last_snapshot
            snap = ProgressSnapshot(
                state=TransferState.PAUSED,
                current_file=prev.current_file,
                current_file_bytes=prev.current_file_bytes,
                current_file_pct=prev.current_file_pct,
                overall_bytes=prev.overall_bytes,
                total_bytes=prev.total_bytes,
                overall_pct=prev.overall_pct,
                files_transferred=prev.files_transferred,
                total_files_to_transfer=prev.total_files_to_transfer,
                speed_text="Paused",
                speed_bps=0.0,
                elapsed_seconds=self._active_elapsed(),
                eta_seconds=None,
                status_message="Taking a breather — click Continue to resume",
            )
        self._emit_log("Transfer paused.")
        self._emit_progress(snap)
        return True

    def resume(self) -> bool:
        """Resume a paused rsync process group using SIGCONT."""
        with self._lock:
            if self._state != TransferState.PAUSED:
                return False
            if not self._controller.signal_group(signal.SIGCONT):
                return False
            if self._pause_started_at is not None:
                self._paused_total_seconds += max(0.0, time.monotonic() - self._pause_started_at)
                self._pause_started_at = None
            self._state = self._pre_pause_state
            prev = self._last_snapshot
            snap = ProgressSnapshot(
                state=self._state,
                current_file=prev.current_file,
                current_file_bytes=prev.current_file_bytes,
                current_file_pct=prev.current_file_pct,
                overall_bytes=prev.overall_bytes,
                total_bytes=prev.total_bytes,
                overall_pct=prev.overall_pct,
                files_transferred=prev.files_transferred,
                total_files_to_transfer=prev.total_files_to_transfer,
                speed_text=prev.speed_text,
                speed_bps=prev.speed_bps,
                elapsed_seconds=self._active_elapsed(),
                eta_seconds=prev.eta_seconds,
                status_message="Resuming transfer…",
            )
        self._emit_log("Transfer resumed.")
        self._emit_progress(snap)
        return True

    def cancel(self) -> bool:
        """Cancel the active transfer cleanly, waking it first if paused."""
        with self._lock:
            if not self.is_active():
                return False
            self._cancel_requested = True
            self._state = TransferState.CANCELLING

        self._emit_log("Cancelling transfer…")
        self._controller.signal_group(signal.SIGCONT)
        self._controller.signal_group(signal.SIGTERM)
        return True

    def _run_preflight_scan(
        self, options: TransferOptions, binary: RsyncBinaryInfo
    ) -> Optional[DryRunSummary]:
        cmd = build_rsync_command(options, binary, dry_run=True, itemize=False)
        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
        self._controller.attach(proc)
        chunks: list[bytes] = []
        try:
            assert proc.stdout is not None
            fd = proc.stdout.fileno()
            while not self._cancel_requested:
                r, _, _ = select.select([fd], [], [], 0.15)
                if r:
                    data = os.read(fd, 8192)
                    if not data:
                        break
                    chunks.append(data)
                elif proc.poll() is not None:
                    rest = proc.stdout.read()
                    if rest:
                        chunks.append(rest)
                    break

            if self._cancel_requested:
                self._controller.terminate_attached()
                return None

            proc.wait()
            return parse_dry_run_output(b"".join(chunks).decode("utf-8", errors="replace"))
        finally:
            self._controller.detach()

    def _make_running_snapshot(
        self, parser: RsyncProgressParser, summary: DryRunSummary, elapsed: float
    ) -> ProgressSnapshot:
        overall_bytes, overall_pct, eta = parser.compute_overall(elapsed)
        status = (
            f"Transferring {summary.files_to_transfer:,} file(s)…"
            if summary.files_to_transfer > 0
            else "Synchronizing…"
        )
        return ProgressSnapshot(
            state=TransferState.RUNNING,
            current_file=parser.current_file,
            current_file_bytes=parser.current_file_bytes,
            current_file_pct=parser.current_file_pct,
            overall_bytes=overall_bytes,
            total_bytes=summary.total_transfer_size,
            overall_pct=overall_pct,
            files_transferred=parser.files_transferred,
            total_files_to_transfer=summary.files_to_transfer,
            speed_text=parser.last_speed_text,
            speed_bps=parser.last_speed_bps,
            elapsed_seconds=elapsed,
            eta_seconds=eta,
            status_message=status,
        )

    def _stream_transfer(
        self,
        cmd: list[str],
        options: TransferOptions,
        summary: DryRunSummary,
        parser: RsyncProgressParser,
    ) -> tuple[int, list[str]]:
        master_fd, slave_fd = pty.openpty()
        last_error_lines: list[str] = []
        try:
            proc = subprocess.Popen(
                cmd,
                stdin=subprocess.DEVNULL,
                stdout=slave_fd,
                stderr=slave_fd,
                close_fds=True,
                start_new_session=True,
            )
            os.close(slave_fd)
            slave_fd = -1
            self._controller.attach(proc)
            if options.prevent_sleep:
                self._controller.start_caffeinate(proc.pid)

            buffer = ""
            last_emit = 0.0
            while True:
                if self._cancel_requested:
                    self._controller.terminate_attached()
                    break

                r, _, _ = select.select([master_fd], [], [], 0.2)
                if r:
                    try:
                        chunk = os.read(master_fd, 8192)
                    except OSError:
                        break
                    if not chunk:
                        break
                    lines, buffer = extract_lines(buffer + chunk.decode("utf-8", errors="replace"))
                    for line in lines:
                        changed, log_msg = parser.feed_line(line)
                        if log_msg:
                            self._emit_log(log_msg)
                            if log_msg.startswith("[WARN]"):
                                last_error_lines.append(log_msg)
                        now = time.monotonic()
                        if changed and self.state != TransferState.PAUSED and (
                            now - last_emit >= 0.05 or parser.current_file_pct == 100
                        ):
                            self._emit_progress(
                                self._make_running_snapshot(parser, summary, self._active_elapsed())
                            )
                            last_emit = now
                else:
                    if proc.poll() is not None:
                        break
                    now = time.monotonic()
                    if self.state == TransferState.RUNNING and (now - last_emit >= 0.5):
                        self._emit_progress(
                            self._make_running_snapshot(parser, summary, self._active_elapsed())
                        )
                        last_emit = now

            if buffer.strip():
                _, log_msg = parser.feed_line(buffer)
                if log_msg:
                    self._emit_log(log_msg)
                    if log_msg.startswith("[WARN]"):
                        last_error_lines.append(log_msg)

            return proc.wait(), last_error_lines
        finally:
            if slave_fd != -1:
                try:
                    os.close(slave_fd)
                except OSError:
                    pass
            try:
                os.close(master_fd)
            except OSError:
                pass
            self._controller.stop_caffeinate()
            self._controller.detach()

    def _build_final_snapshot(
        self,
        options: TransferOptions,
        summary: DryRunSummary,
        parser: RsyncProgressParser,
        return_code: int,
        last_error_lines: list[str],
    ) -> ProgressSnapshot:
        elapsed = self._active_elapsed()
        overall_bytes, _, _ = parser.compute_overall(elapsed)
        pct = (
            min(100.0, overall_bytes / summary.total_transfer_size * 100.0)
            if summary.total_transfer_size > 0
            else 0.0
        )

        if self._cancel_requested:
            with self._lock:
                self._state = TransferState.CANCELLED
            msg = (
                "Transfer cancelled (partial files kept)"
                if options.preserve_partial
                else "Transfer cancelled"
            )
            self._emit_log(msg)
            return ProgressSnapshot(
                state=TransferState.CANCELLED,
                current_file=parser.current_file,
                current_file_bytes=parser.current_file_bytes,
                current_file_pct=parser.current_file_pct,
                overall_bytes=overall_bytes,
                total_bytes=summary.total_transfer_size,
                overall_pct=pct,
                files_transferred=parser.files_transferred,
                total_files_to_transfer=summary.files_to_transfer,
                elapsed_seconds=elapsed,
                status_message=msg,
                return_code=return_code,
            )

        if return_code in (0, 24):
            final_bytes = max(overall_bytes, summary.total_transfer_size)
            final_files = max(parser.files_transferred, summary.files_to_transfer)
            avg_bps = final_bytes / elapsed if elapsed > 0 and final_bytes > 0 else parser.last_speed_bps
            avg_speed = f"{format_bytes(avg_bps)}/s" if avg_bps > 0 else "—"
            with self._lock:
                self._state = TransferState.COMPLETED
            if return_code == 24:
                note = "Completed (some source files vanished)"
            elif summary.files_to_transfer == 0 and not options.delete_extra:
                note = "Already spotless — nothing needed copying!"
            else:
                note = f"Zoomed {final_files} file(s) ({format_bytes(final_bytes)}) in {format_duration(elapsed)}"
            self._emit_log(f"Done! {note}")
            return ProgressSnapshot(
                state=TransferState.COMPLETED,
                current_file=parser.current_file,
                current_file_bytes=parser.current_file_bytes,
                current_file_pct=100,
                overall_bytes=final_bytes,
                total_bytes=final_bytes,
                overall_pct=100.0,
                files_transferred=final_files,
                total_files_to_transfer=final_files,
                speed_text=avg_speed,
                speed_bps=avg_bps,
                elapsed_seconds=elapsed,
                eta_seconds=0.0,
                status_message=note,
                return_code=return_code,
            )

        with self._lock:
            self._state = TransferState.ERROR
        detail = (
            "\n".join(last_error_lines[-5:])
            if last_error_lines
            else f"rsync exited with code {return_code}."
        )
        headline = (
            "Partial transfer errors (exit 23)"
            if return_code == 23
            else f"Transfer failed (exit {return_code})"
        )
        self._emit_log(f"[ERROR] {headline}: {detail}")
        return ProgressSnapshot(
            state=TransferState.ERROR,
            current_file=parser.current_file,
            current_file_bytes=parser.current_file_bytes,
            current_file_pct=parser.current_file_pct,
            overall_bytes=overall_bytes,
            total_bytes=summary.total_transfer_size,
            overall_pct=pct,
            files_transferred=parser.files_transferred,
            total_files_to_transfer=summary.files_to_transfer,
            elapsed_seconds=elapsed,
            status_message=headline,
            return_code=return_code,
            error_message=detail,
        )

    def execute(self, options: TransferOptions) -> ProgressSnapshot:
        """Execute full preflight scan + live transfer lifecycle synchronously."""
        errors = validate_options(options)
        if errors:
            snap = ProgressSnapshot(
                state=TransferState.ERROR,
                status_message="Validation failed",
                error_message="\n".join(errors),
            )
            self._emit_progress(snap)
            return snap

        try:
            binary = detect_rsync_binary(options.rsync_path)
        except Exception as exc:
            snap = ProgressSnapshot(
                state=TransferState.ERROR,
                status_message="rsync not found",
                error_message=str(exc),
            )
            self._emit_progress(snap)
            return snap

        dst_norm = os.path.normpath(options.destination.strip())
        try:
            os.makedirs(dst_norm, exist_ok=True)
        except OSError as exc:
            snap = ProgressSnapshot(
                state=TransferState.ERROR,
                status_message="Cannot create destination folder",
                error_message=f"Could not create destination folder:\n{dst_norm}\n\n{exc}",
            )
            self._emit_progress(snap)
            return snap

        with self._lock:
            self._cancel_requested = False
            self._pause_started_at = None
            self._paused_total_seconds = 0.0
            self._run_started_at = time.monotonic()
            self._state = TransferState.SCANNING

        self._emit_log(f"Using {binary.display_name}")
        self._emit_progress(
            ProgressSnapshot(
                state=TransferState.SCANNING,
                status_message="Scanning source & destination…",
            )
        )

        summary = self._run_preflight_scan(options, binary)
        if self._cancel_requested or summary is None:
            with self._lock:
                self._state = TransferState.CANCELLED
            snap = ProgressSnapshot(
                state=TransferState.CANCELLED,
                status_message="Transfer cancelled",
                elapsed_seconds=self._active_elapsed(),
            )
            self._emit_log("Transfer cancelled during scan.")
            self._emit_progress(snap)
            return snap

        self._emit_log(
            f"Scan complete: {summary.files_to_transfer} file(s) "
            f"({format_bytes(summary.total_transfer_size)}) of {summary.total_files} entries."
        )

        cmd = build_rsync_command(options, binary, dry_run=False, itemize=False)
        self._emit_log(f"Command: {format_command_for_display(cmd)}")

        with self._lock:
            self._state = TransferState.RUNNING
            self._run_started_at = time.monotonic()
            self._paused_total_seconds = 0.0
            self._pause_started_at = None

        parser = RsyncProgressParser(
            expected_total_bytes=summary.total_transfer_size,
            expected_total_files=summary.files_to_transfer,
        )
        self._emit_progress(
            ProgressSnapshot(
                state=TransferState.RUNNING,
                total_bytes=summary.total_transfer_size,
                total_files_to_transfer=summary.files_to_transfer,
                status_message="Starting transfer…",
            )
        )

        return_code, error_lines = self._stream_transfer(cmd, options, summary, parser)
        final_snap = self._build_final_snapshot(options, summary, parser, return_code, error_lines)
        self._emit_progress(final_snap)
        return final_snap
