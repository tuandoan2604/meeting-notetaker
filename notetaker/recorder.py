"""Ghi âm cuộc họp (Google Meet, MS Teams, Zoom...) ngay trên máy Mac.

Dùng helper Swift `recorder/mtrec` (ScreenCaptureKit, macOS 15+): ghi đồng thời âm thanh hệ thống
(giọng người khác trong cuộc họp) và micro (giọng chủ máy), không cần cài driver ảo.
"""
from __future__ import annotations

import datetime as dt
import json
import logging
import shutil
import signal
import subprocess
import threading
import time
from pathlib import Path

from . import config, media

log = logging.getLogger(__name__)

HELPER_SRC = config.ROOT / "recorder" / "mtrec.swift"
HELPER_BIN = config.ROOT / "recorder" / "mtrec"


def swift_compile(src: Path, out: Path) -> Path:
    clt = Path("/Library/Developer/CommandLineTools")
    swiftc = str(clt / "usr/bin/swiftc") if (clt / "usr/bin/swiftc").exists() else (shutil.which("swiftc") or "/usr/bin/swiftc")
    cmd = [swiftc, "-O", "-o", str(out), str(src)]
    if (clt / "SDKs/MacOSX.sdk").exists():
        cmd[1:1] = ["-sdk", str(clt / "SDKs/MacOSX.sdk")]
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(f"Biên dịch {src.name} lỗi (cần Xcode Command Line Tools: xcode-select --install):\n" + p.stderr[-1500:])
    return out


def build_helper() -> Path:
    if b := config.bundled_bin("mtrec"):  # bản ứng dụng: đã biên dịch sẵn
        return b
    if HELPER_BIN.exists() and HELPER_BIN.stat().st_mtime >= HELPER_SRC.stat().st_mtime:
        return HELPER_BIN
    return swift_compile(HELPER_SRC, HELPER_BIN)


class Recorder:
    def __init__(self):
        self.proc: subprocess.Popen | None = None
        self.out_dir: Path | None = None
        self.title = ""
        self.collection = ""
        self.started = 0.0
        self.last_error = ""
        self.mode = "online"
        self.speakers: int | None = None
        self.levels = {"sys": 0.0, "mic": 0.0}
        self._log: list[str] = []
        self._lock = threading.Lock()

    # ------------------------------------------------------------ state
    @property
    def active(self) -> bool:
        return self.proc is not None and self.proc.poll() is None

    def status(self) -> dict:
        return {
            "active": self.active,
            "title": self.title,
            "collection": self.collection,
            "mode": self.mode,
            "elapsed": int(time.time() - self.started) if self.active else 0,
            "levels": self.levels if self.active else {"sys": 0, "mic": 0},
            "error": self.last_error,
            "log": [ln for ln in self._log if not ln.startswith("LEVEL")][-10:],
        }

    # ------------------------------------------------------------ control
    def start(self, title: str = "", collection: str = "", mic: bool = True, mode: str = "online",
              speakers: int | None = None, screen: bool | None = None) -> dict:
        """mode: online (Meet/Teams/Zoom: âm thanh máy + micro) | inperson (họp trực tiếp: chỉ micro)"""
        with self._lock:
            if self.active:
                return self.status()
            helper = build_helper()
            now = dt.datetime.now()
            self.mode = "inperson" if mode == "inperson" else "online"
            self.speakers = speakers or None
            default_title = "Họp tại phòng" if self.mode == "inperson" else "Cuộc họp"
            self.title = title.strip() or f"{default_title} {now:%d/%m/%Y %H:%M}"
            self.collection = collection.strip()
            self.out_dir = config.RECORDING_DIR / now.strftime("%Y%m%d_%H%M%S")
            self.out_dir.mkdir(parents=True, exist_ok=True)
            self.last_error, self._log = "", []
            self.levels = {"sys": 0.0, "mic": 0.0}
            args = [str(helper), str(self.out_dir)]
            if self.mode == "inperson":
                args.append("--no-system")
            elif not mic:
                args.append("--no-mic")
            from . import settings
            live = settings.load()["live_transcript"] and bool(config.ASSEMBLYAI_API_KEY)
            if self.mode == "online" and (settings.load()["record_screen"] if screen is None else screen):
                args.append("--screen")
            if live:
                args.append("--live")
            self.proc = subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                         stderr=subprocess.STDOUT, text=True, bufsize=1)
            self.started = time.time()
            threading.Thread(target=self._pump, daemon=True).start()
            # chờ xác nhận đã bắt đầu
            for _ in range(80):
                if any(ln.startswith(("RECORDING", "ERROR")) for ln in self._log) or self.proc.poll() is not None:
                    break
                time.sleep(0.1)
            if not self.active:
                self.last_error = "\n".join(self._log[-5:]) or "Trình ghi âm thoát ngay khi khởi động"
                raise RuntimeError(self.last_error)
            (self.out_dir / "info.json").write_text(json.dumps(
                {"title": self.title, "collection": self.collection}, ensure_ascii=False))
            if live:
                from .live import LIVE
                tracks = ["mic"] if self.mode == "inperson" else [t for t in ("mic", "system") if t != "mic" or mic]
                LIVE.start(self.out_dir, tracks)
            return self.status()

    def _pump(self):
        assert self.proc and self.proc.stdout
        for line in self.proc.stdout:
            line = line.rstrip()
            if line.startswith("LEVEL"):
                try:
                    kv = dict(p.split("=") for p in line.split()[1:])
                    self.levels = {"sys": float(kv.get("sys", 0)), "mic": float(kv.get("mic", 0))}
                except ValueError:
                    pass
                continue
            if line:
                self._log.append(line)
                log.info("%s", line)

    def stop(self, process: bool = True) -> dict | None:
        """Dừng ghi, trộn 2 kênh, đưa vào hàng đợi xử lý. Trả về item."""
        with self._lock:
            if not self.proc:
                return None
            if self.proc.poll() is None:
                self.proc.send_signal(signal.SIGINT)
                try:
                    self.proc.wait(timeout=30)
                except subprocess.TimeoutExpired:
                    self.proc.kill()
            self.proc = None
            out_dir, title, coll, speakers = self.out_dir, self.title, self.collection, self.speakers
        from .live import LIVE
        LIVE.stop()
        mixed = mix_tracks(out_dir)
        if not process:
            return {"file": str(mixed)}
        from . import pipeline
        return pipeline.add_recording(mixed, title=title, collection=coll, speakers_expected=speakers)


