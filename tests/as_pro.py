# Copyright (c) 2026 ClipKontrast. All rights reserved. Not covered by the MIT License: see LICENSE-PRO.
"""For tests that use Pro features in the app: a data folder signed in to Pro, with a real signed licence for this
computer, and the code that starts the app trusting the test key that signed it. The key exists only in the test
(the app's trusted key is a constant: there is no setting for it).

    from as_pro import pro_app
    cmd = pro_app(data_folder)        # then Popen(cmd, ...) instead of [python, "-m", "studio.server"]

Also set CLIPKONTRAST_EARN_URL to an address nothing answers on, so the app keeps this licence instead of asking
the real website for a fresh one."""
import base64, hashlib, json, secrets, sys, time
from pathlib import Path

DEAD_SITE = "http://127.0.0.1:9"


def pro_app(data_dir) -> list:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from studio import license as lic, plans, pro
    priv, pub = lic.keygen()
    install = secrets.token_hex(16)
    dev = hashlib.sha256(f"{install}|{pro._machine()}".encode()).hexdigest()
    now = time.time()
    key = lic._crypto()[1].from_private_bytes(base64.b64decode(priv))
    body = "ck1." + base64.urlsafe_b64encode(json.dumps({"v": 1, "sub": "u_test", "dev": dev, "plan": "pro", "features": list(plans.PRO),
                                                         "pro_until": int(now + 30 * 86400), "iat": int(now), "exp": int(now + 30 * 86400),
                                                         "trial": False, "jti": "test"}, separators=(",", ":"), sort_keys=True).encode()).rstrip(b"=").decode()
    licence = body + "." + base64.urlsafe_b64encode(key.sign(body.encode())).rstrip(b"=").decode()
    Path(data_dir).mkdir(parents=True, exist_ok=True)
    (Path(data_dir) / "pro.json").write_text(json.dumps({"install": install, "token": "test-token", "license": licence,
                                                         "email": "pro@example.com", "seen": now}), encoding="utf-8")
    code = (f"import sys, runpy; sys.path.insert(0, '.')\nfrom studio import config\nconfig.LICENSE_PUBLIC_KEYS = [{pub!r}]\n"
            "runpy.run_module('studio.server', run_name='__main__')\n")
    return [sys.executable, "-c", code]
