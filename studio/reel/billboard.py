"""Billboard style: a big glowing word behind the head, small lead-in words above it, an outlined word on the chest,
whip-blur cuts, a dark graded background. Everything lands on the take's own words and cuts (plan.py)."""
import math
import cv2, numpy as np
import px
from PIL import Image, ImageDraw, ImageFont
import proj
from proj import SHOTS, CUTS, END, WHIP

W, H, FPS = 1080, 1920, 30
DY = 0
LIME = np.array((210, 243, 92), np.float32); WHITE = np.array((255, 255, 252), np.float32)
RED = np.array((255, 84, 58), np.float32); GREY = np.array((150, 150, 144), np.float32)
F = proj.font
clamp = lambda v, a=0.0, b=1.0: max(a, min(b, v))
out3 = lambda x: 1 - (1 - clamp(x)) ** 3
out5 = lambda x: 1 - (1 - clamp(x)) ** 5
fr = lambda t: int(round(t * FPS))


# ---------------------------------------------------------------- type
def glyphs(text, font, track=0.0, stroke=0, pad=70):
    """A line of type as an alpha picture, letter by letter with its own tracking. Returns (alpha, x0, baseline, letters)."""
    x, spots = 0.0, []
    for i, ch in enumerate(text):
        k = font.getlength(text[: i + 1]) - font.getlength(text[:i]) if i else font.getlength(ch)
        spots.append((ch, x)); x += k + track
    asc = int(font.size * 0.80); desc = int(font.size * 0.27)
    im = Image.new("L", (int(x - track) + 2 * pad, asc + desc + 2 * pad), 0); d = ImageDraw.Draw(im)
    for ch, px in spots:
        d.text((pad + px, pad + asc), ch, font=font, fill=255, anchor="ls", stroke_width=stroke)
    return np.asarray(im, np.float32) / 255, pad, pad + asc, [(c, pad + p) for c, p in spots]


def outline(text, font, track, w):
    fat, p, b, _ = glyphs(text, font, track, stroke=w)
    thin, *_ = glyphs(text, font, track)
    return np.clip(fat - thin, 0, 1), thin, p, b


def fit(text, name, most, width, track):
    s = most
    while s > 60:
        f = F(name, s); w = f.getlength(text) + track * s * (len(text) - 1)
        if w <= width: break
        s -= 4
    return F(name, s), s


def put(dst, a, col, x, y, op=1.0, add=False):
    """Alpha picture a (h x w) in a colour onto dst (H x W x 3, 0-255 float), at x, y."""
    h, w = a.shape; x, y = int(round(x)), int(round(y))
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0 or op <= 0.003: return
    m = (a[y0 - y:y1 - y, x0 - x:x1 - x] * op)[..., None]; r = dst[y0:y1, x0:x1]
    if add: r += m * col
    else: r *= 1 - m; r += m * col


def soft(a, s): return cv2.GaussianBlur(a, (0, 0), s)
def streak(a, k): return a if k < 2 else cv2.blur(a, (int(k) | 1, 1))


