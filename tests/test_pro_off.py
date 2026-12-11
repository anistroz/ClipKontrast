"""Pro switched off (since 11 Dec 2026): everything in ClipKontrast is free for everyone.

Checked, with the product's own setting (config.PRO_ON as shipped): every Pro feature is open in the app and nothing
in it asks for Pro; Earn's Pro-only campaigns are open to all and not marked; nobody can start Pro or take it from a
payout, and what was taken from a payout not sent yet comes back to the clipper; an app from before the switch that is
signed in gets every feature in its licence; the site shows no prices, no launch popup and no Pro links, and the Pro
page says everything is free. The browser part runs when a ROOT is given: python tests/test_pro_off.py ."""
import os, subprocess, sys, tempfile, time, urllib.request
os.environ.update(CLIPKONTRAST_DATA=tempfile.mkdtemp(prefix="ck-prooff-"), DATABASE_URL="", CLIPKONTRAST_ACCOUNTS="1",
                  CLIPKONTRAST_PUBLIC_URL="https://clips.example.com", CLIPKONTRAST_VERIFY_EMAIL="0",
                  CLIPKONTRAST_FETCH_MODEL="0", CLIPKONTRAST_UPDATE_CHECK="0")
sys.path.insert(0, ".")
import sqlalchemy as sa  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from studio import auth, billing, config, db, earn, license as lic, plans, pro, server  # noqa: E402
db.init()
fails = []


def check(n, got, want=True):
    ok = want(got) if callable(want) else got == want
    print(("PASS " if ok else "FAIL ") + n + ("" if ok else f"   got {got!r}")); ok or fails.append(n)


BASE = "https://clips.example.com"
check("Pro is off in the product as shipped", config.PRO_ON, False)

# ---------------------------------------------------------------- the app on someone's computer
config.ACCOUNTS = False
check("in the app, every Pro feature is open without signing in", [f for f in plans.PRO if not pro.has(f)], [])
pro.need("live")                                        # raises if it were locked
check("a Pro-only caption style and edit stay in the clip", plans.clip_for_plan({"style": "neon", "edit": {"fx": [1]}}, pro.has)[1], [])
check("...as many clips as the AI finds, unlimited creators", (plans.max_clips(40, pro.has), plans.max_creators(pro.has) > 1000), (40, True))
app = TestClient(server.app, base_url="http://127.0.0.1")
st = app.get("/api/pro").json()
check("the app's page is told Pro is off, so it marks and stops nothing", st["on"], False)
config.ACCOUNTS = True


# ---------------------------------------------------------------- the website
def person(email, admin=False):
    u, _ = auth._create(email, email.split("@")[0], password_hash="x")
    auth.mark_verified(u.id)
    if admin:
        with db.engine.begin() as c:
            c.execute(db.users.update().where(db.users.c.id == u.id).values(is_admin=True))
    return u


def client_for(u):
    cl = TestClient(server.app, base_url=BASE, follow_redirects=False)
    cl.cookies.set(auth.COOKIE, auth.start_session(u.id))
    return cl


pub = TestClient(server.app, base_url=BASE).get("/api/public/pro").json()
check("the site's public Pro info says Pro is off", pub.get("on"), False)
ria = person("ria@example.com")
r = client_for(ria).post("/api/billing/subscribe", json={"period": "monthly"}, headers={"Origin": BASE})
check("nobody can start paying for Pro", (r.status_code, "free" in r.text), (400, True))

# Earn: a Pro-only campaign is open to all and not marked
camp = earn.save_campaign({"title": "Valorant Masters × Snax", "creator_name": "Snax", "platforms": ["youtube"], "budget": 300000,
                           "rate_per_1k": 60, "status": "live", "pro_only": True})
shown = [c for c in earn.campaigns() if c["id"] == camp["id"]]
check("a Pro-only campaign isn't marked Pro-only on the site", [c.get("pro_only") for c in shown], [False])
with db.engine.begin() as c:
    c.execute(db.earn_profiles.insert().values(user_id=ria.id, display_name="Ria", upi="ria@okaxis", whatsapp="+919876543210", youtube="@riaclips", updated_at=time.time()))
try:
    earn.join(ria.id, camp["id"])
    check("a clipper without Pro can join it", True)
except earn.EarnError as e:
    check("a clipper without Pro can join it", str(e), "joined")

# Pro from a payout: not on offer, and anything taken (payout not sent yet) comes back
with db.engine.begin() as c:
    for i, v in enumerate([20000, 30000]):
        c.execute(db.earn_submissions.insert().values(campaign_id=camp["id"], user_id=ria.id, platform="youtube", url=f"https://youtube.com/shorts/riaaaaaaa{i}",
                                                      video_key=f"youtube:riaaaaaaa{i}", submitted_at=time.time(), views=v, status="approved", amount=v / 1000 * 25))
    c.execute(db.earn_deductions.insert().values(user_id=ria.id, amount=199, kind="pro", note="Pro, 30 days", created_at=time.time()))
