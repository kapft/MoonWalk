import sys
import os
import json
import time
import base64
import asyncio
import threading
import subprocess
import webbrowser
import winreg
import email.utils
from email.message import EmailMessage
from pathlib import Path

from PySide6.QtCore import Qt, QThread, Signal, QFileInfo, QTimer, QSize, QRectF, QPointF
from PySide6.QtGui import QIcon, QPixmap, QPainter, QPainterPath, QColor, QPen, QFont, QFontDatabase
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QGridLayout,
    QFrame, QLabel, QPushButton, QToolButton, QLineEdit, QListWidget,
    QListWidgetItem, QTextEdit, QDialog, QDialogButtonBox, QFormLayout,
    QComboBox, QCheckBox, QFileDialog, QMessageBox, QMenu, QFileIconProvider,
    QProgressBar, QSizePolicy,
)

from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build as gbuild


# ---------------------------------------------------------------- Chemins
APP_DIR = Path(__file__).resolve().parent
DATA_DIR = Path(os.environ.get("APPDATA", str(Path.home()))) / "MonEspace"
DATA_DIR.mkdir(parents=True, exist_ok=True)
DATA_FILE = DATA_DIR / "data.json"
TOKEN_FILE = DATA_DIR / "token.json"
CREDS_FILE = APP_DIR / "credentials.json"
FONTS_DIR = APP_DIR / "fonts"

SCOPES = [
    "https://www.googleapis.com/auth/gmail.modify",
    "https://www.googleapis.com/auth/gmail.send",
]
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
RUN_NAME = "MonEspace"


# ---------------------------------------------------------------- Thèmes
THEMES = {
    "gris_clair": {"bg": "#2c3038", "panel": "#363b44", "text": "#eef0f3", "muted": "#9ca3af",
                   "accent": "#8ea3ff", "input": "#2a2e36", "hover": "#444a55",
                   "border": "#2c3038", "dot": "#8ea3ff"},
    "bleu_nuit": {"bg": "#0b1020", "panel": "#141c33", "text": "#e6ebff", "muted": "#7f8db3",
                  "accent": "#5b8cff", "input": "#0f1629", "hover": "#1f2a48",
                  "border": "#0b1020", "dot": "#7aa7ff"},
    "gris_tres_clair": {"bg": "#eceef2", "panel": "#ffffff", "text": "#1d2026", "muted": "#6b7280",
                        "accent": "#4f6ef7", "input": "#f4f5f7", "hover": "#e4e7ec",
                        "border": "#eceef2", "dot": "#4f6ef7"},
    "modern": {"bg": "#0a0a0a", "panel": "#16181d", "text": "#f2f2f2", "muted": "#8a8f98",
               "accent": "#4f9dff", "input": "#0f1115", "hover": "#262a31",
               "border": "#ffffff", "dot": "#6cb6ff"},
}


def make_qss(t):
    return f"""
    QMainWindow {{ background: {t['bg']}; }}
    QDialog {{ background: {t['panel']}; }}
    QWidget {{ color: {t['text']}; font-size: 13px; }}
    QLabel {{ background: transparent; }}
    QFrame#board {{ background: {t['bg']}; border: 2px solid {t['border']}; border-radius: 24px; }}
    QFrame#card {{ background: {t['panel']}; border-radius: 18px; }}
    QFrame#sidebar {{ background: {t['panel']}; border-radius: 18px; }}
    QLabel#title {{ font-size: 15px; font-weight: 600; }}
    QLabel#muted {{ color: {t['muted']}; }}
    QPushButton {{
        background: {t['hover']}; border: none; border-radius: 12px; padding: 8px 14px;
    }}
    QPushButton:hover {{ background: {t['accent']}; color: #ffffff; }}
    QToolButton {{ background: {t['hover']}; border: none; border-radius: 14px; padding: 0px; }}
    QToolButton:hover {{ background: {t['accent']}; }}
    QLineEdit, QTextEdit, QListWidget, QComboBox {{
        background: {t['input']}; border: 1px solid {t['hover']}; border-radius: 12px; padding: 6px;
    }}
    QListWidget::item {{ border-radius: 10px; }}
    QListWidget::item:selected {{ background: {t['hover']}; color: {t['text']}; }}
    QProgressBar {{ background: {t['input']}; border: none; border-radius: 3px; }}
    QProgressBar::chunk {{ background: {t['accent']}; border-radius: 3px; }}
"""


