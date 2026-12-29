"""Add your take: someone's own words on a clip, before it goes out.

YouTube and Instagram show a clip with nothing added to fewer people. So the person records a few seconds (or picks a
video or voice note from their phone), and the clip is made again with it:

    before     they talk while the clip waits, then the clip plays
    over       they talk while the clip plays, its own sound turned down
    halfway    the clip stops in the middle, they talk, it carries on

and, if they like, a last word after the clip. They are seen above the clip ("top"), cut out in front of it ("cut"), or
only heard ("voice"). What they say is written on screen in the clip's own caption style.

A take belongs to one clip and is kept in the video's folder: takes/<clip>/<open|last>/. The clip as it was made stays
beside the new one (clip["plain"]), so a take can be changed or taken off at any time, and a clip that is made again
gets its take put back by itself. Everything about it is in clip["take"], which the page may see: no paths in it."""
import json
import re
import shutil
import subprocess
import threading
import time
from pathlib import Path

import numpy as np

from . import config, faces, fetch_model, media, render, roman, transcribe
from .media import NO_WINDOW

HOW, WHEN, SLOTS = ("top", "cut", "voice"), ("before", "over", "halfway"), ("open", "last")
MIN_SEC, MAX_SEC = 1.0, 60.0
MAX_MB = 600                                 # a minute of 4K from a phone is about 400
SOUNDS = {".m4a", ".mp3", ".wav", ".aac", ".ogg", ".opus", ".amr", ".3gp"}         # a voice note
W, H, FPS = render.W, render.H, config.OUT_FPS
TOP = 872                                    # the person's picture above the clip; then a lime line of 8
UNDER = 0.22                                 # the clip's own sound while someone talks over it
_lock = threading.Lock()


class Problem(RuntimeError):
    """Something the person can put right. Said to them as it is."""


# ================================================================ where things are
def folder(job, cid) -> Path:
    return Path(job["dir"]) / "takes" / Path(str(cid)).name


def _slot(job, cid, slot) -> Path:
    return folder(job, cid) / slot


def busy(clip) -> bool:
    return (clip.get("take") or {}).get("state") == "making"


def plain(clip) -> dict:
    """The clip as it was made, without the take: its video and its cover."""
    return clip.get("plain") or {"file": clip.get("file"), "cover": clip.get("cover")}


def _on(clip) -> dict:
    return clip.get("take") or {}


def questions(job, clip) -> list:
    """Something to answer, for someone who doesn't know what to say. A game and a talk want different ones."""
    if clip.get("layout") in render.FACECAM_LAYOUTS or job.get("game") or clip.get("category") in ("clutch", "fail"):
        return ["What is about to happen? Don't give it away.", "Was that skill or luck? Say why.", "What would you have done here?"]
    return ["Do you agree with this? Say why.", "What did they leave out?", "What would you do instead?"]


LAST = ["Were they right? Say it in one line.", "Ask the viewer one question.", "What should people remember from this?"]


def credit(job, clip) -> dict:
    """Is the person in the clip named, on the video or in the text that goes out with it? And could they be?"""
    from . import jobs, tag
    j = jobs._with_channel(job)
    on, could = tag.spec(j, clip), tag.spec(j, dict(clip, tag=True))
    text = f"{clip.get('title') or ''} {clip.get('description') or ''}"
    return {"credited": on["text"] if on else (re.search(r"@[\w.]{2,}", text) or [""])[0], "on_video": bool(on), "could": could["text"] if could else ""}


# ================================================================ what the page asks for
def _need(job, clip):
    if clip.get("status") != "done" or not plain(clip).get("file"):
        raise Problem("This clip isn't made yet. Add your take when it has finished.")
    if busy(clip):
        raise Problem("Your take is being added right now. Wait for it to finish.")


def _choices(clip, how, when) -> dict:
    t = _on(clip)
    return {"how": how if how in HOW else t.get("how") or "top", "when": when if when in WHEN else t.get("when") or "before"}


