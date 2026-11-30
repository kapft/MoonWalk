import sys
import os
import json
import time
import re
import base64
import asyncio
import threading
import subprocess
import webbrowser
import winreg
import shutil
import email.utils
import random
import urllib.parse
import urllib.request
import datetime as dt
from email.message import EmailMessage
from pathlib import Path

from PySide6.QtCore import (
    Qt, QThread, Signal, QTimer, QSize, QRectF, QPointF, QFileInfo,
    QPropertyAnimation, QEasingCurve, Property,
)
from PySide6.QtGui import (
    QIcon, QPixmap, QImage, QPainter, QPainterPath, QColor, QPen, QFont,
    QFontDatabase, QTextDocument, QPdfWriter, QPalette,
)
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QGridLayout,
    QFrame, QLabel, QPushButton, QLineEdit, QListWidget, QListWidgetItem,
    QTextEdit, QDialog, QDialogButtonBox, QFormLayout, QComboBox, QCheckBox,
    QFileDialog, QMessageBox, QMenu, QFileIconProvider, QInputDialog, QCalendarWidget,
    QScrollArea, QStackedWidget, QGraphicsOpacityEffect, QGraphicsScene,
    QGraphicsPixmapItem, QGraphicsBlurEffect, QProgressBar, QTimeEdit, QSizePolicy,
    QColorDialog,
)

from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build as gbuild


# ---------------------------------------------------------------- Chemins
APP_DIR = Path(__file__).resolve().parent
DATA_DIR = Path(os.environ.get("APPDATA", str(Path.home()))) / "MonEspace"
DATA_DIR.mkdir(parents=True, exist_ok=True)
DOCS_DIR = DATA_DIR / "documents"
DOCS_DIR.mkdir(parents=True, exist_ok=True)
DATA_FILE = DATA_DIR / "data.json"
TOKEN_FILE = DATA_DIR / "token.json"
CREDS_FILE = APP_DIR / "credentials.json"
FONTS_DIR = APP_DIR / "fonts"
ICON_FILE = Path(getattr(sys, "_MEIPASS", APP_DIR)) / "icon.ico"
VERSION = "v1.0.2"

GMAIL_SCOPES = [
    "https://www.googleapis.com/auth/gmail.modify",
    "https://www.googleapis.com/auth/gmail.send",
]
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
RUN_NAME = "MoonWalk"
BLUE = "#3b82f6"
DEFAULT_TASK_COLOR = "#4d9fff"
DOC_COLORS = {"docx": "#2f6bff", "pptx": "#ff7a1a", "pdf": "#ff3b3b"}


# ---------------------------------------------------------------- Thèmes (sombres)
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


# ---------------------------------------------------------------- Traductions
T = {
    "fr": {
        "nav_dashboard": "Tableau de bord", "nav_calendar": "Calendrier", "nav_tasks": "Mes tâches",
        "nav_stats": "Statistiques", "nav_docs": "Documents", "nav_spotify": "Spotify",
        "integrations": "INTÉGRATIONS", "brave": "Brave", "add_app": "Ajouter une app",
        "settings": "Paramètres", "create": "Créer", "hi": "Bonjour",
        "overall": "Vue d'ensemble", "tasks_done": "tâches faites", "projects_stopped": "projets arrêtés",
        "projects": "Projets", "in_progress": "En cours", "completed": "Terminés", "stopped": "Arrêtés",
        "weekly": "Progression de la semaine", "month": "Progression du mois",
        "vs_last": "par rapport au mois dernier", "goals": "Objectifs du mois",
        "add": "Ajouter", "delete": "Supprimer", "edit": "Modifier", "pin": "Épingler", "unpin": "Détacher",
        "tasks_in_process": "Tâches en cours", "open_archive": "Voir tout", "add_task": "Ajouter une tâche",
        "task_text": "Tâche", "date": "Date", "color": "Couleur",
        "last_projects": "Projets récents", "new_project": "Nouveau projet", "enlarge": "Agrandir",
        "add_ptask": "Ajouter une tâche", "close": "Fermer", "no_ptask": "Aucune tâche dans ce projet",
        "mails": "Mails · 7 derniers jours", "connect": "Connecter Gmail", "refresh": "Actualiser",
        "reply": "Répondre", "send": "Envoyer", "cancel": "Annuler", "save": "Enregistrer",
        "no_mail": "Aucun mail", "loading": "Chargement…", "sending": "Envoi en cours…",
        "sent": "Message envoyé", "gmail_error": "Erreur Gmail : ",
        "missing_creds": "credentials.json introuvable dans le dossier de l'application.",
        "notes": "Notes rapides", "clear": "Effacer", "new_task": "Nouvelle tâche…",
        "all": "Toutes", "active": "En cours", "done_filter": "Terminées",
        "add_event": "Ajouter un événement", "event_title": "Titre", "event_time": "Heure",
        "no_event": "Aucun événement ce jour-là", "documents": "Documents",
        "add_doc": "Importer", "create_doc": "Créer", "remove": "Retirer", "no_doc": "Aucun document",
        "doc_name": "Nom du document", "doc_desc": "Description", "doc_type": "Type",
        "doc_word": "Word (.docx)", "doc_ppt": "PowerPoint (.pptx)", "doc_pdf": "PDF (.pdf)",
        "doc_content": "Contenu (pour PowerPoint, sépare les diapos par une ligne ---)",
        "doc_save": "Enregistrer le document", "doc_import_filter": "Documents (*.pdf *.docx *.pptx)",
        "doc_no_name": "Donne un nom au document.",
        "doc_lib": "Installe les bibliothèques :\npy -3.12 -m pip install python-docx python-pptx",
        "doc_error": "Impossible d'ouvrir ou d'enregistrer ce document : ",
        "doc_open_fail": "Impossible d'ouvrir ce fichier. Vérifie qu'un programme est associé à ce type.",
        "doc_delete_q": "Supprimer définitivement ce document de MoonWalk ?",
        "doc_imported": "Importé le ", "open": "Ouvrir",
        "clock_title": "Heure du PC", "theme": "Thème", "language": "Langue",
        "browser": "Navigateur pour les sites", "default_browser": "Par défaut",
        "autostart": "Lancer au démarrage de Windows", "name": "Ton prénom",
        "change_color": "Changer la couleur", "pick_color": "Choisir une couleur",
        "delete_forever": "Supprimer définitivement",
        "task_delete_q": "Supprimer définitivement cette tâche ?",
        "now_playing": "En cours de lecture", "nothing_playing": "Aucune lecture",
        "pause": "Pause", "next": "Suivant", "open_spotify": "Ouvrir Spotify",
        "spotify_liked": "Mes titres Spotify", "spotify_paste": "Colle un lien de titre Spotify puis Entrée",
        "spotify_empty": "Aucun titre enregistré. Colle un lien ci-dessus.", "spotify_search": "Rechercher…",
        "spotify_bad_link": "Lien Spotify invalide. Utilise un lien de titre (open.spotify.com/track/…).",
        "spotify_fetch_fail": "Impossible de récupérer ce titre : ", "spotify_remove": "Retirer",
        "days": ["Lun", "Mar", "Mer", "Jeu", "Ven", "Sam", "Dim"],
        "kind": "Type", "kind_app": "Application installée", "kind_file": "Fichier (.exe, .lnk…)",
        "kind_url": "Site web", "app": "Application", "file": "Fichier", "url": "Adresse (URL)",
        "name_field": "Nom", "icon": "Icône (optionnelle)", "choose": "Choisir…",
        "required": "Remplis le nom et la cible.", "no_app": "Aucune application trouvée",
        "remove_shortcut": "Supprimer le raccourci", "pick_app_file": "Applications (*.exe *.lnk);;Tous (*.*)",
        "pick_image": "Images (*.png *.jpg *.jpeg *.ico *.bmp)",
        "set_status": "Changer le statut", "theme_obsidian": "Obsidian", "theme_graphite": "Graphite",
        "theme_midnight": "Midnight", "to": "À", "subject": "Objet", "your_msg": "Écris ta réponse…",
        "reply_title": "Répondre", "task_pinned": "Épinglée", "no_task": "Aucune tâche",
        "tasks_done_proj": "tâches terminées",
    },
    "en": {
        "nav_dashboard": "Dashboard", "nav_calendar": "Calendar", "nav_tasks": "My tasks",
        "nav_stats": "Statistics", "nav_docs": "Documents", "nav_spotify": "Spotify",
        "integrations": "INTEGRATIONS", "brave": "Brave", "add_app": "Add new app",
        "settings": "Settings", "create": "Create", "hi": "Hi",
        "overall": "Overall information", "tasks_done": "tasks done", "projects_stopped": "projects stopped",
        "projects": "Projects", "in_progress": "In progress", "completed": "Completed", "stopped": "Stopped",
        "weekly": "Weekly progress", "month": "Month progress",
        "vs_last": "compared to last month", "goals": "Month goals",
        "add": "Add", "delete": "Delete", "edit": "Edit", "pin": "Pin", "unpin": "Unpin",
        "tasks_in_process": "Tasks in process", "open_archive": "Open all", "add_task": "Add task",
        "task_text": "Task", "date": "Date", "color": "Color",
        "last_projects": "Last projects", "new_project": "New project", "enlarge": "Expand",
        "add_ptask": "Add a task", "close": "Close", "no_ptask": "No task in this project",
        "mails": "Mails · last 7 days", "connect": "Connect Gmail", "refresh": "Refresh",
        "reply": "Reply", "send": "Send", "cancel": "Cancel", "save": "Save",
        "no_mail": "No emails", "loading": "Loading…", "sending": "Sending…",
        "sent": "Message sent", "gmail_error": "Gmail error: ",
        "missing_creds": "credentials.json not found in the app folder.",
        "notes": "Quick notes", "clear": "Clear", "new_task": "New task…",
        "all": "All", "active": "Active", "done_filter": "Done",
        "add_event": "Add event", "event_title": "Title", "event_time": "Time",
        "no_event": "No events this day", "documents": "Documents",
        "add_doc": "Import", "create_doc": "Create", "remove": "Remove", "no_doc": "No documents",
        "doc_name": "Document name", "doc_desc": "Description", "doc_type": "Type",
        "doc_word": "Word (.docx)", "doc_ppt": "PowerPoint (.pptx)", "doc_pdf": "PDF (.pdf)",
        "doc_content": "Content (for PowerPoint, separate slides with a --- line)",
        "doc_save": "Save document", "doc_import_filter": "Documents (*.pdf *.docx *.pptx)",
        "doc_no_name": "Give the document a name.",
        "doc_lib": "Install the libraries:\npy -3.12 -m pip install python-docx python-pptx",
        "doc_error": "Could not open or save this document: ",
        "doc_open_fail": "Could not open this file. Make sure a program is associated with this type.",
        "doc_delete_q": "Delete this document from MoonWalk permanently?",
        "doc_imported": "Imported on ", "open": "Open",
        "clock_title": "PC time", "theme": "Theme", "language": "Language",
        "browser": "Browser for websites", "default_browser": "Default",
        "autostart": "Start with Windows", "name": "Your first name",
        "change_color": "Change color", "pick_color": "Pick a color",
        "delete_forever": "Delete permanently",
        "task_delete_q": "Delete this task permanently?",
        "now_playing": "Now playing", "nothing_playing": "Nothing playing",
        "pause": "Pause", "next": "Next", "open_spotify": "Open Spotify",
        "spotify_liked": "My Spotify tracks", "spotify_paste": "Paste a Spotify track link, then Enter",
        "spotify_empty": "No tracks saved. Paste a link above.", "spotify_search": "Search…",
        "spotify_bad_link": "Invalid Spotify link. Use a track link (open.spotify.com/track/…).",
        "spotify_fetch_fail": "Could not fetch this track: ", "spotify_remove": "Remove",
        "days": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],
        "kind": "Type", "kind_app": "Installed application", "kind_file": "File (.exe, .lnk…)",
        "kind_url": "Website", "app": "Application", "file": "File", "url": "Address (URL)",
        "name_field": "Name", "icon": "Icon (optional)", "choose": "Choose…",
        "required": "Please fill in the name and the target.", "no_app": "No application found",
        "remove_shortcut": "Remove shortcut", "pick_app_file": "Applications (*.exe *.lnk);;All (*.*)",
        "pick_image": "Images (*.png *.jpg *.jpeg *.ico *.bmp)",
        "set_status": "Change status", "theme_obsidian": "Obsidian", "theme_graphite": "Graphite",
        "theme_midnight": "Midnight", "to": "To", "subject": "Subject", "your_msg": "Write your reply…",
        "reply_title": "Reply", "task_pinned": "Pinned", "no_task": "No task",
        "tasks_done_proj": "tasks done",
    },
}


