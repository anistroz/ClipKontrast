"""ClipKontrast Pro: paid monthly or yearly through Razorpay subscriptions.

How a payment goes:
  1. Signed in on clipkontrast.com, the person picks monthly or yearly. subscribe() asks Razorpay for a subscription
     on the matching plan and hands the browser only its id and the public key id (never the secret).
  2. Razorpay's own checkout takes the payment (UPI, card, netbanking). Its answer comes back to verify(), which
     checks Razorpay's signature on it and then asks Razorpay itself what was paid, so nothing the browser says is
     trusted.
  3. Every renewal, failed payment, cancellation and so on reaches webhook() from Razorpay, signed with the webhook
     secret. A webhook whose signature doesn't match is refused, and each event is handled once (Razorpay can send
     the same one again).

Pro lasts until what has been paid for runs out (paid_until). Cancelling stops the next renewal, and Pro stays until
the end of the period already paid. An admin can also give Pro for free (granted_until), for approved clippers.

The plans (₹499 a month, ₹3,999 a year by default) are made in Razorpay once, by this code, the first time someone
subscribes, and remembered in billing.json."""
from __future__ import annotations

import hashlib
import hmac
import json
import threading
import time

import httpx
import sqlalchemy as sa

from . import config, db

API = "https://api.razorpay.com/v1"
PERIODS = {"monthly": ("monthly", 1, 120), "yearly": ("yearly", 1, 10)}   # Razorpay period, interval, how many renewals at most
DAY = 86400
GRACE = 3 * DAY            # a renewal that is a little late (UPI mandates can take a day or two) doesn't cut Pro off
_lock = threading.Lock()


class BillingError(Exception):
    pass


def ready() -> bool:
    """Is Razorpay set up on this server (key id and secret)?"""
    return bool(config.RAZORPAY_KEY_ID and config.razorpay_secret())


def price(period: str) -> int:
    return config.PRO_PRICE_YEARLY if period == "yearly" else config.PRO_PRICE_MONTHLY


# ---------------------------------------------------------------- talking to Razorpay
def _rzp(method: str, path: str, body: dict | None = None) -> dict:
    if not ready():
        raise BillingError("Payments aren't set up on this server yet.")
    try:
        r = httpx.request(method, API + path, json=body, auth=(config.RAZORPAY_KEY_ID, config.razorpay_secret()), timeout=30)
    except httpx.HTTPError as e:
        raise BillingError("Couldn't reach Razorpay. Try again in a minute.") from e
    try:
        data = r.json()
    except ValueError:
        data = {}
    if r.status_code >= 400:
        why = ((data.get("error") or {}).get("description") or "").strip()
        raise BillingError(f"Razorpay said no{': ' + why[:200] if why else ''}.")
    return data


def _plans_file():
    return config.DATA_DIR / "billing.json"


def _plan_id(period: str) -> str:
    """The Razorpay plan for this period and price: made once, then remembered (a new price makes a new plan)."""
    key = f"{period}:{price(period)}"
    with _lock:
        try:
            saved = json.loads(_plans_file().read_text(encoding="utf-8"))
        except (OSError, ValueError):
            saved = {}
        if saved.get(key):
            return saved[key]
        rp, interval, _n = PERIODS[period]
        plan = _rzp("POST", "/plans", {"period": rp, "interval": interval, "item": {
            "name": f"ClipKontrast Pro ({period})", "amount": price(period) * 100, "currency": "INR",
            "description": "ClipKontrast Pro: the AI clip studio, every feature, no watermark"}})
        saved[key] = plan["id"]
        tmp = _plans_file().with_suffix(".tmp")
        tmp.write_text(json.dumps(saved, indent=1), encoding="utf-8")
        tmp.replace(_plans_file())
        return plan["id"]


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
    pro = paid + GRACE > now or granted > now
    return {"plan": "pro" if pro else "free", "pro": pro,
            "period": r.period if r and paid else None, "status": r.status if r else "none",
            "paid_until": paid or None, "granted_until": granted if granted > now else None,
            "renews": bool(r and r.status in ("active", "authenticated", "pending") and not r.cancel_at_end and paid > now),
            "cancel_at_end": bool(r and r.cancel_at_end),
            "prices": {"monthly": config.PRO_PRICE_MONTHLY, "yearly": config.PRO_PRICE_YEARLY}, "ready": ready()}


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
def subscribe(uid: str, period: str, email: str = "", name: str = "") -> dict:
    """A new Razorpay subscription for this person, for the browser to open Razorpay's checkout with."""
    if period not in PERIODS:
        raise BillingError("Pick monthly or yearly.")
    st = status(uid)
    if st["renews"]:
        raise BillingError("You already have ClipKontrast Pro. It renews by itself.")
    sub = _rzp("POST", "/subscriptions", {"plan_id": _plan_id(period), "total_count": PERIODS[period][2],
                                          "customer_notify": 1, "notes": {"user_id": uid, "period": period}})
    _save(uid, period=period, sub_id=sub["id"], status=sub.get("status") or "created", cancel_at_end=False)
    return {"key_id": config.RAZORPAY_KEY_ID, "subscription_id": sub["id"], "period": period, "amount": price(period),
            "name": "ClipKontrast Pro", "prefill": {"email": email, "name": name}}


def _signed(secret: str, message: bytes, signature: str) -> bool:
    want = hmac.new(secret.encode(), message, hashlib.sha256).hexdigest()
    return bool(signature) and hmac.compare_digest(want, str(signature))


PAID_EVENTS = ("subscription.activated", "subscription.charged", "subscription.resumed")


