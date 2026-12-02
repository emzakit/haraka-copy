<p align="center">
  <img src="assets/app-icon.png" width="112" height="112" alt="Haraka Copy Icon" />
</p>

<h1 align="center">Haraka Copy</h1>

<p align="center">
  <strong>Because watching Finder say <em>"About 14 hours remaining"</em> builds character nobody asked for.</strong><br/>
  A colourful, pausable, <code>rsync</code>-powered folder copier for macOS built in Python &amp; PyQt6.
  If you've used FastCopy on Windows, you'll get the idea.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/macOS-12%2B-6366f1?style=flat-square&logo=apple&logoColor=white" alt="macOS 12+" />
  <img src="https://img.shields.io/badge/Python-3.10%2B-ec4899?style=flat-square&logo=python&logoColor=white" alt="Python 3.10+" />
  <img src="https://img.shields.io/badge/GUI-PyQt6-06b6d4?style=flat-square" alt="PyQt6" />
  <img src="https://img.shields.io/badge/Engine-rsync-10b981?style=flat-square" alt="rsync" />
  <img src="https://img.shields.io/badge/License-MIT-f59e0b?style=flat-square" alt="MIT License" />
</p>

---

> **Why *Haraka*?**
> *Haraka* means **fast / swift** in Swahili (and *motion* in Arabic). It gives you all the battle-tested speed and resumability of `rsync`—minus the *"wait, did I forget the trailing slash and just explode 4,000 files onto my Desktop?!"* panic.

---

## Screenshots

### Light Mode — Live Transfer in Motion
![Haraka Copy Light Mode](assets/screenshot-light.png)

### Dark Mode — Collapsible Options & Instant Pause / Resume
![Haraka Copy Dark Mode](assets/screenshot-dark.png)

---

## Features That Spark Joy

- **No More Trailing-Slash Roulette**
  - Two crystal-clear mutually exclusive tickbox cards: **Copy entire folder** (`Destination/FolderName/`) vs. **Copy contents only** (straight into `Destination/`).
  - A live **Result path** banner shows *exactly* where your files will land before you press go.
- **Drag, Drop, Swap & Zoom**
  - Drop folders straight from Finder onto Source or Destination, hit the inline **`⇅`** swap button (`⌘⇧S`), pull from **Recent** folders, or jump straight to **Finder**.
- **True Pause & Continue (Without Losing a Byte)**
  - Need your SSD or CPU back for a quick video call? Hit **⏸ Pause** to cleanly freeze the `rsync` process group (`SIGSTOP`), and **▶ Continue** (`SIGCONT`) right where you left off—with pause-adjusted elapsed timing.
  - `--partial` is on by default, so even if you cancel a giant transfer, re-running picks up right where it stopped.
- **Dual Progress Bars & Live Activity Sidebar**
  - Pre-flight dry-run scan calculates exact total transfer size so the **Overall Progress** bar is genuinely accurate, paired with a live **Current File** progress bar, **Transferred**, **Speed**, **Files**, **Elapsed**, **ETA**, and a live **Transfer Log** (`Clear` / `Save…`).
  - Toggle the sidebar anytime (`◫ Activity` or `⌘\`) or flip between **Light & Dark Mode** (`☾` / `☀`) right from the top bar.
- **Every Section Collapsible**
  - Keep your workspace tidy: collapse **Folders**, **Copy Mode**, **Transfer Options**, **Filters & Speed**, **rsync Command**, **Transfer Progress**, or **Transfer Log**—every collapsed header still displays a live summary at a glance.
- **Thoughtful macOS Guardrails & QOL**
  - **Preview Changes (Dry Run)** modal (`⌘P`) lets you inspect every file to be copied or deleted before touching disk.
  - **Saved Presets** for recurring backups (`~/Library/Application Support/HarakaCopy/config.json`).
  - **Prevent Mac sleep** via `caffeinate` so 100 GB external drive backups don't snooze halfway through.
  - **Skip macOS clutter** (`.DS_Store`, `._*`, `.Spotlight-V100`, `.Trashes`, `.fseventsd`) plus custom comma-separated exclude patterns.
  - Optional `--checksum`, `--ignore-existing`, `-z` compression, `--bwlimit` speed cap, `-X` extended attributes (auto-unlocked when Homebrew GNU `rsync 3.x` is installed), and **Mirror (`--delete`)** with persistent warning badges & confirmation prompts.
  - **Anti-ouroboros protection**: refuses to copy a folder into itself or one of its own subfolders.
  - Native **macOS notification + sound** when the copy finishes.

---

## Quick Start

```bash
# 1. Clone the repo
git clone https://github.com/emzakit/haraka-copy.git
cd haraka-copy

# 2. Set up a virtual environment & install dependencies
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"

# 3. Launch Haraka Copy!
./run.sh
```

### Build the Double-Clickable `Haraka Copy.app`
Want to launch it from Finder, Spotlight, or your Dock with its sunset icon?

```bash
.venv/bin/python build_app.py
```

This generates **`Haraka Copy.app`** right in the project folder. *(Tip: if you move the repo later, re-run `build_app.py` to refresh the launcher path.)*

---

## Keyboard Shortcuts

| Shortcut | What it does |
|---|---|
| `⌘↩` | **Start Copy** |
| `⌘P` | **Preview Changes (Dry Run)** |
| `⌘⇧S` | **Swap Source & Destination** |
| `⌘\` | **Toggle Activity & Log Sidebar** |
| `⌘.` | **Cancel** active transfer |

---

## Under the Hood

Haraka Copy is split cleanly into a pure-Python `rsync` engine (zero Qt imports) and a modular PyQt6 interface:

```text
haraka_copy/
├── main.py                 # Entry point & vector squircle icon renderer
├── config.py               # Persistent recents, presets & collapsible states
├── notifications.py        # Finder reveal & native macOS notifications
├── engine/                 # Pure-Python rsync backend
│   ├── models.py           # Dataclasses & TransferState enum
│   ├── formatting.py       # Human-readable bytes, duration & speed parsers
│   ├── binary.py           # Auto-detects Homebrew GNU rsync 3.x or macOS openrsync
│   ├── command.py          # Validation, destination preview & CLI builder
│   ├── parser.py           # Dry-run stats & streaming PTY progress parsers
│   ├── process.py          # SIGSTOP/SIGCONT process-group & caffeinate controller
│   └── runner.py           # Pre-flight scan & live PTY transfer runner
└── ui/                     # Modular PyQt6 interface
    ├── theme.py            # Sunset-kinetic Light & Dark Mode QSS
    ├── collapsible.py      # CollapsibleSection card with live summaries & accent dots
    ├── folder_widgets.py   # Drag & drop rows, inline swap & Copy Mode tickbox cards
    ├── config_panel.py     # Left configuration workspace
    ├── activity_sidebar.py # Right live progress & log sidebar
    ├── preview_dialog.py   # Dry-run preview modal
    ├── workers.py          # Non-blocking QThread workers
    └── main_window.py      # Top-level coordinator, toolbar, splitter & shortcuts
```

---

## Running Tests

```bash
# Run unit, real-rsync integration (folder/contents/pause/cancel), and GUI smoke tests
.venv/bin/pytest -v
```

---

## License

Released under the [MIT License](LICENSE) © 2026 Mundhir Werner.



