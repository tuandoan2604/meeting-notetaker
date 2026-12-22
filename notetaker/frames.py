"""Tách ảnh từ video khi màn hình đổi nội dung (slide mới, màn hình mới), đọc chữ (Apple Vision OCR),
lọc trùng, và nhờ LLM đặt tiêu đề + tóm tắt từng ảnh."""
from __future__ import annotations

import base64
import difflib
import io
import json
import logging
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image

from . import aai, config, media

log = logging.getLogger(__name__)

W, H = 320, 180          # khung phân tích (thu nhỏ)
FPS = 1.0               # lấy mẫu 1 khung/giây
STABLE_N = 2            # màn hình phải đứng yên >= 2 giây mới chụp (tránh chụp lúc đang chuyển cảnh)
BLOCK = 20              # chia khung thành ô 20x20: người đi lại chỉ làm "động" vài ô, slide phía sau vẫn đọc được
MOVE_PIX = 0.02         # >2% điểm ảnh của ô đổi giữa 2 giây liên tiếp = ô đang chuyển động
MIN_STILL = 0.4         # cần >=40% số ô đứng yên mới chụp
CHANGE_PIX = 0.004      # >0.4% điểm ảnh khác ảnh đã chụp gần nhất = có thể là nội dung mới (lọc tiếp bằng OCR)
MIN_GAP_MS = 4000       # tối thiểu 4s giữa 2 lần chụp
MIN_OCR_CHARS = 30      # ảnh có quá ít chữ thật (camera, màn hình trống, chỉ có logo) -> bỏ
LOW_TEXT_PER_HOUR = 30  # ảnh ít chữ (biểu đồ, hình vẽ) gửi AI xem mỗi giờ, để không tốn tiền cho video quay người
MERGE_WINDOW_MS = 180_000  # slide hiện thêm dòng trong 3 phút -> gộp, giữ bản đầy đủ

OCR_SRC = config.ROOT / "recorder" / "ocr.swift"
OCR_BIN = config.ROOT / "recorder" / "ocr"


def frames_path(item_id: str) -> Path:
    return config.TRANSCRIPT_DIR / f"{item_id}.frames.json"


def frames_dir(item_id: str) -> Path:
    return config.DATA_DIR / "frames" / item_id


def load_frames(item_id: str) -> list[dict]:
    p = frames_path(item_id)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else []


def save_frames(item_id: str, frames: list[dict]) -> None:
    frames_path(item_id).write_text(json.dumps(frames, ensure_ascii=False, indent=1), encoding="utf-8")


def has_video(path: Path) -> bool:
    try:
        out = subprocess.run([media.FFPROBE, "-v", "error", "-select_streams", "v:0", "-show_entries",
                              "stream=codec_type,width,height", "-of", "json", str(path)],
                             capture_output=True, text=True, timeout=60).stdout
        streams = json.loads(out).get("streams") or []
        return bool(streams) and (streams[0].get("width") or 0) >= 320
    except Exception:
        return False


# ---------------------------------------------------------------- phát hiện đổi cảnh

def _dhash(arr: np.ndarray) -> int:
    small = np.asarray(Image.fromarray(arr.astype(np.uint8)).resize((9, 8), Image.BILINEAR), dtype=np.int16)
    bits = (small[:, 1:] > small[:, :-1]).flatten()
    return int("".join("1" if b else "0" for b in bits), 2)


def _ham(a: int, b: int) -> int:
    return bin(a ^ b).count("1")