# ---------------------------------------------------------------- Données
DEFAULT_DATA = {
    "settings": {"theme": "obsidian", "lang": "fr", "autostart": False, "browser": "", "name": ""},
    "tasks": [],     # {id, text, done, pinned, created, done_at, color}
    "goals": [],     # {id, text, done}
    "projects": [],  # {id, name, status, progress, tasks: [{id, text, done, done_at}]}
    "events": [],    # {id, date, time, title}
    "documents": [], # {id, name, desc, kind: docx|pptx|pdf, path}
    "sp_tracks": [], # {id, name, art_url}
    "notes": "",
    "shortcuts": [],
}


def new_id():
    return int(time.time() * 1000) + random.randint(0, 999)


def today_iso():
    return dt.date.today().isoformat()


def parse_date(s):
    try:
        return dt.date.fromisoformat(s)
    except (TypeError, ValueError):
        return None


def fmt_date(s):
    d = parse_date(s)
    return d.strftime("%d/%m/%Y") if d else ""


def find_by_id(items, iid):
    for it in items:
        if it.get("id") == iid:
            return it
    return None


def normalize_data(data):
    """Corrige les anciennes sauvegardes : identifiants manquants, thèmes inconnus, champs absents."""
    if data["settings"].get("theme") not in THEMES:
        data["settings"]["theme"] = "obsidian"
    if data["settings"].get("lang") not in ("fr", "en"):
        data["settings"]["lang"] = "fr"
    for key in ["tasks", "goals", "projects", "events", "documents", "sp_tracks", "shortcuts"]:
        fixed = []
        for i, it in enumerate(data.get(key, [])):
            if not isinstance(it, dict):
                continue
            if "id" not in it:
                it["id"] = new_id() + i
            fixed.append(it)
        data[key] = fixed
    for t in data["tasks"]:
        t.setdefault("text", "")
        t.setdefault("done", False)
        t.setdefault("pinned", False)
        t.setdefault("created", today_iso())
        t.setdefault("done_at", None)
        t.setdefault("color", "")
    for p in data["projects"]:
        p.setdefault("status", "in_progress")
        p.setdefault("progress", 0)
        p["tasks"] = [x for x in p.get("tasks", []) if isinstance(x, dict)]
        for i, x in enumerate(p["tasks"]):
            if "id" not in x:
                x["id"] = new_id() + i
            x.setdefault("text", "")
            x.setdefault("done", False)
            x.setdefault("done_at", None)
    for d in data["documents"]:
        d.setdefault("name", "Document")
        d.setdefault("desc", "")
        d.setdefault("kind", Path(d.get("path", "")).suffix.lstrip(".").lower() or "pdf")
        d.setdefault("path", "")
    return data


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
    return normalize_data(data)


def save_data(data):
    DATA_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def project_progress(p):
    tasks = p.get("tasks", [])
    if tasks:
        return round(sum(1 for t in tasks if t["done"]) / len(tasks) * 100)
    return p.get("progress", 0)


def week_counts(items):
    """Compte les éléments terminés par jour de la semaine en cours (lundi à dimanche)."""
    today = dt.date.today()
    monday = today - dt.timedelta(days=today.weekday())
    week = [0] * 7
    for it in items:
        d = parse_date(it.get("done_at"))
        if d and monday <= d <= monday + dt.timedelta(days=6):
            week[d.weekday()] += 1
    return week


def clear_layout(lay):
    while lay.count():
        it = lay.takeAt(0)
        if it.widget():
            it.widget().deleteLater()
        elif it.layout():
            clear_layout(it.layout())


