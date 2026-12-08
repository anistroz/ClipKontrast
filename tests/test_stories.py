"""Clippers' stories and the payout card's data: a clipper who got paid can send a short video about how it went
(optional, never tied to money); only stories they agreed to show, and an admin featured, reach the website; they can
take a story down; and each payout carries the views and campaigns its card shows."""
import os, sys, tempfile, time
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
os.environ.update({"CLIPKONTRAST_DATA": tempfile.mkdtemp(prefix="ck-stories-"), "DATABASE_URL": "", "CLIPKONTRAST_ACCOUNTS": "1",
                   "CLIPKONTRAST_FETCH_MODEL": "0", "CLIPKONTRAST_UPDATE_CHECK": "0", "CLIPKONTRAST_WHISPER": "0", "CLIPKONTRAST_VERIFY_EMAIL": "0"})
import sqlalchemy as sa
from studio import auth, db, earn, stories

fails = 0
def check(name, ok, got=None):
    global fails
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"   got {got!r}"))
    fails += 0 if ok else 1

def err(fn, *a):
    try:
        fn(*a)
    except stories.StoryError as e:
        return str(e)
    return ""

db.init()
asha = auth.signup("asha@example.com", "test-pass-123", "Asha")[0].id
ravi = auth.signup("ravi@example.com", "test-pass-123", "Ravi")[0].id
earn.save_profile(asha, {"display_name": "Asha", "whatsapp": "+919876543210", "upi": "asha@okaxis", "instagram": "@asha.clips"})
camp = earn.save_campaign({"title": "Mizo Plays × GTA 6", "creator_name": "Mizo Plays", "platforms": ["youtube"], "budget": 50000, "rate_per_1k": 25, "status": "live"})
now = time.time()
with db.engine.begin() as c:
    for i, v in enumerate([40000, 58000]):
        c.execute(db.earn_submissions.insert().values(campaign_id=camp["id"], user_id=asha, platform="youtube", url=f"https://youtube.com/shorts/aaaaaaaaaa{i}",
                                                      video_key=f"youtube:aaaaaaaaaa{i}", submitted_at=now, views=v, status="approved", amount=v / 1000 * 25))

# ---- nobody paid yet: no stories
check("a clipper who hasn't been paid can't send a story yet", "first payout" in err(stories.submit, asha, {"video_url": "https://youtu.be/abc"}))
pay = earn.mark_paid(asha, "4821", "admin")
m = earn.mine(asha)
p = m["payouts"][0]
check("the payout carries what its card shows: amount, clips, views and the campaign", p["amount"] == 2450 and p["clips"] == 2 and p["views"] == 98000 and p["campaigns"] == ["Mizo Plays × GTA 6"], p)
check("...and the clipper's page lists their stories (none yet)", m["stories"] == [])

# ---- sending a story
check("a link that isn't Drive, YouTube or Instagram is refused", "Google Drive, YouTube or Instagram" in err(stories.submit, asha, {"video_url": "https://evil.example.com/x"}))
check("a javascript: link is refused", err(stories.submit, asha, {"video_url": "javascript:alert(1)"}) != "")
check("an empty link asks for one", "Add the link" in err(stories.submit, asha, {"video_url": ""}))
check("a line over 140 characters is refused", "140" in err(stories.submit, asha, {"video_url": "https://youtu.be/abc", "line": "x" * 141}))
s1 = stories.submit(asha, {"video_url": "youtube.com/shorts/abcdefghijk", "line": "  My first paid clip   took 10 minutes ", "consent": True})
check("a story is saved as new, the link made https, the line tidied", s1["status"] == "new" and s1["video_url"] == "https://youtube.com/shorts/abcdefghijk" and s1["line"] == "My first paid clip took 10 minutes" and s1["consent"], s1)
check("the same video twice is refused", "already sent" in err(stories.submit, asha, {"video_url": "https://youtube.com/shorts/abcdefghijk"}))
s2 = stories.submit(asha, {"video_url": "https://drive.google.com/file/d/xyz/view", "line": "Payouts were late once", "consent": False})
stories.submit(asha, {"video_url": "https://www.instagram.com/reel/abc/"})
check("at most 3 stories wait for a look at once", "waiting" in err(stories.submit, asha, {"video_url": "https://youtu.be/zzz"}))
check("another clipper's story list is their own", stories.mine(ravi) == [] and len(stories.mine(asha)) == 3)

