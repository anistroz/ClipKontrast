"""A failed download said in plain words (not "ffmpeg exited with code 3436169992"), and a clip's part of the video
tried three times, a little apart, both the first time and when the clip is made again (From PeakCut upstream, MIT).
Nothing is downloaded: the downloads are stood in for."""
import os, sys, tempfile, time
os.environ["CLIPKONTRAST_DATA"] = tempfile.mkdtemp(prefix="pc-dl-"); os.environ["DATABASE_URL"] = ""
sys.path.insert(0, ".")
from pathlib import Path
from studio import jobs, media, safe
fails = []
def check(n, ok, x=""):
    print(("PASS " if ok else "FAIL ") + n + (f"  {x}" if x and not ok else "")); ok or fails.append(n)


# ---------------------------------------------------------------- plain words
said = lambda s: safe.friendly(RuntimeError(s))
check("ffmpeg's 403 code is a blocked download", "error 403" in said("ffmpeg exited with code 3436169992"))
check("...also as a negative number", "error 403" in said("ffmpeg exited with code -858797304"))
check("yt-dlp's 429 is too many downloads", "too many downloads" in said("ERROR: [youtube] x: HTTP Error 429: Too Many Requests"))
check("404 says the video isn't there", "isn't there" in said("\x1b[0;31mERROR:\x1b[0m HTTP Error 404: Not Found"))
check("ffmpeg's 5xx is the website's own problem", "Nothing is wrong on your side" in said("Server returned 5XX Server Error reply"))
check("a 503 too", "error 5xx" in said("HTTP Error 503: Service Unavailable"))
check("401 says sign-in is needed", "signed in" in said("HTTP Error 401: Unauthorized"))
check("the app's own name is used", "ClipKontrast" in said("HTTP Error 401: Unauthorized") and "PeakCut" not in said("HTTP Error 401: Unauthorized"))
check("an unknown ffmpeg exit is left as it was", said("ffmpeg exited with code 1") == "ffmpeg exited with code 1")
check("out of memory still wins", "ran out of memory" in said("Unable to allocate 3 GiB; HTTP Error 403"))
check("a dropped connection is still a dropped connection", said("Connection reset by peer") == safe.friendly(RuntimeError("Connection reset by peer")) and "403" not in said("Connection reset by peer"))

# ---------------------------------------------------------------- three tries, the first time
jobs.PIECE_TRIES = (0, 0.01, 0.01)
tries = []
def once_failing(n):
    def once(job, clip, audio):
        tries.append(clip["status"])
        if len(tries) <= n:
            clip.update(status="error", error="Could not fetch this part of the video. blocked")
    return once
job = {"dir": tempfile.mkdtemp(), "options": {}, "source": {"type": "url", "url": "https://x"}}
real_once = jobs._fetch_piece_once
jobs._fetch_piece_once = once_failing(2)
clip = {"id": "clip01", "status": "pending", "start": 10, "end": 40}
media._yt_refused_until = time.time() + 600
jobs._fetch_piece(job, clip, None)
check("refused twice, then fetched: the clip carries on", clip["status"] == "pending" and "error" not in clip, clip)
check("...three tries, each starting as the clip was", tries == ["pending"] * 3, tries)
check("...and YouTube was asked again", media._yt_refused_until == 0.0)

tries.clear(); jobs._fetch_piece_once = once_failing(9)
clip = {"id": "clip02", "status": "pending", "start": 10, "end": 40}
jobs._fetch_piece(job, clip, None)
check("refused every time: three tries, then the error stays", len(tries) == 3 and clip["status"] == "error" and "blocked" in clip["error"])

tries.clear(); jobs._fetch_piece_once = once_failing(9)
clip = {"id": "clip03", "status": "error", "error": "given up", "start": 10, "end": 40}
jobs._fetch_piece(job, clip, None)
check("a clip already given up on is tried once, as before", len(tries) == 1)

tries.clear(); jobs._fetch_piece_once = once_failing(9); jobs.PIECE_TRIES = (0, 30, 60)
clip = {"id": "clip04", "status": "pending", "start": 10, "end": 40}
job["stop"] = True; t0 = time.time()
jobs._fetch_piece(job, clip, None)
check("Stop pressed: no waiting for the next try", time.time() - t0 < 2 and len(tries) == 1, (time.time() - t0, tries))
job.pop("stop"); jobs._fetch_piece_once = real_once

# ---------------------------------------------------------------- three tries, when made again
jobs.PIECE_TRIES = (0, 0.01, 0.01)
asked = []
def section(url, d, name, a, b, h, exact=False):
    asked.append((a, b, exact))
    if len(asked) < 3:
        raise RuntimeError("ffmpeg exited with code 3436169992")
    p = Path(d) / (name + ".mp4"); p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(b"x"); return str(p)
real_section, real_probe = media.download_section, media.probe
media.download_section, media.probe = section, lambda p: {"duration": 40.0, "width": 1920, "height": 1080}
clip = {"id": "clip05", "start": 100, "end": 130}
jobs._piece_again(job, clip)
check("made again: refused twice, fetched on the third try", len(asked) == 3 and clip.get("src", "").endswith(".mp4"), asked)
check("...exactly at the asked time", all(x[2] for x in asked))
asked.clear()
media.download_section = lambda *a, **k: (asked.append(1), (_ for _ in ()).throw(RuntimeError("ffmpeg exited with code 3436169992")))[1]
try:
    jobs._piece_again(job, {"id": "clip06", "start": 100, "end": 130})
    check("made again and refused every time: said in plain words", False)
except RuntimeError as e:
    check("made again and refused every time: said in plain words", len(asked) == 3 and "error 403" in str(e) and "3436169992" not in str(e), str(e))
media.download_section, media.probe = real_section, real_probe

print(f"\n{'ALL PASSED' if not fails else str(len(fails)) + ' FAILED: ' + ', '.join(fails)}")
sys.exit(1 if fails else 0)
