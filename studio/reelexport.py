"""A reel taken on in Premiere Pro, DaVinci Resolve or Final Cut: a folder with the take, the cuts as a timeline (Final Cut Pro 7 XML, which all of them
open), the voice, music and effects apart, the captions as text, the cut-out of the person, and the finished reel to work from or against."""
import json
import re
import subprocess
import sys
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

FPS = 30
READ = """%(title)s: the parts of your reel, from ClipKontrast

HOW TO OPEN IT
1. Unzip this folder somewhere it can stay.
2. Premiere Pro: File > Import > timeline.xml. DaVinci Resolve: File > Import > Timeline > timeline.xml.
3. If it asks where a file is, show it this folder once. It finds the rest itself.

WHAT IS IN IT
timeline.xml      every cut, with a marker where each big word lands
take.mp4          your video, upright, before any styling
reel.mp4          the finished reel (on the top track, switched off)
voice.wav         your voice, cleaned, already cut
music.wav, effects.wav   on their own, so you can change the levels
captions.srt      what you say, timed to the reel
person-matte.mp4  you in white, the room in black (same frames as take.mp4), to put things behind you
"""


def pieces(P) -> list:
    """[(from, to) in the take, in frames], neighbours joined."""
    out = []
    for s in P["SHOTS"]:
        for a, b in s["src"]:
            out.append((int(a), int(b)))
    return out


def stamp(t) -> str:
    ms = max(0, round(t * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def srt(P) -> str:
    """Up to five words or 26 letters a line; a new one after a sentence, a pause or a cut."""
    W, C = P["WORDS"], P["CUTS"]
    lines, cur = [], []
    for w in W:
        if cur and (len(cur) >= 5 or sum(len(x["w"]) + 1 for x in cur) + len(w["w"]) > 26 or w["s"] - cur[-1]["e"] > .6 or cur[-1]["w"][-1:] in ".?!।"
                    or any(cur[-1]["s"] < c <= w["s"] + .02 for c in C)):
            lines.append(cur)
            cur = []
        cur.append(w)
    if cur:
        lines.append(cur)
    out = []
    for i, L in enumerate(lines):
        end = min(max(L[-1]["e"], L[0]["s"] + .4), lines[i + 1][0]["s"] if i + 1 < len(lines) else P["END"])
        out.append(f"{i + 1}\n{stamp(L[0]['s'])} --> {stamp(max(end, L[0]['s'] + .1))}\n{' '.join(x['w'] for x in L)}\n")
    return "\n".join(out)


def xml(P, title, take_frames) -> str:
    end = round(P["END"] * FPS)
    rate = f"<rate><timebase>{FPS}</timebase><ntsc>FALSE</ntsc></rate>"
    size = "<width>1080</width><height>1920</height><pixelaspectratio>square</pixelaspectratio><fielddominance>none</fielddominance>"
    known = set()

    def file(name, frames, sound=0, pic=False):
        fid = "file-" + name.split(".")[0]
        if fid in known:
            return f'<file id="{fid}"/>'
        known.add(fid)
        media = (f"<video><samplecharacteristics>{rate}{size}</samplecharacteristics></video>" if pic else "") + \
                (f"<audio><samplecharacteristics><depth>16</depth><samplerate>48000</samplerate></samplecharacteristics><channelcount>{sound}</channelcount></audio>" if sound else "")
        return f'<file id="{fid}"><name>{name}</name><pathurl>{name}</pathurl>{rate}<duration>{frames}</duration><media>{media}</media></file>'

    def item(i, name, a, b, at, frames, on=True, sound=0, pic=False, track=0):
        src = f"<sourcetrack><mediatype>audio</mediatype><trackindex>{track}</trackindex></sourcetrack>" if track else ""
        return (f'<clipitem id="{i}"><name>{name.split(".")[0]}</name><enabled>{"TRUE" if on else "FALSE"}</enabled><duration>{frames}</duration>{rate}'
                f"<start>{at}</start><end>{at + b - a}</end><in>{a}</in><out>{b}</out>{file(name, frames, sound, pic)}{src}</clipitem>")
    v1, at = [], 0
    for j, (a, b) in enumerate(pieces(P)):
        v1.append(item(f"take-{j + 1}", "take.mp4", a, b, at, take_frames, pic=True))
        at += b - a
    audio = "".join(f'<track>{item(f"{n}-{c}", f"{n}.wav", 0, end, 0, end, sound=2, track=c)}<outputchannelindex>{c}</outputchannelindex></track>' for n in ("voice", "music", "effects") for c in (1, 2))
    marks = "".join(f'<marker><name>{escape(e["big"])}</name><comment>big word</comment><in>{round(e["at"] * FPS)}</in><out>-1</out></marker>'
                    for s in P["SHOTS"] for e in s.get("top", []) + s.get("low", []) if e["at"] < P["END"])
    return (f'<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE xmeml>\n<xmeml version="4"><sequence id="reel"><name>{escape(title)}</name><duration>{end}</duration>{rate}'
            f"<timecode>{rate}<string>00:00:00:00</string><frame>0</frame><displayformat>NDF</displayformat></timecode>"
            f"<media><video><format><samplecharacteristics>{rate}{size}</samplecharacteristics></format><track>{''.join(v1)}</track>"
            f"<track>{item('finished', 'reel.mp4', 0, end, 0, end, on=False, pic=True)}</track></video>"
            f"<audio><numOutputChannels>2</numOutputChannels><format><samplecharacteristics><depth>16</depth><samplerate>48000</samplerate></samplecharacteristics></format>{audio}</audio></media>{marks}</sequence></xmeml>\n")


def pack(d: Path, P, reel: Path, title: str, frames: int, work: Path, env: dict, flags=0) -> Path:
    """The zip, made next to the reel. Raises RuntimeError when the sound couldn't be taken apart."""
    out, stems = d / "project.zip", d / "stems"
    stems.mkdir(exist_ok=True)
    (d / "plan.json").write_text(json.dumps(P), encoding="utf-8")
    p = subprocess.run([sys.executable, str(work), "sound", str(d), "stems"], capture_output=True, text=True, encoding="utf-8", errors="replace", env=env, timeout=600, creationflags=flags, stdin=subprocess.DEVNULL)
    if p.returncode or not all((stems / f"{n}.wav").is_file() for n in ("voice", "music", "effects")):
        raise RuntimeError("stems: " + (p.stderr or p.stdout)[-300:])
    top = re.sub(r'[\\/:*?"<>|\x00-\x1f]+', " ", title).strip(" .")[:60] or "Reel"
    tmp = out.with_suffix(".part")
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_STORED) as z:
        z.writestr(f"{top}/READ ME.txt", (READ % {"title": title}).replace("\n", "\r\n"))
        z.writestr(f"{top}/timeline.xml", xml(P, title, frames))
        z.writestr(f"{top}/captions.srt", srt(P))
        for f, n in ((d / "take.mp4", "take.mp4"), (reel, "reel.mp4"), (d / "matte.mp4", "person-matte.mp4"), *((stems / f"{n}.wav", f"{n}.wav") for n in ("voice", "music", "effects"))):
            if f.is_file():
                z.write(f, f"{top}/{n}")
    tmp.replace(out)
    for n in ("voice", "music", "effects"):
        (stems / f"{n}.wav").unlink(missing_ok=True)
    return out
