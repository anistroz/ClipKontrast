"""ClipKontrast Pro through Dodo Payments (studio/billing.py): subscribing, the return from the checkout checked with
Dodo, renewals and cancellations from signed webhooks, and Pro given by an admin. Dodo is replaced by a stand-in that
answers the way its API does (the shapes of its official SDK), so nothing leaves this machine."""
import base64, hashlib, hmac, json, os, sys, tempfile, time
from datetime import datetime, timezone
os.environ.update(CLIPKONTRAST_DATA=tempfile.mkdtemp(prefix="pc-billing-"), DATABASE_URL="", CLIPKONTRAST_ACCOUNTS="1",
                  CLIPKONTRAST_PUBLIC_URL="https://clips.example.com", CLIPKONTRAST_VERIFY_EMAIL="0",
                  CLIPKONTRAST_DODO_API_KEY="test-dodo-key-abcdef123456", CLIPKONTRAST_DODO_MODE="test",
                  CLIPKONTRAST_DODO_WEBHOOK_SECRET="whsec_" + base64.b64encode(b"hook-secret-1234567890").decode(), CLIPKONTRAST_FETCH_MODEL="0", CLIPKONTRAST_UPDATE_CHECK="0")
sys.path.insert(0, ".")
from fastapi.testclient import TestClient  # noqa: E402
from studio import auth, billing, config, db, server  # noqa: E402
config.PRO_ON = True        # Pro is off in the product since 11 Dec 2026; billing is checked as it works when Pro is on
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

# ---- the stand-in Dodo Payments
NOW = time.time()
KEY = "test-dodo-key-abcdef123456"
HOOK_SECRET = b"hook-secret-1234567890"
dd = {"products": [], "subs": {}, "calls": [], "sessions": 0}
iso = lambda t: datetime.fromtimestamp(t, timezone.utc).isoformat().replace("+00:00", "Z")  # noqa: E731


class R:
    def __init__(self, code, data):
        self.status_code, self._d = code, data

    def json(self):
        return self._d


def new_sub(uid, period, email, status="active", days=30):
    sid = f"sub_{len(dd['subs']) + 1}"
    dd["subs"][sid] = {"subscription_id": sid, "status": status, "product_id": "pdt_x", "cancel_at_next_billing_date": False,
                       "next_billing_date": iso(NOW + days * 86400), "previous_billing_date": iso(NOW),
                       "payment_frequency_interval": "Year" if period == "yearly" else "Month",
                       "metadata": {"user_id": uid, "period": period} if uid else {},
                       "customer": {"customer_id": "cus_" + email.lower().split("@")[0], "email": email, "name": "x"}}
    return sid


def fake(method, url, json=None, headers=None, timeout=None):
    dd["calls"].append((method, url, json, headers))
    if (headers or {}).get("Authorization") != f"Bearer {KEY}":
        return R(401, {"code": "UNAUTHORIZED", "message": "Invalid API key"})
    path = url.replace(billing.api(), "")
    if method == "GET" and path.startswith("/products/"):         # one product: the one named in the settings
        return R(200, {"product_id": path.split("/")[2], "price": {"price": dd.get("named_price", 0)}})
    if method == "GET" and path.startswith("/products"):
        return R(200, {"items": []})
    if method == "POST" and path == "/products":
        dd["products"].append(json)
        return R(200, {"product_id": f"pdt_{len(dd['products'])}", **json})
    if method == "POST" and path == "/checkouts":
        dd["sessions"] += 1
        return R(200, {"session_id": f"cks_{dd['sessions']}", "checkout_url": f"https://test.checkout.dodopayments.com/session/cks_{dd['sessions']}"})
    if method == "GET" and path.startswith("/subscriptions/"):
        sid = path.split("/")[2]
        return R(200, dd["subs"][sid]) if sid in dd["subs"] else R(404, {"code": "NOT_FOUND", "message": "Subscription not found"})
    if method == "POST" and path.startswith("/customers/") and "/customer-portal/session" in path:
        return R(200, {"link": "https://test.customer.dodopayments.com/portal/" + path.split("/")[2]})
    if method == "PATCH" and path.startswith("/subscriptions/"):
        sid = path.split("/")[2]
        dd["subs"][sid].update(json)
        return R(200, dd["subs"][sid])
    return R(404, {"code": "NOT_FOUND", "message": "not found"})


