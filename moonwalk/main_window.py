# Main window, pages, and interface logic.

from pathlib import Path
from PySide6.QtWidgets import QApplication
from PySide6.QtWidgets import QCheckBox
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QComboBox
from PySide6.QtWidgets import QDialog
from PySide6.QtCore import QEasingCurve
from PySide6.QtWidgets import QFileDialog
from PySide6.QtWidgets import QFileIconProvider
from PySide6.QtWidgets import QFormLayout
from PySide6.QtCore import QFileInfo
from PySide6.QtCore import QLibraryInfo, QTranslator
from PySide6.QtWidgets import QFrame
from PySide6.QtWidgets import QGraphicsOpacityEffect
from PySide6.QtWidgets import QGridLayout
from PySide6.QtWidgets import QHBoxLayout
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QInputDialog
from PySide6.QtWidgets import QLabel
from PySide6.QtWidgets import QLineEdit
from PySide6.QtWidgets import QListWidget
from PySide6.QtWidgets import QListWidgetItem
from PySide6.QtWidgets import QMainWindow
from PySide6.QtWidgets import QMenu
from PySide6.QtWidgets import QMessageBox
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QProgressBar
from PySide6.QtCore import QPropertyAnimation
from PySide6.QtWidgets import QPushButton
from PySide6.QtWidgets import QScrollArea
from PySide6.QtCore import QSize
from PySide6.QtWidgets import QSizePolicy
from PySide6.QtWidgets import QStackedWidget
from PySide6.QtWidgets import QTextEdit
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QVBoxLayout
from PySide6.QtWidgets import QWidget
from PySide6.QtCore import Qt
import asyncio
import datetime as dt
import os
import shutil
import subprocess
import threading
import time
import webbrowser
from .cards import DocCard, TaskRow
from .config import DOCS_DIR, ICON_FILE, TOKEN_FILE, VERSION
from .data import find_by_id, load_data, new_id, parse_date, project_progress, save_data, today_iso, week_counts
from .dialogs import DocEditor, NewDocDialog, NewTaskDialog, ProjectDialog, ReplyDialog, SettingsOverlay, ShortcutDialog
from .gmail import GmailWorker, SendWorker
from .i18n import T
from .icons import blur_pixmap, draw_icon, mmss, rounded
from .planner import Planner
from .planner_editor import date_field, dialog_buttons
from .planner_reminders import PlannerReminders
from .spotify_api import ArtWorker, NowPlayingWorker, TrackWorker, parse_track_id
from .themes import THEMES, make_qss
from .widgets import Ring, WeeklyChart, clear_layout
from .windows_tools import find_browser, open_spotify, play_track, set_autostart, spotify_control, spotify_running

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
        self.planner_reminders = PlannerReminders(self)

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
        app = QApplication.instance()
        if hasattr(self, "qt_translation"):
            app.removeTranslator(self.qt_translation)
            self.qt_translation.deleteLater()
        self.qt_translation = QTranslator(self)
        if self.lang() == "fr" and self.qt_translation.load(
            "qtbase_fr", QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)
        ):
            app.installTranslator(self.qt_translation)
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
        self.planner = Planner(self)
        return self.planner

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
        self.planner.refresh()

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
        schedule = menu.addAction(self.t("cal_schedule_task"))
        dele = menu.addAction(self.t("delete_forever"))
        act = menu.exec(global_pos)
        if act is pin:
            t["pinned"] = not t.get("pinned", False)
            QTimer.singleShot(0, self.save_refresh)
        elif act is edit:
            self.edit_task(tid)
        elif act is schedule:
            self.schedule_task(t)
        elif act is dele:
            self.data["tasks"] = [x for x in self.data["tasks"] if x["id"] != tid]
            QTimer.singleShot(0, self.save_refresh)

    def schedule_task(self, task):
        dialog = QDialog(self)
        dialog.setWindowTitle(self.t("cal_schedule_task"))
        form = QFormLayout(dialog)
        day = date_field(self.planner, parse_date(task.get("due")) or self.planner.date)
        enabled = QCheckBox(self.t("cal_schedule_task"))
        enabled.setChecked(True)
        day.setEnabled(enabled.isChecked())
        enabled.toggled.connect(day.setEnabled)
        form.addRow(enabled)
        form.addRow(self.t("cal_planned_date"), day)
        form.addRow(dialog_buttons(dialog, self.planner))
        if dialog.exec() == QDialog.DialogCode.Accepted:
            task["due"] = day.date().toString("yyyy-MM-dd") if enabled.isChecked() else None
            self.save_refresh()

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
