# Copyright (c) 2026 ClipKontrast. All rights reserved. Not covered by the MIT License: see LICENSE-PRO.
"""Is this person on ClipKontrast Pro, and which Pro features do they have?

On the website (accounts on), the answer comes straight from the account's plan (studio/billing.py).

In the app on someone's computer, the person signs in to their ClipKontrast account once (studio/license.py explains
how). The app then holds a licence the website signed, saying which features this account has, until when, and for
which computer. The app checks the signature with the public key built into it (config.LICENSE_PUBLIC_KEYS), checks
the licence is for this computer and still current, and asks for a fresh one every few hours while online. A
licence copied from another computer, changed by hand, or past its date counts as the free plan. So does a computer
clock turned back.

`has(feature)` is what the rest of the app asks. Features are checked where the work is done (the render, jobs,
routes), so a changed page unlocks nothing."""
from __future__ import annotations

import hashlib
import json
import platform
import secrets
import subprocess
import sys
import threading
import time

import httpx

from . import config, ctx, plans

REFRESH_EVERY = 6 * 3600
_lock = threading.Lock()
_cache = {"at": 0.0, "status": None}
_fp = {"v": None}


# ---------------------------------------------------------------- which computer this is
def _machine() -> str:
    """Something that stays the same on this computer and differs on another one: Windows' machine id, the Linux
    machine id, or the Mac's hardware id; the computer's name if none can be read."""
    if _fp["v"] is not None:
        return _fp["v"]
    v = ""
    try:
        if sys.platform == "win32":
            import winreg
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Cryptography", 0,
                                winreg.KEY_READ | getattr(winreg, "KEY_WOW64_64KEY", 0)) as k:
                v = str(winreg.QueryValueEx(k, "MachineGuid")[0])
        elif sys.platform == "darwin":
            out = subprocess.run(["ioreg", "-rd1", "-c", "IOPlatformExpertDevice"], capture_output=True, text=True, timeout=5).stdout
            v = next((line.split('"')[-2] for line in out.splitlines() if "IOPlatformUUID" in line), "")
        else:
            for p in ("/etc/machine-id", "/var/lib/dbus/machine-id"):
                try:
                    v = open(p, encoding="utf-8").read().strip()
                    if v:
                        break
                except OSError:
                    continue
    except Exception:  # noqa: BLE001  (an unreadable id falls back to the computer's name)
        v = ""
    _fp["v"] = v or platform.node() or "unknown"
    return _fp["v"]


def _file():
    return config.DATA_DIR / "pro.json"


