"""Talking to the AI service. You bring your own key, and choose the service and model in the dashboard
(Settings, AI) or in .env. What is saved from the dashboard is kept in ai.json in the data folder and wins.

    CLIPKONTRAST_AI_PROVIDER   gemini | openai | xai | groq | openrouter | anthropic | ollama | custom
    CLIPKONTRAST_AI_MODELS     one or more model ids, comma separated, tried in this order
    CLIPKONTRAST_AI_KEY        your key (or CLIPKONTRAST_AI_KEY_FILE, a file holding it)
    CLIPKONTRAST_AI_BASE_URL   only for "custom" (any service that speaks the OpenAI chat format), or to override

Every service is asked for the same thing: JSON that follows a small schema. Gemini takes the schema directly.
The others are told the schema in the prompt and asked for a JSON object, which works with any chat model.

One picture can also be shown (`see`), which is how the webcam is looked for on a gaming stream. A model that
cannot look at pictures answers with something else, and that is simply taken as "it did not look"."""
import base64
import json
import os
import re
import threading

import httpx

from . import config

# name -> (label shown on the pages, address, how it is spoken to, where to get a key, an example model id)
PROVIDERS = {
    "gemini": ("Gemini", "https://generativelanguage.googleapis.com/v1beta/models", "gemini", "https://aistudio.google.com/apikey", "gemini-flash-latest"),
    "openai": ("OpenAI", "https://api.openai.com/v1", "openai", "https://platform.openai.com/api-keys", "gpt-4o-mini"),
    "xai": ("Grok", "https://api.x.ai/v1", "openai", "https://console.x.ai", "grok-4"),
    "groq": ("Groq", "https://api.groq.com/openai/v1", "openai", "https://console.groq.com/keys", "llama-3.3-70b-versatile"),
    "openrouter": ("OpenRouter", "https://openrouter.ai/api/v1", "openai", "https://openrouter.ai/keys", "google/gemini-2.5-flash"),
    "anthropic": ("Claude", "https://api.anthropic.com/v1", "anthropic", "https://console.anthropic.com", ""),
    "ollama": ("Ollama (on this machine)", "http://127.0.0.1:11434/v1", "openai", "https://ollama.com", "llama3.1"),
    "custom": ("Custom (OpenAI-compatible)", "", "openai", "", ""),
}
ALIASES = {"google": "gemini", "grok": "xai", "claude": "anthropic", "local": "ollama"}
NO_KEY = {"ollama", "custom"}       # a model running on your own machine needs no key

# How much a model may say about one picture (From PeakCut upstream, MIT). The answer itself is one short line, so
# the room here is for a model that thinks before it answers: a thinking model can spend a few hundred tokens working
# out what it is looking at, and a limit set just above the visible answer cuts the answer off, leaving no text at all.
SEE_TOKENS = 3000

# ---------------------------------------------------------------- the settings in use
_lock = threading.Lock()
_saved = {"at": None, "data": {}}


def _file():
    return config.DATA_DIR / "ai.json"


def _from_dashboard() -> dict:
    """What was saved from the dashboard, read again only when the file changes."""
    f = _file()
    try:
        at = f.stat().st_mtime_ns
    except OSError:
        at = 0
    if _saved["at"] != at:
        try:
            data = json.loads(f.read_text(encoding="utf-8")) if at else {}
        except (OSError, ValueError):
            data = {}
        _saved.update(at=at, data=data if isinstance(data, dict) else {})
    return _saved["data"]


def current() -> dict:
    """Provider, models, address and key: what the dashboard saved, or else what .env says."""
    d = _from_dashboard()
    p = str(d.get("provider") or config.AI_PROVIDER or "").strip().lower()
    return {"provider": ALIASES.get(p, p),
            "models": list(d["models"]) if d.get("provider") else list(config.AI_MODELS),
            "base_url": (str(d.get("base_url") or "") if d.get("provider") else config.AI_BASE_URL).rstrip("/"),
            "key": str(d["key"]) if d.get("provider") and "key" in d else config.ai_key()}


def provider() -> str:
    return current()["provider"]


def models() -> list:
    return current()["models"]


def key() -> str:
    return current()["key"]


def label() -> str:
    return PROVIDERS.get(provider(), ("",))[0]


def base_url() -> str:
    c = current()
    return c["base_url"] or PROVIDERS.get(c["provider"], ("", ""))[1]


