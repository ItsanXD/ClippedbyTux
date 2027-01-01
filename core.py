import json, os, queue, re, shutil, signal, subprocess, threading, time
from pathlib import Path
DATA = Path.home() / ".local/share/clippedbytux"

class Recorder:
    """60 s replay buffer. Tracks: voice chat, everything else, mic."""
    def __init__(self, app, mic):
        self.raw = DATA / "raw"; self.raw.mkdir(parents=True, exist_ok=True)
        target = "portal" if os.environ.get("WAYLAND_DISPLAY") else "screen"
        self.saved = queue.Queue()
        self.flatpak = not shutil.which("gpu-screen-recorder")
        start = ["flatpak", "run", "--die-with-parent", f"--filesystem={self.raw}", "--command=gpu-screen-recorder",
                 "com.dec05eba.gpu_screen_recorder"] if self.flatpak else ["gpu-screen-recorder"]
        self.p = subprocess.Popen(start + ["-w", target, "-restore-portal-session", "yes",
            "-f", "60", "-keyint", "1", "-r", "62", "-c", "mp4", "-a", f"app:{app}",
            "-a", f"app-inverse:{app}", "-a", f"device:{mic}" if mic else "default_input", "-a", "default_output", "-o", str(self.raw)],
            stdout=subprocess.PIPE, stderr=open(DATA / "recorder.log", "w"), text=True)
        threading.Thread(target=lambda: [self.saved.put(l.strip()) for l in self.p.stdout], daemon=True).start()

    def signal(self, sig):
        """A signal to 'flatpak run' would not reach the recorder, so find the recorder that writes to our folder."""
        if not self.flatpak:
            return self.p.send_signal(sig)
        raw = re.sub(r"([.^$*+?()\[\]{}|\\])", r"\\\1", str(self.raw))
        found = subprocess.run(["pkill", f"-{int(sig)}", "-f", f"^(/app/bin/)?gpu-screen-recorder -w .*-o {raw}$"])
        if found.returncode:
            raise OSError("the Flatpak recorder is not running yet")

    def alive(self):
        return self.p.poll() is None

    def why(self):
        return " ".join((DATA / "recorder.log").read_text().strip().splitlines()[-2:])[-200:]

    def clip(self, seconds, folder, volumes):
        if not self.alive():
            raise OSError(f"screen recorder stopped: {self.why()}")
        self.signal(signal.SIGUSR1)
        try:
            raw = self.saved.get(timeout=20)
        except queue.Empty:
            raise OSError("the recorder did not save a replay")
        try:
            return mix(raw, seconds, folder, volumes)
        finally:
            Path(raw).unlink(missing_ok=True)

    def stop(self):
        if not self.alive():
            return
        try:
            self.signal(signal.SIGINT)
            self.p.wait(3)  # so a restarted recorder is never confused with this one
        except (OSError, subprocess.TimeoutExpired):
            self.p.kill()

def audible(raw, track, seconds):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-sseof", f"-{seconds}", "-i", raw, "-map", f"0:a:{track}",
                        "-af", "volumedetect", "-f", "null", "-"], capture_output=True, text=True)
    found = re.search(r"max_volume: (-?[\d.]+) dB", r.stderr)
    return bool(found) and float(found[1]) > -70

def next_name(folder):
    """Clip_by_Tux_1, Clip_by_Tux_2, ... Numbers are not reused and files are never overwritten."""
    counter = DATA / "counter"
    used = [int(m[1]) for p in Path(folder).glob("Clip_by_Tux_*.mp4") if (m := re.fullmatch(r"Clip_by_Tux_(\d+)\.mp4", p.name))]
    if counter.exists():
        used.append(int(counter.read_text() or 0))
    n = max(used, default=0) + 1
    DATA.mkdir(parents=True, exist_ok=True)
    counter.write_text(str(n))
    return Path(folder) / f"Clip_by_Tux_{n}.mp4"

def mix(raw, seconds, folder, volumes):
    """Tracks: 0 voice chat, 1 everything else, 2 mic, 3 whole desktop (fallback)."""
    Path(folder).mkdir(parents=True, exist_ok=True)
    out = next_name(folder)
    heard = [audible(raw, i, seconds) for i in range(4)]
    use, note = list(enumerate(volumes)), []
    if not heard[0] and not heard[1] and heard[3]:  # per-app capture gave nothing
        use = [(3, volumes[1]), (2, volumes[2])]
        note.append("voice chat and game were recorded together (Ingame Volume)")
    silent = [n for i, n in ((2, "microphone"),) if not heard[i]]
    if not any(heard[i] for i in (0, 1, 3)): silent.append("desktop audio")
    if silent: note.append("no sound from " + " or ".join(silent))
    if not any(v for _, v in use): note.append("all volume sliders are at 0%")
    f = "".join(f"[0:a:{t}]volume={v/100}[a{t}];" for t, v in use) + "".join(f"[a{t}]" for t, _ in use)
    f += f"amix=inputs={len(use)}:normalize=0,alimiter=limit=0.97:level=disabled[a]"
    r = subprocess.run(["ffmpeg", "-v", "error", "-sseof", f"-{seconds}", "-i", raw, "-filter_complex", f,
        "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", str(out)], capture_output=True, text=True)
    if r.returncode:
        out.unlink(missing_ok=True)
        raise OSError(r.stderr[-200:])
    info = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(out)])
    return str(out), float(info), "; ".join(note)

