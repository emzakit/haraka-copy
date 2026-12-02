"""Process-group signaling (SIGSTOP/SIGCONT/SIGTERM), caffeinate sleep guard, and PTY line splitting."""

from __future__ import annotations

import os
import shutil
import signal
import subprocess
import threading
from typing import Optional


def extract_lines(buffer: str) -> tuple[list[str], str]:
    """Split complete CR or LF delimited segments from buffer, returning (lines, remainder)."""
    lines: list[str] = []
    while True:
        idx_r = buffer.find("\r")
        idx_n = buffer.find("\n")
        if idx_r == -1 and idx_n == -1:
            break
        split_idx = idx_r if (idx_r != -1 and (idx_n == -1 or idx_r < idx_n)) else idx_n
        lines.append(buffer[:split_idx])
        if split_idx == idx_r and idx_n == idx_r + 1:
            buffer = buffer[split_idx + 2 :]
        else:
            buffer = buffer[split_idx + 1 :]
    return lines, buffer


class ProcessGroupController:
    """Thread-safe lifecycle controller for a child rsync process group and caffeinate helper."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._proc: Optional[subprocess.Popen[bytes]] = None
        self._pgid: Optional[int] = None
        self._caffeinate_proc: Optional[subprocess.Popen[bytes]] = None

    def attach(self, proc: subprocess.Popen[bytes]) -> None:
        with self._lock:
            self._proc = proc
            try:
                self._pgid = os.getpgid(proc.pid)
            except ProcessLookupError:
                self._pgid = None

    def detach(self) -> None:
        with self._lock:
            self._proc = None
            self._pgid = None

    def signal_group(self, sig: signal.Signals) -> bool:
        with self._lock:
            pgid = self._pgid
        if pgid is None:
            return False
        try:
            os.killpg(pgid, sig)
            return True
        except ProcessLookupError:
            return False

    def terminate_attached(self, timeout: float = 2.0) -> None:
        """Wake (if paused) and terminate the attached process group cleanly, escalating to SIGKILL."""
        with self._lock:
            proc = self._proc
            pgid = self._pgid
        if proc is None or proc.poll() is not None:
            return
        if pgid is not None:
            for sig in (signal.SIGCONT, signal.SIGTERM):
                try:
                    os.killpg(pgid, sig)
                except ProcessLookupError:
                    pass
        try:
            proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            if pgid is not None:
                try:
                    os.killpg(pgid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
            try:
                proc.kill()
                proc.wait(timeout=1.0)
            except Exception:
                pass

    def start_caffeinate(self, target_pid: int) -> None:
        caffeinate_bin = shutil.which("caffeinate") or "/usr/bin/caffeinate"
        if not os.path.exists(caffeinate_bin):
            return
        try:
            self._caffeinate_proc = subprocess.Popen(
                [caffeinate_bin, "-i", "-w", str(target_pid)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except Exception:
            self._caffeinate_proc = None

    def stop_caffeinate(self) -> None:
        proc = self._caffeinate_proc
        self._caffeinate_proc = None
        if proc is not None and proc.poll() is None:
            try:
                proc.terminate()
                proc.wait(timeout=1.5)
            except Exception:
                try:
                    proc.kill()
                except Exception:
                    pass
