"""Chép lời trực tiếp trong lúc ghi họp bằng AssemblyAI Streaming (v3).

Trình ghi âm (recorder/mtrec --live) ghi thêm PCM 16 kHz mono cho từng kênh: mic.live.pcm (giọng chủ máy)
và system.live.pcm (người khác trong cuộc họp). Mỗi kênh có một phiên streaming riêng, nhờ vậy biết chắc
câu nào do chủ máy nói. Bản chép lời trực tiếp chỉ để theo dõi; ghi chú cuối cùng vẫn dùng bản chép lời đầy đủ
(chính xác hơn, có phân biệt từng người) sau khi dừng ghi.
"""
from __future__ import annotations

import asyncio
import json
import logging
import re
import threading
import time
import unicodedata
from difflib import SequenceMatcher
from pathlib import Path

from . import config

log = logging.getLogger(__name__)

WS_URL = "wss://streaming.assemblyai.com/v3/ws?sample_rate=16000&encoding=pcm_s16le&format_turns=true"
CHUNK = 16000 * 2 // 10  # 100 ms
# A system turn starting in [t_mic - 15 s, t_mic + 2 s] can be the source of a mic echo
ECHO_BEFORE, ECHO_AFTER = 15.0, 2.0


def _norm_words(text: str) -> list[str]:
    # Keep diacritics: stripping them makes "thấy/thầy/thay" collide and drops real speech
    return re.findall(r"\w+", unicodedata.normalize("NFC", text.lower()))


def _is_echo(mic_text: str, sys_texts: list[str]) -> bool:
    """True if the mic turn is a near-verbatim copy of recent system speech (speaker bleed)."""
    mw = _norm_words(mic_text)
    # Short replies ("vâng", "ok") collide with real speech; mtrec already gates acoustic bleed
    if len(mw) < 4:
        return False
    sw = [w for st in sys_texts for w in _norm_words(st)]
    if not sw:
        return False
    m = SequenceMatcher(None, mw, sw, autojunk=False)
    return sum(b.size for b in m.get_matching_blocks()) / len(mw) >= 0.85


