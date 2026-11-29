"""ClipKontrast Pro through Razorpay (studio/billing.py): subscribing, the checkout's answer checked, renewals and
cancellations from webhooks, and Pro given by an admin. Razorpay is replaced by a stand-in that answers the way its
documentation says, so nothing leaves this machine."""
import hashlib, hmac, json, os, sys, tempfile, time
os.environ.update(CLIPKONTRAST_DATA=tempfile.mkdtemp(prefix="pc-billing-"), DATABASE_URL="", CLIPKONTRAST_ACCOUNTS="1",
                  CLIPKONTRAST_PUBLIC_URL="https://clips.example.com", CLIPKONTRAST_VERIFY_EMAIL="0",
                  CLIPKONTRAST_RAZORPAY_KEY_ID="rzp_test_KEYID123", CLIPKONTRAST_RAZORPAY_KEY_SECRET="test-secret-abcdef",
                  CLIPKONTRAST_RAZORPAY_WEBHOOK_SECRET="hook-secret-123456", CLIPKONTRAST_FETCH_MODEL="0", CLIPKONTRAST_UPDATE_CHECK="0")
sys.path.insert(0, ".")
from fastapi.testclient import TestClient  # noqa: E402
from studio import auth, billing, config, db, server  # noqa: E402
db.init()
fails = []


def check(n, got, want=True):
    ok = want(got) if callable(want) else got == want
    print(("PASS " if ok else "FAIL ") + n + ("" if ok else f"   got {got!r}")); ok or fails.append(n)


BASE = "https://clips.example.com"
ORIGIN = {"Origin": BASE}


def person(email, admin=False):
    u, _ = auth._create(email, email.split("@")[0], password_hash="x")
    auth.mark_verified(u.id)
    if admin:
        with db.engine.begin() as c:
            c.execute(db.users.update().where(db.users.c.id == u.id).values(is_admin=True))
    cl = TestClient(server.app, base_url=BASE, follow_redirects=False)
    cl.cookies.set(auth.COOKIE, auth.start_session(u.id))
    return u, cl


boss, a = person("boss@example.com", admin=True)
user, b = person("user@example.com")
other, o = person("other@example.com")

# ---- the stand-in Razorpay
NOW = time.time()
rz = {"plans": 0, "subs": {}, "calls": []}


class R:
    def __init__(self, code, data):
        self.status_code, self._d = code, data

    def json(self):
        return self._d


def fake(method, url, json=None, auth=None, timeout=None):
    rz["calls"].append((method, url, json, auth))
    if auth != ("rzp_test_KEYID123", "test-secret-abcdef"):
        return R(401, {"error": {"description": "Authentication failed"}})
    path = url.replace(billing.API, "")
    if method == "GET" and path.startswith("/plans"):
        return R(200, {"items": [], "count": 0})
    if method == "POST" and path == "/plans":
        rz["plans"] += 1
        return R(200, {"id": f"plan_{json['period']}", "item": json["item"]})
    if method == "POST" and path == "/subscriptions":
        sid = f"sub_{len(rz['subs']) + 1}"
        rz["subs"][sid] = {"id": sid, "status": "created", "plan_id": json["plan_id"], "paid_count": 0, "current_end": None, "notes": json["notes"]}
        return R(200, rz["subs"][sid])
    if method == "GET" and path.startswith("/subscriptions/"):
        return R(200, rz["subs"][path.split("/")[2]])
    if method == "POST" and path.endswith("/cancel"):
        sid = path.split("/")[2]
        return R(200, dict(rz["subs"][sid], status="active"))
    return R(404, {"error": {"description": "not found"}})


billing.httpx.request = fake

# ---- not set up yet: said plainly
key, config.RAZORPAY_KEY_ID = config.RAZORPAY_KEY_ID, ""
r = b.post("/api/billing/subscribe", json={"period": "monthly"}, headers=ORIGIN)
check("without Razorpay keys on the server, subscribing says payments aren't set up", (r.status_code, "aren't set up" in r.text), (400, True))
config.RAZORPAY_KEY_ID = key

