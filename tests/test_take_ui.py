"""Add your take in a real browser with a pretend camera and microphone (tests/take_ui.cjs): recording, changing, a phone video,
taking it off, a blocked camera. No speech model or AI key is needed. Usage: test_take_ui.py <project root>"""
import os
import subprocess
import sys
import tempfile
import time
import urllib.request

ROOT = sys.argv[1] if len(sys.argv) > 1 else "."
PORT = 8834
BASE = f"http://127.0.0.1:{PORT}"
data = tempfile.mkdtemp(prefix="ck-take-ui-")
env = {**os.environ, "CLIPKONTRAST_DATA": data, "DATABASE_URL": "", "CLIPKONTRAST_ACCOUNTS": "0", "CLIPKONTRAST_FETCH_MODEL": "0", "CLIPKONTRAST_WHISPER": "0",
       "CLIPKONTRAST_UPDATE_CHECK": "0", "CLIPKONTRAST_AUTO_RELOAD": "0", "CLIPKONTRAST_OPEN_BROWSER": "0", "CLIPKONTRAST_AI_KEY": "", "CLIPKONTRAST_AI_MODELS": "",
       "CLIPKONTRAST_PORT": str(PORT), "CLIPKONTRAST_PUBLIC_URL": BASE}
ids = subprocess.run([sys.executable, "tests/take_seed.py"], cwd=ROOT, check=True, env=env, capture_output=True, text=True).stdout.split()[-1:]
srv = subprocess.Popen([sys.executable, "-m", "studio.server"], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env)
try:
    for _ in range(60):
        try:
            urllib.request.urlopen(BASE + "/healthz", timeout=2)
            break
        except Exception:  # noqa: BLE001
            time.sleep(1)
    shots = os.environ.get("CK_SHOTS") or tempfile.mkdtemp(prefix="ck-take-shots-")
    env["CK_PHONE"] = os.path.join(data, "phone.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=teal:s=360x640:d=2", "-f", "lavfi", "-i", "sine=500:d=2", "-pix_fmt", "yuv420p", "-c:a", "aac", env["CK_PHONE"]], check=True)
    code = subprocess.run(["node", "tests/take_ui.cjs", BASE, shots, *ids], cwd=ROOT, env=env, timeout=300).returncode
finally:
    srv.terminate()
    try:
        srv.wait(10)
    except subprocess.TimeoutExpired:
        srv.kill()
sys.exit(code)