m = earn.mine(ria.id)
check("Pro from the payout isn't offered", m["pro_offer"]["eligible"], False)
check("₹199 taken for Pro before the switch is given back: the whole ₹1,250 is on its way", (m["totals"]["owed"], m["totals"].get("pro_taken")), (1250.0, 0))
try:
    earn.pro_from_payout(ria.id)
    check("nobody can take Pro from a payout", False)
except earn.EarnError as e:
    check("nobody can take Pro from a payout", "free" in str(e), True)
check("the offer notification goes to nobody", earn.pro_offer_notify()["told"], 0)
owed = {o["user_id"]: o["amount"] for o in earn.owed()}
check("the admin's owed list asks for the whole amount", owed.get(ria.id), 1250.0)
admin = person("boss@example.com", admin=True)
ow = client_for(admin).get("/api/admin/earn/owed").json()
check("the admin page gets no Pro price (so no 'Tell N' button)", ow.get("pro_price"), 0)
paid = earn.mark_paid(ria.id, "UPI123", admin.id)
check("the payout sends the whole amount, nothing taken for Pro", (paid["amount"], paid["pro"]), (1250.0, 0))
with db.engine.connect() as c:
    left = c.execute(sa.select(sa.func.count()).select_from(db.earn_deductions).where(db.earn_deductions.c.payout_id.is_(None))).scalar()
check("...and the old Pro deduction is closed with it, never taken later", left, 0)

# an app from before the switch, signed in: its licence has every feature
PRIV, PUB = lic.keygen()
os.environ["CLIPKONTRAST_LICENSE_KEY"] = PRIV
config.LICENSE_PUBLIC_KEYS = [PUB]
import hashlib  # noqa: E402
dev = hashlib.sha256(b"ria-pc").hexdigest()
link = lic.start(dev, "Ria's PC")
lic.approve(ria.id, link["user_code"])
tok = lic.poll(link["device_code"], dev)["token"]
out = lic.issue(tok, dev)
claims = lic.verify(out["license"], [PUB])
check("a signed-in app from before the switch gets a licence with every feature",
      (claims["plan"], sorted(claims["features"]) == sorted(plans.PRO), claims["pro_until"] > time.time() + 20 * 86400), ("pro", True, True))

# ---------------------------------------------------------------- in a browser
ROOT = sys.argv[1] if len(sys.argv) > 1 else ""
if ROOT:
    PORT = 8881
    SITE = f"http://127.0.0.1:{PORT}"
    data = tempfile.mkdtemp(prefix="ck-prooff-ui-")
    env = {**os.environ, "CLIPKONTRAST_DATA": data, "CLIPKONTRAST_PORT": str(PORT), "CLIPKONTRAST_PUBLIC_URL": SITE, "CLIPKONTRAST_EARN_ONLY": "1",
           "CLIPKONTRAST_EARN_URL": SITE, "CLIPKONTRAST_AUTO_RELOAD": "0", "CLIPKONTRAST_WHISPER": "0", "CLIPKONTRAST_LICENSE_KEY": ""}
    srv = subprocess.Popen([sys.executable, "-m", "studio.server"], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env)
    APP_PORT = 8882
    APP_URL = f"http://127.0.0.1:{APP_PORT}"
    app_env = {**env, "CLIPKONTRAST_DATA": tempfile.mkdtemp(prefix="ck-prooff-app-"), "CLIPKONTRAST_PORT": str(APP_PORT), "CLIPKONTRAST_PUBLIC_URL": APP_URL,
               "CLIPKONTRAST_ACCOUNTS": "0", "CLIPKONTRAST_EARN_ONLY": "0", "CLIPKONTRAST_EARN_URL": "http://127.0.0.1:9"}
    app_srv = subprocess.Popen([sys.executable, "-m", "studio.server"], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=app_env)
    try:
        for url in (SITE, APP_URL):
            for _ in range(60):
                try:
                    urllib.request.urlopen(url + "/healthz", timeout=2); break
                except Exception:
                    time.sleep(0.5)
        js = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pro_off_ui.cjs")
        r = subprocess.run(["node", js, SITE, APP_URL], capture_output=True, text=True, timeout=180)
        print(r.stdout.strip())
        for line in r.stdout.splitlines():
            if line.startswith("FAIL"):
                fails.append(line)
        if r.returncode and not any(x.startswith("FAIL") for x in r.stdout.splitlines()):
            fails.append("browser check didn't finish: " + (r.stderr.strip()[-400:]))
    finally:
        srv.terminate(); app_srv.terminate()

print(f"  {len(fails)} failed" if fails else "  ALL PASSED")
sys.exit(1 if fails else 0)