# ---- the website shows only what was agreed and featured
check("nothing is on the website until an admin features it", stories.public() == [])
check("a story whose clipper didn't agree can't be featured", "didn't agree" in err(stories.decide, s2["id"], "featured"))
stories.decide(s1["id"], "featured")
pub = stories.public()
check("a featured story with consent is on the website: video, line, name, handle, earned", len(pub) == 1 and pub[0]["line"].startswith("My first") and pub[0]["name"] == "Asha"
      and pub[0]["handle"] == "@asha.clips" and pub[0]["earned"] == 2450 and "email" not in pub[0], pub)
adm = stories.admin_list()
check("the admin sees every story, with consent, earnings and email", len(adm) == 3 and any(x["email"] == "asha@example.com" and x["earned"] == 2450 for x in adm))
check("a wrong status is refused", err(stories.decide, s1["id"], "approved") != "")

# ---- taking it down
check("someone else can't take Asha's story down", "isn't there" in err(stories.remove, ravi, s1["id"]))
stories.remove(asha, s1["id"])
check("the clipper takes their story down: gone from the website too", stories.public() == [] and len(stories.mine(asha)) == 2)

# ---- routes
from fastapi.testclient import TestClient
from studio import server
H = {"Origin": "http://testserver"}
cl = TestClient(server.app, headers=H)
r = cl.post("/api/auth/login", json={"email": "asha@example.com", "password": "test-pass-123"})
check("signed in", r.status_code == 200, r.text[:200])
r = cl.post("/api/earn/stories", json={"video_url": "https://evil.example.com/v"})
check("POST /api/earn/stories refuses a bad link with a plain message", r.status_code == 400 and "Google Drive" in r.json()["detail"], r.text[:200])
r = cl.get("/api/earn/me")
check("GET /api/earn/me has the payout's views and campaigns, and the stories", r.status_code == 200 and r.json()["payouts"][0]["views"] == 98000 and len(r.json()["stories"]) == 2, r.text[:300])
check("a clipper can't use the admin story list", cl.get("/api/admin/earn/stories").status_code == 404)
pub_cl = TestClient(server.app, headers=H)
r = pub_cl.get("/api/earn/public/stories")
check("the public story list needs no sign-in", r.status_code == 200 and r.json() == {"stories": []}, r.text[:200])
sid = stories.mine(asha)[0]["id"]
r = cl.delete(f"/api/earn/stories/{sid}")
check("DELETE takes the clipper's own story down", r.status_code == 200 and len(stories.mine(asha)) == 1, r.text[:200])

# ---- a campaign update reaches everyone who joined, once
from studio import notices
with db.engine.begin() as c:
    c.execute(db.earn_members.insert().values(campaign_id=camp["id"], user_id=asha, joined_at=time.time()))
def bell(uid):
    with db.engine.connect() as c:
        return [r.body for r in c.execute(sa.select(db.notices).where(db.notices.c.user_id == uid, db.notices.c.title.like("%update%")))]
earn.save_campaign({"announce": "Payouts start on 10 December."}, camp["id"])
check("a campaign update goes to the notifications of everyone who joined it", bell(asha) == ["Payouts start on 10 December."], bell(asha))
check("...and not to someone who didn't join", bell(ravi) == [])
earn.save_campaign({"announce": "Payouts start on 10 December.", "budget": 60000}, camp["id"])
check("saving the campaign again without changing the update doesn't send it twice", len(bell(asha)) == 1, bell(asha))
earn.save_campaign({"announce": ""}, camp["id"])
check("clearing the update sends nothing", len(bell(asha)) == 1)

print("\n" + ("ALL PASSED" if not fails else f"{fails} FAILED"))
sys.exit(1 if fails else 0)
