import os, sqlite3, subprocess, sys, threading
from PyQt6.QtCore import *
from PyQt6.QtGui import *
from PyQt6.QtNetwork import QLocalServer, QLocalSocket
from PyQt6.QtWidgets import *
import core, hotkey, extras, shutil

cfg = None
def get(k, d): return cfg.value(k, d, type(d))

def style():
    a, b = get("c1", "#00ff66"), get("c2", "#00a843")
    g = f"qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 {a},stop:1 {b})"
    return f"""QWidget{{background:#000;color:#fff;font-size:14px}} QLabel{{background:transparent}}
QPushButton,QComboBox,QLineEdit,QKeySequenceEdit,QTextEdit{{background:#0d0d0d;border:1px solid {b};border-radius:8px;padding:8px}}
QPushButton:hover{{border:2px solid {a}}} QPushButton:pressed{{background:{b};color:#000}}
#nav{{text-align:left;border:none;background:#000;padding:12px}} #nav:hover{{background:#111}}
#nav:checked{{background:#171717;border-left:3px solid {a}}}
#hero{{background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #000,stop:1 #06240f);border:2px solid {g};border-radius:16px}}
#big{{background:{g};color:#000;font-size:18px;font-weight:bold;padding:16px 28px}} #title{{font-size:24px;font-weight:bold}} #stat{{background:#0d0d0d;border-radius:10px;padding:10px}}
#card,#tip{{background:#0a0a0a;border:2px solid {g};border-radius:12px}}
QSlider::groove:horizontal{{height:6px;background:#171717}} QSlider::sub-page:horizontal{{background:{g}}}
QSlider::handle:horizontal{{background:{a};width:16px;margin:-5px 0;border-radius:8px}}"""

def button(text, fn, name=""):
    w = QPushButton(text); w.setObjectName(name); w.clicked.connect(lambda: fn()); return w

class Card(QFrame):
    def __init__(self, win, path, secs, fav):
        super().__init__(); self.setObjectName("card"); self.path = path
        grid = get("layout", "List") == "Grid"
        box = QVBoxLayout(self) if grid else QHBoxLayout(self)
        thumb = core.DATA / (os.path.basename(path) + ".jpg")
        if get("layout", "List") != "Compact":
            pic = QLabel(); pic.setPixmap(QPixmap(str(thumb)).scaledToWidth(180)); box.addWidget(pic)
        box.addWidget(QLabel(f"{os.path.basename(path)}\n{secs:.0f} s · {os.path.getsize(path)/1e6:.1f} MB"), 1)
        self.fav = fav
        self.star = button("★" if fav else "☆", lambda: win.sql("UPDATE clips SET fav=? WHERE path=?", (not fav, path)))
        self.star.setVisible(bool(fav)); box.addWidget(self.star)
        box.addWidget(button("Play", self.play)); box.addWidget(button("Delete", lambda: win.delete(path)))
    def play(self): QDesktopServices.openUrl(QUrl.fromLocalFile(self.path))
    def enterEvent(self, e): self.star.show()
    def leaveEvent(self, e): self.star.setVisible(bool(self.fav))

class Tour(QWidget):
    def __init__(self, win, steps):
        super().__init__(win); self.win, self.steps, self.i, self.hole = win, steps, 0, QRect()
        self.tip = QFrame(self); self.tip.setObjectName("tip"); box = QVBoxLayout(self.tip)
        self.text = QLabel(wordWrap=True); box.addWidget(self.text); row = QHBoxLayout(); box.addLayout(row)
        for t, f in (("Back", lambda: self.go(self.i-1)), ("Next / Finish", lambda: self.go(self.i+1)), ("Skip", self.end)):
            row.addWidget(button(t, f))
        self.anim = QVariantAnimation(self, duration=300)
        self.anim.valueChanged.connect(lambda r: (setattr(self, "hole", r), self.update()))
        self.resize(win.size()); self.show(); self.go(0)
    def go(self, i):
        if i >= len(self.steps): return self.end()
        self.i = max(i, 0); page, target, text = self.steps[self.i]
        self.win.show_page(page); QApplication.processEvents()
        r = QRect(target.mapTo(self.win, QPoint()), target.size()).adjusted(-6, -6, 6, 6)
        self.anim.setStartValue(self.hole if self.hole.isValid() else r); self.anim.setEndValue(r); self.anim.start()
        self.text.setText(f"{self.i+1}/{len(self.steps)}  {text}")
        if text.startswith("Voice training"): QTimer.singleShot(400, lambda: self.win.train(5))
        self.tip.setGeometry(self.width()-400, self.height()-210 if r.center().y() < self.height()/2 else 80, 380, 180)
    def end(self):
        cfg.setValue("toured", True); self.hide(); self.deleteLater()
    def paintEvent(self, e):
        p = QPainter(self); shade = QPainterPath(); shade.addRect(QRectF(self.rect())); shade.addRect(QRectF(self.hole))
        p.fillPath(shade, QColor(0, 0, 0, 200)); p.setPen(QPen(QColor(get("c1", "#00ff66")), 3)); p.drawRect(self.hole)

