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

c = TestClient(app, base_url="http://127.0.0.1:8765")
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

# --- Mô hình chép lời: tên đã bị ngừng tự chuyển sang mô hình mới, luôn bỏ từ đệm
assert config.speech_models("universal-3-pro,universal-2") == ["assemblyai-stt-3-7", "universal-2"]
assert config.speech_models("universal-3-5-pro, assemblyai-stt-3-7") == ["assemblyai-stt-3-7"]
assert config.speech_models("universal-2") == ["universal-2"] and config.SPEECH_MODELS[0] == "assemblyai-stt-3-7"
sent = []
real_request = aai._request
aai._request = lambda method, url, **kw: sent.append(kw["json"]) or type("R", (), {"status_code": 200, "json": lambda self: {"id": "t9"}})()
assert aai.submit("mock://a") == "t9" and sent[0]["disfluencies"] is False, sent
assert sent[0]["speech_models"] == ["assemblyai-stt-3-7", "universal-2"] and sent[0]["language_detection"] is True, sent
aai._request = real_request
assert recap.simplify({"id": "t9", "speech_model_used": "assemblyai-stt-3-7", "text": "a", "utterances": []})["speech_model"] == "assemblyai-stt-3-7"
print("✓ mô hình chép lời mới, bỏ từ đệm, ghi lại mô hình đã dùng")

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

# --- Sửa bản chép lời: sửa một câu, thay mọi chỗ giống vậy, nhớ từ đúng cho lần chép lời sau
db.upsert_item("f_edit", title="Ra mắt", source_type="file", source="/x", status="done", recap={
    "title": "Ra mắt khóa Beta", "tldr": "Hai khóa Beta và Gamma.", "summary": "Người nói B gửi tài liệu Beta.",
    "action_items": [{"owner": "Người nói B", "task": "Gửi tài liệu khóa beta"}],
    "highlights": [{"time": "00:01", "speaker": "B", "quote": "Beta có lộ trình mới"}]})
recap.save_transcript("f_edit", {"utterances": [
    {"s": 0, "e": 1000, "spk": "A", "text": "Sáng nay Beta với nhóm chốt kịp ngày 10 tháng 3."},
    {"s": 1000, "e": 2000, "spk": "B", "text": "Beta có lộ trình mới, beta, còn Betamax thì không."},
    {"s": 2000, "e": 3000, "spk": "A", "text": "Sản phẩm Gamma"}]})
assert recap.edit_diff("a b c", "a x y c") == ("b", "x y") and recap.edit_diff("nói Beta, rồi", "nói DELTA, rồi") == ("Beta", "DELTA")
assert recap.edit_diff("a b", "a b") is None and recap.edit_diff("có DELTA", "có DELTA 2") is None
assert recap.edit_diff("a b c d e f g", "a 1 2 3 4 5 6 7 g") is None  # viết lại cả câu thì không phải sửa một từ
r = c.patch("/api/items/f_edit/utterances/0", json={"text": " Sáng nay DELTA với nhóm  chốt kịp ngày 10 tháng 3. "}).json()
assert r["text"].startswith("Sáng nay DELTA với nhóm chốt") and r["change"] == {"find": "Beta", "replace": "DELTA", "others": 2}, r
assert c.patch("/api/items/f_edit/utterances/2", json={"text": "Sản phẩm Gamma mới"}).json()["change"] is None
assert c.patch("/api/items/f_edit/utterances/9", json={"text": "x"}).status_code == 404
assert c.patch("/api/items/f_edit/utterances/2", json={"text": "  "}).status_code == 400
r = c.post("/api/items/f_edit/replace", json={"find": "beta", "replace": "DELTA"}).json()
assert r["replaced"] == 2 and r["remembered"], r
d = c.get("/api/items/f_edit").json()
assert d["utterances"][1]["text"] == "DELTA có lộ trình mới, DELTA, còn Betamax thì không.", d["utterances"]
rc = d["recap"]
assert rc["title"] == "Ra mắt khóa DELTA" and rc["action_items"][0]["task"] == "Gửi tài liệu khóa DELTA" and rc["highlights"][0]["speaker"] == "B", rc
assert "Beta " not in d["markdown"] and "DELTA có lộ trình" in d["markdown"] and kb.search("DELTA")[0]["item_id"] == "f_edit"
assert settings.load()["keyterms"] == ["DELTA"] and "DELTA" in settings.keyterms()
assert c.post("/api/items/f_edit/replace", json={"find": "DELTA", "replace": "DELTA 2"}).status_code == 400
assert not c.post("/api/items/f_edit/replace", json={"find": "delta", "replace": "DELTA"}).json()["remembered"]  # đã nhớ rồi
terms = c.post("/api/settings", json={"keyterms": ["Gamma", " gamma ", "", "một hai ba bốn năm sáu bảy"]}).json()["settings"]["keyterms"]
assert terms == ["Gamma"], terms
print("✓ sửa câu, thay tất cả, nhớ từ đúng")

