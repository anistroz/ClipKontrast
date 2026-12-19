"""Podcast split screen (From PeakCut upstream, MIT, adapted): camera cuts, who is on screen in each shot, the part
of the frame shown for each person, captions that move with the layout, the plan following silence cuts, and the
ffmpeg graph (run for real, keeping every frame so sound stays in step), also inside a whole clip with cuts."""
import json, os, re, subprocess, sys, tempfile
os.environ["CLIPKONTRAST_DATA"] = tempfile.mkdtemp(prefix="pc-split-"); os.environ["DATABASE_URL"] = ""
sys.path.insert(0, ".")
from pathlib import Path   # noqa: E402
import numpy as np   # noqa: E402
from studio import plans, render, split   # noqa: E402
fails = []


def check(n, ok, x=""):
    print(("PASS " if ok else "FAIL ") + n + (f"  {x}" if x and not ok else "")); ok or fails.append(n)


# ---- cuts: a big jump stands out; steady movement doesn't
diffs = [0.0] + [2.0] * 29 + [40.0] + [2.0] * 29 + [25.0] + [2.0] * 29
check("camera cuts are found where the picture jumps", split.cuts(diffs) == [30, 60], split.cuts(diffs))
check("a lot of movement is not a cut", split.cuts([0.0] + [18.0, 20.0, 19.0, 17.0] * 20) == [])

# ---- who is on screen (faces in the 480 x 270 frames looks are made of)
rng = np.random.default_rng(1)


def face(cx, w=44):
    return (cx, 100.0, float(w), float(w) * 1.3)


def looks(a, b, faces):
    out = []
    for n in range(a, b, split.EVERY):
        f = faces(n)
        out.append((n, f, [rng.integers(0, 255, (24, 24)).astype(np.uint8) for _ in f]))
    return out


two, one, none = lambda n: [face(130), face(350)], lambda n: [face(240, 70)], lambda n: []
L = looks(0, 120, two) + looks(120, 210, one) + looks(210, 285, none) + looks(285, 390, two)
d = [0.0] * 390
for c in (120, 210, 285):
    d[c] = 50.0
p = split.build(d, L, 1920, 1080, 480, 30)
got = [(s["a"], s["b"], s["mode"]) for s in p["segments"]]
check("two people split, one is full screen, nobody is the whole frame, shot by shot",
      got == [(0, 120, "split"), (120, 210, "full"), (210, 285, "fit"), (285, 390, "split")], got)
check("the stretches cover every frame", p["segments"][0]["a"] == 0 and p["segments"][-1]["b"] == 390 and p["frames"] == 390)

p = split.build([0.0] * 300, looks(0, 300, lambda n: [face(130), face(350)] if n % 20 < 10 or n < 60 else [face(130)]), 1920, 1080, 480, 30)
check("a person turning away for a moment is not gone: no flicking between layouts", [s["mode"] for s in p["segments"]] == ["split"])
p = split.build([0.0] * 300, looks(0, 300, lambda n: [face(130), face(350)] if n < 150 else [face(130)]), 1920, 1080, 480, 30)
check("someone leaving for good, with no cut, changes the layout", [s["mode"] for s in p["segments"]] == ["split", "full"]
      and 135 <= p["segments"][1]["a"] <= 175)
p = split.build([0.0] * 150, looks(0, 150, lambda n: [face(240, 70), face(440, 20)]), 1920, 1080, 480, 30)
check("a small face in the background is not a speaker", [s["mode"] for s in p["segments"]] == ["full"])
p = split.build([0.0] * 150, looks(0, 150, lambda n: [face(80), face(240), face(400)]), 1920, 1080, 480, 30)
check("three people: the whole frame, nobody cut off", [s["mode"] for s in p["segments"]] == ["fit"])
p = split.build([0.0] * 150, looks(0, 150, lambda n: [face(150, 20), face(330, 21)]), 1920, 1080, 480, 30)
check("a wide shot with far-off faces keeps the whole frame", [s["mode"] for s in p["segments"]] == ["fit"])
still = np.full((24, 24), 90, np.uint8)
poster = [(n, [face(130), face(350)], [rng.integers(0, 255, (24, 24)).astype(np.uint8), still]) for n in range(0, 150, 5)]
p = split.build([0.0] * 150, poster, 1920, 1080, 480, 30)
check("a face on a poster (never moving) is not a person", [s["mode"] for s in p["segments"]] == ["full"])

d2 = [0.0] * 3000
many = []
for i, a_ in enumerate(range(0, 3000, 15)):
    d2[a_] = 50.0 if a_ else 0.0
    many += looks(a_, a_ + 15, two if i % 2 else one)
p = split.build(d2, many, 1920, 1080, 480, 30)
check("a montage is kept to 60 stretches, still covering every frame", len(p["segments"]) <= split.MAX_SEGMENTS
      and p["segments"][0]["a"] == 0 and p["segments"][-1]["b"] == 3000
      and all(x["b"] == y["a"] for x, y in zip(p["segments"], p["segments"][1:])))

