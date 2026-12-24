"""Find Moments: a clipper types what they want ("mizo doing shark mission", "funny reactions") and gets clips of
exactly that, found from the whole transcript, the chat replay, the chapters and the description's timestamps, the
AI pinning down where it starts and ends, and the AI's eyes on the screen when a picture can be had."""
import os, subprocess, sys, tempfile
from pathlib import Path
os.environ.update(CLIPKONTRAST_DATA=tempfile.mkdtemp(prefix="pc-find-"), DATABASE_URL="", CLIPKONTRAST_ACCOUNTS="0",
                  CLIPKONTRAST_FETCH_MODEL="0", CLIPKONTRAST_WHISPER="0", CLIPKONTRAST_UPDATE_CHECK="0",
                  CLIPKONTRAST_PUBLIC_URL="http://127.0.0.1:8765")
sys.path.insert(0, ".")
import numpy as np  # noqa: E402
from studio import auth, brain, config, ctx, db, jobs, media, moments, transcribe  # noqa: E402
db.init()
fails = []


def check(n, got, want=True):
    ok = want(got) if callable(want) else got == want
    print(("PASS " if ok else "FAIL ") + n + ("" if ok else f"   got {got!r}")); ok or fails.append(n)


def stream_words(total, events):
    """A long Hinglish stream: chatter every few seconds, and the given lines at their seconds."""
    filler = ["bhai chal aage chalte hain", "yaar ye car dekh kitni fast hai", "chat kaisa hai sab", "ok ok wait karo",
              "police peeche hai bhaago", "ye wala road lete hain", "bro paisa kam hai abhi", "haan haan theek hai"]
    ws, t, k = [], 0.0, 0
    lines = sorted(events.items())
    while t < total:
        due = [x for x in lines if x[0] <= t]
        text = due[0][1] if due else filler[k % len(filler)]
        if due:
            lines.remove(due[0])
        for i, w in enumerate(text.split()):
            ws.append({"w": w, "s": round(t + i * 0.35, 2), "e": round(t + i * 0.35 + 0.3, 2)})
        t += 4.0 + (k % 3)
        k += 1
    return ws


TOTAL = 3 * 3600
SHARK = 6010
words = stream_words(TOTAL, {SHARK - 8: "ab ye wala mission karte hain chalo", SHARK: "dekho shaark aa gaya bhai shark",
                             SHARK + 6: "bhaago bhaago shark se bacho", SHARK + 14: "kya scene tha yaar shark mission done",
                             3200: "kal shark dekhi thi aquarium mein"})
db_ = np.random.default_rng(1).normal(-30, 2, TOTAL + 1).astype(np.float32)
chat_msgs = [(SHARK + 7 + i, f"v{i}", m) for i, m in enumerate(["SHARK 🦈", "shark lol", "SHAAARK", "bhaag mizo", "shark aagayi"])]
chat_msgs += [(100 + i * 60, f"n{i}", "hi mizo") for i in range(100)]

# ---- the settings
check("the request is cleaned and kept short", jobs.clean_options({"find": "  mizo   doing\nshark mission  "})["find"], "mizo doing shark mission")
check("...long requests are cut to the limit", len(jobs.clean_options({"find": "x" * 900})["find"]), moments.MAX_QUERY)
check("...an exact part wins over a request (there's nothing to look for)",
      "find" not in jobs.clean_options({"range_start": 60, "range_end": 100, "exact": True, "find": "shark"}))
check("quick choices and kinds of moments are 'vibe', a happening is an 'event'",
      [moments.is_vibe(q) for q in ("funny reactions", "clutch wins", "mizo doing shark mission", "when he crashed the plane")],
      [True, True, False, False])
check("timestamps in a description are read", moments.parse_marks("Intro 0:00\n1:40:05 Shark mission\n12:30 - Heist\nnot a time 99"),
      [(0, "Intro"), (6005, "Shark mission"), (750, "Heist")])
check("spellings people use match: shaark, sharks, शार्क and shark", [moments._matches(moments._norm(w), "shark") for w in ("shaark", "Sharks!", "शार्क", "sharp")],
      [True, True, True, False])

# ---- no AI: the words, the chat and the description alone find it
config.ai_ready = lambda: False
clips, info = moments.find_moments("mizo doing shark mission", words, db_, TOTAL, "GTA 6 LIVE", "Mizo Plays", n=1,
                                   chat={"msgs": chat_msgs, "z": None, "offset": 0.0}, marks=[(SHARK - 5, "Shark mission")])
