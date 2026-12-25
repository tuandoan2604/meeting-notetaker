"""Kiểm thử luồng: dán đường dẫn -> quét -> chọn -> chạy (không gọi API AssemblyAI)."""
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

from fastapi.testclient import TestClient  # noqa: E402

from notetaker import media, pipeline  # noqa: E402
from notetaker.web import app  # noqa: E402

# Thư mục giả: 2 video ở thư mục con, 1 mp3, 1 file rác
root = tmp / "Khoa hoc ABC"
(root / "Buoi 1").mkdir(parents=True)
(root / "Buoi 2").mkdir()
for p, src in ((root / "Buoi 1" / "a.mp4", "sine=f=300:d=2"), (root / "Buoi 2" / "b.mov", "sine=f=400:d=2"),
               (root / "c.mp3", "sine=f=500:d=2")):
    subprocess.run([media.FFMPEG, "-y", "-loglevel", "error", "-f", "lavfi", "-i", src, str(p)], check=True)
(root / "ghi-chu.txt").write_text("x")

submitted = []
pipeline.submit = lambda iid: submitted.append(iid)  # không chạy thật

c = TestClient(app, base_url="http://127.0.0.1:8765")
r = c.post("/api/scan", json={"source": f'"{root}"'}).json()  # có cả dấu nháy như khi kéo thả từ Finder
assert len(r["items"]) == 3, r
assert r["collection"] == "Khoa hoc ABC"
assert {i["folder"] for i in r["items"]} == {"Buoi 1", "Buoi 2", ""}
print("✓ quét thư mục:", [i["title"] for i in r["items"]])

ids = [i["item_id"] for i in r["items"]][:2]
out = c.post("/api/run", json={"scan_id": r["scan_id"], "item_ids": ids, "collection": "KH ABC"}).json()
assert out["added"] == 2 and len(submitted) == 2
items = c.get("/api/items").json()
assert {i["collection"] for i in items} == {"KH ABC"} and all(i["status"] == "queued" for i in items)
print("✓ chạy 2/3 mục đã chọn")

r2 = c.post("/api/scan", json={"source": str(root)}).json()
st = {i["item_id"]: i["status"] for i in r2["items"]}
assert sum(1 for v in st.values() if v == "queued") == 2
print("✓ quét lại thấy trạng thái mục đã chạy")

bad = c.post("/api/scan", json={"source": "/khong/ton/tai"}).json()
assert bad["errors"] and not bad["items"]
priv = c.post("/api/scan", json={"source": "https://drive.google.com/drive/folders/1AbCdEfGhIjKlMnOpQrStUvWxYz012345"}).json()
print("Drive riêng tư ->", (priv["errors"] or ["(không có mạng)"])[0][:90])
print("TẤT CẢ OK")

# --- Drive riêng tư: cần đăng nhập -> API báo needs_login, không lộ lỗi khó hiểu
from notetaker import gdrive_public  # noqa: E402


def _private(*a, **k):
    raise gdrive_public.DrivePrivate(gdrive_public.PRIVATE_HELP)


gdrive_public.list_folder = _private
r3 = c.post("/api/scan", json={"source": "https://drive.google.com/drive/folders/1AbCdEfGhIjKlMnOpQrStUvWxYz012345"}).json()
assert r3["needs_login"] is True and not r3["items"], r3
assert c.get("/api/google/status").json()["browser"] is None
assert c.post("/api/google/connect", json={"browser": "nope"}).status_code == 400
assert c.get("/api/google/profiles?browser=nope").status_code == 400
assert isinstance(c.get("/api/google/profiles?browser=safari").json()["profiles"], list)
print("✓ Drive riêng tư -> needs_login, trình duyệt không hợp lệ bị từ chối")

# --- Ngắt kết nối khi còn tệp Drive đang chờ: giữ phiên đến khi tải xong; kết nối lại tự thử lại tệp lỗi
from notetaker import db  # noqa: E402

gdrive_public.BROWSER_FILE.write_text('{"browser": "chrome", "profile": "Default", "email": "a@b.c"}')
db.upsert_item("g_wait", title="cho tai", source_type="gdrive", source="x", status="queued", meta={"public": True})
r = c.post("/api/google/disconnect", json={}).json()
assert r == {"disconnected": False, "pending": 1}, r
assert c.get("/api/google/status").json()["connection"]["disconnect_pending"] is True
db.upsert_item("g_wait", status="done")
gdrive_public.finish_pending_disconnect(pipeline.active_drive_count())
assert c.get("/api/google/status").json()["connection"] is None
print("✓ ngắt kết nối sau khi tải xong")

db.upsert_item("g_err", title="loi", source_type="gdrive", source="x", status="error", error=gdrive_public.FILE_HELP)
db.upsert_item("g_err2", title="loi khac", source_type="gdrive", source="x", status="error", error="ffmpeg lỗi")
gdrive_public.connect_browser = lambda b, p=None: 5
submitted.clear()
r = c.post("/api/google/connect", json={"browser": "chrome"}).json()
assert r["retried"] == 1 and submitted == ["g_err"], (r, submitted)
assert c.post("/api/retry-errors").json()["retried"] == 1  # còn g_err2
print("✓ kết nối lại tự tải lại tệp lỗi, thử lại tất cả")

# --- YouTube hội viên/riêng tư: lọc mã màu ANSI, báo needs_login, tự dùng tài khoản Google đã kết nối
try:
    media._raise_yt_error(Exception("\x1b[0;31mERROR:\x1b[0m [youtube] 1AIXNaF6j2Q: Join this channel to get access to members-only content"))
    raise AssertionError("phải báo YouTubePrivate")
except media.YouTubePrivate as e:
    assert "\x1b" not in str(e) and gdrive_public.is_login_error(str(e))
gdrive_public.BROWSER_FILE.write_text('{"browser": "chrome", "profile": "Profile 2", "email": "a@b.c"}')
assert media._ydl_opts().get("cookiesfrombrowser") == ("chrome", "Profile 2")
# Đã kết nối tài khoản mà vẫn bị chặn vì chưa là hội viên -> báo rõ, không coi là lỗi đăng nhập
try:
    media._raise_yt_error(Exception("ERROR: [youtube] x: This video is available to this channel's members on level: PRO"))
    raise AssertionError("phải báo YouTubePrivate")
except media.YouTubePrivate as e:
    assert "a@b.c" in str(e) and not gdrive_public.is_login_error(str(e)), str(e)
gdrive_public.disconnect_browser()
print("✓ YouTube hội viên -> YouTubePrivate + tự dùng cookie trình duyệt đã kết nối")

# --- Chạy ngay (đẩy lên làn ưu tiên) và Xoá mục lỗi
prio = []
pipeline.submit = lambda iid, priority=False: prio.append((iid, priority))
db.upsert_item("q1", title="cho", source_type="youtube", source="x", status="queued")
assert c.post("/api/items/q1/prioritize").json()["prioritized"] and prio == [("q1", True)], prio
assert c.post("/api/items/khong_co/prioritize").status_code == 404
db.upsert_item("e1", title="loi", source_type="youtube", source="x", status="error", error="hội viên")
n_err = len(db.list_items(status="error"))
assert n_err >= 1 and c.delete("/api/errors").json()["deleted"] == n_err
assert not db.list_items(status="error") and db.get_item("q1")
print("✓ chạy ngay + xoá mục lỗi")