# ---------------------------------------------------------------- Dessin
def draw_icon(kind, color, size=20):
    pm = QPixmap(size, size)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    c = QColor(color)
    s = size
    p.setPen(QPen(c, max(1.6, s / 10), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    p.setBrush(Qt.BrushStyle.NoBrush)
    if kind == "grid":
        for x, y in [(0.18, 0.18), (0.55, 0.18), (0.18, 0.55), (0.55, 0.55)]:
            p.drawRoundedRect(QRectF(s * x, s * y, s * 0.27, s * 0.27), 2, 2)
    elif kind == "cal":
        p.drawRoundedRect(QRectF(s * 0.18, s * 0.22, s * 0.64, s * 0.6), 3, 3)
        p.drawLine(QPointF(s * 0.18, s * 0.42), QPointF(s * 0.82, s * 0.42))
        p.drawLine(QPointF(s * 0.35, s * 0.14), QPointF(s * 0.35, s * 0.28))
        p.drawLine(QPointF(s * 0.65, s * 0.14), QPointF(s * 0.65, s * 0.28))
    elif kind == "check":
        path = QPainterPath()
        path.moveTo(s * 0.2, s * 0.5)
        path.lineTo(s * 0.42, s * 0.72)
        path.lineTo(s * 0.8, s * 0.28)
        p.drawPath(path)
    elif kind == "bars":
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(c)
        for x, h in [(0.2, 0.4), (0.45, 0.6), (0.7, 0.85)]:
            p.drawRoundedRect(QRectF(s * x, s * (0.9 - h), s * 0.16, s * h), 2, 2)
    elif kind == "doc":
        p.drawRoundedRect(QRectF(s * 0.25, s * 0.15, s * 0.5, s * 0.7), 3, 3)
        for y in (0.36, 0.5, 0.64):
            p.drawLine(QPointF(s * 0.35, s * y), QPointF(s * 0.65, s * y))
    elif kind == "music":
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(c)
        p.drawEllipse(QRectF(s * 0.18, s * 0.6, s * 0.28, s * 0.22))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(c, max(1.6, s / 10), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawLine(QPointF(s * 0.44, s * 0.7), QPointF(s * 0.44, s * 0.2))
        p.drawLine(QPointF(s * 0.44, s * 0.2), QPointF(s * 0.78, s * 0.3))
    elif kind == "globe":
        p.drawEllipse(QRectF(s * 0.15, s * 0.15, s * 0.7, s * 0.7))
        p.drawEllipse(QRectF(s * 0.35, s * 0.15, s * 0.3, s * 0.7))
        p.drawLine(QPointF(s * 0.15, s * 0.5), QPointF(s * 0.85, s * 0.5))
    elif kind == "gear":
        p.drawEllipse(QRectF(s * 0.2, s * 0.2, s * 0.6, s * 0.6))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(c)
        p.drawEllipse(QRectF(s * 0.42, s * 0.42, s * 0.16, s * 0.16))
    elif kind == "plus":
        p.drawLine(QPointF(s * 0.5, s * 0.2), QPointF(s * 0.5, s * 0.8))
        p.drawLine(QPointF(s * 0.2, s * 0.5), QPointF(s * 0.8, s * 0.5))
    elif kind == "pause":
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


def blur_pixmap(src, radius=16):
    w, h = src.width(), src.height()
    scene = QGraphicsScene()
    item = QGraphicsPixmapItem(src)
    blur = QGraphicsBlurEffect()
    blur.setBlurRadius(radius)
    item.setGraphicsEffect(blur)
    scene.addItem(item)
    out = QImage(w, h, QImage.Format.Format_ARGB32)
    out.fill(Qt.GlobalColor.transparent)
    p = QPainter(out)
    scene.render(p, QRectF(0, 0, w, h), QRectF(0, 0, w, h))
    p.end()
    return QPixmap.fromImage(out)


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


def bright(hex_color):
    """Rend la couleur un peu plus lumineuse pour l'effet néon."""
    return QColor(hex_color).lighter(115).name()


class Ring(QWidget):
    """Anneau de progression animé avec pourcentage au centre."""

    def __init__(self, th, size=130, width=10):
        super().__init__()
        self._v = 0.0
        self._w = width
        self.th = th
        self.setFixedSize(size, size)

    def getv(self):
        return self._v

    def setv(self, v):
        self._v = float(v)
        self.update()

    value = Property(float, getv, setv)

    def animate(self, target):
        self._anim = QPropertyAnimation(self, b"value", self)
        self._anim.setDuration(900)
        self._anim.setStartValue(self._v)
        self._anim.setEndValue(float(target))
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.start()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        m = self._w / 2 + 2
        rect = QRectF(m, m, self.width() - 2 * m, self.height() - 2 * m)
        p.setPen(QPen(QColor(self.th["track"]), self._w, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(rect)
        p.setPen(QPen(QColor(self.th["text"]), self._w, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawArc(rect, 90 * 16, -int(self._v * 3.6 * 16))
        p.setPen(QColor(self.th["text"]))
        f = QFont(p.font())
        f.setPointSize(max(9, int(self.width() / 6)))
        f.setBold(True)
        p.setFont(f)
        p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, f"{int(round(self._v))}%")
        p.end()


class WeeklyChart(QWidget):
    """Courbe hebdomadaire animée (se dessine de gauche à droite)."""

    def __init__(self, th, labels, height=190):
        super().__init__()
        self.th = th
        self.labels = labels
        self.vals = [0] * 7
        self._prog = 1.0
        self.setMinimumHeight(height)

    def getp(self):
        return self._prog

    def setp(self, v):
        self._prog = float(v)
        self.update()

    prog = Property(float, getp, setp)

    def set_values(self, vals):
        self.vals = vals
        self._prog = 0.0
        self._anim = QPropertyAnimation(self, b"prog", self)
        self._anim.setDuration(900)
        self._anim.setStartValue(0.0)
        self._anim.setEndValue(1.0)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.start()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        pad, top, bottom = 24, 20, h - 30
        mx = max(max(self.vals), 1)
        xs = [pad + i * (w - 2 * pad) / 6 for i in range(7)]
        ys = [bottom - (v / mx) * (bottom - top) for v in self.vals]
        p.setPen(QPen(QColor(self.th["border"]), 1))
        for k in range(4):
            y = top + k * (bottom - top) / 3
            p.drawLine(QPointF(pad, y), QPointF(w - pad, y))
        path = QPainterPath()
        path.moveTo(xs[0], ys[0])
        for x, y in zip(xs[1:], ys[1:]):
            path.lineTo(x, y)
        p.save()
        p.setClipRect(QRectF(0, 0, w * self._prog, h))
        p.setPen(QPen(QColor(self.th["text"]), 2.5))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(path)
        p.restore()
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(self.th["text"]))
        for x, y in zip(xs, ys):
            if self._prog >= (x / w):
                p.drawEllipse(QPointF(x, y), 4, 4)
        p.setPen(QColor(self.th["muted"]))
        for i, x in enumerate(xs):
            p.drawText(QRectF(x - 20, bottom + 6, 40, 20), Qt.AlignmentFlag.AlignCenter, self.labels[i])
        p.end()


class ThemePreview(QWidget):
    def __init__(self, th):
        super().__init__()
        self.th = th
        self.setFixedHeight(80)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        th = self.th
        p.setBrush(QColor(th["bg"]))
        p.setPen(QPen(QColor(th["border"]), 1))
        p.drawRoundedRect(QRectF(1, 1, w - 2, h - 2), 12, 12)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(th["card"]))
        p.drawRoundedRect(QRectF(8, 8, w * 0.5 - 12, h * 0.5 - 12), 6, 6)
        p.drawRoundedRect(QRectF(w * 0.5, 8, w * 0.5 - 16, h * 0.3), 6, 6)
        p.drawRoundedRect(QRectF(8, h * 0.6, w * 0.4 - 12, h * 0.32), 6, 6)
        p.drawRoundedRect(QRectF(w * 0.4 + 4, h * 0.6, w * 0.6 - 20, h * 0.32), 6, 6)
        p.setBrush(QColor(th["accent"]))
        p.drawRoundedRect(QRectF(w * 0.58, h * 0.4, w * 0.22, 6), 3, 3)
        p.end()


class ThemeTile(QFrame):
    clicked = Signal(str)

    def __init__(self, key, label, th_all):
        super().__init__()
        self.key = key
        self.selected = False
        self.setFixedSize(160, 136)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(8, 8, 8, 8)
        lay.setSpacing(6)
        lay.addWidget(ThemePreview(th_all[key]))
        name = QLabel(label)
        name.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(name)
        self.apply_style()

    def set_selected(self, sel):
        self.selected = sel
        self.apply_style()

    def apply_style(self):
        border = "#ffffff" if self.selected else "transparent"
        self.setStyleSheet(
            f"ThemeTile {{ border: 2px solid {border}; border-radius: 16px; background: transparent; }}"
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


def play_track(track_id):
    try:
        os.startfile(f"spotify:track:{track_id}")
    except OSError:
        webbrowser.open(f"https://open.spotify.com/track/{track_id}")


def parse_track_id(text):
    m = re.search(r"track[/:]([A-Za-z0-9]{22})", text)
    if m:
        return m.group(1)
    t = text.strip()
    if re.fullmatch(r"[A-Za-z0-9]{22}", t):
        return t
    return None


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
    if getattr(sys, "frozen", False):
        cmd = f'"{sys.executable}"'
    else:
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


# ---------------------------------------------------------------- Documents (écriture)
def write_doc(kind, path, text):
    if kind == "docx":
        from docx import Document
        d = Document()
        for line in text.splitlines():
            d.add_paragraph(line)
        d.save(path)
    elif kind == "pptx":
        from pptx import Presentation
        prs = Presentation()
        blocks = [b.strip("\n") for b in re.split(r"\n-{3,}\n", text) if b.strip()]
        for block in blocks or [""]:
            lines = block.splitlines()
            slide = prs.slides.add_slide(prs.slide_layouts[1])
            slide.shapes.title.text = lines[0] if lines else ""
            slide.placeholders[1].text_frame.text = "\n".join(lines[1:])
        prs.save(path)
    else:  # pdf
        doc = QTextDocument()
        doc.setPlainText(text)
        writer = QPdfWriter(str(path))
        doc.print_(writer)


# ---------------------------------------------------------------- Spotify : lecture en cours (Windows SMTC)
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
    playing = s.get_playback_info().playback_status == 4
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


class NowPlayingWorker(QThread):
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


# ---------------------------------------------------------------- Spotify : titres ajoutés par lien
class TrackWorker(QThread):
    done = Signal(dict)
    error = Signal(str)

    def __init__(self, tid):
        super().__init__()
        self.tid = tid

    def run(self):
        try:
            url = f"https://open.spotify.com/track/{self.tid}"
            api = "https://open.spotify.com/oembed?url=" + urllib.parse.quote(url, safe="")
            req = urllib.request.Request(api, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=15) as r:
                js = json.loads(r.read().decode("utf-8"))
            self.done.emit({
                "id": self.tid,
                "name": js.get("title") or self.tid,
                "art_url": js.get("thumbnail_url", ""),
            })
        except Exception as e:
            self.error.emit(str(e))


class ArtWorker(QThread):
    done = Signal(dict)

    def __init__(self, urls):
        super().__init__()
        self.urls = urls

    def run(self):
        out = {}
        for tid, url in self.urls.items():
            try:
                with urllib.request.urlopen(url, timeout=8) as r:
                    out[tid] = r.read()
            except Exception:
                pass
        self.done.emit(out)


# ---------------------------------------------------------------- Gmail
def get_gmail_service():
    creds = None
    if TOKEN_FILE.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_FILE), GMAIL_SCOPES)
        if not creds.has_scopes(GMAIL_SCOPES):
            creds = None
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not CREDS_FILE.exists():
                raise FileNotFoundError(f"{CREDS_FILE} introuvable")
            flow = InstalledAppFlow.from_client_secrets_file(str(CREDS_FILE), GMAIL_SCOPES)
            creds = flow.run_local_server(port=0)
        TOKEN_FILE.write_text(creds.to_json(), encoding="utf-8")
    return gbuild("gmail", "v1", credentials=creds, cache_discovery=False)


class GmailWorker(QThread):
    done = Signal(list)
    error = Signal(str)

    def run(self):
        try:
            svc = get_gmail_service()
            resp = svc.users().messages().list(userId="me", q="newer_than:7d", maxResults=25).execute()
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
            svc.users().messages().send(userId="me", body={"raw": raw, "threadId": self.mail["thread"]}).execute()
            self.done.emit()
        except Exception as e:
            self.error.emit(str(e))


# ---------------------------------------------------------------- Dialogues
class ShortcutDialog(QDialog):
    def __init__(self, win):
        super().__init__(win)
        self.win = win
        self.setWindowTitle(win.t("add_app"))
        self.setMinimumWidth(460)
        self.form = QFormLayout(self)

        self.kind = QComboBox()
        self.kind.addItem(win.t("kind_app"), "app")
        self.kind.addItem(win.t("kind_file"), "file")
        self.kind.addItem(win.t("kind_url"), "url")
        self.kind.currentIndexChanged.connect(self.update_rows)

        self.app_combo = QComboBox()
        self.apps = scan_start_menu()
        if self.apps:
            for name, path in self.apps.items():
                self.app_combo.addItem(name, path)
        else:
            self.app_combo.addItem(win.t("no_app"), "")
        self.app_combo.currentIndexChanged.connect(self.fill_name_from_app)

        self.file_edit = QLineEdit()
        file_btn = QPushButton(win.t("choose"))
        file_btn.clicked.connect(self.pick_file)
        self.file_row = QWidget()
        fl = QHBoxLayout(self.file_row)
        fl.setContentsMargins(0, 0, 0, 0)
        fl.addWidget(self.file_edit)
        fl.addWidget(file_btn)

        self.url_edit = QLineEdit()
        self.url_edit.setPlaceholderText("https://...")
        self.name_edit = QLineEdit()

        self.icon_edit = QLineEdit()
        icon_btn = QPushButton(win.t("choose"))
        icon_btn.clicked.connect(self.pick_icon)
        icon_row = QWidget()
        il = QHBoxLayout(icon_row)
        il.setContentsMargins(0, 0, 0, 0)
        il.addWidget(self.icon_edit)
        il.addWidget(icon_btn)

        self.form.addRow(win.t("kind"), self.kind)
        self.form.addRow(win.t("app"), self.app_combo)
        self.form.addRow(win.t("file"), self.file_row)
        self.form.addRow(win.t("url"), self.url_edit)
        self.form.addRow(win.t("name_field"), self.name_edit)
        self.form.addRow(win.t("icon"), icon_row)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Save).setText(win.t("save"))
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText(win.t("cancel"))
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
        path, _ = QFileDialog.getOpenFileName(self, "", "", self.win.t("pick_app_file"))
        if path:
            self.file_edit.setText(path)
            if not self.name_edit.text().strip():
                self.name_edit.setText(Path(path).stem)

    def pick_icon(self):
        path, _ = QFileDialog.getOpenFileName(self, "", "", self.win.t("pick_image"))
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
            QMessageBox.warning(self, "", self.win.t("required"))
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
    def __init__(self, win, mail):
        super().__init__(win)
        self.setWindowTitle(win.t("reply_title"))
        self.setMinimumWidth(460)
        lay = QVBoxLayout(self)
        who = QLabel(f"{win.t('to')} : {mail['name']} <{mail['addr']}>")
        who.setObjectName("muted")
        subj = QLabel(f"{win.t('subject')} : {mail['subject'] or mail['snippet'][:60]}")
        subj.setObjectName("muted")
        subj.setWordWrap(True)
        self.text = QTextEdit()
        self.text.setPlaceholderText(win.t("your_msg"))
        self.text.setMinimumHeight(160)
        lay.addWidget(who)
        lay.addWidget(subj)
        lay.addWidget(self.text, 1)
        row = QHBoxLayout()
        row.addStretch()
        cancel = QPushButton(win.t("cancel"))
        cancel.clicked.connect(self.reject)
        send = QPushButton(win.t("send"))
        send.setObjectName("accent")
        send.clicked.connect(self.check)
        row.addWidget(cancel)
        row.addWidget(send)
        lay.addLayout(row)

    def check(self):
        if self.text.toPlainText().strip():
            self.accept()

    def body(self):
        return self.text.toPlainText()


class EventDialog(QDialog):
    def __init__(self, win):
        super().__init__(win)
        self.setWindowTitle(win.t("add_event"))
        self.setMinimumWidth(360)
        form = QFormLayout(self)
        self.title = QLineEdit()
        self.time = QTimeEdit()
        self.time.setDisplayFormat("HH:mm")
        form.addRow(win.t("event_title"), self.title)
        form.addRow(win.t("event_time"), self.time)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Save).setText(win.t("save"))
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText(win.t("cancel"))
        buttons.accepted.connect(self.check)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)

    def check(self):
        if self.title.text().strip():
            self.accept()


class NewTaskDialog(QDialog):
    """Création d'une tâche : texte, date de création et couleur."""

    def __init__(self, win):
        super().__init__(win)
        self.win = win
        self.color = DEFAULT_TASK_COLOR
        self.setWindowTitle(win.t("add_task"))
        self.setMinimumWidth(420)
        form = QFormLayout(self)
        form.setSpacing(12)
        self.text = QLineEdit()
        self.text.setPlaceholderText(win.t("new_task"))
        self.date = QLabel(dt.date.today().strftime("%d/%m/%Y"))
        self.color_btn = QPushButton()
        self.color_btn.clicked.connect(self.pick_color)
        self.refresh_color()
        form.addRow(win.t("task_text"), self.text)
        form.addRow(win.t("date"), self.date)
        form.addRow(win.t("color"), self.color_btn)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText(win.t("save"))
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText(win.t("cancel"))
        buttons.accepted.connect(self.check)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)

    def refresh_color(self):
        self.color_btn.setText(self.color)
        self.color_btn.setStyleSheet(
            f"background: {self.color}; color: #050505; font-weight: 700; border-radius: 12px; padding: 8px;")

    def pick_color(self):
        c = QColorDialog.getColor(QColor(self.color), self, self.win.t("pick_color"))
        if c.isValid():
            self.color = c.name()
            self.refresh_color()

    def check(self):
        if self.text.text().strip():
            self.accept()


