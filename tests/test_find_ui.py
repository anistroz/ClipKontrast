"""Find Moments in a browser: the "Find a moment" tab (the ask box, quick choices, the free plan's note), and a video
searched with it: the moments listed with how sure each is and what shows it, the stream map, ticking moments and
making them into clips, and looking again. Starts the app with one video already searched.
Usage: test_find_ui.py <project root>"""
import os, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path
ROOT = sys.argv[1] if len(sys.argv) > 1 else "."
PORT = 8841
APP = f"http://127.0.0.1:{PORT}"
SHOTS = Path(os.environ.get("CK_SHOTS") or tempfile.mkdtemp(prefix="ck-find-shots-"))
data = tempfile.mkdtemp(prefix="ck-find-ui-")
env = {**os.environ, "DATABASE_URL": "", "CLIPKONTRAST_FETCH_MODEL": "0", "CLIPKONTRAST_UPDATE_CHECK": "0", "CLIPKONTRAST_AUTO_RELOAD": "0",
       "CLIPKONTRAST_WHISPER": "0", "CLIPKONTRAST_DATA": data, "CLIPKONTRAST_ACCOUNTS": "0", "CLIPKONTRAST_PORT": str(PORT),
       "CLIPKONTRAST_PUBLIC_URL": APP}
seed = r'''
import sys, json; sys.path.insert(0, ".")
from pathlib import Path
from studio import auth, ctx, db, jobs
db.init()
u = auth.local_user()
with ctx.as_user(u.id):
    j = jobs.create({"type": "url", "url": "https://www.youtube.com/watch?v=m83xnDJjWws", "name": "x"},
                    {"find": "mizo doing shark mission", "max_clips": 6}, enqueue=False)
    ev = lambda said, chat, n, ch="", sc="": {"said": said, "chat": chat, "chat_n": n, "chapter": ch, "screen": sc}
    j.update(status="done", stage="Pick the moments to clip", progress=1.0, title="GTA 6 LIVE INDIA | Don't Miss This",
             uploader="Mizo Plays", duration=9799,
             moments=[{"id": "m01", "start": 6002.0, "end": 6033.0, "score": 92, "title": "Mizo vs the shark", "hook": "SHARK AA GAYA",
                       "description": "d", "hashtags": [], "reason": "Matches", "asked": "mizo doing shark mission", "picked": True,
                       "evidence": ev("dekho shaark aa gaya bhai shark", ["SHARK", "SHAAARK"], 31, "Shark mission", "yes")},
                      {"id": "m02", "start": 6070.0, "end": 6112.0, "score": 74, "title": "Shark mission: the escape", "hook": "BHAAGO",
                       "description": "d", "hashtags": [], "reason": "Matches", "asked": "mizo doing shark mission", "picked": True,
                       "evidence": ev("bhaago bhaago shark se bacho", ["bhaag mizo"], 12)},
                      {"id": "m03", "start": 1920.0, "end": 1950.0, "score": 22, "title": "kal shark dekhi thi", "hook": "", "description": "",
                       "hashtags": [], "reason": "Maybe", "asked": "mizo doing shark mission", "picked": False,
                       "evidence": ev("kal shark dekhi thi aquarium mein", [], 0)}],
             find={"query": "mizo doing shark mission", "kind": "event", "note": "", "status": "ready", "offset": 0, "base": 0,
                   "map": [0.05 + (0.9 if 98 <= i <= 99 else 0.7 if 99 < i <= 100 else 0.25 if i == 31 else 0.0) for i in range(160)],
                   "searched": {"seconds": 9799, "words": 41000, "chat": 4812, "chapters": 6, "marks": 1, "screen": True, "ai": True},
                   "closest": False, "meaning": "x"})
    jobs.save(j)
    print(j["id"])
'''
jid = subprocess.run([sys.executable, "-c", seed], cwd=ROOT, env=env, check=True, capture_output=True, text=True).stdout.strip().splitlines()[-1]
app = subprocess.Popen([sys.executable, "-m", "studio.server"], cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    for _ in range(60):
        try:
            urllib.request.urlopen(APP + "/healthz", timeout=2); break
        except Exception:
            time.sleep(1)
    r = subprocess.run(["node", str(Path(ROOT) / "tests" / "find_ui.cjs"), APP, str(SHOTS), jid], cwd=ROOT, capture_output=True, text=True, timeout=300)
    print(r.stdout + r.stderr[-2000:])
    print(f"  screenshots: {SHOTS}")
    ok = r.returncode == 0 and "FAIL" not in r.stdout
finally:
    app.terminate()
print("\n" + ("ALL PASSED" if ok else "FAILED"))
sys.exit(0 if ok else 1)
