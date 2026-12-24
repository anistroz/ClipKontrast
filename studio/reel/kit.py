"""What every reel style shares: the plan with its measured places, type, reveals, captions, small drawn things, cuts."""
import json, math, re
import cv2, numpy as np
import proj, px, functools
from proj import SHOTS, CUTS, END, WHIP, CHECK, in_check, HEAD, HEAD_T, ACCENT
from billboard import F, W, H, FPS, glyphs, outline, soft, streak, rr, clamp, out3, out5, fr

A32 = lambda *c: np.array(c, np.float32)
WHITE, BLACK = A32(255, 255, 255), A32(0, 0, 0)
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
RNG = np.random.default_rng(3)


def noise(sig, seed=0, h=H, w=W):
    n = np.random.default_rng(seed).normal(0, 1, (h // 2, w // 2)).astype(np.float32)
    if sig: n = cv2.GaussianBlur(n, (0, 0), sig); n /= n.std()
    return cv2.resize(n, (w, h))


GRAIN = [noise(0, s) for s in range(5)]
def grain(im, i, k):
    g = GRAIN[i % 5]
    for a in range(0, H, 32): r = slice(a, a + 32); im[r] = cv2.add(im[r], px.c3(g[r] * np.float32(k)))
    return im
@functools.lru_cache(24)
def radial(cx, cy, rx, ry): a = np.exp(-(((XX - cx) / rx) ** 2 + ((YY - cy) / ry) ** 2)); a.flags.writeable = False; return a          # the same few glows, frame after frame
def mix(a, b, m): return a + (b - a) * m
def sat(x, s): return px.sat(x.astype(np.float32, copy=False), s)
def curve(x, k=.72):
    x = np.ascontiguousarray(x, np.float32)
    if x.ndim == 3 and x.shape[2] == 3 and x.shape[1] == W and x.shape[0] > 64: return px.rows(lambda r: px.curve(x[r], k), x.shape[0])
    x = np.clip(x / 255, 0, 1); return np.minimum(x, x * (2 * k * x + (1 - k))) * 255


def grad(h, *stops):
    """A vertical colour ramp for type: (place 0-1, colour) ..."""
    p = np.linspace(0, 1, h, dtype=np.float32); return np.stack([np.interp(p, [s[0] for s in stops], [s[1][c] for s in stops]) for c in range(3)], 1).astype(np.float32)[:, None, :]


def put(dst, a, col, x, y, op=1.0, add=False):
    h, w = a.shape; x, y = int(round(x)), int(round(y)); x0, y0, x1, y1 = max(0, x), max(0, y), min(dst.shape[1], x + w), min(dst.shape[0], y + h)
    if x1 <= x0 or y1 <= y0 or op <= .003: return
    if getattr(col, "ndim", 1) == 3: col = col[y0 - y:y1 - y, (x0 - x if col.shape[1] > 1 else 0):(x1 - x if col.shape[1] > 1 else 1)]
    if (x1 - x0) * (y1 - y0) > 9000 and dst.dtype == np.float32 and dst.shape[2] == 3:
        a = a[y0 - y:y1 - y, x0 - x:x1 - x]; flat = getattr(col, "ndim", 1) == 1; w = x1 - x0
        for j in range(0, y1 - y0, 32):
            k = np.ascontiguousarray(a[j:j + 32], np.float32); n = len(k)
            if k.max() <= .002: continue                                                        # the empty room round the letters
            k = cv2.multiply(k, float(op)); m = px.c3(k); q = np.ascontiguousarray(dst[y0 + j:y0 + j + n, x0:x1])
            ink = cv2.multiply(m, px.four(col)) if flat else cv2.multiply(m, np.ascontiguousarray(np.broadcast_to(col[j:j + n] if len(col) > 1 else col, (n, w, 3)), np.float32))
            dst[y0 + j:y0 + j + n, x0:x1] = cv2.add(q if add else cv2.multiply(q, px.c3(1 - k)), ink)
        return
    m = (a[y0 - y:y1 - y, x0 - x:x1 - x] * op)[..., None]; r = dst[y0:y1, x0:x1]
    if add: r += m * col
    else: r *= 1 - m; r += m * col


class T:
    """A line of type, made once. x, y: where its left edge and baseline go."""
    def __init__(s, text, font, size, track=0.0, width=None, stroke=0, pad=60):
        if width:
            while size > 40:
                f = F(font, size)
                if f.getlength(text) + track * size * (len(text) - 1) <= width: break
                size -= 4
        s.f = F(font, size); s.size, s.text = size, text; s.a, s.p, s.b, s.letters = glyphs(text, s.f, track * size, pad=pad)
        if stroke: s.o, s.inner, *_ = outline(text, s.f, track * size, stroke)
        s.w = s.a.shape[1] - 2 * s.p; r = np.where(s.a.max(1) > .3)[0]; r = r if len(r) else np.array([s.b - 1, s.b]); s.top, s.bot = s.b - r[0], r[-1] - s.b                        # ink above and below the baseline
        s.c = {}
    def blur(s, k):
        if k not in s.c: s.c[k] = soft(s.a, k)
        return s.c[k]
    def ramp(s, *stops):
        """Colours that run over the letters themselves, top to baseline."""
        g = grad(s.a.shape[0], *[((s.b - s.top + p * s.top) / s.a.shape[0], c) for p, c in stops]); return g
    def draw(s, dst, x, y, col, op=1.0, a=None, add=False): put(dst, s.a if a is None else a, col, x - s.p, y - s.b, op, add)
    def rise(s, q):
        """Coming up from behind its own baseline."""
        k = int((1 - q) * (s.top + s.bot + 14)); r = np.zeros_like(s.a)
        if k < s.a.shape[0]: r[k:] = s.a[:s.a.shape[0] - k]
        r[s.b + s.bot + 8:] = 0; return r


def row(words, font, size, x, y, align="c", maxw=840, lh=1.16, track=0.0, up=True):
    """Small words set in one or two rows, each with the second it is said: [(t, T, x, baseline)]. y: the last (up) or first row."""
    if not words: return []
    f = F(font, size); gap = f.getlength(" ") + track * size; ks = [f.getlength(w) + track * size * (len(w) - 1) for _, w in words]; wd = lambda a, b: sum(ks[a:b]) + gap * (b - a - 1); n = len(words); rows = [(0, n)]
    if wd(0, n) > maxw: j = min(range(1, n), key=lambda j: max(wd(0, j), wd(j, n))); rows = [(0, j), (j, n)]
    out = []
    for r, (a, b) in enumerate(rows):
        yy = y - (len(rows) - 1 - r) * lh * size if up else y + r * lh * size; xx = x - wd(a, b) / 2 if align == "c" else x
        for i in range(a, b): out.append((words[i][0], T(words[i][1], font, size, track, pad=30), xx, yy)); xx += ks[i] + gap
    return out


# ---------------------------------------------------------------- the words, for running captions
def heard():
    """The words as they go on screen, spelling already put right. None when captions are off."""
    return proj.WORDS if proj.P.get("CAPTIONS", True) else []


def pages(most=3, chars=19):
    out, cur = [], []
    ws = heard()
    for i, w in enumerate(ws):
        cur.append((w["s"], w["w"])); nx = ws[i + 1]["s"] if i + 1 < len(ws) else END
        cut = any(w["s"] < c <= nx + .02 for c in CUTS); long = len(" ".join(x for _, x in cur)) + (len(ws[i + 1]["w"]) if i + 1 < len(ws) else 0) >= chars
        if w["w"][-1] in ".,?:!" or cut or len(cur) >= most or long: out.append([cur[0][0], min([nx, w["s"] + 1.1] + [c - .01 for c in CUTS if c > w["s"] + .06][:1]), cur]); cur = []
    return out


norm = lambda w: re.sub(r"[^a-z0-9]", "", w.lower())
KEYS = [(e["at"], {norm(x) for x in e["big"].split()} - {"it", "to", "my", "at", "with", "the"}) for sh in SHOTS for z in ("top", "low") for e in sh.get(z, [])]
def is_key(t, w): return any(abs(t - at) < .55 and norm(w) in k for at, k in KEYS)


# ---------------------------------------------------------------- the plan, measured
def shots(m=None):
    """Each shot with its place in time. The plates put every head in the same place, so hair and middle are fixed."""
    ed = [0.0] + CUTS + [END]; out = []
    for i, sh in enumerate(SHOTS):
        t0, t1 = ed[i], ed[i + 1]; ents = lambda z: [dict(e, lead=e.get("lead") or [], end=e.get("out") or t1, i=j) for j, e in enumerate(sh.get(z, []))]
        out.append(dict(sh, k=i, t0=t0, t1=t1, hair=float(proj.HAIR) - proj.P.get("LIFT", 0), cx=float(proj.CX), T=ents("top"), L=ents("low")))
    return out


# ---------------------------------------------------------------- small drawn things
def disc(r): return rr(int(2 * r), int(2 * r), int(r))
def poly(dst, pts, col, w, op=1.0, glow=0):
    """An anti-aliased line through points, optionally glowing."""
    if len(pts) < 2: return
    p = np.asarray(pts, np.float32); x0, y0 = np.floor(p.min(0) - w - glow * 3 - 4).astype(int); x1, y1 = np.ceil(p.max(0) + w + glow * 3 + 4).astype(int); x0, y0 = max(x0, -200), max(y0, -200); x1, y1 = min(x1, W + 200), min(y1, H + 200)
    if x1 <= x0 or y1 <= y0: return
    a = np.zeros((y1 - y0, x1 - x0), np.uint8); cv2.polylines(a, [np.round((p - (x0, y0)) * 16).astype(np.int32)], False, 255, max(1, int(w)), cv2.LINE_AA, 4); a = a.astype(np.float32) / 255
    if glow: put(dst, soft(a, glow), col, x0, y0, op * .8, add=True)
    put(dst, a, col, x0, y0, op)


def warp(im, al, cx, cy, deg=0, sc=1.0, sx=1.0):
    """A picture with its alpha, turned and scaled about its middle, placed on a full frame: (picture, alpha)."""
    h, w = al.shape; M = cv2.getRotationMatrix2D((w / 2, h / 2), deg, sc); M[0] *= sx; M[0, 2] += cx - w / 2 * sx; M[1, 2] += cy - h / 2
    M[0, 2] = cx - (M[0, 0] * w / 2 + M[0, 1] * h / 2); M[1, 2] = cy - (M[1, 0] * w / 2 + M[1, 1] * h / 2)
    a = cv2.warpAffine(al, M, (W, H), flags=cv2.INTER_LINEAR); return (cv2.warpAffine(im, M, (W, H), flags=cv2.INTER_LINEAR) if im is not None else None), a


def over(dst, im, al, op=1.0): a = (al * op)[..., None]; dst *= 1 - a; dst += im * a


def torn(w, h, seed=0, rough=9, sides="lrtb"):
    """A piece of torn paper: its shape, and the white fibre showing along the torn edge."""
    r = np.random.default_rng(seed); n = lambda k: cv2.GaussianBlur(r.normal(0, 1, (1, k)).astype(np.float32), (0, 0), 16)[0] * 5.2 + cv2.GaussianBlur(r.normal(0, 1, (1, k)).astype(np.float32), (0, 0), 3)[0] * .9
    P = rough * 3; a = np.zeros((h + 2 * P, w + 2 * P), np.float32); yy, xx = np.mgrid[0:h + 2 * P, 0:w + 2 * P].astype(np.float32); s = rough * .55; d = np.full_like(a, 1e4)
    if "l" in sides: d = np.minimum(d, xx - (P + n(h + 2 * P) * s)[:, None])
    if "r" in sides: d = np.minimum(d, (w + P + n(h + 2 * P) * s)[:, None] - xx)
    if "t" in sides: d = np.minimum(d, yy - (P + n(w + 2 * P) * s)[None])
    if "b" in sides: d = np.minimum(d, (h + P + n(w + 2 * P) * s)[None] - yy)
    e = (rough * .75 + n(w + 2 * P)[None] * 1.6); return np.clip(d + .5, 0, 1), np.clip((d - e) / 2, 0, 1) * np.clip(d + .5, 0, 1), P


def hand(pts, seed=0, amp=3.0):
    """The same path as a hand would draw it."""
    r = np.random.default_rng(seed); p = np.asarray(pts, np.float32); n = cv2.GaussianBlur(r.normal(0, 1, (len(p), 2)).astype(np.float32), (0, 0), sigmaX=.01, sigmaY=6); return p + n / (n.std() + 1e-6) * amp


# ---------------------------------------------------------------- cuts and camera
def shift_rgb(im, dx, dy):
    if abs(dx) + abs(dy) < 1: return im
    o = im.copy(); M = lambda s: np.float32([[1, 0, dx * s], [0, 1, dy * s]]); o[..., 0] = cv2.warpAffine(im[..., 0], M(1), (W, H), borderMode=cv2.BORDER_REFLECT); o[..., 2] = cv2.warpAffine(im[..., 2], M(-1), (W, H), borderMode=cv2.BORDER_REFLECT); return o


def camera(im, t, sh, kind="whipx", push=.05, pivot=(500, 760)):
    k = sh["k"]; d = sh["t1"] - sh["t0"]; u = clamp((t - sh["t0"]) / d); z = 1 + push * u if k % 2 == 0 else 1 + push * 1.3 - push * .7 * u; dx = dy = kx = ky = rgb = 0.0; n = (t - sh["t0"]) * FPS; r = (sh["t1"] - t) * FPS; sd = 1 if k % 2 else -1
    big_in, big_out = k and sh["t0"] in WHIP, sh["t1"] in WHIP; qi = clamp(1 - (n + .5) / 6) if k else 0; qo = clamp((3.6 - r) / 3.6)
    if kind == "whipx":
        if big_in: dx += sd * 620 * qi ** 2.4; kx = 300 * qi ** 1.9
        elif qi: z += .10 * qi ** 2; ky = 26 * qi ** 2
        if big_out: dx += sd * 460 * qo ** 2.2; kx = max(kx, 240 * qo ** 1.8)
    elif kind == "vert":
        if big_in: dy += 420 * qi ** 2.4; ky = 330 * qi ** 1.8; rgb = 26 * qi
        elif qi: z += .08 * qi ** 2; rgb = 14 * qi ** 2
        if big_out: dy -= 300 * qo ** 2.2; ky = max(ky, 260 * qo ** 1.8); rgb = max(rgb, 22 * qo)
    elif kind == "melt":
        if big_in: kx = ky = 90 * qi ** 1.5; z += .16 * qi ** 2; rgb = 18 * qi
        elif qi: z += .06 * qi ** 2
        if big_out: kx = ky = max(kx, 70 * qo ** 1.7); z += .12 * qo ** 2; rgb = max(rgb, 14 * qo)
    elif kind == "stamp" and qi: z += .13 * clamp(1 - n / 4) ** 2
    z = max(z, 1.0); px, py = pivot; M = np.float32([[z, 0, px - z * px + dx], [0, z, py - z * py + dy]])
    if z != 1 or dx or dy: im = cv2.warpAffine(im, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    if kx > 3 or ky > 3: s = (int(max(1, kx)) | 1, int(max(1, ky)) | 1); im = cv2.blur(cv2.blur(im, s, borderType=cv2.BORDER_REFLECT), (max(1, s[0] // 2) | 1, max(1, s[1] // 2) | 1), borderType=cv2.BORDER_REFLECT)
    return shift_rgb(im, rgb, rgb * .35 if kind != "vert" else rgb) if rgb > 1 else im
