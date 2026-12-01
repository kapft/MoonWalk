"""Desktop reminders while MoonWalk is running."""

import datetime as dt

from PySide6.QtCore import QObject, QTimer
from PySide6.QtWidgets import QSystemTrayIcon

from .data import save_data
from .planner_data import clock_text, event_minutes, occurrences


def due_reminders(events, now, sent):
    for event in events:
        lead = event.get("reminder")
        if type(lead) is not int or not 0 <= lead <= 525600:
            continue
        horizon = now + dt.timedelta(minutes=lead)
        for day, record in occurrences([event], now.date() - dt.timedelta(days=1), horizon.date()):
            start = 0 if record.get("all_day") else event_minutes(record)[0]
            begins = dt.datetime.combine(day, dt.time()) + dt.timedelta(minutes=start)
            deadline = begins + dt.timedelta(minutes=10)
            key = f"{record['id']}:{day.isoformat()}"
            if begins - dt.timedelta(minutes=lead) <= now < deadline and key not in sent:
                yield key, day, start, record


class PlannerReminders(QObject):
    def __init__(self, win):
        super().__init__(win)
        self.win = win
        self.tray = QSystemTrayIcon(win.windowIcon(), self)
        self.tray.setToolTip("MoonWalk")
        self.tray.activated.connect(self.open_window)
        self.tray.messageClicked.connect(win.showNormal)
        if QSystemTrayIcon.isSystemTrayAvailable() and QSystemTrayIcon.supportsMessages():
            self.tray.show()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.check)
        self.timer.start(15000)
        QTimer.singleShot(1000, self.check)

    def open_window(self, reason):
        if reason in (QSystemTrayIcon.ActivationReason.Trigger, QSystemTrayIcon.ActivationReason.DoubleClick):
            self.win.showNormal()
            self.win.raise_()
            self.win.activateWindow()

    def check(self):
        if not self.tray.isVisible():
            return
        settings = self.win.data["calendar"]
        old = settings.get("notifications")
        sent = old if isinstance(old, dict) else {}
        now = dt.datetime.now()
        due = list(due_reminders(self.win.data["events"], now, sent))
        if not due:
            return
        cutoff = (now.date() - dt.timedelta(days=35)).isoformat()
        updated = {key: day for key, day in sent.items() if isinstance(day, str) and day >= cutoff}
        updated.update((key, day.isoformat()) for key, day, _, _ in due)
        settings["notifications"] = updated
        try:
            save_data(self.win.data)
        except (OSError, ValueError):
            settings["notifications"] = old
            return
        lines = [f"{self.win.t('cal_all_day') if item.get('all_day') else clock_text(start)}  {item['title']}"
                 for _, _, start, item in due]
        self.tray.showMessage("MoonWalk · " + self.win.t("cal_reminder"), "\n".join(lines),
                              QSystemTrayIcon.MessageIcon.Information, 10000)
