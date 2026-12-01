"""MoonWalk planner, navigation and event actions."""

import calendar
import datetime as dt
from copy import deepcopy
from pathlib import Path

from PySide6.QtCore import QDate, QLocale, QTimer, Qt
from PySide6.QtGui import QColor, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QColorDialog, QComboBox, QDialog, QFileDialog, QFormLayout, QFrame, QHBoxLayout,
    QInputDialog, QLabel, QLineEdit, QListWidget, QListWidgetItem, QMenu, QMessageBox,
    QPushButton, QScrollArea, QSizePolicy, QSplitter, QVBoxLayout, QWidget,
)

from .calendar_view import CalendarCanvas
from .data import new_id, save_data
from .planner_data import CATEGORIES, clock_text, event_minutes, occurrences
from .planner_editor import PlannerEditor, date_field, dialog_buttons


class Planner(QWidget):
    def __init__(self, win):
        super().__init__()
        self.win = win
        self.theme = win.theme()
        self.locale = QLocale("fr_FR" if win.lang() == "fr" else "en_GB")
        self.short_format = QLocale.FormatType.ShortFormat
        self.settings = win.data["calendar"]
        try:
            self.date = dt.date.fromisoformat(self.settings.get("selected", ""))
        except (ValueError, TypeError):
            self.date = dt.date.today()
        self.undo_change = None
        self.signature = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        toolbar = QHBoxLayout()
        layout.addLayout(toolbar)
        for arrow, delta in (("‹", -1), ("›", 1)):
            button = QPushButton(arrow)
            button.setFixedWidth(35)
            button.setAccessibleName(self.t("previous" if delta < 0 else "next"))
            button.clicked.connect(lambda checked=False, step=delta: self.navigate(step))
            toolbar.addWidget(button)
        self.button(toolbar, "today", lambda: self.select_date(dt.date.today(), True))
        self.heading = QLabel()
        self.heading.setStyleSheet("font-size: 23px; font-weight: 700;")
        self.heading.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        toolbar.addWidget(self.heading, 1)
        self.mode = QComboBox()
        for mode in ("month", "week", "day"):
            self.mode.addItem(self.t(mode), mode)
        self.mode.setCurrentIndex(max(0, self.mode.findData(self.settings.get("mode"))))
        toolbar.addWidget(self.mode)
        self.button(toolbar, "add_event", lambda: self.create_event(self.date, 540), accent=True)
        self.undo_button = self.button(toolbar, "undo", self.undo)
        self.undo_button.setEnabled(False)
        shortcut = QShortcut(QKeySequence.StandardKey.Undo, self)
        shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        shortcut.activated.connect(self.undo)

        filters = QHBoxLayout()
        layout.addLayout(filters)
        self.search = QLineEdit()
        self.search.setPlaceholderText(self.t("search"))
        self.search.setClearButtonEnabled(True)
        filters.addWidget(self.search, 1)
        self.filter = QComboBox()
        self.load_categories()
        filters.addWidget(self.filter)
        self.button(filters, "new_category", self.add_category)
        options = QPushButton("⋯")
        options.setAccessibleName(self.t("calendar_options"))
        menu = QMenu(options)
        menu.addAction(self.t("import_ics"), self.import_ics)
        menu.addAction(self.t("export_ics"), self.export_ics)
        options.setMenu(menu)
        filters.addWidget(options)

        self.splitter = QSplitter()
        self.splitter.setChildrenCollapsible(False)
        layout.addWidget(self.splitter, 1)
        self.month = CalendarCanvas(self, month=True)
        self.month.setMinimumWidth(340)
        self.splitter.addWidget(self.month)
        side = QFrame()
        side.setObjectName("card")
        side.setMinimumWidth(230)
        panel = QVBoxLayout(side)
        bar = QHBoxLayout()
        self.date_label = QLabel()
        self.date_label.setObjectName("title")
        self.date_label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        bar.addWidget(self.date_label, 1)
        self.clock = QLabel()
        self.clock.setObjectName("muted")
        bar.addWidget(self.clock)
        panel.addLayout(bar)
        self.win.clock_labels.append(self.clock)
        self.count_label = QLabel()
        self.count_label.setObjectName("muted")
        panel.addWidget(self.count_label)
        self.agenda_header = CalendarCanvas(self, header=True)
        header_scroll = QScrollArea()
        header_scroll.setWidgetResizable(True)
        header_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        header_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        header_scroll.setWidget(self.agenda_header)
        panel.addWidget(header_scroll)
        self.header_scroll = header_scroll
        self.agenda = CalendarCanvas(self)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOn)
        self.scroll.setWidget(self.agenda)
        panel.addWidget(self.scroll, 1)
        panel.addWidget(QLabel(self.t("upcoming")))
        self.upcoming = QListWidget()
        self.upcoming.setMaximumHeight(98)
        self.upcoming.itemActivated.connect(self.open_upcoming)
        panel.addWidget(self.upcoming)
        self.splitter.addWidget(side)
        self.splitter.setStretchFactor(0, 3)
        self.splitter.setStretchFactor(1, 2)
        self.splitter.setSizes([620, 360])
        for canvas in (self.month, self.agenda_header, self.agenda):
            canvas.selected.connect(self.select_date)
            canvas.create.connect(self.create_event)
            canvas.edit.connect(self.edit_event)
            canvas.menu.connect(self.event_menu)
            canvas.move_event.connect(self.move_event)
        self.mode.currentIndexChanged.connect(self.change_mode)
        self.filter.currentIndexChanged.connect(self.change_filter)
        self.search.textChanged.connect(lambda: self.refresh(force=True))
        self.minute_timer = QTimer(self)
        self.minute_timer.timeout.connect(self.agenda.update)
        self.minute_timer.start(15000)
        self.refresh(force=True, jump=True)

    def t(self, key):
        if key == "add_event":
            return self.win.t(key)
        return self.win.t("cal_" + key)

    def button(self, layout, key, callback, accent=False):
        button = QPushButton(self.t(key))
        if accent:
            button.setObjectName("accent")
        button.clicked.connect(callback)
        layout.addWidget(button)
        return button

    def categories(self):
        custom = self.settings.get("categories")
        return {**CATEGORIES, **(custom if isinstance(custom, dict) else {})}

    def category_name(self, key):
        return self.t(key) if key in CATEGORIES else key

    def event_color(self, event):
        color = QColor(event.get("color") or self.categories().get(event.get("category"), self.theme["accent"]))
        return color if color.isValid() else QColor(self.theme["accent"])

    def load_categories(self):
        self.filter.blockSignals(True)
        self.filter.clear()
        self.filter.addItem(self.t("all_categories"), "")
        for key in self.categories():
            self.filter.addItem(self.category_name(key), key)
        self.filter.setCurrentIndex(max(0, self.filter.findData(self.settings.get("filter", ""))))
        self.filter.blockSignals(False)

    def add_category(self):
        title, ok = QInputDialog.getText(self, self.t("new_category"), self.t("category"))
        title = title.strip()
        if not ok or not title:
            return
        if any(title.casefold() == self.category_name(key).casefold() for key in self.categories()):
            QMessageBox.information(self, self.t("new_category"), self.t("category_exists"))
            return
        color = QColorDialog.getColor(QColor(self.theme["accent"]), self)
        if color.isValid():
            if not isinstance(self.settings.get("categories"), dict):
                self.settings["categories"] = {}
            self.settings["categories"][title] = color.name()
            self.load_categories()
            self.persist()

    def persist(self):
        try:
            save_data(self.win.data)
        except (OSError, ValueError) as error:
            QMessageBox.warning(self, self.win.t("nav_calendar"), str(error))
            return False
        return True

    def change_mode(self):
        self.settings["mode"] = self.mode.currentData()
        self.persist()
        self.refresh(force=True, jump=True)

    def change_filter(self):
        self.settings["filter"] = self.filter.currentData()
        self.persist()
        self.refresh(force=True)

    def select_date(self, date, jump=False):
        if date == self.date and not jump:
            return
        self.date = date
        self.settings["selected"] = date.isoformat()
        self.persist()
        self.refresh(force=True, jump=True)

    def navigate(self, step):
        mode = self.mode.currentData()
        if mode == "month":
            date = QDate(self.date.year, self.date.month, self.date.day).addMonths(step).toPython()
        else:
            date = self.date + dt.timedelta(days=step * (7 if mode == "week" else 1))
        self.select_date(date)

    def filtered_records(self):
        selected = self.filter.currentData()
        query = self.search.text().strip().casefold()
        records = list(self.win.data["events"])
        records.extend({
            "id": task["id"], "title": f"{self.t('task')} · {task['text']}", "date": task["due"],
            "all_day": True, "color": task.get("color"), "category": "other", "_task": True,
        } for task in self.win.data["tasks"] if task.get("due"))
        return [record for record in records
                if (not selected or record.get("category", "personal") == selected)
                and (not query or query in f"{record['title']} {record.get('description', '')}".casefold())]

    def localized_date(self, date, pattern):
        return self.locale.toString(QDate(date.year, date.month, date.day), pattern)

    def refresh(self, force=False, jump=False):
        records = self.filtered_records()
        signature = deepcopy(records)
        if not force and signature == self.signature:
            return
        self.signature = signature
        mode = self.mode.currentData()
        self.month.setVisible(mode == "month")
        if mode == "month":
            weeks = calendar.Calendar().monthdatescalendar(self.date.year, self.date.month)
            month_days = [day for week in weeks for day in week]
            self.month.set_dates(month_days, self.entries(month_days, records))
            heading = self.localized_date(self.date, "MMMM yyyy").capitalize()
        days = [self.date]
        if mode == "week":
            monday = self.date - dt.timedelta(days=self.date.weekday())
            days = [monday + dt.timedelta(days=offset) for offset in range(7)]
            heading = f"{self.localized_date(days[0], 'd MMM')} – {self.localized_date(days[-1], 'd MMM yyyy')}"
        elif mode == "day":
            heading = self.localized_date(self.date, "d MMMM yyyy")
        self.heading.setText(heading)
        self.heading.setToolTip(heading)
        self.date_label.setText(self.localized_date(self.date, "dddd d MMMM").capitalize())
        self.date_label.setToolTip(self.date_label.text())
        entries = self.entries(days, records)
        self.agenda_header.set_dates(days, entries)
        self.header_scroll.setFixedHeight(min(110, self.agenda_header.height()))
        self.header_scroll.setViewportMargins(0, 0, self.scroll.verticalScrollBar().sizeHint().width(), 0)
        self.agenda.set_dates(days, entries)
        count = sum(not event.get("_task") for event in entries.get(self.date, []))
        self.count_label.setText(self.t("event_count").format(count=count))
        self.refresh_upcoming(records)
        if jump:
            now = dt.datetime.now()
            minute = now.hour * 60 + now.minute if self.date == now.date() else 480
            position = self.agenda.top + minute * self.agenda.hour_height // 60 - 55
            QTimer.singleShot(0, lambda: self.scroll.verticalScrollBar().setValue(max(0, position)))

    def entries(self, days, records):
        entries = {}
        for day, event in occurrences(records, days[0], days[-1]):
            entries.setdefault(day, []).append(event)
        return entries

    def refresh_upcoming(self, records):
        self.upcoming.clear()
        now = dt.datetime.now()
        future = occurrences(records, now.date(), now.date() + dt.timedelta(days=365))
        minute = now.hour * 60 + now.minute
        shown = 0
        for day, event in future:
            start, end = event_minutes(event)
            if day == now.date() and not event.get("all_day") and end <= minute:
                continue
            time = self.t("all_day") if event.get("all_day") else clock_text(start)
            item = QListWidgetItem(f"{self.localized_date(day, 'd MMM')}  ·  {time}  ·  {event['title']}")
            item.setData(Qt.ItemDataRole.UserRole, (day, event["id"], bool(event.get("_task"))))
            self.upcoming.addItem(item)
            shown += 1
            if shown >= 20:
                break

    def open_upcoming(self, item):
        day, event_id, is_task = item.data(Qt.ItemDataRole.UserRole)
        self.select_date(day)
        if not is_task:
            event = next((event for event in self.win.data["events"] if event["id"] == event_id), None)
            if event is not None:
                self.edit_event(event, day)

    def change_records(self, records, undo=None):
        previous = self.win.data["events"]
        self.win.data["events"] = records
        if not self.persist():
            self.win.data["events"] = previous
            return False
        if undo is not None:
            self.undo_change = undo
        self.undo_button.setEnabled(self.undo_change is not None)
        self.refresh(force=True)
        return True

    def create_event(self, day, minute):
        editor = PlannerEditor(self, day, minute)
        if editor.exec() == QDialog.DialogCode.Accepted:
            editor.record["id"] = new_id()
            if self.change_records([*self.win.data["events"], editor.record]):
                self.select_date(dt.date.fromisoformat(editor.record["date"]))

    def replace_event(self, source, replacement, undo=False):
        return self.change_records([
            replacement if event["id"] == source["id"] else event for event in self.win.data["events"]
        ], ("move", source, replacement) if undo else None)

    def edit_event(self, event, day):
        origin = dt.date.fromisoformat(event["date"])
        editor = PlannerEditor(self, origin, 540, event)
        if event.get("repeat") not in (None, "none"):
            editor.setWindowTitle(f"{editor.windowTitle()} · {self.t('series')}")
        if editor.exec() == QDialog.DialogCode.Accepted:
            self.replace_event(event, {**event, **editor.record},
                               editor.record["date"] != event["date"] or editor.record["time"] != event.get("time"))

    def event_menu(self, event, day, position):
        menu = QMenu(self)
        menu.addAction(self.win.t("edit_event"), lambda: self.edit_event(event, day))
        menu.addAction(self.t("duplicate"), lambda: self.duplicate_event(event, day))
        menu.addAction(self.win.t("delete"), lambda: self.delete_event(event))
        menu.exec(position)

    def duplicate_event(self, event, day):
        dialog = QDialog(self)
        dialog.setWindowTitle(self.t("duplicate"))
        form = QFormLayout(dialog)
        date = date_field(self, day)
        form.addRow(self.t("date"), date)
        form.addRow(dialog_buttons(dialog, self))
        if dialog.exec() == QDialog.DialogCode.Accepted:
            copy = {**event, "id": new_id(), "date": date.date().toString("yyyy-MM-dd"), "repeat": "none"}
            copy.pop("uid", None)
            self.change_records([*self.win.data["events"], copy])

    def delete_event(self, event):
        message = self.t("confirm_delete").format(title=event["title"])
        if event.get("repeat") not in (None, "none"):
            message += "\n" + self.t("series")
        if QMessageBox.question(self, self.win.t("delete"), message) == QMessageBox.StandardButton.Yes:
            self.change_records([record for record in self.win.data["events"] if record["id"] != event["id"]],
                                ("delete", event, None))

    def move_event(self, event, source, target, minute, resizing):
        start, end = event_minutes(event)
        origin = dt.date.fromisoformat(event["date"])
        moved_date = origin if resizing else origin + (target - source)
        if resizing:
            end = max(start + 1, minute)
        elif minute >= 0:
            duration = end - start
            start = min(minute, 1440 - duration)
            end = start + duration
        updated = {**event, "date": moved_date.isoformat(), "time": clock_text(start), "end": clock_text(end)}
        if (moved_date, start, end) == (origin, *event_minutes(event)):
            return
        if event.get("repeat") not in (None, "none"):
            if QMessageBox.question(self, self.win.t("edit_event"), self.t("series")) != QMessageBox.StandardButton.Yes:
                return
        self.replace_event(event, updated, True)

    def undo(self):
        if self.undo_change is None:
            return
        action, original, moved = self.undo_change
        records = self.win.data["events"]
        if action == "delete":
            updated = [*records, original]
        else:
            keys = [key for key in ("date", "time", "end") if original.get(key) != moved.get(key)]
            updated = [
                {**record, **{key: original.get(key) for key in keys if record.get(key) == moved.get(key)}}
                if record["id"] == original["id"] else record for record in records
            ]
        if self.change_records(updated):
            self.undo_change = None
            self.undo_button.setEnabled(False)

    def import_ics(self):
        from .planner_ics import read_calendar
        filename, _ = QFileDialog.getOpenFileName(
            self, self.t("import_ics"), "", "iCalendar (*.ics)", options=QFileDialog.Option.DontUseNativeDialog
        )
        if filename:
            try:
                existing = {event.get("uid") or f"{event['id']}@moonwalk" for event in self.win.data["events"]}
                records, skipped = read_calendar(Path(filename), existing)
                if records and not self.change_records([*self.win.data["events"], *records]):
                    return
                QMessageBox.information(self, self.t("import_ics"),
                                        self.t("import_result").format(count=len(records), skipped=skipped))
            except (OSError, ValueError, KeyError, TypeError) as error:
                QMessageBox.warning(self, self.t("import_ics"), str(error))

    def export_ics(self):
        from .planner_ics import write_calendar
        filename, _ = QFileDialog.getSaveFileName(
            self, self.t("export_ics"), "MoonWalk.ics", "iCalendar (*.ics)",
            options=QFileDialog.Option.DontUseNativeDialog
        )
        if filename:
            try:
                write_calendar(Path(filename), self.win.data["events"])
            except (OSError, ValueError, TypeError) as error:
                QMessageBox.warning(self, self.t("export_ics"), str(error))
