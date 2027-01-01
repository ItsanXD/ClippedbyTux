from i18n import T
import os, sqlite3, subprocess, sys, threading
from PyQt6.QtCore import *
from PyQt6.QtGui import *
from PyQt6.QtNetwork import QLocalServer, QLocalSocket
from PyQt6.QtWidgets import *
import core, hotkey, extras, shutil, json, ui, i18n, theme, fx, pages, time

cfg = None
def get(k, d):
    if k == "raw_c2": return cfg.value("c2", d)
    if k in ("c1", "c2") and cfg.value("glass", False, bool): return "#ffffff" if k == "c1" else "#8499cc"
    return cfg.value(k, d, type(d))

def apply_theme():
    on = get("glass", False)
    extras.GLASS = on
    QApplication.instance().setProperty("glass", on)
    QApplication.instance().setStyleSheet(style())

def style():
    if get("glass", False): return theme.style(get("c1", "#00ff66"), get("c2", "#00a843"))
    a, b = get("c1", "#00ff66"), get("c2", "#00a843")
    g = f"qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 {a},stop:1 {b})"
    return f"""QWidget{{background:#000;color:#f4f4f5;font-size:14px}} QLabel,QCheckBox,#clear,#clear QWidget{{background:transparent}}
#side,#side QLabel{{background:#0b0b0d}} #side QPushButton{{background:transparent}}
QPushButton,QComboBox,QLineEdit,QKeySequenceEdit,QTextEdit{{background:#1a1a1e;border:1px solid #303036;border-radius:10px;padding:9px}}
QPushButton:hover,QComboBox:hover,QLineEdit:hover{{background:#232328;border-color:{b}}} QPushButton:pressed{{background:{b};color:#000}}
QLineEdit:focus,QTextEdit:focus,QComboBox:focus{{border:1px solid {a}}}
#side #nav{{text-align:left;border:none;padding:13px 16px;color:#a1a1aa}} #side #nav:hover{{background:#151518;color:#fff}} #side #nav:checked{{background:#1d1d21;color:#fff}}
#big{{background:{g};border:none;color:#000;font-size:17px;font-weight:bold;padding:14px 28px}}
#title{{font-size:21px;font-weight:bold}} #hint{{color:#a1a1aa;font-size:13px}} #c1{{color:{a}}} #c2{{color:{b}}}
#stat{{background:rgba(32,32,36,215);border:1px solid #34343a;border-radius:12px;padding:12px}}
#card{{background:#111114;border:1px solid #27272c;border-radius:14px}} #card:hover{{background:#16161a;border-color:{b}}}
#profile{{background:#111114;border:1px solid #2c2c31;border-radius:14px}} #profile QWidget{{background:transparent}}
#profile #section{{background:#1a1a1e;border-radius:10px}} #profile #edit{{background:{g};color:#000;font-weight:bold;border:none;border-radius:8px}}
#tile{{background:#111114;font-size:18px;padding:22px}} #pick{{font-size:22px}} #pick:checked{{border:2px solid {a}}} QListWidget{{background:#1a1a1e;border-radius:10px}}
#tip,#popup{{background:#111114;border:2px solid {g};border-radius:18px}}
#banner{{background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 {b},stop:.6 #17171b,stop:1 #0e0e10);font-size:22px;font-weight:bold;padding:18px 22px;border-radius:14px}}
QCheckBox::indicator{{width:38px;height:20px;border-radius:10px;background:#27272c;border:1px solid #3a3a40}} QCheckBox::indicator:checked{{background:{g}}}
QScrollArea{{border:none}} QScrollBar:vertical{{width:8px;background:transparent}} QScrollBar::handle:vertical{{background:#3a3a40;border-radius:4px;min-height:40px}} QScrollBar::handle:vertical:hover{{background:{b}}}
QScrollBar::add-line,QScrollBar::sub-line{{height:0}} QComboBox QAbstractItemView{{background:#1a1a1e;selection-background-color:{b};selection-color:#000}}
QSlider,QSlider::groove:horizontal{{background:transparent}} QSlider::groove:horizontal{{height:6px;background:#2a2a30;border-radius:3px}} QSlider::sub-page:horizontal{{background:{g};border-radius:3px}}
QSlider::handle:horizontal{{background:#fff;border:3px solid {a};width:12px;margin:-6px 0;border-radius:9px}}"""

def button(text, fn, name=""):
    w = QPushButton(text); w.setObjectName(name); w.clicked.connect(lambda: fn()); return w

