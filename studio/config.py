"""All settings come from environment variables (or a .env file next to the project), so the same code runs
on a laptop and on a server. Nothing here is specific to one machine."""
import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _load_dotenv():
    f = ROOT / ".env"
    if not f.exists():
        return
    for line in f.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


_load_dotenv()
env = os.environ.get


_kept: dict = {}


def _keep(key, make, seconds=60):
    """Settings read from files (keys, the Google client) are looked at once a minute, not on every request."""
    import time
    got = _kept.get(key)
    if not got or time.time() - got[0] > seconds:
        got = _kept[key] = (time.time(), make())
    return got[1]


def _secret(var: str, file_var: str, pattern: str = r"\S{16,}") -> str:
    """A secret given directly (VAR) or as a path to a file holding it (VAR_FILE)."""
    return _keep(("secret", var, file_var), lambda: _read_secret(var, file_var, pattern))


def _read_secret(var: str, file_var: str, pattern: str) -> str:
    if env(var):
        return env(var).strip()
    path = env(file_var)
    if path and Path(path).exists():
        text = Path(path).read_text(encoding="utf-8", errors="ignore")
        m = re.search(pattern, text)
        return m.group(0) if m else text.strip().strip('"')
    return ""


# ---------------------------------------------------------------- where things live
# Everything ClipKontrast keeps is in one folder. Which one: CLIPKONTRAST_DATA in .env if it is set; otherwise the folder the
# owner chose in Settings, Storage (kept in storage.json); otherwise "data" inside ClipKontrast's own folder.
STORAGE_FILE = Path(env("CLIPKONTRAST_STORAGE_FILE") or ROOT / "storage.json")

# ---------------------------------------------------------------- the Windows app (ClipKontrast-Setup.exe)
# Its launcher (packaging/windows/ClipKontrast.cmd) says so, and where it is installed. The version is written by
# the build into the code folder; updates replace that folder (studio/selfupdate.py).
INSTALLED = env("CLIPKONTRAST_INSTALLED") == "1"
INSTALL_DIR = Path(env("CLIPKONTRAST_INSTALL_DIR") or ROOT.parent)
try:
    APP_VERSION = (ROOT / "VERSION").read_text(encoding="utf-8").strip()[:40]
except OSError:
    APP_VERSION = ""
UPDATE_MANIFEST = (env("CLIPKONTRAST_UPDATE_MANIFEST")
                   or "https://github.com/anistroz/clipkontrast/releases/latest/download/latest.json").strip()


# What ClipKontrast itself keeps in its folder. Only these are ever moved or counted: someone may have chosen a
# folder that also holds their own files (D:\Videos, a whole drive), and those are never touched.
OWN_NAMES = {"users", "models", "tmp", "fonts", "earn", "sfx", "logs", "bug-shots", "resume-recordings", "ai.json", "apps.json",
             "autoreport.json", "link.key", "posts.json", ".clipkontrast-folder"}


def own_items(folder: Path) -> list:
    """ClipKontrast's own things in this folder (never anything else that happens to be there)."""
    try:
        return [p for p in Path(folder).iterdir() if p.name in OWN_NAMES or p.name.startswith("clipkontrast.db")]
    except OSError:
        return []


def _move_folder(old: Path, new: Path) -> bool:
    """Move ClipKontrast's own things from the old folder into the new one. Done at start, before anything is open.
    True when nothing is left behind; anything that could not be moved stays where it was and is tried again next
    start. Other files in the old folder (the person's own) stay where they are."""
    import shutil
    if not old.is_dir() or old.resolve() == new.resolve():
        return True
    items = own_items(old)
    if items:
        print(f"\n  Moving ClipKontrast's folder to {new} ({len(items)} things). This is done once and can take a while...", flush=True)
    done = True
    for i, item in enumerate(items, 1):
        target = new / item.name
        try:
            if target.exists() and item.is_dir():
                for sub in item.iterdir():           # the folder is already there (made empty, or half moved): fill it
                    if not (target / sub.name).exists():
                        shutil.move(str(sub), str(target / sub.name))
                if not any(item.iterdir()):
                    item.rmdir()
                else:
                    done = False
            elif not target.exists():
                shutil.move(str(item), str(target))
            else:
                done = False
        except OSError as e:
            print(f"  Could not move {item.name}: {e}", flush=True)
            done = False
        print(f"  Moved {i} of {len(items)}: {item.name}", flush=True)       # the app's window shows how far it has got
    if done:
        try:
            old.rmdir()
        except OSError:
            pass
        print("  Moved.\n", flush=True)
    return done