def add(job, clip, slot, file: Path, how=None, when=None):
    """A recording for this clip, as it came from the page. It is looked at and put on in the background."""
    if slot not in SLOTS:
        raise Problem("Say where your take goes.")
    with _lock:
        _need(job, clip)
        if slot == "last" and not _on(clip).get("open"):
            raise Problem("Record your take first, then your last word.")
        d = _slot(job, clip["id"], slot)
        new = d.with_name(slot + ".new")
        shutil.rmtree(new, ignore_errors=True)
        new.mkdir(parents=True)
        shutil.move(str(file), new / ("raw" + file.suffix.lower()))
        _begin(job, clip, _choices(clip, how, when), "Listening to you")


def change(job, clip, how=None, when=None, last=None):
    """Another way of showing the take that is already there, or the last word taken off (last=False)."""
    with _lock:
        _need(job, clip)
        if not _on(clip).get("open"):
            raise Problem("Record your take first.")
        more = _choices(clip, how, when)
        if last is False:
            more["last"] = None
            shutil.rmtree(_slot(job, clip["id"], "last"), ignore_errors=True)
        _begin(job, clip, more, "Putting it together")


def remove(job, clip):
    """The clip as it was, without the take."""
    from . import jobs
    with _lock:
        if busy(clip):
            raise Problem("Your take is being added right now. Wait for it to finish.")
        was, name = clip.pop("plain", None), clip.get("file")
        clip.pop("take", None)
        if was:
            clip.update(was, version=clip.get("version", 0) + 1)
        jobs.save(job)
    if was:
        _drop(job, name, was)
    shutil.rmtree(folder(job, clip["id"]), ignore_errors=True)


def files(clip) -> list:
    """Every file in clips/ that is this clip's because of a take, for when the clip is deleted."""
    p = clip.get("plain") or {}
    return [n for n in (p.get("file"), p.get("cover")) if n]


def _drop(job, name, keep):
    """An older version with a take on it, once nothing points at it."""
    if name and "-take" in str(name) and name != keep.get("file"):
        for ext in (".mp4", ".jpg"):
            media.remove(Path(job["dir"]) / "clips" / (Path(str(name)).stem + ext))


def _begin(job, clip, more, stage):
    from . import jobs
    clip["take"] = {**_on(clip), **more, "state": "making", "stage": stage, "progress": 0, "error": None}
    jobs.save(job)
    jobs.submit(lambda: work(job, clip))


# ================================================================ in the background
def work(job, clip):
    """Whatever is new is heard, then the clip is put together. If it can't be, the clip stays as it was, and says why."""
    from . import jobs, safe
    t = clip.get("take")
    if not t:
        return
    try:
        for i, slot in enumerate(SLOTS):
            new = _slot(job, clip["id"], slot + ".new")
            if new.is_dir():
                try:
                    info = _read(job, clip, new)
                except BaseException:
                    shutil.rmtree(new, ignore_errors=True)        # the one before it, if there was one, stays
                    raise
                d = _slot(job, clip["id"], slot)
                shutil.rmtree(d, ignore_errors=True)
                new.replace(d)
                t[slot] = info
        if not t.get("open"):
            raise Problem("Your recording didn't arrive. Record it again.")
        _tell(job, clip, "Putting it together", 40)
        _put_on(job, clip)
        t.update(state="done", stage="", progress=100, error=None)
    except Exception as e:  # noqa: BLE001 - said on the clip; the clip itself is untouched
        if not isinstance(e, Problem):
            print(f"  Take on {clip.get('id')}: {type(e).__name__}: {str(e)[-600:]}", flush=True)
        t.update(state="error", stage="", error=str(e) if isinstance(e, Problem) else safe.friendly(e, 300))
        if not t.get("open"):
            t["state"] = "failed"                                 # nothing of it was ever kept
    if clip in job["clips"]:
        jobs.save(job)
    else:                                                         # deleted meanwhile
        shutil.rmtree(folder(job, clip["id"]), ignore_errors=True)


def again(job, clip, old=None):
    """The clip was made again (new captions, another cut): its take goes back on. Called by the worker that made it."""
    clip.pop("plain", None)
    if old != clip.get("file"):
        _drop(job, old, clip)
    if not _on(clip).get("open"):
        return
    clip["take"].update(state="making", stage="Putting it together", progress=0, error=None)
    from . import jobs
    jobs.save(job)
    work(job, clip)