billing.httpx.request = fake

# ---- not set up yet: said plainly
real_key = config.dodo_api_key
config.dodo_api_key = lambda: ""
r = b.post("/api/billing/subscribe", json={"period": "monthly"}, headers=ORIGIN)
check("without Dodo's API key on the server, subscribing says payments aren't set up", (r.status_code, "aren't set up" in r.text), (400, True))
config.dodo_api_key = real_key

st = b.get("/api/billing").json()
check("a new account is on the free plan, and is told the prices", (st["plan"], st["prices"]), ("free", {"monthly": 199, "yearly": 1499}))

# ---- subscribing: a Dodo checkout page
r = b.post("/api/billing/subscribe", json={"period": "lifetime"}, headers=ORIGIN)
check("only monthly or yearly", r.status_code, 400)
r = b.post("/api/billing/subscribe", json={"period": "monthly"}, headers={"Origin": "https://evil.example"})
check("subscribing from another website is refused", r.status_code, 403)
r = b.post("/api/billing/subscribe", json={"period": "monthly"}, headers=ORIGIN)
sub = r.json()
check("subscribing gives the browser Dodo's checkout page, for ₹199", (r.status_code, sub.get("checkout_url", "").startswith("https://test.checkout.dodopayments.com/"), sub.get("amount")),
      (200, True, 199))
check("...and never the API key", KEY not in r.text)
prod = dd["products"][0]
check("the monthly product is made in Dodo for ₹199 (in paise), in rupees, billed every month, renewing until cancelled",
      (prod["price"]["type"], prod["price"]["price"], prod["price"]["currency"], prod["price"]["payment_frequency_interval"],
       prod["price"]["subscription_period_count"], prod["price"]["subscription_period_interval"], prod["tax_category"]),
      ("recurring_price", 19900, "INR", "Month", 20, "Year", "saas"))
co = next(c[2] for c in dd["calls"] if c[1].endswith("/checkouts"))
check("...and the checkout carries the account it's for, the person's email, and comes back to the Pro page",
      (co["product_cart"], co["metadata"]["user_id"], co["customer"]["email"], co["return_url"]),
      ([{"product_id": "pdt_1", "quantity": 1}], user.id, "user@example.com", BASE + "/pro/return"))
check("still free until it's paid", b.get("/api/billing").json()["pro"], False)

# ---- back from the checkout: Dodo asked directly
sid = new_sub(user.id, "monthly", "user@example.com")
r = b.post("/api/billing/confirm", json={"subscription_id": "sub_999"}, headers=ORIGIN)
check("a made-up subscription id is refused", (r.status_code, b.get("/api/billing").json()["pro"]), (400, False))
r = b.post("/api/billing/confirm", json={"subscription_id": "../products"}, headers=ORIGIN)
check("...and so is anything that isn't an id", r.status_code, 400)
r = o.post("/api/billing/confirm", json={"subscription_id": sid}, headers=ORIGIN)
check("someone else's payment can't make another account Pro", (r.status_code, o.get("/api/billing").json()["pro"]), (400, False))
r = b.post("/api/billing/confirm", json={"subscription_id": sid}, headers=ORIGIN)
st = r.json()
check("a real payment makes the account Pro until the next billing date", (r.status_code, st["plan"], st["renews"], st["period"], round((st["paid_until"] - NOW) / 86400)),
      (200, "pro", True, "monthly", 30))
check("subscribing again while Pro renews is refused", b.post("/api/billing/subscribe", json={"period": "yearly"}, headers=ORIGIN).status_code, 400)

# ---- webhooks (Standard Webhooks signatures)
def hook(kind, data, wid, secret=HOOK_SECRET, stamp=None):
    body = json.dumps({"business_id": "bus_1", "type": kind, "timestamp": iso(time.time()), "data": data}).encode()
    ts = str(int(stamp or time.time()))
    sig = base64.b64encode(hmac.new(secret, f"{wid}.{ts}.".encode() + body, hashlib.sha256).digest()).decode()
    return TestClient(server.app, base_url=BASE).post("/api/public/billing/webhook", content=body,
        headers={"webhook-id": wid, "webhook-timestamp": ts, "webhook-signature": f"v1,{sig}", "content-type": "application/json"})