class ProjectDialog(QDialog):
    """Fenêtre d'un projet : anneau, courbe de la semaine et tâches du projet."""

    def __init__(self, win, pid):
        super().__init__(win)
        self.win = win
        self.pid = pid
        self.setMinimumSize(660, 640)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(24, 22, 24, 22)
        lay.setSpacing(14)

        self.title = QLabel()
        self.title.setObjectName("h1")
        lay.addWidget(self.title)

        row = QHBoxLayout()
        row.setSpacing(20)
        self.ring = Ring(win.theme(), 150, 12)
        row.addWidget(self.ring)
        self.chart = WeeklyChart(win.theme(), win.t("days"), 170)
        row.addWidget(self.chart, 1)
        lay.addLayout(row)

        self.list = QListWidget()
        self.list.itemChanged.connect(self.on_item)
        lay.addWidget(self.list, 1)

        btns = QHBoxLayout()
        add = QPushButton(win.t("add_ptask"))
        add.setObjectName("accent")
        add.clicked.connect(self.add_task)
        rm = QPushButton(win.t("delete"))
        rm.clicked.connect(self.remove_task)
        close = QPushButton(win.t("close"))
        close.clicked.connect(self.accept)
        btns.addWidget(add)
        btns.addWidget(rm)
        btns.addStretch()
        btns.addWidget(close)
        lay.addLayout(btns)
        self.refresh()

    def project(self):
        return find_by_id(self.win.data["projects"], self.pid)

    def refresh(self):
        p = self.project()
        if not p:
            return
        self.title.setText(p["name"])
        self.ring.animate(project_progress(p))
        self.chart.set_values(week_counts(p["tasks"]))
        self.list.blockSignals(True)
        self.list.clear()
        if not p["tasks"]:
            self.list.addItem(QListWidgetItem(self.win.t("no_ptask")))
        for t in p["tasks"]:
            it = QListWidgetItem(t["text"])
            it.setFlags(it.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            it.setCheckState(Qt.CheckState.Checked if t["done"] else Qt.CheckState.Unchecked)
            it.setData(Qt.ItemDataRole.UserRole, t["id"])
            self.list.addItem(it)
        self.list.blockSignals(False)

    def on_item(self, it):
        p = self.project()
        tid = it.data(Qt.ItemDataRole.UserRole)
        if not p or tid is None:
            return
        t = find_by_id(p["tasks"], tid)
        if t:
            t["done"] = it.checkState() == Qt.CheckState.Checked
            t["done_at"] = today_iso() if t["done"] else None
            self.win.save_refresh()
            self.refresh()

    def add_task(self):
        text, ok = QInputDialog.getText(self, self.win.t("add_ptask"), self.win.t("new_task"))
        p = self.project()
        if ok and text.strip() and p:
            p["tasks"].append({"id": new_id(), "text": text.strip(), "done": False, "done_at": None})
            self.win.save_refresh()
            self.refresh()

    def remove_task(self):
        it = self.list.currentItem()
        p = self.project()
        if it and p and it.data(Qt.ItemDataRole.UserRole) is not None:
            p["tasks"] = [t for t in p["tasks"] if t["id"] != it.data(Qt.ItemDataRole.UserRole)]
            self.win.save_refresh()
            self.refresh()


class NewDocDialog(QDialog):
    """Demande le nom, la description et le type du nouveau document."""

    def __init__(self, win):
        super().__init__(win)
        self.win = win
        self.setWindowTitle(win.t("create_doc"))
        self.setMinimumWidth(420)
        form = QFormLayout(self)
        self.name = QLineEdit()
        self.desc = QLineEdit()
        self.kind = QComboBox()
        self.kind.addItem(win.t("doc_word"), "docx")
        self.kind.addItem(win.t("doc_ppt"), "pptx")
        self.kind.addItem(win.t("doc_pdf"), "pdf")
        form.addRow(win.t("doc_name"), self.name)
        form.addRow(win.t("doc_desc"), self.desc)
        form.addRow(win.t("doc_type"), self.kind)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText(win.t("save"))
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText(win.t("cancel"))
        buttons.accepted.connect(self.check)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)

    def check(self):
        if not self.name.text().strip():
            QMessageBox.warning(self, "", self.win.t("doc_no_name"))
            return
        self.accept()


class DocEditor(QDialog):
    """Éditeur intégré : écrit le contenu puis crée le fichier Word, PowerPoint ou PDF."""

    def __init__(self, win, name, kind, desc):
        super().__init__(win)
        self.win = win
        self.name = name
        self.kind = kind
        self.desc = desc
        self.setWindowTitle(name)
        self.setMinimumSize(640, 560)
        lay = QVBoxLayout(self)
        hint = QLabel(self.win.t("doc_content"))
        hint.setObjectName("muted")
        hint.setWordWrap(True)
        self.text = QTextEdit()
        lay.addWidget(hint)
        lay.addWidget(self.text, 1)
        row = QHBoxLayout()
        row.addStretch()
        cancel = QPushButton(win.t("cancel"))
        cancel.clicked.connect(self.reject)
        save = QPushButton(win.t("doc_save"))
        save.setObjectName("accent")
        save.clicked.connect(self.save)
        row.addWidget(cancel)
        row.addWidget(save)
        lay.addLayout(row)

    def save(self):
        path = DOCS_DIR / f"{new_id()}.{self.kind}"
        try:
            write_doc(self.kind, path, self.text.toPlainText())
        except ImportError:
            QMessageBox.warning(self, "", self.win.t("doc_lib"))
            return
        except Exception as e:
            QMessageBox.warning(self, "", self.win.t("doc_error") + str(e))
            return
        self.win.data["documents"].append({
            "id": new_id(), "name": self.name, "desc": self.desc,
            "kind": self.kind, "path": str(path),
        })
        self.win.save_refresh()
        self.accept()


class DocCard(QFrame):
    """Carte d'un document : visuel coloré, nom, description. Double-clic = ouvrir."""

    def __init__(self, win, d, selected):
        super().__init__()
        self.win = win
        self.did = d["id"]
        self.setObjectName("docard")
        self.setProperty("selected", "true" if selected else "false")
        self.setFixedSize(250, 230)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self.menu)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(14, 14, 14, 14)
        lay.setSpacing(8)

        color = DOC_COLORS.get(d["kind"], BLUE)
        visual = QLabel(d["kind"].upper())
        visual.setAlignment(Qt.AlignmentFlag.AlignCenter)
        visual.setFixedHeight(84)
        visual.setStyleSheet(
            f"background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 {color}, stop:1 {bright(color)});"
            "color: #ffffff; font-size: 20px; font-weight: 800; border-radius: 16px; letter-spacing: 2px;"
        )
        lay.addWidget(visual)

        name = QLabel(d["name"])
        name.setStyleSheet("font-size: 14px; font-weight: 700; background: transparent;")
        name.setWordWrap(True)
        lay.addWidget(name)

        desc = QLabel(d.get("desc") or "")
        desc.setObjectName("muted")
        desc.setWordWrap(True)
        lay.addWidget(desc, 1)

        if not os.path.exists(d.get("path", "")):
            warn = QLabel("(introuvable)")
            warn.setStyleSheet("color: #ff6b6b; background: transparent;")
            lay.addWidget(warn)

    def mousePressEvent(self, e):
        self.win.select_doc(self.did)
        super().mousePressEvent(e)

    def mouseDoubleClickEvent(self, e):
        self.win.open_doc_id(self.did)

    def menu(self, pos):
        menu = QMenu(self)
        op = menu.addAction(self.win.t("open"))
        rm = menu.addAction(self.win.t("delete_forever"))
        act = menu.exec(self.mapToGlobal(pos))
        if act is op:
            self.win.open_doc_id(self.did)
        elif act is rm:
            self.win.remove_doc_id(self.did)


class TaskRow(QFrame):
    """Une tâche : barre colorée à gauche, case, texte barré si terminée, date de création."""

    def __init__(self, win, t):
        super().__init__()
        self.win = win
        self.tid = t["id"]
        self.setObjectName("taskrow")
        self.setMinimumHeight(64)
        self.setMaximumWidth(760)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self.menu)

        color = t.get("color") or DEFAULT_TASK_COLOR
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 16, 0)
        lay.setSpacing(12)

        bar = QFrame()
        bar.setFixedWidth(7)
        bar.setStyleSheet(
            f"background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 {bright(color)}, stop:1 {color});"
            "border-top-left-radius: 16px; border-bottom-left-radius: 16px;"
        )
        lay.addWidget(bar)

        cb = QCheckBox()
        cb.setChecked(bool(t.get("done")))
        cb.toggled.connect(lambda v: win.toggle_task(self.tid, v))
        lay.addWidget(cb)

        col = QVBoxLayout()
        col.setSpacing(2)
        label = QLabel(("★ " if t.get("pinned") else "") + t["text"])
        label.setWordWrap(True)
        f = QFont(label.font())
        f.setStrikeOut(bool(t.get("done")))
        label.setFont(f)
        if t.get("done"):
            label.setStyleSheet(f"color: {win.theme()['muted']}; background: transparent;")
        date = QLabel(fmt_date(t.get("created")))
        date.setObjectName("muted")
        date.setStyleSheet("font-size: 11px; background: transparent;")
        col.addWidget(label)
        col.addWidget(date)
        lay.addLayout(col, 1)

    def menu(self, pos):
        t = find_by_id(self.win.data["tasks"], self.tid)
        if not t:
            return
        menu = QMenu(self)
        col = menu.addAction(self.win.t("change_color"))
        forever = menu.addAction(self.win.t("delete_forever"))
        act = menu.exec(self.mapToGlobal(pos))
        if act is col:
            cur = t.get("color") or DEFAULT_TASK_COLOR
            chosen = QColorDialog.getColor(QColor(cur), self.win, self.win.t("pick_color"))
            if chosen.isValid():
                t["color"] = chosen.name()
                self.win.save_refresh()
        elif act is forever:
            if QMessageBox.question(self.win, "", self.win.t("task_delete_q"),
                                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No) \
                    == QMessageBox.StandardButton.Yes:
                self.win.data["tasks"] = [x for x in self.win.data["tasks"] if x["id"] != self.tid]
                self.win.save_refresh()


