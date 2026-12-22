"""Kiểm thử offline (không gọi API): ffmpeg, transcript -> markdown, FTS, trộn audio, web endpoints."""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

tmp = Path(tempfile.mkdtemp())
os.environ["DATA_DIR"] = str(tmp / "data")
os.environ["KB_DIR"] = str(tmp / "kb")
os.environ["NOTETAKER_ENV_FILE"] = str(tmp / ".env")  # không đọc .env thật
os.environ["ASSEMBLYAI_API_KEY"] = "test"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from notetaker import aai, db, kb, media, recap, recorder  # noqa: E402

# 1. ffmpeg chuẩn bị audio
src = tmp / "a.mp4"
subprocess.run([media.FFMPEG, "-y", "-loglevel", "error", "-f", "lavfi", "-i", "sine=f=440:d=3", "-f", "lavfi",
                "-i", "color=c=black:s=64x64:d=3", "-shortest", str(src)], check=True)
out = media.prepare_audio(src, tmp / "a.ogg")
assert out.exists() and media.probe_duration(out) > 2.5, "prepare_audio"
assert src in media.find_media(tmp)
print("✓ ffmpeg")

# 2. transcript giả lập -> recap (LLM mock) -> markdown + FTS
fake = {"id": "t1", "language_code": "vi", "audio_duration": 120, "utterances": [
    {"speaker": "A", "start": 0, "end": 5000, "text": "Chào mọi người, hôm nay mình bàn về chiến lược giá cho sản phẩm mới."},
    {"speaker": "B", "start": 5000, "end": 12000, "text": "Em đề xuất giảm giá 20% trong tháng đầu, rồi review KPI vào thứ Sáu."},
    {"speaker": "A", "start": 12000, "end": 20000, "text": "Ok chốt vậy. Minh phụ trách landing page, deadline thứ Hai."},
]}
simple = recap.simplify(fake)
db.upsert_item("yt_abc", title="Họp sale", source_type="youtube", source="https://www.youtube.com/watch?v=abc",
               collection="Anh X", recorded_at="2026-12-15", status="transcribing", duration=120, transcript_id="t1")
recap.save_transcript("yt_abc", simple)
aai.chat = lambda msgs, **kw: json.dumps({
    "title": "Chiến lược giá sản phẩm mới", "tldr": "Chốt giảm giá 20% tháng đầu.", "summary": "- Bàn chiến lược giá",
    "speakers": {"A": "Trưởng nhóm", "B": ""}, "key_points": ["Giảm giá 20%"], "decisions": ["Giảm 20% tháng đầu"],
    "action_items": [{"owner": "Minh", "task": "Làm landing page", "due": "thứ Hai"}],
    "topics": [{"title": "Giá", "start": "00:05", "summary": "..."}],
    "highlights": [{"time": "00:12", "speaker": "A", "quote": "Ok chốt vậy."}], "open_questions": [], "tags": ["sale", "pricing"]})
it = recap.finalize("yt_abc")
note = Path(it["note_path"]).read_text()
assert it["status"] == "done" and "Chiến lược giá" in note and "t=12s" in note and "Người nói A" in note and "**Trưởng nhóm:**" not in note, note[:800]  # tên AI đoán không tự điền
print("✓ recap + markdown:", it["note_path"])

res = kb.search("chien luoc gia")  # không dấu vẫn ra
assert res and res[0]["item_id"] == "yt_abc", res
assert kb.search("landing page", collection="Anh X")
assert not kb.search("landing page", collection="Khác")
print("✓ FTS (có/không dấu, lọc bộ sưu tập)")

aai.chat = lambda msgs, **kw: '{"queries": ["giảm giá", "pricing"]}' if "truy vấn" in msgs[0]["content"] else "Giảm 20% [1]"
ans = kb.ask("Chốt giá thế nào?")
assert ans["sources"] and ans["answer"].startswith("Giảm"), ans
print("✓ ask")

# đổi tên người nói -> cập nhật note & chunk
db.upsert_item("yt_abc", speakers={"B": "Lan"})
it = recap.finalize("yt_abc", regenerate_recap=False)
assert "**Lan:**" in Path(it["note_path"]).read_text()
assert kb.search("Lan")
print("✓ đổi tên người nói")

# 3. trộn 2 kênh ghi âm
rd = tmp / "rec"
rd.mkdir()
for name, f in (("system.m4a", 300), ("mic.m4a", 600)):
    subprocess.run([media.FFMPEG, "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"sine=f={f}:d=2", "-c:a", "aac",
                    str(rd / name)], check=True)
