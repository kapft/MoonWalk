# Central configuration: paths, constants, and default values.

from pathlib import Path
import os
import sys

APP_DIR = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))

DATA_DIR = Path(os.environ.get("APPDATA", str(Path.home()))) / "MonEspace"

DOCS_DIR = DATA_DIR / "documents"

DATA_FILE = DATA_DIR / "data.json"

TOKEN_FILE = DATA_DIR / "token.json"

CREDS_FILE = APP_DIR / "credentials.json"

FONTS_DIR = APP_DIR / "fonts"

ICON_FILE = Path(getattr(sys, "_MEIPASS", APP_DIR)) / "for-task.ico"

VERSION = "v1.0.3"

GMAIL_SCOPES = [
    "https://www.googleapis.com/auth/gmail.modify",
    "https://www.googleapis.com/auth/gmail.send",
]

RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"

RUN_NAME = "MoonWalk"

BLUE = "#3b82f6"

DEFAULT_TASK_COLOR = "#4d9fff"

DOC_COLORS = {"docx": "#2f6bff", "pptx": "#ff7a1a", "pdf": "#ff3b3b"}
