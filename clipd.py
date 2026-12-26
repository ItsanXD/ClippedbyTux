#!/usr/bin/env python3
"""Rolling-buffer audio clipper. Needs parec, ffmpeg, numpy."""
import argparse, json, os, shutil, socket, sqlite3, subprocess, sys, threading, time
from pathlib import Path
import numpy as np

RATE, DURATIONS = 48000, (15, 30, 45, 60)
SOCK = os.path.join(os.environ.get("XDG_RUNTIME_DIR", f"/tmp"), f"clipd-{os.getuid()}.sock")

class Ring:
    """Stereo ring addressed by frames since engine start, so sources stay aligned."""
    def __init__(self, seconds=62):
        self.size, self.pos, self.lock = seconds * RATE, 0, threading.Lock()
        self.buf = np.zeros((self.size, 2), np.int16)

    def write(self, block, now):  # now: seconds since start, at block's END
        with self.lock:
            start = max(0, int(now * RATE) - len(block))
            if abs(start - self.pos) > RATE // 5:  # stall or drift: resync
                gap = np.arange(max(self.pos, start - self.size), start)
                self.buf[gap % self.size] = 0
                self.pos = start
            self.buf[np.arange(self.pos, self.pos + len(block)) % self.size] = block
            self.pos += len(block)

    def read(self, end, n):
        with self.lock:
            idx = np.arange(end - n, end)
            ok = (idx >= max(0, self.pos - self.size)) & (idx < self.pos)
            out = np.zeros((n, 2), np.int16)
            out[ok] = self.buf[idx[ok] % self.size]
            return out

