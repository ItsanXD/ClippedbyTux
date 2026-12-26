"""Real PulseAudio: two tones on two virtual outputs, clip, measure."""
import json, os, subprocess, sys, tempfile, time
import numpy as np
sh = lambda *c: subprocess.check_output(c, stderr=subprocess.DEVNULL)
tmp = tempfile.mkdtemp()
os.environ["XDG_RUNTIME_DIR"] = tmp
subprocess.run(["pulseaudio", "-D", "--exit-idle-time=-1"], capture_output=True)
time.sleep(2)
for s in ("game", "voice"):
    sh("pactl", "load-module", "module-null-sink", f"sink_name={s}")
env = dict(os.environ)
env.pop("DISPLAY", None); env.pop("WAYLAND_DISPLAY", None)  # trigger needs neither
def tone(sink, hz):
    return subprocess.Popen(["ffmpeg", "-v", "quiet", "-re", "-f", "lavfi", "-i",
        f"sine=frequency={hz}:sample_rate=48000", "-ac", "2", "-f", "pulse", "-device", sink, "x"])
def cli(*a):
    return json.loads(subprocess.run([sys.executable, "clipd.py", *a], env=env, capture_output=True).stdout)
def level(path, hz):
    x = np.frombuffer(sh("ffmpeg", "-v", "error", "-i", path, "-f", "s16le", "-ac", "1", "-"), np.int16)
    mid = x[len(x)//2 - 48000: len(x)//2 + 48000].astype(float)
    return abs(np.fft.rfft(mid))[hz * 2], len(x) / 48000
d = subprocess.Popen([sys.executable, "clipd.py", "run", "--out", tmp, "--source",
    "game=game.monitor", "--source", "voice=voice.monitor"], env=env)
tones = [tone("game", 440), tone("voice", 1000)]
try:
    time.sleep(5)
    early = cli("clip", "--seconds", "15")
    assert early["ok"] and early["partial"], early
    time.sleep(61)
    base = {}
    for sec in (15, 30, 45, 60):
        r = cli("clip", "--seconds", str(sec))
        assert r["ok"] and not r["partial"] and not r["offline"], r
        (g, length), (v, _) = level(r["path"], 440), level(r["path"], 1000)
        print(sec, "-> file length", round(length, 2), "game", int(g), "voice", int(v))
        assert abs(length - sec) < 0.2 and g > 1e6 and v > 1e6
        base = (g, v)
    cli("volume", "voice", "40")
    r = cli("clip", "--seconds", "15")
    g, v = level(r["path"], 440)[0], level(r["path"], 1000)[0]
    print("voice at 40%: game ratio", round(g/base[0], 2), "voice ratio", round(v/base[1], 2))
    assert abs(g/base[0] - 1) < .05 and abs(v/base[1] - .4) < .05
    print("ALL PASSED")
finally:
    for p in tones + [d]:
        p.kill()
