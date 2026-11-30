"""A campaign update (news like "extended by 5 days") and its payout date: set by the admin, shown on the website's
campaign card, the campaign and its clippers' dashboard, and in the app on the campaign with a notification once.
Starts two servers: a website (Earn only) and an app that reads it.
Usage: test_campaign_update.py <project root>"""
import os, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path
import httpx
ROOT = sys.argv[1] if len(sys.argv) > 1 else "."
SITE_PORT, APP_PORT = 8821, 8822
SITE, APP = f"http://127.0.0.1:{SITE_PORT}", f"http://127.0.0.1:{APP_PORT}"
SHOTS = Path(os.environ.get("CK_SHOTS") or tempfile.mkdtemp(prefix="ck-upd-shots-"))
fails = []


def check(name, ok, got=None):
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"   got {str(got)[:300]!r}"))
    ok or fails.append(name)


def wait(base):
    for _ in range(60):
        try:
            urllib.request.urlopen(base + "/healthz", timeout=2); return
        except Exception:
            time.sleep(1)


site_data, app_data = tempfile.mkdtemp(prefix="ck-upd-site-"), tempfile.mkdtemp(prefix="ck-upd-app-")
common = {"DATABASE_URL": "", "CLIPKONTRAST_FETCH_MODEL": "0", "CLIPKONTRAST_UPDATE_CHECK": "0", "CLIPKONTRAST_AUTO_RELOAD": "0",
          "CLIPKONTRAST_WHISPER": "0"}
seed = ("import sys, time; sys.path.insert(0, '.')\n"
        "from studio import db, earn\n"
        "db.init()\n"
        "earn.save_campaign({'title': 'GTA 6 Launch × Mizo Plays', 'creator_name': 'Mizo Plays', 'platforms': ['youtube'], 'budget': 110000,"
        " 'rate_per_1k': 30, 'status': 'live', 'ends_at': time.time() + 2 * 86400, 'sources': 'Day 1 | https://www.youtube.com/watch?v=AAAAAAAAAAA'})\n")
subprocess.run([sys.executable, "-c", seed], cwd=ROOT, check=True, env={**os.environ, **common, "CLIPKONTRAST_DATA": site_data, "CLIPKONTRAST_ACCOUNTS": "1"})
site = subprocess.Popen([sys.executable, "-m", "studio.server"], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env={
    **os.environ, **common, "CLIPKONTRAST_DATA": site_data, "CLIPKONTRAST_PORT": str(SITE_PORT), "CLIPKONTRAST_PUBLIC_URL": SITE,
    "CLIPKONTRAST_ACCOUNTS": "1", "CLIPKONTRAST_EARN_ONLY": "1", "CLIPKONTRAST_VERIFY_EMAIL": "0", "CLIPKONTRAST_EARN_URL": SITE})
app = subprocess.Popen([sys.executable, "-m", "studio.server"], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env={
    **os.environ, **common, "CLIPKONTRAST_DATA": app_data, "CLIPKONTRAST_PORT": str(APP_PORT), "CLIPKONTRAST_PUBLIC_URL": APP,
    "CLIPKONTRAST_ACCOUNTS": "0", "CLIPKONTRAST_EARN_URL": SITE})
code = 1
try:
    wait(SITE); wait(APP)

    def account(email, admin=False):
        cl = httpx.Client(base_url=SITE, timeout=30, headers={"Origin": SITE})
        cl.post("/api/auth/signup", json={"email": email, "password": "test-pass-123"})
        if admin:
            subprocess.run([sys.executable, "-m", "studio.admin", "grant", email], cwd=ROOT, capture_output=True,
                           env={**os.environ, **common, "CLIPKONTRAST_DATA": site_data, "CLIPKONTRAST_ACCOUNTS": "1"})
        return cl
    asha, boss = account("asha@example.com"), account("boss@example.com", admin=True)
    asha.put("/api/earn/profile", json={"display_name": "Asha", "whatsapp": "+919876543210", "upi": "asha@okaxis", "youtube": "@asha"})
    asha.post("/api/earn/campaigns/gta-6-launch-mizo-plays/join")
    # ---- the admin extends it and writes the update, with the payout date
    camp = boss.get("/api/admin/earn/campaigns").json()
    camp = (camp.get("campaigns") if isinstance(camp, dict) else camp)[0]
    ends = camp["ends_at"] + 5 * 86400
    pays = time.mktime((2026, 12, 10, 10, 0, 0, 0, 0, -1))
    text = "Extended by 5 days because of the very high number of clips. Payouts start on 10 December."
    r = boss.put(f"/api/admin/earn/campaigns/{camp['id']}", json={"ends_at": ends, "pays_at": pays, "announce": text})
    check("the admin saves the update, the new end date and the payout date", r.status_code == 200, r.text)
    c = r.json()
    check("...the update is dated, so the app tells it once", (c["announce"], bool(c["announce_at"]), c["pays_at"]) == (text, True, pays), c)
    first_at = c["announce_at"]
    again = boss.put(f"/api/admin/earn/campaigns/{camp['id']}", json={"announce": text, "tagline": "Clip GTA 6"}).json()
    check("saving again without changing the update doesn't tell clippers again", again["announce_at"] == first_at, again)
    # ---- the website's feed and the app's reading of it
    f = httpx.get(SITE + "/api/earn/public/app", timeout=30).json()["live"][0]
    check("the website's feed carries the update and the payout date", (f["announce"], f["pays_at"]) == (text, pays), f)
    a = httpx.get(APP + "/api/campaigns?fresh=1", timeout=30).json()["live"][0]
    check("the app reads them, checked", (a["announce"], a["pays_at"], a["announce_at"]) == (text, pays, first_at), a)
    ak = next(iter(asha.cookies.jar))
    r = subprocess.run(["node", "tests/campaign_update_ui.cjs", SITE, APP, str(SHOTS), ak.name, ak.value], cwd=ROOT, timeout=300)
    # clearing the update takes it away
    cleared = boss.put(f"/api/admin/earn/campaigns/{camp['id']}", json={"announce": ""}).json()
    check("clearing the update removes it", (cleared["announce"], cleared["announce_at"]) == ("", None), cleared)
    print(f"  screenshots: {SHOTS}")
    code = r.returncode or int(bool(fails))
finally:
    for p in (site, app):
        p.terminate()
        try:
            p.wait(10)
        except subprocess.TimeoutExpired:
            p.kill()
sys.exit(code)
