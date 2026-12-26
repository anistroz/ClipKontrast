"""The bug reports of 8-26 December: long videos on computers with little memory, files Windows locked, a clip that hangs,
videos that came back after Delete, a dropped connection, connecting YouTube, and a finished video pasted as a live one.
Usage: test_reports_dec26.py <project root>"""
import os
import stat
import subprocess
import sys
import tempfile
import threading
import time
import tracemalloc
from pathlib import Path

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))
TMP = Path(tempfile.gettempdir()) / f"ck-dec26-{os.urandom(5).hex()}"      # not mkdtemp: on Windows it locks what is in it (tested below)
TMP.mkdir()
os.environ.update(CLIPKONTRAST_DATA=str(TMP / "data"), CLIPKONTRAST_FETCH_MODEL="0", CLIPKONTRAST_WHISPER="0", CLIPKONTRAST_UPDATE_CHECK="0",
                  CLIPKONTRAST_ACCOUNTS="0", CLIPKONTRAST_EARN_ONLY="0", DATABASE_URL="", CLIPKONTRAST_AUTO_RELOAD="0")
sys.stdout.reconfigure(line_buffering=True)                     # it ends with os._exit, which doesn't write out what is waiting
import numpy as np  # noqa: E402
import soundfile as sf  # noqa: E402

from studio import autoreport, config, ctx, fetch_model, jobs, media, render, safe, sounds, transcribe  # noqa: E402

fails = 0


def check(name, got, want=True):
    global fails
    ok = got == want
    fails += not ok
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"   got {got!r}"))


def raises(fn, kind=Exception):
    try:
        fn()
    except kind as e:
        return e
    return None


# ---------------------------------------------------------------- a long video on a computer with little memory
MIN = 266                                                       # as long as the video in the report
wav = TMP / "long.wav"
rng = np.random.default_rng(1)
with sf.SoundFile(str(wav), "w", 16000, 1, "PCM_16") as f:
    minute = (rng.standard_normal(16000 * 60) * 3000).astype(np.int16)
    for _ in range(MIN):
        f.write(minute)
short = TMP / "short.wav"
sf.write(str(short), minute[:40000], 16000, "PCM_16")
check("the sound read from the drive is the same as the sound loaded", bool(np.array_equal(media.map_audio(short), media.load_audio(short))))
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(short), "-c:a", "pcm_s16le", str(TMP / "ff.wav")], check=True)
check("...also with ffmpeg's longer header", bool(np.array_equal(media.map_audio(TMP / "ff.wav"), media.load_audio(TMP / "ff.wav"))))
real_decode, real_take = transcribe.decode_pieces, (transcribe._take, transcribe._take_now)
seen = []


def fake_decode(pieces, rec=None):
    seen.append(sum(len(p) for p in pieces))
    return [(["▁word"], [0.5]) for _ in pieces]


transcribe.decode_pieces, transcribe._take, transcribe._take_now = fake_decode, lambda: "rec", lambda: "rec"
tracemalloc.start()
audio = media.map_audio(wav)
words = transcribe.transcribe(audio)
db, voice = media.loudness_per_second(audio), media.voice_per_second(audio)
peak = tracemalloc.get_traced_memory()[1] / 1e6
tracemalloc.stop()
print(f"  {MIN} minutes heard with {peak:.0f} MB")
check("a 266 minute video is heard in under 150 MB (it took over 1,500)", peak < 150)
check("...and all of it is heard", abs(sum(seen) / 16000 - MIN * 60) < 1 and len(words) == len(seen) and len(db) == MIN * 60)
ram, transcribe.RAM_GB = transcribe.RAM_GB, 3
check("with 3 GB the pieces are shorter", max(b - a for a, b in transcribe._chunks(audio[:16000 * 300])) <= 13 * 16000)
check("...and clips are made one at a time", jobs.render_workers(), 1)
transcribe.RAM_GB = 8
check("with 8 GB there are two or more, as before", jobs.render_workers() >= 2)
transcribe.RAM_GB = ram
# the model is let go of when a computer with 8 GB has nothing for it to hear, and comes back when it does
made = []
real_new, transcribe._new = transcribe._new, lambda: made.append(1) or f"model {len(made)}"
transcribe._take, transcribe._take_now = real_take
transcribe.RAM_GB, transcribe.REST_AFTER, copies, transcribe.COPIES = 7.8, 0.3, transcribe.COPIES, 1
transcribe._give_back(transcribe._take())
time.sleep(0.8)
check("8 GB: an unused speech model is let go of", (transcribe._free.empty(), transcribe._made), (True, 0))
rec = transcribe._take()
waiting = []
th = threading.Thread(target=lambda: waiting.append(transcribe._take()), daemon=True)
th.start()
time.sleep(0.2)
transcribe._give_back(rec)
th.join(4)
check("...and loaded again when it's needed, one copy for everyone", (len(made), waiting), (2, ["model 2"]))
while transcribe._rest["on"]:
    time.sleep(0.05)
