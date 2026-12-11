# Copyright (c) 2026 ClipKontrast. All rights reserved. Not covered by the MIT License: see LICENSE-PRO.
"""ClipKontrast Pro licences, given out by the website (clipkontrast.com) to the ClipKontrast app on people's computers.

Signing in the app (like a TV signs in to an account):
  1. The app asks for a link: start(). It gets a secret polling code (kept by the app) and a short code for the person,
     like ABCD-2345, and opens clipkontrast.com/link?code=ABCD-2345 in the browser.
  2. Signed in on the website, the person checks the code matches the one in the app and approves it: approve().
  3. The app, asking every few seconds with its secret code (poll()), then gets its own sign-in token, once. Only a
     hash of the token is stored here, and an account can be signed in on at most MAX_DEVICES computers.

The licence: with its token, the app asks for a licence (issue()): a few lines saying which account, which Pro features
and until when, for this one computer, signed with the website's private key (Ed25519). The app checks the signature
with the public key built into it, so a licence can't be written or changed by anyone else, and a licence copied to
another computer doesn't match it. Licences last LICENSE_DAYS, so the app keeps asking for a fresh one while it is
online: a plan that ends, or a computer removed from the account, stops being Pro within hours, and the app keeps
working offline for a few days.

People who already used the app before Pro get 3 days of Pro once, as a thank-you (once per account, once per
computer)."""
from __future__ import annotations

import base64
import hashlib
import json
import re
import secrets
import time

import sqlalchemy as sa

from . import billing, config, db, plans


def _crypto():
    """The signing library, loaded when it's first needed: an app whose update hasn't installed it yet still starts
    (and simply counts as the free plan once Pro is on)."""
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
    return serialization, Ed25519PrivateKey, Ed25519PublicKey

LINK_MINUTES = 10
MAX_DEVICES = 3
LICENSE_DAYS = 3
TRIAL_DAYS = 3
CODE_CHARS = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"        # no 0/O, 1/I/L: easy to read and type
DEVICE_HASH = re.compile(r"^[0-9a-f]{64}$")
PREFIX = "ck1"


class LicenseError(Exception):
    def __init__(self, msg: str, code: int = 400):
        super().__init__(msg)
        self.code = code


