# Copyright (c) 2026 ClipKontrast. All rights reserved. Not covered by the MIT License: see LICENSE-PRO.
"""ClipKontrast Pro: signing the app in to an account, the signed licence, and every lock.

The website side (studio/license.py) and the app side (studio/pro.py) run in this one process: the app's calls to the
website go straight to the website's functions. Checked: a licence can't be made up, changed, copied to another
computer, kept past its date or stretched by turning the clock back; a removed computer stops being Pro; an account
is on at most 3 computers; the 3-day thank-you trial is once per account and once per computer; the Pro features are
refused where the work is done (not just in the page); Earn's Pro-only campaigns are checked on the website; and before
Pro's launch release nothing is locked."""
import base64, json, os, sys, tempfile, time
os.environ.update(CLIPKONTRAST_DATA=tempfile.mkdtemp(prefix="ck-pro-"), DATABASE_URL="", CLIPKONTRAST_ACCOUNTS="1",
                  CLIPKONTRAST_PUBLIC_URL="https://clips.example.com", CLIPKONTRAST_VERIFY_EMAIL="0",
                  CLIPKONTRAST_FETCH_MODEL="0", CLIPKONTRAST_UPDATE_CHECK="0")
sys.path.insert(0, ".")
from fastapi.testclient import TestClient  # noqa: E402
from studio import auth, billing, config, db, earn, license as lic, plans, pro, server  # noqa: E402
db.init()
config.PRO_ON = True       # Pro is off in the product since 11 Dec 2026; these checks keep its code working for when it is back
config.PRO_TRIAL = True     # these checks make sure the trial still works if it is switched back on (it is off in the product since 3 Dec)
fails = []


def check(n, got, want=True):
    ok = want(got) if callable(want) else got == want
    print(("PASS " if ok else "FAIL ") + n + ("" if ok else f"   got {got!r}")); ok or fails.append(n)


BASE = "https://clips.example.com"
ORIGIN = {"Origin": BASE}
PRIV, PUB = lic.keygen()
os.environ["CLIPKONTRAST_LICENSE_KEY"] = PRIV
config.LICENSE_PUBLIC_KEYS = [PUB]
OTHER_PRIV, OTHER_PUB = lic.keygen()


def person(email, admin=False):
    u, _ = auth._create(email, email.split("@")[0], password_hash="x")
    auth.mark_verified(u.id)
    if admin:
        with db.engine.begin() as c:
            c.execute(db.users.update().where(db.users.c.id == u.id).values(is_admin=True))
    cl = TestClient(server.app, base_url=BASE, follow_redirects=False)
    cl.cookies.set(auth.COOKIE, auth.start_session(u.id))
    return u, cl


ana, a = person("ana@example.com")
bob, b = person("bob@example.com")
web = TestClient(server.app, base_url=BASE)          # the app's own calls: no sign-in cookie

# ---------------------------------------------------------------- the signature
good = lic.sign({"v": 1, "plan": "pro", "x": 1})
check("a licence the website signed is read back", lic.verify(good, [PUB]), lambda d: d and d["x"] == 1)
pre, data, sig = good.split(".")
changed = pre + "." + base64.urlsafe_b64encode(json.dumps({"v": 1, "plan": "pro", "x": 2}).encode()).rstrip(b"=").decode() + "." + sig
check("a licence changed by hand is refused", lic.verify(changed, [PUB]), None)
forged = lic._crypto()[1].from_private_bytes(base64.b64decode(OTHER_PRIV))
body = "ck1." + base64.urlsafe_b64encode(b'{"plan":"pro"}').rstrip(b"=").decode()
fake = body + "." + base64.urlsafe_b64encode(forged.sign(body.encode())).rstrip(b"=").decode()
check("a licence signed with anybody else's key is refused", lic.verify(fake, [PUB]), None)
check("rubbish is refused", (lic.verify("hello", [PUB]), lic.verify("ck1.a.b", [PUB]), lic.verify("", [PUB])), (None, None, None))
_cfg = open("studio/config.py").read()
check("there is no setting that adds a trusted key (only the key built into the app)",
      _cfg.count("LICENSE_PUBLIC_KEYS") == 1 and "LICENSE_PUBLIC_KEYS: list = [" in _cfg and not any("PUBKEY" in k or "PUBLIC_KEY" in k for k in os.environ))
