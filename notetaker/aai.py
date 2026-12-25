"""Client AssemblyAI: upload, transcript (batch) và LLM Gateway."""
from __future__ import annotations

import json
import logging
import threading
import time
from collections.abc import Callable
from pathlib import Path

import requests

from . import config

log = logging.getLogger(__name__)

_session = requests.Session()


class AAIError(RuntimeError):
    pass


def _headers() -> dict:
    if not config.ASSEMBLYAI_API_KEY:
        raise AAIError("Chưa có khóa API AssemblyAI: nhập khóa trong Cài đặt")
    return {"Authorization": config.ASSEMBLYAI_API_KEY}


def _request(method: str, url: str, retries: int = 4, **kw) -> requests.Response:
    last: Exception | None = None
    extra_headers = kw.pop("headers", {})
    timeout = kw.pop("timeout", 120)
    headers = {**_headers(), **extra_headers}
    for attempt in range(retries):
        try:
            r = _session.request(method, url, headers=headers, timeout=timeout, **kw)
            if r.status_code in (429, 500, 502, 503, 504):
                raise AAIError(f"HTTP {r.status_code}: {r.text[:300]}")
            return r
        except (requests.RequestException, AAIError) as e:
            last = e
            if "data" in kw and hasattr(kw["data"], "seek"):
                kw["data"].seek(0)
            time.sleep(2 ** attempt * 2)
    raise AAIError(f"Gọi API thất bại: {last}")


# ---------------------------------------------------------------- Speech-to-text

def upload(path: Path) -> str:
    with open(path, "rb") as f:
        r = _request("POST", f"{config.AAI_BASE}/v2/upload", data=f, timeout=1800,
                     headers={"Content-Type": "application/octet-stream"})
    if r.status_code != 200:
        raise AAIError(f"Tải tệp lên thất bại {r.status_code}: {r.text[:300]}")
    return r.json()["upload_url"]


def submit(audio_url: str, speakers_expected: int | None = None, language_code: str | None = None) -> str:
    # assemblyai-stt-3-7 keeps filler words unless told not to; older models dropped them by default.
    base: dict = {"audio_url": audio_url, "speaker_labels": True, "punctuate": True, "format_text": True,
                  "disfluencies": False}
    if language_code:
        base["language_code"] = language_code
    else:
        base["language_detection"] = True
    if speakers_expected:
        base["speakers_expected"] = speakers_expected

    from . import settings
    full = dict(base)
    if config.SPEECH_MODELS:
        full["speech_models"] = config.SPEECH_MODELS
    if settings.keyterms():
        full["keyterms_prompt"] = settings.keyterms()
    full.update(config.AAI_EXTRA_PARAMS)
    full.update(settings.transcript_params())  # bật/tắt trên giao diện: thực thể, cảm xúc, che PII, nhận diện tên

    no_extra = dict(base)
    if config.SPEECH_MODELS:
        no_extra["speech_models"] = config.SPEECH_MODELS

    # Thử từ cấu hình đầy đủ -> tối giản, phòng khi API không nhận tham số nào đó.
    errors = []
    for body in (full, no_extra, base):
        r = _request("POST", f"{config.AAI_BASE}/v2/transcript", json=body)
        if r.status_code == 200:
            return r.json()["id"]
        errors.append(f"{r.status_code}: {r.text[:300]}")
        if r.status_code in (401, 403):
            break
        log.warning("Transcript request bị từ chối (%s), thử cấu hình đơn giản hơn", r.text[:200])
    raise AAIError("Không tạo được bản chép lời: " + " | ".join(errors))


def get_transcript(transcript_id: str) -> dict:
    r = _request("GET", f"{config.AAI_BASE}/v2/transcript/{transcript_id}")
    if r.status_code != 200:
        raise AAIError(f"Không lấy được bản chép lời {r.status_code}: {r.text[:300]}")
    return r.json()


def wait_transcript(transcript_id: str, on_tick: Callable[[str], None] | None = None, poll: float = 5.0) -> dict:
    while True:
        t = get_transcript(transcript_id)
        st = t.get("status")
        if on_tick:
            on_tick(st)
        if st == "completed":
            return t
        if st == "error":
            raise AAIError(f"AssemblyAI báo lỗi: {t.get('error')}")
        time.sleep(poll)


# ---------------------------------------------------------------- LLM Gateway

_models_cache: list[str] | None = None
_models_failed_at = 0.0

_PREFER_SMART = ["gpt-6.1-sol", "claude-opus-5-5", "gpt-6-luna", "claude-sonnet", "claude-opus", "gpt-5", "gemini-3", "gemini-2.5-pro", "gpt-4.1", "claude", "gemini", "gpt"]
_PREFER_FAST = ["gpt-6-luna", "claude-haiku", "gemini-3.8-flash", "gemini-3", "claude-haiku", "gpt-5-mini", "gpt-4.1-mini", "flash", "mini", "haiku"]


