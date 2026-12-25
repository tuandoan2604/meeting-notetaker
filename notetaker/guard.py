"""Keep the local server local: only pages served by this app may call it."""
from __future__ import annotations

import os
import re

from starlette.datastructures import MutableHeaders
from starlette.responses import JSONResponse

from . import config

LOCAL_HOSTS = {"127.0.0.1", "localhost", "[::1]"}
ITEM_ID = re.compile(r"[A-Za-z0-9_-]{1,120}")
RESPONSE_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Cross-Origin-Resource-Policy": "same-origin",
}


def allowed_hosts() -> set[str]:
    extra = {h.strip().lower() for h in os.environ.get("ALLOWED_HOSTS", "").split(",") if h.strip()}
    return LOCAL_HOSTS | extra | ({config.HOST.lower()} - {"0.0.0.0", "::", ""})


def hostname(netloc: str) -> str:
    netloc = netloc.strip().lower()
    if netloc.startswith("["):
        return netloc[: netloc.find("]") + 1]
    return netloc.split(":", 1)[0]


def refusal(path: str, headers: dict[str, str]) -> tuple[int, str] | None:
    """Why a request must not reach the app, or None."""
    host = headers.get("host", "")
    # A hostile site can point its own name at 127.0.0.1 (DNS rebinding); its requests still carry that name.
    if hostname(host) not in allowed_hosts():
        return 403, "Host not allowed"
    origin = headers.get("origin")
    if origin is not None and origin.lower() not in (f"http://{host.lower()}", f"https://{host.lower()}"):
        return 403, "Cross-origin request refused"
    if path.startswith("/api/") and headers.get("sec-fetch-site", "same-origin") not in ("same-origin", "none"):
        return 403, "Cross-site request refused"
    segs = path.split("/")
    if any(s in ("..", ".") or "\\" in s or "\x00" in s for s in segs):
        return 404, "Not Found"
    # Item ids become file and folder names under the data directory.
    if len(segs) > 3 and segs[1:3] == ["api", "items"] and not ITEM_ID.fullmatch(segs[3]):
        return 404, "Not Found"
    return None


class LocalOnly:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        headers = {k.decode("latin-1").lower(): v.decode("latin-1") for k, v in scope["headers"]}
        refused = refusal(scope["path"], headers)
        if refused:
            return await JSONResponse({"detail": refused[1]}, status_code=refused[0])(scope, receive, send)

        async def send_with_headers(message):
            if message["type"] == "http.response.start":
                h = MutableHeaders(scope=message)
                for k, v in RESPONSE_HEADERS.items():
                    h.setdefault(k, v)
            await send(message)

        await self.app(scope, receive, send_with_headers)
