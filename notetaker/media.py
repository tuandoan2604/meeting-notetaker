"""Chuẩn bị audio (ffmpeg) và tải YouTube (yt-dlp)."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import logging
import re
import shutil
import subprocess
from pathlib import Path

from . import config

log = logging.getLogger(__name__)

FFMPEG = str(config.bundled_bin("ffmpeg") or shutil.which("ffmpeg") or "/opt/homebrew/bin/ffmpeg")
FFPROBE = str(config.bundled_bin("ffprobe") or shutil.which("ffprobe") or "/opt/homebrew/bin/ffprobe")

YT_RE = re.compile(r"(youtube\.com|youtu\.be)/", re.I)


def is_url(s: str) -> bool:
    return s.startswith("http://") or s.startswith("https://")


def is_youtube(s: str) -> bool:
    return bool(YT_RE.search(s))


def file_id(path: Path) -> str:
    """ID ổn định cho file: hash 2MB đầu + kích thước."""
    h = hashlib.sha1()
    size = path.stat().st_size
    h.update(str(size).encode())
    with open(path, "rb") as f:
        h.update(f.read(2 * 1024 * 1024))
    return "f_" + h.hexdigest()[:16]


def probe_duration(path: Path) -> float:
    try:
        out = subprocess.run(
            [FFPROBE, "-v", "error", "-show_entries", "format=duration", "-of", "json", str(path)],
            capture_output=True, text=True, timeout=120,
        ).stdout
        return float(json.loads(out)["format"]["duration"])
    except Exception:
        return 0.0


def prepare_audio(src: Path, dest: Path) -> Path:
    """Tách audio, mono 16kHz, nén Opus ~32kbps (1 giờ ≈ 14MB) để upload nhanh."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size > 0:
        return dest
    tmp = dest.with_suffix(".tmp" + dest.suffix)
    cmd = [FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-i", str(src), "-vn", "-sn", "-dn",
           "-ac", "1", "-ar", "16000", "-c:a", "libopus", "-b:a", "32k", "-application", "voip", str(tmp)]
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        tmp.unlink(missing_ok=True)
        raise RuntimeError(f"ffmpeg lỗi: {p.stderr[-500:]}")
    tmp.rename(dest)
    return dest


