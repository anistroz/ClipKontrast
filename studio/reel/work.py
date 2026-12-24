"""The reel engine's worker: one small program the app starts for the heavy steps, so the app itself never freezes.

    python work.py prep   DIR SOURCE FROM TO      the take: 1080x1920 at 30 frames, cropped on the face; its sound; its cuts
    python work.py matte  DIR FROM TO OUT         the person cut out of the background, frame by frame
    python work.py pick   DIR FRAME ...           which of these frames shows the person best
    python work.py tryon  DIR FRAME STYLE...      one moment of the take in several styles (look_<style>.jpg)
    python work.py shots  DIR OUT K:A:B:FILE ...  frames A to B of shot K of the plan, as a piece of video
    python work.py sound  DIR                     the whole sound: the voice cleaned, music under it, effects on the beats
    python work.py serve  DIR                     stays open and draws previews while someone edits (one JSON line each way)

DIR is one reel's folder. Progress and answers are JSON lines on stdout. Models are found through CK_YUNET and CK_MODNET."""
import importlib
import json
import math
import os
import subprocess
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import proj, px                                                                                  # noqa: E402

W, H, FPS = 1080, 1920, 30
NOWIN = 0x08000000 if os.name == "nt" else 0
ENGINE = ("kit", "billboard", "styles_a", "styles_b", "styles_c", "styles_d", "style_x")
cv2.setNumThreads(1)


def say(**k):
    print(json.dumps(k), flush=True)


def ff(*a, **k):
    return subprocess.run(["ffmpeg", "-v", "error", "-y", *map(str, a)], check=True, creationflags=NOWIN, stdin=subprocess.DEVNULL, **k)


def writer(path, pix, args, size="1080x1920"):
    return subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", pix, "-s", size, "-r", "30", "-i", "-", *args, path],
                            stdin=subprocess.PIPE, creationflags=NOWIN)


def finish(p, what):
    p.stdin.close()
    if p.wait():
        raise RuntimeError(f"ffmpeg couldn't write {what}")