transcribe.RAM_GB = 32
transcribe._give_back(waiting[0])
time.sleep(0.8)
check("with plenty of memory it stays ready", transcribe._free.qsize(), 1)
transcribe.let_go()
transcribe._new, transcribe.RAM_GB, transcribe.REST_AFTER, transcribe.COPIES = real_new, ram, 60, copies
transcribe._take, transcribe._take_now = lambda: "rec", lambda: "rec"
tries, naps = [], []


def short_of_memory(pieces, rec=None):
    tries.append(1)
    if len(tries) < 3:
        raise RuntimeError("bad allocation")
    return fake_decode(pieces, rec)


nap, time.sleep = time.sleep, lambda s: naps.append(s)
transcribe.decode_pieces = short_of_memory
check("out of memory for a moment: tried again, not failed", len(transcribe.transcribe(audio[:16000 * 10])), 1)
transcribe.decode_pieces = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("bad allocation"))
e = raises(lambda: transcribe.transcribe(audio[:16000 * 10]))
time.sleep = nap
check("out of memory for good: said in plain words", "ran out of memory" in safe.friendly(e))
transcribe.decode_pieces, (transcribe._take, transcribe._take_now) = real_decode, real_take
del audio

# ---------------------------------------------------------------- the encoder out of memory: made the light way
clipsrc = TMP / "src.mp4"
subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=1280x720:r=30:d=6", "-f", "lavfi", "-i", "sine=440:d=6",
                "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(clipsrc)], check=True)
real_encode, asked = render._encode, []


def poor(cmd, cwd, **kw):
    asked.append(cmd)
    if "superfast" not in cmd:
        return render._Done(1, "[enc:libx264 @ 0000] Error submitting video frame to the encoder\nGeneric error in an external library")
    return real_encode(cmd, cwd, **kw)


render._encode = poor
before = dict(render._hw_ok)
out = render.render_clip(clipsrc, TMP / "clips", "clip01", {"start": 1, "end": 5, "hook": "Hi", "layout": "blur", "captions": True},
                         [{"w": "hello", "s": 1.2, "e": 1.6}, {"w": "there", "s": 1.7, "e": 2.2}], 1280, 720)
got = media.probe(TMP / "clips" / out["file"])
check("an encoder with no memory left: the clip is made the light way", (got["width"], got["height"], round(got["duration"])), (1080, 1920, 4))
render._encode = lambda cmd, cwd, **kw: render._Done(1, "Generic error in an external library")
e = raises(lambda: render.render_clip(clipsrc, TMP / "clips", "clip02", {"start": 1, "end": 5}, [], 1280, 720))
check("...and if that fails too, it says the computer ran out of memory", "ran out of memory" in safe.friendly(e))
n = len(asked)
asked.clear()
render._encode = lambda cmd, cwd, **kw: (asked.append(cmd), render._Done(1, "No such filter: nope"))[1]
e = raises(lambda: render.render_clip(clipsrc, TMP / "clips", "clip02", {"start": 1, "end": 5}, [], 1280, 720))
check("any other error is said as it is, without the light try", "No such filter" in str(e) and not any("superfast" in c for c in asked))
render._encode = real_encode
render._hw_ok.clear()
render._hw_ok.update(before)

