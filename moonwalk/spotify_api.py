# Spotify access, Windows SMTC, and playback workers.

from PySide6.QtCore import QThread
from PySide6.QtCore import Signal
import asyncio
import json
import re
import urllib.parse
import urllib.request
from .windows_tools import spotify_info

def parse_track_id(text):
    m = re.search(r"track[/:]([A-Za-z0-9]{22})", text)
    if m:
        return m.group(1)
    t = text.strip()
    if re.fullmatch(r"[A-Za-z0-9]{22}", t):
        return t
    return None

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
