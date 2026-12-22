"""Dòng lệnh: python -m notetaker <lệnh> ..."""
from __future__ import annotations

import argparse
import logging
import sys
import time
from pathlib import Path

from . import config


def _wait_all(ids: set[str] | None = None) -> None:
    from . import db, pipeline
    last = ""
    while True:
        items = [i for i in db.list_items() if ids is None or i["id"] in ids]
        active = [i for i in items if i["status"] in pipeline.ACTIVE]
        done = sum(1 for i in items if i["status"] == "done")
        err = [i for i in items if i["status"] == "error"]
        line = f"Xong {done}/{len(items)} | đang xử lý {len(active)} | lỗi {len(err)}"
        if line != last:
            print(line, flush=True)
            last = line
        if not active:
            for e in err:
                print(f"  ✗ {e['title']}: {e['error']}")
            return
        time.sleep(3)


def _watch_parent() -> None:
    """Bản ứng dụng: cửa sổ ứng dụng (tiến trình cha) bị tắt bất thường -> máy chủ tự dừng, không chạy mồ côi."""
    import os
    import signal
    import threading
    ppid = int(os.environ.get("NOTETAKER_PARENT_PID") or 0)
    if not ppid:
        return

    def run():
        while os.getppid() == ppid:
            time.sleep(2)
        os.kill(os.getpid(), signal.SIGTERM)

    threading.Thread(target=run, daemon=True).start()


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(prog="notetaker", description="Meeting Notetaker: ghi chú cuộc họp và kho kiến thức bằng AssemblyAI")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("ingest", help="Chép lời tệp, thư mục, Google Drive hoặc YouTube (video, danh sách phát, kênh, phát trực tiếp) thành ghi chú")
    p.add_argument("sources", nargs="+")
    p.add_argument("-c", "--collection", default="", help="Tên bộ sưu tập (ví dụ: tên diễn giả, dự án)")
    p.add_argument("-s", "--speakers", type=int, default=None, help="Số người nói dự kiến")
    p.add_argument("--force", action="store_true", help="Xử lý lại cả những mục đã xong")

    p = sub.add_parser("record", help="Ghi âm cuộc họp trên Mac (Ctrl+C để dừng)")
    p.add_argument("-t", "--title", default="")
    p.add_argument("-c", "--collection", default="Cuộc họp")
    p.add_argument("--no-mic", action="store_true")

    p = sub.add_parser("ask", help="Hỏi đáp trên kho kiến thức")
    p.add_argument("question")
    p.add_argument("-c", "--collection", default=None)

    p = sub.add_parser("search", help="Tìm kiếm toàn văn")
    p.add_argument("query")
    p.add_argument("-c", "--collection", default=None)

    sub.add_parser("list", help="Danh sách bản ghi")
    sub.add_parser("drive-login", help="Kết nối Google Drive (mở trình duyệt để đăng nhập)")
    sub.add_parser("drive-logout", help="Ngắt kết nối Google Drive")
    p = sub.add_parser("drive-list", help="Xem trước video và âm thanh trên Drive (không xử lý)")
    p.add_argument("source", nargs="?", default="gdrive:all")
    sub.add_parser("models", help="Liệt kê các mô hình trên AssemblyAI LLM Gateway")
    sub.add_parser("resume", help="Tiếp tục các mục đang xử lý dở")
    p = sub.add_parser("move-storage", help="Chuyển kho kiến thức và âm thanh sang thư mục khác (ví dụ Google Drive)")
    p.add_argument("dest", help="Thư mục đích, ví dụ ~/Library/CloudStorage/GoogleDrive-<email>/My Drive/Notetaker")
    sub.add_parser("dedupe-frames", help="Xóa ảnh trùng trong data/frames (bản trong kho kiến thức được giữ lại)")
    p = sub.add_parser("serve", help="Chạy giao diện web")
    p.add_argument("--port", type=int, default=config.PORT)
    p.add_argument("--host", default=config.HOST)

    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", datefmt="%H:%M:%S")
    logging.getLogger("httpx").setLevel(logging.WARNING)

    if a.cmd == "serve":
        import uvicorn
        _watch_parent()
        print(f"Mở trình duyệt: http://{a.host}:{a.port}")
        uvicorn.run("notetaker.web:app", host=a.host, port=a.port, log_level="warning")
        return

    if a.cmd == "ingest":
        from . import pipeline
        items = pipeline.add_sources(a.sources, collection=a.collection, speakers_expected=a.speakers, force=a.force)
        print(f"Đã đưa {len(items)} mục vào hàng đợi ({config.WORKERS} luồng song song)")
        if items:
            _wait_all({i["id"] for i in items})
        print(f"Ghi chú markdown nằm trong: {config.KB_DIR}")
    elif a.cmd == "resume":
        from . import pipeline
        n = pipeline.resume_pending()
        print(f"Tiếp tục {n} job")
        _wait_all()
    elif a.cmd == "record":
        from .recorder import RECORDER
        st = RECORDER.start(a.title, a.collection, mic=not a.no_mic)
        print(f"● Đang ghi: {st['title']} — nhấn Ctrl+C để dừng")
        try:
            while RECORDER.active:
                time.sleep(1)
                print(f"\r  {time.strftime('%H:%M:%S', time.gmtime(RECORDER.status()['elapsed']))}", end="", flush=True)
        except KeyboardInterrupt:
            pass
        print("\nĐang dừng & xử lý...")
        it = RECORDER.stop()
        if it:
            _wait_all({it["id"]})
            from . import db
            print("Ghi chú:", db.get_item(it["id"]).get("note_path"))
    elif a.cmd == "ask":
        from . import kb
        r = kb.ask(a.question, collection=a.collection)
        print(r["answer"], "\n\nNguồn:")
        for s in r["sources"]:
            print(f"  [{s['n']}] {s['title']} @ {s['ts']} {s['url'] or ''}")
    elif a.cmd == "search":
        from . import kb
        for r in kb.search(a.query, collection=a.collection):
            print(f"— {r['title']} @ {r['ts']} {r['url'] or ''}\n  {r['text'][:300]}\n")
    elif a.cmd == "list":
        from . import db
        for i in db.list_items():
            print(f"{i['status']:<12} {i.get('recorded_at') or '':<10} [{i['collection']}] {i['title']}"
                  + (f"  ✗ {i['error'][:100]}" if i.get("error") else ""))
    elif a.cmd == "drive-login":
        from . import gdrive
        print("Đã kết nối:", gdrive.login())
    elif a.cmd == "drive-logout":
        from . import gdrive
        gdrive.logout()
        print("Đã ngắt kết nối Google Drive")
    elif a.cmd == "drive-list":
        from . import gdrive
        files = gdrive.list_media(a.source)
        total = 0
        for f in files:
            ms = int((f.get("videoMediaMetadata") or {}).get("durationMillis") or 0)
            total += ms
            print(f"{(f.get('createdTime') or '')[:10]}  {int(f.get('size') or 0) / 1e6:8.0f}MB  {ms / 60000:6.0f}p  "
                  f"[{f.get('folder') or ''}] {f['name']}")
        gb = sum(int(f.get('size') or 0) for f in files) / 1e9
        print(f"\nTổng: {len(files)} file, {gb:.1f} GB, ~{total / 3.6e6:.1f} giờ")
    elif a.cmd == "move-storage":
        from . import storage
        r = storage.move_storage(Path(a.dest))
        print(f"✓ Đã chuyển {r['moved']} tệp\n  Kho kiến thức: {r['kb']}\n  Âm thanh:      {r['audio']}")
        print("Đã cập nhật KB_DIR và AUDIO_DIR trong .env. Hãy khởi động lại ứng dụng.")
    elif a.cmd == "dedupe-frames":
        from . import storage
        print(f"✓ Đã giải phóng {storage.dedupe_frames() / 1e6:.1f} MB")
    elif a.cmd == "models":
        from . import aai
        for m in aai.list_models():
            print(m)
        print(f"\nTự chọn: recap={aai.smart_model()} | nhanh={aai.fast_model()}")


if __name__ == "__main__":
    main(sys.argv[1:])
