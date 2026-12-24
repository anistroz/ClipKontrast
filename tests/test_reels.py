"""Reels: the words chosen for the screen, the edit and its checks, exact times, and who may see a reel. No engine, no AI needed.

    python tests/test_reels.py"""
import json
import os
import sys
import tempfile
from pathlib import Path

tmp = tempfile.mkdtemp(prefix="ck-reels-")
os.environ.update(CLIPKONTRAST_DATA=tmp, DATABASE_URL="", CLIPKONTRAST_ACCOUNTS="0", CLIPKONTRAST_FETCH_MODEL="0", CLIPKONTRAST_AI_KEY="",
                  CLIPKONTRAST_WHISPER="0", CLIPKONTRAST_UPDATE_CHECK="0")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from studio import reellook, reelplan as R  # noqa: E402

bad = 0


def ok(name, cond, extra=""):
    global bad
    bad += not cond
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"  {extra}"))


def talk(text, gap=.3, start=.1):
    out, t = [], start
    for w in text.split():
        if w == "|":
            t += 1.0
            continue
        out.append({"w": w, "s": round(t, 2), "e": round(t + gap - .04, 2)})
        t += gap
    return out


words = talk("Over the last 12 months I've purchased more than 12,000 physical products from eBay. That I've then resold on Amazon for more than six "
             "figures in pure profit. And the best part is I've done it all from home.")
N = R.fr(words[-1]["e"] + .4)
beats = R.rule_beats(words, [])
ed = R.make_edit(beats, words, [], N)
said = lambda g, w=words: " ".join(w[i]["w"] for i in range(g[0], g[1] + 1))
bigs = [said(g) for s in ed["shots"] for g in s["big"]]
ok("the rules cover every word, in order", [s["from"] for s in ed["shots"]] == [0] + [s["to"] + 1 for s in ed["shots"][:-1]] and ed["shots"][-1]["to"] == len(words) - 1)
ok("every shot has a big word and none is filler", all(s["big"] for s in ed["shots"]) and not any(R.norm(b) in R.STOP for b in bigs), bigs)
ok("shots are neither crumbs nor endless", all(.6 <= sum(b - a for a, b in s["src"]) / 30 <= 4.3 for s in ed["shots"]), [s["src"] for s in ed["shots"]])

# the AI's answer is tidied: the heart of a line, a number with its unit, never the opposite of what was said
w2 = talk("whereas that same dollar at 35 would be a third as much my argument there is not that you should not quit your job")
p = {"beats": [{"from": 0, "to": 5, "big": [3, 5], "chest": [], "swap": [], "tone": "normal"}, {"from": 6, "to": 11, "big": [9, 11], "tone": "normal"},
               {"from": 12, "to": 17, "big": [13, 13], "chest": [16, 17], "tone": "strike"}, {"from": 18, "to": 23, "big": [21, 21], "tone": "normal"}]}
e2 = R.make_edit(p, w2, [], 300)
b2 = [said(g, w2) for s in e2["shots"] for g in s["big"]]
ok("\"dollar at 35\" becomes \"35\"", b2[0] == "35", b2)
ok("\"third as much\" becomes \"third\"", b2[1] == "third", b2)
ok("\"not quit\" keeps its not", b2[3] == "not quit", b2)
ok("nothing is struck out that wasn't denied", e2["shots"][2]["tone"] == "normal")
e4 = R.make_edit({"beats": [{"from": 0, "to": 2, "big": [2, 2], "tone": "normal"}, {"from": 3, "to": 7, "big": [7, 7], "tone": "normal"}]}, talk("that I got this quick release clasp here"), [], 200)
ok("a beat of nothing but small words gets no big word", e4["shots"][0]["big"] == [] and len(e4["shots"]) == 2, e4["shots"][0]["big"])
hi = talk("mere ko farak padta nahi hai jo karna hai main wahi karunga")
e3 = R.make_edit({"beats": [{"from": 0, "to": 11, "big": [2, 3], "tone": "normal"}]}, hi, [], 200)
ok("Hindi: \"farak padta\" is shown with its nahi", said(e3["shots"][0]["big"][0], hi) == "farak padta nahi", said(e3["shots"][0]["big"][0], hi))

