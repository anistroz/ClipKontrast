"""Reels in a real browser: Create, the swipe through the styles, the editor, My reels, Styles (tests/reels_ui.cjs).
The pictures are stand-ins, so no engine, model or AI key is needed. Usage: test_reels_ui.py <project root>"""
import os
import subprocess
import sys
import tempfile
import time
import urllib.request

ROOT = sys.argv[1] if len(sys.argv) > 1 else "."
PORT = 8829
BASE = f"http://127.0.0.1:{PORT}"
data = tempfile.mkdtemp(prefix="ck-reels-ui-")
env = {**os.environ, "CLIPKONTRAST_DATA": data, "DATABASE_URL": "", "CLIPKONTRAST_ACCOUNTS": "0", "CLIPKONTRAST_FETCH_MODEL": "0", "CLIPKONTRAST_WHISPER": "0",
       "CLIPKONTRAST_UPDATE_CHECK": "0", "CLIPKONTRAST_AUTO_RELOAD": "0", "CLIPKONTRAST_OPEN_BROWSER": "0", "CLIPKONTRAST_AI_KEY": "", "CLIPKONTRAST_AI_MODELS": "",
       "CLIPKONTRAST_PORT": str(PORT), "CLIPKONTRAST_PUBLIC_URL": BASE}
ids = subprocess.run([sys.executable, "tests/reels_seed.py"], cwd=ROOT, check=True, env=env, capture_output=True, text=True).stdout.split()[-2:]
srv = subprocess.Popen([sys.executable, "-m", "studio.server"], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env)
try:
    for _ in range(60):
        try:
            urllib.request.urlopen(BASE + "/healthz", timeout=2)
            break
        except Exception:  # noqa: BLE001
            time.sleep(1)
    shots = os.environ.get("CK_SHOTS") or tempfile.mkdtemp(prefix="ck-reels-shots-")
    code = subprocess.run(["node", "tests/reels_ui.cjs", BASE, shots, *ids], cwd=ROOT, timeout=300).returncode
finally:
    srv.terminate()
    try:
        srv.wait(10)
    except subprocess.TimeoutExpired:
        srv.kill()
sys.exit(code)
