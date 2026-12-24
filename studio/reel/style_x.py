"""Any style, from a description: what reader.py saw in a reference reel, turned into a renderer. Nothing here knows a style's name."""
import json, os
from styles_d import *
from styles_b import Collage
SP = proj.P["SPEC"]; M_ = SP.get("measured", {}); yes = lambda v: v is True or str(v).lower() == "true"
rgb = lambda h, d=(255, 255, 255): A32(*[int(h[i:i + 2], 16) for i in (1, 3, 5)]) if isinstance(h, str) and re.match(r"^#[0-9a-fA-F]{6}$", h) else A32(*d)
FONT = dict(grotesk_heavy=("inter-tight-800", -.045, 1.0), grotesk_black_italic=("inter-tight-900i", -.05, 1.0), grotesk_light=("inter-tight-400", -.045, 1.0), condensed=("league-gothic-400", .008, 1.3), wide=("syne-800", -.045, .92), serif_italic=("playfair-display-700-italic", -.015, 1.0), serif_fat=("abril-fatface-400", -.02, 1.0), script=("kaushan-script-400", 0, 1.0), handwritten=("caveat-brush-400", 0, 1.1), typewriter=("special-elite-400", 0, .85), mono=("space-grotesk-600", -.02, .9))
SMALL = dict(FONT, grotesk_heavy=("inter-tight-600", -.03, 1.0), grotesk_black_italic=("inter-tight-600i", -.035, 1.0), wide=("inter-tight-600", -.035, 1.0), serif_italic=("instrument-serif-400-italic", 0, 1.18), serif_fat=("cormorant-garamond-700", 0, 1.1), condensed=("league-gothic-400", .02, 1.12))
lum = lambda c: float(np.dot(np.asarray(c, np.float32) / 255, (.299, .587, .114)))
def readable(c, back, gap=.30):
    """The colour, pushed lighter or darker until it can be read on what is behind it."""
    d = lum(c) - back; to = WHITE if (back < .5) else BLACK
    if abs(d) >= gap: return c
    for q in np.linspace(.1, 1, 10):
        x = mix(c, to, float(q))
        if abs(lum(x) - back) >= gap: return x
    return to
CASE = lambda s, k: s.upper() if k == "upper" else s if k == "as_is" else " ".join(x if (len(x) > 1 and x.isupper()) or x == "I" or any(ch.isdigit() for ch in x) else x.lower() for x in s.split())