# --- Đổi tên người nói: tóm tắt đang ghi "Người nói B" đổi theo
c.post("/api/items/f_edit/speakers", json={"speakers": {"B": "Chị Lan"}})
rc = c.get("/api/items/f_edit").json()["recap"]
assert rc["action_items"][0]["owner"] == "Chị Lan" and rc["summary"] == "Chị Lan gửi tài liệu DELTA.", rc
c.post("/api/items/f_edit/speakers", json={"speakers": {"B": "Lan"}})
rc = c.get("/api/items/f_edit").json()["recap"]
assert rc["action_items"][0]["owner"] == "Lan" and rc["summary"].startswith("Chị Lan"), rc
print("✓ đổi tên người nói cập nhật tóm tắt")

# --- Ghi âm dài bị tách nhiều tệp: gộp thành một buổi, một bản chép lời
p1, p2 = tmp / "phan1.wav", tmp / "phan2.m4a"
subprocess.run([media.FFMPEG, "-y", "-loglevel", "error", "-f", "lavfi", "-i", "sine=f=300:d=2:r=8000", str(p1)], check=True)
subprocess.run([media.FFMPEG, "-y", "-loglevel", "error", "-f", "lavfi", "-i", "sine=f=600:d=3:r=44100", "-ac", "2", "-c:a", "aac",
                str(p2)], check=True)
queued.clear()
r = c.post("/api/upload", data={"merge": "true", "title": "Buổi dài"},
           files=[("files", (p.name, p.read_bytes())) for p in (p2, p1)] + [("files", ("ghi-chu.pdf", b"%PDF-khac"))])
assert r.json()["added"] == 2 and len(queued) == 2, r.json()
merged = next(i for i in map(db.get_item, queued) if (i.get("meta") or {}).get("parts"))
assert merged["title"] == "Buổi dài" and [Path(p).name for p in merged["meta"]["parts"]] == ["01_phan2.m4a", "02_phan1.wav"], merged
aai.upload = lambda path: f"mock://{path.name}"
assert pipeline._get_audio_url(merged) == f"mock://{merged['id']}.ogg"
assert 4.8 < db.get_item(merged["id"])["duration"] < 5.3, db.get_item(merged["id"])["duration"]
queued.clear()
r = c.post("/api/upload", files=[("files", (p.name, p.read_bytes())) for p in (p1, p2)])
assert r.json()["added"] == 2 and all(not (db.get_item(i).get("meta") or {}).get("parts") for i in queued)
print("✓ gộp nhiều tệp ghi âm thành một buổi")

# --- Báo có bản mới: đọc latest.json, so phiên bản, tắt được trong Cài đặt, mất mạng không làm hỏng gì
from notetaker import updates  # noqa: E402


class _Resp:
    def __init__(self, data, code=200):
        self.data, self.status_code = data, code

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")

    def json(self):
        return self.data


assert updates.is_newer("0.10.0", "0.9.9") and updates.is_newer("v1.0", "0.9") and updates.is_newer("0.3.1", "0.3")
assert not updates.is_newer("0.3.0", "0.3.0") and not updates.is_newer("0.2.9", "0.3.0") and not updates.is_newer("rác", "0.3.0")
config.VERSION, calls = "0.3.0", []
newer = {"version": "0.4.0", "url": "https://notetaker.trustsoft.stream/Meeting-Notetaker-0.4.0.dmg",
         "notes": {"vi": "Mới", "en": "New"}, "published_at": "2027-01-10"}
updates.requests.get = lambda url, **kw: calls.append(url) or _Resp(newer)
u = c.get("/api/update").json()
assert u["available"] and u["latest"] == "0.4.0" and u["current"] == "0.3.0" and u["url"].endswith("0.4.0.dmg") and u["notes"]["vi"] == "Mới", u
assert c.get("/api/update").json()["available"] and calls == [config.UPDATE_URL]  # lần hai dùng bộ đệm
updates.requests.get = lambda url, **kw: _Resp({**newer, "version": "0.3.0"})
assert not c.get("/api/update", params={"force": 1}).json()["available"]
updates.requests.get = lambda url, **kw: _Resp({**newer, "url": "http://khong-an-toan/x.dmg"})
u = c.get("/api/update", params={"force": 1}).json()
assert not u["available"] and u["error"] and not u["checked"], u
updates.requests.get = lambda url, **kw: _Resp({}, 503)
assert not c.get("/api/update", params={"force": 1}).json()["available"]
updates.requests.get = lambda url, **kw: calls.append("tắt") or _Resp(newer)
c.post("/api/settings", json={"check_updates": False})
assert not c.get("/api/update").json()["checked"] and "tắt" not in calls  # đã tắt thì không gọi mạng
assert c.get("/api/update", params={"force": 1}).json()["available"]      # bấm "kiểm tra ngay" vẫn chạy
c.post("/api/settings", json={"check_updates": True, "skipped_update": "9.9.9 "})
updates.requests.get = lambda url, **kw: _Resp(newer)
u = c.get("/api/update", params={"force": 1}).json()
assert u["available"] and u["skipped"] == (u["latest"] == "9.9.9") and u["release_url"].endswith(f"/releases/tag/v{u['latest']}"), u
c.post("/api/settings", json={"skipped_update": u["latest"]})
assert c.get("/api/update").json()["skipped"]                                # bỏ qua đúng bản này
updates.requests.get = lambda url, **kw: _Resp({**newer, "version": "99.0.0"})
u = c.get("/api/update", params={"force": 1}).json()
assert u["available"] and not u["skipped"], u                                # bản mới hơn thì báo lại
c.post("/api/settings", json={"check_updates": False, "skipped_update": ""})
ab = c.get("/api/about").json()
assert ab["bug_url"].endswith("/issues/new?template=bug_report.yml") and ab["releases_url"].endswith("/releases"), ab
assert ab["version"] == "0.3.0" and ab["license"] == "MIT" and "Tuannodev" in ab["copyright"] and not ab["check_updates"], ab
assert ab["repo"].startswith("https://github.com/") and (config.ROOT / "LICENSE").read_text().startswith("MIT License")
print("✓ báo bản mới, tắt được, giới thiệu và giấy phép")

