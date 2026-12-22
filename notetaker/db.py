"""SQLite: danh sách bản ghi + chỉ mục tìm kiếm toàn văn (FTS5)."""
from __future__ import annotations

import json
import sqlite3
import threading
import time
from contextlib import contextmanager

from . import config

_lock = threading.RLock()
_local = threading.local()

SCHEMA = """
CREATE TABLE IF NOT EXISTS items (
    id TEXT PRIMARY KEY,
    title TEXT,
    source_type TEXT,          -- file | youtube | recording | upload
    source TEXT,               -- đường dẫn file hoặc URL
    collection TEXT DEFAULT '',
    created_at REAL,
    recorded_at TEXT,          -- ngày diễn ra (YYYY-MM-DD)
    duration REAL DEFAULT 0,
    status TEXT,               -- queued|downloading|preparing|uploading|transcribing|summarizing|done|error
    error TEXT,
    transcript_id TEXT,
    language TEXT,
    audio_path TEXT,
    note_path TEXT,
    speakers TEXT DEFAULT '{}',
    recap TEXT,
    meta TEXT DEFAULT '{}',
    updated_at REAL
);
CREATE TABLE IF NOT EXISTS collections (
    name TEXT PRIMARY KEY,
    created_at REAL
);
CREATE INDEX IF NOT EXISTS idx_items_collection ON items(collection);
CREATE TABLE IF NOT EXISTS chunks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    item_id TEXT,
    start_ms INTEGER,
    end_ms INTEGER,
    speakers TEXT,
    text TEXT
);
CREATE INDEX IF NOT EXISTS idx_chunks_item ON chunks(item_id);
CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(
    text, content='chunks', content_rowid='id', tokenize='unicode61 remove_diacritics 2'
);
CREATE TRIGGER IF NOT EXISTS chunks_ai AFTER INSERT ON chunks BEGIN
    INSERT INTO chunks_fts(rowid, text) VALUES (new.id, new.text);
END;
CREATE TRIGGER IF NOT EXISTS chunks_ad AFTER DELETE ON chunks BEGIN
    INSERT INTO chunks_fts(chunks_fts, rowid, text) VALUES('delete', old.id, old.text);
END;
"""


def conn() -> sqlite3.Connection:
    c = getattr(_local, "conn", None)
    if c is None:
        c = sqlite3.connect(config.DB_PATH, timeout=30, check_same_thread=False)
        c.row_factory = sqlite3.Row
        c.execute("PRAGMA journal_mode=WAL")
        c.executescript(SCHEMA)
        _local.conn = c
    return c


@contextmanager
def tx():
    with _lock:
        c = conn()
        try:
            yield c
            c.commit()
        except Exception:
            c.rollback()
            raise


def _row(r: sqlite3.Row | None) -> dict | None:
    if r is None:
        return None
    d = dict(r)
    for k in ("speakers", "meta"):
        d[k] = json.loads(d.get(k) or "{}")
    d["recap"] = json.loads(d["recap"]) if d.get("recap") else None
    return d


def get_item(item_id: str) -> dict | None:
    return _row(conn().execute("SELECT * FROM items WHERE id=?", (item_id,)).fetchone())


def list_items(collection: str | None = None, status: str | None = None) -> list[dict]:
    q, args = "SELECT * FROM items WHERE 1=1", []
    if collection is not None:
        q += " AND COALESCE(collection, '')=?"
        args.append(collection)
    if status:
        q += " AND status=?"
        args.append(status)
    q += " ORDER BY COALESCE(recorded_at, '') DESC, created_at DESC"
    return [_row(r) for r in conn().execute(q, args).fetchall()]


def collections() -> list[dict]:
    c = conn()
    by: dict[str, dict] = {}
    for r in c.execute("SELECT name FROM collections WHERE TRIM(name) != ''").fetchall():
        by[r["name"]] = {"name": r["name"], "count": 0, "duration": 0}
    for r in c.execute(
        "SELECT COALESCE(collection, '') AS collection, COUNT(*) n, SUM(duration) dur FROM items GROUP BY COALESCE(collection, '')"
    ).fetchall():
        name = r["collection"] or ""
        by[name] = {"name": name, "count": r["n"], "duration": r["dur"] or 0}
    return sorted(by.values(), key=lambda x: (x["name"] != "", x["name"].lower()))


