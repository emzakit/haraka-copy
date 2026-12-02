"""Unit, integration, and GUI smoke tests for Haraka Copy."""

from __future__ import annotations

import hashlib
import os
from pathlib import Path
import threading
import time

import pytest

from haraka_copy.config import AppConfig, TransferPreset, load_config, save_config
from haraka_copy.engine import (
    ProgressSnapshot,
    RsyncBinaryInfo,
    RsyncProgressParser,
    RsyncRunner,
    TransferOptions,
    TransferState,
    build_rsync_command,
    compute_destination_preview,
    detect_rsync_binary,
    format_bytes,
    format_duration,
    parse_dry_run_output,
    parse_speed_to_bps,
    validate_options,
)


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    h.update(path.read_bytes())
    return h.hexdigest()


# ---- Unit Tests ----


def test_formatting_helpers() -> None:
    assert format_bytes(0) == "0 B"
    assert format_bytes(512) == "512 B"
    assert format_bytes(1024) == "1.00 KB"
    assert format_bytes(1024 ** 2 * 2.5) == "2.50 MB"
    assert format_duration(None) == "—"
    assert format_duration(65) == "01:05"
    assert format_duration(3661) == "1:01:01"
    assert parse_speed_to_bps("10.00MB/s") == pytest.approx(10 * 1024 * 1024)
    assert parse_speed_to_bps("512.00kB/s") == pytest.approx(512 * 1024)


def test_command_builder_trailing_slash_semantics(tmp_path: Path) -> None:
    src = tmp_path / "MyPhotos"
    dst = tmp_path / "Backup"
    src.mkdir()
    dst.mkdir()

    binary = RsyncBinaryInfo(
        path="/usr/bin/rsync",
        version_text="openrsync",
        is_openrsync=True,
        version_tuple=(2, 6, 9),
    )

    folder_opts = TransferOptions(
        source=str(src),
        destination=str(dst),
        copy_mode="folder",
        exclude_macos_junk=True,
        custom_excludes=["node_modules", "*.tmp"],
        checksum=True,
        bwlimit_kbps=5000,
    )
    cmd_folder = build_rsync_command(folder_opts, binary, dry_run=False)
    assert cmd_folder[-2] == str(src)  # NO trailing slash
    assert cmd_folder[-1] == f"{dst}/"
    assert "--partial" in cmd_folder
    assert "--checksum" in cmd_folder
    assert "--bwlimit=5000" in cmd_folder
    assert "--exclude=.DS_Store" in cmd_folder
    assert "--exclude=node_modules" in cmd_folder
    assert "--exclude=*.tmp" in cmd_folder

    contents_opts = TransferOptions(
        source=str(src),
        destination=str(dst),
        copy_mode="contents",
    )
    cmd_contents = build_rsync_command(contents_opts, binary, dry_run=False)
    assert cmd_contents[-2] == f"{src}/"  # HAS trailing slash
    assert cmd_contents[-1] == f"{dst}/"


def test_destination_preview() -> None:
    assert (
        compute_destination_preview("/Users/me/Photos", "/Volumes/SSD/Backup", "folder")
        == "/Volumes/SSD/Backup/Photos/"
    )
    assert (
        compute_destination_preview("/Users/me/Photos", "/Volumes/SSD/Backup", "contents")
        == "/Volumes/SSD/Backup/"
    )


def test_validation_guards(tmp_path: Path) -> None:
    src = tmp_path / "src"
    nested = src / "sub" / "dst"
    src.mkdir()
    nested.mkdir(parents=True)

    # Same folder blocked
    errs_same = validate_options(TransferOptions(source=str(src), destination=str(src)))
    assert any("same folder" in e.lower() for e in errs_same)

    # Destination inside source blocked
    errs_nested = validate_options(TransferOptions(source=str(src), destination=str(nested)))
    assert any("inside the source" in e.lower() for e in errs_nested)

    # Non-existent source blocked
    errs_missing = validate_options(
        TransferOptions(source=str(tmp_path / "missing"), destination=str(tmp_path / "dst"))
    )
    assert any("does not exist" in e.lower() for e in errs_missing)


def test_parse_dry_run_openrsync_and_gnu() -> None:
    openrsync_out = """
Number of files: 4
Number of files transferred: 2
Total file size: 8388608 B
Total transferred file size: 8388608 B
"""
    s1 = parse_dry_run_output(openrsync_out)
    assert s1.total_files == 4
    assert s1.files_to_transfer == 2
    assert s1.total_file_size == 8388608
    assert s1.total_transfer_size == 8388608

    gnu_out = """
*deleting   old.txt
>f+++++++++ new.txt
Number of files: 10 (reg: 8, dir: 2)
Number of regular files transferred: 3
Total file size: 12,345,678 bytes
Total transferred file size: 4,500,000 bytes
"""
    s2 = parse_dry_run_output(gnu_out)
    assert s2.total_files == 10
    assert s2.files_to_transfer == 3
    assert s2.total_file_size == 12345678
    assert s2.total_transfer_size == 4500000
    assert s2.files_to_delete == 1
    assert len(s2.itemized_changes) == 2