import base64 as _b  # noqa: E402
from importlib import reload as _r  # noqa: E402
check("the app has clipkontrast.com's public key built in, and it's a real key", [len(_b.b64decode(k)) for k in open("studio/config.py").read().split("LICENSE_PUBLIC_KEYS: list = [")[1].split("]")[0].replace('"', "").split(",")], [32])

# ---------------------------------------------------------------- signing an app in (website side)
DEV1 = "a" * 64
r = web.post("/api/public/device/start", json={"device_hash": "nope"})
check("an app that can't say which computer it is on is refused", r.status_code, 400)
r = web.post("/api/public/device/start", json={"device_hash": DEV1, "name": "Ana's PC", "existing": True})
st = r.json()
check("an app asking to sign in gets a short code to show and a secret code to ask with",
      (r.status_code, len(st["user_code"]), st["verify_url"].startswith(BASE + "/link?code="), len(st["device_code"]) > 30), (200, 9, True, True))
check("...the short code has no letters that look alike", not any(ch in st["user_code"] for ch in "01OIL"))
check("waiting before anyone approves", web.post("/api/public/device/poll", json={"device_code": st["device_code"], "device_hash": DEV1}).json(), {"status": "waiting"})
check("the website shows which computer is asking, to someone signed in", a.get(f"/api/device/pending?code={st['user_code']}").json()["name"], "Ana's PC")
check("...but not to someone signed out", web.get(f"/api/device/pending?code={st['user_code']}").status_code, lambda c: c in (401, 403, 404))
check("a made-up code can't be approved", a.post("/api/device/approve", json={"code": "ABCD-EFGH"}, headers=ORIGIN).status_code, 400)
check("approving from another website is refused", a.post("/api/device/approve", json={"code": st["user_code"]}, headers={"Origin": "https://evil.example"}).status_code, 403)
r = a.post("/api/device/approve", json={"code": st["user_code"].lower().replace("-", "")}, headers=ORIGIN)
check("the signed-in person approves the code (typed in any case, with or without the dash)", (r.status_code, r.json()["trial"]), (200, True))
check("...and nobody can approve the same code again", b.post("/api/device/approve", json={"code": st["user_code"]}, headers=ORIGIN).status_code, 400)
check("asking with the wrong computer gets nothing", web.post("/api/public/device/poll", json={"device_code": st["device_code"], "device_hash": "b" * 64}).status_code, 410)
r = web.post("/api/public/device/poll", json={"device_code": st["device_code"], "device_hash": DEV1})
TOKEN = r.json().get("token", "")
check("the app then gets its own sign-in token", (r.json()["status"], len(TOKEN) > 40), ("approved", True))
check("...exactly once", web.post("/api/public/device/poll", json={"device_code": st["device_code"], "device_hash": DEV1}).status_code, 410)
with db.engine.connect() as c:
    stored = [x.token_hash for x in c.execute(db.devices.select()).fetchall()]
check("only a hash of the token is kept on the website", TOKEN not in stored and len(stored) == 1)

# ---------------------------------------------------------------- the licence (website side)
r = web.post("/api/public/license", json={"token": TOKEN, "device_hash": DEV1})
claims = lic.verify(r.json()["license"], [PUB])
check("someone who used the app before Pro gets 3 days of Pro once, as a thank-you",
      (claims["plan"], claims["trial"], round((claims["pro_until"] - time.time()) / 86400)), ("pro", True, 3))
check("...with every Pro feature, for this computer only", (sorted(claims["features"]) == sorted(plans.PRO), claims["dev"]), (True, DEV1))
check("...and the licence itself lasts a few days, so it's asked for again", round((claims["exp"] - time.time()) / 86400), lic.LICENSE_DAYS)
st = a.get("/api/billing").json()
check("the account knows it's on the trial (so the Pro page offers to upgrade, not \"You have Pro\")", (st["pro"], st["trial"], st["renews"]), (True, True, False))
check("...and the licence's Pro ends exactly when the 3 days do", abs(claims["pro_until"] - st["granted_until"]) < 2)
r = a.post("/api/billing/subscribe", json={"period": "yearly"}, headers=ORIGIN)
check("someone on the trial can buy Pro (it isn't refused as \"already Pro\")", "already have" not in r.text)
saved_until = st["granted_until"]
with db.engine.begin() as c:                                    # three days later
    c.execute(db.subscriptions.update().where(db.subscriptions.c.user_id == ana.id).values(granted_until=time.time() - 1))