renewed = dict(dd["subs"][sid], next_billing_date=iso(NOW + 60 * 86400))
r = hook("subscription.renewed", renewed, "msg_1", secret=b"wrong-secret-000000")
check("a webhook without Dodo's signature is refused", r.status_code, 400)
r = hook("subscription.renewed", renewed, "msg_1", stamp=time.time() - 3600)
check("...and so is an old one sent again later", r.status_code, 400)
r = hook("subscription.renewed", renewed, "msg_1")
check("a renewal webhook (no sign-in, from Dodo's servers) moves Pro to the new period", (r.status_code, round((b.get("/api/billing").json()["paid_until"] - NOW) / 86400)), (200, 60))
hook("subscription.renewed", dict(renewed, next_billing_date=iso(NOW + 90 * 86400)), "msg_1")
check("...and the same event sent again changes nothing", round((b.get("/api/billing").json()["paid_until"] - NOW) / 86400), 60)
hook("subscription.on_hold", dict(renewed, status="on_hold", next_billing_date=iso(NOW + 90 * 86400)), "msg_2")
st = b.get("/api/billing").json()
check("a renewal that failed doesn't add time, and stops showing as renewing", (st["status"], round((st["paid_until"] - NOW) / 86400), st["renews"]), ("on_hold", 60, False))
check("...but what was already paid for is kept", st["pro"], True)
check("a webhook about a subscription that isn't ours is accepted and ignored",
      hook("subscription.active", {"subscription_id": "sub_zzz", "status": "active", "next_billing_date": iso(NOW + 99 * 86400), "metadata": {}, "customer": {"email": "nobody@example.com"}}, "msg_3").status_code, 200)

# ---- cancelling
hook("subscription.renewed", dict(renewed, status="active", next_billing_date=iso(NOW + 61 * 86400)), "msg_4")
r = b.post("/api/billing/cancel", headers=ORIGIN)
st = r.json()
check("cancelling stops the next renewal, and Pro stays until the end of what was paid", (r.status_code, st["cancel_at_end"], st["renews"], st["pro"]), (200, True, False, True))
cancel_call = [c for c in dd["calls"] if c[0] == "PATCH"][-1]
check("...asking Dodo to cancel at the next billing date, not now", (cancel_call[1].endswith("/subscriptions/" + sid), cancel_call[2]), (True, {"cancel_at_next_billing_date": True}))
check("...and cancelling twice says there's nothing left to cancel", b.post("/api/billing/cancel", headers=ORIGIN).status_code, 400)

# ---- running out
hook("subscription.cancelled", dict(dd["subs"][sid], status="cancelled"), "msg_5")
with db.engine.begin() as c:
    c.execute(db.subscriptions.update().where(db.subscriptions.c.user_id == user.id).values(paid_until=NOW - 4 * 86400))
check("once what was paid for has run out (and a few days' grace), the account is free again", b.get("/api/billing").json()["plan"], "free")

# ---- a checkout whose account id didn't come through: matched by the buyer's email
eu, e = person("email-only@example.com")
sid_e = new_sub("", "yearly", "Email-Only@example.com", days=365)
hook("subscription.active", dd["subs"][sid_e], "msg_6")
st = e.get("/api/billing").json()
check("a subscription without the account id is matched to the account with the buyer's email", (st["pro"], st["period"], round((st["paid_until"] - NOW) / 86400)), (True, "yearly", 365))

