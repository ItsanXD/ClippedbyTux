from PyQt6.QtCore import *
from PyQt6.QtGui import *
from PyQt6.QtWidgets import *
import ui

ICONS = "📁 🎮 🔥 😂 🏆 💀 🎯 🎵 ⭐ 🚗 ⚔ 👾".split()

def label(text, name=""):
    w = QLabel(text, objectName=name, wordWrap=True); w.setTextFormat(Qt.TextFormat.PlainText); return w

class Banner(QWidget):
    def __init__(self, get, h, size):
        super().__init__(); self.get, self.h, self.size_ = get, h, size; self.setFixedHeight(h + size // 2 + 8)
    def resizeEvent(self, e):  # banner keeps the 5:1 shape the cropper shows
        self.h = self.width() // 5; self.setFixedHeight(self.h + self.size_ // 2 + 8)
    def paintEvent(self, e):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        path = QPainterPath(); path.addRoundedRect(QRectF(0, 0, self.width(), self.h + 20), 14, 14)
        p.setClipRect(0, 0, self.width(), self.h); p.fillPath(path, QColor(self.get("banner", self.get("c2", "#00a843")))); p.setClipping(False)  # or the avatar gets cut off
        pix = QPixmap(self.get("banner_img", ""))
        if not pix.isNull():
            p.setClipRect(0, 0, self.width(), self.h); p.setClipPath(path, Qt.ClipOperation.IntersectClip)
            p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform); p.drawPixmap(QRect(0, 0, self.width(), self.h), pix); p.setClipping(False)
        s, x, y = self.size_, 18, self.h - self.size_ // 2
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor("#111114")); p.drawEllipse(x - 6, y - 6, s + 12, s + 12)
        p.drawPixmap(x, y, ui.avatar(self.get("pic", ""), (self.get("display", "") or "?")[0], self.get("c1", "#00ff66"), s))

def profile_card(get, small, count, edit):
    card = QFrame(objectName="profile"); box = QVBoxLayout(card); box.setContentsMargins(1, 1, 1, 16); box.setSpacing(0)
    box.addWidget(Banner(get, 64 if small else 150, 76 if small else 130))
    body = QVBoxLayout(); body.setContentsMargins(18, 6, 18, 0); body.setSpacing(8); box.addLayout(body)
    body.addWidget(label(get("display", "") or "No name yet", "title"))
    body.addWidget(label(get("user", ""), "hint"))
    def section(head, text):
        panel = QFrame(objectName="section"); v = QVBoxLayout(panel); v.addWidget(label(head, "hint")); v.addWidget(label(text)); body.addWidget(panel)
    section("Bio", get("bio", "") or "No bio yet.")
    if not small:
        section("Member Since", get("since", ""))
        section("Clips saved", str(count))
    b = QPushButton("✎  Edit Profile", objectName="edit"); b.setCursor(Qt.CursorShape.PointingHandCursor); b.clicked.connect(lambda: edit()); body.addWidget(b)
    if not small: box.addStretch()
    return card