# ---- the parts of the frame shown
a, b = (500.0, 400.0, 170.0, 220.0), (1400.0, 400.0, 170.0, 220.0)
mode, (top, low) = split.layout_of([a, b], 1920, 1080)
inside = lambda box, f: box["x"] < f[0] < box["x"] + box["w"] and box["y"] < f[1] < box["y"] + box["h"]   # noqa: E731
check("each half holds its own person: the left one on top", mode == "split" and inside(top, a) and inside(low, b))
check("...and not the other one's face", top["x"] + top["w"] < b[0] - b[2] / 2 and low["x"] > a[0] + a[2] / 2, (top, low))
for f, o in (((90.0, 80.0, 100.0, 130.0), (1850.0, 1000.0, 100.0, 130.0)), (a, (760.0, 400.0, 170.0, 220.0))):
    box = split.half_box(f, o, 1920, 1080)
    check("a half stays inside the video, in the half's shape", box["x"] >= 0 and box["y"] >= 0 and box["x"] + box["w"] <= 1920
          and box["y"] + box["h"] <= 1080 and abs(box["w"] / box["h"] - 1080 / 960) < 0.02, box)
box = split.full_box((1900.0, 400.0, 170.0, 220.0), 1920, 1080)
check("one person full screen: 9:16, centred on them, never past the edge", box["x"] + box["w"] <= 1920 and abs(box["w"] / box["h"] - 9 / 16) < 0.01, box)

# ---- offered everywhere, free like every layout
check("offered as a layout, free", "podcast" in render.LAYOUTS and "podcast" in plans.FREE_LAYOUTS)
check("not a facecam layout (it finds the people itself)", "podcast" not in render.FACECAM_LAYOUTS)

# ---- captions go with the layout
base = split.build(d, L, 1920, 1080, 480, 30)
places = split.cap_places(base)
words = [{"w": f"w{i}", "s": 0.1 + i * 0.4, "e": 0.4 + i * 0.4} for i in range(32)]
render.install_fonts()


def secs(t):
    h, m, s = t.split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def cap_rows(ass):
    for line in ass.splitlines():
        m = re.match(r"Dialogue: \d+,([\d:.]+),([\d:.]+),Cap,.*?\\pos\((-?\d+),(-?\d+)\)", line)
        if m and "\\p1" not in line:
            yield secs(m[1]), secs(m[2]), int(m[4])


ass = render.build_ass(words, 0.0, 13.0, "", "bounce", [], 200, 960, places=places)
bad = [(at, y) for at, _e, y in cap_rows(ass) if abs(y - next(h for a_, b_, h in places if at < b_ - 0.001)) > 60]
check("each caption sits where its moment's layout puts it", not bad, bad[:4])
check("...on the line between the halves in the split, lower in full screen", {h for _, _, h in places} >= {960, 1450})
over = [(s0, e0) for s0, e0, _y in cap_rows(ass) if any(s0 < b_ - 0.001 < e0 - 0.02 and h0 != h1
        for (a_, b_, h0), (_a2, _b2, h1) in zip(places, places[1:]))]
check("...and none is still on screen after its layout changed", not over, over[:3])
plain = render.build_ass(words, 0.0, 13.0, "", "bounce", [], 200, 960)
check("without a layout that changes, captions are as before", plain == render.build_ass(words, 0.0, 13.0, "", "bounce", [], 200, 960, places=None))

# ---- the plan follows silence cuts
keep = [(0.0, 3.0), (5.0, 13.0)]                    # 2 s cut out of the split's first stretch (frames 90..150)
cut = split.after_cuts(base, keep)
check("after cuts: as long as what's kept", cut["frames"] == 330 and cut["segments"][-1]["b"] == 330, cut["frames"])
check("...each stretch moved back by what was cut before it", [(s["a"], s["b"], s["mode"]) for s in cut["segments"]] ==
      [(0, 90, "split"), (90, 150, "full"), (150, 225, "fit"), (225, 330, "split")], [(s["a"], s["b"]) for s in cut["segments"]])
check("...no gaps between stretches", all(x["b"] == y["a"] for x, y in zip(cut["segments"], cut["segments"][1:])))
check("a stretch cut out entirely goes", [s["mode"] for s in split.after_cuts(base, [(0.0, 4.0), (7.0, 13.0)])["segments"]] == ["split", "fit", "split"])
check("no cuts: the plan as it was", split.after_cuts(base, []) is base)
check("the original plan is not changed", base["frames"] == 390 and base["segments"][0]["b"] == 120)

# ---- the graph itself, run by ffmpeg: every frame comes out, once, 1080x1920
plan = split.build(d, L, 640, 360, 480, 30)
out = subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=640x360:r=30:d=13", "-filter_complex",
                      split.graph(plan).rstrip(";"), "-map", "[v0]", "-f", "framecrc", "-"], capture_output=True, text=True, timeout=600)