st = a.get("/api/billing").json()
check("when the 3 days are over, the account is on the free plan, with no grace", (st["pro"], st["plan"], st["trial"]), (False, "free", False))
cl = lic.verify(web.post("/api/public/license", json={"token": TOKEN, "device_hash": DEV1}).json()["license"], [PUB])
check("...and its next licence says free", (cl["plan"], cl["features"]), ("free", []))
with db.engine.begin() as c:
    c.execute(db.subscriptions.update().where(db.subscriptions.c.user_id == ana.id).values(granted_until=saved_until))
check("the licence for another computer is refused", web.post("/api/public/license", json={"token": TOKEN, "device_hash": "c" * 64}).status_code, 401)
check("a made-up token is refused", web.post("/api/public/license", json={"token": "x" * 50, "device_hash": DEV1}).status_code, 401)

# the trial: once per account, once per computer
def sign_in(cl, dev, existing=False, name="PC"):
    s = web.post("/api/public/device/start", json={"device_hash": dev, "name": name, "existing": existing}).json()
    ok = cl.post("/api/device/approve", json={"code": s["user_code"]}, headers=ORIGIN)
    if ok.status_code != 200:
        return ok, None
    return ok, web.post("/api/public/device/poll", json={"device_code": s["device_code"], "device_hash": dev}).json().get("token")


ok, tb = sign_in(b, DEV1, existing=True)
check("another account on the same computer gets no second trial", ok.json()["trial"], False)
billing._save(ana.id, granted_until=0.0)
ok, ta2 = sign_in(a, "d" * 64, existing=True)
check("the same account on another computer gets no second trial", ok.json()["trial"], False)
check("...so it's on the free plan now", lic.verify(web.post("/api/public/license", json={"token": ta2, "device_hash": "d" * 64}).json()["license"], [PUB])["plan"], "free")
cu, cc = person("cara@example.com")
ok, tc = sign_in(cc, "e" * 64, existing=False)
check("a new user gets the free plan (no trial)", (ok.json()["trial"], lic.verify(web.post("/api/public/license", json={"token": tc, "device_hash": "e" * 64}).json()["license"], [PUB])["plan"]), (False, "free"))

# an app first used after Pro's launch gets no trial, even if it says it was in use before (the website checks the date)
def first_used_trial(dev, first_used):
    _, cl = person(f"new{dev[:4]}@example.com")
    s = web.post("/api/public/device/start", json={"device_hash": dev, "name": "PC", "existing": True, "first_used": first_used}).json()
    return cl.post("/api/device/approve", json={"code": s["user_code"]}, headers=ORIGIN).json().get("trial")
check("an app first used after Pro's launch gets no trial, whatever it claims", first_used_trial("7" * 64, config.PRO_LAUNCH + 3600), False)
check("...one first used before Pro's launch does", first_used_trial("6" * 64, config.PRO_LAUNCH - 86400), True)
check("...a nonsense date gets none", first_used_trial("5" * 64, "yesterday"), False)

# the trial switched off (as it is now): nobody gets one, and a trial that is running ends at once
dee, dcl = person("dee@example.com")
s0 = web.post("/api/public/device/start", json={"device_hash": "4" * 64, "name": "PC", "existing": True, "first_used": config.PRO_LAUNCH - 86400}).json()
dcl.post("/api/device/approve", json={"code": s0["user_code"]}, headers=ORIGIN)
check("(with the trial on, an early user is on the trial)", (billing.status(dee.id)["pro"], billing.status(dee.id)["trial"]), (True, True))
billing.grant(ana.id, 30, "approved clipper")
config.PRO_TRIAL = False
check("with the trial off, a running trial ends at once: the account is on the free plan", (billing.status(dee.id)["pro"], billing.status(dee.id)["trial"], billing.status(dee.id)["plan"]), (False, False, "free"))
check("...an early user signing in now gets no trial", first_used_trial("3" * 64, config.PRO_LAUNCH - 86400), False)
check("...but Pro an admin gave for another reason stays", billing.status(ana.id)["pro"], True)
billing._save(ana.id, granted_until=0.0)
config.PRO_TRIAL = True

