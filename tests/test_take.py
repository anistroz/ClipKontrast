"""Add your take: a recording is put on a clip in every way there is, kept when the clip is made again, and taken off without a
trace. Real ffmpeg, small stand-in videos; no speech model, no AI.

    python tests/test_take.py"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

tmp = tempfile.mkdtemp(prefix="ck-take-")
os.environ.update(CLIPKONTRAST_DATA=tmp, DATABASE_URL="", CLIPKONTRAST_ACCOUNTS="0", CLIPKONTRAST_FETCH_MODEL="0", CLIPKONTRAST_AI_KEY="",
                  CLIPKONTRAST_WHISPER="0", CLIPKONTRAST_UPDATE_CHECK="0")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from studio import account, auth, ctx, db, fetch_model, jobs, posting, reels, render, take, transcribe  # noqa: E402

bad = 0


def ok(name, cond, extra=""):
    global bad
    bad += not cond
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"  {extra}"))


def ff(*a):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *map(str, a)], check=True)


def streams(f):
    d = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-print_format", "json", str(f)], capture_output=True, text=True).stdout)["streams"]
    return {s["codec_type"]: s for s in d}


def dot(f, t, x, y):
    """The colour of one point of the picture, t seconds in."""
    o = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", str(f), "-frames:v", "1", "-vf", f"crop=8:8:{x}:{y},scale=1:1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    return tuple(o[:3])


def is_blue(c): return c[2] > 150 and c[0] < 90
def is_red(c): return c[0] > 150 and c[2] < 90


db.init()
render.install_fonts()
ctx.set_uid(auth.local_user().id)
jobs.submit = lambda fn: fn()                                        # done at once here, not in the background
reels.hear = lambda audio, *a, **k: ([{"w": "watch", "s": 1.0, "e": 1.3}, {"w": "this", "s": 1.4, "e": 1.9}], "en")
transcribe.model_ready = lambda: True
T = Path(tmp) / "t"
T.mkdir()
ff("-f", "lavfi", "-i", "color=red:s=360x640:r=30:d=6", "-f", "lavfi", "-i", "sine=300:d=6", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac", T / "clip.mp4")
ff("-f", "lavfi", "-i", "color=blue:s=640x480:r=25:d=3", "-f", "lavfi", "-i", "sine=500:d=3", "-c:v", "libvpx", "-deadline", "realtime", "-c:a", "libopus", T / "whole.webm")
with open(T / "cam.webm", "wb") as f:                                # the way a browser records: written as it goes, so it doesn't know its length
    f.write(subprocess.run(["ffmpeg", "-v", "error", "-i", str(T / "whole.webm"), "-c", "copy", "-f", "webm", "-live", "1", "-"], capture_output=True).stdout)
ff("-f", "lavfi", "-i", "sine=500:d=3", "-c:a", "aac", T / "note.m4a")
ff("-f", "lavfi", "-i", "anullsrc=d=3", "-c:a", "aac", T / "quiet.m4a")
ff("-f", "lavfi", "-i", "color=blue:s=320x240:d=3", "-pix_fmt", "yuv420p", T / "mute.mp4")
ff("-i", T / "note.m4a", "-t", "0.5", T / "short.m4a")
(T / "junk.mp4").write_bytes(b"not a video")

job = jobs.create({"name": "A stream"}, {"captions": False}, enqueue=False)
C = Path(job["dir"]) / "clips"
C.mkdir(exist_ok=True)
job.update(source_path=str(T / "clip.mp4"), duration=6.0, width=360, height=640, status="done", title="A stream", uploader="RedKart",
           clips=[{"id": "clip01", "start": 0.0, "end": 6.0, "hook": "", "title": "One", "description": "", "style": "bounce", "layout": "crop", "status": "queued", "score": 5,
                   "captions": False, "zoom": False, "tighten": False}])
clip = job["clips"][0]
jobs.render_one(job, clip, [])
ok("the clip itself is made", clip["status"] == "done", clip.get("error"))


def put(slot, name, how=None, when=None):
    f = T / ("up-" + name)
    shutil.copy(T / name, f)
    take.add(job, clip, slot, f, how, when)
    return clip.get("take") or {}


def refused(slot, name):
    t = put(slot, name)
    return t["error"] or ""


# ---- recordings that can't be used say why, and the clip is left alone
before = dict(clip)
ok("a file that isn't a video is refused in plain words", "can't be read" in refused("open", "junk.mp4"), clip["take"])
ok("a recording with no sound is refused", "no sound" in refused("open", "mute.mp4"), clip["take"])
ok("a silent recording is refused, with what to check", "microphone" in refused("open", "quiet.m4a"), clip["take"])
ok("one that is too short is refused", "too short" in refused("open", "short.m4a"), clip["take"])
ok("...and the clip is still as it was", clip["file"] == before["file"] and "plain" not in clip and clip["status"] == "done" and not clip["take"].get("open"))
try:
    put("last", "note.m4a")
    ok("a last word needs a take first", False)
except take.Problem:
    ok("a last word needs a take first", True)

# ---- on top, before the clip: the way it is unless someone chooses otherwise
t = put("open", "cam.webm")
f = C / clip["file"]
s = streams(f)
ok("what was said is heard, to be written on screen", t["open"]["words"] == 2, t["open"])
ok("a browser's recording goes on, above the clip and before it", t["state"] == "done" and (t["how"], t["when"]) == ("top", "before"), t)
ok("the silence before and after the words is left out", abs(t["open"]["secs"] - 1.6) < .06, t["open"])
ok("the new video is 1080x1920, take and clip together", (s["video"]["width"], s["video"]["height"]) == (1080, 1920) and abs(float(s["video"]["duration"]) - 7.6) < .1, s["video"]["duration"])
ok("sound and picture end together", abs(float(s["video"]["duration"]) - float(s["audio"]["duration"])) < .06, s["audio"]["duration"])
ok("the person is on top, the clip waits below, then fills the picture", is_blue(dot(f, .3, 200, 200)) and not is_blue(dot(f, .3, 540, 1700)) and is_red(dot(f, 3, 200, 200)))
ok("the clip as it was is kept", clip["plain"]["file"] == "clip01.mp4" and (C / "clip01.mp4").is_file() and (C / clip["cover"]).is_file())
ok("no path of this computer is sent to the page", tmp not in json.dumps(jobs.public(job)["clips"]))

# ---- the speech model isn't here yet: it is fetched, and that is said
said, tell = [], take._tell
take._tell = lambda j, c, stage, pct: (said.append(stage), tell(j, c, stage, pct))
transcribe.model_ready, os.environ["CLIPKONTRAST_FETCH_MODEL"], fetch_model.ensure = (lambda: False), "1", lambda on: on(40)
t = put("open", "cam.webm")
ok("a first take waits for the speech model, and says how far it is", any("(40%)" in x for x in said) and t["open"]["words"] == 2, said)
transcribe.model_ready, os.environ["CLIPKONTRAST_FETCH_MODEL"], take._tell = (lambda: True), "0", tell

# ---- a last word, over the clip, halfway, only the voice
t = put("last", "note.m4a")
ok("a voice note as the last word is heard, not seen", t["state"] == "done" and not t["last"]["video"] and abs(t["total"] - 9.2) < .1, t)
ok("the version before it is cleared away", len(list(C.glob("*-take*.mp4"))) == 1, list(C.iterdir()))
take.change(job, clip, when="over", last=False)
t, f = clip["take"], C / clip["file"]
ok("over the clip: no longer than the clip", t["state"] == "done" and abs(t["total"] - 6) < .1 and not t.get("last"), t)
ok("...with the person above it only while they talk", is_blue(dot(f, .5, 200, 200)) and is_red(dot(f, 3, 200, 200)))
take.change(job, clip, when="halfway")
t, f = clip["take"], C / clip["file"]
ok("halfway: clip, person, clip", is_red(dot(f, 1, 200, 200)) and is_red(dot(f, 7, 200, 200)) and abs(t["total"] - 7.6) < .1, t)
take.change(job, clip, how="voice", when="before")
ok("only the voice: the person isn't shown", clip["take"]["state"] == "done" and not is_blue(dot(C / clip["file"], .3, 200, 200)))
r = refused("open", "quiet.m4a")
ok("a second try that fails keeps the first", "microphone" in r and clip["take"]["open"]["video"] and (C / clip["file"]).is_file() and "plain" in clip, clip["take"])
take.change(job, clip, how="nonsense", when=5)
ok("a way there isn't leaves it as it was", (clip["take"]["how"], clip["take"]["when"], clip["take"]["state"]) == ("voice", "before", "done"), clip["take"])

# ---- cut out, when the reel maker isn't on this computer
take.change(job, clip, how="cut")
ok("cut out says so when it can't be had, and what works without it", clip["take"]["state"] == "error" and "You on top" in clip["take"]["error"], clip["take"])
ok("...and the video before it is still there", (C / clip["file"]).is_file())
take.change(job, clip, how="top")

# ---- the clip is made again: the take goes back on by itself
clip["title"] = "Two"
jobs.render_one(job, clip, [])
ok("a clip made again gets its take back", clip["take"]["state"] == "done" and "-take" in clip["file"] and is_blue(dot(C / clip["file"], .3, 200, 200)), clip["take"])
ok("...and nothing is left lying around", len(list(C.glob("*-take*.mp4"))) == 1 and len(list(C.glob("*-take*.jpg"))) == 1, list(C.iterdir()))

# ---- while it's being put on
clip["take"]["state"] = "making"
ok("a clip counts as busy meanwhile", jobs.clip_busy(job, clip))
for name, fn in (("changed", lambda: take.change(job, clip, how="voice")), ("taken off", lambda: take.remove(job, clip))):
    try:
        fn()
        ok(f"it can't be {name} meanwhile", False)
    except take.Problem:
        ok(f"it can't be {name} meanwhile", True)
p = {"id": "p1", "job": job["id"], "clip": "clip01", "account": "nobody", "account_name": "x", "title": "x", "creator": "", "tries": 0, "status": "posting"}
posting._post(p)
ok("a post that is due waits for it", "still being added" in p["error"] and p["status"] != "posted", p)
take.pick_up(job)
ok("closing the app in the middle: it is done again at the next start", clip["take"]["state"] == "done", clip["take"])

# ---- naming the creator
c = take.credit(job, clip)
ok("nobody credited is noticed, with who it could be", not c["credited"] and "RedKart" in c["could"], c)
ok("a @name in the text counts", take.credit(job, dict(clip, description="Clip of @redkart"))["credited"] == "@redkart")
ok("the handle on the video counts", take.credit(job, dict(clip, tag=True))["on_video"])
ok("a game gets questions about a game", take.questions(job, dict(clip, layout="split")) != take.questions(job, clip))

# ---- the part of the picture shown above the clip
for w, h, face in ((1920, 1080, None), (1080, 1920, [.5, .3, .2]), (640, 480, [.95, .1, .1]), (1280, 720, [.1, .9, .05])):
    cw, ch, x, y = take.crop(w, h, face)
    ok(f"a {w}x{h} picture is cut inside its edges, in the right shape", 0 <= x and 0 <= y and x + cw <= w and y + ch <= h and abs(cw / ch - 1080 / take.TOP) < .02, (cw, ch, x, y))

# ---- taking it off, and deleting the clip
take.remove(job, clip)
ok("taken off: the clip is as it was", clip["file"] == "clip01.mp4" and "take" not in clip and "plain" not in clip and not list(C.glob("*-take*")) and not take.folder(job, "clip01").exists(), list(C.iterdir()))
put("open", "cam.webm")
account.delete_clip(job["id"], "clip01")
ok("deleting the clip deletes the take and both videos", not list(C.glob("clip01*.mp4")) and not take.folder(job, "clip01").exists(), list(C.iterdir()))
shutil.rmtree(tmp, ignore_errors=True)
print("take:", "all good" if not bad else f"{bad} failed")
sys.exit(1 if bad else 0)