class LiveTranscriber:
    def __init__(self):
        self.turns: list[dict] = []
        self.partial: dict[str, str] = {}
        self.error = ""
        self.active = False
        self._stop = threading.Event()
        self._threads: list[threading.Thread] = []
        self._lock = threading.Lock()
        self._t0 = 0.0
        self._dir: Path | None = None
        self._pos: dict[str, int] = {}      # số byte PCM đã gửi của từng kênh (giữ qua các lần kết nối lại)
        self._errors: dict[str, str] = {}
        self._rev = 0                       # tăng khi xoá hồi tố câu vọng để UI vẽ lại gọn

    def start(self, rec_dir: Path, tracks: list[str]) -> None:
        self.stop()
        self.turns, self.partial, self.error, self._pos, self._errors = [], {}, "", {}, {}
        self._rev += 1
        self._stop.clear()
        self._dir, self._t0, self.active = rec_dir, time.time(), True
        for tr in tracks:
            t = threading.Thread(target=lambda tr=tr: asyncio.run(self._run(tr)), daemon=True, name=f"live-{tr}")
            t.start()
            self._threads.append(t)

    def stop(self) -> None:
        if not self.active:
            return
        self._stop.set()
        for t in self._threads:
            t.join(timeout=8)
        self._threads, self.active = [], False
        if self._dir:
            try:
                (self._dir / "live.json").write_text(json.dumps(self.turns, ensure_ascii=False, indent=1), encoding="utf-8")
            except OSError:
                pass
            for p in self._dir.glob("*.live.pcm"):
                p.unlink(missing_ok=True)

    def snapshot(self, since: int = 0, rev: int = -1) -> dict:
        with self._lock:
            reset = rev >= 0 and rev != self._rev
            turns = list(self.turns) if reset else self.turns[since:]
            return {"active": self.active, "turns": turns, "n": len(self.turns),
                    "rev": self._rev, "reset": reset,
                    "partial": dict(self.partial), "error": self.error}

    def _recent_sys_texts(self, ref_t: float) -> list[str]:
        texts = [x["text"] for x in self.turns
                 if x["track"] == "system" and ref_t - ECHO_BEFORE <= x["t"] <= ref_t + ECHO_AFTER]
        if self.partial.get("system"):
            texts.append(self.partial["system"])
        return texts

    def _set_error(self, track: str, msg: str) -> None:
        with self._lock:
            if msg:
                self._errors[track] = msg
            else:
                self._errors.pop(track, None)
            self.error = next(iter(self._errors.values()), "")

    async def _run(self, track: str) -> None:
        """Giữ kết nối suốt buổi họp: mạng chập chờn hay máy chủ ngắt thì tự kết nối lại, gửi tiếp phần âm thanh còn thiếu."""
        import websockets
        path = self._dir / f"{track}.live.pcm"
        for _ in range(50):  # chờ trình ghi âm tạo tệp
            if path.exists() or self._stop.is_set():
                break
            await asyncio.sleep(0.1)
        delay = 1.0
        while not self._stop.is_set():
            try:
                async with websockets.connect(WS_URL, additional_headers={"Authorization": config.ASSEMBLYAI_API_KEY},
                                              open_timeout=20, ping_interval=10) as ws:
                    self._set_error(track, "")
                    delay = 1.0
                    base = self._pos.get(track, 0) / 32000  # giây âm thanh đã gửi trước lần kết nối này
                    await asyncio.gather(self._send(ws, path, track), self._recv(ws, track, base))
            except Exception as e:
                if self._stop.is_set():
                    break
                log.warning("Chép lời trực tiếp (%s) lỗi, thử kết nối lại: %s", track, e)
                self._set_error(track, f"Đang kết nối lại chép lời trực tiếp ({e})")
                await asyncio.sleep(delay)
                delay = min(delay * 2, 15)

    async def _send(self, ws, path: Path, track: str) -> None:
        with open(path, "rb") as f:
            while not self._stop.is_set():
                pos = self._pos.get(track, 0)
                f.seek(pos)
                data = f.read(CHUNK * 10)
                if len(data) >= CHUNK:
                    n = len(data) - len(data) % CHUNK  # chỉ gửi đủ các khúc 100 ms (AssemblyAI yêu cầu 20–1000 ms/khúc)
                    for i in range(0, n, CHUNK):
                        await ws.send(data[i:i + CHUNK])
                    self._pos[track] = pos + n
                else:
                    await asyncio.sleep(0.1)
        try:
            await ws.send(json.dumps({"type": "Terminate"}))
        except Exception:
            pass

    async def _recv(self, ws, track: str, base: float = 0.0) -> None:
        async for msg in ws:
            d = json.loads(msg)
            typ = d.get("type")
            if typ == "Turn":
                text = (d.get("transcript") or "").strip()
                with self._lock:
                    if d.get("end_of_turn") and d.get("turn_is_formatted", True):
                        self.partial.pop(track, None)
                        if text:
                            words = d.get("words") or []
                            t = base + words[0]["start"] / 1000 if words and words[0].get("start") is not None \
                                else time.time() - self._t0
                            t = round(t, 1)
                            if track == "mic" and _is_echo(text, self._recent_sys_texts(t)):
                                continue
                            self.turns.append({"track": track, "text": text, "t": t})
                            if track == "system":
                                # Xoá hồi tố câu mic vừa chốt trước đó vài giây nếu thực chất là vọng của câu system này
                                kept = [x for x in self.turns
                                        if not (x["track"] == "mic" and t - ECHO_AFTER <= x["t"] <= t + ECHO_BEFORE
                                                and _is_echo(x["text"], self._recent_sys_texts(x["t"])))]
                                if len(kept) != len(self.turns):
                                    self.turns = kept
                                    self._rev += 1
                    elif not d.get("end_of_turn"):
                        if track == "mic" and text and _is_echo(text, self._recent_sys_texts(time.time() - self._t0)):
                            self.partial.pop("mic", None)
                        else:
                            self.partial[track] = text
            elif typ in ("Termination", "Error"):
                if typ == "Error":
                    with self._lock:
                        self.error = d.get("error") or "Lỗi chép lời trực tiếp"
                break


LIVE = LiveTranscriber()
