"""Reels: one person's raw talking video, turned into a finished vertical reel in a style they pick.

    prepare    the take is cropped on the face and heard, a first edit is made (the AI picks the big words when there is a key),
               and one moment is drawn in all twelve styles, so the person sees themselves in each before choosing
    cut out    the person is cut out of the background, frame by frame, while they look (once per reel)
    make       every shot is drawn on its own and joined with the sound. A later change only draws the shots it touches
    looks      a style copied from a finished reel somebody likes: its colours, type, layout and cuts, never its words or people

The drawing is done by studio/reel/work.py in programs of its own, at low priority, so the app stays quick. It needs OpenCV and a
small cut-out model (MODNet, Apache-2.0), fetched the first time a reel is made: about 100 MB, once.

Each reel is a folder in the person's own data, with a reel.json that says where it stands. One heavy step runs at a time."""
import hashlib
import importlib
import json
import os
import queue
import re
import shutil
import subprocess
import sys
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import config, ctx, edit, faces, library, load, reelplan, roman, transcribe, whisper

WORK = Path(__file__).with_name("reel") / "work.py"
SAMPLE = Path(__file__).with_name("reel") / "sample"
OPENCV = "opencv-python-headless==5.1.0.95"
MODNET = config.MODELS_DIR / "cutout" / "modnet_webcam.onnx"
MODNET_URL = (config.env("CLIPKONTRAST_CUTOUT_URL") or "https://github.com/yakhyo/modnet/releases/download/weights/modnet_webcam.onnx").strip()
MODNET_SHA = "de03cc16f3c91f25b7c2f0b42ea1a8d34f40a752234f3887572655e744e55306"
MAX_SEC, MIN_SEC = 180, 3
MAX_LOOKS = 60
NO_WINDOW = 0x08000000 if os.name == "nt" else 0
LOW = (0x00004000 if os.name == "nt" else 0) | NO_WINDOW           # below-normal priority on Windows; nice() elsewhere
ID = re.compile(r"r[0-9a-f]{16}")
LOOK_ID = re.compile(r"l[0-9a-f]{12}")
SFX = ("whoosh", "swoosh", "hit", "boom", "pop", "glitch", "bass", "shutter")

_lock = threading.RLock()
_reels: dict = {}                  # id -> reel
_loaded: set = set()               # users whose reels have been read from disk
_procs: dict = {}                  # reel id -> its running programs
_q: "queue.PriorityQueue" = queue.PriorityQueue()
_n = 0
tools = {"doing": False, "percent": 0, "note": "", "error": ""}


class Problem(RuntimeError):
    """Something went wrong that can be said to the person as it is."""


class Gone(BaseException):
    """The reel was deleted or stopped while it was being worked on."""


# ================================================================ what the engine needs
def have_cv() -> bool:
    try:
        importlib.import_module("cv2")
        importlib.import_module("onnxruntime")
        return True
    except Exception:  # noqa: BLE001 - missing, or it won't load on this computer
        return False


def tools_ready() -> bool:
    return MODNET.is_file() and faces.MODEL.is_file() and have_cv()


def _pip(*what):
    p = subprocess.run([sys.executable, "-m", "pip", "install", "--disable-pip-version-check", "-q", *what], capture_output=True, text=True,
                       timeout=1800, creationflags=NO_WINDOW)
    if p.returncode:
        print(f"  Couldn't install {what}: {(p.stderr or p.stdout)[-600:]}", flush=True)
    importlib.invalidate_caches()


def ensure_tools(note=lambda t: None):
    """OpenCV, the face finder and the cut-out model, fetched once. Raises Problem when they can't be had."""
    if tools_ready():
        return
    if config.env("CLIPKONTRAST_FETCH_MODEL", "1") == "0":
        raise Problem("The reel maker isn't downloaded on this computer.")
    from . import fetch_model
    note("Getting the reel maker ready (once, about 100 MB)")
    tools.update(doing=True, percent=0, error="")
    try:
        if not have_cv():
            for name, args in (("cv2", ("--no-deps", OPENCV)), ("onnxruntime", ("onnxruntime",))):
                try:
                    importlib.import_module(name)
                except Exception:  # noqa: BLE001
                    _pip(*args)
            if not have_cv():
                raise Problem("The reel maker couldn't be installed. Check the internet connection, then press Try again.")
        if not faces.ensure():
            raise Problem("The reel maker couldn't be downloaded. Check the internet connection, then press Try again.")
        if not MODNET.is_file():
            MODNET.parent.mkdir(parents=True, exist_ok=True)
            part = MODNET.with_suffix(".part")
            try:
                fetch_model._download(MODNET_URL, part, (0, 100), progress=tools)
                if hashlib.sha256(part.read_bytes()).hexdigest() != MODNET_SHA:
                    raise Problem("The reel maker didn't download properly. Press Try again.")
                part.replace(MODNET)
            except Problem:
                part.unlink(missing_ok=True)
                raise
            except Exception as e:  # noqa: BLE001 - what is there is carried on from next time
                raise Problem(f"The reel maker couldn't be downloaded. {fetch_model._why(e)}")
    finally:
        tools["doing"] = False


# ================================================================ the reels
def root(uid: str) -> Path:
    return config.user_dir(uid) / "reels"


def _dir(r) -> Path:
    return root(r["user"]) / r["id"]


def save(r):
    ctx.bump(r["user"])
    d = _dir(r)
    with _lock:
        if r["id"] not in _reels:
            return
        text = json.dumps(r)
        tmp = d / f"reel.json.{os.getpid()}.tmp"
        try:
            tmp.write_text(text, encoding="utf-8")
            for wait in (.05, .2, .6, 0):
                try:
                    tmp.replace(d / "reel.json")
                    return
                except PermissionError:                  # an antivirus reading it for a moment: written with the next change
                    time.sleep(wait)
        except OSError:
            pass


def _set(r, **k):
    if r["id"] not in _reels:
        raise Gone()
    r.update(k)
    save(r)


def _load(uid: str):
    with _lock:
        if uid in _loaded:
            return
        _loaded.add(uid)
        try:
            dirs = [p for p in root(uid).iterdir() if ID.fullmatch(p.name)]
        except OSError:
            dirs = []
        for p in dirs:
            try:
                r = json.loads((p / "reel.json").read_text(encoding="utf-8"))
                if r.get("id") == p.name and r.get("user") == uid:
                    _reels[r["id"]] = r
            except (OSError, ValueError):
                pass
        again = [r for r in _reels.values() if r["user"] == uid and r["status"] in ("preparing", "making")]
    for r in again:                                      # cut short by the app closing: carried on
        _put(_prepare if r["status"] == "preparing" else _make, r)
    for r in [r for r in _reels.values() if r["user"] == uid and r["status"] in ("looks", "ready") and not (_dir(r) / "matte.mp4").is_file()]:
        _put(_matte, r, low=True)


