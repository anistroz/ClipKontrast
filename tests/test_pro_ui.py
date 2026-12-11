# Copyright (c) 2026 ClipKontrast. All rights reserved. Not covered by the MIT License: see LICENSE-PRO.
"""ClipKontrast Pro in a browser, end to end: the Pro page and the sign-in page on the website, and the app signing in to
the website, its PRO marks, the upgrade card and Pro turning on. Starts two servers: a website, and an app that reads it.
The app is started with a test key and Pro's locks on through a launcher (they are constants, not settings).
Usage: test_pro_ui.py <project root>"""
import os, subprocess, sys, tempfile, time, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pro_on import SERVER  # noqa: E402  (Pro is off in the product; these screens are checked with it on)
from pathlib import Path
import httpx
ROOT = sys.argv[1] if len(sys.argv) > 1 else "."
sys.path.insert(0, ROOT)
from studio import license as lic  # noqa: E402
SITE_PORT, APP_PORT = 8831, 8832
SITE, APP = f"http://127.0.0.1:{SITE_PORT}", f"http://127.0.0.1:{APP_PORT}"
SHOTS = Path(os.environ.get("CK_SHOTS") or tempfile.mkdtemp(prefix="ck-pro-shots-"))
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


PRIV, PUB = lic.keygen()
site_data, app_data = tempfile.mkdtemp(prefix="ck-pro-site-"), tempfile.mkdtemp(prefix="ck-pro-app-")
common = {"DATABASE_URL": "", "CLIPKONTRAST_FETCH_MODEL": "0", "CLIPKONTRAST_UPDATE_CHECK": "0", "CLIPKONTRAST_AUTO_RELOAD": "0", "CLIPKONTRAST_WHISPER": "0"}
site_env = {**os.environ, **common, "CLIPKONTRAST_DATA": site_data, "CLIPKONTRAST_ACCOUNTS": "1"}
seed = ("import sys; sys.path.insert(0, '.')\n"
        "from studio import db, earn\n"
        "db.init()\n"
        "earn.save_campaign({'title': 'Valorant Masters × Snax', 'creator_name': 'Snax', 'platforms': ['youtube'], 'budget': 300000,"
        " 'rate_per_1k': 60, 'status': 'live', 'pro_only': True, 'sources': 'Day 1 | https://www.youtube.com/watch?v=AAAAAAAAAAA'})\n")
subprocess.run([sys.executable, "-c", seed], cwd=ROOT, check=True, env=site_env)
site = subprocess.Popen(SERVER, cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env={
    **site_env, "CLIPKONTRAST_PORT": str(SITE_PORT), "CLIPKONTRAST_PUBLIC_URL": SITE, "CLIPKONTRAST_EARN_ONLY": "1",
    "CLIPKONTRAST_VERIFY_EMAIL": "0", "CLIPKONTRAST_EARN_URL": SITE, "CLIPKONTRAST_LICENSE_KEY": PRIV})
launch = (f"import sys, runpy; sys.path.insert(0, '.')\nfrom studio import config\nconfig.LICENSE_PUBLIC_KEYS = [{PUB!r}]\nconfig.PRO_ON = True\n"
          "runpy.run_module('studio.server', run_name='__main__')\n")
app = subprocess.Popen([sys.executable, "-c", launch], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env={
    **os.environ, **common, "CLIPKONTRAST_DATA": app_data, "CLIPKONTRAST_PORT": str(APP_PORT), "CLIPKONTRAST_PUBLIC_URL": APP,
    "CLIPKONTRAST_ACCOUNTS": "0", "CLIPKONTRAST_EARN_URL": SITE})
code = 1
try:
    wait(SITE); wait(APP)

    def account(email, admin=False):
        cl = httpx.Client(base_url=SITE, timeout=30, headers={"Origin": SITE})
        cl.post("/api/auth/signup", json={"email": email, "password": "test-pass-123"})
        if admin:
            subprocess.run([sys.executable, "-m", "studio.admin", "grant", email], cwd=ROOT, capture_output=True, env=site_env)
        return cl
    asha, boss = account("asha@example.com"), account("boss@example.com", admin=True)
    asha.put("/api/earn/profile", json={"display_name": "Asha", "whatsapp": "+919876543210", "upi": "asha@okaxis", "youtube": "@asha"})
    pub = httpx.get(SITE + "/api/public/pro").json()
    check("the website tells anyone Pro's prices in rupees and dollars", (pub["prices"]["INR"]["monthly"], pub["prices"]["USD"]["yearly"]) == (199, 79), pub)
    check("an app's Pro status says the locks are on and it isn't signed in", httpx.get(APP + "/api/pro").json().get("on") is True)
    ak, bk = next(iter(asha.cookies.jar)), next(iter(boss.cookies.jar))
    r = subprocess.run(["node", "tests/pro_ui.cjs", SITE, APP, str(SHOTS), ak.name, ak.value, bk.name, bk.value], cwd=ROOT, timeout=400,
                       capture_output=True, text=True)
    for line in r.stdout.splitlines():
        if line.startswith(("PASS", "FAIL")):
            print(line)
            if line.startswith("FAIL"):
                fails.append(line)
        elif line.strip():
            print("  " + line)
    if r.returncode != 0 and not any(x.startswith("FAIL") for x in r.stdout.splitlines()):
        check("the browser checks ran to the end", False, r.stderr[-800:])
    print(f"  screenshots: {SHOTS}")
    code = 1 if fails else 0
finally:
    site.terminate(); app.terminate()
print(f"  {len(fails)} failed" if fails else "  ALL PASSED")
sys.exit(code)