class Custom(Style):
    def setup(s):
        B, P, G, L, C, Z = [SP.get(k) or {} for k in ("background", "person", "big", "lead", "captions", "scenes")]; s.B, s.P, s.G, s.L, s.C, s.Z = B, P, G, L, C, Z; s.ex = set(SP.get("extras") or []); s.kind = B.get("kind", "room_graded"); s.light = float(M_.get("light", .4)); cs = [rgb(x) for x in (B.get("colors") or [])[:2]] or [A32(20, 22, 26)]; s.c0, s.c1 = cs[0], cs[-1]
        s.back = {"white_studio": .92, "paper": .85}.get(s.kind, lum(mix(s.c0, s.c1, .5)) if s.kind in ("solid", "gradient", "pattern") else s.light); s.dark = s.back < .5
        s.low = np.clip((YY - 1380) / 540, 0, 1)[..., None]; s.vg = np.clip(1.06 - .5 * (((XX - 500) / 860) ** 2 + ((YY - 860) / 1240) ** 2), .32, 1)[..., None]; s.plate = s.make_plate(); s.tex = dict(dots=dot_grid(20, 1.9), grid=np.maximum(((XX % 54) < 1.6), ((YY % 54) < 1.6)).astype(np.float32)).get(B.get("texture")); s.paper = (noise(1.0, 3) * 2.4 + noise(9, 4) * 2.0)[..., None] if B.get("texture") == "paper" or s.kind == "paper" else None
        g = rgb(G.get("color")); s.col = readable(g, s.back, .24); g2 = G.get("color2"); s.col2 = rgb(g2) if g2 else None; s.eff = G.get("effect", "none"); s.enter = G.get("enter", "blur"); s.place = {"side": "behind_head"}.get(G.get("place"), G.get("place", "behind_head")); f, tr, k = FONT.get(G.get("font"), FONT["grotesk_heavy"]); sz = int({"huge": 320, "large": 260, "medium": 210}.get(G.get("size"), 300) * k)
        if s.kind == 'pattern': cand = [g] + [rgb(x[0]) for x in M_.get('accents', [])] + [A32(244, 234, 206), A32(18, 16, 14)]; far = lambda c: min(float(np.sqrt(((c - b) ** 2).sum())) + 160 * abs(lum(c) - lum(b)) for b in (s.c0, s.c1)); s.col = max(cand, key=far)            # on a busy pattern: whichever of the reference's colours stands out
        acc = [rgb(x[0]) for x in M_.get("accents", [])]; s.alt = next((a for a in acc if np.abs(a - g).sum() > 150), WHITE if s.dark else BLACK); s.edge = s.alt if s.eff == "thin_edge" else None
        s.lcol = readable(rgb(L.get("color"), (255, 255, 255) if s.dark else (20, 20, 24)), s.back, .42); lf, lt, lk = SMALL.get(L.get("font"), SMALL["grotesk_light"]); s.cf, s.ct, s.ck = SMALL.get(C.get("font"), SMALL["grotesk_heavy"]); s.kf = SMALL.get(C.get("key_font"), (s.cf, s.ct, s.ck)); s.box = C.get("box", "none"); s.bcol = rgb(C.get("box_color"), (12, 14, 18)); on = lum(s.bcol) if s.box != "none" else .16
        s.ccol = readable(rgb(C.get("color")), on, .45); s.kcol = readable(rgb(C.get("key_color")) if C.get("key_color") else (g if lum(g) > .25 else s.ccol), on, .34)
        for sh in s.S:
            for e in sh["T"]: e["lines"] = s.lines(e["big"].rstrip(","), f, sz, tr, 950, G.get("case")); e["rows"] = row([(a, CASE(b, L.get("case"))) for a, b in e["lead"]], lf, int(60 * lk), 540, 0, maxw=880, track=lt)
            for e in sh["T"]:                                                          # it all has to fit between the head and the top of the phone's screen
                for _ in range(8):
                    L_ = e["lines"]; up = max([0] + [q[3] for q in e["rows"]]) - min([0] + [q[3] for q in e["rows"]]); high = s.basey(sh, e) - L_[0].top * (1 + 1.18 * (len(L_) - 1)) - (36 + up + 62 if e["rows"] else 0)
                    if high >= 118 or sh.get("scene"): break
                    z = int(L_[0].size * .92); e["lines"] = [s.word(T(k.text, f, z, tr), f, tr) for k in L_]
            for e in sh["L"]: e["lines"] = s.lines(e["big"], f, int(sz * .62), tr, 860, G.get("case"))[:2]; e["rows"] = row([(a, CASE(b, L.get("case"))) for a, b in e["lead"]], lf, int(56 * lk), 540, 1452, maxw=830, track=lt)
            r = sh.get("rest"); sh["cap"] = s.cap(r, sh) if r else []
        if not yes(L.get("use")):
            for sh in s.S:
                for e in sh["T"]: sh["cap"] = s.cap(e["lead"], sh) + sh["cap"]; e["rows"] = []
        s.sheet = None; s.cut_ = SP.get("cut", "whip_x"); s.rad = Radar(500, 520, 480) if "radar" in s.ex else Gauge(500, 560, 340) if "ticks" in s.ex else None; s.cl = [Collage.cloud(s, j) for j in range(3)] if "clouds" in s.ex else []; s.R = np.hypot(XX - 510, YY - 900); yy, xx = np.mgrid[0:H, 0:W]; s.dr = np.hypot((xx % 20) - 9.5, (yy % 20) - 9.5).astype(np.float32); s.setlist(f, tr)
    def lines(s, tx, f, sz, tr, width, case):
        """One line, or two of about the same length when one would come out small."""
        tx = CASE(tx, case); a = T(tx, f, sz, tr, width=width); ws = tx.split()
        if a.size > sz * .62 or len(ws) < 2: return [s.word(a, f, tr)]
        j = min(range(1, len(ws)), key=lambda j: max(len(" ".join(ws[:j])), len(" ".join(ws[j:])))); x, y = " ".join(ws[:j]), " ".join(ws[j:]); z = min(T(x, f, int(sz * .84), tr, width=width).size, T(y, f, int(sz * .84), tr, width=width).size); return [s.word(T(x, f, z, tr), f, tr), s.word(T(y, f, z, tr), f, tr)]
    def word(s, k, f, tr):
        k.lt = None
        if s.enter == "letters": k.lt = Letters(k.text, f, k.size, tr, step=min(.05, .5 / max(1, len(k.text))))
        if s.G.get("fill") == "outline": k.a = outline(k.text, k.f, tr * k.size, 4)[0]
        return k
    def cap(s, ws, sh):
        """Running words: a few at a time, the strong one in its own colour."""
        out, cur = [], []; n = int(s.C.get("words") or 3); n = min(5, max(2, n)); end = sh["t1"]
        for i, (t, w) in enumerate(ws):
            cur.append((t, w)); nx = ws[i + 1][0] if i + 1 < len(ws) else end
            if len(cur) >= n or len(" ".join(b for _, b in cur)) > 20 or i == len(ws) - 1:
                q = max(range(len(cur)), key=lambda j: len(norm(cur[j][1]))) if s.C.get("key_color") or s.C.get("key_font") else -1; ks = []
                for j, (a, b) in enumerate(cur): f, tr, k = s.kf if j == q else (s.cf, s.ct, s.ck); ks.append((a, T(CASE(b, s.C.get("case")), f, int(68 * k), tr, pad=36), j == q))
                x = 540 - (sum(k.w for _, k, _ in ks) + 17 * (len(ks) - 1)) / 2; L = []
                for a, k, z in ks: L.append((a, k, x, z)); x += k.w + 17
                out.append((cur[0][0], nx, L)); cur = []
        return out
    # -------------------------------------------------------------- behind the person
    def make_plate(s):
        k = s.kind
        if k == "white_studio": return np.clip(A32(238, 236, 242) - (np.clip((YY - 1250) / 900, 0, 1) ** 1.4)[..., None] * 34 + radial(520, 620, 640, 760)[..., None] * 13, 0, 255)
        if k == "paper": return np.ones((H, W, 3), np.float32) * (s.c0 if lum(s.c0) > .5 else A32(242, 235, 224))
        if k == "solid": return s.c0 * (1 + .14 * radial(520, 640, 560, 700)[..., None]) * (.72 + .28 * s.vg)
        if k == "gradient": g = np.clip(radial(520, 620, 640, 860), 0, 1)[..., None]; a, b = sorted((s.c0, s.c1), key=lum); return mix(a, b, g)
    def behind(s, bg, t, sh):
        k = s.kind; tq = math.floor(t * 12) / 12 if yes(SP.get("step12fps")) or k == "pattern" else t
        if s.plate is not None: im = s.plate.copy()
        elif k == "pattern":
            x, y = XX - 540, YY - 820; A = lambda v, w: np.clip((np.abs((v % 1) - .5) - .25) * w + .5, 0, 1)[..., None]; p = s.B.get("pattern"); a, b = (s.c0, s.c1) if sh["k"] % 2 else (s.c1, mix(s.c0, WHITE, .1)); b = b if np.abs(a - b).sum() > 90 else mix(a, WHITE, .7); p = (p if p not in (None, "none") else "burst") if sh["k"] % 3 else "solid"
            if p == "rings": im = mix(a, b, A(np.hypot(x, y) / 132 - tq * .55, 60))
            elif p == "burst": im = mix(a, b, A(np.arctan2(y, x) / 6.28318 * 22 + tq * .35, np.maximum(4, np.hypot(x, y) * .14)))
            elif p == "checker": q = lambda w: np.clip((np.abs((w % 2) - 1) - .5) * 60 + .5, 0, 1); u, v = q(x / 128 + tq * .25), q(y / 128); im = mix(a, b, (u * (1 - v) + v * (1 - u))[..., None])
            elif p == "stripes": im = mix(a, b, A((y + x * .45) / 210 + tq * .4, 90))
            else: im = a * (1 + .14 * radial(540, 760, 560, 640)[..., None])
            im = im * (.55 + .45 * s.vg)
        else:
            l = cv2.GaussianBlur(bg.mean(2), (0, 0), 3 if s.B.get("texture") != "haze" else 5)[..., None] / 255; mean = max(.03, float(l.mean())); want = s.light * (.9 if s.dark else 1.0); g = np.log(np.clip(want, .05, .92)) / np.log(np.clip(mean, .05, .92))
            if k == "room": im = 255 * np.clip(bg / 255, 0, 1) ** np.clip(g, .7, 1.6)
            else:
                v = np.clip(l, 0.002, 1) ** np.clip(g, .4, 3.2); a, b = sorted((s.c0, s.c1), key=lum); a, b = (a * .8, mix(b, WHITE, .12)) if s.dark else (a, mix(b, WHITE, .75)); q = np.clip((v - .05) / .8, 0, 1); im = mix(a, b, q)
                if s.B.get("texture") == "haze" and not s.dark: im = mix(im, mix(b, WHITE, .3), .45 * np.clip(radial(180, 200, 800, 900)[..., None] + .25, 0, 1))
                if k == "room_dark" and s.dark: im = im * .62
            im = im * s.vg if s.dark else im * (.9 + .1 * s.vg)
        if s.tex is not None: im += s.tex[..., None] * (20 if s.dark else -16)
        if s.paper is not None: im += s.paper
        return im
    def grade(s, f):
        k = s.P.get("grade", "natural"); d = dict(natural=(1.0, .72, 1.0, (1.01, 1, .98)), warm=(1.0, .75, 1.05, (1.10, .98, .82)), cool=(.98, .75, .92, (.94, 1, 1.09)), dark=(.72, .85, .92, (1, 1, 1)), bw=(1.0, .8, .03, (1, 1, 1)), punchy=(1.04, .85, 1.22, (1.02, 1, .97))).get(k, (1, .72, 1, (1, 1, 1))); return sat(curve(f * d[0], d[1]), d[2]) * A32(*d[3])
    # -------------------------------------------------------------- words
    def paint(s, im, k, x, y, n, dt, op, col, light=1.0):
        """One line of big type at a baseline, on its way in or settled."""
        a, dx, dy = k.a, 0, 0; e = s.enter; q = out5((n + 1) / 7); ramp = None
        if s.eff == "metal": ramp = k.ramp((0, (252, 253, 255)), (.42, (178, 186, 194)), (.52, (240, 244, 248)), (1, (150, 158, 168)))
        elif s.col2 is not None and light == 1: g = hgrad(k.a.shape[1], *sorted((col, s.col2), key=lum)); ramp = g
        c = ramp if ramp is not None else col
        if e == "letters" and k.lt is not None and dt < k.lt.done: k.lt.draw(im, x, y, dt + .03, col, mix(col, WHITE if not s.dark else BLACK, .5), s.edge, op); return
        if n < 8:
            if e == "slide": dx = (1 - q) * 700 * (1 if x % 2 < 1 else -1); a = streak(a, 220 * (1 - q)) if n < 5 else a
            elif e == "rise": a = k.rise(q)
            elif e == "pop" : z = 1 + .22 * (1 - out3((n + 1) / 5)); h, w = a.shape; a = cv2.warpAffine(a, cv2.getRotationMatrix2D((w / 2, k.b - k.top / 2), 0, z), (w, h))
            elif e == "blur" and n < 6: a = k.blur(1 + 15 * (1 - n / 6)); dy = 14 * (1 - q)
            op *= clamp((n + 1.5) / 3)
        X, Y = x + dx - k.p, y + dy - k.b
        if s.eff == "glow":
            hot = math.exp(-n / 6); put(im, soft(a, 30) if n < 8 else k.blur(30), col, X, Y, op * (.34 + .5 * hot), True); put(im, soft(a, 9) if n < 8 else k.blur(9), col, X, Y, op * (.28 + .5 * hot), True)
            if round(n) in (7, 8, 11): op *= .5
        elif s.eff == "hard_shadow": [put(im, a, mix(col, BLACK, .82) if lum(col) > .16 else s.alt, X + j, Y + j, op) for j in (4, 8, 12)]
        elif s.edge is not None: put(im, a, s.edge, X + 5, Y + 5, op)
        else: put(im, k.blur(14), BLACK if s.dark else WHITE, X, Y + 6, op * .4)
        put(im, a, c, X, Y, op)
    def big(s, im, e, t, sh, front=False):
        if t < e["at"] - .02 or t >= e["end"]: return
        n = max(0, (t - e["at"]) * FPS); L = e["lines"]; o = clamp((e["end"] - t) * FPS / 3) if e.get("out") else 1; look = e.get("look"); col = {"dull": mix(s.col, A32(140, 140, 144), .85), "alert": A32(240, 40, 44) if np.abs(s.col - A32(240, 40, 44)).sum() > 200 else s.col}.get(look, s.col); y = s.basey(sh, e)
        for j, k in enumerate(reversed(L)): s.paint(im, k, 540 - k.w / 2, y, n, t - e["at"], o, col); y -= L[0].top * 1.18
        if look == "strike": q = out3((t - e["at"] - .16) / .16); k = max(L, key=lambda k: k.w); yy = int(s.basey(sh, e) - .36 * L[-1].top); q > 0 and cv2.rectangle(im, (int(540 - k.w / 2 - 14), yy - 8), (int(540 - k.w / 2 - 14 + (k.w + 28) * q), yy + 8), (240, 60, 50), -1, cv2.LINE_AA)
    def basey(s, sh, e): k = e["lines"][-1]; return {"behind_head": sh["hair"] + (.20 if len(e["lines"]) == 1 else .10) * k.top, "above": sh["hair"] - 26, "center": 1200, "chest": 1540}.get(s.place, sh["hair"] + .2 * k.top) if not sh.get("scene") else 900 + k.top * .5
    def leadup(s, im, e, t, sh, col):
        L = e["lines"]; top = s.basey(sh, e) - L[0].top - (len(L) - 1) * L[0].top * 1.18 - 36
        for tw, k, x, yy in e["rows"]:
            if tw <= t < e["end"]: v = clamp((t - tw) * FPS / 4 + .25); s.dark and put(im, k.blur(7), BLACK, x - k.p, top + yy - k.b, .5 * v); put(im, k.a, col, x - k.p, top + yy + 12 * (1 - v) - k.b, v)
    def chest(s, im, e, t):
        t1 = min([e["at"]] + [q[0] for q in e["lead"]])
        if not t1 <= t < e["end"]: return
        s.veil(im, 1500, 190, .62 * clamp((t - t1) * 6)); col = readable(s.col, .10, .42); L0 = e['lines']; up = 1600 - sum(k.top * 1.2 for k in L0[1:]) - L0[0].top - 30 - 1452
        for tw, k, x, yy in e["rows"]:
            if t >= tw: v = clamp((t - tw) * FPS / 4 + .25); put(im, k.blur(6), BLACK, x - k.p, yy + up - k.b, .6 * v); put(im, k.a, readable(s.lcol, .10, .74), x - k.p, yy + up - k.b + 12 * (1 - v), v)
        if t >= e["at"]:
            n = (t - e["at"]) * FPS; y = 1600; L = e["lines"][-1:] if len(e["lines"]) == 1 else e["lines"]
            for k in reversed(L):
                if s.G.get("chest_word") == "outline": a = outline(k.text, k.f, 0 if k.size < 1 else FONT.get(s.G.get("font"), FONT["grotesk_heavy"])[1] * k.size, 4)[0]; put(im, soft(a, 9), col, 540 - k.w / 2 - k.p, y - k.b, .5, True); put(im, a, col, 540 - k.w / 2 - k.p, y - k.b, clamp((n + 1) / 3))
                else: s.paint(im, k, 540 - k.w / 2, y, n, t - e["at"], 1, col, .5)
                y -= k.top * 1.2
    def running(s, im, sh, t):
        y = {"center": 1230, "chest": 1400, "lower": 1560}.get(s.C.get("place"), 1430); y = min(y, 1545)
        if any(min([e["at"]] + [q[0] for q in e["lead"]]) <= t for e in sh["L"]): y = 1735
        for a, b, L in sh["cap"]:
            if not a <= t < b: continue
            on = [w for w in L if t >= w[0]]; x0, x1 = L[0][2] - 32, L[-1][2] + L[-1][1].w + 32
            if s.box == "none": s.veil(im, y - 20, 70, .34)
            elif s.box == "paper": al, core, P = torn(int(x1 - x0), 100, int(a * 10) % 99, 6); p = Patch(0, 0, al=al, col=WHITE); put(p.im, core, s.bcol, 0, 0); p.shade(9).draw(im, 540, y - 22, 1, 1, .35, 8)
            else: h = 112; put(im, rr(int(x1 - x0), h, h // 2 if s.box == "pill" else 24), s.bcol, x0, y - 22 - h / 2, .82 if s.box == "dark_glass" else 1)
            for tw, k, x, z in on:
                v = clamp((t - tw) * FPS / 3 + .34); c = s.kcol if z else s.ccol
                if z and "highlight" in s.ex and s.box == "none": put(im, rr(int(k.w + 28), 88, 12), s.kcol, x - 14, y - 66, .95 * v); c = WHITE if lum(s.kcol) < .55 else A32(18, 20, 24)
                elif s.box == "none": put(im, k.blur(8), BLACK, x - k.p, y - k.b, .7 * v)
                put(im, k.a, c, x - k.p, y - k.b + 10 * (1 - v), v)
                if z and "underline" in s.ex: q = out3((t - tw - .08) / .25); q > 0 and poly(im, [(x, y + 20), (x + k.w * q, y + 16)], s.kcol, 6)
    # -------------------------------------------------------------- scenes
    def setlist(s, f, tr):
        K = s.Z.get("kinds") or []; s.lk = next((k for k in ("note_window", "blueprint", "paper_cards", "phone_frame", "list_card", "photo_card") if k in K), "list_card"); s.sbg = rgb(s.Z.get("bg"), tuple(s.c0)); s.ink = s.G.get("color"); s.ink = rgb(s.ink)
        if not CHECK["items"]: return
        lt = s.lk in ("note_window",) or (s.lk != "blueprint" and not s.dark); s.pcol = A32(247, 246, 243) if lt else A32(26, 28, 32); s.pin = A32(22, 24, 28) if lt else A32(244, 245, 248); b = lum(s.pcol); s.pacc = readable(s.ink, b, .3); w, h = 920, 1360
        if s.lk == "blueprint": s.pcol = s.sbg; s.pin = readable(WHITE, lum(s.sbg)); s.pacc = readable(s.alt, lum(s.sbg))
        if s.lk == "paper_cards": al, core, P = torn(w, h, 5, 10); p = Patch(0, 0, al=al, col=WHITE); put(p.im, core, s.pcol, 0, 0); s.o = P
        else: p = Patch(w, h, 34, s.pcol); s.o = 0; p.line(34, mix(s.pcol, s.pin, .3), .6, 3 if s.lk != "blueprint" else 5)
        if s.lk == "note_window": [p.put(disc(14), A32(*c), 38 + j * 44, 34) for j, c in enumerate(((255, 95, 87), (254, 188, 46), (40, 200, 64)))]
        elif s.lk == "phone_frame": p.put(rr(170, 40, 20), s.pacc, w / 2 - 85, 30)
        s.pan = p.shade(30); s.hw = T(CASE(HEAD, s.G.get("case")) or "X", f, 190, tr, width=780) if HEAD else None; s.hl = row([(a, b) for a, b in CHECK["lead"]], "inter-tight-400", 54, 70, 170, "l", 780, track=-.04, up=False); lh = 190 + (62 if s.hl and max(q[3] for q in s.hl) > 175 else 0) if s.hl else 120; s.hy = lh + (s.hw.top + 34 if s.hw else 0); s.its = [(a, T(b, "inter-tight-600" if s.lk != "paper_cards" else "caveat-brush-400", 60, -.03, width=700)) for b, a in CHECK["items"]]
    def listing(s, fg, m, bg, t):
        t0 = CHECK["t0"]; p = Patch(0, 0, al=s.pan.al, col=BLACK); p.im = s.pan.im.copy(); p.sh, p.k = s.pan.sh, s.pan.k; o = s.o; b = s.sbg if np.abs(s.sbg - s.pcol).sum() > 80 else mix(s.sbg, s.ink, .28); im = np.ones((H, W, 3), np.float32) * b * (.80 + .28 * radial(540, 760, 760, 1000)[..., None])
        if s.lk == "blueprint": im += np.maximum(((XX % 60) < 2), ((YY % 60) < 2))[..., None] * 9
        for tw, k, x, y in s.hl:
            if t >= tw: put(p.im, k.a, s.pin, o + x - k.p, o + y - k.b, clamp((t - tw) * 8 + .2))
        if s.hw and t >= HEAD_T: put(p.im, s.hw.rise(out5((t - HEAD_T) / .3 + .1)), s.pacc, o + 66 - s.hw.p, o + s.hy - s.hw.b)
        for j, (a, k) in enumerate(s.its):
            y = s.hy + 120 + j * 112; put(p.im, rr(52, 52, 26, line=3), mix(s.pcol, s.pin, .35), o + 70, o + y - 44)
            if t >= a: v = out5((t - a) / .25 + .1); put(p.im, disc(26), s.pacc, o + 70, o + y - 44, v); put(p.im, icon("check", 34, 5), s.pcol, o + 79, o + y - 35, v); put(p.im, k.a, s.pin, o + 150 + 24 * (1 - v) - k.p, o + y - k.b, v)
        c = np.clip(s.grade(bg * (1 - m[..., None]) * .8 + fg), 0, 255)[430:430 + 760, 90:90 + 900]; ph = 1360 - 60 - (s.hy + 120 + len(s.its) * 112 - 20)
        if ph > 230: ph = min(ph, 480); pw = int(min(780, ph * 900 / 760 * 1.25)); q = c[:int(900 * ph / pw)] if 900 * ph / pw < 760 else c; put(p.im, rr(pw, ph, 18), cv2.resize(q, (pw, ph), interpolation=cv2.INTER_AREA), o + 70, o + 1360 - 60 - ph, out5((t - t0) / .4))
        u = clamp((t - t0) / max(3, CHECK["t1"] - t0)); g = out5((t - t0 + .05) / .45); p.turn(-1.4 + 1.6 * u); p.sh = s.pan.sh; p.draw(im, 540, 930 + 240 * (1 - g) - 16 * u, 1, 1, .5, 24); return im
    def draw(s, fg, m, bg, t, i, sh):
        chk = in_check(t); k = sh["k"]; whip = k and sh["t0"] in WHIP; a = m[..., None]
        if chk: im = s.listing(fg, m, bg, t)
        elif sh.get("scene"):
            blk = "black_word" in (s.Z.get("kinds") or []) and "full_screen_word" not in (s.Z.get("kinds") or []); b = A32(4, 4, 5) if blk else s.sbg; im = np.ones((H, W, 3), np.float32) * b * (.82 + .3 * radial(540, 820, 700, 900)[..., None]); keep = s.col, s.dark; s.col = readable(WHITE if blk else s.ink, lum(b), .34); s.dark = lum(b) < .5
            for e in sh["T"]: s.big(im, e, t, sh); s.leadup(im, e, t, sh, readable(s.lcol, lum(b), .45))
            s.col, s.dark = keep
        else:
            im = s.behind(bg, t, sh); tr = s.P.get("treatment", "full"); p = s.grade(fg)
            if s.rad is not None: s.rad.draw(im, t, sh["t0"], .7, **({"col": WHITE if s.dark else -A32(150, 150, 150)}))
            for j, c in enumerate(s.cl): c.draw(im, (190, 900, 820)[j] + (t * (9, -12, 7)[j]) % 120 - 60, (610, 780, 330)[j], .9, (.9, .8, .62)[j], .3, 10)
            if "halftone" in s.ex and whip: Redline.ripple.__get__(s)(im, t, sh["t0"]) if False else s.ripple(im, t, sh["t0"])
            if "bubbles" in s.ex: [put(im, rr(70, 70, 35, line=3), WHITE if s.dark else s.col, 60 + (j * 397) % 940, (1500 - t * (30 + 9 * j) + j * 311) % 1500, .3) for j in range(7)]
            if s.place in ("behind_head", "above"): [s.big(im, e, t, sh) for e in sh["T"]]
            if tr in ("photo_card", "circle"):
                c = np.clip(s.grade(bg * (1 - a) * .85 + fg), 0, 255)[430:1330, 120:920]; w_, h_ = (760, 855) if tr == "photo_card" else (760, 760); q = Patch(w_, h_, 34 if tr == "photo_card" else 380, WHITE); q.im = cv2.resize(c[:int(800 * h_ / w_)], (w_, h_), interpolation=cv2.INTER_AREA).astype(np.float32); q.line(34 if tr == "photo_card" else 380, WHITE, 1, 8); q.turn((-2, 2)[k % 2] if tr == "photo_card" else 0).shade(24).draw(im, 540, 1050, 1, 1, .4, 18)
            else:
                if tr == "cutout_white_edge": e_ = cv2.dilate(cv2.resize(np.clip(m * 1.4 - .2, 0, 1), (W // 2, H // 2)), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))); e_ = np.clip((cv2.resize(cv2.GaussianBlur(e_, (0, 0), 2.2), (W, H)) - .5) * 5 + .5, 0, 1); over(im, A32(252, 248, 238) * np.ones((1, 1, 3), np.float32), e_)
                elif s.kind in ("white_studio", "solid", "paper", "pattern"): sd = cv2.resize(cv2.GaussianBlur(cv2.resize(m, (W // 8, H // 8)), (0, 0), 6), (W, H)); im *= (1 - .26 * np.roll(sd, 20, 0) * (1 - m) * (YY > 40))[..., None]
                f = 1 - (.55 if s.dark else .28) * s.low; im = im * (1 - a) + p * f * (s.vg ** .5 if s.dark else 1)
                if s.P.get("rim"): im += np.clip(m - cv2.GaussianBlur(m, (0, 0), 12), 0, 1)[..., None] * rgb(s.P["rim"]) * .6
            for e in sh["T"]:
                if s.place not in ("behind_head", "above"): s.big(im, e, t, sh, True)
                s.leadup(im, e, t, sh, s.lcol)
                if "pixels" in s.ex: s.pixels(im, t, e["at"] - .05, 540, s.basey(sh, e) - 90, k * 7)
            for e in sh["L"]: s.chest(im, e, t)
        if not chk: s.running(im, sh, t)
        if "light_streaks" in s.ex and sh["t1"] in WHIP and k % 3 == 1: s.beam(im, t, sh["t1"] - .3)
        im = s.move(im, t, sh)
        if "letterbox" in s.ex: im[:200] = im[-200:] = 8
        return grain(im, i, 1.4 + 2.2 * clamp(float(M_.get("grain", 1)) / 4) + (2 if "film_grain" in s.ex else 0))
    def pixels(s, im, t, at, cx, cy, seed):
        n = int((t - at) * FPS / 2)
        if not 0 <= n < 7: return
        r = np.random.default_rng(seed * 31 + n); S = 38
        for _ in range(3):
            gx, gy = int((cx + r.integers(-460, 460)) // S), int((cy + r.integers(-190, 120)) // S)
            for _ in range(6): x, y = (gx + int(r.integers(0, 4))) * S, (gy + int(r.integers(0, 3))) * S; o = float(r.uniform(.12, .85)) * (1 - n / 7); q = im[max(0, y):max(0, y + S), max(0, x):max(0, x + S)]; q[:] = mix(q, s.col, o)
    def ripple(s, im, t, at, d=.62):
        q = (t - at) / d
        if 0 <= q < 1: ring = np.exp(-((s.R - 100 - 1250 * out3(q)) / 170) ** 2) * (1 - q); im[:] = mix(im, s.col, (np.clip(9.4 * ring + .6 - s.dr, 0, 1) * (ring > .06) * .8)[..., None])
    def beam(s, im, t, at, d=.42):
        q = (t - at) / d
        if 0 <= q < 1: u = np.linspace(max(0, q * 1.5 - .5), min(1, q * 1.5), 40); [poly(im, np.stack([520 + 250 * np.sin(u * 7 + ph) * (1 - .3 * u), 1980 - 2100 * u], 1), c, w, .95, glow=14) for ph, c, w in ((0, s.col, 15), (1.2, WHITE, 7))]
    def move(s, im, t, sh):
        c = s.cut_; push = {"calm": .03, "medium": .045, "fast": .06}.get(SP.get("motion"), .045)
        if c == "flash": im = Cobalt.bloom(s, im, t, sh); return camera(im, t, sh, "none", push)
        if c == "paper":
            im = camera(im, t, sh, "none", push); r = (sh["t1"] - t) * FPS; n = (t - sh["t0"]) * FPS; x = W * (r / 5) ** 1.2 - 40 if sh["t1"] in WHIP and r < 5 else -(W + 160) * ((n + .6) / 6) ** 1.3 if sh["k"] and sh["t0"] in WHIP and n < 6 else None
            if x is not None:
                if s.sheet is None: al, core, P = torn(W + 90, H + 160, 91, 16, "lr"); s.sheet = Patch(0, 0, al=al, col=WHITE); put(s.sheet.im, core, mix(s.c1, A32(228, 218, 200), .7), 0, 0); s.sheet.shade(24)
                s.sheet.draw(im, x + W / 2 + 40, H / 2, 1, 1, .5, 0)
            return im
        return camera(im, t, sh, {"whip_x": "whipx", "whip_y": "vert", "blur": "melt", "zoom": "stamp", "cut": "none"}.get(c, "whipx"), push)
