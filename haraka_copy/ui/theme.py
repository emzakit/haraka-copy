"""Colourful, playful macOS Light & Dark Mode palette and QSS stylesheet for Haraka Copy."""

from __future__ import annotations

from PyQt6.QtGui import QColor, QPalette


def build_palette(dark_mode: bool) -> QPalette:
    """Build a matching QPalette so native widgets, checkboxes, and placeholders never go black-on-dark."""
    palette = QPalette()
    if dark_mode:
        bg = QColor("#16151d")
        base = QColor("#2b2936")
        card = QColor("#22212c")
        text = QColor("#f5f3ff")
        muted = QColor("#9a94b5")
        disabled = QColor("#7d7796")
        accent = QColor("#6366f1")
    else:
        bg = QColor("#f7f5fc")
        base = QColor("#ffffff")
        card = QColor("#f5f3fa")
        text = QColor("#1e1b2e")
        muted = QColor("#635d7a")
        disabled = QColor("#8f89a6")
        accent = QColor("#6366f1")

    palette.setColor(QPalette.ColorRole.Window, bg)
    palette.setColor(QPalette.ColorRole.WindowText, text)
    palette.setColor(QPalette.ColorRole.Base, base)
    palette.setColor(QPalette.ColorRole.AlternateBase, card)
    palette.setColor(QPalette.ColorRole.ToolTipBase, card)
    palette.setColor(QPalette.ColorRole.ToolTipText, text)
    palette.setColor(QPalette.ColorRole.Text, text)
    palette.setColor(QPalette.ColorRole.PlaceholderText, muted)
    palette.setColor(QPalette.ColorRole.Button, card)
    palette.setColor(QPalette.ColorRole.ButtonText, text)
    palette.setColor(QPalette.ColorRole.Highlight, accent)
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#ffffff"))

    palette.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, disabled)
    palette.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.Text, disabled)
    palette.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.ButtonText, disabled)
    return palette