def _scan(video: Path, hwaccel: bool) -> tuple[list[dict], int]:
    cmd = [media.FFMPEG, "-hide_banner", "-loglevel", "error"]
    if hwaccel:
        cmd += ["-hwaccel", "videotoolbox"]
    cmd += ["-i", str(video), "-an", "-vf", f"fps={FPS},scale={W}:{H}:flags=area,format=gray",
            "-f", "rawvideo", "-pix_fmt", "gray", "-"]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    size = W * H
    kept: list[dict] = []
    prev = ref = None
    still = np.zeros((H // BLOCK, W // BLOCK), int)
    n = 0
    assert proc.stdout
    while True:
        buf = proc.stdout.read(size)
        if len(buf) < size:
            break
        f = np.frombuffer(buf, np.uint8).astype(np.int16).reshape(H, W)
        t = int(n / FPS * 1000)
        n += 1
        if prev is not None:
            moved = (np.abs(f - prev) > 20).reshape(H // BLOCK, BLOCK, W // BLOCK, BLOCK).mean((1, 3)) >= MOVE_PIX
            still = np.where(moved, 0, still + 1)
        prev = f
        calm = still >= STABLE_N
        if calm.mean() < MIN_STILL or f.std() < 6:  # đang chuyển cảnh / màn hình trơn
            continue
        mask = calm.repeat(BLOCK, 0).repeat(BLOCK, 1)
        if ref is not None and ((np.abs(f - ref) > 30) & mask).mean() < CHANGE_PIX:
            continue
        ref = f if ref is None else np.where(mask, f, ref)
        start = max(0, t - STABLE_N * 1000)
        if kept and start - kept[-1]["t"] < MIN_GAP_MS:
            kept[-1]["t_img"] = t  # vẫn đang đổi liên tục -> lấy bản mới nhất
            continue
        kept.append({"t": start, "t_img": t})
    proc.wait()
    return kept, n


def detect_changes(video: Path) -> list[dict]:
    kept, n = _scan(video, hwaccel=True)
    if n == 0:  # hwaccel không hỗ trợ codec này
        kept, n = _scan(video, hwaccel=False)
    log.info("Quét %d giây video, %d cảnh ứng viên", n, len(kept))
    return kept


def grab(video: Path, t_ms: int, dest: Path) -> bool:
    dest.parent.mkdir(parents=True, exist_ok=True)
    cmd = [media.FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{t_ms / 1000:.3f}", "-i", str(video),
           "-frames:v", "1", "-vf", "scale='min(1920,iw)':-2", "-q:v", "3", str(dest)]
    return subprocess.run(cmd, capture_output=True).returncode == 0 and dest.exists()


# ---------------------------------------------------------------- OCR (Apple Vision)

def build_ocr() -> Path:
    if b := config.bundled_bin("ocr"):  # bản ứng dụng: đã biên dịch sẵn
        return b
    if OCR_BIN.exists() and OCR_BIN.stat().st_mtime >= OCR_SRC.stat().st_mtime:
        return OCR_BIN
    from .recorder import swift_compile
    swift_compile(OCR_SRC, OCR_BIN)
    return OCR_BIN


def ocr(paths: list[Path]) -> dict[str, list[dict]]:
    """-> {đường dẫn: [{t: chữ, c: độ tin cậy, h: chiều cao dòng (0-1)}]}"""
    if not paths:
        return {}
    binp = build_ocr()
    out: dict[str, list[dict]] = {}
    for i in range(0, len(paths), 50):
        batch = paths[i:i + 50]
        p = subprocess.run([str(binp), *map(str, batch)], capture_output=True, text=True, timeout=600)
        for line in p.stdout.splitlines():
            try:
                d = json.loads(line)
            except json.JSONDecodeError:
                continue
            if d.get("error"):
                log.warning("OCR lỗi %s: %s", d.get("file"), d["error"])
            out[d["file"]] = d.get("lines") or []
    return out


def _norm(s: str) -> str:
    return " ".join("".join(c for c in s.lower() if c.isalnum() or c.isspace()).split())


def _good_line(ln: dict) -> bool:
    """Dòng chữ thật: đủ tin cậy, có chữ cái, không phải rác ngắn."""
    t = ln.get("t", "").strip()
    n = _norm(t)
    if ln.get("c", 1) < 0.5 or len(n) < 3:
        return False
    letters = sum(c.isalpha() for c in n)
    return letters >= 3 and letters / max(1, len(n.replace(" ", ""))) >= 0.4


# ---------------------------------------------------------------- pipeline

def _norm_lines(txt: str) -> list[str]:
    out = []
    for ln in txt.splitlines():
        s = " ".join("".join(c for c in ln.lower() if c.isalnum() or c.isspace()).split())
        if len(s) >= 3:
            out.append(s)
    return out


def _line_in(line: str, pool: list[str]) -> bool:
    return any(line == p or (abs(len(line) - len(p)) < 8 and difflib.SequenceMatcher(None, line, p).ratio() > 0.85)
               for p in pool)


def _contained(a: list[str], b: list[str]) -> bool:
    """a nằm trọn (>=85% số dòng) trong b và b nhiều nội dung hơn."""
    if not a or len(b) < len(a):
        return False
    hit = sum(1 for x in a if _line_in(x, b))
    return hit / len(a) >= 0.85 and sum(map(len, b)) > sum(map(len, a))


def _same(a: list[str], b: list[str]) -> bool:
    """Hai ảnh có cùng nội dung chữ (b không thêm gì đáng kể so với a)."""
    if not a or not b:
        return False
    hit = sum(1 for x in b if _line_in(x, a))
    return hit / len(b) >= 0.85


def _thin(items: list[dict], cap: int, d: Path) -> list[dict]:
    """Giữ tối đa `cap` ảnh, rải đều theo thời gian; xóa tệp của ảnh bị bỏ."""
    if len(items) <= cap:
        return items
    keep = {int(i * len(items) / cap) for i in range(cap)}
    for i, f in enumerate(items):
        if i not in keep:
            (d / f["file"]).unlink(missing_ok=True)
    return [f for i, f in enumerate(items) if i in keep]


def from_document(item_id: str, src: Path, on_progress=None) -> list[dict]:
    """PDF, ảnh, hoặc thư mục ảnh -> mỗi trang một ảnh kèm chữ OCR (t = thứ tự trang x 1000)."""
    files = sorted(p for p in src.iterdir() if p.suffix.lower() in config.IMAGE_EXTS) if src.is_dir() else [src]
    d = frames_dir(item_id)
    d.mkdir(parents=True, exist_ok=True)
    if on_progress:
        on_progress(5, "Tách trang…")
    p = subprocess.run([str(build_ocr()), "--render", str(d), *map(str, files)], capture_output=True, text=True, timeout=1800)
    if p.returncode != 0:
        raise RuntimeError(p.stderr.strip()[-500:] or "Không đọc được tài liệu")
    pages = [Path(x) for x in p.stdout.splitlines() if x]
    if on_progress:
        on_progress(30, f"Đọc chữ OCR ({len(pages)} trang)…")
    texts = ocr(pages)
    out = [{"t": i * 1000, "page": i + 1, "file": pg.name, "ocr": "\n".join(ln["t"] for ln in texts.get(str(pg), []))}
           for i, pg in enumerate(pages)]
    save_frames(item_id, out)
    return out


def extract(item_id: str, video: Path, on_progress=None) -> list[dict]:
    """Quét video -> chụp ảnh -> OCR -> lọc. Lưu vào data/frames/<id>/ và <id>.frames.json"""
    if not has_video(video):
        return []
    if on_progress:
        on_progress(5, "Quét cảnh video…")
    cands = detect_changes(video)
    d = frames_dir(item_id)
    frames = []
    tot = len(cands) or 1
    for idx, c in enumerate(cands, 1):
        dest = d / f"f_{c['t']:09d}.jpg"
        if grab(video, c["t_img"], dest):
            frames.append({"t": c["t"], "file": dest.name})
        if on_progress and (idx % 5 == 0 or idx == len(cands)):
            on_progress(10 + int(idx * 45 / tot), f"Cắt ảnh {idx}/{len(cands)}")
    if on_progress:
        on_progress(60, f"Đọc chữ OCR ({len(frames)} ảnh)…")
    texts = ocr([d / f["file"] for f in frames])
    if on_progress:
        on_progress(92, "Lọc ảnh trùng…")
    # Dòng xuất hiện ở >= 60% số ảnh (khi có >= 8 ảnh) = logo / watermark / tên người tham gia / thanh công cụ -> bỏ
    freq: dict[str, int] = {}
    for f in frames:
        for n in {_norm(ln["t"]) for ln in texts.get(str(d / f["file"]), [])}:
            freq[n] = freq.get(n, 0) + 1
    static = {n for n, c in freq.items() if len(frames) >= 8 and c >= 0.6 * len(frames)}
    out: list[dict] = []
    low: list[dict] = []
    for f in frames:
        good = [ln for ln in texts.get(str(d / f["file"]), []) if _good_line(ln) and _norm(ln["t"]) not in static]
        txt = "\n".join(ln["t"] for ln in good).strip()
        lines = _norm_lines(txt)
        f["ocr"] = txt
        if len(lines) < 2 or sum(len(x) for x in lines) < MIN_OCR_CHARS:
            # Có thể là biểu đồ/hình vẽ: để AI nhìn ảnh quyết định giữ hay bỏ (label), trừ ảnh gần giống nhau
            h = _dhash(np.asarray(Image.open(d / f["file"]).convert("L"))) if config.LLM_VISION_MODEL else 0
            if config.LLM_VISION_MODEL and not any(_ham(h, x["_h"]) <= 8 for x in low):
                low.append({**f, "low_text": True, "_h": h})
            else:
                (d / f["file"]).unlink(missing_ok=True)
            continue
        f["_lines"] = lines
        # Slide hiện thêm dòng: ảnh trước nằm trọn trong ảnh này -> thay bằng bản đầy đủ, giữ mốc thời gian đầu
        if out and f["t"] - out[-1]["t"] < MERGE_WINDOW_MS and _contained(out[-1]["_lines"], lines):
            prev = out.pop()
            (d / prev["file"]).unlink(missing_ok=True)
            f["t"] = prev["t"]
        # Trùng với ảnh đã có (quay lại slide cũ, hoặc chỉ thumbnail người nói thay đổi)
        elif any(_same(o["_lines"], lines) for o in out[-40:]):
            (d / f["file"]).unlink(missing_ok=True)
            continue
        out.append(f)
    for f in out:
        f.pop("_lines", None)
    # Giới hạn số ảnh / giờ
    dur_h = max(1.0, (media.probe_duration(video) or 3600) / 3600)
    out = _thin(out, int(config.MAX_FRAMES_PER_HOUR * dur_h), d)
    low = _thin(low, int(LOW_TEXT_PER_HOUR * dur_h), d)
    for f in low:
        f.pop("_h")
    out = sorted(out + low, key=lambda f: f["t"])
    log.info("%s: giữ %d ảnh có nội dung", item_id, len(out))
    save_frames(item_id, out)
    return out


def _excerpt(simple: dict, t: int, before: int = 30_000, after: int = 60_000, max_chars: int = 700) -> str:
    txt = " ".join(u["text"] for u in simple["utterances"] if u["e"] >= t - before and u["s"] <= t + after)
    return txt[:max_chars]


def _image_part(path: Path) -> dict:
    im = Image.open(path).convert("RGB")
    im.thumbnail((1280, 1280))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=80)
    return {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()}}


LABEL_PROMPT = (
    "Bạn xử lý ảnh chụp màn hình từ video cuộc họp/bài giảng/demo phần mềm, hoặc trang tài liệu. {sees} Với mỗi ảnh trả về: "
    "title (tiêu đề ngắn của slide/màn hình), "
    "kind (slide|screen|demo|document|chart|diagram|photo|code|web|other), "
    "summary (tiếng Việt, 1-2 câu: nội dung trên màn hình + ý nghĩa trong buổi{visual}), "
    "clean_text (CHỈ là chữ OCR đã sửa lỗi chính tả, giữ cấu trúc, markdown; "
    "TUYỆT ĐỐI KHÔNG thêm nội dung từ lời nói hay suy đoán; dòng không đọc được thì bỏ), "
    "keep (false nếu không phải nội dung được trình chiếu: chỉ có người/khán phòng, logo, chữ trên áo, biển hiệu nền, "
    "tên người tham gia, màn hình chờ, desktop trống, chữ OCR rác). "
    'Trả về JSON {{"frames": [{{"i":0, "title":..., "kind":..., "summary":..., "clean_text":..., "keep":true}}]}}')
BLIND = LABEL_PROMPT.format(visual="", sees=(
    "Bạn KHÔNG nhìn thấy ảnh, chỉ có chữ đọc được bằng OCR (có thể lỗi) và lời nói xung quanh thời điểm đó."))
SIGHTED = LABEL_PROMPT.format(
    sees="Bạn có ảnh gốc theo đúng thứ tự i, chữ OCR (có thể lỗi, hãy đối chiếu với ảnh) và lời nói xung quanh thời điểm đó.",
    visual="; nếu có biểu đồ, sơ đồ hoặc hình vẽ thì thêm 2-4 câu mô tả đúng những gì NHÌN THẤY: loại hình, trục, xu hướng, "
           "mức/số liệu đọc được, quan hệ giữa các phần; không đoán số liệu không thấy rõ")
OCR_LIMIT = 1500


def label(item_id: str, simple: dict, item: dict) -> list[dict]:
    """LLM đặt tiêu đề, loại, tóm tắt cho từng ảnh (nhìn ảnh + chữ OCR + lời nói xung quanh)."""
    frames = load_frames(item_id)
    todo = [f for f in frames if "title" not in f]
    if not todo:
        return frames
    from .recap import frame_label
    d = frames_dir(item_id)
    for i in range(0, len(todo), 8):
        batch = todo[i:i + 8]
        payload = [{"i": j, "time": frame_label(f), "ocr": f["ocr"][:OCR_LIMIT], "speech": _excerpt(simple, f["t"])}
                   for j, f in enumerate(batch)]
        text = f"Buổi: {item.get('title')}\n\n{json.dumps(payload, ensure_ascii=False)}"
        res: list = []
        for sighted in ((True, False) if config.LLM_VISION_MODEL else (False,)):
            try:
                content = [{"type": "text", "text": text}, *(_image_part(d / f["file"]) for f in batch)] if sighted else text
                res = aai.chat_json([{"role": "system", "content": SIGHTED if sighted else BLIND},
                                     {"role": "user", "content": content}],
                                    model=config.LLM_VISION_MODEL if sighted else aai.fast_model(),
                                    max_tokens=8000).get("frames", [])
                break
            except Exception as e:
                log.warning("Gắn nhãn ảnh lỗi (%s): %s", "nhìn ảnh" if sighted else "chỉ chữ", e)
        by_i = {r.get("i"): r for r in res if isinstance(r, dict)}
        for j, f in enumerate(batch):
            r = by_i.get(j, {})
            f["title"] = r.get("title") or ""
            f["kind"] = r.get("kind") or "other"
            f["summary"] = r.get("summary") or ""
            # LLM chỉ thấy OCR_LIMIT ký tự đầu: trang dài hơn giữ nguyên OCR để không mất chữ
            f["clean_text"] = f["ocr"] if len(f["ocr"]) > OCR_LIMIT else r.get("clean_text") or f["ocr"]
            low = f.pop("low_text", False)
            f["keep"] = bool(f.get("page")) or r.get("keep", not low) is not False
    final = []
    for f in frames:
        if f.get("keep", True):
            final.append(f)
        else:
            (d / f["file"]).unlink(missing_ok=True)
    save_frames(item_id, final)
    return final
