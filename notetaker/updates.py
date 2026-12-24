"""Check a static manifest for a newer release. Nothing about the user or their data is sent."""
from __future__ import annotations

import logging
import threading
import time

import requests

from . import config

log = logging.getLogger(__name__)

TTL = 6 * 3600
_lock = threading.Lock()
_cache: dict = {"at": 0.0, "manifest": None}


def parse_version(v: str) -> tuple[int, ...]:
    parts = []
    for p in str(v or "").strip().lstrip("vV").split("."):
        digits = "".join(c for c in p if c.isdigit())
        parts.append(int(digits) if digits else 0)
    return tuple(parts)


def is_newer(latest: str, current: str) -> bool:
    a, b = parse_version(latest), parse_version(current)
    n = max(len(a), len(b))
    return a + (0,) * (n - len(a)) > b + (0,) * (n - len(b))


def _fetch() -> dict | None:
    r = requests.get(config.UPDATE_URL, timeout=8, headers={"User-Agent": f"MeetingNotetaker/{config.VERSION}"})
    r.raise_for_status()
    m = r.json()
    # only offer a download over https; the link is opened in the user's browser
    if not isinstance(m, dict) or not m.get("version") or not str(m.get("url") or "").startswith("https://"):
        raise ValueError("manifest thiếu version hoặc url https")
    return m


def check(force: bool = False) -> dict:
    """-> {current, latest, available, url, notes, published_at, checked, error}. Never raises."""
    out = {"current": config.VERSION, "latest": None, "available": False, "url": None, "notes": None,
           "published_at": None, "checked": False, "error": None}
    if not config.UPDATE_URL:
        return out
    with _lock:
        if force or time.time() - _cache["at"] > TTL:
            try:
                _cache["manifest"] = _fetch()
            except Exception as e:
                log.info("Không kiểm tra được bản mới: %s", e)
                out["error"] = str(e)[:200]
                if force:
                    _cache["manifest"] = None
            _cache["at"] = time.time()  # also after a failure: do not retry on every page load
        m = _cache["manifest"]
    if m:
        out.update(latest=str(m["version"]), available=is_newer(m["version"], config.VERSION), url=m["url"],
                   notes=m.get("notes"), published_at=m.get("published_at"), checked=True, error=None)
    return out