def concat_audio(parts: list[Path], dest: Path) -> Path:
    """Join several recordings of one session, in order, into the same format prepare_audio makes."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size > 0:
        return dest
    tmp = dest.with_suffix(".tmp" + dest.suffix)
    cmd = [FFMPEG, "-y", "-hide_banner", "-loglevel", "error"]
    for p in parts:
        cmd += ["-i", str(p)]
    # concat needs identical sample rate and layout on every input
    norm = "".join(f"[{i}:a:0]aresample=16000,aformat=sample_fmts=fltp:channel_layouts=mono[a{i}];" for i in range(len(parts)))
    graph = norm + "".join(f"[a{i}]" for i in range(len(parts))) + f"concat=n={len(parts)}:v=0:a=1[out]"
    cmd += ["-filter_complex", graph, "-map", "[out]", "-c:a", "libopus", "-b:a", "32k", "-application", "voip", str(tmp)]
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        tmp.unlink(missing_ok=True)
        raise RuntimeError(f"ffmpeg lỗi: {p.stderr[-500:]}")
    tmp.rename(dest)
    return dest


def find_media(folder: Path) -> list[Path]:
    return sorted(p for p in folder.rglob("*") if p.is_file() and p.suffix.lower() in config.MEDIA_EXTS | {".pdf"}
                  and not p.name.startswith("."))


# ---------------------------------------------------------------- YouTube

YT_PRIVATE_HELP = (
    "Video YouTube này chỉ dành cho hội viên hoặc ở chế độ riêng tư, "
    "cần đăng nhập tài khoản Google có quyền xem."
)
_ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")
_YT_AUTH_RE = re.compile(
    r"members-only|members on level|join this channel|private video|this video is private|sign in to confirm|login required|use --cookies",
    re.I,
)


class YouTubePrivate(RuntimeError):
    pass


YT_MEMBERS_HELP = (
    "Video chỉ dành cho hội viên của kênh. Tài khoản Google đang kết nối{who} chưa tham gia gói hội viên này. "
    "Đổi sang tài khoản đã là hội viên rồi bấm Thử lại, hoặc Xoá mục này."
)
_YT_MEMBERS_RE = re.compile(r"members on level|members-only|join this channel", re.I)


def _raise_yt_error(exc: Exception) -> None:
    msg = _ANSI_RE.sub("", str(exc)).strip()
    if _YT_AUTH_RE.search(msg):
        from . import gdrive_public
        con = None if config.YTDLP_COOKIES_BROWSER else gdrive_public.connected_browser()
        if (con or config.YTDLP_COOKIES_BROWSER) and _YT_MEMBERS_RE.search(msg):
            # Đã đăng nhập mà vẫn bị chặn -> không phải lỗi đăng nhập, kết nối lại cũng không giải quyết được
            who = f" ({con['email']})" if con and con.get("email") else ""
            raise YouTubePrivate(YT_MEMBERS_HELP.format(who=who)) from exc
        raise YouTubePrivate(YT_PRIVATE_HELP) from exc
    raise RuntimeError(msg) from exc


def _ydl_opts(extra: dict | None = None) -> dict:
    opts = {
        "quiet": True,
        "no_warnings": True,
        "no_color": True,
        "noprogress": True,
        "ignoreerrors": False,
        "js_runtimes": {"node": {}, "deno": {}},
    }
    if config.YTDLP_COOKIES_BROWSER:
        parts = [p.strip() for p in config.YTDLP_COOKIES_BROWSER.split(":", 1)]
        opts["cookiesfrombrowser"] = tuple(parts)
    else:
        from . import gdrive_public
        con = gdrive_public.connected_browser()
        if con:
            opts["cookiesfrombrowser"] = (con["browser"], con["profile"]) if con.get("profile") else (con["browser"],)
    if extra:
        opts.update(extra)
    return opts


def expand_youtube(url: str) -> list[dict]:
    """Trả về danh sách video (id, url, title) – hỗ trợ video lẻ, playlist, kênh, tab /streams."""
    import yt_dlp

    try:
        with yt_dlp.YoutubeDL(_ydl_opts({"extract_flat": "in_playlist", "skip_download": True})) as ydl:
            info = ydl.extract_info(url, download=False)
    except Exception as e:
        _raise_yt_error(e)
    out: list[dict] = []

    def walk(node: dict, channel: str | None):
        if not node:
            return
        entries = node.get("entries")
        if entries is not None:
            ch = node.get("channel") or node.get("uploader") or channel
            for e in entries:
                walk(e, ch)
            return
        vid = node.get("id")
        if not vid:
            return
        out.append({
            "id": vid,
            "url": node.get("webpage_url") or node.get("url") or f"https://www.youtube.com/watch?v={vid}",
            "title": node.get("title") or vid,
            "channel": node.get("channel") or node.get("uploader") or channel,
            "live_status": node.get("live_status"),
            "duration": node.get("duration"),
        })

    walk(info, None)
    # Kênh có nhiều tab (videos/streams/shorts) -> có thể trùng
    seen, uniq = set(), []
    for v in out:
        if v["id"] not in seen:
            seen.add(v["id"])
            uniq.append(v)
    return uniq


def _has_video_ext(p: Path) -> bool:
    return p.suffix.lower() in (".mp4", ".mkv", ".mov") and p.stat().st_size > 0


def youtube_date(info: dict) -> str | None:
    """Day the video aired, as YYYY-MM-DD in local time."""
    # Livestreams: upload_date is when the page or the replay was created (wrong for 32 of 140, measured 27/12).
    if info.get("release_timestamp"):
        return dt.datetime.fromtimestamp(info["release_timestamp"]).strftime("%Y-%m-%d")
    d = info.get("release_date") or info.get("upload_date") or ""
    return f"{d[:4]}-{d[4:6]}-{d[6:]}" if len(d) == 8 else None


def download_youtube(url: str, video_id: str, with_video: bool = False, on_progress=None) -> tuple[Path, dict]:
    import yt_dlp

    outdir = config.MEDIA_DIR / "youtube"
    outdir.mkdir(parents=True, exist_ok=True)
    existing = [p for p in outdir.glob(f"{video_id}.*") if not p.name.endswith((".part", ".json", ".ytdl"))]
    meta_path = outdir / f"{video_id}.json"
    if existing and meta_path.exists() and (not with_video or any(_has_video_ext(p) for p in existing)):
        return next((p for p in existing if _has_video_ext(p)), existing[0]), json.loads(meta_path.read_text())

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
    fmt = (f"bv*[height<={h}][vcodec^=avc1]+ba[ext=m4a]/bv*[height<={h}]+ba/b[height<={h}]/b"
           if with_video else "bestaudio/best")
    opts = _ydl_opts({
        "format": fmt,
        "merge_output_format": "mp4",
        "outtmpl": str(outdir / "%(id)s.%(ext)s"),
        "live_from_start": True,      # live đang phát: tải từ đầu đến khi kết thúc
        "socket_timeout": 30,
        "retries": 3,
        "fragment_retries": 5,
        "progress_hooks": [_hook] if on_progress else [],
    })
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=True)
            path = Path(ydl.prepare_filename(info))
    except Exception as e:
        _raise_yt_error(e)
    if not path.exists():
        cands = [p for p in outdir.glob(f"{video_id}.*") if not p.name.endswith((".part", ".json", ".ytdl"))]
        if not cands:
            raise RuntimeError("Đã tải xong từ YouTube nhưng không tìm thấy tệp")
        path = next((p for p in cands if _has_video_ext(p)), cands[0])
    meta = {
        "id": info.get("id"),
        "title": info.get("title"),
        "channel": info.get("channel") or info.get("uploader"),
        "upload_date": info.get("upload_date"),
        "release_date": info.get("release_date"),
        "release_timestamp": info.get("release_timestamp"),
        "duration": info.get("duration"),
        "webpage_url": info.get("webpage_url") or url,
        "description": (info.get("description") or "")[:3000],
        "was_live": info.get("was_live") or info.get("live_status") in ("was_live", "post_live"),
    }
    meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2))
    return path, meta