(rd / "meta.json").write_text(json.dumps({"tracks": [{"file": "system.m4a", "offset_ms": 0},
                                                     {"file": "mic.m4a", "offset_ms": 500}]}))
mixed = recorder.mix_tracks(rd)
assert 2.3 < media.probe_duration(mixed) < 2.8, media.probe_duration(mixed)
print("✓ trộn audio")

# 4. web
from fastapi.testclient import TestClient  # noqa: E402

from notetaker.web import app  # noqa: E402

c = TestClient(app)
assert c.get("/").status_code == 200
assert c.get("/api/items").json()[0]["id"] == "yt_abc"
d = c.get("/api/items/yt_abc").json()
assert d["speaker_names"]["B"] == "Lan" and len(d["utterances"]) == 3
assert c.get("/api/search", params={"q": "KPI"}).json()
assert c.get("/api/collections").json()[0]["name"] == "Anh X"
print("✓ web API")

from notetaker.live import _is_echo  # noqa: E402

# Real replies that reuse the other side's words must survive
for mic, sys_ in [("Em thấy cũng được anh ạ", "Anh thấy cái này có được không em"),
                  ("Vâng", "Ok vậy thì vâng, mình chốt như thế nhé"),
                  ("Yes I think we should ship it", "Do you think we should ship it this week"),
                  ("Thì em nghĩ là không có vấn đề gì", "Còn phần backend thì sao, có vấn đề gì không"),
                  ("Em sẽ gửi báo cáo cho anh vào thứ sáu", "Em gửi báo cáo cho anh trước thứ sáu nhé")]:
    assert not _is_echo(mic, [sys_]), mic
# Near-verbatim bleed (one ASR slip) is dropped
assert _is_echo("doanh thu quý này tăng mười phần trăm", ["Doanh thu quý này tăng mười phần trăm so với quý trước"])
assert _is_echo("doanh thu quý này tang mười phần trăm so với", ["Doanh thu quý này tăng mười phần trăm so với quý trước"])
print("✓ lọc tiếng vọng chép lời trực tiếp")

# Collection rename / merge / create-with-items / delete must move the Markdown note too
note_of = lambda: Path(db.get_item("yt_abc")["note_path"])  # noqa: E731
before = note_of()
assert c.patch("/api/collections/Anh%20X", json={"name": "Khách B"}).status_code == 200
assert note_of().parent.name == "khach-b" and 'collection: "Khách B"' in note_of().read_text()
assert not before.exists() and not before.parent.exists()  # emptied folder is removed
c.post("/api/collections", json={"name": "Anh X"})
c.patch("/api/collections/Kh%C3%A1ch%20B", json={"name": "Anh X"})  # merge back
assert note_of() == before and before.exists()
assert c.post("/api/collections", json={"name": "Tạm", "item_ids": ["yt_abc", "nope"]}).json()["assigned"] == 1
assert note_of().parent.name == "tam"
c.delete("/api/collections/T%E1%BA%A1m")
assert db.get_item("yt_abc")["collection"] == "" and note_of().parent.name != "tam" and note_of().exists()
c.patch("/api/items/yt_abc", json={"collection": "Anh X"})
assert note_of() == before
print("✓ đổi tên / gộp / xoá bộ sưu tập chuyển cả tệp ghi chú")
print("TẤT CẢ OK")

# --- Chuyển kho lưu trữ (vd sang Google Drive) và bỏ ảnh trùng
from notetaker import config, frames, storage  # noqa: E402

config.ENV_FILE = tmp / ".env"  # không đụng tới .env thật

it = db.get_item("yt_abc")
note_old = Path(it["note_path"])
fdir = frames.frames_dir("yt_abc")
fdir.mkdir(parents=True, exist_ok=True)
adir = note_old.parent / "assets" / note_old.stem
adir.mkdir(parents=True, exist_ok=True)
for d in (fdir, adir):
    (d / "f_000001000.jpg").write_bytes(b"x" * 100)
assert storage.dedupe_frames() == 100 and not (fdir / "f_000001000.jpg").exists()
dest = tmp / "GoogleDrive" / "Notetaker"
r = storage.move_storage(dest)
it = db.get_item("yt_abc")
assert Path(it["note_path"]).exists() and str(dest / "kb") in it["note_path"], it["note_path"]
assert (dest / "kb" / note_old.parent.name / "assets" / note_old.stem / "f_000001000.jpg").exists()
assert not note_old.exists() and f"KB_DIR={dest.resolve() / 'kb'}" in config.ENV_FILE.read_text()
print("✓ chuyển kho lưu trữ, bỏ ảnh trùng")

# --- Cài đặt AssemblyAI trên giao diện + đọc kết quả thực thể / tên AssemblyAI đoán
from notetaker import settings  # noqa: E402