def ready() -> bool:
    c = current()
    return bool(c["provider"] in PROVIDERS and c["models"] and base_url() and (c["key"] or c["provider"] in NO_KEY))


def public() -> dict:
    """What the settings page may see. The key itself never leaves the server: only whether there is one, and
    its last four characters so the owner can tell which key it is."""
    c = current()
    return {"provider": c["provider"], "models": c["models"], "base_url": c["base_url"], "has_key": bool(c["key"]),
            "key_hint": c["key"][-4:] if len(c["key"]) >= 12 else "", "ready": ready(), "label": label(),
            "saved_here": bool(_from_dashboard().get("provider")),
            "providers": [{"id": k, "label": v[0], "address": v[1], "needs_key": k not in NO_KEY, "key_url": v[3], "example": v[4]}
                          for k, v in PROVIDERS.items()]}


def save(provider_id: str, model_ids, address: str = "", new_key=None) -> dict:
    """Save the choice made in the dashboard. `new_key` None keeps the key that is already there (the page never
    has it to send back); an empty string removes it."""
    p = ALIASES.get(str(provider_id or "").strip().lower(), str(provider_id or "").strip().lower())
    if p not in PROVIDERS:
        raise ValueError("Choose one of the AI services in the list.")
    if isinstance(model_ids, str):
        model_ids = model_ids.split(",")
    ms = [str(m).strip()[:120] for m in (model_ids or []) if str(m).strip()][:5]
    if not ms:
        raise ValueError("Enter the model to use.")
    if any(not re.fullmatch(r"[\w.\-:/@]+", m) for m in ms):
        raise ValueError("A model id has letters, digits and . - : / only.")
    address = str(address or "").strip().rstrip("/")[:300]
    if address and not re.fullmatch(r"https?://[^\s]+", address):
        raise ValueError("The address has to start with http:// or https://")
    if p == "custom" and not address:
        raise ValueError("A custom service needs its address, for example http://127.0.0.1:1234/v1")
    old = current()
    k = old["key"] if new_key is None and old["provider"] == p else clean_key(new_key)
    if not k and p not in NO_KEY:
        raise ValueError("Paste the key for this service.")
    with _lock:
        f = _file()
        tmp = f.with_suffix(".tmp")
        tmp.write_text(json.dumps({"provider": p, "models": ms, "base_url": address, "key": k}), encoding="utf-8")
        try:
            os.chmod(tmp, 0o600)        # the key is only for whoever runs the server
        except OSError:
            pass
        tmp.replace(f)
        _saved["at"] = None
    return public()


KEY_SHAPES = (r"AIza[0-9A-Za-z_\-]{30,}", r"sk-ant-[0-9A-Za-z_\-]{20,}", r"sk-or-[0-9A-Za-z_\-]{20,}", r"sk-[0-9A-Za-z_\-]{20,}",
              r"gsk_[0-9A-Za-z]{20,}", r"xai-[0-9A-Za-z]{20,}")


def clean_key(raw) -> str:
    k = re.sub(r"[\u200b-\u200f\u2060\ufeff\s\"'`]", "", str(raw or ""))
    for shape in KEY_SHAPES:
        m = re.search(shape, k)
        if m:
            return m.group(0)[:400]
    return k.split(":")[-1][:400] if re.match(r"(?i)^(api)?_?key[:=]", k) else k[:400]


def _gemini_refusal(status: int, text: str, k: str) -> str:
    """Why Gemini turned the key down, in words that say what to do."""
    low = text.lower()
    if k and not k.startswith("AIza"):
        return "That doesn't look like a Gemini key. Gemini keys start with AIza: make one at aistudio.google.com/apikey and paste it here."
    if "api_key_invalid" in low or "api key not valid" in low:
        return "Gemini says this key isn't valid. Copy it again from aistudio.google.com/apikey (all of it, it starts with AIza) and paste it here."
    if "service_disabled" in low or "has not been used in project" in low or "is disabled" in low:
        return "This key's Google project has the Gemini API turned off. The easiest fix: make a new key at aistudio.google.com/apikey."
    if "location is not supported" in low or "user location" in low:
        return "Gemini isn't offered where this key is being used. Pick another AI service, or the free AI on this computer."
    return ""


