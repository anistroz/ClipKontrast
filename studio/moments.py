"""Find Moments: clips of exactly what someone asks for.

A clipper types what they saw or want, as bluntly as they like: "mizo doing the shark mission", "when he crashed the
plane", "every clutch win", "funny reactions". The moment is found from everything known about the video, each
pointing at the same seconds from a different side:

- what was said (the whole transcript, matched on the words of the request and the ways people say them: English,
  Hinglish in Roman letters, Hindi script, slang, game names),
- what viewers wrote in the stream's chat at that moment,
- the video's chapters and the timestamps in its description,
- how much was happening (loudness, a raised voice, laughs, chat bursts) for requests about a kind of moment
  ("funny", "clutch") rather than one event,
- and, where a picture can be had, what is on screen (a mission title, a shark), checked by the AI's eyes.

The AI then reads the stretches that point at the request and says exactly where the asked moment starts and ends,
and how sure it is. Only moments that really are what was asked come back: a request that can't be found says so,
rather than handing back some other clip.
"""
import math
import re

import numpy as np

from . import ai, brain, config, roman

MAX_QUERY = 200
CHAT_LAG = 6                 # seconds between a moment and the chat typing about it
SURE = 55                    # how sure the AI must be for a moment to be clipped as the one asked for
CLOSE = 35                   # below SURE but at least this: kept as "the closest match" when nothing is sure
MAX_LOOKS = 6                # pictures checked by the AI's eyes, at most, per request
SHOWN = 20                   # moments at least this sure are listed for the person to pick from (the rest aren't)
MAX_LISTED = 10              # moments listed, at most
MAP_POINTS = 160             # points on the stream map: where the request's words were said or typed

# The quick choices under the box: requests about a kind of moment, not one event. They are found from what happened
# (reactions, chat, loudness) as much as from words.
CHIPS = {"funny reactions": "laughing, joking, a funny reaction or fail that makes people laugh",
         "clutch wins": "a clutch play: winning against the odds at the last second, a 1vX, a close escape",
         "epic fails": "a big fail: crashing, dying in a silly way, a plan going badly wrong",
         "emotional moments": "an emotional moment: heartfelt, sad, grateful, a big reveal or a speech",
         "high-energy scenes": "the most hyped, loudest, most chaotic stretch: shouting, action, chat going wild"}
VIBE_WORDS = re.compile(r"\b(funny|funniest|laugh\w*|hilarious|reaction\w*|clutch\w*|fail\w*|emotional|sad|crying|cry|"
                        r"hype\w*|rage\w*|angry|best|epic|crazy|insane|wild|scary|jump ?scares?|wholesome|moments?)\b", re.I)

# Words in a request that say nothing about where the moment is.
STOP = set("""a an the of in on at to for from with and or but is are was were be been being am it its this that these those
there here then when where while who what which how his her their our my your me him them she he they we you i
do does did doing done make makes made get gets got find show give clip clips clipped moment moments part parts bit
time times video stream streamer live just only also very really some any all every each one ones
ka ki ke ko se me mein main hai hain tha thi the wala wali wale jab jaha jahan kab kya kaise karte karta karti kar
raha rahi rahe hua hui hue tha bhi aur ya woh wo yeh ye isme usme uska uski unka unki""".split())

EXPAND_SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "kind": {"type": "STRING"},
        "terms": {"type": "ARRAY", "items": {"type": "STRING"}},
        "phrases": {"type": "ARRAY", "items": {"type": "STRING"}},
        "look": {"type": "STRING"},
        "meaning": {"type": "STRING"},
    },
    "required": ["kind", "terms", "look", "meaning"],
}