ok("a mishearing can be put right, another word can't be swapped in", R.sounds_like("deals", "Reels") and R.sounds_like("shots", "Shorts") and R.sounds_like("ebay.com", "eBay") and not R.sounds_like("rainbows", "roses")
   and not R.sounds_like("was", "Well") and not R.sounds_like("12,000", "20,000") and not R.sounds_like("love", "adore"))
sw = R.make_edit({"beats": [{"from": 0, "to": 7, "big": [2, 2], "swap": [[5, 5], [7, 7]], "tone": "normal"}]}, talk("the great business was very lucrative and gratifying"), [], 200)
sp_ = R.compile_plan(sw, talk("the great business was very lucrative and gratifying"), "wine")["SHOTS"][0]["top"]
ok("quick lists: a line's small words wait until the line before has gone", len(sp_) == 3 and all(t >= a["out"] for a, b in zip(sp_, sp_[1:]) for t, _ in b["lead"]), sp_)

# an AI that answers badly
good = {"beats": [{"from": 0, "to": len(words) - 1, "big": [3, 4], "tone": "normal"}]}
ok("a plan that misses words is not used", not R._sound({"beats": [{"from": 0, "to": 5, "big": [3, 4]}]}, words) and R._sound(good, words))
calls = []


def fake(prompt, schema, purpose):
    calls.append(purpose)
    if "misheard" in purpose:
        return {"topic": "x", "fix": [{"n": 9, "word": "12,000"}, {"n": 900, "word": "nope"}, {"n": 13, "word": "eBay"}, {"n": -4, "word": "x"}]}
    return {"beats": beats["beats"]}


got = R.ai_beats(words, [], fake)
ok("the AI is asked for misheard words, then the plan; odd answers are dropped", len(calls) == 2 and set(got["fix"]) <= {9, 13}, (calls, got["fix"]))
try:
    R.ai_beats(words, [], lambda *a: {"beats": [{"from": 0, "to": 2, "big": [0, 0], "tone": "normal"}], "topic": "", "fix": []})
    ok("a plan that never fits the words is refused", False)
except ValueError:
    ok("a plan that never fits the words is refused", True)

# exact times, and what a removed shot does to everything after it
P = R.compile_plan(ed, words, "billboard")
ed_ = [0.0] + P["CUTS"] + [P["END"]]
ok("each big word lands when it is said", all(any(abs(e["at"] - w["s"]) < .05 for w in words) for s in P["SHOTS"] for e in s["top"]))
ok("cuts are on whole frames and in order", all(abs(c * 30 - round(c * 30)) < 1e-6 for c in P["CUTS"]) and ed_ == sorted(ed_))
cut = json.loads(json.dumps(ed))
gone = cut["shots"].pop(1)
cut["shots"][1]["cut"] = gone["cut"]                    # the first shot ends the way it did before
Q = R.compile_plan(R.clean(cut, words, N), words, "billboard")
lost = sum(b - a for a, b in gone["src"]) / 30
ok("a removed shot closes up", abs(P["END"] - Q["END"] - lost) < .02 and abs(P["SHOTS"][2]["top"][0]["at"] - Q["SHOTS"][1]["top"][0]["at"] - lost) < .04)
ok("only what changed is made again", [R.shot_key(P, k) for k in range(len(P["SHOTS"]))][0] == R.shot_key(Q, 0))
one = json.loads(json.dumps(ed))
one["shots"][-1]["big"] = [[one["shots"][-1]["from"], one["shots"][-1]["from"]]]
O = R.compile_plan(R.clean(one, words, N), words, "billboard")
same = [R.shot_key(P, k) == R.shot_key(O, k) for k in range(len(P["SHOTS"]))]
ok("one changed word means one shot", same.count(False) == 1 and not same[-1], same)
ok("another style means every shot", all(R.shot_key(P, k) != R.shot_key(R.compile_plan(ed, words, "wine"), k) for k in range(len(P["SHOTS"]))))

slow = talk("this is slow | | and then it goes on for a while")
es = R.make_edit(R.rule_beats(slow, []), slow, [], 300)
before = sum(b - a for s in es["shots"] for a, b in s["src"])
R.tighten(es, slow)
es = R.clean(es, slow, 300)
T = R.compile_plan(es, slow, "wine")
ok("long pauses are taken out and the words stay in order", sum(b - a for s in es["shots"] for a, b in s["src"]) < before and
   [w["w"] for w in T["WORDS"]] == [w["w"] for w in slow] and all(a["s"] <= b["s"] for a, b in zip(T["WORDS"], T["WORDS"][1:])))

