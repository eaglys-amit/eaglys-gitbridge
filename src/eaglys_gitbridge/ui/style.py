"""Centralised colour palette and Qt stylesheet for the app."""
from __future__ import annotations

# Palette
BG = "#13151c"          # window background
CARD = "#1c2030"        # group / panel background
CARD_BORDER = "#2b3147"
TEXT = "#e7e9f2"
MUTED = "#8b90a8"
INPUT_BG = "#232838"
INPUT_BORDER = "#343b54"
ACCENT = "#6c8cff"
ACCENT_HOVER = "#7e9bff"
ACCENT_DOWN = "#5a78e8"
SUCCESS = "#3ecf8e"
DANGER = "#ff6b6b"
WARNING = "#f2c14e"

STYLESHEET = f"""
QWidget {{
    background-color: {BG};
    color: {TEXT};
    font-size: 13px;
}}

/* Cards */
QGroupBox {{
    background-color: {CARD};
    border: 1px solid {CARD_BORDER};
    border-radius: 12px;
    margin-top: 14px;
    padding: 16px 14px 14px 14px;
    font-weight: 600;
}}
QGroupBox::title {{
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 14px;
    padding: 0 6px;
    color: {MUTED};
    font-size: 11px;
    text-transform: uppercase;
    letter-spacing: 1px;
}}

QLabel {{
    background: transparent;
}}

/* Text inputs */
QLineEdit, QComboBox {{
    background-color: {INPUT_BG};
    border: 1px solid {INPUT_BORDER};
    border-radius: 8px;
    padding: 9px 11px;
    selection-background-color: {ACCENT};
}}
QLineEdit:focus, QComboBox:focus {{
    border: 1px solid {ACCENT};
}}
QLineEdit:disabled, QComboBox:disabled {{
    color: {MUTED};
    background-color: #1a1e2b;
}}
QLineEdit::placeholder {{
    color: {MUTED};
}}
QComboBox::drop-down {{
    border: none;
    width: 26px;
}}
QComboBox QAbstractItemView {{
    background-color: {INPUT_BG};
    border: 1px solid {INPUT_BORDER};
    selection-background-color: {ACCENT};
    outline: none;
}}

/* Radio buttons */
QRadioButton {{
    spacing: 6px;
    background: transparent;
}}
QRadioButton::indicator {{
    width: 15px;
    height: 15px;
    border-radius: 8px;
    border: 1px solid {INPUT_BORDER};
    background: {INPUT_BG};
}}
QRadioButton::indicator:checked {{
    border: 4px solid {ACCENT};
    background: #fff;
}}

/* Buttons (base = secondary / outlined) */
QPushButton {{
    background-color: transparent;
    color: {TEXT};
    border: 1px solid {INPUT_BORDER};
    border-radius: 8px;
    padding: 9px 18px;
    font-weight: 600;
}}
QPushButton:hover {{
    border-color: {ACCENT};
    color: {ACCENT};
}}
QPushButton:disabled {{
    color: #4d536b;
    border-color: #262b3b;
}}

/* Primary button */
QPushButton#primary {{
    background-color: {ACCENT};
    border: 1px solid {ACCENT};
    color: #ffffff;
}}
QPushButton#primary:hover {{
    background-color: {ACCENT_HOVER};
    border-color: {ACCENT_HOVER};
    color: #ffffff;
}}
QPushButton#primary:pressed {{
    background-color: {ACCENT_DOWN};
}}
QPushButton#primary:disabled {{
    background-color: #313650;
    border-color: #313650;
    color: #6b7090;
}}

/* Danger button */
QPushButton#danger:enabled {{
    color: {DANGER};
    border-color: {DANGER};
}}
QPushButton#danger:hover:enabled {{
    background-color: {DANGER};
    color: #ffffff;
}}

/* Log view */
QPlainTextEdit {{
    background-color: #0f1118;
    border: 1px solid {CARD_BORDER};
    border-radius: 10px;
    padding: 8px;
    color: #c8ccdc;
}}

/* Progress bar */
QProgressBar {{
    background-color: {INPUT_BG};
    border: none;
    border-radius: 5px;
    height: 6px;
    text-align: center;
}}
QProgressBar::chunk {{
    background-color: {ACCENT};
    border-radius: 5px;
}}

/* Scrollbars */
QScrollBar:vertical {{
    background: transparent;
    width: 10px;
    margin: 2px;
}}
QScrollBar::handle:vertical {{
    background: #3a4159;
    border-radius: 5px;
    min-height: 24px;
}}
QScrollBar::handle:vertical:hover {{ background: #49506b; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}
"""