EXPAND = """Someone wants clips of one thing from a long video and typed this request (it may be blunt, misspelled,
Hinglish or Hindi):
<request>{query}</request>

The video: "{title}" by {uploader}.{game}

Help find it in the video's transcript, its live chat and its chapters. Return:
- kind: "event" if they want one particular happening (a mission, a scene, a thing someone did or said), "vibe" if
  they want a kind of moment that can happen many times (funny, clutch, fails, hype, emotional).
- terms: up to 24 single words that would appear in the speech or chat around that moment. Include the request's
  own key words, their plural and short forms, how they are said and typed in India (Hinglish in Roman letters, e.g.
  "shaark", and Hindi script, e.g. "शार्क"), slang, and names in the game that go with it (a mission's real name,
  a place, a vehicle, a weapon, a character). No common words like "the", "bro", "game".
- phrases: up to 8 short phrases (2 to 4 words) likely said or typed at that moment.
- look: one short line on what the screen would show at that moment (for checking a frame), in plain English.
- meaning: the request rewritten as one clear English sentence.
"""

LOCATE = """You find exact moments in a video for a clipper. They asked for:
<request>{query}</request>
which means: {meaning}

The video: "{title}" by {uploader}.{game}

Below are stretches of the video that may hold it. Each line starts with [seconds]. (LOUD) means the sound jumped,
(LAUGH) real laughter or cheering, (CHAT: "...") what live viewers typed right then. {extra}

{stretches}

Find where the asked moment really happens. Rules:
- Return only moments that ARE what was asked (for a kind of moment, the best examples of it). Nothing that only
  mentions it in passing, a recap of it, or a different moment. If none of these stretches has it, return [].
- score: how sure you are, 0 to 100, that this is the asked moment (not how viral it is). 90+ only when the words,
  the chat or the chapter make it plain.
- start: 2 to 6 seconds before the moment begins, on the line that sets it up. end: once it has played out and the
  reaction has landed, on a finished sentence. {min_len} to {max_len} seconds long.
- At most {n} moments, best first.
- hook: the big text on the clip, 3 to 7 punchy words, in the language spoken (Hinglish in Roman letters for Hindi).
  title: a short post title. description: one line. hashtags: 3 to 6 without #. reason: in a few words, what shows
  this is the asked moment (what was said, what chat typed, the chapter).
"""

READ_ALL = """You find exact moments in a video for a clipper. They asked for:
<request>{query}</request>
which means: {meaning}

The video: "{title}" by {uploader}.{game}

Below is the timestamped transcript of part of the video. Each line starts with [seconds]. (LOUD) means the sound
jumped, (LAUGH) real laughter or cheering, (CHAT: "...") what live viewers typed right then.

{transcript}

Return the moments in this part that ARE what was asked (for a kind of moment, the best examples of it), or [] if
there are none. score: how sure you are, 0 to 100, that it is what was asked. start 2 to 6 seconds before it begins,
end once it has played out, {min_len} to {max_len} seconds long. At most {n}. hook: 3 to 7 punchy words in the
language spoken (Hinglish in Roman letters for Hindi). title, description (one line), hashtags (3 to 6, no #),
reason: what shows it is the asked moment.
"""

LOOK = """Look at this frame from a video. Does it show this: {look}
Answer with one line: YES or NO, then how sure you are from 0 to 100. Example: "YES 80"."""

LOCATE_SCHEMA = {"type": "ARRAY", "items": {"type": "OBJECT", "properties": dict(brain.SCHEMA["items"]["properties"]),
                                            "required": brain.SCHEMA["items"]["required"]}}


def clean_query(v) -> str:
    """What a person typed into the box: one line, printable, and short enough for a prompt."""
    s = " ".join("".join(ch if ch.isprintable() else " " for ch in str(v or "")).split())
    return s[:MAX_QUERY]


def _game_note(game) -> str:
    return f" The game is {game}." if game else ""


def _norm(word: str) -> str:
    """A word as compared: lower case, no punctuation; Hindi script spelled in Roman letters first."""
    w = str(word or "")
    if roman.has_hindi(w):
        w = roman.to_roman(w)
    return re.sub(r"[^\w]", "", w.lower())


