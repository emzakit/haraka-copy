"""Persistent settings, recent folders, collapsible UI states, and saved presets."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
import json
import os
from pathlib import Path
from typing import Any


MAX_RECENTS = 10

DEFAULT_SECTION_STATES: dict[str, bool] = {
    "folders": True,
    "copy_mode": True,
    "options": False,
    "filters": False,
    "command": False,
    "progress": True,
    "log": True,
}


def get_config_path() -> Path:
    """Return macOS standard Application Support path for Haraka Copy config."""
    base = Path.home() / "Library" / "Application Support" / "HarakaCopy"
    return base / "config.json"


@dataclass
class TransferPreset:
    name: str
    source: str
    destination: str
    copy_mode: str = "folder"
    preserve_partial: bool = True
    exclude_macos_junk: bool = True
    custom_excludes: str = ""
    checksum: bool = False
    delete_extra: bool = False
    compress: bool = False
    preserve_xattrs: bool = False
    ignore_existing: bool = False
    bwlimit_kbps: int = 0
    prevent_sleep: bool = True


@dataclass
class AppConfig:
    last_source: str = ""
    last_destination: str = ""
    copy_mode: str = "folder"
    preserve_partial: bool = True
    exclude_macos_junk: bool = True
    custom_excludes: str = ""
    checksum: bool = False
    delete_extra: bool = False
    compress: bool = False
    preserve_xattrs: bool = False
    ignore_existing: bool = False
    bwlimit_kbps: int = 0
    prevent_sleep: bool = True
    notify_on_complete: bool = True
    play_sound: bool = True
    sidebar_visible: bool = True
    splitter_sizes: list[int] = field(default_factory=lambda: [610, 450])
    section_states: dict[str, bool] = field(default_factory=lambda: dict(DEFAULT_SECTION_STATES))
    recent_sources: list[str] = field(default_factory=list)
    recent_destinations: list[str] = field(default_factory=list)
    presets: list[dict[str, Any]] = field(default_factory=list)

    def section_expanded(self, key: str) -> bool:
        default = DEFAULT_SECTION_STATES.get(key, True)
        if isinstance(self.section_states, dict) and key in self.section_states:
            return bool(self.section_states[key])
        return default

    def set_section_expanded(self, key: str, expanded: bool) -> None:
        if not isinstance(self.section_states, dict):
            self.section_states = dict(DEFAULT_SECTION_STATES)
        self.section_states[key] = bool(expanded)

    def add_recent_source(self, path: str) -> None:
        self._push_recent(self.recent_sources, path)

    def add_recent_destination(self, path: str) -> None:
        self._push_recent(self.recent_destinations, path)

    @staticmethod
    def _push_recent(target: list[str], path: str) -> None:
        cleaned = os.path.normpath(path.strip()) if path.strip() else ""
        if not cleaned:
            return
        if cleaned in target:
            target.remove(cleaned)
        target.insert(0, cleaned)
        del target[MAX_RECENTS:]

    def get_presets(self) -> list[TransferPreset]:
        result: list[TransferPreset] = []
        for item in self.presets:
            if isinstance(item, dict) and item.get("name"):
                try:
                    valid_keys = TransferPreset.__dataclass_fields__.keys()
                    filtered = {k: v for k, v in item.items() if k in valid_keys}
                    result.append(TransferPreset(**filtered))
                except TypeError:
                    continue
        return result

    def save_preset(self, preset: TransferPreset) -> None:
        existing = [p for p in self.get_presets() if p.name != preset.name]
        existing.append(preset)
        existing.sort(key=lambda p: p.name.lower())
        self.presets = [asdict(p) for p in existing]

    def delete_preset(self, name: str) -> None:
        self.presets = [asdict(p) for p in self.get_presets() if p.name != name]


def load_config(path: Path | None = None) -> AppConfig:
    """Load persisted configuration, returning defaults on missing/corrupt file."""
    cfg_path = path or get_config_path()
    if not cfg_path.exists():
        return AppConfig()
    try:
        raw = json.loads(cfg_path.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            return AppConfig()
        valid_keys = AppConfig.__dataclass_fields__.keys()
        filtered = {k: v for k, v in raw.items() if k in valid_keys}
        cfg = AppConfig(**filtered)
        # Merge any newly introduced section keys with defaults
        merged_sections = dict(DEFAULT_SECTION_STATES)
        if isinstance(cfg.section_states, dict):
            merged_sections.update({k: bool(v) for k, v in cfg.section_states.items()})
        cfg.section_states = merged_sections
        return cfg
    except Exception:
        return AppConfig()


def save_config(config: AppConfig, path: Path | None = None) -> None:
    """Persist configuration safely (atomic write via temp file)."""
    cfg_path = path or get_config_path()
    try:
        cfg_path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = cfg_path.with_suffix(".json.tmp")
        tmp_path.write_text(json.dumps(asdict(config), indent=2), encoding="utf-8")
        tmp_path.replace(cfg_path)
    except OSError:
        pass