def list_models(provider_id=None, address=None, with_key=None) -> list:
    """The model ids a service offers, so the settings page can show a list to pick from."""
    c = current()
    p = ALIASES.get(str(provider_id or c["provider"]).lower(), str(provider_id or c["provider"]).lower())
    if p not in PROVIDERS:
        raise ValueError("Choose one of the AI services in the list.")
    k = clean_key(with_key) or (c["key"] if c["provider"] == p else "")
    base = str(address or "").strip().rstrip("/") or (c["base_url"] if c["provider"] == p else "") or PROVIDERS[p][1]
    if not base:
        raise ValueError("Enter the service's address first.")
    how = PROVIDERS[p][2]
    if how == "gemini":
        r = httpx.get(base, params={"pageSize": 200}, headers={"x-goog-api-key": k}, timeout=20)
    elif how == "anthropic":
        r = httpx.get(f"{base}/models", params={"limit": 200}, headers={"x-api-key": k, "anthropic-version": "2023-06-01"}, timeout=20)
    else:
        r = httpx.get(f"{base}/models", headers={"Authorization": f"Bearer {k}"} if k else {}, timeout=20)
    if r.status_code != 200:
        why = _gemini_refusal(r.status_code, r.text or "", k) if how == "gemini" and r.status_code in (400, 401, 403) else ""
        if why:
            raise ValueError(why)
        raise AIError(f"HTTP {r.status_code} {r.text[:200].replace(k or chr(0), '<key>')}")
    data = r.json()
    if how == "gemini":
        found = [m.get("name", "").split("/")[-1] for m in data.get("models", [])
                 if "generateContent" in (m.get("supportedGenerationMethods") or [])]
    else:
        found = [m.get("id", "") for m in data.get("data", []) if isinstance(m, dict) and _chats(m)]
    return sorted({m for m in found if m and not _NOT_TEXT.search(m)})[:400]


# Models a service lists that can't write the text ClipKontrast asks for (speech, pictures, video, embeddings, safety
# checks...). Picked from the list by mistake, every video then failed on them. (From PeakCut upstream, MIT.)
_NOT_TEXT = re.compile(r"whisper|tts|transcribe|speech|audio|realtime|dall-e|image|imagen|veo-|sora|lyria|banana|robotics|embed|"
                       r"moderation|guard|rerank|babbage|davinci|-search|computer-use|aqa|detector|classifier|retriev|calibration", re.I)


def _chats(m: dict) -> bool:
    """Some services say which ways each model can be asked: only the ones that can chat are offered."""
    ends = m.get("supported_endpoints")
    ends = [ends] if isinstance(ends, str) else ends
    return any("chat" in str(e).lower() for e in ends) if isinstance(ends, list) and ends else True


TEST_PROMPT = 'Answer with a JSON array that holds the single string "ok".'
TEST_SCHEMA = {"type": "ARRAY", "items": {"type": "STRING"}}


def _candidates(found: list, old: str, skip=()) -> list:
    """The models to try instead of one the service won't run, best first: Gemini's "latest flash" name (it always
    points at Google's current fast model), the closest name to the old one, then the newest fast general models
    ("flash", "mini", "haiku"...). Never the one that failed (a retired model can still be in the list), and never
    an image, speech, embedding or live-audio one."""
    import difflib
    ok = [m for m in found if m != old and m not in skip
          and not re.search(r"embed|image|tts|audio|live|vision|aqa|imagen|veo|learnlm|robotics|gemma|nano|computer", m, re.I)]
    if not ok:
        return []

    def version(m):
        nums = re.findall(r"\d+(?:\.\d+)?", m)
        return (float(nums[0]) if nums else 0.0, "lite" not in m, "preview" not in m and "exp" not in m, -len(m))
    out = [m for m in ("gemini-flash-latest", "gemini-flash-lite-latest") if m in ok]
    out += difflib.get_close_matches(old, ok, n=2, cutoff=0.75)
    fast = [m for m in ok if re.search(r"flash|mini|haiku|small|instant|lite", m, re.I)]
    out += sorted(fast, key=version, reverse=True) + sorted(ok, key=version, reverse=True)
    return list(dict.fromkeys(out))


def _best_model(found: list, old: str) -> str:
    c = _candidates(found, old)
    return c[0] if c else ""


