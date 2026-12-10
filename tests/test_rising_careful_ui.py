"""Rising now and Careful mode in a browser: Rising now on Home (cards, pace, Clip this), Fast or Careful in a
streamer's Setup (saved, its own settings, the clip words active in both), the batches on the recording card.
Starts the app with one streamer who has a YouTube channel; YouTube's answers are stood in for in the browser.
Usage: test_rising_careful_ui.py <project root>"""
import os, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path
ROOT = sys.argv[1] if len(sys.argv) > 1 else "."
PORT = 8873
APP = f"http://127.0.0.1:{PORT}"
SHOTS = Path(os.environ.get("CK_SHOTS") or tempfile.mkdtemp(prefix="ck-rise-shots-"))
data = tempfile.mkdtemp(prefix="ck-rise-ui-")
env = {**os.environ, "DATABASE_URL": "", "CLIPKONTRAST_FETCH_MODEL": "0", "CLIPKONTRAST_UPDATE_CHECK": "0", "CLIPKONTRAST_AUTO_RELOAD": "0",
       "CLIPKONTRAST_WHISPER": "0", "CLIPKONTRAST_DATA": data, "CLIPKONTRAST_ACCOUNTS": "0", "CLIPKONTRAST_PORT": str(PORT),
       "CLIPKONTRAST_PUBLIC_URL": APP}
seed = r'''
import sys; sys.path.insert(0, ".")
from studio import auth, ctx, db, creators
db.init()
with ctx.as_user(auth.local_user().id):
    creators.create({"name": "Rohit Plays", "channels": {"youtube": "https://www.youtube.com/@example1"}})
'''
subprocess.run([sys.executable, "-c", seed], cwd=ROOT, env=env, check=True, capture_output=True, text=True)
app = subprocess.Popen([sys.executable, "-m", "studio.server"], cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    for _ in range(60):
        try:
            urllib.request.urlopen(APP + "/healthz", timeout=2); break
        except Exception:
            time.sleep(1)
    r = subprocess.run(["node", str(Path(ROOT) / "tests" / "rising_careful_ui.cjs"), APP, str(SHOTS)], cwd=ROOT, capture_output=True, text=True, timeout=300)
    print(r.stdout + r.stderr[-2000:])
    print(f"  screenshots: {SHOTS}")
    ok = r.returncode == 0 and "FAIL" not in r.stdout
finally:
    app.terminate()
print("\n" + ("ALL PASSED" if ok else "FAILED"))
sys.exit(0 if ok else 1)
