"""Two copies of the app started at the same moment (the icon clicked twice, bug reports #195, #231-#235): the second
launcher finds the first one's lock and opens its window instead of starting a second server, and two processes
writing the same video's job.json never stop each other with "file not found"."""
import json, os, subprocess, sys, tempfile, textwrap
from pathlib import Path
sys.path.insert(0, ".")
fails = []


def check(n, ok, got=""):
    print(("PASS " if ok else "FAIL ") + n + ("" if ok else f"   got {got!r}")); ok or fails.append(n)


tmp = Path(tempfile.mkdtemp())

# 1) Two processes saving the same job many times at once: no error, a whole job.json, no .tmp files left behind.
job_dir = tmp / "job"
job_dir.mkdir()
writer = textwrap.dedent(f"""
    import sys; sys.path.insert(0, {os.getcwd()!r})
    import os
    os.environ["CLIPKONTRAST_DATA"] = {str(tmp / "data")!r}
    from studio import jobs, ctx
    ctx.bump = lambda *a, **k: None
    job = {{"id": "j1", "dir": {str(job_dir)!r}, "status": "done", "clips": [{{"id": "c%d" % i, "t": "x" * 200}} for i in range(40)]}}
    for i in range(300):
        job["n"] = i
        jobs.save(job)
    print("ok")
""")
procs = [subprocess.Popen([sys.executable, "-c", writer], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for _ in range(2)]
outs = [p.communicate(timeout=120) for p in procs]
check("both writers finished without an error", all(p.returncode == 0 and "ok" in o for p, (o, e) in zip(procs, outs)),
      [e[-400:] for _, e in outs])
try:
    data = json.loads((job_dir / "job.json").read_text(encoding="utf-8"))
    check("job.json is whole", data.get("id") == "j1" and data.get("n") == 299, data.get("n"))
except Exception as e:  # noqa: BLE001
    check("job.json is whole", False, e)
check("no .tmp files left", not list(job_dir.glob("*.tmp")), list(job_dir.glob("*")))

# 2) Saving a video whose folder was deleted: no error.
os.environ["CLIPKONTRAST_DATA"] = str(tmp / "data")
from studio import jobs, ctx  # noqa: E402
ctx.bump = lambda *a, **k: None
try:
    jobs.save({"id": "gone", "dir": str(tmp / "gone"), "status": "done"})
    check("a deleted video's folder doesn't raise", True)
except Exception as e:  # noqa: BLE001
    check("a deleted video's folder doesn't raise", False, e)

# 3) The launcher lock: the first launcher gets it, a second one (another process) doesn't, and it's free again after.
if sys.platform != "win32":
    from studio import desktop  # noqa: E402
    desktop.DATA = tmp / "launcher"
    check("the first launcher gets the lock", desktop._only_copy() is True)
    second = textwrap.dedent(f"""
        import sys; sys.path.insert(0, {os.getcwd()!r})
        from pathlib import Path
        from studio import desktop
        desktop.DATA = Path({str(tmp / "launcher")!r})
        print(desktop._only_copy())
    """)
    out = subprocess.run([sys.executable, "-c", second], capture_output=True, text=True, timeout=30).stdout.strip()
    check("a second launcher finds it held", out == "False", out)
    desktop._LOCK.close()
    out = subprocess.run([sys.executable, "-c", second], capture_output=True, text=True, timeout=30).stdout.strip()
    check("free again once the first launcher is gone", out == "True", out)

print(f"\n{len(fails)} failed" if fails else "\nall passed")
sys.exit(1 if fails else 0)