class Cropper(QWidget):
    """Drag to move, slider or wheel to zoom. The frame is exactly what gets saved."""
    def __init__(self, img, zoom):
        super().__init__(); self.img, self.zoom, self.slider = img, 1.0, zoom; self.setFixedSize(640, 128)
        self.x, self.y, self.last = img.width() / 2, img.height() / 2, None; self.setCursor(Qt.CursorShape.OpenHandCursor)
        zoom.valueChanged.connect(lambda v: (setattr(self, "zoom", v / 100), self.update()))
    def source(self):
        scale = max(640 / self.img.width(), 128 / self.img.height()) * self.zoom
        w, h = 640 / scale, 128 / scale
        self.x = min(max(self.x, w / 2), self.img.width() - w / 2); self.y = min(max(self.y, h / 2), self.img.height() - h / 2)
        return QRectF(self.x - w / 2, self.y - h / 2, w, h)
    def paintEvent(self, e):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform); p.drawImage(QRectF(self.rect()), self.img, self.source())
    def mousePressEvent(self, e): self.last = e.position()
    def mouseMoveEvent(self, e):
        if self.last is None: return
        k = self.source().width() / 640; d = e.position() - self.last; self.last = e.position()
        self.x -= d.x() * k; self.y -= d.y() * k; self.update()
    def mouseReleaseEvent(self, e): self.last = None
    def wheelEvent(self, e): self.slider.setValue(self.slider.value() + e.angleDelta().y() // 12)

def crop_banner(parent, path, out):
    reader = QImageReader(path); reader.setAutoTransform(True); img = reader.read()
    if img.isNull(): return False
    d, box = ui.popup(parent, "Crop banner", "Drag the picture to position it. Use the slider or scroll to zoom.")
    zoom = QSlider(Qt.Orientation.Horizontal, minimum=100, maximum=500); crop = Cropper(img, zoom)
    box.addWidget(crop); box.addWidget(zoom)
    box.addWidget(QPushButton("Use this crop", objectName="big", clicked=d.accept)); box.addWidget(QPushButton("Cancel", clicked=d.reject))
    return bool(d.exec()) and img.copy(crop.source().toRect()).scaled(1600, 320, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation).save(out)

def new_folder(parent):
    """Returns (name, icon) or None. Icon is an emoji or an image path."""
    d, box = ui.popup(parent, "Create folder", "Give it a name and pick an icon.")
    name = QLineEdit(placeholderText="Folder name", maxLength=40); box.addWidget(name)
    grid = QGridLayout(); box.addLayout(grid); group = QButtonGroup(d); icon = [ICONS[0]]
    for i, ch in enumerate(ICONS):
        b = QPushButton(ch, objectName="pick", checkable=True, checked=i == 0); group.addButton(b); grid.addWidget(b, i // 6, i % 6)
        b.clicked.connect(lambda _, c=ch: icon.__setitem__(0, c))
    def image():
        path = QFileDialog.getOpenFileName(d, "Icon", "", "Images (*.png *.jpg *.jpeg)")[0]
        if path: icon[0] = path; own.setText("✓ Custom image chosen")
    own = QPushButton("Use my own image…"); own.clicked.connect(image); box.addWidget(own)
    ok = QPushButton("Create", objectName="big"); ok.clicked.connect(lambda: name.text().strip() and d.accept()); box.addWidget(ok)
    box.addWidget(QPushButton("Cancel", clicked=d.reject))
    return (name.text().strip(), icon[0]) if d.exec() else None

def pick_clips(parent, paths):
    d, box = ui.popup(parent, "Add clips", "Tick the clips to add. They stay in My Clips." if paths else "No other clips to add.")
    items = QListWidget(); box.addWidget(items)
    for p in paths:
        it = QListWidgetItem(p.rsplit("/", 1)[-1]); it.setData(Qt.ItemDataRole.UserRole, p); it.setCheckState(Qt.CheckState.Unchecked); items.addItem(it)
    box.addWidget(QPushButton("Add selected", objectName="big", clicked=d.accept)); box.addWidget(QPushButton("Cancel", clicked=d.reject))
    if not d.exec(): return []
    return [items.item(i).data(Qt.ItemDataRole.UserRole) for i in range(items.count()) if items.item(i).checkState() == Qt.CheckState.Checked]

def folders_page(win):
    page = QWidget(); box = QVBoxLayout(page); box.setAlignment(Qt.AlignmentFlag.AlignTop); top = QHBoxLayout(); box.addLayout(top)
    def btn(text, fn, name=""):
        b = QPushButton(text, objectName=name); b.clicked.connect(lambda: fn()); return b
    def create():
        made = new_folder(win)
        if made: win.sql("INSERT INTO folders(name,icon) VALUES(?,?)", made)
    def go(fid): win.opened = fid; win.refresh()
    found = win.sql("SELECT name,icon FROM folders WHERE id=?", (win.opened,), refresh=False) if win.opened else []
    if not found:
        top.addWidget(btn("＋  Create Folder", create, "big")); top.addStretch()
        grid = QGridLayout(); box.addLayout(grid)
        rows = win.sql("SELECT id,name,icon,(SELECT COUNT(*) FROM folder_clips WHERE folder=id) FROM folders", refresh=False)
        for n, (fid, name, icon, count) in enumerate(rows):
            custom = "/" in icon
            tile = btn(f"{name}\n{count} clips" if custom else f"{icon}\n{name}\n{count} clips", lambda f=fid: go(f), "tile")
            if custom: tile.setIcon(QIcon(icon)); tile.setIconSize(QSize(48, 48))
            grid.addWidget(tile, n // 3, n % 3)
        if not rows: box.addWidget(label("No folders yet!", "hint"))
        return page
    name, icon = found[0]
    def add():
        have = {r[0] for r in win.sql("SELECT path FROM folder_clips WHERE folder=?", (win.opened,), refresh=False)}
        for path in pick_clips(win, [r[0] for r in win.clips() if r[0] not in have]):
            win.sql("INSERT OR IGNORE INTO folder_clips VALUES(?,?)", (win.opened, path))
    def drop():
        if win.confirm("Delete folder?", "Your clips are not deleted."):
            fid, win.opened = win.opened, None
            win.sql("DELETE FROM folder_clips WHERE folder=?", (fid,), refresh=False); win.sql("DELETE FROM folders WHERE id=?", (fid,))
    top.addWidget(btn("←  Folders", lambda: go(None))); top.addWidget(label(name if "/" in icon else f"{icon}  {name}", "title"), 1)
    top.addWidget(btn("＋  Add Clip", add, "big")); top.addWidget(btn("Delete folder", drop))
    inside = {r[0] for r in win.sql("SELECT path FROM folder_clips WHERE folder=?", (win.opened,), refresh=False)}
    rows = [r for r in win.clips() if r[0] in inside]
    for r in rows: box.addWidget(win.card(*r, win.opened))
    if not rows: box.addWidget(label("This folder is empty.", "hint"))
    return page
