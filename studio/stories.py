"""Clippers' stories: a short video a clipper who got paid makes about how it went, in their own words.

Optional, and never tied to money: the payout is sent before anyone is asked, and nothing here changes it. A story is
shown on the website only when its clipper agreed to that and an admin picked it ("featured"); every other story is
feedback for the team. A clipper can take their story down at any time. What is shown is what they sent: the video
link and their one line, with their name, a handle and what they earned on ClipKontrast."""
import re
import time
from urllib.parse import urlparse

import sqlalchemy as sa

from . import db

MAX_OPEN = 3                      # stories waiting for a look, per clipper
VIDEO_HOSTS = ("drive.google.com", "youtube.com", "www.youtube.com", "m.youtube.com", "youtu.be", "instagram.com", "www.instagram.com")
STATUSES = ("new", "featured", "hidden")


class StoryError(Exception):
    """A problem the person can fix, said plainly."""


def _video(url: str) -> str:
    u = (url or "").strip()
    if not u:
        raise StoryError("Add the link to your video.")
    if not re.match(r"^https?://", u, re.I):
        u = "https://" + u
    try:
        p = urlparse(u)
    except ValueError:
        raise StoryError("That link doesn't look right. Use a Google Drive, YouTube or Instagram link.")
    if p.scheme not in ("http", "https") or (p.hostname or "").lower() not in VIDEO_HOSTS or len(u) > 400:
        raise StoryError("Use a Google Drive, YouTube or Instagram link to your video.")
    return "https://" + p.netloc + p.path + (("?" + p.query) if p.query else "")


def _line(v: str) -> str:
    v = re.sub(r"\s+", " ", str(v or "")).strip()
    if len(v) > 140:
        raise StoryError("Keep the line under 140 characters.")
    return v


def _paid(c, uid: str) -> float:
    return float(c.execute(sa.select(sa.func.coalesce(sa.func.sum(db.earn_payouts.c.amount), 0)).where(db.earn_payouts.c.user_id == uid)).scalar() or 0)


def _dict(r, earned=None) -> dict:
    d = {"id": r.id, "video_url": r.video_url, "line": r.line, "consent": bool(r.consent), "status": r.status,
         "created_at": r.created_at, "reviewed_at": r.reviewed_at}
    if earned is not None:
        d["earned"] = round(earned, 2)
    return d


def submit(uid: str, data: dict) -> dict:
    url, line, consent = _video(data.get("video_url", "")), _line(data.get("line", "")), bool(data.get("consent"))
    t = db.earn_stories.c
    with db.engine.begin() as c:
        if _paid(c, uid) <= 0:
            raise StoryError("Stories are for clippers who have been paid. Your first payout unlocks this.")
        waiting = c.execute(sa.select(sa.func.count()).select_from(db.earn_stories).where(t.user_id == uid, t.status == "new")).scalar() or 0
        if waiting >= MAX_OPEN:
            raise StoryError("You already have stories waiting for us to watch. We'll get to them soon.")
        if c.execute(sa.select(t.id).where(t.user_id == uid, t.video_url == url)).first():
            raise StoryError("You've already sent this video.")
        sid = c.execute(db.earn_stories.insert().values(user_id=uid, video_url=url, line=line, consent=consent,
                                                        status="new", created_at=time.time())).inserted_primary_key[0]
        return _dict(c.execute(sa.select(db.earn_stories).where(t.id == sid)).first())


def mine(uid: str) -> list:
    t = db.earn_stories.c
    with db.engine.connect() as c:
        return [_dict(r) for r in c.execute(sa.select(db.earn_stories).where(t.user_id == uid).order_by(t.created_at.desc()))]


def remove(uid: str, sid: int):
    """The clipper takes their story down, featured or not."""
    t = db.earn_stories.c
    with db.engine.begin() as c:
        if not c.execute(db.earn_stories.delete().where(t.id == sid, t.user_id == uid)).rowcount:
            raise StoryError("That story isn't there any more.")


def _who(c, uid: str) -> dict:
    p = c.execute(sa.select(db.earn_profiles).where(db.earn_profiles.c.user_id == uid)).first()
    u = c.execute(sa.select(db.users.c.name, db.users.c.email).where(db.users.c.id == uid)).first()
    from .earn import _public_name
    name = _public_name((p.display_name if p else "") or (u.name if u else ""), u.email if u else "")
    handle = ""
    if p:
        for k in ("instagram", "youtube", "x", "tiktok"):
            if getattr(p, k):
                handle = "@" + getattr(p, k).lstrip("@"); break
    return {"name": name, "handle": handle}


def admin_list(status: str = "") -> list:
    t = db.earn_stories.c
    q = sa.select(db.earn_stories).order_by(t.created_at.desc()).limit(500)
    if status in STATUSES:
        q = q.where(t.status == status)
    with db.engine.connect() as c:
        out = []
        for r in c.execute(q):
            d = _dict(r, _paid(c, r.user_id)); d.update(_who(c, r.user_id))
            d["email"] = (c.execute(sa.select(db.users.c.email).where(db.users.c.id == r.user_id)).scalar() or "")
            out.append(d)
        return out


def decide(sid: int, status: str) -> dict:
    if status not in STATUSES:
        raise StoryError("Pick feature, hide or new.")
    t = db.earn_stories.c
    with db.engine.begin() as c:
        r = c.execute(sa.select(db.earn_stories).where(t.id == sid)).first()
        if not r:
            raise StoryError("That story isn't there any more.")
        if status == "featured" and not r.consent:
            raise StoryError("This clipper didn't agree to have it shown, so it stays with the team.")
        c.execute(db.earn_stories.update().where(t.id == sid).values(status=status, reviewed_at=time.time()))
        return _dict(c.execute(sa.select(db.earn_stories).where(t.id == sid)).first())


def public(limit: int = 9) -> list:
    """Featured stories that their clippers agreed to show, newest first."""
    t = db.earn_stories.c
    with db.engine.connect() as c:
        rows = c.execute(sa.select(db.earn_stories).where(t.status == "featured", t.consent.is_(True))
                         .order_by(t.reviewed_at.desc()).limit(limit)).all()
        out = []
        for r in rows:
            w = _who(c, r.user_id)
            out.append({"id": r.id, "video_url": r.video_url, "line": r.line, "name": w["name"], "handle": w["handle"],
                        "earned": round(_paid(c, r.user_id), 2)})
        return out