def _apply(uid: str, sub: dict, paid: bool):
    """Write down what Razorpay says about a subscription: its status, and (when `paid`: a charge went through, or
    Razorpay was asked directly) what has been paid until. A failed renewal never moves paid_until forward."""
    end = float(sub.get("current_end") or 0)
    with db.engine.connect() as c:
        r = _row(c, uid)
    until = float(r.paid_until or 0) if r else 0.0
    if paid and int(sub.get("paid_count") or 0) > 0 and sub.get("status") in ("active", "authenticated", "cancelled", "completed"):
        until = max(until, end)
    values = {"status": str(sub.get("status") or "none")[:16], "paid_until": until}
    if sub.get("id"):
        values["sub_id"] = sub["id"]
    if sub.get("status") in ("cancelled", "completed", "expired"):
        values["cancel_at_end"] = False
    _save(uid, **values)


def verify(uid: str, payment_id: str, subscription_id: str, signature: str) -> dict:
    """The answer Razorpay's checkout gave the browser. Its signature is checked, then Razorpay is asked directly."""
    with db.engine.connect() as c:
        r = _row(c, uid)
    if not r or r.sub_id != subscription_id:
        raise BillingError("That payment isn't for your account.")
    if not _signed(config.razorpay_secret(), f"{payment_id}|{subscription_id}".encode(), signature):
        raise BillingError("That payment couldn't be checked. If money was taken, it will show up here within a few minutes.")
    _apply(uid, _rzp("GET", f"/subscriptions/{subscription_id}"), paid=True)
    return status(uid)


def cancel(uid: str) -> dict:
    """Stop the next renewal. Pro stays until the end of what was paid for."""
    with db.engine.connect() as c:
        r = _row(c, uid)
    if not r or not r.sub_id or r.status not in ("active", "authenticated", "pending"):
        raise BillingError("There's no renewing plan to cancel.")
    sub = _rzp("POST", f"/subscriptions/{r.sub_id}/cancel", {"cancel_at_cycle_end": 1})
    _save(uid, cancel_at_end=True)
    _apply(uid, sub, paid=False)
    return status(uid)


def end_for_deleted_account(uid: str):
    """An account is being deleted: its renewing plan is cancelled right away, so Razorpay never charges it again.
    Raises BillingError when Razorpay can't be reached, so the account isn't deleted with a plan still renewing."""
    with db.engine.connect() as c:
        r = _row(c, uid)
    if r and r.sub_id and r.status in ("created", "authenticated", "active", "pending", "halted", "paused"):
        if ready():
            _rzp("POST", f"/subscriptions/{r.sub_id}/cancel", {"cancel_at_cycle_end": 0})
        else:
            raise BillingError("This account has a renewing ClipKontrast Pro plan. Cancel it first, then delete the account.")


# ---------------------------------------------------------------- what Razorpay tells us by itself
def webhook(body: bytes, signature: str, event_id: str = "") -> bool:
    """A webhook from Razorpay. False (refused) when its signature doesn't match. True when handled, or already was."""
    secret = config.razorpay_webhook_secret()
    if not secret or not _signed(secret, body, signature):
        return False
    try:
        data = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        return False
    kind = str(data.get("event") or "")[:60]
    sub = ((data.get("payload") or {}).get("subscription") or {}).get("entity") or {}
    eid = (event_id or f"{kind}:{sub.get('id')}:{data.get('created_at')}")[:64]
    with db.engine.begin() as c:
        if c.execute(sa.select(db.billing_events.c.id).where(db.billing_events.c.id == eid)).first():
            return True                                   # sent again: already done
        c.execute(db.billing_events.insert().values(id=eid, kind=kind, sub_id=str(sub.get("id") or "")[:40], received_at=time.time()))
    if not kind.startswith("subscription.") or not sub.get("id"):
        return True
    with db.engine.connect() as c:
        r = c.execute(sa.select(db.subscriptions.c.user_id).where(db.subscriptions.c.sub_id == sub["id"])).first()
        uid = r.user_id if r else str((sub.get("notes") or {}).get("user_id") or "")
        known = bool(uid) and c.execute(sa.select(db.users.c.id).where(db.users.c.id == uid)).first()
    if not known:
        return True                                       # not one of ours (or the account was deleted)
    _apply(uid, sub, paid=kind in PAID_EVENTS)
    return True


def check() -> dict:
    """For the admin: are Razorpay's keys and webhook secret set, and do the keys work? Asks Razorpay for one plan."""
    out = {"key_id_set": bool(config.RAZORPAY_KEY_ID), "secret_set": bool(config.razorpay_secret()),
           "webhook_secret_set": bool(config.razorpay_webhook_secret()),
           "mode": "live" if config.RAZORPAY_KEY_ID.startswith("rzp_live_") else "test" if config.RAZORPAY_KEY_ID.startswith("rzp_test_") else "unknown",
           "webhook_url": config.PUBLIC_URL + "/api/public/billing/webhook", "keys_work": False, "problem": ""}
    if not ready():
        out["problem"] = "Add CLIPKONTRAST_RAZORPAY_KEY_ID and CLIPKONTRAST_RAZORPAY_KEY_SECRET to the server's .env."
        return out
    try:
        _rzp("GET", "/plans?count=1")
        out["keys_work"] = True
    except BillingError as e:
        out["problem"] = str(e)
    if out["keys_work"] and not out["webhook_secret_set"]:
        out["problem"] = "Keys work. Add CLIPKONTRAST_RAZORPAY_WEBHOOK_SECRET too, the same secret as the webhook in Razorpay."
    return out


# ---------------------------------------------------------------- Pro given by an admin
def grant(uid: str, days: int, note: str = "") -> dict:
    """Pro for free for `days` days from now (0 takes it away). For approved clippers and the like."""
    days = max(0, min(int(days), 3660))
    _save(uid, granted_until=time.time() + days * DAY if days else 0.0, grant_note=str(note or "")[:200])
    return status(uid)
