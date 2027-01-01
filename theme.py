"""Liquid Glass theme: grainy colour backdrop, glass stylesheet, theme-switch wipe."""
import random
from PyQt6.QtCore import *
from PyQt6.QtGui import *
from PyQt6.QtWidgets import *

def glass():
    return bool(QApplication.instance().property("glass"))

# start height, two curve controls, end height (fractions of the window), left colour, right colour
SHARP = BLUR = None

def blurred(pix):
    """Halve step by step, then double step by step: a single big jump leaves blocks."""
    smooth, any_ = Qt.TransformationMode.SmoothTransformation, Qt.AspectRatioMode.IgnoreAspectRatio
    sizes, img = [], pix
    for _ in range(4):
        sizes.append(img.size())
        img = img.scaled(max(1, img.width() // 2), max(1, img.height() // 2), any_, smooth)
    for size in reversed(sizes):
        img = img.scaled(size, any_, smooth)
    return img

def paint_sky(q, w, h):
    """Placeholder until the real artwork arrives."""
    g = QLinearGradient(0, 0, w * .4, h)
    for at, color in ((0, "#3f8fd8"), (.55, "#6fc3e0"), (1, "#5fae6a")):
        g.setColorAt(at, QColor(color))
    q.fillRect(0, 0, w, h, g)

def glass_pane(o, radius, lift=0):
    """Clear glass: lightly frosted middle, a rim that bends the scene, and specular edges."""
    if BLUR is None: return
    p = QPainter(o); p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
    at = QRectF(QRect(o.mapTo(o.window(), QPoint()), o.size()))
    r = QRectF(o.rect()).adjusted(.8, .8, -.8, -.8); radius = min(radius, r.height() / 2)
    shape = QPainterPath(); shape.addRoundedRect(r, radius, radius)
    rim = max(5.0, min(14.0, r.height() * .18))
    inner = QPainterPath(); inner.addRoundedRect(r.adjusted(rim, rim, -rim, -rim), max(2, radius - rim), max(2, radius - rim))
    p.setClipPath(shape); p.drawPixmap(r, BLUR, at)
    for step in range(6):  # refraction in thin bands, strongest at the very edge, so there are no jumps
        a, b = rim * step / 6, rim * (step + 1) / 6
        outer, hole = QPainterPath(), QPainterPath()
        outer.addRoundedRect(r.adjusted(a, a, -a, -a), max(2, radius - a), max(2, radius - a))
        hole.addRoundedRect(r.adjusted(b, b, -b, -b), max(2, radius - b), max(2, radius - b))
        grow = rim * .9 * (1 - step / 6) ** 2
        p.setClipPath(outer.subtracted(hole)); p.drawPixmap(r, BLUR, at.adjusted(-grow, -grow, grow, grow))
    p.setOpacity(1); p.setClipPath(shape)
    p.fillPath(shape, QColor(8, 30, 80, 48))
    if lift: p.fillPath(shape, QColor(255, 255, 255, lift))
    shine = QLinearGradient(0, 0, 0, min(r.height(), 60)); shine.setColorAt(0, QColor(255, 255, 255, 55)); shine.setColorAt(1, QColor(255, 255, 255, 0))
    p.fillPath(shape, shine); p.setClipping(False)
    edge = QLinearGradient(r.topLeft(), r.bottomRight())
    for stop, alpha in ((0, 245), (.22, 90), (.5, 30), (.78, 80), (1, 210)):
        edge.setColorAt(stop, QColor(255, 255, 255, alpha))
    p.setPen(QPen(QBrush(edge), 1.4)); p.drawPath(shape); p.end()

class Backdrop(QWidget):
    """Black in the dark theme. Painted once per size, so it costs nothing while gaming."""
    def __init__(self):
        super().__init__(); self.cache = None
        noise = QImage(160, 160, QImage.Format.Format_ARGB32); r = random.Random(7)
        for y in range(160):
            for x in range(160):
                v = r.choice((0, 255)); noise.setPixelColor(x, y, QColor(v, v, v, r.randrange(12)))
        self.grain = QPixmap.fromImage(noise)
    def paintEvent(self, e):
        p = QPainter(self)
        if not glass(): return p.fillRect(self.rect(), QColor("#000"))
        if not self.cache or self.cache.size() != self.size():
            self.cache = QPixmap(self.size()); q = QPainter(self.cache); w, h = self.width(), self.height()
            paint_sky(q, w, h)
            q.end(); global SHARP, BLUR; SHARP, BLUR = self.cache, blurred(self.cache)
        p.drawPixmap(0, 0, self.cache)

class Wipe(QWidget):
    """The old look, cut away by a growing glass circle."""
    def __init__(self, win, before, centre):
        super().__init__(win); self.before, self.centre, self.r = before, QPointF(centre), 0.0
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents); self.resize(win.size()); self.show(); self.raise_()
        a = QVariantAnimation(self); a.setDuration(1150); a.setStartValue(0.0); a.setEndValue(float(win.width() + win.height()))
        a.setEasingCurve(QEasingCurve.Type.InOutQuart); a.valueChanged.connect(lambda v: (setattr(self, "r", v), self.update()))
        a.finished.connect(self.deleteLater); a.start()
    def paintEvent(self, e):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        outside = QPainterPath(); outside.addRect(QRectF(self.rect()))
        hole = QPainterPath(); hole.addEllipse(self.centre, self.r, self.r)
        p.save(); p.setClipPath(outside.subtracted(hole)); p.drawPixmap(0, 0, self.before); p.restore()
        for width, alpha in ((28, 30), (10, 60), (2, 200)):
            p.setPen(QPen(QColor(255, 255, 255, alpha), width)); p.drawEllipse(self.centre, self.r, self.r)

def style(a, b):
    pane = frost = edge = "transparent"
    ice = f"qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 {a},stop:1 {b})"
    return f"""QWidget{{background:transparent;color:#fff;font-size:14px}}
QDialog,QMenu,QColorDialog,QFileDialog,QMessageBox{{background:#42639c}}
#side{{background:transparent;border:1px solid {edge};border-radius:22px;margin:8px}}
QPushButton,QComboBox,QLineEdit,QKeySequenceEdit,QTextEdit,QListWidget{{background:{pane};border:1px solid {edge};border-radius:16px;padding:9px}}
QPushButton:hover,QComboBox:hover,QLineEdit:hover{{background:transparent}} QPushButton:pressed{{background:transparent}}
#side #nav{{text-align:left;background:transparent;border:1px solid transparent;padding:12px 16px}}
#side #nav:hover{{background:rgba(255,255,255,28);border-radius:18px}} #side #nav:checked{{background:transparent}}
#big,#profile #edit{{background:transparent;border:none;border-radius:20px;font-weight:bold;padding:13px 26px}}
#title{{font-size:21px;font-weight:bold}} #hint{{color:#e6e8f5;font-size:13px}}
#card,#profile,#stat,#profile #section{{background:{pane};border:1px solid {edge};border-radius:22px}} #card:hover{{border-color:#fff}}
#stat{{padding:12px}} #profile #section{{border-radius:14px}}
#tip,#popup{{background:transparent;border:none;border-radius:22px}}
#banner{{background:{frost};border:1px solid {edge};font-size:22px;font-weight:bold;padding:18px 22px;border-radius:20px}}
QCheckBox::indicator{{width:38px;height:20px;border-radius:10px;background:rgba(0,0,0,90);border:1px solid rgba(255,255,255,190)}} QCheckBox::indicator:checked{{background:{ice}}}
QComboBox::drop-down{{border:none;background:transparent;width:26px}}
QScrollArea{{border:none}} QScrollBar:vertical{{width:8px;background:transparent}} QScrollBar::handle:vertical{{background:rgba(255,255,255,150);border-radius:4px;min-height:40px}}
QScrollBar::add-line,QScrollBar::sub-line{{height:0}} QComboBox QAbstractItemView{{background:#42639c;selection-background-color:{b}}}
QSlider:horizontal{{min-height:32px}}
QSlider::groove:horizontal{{height:8px;background:rgba(255,255,255,45);border-radius:4px}} QSlider::sub-page:horizontal{{background:{ice};border-radius:4px}}
QSlider::handle:horizontal{{background:rgba(255,255,255,230);border:1px solid #fff;width:34px;margin:-7px 0;border-radius:10px}}"""

def paint_slider(s):
    """A liquid glass slider: the lens swells while held and glides to new values."""
    w, h, span = s.width(), s.height(), max(1, s.maximum() - s.minimum())
    goal = (s.value() - s.minimum()) / span; shown = getattr(s, "_shown", goal); held = getattr(s, "_held", 0.0)
    shown += (goal - shown) * .28; held += ((1.0 if s.isSliderDown() else 0.0) - held) * .2
    s._shown, s._held = shown, held
    if abs(goal - shown) > .001 or abs(held - s.isSliderDown()) > .01:
        QTimer.singleShot(16, s.update)
    p = QPainter(s); p.setRenderHint(QPainter.RenderHint.Antialiasing)
    x, mid = 20 + (w - 40) * shown, h / 2
    track = QRectF(6, mid - 4, w - 12, 8)
    p.setPen(QPen(QColor(255, 255, 255, 70), 1)); p.setBrush(QColor(0, 0, 0, 70)); p.drawRoundedRect(track, 4, 4)
    p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(205, 225, 255, 170)); p.drawRoundedRect(QRectF(6, mid - 4, x - 6, 8), 4, 4)
    bw, bh = 34 + 8 * held, min(h - 2, 20 + 6 * held)
    lens = QRectF(x - bw / 2, mid - bh / 2, bw, bh)
    g = QLinearGradient(lens.topLeft(), lens.bottomLeft())
    for at, alpha in ((0, 190 - int(90 * held)), (.45, 55), (1, 120 - int(50 * held))):
        g.setColorAt(at, QColor(255, 255, 255, alpha))
    p.setBrush(g); p.setPen(QPen(QColor(255, 255, 255, 235), 1.2)); p.drawRoundedRect(lens, bh / 2, bh / 2)
    p.setPen(QPen(QColor(255, 255, 255, 200), 1.4, cap=Qt.PenCapStyle.RoundCap))
    p.drawLine(QPointF(lens.left() + bh / 2, lens.top() + 3), QPointF(lens.right() - bh / 2, lens.top() + 3))