# --- Ngày của video YouTube: livestream lên lịch trước lấy ngày phát, không lấy ngày tạo trang
import datetime as _dt  # noqa: E402

aired = _dt.datetime(2026, 5, 20, 19, 7)
assert media.youtube_date({"upload_date": "20260511", "release_date": "20260520", "release_timestamp": aired.timestamp()}) == "2026-05-20"
assert media.youtube_date({"upload_date": "20260511", "release_date": "20260520"}) == "2026-05-20"
assert media.youtube_date({"upload_date": "20260511", "release_timestamp": None}) == "2026-05-11"   # video thường, tệp .json cũ
early = _dt.datetime(2026, 5, 20, 0, 30)                                                             # 0h30 giờ máy vẫn là ngày 20
assert media.youtube_date({"release_date": "20260519", "release_timestamp": early.timestamp()}) == "2026-05-20"
assert media.youtube_date({}) is None
print("✓ ngày livestream theo lúc phát")

# --- Máy chủ cục bộ chỉ nhận yêu cầu từ chính giao diện của nó
from notetaker import guard, web  # noqa: E402

assert c.get("/api/status").status_code == 200
assert c.get("/api/status", headers={"Host": "localhost:8765"}).status_code == 200
assert c.get("/api/status", headers={"Host": "attacker.example:8765"}).status_code == 403            # DNS rebinding
assert c.get("/api/status", headers={"Host": "127.0.0.1.attacker.example"}).status_code == 403
assert c.post("/api/retry-errors", headers={"Origin": "https://attacker.example"}).status_code == 403  # CSRF
assert c.post("/api/retry-errors", headers={"Origin": "null"}).status_code == 403
assert c.post("/api/retry-errors", headers={"Origin": "http://127.0.0.1:9999"}).status_code == 403      # cổng khác = nguồn khác
assert c.post("/api/retry-errors", headers={"Origin": "http://127.0.0.1:8765"}).status_code == 200
assert c.get("/api/items", headers={"Sec-Fetch-Site": "cross-site"}).status_code == 403
assert c.get("/api/items", headers={"Sec-Fetch-Site": "same-site"}).status_code == 403
assert c.get("/", headers={"Sec-Fetch-Site": "cross-site"}).status_code == 200                          # mở trang từ liên kết ngoài vẫn được
r = c.post("/api/upload", files={"files": ("x.txt", b"abc", "text/plain")}, headers={"Origin": "https://attacker.example"})
assert r.status_code == 403
assert guard.refusal("/api/items/../frames/x.jpg", {"host": "127.0.0.1:8765"}) == (404, "Not Found")
assert guard.refusal("/api/items/a.b/frames/x.jpg", {"host": "127.0.0.1:8765"}) == (404, "Not Found")
assert guard.refusal("/static/../config.env", {"host": "127.0.0.1:8765"}) == (404, "Not Found")
assert guard.refusal("/api/items/yt_AbC-dEf_123/frames/x.jpg", {"host": "[::1]:8765"}) is None
(config.DATA_DIR / "frames").mkdir(exist_ok=True)
(config.DATA_DIR / "bi-mat.txt").write_text("x")
kept = sorted(p.name for p in config.DATA_DIR.iterdir())
assert c.get("/api/items/%2e%2e/frames/bi-mat.txt").status_code == 404                                 # không đọc được tệp ngoài thư mục ảnh
assert c.delete("/api/items/%2e%2e").status_code == 404
web._delete_item("..")                                                                                 # gọi thẳng cũng không xóa gì
assert sorted(p.name for p in config.DATA_DIR.iterdir()) == kept
(config.DATA_DIR / "bi-mat.txt").unlink()
assert web._upload_name("../../x.mp3") == ".._.._x.mp3" and web._upload_name("..") == "file" and web._upload_name(None) == "file"
h = c.get("/api/status").headers
assert h["x-content-type-options"] == "nosniff" and h["x-frame-options"] == "DENY" and h["cross-origin-resource-policy"] == "same-origin"
assert c.get("/docs").status_code == 404 and c.get("/openapi.json").status_code == 404
print("✓ máy chủ cục bộ từ chối nguồn lạ, đường dẫn '..' và tên tệp xấu")
