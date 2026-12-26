from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QPainter, QPainterPath, QPixmap
from PyQt6.QtWidgets import *

def glow(w, color, blur=28):
    e = QGraphicsDropShadowEffect(w); e.setBlurRadius(blur); e.setOffset(0, 0); e.setColor(QColor(color)); w.setGraphicsEffect(e)

def card(title, hint):
    f = QFrame(); f.setObjectName("card"); box = QVBoxLayout(f); box.setContentsMargins(20, 16, 20, 18)
    for text, name in ((title, "title"), (hint, "hint")):
        box.addWidget(QLabel(text, objectName=name, wordWrap=True))
    form = QFormLayout(); form.setVerticalSpacing(12); box.addLayout(form)
    return f, form

def popup(parent, title, hint):
    """Frameless, glowing dialog with a gradient header."""
    d = QDialog(parent); d.setWindowFlags(Qt.WindowType.Dialog | Qt.WindowType.FramelessWindowHint); d.setMinimumWidth(440)
    outer = QVBoxLayout(d); outer.setContentsMargins(2, 2, 2, 2); frame = QFrame(); frame.setObjectName("popup"); outer.addWidget(frame)
    box = QVBoxLayout(frame); box.setContentsMargins(0, 0, 0, 20)
    head = QLabel(title, objectName="banner"); box.addWidget(head)
    body = QVBoxLayout(); body.setContentsMargins(22, 8, 22, 0); body.setSpacing(10); box.addLayout(body)
    body.addWidget(QLabel(hint, objectName="hint", wordWrap=True))
    return d, body

def avatar(path, letter, c1, size=96):
    out = QPixmap(size, size); out.fill(Qt.GlobalColor.transparent); p = QPainter(out)
    p.setRenderHint(QPainter.RenderHint.Antialiasing); clip = QPainterPath(); clip.addEllipse(0, 0, size, size); p.setClipPath(clip)
    src = QPixmap(path)
    if src.isNull():
        p.fillRect(out.rect(), QColor(c1)); f = p.font(); f.setPixelSize(size // 2); f.setBold(True); p.setFont(f)
        p.setPen(QColor("#000")); p.drawText(out.rect(), Qt.AlignmentFlag.AlignCenter, letter.upper())
    else:
        p.drawPixmap(out.rect(), src)
    p.end(); return out
