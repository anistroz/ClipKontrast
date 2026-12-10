"""A clip starts with its own first moment, not a frozen picture (from PeakCut upstream, 7c66dfd). After a seek, ffmpeg
hands over the first frame still carrying its timestamp from the file (a live recording's .ts pieces start far from
zero, and a keyframe can be seconds before the moment asked for); fps then filled the gap from zero by repeating that
frame: a still opening, more frames than the clip has seconds, and captions drifting off the speech. The picture and
the sound are both put at zero first."""
import json, subprocess, sys, tempfile
from pathlib import Path
sys.path.insert(0, ".")
from studio import render, config  # noqa: E402
fails = []


def check(n, ok, got=None):
    ok = bool(ok)
    print(("PASS " if ok else "FAIL ") + n + ("" if ok else f"   got {got!r}")); ok or fails.append(n)


D = Path(tempfile.mkdtemp(prefix="ck-first-"))
# a live-like piece: MPEG-TS whose clock starts at 100 s, a keyframe only every 4 s, a counter drawn on each frame
src = D / "live.ts"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=size=640x360:rate=30:d=30",
                "-f", "lavfi", "-i", "sine=f=300:d=30", "-shortest", "-c:v", "libx264", "-preset", "ultrafast", "-g", "120",
                "-keyint_min", "120", "-sc_threshold", "0", "-c:a", "aac", "-output_ts_offset", "100", "-f", "mpegts", str(src)],
               check=True)


def probe(f):
    p = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-show_entries",
                        "stream=codec_type,nb_read_frames,start_time,duration", "-of", "json", str(f)], capture_output=True, text=True)
    return {s["codec_type"]: s for s in json.loads(p.stdout)["streams"]}


for layout in ("blur", "crop"):
    out = render.render_clip(src, D / layout, "c", {"start": 9.5, "end": 12.5, "layout": layout, "captions": False, "hook": ""},
                             [], 640, 360)
    s = probe(D / layout / out["file"])
    frames = int(s["video"].get("nb_read_frames") or 0)
    want = round(3 * config.OUT_FPS)
    check(f"{layout}: a 3 s clip has 3 s of frames, no frozen opening", abs(frames - want) <= 3, (frames, want))
    check(f"{layout}: the sound starts with the picture", abs(float(s["audio"].get("start_time") or 9) - float(s["video"].get("start_time") or 0)) < 0.05,
          (s["audio"].get("start_time"), s["video"].get("start_time")))
    check(f"{layout}: the sound is as long as the picture", abs(float(s["audio"].get("duration") or 0) - frames / config.OUT_FPS) < 0.15,
          (s["audio"].get("duration"), frames / config.OUT_FPS))

check("every layout puts the first frame at zero before fixing the frame rate",
      all("[0:v]fps=" not in render._filter(l, 1000) for l in ("blur", "crop")) and "setpts=PTS-STARTPTS" in render._filter("crop", 1000),
      render._filter("crop", 1000)[:80])
check("the sound takes the same step", render.EVEN.startswith("asetpts=PTS-STARTPTS"), render.EVEN)
print(f"  {len(fails)} failed" if fails else "  ALL PASSED")
sys.exit(1 if fails else 0)
