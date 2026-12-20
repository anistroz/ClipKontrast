"""Clip an exact moment: a strip of small pictures from along the video (From PeakCut upstream, MIT, adapted). The
pictures are cut from the site's own seek-bar sheets (storyboards); nothing of the video is downloaded. A site
without sheets, or sheets that can't be read, give no strip and the dialog works as before. No network: the site's
answer and its sheets are stood in for."""
import io, os, sys, tempfile
os.environ["CLIPKONTRAST_DATA"] = tempfile.mkdtemp(prefix="pc-strip-"); os.environ["DATABASE_URL"] = ""
os.environ["CLIPKONTRAST_ACCOUNTS"] = "0"           # the app on someone's own computer: no sign-in
sys.path.insert(0, ".")
from PIL import Image   # noqa: E402
from studio import config, db, media   # noqa: E402
db.init()
fails = []


def check(n, ok, x=""):
    print(("PASS " if ok else "FAIL ") + n + (f"  {x}" if x and not ok else "")); ok or fails.append(n)


# a 5 x 5 sheet of 160 x 90 pictures, each one a different grey, so which picture was cut out can be told
def sheet(k):
    im = Image.new("RGB", (800, 450))
    for c in range(25):
        x, y, v = c % 5 * 160, c // 5 * 90, k * 25 + c          # picture number along the whole video, as its grey
        im.paste((v, v, v), (x, y, x + 160, y + 90))
    buf = io.BytesIO(); im.save(buf, "JPEG", quality=95); return buf.getvalue()


SHEETS = {f"https://i.ytimg.com/sb/x/M{k}.jpg": sheet(k) for k in range(8)}      # 8 sheets x 25 = 200 pictures
answer = {"duration": 2000.0, "formats": [
    {"format_note": "storyboard", "width": 48, "height": 27, "rows": 10, "columns": 10, "fragments": [{"url": "https://x/s.jpg", "duration": 2000}]},
    {"format_note": "storyboard", "width": 160, "height": 90, "rows": 5, "columns": 5,
     "fragments": [{"url": u, "duration": 250.0} for u in SHEETS]},
    {"format_id": "18", "width": 640}]}
asked, fetched = [], []
media._extract = lambda url, process=True: (asked.append(process), answer)[1]


class Resp:
    def __init__(self, data): self.data = data
    def read(self, n=-1): return self.data[:n] if n and n > 0 else self.data
    def __enter__(self): return self
    def __exit__(self, *a): return False


import urllib.request   # noqa: E402
urllib.request.urlopen = lambda req, timeout=8: (fetched.append(req.full_url), Resp(SHEETS.get(req.full_url, b"")))[1]

out = media.preview_frames("https://www.youtube.com/watch?v=abcdefghijk")
check("the link's answer is read without picking a format (process=False)", asked == [False], asked)
check("its length comes back", out["duration"] == 2000.0)
check("14 small pictures come back, inline", len(out["frames"]) == 14 and all(f.startswith("data:image/jpeg;base64,") for f in out["frames"]), len(out["frames"]))
check("the clearest sheet (at least 120 wide) is used, never the tiny one", fetched and all("ytimg" in u for u in fetched), fetched[:2])
check("...each sheet fetched once", len(fetched) == len(set(fetched)))
import base64   # noqa: E402
def grey(f):
    return Image.open(io.BytesIO(base64.b64decode(f.split(",", 1)[1]))).convert("L").getpixel((80, 45))
g = [grey(f) for f in out["frames"]]
check("the pictures are cut out one by one, in the right size", Image.open(io.BytesIO(base64.b64decode(out["frames"][0].split(",", 1)[1]))).size == (160, 90))
want = [int((k + 0.5) * 2000 / 14 / 10) for k in range(14)]          # 10 s a picture: which picture each one should be
check("...from along the whole video, in order: the right picture each time", all(abs(a - b) <= 2 for a, b in zip(g, want)), (g, want))
fetched.clear()
check("asked again: from memory, nothing fetched", media.preview_frames("https://www.youtube.com/watch?v=abcdefghijk") == out and not fetched)

answer2 = {"duration": 600.0, "formats": [{"format_id": "hls-720", "width": 1280}]}
media._extract = lambda url, process=True: answer2
check("a site without sheets (Twitch, Kick): no pictures, the length still known", media.preview_frames("https://www.twitch.tv/videos/1") == {"duration": 600.0, "frames": []})
bad = dict(answer, formats=[dict(answer["formats"][1], fragments=[{"url": "http://insecure/x.jpg", "duration": 250.0}] * 8)])
media._extract = lambda url, process=True: bad
check("sheets that aren't https are never fetched", media.preview_frames("https://youtu.be/zzzzzzzzzzz")["frames"] == [] and not any("insecure" in u for u in fetched))
broken = dict(answer, formats=[dict(answer["formats"][1], fragments=[{"url": "https://i.ytimg.com/sb/missing.jpg", "duration": 250.0}] * 8)])
media._extract = lambda url, process=True: broken
check("sheets that can't be read: no strip, no error", media.preview_frames("https://youtu.be/yyyyyyyyyyy")["frames"] == [])

# ---- the address the page asks
from fastapi.testclient import TestClient   # noqa: E402
from studio import server   # noqa: E402
web = TestClient(server.app, base_url="http://127.0.0.1:8765")
media.preview_frames = lambda url: {"duration": 99.0, "frames": ["data:image/jpeg;base64,AAAA"]}
r = web.get("/api/preview/frames", params={"url": "https://www.youtube.com/watch?v=abcdefghijk"})
check("the strip for a link", r.status_code == 200 and r.json()["frames"] == ["data:image/jpeg;base64,AAAA"], (r.status_code, r.text[:200]))
check("only video sites", web.get("/api/preview/frames", params={"url": "http://169.254.169.254/latest"}).status_code == 400)
media.preview_frames = lambda url: (_ for _ in ()).throw(RuntimeError("site down"))
r = web.get("/api/preview/frames", params={"url": "https://www.youtube.com/watch?v=bbbbbbbbbbb"})
check("the site failing: an empty strip, never an error", r.status_code == 200 and r.json() == {"duration": 0, "frames": []})
config.EARN_ONLY = True
from types import SimpleNamespace   # noqa: E402
real_me, server._me = server._me, lambda r: SimpleNamespace(id="someone", is_admin=False)
check("an Earn-only website (clip-making off): not there", web.get("/api/preview/frames", params={"url": "https://www.youtube.com/watch?v=abcdefghijk"}).status_code == 404)
server._me = lambda r: SimpleNamespace(id="owner", is_admin=True)
media.preview_frames = lambda url: {"duration": 99.0, "frames": []}
check("...but its admin still can", web.get("/api/preview/frames", params={"url": "https://www.youtube.com/watch?v=abcdefghijk"}).status_code == 200)
server._me = real_me
config.EARN_ONLY = False

page = (config.ROOT / "web" / "index.html").read_text(encoding="utf-8")
check("the dialog has the strip, hidden until it has pictures", 'id="moStrip" hidden' in page and 'id="moStripNote" hidden' in page)
check("...asks for a link's pictures, reads a file's in the browser", "/api/preview/frames?url=" in page and "fileFrame(item.src, 0, (k + 0.5) * dur / 14)" in page)
check("...and outlines the part picked as the handles move", "stripMark(a, b);" in page)

print(f"\n{'ALL PASSED' if not fails else str(len(fails)) + ' FAILED: ' + ', '.join(fails)}")
sys.exit(1 if fails else 0)
