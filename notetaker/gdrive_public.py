"""Đọc thư mục/tệp Google Drive mà không cần Google Cloud.

- Công khai ("Bất kỳ ai có đường liên kết"): đọc trực tiếp.
- Riêng tư: dùng phiên đăng nhập Google sẵn có trong trình duyệt của người dùng (chỉ cookie google.com,
  lưu cục bộ ở data/google_cookies.txt với quyền 600, chỉ dùng để đọc Drive).
"""
from __future__ import annotations

import logging
import re
import urllib.parse
from pathlib import Path

from . import config

log = logging.getLogger(__name__)

PRIVATE_HELP = (
    "Thư mục Google Drive này là riêng tư, cần đăng nhập tài khoản Google có quyền truy cập."
)
FILE_HELP = ("Tệp Google Drive này là riêng tư. Hãy kết nối tài khoản Google có quyền xem, "
             "ứng dụng sẽ tự tải lại.")

COOKIES = config.DATA_DIR / "google_cookies.txt"
BROWSER_FILE = config.DATA_DIR / "google_browser.txt"
DISCONNECT_FLAG = config.DATA_DIR / "google_disconnect_pending"  # ngắt kết nối sau khi tải xong
BROWSERS = ["chrome", "safari", "firefox", "edge", "brave", "chromium"]
_REFRESH_SECONDS = 30 * 60


class DrivePrivate(RuntimeError):
    pass


_CHROMIUM_DIRS = {
    "chrome": "Google/Chrome", "edge": "Microsoft Edge", "brave": "BraveSoftware/Brave-Browser",
    "chromium": "Chromium",
}


def list_profiles(browser: str) -> list[dict]:
    """Các hồ sơ của trình duyệt họ Chromium kèm email Google -> [{id, name, email}].
    Safari/Firefox: trả về [] (dùng hồ sơ mặc định)."""
    import json
    sub = _CHROMIUM_DIRS.get(browser)
    if not sub:
        return []
    state = Path.home() / "Library/Application Support" / sub / "Local State"
    try:
        cache = json.loads(state.read_text())["profile"]["info_cache"]
    except Exception:
        return []
    out = [{"id": k, "name": v.get("name") or k, "email": v.get("user_name") or "",
            "active": v.get("active_time", 0)} for k, v in cache.items()]
    out.sort(key=lambda p: (not p["email"], -p["active"]))
    for p in out:
        p.pop("active")
    return out


def connected_browser() -> dict | None:
    """-> {browser, profile, email, label} hoặc None"""
    import json
    if not BROWSER_FILE.exists():
        return None
    raw = BROWSER_FILE.read_text().strip()
    if not raw:
        return None
    try:
        d = json.loads(raw)
    except ValueError:  # định dạng cũ: chỉ có tên trình duyệt
        d = {"browser": raw, "profile": None, "email": ""}
    d["label"] = d.get("email") or d["browser"].capitalize()
    d["disconnect_pending"] = DISCONNECT_FLAG.exists()
    return d


def connect_browser(browser: str = "chrome", profile: str | None = None) -> int:
    """Dùng phiên đăng nhập Google đang có trong trình duyệt của người dùng (không cần Google Cloud).
    Chỉ lấy cookie của google.com, lưu ở data/google_cookies.txt (quyền 600), chỉ dùng để đọc Drive.
    `profile`: thư mục hồ sơ Chrome (vd "Default", "Profile 2"). Không truyền thì Chrome sẽ lấy
    hồ sơ vừa dùng gần nhất, dễ nhầm tài khoản nếu máy có nhiều hồ sơ."""
    import json

    from gdown._vendor._ytdlp_cookies import CHROMIUM_BASED_BROWSERS, extract_cookies_from_browser
    from gdown.download import _save_cookies
    if browser not in BROWSERS:
        raise ValueError("Trình duyệt không hợp lệ")
    profiles = list_profiles(browser)
    if profile and profiles and profile not in {p["id"] for p in profiles}:
        raise ValueError("Hồ sơ trình duyệt không hợp lệ")
    if not profile and profiles:
        profile = profiles[0]["id"]
    try:
        cookies = [c for c in extract_cookies_from_browser(browser, profile if browser in _CHROMIUM_DIRS else None)
                   if c.domain == "google.com" or c.domain.endswith(".google.com")]
    except Exception as e:
        raise RuntimeError(f"Không đọc được phiên đăng nhập từ {browser}: {e}") from e
    if browser in CHROMIUM_BASED_BROWSERS:  # Chromium lưu hạn theo micro-giây từ năm 1601
        for c in cookies:
            if c.expires:
                c.expires = c.expires // 1_000_000 - 11_644_473_600
    if not any(c.name in ("SID", "__Secure-1PSID", "__Secure-3PSID") for c in cookies):
        raise RuntimeError(f"Hồ sơ này chưa đăng nhập Google. Hãy mở {browser.capitalize()}, "
                           f"đăng nhập Google rồi thử lại.")
    COOKIES.parent.mkdir(parents=True, exist_ok=True)
    COOKIES.unlink(missing_ok=True)
    _save_cookies(cookies=cookies, cookies_file=str(COOKIES))
    email = next((p["email"] for p in profiles if p["id"] == profile), "")
    BROWSER_FILE.write_text(json.dumps({"browser": browser, "profile": profile, "email": email}))
    DISCONNECT_FLAG.unlink(missing_ok=True)
    return len(cookies)


