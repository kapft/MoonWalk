"""Painted month grid and timed agenda with shared event interactions."""

import datetime as dt

from PySide6.QtCore import QDate, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QPainter
from PySide6.QtWidgets import QApplication, QWidget

from .planner_data import clock_text, event_minutes, place_events


class CalendarCanvas(QWidget):
    selected = Signal(object)
    create = Signal(object, int)
    edit = Signal(object, object)
    menu = Signal(object, object, object)
    move_event = Signal(object, object, object, int, bool)
    hour_height = 72
    gutter = 54

    def __init__(self, planner, month=False, header=False):
        super().__init__()
        self.planner = planner
        self.month = month
        self.header = header
        self.days = []
        self.entries = {}
        self.hits = []
        self.cells = []
        self.drag = None
        self.preview = None
        self.setMouseTracking(True)
        self.top = 10
        self.setMinimumHeight(390 if month else 24 * self.hour_height + 30)

    def set_dates(self, days, entries):
        self.days, self.entries = days, entries
        if self.header:
            count = max((sum(bool(event.get("all_day")) for event in entries.get(day, []))
                         for day in days), default=0)
            self.setFixedHeight(33 + max(1, count) * 24)
        self.update()

    def paintEvent(self, event):
        if not self.days:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        theme = self.planner.theme
        painter.fillRect(self.rect(), QColor(theme["input"]))
        self.hits, self.cells = [], []
        if self.month:
            self.paint_month(painter)
        elif self.header:
            self.paint_header(painter)
        else:
            self.paint_agenda(painter)
        if self.preview is not None:
            painter.setPen(QColor(theme["accent"]))
            painter.drawRoundedRect(self.preview, 5, 5)
        painter.end()

    def label(self, painter, rect, value, color, size=12, bold=False):
        font = QFont(self.font())
        font.setPixelSize(size)
        font.setBold(bold)
        painter.setFont(font)
        painter.setPen(QColor(color))
        text = painter.fontMetrics().elidedText(value, Qt.TextElideMode.ElideRight, max(0, int(rect.width())))
        painter.drawText(rect, Qt.AlignmentFlag.AlignVCenter, text)

    def card(self, painter, rect, day, event, timed=False):
        color = self.planner.event_color(event)
        theme = self.planner.theme
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(theme["card2"]))
        painter.drawRoundedRect(rect, 5, 5)
        painter.setBrush(color)
        painter.drawRoundedRect(QRectF(rect.x(), rect.y(), 3, rect.height()), 1, 1)
        caption = event["title"]
        if not event.get("all_day"):
            start, end = event_minutes(event)
            interval = clock_text(start)
            if timed and rect.height() >= 32:
                self.label(painter, rect.adjusted(7, 2, -4, 2 - rect.height() + 15),
                           f"{interval}–{clock_text(end)}", theme["text"], 10)
                self.label(painter, rect.adjusted(7, 16, -4, 0), caption, theme["text"], 12, True)
            else:
                self.label(painter, rect.adjusted(7, 0, -4, 0),
                           f"{interval}  {caption}", theme["text"], 11)
        else:
            self.label(painter, rect.adjusted(7, 0, -4, 0), caption, theme["text"], 11)
        self.hits.append((rect, day, event, timed))

    def paint_month(self, painter):
        theme = self.planner.theme
        today = dt.date.today()
        column = self.width() / 7
        row = (self.height() - 28) / (len(self.days) // 7)
        for index, day in enumerate(self.days[:7]):
            self.label(painter, QRectF(index * column + 8, 0, column - 12, 28),
                       self.planner.locale.dayName(day.isoweekday(), self.planner.short_format),
                       theme["muted"], 12, True)
        for index, day in enumerate(self.days):
            rect = QRectF(index % 7 * column, 28 + index // 7 * row, column, row)
            self.cells.append((rect, day))
            selected = day == self.planner.date
            painter.setBrush(QColor(theme["card2"] if selected else theme["card"]))
            painter.setPen(QColor(theme["accent"] if selected else theme["border"]))
            painter.drawRoundedRect(rect.adjusted(1, 1, -1, -1), 5, 5)
            date_color = theme["text"] if day.month == self.planner.date.month else theme["muted"]
            if day == today:
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QColor(theme["accent"]))
                painter.drawRoundedRect(QRectF(rect.x() + 4, rect.y() + 4, 27, 23), 7, 7)
                date_color = theme["accent_text"]
            self.label(painter, rect.adjusted(8, 2, -5, 30 - row), str(day.day), date_color, 16, True)
            events = self.entries.get(day, [])
            capacity = max(0, int((row - 34) // 20))
            count = len(events)
            visible = min(count, capacity if capacity <= 1 or count <= capacity else capacity - 1)
            for i, event in enumerate(events[:visible]):
                self.card(painter, QRectF(rect.x() + 5, rect.y() + 31 + i * 20, column - 10, 18), day, event)
            if count > visible:
                use_footer = capacity > 1
                y = rect.y() + 31 + visible * 20 if use_footer else rect.y() + 7
                offset = 6 if use_footer else 36
                more = self.planner.t("more").format(count=count - visible)
                if not use_footer and column < 100:
                    more = f"+{count - visible}"
                self.label(painter, QRectF(rect.x() + offset, y, column - offset - 4, 18),
                           more, theme["text"], 11)

    def paint_header(self, painter):
        theme = self.planner.theme
        today = dt.date.today()
        width = (self.width() - self.gutter) / len(self.days)
        for index, day in enumerate(self.days):
            x = self.gutter + index * width
            self.cells.append((QRectF(x, 0, width, self.height()), day))
            painter.fillRect(QRectF(x, 0, width, self.height()),
                             QColor(theme["card2"] if day == self.planner.date else theme["card"]))
            header = self.planner.locale.toString(QDate(day.year, day.month, day.day), "ddd d")
            self.label(painter, QRectF(x + 7, 2, width - 12, 32), header,
                       theme["accent"] if day == today else theme["text"], 14, True)
            painter.setPen(QColor(theme["border"]))
            painter.drawLine(int(x), 0, int(x), self.height())
            all_day = [event for event in self.entries.get(day, []) if event.get("all_day")]
            for row, event in enumerate(all_day):
                self.card(painter, QRectF(x + 4, 33 + row * 24, width - 8, 21), day, event)
        self.label(painter, QRectF(5, 32, self.gutter - 8, 19), self.planner.t("all_day"), theme["muted"], 10)

    def paint_agenda(self, painter):
        theme = self.planner.theme
        today = dt.date.today()
        width = (self.width() - self.gutter) / len(self.days)
        for index, day in enumerate(self.days):
            x = self.gutter + index * width
            self.cells.append((QRectF(x, 0, width, self.height()), day))
            painter.setPen(QColor(theme["border"]))
            painter.drawLine(int(x), 0, int(x), self.height())
        for half in range(49):
            y = self.top + half * self.hour_height // 2
            if half % 2 == 0:
                self.label(painter, QRectF(6, y - 9, self.gutter - 10, 18), clock_text(half * 30),
                           theme["text"], 11)
            painter.setPen(QColor(theme["border"] if half % 2 == 0 else theme["card2"]))
            painter.drawLine(self.gutter, y, self.width(), y)
        for index, day in enumerate(self.days):
            x = self.gutter + index * width
            events = self.entries.get(day, [])
            for event, lane, count in place_events([event for event in events if not event.get("all_day")]):
                start, end = event_minutes(event)
                span = width / count
                rect = QRectF(x + lane * span + 2, self.top + start * self.hour_height / 60,
                              max(1, span - 4), max(1, (end - start) * self.hour_height / 60))
                self.card(painter, rect, day, event, timed=True)
            if day == today:
                now = dt.datetime.now()
                y = int(self.top + (now.hour * 60 + now.minute) * self.hour_height / 60)
                painter.setPen(QColor("#f47986"))
                painter.drawLine(int(x), y, int(x + width), y)

    def event_at(self, point):
        return next((item for item in reversed(self.hits) if item[0].contains(point)), None)

    def day_at(self, point):
        return next((day for rect, day in self.cells if rect.contains(point)), None)

    def minute_at(self, y):
        return max(0, min(1425, int((y - self.top) * 60 / self.hour_height / 15) * 15))

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            hit = self.event_at(event.position())
            self.drag = (event.position(), hit)

    def mouseMoveEvent(self, event):
        self.setToolTip("")
        hit = self.event_at(event.position())
        if hit is not None:
            self.setToolTip(hit[2]["title"])
        resize = hit is not None and hit[3] and hit[0].bottom() - event.position().y() <= 5
        self.setCursor(Qt.CursorShape.SizeVerCursor if resize else
                       Qt.CursorShape.PointingHandCursor if hit else Qt.CursorShape.ArrowCursor)
        if self.drag and self.drag[1]:
            origin, (rect, _, record, timed) = self.drag
            delta = event.position() - origin
            if not record.get("_task") and delta.manhattanLength() >= QApplication.startDragDistance():
                if timed and rect.bottom() - origin.y() <= 5:
                    self.preview = rect.adjusted(0, 0, 0, max(8 - rect.height(), delta.y()))
                else:
                    self.preview = rect.translated(delta)
                self.update()

    def mouseReleaseEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton or not self.drag:
            return
        origin, hit = self.drag
        dragged = self.preview is not None
        self.drag, self.preview = None, None
        self.update()
        day = self.day_at(event.position())
        if day is None:
            return
        if dragged and hit:
            rect, source, record, timed = hit
            resizing = timed and rect.bottom() - origin.y() <= 5
            minute = -1
            if not self.month and timed:
                if resizing:
                    raw_end = (event.position().y() - self.top) * 60 / self.hour_height
                    minute = min(1440, max(1, round(raw_end / 15) * 15))
                else:
                    minute = self.minute_at(event.position().y() - (origin.y() - rect.top()))
            self.move_event.emit(record, source, day, minute, resizing)
        elif hit:
            if self.month and not hit[2].get("_task"):
                self.edit.emit(hit[2], hit[1])
            else:
                self.selected.emit(day)
        elif self.month or (self.header and event.position().y() < 32):
            self.selected.emit(day)
        else:
            minute = -1 if self.header else self.minute_at(event.position().y())
            self.create.emit(day, minute)

    def mouseDoubleClickEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton:
            return
        self.drag, self.preview = None, None
        hit = self.event_at(event.position())
        if hit is not None and not self.month and not hit[2].get("_task"):
            self.edit.emit(hit[2], hit[1])
        elif hit is None and self.month and (day := self.day_at(event.position())):
            self.create.emit(day, 540)

    def contextMenuEvent(self, event):
        hit = self.event_at(event.pos())
        if hit is not None and not hit[2].get("_task"):
            self.menu.emit(hit[2], hit[1], event.globalPos())
