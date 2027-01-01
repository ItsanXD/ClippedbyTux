"""Liquid Glass theme: grainy colour backdrop, glass stylesheet, theme-switch wipe."""
import random
from PyQt6.QtCore import *
from PyQt6.QtGui import *
from PyQt6.QtWidgets import *

def glass():
    return bool(QApplication.instance().property("glass"))

# start height, two curve controls, end height (fractions of the window), left colour, right colour
WAVES = (((.40, .05, .75, .55), "#3d2c36", "#2c2b45"),
         ((1.05, .75, .05, .02), "#1f3354", "#151f3d"),
         ((1.02, .55, .70, .20), "#17264a", "#263a5c"),
         ((.46, .55, .92, .64), "#1e2e2a", "#2b273d"),
         ((.70, .50, 1.00, .78), "#202e27", "#1a2a2c"),
         ((.90, .74, 1.04, .88), "#31372a", "#1f2d26"))

def wave(w, h, y0, c1, c2, y1):
    path = QPainterPath(QPointF(-5, h * y0))
    path.cubicTo(w * .33, h * c1, w * .62, h * c2, w + 5, h * y1)
    return path

def paint_waves(q, w, h):
    """Drawn small and scaled up for soft edges, then given thin glossy rims."""
    soft = QImage(max(1, w // 5), max(1, h // 5), QImage.Format.Format_ARGB32_Premultiplied)
    s = QPainter(soft); s.setRenderHint(QPainter.RenderHint.Antialiasing); sw, sh = soft.width(), soft.height()
    sky = QLinearGradient(0, 0, sw, sh * .35)
    for at, color in ((0, "#35332f"), (.32, "#322a34"), (.62, "#232842"), (1, "#182644")):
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
        for width, alpha in ((22, 4), (8, 7), (1.5, 30)):
            q.setPen(QPen(QColor(255, 255, 255, alpha), width)); q.drawPath(wave(w, h, *shape))
    q.fillRect(0, 0, w, h, QColor(4, 6, 16, 45))  # keeps white outlines and text readable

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
