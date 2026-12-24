"""Hàng đợi xử lý: tải/chuẩn bị audio -> AssemblyAI -> recap -> KB."""
from __future__ import annotations

import datetime as dt
import hashlib
import logging
import shutil
import threading
from concurrent.futures import Future, ThreadPoolExecutor
from pathlib import Path

from . import aai, config, db, frames, media, recap

log = logging.getLogger(__name__)

ACTIVE = {"queued", "downloading", "extracting_images", "preparing", "uploading", "transcribing", "summarizing"}

_executor: ThreadPoolExecutor | None = None
_fast: ThreadPoolExecutor | None = None
_running: set[str] = set()
_active: set[str] = set()
_futures: dict[str, Future] = {}
_rlock = threading.Lock()
_progress: dict[str, dict] = {}


def set_progress(item_id: str, pct: int | None = None, detail: str = "") -> None:
    _progress[item_id] = {"pct": pct, "detail": detail}


def clear_progress(item_id: str) -> None:
    _progress.pop(item_id, None)


def get_progress(item_id: str) -> dict | None:
    return _progress.get(item_id)
# Cuộc họp vừa ghi và tệp tải lên đi làn riêng: không phải xếp hàng sau các video Drive/YouTube dài
FAST_TYPES = {"recording", "upload"}


_prio: ThreadPoolExecutor | None = None


def prio_executor() -> ThreadPoolExecutor:
    """Làn "Chạy ngay" riêng: không chiếm chỗ của cuộc họp vừa ghi (làn fast) hay hàng đợi thường."""
    global _prio
    if _prio is None:
        _prio = ThreadPoolExecutor(max_workers=2, thread_name_prefix="prio")
    return _prio


def executor(fast: bool = False) -> ThreadPoolExecutor:
    global _executor, _fast
    if fast:
        if _fast is None:
            _fast = ThreadPoolExecutor(max_workers=2, thread_name_prefix="fast")
        return _fast
    if _executor is None:
        _executor = ThreadPoolExecutor(max_workers=config.WORKERS, thread_name_prefix="job")
    return _executor


# ---------------------------------------------------------------- enqueue

def scan(src: str, collection: str = "", speakers_expected: int | None = None) -> list[dict]:
    """Tìm tất cả video/audio trong 1 nguồn (thư mục máy, link Drive, YouTube...) — CHƯA xử lý.
    Trả về danh sách mục: {item_id, title, source_type, source, collection, recorded_at, meta, size, duration, folder}"""
    src = src.strip().strip('"').strip("'")
    if not src:
        return []
    from . import gdrive, gdrive_public
    out: list[dict] = []
    sp = {"speakers_expected": speakers_expected}
    if gdrive.is_drive_source(src):
        if gdrive.is_connected():  # đã kết nối tài khoản Google -> đọc được cả thư mục riêng tư
            for f in gdrive.list_media(src):
                out.append(dict(item_id=f"gd_{f['id']}", title=Path(f["name"]).stem, source_type="gdrive",
                                source=f.get("webViewLink") or gdrive_public.file_link(f["id"]),
                                collection=collection or (f.get("folder") or "").split("/")[0] or "Google Drive",
                                recorded_at=(f.get("createdTime") or "")[:10] or None,
                                size=int(f.get("size") or 0), folder=f.get("folder") or "",
                                duration=int((f.get("videoMediaMetadata") or {}).get("durationMillis") or 0) / 1000,
                                meta={"drive_id": f["id"], "name": f["name"], "folder": f.get("folder"), **sp}))
        else:  # link công khai, không cần đăng nhập
            for f in gdrive_public.list_folder(src):
                out.append(dict(item_id=f"gd_{f['id']}", title=Path(f["name"]).stem, source_type="gdrive",
                                source=gdrive_public.file_link(f["id"], f["path"]),
                                collection=collection or f["folder"].split("/")[0] or "Google Drive",
                                recorded_at=None, size=0, duration=0, folder=f["folder"],
                                meta={"drive_id": f["id"], "name": f["name"], "folder": f["folder"], "public": True, **sp}))
        return out
    if media.is_url(src):
        if media.is_youtube(src):
            for v in media.expand_youtube(src):
                out.append(dict(item_id=f"yt_{v['id']}", title=v["title"], source_type="youtube", source=v["url"],
                                collection=collection or (v.get("channel") or "YouTube"), recorded_at=None,
                                size=0, duration=v.get("duration") or 0, folder=v.get("channel") or "",
                                meta={"video_id": v["id"], "channel": v.get("channel"), **sp}))
        else:  # URL audio/video trực tiếp – để AssemblyAI tự tải
            out.append(dict(item_id="u_" + hashlib.sha1(src.encode()).hexdigest()[:16], title=src.rsplit("/", 1)[-1],
                            source_type="url", source=src, collection=collection, recorded_at=None,
                            size=0, duration=0, folder="", meta=sp))
        return out
    p = Path(src).expanduser()
    if not p.exists():
        raise ValueError(f"Không tìm thấy đường dẫn: {src}")
    files = media.find_media(p) if p.is_dir() else [p]  # thư mục: chỉ lấy video, âm thanh, PDF (ảnh lẻ thì kéo thả)
    from concurrent.futures import Future, ThreadPoolExecutor as _TPE
    with _TPE(8) as ex:  # đọc thời lượng song song
        durs = list(ex.map(media.probe_duration, files))
    for f, dur in zip(files, durs, strict=True):
        rel = f.relative_to(p) if p.is_dir() else Path(f.name)
        st = f.stat()
        is_doc = f.suffix.lower() in config.DOC_EXTS
        out.append(dict(item_id=media.file_id(f), title=f.stem, source_type="document" if is_doc else "file", source=str(f.resolve()),
                        collection=collection or (p.name if p.is_dir() else ""),
                        recorded_at=dt.datetime.fromtimestamp(st.st_mtime).strftime("%Y-%m-%d"),
                        size=st.st_size, duration=0 if is_doc else dur or 0, folder=str(rel.parent) if str(rel.parent) != "." else "",
                        meta=sp))
    return out