def unknown_model(e) -> bool:
    """The service doesn't know this model, or won't run it any more (retired, not for new users)."""
    t, low = str(e), str(e).lower()
    return ("404" in t or "not found" in low or "unknown model" in low or "does not exist" in low or "not_found" in low
            or "no longer available" in low or "has been deprecated" in low or "is not supported for generatecontent" in low)


def busy(e) -> bool:
    """The service is overloaded right now (Gemini: 503 "This model is currently experiencing high demand")."""
    t, low = str(e), str(e).lower()
    return ("http 503" in low or "high demand" in low or "overloaded" in low or '"unavailable"' in low
            or "http 529" in low or "temporarily unavailable" in low)


def swap_model(failed: str, tries: int = 4, keep: bool = False) -> str:
    """The service won't run the model in use (retired, or too busy right now): the models it offers are tried, best
    first, and the first that answers is put first. A retired one is dropped; a busy one (keep) stays as the backup,
    so it's used again when it's free. Returns the model; raises if the list can't be had or none answers."""
    found = list_models()
    last = None
    for m in _candidates(found, failed)[:tries]:
        try:
            call(m, TEST_PROMPT, TEST_SCHEMA, timeout=40)
        except Exception as e:  # noqa: BLE001 - the next one
            last = e
            if not (unknown_model(e) or busy(e)):
                raise                            # the key or the limit, not the model: trying others won't help
            continue
        c, ms = current(), models()
        rest = [x for x in ms if x not in (m, failed)]
        save(c["provider"], [m] + ([failed] if keep else []) + rest, c.get("base_url") or "", None)
        return m
    raise last or AIError(f"HTTP 404 none of the models {label()} offers answered")


def test() -> dict:
    """One tiny request with the settings in use, to prove the key, the address and the model all work. A model the
    service doesn't know (often a name typed by hand, or one it has retired) is swapped for the closest one it offers,
    saved, and said."""
    ms = models()
    if not ready():
        raise ValueError("Save a service, a model and a key first.")
    try:
        try:
            out, sent, wrote = call(ms[0], TEST_PROMPT, TEST_SCHEMA)
        except Exception as e:  # noqa: BLE001
            if not busy(e):
                raise
            import time as _t
            _t.sleep(3)                          # a moment's overload often passes: once more before anything else
            out, sent, wrote = call(ms[0], TEST_PROMPT, TEST_SCHEMA)
    except Exception as e:  # noqa: BLE001
        if not (unknown_model(e) or busy(e)):
            raise
        try:
            pick = swap_model(ms[0], keep=busy(e))
        except Exception as e2:  # noqa: BLE001 - nothing better found: the key/limit error, else the original one
            raise (e2 if not (unknown_model(e2) or busy(e2)) else e) from None
        _cleared()
        return {"ok": True, "model": pick, "switched_from": ms[0], "tokens": 0, "answer": "ok"}
    _cleared()
    return {"ok": True, "model": ms[0], "tokens": sent + wrote, "answer": str(out)[:80]}


def _cleared():
    """The AI answered: whatever made it fail before is over (the dashboard stops saying it isn't working)."""
    clear_problem()
    try:
        from . import brain
        brain._down.update(until=0.0, why=None)
    except Exception:  # noqa: BLE001
        pass


class Busy(RuntimeError):
    """The AI on this machine was answering other live streams the whole time this one waited. Not a fault: that
    check is skipped, so it raises no warning. (From PeakCut upstream, MIT.)"""


# Ollama answers only as many questions at once as it has slots. Sending more just makes them wait inside Ollama
# until the live timeout cuts them off, and each of those looked like "couldn't reach Ollama". So a live question
# waits for a slot here, and one that can't get a slot in time is skipped instead of failing.
_local_gate = threading.BoundedSemaphore(config.LOCAL_AI_SLOTS)


class AIError(RuntimeError):
    """A failed AI call. `wait`: the seconds the service asked us to wait before trying again, when it said so (a
    Retry-After header, or Gemini's retryDelay). `daily`: the limit is for the whole day, so waiting won't help.
    (From PeakCut upstream.)"""
    def __init__(self, message, wait=None, daily=False):
        super().__init__(message)
        self.wait = wait
        self.daily = daily


def asked_wait(r):
    """How long the service asked us to wait, in seconds, or None when it didn't say."""
    try:
        v = (r.headers.get("retry-after") or "").strip()
        if v:
            return max(0.0, float(v))
    except (ValueError, AttributeError):
        pass
    m = re.search(r'"retryDelay"\s*:\s*"(\d+(?:\.\d+)?)s"', getattr(r, "text", "") or "")
    return float(m.group(1)) if m else None


