"""Pause AI on a live recording (From PeakCut upstream, MIT, adapted): while paused nothing is sent to the AI (no
checks, no Careful-mode batches, no heading for a clip asked for by hand, no AI look for the webcam), the recording
and Clip last 30s go on, and carrying on starts the AI's schedule again from now. A stream that ends while paused
still finishes. No stream; the AI is stood in for and must not be asked."""
import os, sys, tempfile
from pathlib import Path
os.environ["CLIPKONTRAST_DATA"] = tempfile.mkdtemp(prefix="pc-pause-"); os.environ["DATABASE_URL"] = ""
os.environ["CLIPKONTRAST_ACCOUNTS"] = "0"
sys.path.insert(0, ".")
from studio import brain, config, db, facecam, jobs, live   # noqa: E402
db.init()
fails = []


def check(n, ok, x=""):
    print(("PASS " if ok else "FAIL ") + n + (f"  {x}" if x and not ok else "")); ok or fails.append(n)


d = Path(tempfile.mkdtemp(prefix="pc-pause-job-"))
job = {"id": "lp", "dir": str(d), "ai": {}, "clips": [], "title": "Stream", "uploader": "someone", "creator": "", "user": "u1",
       "options": {"captions": True}, "source": {"name": "x live", "url": "https://www.twitch.tv/someone"}, "status": "live"}
settings = {"ai_every_min": 3, "must_clip_min": 0, "live_per_hour": 10, "min_len": 15, "max_len": 60, "min_score": 70,
            "style": "bounce", "layout": "blur", "lang": "en"}
jobs.save = lambda j: None
s = live.Session(job, settings)
s.samples = 600 * live.SR
s.t_done = 600.0
s.words = [{"w": "word", "s": 300 + i * 2.0, "e": 300.6 + i * 2.0} for i in range(140)]
asked = []
brain.judge_transcript = lambda *a, **k: (asked.append("words"), ([], 1))[1]
brain.judge_signals = lambda *a, **k: (asked.append("signals"), ([{"start": 495, "end": 535, "score": 90}], 1))[1]
brain.describe = lambda *a, **k: (asked.append("describe"), {"score": 0, "category": "other", "hook": "AI HEADING", "title": "t",
                                                            "description": "", "hashtags": [], "highlight_words": []})[1]
made = []
s._add_clip = lambda c: made.append(c)

s.set_ai_paused(True)
check("Pause AI: paused, at the second it was pressed", s.ai_paused and s.paused_at == 600)
check("...and the page is told", job["live"]["ai_paused"] is True and job["live"]["paused_at"] == 600)
s.spike, s.said = {"t": 590.0, "why": "loud"}, None
s._ai_check()
check("a check while paused asks the AI nothing", asked == [] and s.verdicts and s.verdicts[-1]["result"] == "Paused", s.verdicts[-1:])
s.manual.append({"start": 560.0, "end": 590.0})
s._manual_step()
check("Clip last 30s still makes a clip", len(made) == 1 and made[0]["start"] == 560.0)
check("...without asking the AI for a heading", asked == [] and made[0]["hook"] == "", (asked, made[0].get("hook")))
looked = []
facecam.detect = lambda src, ask=None, span=None: looked.append(ask) or None
s._find_facecam("x.mp4")
check("the webcam is only measured, not shown to the AI", looked == [None])

s.settings["live_review"] = True
s.review_end = 100.0
check("Careful mode: nothing is left to look at while paused, so an ended stream still finishes", s._review_left() is False)
check("...and a batch already being looked at goes no further", s._review_dropped(s.review_gen))

gen = s.review_gen
s.set_ai_paused(False)
check("Resume AI: the schedule starts again from now", not s.ai_paused and s.paused_at is None and s.last_check == 600.0 and s.review_end == 600.0)
check("...a batch from before is thrown away", s.review_gen == gen + 1)
check("...and the page is told", job["live"]["ai_paused"] is False)
s.settings["live_review"] = False
s.manual.append({"start": 570.0, "end": 595.0})
s._manual_step()
check("carrying on: a hand clip gets its AI heading again", asked == ["describe"] and made[-1]["hook"] == "AI HEADING")
asked.clear()
s.last_check = 0.0
s._ai_check()
check("...and the AI checks again", asked[:1] == ["words"], asked)

# Pause pressed while the words judge was thinking: the second judge is not asked
asked.clear()
def words_then_pause(*a, **k):
    asked.append("words"); s.ai_paused = True
    return [{"start": 500, "end": 530, "score": 90}], 1
brain.judge_transcript = words_then_pause
s._ai_check()
check("paused mid-check: the second call is never made", asked == ["words"], asked)
s.ai_paused = False

# ---- the address the page uses
from fastapi.testclient import TestClient   # noqa: E402
from studio import server   # noqa: E402
web = TestClient(server.app, base_url="http://127.0.0.1:8765")
real_mine = live.mine
live.mine = lambda jid: s if jid == "lp" else None
r = web.post("/api/live/lp/ai", json={"paused": True})
check("the page pauses the AI", r.status_code == 200 and r.json()["ai_paused"] is True and s.ai_paused, (r.status_code, r.text[:200]))
r = web.post("/api/live/lp/ai", json={"paused": False})
check("...and carries on", r.status_code == 200 and not s.ai_paused)
check("only true or false", web.post("/api/live/lp/ai", json={"paused": "yes"}).status_code == 400)
check("someone else's recording, or one that ended: not found", web.post("/api/live/nope/ai", json={"paused": True}).status_code == 404)
s.ended = True
check("...a recording that has ended", web.post("/api/live/lp/ai", json={"paused": True}).status_code == 404)
live.mine = real_mine

page = (config.ROOT / "web" / "index.html").read_text(encoding="utf-8")
check("the live card: Pause AI / Resume AI beside Stop", 'data-act="liveai"' in page and '"Resume AI" : "Pause AI"' in page)
check("...the AI paused mark, the note, and the paused box", 'class="pill paused"' in page and "The AI is paused.</b>" in page and "AI checks · since" in page)

print(f"\n{'ALL PASSED' if not fails else str(len(fails)) + ' FAILED: ' + ', '.join(fails)}")
sys.exit(1 if fails else 0)