class Big:
    """One big word (top) or chest word (low), made once, drawn at any time."""
    def __init__(s, e, zone, hair):
        s.e, s.zone = e, zone; t = e["big"]; look = e.get("look", ""); s.look = look
        if look == "quote": t = "\u201c" + t + "\u201d"
        s.text = t
        if zone == "top":
            s.font, s.size = fit(t, "inter-tight-700", 296, 890, -0.036); tr = -0.036 * s.size
            s.a, p, b, s.letters = glyphs(t, s.font, tr)
            s.base = hair + 0.33 * 0.53 * s.size
            if any(c in "gjpqy" for c in t): s.base -= 0.03 * s.size
            s.col = RED if look == "alert" else GREY if look == "dull" else LIME
        else:
            s.font, s.size = fit(t, "inter-tight-700", 176, 800, -0.035); tr = -0.035 * s.size
            if look == "solid": s.a, p, b, s.letters = glyphs(t, s.font, tr); s.inner = None
            else: s.a, s.inner, p, b = outline(t, s.font, tr, 4 if s.size > 110 else 3)
            s.base = 1606; s.col = LIME
        s.w = s.a.shape[1] - 2 * p; s.x = (W - s.w) / 2 - p; s.y = s.base - b; s.p, s.b = p, b
        s.gl1, s.gl2 = soft(s.a, 9), soft(s.a, 34)
        s.cap = s.base - 0.735 * s.size
        s.small = F("inter-tight-400", 54 if zone == "top" else 50)
        s.rows = s.lead(e.get("lead") or [])
        s.side = -1 if (int(e["at"] * 10) % 2) else 1

    def lead(s, words):
        """Small words: one or two rows centred over the big word, each with the time it comes in."""
        if not words: return []
        gap = s.small.getlength(" "); rows, row, w = [], [], 0
        for t, x in words:
            k = s.small.getlength(x)
            if row and w + gap + k > 800: rows.append((row, w)); row, w = [], 0
            w += (gap if row else 0) + k; row.append((t, x, k))
        rows.append((row, w)); out = []
        if len(rows) == 2:                                          # two rows of nearly the same width, never one word alone
            al = rows[0][0] + rows[1][0]; wd = lambda q: sum(k for *_, k in q) + gap * (len(q) - 1)
            j = min(range(1, len(al)), key=lambda j: max(wd(al[:j]), wd(al[j:]))); rows = [(al[:j], wd(al[:j])), (al[j:], wd(al[j:]))]
        for i, (row, w) in enumerate(rows):
            x = (W - w) / 2; y = s.cap - 22 - (len(rows) - 1 - i) * 62
            if s.zone == "low": y = s.base - (0.75 if any(c in "bdfhklti" or c.isupper() for c in s.text) else 0.56) * s.size - 24 - (len(rows) - 1 - i) * 58
            for t, tx, k in row:
                a, p, b, _ = glyphs(tx, s.small, 0, pad=26); out.append((t, a, x - p, y - b)); x += k + gap
        return out

    def state(s, t):
        """(opacity, x move, streak length, extra glow) of the big word at t, or None."""
        n = (t - s.e["at"]) * FPS; o = s.e.get("out")
        if n < -0.01: return None
        q = out5((n + 1) / 6); dx = (1 - q) * 760 * s.side; k = 240 * (1 - q) ** 0.8 if n < 5 else 0
        op = clamp((n + 1.5) / 3); hot = math.exp(-n / 5.5)
        if s.zone == "top" and s.look not in ("dull",) and round(n) in (8, 9, 12): op *= 0.40       # a neon flicker as it settles
        if o is not None and t > o - 0.05:
            m = (t - (o - 0.05)) * FPS
            if m > 4: return None
            dx -= s.side * 150 * m * m / 2; k = max(k, 70 * m); op *= clamp(1 - m / 4)
        return op, dx, k, hot

    def back(s, dst, t):
        st = s.state(t)
        if not st: return 0.0
        op, dx, k, hot = st; y = s.y; col = s.col; a, g1, g2 = s.a, s.gl1, s.gl2
        if s.look == "dull": y += 26 * out3((t - s.e["at"] - 0.22) * 2.2)
        if s.look == "break" and t > s.e["brk"]: a = s.broken(t); g1, g2 = soft(a, 9), soft(a, 34)
        if k > 2: a, g1, g2 = streak(a, k), streak(g1, k), streak(g2, k)
        neon = 0.25 if s.look == "dull" else 1.0
        put(dst, g2, col, s.x + dx, y, op * neon * (0.26 + 0.62 * hot), add=True)
        put(dst, g1, col, s.x + dx, y, op * neon * (0.20 + 0.75 * hot), add=True)
        put(dst, a, col + (WHITE - col) * 0.55 * hot * neon, s.x + dx, y, op)
        if s.look == "strike":
            q = out3((t - s.e["at"] - 0.16) / 0.16)
            if q > 0:
                x0 = int(s.x + s.p - 14); yy = int(s.base - 0.27 * s.size); cv2.rectangle(dst, (x0, yy - 8), (int(x0 + (s.w + 28) * q), yy + 8), RED.tolist(), -1, cv2.LINE_AA)
        return op

    def broken(s, t):
        """"breaking a problem down": the word comes apart, letter by letter."""
        q = out3((t - s.e["brk"]) / 0.26); h, w = s.a.shape; r = np.zeros_like(s.a); rng = np.random.default_rng(4); n = len(s.letters)
        for i, (ch, x) in enumerate(s.letters):
            nx = s.letters[i + 1][1] if i + 1 < n else w - s.p + 10
            c = np.zeros_like(s.a); a0, a1 = int(max(0, x - 6)), int(min(w, nx + 2)); c[:, a0:a1] = s.a[:, a0:a1]
            M = cv2.getRotationMatrix2D(((a0 + a1) / 2, s.b - 60), float(rng.uniform(-16, 16)) * q, 1); M[0, 2] += (i - (n - 1) / 2) * 15 * q; M[1, 2] += float(rng.uniform(-34, 26)) * q
            r = np.maximum(r, cv2.warpAffine(c, M, (w, h)))
        return r

    def words(s, dst, t):
        o = s.e.get("out")
        for tw, a, x, y in s.rows:
            n = (t - tw) * FPS
            if n < -0.01: continue
            op = clamp((n + 1) / 3)
            if o is not None and t > o - 0.03: op *= clamp(1 - (t - o + 0.03) * FPS / 3)
            if op <= 0: continue
            b = streak(a, 26 * (1 - op)); put(dst, soft(a, 7), np.zeros(3, np.float32), x, y + 2, op * 0.55); put(dst, b, WHITE, x, y, op)

    def front(s, dst, t):
        st = s.state(t)
        if not st: return
        op, dx, k, hot = st; a, g1, g2 = s.a, s.gl1, s.gl2
        put(dst, soft(s.inner if s.inner is not None else s.a, 16), np.zeros(3, np.float32), s.x, s.y, op * 0.45)
        if k > 2: a, g1, g2 = streak(a, k), streak(g1, k), streak(g2, k)
        if s.inner is not None: put(dst, streak(s.inner, k), LIME, s.x + dx, s.y, op * (0.10 + 0.5 * hot))
        put(dst, g1, LIME, s.x + dx, s.y, op * (0.22 + 0.6 * hot), add=True)
        put(dst, a, LIME + (WHITE - LIME) * 0.5 * hot, s.x + dx, s.y, op)