problem = {"text": "", "at": 0.0}       # why the AI last failed, for the dashboard; cleared when it answers again


def explain(e) -> str:
    """What went wrong with an AI call, in words the owner can act on."""
    if isinstance(e, Busy):
        return ""
    if provider() == "ollama" and isinstance(e, httpx.ReadTimeout):
        # Ollama was reached and started answering: it is running, just too slow for the work given to it
        return ("Ollama is running but answers too slowly for this many recordings at once. Record fewer streams, "
                "pick a smaller model in Settings, AI, or allow a longer wait (CLIPKONTRAST_LIVE_AI_TIMEOUT).")
    text, low = str(e), str(e).lower()
    name = (models() or ["?"])[0]
    if busy(e):
        return (f"{label()}'s model \"{name}\" is very busy right now (too many people are using it). Your key is fine: "
                "ClipKontrast switches to another model by itself, or try again in a few minutes.")
    if unknown_model(e):
        return f"{label()} doesn't know the model \"{name}\". Open Settings, AI, press Find models and pick one from the list."
    if "401" in text or "403" in text or "api key" in low or "api_key" in low or "unauthorized" in low or "permission" in low:
        return f"{label()} refused the key. Paste a working key under Settings, AI."
    if "429" in text or "quota" in low or "rate limit" in low or "exhausted" in low:
        return f"{label()} says the key has hit its limit or has no credit left. Check the account with {label()}, or try again later."
    if "connect" in low or "timed out" in low or "timeout" in low or "getaddrinfo" in low or "refused" in low or "nodename" in low or "servname" in low or "nameresolutionerror" in low or "name resolution" in low:
        if provider() == "ollama":
            return "Ollama isn't running on this computer. Open the Ollama app (or run  ollama serve  in a terminal), then try again."
        return f"ClipKontrast couldn't reach {label()}. Check the internet connection."
    return ""


def note_problem(e):
    import time
    why = explain(e)
    if why:
        problem.update(text=why, at=time.time())


def clear_problem():
    problem.update(text="", at=0.0)


def _fail(r, model):
    text = r.text[:300].replace(key() or "\0", "<key>")
    limited = r.status_code in (429, 503)
    raise AIError(f"HTTP {r.status_code} {text}", wait=asked_wait(r) if limited else None,
                  daily=limited and bool(re.search(r"PerDay|per day|daily", r.text or "", re.I)))


# ---------------------------------------------------------------- the schema, said in words for chat models
def _json_schema(s):
    """Gemini's schema spelling (ARRAY, OBJECT...) as ordinary JSON Schema."""
    if isinstance(s, dict):
        return {k: (v.lower() if k == "type" and isinstance(v, str) else _json_schema(v)) for k, v in s.items()}
    if isinstance(s, list):
        return [_json_schema(x) for x in s]
    return s


def _wrapped(prompt, schema):
    return (prompt + "\n\nAnswer with JSON only, no other text and no code fences: one object with a single key "
            "\"items\", whose value follows this JSON Schema:\n" + json.dumps(_json_schema(schema)))


def _json_chunks(text: str):
    """Every balanced {...} or [...] in the text, in the order they appear."""
    out, depth, start, in_str, esc = [], 0, None, False, False
    for i, ch in enumerate(text):
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True
        elif ch in "{[":
            if depth == 0:
                start = i
            depth += 1
        elif ch in "}]":
            depth -= 1
            if depth == 0 and start is not None:
                out.append(text[start:i + 1])
                start = None
            elif depth < 0:
                depth = 0
    return out


def _parse(text):
    """The JSON in an answer, even if the model wrapped it in a code fence or a sentence.

    A model that is not careful sometimes puts a sentence in front of the JSON,
    or a second object after it, or forgets a comma. The JSON is looked for
    inside the answer rather than demanded of it."""
    text = (text or "").strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text)
    out = None
    try:
        out = json.loads(text)
    except ValueError:
        for chunk in _json_chunks(text):
            try:
                out = json.loads(chunk)
                break
            except ValueError:
                continue
        if out is None:
            m = re.search(r"[\[{].*[\]}]", text, re.S)
            if not m:
                raise AIError("The AI did not answer with JSON.")
            try:
                out = json.loads(m.group(0))
            except ValueError:
                raise AIError("The AI did not answer with JSON.")
    if isinstance(out, dict) and "items" in out:
        out = out["items"]
    return out