frames = [x for x in out.stdout.splitlines() if x and not x.startswith("#")]
check("ffmpeg accepts the graph", out.returncode == 0, out.stderr[-600:])
check("every frame comes out once, so the sound stays in step", len(frames) == 390, len(frames))
check("...at 1080x1920", "#dimensions 0: 1080x1920" in out.stdout)
check("its labels never meet the silence cuts' labels", not re.search(r"\[(a|s|v|w)\d+\]", split.graph(plan).replace("[v0]", "")))
one_seg = {"fps": 30, "frames": 60, "w": 640, "h": 360, "segments": [{"a": 0, "b": 60, "mode": "full", "boxes": [split.full_box((320, 180, 60, 80), 640, 360)]}]}
out = subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=640x360:r=30:d=2", "-filter_complex",
                      split.graph(one_seg).rstrip(";"), "-map", "[v0]", "-f", "framecrc", "-"], capture_output=True, text=True, timeout=600)
check("a clip that never changes layout works too", out.returncode == 0 and len([x for x in out.stdout.splitlines() if x and not x.startswith("#")]) == 60)
check("a vertical video has nothing to split", split.plan("missing.mp4", 0, 5, 720, 1280) is None)

# ---- whole clips, made for real: with and without cuts, and when no plan can be made
work = Path(tempfile.mkdtemp(prefix="pc-split-r-"))
src = work / "pod.mp4"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=640x360:r=30:d=13", "-f", "lavfi", "-i",
                "sine=f=300:d=13", "-shortest", "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac", str(src)], check=True, timeout=300)
real_plan = split.plan
split.plan = lambda *a, **k: split.build(d, L, 640, 360, 480, 30)


def probe(f):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height,duration", "-of", "json", str(f)],
                       capture_output=True, text=True)
    return {s["codec_type"]: s for s in json.loads(r.stdout)["streams"]}


clip = {"start": 0.0, "end": 13.0, "layout": "podcast", "hook": "Two people talking", "style": "bounce"}
got = render.render_clip(src, work / "out", "c1", clip, words, 640, 360)
st = probe(work / "out" / "c1.mp4")
check("a whole podcast clip is made, 1080x1920, with its sound", got["layout"] == "podcast" and st["video"]["width"] == 1080
      and st["video"]["height"] == 1920 and "audio" in st, (got, st))
check("...as long as the clip", abs(float(st["video"]["duration"]) - 13.0) < 0.2, st["video"]["duration"])
clip2 = dict(clip, edit={"cuts": [[3.0, 5.0]]})
got = render.render_clip(src, work / "out", "c2", clip2, words, 640, 360)
st = probe(work / "out" / "c2.mp4")
check("with a part cut out: made, 2 s shorter, picture and sound together", got["layout"] == "podcast" and abs(float(st["video"]["duration"]) - 11.0) < 0.2
      and abs(float(st["audio"]["duration"]) - 11.0) < 0.3 and "fx_note" not in got, (got, st))
split.plan = lambda *a, **k: None
got = render.render_clip(src, work / "out", "c3", clip, words, 640, 360)
check("no plan (no face finder): the whole picture over a blurred fill", got["layout"] == "blur")
split.plan = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("broken"))
got = render.render_clip(src, work / "out", "c4", clip, words, 640, 360)
check("the face finder failing never stops the clip", got["layout"] == "blur")
split.plan = real_plan

# ---- plan() on a real video: frames read, cuts measured, faces asked for (the finder stood in for: no model here)
ff = split.facefinder
real_ready, real_detect = ff.ready, ff.detect
asked = []
ff.ready = lambda: True
def fake_detect(img):
    asked.append(img.shape)
    h, w = img.shape[:2]
    return [(0.9, w * 0.27, h * 0.37, w * 0.092, w * 0.12), (0.9, w * 0.73, h * 0.37, w * 0.092, w * 0.12)]
ff.detect = fake_detect
pl = split.plan(src, 0.0, 4.0, 640, 360)
check("plan() reads the clip's frames, small, in colour", asked and asked[0] == (270, 480, 3), asked[:1])
check("...looks every 5th frame", 20 <= len(asked) <= 30, len(asked))
check("...and two people seen make a split covering every frame", pl and [s_["mode"] for s_ in pl["segments"]] == ["split"]
      and pl["segments"][-1]["b"] == pl["frames"] and 118 <= pl["frames"] <= 122, pl and (pl["frames"], pl["segments"]))
ff.ready = lambda: False
check("no face finder: no plan", split.plan(src, 0.0, 4.0, 640, 360) is None)
ff.ready, ff.detect = real_ready, real_detect

print(f"\n{len(fails)} FAILED: {fails}" if fails else "\nALL PASSED")
sys.exit(1 if fails else 0)
