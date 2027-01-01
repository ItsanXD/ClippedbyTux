from i18n import T
import math, os, random, select, struct, subprocess, threading, wave, json
from PyQt6.QtCore import Qt
import ui
from PyQt6.QtWidgets import QApplication, QDialog, QLabel, QPushButton, QVBoxLayout
import core

#          (note Hz, seconds) ...           loudness, fade-in seconds
SOUNDS = {"click":    ([(520, .045)],                 7000, .003),
          "nav":      ([(330, .045), (440, .07)],     7000, .004),
          "settings": ([(392, .12), (523, .22)],      4500, .03),
          "star":     ([(784, .06), (1047, .12)],     5500, .005),
          "done":     ([(660, .09), (880, .2)],       8000, .008)}

GLASS = False
#               tink pitch (Hz), ring seconds, how many
TINKS = {"click": (2100, .16, 1), "nav": (1570, .22, 1), "star": (2640, .18, 2), "done": (1760, .45, 3)}

def glass_wave(kind):
    rnd, rate = random.Random(3), 44100
    if kind == "whoosh":  # noise through a filter that opens and closes
        low, out = 0.0, []
        for i in range(int(rate * .8)):
            env = math.sin(math.pi * i / (rate * .8))
            low += (rnd.uniform(-1, 1) - low) * (.01 + .22 * env ** 2); out.append(low * env ** 1.5 * 26000)
        return out
    if kind == "settings":  # crisp mechanical click
        return [(rnd.uniform(-1, 1) * .5 + math.sin(6.283 * 1900 * i / rate)) * 6500 * math.exp(-i / 110) for i in range(900)]
    hz, ring, times = TINKS[kind]
    out = [0.0] * int(rate * (ring + .07 * (times - 1)))
    for k in range(times):
        for i in range(int(rate * ring)):
            t = i / rate
            out[i + int(rate * .07 * k)] += sum(amp * math.sin(6.283 * hz * (1 + .19 * k) * m * t) * math.exp(-t * d / ring)
                for m, amp, d in ((1, 1, 6), (2.32, .5, 9), (4.25, .25, 14))) * 4200 * min(1, i / 40)
    return out

def play(kind, volume=100):
    """Short soft tones, generated on first use."""
    glassy = GLASS or kind == "whoosh"
    path = core.DATA / f"sound3_{'glass_' if glassy else ''}{kind}.wav"
    if not path.exists() and glassy:
        with wave.open(str(path), "wb") as w:
            w.setparams((1, 2, 44100, 0, "NONE", ""))
            w.writeframes(b"".join(struct.pack("<h", max(-32767, min(32767, int(v)))) for v in glass_wave(kind)))
    if not path.exists():
        notes, loud, attack = SOUNDS[kind]
        with wave.open(str(path), "wb") as w:
            w.setparams((1, 2, 44100, 0, "NONE", ""))
            for hz, sec in notes:
                n, a = int(44100 * sec), 44100 * attack
                w.writeframes(b"".join(struct.pack("<h", int(loud * min(1, i/a) * (1 - i/n)**2 * math.sin(6.283*hz*i/44100))) for i in range(n)))
    subprocess.Popen(["paplay", "--client-name=ClippedbyTux", f"--volume={volume * 65536 // 100}", str(path)])

def train(parent, name, folder, mic, count):
    """Record sample phrases and return how the recognizer heard them."""
    pool = ["{} clip that", "oh wow, {} clip that", "no way, {} clip that", "{} clip that please",
            "okay {} clip that", "that was crazy, {} clip that", "quick, {} clip that"]
    out = os.path.join(folder, "Voice samples"); os.makedirs(out, exist_ok=True)
    d, box = ui.popup(parent, T("🎙  Voice training"), "Speak normally, the way you would while playing.")
    label = QLabel(objectName="title", wordWrap=True, alignment=Qt.AlignmentFlag.AlignCenter); label.setMinimumHeight(120)
    go = QPushButton("●  Record (4 seconds)", objectName="big"); box.addWidget(label); box.addWidget(go)
    box.addWidget(QPushButton(T("Skip"), clicked=d.reject))
    todo = random.sample(pool, count) if count > 1 else [pool[0]]
    heard = []
    def show(): label.setText(f'{len(heard)+1}/{count}  Press Record, then say:\n\n"{todo[len(heard)].format(name)}"')
    def record():
        go.setEnabled(False); label.setText("● Recording… speak now"); got = []
        def work():
            p = subprocess.Popen(["parec", "--raw", "--format=s16le", "--rate=16000", "--channels=1", "--latency-msec=100",
                                  *([f"--device={mic}"] if mic else [])], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            timer = threading.Timer(8, p.kill); timer.start()
            got.append(p.stdout.read(128000)); timer.cancel(); p.kill()
            got.append(p.stderr.read().decode(errors='replace').strip())
        t = threading.Thread(target=work); t.start()
        while t.is_alive(): QApplication.processEvents(); t.join(.05)
        go.setEnabled(True)
        if len(got[0]) < 64000:
            return label.setText(f"Only {len(got[0])/32000:.1f} s of audio arrived. {got[1][-150:] or 'Pick another microphone in Settings.'}")
        if max(map(abs, memoryview(got[0][:len(got[0])//2*2]).cast("h"))) < 200:
            return label.setText("The microphone is silent. Check that it isn't muted, or pick another one in Settings.")
        with wave.open(os.path.join(out, f"{name}_{random.randrange(10**8)}.wav"), "wb") as w:
            w.setparams((1, 2, 16000, 0, "NONE", "")); w.writeframes(got[0])
        heard.append(core.transcribe(got[0]))
        show() if len(heard) < count else d.accept()
    go.clicked.connect(record); show(); d.exec()
    return heard

def aliases(name, texts):
    """What came right before 'clip that' in the user's own samples."""
    n = len(name.split()); found = set()
    for t in texts:
        words = t.split()
        for i in range(n, len(words) - 1):
            if words[i:i+2] == ["clip", "that"]:
                found.add(" ".join(words[i-n:i+2]))
    return sorted(found)

def evdev_hotkey(mods, key, callback):
    """Reads keyboards directly, so it works on any compositor. None if no permission."""
    try:
        import evdev
        from evdev import ecodes as e
        devs = [d for d in map(evdev.InputDevice, evdev.list_devices()) if e.KEY_A in d.capabilities().get(e.EV_KEY, [])]
    except (ImportError, OSError):
        return None
    if not devs: return None
    codes = {"Ctrl": {29, 97}, "Alt": {56, 100}, "Shift": {42, 54}, "Meta": {125, 126}}
    stop = threading.Event()
    def work():
        held = set()
        while not stop.is_set() and devs:
            for d in select.select(devs, [], [], .5)[0]:
                try:
                    for ev in d.read():
                        if ev.type != e.EV_KEY: continue
                        held.add(ev.code) if ev.value else held.discard(ev.code)
                        if ev.value == 1 and ev.code == e.ecodes["KEY_" + key.upper()] \
                                and all(bool(held & c) == (m in mods) for m, c in codes.items()):
                            callback()
                except OSError: devs.remove(d)
    threading.Thread(target=work, daemon=True).start()
    return stop.set