st = b.get("/api/billing").json()
check("a new account is on the free plan, and is told the prices", (st["plan"], st["prices"]), ("free", {"monthly": 499, "yearly": 3999}))

# ---- subscribing
r = b.post("/api/billing/subscribe", json={"period": "lifetime"}, headers=ORIGIN)
check("only monthly or yearly", r.status_code, 400)
r = b.post("/api/billing/subscribe", json={"period": "monthly"}, headers={"Origin": "https://evil.example"})
check("subscribing from another website is refused", r.status_code, 403)
r = b.post("/api/billing/subscribe", json={"period": "monthly"}, headers=ORIGIN)
sub = r.json()
check("subscribing gives the checkout its subscription and the public key id, for ₹499", (r.status_code, sub.get("subscription_id"), sub.get("key_id"), sub.get("amount")),
      (200, "sub_1", "rzp_test_KEYID123", 499))
check("...and never the secret", "test-secret" not in r.text)
plan_body = next(c[2] for c in rz["calls"] if c[1].endswith("/plans"))
check("the monthly plan is made in Razorpay for ₹499 (in paise), in rupees", (plan_body["period"], plan_body["item"]["amount"], plan_body["item"]["currency"]), ("monthly", 49900, "INR"))
check("...and the subscription carries the account it's for", rz["subs"]["sub_1"]["notes"]["user_id"], user.id)
check("still free until it's paid", b.get("/api/billing").json()["pro"], False)

# ---- the checkout's answer: checked, then Razorpay asked directly
rz["subs"]["sub_1"].update(status="active", paid_count=1, current_end=NOW + 30 * 86400)
sig = lambda pay, sid, sec="test-secret-abcdef": hmac.new(sec.encode(), f"{pay}|{sid}".encode(), hashlib.sha256).hexdigest()  # noqa: E731
r = b.post("/api/billing/verify", json={"razorpay_payment_id": "pay_1", "razorpay_subscription_id": "sub_1", "razorpay_signature": "0" * 64}, headers=ORIGIN)
check("a made-up checkout answer is refused", (r.status_code, b.get("/api/billing").json()["pro"]), (400, False))
r = o.post("/api/billing/verify", json={"razorpay_payment_id": "pay_1", "razorpay_subscription_id": "sub_1", "razorpay_signature": sig("pay_1", "sub_1")}, headers=ORIGIN)
check("someone else's payment can't make another account Pro", (r.status_code, o.get("/api/billing").json()["pro"]), (400, False))
r = b.post("/api/billing/verify", json={"razorpay_payment_id": "pay_1", "razorpay_subscription_id": "sub_1", "razorpay_signature": sig("pay_1", "sub_1")}, headers=ORIGIN)
st = r.json()
check("a real payment makes the account Pro until the end of what was paid", (r.status_code, st["plan"], st["renews"], round((st["paid_until"] - NOW) / 86400)),
      (200, "pro", True, 30))
check("subscribing again while Pro renews is refused", b.post("/api/billing/subscribe", json={"period": "yearly"}, headers=ORIGIN).status_code, 400)

# ---- webhooks
def hook(event, entity, eid, secret="hook-secret-123456"):
    body = json.dumps({"event": event, "created_at": int(time.time()), "payload": {"subscription": {"entity": entity}}}).encode()
    s = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    return TestClient(server.app, base_url=BASE).post("/api/public/billing/webhook", content=body,
                                                      headers={"x-razorpay-signature": s, "x-razorpay-event-id": eid, "content-type": "application/json"})


