"""Cài đặt người dùng chỉnh trên giao diện (lưu ở data/settings.json)."""
from __future__ import annotations

import json
import threading

from . import config

PATH = config.DATA_DIR / "settings.json"
_lock = threading.Lock()

# Loại thông tin nhạy cảm có thể che. "person_name" không dùng chung được với nhận diện tên người nói.
PII_POLICIES = {
    "phone_number": "Số điện thoại",
    "email_address": "Email",
    "credit_card_number": "Số thẻ ngân hàng",
    "banking_information": "Thông tin tài khoản ngân hàng",
    "person_name": "Tên người",
    "location": "Địa chỉ, địa điểm",
    "organization": "Tên công ty, tổ chức",
}

UI_LANGS = ("vi", "en")
NOTE_LANGS = ("auto", "vi", "en", "match")

DEFAULTS: dict = {
    "ui_lang": "vi",               # ngôn ngữ giao diện: vi | en
    "note_lang": "auto",           # ngôn ngữ ghi chú/tóm tắt: auto (theo giao diện) | vi | en | match (theo bản ghi)
    "extract_images": config.EXTRACT_IMAGES,  # tách ảnh slide/màn hình từ video (tắt để chạy nhanh gấp 10x cho lô lớn)
    "record_screen": False,        # quay cả màn hình khi ghi họp online để lấy slide (mặc định tắt: có thể lộ nội dung riêng tư)
    "live_transcript": True,       # chép lời trực tiếp khi đang ghi họp (AssemblyAI Streaming)
    "aai_speaker_id": True,        # AssemblyAI đoán tên người nói -> chỉ làm gợi ý
    "entity_detection": True,      # trích tên người, công ty, địa điểm, số điện thoại...
    "redact_pii": False,           # che thông tin nhạy cảm trong bản chép lời
    "pii_policies": ["phone_number", "email_address", "credit_card_number", "banking_information"],
    "sentiment_analysis": False,   # phân tích cảm xúc từng câu (AssemblyAI hiện chỉ hỗ trợ tiếng Anh)
    "keyterms": [],                # correctly spelled names/terms, sent to AssemblyAI as keyterms_prompt
    "check_updates": True,         # look for a newer release on startup
    "skipped_update": "",          # release the user chose to skip; newer ones are announced again
}

# AssemblyAI: max 6 words per phrase, 1000 words in total (docs, 25/12/2026); 120 x 6 stays under it
KEYTERM_WORDS, KEYTERMS_MAX = 6, 120


def clean_keyterms(terms: list) -> list[str]:
    out, seen = [], set()
    for t in terms:
        t = " ".join(str(t).split())
        if t and t.casefold() not in seen and len(t.split()) <= KEYTERM_WORDS and len(t) <= 80:
            seen.add(t.casefold())
            out.append(t)
    return out[-KEYTERMS_MAX:]


def add_keyterm(term: str) -> bool:
    cur = load()["keyterms"]
    new = clean_keyterms([*cur, term])
    if new == cur:
        return False
    save({"keyterms": new})
    return True


def keyterms() -> list[str]:
    return clean_keyterms([*config.KEYTERMS, *load()["keyterms"]])


def load() -> dict:
    with _lock:
        try:
            data = json.loads(PATH.read_text(encoding="utf-8"))
        except (FileNotFoundError, ValueError):
            data = {}
    return {**DEFAULTS, **{k: v for k, v in data.items() if k in DEFAULTS}}


def save(changes: dict) -> dict:
    cur = load()
    for k, v in changes.items():
        if k not in DEFAULTS:
            continue
        if k == "pii_policies":
            v = [p for p in v if p in PII_POLICIES]
        elif k == "keyterms":
            v = clean_keyterms(v)
        elif k == "ui_lang":
            if v not in UI_LANGS:
                continue
        elif k == "note_lang":
            if v not in NOTE_LANGS:
                continue
        elif k == "skipped_update":
            v = str(v or "").strip()[:32]
        elif isinstance(DEFAULTS[k], bool):
            v = bool(v)
        cur[k] = v
    with _lock:
        PATH.write_text(json.dumps(cur, ensure_ascii=False, indent=1), encoding="utf-8")
    return cur


def note_language() -> str:
    """Ngôn ngữ đích để AI viết tóm tắt và ghi chú."""
    s = load()
    nl = s.get("note_lang", "auto")
    if nl == "en":
        return "English"
    if nl == "vi":
        return "Tiếng Việt"
    if nl == "match":
        return "the primary language spoken in the transcript (Vietnamese or English)"
    return "English" if s.get("ui_lang") == "en" else config.NOTE_LANGUAGE


def transcript_params() -> dict:
    """Tham số thêm cho yêu cầu chép lời AssemblyAI theo cài đặt hiện tại."""
    s, p = load(), {}
    if s["entity_detection"]:
        p["entity_detection"] = True
    if s["sentiment_analysis"]:
        p["sentiment_analysis"] = True
    if s["aai_speaker_id"]:
        p["speech_understanding"] = {"request": {"speaker_identification": {"speaker_type": "name"}}}
    if s["redact_pii"]:
        pol = list(s["pii_policies"]) or DEFAULTS["pii_policies"]
        if s["aai_speaker_id"]:  # AssemblyAI không cho dùng chung person_name với nhận diện tên
            pol = [x for x in pol if x != "person_name"]
        if pol:
            p.update(redact_pii=True, redact_pii_policies=pol, redact_pii_sub="entity_name")
    return p