# ---------------------------------------------------------------- Traductions
T = {
    "fr": {
        "tasks": "Tâches", "new_task": "Nouvelle tâche…", "add": "Ajouter", "delete": "Supprimer",
        "notes": "Notes rapides", "clear": "Effacer",
        "spotify": "Spotify", "pause": "Pause", "next": "Suivant", "open_spotify": "Ouvrir Spotify",
        "sp_none": "Aucune lecture",
        "mail_title": "Gmail · 7 derniers jours", "connect": "Connecter Gmail",
        "refresh": "Actualiser", "no_mail": "Aucun mail", "loading": "Chargement…",
        "sending": "Envoi en cours…", "sent": "Message envoyé ✔",
        "reply": "Répondre", "send": "Envoyer", "cancel": "Annuler", "to": "À",
        "subject": "Objet", "your_msg": "Écris ta réponse…",
        "settings": "Paramètres", "theme": "Thème", "language": "Langue",
        "autostart": "Lancer au démarrage de Windows", "browser": "Navigateur pour les sites",
        "default_browser": "Par défaut", "save": "Enregistrer",
        "add_shortcut": "Ajouter un raccourci", "kind": "Type", "kind_app": "Application installée",
        "kind_file": "Fichier (.exe, .lnk…)", "kind_url": "Site web", "app": "Application",
        "file": "Fichier", "url": "Adresse (URL)", "name": "Nom", "icon": "Icône (optionnelle)",
        "choose": "Choisir…", "required": "Remplis le nom et la cible.",
        "remove": "Supprimer le raccourci",
        "missing_creds": "credentials.json introuvable dans le dossier de l'application.",
        "gmail_error": "Erreur Gmail : ", "no_app": "Aucune application trouvée",
        "theme_gris_clair": "Gris clair", "theme_bleu_nuit": "Bleu nuit",
        "theme_gris_tres_clair": "Gris très clair", "theme_modern": "Modern",
        "pick_app_file": "Applications (*.exe *.lnk);;Tous (*.*)",
        "pick_image": "Images (*.png *.jpg *.jpeg *.ico *.bmp)",
    },
    "en": {
        "tasks": "Tasks", "new_task": "New task…", "add": "Add", "delete": "Delete",
        "notes": "Quick notes", "clear": "Clear",
        "spotify": "Spotify", "pause": "Pause", "next": "Next", "open_spotify": "Open Spotify",
        "sp_none": "Nothing playing",
        "mail_title": "Gmail · last 7 days", "connect": "Connect Gmail",
        "refresh": "Refresh", "no_mail": "No emails", "loading": "Loading…",
        "sending": "Sending…", "sent": "Message sent ✔",
        "reply": "Reply", "send": "Send", "cancel": "Cancel", "to": "To",
        "subject": "Subject", "your_msg": "Write your reply…",
        "settings": "Settings", "theme": "Theme", "language": "Language",
        "autostart": "Start with Windows", "browser": "Browser for websites",
        "default_browser": "Default", "save": "Save",
        "add_shortcut": "Add shortcut", "kind": "Type", "kind_app": "Installed application",
        "kind_file": "File (.exe, .lnk…)", "kind_url": "Website", "app": "Application",
        "file": "File", "url": "Address (URL)", "name": "Name", "icon": "Icon (optional)",
        "choose": "Choose…", "required": "Please fill in the name and the target.",
        "remove": "Remove shortcut",
        "missing_creds": "credentials.json not found in the app folder.",
        "gmail_error": "Gmail error: ", "no_app": "No application found",
        "theme_gris_clair": "Light grey", "theme_bleu_nuit": "Midnight blue",
        "theme_gris_tres_clair": "Very light grey", "theme_modern": "Modern",
        "pick_app_file": "Applications (*.exe *.lnk);;All (*.*)",
        "pick_image": "Images (*.png *.jpg *.jpeg *.ico *.bmp)",
    },
}


# ---------------------------------------------------------------- Données
DEFAULT_DATA = {
    "settings": {"theme": "bleu_nuit", "lang": "fr", "autostart": False, "browser": ""},
    "tasks": [],
    "notes": "",
    "shortcuts": [],
}


def load_data():
    data = json.loads(json.dumps(DEFAULT_DATA))
    if DATA_FILE.exists():
        try:
            saved = json.loads(DATA_FILE.read_text(encoding="utf-8"))
            for k in data:
                if k in saved:
                    if isinstance(data[k], dict):
                        data[k].update(saved[k])
                    else:
                        data[k] = saved[k]
        except (json.JSONDecodeError, OSError):
            pass
    return data


def save_data(data):
    DATA_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


# ---------------------------------------------------------------- Outils visuels
def draw_icon(kind, color, size=22):
    pm = QPixmap(size, size)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    c = QColor(color)
    s = size
    pen = QPen(c, max(1.6, s / 11), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)

    if kind == "pause":
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(c)
        p.drawRoundedRect(QRectF(s * 0.27, s * 0.22, s * 0.16, s * 0.56), 2, 2)
        p.drawRoundedRect(QRectF(s * 0.57, s * 0.22, s * 0.16, s * 0.56), 2, 2)
    elif kind == "next":
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(c)
        path = QPainterPath()
        path.moveTo(s * 0.2, s * 0.24)
        path.lineTo(s * 0.62, s * 0.5)
        path.lineTo(s * 0.2, s * 0.76)
        path.closeSubpath()
        p.drawPath(path)
        p.drawRoundedRect(QRectF(s * 0.68, s * 0.24, s * 0.12, s * 0.52), 2, 2)
    elif kind == "plus":
        p.setPen(pen)
        p.drawLine(QPointF(s * 0.5, s * 0.2), QPointF(s * 0.5, s * 0.8))
        p.drawLine(QPointF(s * 0.2, s * 0.5), QPointF(s * 0.8, s * 0.5))
    elif kind == "gear":
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(QRectF(s * 0.2, s * 0.2, s * 0.6, s * 0.6))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(c)
        p.drawEllipse(QRectF(s * 0.42, s * 0.42, s * 0.16, s * 0.16))
    p.end()
    return QIcon(pm)