def mix_tracks(out_dir: Path) -> Path:
    meta_p = out_dir / "meta.json"
    tracks = json.loads(meta_p.read_text())["tracks"] if meta_p.exists() else []
    if not tracks:  # helper bị kill -> đoán theo file có sẵn
        tracks = [{"file": f, "offset_ms": 0} for f in ("system.m4a", "mic.m4a") if (out_dir / f).exists()]
    tracks = [t for t in tracks if (out_dir / t["file"]).exists() and (out_dir / t["file"]).stat().st_size > 1000]
    if not tracks:
        raise RuntimeError("Chưa ghi được âm thanh nào. Hãy kiểm tra quyền Ghi màn hình và âm thanh hệ thống, Micro trong Cài đặt hệ thống > Quyền riêng tư & Bảo mật.")
    dest = out_dir / "meeting.ogg"
    cmd = [media.FFMPEG, "-y", "-hide_banner", "-loglevel", "error"]
    for t in tracks:
        cmd += ["-i", str(out_dir / t["file"])]
    if len(tracks) == 1:  # họp trực tiếp (chỉ micro): lọc ồn nền + cân bằng âm lượng người ngồi xa/gần
        cmd += ["-af", "highpass=f=80,afftdn=nf=-25,dynaudnorm=f=250:g=15",
                "-ac", "1", "-ar", "16000", "-c:a", "libopus", "-b:a", "32k", str(dest)]
    else:
        # Duck mic under system speech to tame speaker bleed; mix=0.6 caps it at ~8 dB so barge-ins survive,
        # mic gain m=3 keeps bleed ~24 dB under system (measured 17/12: old ratio=12 ducked the user 20 dB).
        by_name = {t.get("name") or ("system" if "system" in t["file"] else "mic"): i for i, t in enumerate(tracks)}
        if "system" in by_name and "mic" in by_name and len(tracks) == 2:
            si, mi = by_name["system"], by_name["mic"]
            so, mo = max(0, tracks[si]["offset_ms"]), max(0, tracks[mi]["offset_ms"])
            f = [
                f"[{si}:a]aresample=16000,aformat=channel_layouts=mono,adelay={so}:all=1,asplit=2[sys_m][sys_sc0]",
                "[sys_sc0]apad[sys_sc]",
                f"[{mi}:a]aresample=16000,aformat=channel_layouts=mono,adelay={mo}:all=1,highpass=f=80,dynaudnorm=f=250:g=15:m=3[mic_raw]",
                "[mic_raw][sys_sc]sidechaincompress=threshold=0.015:ratio=4:attack=5:release=180:knee=4:makeup=1:mix=0.6[mic_duck]",
                "[sys_m][mic_duck]amix=inputs=2:duration=longest:normalize=0,dynaudnorm=f=250:g=15:m=5[m]",
            ]
        else:
            f = []
            for i, t in enumerate(tracks):
                f.append(f"[{i}:a]aresample=16000,aformat=channel_layouts=mono,adelay={max(0, t['offset_ms'])}:all=1[a{i}]")
            f.append("".join(f"[a{i}]" for i in range(len(tracks))) + f"amix=inputs={len(tracks)}:duration=longest:normalize=0,dynaudnorm=f=250:g=15:m=5[m]")
        cmd += ["-filter_complex", ";".join(f), "-map", "[m]", "-ac", "1", "-c:a", "libopus", "-b:a", "32k", str(dest)]
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError("Lỗi khi trộn âm thanh: " + p.stderr[-800:])
    return dest


RECORDER = Recorder()