# The installed app also notes where its folder is in the person's own profile, outside ClipKontrast's folder. If the
# note in ClipKontrast's folder is ever lost (a reinstall, a cleanup), the next start finds the folder with the videos,
# clips, settings and keys again, instead of starting empty as if they were gone.
LAST_DATA_FILE = Path(env("CLIPKONTRAST_LAST_DATA_FILE") or Path.home() / ".clipkontrast" / "last-data.json")


def _last_data(default: Path):
    """The folder used before, when the default one is empty (nothing saved there yet) and that one still has
    ClipKontrast's database in it. None otherwise."""
    if not (INSTALLED or env("CLIPKONTRAST_LAST_DATA_FILE")):
        return None
    try:
        last = Path(json.loads(LAST_DATA_FILE.read_text(encoding="utf-8")).get("path") or "")
    except (OSError, ValueError, AttributeError):
        return None
    if not str(last) or str(last) == "." or (default / "clipkontrast.db").exists():
        return None
    try:
        if last.resolve() == default.resolve() or not (last / "clipkontrast.db").is_file():
            return None
    except OSError:
        return None
    return last


def note_data_folder():
    """Remember where ClipKontrast's folder is, for _last_data(). Called once ClipKontrast has started."""
    if not (INSTALLED or env("CLIPKONTRAST_LAST_DATA_FILE")) or DATA_FROM == "env":
        return
    try:
        LAST_DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
        LAST_DATA_FILE.write_text(json.dumps({"path": str(DATA_DIR.resolve())}), encoding="utf-8")
    except OSError:
        pass