class Card(QFrame):
    def __init__(self, win, path, secs, fav, folder=None):
        super().__init__(); self.setObjectName("card"); self.path, self.win = path, win
        grid = get("layout", "List") == "Grid"
        box = QVBoxLayout(self) if grid else QHBoxLayout(self)
        thumb = core.DATA / (os.path.basename(path) + ".jpg")
        if get("layout", "List") != "Compact":
            pic = QLabel(); box.setContentsMargins(16, 12, 16, 14); pic.setPixmap(theme.pearl(QPixmap(str(thumb)).scaledToWidth(148, Qt.TransformationMode.SmoothTransformation))); box.addWidget(pic)
        box.addWidget(QLabel(f"{os.path.basename(path).removesuffix('.mp4')}\n{secs:.0f} s · {os.path.getsize(path)/1e6:.1f} MB"), 1)
        self.fav = fav
        self.star = button("★" if fav else "☆", lambda: win.sql("UPDATE clips SET fav=? WHERE path=?", (not fav, path)))
        self.star.setVisible(bool(fav)); box.addWidget(self.star)
        box.addWidget(button(T("▶ Watch"), self.play)); box.addWidget(button(T("Rename"), lambda: win.watch(path, True))); box.addWidget(button(T("Remove"), lambda: win.sql("DELETE FROM folder_clips WHERE folder=? AND path=?", (folder, path))) if folder else button(T("Delete"), lambda: win.delete(path)))
    def play(self): self.win.watch(self.path)
    def enterEvent(self, e): self.star.show()
    def leaveEvent(self, e): self.star.setVisible(bool(self.fav))

class Tour(QWidget):
    def __init__(self, win, steps):
        super().__init__(win); self.win, self.steps, self.i, self.hole = win, steps, 0, QRect()
        self.tip = QFrame(self); self.tip.setObjectName("tip"); box = QVBoxLayout(self.tip)
        self.text = QLabel(wordWrap=True); box.addWidget(self.text); row = QHBoxLayout(); box.addLayout(row)
        for t, f in ((T("Back"), lambda: self.go(self.i-1)), (T("Next / Finish"), lambda: self.go(self.i+1)), (T("Skip"), self.end)):
            row.addWidget(button(t, f))
        self.anim = QVariantAnimation(self, duration=300)
        self.anim.valueChanged.connect(lambda r: (setattr(self, "hole", r), self.update()))
        self.resize(win.size()); self.show(); self.go(0)
    def go(self, i):
        if i >= len(self.steps): return self.end()
        self.i = max(i, 0); page, target, text = self.steps[self.i]
        self.win.show_page(page); QApplication.processEvents()
        if page == 4: self.win.stack.widget(4).ensureWidgetVisible(target); QApplication.processEvents()
        r = QRect(target.mapTo(self.win, QPoint()), target.size()).adjusted(-6, -6, 6, 6)
        self.anim.setStartValue(self.hole if self.hole.isValid() else r); self.anim.setEndValue(r); self.anim.start()
        self.text.setText(f"{self.i+1}/{len(self.steps)}  {T(text)}")
        if text.startswith("Voice training"): QTimer.singleShot(400, lambda: self.win.train(5))
        self.tip.setGeometry(self.width()-400, self.height()-210 if r.center().y() < self.height()/2 else 80, 380, 180)
    def end(self):
        cfg.setValue("toured", True); self.hide(); self.deleteLater()
    def paintEvent(self, e):
        p = QPainter(self); shade = QPainterPath(); shade.addRect(QRectF(self.rect())); shade.addRect(QRectF(self.hole))
        p.fillPath(shade, QColor(0, 0, 0, 200)); p.setPen(QPen(QColor(get("c1", "#00ff66")), 3)); p.drawRect(self.hole)

def sound_for(o):
    text = o.text() if isinstance(o, QAbstractButton) else ""
    if o.objectName() == "nav": return "settings" if T("Settings") in text else "nav"
    if "★" in text or "☆" in text: return "star"
    w = o.window()
    if isinstance(w, Window) and w.stack.widget(4).isAncestorOf(o): return "settings"
    return "click"

class Clicks(QObject):
    def eventFilter(self, o, e):
        kind = e.type()
        hit = (isinstance(o, (QAbstractButton, QSlider)) and kind == QEvent.Type.MouseButtonRelease) or \
              (isinstance(o, QComboBox) and kind == QEvent.Type.MouseButtonPress)
        if hit and get("sounds", True) and not o.property("quiet"): extras.play(sound_for(o), get("sfx", 100))
        return False

