"""Pro from your payout: a clipper with money on its way starts Pro for a month with nothing to pay today; its price
comes out of that payout. The admin's owed list, UPI pay link, QR, CSV and Mark paid all use what's left; the payout
settles it; it never renews; a payout smaller than the price lets the rest go (Pro stays, nothing is owed); one
notification per clipper who can take it."""
import os, sys, tempfile, time
temp = tempfile.mkdtemp(prefix="ck-propay-")
os.environ.update(CLIPKONTRAST_DATA=temp, DATABASE_URL="", CLIPKONTRAST_ACCOUNTS="1", CLIPKONTRAST_FETCH_MODEL="0", CLIPKONTRAST_UPDATE_CHECK="0")
sys.path.insert(0, ".")
import sqlalchemy as sa  # noqa: E402
from studio import auth, billing, config, db, earn, notices  # noqa: E402
config.PRO_ON = True        # Pro is off in the product since 11 Dec 2026; checked as it works when Pro is on
fails = []


def check(n, ok, got=None):
    ok = bool(ok)
    print(("PASS " if ok else "FAIL ") + n + ("" if ok else f"   got {got!r}")); ok or fails.append(n)


db.init()
camp = earn.save_campaign({"title": "GTA 6 Launch × Mizo Plays", "creator_name": "Mizo Plays", "platforms": ["youtube"], "budget": 100000,
                           "rate_per_1k": 25, "status": "live"})


def clipper(email, views, upi="harshit@okaxis"):
    u = auth.signup(email, "test-pass-123", email.split("@")[0])
    uid = (u[0] if isinstance(u, tuple) else u).id
    earn.save_profile(uid, {"display_name": email.split("@")[0].title(), "whatsapp": "+919876543210", "upi": upi, "youtube": "@x" + email[:4]}) \
        if hasattr(earn, "save_profile") else None
    with db.engine.begin() as c:
        c.execute(db.earn_profiles.insert().prefix_with("OR IGNORE").values(user_id=uid, display_name=email.split("@")[0].title(), upi=upi, whatsapp="+919876543210")) \
            if not c.execute(sa.select(db.earn_profiles.c.user_id).where(db.earn_profiles.c.user_id == uid)).first() else None
        for i, v in enumerate(views):
            c.execute(db.earn_submissions.insert().values(campaign_id=camp["id"], user_id=uid, platform="youtube", url=f"https://youtube.com/shorts/{email[:4]}aaaaaa{i}",
                                                          video_key=f"youtube:{email[:4]}aaaaaa{i}", submitted_at=time.time(), views=v, status="approved", amount=v / 1000 * 25))
    return uid


P = earn.PRO_PAYOUT_PRICE
check("the price is ₹199 for 30 days", P == 199 and earn.PRO_PAYOUT_DAYS == 30, (P, earn.PRO_PAYOUT_DAYS))
h = clipper("harshit@example.com", [13000, 16550, 13720, 13080])          # ₹1,408.75 on its way
small = clipper("small@example.com", [4000])                              # ₹100: not enough

m = earn.mine(h)
check("a clipper owed enough is offered Pro from the payout", m["pro_offer"]["eligible"] and m["totals"]["owed"] == 1408.75, (m["pro_offer"], m["totals"]["owed"]))
check("...one owed less than the price is not", not earn.mine(small)["pro_offer"]["eligible"])
try:
    earn.pro_from_payout(small)
    check("...and can't take it", False)
except earn.EarnError as e:
    check("...and can't take it", "at least ₹199" in str(e), str(e))

m = earn.pro_from_payout(h)
st = billing.status(h)
check("Pro starts at once, for 30 days", st["pro"] and abs(st["granted_until"] - (time.time() + 30 * 86400)) < 120, st.get("granted_until"))
check("it never renews by itself", not st["renews"])
check("the clipper now sees what's left on its way, and that Pro came out of it",
      m["totals"]["owed"] == 1209.75 and m["totals"]["pro_taken"] == 199 and not m["pro_offer"]["eligible"] and m["pro_offer"]["pro"], m["totals"])
with db.engine.connect() as c:
    told = [r[0] for r in c.execute(sa.select(db.notices.c.title).where(db.notices.c.user_id == h))]
check("they're told in their notifications", any("Pro is on" in t for t in told), told)
try:
    earn.pro_from_payout(h)
    check("taking it twice is refused", False)
except earn.EarnError as e:
    check("taking it twice is refused", "already have" in str(e), str(e))

o = {x["user_id"]: x for x in earn.owed()}[h]
check("the admin's owed list shows what's left, and why", o["amount"] == 1209.75 and o["gross"] == 1408.75 and o["pro"] == 199, o)
check("...and the UPI pay link asks for what's left", "am=1209.75" in o["pay_link"], o["pay_link"])
check("...and so does the CSV", "1209.75" in earn.owed_csv() and "1408.75" not in earn.owed_csv())
people = {x["id"]: x for x in earn.clippers_admin()}
check("...and the admin's clippers list", round(people[h]["owed"], 2) == 1209.75, people[h]["owed"])

pay = earn.mark_paid(h, "UTR4821", "admin")
check("Mark paid sends what's left", pay["amount"] == 1209.75 and pay["pro"] == 199, pay)
with db.engine.connect() as c:
    left = c.execute(sa.select(sa.func.count()).select_from(db.earn_deductions).where(db.earn_deductions.c.payout_id.is_(None))).scalar()
check("...and settles what was taken", left == 0, left)
m = earn.mine(h)
check("after the payout nothing more is taken", m["totals"]["owed"] == 0 and m["totals"]["pro_taken"] == 0 and billing.is_pro(h), m["totals"])

# a payout that ends up smaller than the price: the rest is let go, Pro stays
z = clipper("zara@example.com", [10000])                                 # ₹250
earn.pro_from_payout(z)
with db.engine.begin() as c:                                             # one approved clip taken back by a review
    c.execute(db.earn_submissions.update().where(db.earn_submissions.c.user_id == z).values(amount=100.0))
o = {x["user_id"]: x for x in earn.owed()}[z]
check("a payout smaller than the price shows ₹0 to send, never less", o["amount"] == 0 and o["pro"] == 199, o)
pay = earn.mark_paid(z, "", "admin")
check("...settling it sends ₹0 and owes nothing after", pay["amount"] == 0 and earn.mine(z)["totals"]["owed"] == 0 and billing.is_pro(z), pay)

# telling the ones who can take it, once each
a = clipper("asha@example.com", [20000])                                 # ₹500, can take it
b = clipper("bina@example.com", [2000])                                  # ₹50, can't
r1 = earn.pro_offer_notify()
r2 = earn.pro_offer_notify()
with db.engine.connect() as c:
    got = dict(c.execute(sa.select(db.notices.c.user_id, sa.func.count()).where(db.notices.c.ref == "prooffer:1").group_by(db.notices.c.user_id)).all())
check("the offer goes to everyone who can take it, and only them", set(got) == {a}, got)
check("...once each, however often it's sent", got.get(a) == 1 and r1["told"] == 1, (got, r1, r2))

os.environ["CLIPKONTRAST_PRO_FROM_PAYOUT"] = "0"
import importlib  # noqa: E402
importlib.reload(earn)
check("price 0 turns the offer off", not earn.mine(a)["pro_offer"]["eligible"])
print(f"  {len(fails)} failed" if fails else "  ALL PASSED")
sys.exit(1 if fails else 0)
