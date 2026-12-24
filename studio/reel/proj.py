"""The plan being drawn. work.py puts it here (load) before the styles are imported; the styles only read it.

A plan is plain JSON made by studio/reelplan.py: SHOTS (what is on screen), CUTS (when shots change), END, WORDS, and the
person's own choices (TWEAK: colour and font). Nothing in it is ever run as code."""
import os
from PIL import ImageFont, features

HERE = os.path.dirname(os.path.abspath(__file__))
HAIR, CX = 490, 500                       # every shot is framed so the hair starts at this height and the head sits here
P, SHOTS, CUTS, END, WHIP, WORDS, CHECK, HEAD, HEAD_T, ACCENT, N, DESK, STYLE = {}, [], [], 0.0, set(), [], {}, "", 1e9, None, 0, None, ""
_LAYOUT = ImageFont.Layout.RAQM if features.check("raqm") else ImageFont.Layout.BASIC
_fonts = {}

# the font each style sets its big words in, and the ones a person can choose instead
BIG = dict(billboard="inter-tight-700", retro="league-gothic-400", aurora="bebas-neue-400", wine="inter-tight-800", explainer="inter-tight-800",
           eclipse="space-grotesk-700", collage="abril-fatface-400", spiral="playfair-display-700-italic", cobalt="syne-800", layercut="bebas-neue-400",
           lamplight="inter-tight-400", redline="inter-tight-900i")
FONTS = dict(heavy="inter-tight-800", tall="league-gothic-400", serif="abril-fatface-400", italic="playfair-display-700-italic", wide="syne-800",
             slanted="inter-tight-900i", script="kaushan-script-400", hand="caveat-brush-400", typewriter="special-elite-400")


def load(plan, style):
    g = globals()
    words = [dict(w, w=str(w["w"])) for w in plan.get("WORDS") or []]
    g.update(P=plan, SHOTS=plan["SHOTS"], CUTS=plan["CUTS"], END=plan["END"], N=int(round(plan["END"] * 30)), WHIP=set(plan.get("WHIP") or []),
             WORDS=words, DESK=plan.get("DESK"), ACCENT=(plan.get("TWEAK") or {}).get("accent") or plan.get("ACCENT"), STYLE=style)
    c = plan.get("LIST") or dict(t0=-9, t1=-9, lead=[], head=("", 1e9), items=[], tags=[])
    g.update(CHECK=dict({"tags": []}, **c)); g["HEAD"], g["HEAD_T"] = c["head"]
    _fonts.clear()


in_check = lambda t: CHECK["t0"] <= t < CHECK["t1"]


def font(name, size):
    """A font by name. When the person chose another for their big words, the style's own big font is swapped for it."""
    pick = (P.get("TWEAK") or {}).get("font")
    if pick and name == BIG.get(STYLE): name = FONTS.get(pick, pick)
    k = (name, int(size))
    if k not in _fonts:
        path = name if os.path.isabs(name) else os.path.join(HERE, "fonts", name + ".ttf")
        _fonts[k] = ImageFont.truetype(path, int(size), layout_engine=_LAYOUT)
    return _fonts[k]