class Window(QMainWindow):
    msg = pyqtSignal(str); trig = pyqtSignal()
    def __init__(self):
        super().__init__(); self.setWindowTitle("ClippedbyTux"); self.resize(1000, 680)
        core.DATA.mkdir(parents=True, exist_ok=True)
        self.db = core.DATA / "clips.db"; self.rec = self.stop_voice = None; self.busy = False
        self.sql("CREATE TABLE IF NOT EXISTS clips(path TEXT PRIMARY KEY, secs REAL, fav INT DEFAULT 0)", refresh=False)
        root = theme.Backdrop(); self.setCentralWidget(root); row = QHBoxLayout(root)
        row.setContentsMargins(0, 0, 0, 0); row.setSpacing(0)
        self.side = QFrame(objectName="side"); side = QVBoxLayout(self.side); side.setContentsMargins(12, 18, 12, 14); side.setSpacing(6); row.addWidget(self.side)
        line = self.line = QFrame(); line.setFixedWidth(1); line.setStyleSheet("background:qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #222226,stop:.5 #55555e,stop:1 #222226)"); row.addWidget(line)
        main = QVBoxLayout(); main.setContentsMargins(18, 14, 18, 14); main.setSpacing(14); row.addLayout(main, 1)
        top = QHBoxLayout(); main.addLayout(top); self.status = QLabel(); top.addWidget(self.status, 1)
        self.me = button("", lambda: self.show_page(3)); self.me.setLayoutDirection(Qt.LayoutDirection.RightToLeft); top.addWidget(self.me)
        hero = fx.Hero(get); h = QVBoxLayout(hero); h.setContentsMargins(20, 18, 20, 34); first = QHBoxLayout(); h.addLayout(first)
        title = QLabel(T("Ready to clip")); title.setObjectName("title"); first.addWidget(title, 1)
        first.addWidget(button(T("Open clips folder"), lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(self.folder.text()))))
        first.addWidget(button(T("● Clip now"), self.clip, "big"))
        stats = QHBoxLayout(); h.addLayout(stats); self.stats = [QLabel() for _ in range(4)]
        for s in self.stats: s.setObjectName("stat"); stats.addWidget(s)
        self.hero = hero; main.addWidget(hero)
        self.stack = QStackedWidget(); main.addWidget(self.stack)
        brand = QHBoxLayout(); side.addLayout(brand); mark = QLabel()
        mark.setPixmap(QPixmap(os.path.join(os.path.dirname(__file__), "mark.png")).scaled(38, 38, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
        self.mark, self.mark_art = mark, mark.pixmap().copy(); brand.addWidget(mark); brand.addWidget(QLabel("ClippedbyTux", objectName="title"), 1)
        self.nav, self.lists = [], []
        for i, name in enumerate((T("▶  My Clips"), T("★  Favorites"), T("🗀  Folders"), T("●  Profile"), T("⚙  Settings"))):
            b = button(name, lambda i=i: self.show_page(i), "nav"); b.setCheckable(True); b.setFixedWidth(170)
            if i == 4: side.addStretch()
            side.addWidget(b); self.nav.append(b)
        for _ in range(2):
            area = QScrollArea(widgetResizable=True); self.stack.addWidget(area); self.lists.append(area)
        for _ in range(2):
            self.stack.addWidget(QScrollArea(widgetResizable=True))
        self.opened = None
        self.sql("CREATE TABLE IF NOT EXISTS folders(id INTEGER PRIMARY KEY, name TEXT, icon TEXT)", refresh=False)
        self.sql("CREATE TABLE IF NOT EXISTS folder_clips(folder INT, path TEXT, UNIQUE(folder,path))", refresh=False)
        if not get("since", ""): cfg.setValue("since", time.strftime("%d %b %Y"))
        self.pop = None
        self.bar = QFrame(self.side); self.settings(); os.makedirs(self.folder.text(), exist_ok=True)
        self.msg.connect(self.say); self.trig.connect(self.clip)
        self.tray = QSystemTrayIcon(QIcon(str(core.DATA.parent / "none")), self)
        self.tray.setIcon(QApplication.windowIcon()); menu = QMenu(self)
        menu.addAction("Open", self.showNormal); menu.addAction("Save clip", self.clip); menu.addAction("Quit", QApplication.quit)
        self.tray.setContextMenu(menu); self.tray.show()
        QShortcut(QKeySequence("F11"), self, lambda: self.setWindowState(self.windowState() ^ Qt.WindowState.WindowFullScreen)); self.me.installEventFilter(self); self.header(); self.show_page(0)

    def settings(self):
        page = QWidget(); col = QVBoxLayout(page); col.setSpacing(18); col.setContentsMargins(6, 6, 18, 18)
        area = QScrollArea(widgetResizable=True); area.setWidget(page); self.stack.addWidget(area)
        head = QHBoxLayout(); col.addLayout(head); head.addWidget(QLabel(T("⚙  Settings"), objectName="banner"), 1)
        lang = QComboBox()
        for code, title in i18n.LANGS.items(): lang.addItem("🌐  " + title, code)
        lang.setCurrentIndex(lang.findData(get("lang", "en"))); lang.currentIndexChanged.connect(lambda: self.language(lang.currentData()))
        head.addWidget(lang, 0, Qt.AlignmentFlag.AlignTop)
        def card(title, hint):
            box, form = ui.card(title, hint); col.addWidget(box); return form
        def combo(key, items, default, after=lambda: None, edit=False):
            c = QComboBox(); c.setEditable(edit)
            for item in items: c.addItem(T(item), item)
            saved = get(key, default); c.setCurrentIndex(c.findData(saved))
            if edit: c.setCurrentText(saved)
            c.currentTextChanged.connect(lambda v: (cfg.setValue(key, v if edit else c.currentData()), after())); return c
        f = card(T("✂  Clipping"), T("How much of the past to save, and the key that saves it."))
        self.length = combo("len", ["15", "30", "45", "60"], "30", self.refresh); f.addRow(T("Clip length (seconds)"), self.length)
        self.keys = QKeySequenceEdit(QKeySequence(get("key", "Ctrl+Alt+C"))); f.addRow(T("Clip shortcut"), self.keys)
        f.addRow("", button(T("Apply shortcut"), self.bind))
        f = card(T("🎙  Voice activation"), T('Say "Name, clip that". Training helps it recognise your voice.'))
        self.mic = QComboBox(); self.mic.addItem(T("System default"), "")
        try:
            out = subprocess.check_output(["pactl", "-f", "json", "list", "sources"], env={**os.environ, "LC_ALL": "C.UTF-8"})
            for dev in json.loads(out):
                if not dev["name"].endswith(".monitor"): self.mic.addItem(dev.get("description") or dev["name"], dev["name"])
        except (OSError, ValueError, subprocess.CalledProcessError): pass
        self.mic.setCurrentIndex(max(0, self.mic.findData(get("mic", ""))))
        self.mic.currentIndexChanged.connect(lambda: (cfg.setValue("mic", self.mic.currentData()), self.record(), self.voice()))
        f.addRow(T("Microphone"), self.mic)
        self.name = QLineEdit(get("name", "Tux")); f.addRow(T("Voice name"), self.name)
        f.addRow("", button(T("Apply name and test"), self.rename))
        f.addRow(T("Voice training"), button(T("Record 5 samples"), lambda: self.train(5)))
        chat = QCheckBox(T("Let people in voice chat make clips")); chat.setChecked(get("chat", False))
        chat.toggled.connect(lambda v: cfg.setValue("chat", v)); f.addRow("", chat)
        self.chat_state = QLabel(objectName="hint", wordWrap=True); f.addRow("", self.chat_state)
        f = card(T("🎚  Audio mix"), T("Volume of each source in your saved clips."))
        self.vol = []
        for key, label in (("v_voice", T("Voice Chat Volume")), ("v_game", T("Ingame Volume")), ("v_mic", T("Microphone Volume"))):
            s = QSlider(Qt.Orientation.Horizontal, maximum=100); s.setValue(get(key, 100)); n = QLabel(f"{s.value()}%")
            s.valueChanged.connect(lambda v, k=key, n=n: (cfg.setValue(k, v), n.setText(f"{v}%")))
            h = QHBoxLayout(); h.addWidget(s); h.addWidget(n); f.addRow(label, h); self.vol.append(s)
        f.addRow(T("Voice chat app"), combo("app", ["WEBRTC VoiceEngine", "Discord", "vesktop"], "WEBRTC VoiceEngine", self.record, True))
        snd = QCheckBox(T("Play click and clip sounds")); snd.setChecked(get("sounds", True)); snd.toggled.connect(lambda v: cfg.setValue("sounds", v)); f.addRow("", snd)
        level = QSlider(Qt.Orientation.Horizontal, maximum=100, value=get("sfx", 100)); percent = QLabel(f"{level.value()}%")
        level.valueChanged.connect(lambda v: (cfg.setValue("sfx", v), percent.setText(f"{v}%")))
        h = QHBoxLayout(); h.addWidget(level); h.addWidget(percent); f.addRow(T("App sound volume"), h)
        f = card(T("🎨  Appearance"), T("Make it yours."))
        switch = QCheckBox(T("Liquid Glass theme")); switch.setChecked(get("glass", False)); switch.setProperty("quiet", True); switch.toggled.connect(lambda v: self.set_glass(v, switch)); f.addRow("", switch)
        f.addRow(T("Clip layout"), combo("layout", ["List", "Grid", "Compact"], "List", self.refresh))
        for key, default, label in (("c1", "#00ff66", T("Outline color")), ("c2", "#00a843", T("Gradient color"))):
            f.addRow(label, button(T("●  Choose color…"), lambda k=key, d=default: self.color(k, d), key))
        f.addRow("", button(T("Reset colors"), lambda: (cfg.remove("c1"), cfg.remove("c2"), QApplication.instance().setStyleSheet(style()))))
        f = card(T("💾  Storage and help"), T("Where new clips are saved."))
        self.folder = button(get("folder", os.path.expanduser("~/Videos/Clips")), self.pick); f.addRow(T("Folder"), self.folder)
        f.addRow("", button(T("Replay tour"), self.tour))

    def chat_tick(self):
        on = get("chat", False)
        self.chat.config = (on, get("name", "Tux"), get("app", "WEBRTC VoiceEngine"))
        state = self.chat.error or T("Listening to voice chat" if self.chat.procs else "Waiting for the voice chat app")
        self.chat_state.setText(state if on else "")
    def language(self, code):
        cfg.setValue("lang", code); cfg.sync()
        if self.rec: self.rec.stop()
        if self.stop_voice: self.stop_voice()
        self.chat.stop()
        os.execv(sys.executable, [sys.executable, *sys.argv])  # restart so every label is rebuilt
    def set_glass(self, on, source):
        before = self.grab()
        centre = source.mapTo(self, QPoint(20, source.height() // 2))
        cfg.setValue("glass", on)
        for b in self.findChildren(QPushButton): b.setGraphicsEffect(None)
        apply_theme(); self.header(); self.slide(self.nav[self.stack.currentIndex()]); self.refresh()
        theme.Wipe(self, before, centre)
        if get("sounds", True): extras.play("whoosh", get("sfx", 100))
    def color(self, key, default):
        c = QColorDialog.getColor(QColor(get(key, default)), self)
        if c.isValid(): cfg.setValue(key, c.name()); QApplication.instance().setStyleSheet(style())
    def pick(self):
        d = QFileDialog.getExistingDirectory(self, "Clip folder", self.folder.text())
        if d: self.folder.setText(d); cfg.setValue("folder", d)
    def show_page(self, i):
        old = self.stack.currentIndex()
        left = self.side.width() + 1
        area = QRect(left, 0, self.width() - left, self.height())
        before = self.grab(area) if self.isVisible() else None
        self.stack.setCurrentIndex(i); self.hero.setVisible(i < 2); self.opened = None
        for n, b in enumerate(self.nav): b.setChecked(n == i)
        self.refresh()
        if before and not self.findChild(Tour):
            for leftover in self.findChildren(fx.Switch): leftover.hide(); leftover.deleteLater()
            QApplication.sendPostedEvents()  # lay out the new page without running timers or animations
            fx.Switch(self, before, area, fx.blocks(self, area), 1 if i >= old else -1)
        QTimer.singleShot(0, lambda: self.slide(self.nav[i]))
    def slide(self, b):
        art = self.mark_art.copy()  # the white silhouette turns dark on the pale theme
        if theme.glass():
            paint = QPainter(art); paint.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceIn); paint.fillRect(art.rect(), QColor("#1f2740")); paint.end()
        self.mark.setPixmap(art)
        soft = theme.glass(); self.line.setVisible(not soft)
        self.bar.setObjectName("lens" if soft else "")
        self.bar.setStyleSheet("background:transparent;border:none" if soft else f"background:{get('c1', '#00ff66')};border-radius:2px")
        end = b.geometry() if soft else QRect(2, b.y() + 8, 4, b.height() - 16)
        start = self.bar.geometry() if self.bar.isVisible() and self.bar.width() == end.width() else end
        self.bar.show(); self.bar.setGeometry(start); self.bar.lower() if soft else self.bar.raise_()
        lead, trail = QEasingCurve(QEasingCurve.Type.OutQuint), QEasingCurve(QEasingCurve.Type.InOutCubic)
        down = end.y() > start.y()
        def step(t):
            a, z = lead.valueForProgress(t), trail.valueForProgress(t)
            top = start.top() + (end.top() - start.top()) * (z if down else a)
            low = start.bottom() + (end.bottom() - start.bottom()) * (a if down else z)
            self.bar.setGeometry(end.x(), round(top), end.width(), round(low - top) + 1)
        if getattr(self, "gliding", None):
            try: self.gliding.stop()
            except RuntimeError: pass
        self.gliding = fx.run(self, 520, step)
    def sql(self, q, args=(), refresh=True):
        con = sqlite3.connect(self.db)
        with con: rows = con.execute(q, args).fetchall()
        con.close()
        if refresh: QTimer.singleShot(0, self.refresh)
        return rows
    def refresh(self):
        i = self.stack.currentIndex()
        if i == 2: return self.stack.widget(2).setWidget(pages.folders_page(self))
        if i == 3:
            page = QWidget(); box = QHBoxLayout(page); card = pages.profile_card(get, False, len(self.clips()), self.profile)
            box.setContentsMargins(0, 0, 0, 0); box.addWidget(card, 1); return self.stack.widget(3).setWidget(page)
        if i > 3: return
        self.hero.setVisible(i == 0)
        all_ = [r for r in self.sql("SELECT path,fav FROM clips", refresh=False) if os.path.exists(r[0])]
        free = shutil.disk_usage(self.folder.text()).free / 1e9 if os.path.isdir(self.folder.text()) else 0
        for s, t in zip(self.stats, (f"{T('Clips')}\n{len(all_)}", f"{T('Favorites')}\n{sum(r[1] for r in all_)}", f"{T('Free space')}\n{free:.0f} GB", f"{T('Clip length')}\n{self.length.currentText()} s")): s.setText(t)
        page = QWidget(); g = QGridLayout(page); g.setAlignment(Qt.AlignmentFlag.AlignTop)
        rows = [r for r in self.sql("SELECT path,secs,fav FROM clips ORDER BY rowid DESC", refresh=False) if os.path.exists(r[0]) and (i == 0 or r[2])]
        cols = 3 if get("layout", "List") == "Grid" else 1
        if i == 1 and rows:
            cols = max(1, self.stack.width() // 360)
            g.addWidget(pages.Header("★", T("Favorites"), T("Your best moments") + f" · {len(rows)}", get), 0, 0, 1, cols)
            for n, r in enumerate(rows): tile = pages.favorite(self, r[0], r[1]); tile.setMaximumWidth(520); g.addWidget(tile, 1 + n // cols, n % cols, Qt.AlignmentFlag.AlignLeft)
        else:
            for n, r in enumerate(rows): g.addWidget(Card(self, *r), n // cols, n % cols)
        if not rows and i == 1: g.addWidget(QLabel(T("No Favorites yet!"), alignment=Qt.AlignmentFlag.AlignCenter, objectName="title", minimumHeight=300))
        elif not rows: g.addWidget(QLabel(T("No clips yet.") + f'\n\n"{get("name", "Tux")}, clip that"  ·  {get("key", "Ctrl+Alt+C")}  ·  ' + T("Clip now"), alignment=Qt.AlignmentFlag.AlignCenter, objectName="card", minimumHeight=200))
        self.lists[i].setWidget(page)
    def clips(self):
        return [r for r in self.sql("SELECT path,secs,fav FROM clips ORDER BY rowid DESC", refresh=False) if os.path.exists(r[0])]
    def set(self, key, value): cfg.setValue(key, value)
    def watch(self, path, renaming=False):
        try: pages.watch(self, path, renaming)
        except ImportError: self.say("The player needs qt6-multimedia. Run install.sh again.")
    def rename_clip(self, old, new):
        if old == new: return
        os.rename(old, new)
        if self.thumb_path(old).exists(): os.replace(self.thumb_path(old), self.thumb_path(new))
        for table in (T("clips"), "folder_clips"): self.sql(f"UPDATE {table} SET path=? WHERE path=?", (new, old), refresh=False)
        self.refresh()
    def card(self, *row): return Card(self, *row)
    def thumb_path(self, path): return core.DATA / (os.path.basename(path) + ".jpg")
    def get(self, key, default): return get(key, default)
    def peek(self):
        if self.pop: return
        self.pop = pages.profile_card(get, True, 0, self.profile); self.pop.setParent(self); self.pop.setFixedWidth(320); self.pop.adjustSize()
        at = self.me.mapTo(self, QPoint(self.me.width(), self.me.height()))
        self.pop.move(at.x() - 320, at.y() + 4); self.pop.show(); self.pop.raise_(); fx.Cover(self.pop, "#111114")
        self.watch = QTimer(self, interval=250); self.watch.timeout.connect(self.unpeek); self.watch.start()
    def unpeek(self, force=False):
        if self.pop and (force or not (self.pop.underMouse() or self.me.underMouse())):
            self.watch.stop(); self.pop.hide(); self.pop.deleteLater(); self.pop = None
    def eventFilter(self, o, e):
        if o is self.me and e.type() == QEvent.Type.Enter: self.peek()
        return False
    def delete(self, path):
        if self.confirm("Delete clip?", "The video file is removed permanently."):
            os.remove(path); self.sql("DELETE FROM folder_clips WHERE path=?", (path,), refresh=False); self.sql("DELETE FROM clips WHERE path=?", (path,))
    def confirm(self, title, hint):
        d, box = ui.popup(self, title, hint)
        box.addWidget(button(T("Delete"), d.accept, "big")); box.addWidget(button("Keep it", d.reject))
        return d.exec()
    def say(self, text):
        if text == "heard":  # your mic and the chat may both hear the same phrase
            if time.monotonic() - getattr(self, "voice_at", 0) < 5: return
            self.voice_at = time.monotonic(); return self.clip()
        self.status.setText(text); self.tray.showMessage("ClippedbyTux", text); self.refresh()
    def bind(self):
        try:
            k = self.keys.keySequence().toString(); hotkey.register(k, self.trig.emit, self.msg.emit)
            cfg.setValue("key", k); self.status.setText(f"Shortcut: {k}")
        except Exception as e: self.say(f"Shortcut not set: {e}")
    def voice(self):
        if self.stop_voice: self.stop_voice(); self.stop_voice = None
        try:
            self.stop_voice = core.listen(self.name.text(), lambda: self.msg.emit("heard"), self.msg.emit, get("mic", ""), cfg.value("alias/" + self.name.text().lower(), [], list))
            cfg.setValue("name", self.name.text()); self.status.setText(f'● Listening for "{self.name.text()}, clip that"')
        except Exception as e: self.say(f"Voice activation off: {e}")
    def rename(self):
        self.voice()
        if self.stop_voice: self.train(1)
    def train(self, count):
        if self.stop_voice: self.stop_voice(); self.stop_voice = None
        name = self.name.text().lower().strip()
        try:
            texts = extras.train(self, name, self.folder.text(), get("mic", ""), count)
            old = cfg.value("alias/" + name, [], list)
            cfg.setValue("alias/" + name, sorted(set(old) | set(extras.aliases(name, texts))))
        except Exception as e: self.say(f"Training failed: {e}")
        self.voice()
    def record(self):
        if self.rec: self.rec.stop()
        try:
            self.rec = core.Recorder(get("app", "WEBRTC VoiceEngine"), get("mic", ""))
            QTimer.singleShot(4000, lambda: self.rec.alive() or self.say(f"Screen recorder stopped: {self.rec.why()}"))
        except OSError as e: self.say(f"Cannot record: {e}")
    def clip(self):
        if not self.rec: return self.say("Clip failed: screen recorder is not running")
        if self.busy: return
        self.busy = True; self.status.setText(T("Saving…"))
        args = (int(self.length.currentText()), self.folder.text(), [s.value() for s in self.vol])
        def work():
            try:
                path, secs, note = self.rec.clip(*args)
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path, "-frames:v", "1", str(core.DATA / (os.path.basename(path) + ".jpg"))])
                self.sql("INSERT INTO clips(path,secs) VALUES(?,?)", (path, secs), refresh=False)
                text = T("Clip saved") + f": {secs:.0f} s" + (" (partial)" if secs < args[0] - 1 else "") + (f". Note: {note}" if note else "")
            except Exception as e: text = T("Clip failed") + f": {e}"
            if text.startswith(T("Clip saved")) and get("sounds", True): extras.play("done", get("sfx", 100))
            self.busy = False; self.msg.emit(text)
        threading.Thread(target=work).start()
    def header(self):
        self.me.setText(get("display", T("Profile"))); self.me.setIcon(QIcon(ui.avatar(get("pic", ""), get("display", "?")[:1] or "?", get("c1", "#00ff66")))); self.me.setIconSize(QSize(32, 32))
    def profile(self):
        self.unpeek(True)
        d, box = ui.popup(self, "Your profile", "This is how you appear in ClippedbyTux."); pic = [get("pic", "")]
        face = QLabel(alignment=Qt.AlignmentFlag.AlignCenter); box.addWidget(face)
        user, disp, bio = QLineEdit(get("user", "")), QLineEdit(get("display", "")), QTextEdit(get("bio", "")); bio.setFixedHeight(80)
        def draw(): face.setPixmap(ui.avatar(pic[0], (disp.text() or "?")[0], get("c1", "#00ff66"), 112))
        def choose():
            p = QFileDialog.getOpenFileName(d, "Picture", "", "Images (*.png *.jpg *.jpeg)")[0]
            if p:
                img = QImage(p); s = min(img.width(), img.height()); pic[0] = str(core.DATA / "avatar.png")
                img.copy((img.width()-s)//2, (img.height()-s)//2, s, s).scaled(256, 256).save(pic[0]); draw()
        box.addWidget(button("Change picture", choose)); tint = [get("banner", get("raw_c2", "#00a843"))]; art = [get("banner_img", "")]
        def banner():
            c = QColorDialog.getColor(QColor(tint[0]), d)
            if c.isValid(): tint[0] = c.name(); art[0] = ""
        def picture():
            p = QFileDialog.getOpenFileName(d, "Banner image", "", "Images (*.png *.jpg *.jpeg *.webp *.gif *.bmp)")[0]
            out = str(core.DATA / f"banner_{time.time_ns()}.png")
            if p and pages.crop_banner(d, p, out): art[0] = out
        box.addWidget(button("Banner image…", picture)); box.addWidget(button("Banner color (removes image)…", banner))
        for label, w, hint in (("Username", user, "tux_clipper"), ("Display name", disp, "Tux"), ("Biography", bio, "Tell people about yourself")):
            box.addWidget(QLabel(label)); w.setPlaceholderText(hint); box.addWidget(w)
        disp.textChanged.connect(draw); draw()
        box.addWidget(button("Save profile", lambda: d.accept() if user.text() and disp.text() else None, "big"))
        box.addWidget(button(T("Cancel"), d.reject))
        if d.exec():
            for k, v in (("user", user.text()), ("display", disp.text()), ("bio", bio.toPlainText()[:160]), ("pic", pic[0]), ("banner", tint[0]), ("banner_img", art[0])): cfg.setValue(k, v)
            self.header(); self.refresh()
    def tour(self):
        n, s = self.nav, self.stack
        Tour(self, [(0, n[0], "My Clips: your saved clips. Hover one to reveal ☆."), (1, n[1], "Favorites: clips you starred."),
            (2, n[2], "Folders: press Create Folder, then open it and use Add Clip."),
            (3, n[3], "Profile: your profile card. Edit it here."), (0, self.me, "Hover here for a quick look at your profile."),
            (4, n[4], "Settings, where everything below lives."), (4, self.length, "Pick 15, 30, 45 or 60 seconds."),
            (4, self.name, "Type your voice name, then press the test button below."), (4, self.name, "Voice training: say five short phrases so it learns how you sound."),
            (4, self.keys, "Or set a keyboard shortcut."), (4, self.vol[0], "Mix voice chat, game and mic volumes."),
            (4, s.widget(4), "Scroll here for layout, outline colors and storage.")])
    def resizeEvent(self, e):
        super().resizeEvent(e); QTimer.singleShot(0, lambda: self.slide(self.nav[self.stack.currentIndex()]))
    def closeEvent(self, e):
        if not e.spontaneous(): return e.accept()  # real Quit, not the window close button
        e.ignore(); self.hide() if QSystemTrayIcon.isSystemTrayAvailable() else self.showMinimized()

def main():
    global cfg
    app = QApplication(sys.argv); cfg = QSettings("ClippedbyTux", "ClippedbyTux")
    i18n.current = get("lang", "en") if get("lang", "en") in i18n.LANGS else "en"
    name = f"cbt-{os.getuid()}"; sock = QLocalSocket(); sock.connectToServer(name)
    if sock.waitForConnected(300):
        sock.write(b"clip" if "--clip" in sys.argv else b"show"); sock.waitForBytesWritten(); return
    apply_theme(); app.setDesktopFileName("clippedbytux"); app.setQuitOnLastWindowClosed(False)
    app.setWindowIcon(QIcon(os.path.join(os.path.dirname(__file__), "icon.png")))
    QLocalServer.removeServer(name); server = QLocalServer(); server.listen(name)
    clicks = Clicks(); app.installEventFilter(clicks); effects = fx.Effects(get); app.installEventFilter(effects)
    w = Window()
    def incoming():
        c = server.nextPendingConnection()
        c.readyRead.connect(lambda: w.clip() if bytes(c.readAll()) == b"clip" else w.showNormal())
    server.newConnection.connect(incoming); w.show()
    if not get("user", ""): w.profile()
    w.record(); w.bind(); w.voice()
    w.chat = core.ChatListener(lambda: w.msg.emit("heard"))
    ticker = QTimer(); ticker.timeout.connect(w.chat_tick); ticker.start(1000)
    if not get("toured", False): w.tour()
    app.exec()
    if w.rec: w.rec.stop()
    if w.stop_voice: w.stop_voice()
    w.chat.stop()

if __name__ == "__main__": main()