# devices: at most 3, and a removed one stops working
sign_in(a, "f" * 64)
ok, _ = sign_in(a, "9" * 64)
check("an account is on at most 3 computers", (ok.status_code, "3 computers" in ok.text), (409, True))
devs = a.get("/api/devices").json()["devices"]
check("the account page lists its computers", len(devs), 3)
with db.engine.connect() as c:
    gone_id = c.execute(db.devices.select().where(db.devices.c.user_id == ana.id, db.devices.c.device_hash == "d" * 64)).first().id
gone = {"id": gone_id}
check("before it's removed, that computer gets its licence", web.post("/api/public/license", json={"token": ta2, "device_hash": "d" * 64}).status_code, 200)
a.post(f"/api/devices/{gone['id']}/remove", headers=ORIGIN)
check("a computer removed from the account can't get a licence any more",
      web.post("/api/public/license", json={"token": ta2, "device_hash": "d" * 64}).status_code, 401)
left = {d["id"] for d in a.get("/api/devices").json()["devices"]}
check("...and it's gone from the list", gone["id"] in left, False)
check("someone else's computer can't be removed", (b.post(f"/api/devices/{next(iter(left))}/remove", headers=ORIGIN).status_code, len(a.get("/api/devices").json()["devices"])), (200, 2))
web.post("/api/public/device/sign-out", json={"token": TOKEN, "device_hash": DEV1})
check("an app that signs out can't get a licence with its old token", web.post("/api/public/license", json={"token": TOKEN, "device_hash": DEV1}).status_code, 401)

# ---------------------------------------------------------------- an admin always has everything
boss, bc = person("boss@example.com", admin=True)
ok, tboss = sign_in(bc, "7" * 64)
cl = lic.verify(web.post("/api/public/license", json={"token": tboss, "device_hash": "7" * 64}).json()["license"], [PUB])
check("an admin's app gets Pro with every feature, without paying", (cl["plan"], sorted(cl["features"]) == sorted(plans.PRO)), ("pro", True))
check("...for years, not days", (cl["pro_until"] - time.time()) / 86400 > 3000)
check("...and on the website an admin is Pro too", bc.get("/api/pro").json()["pro"], True)

# ---------------------------------------------------------------- the app side
config.ACCOUNTS = False
config.PRO_ON = True
pro._cache.update(at=0.0, status=None)


def site(path, body):
    """The app's calls to the website, answered by the website's own routes."""
    config.ACCOUNTS = True              # the website's side of the call
    try:
        r = web.post(path, json=body)
    finally:
        config.ACCOUNTS = False
    if r.status_code >= 400:
        raise PermissionError(r.json().get("detail", "no"), r.status_code)
    return r.json()


pro._site = site


def on_site(fn):
    config.ACCOUNTS = True
    try:
        return fn()
    finally:
        config.ACCOUNTS = False


check("an app that isn't signed in is on the free plan", (pro.status()["plan"], pro.has("studio")), ("free", False))
link = pro.link_start()
check("signing in from the app gives a code and the page to approve it on", (len(link["user_code"]), link["verify_url"].startswith(BASE)), (9, True))
check("...waiting until it's approved", pro.link_poll()["status"], "waiting")
billing.grant(bob.id, 30)
on_site(lambda: b.post("/api/device/approve", json={"code": link["user_code"]}, headers=ORIGIN))
got = pro.link_poll()
check("once approved, the app has Pro with every feature", (got["status"], got["plan"], pro.has("studio"), pro.has("live")), ("approved", "pro", True, True))
check("...and knows which account", pro.status()["email"], "bob@example.com")
saved = json.loads((config.DATA_DIR / "pro.json").read_text())

real_machine = pro._fp["v"]
pro._fp["v"] = "another-computer"
pro._cache["at"] = 0.0
check("the same data folder copied to another computer is on the free plan there", (pro.status()["plan"], pro.status()["reason"]), ("free", "other-computer"))
pro._fp["v"] = real_machine
pro._cache["at"] = 0.0
check("...and back on this computer it's Pro again", pro.status()["plan"], "pro")

