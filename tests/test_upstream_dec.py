"""Fixes brought over from PeakCut upstream (MIT), December:
- a thinking model on this machine (Ollama) gets thinking switched off and room to answer; written-out <think> text
  is ignored, and an empty answer says why instead of "did not answer with JSON";
- live questions wait for a free Ollama slot, and one that can't get a slot in time is skipped (ai.Busy), not failed;
- a clip whose end is not after its start is refused before ffmpeg runs, and the reaction judge drops such moments;
- a setting too big to count (1e999, a 400-digit number) is refused, not a crash;
- a picture question to Claude has room for a thinking model's answer."""
import sys, threading, time
sys.path.insert(0, ".")
from pathlib import Path
from studio import ai, brain, config, jobs, live, render  # noqa: E402
fails = []


def check(n, ok, got=None):
    ok = bool(ok)
    print(("PASS " if ok else "FAIL ") + n + ("" if ok else f"   got {got!r}")); ok or fails.append(n)


class Resp:
    def __init__(self, code, data):
        self.status_code, self._d, self.text = code, data, str(data)

    def json(self):
        return self._d


def answer(content, finish="stop"):
    return Resp(200, {"choices": [{"message": {"content": content}, "finish_reason": finish}],
                      "usage": {"prompt_tokens": 5, "completion_tokens": 7}})


sent = []
real_post, real_current = ai.httpx.post, ai.current
ai.current = lambda: {"provider": "ollama", "models": ["qwen3"], "key": "", "base_url": "http://127.0.0.1:11434/v1"}
try:
    # 1. thinking off, room to answer, <think> text ignored
    ai.httpx.post = lambda url, json=None, **k: (sent.append(json), answer('<think>hmm, let me see</think>{"ok": 1}'))[1]
    out, a, b = ai._openai("qwen3", "say ok", {"type": "OBJECT"}, timeout=None)
    check("a local thinking model's written-out thinking is ignored", out == {"ok": 1}, out)
    check("thinking is switched off and the answer gets room", sent[0].get("think") is False and sent[0].get("max_tokens") == ai.LOCAL_ANSWER_TOKENS, sent[0])

    ai.httpx.post = lambda url, json=None, **k: answer("", finish="length")
    try:
        ai._openai("qwen3", "say ok", {"type": "OBJECT"})
        check("an empty answer that ran out of room is explained", False)
    except ai.AIError as e:
        check("an empty answer that ran out of room is explained", "ran out of room" in str(e), str(e))

    # 2. a live question waits for a free slot; with none in time it's skipped as Busy
    taken = [ai._local_gate.acquire(timeout=1) for _ in range(config.LOCAL_AI_SLOTS)]
    old = config.LOCAL_AI_ANSWER_SECS
    config.LOCAL_AI_ANSWER_SECS = 0.9
    ai.httpx.post = lambda url, json=None, **k: answer('{"ok": 1}')
    t0 = time.monotonic()
    try:
        ai._openai("qwen3", "x", {"type": "OBJECT"}, timeout=1.2)
        check("a live question with no free slot is skipped as Busy", False)
    except ai.Busy:
        check("a live question with no free slot is skipped as Busy", time.monotonic() - t0 < 1.0)
    check("Busy raises no warning text", ai.explain(ai.Busy("x")) == "")
    threading.Timer(0.2, ai._local_gate.release).start()
    out, _, _ = ai._openai("qwen3", "x", {"type": "OBJECT"}, timeout=5)
    check("a live question gets a slot once one frees up", out == {"ok": 1}, out)
    for _ in range(config.LOCAL_AI_SLOTS - 1):
        ai._local_gate.release()
    out, _, _ = ai._openai("qwen3", "x", {"type": "OBJECT"})
    check("an ordinary video never waits for a slot", out == {"ok": 1}, out)
    config.LOCAL_AI_ANSWER_SECS = old

    # 3. the reaction judge drops moments that end before they start
    real_ask = brain.ask_ai
    brain.ask_ai = lambda *a, **k: ([{"start": 10, "end": 20, "score": 80}, {"start": 30, "end": 25, "score": 90},
                                     {"start": "x", "end": 5}, {"start": -3, "end": 4}], "m", 1)
    try:
        moments, _ = brain.judge_signals([0.0] * 30, None, 0, 30)
    finally:
        brain.ask_ai = real_ask
    check("the reaction judge keeps only moments that end after they start", [(m["start"], m["end"]) for m in moments] == [(10.0, 20.0)], moments)
finally:
    ai.httpx.post, ai.current = real_post, real_current

try:
    render.render_clip(Path("nothing.mp4"), Path("/tmp/ck-none"), "c", {"start": 12, "end": 12}, [], 1920, 1080)
    check("a clip whose end isn't after its start is refused before ffmpeg runs", False)
except ValueError as e:
    check("a clip whose end isn't after its start is refused before ffmpeg runs", "must be before end" in str(e), str(e))
check("a live clip with nothing in the recording has no span", live._clip_span({"start": 50, "end": 40}, 45, 100) is None)
check("a live clip inside the recording keeps its span", live._clip_span({"start": 50, "end": 60}, 45, 100) == (50, 60))

for bad in ({"max_clips": float("inf")}, {"max_clips": 10 ** 400}, {"range_start": 10 ** 400}):
    try:
        jobs.clean_options(bad)
        check(f"a setting too big to count is refused ({list(bad)[0]})", False)
    except ValueError:
        check(f"a setting too big to count is refused ({list(bad)[0]})", True)
check("a picture question to Claude has room for a thinking model", ai.SEE_TOKENS >= 3000)

print("\n" + ("ALL PASSED" if not fails else f"{len(fails)} FAILED: {fails}"))
sys.exit(1 if fails else 0)