class Clicks(QObject):
    def eventFilter(self, o, e):
        if isinstance(o, QAbstractButton) and e.type() == QEvent.Type.MouseButtonRelease and get("sounds", True): extras.play("click")
        return False

class Window(QMainWindow):
    msg = pyqtSignal(str); trig = pyqtSignal()
    def __init__(self):
        super().__init__(); self.setWindowTitle("ClippedbyTux"); self.resize(1000, 680)
        core.DATA.mkdir(parents=True, exist_ok=True)
        self.db = core.DATA / "clips.db"; self.rec = self.stop_voice = None; self.busy = False
        self.sql("CREATE TABLE IF NOT EXISTS clips(path TEXT PRIMARY KEY, secs REAL, fav INT DEFAULT 0)", refresh=False)
        root = QWidget(); self.setCentralWidget(root); row = QHBoxLayout(root)
        side = QVBoxLayout(); row.addLayout(side)
        main = QVBoxLayout(); row.addLayout(main, 1)
        top = QHBoxLayout(); main.addLayout(top); self.status = QLabel(); top.addWidget(self.status, 1)
        self.me = button("", lambda: self.show_page(4)); self.me.setLayoutDirection(Qt.LayoutDirection.RightToLeft); top.addWidget(self.me)
        hero = QFrame(); hero.setObjectName("hero"); h = QVBoxLayout(hero); first = QHBoxLayout(); h.addLayout(first)
        title = QLabel("Ready to clip"); title.setObjectName("title"); first.addWidget(title, 1)
        first.addWidget(button("Open clips folder", lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(self.folder.text()))))
        first.addWidget(button("● Clip now", self.clip, "big"))
        stats = QHBoxLayout(); h.addLayout(stats); self.stats = [QLabel() for _ in range(4)]
        for s in self.stats: s.setObjectName("stat"); stats.addWidget(s)
        self.hero = hero; main.addWidget(hero)
        self.stack = QStackedWidget(); main.addWidget(self.stack)
        logo = QLabel("▶ ClippedbyTux"); logo.setObjectName("title"); side.addWidget(logo)
        self.nav, self.lists = [], []
        for i, name in enumerate(("▶  My Clips", "★  Favorites", "＋  Add Friend", "☺  My Friends", "●  Profile", "⚙  Settings")):
            b = button(name, lambda i=i: self.show_page(i), "nav"); b.setCheckable(True); b.setFixedWidth(170)
            if i == 5: side.addStretch()
            side.addWidget(b); self.nav.append(b)
        for _ in range(2):
            area = QScrollArea(widgetResizable=True); self.stack.addWidget(area); self.lists.append(area)
        for _ in range(2):
            self.stack.addWidget(QLabel("Friends need an online server, which isn't built yet.", alignment=Qt.AlignmentFlag.AlignCenter))
        self.stack.addWidget(button("Edit profile", self.profile))
        self.settings(); os.makedirs(self.folder.text(), exist_ok=True)
        self.msg.connect(self.say); self.trig.connect(self.clip)
        self.tray = QSystemTrayIcon(QIcon(str(core.DATA.parent / "none")), self)
        self.tray.setIcon(QApplication.windowIcon()); menu = QMenu(self)
        menu.addAction("Open", self.showNormal); menu.addAction("Save clip", self.clip); menu.addAction("Quit", QApplication.quit)
        self.tray.setContextMenu(menu); self.tray.show()
        self.header(); self.show_page(0)

    def settings(self):
        page = QWidget(); f = QFormLayout(page); area = QScrollArea(widgetResizable=True); area.setWidget(page); self.stack.addWidget(area)
        def combo(key, items, default, after=lambda: None, edit=False):
            c = QComboBox(); c.addItems(items); c.setEditable(edit); c.setCurrentText(get(key, default))
            c.currentTextChanged.connect(lambda v: (cfg.setValue(key, v), after())); return c
        self.length = combo("len", ["15", "30", "45", "60"], "30"); f.addRow("Clip length (seconds)", self.length)
        self.keys = QKeySequenceEdit(QKeySequence(get("key", "Ctrl+Alt+C"))); f.addRow("Clip shortcut", self.keys)
        f.addRow("", button("Apply shortcut", self.bind))
        self.name = QLineEdit(get("name", "Capri")); f.addRow('Voice name ("Name, clip that")', self.name)
        f.addRow("", button("Apply name and test", self.rename))
        self.vol = []
        for key, label in (("v_voice", "Voice Chat Volume"), ("v_game", "Ingame Volume"), ("v_mic", "Microphone Volume")):
            s = QSlider(Qt.Orientation.Horizontal, maximum=100); s.setValue(get(key, 100)); n = QLabel(f"{s.value()}%")
            s.valueChanged.connect(lambda v, k=key, n=n: (cfg.setValue(k, v), n.setText(f"{v}%")))
            h = QHBoxLayout(); h.addWidget(s); h.addWidget(n); f.addRow(label, h); self.vol.append(s)
        f.addRow("Voice chat app (Discord)", combo("app", ["WEBRTC VoiceEngine", "Discord", "vesktop"], "WEBRTC VoiceEngine", self.record, True))
        self.mic = QComboBox(); self.mic.addItem("System default", "")
        for line in subprocess.run(["pactl", "list", "short", "sources"], capture_output=True, text=True).stdout.splitlines():
            dev = line.split("\t")[1]
            if not dev.endswith(".monitor"): self.mic.addItem(dev, dev)
        self.mic.setCurrentIndex(max(0, self.mic.findData(get("mic", ""))))
        self.mic.currentIndexChanged.connect(lambda: (cfg.setValue("mic", self.mic.currentData()), self.record(), self.voice()))
        f.addRow("Microphone", self.mic)
        snd = QCheckBox(); snd.setChecked(get("sounds", True)); snd.toggled.connect(lambda v: cfg.setValue("sounds", v)); f.addRow("Click and clip sounds", snd)
        f.addRow("Voice training", button("Record 5 samples", lambda: self.train(5)))
        f.addRow("Clip layout", combo("layout", ["List", "Grid", "Compact"], "List", self.refresh))
        for key, default, label in (("c1", "#00ff66", "Outline color"), ("c2", "#00a843", "Gradient color")):
            f.addRow(label, button("Choose…", lambda k=key, d=default: self.color(k, d)))
        f.addRow("", button("Reset colors", lambda: (cfg.remove("c1"), cfg.remove("c2"), QApplication.instance().setStyleSheet(style()))))
        self.folder = button(get("folder", os.path.expanduser("~/Videos/Clips")), self.pick); f.addRow("Storage drive / folder", self.folder)
        f.addRow("", button("Replay tour", self.tour))

    def color(self, key, default):
        c = QColorDialog.getColor(QColor(get(key, default)), self)
        if c.isValid(): cfg.setValue(key, c.name()); QApplication.instance().setStyleSheet(style())
    def pick(self):
        d = QFileDialog.getExistingDirectory(self, "Clip folder", self.folder.text())
        if d: self.folder.setText(d); cfg.setValue("folder", d)
    def show_page(self, i):
        self.stack.setCurrentIndex(i); self.hero.setVisible(i < 2)
        for n, b in enumerate(self.nav): b.setChecked(n == i)
        self.refresh()
    def sql(self, q, args=(), refresh=True):
        con = sqlite3.connect(self.db)
        with con: rows = con.execute(q, args).fetchall()
        con.close()
        if refresh: QTimer.singleShot(0, self.refresh)
        return rows
    def refresh(self):
        i = self.stack.currentIndex()
        if i > 1: return
        all_ = [r for r in self.sql("SELECT path,fav FROM clips", refresh=False) if os.path.exists(r[0])]
        free = shutil.disk_usage(self.folder.text()).free / 1e9 if os.path.isdir(self.folder.text()) else 0
        for s, t in zip(self.stats, (f"Clips\n{len(all_)}", f"Favorites\n{sum(r[1] for r in all_)}", f"Free space\n{free:.0f} GB", f"Clip length\n{self.length.currentText()} s")): s.setText(t)
        page = QWidget(); g = QGridLayout(page); g.setAlignment(Qt.AlignmentFlag.AlignTop)
        rows = [r for r in self.sql("SELECT path,secs,fav FROM clips ORDER BY rowid DESC", refresh=False) if os.path.exists(r[0]) and (i == 0 or r[2])]
        cols = 3 if get("layout", "List") == "Grid" else 1
        for n, r in enumerate(rows): g.addWidget(Card(self, *r), n // cols, n % cols)
        if not rows: g.addWidget(QLabel(f'No clips yet.\n\nSay "{get("name", "Capri")}, clip that", press {get("key", "Ctrl+Alt+C")} or use Clip now.', alignment=Qt.AlignmentFlag.AlignCenter, objectName="card", minimumHeight=200))
        self.lists[i].setWidget(page)
    def delete(self, path):
        if QMessageBox.question(self, "Delete", "Permanently delete this clip?") == QMessageBox.StandardButton.Yes:
            os.remove(path); self.sql("DELETE FROM clips WHERE path=?", (path,))
    def say(self, text):
        if text == "heard": return self.clip()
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
        self.busy = True; self.status.setText("Saving…")
        args = (int(self.length.currentText()), self.folder.text(), [s.value() for s in self.vol])
        def work():
            try:
                path, secs = self.rec.clip(*args)
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path, "-frames:v", "1", str(core.DATA / (os.path.basename(path) + ".jpg"))])
                self.sql("INSERT INTO clips(path,secs) VALUES(?,?)", (path, secs), refresh=False)
                text = f"Clip saved: {secs:.0f} s" + (" (partial)" if secs < args[0] - 1 else "")
            except Exception as e: text = f"Clip failed: {e}"
            if text.startswith("Clip saved") and get("sounds", True): extras.play("done")
            self.busy = False; self.msg.emit(text)
        threading.Thread(target=work).start()
    def header(self):
        self.me.setText(get("display", "Profile")); self.me.setIcon(QIcon(get("pic", ""))); self.me.setIconSize(QSize(32, 32))
    def profile(self):
        d = QDialog(self); d.setWindowTitle("Your profile"); f = QFormLayout(d); pic = [get("pic", "")]
        def choose():
            p = QFileDialog.getOpenFileName(d, "Picture", "", "Images (*.png *.jpg *.jpeg)")[0]
            if p:
                img = QImage(p); s = min(img.width(), img.height()); pic[0] = str(core.DATA / "avatar.png")
                img.copy((img.width()-s)//2, (img.height()-s)//2, s, s).scaled(256, 256).save(pic[0])
        f.addRow("Profile picture", button("Choose…", choose))
        user, disp, bio = QLineEdit(get("user", "")), QLineEdit(get("display", "")), QTextEdit(get("bio", ""))
        f.addRow("Username", user); f.addRow("Display name", disp); f.addRow("Biography (160)", bio)
        f.addRow(button("Save", lambda: d.accept() if user.text() and disp.text() else None))
        if d.exec():
            for k, v in (("user", user.text()), ("display", disp.text()), ("bio", bio.toPlainText()[:160]), ("pic", pic[0])): cfg.setValue(k, v)
            self.header()
    def tour(self):
        n, s = self.nav, self.stack
        Tour(self, [(0, n[0], "My Clips: your saved clips. Hover one to reveal ☆."), (1, n[1], "Favorites: clips you starred."),
            (2, n[2], "Add Friend: not available until there is a server."), (3, n[3], "My Friends: also needs the server."),
            (4, n[4], "Profile: edit your picture and names."), (0, self.me, "Your profile is also here."),
            (5, n[5], "Settings, where everything below lives."), (5, self.length, "Pick 15, 30, 45 or 60 seconds."),
            (5, self.name, "Type your voice name, then press the test button below."), (5, self.name, "Voice training: say five short phrases so it learns how you sound."), (5, self.keys, "Or set a keyboard shortcut."),
            (5, self.vol[0], "Mix voice chat, game and mic volumes."), (5, s.widget(5), "Scroll here for layout, outline colors and storage.")])
    def closeEvent(self, e):
        e.ignore(); self.hide() if QSystemTrayIcon.isSystemTrayAvailable() else self.showMinimized()

def main():
    global cfg
    app = QApplication(sys.argv); cfg = QSettings("ClippedbyTux", "ClippedbyTux")
    name = f"cbt-{os.getuid()}"; sock = QLocalSocket(); sock.connectToServer(name)
    if sock.waitForConnected(300):
        sock.write(b"clip" if "--clip" in sys.argv else b"show"); sock.waitForBytesWritten(); return
    app.setStyleSheet(style()); app.setDesktopFileName("clippedbytux"); app.setQuitOnLastWindowClosed(False)
    app.setWindowIcon(QIcon(os.path.join(os.path.dirname(__file__), "icon.svg")))
    QLocalServer.removeServer(name); server = QLocalServer(); server.listen(name)
    clicks = Clicks(); app.installEventFilter(clicks)
    w = Window()
    def incoming():
        c = server.nextPendingConnection()
        c.readyRead.connect(lambda: w.clip() if bytes(c.readAll()) == b"clip" else w.showNormal())
    server.newConnection.connect(incoming); w.show()
    if not get("user", ""): w.profile()
    w.record(); w.bind(); w.voice()
    if not get("toured", False): w.tour()
    app.exec()
    if w.rec: w.rec.stop()
    if w.stop_voice: w.stop_voice()

if __name__ == "__main__": main()
