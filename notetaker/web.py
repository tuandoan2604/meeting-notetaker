"""Web app: quản lý bản ghi, xem recap, tìm kiếm, hỏi đáp, ghi âm cuộc họp."""
from __future__ import annotations

import json
import logging
import re
import shutil
import time
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import config, db, frames, guard, kb, pipeline, recap, settings
from .recorder import RECORDER

log = logging.getLogger(__name__)
app = FastAPI(title="AI Notetaker", docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(guard.LocalOnly)
STATIC = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=STATIC), name="static")


@app.on_event("startup")
def _startup():
    # Chỉ một tiến trình được tự chạy tiếp hàng đợi trên cùng thư mục dữ liệu (tránh xử lý trùng)
    import fcntl
    global _lock_fd
    _lock_fd = open(config.DATA_DIR / "worker.lock", "w")  # noqa: SIM115 - giữ mở suốt vòng đời tiến trình
    try:
        fcntl.flock(_lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        log.warning("Đã có một phiên Notetaker khác đang chạy trên cùng dữ liệu, phiên này không tự chạy tiếp hàng đợi")
        return
    n = pipeline.resume_pending()
    if n:
        log.info("Tiếp tục %d job đang dở", n)


_lock_fd = None


@app.get("/", response_class=HTMLResponse)
def index():
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    for f in ("app.js", "app.css"):  # tránh trình duyệt dùng bản cũ trong cache
        html = html.replace(f"/static/{f}", f"/static/{f}?v={int((STATIC / f).stat().st_mtime)}")
    return html


# ---------------------------------------------------------------- items

def _brief(it: dict) -> dict:
    rc = it.get("recap") or {}
    fp = frames.frames_path(it["id"])
    n_frames = len(json.loads(fp.read_text(encoding="utf-8"))) if fp.exists() else 0
    return {k: it.get(k) for k in ("id", "title", "source_type", "source", "collection", "recorded_at", "duration",
                                   "status", "error", "language", "created_at")} | {
        "recap_title": rc.get("title"), "tldr": rc.get("tldr"), "tags": rc.get("tags") or [], "type": rc.get("type"),
        "n_actions": len(rc.get("action_items") or []), "n_frames": n_frames,
        "speakers": [v for v in (rc.get("speakers") or {}).values() if v][:4],
        "progress": pipeline.get_progress(it["id"])}


@app.get("/api/items")
def items(collection: str | None = None):
    return [_brief(i) for i in db.list_items(collection=collection)]


class CollCreateIn(BaseModel):
    name: str
    item_ids: list[str] = []


class CollRenameIn(BaseModel):
    name: str


@app.get("/api/collections")
def collections():
    return db.collections()


@app.post("/api/collections")
def create_collection(body: CollCreateIn):
    name = body.name.strip()
    if not name:
        raise HTTPException(400, "Tên bộ sưu tập không được để trống")
    db.create_collection(name)
    ids = [i for i in body.item_ids if db.get_item(i)]
    for item_id in ids:
        db.upsert_item(item_id, collection=name)
    _refresh_notes(ids)
    return {"name": name, "assigned": len(ids)}


@app.patch("/api/collections/{name:path}")
def rename_collection(name: str, body: CollRenameIn):
    new_name = body.name.strip()
    if not new_name:
        raise HTTPException(400, "Tên bộ sưu tập không được để trống")
    ids = [i["id"] for i in db.list_items(collection=name.strip())]
    res = db.rename_collection(name, new_name)
    _refresh_notes(ids)
    return res


@app.delete("/api/collections/{name:path}")
def delete_collection(name: str):
    ids = [i["id"] for i in db.list_items(collection=name.strip())] if name.strip() else []
    res = db.delete_collection(name)
    _refresh_notes(ids)
    return res


def _refresh_notes(ids: list[str]) -> None:
    """Rewrite notes so their KB folder and frontmatter follow a collection change."""
    old_dirs = set()
    for item_id in ids:
        it = db.get_item(item_id)
        if not (it and recap.load_transcript(item_id)):
            continue
        if it.get("note_path"):
            old_dirs.add(Path(it["note_path"]).parent)
        try:
            recap.finalize(item_id, regenerate_recap=False)
        except Exception:
            log.exception("note refresh failed for %s", item_id)
    for d in old_dirs:  # drop folders the move left empty
        for sub in (d / "assets", d):
            try:
                sub.rmdir()
            except OSError:
                pass


@app.get("/api/status")
def status():
    its = db.list_items()
    by: dict[str, int] = {}
    for i in its:
        by[i["status"]] = by.get(i["status"], 0) + 1
    return {"counts": by, "total": len(its), "api_key": bool(config.ASSEMBLYAI_API_KEY),
            "recorder": RECORDER.status(), "kb_dir": str(config.KB_DIR), "ui_lang": settings.load()["ui_lang"]}


@app.get("/api/items/{item_id}/progress")
def item_progress(item_id: str):
    it = db.get_item(item_id)
    if not it:
        raise HTTPException(404)
    return {"status": it["status"], "progress": pipeline.get_progress(item_id), "error": it.get("error")}


@app.get("/api/items/{item_id}")
def item(item_id: str):
    it = db.get_item(item_id)
    if not it:
        raise HTTPException(404)
    it["progress"] = pipeline.get_progress(item_id)
    simple = recap.load_transcript(item_id) or {"utterances": []}
    spk_ids = sorted({u["spk"] for u in simple["utterances"]})
    it["speaker_names"] = {s: recap.speaker_name(s, it) for s in spk_ids}
    auto = (it.get("meta") or {}).get("auto_speakers") or {}
    it["speaker_source"] = {s: "user" if (it.get("speakers") or {}).get(s) else "mic" if auto.get(s) else "" for s in spk_ids}
    sug = (it.get("meta") or {}).get("speaker_suggest") or {}
    it["speaker_suggest"] = {s: sug[s] for s in spk_ids if s in sug and not it["speaker_source"][s]}
    it["utterances"] = simple["utterances"]
    it["entities"] = simple.get("entities") or []
    it["pii_redacted"] = bool(simple.get("pii_redacted"))
    if simple.get("sentiment"):  # tỷ lệ tích cực / trung tính / tiêu cực theo từng người nói
        agg: dict = {}
        for x in simple["sentiment"]:
            d = agg.setdefault(x.get("spk") or "?", {"POSITIVE": 0, "NEUTRAL": 0, "NEGATIVE": 0})
            d[x.get("sentiment") or "NEUTRAL"] = d.get(x.get("sentiment") or "NEUTRAL", 0) + 1
        it["sentiment"] = agg
        it["sentiment_neg"] = [x for x in simple["sentiment"] if x.get("sentiment") == "NEGATIVE"][:8]
    it["frames"] = frames.load_frames(item_id)
    it["markdown"] = Path(it["note_path"]).read_text(encoding="utf-8") if it.get("note_path") and Path(it["note_path"]).exists() else ""
    return it


class SpeakersIn(BaseModel):
    speakers: dict[str, str]


@app.post("/api/items/{item_id}/speakers")
def set_speakers(item_id: str, body: SpeakersIn):
    it = db.get_item(item_id) or {}
    sp = {**(it.get("speakers") or {}), **{k: v.strip() for k, v in body.speakers.items()}}
    sp = {k: v for k, v in sp.items() if v}
    new = db.upsert_item(item_id, speakers=sp)
    for k in body.speakers:
        new = recap.rename_in_recap(new, k, recap.speaker_name(k, it), recap.speaker_name(k, new))
    recap.finalize(item_id, regenerate_recap=False)
    return {"ok": True}


class UtteranceIn(BaseModel):
    text: str


@app.patch("/api/items/{item_id}/utterances/{idx}")
def edit_utterance(item_id: str, idx: int, body: UtteranceIn):
    """Fix one transcript line. `change` tells the UI the same wrong phrase appears elsewhere."""
    simple = recap.load_transcript(item_id)
    text = " ".join(body.text.split())
    if not db.get_item(item_id) or not simple or not 0 <= idx < len(simple["utterances"]):
        raise HTTPException(404)
    if not text:
        raise HTTPException(400, "Nội dung không được để trống")
    u = simple["utterances"][idx]
    old, u["text"] = u["text"], text
    recap.save_transcript(item_id, simple)
    recap.finalize(item_id, regenerate_recap=False)
    change, diff = None, recap.edit_diff(old, text)
    if diff:
        n = recap.count_term(simple, *diff)
        change = {"find": diff[0], "replace": diff[1], "others": n} if n else None
    return {"ok": True, "text": text, "change": change}


class ReplaceIn(BaseModel):
    find: str
    replace: str
    remember: bool = True


@app.post("/api/items/{item_id}/replace")
def replace_term(item_id: str, body: ReplaceIn):
    """Replace a misheard word everywhere in this item and remember the right spelling for later transcripts."""
    find, repl = " ".join(body.find.split()), " ".join(body.replace.split())
    if not db.get_item(item_id) or not recap.load_transcript(item_id):
        raise HTTPException(404)
    if not find or not repl:
        raise HTTPException(400, "Cần nhập cả từ sai và từ đúng")
    if recap.self_containing(find, repl):
        raise HTTPException(400, "Không thể thay tất cả vì từ đúng có chứa từ sai")
    n = recap.replace_term(item_id, find, repl)
    return {"ok": True, "replaced": n, "remembered": body.remember and settings.add_keyterm(repl)}


class IdentifyIn(BaseModel):
    participants: list[str] = []


@app.post("/api/items/{item_id}/identify")
def identify_speakers(item_id: str, body: IdentifyIn):
    """AI nhận diện lại tên người nói (có thể kèm danh sách người tham gia để sửa tên bị nghe sai)."""
    from . import speakers
    it = db.get_item(item_id)
    simple = recap.load_transcript(item_id)
    if not it or not simple:
        raise HTTPException(404)
    names = [n.strip() for n in body.participants if n.strip()][:30]
    it = speakers.run_identify(it, simple, names)
    recap.finalize(item_id, regenerate_recap=False)
    return {"ok": True, "suggest": (it.get("meta") or {}).get("speaker_suggest") or {}}


class ItemPatch(BaseModel):
    title: str | None = None
    collection: str | None = None
    recorded_at: str | None = None


@app.patch("/api/items/{item_id}")
def patch_item(item_id: str, body: ItemPatch):
    fields = {k: v for k, v in body.model_dump().items() if v is not None}
    db.upsert_item(item_id, **fields)
    if recap.load_transcript(item_id):
        recap.finalize(item_id, regenerate_recap=False)
    return {"ok": True}


@app.post("/api/items/{item_id}/recap")
def regen_recap(item_id: str):
    pipeline.executor().submit(lambda: recap.finalize(item_id, regenerate_recap=True))
    db.upsert_item(item_id, status="summarizing")
    return {"ok": True}


@app.post("/api/items/{item_id}/retry")
def retry(item_id: str, full: bool = False):
    pipeline.retry(item_id, full=full)
    return {"ok": True}


@app.post("/api/items/{item_id}/prioritize")
def prioritize(item_id: str):
    """Đẩy mục đang chờ lên làn ưu tiên để xử lý ngay."""
    try:
        return pipeline.prioritize(item_id)
    except KeyError:
        raise HTTPException(404) from None


def _delete_item(item_id: str) -> None:
    it = db.get_item(item_id)
    if not it:  # never build paths from an id the database does not know
        return
    if it.get("note_path"):
        p = Path(it["note_path"])
        p.unlink(missing_ok=True)
        shutil.rmtree(p.parent / "assets" / p.stem, ignore_errors=True)
    shutil.rmtree(frames.frames_dir(item_id), ignore_errors=True)
    frames.frames_path(item_id).unlink(missing_ok=True)
    db.delete_item(item_id)


@app.delete("/api/items/{item_id}")
def delete(item_id: str):
    _delete_item(item_id)
    return {"ok": True}


@app.post("/api/items/{item_id}/reveal")
def reveal(item_id: str):
    """Mở file ghi chú .md trong Finder."""
    import subprocess
    it = db.get_item(item_id)
    if not it or not it.get("note_path"):
        raise HTTPException(404)
    subprocess.run(["open", "-R", it["note_path"]])
    return {"ok": True}


def _dir_stats(p: Path, pattern: str = "*") -> dict:
    files = [f for f in p.rglob(pattern) if f.is_file()] if p.exists() else []
    return {"path": str(p), "files": len(files), "bytes": sum(f.stat().st_size for f in files)}


_STORAGE_KEYS = {
    "kb": lambda: config.KB_DIR,
    "db": lambda: config.DB_PATH,
    "transcripts": lambda: config.TRANSCRIPT_DIR,
    "frames": lambda: config.DATA_DIR / "frames",
    "audio": lambda: config.AUDIO_DIR,
    "root": lambda: config.APP_HOME,
}


class SettingsIn(BaseModel):
    record_screen: bool | None = None
    live_transcript: bool | None = None
    aai_speaker_id: bool | None = None
    entity_detection: bool | None = None
    redact_pii: bool | None = None
    pii_policies: list[str] | None = None
    sentiment_analysis: bool | None = None
    keyterms: list[str] | None = None
    check_updates: bool | None = None
    skipped_update: str | None = None


@app.get("/api/about")
def about():
    return {"version": config.VERSION, "copyright": config.COPYRIGHT, "license": config.LICENSE_NAME,
            "repo": config.REPO_URL, "license_url": f"{config.REPO_URL}/blob/master/LICENSE",
            "issues_url": f"{config.REPO_URL}/issues", "notices_url": f"{config.REPO_URL}/blob/master/THIRD_PARTY_NOTICES.md",
            "bug_url": f"{config.REPO_URL}/issues/new?template=bug_report.yml",
            "feature_url": f"{config.REPO_URL}/issues/new?template=feature_request.yml",
            "releases_url": f"{config.REPO_URL}/releases", "changelog_url": f"{config.REPO_URL}/blob/master/CHANGELOG.md",
            "check_updates": settings.load()["check_updates"], "can_check": bool(config.UPDATE_URL)}


@app.get("/api/update")
def update(force: bool = False):
    """force=1: the user pressed "check now", so skip the cache and ignore the auto-check switch."""
    from . import updates
    if not force and not settings.load()["check_updates"]:
        return {"current": config.VERSION, "latest": None, "available": False, "url": None, "notes": None,
                "published_at": None, "checked": False, "error": None, "skipped": False}
    out = updates.check(force=force)
    out["skipped"] = bool(out["latest"]) and out["latest"] == settings.load()["skipped_update"]
    out["release_url"] = f"{config.REPO_URL}/releases/tag/v{out['latest']}" if out["latest"] else None
    return out


@app.get("/api/settings")
def get_settings():
    from . import aai, settings
    try:
        models = {"smart": aai.smart_model(), "fast": aai.fast_model()}
    except Exception:
        models = {"smart": config.LLM_MODEL, "fast": config.LLM_FAST_MODEL}
    return {"settings": settings.load(), "pii_policies": settings.PII_POLICIES, "models": models,
            "speech_models": config.SPEECH_MODELS, "fallbacks": config.LLM_FALLBACKS, "api_key": _key_info()}


@app.post("/api/settings")
def set_settings(body: SettingsIn):
    from . import settings
    return {"settings": settings.save({k: v for k, v in body.model_dump().items() if v is not None})}


def _key_info() -> dict:
    k = config.ASSEMBLYAI_API_KEY
    return {"set": bool(k), "masked": ("•" * 8 + k[-4:]) if k else "", "env_file": str(config.ENV_FILE)}


class ApiKeyIn(BaseModel):
    key: str


@app.post("/api/settings/api-key")
def set_api_key(body: ApiKeyIn):
    """Lưu khóa API AssemblyAI vào tệp cấu hình và dùng ngay, không cần khởi động lại."""
    import os

    import requests

    from . import storage
    key = re.sub(r"\s+", "", body.key)
    if not re.fullmatch(r"[A-Za-z0-9_\-]{16,128}", key):
        raise HTTPException(400, "Khóa API không đúng định dạng")
    try:  # kiểm tra nhanh; mất mạng thì vẫn lưu
        r = requests.get(f"{config.AAI_BASE}/v2/transcript", params={"limit": 1}, headers={"Authorization": key}, timeout=10)
        if r.status_code in (401, 403):
            raise HTTPException(400, "AssemblyAI từ chối khóa này, hãy kiểm tra lại")
    except requests.RequestException:
        log.warning("Không kiểm tra được khóa API (mất mạng?), vẫn lưu")
    storage._set_env("ASSEMBLYAI_API_KEY", key)
    config.ASSEMBLYAI_API_KEY = os.environ["ASSEMBLYAI_API_KEY"] = key
    return {"api_key": _key_info()}


@app.get("/api/storage")
def storage():
    """Mọi thứ đang lưu ở đâu, bao nhiêu."""
    db_files = [config.DB_PATH, config.DB_PATH.with_name(config.DB_PATH.name + "-wal")]
    c = db.conn()
    return {
        "kb": {**_dir_stats(config.KB_DIR, "*.md"), "assets": _dir_stats(config.KB_DIR, "*.jpg")},
        "db": {"path": str(config.DB_PATH), "bytes": sum(f.stat().st_size for f in db_files if f.exists()),
               "items": c.execute("SELECT COUNT(*) FROM items").fetchone()[0],
               "chunks": c.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]},
        "transcripts": _dir_stats(config.TRANSCRIPT_DIR, "*.json"),
        "frames": _dir_stats(config.DATA_DIR / "frames", "*.jpg"),
        "audio": _dir_stats(config.AUDIO_DIR),
        "root": str(config.APP_HOME),
        "env": str(config.ENV_FILE),
        "models": {"stt": config.SPEECH_MODELS, "llm": config.LLM_MODEL or "tự chọn", "fast": config.LLM_FAST_MODEL or "tự chọn"},
    }