check("no AI: the shark mission is found from what was said, typed and the description",
      [(c["start"], c["end"]) for c in clips], lambda v: len(v) == 1 and SHARK - 15 <= v[0][0] <= SHARK + 2 and v[0][1] >= SHARK + 6)
check("...not the time someone only mentioned a shark an hour earlier", all(abs(c["start"] - 3200) > 120 for c in clips))
check("...it says what it matched", clips and clips[0]["reason"].startswith("Matches “mizo doing shark mission”") and clips[0]["asked"] == "mizo doing shark mission")
check("...and that no AI was answering", "No AI was answering" in info["note"])
clips, info = moments.find_moments("शार्क मिशन", words, db_, TOTAL, n=1, chat={"msgs": chat_msgs, "z": None})
check("a request in Hindi script finds the same moment", [c["start"] for c in clips], lambda v: len(v) == 1 and abs(v[0] - SHARK) < 20)
clips, info = moments.find_moments("plane crash at the airport", words, db_, TOTAL, n=2)
check("something that never happens: no clip, and a plain note on what to try",
      (clips, "Couldn't find “plane crash at the airport”" in info["note"]), ([], True))

# ---- with the AI: it widens the request, then pins down the moment; it's never handed some other clip
config.ai_ready = lambda: True
brain.small_ai = lambda: False
asked = []


def fake_ask(prompt, schema=None, purpose="", timeout=None, **k):
    asked.append((purpose, prompt))
    if "understanding the request" in purpose:
        return ({"kind": "event", "terms": ["shark", "shaark", "शार्क", "jaws", "machhli"], "phrases": ["shark aa gaya"],
                 "look": "a big shark in the water near the player", "meaning": "Mizo playing the mission with the shark."}, "m", 30)
    if "pinning down" in purpose:
        return ([{"start": SHARK - 7, "end": SHARK + 24, "score": 92, "category": "shock", "hook": "SHARK AA GAYA",
                  "title": "Mizo vs the shark", "description": "d", "hashtags": ["gta6"], "reason": "she says shark, chat spams it"},
                 {"start": 3195, "end": 3225, "score": 20, "category": "other", "hook": "X", "title": "t", "description": "d",
                  "hashtags": [], "reason": "only a mention"}], "m", 60)
    return ([], "m", 10)


brain.ask_ai = fake_ask
clips, info = moments.find_moments("mizo doing shark mission", words, db_, TOTAL, "GTA 6 LIVE", "Mizo Plays", n=3,
                                   chat={"msgs": chat_msgs, "z": None}, marks=[(SHARK - 5, "Shark mission")])
check("with the AI: exactly the asked moment, nothing else", [(round(c["start"]), c["hook"]) for c in clips],
      lambda v: len(v) == 1 and abs(v[0][0] - (SHARK - 7)) <= 2 and v[0][1] == "SHARK AA GAYA")
check("...the passing mention an hour earlier is left out (the AI wasn't sure)", all(abs(c["start"] - 3195) > 60 for c in clips))
locate = next(p for pu, p in asked if "pinning down" in pu)
check("...the AI read the stretch around the moment, with what chat typed and the description's timestamp",
      ("dekho shaark aa gaya" in locate, "description at" in locate, "chat at" in locate), (True, True, True))
check("...the request widened into the ways people say it", "understanding the request" in asked[0][0])
check("...the reading-the-whole-video pass wasn't needed", not any("reading the whole video" in pu for pu, _ in asked))

# nothing named it out loud: the AI reads all of it
asked.clear()


def fake_ask2(prompt, schema=None, purpose="", timeout=None, **k):
    asked.append((purpose, prompt))
    if "understanding the request" in purpose:
        return ({"kind": "event", "terms": ["glitch"], "phrases": [], "look": "the car stuck in a wall", "meaning": "a funny car glitch"}, "m", 10)
    if "reading the whole video" in purpose and "[7200" in prompt:
        return ([{"start": 7202, "end": 7230, "score": 81, "category": "funny", "hook": "CAR WALL MEIN", "title": "t",
                  "description": "d", "hashtags": [], "reason": "she reacts to the car stuck"}], "m", 40)
    return ([], "m", 10)


brain.ask_ai = fake_ask2
clips, info = moments.find_moments("car stuck in the wall", words, db_, TOTAL, n=1)
check("a moment no one named: the AI reads the whole video, part by part, and finds it",
      ([round(c["start"]) for c in clips], sum(1 for pu, _ in asked if "reading the whole video" in pu) >= 10),
      lambda v: v[0] and abs(v[0][0] - 7202) <= 4 and v[1])

