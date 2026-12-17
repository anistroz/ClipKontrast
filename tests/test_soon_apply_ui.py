"""A premium campaign that is still "coming soon" takes applications before it opens: a visitor, a new clipper,
a clipper waiting for review and an approved clipper each see the right button, on the card and in its sheet.
Usage: test_soon_apply_ui.py <project root>"""
import os, subprocess, sys, tempfile, time, urllib.request
import httpx
ROOT = sys.argv[1] if len(sys.argv) > 1 else "."
PORT = 8817
SITE = f"http://127.0.0.1:{PORT}"
data = tempfile.mkdtemp(prefix="ck-soon-apply-")
common = {"DATABASE_URL": "", "CLIPKONTRAST_FETCH_MODEL": "0", "CLIPKONTRAST_UPDATE_CHECK": "0", "CLIPKONTRAST_AUTO_RELOAD": "0",
          "CLIPKONTRAST_WHISPER": "0", "CLIPKONTRAST_DATA": data, "CLIPKONTRAST_ACCOUNTS": "1"}
seed = ("import sys; sys.path.insert(0, '.')\n"
        "from studio import db, earn\n"
        "db.init()\n"
        "earn.save_campaign({'title': 'Codex Challenge', 'creator_name': 'Six gaming creators', 'platforms': ['youtube', 'instagram', 'x'],"
        " 'budget': 120000, 'premium': True, 'tier_rates': '50,75,100', 'max_per_clip': 2000, 'status': 'soon', 'tagline': 'Opens soon.'})\n"
        "earn.save_campaign({'title': 'Open for all', 'creator_name': 'Someone', 'platforms': ['youtube'], 'budget': 50000, 'rate_per_1k': 30, 'status': 'soon'})\n")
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
    def account(email):
        cl = httpx.Client(base_url=SITE, timeout=30, headers={"Origin": SITE})
        cl.post("/api/auth/signup", json={"email": email, "password": "test-pass-123"})
        return cl
    new, waiting, approved = account("new@example.com"), account("wait@example.com"), account("ok@example.com")
    app = {"page_url": "https://instagram.com/somepage", "recording_url": "https://drive.google.com/x", "sample_url": "https://youtube.com/shorts/abc",
           "niche": "gaming", "followers": 12000, "avg_views": 8000}
    for cl in (waiting, approved):
        r = cl.post("/api/earn/apply", json=app)
        assert r.status_code == 200, r.text
    subprocess.run([sys.executable, "-c", "import sys; sys.path.insert(0, '.')\nfrom studio import db, levels\nimport sqlalchemy as sa\n"
                    "with db.engine.connect() as c: uid = c.execute(sa.select(db.users.c.id).where(db.users.c.email == 'ok@example.com')).scalar()\n"
                    "levels.decide(uid, 'approve', 'gold')\n"], cwd=ROOT, check=True, env={**os.environ, **common})
    cookies = [next(iter(cl.cookies.jar)) for cl in (new, waiting, approved)]
    shots = os.environ.get("CK_SHOTS") or tempfile.mkdtemp(prefix="ck-soon-apply-shots-")
    r = subprocess.run(["node", "tests/soon_apply_ui.cjs", SITE, shots, cookies[0].name] + [c.value for c in cookies], cwd=ROOT, timeout=300)
    print(f"  screenshots: {shots}")
    code = r.returncode
finally:
    srv.terminate()
    try:
        srv.wait(10)
    except subprocess.TimeoutExpired:
        srv.kill()
sys.exit(code)
