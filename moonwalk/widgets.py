# Reusable Qt widgets and layout management helpers.

from PySide6.QtCore import Property
from PySide6.QtGui import QColor
from PySide6.QtCore import QEasingCurve
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QFrame
from PySide6.QtWidgets import QLabel
from PySide6.QtGui import QPainter
from PySide6.QtGui import QPainterPath
from PySide6.QtGui import QPen
from PySide6.QtCore import QPointF
from PySide6.QtCore import QPropertyAnimation
from PySide6.QtCore import QRectF
from PySide6.QtWidgets import QVBoxLayout
from PySide6.QtWidgets import QWidget
from PySide6.QtCore import Qt
from PySide6.QtCore import Signal

def clear_layout(lay):
    while lay.count():
        it = lay.takeAt(0)
        if it.widget():
            it.widget().deleteLater()
        elif it.layout():
            clear_layout(it.layout())

class Ring(QWidget):
    """Anneau de progression animé avec pourcentage au centre."""

    def __init__(self, th, size=130, width=10):
        super().__init__()
        self._v = 0.0
        self._w = width
        self.th = th
        self.setFixedSize(size, size)

    def getv(self):
        return self._v

    def setv(self, v):
        self._v = float(v)
        self.update()

    value = Property(float, getv, setv)

    def animate(self, target):
        self._anim = QPropertyAnimation(self, b"value", self)
        self._anim.setDuration(900)
        self._anim.setStartValue(self._v)
        self._anim.setEndValue(float(target))
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.start()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        m = self._w / 2 + 2
        rect = QRectF(m, m, self.width() - 2 * m, self.height() - 2 * m)
        p.setPen(QPen(QColor(self.th["track"]), self._w, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(rect)
        p.setPen(QPen(QColor(self.th["text"]), self._w, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawArc(rect, 90 * 16, -int(self._v * 3.6 * 16))
        p.setPen(QColor(self.th["text"]))
        f = QFont(p.font())
        f.setPointSize(max(9, int(self.width() / 6)))
        f.setBold(True)
        p.setFont(f)
        p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, f"{int(round(self._v))}%")
        p.end()

class WeeklyChart(QWidget):
    """Courbe hebdomadaire animée (se dessine de gauche à droite)."""

    def __init__(self, th, labels, height=190):
        super().__init__()
        self.th = th
        self.labels = labels
        self.vals = [0] * 7
        self._prog = 1.0
        self.setMinimumHeight(height)

    def getp(self):
        return self._prog

    def setp(self, v):
        self._prog = float(v)
        self.update()

    prog = Property(float, getp, setp)

    def set_values(self, vals):
        self.vals = vals
        self._prog = 0.0
        self._anim = QPropertyAnimation(self, b"prog", self)
        self._anim.setDuration(900)
        self._anim.setStartValue(0.0)
        self._anim.setEndValue(1.0)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.start()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        pad, top, bottom = 24, 20, h - 30
        mx = max(max(self.vals), 1)
        xs = [pad + i * (w - 2 * pad) / 6 for i in range(7)]
        ys = [bottom - (v / mx) * (bottom - top) for v in self.vals]
        p.setPen(QPen(QColor(self.th["border"]), 1))
        for k in range(4):
            y = top + k * (bottom - top) / 3
            p.drawLine(QPointF(pad, y), QPointF(w - pad, y))
        path = QPainterPath()
        path.moveTo(xs[0], ys[0])
        for x, y in zip(xs[1:], ys[1:]):
            path.lineTo(x, y)
        p.save()
        p.setClipRect(QRectF(0, 0, w * self._prog, h))
        p.setPen(QPen(QColor(self.th["text"]), 2.5))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(path)
        p.restore()
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(self.th["text"]))
        for x, y in zip(xs, ys):
            if self._prog >= (x / w):
                p.drawEllipse(QPointF(x, y), 4, 4)
        p.setPen(QColor(self.th["muted"]))
        for i, x in enumerate(xs):
            p.drawText(QRectF(x - 20, bottom + 6, 40, 20), Qt.AlignmentFlag.AlignCenter, self.labels[i])
        p.end()

class ThemePreview(QWidget):
    def __init__(self, th):
        super().__init__()
        self.th = th
        self.setFixedHeight(80)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        th = self.th
        p.setBrush(QColor(th["bg"]))
        p.setPen(QPen(QColor(th["border"]), 1))
        p.drawRoundedRect(QRectF(1, 1, w - 2, h - 2), 12, 12)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(th["card"]))
        p.drawRoundedRect(QRectF(8, 8, w * 0.5 - 12, h * 0.5 - 12), 6, 6)
        p.drawRoundedRect(QRectF(w * 0.5, 8, w * 0.5 - 16, h * 0.3), 6, 6)
        p.drawRoundedRect(QRectF(8, h * 0.6, w * 0.4 - 12, h * 0.32), 6, 6)
        p.drawRoundedRect(QRectF(w * 0.4 + 4, h * 0.6, w * 0.6 - 20, h * 0.32), 6, 6)
        p.setBrush(QColor(th["accent"]))
        p.drawRoundedRect(QRectF(w * 0.58, h * 0.4, w * 0.22, 6), 3, 3)
        p.end()

class ThemeTile(QFrame):
    clicked = Signal(str)

    def __init__(self, key, label, th_all):
        super().__init__()
        self.key = key
        self.selected = False
        self.setFixedSize(160, 136)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(8, 8, 8, 8)
        lay.setSpacing(6)
        lay.addWidget(ThemePreview(th_all[key]))
        name = QLabel(label)
        name.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(name)
        self.apply_style()

    def set_selected(self, sel):
        self.selected = sel
        self.apply_style()

    def apply_style(self):
        border = "#ffffff" if self.selected else "transparent"
        self.setStyleSheet(
            f"ThemeTile {{ border: 2px solid {border}; border-radius: 16px; background: transparent; }}"
        )

    def mousePressEvent(self, e):
        self.clicked.emit(self.key)
