# Windows integrations: Spotify, applications, browsers, and autostart.

from pathlib import Path
import asyncio
import os
import subprocess
import sys
import webbrowser
import winreg
from .config import APP_DIR, RUN_KEY, RUN_NAME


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


def play_track(track_id):
    try:
        os.startfile(f"spotify:track:{track_id}")
    except OSError:
        webbrowser.open(f"https://open.spotify.com/track/{track_id}")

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
        app_script = APP_DIR / "app.py"
        cmd = f'"{runner}" "{app_script}"'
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