class OpenIn(BaseModel):
    key: str


@app.post("/api/open")
def open_path(body: OpenIn):
    """Mở thư mục lưu trữ trong Finder (chỉ các vị trí của app)."""
    import subprocess
    fn = _STORAGE_KEYS.get(body.key)
    if not fn:
        raise HTTPException(400, "Yêu cầu không hợp lệ")
    p = fn()
    subprocess.run(["open", "-R", str(p)] if p.is_file() else ["open", str(p)])
    return {"ok": True}


@app.get("/api/items/{item_id}/frames/{name}")
def frame_img(item_id: str, name: str):
    name = Path(name).name
    p = frames.frames_dir(item_id) / name  # ảnh mới trích, chưa ghi vào kho kiến thức
    if not p.exists():
        note = (db.get_item(item_id) or {}).get("note_path")
        p = Path(note).parent / "assets" / Path(note).stem / name if note else p
    if not p.exists():
        raise HTTPException(404)
    return FileResponse(p, media_type="image/jpeg")


# ---------------------------------------------------------------- Google Drive

@app.get("/api/gdrive/status")
def gdrive_status():
    from . import gdrive
    return {"credentials": gdrive.has_credentials(), "connected": gdrive.is_connected(),
            "account": gdrive.account() if gdrive.is_connected() else None,
            "credentials_path": str(config.GOOGLE_CREDENTIALS)}


