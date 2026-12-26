#!/usr/bin/env python3
import os, sqlite3, subprocess, sys, threading, time
from pathlib import Path
from PyQt6.QtCore import QSettings, QStandardPaths, QUrl, pyqtSignal, Qt
from PyQt6.QtGui import QDesktopServices, QIcon, QKeySequence
from PyQt6.QtNetwork import QLocalServer, QLocalSocket
from PyQt6.QtWidgets import *
import clipd, hotkey

NAME = f"clippedbytux-{os.getuid()}"
ICON = str(Path(__file__).with_name("icon.svg"))
STYLE = """QWidget{background:#050505;color:#fff;font-size:14px}
QPushButton,QComboBox,QKeySequenceEdit,QListWidget{background:#111;border:1px solid #22e36b;border-radius:6px;padding:6px}
QPushButton:hover,QListWidget::item:selected{background:#163d25}
QTabBar::tab{padding:8px 20px}QTabBar::tab:selected{border-bottom:2px solid #22e36b}"""

class Window(QMainWindow):
    message = pyqtSignal(str)
    trigger = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.setWindowTitle("ClippedbyTux"); self.resize(640, 480)
        self.cfg = QSettings("ClippedbyTux", "ClippedbyTux")
        data = Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.GenericDataLocation)) / "clippedbytux"
        data.mkdir(parents=True, exist_ok=True)
        self.db, self.t0, self.sources, self.saving = data / "library.db", time.monotonic(), {}, False
        tabs = QTabWidget(); self.setCentralWidget(tabs)

        clips = QWidget(); box = QVBoxLayout(clips)
        self.status, self.list = QLabel(), QListWidget()
        button = QPushButton("Save clip now"); button.clicked.connect(self.clip)
        self.list.itemDoubleClicked.connect(lambda i: QDesktopServices.openUrl(QUrl.fromLocalFile(i.data(Qt.ItemDataRole.UserRole))))
        for w in (button, self.list, self.status):
            box.addWidget(w)
        tabs.addTab(clips, "My Clips")

        page = QWidget(); form = QFormLayout(page)
        self.duration = QComboBox()
        for s in clipd.DURATIONS:
            self.duration.addItem(f"{s} seconds", s)
        self.duration.setCurrentIndex(self.duration.findData(self.cfg.value("seconds", 30, int)))
        self.duration.currentIndexChanged.connect(lambda: self.cfg.setValue("seconds", self.duration.currentData()))
        form.addRow("Clip length", self.duration)
        self.keys = QKeySequenceEdit(QKeySequence(self.cfg.value("hotkey", "Ctrl+Alt+C")))
        apply = QPushButton("Apply shortcut"); apply.clicked.connect(self.bind)
        form.addRow("Clip shortcut", self.keys); form.addRow("", apply)

        self.mic = QComboBox(); self.mic.addItem("Default microphone", "@DEFAULT_SOURCE@")
        listing = subprocess.run(["pactl", "list", "short", "sources"], capture_output=True, text=True).stdout
        for line in listing.splitlines():
            dev = line.split("\t")[1]
            if not dev.endswith(".monitor"):
                self.mic.addItem(dev, dev)
        self.mic.setCurrentIndex(max(0, self.mic.findData(self.cfg.value("mic", "@DEFAULT_SOURCE@"))))
        self.mic.currentIndexChanged.connect(lambda: (self.cfg.setValue("mic", self.mic.currentData()), self.start("mic", self.mic.currentData())))
        form.addRow("Microphone", self.mic)
        self.start("mic", self.mic.currentData()); self.start("desktop", "@DEFAULT_MONITOR@")
        for name, label in (("mic", "Microphone Volume"), ("desktop", "Desktop (game + chat) Volume")):
            slider, value = QSlider(Qt.Orientation.Horizontal), QLabel()
            slider.setRange(0, 100)
            def changed(v, name=name, value=value):
                self.cfg.setValue("vol_" + name, v); self.sources[name].volume = v / 100; value.setText(f"{v}%")
            slider.valueChanged.connect(changed)
            slider.setValue(self.cfg.value("vol_" + name, 100, int)); changed(slider.value())
            row = QHBoxLayout(); row.addWidget(slider); row.addWidget(value)
            form.addRow(label, row)

        self.folder = QPushButton(self.cfg.value("folder", str(Path.home() / "Clips")))
        self.folder.clicked.connect(self.pick)
        form.addRow("Save new clips to", self.folder)
        quit_button = QPushButton("Quit ClippedbyTux (stops recording)"); quit_button.clicked.connect(QApplication.quit)
        form.addRow("", quit_button)
        tabs.addTab(page, "⚙ Settings")

        self.message.connect(self.say); self.trigger.connect(self.clip)
        self.tray = QSystemTrayIcon(QIcon(ICON), self)
        menu = QMenu(self)
        menu.addAction("Open", self.showNormal); menu.addAction("Save clip", self.clip)
        menu.addAction("Quit", QApplication.quit)
        self.tray.setContextMenu(menu); self.tray.show()
        self.refresh(); self.say("Recording buffer active"); self.bind()

    def start(self, name, device):
        old = self.sources.get(name)
        if old:
            old.stop()
        new = self.sources[name] = clipd.Source(f"{name}={device}", self.t0)
        new.volume = old.volume if old else 1.0

    def bind(self):
        combo = self.keys.keySequence().toString()
        try:
            hotkey.register(combo, self.trigger.emit, self.message.emit)
            self.cfg.setValue("hotkey", combo); self.say(f"Shortcut set: {combo}")
        except Exception as e:
            self.say(f"Shortcut not set: {e}")

    def pick(self):
        chosen = QFileDialog.getExistingDirectory(self, "Clip folder", self.folder.text())
        if chosen:
            self.folder.setText(chosen); self.cfg.setValue("folder", chosen)

    def clip(self):
        if self.saving:
            return
        self.saving = True
        args = (list(self.sources.values()), self.t0, self.duration.currentData(), self.folder.text(), self.db)
        def work():
            try:
                r = clipd.clip(*args)
                text = f"Clip saved: {r['seconds']} s" + (" (partial)" if r["partial"] else "")
                if r["offline"]:
                    text += f". Not capturing: {', '.join(r['offline'])}"
            except Exception as e:
                text = f"Clip failed: {e}"
            self.saving = False
            self.message.emit(text)
        threading.Thread(target=work).start()

    def say(self, text):
        self.status.setText(text); self.refresh()
        if text.startswith(("Clip", "Shortcut unavailable")):
            self.tray.showMessage("ClippedbyTux", text)

    def refresh(self):
        self.list.clear()
        if not self.db.exists():
            return
        con = sqlite3.connect(self.db)
        for path, length in con.execute("SELECT path,duration FROM clips ORDER BY created DESC"):
            if os.path.exists(path):
                item = QListWidgetItem(f"{Path(path).stem}   {length:.0f} s")
                item.setData(Qt.ItemDataRole.UserRole, path); self.list.addItem(item)
        con.close()

    def closeEvent(self, e):
        if QSystemTrayIcon.isSystemTrayAvailable():
            e.ignore(); self.hide()
        else:  # no tray (stock GNOME): keep recording, minimized
            e.ignore(); self.showMinimized()

def main():
    app = QApplication(sys.argv)
    app.setStyleSheet(STYLE); app.setWindowIcon(QIcon(ICON)); app.setDesktopFileName("clippedbytux")
    app.setQuitOnLastWindowClosed(False)
    sock = QLocalSocket(); sock.connectToServer(NAME)
    if sock.waitForConnected(300):  # already running: forward the request
        sock.write(b"clip" if "--clip" in sys.argv else b"show"); sock.waitForBytesWritten()
        return
    if "--clip" in sys.argv:
        return
    QLocalServer.removeServer(NAME)
    server = QLocalServer(); server.listen(NAME)
    win = Window()
    def incoming():
        c = server.nextPendingConnection()
        c.readyRead.connect(lambda: win.clip() if bytes(c.readAll()) == b"clip" else win.showNormal())
    server.newConnection.connect(incoming)
    win.show()
    code = app.exec()
    for s in win.sources.values():
        s.stop()
    sys.exit(code)

if __name__ == "__main__":
    main()
