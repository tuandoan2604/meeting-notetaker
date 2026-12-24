#!/usr/bin/env python3
"""Write latest.json for a release DMG. Upload both files to the update host (see README, "Phát hành bản mới").

  scripts/make_manifest.py dist/Meeting-Notetaker-0.3.0.dmg --notes-vi "..." --notes-en "..."
"""
import argparse
import datetime as dt
import hashlib
import json
import plistlib
import re
import subprocess
import tempfile
from pathlib import Path

BASE_URL = "https://notetaker.trustsoft.stream"


def bundle_info(dmg: Path) -> dict:
    """Version and build number come from the app inside the DMG, not from the file name."""
    with tempfile.TemporaryDirectory() as mnt:
        subprocess.run(["hdiutil", "attach", "-nobrowse", "-readonly", "-mountpoint", mnt, str(dmg)],
                       check=True, capture_output=True)
        try:
            plist = next(Path(mnt).glob("*.app/Contents/Info.plist"))
            return plistlib.loads(plist.read_bytes())
        finally:
            subprocess.run(["hdiutil", "detach", mnt], check=True, capture_output=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("dmg", type=Path)
    ap.add_argument("--notes-vi", default="")
    ap.add_argument("--notes-en", default="")
    ap.add_argument("--base-url", default=BASE_URL)
    ap.add_argument("-o", "--out", type=Path, default=None)
    a = ap.parse_args()
    info = bundle_info(a.dmg)
    version = info["CFBundleShortVersionString"]
    if not re.fullmatch(r"\d+(\.\d+){1,3}", version):
        raise SystemExit(f"Phiên bản không hợp lệ: {version}")
    h = hashlib.sha256()
    with open(a.dmg, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    manifest = {
        "version": version,
        "build": int(info["CFBundleVersion"]),
        "published_at": dt.date.today().isoformat(),
        "url": f"{a.base_url.rstrip('/')}/{a.dmg.name}",
        "sha256": h.hexdigest(),
        "size": a.dmg.stat().st_size,
        "min_macos": info.get("LSMinimumSystemVersion", ""),
        "notes": {"vi": a.notes_vi, "en": a.notes_en},
    }
    out = a.out or a.dmg.parent / "latest.json"
    out.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(out)
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