@app.post("/api/gdrive/login")
def gdrive_login():
    from . import gdrive
    try:
        return {"account": gdrive.login()}
    except Exception as e:
        raise HTTPException(400, str(e)) from e


@app.post("/api/gdrive/logout")
def gdrive_logout():
    from . import gdrive
    gdrive.logout()
    return {"ok": True}


@app.get("/api/gdrive/preview")
def gdrive_preview(src: str = "gdrive:all"):
    from . import gdrive
    try:
        files = gdrive.list_media(src)
    except Exception as e:
        raise HTTPException(400, str(e)) from e
    done = {i["id"] for i in db.list_items() if i["status"] == "done"}
    total_ms = sum(int((f.get("videoMediaMetadata") or {}).get("durationMillis") or 0) for f in files)
    return {"count": len(files), "new": sum(1 for f in files if f"gd_{f['id']}" not in done),
            "size_gb": round(sum(int(f.get("size") or 0) for f in files) / 1e9, 1), "hours": round(total_ms / 3.6e6, 1),
            "folders": sorted({f.get("folder") or "" for f in files})[:50]}


@app.get("/api/items/{item_id}/audio")
def audio(item_id: str):
    it = db.get_item(item_id)
    if not it or not it.get("audio_path") or not Path(it["audio_path"]).exists():
        raise HTTPException(404)
    return FileResponse(it["audio_path"], media_type="audio/ogg")