# ---------------------------------------------------------------- one call
def call(model: str, prompt: str, schema: dict, timeout: float | None = None, audio: tuple = None, temperature: float = None,
         images: list = None):
    """Ask one model. Returns (the parsed JSON answer, tokens sent, tokens written back).

    `timeout` is how long one answer may take. A live stream passes a short one, because a slow
    answer must not stop the recording."""
    how = PROVIDERS[provider()][2]
    if images:              # pictures shown with the question, as (bytes, type) pairs: every service takes them
        if audio:
            raise AIError("Pictures and sound can't be sent in the same question.")
        if how == "gemini":
            return _gemini(model, prompt, schema, timeout, temperature=temperature, images=images)
        return {"openai": _openai, "anthropic": _anthropic}[how](model, prompt, schema, timeout, images=images)
    if audio or temperature is not None:
        if how != "gemini":
            raise AIError("This AI service can't listen to audio.")
        return _gemini(model, prompt, schema, timeout, audio=audio, temperature=temperature)
    return {"gemini": _gemini, "openai": _openai, "anthropic": _anthropic}[how](model, prompt, schema, timeout)


def can_hear() -> bool:
    """Can the AI in use listen to a clip's sound? Only Gemini can. (From PeakCut upstream.)"""
    return ready() and PROVIDERS.get(provider(), ("", "", ""))[2] == "gemini"


def see(prompt: str, image: bytes, timeout: float | None = None) -> tuple[str, int, int]:
    """Ask one model about one picture: (the answer as text, tokens in, tokens out).

    Nothing is broken by a service that cannot look at pictures, or a model that is only text: the answer
    comes back empty, or says something the caller does not understand, and the caller carries on without
    it. The picture is a JPEG, passed as base64 inside the ordinary message."""
    if not ready() or not image or not models():
        return "", 0, 0
    model = models()[0]
    b64 = base64.b64encode(image).decode()
    how = PROVIDERS[provider()][2]
    if how == "gemini":
        body = {"contents": [{"role": "user", "parts": [
            {"text": prompt},
            {"inline_data": {"mimeType": "image/jpeg", "data": b64}}]}]}
        r = httpx.post(f"{base_url()}/{model}:generateContent", json=body,
                       headers={"x-goog-api-key": key()}, timeout=timeout or 120)
        if r.status_code != 200:
            _fail(r, model)
        data = r.json()
        text = _gemini_text(data)
        u = data.get("usageMetadata", {})
        sent = int(u.get("promptTokenCount") or 0)
        return text, sent, max(0, int(u.get("totalTokenCount") or 0) - sent)
    if how == "anthropic":
        body = {"model": model, "max_tokens": SEE_TOKENS, "messages": [{"role": "user", "content": [
            {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": b64}},
            {"type": "text", "text": prompt}]}]}
        r = httpx.post(f"{base_url()}/messages", json=body, timeout=timeout or 120,
                       headers={"x-api-key": key(), "anthropic-version": "2023-06-01"})
        if r.status_code != 200:
            _fail(r, model)
        data = r.json()
        text = "".join(p.get("text", "") for p in data.get("content") or [] if p.get("type") == "text")
        u = data.get("usage") or {}
        return text, int(u.get("input_tokens") or 0), int(u.get("output_tokens") or 0)
    headers = {"Authorization": f"Bearer {key()}"} if key() else {}
    body = {"model": model, "stream": False, "messages": [{"role": "user", "content": [
        {"type": "text", "text": prompt},
        {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + b64}}]}]}
    r = httpx.post(f"{base_url()}/chat/completions", json=body, headers=headers, timeout=timeout or 120)
    if r.status_code != 200:
        _fail(r, model)
    data = _openai_body(r)
    choices = data.get("choices") or []
    text = ((choices[0].get("message") or {}).get("content") or "") if choices else ""
    u = data.get("usage") or {}
    return text, int(u.get("prompt_tokens") or 0), int(u.get("completion_tokens") or 0)