renewed = dict(rz["subs"]["sub_1"], paid_count=2, current_end=NOW + 60 * 86400)
r = hook("subscription.charged", renewed, "evt_1", secret="wrong-secret-0000")
check("a webhook without Razorpay's signature is refused", r.status_code, 400)
r = hook("subscription.charged", renewed, "evt_1")
check("a renewal webhook (no sign-in, from Razorpay's servers) moves Pro to the new period", (r.status_code, round((b.get("/api/billing").json()["paid_until"] - NOW) / 86400)), (200, 60))
hook("subscription.charged", dict(renewed, current_end=NOW + 90 * 86400), "evt_1")
check("...and the same event sent again changes nothing", round((b.get("/api/billing").json()["paid_until"] - NOW) / 86400), 60)
hook("subscription.halted", dict(renewed, status="halted", current_end=NOW + 90 * 86400), "evt_2")
st = b.get("/api/billing").json()
check("a renewal that failed doesn't add time, and stops showing as renewing", (st["status"], round((st["paid_until"] - NOW) / 86400), st["renews"]), ("halted", 60, False))
check("...but what was already paid for is kept", st["pro"], True)
check("a webhook about a subscription that isn't ours is accepted and ignored", hook("subscription.charged", {"id": "sub_zzz", "status": "active", "paid_count": 1, "current_end": NOW + 99 * 86400}, "evt_3").status_code, 200)

# ---- cancelling
hook("subscription.charged", dict(renewed, status="active", paid_count=3, current_end=NOW + 61 * 86400), "evt_4")
r = b.post("/api/billing/cancel", headers=ORIGIN)
st = r.json()
check("cancelling stops the next renewal, and Pro stays until the end of what was paid", (r.status_code, st["cancel_at_end"], st["renews"], st["pro"]), (200, True, False, True))
cancel_call = [c for c in rz["calls"] if c[1].endswith("/cancel")][-1]
check("...asking Razorpay to cancel at the end of the cycle, not now", cancel_call[2], {"cancel_at_cycle_end": 1})

# ---- running out
with db.engine.begin() as c:
    c.execute(db.subscriptions.update().where(db.subscriptions.c.user_id == user.id).values(paid_until=NOW - 4 * 86400))
check("once what was paid for has run out (and a few days' grace), the account is free again", b.get("/api/billing").json()["plan"], "free")

# ---- Pro given by an admin
check("a normal account can't give Pro", b.post("/api/admin/billing/grant", json={"uid": other.id, "days": 30}, headers=ORIGIN).status_code, 404)
r = a.post("/api/admin/billing/grant", json={"uid": other.id, "days": 30, "note": "Approved clipper"}, headers=ORIGIN)
check("an admin gives an approved clipper Pro for 30 days", (r.status_code, o.get("/api/billing").json()["pro"]), (200, True))
a.post("/api/admin/billing/grant", json={"uid": other.id, "days": 0}, headers=ORIGIN)
check("...and can take it back", o.get("/api/billing").json()["pro"], False)

# ---- the admin's check
ch = a.get("/api/admin/billing/check").json()
check("the admin can check the gateway: keys set and working, webhook secret set, test mode, the webhook address",
      (ch["keys_work"], ch["webhook_secret_set"], ch["mode"], ch["webhook_url"]), (True, True, "test", BASE + "/api/public/billing/webhook"))
check("...and nobody else can", b.get("/api/admin/billing/check").status_code, 404)
check("...and it never shows the secrets", "test-secret" not in a.get("/api/admin/billing/check").text and "hook-secret" not in a.get("/api/admin/billing/check").text)

# ---- the plan is made once
b2u, b2 = person("second@example.com")
b2.post("/api/billing/subscribe", json={"period": "monthly"}, headers=ORIGIN)
check("the Razorpay plan is made once and then reused", rz["plans"], 1)
# ---- deleting an account with a renewing plan cancels it at Razorpay right away
from studio import account  # noqa: E402
rz["subs"]["sub_2"].update(status="active", paid_count=1, current_end=NOW + 30 * 86400)
billing._apply(b2u.id, rz["subs"]["sub_2"], paid=True)
account.delete_account(b2u.id)
last = [c for c in rz["calls"] if c[1].endswith("/sub_2/cancel")]
check("deleting an account cancels its renewing Pro at once, so it's never charged again", bool(last) and last[-1][2] == {"cancel_at_cycle_end": 0})
print(f"  {len(fails)} failed" if fails else "  ALL PASSED")
sys.exit(1 if fails else 0)