def build_stylesheet(dark_mode: bool) -> str:
    """Return a vibrant, joyful macOS stylesheet with guaranteed contrast in Light & Dark Mode."""
    if dark_mode:
        chrome_bg = "#1e1d26"
        left_bg = "#16151d"
        sidebar_bg = "#121118"
        card_bg = "#22212c"
        header_hover = "#2c2a38"
        sub_bg = "#2b2936"
        border = "#3a374c"
        text = "#f5f3ff"
        muted = "#b0aac8"
        disabled_text = "#7d7796"
        accent = "#818cf8"
        accent_tint = "#262344"
        accent_border = "#6366f1"
        teal = "#22d3ee"
        pink = "#f472b6"
        coral = "#fb7185"
        emerald = "#34d399"
        amber = "#fbbf24"
        warn_bg = "#3b2714"
        warn_text = "#fbbf24"
        danger = "#fb7185"
        danger_bg = "#3e1c26"
        bar_bg = "#312e42"
        pill_bg = "#2d2846"
        pill_text = "#c4b5fd"
        pill_border = "#4c3f7a"
        swap_bg = "#2f2744"
        swap_text = "#f472b6"
        preview_bg = "#172636"
        preview_border = "#284b63"
        preview_text = "#7dd3fc"
        scroll_handle = "#46425c"
        scroll_handle_hover = "#6366f1"
    else:
        chrome_bg = "#ffffff"
        left_bg = "#f7f5fc"
        sidebar_bg = "#f1eef9"
        card_bg = "#ffffff"
        header_hover = "#f6f3ff"
        sub_bg = "#f5f3fa"
        border = "#e3ddf0"
        text = "#1e1b2e"
        muted = "#635d7a"
        disabled_text = "#8f89a6"
        accent = "#6366f1"
        accent_tint = "#eef2ff"
        accent_border = "#6366f1"
        teal = "#0891b2"
        pink = "#db2777"
        coral = "#e11d48"
        emerald = "#059669"
        amber = "#d97706"
        warn_bg = "#fff7ed"
        warn_text = "#c2410c"
        danger = "#e11d48"
        danger_bg = "#fff1f2"
        bar_bg = "#e9e5f5"
        pill_bg = "#f3e8ff"
        pill_text = "#7c3aed"
        pill_border = "#ddd6fe"
        swap_bg = "#fdf2f8"
        swap_text = "#db2777"
        preview_bg = "#ecfeff"
        preview_border = "#a5f3fc"
        preview_text = "#0e7490"
        scroll_handle = "#cfc7e2"
        scroll_handle_hover = "#818cf8"

    return f"""
    QWidget {{
        color: {text};
        font-size: 12px;
    }}
    QMainWindow, QWidget#CentralRoot {{
        background-color: {left_bg};
        color: {text};
    }}
    QDialog {{
        background-color: {left_bg};
        color: {text};
    }}
    QLabel {{
        color: {text};
        background-color: transparent;
    }}
    QCheckBox {{
        color: {text};
        spacing: 7px;
        background-color: transparent;
    }}
    QCheckBox:disabled {{
        color: {disabled_text};
    }}
    QMenu {{
        background-color: {card_bg};
        color: {text};
        border: 1px solid {border};
        border-radius: 8px;
        padding: 4px;
    }}
    QMenu::item {{
        padding: 5px 12px;
        border-radius: 5px;
        color: {text};
    }}
    QMenu::item:selected {{
        background-color: {accent_tint};
        color: {accent};
    }}
    QMenu::item:disabled {{
        color: {disabled_text};
    }}
    QComboBox QAbstractItemView {{
        background-color: {card_bg};
        color: {text};
        border: 1px solid {border};
        selection-background-color: {accent_tint};
        selection-color: {accent};
        outline: none;
    }}
    QScrollBar:vertical {{
        background: transparent;
        width: 8px;
        margin: 4px 2px 4px 2px;
    }}
    QScrollBar::handle:vertical {{
        background: {scroll_handle};
        min-height: 28px;
        border-radius: 4px;
    }}
    QScrollBar::handle:vertical:hover {{
        background: {scroll_handle_hover};
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical,
    QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
        background: none;
        height: 0px;
    }}
    QScrollBar:horizontal {{
        background: transparent;
        height: 8px;
        margin: 2px 4px 2px 4px;
    }}
    QScrollBar::handle:horizontal {{
        background: {scroll_handle};
        min-width: 28px;
        border-radius: 4px;
    }}
    QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal,
    QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {{
        background: none;
        width: 0px;
    }}
    QFrame#AccentRibbon {{
        background: qlineargradient(
            x1:0, y1:0, x2:1, y2:0,
            stop:0.00 #ff8a00,
            stop:0.32 #ff3b6b,
            stop:0.68 #6366f1,
            stop:1.00 #06b6d4
        );
        border: none;
    }}
    QFrame#TopBar {{
        background-color: {chrome_bg};
        border-bottom: 1px solid {border};
    }}
    QFrame#BottomBar {{
        background-color: {chrome_bg};
        border-top: 1px solid {border};
    }}
    QScrollArea#LeftScroll, QWidget#LeftCanvas {{
        background-color: {left_bg};
        border: none;
    }}
    QFrame#ActivitySidebar {{
        background-color: {sidebar_bg};
        border: none;
    }}
    QSplitter::handle {{
        background-color: {border};
    }}
    QFrame#CollapsibleCard, QFrame#Card {{
        background-color: {card_bg};
        border: 1px solid {border};
        border-radius: 12px;
    }}
    QFrame#CollapsibleHeader {{
        background-color: transparent;
        border: none;
        border-top-left-radius: 11px;
        border-top-right-radius: 11px;
    }}
    QFrame#CollapsibleHeader:hover {{
        background-color: {header_hover};
    }}
    QFrame#CollapsibleDivider {{
        background-color: {border};
        max-height: 1px;
        min-height: 1px;
    }}
    QFrame#FolderDropRow {{
        background-color: transparent;
        border: 1.5px solid transparent;
        border-radius: 8px;
    }}
    QFrame#FolderDropRow[dragActive="true"] {{
        border: 1.5px dashed #ff3b6b;
        background-color: {accent_tint};
    }}
    QFrame#CopyModeOptionCard {{
        background-color: {sub_bg};
        border: 1.5px solid {border};
        border-radius: 9px;
    }}
    QFrame#CopyModeOptionCard[selected="true"] {{
        background-color: {accent_tint};
        border: 1.5px solid {accent_border};
    }}
    QFrame#MetricTile {{
        background-color: {sub_bg};
        border: 1px solid {border};
        border-radius: 8px;
    }}
    QFrame#MetricTile[tone="bytes"] {{
        border-top: 2px solid #6366f1;
    }}
    QFrame#MetricTile[tone="speed"] {{
        border-top: 2px solid #ec4899;
    }}
    QFrame#MetricTile[tone="files"] {{
        border-top: 2px solid #10b981;
    }}
    QFrame#MetricTile[tone="elapsed"] {{
        border-top: 2px solid #f59e0b;
    }}
    QFrame#MetricTile[tone="eta"] {{
        border-top: 2px solid #06b6d4;
    }}
    QLabel#AppTitle {{
        font-size: 17px;
        font-weight: 800;
        color: {text};
    }}
    QLabel#EnginePill {{
        background-color: {pill_bg};
        color: {pill_text};
        border: 1px solid {pill_border};
        border-radius: 10px;
        padding: 2px 9px;
        font-size: 11px;
        font-weight: 600;
    }}
    QLabel#SectionDot {{
        border-radius: 4px;
        min-width: 8px;
        max-width: 8px;
        min-height: 8px;
        max-height: 8px;
    }}
    QLabel#SectionTitle {{
        font-size: 13px;
        font-weight: 700;
        color: {text};
    }}
    QLabel#ChevronLabel {{
        font-size: 11px;
        color: {muted};
        font-weight: 700;
    }}
    QLabel#SectionSummary {{
        font-size: 11px;
        color: {muted};
    }}
    QLabel#SectionSubTitle, QCheckBox#SectionSubTitle {{
        font-size: 12px;
        font-weight: 600;
        color: {text};
    }}
    QCheckBox#SectionSubTitle:disabled {{
        color: {disabled_text};
    }}
    QLabel#MutedHint {{
        font-size: 11px;
        color: {muted};
    }}
    QLabel#MetricLabel {{
        font-size: 10px;
        font-weight: 600;
        color: {muted};
    }}
    QLabel#MetricValue {{
        font-size: 13px;
        font-weight: 700;
        color: {text};
    }}
    QLabel#MetricValue[tone="speed"] {{
        color: {pink};
    }}
    QLabel#MetricValue[tone="files"] {{
        color: {emerald};
    }}
    QLabel#MetricValue[tone="elapsed"] {{
        color: {amber};
    }}
    QLabel#MetricValue[accent="true"] {{
        color: {teal};
    }}
    QLabel#HeroPct {{
        font-family: "SF Mono", "Menlo", "Monaco", monospace;
        font-size: 19px;
        font-weight: 800;
        color: {accent};
    }}
    QLabel#PreviewBanner {{
        background-color: {preview_bg};
        border: 1px solid {preview_border};
        border-radius: 7px;
        padding: 6px 10px;
        font-size: 11px;
        font-weight: 600;
        color: {preview_text};
    }}
    QLabel#WarningPill {{
        background-color: {danger_bg};
        color: {danger};
        border: 1px solid {danger};
        border-radius: 9px;
        padding: 2px 8px;
        font-size: 10px;
        font-weight: 700;
    }}
    QLabel#DangerHint {{
        background-color: {warn_bg};
        color: {warn_text};
        border: 1px solid {amber};
        border-radius: 7px;
        padding: 5px 10px;
        font-size: 11px;
        font-weight: 600;
    }}
    QLabel#StatusBadge {{
        background-color: {sub_bg};
        color: {muted};
        border: 1px solid {border};
        border-radius: 10px;
        padding: 2px 10px;
        font-size: 11px;
        font-weight: 700;
    }}
    QLabel#StatusBadge[state="running"] {{
        background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #6366f1, stop:1 #ec4899);
        color: #ffffff;
        border: none;
    }}
    QLabel#StatusBadge[state="paused"] {{
        background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #f59e0b, stop:1 #f97316);
        color: #ffffff;
        border: none;
    }}
    QLabel#StatusBadge[state="completed"] {{
        background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #10b981, stop:1 #06b6d4);
        color: #ffffff;
        border: none;
    }}
    QLabel#StatusBadge[state="error"] {{
        background-color: {danger};
        color: #ffffff;
        border: none;
    }}
    QLineEdit, QComboBox, QSpinBox {{
        background-color: {sub_bg};
        color: {text};
        border: 1px solid {border};
        border-radius: 7px;
        padding: 4px 8px;
        selection-background-color: {accent};
        selection-color: #ffffff;
    }}
    QLineEdit:disabled, QComboBox:disabled, QSpinBox:disabled {{
        color: {muted};
    }}
    QLineEdit:focus, QComboBox:focus, QSpinBox:focus {{
        border: 1.5px solid {accent};
    }}
    QPushButton, QToolButton {{
        background-color: {sub_bg};
        color: {text};
        border: 1px solid {border};
        border-radius: 7px;
        padding: 5px 10px;
        font-weight: 600;
    }}
    QPushButton:hover, QToolButton:hover {{
        border-color: {accent};
        background-color: {accent_tint};
    }}
    QPushButton:disabled, QToolButton:disabled {{
        color: {disabled_text};
    }}
    QPushButton#HeaderMiniBtn {{
        padding: 2px 9px;
        font-size: 11px;
        border-radius: 6px;
    }}
    QToolButton#SwapInlineBtn {{
        background-color: {swap_bg};
        color: {swap_text};
        border: 1px solid {border};
        font-size: 15px;
        font-weight: 700;
        padding: 4px;
        min-width: 32px;
        max-width: 32px;
        border-radius: 8px;
    }}
    QToolButton#SwapInlineBtn:hover {{
        border-color: {pink};
        background-color: {danger_bg};
    }}
    QToolButton#SidebarToggleBtn:checked {{
        background-color: {accent_tint};
        color: {accent};
        border-color: {accent};
    }}
    QPushButton#PrimaryButton {{
        background: qlineargradient(
            x1:0, y1:0, x2:1, y2:0,
            stop:0.0 #6366f1,
            stop:0.55 #a855f7,
            stop:1.0 #ec4899
        );
        color: #ffffff;
        border: none;
        font-weight: 700;
        padding: 8px 20px;
        border-radius: 8px;
    }}
    QPushButton#PrimaryButton:hover {{
        background: qlineargradient(
            x1:0, y1:0, x2:1, y2:0,
            stop:0.0 #4f46e5,
            stop:0.55 #9333ea,
            stop:1.0 #db2777
        );
    }}
    QPushButton#PrimaryButton:disabled {{
        background: {bar_bg};
        border: 1px solid {border};
        color: {disabled_text};
    }}
    QPushButton#PauseButton {{
        background-color: {warn_bg};
        color: {warn_text};
        border: 1.5px solid {amber};
        font-weight: 700;
        padding: 7px 14px;
        border-radius: 8px;
    }}
    QPushButton#PauseButton:disabled {{
        background-color: {sub_bg};
        color: {disabled_text};
        border: 1px solid {border};
    }}
    QPushButton#CancelButton {{
        color: {coral};
        border: 1px solid {border};
        font-weight: 700;
        padding: 7px 14px;
        border-radius: 8px;
    }}
    QPushButton#CancelButton:hover {{
        border-color: {coral};
        background-color: {danger_bg};
    }}
    QPushButton#CancelButton:disabled {{
        color: {disabled_text};
        border-color: {border};
        background-color: {sub_bg};
    }}
    QProgressBar {{
        background-color: {bar_bg};
        border: none;
        border-radius: 5px;
    }}
    QProgressBar#OverallBar::chunk {{
        background: qlineargradient(
            x1:0, y1:0, x2:1, y2:0,
            stop:0.0 #06b6d4,
            stop:0.5 #6366f1,
            stop:1.0 #ec4899
        );
        border-radius: 5px;
    }}
    QProgressBar#FileBar, QProgressBar#FileBar::chunk {{
        border-radius: 3px;
    }}
    QProgressBar#FileBar::chunk {{
        background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #14b8a6, stop:1 #38bdf8);
    }}
    QProgressBar#OverallBar[state="paused"]::chunk {{
        background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #f59e0b, stop:1 #fb923c);
    }}
    QProgressBar#OverallBar[state="completed"]::chunk {{
        background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #10b981, stop:1 #06b6d4);
    }}
    QProgressBar#OverallBar[state="error"]::chunk {{
        background-color: {danger};
    }}
    QPlainTextEdit#MonoLog, QPlainTextEdit#CommandBox {{
        background-color: {sub_bg};
        color: {text};
        border: 1px solid {border};
        border-radius: 7px;
        font-family: "SF Mono", "Menlo", "Monaco", monospace;
        font-size: 11px;
        padding: 5px;
    }}
    """