def create_collection(name: str) -> dict:
    name = name.strip()
    if not name:
        raise ValueError("Tên bộ sưu tập không được để trống")
    with tx() as c:
        c.execute("INSERT OR IGNORE INTO collections(name, created_at) VALUES (?, ?)", (name, time.time()))
    return {"name": name}


def rename_collection(old_name: str, new_name: str) -> dict:
    old_name, new_name = old_name.strip(), new_name.strip()
    if not old_name or not new_name:
        raise ValueError("Tên bộ sưu tập không hợp lệ")
    now = time.time()
    with tx() as c:
        c.execute("INSERT OR IGNORE INTO collections(name, created_at) VALUES (?, ?)", (new_name, now))
        c.execute("UPDATE items SET collection=?, updated_at=? WHERE collection=?", (new_name, now, old_name))
        if old_name != new_name:
            c.execute("DELETE FROM collections WHERE name=?", (old_name,))
    return {"old": old_name, "name": new_name}


def delete_collection(name: str) -> dict:
    name = name.strip()
    now = time.time()
    with tx() as c:
        c.execute("UPDATE items SET collection='', updated_at=? WHERE collection=?", (now, name))
        c.execute("DELETE FROM collections WHERE name=?", (name,))
    return {"deleted": name}


def upsert_item(item_id: str, **fields) -> dict:
    now = time.time()
    for k in ("speakers", "meta", "recap"):
        if k in fields and not isinstance(fields[k], str) and fields[k] is not None:
            fields[k] = json.dumps(fields[k], ensure_ascii=False)
    with tx() as c:
        exists = c.execute("SELECT 1 FROM items WHERE id=?", (item_id,)).fetchone()
        if exists:
            if fields:
                fields["updated_at"] = now
                sets = ", ".join(f"{k}=?" for k in fields)
                c.execute(f"UPDATE items SET {sets} WHERE id=?", (*fields.values(), item_id))
        else:
            fields.setdefault("created_at", now)
            fields["updated_at"] = now
            cols = ", ".join(["id", *fields])
            qs = ", ".join("?" * (len(fields) + 1))
            c.execute(f"INSERT INTO items ({cols}) VALUES ({qs})", (item_id, *fields.values()))
    return get_item(item_id)


def delete_item(item_id: str) -> None:
    with tx() as c:
        c.execute("DELETE FROM chunks WHERE item_id=?", (item_id,))
        c.execute("DELETE FROM items WHERE id=?", (item_id,))


def replace_chunks(item_id: str, chunks: list[dict]) -> None:
    with tx() as c:
        c.execute("DELETE FROM chunks WHERE item_id=?", (item_id,))
        c.executemany(
            "INSERT INTO chunks (item_id, start_ms, end_ms, speakers, text) VALUES (?,?,?,?,?)",
            [(item_id, ch["start_ms"], ch["end_ms"], ch["speakers"], ch["text"]) for ch in chunks],
        )


def search_chunks(fts_query: str, limit: int = 20, collection: str | None = None,
                  item_id: str | None = None) -> list[dict]:
    q = """SELECT c.id, c.item_id, c.start_ms, c.end_ms, c.speakers, c.text, bm25(chunks_fts) score,
                  i.title, i.collection, i.source_type, i.source, i.recorded_at, i.speakers item_speakers
           FROM chunks_fts JOIN chunks c ON c.id = chunks_fts.rowid JOIN items i ON i.id = c.item_id
           WHERE chunks_fts MATCH ?"""
    args: list = [fts_query]
    if collection:
        q += " AND i.collection=?"
        args.append(collection)
    if item_id:
        q += " AND c.item_id=?"
        args.append(item_id)
    q += " ORDER BY score LIMIT ?"
    args.append(limit)
    try:
        rows = conn().execute(q, args).fetchall()
    except sqlite3.OperationalError:
        return []
    out = []
    for r in rows:
        d = dict(r)
        d["item_speakers"] = json.loads(d.get("item_speakers") or "{}")
        out.append(d)
    return out


def item_chunks(item_id: str) -> list[dict]:
    return [dict(r) for r in conn().execute(
        "SELECT * FROM chunks WHERE item_id=? ORDER BY start_ms", (item_id,)).fetchall()]