def listing() -> list:
    uid = ctx.uid()
    _load(uid)
    with _lock:
        return [public(r) for r in sorted((r for r in _reels.values() if r["user"] == uid), key=lambda r: -r["created"])]


def get(rid: str):
    """The reel, only if it belongs to whoever is asking."""
    if not ID.fullmatch(rid or ""):
        return None
    _load(ctx.uid())
    r = _reels.get(rid)
    return r if r and r["user"] == ctx.uid() else None


def public(r) -> dict:
    keep = ("id", "created", "title", "status", "stage", "progress", "error", "style", "looks", "looking", "seconds", "v", "made", "by", "lang", "two", "hero", "post_title", "post_text")
    out = {k: r.get(k) for k in keep}
    out["edited"] = bool(r.get("dirty"))
    return out


def detail(r) -> dict:
    """Everything the editor needs: the words, the edit, and where each shot starts."""
    d = _dir(r)
    words = json.loads((d / "words.json").read_text(encoding="utf-8")) if (d / "words.json").is_file() else []
    out = public(r)
    out["words"] = [w["w"] for w in words]
    out["times"] = [[w["s"], w["e"]] for w in words]
    out["edit"] = r.get("edit")
    out["frames"] = r.get("frames", 0)
    out["shots"] = [k for k in r.get("keys") or []]
    return out


def create(source: Path, name: str, start=None, end=None, lang="auto", words=None, move=True) -> dict:
    """A new reel from a video file (moved into its folder) or a stretch of one already here (start and end, in seconds)."""
    uid = ctx.uid()
    _load(uid)
    rid = "r" + uuid.uuid4().hex[:16]
    r = {"id": rid, "user": uid, "created": time.time(), "title": re.sub(r"\s+", " ", str(name or "Reel")).strip()[:100] or "Reel", "status": "preparing",
         "stage": "Waiting", "progress": 0, "error": None, "style": None, "looks": [], "v": 0, "lang": lang if lang in whisper.LANGUAGES else "auto"}
    r["asked"] = r["lang"]
    d = root(uid) / rid
    d.mkdir(parents=True)
    ext = Path(source).suffix.lower() if re.fullmatch(r"\.[a-z0-9]{2,5}", Path(source).suffix.lower()) else ".mp4"
    try:
        if move:
            shutil.move(str(source), d / f"source{ext}")
            r["source"] = f"source{ext}"
        else:
            r["from"] = str(source)
        r["span"] = [start, end]
        if words:
            (d / "given.json").write_text(json.dumps(words), encoding="utf-8")
    except OSError:
        shutil.rmtree(d, ignore_errors=True)
        raise
    with _lock:
        _reels[rid] = r
    save(r)
    _put(_prepare, r)
    return r


def rename(r, title: str):
    t = re.sub(r"\s+", " ", str(title or "")).strip()[:100]
    if t:
        _set(r, title=t)


def delete(r):
    with _lock:
        _reels.pop(r["id"], None)
    _kill(r["id"])
    _close_preview(r["id"])
    _now.pop(r["id"], None)
    ctx.bump(r["user"])
    for wait in (0, .3, 1):                              # Windows lets go of a file a moment after its program stops
        time.sleep(wait)
        shutil.rmtree(_dir(r), ignore_errors=True)
        if not _dir(r).exists():
            break


# ================================================================ running the engine
_now: dict = {}                    # reel id -> what is being worked on this moment, for whoever is watching. Never saved.
STEPS = ("get", "face", "hear", "think", "cut", "try", "draw", "sound")


def _lv(r) -> dict:
    return _now.setdefault(r["id"], {"steps": {}, "heard": [], "wave": None, "get": None, "faces": None, "draw": {}, "pic": None})


def _on(r, step, done=False):
    """A step began, or is done, with the time it took."""
    s = _lv(r)["steps"]
    if done:
        s[step] = [s.get(step, [time.time()])[0], time.time()]
    else:
        s[step] = [time.time(), None]


