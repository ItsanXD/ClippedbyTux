"""Liquid Glass theme: grainy colour backdrop, glass stylesheet, theme-switch wipe."""
import random
from PyQt6.QtCore import *
from PyQt6.QtGui import *
from PyQt6.QtWidgets import *

def glass():
    return bool(QApplication.instance().property("glass"))

# start height, two curve controls, end height (fractions of the window), left colour, right colour
SCENE = None
PAD = 90

def blurred(pix, halvings):
    smooth, any_ = Qt.TransformationMode.SmoothTransformation, Qt.AspectRatioMode.IgnoreAspectRatio
    img = pix
    for _ in range(halvings):
        img = img.scaled(img.width() // 2, img.height() // 2, any_, smooth)
    return img.scaled(pix.size(), any_, smooth)

def paint_sky(q, w, h):
    """Pearl gradient with bundles of fine flowing lines and one gold thread."""
    q.setRenderHint(QPainter.RenderHint.Antialiasing)
    base = QLinearGradient(0, h, w, 0)
    for at, c in ((0, "#cfe2ee"), (.5, "#d8d8e4"), (1, "#aeb8cc")):
        base.setColorAt(at, QColor(c))
    q.fillRect(0, 0, w, h, base)
    for x, y, radius, color in ((.02, .30, .36, "#ffe8d2"), (.14, .34, .30, "#fbd9e0"), (.80, .68, .34, "#dcc3d8"), (.04, .74, .24, "#f6f5f6")):
        g = QRadialGradient(w * x, h * y, w * radius); c = QColor(color); g.setColorAt(0, c); c.setAlpha(0); g.setColorAt(1, c)
        q.fillRect(0, 0, w, h, g)
    def curve(p):
        path = QPainterPath(QPointF(w * p[0], h * p[1])); path.cubicTo(w * p[2], h * p[3], w * p[4], h * p[5], w * p[6], h * p[7]); return path
    def bundle(a, b, count, alpha):  # lines morphing from one curve to another
        q.setPen(QPen(QColor(255, 255, 255, alpha), 1))
        for n in range(count):
            t = n / (count - 1); q.drawPath(curve([u + (v - u) * t for u, v in zip(a, b)]))
    q.setBrush(Qt.BrushStyle.NoBrush)
    bundle((-.02, .40, .25, .34, .22, .92, .52, .74), (-.02, .56, .20, .36, .34, .74, .52, .74), 22, 190)
    bundle((.52, .74, .68, .56, .74, .68, 1.02, .26), (.52, .74, .70, .60, .78, .58, 1.02, .52), 22, 175)
    bundle((-.02, .22, .24, .80, .62, .66, 1.02, -.02), (.20, .66, .32, 1.18, .66, 1.02, 1.02, .14), 26, 85)
    bundle((.50, 1.04, .74, .86, .86, .84, 1.02, .90), (.66, 1.04, .80, .96, .90, .96, 1.02, 1.04), 14, 150)
    q.setPen(QPen(QColor("#cfa968"), 1.8)); q.drawPath(curve((-.02, .41, .24, .40, .23, .92, .52, .74)))
    q.drawPath(curve((.52, .74, .68, .55, .75, .68, 1.02, .46)))

ENERGY = DIRECTION = 0.0
_settle = None

def kick(view, delta):
    """Scrolling sets the glass wobbling; it settles by itself."""
    global ENERGY, DIRECTION, _settle, _view
    _view = view
    ENERGY = min(1.0, ENERGY + abs(delta) / 220); DIRECTION = 1.0 if delta > 0 else -1.0
    if _settle is None:
        _settle = QTimer(); _settle.setInterval(16)
        def step():
            global ENERGY
            ENERGY *= .9
            if ENERGY < .02: ENERGY = 0.0; _settle.stop()
            try: _view.update()
            except RuntimeError: pass
        _settle.timeout.connect(step)
    _settle.start()

def glass_pane(o, radius, lift=0):
    """A clear slab: soft shadow, bending rim, and a glint that slides as it moves."""
    if SCENE is None: return
    win = o.window(); corner = o.mapTo(win, QPoint()); energy = round(ENERGY * 12) / 12
    key = (o.width(), o.height(), corner.x(), corner.y(), radius, lift, energy, DIRECTION if energy else 0, SCENE.cacheKey())
    if getattr(o, "_key", None) != key:
        o._key, o._pane = key, QPixmap(o.size()); o._pane.fill(Qt.GlobalColor.transparent)
        render_pane(o._pane, o, win, QRectF(QRect(corner, o.size())), radius, lift)
    QPainter(o).drawPixmap(0, 0, o._pane)

def bend(size, rim, pull):
    """Grid lines along one axis as (where drawn, where sampled). The rim squeezes in what lies outside."""
    near = [(rim * i / 3, rim * i / 3 - pull * (1 - i / 3) ** 2) for i in range(4)]
    return near + [(size - a, size - b) for a, b in reversed(near)]

def refract(p, r, at, rim, pull, lag=0.0):
    xs, ys = bend(r.width(), rim, pull), bend(r.height(), rim, pull)
    for (x0, u0), (x1, u1) in zip(xs, xs[1:]):
        for (y0, v0), (y1, v1) in zip(ys, ys[1:]):
            p.drawPixmap(QRectF(r.x() + x0, r.y() + y0, x1 - x0 + .6, y1 - y0 + .6), SCENE,
                         QRectF(at.x() + PAD + u0, at.y() + PAD + v0 + lag, u1 - u0, v1 - v0))

def render_pane(target, o, win, at, radius, lift):
    p = QPainter(target); p.setRenderHint(QPainter.RenderHint.Antialiasing)
    squish = 4 * ENERGY if o.height() > 60 else 0
    r = QRectF(o.rect()).adjusted(3 + squish, 2, -3 - squish, -5); radius = min(radius, r.height() / 2)
    def rounded(d):
        path = QPainterPath(); path.addRoundedRect(r.adjusted(d, d, -d, -d), max(2, radius - d), max(2, radius - d)); return path
    shape = rounded(0); rim = max(6.0, min(20.0, r.height() * .32, r.width() * .32))
    refract(p, r, at.translated(r.x(), r.y()), rim, rim * (1.3 + 1.5 * ENERGY), -18 * ENERGY * DIRECTION)
    outside = QPainterPath(); outside.addRect(QRectF(o.rect()))
    p.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationOut)  # trim to the rounded shape
    p.fillPath(outside.subtracted(shape), QColor(0, 0, 0))
    p.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationOver)  # shadow goes behind
    p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(48, 60, 100, 26)); p.drawRoundedRect(r.adjusted(-2, 1, 2, 4), radius + 2, radius + 2)
    p.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
    p.setBrush(QColor(255, 255, 255, 30 + lift)); p.drawPath(shape)
    phase = (at.center().y() / max(1, win.height()) * 1.7) % 1.4 - .2  # the glint follows scrolling
    stops = [(at_, alpha) for at_, alpha in ((phase - .14, 0), (phase, 55 + int(70 * ENERGY)), (phase + .14, 0)) if 0 <= at_ <= 1]
    if r.height() > 40 and any(alpha for _, alpha in stops):  # an empty gradient would paint black to white
        glint = QLinearGradient(r.left(), r.top(), r.right(), r.bottom())
        for at_, alpha in stops:
            glint.setColorAt(at_, QColor(255, 255, 255, alpha))
        p.setBrush(glint); p.drawPath(shape)
    p.setClipping(False); p.setBrush(Qt.BrushStyle.NoBrush)
    p.setPen(QPen(QColor(70, 85, 130, 55), 1)); p.drawPath(rounded(-.5))
    edge = QLinearGradient(r.left() + r.width() * max(0, min(.8, phase)), r.top(), r.right(), r.bottom())
    for stop, alpha in ((0, 255), (.3, 120), (.55, 70), (1, 235)):
        edge.setColorAt(stop, QColor(255, 255, 255, alpha))
    p.setPen(QPen(QBrush(edge), 1.6)); p.drawPath(rounded(.6)); p.end()

