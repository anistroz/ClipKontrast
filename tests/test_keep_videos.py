"""Full videos deleted after a set time (Settings, Storage; From PeakCut upstream, MIT, adapted): off unless the owner
picks a time; then, that long after a video's clips were last made, its full file is deleted and each clip keeps its
own part of the video, found exactly, so it can still be re-trimmed and made again. A video being made, a live
recording, one with no finished clips, one whose clips are being made, or an uploaded file with found moments still
to pick is left alone; if any clip's part can't be made, the whole video is. Real ffmpeg on a made-up video; no AI."""
import json, os, shutil, subprocess, sys, tempfile, time
from pathlib import Path
os.environ["CLIPKONTRAST_DATA"] = tempfile.mkdtemp(prefix="pc-keep-"); os.environ["DATABASE_URL"] = ""
os.environ["CLIPKONTRAST_ACCOUNTS"] = "0"
sys.path.insert(0, ".")
import numpy as np   # noqa: E402
from studio import config, db, jobs, media, render   # noqa: E402
db.init()
fails = []


def check(n, ok, x=""):
    print(("PASS " if ok else "FAIL ") + n + (f"  {x}" if x and not ok else "")); ok or fails.append(n)


# one made-up 60 s video: a moving picture, noise for sound (so where a piece starts can be told by its sound), and a
# keyframe every 2 seconds (so a cut without re-encoding lands on one, a little before the asked time)
MASTER = Path(tempfile.mkdtemp(prefix="pc-keep-src-")) / "master.mp4"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=640x360:r=30:d=60", "-f", "lavfi", "-i",
                "anoisesrc=d=60:c=pink:r=48000:a=0.3", "-shortest", "-c:v", "libx264", "-preset", "ultrafast", "-g", "60",
                "-keyint_min", "60", "-sc_threshold", "0", "-c:a", "aac", str(MASTER)], check=True, timeout=300)


def video(jid, clips, src_type="file", **extra):
    d = Path(tempfile.mkdtemp(prefix=f"pc-keep-{jid}-"))
    (d / "clips").mkdir(parents=True, exist_ok=True)
    src = d / "source.mp4"
    shutil.copyfile(MASTER, src)
    for c in clips:
        (d / "clips" / f"{c['id']}.mp4").write_bytes(b"made clip")
    j = {"id": jid, "user": "local", "kind": "job", "creator": "", "dir": str(d), "created": time.time() - 10 * 86400,
         "source": {"type": src_type, "name": "v", **({"path": str(src)} if src_type == "file" else {"url": "https://youtu.be/abcdefghijk"})},
         "source_path": str(src), "status": "done", "took": 60, "done_at": time.time() - 8 * 86400, "duration": 60.0,
         "width": 640, "height": 360, "options": {}, "clips": clips, **extra}
    jobs._jobs[jid] = j
    return j


saved = []
jobs.save = lambda j: saved.append(j["id"])
clip = lambda cid, a, b, **k: {"id": cid, "start": a, "end": b, "status": "done", "file": f"{cid}.mp4", **k}

# ---- the setting
check("off unless the owner picks a time", jobs.keep_days() == 0)
check("the choices: never, 1, 3, 7 or 30 days", jobs.KEEP_CHOICES == (0, 1, 3, 7, 30))
check("7 days is kept", jobs.set_keep_days(7) == 7 and jobs.keep_days() == 7)
try:
    jobs.set_keep_days(2); check("any other number is refused", False)
except ValueError:
    check("any other number is refused", jobs.keep_days() == 7)

# ---- when
j1 = video("k1", [clip("clip01", 21.3, 31.3), clip("clip02", 40.0, 46.0), {"id": "clip03", "start": 50, "end": 55, "status": "error"}])
g = jobs.gone_at(j1)
check("a finished video: deleted 7 days after it was done", g and abs(g - (j1["done_at"] + 7 * 86400)) < 1)
j1["clips"][1]["touched_at"] = time.time() - 86400
check("...counted from when a clip was last made (made again yesterday: 6 days to go)", abs(jobs.gone_at(j1) - (time.time() + 6 * 86400)) < 5)
j1["clips"][1].pop("touched_at")
check("off: never", jobs.gone_at(j1, days=0) is None)
for name, change in (("a live recording", {"kind": "live"}), ("a video being made", {"status": "running"}),
                     ("a video that was stopped", {"stop": True})):
    check(f"{name}: never", jobs.gone_at({**j1, **change}) is None)
check("a video with no finished clips: never", jobs.gone_at({**j1, "clips": [{"id": "c", "start": 1, "end": 5, "status": "error"}]}) is None)
check("an uploaded file with found moments still to pick: never", jobs.gone_at({**j1, "moments": [{"id": "m1", "start": 1, "end": 9}]}) is None)
check("...a link's can be fetched again, so it isn't held back", jobs.gone_at({**j1, "source": {"type": "url", "url": "https://x"},
                                                                               "moments": [{"id": "m1"}]}) is not None)

