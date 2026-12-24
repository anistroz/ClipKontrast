"""Four more: wine, explainer, collage, spiral."""
from styles_a import *

# ================================================================ WINE
AMBER = A32(255, 178, 84); PEACH = ((0, (255, 255, 255)), (1, (255, 214, 160)))


class Wine(Style):
    """One deep red light behind a low-key host; words inside a glass phone; black and tan graphic cards between."""
    def setup(s):
        g = radial(520, 640, 620, 760)[..., None]; s.red = A32(20, 2, 8) + g * A32(142, 16, 48) + (radial(520, 520, 330, 420)[..., None] * A32(44, 18, 26)); s.low = np.clip((YY - 1050) / 700, 0, 1)[..., None]
        s.tan = (A32(206, 162, 100) * (.62 + .46 * radial(420, 1100, 900, 900))[..., None]) * (1 - .55 * radial(700, 40, 420, 260))[..., None]; s.blk = A32(5, 2, 4) + radial(540, 860, 620, 620)[..., None] * A32(34, 4, 12)
        for sh in s.S:
            ph = s.phone(sh)
            for e in sh["T"]: w = e["w"] = T(e["big"].rstrip(","), "inter-tight-800", 176 if ph else 250, -.045, width=430 if ph else 900); e["rows"] = row([(a, b) for a, b in e["lead"]], "inter-tight-300", 46 if ph else 56, 505, 0, maxw=440 if ph else 820)
            for e in sh["L"]: pass
        s.pg = [(a, b, s.lay([(tw, x, is_key(tw, x)) for tw, x in q])) for a, b, q in pages(4, 22)]
        w, h = 520, 1140; p = Patch(w, h, 66, A32(255, 150, 176)); g = np.linspace(.30, .02, h, dtype=np.float32)[:, None]; s.ph_a = rr(w, h, 66) * g; s.ph_e = rr(w, h, 66, line=2); s.notch = rr(128, 34, 17)
        def tile(ic, sz, deg): t = Patch(sz, sz, int(sz * .24), A32(112, 14, 40)); t.im *= np.linspace(1.25, .7, sz, dtype=np.float32)[:, None, None]; t.line(int(sz * .24), A32(255, 170, 190), .45); q = int(sz * .5); t.put(disc(q / 2 + 4), WHITE, sz / 2 - q / 2 - 4, sz / 2 - q / 2 - 4); t.put(icon(ic, int(q * .8)), A32(120, 10, 40), sz / 2 - q * .4, sz / 2 - q * .4); return t.turn(deg).shade(14)
        s.tl = {k: tile(k, 128, d) for k, d in (("check", -9), ("bolt", 8), ("spark", -7))}; s.arr = Patch(124, 72, 36, A32(96, 12, 36)).line(36, A32(255, 170, 190), .5).put(icon("up", 40), WHITE, 42, 16).shade(12)
        s.pl = [pill(tx, "inter-tight-600", 46, A32(64, 36, 12), A32(250, 238, 218), h=100, r=26) for tx, _ in CHECK["items"]]; g = Patch(330, 330, 62, A32(74, 8, 24)); g.im *= np.linspace(1.35, .7, 330, dtype=np.float32)[:, None, None]; g.line(62, A32(255, 120, 150), .5); g.shade(30); s.glass = g
        s.badge = pill(next((x["badge"] for x in s.S if x.get("badge")), "now"), "inter-tight-600", 40, WHITE, A32(30, 22, 26), "spark", h=88, icol=A32(80, 40, 6), idisc=AMBER); r = np.hypot(XX[::2, ::2] - 540, YY[::2, ::2] - 960) + 1; an = np.arctan2(YY[::2, ::2] - 960, XX[::2, ::2] - 540); s.fl = (np.exp(-r / 60) * 1.2 + np.abs(np.cos(an * 3 + .4)) ** 60 * np.exp(-r / 170) * .9 + np.exp(-(r - 210) ** 2 / 500) * .07).astype(np.float32)
    phone = staticmethod(lambda sh: sh.get("phone", sh["k"] % 2 == 0))
    def lay(s, q):
        ks = [T(x, "kaushan-script-400" if k else "inter-tight-700", 78 if k else 68, 0 if k else -.03, pad=36) for _, x, k in q]; gap = 17; x = 540 - (sum(k.w for k in ks) + gap * (len(ks) - 1)) / 2; out = []
        for (tw, _, key), k in zip(q, ks): out.append((tw, k, x, key, k.ramp((0, (255, 214, 130)), (1, (255, 150, 60))) if key else k.ramp(*PEACH))); x += k.w + gap
        return out
    def caps(s, im, t, ink=None):
        for a, b, ws in s.pg:
            if a <= t < b:
                if in_check(t): v = [w for w in ws if t >= w[0]]; x0, x1 = v[0][2] - 34, v[-1][2] + v[-1][1].w + 34; put(im, rr(int(x1 - x0), 112, 22), A32(44, 28, 14), x0, 1420, .86)
                for tw, k, x, key, rp in ws:
                    if t >= tw: o = clamp((t - tw) * FPS / 3 + .34); put(im, k.blur(9), BLACK, x - k.p, 1500 - k.b + 3, .75 * o); put(im, k.a if o == 1 else k.blur(6 * (1 - o) + .4), rp, x - k.p, 1500 - k.b + 16 * (1 - o), o)
    def draw(s, fg, m, bg, t, i, sh):
        k = sh["k"]; T_ = sh["T"]
        if in_check(t): im = s.plate(fg, m, bg, t)
        elif T_[0].get("look") in ("dull", "alert"): im = s.chart(t, sh)
        else:
            im = cv2.multiply(s.red, (1 + .05 * math.sin(t * 1.7),) * 4); ph = s.phone(sh); q = out5((t - sh["t0"] + (1 if k == 0 else 0)) / .5); cx = 505
            if ph:
                y = 150 + 60 * (1 - q); put(im, s.ph_a, A32(255, 176, 196), cx - 260, y, q); put(im, s.ph_e, A32(255, 214, 224), cx - 260, y, .55 * q); put(im, s.notch, WHITE, cx - 64, y + 28, .95 * q)
            for e in T_:
                l = s.live(e, t); w = e["w"]; Y = sh["hair"] - 12 if ph else sh["hair"] - 6 + .1 * w.size
                for tw, kk, x, yy in e["rows"]:
                    if t >= tw and t < e["end"]: o = clamp((t - tw) * FPS / 4 + .25); af = tw > e["at"]; put(im, kk.a if o == 1 else kk.blur(7 * (1 - o) + .5), WHITE, x - kk.p, Y - w.top - (30 if yy > -1 else 24) + yy - kk.b, o * .95)
                if l: n, o = l; z = 1 - clamp(n / 6); put(im, w.blur(12), A32(60, 0, 16), cx - w.w / 2 - w.p, Y - w.b + 6, .6 * o); w.draw(im, cx - w.w / 2, Y, WHITE, o, a=w.blur(14 * z) if z > .05 else None)
            if ph:
                tt = T_[-1]["at"] if k else 1.52; q1, q2 = pop(t, tt + .12), pop(t, tt + .3); s.tl[("check", "bolt", "spark")[k % 3]].draw(im, cx + 262, 330 + 6 * math.sin(t * 2) - 30 * (1 - q1), q1, .7 + .3 * q1); s.arr.draw(im, cx - 268, 640 + 5 * math.sin(t * 2.3), q2, .7 + .3 * q2)
            M = np.eye(3, dtype=np.float32) * .66 + np.float32(.14 / 3); low = s.low[..., 0]; s.sd = s.__dict__.get("sd") if s.__dict__.get("sd") is not None else np.clip(.45 + (XX - 300) / 520, .45, 1.1) * (1 - .82 * low); rim = px.rim(m, 12)
            im = px.rows(lambda r: cv2.add(px.mu(cv2.multiply(im[r], px.c3((1 - m[r]) * (1 - .45 * low[r])))), cv2.add(px.mu(px.curve(cv2.transform(fg[r], M), .95), (1.16, .88, .80), s.sd[r]), px.mu(px.c3(rim[r] * (1 - low[r])), .8, (214, 40, 84)))))
        s.caps(im, t); im = camera(im, t, sh, "whipx", .045); n = (t - sh["t0"]) * FPS; r = (sh["t1"] - t) * FPS; b = sh["k"] and sh["t0"] in WHIP
        if b and n < 6: im = shift_rgb(im, 30 * (1 - n / 6), 0)
        elif sh["t1"] in WHIP and r < 4: im = shift_rgb(im, 26 * (1 - r / 4), 0)
        for t0 in [e["at"] for e in T_ if e["at"] > 0] + ([sh["t0"]] if b else []):
            f = (t - t0) * FPS
            if 0 <= f < 11 and not in_check(t) and T_[0].get("look") != "dull": o = math.sin(math.pi * (f + 1) / 12) * .55; dx = 1000 - 1500 * out3(f / 11); fl = cv2.resize(cv2.warpAffine(s.fl, np.float32([[1, 0, (dx - 540) / 2], [0, 1, (430 - 960) / 2]]), (W // 2, H // 2)), (W, H)); im = im + fl[..., None] * A32(255, 206, 190) * o
        return grain(im, i, 3.2)
    def plate(s, fg, m, bg, t):
        t0 = CHECK["t0"]; im = s.tan.copy(); q = out5((t - t0 + .1) / .6); cy, R = 900, 300; put(im, soft(np.pad(disc(R + 26), 120), 40), A32(70, 40, 10), 540 - R - 146, cy - R - 110, .55 * q); put(im, disc(R + 26), A32(246, 232, 206), 540 - R - 26, cy - R - 26, q); c = np.clip((bg * (1 - m[..., None]) * .75 + fg) * A32(1.05, .98, .86), 0, 255)[420:1120, 150:850]; put(im, disc(R), cv2.resize(c, (2 * R, 2 * R), interpolation=cv2.INTER_AREA), 540 - R, cy - R, q)
        put(im, rr(2 * R + 150, 2 * R + 150, R + 75, line=2), WHITE, 540 - R - 75, cy - R - 75, .55 * q); w = s_word(s, HEAD); o = clamp((t - HEAD_T) * FPS / 4 + .25) if t >= HEAD_T else 0
        for tw, k, x, y in s_lead(s): put(im, k.a, A32(60, 34, 10), x - k.p, 300 - k.b, clamp((t - tw) * FPS / 3 + .3) if t >= tw else 0)
        if o: put(im, w.a if o == 1 else w.blur(8 * (1 - o) + .5), A32(222, 88, 10), 540 - w.w / 2 - w.p, 490 - w.b, o)
        for j, ((_, a), p, (x, y)) in enumerate(zip(CHECK["items"], s.pl, ((270, 690), (770, 780), (250, 1060), (760, 1180)))):
            v = pop(t, a); p.draw(im, x + 8 * math.sin(t * 1.6 + j), y + 9 * math.sin(t * 1.9 + j * 2) + 40 * (1 - v), v, .75 + .25 * v, .35)
        return im
    def chart(s, t, sh):
        im = s.blk.copy(); e = sh["T"][0]; pts = np.array([(-40, 560), (90, 640), (190, 600), (330, 800), (430, 770), (560, 1010), (660, 980), (790, 1190), (900, 1160), (1130, 1370)], np.float32); q = out3((t - sh["t0"] + .14) / max(.5, e["at"] - sh["t0"] + .3)); d = np.r_[0, np.cumsum(np.hypot(*np.diff(pts, axis=0).T))]; L = d[-1] * q; n = int(np.searchsorted(d, L)); n = max(1, min(n, len(d) - 1)); f = (L - d[n - 1]) / (d[n] - d[n - 1]); end = pts[n - 1] + (pts[n] - pts[n - 1]) * f; P = np.vstack([pts[:n], end]); c = A32(255, 34, 66)
        poly(im, P, c, 11, 1, glow=16); put(im, disc(16), A32(255, 170, 180), end[0] - 16, end[1] - 16); v = pop(t, sh["t0"] - .06); s.glass.draw(im, 540, 850 + 40 * (1 - v), .9 * v, .85 + .15 * v); ic = icon("down", 150); put(im, soft(ic, 9), c, 465, 760, v, add=True); put(im, ic, A32(255, 196, 206), 465, 760, v)
        sh.get("badge") and s.badge.draw(im, 270, 1200, pop(t, e["lead"][-1][0] if e["lead"] else 99)); w = e["w2"] = e.get("w2") or T(e["big"], "inter-tight-800", 240, -.045, width=880); o = clamp((t - e["at"]) * FPS / 5 + .2) if t >= e["at"] else 0
        for tw, k, x, y in e.setdefault("r2", row(e["lead"], "inter-tight-300", 56, 540, 330, maxw=860)): put(im, k.a, WHITE, x - k.p, y - k.b, clamp((t - tw) * FPS / 3 + .3) if t >= tw else 0)
        if o: put(im, w.a if o == 1 else w.blur(14 * (1 - o) + .5), WHITE, 540 - w.w / 2 - w.p, 540 - w.b, o)
        return im


def s_word(s, tx): s._w = getattr(s, "_w", None) or T(tx, "kaushan-script-400", 190); return s._w
def s_lead(s): s._l = getattr(s, "_l", None) or row(CHECK["lead"], "inter-tight-400", 58, 540, 330); return s._l


# ================================================================ EXPLAINER
INK, CLAY, SUN, MUTE = A32(28, 25, 22), A32(212, 104, 76), A32(246, 202, 96), A32(142, 132, 122)


class Explainer(Style):
    """A quiet cream page: the line is set as it is said, one word marked by hand, the take in a tilted photo card."""
    GROUPS = {i: g for i, sh in enumerate(proj.SHOTS) for g in [sh["join"]] if "join" in sh} if any("join" in x for x in proj.SHOTS) else {}
    CHK = next((i for i, x in enumerate(proj.SHOTS) if x.get("list")), -1)
    def setup(s):
        s.pap = (A32(245, 238, 229) + (noise(26, 2) * 1.6 + noise(1.2, 6) * 1.4)[..., None]) * (1 - .05 * np.clip(np.hypot((XX - 540) / 900, (YY - 960) / 1300) - .5, 0, 1))[..., None]; s.G = {}; n = 0; s.card = rr(1, 1, 1)
        for sh in s.S:
            g = s.GROUPS.get(sh["k"], sh["k"])
            if g == sh["k"]: s.G[g] = dict(t0=sh["t0"], sh=[], kind=sh.get("page") or ("side", "top", "flip", "plain")[n % 4]); n += 1
            s.G[g]["sh"].append(sh); s.G[g]["t1"] = sh["t1"]
        mk = 0
        for k, g in s.G.items():
            LS = {"top": 62, "plain": 72}.get(g["kind"], 50); wd = {"side": 470, "flip": 500, "top": 900, "plain": 900}[g["kind"]]; ls, y = [], 0; al = {"flip": 500}.get(g["kind"], 84); chk = k == s.CHK
            for sh in g["sh"]:
                for e in sorted(sh["T"] + sh["L"], key=lambda e: min([e["at"]] + [a for a, _ in e["lead"]])):
                    bf, af = [w for w in e["lead"] if w[0] < e["at"]], [w for w in e["lead"] if w[0] > e["at"]]; low = e in sh["L"]
                    if chk and not (sh["k"] == s.CHK and e is sh["T"][0]): continue
                    if bf: q = row(bf, "inter-tight-700", LS if not low else LS + 6, al, 0, "l", wd, 1.2, -.02, up=False); hh = max(z[3] for z in q); y += LS + 8; [ls.append(("w", a, kk, x, y + yy, MUTE if not low else INK)) for a, kk, x, yy in q]; y += hh + 14
                    st = ("ital", "mark", "ring")[mk % 3] if e.get("look") not in ("alert",) else "ital" ; mk += 1
                    if len(sh["T"]) > 3 and e["i"] == 0: st = "ital"
                    elif len(sh["T"]) > 3: st = "bold" if e["i"] % 2 == 1 else "mark"
                    sz = {"top": 210, "plain": 250}.get(g["kind"], 150) if len(sh["T"]) < 4 else 122; ital = st == "ital"; w = T(e["big"], "instrument-serif-400-italic" if ital else "inter-tight-800", int(sz * (1.22 if ital else 1)), -.015 if ital else -.05, width=wd - (30 if st == "ring" else 0)); y += int(w.top + (52 if st == "ring" else 26)); X = al + (22 if st == "ring" else 0); ls.append((st, e["at"], w, X, y, CLAY if ital else INK)); y += int(max(w.bot, .12 * w.size) + 20)
                    if af: q = row(af, "inter-tight-700", 50, al, 0, "l", wd, 1.2, -.02, up=False); y += 50; [ls.append(("w", a, kk, x, y + yy, MUTE)) for a, kk, x, yy in q]; y += max(z[3] for z in q) + 16
            if chk:
                y += 40
                for tx, a in CHECK["items"]: y += 118; ls.append(("tick", a, T(tx, "inter-tight-700", 68, -.035), 176, y, INK))
            g["ls"], g["h"] = ls, y; g["wd"], g["al"] = wd, al
    def bars(s, im, t):
        """The numbers said out loud, as bars drawn by hand; they stay from page to page."""
        B = proj.P.get("BARS")
        if not B or t < B[0][3]: return
        lb = s.__dict__.setdefault("_lb", [(T(a, "inter-tight-800", 64, -.04), T(b, "inter-tight-700", 44, -.02)) for a, b, *_ in B]); poly(im, hand([(110 + 86 * j, 1640) for j in range(11)], 5, 2), INK, 5)
        for j, ((a, b, h, at), (p, q)) in enumerate(zip(B, lb)):
            if t < at: continue
            v = out5((t - at) / .6); x = 170 + j * 290; hh = max(26, 420 * h) * v; put(im, rr(210, int(hh) + 14, 10)[:int(hh) + 2], CLAY if j == 0 else SUN, x, 1638 - hh, .95); poly(im, hand([(x, 1638), (x, 1638 - hh), (x + 105, 1640 - hh), (x + 210, 1638 - hh), (x + 210, 1638)], j + 3, 2), INK, 5); put(im, p.a, INK, x + 105 - p.w / 2 - p.p, 1612 - hh - p.b, clamp((t - at) * 6)); put(im, q.a, MUTE, x + 105 - q.w / 2 - q.p, 1700 - q.b, clamp((t - at) * 6))
    def draw(s, fg, m, bg, t, i, sh):
        g = s.G[s.GROUPS.get(sh["k"], sh["k"])]; im = s.pap.copy(); kd = g["kind"]; n = (t - g["t0"]) * FPS if sh["k"] or g["t0"] else 99; q = out5((n + 1) / 12); bye = clamp((g["t1"] - t) * FPS / 4); chk = g is s.G.get(s.CHK); o = 1.0
        cr = np.clip(curve((bg * (1 - m[..., None]) * .74 + fg) * A32(1.02, 1, .97), .35), 0, 255); cw, ch, cx, cy, dg = {"side": (410, 560, 810, 0, -3), "flip": (390, 560, 258, 0, 3), "top": (620, 760, 540, 0, -2), "plain": (0, 0, 0, 0, 0)}[kd]
        if chk: cw, ch, cx, dg = 380, 470, 830, 3
        H_ = g["h"] + (ch + 60 if kd == "top" else 0); y0 = (900 if not proj.P.get("BARS") else 660) - H_ / 2; cy = y0 + ch / 2 if kd == "top" else y0 + 10 + (ch / 2 if chk else max(ch / 2, g["h"] / 2)); ty = y0 + (ch + 60 if kd == "top" else max(0, 0))
        if cw:
            z = max(cw / 760, ch / 900) * (1 + .05 * clamp((t - g["t0"]) / (g["t1"] - g["t0"]))); src = cv2.warpAffine(cr, np.float32([[z, 0, cw / 2 - z * sh["cx"]], [0, z, ch * .47 - z * (sh["hair"] + 250)]]), (cw, ch), flags=cv2.INTER_AREA if z < .7 else cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); p = Patch(cw, ch, 30, src, None)
            p.turn(dg + .5 * math.sin(t * 1.1)).shade(26); p.draw(im, cx, cy + 70 * (1 - q) - 14 * (1 - bye), q, 1, .26, 20)
        for st, a, k, x, y, c in g["ls"]:
            if t < a: continue
            f = (t - a) * FPS; r = out5((f + 1.5) / 9); y = y + ty; A = k.rise(r) if r < .995 else k.a
            if st == "mark": v = out3((f - 4) / 8); b = rr(int(k.w + 36), int(k.top + 30 + max(0, k.bot - 6) * .5), 12); b = b * np.clip((v * b.shape[1] - np.arange(b.shape[1])[None]) / 6, 0, 1); put(im, b, SUN, x - 18, y - k.top - 14, .92)
            if st == "tick":
                v = out3((f - 1) / 7); put(im, disc(30), mix(A32(228, 217, 204), CLAY, v), 90, y - 52); ic = icon("check", 40); put(im, ic * np.clip((v * 40 - np.arange(40)[None]) / 3, 0, 1), WHITE, 100, y - 42)
            put(im, A, c, x - k.p, y - k.b)
            if st == "ital":
                v = out3((f - 5) / 9); X = np.linspace(x - 6, x + k.w + 10, 40)
                if v > 0: pth = hand(np.stack([X, y + 26 + 7 * np.sin(np.linspace(0, 3, 40))], 1), int(abs(a) * 10), 2.5); poly(im, pth[:max(2, int(40 * v))], CLAY, 6); v2 = out3((f - 11) / 7)
                if v > 0 and v2 > 0: pth = hand(np.stack([np.linspace(x + k.w * .22, x + k.w * .8, 40), np.full(40, y + 44)], 1), int(abs(a) * 10) + 1, 2); poly(im, pth[:max(2, int(40 * v2))], CLAY, 5)
            if st == "ring":
                v = out3((f - 4) / 11); th = np.linspace(-2.3, 4.5, 90); mx, my = x + k.w / 2, y - k.top * .44; pth = np.stack([mx + (k.w / 2 + 34 + np.linspace(0, 10, 90)) * np.cos(th), my + (k.top * .5 + 34 + np.linspace(0, 8, 90)) * np.sin(th)], 1)
                if v > 0: poly(im, hand(pth, int(abs(a) * 10), 4)[:max(2, int(90 * v))], CLAY, 6)
        s.bars(im, t)
        if bye < 1 and g["t1"] < END - .1: im = mix(s.pap, im, .25 + .75 * bye)
        return grain(im, 0, 1.2)


# ================================================================ COLLAGE
PAPER = A32(240, 232, 214); NAVY = ((0, (74, 108, 176)), (.55, (36, 62, 122)), (1, (18, 34, 78)))


class Collage(Style):
    """Cut paper: a torn colour panel, the host as a white-edged cut-out, serif headline, small words on torn labels, 12 fps wobble."""
    PANELS = [((150, 196, 228), (206, 228, 238), 0), ((34, 54, 98), (92, 98, 128), 1), ((238, 186, 92), (248, 220, 160), 0), ((186, 82, 66), (222, 138, 112), 1), ((120, 160, 134), (190, 212, 184), 0)]
    def setup(s):
        f = noise(1.0, 3) * 2.6 + noise(9, 4) * 2.2 + noise(60, 5) * 3; s.bg = A32(222, 211, 194) + f[..., None]; s.fib = (1 + .022 * noise(.8, 8) + .02 * noise(4, 9))[..., None]; pw, ph = 980, 1400; s.pn = []
        for j, (a, b, d) in enumerate(s.PANELS): al, core, P = torn(pw, ph, 20 + j, 12); h, w = al.shape; g = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]; c = A32(*a) * (1 - g) + A32(*b) * g; dt = dot_grid(14, 2.0 if not d else 1.6); dt = np.pad(dt, ((0, max(0, h - H)), (0, max(0, w - W))))[:h, :w][..., None]; c = c * (1 - .055 * dt); p = Patch(0, 0, al=al, col=PAPER * 1.02); put(p.im, core, np.clip(c * s.fib[:h, :w] if h <= H and w <= W else c, 0, 255), 0, 0); s.pn.append(p.shade(20))
        al, core, P = torn(1240, 420, 77, 13, "t"); s.foot = Patch(0, 0, al=al, col=WHITE); put(s.foot.im, core, A32(222, 211, 194), 0, 0); s.foot.shade(18); s.cl = [s.cloud(j) for j in range(3)]; n = 0
        for sh in s.S:
            sh["pan"] = sh.get("pan", sh["k"] % 5); dk = s.PANELS[sh["pan"]][2]
            for e in sh["T"]: w = e["w"] = T(e["big"], "abril-fatface-400", 330, -.02, width=860); e["ramp"] = w.ramp(*NAVY) if not dk else w.ramp((0, (255, 252, 240)), (1, (240, 226, 198))); bf, af = [x for x in e["lead"] if x[0] < e["at"]], [x for x in e["lead"] if x[0] > e["at"]]; e["lab"] = [s.label(x, n + j) for j, x in enumerate(s.split(bf))]; e["lab2"] = [s.label(x, n + 9) for x in s.split(af)]; n += 1
            for e in sh["L"]: e["lab"] = [s.label(x, n + 3) for x in s.split(e["lead"])]; e["big_l"] = s.label([(e["at"], e["big"])], n + 5, 132, "abril-fatface-400", A32(196, 58, 44)); n += 1
        w, h = 720, 640; al, core, P = torn(w, h, 55, 8); c = Patch(0, 0, al=al, col=WHITE); put(c.im, core, PAPER * s.fib[:al.shape[0], :al.shape[1]], 0, 0); s.list = c; s.lP = P; s.it = [(a, T(tx, "cormorant-garamond-700", 66, 0)) for tx, a in CHECK["items"]]; s.lh = T(HEAD.capitalize() or "X", "abril-fatface-400", 104, width=640)
        c = Patch(0, 0, al=al, col=WHITE); put(c.im, core, PAPER * s.fib[:al.shape[0], :al.shape[1]], 0, 0); s.graph = c
    def split(s, ws):
        if not ws: return []
        if len(" ".join(b for _, b in ws)) <= 22: return [ws]
        j = min(range(1, len(ws)), key=lambda j: abs(len(" ".join(b for _, b in ws[:j])) - len(" ".join(b for _, b in ws[j:])))); return [ws[:j], ws[j:]]
    def label(s, ws, seed, size=70, font="cormorant-garamond-700", ink=None):
        k = T(" ".join(b for _, b in ws), font, size, 0, width=820); al, core, P = torn(int(k.w + 64), int(size * 1.36), seed, 6); p = Patch(0, 0, al=al, col=WHITE); put(p.im, core, PAPER, 0, 0); put(p.im, k.a, INK if ink is None else ink, al.shape[1] / 2 - k.w / 2 - k.p, al.shape[0] / 2 + size * .26 - k.b); return ws[0][0], p.turn((-2.4, 1.8, -1.2, 2.6)[seed % 4]).shade(9)
    def cloud(s, j):
        r = np.random.default_rng(j + 2); a = np.zeros((230, 420), np.float32)
        for x, y, q in ((90, 150, 52), (150, 105, 66), (225, 88, 78), (300, 120, 62), (345, 155, 46), (200, 160, 60), (270, 160, 58)): cv2.circle(a, (x + int(r.integers(-10, 10)), y + int(r.integers(-8, 8))), q, 1.0, -1, cv2.LINE_AA)
        a[200:] = 0; e = np.clip(cv2.GaussianBlur(cv2.dilate(a, np.ones((17, 17))), (0, 0), 1.5) * 2 - .5, 0, 1); p = Patch(0, 0, al=e, col=WHITE); y = np.linspace(0, 1, 230, dtype=np.float32)[:, None]; sh = cv2.GaussianBlur(a, (0, 0), 14); n = cv2.GaussianBlur(r.normal(0, 1, (230, 420)).astype(np.float32), (0, 0), 9); n /= n.std(); put(p.im, a, (A32(232, 238, 244) - (y * 40 + (1 - sh) * 22 + n * 4)[..., None] * A32(1, .85, .7)), 0, 0); return p.shade(12)
    def draw(s, fg, m, bg, t, i, sh):
        k = sh["k"]; st = int(t * 12 + 1e-3); w1 = (0, .35, -.3, .15)[st % 4]; w2 = (0, -.9, .7, 1.1)[(st // 2) % 4]; im = s.bg.copy(); q = out5((t - sh["t0"] + (1 if k == 0 or (sh.get("list") and sh["t0"] > CHECK["t0"]) else .03)) / .4); pn = s.pn[sh["pan"]]; dk = s.PANELS[sh["pan"]][2]; pn.draw(im, 540, 930 + 60 * (1 - q), 1, 1, .4)
        for j, (x, y, v) in enumerate(((190, 610, 9), (900, 780, -12), (820, 330, 7))): c = s.cl[j]; c.draw(im, x + ((st / 12) * v) % 160 - 60 + w2, y, 1 if not dk else .55, (.9, .8, .62)[j], .3, 10)
        hair = sh["hair"] + 40; e_up = None
        for e in sh["T"]:
            l = s.live(e, t)
            if l and not in_check(t) and sh.get("prop") != "bell":
                n, o = l; w = e["w"]; Y = hair + .10 * w.top; w.draw(im, 540 - w.w / 2 + w2, Y + 3, BLACK, .20 * o); w.draw(im, 540 - w.w / 2, Y + 26 * (1 - out5((n + 1) / 7)), e["ramp"], o); e_up = e
        sc = 1.0; M = np.float32([[sc, 0, 540 - sc * sh["cx"] + (150 if in_check(t) or sh.get("prop") == "bell" else 0)], [0, sc, hair - sc * sh["hair"] + (250 if in_check(t) or sh.get("prop") == "bell" else 0)]]); f2, m2 = cv2.warpAffine(fg, M, (W, H)), cv2.warpAffine(m, M, (W, H)); hf = (np.clip(m2 * 1.4 - .2, 0, 1)); ed = cv2.dilate(cv2.resize(hf, (W // 2, H // 2)), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))); ed = cv2.resize(cv2.GaussianBlur(ed, (0, 0), 2.2), (W, H)); ed = np.clip((ed - .5) * 5 + .5, 0, 1)
        shd = cv2.resize(cv2.GaussianBlur(cv2.resize(ed, (W // 4, H // 4)), (0, 0), 6), (W, H)); shd = np.roll(np.roll(shd, 16, 0), 10, 1); shd[:20] = 0; shd[:, :12] = shd[:, 12:13]; dt = s.dt = s.__dict__.get("dt") if s.__dict__.get("dt") is not None else dot_grid(6, 1.5)
        def part(r):
            e_ = ed[r]; q = cv2.add(px.mu(im[r].copy(), (1 - .42 * shd[r] * (1 - e_)) * (1 - e_)), px.mu(px.c3(e_), (252, 248, 238))); p = px.mu(px.sat(px.curve(px.mu(f2[r].copy(), 1.02), .5), .82), (1.06, 1.0, .88)); return px.ov(q, m2[r], px.mu(p, 1 - .16 * dt[r] * (1 - px.mean(p) / 255)))
        im = px.rows(part)
        s.foot.draw(im, 540, 1905, 1, 1, .4, -10)
        if in_check(t): s.checklist(im, t, w1)
        elif sh.get("prop") == "bell": s.bell(im, t, sh, w1)
        if not in_check(t):
            for e in sh["T"]:
                if t >= e["end"]: continue
                w = e["w"]; Y = hair + .10 * w.top - w.top
                for j, (a0, p) in enumerate(e["lab"]):
                    if t >= a0: v = pop(t, a0, .2); r = len(e["lab"]) - 1 - j; p.draw(im, 540 + (120, -110)[(j + k) % 2] * (1 if len(e["lab"]) > 1 or w.w > 500 else .4), Y - 46 - r * 104 - 30 * (1 - v), v, 1.12 - .12 * v, .35, 8)
                for a0, p in e["lab2"]:
                    if t >= a0: v = pop(t, a0, .2); p.draw(im, 760, Y + w.top + 20 + (34 if proj.P.get("LIFT") else 0), v, 1.12 - .12 * v, .35, 8) if e["big"] != "AI" else p.draw(im, 540, Y - 60, v, 1.12 - .12 * v, .35, 8)
            for e in sh["L"]:
                for a0, p in e["lab"]:
                    if a0 <= t < e["end"]: v = pop(t, a0, .2); p.draw(im, 400, 1370, v, 1.12 - .12 * v, .35, 8)
                a0, p = e["big_l"]
                if a0 <= t < e["end"]: v = pop(t, a0, .2); p.draw(im, 560, 1500, v, 1.15 - .15 * v, .4, 10)
        r = (sh["t1"] - t) * FPS; n = (t - sh["t0"]) * FPS; x = None                                            # a sheet of paper torn across the frame at the bigger cuts
        if sh["t1"] in WHIP and r < 5: x = W * (r / 5) ** 1.2 - 40
        elif k and sh["t0"] in WHIP and n < 6: x = -(W + 160) * ((n + .6) / 6) ** 1.3
        if x is not None: s.sheet(im, x)
        return grain(px.rows(lambda r: px.mu(im[r].copy(), s.fib[r])), st, 3)
    def sheet(s, im, x):
        if not hasattr(s, "_s"): al, core, P = torn(W + 90, H + 160, 91, 16, "lr"); s._s = Patch(0, 0, al=al, col=WHITE); put(s._s.im, core, A32(228, 218, 200), 0, 0); s._s.shade(24)
        s._s.draw(im, x + W / 2 + 40, H / 2, 1, 1, .5, 0)
    def checklist(s, im, t, w1):
        q = out5((t - CHECK["t0"]) / .4); p = Patch(0, 0, al=s.list.al, col=BLACK); p.im = s.list.im.copy(); P = s.lP; put(p.im, s.lh.a, s.lh.ramp(*NAVY), P + 44 - s.lh.p, P + 128 - s.lh.b, clamp((t - HEAD_T) * 10 + .3) if t > 11.84 else 0)
        for j, (a, k) in enumerate(s.it):
            y = P + 236 + j * 112; put(p.im, rr(50, 50, 6, line=3), INK, P + 46, y - 44, .8)
            if t >= a: put(p.im, k.a, INK, P + 122 - k.p, y - k.b, clamp((t - a) * 9 + .3)); v = clamp((t - a - .1) / .2); c = icon("check", 84, 9); put(p.im, c * np.clip((v * 84 - np.arange(84)[None]) / 3, 0, 1), A32(200, 52, 40), P + 38, y - 72)
        p.turn(2.2 + w1).shade(16); p.draw(im, 440, 560 - 500 * (1 - q), 1, 1, .5, 14)
    def bell(s, im, t, sh, w1):
        p = Patch(0, 0, al=s.graph.al, col=BLACK); p.im = s.graph.im.copy(); P = s.lP; x = np.linspace(0, 1, 80); q = out3((t - sh["t0"]) / .6); pts = np.stack([P + 60 + x * 600, P + 420 - 270 * np.exp(-((x - .5) / .17) ** 2)], 1); n = max(2, int(80 * q)); f = np.vstack([pts[:n], [pts[n - 1][0], P + 420], [P + 60, P + 420]]); mk = np.zeros(p.al.shape, np.uint8); cv2.fillPoly(mk, [f.astype(np.int32)], 255, cv2.LINE_AA); hy, hx = np.mgrid[0:mk.shape[0], 0:mk.shape[1]]; hat = np.clip(1.6 - np.abs((hx + hy) % 14 - 7), 0, 1); put(p.im, mk / 255. * hat, A32(40, 70, 130), 0, 0, .8); put2(p.im, pts[:n], A32(28, 48, 98), 7); cv2.line(p.im, (P + 50, P + 422), (P + 670, P + 422), INK.tolist(), 4, cv2.LINE_AA)
        if t >= sh["T"][0]["at"]: v = pop(t, sh["T"][0]["at"], .2); X = P + 360; cv2.line(p.im, (X, P + 120), (X, P + 420), (200, 52, 40), 6, cv2.LINE_AA); cv2.circle(p.im, (X, P + 150), int(17 * v), (200, 52, 40), -1, cv2.LINE_AA)
        k = s._k = getattr(s, "_k", None) or T(sh["T"][0]["big"], "abril-fatface-400", 118); o = clamp((t - sh["T"][0]["at"]) * 9 + .3) if t >= sh["T"][0]["at"] else 0; put(p.im, k.a, A32(200, 52, 40), P + 360 - k.w / 2 - k.p, P + 560 - k.b, o); p.turn(-2 + w1).shade(16); p.draw(im, 400, 596 - 500 * (1 - out5((t - sh["t0"]) / .4)), 1, .86, .5, 14)


def put2(dst, pts, col, w): cv2.polylines(dst, [np.round(np.asarray(pts) * 16).astype(np.int32)], False, [float(c) for c in col], w, cv2.LINE_AA, 4)


# ================================================================ SPIRAL
VIO = ACCENT == "violet"; LEAF = A32(166, 226, 74) if not VIO else A32(176, 120, 255); MOSS = ((0, (222, 250, 180)), (.55, (166, 220, 106)), (1, (104, 160, 62))) if not VIO else ((0, (250, 238, 255)), (.55, (206, 170, 255)), (1, (142, 92, 246))); NIGHT = A32(20, 30, 62)


class Spiral(Style):
    """A ribbon of green light around the host, white glass cards, sparkle; captions as a cream pill over a light-and-italic line."""
    cam = "melt"; scenes = (3, 9, 14, 18, 21, 26, 29)
    def setup(s):
        s.low = np.clip((YY - 1300) / 620, 0, 1)[..., None]; s.vg = np.clip(1.05 - .6 * (((XX - 500) / 760) ** 2 + ((YY - 820) / 1150) ** 2), .22, 1)[..., None]; r = np.random.default_rng(8); s.sp = r.uniform(0, 1, (60, 5)); s.pt = dot_grid(22, 2.1) * (np.exp(-(((XX - 130) / 120) ** 2 + ((YY - 830) / 170) ** 2)) + np.exp(-(((XX - 930) / 130) ** 2 + ((YY - 300) / 160) ** 2)))
        u = (np.arange(W) % 46) / 46; rib = (.42 + .75 * np.sin(np.pi * u) ** 1.3).astype(np.float32)[None, :, None]; s.reed = rib; q = np.clip(radial(180, 380, 620, 820) + .7 * radial(620, 1000, 380, 520) + .35 * radial(960, 300, 260, 500), 0, 1.25)[..., None]; s.gr = (A32(5, 6, 9) + q * (A32(104, 158, 34) if not VIO else A32(112, 62, 196))) * rib
        b = np.hypot(*np.mgrid[-60:60, -60:60].astype(np.float32)); s.bub = (np.clip(56 - b, 0, 1) * (.12 + .6 * (b / 56) ** 5)).astype(np.float32); s.spr = np.zeros((41, 41), np.float32); yy, xx = np.mgrid[-20:21, -20:21]; s.spr = (np.exp(-(np.abs(xx) * np.abs(yy)) / 3.0) * np.exp(-np.hypot(xx, yy) / 6)).astype(np.float32)
        for sh in s.S:
            for e in sh["T"]: w = e["w"] = T(e["big"].rstrip(","), "playfair-display-700-italic", 330, -.015, width=930); e["ramp"] = w.ramp(*MOSS); e["rows"] = row(e["lead"], "dm-sans-400", 58, 540, 0, maxw=840, track=-.03); e["cp"] = s.cap(e)
            for e in sh["L"]: e["cp"] = s.cap(e)
        w, h = 900, 420; c = Patch(w, h, 46, A32(236, 238, 230)); c.im *= np.linspace(1.03, .86, h, dtype=np.float32)[:, None, None]; c.line(46, WHITE, .8, 3); s.card = c; s.it = [(a, T(tx, "dm-sans-500", 34, -.02)) for tx, a in CHECK["items"]]
        s.h1, s.h2 = T(CHECK.get("pre", ""), "dm-sans-400", 62, -.03), T(HEAD or "x", "playfair-display-700-italic", 74); s.cd = []; s.cc = next((x['cards'] for x in s.S if x.get('cards')), [('a', 0), ('b', 0)])
        for n_, ic, tx in (("01", "clock", s.cc[0][0]), ("02", "bolt", s.cc[1][0])): p = Patch(520, 250, 34, A32(232, 234, 226)); p.im *= np.linspace(1.04, .88, 250, dtype=np.float32)[:, None, None]; p.text(n_, "dm-sans-400", 62, 38, 88, NIGHT); p.text(tx, "dm-sans-500", 44, 38, 200, A32(70, 78, 98)); p.put(disc(38), WHITE, 408, 36); p.put(icon(ic, 42), NIGHT, 425, 53); s.cd.append(p.turn(-3 if n_ == "01" else 2.5).shade(20))
        s.cir = [Patch(118, 118, 59, A32(236, 238, 230)).put(icon("bolt", 58), NIGHT, 30, 30).shade(12), Patch(96, 96, 48, A32(236, 238, 230)).put(icon("check", 50), NIGHT, 23, 23).shade(12), Patch(80, 80, 40, A32(236, 238, 230)).put(icon("user", 44), NIGHT, 18, 18).shade(12)]
    def cap(s, e):
        """The caption under the chin: lead words on a cream pill, then the line's last word in light italic."""
        bf = [b for a, b in e["lead"] if a < e["at"]]; out = {}
        if bf: p, r = (bf[:-1], bf[-1:]) if len(bf) > 2 else (bf, []); out["pill"] = pill(" ".join(p), "dm-sans-500", 46, NIGHT, A32(246, 244, 230), h=92, track=-.03); out["t"] = e["lead"][0][0]; out["r"] = T(r[0], "dm-sans-300", 92, -.05) if r else None
        else: out["pill"] = None; out["r"] = None; out["t"] = e["at"]
        out["k"] = T(e["big"], "playfair-display-700-italic", 100, -.01, width=760); return out
    def ribbon(s, dst, t, t0):
        q = out3((t - t0) / .8); n = 360; u = np.linspace(0, 1, n); th = u * 4.2 * math.pi + t * 1.1; R = 640 + 60 * u; x = 500 + R * np.cos(th); y = 1330 - 700 * u + 90 * np.sin(th) + 60 * np.cos(th); d = np.sin(th); w = (26 + 26 * (d + 1)); h2, w2 = H // 2, W // 2; im, al = np.zeros((h2, w2, 3), np.float32), np.zeros((h2, w2), np.float32); N = max(2, int(n * q))
        for j in np.argsort(d[:N - 1]):
            J = min(j + 2, N - 1)
            pts = np.array([[x[j], y[j] - w[j] * .5], [x[J], y[J] - w[J] * .5], [x[J], y[J] + w[J] * .5], [x[j], y[j] + w[j] * .5]]) / 2; l = .30 + .70 * (d[j] + 1) / 2; c = (LEAF * l + A32(60, 60, 40) * max(0, d[j]) ** 3).tolist(); cv2.fillConvexPoly(im, (pts * 16).astype(np.int32), c, cv2.LINE_8, 4); cv2.fillConvexPoly(al, (pts * 16).astype(np.int32), .97, cv2.LINE_8, 4)
        im, al = cv2.GaussianBlur(im, (0, 0), 2.5), cv2.GaussianBlur(al, (0, 0), 2); gl = cv2.resize(cv2.GaussianBlur(cv2.resize(im, (w2 // 4, h2 // 4)), (0, 0), 9), (W, H)); a, big = cv2.resize(al, (W, H)), cv2.resize(im, (W, H)); dst[:] = px.rows(lambda r: cv2.add(px.mu(cv2.scaleAdd(gl[r], .8, dst[r]), 1 - a[r]), px.mu(big[r].copy(), cv2.min(a[r] * np.float32(1.2), 1.0))))
    def air(s, im, t, op=1.0):
        for j, (a, b, c, d, e) in enumerate(s.sp):
            x, y = a * W, (b * 1300 - t * 14 * (.4 + c)) % 1300 + 60; o = (.5 + .5 * math.sin(t * (1.5 + 2 * d) + e * 6.28)) ** 2 * op; k = s.spr if c > .6 else s.spr[12:29, 12:29]; put(im, k, WHITE, x - k.shape[0] / 2, y - k.shape[0] / 2, .85 * o, add=True)
            if j % 8 == 0: z = .35 + .55 * d; g = cv2.resize(s.bub, None, fx=z, fy=z); put(im, g, mix(LEAF, WHITE, .4), x, (y * 1.1) % 1500, .8 * op, add=True)
    def capdraw(s, im, e, t, y=1420):
        c = e["cp"]; end = e["end"]
        if t < c["t"] or t >= end: return
        if c["pill"]: v = pop(t, c["t"]); c["pill"].draw(im, 540, y - 70 + 20 * (1 - v), v, .92 + .08 * v, .4, 10)
        r, k = c["r"], c["k"]; W_ = k.w + (r.w + 24 if r else 0); x = 540 - W_ / 2; Y = y + 82
        if r: a = e["lead"][[b for a_, b in e["lead"] if a_ < e["at"]].__len__() - 1][0]; o = clamp((t - a) * FPS / 4 + .25) if t >= a else 0; put(im, r.blur(9), BLACK, x - r.p, Y - r.b, .7 * o); put(im, r.a, WHITE, x - r.p, Y - r.b + 12 * (1 - o), o); x += r.w + 24
        if t >= e["at"]:
            o = clamp((t - e["at"]) * FPS / 4 + .25); put(im, k.blur(10), BLACK, x - k.p, Y - k.b, .75 * o); put(im, k.a, WHITE, x - k.p, Y - k.b + 12 * (1 - o), o); v = out3((t - e["at"] - .12) / .25)
            if v > 0: X = np.linspace(x, x + k.w * v, 20); poly(im, np.stack([X, Y + 30 - 9 * np.sin(np.linspace(0, math.pi * v, 20))], 1), LEAF, 5)
    def draw(s, fg, m, bg, t, i, sh):
        k = sh["k"]; T_ = sh["T"]; chk = in_check(t)
        if sh.get("scene"): im = s.scene(t, sh)
        else:
            if not hasattr(s, "bk"): s.bk = radial(80, 900, 330, 360)[..., None] * (A32(14, 48, 34) if not VIO else A32(34, 14, 66)) + radial(900, 340, 330, 380)[..., None] * (A32(26, 48, 12) if not VIO else A32(40, 16, 72)) + s.pt[..., None] * LEAF * .5; s.vl = s.vg * (1 - .7 * s.low); s.vp = s.vg ** .5 * (1 - .72 * s.low)
            M = np.eye(3, dtype=np.float32) * .18 + np.float32(.10); im = px.rows(lambda r: cv2.add(px.mu(px.curve(cv2.transform(bg[r], M), .7), (.86, 1.0, 1.06) if not VIO else (.98, .90, 1.22), s.vl[r]), s.bk[r])); s.air(im, t)
            if chk or k % 3 != 1: s.ribbon(im, t, CHECK["t0"] if chk else sh["t0"] if k else -1)
            if chk: s.cards(im, t)
            else:
                for e in T_:
                    l = s.live(e, t); w = e["w"]; Y = sh["hair"] + .16 * w.top
                    if l: n, o = l; z = 1 - clamp(n / 7); put(im, w.blur(26), LEAF, 540 - w.w / 2 - w.p, Y - w.b, .35 * o, add=True); w.draw(im, 540 - w.w / 2, Y, e["ramp"], .95 * o, a=w.blur(16 * z) if z > .05 else None)
                if sh.get("prop") == "toggle": s.toggle(im, t, sh)
            rim = px.rim(m, 14) * np.clip((XX[:1] - 480) / 400, 0, 1); im = px.rows(lambda r: cv2.add(px.ov(im[r], m[r], px.mu(px.curve(fg[r], .62), s.vp[r])), px.mu(px.c3(rim[r]), .75, LEAF)))
            low1 = min([99] + [min([x["at"]] + [q[0] for q in x["lead"]]) for x in sh["L"]])
            for e in T_:
                if e.get("lead") and t < low1: s.capdraw(im, e, t)
            for e in sh["L"]: s.capdraw(im, e, t)
        return grain(camera(im, t, sh, "melt", .045), i, 2.4)
    def cards(s, im, t):
        q = out5((t - CHECK["t0"] - .1) / .5); p = Patch(0, 0, al=s.card.al, col=BLACK); p.im = s.card.im.copy(); put(p.im, s.h1.a, NIGHT, 44 - s.h1.p, 126 - s.h1.b, 1); v = clamp((t - HEAD_T) * 9 + .3) if t >= HEAD_T else 0; put(p.im, s.h2.a, NIGHT, 64 + s.h1.w - s.h2.p, 126 - s.h2.b, v)
        for j in range(3): put(p.im, disc(4), NIGHT, 816 + j * 14, 60, .6)
        for j, (a, kk) in enumerate(s.it): y = 172 + (j // 2) * 92; X = 40 + (j % 2) * 414; v = pop(t, a); put(p.im, rr(402, 82, 22), WHITE, X, y, .75 * v); put(p.im, disc(21), mix(A32(180, 186, 180), NIGHT, clamp((t - a - .15) * 7)), X + 16, y + 20, v); put(p.im, icon("check", 26), WHITE, X + 24, y + 28, v); put(p.im, kk.a, NIGHT, X + 70 - kk.p, y + 54 - kk.b, v)
        p.turn(1.6 - .8 * math.sin(t)).shade(22); p.draw(im, 520, 322 + 90 * (1 - q) + 6 * math.sin(t * 1.4), .95 * q)
        for c, x, y, a in ((s.cir[0], 890, 760, CHECK["t0"] + .25), (s.cir[2], 150, 800, CHECK["t0"] + .6), (s.cir[1], 960, 960, CHECK["t0"] + 1.5)): v = pop(t, a); c.draw(im, x, y + 8 * math.sin(t * 1.7 + x), v, .6 + .4 * v)
        poly(im, [(915 + 40 * math.sin(u * 2.6), 825 + 85 * u) for u in np.linspace(0, 1, 16)], WHITE, 2, .35 * q)
    def toggle(s, im, t, sh):
        q = pop(t, sh["T"][0]["at"] - .9); v = out5((t - sh["T"][0]["at"]) / .25) if t >= sh["T"][0]["at"] else 0; w, h, x, y = 250, 116, 775, 770; c = mix(A32(30, 38, 30), A32(226, 60, 62), v); put(im, soft(np.pad(rr(w, h, 58), 50), 18), c, x - 50, y - 50, .5 * v, add=True); put(im, rr(w, h, 58), c, x, y, q); put(im, rr(w, h, 58, line=3), WHITE, x, y, .35 * q); d = disc(46); X = x + w - 104 - (w - 116) * v; put(im, d, WHITE, X, y + 12, q); put(im, icon("x", 52), A32(200, 40, 44), X + 20, y + 32, v)
    def scene(s, t, sh):
        im = s.gr * (1 + .12 * math.sin(t * 1.3)); s.air(im, t, .6); u = np.linspace(0, 1, 60) * out3((t - sh["t0"]) / .9); pts = np.stack([120 + 800 * u + 150 * np.sin(u * 9), 1130 - 900 * u + 60 * np.cos(u * 7)], 1)
        poly(im, pts, mix(LEAF, WHITE, .45), 7, 1, glow=12)
        if sh.get("cards"):
            for p, y, x, a in ((s.cd[0], 840, 500, s.cc[0][1]), (s.cd[1], 500, 570, s.cc[1][1])): v = pop(t, a, .35); p.draw(im, x, y + 80 * (1 - v) + 6 * math.sin(t * 1.8 + x), v, .9 + .1 * v)
        else:
            for e in sh["T"]:
                l = s.live(e, t); w = e["w"]
                if l: n, o = l; w.draw(im, 540 - w.w / 2, 760, w.ramp((0, (255, 255, 255)), (1, (206, 240, 170))), o)
        for e in sh["T"]: s.capdraw(im, e, t, 1240 if sh.get("cards") else 1100)
        return im
