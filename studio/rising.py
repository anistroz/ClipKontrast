"""Rising now: which of your streamers' newest YouTube videos are gaining views fastest, so you know what to clip
first (from PeakCut upstream, #140).

Read from each channel's public feed (youtube.com/feeds/videos.xml), free and without a key: it lists the channel's
latest uploads, when each went up and how many views it has. A video's pace is its views per hour since it went up;
it counts as rising when that pace is well above the channel's usual one (the middle pace of its recent videos).
A rough guide, not a forecast: a brand-new video always looks fast in its first hours. Shorts are left out (they are
clips already). Each channel is read at most once every 15 minutes, shared by everyone who follows it."""
from __future__ import annotations

import re
import statistics
import threading
import time
import xml.etree.ElementTree as ET
from datetime import datetime

from . import creators, profiles

FEED = "https://www.youtube.com/feeds/videos.xml?channel_id="
EVERY = 15 * 60         # seconds a channel's feed is reused
DAYS = 14               # only videos newer than this are shown
HOT = 1.5               # this many times the channel's usual pace counts as rising
RETRY = 5 * 60          # seconds before a channel YouTube didn't answer for is asked again
MAX_FEED = 2_000_000
NS = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015",
      "media": "http://search.yahoo.com/mrss/"}
_ids: dict = {}         # channel link -> its channel id, which never changes
_feeds: dict = {}       # channel id -> (when read, videos)
_refused: dict = {}     # channel link -> when YouTube last wouldn't answer for it
_lock = threading.Lock()


def channel_id(url: str) -> str:
    """The UC... id of a YouTube channel link (/channel/UC..., /@handle, /c/name), read from its page if needed."""
    m = re.search(r"/channel/(UC[\w-]{22})", url)
    if m:
        return m.group(1)
    if url not in _ids:
        _, raw = profiles._get(url)
        html = raw.decode("utf-8", "replace")
        m = (re.search(r'<link rel="canonical" href="https://www\.youtube\.com/channel/(UC[\w-]{22})"', html)
             or re.search(r'"(?:channelId|externalId)":"(UC[\w-]{22})"', html))
        if not m:
            raise ValueError("YouTube didn't say which channel this is")
        _ids[url] = m.group(1)
    return _ids[url]


def parse(xml: bytes, now: float) -> list:
    """The feed's videos (shorts left out), each with its views and its views per hour since it went up."""
    out = []
    for e in ET.fromstring(xml).findall("a:entry", NS):
        vid, link = e.findtext("yt:videoId", "", NS), e.find("a:link", NS)
        if not re.fullmatch(r"[\w-]{11}", vid or "") or (link is not None and "/shorts/" in (link.get("href") or "")):
            continue
        try:
            went_up = datetime.fromisoformat(e.findtext("a:published", "", NS)).timestamp()
        except ValueError:
            continue
        st = e.find("media:group/media:community/media:statistics", NS)
        try:
            views = int((st.get("views") if st is not None else 0) or 0)
        except ValueError:
            views = 0
        out.append({"id": vid, "url": "https://www.youtube.com/watch?v=" + vid, "title": (e.findtext("a:title", "", NS) or "")[:200],
                    "published": went_up, "views": views, "per_hour": round(views / max(1.0, (now - went_up) / 3600), 1)})
    return out


def channel(url: str) -> list:
    """A channel's newest videos, read at most once every 15 minutes."""
    if time.time() - _refused.get(url, 0) < RETRY:
        raise OSError("YouTube didn't answer for this channel a moment ago")
    try:
        cid = channel_id(url)
        with _lock:
            hit = _feeds.get(cid)
        if hit and time.time() - hit[0] < EVERY:
            return hit[1]
        videos = parse(profiles._get(FEED + cid, "application/atom+xml", MAX_FEED)[1], time.time())
        with _lock:
            if len(_feeds) > 500:
                _feeds.clear()
            _feeds[cid] = (time.time(), videos)
        return videos
    except Exception:
        _refused[url] = time.time()
        raise


def mine(clipped=(), started=()) -> dict:
    """The newest videos of every streamer (with a YouTube channel) of whoever is asking, fastest first. `clipped`
    and `started`: ids of videos already made into clips here, or being made, so the page can say so."""
    cs = [c for c in creators.all_creators() if (c.get("channels") or {}).get("youtube")]
    reads = {c["id"]: profiles._pool.submit(channel, c["channels"]["youtube"]) for c in cs}
    now, videos, failed = time.time(), [], []
    for c in cs:
        try:
            feed = reads[c["id"]].result(timeout=20)
        except Exception:  # noqa: BLE001 - one channel that can't be read leaves the others shown
            failed.append(c["name"])
            continue
        usual = statistics.median([v["per_hour"] for v in feed]) if feed else 0
        for v in feed:
            if now - v["published"] > DAYS * 86400:
                continue
            pace = round(v["per_hour"] / usual, 1) if usual else 0
            videos.append({**v, "creator": c["id"], "name": c["name"], "pace": pace, "rising": pace >= HOT,
                           "clipped": v["id"] in clipped, "started": v["id"] in started})
    videos.sort(key=lambda v: -v["per_hour"])
    return {"videos": videos[:24], "channels": len(cs), "failed": failed,
            "without": [c["name"] for c in creators.all_creators() if not (c.get("channels") or {}).get("youtube")]}
