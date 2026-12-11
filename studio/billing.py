# Copyright (c) 2026 ClipKontrast. All rights reserved. Not covered by the MIT License: see LICENSE-PRO.
"""ClipKontrast Pro: paid monthly or yearly through Dodo Payments subscriptions.

Dodo Payments is the merchant of record: it takes the payment (cards, UPI and wallets, from India or anywhere else),
charges the right tax for the buyer's country, and pays out to the business.

How a payment goes:
  1. Signed in on clipkontrast.com, the person picks monthly or yearly. subscribe() asks Dodo for a checkout session
     for the matching product, carrying the account's id, and hands the browser only the checkout page's address.
  2. Dodo's own checkout page takes the payment and sends the person back to the site with the subscription's id.
     confirm() asks Dodo itself about that subscription and only counts it when it is for this account, so nothing
     the browser says is trusted.
  3. Every renewal, failed payment, cancellation and so on reaches webhook() from Dodo, signed with the webhook secret
     (the Standard Webhooks scheme). A webhook whose signature doesn't match, or that is old, is refused, and each
     event is handled once (Dodo can send the same one again).

Pro lasts until what has been paid for runs out (paid_until). Cancelling stops the next renewal, and Pro stays until
the end of the period already paid. An admin can also give Pro for free (granted_until), for approved clippers.

The products (₹199 a month, ₹1,499 a year by default) are made in Dodo once, by this code, the first time someone
subscribes, and remembered in billing.json; or made in Dodo's dashboard and named in the settings."""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import threading
import time
from datetime import datetime

import httpx
import sqlalchemy as sa

from . import config, db

APIS = {"live": "https://live.dodopayments.com", "test": "https://test.dodopayments.com"}
PERIODS = {"monthly": "Month", "yearly": "Year"}       # Dodo's billing interval for each
DAY = 86400
GRACE = 3 * DAY            # a renewal that is a little late (a bank or UPI mandate can take a day or two) doesn't cut Pro off
TOLERANCE = 5 * 60         # a webhook older (or newer) than this is refused, so an old one can't be sent again
RENEWING = ("active",)                                        # charged, and will be charged again
LIVE = ("active", "on_hold", "past_due", "paused", "pending")   # still exists at Dodo (could still be charged)
_lock = threading.Lock()


class BillingError(Exception):
    pass


def api() -> str:
    return APIS[config.DODO_MODE]


def ready() -> bool:
    """Is Dodo Payments set up on this server (an API key)?"""
    return bool(config.dodo_api_key())


CURRENCIES = ("INR", "USD")


_LAUNCH: dict = {}


def launch() -> dict:
    """The launch offer in India, counted for real: the launch price is for the first PRO_LAUNCH_SPOTS people who have
    paid in rupees (an admin's grant or Pro from a payout doesn't take a spot). Read again at most every 20 seconds."""
    spots = config.PRO_LAUNCH_SPOTS
    if _LAUNCH and time.time() - _LAUNCH["at"] < 20 and _LAUNCH["v"]["spots"] == spots:
        return _LAUNCH["v"]
    taken = 0
    if spots > 0:
        s = db.subscriptions.c
        with db.engine.connect() as c:
            taken = int(c.execute(sa.select(sa.func.count()).select_from(db.subscriptions)
                                  .where(s.paid_until > 0, s.currency == "INR")).scalar() or 0)
    v = {"on": spots > 0 and taken < spots, "spots": spots, "taken": min(taken, spots), "left": max(0, spots - taken),
         "price": {"monthly": config.PRO_PRICE_MONTHLY, "yearly": config.PRO_PRICE_YEARLY},
         "after": {"monthly": config.PRO_PRICE_MONTHLY_AFTER, "yearly": config.PRO_PRICE_YEARLY_AFTER}}
    _LAUNCH.update(at=time.time(), v=v)
    return v


def price(period: str, currency: str = "INR") -> int:
    """Pro's price in whole rupees (India) or dollars (everyone else). In India: the launch price while spots are left,
    then the price after it (people who joined at the launch price keep it)."""
    if currency == "USD":
        return config.PRO_PRICE_YEARLY_USD if period == "yearly" else config.PRO_PRICE_MONTHLY_USD
    L = launch()
    if L["spots"] > 0 and not L["on"]:
        return config.PRO_PRICE_YEARLY_AFTER if period == "yearly" else config.PRO_PRICE_MONTHLY_AFTER
    return config.PRO_PRICE_YEARLY if period == "yearly" else config.PRO_PRICE_MONTHLY