def rounded(pm, size, radius):
    scaled = pm.scaled(size, size, Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                       Qt.TransformationMode.SmoothTransformation)
    out = QPixmap(size, size)
    out.fill(Qt.GlobalColor.transparent)
    p = QPainter(out)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    path = QPainterPath()
    path.addRoundedRect(QRectF(0, 0, size, size), radius, radius)
    p.setClipPath(path)
    p.drawPixmap((size - scaled.width()) // 2, (size - scaled.height()) // 2, scaled)
    p.end()
    return out


def mmss(seconds):
    s = max(0, int(seconds))
    return f"{s // 60}:{s % 60:02d}"


def load_fonts():
    families = []
    if FONTS_DIR.exists():
        for f in FONTS_DIR.iterdir():
            if f.suffix.lower() in (".otf", ".ttf"):
                fid = QFontDatabase.addApplicationFont(str(f))
                if fid != -1:
                    families += QFontDatabase.applicationFontFamilies(fid)
    return families


class ThemePreview(QWidget):
    def __init__(self, th):
        super().__init__()
        self.th = th
        self.setFixedHeight(70)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        th = self.th
        p.setBrush(QColor(th["bg"]))
        p.setPen(QPen(QColor(th["border"]), 2))
        p.drawRoundedRect(QRectF(1, 1, w - 2, h - 2), 12, 12)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(th["panel"]))
        p.drawRoundedRect(QRectF(8, 8, w * 0.55 - 12, h * 0.55 - 12), 6, 6)
        p.drawRoundedRect(QRectF(w * 0.55, 8, w * 0.45 - 16, h * 0.3), 6, 6)
        p.drawRoundedRect(QRectF(8, h * 0.6, w * 0.4 - 12, h * 0.32), 6, 6)
        p.drawRoundedRect(QRectF(w * 0.4 + 4, h * 0.6, w * 0.6 - 20, h * 0.32), 6, 6)
        p.setBrush(QColor(th["accent"]))
        p.drawRoundedRect(QRectF(w * 0.58, h * 0.42, w * 0.25, 6), 3, 3)
        p.end()


class ThemeTile(QFrame):
    clicked = Signal(str)

    def __init__(self, key, label, accent):
        super().__init__()
        self.key = key
        self.accent = accent
        self.selected = False
        self.setObjectName("tile")
        self.setFixedSize(156, 128)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(8, 8, 8, 8)
        lay.setSpacing(6)
        lay.addWidget(ThemePreview(THEMES[key]))
        name = QLabel(label)
        name.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(name)
        self.apply_style()

    def set_selected(self, sel):
        self.selected = sel
        self.apply_style()

    def apply_style(self):
        border = self.accent if self.selected else "transparent"
        self.setStyleSheet(
            f"QFrame#tile {{ border: 2px solid {border}; border-radius: 14px; background: transparent; }}"
        )

    def mousePressEvent(self, e):
        self.clicked.emit(self.key)


# ---------------------------------------------------------------- Windows
def spotify_running():
    out = subprocess.run(
        ["tasklist", "/FI", "IMAGENAME eq Spotify.exe"],
        capture_output=True, text=True, creationflags=subprocess.CREATE_NO_WINDOW,
    ).stdout
    return "Spotify.exe" in out


def open_spotify():
    try:
        os.startfile("spotify:")
    except OSError:
        webbrowser.open("https://open.spotify.com")


BROWSERS = {
    "Brave": [
        r"%PROGRAMFILES%\BraveSoftware\Brave-Browser\Application\brave.exe",
        r"%LOCALAPPDATA%\BraveSoftware\Brave-Browser\Application\brave.exe",
    ],
    "Chrome": [
        r"%PROGRAMFILES%\Google\Chrome\Application\chrome.exe",
        r"%PROGRAMFILES(X86)%\Google\Chrome\Application\chrome.exe",
        r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe",
    ],
    "Edge": [
        r"%PROGRAMFILES(X86)%\Microsoft\Edge\Application\msedge.exe",
        r"%PROGRAMFILES%\Microsoft\Edge\Application\msedge.exe",
    ],
}


def find_browser(name):
    for p in BROWSERS.get(name, []):
        full = os.path.expandvars(p)
        if os.path.exists(full):
            return full
    return ""


def scan_start_menu():
    dirs = [
        Path(os.environ.get("APPDATA", "")) / "Microsoft/Windows/Start Menu/Programs",
        Path(os.environ.get("PROGRAMDATA", "C:/ProgramData")) / "Microsoft/Windows/Start Menu/Programs",
    ]
    apps = {}
    for d in dirs:
        if not d.exists():
            continue
        for lnk in d.rglob("*.lnk"):
            apps.setdefault(lnk.stem, str(lnk))
    return dict(sorted(apps.items(), key=lambda x: x[0].lower()))


def set_autostart(enabled):
    exe = Path(sys.executable)
    pythonw = exe.with_name("pythonw.exe")
    runner = pythonw if pythonw.exists() else exe
    cmd = f'"{runner}" "{Path(__file__).resolve()}"'
    key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE)
    try:
        if enabled:
            winreg.SetValueEx(key, RUN_NAME, 0, winreg.REG_SZ, cmd)
        else:
            try:
                winreg.DeleteValue(key, RUN_NAME)
            except FileNotFoundError:
                pass
    finally:
        winreg.CloseKey(key)


# ---------------------------------------------------------------- Spotify (Windows SMTC)
# Nécessite winsdk (Python 3.12 recommandé). Sans winsdk, la carte reste vide.
async def spotify_session():
    from winsdk.windows.media.control import (
        GlobalSystemMediaTransportControlsSessionManager as Manager,
    )
    mgr = await Manager.request_async()
    for s in mgr.get_sessions():
        if "spotify" in s.source_app_user_model_id.lower():
            return s
    return None


def _secs(v):
    return v.total_seconds() if hasattr(v, "total_seconds") else float(v) / 1e7


