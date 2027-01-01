"""Liquid Glass theme: grainy colour backdrop, glass stylesheet, theme-switch wipe."""
import random
from PyQt6.QtCore import *
from PyQt6.QtGui import *
from PyQt6.QtWidgets import *

def glass():
    return bool(QApplication.instance().property("glass"))

# start height, two curve controls, end height (fractions of the window), left colour, right colour
WAVES = (((.40, .05, .75, .55), "#b4565a", "#6a5aa6"),
         ((1.05, .75, .05, .02), "#2f7fe0", "#0b2f9e"),
         ((1.02, .55, .70, .20), "#0a3fc0", "#3f8ff0"),
         ((.46, .55, .92, .64), "#2f5d3c", "#6d5a92"),
         ((.70, .50, 1.00, .78), "#3f6e38", "#2c5a4c"),
         ((.90, .74, 1.04, .88), "#7f9a3e", "#3d6e36"))

def wave(w, h, y0, c1, c2, y1):
    path = QPainterPath(QPointF(-5, h * y0))
    path.cubicTo(w * .33, h * c1, w * .62, h * c2, w + 5, h * y1)
    return path

def paint_waves(q, w, h):
    """Drawn small and scaled up for soft edges, then given thin glossy rims."""
    soft = QImage(max(1, w // 5), max(1, h // 5), QImage.Format.Format_ARGB32_Premultiplied)
    s = QPainter(soft); s.setRenderHint(QPainter.RenderHint.Antialiasing); sw, sh = soft.width(), soft.height()
    sky = QLinearGradient(0, 0, sw, sh * .35)
    for at, color in ((0, "#b9a981"), (.32, "#a86a72"), (.62, "#5b62a8"), (1, "#2c55b0")):
        sky.setColorAt(at, QColor(color))
    s.fillRect(soft.rect(), sky); s.setPen(Qt.PenStyle.NoPen)
    for shape, left, right in WAVES:
        path = wave(sw, sh, *shape); path.lineTo(sw + 5, sh + 5); path.lineTo(-5, sh + 5)
        g = QLinearGradient(0, sh * min(shape), sw, sh); g.setColorAt(0, QColor(left)); g.setColorAt(1, QColor(right))
        s.setBrush(g); s.drawPath(path)
    s.end()
    q.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
    q.drawImage(QRect(0, 0, w, h), soft); q.setBrush(Qt.BrushStyle.NoBrush)
    for shape, _, _ in WAVES:
        for width, alpha in ((22, 10), (8, 18), (1.5, 85)):
            q.setPen(QPen(QColor(255, 255, 255, alpha), width)); q.drawPath(wave(w, h, *shape))
    q.fillRect(0, 0, w, h, QColor(5, 12, 40, 55))  # keeps white outlines and text readable

class Backdrop(QWidget):
    """Black in the dark theme. Painted once per size, so it costs nothing while gaming."""
    def __init__(self):
        super().__init__(); self.cache = None
        noise = QImage(160, 160, QImage.Format.Format_ARGB32); r = random.Random(7)
        for y in range(160):
            for x in range(160):
                v = r.choice((0, 255)); noise.setPixelColor(x, y, QColor(v, v, v, r.randrange(22)))
        self.grain = QPixmap.fromImage(noise)
    def paintEvent(self, e):
        p = QPainter(self)
        if not glass(): return p.fillRect(self.rect(), QColor("#000"))
        if not self.cache or self.cache.size() != self.size():
            self.cache = QPixmap(self.size()); q = QPainter(self.cache); w, h = self.width(), self.height()
            paint_waves(q, w, h)
            q.drawTiledPixmap(self.rect(), self.grain); q.end()
        p.drawPixmap(0, 0, self.cache)

class Wipe(QWidget):
    """The old look, cut away by a growing glass circle."""
    def __init__(self, win, before, centre):
        super().__init__(win); self.before, self.centre, self.r = before, QPointF(centre), 0.0
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents); self.resize(win.size()); self.show(); self.raise_()
        a = QVariantAnimation(self); a.setDuration(850); a.setStartValue(0.0); a.setEndValue(float(win.width() + win.height()))
        a.setEasingCurve(QEasingCurve.Type.InOutCubic); a.valueChanged.connect(lambda v: (setattr(self, "r", v), self.update()))
        a.finished.connect(self.deleteLater); a.start()
    def paintEvent(self, e):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        outside = QPainterPath(); outside.addRect(QRectF(self.rect()))
        hole = QPainterPath(); hole.addEllipse(self.centre, self.r, self.r)
        p.save(); p.setClipPath(outside.subtracted(hole)); p.drawPixmap(0, 0, self.before); p.restore()
        for width, alpha in ((28, 30), (10, 60), (2, 200)):
            p.setPen(QPen(QColor(255, 255, 255, alpha), width)); p.drawEllipse(self.centre, self.r, self.r)

def style(a, b):
    pane = "qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 rgba(255,255,255,52),stop:1 rgba(255,255,255,20))"
    frost = "qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 rgba(255,255,255,95),stop:.5 rgba(255,255,255,40),stop:1 rgba(255,255,255,55))"
    edge = "rgba(255,255,255,140)"
    ice = f"qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 {a},stop:1 {b})"
    return f"""QWidget{{background:transparent;color:#fff;font-size:14px}}
QDialog,QMenu,QColorDialog,QFileDialog,QMessageBox{{background:#2b3458}}
#side{{background:{pane};border:1px solid {edge};border-radius:22px;margin:8px}}
QPushButton,QComboBox,QLineEdit,QKeySequenceEdit,QTextEdit,QListWidget{{background:{pane};border:1px solid {edge};border-radius:16px;padding:9px}}
QPushButton:hover,QComboBox:hover,QLineEdit:hover{{background:{frost};border-color:#fff}} QPushButton:pressed{{background:rgba(255,255,255,120)}}
#side #nav{{text-align:left;background:transparent;border:1px solid transparent;padding:12px 16px}}
#side #nav:hover{{background:rgba(255,255,255,30)}} #side #nav:checked{{background:{frost};border:1px solid {edge}}}
#big,#profile #edit{{background:{frost};border:1px solid #fff;border-radius:20px;font-weight:bold;padding:13px 26px}}
#title{{font-size:21px;font-weight:bold}} #hint{{color:#e6e8f5;font-size:13px}}
#card,#profile,#stat,#profile #section{{background:{pane};border:1px solid {edge};border-radius:22px}} #card:hover{{border-color:#fff}}
#stat{{padding:12px}} #profile #section{{border-radius:14px}}
#tip,#popup{{background:#323c66;border:2px solid {edge};border-radius:22px}}
#banner{{background:{frost};border:1px solid {edge};font-size:22px;font-weight:bold;padding:18px 22px;border-radius:20px}}
QCheckBox::indicator{{width:38px;height:20px;border-radius:10px;background:rgba(0,0,0,60);border:1px solid {edge}}} QCheckBox::indicator:checked{{background:{ice}}}
QComboBox::drop-down{{border:none;background:transparent;width:26px}}
QScrollArea{{border:none}} QScrollBar:vertical{{width:8px;background:transparent}} QScrollBar::handle:vertical{{background:{edge};border-radius:4px;min-height:40px}}
QScrollBar::add-line,QScrollBar::sub-line{{height:0}} QComboBox QAbstractItemView{{background:#323c66;selection-background-color:{b}}}
QSlider::groove:horizontal{{height:8px;background:rgba(255,255,255,45);border-radius:4px}} QSlider::sub-page:horizontal{{background:{ice};border-radius:4px}}
QSlider::handle:horizontal{{background:rgba(255,255,255,230);border:1px solid #fff;width:24px;margin:-6px 0;border-radius:10px}}"""
