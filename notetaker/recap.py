"""Chuẩn hoá transcript, sinh recap bằng LLM và xuất ghi chú markdown."""
from __future__ import annotations

import json
import logging
import re
import unicodedata
from pathlib import Path

from . import aai, config, db, settings

log = logging.getLogger(__name__)

MAX_SINGLE_PASS_CHARS = 150_000
PART_CHARS = 90_000


# ---------------------------------------------------------------- transcript helpers

def fmt_ts(ms: int | float) -> str:
    s = int(ms // 1000)
    h, m, sec = s // 3600, (s % 3600) // 60, s % 60
    return f"{h}:{m:02d}:{sec:02d}" if h else f"{m:02d}:{sec:02d}"


def frame_label(f: dict) -> str:
    return f"Trang {f['page']}" if f.get("page") else fmt_ts(f["t"])


def parse_ts(ts: str) -> int:
    parts = [int(p) for p in re.findall(r"\d+", ts or "")][-3:]
    sec = 0
    for p in parts:
        sec = sec * 60 + p
    return sec * 1000


def _split_long(u: dict, soft_ms: int = 25_000, hard_ms: int = 45_000) -> list[dict]:
    """Tách lượt nói dài (1 người nói liên tục) thành đoạn ~25-45s, cắt ở cuối câu."""
    spk = u.get("speaker") or "A"
    words = u.get("words") or []
    if not words or u["end"] - u["start"] <= hard_ms:
        return [{"s": u["start"], "e": u["end"], "spk": spk, "text": u["text"].strip()}]
    out, cur = [], []
    for w in words:
        cur.append(w)
        span = w["end"] - cur[0]["start"]
        if (span >= soft_ms and w["text"].rstrip().endswith((".", "?", "!", "…"))) or span >= hard_ms:
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return [{"s": ws[0]["start"], "e": ws[-1]["end"], "spk": spk, "text": " ".join(x["text"] for x in ws).strip()}
            for ws in out]


def simplify(t: dict) -> dict:
    """Thu gọn JSON AssemblyAI thành danh sách lượt nói (+ thực thể, cảm xúc, tên AssemblyAI đoán nếu có)."""
    # Nhận diện tên người nói của AssemblyAI thay nhãn A/B bằng tên. Đổi lại nhãn chữ cái để tên chỉ là
    # gợi ý cho người dùng xác nhận (không tự điền).
    sid = ((t.get("speech_understanding") or {}).get("response") or {}).get("speaker_identification") or {}
    name_map = {v: k for k, v in (sid.get("mapping") or {}).items() if v}
    utts = []
    for u in t.get("utterances") or []:
        if u.get("speaker") in name_map:
            u = {**u, "speaker": name_map[u["speaker"]],
                 "words": [{**w, "speaker": name_map.get(w.get("speaker"), w.get("speaker"))} for w in u.get("words") or []]}
        utts.extend(_split_long(u))
    if not utts and t.get("words"):
        cur: dict | None = None
        for w in t["words"]:
            spk = w.get("speaker") or "A"
            if cur and (spk != cur["spk"] or w["end"] - cur["s"] > 30_000):
                utts.append(cur)
                cur = None
            if cur is None:
                cur = {"s": w["start"], "e": w["end"], "spk": spk, "text": w["text"]}
            else:
                cur["e"] = w["end"]
                cur["text"] += " " + w["text"]
        if cur:
            utts.append(cur)
    if not utts and t.get("text"):
        utts = [{"s": 0, "e": int((t.get("audio_duration") or 0) * 1000), "spk": "A", "text": t["text"]}]
    ents, seen = [], set()
    for e in t.get("entities") or []:
        key = (e.get("entity_type"), (e.get("text") or "").strip().lower())
        if key[1] and key not in seen:
            seen.add(key)
            ents.append({"type": e.get("entity_type"), "text": e.get("text").strip(), "s": e.get("start")})
    senti = [{"s": x.get("start"), "e": x.get("end"), "spk": name_map.get(x.get("speaker"), x.get("speaker")),
              "sentiment": x.get("sentiment"), "text": x.get("text")} for x in t.get("sentiment_analysis_results") or []]
    out = {
        "transcript_id": t.get("id"),
        "language_code": t.get("language_code"),
        "speech_model": t.get("speech_model_used"),
        "audio_duration": t.get("audio_duration"),
        "confidence": t.get("confidence"),
        "utterances": utts,
    }
    if name_map:
        out["aai_speakers"] = {v: k for k, v in name_map.items()}  # {nhãn: tên AssemblyAI đoán}
    if ents:
        out["entities"] = ents
    if senti:
        out["sentiment"] = senti
    if t.get("redact_pii"):
        out["pii_redacted"] = True
    return out


def save_transcript(item_id: str, simple: dict) -> Path:
    p = config.TRANSCRIPT_DIR / f"{item_id}.json"
    p.write_text(json.dumps(simple, ensure_ascii=False), encoding="utf-8")
    return p


def load_transcript(item_id: str) -> dict | None:
    p = config.TRANSCRIPT_DIR / f"{item_id}.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def speaker_name(spk: str, item: dict) -> str:
    meta = item.get("meta") or {}
    # Chỉ dùng tên người dùng đã xác nhận hoặc nhận ra chắc chắn qua micro. Tên do AI đoán chỉ là gợi ý (meta.speaker_suggest).
    user = (item.get("speakers") or {}).get(spk) or (meta.get("auto_speakers") or {}).get(spk)
    if user:
        return user
    return f"Người nói {spk}"


def transcript_text(simple: dict, item: dict | None = None) -> str:
    lines = []
    for u in simple["utterances"]:
        spk = speaker_name(u["spk"], item) if item else u["spk"]
        lines.append(f"[{fmt_ts(u['s'])}] {spk}: {u['text']}")
    return "\n".join(lines)


# ---------------------------------------------------------------- transcript edits

_PUNCT = " \t\n.,;:!?…\"'“”‘’()[]"
_RECAP_SKIP = {"speaker", "time", "start", "type"}  # speaker labels and timestamps, not prose


def term_re(find: str) -> re.Pattern:
    """Whole word/phrase, case-insensitive (\\w covers Vietnamese letters)."""
    words = [re.escape(w) for w in unicodedata.normalize("NFC", find).split()]
    return re.compile(r"(?<!\w)" + r"\s+".join(words) + r"(?!\w)", re.I)


def _sub(rx: re.Pattern, repl: str, text: str) -> tuple[str, int]:
    n = 0

    def f(m: re.Match) -> str:
        nonlocal n
        n += m.group(0) != repl
        return repl
    return rx.sub(f, unicodedata.normalize("NFC", text)), n


def _map_strings(obj, fn):
    if isinstance(obj, str):
        return fn(obj)
    if isinstance(obj, list):
        return [_map_strings(x, fn) for x in obj]
    if isinstance(obj, dict):
        return {k: v if k in _RECAP_SKIP else _map_strings(v, fn) for k, v in obj.items()}
    return obj


def self_containing(find: str, repl: str) -> bool:
    """'DELTA' -> 'DELTA 2' is not idempotent: a second pass would give 'DELTA 2 2'."""
    return bool(term_re(find).search(repl)) and find.casefold() != repl.casefold()


def count_term(simple: dict, find: str, repl: str = "") -> int:
    rx = term_re(find)
    return sum(_sub(rx, repl, u["text"])[1] for u in simple["utterances"])


def replace_term(item_id: str, find: str, repl: str) -> int:
    """Replace in the transcript and the recap, then rewrite the note and the search index. -> transcript hits."""
    item, simple = db.get_item(item_id), load_transcript(item_id)
    rx, n = term_re(find), 0
    for u in simple["utterances"]:
        u["text"], k = _sub(rx, repl, u["text"])
        n += k
    save_transcript(item_id, simple)
    if item.get("recap"):
        db.upsert_item(item_id, recap=_map_strings(item["recap"], lambda s: _sub(rx, repl, s)[0]))
    finalize(item_id, regenerate_recap=False)
    return n


def edit_diff(old: str, new: str) -> tuple[str, str] | None:
    """One edited line -> (old phrase, new phrase) when a single short phrase changed, so the same fix can be offered elsewhere."""
    a, b = old.split(), new.split()
    while a and b and a[0] == b[0]:
        a, b = a[1:], b[1:]
    while a and b and a[-1] == b[-1]:
        a, b = a[:-1], b[:-1]
    find, repl = " ".join(a).strip(_PUNCT), " ".join(b).strip(_PUNCT)
    if not find or not repl or find == repl or len(a) > 5 or len(b) > 6 or self_containing(find, repl):
        return None
    return find, repl


def rename_in_recap(item: dict, spk: str, old: str, new: str) -> dict:
    """The LLM-written recap still says 'Người nói B' after a rename; carry the new name over."""
    r = item.get("recap")
    if not r or old == new:
        return item
    if old == f"Người nói {spk}":
        for placeholder in (old, f"Speaker {spk}"):
            rx = term_re(placeholder)
            r = _map_strings(r, lambda s, rx=rx: rx.sub(lambda m: new, s))
    else:  # real name: only fields that are exactly the name (e.g. task owner), else 'anh Minh' -> 'anh Anh Minh'
        r = _map_strings(r, lambda s: new if s.strip().casefold() == old.casefold() else s)
    return db.upsert_item(item["id"], recap=r)


def _frame_text(f: dict) -> str:
    return "\n".join(x for x in (f"[Màn hình] {f.get('title') or ''}", f.get("summary"), f.get("clean_text") or f.get("ocr")) if x)


def build_chunks(simple: dict, item: dict, target_chars: int = 1200) -> list[dict]:
    """Gom lượt nói thành đoạn ~1200 ký tự để tìm kiếm."""
    chunks, buf, spks, start, end = [], [], set(), None, 0
    for u in simple["utterances"]:
        name = speaker_name(u["spk"], item)
        if start is None:
            start = u["s"]
        buf.append(f"{name}: {u['text']}")
        spks.add(name)
        end = u["e"]
        if sum(len(x) for x in buf) >= target_chars:
            chunks.append({"start_ms": start, "end_ms": end, "speakers": ", ".join(sorted(spks)), "text": "\n".join(buf)})
            buf, spks, start = [], set(), None
    if buf:
        chunks.append({"start_ms": start or 0, "end_ms": end, "speakers": ", ".join(sorted(spks)), "text": "\n".join(buf)})
    # Đính kèm tiêu đề để tìm theo tên buổi họp cũng ra; chữ trên slide để tìm được nội dung màn hình
    from . import frames as fr
    frames = fr.load_frames(item["id"])
    title = item.get("title") or ""
    if not chunks:  # tài liệu hoặc video không lời: mỗi trang/ảnh là một đoạn
        return [{"start_ms": f["t"], "end_ms": f["t"], "speakers": "", "text": f"{title}\n{_frame_text(f)}"} for f in frames]
    for i, ch in enumerate(chunks):
        nxt = chunks[i + 1]["start_ms"] if i + 1 < len(chunks) else 10**12
        lo = ch["start_ms"] if i else -1
        slides = [_frame_text(f) for f in frames if lo <= f["t"] < nxt]
        ch["text"] = "\n".join([title] if title else []) + ("\n" if title else "") + ch["text"]
        if slides:
            ch["text"] += "\n" + "\n".join(slides)
    return chunks


# ---------------------------------------------------------------- LLM recap

RECAP_SCHEMA = """{
  "title": "tiêu đề ngắn gọn, cụ thể",
  "type": "meeting | livestream | lecture | seminar | interview | podcast | other",
  "tldr": "2-3 câu tóm tắt cốt lõi",
  "summary": "tóm tắt chi tiết dạng markdown (các đoạn / gạch đầu dòng)",
  "speakers": {"A": "tên ngắn gọn (vd: 'Hoa', 'Anh Minh – CEO'). Suy ra từ cách xưng hô ('anh Hùng ơi', 'em cảm ơn chị Lan'), lời tự giới thiệu, người được hỏi rồi trả lời ngay sau đó, chủ kênh/diễn giả trong tiêu đề/mô tả. Nếu không có tên nhưng rõ vai trò thì ghi vai trò (vd: 'Khách hàng', 'Người trình bày', 'Giảng viên', 'MC'). Chỉ để trống khi hoàn toàn không có manh mối"},
  "key_points": ["ý chính, kiến thức, số liệu quan trọng"],
  "decisions": ["quyết định đã chốt"],
  "action_items": [{"owner": "ai", "task": "việc cần làm", "due": "hạn nếu có"}],
  "topics": [{"title": "chủ đề", "start": "mm:ss hoặc h:mm:ss", "summary": "1-3 câu"}],
  "highlights": [{"time": "mm:ss", "speaker": "A", "quote": "câu nói đáng chú ý (giữ nguyên văn)"}],
  "open_questions": ["vấn đề còn bỏ ngỏ"],
  "tags": ["từ khoá"]
}"""


def _system_prompt() -> str:
    lang = settings.note_language()
    return (
        "You are a professional AI meeting notetaker. The transcript may mix Vietnamese and English "
        "and may contain speech-recognition errors — infer from context, fix proper nouns/technical terms when certain, "
        "and preserve technical terms. Use ONLY information from the transcript; never fabricate. "
        "NEVER guess or assign real names to speakers in the summary or action items: use confirmed names if provided, "
        "otherwise write 'Người nói A' / 'Speaker A' matching the output language. "
        f"Write all output fields in {lang}. Return ONLY a single valid JSON object matching the schema, with no extra commentary."
    )


def _context(item: dict) -> str:
    meta = item.get("meta") or {}
    bits = [f"Tiêu đề gốc: {item.get('title')}", f"Nguồn: {item.get('source_type')}"]
    if meta.get("channel"):
        bits.append(f"Kênh: {meta['channel']}")
    if item.get("recorded_at"):
        bits.append(f"Ngày: {item['recorded_at']}")
    if meta.get("description"):
        bits.append(f"Mô tả video: {meta['description'][:1500]}")
    known = {**(meta.get("auto_speakers") or {}), **(item.get("speakers") or {})}
    if known:
        bits.append("Người nói đã biết chắc chắn (giữ nguyên): " + ", ".join(f"{k} = {v}" for k, v in known.items())
                    + ". Dùng thông tin này để suy ra những người còn lại (vd: ai gọi tên họ, họ gọi ai).")
    return "\n".join(bits)


def _recap_single(item: dict, text: str, screen: str = "") -> dict:
    extra = f"\n\nNỘI DUNG TRÊN MÀN HÌNH (slide/màn hình chia sẻ, đọc bằng OCR):\n{screen}" if screen else ""
    body = f"TRANSCRIPT:\n{text}"
    if item.get("source_type") == "document":
        body = ("Đây là TÀI LIỆU (PDF hoặc ảnh chụp), không có lời nói: tóm tắt từ nội dung các trang ở trên, "
                "để trống speakers, topics và highlights.")
    msgs = [
        {"role": "system", "content": _system_prompt()},
        {"role": "user", "content": f"{_context(item)}\n\nSchema JSON:\n{RECAP_SCHEMA}{extra}\n\n{body}"},
    ]
    return aai.chat_json(msgs, max_tokens=12000)


def screen_text(frames: list[dict], t0: int = 0, t1: int = 10**12, max_chars: int = 100_000) -> str:
    """Nội dung mọi ảnh trong khoảng thời gian. Quá dài thì rút ngắn đều từng ảnh, không bỏ ảnh nào."""
    sel = [f for f in frames if t0 <= f["t"] < t1]
    blocks: list[str] = []
    for n in (6000, 1200, 600, 300, 150):
        blocks = [f"[{frame_label(f)}] {f.get('title') or ''}\n{(f.get('summary') or '')[:n]}\n"
                  f"{(f.get('clean_text') or f.get('ocr') or '')[:n]}" for f in sel]
        if sum(map(len, blocks)) <= max_chars:
            return "\n\n".join(blocks)
    return "\n\n".join(b[:max_chars // len(blocks)] for b in blocks)


def _split_text(text: str, size: int) -> list[str]:
    parts, cur, n = [], [], 0
    for line in text.split("\n"):
        if n + len(line) > size and cur:
            parts.append("\n".join(cur))
            cur, n = [], 0
        cur.append(line)
        n += len(line) + 1
    if cur:
        parts.append("\n".join(cur))
    return parts


def generate_recap(item: dict, simple: dict, frames: list[dict] | None = None) -> dict:
    frames = frames or []
    text = transcript_text(simple)  # dùng nhãn A/B để LLM map người nói
    if len(text) <= MAX_SINGLE_PASS_CHARS:
        return _recap_single(item, text, screen_text(frames))
    # Map-reduce cho buổi rất dài (live 3-5 tiếng)
    parts = _split_text(text, PART_CHARS)
    partials = []
    for i, part in enumerate(parts, 1):
        log.info("Recap phần %d/%d cho %s", i, len(parts), item["id"])
        ts = re.findall(r"^\[([\d:]+)\]", part, re.M)
        t0, t1 = (parse_ts(ts[0]), parse_ts(ts[-1]) + 1) if ts else (0, 10**12)
        partials.append(_recap_single(item, f"(Phần {i}/{len(parts)} của buổi)\n{part}",
                                      screen_text(frames, t0, t1, 40_000)))
    msgs = [
        {"role": "system", "content": _system_prompt()},
        {"role": "user", "content": (
            f"{_context(item)}\n\nDưới đây là recap của từng phần trong cùng một buổi. Hãy hợp nhất thành MỘT recap "
            f"hoàn chỉnh theo schema (gộp trùng lặp, giữ mốc thời gian).\n\nSchema JSON:\n{RECAP_SCHEMA}\n\n"
            f"CÁC PHẦN:\n{json.dumps(partials, ensure_ascii=False)}")},
    ]
    return aai.chat_json(msgs, max_tokens=14000)


# ---------------------------------------------------------------- markdown

def slugify(s: str, maxlen: int = 60) -> str:
    s = unicodedata.normalize("NFKD", s.replace("đ", "d").replace("Đ", "D"))
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = re.sub(r"[^A-Za-z0-9]+", "-", s).strip("-").lower()
    return s[:maxlen].strip("-") or "note"


def ts_link(item: dict, ms: int, label: str | None = None) -> str:
    label = label or fmt_ts(ms)
    if item.get("source_type") == "youtube" and item.get("source"):
        sep = "&" if "?" in item["source"] else "?"
        return f"[{label}]({item['source']}{sep}t={int(ms // 1000)}s)"
    return f"`{label}`"


def _yaml_str(s) -> str:
    return json.dumps(str(s or ""), ensure_ascii=False)


def render_markdown(item: dict, simple: dict, frames: list[dict] | None = None, asset_rel: str = "") -> str:
    frames = frames or []
    r = item.get("recap") or {}
    title = r.get("title") or item.get("title") or item["id"]
    tags = r.get("tags") or []
    fm = [
        "---",
        f"title: {_yaml_str(title)}",
        f"date: {_yaml_str(item.get('recorded_at'))}",
        f"type: {_yaml_str(r.get('type', ''))}",
        f"collection: {_yaml_str(item.get('collection'))}",
        f"source: {_yaml_str(item.get('source'))}",
        f"duration: {_yaml_str(fmt_ts((item.get('duration') or 0) * 1000))}",
        f"language: {_yaml_str(item.get('language'))}",
        f"tags: [{', '.join(_yaml_str(t) for t in tags)}]",
        f"notetaker_id: {_yaml_str(item['id'])}",
        "---",
        "",
        f"# {title}",
        "",
    ]
    out = fm
    if item.get("source_type") == "youtube":
        out.append(f"> Nguồn: {item.get('source')}\n")
    if r.get("tldr"):
        out += ["> [!summary] TL;DR", f"> {r['tldr']}", ""]

    spk_ids = sorted({u["spk"] for u in simple["utterances"]})
    if spk_ids:
        out.append("**Người tham gia:** " + ", ".join(f"{speaker_name(s, item)} ({s})" for s in spk_ids) + "\n")

    def section(name: str, items: list, fmt=lambda x: f"- {x}"):
        if items:
            out.extend([f"## {name}", "", *[fmt(x) for x in items], ""])

    if r.get("summary"):
        out += ["## Tóm tắt", "", r["summary"].strip(), ""]
    section("Ý chính", r.get("key_points") or [])
    section("Quyết định", r.get("decisions") or [])
    section("Việc cần làm", r.get("action_items") or [],
            lambda a: f"- [ ] **{a.get('owner') or '?'}**: {a.get('task')}" + (f" _(hạn: {a['due']})_" if a.get("due") else ""))
    section("Câu hỏi còn mở", r.get("open_questions") or [])
    section("Các phần / chủ đề", r.get("topics") or [],
            lambda t: f"- {ts_link(item, parse_ts(t.get('start', '0')))} **{t.get('title')}** — {t.get('summary', '')}")
    section("Trích dẫn đáng chú ý", r.get("highlights") or [],
            lambda h: f"- {ts_link(item, parse_ts(h.get('time', '0')))} _{speaker_name(h.get('speaker', '?'), item)}_: “{h.get('quote')}”")
    is_doc = item.get("source_type") == "document"
    section(f"{'Các trang' if is_doc else 'Slide & màn hình'} ({len(frames)})", frames,
            lambda f: f"- {ts_link(item, f['t'], frame_label(f))} **{f.get('title') or 'Màn hình'}** — {f.get('summary') or ''}")

    def frame_md(f: dict) -> list[str]:
        title = (f.get("title") or "Màn hình").replace("]", ")").replace("[", "(")
        body = (f.get("clean_text") or f.get("ocr") or "").strip()
        lines = [f"![{title}]({asset_rel}/{f['file']})", "",
                 f"> [!info]- 🖼️ {frame_label(f)} · {title}" + (f" — {f['summary']}" if f.get("summary") else "")]
        lines += [f"> {ln}" if ln.strip() else ">" for ln in body.splitlines()]
        return lines + [""]

    out += ["## Nội dung" if is_doc else "## Transcript", ""]
    fi = 0
    for u in simple["utterances"]:
        while fi < len(frames) and frames[fi]["t"] <= u["s"] + 1000:
            out += frame_md(frames[fi])
            fi += 1
        out.append(f"{ts_link(item, u['s'])} **{speaker_name(u['spk'], item)}:** {u['text']}\n")
    for f in frames[fi:]:
        out += frame_md(f)
    return "\n".join(out)


KB_GUIDE = """# Kho kiến thức (Meeting Notetaker)

Tài liệu này mô tả cấu trúc thư mục để người và AI đọc đúng cách. Tệp được tạo tự động, đừng sửa tay.

## Cấu trúc

```
<thư-mục-này>/
├── README.md                          ← hướng dẫn này
└── <bộ-sưu-tập>/                      ← ví dụ: khoa-hoc, cuoc-hop
    ├── <ngày>-<tiêu-đề>-<mã>.md       ← mỗi buổi (cuộc họp, video, livestream) là một tệp
    └── assets/<tên-tệp-ghi-chú>/      ← ảnh trích từ video của buổi đó
        └── f_<mili-giây>.jpg          ← tên ảnh = thời điểm xuất hiện trong video
```

## Một tệp ghi chú gồm

1. **Frontmatter YAML**: `title`, `date`, `type`, `collection`, `source` (liên kết video gốc), `duration`, `language`, `tags`, `notetaker_id`.
2. **TL;DR**, **Tóm tắt**, **Ý chính**, **Quyết định**, **Việc cần làm** (checkbox), **Các phần / chủ đề** (kèm mốc thời gian), **Trích dẫn**: do AI tổng hợp từ bản chép lời và chữ trên ảnh.
3. **Transcript**: toàn bộ lời nói theo thứ tự thời gian, mỗi lượt nói có dạng:
   `` `mm:ss` **Tên người nói:** nội dung ``

## Ảnh và lời nói liên kết với nhau thế nào

- Ảnh được chèn **ngay trong phần Transcript**, đặt trước lượt nói bắt đầu cùng lúc hoặc ngay sau thời điểm ảnh
  xuất hiện (sai số 1 giây). Vì vậy ảnh luôn nằm cạnh đoạn lời đang nói về nội dung trên màn hình.
- Mỗi ảnh có dạng:

```
![Tiêu đề ảnh](assets/<tên-tệp-ghi-chú>/f_000054000.jpg)

> [!info]- 🖼️ 00:54 · Tiêu đề ảnh — tóm tắt nội dung ảnh và liên hệ với lời nói
> Chữ đọc được trên ảnh (OCR), giữ nguyên từng dòng
```

- Tên tệp ảnh chính là mốc thời gian tính bằng mili-giây: `f_000054000.jpg` = giây thứ 54 = `00:54`.
  Muốn tìm lời nói lúc ảnh xuất hiện: tìm các dòng Transcript có mốc thời gian gần `00:54`.
- Khối `> [!info]-` chứa chữ trên ảnh, nên có thể đọc nội dung slide/biểu đồ mà không cần mở ảnh.
- Ghi chú từ tài liệu (PDF, ảnh chụp) có `type: document`: không có Transcript, thay bằng **Nội dung** xếp theo số trang
  (`p_0003.jpg` = trang 3).

## Lưu ý khi đọc

- "Người nói A, B…" là người chưa được xác định tên. Tên thật chỉ xuất hiện khi người dùng đã xác nhận.
- Bản chép lời do máy nhận dạng giọng nói tạo ra, có thể sai tên riêng và thuật ngữ; nên đối chiếu với chữ trên ảnh.
- Nội dung trong tóm tắt là ý kiến của người nói trong buổi, không phải sự thật đã được kiểm chứng.
"""


def write_kb_guide() -> None:
    """Ghi README.md ở gốc kho kiến thức để người/AI hiểu cấu trúc (chỉ ghi khi nội dung thay đổi)."""
    p = config.KB_DIR / "README.md"
    if not p.exists() or p.read_text(encoding="utf-8") != KB_GUIDE:
        p.write_text(KB_GUIDE, encoding="utf-8")


def write_note(item: dict, simple: dict) -> Path:
    import shutil
    write_kb_guide()

    from . import frames as fr
    r = item.get("recap") or {}
    title = r.get("title") or item.get("title") or item["id"]
    folder = config.KB_DIR / (slugify(item.get("collection") or "", 40) or "chung")
    folder.mkdir(parents=True, exist_ok=True)
    date = item.get("recorded_at") or ""
    name = f"{date + '-' if date else ''}{slugify(title)}-{item['id'][-6:]}.md"
    path = folder / name
    old = item.get("note_path")
    asset_rel = f"assets/{path.stem}"
    adir = folder / asset_rel
    if old and Path(old) != path:  # đổi tên / đổi bộ sưu tập: chuyển ảnh theo, không xóa
        Path(old).unlink(missing_ok=True)
        old_assets = Path(old).parent / "assets" / Path(old).stem
        if old_assets.exists() and not adir.exists():
            adir.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(old_assets), str(adir))
        shutil.rmtree(old_assets, ignore_errors=True)
    frames = fr.load_frames(item["id"])
    if frames:
        # Ảnh chỉ lưu một bản trong kho kiến thức: chuyển (không sao chép) từ data/frames sang assets
        adir.mkdir(parents=True, exist_ok=True)
        src = fr.frames_dir(item["id"])
        wanted = {f["file"] for f in frames}
        for f in frames:
            if (src / f["file"]).exists():
                if (adir / f["file"]).exists():
                    (src / f["file"]).unlink()
                else:
                    shutil.move(str(src / f["file"]), str(adir / f["file"]))
        for p in adir.glob("*.jpg"):
            if p.name not in wanted:
                p.unlink()
    path.write_text(render_markdown(item, simple, frames, asset_rel), encoding="utf-8")
    return path


def finalize(item_id: str, regenerate_recap: bool = True) -> dict:
    """Sinh recap (nếu cần), ghi markdown, cập nhật chỉ mục tìm kiếm."""
    item = db.get_item(item_id)
    simple = load_transcript(item_id)
    if not simple:
        raise RuntimeError("Chưa có bản chép lời")
    if regenerate_recap or not item.get("recap"):
        from . import speakers as sp
        auto = sp.auto_label(item, simple)
        if auto != ((item.get("meta") or {}).get("auto_speakers") or {}):
            item = db.upsert_item(item_id, meta={**(item.get("meta") or {}), "auto_speakers": auto})
        item = sp.run_identify(item, simple)
        from . import frames as fr
        frames = fr.load_frames(item_id)
        if frames:
            db.upsert_item(item_id, status="summarizing")
            frames = fr.label(item_id, simple, item)
        db.upsert_item(item_id, status="summarizing")
        try:
            recap = generate_recap(item, simple, frames)
        except Exception as e:  # vẫn lưu transcript dù recap lỗi
            log.exception("Recap lỗi")
            recap = {"title": item.get("title"), "tldr": f"(Chưa tạo được recap: {e})"}
        if item["source_type"] == "document":
            recap["type"] = "document"
        item = db.upsert_item(item_id, recap=recap)
    path = write_note(item, simple)
    db.replace_chunks(item_id, build_chunks(simple, item))
    return db.upsert_item(item_id, note_path=str(path), status="done", error=None)