def _data_folder():
    if env("CLIPKONTRAST_DATA"):
        return Path(env("CLIPKONTRAST_DATA")), "env"
    try:
        chosen = json.loads(STORAGE_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        chosen = {}
    if not chosen.get("path"):
        # The Windows app keeps its data next to its code, not inside it, so an update can replace the code folder
        default = Path(env("CLIPKONTRAST_DEFAULT_DATA") or ROOT / "data")
        found = _last_data(default)
        if found:                                    # the choice was lost (a reinstall): the folder in use before
            try:
                STORAGE_FILE.write_text(json.dumps({"path": str(found)}, indent=1), encoding="utf-8")
            except OSError:
                pass
            print(f"\n  Using ClipKontrast's folder from before: {found}\n", flush=True)
            return found, "chosen"
        return default, "default"
    new = Path(chosen["path"])
    try:
        new.mkdir(parents=True, exist_ok=True)
    except OSError:
        raise SystemExit(f"\n  ClipKontrast's folder is set to {new}, and that can't be reached right now.\n"
                         f"  Connect that drive and start ClipKontrast again, or delete {STORAGE_FILE} to go back to the\n"
                         f"  folder inside ClipKontrast (your videos and clips stay where they are).\n")
    if chosen.get("move_from"):
        if _move_folder(Path(chosen["move_from"]), new):
            STORAGE_FILE.write_text(json.dumps({"path": str(new)}, indent=1), encoding="utf-8")
    return new, "chosen"


DATA_DIR, DATA_FROM = _data_folder()
USERS_DIR = DATA_DIR / "users"          # users/<user id>/{creators,jobs,accounts}
MODELS_DIR = Path(env("CLIPKONTRAST_MODELS") or DATA_DIR / "models")
TMP_DIR = DATA_DIR / "tmp"
FONTS_DIR = DATA_DIR / "fonts"          # caption fonts, copied from studio/fonts so every server renders the same
# YouTube already has a word-by-word transcript of most videos. With this on, that is what the AI reads to find the
# clips (seconds instead of transcribing hours), and our own model is run only on the clips themselves.
YT_TRANSCRIPT = env("CLIPKONTRAST_YT_TRANSCRIPT", "1") != "0"
# the compact model for processors; a machine with a graphics card sets CLIPKONTRAST_ASR_MODEL to the full-precision one
ASR_MODEL_NAME = env("CLIPKONTRAST_ASR_MODEL", "sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8")
ASR_MODEL_DIR = MODELS_DIR / ASR_MODEL_NAME
DATABASE_URL = env("DATABASE_URL") or f"sqlite:///{(DATA_DIR / 'clipkontrast.db').as_posix()}"
# Commercials and "be right back" screens are stitched into streams. A clip taken from one is worthless, so those
# seconds can be found and left out. It is off by default: it reads the whole video once, which is not free, and
# a video that is meant to be still must not lose its clips. CLIPKONTRAST_SKIP_STATIC=1 turns it on.
# The threshold is the mean luma difference between frames: under it, nothing moved.
SKIP_STATIC = env("CLIPKONTRAST_SKIP_STATIC", "0") == "1"
STATIC_THRESHOLD = float(env("CLIPKONTRAST_STATIC_THRESHOLD", "0.4"))
STATIC_MIN_SECONDS = float(env("CLIPKONTRAST_STATIC_MIN_SECONDS", "6"))
# How long one AI answer may take on a live stream. It is short on purpose: while the AI thinks, the
# recording carries on, so a slow answer costs a check, not the stream.
LIVE_AI_TIMEOUT = float(env("CLIPKONTRAST_LIVE_AI_TIMEOUT", "45"))
# Ollama answers only as many questions at once as it has slots (OLLAMA_NUM_PARALLEL, 4 unless set otherwise). On a
# live stream ClipKontrast waits for one of those slots itself, and only while enough time would still be left for the
# answer (an answer from a model on this machine takes 20 to 35 seconds). Ordinary videos never wait for a slot.
LOCAL_AI_SLOTS = max(1, int(env("CLIPKONTRAST_LOCAL_AI_SLOTS") or env("OLLAMA_NUM_PARALLEL") or "4"))
LOCAL_AI_ANSWER_SECS = float(env("CLIPKONTRAST_LOCAL_AI_ANSWER_SECS", "35"))

for d in (USERS_DIR, MODELS_DIR, TMP_DIR, FONTS_DIR):
    d.mkdir(parents=True, exist_ok=True)


def user_dir(uid: str) -> Path:
    if not re.fullmatch(r"[A-Za-z0-9_]{6,40}", uid or ""):
        raise ValueError("bad user id")
    return USERS_DIR / uid


# ---------------------------------------------------------------- the site
HOST = env("CLIPKONTRAST_HOST", "127.0.0.1")
PORT = int(env("CLIPKONTRAST_PORT") or "8765")
PUBLIC_URL = (env("CLIPKONTRAST_PUBLIC_URL") or f"http://127.0.0.1:{PORT}").rstrip("/")   # e.g. https://clipkontrast.com
HTTPS = PUBLIC_URL.startswith("https://")
SESSION_DAYS = int(env("CLIPKONTRAST_SESSION_DAYS", "30"))
# Accounts are off by default: ClipKontrast opens straight into the dashboard, with no sign-in, which is what you want
# on your own computer. On a server that other people can reach, set CLIPKONTRAST_ACCOUNTS=1: everyone then signs up
# and signs in, and each person only sees their own videos.
ACCOUNTS = env("CLIPKONTRAST_ACCOUNTS", "0") == "1"
# Earn (paid clipping campaigns) lives on one public website. EARN_ONLY=1 on that website turns clip-making off for
# everyone but admins, so the server only does the light work (accounts, campaigns, links, payouts) and people make
# clips on their own computers with the free download. EARN_URL is where the downloaded app sends people to earn.
EARN_ONLY = env("CLIPKONTRAST_EARN_ONLY", "0") == "1"
EARN_URL = (env("CLIPKONTRAST_EARN_URL") or "https://clipkontrast.com").rstrip("/")
# The buttons along the top of the dashboard: where to follow its maker (feedback goes there too), and optionally the
# project's code (off by default: clippers are sent to the download folder and the Earn page, not to the code).
REPO_URL = env("CLIPKONTRAST_REPO_URL", "").strip()
FOLLOW_URL = env("CLIPKONTRAST_FOLLOW_URL", "https://www.instagram.com/anistroz.ai/").strip()
# where every "Download" button goes: the folder with the clip maker's zip and the setup guide
DOWNLOAD_URL = (env("CLIPKONTRAST_DOWNLOAD_URL") or EARN_URL + "/download").strip()
# the setup guide (and older downloads), linked from the download page
GUIDE_URL = (env("CLIPKONTRAST_GUIDE_URL") or "https://drive.google.com/drive/folders/1BMRVHQ7vFiOQhX7m5j6kl7zmDWWRz7eq?usp=drive_link").strip()
# Where the apps are published (each new version, built and tested by .github/workflows/windows-app.yml). The
# download page's buttons go through this site (/download/windows ...), which sends the browser straight to the file.
RELEASES_URL = (env("CLIPKONTRAST_RELEASES_URL") or "https://github.com/anistroz/ClipKontrast/releases/latest/download/").strip()
APP_FILES = {"windows": "ClipKontrast-Setup.exe", "mac": "ClipKontrast-Mac-Linux.zip", "linux": "ClipKontrast-Mac-Linux.zip"}

# ---------------------------------------------------------------- limits (per user, and for the whole server)
# Your own ClipKontrast has no limits unless you set them: 0 (the default) means "none" for every limit below. The
# machine still protects itself: new work waits while the processor, memory or disk are nearly full (load.py).
_NONE = 10 ** 7                      # what "no limit" becomes: far beyond anything real, and still a plain number


def _limit(name: str, default: str = "0"):
    v = float(env(name) or default)
    return _NONE if v <= 0 else v


MAX_UPLOAD_MB = int(_limit("CLIPKONTRAST_MAX_UPLOAD_MB"))              # the largest video file someone may upload
# A big file is sent in pieces of this size and joined here, because web servers and CDNs in front of the app
# refuse very large single requests (Cloudflare stops at 100 MB).
UPLOAD_PART_MB = max(5, int(env("CLIPKONTRAST_UPLOAD_PART_MB", "40")))
# The most videos that may ever run at once. How many actually run is decided by how busy the machine is (load.py).
JOB_WORKERS = int(env("CLIPKONTRAST_JOB_WORKERS") or max(2, os.cpu_count() or 4))
MAX_ACTIVE_JOBS_PER_USER = int(_limit("CLIPKONTRAST_MAX_JOBS_PER_USER", "5"))    # videos sent and worked on at once
MAX_LIVE_TOTAL = int(env("CLIPKONTRAST_MAX_LIVE") or max(4, 2 * (os.cpu_count() or 4)))   # ceiling; real load decides below it
MAX_LIVE_PER_USER = int(_limit("CLIPKONTRAST_MAX_LIVE_PER_USER"))     # streams one person records at once
MAX_VIDEO_HOURS = _limit("CLIPKONTRAST_MAX_VIDEO_HOURS")              # longest video (or chosen part of one) that is processed
MAX_LIVE_HOURS = _limit("CLIPKONTRAST_MAX_LIVE_HOURS")                # a recording stops by itself after this long
MAX_USER_GB = _limit("CLIPKONTRAST_MAX_USER_GB")                      # disk space one account may fill
MAX_CREATORS = int(_limit("CLIPKONTRAST_MAX_CREATORS"))               # creators one account may add
ALLOWED_SITES = tuple(s.strip().lower() for s in env(
    "CLIPKONTRAST_ALLOWED_SITES", "youtube.com,youtu.be,twitch.tv,kick.com").split(",") if s.strip())

# ---------------------------------------------------------------- AI (bring your own key: see studio/ai.py)
# These are the starting values. Whatever is saved from the dashboard (Settings, AI) is used instead.
AI_PROVIDER = env("CLIPKONTRAST_AI_PROVIDER", "gemini").strip().lower()            # gemini, openai, xai, groq, openrouter, anthropic, ollama, custom
AI_MODELS = [m.strip() for m in env("CLIPKONTRAST_AI_MODELS", "").split(",") if m.strip()]   # tried in this order
AI_BASE_URL = env("CLIPKONTRAST_AI_BASE_URL", "").rstrip("/")                      # only for "custom", or to override a provider's address


def ai_key() -> str:
    return _secret("CLIPKONTRAST_AI_KEY", "CLIPKONTRAST_AI_KEY_FILE", r"\S{8,}")


def ai_ready() -> bool:
    from . import ai
    return ai.ready()


# ---------------------------------------------------------------- account emails (see mailer.py)
SMTP_HOST = env("CLIPKONTRAST_SMTP_HOST", "")
SMTP_PORT = int(env("CLIPKONTRAST_SMTP_PORT", "587"))
SMTP_USER = env("CLIPKONTRAST_SMTP_USER", "")
MAIL_FROM = env("CLIPKONTRAST_MAIL_FROM", "")
CONTACT_EMAIL = env("CLIPKONTRAST_CONTACT_EMAIL", "")
LEGAL_NAME = env("CLIPKONTRAST_LEGAL_NAME", "")            # the business that runs ClipKontrast, for the legal pages
LEGAL_COUNTRY = env("CLIPKONTRAST_LEGAL_COUNTRY", "")      # whose law applies, for the terms
# Set to 1 on a public site with email set up: password sign-ups must then confirm their address before clipping.
VERIFY_EMAIL = env("CLIPKONTRAST_VERIFY_EMAIL", "0") == "1"


def brevo_api_key() -> str:
    """Brevo's web API key (starts with xkeysib-). Sends over HTTPS, for servers whose host blocks the mail ports."""
    return _secret("CLIPKONTRAST_BREVO_API_KEY", "CLIPKONTRAST_BREVO_API_KEY_FILE", r"xkeysib-\S+")


# ---------------------------------------------------------------- payments (ClipKontrast Pro, through Dodo Payments)
# Dodo Payments is the merchant of record: it takes the payment (cards, UPI, wallets, from any country), charges and files
# the taxes, and pays out to the business. Test mode uses test.dodopayments.com and test cards; live mode real money.
DODO_MODE = "test" if (env("CLIPKONTRAST_DODO_MODE") or "live").strip().lower() == "test" else "live"
DODO_PRODUCT_MONTHLY = (env("CLIPKONTRAST_DODO_PRODUCT_MONTHLY") or "").strip()   # optional: a product made in Dodo's dashboard
DODO_PRODUCT_YEARLY = (env("CLIPKONTRAST_DODO_PRODUCT_YEARLY") or "").strip()     # (otherwise this code makes them once)
PRO_PRICE_MONTHLY = int(env("CLIPKONTRAST_PRO_MONTHLY_INR") or 199)          # rupees
PRO_PRICE_YEARLY = int(env("CLIPKONTRAST_PRO_YEARLY_INR") or 1499)
# Launch offer: the prices above for the first PRO_LAUNCH_SPOTS people who pay in rupees (theirs stays at that price, as
# Dodo renews each subscription at the price it started on); after that, new subscriptions cost these. 0 spots: no launch.
PRO_LAUNCH_SPOTS = int(env("CLIPKONTRAST_PRO_LAUNCH_SPOTS") or 100)
PRO_PRICE_MONTHLY_AFTER = int(env("CLIPKONTRAST_PRO_MONTHLY_INR_AFTER") or 299)
PRO_PRICE_YEARLY_AFTER = int(env("CLIPKONTRAST_PRO_YEARLY_INR_AFTER") or 2499)
PRO_PRICE_MONTHLY_USD = int(env("CLIPKONTRAST_PRO_MONTHLY_USD") or 9)      # dollars, for everyone outside India
PRO_PRICE_YEARLY_USD = int(env("CLIPKONTRAST_PRO_YEARLY_USD") or 79)
# A launch offer, only when all three are set: a discount code made in Dodo's dashboard, what it gives in a few words
# ("First month ₹199"), and the day it really ends (YYYY-MM-DD). The Pro page and the app show it until then, and the
# checkout applies the code by itself. Nothing is shown without a real end date.
PRO_OFFER_CODE = (env("CLIPKONTRAST_PRO_OFFER_CODE") or "").strip()
PRO_OFFER_TEXT = (env("CLIPKONTRAST_PRO_OFFER_TEXT") or "").strip()[:80]
PRO_OFFER_ENDS = (env("CLIPKONTRAST_PRO_OFFER_ENDS") or "").strip()


def dodo_api_key() -> str:
    """Dodo Payments' API key (Developer, API Keys in its dashboard), given directly or as a file. Never sent to a browser."""
    return _secret("CLIPKONTRAST_DODO_API_KEY", "CLIPKONTRAST_DODO_API_KEY_FILE", r"\S{16,}")


def dodo_webhook_secret() -> str:
    """The signing secret of the webhook added in Dodo's dashboard (starts with whsec_); every webhook is signed with it."""
    return _secret("CLIPKONTRAST_DODO_WEBHOOK_SECRET", "CLIPKONTRAST_DODO_WEBHOOK_SECRET_FILE", r"whsec_\S+")


# ---------------------------------------------------------------- Pro licences (studio/license.py, studio/pro.py)
# The website signs each app's licence with its private key; the app checks it with the public key built in here.
# Only the key(s) in this list are trusted: there is deliberately no setting to add one, so nobody can point their
# app at a key of their own. (python -m studio.license keygen makes a pair.)
LICENSE_PUBLIC_KEYS: list = ["bjUmntDpcaYTuHDWJZ7FH08ogIrD5T7B1rUwwXNfIRs="]     # clipkontrast.com's licence key (public)
# Pro's locks are on only while this is on (with the public key above). Off, every feature is open for everyone: in
# the app, on Earn (Pro-only campaigns are open to all) and in billing (no new Pro, nothing taken from payouts). A
# constant, not a setting: a setting could be turned off by anyone. Pro was on from 1 Dec 2026 and switched off on
# 11 Dec 2026, so everyone gets the full ClipKontrast; its code, plans and licences all stay, for turning it back on.
PRO_ON = False
PRO_TRIAL = False                  # the 3-day thank-you trial for people who used the app before Pro: ended on 3 Dec 2026, and any trial still running ends with it
PRO_LAUNCH = 1796113648.0          # 1 Dec 2026, 08:27 UTC, the release that switched Pro on: an app with videos from before it was in use before Pro (3 days of Pro once)


def license_private_key() -> str:
    """The website's licence-signing key (base64, or a PEM file), given directly or as a file. Never in an app."""
    return _secret("CLIPKONTRAST_LICENSE_KEY", "CLIPKONTRAST_LICENSE_KEY_FILE", r"\S{40,}")


def smtp_password() -> str:
    return _secret("CLIPKONTRAST_SMTP_PASSWORD", "CLIPKONTRAST_SMTP_PASSWORD_FILE", r"\S{4,}")


# ---------------------------------------------------------------- Google (sign in with Google, and connecting YouTube)
def google_client() -> tuple:
    """(client id, client secret). Either GOOGLE_CLIENT_ID/SECRET, or GOOGLE_CLIENT_FILE = the JSON Google lets you download."""
    return _keep("google", _read_google_client)


def _read_google_client() -> tuple:
    if env("GOOGLE_CLIENT_ID") and env("GOOGLE_CLIENT_SECRET"):
        return env("GOOGLE_CLIENT_ID").strip(), env("GOOGLE_CLIENT_SECRET").strip()
    path = env("GOOGLE_CLIENT_FILE")
    if path and Path(path).exists():
        try:
            data = json.loads(Path(path).read_text(encoding="utf-8"))
            web = data.get("web") or data.get("installed") or {}
            return web.get("client_id", ""), web.get("client_secret", "")
        except ValueError:
            pass
    return "", ""


# ---------------------------------------------------------------- video
MAX_SOURCE_HEIGHT = 1080
OUT_W, OUT_H, OUT_FPS = 1080, 1920, 30
