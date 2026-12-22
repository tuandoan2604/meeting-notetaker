# Điểm vào máy chủ trong Meeting Notetaker.app (PyInstaller đóng gói thành Contents/MacOS/notetaker-server).
import os
import sys

os.environ.setdefault("NOTETAKER_BUNDLED", "1")
# PyInstaller bỏ qua PYTHONUNBUFFERED: tự xả từng dòng để nhật ký (~/Library/Logs/Meeting Notetaker) cập nhật ngay
for s in (sys.stdout, sys.stderr):
    if s is not None:
        s.reconfigure(line_buffering=True)

from notetaker.cli import main  # noqa: E402

if __name__ == "__main__":
    main(sys.argv[1:])
