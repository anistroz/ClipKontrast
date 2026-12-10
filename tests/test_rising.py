"""Rising now (from PeakCut upstream, #140): your streamers' newest YouTube videos, the fastest-growing first, read from
each channel's public feed (no key); shorts and videos older than two weeks left out; a channel read once every 15
minutes. Also: pictures reach every AI service (Careful mode sends frames of the stream)."""
import os, sys, tempfile, time
from datetime import datetime, timezone
from unittest import mock
temp = tempfile.mkdtemp(prefix="ck-rise-")
os.environ.update(CLIPKONTRAST_DATA=temp, DATABASE_URL="", CLIPKONTRAST_ACCOUNTS="0", CLIPKONTRAST_FETCH_MODEL="0", CLIPKONTRAST_UPDATE_CHECK="0")
sys.path.insert(0, ".")
from studio import ai, auth, creators, ctx, db, rising  # noqa: E402
fails = []


def check(n, ok, got=None):
    ok = bool(ok)
    print(("PASS " if ok else "FAIL ") + n + ("" if ok else f"   got {got!r}")); ok or fails.append(n)


NOW = time.time()


def iso(hours_ago):
    return datetime.fromtimestamp(NOW - hours_ago * 3600, timezone.utc).isoformat()


def feed(*vids):
    entries = "".join(f'''<entry><yt:videoId>{v}</yt:videoId><title>Video {v} &amp; more</title>
      <link rel="alternate" href="https://www.youtube.com/{'shorts/' if short else 'watch?v='}{v}"/><published>{iso(h)}</published>
      <media:group><media:community><media:statistics views="{views}"/></media:community></media:group></entry>'''
                      for v, h, views, short in vids)
    return (f'<?xml version="1.0"?><feed xmlns="http://www.w3.org/2005/Atom" xmlns:yt="http://www.youtube.com/xml/schemas/2015" '
            f'xmlns:media="http://search.yahoo.com/mrss/">{entries}</feed>').encode()


xml = feed(("aaaaaaaaaaa", 10, 100000, False),    # 10,000 an hour: rising
           ("bbbbbbbbbbb", 48, 96000, False),     # 2,000 an hour
           ("ccccccccccc", 72, 72000, False),     # 1,000 an hour
           ("ddddddddddd", 5, 900000, True),      # a short: left out
           ("eeeeeeeeeee", 24 * 20, 5000000, False))   # older than two weeks: not shown
got = rising.parse(xml, NOW)
check("shorts are left out of the feed", [v["id"] for v in got] == ["aaaaaaaaaaa", "bbbbbbbbbbb", "ccccccccccc", "eeeeeeeeeee"], [v["id"] for v in got])
check("views per hour since it went up", round(got[0]["per_hour"]) == 10000 and got[0]["title"] == "Video aaaaaaaaaaa & more", got[0])
check("a channel id is read from a /channel/ link without asking YouTube", rising.channel_id("https://www.youtube.com/channel/UC" + "x" * 22) == "UC" + "x" * 22)

calls = []


def fake_get(url, accept="text/html", limit=0):
    calls.append(url)
    if "feeds/videos.xml" in url:
        return "application/atom+xml", xml
    return "text/html", b'<link rel="canonical" href="https://www.youtube.com/channel/UCabcdefghijklmnopqrstuv">'


db.init()
with ctx.as_user(auth.local_user().id), mock.patch.object(rising.profiles, "_get", fake_get):
    creators.create({"name": "Rohit", "channels": {"youtube": "https://www.youtube.com/@rohit"}})
    creators.create({"name": "No YouTube", "channels": {"twitch": "https://www.twitch.tv/someone"}})
    r = rising.mine(clipped={"bbbbbbbbbbb"}, started={"ccccccccccc"})
    vs = r["videos"]
    check("the fastest-growing video comes first", vs and vs[0]["id"] == "aaaaaaaaaaa", [v["id"] for v in vs])
    check("videos older than two weeks are left out", all(v["id"] != "eeeeeeeeeee" for v in vs))
    check("rising = well above this channel's usual pace", vs[0]["rising"] and vs[0]["pace"] >= 1.5 and not vs[-1]["rising"], [(v["id"], v["pace"]) for v in vs])
    check("each video says whose it is", vs[0]["creator"] == "rohit" and vs[0]["name"] == "Rohit", vs[0])
    check("clipped and being clipped are marked", [v for v in vs if v["id"] == "bbbbbbbbbbb"][0]["clipped"] and [v for v in vs if v["id"] == "ccccccccccc"][0]["started"])
    check("streamers without YouTube are named", r["without"] == ["No YouTube"] and r["channels"] == 1, r)
    n = len(calls)
    rising.mine()
    check("a channel's feed is reused for 15 minutes", len(calls) == n, calls[n:])

    def broken(url, accept="text/html", limit=0):
        raise OSError("refused")
    rising._feeds.clear(); rising._ids.clear()
    with mock.patch.object(rising.profiles, "_get", broken):
        r = rising.mine()
    check("a channel YouTube won't answer for is named, the page still loads", r["failed"] == ["Rohit"] and r["videos"] == [], r)
    with mock.patch.object(rising.profiles, "_get", fake_get):
        r = rising.mine()
    check("...and isn't asked again for a few minutes", r["failed"] == ["Rohit"], r)

# ---- pictures reach every AI service
sent = {}


class R:
    status_code = 200
    text = ""
    headers = {}
    def __init__(self, d): self._d = d
    def json(self): return self._d


def post(url, json=None, **k):
    sent["body"] = json
    if "generateContent" in url:
        return R({"candidates": [{"content": {"parts": [{"text": "[]"}]}}]})
    if "/messages" in url:
        return R({"content": [{"type": "text", "text": "[]"}]})
    return R({"choices": [{"message": {"content": "[]"}}]})


pic = [(b"\xff\xd8jpeg", "image/jpeg")]
for prov in ("gemini", "openai", "anthropic"):
    with mock.patch.object(ai.httpx, "post", post), mock.patch.object(ai, "key", lambda: "k"), mock.patch.object(ai, "base_url", lambda: "https://x"), \
         mock.patch.object(ai, "provider", lambda p=prov: {"gemini": "gemini", "openai": "openai", "anthropic": "anthropic"}[p]), \
         mock.patch.object(ai, "_openai_body", lambda r: r.json(), create=True):
        try:
            ai.call("m", "question", {"type": "ARRAY"}, images=pic)
            body = str(sent.get("body"))
            want = {"gemini": "'inline_data': {'mime_type': 'image/jpeg', 'data': '/9hqcGVn'",
                    "openai": "'url': 'data:image/jpeg;base64,/9hqcGVn'", "anthropic": "'media_type': 'image/jpeg', 'data': '/9hqcGVn'"}[prov]
            check(f"{prov}: the picture is sent with the question", want in body, body[:400])
        except Exception as e:  # noqa: BLE001
            check(f"{prov}: the picture is sent with the question", False, repr(e))
print(f"  {len(fails)} failed" if fails else "  ALL PASSED")
sys.exit(1 if fails else 0)
