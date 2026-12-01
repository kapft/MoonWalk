"""Planner event editor and date picker."""

from PySide6.QtCore import QDate, QTime
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QCheckBox, QColorDialog, QComboBox, QDateEdit, QDialog, QDialogButtonBox,
    QFormLayout, QLineEdit, QMessageBox, QPlainTextEdit, QPushButton, QSpinBox, QTimeEdit,
)

from .planner_data import REPEATS, clock_minutes, clock_text, event_minutes


def date_field(planner, date):
    field = QDateEdit(QDate(date.year, date.month, date.day))
    field.setLocale(planner.locale)
    field.setCalendarPopup(True)
    field.calendarWidget().setLocale(planner.locale)
    return field


def dialog_buttons(dialog, planner):
    buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
    buttons.button(QDialogButtonBox.StandardButton.Save).setText(planner.win.t("save"))
    buttons.button(QDialogButtonBox.StandardButton.Cancel).setText(planner.win.t("cancel"))
    buttons.accepted.connect(dialog.accept)
    buttons.rejected.connect(dialog.reject)
    return buttons


class PlannerEditor(QDialog):
    def __init__(self, planner, date, minute, event=None):
        super().__init__(planner)
        self.planner = planner
        t = planner.t
        self.setLocale(planner.locale)
        self.setMinimumWidth(420)
        self.setWindowTitle(planner.win.t("edit_event" if event else "add_event"))
        form = QFormLayout(self)
        record = event or {}
        original_start, original_end = event_minutes(record)
        start = original_start if event else max(0, minute)
        end = original_end if event else min(1440, start + 60)
        self.title = QLineEdit(record.get("title", ""))
        self.description = QPlainTextEdit(record.get("description", ""))
        self.description.setMaximumHeight(65)
        self.date = date_field(planner, date)
        self.all_day = QCheckBox()
        self.all_day.setChecked(record.get("all_day", minute < 0))
        self.start = QTimeEdit(QTime(start // 60, start % 60))
        self.start.setDisplayFormat("HH:mm")
        self.end = QLineEdit(clock_text(end))
        self.end.setPlaceholderText("HH:mm")
        self.all_day.toggled.connect(self.start.setDisabled)
        self.all_day.toggled.connect(self.end.setDisabled)
        self.start.setDisabled(self.all_day.isChecked())
        self.end.setDisabled(self.all_day.isChecked())

        self.category = QComboBox()
        for key in planner.categories():
            self.category.addItem(planner.category_name(key), key)
        self.category.setCurrentIndex(max(0, self.category.findData(record.get("category", "personal"))))
        self.color = record.get("color", "")
        self.color_button = QPushButton()
        self.color_button.clicked.connect(self.choose_color)
        self.refresh_color()
        self.location = QLineEdit(record.get("location", ""))
        self.link = QLineEdit(record.get("link", ""))
        self.reminder = QComboBox()
        self.reminder.setToolTip(t("reminder_running"))
        self.reminder.addItem(t("none"), None)
        self.reminder.addItem(t("at_start"), 0)
        for value in (5, 10, 15, 30, 60, 1440):
            self.reminder.addItem(t("minutes").format(count=value), value)
        self.reminder.addItem(t("custom"), -1)
        reminder = record.get("reminder")
        index = self.reminder.findData(reminder)
        self.reminder.setCurrentIndex(index if index >= 0 else self.reminder.count() - 1)
        self.custom = QSpinBox()
        self.custom.setRange(1, 525600)
        self.custom.setValue(reminder if isinstance(reminder, int) and reminder > 0 else 20)
        self.custom.setVisible(index < 0)
        self.reminder.currentIndexChanged.connect(lambda: self.custom.setVisible(self.reminder.currentData() == -1))
        self.repeat = QComboBox()
        for key in REPEATS:
            self.repeat.addItem(t(key), key)
        self.repeat.setCurrentIndex(max(0, self.repeat.findData(record.get("repeat", "none"))))

        form.addRow(planner.win.t("event_title"), self.title)
        for key in ("description", "date", "all_day", "start", "end", "category", "location", "link", "reminder"):
            form.addRow(t(key), getattr(self, key))
        form.insertRow(7, t("color"), self.color_button)
        form.addRow(self.custom)
        form.addRow(t("repeat"), self.repeat)
        form.addRow(dialog_buttons(self, planner))
        self.title.setFocus()

    def choose_color(self):
        picked = QColorDialog.getColor(QColor(self.color or self.planner.categories()[self.category.currentData()]),
                                       self, options=QColorDialog.ColorDialogOption.DontUseNativeDialog)
        if picked.isValid():
            self.color = picked.name()
            self.refresh_color()

    def refresh_color(self):
        self.color_button.setText(self.color or self.planner.t("category_color"))
        self.color_button.setStyleSheet(f"border-left: 5px solid {QColor(self.color).name()};" if self.color else "")

    def accept(self):
        start = self.start.time().toString("HH:mm")
        end = clock_minutes(self.end.text().strip(), -1)
        all_day = self.all_day.isChecked()
        if not self.title.text().strip() or (not all_day and end <= clock_minutes(start)):
            QMessageBox.warning(self, self.windowTitle(), self.planner.t("invalid_event"))
            return
        reminder = self.reminder.currentData()
        self.record = {
            "title": self.title.text().strip(), "description": self.description.toPlainText().strip(),
            "date": self.date.date().toString("yyyy-MM-dd"), "time": "00:00" if all_day else start,
            "end": "24:00" if all_day else clock_text(end), "all_day": all_day,
            "category": self.category.currentData(), "color": self.color,
            "location": self.location.text().strip(), "link": self.link.text().strip(),
            "reminder": self.custom.value() if reminder == -1 else reminder, "repeat": self.repeat.currentData(),
        }
        super().accept()