def offer() -> dict | None:
    """The launch offer while it lasts: {code, text, ends (seconds)}; None when there isn't one, or it has ended."""
    if not (config.PRO_OFFER_CODE and config.PRO_OFFER_TEXT and config.PRO_OFFER_ENDS):
        return None
    try:
        ends = datetime.strptime(config.PRO_OFFER_ENDS, "%Y-%m-%d").timestamp() + 86400 - 1     # through the end of that day
    except ValueError:
        return None
    return {"code": config.PRO_OFFER_CODE, "text": config.PRO_OFFER_TEXT, "ends": ends} if ends > time.time() else None


def prices() -> dict:
    return {"INR": {"monthly": price("monthly", "INR"), "yearly": price("yearly", "INR")},
            "USD": {"monthly": config.PRO_PRICE_MONTHLY_USD, "yearly": config.PRO_PRICE_YEARLY_USD}}


# ---------------------------------------------------------------- talking to Dodo
def _dodo(method: str, path: str, body: dict | None = None) -> dict:
    if not ready():
        raise BillingError("Payments aren't set up on this server yet.")
    try:
        r = httpx.request(method, api() + path, json=body, timeout=30,
                          headers={"Authorization": f"Bearer {config.dodo_api_key()}", "Content-Type": "application/json"})
    except httpx.HTTPError as e:
        raise BillingError("Couldn't reach the payment service. Try again in a minute.") from e
    try:
        data = r.json()
    except ValueError:
        data = {}
    if r.status_code >= 400:
        why = str((data.get("message") or data.get("code") or "") if isinstance(data, dict) else "").strip()
        raise BillingError(f"The payment service said no{': ' + why[:200] if why else ''}.")
    return data if isinstance(data, dict) else {"items": data}


def _plans_file():
    return config.DATA_DIR / "billing.json"


_named_seen: dict = {}


def _named_price_ok(pid: str, paise: int) -> bool:
    """Is a product named in the settings still for the price on the website? After a price change it isn't: checkout
    would charge the old price while the page shows the new one, so a product for the new price is used instead.
    When Dodo can't be asked, the named product is trusted, as before."""
    key = (pid, paise)
    if key not in _named_seen:
        try:
            got = (_dodo("GET", f"/products/{pid}").get("price") or {}).get("price")
            _named_seen[key] = got is None or int(got) == int(paise)
        except Exception:  # noqa: BLE001
            return True
    return _named_seen[key]


def _product_id(period: str, currency: str = "INR") -> str:
    """The Dodo product for this period, currency and price: named in the settings (rupee products), or made once and
    remembered (a new price makes a new product)."""
    named = (config.DODO_PRODUCT_YEARLY if period == "yearly" else config.DODO_PRODUCT_MONTHLY) if currency == "INR" else ""
    amount = price(period, currency)
    if named and _named_price_ok(named, amount * 100):
        return named
    key = f"dodo:{config.DODO_MODE}:{period}:{currency}:{amount}"
    with _lock:
        try:
            saved = json.loads(_plans_file().read_text(encoding="utf-8"))
        except (OSError, ValueError):
            saved = {}
        if saved.get(key):
            return saved[key]
        prod = _dodo("POST", "/products", {
            "name": f"ClipKontrast Pro ({period})", "tax_category": "saas",
            "description": "ClipKontrast Pro: the AI clip studio, every feature, no watermark",
            "price": {"type": "recurring_price", "currency": currency, "price": amount * 100,         # in paise or cents
                      "payment_frequency_count": 1, "payment_frequency_interval": PERIODS[period],
                      "subscription_period_count": 20, "subscription_period_interval": "Year",       # renews until cancelled
                      "discount": 0, "purchasing_power_parity": False, "tax_inclusive": True}})
        pid = prod.get("product_id") or prod.get("id")
        if not pid:
            raise BillingError("The payment service didn't make the product. Try again in a minute.")
        saved[key] = pid
        tmp = _plans_file().with_suffix(".tmp")
        tmp.write_text(json.dumps(saved, indent=1), encoding="utf-8")
        tmp.replace(_plans_file())
        return pid