def _tell(job, clip, stage, pct):
    from . import jobs
    t = clip.get("take")
    if t and (t.get("stage") != stage or pct - t.get("progress", 0) >= 4):
        t.update(stage=stage, progress=int(pct))
        jobs.save(job)


# ================================================================ one recording, looked at once
def _ff(*a, timeout=900):
    p = subprocess.run(["ffmpeg", "-v", "error", "-y", *map(str, a)], capture_output=True, text=True, encoding="utf-8", errors="replace",
                       timeout=timeout, creationflags=NO_WINDOW, stdin=subprocess.DEVNULL)
    if p.returncode:
        raise RuntimeError("ffmpeg: " + (p.stderr or "")[-400:])


def _streams(f) -> tuple:
    """(has a picture, has sound). A cover picture inside a sound file is not a picture."""
    try:
        d = json.loads(media.run(["ffprobe", "-v", "error", "-print_format", "json", "-show_streams", str(f)], timeout=60))["streams"]
    except Exception:  # noqa: BLE001
        raise Problem("That file can't be read. Record it again, or choose another video.")
    return (any(s.get("codec_type") == "video" and not (s.get("disposition") or {}).get("attached_pic") for s in d),
            any(s.get("codec_type") == "audio" for s in d))


def _secs(f) -> float:
    try:
        return float(media.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(f)], timeout=60).strip())
    except Exception:  # noqa: BLE001
        return 0.0


def _read(job, clip, d: Path) -> dict:
    """The recording made even (30 frames a second, upright, with sound), heard, and the silence at both ends left out."""
    from . import reels
    raw = next(d.glob("raw*"), None)
    if not raw:
        raise Problem("Your recording didn't arrive. Record it again.")
    _tell(job, clip, "Listening to you", 4)
    seen, heard = _streams(raw)
    if not heard:
        raise Problem("There is no sound in that recording. Check the microphone, then record it again.")
    # A browser's recording has no steady frame rate and doesn't say how long it is; a phone's lies on its side. Both are put right here.
    sound = ["-af", "aresample=async=1:first_pts=0", "-ar", "48000", "-ac", "2", "-c:a", "aac", "-b:a", "192k"]
    if seen:
        _ff("-i", raw, "-t", MAX_SEC + 1, "-map", "0:v:0", "-map", "0:a:0",
            "-vf", f"fps={FPS}:start_time=0,scale='if(gt(iw,ih),-2,min(1080,trunc(iw/2)*2))':'if(gt(iw,ih),min(1080,trunc(ih/2)*2),-2)',setsar=1",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", *sound, d / "take.mp4")
    else:
        _ff("-i", raw, "-t", MAX_SEC + 1, "-vn", "-map", "0:a:0", *sound, d / "take.mp4")
    secs = _secs(d / "take.mp4")
    if secs < MIN_SEC:
        raise Problem("That was too short. Say a sentence or two, 5 to 15 seconds is enough.")
    _tell(job, clip, "Writing down what you said", 14)
    wav = d / "hear.wav"
    media.extract_audio(d / "take.mp4", wav)
    audio = media.load_audio(wav)
    wav.unlink(missing_ok=True)
    if not len(audio) or float(np.abs(audio.astype(np.float32)).max()) < 60:
        raise Problem("Nothing was heard in that recording. Check that the right microphone is on, then record it again.")
    try:
        if not transcribe.model_ready() and not transcribe.REMOTE:      # someone's very first video or clip on this computer
            if config.env("CLIPKONTRAST_FETCH_MODEL", "1") == "0":
                raise RuntimeError("no speech model on this computer")
            fetch_model.ensure(lambda p, *_: _tell(job, clip, f"Getting the speech model, once ({int(p)}%)", 14))
            _tell(job, clip, "Writing down what you said", 16)
        words, lang = reels.hear(audio)
        words = reels._tidy(roman.words(words), secs)
    except Exception as e:  # noqa: BLE001 - the take still goes on, without its words on screen
        print(f"  Take on {clip.get('id')} not written down: {type(e).__name__}: {e}", flush=True)
        words, lang = [], ""
    a, b = 0.0, min(secs, MAX_SEC)
    if words:                                        # from just before the first word to just after the last
        a, b = max(0.0, words[0]["s"] - .25), min(b, words[-1]["e"] + .45)
        if b - a < MIN_SEC:
            a, b = 0.0, min(secs, MAX_SEC)
    b = a + max(1, round((b - a) * FPS)) / FPS       # whole frames, so sound and picture never drift apart
    (d / "words.json").write_text(json.dumps(words), encoding="utf-8")
    (d / "info.json").write_text(json.dumps({"a": round(a, 4), "b": round(b, 4), "face": _face(d / "take.mp4", a, b) if seen else None}), encoding="utf-8")
    raw.unlink(missing_ok=True)
    return {"secs": round(b - a, 1), "video": seen, "words": len(words), "lang": lang}


def _face(f, a, b):
    """Where the face is, as shares of the picture: [middle x, middle y, height], the usual place over a few moments. None if there isn't one."""
    if not faces.ready():
        return None
    got = []
    for t in np.linspace(a + .1, max(a + .1, b - .2), 7):
        p = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.2f}", "-i", str(f), "-frames:v", "1", "-f", "image2pipe", "-c:v", "png", "-"],
                           capture_output=True, timeout=60, creationflags=NO_WINDOW, stdin=subprocess.DEVNULL)
        if not p.stdout:
            continue
        from io import BytesIO

        from PIL import Image
        im = np.asarray(Image.open(BytesIO(p.stdout)).convert("RGB"))
        seen = faces.detect(im)
        if seen:
            _s, x, y, _w, h = max(seen, key=lambda q: q[3] * q[4])
            got.append((x / im.shape[1], y / im.shape[0], h / im.shape[0]))
    return [round(float(v), 4) for v in np.median(got, 0)] if got else None