def _gemini_text(data) -> str:
    """The text of a Gemini answer, or "" when it came with none: a safety block, or an answer cut off before it
    began, leaves no candidates, no content or no parts (it was read as data["candidates"][0] and crashed with a
    KeyError or IndexError). From PeakCut upstream."""
    cands = (data or {}).get("candidates") or []
    if not cands:
        return ""
    parts = (cands[0].get("content") or {}).get("parts") or []
    return "".join(p.get("text", "") for p in parts if isinstance(p, dict))


def _gemini_empty(data, model):
    """Why a Gemini answer had no text, said plainly, as an AIError the callers already handle."""
    data = data or {}
    block = (data.get("promptFeedback") or {}).get("blockReason")
    cands = data.get("candidates") or []
    finish = (cands[0].get("finishReason") if cands else "") or ""
    if block or finish in ("SAFETY", "PROHIBITED_CONTENT", "BLOCKLIST", "SPII", "RECITATION"):
        return AIError(f"{model} would not answer this one (Google blocked it: {block or finish}).")
    return AIError(f"{model} sent back an empty answer{f' ({finish})' if finish else ''}. Try again.")


def _gemini(model, prompt, schema, timeout=None, audio=None, temperature=None, images=None):
    # a stretch of sound to listen to (bytes, type), sent with the question: only Gemini takes it; and pictures
    sound = [{"inline_data": {"mime_type": audio[1], "data": base64.b64encode(audio[0]).decode()}}] if audio else []
    sound += [{"inline_data": {"mime_type": typ, "data": base64.b64encode(raw).decode()}} for raw, typ in (images or [])]
    temp = 0.4 if temperature is None else float(temperature)
    body = {"contents": [{"role": "user", "parts": sound + [{"text": prompt}]}],
            "generationConfig": {"temperature": temp, "responseMimeType": "application/json", "responseSchema": schema}}
    r = httpx.post(f"{base_url()}/{model}:generateContent", json=body, headers={"x-goog-api-key": key()}, timeout=timeout or 120)
    plain = False
    if r.status_code in (400, 422) and re.search(r"JSON mode|json_mode|application/json|controlled generation|schema|response_?mime_?type|temperature", r.text, re.I) \
            and not re.search(r"api[ _]key", r.text, re.I):
        # A model that won't answer in JSON mode (some Gemma and experimental ones): asked again plainly, with the
        # answer's shape said in words, and the JSON found in what it writes.
        body = {"contents": [{"role": "user", "parts": sound + [{"text": _wrapped(prompt, schema)}]}],
                "generationConfig": {} if "temperature" in r.text.lower() else {"temperature": temp}}
        r = httpx.post(f"{base_url()}/{model}:generateContent", json=body, headers={"x-goog-api-key": key()}, timeout=timeout or 120)
        plain = True
    if r.status_code != 200:
        _fail(r, model)
    data = r.json()
    text = _gemini_text(data)
    if not text.strip():
        raise _gemini_empty(data, model)
    u = data.get("usageMetadata", {})
    sent = int(u.get("promptTokenCount") or 0)
    return (_parse(text) if plain else json.loads(text)), sent, max(0, int(u.get("totalTokenCount") or 0) - sent)


def _openai_body(r):
    """The answer, whether the service sent plain JSON or an event stream.

    Some OpenAI-compatible servers answer with a stream of events unless the
    request says otherwise, so the answer is read from whichever shape arrived.
    A model that answers with a tool call instead of a message leaves the JSON in
    the call's arguments, so that is used too."""
    try:
        data = r.json()
    except ValueError:
        data = _from_events(r.text)
    for ch in data.get("choices") or []:
        msg = ch.get("message") or {}
        if (msg.get("content") or "").strip():
            continue
        for call in msg.get("tool_calls") or []:
            args = (call.get("function") or {}).get("arguments")
            if args:
                msg["content"] = args
                break
    return data


def _from_events(text: str) -> dict:
    """Read an answer out of a server-sent event stream."""
    parts, usage, calls = [], {}, {}
    for line in (text or "").splitlines():
        line = line.strip()
        if not line.startswith("data:"):
            continue
        chunk = line[5:].strip()
        if not chunk or chunk == "[DONE]":
            continue
        try:
            d = json.loads(chunk)
        except ValueError:
            continue
        usage = d.get("usage") or usage
        for ch in d.get("choices") or []:
            for piece in ((ch.get("message") or {}), (ch.get("delta") or {})):
                if piece.get("content"):
                    parts.append(piece["content"])
                for call in piece.get("tool_calls") or []:
                    i = call.get("index", 0)
                    calls[i] = calls.get(i, "") + ((call.get("function") or {}).get("arguments") or "")
    message = {"content": "".join(parts)}
    if not message["content"] and calls:
        message["content"] = "".join(calls.values())
    return {"choices": [{"message": message}], "usage": usage}


