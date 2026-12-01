"""Is a visitor in India? For Pro's price (rupees in India, dollars everywhere else), decided by the visitor's address
on the website, so a VPN shows the price of the place it connects from.

The answer comes from APNIC's public list of which addresses are given to which country (the registry for Asia
and the Pacific). The website downloads it once a week and keeps India's address ranges; each visitor's address is
looked up here, on the website: no address is sent to anyone else. Until the list is there, the answer is
"unknown" and the page falls back to the visitor's time zone."""
from __future__ import annotations

import bisect
import ipaddress
import json
import threading
import time

import httpx

from . import config

SOURCE = "https://ftp.apnic.net/stats/apnic/delegated-apnic-latest"
REFRESH = 7 * 86400
_lock = threading.Lock()
_ranges: dict = {"v4": ([], []), "v6": ([], []), "at": 0.0, "loading": False}


def _file():
    return config.DATA_DIR / "geo-in.json"


def parse(text: str, country: str = "IN") -> dict:
    """India's address ranges from APNIC's list: lines like apnic|IN|ipv4|1.6.0.0|1024|... (a start and how many
    addresses) and apnic|IN|ipv6|2001:df0::|32|... (a start and a prefix length). Sorted, as [start, end] numbers."""
    v4, v6 = [], []
    for line in text.splitlines():
        p = line.split("|")
        if len(p) < 7 or p[1] != country or p[6] not in ("allocated", "assigned"):
            continue
        try:
            if p[2] == "ipv4":
                a = int(ipaddress.IPv4Address(p[3]))
                v4.append([a, a + int(p[4]) - 1])
            elif p[2] == "ipv6":
                net = ipaddress.IPv6Network(f"{p[3]}/{int(p[4])}", strict=False)
                v6.append([int(net.network_address), int(net.broadcast_address)])
        except ValueError:
            continue
    return {"v4": sorted(v4), "v6": sorted(v6), "at": time.time()}


def _use(d: dict):
    for k in ("v4", "v6"):
        rows = d.get(k) or []
        _ranges[k] = ([int(r[0]) for r in rows], [int(r[1]) for r in rows])
    _ranges["at"] = float(d.get("at") or 0)


def _load():
    if _ranges["at"]:
        return
    try:
        _use(json.loads(_file().read_text(encoding="utf-8")))
    except (OSError, ValueError):
        pass


def _refresh():
    try:
        r = httpx.get(SOURCE, timeout=60, follow_redirects=True, headers={"User-Agent": "ClipKontrast"})
        if r.status_code == 200 and "|IN|ipv4|" in r.text:
            d = parse(r.text)
            tmp = _file().with_suffix(".tmp")
            tmp.write_text(json.dumps(d), encoding="utf-8")
            tmp.replace(_file())
            _use(d)
    except Exception:  # noqa: BLE001 - kept as it was; tried again next time
        pass
    finally:
        _ranges["loading"] = False


def _keep_fresh():
    with _lock:
        _load()
        if _ranges["loading"] or time.time() - _ranges["at"] < REFRESH:
            return
        _ranges["loading"] = True
    threading.Thread(target=_refresh, daemon=True, name="geo-refresh").start()


def in_india(ip: str):
    """True or False for an address, or None when it can't be told (no list yet, or not a public address)."""
    _keep_fresh()
    try:
        a = ipaddress.ip_address(str(ip or "").strip())
    except ValueError:
        return None
    if a.is_private or a.is_loopback or a.is_link_local or a.is_reserved:
        return None
    starts, ends = _ranges["v4" if a.version == 4 else "v6"]
    if not starts:
        return None
    n = int(a)
    i = bisect.bisect_right(starts, n) - 1
    return bool(i >= 0 and n <= ends[i])


def region(ip: str) -> str:
    """ "in", "global", or "" when it can't be told."""
    v = in_india(ip)
    return "" if v is None else ("in" if v else "global")
