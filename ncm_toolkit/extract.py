import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path


@dataclass
class ExtractResult:
    success: bool
    output: Path | None = None
    message: str = ""


_TIME_RE = re.compile(r"time=(\d+):(\d+):(\d+\.\d+)")


def _creation_flags():
    if sys.platform == "win32" and hasattr(sys, "frozen"):
        return subprocess.CREATE_NO_WINDOW
    return 0


def _parse_time_to_seconds(h: str, m: str, s: str) -> float:
    return int(h) * 3600 + int(m) * 60 + float(s)


def get_media_duration(filepath: Path, ffmpeg_bin: Path) -> float | None:
    """Use ffprobe (or ffmpeg) to get duration in seconds."""
    probe_bin = ffmpeg_bin.parent / ("ffprobe.exe" if sys.platform == "win32" else "ffprobe")
    if probe_bin.exists():
        cmd = [str(probe_bin), "-v", "error", "-show_entries", "format=duration",
               "-of", "default=noprint_wrappers=1:nokey=1", str(filepath)]
    else:
        cmd = [str(ffmpeg_bin), "-i", str(filepath), "-f", "null", "-"]

    kwargs = dict(capture_output=True, text=True, encoding="utf-8", errors="replace")
    if sys.platform == "win32":
        kwargs["creationflags"] = _creation_flags()

    try:
        result = subprocess.run(cmd, **kwargs)
        output = result.stderr + result.stdout
        m = re.search(r"Duration:\s*(\d+):(\d+):(\d+\.\d+)", output)
        if m:
            return _parse_time_to_seconds(m.group(1), m.group(2), m.group(3))
        if "duration=" in output:
            dm = re.search(r"duration=\s*([\d.]+)", output, re.IGNORECASE)
            if dm:
                return float(dm.group(1))
    except Exception:
        pass
    return None


def extract_audio(
    input_video: Path,
    output_dir: Path | None,
    ffmpeg_bin: Path,
    target_format: str = "mp3",
    bitrate: str = "320k",
    progress_cb=None,
) -> ExtractResult:
    target_format = target_format.lower().lstrip(".")
    out_name = input_video.stem + f".{target_format}"
    out_path = (output_dir / out_name) if output_dir else (input_video.parent / out_name)

    total_duration = get_media_duration(input_video, ffmpeg_bin)

    cmd = [str(ffmpeg_bin), "-y", "-i", str(input_video), "-vn"]
    if target_format in ("mp3", "aac", "ogg", "opus"):
        cmd += ["-b:a", bitrate]
    cmd.append(str(out_path))

    kwargs = dict(stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace", bufsize=1)
    if sys.platform == "win32":
        kwargs["creationflags"] = _creation_flags()

    try:
        proc = subprocess.Popen(cmd, **kwargs)
        for line in proc.stderr:
            m = _TIME_RE.search(line)
            if m and progress_cb and total_duration and total_duration > 0:
                current = _parse_time_to_seconds(m.group(1), m.group(2), m.group(3))
                progress_cb(min(current / total_duration, 1.0))
        proc.wait()
    except FileNotFoundError:
        return ExtractResult(success=False, message="找不到 ffmpeg，请确认 ffmpeg.exe 在程序同目录下")
    except Exception as e:
        return ExtractResult(success=False, message=f"执行失败: {e}")

    if proc.returncode == 0:
        if progress_cb:
            progress_cb(1.0)
        return ExtractResult(success=True, output=out_path, message=f"-> {out_path.name}")
    return ExtractResult(success=False, message="提取失败")