# ---------------------------------------------------------------- things behind the head
def rr(w, h, r, fill=255, line=0):
    im = Image.new("L", (w * 2, h * 2), 0); ImageDraw.Draw(im).rounded_rectangle((line, line, w * 2 - 1 - line, h * 2 - 1 - line), r * 2, fill=None if line else fill, outline=fill if line else None, width=line * 2)
    return np.asarray(im.resize((w, h), Image.LANCZOS), np.float32) / 255


def feed_strip():
    """Endless scrolling: three columns of made-up vertical videos."""
    rng = np.random.default_rng(7); cw, ch, g = 300, 520, 28; n = 9; hh = n * (ch + g); im = np.zeros((hh, W, 3), np.float32); al = np.zeros((hh, W), np.float32); m = rr(cw, ch, 26)
    pal = [(214, 92, 74), (90, 120, 214), (210, 243, 92), (226, 168, 70), (150, 92, 190), (74, 176, 160), (230, 230, 224)]
    for c in range(3):
        for i in range(n):
            x, y = 60 + c * (cw + 30), (i * (ch + g) + (c % 2) * 270) % (hh - ch)
            p = np.array(pal[int(rng.integers(len(pal)))], np.float32); v = np.linspace(1, .32, ch, dtype=np.float32)[:, None, None]; im[y:y + ch, x:x + cw] = p * v; al[y:y + ch, x:x + cw] = np.maximum(al[y:y + ch, x:x + cw], m)
            tri = np.array([[x + 128, y + 226], [x + 128, y + 296], [x + 188, y + 261]]); cv2.fillConvexPoly(im, tri, (255, 255, 255), cv2.LINE_AA)
            for j in range(3): cv2.circle(im, (x + cw - 34, y + ch - 210 + j * 62), 17, (255, 255, 255), -1, cv2.LINE_AA)
            cv2.rectangle(im, (x + 24, y + ch - 62), (x + 170, y + ch - 48), (255, 255, 255), -1)
    return im, al