@app.get("/api/items/{item_id}/markdown", response_class=PlainTextResponse)
def markdown(item_id: str):
    it = db.get_item(item_id)
    if not it or not it.get("note_path"):
        raise HTTPException(404)
    return Path(it["note_path"]).read_text(encoding="utf-8")


# ---------------------------------------------------------------- ingest

class IngestIn(BaseModel):
    sources: list[str]
    collection: str = ""
    speakers_expected: int | None = None


@app.post("/api/ingest")
def ingest(body: IngestIn):
    try:
        added = pipeline.add_sources(body.sources, collection=body.collection.strip(),
                                     speakers_expected=body.speakers_expected)
    except Exception as e:
        raise HTTPException(400, str(e)) from e
    return {"added": len(added)}


class ScanIn(BaseModel):
    source: str
    collection: str = ""


_scans: dict[str, list[dict]] = {}


@app.post("/api/scan")
def scan(body: ScanIn):
    """Dán 1 đường dẫn/link -> tìm hết video bên trong (chưa xử lý), trả về danh sách để xem trước."""
    import uuid
    srcs = [s for s in re.split(r"[\n]+", body.source) if s.strip()]
    entries, errors, needs_login = [], [], False
    for s in srcs:
        try:
            entries += pipeline.scan(s, collection=body.collection.strip())
        except Exception as e:
            from .gdrive_public import DrivePrivate
            from .media import YouTubePrivate
            needs_login = needs_login or isinstance(e, (DrivePrivate, YouTubePrivate))
            errors.append(str(e) if len(srcs) == 1 else f"{s.strip()}: {e}")
    seen, uniq = set(), []
    for e in entries:
        if e["item_id"] not in seen:
            seen.add(e["item_id"])
            uniq.append(e)
    status = {i["id"]: i["status"] for i in db.list_items()}
    for e in uniq:
        e["status"] = status.get(e["item_id"])
    sid = uuid.uuid4().hex[:10]
    _scans[sid] = uniq
    return {"scan_id": sid, "items": uniq, "errors": errors, "needs_login": needs_login,
            "collection": body.collection.strip() or (uniq[0]["collection"] if uniq else "")}