def test_progress_parser_multi_file() -> None:
    parser = RsyncProgressParser(expected_total_bytes=1000, expected_total_files=2)
    parser.feed_line("file1.bin")
    parser.feed_line("            250  50%   10.00MB/s   00:00:01")
    overall, pct, _ = parser.compute_overall(1.0)
    assert overall == 250
    assert pct == pytest.approx(25.0)
    assert parser.current_file_pct == 50

    _, log_msg = parser.feed_line("            500 100%   10.00MB/s   00:00:01 (xfer#1, to-check=1/2)")
    assert log_msg and "file1.bin" in log_msg
    assert parser.files_transferred == 1
    overall, pct, _ = parser.compute_overall(1.0)
    assert overall == 500
    assert pct == pytest.approx(50.0)

    parser.feed_line("sub/file2.bin")
    parser.feed_line("            500 100%   10.00MB/s   00:00:01 (xfer#2, to-check=0/2)")
    overall, pct, _ = parser.compute_overall(2.0)
    assert overall == 1000
    assert pct == pytest.approx(100.0)
    assert parser.files_transferred == 2


def test_config_and_presets_roundtrip(tmp_path: Path) -> None:
    cfg_file = tmp_path / "config.json"
    cfg = AppConfig(last_source="/tmp/a", last_destination="/tmp/b", copy_mode="contents")
    cfg.add_recent_source("/tmp/a")
    cfg.save_preset(TransferPreset(name="Photos", source="/tmp/a", destination="/tmp/b", copy_mode="folder"))
    save_config(cfg, cfg_file)

    loaded = load_config(cfg_file)
    assert loaded.last_source == "/tmp/a"
    assert loaded.copy_mode == "contents"
    assert loaded.recent_sources == ["/tmp/a"]
    presets = loaded.get_presets()
    assert len(presets) == 1
    assert presets[0].name == "Photos"


# ---- Real Rsync Integration Tests ----


def test_real_copy_entire_folder_vs_contents_only(tmp_path: Path) -> None:
    assert detect_rsync_binary() is not None

    src = tmp_path / "ProjectAlpha"
    (src / "nested").mkdir(parents=True)
    (src / "hello.txt").write_text("hello world", encoding="utf-8")
    (src / "nested" / "data.bin").write_bytes(os.urandom(256 * 1024))
    (src / ".DS_Store").write_bytes(b"junk")
    (src / "ignore.tmp").write_text("temp", encoding="utf-8")

    # 1) Copy ENTIRE folder
    dst_folder = tmp_path / "DstFolder"
    snapshots: list[ProgressSnapshot] = []
    runner = RsyncRunner(on_progress=snapshots.append)
    final = runner.execute(
        TransferOptions(
            source=str(src),
            destination=str(dst_folder),
            copy_mode="folder",
            exclude_macos_junk=True,
            custom_excludes=["*.tmp"],
            prevent_sleep=False,
        )
    )
    assert final.state == TransferState.COMPLETED
    assert final.overall_pct == 100.0
    assert (dst_folder / "ProjectAlpha" / "hello.txt").read_text() == "hello world"
    assert _sha256(dst_folder / "ProjectAlpha" / "nested" / "data.bin") == _sha256(
        src / "nested" / "data.bin"
    )
    assert not (dst_folder / "ProjectAlpha" / ".DS_Store").exists()
    assert not (dst_folder / "ProjectAlpha" / "ignore.tmp").exists()

    # 2) Copy CONTENTS only
    dst_contents = tmp_path / "DstContents"
    runner2 = RsyncRunner()
    final2 = runner2.execute(
        TransferOptions(
            source=str(src),
            destination=str(dst_contents),
            copy_mode="contents",
            exclude_macos_junk=True,
            prevent_sleep=False,
        )
    )
    assert final2.state == TransferState.COMPLETED
    assert (dst_contents / "hello.txt").read_text() == "hello world"
    assert not (dst_contents / "ProjectAlpha").exists()


