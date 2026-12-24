"""Base of every style, small pieces they share, and four of them: retro, aurora, layercut, eclipse."""
from kit import *

# the take's own list, said over three shots: every style shows it its own way


def icon(name, s, w=None):
    k = 4; S = s * k; a = np.zeros((S, S), np.uint8); w = int((w or max(2, s * .09)) * k); p = lambda *q: np.array([(x * S, y * S) for x, y in q], np.int32); L = lambda *q: cv2.polylines(a, [p(*q)], False, 255, w, cv2.LINE_AA)
    if name == "check": L((.2, .54), (.42, .75), (.8, .28))
    elif name == "x": L((.25, .25), (.75, .75)); L((.75, .25), (.25, .75))
    elif name == "arrow": L((.15, .5), (.85, .5)); L((.55, .22), (.85, .5), (.55, .78))
    elif name == "up": L((.25, .75), (.75, .25)); L((.38, .25), (.75, .25), (.75, .62))
    elif name == "down": L((.25, .25), (.75, .75)); L((.75, .36), (.75, .75), (.36, .75))
    elif name == "bolt": cv2.fillPoly(a, [p((.56, .1), (.24, .55), (.47, .55), (.42, .9), (.76, .42), (.53, .42))], 255, cv2.LINE_AA)
    elif name == "eye": cv2.ellipse(a, (S // 2, S // 2), (int(S * .38), int(S * .24)), 0, 0, 360, 255, w, cv2.LINE_AA); cv2.circle(a, (S // 2, S // 2), int(S * .1), 255, -1, cv2.LINE_AA)
    elif name == "spark": cv2.fillPoly(a, [p((.5, .08), (.6, .4), (.92, .5), (.6, .6), (.5, .92), (.4, .6), (.08, .5), (.4, .4))], 255, cv2.LINE_AA)
    elif name == "clock": cv2.circle(a, (S // 2, S // 2), int(S * .36), 255, w, cv2.LINE_AA); L((.5, .28), (.5, .52), (.66, .6))
    elif name == "user": cv2.circle(a, (S // 2, int(S * .33)), int(S * .15), 255, w, cv2.LINE_AA); cv2.ellipse(a, (S // 2, int(S * .85)), (int(S * .28), int(S * .27)), 0, 180, 360, 255, w, cv2.LINE_AA)
    return cv2.resize(a, (s, s), interpolation=cv2.INTER_AREA).astype(np.float32) / 255


class Patch:
    """A small finished picture (card, pill, label) with its own shape; drawn by its middle."""
    def __init__(s, w, h, r=0, col=BLACK, al=None, pad=0):
        s.al = np.pad(rr(w, h, r) if al is None else al, pad); h2, w2 = s.al.shape; s.pad = pad; s.im = np.ones((h2, w2, 3), np.float32) * col
    def text(s, tx, font, size, x, y, col, op=1.0, track=0.0, mid=False):
        k = T(tx, font, size, track, pad=20); put(s.im, k.a, col, x + s.pad - (k.w / 2 if mid else 0) - k.p, y + s.pad - k.b, op); return k.w
    def put(s, a, col, x, y, op=1.0): put(s.im, a, col, x + s.pad, y + s.pad, op); return s
    def line(s, r, col, op=1.0, w=2): h, ww = s.al.shape; put(s.im, rr(ww - 2 * s.pad, h - 2 * s.pad, r, line=w), col, s.pad, s.pad, op); return s
    def turn(s, deg):
        h, w = s.al.shape; p = int(max(h, w) * abs(math.sin(math.radians(deg))) / 2 + 6); al, im = np.pad(s.al, p), np.pad(s.im, ((p, p), (p, p), (0, 0)), mode="edge"); h, w = al.shape
        M = cv2.getRotationMatrix2D((w / 2, h / 2), deg, 1); s.al = cv2.warpAffine(al, M, (w, h)); s.im = cv2.warpAffine(im, M, (w, h), borderMode=cv2.BORDER_REPLICATE); return s
    def shade(s, k=18): s.sh = soft(np.pad(s.al, k * 2), k); s.k = k; return s
    def draw(s, dst, cx, cy, op=1.0, sc=1.0, shade=.5, drop=14):
        al, im = s.al, s.im
        if op <= .003: return
        if abs(sc - 1) > .004: sz = (max(1, int(al.shape[1] * sc)), max(1, int(al.shape[0] * sc))); al, im = cv2.resize(al, sz, interpolation=cv2.INTER_AREA), cv2.resize(im, sz, interpolation=cv2.INTER_AREA)
        h, w = al.shape
        if shade and hasattr(s, "sh"): z = s.sh if abs(sc - 1) <= .004 else cv2.resize(s.sh, (int(s.sh.shape[1] * sc), int(s.sh.shape[0] * sc))); put(dst, z, BLACK, cx - z.shape[1] / 2, cy - z.shape[0] / 2 + drop, op * shade)
        put(dst, al, im, cx - w / 2, cy - h / 2, op)


def pill(tx, font, size, ink, col, ic=None, h=None, px=None, icol=None, idisc=None, edge=None, track=0.0, r=None):
    k = T(tx, font, size, track, pad=20); h = h or int(size * 2); px = px or int(size * .85); i = int(size * 1.15) if ic else 0; w = int(k.w + 2 * px + (i + size * .45 if ic else 0)); p = Patch(w, h, h // 2 if r is None else r, col)
    if ic:
        d = int(i * 1.45)
        if idisc is not None: p.put(disc(d / 2), idisc, px * .55, (h - 2 * int(d / 2)) / 2)
        p.put(icon(ic, i), icol if icol is not None else ink, px * .55 + (d - i) / 2 if idisc is not None else px * .8, (h - i) / 2)
    x = px + (i + size * .45 if ic else 0); p.put(k.a, ink, x - k.p, h / 2 + size * .355 - k.b)
    if edge is not None: p.line(h // 2 if r is None else r, edge, .55)
    return p.shade(16)


def pop(t, at, d=.28): return out5((t - at) / d + .12) if t >= at - 1e-3 else 0.0


class Style:
    cam, push, scenes = "whipx", .05, ()
    def __init__(s, sh): s.S = sh; s.setup()
    def at(s, t): return s.S[max(j for j in range(len(s.S)) if s.S[j]["t0"] <= t + 1e-6 or j == 0)]
    def live(s, e, t, fade=3):
        """(frames since it was said, opacity) while an entry is up."""
        n = (t - e["at"]) * FPS
        if n < -.01 or t >= e["end"]: return None
        return n, clamp((n + 1.2) / 3) * (clamp((e["end"] - t) * FPS / fade) if e.get("out") else 1)
    def veil(s, dst, y, half, v):
        """A soft dark patch across the chest, so a print on a shirt never fights the words on it."""
        if v > .01: a, b = max(0, int(y - half * 1.6)), min(H, int(y + half * 1.6)); dst[a:b] *= (1 - v * np.exp(-((np.arange(a, b, dtype=np.float32) - y) / half) ** 4))[:, None, None]
    def leads(s, dst, e, t, col, shade=.5, until=None, dy=0):
        ys = [y for tw, _, _, y in e["rows"]]
        if shade and ys and min(ys) > 1200 and not (until and t >= until) and e["rows"][0][0] <= t < e["end"]:
            low = "ramp" in e and e["w"].size < 200 or e["w"].f.path.find("italic") > 0 and max(ys) < 1490; y0, y1 = min(ys) - 60, (1650 if low else max(ys) + 26); s.veil(dst, (y0 + y1) / 2, (y1 - y0) / 2 + 26, proj.P.get("VEIL", .38) * clamp((t - e["rows"][0][0]) * 6))
        for tw, k, x, y in e["rows"]:
            n = (t - tw) * FPS
            if n < -.01 or (until and t >= until) or t >= e["end"]: continue
            o = clamp((n + 1) / 3); a = k.a if o == 1 else k.blur(5 * (1 - o) + .5)
            if shade: put(dst, k.blur(7), BLACK, x - k.p, y - k.b + 2, o * shade)
            put(dst, a, col, x - k.p, y - k.b + 14 * (1 - o), o)
    def frame(s, fg, m, bg, i):
        t = i / FPS; sh = s.at(t); im = s.draw(fg, m, bg, t, i, sh); return px.u8(im)


# ================================================================ line graphics that live behind a head
def ticks(cx, cy, r, a0, a1, n, l=14, big=0, L=26):
    im = np.zeros((H, W), np.uint8)
    for j in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * j / n); q = L if big and j % big == 0 else l; c, d = math.cos(a), math.sin(a)
        cv2.line(im, (int((cx + r * c) * 16), int((cy + r * d) * 16)), (int((cx + (r + q) * c) * 16), int((cy + (r + q) * d) * 16)), 255 if q == L and big else 150, 3 if q == L and big else 2, cv2.LINE_AA, 4)
    return im.astype(np.float32) / 255


class Radar:
    def __init__(s, cx, cy, r):
        s.c = cx, cy, r; b = np.zeros((H, W), np.uint8)
        for q, v in ((1, 130), (.5, 90)): cv2.circle(b, (int(cx), int(cy)), int(r * q), v, 2, cv2.LINE_AA)
        for j in range(90): a = j / 90 * 6.2832; cv2.circle(b, (int(cx + r * .75 * math.cos(a)), int(cy + r * .75 * math.sin(a))), 2, 110, -1, cv2.LINE_AA)
        s.base = np.maximum(b.astype(np.float32) / 255, ticks(cx, cy, r - 16, 0, 360, 72, 14) * .8); d = np.hypot(XX - cx, YY - cy); s.an = np.arctan2(YY - cy, XX - cx); s.inr = np.clip(r - d, 0, 1) * np.clip(d / r + .15, 0, 1); s.dots = [(.62, 1.1), (.86, 2.6), (.42, 4.0), (.75, 5.3)]
    def draw(s, dst, t, t0, op=1.0, col=WHITE):
        cx, cy, r = s.c; q = out3((t - t0) / .5) * op; th = (t * 2.1) % 6.2832; x0, x1, y0, y1 = max(0, cx - r - 2), min(W, cx + r + 2), max(0, cy - r - 2), min(H, cy + r + 2); box = np.s_[y0:y1, x0:x1]; k = th - s.an[box]; k = np.where(k < 0, k + 6.2832, k); k = np.where(k >= 6.2832, k - 6.2832, k); w = np.clip(1 - k / .75, 0, 1) ** 1.3 * s.inr[box]; put(dst, s.base, col, 0, 0, .42 * q, add=True); put(dst, w, col, x0, y0, .34 * q, add=True)
        for f, a in s.dots:
            g = math.exp(-((th - a) % 6.2832) / 1.4); put(dst, disc(7), col, cx + r * f * math.cos(a) - 7, cy + r * f * math.sin(a) - 7, q * (.25 + .75 * g))


class Gauge:
    def __init__(s, cx, cy, r): s.c = cx, cy, r; s.t = ticks(cx, cy, r + 34, 198, 342, 60, 12, 10, 34)
    def draw(s, dst, t, t0, op=1.0, to=.78, col=WHITE):
        cx, cy, r = s.c; q = out3((t - t0) / .4) * op; v = to * out5((t - t0 - .1) / .7) + .012 * math.sin(t * 5); a = 198 + 144 * v; put(dst, s.t, col, 0, 0, .7 * q, add=True)
        n = max(2, int(50 * v)); im = np.zeros((H // 2, W // 2), np.uint8)
        for j in range(n): b0, b1 = 198 + (a - 198) * j / n, 198 + (a - 198) * (j + 1.3) / n; cv2.ellipse(im, (int(cx / 2), int(cy / 2)), (int(r / 2), int(r / 2)), 0, b0, b1, int(50 + 190 * (j / n) ** 1.2), 13, cv2.LINE_AA)
        put(dst, cv2.resize(im, (W, H)).astype(np.float32) / 255, col, 0, 0, .85 * q, add=True); c, d = math.cos(math.radians(a)), math.sin(math.radians(a)); poly(dst, [(cx, cy), (cx + (r + 30) * c, cy + (r + 30) * d)], col, 5, q, glow=6); put(dst, disc(15), col, cx - 15, cy - 15, q)


class Sphere:
    def __init__(s, cx, cy, r): s.c = cx, cy, r; n = 520; k = np.arange(n) + .5; ph, th = np.arccos(1 - 2 * k / n), math.pi * (1 + 5 ** .5) * k; s.p = np.stack([np.cos(th) * np.sin(ph), np.cos(ph), np.sin(th) * np.sin(ph)], 1)
    def draw(s, dst, t, t0, op=1.0, col=WHITE):
        cx, cy, r = s.c; q = out3((t - t0) / .6); a = t * .7; c, d = math.cos(a), math.sin(a); im = np.zeros((H, W), np.uint8); x = s.p[:, 0] * c + s.p[:, 2] * d; z = -s.p[:, 0] * d + s.p[:, 2] * c; R = r * (.8 + .2 * q)
        for X, Y, Z in zip(x, s.p[:, 1], z): cv2.circle(im, (int((cx + X * R) * 8), int((cy + Y * R) * 8)), int((2.0 + 1.6 * (Z + 1)) * 8), int(70 + 90 * (Z + 1)), -1, cv2.LINE_AA, 3)
        dst += (im.astype(np.float32) / 255 * .8 * q * op)[..., None] * col


def wave(dst, t, t0, y, op=1.0, col=WHITE):
    q = out3((t - t0) / .5); x = np.linspace(-20, W + 20, 90); env = np.exp(-((x - 500) / 330) ** 2) + .25
    for j, (f, sp, w, o) in enumerate(((.011, 5, 6, .95), (.014, -4, 3, .4), (.009, 3, 3, .28))): poly(dst, np.stack([x, y + np.sin(x * f + t * sp + j) * 120 * env * q * (1 - .2 * j)], 1), col, w, op * o * q, glow=7 if j == 0 else 0)


# ================================================================ RETRO
R_ = dict(blue=A32(14, 40, 196), red=A32(208, 22, 16), cream=A32(228, 216, 184), green=A32(8, 96, 38), orange=A32(226, 98, 10), gold=A32(236, 166, 18), pink=A32(216, 34, 86), ink=A32(16, 14, 12))


class Retro(Style):
    """Poster colours, cut-out host, hard-shadow condensed type, everything on a 12-frames-a-second beat."""
    cam = "stamp"; y0, y1 = 285, 1635; scenes = (3, 5, 9, 14, 18, 21, 26, 29)
    LOOKS = [("solid", "blue", "gold"), ("rings", "red", "blue"), ("grid", "green", "cream"), ("burst", "orange", "red"), ("solid", "cream", "red"), ("dots", "pink", "cream"), ("ringsb", "blue", "red"), ("spot", "ink", "gold")]
    SC = [("burst", "orange", "red"), ("checker", "red", "blue"), ("dots", "blue", "gold")]
    def setup(s):
        s.h = s.y1 - s.y0; s.y, s.x = np.mgrid[0:s.h, 0:W].astype(np.float32); s.vig = np.clip(1.16 - 1.05 * (((s.x - 540) / 900) ** 2 + ((s.y - s.h / 2) / 1050) ** 2), .16, 1.05)[..., None]
        s.tex = np.clip(1 + .045 * noise(.7, 9) + .035 * noise(5, 8), .75, 1.2)[s.y0:s.y1][..., None]; s.wear = np.clip(1.62 - .42 * np.maximum(0, noise(1.0, 4) + .15), 0, 1); n = sc = 0
        for sh in s.S:
            for e in sh["T"]:
                big = bool(sh.get("scene")); e["look"] = s.SC[sc % 3] if big else s.LOOKS[n % 8]; sc += big; n += not big; e["w"] = T(e["big"].upper().rstrip("."), "league-gothic-400", 470 if big else 360, .012, width=960); w = e["w"]
                w.a = w.a * s.wear[:w.a.shape[0], :w.a.shape[1]]; hard = w.a > .35; x = np.zeros_like(w.a)
                for d in range(2, 15, 2): x = np.maximum(x, np.roll(np.roll(w.a, d, 0), d, 1))
                w.ex = x; it = e["i"] % 2; e["rows"] = row([(a, b if it else b.upper()) for a, b in e["lead"]], "instrument-serif-400-italic" if it else "league-gothic-400", 78 if it else 76, 540, 0, maxw=900, track=0 if it else .02)
            for e in sh["L"]:
                tx = e["big"]; k = T(tx, "instrument-serif-400-italic", 128, width=800); a, core, P = torn(1240, 168, seed=sh["k"], rough=10, sides="tb"); e["w"] = k; e["strip"] = (a, core, P)
        s.pg = [(a, b, row([(x, y.upper().strip(".,?!:")) for x, y in q], "league-gothic-400", 60, 540, 1578, track=.025)) for a, b, q in pages(4, 22)]
        yy, xx = np.mgrid[-520:s.h, -540:540].astype(np.float32)
    def back(s, look, t, sh):
        kind, c, _ = look; c = R_[c]; cr = R_["cream"]; x, y = s.x - 540, s.y - 560; A = lambda v, k: np.clip((np.abs((v % 1) - .5) - .25) * k + .5, 0, 1)[..., None]
        if kind == "solid": g = 1.0 + .16 * np.exp(-((x / 520) ** 2 + (y / 520) ** 2)); im = c * g[..., None]
        elif kind in ("rings", "ringsb"): r = np.hypot(x, y); im = mix(cr, c, A(r / 132 - t * .55, 132 / 2.2))
        elif kind == "burst": an = np.arctan2(y, x); r = np.hypot(x, y); im = mix(R_["gold"], c, A(an / 6.28318 * 22 + t * .35, np.maximum(4, r * 6.28 / 22 / 2)))
        elif kind == "grid": g = np.maximum(np.clip(1.6 - np.abs((s.x + 20) % 54 - 27), 0, 1), np.clip(1.6 - np.abs(s.y % 54 - 27), 0, 1)); im = c * (1 + .35 * g[..., None])
        elif kind == "dots": r = np.hypot((s.x % 34) - 17, (s.y % 34) - 17); im = mix(c, c * .62, np.clip(8.5 - r, 0, 1)[..., None])
        elif kind == "checker":
            a = .16; u, v = (x * math.cos(a) + y * math.sin(a)) / 128 + t * .25, (y * math.cos(a) - x * math.sin(a)) / 128; q = lambda w: np.clip((np.abs((w % 2) - 1) - .5) * 60 + .5, 0, 1); p, r = q(u), q(v); im = mix(cr, c, (p * (1 - r) + r * (1 - p))[..., None])
        elif kind == "stripes": v = ((y + x * .45) / 104 + t * .5) % 4; im = np.zeros((s.h, W, 3), np.float32); cs = [R_["blue"], R_["cream"], R_["gold"], R_["red"]]; f = v % 1; i0 = v.astype(int) % 4; C = np.stack(cs); e = np.clip((f - .985) / .015, 0, 1)[..., None]; im = C[i0] * (1 - e) + C[(i0 + 1) % 4] * e
        else: b = np.clip(1 - np.abs(x) / (150 + .42 * (s.y)), 0, 1) ** .35; im = A32(12, 12, 9) + b[..., None] * A32(74, 66, 36)
        return im
    def draw(s, fg, m, bg, t, i, sh):
        q12 = math.floor(t * 12 + 1e-3) / 12; T_ = sh["T"]; e = max((x for x in T_ if t >= x["at"] - (.20 if x["i"] else 9)), key=lambda x: x["at"], default=T_[0]); big = bool(sh.get("scene")); key = (repr(e["look"]), q12, sh["k"])
        if s.__dict__.get("_bk") != key: s._bk, s._bi = key, s.back(e["look"], q12, sh)
        im = s._bi; w = e["w"]
        hair = s.y0 + (560 if len(set(y for *_, y in e["rows"])) > 1 else 510); by = s.y0 + (640 if big else 0) or hair + .05 * w.size; by = by if big else hair + .06 * w.size; n = (q12 - e["at"]) * 12; col = R_[e["look"][2]]; full = np.zeros((H, W, 3), np.float32) + A32(17, 16, 14); full[s.y0:s.y1] = im
        up = t >= e["at"] and t < e["end"]
        def word():
            if not up: return
            k = 1.10 if n < 1 else .97 if n < 2 else 1.0; a, x = w.a, w.ex
            if k != 1: h, ww = a.shape; M = cv2.getRotationMatrix2D((ww / 2, w.b - w.top / 2), 2.5 if n < 1 else 0, k); a, x = cv2.warpAffine(a, M, (ww, h)), cv2.warpAffine(x, M, (ww, h))
            put(full, x, R_["ink"], 540 - w.w / 2 - w.p, by - w.b, .95); put(full, a, col, 540 - w.w / 2 - w.p, by - w.b)
        word()
        if not big:
            sc = 1.0; M = np.float32([[sc, 0, 540 - sc * sh["cx"]], [0, sc, hair - sc * sh["hair"]]]); f2, m2 = cv2.warpAffine(fg, M, (W, H), flags=cv2.INTER_LINEAR), cv2.warpAffine(m, M, (W, H)); f2[-1] = 0
            z = cv2.warpAffine(soft(cv2.resize(m2, (W // 4, H // 4)), 7), np.float32([[4, 0, 26], [0, 4, 20]]), (W, H)); full = px.rows(lambda r: px.ov(px.mu(full[r].copy(), 1 - .55 * z[r] * (1 - m2[r])), m2[r], px.mu(px.sat(px.curve(px.mu(f2[r].copy(), 1.02), .85), 1.28), (1.04, .99, .90))))
        top = by - w.top - 34; dark = R_["ink"] if e["look"][0] in ("burst", "stripes", "checker", "rings", "ringsb") or e["look"][1] == "cream" else R_["cream"]
        for tw, k, x, y in e["rows"]:
            if t < tw or t >= e["end"]: continue
            o = R_["cream"] if dark is R_["ink"] else R_["ink"]; X, Y = x - k.p, top + y - k.b - 8
            if dark is R_["ink"]: put(full, cv2.dilate(k.a, np.ones((9, 9))), o, X, Y, .92)
            else: put(full, k.a, o, X + 5, Y + 5, .85)
            put(full, k.a, dark, X, Y)
        for L in sh["L"]:
            if L["at"] <= t < L["end"]:
                a, core, P = L["strip"]; k = L["w"]; j = (q12 - L["at"]) * 12; dx = (1 - clamp((j + 1) / 3)) * 900; yy = 1462; ang = -2.2
                pa = Patch(0, 0, al=a, col=A32(250, 246, 234)); put(pa.im, core, R_["cream"] * .97, 0, 0); put(pa.im, k.a, R_["ink"], a.shape[1] / 2 - k.w / 2 - k.p, a.shape[0] / 2 + 38 - k.b); pa.turn(-ang).shade(10).draw(full, 540 + dx, yy, 1, 1, .6, 10)
        if not any(L["at"] - .05 <= t < L["end"] for L in sh["L"]):
            for a, b, ws in s.pg:
                if a <= t < b:
                    for tw, k, x, y in ws:
                        if t >= tw: put(full, k.blur(6), BLACK, x - k.p, y - k.b, .9); put(full, k.a, BLACK, x - k.p + 3, y - k.b + 3, .9); put(full, k.a, R_["cream"], x - k.p, y - k.b)
        w_ = full[s.y0:s.y1]; s.vt = s.__dict__.get("vt") if s.__dict__.get("vt") is not None else s.vig * s.tex; w_[:] = px.rows(lambda r: px.mu(w_[r].copy(), s.vt[r]), w_.shape[0]); full[:s.y0] = A32(17, 16, 14); full[s.y1:] = A32(17, 16, 14)
        full[s.y0:s.y1] = camera_crop(w_, t, sh) if sh["k"] else w_; return grain(full, int(q12 * 12), 5)


def camera_crop(w, t, sh):
    n = (t - sh["t0"]) * FPS
    if n >= 4: return w
    z = 1 + .11 * (1 - n / 4) ** 2; h, ww = w.shape[:2]; return cv2.warpAffine(w, np.float32([[z, 0, ww / 2 * (1 - z)], [0, z, h / 2 * (1 - z)]]), (ww, h), borderMode=cv2.BORDER_REFLECT)


# ================================================================ AURORA
CREAMY = ((0, (255, 252, 240)), (.55, (247, 238, 214)), (1, (206, 190, 150))); GOLD = ((0, (255, 236, 176)), (.45, (240, 190, 88)), (.62, (190, 128, 34)), (1, (250, 208, 116)))


class Aurora(Style):
    """The room falls away into black above the head; cream condensed type with instruments ticking behind it."""
    cam = "melt"; scenes = (3, 9, 14, 18, 21, 26, 29)
    def setup(s):
        s.fade = np.clip((YY - 430) / 380, 0, 1); s.fade = (s.fade * s.fade * (3 - 2 * s.fade))[..., None]; s.dots = dot_grid(20, 1.7); s.dfade = (s.dots * np.clip(1 - np.hypot((XX - 500) / 620, (YY - 420) / 430), 0, 1))[..., None]; s.low = np.clip((YY - 1300) / 620, 0, 1)[..., None]
        s.g = [Radar(500, 520, 500), Gauge(500, 560, 330), Sphere(500, 520, 470)]
        s.amb = (radial(210, 420, 520, 420)[..., None] * A32(112, 84, 26) * .75 + radial(900, 1500, 480, 460)[..., None] * A32(150, 78, 20) * .8 + A32(20, 16, 13)); s.rng = np.random.default_rng(5); s.conf = s.rng.uniform(0, 1, (70, 6))
        for sh in s.S:
            big = bool(sh.get("scene"))
            for e in sh["T"]: e["w"] = T(e["big"].upper().rstrip(",."), "bebas-neue-400", 430 if not big else 330, .0, width=900 if big else 830); e["ramp"] = e["w"].ramp(*CREAMY); e["rows"] = row([(a, b.upper()) for a, b in e["lead"]], "inter-tight-600", 50, 540, 640 if big else 1520, maxw=860, up=big)
            for e in sh["L"]: e["w"] = T(e["big"], "instrument-serif-400-italic", 168, -.01, width=820); e["rows"] = row([(a, b.upper()) for a, b in e["lead"]], "inter-tight-600", 50, 540, 1470)
        s.panel(); s.strike = Patch(0, 0, al=rr(8, 8, 1)); s.chip = pill(next((x["strike"][0] for x in s.S if x.get("strike")), "x"), "inter-tight-600", 54, WHITE, A32(20, 18, 15), "spark", icol=A32(250, 208, 110), edge=A32(150, 120, 60))
    def panel(s):
        w, h = 940, 1500; p = Patch(w, h, 44, A32(34, 36, 40)); g = np.linspace(1.15, .8, h, dtype=np.float32)[:, None, None]; p.im *= g; p.line(44, A32(150, 152, 158), .5); p.put(rr(w - 60, 92, 46), A32(48, 50, 55), 30, 30)
        p.put(disc(24), WHITE, 52, 52); p.put(icon("spark", 30), A32(30, 30, 30), 61, 61); p.text(CHECK.get("title", "Notes"), "inter-tight-600", 34, 118, 88, WHITE)
        [p.put(disc(7), A32(170, 172, 178), w - 130 + 28 * j, 70) for j in range(3)]; s.pan = p
        s.ptxt = [(CHECK["lead"][0][0], " ".join(w for _, w in CHECK["lead"]), "instrument-serif-400-italic", 88, 290, WHITE)] if CHECK["lead"] else []; s.pt = [(a, T(tx, f, z, pad=30), y, c) for a, tx, f, z, y, c in s.ptxt]; s.pbig = T(HEAD.upper() or "X", "bebas-neue-400", 330, width=780); s.pramp = s.pbig.ramp(*GOLD)
        s.items = [(at, T(tx, "inter-tight-600", 56, -.01, pad=30)) for tx, at in CHECK["items"]]
    def person(s, fg, m, dst):
        lo = 1 - .55 * s.low; return px.rows(lambda r: px.ov(dst[r], m[r], px.mu(px.sat(px.curve(px.mu(fg[r].copy(), .92), .7), .82), (1.03, 1.0, .94), lo[r])))
    def room(s, bg):
        if not hasattr(s, "rk"): s.rk, s.rb = (1 - .55 * s.low) * s.fade, 9 * (1 - s.fade) + s.dfade * 34
        return px.rows(lambda r: cv2.add(px.mu(px.sat(px.curve(px.mu(bg[r].copy(), .52), .5), .30), (1.05, 1, .9), s.rk[r]), px.c3(s.rb[r])))
    def draw(s, fg, m, bg, t, i, sh):
        if in_check(t): im = s.check(fg, m, bg, t, sh)
        elif sh.get("scene"): im = s.scene(t, sh)
        else:
            im = s.room(bg); e = sh["T"]; g = s.g[sh["k"] % 3]; lo = min([99] + [min([x["at"]] + [q[0] for q in x["lead"]]) for x in sh["L"]]); g.draw(im, t, sh["t0"] if sh["k"] else -1, .8)
            for x in e:
                l = s.live(x, t)
                if l: n, o = l; w = x["w"]; im_ = w.rise(out5((n + 1) / 9)) if n < 9 else w.a; Y = sh["hair"] + .16 * w.top + 30 ; put(im, w.blur(16), BLACK, 540 - w.w / 2 - w.p, Y - w.b + 10, .5 * o); w.draw(im, 540 - w.w / 2, Y, x["ramp"], (o if n > 3 else 1) * (1 if t < 90 else 1), a=im_)
            im = s.person(fg, m, im)
            for x in e: s.leads(im, x, t, WHITE, .7, until=lo)
            for x in sh["L"]:
                s.leads(im, x, t, WHITE, .7); l = s.live(x, t)
                if l: n, o = l; w = x["w"]; put(im, w.blur(12), BLACK, 540 - w.w / 2 - w.p, 1600 - w.b + 4, .7 * o); w.draw(im, 540 - w.w / 2, 1600 + 20 * (1 - o), A32(250, 240, 212), o)
        im = camera(im, t, sh, "melt", .045); return grain(im, i, 3)
    def scene(s, t, sh):
        im = s.amb * (1 + .1 * math.sin(t * 1.5)) + s.dots[..., None] * 15
        for x in sh["T"]:
            s.leads(im, x, t, WHITE, 0); l = s.live(x, t)
            if l: n, o = l; w = x["w"]; w.draw(im, 540 - w.w / 2, 640 + 60 + w.top, x["ramp"], o if x.get("out") else 1, a=w.rise(out5((n + 1) / 11)))
        if sh.get("strike"):
            q = pop(t, sh["strike"][1]); sx = 540 - s.chip.al.shape[1] / 2; s.chip.draw(im, 540, 1230 + 40 * (1 - q), q); z = out3((t - sh["strike"][2]) / .5)
            if z > 0: x1 = sx + 40 + (s.chip.al.shape[1] - 80) * z; poly(im, [(sx + 40, 1236), (x1, 1224)], A32(255, 214, 120), 6, 1, glow=6); put(im, soft(np.pad(disc(16), 40), 14), A32(255, 190, 80), x1 - 56, 1168, .9, add=True); put(im, disc(14), A32(255, 226, 150), x1 - 14, 1210)
        return im
    def check(s, fg, m, bg, t, sh):
        t0 = CHECK["t0"]; p = s.pan.im.copy(); h, w = p.shape[:2]
        for a, k, y, c in s.pt:
            if t >= a: put(p, k.rise(out5((t - a) / .4)), c, w / 2 - k.w / 2 - k.p, y - k.b)
        if t >= HEAD_T: k = s.pbig; put(p, k.rise(out5((t - HEAD_T) / .35 + .1)), s.pramp, w / 2 - k.w / 2 - k.p, 590 - k.b)
        put(p, rr(w - 100, 660, 34), A32(46, 48, 53), 50, 662, out3((t - HEAD_T - .06) / .3)); done = 0
        for j, (a, k) in enumerate(s.items):
            y = 760 + j * 152; v = out5((t - a) / .3 + .1) if t >= a else 0; nx = s.items[j + 1][0] if j < len(s.items) - 1 else 99
            if j < len(s.items) - 1 and t >= a: g = out3((t - a) / max(.3, nx - a)); cv2.rectangle(p, (128, y + 30), (132, y + 30 + int(92 * g)), (235, 210, 150), -1)
            put(p, disc(30), A32(74, 76, 82), 100, y - 30, clamp((t - HEAD_T - .06) / .3)); put(p, disc(30), A32(248, 214, 128), 100, y - 30, v); put(p, icon("check", 38), A32(40, 28, 6), 111, y - 19, v); put(p, k.a, mix(A32(120, 122, 128), WHITE, v), 180 - k.p, y + 19 - k.b, v)
        q = out5((t - t0) / .8); u = clamp((t - t0) / 5.6); im = s.amb * 1.0; W2 = 960 * (.95 + .04 * u); lean = .20 * (1 - out3((t - t0) / 5)) + .03; cy = 930 + 700 * (1 - q); hh = h * .93 * (.95 + .04 * u); top = W2 * (1 - lean); pts = np.float32([[540 - top / 2, cy - hh / 2 + 30], [540 + top / 2, cy - hh / 2 + 30], [540 + W2 / 2, cy + hh / 2], [540 - W2 / 2, cy + hh / 2]])
        M = cv2.getPerspectiveTransform(np.float32([[0, 0], [w, 0], [w, h], [0, h]]), pts); a = cv2.warpPerspective(s.pan.al, M, (W, H)); im *= (1 - .6 * soft(cv2.resize(a, (W // 4, H // 4)), 12).repeat(4, 0).repeat(4, 1))[..., None]; over(im, cv2.warpPerspective(p, M, (W, H)), a)
        c = np.zeros((300, 300, 3), np.float32); cr = (bg * (1 - m[..., None]) * .5 + fg)[430:1130, 150:850]; c[:] = cv2.resize(cr, (300, 300), interpolation=cv2.INTER_AREA); al = rr(300, 300, 150); o = out5((t - t0 - .25) / .4); put(im, rr(320, 320, 160), A32(248, 214, 128), 380, 1450 + 40 * (1 - o), o * .9); put(im, al, c, 390, 1460 + 40 * (1 - o), o); return im


def dot_grid(step, r):
    c = np.zeros((step, step), np.float32); y, x = np.mgrid[0:step, 0:step]; c = np.clip(r + .5 - np.hypot(x - step / 2 + .5, y - step / 2 + .5), 0, 1).astype(np.float32); return np.tile(c, (H // step + 1, W // step + 1))[:H, :W]


# ================================================================ LAYERCUT
SILVER = ((0, (250, 252, 255)), (.42, (176, 184, 192)), (.52, (240, 244, 248)), (1, (150, 158, 168))); CYAN = A32(110, 216, 255)


class Layercut(Style):
    """The room stays; silver ribbed-glass type passes behind the head, thin white instruments around it, dark slatted cards."""
    cam = "whipx"; scenes = (3, 9, 14, 18, 21, 26, 29)
    def setup(s):
        p = 40; u = (np.arange(W) % p) / p; rib = (.30 + .70 * np.sin(np.pi * u) ** 1.4).astype(np.float32); s.rib = rib[None, :, None]; u2 = (np.arange(W) % 60) / 60; r2 = (.55 + .45 * np.sin(np.pi * u2) ** 1.2).astype(np.float32)[None, :, None]
        d = (XX - (W - YY * W / H)); right = np.clip(d + .5, 0, 1)[..., None]; L = A32(30, 33, 36) * s.rib * (.35 + .8 * np.exp(-((YY - 500) / 800) ** 2))[..., None]; Rr = A32(78, 86, 90) * r2 * (.42 + .75 * radial(930, 1350, 420, 640))[..., None]; s.wall = L * (1 - right) + Rr * right + (np.clip(1.6 - np.abs(d) * .6, 0, 1) * 120)[..., None]
        s.low = np.clip((YY - 1250) / 670, 0, 1)[..., None]; s.g = [None, Radar(500, 640, 470), Gauge(500, 760, 380), Sphere(500, 640, 430)]; s.dots = dot_grid(18, 1.6) * np.exp(-(((np.abs(XX - 500) - 330) / 130) ** 2 + ((YY - 620) / 260) ** 2)) * .55
        for sh in s.S:
            big = bool(sh.get("scene"))
            for e in sh["T"]:
                w = e["w"] = T(e["big"].upper().rstrip(",."), "bebas-neue-400", 400 if not big else 300, .0, width=930); g = w.ramp(*SILVER); n = w.a.shape[1]; e["ramp"] = np.clip(g * (.74 + .40 * np.sin(np.pi * ((np.arange(n) % 26) / 26)) ** 1.0).astype(np.float32)[None, :, None], 0, 255) if not big else np.repeat(g, n, 1)
                e["rows"] = row([(a, b.upper()) for a, b in e["lead"]], "inter-tight-600", 50, 540, 560 if big else 1500, maxw=860, up=big)
            for e in sh["L"]: e["w"] = T(e["big"], "instrument-serif-400-italic", 176, -.01, width=820); e["ramp"] = e["w"].ramp((0, (255, 255, 255)), (1, (168, 178, 190))); e["rows"] = row([(a, b.upper()) for a, b in e["lead"]], "inter-tight-600", 50, 540, 1470)
        c = lambda tx, ic: pill(tx, "inter-tight-600", 44, WHITE, A32(14, 17, 19), ic, h=92, r=26, icol=A32(210, 220, 228), edge=A32(90, 104, 112)); cc = next((x["chips"] for x in s.S if x.get("chips")), [("a", 0), ("b", 0)]); s.ch = [c(cc[0][0], "bolt"), c(cc[1][0], "user")]; s.ch[0].turn(4).shade(16); s.ch[1].turn(-6).shade(16)
        w, h = 900, 226; s.bar = Patch(w, h, 34, A32(14, 17, 19)); s.bar.im *= .55 + .75 * (np.sin(np.pi * ((np.arange(w) % 26) / 26)) ** 1.5)[None, :, None]; s.bar.line(34, A32(120, 134, 142), .6); s.bar.shade(20)
        s.nod = [(at, [T(z, "inter-tight-600", 33, pad=16) for z in tx]) for (tx, at) in zip(CHECK.get("tags", []), [a for _, a in CHECK["items"]])]
    def draw(s, fg, m, bg, t, i, sh):
        k = sh["k"]; lo = min([99] + [min([x["at"]] + [q[0] for q in x["lead"]]) for x in sh["L"]])
        if sh.get("scene"): im = s.scene(t, sh)
        else:
            if not hasattr(s, "vl"): s.vl = np.clip(1.08 - .55 * (((XX - 500) / 820) ** 2 + ((YY - 850) / 1250) ** 2), .3, 1)[..., None] * (1 - .72 * s.low)
            im = px.rows(lambda r: cv2.add(px.mu(px.curve(px.mu(bg[r].copy(), (1.10, .92, .74)), .55), .80, s.vl[r]), px.c3(s.dots[r] * np.float32(90)))); g = 2 if in_check(t) else (0 if k == 0 else 1 + k % 3)
            t0 = CHECK["t0"] if in_check(t) else sh["t0"]
            if g == 0: wave(im, t, -1, 560, .95)
            elif g == 2: s.g[2].draw(im, t, t0, .9, to=(.08 + .72 / max(1, len(s.nod)) * sum(t >= a for a, _ in s.nod)) if in_check(t) else .8)
            else: s.g[g].draw(im, t, t0, .8)
            for x in sh["T"]:
                l = s.live(x, t)
                if l and not (in_check(t) and k > 4 and False): n, o = l; w = x["w"]; Y = sh["hair"] + .38 * w.top + 20; put(im, w.blur(14), BLACK, 540 - w.w / 2 - w.p, Y - w.b + 10, .45 * o); w.draw(im, 540 - w.w / 2, Y, x["ramp"], .94 if x.get("out") is None or o == 1 else o, a=w.rise(out5((n + 1) / 9)) if n < 9 else None)
            im = px.rows(lambda r: px.ov(im[r], m[r], px.mu(px.curve(px.mu(fg[r].copy(), (1.04, 1.0, .96)), .72), s.vl[r])))
            if in_check(t): s.nodes(im, t)
            for x in sh["T"]: s.leads(im, x, t, WHITE, .75, until=lo, dy=0) if not in_check(t) else (proj.P.get("QUIET") or s.small(im, x, t))
            if not in_check(t):
                for x in sh["L"]:
                    s.leads(im, x, t, WHITE, .75); l = s.live(x, t)
                    if l: n, o = l; w = x["w"]; put(im, w.blur(12), BLACK, 540 - w.w / 2 - w.p, 1604 - w.b + 4, .7 * o); w.draw(im, 540 - w.w / 2, 1604 + 20 * (1 - o), x["ramp"], o)
        im = camera(im, t, sh, "whipx", .05); n = (t - sh["t0"]) * FPS; r = (sh["t1"] - t) * FPS
        if sh["k"] and sh["t0"] in WHIP and n < 6: im = shift_rgb(im, 26 * (1 - n / 6), 0)
        elif sh["t1"] in WHIP and r < 4: im = shift_rgb(im, -22 * (1 - r / 4), 0)
        return grain(im, i, 2.6)
    def small(s, im, x, t):
        for tw, k, X, y in x["rows"]:
            o = clamp((t - tw) * FPS / 3 + .3) if t >= tw else 0; Y = y - 250
            if o: put(im, k.blur(8), BLACK, X - k.p, Y - k.b, .8 * o); put(im, k.a, WHITE, X - k.p, Y - k.b, o)
    def nodes(s, im, t):
        q = out5((t - CHECK["items"][0][1] + .45) / .4)
        if q <= 0: return
        cy = 1510 + 60 * (1 - q); s.bar.draw(im, 540, cy, .93 * q); NN = len(s.nod); xs = [190 + 700 * j / (NN - 1) for j in range(NN)]; tt = [a for a, _ in s.nod]; prog = 0
        for j in range(NN - 1): prog += out3((t - tt[j + 1] + .25) / .4) if t > tt[j + 1] - .25 else 0
        poly(im, [(xs[0], cy - 36), (xs[-1], cy - 36)], A32(90, 100, 106), 3, q)
        if prog > 0: poly(im, [(xs[0], cy - 36), (xs[0] + prog * 700 / (NN - 1), cy - 36)], WHITE, 6, q, glow=6)
        for j, ((a, l), x) in enumerate(zip(s.nod, xs)):
            v = pop(t, a); put(im, disc(33), A32(30, 35, 38), x - 33, cy - 69, q); put(im, rr(66, 66, 33, line=2), mix(A32(100, 112, 120), WHITE, v), x - 33, cy - 69, q)
            if v: put(im, soft(np.pad(disc(33), 50), 16), WHITE, x - 83, cy - 119, .4 * v * math.exp(-(t - a) * 3), add=True); put(im, disc(33), WHITE, x - 33, cy - 69, v); put(im, icon("check", 40), A32(16, 19, 21), x - 20, cy - 56, v)
            for r, z in enumerate(l): put(im, z.a, mix(A32(118, 128, 136), WHITE, v), x - z.w / 2 - z.p, cy + 36 + r * 38 - z.b, q)
    def scene(s, t, sh):
        im = s.wall * (1 + .10 * math.sin(t * 2)); 
        for x in sh["T"]:
            s.leads(im, x, t, WHITE, 0); l = s.live(x, t)
            if l: n, o = l; w = x["w"]; w.draw(im, 540 - w.w / 2, 560 + 60 + w.top, x["ramp"], o if x.get("out") else 1, a=w.rise(out5((n + 1) / 11)))
        if sh.get("chips"):
            for p, x, y, at in ((s.ch[0], 390, 1130, sh["chips"][0][1]), (s.ch[1], 690, 1290, sh["chips"][1][1])): q = pop(t, at); p.draw(im, x, y + 40 * (1 - q), q)
            z = out3((t - sh["chips"][1][1] + .3) / .5); w = s.ch[0].al.shape[1] * .8
            if z > 0: x1 = 390 - w / 2 + w * z; poly(im, [(390 - w / 2, 1142), (x1, 1142 - 24 * z)], CYAN, 5, 1, glow=6); put(im, soft(np.pad(disc(15), 45), 16), CYAN, x1 - 60, 1142 - 24 * z - 60, 1, add=True); put(im, disc(13), A32(214, 246, 255), x1 - 13, 1142 - 24 * z - 13)
        return im


# ================================================================ ECLIPSE
BLUE = A32(34, 80, 255)


class Eclipse(Style):
    """One colour. The word runs past behind the head as an endless blue band; captions sit on dark glass, key words in blue."""
    def setup(s):
        s.low = np.clip((YY - 1250) / 670, 0, 1)[..., None]; s.vg = np.clip(1.10 - .6 * (((XX - 500) / 800) ** 2 + ((YY - 850) / 1200) ** 2), .3, 1)[..., None]
        for sh in s.S:
            for e in sh["T"]:
                w = T(e["big"].upper().rstrip(",."), "space-grotesk-700", 330, -.02, width=800); g = int(w.size * .42); L = int(w.w + g); n = math.ceil((W + 400) / L) + 2; h = w.a.shape[0]; a = np.zeros((h, L * n + 200), np.float32)
                for j in range(n): x = j * L; a[:, x:x + w.a.shape[1]] = np.maximum(a[:, x:x + w.a.shape[1]], w.a[:, :a.shape[1] - x])
                e.update(w=w, L=L, band=a, g1=soft(a, 12), g2=soft(a, 40))
                bf, af = [b for a, b in e["lead"] if a < e["at"]][-1:], [b for a, b in e["lead"] if a > e["at"]][:1]; tg = " ".join(bf + [e["big"]] + (af if e["big"] != "AI" else [])); e["tag"] = pill(tg.rstrip(".,"), "space-grotesk-500", 34, WHITE, A32(9, 13, 24), ("eye", "bolt", "spark")[sh["k"] % 3], h=76, idisc=BLUE)
        s.pg = []
        for a, b, q in pages(3, 18):
            ws = [(tw, T(x.strip(".") if x[-1] == "." else x, "instrument-serif-400-italic" if is_key(tw, x) else "space-grotesk-600", 86 if is_key(tw, x) else 64, -.01 if not is_key(tw, x) else 0, pad=30), is_key(tw, x)) for tw, x in q]; s.pg.append((a, b, ws))
    def draw(s, fg, m, bg, t, i, sh):
        s.vl = s.__dict__.get("vl") if s.__dict__.get("vl") is not None else s.vg * (1 - .75 * s.low); im = px.rows(lambda r: px.mu(px.curve(px.c3(px.mean(bg[r]) * np.float32(.62) + 18), .45), (.94, .95, 1.06), s.vl[r])); lit = 0
        for e in sh["T"]:
            v = s.live(e, t, 4)
            if not v: continue
            n, o = v; o *= .45 if round(n) in (3, 5) else 1; w = e["w"]; Y = sh["hair"] + .10 * w.top; x = 540 - w.w / 2 - e["L"] + 380 * (1 - out5((n + 1) / 12)) - 46 * (t - e["at"]); lit = max(lit, o); X, YY_ = x - w.p, Y - w.b
            put(im, e["g2"], BLUE, X, YY_, .75 * o, add=True); put(im, e["g1"], BLUE, X, YY_, .55 * o, add=True); put(im, e["band"], mix(BLUE, WHITE, .5 * math.exp(-n / 3)), X, YY_, .97 * o)
        edge = px.rim(m, 10) * np.clip((1000 - YY[:, :1]) / 400, 0, 1); im = px.rows(lambda r: cv2.add(px.ov(im[r], m[r], px.mu(px.sat(px.curve(px.mu(fg[r].copy(), .90), .95), .92), (1.02, .97, 1.02), s.vl[r])), px.mu(px.c3(edge[r]), .55 * lit, BLUE)))
        for a0, b0, ws in s.pg:
            if a0 <= t < b0: s.cap(im, [w for w in ws if t >= w[0]], t)
        for e in sh["T"]:
            if e["at"] <= t < e["end"]: q = pop(t, e["at"] + .10); g = e["tag"]; g.draw(im, 70 + g.al.shape[1] / 2 - 60 * (1 - q), 262, q)
        return grain(camera(im, t, sh, "vert", .045), i, 2.6)
    def cap(s, im, ws, t):
        gap = 20; wd = [k.w + (36 if key else 0) for _, k, key in ws]; x = 540 - (sum(wd) + gap * (len(ws) - 1)) / 2; W_ = int(sum(wd) + gap * (len(ws) - 1) + 64); y = 1420; box = rr(W_, 124, 26); put(im, box, A32(8, 12, 22), 540 - W_ / 2, y - 62, .80)
        for (tw, k, key), w in zip(ws, wd):
            o = clamp((t - tw) * FPS / 3 + .34)
            if key: h = 100; b = rr(int(w), h, 16); put(im, soft(np.pad(b, 40), 15), BLUE, x - 40, y - h / 2 - 40, .75 * o, add=True); put(im, b, BLUE, x, y - h / 2, o)
            put(im, k.a if o == 1 else k.blur(4 * (1 - o) + .4), WHITE, x + (18 if key else 0) - k.p, y + (25 if key else 22) - k.b, o); x += w + gap