def disconnect_browser() -> None:
    COOKIES.unlink(missing_ok=True)
    BROWSER_FILE.unlink(missing_ok=True)
    DISCONNECT_FLAG.unlink(missing_ok=True)


def request_disconnect(now: bool, pending: int) -> bool:
    """Ngắt kết nối. Nếu còn tệp Drive đang chờ tải và không yêu cầu ngắt ngay: giữ phiên đến khi tải xong.
    -> True nếu đã ngắt ngay."""
    if now or pending == 0:
        disconnect_browser()
        return True
    DISCONNECT_FLAG.write_text(str(pending))
    return False


def cancel_disconnect() -> None:
    DISCONNECT_FLAG.unlink(missing_ok=True)


def finish_pending_disconnect(pending: int) -> None:
    """Gọi sau mỗi tác vụ: hết tệp Drive đang chờ thì ngắt kết nối như người dùng đã yêu cầu."""
    if pending == 0 and DISCONNECT_FLAG.exists():
        log.info("Đã tải xong các tệp Drive, ngắt kết nối Google theo yêu cầu")
        disconnect_browser()


def is_login_error(err: str | None) -> bool:
    return bool(err) and ("Google Drive này là riêng tư" in err or "cần đăng nhập tài khoản Google" in err)


def _cookie_args() -> dict:
    """Tham số cookie cho gdown. Tự làm mới từ trình duyệt nếu bản lưu đã cũ."""
    b = connected_browser()
    if not b:
        return {"use_cookies": False}
    import time
    if not COOKIES.exists() or time.time() - COOKIES.stat().st_mtime > _REFRESH_SECONDS:
        try:
            connect_browser(b["browser"], b.get("profile"))
        except Exception as e:
            log.warning("Làm mới đăng nhập Google lỗi: %s", e)
    return {"use_cookies": True, "cookies_file": str(COOKIES)} if COOKIES.exists() else {"use_cookies": False}


def parse(url: str) -> tuple[str, str]:
    """-> (kind, id) với kind in folder|file"""
    m = re.search(r"/folders/([\w-]+)", url)
    if m:
        return "folder", m.group(1)
    m = re.search(r"/file/d/([\w-]+)", url) or re.search(r"[?&]id=([\w-]+)", url)
    if m:
        return "file", m.group(1)
    raise ValueError(f"Liên kết Google Drive không hợp lệ: {url}")


def file_link(fid: str, name: str = "") -> str:
    """Link 1 file, kèm tên (để hiển thị) trong phần #name=..."""
    base = f"https://drive.google.com/file/d/{fid}/view"
    return base + (f"#name={urllib.parse.quote(name)}" if name else "")


def name_from_link(url: str) -> str:
    m = re.search(r"#name=(.+)$", url)
    return urllib.parse.unquote(m.group(1)) if m else ""


def list_folder(url: str) -> list[dict]:
    """Liệt kê đệ quy file media trong thư mục Drive công khai -> [{id, name, path, folder}]"""
    import gdown
    kind, fid = parse(url)
    if kind == "file":
        return [{"id": fid, "name": name_from_link(url) or fid, "path": name_from_link(url) or fid, "folder": ""}]
    try:
        files = gdown.download_folder(id=fid, skip_download=True, quiet=True, **_cookie_args())
    except Exception as e:
        log.warning("gdown: %s", e)
        raise DrivePrivate(PRIVATE_HELP) from e
    if files is None:
        raise DrivePrivate(PRIVATE_HELP)
    out = []
    for f in files:
        rel = Path(getattr(f, "path", "") or getattr(f, "local_path", ""))
        if rel.suffix.lower() not in config.MEDIA_EXTS:
            continue
        parts = rel.parts
        out.append({"id": f.id, "name": rel.name, "path": str(rel),
                    "folder": "/".join(parts[:-1]) if len(parts) > 1 else ""})
    return out