# ---- back from the checkout, in the browser: Pro is on as the page loads
gu, g = person("global@example.com")
from studio import earn  # noqa: E402
earn.set_region(gu.id, "global")
r = g.post("/api/billing/subscribe", json={"period": "monthly"}, headers=ORIGIN)
co = [c for c in dd["calls"] if c[1].endswith("/checkouts")][-1][2]
usd = [p for p in dd["products"] if p["price"]["currency"] == "USD"]
check("someone on the global version pays in dollars: a $9 product (in cents)", (r.json()["currency"], r.json()["amount"], usd[0]["price"]["price"]), ("USD", 9, 900))
check("...and the checkout has a place for a discount code, and a way back", (co["feature_flags"]["allow_discount_code"], co["cancel_url"]), (True, BASE + "/pro"))
sid_g = new_sub(gu.id, "monthly", "global@example.com")
dd["subs"][sid_g]["currency"] = "EUR"   # what Dodo says the currency is doesn't change the one picked
r = g.get(f"/pro/return?subscription_id={sid_g}&status=active")
check("coming back from the checkout turns Pro on as the page loads", (r.status_code, r.headers.get("location"), g.get("/api/billing").json()["pro"]), (303, "/pro?paid=1", True))
r = TestClient(server.app, base_url=BASE, follow_redirects=False).get(f"/pro/return?subscription_id={sid_g}")
check("...someone signed out is asked to sign in first, then comes back here", (r.status_code, "/login?next=" in r.headers.get("location", "")), (303, True))
r = o.get(f"/pro/return?subscription_id={sid_g}&status=active")
check("...and someone else coming back with that id gets nothing", (r.headers.get("location"), o.get("/api/billing").json()["pro"]), ("/pro?pending=1", False))
check("a failed payment comes back to the Pro page saying so", g.get("/pro/return?subscription_id=&status=failed").headers.get("location"), "/pro?failed=1")
r = g.post("/api/billing/portal", headers=ORIGIN)
check("a Pro member gets a link to Dodo's billing page (invoices, card, cancelling)", (r.status_code, r.json()["link"].endswith("/cus_global")), (200, True))
check("...someone who never paid doesn't", o.post("/api/billing/portal", headers=ORIGIN).status_code, 400)
st = g.get("/api/billing").json()
check("the plan says its currency, both price lists, and that the billing page is there", (st["currency"], st["all_prices"]["USD"]["yearly"], st["portal"]), ("USD", 79, True))
dd["subs"][sid_g]["status"] = "cancelled"
hook("subscription.cancelled", dd["subs"][sid_g], "msg_g1")
g.post("/api/billing/subscribe", json={"period": "yearly"}, headers=ORIGIN)
co = [c for c in dd["calls"] if c[1].endswith("/checkouts")][-1][2]
check("subscribing again uses the same Dodo customer, so there's no second one", co["customer"], {"customer_id": "cus_global"})

# ---- a launch offer: only with a code, a text and a real end date; applied at checkout, gone after
config.PRO_OFFER_CODE, config.PRO_OFFER_TEXT, config.PRO_OFFER_ENDS = "LAUNCH", "First month Rs 199", time.strftime("%Y-%m-%d", time.localtime(NOW + 5 * 86400))
o3u, o3 = person("offer@example.com")
o3.post("/api/billing/subscribe", json={"period": "monthly"}, headers=ORIGIN)
co = [c for c in dd["calls"] if c[1].endswith("/checkouts")][-1][2]
pub = TestClient(server.app, base_url=BASE).get("/api/public/pro").json()
check("a launch offer is applied at checkout by itself", co.get("discount_codes"), ["LAUNCH"])
check("...and shown with its end date, but never its code", (pub["offer"]["text"], "code" in pub["offer"]), ("First month Rs 199", False))
config.PRO_OFFER_ENDS = time.strftime("%Y-%m-%d", time.localtime(NOW - 2 * 86400))
check("an offer past its end date isn't shown or applied", (TestClient(server.app, base_url=BASE).get("/api/public/pro").json()["offer"], billing.offer()), (None, None))
config.PRO_OFFER_TEXT = ""
config.PRO_OFFER_ENDS = time.strftime("%Y-%m-%d", time.localtime(NOW + 5 * 86400))
check("...nor one without a text", billing.offer(), None)
config.PRO_OFFER_CODE = config.PRO_OFFER_TEXT = config.PRO_OFFER_ENDS = ""

# ---- Pro given by an admin
check("a normal account can't give Pro", b.post("/api/admin/billing/grant", json={"uid": other.id, "days": 30}, headers=ORIGIN).status_code, 404)
r = a.post("/api/admin/billing/grant", json={"uid": other.id, "days": 30, "note": "Approved clipper"}, headers=ORIGIN)
check("an admin gives an approved clipper Pro for 30 days", (r.status_code, o.get("/api/billing").json()["pro"]), (200, True))
a.post("/api/admin/billing/grant", json={"uid": other.id, "days": 0}, headers=ORIGIN)
check("...and can take it back", o.get("/api/billing").json()["pro"], False)