class BrowserIn(BaseModel):
    browser: str = "chrome"
    profile: str | None = None


@app.get("/api/google/status")
def google_status():
    from . import gdrive_public as g
    con = g.connected_browser()
    return {"browser": con["browser"] if con else None, "connection": con, "browsers": g.BROWSERS,
            "pending_drive": pipeline.active_drive_count()}


@app.get("/api/google/profiles")
def google_profiles(browser: str = "chrome"):
    """Hồ sơ trình duyệt (Chrome, Edge, Brave…) kèm email Google để chọn đúng tài khoản."""
    from . import gdrive_public as g
    if browser not in g.BROWSERS:
        raise HTTPException(400, "Trình duyệt không hợp lệ")
    return {"profiles": g.list_profiles(browser)}


@app.post("/api/google/connect")
def google_connect(body: BrowserIn):
    """Dùng tài khoản Google đang đăng nhập sẵn trong trình duyệt để đọc Drive riêng tư."""
    from . import gdrive_public as g
    try:
        n = g.connect_browser(body.browser, body.profile)
    except Exception as e:
        raise HTTPException(400, str(e)) from e
    # Kết nối lại -> tự tải lại các tệp Drive trước đó lỗi vì thiếu đăng nhập
    retried = pipeline.retry_errors(login_only=True)
    return {"connection": g.connected_browser(), "cookies": n, "retried": retried}


