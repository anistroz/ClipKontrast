"""A clip opened in ClipKontrast Studio, end to end: a throwaway copy of ClipKontrast with a finished video and a made
clip (tests/editor_seed.py); the clip's Studio bundle (its picture without captions or big text, its words, big text
and loud moments, in its own seconds), then the real Studio (web/studio, built from editor/) opening it in a browser
(tests/studio_clip_ui.cjs). The browser half is skipped when Studio isn't built.
Usage: test_studio_clip.py <project root>"""
import json, os, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path
import httpx
ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
PORT = 8855
BASE = f"http://127.0.0.1:{PORT}"
fails = []


def check(name, ok, got=None):
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"   got {str(got)[:300]!r}"))
    ok or fails.append(name)


data = tempfile.mkdtemp(prefix="ck-studio-clip-")
src = Path(data) / "source.mp4"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=1280x720:r=30:d=40", "-f", "lavfi", "-i",
                "aevalsrc='0.08*sin(2*PI*220*t)*(1+9*gt(mod(t\\,7)\\,5.6))':d=40:s=44100", "-shortest", "-c:v", "libx264",
                "-preset", "ultrafast", "-c:a", "aac", str(src)], check=True)
env = {**os.environ, "CLIPKONTRAST_DATA": data, "DATABASE_URL": "", "CLIPKONTRAST_ACCOUNTS": "0", "CLIPKONTRAST_FETCH_MODEL": "0",
       "CLIPKONTRAST_WHISPER": "0", "CLIPKONTRAST_UPDATE_CHECK": "0", "CLIPKONTRAST_AUTO_RELOAD": "0", "CLIPKONTRAST_OPEN_BROWSER": "0"}
seeded = subprocess.run([sys.executable, "tests/editor_seed.py", str(src)], cwd=ROOT, check=True, env=env, capture_output=True, text=True)
jid, cid = seeded.stdout.split()[:2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from as_pro import DEAD_SITE, pro_app  # noqa: E402  (Studio is Pro: the app is signed in to Pro)
srv = subprocess.Popen(pro_app(data), cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                       env={**env, "CLIPKONTRAST_PORT": str(PORT), "CLIPKONTRAST_EARN_URL": DEAD_SITE})
code = 1
try:
    for _ in range(60):
        try:
            urllib.request.urlopen(BASE + "/healthz", timeout=2); break
        except Exception:
            time.sleep(1)
    t0 = time.time()
    r = httpx.get(f"{BASE}/api/jobs/{jid}/clips/{cid}/studio", timeout=300)
    first = time.time() - t0
    check("the clip's Studio bundle is made", r.status_code == 200, r.text[:300])
    b = r.json()
    check("...a 9:16 picture of the clip's length", (b["width"], b["height"], round(b["duration"])) == (1080, 1920, 22), b)
    check("...its words in the clip's own seconds (the first word 0.2 s in)", b["words"] and abs(b["words"][0]["s"] - 0.2) < 0.05 and b["words"][0]["w"] == "okay", b["words"][:2])
    check("...no word past the clip's end", all(0 <= w["s"] <= w["e"] <= b["duration"] for w in b["words"]), b["words"][-2:])
    check("...the big text, and where the clip had it", b["hook"] == "HE OPENED THE JONATHAN BOX" and 0 < b["hook_y"] < 1, (b["hook"], b["hook_y"]))
    check("...its loud moments as Hype markers", b["markers"] and all(m["label"] == "Hype" and 0 < m["t"] < b["duration"] for m in b["markers"]), b["markers"])
    v = httpx.get(BASE + b["video"], timeout=60)
    check("the picture is served as a video", v.status_code == 200 and v.headers["content-type"] == "video/mp4" and len(v.content) > 50000, (v.status_code, len(v.content)))
    out = Path(data) / "probe.mp4"; out.write_bytes(v.content)
    pr = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=width,height,codec_type:format=duration", "-of", "json", str(out)],
                                   capture_output=True, text=True).stdout)
    vs = [s for s in pr["streams"] if s["codec_type"] == "video"][0]
    check("...1080 x 1920, with sound, the clip's length", (vs["width"], vs["height"]) == (1080, 1920) and any(s["codec_type"] == "audio" for s in pr["streams"])
          and abs(float(pr["format"]["duration"]) - 22) < 0.6, pr)
    t1 = time.time()
    httpx.get(f"{BASE}/api/jobs/{jid}/clips/{cid}/studio", timeout=300)
    check("opened again, it isn't made again", time.time() - t1 < max(2.0, first / 3), (first, time.time() - t1))
    check("a clip that doesn't exist is a 404", httpx.get(f"{BASE}/api/jobs/{jid}/clips/nope/studio").status_code == 404)
    check("only the clip's own picture can be fetched", httpx.get(f"{BASE}/api/jobs/{jid}/clips/..%2f..%2fsecret/studio.mp4").status_code == 404)
    if (ROOT / "web" / "studio" / "index.html").is_file():
        shots = os.environ.get("CK_SHOTS") or tempfile.mkdtemp(prefix="ck-studio-clip-shots-")
        ui = subprocess.run(["node", "tests/studio_clip_ui.cjs", BASE, shots, jid, cid], cwd=ROOT, timeout=300)
        print(f"  screenshots: {shots}")
        if ui.returncode:
            fails.append("the browser half")
    else:
        print("SKIP the browser half: Studio isn't built (pnpm build in editor/)")
    code = 1 if fails else 0
finally:
    srv.terminate()
    try:
        srv.wait(10)
    except subprocess.TimeoutExpired:
        srv.kill()
sys.exit(code)