def _wave(audio, n=140) -> list:
    """How loud the talk is along the way, 0 to 100: its picture on the page."""
    import numpy as np
    x = np.abs(np.asarray(audio, np.float32))
    k = max(1, len(x) // n)
    v = np.sqrt((x[:k * (len(x) // k)].reshape(-1, k) ** 2).mean(1))[:n]
    top = float(np.percentile(v, 97)) or 1.0
    return [int(round(min(1.0, float(a) / top) ** .8 * 100)) for a in v]


def _getting(r, text: str):
    """The first time: something big is being downloaded. Said with how much of it is here."""
    m = re.search(r"about (\d+) MB", text)
    _lv(r)["get"] = {"what": re.sub(r"\s*\(.*\)", "", text), "of": int(m.group(1)) if m else 0, "base": whisper.on_disk(), "tools": "reel maker" in text, "at": time.time()}


def live(r) -> dict:
    """What the page shows while a reel is being worked on: everything in it has really happened."""
    lv = _lv(r)
    now = time.time()
    out = {"status": r["status"], "stage": r["stage"], "progress": r["progress"], "error": r.get("error"), "looks": r["looks"], "looking": bool(r.get("looking")), "wave": lv["wave"], "frames": r.get("frames"),
           "steps": {k: {"done": v[1] is not None, "secs": round((v[1] or now) - v[0], 1)} for k, v in lv["steps"].items()}, "shots": lv["faces"],
           "first": (_dir(r) / "first.jpg").is_file(), "cut": (_dir(r) / "cut.webp").is_file(), "take": (_dir(r) / "take.mp4").is_file() and (_dir(r) / "info.json").is_file()}
    g = lv["get"]
    if g:
        mb = tools.get("percent", 0) * g["of"] // 100 if g["tools"] else (whisper.on_disk() - g["base"]) // 1048576
        out["get"] = {"what": g["what"], "mb": int(max(0, min(mb, g["of"] or mb))), "of": g["of"], "secs": round(now - g["at"])}
    ed = r.get("edit")
    f = _dir(r) / "words.json"
    try:
        words = json.loads(f.read_text(encoding="utf-8")) if f.is_file() else lv["heard"]
    except (OSError, ValueError):
        words = lv["heard"]
    out["words"] = [[w["w"], w["s"], w["e"]] for w in words[:900]]
    if ed and (f.is_file() or lv["steps"].get("think", [0, None])[1]):
        out["skip"] = ed.get("skip") or []
        out["big"] = [g for s in ed["shots"] for g in s["big"] + ([s["chest"]] if s.get("chest") else [])]
        out["fix"] = ed.get("fix") or {}
        out["secs"] = round(sum(b - a for s in ed["shots"] for a, b in s["src"]) / 30, 1)
    if lv["draw"]:
        out["draw"] = lv["draw"]
        out["pic"] = lv["pic"]
        out["left"] = lv.get("left")
    out["facing"] = lv.get("facing", 0)
    if "cut" in lv["steps"]:
        out["cutting"] = lv.get("cutting", 0)
    return out


def _env() -> dict:
    for k in SFX:
        edit.sound_file(k)
    return {**os.environ, "CK_YUNET": str(faces.MODEL), "CK_MODNET": str(MODNET), "CK_SFX": str(edit.SFX_DIR), "PYTHONIOENCODING": "utf-8",
            "OMP_NUM_THREADS": "2", "OPENBLAS_NUM_THREADS": "1"}


def _start(args, idle=False, **kw):
    pre = (lambda: os.nice(18 if idle else 8)) if os.name != "nt" else None
    return subprocess.Popen([sys.executable, str(WORK), *map(str, args)], stdout=subprocess.PIPE, text=True, encoding="utf-8", errors="replace",
                            env=_env(), creationflags=(0x00000040 | NO_WINDOW) if idle and os.name == "nt" else LOW, preexec_fn=pre, **kw)


def _kill(rid):
    for p in list(_procs.get(rid, ())):
        try:
            p.kill()
        except OSError:
            pass


def _run(r, args, on=lambda m: None, idle=False) -> dict:
    """One engine program, its progress lines given to `on` as they come. Returns the last line; raises Problem on failure."""
    log = _dir(r) / f"log-{args[0]}.txt"
    last = {}
    with log.open("a", encoding="utf-8") as err:
        p = _start(args, idle, stderr=err, stdin=subprocess.DEVNULL)
        _procs.setdefault(r["id"], []).append(p)
        try:
            for line in p.stdout:
                try:
                    m = json.loads(line)
                except ValueError:
                    continue
                last = m
                on(m)
            p.wait()
        finally:
            if p.poll() is None:
                p.kill()
            p.stdout.close()
            try:
                _procs[r["id"]].remove(p)
            except (KeyError, ValueError):
                pass
    if r["id"] not in _reels:
        raise Gone()
    if p.returncode or last.get("error"):
        raise Problem(last.get("error") or f"the reel engine stopped ({p.returncode})")
    return last


def _workers() -> int:
    """How many drawing programs at once: each wants a processor or two and over a gigabyte of memory."""
    free = load._state.get("ram_free", 99.0)
    cpus = os.cpu_count() or 2
    return max(1, min(8, cpus if cpus < 5 else cpus - 1, int(free / .9) or 1))


def _put(fn, r, low=False):
    global _n
    with _lock:
        _n += 1
        _q.put((1 if low else 0, _n, fn, r["id"]))


def _worker():
    while True:
        _, _, fn, rid = _q.get()
        r = _reels.get(rid)
        if not r:
            continue
        with ctx.as_user(r["user"]):
            try:
                fn(r)
            except Gone:
                pass
            except Exception as e:  # noqa: BLE001 - said on the reel's card
                print(f"  Reel {rid}: {type(e).__name__}: {e}", flush=True)
                if rid in _reels and fn not in (_matte, _rest_looks):
                    _set(r, status="failed", error=_say(e), stage="", failed_at=fn.__name__)


def _say(e) -> str:
    t = str(e)
    if isinstance(e, Problem) and not re.search(r"Error:|engine stopped", t):
        return t
    if "MemoryError" in t or "Insufficient memory" in t or "bad allocation" in t:
        return "This computer ran out of memory. Close other programs, then press Try again."
    if "No space left" in t or "WinError 112" in t or getattr(e, "errno", None) == 28:
        return "The drive is full. Free up some space, then press Try again."
    return "Something went wrong while making this reel. Press Try again. If it happens again, send us a bug report."


def start():
    threading.Thread(target=_worker, daemon=True, name="reels").start()
    threading.Thread(target=_sweep, daemon=True, name="reel-previews").start()


def retry(r):
    if r["status"] != "failed":
        return
    make = r.get("failed_at") == "_make" and (_dir(r) / "words.json").is_file()
    _set(r, status="making" if make else "preparing", error=None, stage="Waiting", progress=0)
    _put(_make if make else _prepare, r)


# ================================================================ prepare: the take, its words, the first edit, the twelve looks
def _source(r) -> Path:
    p = _dir(r) / r["source"] if r.get("source") else Path(r.get("from") or "")
    if not p.is_file():
        raise Problem("The video this reel was made from isn't here any more.")
    return p


def _prepare(r):
    from . import media
    d = _dir(r)
    _now.pop(r["id"], None)

    def get(t):
        _on(r, "get")
        _getting(r, t)
        _set(r, stage=t)
    ensure_tools(get)
    if _lv(r)["get"]:
        _on(r, "get", True)
        _lv(r)["get"] = None
    heard, thought, ears = [], [], ThreadPoolExecutor(2)

    def think(cuts, n):
        """The words are in and the cuts are known: the AI can choose while the picture is still being written."""
        ws = [w for w in heard[0].result() if w["s"] < n / 30 - .05]
        if len(ws) >= 3 and not r.get("edit"):
            _first_edit(r, ws, {"cuts": cuts, "n": n})
            _on(r, "think", True)
    if not (d / "info.json").is_file():
        src = _source(r)
        meta = media.probe(src)
        a, b = (r.get("span") or [None, None])
        a = max(0.0, float(a or 0))
        b = min(float(meta["duration"] or 0), float(b) if b else 1e9)
        if b - a > MAX_SEC + 1:
            raise Problem("A reel starts from up to 3 minutes of talking. For a longer video, use Clips from a long video first, then style a clip.")
        if b - a < MIN_SEC:
            raise Problem("That video is too short to make a reel from.")
        _set(r, stage="Finding your face", progress=2)
        _on(r, "face")

        def on_prep(m):
            if m.get("voice") and not heard and not (d / "words.json").is_file():       # listening starts while the picture is still being worked on
                heard.append(ears.submit(ctx.bind(lambda: _words(r, d, b - a, quiet=True))))
            _lv(r)["facing"] = int(m.get("p", _lv(r).get("facing", 0)))
            listed = isinstance(m.get("cuts"), list)     # where they are; the last line only says how many
            if listed:
                _lv(r)["faces"] = len(m["cuts"]) + 1
            if listed and "n" in m and heard and not thought and not r.get("edit"):
                thought.append(ears.submit(ctx.bind(lambda: think(m["cuts"], m["n"]))))
            if "p" in m:
                _step(r, 2 + .38 * m["p"])
        last = _run(r, ["prep", d, src, round(a, 3), round(b, 3)], on_prep)
        if last.get("error") == "noface" or not (d / "info.json").is_file():
            raise Problem("No face was found in this video. Reels need one person talking to the camera.")
        _on(r, "face", True)
    info = json.loads((d / "info.json").read_text(encoding="utf-8"))
    r.update(frames=info["n"], two=bool(info.get("two")), seconds=round(info["n"] / 30, 1))
    if not (d / "words.json").is_file():
        _set(r, stage="Listening to what you say", progress=42)
        words = [w for w in (heard[0].result() if heard else _words(r, d, info["n"] / 30)) if w["s"] < info["n"] / 30 - .05]
        for w in words[-1:]:
            w["e"] = min(w["e"], info["n"] / 30)
        if len(words) < 3:
            raise Problem("No talking was heard in this video. Reels are made from what you say.")
        (d / "words.json").write_text(json.dumps(words), encoding="utf-8")
    words = json.loads((d / "words.json").read_text(encoding="utf-8"))
    _set(r, stage="Picking the words that matter", progress=60)
    if not (d / "matte.mp4").is_file():                  # the processor is free while the AI thinks: the cut-out is started now
        threading.Thread(target=ctx.bind(lambda: _early_matte(r)), daemon=True).start()
    if thought:
        try:
            thought[0].result()
        except Exception as e:  # noqa: BLE001 - it is chosen again, below
            print(f"  Reel {r['id']}: early plan: {type(e).__name__}: {e}", flush=True)
    if not r.get("edit"):
        _first_edit(r, words, info)
        _on(r, "think", True)
    r["edit"] = reelplan.clean(r["edit"], words, info["n"])
    P = _plan(r, "billboard")
    (d / "plan.json").write_text(json.dumps(P), encoding="utf-8")
    r["hero"] = int(_run(r, ["pick", d, *reelplan.moments(P)]).get("f", 30))
    _set(r, stage="Trying styles on you", progress=66)
    _on(r, "try")
    order = list(reelplan.STYLES)
    n = min(_workers(), 3)
    groups = [order[i::n] for i in range(n)]
    done = []

    def on(m):
        if m.get("look") and not m.get("error"):
            done.append(m["look"])
            early = r["status"] == "preparing" and len(done) >= 4 and order[0] in done             # enough to start looking: the rest come in while someone swipes
            _set(r, looks=[s for s in order if s in done], **({"status": "looks", "stage": "", "progress": 100, "error": None} if early else
                                                              {"progress": 66 + int(33 * len(done) / len(order))} if r["status"] == "preparing" else {}))

    def some(g):
        try:
            _run(r, ["tryon", d, r["hero"], *g], on)
        except Problem:
            if r["status"] != "making":                  # stopped because one was picked already: nothing went wrong
                raise
    r["looking"] = True
    try:
        with ThreadPoolExecutor(n) as pool:
            list(pool.map(ctx.bind(some), groups))
    finally:
        r["looking"] = False
    if r["status"] == "making":
        return
    if len(done) < 6:
        raise Problem("the reel engine stopped (styles)")
    ctx.bump(r["user"])
    if r["status"] == "preparing":
        _set(r, status="looks", stage="", progress=100, error=None)
    if not (d / "matte.mp4").is_file():
        _put(_matte, r, low=True)
    if r.get("source"):                                  # the take is all that is needed from here
        (d / r["source"]).unlink(missing_ok=True)


def _step(r, p):
    if int(p) != int(r.get("progress") or 0):
        _set(r, progress=int(p))


def _words(r, d: Path, secs: float, quiet=False) -> list:
    """What is said, in the letters it goes on screen in, timed to the word."""
    from . import media
    given = d / "given.json"
    _on(r, "hear")
    if given.is_file():
        _on(r, "hear", True)
        return _tidy(json.loads(given.read_text(encoding="utf-8")), secs)
    wav = d / "hear.wav"
    media.extract_audio(d / "voice.wav", wav)
    audio = media.load_audio(wav)
    wav.unlink(missing_ok=True)
    lv = _lv(r)
    lv["wave"] = _wave(audio)

    def note(t):
        _getting(r, t)
        if not quiet:
            _set(r, stage=t)

    def live_words(ws):                                  # each line as soon as it is heard
        lv["get"] = None
        lv["heard"] = sorted(lv["heard"] + roman.words([dict(w) for w in ws]), key=lambda w: w["s"])
    def over():
        lv["heard"] = []
    words, r["lang"] = hear(audio, r.get("lang") or "auto", (r.get("asked") or "auto") == "auto", note, live_words, over)
    lv["heard"], lv["get"] = _tidy(roman.words(words), secs), None
    _on(r, "hear", True)
    return lv["heard"]


def hear(audio, lang="auto", unsure=True, note=lambda t: None, on_words=None, over=lambda: None) -> tuple:
    """(the words said, the language they were heard in), for one person talking. `unsure`: nobody said which language it is, so
    a result with hardly any words in it is heard again as Hindi. `over`: called when what was heard so far is thrown away."""
    if lang == "auto":
        try:
            got = whisper.detect(audio, note=note) if whisper.ENABLED else None
        except Exception:  # noqa: BLE001 - it can't tell: English, as for every other video
            got = None
        lang = got[0] if got else "en"
        lang = "hi" if lang == "ur" else lang
    if lang.startswith("en"):
        words = transcribe.transcribe(audio, on_words=on_words)
        if unsure and _share_heard(audio, words) < .45 and whisper.hinglish_ready():
            # most of the talking came out as nothing: the English model is hearing another language, most likely Hindi
            over()
            try:
                hl = whisper.hinglish(audio, on_words=on_words)
            except Exception:  # noqa: BLE001 - what the English model heard is used
                hl = []
            if _share_heard(audio, hl) > _share_heard(audio, words) + .2:
                words, lang = hl, "hi"
        return words, lang
    words = []
    if lang == "hi" and whisper.hinglish_ready():
        try:
            words = whisper.hinglish(audio, on_words=on_words)
        except Exception:  # noqa: BLE001 - the other Hindi model writes it
            words = []
            over()
    words = words or whisper.transcribe(audio, lang, note=note, on_words=on_words)
    if lang == "hi":
        whisper.fetch_hinglish_soon()                    # next time it's written better
    return words, lang


def _share_heard(audio, words) -> float:
    """How much of the talking has words on it, 0 to 1."""
    import numpy as np
    n = len(audio) // 1600
    if n < 5:
        return 1.0
    x = np.asarray(audio[:n * 1600], np.float32).reshape(n, 1600)
    db = 20 * np.log10(np.sqrt((x ** 2).mean(1)) + 1e-3)
    loud = db > max(np.percentile(db, 95) - 24, np.percentile(db, 10) + 4)
    if not loud.any():
        return 1.0
    on = np.zeros(n, bool)
    for w in words:
        on[int(max(0, w["s"] - .15) * 10):int((w["e"] + .15) * 10) + 1] = True
    return float((on & loud).sum() / loud.sum())


def hear_again(r, lang: str):
    """The words are heard afresh, in the language the person says it is. Everything built on the old words starts over."""
    if r["status"] not in ("looks", "ready", "failed") or r.get("looking"):
        raise Problem("This reel is still being worked on. Wait a moment.")
    if lang not in whisper.LANGUAGES or not (_dir(r) / "take.mp4").is_file():
        raise Problem("That can't be done for this reel. Add the video again.")
    d = _dir(r)
    for f in [d / "words.json", d / "given.json", *d.glob("look_*.jpg")]:
        f.unlink(missing_ok=True)
    _set(r, status="preparing", stage="Waiting", progress=40, error=None, lang=lang, asked=lang, edit=None, looks=[], keys=[], v=0, touched=False, dirty=False, by=None)
    _put(_prepare, r)


def _unglue(w) -> list:
    """The speech model sometimes writes a price onto the word before it ("had$700,000"): two words again."""
    m = re.fullmatch(r"([^\W\d_][\w'’]*)([$₹£€]\d.*)", str(w.get("w") or "").strip())
    if not m:
        return [w]
    mid = w["s"] + (w["e"] - w["s"]) * .3
    return [{"w": m[1], "s": w["s"], "e": mid}, {"w": m[2], "s": mid, "e": w["e"]}]


def _tidy(words, secs) -> list:
    out = []
    for w in sorted((x for w in words for x in _unglue(w)), key=lambda w: w["s"]):
        t = " ".join(str(w.get("w") or "").split())
        s = round(float(w["s"]), 3)
        if t and re.search(r"\w|[₹$%]", t) and 0 <= s < secs - .05:
            if out and s <= out[-1]["s"]:
                s = round(out[-1]["s"] + .02, 3)
            out.append({"w": t[:40], "s": s, "e": round(min(secs, max(float(w["e"]), s + .05)), 3)})
    for a, b in zip(out, out[1:]):
        a["e"] = max(a["s"] + .02, min(a["e"], b["s"]))
    return out


def _ask(prompt, schema, purpose):
    from . import brain
    return brain.ask_ai(prompt, schema, purpose, timeout=45)[0]


def _first_edit(r, words, info, wait=60):
    """The AI's choice of words when there is a key and it answers in time; the rules' otherwise."""
    beats, by = None, "rules"
    if "hear" in _lv(r)["steps"]:
        _on(r, "think")
    if config.ai_ready():
        box = {}

        def work():
            try:
                box["p"] = reelplan.ai_beats(words, info["cuts"], _ask)
            except Exception as e:  # noqa: BLE001 - the rules are used
                box["why"] = f"{type(e).__name__}: {e}"[:200]
        t = threading.Thread(target=ctx.bind(work), daemon=True)
        t.start()
        t.join(wait)
        beats = box.get("p")
        by = "ai" if beats else "rules"
        if not beats:
            print(f"  Reel {r['id']}: the AI didn't plan it ({box.get('why', 'too slow')}); rules used", flush=True)
    old = r.get("edit") or {}
    ed = reelplan.make_edit(beats or reelplan.plain_beats(words, info["cuts"]), words, info["cuts"], info["n"], tidy_up=True)
    for k in ("color", "font", "back", "handle", "sound", "captions", "calm"):
        if k in old:
            ed[k] = old[k]
    r.update(edit=ed, by=by)


_cutting: dict = {}                # reel id -> a lock: one cut-out at a time


def _early_matte(r):
    try:
        _matte(r)
    except Exception as e:  # noqa: BLE001 - it is tried again when the reel is made, and said there
        print(f"  Reel {r['id']}: early cut-out: {type(e).__name__}: {e}", flush=True)


def _matte(r):
    with _cutting.setdefault(r["id"], threading.Lock()):
        _matte_now(r)


def _matte_now(r):
    """The person cut out of the whole take, in parts: a program with one thread each gets through far more than one with all of them."""
    d = _dir(r)
    if (d / "matte.mp4").is_file() or not (d / "take.mp4").is_file():
        return
    n = r["frames"]
    _on(r, "cut")
    k = max(1, min(_workers() + 1, os.cpu_count() or 2, n // 60))
    ed = [n * i // k for i in range(k + 1)]
    got = [0] * k
    last = [0.0]

    def part(i):
        def on(m):
            got[i] = m.get("n", got[i])
            _lv(r)["cutting"] = round(100 * sum(got) / n)
            if r["status"] == "making" and time.time() - last[0] > 1.5:
                last[0] = time.time()
                _set(r, stage="Cutting you out of the background", progress=int(2 + 38 * sum(got) / n))
        out = d / f"matte{i}.mp4"
        if not out.is_file():
            _run(r, ["matte", d, ed[i], ed[i + 1], out.name, max(1, (os.cpu_count() or 4) // k)], on, idle=r["status"] != "making")
        return out
    with ThreadPoolExecutor(k) as pool:
        parts = list(pool.map(ctx.bind(part), range(k)))
    _join(parts, d / "matte.mp4")
    _on(r, "cut", True)
    for p in parts:
        p.unlink(missing_ok=True)


def _join(parts, out: Path, sound: Path = None):
    """Pieces made the same way, joined without being made again."""
    lst = out.with_suffix(".txt")
    quote = lambda p: Path(p).resolve().as_posix().replace("'", "'\\''")          # a folder like C:/Users/O'Neil
    lst.write_text("".join(f"file '{quote(p)}'\n" for p in parts), encoding="utf-8")
    tmp = out.with_name(out.stem + ".part.mp4")
    p = subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), *(["-i", str(sound), "-map", "0:v", "-map", "1:a"] if sound else []),
                        "-c", "copy", "-movflags", "+faststart", str(tmp)], capture_output=True, text=True, timeout=900, creationflags=NO_WINDOW, stdin=subprocess.DEVNULL)
    lst.unlink(missing_ok=True)
    if p.returncode:
        raise RuntimeError("ffmpeg: " + (p.stderr or "")[-300:])
    tmp.replace(out)


# ================================================================ styles: ours, and the ones copied from reels
def _style(uid, style):
    """(engine style name, its description when it is a copied look). Raises Problem when it isn't there."""
    if style in reelplan.STYLES:
        return style, None
    if LOOK_ID.fullmatch(style or ""):
        L = look(uid, style)
        if L:
            return "custom", L["spec"]
    raise Problem("That style isn't there any more. Pick another.")


def _kind(uid):
    def of(iid):
        it = library.get(uid, iid)
        if not it or not library.path(uid, iid):
            return None
        if it["kind"] in ("font", "sound"):
            return it["kind"]
        return "image" if it.get("type") in ("image", "gif") else "video"
    return of


def _paths(uid, ed) -> dict:
    want = {s["media"]["id"] for s in ed["shots"] if s.get("media")}
    for v in (ed.get("font"), (ed.get("sound") or {}).get("bed")):
        if str(v or "").startswith("lib:"):
            want.add(v[4:])
    out = {}
    for iid in want:
        p = library.path(uid, iid)
        if p:
            k = _kind(uid)(iid)
            out[iid] = {"path": str(p), "kind": k}
    return out


def _plan(r, style, ed=None) -> dict:
    words = json.loads((_dir(r) / "words.json").read_text(encoding="utf-8"))
    name, spec = _style(r["user"], style)
    ed = ed or r["edit"]
    return reelplan.compile_plan(ed, words, name, spec, _paths(r["user"], ed))


def check(r, ed) -> dict:
    """An edit sent by the page, checked against this reel."""
    words = json.loads((_dir(r) / "words.json").read_text(encoding="utf-8"))
    return reelplan.clean(ed, words, r["frames"], _kind(r["user"]))


def keep(r, ed=None, style=None):
    """Save what was changed, without making it."""
    ch = {}
    if style is not None:
        _style(r["user"], style)
        ch["style"] = style
    if ed is not None:
        ch["edit"] = check(r, ed)
        ch["touched"] = True
    if ch:
        _set(r, dirty=True, **ch)


def tighten(r, ed) -> dict:
    words = json.loads((_dir(r) / "words.json").read_text(encoding="utf-8"))
    return check(r, reelplan.tighten(check(r, ed), words))


def words_out(r, ed, a, z, back=False) -> dict:
    """Words a to z cut out of the edit, or put back into it."""
    words = json.loads((_dir(r) / "words.json").read_text(encoding="utf-8"))
    ed = check(r, ed)
    try:
        a, z = int(a), int(z)
    except (TypeError, ValueError):
        raise Problem("Pick the words first.")
    if not 0 <= a <= z < len(words):
        raise Problem("Pick the words first.")
    return check(r, (reelplan.back if back else reelplan.drop)(ed, words, a, z))


def ask_change(r, text, ed, style) -> dict:
    """What the person asked for in their own words, done to the edit."""
    from . import reelchat
    if not config.ai_ready():
        raise Problem("Add your free Google AI key in Settings first. Then you can just say what to change.")
    if not str(text or "").strip():
        raise Problem("Say what to change first.")
    words = json.loads((_dir(r) / "words.json").read_text(encoding="utf-8"))
    ed, style = check(r, ed) if ed else r["edit"], style or r.get("style") or "billboard"
    names = {s.title(): s for s in reelplan.STYLES}
    names.update({x["name"]: x["id"] for x in public_looks(r["user"]) if x.get("status") == "ready" and x.get("name") and x["name"].title() not in names})
    try:
        return reelchat.ask(text, ed, style, words, r["frames"], names, _ask, _kind(r["user"]))
    except (Problem, reelplan.BadEdit):
        raise
    except Exception as e:  # noqa: BLE001 - the AI service said no, or something that isn't an answer
        print(f"  Reel {r['id']}: change by asking: {type(e).__name__}: {e}", flush=True)
        raise Problem("The AI didn't answer this time. Try again in a moment.")


def make(r, style=None, ed=None):
    if r["status"] not in ("looks", "ready", "failed"):
        raise Problem("This reel is still being worked on. Wait a moment.")
    if not (_dir(r) / "words.json").is_file():
        raise Problem("This reel isn't ready to be made yet.")
    keep(r, ed, style or r.get("style") or "billboard")
    _set(r, status="making", stage="Waiting", progress=0, error=None, dirty=False)
    if r.get("looking"):                                 # a style is picked: the ones still being tried on aren't needed
        for p in list(_procs.get(r["id"], ())):
            if "tryon" in p.args:
                p.kill()
    _put(_make, r)


def _make(r):
    d = _dir(r)
    t0 = time.time()
    ensure_tools(lambda t: _set(r, stage=t))
    _set(r, status="making", stage="Cutting you out of the background", progress=1)
    lv = _lv(r)
    lv.update(draw={}, pic=None, left=None)
    for x in ("draw", "sound"):
        lv["steps"].pop(x, None)
    if r.get("by") == "rules" and not r.get("touched") and not r["v"] and config.ai_ready():     # a key was added since: the AI picks the words after all
        words = json.loads((d / "words.json").read_text(encoding="utf-8"))
        _first_edit(r, words, json.loads((d / "info.json").read_text(encoding="utf-8")), wait=45)
    fresh = not (d / "matte.mp4").is_file()
    _matte(r)
    base = 40 if fresh else 2
    P = _plan(r, r["style"])
    (d / "plan.json").write_text(json.dumps(P), encoding="utf-8")
    out = d / "shots"
    out.mkdir(exist_ok=True)
    keys = [reelplan.shot_key(P, k) for k in range(len(P["SHOTS"]))]
    ed = [0] + [round(c * 30) for c in P["CUTS"]] + [round(P["END"] * 30)]
    todo = [k for k in dict.fromkeys(keys.index(x) for x in keys) if not (out / f"{keys[k]}.mp4").is_file() or not (out / f"{keys[k]}.jpg").is_file()]
    pieces, bits = {}, []                                # a shot is drawn in pieces of up to two seconds, so one changed shot still uses every processor
    for k in todo:
        size = ed[k + 1] - ed[k]
        m = max(1, round(size / 50))
        at = [size * i // m for i in range(m + 1)]
        pieces[k] = [f"{keys[k]}-{i}.mp4" for i in range(m)]
        bits += [(b - a, k, f"{k}:{a}:{b}:{name}") for a, b, name in zip(at, at[1:], pieces[k])]
    total, count, last, lk = max(1, sum(b[0] for b in bits)), [0], [time.time()], threading.Lock()
    n = min(_workers(), len(bits))
    bags = [[0, []] for _ in range(n)]
    for f, _k, what in sorted(bits, reverse=True):       # the longest first, each to whoever has the least to do
        b = min(bags, key=lambda b: b[0])
        b[0] += f
        b[1].append(what)
    word = f"Drawing {len(todo)} shot{'s' if len(todo) != 1 else ''}"
    _set(r, stage=word, progress=base)
    began = time.time()
    lv = _lv(r)
    lv.update(draw={str(k): {"secs": round((ed[k + 1] - ed[k]) / 30, 2), "of": ed[k + 1] - ed[k], "n": 0 if k in todo else ed[k + 1] - ed[k], "key": keys[k]} for k in range(len(keys))}, pic=None, left=None)
    _on(r, "draw")

    def on(m):
        with lk:
            count[0] += m.get("f", 0)
            if "f" in m and str(m.get("k")) in lv["draw"]:
                lv["draw"][str(m["k"])]["n"] += 1
            if "pic" in m:
                lv["pic"] = [m["k"], m["pic"]]
                if str(m["k"]) in lv["draw"]:
                    lv["draw"][str(m["k"])]["pic"] = m["pic"]
            if count[0] > 12:
                lv["left"] = round((time.time() - began) / count[0] * (total - count[0])) + 5
            if time.time() - last[0] > 1.5:
                last[0] = time.time()
                left = (time.time() - began) / max(1, count[0]) * (total - count[0]) if count[0] > 20 else None
                _set(r, stage=word + (f", about {max(1, round(left / 60))} min left" if left and left > 50 else ", nearly there" if left else ""),
                     progress=int(base + (94 - base) * count[0] / total))
    if todo:
        with ThreadPoolExecutor(n) as pool:
            list(pool.map(ctx.bind(lambda b: _run(r, ["shots", d, out.name, *b[1]], on)), bags))
        for k, names in pieces.items():
            _join([out / x for x in names], out / f"{keys[k]}.mp4")
            for x in names:
                (out / x).unlink(missing_ok=True)
    _on(r, "draw", True)
    _on(r, "sound")
    _set(r, stage="Putting the sound on", progress=95)
    _run(r, ["sound", d])
    _on(r, "sound", True)
    v = r["v"] + 1
    _join([out / f"{k}.mp4" for k in keys], d / f"reel{v}.mp4", d / "sound.m4a")
    for f in d.glob("reel*.mp4"):
        if f.name != f"reel{v}.mp4":
            try:
                f.unlink()
            except OSError:
                pass                                     # still being played: gone with the next one
    old = (r.get("old_keys") or [])[-2:] + [keys]        # what the last few versions used is kept, so Undo is quick
    used = {k for ks in old for k in ks}
    for f in out.iterdir():
        if f.stem.split(".")[0].split("-")[0] not in used:
            f.unlink(missing_ok=True)
    _set(r, status="ready", stage="", progress=100, v=v, made_from={"edit": r["edit"], "style": r["style"]}, made=time.time(), took=round(time.time() - t0), seconds=round(P["END"], 1), keys=keys, old_keys=old)
    if len(r["looks"]) < len(reelplan.STYLES):
        _put(_rest_looks, r, low=True)
    from . import notices
    notices.add(r["user"], "reel", "Your reel is ready", r["title"], f"/app/reels/{r['id']}")


def _rest_looks(r):
    """The styles that weren't tried on yet because one was picked early, drawn once the reel is done."""
    d = _dir(r)
    todo = [s for s in reelplan.STYLES if not (d / f"look_{s}.jpg").is_file()]
    if r["status"] != "ready" or not todo or r.get("hero") is None:
        return
    P = _plan(r, "billboard")
    (d / "plan.json").write_text(json.dumps(P), encoding="utf-8")
    r["looking"] = True
    try:
        _run(r, ["tryon", d, r["hero"], *todo], lambda m: m.get("look") and not m.get("error") and _set(r, looks=[s for s in reelplan.STYLES if s in {*r["looks"], m["look"]}]), idle=True)
    except Problem:
        pass                                             # a new version is being made, or it is tried again after the next one
    finally:
        r["looking"] = False


_packing: dict = {}


def project(r) -> Path:
    """The reel's parts for Premiere, DaVinci or Final Cut: a zip, made once for each version of the reel."""
    from . import reelexport
    d = _dir(r)
    reel = d / f"reel{r['v']}.mp4"
    if r["status"] != "ready" or not reel.is_file():
        raise Problem("Make the reel first.")
    out = d / "project.zip"
    with _packing.setdefault(r["id"], threading.Lock()):
        if out.is_file() and out.stat().st_mtime > reel.stat().st_mtime and r.get("packed") == [r["v"], r["title"]]:
            return out
        words = json.loads((d / "words.json").read_text(encoding="utf-8"))
        made = r.get("made_from") or {"edit": r["edit"], "style": r["style"]}
        name, spec = _style(r["user"], made["style"])
        P = reelplan.compile_plan(made["edit"], words, name, spec, _paths(r["user"], made["edit"]))
        try:
            reelexport.pack(d, P, reel, r["title"], r["frames"], WORK, _env(), LOW)
        except (RuntimeError, OSError, subprocess.SubprocessError) as e:
            print(f"  Reel {r['id']}: project: {e}", flush=True)
            raise Problem("The project files couldn't be made. Check that the drive isn't full, then try again.")
        _set(r, packed=[r["v"], r["title"]])
    return out


def as_job(rid: str):
    """A finished reel in the shape posting.py knows (a job with one clip), or None."""
    r = get(rid)
    if not r or not r["v"]:
        return None
    name = f"reel{r['v']}"
    return {"id": rid, "creator": None, "dir": str(_dir(r)), "clips": [{
        "id": name, "status": "done", "path": str(_dir(r) / f"{name}.mp4"), "file": f"{name}.mp4", "title": r.get("post_title") or r["title"],
        "description": r.get("post_text") or "", "fixed_description": True, "hashtags": [], "score": 0}]}


def post_text(r, title, text):
    from . import jobs
    t = re.sub(r"\s+", " ", str(title or "")).strip()[:100]
    _set(r, post_title=t or r["title"], post_text=jobs.clean_description(text))


# ================================================================ previews while someone edits
_views: dict = {}                  # reel id -> {"p": the program, "lock", "at"}


def _close_preview(rid):
    v = _views.pop(rid, None)
    if v:
        try:
            v["p"].kill()
        except OSError:
            pass


def _sweep():
    while True:
        time.sleep(30)
        for rid, v in list(_views.items()):
            if time.time() - v["at"] > 240 and not v["lock"].locked():
                _close_preview(rid)


def preview(r, ed, style, shot: int, share: float = .62) -> bytes:
    """One frame of one shot as it would come out with these changes: about a second."""
    ensure = tools_ready()
    if not ensure:
        raise Problem("The reel maker isn't ready yet.")
    ed = check(r, ed) if ed is not None else r["edit"]
    P = _plan(r, style or r.get("style") or "billboard", ed)
    if not 0 <= shot < len(P["SHOTS"]):
        raise Problem("That shot isn't there.")
    e = [0.0] + P["CUTS"] + [P["END"]]
    s = P["SHOTS"][shot]
    at = max([x["at"] for x in s["top"] + s.get("low", []) if x["at"] < e[shot + 1]] or [e[shot]])
    f = int(min(e[shot + 1] - .2, max(at + .6, e[shot] + share * (e[shot + 1] - e[shot]))) * 30)
    return _view(r, P, max(int(e[shot] * 30), f))


def _view(r, P, f) -> bytes:
    d = _dir(r)
    for go in range(2):
        with _lock:
            v = _views.get(r["id"])
            if not v or v["p"].poll() is not None:
                while len(_views) >= 2:                  # two open at most: each holds its own memory
                    _close_preview(min(_views, key=lambda k: _views[k]["at"]))
                log = (d / "log-serve.txt").open("a", encoding="utf-8")
                v = _views[r["id"]] = {"p": _start(["serve", d], stdin=subprocess.PIPE, stderr=log, bufsize=1), "lock": threading.Lock(), "at": time.time()}
                log.close()
        with v["lock"]:
            v["at"] = time.time()
            out = d / "preview.jpg"
            timer = threading.Timer(60, v["p"].kill)
            timer.start()
            try:
                v["p"].stdin.write(json.dumps({"plan": P, "f": f, "out": out.name}) + "\n")
                v["p"].stdin.flush()
                for line in v["p"].stdout:
                    m = json.loads(line)
                    if m.get("ok"):
                        return out.read_bytes()
                    if m.get("error"):
                        raise Problem("That preview couldn't be drawn.")
            except (OSError, ValueError):
                pass
            finally:
                timer.cancel()
        _close_preview(r["id"])
    raise Problem("That preview couldn't be drawn.")


def media_path(r, name: str):
    """A file of this reel the page may see."""
    d = _dir(r)
    if re.fullmatch(r"look_[a-z0-9]{3,20}\.jpg", name):
        p = d / name
    elif re.fullmatch(r"[0-9a-f]{20}\.jpg|now-\d{1,3}\.jpg", name):
        p = d / "shots" / name
    elif name in ("cut.webp", "take.mp4", "first.jpg"):
        p = d / name
    elif name == "reel.mp4":
        p = d / f"reel{r['v']}.mp4"
    elif name == "raw.jpg":
        p = d / "raw.jpg"
        if not p.is_file() and (d / "take.mp4").is_file():
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{(r.get('hero') or 30) / 30:.2f}", "-i", str(d / "take.mp4"), "-frames:v", "1", "-vf", "scale=540:-2",
                            "-q:v", "3", str(p)], creationflags=NO_WINDOW, stdin=subprocess.DEVNULL, timeout=60)
    else:
        return None
    return p if p.is_file() else None


# ================================================================ looks copied from a reel
def _looks_file(uid) -> Path:
    return config.user_dir(uid) / "looks" / "index.json"


def looks(uid) -> list:
    try:
        return json.loads(_looks_file(uid).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []


def look(uid, lid):
    return next((x for x in looks(uid) if x["id"] == lid), None)


def _save_looks(uid, items):
    f = _looks_file(uid)
    f.parent.mkdir(parents=True, exist_ok=True)
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps(items), encoding="utf-8")
    tmp.replace(f)
    ctx.bump(uid)


def public_looks(uid) -> list:
    busy = [{"id": k, "name": "Reading the look", "status": v["status"], "note": v.get("note", ""), "error": v.get("error")} for k, v in _reading.items() if v["user"] == uid]
    return busy + [{"id": x["id"], "name": x["name"], "about": x.get("about", ""), "status": "ready", "colors": x.get("colors", []), "found": x.get("found", {})}
                   for x in sorted(looks(uid), key=lambda x: -x["created"])]


def look_cover(uid, lid):
    p = _looks_file(uid).with_name(f"{lid}.jpg")
    return p if LOOK_ID.fullmatch(lid or "") and p.is_file() else None


def delete_look(uid, lid) -> bool:
    if _reading.get(lid, {}).get("user") == uid:
        _reading.pop(lid, None)
        ctx.bump(uid)
        return True
    items = looks(uid)
    left = [x for x in items if x["id"] != lid]
    if len(left) == len(items):
        return False
    _save_looks(uid, left)
    _looks_file(uid).with_name(f"{lid}.jpg").unlink(missing_ok=True)
    return True


_reading: dict = {}                # look id -> {"user", "status", "note", "error"}
_look_lock = threading.Lock()


def copy_look(source: Path) -> str:
    """Read the look of a finished reel (a video file, which is deleted afterwards). Works in the background; the answer is in public_looks."""
    uid = ctx.uid()
    if not config.ai_ready():
        raise Problem("Copying a look needs the AI to see the reel. Add your free Google AI key in Settings first.")
    if len(looks(uid)) >= MAX_LOOKS:
        raise Problem(f"You have {MAX_LOOKS} looks, which is the most. Delete one first.")
    lid = "l" + uuid.uuid4().hex[:12]
    _reading[lid] = {"user": uid, "status": "reading", "note": "Colours"}
    ctx.bump(uid)
    threading.Thread(target=ctx.bind(lambda: _read_look(uid, lid, source)), daemon=True, name="read-look").start()
    return lid


def _read_look(uid, lid, source: Path):
    from . import brain, media, reellook
    d = config.TMP_DIR / f"look-{lid}"

    def note(t):
        if lid not in _reading:
            raise Gone()
        _reading[lid]["note"] = t
        ctx.bump(uid)
    try:
        with _look_lock:
            d.mkdir(parents=True, exist_ok=True)
            ensure_tools(note)
            meta = media.probe(source)
            if not 2 <= float(meta["duration"] or 0) <= MAX_SEC:
                raise Problem("Use a finished reel between 2 seconds and 3 minutes long.")
            note("Colours and cuts")
            p = subprocess.run([sys.executable, str(WORK.with_name("look.py")), str(source), str(d)], capture_output=True, text=True, timeout=600, env=_env(), creationflags=LOW)
            if p.returncode:
                print(p.stderr[-800:], flush=True)
                raise Problem("That video couldn't be read. Try another reel.")
            seen = json.loads((d / "seen.json").read_text(encoding="utf-8"))
            note("Type and layout")
            pics = [((d / f"sheet{i}.jpg").read_bytes(), "image/jpeg") for i in range(3)]
            try:
                got = brain.ask_ai(reellook.prompt(seen), reellook.SCHEMA, "Reel: a copied look", timeout=90, images=pics)[0]
            except Exception as e:  # noqa: BLE001
                from . import ai
                raise Problem("The AI couldn't look at that reel. " + (ai.explain(e) or "Try again in a minute."))
            spec = reellook.clean(got, seen)
            note("Trying it on")
            job = d / "sample"
            shutil.copytree(SAMPLE, job)
            words = json.loads((job / "words.json").read_text(encoding="utf-8"))
            ed = json.loads((job / "edit.json").read_text(encoding="utf-8"))
            P = reelplan.compile_plan(reelplan.clean(ed, words, 90), words, "custom", spec)
            (job / "plan.json").write_text(json.dumps(P), encoding="utf-8")
            subprocess.run([sys.executable, str(WORK), "tryon", str(job), str(reelplan.moments(P)[0]), "custom"], capture_output=True, timeout=300, env=_env(), creationflags=LOW)
            if not (job / "look_custom.jpg").is_file():
                raise Problem("That look couldn't be drawn. Try another reel.")
            if lid not in _reading:
                return
            items = looks(uid)
            items.append({"id": lid, "name": spec["name"], "about": spec["summary"], "created": time.time(), "spec": spec, **reellook.describe(spec)})
            _looks_file(uid).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(job / "look_custom.jpg", _looks_file(uid).with_name(f"{lid}.jpg"))
            _save_looks(uid, items)
        _reading.pop(lid, None)
    except Gone:
        pass
    except Exception as e:  # noqa: BLE001 - said on its card
        print(f"  Look {lid}: {type(e).__name__}: {e}", flush=True)
        if lid in _reading:
            _reading[lid].update(status="failed", error=_say(e) if isinstance(e, Problem) else "That reel couldn't be read. Try another one.")
    finally:
        shutil.rmtree(d, ignore_errors=True)
        try:
            Path(source).unlink(missing_ok=True)
        except OSError:
            pass
        ctx.bump(uid)


# ================================================================ a new style on a reel that has none drawn yet
def try_look(r, style: str) -> bytes:
    """This person in a copied look, for the swipe."""
    P = _plan(r, style)
    return _view(r, P, int(r.get("hero") or 30))