def tiles():
    out = []
    for i, (c, x, y, s, r, lit) in enumerate([("7", 60, 640, 150, -9, 0), ("\u00d7", 26, 850, 120, 8, 1), ("3", 92, 1030, 138, -5, 0), ("=", 836, 640, 122, 10, 0), ("?", 890, 806, 160, -8, 1), ("9", 846, 1012, 116, 6, 0)]):
        S = s + 80; f = F("inter-tight-700", int(s * 0.62)); im = Image.new("L", (S, S), 0); d = ImageDraw.Draw(im); d.text((S / 2, S / 2), c, font=f, fill=255, anchor="mm")
        box = np.zeros((S, S), np.float32); box[40:40 + s, 40:40 + s] = rr(s, s, 26); ed = np.zeros((S, S), np.float32); ed[40:40 + s, 40:40 + s] = rr(s, s, 26, line=3); t = np.asarray(im, np.float32) / 255
        M = cv2.getRotationMatrix2D((S / 2, S / 2), r, 1); q = lambda a: cv2.warpAffine(a, M, (S, S), flags=cv2.INTER_CUBIC).clip(0, 1); out.append((q(box), q(ed), q(t), x - 40, y - 40, lit, i))
    return out


def comment_ui(dst, t, t0):
    """The call to action: a comment box, "brain" typed in as it's said, then sent."""
    n = (t - t0) * FPS; q = out5(n / 9); y = 1440 + (1 - q) * 160; w, h = 860, 132; x = (W - w) // 2; sent = t > 68.55
    m = rr(w, h, 66); put(dst, soft(np.pad(m, 40), 18), np.zeros(3, np.float32), x - 40, y - 26, 0.6 * q); put(dst, m, np.array((24, 25, 22), np.float32), x, y, 0.94 * q); put(dst, rr(w, h, 66, line=2), LIME * .55, x, y, 0.8 * q)
    put(dst, rr(76, 76, 38), LIME * 0.9, x + 28, y + 28, q); put(dst, rr(28, 28, 14), np.array((24, 25, 22), np.float32), x + 52, y + 40, q); put(dst, rr(46, 22, 11), np.array((24, 25, 22), np.float32), x + 43, y + 72, q)
    typed = "brain"[: int(clamp((t - 67.46) / 0.42) * 5.01)]; f = F("inter-tight-500", 56)
    if typed or t > 67.4:
        a, p, b, _ = glyphs(typed or " ", f, 0, pad=20); put(dst, a, WHITE, x + 132 - p, y + 86 - b, q)
        if not sent and int(t * 3.4) % 2 == 0: cx = int(x + 138 + f.getlength(typed)); cv2.rectangle(dst, (cx, int(y + 40)), (cx + 4, int(y + 94)), LIME.tolist(), -1)
    if not typed:
        a, p, b, _ = glyphs("Add a comment\u2026", f, 0, pad=20); put(dst, a, GREY, x + 132 - p, y + 86 - b, q * (1 if t < 67.4 else 0))
    f2 = F("inter-tight-400", 50); line = [(67.92, "and"), (67.98, "I'll"), (68.17, "send"), (68.33, "you"), (68.40, "the"), (68.48, "link")]; gp = f2.getlength(" "); lx = (W - sum(f2.getlength(a) for _, a in line) - gp * 5) / 2
    for tw, tx in line:
        o = clamp(((t - tw) * FPS + 1) / 3)
        if o > 0: a, p, b, _ = glyphs(tx, f2, 0, pad=26); put(dst, soft(a, 7), np.zeros(3, np.float32), lx - p, 1636 - b, o * .6); put(dst, a, WHITE, lx - p, 1634 - b, o)
        lx += f2.getlength(tx) + gp
    pr = clamp(1 - abs(t - 68.55) / 0.12); s = int(88 * (1 - 0.14 * pr)); bx, by = x + w - 110 + (88 - s) // 2, y + 22 + (88 - s) / 2; put(dst, rr(s, s, s // 2), LIME, bx, by, q)
    c = np.array([[-15, 13], [0, -17], [15, 13], [0, 6]]) + (bx + s / 2, by + s / 2); cv2.fillPoly(dst, [c.astype(int)], (20, 22, 12), cv2.LINE_AA)
    if sent:
        k = (t - 68.55) * FPS; r = 44 + 11 * k; o = clamp(1 - k / 12)
        if o > 0: cv2.circle(dst, (int(bx + s / 2), int(by + s / 2)), int(r), (LIME * o + 20).tolist(), max(1, int(7 * o)), cv2.LINE_AA)


