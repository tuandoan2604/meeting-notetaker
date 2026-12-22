# PyInstaller: đóng gói máy chủ Python (notetaker) cho Meeting Notetaker.app.
# Chạy qua scripts/build_app.sh. Kết quả: build/pyi/dist/Meeting Notetaker.app
#   Contents/MacOS/notetaker-server  (bootloader)
#   Contents/Frameworks/             (Python, thư viện .so/.dylib)
#   Contents/Resources/              (dữ liệu: notetaker/static, yt_dlp_ejs...)
# build_app.sh thay Info.plist, thêm cửa sổ ứng dụng (Swift), ffmpeg/ffprobe/mtrec/ocr/deno rồi ký.
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, collect_submodules, copy_metadata

ROOT = Path(SPECPATH).resolve().parent

datas = [(str(ROOT / "notetaker" / "static"), "notetaker/static")]
for pkg in ("yt_dlp_ejs", "gdown", "googleapiclient", "certifi"):
    datas += collect_data_files(pkg)
for dist in ("yt-dlp", "yt-dlp-ejs", "gdown", "google-api-python-client", "fastapi", "uvicorn", "requests"):
    try:
        datas += copy_metadata(dist)
    except Exception:
        pass

hiddenimports = (collect_submodules("notetaker") + collect_submodules("uvicorn") + collect_submodules("yt_dlp_ejs")
                 + collect_submodules("websockets") + ["multipart", "python_multipart"])

a = Analysis(
    [str(ROOT / "macos" / "server_entry.py")],
    pathex=[str(ROOT)],
    datas=datas,
    hiddenimports=hiddenimports,
    excludes=["playwright", "tkinter", "_tkinter", "PyInstaller", "pytest", "IPython", "matplotlib", "pip", "setuptools"],
    noarchive=False,
    optimize=0,
)
# googleapiclient kèm mô tả của mọi Google API (~110 MB, hook cũng tự thêm): chỉ giữ Drive
a.datas = [e for e in a.datas if "discovery_cache/documents/" not in e[0] or Path(e[0]).name.startswith("drive.")]
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="notetaker-server",
    console=True,
    argv_emulation=False,
    target_arch="arm64",
    codesign_identity=None,
    entitlements_file=None,
    upx=False,
)
coll = COLLECT(exe, a.binaries, a.datas, name="notetaker-server", upx=False)
app = BUNDLE(
    coll,
    name="Meeting Notetaker.app",
    icon=None,
    bundle_identifier="vn.tuannodev.meeting-notetaker",
)