# an edit from the page is never trusted
kinds = {"p1": "image", "s1": "sound", "f1": "font"}
clean = lambda **k: R.clean({**json.loads(json.dumps(ed)), **k}, words, N, kinds.get)


def refused(f):
    try:
        f()
        return False
    except R.BadEdit:
        return True


def shot(**k):
    e = json.loads(json.dumps(ed))
    e["shots"][0].update(k)
    return lambda: R.clean(e, words, N, kinds.get)


ok("words that aren't there are refused", refused(shot(big=[[0, 999]])) and refused(shot(big=[["a", "b"]])) and refused(shot(to=5000)))
ok("times outside the video are refused", refused(shot(src=[[0, 10 ** 9]])) and refused(shot(src=[[50, 20]])) and refused(shot(src=[[0, float("nan")]])) and refused(shot(src=[])))
ok("a shot shorter than a third of a second is refused", refused(shot(src=[[0, 4]])))
ok("empty and odd edits are refused", all(refused(lambda x=x: R.clean(x, words, N)) for x in (None, [], {}, {"shots": []}, {"shots": "x"}, {"shots": [1]})))
ok("a picture that isn't in the library is refused", refused(shot(media={"id": "../../etc/passwd", "how": "full"})) and refused(shot(media={"id": "s1"})))
ok("a library picture is kept", shot(media={"id": "p1", "how": "card"})()["shots"][0]["media"] == {"id": "p1", "how": "card"})
c = clean(color="red;}", font="../x", handle="  @me\n\n<b> ", fix={"0": "<img>", "x": "y", "9999": "z"}, sound={"bed": "auto", "music": 60, "fx": 60}, evil="x")
ok("only known settings get through", "color" not in c and "font" not in c and "evil" not in c and c["handle"] == "@me <b>" and set(c["fix"]) == {"0"}, c.get("fix"))
ok("a colour, a font and a library font are kept", clean(color="#FF3B30", font="tall")["color"] == "#ff3b30" and clean(font="lib:f1")["font"] == "lib:f1" and "font" not in clean(font="lib:zz"))
ok("a volume off the scale is refused", refused(lambda: clean(sound={"bed": "auto", "music": 5000})) and refused(lambda: clean(sound={"bed": "lib:zz"})))
ok("saving an edit twice changes nothing", R.clean(clean(color="#112233"), words, N) == clean(color="#112233"))
ok("captions with no words, and a shot with no big word, still make a plan", all(
    R.compile_plan(R.clean({**json.loads(json.dumps(ed)), "captions": False, "shots": [{**s, "big": [], "chest": None} for s in ed["shots"]]}, words, N), words, st)["END"] > 1 for st in R.STYLES))

# a copied look: whatever the AI says, only known choices and colours come out
seen = {"palette": [["#101010", .5]], "accents": [["#c6f432", 900]], "light": .3}
wild = {"name": "x" * 500, "summary": 5, "background": {"kind": "rm -rf", "colors": ["#zzz", 4, "#112233"]}, "big": {"use": True, "font": "comic", "color": "#C5F030", "place": "nowhere",
        "head_covers_it": "true"}, "captions": {"words": 9999, "color": "url(x)"}, "scenes": {"share": 9, "kinds": ["x", "chart"]}, "extras": "all", "cut": None}
sp = reellook.clean(wild, seen)
ok("a wild answer becomes a safe look", sp["background"]["kind"] == "room" and sp["big"]["font"] == "grotesk_heavy" and sp["big"]["place"] == "behind_head" and sp["captions"]["words"] == 5 and
   sp["captions"]["color"] == "#ffffff" and len(sp["name"]) <= 32 and sp["scenes"]["kinds"] == ["chart"] and sp["scenes"]["share"] == .5 and sp["extras"] == [])
ok("its colour is the one really measured in the reel", sp["big"]["color"] == "#c6f432", sp["big"]["color"])
ok("no answer at all is still a look", reellook.clean(None, {})["big"]["color"] == "#ffffff" and reellook.describe(reellook.clean([], {}))["colors"])
mine = R._spec(sp, {"color": "#ff0000", "font": "tall", "back": "white"})
ok("the person's own colour, font and background go over a copied look", mine["big"]["color"] == "#ff0000" and mine["big"]["font"] == "condensed" and mine["background"]["kind"] == "white_studio" and sp["big"]["color"] == "#c6f432")