class Source:
    def __init__(self, spec, t0):
        self.name, rest = spec.split("=", 1)
        self.target, _, vol = rest.partition(",")
        self.volume, self.t0, self.ring = float(vol or 100) / 100, t0, Ring()
        self.last, self.stopped, self.proc = 0.0, False, None
        threading.Thread(target=self.capture, daemon=True).start()

    def capture(self):
        cmd = ["parec", "--raw", "--format=s16le", f"--rate={RATE}", "--channels=2",
               "--latency-msec=50"]
        cmd.append(f"--monitor-stream={self.target[4:]}" if self.target.startswith("app:")
                   else f"--device={self.target}")
        while not self.stopped:  # reconnect if the device or server goes away
            p = self.proc = subprocess.Popen(cmd, stdout=subprocess.PIPE)
            while chunk := p.stdout.read(RATE // 20 * 4):
                self.last = time.monotonic()
                self.ring.write(np.frombuffer(chunk[:len(chunk)//4*4], np.int16).reshape(-1, 2),
                                self.last - self.t0)
            p.wait()
            time.sleep(1)

    def stop(self):
        self.stopped = True
        if self.proc:
            self.proc.kill()

    def alive(self):
        return time.monotonic() - self.last < 2

def mix(parts):
    total = sum(samples.astype(np.float32) * gain for samples, gain in parts)
    peak = np.abs(total).max()
    if peak > 32767:  # scale down instead of distorting
        total *= 32767 / peak
    return total.astype(np.int16)

def save(pcm, outdir):
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    if shutil.disk_usage(outdir).free < 20_000_000:
        raise OSError(f"less than 20 MB free in {outdir}")
    stem, n = time.strftime("Clip_%Y-%m-%d_%H-%M-%S"), 1
    final = outdir / f"{stem}.m4a"
    while final.exists():
        n += 1
        final = outdir / f"{stem}_{n}.m4a"
    part = final.with_suffix(".part")
    try:
        r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "s16le", "-ar", str(RATE),
            "-ac", "2", "-i", "-", "-c:a", "aac", "-b:a", "192k", "-f", "mp4", str(part)],
            input=pcm.tobytes(), capture_output=True)
        if r.returncode or not part.stat().st_size:
            raise OSError("encoding failed: " + r.stderr.decode(errors="replace")[-300:])
        part.replace(final)
    finally:
        part.unlink(missing_ok=True)
    return final

def clip(sources, t0, seconds, outdir, dbfile=None):
    if seconds not in DURATIONS:
        raise ValueError(f"duration must be one of {DURATIONS}")
    live = [s for s in sources if s.alive()]
    if not live:
        raise OSError("no audio source is delivering data")
    end = int((time.monotonic() - t0 - 0.1) * RATE)
    n = min(seconds * RATE, end)
    if n < RATE:
        raise OSError("buffer has less than 1 second of audio")
    path = save(mix([(s.ring.read(end, n), s.volume) for s in sources]), outdir)
    result = {"ok": True, "path": str(path), "seconds": round(n / RATE, 1),
              "partial": n < seconds * RATE,
              "offline": [s.name for s in sources if not s.alive()]}
    db = sqlite3.connect(dbfile or Path(outdir) / "library.db")
    with db:
        db.execute("CREATE TABLE IF NOT EXISTS clips(path TEXT PRIMARY KEY, created REAL,"
                   " duration REAL, favorite INTEGER DEFAULT 0)")
        db.execute("INSERT INTO clips(path,created,duration) VALUES(?,?,?)",
                   (str(path), time.time(), n / RATE))
    db.close()
    return result

def run(a):
    if os.path.exists(SOCK):
        with socket.socket(socket.AF_UNIX) as probe:
            if probe.connect_ex(SOCK) == 0:
                sys.exit("clipd is already running")
        os.unlink(SOCK)
    t0 = time.monotonic()
    sources = [Source(s, t0) for s in a.source or
               ["mic=@DEFAULT_SOURCE@", "desktop=@DEFAULT_MONITOR@"]]
    server = socket.socket(socket.AF_UNIX)
    server.bind(SOCK)
    os.chmod(SOCK, 0o600)
    server.listen()
    print("Recording buffer active:", ", ".join(s.name for s in sources), flush=True)
    while True:
        conn, _ = server.accept()
        with conn:
            try:
                req = json.loads(conn.recv(4096))
                if req["cmd"] == "clip":
                    res = clip(sources, t0, req["seconds"] or a.seconds, a.out)
                else:
                    if req["cmd"] == "volume":
                        s = next((s for s in sources if s.name == req["name"]), None)
                        if not s:
                            raise ValueError("unknown source")
                        s.volume = max(0, min(req["percent"], 100)) / 100
                    res = {"ok": True, "sources": {s.name: {"volume": round(s.volume*100),
                           "capturing": s.alive()} for s in sources}}
            except Exception as e:
                res = {"ok": False, "error": str(e)}
            try:
                conn.sendall(json.dumps(res).encode())
            except OSError:
                pass
            if shutil.which("notify-send") and "seconds" in res:
                subprocess.Popen(["notify-send", "Clip saved", f"{res['seconds']} s"])
            elif shutil.which("notify-send") and not res["ok"]:
                subprocess.Popen(["notify-send", "Clip failed", res["error"]])

def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--source", action="append", help="name=DEVICE|app:INDEX[,volume%%]")
    r.add_argument("--out", default=str(Path.home() / "Clips"))
    r.add_argument("--seconds", type=int, choices=DURATIONS, default=30)
    sub.add_parser("clip").add_argument("--seconds", type=int, choices=DURATIONS)
    sub.add_parser("status")
    v = sub.add_parser("volume")
    v.add_argument("name")
    v.add_argument("percent", type=int)
    a = p.parse_args()
    if a.cmd == "run":
        missing = [t for t in ("parec", "ffmpeg") if not shutil.which(t)]
        if missing:
            sys.exit(f"Missing programs: {', '.join(missing)}")
        return run(a)
    with socket.socket(socket.AF_UNIX) as c:
        try:
            c.connect(SOCK)
        except OSError:
            sys.exit("clipd is not running")
        c.sendall(json.dumps(vars(a)).encode())
        reply = c.makefile().read()
    print(reply)
    sys.exit(0 if json.loads(reply)["ok"] else 1)

if __name__ == "__main__":
    main()
