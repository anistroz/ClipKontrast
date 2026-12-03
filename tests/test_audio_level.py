"""A clip's sound is set to one steady loudness (studio/render.py: clip_gain, level_filter): measured once, then turned
up or down by the same amount for the whole clip. ffmpeg's one-pass loudnorm, used before, kept changing the volume
for the first seconds of every clip, which clippers heard as the start of each clip glitching once posted."""
import os, subprocess, sys, tempfile
from pathlib import Path
import numpy as np
sys.path.insert(0, ".")
from studio import render  # noqa: E402
fails = []


def check(n, ok, got=None):
    ok = bool(ok)
    print(("PASS " if ok else "FAIL ") + n + ("" if ok else f"   got {got!r}")); ok or fails.append(n)


D = Path(tempfile.mkdtemp(prefix="ck-audio-"))
# a "stream": a word every 0.6 s, quiet for 4 s then loud for 5 s, again and again
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=0x223344:size=640x360:rate=15:d=40", "-f", "lavfi", "-i",
                "sine=f=200:d=40,volume='(0.04+0.35*gt(mod(t,9),4))*gt(mod(t,0.6),0.18)':eval=frame",
                "-shortest", "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac", str(D / "s.mp4")], check=True)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=black:size=320x240:rate=15:d=6", "-f", "lavfi", "-i",
                "anullsrc=r=48000:cl=stereo", "-t", "6", "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac", str(D / "quiet.mp4")], check=True)

f = render.level_filter(D / "s.mp4", 12.0, 30.0)
check("the clip's loudness is one steady volume, not ffmpeg's changing loudnorm", f.startswith("volume=") and f.endswith("dB") and "loudnorm" not in f, f)
g = render.clip_gain(D / "s.mp4", 12.0, 30.0); check("a quiet stream is turned up", g > 3, g)
g = render.clip_gain(D / "quiet.mp4", 0.0, 6.0); check("a silent clip is left as it is (nothing to measure)", g == 0.0, g)
g = render.clip_gain(D / "missing.mp4", 0.0, 6.0); check("a file that can't be read is left as it is", g == 0.0, g)


def words(af, t0, n=13):
    p = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t0}", "-t", "9", "-i", str(D / "s.mp4"), "-vn", "-af", af, "-ac", "1", "-ar", "8000",
                        "-f", "s16le", "-"], capture_output=True)
    a = np.frombuffer(p.stdout, np.int16).astype(float)
    out = []
    for k in range(n):
        s0 = k * 0.6 + 0.25 - (t0 % 0.6)
        seg = a[int(s0 * 8000):int((s0 + 0.3) * 8000)]
        if len(seg) > 100:
            out.append(20 * np.log10(np.sqrt((seg ** 2).mean()) + 1e-9))
    return out


# words at the same input loudness come out at the same loudness: from the clip's first second, and after a change
w = words(render.EVEN + f, 13.85)
loud = [x for x in w if x > max(w) - 6]
check("words of equal loudness stay equal from the start of the clip (no wobble in the first seconds)", max(loud) - min(loud) < 0.6, [round(x, 1) for x in w])
quiet = [x for x in w if x < max(w) - 12]
check("...and the quieter part stays steady too, instead of creeping up", (max(quiet) - min(quiet)) < 0.6 if quiet else True, [round(x, 1) for x in quiet])

out = render.render_clip(D / "s.mp4", D / "c", "lvl", {"start": 12.37, "end": 24.37, "layout": "blur", "captions": False, "hook": ""}, [], 640, 360)
pr = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=start_time", "-of", "csv=p=0",
                     str(D / "c" / out["file"])], capture_output=True, text=True).stdout.strip()
check("a made clip's sound starts with the picture (at 0)", abs(float(pr or 9)) < 0.05, pr)
print(f"  {len(fails)} failed" if fails else "  ALL PASSED")
sys.exit(1 if fails else 0)