def pearl(pix):
    """Rounded preview with a pearly rim in the glass theme."""
    if pix.isNull() or not glass(): return pix
    out = QPixmap(pix.size()); out.fill(Qt.GlobalColor.transparent); p = QPainter(out); p.setRenderHint(QPainter.RenderHint.Antialiasing)
    r = QRectF(out.rect()).adjusted(2, 2, -2, -2); path = QPainterPath(); path.addRoundedRect(r, 11, 11)
    p.setClipPath(path); p.drawPixmap(0, 0, pix); p.setClipping(False)
    g = QLinearGradient(r.topLeft(), r.bottomRight())
    for at, c in ((0, "#ffffff"), (.3, "#fbd9e0"), (.55, "#f7f4ee"), (.75, "#cfe2ee"), (1, "#ffffff")):
        g.setColorAt(at, QColor(c))
    p.setPen(QPen(QBrush(g), 3)); p.drawPath(path); p.setPen(QPen(QColor(70, 85, 130, 60), 1)); p.drawRoundedRect(r.adjusted(-1.5, -1.5, 1.5, 1.5), 12, 12); p.end()
    return out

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
        global SCENE
        if not self.cache or self.cache.size() != self.size():
            wide = QPixmap(self.width() + 2 * PAD, self.height() + 2 * PAD); q = QPainter(wide)
            paint_sky(q, wide.width(), wide.height()); q.end()
            self.cache = wide.copy(PAD, PAD, self.width(), self.height())
            SCENE = blurred(wide, 1)  # barely softened: clear glass, not frosted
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
    return f"""QWidget{{background:transparent;color:#1f2740;font-size:14px}}
QDialog,QMenu,QColorDialog,QFileDialog,QMessageBox{{background:#e4e7f1}}
#side{{background:transparent;border:1px solid {edge};border-radius:22px;margin:8px}}
QPushButton,QComboBox,QLineEdit,QKeySequenceEdit,QTextEdit,QListWidget{{background:{pane};border:1px solid {edge};border-radius:16px;padding:9px}}
QPushButton:hover,QComboBox:hover,QLineEdit:hover{{background:transparent}} QPushButton:pressed{{background:transparent}}
#side #nav{{text-align:left;background:transparent;border:1px solid transparent;padding:12px 16px}}
#side #nav:hover{{background:rgba(255,255,255,90);border-radius:18px}} #side #nav:checked{{background:transparent}}
#big,#profile #edit{{background:transparent;border:none;border-radius:20px;font-weight:bold;padding:13px 26px}}
#title{{font-size:21px;font-weight:bold}} #hint{{color:#4b5572;font-size:13px}}
#card,#profile,#stat,#profile #section{{background:{pane};border:1px solid {edge};border-radius:22px}} #card:hover{{border-color:#fff}}
#stat{{padding:12px}} #profile #section{{border-radius:14px}}
#tip,#popup{{background:transparent;border:none;border-radius:22px}}
#banner{{background:{frost};border:1px solid {edge};font-size:22px;font-weight:bold;padding:18px 22px;border-radius:20px}}
QCheckBox::indicator{{width:38px;height:20px;border-radius:10px;background:rgba(0,0,0,90);border:1px solid rgba(255,255,255,190)}} QCheckBox::indicator:checked{{background:{ice}}}
QComboBox::drop-down{{border:none;background:transparent;width:26px}}
QScrollArea{{border:none}} QScrollBar:vertical{{width:8px;background:transparent}} QScrollBar::handle:vertical{{background:rgba(90,105,150,120);border-radius:4px;min-height:40px}}
QScrollBar::add-line,QScrollBar::sub-line{{height:0}} QComboBox QAbstractItemView{{background:#e4e7f1;selection-background-color:{b}}}
QSlider:horizontal{{min-height:32px}}
QSlider::groove:horizontal{{height:8px;background:rgba(255,255,255,45);border-radius:4px}} QSlider::sub-page:horizontal{{background:{ice};border-radius:4px}}
QSlider::handle:horizontal{{background:rgba(255,255,255,230);border:1px solid #fff;width:34px;margin:-7px 0;border-radius:10px}}"""