def _h(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()


def _b64(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def _unb64(s: str) -> bytes:
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


# ---------------------------------------------------------------- the website's signing key
def _private_key():
    raw = config.license_private_key()
    if not raw:
        return None
    serialization, Ed25519PrivateKey, _ = _crypto()
    try:
        if "BEGIN" in raw:
            return serialization.load_pem_private_key(raw.encode(), password=None)
        return Ed25519PrivateKey.from_private_bytes(base64.b64decode(raw))
    except (ValueError, TypeError):
        return None


def ready() -> bool:
    return _private_key() is not None


def public_key_of(priv) -> str:
    serialization = _crypto()[0]
    return base64.b64encode(priv.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)).decode()


def sign(payload: dict) -> str:
    key = _private_key()
    if not key:
        raise LicenseError("Pro isn't set up on this server yet.", 503)
    body = PREFIX + "." + _b64(json.dumps(payload, separators=(",", ":"), sort_keys=True).encode())
    return body + "." + _b64(key.sign(body.encode()))


def verify(lic: str, public_keys) -> dict | None:
    """The licence's contents when one of `public_keys` signed it, else None. (The app's check.)"""
    try:
        Ed25519PublicKey = _crypto()[2]
    except ImportError:
        return None
    try:
        pre, data, sig = str(lic).split(".")
        if pre != PREFIX:
            return None
        msg, s = f"{pre}.{data}".encode(), _unb64(sig)
        for k in public_keys:
            try:
                Ed25519PublicKey.from_public_bytes(base64.b64decode(k)).verify(s, msg)
                out = json.loads(_unb64(data))
                return out if isinstance(out, dict) else None
            except Exception:  # noqa: BLE001  (a wrong key or a bad signature: try the next key)
                continue
    except (ValueError, TypeError):
        return None
    return None


# ---------------------------------------------------------------- signing in an app
def _user_code() -> str:
    c = "".join(secrets.choice(CODE_CHARS) for _ in range(8))
    return c[:4] + "-" + c[4:]


def clean_code(code: str) -> str:
    c = re.sub(r"[^A-Z0-9]", "", str(code or "").upper())
    return c[:4] + "-" + c[4:8] if len(c) == 8 else ""


def start(device_hash: str, name: str = "", existing: bool = False) -> dict:
    """An app asks to be signed in. It keeps `device_code` secret and shows `user_code` to the person."""
    if not DEVICE_HASH.match(str(device_hash or "")):
        raise LicenseError("This app couldn't say which computer it is on. Update ClipKontrast and try again.")
    now = time.time()
    device_code = secrets.token_urlsafe(32)
    with db.engine.begin() as c:
        c.execute(db.device_links.delete().where(db.device_links.c.expires_at < now - 3600))
        for _ in range(5):
            code = _user_code()
            if not c.execute(sa.select(db.device_links.c.user_code).where(db.device_links.c.user_code == code)).first():
                break
        c.execute(db.device_links.insert().values(code_hash=_h(device_code), user_code=code, device_hash=device_hash,
                                                  name=re.sub(r"[\x00-\x1f<>]", "", str(name or ""))[:80], existing=bool(existing),
                                                  created_at=now, expires_at=now + LINK_MINUTES * 60))
    return {"device_code": device_code, "user_code": code, "verify_url": f"{config.PUBLIC_URL}/link?code={code}",
            "expires_in": LINK_MINUTES * 60, "interval": 3}


def pending(user_code: str) -> dict | None:
    """What the website shows before the person approves: the computer's name, if the code is real and fresh."""
    code = clean_code(user_code)
    with db.engine.connect() as c:
        r = c.execute(sa.select(db.device_links).where(db.device_links.c.user_code == code)).first() if code else None
    if not r or r.expires_at < time.time() or r.user_id:
        return None
    return {"user_code": r.user_code, "name": r.name}


def _active_devices(c, uid: str):
    return c.execute(sa.select(db.devices).where(db.devices.c.user_id == uid, db.devices.c.revoked_at.is_(None))
                     .order_by(db.devices.c.last_seen.desc())).fetchall()


def approve(uid: str, user_code: str) -> dict:
    """The signed-in person approves the code their app shows."""
    code = clean_code(user_code)
    now = time.time()
    with db.engine.begin() as c:
        r = c.execute(sa.select(db.device_links).where(db.device_links.c.user_code == code)).first() if code else None
        if not r or r.expires_at < now:
            raise LicenseError("That code isn't right or has run out. Press Sign in again in the app for a new one.")
        if r.user_id:
            raise LicenseError("That code has been used already.")
        mine = _active_devices(c, uid)
        if not any(d.device_hash == r.device_hash for d in mine) and len(mine) >= MAX_DEVICES:
            raise LicenseError(f"Your account is signed in on {MAX_DEVICES} computers already. Remove one under Devices on "
                               "your account page, then approve again.", 409)
        c.execute(db.device_links.update().where(db.device_links.c.code_hash == r.code_hash).values(user_id=uid))
    trial = _thank_you_trial(uid, r.device_hash) if r.existing and config.PRO_TRIAL else False
    return {"ok": True, "name": r.name, "trial": trial}


def _thank_you_trial(uid: str, device_hash: str) -> bool:
    """3 days of Pro for someone who used the app before Pro, once per account and once per computer."""
    now = time.time()
    with db.engine.begin() as c:
        if c.execute(sa.select(db.trials.c.key).where(db.trials.c.key.in_([f"u:{uid}", f"d:{device_hash}"]))).first():
            return False
        c.execute(db.trials.insert().values(key=f"u:{uid}", user_id=uid, started_at=now))
        c.execute(db.trials.insert().values(key=f"d:{device_hash}", user_id=uid, started_at=now))
    st = billing.status(uid)
    if st["pro"] and not st.get("granted_until"):
        return False                           # already paying: nothing to add
    granted = float(st.get("granted_until") or 0)
    billing._save(uid, granted_until=max(granted, now + TRIAL_DAYS * 86400), grant_note=f"{TRIAL_DAYS}-day thank-you trial")
    return True


def poll(device_code: str, device_hash: str) -> dict:
    """The app asking whether its code was approved. Once it was, it gets its own sign-in token, exactly once."""
    now = time.time()
    with db.engine.begin() as c:
        r = c.execute(sa.select(db.device_links).where(db.device_links.c.code_hash == _h(str(device_code or "")))).first()
        if not r or r.device_hash != device_hash:
            raise LicenseError("This sign-in has run out. Press Sign in again.", 410)
        if r.done_at:
            raise LicenseError("This sign-in was finished already. Press Sign in again.", 410)
        if not r.user_id:
            if r.expires_at < now:
                raise LicenseError("This sign-in has run out. Press Sign in again.", 410)
            return {"status": "waiting"}
        token = secrets.token_urlsafe(40)
        old = c.execute(sa.select(db.devices.c.id).where(db.devices.c.user_id == r.user_id, db.devices.c.device_hash == r.device_hash,
                                                         db.devices.c.revoked_at.is_(None))).first()
        if old:          # the same computer signing in again: its old token stops working
            c.execute(db.devices.update().where(db.devices.c.id == old.id).values(token_hash=_h(token), name=r.name or "", last_seen=now))
        else:
            c.execute(db.devices.insert().values(id="dev_" + secrets.token_hex(8), user_id=r.user_id, device_hash=r.device_hash,
                                                 name=r.name or "", token_hash=_h(token), created_at=now, last_seen=now))
        c.execute(db.device_links.update().where(db.device_links.c.code_hash == r.code_hash).values(done_at=now))
    return {"status": "approved", "token": token}


# ---------------------------------------------------------------- the licence
def _features(uid: str, pro: bool) -> list:
    return list(plans.PRO) if pro else []


def issue(token: str, device_hash: str, ip: str = "") -> dict:
    """A fresh signed licence for the app holding this token, on this computer."""
    now = time.time()
    with db.engine.begin() as c:
        d = c.execute(sa.select(db.devices).where(db.devices.c.token_hash == _h(str(token or "")))).first()
        if not d or d.revoked_at:
            raise LicenseError("This computer was signed out of your account. Sign in again.", 401)
        if d.device_hash != device_hash:
            raise LicenseError("This sign-in belongs to another computer. Sign in again here.", 401)
        u = c.execute(sa.select(db.users.c.id, db.users.c.email, db.users.c.disabled, db.users.c.is_admin)
                      .where(db.users.c.id == d.user_id)).first()
        if not u or u.disabled:
            raise LicenseError("This account can't be used.", 401)
        c.execute(db.devices.update().where(db.devices.c.id == d.id).values(last_seen=now, last_ip=_h(ip)[:16] if ip else ""))
    st = billing.status(u.id)
    pro = bool(st["pro"] or u.is_admin)
    until = 0.0
    if not config.PRO_ON:
        # Pro is off and everything is free: an app from before the switch, signed in, gets every feature on its next
        # refresh (its locks still read the licence). The date runs a month ahead and moves on with every refresh.
        payload = {"v": 1, "sub": u.id, "dev": device_hash, "plan": "pro", "features": list(plans.PRO),
                   "pro_until": int(now + 30 * 86400), "iat": int(now), "exp": int(now + LICENSE_DAYS * 86400),
                   "trial": False, "jti": secrets.token_hex(8)}
        return {"license": sign(payload), "email": u.email, "plan": "pro", "pro_until": payload["pro_until"]}
    if pro:
        until = max(float(st.get("paid_until") or 0) + billing.GRACE if st.get("paid_until") else 0.0,
                    float(st.get("granted_until") or 0), now + 3650 * 86400 if u.is_admin else 0.0)
    payload = {"v": 1, "sub": u.id, "dev": device_hash, "plan": "pro" if pro else "free", "features": _features(u.id, pro),
               "pro_until": int(until), "iat": int(now), "exp": int(now + LICENSE_DAYS * 86400),
               "trial": bool(pro and st.get("granted_until") and not st.get("paid_until")), "jti": secrets.token_hex(8)}
    return {"license": sign(payload), "email": u.email, "plan": payload["plan"], "pro_until": payload["pro_until"]}


def sign_out(token: str, device_hash: str):
    """The app signing itself out: its token stops working."""
    with db.engine.begin() as c:
        c.execute(db.devices.update().where(db.devices.c.token_hash == _h(str(token or "")), db.devices.c.device_hash == device_hash)
                  .values(revoked_at=time.time()))


# ---------------------------------------------------------------- the account page
def devices(uid: str) -> list:
    with db.engine.connect() as c:
        rows = _active_devices(c, uid)
    return [{"id": d.id, "name": d.name or "A computer", "created_at": d.created_at, "last_seen": d.last_seen} for d in rows]


def remove_device(uid: str, did: str) -> list:
    with db.engine.begin() as c:
        c.execute(db.devices.update().where(db.devices.c.id == str(did)[:24], db.devices.c.user_id == uid,
                                            db.devices.c.revoked_at.is_(None)).values(revoked_at=time.time()))
    return devices(uid)


def keygen() -> tuple[str, str]:
    """A new signing key pair: (private, for the website's .env; public, to build into the app)."""
    serialization, Ed25519PrivateKey, _ = _crypto()
    k = Ed25519PrivateKey.generate()
    raw = k.private_bytes(serialization.Encoding.Raw, serialization.PrivateFormat.Raw, serialization.NoEncryption())
    return base64.b64encode(raw).decode(), public_key_of(k)


if __name__ == "__main__":       # python -m studio.license keygen
    import sys
    if sys.argv[1:] == ["keygen"]:
        priv, pub = keygen()
        print("Put this line in the website's .env (keep it secret, never commit it):")
        print(f"CLIPKONTRAST_LICENSE_KEY={priv}")
        print("\nAnd this public key goes into the app (it isn't secret):")
        print(pub)
    else:
        print("Usage: python -m studio.license keygen")