def _when(v) -> float:
    """A date from Dodo (ISO 8601, like 2026-12-30T10:00:00Z) as seconds; 0 when missing or unreadable."""
    if not v:
        return 0.0
    try:
        return datetime.fromisoformat(str(v).replace("Z", "+00:00")).timestamp()
    except ValueError:
        return 0.0


# ---------------------------------------------------------------- what someone has
def _row(c, uid: str):
    return c.execute(sa.select(db.subscriptions).where(db.subscriptions.c.user_id == uid)).first()


def status(uid: str) -> dict:
    """What this person's plan is, for their account page and the app."""
    with db.engine.connect() as c:
        r = _row(c, uid)
    now = time.time()
    paid = float(r.paid_until or 0) if r else 0.0
    granted = float(r.granted_until or 0) if r else 0.0
    if not config.PRO_TRIAL and r and "thank-you trial" in (r.grant_note or "").lower():
        granted = 0.0                            # the thank-you trial has ended for everyone, claimed or not
    pro = paid + GRACE > now or granted > now
    return {"plan": "pro" if pro else "free", "pro": pro,
            "period": r.period if r and paid else None, "status": r.status if r else "none",
            "paid_until": paid or None, "granted_until": granted if granted > now else None,
            "renews": bool(r and r.status in RENEWING and not r.cancel_at_end and paid > now),
            # the 3-day thank-you trial (or other free Pro an admin gave): Pro now, but nothing paid, so Pro can be bought
            "trial": bool(granted > now and "trial" in (r.grant_note or "").lower()) if r else False,
            "cancel_at_end": bool(r and r.cancel_at_end),
            "prices": {"monthly": price("monthly", "INR"), "yearly": price("yearly", "INR")}, "all_prices": prices(), "launch": launch(),
            "currency": (r.currency if r and r.currency in CURRENCIES else "INR"), "portal": bool(r and r.customer_id), "ready": ready()}


def is_pro(uid: str) -> bool:
    return bool(uid) and status(uid)["pro"]


def _save(uid: str, **values):
    values["updated_at"] = time.time()
    with db.engine.begin() as c:
        if _row(c, uid):
            c.execute(db.subscriptions.update().where(db.subscriptions.c.user_id == uid).values(**values))
        else:
            c.execute(db.subscriptions.insert().values(user_id=uid, created_at=values["updated_at"], **values))


# ---------------------------------------------------------------- starting and checking a payment
def subscribe(uid: str, period: str, email: str = "", name: str = "", currency: str = "INR") -> dict:
    """A Dodo checkout page for this person: the browser goes there to pay, and comes back to /pro/return."""
    if period not in PERIODS:
        raise BillingError("Pick monthly or yearly.")
    currency = currency if currency in CURRENCIES else "INR"
    if status(uid)["renews"]:
        raise BillingError("You already have ClipKontrast Pro. It renews by itself.")
    with db.engine.connect() as c:
        r = _row(c, uid)
    body = {"product_cart": [{"product_id": _product_id(period, currency), "quantity": 1}],
            "return_url": config.PUBLIC_URL + "/pro/return",
            "cancel_url": config.PUBLIC_URL + "/pro",
            "metadata": {"user_id": uid, "period": period},
            "customization": {"theme": "dark"},
            "feature_flags": {"allow_discount_code": True}}          # launch offers: codes made in Dodo's dashboard
    if offer():
        body["discount_codes"] = [offer()["code"]]                  # the launch offer, applied by itself
    if r and r.customer_id:
        body["customer"] = {"customer_id": r.customer_id}           # the same Dodo customer as last time
    elif email:
        body["customer"] = {"email": email, "name": name or email.split("@")[0]}
    s = _dodo("POST", "/checkouts", body)
    if not s.get("checkout_url"):
        raise BillingError("The payment service didn't open a checkout. Try again in a minute.")
    with db.engine.connect() as c:
        r = _row(c, uid)
    if not r or r.status not in LIVE:          # an older, still-live plan keeps its record until it ends
        _save(uid, period=period, status="created", cancel_at_end=False, currency=currency)
    return {"checkout_url": s["checkout_url"], "session_id": s.get("session_id"), "period": period,
            "amount": price(period, currency), "currency": currency, "name": "ClipKontrast Pro"}