async def spotify_info():
    try:
        s = await spotify_session()
    except Exception:
        return None
    if s is None:
        return None
    props = await s.try_get_media_properties_async()
    tl = s.get_timeline_properties()
    playing = s.get_playback_info().playback_status == 4  # 4 = Playing
    art = None
    if props.thumbnail:
        try:
            from winsdk.windows.storage.streams import DataReader
            stream = await props.thumbnail.open_read_async()
            reader = DataReader(stream)
            await reader.load_async(stream.size)
            art = bytes(reader.read_buffer(stream.size))
        except Exception:
            art = None
    return {
        "title": props.title or "",
        "artist": props.artist or "",
        "playing": playing,
        "pos": _secs(tl.position),
        "end": _secs(tl.end_time),
        "art": art,
    }


async def spotify_control(action):
    s = await spotify_session()
    if s is None:
        return
    if action == "toggle":
        await s.try_toggle_play_pause_async()
    elif action == "next":
        await s.try_skip_next_async()


class SpotifyWorker(QThread):
    info = Signal(object)

    def __init__(self):
        super().__init__()
        self._run = True

    def run(self):
        while self._run:
            try:
                data = asyncio.run(spotify_info())
            except Exception:
                data = None
            self.info.emit(data)
            self.msleep(1000)

    def stop(self):
        self._run = False
        self.wait(3000)


# ---------------------------------------------------------------- Gmail
def get_gmail_service():
    creds = None
    if TOKEN_FILE.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_FILE), SCOPES)
        if not creds.has_scopes(SCOPES):
            creds = None
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not CREDS_FILE.exists():
                raise FileNotFoundError(f"{CREDS_FILE} introuvable")
            flow = InstalledAppFlow.from_client_secrets_file(str(CREDS_FILE), SCOPES)
            creds = flow.run_local_server(port=0)
        TOKEN_FILE.write_text(creds.to_json(), encoding="utf-8")
    return gbuild("gmail", "v1", credentials=creds, cache_discovery=False)


class GmailWorker(QThread):
    done = Signal(list)
    error = Signal(str)

    def run(self):
        try:
            svc = get_gmail_service()
            resp = svc.users().messages().list(
                userId="me", q="newer_than:7d", maxResults=25
            ).execute()
            out = []
            for m in resp.get("messages", []):
                full = svc.users().messages().get(
                    userId="me", id=m["id"], format="metadata",
                    metadataHeaders=["From", "Subject", "Message-ID"],
                ).execute()
                h = {x["name"].lower(): x["value"] for x in full["payload"]["headers"]}
                name, addr = email.utils.parseaddr(h.get("from", ""))
                out.append({
                    "thread": full["threadId"],
                    "name": name or addr or "?",
                    "addr": addr,
                    "subject": h.get("subject", ""),
                    "snippet": full.get("snippet", ""),
                    "unread": "UNREAD" in full.get("labelIds", []),
                    "msgid": h.get("message-id", ""),
                })
            self.done.emit(out)
        except Exception as e:
            self.error.emit(str(e))


class SendWorker(QThread):
    done = Signal()
    error = Signal(str)

    def __init__(self, mail, body):
        super().__init__()
        self.mail = mail
        self.body = body

    def run(self):
        try:
            if not self.mail["addr"]:
                raise ValueError("adresse introuvable")
            svc = get_gmail_service()
            msg = EmailMessage()
            msg["To"] = self.mail["addr"]
            subj = self.mail["subject"] or ""
            if not subj.lower().startswith("re:"):
                subj = "Re: " + subj if subj else "Re:"
            msg["Subject"] = subj
            if self.mail["msgid"]:
                msg["In-Reply-To"] = self.mail["msgid"]
                msg["References"] = self.mail["msgid"]
            msg.set_content(self.body)
            raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()
            svc.users().messages().send(
                userId="me", body={"raw": raw, "threadId": self.mail["thread"]}
            ).execute()
            self.done.emit()
        except Exception as e:
            self.error.emit(str(e))