# ---------------------------------------------------------------- files Windows locks
w1, w2 = media.workdir("x"), media.workdir("x")
check("a work folder of its own each time", w1 != w2 and w1.is_dir() and w2.is_dir())


def ordinary(acl):
    """The person's own name is on it, and it isn't limited to whoever made the file."""
    return "OWNER RIGHTS" not in acl.upper() and f"\\{os.environ.get('USERNAME', '?')}:".lower() in acl.lower()


if os.name == "nt":
    (w1 / "a.jpg").write_bytes(b"x")
    os.replace(w1 / "a.jpg", TMP / "a.jpg")
    acl = subprocess.run(["icacls", str(TMP / "a.jpg")], capture_output=True, text=True).stdout
    print("  " + " ".join(acl.split()))
    check("a file made there has ordinary permissions, not only its maker's", ordinary(acl))
    old = Path(tempfile.mkdtemp(prefix="old"))
    (old / "b.jpg").write_bytes(b"x")
    (TMP / "locked").mkdir()
    os.replace(old / "b.jpg", TMP / "locked" / "b.jpg")
    acl = subprocess.run(["icacls", str(TMP / "locked" / "b.jpg")], capture_output=True, text=True).stdout
    print("  before: " + " ".join(acl.split()))
    check("(the old way did lock them)", "OWNER RIGHTS" in acl.upper())
    check("...and those are opened up again", media.open_up(TMP / "locked"))
    acl = subprocess.run(["icacls", str(TMP / "locked" / "b.jpg")], capture_output=True, text=True).stdout
    print("  after: " + " ".join(acl.split()))
    check("...with ordinary permissions", ordinary(acl))
else:
    check("...only for this person on a shared computer", stat.S_IMODE(w1.stat().st_mode), 0o700)
(w1 / "new").write_text("new")
(TMP / "old").write_text("old")
real_replace, left = os.replace, [2]


def held(a, b):
    if str(b).endswith("old") and left[0] and Path(b).exists():
        left[0] -= 1
        raise PermissionError(13, "Permission denied", str(b))
    return real_replace(a, b)


os.replace = held
media.place(w1 / "new", TMP / "old")
os.replace = real_replace
check("a finished file goes over one that Windows holds", (TMP / "old").read_text(), "new")
check("a file held for good is said in plain words", "antivirus" in safe.friendly(PermissionError(13, "Permission denied", "C:\\a\\b\\clip01.mp4")))
md = config.ASR_MODEL_DIR
md.mkdir(parents=True, exist_ok=True)
for name in ("tokens.txt", "encoder.int8.onnx", "decoder.int8.onnx", "joiner.int8.onnx"):
    (md / name).write_bytes(b"x")
check("the speech model is there", fetch_model.ready())
real_whole = fetch_model._whole
fetch_model._whole = lambda d: (_ for _ in ()).throw(PermissionError(13, "Access is denied"))
check("a speech model Windows won't let us read counts as missing: downloaded again, not an error for ever", fetch_model.ready(), False)
fetch_model._whole = real_whole
(md / "joiner.int8.onnx").unlink()
check("...and so does one with a part missing", fetch_model.ready(), False)

# ---------------------------------------------------------------- a clip that hangs
uid = "u_local"
token = ctx._uid.set(uid)


def video(jid, clips, **kw):
    d = config.USERS_DIR / uid / "jobs" / jid
    (d / "clips").mkdir(parents=True, exist_ok=True)
    (d / "words.json").write_text("[]")
    job = {"id": jid, "dir": str(d), "user": uid, "kind": "video", "creator": None, "status": "done", "stage": "Done", "title": jid, "name": jid, "created": time.time(),
           "options": {"captions": True}, "source": {"type": "url", "url": "https://youtu.be/x"}, "duration": 100, "clips": clips, **kw}
    jobs._jobs[jid] = job
    jobs._by_user.setdefault(uid, {})[jid] = job
    return job


