"""The Pro prices on the Earn home page and the launch popup, in a real browser, on a throwaway website: the real spots
left, monthly and yearly, the popup once, never to someone on Pro.
Usage: test_launch_ui.py <project root>"""
import os, subprocess, sys, tempfile, time, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pro_on import SERVER  # noqa: E402  (Pro is off in the product; these screens are checked with it on)
import httpx
ROOT = sys.argv[1] if len(sys.argv) > 1 else "."
PORT = 8878
SITE = f"http://127.0.0.1:{PORT}"
data = tempfile.mkdtemp(prefix="ck-launch-ui-")
common = {"DATABASE_URL": "", "CLIPKONTRAST_FETCH_MODEL": "0", "CLIPKONTRAST_UPDATE_CHECK": "0", "CLIPKONTRAST_AUTO_RELOAD": "0",
          "CLIPKONTRAST_WHISPER": "0", "CLIPKONTRAST_DATA": data, "CLIPKONTRAST_ACCOUNTS": "1"}
srv = subprocess.Popen(SERVER, cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env={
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
    clipper, boss, other = account("asha@example.com"), account("boss@example.com", admin=True), account("bina@example.com")
    clipper.put("/api/earn/profile", json={"display_name": "Asha", "whatsapp": "+919876543210", "upi": "asha@okaxis", "instagram": "@asha.clips"})
    seed = ("import sys, time; sys.path.insert(0, '.')\n"
            "from studio import db, earn\nimport sqlalchemy as sa\n"
            "db.init()\nuid = db.engine.connect().execute(sa.select(db.users.c.id).where(db.users.c.email == 'asha@example.com')).scalar()\n"
            "camp = earn.save_campaign({'title': 'Mizo Plays × GTA 6', 'creator_name': 'Mizo Plays', 'platforms': ['youtube'], 'budget': 50000, 'rate_per_1k': 25, 'status': 'live'})\n"
            "with db.engine.begin() as c:\n"
            "    for i, v in enumerate([13000, 16550, 13720, 13080]):\n"
            "        c.execute(db.earn_submissions.insert().values(campaign_id=camp['id'], user_id=uid, platform='youtube', url=f'https://youtube.com/shorts/aaaaaaaaaa{i}', video_key=f'youtube:aaaaaaaaaa{i}', submitted_at=time.time(), views=v, status='approved', amount=v / 1000 * 25))\n"
            "uid2 = db.engine.connect().execute(sa.select(db.users.c.id).where(db.users.c.email == 'bina@example.com')).scalar()\n"
            "with db.engine.begin() as c:\n"
            "    c.execute(db.earn_submissions.insert().values(campaign_id=camp['id'], user_id=uid2, platform='youtube', url='https://youtube.com/shorts/bbbbbbbbbb0', video_key='youtube:bbbbbbbbbb0', submitted_at=time.time(), views=20000, status='approved', amount=500.0))\n")
    subprocess.run([sys.executable, "-c", seed], cwd=ROOT, check=True, env={**os.environ, **common})
    subprocess.run([sys.executable, "-c", "import sys; sys.path.insert(0, '.')\nfrom studio import db, billing\nimport sqlalchemy as sa\ndb.init()\n"
                    "uid = db.engine.connect().execute(sa.select(db.users.c.id).where(db.users.c.email == 'bina@example.com')).scalar()\nbilling.grant(uid, 30, 'Approved clipper')\n"],
                   cwd=ROOT, check=True, env={**os.environ, **common})
    ck, bk, ok_ = next(iter(clipper.cookies.jar)), next(iter(boss.cookies.jar)), next(iter(other.cookies.jar))
    shots = os.environ.get("CK_SHOTS") or tempfile.mkdtemp(prefix="ck-launch-shots-")
    os.makedirs(shots, exist_ok=True)
    r = subprocess.run(["node", "tests/launch_ui.cjs", SITE, shots, ck.name, ck.value, ok_.value], cwd=ROOT, timeout=300)
    print(f"  screenshots: {shots}")
    code = r.returncode
finally:
    srv.terminate()
    try:
        srv.wait(10)
    except subprocess.TimeoutExpired:
        srv.kill()
print("\n" + ("ALL PASSED" if code == 0 else "FAILED"))
sys.exit(code)
