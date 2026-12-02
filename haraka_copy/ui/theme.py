"""macOS-inspired Light and Dark Mode palette and QSS stylesheet builder."""

from __future__ import annotations


def build_stylesheet(dark_mode: bool) -> str:
    """Return a clean macOS-native stylesheet with distinct workspace/sidebar surfaces."""
    if dark_mode:
        chrome_bg = "#232326"
        left_bg = "#1c1c1e"
        sidebar_bg = "#171719"
        card_bg = "#262629"
        header_hover = "#303035"
        sub_bg = "#2f2f33"
        border = "#38383d"
        text = "#f2f2f7"
        muted = "#9a9aa3"
        accent = "#0a84ff"
        accent_hover = "#3399ff"
        accent_tint = "#1a2d42"
        warn_bg = "#3d2817"
        warn_text = "#ff9f0a"
        danger = "#ff453a"
        danger_bg = "#3e1d1c"
        success = "#30d158"
        bar_bg = "#36363b"
    else:
        chrome_bg = "#fbfbfd"
        left_bg = "#f5f5f7"
        sidebar_bg = "#ededf0"
        card_bg = "#ffffff"
        header_hover = "#f0f0f4"
        sub_bg = "#f2f2f5"
        border = "#d8d8de"
        text = "#1d1d1f"
        muted = "#6e6e73"
        accent = "#007aff"
        accent_hover = "#0063d1"
        accent_tint = "#eef6ff"
        warn_bg = "#fff4e5"
        warn_text = "#b25000"
        danger = "#d70015"
        danger_bg = "#ffeceb"
        success = "#248a3d"
        bar_bg = "#e5e5ea"

    return f"""
    QMainWindow, QWidget#CentralRoot {{
        background-color: {left_bg};
        color: {text};
        font-size: 12px;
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
        border-radius: 10px;
    }}
    QFrame#CollapsibleHeader {{
        background-color: transparent;
        border: none;
        border-top-left-radius: 9px;
        border-top-right-radius: 9px;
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
        border: 1px solid transparent;
        border-radius: 7px;
    }}
    QFrame#FolderDropRow[dragActive="true"] {{
        border: 1.5px dashed {accent};
        background-color: {accent_tint};
    }}
    QFrame#CopyModeOptionCard {{
        background-color: {sub_bg};
        border: 1px solid {border};
        border-radius: 8px;
    }}
    QFrame#CopyModeOptionCard[selected="true"] {{
        background-color: {accent_tint};
        border: 1px solid {accent};
    }}
    QFrame#MetricTile {{
        background-color: {sub_bg};
        border: 1px solid {border};
        border-radius: 7px;
    }}
    QLabel#AppTitle {{
        font-size: 16px;
        font-weight: 700;
        color: {text};
    }}
    QLabel#EnginePill {{
        background-color: {sub_bg};
        color: {muted};
        border: 1px solid {border};
        border-radius: 9px;
        padding: 2px 8px;
        font-size: 11px;
        font-weight: 500;
    }}
    QLabel#SectionTitle {{
        font-size: 13px;
        font-weight: 600;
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
    QLabel#SectionSubTitle {{
        font-size: 12px;
        font-weight: 600;
        color: {text};
    }}
    QLabel#MutedHint {{
        font-size: 11px;
        color: {muted};
    }}
    QLabel#MetricLabel {{
        font-size: 10px;
        font-weight: 500;
        color: {muted};
    }}
    QLabel#MetricValue {{
        font-size: 13px;
        font-weight: 600;
        color: {text};
    }}
    QLabel#MetricValue[accent="true"] {{
        color: {accent};
    }}
    QLabel#HeroPct {{
        font-family: "SF Mono", "Menlo", "Monaco", monospace;
        font-size: 18px;
        font-weight: 700;
        color: {text};
    }}
    QLabel#PreviewBanner {{
        background-color: {sub_bg};
        border: 1px solid {border};
        border-radius: 6px;
        padding: 6px 10px;
        font-size: 11px;
        color: {text};
    }}
    QLabel#WarningPill {{
        background-color: {danger_bg};
        color: {danger};
        border: 1px solid {danger};
        border-radius: 9px;
        padding: 2px 8px;
        font-size: 10px;
        font-weight: 600;
    }}
    QLabel#DangerHint {{
        background-color: {warn_bg};
        color: {warn_text};
        border-radius: 6px;
        padding: 5px 10px;
        font-size: 11px;
        font-weight: 600;
    }}
    QLabel#StatusBadge {{
        background-color: {sub_bg};
        color: {text};
        border: 1px solid {border};
        border-radius: 10px;
        padding: 2px 9px;
        font-size: 11px;
        font-weight: 600;
    }}
    QLabel#StatusBadge[state="running"] {{
        background-color: {accent};
        color: #ffffff;
        border-color: {accent};
    }}
    QLabel#StatusBadge[state="paused"] {{
        background-color: {warn_text};
        color: #ffffff;
        border-color: {warn_text};
    }}
    QLabel#StatusBadge[state="completed"] {{
        background-color: {success};
        color: #ffffff;
        border-color: {success};
    }}
    QLabel#StatusBadge[state="error"] {{
        background-color: {danger};
        color: #ffffff;
        border-color: {danger};
    }}
    QLineEdit, QComboBox, QSpinBox {{
        background-color: {sub_bg};
        color: {text};
        border: 1px solid {border};
        border-radius: 6px;
        padding: 4px 8px;
        selection-background-color: {accent};
    }}
    QLineEdit:focus, QComboBox:focus, QSpinBox:focus {{
        border: 1px solid {accent};
    }}
    QPushButton, QToolButton {{
        background-color: {sub_bg};
        color: {text};
        border: 1px solid {border};
        border-radius: 6px;
        padding: 5px 10px;
        font-weight: 500;
    }}
    QPushButton:hover, QToolButton:hover {{
        border-color: {accent};
    }}
    QPushButton:disabled, QToolButton:disabled {{
        color: {muted};
    }}
    QPushButton#HeaderMiniBtn {{
        padding: 2px 8px;
        font-size: 11px;
        border-radius: 5px;
    }}
    QToolButton#SwapInlineBtn {{
        font-size: 14px;
        font-weight: 600;
        padding: 4px;
        min-width: 30px;
        max-width: 30px;
    }}
    QToolButton#SidebarToggleBtn:checked {{
        background-color: {accent_tint};
        color: {accent};
        border-color: {accent};
    }}
    QPushButton#PrimaryButton {{
        background-color: {accent};
        color: #ffffff;
        border: 1px solid {accent};
        font-weight: 600;
        padding: 7px 18px;
    }}
    QPushButton#PrimaryButton:hover {{
        background-color: {accent_hover};
    }}
    QPushButton#PrimaryButton:disabled {{
        background-color: {bar_bg};
        border-color: {border};
        color: {muted};
    }}
    QPushButton#PauseButton {{
        background-color: {warn_bg};
        color: {warn_text};
        border: 1px solid {warn_text};
        font-weight: 600;
        padding: 7px 14px;
    }}
    QPushButton#PauseButton:disabled {{
        background-color: {sub_bg};
        color: {muted};
        border-color: {border};
    }}
    QPushButton#CancelButton {{
        color: {danger};
        border: 1px solid {border};
        font-weight: 600;
        padding: 7px 14px;
    }}
    QPushButton#CancelButton:hover {{
        border-color: {danger};
    }}
    QPushButton#CancelButton:disabled {{
        color: {muted};
        border-color: {border};
    }}
    QProgressBar {{
        background-color: {bar_bg};
        border: none;
        border-radius: 5px;
    }}
    QProgressBar::chunk {{
        background-color: {accent};
        border-radius: 5px;
    }}
    QProgressBar#FileBar, QProgressBar#FileBar::chunk {{
        border-radius: 3px;
    }}
    QProgressBar#OverallBar[state="paused"]::chunk {{
        background-color: {warn_text};
    }}
    QProgressBar#OverallBar[state="completed"]::chunk {{
        background-color: {success};
    }}
    QProgressBar#OverallBar[state="error"]::chunk {{
        background-color: {danger};
    }}
    QPlainTextEdit#MonoLog, QPlainTextEdit#CommandBox {{
        background-color: {sub_bg};
        color: {text};
        border: 1px solid {border};
        border-radius: 6px;
        font-family: "SF Mono", "Menlo", "Monaco", monospace;
        font-size: 11px;
        padding: 4px;
    }}
    """