PAID_EVENTS = ("subscription.active", "subscription.renewed")


def _owner(sub: dict) -> str:
    """Which of our accounts a Dodo subscription belongs to: the one it was started from (its id, kept with us, or the
    account id the checkout carried), else the account with the buyer's email. "" when none."""
    sid = str(sub.get("subscription_id") or "")
    with db.engine.connect() as c:
        r = c.execute(sa.select(db.subscriptions.c.user_id).where(db.subscriptions.c.sub_id == sid)).first() if sid else None
        if r:
            return r.user_id
        cust = str((sub.get("customer") or {}).get("customer_id") or "")
        r = c.execute(sa.select(db.subscriptions.c.user_id).where(db.subscriptions.c.customer_id == cust)).first() if cust else None
        if r:
            return r.user_id                       # the same Dodo customer as before
        uid = str((sub.get("metadata") or {}).get("user_id") or "")
        if uid and c.execute(sa.select(db.users.c.id).where(db.users.c.id == uid)).first():
            return uid
        email = str((sub.get("customer") or {}).get("email") or "").strip().lower()
        if email:
            rows = c.execute(sa.select(db.users.c.id).where(sa.func.lower(db.users.c.email) == email)).fetchall()
            if len(rows) == 1:
                return rows[0].id
    return ""


def _apply(uid: str, sub: dict, paid: bool):
    """Write down what Dodo says about a subscription: its status, whether it stops at the end of the period, and
    (when `paid`: a charge went through, or Dodo was asked directly and says it's active) what has been paid until.
    A failed renewal never moves paid_until forward."""
    st = str(sub.get("status") or "none")[:16]
    with db.engine.connect() as c:
        r = _row(c, uid)
    until = float(r.paid_until or 0) if r else 0.0
    if paid and st == "active":
        until = max(until, _when(sub.get("next_billing_date")))
    values = {"status": st, "paid_until": until, "cancel_at_end": bool(sub.get("cancel_at_next_billing_date")) and st in LIVE}
    if sub.get("subscription_id"):
        values["sub_id"] = str(sub["subscription_id"])[:40]
    period = (sub.get("metadata") or {}).get("period") or {"Year": "yearly", "Month": "monthly"}.get(sub.get("payment_frequency_interval"))
    if period in PERIODS:
        values["period"] = period
    cust = str((sub.get("customer") or {}).get("customer_id") or "")[:40]
    if cust:
        values["customer_id"] = cust
    # (the currency is the one picked at checkout: Dodo's subscription can report another, e.g. USD for a rupee payment)
    _save(uid, **values)


def confirm(uid: str, subscription_id: str) -> dict:
    """Back from Dodo's checkout with a subscription id: Dodo is asked about it directly, and it only counts when it's
    for this account."""
    sid = str(subscription_id or "").strip()
    if not sid or len(sid) > 40 or not sid.replace("_", "").isalnum():
        raise BillingError("That payment isn't for your account.")
    sub = _dodo("GET", f"/subscriptions/{sid}")
    if _owner(sub) != uid:
        raise BillingError("That payment isn't for your account.")
    _apply(uid, sub, paid=True)
    return status(uid)


def cancel(uid: str) -> dict:
    """Stop the next renewal. Pro stays until the end of what was paid for."""
    with db.engine.connect() as c:
        r = _row(c, uid)
    if not r or not r.sub_id or r.status not in LIVE or r.cancel_at_end:
        raise BillingError("There's no renewing plan to cancel.")
    sub = _dodo("PATCH", f"/subscriptions/{r.sub_id}", {"cancel_at_next_billing_date": True})
    _save(uid, cancel_at_end=True)
    if sub.get("subscription_id"):
        _apply(uid, sub, paid=False)
    return status(uid)


def portal(uid: str, return_url: str = "") -> dict:
    """A link to Dodo's billing portal for this person: invoices, the card or UPI on file, cancelling."""
    with db.engine.connect() as c:
        r = _row(c, uid)
    if not r or not r.customer_id:
        raise BillingError("There's no ClipKontrast Pro plan on this account yet.")
    from urllib.parse import urlencode
    q = urlencode({"return_url": return_url or config.PUBLIC_URL + "/pro", "send_email": "false"})
    out = _dodo("POST", f"/customers/{r.customer_id}/customer-portal/session?{q}")
    if not out.get("link"):
        raise BillingError("The payment service didn't open the billing page. Try again in a minute.")
    return {"link": out["link"]}