def enqueue_entries(entries: list[dict], force: bool = False) -> list[dict]:
    added = []
    for e in entries:
        fields = {k: e[k] for k in ("title", "source_type", "source", "collection", "recorded_at", "meta") if k in e}
        if e.get("duration"):
            fields["duration"] = e["duration"]
        added += _enqueue(e["item_id"], force=force, **fields)
    return added


def add_sources(sources: list[str], collection: str = "", speakers_expected: int | None = None,
                force: bool = False) -> list[dict]:
    """Nhận đường dẫn file / thư mục / link Drive / URL YouTube. Trả về các item đã đưa vào hàng đợi."""
    added: list[dict] = []
    for src in sources:
        entries = scan(src, collection, speakers_expected)
        if not entries:
            log.warning("Không tìm thấy video/audio trong: %s", src)
        added += enqueue_entries(entries, force=force)
    return added


def add_images(folder: Path, collection: str = "") -> list[dict]:
    """Nhiều ảnh thả cùng lúc (đã lưu chung một thư mục) -> một ghi chú, mỗi ảnh một trang."""
    files = sorted(folder.iterdir())
    item_id = "f_" + hashlib.sha1("".join(map(media.file_id, files)).encode()).hexdigest()[:16]
    return _enqueue(item_id, title=f"{len(files)} ảnh {dt.datetime.now():%d/%m/%Y %H:%M}", source_type="document",
                    source=str(folder), collection=collection, recorded_at=dt.date.today().isoformat(), meta={})


def add_merged(files: list[Path], title: str = "", collection: str = "", speakers_expected: int | None = None) -> list[dict]:
    """Several audio/video files of one session, in order -> one note with one transcript."""
    item_id = "f_" + hashlib.sha1("".join(map(media.file_id, files)).encode()).hexdigest()[:16]
    return _enqueue(item_id, title=title or files[0].stem, source_type="file", source=str(files[0].parent),
                    collection=collection, recorded_at=dt.date.today().isoformat(),
                    meta={"parts": [str(f) for f in files], "speakers_expected": speakers_expected})


def _enqueue(item_id: str, force: bool = False, **fields) -> list[dict]:
    existing = db.get_item(item_id)
    if existing and not force and existing["status"] in ("done", *ACTIVE):
        if existing["status"] == "done" or item_id in _running:
            return []
    if existing and not force:
        fields = {k: v for k, v in fields.items() if k in ("collection",) and v}
    item = db.upsert_item(item_id, status="queued", error=None, **fields)
    submit(item_id)
    return [item]


def submit(item_id: str, priority: bool = False) -> None:
    with _rlock:
        if item_id in _running:
            return
        _running.add(item_id)
    ex = prio_executor() if priority else executor(fast=_is_fast(db.get_item(item_id) or {}))
    fut = ex.submit(_run_safe, item_id)
    with _rlock:
        _futures[item_id] = fut