def transcribe(data):
    from vosk import Model, KaldiRecognizer
    rec = KaldiRecognizer(Model(str(DATA / "model")), 16000)
    rec.AcceptWaveform(data)
    return json.loads(rec.FinalResult())["text"]

def matches(said, phrases):
    return any(f" {p} " in f" {said} " for p in phrases)

def listen(name, heard, failed, mic="", extra=()):
    """Offline 'NAME clip that' detector. Returns a stop function."""
    from vosk import Model, KaldiRecognizer, SetLogLevel
    SetLogLevel(-1)
    model = Model(str(DATA / "model"))
    if name.lower().strip() == "tux" and model.vosk_model_find_word("tux") < 0:
        name = "tucks"  # sounds the same, for a voice model without "tux"
    unknown = [w for w in name.lower().split() if model.vosk_model_find_word(w) < 0]
    if not name.strip() or unknown:
        raise ValueError(f"the voice model doesn't know: {' '.join(unknown)}. Pick a dictionary word or name")
    phrase = f"{name.lower().strip()} clip that"
    rec = KaldiRecognizer(model, 16000, json.dumps([phrase, *extra, "[unk]"]))
    p = subprocess.Popen(["parec", "--raw", "--format=s16le", "--rate=16000", "--channels=1",
                          "--latency-msec=100", *([f"--device={mic}"] if mic else [])], stdout=subprocess.PIPE)
    def work():
        last = 0.0
        while data := p.stdout.read(4000):
            done = rec.AcceptWaveform(data)
            said = json.loads(rec.Result())["text"] if done else json.loads(rec.PartialResult())["partial"]
            if matches(said, (phrase, *extra)) and time.monotonic() - last > 4:
                last = time.monotonic(); rec.Reset(); heard()
        if p.wait() > 0:
            failed("Microphone unavailable: voice activation stopped")
    threading.Thread(target=work, daemon=True).start()
    return p.terminate

def chat_streams(app):
    """Playback streams belonging to the voice chat app, and nothing else."""
    out = subprocess.run(["pactl", "-f", "json", "list", "sink-inputs"], capture_output=True,
                         env={**os.environ, "LC_ALL": "C.UTF-8"}).stdout
    try:
        items = json.loads(out or b"[]")
    except ValueError:
        return set()
    return {i["index"] for i in items if app.lower() in (i["properties"].get("application.name", "").lower(),
            i["properties"].get("application.process.binary", "").lower())}

def vosk_factory():
    cache = []
    def make(phrase):
        from vosk import Model, KaldiRecognizer, SetLogLevel
        SetLogLevel(-1)
        if not cache:
            cache.append(Model(str(DATA / "model")))
        return KaldiRecognizer(cache[0], 16000, json.dumps([phrase, "[unk]"]))
    return make

class ChatListener:
    """Hears 'NAME clip that' from other people: one recognizer per voice chat stream."""
    def __init__(self, heard, make=None):
        self.heard, self.make, self.config = heard, make or vosk_factory(), (False, "", "")
        self.procs, self.error, self.done = {}, "", threading.Event()
        self.thread = threading.Thread(target=self.watch, daemon=True)
        self.thread.start()

    def watch(self):
        used = None
        while not self.done.wait(1):
            try:
                on, name, app = self.config
                wanted = chat_streams(app) if on else set()
                for index in list(self.procs):
                    if index not in wanted or used != (name, app) or self.procs[index].poll() is not None:
                        self.procs.pop(index).kill()
                used = (name, app)
                for index in wanted - set(self.procs):
                    phrase = f"{name.lower().strip()} clip that"
                    rec = self.make(phrase)
                    p = self.procs[index] = subprocess.Popen(["parec", "--raw", "--format=s16le", "--rate=16000",
                        "--channels=1", "--latency-msec=100", f"--monitor-stream={index}"], stdout=subprocess.PIPE)
                    threading.Thread(target=self.hear, args=(p, rec, phrase), daemon=True).start()
                self.error = ""
            except Exception as e:
                self.error = str(e)
        for p in self.procs.values():
            p.kill()

    def hear(self, p, rec, phrase):
        last = 0.0
        while data := p.stdout.read(4000):
            done = rec.AcceptWaveform(data)
            said = json.loads(rec.Result())["text"] if done else json.loads(rec.PartialResult())["partial"]
            if matches(said, [phrase]) and time.monotonic() - last > 4:
                last = time.monotonic()
                rec.Reset()
                self.heard()

    def stop(self):
        self.done.set()
        self.thread.join(3)
