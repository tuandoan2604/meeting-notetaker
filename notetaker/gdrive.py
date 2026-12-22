"""Google Drive qua API (OAuth Desktop, quyền chỉ đọc).

Nguồn hỗ trợ:
  gdrive:all                                   -> toàn bộ video/âm thanh trong Drive của bạn
  gdrive:<folderId>                            -> 1 thư mục (quét cả thư mục con)
  https://drive.google.com/drive/folders/<id>  -> như trên
  https://drive.google.com/file/d/<id>/view    -> 1 file
"""
from __future__ import annotations

import io
import logging
import re
import threading
from pathlib import Path

from . import config

log = logging.getLogger(__name__)

SCOPES = ["https://www.googleapis.com/auth/drive.readonly"]
TOKEN = config.DATA_DIR / "google_token.json"
MEDIA_Q = "(mimeType contains 'video/' or mimeType contains 'audio/') and trashed = false"
FIELDS = "nextPageToken, files(id, name, mimeType, size, createdTime, modifiedTime, parents, webViewLink, videoMediaMetadata)"

_local = threading.local()
_folder_names: dict[str, str] = {}


def is_drive_source(s: str) -> bool:
    return s.startswith("gdrive:") or "drive.google.com" in s


def is_connected() -> bool:
    return TOKEN.exists()


def has_credentials() -> bool:
    return config.GOOGLE_CREDENTIALS.exists()


def login() -> str:
    """Mở trình duyệt để người dùng đăng nhập Google và cấp quyền đọc Drive. Lưu token vào data/google_token.json."""
    from google_auth_oauthlib.flow import InstalledAppFlow
    if not has_credentials():
        raise RuntimeError(f"Chưa có tệp OAuth client: {config.GOOGLE_CREDENTIALS} (xem README, mục Google Drive API chính thức)")
    flow = InstalledAppFlow.from_client_secrets_file(str(config.GOOGLE_CREDENTIALS), SCOPES)
    creds = flow.run_local_server(port=0, open_browser=True,
                                  success_message="Đã kết nối Google Drive. Anh có thể đóng tab này.")
    TOKEN.write_text(creds.to_json())
    _local.svc = None
    about = service().about().get(fields="user(emailAddress)").execute()
    return about["user"]["emailAddress"]


def logout() -> None:
    TOKEN.unlink(missing_ok=True)
    _local.svc = None


def _creds():
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    if not TOKEN.exists():
        raise RuntimeError("Chưa kết nối Google Drive API. Chạy: ./run.sh drive-login")
    creds = Credentials.from_authorized_user_file(str(TOKEN), SCOPES)
    if not creds.valid and creds.expired and creds.refresh_token:
        creds.refresh(Request())
        TOKEN.write_text(creds.to_json())
    return creds


def service():
    svc = getattr(_local, "svc", None)
    if svc is None:
        from googleapiclient.discovery import build
        svc = build("drive", "v3", credentials=_creds(), cache_discovery=False)
        _local.svc = svc
    return svc


def account() -> str | None:
    try:
        return service().about().get(fields="user(emailAddress)").execute()["user"]["emailAddress"]
    except Exception:
        return None


# ---------------------------------------------------------------- liệt kê

def _parse(src: str) -> tuple[str, str | None]:
    """-> (kind, id) với kind in all|folder|file"""
    s = src.strip()
    if s in ("gdrive:all", "gdrive:", "gdrive:*"):
        return "all", None
    if s.startswith("gdrive:"):
        return "folder", s[7:]
    m = re.search(r"/folders/([\w-]+)", s)
    if m:
        return "folder", m.group(1)
    m = re.search(r"/file/d/([\w-]+)", s) or re.search(r"[?&]id=([\w-]+)", s)
    if m:
        return "file", m.group(1)
    raise ValueError(f"Liên kết Google Drive không hợp lệ: {src}")


def folder_name(fid: str | None) -> str:
    if not fid:
        return ""
    if fid not in _folder_names:
        try:
            _folder_names[fid] = service().files().get(fileId=fid, fields="name").execute()["name"]
        except Exception:
            _folder_names[fid] = ""
    return _folder_names[fid]


def _list(q: str) -> list[dict]:
    out, token = [], None
    while True:
        res = service().files().list(q=q, fields=FIELDS, pageSize=1000, pageToken=token,
                                     orderBy="createdTime", spaces="drive").execute()
        out += res.get("files", [])
        token = res.get("nextPageToken")
        if not token:
            return out


def list_media(src: str) -> list[dict]:
    kind, fid = _parse(src)
    if kind == "file":
        f = service().files().get(fileId=fid, fields=FIELDS.split("files(")[1].rstrip(")")).execute()
        f["folder"] = folder_name((f.get("parents") or [None])[0])
        return [f]
    if kind == "all":
        files = _list(MEDIA_Q)
        for f in files:
            f["folder"] = folder_name((f.get("parents") or [None])[0])
        return files
    # thư mục: duyệt cả thư mục con
    root_name = folder_name(fid)
    out, stack = [], [(fid, root_name)]
    while stack:
        cur, path = stack.pop()
        for f in _list(f"'{cur}' in parents and trashed = false and "
                       f"(mimeType = 'application/vnd.google-apps.folder' or mimeType contains 'video/' or mimeType contains 'audio/')"):
            if f["mimeType"] == "application/vnd.google-apps.folder":
                stack.append((f["id"], f"{path}/{f['name']}" if path else f["name"]))
            else:
                f["folder"] = path
                out.append(f)
    return out


# ---------------------------------------------------------------- tải về

def download(file_id: str, name: str) -> Path:
    from googleapiclient.http import MediaIoBaseDownload
    outdir = config.MEDIA_DIR / "gdrive"
    outdir.mkdir(parents=True, exist_ok=True)
    ext = Path(name).suffix or ".mp4"
    dest = outdir / f"{file_id}{ext}"
    if dest.exists() and dest.stat().st_size > 0:
        return dest
    tmp = dest.with_suffix(dest.suffix + ".part")
    req = service().files().get_media(fileId=file_id)
    with io.FileIO(tmp, "wb") as fh:
        dl = MediaIoBaseDownload(fh, req, chunksize=64 * 1024 * 1024)
        done = False
        while not done:
            status, done = dl.next_chunk(num_retries=5)
            if status:
                log.info("Drive %s: %d%%", name, int(status.progress() * 100))
    tmp.rename(dest)
    return dest