# ---------------------------------------------------------------- the picture
class Reel:
    def __init__(s):
        s.edges = [0.0] + CUTS + [END]; s.shots = []
        for i, sh in enumerate(SHOTS):
            t0, t1 = s.edges[i], s.edges[i + 1]; hair = float(proj.HAIR)
            s.shots.append(dict(sh, t0=t0, t1=t1, hair=hair, T=[Big(e, "top", hair) for e in sh.get("top", [])], L=[Big(e, "low", hair) for e in sh.get("low", [])]))
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); s.vig = np.clip(1.10 - 0.62 * (((xx - 520) / 900) ** 2 + ((yy - 900) / 1250) ** 2), .25, 1)[..., None]
        s.halo = np.exp(-(((xx - 500) / 430) ** 2 + ((yy - 560) / 330) ** 2))[..., None]; s.low = np.clip((yy - 1180) / 620, 0, 1)[..., None]
        s.dots = np.zeros((H, W), np.float32)
        for y in range(700, 1120, 17):
            for x in range(10, 1070, 17): cv2.circle(s.dots, (x, y), 2, 1.0, -1, cv2.LINE_AA)
        s.dots *= np.exp(-((np.minimum(abs(xx - 150), abs(xx - 830)) / 95) ** 2 + ((yy - 910) / 120) ** 2)); s.xx, s.yy = xx, yy
        s.feed = feed_strip(); s.tile = tiles(); s.rng = np.random.default_rng(1); s.grain = [s.rng.normal(0, 1, (H // 2, W // 2)).astype(np.float32) for _ in range(6)]

    def grade_fg(s, f, m):
        if not hasattr(s, "gm"): s.gm = 255 * (0.42 + 0.58 * s.vig) * (1 - 0.34 * s.low)
        M = (np.eye(3) * 1.10 + (1 - 1.10) / 3).astype(np.float32) * np.float32([1.02, 1.0, 0.95])[:, None]
        def part(r): x = cv2.multiply(px.curve(px.mu(f[r].copy(), .93)), (1 / 255,) * 4); y = cv2.multiply(x, cv2.subtract((1.06,) * 4, cv2.multiply(x, (.06,) * 4))); return px.mu(cv2.transform(cv2.min(y, (1.0,) * 4), M), s.gm[r])
        return px.rows(part)

    def frame(s, fg, m, bg, i):
        t = i / FPS; k = max(j for j in range(len(s.shots)) if s.shots[j]["t0"] <= t + 1e-6 or j == 0); sh = s.shots[k]
        M = ((np.eye(3) * .25 + .25) * 1.25 / 255).astype(np.float32); M = np.hstack([M, np.full((3, 1), -.18 * 1.25, np.float32)])
        c = px.rows(lambda r: px.mu(cv2.pow(cv2.min(cv2.max(cv2.transform(bg[r], M), (0.0,) * 4), (1.0,) * 4), 1.35), 74, (1.0, 1.02, 0.86), s.vig[r]))
        lit = max([(b.state(t) or (0,))[0] * (1 + 1.4 * (b.state(t) or (0, 0, 0, 0))[3]) for b in sh["T"]] or [0]); gc = RED if any(b.look == "alert" for b in sh["T"]) else LIME
        wave = (0.20 + 0.12 * np.sin(s.xx[:1] / 60 + t * 5)); c = px.rows(lambda r: cv2.add(c[r], px.mu(px.c3(s.halo[r][..., 0] * np.float32(.075 * lit) + s.dots[r] * wave), gc)))
        if sh.get("feed"): s.draw_feed(c, t, sh["feed"])
        if sh.get("tiles") or (k and s.shots[k - 1].get("tiles") and t < s.shots[k - 1]["tiles"][1]): s.draw_tiles(c, t, (sh.get("tiles") or s.shots[k - 1]["tiles"]))
        for b in sh["T"]: b.back(c, t)
        p = s.grade_fg(fg, m); wrap = px.rim(m, 9); out = px.rows(lambda r: cv2.add(px.ov(c[r], m[r], p[r]), px.mu(px.c3(wrap[r] * s.halo[r][..., 0]), .55 * lit, gc)))
        for b in sh["T"]: b.words(out, t)
        for b in sh["L"]:                                                         # a quiet patch on the chest, so a print on the shirt never fights the word
            t1 = min([b.e["at"]] + [w[0] for w in b.rows]); o = b.e.get("out") or sh["t1"]
            if t1 <= t < o: v = min(1, (t - t1) * 7) * .74; out *= (1 - v * np.exp(-((s.yy[:, :1] - b.base + .32 * b.size + (22 if b.rows else 0)) / (.62 * b.size + (52 if b.rows else 16))) ** 4))[..., None]
            b.front(out, t); b.words(out, t)
        if sh.get("comment") and t >= sh["comment"][0]: comment_ui(out, t, sh["comment"][0])
        out = s.camera(out, t, k, sh); g = cv2.resize(s.grain[i % 6], (W, H)); return px.u8(px.rows(lambda r: cv2.add(out[r], px.c3(g[r] * np.float32(2.6)))))

    def draw_feed(s, c, t, span):
        im, al = s.feed; q = out3((t - span[0]) / 0.35); v = 900 + 1500 * clamp((t - span[0]) / 1.3); y = int(((t - span[0]) * v)) % (im.shape[0] - H - 40)
        a = cv2.blur(al[y:y + H], (1, 1 + 2 * int(v / 130))); p = cv2.blur(im[y:y + H], (1, 1 + 2 * int(v / 130))); dim = 0.50 * q * (1 - 0.45 * clamp((t - 27.95) / 0.2)); m = (a * dim)[..., None]; c *= 1 - m; c += p * m

    def draw_tiles(s, c, t, span):
        for box, ed, tx, x, y, lit, i in s.tile:
            q = out5((t - span[0] - 0.06 * i) / 0.32) * clamp((span[1] - t) / 0.12)
            if q <= 0: continue
            yy = y + (1 - q) * 120 + 12 * math.sin(t * 2.1 + i * 1.3); on = lit or (int(t * 2.5) + i) % 5 == 0; col = LIME if on else WHITE * .8
            put(c, box, np.array((30, 32, 26), np.float32), x, yy, 0.86 * q); put(c, soft(ed, 7), col, x, yy, (0.6 if on else 0.1) * q, add=True); put(c, ed, col, x, yy, (0.95 if on else 0.35) * q); put(c, tx, col, x, yy, (1.0 if on else 0.62) * q)

    def camera(s, img, t, k, sh):
        d = sh["t1"] - sh["t0"]; u = clamp((t - sh["t0"]) / d); z = (1.0 + 0.055 * u) if k % 2 == 0 else (1.075 - 0.035 * u); dx = dy = 0.0; kx = ky = 0
        cutin, cutout = sh["t0"], sh["t1"]; n = (t - cutin) * FPS; r = (cutout - t) * FPS; sd = 1 if k % 2 else -1
        if k and cutin in WHIP and n < 6: q = clamp(1 - (n + .5) / 6) ** 2.4; dx += sd * 620 * q; kx = max(kx, 300 * q ** .8)
        elif k and n < 6: q = clamp(1 - (n + .3) / 6) ** 2; z += 0.10 * q; ky = max(ky, 26 * q)
        if cutout in WHIP and r <= 3.6: q = ((3.6 - r) / 3.6) ** 2.2; dx += sd * 460 * q; kx = max(kx, 240 * q ** .8)
        for b in sh["L"]:                                                         # the eye is sent down to the chest: a quick vertical nudge
            t1 = min([b.e["at"]] + [w[0] for w in b.rows]); n2 = (t - t1) * FPS
            if 0 <= n2 < 5 and b is sh["L"][0]: q = (1 - n2 / 5) ** 2; dy -= 46 * q; ky = max(ky, 60 * q)
        z = max(z, 1.0); px, py = 500, 760; M = np.array([[z, 0, px - z * px + dx], [0, z, py - z * py + dy]], np.float32)
        out = cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        if kx > 3: out = cv2.blur(cv2.blur(out, (int(kx) | 1, 1), borderType=cv2.BORDER_REFLECT), (int(kx / 2) | 1, 1), borderType=cv2.BORDER_REFLECT)
        if ky > 3: out = cv2.blur(out, (1, int(ky) | 1), borderType=cv2.BORDER_REFLECT)
        return out
