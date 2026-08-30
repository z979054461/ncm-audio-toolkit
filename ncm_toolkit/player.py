"""音频播放引擎：ffmpeg 解码 → numpy 频谱 → sounddevice 播放。"""

import os
import subprocess
import sys
import tempfile
import threading
import time
from enum import Enum
from pathlib import Path

import numpy as np

try:
    import sounddevice as sd
    _SD_AVAILABLE = True
except Exception:
    _SD_AVAILABLE = False


class PlayerState(Enum):
    IDLE = "idle"
    LOADING = "loading"
    READY = "ready"
    PLAYING = "playing"
    PAUSED = "paused"


def format_time(sec: float) -> str:
    if sec < 0:
        sec = 0
    m = int(sec) // 60
    s = sec % 60
    return f"{m:02d}:{s:04.1f}"


class AudioPlayer:
    def __init__(self, ffmpeg_bin: Path, samplerate: int = 44100):
        self._ffmpeg = ffmpeg_bin
        self._sr = samplerate
        self._pcm: np.ndarray | None = None
        self._waveform: np.ndarray | None = None
        self._duration: float = 0.0
        self._head: int = 0
        self._stream = None
        self._lock = threading.Lock()
        self._seq = 0
        self._state = PlayerState.IDLE
        self._eof = False
        self._stop_evt = threading.Event()

        self.on_tick = None
        self.on_state_change = None

    @property
    def state(self) -> PlayerState:
        return self._state

    @property
    def duration(self) -> float:
        return self._duration

    @property
    def position(self) -> float:
        with self._lock:
            return self._head / self._sr

    @property
    def waveform(self) -> np.ndarray | None:
        return self._waveform

    def load(self, path: Path,
             on_ready=None,
             on_error=None) -> None:
        self._seq += 1
        seq = self._seq
        self.stop()
        self._set_state(PlayerState.LOADING)
        self._pcm = None
        self._waveform = None
        self._duration = 0.0

        def _worker():
            try:
                pcm, duration = self._decode(path, seq)
            except _Cancelled:
                return
            except Exception as e:
                if on_error:
                    on_error(str(e))
                self._set_state(PlayerState.IDLE)
                return

            if seq != self._seq:
                return
            self._pcm = pcm
            self._duration = duration
            self._head = 0
            self._waveform = self._compute_waveform(pcm)
            self._set_state(PlayerState.READY)
            if on_ready:
                on_ready(duration)

        threading.Thread(target=_worker, daemon=True).start()

    def play(self) -> None:
        if self._state == PlayerState.LOADING or self._pcm is None:
            return
        if not _SD_AVAILABLE:
            return
        with self._lock:
            if self._eof or self._head >= len(self._pcm):
                self._head = 0
                self._eof = False
        self._set_state(PlayerState.PLAYING)
        self._eof = False
        self._stop_evt.clear()

        try:
            self._stream = sd.OutputStream(
                samplerate=self._sr, channels=2, dtype="float32",
                blocksize=1024, callback=self._callback,
            )
            self._stream.start()
        except Exception as e:
            self._set_state(PlayerState.READY)
            if self.on_state_change:
                self.on_state_change(PlayerState.IDLE)
            return

        threading.Thread(target=self._monitor, daemon=True).start()

    def pause(self) -> None:
        if self._state != PlayerState.PLAYING:
            return
        self._stop_evt.set()
        if self._stream:
            try:
                self._stream.stop()
                self._stream.close()
            except Exception:
                pass
            self._stream = None
        self._set_state(PlayerState.PAUSED)

    def stop(self) -> None:
        self.pause()
        with self._lock:
            self._head = 0
            self._eof = False

    def seek(self, seconds: float) -> None:
        with self._lock:
            self._head = max(0, min(int(seconds * self._sr), len(self._pcm) - 1 if self._pcm is not None else 0))
            self._eof = False

    def close(self) -> None:
        self.stop()
        self._seq += 1
        self._pcm = None
        self._waveform = None
        self._duration = 0.0
        self._set_state(PlayerState.IDLE)

    def _set_state(self, state: PlayerState):
        self._state = state
        if self.on_state_change:
            self.on_state_change(state)

    def _decode(self, path: Path, seq: int):
        work_path = path
        tmp_path = None

        if path.suffix.lower() == ".ncm":
            ncm_bin = self._resolve_ncmdump()
            if not ncm_bin:
                raise RuntimeError("未找到 ncmdump，无法播放 NCM 文件")
            tmp_fd, tmp_name = tempfile.mkstemp(suffix=".mp3")
            os.close(tmp_fd)
            tmp_path = Path(tmp_name)
            cmd = [str(ncm_bin), str(path), "-o", str(tmp_path.parent)]
            flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
            result = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", creationflags=flags)
            if result.returncode != 0:
                tmp_path.unlink(missing_ok=True)
                raise RuntimeError(f"NCM 解密失败: {result.stderr.strip()}")
            # ncmdump outputs to same dir with original name, find the output
            decrypted = self._find_ncm_output(path, tmp_path.parent)
            if not decrypted:
                tmp_path.unlink(missing_ok=True)
                raise RuntimeError("NCM 解密后未找到输出文件")
            work_path = decrypted

        try:
            pcm, duration = self._ffmpeg_decode(work_path, seq)
        finally:
            if tmp_path:
                tmp_path.unlink(missing_ok=True)
            # Also clean up ncmdump's output file if different from tmp
            if work_path != path and work_path != tmp_path:
                work_path.unlink(missing_ok=True)
        return pcm, duration

    def _resolve_ncmdump(self) -> Path | None:
        from .paths import resolve
        return resolve("ncmdump")

    def _find_ncm_output(self, original: Path, output_dir: Path) -> Path | None:
        """ncmdump outputs the decrypted file with the original codec extension."""
        stem = original.stem
        for ext in (".flac", ".mp3", ".wav", ".m4a", ".aac"):
            candidate = output_dir / f"{stem}{ext}"
            if candidate.is_file():
                return candidate
        return None

    def _ffmpeg_decode(self, path: Path, seq: int):
        cmd = [
            str(self._ffmpeg), "-v", "error",
            "-i", str(path),
            "-vn", "-map", "0:a:0",
            "-f", "f32le", "-c:a", "pcm_f32le",
            "-ac", "2", "-ar", str(self._sr),
            "-",
        ]
        flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, creationflags=flags)

        chunks = []
        while True:
            if seq != self._seq:
                proc.kill()
                raise _Cancelled()
            chunk = proc.stdout.read(1 << 20)
            if not chunk:
                break
            chunks.append(chunk)

        proc.wait()
        if proc.returncode != 0:
            err = proc.stderr.read().decode("utf-8", errors="replace").strip().splitlines()
            raise RuntimeError(err[-1] if err else "ffmpeg decode failed")

        raw = b"".join(chunks)
        if len(raw) == 0:
            raise RuntimeError("音频文件为空或无法解码")
        pcm = np.frombuffer(raw, dtype=np.float32).reshape(-1, 2)
        duration = len(pcm) / self._sr
        return pcm, duration

    def _compute_waveform(self, pcm: np.ndarray, n_cols: int = 800) -> np.ndarray:
        """时间轴峰值包络：按列取振幅峰值，归一化后开方增强视觉起伏。"""
        mono = np.abs(pcm.mean(axis=1)).astype(np.float32)
        n = len(mono)
        if n == 0:
            return np.zeros(n_cols, dtype=np.float32)
        bucket = max(1, n // n_cols)
        usable = (n // bucket) * bucket
        peaks = mono[:usable].reshape(-1, bucket).max(axis=1)
        if len(peaks) < n_cols:
            peaks = np.pad(peaks, (0, n_cols - len(peaks)))
        else:
            peaks = peaks[:n_cols]
        m = peaks.max()
        if m > 0:
            peaks = peaks / m
        return np.sqrt(peaks).astype(np.float32)

    def live_spectrum(self, n_bands: int = 56) -> np.ndarray | None:
        """播放头附近一帧的频段能量（0~1），用于实时跳动频谱。"""
        with self._lock:
            head = self._head
            pcm = self._pcm
        nfft = 2048
        if pcm is None or len(pcm) < nfft:
            return None
        start = max(0, min(head, len(pcm) - nfft))
        mono = pcm[start:start + nfft].mean(axis=1).astype(np.float32)
        win = np.hanning(nfft).astype(np.float32)
        # 按满幅正弦的谱峰归一，保持帧间响度可比
        mag = np.abs(np.fft.rfft(mono * win)) / (nfft / 4)
        db = 20.0 * np.log10(mag + 1e-10)

        freqs = np.fft.rfftfreq(nfft, 1.0 / self._sr)
        edges = np.geomspace(40.0, self._sr * 0.5, n_bands + 1)
        bars = np.empty(n_bands, dtype=np.float64)
        lo = 1
        for b in range(n_bands):
            hi = min(max(int(np.searchsorted(freqs, edges[b + 1])), lo + 1), len(db) - 1)
            bars[b] = db[lo:hi].max()
            lo = hi
        return np.clip((bars + 60.0) / 60.0, 0.0, 1.0).astype(np.float32)

    def _callback(self, outdata, frames, time_info, status):
        with self._lock:
            start = self._head
            total = len(self._pcm) if self._pcm is not None else 0
            end = min(start + frames, total)
            if start < total:
                chunk = self._pcm[start:end]
            else:
                chunk = None
        n = len(chunk) if chunk is not None else 0
        if n:
            outdata[:n] = chunk
        if n < frames:
            outdata[n:] = 0.0
            self._eof = True
        with self._lock:
            self._head = start + n

    def _monitor(self):
        while not self._stop_evt.is_set():
            pos = self.position
            if self.on_tick:
                self.on_tick(pos)
            if self._eof:
                break
            time.sleep(0.05)

        if self._stream:
            try:
                self._stream.stop()
                self._stream.close()
            except Exception:
                pass
            self._stream = None

        if self._eof:
            with self._lock:
                self._head = 0
            self._set_state(PlayerState.READY)


class _Cancelled(Exception):
    pass
