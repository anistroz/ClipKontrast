# Copyright (c) 2026 ClipKontrast. All rights reserved. Not covered by the MIT License: see LICENSE-PRO.
"""What the free plan has and what ClipKontrast Pro adds: the one list every check reads.

Free: clips from any link or upload with the person's own AI (key or Ollama), 3 caption styles, the layouts that
don't need the webcam, captions in English and Hinglish, cutting words and trimming, up to 5 clips per video,
downloading and posting by hand, and Earn's open campaigns.

Pro adds the features below. They are checked where the work is done (the render, the job, the routes), never only
in the page, so changing the page doesn't unlock anything."""
from __future__ import annotations

FREE_STYLES = ("bounce", "hype", "pop")
FREE_LAYOUTS = ("blur", "zoom", "crop")
FREE_MAX_CLIPS = 5
FREE_STYLE = "bounce"          # what a Pro-only style becomes on the free plan
FREE_LAYOUT = "blur"

# Pro features, by name (the licence lists them; the app checks them one by one)
FEATURES = {
    "studio": "ClipKontrast Studio, the full editor",
    "hype_edit": "Hype Edit and effects: transitions, sound effects, punch-ins, looks and text effects",
    "styles": "All caption styles",
    "facecam": "Facecam layouts: gameplay with the streamer's camera, and split screen",
    "live": "Live clipping: recording a stream and clipping it while it runs",
    "autopost": "Posting and scheduling to YouTube, Instagram and TikTok from the app",
    "library": "Your own fonts, sounds, memes and videos in the editor",
    "clips": "As many clips per video as the AI finds",
    "earn_pro": "Pro-only campaigns on Earn, with a higher pay per view",
}
PRO = tuple(FEATURES)

# the parts of an edit that are Pro (cutting words, fixing captions, moving text and the volume stay free)
PRO_EDIT_KEYS = {"fx": "hype_edit", "sfx": "hype_edit", "punch": "hype_edit", "look": "hype_edit", "hook_fx": "hype_edit",
                 "media": "library", "hook_font": "library", "cap_font": "library"}


def clip_for_plan(clip: dict, has) -> tuple[dict, list]:
    """The clip as the person's plan allows it to be made, and what was left out (feature names). `has(feature)`
    says whether this person has that Pro feature. The clip given is not changed."""
    out, left = dict(clip), []
    if out.get("style") and out["style"] not in FREE_STYLES and not has("styles"):
        out["style"] = FREE_STYLE
        left.append("styles")
    if out.get("layout") and out["layout"] not in FREE_LAYOUTS and not has("facecam"):
        out["layout"] = FREE_LAYOUT
        left.append("facecam")
    ed = out.get("edit")
    if isinstance(ed, dict) and ed:
        kept = {}
        for k, v in ed.items():
            need = PRO_EDIT_KEYS.get(k)
            if need and not has(need):
                left.append(need)
                continue
            kept[k] = v
        out["edit"] = kept
    return out, sorted(set(left))


def max_clips(n: int, has) -> int:
    return int(n) if has("clips") else min(int(n), FREE_MAX_CLIPS)