def crop(w, h, face, to_w=W, to_h=TOP) -> tuple:
    """The part of the picture shown above the clip: (width, height, x, y). As much of it as fits; a face that is far away is
    brought up to half as close again, and sits in the middle, with room over the hair."""
    k = min(w / to_w, h / to_h)
    cw, ch = to_w * k, to_h * k
    x, y, fh = face or (.5, .5 if w > h else .36, .4)
    if fh * h < .3 * ch:
        z = max(1 / 1.5, fh * h / (.3 * ch))
        cw, ch = cw * z, ch * z
    cw, ch = int(cw) // 2 * 2, int(ch) // 2 * 2
    return cw, ch, int(min(max(0, x * w - cw / 2), w - cw)) // 2 * 2, int(min(max(0, y * h - .5 * ch), h - ch)) // 2 * 2


# ================================================================ the person, cut out (the reel maker's own cut-out)
def _cut_out(job, clip, d: Path, at: float):
    """matte.mp4 and full.mp4: the person 1080x1920 from the start of what is used, and their outline. Made once per recording."""
    from . import reels
    if (d / "cut" / "matte.mp4").is_file():
        return
    try:
        reels.ensure_tools(lambda t: _tell(job, clip, t, at))
    except reels.Problem as e:
        raise Problem(f"{e} You on top and Voice only work without it.")
    c = d / "cut"
    shutil.rmtree(c, ignore_errors=True)
    c.mkdir()
    i = json.loads((d / "info.json").read_text(encoding="utf-8"))
    _tell(job, clip, "Cutting you out of the background", at + 1)
    n = _engine(c, ["prep", c, d / "take.mp4", i["a"], i["b"]]).get("n")
    if not n:
        raise Problem("Nobody was found in that recording. Sit facing the camera, or choose You on top.")
    _engine(c, ["matte", c, 0, n, c / "matte.mp4", 4], lambda m: _tell(job, clip, "Cutting you out of the background", at + 24 * m.get("n", 0) / n))
    for f in ("voice.wav", "first.jpg"):
        (c / f).unlink(missing_ok=True)


