"""Liquid Glass theme: grainy colour backdrop, glass stylesheet, theme-switch wipe."""
import random
from PyQt6.QtCore import *
from PyQt6.QtGui import *
from PyQt6.QtWidgets import *

def glass():
    return bool(QApplication.instance().property("glass"))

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
            q.fillRect(self.rect(), QColor("#27427a"))
            for x, y, radius, color in ((0, 0, .75, "#c25a5f"), (1, 0, .7, "#3d6fd6"), (.55, .3, .55, "#7a5bb5"),
                                        (.1, 1, .75, "#3f7a4a"), (.75, 1.05, .6, "#b49a52"), (1, .65, .45, "#2a8fa8")):
                g = QRadialGradient(w * x, h * y, max(w, h) * radius); c = QColor(color); g.setColorAt(0, c)
                c.setAlpha(0); g.setColorAt(1, c); q.fillRect(self.rect(), g)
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
    edge = "rgba(255,255,255,85)"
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
QCheckBox::indicator{{width:38px;height:20px;border-radius:10px;background:rgba(0,0,0,60);border:1px solid {edge}}} QCheckBox::indicator:checked{{background:{a}}}
QComboBox::drop-down{{border:none;background:transparent;width:26px}}
QScrollArea{{border:none}} QScrollBar:vertical{{width:8px;background:transparent}} QScrollBar::handle:vertical{{background:{edge};border-radius:4px;min-height:40px}}
QScrollBar::add-line,QScrollBar::sub-line{{height:0}} QComboBox QAbstractItemView{{background:#323c66;selection-background-color:{b}}}
QSlider::groove:horizontal{{height:8px;background:rgba(255,255,255,45);border-radius:4px}} QSlider::sub-page:horizontal{{background:{a};border-radius:4px}}
QSlider::handle:horizontal{{background:rgba(255,255,255,230);border:1px solid #fff;width:24px;margin:-6px 0;border-radius:10px}}"""
