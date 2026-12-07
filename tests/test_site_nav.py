"""The website's top bar in a browser: on /earn, /launch and the clip maker it fits at every screen width from a small
phone to a big monitor (nothing spills out; what doesn't fit goes into the menu), is the same size and in the same place on
every page, reads logo · For Clippers | For Brands · sections, and its phone menu opens and closes.
Usage: test_site_nav.py <project root>"""
import os, subprocess, sys, tempfile, time, urllib.request
ROOT = sys.argv[1] if len(sys.argv) > 1 else "."
PORT = 8864
SITE = f"http://127.0.0.1:{PORT}"
env = {**os.environ, "DATABASE_URL": "", "CLIPKONTRAST_FETCH_MODEL": "0", "CLIPKONTRAST_UPDATE_CHECK": "0", "CLIPKONTRAST_AUTO_RELOAD": "0",
       "CLIPKONTRAST_WHISPER": "0", "CLIPKONTRAST_DATA": tempfile.mkdtemp(prefix="ck-site-nav-"), "CLIPKONTRAST_ACCOUNTS": "1",
       "CLIPKONTRAST_PORT": str(PORT), "CLIPKONTRAST_PUBLIC_URL": SITE}
srv = subprocess.Popen([sys.executable, "-m", "studio.server"], cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
ok = False
try:
    for _ in range(60):
        try:
            urllib.request.urlopen(SITE + "/healthz", timeout=2); break
        except Exception:
            time.sleep(1)
    r = subprocess.run(["node", "tests/site_nav.cjs", SITE], cwd=ROOT, capture_output=True, text=True, timeout=600)
    print(r.stdout + r.stderr[-2000:])
    ok = r.returncode == 0 and "FAIL" not in r.stdout and "PASS" in r.stdout
finally:
    srv.terminate()
print("\n" + ("ALL PASSED" if ok else "FAILED"))
sys.exit(0 if ok else 1)
