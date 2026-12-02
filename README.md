# Haraka Copy

A fast, resumable macOS folder copier built in Python (**PyQt6**) and powered by **`rsync`**.

*Haraka* means **swift / fast** in Swahili — designed to make large local and external-drive copies effortless, transparent, and safe.

## Features

- **Clean Two-Column macOS UI with Collapsible Sections**
  - Left configuration workspace + right-hand **Activity & Log Sidebar** (resizable via splitter or toggleable with `⌘\`)
  - Every section is collapsible with live summary text and persistent expanded/collapsed state
  - Pinned top toolbar & bottom action bar so primary controls never scroll out of view
- **Effortless Folder Selection**
  - Native macOS folder picker (`Browse…`) and **Drag & Drop** directly from Finder
  - Inline **Swap Source & Destination** (`⌘⇧S`), **Recent** folders history, and **Finder** reveal
- **Copy Mode Tickboxes + Live Destination Preview**
  - **Copy entire folder**: places the source folder inside the destination (`Destination/SourceName/`)
  - **Copy contents only**: copies items inside source directly into the destination (`rsync` trailing `/`)
- **Live Dual Progress Bars & Telemetry**
  - **Overall progress** calculated from a fast pre-flight dry-run scan
  - **Current file progress** streamed live over a PTY
  - Real-time **Transferred bytes**, **Speed**, **Files count**, **Elapsed**, and **ETA**, plus a scrollable **Transfer Log** (`Clear` & `Save…`)
- **Instant Pause & Continue**
  - Suspends and resumes the `rsync` process group cleanly via `SIGSTOP` / `SIGCONT` with pause-adjusted elapsed timing
  - `--partial` enabled by default so cancelled large transfers resume seamlessly on re-run
- **macOS Quality-of-Life & Safety**
  - **Preview Changes (Dry Run)** modal (`⌘P`) with itemized changes and one-click **Start Copy Now**
  - **Saved Presets** for recurring backups (`~/Library/Application Support/HarakaCopy/config.json`)
  - **Prevent Mac sleep** while transferring via `caffeinate`
  - **Skip macOS clutter** (`.DS_Store`, `._*`, `.Spotlight-V100`, `.Trashes`, `.fseventsd`) + custom exclude patterns
  - Optional `--checksum`, `--ignore-existing`, `-z` compression, `--bwlimit` speed cap, `-X` extended attributes (GNU `rsync 3.x`), and Mirror (`--delete`) with persistent warning badges & confirmation guard
  - Prevents recursive self-copying (destination equal to or inside source)
  - Works out of the box with both macOS built-in `openrsync` and Homebrew GNU `rsync 3.x`

## Setup & Usage

```bash
# 1. Create virtual environment & install PyQt6
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"

# 2. Launch from terminal
./run.sh

# 3. Build double-clickable macOS .app bundle (Haraka Copy.app)
.venv/bin/python build_app.py
```

## Keyboard Shortcuts

| Shortcut | Action |
|---|---|
| `⌘↩` | Start Copy |
| `⌘P` | Preview Changes (Dry Run) |
| `⌘⇧S` | Swap Source & Destination |
| `⌘\` | Toggle Activity Sidebar |
| `⌘.` | Cancel active transfer |

## Architecture

```text
haraka_copy/
├── main.py                 # Entry point & vector icon renderer
├── config.py               # Persistent settings, recents, presets & section states
├── notifications.py        # Finder reveal & macOS notifications
├── engine/                 # Pure-Python rsync backend (zero Qt imports)
│   ├── models.py           # Dataclasses & TransferState
│   ├── formatting.py       # Byte, duration & speed formatting
│   ├── binary.py           # openrsync / GNU rsync detection
│   ├── command.py          # Validation, previews & CLI builder
│   ├── parser.py           # Dry-run & streaming PTY progress parsers
│   ├── process.py          # Process-group signaling & caffeinate controller
│   └── runner.py           # Pausable, cancellable PTY transfer runner
└── ui/                     # Modular PyQt6 UI
    ├── theme.py            # Light/Dark macOS palette & stylesheet
    ├── collapsible.py      # Reusable CollapsibleSection card
    ├── folder_widgets.py   # Drag & drop rows, inline swap & copy-mode cards
    ├── config_panel.py     # Left configuration workspace
    ├── activity_sidebar.py # Right progress & log sidebar
    ├── preview_dialog.py   # Dry-run preview modal
    ├── workers.py          # QThread workers
    └── main_window.py      # Top-level window coordinator
```

## Running Tests

```bash
.venv/bin/pytest -v
```