def _content_words(text: str) -> list:
    out = []
    for w in re.split(r"[\s,./!?;:()\"'-]+", text or ""):
        n = _norm(w)
        if len(n) >= 3 and n not in STOP and not n.isdigit() and n not in out:
            out.append(n)
    return out


def is_vibe(query: str) -> bool:
    """A request for a kind of moment ("funny reactions", "clutch wins") rather than one event."""
    q = query.lower().strip()
    return q in CHIPS or bool(VIBE_WORDS.search(q)) and len(_content_words(VIBE_WORDS.sub(" ", q))) <= 1


def expand(query: str, title: str = "", uploader: str = "", game: str = "") -> tuple:
    """(what to look for, tokens used): {"kind", "terms", "phrases", "look", "meaning"}. The AI widens the request into
    the words people would really say and type; without it, the request's own words (and the quick choice's meaning)
    are used."""
    own = _content_words(query)
    plan = {"kind": "vibe" if is_vibe(query) else "event", "terms": own, "phrases": [],
            "look": CHIPS.get(query.lower().strip(), query), "meaning": CHIPS.get(query.lower().strip(), query)}
    if not config.ai_ready() or brain.ai_resting():
        return plan, 0
    try:
        out, _model, spent = brain.ask_ai(EXPAND.format(query=brain._safe(query, MAX_QUERY), title=brain._safe(title) or "unknown",
                                                        uploader=brain._safe(uploader) or "unknown", game=_game_note(game)),
                                          EXPAND_SCHEMA, purpose="Find moments: understanding the request")
    except Exception:  # noqa: BLE001 - the request's own words still find most moments
        return plan, 0
    if not isinstance(out, dict):
        return plan, spent
    terms = list(own)
    for t in out.get("terms") or []:
        n = _norm(t)
        if len(n) >= 3 and n not in STOP and n not in terms:
            terms.append(n)
    phrases = []
    for p in out.get("phrases") or []:
        n = " ".join(_norm(x) for x in str(p).split() if _norm(x))
        if len(n.split()) >= 2 and n not in phrases:
            phrases.append(n)
    kind = "vibe" if str(out.get("kind", "")).lower().startswith("vibe") else "event"
    if plan["kind"] == "vibe":
        kind = "vibe"          # one of the quick choices, or plainly a kind of moment, whatever the AI thought
    return {"kind": kind, "terms": terms[:32], "phrases": phrases[:8],
            "look": brain._safe(out.get("look") or plan["look"], 200),
            "meaning": brain._safe(out.get("meaning") or plan["meaning"], 240)}, spent


def _matches(word: str, term: str) -> bool:
    """Is this spoken or typed word the term, as people say and spell it? ("sharks", "shaark" and "shark")"""
    if not word or not term:
        return False
    if word == term:
        return True
    if len(term) >= 4 and (word.startswith(term) and len(word) - len(term) <= 3 or term.startswith(word) and len(word) >= 4
                           and len(term) - len(word) <= 2):
        return True
    a, b = brain._skeleton(word), brain._skeleton(term)
    return len(term) >= 4 and len(a) >= 3 and a == b


def parse_marks(description: str) -> list:
    """Timestamps written in a video's description ("1:23:45 Shark mission"): [(seconds, text)]."""
    out = []
    for line in str(description or "").splitlines():
        m = re.search(r"(?<![\d:])(\d{1,2}):(\d{2})(?::(\d{2}))?(?![\d:])", line)
        if not m:
            continue
        h, mi, se = (int(m.group(1)), int(m.group(2)), int(m.group(3))) if m.group(3) else (0, int(m.group(1)), int(m.group(2)))
        if mi >= 60 or se >= 60:
            continue
        text = (line[:m.start()] + " " + line[m.end():]).strip(" -–—:|•")
        if text:
            out.append((h * 3600 + mi * 60 + se, text[:120]))
    return out