settings.save({"redact_pii": True, "pii_policies": ["phone_number", "person_name"], "aai_speaker_id": True})
pp = settings.transcript_params()
assert pp["redact_pii_policies"] == ["phone_number"] and pp["entity_detection"] and "speech_understanding" in pp, pp
simple = recap.simplify({"id": "t", "utterances": [{"speaker": "Linh", "start": 0, "end": 2000, "text": "Em là Linh", "words": []}],
                         "speech_understanding": {"response": {"speaker_identification": {"mapping": {"A": "Linh"}}}},
                         "entities": [{"entity_type": "location", "text": "Hà Nội", "start": 500}], "redact_pii": True})
assert simple["utterances"][0]["spk"] == "A" and simple["aai_speakers"] == {"A": "Linh"}
assert simple["entities"] == [{"type": "location", "text": "Hà Nội", "s": 500}] and simple["pii_redacted"]
print("✓ cài đặt AssemblyAI, thực thể, tên AssemblyAI đoán chỉ là gợi ý")

# --- Nhập khóa API AssemblyAI trên giao diện: lưu vào tệp cấu hình, dùng ngay không cần khởi động lại
import requests as _rq  # noqa: E402

from notetaker import aai  # noqa: E402


class _R:
    def __init__(self, code):
        self.status_code = code


_get = _rq.get
_rq.get = lambda *a, **k: _R(401)
assert c.post("/api/settings/api-key", json={"key": "sai_khoa_0123456789abcdef"}).status_code == 400
assert c.post("/api/settings/api-key", json={"key": "ngắn"}).status_code == 400
_rq.get = lambda *a, **k: _R(200)
r = c.post("/api/settings/api-key", json={"key": " moi0123456789abcdefWXYZ "}).json()
_rq.get = _get
assert r["api_key"]["set"] and r["api_key"]["masked"].endswith("WXYZ"), r
assert "ASSEMBLYAI_API_KEY=moi0123456789abcdefWXYZ" in config.ENV_FILE.read_text()
assert aai._headers()["Authorization"] == "moi0123456789abcdefWXYZ"
assert c.get("/api/settings").json()["api_key"]["masked"].endswith("WXYZ")
assert not config.BUNDLED and config.APP_HOME == config.ROOT and config.bundled_bin("ffmpeg") is None
print("✓ nhập khóa API trên giao diện, áp dụng ngay")

# --- Buổi nhiều slide: tóm tắt phải nhận đủ mọi ảnh, kể cả ảnh cuối
many = [{"t": i * 1000, "title": f"Slide {i}", "summary": "s" * 300, "clean_text": "x" * 1500} for i in range(400)]
txt = recap.screen_text(many)
assert len(txt) < 105_000 and all(f"Slide {i}\n" in txt for i in range(400)), len(txt)

# --- Tài liệu (PDF/ảnh): không gọi chép lời, ghi chú theo trang, tìm kiếm ra số trang
from notetaker import pipeline  # noqa: E402

aai.submit = None  # gọi tới là lỗi
aai.chat_json = lambda msgs, **kw: {"title": "Bộ slide", "tldr": "t", "type": "lecture",
                                    "frames": [{"i": 0, "title": "Trang bìa", "summary": "Biểu đồ tăng"}]}
frames.from_document = lambda item_id, src, on_progress=None: frames.save_frames(
    item_id, [{"t": i * 1000, "page": i + 1, "file": f"p_{i + 1:04d}.jpg", "ocr": f"nội dung zebra{i}"} for i in range(2)])
pdf = tmp / "deck.pdf"
pdf.write_bytes(b"%PDF")
e = pipeline.scan(str(pdf))[0]
assert e["source_type"] == "document" and pipeline.scan(str(tmp / "deck.pdf"))[0]["duration"] == 0
db.upsert_item(e["item_id"], title=e["title"], source_type="document", source=e["source"], status="queued")
it = pipeline.process(e["item_id"])
note = Path(it["note_path"]).read_text()
assert it["status"] == "done" and it["recap"]["type"] == "document" and "Trang 2" in note and "## Transcript" not in note, note
assert kb.search("zebra1")[0]["ts"] == "Trang 2"
queued = []
pipeline.submit = lambda item_id, priority=False: queued.append(item_id)
r = c.post("/api/upload", files=[("files", (f"{n}.png", n.encode())) for n in ("a", "b")])
assert r.json()["added"] == 1 and len(queued) == 1 and len(list(Path(db.get_item(queued[0])["source"]).iterdir())) == 2
print("✓ slide không bị cắt khỏi tóm tắt, nhập PDF/ảnh")
