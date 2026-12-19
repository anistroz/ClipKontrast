"""Website basics on a throwaway Earn-only site, the way clipkontrast.com runs: a page that doesn't exist gets a real
404 page (signed out and signed in), while the API keeps its JSON answers; every public page has a title, a description,
a favicon, a viewport and a phone menu or a page of its own; footers link only to pages that exist; and the copyright
year is filled in, never typed. Usage: test_site_basics.py <project root>"""
import os, re, subprocess, sys, tempfile, time, urllib.request
import httpx
ROOT = sys.argv[1] if len(sys.argv) > 1 else "."
PORT = 8873
SITE = f"http://127.0.0.1:{PORT}"
env = {**os.environ, "DATABASE_URL": "", "CLIPKONTRAST_FETCH_MODEL": "0", "CLIPKONTRAST_UPDATE_CHECK": "0", "CLIPKONTRAST_AUTO_RELOAD": "0",
       "CLIPKONTRAST_WHISPER": "0", "CLIPKONTRAST_DATA": tempfile.mkdtemp(prefix="ck-site-basics-"), "CLIPKONTRAST_ACCOUNTS": "1",
       "CLIPKONTRAST_PORT": str(PORT), "CLIPKONTRAST_PUBLIC_URL": SITE, "CLIPKONTRAST_EARN_ONLY": "1", "CLIPKONTRAST_VERIFY_EMAIL": "0",
       "CLIPKONTRAST_EARN_URL": SITE}
fails = []
def check(name, ok, got=""):
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"   got {got!r}"[:300]))
    if not ok: fails.append(name)
srv = subprocess.Popen([sys.executable, "-m", "studio.server"], cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    for _ in range(60):
        try:
            urllib.request.urlopen(SITE + "/healthz", timeout=2); break
        except Exception:
            time.sleep(1)
    page = {"Accept": "text/html,application/xhtml+xml"}
    anon = httpx.Client(base_url=SITE, timeout=30, headers={"Origin": SITE})

    # ---- a page that doesn't exist
    r = anon.get("/this-page-does-not-exist", headers=page)
    check("signed out: a missing page is a 404, not a sign-in error", r.status_code == 404, r.status_code)
    check("signed out: the 404 is a real page with links back in", "<html" in r.text and "Page not found" in r.text and 'href="/earn"' in r.text, r.text[:120])
    r = anon.get("/some/deep/missing/path", headers=page)
    check("a deep missing path is the 404 page too", r.status_code == 404 and "Page not found" in r.text, r.status_code)
    r = anon.get("/api/this-does-not-exist")
    check("the API still answers in JSON, not with the page", r.headers.get("content-type", "").startswith("application/json"), r.headers.get("content-type"))
    r = anon.get("/brand/no-such-picture.png", headers={"Accept": "image/*"})
    check("a missing picture is a plain 404, not the page", r.status_code == 404 and "<html" not in r.text, (r.status_code, r.text[:60]))
    me = httpx.Client(base_url=SITE, timeout=30, headers={"Origin": SITE})
    me.post("/api/auth/signup", json={"email": "site@example.com", "password": "test-pass-123"})
    r = me.get("/nope-not-here", headers=page)
    check("signed in: a missing page is the same 404 page", r.status_code == 404 and "Page not found" in r.text, r.status_code)
    r = anon.get("/app", headers=page, follow_redirects=False)
    check("pages that need sign-in still ask for it", r.status_code in (303, 307, 401), r.status_code)

    # ---- every public page
    for p in ("/", "/earn", "/launch", "/download", "/pro", "/report", "/login", "/signup", "/reset", "/privacy", "/terms", "/refunds", "/contact", "/link"):
        h = anon.get(p, headers=page, follow_redirects=True).text
        check(f"{p}: title, description, favicon and viewport", all(x in h for x in ("<title>", 'name="description"', 'rel="icon"', 'name="viewport"')),
              [x for x in ("<title>", 'name="description"', 'rel="icon"', 'name="viewport"') if x not in h])
        check(f"{p}: no copyright year typed in by hand", not re.search(r"©\s*20\d\d", h), re.findall(r"©\s*20\d\d", h))
    for p in ("/earn", "/launch", "/download", "/pro", "/report"):
        h = anon.get(p, headers=page).text
        check(f"{p}: the shared top bar with its phone menu", 'class="menu-btn"' in h and "/assets/sitenav.js" in h)
        check(f"{p}: has a footer", "<footer" in h)
    h = anon.get("/privacy", headers=page).text
    check("legal footer: no links to sections that no longer exist", not re.search(r'href="/#(features|live|open)"', h), re.findall(r'href="/#\w+"', h))
finally:
    srv.terminate()
print("\n" + ("ALL PASSED" if not fails else f"{len(fails)} FAILED"))
sys.exit(1 if fails else 0)
