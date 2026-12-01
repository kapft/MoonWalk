# Application dialogs and settings overlay.

from pathlib import Path
from PySide6.QtWidgets import QCheckBox
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QColorDialog
from PySide6.QtWidgets import QComboBox
from PySide6.QtWidgets import QDialog
from PySide6.QtWidgets import QDialogButtonBox
from PySide6.QtWidgets import QFileDialog
from PySide6.QtWidgets import QFormLayout
from PySide6.QtWidgets import QFrame
from PySide6.QtWidgets import QHBoxLayout
from PySide6.QtWidgets import QInputDialog
from PySide6.QtWidgets import QLabel
from PySide6.QtWidgets import QLineEdit
from PySide6.QtWidgets import QListWidget
from PySide6.QtWidgets import QListWidgetItem
from PySide6.QtWidgets import QMessageBox
from PySide6.QtGui import QPainter
from PySide6.QtWidgets import QPushButton
from PySide6.QtWidgets import QTextEdit
from PySide6.QtWidgets import QVBoxLayout
from PySide6.QtWidgets import QWidget
from PySide6.QtCore import Qt
from PySide6.QtCore import Signal
import datetime as dt
from .config import DEFAULT_TASK_COLOR, DOCS_DIR
from .data import find_by_id, new_id, project_progress, today_iso, week_counts
from .documents import write_doc
from .themes import THEMES
from .widgets import Ring, ThemeTile, WeeklyChart
from .windows_tools import BROWSERS, scan_start_menu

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