# ---- the time is up: the full file goes, each clip keeps its part, found exactly
whole = media.load_audio((lambda w: (media.extract_audio(MASTER, w), w)[1])(Path(tempfile.mkdtemp()) / "m.wav"))
jobs.expire_videos(now=time.time() - 86400 * 7)         # not yet: nothing happens
check("before its time, nothing is deleted", (Path(j1["dir"]) / "source.mp4").is_file() and not j1["clips"][0].get("src"))
n = jobs.expire_videos()
d1 = Path(j1["dir"])
check("time up: one video tidied", n == 1)
check("...its full file is gone", not (d1 / "source.mp4").exists() and not j1.get("source_path") and "path" not in j1["source"])
check("...it says so", j1.get("slimmed_at") and "k1" in saved)
c1, c2, c3 = j1["clips"]
check("...every finished clip has its own part of the video", all(Path(c.get("src", "")).is_file() for c in (c1, c2)))
check("...the clip that had failed is left as it was", "src" not in c3)
check("...the clips themselves are untouched", (d1 / "clips" / "clip01.mp4").read_bytes() == b"made clip")
check("...each part starts on the keyframe before the asked time (12 s for 21.3 - 8)", abs(c1["src_offset"] - 12.0) < 0.06, c1["src_offset"])
check("...and holds the clip with room either side", c1["src_offset"] <= c1["start"] - 8 + 0.01 and c1["src_end"] >= c1["end"] + 7.5, (c1["src_offset"], c1["src_end"]))
check("...the second one too (32 s)", abs(c2["src_offset"] - 32.0) < 0.06 and c2["src_end"] >= c2["end"] + 7.5, (c2["src_offset"], c2["src_end"]))
part = media.load_audio((lambda w: (media.extract_audio(Path(c1["src"]), w), w)[1])(Path(tempfile.mkdtemp()) / "p.wav"))
k = int((c1["start"] - c1["src_offset"]) * 16000)
true = media.find_offset(whole, part[k:k + 5 * 16000], c1["start"], search=3)    # where that sound really is in the full video
check("...the clip's own moment is where the part says it is (within 50 ms)", abs(true - c1["start"]) < 0.05, (true, c1["start"]))
src, meta = jobs._clip_source(j1, c1)
check("making the clip again uses its part", str(src) == c1["src"] and meta["width"] == 640)
off = c1["src_offset"]
out = render.render_clip(src, d1 / "clips", "again", dict(c1, start=c1["start"] - off, end=c1["end"] - off, captions=False), [], 640, 360)
st = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", str(d1 / "clips" / out["file"])],
                               capture_output=True, text=True).stdout)
check("...and it is made, as long as before", abs(float(st["format"]["duration"]) - 10.0) < 0.3, st)
check("done once: nothing more to delete", jobs.gone_at(j1) is None and jobs.expire_videos() == 0)

# ---- left alone
j2 = video("k2", [clip("clip01", 10, 20)])
jobs._making["k2"] = 1
check("a video being made right now: left alone", jobs.expire_videos() == 0 and (Path(j2["dir"]) / "source.mp4").is_file())
jobs._making.pop("k2")
jobs._active_clips.add(("k2", "clip01"))
check("a clip being made right now: left alone", jobs.expire_videos() == 0 and (Path(j2["dir"]) / "source.mp4").is_file())
jobs._active_clips.discard(("k2", "clip01"))
j3 = video("k3", [clip("clip01", 10, 20), clip("clip02", 57, 75)])          # the second one runs past the end
jobs._jobs.pop("k2")
got = jobs.expire_videos()
d3 = Path(j3["dir"])
check("a clip whose part can't be made: the whole video is left alone", got == 0 and (d3 / "source.mp4").is_file() and j3.get("source_path"))
check("...no half-made parts are left behind, no clip changed", not list((d3 / "clips").glob("*.src*")) and not any(c.get("src") for c in j3["clips"]))
jobs._jobs.pop("k3")
j4 = video("k4", [clip("clip01", 10, 20, src="/elsewhere/piece.mp4", src_offset=2.0, src_end=28.0)], src_type="url")
check("a long video's clips already have their parts: only the full file goes",
      jobs.expire_videos() == 1 and j4["clips"][0]["src"] == "/elsewhere/piece.mp4" and not (Path(j4["dir"]) / "source.mp4").exists())

# ---- the Storage page
from fastapi.testclient import TestClient   # noqa: E402
from studio import server   # noqa: E402
web = TestClient(server.app, base_url="http://127.0.0.1:8765")
r = web.get("/api/storage")
check("Storage says the time chosen and the choices", r.status_code == 200 and r.json()["keep_days"] == 7 and r.json()["keep_choices"] == [0, 1, 3, 7, 30], (r.status_code, r.text[:200]))
r = web.put("/api/storage/keep", json={"days": 30})
check("the owner picks another time", r.status_code == 200 and r.json()["keep_days"] == 30 and jobs.keep_days() == 30)
check("...only one of the choices", web.put("/api/storage/keep", json={"days": 5}).status_code == 400 and jobs.keep_days() == 30)
check("...or back to never", web.put("/api/storage/keep", json={"days": 0}).status_code == 200 and jobs.keep_days() == 0)

page = (config.ROOT / "web" / "index.html").read_text(encoding="utf-8")
check("Settings, Storage: the choice, saying clips are never deleted", 'id="keep_days"' in page and "Your clips are never deleted</b>" in page)
check("...saved when changed", '"/api/storage/keep", {days}, "PUT"' in page)
check("a tidied video says so in the list", "full video deleted to save space, clips kept" in page)

print(f"\n{'ALL PASSED' if not fails else str(len(fails)) + ' FAILED: ' + ', '.join(fails)}")
sys.exit(1 if fails else 0)