def _engine(c: Path, args, on=lambda m: None) -> dict:
    from . import reels
    last = {}
    with (c / "log.txt").open("a", encoding="utf-8") as err:
        p = reels._start(args, stderr=err, stdin=subprocess.DEVNULL)
        stop = threading.Timer(1200, p.kill)                       # never for ever
        stop.start()
        try:
            for line in p.stdout:
                try:
                    last = json.loads(line)
                except ValueError:
                    continue
                on(last)
            p.wait()
        finally:
            stop.cancel()
            if p.poll() is None:
                p.kill()
            p.stdout.close()
    if last.get("error") == "noface":
        raise Problem("Your face wasn't found in that recording. Sit facing the camera, or choose You on top.")
    if p.returncode or last.get("error"):
        raise RuntimeError(f"the cut-out stopped ({p.returncode}) {last.get('error') or ''}")
    return last


# ================================================================ putting it together
def halfway(f, secs: float) -> float:
    """Where the clip stops for the take: the quietest moment in its middle, so nobody is cut off in the middle of a word."""
    rms = render.clip_loudness(f, 0, secs)
    a, b = int(secs * .38 * 20), int(secs * .62 * 20)
    if b - a < 4 or len(rms) < b:
        return round(secs / 2 * FPS) / FPS
    return round((a + int(np.argmin(rms[a:b]))) / 20 * FPS) / FPS


def _busy_heights(ass: Path) -> list:
    """The heights the clip already has text at, from its own caption file."""
    try:
        s = ass.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    return sorted({int(float(y)) for y in re.findall(r"\\(?:pos|move)\([\d.\-]+,([\d.\-]+)", s)})


def _free_height(taken, spots) -> int:
    return max(spots, key=lambda y: min([abs(y - t) for t in taken] or [0]))


def _frame(f, t, out: Path):
    _ff("-ss", f"{max(0, t):.3f}", "-i", f, "-frames:v", "1", out, timeout=120)