class DisconnectIn(BaseModel):
    now: bool = False


@app.post("/api/google/disconnect")
def google_disconnect(body: DisconnectIn | None = None):
    """Mặc định: nếu còn tệp Drive đang chờ tải, giữ phiên đến khi tải xong rồi mới ngắt."""
    from . import gdrive_public as g
    pending = pipeline.active_drive_count()
    done = g.request_disconnect(now=bool(body and body.now), pending=pending)
    return {"disconnected": done, "pending": 0 if done else pending}


@app.post("/api/google/disconnect/cancel")
def google_disconnect_cancel():
    from . import gdrive_public as g
    g.cancel_disconnect()
    return {"ok": True}


@app.post("/api/retry-errors")
def retry_errors(collection: str | None = None):
    """Thử lại mọi mục lỗi (có thể giới hạn trong một bộ sưu tập)."""
    return {"retried": pipeline.retry_errors(collection=collection)}


@app.delete("/api/errors")
def delete_errors(collection: str | None = None):
    """Xoá mọi mục đang ở trạng thái lỗi (có thể giới hạn trong một bộ sưu tập)."""
    errs = db.list_items(collection=collection, status="error")
    for it in errs:
        _delete_item(it["id"])
    return {"deleted": len(errs)}


class RunIn(BaseModel):
    scan_id: str
    item_ids: list[str]
    collection: str = ""
    force: bool = False


