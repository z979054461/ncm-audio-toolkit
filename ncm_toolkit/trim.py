import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path


@dataclass
class TrimResult:
    success: bool
    output: Path | None = None
    message: str = ""


def _parse_time(v: float | str) -> float | None:
    if isinstance(v, (int, float)):
        return float(v)
    m = re.fullmatch(r"(?:(\d+):)?(\d{1,2}):(\d{2})(?:\.(\d{1,3}))?", str(v).strip())
    if not m:
        return None
    h, mi, s, ms = m.groups()
    return (int(h or 0) * 3600 + int(mi) * 60 + int(s) + int((ms or "0").ljust(3, "0")) / 1000)


def trim_audio(
    input_path: Path,
    start_time: float | str,
    end_time: float | str,
    output_dir: Path | None,
    ffmpeg_bin: Path,
    output_name: str | None = None,
) -> TrimResult:
    start = _parse_time(start_time)
    end = _parse_time(end_time)
    if start is None or end is None:
        return TrimResult(success=False, message="时间格式无效，请使用 HH:MM:SS 或 MM:SS")
    if start < 0 or end <= start:
        return TrimResult(success=False, message="结束时间必须大于开始时间")

    if output_name:
        out_name = output_name if output_name.endswith(input_path.suffix) else output_name + input_path.suffix
    else:
        out_name = input_path.stem + "_trimmed" + input_path.suffix
    out_path = (output_dir / out_name) if output_dir else (input_path.parent / out_name)

    duration = end - start
    cmd = [
        str(ffmpeg_bin), "-y", "-v", "error",
        "-ss", f"{start:.3f}",
        "-i", str(input_path),
        "-t", f"{duration:.3f}",
        "-c", "copy",
        str(out_path),
    ]

    flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
    result = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", creationflags=flags)

    if result.returncode == 0:
        return TrimResult(success=True, output=out_path, message=f"-> {out_path.name}")
    err = result.stderr.strip().splitlines()
    return TrimResult(success=False, message=err[-1] if err else "trim failed")