def prioritize(item_id: str) -> dict:
    """Đẩy một mục đang chờ sang làn ưu tiên để xử lý ngay (không phải chờ hàng đợi dài)."""
    it = db.get_item(item_id)
    if not it:
        raise KeyError(item_id)
    if it["status"] == "done":
        return {"ok": True, "already_done": True}
    with _rlock:
        if item_id in _active:
            return {"ok": True, "already_running": True}
        fut = _futures.pop(item_id, None)
        if fut is not None:
            fut.cancel()
        _running.discard(item_id)
    db.upsert_item(item_id, status="queued", error=None)
    submit(item_id, priority=True)
    return {"ok": True, "prioritized": True}


def _is_fast(it: dict) -> bool:
    uploads = str(config.MEDIA_DIR / "uploads")
    return it.get("source_type") in FAST_TYPES or str(it.get("source") or "").startswith(uploads)


def resume_pending() -> int:
    """Khởi động lại các job đang dở (sau khi tắt app)."""
    n = 0
    for it in db.list_items():
        if it["status"] in ACTIVE:
            submit(it["id"])
            n += 1
    return n


def _run_safe(item_id: str) -> None:
    with _rlock:
        if item_id in _active:
            return
        it = db.get_item(item_id)
        if not it or it["status"] == "done":
            _running.discard(item_id)
            _futures.pop(item_id, None)
            return
        _active.add(item_id)
    try:
        process(item_id)
    except Exception as e:
        log.exception("Job %s lỗi", item_id)
        db.upsert_item(item_id, status="error", error=str(e)[:2000])
    finally:
        with _rlock:
            _active.discard(item_id)
            _running.discard(item_id)
            _futures.pop(item_id, None)
        from . import gdrive_public
        gdrive_public.finish_pending_disconnect(active_drive_count())


def active_drive_count() -> int:
    """Số tệp Google Drive đang chờ hoặc đang xử lý (cần phiên đăng nhập Google để tải)."""
    return sum(1 for i in db.list_items() if i["source_type"] == "gdrive" and i["status"] in ACTIVE
               and not _downloaded(i))


def _downloaded(item: dict) -> bool:
    """Đã tải xong và tách âm thanh thì không cần Google nữa."""
    return bool(item.get("audio_path")) and Path(item["audio_path"]).exists()


def retry_errors(collection: str | None = None, login_only: bool = False) -> int:
    from . import gdrive_public
    n = 0
    for i in db.list_items(collection=collection, status="error"):
        if login_only and not gdrive_public.is_login_error(i.get("error")):
            continue
        retry(i["id"])
        n += 1
    return n


# ---------------------------------------------------------------- process

def process(item_id: str) -> dict:
    try:
        item = db.get_item(item_id)
        meta = item.get("meta") or {}
        if item["source_type"] == "document":
            _read_document(item)
            return recap.finalize(item_id, regenerate_recap=True)

        # Đã có transcript_id (job dở dang) -> chỉ cần chờ kết quả
        tid = item.get("transcript_id")
        if not tid or not recap.load_transcript(item_id):
            if not tid:
                audio_url = _get_audio_url(item)
                db.upsert_item(item_id, status="transcribing")
                set_progress(item_id, None, "")
                tid = aai.submit(audio_url, speakers_expected=meta.get("speakers_expected"))
                db.upsert_item(item_id, transcript_id=tid)
            db.upsert_item(item_id, status="transcribing")
            set_progress(item_id, None, "")
            t = aai.wait_transcript(tid)
            simple = recap.simplify(t)
            recap.save_transcript(item_id, simple)
            db.upsert_item(item_id, language=simple.get("language_code"),
                           duration=item.get("duration") or simple.get("audio_duration") or 0)
        set_progress(item_id, None, "")
        return recap.finalize(item_id, regenerate_recap=True)
    finally:
        clear_progress(item_id)


def _read_document(item: dict) -> None:
    item_id, src = item["id"], Path(item["source"])
    if not frames.frames_path(item_id).exists():
        if not src.exists():
            raise RuntimeError(f"Không tìm thấy tệp: {src}")
        db.upsert_item(item_id, status="extracting_images")
        frames.from_document(item_id, src, on_progress=lambda pct, detail: set_progress(item_id, pct, detail))
    recap.save_transcript(item_id, {"utterances": []})