class SettingsOverlay(QWidget):
    """Fenêtre carrée au centre, avec le fond flouté de l'application."""
    applied = Signal(dict)

    def __init__(self, win, parent, bg):
        super().__init__(parent)
        self.win = win
        self.bg = bg
        self.setGeometry(parent.rect())
        self.selected = win.data["settings"]["theme"]
        s = win.data["settings"]

        self.card = QFrame(self)
        self.card.setObjectName("overlay_card")
        self.card.setFixedSize(560, 540)
        lay = QVBoxLayout(self.card)
        lay.setContentsMargins(28, 24, 28, 24)
        lay.setSpacing(12)
        title = QLabel(win.t("settings"))
        title.setObjectName("h1")
        lay.addWidget(title)

        lab = QLabel(win.t("theme"))
        lab.setObjectName("muted")
        lay.addWidget(lab)
        row = QHBoxLayout()
        self.tiles = []
        names = {"obsidian": win.t("theme_obsidian"), "graphite": win.t("theme_graphite"),
                 "midnight": win.t("theme_midnight")}
        for key in THEMES:
            tile = ThemeTile(key, names[key], THEMES)
            tile.clicked.connect(self.pick_theme)
            tile.set_selected(key == self.selected)
            self.tiles.append(tile)
            row.addWidget(tile)
        lay.addLayout(row)

        form = QFormLayout()
        self.name = QLineEdit(s.get("name", ""))
        self.lang = QComboBox()
        self.lang.addItem("Français", "fr")
        self.lang.addItem("English", "en")
        self.lang.setCurrentIndex(max(0, self.lang.findData(s["lang"])))
        self.browser = QComboBox()
        self.browser.addItem(win.t("default_browser"), "")
        for name in BROWSERS:
            self.browser.addItem(name, name)
        self.browser.setCurrentIndex(max(0, self.browser.findData(s.get("browser", ""))))
        self.autostart = QCheckBox(win.t("autostart"))
        self.autostart.setChecked(s.get("autostart", False))
        form.addRow(win.t("name"), self.name)
        form.addRow(win.t("language"), self.lang)
        form.addRow(win.t("browser"), self.browser)
        form.addRow("", self.autostart)
        lay.addLayout(form)
        lay.addStretch()

        btns = QHBoxLayout()
        btns.addStretch()
        cancel = QPushButton(win.t("cancel"))
        cancel.clicked.connect(self.close_overlay)
        save = QPushButton(win.t("save"))
        save.setObjectName("accent")
        save.clicked.connect(self.save)
        btns.addWidget(cancel)
        btns.addWidget(save)
        lay.addLayout(btns)
        self.show()
        self.raise_()

    def resizeEvent(self, e):
        self.card.move((self.width() - self.card.width()) // 2, (self.height() - self.card.height()) // 2)

    def paintEvent(self, e):
        p = QPainter(self)
        p.drawPixmap(0, 0, self.bg.scaled(self.size(), Qt.AspectRatioMode.IgnoreAspectRatio))
        p.fillRect(self.rect(), QColor(0, 0, 0, 120))
        p.end()

    def pick_theme(self, key):
        self.selected = key
        for tile in self.tiles:
            tile.set_selected(tile.key == key)

    def close_overlay(self):
        self.close()
        self.deleteLater()

    def save(self):
        self.applied.emit({
            "theme": self.selected,
            "name": self.name.text().strip(),
            "lang": self.lang.currentData(),
            "browser": self.browser.currentData(),
            "autostart": self.autostart.isChecked(),
        })
        self.close_overlay()


# ---------------------------------------------------------------- Fenêtre principale
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.data = load_data()
        self.cur_page = 0
        self.mails = []
        self.mail_msg = ""
        self.gmail_worker = None
        self.send_worker = None
        self.track_worker = None
        self.art_worker = None
        self.art_cache = {}
        self.sp_msg = ""
        self.np_views = []
        self.clock_labels = []
        self.doc_sel = None
        self._sp_base = None
        self._sp_key = None
        self.resize(1320, 880)
        self.setMinimumSize(1120, 740)
        self.setWindowIcon(QIcon(str(ICON_FILE)))
        self.build_ui()

        self.np_worker = NowPlayingWorker()
        self.np_worker.info.connect(self.on_now_playing)
        self.np_worker.start()
        self.tick_timer = QTimer(self)
        self.tick_timer.timeout.connect(self.tick)
        self.tick_timer.start(500)

        if TOKEN_FILE.exists():
            QTimer.singleShot(300, self.load_mails)
        QTimer.singleShot(400, self.ensure_art)

    # --- utilitaires
    def lang(self):
        return self.data["settings"]["lang"]

    def t(self, key):
        return T[self.lang()].get(key, key)

    def theme(self):
        key = self.data["settings"].get("theme", "obsidian")
        if key not in THEMES:
            key = "obsidian"
            self.data["settings"]["theme"] = key
        return THEMES[key]

    def card(self, title=None, obj="card"):
        f = QFrame()
        f.setObjectName(obj)
        lay = QVBoxLayout(f)
        lay.setContentsMargins(20, 18, 20, 18)
        lay.setSpacing(10)
        if title:
            lab = QLabel(title)
            lab.setObjectName("title")
            lay.addWidget(lab)
        return f, lay

    def wrap_page(self, w):
        fx = QGraphicsOpacityEffect(w)
        fx.setOpacity(1.0)
        w.setGraphicsEffect(fx)
        w._fx = fx
        return w

    def muted_label(self, text):
        lab = QLabel(text)
        lab.setObjectName("muted")
        lab.setWordWrap(True)
        return lab

    def closeEvent(self, e):
        self.np_worker.stop()
        super().closeEvent(e)

    # --- construction
    def build_ui(self):
        th = self.theme()
        self.setStyleSheet(make_qss(th))
        self.setWindowTitle("MoonWalk")
        self.np_views = []
        self.clock_labels = []
        old = self.centralWidget()

        central = QWidget()
        outer = QVBoxLayout(central)
        outer.setContentsMargins(16, 16, 16, 16)
        board = QFrame()
        board.setObjectName("board")
        outer.addWidget(board)

        root = QHBoxLayout(board)
        root.setContentsMargins(18, 18, 18, 18)
        root.setSpacing(16)
        root.addWidget(self.build_sidebar())

        self.stack = QStackedWidget()
        self.pages = [
            self.wrap_page(self.page_dashboard()),
            self.wrap_page(self.page_calendar()),
            self.wrap_page(self.page_tasks()),
            self.wrap_page(self.page_stats()),
            self.wrap_page(self.page_docs()),
            self.wrap_page(self.page_spotify()),
        ]
        for p in self.pages:
            self.stack.addWidget(p)
        root.addWidget(self.stack, 1)

        self.setCentralWidget(central)
        if old:
            old.deleteLater()
        self.switch_page(self.cur_page, animate=False)
        self.refresh_all()

    def nav_btn(self, kind, text, checkable=True):
        th = self.theme()
        b = QPushButton(text)
        b.setObjectName("nav")
        b.setCheckable(checkable)
        b.setIcon(draw_icon(kind, th["text"]))
        b.setIconSize(QSize(18, 18))
        b.setCursor(Qt.CursorShape.PointingHandCursor)
        return b

    def build_sidebar(self):
        th = self.theme()
        side = QFrame()
        side.setObjectName("side")
        side.setFixedWidth(240)
        lay = QVBoxLayout(side)
        lay.setContentsMargins(16, 22, 16, 22)
        lay.setSpacing(4)

        logo = QLabel(f'<span style="font-size:12px;color:{th["muted"]};">{VERSION}</span>&nbsp;&nbsp;'
                      f'<span style="font-size:24px;font-weight:700;">MoonWalk</span>')
        lay.addWidget(logo)
        lay.addSpacing(18)

        self.nav = []
        items = [("grid", "nav_dashboard"), ("cal", "nav_calendar"), ("check", "nav_tasks"),
                 ("bars", "nav_stats"), ("doc", "nav_docs")]
        for i, (kind, key) in enumerate(items):
            b = self.nav_btn(kind, self.t(key))
            b.clicked.connect(lambda _=False, i=i: self.switch_page(i))
            lay.addWidget(b)
            self.nav.append(b)

        lay.addSpacing(20)
        lab = QLabel(self.t("integrations"))
        lab.setObjectName("section")
        lay.addWidget(lab)

        sp = self.nav_btn("music", self.t("nav_spotify"))
        sp.clicked.connect(lambda: self.switch_page(5))
        lay.addWidget(sp)
        self.nav.append(sp)

        brave = self.nav_btn("globe", self.t("brave"), checkable=False)
        brave.clicked.connect(self.open_brave)
        lay.addWidget(brave)

        for i, s in enumerate(self.data["shortcuts"]):
            b = QPushButton(s["name"])
            b.setObjectName("nav")
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            icon = self.shortcut_icon(s)
            if icon:
                b.setIcon(icon)
                b.setIconSize(QSize(18, 18))
            b.clicked.connect(lambda _=False, sc=s: self.launch(sc))
            b.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
            b.customContextMenuRequested.connect(
                lambda pos, i=i, btn=b: self.shortcut_menu(i, btn, pos))
            lay.addWidget(b)

        add = self.nav_btn("plus", self.t("add_app"), checkable=False)
        add.clicked.connect(self.add_shortcut)
        lay.addWidget(add)

        lay.addStretch()
        gear = self.nav_btn("gear", self.t("settings"), checkable=False)
        gear.clicked.connect(self.open_settings)
        lay.addWidget(gear)
        return side

    def switch_page(self, idx, animate=True):
        self.cur_page = idx
        for i, b in enumerate(self.nav):
            b.setChecked(i == idx)
        self.stack.setCurrentIndex(idx)
        self.refresh_all()
        if animate:
            fx = self.pages[idx]._fx
            fx.setOpacity(0.0)
            self._fade = QPropertyAnimation(fx, b"opacity", self)
            self._fade.setDuration(380)
            self._fade.setStartValue(0.0)
            self._fade.setEndValue(1.0)
            self._fade.setEasingCurve(QEasingCurve.Type.OutCubic)
            self._fade.start()

    def np_card(self, lay):
        th = self.theme()
        row = QHBoxLayout()
        row.setSpacing(12)
        art = QLabel()
        art.setFixedSize(64, 64)
        art.setAlignment(Qt.AlignmentFlag.AlignCenter)
        art.setStyleSheet(f"background: {th['input']}; border-radius: 12px;")
        art.setText("♪")
        row.addWidget(art)
        info = QVBoxLayout()
        title = QLabel(self.t("nothing_playing"))
        title.setObjectName("title")
        title.setWordWrap(True)
        artist = QLabel("")
        artist.setObjectName("muted")
        artist.setWordWrap(True)
        info.addWidget(title)
        info.addWidget(artist)
        info.addStretch()
        row.addLayout(info, 1)
        lay.addLayout(row)
        bar = QProgressBar()
        bar.setRange(0, 1000)
        bar.setValue(0)
        bar.setTextVisible(False)
        lay.addWidget(bar)
        tlabel = QLabel("0:00 / 0:00")
        tlabel.setObjectName("muted")
        lay.addWidget(tlabel)
        btns = QHBoxLayout()
        pause = QPushButton(self.t("pause"))
        pause.setIcon(draw_icon("pause", th["text"]))
        pause.clicked.connect(lambda: self.sp_cmd("toggle"))
        nxt = QPushButton(self.t("next"))
        nxt.setIcon(draw_icon("next", th["text"]))
        nxt.clicked.connect(lambda: self.sp_cmd("next"))
        btns.addWidget(pause)
        btns.addWidget(nxt)
        lay.addLayout(btns)
        self.np_views.append({"title": title, "artist": artist, "bar": bar, "time": tlabel, "art": art})

    # --- pages
    def page_dashboard(self):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        w = QWidget()
        g = QGridLayout(w)
        g.setContentsMargins(4, 4, 12, 4)
        g.setSpacing(16)

        head = QHBoxLayout()
        self.hello = QLabel()
        self.hello.setObjectName("h1")
        head.addWidget(self.hello)
        head.addStretch()
        create = QPushButton("+  " + self.t("create"))
        create.setObjectName("accent")
        create.clicked.connect(self.new_task)
        head.addWidget(create)
        g.addLayout(head, 0, 0, 1, 3)

        hero, hl = self.card(None, "hero")
        hl.addWidget(self.muted_label(self.t("overall")))
        nums = QHBoxLayout()
        self.ov_done = QLabel("0")
        self.ov_done.setStyleSheet("font-size:38px;font-weight:700;")
        done_l = QLabel(self.t("tasks_done"))
        done_l.setObjectName("muted")
        left = QVBoxLayout()
        left.addWidget(self.ov_done)
        left.addWidget(done_l)
        self.ov_stopped = QLabel("0")
        self.ov_stopped.setStyleSheet("font-size:38px;font-weight:700;")
        stop_l = QLabel(self.t("projects_stopped"))
        stop_l.setObjectName("muted")
        right = QVBoxLayout()
        right.addWidget(self.ov_stopped)
        right.addWidget(stop_l)
        nums.addLayout(left)
        nums.addLayout(right)
        hl.addLayout(nums)
        sub = QHBoxLayout()
        self.ov_proj = self.mini_stat(sub, self.t("projects"))
        self.ov_prog = self.mini_stat(sub, self.t("in_progress"))
        self.ov_comp = self.mini_stat(sub, self.t("completed"))
        hl.addLayout(sub)
        hl.addStretch()
        g.addWidget(hero, 1, 0)

        weekly, wl = self.card(self.t("weekly"))
        self.week_chart = WeeklyChart(self.theme(), self.t("days"))
        wl.addWidget(self.week_chart)
        g.addWidget(weekly, 1, 1)

        month, ml = self.card(self.t("month"))
        mrow = QHBoxLayout()
        self.month_ring = Ring(self.theme(), 150, 12)
        mrow.addWidget(self.month_ring, 0, Qt.AlignmentFlag.AlignCenter)
        mcol = QVBoxLayout()
        self.month_delta = QLabel("")
        self.month_delta.setObjectName("muted")
        self.month_delta.setWordWrap(True)
        mcol.addWidget(self.month_delta)
        mcol.addStretch()
        mrow.addLayout(mcol, 1)
        ml.addLayout(mrow)
        g.addWidget(month, 1, 2)

        goals, gl = self.card(self.t("goals"))
        grow = QHBoxLayout()
        self.goal_ring = Ring(self.theme(), 90, 8)
        grow.addWidget(self.goal_ring)
        grow.addStretch()
        gl.addLayout(grow)
        self.goal_list = QListWidget()
        self.goal_list.setMinimumHeight(120)
        self.goal_list.itemChanged.connect(self.on_goal_changed)
        gl.addWidget(self.goal_list, 1)
        gbtns = QHBoxLayout()
        ga = QPushButton(self.t("add"))
        ga.clicked.connect(self.add_goal)
        gd = QPushButton(self.t("delete"))
        gd.clicked.connect(self.delete_goal)
        gbtns.addWidget(ga)
        gbtns.addWidget(gd)
        gl.addLayout(gbtns)
        g.addWidget(goals, 2, 0)

        tasks, tl = self.card(None)
        trow = QHBoxLayout()
        tt = QLabel(self.t("tasks_in_process"))
        tt.setObjectName("title")
        trow.addWidget(tt)
        trow.addStretch()
        arch = QPushButton(self.t("open_archive"))
        arch.clicked.connect(lambda: self.switch_page(2))
        trow.addWidget(arch)
        tl.addLayout(trow)
        self.task_row = QHBoxLayout()
        self.task_row.setSpacing(12)
        tl.addLayout(self.task_row)
        tl.addStretch()
        g.addWidget(tasks, 2, 1, 1, 2)

        projects, pl = self.card(None)
        prow = QHBoxLayout()
        pt = QLabel(self.t("last_projects"))
        pt.setObjectName("title")
        prow.addWidget(pt)
        prow.addStretch()
        np_btn = QPushButton(self.t("new_project"))
        np_btn.clicked.connect(self.add_project)
        prow.addWidget(np_btn)
        pl.addLayout(prow)
        self.proj_row = QHBoxLayout()
        self.proj_row.setSpacing(12)
        pl.addLayout(self.proj_row)
        g.addWidget(projects, 3, 0, 1, 3)

        notes, nl = self.card(self.t("notes"))
        self.notes = QTextEdit()
        self.notes.setPlainText(self.data["notes"])
        self.notes.textChanged.connect(self.save_notes)
        self.notes.setMinimumHeight(160)
        nl.addWidget(self.notes, 1)
        nclear = QPushButton(self.t("clear"))
        nclear.clicked.connect(self.notes.clear)
        nl.addWidget(nclear, 0, Qt.AlignmentFlag.AlignRight)
        g.addWidget(notes, 4, 0)

        mails, mail_l = self.card(self.t("mails"))
        self.mail_status = self.muted_label(self.mail_msg)
        mail_l.addWidget(self.mail_status)
        self.mail_list = QListWidget()
        self.mail_list.setMinimumHeight(160)
        self.mail_list.itemClicked.connect(self.open_reply)
        mail_l.addWidget(self.mail_list, 1)
        mrow2 = QHBoxLayout()
        mrow2.addStretch()
        self.mail_btn = QPushButton(self.t("refresh") if TOKEN_FILE.exists() else self.t("connect"))
        self.mail_btn.clicked.connect(self.load_mails)
        mrow2.addWidget(self.mail_btn)
        mail_l.addLayout(mrow2)
        g.addWidget(mails, 4, 1)

        playing, play_l = self.card(self.t("now_playing"))
        self.np_card(play_l)
        play_l.addStretch()
        g.addWidget(playing, 4, 2)

        g.setColumnStretch(0, 3)
        g.setColumnStretch(1, 3)
        g.setColumnStretch(2, 2)
        scroll.setWidget(w)
        return scroll

    def mini_stat(self, row, label):
        f, fl = self.card(None, "sub")
        num = QLabel("0")
        num.setStyleSheet("font-size:20px;font-weight:700;")
        lab = QLabel(label)
        lab.setObjectName("muted")
        fl.addWidget(num)
        fl.addWidget(lab)
        row.addWidget(f)
        return num

    def page_calendar(self):
        w = QWidget()
        lay = QHBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(16)

        big, bl = self.card(None, "bigcard")
        bl.setContentsMargins(18, 18, 18, 18)
        self.calendar = QCalendarWidget()
        self.calendar.setGridVisible(False)
        self.calendar.setVerticalHeaderFormat(QCalendarWidget.VerticalHeaderFormat.NoVerticalHeader)
        pal = self.calendar.palette()
        pal.setColor(QPalette.ColorRole.Highlight, QColor(BLUE))
        pal.setColor(QPalette.ColorRole.HighlightedText, QColor("#ffffff"))
        self.calendar.setPalette(pal)
        self.calendar.clicked.connect(lambda _d: self.render_events())
        bl.addWidget(self.calendar, 1)
        lay.addWidget(big, 3)

        right = QVBoxLayout()
        right.setSpacing(16)

        ev, sl = self.card(None, "bigcard")
        sl.setContentsMargins(20, 18, 20, 18)
        self.ev_day = QLabel()
        self.ev_day.setStyleSheet("font-size:20px;font-weight:700;")
        sl.addWidget(self.ev_day)
        self.ev_list = QListWidget()
        sl.addWidget(self.ev_list, 1)
        row = QHBoxLayout()
        add = QPushButton(self.t("add_event"))
        add.setObjectName("accent")
        add.clicked.connect(self.add_event)
        rm = QPushButton(self.t("delete"))
        rm.clicked.connect(self.delete_event)
        row.addWidget(add)
        row.addWidget(rm)
        sl.addLayout(row)
        right.addWidget(ev, 3)

        clock, cl = self.card(None, "bigcard")
        cl.setContentsMargins(20, 14, 20, 14)
        clk = QLabel("00:00:00")
        clk.setAlignment(Qt.AlignmentFlag.AlignCenter)
        clk.setStyleSheet("font-size:34px;font-weight:700;letter-spacing:2px;")
        cl.addWidget(clk)
        self.clock_labels.append(clk)
        clock.setMaximumHeight(130)
        right.addWidget(clock, 1)

        lay.addLayout(right, 2)
        return w

    def page_tasks(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setSpacing(12)
        top = QHBoxLayout()
        title = QLabel(self.t("nav_tasks"))
        title.setObjectName("h1")
        top.addWidget(title)
        top.addStretch()
        add = QPushButton("+  " + self.t("add"))
        add.setObjectName("accent")
        add.clicked.connect(self.new_task)
        top.addWidget(add)
        lay.addLayout(top)

        self.tk_filter = QComboBox()
        self.tk_filter.addItem(self.t("all"), "all")
        self.tk_filter.addItem(self.t("active"), "active")
        self.tk_filter.addItem(self.t("done_filter"), "done")
        self.tk_filter.currentIndexChanged.connect(lambda _i: self.render_tasks_page())
        self.tk_filter.setFixedWidth(200)
        lay.addWidget(self.tk_filter, 0, Qt.AlignmentFlag.AlignLeft)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        inner = QWidget()
        self.tk_layout = QVBoxLayout(inner)
        self.tk_layout.setContentsMargins(4, 4, 12, 4)
        self.tk_layout.setSpacing(10)
        scroll.setWidget(inner)
        lay.addWidget(scroll, 1)
        return w

    def page_stats(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setSpacing(16)
        top = QHBoxLayout()
        top.setSpacing(16)

        weekly, wl = self.card(self.t("weekly"))
        self.st_chart = WeeklyChart(self.theme(), self.t("days"), 260)
        wl.addWidget(self.st_chart)
        top.addWidget(weekly, 3)

        month, ml = self.card(self.t("month"))
        self.st_ring = Ring(self.theme(), 170, 14)
        ml.addWidget(self.st_ring, 0, Qt.AlignmentFlag.AlignCenter)
        self.st_month_text = self.muted_label("")
        ml.addWidget(self.st_month_text)
        ml.addStretch()
        top.addWidget(month, 2)
        lay.addLayout(top)

        bottom = QHBoxLayout()
        bottom.setSpacing(16)
        self.st_labels = []
        for key in ["tasks_done", "projects_stopped", "in_progress", "completed"]:
            f, fl = self.card(None, "sub")
            num = QLabel("0")
            num.setStyleSheet("font-size:30px;font-weight:700;")
            lab = QLabel(self.t(key))
            lab.setObjectName("muted")
            fl.addWidget(num)
            fl.addWidget(lab)
            bottom.addWidget(f, 1)
            self.st_labels.append(num)
        lay.addLayout(bottom)
        lay.addStretch()
        return w

    def page_docs(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setSpacing(12)
        top = QHBoxLayout()
        title = QLabel(self.t("documents"))
        title.setObjectName("h1")
        top.addWidget(title)
        top.addStretch()
        create = QPushButton(self.t("create_doc"))
        create.setObjectName("accent")
        create.clicked.connect(self.create_doc)
        imp = QPushButton(self.t("add_doc"))
        imp.clicked.connect(self.import_docs)
        rm = QPushButton(self.t("remove"))
        rm.clicked.connect(self.remove_selected_doc)
        top.addWidget(create)
        top.addWidget(imp)
        top.addWidget(rm)
        lay.addLayout(top)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        inner = QWidget()
        self.doc_grid = QGridLayout(inner)
        self.doc_grid.setContentsMargins(4, 4, 12, 4)
        self.doc_grid.setSpacing(16)
        self.doc_grid.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        scroll.setWidget(inner)
        lay.addWidget(scroll, 1)
        return w

    def page_spotify(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setSpacing(12)
        top = QHBoxLayout()
        title = QLabel(self.t("spotify_liked"))
        title.setObjectName("h1")
        top.addWidget(title)
        top.addStretch()
        openb = QPushButton(self.t("open_spotify"))
        openb.clicked.connect(open_spotify)
        top.addWidget(openb)
        lay.addLayout(top)

        np, npl = self.card(self.t("now_playing"))
        self.np_card(npl)
        lay.addWidget(np)

        add_row = QHBoxLayout()
        self.sp_link = QLineEdit()
        self.sp_link.setPlaceholderText(self.t("spotify_paste"))
        self.sp_link.returnPressed.connect(self.add_track_from_link)
        addb = QPushButton(self.t("add"))
        addb.setObjectName("accent")
        addb.clicked.connect(self.add_track_from_link)
        add_row.addWidget(self.sp_link, 1)
        add_row.addWidget(addb)
        lay.addLayout(add_row)

        self.sp_search = QLineEdit()
        self.sp_search.setPlaceholderText(self.t("spotify_search"))
        self.sp_search.textChanged.connect(self.filter_tracks)
        lay.addWidget(self.sp_search)
        self.sp_status = self.muted_label("")
        lay.addWidget(self.sp_status)

        self.sp_list = QListWidget()
        self.sp_list.setIconSize(QSize(48, 48))
        self.sp_list.itemClicked.connect(lambda it: play_track(it.data(Qt.ItemDataRole.UserRole)))
        self.sp_list.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.sp_list.customContextMenuRequested.connect(self.track_menu)
        lay.addWidget(self.sp_list, 1)
        return w

    # --- rafraîchissement
    def refresh_all(self):
        if not hasattr(self, "hello"):
            return
        self.refresh_dash()
        self.refresh_tasks_page()
        self.refresh_stats()
        self.refresh_events_day()
        self.render_docs()
        self.render_tracks()
        self.render_mails()
        self.render_tasks_cards()
        self.render_projects()

    def stats_data(self):
        tasks = self.data["tasks"]
        projects = self.data["projects"]
        goals = self.data["goals"]
        today = dt.date.today()
        done = [t for t in tasks if t.get("done")]
        week = week_counts(done)

        def month_pct(y, m):
            made = [t for t in tasks if parse_date(t.get("created")) and
                    (parse_date(t["created"]).year, parse_date(t["created"]).month) == (y, m)]
            fin = [t for t in done if parse_date(t.get("done_at")) and
                   (parse_date(t["done_at"]).year, parse_date(t["done_at"]).month) == (y, m)]
            pct = min(100, round(len(fin) / len(made) * 100)) if made else 0
            return pct, len(fin), len(made)

        last_y, last_m = (today.year, today.month - 1) if today.month > 1 else (today.year - 1, 12)
        mpct, mfin, mmade = month_pct(today.year, today.month)
        lpct, _, _ = month_pct(last_y, last_m)
        gdone = sum(1 for g in goals if g.get("done"))
        gpct = round(gdone / len(goals) * 100) if goals else 0
        return {
            "week": week,
            "done_all": len(done),
            "proj_total": len(projects),
            "proj_in": sum(1 for p in projects if p["status"] == "in_progress"),
            "proj_comp": sum(1 for p in projects if p["status"] == "completed"),
            "proj_stop": sum(1 for p in projects if p["status"] == "stopped"),
            "mpct": mpct, "mfin": mfin, "mmade": mmade, "delta": mpct - lpct,
            "gpct": gpct,
        }

    def refresh_dash(self):
        st = self.stats_data()
        name = self.data["settings"].get("name", "")
        self.hello.setText(f"{self.t('hi')} {name}!".replace(" !", "!"))
        self.ov_done.setText(str(st["done_all"]))
        self.ov_stopped.setText(str(st["proj_stop"]))
        self.ov_proj.setText(str(st["proj_total"]))
        self.ov_prog.setText(str(st["proj_in"]))
        self.ov_comp.setText(str(st["proj_comp"]))
        self.week_chart.set_values(st["week"])
        self.month_ring.animate(st["mpct"])
        sign = "+" if st["delta"] >= 0 else ""
        self.month_delta.setText(f"{sign}{st['delta']}% {self.t('vs_last')}\n"
                                 f"{st['mfin']} / {st['mmade']}")
        self.goal_ring.animate(st["gpct"])
        self.render_goals()

    def refresh_stats(self):
        if not hasattr(self, "st_chart"):
            return
        st = self.stats_data()
        self.st_chart.set_values(st["week"])
        self.st_ring.animate(st["mpct"])
        self.st_month_text.setText(f"{st['mfin']} / {st['mmade']}")
        values = [st["done_all"], st["proj_stop"], st["proj_in"], st["proj_comp"]]
        for lab, v in zip(self.st_labels, values):
            lab.setText(str(v))

    def render_goals(self):
        self.goal_list.blockSignals(True)
        self.goal_list.clear()
        for g in self.data["goals"]:
            it = QListWidgetItem(g["text"])
            it.setFlags(it.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            it.setCheckState(Qt.CheckState.Checked if g["done"] else Qt.CheckState.Unchecked)
            it.setData(Qt.ItemDataRole.UserRole, g["id"])
            self.goal_list.addItem(it)
        self.goal_list.blockSignals(False)

    def task_sorted(self):
        return sorted(self.data["tasks"], key=lambda t: (not t.get("pinned"), t.get("done")))

    def render_tasks_cards(self):
        clear_layout(self.task_row)
        pending = [t for t in self.task_sorted() if not t.get("done")][:4]
        if not pending:
            self.task_row.addWidget(self.muted_label(self.t("no_task")))
        for t in pending:
            self.task_row.addWidget(self.task_card(t))
        add = QPushButton("+  " + self.t("add_task"))
        add.setMinimumHeight(60)
        add.clicked.connect(self.new_task)
        self.task_row.addWidget(add)
        self.task_row.addStretch()

    def task_card(self, t):
        f = QFrame()
        f.setObjectName("sub")
        f.setFixedWidth(230)
        f.setMinimumHeight(130)
        lay = QVBoxLayout(f)
        lay.setContentsMargins(14, 12, 14, 12)
        top = QHBoxLayout()
        cb = QCheckBox()
        cb.setChecked(bool(t.get("done")))
        cb.toggled.connect(lambda v, tid=t["id"]: self.toggle_task(tid, v))
        top.addWidget(cb)
        top.addStretch()
        more = QPushButton("...")
        more.setFixedWidth(40)
        more.clicked.connect(lambda _=False, tid=t["id"], b=more: self.task_menu(tid, b.mapToGlobal(b.rect().bottomLeft())))
        top.addWidget(more)
        lay.addLayout(top)
        lab = QLabel(("★ " if t.get("pinned") else "") + t["text"])
        lab.setWordWrap(True)
        lay.addWidget(lab, 1)
        return f

    def render_projects(self):
        clear_layout(self.proj_row)
        status_names = {"in_progress": self.t("in_progress"), "completed": self.t("completed"),
                        "stopped": self.t("stopped")}
        for p in self.data["projects"]:
            f = QFrame()
            f.setObjectName("sub")
            f.setFixedWidth(280)
            f.setMinimumHeight(150)
            f.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
            f.customContextMenuRequested.connect(
                lambda pos, pid=p["id"], fr=f: self.project_menu(pid, fr.mapToGlobal(pos)))
            lay = QVBoxLayout(f)
            lay.setContentsMargins(14, 12, 14, 12)
            top = QHBoxLayout()
            name = QLabel(p["name"])
            name.setObjectName("title")
            name.setWordWrap(True)
            top.addWidget(name, 1)
            enl = QPushButton(self.t("enlarge"))
            enl.clicked.connect(lambda _=False, pid=p["id"]: self.open_project(pid))
            top.addWidget(enl)
            lay.addLayout(top)
            status = QLabel(status_names.get(p["status"], ""))
            status.setObjectName("muted")
            lay.addWidget(status)
            lay.addStretch()
            pr = project_progress(p)
            bar = QProgressBar()
            bar.setRange(0, 100)
            bar.setValue(pr)
            bar.setTextVisible(False)
            pct = QLabel(f"{pr}%  ·  {len(p['tasks'])} {self.t('tasks_done_proj')}" if p["tasks"] else f"{pr}%")
            pct.setObjectName("muted")
            lay.addWidget(bar)
            lay.addWidget(pct)
            self.proj_row.addWidget(f)
        if not self.data["projects"]:
            self.proj_row.addWidget(self.muted_label(self.t("no_task")))
        self.proj_row.addStretch()

    def refresh_tasks_page(self):
        if not hasattr(self, "tk_layout"):
            return
        self.render_tasks_page()

    def render_tasks_page(self):
        clear_layout(self.tk_layout)
        mode = self.tk_filter.currentData()
        shown = 0
        for t in self.task_sorted():
            if mode == "active" and t.get("done"):
                continue
            if mode == "done" and not t.get("done"):
                continue
            self.tk_layout.addWidget(TaskRow(self, t), 0, Qt.AlignmentFlag.AlignLeft)
            shown += 1
        if shown == 0:
            self.tk_layout.addWidget(self.muted_label(self.t("no_task")))
        self.tk_layout.addStretch()

    def refresh_events_day(self):
        if not hasattr(self, "calendar"):
            return
        self.render_events()

    def render_events(self):
        qd = self.calendar.selectedDate().toPython()
        self.ev_day.setText(qd.strftime("%d/%m/%Y"))
        self.ev_list.clear()
        evs = sorted([e for e in self.data["events"] if e["date"] == qd.isoformat()], key=lambda e: e["time"])
        if not evs:
            self.ev_list.addItem(self.t("no_event"))
            return
        for e in evs:
            it = QListWidgetItem(f"{e['time']}  ·  {e['title']}")
            it.setData(Qt.ItemDataRole.UserRole, e["id"])
            self.ev_list.addItem(it)

    def render_docs(self):
        if not hasattr(self, "doc_grid"):
            return
        clear_layout(self.doc_grid)
        docs = self.data["documents"]
        if not docs:
            self.doc_grid.addWidget(self.muted_label(self.t("no_doc")), 0, 0)
            return
        for i, d in enumerate(docs):
            self.doc_grid.addWidget(DocCard(self, d, d["id"] == self.doc_sel), i // 3, i % 3)

    def select_doc(self, did):
        if self.doc_sel != did:
            self.doc_sel = did
            self.render_docs()

    # --- Spotify : liste des titres ajoutés
    def render_tracks(self):
        if not hasattr(self, "sp_list"):
            return
        self.sp_status.setText(self.sp_msg)
        self.sp_list.clear()
        tracks = self.data["sp_tracks"]
        if not tracks:
            self.sp_list.addItem(QListWidgetItem(self.t("spotify_empty")))
            return
        for tr in tracks:
            it = QListWidgetItem(tr["name"])
            it.setData(Qt.ItemDataRole.UserRole, tr["id"])
            it.setSizeHint(QSize(0, 60))
            raw = self.art_cache.get(tr["id"])
            pm = QPixmap()
            if raw and pm.loadFromData(raw):
                it.setIcon(QIcon(rounded(pm, 48, 8)))
            self.sp_list.addItem(it)
        self.filter_tracks(self.sp_search.text())

    def filter_tracks(self, text):
        if not hasattr(self, "sp_list"):
            return
        text = text.lower()
        for i in range(self.sp_list.count()):
            it = self.sp_list.item(i)
            it.setHidden(text not in it.text().lower())

    def add_track_from_link(self):
        tid = parse_track_id(self.sp_link.text())
        if not tid:
            self.sp_msg = self.t("spotify_bad_link")
            self.render_tracks()
            return
        if any(t["id"] == tid for t in self.data["sp_tracks"]):
            self.sp_msg = ""
            self.sp_link.clear()
            self.render_tracks()
            return
        self.sp_msg = self.t("loading")
        self.render_tracks()
        self.track_worker = TrackWorker(tid)
        self.track_worker.done.connect(self.on_track_added)
        self.track_worker.error.connect(self.on_track_error)
        self.track_worker.start()

    def on_track_added(self, info):
        self.data["sp_tracks"].append(info)
        save_data(self.data)
        self.sp_link.clear()
        self.sp_msg = ""
        self.render_tracks()
        self.ensure_art()

    def on_track_error(self, msg):
        self.sp_msg = self.t("spotify_fetch_fail") + msg
        self.render_tracks()

    def ensure_art(self):
        missing = {t["id"]: t["art_url"] for t in self.data["sp_tracks"]
                   if t["id"] not in self.art_cache and t.get("art_url")}
        if not missing or (self.art_worker and self.art_worker.isRunning()):
            return
        self.art_worker = ArtWorker(missing)
        self.art_worker.done.connect(self.on_art)
        self.art_worker.start()

    def on_art(self, arts):
        self.art_cache.update(arts)
        self.render_tracks()

    def track_menu(self, pos):
        it = self.sp_list.itemAt(pos)
        if not it or it.data(Qt.ItemDataRole.UserRole) is None:
            return
        tid = it.data(Qt.ItemDataRole.UserRole)
        menu = QMenu(self)
        act = menu.addAction(self.t("spotify_remove"))
        if menu.exec(self.sp_list.mapToGlobal(pos)) is act:
            self.data["sp_tracks"] = [t for t in self.data["sp_tracks"] if t["id"] != tid]
            self.art_cache.pop(tid, None)
            save_data(self.data)
            self.render_tracks()

    def render_mails(self):
        if not hasattr(self, "mail_list"):
            return
        self.mail_status.setText(self.mail_msg)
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
        color = th["text"] if m["unread"] else th["muted"]
        weight = "700" if m["unread"] else "400"
        name.setStyleSheet(f"color: {color}; font-weight: {weight}; background: transparent;")
        sub.setStyleSheet(f"color: {color}; background: transparent;")
        col.addWidget(name)
        col.addWidget(sub)
        lay.addLayout(col, 1)
        dot = QLabel("●" if m["unread"] else "")
        dot.setFixedWidth(14)
        dot.setAlignment(Qt.AlignmentFlag.AlignCenter)
        dot.setStyleSheet(f"color: {th['dot']}; font-size: 12px; background: transparent;")
        lay.addWidget(dot, 0, Qt.AlignmentFlag.AlignVCenter)
        return w

    # --- tâches
    def new_task(self):
        dlg = NewTaskDialog(self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.data["tasks"].append({
                "id": new_id(), "text": dlg.text.text().strip(), "done": False,
                "pinned": False, "created": today_iso(), "done_at": None, "color": dlg.color,
            })
            self.save_refresh()

    def toggle_task(self, tid, done):
        t = find_by_id(self.data["tasks"], tid)
        if t and bool(done) != bool(t.get("done")):
            t["done"] = bool(done)
            t["done_at"] = today_iso() if done else None
            QTimer.singleShot(0, self.save_refresh)

    def task_menu(self, tid, global_pos):
        t = find_by_id(self.data["tasks"], tid)
        if not t:
            return
        menu = QMenu(self)
        pin = menu.addAction(self.t("unpin") if t.get("pinned") else self.t("pin"))
        edit = menu.addAction(self.t("edit"))
        dele = menu.addAction(self.t("delete_forever"))
        act = menu.exec(global_pos)
        if act is pin:
            t["pinned"] = not t.get("pinned", False)
            QTimer.singleShot(0, self.save_refresh)
        elif act is edit:
            self.edit_task(tid)
        elif act is dele:
            self.data["tasks"] = [x for x in self.data["tasks"] if x["id"] != tid]
            QTimer.singleShot(0, self.save_refresh)

    def edit_task(self, tid):
        t = find_by_id(self.data["tasks"], tid)
        if not t:
            return
        text, ok = QInputDialog.getText(self, self.t("edit"), self.t("new_task"), text=t["text"])
        if ok and text.strip():
            t["text"] = text.strip()
            QTimer.singleShot(0, self.save_refresh)

    # --- objectifs
    def add_goal(self):
        text, ok = QInputDialog.getText(self, self.t("goals"), self.t("new_task"))
        if ok and text.strip():
            self.data["goals"].append({"id": new_id(), "text": text.strip(), "done": False})
            self.save_refresh()

    def delete_goal(self):
        it = self.goal_list.currentItem()
        if not it:
            return
        gid = it.data(Qt.ItemDataRole.UserRole)
        self.data["goals"] = [g for g in self.data["goals"] if g["id"] != gid]
        self.save_refresh()

    def on_goal_changed(self, item):
        g = find_by_id(self.data["goals"], item.data(Qt.ItemDataRole.UserRole))
        if g:
            g["done"] = item.checkState() == Qt.CheckState.Checked
            QTimer.singleShot(0, self.save_refresh)

    # --- projets
    def add_project(self):
        name, ok = QInputDialog.getText(self, self.t("new_project"), self.t("name"))
        if ok and name.strip():
            self.data["projects"].append({"id": new_id(), "name": name.strip(),
                                          "status": "in_progress", "progress": 0, "tasks": []})
            self.save_refresh()

    def open_project(self, pid):
        dlg = ProjectDialog(self, pid)
        dlg.exec()
        self.save_refresh()

    def project_menu(self, pid, global_pos):
        p = find_by_id(self.data["projects"], pid)
        if not p:
            return
        menu = QMenu(self)
        status_actions = {
            menu.addAction(self.t("in_progress")): "in_progress",
            menu.addAction(self.t("completed")): "completed",
            menu.addAction(self.t("stopped")): "stopped",
        }
        dele = menu.addAction(self.t("delete"))
        act = menu.exec(global_pos)
        if act in status_actions:
            p["status"] = status_actions[act]
            self.save_refresh()
        elif act is dele:
            self.data["projects"] = [x for x in self.data["projects"] if x["id"] != pid]
            self.save_refresh()

    # --- calendrier
    def add_event(self):
        dlg = EventDialog(self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            qd = self.calendar.selectedDate().toPython()
            self.data["events"].append({
                "id": new_id(), "date": qd.isoformat(),
                "time": dlg.time.time().toString("HH:mm"), "title": dlg.title.text().strip(),
            })
            self.save_refresh()

    def delete_event(self):
        it = self.ev_list.currentItem()
        if not it or it.data(Qt.ItemDataRole.UserRole) is None:
            return
        eid = it.data(Qt.ItemDataRole.UserRole)
        self.data["events"] = [e for e in self.data["events"] if e["id"] != eid]
        self.save_refresh()

    # --- documents
    def create_doc(self):
        dlg = NewDocDialog(self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            ed = DocEditor(self, dlg.name.text().strip(), dlg.kind.currentData(), dlg.desc.text().strip())
            ed.exec()

    def import_docs(self):
        paths, _ = QFileDialog.getOpenFileNames(self, self.t("add_doc"), "", self.t("doc_import_filter"))
        added = False
        for p in paths:
            src = Path(p)
            kind = src.suffix.lstrip(".").lower()
            if kind not in ("pdf", "docx", "pptx"):
                continue
            dest = DOCS_DIR / f"{new_id()}{src.suffix.lower()}"
            try:
                shutil.copy2(src, dest)
            except OSError as e:
                QMessageBox.warning(self, "", self.t("doc_error") + str(e))
                continue
            self.data["documents"].append({
                "id": new_id(), "name": src.stem, "desc": self.t("doc_imported") + today_iso(),
                "kind": kind, "path": str(dest),
            })
            added = True
        if added:
            self.save_refresh()

    def open_doc_id(self, did):
        d = find_by_id(self.data["documents"], did)
        if not d:
            return
        if not os.path.exists(d["path"]):
            QMessageBox.warning(self, "", self.t("doc_open_fail"))
            return
        try:
            os.startfile(d["path"])
        except OSError:
            QMessageBox.warning(self, "", self.t("doc_open_fail"))

    def remove_doc_id(self, did):
        d = find_by_id(self.data["documents"], did)
        if not d:
            return
        if QMessageBox.question(self, "", self.t("doc_delete_q"),
                                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No) \
                != QMessageBox.StandardButton.Yes:
            return
        try:
            p = Path(d["path"])
            if DOCS_DIR in p.resolve().parents:
                p.unlink()
        except OSError:
            pass
        self.data["documents"] = [x for x in self.data["documents"] if x["id"] != did]
        if self.doc_sel == did:
            self.doc_sel = None
        self.save_refresh()

    def remove_selected_doc(self):
        if self.doc_sel is None:
            return
        self.remove_doc_id(self.doc_sel)

    # --- notes
    def save_notes(self):
        self.data["notes"] = self.notes.toPlainText()
        save_data(self.data)

    # --- sauvegarde globale
    def save_refresh(self):
        save_data(self.data)
        self.refresh_all()

    # --- Gmail
    def load_mails(self):
        if self.gmail_worker and self.gmail_worker.isRunning():
            return
        self.mail_msg = self.t("loading")
        self.render_mails()
        self.gmail_worker = GmailWorker()
        self.gmail_worker.done.connect(self.on_mails)
        self.gmail_worker.error.connect(self.on_mail_error)
        self.gmail_worker.start()

    def on_mails(self, mails):
        self.mails = mails
        self.mail_msg = ""
        if hasattr(self, "mail_btn"):
            self.mail_btn.setText(self.t("refresh"))
        self.render_mails()

    def on_mail_error(self, msg):
        if "introuvable" in msg or "not found" in msg:
            self.mail_msg = self.t("missing_creds")
        else:
            self.mail_msg = self.t("gmail_error") + msg
        self.render_mails()

    def open_reply(self, item):
        idx = item.data(Qt.ItemDataRole.UserRole)
        if idx is None or idx >= len(self.mails):
            return
        mail = self.mails[idx]
        dlg = ReplyDialog(self, mail)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.mail_msg = self.t("sending")
            self.render_mails()
            self.send_worker = SendWorker(mail, dlg.body())
            self.send_worker.done.connect(self.on_sent)
            self.send_worker.error.connect(self.on_mail_error)
            self.send_worker.start()

    def on_sent(self):
        self.mail_msg = self.t("sent")
        self.render_mails()

    # --- Spotify : lecture en cours
    def sp_cmd(self, action):
        if not spotify_running():
            open_spotify()
            return
        threading.Thread(target=lambda: asyncio.run(spotify_control(action)), daemon=True).start()

    def on_now_playing(self, info):
        if not info:
            self._sp_base = None
            self._sp_key = None
            for v in self.np_views:
                v["title"].setText(self.t("nothing_playing"))
                v["artist"].setText("")
                v["bar"].setValue(0)
                v["time"].setText("0:00 / 0:00")
                v["art"].clear()
                v["art"].setText("♪")
            return
        self._sp_base = (info["pos"], info["end"], time.time(), info["playing"])
        key = info["title"] + "|" + info["artist"]
        changed = key != self._sp_key
        self._sp_key = key
        pm = QPixmap()
        has_art = bool(info["art"]) and pm.loadFromData(info["art"]) and not pm.isNull()
        for v in self.np_views:
            v["title"].setText(info["title"] or self.t("nothing_playing"))
            v["artist"].setText(info["artist"])
            if changed:
                if has_art:
                    v["art"].setText("")
                    v["art"].setPixmap(rounded(pm, 64, 12))
                else:
                    v["art"].clear()
                    v["art"].setText("♪")

    def tick(self):
        now = dt.datetime.now()
        for lab in self.clock_labels:
            lab.setText(now.strftime("%H:%M:%S"))
        if not self._sp_base:
            return
        pos, end, t0, playing = self._sp_base
        cur = pos + (time.time() - t0 if playing else 0)
        if end > 0:
            cur = min(cur, end)
        for v in self.np_views:
            if end > 0:
                v["bar"].setValue(int(cur / end * 1000))
            v["time"].setText(f"{mmss(cur)} / {mmss(end)}")

    # --- raccourcis
    def shortcut_icon(self, s):
        pm = None
        if s.get("icon") and os.path.exists(s["icon"]):
            pm = QPixmap(s["icon"])
        elif s["kind"] in ("app", "file") and os.path.exists(s["target"]):
            pm = QFileIconProvider().icon(QFileInfo(s["target"])).pixmap(64, 64)
        if pm is None or pm.isNull():
            return None
        return QIcon(rounded(pm, 36, 10))

    def add_shortcut(self):
        dlg = ShortcutDialog(self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.data["shortcuts"].append(dlg.result_shortcut())
            save_data(self.data)
            QTimer.singleShot(0, self.build_ui)

    def shortcut_menu(self, idx, btn, pos):
        menu = QMenu(self)
        act = menu.addAction(self.t("remove_shortcut"))
        if menu.exec(btn.mapToGlobal(pos)) is act:
            del self.data["shortcuts"][idx]
            save_data(self.data)
            QTimer.singleShot(0, self.build_ui)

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

    def open_brave(self):
        exe = find_browser("Brave")
        if exe:
            subprocess.Popen([exe])
        else:
            webbrowser.open("https://search.brave.com")

    # --- paramètres
    def open_settings(self):
        central = self.centralWidget()
        bg = blur_pixmap(central.grab(), 16)
        self.overlay = SettingsOverlay(self, central, bg)
        self.overlay.applied.connect(self.apply_settings)
        self.overlay.setGeometry(central.rect())
        self.overlay.show()
        self.overlay.raise_()

    def apply_settings(self, new):
        self.data["settings"].update(new)
        save_data(self.data)
        try:
            set_autostart(new["autostart"])
        except OSError as e:
            QMessageBox.warning(self, "", str(e))
        QTimer.singleShot(0, self.build_ui)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setWindowIcon(QIcon(str(ICON_FILE)))
    families = load_fonts()
    font = app.font()
    if families:
        font.setFamily(families[0])
    font.setPointSize(10)
    app.setFont(font)
    win = MainWindow()
    win.show()
    sys.exit(app.exec())