def clip(cid, **kw):
    return {"id": cid, "start": 1, "end": 20, "status": "queued", "title": cid, "hook": "", "score": 5, "version": 1, "layout": "blur", "style": "bounce", **kw}


stuck, order = threading.Event(), []
real_render = jobs._render_one


def hang(job, c, words):
    order.append(c["id"])
    if c["id"] == "bad" and order.count("bad") == 1:
        stuck.wait(20)
        return
    c.update(status="done")


jobs._render_one, limit, jobs.CLIP_MINUTES = hang, jobs.CLIP_MINUTES, 1.5 / 60
v = video("hang-1", [clip("bad"), clip("good")])
threading.Thread(target=jobs._worker, args=(True,), daemon=True).start()
for c in v["clips"]:
    jobs._q.put(("clip", "hang-1", c["id"]))
end = time.time() + 12
while time.time() < end and v["clips"][1]["status"] != "done":
    time.sleep(0.1)
check("a clip that hangs is stopped and says so", (v["clips"][0]["status"], "took too long" in (v["clips"][0].get("error") or "")), ("error", True))
check("...and the clip waiting behind it is made", v["clips"][1]["status"], "done")
check("...and the one that hung can be made again at once (it said \"being made right now\")", jobs.clip_busy(v, v["clips"][0]), False)
v["clips"][0]["status"] = "queued"
jobs._q.put(("clip", "hang-1", "bad"))
end = time.time() + 8
while time.time() < end and v["clips"][0]["status"] != "done":
    time.sleep(0.1)
check("...which works", v["clips"][0]["status"], "done")
stuck.set()
jobs._render_one, jobs.CLIP_MINUTES = real_render, limit

# closed on again and again while the same clip is being made
v = video("loop-1", [clip("c1", status="rendering"), clip("c2")])
states = []
for _ in range(4):
    jobs.save(v)
    jobs._load_file(Path(v["dir"]) / "job.json", uid)
    v = jobs._jobs["loop-1"]
    states.append(v["clips"][0]["status"])
    if v["clips"][0]["status"] == "queued":
        v["clips"][0]["status"] = "rendering"
    v.pop("remake", None)
check("a clip that never gets finished is tried again after two restarts, then says so", states, ["queued", "queued", "error", "error"])
check("...and a clip only waiting its turn is still made", v["clips"][1]["status"], "queued")

# ---------------------------------------------------------------- deleted stays deleted
v = video("del-1", [])
jobs.save(v)
d, real_rm = Path(v["dir"]), jobs.shutil.rmtree
jobs.shutil.rmtree = lambda *a, **k: None                       # Windows: a file in it is held
jobs.delete("del-1")
jobs._load_file(d / "job.json", uid)
check("a video whose file was held while deleting doesn't come back", "del-1" in jobs._jobs, False)
jobs.shutil.rmtree = real_rm
jobs._load_file(d / "job.json", uid)
check("...and its folder is cleared at the next start", d.exists(), False)

left_over = config.USERS_DIR / uid / "jobs" / "del-2"
left_over.mkdir(parents=True)
(left_over / jobs.GONE).write_text("1")
(left_over / "source.mp4").write_bytes(b"x")
jobs.load_user(uid)
check("...even when only a held file was left in it", left_over.exists(), False)

# ---------------------------------------------------------------- the internet dropping for a moment
calls = []


def drops():
    calls.append(1)
    if len(calls) < 3:
        raise RuntimeError("[kick:vod] Unable to download JSON metadata: [WinError 10054] An existing connection was forcibly closed by the remote host")
    return "ok"


nap, time.sleep = time.sleep, lambda s: None
check("a dropped connection is tried again", (media.again(drops), len(calls)), ("ok", 3))
calls.clear()
check("...a private video isn't", (raises(lambda: media.again(lambda: (calls.append(1), (_ for _ in ()).throw(RuntimeError("Private video")))[1])) is not None, len(calls)), (True, 1))
time.sleep = nap

