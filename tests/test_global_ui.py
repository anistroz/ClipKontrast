"""The India and Global versions of the site in a real browser, on a throwaway website: a visitor in the US sees the
global version (K/M, dollars, the waitlist, no rupee campaigns to join), a visitor in India sees the rupee campaigns,
the switch moves between them, a new clipper in the US lands on the global waitlist (saved for the team), someone
already clipping in a rupee campaign stays on the India version, and a brand on the global /launch page asks in dollars.
Usage: test_global_ui.py <project root>"""
import os, subprocess, sys, tempfile, time, urllib.request
import httpx
ROOT = sys.argv[1] if len(sys.argv) > 1 else "."
PORT = 8816
SITE = f"http://127.0.0.1:{PORT}"
data = tempfile.mkdtemp(prefix="ck-global-ui-")
common = {"DATABASE_URL": "", "CLIPKONTRAST_FETCH_MODEL": "0", "CLIPKONTRAST_UPDATE_CHECK": "0", "CLIPKONTRAST_AUTO_RELOAD": "0",
          "CLIPKONTRAST_WHISPER": "0", "CLIPKONTRAST_DATA": data, "CLIPKONTRAST_ACCOUNTS": "1"}
seed = ("import sys, time; sys.path.insert(0, '.')\n"
        "from studio import db, earn\n"
        "db.init()\n"
        "earn.save_campaign({'title': 'GTA 6 Launch', 'creator_name': 'Mizo Plays', 'platforms': ['youtube', 'instagram'], 'budget': 110000,"
        " 'rate_per_1k': 30, 'max_per_clip': 2000, 'status': 'live', 'ends_at': time.time() + 5 * 86400})\n"
        "earn.save_campaign({'title': 'eFootball Diwali', 'creator_name': 'Jonathan Gaming', 'status': 'ended', 'rate_per_1k': 20, 'budget': 400000,"
        " 'platforms': ['youtube'], 'results': {'views': 10_400_000, 'clips': 1050, 'clippers': 310}})\n")
subprocess.run([sys.executable, "-c", seed], cwd=ROOT, check=True, env={**os.environ, **common})
srv = subprocess.Popen([sys.executable, "-m", "studio.server"], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env={
    **os.environ, **common, "CLIPKONTRAST_PORT": str(PORT), "CLIPKONTRAST_PUBLIC_URL": SITE, "CLIPKONTRAST_EARN_ONLY": "1",
    "CLIPKONTRAST_VERIFY_EMAIL": "0", "CLIPKONTRAST_EARN_URL": SITE})
code = 1
try:
    for _ in range(60):
        try:
            urllib.request.urlopen(SITE + "/healthz", timeout=2); break
        except Exception:
            time.sleep(1)

    def account(email, admin=False):
        cl = httpx.Client(base_url=SITE, timeout=30, headers={"Origin": SITE})
        cl.post("/api/auth/signup", json={"email": email, "password": "test-pass-123"})
        if admin:
            subprocess.run([sys.executable, "-m", "studio.admin", "grant", email], cwd=ROOT, capture_output=True, env={**os.environ, **common})
        return cl
    asha, sam, boss = account("asha@example.com"), account("sam@example.com"), account("boss@example.com", admin=True)
    # Asha already clips in the rupee campaign
    asha.put("/api/earn/profile", json={"display_name": "Asha", "whatsapp": "+919876543210", "upi": "asha@okaxis", "youtube": "@asha"})
    asha.post("/api/earn/campaigns/gta-6-launch/join")
    ak, sk, bk = (next(iter(c.cookies.jar)) for c in (asha, sam, boss))
    shots = os.environ.get("CK_SHOTS") or tempfile.mkdtemp(prefix="ck-global-shots-")
    r = subprocess.run(["node", "tests/global_ui.cjs", SITE, shots, ak.name, ak.value, sk.value, bk.value], cwd=ROOT, timeout=300)
    # the server side: Sam is on the global waitlist, Asha isn't; a ten-digit number isn't made Indian for Sam
    me = sam.get("/api/earn/me").json()
    ok1 = me["profile"]["region"] == "global"
    print(("PASS " if ok1 else "FAIL ") + "a new clipper in the US is saved on the global waitlist")
    ok2 = asha.get("/api/earn/me").json()["profile"]["region"] != "global"
    print(("PASS " if ok2 else "FAIL ") + "a clipper in a rupee campaign isn't moved to the global waitlist")
    bad = sam.put("/api/earn/profile", json={"whatsapp": "5551234567", "youtube": "@sam"})
    ok3 = bad.status_code == 400 and "+1" in bad.text
    print(("PASS " if ok3 else "FAIL ") + "a global clipper's number without a country code isn't taken as Indian")
    req = boss.get("/api/admin/earn/requests").json()["items"]
    ok4 = any(x["currency"] == "USD" and x["budget"] == 2500 for x in req)
    print(("PASS " if ok4 else "FAIL ") + "the brand's request from the global page is kept in US dollars")
    low = httpx.post(SITE + "/api/public/campaign-request", headers={"Origin": SITE}, json={
        "name": "Low", "email": "low@example.com", "org": "Low Co", "budget": 500, "currency": "USD"})
    ok5 = low.status_code == 400 and "$1,000" in low.text
    print(("PASS " if ok5 else "FAIL ") + "a dollar budget under the global minimum is refused in dollars")
    print(f"  screenshots: {shots}")
    code = r.returncode or int(not (ok1 and ok2 and ok3 and ok4 and ok5))
finally:
    srv.terminate()
    try:
        srv.wait(10)
    except subprocess.TimeoutExpired:
        srv.kill()
sys.exit(code)
