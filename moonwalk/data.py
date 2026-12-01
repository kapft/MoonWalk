# Data model, persistence, and related utilities.

from pathlib import Path
import datetime as dt
import json
import random
import tempfile
import time
import os
import shutil
from .config import DATA_FILE
from .themes import THEMES

DEFAULT_DATA = {
    "settings": {"theme": "obsidian", "lang": "fr", "autostart": False, "browser": "", "name": ""},
    "tasks": [],     # {id, text, done, pinned, created, done_at, color}
    "goals": [],     # {id, text, done}
    "projects": [],  # {id, name, status, progress, tasks: [{id, text, done, done_at}]}
    "events": [],    # {id, date, time, title}
    "calendar": {"mode": "month", "categories": {}, "filter": "", "notifications": {}},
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
        records = data.get(key)
        for i, it in enumerate(records if isinstance(records, list) else []):
            if not isinstance(it, dict):
                continue
            if "id" not in it:
                it["id"] = new_id() + i
            fixed.append(it)
        data[key] = fixed
    for event in data["events"]:
        if not isinstance(event.get("title"), str):
            event["title"] = ""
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
            if isinstance(saved, dict):
                for key, value in saved.items():
                    if isinstance(data.get(key), dict):
                        if isinstance(value, dict):
                            data[key].update(value)
                    else:
                        data[key] = value
        except (ValueError, OSError):
            pass
    return normalize_data(data)

def save_data(data):
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    if DATA_FILE.exists():
        try:
            if not isinstance(json.loads(DATA_FILE.read_text(encoding="utf-8")), dict):
                raise ValueError("Invalid save data")
        except ValueError:
            shutil.copy2(DATA_FILE, DATA_FILE.with_name(f"data-damaged-{time.time_ns()}.json"))
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=DATA_FILE.parent,
                                         delete=False) as temp:
            temp_path = Path(temp.name)
            json.dump(data, temp, ensure_ascii=False, indent=2)
            temp.flush()
            os.fsync(temp.fileno())
        temp_path.replace(DATA_FILE)
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)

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
