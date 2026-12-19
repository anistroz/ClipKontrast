"""Security audit fixes: stronger password hashing (old hashes still work and are upgraded at sign-in),
no server software named in responses, and text from the server never inserted as markup.
Runs against the code directly, with its own empty data folder: nothing outside it is touched."""
import hashlib, os, pathlib, re, secrets, sys, tempfile
os.environ["CLIPKONTRAST_DATA"] = tempfile.mkdtemp(prefix="pc-sec-"); os.environ["DATABASE_URL"] = ""
sys.path.insert(0, ".")
import sqlalchemy as sa
from studio import auth, db
db.init()
ROOT = pathlib.Path(".")
fails = []
def check(n, ok, x=""):
    print(("PASS " if ok else "FAIL ") + n + (f"  {x}" if x else "")); ok or fails.append(n)


# ---------------------------------------------------------------- passwords
new = auth.hash_password("correct horse battery")
check("new passwords are hashed with scrypt at N=2^17", new.split("$")[:4] == ["scrypt", str(2 ** 17), "8", "1"], new[:30])
check("the right password matches", auth.verify_password("correct horse battery", new))
check("a wrong password does not", not auth.verify_password("correct horse batterY", new))
check("a new hash needs no upgrade", not auth.needs_rehash(new))
check("two hashes of one password differ (salted)", new != auth.hash_password("correct horse battery"))

salt = secrets.token_bytes(16)                                   # a hash stored before the cost went up
old = "scrypt$32768$8$1$" + salt.hex() + "$" + hashlib.scrypt(b"old password 123", salt=salt, n=2 ** 15, r=8, p=1, dklen=32, maxmem=64 * 1024 * 1024).hex()
check("an old hash still verifies", auth.verify_password("old password 123", old))
check("an old hash is marked for upgrade", auth.needs_rehash(old))
check("a damaged hash is never accepted", not auth.verify_password("x", "scrypt$broken") and not auth.needs_rehash("scrypt$broken"))

u, _first = auth.signup("old@example.com", "old password 123", "Old")
with db.engine.begin() as c:
    c.execute(db.users.update().where(db.users.c.id == u.id).values(password_hash=old))
try:
    auth.login("old@example.com", "wrong password 1")
    check("a wrong password is refused for an old hash", False)
except auth.AuthError:
    with db.engine.connect() as c:
        kept = c.execute(sa.select(db.users.c.password_hash).where(db.users.c.id == u.id)).scalar()
    check("a wrong password is refused for an old hash, and nothing is rewritten", kept == old)
auth.login("old@example.com", "old password 123")
with db.engine.connect() as c:
    stored = c.execute(sa.select(db.users.c.password_hash).where(db.users.c.id == u.id)).scalar()
check("signing in with an old hash stores it again at today's cost", stored.split("$")[1] == str(2 ** 17) and stored != old)
check("the upgraded hash still signs in", auth.login("old@example.com", "old password 123").id == u.id)

# ---------------------------------------------------------------- server software not announced
src = (ROOT / "studio/server.py").read_text(encoding="utf-8")
runs = re.findall(r"uvicorn\.run\((.*?)\)\n", src, re.S)
check("every uvicorn start leaves out the Server header", runs and all("server_header=False" in r for r in runs), f"{len(runs)} starts")
for f in ("deploy/Caddyfile", "deploy/Caddyfile.origin"):
    t = (ROOT / f).read_text(encoding="utf-8")
    check(f"{f} removes Server and Via", "header -Server" in t and "header -Via" in t)

# ---------------------------------------------------------------- text from the server is escaped
launch = (ROOT / "web/launch.html").read_text(encoding="utf-8")
check("the launch page has an escaping helper", "const escH = " in launch)
check("the live campaign card escapes its cover and name", 'src="${escH(c.cover)}"' in launch and "${escH((c.creator_name || c.title)" in launch)
index = (ROOT / "web/index.html").read_text(encoding="utf-8")
check("channel pictures are escaped where they are shown", 'src="${p.pic}"' not in index and index.count('src="${esc(p.pic)}"') == 2)
check("picker pictures are escaped", 'src="${x.img}"' not in index and 'src="${esc(x.img)}"' in index)

print(f"\n{'ALL PASSED' if not fails else str(len(fails)) + ' FAILED: ' + ', '.join(fails)}")
sys.exit(1 if fails else 0)
