# Visual themes and Qt stylesheet generation.

from .config import BLUE

THEMES = {
    "obsidian": {"bg": "#050505", "board": "#0d0d0e", "card": "#161618", "card2": "#1e1e21",
                 "input": "#101012", "text": "#f4f4f5", "muted": "#7a7a82", "accent": "#f4f4f5",
                 "accent_text": "#050505", "border": "#2a2a2e", "dot": "#7aa7ff", "track": "#2a2a2e"},
    "graphite": {"bg": "#14151a", "board": "#1c1d23", "card": "#24262e", "card2": "#2c2f39",
                 "input": "#1a1b21", "text": "#eef0f4", "muted": "#8b90a0", "accent": "#e8eaf0",
                 "accent_text": "#14151a", "border": "#363946", "dot": "#9fb4ff", "track": "#363946"},
    "midnight": {"bg": "#050916", "board": "#0b1223", "card": "#121b33", "card2": "#19233f",
                 "input": "#0e1629", "text": "#e7ecff", "muted": "#7f8db3", "accent": "#7aa2ff",
                 "accent_text": "#050916", "border": "#22305a", "dot": "#7aa2ff", "track": "#22305a"},
}

def make_qss(t):
    return f"""
    QMainWindow {{ background: {t['bg']}; }}
    QWidget {{ color: {t['text']}; font-size: 13px; }}
    QScrollArea {{ background: transparent; border: none; }}
    QScrollArea > QWidget > QWidget {{ background: transparent; }}
    QLabel {{ background: transparent; }}
    QFrame#board {{ background: {t['board']}; border: 1px solid {t['border']}; border-radius: 30px; }}
    QFrame#side {{ background: {t['card']}; border-radius: 24px; }}
    QFrame#card {{ background: {t['card']}; border-radius: 22px; }}
    QFrame#bigcard {{ background: {t['card']}; border-radius: 28px; }}
    QFrame#hero {{ background: {t['card2']}; border-radius: 22px; }}
    QFrame#sub {{ background: {t['card2']}; border-radius: 16px; }}
    QFrame#taskrow {{ background: {t['card2']}; border-radius: 16px; }}
    QFrame#docard {{ background: {t['card2']}; border: 2px solid transparent; border-radius: 22px; }}
    QFrame#docard[selected="true"] {{ border: 2px solid {BLUE}; }}
    QFrame#overlay_card {{ background: {t['card']}; border: 1px solid {t['border']}; border-radius: 28px; }}
    QLabel#h1 {{ font-size: 24px; font-weight: 700; }}
    QLabel#title {{ font-size: 15px; font-weight: 600; }}
    QLabel#big {{ font-size: 34px; font-weight: 700; }}
    QLabel#muted {{ color: {t['muted']}; }}
    QLabel#section {{ color: {t['muted']}; font-size: 11px; letter-spacing: 1px; }}
    QPushButton {{ background: {t['card2']}; border: none; border-radius: 12px; padding: 8px 14px; }}
    QPushButton:hover {{ background: {t['border']}; }}
    QPushButton#accent {{ background: {t['accent']}; color: {t['accent_text']}; font-weight: 600; }}
    QPushButton#accent:hover {{ background: {t['text']}; }}
    QPushButton#nav {{ background: transparent; text-align: left; padding: 10px 14px;
                       border-radius: 14px; color: {t['muted']}; }}
    QPushButton#nav:hover {{ background: {t['card2']}; color: {t['text']}; }}
    QPushButton#nav:checked {{ background: {t['accent']}; color: {t['accent_text']}; font-weight: 600; }}
    QLineEdit, QTextEdit, QListWidget, QComboBox, QTimeEdit {{
        background: {t['input']}; border: 1px solid {t['border']}; border-radius: 12px; padding: 6px;
    }}
    QListWidget::item {{ border-radius: 10px; padding: 6px; }}
    QListWidget::item:selected {{ background: {t['card2']}; color: {t['text']}; }}
    QCalendarWidget {{ background: transparent; }}
    QCalendarWidget QWidget#qt_calendar_navigationbar {{ background: {t['card2']}; border-radius: 12px; }}
    QCalendarWidget QWidget {{ background: transparent; color: {t['text']}; }}
    QCalendarWidget QToolButton {{ background: transparent; color: {t['text']}; font-weight: 600; }}
    QCalendarWidget QToolButton:hover {{ background: {t['border']}; border-radius: 8px; }}
    QCalendarWidget QAbstractItemView:enabled {{
        background: {t['card']}; color: {t['text']}; outline: 0;
        selection-background-color: {BLUE}; selection-color: #ffffff;
    }}
    QCalendarWidget QAbstractItemView:disabled {{ color: {t['muted']}; }}
    QProgressBar {{ background: {t['input']}; border: none; border-radius: 4px; max-height: 8px; }}
    QProgressBar::chunk {{ background: {t['accent']}; border-radius: 4px; }}
    QDialog {{ background: {t['card']}; }}
    """