def list_models() -> list[str]:
    global _models_cache, _models_failed_at
    if _models_cache is None:
        if time.time() - _models_failed_at < 300:
            raise AAIError("Tạm thời chưa lấy được danh sách mô hình")
        try:
            r = _request("GET", f"{config.LLM_BASE}/models", retries=2)
        except AAIError:
            _models_failed_at = time.time()
            raise
        if r.status_code != 200:
            _models_failed_at = time.time()
            raise AAIError(f"Không lấy được danh sách mô hình: {r.status_code} {r.text[:200]}")
        data = r.json()
        items = data.get("data", data if isinstance(data, list) else [])
        _models_cache = [m.get("id") if isinstance(m, dict) else str(m) for m in items]
    return _models_cache


def _pick(prefs: list[str]) -> str:
    try:
        models = list_models()
    except AAIError as e:
        log.warning("%s", e)
        return "claude-sonnet-4-5-20250929"
    for p in prefs:
        cands = sorted([m for m in models if p in m.lower()], reverse=True)
        if cands:
            return cands[0]
    return models[0] if models else "claude-sonnet-4-5-20250929"


def smart_model() -> str:
    return config.LLM_MODEL or _pick(_PREFER_SMART)


def fast_model() -> str:
    return config.LLM_FAST_MODEL or config.LLM_MODEL or _pick(_PREFER_FAST)


_llm_sem = threading.Semaphore(config.LLM_CONCURRENCY)
_model_limit: dict[str, int] = {}  # token/phút đã biết của từng model (đọc từ header)


def _est_tokens(messages: list[dict]) -> int:
    # Đo thực tế: tiếng Việt ~3.4 ký tự/token; dùng 3.0 cho an toàn
    n = 0.0
    for m in messages:
        c = m.get("content") or ""
        for part in [{"text": c}] if isinstance(c, str) else c:
            n += len(part["text"]) / 3.0 if "text" in part else 1500  # ảnh ~1100 token (đo 22/12)
    return int(n)


def chat(messages: list[dict], model: str | None = None, max_tokens: int = 4000, temperature: float = 0.2) -> str:
    """Gọi LLM Gateway; tự chờ khi bị 429, tự chuyển model dự phòng nếu yêu cầu vượt hạn mức của model."""
    first = model or smart_model()
    chain = [first] + [m for m in config.LLM_FALLBACKS if m != first]
    need = _est_tokens(messages) + max_tokens
    errors = []
    for m in chain:
        limit = _model_limit.get(m)
        if limit and need > limit * 0.9:
            errors.append(f"{m}: cần ~{need} token > hạn mức {limit}/phút")
            continue
        body = {"model": m, "messages": messages, "max_tokens": max_tokens, "temperature": temperature}
        for attempt in range(6):
            with _llm_sem:
                try:
                    r = _session.post(f"{config.LLM_BASE}/chat/completions", headers=_headers(), json=body, timeout=600)
                except requests.RequestException as e:
                    errors.append(f"{m}: {e}")
                    time.sleep(5 * (attempt + 1))
                    continue
            lim = r.headers.get("X-Ratelimit-Limit-Tokens")
            if lim and lim.isdigit():
                _model_limit[m] = int(lim)
            if r.status_code == 200:
                data = r.json()
                try:
                    return data["choices"][0]["message"]["content"] or ""
                except (KeyError, IndexError):
                    raise AAIError(f"LLM trả về dữ liệu không hợp lệ: {json.dumps(data)[:400]}") from None
            if r.status_code == 429:
                if _model_limit.get(m) and need > _model_limit[m] * 0.9:
                    errors.append(f"{m}: yêu cầu vượt hạn mức token/phút")
                    break  # chờ cũng vô ích -> model khác
                wait = float(r.headers.get("X-Ratelimit-Reset-Tokens") or r.headers.get("Retry-After") or 15)
                log.info("LLM %s bị giới hạn, chờ %.0fs", m, wait + 1)
                time.sleep(min(wait, 65) + 1)
                continue
            if r.status_code in (500, 502, 503, 504):
                time.sleep(5 * (attempt + 1))
                continue
            if "temperature" in body and r.status_code == 400 and "temperature" in r.text.lower():
                body.pop("temperature")
                continue
            errors.append(f"{m}: {r.status_code} {r.text[:200]}")
            break
    raise AAIError("LLM Gateway báo lỗi: " + " | ".join(errors[-4:]))


def chat_json(messages: list[dict], model: str | None = None, max_tokens: int = 6000) -> dict:
    text = chat(messages, model=model, max_tokens=max_tokens)
    return parse_json(text)


def parse_json(text: str) -> dict:
    s = text.strip()
    if s.startswith("```"):
        s = s.split("\n", 1)[1] if "\n" in s else s
        s = s.rsplit("```", 1)[0]
    a, b = s.find("{"), s.rfind("}")
    if a == -1 or b == -1:
        raise AAIError(f"LLM không trả về JSON hợp lệ: {text[:300]}")
    return json.loads(s[a:b + 1])
