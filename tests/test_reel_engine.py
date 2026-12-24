"""The reel engine for real, on the bundled sample take: every style draws, a shot renders, the sound is made, a folder with letters outside
English works. Needs OpenCV; without it the test says so and passes (CK_GET_REEL=1 installs it first, as the app does).

    python tests/test_reel_engine.py"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

base = Path(tempfile.mkdtemp(prefix="ck-reel-engine-"))
os.environ.update(CLIPKONTRAST_DATA=str(base / "data"), DATABASE_URL="", CLIPKONTRAST_FETCH_MODEL="0", CLIPKONTRAST_WHISPER="0", CLIPKONTRAST_AI_KEY="")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from studio import reelplan, reels  # noqa: E402

bad = 0


def ok(name, cond, extra=""):
    global bad
    bad += not cond
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"  {extra}"))


if not reels.have_cv() and os.environ.get("CK_GET_REEL"):
    reels._pip("--no-deps", reels.OPENCV)
    reels._pip("onnxruntime")
    ok("OpenCV installs the way the app installs it", reels.have_cv())
if not reels.have_cv():
    print("OpenCV isn't installed here: the engine is tested where it is")
    sys.exit(1 if bad else 0)

d = base / "O'Neil हिंदी ü"
shutil.copytree(reels.SAMPLE, d)
words = json.loads((d / "words.json").read_text(encoding="utf-8"))
edit = reelplan.clean(json.loads((d / "edit.json").read_text(encoding="utf-8")), words, 90)
env = reels._env()


def work(*a):
    p = subprocess.run([sys.executable, str(reels.WORK), a[0], str(d), *map(str, a[1:])], capture_output=True, text=True, encoding="utf-8", errors="replace", env=env, timeout=600)
    return p, [json.loads(x) for x in p.stdout.splitlines() if x.startswith("{")]


P = reelplan.compile_plan(edit, words, "billboard")
(d / "plan.json").write_text(json.dumps(P), encoding="utf-8")
p, out = work("tryon", reelplan.moments(P)[0], *reelplan.STYLES)
ok("all twelve styles draw the sample", all((d / f"look_{s}.jpg").is_file() for s in reelplan.STYLES), [x for x in out if x.get("error")] or p.stderr[-600:])
sizes = {(d / f"look_{s}.jpg").stat().st_size for s in reelplan.STYLES if (d / f"look_{s}.jpg").is_file()}
ok("...each its own picture", len(sizes) == 12, len(sizes))
P = reelplan.compile_plan(reelplan.clean({**edit, "color": "#ff3b30", "font": "tall", "handle": "@me"}, words, 90), words, "wine")
(d / "plan.json").write_text(json.dumps(P), encoding="utf-8")
(d / "shots").mkdir()
p, out = work("shots", "shots", "0:0:12:a-0.mp4", "0:12:20:a-1.mp4")
ok("a shot is drawn in pieces, with the person's own colour, font and handle", p.returncode == 0 and sum(x.get("f", 0) for x in out) == 20, p.stderr[-600:])
reels._join([d / "shots" / "a-0.mp4", d / "shots" / "a-1.mp4"], d / "shots" / "a.mp4")
n = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v", "-show_entries", "stream=nb_read_frames,width,height", "-of", "csv=p=0", str(d / "shots" / "a.mp4")],
                   capture_output=True, text=True).stdout.strip()
ok("...and the pieces join without losing a frame", n == "1080,1920,20", n)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=f=200:d=3", "-ac", "2", "-ar", "48000", str(d / "voice.wav")], check=True)
p, out = work("sound")
secs = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(d / "sound.m4a")], capture_output=True, text=True).stdout.strip()
ok("the sound is exactly as long as the reel", p.returncode == 0 and abs(float(secs or 0) - P["END"]) < .06, (secs, P["END"], p.stderr[-400:]))
(d / "stems").mkdir()
p, out = work("sound", "stems")
ok("the voice, the music and the effects apart, for another editor", p.returncode == 0 and all((d / "stems" / f"{n}.wav").is_file() for n in ("voice", "music", "effects")), p.stderr[-400:])

# the cut-out: every third frame looked at, the rest carried along
if Path(env["CK_MODNET"]).is_file() or os.environ.get("CK_GET_REEL"):
    if not Path(env["CK_MODNET"]).is_file():
        os.environ["CLIPKONTRAST_FETCH_MODEL"] = "1"     # fetched here the way the app fetches it for someone's first reel
        reels.ensure_tools(lambda t: None)
    p, out = work("matte", 0, 60, str(d / "m.mp4"), 2)
    n = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v", "-show_entries", "stream=nb_read_frames,width,height", "-of", "csv=p=0", str(d / "m.mp4")], capture_output=True, text=True).stdout.strip()
    ok("the cut-out has every frame, though the model looked at a third of them", p.returncode == 0 and n == "540,960,60" and out[-1].get("looked", 99) < 40, (n, out[-1:], p.stderr[-300:]))

# the voice: noise goes, the voice stays, music is told from noise, a beat is found
sys.path.insert(0, str(reels.WORK.parent))
import numpy as np  # noqa: E402
import voice  # noqa: E402
t = np.arange(48000 * 6) / 48000
rng = np.random.default_rng(3)
fan = (rng.normal(0, .02, len(t)) + .03 * np.sin(2 * np.pi * 100 * t) + .02 * np.sin(2 * np.pi * 200 * t))[:, None].astype(np.float32).repeat(2, 1)
low = fan.mean(1)[::3]
c = voice.clean(fan, low)
ok("a fan is taken down by more than 10 dB, and isn't mistaken for music", len(c) == len(fan) and np.sqrt((c ** 2).mean()) < .32 * np.sqrt((fan ** 2).mean()) and voice.music_under(fan, c) < 5, (float(np.sqrt((c ** 2).mean() / (fan ** 2).mean())), voice.music_under(fan, c)))
click = np.zeros((48000 * 20, 2), np.float32)
for k in np.arange(.25, 19.5, .5):
    i = int(k * 48000)
    click[i:i + 2400] += (rng.normal(0, .5, 2400) * np.exp(-np.arange(2400) / 500))[:, None]
b = voice.beats(click)
ok("the beat of a track is found: 120 a minute, first at a quarter second", b and abs(b[0] - .5) < .01 and min(abs(b[1] - .25), abs(b[1] - .75)) < .04, b)
shutil.rmtree(base, ignore_errors=True)
print("\n" + ("Something failed" if bad else "All good"))
sys.exit(1 if bad else 0)
