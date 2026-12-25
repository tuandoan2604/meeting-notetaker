"""Cấu hình đọc từ file .env (hoặc biến môi trường)."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Chạy trong bản ứng dụng đóng gói (Meeting Notetaker.app): dữ liệu nằm trong ~/Library/Application Support,
# ffmpeg/ffprobe/mtrec/ocr/deno đi kèm trong Contents/MacOS thay vì lấy từ Homebrew hay biên dịch Swift lúc chạy.
BUNDLED = bool(getattr(sys, "frozen", False)) or os.environ.get("NOTETAKER_BUNDLED") == "1"
APP_HOME = (Path(os.environ.get("NOTETAKER_HOME", "~/Library/Application Support/Meeting Notetaker")).expanduser()
            if BUNDLED else ROOT)
BIN_DIR: Path | None = None
if BUNDLED:
    BIN_DIR = Path(os.environ.get("NOTETAKER_BIN_DIR") or Path(sys.executable).resolve().parent)
    APP_HOME.mkdir(parents=True, exist_ok=True)
    # yt-dlp tìm deno, các lệnh con tìm ffmpeg qua PATH
    os.environ["PATH"] = f"{BIN_DIR}:{os.environ.get('PATH') or '/usr/bin:/bin:/usr/sbin:/sbin'}"


def bundled_bin(name: str) -> Path | None:
    """Đường dẫn công cụ đi kèm ứng dụng (None khi chạy từ mã nguồn hoặc không có)."""
    if BIN_DIR and (BIN_DIR / name).is_file():
        return BIN_DIR / name
    return None


def _load_dotenv(path: Path) -> None:
    if not path.exists():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        key, val = key.strip(), val.strip()
        if len(val) >= 2 and val[0] == val[-1] and val[0] in "\"'":
            val = val[1:-1]
        os.environ.setdefault(key, val)


ENV_FILE = Path(os.environ.get("NOTETAKER_ENV_FILE", APP_HOME / ("config.env" if BUNDLED else ".env")))
_load_dotenv(ENV_FILE)


def _source_version() -> str:
    try:
        import tomllib
        return tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
    except Exception:
        return "0.0.0"


# The app bundle has no pyproject.toml: the launcher passes its CFBundleShortVersionString
VERSION = os.environ.get("NOTETAKER_VERSION", "").strip() or _source_version()
REPO_URL = "https://github.com/tuandoan2604/meeting-notetaker"
COPYRIGHT = "© 2026 Tuannodev"
LICENSE_NAME = "MIT"
# Static release manifest (see scripts/make_manifest.py). Empty = never check.
UPDATE_URL = os.environ.get("UPDATE_URL", "https://notetaker.trustsoft.stream/latest.json").strip()


def _path(name: str, default: str) -> Path:
    p = Path(os.environ.get(name, default)).expanduser()
    if not p.is_absolute():
        p = APP_HOME / p
    return p


ASSEMBLYAI_API_KEY = os.environ.get("ASSEMBLYAI_API_KEY", "").strip()
AAI_BASE = os.environ.get("AAI_BASE", "https://api.assemblyai.com").rstrip("/")
LLM_BASE = os.environ.get("LLM_BASE", "https://llm-gateway.assemblyai.com/v1").rstrip("/")

# Danh sách model STT theo thứ tự ưu tiên (AssemblyAI tự fallback).
# universal-3-pro / universal-3-5-pro retire 01/02 and 01/03/2027 and never covered Vietnamese;
# AssemblyAI will route them to assemblyai-stt-3-7 then, so configs that still name them move now.
_RETIRED_STT = {"universal-3-pro": "assemblyai-stt-3-7", "universal-3-5-pro": "assemblyai-stt-3-7"}


def speech_models(raw: str) -> list[str]:
    return list(dict.fromkeys(_RETIRED_STT.get(m.strip(), m.strip()) for m in raw.split(",") if m.strip()))


SPEECH_MODELS = speech_models(os.environ.get("SPEECH_MODELS", "assemblyai-stt-3-7,universal-2"))
# Tham số bổ sung gửi kèm yêu cầu transcript (JSON). Nếu API từ chối sẽ tự bỏ.
try:
    AAI_EXTRA_PARAMS = json.loads(os.environ.get("AAI_EXTRA_PARAMS", '{"language_detection_options": {"code_switching": true}}'))
except json.JSONDecodeError:
    AAI_EXTRA_PARAMS = {}
# Từ khoá chuyên ngành giúp nhận dạng đúng hơn (tên riêng, thuật ngữ), cách nhau bởi dấu phẩy.
KEYTERMS = [k.strip() for k in os.environ.get("KEYTERMS", "").split(",") if k.strip()]

# Model LLM trên LLM Gateway. Để trống = tự chọn model tốt nhất có sẵn.
LLM_MODEL = os.environ.get("LLM_MODEL", "").strip()
LLM_FAST_MODEL = os.environ.get("LLM_FAST_MODEL", "").strip()
# Model nhìn ảnh slide/biểu đồ. Để trống = không gửi ảnh, chỉ dùng chữ OCR (gpt-6-luna không nhận ảnh)
LLM_VISION_MODEL = os.environ.get("LLM_VISION_MODEL", "gemini-3.8-flash").strip()
# Model dự phòng khi model chính bị giới hạn token/phút
LLM_FALLBACKS = [m.strip() for m in os.environ.get("LLM_FALLBACKS", "claude-opus-5-5,gpt-6-luna,gemini-3.8-flash").split(",") if m.strip()]
# Số yêu cầu LLM chạy cùng lúc (tránh vượt hạn mức token/phút khi xử lý hàng loạt)
LLM_CONCURRENCY = int(os.environ.get("LLM_CONCURRENCY", "2"))

DATA_DIR = _path("DATA_DIR", "data")
KB_DIR = _path("KB_DIR", "kb")
DB_PATH = DATA_DIR / "notetaker.sqlite"
MEDIA_DIR = DATA_DIR / "media"
# Âm thanh đã nén để phát lại (~14 MB/giờ). Có thể đặt vào thư mục Google Drive để đỡ tốn dung lượng máy
AUDIO_DIR = _path("AUDIO_DIR", str(MEDIA_DIR / "audio"))
TRANSCRIPT_DIR = DATA_DIR / "transcripts"
RECORDING_DIR = DATA_DIR / "recordings"

WORKERS = int(os.environ.get("WORKERS", "4"))
# Tách ảnh (slide/màn hình) từ video + OCR
EXTRACT_IMAGES = os.environ.get("EXTRACT_IMAGES", "1").lower() not in ("0", "false", "no")
MAX_FRAMES_PER_HOUR = int(os.environ.get("MAX_FRAMES_PER_HOUR", "120"))
YT_MAX_HEIGHT = int(os.environ.get("YT_MAX_HEIGHT", "1080"))
# Giữ lại file video gốc tải về (YouTube/Drive) sau khi xử lý? Mặc định xoá cho nhẹ ổ.
KEEP_SOURCE_VIDEO = os.environ.get("KEEP_SOURCE_VIDEO", "0").lower() in ("1", "true", "yes")
# Google Drive API (OAuth Desktop client)
GOOGLE_CREDENTIALS = _path("GOOGLE_CREDENTIALS", "google_credentials.json")
YTDLP_COOKIES_BROWSER = os.environ.get("YTDLP_COOKIES_BROWSER", "").strip()  # vd: chrome
NOTE_LANGUAGE = os.environ.get("NOTE_LANGUAGE", "Tiếng Việt")
# Tên của chủ máy trong ghi chú cuộc họp ghi trên máy này (để trống = lấy tên tài khoản macOS)
MY_NAME = os.environ.get("MY_NAME", "").strip()
HOST = os.environ.get("HOST", "127.0.0.1")
PORT = int(os.environ.get("PORT", "8765"))

MEDIA_EXTS = {
    ".mp4", ".mkv", ".mov", ".webm", ".avi", ".m4v", ".flv", ".wmv", ".ts",
    ".mp3", ".m4a", ".wav", ".aac", ".flac", ".ogg", ".opus", ".wma", ".amr", ".3gp",
}

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".heic", ".webp", ".tiff"}
DOC_EXTS = {".pdf", *IMAGE_EXTS}

for d in (DATA_DIR, KB_DIR, MEDIA_DIR, AUDIO_DIR, TRANSCRIPT_DIR, RECORDING_DIR):
    d.mkdir(parents=True, exist_ok=True)