def _get_audio_url(item: dict) -> str:
    from . import settings
    item_id, st = item["id"], item["source_type"]
    meta_ei = (item.get("meta") or {}).get("extract_images")
    extract_imgs = settings.load()["extract_images"] if meta_ei is None else bool(meta_ei)
    if st == "url":
        return item["source"]
    if st == "youtube":
        db.upsert_item(item_id, status="downloading")
        set_progress(item_id, 0, "")
        vid = (item.get("meta") or {}).get("video_id") or item_id[3:]
        path, ymeta = media.download_youtube(
            item["source"], vid, with_video=extract_imgs,
            on_progress=lambda pct, detail: set_progress(item_id, pct, detail),
        )
        date = ymeta.get("upload_date") or ""
        if len(date) == 8:
            date = f"{date[:4]}-{date[4:6]}-{date[6:]}"
        meta = {**(item.get("meta") or {}), **ymeta}
        db.upsert_item(item_id, title=ymeta.get("title") or item["title"], recorded_at=date or None,
                       duration=ymeta.get("duration") or 0, meta=meta)
        src = path
    elif st == "gdrive":
        db.upsert_item(item_id, status="downloading")
        set_progress(item_id, None, "")  # gdown không báo tiến độ -> thanh chạy vô hạn, yt-dlp sẽ cập nhật %
        m = item["meta"]
        if m.get("public"):
            from . import gdrive_public
            src, gmeta = gdrive_public.download_with_meta(
                m["drive_id"], m.get("name") or item_id, with_video=extract_imgs,
                on_progress=lambda pct, detail: set_progress(item_id, pct, detail),
            )
            upd = {}
            if gmeta.get("title") and item.get("title") in ("", m["drive_id"], item_id):
                upd["title"] = gmeta["title"]
            if gmeta.get("duration") and not item.get("duration"):
                upd["duration"] = gmeta["duration"]
            if upd:
                db.upsert_item(item_id, **upd)
        else:
            from . import gdrive
            src = gdrive.download(m["drive_id"], m.get("name") or item_id)
    else:
        src = Path(item["source"])
        if not src.exists():
            raise RuntimeError(f"Không tìm thấy tệp: {src}")
    parts = [Path(p) for p in (item.get("meta") or {}).get("parts") or []]
    for p in parts:
        if not p.exists():
            raise RuntimeError(f"Không tìm thấy tệp: {p}")
    video = src if extract_imgs and not parts else None  # merged parts: audio only
    if st == "recording":  # cuộc họp có bật quay màn hình (mốc thời gian lệch âm thanh < 1 giây)
        video = Path((item.get("meta") or {}).get("rec_dir") or "") / "screen.mp4"
        video = video if video.exists() else None
    if video and not frames.frames_path(item_id).exists():
        db.upsert_item(item_id, status="extracting_images")
        set_progress(item_id, 5, "")
        try:
            frames.extract(item_id, video, on_progress=lambda pct, detail: set_progress(item_id, pct, detail))
            if st == "recording" and not config.KEEP_SOURCE_VIDEO:
                video.unlink()
        except Exception as e:  # ảnh lỗi không chặn việc chép lời
            log.warning("Tách ảnh lỗi %s: %s", item_id, e)
    db.upsert_item(item_id, status="preparing")
    set_progress(item_id, None, "")
    dest = config.AUDIO_DIR / f"{item_id}.ogg"
    audio = media.concat_audio(parts, dest) if parts else media.prepare_audio(src, dest)
    dur = media.probe_duration(audio)
    db.upsert_item(item_id, audio_path=str(audio), **({"duration": dur} if dur else {}))
    if st in ("youtube", "gdrive") and not config.KEEP_SOURCE_VIDEO:  # đã có audio + ảnh -> xoá video tải về
        try:
            src.unlink()
        except OSError:
            pass
    db.upsert_item(item_id, status="uploading")
    set_progress(item_id, None, "")
    return aai.upload(audio)


def add_recording(audio_file: Path, title: str, collection: str = "", speakers_expected: int | None = None) -> dict:
    item_id = "r_" + dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    dest = config.MEDIA_DIR / "recordings" / f"{item_id}{audio_file.suffix}"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(audio_file, dest)
    items = _enqueue(item_id, title=title, source_type="recording", source=str(dest), collection=collection,
                     recorded_at=dt.date.today().isoformat(),
                     meta={"speakers_expected": speakers_expected, "rec_dir": str(audio_file.parent)})
    return items[0]


def retry(item_id: str, full: bool = False) -> None:
    if full:
        db.upsert_item(item_id, transcript_id=None)
        p = config.TRANSCRIPT_DIR / f"{item_id}.json"
        p.unlink(missing_ok=True)
    db.upsert_item(item_id, status="queued", error=None)
    submit(item_id)