def test_real_pause_and_resume(tmp_path: Path) -> None:
    src = tmp_path / "BigSrc"
    dst = tmp_path / "BigDst"
    src.mkdir()
    big_file = src / "payload.bin"
    big_file.write_bytes(os.urandom(24 * 1024 * 1024))

    seen_states: list[TransferState] = []
    runner = RsyncRunner(on_progress=lambda snap: seen_states.append(snap.state))
    result_holder: list[ProgressSnapshot] = []

    opts = TransferOptions(
        source=str(src),
        destination=str(dst),
        copy_mode="contents",
        bwlimit_kbps=10000,  # ~10 MB/s so transfer lasts ~2.4s, plenty of time to pause/resume
        prevent_sleep=False,
    )

    t = threading.Thread(target=lambda: result_holder.append(runner.execute(opts)))
    t.start()

    # Wait until RUNNING
    deadline = time.monotonic() + 5.0
    while runner.state != TransferState.RUNNING and time.monotonic() < deadline:
        time.sleep(0.05)
    assert runner.state == TransferState.RUNNING

    # Pause and hold briefly
    assert runner.pause() is True
    assert runner.state == TransferState.PAUSED
    time.sleep(0.6)
    assert runner.state == TransferState.PAUSED

    # Resume and wait for completion
    assert runner.resume() is True
    t.join(timeout=15.0)
    assert not t.is_alive()
    assert len(result_holder) == 1
    assert result_holder[0].state == TransferState.COMPLETED
    assert TransferState.PAUSED in seen_states
    assert _sha256(dst / "payload.bin") == _sha256(big_file)


def test_real_cancel_transfer(tmp_path: Path) -> None:
    src = tmp_path / "CancelSrc"
    dst = tmp_path / "CancelDst"
    src.mkdir()
    (src / "slow.bin").write_bytes(b"\xab" * (30 * 1024 * 1024))

    runner = RsyncRunner()
    result_holder: list[ProgressSnapshot] = []
    opts = TransferOptions(
        source=str(src),
        destination=str(dst),
        copy_mode="contents",
        bwlimit_kbps=4000,
        prevent_sleep=False,
    )

    t = threading.Thread(target=lambda: result_holder.append(runner.execute(opts)))
    t.start()

    deadline = time.monotonic() + 5.0
    while runner.state != TransferState.RUNNING and time.monotonic() < deadline:
        time.sleep(0.05)

    assert runner.cancel() is True
    t.join(timeout=5.0)
    assert not t.is_alive()
    assert result_holder[0].state == TransferState.CANCELLED


# ---- GUI Smoke Test (Offscreen Qt) ----


def test_gui_main_window_smoke(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    from PyQt6.QtWidgets import QApplication
    from haraka_copy import config as cfg_mod
    from haraka_copy.ui.main_window import MainWindow

    monkeypatch.setattr(cfg_mod, "get_config_path", lambda: tmp_path / "gui_cfg.json")

    app = QApplication.instance() or QApplication(["pytest"])
    win = MainWindow()

    src = tmp_path / "MyDocs"
    dst = tmp_path / "MyBackup"
    src.mkdir()
    dst.mkdir()

    win.source_picker.set_path(str(src))
    win.dest_picker.set_path(str(dst))

    # Default mode: Copy entire folder
    assert win.chk_entire_folder.isChecked() is True
    assert win.chk_contents_only.isChecked() is False
    assert str(dst / "MyDocs") in win.preview_banner.text()

    # Click "Copy contents only" tickbox -> automatically switches mode cleanly
    win.chk_contents_only.click()
    assert win.chk_contents_only.isChecked() is True
    assert win.chk_entire_folder.isChecked() is False
    assert win.current_copy_mode() == "contents"
    assert f"{src}/" in win.cmd_preview_edit.toPlainText()

    # Click "Copy entire folder" tickbox -> switches back
    win.chk_entire_folder.click()
    assert win.chk_entire_folder.isChecked() is True
    assert win.chk_contents_only.isChecked() is False
    assert win.current_copy_mode() == "folder"

    # Collapsible sections work and persist state
    assert win.workspace.folders_section.is_expanded() is True
    assert win.workspace.options_section.is_expanded() is False
    win.workspace.options_section.toggle()
    assert win.workspace.options_section.is_expanded() is True
    assert win.config.section_expanded("options") is True

    # Mirror warning pill shows in header and bottom bar even when options section is collapsed
    win.workspace.chk_delete.setChecked(True)
    win.workspace.options_section.set_expanded(False)
    assert win.workspace.options_section._badge_lbl.isHidden() is False
    assert win.mirror_bar_pill.isHidden() is False

    # Sidebar toggle hides/shows right activity pane
    assert win.sidebar.isHidden() is False
    win.sidebar_toggle_btn.setChecked(False)
    assert win.sidebar.isHidden() is True
    win.sidebar_toggle_btn.setChecked(True)
    assert win.sidebar.isHidden() is False

    # Swap button works
    win.workspace.swap_folders()
    assert win.source_picker.path() == str(dst)
    assert win.dest_picker.path() == str(src)

    win.close()
    app.processEvents()
