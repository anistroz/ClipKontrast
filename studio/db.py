"""The database: accounts, sign-in sessions, notifications and the record of AI use.

PostgreSQL on a server (DATABASE_URL=postgresql+psycopg://...). With no DATABASE_URL it uses a SQLite file,
which is fine for one machine."""
import time

import sqlalchemy as sa

from . import config

_SQLITE = config.DATABASE_URL.startswith("sqlite")
engine = sa.create_engine(config.DATABASE_URL, pool_pre_ping=not _SQLITE, future=True, pool_size=20, max_overflow=40,
                          **({"connect_args": {"timeout": 30}} if _SQLITE else {}))

if _SQLITE:
    @sa.event.listens_for(engine, "connect")
    def _fast_sqlite(conn, _record):
        # WAL: people reading are never held up by someone writing. NORMAL: safe against crashes of the app,
        # without waiting for the disk on every single write.
        cur = conn.cursor()
        cur.execute("PRAGMA journal_mode=WAL")
        cur.execute("PRAGMA synchronous=NORMAL")
        cur.execute("PRAGMA busy_timeout=30000")
        cur.close()
meta = sa.MetaData()

users = sa.Table(
    "users", meta,
    sa.Column("id", sa.String(40), primary_key=True),
    sa.Column("email", sa.String(254), nullable=False, unique=True),          # always lower case
    sa.Column("name", sa.String(120), nullable=False, server_default=""),
    sa.Column("password_hash", sa.String(300)),                               # empty for Google-only accounts
    sa.Column("google_sub", sa.String(64), unique=True),
    sa.Column("is_admin", sa.Boolean, nullable=False, server_default=sa.false()),
    sa.Column("disabled", sa.Boolean, nullable=False, server_default=sa.false()),
    sa.Column("created_at", sa.Float, nullable=False),
    sa.Column("last_seen", sa.Float),
)
sessions = sa.Table(
    "sessions", meta,
    sa.Column("token_hash", sa.String(64), primary_key=True),                 # sha256 of the cookie; the cookie itself is never stored
    sa.Column("user_id", sa.String(40), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
    sa.Column("created_at", sa.Float, nullable=False),
    sa.Column("expires_at", sa.Float, nullable=False),
    sa.Column("ip", sa.String(64)),
    sa.Column("agent", sa.String(300)),
)
usage = sa.Table(                                                             # one row per AI call
    "usage", meta,
    sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
    sa.Column("user_id", sa.String(40), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
    sa.Column("t", sa.Float, nullable=False),
    sa.Column("tokens_in", sa.Integer, nullable=False, server_default="0"),   # text sent to the AI
    sa.Column("tokens_out", sa.Integer, nullable=False, server_default="0"),  # text it wrote back
    sa.Column("purpose", sa.String(60), nullable=False),
    sa.Column("creator", sa.String(80)),
    sa.Column("place", sa.String(200)),
    sa.Index("usage_user_t", "user_id", "t"),
)


email_ok = sa.Table(                                                          # addresses proven to belong to the account
    "email_ok", meta,
    sa.Column("user_id", sa.String(40), primary_key=True),                    # "_existing" marks that older accounts were counted
    sa.Column("verified_at", sa.Float, nullable=False),
)
email_tokens = sa.Table(                                                      # one-time links: verify an email, reset a password
    "email_tokens", meta,
    sa.Column("token_hash", sa.String(64), primary_key=True),                 # sha256 of the link token; the token itself is never stored
    sa.Column("user_id", sa.String(40), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
    sa.Column("purpose", sa.String(10), nullable=False),                      # verify | reset
    sa.Column("expires_at", sa.Float, nullable=False),
    sa.Column("used_at", sa.Float),
)


feedback = sa.Table(                                                          # bug reports and ideas, read by admins
    "feedback", meta,
    sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
    sa.Column("user_id", sa.String(40), sa.ForeignKey("users.id", ondelete="SET NULL")),
    sa.Column("t", sa.Float, nullable=False, index=True),
    sa.Column("kind", sa.String(10), nullable=False),                         # bug | idea | other
    sa.Column("message", sa.Text, nullable=False),
    sa.Column("page", sa.String(200), nullable=False, server_default=""),     # where in the app they were
    sa.Column("context", sa.String(1000), nullable=False, server_default=""), # e.g. the error they were looking at
    sa.Column("status", sa.String(10), nullable=False, server_default="new", index=True),  # new | seen | done
    sa.Column("updated_at", sa.Float, nullable=False),
    sa.Column("source", sa.String(20), nullable=False, server_default=""),   # where it came from: app | website
    sa.Column("contact", sa.String(200), nullable=False, server_default=""), # how to reach them, if they said
    sa.Column("app", sa.String(200), nullable=False, server_default=""),     # app version, computer, Windows version
    sa.Column("diag", sa.Text, nullable=False, server_default=""),           # technical details: recent errors, the log's end
    sa.Column("shot", sa.Integer, nullable=False, server_default="0"),       # 1 when a screenshot came with it
)
earn_requests = sa.Table(                                                     # "Launch a campaign": creators and brands asking
    "earn_requests", meta,
    sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
    sa.Column("t", sa.Float, nullable=False, index=True),
    sa.Column("status", sa.String(12), nullable=False, server_default="new", index=True),   # new | contacted | won | lost
    sa.Column("role", sa.String(20), nullable=False, server_default=""),     # creator | brand | agency
    sa.Column("name", sa.String(80), nullable=False),
    sa.Column("email", sa.String(160), nullable=False),
    sa.Column("whatsapp", sa.String(30), nullable=False, server_default=""),
    sa.Column("org", sa.String(120), nullable=False, server_default=""),     # the channel or brand
    sa.Column("links", sa.Text, nullable=False, server_default=""),          # channel links, one per line
    sa.Column("budget", sa.Float, nullable=False),                            # what they want to spend, in `currency`
    sa.Column("rate", sa.Float),                                              # per 1,000 views they'd like, if said
    sa.Column("currency", sa.String(3), nullable=False, server_default="INR"),  # INR (India) or USD (the global page)
    sa.Column("platforms", sa.String(80), nullable=False, server_default=""),
    sa.Column("start", sa.String(40), nullable=False, server_default=""),
    sa.Column("duration", sa.String(40), nullable=False, server_default=""),
    sa.Column("category", sa.String(40), nullable=False, server_default=""),
    sa.Column("brief", sa.Text, nullable=False, server_default=""),
    sa.Column("notes", sa.Text, nullable=False, server_default=""),          # the admin's own notes
    sa.Column("campaign_id", sa.String(24)),                                  # the campaign made from it, once there is one
    sa.Column("updated_at", sa.Float, nullable=False),
)
notices = sa.Table(                                                           # the bell: things worth telling someone about
    "notices", meta,
    sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
    sa.Column("user_id", sa.String(40), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
    sa.Column("t", sa.Float, nullable=False),
    sa.Column("kind", sa.String(20), nullable=False),                         # live | clips | post | account | feedback
    sa.Column("title", sa.String(160), nullable=False),
    sa.Column("body", sa.String(400), nullable=False, server_default=""),
    sa.Column("link", sa.String(200), nullable=False, server_default=""),
    sa.Column("ref", sa.String(80)),                                          # set when it must only be sent once
    sa.Column("read_at", sa.Float),
    sa.Index("notices_user_t", "user_id", "t"),
)


admin_log = sa.Table(                                                         # what admins did, never edited
    "admin_log", meta,
    sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
    sa.Column("t", sa.Float, nullable=False, index=True),
    sa.Column("admin_id", sa.String(40), nullable=False),
    sa.Column("action", sa.String(30), nullable=False),                       # disable | enable | delete | role:admin | role:user
    sa.Column("target_id", sa.String(40)),
    sa.Column("detail", sa.String(300), nullable=False, server_default=""),
)


# ---------------------------------------------------------------- Earn: paid clipping campaigns
earn_campaigns = sa.Table(                                                    # one campaign a creator or brand pays for
    "earn_campaigns", meta,
    sa.Column("id", sa.String(24), primary_key=True),
    sa.Column("slug", sa.String(60), nullable=False, unique=True),
    sa.Column("title", sa.String(120), nullable=False),
    sa.Column("creator_name", sa.String(120), nullable=False, server_default=""),
    sa.Column("creator_url", sa.String(300), nullable=False, server_default=""),
    sa.Column("tagline", sa.String(200), nullable=False, server_default=""),
    sa.Column("brief", sa.Text, nullable=False, server_default=""),
    sa.Column("rules", sa.Text, nullable=False, server_default=""),           # one rule per line
    sa.Column("notice", sa.Text, nullable=False, server_default=""),          # an important note, shown in a box to clippers
    sa.Column("announce", sa.Text, nullable=False, server_default=""),        # a campaign update: a banner on the site and in the app
    sa.Column("announce_at", sa.Float),                                       # when the update last changed (the app tells it once)
    sa.Column("pays_at", sa.Float),                                           # when payouts start, when it isn't the end date
    sa.Column("sort_order", sa.Integer, nullable=False, server_default="0"),  # where it is shown: the admin drags it into place
    sa.Column("results", sa.Text, nullable=False, server_default=""),         # an ended campaign's results, as JSON, for the showcase
    sa.Column("sources", sa.Text, nullable=False, server_default=""),         # one link per line: streams, VODs, drive folders
    sa.Column("moments", sa.Text, nullable=False, server_default=""),         # the best moments: timestamps, under a line naming the stream
    sa.Column("raw_clips", sa.String(300), nullable=False, server_default=""),   # a Drive folder of raw clips to edit and post
    sa.Column("platforms", sa.String(80), nullable=False, server_default="youtube,instagram,x"),
    sa.Column("required_tag", sa.String(80), nullable=False, server_default=""),   # must appear in the caption, e.g. @creator
    sa.Column("category", sa.String(40), nullable=False, server_default="Gaming"),
    sa.Column("rate_per_1k", sa.Float, nullable=False, server_default="0"),   # rupees per 1,000 verified views
    sa.Column("min_views", sa.Integer, nullable=False, server_default="0"),   # clips under this earn nothing
    sa.Column("max_per_clip", sa.Float, nullable=False, server_default="0"),  # 0 = no cap
    sa.Column("budget", sa.Float, nullable=False, server_default="0"),        # the most that will ever be paid out
    sa.Column("hold_days", sa.Integer, nullable=False, server_default="7"),   # views are counted this many days after posting
    sa.Column("status", sa.String(10), nullable=False, server_default="draft"),    # draft | live | paused | ended
    sa.Column("starts_at", sa.Float),
    sa.Column("ends_at", sa.Float),
    sa.Column("has_cover", sa.Boolean, nullable=False, server_default=sa.false()),
    sa.Column("accent", sa.String(9), nullable=False, server_default="#C6F432"),
    # pro_only: only ClipKontrast Pro members can join and send clips (checked on the server), usually at a higher rate
    sa.Column("pro_only", sa.Boolean, nullable=False, server_default=sa.false()),
    # premium: only approved clippers can join, and each is paid at their level's rate (tier_rates: Silver,Gold,Elite)
    sa.Column("premium", sa.Boolean, nullable=False, server_default=sa.false()),
    sa.Column("tier_rates", sa.String(40), nullable=False, server_default=""),
    sa.Column("free_views", sa.Integer, nullable=False, server_default="0"),   # the first views of every clip aren't paid
    sa.Column("created_at", sa.Float, nullable=False),
    sa.Column("updated_at", sa.Float, nullable=False),
)
subscriptions = sa.Table(                                                     # ClipKontrast Pro, paid through Dodo Payments
    "subscriptions", meta,
    sa.Column("user_id", sa.String(40), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
    sa.Column("period", sa.String(10), nullable=False, server_default="monthly"),  # monthly | yearly
    sa.Column("sub_id", sa.String(40), unique=True),                               # Dodo's subscription id (sub_...)
    sa.Column("status", sa.String(16), nullable=False, server_default="none"),     # Dodo's: pending, active, on_hold, past_due, paused, cancelled, failed, expired (created: checkout opened)
    sa.Column("paid_until", sa.Float, nullable=False, server_default="0"),         # Pro until then (what has been paid for)
    sa.Column("cancel_at_end", sa.Boolean, nullable=False, server_default=sa.false()),
    sa.Column("granted_until", sa.Float, nullable=False, server_default="0"),     # Pro given by an admin (an approved clipper, say)
    sa.Column("grant_note", sa.String(200), nullable=False, server_default=""),
    sa.Column("created_at", sa.Float, nullable=False),
    sa.Column("updated_at", sa.Float, nullable=False),
    sa.Column("customer_id", sa.String(40), nullable=False, server_default=""),   # Dodo's customer (cus_...): reused, and for the billing portal
    sa.Column("currency", sa.String(3), nullable=False, server_default="INR"),    # INR (India) or USD (everyone else)
)
devices = sa.Table(                                                           # the ClipKontrast apps signed in to an account (Pro is checked per device)
    "devices", meta,
    sa.Column("id", sa.String(24), primary_key=True),
    sa.Column("user_id", sa.String(40), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
    sa.Column("device_hash", sa.String(64), nullable=False, index=True),      # sha256 of the app's own id for this computer
    sa.Column("name", sa.String(80), nullable=False, server_default=""),      # the computer's name, for the account page
    sa.Column("token_hash", sa.String(64), nullable=False, unique=True),      # sha256 of the app's sign-in token; the token is never stored
    sa.Column("created_at", sa.Float, nullable=False),
    sa.Column("last_seen", sa.Float),
    sa.Column("last_ip", sa.String(64), nullable=False, server_default=""),   # a hash, for spotting one account used from many places
    sa.Column("revoked_at", sa.Float),
)
device_links = sa.Table(                                                      # an app asking to be signed in: a short code the person approves on the website
    "device_links", meta,
    sa.Column("code_hash", sa.String(64), primary_key=True),                  # sha256 of the app's secret polling code
    sa.Column("user_code", sa.String(12), nullable=False, unique=True),       # what the person sees and checks: ABCD-2345
    sa.Column("device_hash", sa.String(64), nullable=False),
    sa.Column("name", sa.String(80), nullable=False, server_default=""),
    sa.Column("existing", sa.Boolean, nullable=False, server_default=sa.false()),   # the app was already in use before Pro (3 days of Pro as a thank-you)
    sa.Column("created_at", sa.Float, nullable=False),
    sa.Column("expires_at", sa.Float, nullable=False),
    sa.Column("user_id", sa.String(40)),                                      # set once approved
    sa.Column("done_at", sa.Float),                                           # set once the app has collected its token
)
trials = sa.Table(                                                            # the 3-day Pro trial: once per account and once per computer
    "trials", meta,
    sa.Column("key", sa.String(80), primary_key=True),                        # "u:<user id>" or "d:<device hash>"
    sa.Column("user_id", sa.String(40), nullable=False),
    sa.Column("started_at", sa.Float, nullable=False),
)
billing_events = sa.Table(                                                    # Dodo webhooks already handled, by webhook-id
    "billing_events", meta,
    sa.Column("id", sa.String(64), primary_key=True),
    sa.Column("kind", sa.String(60), nullable=False),
    sa.Column("sub_id", sa.String(40)),
    sa.Column("received_at", sa.Float, nullable=False),
)
earn_levels = sa.Table(                                                       # a clipper's level, and their application to get one
    "earn_levels", meta,
    sa.Column("user_id", sa.String(40), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
    sa.Column("status", sa.String(10), nullable=False, server_default="none"),     # none | pending | approved | rejected
    sa.Column("level", sa.String(10), nullable=False, server_default="silver"),    # silver | gold | elite, once approved
    sa.Column("page_url", sa.String(300), nullable=False, server_default=""),
    sa.Column("recording_url", sa.String(300), nullable=False, server_default=""), # a link to their 28-day insights recording
    sa.Column("sample_url", sa.String(300), nullable=False, server_default=""),    # their best edit
    sa.Column("niche", sa.String(40), nullable=False, server_default=""),
    sa.Column("followers", sa.Integer, nullable=False, server_default="0"),        # as they say; checked on the recording
    sa.Column("avg_views", sa.Integer, nullable=False, server_default="0"),
    sa.Column("note", sa.String(300), nullable=False, server_default=""),
    sa.Column("review_note", sa.String(300), nullable=False, server_default=""),
    sa.Column("applied_at", sa.Float),
    sa.Column("reviewed_at", sa.Float),
    sa.Column("reviewer", sa.String(40), nullable=False, server_default=""),
    sa.Column("updated_at", sa.Float, nullable=False),
)
earn_profiles = sa.Table(                                                     # a clipper's payout details and handles
    "earn_profiles", meta,
    sa.Column("user_id", sa.String(40), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
    sa.Column("display_name", sa.String(60), nullable=False, server_default=""),
    sa.Column("whatsapp", sa.String(24), nullable=False, server_default=""),
    sa.Column("upi", sa.String(80), nullable=False, server_default=""),
    sa.Column("youtube", sa.String(80), nullable=False, server_default=""),
    sa.Column("instagram", sa.String(80), nullable=False, server_default=""),
    sa.Column("x", sa.String(80), nullable=False, server_default=""),
    sa.Column("tiktok", sa.String(80), nullable=False, server_default=""),
    sa.Column("city", sa.String(60), nullable=False, server_default=""),
    sa.Column("updated_at", sa.Float, nullable=False),
    # "in" or "global": which version of the site the clipper uses ("global" = on the waitlist for USD campaigns)
    sa.Column("region", sa.String(8), nullable=False, server_default=""),
)
earn_members = sa.Table(                                                      # who joined which campaign
    "earn_members", meta,
    sa.Column("campaign_id", sa.String(24), sa.ForeignKey("earn_campaigns.id", ondelete="CASCADE"), primary_key=True),
    sa.Column("user_id", sa.String(40), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
    sa.Column("joined_at", sa.Float, nullable=False),
)
earn_submissions = sa.Table(                                                  # one posted clip, sent in for payment
    "earn_submissions", meta,
    sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
    sa.Column("campaign_id", sa.String(24), sa.ForeignKey("earn_campaigns.id", ondelete="CASCADE"), nullable=False, index=True),
    sa.Column("user_id", sa.String(40), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
    sa.Column("platform", sa.String(12), nullable=False),                     # youtube | instagram | x | tiktok
    sa.Column("url", sa.String(400), nullable=False),
    sa.Column("video_key", sa.String(80), nullable=False),                    # platform:id, the same clip sent twice is refused
    sa.Column("note", sa.String(300), nullable=False, server_default=""),
    sa.Column("submitted_at", sa.Float, nullable=False),
    sa.Column("posted_at", sa.Float),                                         # from the platform when it can tell us
    sa.Column("views", sa.Integer, nullable=False, server_default="0"),
    sa.Column("views_at", sa.Float),
    sa.Column("views_source", sa.String(10), nullable=False, server_default=""),   # api | manual
    sa.Column("checks", sa.Text, nullable=False, server_default="{}"),        # what the automatic cross-check found (JSON)
    sa.Column("has_proof", sa.Boolean, nullable=False, server_default=sa.false()),
    sa.Column("status", sa.String(10), nullable=False, server_default="pending", index=True),  # pending | approved | rejected | paid
    sa.Column("amount", sa.Float, nullable=False, server_default="0"),        # fixed when approved
    sa.Column("review_note", sa.String(300), nullable=False, server_default=""),
    sa.Column("reviewed_at", sa.Float),
    sa.Column("payout_id", sa.Integer),
    sa.UniqueConstraint("campaign_id", "video_key", name="earn_one_clip_once"),
)
earn_payouts = sa.Table(                                                      # money sent to a clipper
    "earn_payouts", meta,
    sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
    sa.Column("user_id", sa.String(40), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
    sa.Column("amount", sa.Float, nullable=False),
    sa.Column("method", sa.String(20), nullable=False, server_default="UPI"),
    sa.Column("ref", sa.String(80), nullable=False, server_default=""),       # UTR or transaction id
    sa.Column("upi", sa.String(80), nullable=False, server_default=""),
    sa.Column("clips", sa.Integer, nullable=False, server_default="0"),
    sa.Column("created_at", sa.Float, nullable=False),
    sa.Column("admin_id", sa.String(40), nullable=False, server_default=""),
)

earn_deductions = sa.Table(                                                   # taken from a clipper's next payout (Pro from payout)
    "earn_deductions", meta,
    sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
    sa.Column("user_id", sa.String(40), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
    sa.Column("amount", sa.Float, nullable=False),
    sa.Column("kind", sa.String(20), nullable=False, server_default="pro"),
    sa.Column("note", sa.String(120), nullable=False, server_default=""),
    sa.Column("created_at", sa.Float, nullable=False),
    sa.Column("payout_id", sa.Integer, nullable=True, index=True),             # set when the payout it came out of is sent
)

earn_stories = sa.Table(                                                      # a paid clipper's own video about how it went
    "earn_stories", meta,
    sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
    sa.Column("user_id", sa.String(40), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
    sa.Column("video_url", sa.String(400), nullable=False),
    sa.Column("line", sa.String(140), nullable=False, server_default=""),
    sa.Column("consent", sa.Boolean, nullable=False, server_default=sa.false()),   # may be shown on the website and social media
    sa.Column("status", sa.String(10), nullable=False, server_default="new", index=True),   # new | featured | hidden
    sa.Column("created_at", sa.Float, nullable=False),
    sa.Column("reviewed_at", sa.Float),
)

def init():
    meta.create_all(engine)
    _add_missing_columns()


def _add_missing_columns():
    """A column added to a table in this file after the table was first made is added to the database too.
    create_all makes missing tables but never changes one that exists, so a newer ClipKontrast would otherwise
    ask an older database for a column it doesn't have. Only columns that may be empty or have a default are
    added (every new column is written that way), on SQLite and PostgreSQL alike."""
    insp = sa.inspect(engine)
    for table in meta.sorted_tables:
        if not insp.has_table(table.name):
            continue
        have = {c["name"] for c in insp.get_columns(table.name)}
        for col in table.columns:
            if col.name in have or (not col.nullable and col.server_default is None):
                continue
            kind = col.type.compile(dialect=engine.dialect)
            default = ""
            if col.server_default is not None:
                arg = col.server_default.arg
                value = arg.text if hasattr(arg, "text") else str(arg)
                default = " DEFAULT " + (value if value.replace(".", "", 1).isdigit() else "'" + value.replace("'", "''") + "'")
            ddl = f'ALTER TABLE {table.name} ADD COLUMN {col.name} {kind}{default}{"" if col.nullable else " NOT NULL"}'
            with engine.begin() as c:
                c.execute(sa.text(ddl))


def now() -> float:
    return time.time()
