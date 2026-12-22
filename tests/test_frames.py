"""Kiểm thử tách ảnh từ video giả lập (cần chạy ngoài sandbox vì Apple Vision dùng GPU)."""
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
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PIL import Image, ImageDraw, ImageFont  # noqa: E402

from notetaker import frames, media  # noqa: E402

FB = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
FR = "/System/Library/Fonts/Supplemental/Arial.ttf"


def slide(path, title, bullets):
    img = Image.new("RGB", (1280, 720), (250, 250, 252))
    d = ImageDraw.Draw(img)
    d.text((60, 50), title, fill="black", font=ImageFont.truetype(FB, 56))
    for i, b in enumerate(bullets):
        d.text((80, 190 + i * 70), "• " + b, fill=(30, 30, 30), font=ImageFont.truetype(FR, 38))
    img.save(path)


slide(tmp / "s1a.png", "Kế hoạch doanh thu Quý 4", ["Mục tiêu: 12 tỷ đồng", "Kênh chính: TikTok Shop, Shopee"])
slide(tmp / "s1b.png", "Kế hoạch doanh thu Quý 4", ["Mục tiêu: 12 tỷ đồng", "Kênh chính: TikTok Shop, Shopee",
                                                     "Chốt ngân sách quảng cáo trước 20/12"])
slide(tmp / "s2.png", "Tuyển dụng đội Sales", ["Cần 5 nhân sự B2B", "Lương cứng 15 triệu + hoa hồng", "Onboard tháng 1"])

segs = [("s1a.png", 15), ("s1b.png", 12), ("s2.png", 15), (None, 15), ("s1a.png", 8)]
parts = []
for i, (img, dur) in enumerate(segs):
    out = tmp / f"seg{i}.mp4"
    src = ["-loop", "1", "-i", str(tmp / img)] if img else ["-f", "lavfi", "-i", "mandelbrot=s=1280x720"]
    subprocess.run([media.FFMPEG, "-y", "-loglevel", "error", *src, "-t", str(dur), "-r", "10", "-vf", "scale=1280:720,format=yuv420p",
                    "-c:v", "libx264", "-preset", "ultrafast", str(out)], check=True)
    parts.append(out)
lst = tmp / "list.txt"
lst.write_text("".join(f"file '{p}'\n" for p in parts))
video = tmp / "meeting.mp4"
subprocess.run([media.FFMPEG, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(video)], check=True)