def _download_ytdlp(fid: str, outdir: Path, with_video: bool = True, on_progress=None) -> tuple[Path, dict]:
    """Tải luồng video/audio từ trang xem Google Drive qua yt-dlp (dùng khi chủ tệp tắt nút Tải xuống)."""
    import yt_dlp

    from . import media

    def _hook(d: dict) -> None:
        if not on_progress:
            return
        st = d.get("status")
        if st == "downloading":
            dl = d.get("downloaded_bytes") or 0
            tot = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            spd = d.get("speed") or 0
            pct = min(99, int(dl * 100 / tot)) if tot > 0 else None
            parts = []
            if pct is not None:
                parts.append(f"{pct}%")
            if tot > 0:
                parts.append(f"{dl / 1e6:.1f} / {tot / 1e6:.1f} MB")
            elif dl > 0:
                parts.append(f"{dl / 1e6:.1f} MB")
            if spd > 0:
                parts.append(f"{spd / 1e6:.1f} MB/s")
            on_progress(pct, " · ".join(parts))
        elif st == "finished":
            on_progress(100, "100%")

    h = config.YT_MAX_HEIGHT
    fmt = (f"b[height<={h}]/bv*[height<={h}][vcodec^=avc1]+ba[ext=m4a]/bv*[height<={h}]+ba/b"
           if with_video else "bestaudio/best")
    opts = media._ydl_opts({
        "format": fmt,
        "merge_output_format": "mp4",
        "outtmpl": str(outdir / f"{fid}.%(ext)s"),
        "socket_timeout": 30,
        "retries": 3,
        "fragment_retries": 5,
        "progress_hooks": [_hook] if on_progress else [],
    })
    url = f"https://drive.google.com/file/d/{fid}/view"
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=True)
        path = Path(ydl.prepare_filename(info))
    if not path.exists():
        cands = [p for p in outdir.glob(f"{fid}.*") if not p.name.endswith((".part", ".ytdl")) and p.stat().st_size > 0]
        if not cands:
            raise RuntimeError("Đã tải luồng Google Drive nhưng không tìm thấy tệp")
        path = cands[0]
    meta = {"title": info.get("title"), "duration": info.get("duration")}
    return path, meta


def download_with_meta(fid: str, name: str, with_video: bool = True, on_progress=None) -> tuple[Path, dict]:
    import gdown
    outdir = config.MEDIA_DIR / "gdrive"
    outdir.mkdir(parents=True, exist_ok=True)
    ext = Path(name).suffix or ".mp4"
    dest = outdir / f"{fid}{ext}"
    if dest.exists() and dest.stat().st_size > 0:
        return dest, {}
    existing = [p for p in outdir.glob(f"{fid}.*") if not p.name.endswith((".part", ".ytdl")) and p.stat().st_size > 0]
    if existing and (not with_video or any(p.suffix.lower() in (".mp4", ".mkv", ".mov") for p in existing)):
        return existing[0], {}
    gdown_err: Exception | None = None
    try:
        res = gdown.download(id=fid, output=str(dest), quiet=True, resume=True, **_cookie_args())
        if res and dest.exists() and dest.stat().st_size > 0:
            return dest, {}
    except Exception as e:
        gdown_err = e
    # Dọn tệp rỗng (nếu có) rồi thử tải luồng xem trực tiếp qua yt-dlp (ví dụ video chỉ cho xem, tắt nút Tải xuống)
    if dest.exists() and dest.stat().st_size == 0:
        dest.unlink(missing_ok=True)
    log.info("gdown không tải được %s (%s) -> thử tải luồng video bằng yt-dlp", fid, gdown_err or "empty")
    try:
        return _download_ytdlp(fid, outdir, with_video=with_video, on_progress=on_progress)
    except Exception as e:
        log.warning("yt-dlp cũng không tải được Drive %s: %s", fid, e)
        raise DrivePrivate(FILE_HELP) from (gdown_err or e)


def download(fid: str, name: str, with_video: bool = True, on_progress=None) -> Path:
    return download_with_meta(fid, name, with_video=with_video, on_progress=on_progress)[0]
