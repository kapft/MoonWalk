# Icon drawing and shared graphics utilities.

from PySide6.QtGui import QColor
from PySide6.QtGui import QFontDatabase
from PySide6.QtWidgets import QGraphicsBlurEffect
from PySide6.QtWidgets import QGraphicsPixmapItem
from PySide6.QtWidgets import QGraphicsScene
from PySide6.QtGui import QIcon
from PySide6.QtGui import QImage
from PySide6.QtGui import QPainter
from PySide6.QtGui import QPainterPath
from PySide6.QtGui import QPen
from PySide6.QtGui import QPixmap
from PySide6.QtCore import QPointF
from PySide6.QtCore import QRectF
from PySide6.QtCore import Qt
from .config import FONTS_DIR

def draw_icon(kind, color, size=20):
    pm = QPixmap(size, size)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    c = QColor(color)
    s = size
    p.setPen(QPen(c, max(1.6, s / 10), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    p.setBrush(Qt.BrushStyle.NoBrush)
    if kind == "grid":
        for x, y in [(0.18, 0.18), (0.55, 0.18), (0.18, 0.55), (0.55, 0.55)]:
            p.drawRoundedRect(QRectF(s * x, s * y, s * 0.27, s * 0.27), 2, 2)
    elif kind == "cal":
        p.drawRoundedRect(QRectF(s * 0.18, s * 0.22, s * 0.64, s * 0.6), 3, 3)
        p.drawLine(QPointF(s * 0.18, s * 0.42), QPointF(s * 0.82, s * 0.42))
        p.drawLine(QPointF(s * 0.35, s * 0.14), QPointF(s * 0.35, s * 0.28))
        p.drawLine(QPointF(s * 0.65, s * 0.14), QPointF(s * 0.65, s * 0.28))
    elif kind == "check":
        path = QPainterPath()
        path.moveTo(s * 0.2, s * 0.5)
        path.lineTo(s * 0.42, s * 0.72)
        path.lineTo(s * 0.8, s * 0.28)
        p.drawPath(path)
    elif kind == "bars":
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(c)
        for x, h in [(0.2, 0.4), (0.45, 0.6), (0.7, 0.85)]:
            p.drawRoundedRect(QRectF(s * x, s * (0.9 - h), s * 0.16, s * h), 2, 2)
    elif kind == "doc":
        p.drawRoundedRect(QRectF(s * 0.25, s * 0.15, s * 0.5, s * 0.7), 3, 3)
        for y in (0.36, 0.5, 0.64):
            p.drawLine(QPointF(s * 0.35, s * y), QPointF(s * 0.65, s * y))
    elif kind == "music":
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(c)
        p.drawEllipse(QRectF(s * 0.18, s * 0.6, s * 0.28, s * 0.22))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(c, max(1.6, s / 10), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawLine(QPointF(s * 0.44, s * 0.7), QPointF(s * 0.44, s * 0.2))
        p.drawLine(QPointF(s * 0.44, s * 0.2), QPointF(s * 0.78, s * 0.3))
    elif kind == "globe":
        p.drawEllipse(QRectF(s * 0.15, s * 0.15, s * 0.7, s * 0.7))
        p.drawEllipse(QRectF(s * 0.35, s * 0.15, s * 0.3, s * 0.7))
        p.drawLine(QPointF(s * 0.15, s * 0.5), QPointF(s * 0.85, s * 0.5))
    elif kind == "gear":
        p.drawEllipse(QRectF(s * 0.2, s * 0.2, s * 0.6, s * 0.6))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(c)
        p.drawEllipse(QRectF(s * 0.42, s * 0.42, s * 0.16, s * 0.16))
    elif kind == "plus":
        p.drawLine(QPointF(s * 0.5, s * 0.2), QPointF(s * 0.5, s * 0.8))
        p.drawLine(QPointF(s * 0.2, s * 0.5), QPointF(s * 0.8, s * 0.5))
    elif kind == "pause":
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(c)
        p.drawRoundedRect(QRectF(s * 0.27, s * 0.22, s * 0.16, s * 0.56), 2, 2)
        p.drawRoundedRect(QRectF(s * 0.57, s * 0.22, s * 0.16, s * 0.56), 2, 2)
    elif kind == "next":
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(c)
        path = QPainterPath()
        path.moveTo(s * 0.2, s * 0.24)
        path.lineTo(s * 0.62, s * 0.5)
        path.lineTo(s * 0.2, s * 0.76)
        path.closeSubpath()
        p.drawPath(path)
        p.drawRoundedRect(QRectF(s * 0.68, s * 0.24, s * 0.12, s * 0.52), 2, 2)
    p.end()
    return QIcon(pm)

def rounded(pm, size, radius):
    scaled = pm.scaled(size, size, Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                       Qt.TransformationMode.SmoothTransformation)
    out = QPixmap(size, size)
    out.fill(Qt.GlobalColor.transparent)
    p = QPainter(out)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    path = QPainterPath()
    path.addRoundedRect(QRectF(0, 0, size, size), radius, radius)
    p.setClipPath(path)
    p.drawPixmap((size - scaled.width()) // 2, (size - scaled.height()) // 2, scaled)
    p.end()
    return out

def blur_pixmap(src, radius=16):
    w, h = src.width(), src.height()
    scene = QGraphicsScene()
    item = QGraphicsPixmapItem(src)
    blur = QGraphicsBlurEffect()
    blur.setBlurRadius(radius)
    item.setGraphicsEffect(blur)
    scene.addItem(item)
    out = QImage(w, h, QImage.Format.Format_ARGB32)
    out.fill(Qt.GlobalColor.transparent)
    p = QPainter(out)
    scene.render(p, QRectF(0, 0, w, h), QRectF(0, 0, w, h))
    p.end()
    return QPixmap.fromImage(out)

def mmss(seconds):
    s = max(0, int(seconds))
    return f"{s // 60}:{s % 60:02d}"

def load_fonts():
    families = []
    if FONTS_DIR.exists():
        for f in FONTS_DIR.iterdir():
            if f.suffix.lower() in (".otf", ".ttf"):
                fid = QFontDatabase.addApplicationFont(str(f))
                if fid != -1:
                    families += QFontDatabase.applicationFontFamilies(fid)
    return families

def bright(hex_color):
    """Rend la couleur un peu plus lumineuse pour l'effet néon."""
    return QColor(hex_color).lighter(115).name()
