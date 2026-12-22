"""Kho kiến thức: tìm kiếm toàn văn + hỏi đáp có trích nguồn."""
from __future__ import annotations

import json
import logging
import re

from . import aai, db, recap

log = logging.getLogger(__name__)

_WORD = re.compile(r"[\w]+", re.UNICODE)
STOP = set(["là", "và", "của", "có", "cho", "không", "những", "các", "được", "một", "này", "đó", "thì", "mà", "với", "về", "như", "khi", "để", "trong", "ra", "vào", "lại", "cũng", "rồi", "nào", "gì", "ai", "sao", "bao", "nhiêu", "thế", "nhé", "ạ", "à", "ơi", "đã", "đang", "sẽ", "bị", "từ", "tại", "theo", "hay", "hoặc", "nhưng", "nên", "vì", "nếu", "the", "a", "an", "of", "to", "is", "are", "in", "on", "for", "and", "or", "what", "who", "how", "why", "when", "which"])


def _fts_query(terms: list[str]) -> str:
    parts = []
    for t in terms:
        words = [w for w in _WORD.findall(t.lower()) if w]
        if not words:
            continue
        content = [w for w in words if w not in STOP and len(w) >= 2]
        if not content:
            continue
        if len(words) == 1:
            parts.append(f'"{words[0]}"')
        elif len(words) <= 4:
            parts.append('"' + " ".join(words) + '"')  # cụm từ chính xác
            if len(content) > 1:
                parts.append("(" + " AND ".join(f'"{w}"' for w in content) + ")")
        # câu dài: để các từ đơn (được truyền riêng) lo
    return " OR ".join(dict.fromkeys(parts))


def search(query: str, collection: str | None = None, item_id: str | None = None, limit: int = 20) -> list[dict]:
    q = _fts_query([query] + query.split())
    if not q:
        return []
    return _decorate(db.search_chunks(q, limit=limit, collection=collection, item_id=item_id))


def _decorate(rows: list[dict]) -> list[dict]:
    for r in rows:
        item = {"source_type": r["source_type"], "source": r["source"]}
        r["ts"] = f"Trang {r['start_ms'] // 1000 + 1}" if r["source_type"] == "document" else recap.fmt_ts(r["start_ms"])
        if r["source_type"] == "youtube":
            sep = "&" if "?" in r["source"] else "?"
            r["url"] = f"{r['source']}{sep}t={r['start_ms'] // 1000}s"
        else:
            r["url"] = None
        r["link_md"] = recap.ts_link(item, r["start_ms"])
    return rows


def _expand_query(question: str) -> list[str]:
    msgs = [
        {"role": "system", "content": (
            "Bạn tạo truy vấn tìm kiếm từ khoá cho kho transcript cuộc họp/video (tiếng Việt lẫn tiếng Anh). "
            "Trả về JSON {\"queries\": [...]} gồm 6-12 từ khoá/cụm từ ngắn (1-3 từ): từ đồng nghĩa, cách nói khác, "
            "thuật ngữ tiếng Anh tương ứng, tên riêng. Không giải thích.")},
        {"role": "user", "content": question},
    ]
    try:
        data = aai.chat_json(msgs, model=aai.fast_model(), max_tokens=2000)
        return [q for q in data.get("queries", []) if isinstance(q, str)]
    except Exception as e:
        log.warning("Mở rộng truy vấn lỗi: %s", e)
        return []


def ask(question: str, collection: str | None = None, item_id: str | None = None,
        history: list[dict] | None = None, k: int = 14) -> dict:
    terms = [question] + question.split() + _expand_query(question)
    fts = _fts_query(terms)
    rows = db.search_chunks(fts, limit=k, collection=collection, item_id=item_id) if fts else []
    if not rows and item_id:  # hỏi trong 1 buổi cụ thể mà không khớp -> lấy đầu buổi
        it = db.get_item(item_id) or {}
        rows = [dict(c, title=it.get("title"), collection=it.get("collection"), score=0,
                     source_type=it.get("source_type"), source=it.get("source"), recorded_at=it.get("recorded_at"))
                for c in db.item_chunks(item_id)[:k]]
    rows = _decorate(rows)

    # Thêm recap của các buổi liên quan để LLM có bức tranh tổng
    recaps, seen = [], set()
    for r in rows:
        if r["item_id"] in seen or len(seen) >= 5:
            continue
        seen.add(r["item_id"])
        it = db.get_item(r["item_id"])
        rc = (it or {}).get("recap") or {}
        if rc.get("tldr"):
            recaps.append(f"- {it['title']} ({it.get('recorded_at') or ''}): {rc['tldr']}")

    sources = []
    for i, r in enumerate(rows, 1):
        sources.append(f"[{i}] «{r['title']}» {r.get('recorded_at') or ''} @ {r['ts']}\n{r['text']}")

    if not sources:
        from . import settings as _st
        en = _st.load().get("ui_lang") == "en"
        return {"answer": "No relevant content found in the knowledge base." if en else "Không tìm thấy nội dung liên quan trong kho kiến thức.", "sources": []}

    from . import settings as _st
    en = _st.load().get("ui_lang") == "en"
    default_lang = "English" if en else "Vietnamese (Tiếng Việt)"
    sys = (
        "You are an AI assistant answering questions based on a knowledge base of meeting, livestream, and lecture transcripts. "
        "Rely ONLY on the provided SOURCES; if there is not enough information, say so clearly. "
        f"Reply in the same language as the user's question (default to {default_lang} if unclear), clearly and well-structured, "
        "citing sources inline as [1], [2] right after the corresponding claim. Transcripts may contain ASR typos."
    )
    user = (f"TÓM TẮT CÁC BUỔI LIÊN QUAN:\n{chr(10).join(recaps)}\n\nNGUỒN:\n" + "\n\n".join(sources)
            + f"\n\nCÂU HỎI: {question}")
    msgs = [{"role": "system", "content": sys}]
    for h in (history or [])[-6:]:
        if h.get("role") in ("user", "assistant") and h.get("content"):
            msgs.append({"role": h["role"], "content": h["content"][:4000]})
    msgs.append({"role": "user", "content": user})
    answer = aai.chat(msgs, max_tokens=3000)
    return {
        "answer": answer,
        "sources": [{"n": i, "item_id": r["item_id"], "title": r["title"], "ts": r["ts"], "url": r["url"],
                     "start_ms": r["start_ms"], "text": r["text"][:600]} for i, r in enumerate(rows, 1)],
    }


def export_context(collection: str | None = None) -> str:
    """Xuất toàn bộ recap thành 1 file (để nạp vào NotebookLM/ChatGPT/...)."""
    out = []
    for it in db.list_items(collection=collection, status="done"):
        rc = it.get("recap") or {}
        out.append(f"## {rc.get('title') or it['title']} ({it.get('recorded_at') or ''})\n"
                   f"Nguồn: {it.get('source')}\n\n{rc.get('tldr', '')}\n\n{rc.get('summary', '')}\n\n"
                   + "\n".join(f"- {p}" for p in rc.get("key_points") or []))
    return "\n\n---\n\n".join(out)


__all__ = ["search", "ask", "export_context", "json"]