def _load() -> dict:
    try:
        d = json.loads(_file().read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _store(d: dict):
    tmp = _file().with_suffix(".tmp")
    tmp.write_text(json.dumps(d, indent=1), encoding="utf-8")
    tmp.replace(_file())
    _cache["at"] = 0.0


def device_hash() -> str:
    """This app on this computer: a random id made once, mixed with the computer's own id. The same data folder copied
    to another computer gives another hash, so its licence doesn't count there."""
    with _lock:
        d = _load()
        if not d.get("install"):
            d["install"] = secrets.token_hex(16)
            _store(d)
    return hashlib.sha256(f"{d['install']}|{_machine()}".encode()).hexdigest()


# ---------------------------------------------------------------- what this app has
def _free(reason: str = "", **extra) -> dict:
    return {"plan": "free", "pro": False, "features": [], "pro_until": 0, "signed_in": False, "email": "", "reason": reason, **extra}


def _local_status() -> dict:
    from . import license as lic
    d = _load()
    if not d.get("token"):
        return _free()
    base = {"signed_in": True, "email": d.get("email", "")}
    claims = lic.verify(d.get("license", ""), config.LICENSE_PUBLIC_KEYS) if d.get("license") else None
    now = time.time()
    if not claims:
        return _free("no-licence", **base)
    if claims.get("dev") != device_hash():
        return _free("other-computer", **base)
    if now > float(claims.get("exp", 0)):
        return _free("expired", **base)
    if now + 3600 < float(d.get("seen", 0)):          # the clock was turned back since the app last looked
        return _free("clock", **base)
    pro = claims.get("plan") == "pro" and now < float(claims.get("pro_until", 0))
    feats = list(claims.get("features") or []) + [f for f in plans.ADDED_LATER if f not in (claims.get("features") or [])]
    return {"plan": "pro" if pro else "free", "pro": pro, "features": feats if pro else [],
            "pro_until": int(claims.get("pro_until", 0)) if pro else 0, "trial": bool(claims.get("trial")) and pro,
            "reason": "", **base}


def status() -> dict:
    """This person's plan: {plan, pro, features, pro_until, signed_in, email}."""
    if config.ACCOUNTS:
        from . import billing
        from . import auth
        uid = ctx.uid_or_none()
        u = auth.get_user(uid) if uid else None
        if u and getattr(u, "is_admin", False):
            return {"plan": "pro", "pro": True, "features": list(plans.PRO), "pro_until": 0, "signed_in": True, "email": u.email}
        st = billing.status(uid) if uid else {"pro": False}
        return {"plan": "pro" if st["pro"] else "free", "pro": bool(st["pro"]), "features": list(plans.PRO) if st["pro"] else [],
                "pro_until": int(max(float(st.get("paid_until") or 0), float(st.get("granted_until") or 0))), "signed_in": bool(u),
                "email": u.email if u else ""}
    now = time.time()
    if _cache["status"] is None or now - _cache["at"] > 30:
        _cache.update(status=_local_status(), at=now)
        d = _load()
        if d.get("token") and now > float(d.get("seen", 0)):
            d["seen"] = now
            try:
                _store(d)
                _cache["at"] = now
            except OSError:
                pass
    return dict(_cache["status"])


def has(feature: str) -> bool:
    if not config.PRO_ON:
        return True                    # before Pro's launch release every feature is open, as it always was
    if config.ACCOUNTS:
        return True                    # Pro is for the app on people's computers: a website (clipkontrast.com lets only admins
                                       # make clips) or a server someone runs stays as it is; Earn's Pro-only campaigns are
                                       # checked on the website by the account's plan (studio/earn.py)
    st = status()
    return bool(st["pro"]) and feature in st["features"]


def need(feature: str):
    """Raises ProNeeded when this person doesn't have the feature (routes turn it into a plain answer)."""
    if not has(feature):
        raise ProNeeded(feature)


class ProNeeded(Exception):
    def __init__(self, feature: str):
        super().__init__(f"{plans.FEATURES.get(feature, 'This')} is part of ClipKontrast Pro.")
        self.feature = feature


# ---------------------------------------------------------------- signing in, from the app
def _site(path: str, body: dict) -> dict:
    try:
        r = httpx.post(config.EARN_URL + path, json=body, timeout=15, headers={"User-Agent": "ClipKontrast"})
    except httpx.HTTPError as e:
        raise ConnectionError("Couldn't reach clipkontrast.com. Check your internet and try again.") from e
    try:
        data = r.json()
    except ValueError:
        data = {}
    if r.status_code >= 400:
        raise PermissionError(str(data.get("detail") or "clipkontrast.com said no."), r.status_code)
    return data


def _first_used() -> float:
    """When this app made its first video (0 if it never has)."""
    try:
        from . import jobs
        return min((t for t in (float(j.get("created") or 0) for j in jobs.all_jobs()) if t > 0), default=0.0)
    except Exception:  # noqa: BLE001
        return 0.0


def _existing_user() -> bool:
    """Was this app in use before Pro? (Then the account gets 3 days of Pro once, as a thank-you.) Brand-new users don't."""
    first = _first_used()
    return 0 < first < config.PRO_LAUNCH


def link_start() -> dict:
    out = _site("/api/public/device/start", {"device_hash": device_hash(), "name": platform.node()[:80], "existing": _existing_user(),
                                                     "first_used": _first_used()})
    with _lock:
        d = _load()
        d["pending"] = out["device_code"]
        _store(d)
    return {"user_code": out["user_code"], "verify_url": out["verify_url"], "expires_in": out.get("expires_in", 600),
            "interval": out.get("interval", 3)}


def link_poll() -> dict:
    d = _load()
    if not d.get("pending"):
        return {"status": "none"}
    try:
        out = _site("/api/public/device/poll", {"device_code": d["pending"], "device_hash": device_hash()})
    except PermissionError as e:
        with _lock:
            d = _load()
            d.pop("pending", None)
            _store(d)
        return {"status": "expired", "message": str(e)}
    if out.get("status") != "approved":
        return {"status": "waiting"}
    with _lock:
        d = _load()
        d.pop("pending", None)
        d["token"] = out["token"]
        _store(d)
    refresh()
    return {"status": "approved", **status()}


def refresh() -> dict:
    """A fresh licence from the website. Signed out there: the app is signed out here too. Offline: the licence it
    has keeps counting until its own date."""
    d = _load()
    if not d.get("token"):
        return status()
    try:
        out = _site("/api/public/license", {"token": d["token"], "device_hash": device_hash()})
    except PermissionError as e:
        if e.args[1:] and e.args[1] == 401:
            with _lock:
                d = _load()
                for k in ("token", "license", "email"):
                    d.pop(k, None)
                _store(d)
        return status()
    except ConnectionError:
        return status()
    with _lock:
        d = _load()
        d.update(license=out.get("license", ""), email=out.get("email", ""), refreshed=time.time())
        _store(d)
    return status()


def sign_out():
    d = _load()
    if d.get("token"):
        try:
            _site("/api/public/device/sign-out", {"token": d["token"], "device_hash": device_hash()})
        except (ConnectionError, PermissionError):
            pass
    with _lock:
        d = _load()
        for k in ("token", "license", "email", "pending"):
            d.pop(k, None)
        _store(d)
    return status()


def _keep_fresh():
    while True:
        try:
            if _load().get("token"):
                refresh()
        except Exception:  # noqa: BLE001  (never let the refresher die)
            pass
        time.sleep(REFRESH_EVERY)


def start_refresher():
    if not config.ACCOUNTS:
        threading.Thread(target=_keep_fresh, daemon=True, name="pro-refresh").start()
