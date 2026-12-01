# Document cards and task rows.

from PySide6.QtWidgets import QCheckBox
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QColorDialog
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QFrame
from PySide6.QtWidgets import QHBoxLayout
from PySide6.QtWidgets import QLabel
from PySide6.QtWidgets import QMenu
from PySide6.QtWidgets import QMessageBox
from PySide6.QtWidgets import QVBoxLayout
from PySide6.QtCore import Qt
import os
from .config import BLUE, DEFAULT_TASK_COLOR, DOC_COLORS
from .data import find_by_id, fmt_date
from .icons import bright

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