# ---- the admin's check
ch = a.get("/api/admin/billing/check").json()
check("the admin can check payments: key set and working, webhook secret set, test mode, the webhook address",
      (ch["keys_work"], ch["webhook_secret_set"], ch["mode"], ch["webhook_url"]), (True, True, "test", BASE + "/api/public/billing/webhook"))
check("...and nobody else can", b.get("/api/admin/billing/check").status_code, 404)
txt = a.get("/api/admin/billing/check").text
check("...and it never shows the secrets", KEY not in txt and "whsec_" not in txt)
check("...and says whether licences can be signed, and whether the app has the key", set(ch["licences"]), {"ready", "public_key", "app_has_key", "locks_on"})
check("test mode talks to Dodo's test server", billing.api(), "https://test.dodopayments.com")

# ---- the product is made once
b2u, b2 = person("second@example.com")
b2.post("/api/billing/subscribe", json={"period": "monthly"}, headers=ORIGIN)
check("the Dodo product is made once and then reused (one per price: Rs monthly, $ monthly, $ yearly)", len([p for p in dd["products"] if p["price"]["currency"] == "INR" and p["price"]["payment_frequency_interval"] == "Month"]), 1)
# ---- a product named in the settings for the old price is never used after a price change
config.DODO_PRODUCT_MONTHLY, dd["named_price"] = "pdt_named", 49900          # made for ₹499; the page now says ₹199
billing._named_seen.clear()
check("a named product still at the old price isn't used: checkout charges what the page shows",
      billing._product_id("monthly", "INR") != "pdt_named" and billing._product_id("monthly", "INR").startswith("pdt_"))
dd["named_price"] = 19900
billing._named_seen.clear()
check("...one at the new price is used", billing._product_id("monthly", "INR"), "pdt_named")
config.DODO_PRODUCT_MONTHLY = ""
# ---- the launch offer in India: the launch price for the first N people who pay, counted for real, then the price after
billing._LAUNCH.clear()
L = billing.launch()
check("the launch offer is on, for 100 spots, at ₹199 / ₹1,499, then ₹299 / ₹2,499",
      (L["on"], L["spots"], L["price"], L["after"]), (True, 100, {"monthly": 199, "yearly": 1499}, {"monthly": 299, "yearly": 2499}))
taken0 = L["taken"]
check("the spots taken are the people who really paid in rupees (not grants)", taken0, lambda n: 0 <= n < 100)
config.PRO_LAUNCH_SPOTS = taken0 + 2
billing._LAUNCH.clear()
check("with spots left, new people pay the launch price", billing.price("monthly", "INR"), 199)
for i in range(2):
    pu, _ = person(f"paid{i}@example.com")
    billing._save(pu.id, paid_until=NOW + 86400 * 30, status="active", currency="INR")
gu, _ = person("granted@example.com")
billing.grant(gu.id, 30, note="Approved clipper")
billing._LAUNCH.clear()
L = billing.launch()
check("once every spot is paid for, the offer ends (a free grant didn't take one)", (L["on"], L["left"], L["taken"]), (False, 0, taken0 + 2))
check("...and new people pay the price after it, monthly and yearly", (billing.price("monthly", "INR"), billing.price("yearly", "INR")), (299, 2499))
check("...which the website shows", billing.prices()["INR"], {"monthly": 299, "yearly": 2499})
check("dollar prices don't change with the Indian launch", billing.price("monthly", "USD"), 9)
pub = TestClient(server.app, base_url=BASE).get("/api/public/pro").json()
check("the public Pro page is told the launch offer, with the real spots", (pub["launch"]["on"], pub["launch"]["spots"]), (False, taken0 + 2))
config.PRO_LAUNCH_SPOTS = 100
billing._LAUNCH.clear()
# ---- deleting an account with a renewing plan cancels it at Dodo right away
from studio import account  # noqa: E402
sid2 = new_sub(b2u.id, "monthly", "second@example.com")
billing._apply(b2u.id, dd["subs"][sid2], paid=True)
account.delete_account(b2u.id)
last = [c for c in dd["calls"] if c[0] == "PATCH" and c[1].endswith("/" + sid2)]
check("deleting an account cancels its renewing Pro at once, so it's never charged again", bool(last) and last[-1][2] == {"status": "cancelled"})
print(f"  {len(fails)} failed" if fails else "  ALL PASSED")
sys.exit(1 if fails else 0)