def end_for_deleted_account(uid: str):
    """An account is being deleted: its renewing plan is cancelled right away, so Dodo never charges it again.
    Raises BillingError when Dodo can't be reached, so the account isn't deleted with a plan still renewing."""
    with db.engine.connect() as c:
        r = _row(c, uid)
    if r and r.sub_id and r.status in LIVE:
        if ready():
            _dodo("PATCH", f"/subscriptions/{r.sub_id}", {"status": "cancelled"})
        else:
            raise BillingError("This account has a renewing ClipKontrast Pro plan. Cancel it first, then delete the account.")


# ---------------------------------------------------------------- what Dodo tells us by itself
def _signed(secret: str, msg_id: str, stamp: str, body: bytes, signatures: str) -> bool:
    """The Standard Webhooks check Dodo uses: HMAC-SHA256 of "id.timestamp.body" with the secret (base64 after
    "whsec_"), sent as one or more "v1,<base64>" separated by spaces; and the timestamp must be recent."""
    try:
        key = base64.b64decode(secret.split("_", 1)[1] if secret.startswith("whsec_") else secret)
        if abs(time.time() - int(stamp)) > TOLERANCE:
            return False
    except (ValueError, TypeError):
        return False
    want = base64.b64encode(hmac.new(key, f"{msg_id}.{stamp}.".encode() + body, hashlib.sha256).digest()).decode()
    for sig in str(signatures or "").split():
        ver, _, value = sig.partition(",")
        if ver == "v1" and hmac.compare_digest(want, value):
            return True
    return False


def webhook(body: bytes, msg_id: str, stamp: str, signatures: str) -> bool:
    """A webhook from Dodo. False (refused) when its signature doesn't match. True when handled, or already was."""
    secret = config.dodo_webhook_secret()
    if not secret or not msg_id or not _signed(secret, msg_id, stamp, body, signatures):
        return False
    try:
        data = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        return False
    kind = str(data.get("type") or "")[:60]
    sub = data.get("data") if isinstance(data.get("data"), dict) else {}
    eid = str(msg_id)[:64]
    with db.engine.begin() as c:
        if c.execute(sa.select(db.billing_events.c.id).where(db.billing_events.c.id == eid)).first():
            return True                                   # sent again: already done
        c.execute(db.billing_events.insert().values(id=eid, kind=kind, sub_id=str(sub.get("subscription_id") or "")[:40], received_at=time.time()))
    if not kind.startswith("subscription.") or not sub.get("subscription_id"):
        return True
    uid = _owner(sub)
    if not uid:
        return True                                       # not one of ours (or the account was deleted)
    _apply(uid, sub, paid=kind in PAID_EVENTS)
    return True


def check() -> dict:
    """For the admin: is Dodo's API key set and working, and is the webhook secret set? Asks Dodo for one product."""
    out = {"key_set": bool(config.dodo_api_key()), "webhook_secret_set": bool(config.dodo_webhook_secret()),
           "mode": config.DODO_MODE, "webhook_url": config.PUBLIC_URL + "/api/public/billing/webhook",
           "keys_work": False, "problem": ""}
    if not ready():
        out["problem"] = "Add CLIPKONTRAST_DODO_API_KEY to the server's .env (and CLIPKONTRAST_DODO_MODE=test for test mode)."
        return out
    try:
        _dodo("GET", "/products?page_size=1")
        out["keys_work"] = True
    except BillingError as e:
        out["problem"] = str(e)
    if out["keys_work"] and not out["webhook_secret_set"]:
        out["problem"] = "The key works. Add CLIPKONTRAST_DODO_WEBHOOK_SECRET too: the signing secret of the webhook in Dodo's dashboard."
    return out


# ---------------------------------------------------------------- Pro given by an admin
def grant(uid: str, days: int, note: str = "") -> dict:
    """Pro for free for `days` days from now (0 takes it away). For approved clippers and the like."""
    days = max(0, min(int(days), 3660))
    _save(uid, granted_until=time.time() + days * DAY if days else 0.0, grant_note=str(note or "")[:200])
    return status(uid)