def lens(p, widget, r, under):
    ratio = widget.devicePixelRatioF(); pix = QPixmap((r.size() * ratio).toSize()); pix.setDevicePixelRatio(ratio)
    pix.fill(Qt.GlobalColor.transparent); q = QPainter(pix); q.setRenderHint(QPainter.RenderHint.Antialiasing)
    box = QRectF(0, 0, r.width(), r.height()); at = QRectF(QPointF(widget.mapTo(widget.window(), QPoint())) + r.topLeft(), r.size())
    if SCENE is not None: refract(q, box, at, r.height() * .34, r.height() * .55)
    q.translate(box.center()); q.scale(1.18, 1.5); q.translate(-r.center()); under(q); q.resetTransform()
    shape = QPainterPath(); shape.addRoundedRect(box.adjusted(.7, .7, -.7, -.7), r.height() / 2, r.height() / 2)
    outside = QPainterPath(); outside.addRect(box)
    q.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationOut); q.fillPath(outside.subtracted(shape), QColor(0, 0, 0))
    q.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
    shine = QLinearGradient(box.topLeft(), box.bottomLeft())
    for stop, alpha in ((0, 190), (.35, 20), (.7, 0), (1, 130)):
        shine.setColorAt(stop, QColor(255, 255, 255, alpha))
    q.fillPath(shape, shine); q.strokePath(shape, QPen(QColor(70, 85, 130, 130), 1.2)); q.end()
    p.drawPixmap(r.topLeft(), pix)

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
    def track(q):
        q.setPen(QPen(QColor(255, 255, 255, 200), 1)); q.setBrush(QColor(90, 105, 150, 55)); q.drawRoundedRect(QRectF(6, mid - 4, w - 12, 8), 4, 4)
        q.setPen(Qt.PenStyle.NoPen); q.setBrush(QColor(86, 128, 214, 150)); q.drawRoundedRect(QRectF(6, mid - 4, x - 6, 8), 4, 4)
    track(p)
    bw, bh = 40 + 14 * held, min(h - 1, 24 + 8 * held)
    lens(p, s, QRectF(x - bw / 2, mid - bh / 2, bw, bh), track)