d = dict(saved)
p_, data_, s_ = d["license"].split(".")
claims = json.loads(base64.urlsafe_b64decode(data_ + "=" * (-len(data_) % 4)))
claims["pro_until"] = int(time.time() + 99 * 365 * 86400)
d["license"] = p_ + "." + base64.urlsafe_b64encode(json.dumps(claims).encode()).rstrip(b"=").decode() + "." + s_
(config.DATA_DIR / "pro.json").write_text(json.dumps(d))
pro._cache["at"] = 0.0
check("a licence edited by hand (Pro for 99 years) counts as the free plan", pro.status()["plan"], "free")
claims["exp"] = int(time.time() - 60)
priv = lic._crypto()[1].from_private_bytes(base64.b64decode(PRIV))
bodyx = "ck1." + base64.urlsafe_b64encode(json.dumps(claims).encode()).rstrip(b"=").decode()
d["license"] = bodyx + "." + base64.urlsafe_b64encode(priv.sign(bodyx.encode())).rstrip(b"=").decode()
(config.DATA_DIR / "pro.json").write_text(json.dumps(d))
pro._cache["at"] = 0.0
check("a real licence past its date counts as the free plan (the app must ask again)", (pro.status()["plan"], pro.status()["reason"]), ("free", "expired"))
saved["seen"] = time.time() + 30 * 86400
(config.DATA_DIR / "pro.json").write_text(json.dumps(saved))
pro._cache["at"] = 0.0
check("turning the computer's clock back counts as the free plan", (pro.status()["plan"], pro.status()["reason"]), ("free", "clock"))
saved["seen"] = time.time()
(config.DATA_DIR / "pro.json").write_text(json.dumps(saved))
pro.refresh()
check("asking the website again brings Pro back", pro.status()["plan"], "pro")
# a licence that's still fresh (not past its own date) but whose Pro has ended: free, even offline, to the second
d2 = json.loads((config.DATA_DIR / "pro.json").read_text())
p2, data2, _s2 = d2["license"].split(".")
c2 = json.loads(base64.urlsafe_b64decode(data2 + "=" * (-len(data2) % 4)))
c2["pro_until"] = int(time.time() - 1)
body2 = "ck1." + base64.urlsafe_b64encode(json.dumps(c2).encode()).rstrip(b"=").decode()
d2["license"] = body2 + "." + base64.urlsafe_b64encode(lic._crypto()[1].from_private_bytes(base64.b64decode(PRIV)).sign(body2.encode())).rstrip(b"=").decode()
(config.DATA_DIR / "pro.json").write_text(json.dumps(d2))
pro._cache["at"] = 0.0
check("when the trial's time is up the app is on the free plan at once, without asking the website (offline too)", (pro.status()["plan"], pro.has("studio")), ("free", False))
pro.refresh()
billing.grant(bob.id, 0)
pro.refresh()
check("a plan that ends stops being Pro at the next refresh", (pro.status()["plan"], pro.has("styles")), ("free", False))
billing.grant(bob.id, 30)
pro.refresh()
with db.engine.begin() as c:
    did = c.execute(db.devices.select().where(db.devices.c.user_id == bob.id, db.devices.c.revoked_at.is_(None))).fetchall()
mine = [x for x in did if x.device_hash == pro.device_hash()][0]
on_site(lambda: b.post(f"/api/devices/{mine.id}/remove", headers=ORIGIN))
pro.refresh()
check("a computer removed on the website is signed out in the app at the next refresh", (pro.status()["signed_in"], pro.status()["plan"]), (False, "free"))

# ---------------------------------------------------------------- the locks, where the work is done
clip = {"style": "neon", "layout": "gameplay", "edit": {"cuts": [[1, 2]], "fx": [{"t": 1, "type": "flash"}], "punch": [{"t": 2}], "look": "warm",
                                                        "hook_y": 400, "media": [{"id": "x"}], "fix": {"1.00": "hi"}}}
free_clip, left = plans.clip_for_plan(clip, pro.has)
check("on the free plan a Pro caption style is made with a free one", free_clip["style"], "bounce")
check("...a facecam layout stays (every layout is free since 3 Dec)", free_clip["layout"], "gameplay")
check("...effects, punch-ins, looks and library media are left out; cuts, fixed words and moved text stay",
      sorted(free_clip["edit"]), ["cuts", "fix", "hook_y"])