def evidence(plan: dict, words: list, n: int, chat=None, chapters=(), marks=(), names="") -> tuple:
    """How strongly each second of the video points at the request, and what points there: (per-second score,
    [(second, where, text)]). Words that come up all the time in this video count for less than rare ones, and the
    streamer's own name (in the channel and the title) counts for nothing: it's said and typed all through it."""
    ev = np.zeros(max(1, n), dtype=np.float32)
    hits = []
    own = _content_words(names)
    terms = [t for t in (plan.get("terms") or []) if not any(_matches(t, x) or _matches(x, t) for x in own)]
    if not terms and not plan.get("phrases"):
        return ev, hits
    normed = [(_norm(w.get("w", "")), w) for w in words]
    count = {t: 0 for t in terms}
    for nw, _w in normed:
        for t in terms:
            if _matches(nw, t):
                count[t] += 1
    for _t, _who, text in (chat or []):          # typed all through the chat too ("lol", "gg"): counts for less
        for x in _content_words(text):
            for t in terms:
                if _matches(x, t):
                    count[t] += 0.5
    hours = max(0.25, n / 3600)
    weight = {t: 3.0 / math.sqrt(max(1.0, c / (6 * hours))) for t, c in count.items()}    # common in this video: less
    for i, (nw, w) in enumerate(normed):
        for t in terms:
            if _matches(nw, t):
                sec = int(w["s"])
                if 0 <= sec < n:
                    ev[sec] += weight[t]
                    hits.append((sec, "said", w.get("w", "")))
                break
    for p in plan.get("phrases") or []:
        ps = p.split()
        for i in range(len(normed) - len(ps) + 1):
            if all(_matches(normed[i + k][0], ps[k]) for k in range(len(ps))):
                sec = int(normed[i][1]["s"])
                if 0 <= sec < n:
                    ev[sec] += 5.0
                    hits.append((sec, "said", p))
    seen_people = set()
    for t, who, text in (chat or []):
        tw = _content_words(text)
        got = [term for term in terms if any(_matches(x, term) for x in tw)]
        if got:
            sec = int(t - CHAT_LAG)
            key = (sec // 20, who)
            if 0 <= sec < n and (not who or key not in seen_people):
                seen_people.add(key)
                ev[sec] += min(2.0, 0.5 * max(weight[g] for g in got))
                hits.append((sec, "chat", text[:80]))
    for k, (start, title) in enumerate(chapters or []):
        if any(_matches(x, term) for x in _content_words(title) for term in terms):
            end = chapters[k + 1][0] if k + 1 < len(chapters) else start + 600
            a, b = max(0, int(start)), min(n, int(end))
            if b > a:
                ev[a:b] += 0.8
                ev[a] += 6.0
                hits.append((a, "chapter", title[:80]))
    for sec, text in (marks or []):
        if any(_matches(x, term) for x in _content_words(text) for term in terms) and 0 <= sec < n:
            ev[int(sec)] += 8.0
            hits.append((int(sec), "description", text[:80]))
    if ev.any():
        ev = np.convolve(ev, np.ones(25, dtype=np.float32), mode="same")      # what points at the same half minute
    return ev, hits


def stretches(ev: np.ndarray, hits: list, want: int, span: int = 90) -> list:
    """The strongest separate stretches the evidence points at: [(from, to, strength, [hit texts])], best first."""
    out = []
    if not len(ev) or ev.max() <= 0:
        return out
    floor = max(2.5, float(ev.max()) * 0.2)
    left = ev.copy()
    while len(out) < want:
        peak = int(np.argmax(left))
        if left[peak] < floor:
            break
        a, b = max(0, peak - span // 2), min(len(ev), peak + span // 2)
        near = sorted((h for h in hits if a - 30 <= h[0] <= b + 30), key=lambda h: (h[1] == "said", h[0]))
        out.append((a, b, float(left[peak]), near[:12]))      # chapters, description and chat first: they say the most
        left[max(0, peak - span): peak + span] = 0
    return out


def _excerpt(lines, a, b, pad=45) -> list:
    return [l for l in lines if a - pad <= l["s"] <= b + pad]


def _frame_at(t: float, source: str = "", url: str = "") -> bytes:
    """One picture from the video at second t: from the file when it's here, else fetched from the link."""
    import subprocess
    if source:
        try:
            r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(0.0, t):.2f}", "-i", str(source), "-frames:v", "1",
                                "-vf", "scale=640:-2", "-f", "image2", "-c:v", "mjpeg", "-"], capture_output=True, timeout=40)
            if r.returncode == 0 and r.stdout:
                return r.stdout
        except Exception:  # noqa: BLE001
            pass
    if url:
        try:
            from . import media
            import base64
            got = media.frame(url, t=t)
            img = str(got.get("image") or "")
            if img.startswith("data:") and not got.get("thumb"):
                return base64.b64decode(img.split(",", 1)[1])
        except Exception:  # noqa: BLE001
            pass
    return b""