# ---------------------------------------------------------------- Dialogues
class ShortcutDialog(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.p = parent
        self.setWindowTitle(parent.t("add_shortcut"))
        self.setMinimumWidth(460)
        self.form = QFormLayout(self)

        self.kind = QComboBox()
        self.kind.addItem(parent.t("kind_app"), "app")
        self.kind.addItem(parent.t("kind_file"), "file")
        self.kind.addItem(parent.t("kind_url"), "url")
        self.kind.currentIndexChanged.connect(self.update_rows)

        self.app_combo = QComboBox()
        self.apps = scan_start_menu()
        if self.apps:
            for name, path in self.apps.items():
                self.app_combo.addItem(name, path)
        else:
            self.app_combo.addItem(parent.t("no_app"), "")
        self.app_combo.currentIndexChanged.connect(self.fill_name_from_app)

        self.file_edit = QLineEdit()
        file_btn = QPushButton(parent.t("choose"))
        file_btn.clicked.connect(self.pick_file)
        file_row = QWidget()
        fl = QHBoxLayout(file_row)
        fl.setContentsMargins(0, 0, 0, 0)
        fl.addWidget(self.file_edit)
        fl.addWidget(file_btn)
        self.file_row = file_row

        self.url_edit = QLineEdit()
        self.url_edit.setPlaceholderText("https://...")

        self.name_edit = QLineEdit()

        self.icon_edit = QLineEdit()
        icon_btn = QPushButton(parent.t("choose"))
        icon_btn.clicked.connect(self.pick_icon)
        icon_row = QWidget()
        il = QHBoxLayout(icon_row)
        il.setContentsMargins(0, 0, 0, 0)
        il.addWidget(self.icon_edit)
        il.addWidget(icon_btn)

        self.form.addRow(parent.t("kind"), self.kind)
        self.form.addRow(parent.t("app"), self.app_combo)
        self.form.addRow(parent.t("file"), file_row)
        self.form.addRow(parent.t("url"), self.url_edit)
        self.form.addRow(parent.t("name"), self.name_edit)
        self.form.addRow(parent.t("icon"), icon_row)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Save).setText(parent.t("save"))
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText(parent.t("cancel"))
        buttons.accepted.connect(self.check_and_accept)
        buttons.rejected.connect(self.reject)
        self.form.addRow(buttons)

        self.update_rows()
        self.fill_name_from_app()

    def set_row_visible(self, widget, visible):
        widget.setVisible(visible)
        label = self.form.labelForField(widget)
        if label:
            label.setVisible(visible)

    def update_rows(self):
        kind = self.kind.currentData()
        self.set_row_visible(self.app_combo, kind == "app")
        self.set_row_visible(self.file_row, kind == "file")
        self.set_row_visible(self.url_edit, kind == "url")

    def fill_name_from_app(self):
        if self.kind.currentData() == "app" and self.app_combo.currentText():
            self.name_edit.setText(self.app_combo.currentText())

    def pick_file(self):
        path, _ = QFileDialog.getOpenFileName(self, "", "", self.p.t("pick_app_file"))
        if path:
            self.file_edit.setText(path)
            if not self.name_edit.text().strip():
                self.name_edit.setText(Path(path).stem)

    def pick_icon(self):
        path, _ = QFileDialog.getOpenFileName(self, "", "", self.p.t("pick_image"))
        if path:
            self.icon_edit.setText(path)

    def target(self):
        kind = self.kind.currentData()
        if kind == "app":
            return self.app_combo.currentData() or ""
        if kind == "file":
            return self.file_edit.text().strip()
        url = self.url_edit.text().strip()
        if url and not url.startswith(("http://", "https://")):
            url = "https://" + url
        return url

    def check_and_accept(self):
        if not self.name_edit.text().strip() or not self.target():
            QMessageBox.warning(self, "", self.p.t("required"))
            return
        self.accept()

    def result_shortcut(self):
        return {
            "kind": self.kind.currentData(),
            "name": self.name_edit.text().strip(),
            "target": self.target(),
            "icon": self.icon_edit.text().strip(),
        }


class ReplyDialog(QDialog):
    def __init__(self, parent, mail):
        super().__init__(parent)
        self.setWindowTitle(parent.t("reply"))
        self.setMinimumWidth(460)
        lay = QVBoxLayout(self)
        who = QLabel(f"{parent.t('to')} : {mail['name']} <{mail['addr']}>")
        who.setObjectName("muted")
        subj = QLabel(f"{parent.t('subject')} : {mail['subject'] or mail['snippet'][:60]}")
        subj.setObjectName("muted")
        subj.setWordWrap(True)
        self.text = QTextEdit()
        self.text.setPlaceholderText(parent.t("your_msg"))
        self.text.setMinimumHeight(160)
        lay.addWidget(who)
        lay.addWidget(subj)
        lay.addWidget(self.text, 1)
        row = QHBoxLayout()
        row.addStretch()
        cancel = QPushButton(parent.t("cancel"))
        cancel.clicked.connect(self.reject)
        send = QPushButton(parent.t("send"))
        send.clicked.connect(self.check)
        row.addWidget(cancel)
        row.addWidget(send)
        lay.addLayout(row)

    def check(self):
        if self.text.toPlainText().strip():
            self.accept()

    def body(self):
        return self.text.toPlainText()


class SettingsDialog(QDialog):
    def __init__(self, parent, settings):
        super().__init__(parent)
        self.p = parent
        self.setWindowTitle(parent.t("settings"))
        self.setMinimumWidth(680)
        self.selected = settings["theme"]
        acc = parent.theme()["accent"]

        lay = QVBoxLayout(self)
        lay.addWidget(QLabel(parent.t("theme")))
        row = QHBoxLayout()
        self.tiles = []
        for key in THEMES:
            tile = ThemeTile(key, parent.t("theme_" + key), acc)
            tile.clicked.connect(self.pick_theme)
            tile.set_selected(key == self.selected)
            self.tiles.append(tile)
            row.addWidget(tile)
        lay.addLayout(row)

        form = QFormLayout()
        self.lang = QComboBox()
        self.lang.addItem("Français", "fr")
        self.lang.addItem("English", "en")
        self.lang.setCurrentIndex(max(0, self.lang.findData(settings["lang"])))

        self.browser = QComboBox()
        self.browser.addItem(parent.t("default_browser"), "")
        for name in BROWSERS:
            self.browser.addItem(name, name)
        self.browser.setCurrentIndex(max(0, self.browser.findData(settings.get("browser", ""))))

        self.autostart = QCheckBox(parent.t("autostart"))
        self.autostart.setChecked(settings.get("autostart", False))

        form.addRow(parent.t("language"), self.lang)
        form.addRow(parent.t("browser"), self.browser)
        form.addRow("", self.autostart)
        lay.addLayout(form)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Save).setText(parent.t("save"))
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText(parent.t("cancel"))
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)

    def pick_theme(self, key):
        self.selected = key
        for tile in self.tiles:
            tile.set_selected(tile.key == key)

    def values(self):
        return {
            "theme": self.selected,
            "lang": self.lang.currentData(),
            "browser": self.browser.currentData(),
            "autostart": self.autostart.isChecked(),
        }


