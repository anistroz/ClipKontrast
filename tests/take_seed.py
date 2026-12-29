"""Seeds a data folder with one finished clip for tests/take_ui.cjs. Prints the video's id.

    python tests/take_seed.py     (CLIPKONTRAST_DATA set to the folder; accounts off)"""
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, ".")
from studio import auth, config, ctx, db, jobs, render  # noqa: E402

db.init()
render.install_fonts()
ctx.set_uid(auth.local_user().id)
src = Path(config.DATA_DIR) / "seed.mp4"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=360x640:r=30:d=5", "-f", "lavfi", "-i", "sine=300:d=5", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
                "-c:a", "aac", str(src)], check=True)
job = jobs.create({"name": "A stream"}, {"captions": False}, enqueue=False)
job.update(source_path=str(src), duration=5.0, width=360, height=640, status="done", stage="Done", progress=1.0, title="A stream", uploader="RedKart",
           clips=[{"id": "clip01", "start": 0.0, "end": 5.0, "hook": "WATCH THIS", "title": "Watch this", "description": "", "style": "bounce", "layout": "crop", "status": "queued", "score": 80,
                   "captions": False, "zoom": False, "tighten": False}])
jobs.render_one(job, job["clips"][0], [])
print(job["id"])