# the AI's eyes: a frame that plainly doesn't show it lowers the score below 'sure'
brain.ask_ai = fake_ask
seen = []
moments._frame_at = lambda t, source="", url="": (seen.append(round(t)), b"jpeg")[1] if (source or url) else b""
moments.ai.see = lambda prompt, image, timeout=None: ("YES 90", 1, 1)
clips, info = moments.find_moments("mizo doing shark mission", words, db_, TOTAL, n=1, chat={"msgs": chat_msgs, "z": None},
                                   url="https://www.youtube.com/watch?v=abcdefghijk", url_offset=100.0)
check("the AI's eyes check the screen at the moment (on the video's own clock)", seen, lambda v: v and abs(v[0] - (SHARK + 8.5 + 100)) <= 3)
check("...and a frame that shows it says so", clips and "on screen too" in clips[0]["reason"])

# ---- the whole pipeline, on a real file
work = Path(tempfile.mkdtemp(prefix="pc-find-work-"))
src = work / "stream.mp4"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=0x223344:size=640x360:rate=15", "-f", "lavfi",
                "-i", "sine=f=300:sample_rate=48000", "-t", "200", "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac", str(src)], check=True)
short = stream_words(200, {120: "dekho shaark aa gaya bhai shark", 126: "bhaago bhaago shark se bacho", 134: "shark mission done"})
transcribe.model_ready = lambda: True
transcribe.transcribe = lambda audio, on_progress=None, on_words=None: [dict(w) for w in short if w["s"] < len(audio) / 16000]
jobs._pick_language = lambda job, o, yt, audio, resuming=False: (job.__setitem__("lang", "en"), ("en", yt))[1]
pipe = []


def fake_ask3(prompt, schema=None, purpose="", timeout=None, **k):
    pipe.append(purpose)
    if "understanding the request" in purpose:
        return ({"kind": "event", "terms": ["shark"], "phrases": [], "look": "a shark", "meaning": "the shark mission"}, "m", 10)
    if "pinning down" in purpose:
        return ([{"start": 118, "end": 142, "score": 90, "category": "shock", "hook": "SHARK AA GAYA", "title": "t",
                  "description": "d", "hashtags": [], "reason": "she says shark"}], "m", 20)
    return ([], "m", 5)


brain.ask_ai = fake_ask3
moments._frame_at = lambda t, source="", url="": b""
user = auth.local_user()
with ctx.as_user(user.id):
    job = jobs.create({"type": "file", "path": str(src), "name": "Mizo day 3"},
                      {"find": "mizo doing shark mission", "max_clips": 3, "layout": "blur", "zoom": False}, enqueue=False)
    jobs._run_job(job)
ms = job.get("moments") or []
check("pipeline: nothing is made yet, the moments are listed to pick from", (job["status"], job["clips"], job["stage"], len(ms)),
      ("done", [], "Pick the moments to clip", 1))
check("...the shark mission, picked by default, with its proof", [(round(m["start"]), round(m["end"]), m["picked"], m["evidence"]["said"][:5]) for m in ms],
      lambda v: v and 115 <= v[0][0] <= 121 and v[0][1] >= 134 and v[0][2] and v[0][3] == "dekho")
check("...a map of the stream for the page, and what was searched", (len(job["find"]["map"]) > 10, job["find"]["searched"]["words"] > 100, job["find"]["status"]),
      (True, True, "ready"))
check("...the AI didn't pick 'best clips' instead", "Video: finding clips" not in pipe and "Video: final pick" not in pipe)
jobs._q.put = lambda *a, **k: None          # the clip is made right here instead of by the worker
with ctx.as_user(user.id):
    made = jobs.make_moments(job["id"], [ms[0]["id"]])
c = next(x for x in job["clips"] if x["id"] == made[0])
check("picking it makes exactly that clip", (len(made), c["moment"], ms[0]["clip"], round(c["start"]), c["reason"].startswith("Matches “mizo doing shark mission”")),
      (1, ms[0]["id"], made[0], round(ms[0]["start"]), True))
wds = __import__("json").loads((Path(job["dir"]) / "words.json").read_text())
with ctx.as_user(user.id):
    jobs.render_one(job, c, wds)
check("...and it's rendered", (c["status"], (Path(job["dir"]) / "clips" / (c.get("file") or "x")).is_file()), ("done", True))
try:
    with ctx.as_user(user.id):
        jobs.make_moments(job["id"], [ms[0]["id"]])
    check("the same moment can't be made twice", False)
except ValueError:
    check("the same moment can't be made twice", True)

