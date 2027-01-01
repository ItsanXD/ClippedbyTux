"""Animations. The banner only animates while the window is in front, to spare your games."""
import math
import theme
from PyQt6.QtCore import *
from PyQt6.QtGui import *
from PyQt6.QtWidgets import *

def anim(owner, ms, start, end, step, done=None):
    a = QVariantAnimation(owner); a.setDuration(int(ms * 1.35)); a.setStartValue(start); a.setEndValue(end)
    a.setEasingCurve(QEasingCurve.Type.OutQuint); a.valueChanged.connect(step)
    if done: a.finished.connect(done)
    a.start(QAbstractAnimation.DeletionPolicy.DeleteWhenStopped); return a

class Cover(QWidget):
    """A sheet over a widget that fades away, so the content fades in."""
    def __init__(self, target, color="#000000"):
        super().__init__(target); soft = theme.glass()
        self.c = QColor("#ffffff" if soft else color)
        self.c.setAlpha(45 if soft else 255); self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents); self.resize(target.size()); self.show(); self.raise_()
        anim(self, 320, 45 if soft else 255, 0, lambda v: (self.c.setAlpha(v), self.update()), self.deleteLater)
    def paintEvent(self, e): QPainter(self).fillRect(self.rect(), self.c)

class Hero(QFrame):
    def __init__(self, get):
        super().__init__(); self.get, self.t = get, 0.0
        timer = QTimer(self); timer.timeout.connect(self.tick); timer.start(16)
    def tick(self):
        if self.isVisible() and self.window().isActiveWindow(): self.t += .016; self.update()
    def paintEvent(self, e):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect()).adjusted(1, 1, -1, -1); path = QPainterPath(); path.addRoundedRect(r, 18, 18)
        p.fillPath(path, QColor(0, 0, 0, 0) if theme.glass() else QColor("#111113")); p.setClipPath(path); p.setPen(Qt.PenStyle.NoPen)
        for k, key in enumerate(("c1", "c2")):
            c = QColor(self.get(key, ("#00ff66", "#00a843")[k])); c.setAlpha(65)
            x = r.width() * (.3 + .45*k + .18*math.sin(self.t*.6 + k*3)); y = r.height() * (.2 + .5*k)
            g = QRadialGradient(x, y, 220); g.setColorAt(0, c); c.setAlpha(0); g.setColorAt(1, c); p.fillRect(r, g)
        c = QColor(self.get("c1", "#00ff66")); c.setAlpha(45); p.setBrush(c)
        for i in range(int(r.width() // 9)):
            h = 5 + 22 * abs(math.sin(i*.37 + self.t*2) * math.sin(i*.11 - self.t))
            p.drawRoundedRect(QRectF(i*9 + 3, r.bottom() - h, 4, h), 2, 2)
        p.setClipping(False); p.setBrush(Qt.BrushStyle.NoBrush); p.setPen(QPen(QColor(255, 255, 255, 85) if theme.glass() else QColor("#2c2c31"), 1)); p.drawPath(path)

class Effects(QObject):
    """Hover glow on buttons, fade-in for popups, smooth wheel scrolling."""
    def __init__(self, get): super().__init__(); self.get = get
    def eventFilter(self, o, e):
        kind = e.type()
        if kind == QEvent.Type.Paint and theme.glass() and isinstance(o, QWidget):
            name = o.objectName()
            if isinstance(o, (QPushButton, QComboBox, QLineEdit, QKeySequenceEdit)) and name != "nav" and not isinstance(o.parent(), (QComboBox, QKeySequenceEdit)):
                down = isinstance(o, QPushButton) and o.isDown()
                theme.glass_pane(o, 99, 70 if down else 40 if o.underMouse() else 30 if name in ("big", "edit") else 0)
            elif name in ("side", "card", "profile", "popup", "tip", "lens") or type(o).__name__ in ("Hero", "Header"):
                theme.glass_pane(o, 24, 26 if name == "lens" or (name == "card" and o.underMouse()) else 0)
            elif name in ("stat", "section"):
                theme.glass_pane(o, 16, 12)
        if kind == QEvent.Type.Show and isinstance(o, QScrollArea) and not getattr(o, "_repaints", False):
            o._repaints = True; bar = o.verticalScrollBar(); bar._last = bar.value()
            def scrolled(v, bar=bar, area=o):
                delta, bar._last = v - bar._last, v
                if theme.glass(): theme.kick(area.viewport(), delta)
                area.viewport().update()
            bar.valueChanged.connect(scrolled)
        if kind == QEvent.Type.Paint and isinstance(o, QCheckBox) and theme.glass():
            theme.paint_toggle(o); return True
        if kind == QEvent.Type.Paint and isinstance(o, QSlider) and theme.glass():
            theme.paint_slider(o); return True
        if kind == QEvent.Type.Wheel and isinstance(o, (QSlider, QComboBox)):
            e.ignore(); return True  # scrolling the page must not change volumes or settings
        if isinstance(o, QPushButton) and o.objectName() != "nav" and not theme.glass() and kind in (QEvent.Type.Enter, QEvent.Type.Leave):
            fx = o.graphicsEffect()
            if not fx:
                fx = QGraphicsDropShadowEffect(o); fx.setOffset(0, 0); fx.setBlurRadius(0); fx.setColor(QColor(self.get("c1", "#00ff66"))); o.setGraphicsEffect(fx)
            fx.setColor(QColor(self.get("c1", "#00ff66")))  # follows theme changes
            old = getattr(o, "_glow", None)
            try:
                if old: old.stop()
            except RuntimeError: pass
            o._glow = anim(o, 220, fx.blurRadius(), 24.0 if kind == QEvent.Type.Enter else 0.0, fx.setBlurRadius)
        elif isinstance(o, QDialog) and kind == QEvent.Type.Show:
            QTimer.singleShot(0, lambda: Cover(o, "#050505"))
        elif kind == QEvent.Type.Wheel and isinstance(o.parent(), QScrollArea):
            bar = o.parent().verticalScrollBar()
            goal = max(0, min(bar.maximum(), getattr(bar, "_goal", bar.value()) - e.angleDelta().y()))
            old = getattr(bar, "_anim", None)
            try:
                if old: old.stop()
            except RuntimeError: pass
            bar._goal = goal
            bar._anim = anim(bar, 240, bar.value(), goal, bar.setValue, lambda: delattr(bar, "_goal"))
            return True
        return False

class Dissolve(QWidget):
    """The previous page, drifting up as it fades. No relayout, so it stays smooth."""
    def __init__(self, win, picture, at):
        super().__init__(win); self.picture, self.v = picture, 1.0
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents); self.setGeometry(at); self.show(); self.raise_()
        anim(self, 380, 1.0, 0.0, lambda v: (setattr(self, "v", v), self.update()), self.deleteLater)
    def paintEvent(self, e):
        p = QPainter(self); p.setOpacity(self.v); p.drawPixmap(0, int(-18 * (1 - self.v)), self.picture)

def run(owner, ms, step, done=None):
    """Plain 0..1 progress; callers shape it themselves."""
    a = QVariantAnimation(owner); a.setDuration(ms); a.setStartValue(0.0); a.setEndValue(1.0); a.valueChanged.connect(step)
    if done: a.finished.connect(done)
    a.start(QAbstractAnimation.DeletionPolicy.DeleteWhenStopped); return a

class Switch(QWidget):
    """Page change: the old page sinks back while the new blocks spring in one after another."""
    def __init__(self, win, before, area, blocks, direction):
        super().__init__(win); self.win, self.before, self.area, self.blocks, self.dir, self.t = win, before, area, blocks, direction, 0.0
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents); self.setGeometry(area); self.show(); self.raise_()
        run(self, 720, lambda v: (setattr(self, "t", v), self.update()), self.deleteLater)
    def piece(self, p, pix, at, dy, scale, opacity):
        p.save(); p.setOpacity(opacity); c = QPointF(at.center()); p.translate(c.x(), c.y() + dy); p.scale(scale, scale)
        r = QRectF(-at.width() / 2, -at.height() / 2, at.width(), at.height())
        path = QPainterPath(); path.addRoundedRect(r, 20, 20); p.setClipPath(path); p.drawPixmap(r.topLeft(), pix); p.restore()
    def paintEvent(self, e):
        p = QPainter(self); p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        back = getattr(self.win.centralWidget(), "cache", None)
        if theme.glass() and back: p.drawPixmap(-self.area.x(), -self.area.y(), back)
        else: p.fillRect(self.rect(), QColor("#000"))
        out = min(1.0, self.t / .32)
        if out < 1: self.piece(p, self.before, self.rect(), -50 * self.dir * out * out, 1 - .05 * out, 1 - out)
        for n, (pix, at) in enumerate(self.blocks):
            x = max(0.0, min(1.0, (self.t - .12 - min(n, 6) * .055) / .52))
            ease = 1 + 2.3 * (x - 1) ** 3 + 1.3 * (x - 1) ** 2  # slight overshoot
            if x > 0: self.piece(p, pix, at, 70 * self.dir * (1 - ease), .92 + .08 * ease, min(1.0, x * 2))

def blocks(win, area):
    """Pictures of the things on the new page, as they will look once settled."""
    page = win.stack.currentWidget()
    inner = page.widget() if isinstance(page, QScrollArea) else page
    found = [win.hero] + inner.findChildren(QWidget, options=Qt.FindChildOption.FindDirectChildrenOnly)
    view = QRect(win.stack.mapTo(win, QPoint()), win.stack.size()).united(
        QRect(win.hero.mapTo(win, QPoint()), win.hero.size()) if win.hero.isVisible() else QRect())
    out = [(win.grab(QRect(area.x(), 0, area.width(), 70)), QRect(0, 0, area.width(), 70))]
    for w in found:
        r = QRect(w.mapTo(win, QPoint()), w.size()).intersected(view)
        if w.isVisible() and r.width() > 20 and r.height() > 20:
            out.append((win.grab(r), r.translated(-area.x(), -area.y())))
    return out
