"""Measures a finished reel: python look.py REEL.mp4 OUT. What can be measured is measured here (its cuts, colours, motion, grain, light);
three contact sheets are made for what has to be seen. No words, faces or pictures of the reel are kept."""
import json
import os
import subprocess
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from work import NOWIN, cuts                                                                     # noqa: E402

hexc = lambda c: "#%02x%02x%02x" % tuple(int(np.clip(v, 0, 255)) for v in c)


def frames(path, ts, w=None):
    c = cv2.VideoCapture(path); o = []
    for t in ts:
        c.set(0, t * 1000); ok, f = c.read()
        if ok: o.append(f if not w else cv2.resize(f, (w, int(f.shape[0] * w / f.shape[1])), interpolation=cv2.INTER_AREA))
    return o


def palette(fs, k=6):
    x = np.concatenate([cv2.cvtColor(cv2.resize(f, (72, 128)), cv2.COLOR_BGR2LAB).reshape(-1, 3) for f in fs]).astype(np.float32); cv2.setRNGSeed(1)
    _, l, m = cv2.kmeans(x, k, None, (3, 30, .5), 3, cv2.KMEANS_PP_CENTERS); n = np.bincount(l.ravel(), minlength=k); r = cv2.cvtColor(m[None].astype(np.uint8), cv2.COLOR_LAB2RGB)[0]
    return [[hexc(r[i]), round(float(n[i] / n.sum()), 2)] for i in np.argsort(-n)]


def accents(fs):
    """The strong colours that are not skin: what type and shapes are usually set in."""
    h = np.zeros((18,)); S = [[] for _ in range(18)]
    for f in fs:
        s = cv2.resize(f, (180, 320), interpolation=cv2.INTER_AREA); v = cv2.cvtColor(s, cv2.COLOR_BGR2HSV).reshape(-1, 3); rgb = s[:, :, ::-1].reshape(-1, 3)
        q = (v[:, 1] > 150) & (v[:, 2] > 120) & ~((v[:, 0] < 17) & (v[:, 1] < 190))
        for b in np.unique(v[q, 0] // 10):
            m = q & (v[:, 0] // 10 == b); h[b] += m.sum(); st = v[m, 1].astype(int) + v[m, 2]; S[b].append(np.median(rgb[m][st >= np.percentile(st, 88)], 0))       # the colour as it was picked, not dulled by its soft edges
    return [[hexc(np.mean(S[b], 0)), int(h[b])] for b in np.argsort(-h)[:4] if h[b] > 200 * len(fs) / 10]


def sheet(path, ts, cols, w):
    o = []
    for t, f in zip(ts, frames(path, ts, w)):
        cv2.rectangle(f, (0, 0), (62, 22), (0, 0, 0), -1); cv2.putText(f, f"{t:.1f}", (4, 17), 0, .55, (0, 255, 255), 1, cv2.LINE_AA); o.append(f)
    o += [np.zeros_like(o[0])] * (-len(o) % cols); return np.vstack([np.hstack(o[i:i + cols]) for i in range(0, len(o), cols)])


def main(path, out):
    path = os.path.abspath(path); os.chdir(out); out = "."                                       # short plain names: see near() in work.py
    small = f"{out}/small.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path, "-an", "-vf", "fps=30,scale=-2:960", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "18", "-pix_fmt", "yuv420p", small], check=True, creationflags=NOWIN, stdin=subprocess.DEVNULL)
    c = cv2.VideoCapture(small); n, w, h = int(c.get(7)), int(c.get(3)), int(c.get(4)); dur = n / 30; ct = cuts(small); ed = [0] + ct + [dur]; wide = w > h
    fs = frames(small, np.linspace(.2, max(.3, dur - .3), 28)); g = [cv2.cvtColor(f, cv2.COLOR_BGR2GRAY) for f in fs]; kinds = []
    for t in ct[:14]:                                                                     # what the frames either side of a cut are doing
        q = [cv2.cvtColor(cv2.resize(f, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY).astype(np.float32) for f in frames(small, [max(0, t + k / 30) for k in (-9, -2, -1, 1, 2, 10)])]
        if len(q) < 6: continue
        sx = lambda a: np.abs(np.diff(a, axis=1)).mean() + .1; sy = lambda a: np.abs(np.diff(a, axis=0)).mean() + .1
        bx, by = min(sx(q[2]), sx(q[3])) / max(.2, (sx(q[0]) + sx(q[5])) / 2), min(sy(q[2]), sy(q[3])) / max(.2, (sy(q[0]) + sy(q[5])) / 2); lum = max(a.mean() for a in q[1:5]) - max(q[0].mean(), q[5].mean())
        kinds.append("flash" if lum > 38 else "whip_x" if bx < .45 and bx < by * .8 else "whip_y" if by < .45 and by < bx * .8 else "blur" if max(bx, by) < .55 else "cut")
    gr = []
    for f in frames(small, np.linspace(.3, max(.35, dur - .4), 6)):
        x = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY).astype(np.float32); r = x - cv2.medianBlur(f, 3).mean(2); gr.append(np.percentile([r[i:i + 24, j:j + 24].std() for i in range(0, h - 24, 48) for j in range(0, w - 24, 48)], 25))
    m = dict(seconds=round(dur, 1), size=[w, h], cuts=[round(x, 2) for x in ct], shot=round(float(np.median(np.diff(ed))), 2), cut_kinds={k: kinds.count(k) for k in set(kinds)},
             light=round(float(np.mean([x.mean() for x in g])) / 255, 2), contrast=round(float(np.mean([x.std() for x in g])) / 255, 2),
             saturation=round(float(np.mean([cv2.cvtColor(f, cv2.COLOR_BGR2HSV)[..., 1].mean() / 255 for f in fs])), 2), grain=round(float(np.median(gr)), 2), palette=palette(fs), accents=accents(fs))
    end = max(.2, dur - .12)
    late = sorted({round(min(b - .12, a + max(.6, (b - a) * .8)), 2) for a, b in zip(ed, ed[1:]) if b - a > .4} | {round(float(x), 2) for x in np.linspace(min(.4, end), max(.4, end - .3), 24)})
    late = [late[int(i)] for i in np.linspace(0, len(late) - 1, min(30, len(late)))]; c0 = ct or [dur / 2]
    near = [float(np.clip(t + k / 30, 0, end)) for t in (c0[len(c0) // 3], c0[-1]) for k in (-4, -2, -1, 1, 2, 5)]; big = [late[int(i)] for i in np.linspace(min(1, len(late) - 1), max(0, len(late) - 2), 4)]
    for i, (ts, cols, sw) in enumerate(((late, 4 if wide else 6, 400 if wide else 250), (near, 4 if wide else 6, 400 if wide else 250), (big, 2 if wide else 4, 760 if wide else 480))): cv2.imwrite(f"{out}/sheet{i}.jpg", sheet(small, ts, cols, sw), [1, 86])
    json.dump(m, open(f"{out}/seen.json", "w"))


if __name__ == "__main__": main(sys.argv[1], sys.argv[2])