def paint_toggle(c):
    """A switch whose clear lens knob swells as it travels."""
    goal = 1.0 if c.isChecked() else 0.0; at = getattr(c, "_at", goal); at += (goal - at) * .2; c._at = at
    if abs(goal - at) > .005: QTimer.singleShot(16, c.update)
    moving = min(1.0, 4 * at * (1 - at)); p = QPainter(c); p.setRenderHint(QPainter.RenderHint.Antialiasing)
    mid = c.height() / 2; p.setPen(Qt.PenStyle.NoPen)
    off, on = QColor(120, 130, 160, 120), QColor(72, 196, 120)
    tint = QColor(*(round(a + (b - a) * at) for a, b in zip(off.getRgb(), on.getRgb())))
    def track(q):
        q.setPen(QPen(QColor(255, 255, 255, 200), 1)); q.setBrush(tint); q.drawRoundedRect(QRectF(4, mid - 9, 44, 18), 9, 9)
    track(p)
    knob = QRectF(0, 0, 28 + 12 * moving, min(c.height(), 22 + 6 * moving)); knob.moveCenter(QPointF(15 + 22 * at, mid))
    lens(p, c, knob, track)
    p.setPen(c.palette().color(QPalette.ColorRole.WindowText)); p.setFont(c.font())
    p.drawText(QRectF(60, 0, c.width() - 60, c.height()), Qt.AlignmentFlag.AlignVCenter, c.text())