# the reels themselves: whose they are, what the page may see, coming back after a restart
from studio import auth, config, ctx, db, reels  # noqa: E402
db.init()
me = auth.local_user().id
t = reels._tidy([{"w": "who", "s": 0.1, "e": .3}, {"w": "had$700,000", "s": .3, "e": 1.3}, {"w": "—", "s": 1.4, "e": 1.5}, {"w": " by  ", "s": 1.35, "e": 9.0}, {"w": "late", "s": 50, "e": 51}], 2.0)
import numpy as np  # noqa: E402
snd = (np.random.default_rng(1).normal(0, 3000, 16000 * 10) * np.repeat([1, 1, 1, 1, 0, 1, 1, 1, 1, 0], 16000)).astype(np.int16)
ok("a talk mostly missed by the English model is noticed", reels._share_heard(snd, [{"w": "a", "s": 0, "e": 1.5}]) < .45 and reels._share_heard(snd, [{"w": "a", "s": i * .4, "e": i * .4 + .3} for i in range(25)]) > .9)
ok("words are tidied: a price glued to its neighbour comes apart, dashes and late words go", [w["w"] for w in t] == ["who", "had", "$700,000", "by"] and all(a["e"] <= b["s"] + 1e-6 for a, b in zip(t, t[1:])) and t[-1]["e"] <= 2.0, t)
reels._put = lambda *a, **k: None                       # nothing is made here
src = Path(tmp) / "raw.mp4"
src.write_bytes(b"x")
with ctx.as_user(me):
    r = reels.create(src, "My <first>\n reel")
    ok("a new reel waits its turn, with a clean title", r["status"] == "preparing" and r["title"] == "My <first> reel" and not src.exists())
    pub = reels.public(r)
    ok("the page never sees where files are or whose they are", not {"user", "source", "from", "edit", "keys"} & set(pub) and tmp not in json.dumps(pub))
    ok("only a reel's own files can be asked for", all(reels.media_path(r, n) is None for n in ("reel.json", "../reel.json", "take.mp4", "look_../x.jpg", "words.json", "log-prep.txt", "voice.wav")))
    try:
        reels.make(r, "billboard")
        ok("a reel still being prepared can't be made", False)
    except reels.Problem as e:
        ok("a reel still being prepared can't be made", "still being worked on" in str(e))
    try:
        reels._style(me, "../../x")
        ok("a style is one of ours or one of theirs", False)
    except reels.Problem:
        ok("a style is one of ours or one of theirs", reels._style(me, "wine") == ("wine", None))
with ctx.as_user("u_somebody"):
    ok("nobody else can open it", reels.get(r["id"]) is None and reels.listing() == [])
with ctx.as_user(me):
    ok("odd ids are not looked up", reels.get("../" + r["id"]) is None and reels.get("") is None and reels.get(None) is None)
with ctx.as_user(me):
    (reels._dir(r) / "words.json").write_text(json.dumps(words), encoding="utf-8")
    r.update(status="failed", failed_at="_make", frames=N, edit=ed, error="x")
    reels.save(r)
    reels._reels.clear()
    reels._loaded.clear()
    again = reels.get(r["id"])
    ok("reels are still there after a restart", again and again["title"] == r["title"] and again["edit"] == ed)
    reels.retry(again)
    ok("Try again carries on from the step that failed", again["status"] == "making" and again["error"] is None)
    ok("memory and disk problems are said in plain words", "out of memory" in reels._say(RuntimeError("cv2.error: Insufficient memory")) and "drive is full" in reels._say(OSError(28, "No space left on device")))
    ok("other problems never show code", "Traceback" not in reels._say(RuntimeError("KeyError: 'x'")) and "KeyError" not in reels._say(reels.Problem("KeyError: 'x'")))
    reels.delete(again)
    ok("deleting takes the folder with it", not reels._dir(r).exists() and reels.get(r["id"]) is None)
    try:
        reels.copy_look(Path(tmp) / "x.mp4")
        ok("copying a look without an AI key is refused in plain words", False)
    except reels.Problem as e:
        ok("copying a look without an AI key is refused in plain words", "Google AI key" in str(e))

print("\n" + ("Something failed" if bad else "All good"))
sys.exit(1 if bad else 0)
