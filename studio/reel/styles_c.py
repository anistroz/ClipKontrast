"""Cobalt: morning haze behind the host, a wide cobalt word that arrives letter by letter with a thin yellow edge,
and scenes that rest the eye: a note being typed, a blueprint with a yellow ball, one dark beat. Cuts bloom to white."""
from styles_a import *
COB, YEL, INKK = A32(20, 84, 212), A32(246, 200, 40), A32(16, 18, 22)


class Letters:
    """A word whose letters come one at a time: from a pale, slightly low ghost to full colour."""
    def __init__(s, text, font, size, track=0.0, width=None, step=.05):
        s.t = T(text, font, size, track, width=width); s.step = step; s.l = []
        for ch, x in s.t.letters:
            if ch != " ": k = T(ch, font, s.t.size, 0, pad=30); s.l.append((k, x - s.t.p))
        s.w = s.t.w; s.top = s.t.top; s.done = step * len(s.l) + .4
    def draw(s, dst, x, y, dt, col=COB, ghost=A32(150, 172, 206), edge=YEL, op=1.0, off=5):
        if dt < 0: return
        if dt > s.done:
            if edge is not None: s.t.draw(dst, x + off, y + off, edge, op)
            s.t.draw(dst, x, y, col, op); return
        for z in ((0, 1) if edge is not None else (1,)):                                       # every edge first, so no letter's edge lies on its neighbour
            for i, (k, lx) in enumerate(s.l):
                q = out3((dt - i * s.step) / .16) if dt >= i * s.step else 0
                if q <= 0: continue
                c = mix(ghost, col, clamp((dt - i * s.step - .05) / .22)); yy = y + 26 * (1 - q) * (1 if i % 2 else -.6)
                if z == 0: k.draw(dst, x + lx + off, yy + off, edge, op * q)
                else: k.draw(dst, x + lx, yy, c, op * q)