# ---------------------------------------------------------------- YouTube names a video but offers no download to its usual apps
asked = []


class Tube:
    def __init__(self, opts):
        self.who = opts.get("extractor_args", {}).get("youtube", {}).get("player_client")

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def extract_info(self, url, download=False, **k):
        asked.append(self.who)
        if self.who == ["web_embedded"]:
            return {"title": "Found", "duration": 5}
        raise RuntimeError("ERROR: [youtube] abc: Requested format is not available. Use --list-formats for a list of available formats")


real_ydl, media._ydl = media._ydl, Tube
check("no download offered to YouTube's usual apps: its other apps are asked too", (media.info("https://youtu.be/abc")["title"], len(asked)), ("Found", 7))
media._ydl = real_ydl

# ---------------------------------------------------------------- not a bug: not reported as one
sent = []
(md / "joiner.int8.onnx").write_bytes(b"x")
real_report, autoreport.report = autoreport.report, lambda *a, **k: sent.append(a)
real_info, media.info = media.info, lambda url: {"kind": "video", "duration": 0, "is_live": True, "title": "x", "uploader": "y"}
v = video("live-1", [], status="queued")
v["options"] = dict(jobs.DEFAULTS)
threading.Thread(target=jobs._worker, daemon=True).start()
jobs._q.put(("job", "live-1", None), user=uid)
end = time.time() + 8
while time.time() < end and v["status"] != "error":
    time.sleep(0.1)
check("a stream that's still live says what to do", "Clip a live stream" in (v.get("error") or ""))
check("...and sends no problem report", sent, [])
media.info, autoreport.report = real_info, real_report

# ---------------------------------------------------------------- the ear for laughs and cheers hears at the right loudness


class Ear:
    def create_stream(self):
        return self

    def accept_waveform(self, rate, x):
        self.top = max(getattr(self, "top", 0), float(np.abs(x).max()))

    def compute(self, st):
        return []


ear = Ear()
r1, r2, sounds.ready, sounds._tagger = sounds.ready, sounds._tagger, lambda: True, lambda: ear
sounds.per_second((np.sin(np.arange(32000) / 9) * 20000).astype(np.int16))
check("the ear for laughs and cheers gets sound from -1 to 1", 0.5 < ear.top <= 1.0)
sounds.ready, sounds._tagger = r1, r2

# ---------------------------------------------------------------- connecting YouTube
from fastapi.testclient import TestClient  # noqa: E402
from studio import accounts, db, server  # noqa: E402

db.init()
c = TestClient(server.app, base_url="http://127.0.0.1:8765")
accounts.save_app("youtube", "123-abc.apps.googleusercontent.com", "GOCSPX-test")
r = c.get("/oauth/youtube/start?window=1", follow_redirects=False)
check("Connect goes to Google's own page", r.status_code == 303 and r.headers["location"].startswith("https://accounts.google.com/"))
r = c.get("/oauth/youtube/callback?error=access_denied", follow_redirects=False)
check("from the app's window, the browser says how it went and to go back", (r.status_code, "go back to ClipKontrast" in r.text), (200, True))
r = c.get("/oauth/youtube/callback?error=%3Cscript%3E&error_description=%3Cscript%3Ealert(1)%3C/script%3E", follow_redirects=False)
check("in an ordinary browser it's back in Settings, as before", r.status_code == 303 and r.headers["location"].startswith("/app/settings/apps"))
c.get("/oauth/youtube/start?window=1", follow_redirects=False)
r = c.get("/oauth/youtube/callback?error=x&error_description=%3Cscript%3Ealert(1)%3C/script%3E", follow_redirects=False)
check("...and what the site sent is shown as text only", "<script>" not in r.text and "&lt;script&gt;" in r.text)
page = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
check("the guide says to publish the app, and the window opens the ordinary browser", "Publish app" in page and 'window=1" target="_blank"' in page)

ctx._uid.reset(token)
print("\n" + ("ALL PASSED" if not fails else f"{fails} FAILED"))
os._exit(1 if fails else 0)