# ---------------------------------------------------------------- Fenêtre principale
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.data = load_data()
        self.mails = []
        self.worker = None
        self.send_worker = None
        self._sp_base = None
        self._sp_key = None
        self.resize(1200, 760)
        self.setMinimumSize(980, 640)
        self.build()

        self.sp_worker = SpotifyWorker()
        self.sp_worker.info.connect(self.on_spotify)
        self.sp_worker.start()
        self.sp_timer = QTimer(self)
        self.sp_timer.timeout.connect(self.tick_progress)
        self.sp_timer.start(500)

        if TOKEN_FILE.exists():
            QTimer.singleShot(300, self.load_mails)

    # --- utilitaires
    def lang(self):
        return self.data["settings"]["lang"]

    def t(self, key):
        return T[self.lang()].get(key, key)

    def theme(self):
        return THEMES[self.data["settings"]["theme"]]

    def card(self, title):
        frame = QFrame()
        frame.setObjectName("card")
        lay = QVBoxLayout(frame)
        lay.setContentsMargins(16, 14, 16, 14)
        lay.setSpacing(8)
        lab = QLabel(title)
        lab.setObjectName("title")
        lay.addWidget(lab)
        return frame, lay

    def closeEvent(self, e):
        self.sp_worker.stop()
        super().closeEvent(e)

    # --- construction
    def build(self):
        th = self.theme()
        self.setStyleSheet(make_qss(th))
        self.setWindowTitle("MoonWalk")

        central = QWidget()
        outer = QVBoxLayout(central)
        outer.setContentsMargins(10, 10, 10, 10)
        board = QFrame()
        board.setObjectName("board")
        outer.addWidget(board)

        root = QHBoxLayout(board)
        root.setContentsMargins(14, 14, 14, 14)
        root.setSpacing(12)
        root.addWidget(self.build_sidebar())

        grid = QGridLayout()
        grid.setSpacing(12)
        grid.addWidget(self.card_tasks(), 0, 0, 1, 2)
        grid.addWidget(self.card_spotify(), 0, 2)
        grid.addWidget(self.card_notes(), 1, 0)
        grid.addWidget(self.card_mail(), 1, 1, 1, 2)
        grid.setColumnStretch(0, 3)
        grid.setColumnStretch(1, 3)
        grid.setColumnStretch(2, 2)
        grid.setRowStretch(0, 3)
        grid.setRowStretch(1, 2)
        root.addLayout(grid, 1)

        self.setCentralWidget(central)
        self.render_mails()

    def build_sidebar(self):
        th = self.theme()
        bar = QFrame()
        bar.setObjectName("sidebar")
        bar.setFixedWidth(84)
        lay = QVBoxLayout(bar)
        lay.setContentsMargins(12, 14, 12, 14)
        lay.setSpacing(10)

        add = QPushButton()
        add.setIcon(draw_icon("plus", th["text"]))
        add.setIconSize(QSize(22, 22))
        add.setFixedSize(56, 56)
        add.setToolTip(self.t("add_shortcut"))
        add.clicked.connect(self.add_shortcut)
        lay.addWidget(add, 0, Qt.AlignmentFlag.AlignHCenter)

        for i, s in enumerate(self.data["shortcuts"]):
            b = QToolButton()
            b.setFixedSize(60, 60)
            b.setToolTip(s["name"])
            icon = self.shortcut_icon(s)
            if icon:
                b.setIcon(icon)
                b.setIconSize(QSize(40, 40))
            else:
                b.setText(s["name"][:1].upper())
            b.clicked.connect(lambda _=False, sc=s: self.launch(sc))
            b.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
            b.customContextMenuRequested.connect(
                lambda pos, idx=i, btn=b: self.shortcut_menu(idx, btn, pos)
            )
            lay.addWidget(b, 0, Qt.AlignmentFlag.AlignHCenter)

        lay.addStretch()

        gear = QPushButton()
        gear.setIcon(draw_icon("gear", th["text"]))
        gear.setIconSize(QSize(22, 22))
        gear.setFixedSize(56, 56)
        gear.setToolTip(self.t("settings"))
        gear.clicked.connect(self.open_settings)
        lay.addWidget(gear, 0, Qt.AlignmentFlag.AlignHCenter)
        return bar

    def shortcut_icon(self, s):
        pm = None
        if s.get("icon") and os.path.exists(s["icon"]):
            pm = QPixmap(s["icon"])
        elif s["kind"] in ("app", "file") and os.path.exists(s["target"]):
            pm = QFileIconProvider().icon(QFileInfo(s["target"])).pixmap(64, 64)
        if pm is None or pm.isNull():
            return None
        return QIcon(rounded(pm, 40, 12))

    def shortcut_menu(self, idx, btn, pos):
        menu = QMenu(self)
        act = menu.addAction(self.t("remove"))
        if menu.exec(btn.mapToGlobal(pos)) is act:
            del self.data["shortcuts"][idx]
            save_data(self.data)
            self.build()

    # --- tâches
    def card_tasks(self):
        frame, lay = self.card(self.t("tasks"))
        row = QHBoxLayout()
        self.task_input = QLineEdit()
        self.task_input.setPlaceholderText(self.t("new_task"))
        self.task_input.returnPressed.connect(self.add_task)
        add_btn = QPushButton(self.t("add"))
        add_btn.clicked.connect(self.add_task)
        row.addWidget(self.task_input)
        row.addWidget(add_btn)
        lay.addLayout(row)

        self.task_list = QListWidget()
        for task in self.data["tasks"]:
            self.append_task_item(task)
        self.task_list.itemChanged.connect(self.sync_tasks)
        lay.addWidget(self.task_list, 1)

        del_btn = QPushButton(self.t("delete"))
        del_btn.clicked.connect(self.delete_task)
        lay.addWidget(del_btn, 0, Qt.AlignmentFlag.AlignRight)
        return frame

    def append_task_item(self, task):
        item = QListWidgetItem(task["text"])
        item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsEditable)
        item.setCheckState(Qt.CheckState.Checked if task["done"] else Qt.CheckState.Unchecked)
        self.task_list.addItem(item)

    def add_task(self):
        text = self.task_input.text().strip()
        if not text:
            return
        self.task_list.blockSignals(True)
        self.append_task_item({"text": text, "done": False})
        self.task_list.blockSignals(False)
        self.task_input.clear()
        self.sync_tasks()

    def delete_task(self):
        row = self.task_list.currentRow()
        if row >= 0:
            self.task_list.takeItem(row)
            self.sync_tasks()

    def sync_tasks(self, *_):
        tasks = []
        for i in range(self.task_list.count()):
            it = self.task_list.item(i)
            tasks.append({"text": it.text(), "done": it.checkState() == Qt.CheckState.Checked})
        self.data["tasks"] = tasks
        save_data(self.data)

    # --- notes
    def card_notes(self):
        frame, lay = self.card(self.t("notes"))
        self.notes = QTextEdit()
        self.notes.setPlainText(self.data["notes"])
        self.notes.textChanged.connect(self.save_notes)
        lay.addWidget(self.notes, 1)
        clear_btn = QPushButton(self.t("clear"))
        clear_btn.clicked.connect(self.notes.clear)
        lay.addWidget(clear_btn, 0, Qt.AlignmentFlag.AlignRight)
        return frame

    def save_notes(self):
        self.data["notes"] = self.notes.toPlainText()
        save_data(self.data)

    # --- Spotify
    def card_spotify(self):
        th = self.theme()
        self._sp_key = None
        frame, lay = self.card(self.t("spotify"))

        row = QHBoxLayout()
        row.setSpacing(12)
        self.sp_art = QLabel()
        self.sp_art.setFixedSize(96, 96)
        self.sp_art.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.sp_art.setStyleSheet(f"background: {th['input']}; border-radius: 14px;")
        self.sp_art.setText("♪")
        row.addWidget(self.sp_art)

        info = QVBoxLayout()
        info.setSpacing(4)
        self.sp_title = QLabel(self.t("sp_none"))
        self.sp_title.setObjectName("title")
        self.sp_title.setWordWrap(True)
        self.sp_artist = QLabel("")
        self.sp_artist.setObjectName("muted")
        self.sp_artist.setWordWrap(True)
        info.addWidget(self.sp_title)
        info.addWidget(self.sp_artist)
        info.addStretch()
        row.addLayout(info, 1)
        lay.addLayout(row)

        self.sp_bar = QProgressBar()
        self.sp_bar.setRange(0, 1000)
        self.sp_bar.setValue(0)
        self.sp_bar.setTextVisible(False)
        self.sp_bar.setFixedHeight(6)
        lay.addWidget(self.sp_bar)

        self.sp_time = QLabel("0:00 / 0:00")
        self.sp_time.setObjectName("muted")
        lay.addWidget(self.sp_time)

        btns = QHBoxLayout()
        btns.setSpacing(8)
        pause = QPushButton(self.t("pause"))
        pause.setIcon(draw_icon("pause", th["text"]))
        pause.clicked.connect(lambda: self.sp_cmd("toggle"))
        nxt = QPushButton(self.t("next"))
        nxt.setIcon(draw_icon("next", th["text"]))
        nxt.clicked.connect(lambda: self.sp_cmd("next"))
        btns.addWidget(pause)
        btns.addWidget(nxt)
        lay.addLayout(btns)

        opn = QPushButton(self.t("open_spotify"))
        opn.clicked.connect(open_spotify)
        lay.addWidget(opn)
        lay.addStretch()
        return frame

    def sp_cmd(self, action):
        if not spotify_running():
            open_spotify()
            return
        threading.Thread(target=lambda: asyncio.run(spotify_control(action)), daemon=True).start()

    def on_spotify(self, info):
        if not info:
            self._sp_base = None
            self._sp_key = None
            self.sp_title.setText(self.t("sp_none"))
            self.sp_artist.setText("")
            self.sp_bar.setValue(0)
            self.sp_time.setText("0:00 / 0:00")
            self.sp_art.clear()
            self.sp_art.setText("♪")
            return

        self._sp_base = (info["pos"], info["end"], time.time(), info["playing"])
        self.sp_title.setText(info["title"] or self.t("sp_none"))
        self.sp_artist.setText(info["artist"])

        key = info["title"] + "|" + info["artist"]
        if key != self._sp_key:
            self._sp_key = key
            pm = QPixmap()
            if info["art"] and pm.loadFromData(info["art"]) and not pm.isNull():
                self.sp_art.setText("")
                self.sp_art.setPixmap(rounded(pm, 96, 14))
            else:
                self.sp_art.clear()
                self.sp_art.setText("♪")

    def tick_progress(self):
        if not self._sp_base or not hasattr(self, "sp_bar"):
            return
        pos, end, t0, playing = self._sp_base
        cur = pos + (time.time() - t0 if playing else 0)
        if end > 0:
            cur = min(cur, end)
            self.sp_bar.setValue(int(cur / end * 1000))
        self.sp_time.setText(f"{mmss(cur)} / {mmss(end)}")

    # --- Gmail
    def card_mail(self):
        frame, lay = self.card(self.t("mail_title"))
        self.mail_status = QLabel("")
        self.mail_status.setObjectName("muted")
        lay.addWidget(self.mail_status)

        self.mail_list = QListWidget()
        self.mail_list.itemClicked.connect(self.open_reply)
        lay.addWidget(self.mail_list, 1)

        row = QHBoxLayout()
        row.addStretch()
        self.mail_btn = QPushButton(self.t("refresh") if TOKEN_FILE.exists() else self.t("connect"))
        self.mail_btn.clicked.connect(self.load_mails)
        row.addWidget(self.mail_btn)
        lay.addLayout(row)
        return frame

    def mail_widget(self, m, th):
        w = QWidget()
        w.setStyleSheet("background: transparent;")
        lay = QHBoxLayout(w)
        lay.setContentsMargins(10, 8, 12, 8)
        lay.setSpacing(8)

        col = QVBoxLayout()
        col.setSpacing(2)
        name = QLabel(m["name"])
        sub = QLabel(m["subject"] or m["snippet"] or "")
        for lab in (name, sub):
            lab.setMinimumWidth(0)
            lab.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)

        if m["unread"]:
            name.setStyleSheet(f"color: {th['text']}; font-weight: 700; background: transparent;")
            sub.setStyleSheet(f"color: {th['text']}; background: transparent;")
        else:
            name.setStyleSheet(f"color: {th['muted']}; background: transparent;")
            sub.setStyleSheet(f"color: {th['muted']}; background: transparent;")

        col.addWidget(name)
        col.addWidget(sub)
        lay.addLayout(col, 1)

        dot = QLabel("●" if m["unread"] else "")
        dot.setFixedWidth(14)
        dot.setAlignment(Qt.AlignmentFlag.AlignCenter)
        dot.setStyleSheet(f"color: {th['dot']}; font-size: 12px; background: transparent;")
        lay.addWidget(dot, 0, Qt.AlignmentFlag.AlignVCenter)
        return w

    def render_mails(self):
        if not hasattr(self, "mail_list"):
            return
        self.mail_list.clear()
        if not self.mails:
            self.mail_list.addItem(QListWidgetItem(self.t("no_mail")))
            return
        th = self.theme()
        for i, m in enumerate(self.mails):
            item = QListWidgetItem()
            item.setData(Qt.ItemDataRole.UserRole, i)
            w = self.mail_widget(m, th)
            item.setSizeHint(w.sizeHint())
            self.mail_list.addItem(item)
            self.mail_list.setItemWidget(item, w)

    def load_mails(self):
        if self.worker and self.worker.isRunning():
            return
        self.mail_status.setText(self.t("loading"))
        self.worker = GmailWorker()
        self.worker.done.connect(self.on_mails)
        self.worker.error.connect(self.on_mail_error)
        self.worker.start()

    def on_mails(self, mails):
        self.mails = mails
        self.mail_status.setText("")
        self.mail_btn.setText(self.t("refresh"))
        self.render_mails()

    def on_mail_error(self, msg):
        self.mail_status.setText(self.t("gmail_error") + msg)
        if "introuvable" in msg or "not found" in msg:
            self.mail_status.setText(self.t("missing_creds"))

    def open_reply(self, item):
        idx = item.data(Qt.ItemDataRole.UserRole)
        if idx is None:
            return
        mail = self.mails[idx]
        dlg = ReplyDialog(self, mail)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.mail_status.setText(self.t("sending"))
            self.send_worker = SendWorker(mail, dlg.body())
            self.send_worker.done.connect(lambda: self.mail_status.setText(self.t("sent")))
            self.send_worker.error.connect(lambda m: self.mail_status.setText(self.t("gmail_error") + m))
            self.send_worker.start()

    # --- raccourcis
    def add_shortcut(self):
        dlg = ShortcutDialog(self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.data["shortcuts"].append(dlg.result_shortcut())
            save_data(self.data)
            self.build()

    def launch(self, s):
        try:
            if s["kind"] == "url":
                exe = find_browser(self.data["settings"].get("browser", ""))
                if exe:
                    subprocess.Popen([exe, s["target"]])
                else:
                    webbrowser.open(s["target"])
            else:
                os.startfile(s["target"])
        except OSError as e:
            QMessageBox.warning(self, "", str(e))

    # --- paramètres
    def open_settings(self):
        dlg = SettingsDialog(self, self.data["settings"])
        if dlg.exec() == QDialog.DialogCode.Accepted:
            new = dlg.values()
            self.data["settings"].update(new)
            save_data(self.data)
            try:
                set_autostart(new["autostart"])
            except OSError as e:
                QMessageBox.warning(self, "", str(e))
            self.build()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    base = Path(getattr(sys, "_MEIPASS", APP_DIR))
    app.setWindowIcon(QIcon(str(base / "icon.ico")))
    families = load_fonts()
    font = app.font()
    if families:
        font.setFamily(families[0])
    font.setPointSize(10)
    app.setFont(font)
    win = MainWindow()
    win.show()
    sys.exit(app.exec())