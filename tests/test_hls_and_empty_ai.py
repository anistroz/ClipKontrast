"""From PeakCut upstream: (1) a stretch of a long HLS video (Twitch and Kick VODs: an init piece and many ten-second
pieces) is fetched from a playlist of only the pieces it needs, so the init piece is never lost and the file has a
picture; a playlist pointing ffmpeg at file: or data: is never used. (2) A Gemini answer with no text (a safety
block, an answer cut off) is a plain AIError, not a KeyError or IndexError."""
import functools, http.server, json, subprocess, sys, tempfile, threading
from pathlib import Path
from unittest import mock
sys.path.insert(0, ".")
from studio import media, ai  # noqa: E402
fails = []


def check(n, ok, got=None):
    ok = bool(ok)
    print(("PASS " if ok else "FAIL ") + n + ("" if ok else f"   got {got!r}")); ok or fails.append(n)


D = Path(tempfile.mkdtemp(prefix="ck-hls-"))
site = D / "site"; site.mkdir()
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=size=320x180:rate=30:d=120", "-f", "lavfi", "-i",
                "sine=f=440:d=120", "-shortest", "-c:v", "libx264", "-preset", "ultrafast", "-g", "60", "-c:a", "aac",
                "-f", "hls", "-hls_time", "10", "-hls_playlist_type", "vod", "-hls_segment_type", "fmp4",
                "-hls_fmp4_init_filename", "init.mp4", str(site / "v.m3u8")], check=True)
text = (site / "v.m3u8").read_text()
check("the test video is fragmented HLS with an init piece", "#EXT-X-MAP" in text and text.count("#EXTINF") >= 11)

class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass


srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(site)))
threading.Thread(target=srv.serve_forever, daemon=True).start()
m3u8 = f"http://127.0.0.1:{srv.server_address[1]}/v.m3u8"

with mock.patch.object(media, "_hls_playlist", lambda url, h: (m3u8, {})):
    out = media.download_section("https://www.twitch.tv/videos/123", D / "out", "c1", 95.0, 103.0)
p = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type:format=duration", "-of", "json", str(out)],
                   capture_output=True, text=True)
info = json.loads(p.stdout or "{}")
kinds = {s["codec_type"] for s in info.get("streams", [])}
dur = float((info.get("format") or {}).get("duration") or 0)
check("a stretch deep into the video comes with its picture and sound", kinds == {"video", "audio"}, kinds)
check("...and is about as long as asked (cut on a keyframe)", 7.0 <= dur <= 11.0, dur)
check("the small playlist is cleaned up", not list((D / "out").glob("_pieces_*")))

small, began = media._small_playlist(m3u8, 95, 103, D / "p.m3u8", text=text)
body = small.read_text() if small else ""
check("only the pieces around the clip are listed", small and body.count("#EXTINF") <= 6 and 'URI="http' in body, body[:200])
check("...starting where the first kept piece starts", began in (70.0, 80.0), began)
evil = text.replace("init.mp4", "file:///etc/passwd")
check("a playlist sending ffmpeg to a file: address is not used", media._small_playlist(m3u8, 95, 103, D / "e.m3u8", text=evil) == (None, 0.0))
evil2 = text.replace("v1.m4s", "data:video/mp4;base64,AAAA", 1) if "v1.m4s" in text else text.replace("#EXTINF:10.000000,\n", "#EXTINF:10.000000,\ndata:x,", 1)
check("...nor one with a data: piece", media._small_playlist(m3u8, 0, 200, D / "e2.m3u8", text=evil2) == (None, 0.0))
check("byte-range playlists are left to yt-dlp", media._read_playlist("#EXTM3U\n#EXT-X-BYTERANGE:100@0\n#EXTINF:10,\na.ts") is None)

calls = []
with mock.patch.object(media, "_hls_playlist", lambda url, h: calls.append(url) or ("", {})), \
     mock.patch.object(media, "_each_client", lambda *a, **k: "usual"):
    check("YouTube keeps its own way (no playlist shortcut)", media.download_section("https://youtu.be/abcdefghijk", D / "y", "c", 1, 5) == "usual" and not calls, calls)
with mock.patch.object(media, "_hls_playlist", lambda url, h: ("", {})), mock.patch.object(media, "_each_client", lambda *a, **k: "usual"):
    check("a video that isn't HLS goes the usual way", media.download_section("https://kick.com/x/videos/1", D / "k", "c", 1, 5) == "usual")
srv.shutdown()

# ---- Gemini answers with no text
check("text is read from a normal answer", ai._gemini_text({"candidates": [{"content": {"parts": [{"text": "a"}, {"text": "b"}]}}]}) == "ab")
for name, data in (("no candidates", {"promptFeedback": {"blockReason": "SAFETY"}}), ("no content", {"candidates": [{"finishReason": "SAFETY"}]}),
                   ("no parts", {"candidates": [{"content": {}, "finishReason": "MAX_TOKENS"}]}), ("nothing", {})):
    check(f"an answer with {name} reads as no text", ai._gemini_text(data) == "")


class R:
    status_code = 200
    text = ""
    def __init__(self, data): self._d = data
    def json(self): return self._d


for data, word in (({"promptFeedback": {"blockReason": "SAFETY"}}, "blocked"), ({"candidates": [{"content": {}, "finishReason": "MAX_TOKENS"}]}, "empty")):
    with mock.patch.object(ai.httpx, "post", lambda *a, **k: R(data)), mock.patch.object(ai, "key", lambda: "k"), \
         mock.patch.object(ai, "base_url", lambda: "https://x"):
        try:
            ai._gemini("gemini-x", "q", {"type": "object"})
            check(f"a {word} Gemini answer raises an AIError", False)
        except ai.AIError as e:
            check(f"a Gemini answer that came back {word} raises an AIError that says so", word in str(e).lower(), str(e))
        except Exception as e:  # noqa: BLE001
            check(f"a {word} Gemini answer raises an AIError", False, repr(e))
print(f"  {len(fails)} failed" if fails else "  ALL PASSED")
sys.exit(1 if fails else 0)