def _board(shot: Path, out: Path, how: str, waiting=True):
    """What is behind (and under) the person: the clip, stopped, a little darker, with a pause sign on it."""
    from PIL import Image, ImageDraw, ImageEnhance, ImageFilter
    im = Image.open(shot).convert("RGB").resize((W, H))
    if how == "top":
        low = H - TOP - 8
        back = im.resize((W // 8, H // 8)).filter(ImageFilter.GaussianBlur(9)).resize((W, H))
        page = ImageEnhance.Brightness(back).enhance(.42)
        page.paste((198, 244, 50), (0, TOP, W, TOP + 8))
        h = low - 80
        w = h * W // H // 2 * 2
        if waiting:
            mask = Image.new("L", (w, h), 0)
            ImageDraw.Draw(mask).rounded_rectangle((0, 0, w - 1, h - 1), 28, fill=255)
            page.paste(ImageEnhance.Brightness(im.resize((w, h), Image.LANCZOS)).enhance(.82), ((W - w) // 2, H - h - 40), mask)
        mid = (W // 2, H - h // 2 - 40)
    else:
        page = ImageEnhance.Brightness(im.resize((W // 4, H // 4)).filter(ImageFilter.GaussianBlur(5)).resize((W, H), Image.BICUBIC)).enhance(.5)
        mid = (W // 2, 330 if how == "cut" else 760)
    if waiting:
        big = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        q = ImageDraw.Draw(big)
        x, y = mid
        q.ellipse((x - 70, y - 70, x + 70, y + 70), fill=(15, 17, 10, 205))
        for s in (-1, 1):
            q.rounded_rectangle((x + s * 20 - 9, y - 30, x + s * 20 + 9, y + 30), 6, fill=(255, 255, 255, 255))
        page = Image.alpha_composite(page.convert("RGBA"), big).convert("RGB")
    page.save(out)
    return (w, h) if how == "top" else (W, H)


def _shade(out: Path, how: str, mid=0):
    """What makes room for the person while the clip plays on: the lower part goes dark behind someone cut out (the clip's own
    captions are there), or a soft dark band lies under the words of someone who is only heard."""
    from PIL import Image, ImageDraw, ImageFilter
    if how == "cut":
        a = np.interp(np.arange(H), (820, 1240, H), (0, 226, 240)).astype(np.uint8)
        a = Image.fromarray(np.repeat(a[:, None], W, 1))
    else:
        a = Image.new("L", (W, H), 0)
        ImageDraw.Draw(a).rounded_rectangle((60, mid - 190, W - 60, mid + 190), 44, fill=172)
        a = a.filter(ImageFilter.GaussianBlur(2))
    im = Image.new("RGBA", (W, H), (12, 14, 8, 255))
    im.putalpha(a)
    im.save(out)


WAVE = (760, 150, 38)                        # width, height, how many bars


def _wave(f, a, secs, out: Path):
    """Their voice as a row of bars, the way a voice note looks, filling with lime as it is played."""
    from PIL import Image, ImageDraw
    w, h, n = WAVE
    rms = render.clip_loudness(f, a, a + secs)
    v = np.array([float(x.max()) if len(x) else 0.0 for x in np.array_split(rms, n)]) if len(rms) else np.zeros(n)
    v = np.clip(v / max(1.0, float(v.max())), .08, 1) ** .8
    step, pics = w / n, []
    for c in ((255, 255, 255, 120), (198, 244, 50, 255)):
        im = Image.new("RGBA", (w, h), c[:3] + (0,))
        q = ImageDraw.Draw(im)
        for i, k in enumerate(v):
            x, t = i * step + step * .22, max(5.0, k * h / 2)
            q.rounded_rectangle((x, h / 2 - t, x + step * .56, h / 2 + t - 1), step * .28, fill=c)
        pics.append(np.asarray(im))
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{w}x{h}", "-r", str(FPS), "-i", "-",
                          "-c:v", "qtrle", str(out)], stdin=subprocess.PIPE, creationflags=NO_WINDOW)
    total = round(secs * FPS)
    for i in range(total):
        im, x = pics[0].copy(), int(w * i / max(1, total - 1))
        im[:, :x] = pics[1][:, :x]
        p.stdin.write(im.tobytes())
    p.stdin.close()
    if p.wait(120):
        raise RuntimeError("the voice couldn't be drawn")


class _Graph:
    """One ffmpeg command, put together piece by piece: every piece is a stretch of the finished video with its sound."""
    def __init__(s):
        s.inputs, s.n, s.fc, s.out, s.len = [], 0, [], [], 0.0

    def add(s, *args) -> int:
        s.inputs += [str(a) for a in args]
        s.n += 1
        return s.n - 1

    def piece(s, video, sound, secs):
        i = len(s.out)
        s.fc += [f"{video},fps={FPS},trim=duration={secs:.4f},setpts=PTS-STARTPTS,setsar=1,format=yuv420p[v{i}]",
                 f"{sound},aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,apad,atrim=duration={secs:.4f},asetpts=PTS-STARTPTS[a{i}]"]
        s.out.append(f"[v{i}][a{i}]")
        s.len += secs


def _put_on(job, clip):
    """The clip with the take on it, as a new file beside the old one. The clip then points at it."""
    t, d = clip["take"], Path(job["dir"]) / "clips"
    was = plain(clip)
    src = d / Path(str(was["file"])).name
    if not src.is_file():
        raise Problem("The clip's video isn't here any more. Make the clip again, then add your take.")
    total = round(_secs(src) * FPS) / FPS
    if total < 1:
        raise RuntimeError("the clip can't be read")
    slots = [k for k in SLOTS if t.get(k)]
    way = {k: t["how"] if t[k].get("video") else "voice" for k in slots}          # a voice note is only ever heard
    for i, k in enumerate(slots):
        if way[k] == "cut":
            _cut_out(job, clip, _slot(job, clip["id"], k), 40 + i * 25)
    work_ = media.workdir("tk")
    try:
        (work_ / "f").mkdir(exist_ok=True)
        for f in config.FONTS_DIR.glob("*.ttf"):
            shutil.copyfile(f, work_ / "f" / f.name)
        g = _Graph()
        when = t["when"]
        stop = halfway(src, total) if when == "halfway" else 0.0
        args = (job, clip, g, work_, src, total)
        if when == "halfway":
            _play(g, src, 0, stop)
            _talk(*args, "open", way["open"], stop)
            _play(g, src, stop, total)
        elif when == "over":
            _talk(*args, "open", way["open"], None)
            if total - g.len > .1:
                _play(g, src, round(g.len, 4), total)
        else:
            _talk(*args, "open", way["open"], 0)
            _play(g, src, 0, total)
        if t.get("last"):
            _talk(*args, "last", way["last"], total - 2 / FPS)
        fc = ";".join(g.fc) + f";{''.join(g.out)}concat=n={len(g.out)}:v=1:a=1[v][x];[x]alimiter=limit=0.95[a]"
        _tell(job, clip, "Putting it together", 90 if "cut" in way.values() else 42)
        base = t.get("progress", 42)
        _encode(work_, g.inputs, fc, g.len, lambda s: _tell(job, clip, "Putting it together", base + (99 - base) * min(1, s / g.len)))
        _frame(work_ / "out.mp4", min(1.2, g.len / 2), work_ / "out.jpg")
        name = f"{Path(str(was['file'])).stem}-take{int(time.time() * 1000) % 10 ** 9}"
        for ext in (".mp4", ".jpg"):
            media.place(work_ / f"out{ext}", d / (name + ext))
    finally:
        shutil.rmtree(work_, ignore_errors=True)
    old = clip.get("file")
    clip.update(file=name + ".mp4", cover=name + ".jpg", plain=was, version=clip.get("version", 0) + 1, touched_at=time.time())
    t["total"] = round(g.len, 1)
    _drop(job, old, clip)


def _play(g, src, a, b):
    """The clip itself, from a to b."""
    i = g.add("-ss", f"{a:.4f}", "-t", f"{b - a + .2:.4f}", "-i", src)
    g.piece(f"[{i}:v]scale={W}:{H}", f"[{i}:a]anull", round((b - a) * FPS) / FPS)


def _talk(job, clip, g, work_, src, total, slot, how, at):
    """The person talking. at: where the clip is stopped meanwhile, or None when it plays on underneath."""
    d = _slot(job, clip["id"], slot)
    info = json.loads((d / "info.json").read_text(encoding="utf-8"))
    a, b = info["a"], info["b"]
    secs = round((b - a) * FPS) / FPS
    voice = f"volume={render.clip_gain(d / 'take.mp4', a, b):.2f}dB,afade=t=in:d=0.03,afade=t=out:st={max(0, secs - .08):.3f}:d=0.08"
    shot, page = work_ / f"{slot}-shot.png", work_ / f"{slot}.png"
    _frame(src, at or 0, shot)
    w, h = _board(shot, page, how, waiting=at is not None)
    me = g.add("-ss", f"{a:.4f}", "-t", f"{secs + .2:.4f}", "-i", d / "take.mp4")
    sound = f"[{me}:a]{voice}"
    n = len(g.out)
    if at is None:                                    # the clip plays on, quietly; if the talking is longer, it holds its last picture
        under = g.add("-t", f"{min(secs, total) + .2:.4f}", "-i", src)
        g.fc.append(f"[{under}:a]volume={UNDER},apad[u{n}]")
        g.fc.append(f"{sound},apad[m{n}]")
        sound = f"[m{n}][u{n}]amix=inputs=2:duration=longest:normalize=0,atrim=duration={secs:.4f}"
        hold = f"fps={FPS},tpad=stop_mode=clone:stop_duration={secs:.2f}"
        if how == "top":
            i = g.add("-loop", "1", "-framerate", FPS, "-t", f"{secs + .2:.3f}", "-i", page)
            g.fc.append(f"[{under}:v]{hold},scale={w}:{h}[c{n}]")
            g.fc.append(f"[{i}:v][c{n}]overlay=(W-w)/2:{H - h - 40}[b{n}]")
        else:
            g.fc.append(f"[{under}:v]{hold},scale={W}:{H}[b{n}]")
    else:
        i = g.add("-loop", "1", "-framerate", FPS, "-t", f"{secs + .2:.3f}", "-i", page)
        g.fc.append(f"[{i}:v]null[b{n}]")
    pic = f"[b{n}]"
    taken = _busy_heights(src.with_suffix(".ass")) if at is None and how != "top" else []
    if how == "top":
        vw, vh = _size(d / "take.mp4")
        cw, ch, x, y = crop(vw, vh, info.get("face"))
        g.fc.append(f"[{me}:v]fps={FPS},crop={cw}:{ch}:{x}:{y},scale={W}:{TOP}:flags=lanczos[p{n}]")
        g.fc.append(f"{pic}[p{n}]overlay=0:0:eof_action=repeat[o{n}]")
        cap = TOP + 4
    elif how == "cut":
        if at is None:
            _shade(work_ / f"{slot}-shade.png", how)
            i = g.add("-i", work_ / f"{slot}-shade.png")
            g.fc.append(f"{pic}[{i}:v]overlay=0:0[e{n}]")
            pic = f"[e{n}]"
        full, matte = g.add("-i", d / "cut" / "take.mp4"), g.add("-i", d / "cut" / "matte.mp4")
        g.fc.append(f"[{matte}:v]fps={FPS},scale={W}:{H},format=gray[k{n}]")
        g.fc.append(f"[{full}:v]fps={FPS},format=yuv420p[q{n}]")
        g.fc.append(f"[q{n}][k{n}]alphamerge[p{n}]")
        g.fc.append(f"{pic}[p{n}]overlay=0:{int(H * .3)}:eof_action=repeat[o{n}]")
        cap = _free_height(taken, (640, 540, 440)) if at is None else 560
    else:
        mid = _free_height(taken, (520, 700, 840, 960, 1120, 1300, 1600)) if at is None else 1060
        cap = mid - 75
        _wave(d / "take.mp4", a, secs, work_ / f"{slot}.mov")
        if at is None:
            _shade(work_ / f"{slot}-shade.png", how, mid)
            i = g.add("-i", work_ / f"{slot}-shade.png")
            g.fc.append(f"{pic}[{i}:v]overlay=0:0[e{n}]")
            pic = f"[e{n}]"
        i = g.add("-i", work_ / f"{slot}.mov")
        g.fc.append(f"{pic}[{i}:v]overlay=(W-w)/2:{mid + 20}:eof_action=repeat[o{n}]")
    pic = f"[o{n}]"
    words = json.loads((d / "words.json").read_text(encoding="utf-8"))
    from . import tools
    if words and tools.can_draw_captions():
        words = [dict(x, s=x["s"] - a, e=min(secs, x["e"] - a)) for x in words if a - .05 <= x["s"] < b]
        ass = render.build_ass(words, 0.0, secs, "", clip.get("style", "bounce"), [], 300, cap)
        (work_ / f"{slot}.ass").write_text(ass, encoding="utf-8")
        pic += f"ass=filename={slot}.ass:fontsdir=f"
    else:
        pic += "null"
    g.piece(pic, sound, secs)


def _size(f) -> tuple:
    w, h = media.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0:s=x", str(f)],
                     timeout=60).strip().split("x")[:2]
    return int(w), int(h)


def _encode(work_, inputs, fc, secs, on):
    """The same encoders a clip is made with: the graphics card if it is known to work, else the processor, else with little memory."""
    ways = [e for e in render.HW_ENCODERS if render._hw_ok.get(e[0]) is True][:1]
    ways += [("x264", ["yuv420p", "-c:v", "libx264", "-crf", "20", "-preset", "veryfast"]),
             ("light", ["yuv420p", "-c:v", "libx264", "-crf", "21", "-preset", "superfast", "-threads", "2", "-x264-params",
                        "rc-lookahead=8:sync-lookahead=0:ref=1:bframes=1"])]
    err = ""
    for label, enc in ways:
        if label == "light" and not render._NO_MEMORY.search(err):
            break
        p = render._encode(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", fc, "-map", "[v]", "-map", "[a]", "-t", f"{secs:.4f}",
                            "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-movflags", "+faststart", "-pix_fmt", *enc, "out.mp4"], work_, progress=on)
        if not p.returncode:
            return
        err = p.stderr[-1200:]
    if render._NO_MEMORY.search(err):
        raise MemoryError("Render failed: out of memory")
    raise RuntimeError(f"Render failed: {err}")


def pick_up(job):
    """After a restart: a take that was being put on when the app closed is put on again."""
    from . import jobs
    for c in job.get("clips") or []:
        if busy(c) and c.get("status") == "done":
            jobs.submit(lambda c=c: work(job, c))
