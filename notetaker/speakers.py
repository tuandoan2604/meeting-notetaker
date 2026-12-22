"""Tự nhận diện người nói.

1. Cuộc họp online ghi trên máy: âm thanh máy (người khác) và micro (chủ máy) được ghi thành 2 kênh
   riêng. Ai nói mà micro to hơn hẳn âm thanh máy -> đó là chủ máy (MY_NAME). Chắc chắn, không cần AI.
2. Các người nói còn lại: LLM suy ra tên/vai trò từ nội dung (xưng hô, giới thiệu, chủ kênh...) trong recap.
"""
from __future__ import annotations

import json
import logging
import subprocess
from pathlib import Path

import numpy as np

from . import config, media

log = logging.getLogger(__name__)

FRAME_MS = 100
RATE = 8000


def my_name() -> str:
    if config.MY_NAME:
        return config.MY_NAME
    try:  # tên đầy đủ của tài khoản macOS
        n = subprocess.run(["id", "-F"], capture_output=True, text=True, timeout=5).stdout.strip()
        return n or "Tôi"
    except Exception:
        return "Tôi"


def _envelope(path: Path, offset_ms: int) -> np.ndarray:
    """Âm lượng (dB) theo từng khung 100 ms, đã căn theo mốc thời gian của bản trộn."""
    p = subprocess.run([media.FFMPEG, "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(RATE),
                        "-f", "s16le", "-"], capture_output=True, timeout=600)
    x = np.frombuffer(p.stdout, dtype=np.int16).astype(np.float32) / 32768
    n = RATE * FRAME_MS // 1000
    x = x[: len(x) // n * n].reshape(-1, n) if len(x) >= n else np.zeros((0, n), np.float32)
    db = 20 * np.log10(np.sqrt((x ** 2).mean(axis=1)) + 1e-6)
    pad = np.full(max(0, offset_ms) // FRAME_MS, -120.0, dtype=np.float32)
    return np.concatenate([pad, db])


def detect_me(utterances: list[dict], rec_dir: Path) -> tuple[str | None, dict]:
    """-> (nhãn người nói là chủ máy hoặc None, điểm từng người).
    Điểm = độ chênh trung bình (dB) giữa micro và âm thanh máy khi người đó nói."""
    meta_p = rec_dir / "meta.json"
    if not meta_p.exists():
        return None, {}
    tracks = {t["name"]: t for t in json.loads(meta_p.read_text()).get("tracks", [])}
    if "mic" not in tracks or "system" not in tracks:
        return None, {}  # họp trực tiếp (chỉ micro) -> không tách được
    mic = _envelope(rec_dir / tracks["mic"]["file"], tracks["mic"].get("offset_ms", 0))
    sys_ = _envelope(rec_dir / tracks["system"]["file"], tracks["system"].get("offset_ms", 0))
    n = max(len(mic), len(sys_))
    mic = np.pad(mic, (0, n - len(mic)), constant_values=-120)
    sys_ = np.pad(sys_, (0, n - len(sys_)), constant_values=-120)
    diff = np.clip(mic - sys_, -40, 40)
    score: dict[str, list[float]] = {}
    for u in utterances:
        a, b = u["s"] // FRAME_MS, max(u["s"] // FRAME_MS + 1, u["e"] // FRAME_MS)
        seg = diff[a:b]
        if len(seg):
            score.setdefault(u["spk"], []).extend(seg.tolist())
    avg = {k: float(np.median(v)) for k, v in score.items() if len(v) >= 20}  # cần >= 2 giây
    if not avg:
        return None, avg
    best = max(avg, key=avg.get)
    others = [v for k, v in avg.items() if k != best]
    # Micro phải trội rõ rệt, và hơn hẳn những người còn lại (tránh nhầm khi không đeo tai nghe)
    if avg[best] >= 6 and (not others or avg[best] - max(others) >= 10):
        return best, avg
    return None, avg


def auto_label(item: dict, simple: dict) -> dict:
    """-> {nhãn: tên} chắc chắn (không do AI đoán). Hiện tại: chủ máy trong cuộc họp online."""
    rec_dir = (item.get("meta") or {}).get("rec_dir")
    if item.get("source_type") != "recording" or not rec_dir or not Path(rec_dir).exists():
        return {}
    try:
        me, scores = detect_me(simple["utterances"], Path(rec_dir))
    except Exception as e:
        log.warning("Nhận diện chủ máy lỗi %s: %s", item.get("id"), e)
        return {}
    log.info("Điểm micro/âm thanh máy %s: %s -> %s", item.get("id"), scores, me)
    return {me: my_name()} if me else {}


# ---------------------------------------------------------------- AI suy ra tên từ nội dung

ID_PROMPT = """Nhiệm vụ: xác định TÊN THẬT của từng người nói (nhãn A, B, C...) trong transcript cuộc họp tiếng Việt.
Transcript do máy nhận dạng giọng nói tạo ra nên tên riêng hay bị nghe sai (vd 'Khoa' -> 'khóa'/'hoa', 'Phúc' -> 'phút'/'phục',
'Hùng' -> 'hùng'/'hung'). Hãy suy luận kỹ:
- Lời gọi trực tiếp: 'X ơi', 'anh X', 'em cảm ơn chị X', 'X nói đi' -> người nói NGAY TRƯỚC hoặc NGAY SAU câu đó (người đáp lại) thường là X, KHÔNG phải người đang nói câu đó.
- Lời tự xưng: 'em là X', 'X đây', 'để X làm'.
- Nhắc người thứ ba ('bảo X', 'X hứa', 'bên X') thì X có thể KHÔNG có mặt -> đừng gán vội.
- Cách xưng hô (anh/em/chị, sếp) cho biết vai vế; dùng khi không có tên để mô tả vai trò.
- Thông tin đã biết chắc (nếu có) phải giữ nguyên và dùng để suy ra người còn lại.
{known}
Trả về DUY NHẤT JSON:
{{"speakers": {{"A": {{"name": "tên (viết đúng chính tả tiếng Việt, vd 'Anh Khoa') hoặc vai trò NGẮN tối đa 3 từ nếu không có tên (vd 'Trưởng nhóm', 'Khách hàng', 'Dev video') hoặc ''",
  "kind": "name | role | unknown", "confidence": "high | medium | low",
  "evidence": "trích câu/mốc thời gian làm căn cứ"}}}}}}"""


def identify(item: dict, simple: dict, participants: list[str] | None = None) -> dict:
    """LLM suy ra tên/vai trò từng người nói. -> {nhãn: {name, kind, confidence, evidence}}"""
    from . import aai, recap
    known = {**((item.get("meta") or {}).get("auto_speakers") or {}), **(item.get("speakers") or {})}
    if participants is None:
        participants = (item.get("meta") or {}).get("participants")
    hints = []
    if known:
        hints.append("Đã biết chắc: " + ", ".join(f"{k} = {v}" for k, v in known.items()))
    if participants:
        hints.append("Danh sách người tham gia (tên đúng chính tả, dùng để sửa tên bị nghe sai): " + ", ".join(participants))
    if item.get("title"):
        hints.append(f"Tiêu đề: {item['title']}")
    text = recap.transcript_text(simple)
    if len(text) > 120_000:  # buổi rất dài: tên thường được gọi đủ ở phần đầu + cuối
        text = text[:90_000] + "\n...\n" + text[-30_000:]
    msgs = [{"role": "system", "content": "Bạn là chuyên gia phân tích hội thoại. Chỉ dựa vào transcript, không bịa."},
            {"role": "user", "content": ID_PROMPT.format(known="\n".join(hints)) + "\n\nTRANSCRIPT:\n" + text}]
    out = aai.chat_json(msgs, max_tokens=3000).get("speakers") or {}
    labels = {u["spk"] for u in simple["utterances"]}
    return {k: v for k, v in out.items() if k in labels and isinstance(v, dict)}


def suggestions(ids: dict) -> dict:
    """Gợi ý tên để người dùng xác nhận (KHÔNG tự điền). Chỉ giữ tên thật, độ tin cậy cao;
    không chắc thì không gợi ý. -> {nhãn: {name, evidence}}"""
    return {k: {"name": v["name"].strip(), "evidence": v.get("evidence") or ""} for k, v in ids.items()
            if (v.get("name") or "").strip() and v.get("kind") == "name" and v.get("confidence") == "high"}


def run_identify(item: dict, simple: dict, participants: list[str] | None = None) -> dict:
    """Chạy nhận diện tên bằng AI, chỉ lưu GỢI Ý (meta.speaker_suggest), không đổi tên hiển thị."""
    from . import db
    if len({u["spk"] for u in simple["utterances"]}) < 1:
        return item
    try:
        ids = identify(item, simple, participants)
    except Exception as e:
        log.warning("Nhận diện tên người nói lỗi %s: %s", item.get("id"), e)
        return item
    meta = {k: v for k, v in (item.get("meta") or {}).items() if k not in ("ai_speakers", "speaker_ids")}
    sug = suggestions(ids)
    # Tên do AssemblyAI Speaker Identification đoán: cũng chỉ là gợi ý (không ghi đè gợi ý có căn cứ của LLM)
    for k, name in (simple.get("aai_speakers") or {}).items():
        if k not in sug and name and not (len(str(name)) <= 2 and str(name).isupper()):  # bỏ nhãn chữ cái khi không đoán được
            sug[k] = {"name": name, "evidence": "AssemblyAI nhận diện tên người nói từ nội dung cuộc họp"}
    meta["speaker_suggest"] = sug
    if participants is not None:
        meta["participants"] = participants
    return db.upsert_item(item["id"], meta=meta)