check("...and the clip says what needed Pro", left, ["hype_edit", "library", "styles"])
check("...the clip given isn't changed", clip["style"], "neon")
check("free styles stay as they are", plans.clip_for_plan({"style": "hype", "layout": "zoom"}, pro.has)[0], {"style": "hype", "layout": "zoom"})
check("the free plan makes up to 5 clips a video", (plans.max_clips(8, pro.has), plans.max_clips(3, pro.has)), (5, 3))
check("the free plan has up to 3 creators", plans.max_creators(pro.has), 3)
app = TestClient(server.app, base_url="http://127.0.0.1")
_n = lambda: len(app.get("/api/creators").json())          # noqa: E731
_had = _n()
made = [app.post("/api/creators", json={"name": f"Streamer {i}"}).status_code for i in range(4 - _had)] if _had < 4 else []
check("on the free plan a 4th creator is refused with 402 and says it's Pro",
      (_n() <= 3, (made or [402])[-1], "Pro" in app.post("/api/creators", json={"name": "One more"}).text), (True, 402, True))
r = app.get("/oauth/instagram/start", follow_redirects=False)
check("on the free plan connecting Instagram goes back to Connected apps, saying it's Pro",
      (r.status_code, "connect_error" in r.headers.get("location", ""), "Pro" in r.headers.get("location", "").replace("+", " ")), (303, True, True))
for path, kw, what in [("/api/live/quick", {"json": {"url": "https://twitch.tv/x"}}, "live clipping"),
                       ("/api/posts", {"json": {"job": "x", "clip": "y", "accounts": []}}, "posting from the app"),
                       ("/api/jobs/x/clips/y/studio", {}, "opening a clip in Studio")]:
    meth = app.get if path.endswith("/studio") else app.post
    r = meth(path, **kw)
    check(f"on the free plan, {what} is refused with 402 and says it's Pro", (r.status_code, "Pro" in r.text), (402, True))
r = app.get("/studio/")
check("Studio's page says it's part of Pro, with a way back", (r.status_code, "part of Pro" in r.text, "/app" in r.text), (402, True, True))
from studio import live  # noqa: E402
try:
    live.start_session({"id": "c1", "channel": "https://twitch.tv/x"})
    blocked = False
except ValueError as e:
    blocked = "Pro" in str(e)
check("automatic live recording is refused too, not just the button", blocked)
from studio import posting  # noqa: E402
check("automatic posting after a clip is made does nothing on the free plan", posting.enqueue({"creator": ""}, {"id": "c"}, ["acc"]), [])
st = app.get("/api/pro").json()
check("the app can show the plan, every Pro feature and the free limits", (st["plan"], len(st["all"]), st["free"]["max_clips"]), ("free", len(plans.PRO), 5))

# before the launch release nothing is locked
config.PRO_ON = False
check("before Pro's launch release every feature stays open, as before", all(pro.has(f) for f in plans.PRO))
check("...so clips are made exactly as asked", plans.clip_for_plan(clip, pro.has)[0]["style"], "neon")
config.PRO_ON = True

# ---------------------------------------------------------------- Earn: Pro-only campaigns (checked on the website)
config.ACCOUNTS = True
camp = earn.save_campaign({"title": "Pro creators", "platforms": ["youtube"], "budget": 50000, "rate_per_1k": 60, "pro_only": True,
                           "max_per_clip": 5000, "status": "live", "hold_days": 0})
check("an admin can make a campaign Pro-only", camp["pro_only"], True)
for uid, yt in ((cu.id, "@cara"), (bob.id, "@bob")):
    earn.save_profile(uid, {"display_name": "", "whatsapp": "+919876543210", "upi": "clipper@okaxis", "youtube": yt})
try:
    earn.join(cu.id, camp["id"])
    refused = ""
except earn.EarnError as e:
    refused = str(e)
check("a clipper without Pro can't join it (on the website, whatever their app says)", "Pro" in refused)
check("a Pro member can", earn.join(bob.id, camp["id"])["member"], True)
earn.save_profile(boss.id, {"display_name": "", "whatsapp": "+919876543210", "upi": "boss@okaxis", "youtube": "@boss"})
check("an admin can join a Pro-only campaign without a plan", earn.join(boss.id, camp["id"])["member"], True)

print(f"  {len(fails)} failed" if fails else "  ALL PASSED")
sys.exit(1 if fails else 0)
