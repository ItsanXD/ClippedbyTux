from i18n import T
import os, theme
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
        p.setClipRect(0, 0, self.width(), self.h); p.fillPath(path, QColor(self.get("banner", self.get("raw_c2", "#00a843")))); p.setClipping(False)  # or the avatar gets cut off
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
    section(T("Bio"), get("bio", "") or "No bio yet.")
    if not small:
        section(T("Member Since"), get("since", ""))
        section(T("Clips saved"), str(count))
    b = QPushButton(T("✎  Edit Profile"), objectName="edit"); b.setCursor(Qt.CursorShape.PointingHandCursor); b.clicked.connect(lambda: edit()); body.addWidget(b)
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
    box.addWidget(QPushButton("Use this crop", objectName="big", clicked=d.accept)); box.addWidget(QPushButton(T("Cancel"), clicked=d.reject))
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
    box.addWidget(QPushButton(T("Cancel"), clicked=d.reject))
    return (name.text().strip(), icon[0]) if d.exec() else None

def pick_clips(parent, paths):
    d, box = ui.popup(parent, "Add clips", "Tick the clips to add. They stay in My Clips." if paths else "No other clips to add.")
    items = QListWidget(); box.addWidget(items)
    for p in paths:
        it = QListWidgetItem(p.rsplit("/", 1)[-1].removesuffix(".mp4")); it.setData(Qt.ItemDataRole.UserRole, p); it.setCheckState(Qt.CheckState.Unchecked); items.addItem(it)
    box.addWidget(QPushButton("Add selected", objectName="big", clicked=d.accept)); box.addWidget(QPushButton(T("Cancel"), clicked=d.reject))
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
        rows = win.sql("SELECT id,name,icon,(SELECT COUNT(*) FROM folder_clips WHERE folder=id) FROM folders", refresh=False)
        top.addWidget(btn(T("＋  Create Folder"), create, "big")); top.addStretch()
        box.addWidget(Header("🗀", T("Folders"), f"{len(rows)} {T('folders')} · {sum(r[3] for r in rows)} {T('clips')}", win.get))
        grid = QGridLayout(); grid.setSpacing(14); box.addLayout(grid); cols = max(1, win.stack.width() // 300)
        for n, (fid, name, icon, count) in enumerate(rows):
            tile = Tile(lambda f=fid: go(f))
            if "/" in icon:
                face = QLabel(); face.setPixmap(QPixmap(icon).scaled(56, 56, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
            else:
                face = label(icon); face.setStyleSheet("font-size:46px")
            tile.box.addWidget(face); tile.box.addWidget(label(name, "title")); tile.box.addWidget(label(f"{count} {T('clips')}", "hint"))
            strip = QHBoxLayout(); tile.box.addLayout(strip)
            paths = [r[0] for r in win.sql("SELECT path FROM folder_clips WHERE folder=? LIMIT 3", (fid,), refresh=False)]
            for k in range(3): strip.addWidget(thumb(win.thumb_path(paths[k]) if k < len(paths) else "", 68, 42))
            grid.addWidget(tile, n // cols, n % cols)
        n = len(rows); new = Tile(create); new.setStyleSheet("#card{border:2px dashed #3a3a40}")
        plus = label("＋\nNew folder" if rows else "No folders yet!\n＋ Create one", "title"); plus.setAlignment(Qt.AlignmentFlag.AlignCenter); plus.setMinimumSize(230, 160)
        new.box.addWidget(plus); grid.addWidget(new, n // cols, n % cols)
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
    top.addWidget(btn(T("←  Folders"), lambda: go(None))); top.addWidget(label(name if "/" in icon else f"{icon}  {name}", "title"), 1)
    top.addWidget(btn(T("＋  Add Clip"), add, "big")); top.addWidget(btn(T("Delete folder"), drop))
    inside = {r[0] for r in win.sql("SELECT path FROM folder_clips WHERE folder=?", (win.opened,), refresh=False)}
    rows = [r for r in win.clips() if r[0] in inside]
    for r in rows: box.addWidget(win.card(*r, win.opened))
    if not rows: box.addWidget(label(T("This folder is empty."), "hint"))
    return page

def favorite(win, path, secs):
    tile = Tile(lambda: win.watch(path))
    tile.box.addWidget(thumb(win.thumb_path(path), 272, 154), 0, Qt.AlignmentFlag.AlignCenter)
    tile.box.addWidget(label(path.rsplit("/", 1)[-1].removesuffix(".mp4"))); row = QHBoxLayout(); tile.box.addLayout(row)
    row.addWidget(label(f"{secs:.0f} s · " + T("click to play"), "hint"), 1)
    r = QPushButton(T("Rename")); r.clicked.connect(lambda: win.watch(path, True)); row.addWidget(r)
    b = QPushButton(T("★ Unfavorite"), objectName="c1"); b.clicked.connect(lambda: win.sql("UPDATE clips SET fav=0 WHERE path=?", (path,))); row.addWidget(b)
    return tile

class Header(QFrame):
    """Gradient title banner with drifting symbols."""
    def __init__(self, symbol, title, sub, get):
        super().__init__(); self.symbol, self.title, self.sub, self.get, self.t = symbol, title, sub, get, 0.0; self.setFixedHeight(140)
        timer = QTimer(self); timer.timeout.connect(self.tick); timer.start(16)
    def tick(self):
        if self.isVisible() and self.window().isActiveWindow(): self.t += .016; self.update()
    def paintEvent(self, e):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        path = QPainterPath(); path.addRoundedRect(QRectF(self.rect()).adjusted(1, 1, -1, -1), 18, 18)
        c = QColor(self.get("c2", "#00a843")); g = QLinearGradient(0, 0, self.width(), 0); c.setAlpha(130); g.setColorAt(0, c); g.setColorAt(1, QColor("#111114"))
        p.fillPath(path, QColor(0, 0, 0, 0) if theme.glass() else QColor("#111114")); p.fillPath(path, g); p.setClipPath(path)
        c = QColor(self.get("c1", "#00ff66")); f = p.font()
        for i in range(14):
            c.setAlpha(35 + i * 37 % 90); p.setPen(c); f.setPixelSize(16 + i * 13 % 34); p.setFont(f)
            x = self.width() * (.35 + (i * .173 % .65)); y = (i * 47 - self.t * (8 + i % 5 * 4)) % 190 - 10
            p.drawText(QPointF(x, y), self.symbol)
        p.setPen(QColor("#1f2740" if theme.glass() else "#fff")); f.setBold(True); f.setPixelSize(32); p.setFont(f); p.drawText(26, 68, f"{self.symbol}  {self.title}")
        f.setBold(False); f.setPixelSize(15); p.setFont(f); p.drawText(28, 104, self.sub)

def thumb(path, w, h):
    out = QLabel(alignment=Qt.AlignmentFlag.AlignCenter); out.setFixedSize(w, h); pix = QPixmap(str(path))
    if pix.isNull():
        out.setText("▶"); out.setStyleSheet("background:#1a1a1e;border-radius:8px;color:#52525b")
    else:
        big = pix.scaled(w, h, Qt.AspectRatioMode.KeepAspectRatioByExpanding, Qt.TransformationMode.SmoothTransformation)
        out.setPixmap(theme.pearl(big.copy((big.width() - w) // 2, (big.height() - h) // 2, w, h)))
    return out

class Tile(QFrame):
    def __init__(self, click):
        super().__init__(objectName="card"); self.click = click; self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.box = QVBoxLayout(self); self.box.setContentsMargins(14, 14, 14, 14); self.box.setSpacing(8)
    def mouseReleaseEvent(self, e):
        if self.rect().contains(e.position().toPoint()): QTimer.singleShot(0, self.click)

def safe_target(path, new):
    """Path for a rename, refusing bad names and never overwriting."""
    new = new.strip().removesuffix(".mp4").strip()
    if not new or "/" in new or new.startswith(".") or len(new.encode()) > 200:
        raise ValueError("Use a name without / that doesn't start with a dot")
    target = os.path.join(os.path.dirname(path), new + ".mp4")
    if target != path and os.path.exists(target):
        raise ValueError("A clip with that name already exists")
    return target

def watch(win, path, renaming=False):
    from PyQt6.QtMultimedia import QAudioOutput, QMediaPlayer
    from PyQt6.QtMultimediaWidgets import QVideoWidget
    d, box = ui.popup(win, "▶  Watch clip", "Space: play or pause · F11: full screen · Esc: close")
    video = QVideoWidget(); video.setMinimumSize(640, 360); box.addWidget(video, 1)
    player, sound = QMediaPlayer(d), QAudioOutput(d); player.setVideoOutput(video); player.setAudioOutput(sound)
    def button(text, fn):
        b = QPushButton(text); b.setAutoDefault(False); b.clicked.connect(lambda: fn()); return b
    def toggle():
        player.pause() if player.playbackState() == QMediaPlayer.PlaybackState.PlayingState else player.play()
    def slider(most, value):
        s = QSlider(Qt.Orientation.Horizontal, maximum=most, value=value); s.setProperty("quiet", True); return s
    seek, clock, loud = slider(0, 0), QLabel("0:00"), slider(100, int(win.get("watch_volume", 100))); loud.setMaximumWidth(120)
    row = QHBoxLayout(); box.addLayout(row)
    play = button("⏯", toggle); row.addWidget(play); row.addWidget(seek, 1); row.addWidget(clock); row.addWidget(QLabel("🔊")); row.addWidget(loud)
    def full(): d.setWindowState(d.windowState() ^ Qt.WindowState.WindowFullScreen)
    row.addWidget(button("⛶", full))
    row.addWidget(button("Open externally", lambda: (player.pause(), QDesktopServices.openUrl(QUrl.fromLocalFile(current[0])))))
    player.durationChanged.connect(seek.setMaximum)
    def moved(ms):
        seek.blockSignals(True); seek.setValue(ms); seek.blockSignals(False)
        clock.setText(f"{ms//60000}:{ms//1000%60:02} / {player.duration()//60000}:{player.duration()//1000%60:02}")
    player.positionChanged.connect(moved); seek.valueChanged.connect(player.setPosition)
    loud.valueChanged.connect(lambda v: (sound.setVolume(v / 100), win.set("watch_volume", v))); sound.setVolume(loud.value() / 100)
    note = label("", "hint")
    player.errorOccurred.connect(lambda _, text: note.setText(f"Cannot play this clip: {text}"))
    name = QLineEdit(os.path.basename(path).removesuffix(".mp4")); current = [path]
    def rename():
        try:
            target = safe_target(current[0], name.text())
            player.stop(); player.setSource(QUrl())
            win.rename_clip(current[0], target); current[0] = target; note.setText("Renamed ✓")
        except (OSError, ValueError) as e:
            note.setText(f"Not renamed: {e}")
        player.setSource(QUrl.fromLocalFile(current[0])); player.play()
    last = QHBoxLayout(); box.addLayout(last); last.addWidget(name, 1)
    last.addWidget(button(T("Rename"), rename)); last.addWidget(button(T("Close"), d.accept)); box.addWidget(note)
    name.returnPressed.connect(rename)
    for key, fn in (("Space", toggle), ("F11", full)): QShortcut(QKeySequence(key), d, fn)
    d.finished.connect(lambda: (player.stop(), player.setSource(QUrl()), d.deleteLater()))
    d.resize(int(win.width() * .8), int(win.height() * .85))
    player.setSource(QUrl.fromLocalFile(path)); player.play()
    (name if renaming else play).setFocus(); d.open()
    return d, name, rename, player