def _looks_like(look: str, jpeg: bytes) -> int:
    """How sure the AI's eyes are that this frame shows the asked thing: -100 (plainly not) to 100, 0 if unknown."""
    if not jpeg or not look:
        return 0
    try:
        text, _a, _b = ai.see(LOOK.format(look=brain._safe(look, 200)), jpeg, timeout=60)
    except Exception:  # noqa: BLE001
        return 0
    m = re.search(r"\b(YES|NO)\b\D{0,10}(\d{1,3})?", str(text or ""), re.I)
    if not m:
        return 0
    sure = min(100, int(m.group(2))) if m.group(2) else 60
    return sure if m.group(1).upper() == "YES" else -sure


def find_moments(query, words, db, duration, title="", uploader="", n=3, min_len=15, max_len=60, log=print, game=None,
                 voice=None, chat=None, events=None, chapters=(), description="", marks=None, source="", url="",
                 source_offset=0.0, url_offset=0.0):
    """Clips of what was asked for, best first: (clips, {"model", "tokens", "note", "found"}). `words`, the per-second
    arrays, `chapters` and `marks` (timestamps from the description) are counted from the start of the stretch; `chat`
    is brain.find_clips' chat dict. A frame is taken from `source` at second + source_offset, or from the link `url` at
    second + url_offset."""
    query = clean_query(query)
    total = int(math.ceil(duration)) + 1
    msgs = (chat or {}).get("msgs") or []
    plan, tokens = expand(query, title, uploader, game)
    marks = list(marks) if marks is not None else parse_marks(description)
    ev, hits = evidence(plan, words, total, msgs, chapters, marks, f"{uploader} {title}")
    cz = (chat or {}).get("z")
    z = brain.loud_zscore(db)
    near_chat = (lambda s, e: bool(cz is not None and len(cz) and cz[int(max(0, s)): int(e) + 8].max(initial=0) > 1.5))
    lines = brain.make_lines(words, z, near_chat if cz is not None else None, events)
    for l in lines:
        if l.get("chat") and chat:
            l["say"] = brain.chat_says(msgs, l["s"], l["e"], (chat or {}).get("offset", 0.0))
    vibe = plan["kind"] == "vibe"
    sig = brain.moment_scores(db, words, voice, cz, events) if vibe else None
    found, model, ask_n = [], None, max(1, min(int(n), 10))
    ai_on = config.ai_ready() and not brain.ai_resting() and not brain.small_ai()
    near = stretches(ev, hits, max(4, ask_n * 3))
    if vibe and sig is not None and len(sig):
        # a kind of moment: where the most happened counts as much as the words
        for c in brain.moment_candidates(db, words, ask_n * 2, min_len, max_len, duration, voice, "", cz, events):
            a, b = int(c["start"]), int(c["end"])
            if not any(min(b, y) - max(a, x) > 0 for x, y, _s, _h in near):
                near.append((a, b, 2.0, []))
    if ai_on and near:
        blocks = []
        for a, b, _s, h in near[:12]:
            ex = _excerpt(lines, a, b)
            if not ex:
                continue
            why = "; ".join(f"{w} at {s}s: {brain._safe(t, 60)}" for s, w, t in h if w != "said")[:300]
            blocks.append(f"--- Stretch {a}s to {b}s{(' · ' + why) if why else ''}\n{brain._fmt(ex)}")
        if blocks:
            extra = ("Chapters of the video: " + "; ".join(f"{int(s)}s {brain._safe(t, 60)}" for s, t in chapters[:40])
                     if chapters else "")
            prompt = LOCATE.format(query=brain._safe(query, MAX_QUERY), meaning=plan["meaning"], title=brain._safe(title) or "unknown",
                                   uploader=brain._safe(uploader) or "unknown", game=_game_note(game), extra=extra,
                                   stretches="\n\n".join(blocks), min_len=min_len, max_len=max_len, n=ask_n)
            try:
                out, model, spent = brain.ask_ai(prompt, LOCATE_SCHEMA, purpose="Find moments: pinning down the moment")
                tokens += spent
                found = [c for c in out if isinstance(c, dict)]
            except Exception as e:  # noqa: BLE001
                log(f"Find moments: the AI couldn't check the likely stretches ({str(e)[:80]})")
    if ai_on and (not found or max((brain._num(c.get("score")) for c in found), default=0) < SURE):
        # Nothing the words or chat pointed at was it (a moment nobody named out loud): the AI reads all of it.
        t, step = 0.0, brain.WINDOW_SEC - brain.OVERLAP_SEC
        while t < duration:
            a, b = t, min(duration, t + brain.WINDOW_SEC)
            chunk = [l for l in lines if a <= l["s"] < b]
            t += step
            if len(chunk) < 3:
                continue
            prompt = READ_ALL.format(query=brain._safe(query, MAX_QUERY), meaning=plan["meaning"], title=brain._safe(title) or "unknown",
                                     uploader=brain._safe(uploader) or "unknown", game=_game_note(game),
                                     transcript=brain._fmt(chunk), min_len=min_len, max_len=max_len, n=ask_n)
            try:
                out, model, spent = brain.ask_ai(prompt, LOCATE_SCHEMA, purpose="Find moments: reading the whole video")
                tokens += spent
                found += [c for c in out if isinstance(c, dict) and a - 5 <= brain._num(c.get("start"), -1) < b]
            except Exception as e:  # noqa: BLE001
                log(f"Find moments: part {a:.0f}-{b:.0f}s couldn't be read ({str(e)[:80]})")
                if brain.ai_resting():
                    break
    note = ""
    if not model:
        # No AI to read it: the stretches the words, chat and chapters point at most strongly, as they are.
        top = float(ev.max()) if len(ev) and ev.max() > 0 else 1.0
        for a, b, strength, h in near[:ask_n]:
            peak = (a + b) // 2          # where the evidence is strongest: the clip starts just before its first sign
            first = min((s for s, _w, _t in h if peak - 25 <= s <= peak + 10), default=peak)
            found.append({"start": max(0.0, first - 6), "end": first - 6 + max(min_len, min(max_len, 40)),
                          "score": int(min(90, 40 + 50 * strength / top)) if h else 60, "hook": "", "title": query[:80],
                          "description": "", "hashtags": [],
                          "reason": "Found from " + ", ".join(sorted({w for _s, w, _t in h}) or {"the sound"}) + "."})
        if found:
            note = "No AI was answering, so the moment was found from the words, chat and chapters alone."
    # The AI's eyes on what's on screen, when a picture can be had: a frame that plainly shows the asked thing makes a
    # moment surer, one that plainly doesn't makes it less sure.
    found.sort(key=lambda c: -brain._num(c.get("score")))
    if plan.get("look") and plan["kind"] == "event" and (source or url) and ai_on:
        for c in [c for c in found if brain._num(c.get("score")) >= CLOSE][:MAX_LOOKS]:      # only ones that could be it
            s, e = brain._num(c.get("start")), brain._num(c.get("end"))
            mid = (s + e) / 2
            seen = _looks_like(plan["look"], _frame_at(mid + source_offset, source, "") or _frame_at(mid + url_offset, "", url))
            c["_seen"] = seen
            if seen:
                c["score"] = int(max(0, min(100, brain._num(c.get("score")) + seen * 0.2)))
                if seen >= 50:
                    c["reason"] = (str(c.get("reason") or "") + " It's on screen too.").strip()
        found.sort(key=lambda c: -brain._num(c.get("score")))
    sure = [c for c in found if brain._num(c.get("score")) >= SURE]
    closest = False
    if not sure:
        sure = [c for c in found if brain._num(c.get("score")) >= CLOSE][:1]
        closest = bool(sure)
    clips, listed = [], []
    for c in found:
        if brain._num(c.get("score")) < SHOWN:
            break                                   # best first: the rest are too weak to be worth showing
        s, e = brain._snap(c, lines, words, min_len, max_len, duration) if words else (
            round(brain._num(c.get("start")), 2), round(min(duration, brain._num(c.get("end"))), 2))
        if e - s < min(min_len, duration) - 1 or brain._overlaps(s, e, listed):
            continue
        clip = brain._tidy(c, s, e, game)
        if not clip["hook"]:
            clip["hook"] = query[:40].upper()
        pick = c in sure and len(clips) < n
        clip["reason"] = ("Closest match to “" if closest and pick else "Matches “" if pick else "Maybe “") + query[:60] + "”: " + (
            clip["reason"] or "found in the video.")
        clip["asked"] = query
        clip["evidence"] = proof(hits, lines, s, e, c.get("_seen", 0))
        clip["picked"] = pick
        listed.append(clip)
        if pick:
            clips.append(clip)
        if len(listed) >= MAX_LISTED:
            break
    clips.sort(key=lambda c: c["start"])
    if not clips:
        note = (f"Couldn't find “{query}” in this video. Try the words someone would say at that moment, or the name "
                "of the mission, place or thing, or choose a part of the video to look in.")
    elif closest:
        note = f"Nothing matched “{query}” for sure, so the closest match was clipped. Check it before posting."
    heat = []
    if len(ev):
        top = float(ev.max()) or 1.0
        step = max(1, int(math.ceil(len(ev) / MAP_POINTS)))
        heat = [round(float(ev[i:i + step].max()) / top, 3) if top > 0 else 0.0 for i in range(0, len(ev), step)][:MAP_POINTS]
    return clips, {"model": model, "tokens": tokens, "note": note, "found": len(clips), "kind": plan["kind"],
                   "moments": listed, "map": heat, "closest": closest, "meaning": plan["meaning"],
                   "searched": {"seconds": int(duration), "words": len(words), "chat": len(msgs), "chapters": len(chapters or []),
                                "marks": len(marks), "screen": any(c.get("_seen") for c in found), "ai": bool(model)}}


def proof(hits, lines, s, e, seen=0) -> dict:
    """What shows a moment is the asked one, for the person to see: a line said, what chat typed (and how many
    typed it), the chapter or the description's timestamp, and whether the AI saw it on screen."""
    near = [h for h in hits if s - 12 <= h[0] <= e + 12]
    said = next((h for h in near if h[1] == "said"), None)
    line = ""
    if said:
        l = next((l for l in lines if l["s"] - 1 <= said[0] <= l["e"] + 1), None)
        line = brain._text(l["text"] if l else said[2], 90)
    chat = [h[2] for h in near if h[1] == "chat"]
    uniq = []
    for m in chat:
        m = brain._text(m, 40)
        if m and m not in uniq:
            uniq.append(m)
    chapter = next((brain._text(h[2], 60) for h in near if h[1] in ("chapter", "description")), "")
    return {"said": line, "chat": uniq[:3], "chat_n": len(chat), "chapter": chapter,
            "screen": "yes" if seen >= 50 else "no" if seen <= -50 else ""}