def _openai(model, prompt, schema, timeout=None, images=None):
    headers = {"Authorization": f"Bearer {key()}"} if key() else {}
    content = _wrapped(prompt, schema)
    if images:
        content = [{"type": "text", "text": content}] + [
            {"type": "image_url", "image_url": {"url": f"data:{typ};base64," + base64.b64encode(raw).decode()}} for raw, typ in images]
    body = {"model": model, "messages": [{"role": "user", "content": content}], "stream": False}
    # Most services accept these two extras; a few models refuse one of them, so they are dropped on a refusal.
    extras = [{"temperature": 0.4, "response_format": {"type": "json_object"}}, {"response_format": {"type": "json_object"}}, {}]
    if provider() in LOCAL_THINKERS:
        # A model on this machine that "thinks" first (Qwen 3, DeepSeek R1...) can spend its whole answer allowance
        # thinking and send back nothing. Thinking is switched off and the answer gets plenty of room; a server that
        # refuses these settings is simply asked again without them. (From PeakCut upstream, MIT.)
        room = {"max_tokens": LOCAL_ANSWER_TOKENS, "reasoning_effort": "none", "think": False}
        extras = [{**room, **e} for e in extras[:2]] + extras
    r = None
    budget = timeout or 180
    # Only a live call (one that passes its own short timeout) waits for a slot on Ollama; an ordinary video never does.
    gated = provider() == "ollama" and timeout is not None
    if gated:
        import time
        # A question may wait for a slot only as long as still leaves the answer its usual time. Starting one with
        # less just gets it cut off half-way, and the half-answer slows every other stream while it runs.
        reserve = min(budget, config.LOCAL_AI_ANSWER_SECS)
        began = time.monotonic()
        if not _local_gate.acquire(timeout=max(budget - reserve, 0.01)):
            raise Busy("The AI on this machine was busy with other streams, so this check was skipped.")
        budget = max(budget - (time.monotonic() - began), reserve)
    try:
        for extra in extras:
            r = httpx.post(f"{base_url()}/chat/completions", json={**body, **extra}, headers=headers, timeout=budget)
            if r.status_code not in (400, 422):
                break
    finally:
        if gated:
            _local_gate.release()
    if r.status_code != 200:
        _fail(r, model)
    data = _openai_body(r)
    u = data.get("usage") or {}
    first = (data.get("choices") or [{}])[0]
    text = _without_thinking((first.get("message") or {}).get("content"))
    if not text:
        if first.get("finish_reason") == "length":
            raise AIError("The model ran out of room before it answered (it may be a model that thinks first). "
                          "Choose one that doesn't, such as qwen2.5 or llama3.1, on the AI page.")
        raise AIError("The model sent back an empty answer.")
    return _parse(text), int(u.get("prompt_tokens") or 0), int(u.get("completion_tokens") or 0)


LOCAL_THINKERS = {"ollama"}
LOCAL_ANSWER_TOKENS = 8192


def _without_thinking(text) -> str:
    """The answer without a model's written-out thinking (<think>...</think>), which some local models put first."""
    text = re.sub(r"(?is)<think>.*?</think>", "", str(text or ""))
    return re.sub(r"(?is)^.*</think>", "", text).strip()


def _anthropic(model, prompt, schema, timeout=None, images=None):
    content = ([{"type": "image", "source": {"type": "base64", "media_type": typ, "data": base64.b64encode(raw).decode()}}
                for raw, typ in (images or [])] + [{"type": "text", "text": _wrapped(prompt, schema)}]) if images else _wrapped(prompt, schema)
    body = {"model": model, "max_tokens": 8192, "messages": [{"role": "user", "content": content}]}
    r = httpx.post(f"{base_url()}/messages", json=body, timeout=timeout or 180,
                   headers={"x-api-key": key(), "anthropic-version": "2023-06-01"})
    if r.status_code != 200:
        _fail(r, model)
    data = r.json()
    text = "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text")
    u = data.get("usage") or {}
    return _parse(text), int(u.get("input_tokens") or 0), int(u.get("output_tokens") or 0)