class Cobalt(Style):
    cam = "bloom"; scenes = (3, 9, 14, 18, 21, 26, 29)
    def setup(s):
        s.haze = np.clip(.62 + .55 * radial(140, 150, 760, 900) - .10 * (YY / H), 0, 1)[..., None]; s.low = np.clip((YY - 1420) / 500, 0, 1)[..., None]
        s.vg = np.clip(1.06 - .34 * (((XX - 540) / 900) ** 2 + ((YY - 900) / 1300) ** 2), .55, 1)[..., None]
        for sh in s.S:
            for e in sh["T"]:
                e["w"] = Letters(e["big"], "syne-800", 300, -.045, 960); e["rows"] = row(e["lead"], "inter-tight-400", 62, 540, 0, maxw=880, track=-.045)
            for e in sh["L"]: e["w"] = Letters(e["big"], "syne-800", 170, -.045, 840); e["rows"] = row(e["lead"], "inter-tight-400", 58, 540, 1452, maxw=820, track=-.045)
        # the blueprint: cobalt paper with fibre
        s.blue = np.clip(A32(18, 76, 206) * (.90 + .16 * radial(540, 900, 900, 1200))[..., None] + (noise(1.0, 31) * 5 + noise(14, 32) * 4)[..., None], 0, 255)
        # the note: a window on warm, out-of-focus wood
        s.wood = np.clip(A32(150, 112, 62) + (noise(90, 41) * 26)[..., None] * A32(1, .85, .6) + radial(120, 200, 500, 700)[..., None] * A32(60, 44, 20), 0, 255); w, h = 980, 1500; p = Patch(w, h, 30, A32(246, 245, 243)); p.im *= np.linspace(1.0, .93, h, dtype=np.float32)[:, None, None]
        p.put(np.pad(np.ones((3, w), np.float32), 0), A32(222, 220, 216), 0, 96)
        for j, c in enumerate(((255, 95, 87), (254, 188, 46), (40, 200, 64))): p.put(disc(15), A32(*c), 38 + j * 46, 34)
        p.text("New Note", "inter-tight-700", 36, 190, 62, A32(60, 58, 56)); s.note = p.shade(34); s.nl = row(CHECK["lead"], "inter-tight-400", 62, 60, 210, "l", 880, track=-.04, up=False)
        s.nd = Letters(HEAD or "x", "syne-800", 250, -.045, 860); s.nt = [(a, Letters(tx, "inter-tight-500", 66, -.035, step=.022)) for tx, a in CHECK["items"]]; s.pic = rr(860, 560, 8)
        s.yo, s.ai = T("you", "special-elite-400", 64), T("AI", "special-elite-400", 64); s.c1 = [Letters("only as well as", "special-elite-400", 62, .02, step=.03), Letters("you tell it to", "special-elite-400", 62, .02, step=.03)]
    def bloom(s, im, t, sh):
        n = (t - sh["t0"]) * FPS; r = (sh["t1"] - t) * FPS; k = 0.0
        if sh["k"] and sh["t0"] in WHIP and n < 6: k = (1 - n / 6) ** 1.3
        elif sh["t1"] in WHIP and r < 3.5: k = ((3.5 - r) / 3.5) ** 1.3 * .8
        if k <= .02: return im
        q = cv2.resize(im, (W // 4, H // 4), interpolation=cv2.INTER_AREA); q = cv2.resize(cv2.GaussianBlur(q, (0, 0), 1 + 9 * k), (W, H)); im = mix(im, q, min(1, k * 2.2)); return im + (255 - im) * np.clip(.44 * k + .42 * k * (im.mean(2, keepdims=True) / 255), 0, .96)
    def leadrow(s, im, e, t, y, col):
        for tw, k, x, yy in e["rows"]:
            if tw <= t < e["end"]: o = clamp((t - tw) * FPS / 4 + .2); put(im, k.a, col, x - k.p, y + yy - k.b, o)
    def draw(s, fg, m, bg, t, i, sh):
        k = sh["k"]
        if in_check(t): im = s.typed(fg, m, bg, t)
        elif sh.get("prop") == "blueprint": im = s.plan(t, sh)
        elif sh.get("scene"): im = s.words(t, sh)
        else:
            dark = any(e.get("look") in ("dull", "alert") for e in sh["T"]); l = (cv2.resize(cv2.GaussianBlur(cv2.resize(px.mean(bg), (W // 2, H // 2), interpolation=cv2.INTER_AREA), (0, 0), 2.5), (W, H)) / 255)[..., None]
            if dark: im = (l ** 1.6 * 120) * A32(.42, .86, .74) * s.vg ** 2; ink, col, gh, ed = WHITE, A32(250, 250, 246), A32(120, 140, 136), None
            else: im = px.rows(lambda r: px.mu(cv2.add(px.mu(px.c3(np.clip(.50 * s.haze[r] + .55 * l[r], 0, 1)), (105, 56, 36)), (150, 196, 196, 0)), .94 + .06 * s.vg[r])); ink, col, gh, ed = INKK, COB, A32(150, 172, 206), YEL
            for e in sh["T"]:
                if t >= e["end"]: continue
                w = e["w"]; Y = sh["hair"] + .20 * w.top; o = clamp((e["end"] - t) * FPS / 3) if e.get("out") else 1; w.draw(im, 540 - w.w / 2, Y, t - e["at"] + .04, col, gh, ed, o); s.leadrow(im, e, t, Y - w.top - 34, ink)
            lo = 1 - (.30 if not dark else .6) * s.low; im = px.rows(lambda r: px.ov(im[r], m[r], px.mu(px.sat(px.curve(px.mu(fg[r].copy(), 1.04), .55), 1.22), *(((1.02, 1, .97), lo[r]) if not dark else ((.40, .50, .48), lo[r], s.vg[r])))))
            for e in sh["L"]:
                if t >= min([e["at"]] + [q[0] for q in e["lead"]]) and t < e["end"]:
                    v = clamp((t - min([e["at"]] + [q[0] for q in e["lead"]])) * 6); im *= (1 - .42 * v * np.exp(-((YY - 1520) / 170) ** 2) * m)[..., None]; s.leadrow(im, e, t, 0, WHITE)
                    e["w"].draw(im, 540 - e["w"].w / 2, 1590, t - e["at"] + .04, WHITE, A32(150, 160, 176), COB, 1, 5)
        z = 1 + .035 * clamp((t - (CHECK["t0"] if in_check(t) else sh["t0"])) / 5); im = cv2.warpAffine(im, np.float32([[z, 0, 500 * (1 - z)], [0, z, 760 * (1 - z)]]), (W, H), borderMode=cv2.BORDER_REFLECT)
        if in_check(t) or sh.get("scene"): im = shift_rgb(im, 2.4, 0)
        return grain(s.bloom(im, t, sh), int(t * 12), 5)
    def typed(s, fg, m, bg, t):
        """The list is typed into a note, the take pasted under it like a photo."""
        t0 = CHECK["t0"]; im = s.wood.copy(); p = Patch(0, 0, al=s.note.al, col=BLACK); p.im = s.note.im.copy(); p.sh, p.k = s.note.sh, s.note.k; cx, cy = 60, 210
        for tw, k, x, y in s.nl:
            if t >= tw: put(p.im, k.a, INKK, x - k.p, y - k.b, clamp((t - tw) * 8 + .2)); cx, cy = x + k.w + 10, y
        if t >= HEAD_T: s.nd.draw(p.im, 60, 420, t - HEAD_T + .04); cx, cy = 60 + s.nd.w * clamp((t - HEAD_T) / .3) + 14, 420
        for j, (a, k) in enumerate(s.nt):
            if t >= a: y = 560 + j * 100; put(p.im, disc(9), COB, 64, y - 32, clamp((t - a) * 9)); k.draw(p.im, 104, y, t - a, INKK, A32(180, 182, 186), None); cx, cy = 104 + k.w * clamp((t - a) / (k.step * len(k.l) + .05)) + 12, y
        if int(t * 2.6) % 2 == 0 or t < HEAD_T: cv2.rectangle(p.im, (int(cx), int(cy - 56)), (int(cx + 5), int(cy + 10)), YEL.tolist(), -1)
        q = out5((t - t0 - .15) / .5); c = np.clip(curve((bg * (1 - m[..., None]) * .85 + fg), .35), 0, 255)[462:462 + 703, 0:1080]; put(p.im, s.pic, cv2.resize(c, (860, 560), interpolation=cv2.INTER_AREA), 60, 898 + 60 * (1 - q), q); u = clamp((t - t0) / 5.6); g = out5((t - t0 + .05) / .5)
        p.turn(-1.2 + 1.0 * u); p.sh = s.note.sh; p.draw(im, 548 - 14 * u, 960 + 220 * (1 - g) - 18 * u, 1, 1, .55, 26); return im
    def plan(s, t):
        """The blueprint: what you say travels to the AI, and only that."""
        t0 = 8.65; im = s.blue.copy(); st = int(t * 8); q = out3((t - t0) / .55); box = [(150, 560), (930, 560), (930, 1100), (150, 1100), (150, 560)]; pts = np.vstack([np.linspace(a, b, 40) for a, b in zip(box, box[1:])]); poly(im, hand(pts, st % 4, 2.2)[:max(2, int(160 * q))], A32(236, 242, 255), 6)
        for x, k, a in ((320, s.yo, 8.9), (760, s.ai, 9.1)):
            v = out3((t - a) / .35) if t >= a else 0; th = np.linspace(-1.6, 4.9, 60); poly(im, hand(np.stack([x + 88 * np.cos(th), 800 + 88 * np.sin(th)], 1), st % 4 + 7, 2)[:max(2, int(60 * v))] if v else [], A32(236, 242, 255), 6); put(im, k.a, WHITE, x - k.w / 2 - k.p, 822 - k.b, v)
        v = out3((t - 9.36) / .5) if t >= 9.36 else 0; X = np.linspace(420, 660, 40); Yp = 800 - 130 * np.sin(np.linspace(0, math.pi, 40)); n = int(40 * v)
        for j in range(0, n - 2, 4): poly(im, np.stack([X[j:j + 3], Yp[j:j + 3]], 1), A32(200, 216, 255), 5)
        if t >= 10.0: u = clamp((t - 10.0) / .5); u = u * u * (3 - 2 * u); x, y = 420 + 240 * u, 800 - 130 * math.sin(math.pi * u); put(im, soft(np.pad(disc(26), 60), 22), YEL, x - 86, y - 86, .9, add=True); put(im, disc(26), A32(255, 236, 30), x - 26, y - 26)
        elif t >= 9.1: put(im, disc(26), A32(255, 236, 30), 394, 774, clamp((t - 9.1) * 8))
        a, b = s.c1; a.draw(im, 540 - a.w / 2, 1230, t - 9.0, WHITE, A32(130, 160, 220), None)
        if t >= 10.0: v = out3((t - 10.0) / .3); hw = int((b.w + 40) * v); hw > 4 and put(im, np.ones((86, hw), np.float32), A32(240, 244, 252), 540 - b.w / 2 - 20, 1270); b.draw(im, 540 - b.w / 2, 1334, t - 10.0, COB, A32(150, 172, 206), None)
        return im
    def words(s, t, sh):
        im = s.blue.copy()
        for e in sh["T"]:
            if t < e["end"]: w = e["w"]; s.leadrow(im, e, t, 860 - w.top - 40, WHITE); w.draw(im, 540 - w.w / 2, 860, t - e["at"] + .04, WHITE, A32(130, 160, 220), YEL)
        return im
