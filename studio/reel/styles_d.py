"""Two opposites. Lamplight: a warm quiet room, tiny lowercase captions, and hand-made paper for the things that count.
Redline: a white studio, heavy italic red type behind the head, pixels, halftone ripples, light streaks, a negative flash."""
from styles_c import *
from styles_b import put2

DIG = {1: [(.18, .34), (.36, .22), (.56, .04), (.55, .35), (.53, .65), (.52, .97)], 2: [(.12, .28), (.22, .10), (.48, .03), (.72, .14), (.70, .36), (.48, .60), (.24, .82), (.10, .95), (.45, .93), (.86, .92)],
       3: [(.14, .14), (.40, .03), (.70, .10), (.70, .30), (.36, .46), (.72, .54), (.82, .74), (.62, .93), (.34, .97), (.10, .84)], 4: [(.62, .04), (.40, .30), (.12, .64), (.46, .64), (.88, .62), (.66, .62), (.66, .34), (.66, .66), (.64, .98)]}


def smooth(p, n=80):
    p = np.asarray(p, np.float32); q = np.vstack([p[0], p, p[-1]]); out = []
    for i in range(1, len(q) - 2):
        for u in np.linspace(0, 1, max(4, n // (len(p) - 1)), endpoint=False): a, b, c, d = q[i - 1:i + 3]; out.append(.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u ** 3))
    return np.array(out + [p[-1]], np.float32)


# ================================================================ LAMPLIGHT
CAPY = proj.P.get("CAPY", 1292)
class Lamplight(Style):
    cam = "stamp"; scenes = ()
    def setup(s):
        s.glow = radial(90, 520, 520, 620)[..., None]; s.vg = np.clip(1.04 - .74 * (((XX - 500) / 820) ** 2 + ((YY - 820) / 1180) ** 2), .16, 1)[..., None]; s.low = np.clip((YY - 1300) / 620, 0, 1)[..., None]
        s.pg = []
        for a, b, q in pages(4, 21):
            q = [(tw, (x if x in ("AI", "I", "Matiks", "Reels", "Shorts") else x.lower()).strip(".,:?!") + ("?" if x[-1] == "?" else "")) for tw, x in q]; f1, f2 = "inter-tight-400", "inter-tight-600"; ks = [(tw, T(x, f2 if is_key(tw, x) else f1, 66, -.045, pad=30)) for tw, x in q]; g = 13; x = 540 - (sum(k.w for _, k in ks) + g * (len(ks) - 1)) / 2; L = []
            for tw, k in ks: L.append((tw, k, x)); x += k.w + g
            s.pg.append((a, b, L))
        # the cards: painted green paper, a number brushed on, a word written under it
        s.cards = []
        for j, (w, at, c) in enumerate([(w, a, c) for (w, a), c in zip(next((x["deck"] for x in s.S if x.get("deck")), []), ((16, 148, 98), (36, 124, 96), (22, 98, 74), (14, 74, 58)))]):
            al, core, P = torn(420, 700, 60 + j, 7); h, ww = al.shape; col = A32(*c) * (1 + .10 * noise(5, 50 + j)[:h, :ww, None] * .5 + .05 * noise(1, 60 + j)[:h, :ww, None]); p = Patch(0, 0, al=al, col=BLACK); p.im = np.clip(col, 0, 255).astype(np.float32); s.cards.append((p, at, j + 1, smooth(DIG[j + 1]) * (250, 420) + (P + 85, P + 62), T(w, "caveat-brush-400", 82, 0, width=390), P))
        # the cutting mat
        g = np.zeros((H, W), np.uint8)
        for v in range(-60, W + 60, 54): cv2.line(g, (v, 0), (v, H), 60 if v % 270 else 150, 1 if v % 270 else 2, cv2.LINE_AA)
        for v in range(-60, H + 60, 54): cv2.line(g, (0, v), (W, v), 60 if v % 270 else 150, 1 if v % 270 else 2, cv2.LINE_AA)
        cv2.ellipse(g, (80, 1500), (760, 760), 0, -80, 5, 90, 2, cv2.LINE_AA); cv2.line(g, (0, 1180), (1080, 330), 70, 2, cv2.LINE_AA); l = np.clip(radial(980, 140, 900, 900) * 1.1 + .35 * radial(300, 1200, 700, 900), 0, 1.2)[..., None]
        s.mat = A32(6, 74, 52) + l * A32(44, 96, 30) + (g.astype(np.float32) / 255 * .42)[..., None] * A32(110, 230, 170) * (.55 + .6 * l) + (noise(1.2, 71) * 2)[..., None]
        s.hd = [T(x, "caveat-brush-400", z) for x, z in ((" ".join(w for _, w in CHECK["lead"]) or "x", 88), (HEAD or "x", 168))]; s.hi = [(a, T(tx, "caveat-brush-400", 92)) for tx, a in CHECK["items"]]
        for sh in s.S:
            for e in sh["T"] + sh["L"]: e["big_"] = T(e["big"].rstrip(","), "inter-tight-400", 330, -.055, width=940)
        s.blk = T(next((x["black"][0] for x in s.S if x.get("black")), "X"), "anton-400", 420, -.01, width=960)
    wipe = staticmethod(lambda k, q: k.a * np.clip((q * (k.w + 40) + k.p - np.arange(k.a.shape[1])[None]) / 14, 0, 1))
    def draw(s, fg, m, bg, t, i, sh):
        k = sh["k"]; st = int(t * 12)
        if in_check(t): im = s.matted(fg, m, bg, t, st)
        elif sh.get("deck") and t >= sh["deck"][0][1] - .06: im = s.deck(t, st, sh)
        elif sh.get("black") and t >= sh["black"][1]: im = np.zeros((H, W, 3), np.float32) + 3; w = s.blk; z = 1.0; w.draw(im, 540 - w.w / 2, 960 + w.top / 2, A32(246, 246, 244), 1)
        else:
            M = np.eye(3, dtype=np.float32) * .80 + np.float32(.02); lo = 1 - .5 * s.low; gk = .62 + .02 * math.sin(t * 9); im = px.rows(lambda r: px.mu(cv2.add(px.mu(px.curve(cv2.transform(px.ov(bg[r], m[r], fg[r]), M), .80), (1.10, .86, .60), s.vg[r]), px.mu(px.c3(s.glow[r][..., 0] * (1 - m[r] * np.float32(.82))), gk, (150, 92, 26))), lo[r])); hero = None
            for e in sh["T"] + sh["L"]:
                if e.get("hero") or e.get("look") in ("dull", "alert") or e["big"] in ("anything", "scrolling", "brain", "muscle") or any(c.isdigit() for c in e["big"]):
                    if e["at"] <= t < e["end"]: hero = e
            if hero: v = clamp((t - hero["at"]) * 7 + .15); im = im * (1 - .56 * v); w = hero["big_"]; n = (t - hero["at"]) * FPS; put(im, w.a if n > 4 else w.blur(1 + 5 * (4 - n) / 4), WHITE, 540 - w.w / 2 - w.p, 1262 + 24 * (1 - out3(n / 7)) - w.b, v)
            else:
                for a, b, ws in s.pg:
                    if a <= t < b:
                        for tw, kk, x in ws:
                            if t >= tw: o = clamp((t - tw) * FPS / 3 + .3); put(im, kk.blur(7), BLACK, x - kk.p, CAPY - kk.b, .55 * o); put(im, kk.a, A32(252, 250, 244), x - kk.p, CAPY - kk.b + 8 * (1 - o), o)
        u = clamp((t - sh["t0"]) / (sh["t1"] - sh["t0"])); z = 1 + .05 * u + (.045 * (1 - clamp((t - sh["t0"]) * FPS / 5)) ** 2 if k else 0); im = cv2.warpAffine(im, np.float32([[z, 0, 500 * (1 - z)], [0, z, 800 * (1 - z)]]), (W, H), borderMode=cv2.BORDER_REFLECT)
        return grain(im, i, 2.6)
    def deck(s, t, st, sh):
        f = clamp(1 - (t - max(sh["deck"][0][1] - .06, sh["t0"])) / .20); im = np.zeros((H, W, 3), np.float32) + A32(204, 202, 206); im += (255 - im) * f; ps = ((300, 520), (770, 580), (310, 1262), (780, 1322)) if len(s.cards) > 3 else ((300, 520), (770, 620), (520, 1310)); now = max([j for j, c in enumerate(s.cards) if t >= c[1] - .06] or [0])
        for j, (p, at, n, path, w, P) in enumerate(s.cards):
            if t < at - .06: continue
            q = out5((t - at + .06) / .34); c = Patch(0, 0, al=p.al, col=BLACK); c.im = p.im.copy(); v = out3((t - at) / .38); N = max(2, int(len(path) * v)); put2(c.im, path[:N], A32(247, 247, 244), 50); put(c.im, s.wipe(w, clamp((t - at - .10) / .30)), A32(250, 250, 246), c.al.shape[1] / 2 - w.w / 2 - w.p, P + 632 - w.b)
            sx = max(.04, q)
            if sx < .98: c.al = cv2.resize(c.al, (max(4, int(c.al.shape[1] * sx)), c.al.shape[0])); c.im = cv2.resize(c.im, (c.al.shape[1], c.al.shape[0]))
            c.turn((4, -5, -4, 5)[j] + (.5, -.4, .2, 0)[(st + j) % 4] + 14 * (1 - q)); x, y = ps[j]
            if j != now: b = clamp((t - s.cards[now][1]) * 5); c.im, c.al = [cv2.GaussianBlur(z, (0, 0), .4 + 3.2 * b) for z in (c.im, c.al)]
            c.shade(14).draw(im, x, y, 1, 1.0 if j != now else 1.05, .42, 12)
        return im
    def matted(s, fg, m, bg, t, st):
        t0 = CHECK["t0"]; im = s.mat.copy(); u = clamp((t - t0) / 5.6); q = out5((t - t0 + .05) / .4); c = np.clip(curve((bg * (1 - m[..., None]) * .85 + fg) * A32(1.08, .98, .84), .4), 0, 255)[440:440 + 640, 180:180 + 640]; w, h = 500, 590; p = Patch(w, h, 6, A32(240, 232, 212)); p.im[30:470, 30:470] = cv2.resize(c, (440, 440), interpolation=cv2.INTER_AREA); p.turn(4 + 8 * (1 - q)).shade(20); p.draw(im, 330, 500 + 500 * (1 - q), 1, 1, .55, 18)
        cr = A32(248, 244, 226); a, b = s.hd
        if t >= CHECK["lead"][0][0]: put(im, s.wipe(a, clamp((t - CHECK["lead"][0][0]) / .8)), cr, 150 - a.p, 960 - a.b)
        if t >= HEAD_T: put(im, s.wipe(b, clamp((t - HEAD_T) / .4)), cr, 640 - b.p, 600 - b.b)
        v = out3((t - HEAD_T + .3) / .3) if t > HEAD_T - .3 else 0
        if v: th = np.linspace(0, 1, 30); A = hand(np.stack([740 - 150 * th, 420 - 90 * np.sin(th * 2.6)], 1), st % 3, 2); poly(im, A[:max(2, int(30 * v))], cr, 7); v > .95 and poly(im, [(626, 340), (590, 372), (636, 396)], cr, 7)
        for j, (at, k) in enumerate(s.hi):
            y = 1110 + j * 130
            if t >= at: put(im, s.wipe(k, clamp((t - at) / .45)), cr, 230 - k.p, y - k.b); tk = smooth([(0, .5), (.35, .95), (1, 0)], 30) * (62, 56) + (138, y - 54); g = out3((t - at - .05) / .25); poly(im, tk[:max(2, int(len(tk) * g))], A32(150, 246, 150), 10) if g > 0 else None
        z = 1 + .04 * u; return cv2.warpAffine(im, np.float32([[z, 0, 540 * (1 - z)], [0, z, 800 * (1 - z)]]), (W, H), borderMode=cv2.BORDER_REFLECT)


# ================================================================ REDLINE
MAR, REDD = A32(104, 0, 6), A32(240, 18, 22)
hgrad = lambda n, a=MAR, b=REDD: (a + (b - a) * np.clip(np.linspace(-.05, 1.05, n), 0, 1)[None, :, None]).astype(np.float32)


class RedWord(Letters):
    """Letter by letter, but the red runs dark to bright across the whole word."""
    def __init__(s, *a, cols=(MAR, REDD), **k): super().__init__(*a, **k); n = s.t.a.shape[1]; s.g = hgrad(n, *cols); s.n = n
    def paint(s, dst, x, y, dt, op=1.0, rim=False):
        if dt < 0: return
        if rim: put(dst, s.t.blur(10), WHITE, x - s.t.p, y - s.t.b, .85 * op * clamp(dt * 5))
        if dt > s.done: s.t.draw(dst, x, y, s.g, op); return
        for i, (k, lx) in enumerate(s.l):
            q = out3((dt - i * s.step) / .17) if dt >= i * s.step else 0
            if q <= 0: continue
            c0 = int(np.clip(lx + s.t.p - k.p, 0, s.n - 2)); c = s.g[:, c0:c0 + k.a.shape[1]]; c = np.pad(c, ((0, 0), (0, k.a.shape[1] - c.shape[1]), (0, 0)), mode="edge"); k.draw(dst, x + lx + 34 * (1 - q), y + 22 * (1 - q), np.repeat(mix(c, A32(246, 150, 150), .7 * (1 - q)), k.a.shape[0], 0), op * q)


class Redline(Style):
    cam = "whipx"; scenes = ()
    def setup(s):
        s.wh = np.clip(A32(238, 236, 242) - (np.clip((YY - 1250) / 900, 0, 1) ** 1.4)[..., None] * 34 + radial(520, 620, 640, 760)[..., None] * 13, 0, 255); s.low = np.clip((YY - 1500) / 420, 0, 1)[..., None]
        n = sum(cv2.resize(cv2.GaussianBlur(np.random.default_rng(80 + j).normal(0, 1, (H // 4, W // 4)).astype(np.float32), (0, 0), g), (W, H)) * g * a for j, (g, a) in enumerate(((52, 1.0), (24, .55), (11, .26), (5, .10)))); n /= n.std(); c = np.clip((n - .1 + .9 * np.clip((YY - 1000) / 900, -0.4, 1)) * 1.1, 0, 1); c = (c * c * (3 - 2 * c))[..., None]; lit = np.clip(.5 + .5 * (n - np.roll(n, 30, 0)) * .9, 0, 1)[..., None]
        s.sky = mix(A32(70, 156, 196) + (YY / H)[..., None] * A32(90, 60, 34), A32(214, 226, 234) + lit * A32(38, 28, 20), c); s.dts = dot_grid(20, 1.0); yy, xx = np.mgrid[0:H, 0:W]; s.dr = np.hypot((xx % 20) - 9.5, (yy % 20) - 9.5).astype(np.float32); s.R = np.hypot(XX - 510, YY - 900)
        for sh in s.S:
            for e in sh["T"]:
                gy = e.get("look") == "dull"; e["w"] = RedWord(e["big"].rstrip(","), "inter-tight-900i", 330 if e["big"] != "AI" else 285, -.055, 950, .045, cols=(A32(70, 70, 76), A32(168, 168, 176)) if gy else (MAR, REDD)); bf = [x for x in e["lead"] if x[0] < e["at"]]; af = [x for x in e["lead"] if x[0] > e["at"]]
                e["rows"] = row(bf, "inter-tight-300i", 64, 540, 0, maxw=880, track=-.04); e["aft"] = row(af, "inter-tight-300i", 74, 0, 0, "l", 600, track=-.04)
            for e in sh["L"]: e["w"] = RedWord(e["big"], "inter-tight-900i", 210, -.055, 860, .04, cols=(A32(222, 10, 16), A32(255, 84, 76))); e["rows"] = row(e["lead"], "inter-tight-600i", 56, 540, 1424, maxw=820, track=-.03)
        s.pp = next((x["pills"] for x in s.S if x.get("pills")), [("a", 0), ("b", 0)]); s.bo = row(next((x["mid"] for x in s.S if x.get("mid")), []), "inter-tight-300i", 64, 540, 0, track=-.04); s.pills = [pill(x, "inter-tight-600i", 48, WHITE, A32(222, 14, 18), h=84).turn(d) for x, d in ((s.pp[0][0], 5), (s.pp[1][0], -5))]; s.lh = row(CHECK["lead"], "inter-tight-300i", 52, 500, 330, maxw=560, track=-.04)
        s.df = RedWord(HEAD.upper() or "X", "inter-tight-900i", 170, -.05, 500, .04); s.it = [(a, T(tx, "inter-tight-600i", 46, -.03)) for tx, a in CHECK["items"]]; w, h = 640, 1180; s.pe = rr(w, h, 74, line=5); s.pa = rr(w, h, 74); s.tile = Patch(130, 130, 32, A32(206, 12, 16)).put(icon("check", 80, 11), WHITE, 25, 25).line(32, A32(255, 190, 190), .8, 4).turn(-10).shade(14); s.tile2 = Patch(116, 116, 30, A32(250, 248, 250)).put(icon("spark", 70), A32(214, 14, 18), 23, 23).line(30, A32(230, 30, 34), .9, 4).turn(9).shade(14)
    def pixels(s, im, t, at, cx, cy, seed):
        """Little red squares that flicker out round a word as it lands."""
        n = int((t - at) * FPS / 2)
        if not 0 <= n < 7: return
        r = np.random.default_rng(seed * 31 + n); S = 38
        for _ in range(3):
            gx, gy = int((cx + r.integers(-460, 460)) // S), int((cy + r.integers(-190, 120)) // S)
            for _ in range(6): x, y = (gx + int(r.integers(0, 4))) * S, (gy + int(r.integers(0, 3))) * S; o = float(r.uniform(.12, .85)) * (1 - n / 7); im[max(0, y):max(0, y + S), max(0, x):max(0, x + S)] = mix(im[max(0, y):max(0, y + S), max(0, x):max(0, x + S)], REDD, o)
    def ripple(s, im, t, at, d=.62):
        q = (t - at) / d
        if 0 <= q < 1: ring = np.exp(-((s.R - 100 - 1250 * out3(q)) / 170) ** 2) * (1 - q); im[:] = mix(im, REDD, (np.clip(9.4 * ring + .6 - s.dr, 0, 1) * (ring > .06) * .8)[..., None])
    def beam(s, im, t, at, d=.42):
        """A streak of red and white light that winds through the frame."""
        q = (t - at) / d
        if not 0 <= q < 1: return
        u = np.linspace(max(0, q * 1.5 - .5), min(1, q * 1.5), 40)
        for ph, c, w in ((0, A32(255, 24, 28), 15), (1.2, WHITE, 7)): p = np.stack([520 + 250 * np.sin(u * 7 + ph) * (1 - .3 * u), 1980 - 2100 * u], 1); poly(im, p, c, w, .95, glow=14)
    def draw(s, fg, m, bg, t, i, sh):
        k = sh["k"]; T_ = sh["T"]; n = (t - sh["t0"]) * FPS; r = (sh["t1"] - t) * FPS; whip = k and sh["t0"] in WHIP; gy = any(e.get("look") == "dull" and t >= e["at"] for e in T_)
        sk = .92 if not gy else .92 - .87 * clamp((t - T_[0]["at"]) * 5); person = lambda r: px.sat(px.curve(px.mu(fg[r].copy(), 1.05), .62), sk)
        if in_check(t): im = s.sky_(px.rows(person), m, t)
        else:
            im = s.wh.copy(); s.ripple(im, t, sh["t0"] if whip else -9)
            sd = cv2.resize(cv2.GaussianBlur(cv2.resize(m, (W // 8, H // 8)), (0, 0), 7), (W, H)); sd = np.vstack([np.zeros((41, W), np.float32), sd[17:H - 24]]); im = px.rows(lambda r: px.mu(im[r].copy(), 1 - .20 * sd[r] * (1 - m[r])))
            for j, e in enumerate(T_):
                if t >= e["end"] or t < min([e["at"]] + [q[0] for q in e["lead"]]): continue
                w = e["w"]; Y = sh["hair"] + .17 * w.top; o = clamp((e["end"] - t) * FPS / 3) if e.get("out") else 1; w.paint(im, 540 - w.w / 2, Y, t - e["at"] + .04, o); s.pixels(im, t, e["at"] - .05, 540, Y - w.top / 2, k * 7 + j)
                if sh.get("pills"):
                    for pl, x, at in ((s.pills[0], 226, s.pp[0][1]), (s.pills[1], 854, s.pp[1][1])): v = pop(t, at); pl.draw(im, x, Y - w.top - 54 + 24 * (1 - v), v, .7 + .3 * v, .3, 8)
                    rs = s.bo
                else: rs = e["rows"]
                for tw, kk, x, yy in rs:
                    if t >= tw: v = out3(((t - tw) * FPS + 1) / 5); put(im, kk.a, A32(74, 10, 16) if not gy else A32(80, 80, 86), x - kk.p, Y - w.top - 34 + yy + 26 * (1 - v) - kk.b, v * o)
            lo = 1 - .34 * s.low; im = px.rows(lambda r: px.ov(im[r], m[r], px.mu(person(r), lo[r])))
            for e in T_:
                w = e["w"]; Y = sh["hair"] + .17 * w.top
                for tw, kk, x, yy in e["aft"]:
                    if tw <= t < e["end"]: v = out3(((t - tw) * FPS + 1) / 5); X = (540 + w.w / 2 - e["aft"][-1][2] - e["aft"][-1][1].w) if e["big"] != "AI" else 540 + w.w / 2 + 24; X = X if e["big"] != "AI" else 90; YY2 = Y + 82 if e["big"] != "AI" else Y - w.top - 40; put(im, kk.a, A32(200, 14, 18), X + x - kk.p, YY2 + yy + 20 * (1 - v) - kk.b, v)
            for e in sh["L"]:
                if t < e["end"]:
                    for tw, kk, x, yy in e["rows"]:
                        if t >= tw: v = out3(((t - tw) * FPS + 1) / 5); put(im, kk.blur(8), BLACK, x - kk.p, yy - kk.b, .6 * v); put(im, kk.a, WHITE, x - kk.p, yy + 18 * (1 - v) - kk.b, v)
                    e["w"].paint(im, 540 - e["w"].w / 2, 1600, t - e["at"] + .04, 1, rim=True); s.pixels(im, t, e["at"], 540, 1540, k + 90)
        if sh["t1"] in WHIP: s.beam(im, t, sh["t1"] - .30)
        im = camera(im, t, sh, "whipx" if not (whip and sh.get("soft")) else "melt", .05)
        if whip and n < 2.5 and sh.get("neg"): im = 255 - cv2.GaussianBlur(im, (0, 0), 7) if n < 1.5 else 255 - im                         # a blink of negative
        return grain(im, i, 1.8)
    def sky_(s, p, m, t):
        t0 = CHECK["t0"]; q = out5((t - t0 + .05) / .5); im = np.concatenate([s.sky, s.sky[:, ::-1]], 1)[:, int((t - t0) * 9):][:, :W].copy(); s.ripple(im, t, t0 + .05, .8); x0, y0 = 190, 175 + 260 * (1 - q); im[:] = mix(im, WHITE, (np.pad(s.pa, ((0, H - 1180), (0, W - 640))) * 0)[..., None]); put(im, s.pa, WHITE, x0, y0, .34 * q); put(im, soft(np.pad(s.pe, 30), 9), REDD, x0 - 30, y0 - 30, .55 * q); put(im, s.pe, A32(236, 40, 46), x0, y0, .95 * q); put(im, rr(130, 34, 17), A32(222, 14, 18), 445, y0 + 34, q); X0 = 510 - 500
        for tw, kk, x, y in s.lh:
            if t >= tw: put(im, kk.a, A32(120, 6, 12), x + X0 - kk.p, y - kk.b, clamp((t - tw) * 9 + .2))
        s.df.paint(im, 510 - s.df.w / 2, 486, t - HEAD_T + .04)
        for j, (at, kk) in enumerate(s.it):
            if t >= at: v = out3(((t - at) * FPS + 1) / 6); y = 580 + j * 72; put(im, disc(17), REDD, 236, y - 34, v); put(im, icon("check", 24, 4), WHITE, 241, y - 29, v); put(im, kk.a, A32(96, 4, 10), 290 + 30 * (1 - v) - kk.p, y - kk.b, v); s.pixels(im, t, at, 510, 560, 40 + j)
        for tl, x, y, at in ((s.tile, 868, 330, 11.2), (s.tile2, 170, 640, 12.6)): v = pop(t, at); tl.draw(im, x, y + 9 * math.sin(t * 2 + x), v, .6 + .4 * v, .35, 12)
        z = .86; M = np.float32([[z, 0, 540 - z * 500], [0, z, 860 - z * 490]]); f2, m2 = cv2.warpAffine(p, M, (W, H)), cv2.warpAffine(m, M, (W, H)); fd = np.clip((np.minimum(XX - 118, 1030 - XX)) / 60, 0, 1) * np.clip((1905 - YY) / 120, 0, 1); f2 *= fd[..., None]; a = (m2 * fd)[..., None]; im = im * (1 - a) + f2
        fog = np.clip((YY - 1560) / 300, 0, 1)[..., None] * np.clip(s.sky.mean(2, keepdims=True) / 235, 0, 1) ** 2; return mix(im, A32(236, 242, 246), fog * .92)