@app.post("/api/run")
def run(body: RunIn):
    entries = _scans.get(body.scan_id)
    if entries is None:
        raise HTTPException(400, "Phiên quét đã hết hạn, vui lòng nhấn Quét lại")
    want = set(body.item_ids)
    sel = [dict(e, collection=body.collection.strip() or e["collection"]) for e in entries if e["item_id"] in want]
    return {"added": len(pipeline.enqueue_entries(sel, force=body.force))}


@app.post("/api/pick-folder")
def pick_folder():
    """Mở hộp thoại chọn thư mục của macOS (Finder)."""
    import subprocess
    p = subprocess.run(["osascript", "-e", 'POSIX path of (choose folder with prompt "Chọn thư mục chứa video hoặc âm thanh")'],
                       capture_output=True, text=True)
    if p.returncode != 0:
        return {"path": ""}
    return {"path": p.stdout.strip()}


def _upload_name(filename: str | None) -> str:
    name = re.sub(r"[/\\\x00]", "_", filename or "").strip()
    return "file" if name in ("", ".", "..") else name


@app.post("/api/upload")
async def upload(files: list[UploadFile] = File(...), collection: str = Form(""), merge: bool = Form(False),
                 title: str = Form("")):
    updir = config.MEDIA_DIR / "uploads"
    updir.mkdir(parents=True, exist_ok=True)
    paths, merged = [], []
    av = [f for f in files if Path(f.filename or "").suffix.lower() in config.MEDIA_EXTS]
    if merge and len(av) > 1:  # parts of one session, in the order sent -> one note
        group = updir / f"gop_{time.time_ns()}"
        group.mkdir()
        parts = []
        for i, f in enumerate(av, 1):
            parts.append(group / f"{i:02d}_{_upload_name(f.filename)}")
            with open(parts[-1], "wb") as out:
                shutil.copyfileobj(f.file, out)
        merged = pipeline.add_merged(parts, title=title.strip() or Path(av[0].filename or "").stem, collection=collection.strip())
        files = [f for f in files if f not in av]
    n_img = sum(Path(f.filename or "").suffix.lower() in config.IMAGE_EXTS for f in files)
    album = updir / f"anh_{time.time_ns()}" if n_img > 1 else None  # thả nhiều ảnh -> gộp thành một ghi chú
    if album:
        album.mkdir()
    for f in files:
        name = _upload_name(f.filename)
        in_album = album and Path(name).suffix.lower() in config.IMAGE_EXTS
        dest = (album if in_album else updir) / name
        with open(dest, "wb") as out:
            shutil.copyfileobj(f.file, out)
        if not in_album:
            paths.append(str(dest))
    added = merged + pipeline.add_sources(paths, collection=collection.strip())
    if album:
        added += pipeline.add_images(album, collection.strip())
    return {"added": len(added)}


