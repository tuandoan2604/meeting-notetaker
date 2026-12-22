"""Chuyển kho kiến thức (kb) và âm thanh phát lại sang thư mục khác, ví dụ thư mục Google Drive trên máy.

Dùng với Google Drive cho máy tính ở chế độ "Truyền trực tuyến tệp" (Stream files): tệp nằm trên đám mây,
máy chỉ giữ bộ nhớ đệm nhỏ, nên không tốn dung lượng ổ đĩa.
"""
from __future__ import annotations

import logging
import re
import shutil
from pathlib import Path

from . import config, db

log = logging.getLogger(__name__)


def _set_env(key: str, value: str) -> None:
    """Ghi/cập nhật một biến trong tệp .env (giữ nguyên các dòng khác)."""
    env = config.ENV_FILE
    lines = env.read_text(encoding="utf-8").splitlines() if env.exists() else []
    pat = re.compile(rf"^\s*{re.escape(key)}\s*=")
    out, done = [], False
    for ln in lines:
        if pat.match(ln):
            if not done:
                out.append(f"{key}={value}")
                done = True
            continue
        out.append(ln)
    if not done:
        out.append(f"{key}={value}")
    env.parent.mkdir(parents=True, exist_ok=True)
    env.write_text("\n".join(out) + "\n", encoding="utf-8")
    env.chmod(0o600)  # có khóa API: chỉ tài khoản hiện tại đọc được


def _merge_move(src: Path, dst: Path) -> int:
    """Chuyển toàn bộ nội dung src vào dst (gộp nếu dst đã có). -> số tệp đã chuyển."""
    n = 0
    dst.mkdir(parents=True, exist_ok=True)
    for p in sorted(src.rglob("*")):
        if p.is_dir() or p.name == ".DS_Store":
            continue
        t = dst / p.relative_to(src)
        t.parent.mkdir(parents=True, exist_ok=True)
        if t.exists():
            p.unlink()
        else:
            shutil.move(str(p), str(t))
            n += 1
    shutil.rmtree(src, ignore_errors=True)
    return n


def move_storage(dest: Path) -> dict:
    """Chuyển kb/ và âm thanh sang dest/kb và dest/audio, cập nhật đường dẫn trong cơ sở dữ liệu và .env."""
    dest = dest.expanduser().resolve()
    kb_new, audio_new = dest / "kb", dest / "audio"
    kb_old, audio_old = config.KB_DIR.resolve(), config.AUDIO_DIR.resolve()
    if kb_new == kb_old and audio_new == audio_old:
        return {"kb": str(kb_new), "audio": str(audio_new), "moved": 0}
    moved = 0
    if kb_old.exists() and kb_old != kb_new:
        moved += _merge_move(kb_old, kb_new)
    if audio_old.exists() and audio_old != audio_new:
        moved += _merge_move(audio_old, audio_new)
    for it in db.list_items():
        upd = {}
        for key, old, new in (("note_path", kb_old, kb_new), ("audio_path", audio_old, audio_new)):
            v = Path(it[key]).resolve() if it.get(key) else None
            if v and v.is_relative_to(old):
                upd[key] = str(new / v.relative_to(old))
        if upd:
            db.upsert_item(it["id"], **upd)
    _set_env("KB_DIR", str(kb_new))
    _set_env("AUDIO_DIR", str(audio_new))
    config.KB_DIR, config.AUDIO_DIR = kb_new, audio_new
    return {"kb": str(kb_new), "audio": str(audio_new), "moved": moved}


def dedupe_frames() -> int:
    """Xóa ảnh trùng trong data/frames khi bản trong kho kiến thức đã có. -> số byte giải phóng."""
    from . import frames as fr
    freed = 0
    for it in db.list_items():
        note = it.get("note_path")
        src = fr.frames_dir(it["id"])
        if not note or not src.exists():
            continue
        adir = Path(note).parent / "assets" / Path(note).stem
        for p in src.glob("*.jpg"):
            if (adir / p.name).exists():
                freed += p.stat().st_size
                p.unlink()
        if not any(src.iterdir()):
            src.rmdir()
    return freed