# refine: a more detailed request, answered from what was kept, without hearing it again
heard_before = len(pipe)
transcribe.transcribe = lambda *a, **k: (_ for _ in ()).throw(AssertionError("heard again"))
jobs.submit = lambda fn: fn()


def fake_ask4(prompt, schema=None, purpose="", timeout=None, **k):
    if "understanding the request" in purpose:
        return ({"kind": "event", "terms": ["bacho", "bhaago"], "phrases": [], "look": "x", "meaning": "running from the shark"}, "m", 5)
    if "pinning down" in purpose:
        return ([{"start": 150, "end": 176, "score": 85, "category": "shock", "hook": "BHAAGO", "title": "t", "description": "d",
                  "hashtags": [], "reason": "she runs"}], "m", 10)
    return ([], "m", 5)


brain.ask_ai = fake_ask4
with ctx.as_user(user.id):
    f = jobs.refine(job["id"], "running away from the shark")
ms = job["moments"]
check("refine: answered from the kept transcript (nothing heard again), with the new moment listed",
      (job["find"]["status"], job["find"]["query"], [m.get("clip") is not None for m in ms]),
      lambda v: v[0] == "ready" and v[1] == "running away from the shark" and v[2].count(True) == 1 and len(v[2]) == 2)
try:
    with ctx.as_user(user.id):
        jobs.refine(job["id"], "ab")
    check("refine: too short a request is refused plainly", False)
except ValueError as e:
    check("refine: too short a request is refused plainly", "a little more" in str(e))

brain.ask_ai = lambda prompt, schema=None, purpose="", timeout=None, **k: (
    {"kind": "event", "terms": ["volcano"], "phrases": [], "look": "x", "meaning": "a volcano"} if "understanding" in purpose else [], "m", 5)
transcribe.transcribe = lambda audio, on_progress=None, on_words=None: [dict(w) for w in short if w["s"] < len(audio) / 16000]
with ctx.as_user(user.id):
    job2 = jobs.create({"type": "file", "path": str(src), "name": "Mizo day 3"},
                       {"find": "volcano erupting", "max_clips": 3, "layout": "blur", "zoom": False}, enqueue=False)
    jobs._run_job(job2)
check("pipeline: something not in the video gives no random clips, and says so",
      (job2["clips"], job2.get("moments"), job2["stage"], "Couldn't find" in job2["ai"]["note"]), ([], [], "Done, but that moment wasn't found", True))

# ---- the routes: Pro, with one free find a day
from fastapi.testclient import TestClient  # noqa: E402
from studio import pro, server  # noqa: E402
cl = TestClient(server.app, base_url="http://127.0.0.1:8765", headers={"Origin": "http://127.0.0.1:8765"})
pro.has = lambda f: False
server.media.site_allowed = lambda u: True
server.media.check_youtube = lambda u: None
jobs.enqueue = lambda j: None
r1 = cl.post("/api/jobs", json={"url": "https://www.youtube.com/watch?v=abcdefghijk", "options": {"find": "shark mission"}})
r2 = cl.post("/api/jobs", json={"url": "https://www.youtube.com/watch?v=abcdefghijk", "options": {"find": "shark mission"}})
check("free plan: one find a day, then the upgrade card (402) with a plain reason", (r1.status_code, r2.status_code, "free find for today" in r2.text),
      (200, 402, True))
r3 = cl.post("/api/jobs", json={"url": "https://www.youtube.com/watch?v=abcdefghijk", "options": {"find": "ab"}})
check("...a request too short to look for is refused plainly (400)", (r3.status_code, "a little more" in r3.text), (400, True))
r4 = cl.post("/api/jobs", json={"url": "https://www.youtube.com/watch?v=abcdefghijk", "options": {}})
check("...ordinary clipping isn't counted or blocked", r4.status_code, 200)
pro.has = lambda f: True
r5 = cl.post("/api/jobs", json={"url": "https://www.youtube.com/watch?v=abcdefghijk", "options": {"find": "shark mission"}})
check("Pro: as many finds as they like", r5.status_code, 200)
r6 = cl.post(f"/api/jobs/{job['id']}/moments", json={"ids": []})
check("making nothing is refused plainly", (r6.status_code, "Pick at least one" in r6.text), (400, True))
check("the plan lists Find Moments as Pro, and older Pro licences get it too", ("find" in server.plans.FEATURES, "find" in server.plans.ADDED_LATER), (True, True))

print("\n" + ("ALL PASSED" if not fails else f"{len(fails)} FAILED: {fails}"))
sys.exit(1 if fails else 0)
