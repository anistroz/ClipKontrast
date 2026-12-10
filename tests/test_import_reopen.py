"""Putting wrong rejections right from the decision import: Reopen = yes decides a rejected clip again (an approved or
paid one never), Sent by = a date skips clips sent in after that day (India time), and a reopened clip with no views
counted is held for its analytics instead of being approved for ₹0."""
import os, sys, tempfile, time
from datetime import datetime, timezone, timedelta
temp = tempfile.mkdtemp(prefix="ck-reopen-")
os.environ.update(CLIPKONTRAST_DATA=temp, DATABASE_URL="", CLIPKONTRAST_ACCOUNTS="1", CLIPKONTRAST_FETCH_MODEL="0", CLIPKONTRAST_UPDATE_CHECK="0")
sys.path.insert(0, ".")
import sqlalchemy as sa  # noqa: E402
from studio import auth, db, earn  # noqa: E402
fails = []


def check(n, ok, got=None):
    ok = bool(ok)
    print(("PASS " if ok else "FAIL ") + n + ("" if ok else f"   got {got!r}")); ok or fails.append(n)


db.init()
camp = earn.save_campaign({"title": "GTA 6 Launch × Mizo Plays", "creator_name": "Mizo Plays", "platforms": ["instagram"], "budget": 100000,
                           "rate_per_1k": 30, "status": "live"})
u = auth.signup("nitin@example.com", "test-pass-123", "Nitin")
uid = (u[0] if isinstance(u, tuple) else u).id
IST = timezone(timedelta(hours=5, minutes=30))
day = lambda d, h=12: datetime(2026, 12, d, h, tzinfo=IST).timestamp()   # noqa: E731
ids = {}
with db.engine.begin() as c:
    for k, (sent, status, views, note) in {"reel": (day(2), "rejected", 2203, "Engagement too low for the views (7 likes on 2,203 views)."),
                                           "late": (day(4), "rejected", 0, "Sent in after the campaign closed on 3 Dec."),
                                           "lastmin": (day(5, 23), "rejected", 1500, "Sent in after the campaign closed on 3 Dec."),
                                           "after": (day(6), "rejected", 5000, "Sent in after the campaign closed on 3 Dec."),
                                           "ok": (day(1), "approved", 300, "")}.items():
        ids[k] = c.execute(db.earn_submissions.insert().values(campaign_id=camp["id"], user_id=uid, platform="instagram", url=f"https://instagram.com/reel/{k}",
                                                               video_key=f"instagram:{k}", submitted_at=sent, views=views, status=status, amount=0.0,
                                                               review_note=note)).inserted_primary_key[0]
csv_text = ("Clip ID,Action,Views,Message to clipper,Reopen,Sent by\n"
            f"{ids['reel']},approve,2203,,yes,2026-12-05\n{ids['late']},approve,,,yes,2026-12-05\n{ids['lastmin']},approve,,,yes,2026-12-05\n"
            f"{ids['after']},approve,,,yes,2026-12-05\n{ids['ok']},approve,,,yes,2026-12-05\n")
plan = {r["id"]: r for r in earn.review_import(csv_text)["rows"]}
check("a dry run changes nothing", earn.mine(uid)["submissions"] and all(s["status"] != "pending" for s in earn.mine(uid)["submissions"]))
check("a wrong rejection with views is approved again", plan[str(ids["reel"])]["do"] and plan[str(ids["reel"])]["action"] == "approve"
      and plan[str(ids["reel"])]["amount"] > 0, plan[str(ids["reel"])])
check("one with no views counted is held for its analytics, not approved for ₹0", plan[str(ids["late"])]["action"] == "hold" and plan[str(ids["late"])]["do"], plan[str(ids["late"])])
check("sent in at 11 pm on 5 Dec still counts", plan[str(ids["lastmin"])]["do"], plan[str(ids["lastmin"])])
check("sent in on 6 Dec is skipped", not plan[str(ids["after"])]["do"] and "after 2026-12-05" in plan[str(ids["after"])]["result"], plan[str(ids["after"])])
check("an approved clip is never reopened", not plan[str(ids["ok"])]["do"] and plan[str(ids["ok"])]["result"].startswith("Already approved"), plan[str(ids["ok"])])
res = earn.review_import(csv_text, apply=True)
with db.engine.connect() as c:
    st = {r.id: (r.status, r.amount, r.review_note) for r in c.execute(sa.select(db.earn_submissions))}
check("applied: the reel is approved and paid for its views", st[ids["reel"]][0] == "approved" and round(st[ids["reel"]][1], 2) == round(2203 / 1000 * 30, 2), st[ids["reel"]])
check("...the clip with no views waits in review with a note asking for them", st[ids["late"]][0] == "pending" and "analytics" in st[ids["late"]][2], st[ids["late"]])
check("...the one sent at 11 pm on 5 Dec is approved", st[ids["lastmin"]][0] == "approved" and st[ids["lastmin"]][1] > 0, st[ids["lastmin"]])
check("...6 Dec stays rejected, and the approved one is untouched", st[ids["after"]][0] == "rejected" and st[ids["ok"]][0] == "approved", (st[ids["after"]], st[ids["ok"]]))
again = earn.review_import(csv_text, apply=True)
check("running the same file again changes nothing", again["summary"]["approve"] == 0, again["summary"])
bad = earn.review_import(f"Clip ID,Action,Reopen,Sent by\n{ids['after']},approve,yes,tomorrow\n")
check("a date it can't read is said plainly", "must be a date" in bad["rows"][0]["result"], bad["rows"][0])
no = earn.review_import(f"Clip ID,Action\n{ids['after']},approve\n")
check("without Reopen a rejected clip is left alone, as before", not no["rows"][0]["do"] and "Already rejected" in no["rows"][0]["result"], no["rows"][0])
print(f"  {len(fails)} failed" if fails else "  ALL PASSED")
sys.exit(1 if fails else 0)