res = [f for f in frames.extract("test_item", video) if not f.get("low_text")]  # ảnh ít chữ chờ AI xem (label)
for f in res:
    print(f["t"] // 1000, "s |", f["ocr"].replace("\n", " / ")[:120])
titles = [f["ocr"].split("\n")[0] for f in res]
assert len(res) == 2, f"kỳ vọng 2 ảnh, được {len(res)}"
assert "Kế hoạch" in titles[0] and "20/12" in res[0]["ocr"], "slide 1 phải là bản đầy đủ (có bullet thứ 3)"
assert "Tuyển dụng" in titles[1]
assert 0 <= res[0]["t"] <= 4000 and 26000 <= res[1]["t"] <= 33000, [f["t"] for f in res]
print("✓ tách ảnh OK:", json.dumps([f["file"] for f in res]))

# Giảng viên đi lại che một phần slide (trước đây cả đoạn này bị bỏ qua vì khung hình không bao giờ đứng yên)
parts = []
for i, img in enumerate(("s1b.png", "s2.png")):
    out = tmp / f"walk{i}.mp4"
    subprocess.run([media.FFMPEG, "-y", "-loglevel", "error", "-loop", "1", "-i", str(tmp / img), "-f", "lavfi", "-i", "color=c=brown:s=180x420",
                    "-filter_complex", "[0][1]overlay=x='860+200*sin(t*1.5)':y=300,format=yuv420p", "-t", "14", "-r", "10",
                    "-c:v", "libx264", "-preset", "ultrafast", str(out)], check=True)
    parts.append(out)
lst.write_text("".join(f"file '{p}'\n" for p in parts))
walk = tmp / "walk.mp4"
subprocess.run([media.FFMPEG, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(walk)], check=True)
res = frames.extract("walk", walk)
titles = [f["ocr"].split("\n")[0] for f in res]
assert len(res) == 2 and "Kế hoạch" in titles[0] and "Tuyển dụng" in titles[1], titles
print("✓ bắt slide khi giảng viên di chuyển")

# Biểu đồ không chữ: giữ lại chờ AI nhìn ảnh; AI không trả lời được thì bỏ
chart = Image.new("RGB", (1280, 720), "white")
d = ImageDraw.Draw(chart)
for i, h in enumerate((120, 300, 520, 200)):
    d.rectangle((150 + i * 260, 680 - h, 330 + i * 260, 680), fill=("red", "green", "blue", "orange")[i])
chart.save(tmp / "chart.png")
subprocess.run([media.FFMPEG, "-y", "-loglevel", "error", "-loop", "1", "-i", str(tmp / "chart.png"), "-t", "8", "-r", "10",
                "-pix_fmt", "yuv420p", str(tmp / "chart.mp4")], check=True)
seen = []


def fake_llm(msgs, **kw):
    seen.append(msgs[1]["content"])
    return {"frames": [{"i": 0, "title": "Biểu đồ cột", "kind": "chart", "summary": "Bốn cột, cột xanh dương cao nhất", "keep": True}]}


frames.aai.chat_json = fake_llm
silent = {"utterances": []}
assert [f.get("low_text") for f in frames.extract("chart", tmp / "chart.mp4")] == [True]
got = frames.label("chart", silent, {"title": "x"})
assert got[0]["title"] == "Biểu đồ cột" and "low_text" not in got[0]
assert any(p["type"] == "image_url" for p in seen[0]), "phải gửi kèm ảnh"
frames.extract("chart", tmp / "chart.mp4")
frames.aai.chat_json = lambda *a, **k: {"frames": []}
assert frames.label("chart", silent, {"title": "x"}) == [] and not list(frames.frames_dir("chart").glob("*.jpg"))
print("✓ biểu đồ ít chữ do AI nhìn ảnh quyết định")

# PDF nhiều trang + thư mục ảnh
Image.open(tmp / "s1b.png").save(tmp / "deck.pdf", save_all=True, append_images=[Image.open(tmp / "s2.png")])
res = frames.from_document("pdf", tmp / "deck.pdf")
assert [f["page"] for f in res] == [1, 2] and "20/12" in res[0]["ocr"] and "Tuyển dụng" in res[1]["ocr"], res
album = tmp / "album"
album.mkdir()
for n in ("s1b.png", "s2.png"):
    (album / n).write_bytes((tmp / n).read_bytes())
assert len(frames.from_document("album", album)) == 2
(tmp / "hong.pdf").write_bytes(b"khong phai pdf")
try:
    frames.from_document("hong", tmp / "hong.pdf")
    raise AssertionError("PDF hỏng phải báo lỗi")
except RuntimeError as e:
    assert "Không đọc được PDF" in str(e), e
print("✓ PDF và ảnh rời")

# Ghi họp có quay màn hình: slide lấy từ screen.mp4, xong thì xóa bản quay
import shutil  # noqa: E402

from notetaker import aai, db, pipeline  # noqa: E402

rec = tmp / "rec"
rec.mkdir()
shutil.copy(walk, rec / "screen.mp4")
subprocess.run([media.FFMPEG, "-y", "-loglevel", "error", "-f", "lavfi", "-i", "sine=d=3", str(rec / "meeting.ogg")], check=True)
aai.upload = lambda p: "url"
it = db.upsert_item("r_1", title="Họp", source_type="recording", source=str(rec / "meeting.ogg"), meta={"rec_dir": str(rec)})
assert pipeline._get_audio_url(it) == "url" and len(frames.load_frames("r_1")) == 2 and not (rec / "screen.mp4").exists()
print("✓ slide từ cuộc họp ghi trên máy")