# ================================================================ the take
def cuts(path):
    """Where the picture jumps. A jump cut in a talking video is small, so each change is measured against its neighbours."""
    c = cv2.VideoCapture(path); fps = c.get(5) or 30; d, pg = [0.0], None
    while True:
        ok, f = c.read()
        if not ok: break
        g = cv2.cvtColor(cv2.resize(f, (90, 160) if f.shape[0] > f.shape[1] else (160, 90), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY).astype(np.float32)
        if pg is not None: d.append(float(np.abs(g - pg).mean()))
        pg = g
    d = np.array(d); out = []
    for k in range(3, len(d) - 3):
        near = np.r_[d[max(0, k - 9):k], d[k + 1:k + 10]]; base = np.median(near) + .15
        if d[k] > 2.2 and d[k] == d[k - 3:k + 4].max() and d[k] / base > 3.2 and d[k] > 1.75 * np.sort(near)[-2]: out.append(k / fps)
    return out


def prep(D, src, a, b):
    a, b = float(a), float(b); seg = f"{D}/seg.mp4"
    cv2.setNumThreads(max(1, (os.cpu_count() or 2) - 1)); say(p=2)
    ff("-ss", a, "-i", src, "-t", b - a, "-vn", "-ar", "48000", "-ac", "2", f"{D}/voice.wav"); say(p=4, voice=1)                                       # the sound first: what is said can be worked out meanwhile
    ff("-ss", a, "-i", src, "-t", b - a + .2, "-vf", "fps=30,scale='if(gt(iw,ih),-2,min(1440,iw))':'if(gt(iw,ih),min(1440,ih),-2)'", "-an",
       "-c:v", "libx264", "-preset", "ultrafast", "-crf", "10", "-pix_fmt", "yuv420p", seg)
    say(p=20)
    cap = cv2.VideoCapture(seg); cap.set(1, 12); ok, im = cap.read()
    if ok: cv2.imwrite(f"{D}/first.part.jpg", cv2.resize(im, (540 * im.shape[1] // im.shape[0], 540) if im.shape[1] > im.shape[0] else (540, 540 * im.shape[0] // im.shape[1]), interpolation=cv2.INTER_AREA), [1, 86]); os.replace(f"{D}/first.part.jpg", f"{D}/first.jpg"); say(p=22)         # something to look at, straight away
    cap.set(1, 0); n = min(int(cap.get(7)), int(round((b - a) * 30))); Ws, Hs = int(cap.get(3)), int(cap.get(4))
    c = [x for x in cuts(seg) if .2 < x < n / 30 - .2]
    say(p=35, cuts=[round(x, 3) for x in c], n=n)
    fd = cv2.FaceDetectorYN.create(near(os.environ["CK_YUNET"]), "", (Ws // 2, Hs // 2), .6); ed = [0] + [int(round(x * 30)) for x in c] + [n]; box = []; seen = two = 0
    for i, j in zip(ed, ed[1:]):
        F = []
        for f in np.linspace(i + 1, max(i + 1, j - 2), 9).astype(int):
            cap.set(1, f); ok, im = cap.read()
            if not ok: continue
            _, r = fd.detect(cv2.resize(im, (Ws // 2, Hs // 2))); seen += 1
            if r is not None:
                r = r[r[:, 2] > .04 * Ws / 2]
                if len(r) > 1 and sorted(r[:, 2] * r[:, 3])[-2] > .45 * max(r[:, 2] * r[:, 3]): two += 1
                if len(r): F.append(max(r, key=lambda q: q[2] * q[3])[:4] * 2)
        box.append(np.median(F, 0).tolist() if F else None)
    known = [x for x in box if x]; empty = [[i, j] for i, j, x in zip(ed, ed[1:], box) if not x]          # stretches with nobody in them: a cutaway in the take
    if not known: say(error="noface"); return
    box = [x or min(((abs(i - k), q) for k, q in enumerate(box) if q), key=lambda z: z[0])[1] for i, x in enumerate(box)]
    cw, ch = min(Ws, Hs * 9 / 16), min(Hs, Ws * 16 / 9); cap.set(1, 0); k = 0; last = None
    p = writer(f"{D}/take.mp4", "bgr24", ["-c:v", "libx264", "-preset", "veryfast", "-crf", "12", "-g", "15", "-pix_fmt", "yuv420p"])
    sharp = 1.35 if ch < 1500 else 1.0
    for f in range(n):
        ok, im = cap.read(); im = im if ok else last; last = im
        while k + 1 < len(box) and f >= ed[k + 1]: k += 1
        x, y, w, h = box[k] if not any(a <= f < b for a, b in empty) else (Ws / 2, 0, 0, 0); x0 = int(np.clip(x + w / 2 - cw * 500 / 1080, 0, Ws - cw)); y0 = int(np.clip(y - .22 * ch, 0, Hs - ch))
        o = cv2.resize(im[y0:y0 + int(ch), x0:x0 + int(cw)], (W, H), interpolation=cv2.INTER_CUBIC)
        if sharp != 1: o = cv2.addWeighted(o, sharp, cv2.GaussianBlur(o, (0, 0), 2.2), 1 - sharp, 0)
        p.stdin.write(o.tobytes())
        if f % 60 == 0: say(p=40 + int(58 * f / n))
    finish(p, "the take"); cap.release(); os.remove(seg)
    json.dump(dict(cuts=[round(x, 3) for x in c], box=box, n=n, two=two > .4 * seen, empty=empty), open(f"{D}/info.json", "w")); say(p=100, n=n, cuts=len(c), two=two > .4 * seen)


# ================================================================ the person, cut out
class Cutter:
    """MODNet: which part of the picture is the person."""
    def __init__(s, threads=4):
        import onnxruntime as ort
        o = ort.SessionOptions(); o.intra_op_num_threads = threads; s.s = ort.InferenceSession(os.environ["CK_MODNET"], o, providers=["CPUExecutionProvider"]); s.i = s.s.get_inputs()[0].name
    def __call__(s, bgr):
        x = cv2.resize(bgr, (320, 576), interpolation=cv2.INTER_AREA)[:, :, ::-1].astype(np.float32) / 127.5 - 1
        return (cv2.resize(s.s.run(None, {s.i: x.transpose(2, 0, 1)[None]})[0][0, 0], (540, 960), interpolation=cv2.INTER_LINEAR) * 255).clip(0, 255).astype(np.uint8)


STEP, LOST = 3, float(os.environ.get("CK_LOST", 9))


def matte(D, a, b, out, threads=2):
    """The person's outline for frames a to b. The model looks at every third frame; between two of those the outline is carried along by how the
    picture itself moved, from both sides. Where that can't be followed (a fast hand), the model looks at that frame too. Never across a cut."""
    a, b = int(a), int(b); cut = Cutter(int(threads)); c = cv2.VideoCapture(f"{D}/take.mp4"); c.set(1, a); ran = 0
    p = writer(out + ".part.mp4", "gray", ["-vf", "scale=out_range=full", "-c:v", "libx264", "-preset", "veryfast", "-crf", "10", "-g", "12", "-pix_fmt", "yuvj420p"], "540x960")
    try: ends = [int(round(x * 30)) for x in json.load(open(f"{D}/info.json")).get("cuts") or []]
    except (OSError, ValueError): ends = []
    ed = sorted({a, b, *[e for e in ends if a < e < b]}); keys = [k for s, e in zip(ed, ed[1:]) for k in sorted({*range(s, e, STEP), e - 1})]
    dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_FAST); yy, xx = np.mgrid[0:480, 0:270].astype(np.float32); last = None; at = a
    small = lambda f: cv2.cvtColor(cv2.resize(f, (270, 480), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
    def carry(g, k):
        """The key frame's outline, and its picture, moved to where things are in the picture g."""
        f = dis.calc(g, k[1], None); mx, my = xx + f[..., 0], yy + f[..., 1]
        return cv2.remap(k[0], cv2.resize(mx, (540, 960)) * 2, cv2.resize(my, (540, 960)) * 2, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE), cv2.remap(k[1], mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    for key in keys:
        wait = []
        while at <= key:
            ok, f = c.read()
            if ok or not wait: wait.append(f if ok else None)
            else: wait.append(wait[-1])
            at += 1
        f = wait.pop(); m = cut(f) if f is not None else (last[0] if last else np.zeros((960, 540), np.uint8)); ran += 1; now = (m, small(f) if f is not None else last[1] if last else np.zeros((480, 270), np.uint8))
        for j, f in enumerate(wait):
            g = small(f); (m0, g0), (m1, g1) = carry(g, last), carry(g, now); u = (j + 1) / (len(wait) + 1); m = cv2.addWeighted(m0, 1 - u, m1, u, 0)
            q = cv2.resize(m, (270, 480), interpolation=cv2.INTER_AREA); band = cv2.dilate(((q > 20) & (q < 235)).astype(np.uint8), np.ones((7, 7))) > 0; off = np.minimum(cv2.absdiff(g0, g), cv2.absdiff(g1, g))[band]
            if off.size and np.percentile(off, 90) > LOST: m = cut(f); ran += 1
            p.stdin.write(m.tobytes())
        p.stdin.write(now[0].tobytes()); last = now; say(n=at - a)
    finish(p, "the cut-out"); os.replace(out + ".part.mp4", out); say(n=b - a, done=1, looked=ran)


def guided(I, p, r=10, e=6e-4):
    k = (2 * r + 1, 2 * r + 1); b = lambda a: cv2.boxFilter(a, -1, k); mI, mp = b(I), b(p); a = (b(I * p) - mI * mp) / (b(I * I) - mI * mI + e); c = mp - a * mI
    return np.clip(b(a) * I + b(c), 0, 1)


class Take:
    """Any frame of the take as the three things a style draws with: the person alone, their outline, the room without them.
    Every shot is moved and scaled so the hair starts at the same height and the head sits in the same place."""
    def __init__(s, D):
        s.D = D; s.info = json.load(open(f"{D}/info.json")); s.n = s.info["n"]; s.c = cv2.VideoCapture(f"{D}/take.mp4"); s.at = -9; s.mc = None; s.mat = -9; s.cut = None; s.mm = {}; s.rows = np.repeat(np.arange(H, dtype=np.float32)[:, None], W, 1); s.src = [int(round(x * 30)) for x in s.info["cuts"]]; s.memo = f"{D}/measured.json"
        if os.path.exists(f"{D}/matte.mp4"): s.mc = cv2.VideoCapture(f"{D}/matte.mp4")
        try: s.T = json.load(open(s.memo))
        except (OSError, ValueError): s.T = {}
    def img(s, i):
        if i != s.at + 1: s.c.set(1, i)
        ok, f = s.c.read(); s.at = i
        if not ok: s.c.set(1, max(0, s.n - 2)); ok, f = s.c.read(); s.at = -9
        return f
    def M(s, i):
        i = int(np.clip(i, 0, s.n - 1))
        if i not in s.mm:
            if len(s.mm) > 24: s.mm.pop(next(iter(s.mm)))
            if s.mc is not None:
                if i != s.mat + 1: s.mc.set(1, i)
                ok, m = s.mc.read(); s.mat = i
                if not ok: s.mc.set(1, max(0, s.n - 2)); ok, m = s.mc.read(); s.mat = -9
                s.mm[i] = m[..., 0]
            else:                                                                               # not cut out yet: this one frame, now
                s.cut = s.cut or Cutter(); k = s.at; s.mm[i] = s.cut(s.img(i))
        return s.mm[i]
    def desk(s, now=False):
        """Where a table starts, if the person sits at one (as a share of the height), else None. The cut-out can't make up its mind about a
        table: it keeps bits of it that change from frame to frame, right across the picture. Then the whole of it is kept."""
        if "desk" not in s.T:
            if s.mc is None and not now: return None                                             # one frame can't show it: pick() looks at two dozen, once
            F = np.stack([cv2.resize(s.M(int(i)), (54, 96), interpolation=cv2.INTER_AREA) for i in np.linspace(3, s.n - 4, 26 if s.mc is not None else 12)]).astype(np.float32) / 255
            wob, on = F.std(0) > .2, F.mean(0); part = np.array([(wob[y] | ((on[y] > .12) & (on[y] < .88))).mean() for y in range(96)])       # how much of each row is in doubt
            y = 0
            if part[82:94].mean() > .5: y = next((y for y in range(58, 92) if part[y] > .4 and part[y:y + 6].mean() > .45), 0)
            s.T["desk"] = round(y / 96, 3)
            s.note()
        return s.T["desk"] or None
    def note(s):
        try: json.dump(s.T, open(s.memo, "w"))
        except OSError: pass
    def place(s, sh):
        """Where the hair starts and the head sits in this shot, from a few of its frames; and how to move it."""
        a, b = sh["src"][0][0], sh["src"][-1][1]; key = f"{a}-{b}-{int(s.mc is not None)}"
        if key not in s.T:
            tops, mids = [], []
            for f in np.linspace(a + 1, max(a + 1, b - 2), 7 if s.mc is not None else 3).astype(int):
                q = s.M(f) > 128; r = np.where(q[:, 130:400].sum(1) > 24)[0]
                if len(r): z = np.where(q[r[0] + 40:r[0] + 130].any(0))[0]; len(z) and (tops.append(r[0] * 2), mids.append(int(z[0] + z[-1])))
            s.T[key] = [float(np.median(tops)), float(np.median(mids))] if tops else [300.0, 500.0]
            try: json.dump(s.T, open(s.memo, "w"))
            except OSError: pass
        hair, cx = s.T[key]; z = float(sh.get("z") or 1.0) * float(np.clip((H - proj.HAIR + 2) / max(1, H - hair), 1.0, 1.4)); y = max(proj.HAIR - z * hair, (1 - z) * H)
        return np.float32([[z, 0, np.clip(proj.CX - z * cx, (1 - z) * W, 0)], [0, z, y]])
    def plates(s, i, T):
        """Moved into place first, while the frame is still small whole numbers, and only then taken apart: half the time."""
        mm = s.M(i)
        if min([abs(i - x) for x in s.src] or [9]) > 2 and s.mc is not None: mm = cv2.addWeighted(cv2.addWeighted(s.M(i - 1), .5, s.M(i + 1), .5, 0), .5, mm, .5, 0)          # steadier edges, never across a cut
        z, w, h = T[0, 0], W // 2, H // 2; move = lambda x, k, by=cv2.BORDER_CONSTANT: cv2.warpAffine(x, np.float32([[z, 0, T[0, 2] / k], [0, z, T[1, 2] / k]]), (W // k, H // k), flags=cv2.INTER_LINEAR, borderMode=by)
        f8 = cv2.cvtColor(cv2.warpAffine(s.img(i), T, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101), cv2.COLOR_BGR2RGB); mr = move(cv2.resize(mm, (w // 2, h // 2), interpolation=cv2.INTER_AREA), 4, cv2.BORDER_REFLECT_101)                    # where a shot moved down, the room above is its own mirror: the head in that mirror is taken out too
        # the outline is fitted to the picture's own edges: worked out at half size, laid on the full one
        grey = cv2.cvtColor(f8, cv2.COLOR_RGB2GRAY); I = cv2.resize(grey, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255; p = move(mm, 2).astype(np.float32) / 255; box = lambda x: cv2.boxFilter(x, -1, (9, 9)); mI, mp = box(I), box(p)
        A = cv2.divide(cv2.subtract(box(cv2.multiply(I, p)), cv2.multiply(mI, mp)), cv2.subtract(box(cv2.multiply(I, I)), cv2.multiply(mI, mI)) + np.float32(5e-4)); AB = cv2.resize(cv2.merge((box(A) / np.float32(255 * .86), (box(mp - A * mI) - np.float32(.06)) / np.float32(.86))), (W, H))
        def outline(r): a, b = cv2.split(AB[r]); return cv2.min(cv2.max(cv2.add(cv2.multiply(a, grey[r].astype(np.float32)), b), 0.0), 1.0)
        m = px.rows(outline, ch=1); dk = s.desk()
        if dk: y0 = T[1, 1] * dk * H + T[1, 2]; m = np.maximum(m, np.clip((s.rows - y0) / 40, 0, 1))
        S = lambda x, k, by=cv2.INTER_AREA: cv2.resize(x, (W // k, H // k), interpolation=by); G = cv2.GaussianBlur
        q = S(f8, 4).astype(np.float32); o = cv2.erode(((S(m, 4) < .04) & (mr < 12)).astype(np.float32), np.ones((5, 5))); qo = cv2.multiply(q, px.c3(o)); q8, o8 = S(qo, 16), S(o, 16)
        far = cv2.resize(G(q8, (0, 0), 22) / (G(o8, (0, 0), 22)[..., None] + 1e-4), (W // 4, H // 4))
        B = (G(S(qo, 8), (0, 0), 8) + .02 * S(far, 8)) / (G(S(o, 8), (0, 0), 8)[..., None] + .02); B = cv2.resize(B, (W, H), interpolation=cv2.INTER_CUBIC)      # deep behind the person: the room's own far colour
        md = cv2.resize(cv2.min(G(cv2.dilate(mr.astype(np.float32) / 255, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (27, 27))), (0, 0), 5) * np.float32(1.25), 1.0), (W, H))
        g = s.gain(); fg, bg = np.zeros((H, W, 3), np.float32), np.empty((H, W, 3), np.float32); lit = (255 * (1 - (1 - np.arange(256) / 255) ** g)).astype(np.float32)
        for y in range(0, H, px.N):
            r = slice(y, min(H, y + px.N)); f = f8[r].astype(np.float32); mm_ = m[r]; d = cv2.max(md[r], mm_); bg[r] = cv2.blendLinear(f, B[r], 1 - d, d)
            if mm_.max() <= .002: continue
            v = cv2.subtract(f, cv2.multiply(B[r], px.c3(1 - mm_))); v = cv2.max(cv2.multiply(v, px.c3(cv2.min(mm_ * 9, 1.0))), (0.0,) * 4)
            if g > 1.03:                                                                        # a dim face brought up to the light the styles are graded for
                v = cv2.multiply(cv2.LUT(px.u8(cv2.multiply(v, px.c3(1 / cv2.max(mm_, .02)))), lit), px.c3(mm_))
            fg[r] = v
        return fg, m, bg
    def gain(s):
        if "gain" not in s.T:
            v = []; b = s.info["box"][0]
            for i in np.linspace(5, max(6, s.n - 6), 7).astype(int):
                f = s.img(i); q = cv2.resize(s.M(i), (W, H)) > 220; r = np.where(q.sum(1) > 60)[0]
                if not len(r): continue
                y0 = r[0] + 120; c = np.where(q[y0:y0 + 200].any(0))[0]
                if not len(c): continue
                x = (c[0] + c[-1]) // 2; k = q[y0:y0 + 260, max(0, x - 110):x + 110]; v += [np.percentile(f[y0:y0 + 260, max(0, x - 110):x + 110].mean(2)[k], 60)] if k.sum() > 4000 else []
            y = float(np.median(v)) if v else 110.0; g = float(np.clip(math.log(1 - 118 / 255) / math.log(1 - min(y, 117.9) / 255), 1, 2.6)); s.T["gain"] = [round(y, 1), round(g, 3)]
            try: json.dump(s.T, open(s.memo, "w"))
            except OSError: pass
        return s.T["gain"][1]


# ================================================================ drawing
hexrgb = lambda h: tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def tint(style, mods, col):
    """The style's own accent colour, changed to the person's. Each style keeps it in its own few places."""
    c = np.array(hexrgb(col), np.float32); up, dn = (lambda k: c + (255 - c) * k), (lambda k: c * k); t = lambda x: tuple(float(v) for v in x); K = mods; allm = [m for m in mods.values()]
    def put(name, v):
        for m in allm:
            if hasattr(m, name): setattr(m, name, v)
    ramp = lambda a, b, d: ((0, t(up(a))), (.55, t(c * b)), (1, t(dn(d))))
    if style == "billboard": put("LIME", c)
    elif style == "retro": L = "tint"; K["styles_a"].R_[L] = c; R = K["styles_a"].Retro; R.LOOKS = [(a, b, L) for a, b, _ in R.LOOKS]; R.SC = [(a, b, L) for a, b, _ in R.SC]
    elif style == "aurora": put("CREAMY", ramp(.75, 1, .72)); put("GOLD", ((0, t(up(.5))), (.45, t(c)), (.62, t(dn(.7))), (1, t(up(.2)))))
    elif style == "layercut": put("SILVER", ((0, t(up(.8))), (.42, t(c)), (.52, t(up(.6))), (1, t(dn(.7)))))
    elif style == "eclipse": put("BLUE", c)
    elif style == "wine": put("AMBER", c); put("PEACH", ((0, t(up(.35))), (1, t(c)))); K["styles_b"].WHITE = c
    elif style == "explainer": put("CLAY", c); put("SUN", up(.35))
    elif style == "collage": put("NAVY", ramp(.25, .8, .45))
    elif style == "spiral": put("LEAF", c); put("MOSS", ramp(.7, 1, .65))
    elif style == "cobalt": put("COB", c); d = K["styles_c"].Letters.draw; d.__defaults__ = tuple(c if i == 0 else x for i, x in enumerate(d.__defaults__))
    elif style == "lamplight": K["styles_d"].WHITE = c
    elif style == "redline": put("MAR", dn(.43)); put("REDD", c); K["styles_d"].RedWord.__init__.__kwdefaults__["cols"] = (dn(.43), c); K["styles_d"].hgrad.__defaults__ = (dn(.43), c)


class Billboard:
    def __init__(s, mod): s.r = mod.Reel()
    def frame(s, fg, m, bg, i): return s.r.frame(fg, m, bg, i)


def style(plan, name):
    """The named style, ready to draw this plan. The style files read the plan as they load, so they are loaded afresh."""
    proj.load(plan, name)
    for m in ENGINE: sys.modules.pop(m, None)
    mods = {m: importlib.import_module(m) for m in ENGINE if m != "style_x" or name == "custom"}; tw = plan.get("TWEAK") or {}
    if tw.get("color") and name != "custom": tint(name, mods, tw["color"])
    if name == "billboard": return Billboard(mods["billboard"])
    if name == "custom": C = mods["style_x"].Custom
    else: C = getattr(mods[dict(retro="styles_a", aurora="styles_a", layercut="styles_a", eclipse="styles_a", cobalt="styles_c", lamplight="styles_d", redline="styles_d").get(name, "styles_b")], name.capitalize())
    return C(mods["kit"].shots())


class Media:
    """A person's own photo or clip laid over a shot: the whole screen, or in a card above their shoulder."""
    def __init__(s, m, size):
        s.m = m; s.how = m.get("how"); s.v = None; s.last = None; s.i = -1
        if m["kind"] == "video": s.v = cv2.VideoCapture(near(m["path"])); s.fps = s.v.get(5) or 30
        else:
            from PIL import Image, ImageOps
            s.im = np.asarray(ImageOps.exif_transpose(Image.open(m["path"])).convert("RGB")).astype(np.float32)
    def pic(s, dt):
        if s.v is None: return s.im
        want = int(dt * s.fps)
        while s.i < want:
            ok, f = s.v.read()
            if not ok:
                if s.last is None: break
                s.v.set(1, 0); s.i = want; break
            s.last = f[:, :, ::-1].astype(np.float32); s.i += 1
        return s.last if s.last is not None else np.zeros((H, W, 3), np.float32)
    def lay(s, out, dt, left):
        a = s.pic(dt); h, w = a.shape[:2]; full = s.how != "card"; bw, bh = (W, H) if full else (900, 620); k = max(bw / w, bh / h) * (1 + .05 * min(1, dt / 3)); b = cv2.resize(a, (int(w * k) + 1, int(h * k) + 1), interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_LINEAR); y, x = (b.shape[0] - bh) // 2, (b.shape[1] - bw) // 2; b = b[y:y + bh, x:x + bw]
        q = 1 - (1 - min(1, dt / .25)) ** 3
        if full: return b * q + out * (1 - q)
        al = np.zeros((bh + 80, bw + 80), np.uint8); cv2.rectangle(al, (40 + 36, 40), (40 + bw - 36, 40 + bh), 255, -1); cv2.rectangle(al, (40, 40 + 36), (40 + bw, 40 + bh - 36), 255, -1); [cv2.circle(al, (cx, cy), 36, 255, -1, cv2.LINE_AA) for cx in (76, 4 + bw) for cy in (76, 4 + bh)]
        al = al.astype(np.float32) / 255; pic = np.zeros((bh + 80, bw + 80, 3), np.float32); pic[40:40 + bh, 40:40 + bw] = b; y0, x0 = int(110 + 60 * (1 - q)), 50; r = out[y0:y0 + bh + 80, x0:x0 + bw + 80]; sh = cv2.GaussianBlur(al, (0, 0), 16)[..., None] * .5 * q; r *= 1 - sh; m = (al * q)[..., None]; r *= 1 - m; r += pic * m
        return out


class Painter:
    def __init__(s, D, plan, name, take=None): s.t = take or Take(D); s.plan = plan; s.st = style(plan, name); s.media = {}; s.tag = None; s.name = name; s.pl = {}
    def shot(s, i):
        ed = [0] + [int(round(c * 30)) for c in s.plan["CUTS"]]; return max(k for k, a in enumerate(ed) if a <= i or k == 0)
    def source(s, i, k):
        """The take's own frame for frame i of the reel: a shot can be made of more than one piece of it."""
        left = i - ([0] + [int(round(c * 30)) for c in s.plan["CUTS"]])[k]; R = s.plan["SHOTS"][k]["src"]
        for a, b in R:
            if left < b - a: return a + left
            left -= b - a
        return R[-1][1] - 1
    def frame(s, i):
        k = s.shot(i); sh = s.plan["SHOTS"][k]; f = s.source(i, k)
        if any(a <= f < b for a, b in s.t.info.get("empty") or []): return s.cutaway(i, k, f)
        if k not in s.pl: s.pl[k] = s.t.place(sh)
        im = s.st.frame(*s.t.plates(f, s.pl[k]), i); t0 = ([0.0] + s.plan["CUTS"])[k]
        if sh.get("media") or s.plan.get("HANDLE"):
            im = im.astype(np.float32)
            if sh.get("media"):
                if k not in s.media: s.media[k] = Media(sh["media"], None)
                im = s.media[k].lay(im, i / 30 - t0, 0)
            if s.plan.get("HANDLE"): im = s.handle(im)
        return im if im.dtype == np.uint8 else px.u8(im)
    def cutaway(s, i, k, f):
        """Nobody in the picture: it is shown as it is, with the shot's big words over it in the style's own lettering."""
        im = s.t.img(f)[:, :, ::-1].astype(np.float32) * .92; t = i / 30; sh = s.plan["SHOTS"][k]; end = (s.plan["CUTS"] + [s.plan["END"]])[k]; now = [e for e in sh.get("top", []) + sh.get("low", []) if e["at"] <= t < (e.get("out") or end)]
        if now:
            e = now[-1]; T = sys.modules["kit"].T; name = proj.BIG.get(s.name, "inter-tight-800"); up = s.name in ("retro", "aurora", "layercut", "eclipse"); key = (k, e["at"])
            if key not in s.pl: s.pl[key] = T(e["big"].upper() if up else e["big"], name, 230, -.02, width=940)
            w = s.pl[key]; q = min(1.0, (t - e["at"]) / .18 + .3); c = (s.plan.get("TWEAK") or {}).get("color"); col = np.array(hexrgb(c) if c else (255, 255, 255), np.float32); y = 1330 + 24 * (1 - q)
            sys.modules["kit"].put(im, w.blur(16), np.zeros(3, np.float32), 540 - w.w / 2 - w.p, y - w.b + 6, .75 * q); w.draw(im, 540 - w.w / 2, y, col, q)
        if s.plan.get("HANDLE"): im = s.handle(im)
        return np.clip(im, 0, 255).astype(np.uint8)
    def handle(s, im):
        if s.tag is None:
            from PIL import Image, ImageDraw
            f = proj.font("inter-tight-600", 40); w = int(f.getlength(s.plan["HANDLE"])) + 40; a = Image.new("L", (w, 80), 0); ImageDraw.Draw(a).text((20, 54), s.plan["HANDLE"], font=f, fill=255, anchor="ls"); s.tag = np.asarray(a, np.float32) / 255; s.tsh = cv2.GaussianBlur(s.tag, (0, 0), 5)
        h, w = s.tag.shape; w = min(w, W); x = (W - w) // 2; r = im[1770:1770 + h, x:x + w]; r *= 1 - .6 * s.tsh[:, :w, None]; a = .82 * s.tag[:, :w, None]; r *= 1 - a; r += 250 * a; return im


def still(P, i, path, wide=None):
    im = P.frame(i)[:, :, ::-1]
    if wide: im = cv2.resize(im, (wide, wide * 16 // 9), interpolation=cv2.INTER_AREA)
    cv2.imwrite(path + ".part.jpg", im, [1, 88]); os.replace(path + ".part.jpg", path)


def pick(D, F):
    """Of these frames of the reel, the one where the person looks best: facing us, sharp, eyes up."""
    plan = json.load(open(f"{D}/plan.json")); T = Take(D); ed = [0] + [int(round(c * 30)) for c in plan["CUTS"]]; fd = cv2.FaceDetectorYN.create(near(os.environ["CK_YUNET"]), "", (540, 960), .5); best = (-99, int(F[0]))
    for j, i in enumerate(int(f) for f in F):
        k = max(k for k, a in enumerate(ed) if a <= i or k == 0); left = i - ed[k]
        for a, b in plan["SHOTS"][k]["src"]:
            if left < b - a: break
            left -= b - a
        im = cv2.resize(T.img(min(b - 1, a + left)), (540, 960), interpolation=cv2.INTER_AREA); _, r = fd.detect(im)
        if r is None: continue
        q = max(r, key=lambda q: q[2] * q[3]); x, y, w, h = q[:4]; e1, e2, no, m1, m2 = q[4:14].reshape(5, 2); eye, mouth = (e1 + e2) / 2, (m1 + m2) / 2
        turn = abs(no[0] - (eye[0] + mouth[0]) / 2) / max(1, w); drop = (no[1] - eye[1]) / max(1, mouth[1] - eye[1]); g = cv2.cvtColor(im[max(0, int(y)):int(y + h), max(0, int(x)):int(x + w)], cv2.COLOR_BGR2GRAY)
        s = 3 * float(q[14]) - 9 * turn - 7 * abs(drop - .56) + min(1.2, cv2.Laplacian(g, cv2.CV_32F).std() / 14) - .09 * j
        if s > best[0]: best = (s, i)
    try:                                                                                         # you, cut out, to show while the styles are tried on
        f, m = T.img(best[1]), T.M(best[1]); f = cv2.resize(f, (540, 960), interpolation=cv2.INTER_AREA); cv2.imwrite(f"{D}/cut.part.webp", np.dstack([f, m]), [cv2.IMWRITE_WEBP_QUALITY, 86]); os.replace(f"{D}/cut.part.webp", f"{D}/cut.webp"); say(cut=1)
    except Exception as e: print(f"cut: {e}", file=sys.stderr)
    T.desk(True); say(f=best[1], score=round(float(best[0]), 2))


def tryon(D, i, names):
    plan = json.load(open(f"{D}/plan.json")); T = Take(D)
    for n in names:
        try: s = f"{n}"; still(Painter(D, dict(plan, TWEAK={}), n, T), int(i), f"{D}/look_{n}.jpg", 540); say(look=s)
        except Exception as e: say(look=n, error=f"{type(e).__name__}: {e}"[:300])


def shots(D, out, todo):
    plan = json.load(open(f"{D}/plan.json")); P = Painter(D, plan, plan["STYLE"]); ed = [0] + [int(round(c * 30)) for c in plan["CUTS"]] + [int(round(plan["END"] * 30))]
    for x in todo:                                                                              # shot : first and last frame of the piece : its file
        k, a, b, name = x.split(":", 3); k, a, b = int(k), int(a), int(b); path = os.path.join(out, name)
        p = writer(path + ".part.mp4", "rgb24", ["-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-maxrate", "12M", "-bufsize", "24M", "-g", "30", "-threads", "2", "-pix_fmt", "yuv420p", "-video_track_timescale", "15360"])
        at = min(ed[k + 1] - 1, ed[k] + int(.7 * (ed[k + 1] - ed[k])))
        for i in range(ed[k] + a, ed[k] + b):
            im = P.frame(i); p.stdin.write(im.tobytes()); say(f=1, k=k)
            if (i - a - ed[k]) % 9 == 0:                                                                 # a small copy for whoever is watching it being made
                try: q = f"{path[:-4]}.now.jpg"; cv2.imwrite(q, cv2.resize(im[:, :, ::-1], (324, 576), interpolation=cv2.INTER_AREA), [1, 78]); os.replace(q, os.path.join(out, f"now-{k}.jpg")); say(pic=i, k=k)
                except OSError: pass
            if i == at: cv2.imwrite(path[:-4].split("-")[0] + ".jpg", cv2.resize(im[:, :, ::-1], (270, 480), interpolation=cv2.INTER_AREA), [1, 88])
        finish(p, "a shot"); os.replace(path + ".part.mp4", path); say(shot=k)


# ================================================================ the sound
SR = 48000
#            music, word, its level, whip cut, small cut, second word
SOUND = dict(billboard=("unsolved", "hit", -20, "whoosh", None, "swoosh"), retro=("retro-sports", "hit", -17, "shutter", "shutter", "swoosh"), aurora=("covert-operations", "hit", -23, "whoosh", None, "swoosh"), layercut=("covert-operations", "hit", -20, "whoosh", None, "swoosh"),
             eclipse=("warped", "hit", -20, "glitch", "swoosh", "pop"), wine=("unsolved", "hit", -20, "whoosh", None, "swoosh"), explainer=("town-theme", "pop", -21, "swoosh", None, "pop"), collage=("mysterious-clock", "pop", -19, "swoosh", "shutter", "pop"),
             lamplight=("sunset-plains", "pop", -25, "swoosh", None, "swoosh"), redline=("super-action", "hit", -18, "whoosh", "glitch", "hit"), cobalt=("jazz-flute", "pop", -20, "whoosh", "swoosh", "pop"), spiral=("sunset-plains", "pop", -22, "whoosh", None, "swoosh"))


def sound(D, stems=None):
    import soundfile as sf
    P = json.load(open(f"{D}/plan.json")); st = P["STYLE"]; S = P["SHOTS"]; C = P["CUTS"]; whip = set(P.get("WHIP") or []); N = int(round(P["END"] * SR)); mix_ = P.get("SOUND") or {}
    def load(*a): ff(*a, "-ar", SR, "-ac", "2", f"{D}/tmp.wav"); return sf.read(f"{D}/tmp.wav", dtype="float32")[0]
    fit = lambda a: np.pad(a[:N], ((0, max(0, N - len(a))), (0, 0))); full = sf.read(f"{D}/voice.wav", dtype="float32", always_2d=True)[0]; bits = []; R = []
    for a, b in [tuple(r) for sh in S for r in sh["src"]]:                                                     # the pieces of the take that are used, joined; neighbours stay whole
        if R and R[-1][1] == a: R[-1][1] = b
        else: R.append([a, b])
    for j, (a, b) in enumerate(R):
        x = full[int(a * SR / 30):int(b * SR / 30)].copy(); x = np.pad(x, ((0, max(0, int(b * SR / 30) - int(a * SR / 30) - len(x))), (0, 0))); e = min(480, len(x) // 2)
        if len(R) > 1 and e: r = np.linspace(0, 1, e)[:, None]; x[:e] *= r if j else 1; x[-e:] *= r[::-1] if j < len(R) - 1 else 1
        bits.append(x)
    raw = fit(np.concatenate(bits)); mono = raw.mean(1); db = lambda a: 20 * np.log10(np.sqrt((a ** 2).mean()) + 1e-9)
    fr = np.array([db(mono[i:i + 2401]) for i in range(0, max(1, N - 2401), 960)]); sp, floor = float(np.percentile(fr, 90)), float(np.percentile(fr, 5)); own = floor > sp - 36                 # a take with music under it never goes really quiet
    sf.write(f"{D}/cut.wav", raw, SR); want = mix_.get("clean", True); clean = "afftdn=nr=10:nf=-45," if want and not own else ""; quiet = False
    if want and own:                                                                            # something is always there under the voice: noise goes, music stays
        try:
            import voice
            ff("-i", f"{D}/cut.wav", "-ar", "16000", "-ac", "1", f"{D}/tmp.wav"); y = voice.clean(raw, sf.read(f"{D}/tmp.wav", dtype="float32")[0])
            if voice.music_under(raw, y) < 5: sf.write(f"{D}/cut.wav", y, SR); own, quiet = False, True
        except Exception as e: print(f"voice: {type(e).__name__}: {e}", file=sys.stderr)
    v = fit(load("-i", f"{D}/cut.wav", "-af", clean + "highpass=f=75,acompressor=threshold=-20dB:ratio=2.0:attack=8:release=140:makeup=1.4,loudnorm=I=-15:TP=-2:LRA=7"))
    sp_ = P.get("SPEC") or {}
    bed, word, wg, cut, small, low = SOUND.get(st) or ({"calm": "sunset-plains", "medium": "unsolved", "fast": "warped"}.get(sp_.get("motion"), "unsolved"), "pop" if sp_.get("motion") == "calm" else "hit", -21, {"paper": "swoosh", "cut": "shutter"}.get(sp_.get("cut"), "whoosh"), None, "swoosh")
    K = {k: load("-i", os.path.join(os.environ["CK_SFX"], k + ".wav")) for k in ("whoosh", "swoosh", "hit", "boom", "pop", "glitch", "bass", "shutter")}; fx = np.zeros((N, 2), np.float32)
    def add(name, t, g, pan=0.0):
        a = K[name]; i = int(t * SR); a = a[max(0, -i):]; i = max(0, i); q = min(len(a), N - i)
        if q > 0: fx[i:i + q] += a[:q] * 10 ** (g / 20) * np.array([1 - max(0, pan), 1 + min(0, pan)], np.float32)
    add("boom", 0, -18)
    for j, c in enumerate(C):
        if c in whip: add(cut, c - (.45 if cut == "whoosh" else .12 if cut == "swoosh" else .02), {"whoosh": -18, "swoosh": -20, "glitch": -24, "shutter": -21}[cut], .3 * (1 if j % 2 else -1))
        elif small: add(small, c - .02, -26)
    for sh in S:
        for x in sh.get("top", []):
            if x["at"] > P["END"]: continue
            add(word, max(0, x["at"]), wg - 1); x.get("look") in ("dull", "alert") and add("bass", x["at"] + .05, -20); x.get("look") == "strike" and add("swoosh", x["at"] + .1, -20)
        for x in sh.get("low", []): add(low, x["at"] - (.12 if low == "swoosh" else 0), -24)
    [add("pop", t + .05, -22) for _, t in (P.get("LIST") or {}).get("items", [])]
    fv = float(mix_.get("fx", 60)) / 60; mv = float(mix_.get("music", 60)) / 60; at = np.arange(N); fade = np.minimum(1, np.minimum(at / (.12 * SR), (N - at) / (.35 * SR))); voice_ = v * np.minimum(1, (N - at) / (.12 * SR))[:, None]; bed_ = np.zeros((N, 2), np.float32)
    f = mix_.get("file"); pick = mix_.get("bed", "auto"); f = f if pick == "mine" and f and os.path.exists(f) else None if pick == "none" or (own and pick == "auto") else os.path.join(HERE, "music", bed + ".mp3")
    if f and mv > 0:
        e = np.abs(v).mean(1); k = int(.03 * SR); e = np.convolve(e, np.ones(k) / k, "same")[::480]; e = np.convolve(e, np.ones(18) / 18, "same"); duck = np.interp(at, np.arange(len(e)) * 480, 1 / (1 + 9 * e))
        m = load("-stream_loop", "20", "-i", f, "-t", P["END"] * 1.07 + 3, "-vn", "-af", "highpass=f=60,lowpass=f=9000,loudnorm=I=-24:TP=-6"); off, bt = 0, None
        try:                                                                                    # started so that its beats fall on the cuts and the big words
            import voice
            bt = voice.beats(m[:SR * 40])
            if bt:
                ev = [(c, 1.0) for c in C] + [(x["at"], 1.4) for sh in S for x in sh.get("top", []) if x["at"] < P["END"]]; at_ = np.array([t for t, _ in ev]); w_ = np.array([w for _, w in ev])
                T, z = max(((T, (w_ * np.exp(2j * np.pi * at_ / T)).sum()) for T in bt[0] * np.linspace(.94, 1.06, 97)), key=lambda q: abs(q[1]) * (1 - .8 * abs(q[0] / bt[0] - 1)))         # up to 6% quicker or slower, which nobody hears
                m = load("-i", f"{D}/bed.wav", "-af", f"atempo={bt[0] / T:.4f}") if abs(T / bt[0] - 1) > .002 and not sf.write(f"{D}/bed.wav", m, SR) else m; ph = bt[1] * T / bt[0]; off = int(((ph / T - np.angle(z) / (2 * np.pi)) % 1) * T * SR)
        except Exception as e: print(f"beats: {type(e).__name__}: {e}", file=sys.stderr)
        m = fit(m[off:]); bed_ = m * (.62 * mv * duck * fade)[:, None]
    mix = voice_ + fx * fv + bed_; k = max(1, np.abs(mix).max() / .98)
    if stems:                                                                                   # for another editor: each on its own, together the same as the reel
        for n, x in (("voice", voice_), ("music", bed_), ("effects", fx * fv)): sf.write(f"{D}/stems/{n}.wav", (x / k).astype(np.float32), SR, subtype="PCM_16")
        [os.remove(f"{D}/{x}") for x in ("tmp.wav", "cut.wav", "bed.wav") if os.path.exists(f"{D}/{x}")]; say(done=1); return
    sf.write(f"{D}/mix.wav", mix / k, SR); ff("-i", f"{D}/mix.wav", "-af", "loudnorm=I=-14:TP=-1.2:LRA=8", "-ar", "48000", "-c:a", "aac", "-b:a", "192k", f"{D}/sound.m4a")
    [os.remove(f"{D}/{x}") for x in ("tmp.wav", "mix.wav", "cut.wav", "bed.wav") if os.path.exists(f"{D}/{x}")]; say(done=1, own_music=bool(own), cleaned=quiet, bed=os.path.basename(f) if f else None)


def serve(D):
    """Previews while someone edits: {"plan": {...}, "f": frame, "out": path} in, {"ok": 1} or {"error": ...} out."""
    T = None; key = None; P = None
    say(ready=1)
    for line in sys.stdin:
        try:
            q = json.loads(line); have = os.path.exists(f"{D}/matte.mp4")
            if T is None or (T.mc is None and have): T = Take(D); key = None
            k = json.dumps(q["plan"], sort_keys=True)
            if k != key: P = Painter(D, q["plan"], q["plan"]["STYLE"], T); key = k
            still(P, int(q["f"]), q["out"], 540); say(ok=1, id=q.get("id"))
        except Exception as e: key = None; say(error=f"{type(e).__name__}: {e}"[:300])


def near(p):
    """A path as seen from the reel's folder. OpenCV on Windows can't open a path with letters outside English in it (a user's name,
    say), so everything is worked on from inside the folder, by short plain names."""
    try: return os.path.relpath(p)
    except ValueError: return p                                                                  # on another drive


if __name__ == "__main__":
    c, D, *a = sys.argv[1:]
    try:
        if c == "prep": a[0] = os.path.abspath(a[0])
        os.chdir(D); D = "."
        if c == "tryon": tryon(D, a[0], a[1:])
        elif c == "pick": pick(D, a)
        elif c == "shots": shots(D, a[0], a[1:])
        else: dict(prep=prep, matte=matte, sound=sound, serve=serve)[c](D, *a)
    except Exception as e:                                                                       # noqa: BLE001 - said to the app, which says it to the person
        import traceback; traceback.print_exc(); say(error=f"{type(e).__name__}: {e}"[:400]); sys.exit(1)
