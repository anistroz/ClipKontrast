"""ClipKontrast Studio, the video editor at /studio/: served with the headers its video engine needs (cross-origin
isolation), any address inside it gets its page, a missing file is a 404 (never the page), nothing outside web/studio
can be reached, the app links to it, and an Earn-only website sends people to Earn. Without a build, a plain page says
to update. Uses a tiny fake build, so it runs without Node.
Usage: test_studio.py <project root>"""
import os, shutil, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path
import httpx
ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
fails = []


def check(name, ok, got=None):
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"   got {str(got)[:300]!r}"))
    ok or fails.append(name)


def serve(port, extra, root):
    data = tempfile.mkdtemp(prefix="ck-studio-")
    env = {**os.environ, "DATABASE_URL": "", "CLIPKONTRAST_FETCH_MODEL": "0", "CLIPKONTRAST_UPDATE_CHECK": "0", "CLIPKONTRAST_AUTO_RELOAD": "0",
           "CLIPKONTRAST_WHISPER": "0", "CLIPKONTRAST_DATA": data, "CLIPKONTRAST_PORT": str(port),
           "CLIPKONTRAST_PUBLIC_URL": f"http://127.0.0.1:{port}", **extra}
    # Studio is Pro: the app here is signed in to Pro (a website, accounts on, has no Pro locks)
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from as_pro import DEAD_SITE, pro_app
    cmd = [sys.executable, "-m", "studio.server"] if env.get("CLIPKONTRAST_ACCOUNTS") == "1" else pro_app(data)
    env.setdefault("CLIPKONTRAST_EARN_URL", DEAD_SITE)
    p = subprocess.Popen(cmd, cwd=root, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env)
    for _ in range(60):
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{port}/healthz", timeout=2); break
        except Exception:
            time.sleep(1)
    return p


def stop(p):
    p.terminate()
    try:
        p.wait(10)
    except subprocess.TimeoutExpired:
        p.kill()


# a copy of the project with a tiny fake Studio build in web/studio (the real one is made by `pnpm build` in editor/)
work = Path(tempfile.mkdtemp(prefix="ck-studio-src-"))
for d in ("studio", "web"):
    shutil.copytree(ROOT / d, work / d, ignore=shutil.ignore_patterns("studio" if d == "web" else "__pycache__", "node_modules"))
for f in ("requirements.txt",):
    if (ROOT / f).exists():
        shutil.copy(ROOT / f, work / f)
build = work / "web" / "studio"
(build / "assets").mkdir(parents=True)
(build / "index.html").write_text("<!doctype html><title>ClipKontrast Studio</title><div id=root></div>")
(build / "assets" / "index-abc123.js").write_text("console.log('studio')")
(build / "sw.js").write_text("// service worker")
(work / "web" / "secret.txt").write_text("not for the editor")

procs = []
try:
    local = serve(8851, {"CLIPKONTRAST_ACCOUNTS": "0"}, work); procs.append(local)
    B = "http://127.0.0.1:8851"
    r = httpx.get(B + "/studio", follow_redirects=False)
    check("/studio goes to /studio/", r.status_code in (307, 308) and r.headers["location"] == "/studio/", (r.status_code, r.headers.get("location")))
    r = httpx.get(B + "/studio/")
    h = r.headers
    check("the editor's page is served", r.status_code == 200 and "ClipKontrast Studio" in r.text, r.status_code)
    check("...cross-origin isolated, for the video engine",
          (h.get("cross-origin-opener-policy"), h.get("cross-origin-embedder-policy")) == ("same-origin", "require-corp"), dict(h))
    csp = h.get("content-security-policy", "")
    check("...with its own policy: WebAssembly and workers allowed, no other site's scripts",
          "'wasm-unsafe-eval'" in csp and "worker-src 'self' blob:" in csp and "script-src 'self'" in csp and "https://" not in csp.split("connect-src")[0], csp)
    check("...and the camera and microphone can be asked for (Record)", "camera=(self)" in h.get("permissions-policy", ""), h.get("permissions-policy"))
    check("the page itself isn't kept by the browser, so an update shows", h.get("cache-control") == "no-cache", h.get("cache-control"))
    a = httpx.get(B + "/studio/assets/index-abc123.js")
    check("a built file is served with its type and kept for good (its name changes with each build)",
          a.status_code == 200 and a.headers["content-type"].startswith("text/javascript") and "immutable" in a.headers.get("cache-control", ""), (a.status_code, dict(a.headers)))
    check("an address inside the editor gets its page", httpx.get(B + "/studio/editor/anything").text.count("ClipKontrast Studio") == 1)
    check("a missing file is a 404, not the page", httpx.get(B + "/studio/assets/missing-file.js").status_code == 404)
    for bad in ("/studio/../secret.txt", "/studio/%2e%2e/secret.txt", "/studio/..%2fsecret.txt"):
        r = httpx.get(B + bad)
        check(f"nothing outside the editor's folder: {bad}", "not for the editor" not in r.text, (r.status_code, r.text[:80]))
    check("the rest of the app keeps its strict policy", "wasm-unsafe-eval" not in httpx.get(B + "/app").headers.get("content-security-policy", ""))
    check("the app's sidebar links to Studio", 'href="/studio/"' in (work / "web" / "index.html").read_text())
    stop(local); procs.remove(local)

    # an Earn-only website: the editor is in the free app, like the clip studio
    site = serve(8852, {"CLIPKONTRAST_ACCOUNTS": "1", "CLIPKONTRAST_EARN_ONLY": "1", "CLIPKONTRAST_EARN_URL": "http://127.0.0.1:8852"}, work); procs.append(site)
    cl = httpx.Client(base_url="http://127.0.0.1:8852", headers={"Origin": "http://127.0.0.1:8852"})
    cl.post("/api/auth/signup", json={"email": "s@example.com", "password": "test-pass-123"})
    r = cl.get("/studio/", follow_redirects=False)
    check("an Earn-only website sends people to Earn", r.status_code == 303 and r.headers["location"].startswith("/earn"), (r.status_code, r.headers.get("location")))
    stop(site); procs.remove(site)

    # no build: a page that says to update
    shutil.rmtree(build)
    bare = serve(8853, {"CLIPKONTRAST_ACCOUNTS": "0"}, work); procs.append(bare)
    r = httpx.get("http://127.0.0.1:8853/studio/")
    check("without a build, a plain page says to update ClipKontrast", r.status_code == 404 and "Update ClipKontrast" in r.text, (r.status_code, r.text[:120]))
finally:
    for p in procs:
        stop(p)
    shutil.rmtree(work, ignore_errors=True)
sys.exit(1 if fails else 0)
