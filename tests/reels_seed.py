"""Seeds a data folder with two reels for tests/reels_ui.cjs: one waiting for a style, one finished. No engine is needed: the
pictures and the video are stand-ins. Prints the two ids.

    python tests/reels_seed.py     (CLIPKONTRAST_DATA set to the folder; accounts off)"""
import json
import subprocess
import sys
import time

sys.path.insert(0, ".")
from studio import auth, ctx, db, reelplan, reels  # noqa: E402

db.init()
ctx.set_uid(auth.local_user().id)
said = "Over the last 12 months I've purchased more than 12,000 products from eBay. And the best part is I've done it all from home."
words = [{"w": w, "s": round(.1 + i * .32, 2), "e": round(.38 + i * .32, 2)} for i, w in enumerate(said.split())]
frames = int(words[-1]["e"] * 30) + 12
edit = reelplan.make_edit(reelplan.rule_beats(words, []), words, [], frames)
ids = []
for k, status in enumerate(("looks", "ready")):
    rid = f"r{k + 1:016x}"
    d = reels.root(ctx.uid()) / rid
    (d / "shots").mkdir(parents=True)
    (d / "words.json").write_text(json.dumps(words), encoding="utf-8")
    (d / "info.json").write_text(json.dumps({"cuts": [], "n": frames, "box": []}), encoding="utf-8")
    pic = lambda f, c: subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c={c}:s=270x480", "-frames:v", "1", str(f)], check=True)
    for s, c in zip(reelplan.STYLES, ("purple", "white", "black", "tan", "teal", "maroon", "red", "beige", "gray", "brown", "gold", "navy")):
        pic(d / f"look_{s}.jpg", c)
    keys = [reelplan.shot_key(reelplan.compile_plan(edit, words, "billboard"), i) for i in range(len(edit["shots"]))]
    for x in keys if status == "ready" else []:
        pic(d / "shots" / f"{x}.jpg", "olive")
    (d / "matte.mp4").write_bytes(b"x")
    if status == "ready":
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=270x480:r=30:d=3", "-f", "lavfi", "-i", "sine=d=3", "-shortest", "-c:v", "libx264", "-preset", "ultrafast",
                        "-pix_fmt", "yuv420p", "-c:a", "aac", str(d / "reel1.mp4")], check=True)
    r = {"id": rid, "user": ctx.uid(), "created": time.time() + k, "title": ("Waiting take", "Finished reel")[k], "status": status, "stage": "", "progress": 100, "error": None,
         "style": "billboard" if status == "ready" else None, "looks": list(reelplan.STYLES), "v": k, "lang": "en", "frames": frames, "seconds": round(frames / 30, 1), "hero": 30, "by": "rules",
         "edit": edit, "keys": keys if status == "ready" else []}
    (d / "reel.json").write_text(json.dumps(r), encoding="utf-8")
    ids.append(rid)
print(*ids)