# ---------------------------------------------------------------- KB

@app.get("/api/search")
def search(q: str, collection: str | None = None, item_id: str | None = None):
    return kb.search(q, collection=collection or None, item_id=item_id or None, limit=30)


class AskIn(BaseModel):
    question: str
    collection: str | None = None
    item_id: str | None = None
    history: list[dict] = []


@app.post("/api/ask")
def ask(body: AskIn):
    try:
        return kb.ask(body.question, collection=body.collection or None, item_id=body.item_id or None,
                      history=body.history)
    except Exception as e:
        raise HTTPException(500, str(e)) from e


@app.get("/api/export", response_class=PlainTextResponse)
def export(collection: str | None = None):
    return kb.export_context(collection or None)


# ---------------------------------------------------------------- recorder

class RecIn(BaseModel):
    title: str = ""
    collection: str = ""
    mic: bool = True
    mode: str = "online"
    speakers: int | None = None
    screen: bool | None = None  # đúng trạng thái công tắc đang hiện, không phụ thuộc việc lưu cài đặt


@app.post("/api/record/start")
def rec_start(body: RecIn):
    try:
        return RECORDER.start(body.title, body.collection, mic=body.mic, mode=body.mode, speakers=body.speakers,
                              screen=body.screen)
    except Exception as e:
        raise HTTPException(500, str(e)) from e


@app.post("/api/record/stop")
def rec_stop():
    try:
        it = RECORDER.stop()
    except Exception as e:
        raise HTTPException(500, str(e)) from e
    return {"item": _brief(it) if it and "id" in it else it}


@app.get("/api/record/live")
def record_live(since: int = 0, rev: int = -1):
    """Bản chép lời trực tiếp: các lượt nói đã chốt từ vị trí `since` + câu đang nói dở của từng kênh."""
    from .live import LIVE
    from .speakers import my_name
    en = settings.load().get("ui_lang") == "en"
    snap = LIVE.snapshot(since, rev)
    snap["labels"] = {
        "mic": my_name() if RECORDER.mode != "inperson" else ("Meeting room" if en else "Phòng họp"),
        "system": "Others" if en else "Người khác",
    }
    return snap


@app.get("/api/record/levels")
def record_levels():
    """Gọn nhẹ, dùng để vẽ thanh âm lượng nhiều lần mỗi giây."""
    st = RECORDER.status()
    return {"active": st["active"], "levels": st["levels"], "elapsed": st["elapsed"]}


@app.get("/api/record/status")
def rec_status():
    return RECORDER.status()
