"""The app's own window on Windows (studio/desktop.py), with a stand-in for pywebview and for the server, so it runs
anywhere: the window opens the app when the server is up, even when its first page is still loading and swallows the
first address (what left it on "Starting ClipKontrast…" after an update), opens it again after an update's restart,
and a watchdog brings the app back if the window ever stops showing it."""
import os, sys, threading, time, types
sys.path.insert(0, ".")
fails = []


def check(n, got, want=True):
    ok = want(got) if callable(want) else got == want
    print(("PASS " if ok else "FAIL ") + n + ("" if ok else f"   got {got!r}")); ok or fails.append(n)


class Event:
    def __init__(self): self.handlers = []
    def __iadd__(self, h): self.handlers.append(h); return self
    def fire(self): [h() for h in self.handlers]


class Window:
    def __init__(self, lose_first=1):
        self.url, self.loaded_url, self.lose, self.history = "about:blank", [], lose_first, []
        self.events = types.SimpleNamespace(loaded=Event())
    def load_url(self, u):
        self.history.append(("url", u))
        if self.lose > 0:              # the page that was still loading wins over this address
            self.lose -= 1
            return
        self.url = u
    def load_html(self, h):
        self.history.append(("html", h[-200:]))
        self.url = "about:blank"
    def get_current_url(self): return self.url
    def destroy(self): self.history.append(("destroy", ""))


class Server:
    """A stand-in server: comes up after `up_after` seconds, exits with `code` after `run_for` seconds (None: runs on)."""
    def __init__(self, up_after, run_for=None, code=0):
        self.t0, self.up_after, self.run_for, self.returncode, self.code = time.time(), up_after, run_for, None, code
    def is_up(self): return self.poll() is None and time.time() - self.t0 >= self.up_after
    def poll(self):
        if self.returncode is None and self.run_for is not None and time.time() - self.t0 >= self.run_for:
            self.returncode = self.code
        return self.returncode
    def wait(self, *a):
        while self.poll() is None: time.sleep(0.05)
        return self.returncode
    def terminate(self): self.returncode = 0
    def kill(self): self.returncode = -9


def run(window, servers, stop_after):
    """desktop._run_native with the stand-ins; returns once `stop_after` seconds have passed."""
    from studio import desktop
    queue = list(servers)
    cur = {"s": None}

    def start_server():
        cur["s"] = queue.pop(0) if queue else Server(0.2)
        return cur["s"]
    fake = types.ModuleType("webview")
    fake.settings = {}
    fake.create_window = lambda *a, **k: window

    def start(func, **k):
        threading.Timer(0.3, window.events.loaded.fire).start()   # the first page draws a moment later
        threading.Thread(target=func, daemon=True).start()
        time.sleep(stop_after)
    fake.start = start
    sys.modules["webview"] = fake
    desktop._start_server, desktop._swap, desktop._tail, desktop._note = start_server, lambda: None, lambda *a: "", lambda *a: None
    desktop._up = lambda: bool(cur["s"] and cur["s"].is_up())
    real_exit = os._exit
    os._exit = lambda code: None
    try:
        desktop._run_native()
    finally:
        os._exit = real_exit


def scenario(n):
    from studio import desktop
    if n == 1:      # the server comes up quickly while the first page is still loading: the first address is swallowed
        w = Window(lose_first=1); run(w, [Server(0.1)], 5.0)
        return [("the window opens the app even when the first address is swallowed by the page still loading", w.url == desktop.URL, w.url),
                ("...by asking again", sum(1 for k, _ in w.history if k == "url") >= 2, w.history)]
    if n == 2:      # an update: the server exits with the restart code and comes back slowly
        w = Window(lose_first=0); run(w, [Server(0.1, run_for=1.0, code=desktop.RESTART_CODE), Server(4.0)], 9.0)
        return [("after an update's restart, the window shows the app again (not the loading screen)", w.url == desktop.URL, w.url),
                ("...and said it was updating meanwhile", any(k == "html" and "Updating ClipKontrast" in v for k, v in w.history), w.history)]
    if n == 3:      # the window loses the app while it runs: the watchdog brings it back
        w = Window(lose_first=0)
        threading.Timer(2.0, lambda: setattr(w, "url", "about:blank")).start()
        run(w, [Server(0.1)], 8.0)
        return [("if the window stops showing the app while it runs, the watchdog opens it again", w.url == desktop.URL, w.url)]
    if n == 4:      # the server can't start
        w = Window(lose_first=0); run(w, [Server(5.0, run_for=0.5, code=1)], 3.0)
        return [("a server that can't start is said plainly in the window (no endless loading screen)",
                 any(k == "html" and ("couldn't start" in v or "couldn&#x27;t start" in v) for k, v in w.history), w.history)]


if len(sys.argv) > 1:
    for name, ok, got in scenario(int(sys.argv[1])):
        print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"   got {str(got)[:300]!r}"), flush=True)
    os._exit(0)
import subprocess  # noqa: E402
for n in (1, 2, 3, 4):
    out = subprocess.run([sys.executable, __file__, str(n)], capture_output=True, text=True, timeout=60).stdout
    for line in out.splitlines():
        print(line)
        if line.startswith("FAIL"):
            fails.append(line)
    if not out.strip():
        check(f"scenario {n} ran", False, "no output")
print(f"  {len(fails)} failed" if fails else "  ALL PASSED")
sys.exit(1 if fails else 0)
