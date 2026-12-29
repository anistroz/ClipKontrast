"""The Earn-only website: clip-making is off for everyone but admins. Starts its own server.
Usage: test_earn_only.py <project root>"""
import os, subprocess, sys, tempfile, time, urllib.request
import httpx
ROOT = sys.argv[1]
PORT = 8798
BASE = f"http://127.0.0.1:{PORT}"
ORIGIN = {"Origin": BASE}
fails = []


def check(name, got, want):
    ok = got == want if not callable(want) else want(got)
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"   got {got!r}"))
    if not ok:
        fails.append(name)


data = tempfile.mkdtemp(prefix="ck-earnonly-")
env = {**os.environ, "CLIPKONTRAST_DATA": data, "CLIPKONTRAST_PORT": str(PORT), "CLIPKONTRAST_PUBLIC_URL": BASE, "DATABASE_URL": "",
       "CLIPKONTRAST_ACCOUNTS": "1", "CLIPKONTRAST_EARN_ONLY": "1", "CLIPKONTRAST_VERIFY_EMAIL": "0", "CLIPKONTRAST_FETCH_MODEL": "0",
       "CLIPKONTRAST_UPDATE_CHECK": "0", "CLIPKONTRAST_AUTO_RELOAD": "0", "CLIPKONTRAST_DOWNLOAD_URL": "https://example.com/dl.zip"}
srv = subprocess.Popen([sys.executable, "-m", "studio.server"], cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    for _ in range(60):
        try:
            urllib.request.urlopen(BASE + "/healthz", timeout=2); break
        except Exception:
            time.sleep(1)
    c = httpx.Client(base_url=BASE, timeout=30)
    r = c.post("/api/auth/signup", json={"email": "u@example.com", "password": "test-pass-123"}, headers=ORIGIN)
    check("sign up works", r.status_code, 200)
    check("/app sends clippers to Earn", (c.get("/app").status_code, c.get("/app").headers.get("location")), (303, "/earn#me"))
    check("starting a video is refused", c.post("/api/jobs", json={"url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ"}, headers=ORIGIN).status_code, 403)
    check("uploading is refused", c.post("/api/upload/start", json={"name": "a.mp4", "size": 10}, headers=ORIGIN).status_code, 403)
    check("adding a creator is refused", c.post("/api/creators", json={"name": "x", "channel": "https://www.youtube.com/@x"}, headers=ORIGIN).status_code, 403)
    check("changing settings is refused", c.put("/api/settings", json={"discord_webhook": ""}, headers=ORIGIN).status_code, 403)
    check("test alerts are refused", c.post("/api/alerts/test", headers=ORIGIN).status_code, 403)
    check("marking notifications read still works", c.post("/api/notifications/read", json={}, headers=ORIGIN).status_code in (200, 204), True)
    check("Earn still works", c.put("/api/earn/profile", json={"upi": "ab@okaxis", "whatsapp": "9876543210", "x": "@a"}, headers=ORIGIN).status_code, 200)
    p = c.get("/api/public").json()
    check("public settings say Earn-only", (p["earn_only"], p["download_url"]), (True, "https://example.com/dl.zip"))
    hp, ep = c.get("/").text, c.get("/earn").text
    first = lambda t: t[:t.index('<section id="me"')].count("<h1")          # the signed-in greeting further down is built only for them
    check("the home page is the clipper network, nothing of the reel editor on its first screen",
          ("Clip streams for free." in hp, 'id="campaigns"' in hp, hp.index('id="campaigns"') < hp.index('id="how"'), first(hp), "Drop a raw video" in hp.split("<main>")[1].split("<script")[0], "reelv-wine.mp4" in hp), (True, True, True, 1, False, False))
    check("...with no leaderboard on it, or on /earn", ("eaderboard</" in hp, 'id="leaderboard"' in hp, 'id="leaderboard"' in ep), (False, False, False))
    check("...and /earn is the same page under its own address", ("Earn with ClipKontrast" in ep, first(ep), 'rel="canonical" href="/earn"' in ep, 'rel="canonical" href="/"' in hp), (True, 1, True, True))
    r1 = c.get("/")
    check("...kept by the browser until it changes", c.get("/", headers={"If-None-Match": r1.headers["etag"]}).status_code, 304)
    lp = c.get("/clip-maker").text
    named = sorted(set(__import__("re").findall(r"/brand/([\w\-]+\.(?:webp|jpg|mp4))", lp)))
    check("the clip maker's page opens on the video editor, with twelve reels playing, all twelve styles and the clip maker below",
          ("Drop a raw video." in lp, sum(p.startswith("reelv-") and p.endswith(".mp4") for p in named), sum(p.startswith("reel-") for p in named), 'id="clips"' in lp, lp.count("<h1")), (True, 12, 12, True, 1))
    pairs = [f"both-{s}.{e}" for s in __import__("re").findall(r'data-s="([a-z]+)"', lp) for e in ("mp4", "webp")]
    check("...and every picture and video it names is there", (len(pairs), [p for p in named + pairs if c.get("/brand/" + p).status_code != 200]), (12, []))
    check("the clip maker's page is at /clip-maker and carries the download link", "https://example.com/dl.zip" in c.get("/clip-maker").text, True)
    subprocess.run([sys.executable, "-m", "studio.admin", "grant", "u@example.com"], cwd=ROOT, env=env, capture_output=True)
    c2 = httpx.Client(base_url=BASE, timeout=30)
    c2.post("/api/auth/login", json={"email": "u@example.com", "password": "test-pass-123"}, headers=ORIGIN)
    check("admins can still open the clip studio", c2.get("/app").status_code, 200)
    # signing in lands on the earnings page here, admins included: the clip studio is the download
    check("a signed-in person opening the sign-in page goes to their earnings, not the clip studio",
          (c.get("/login").headers.get("location"), c2.get("/login").headers.get("location")), ("/earn#me", "/earn#me"))
finally:
    srv.terminate()
print("ALL PASSED" if not fails else f"{len(fails)} FAILED")
sys.exit(1 if fails else 0)
