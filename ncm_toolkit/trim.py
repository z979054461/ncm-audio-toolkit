import subprocess
from dataclasses import dataclass
from pathlib import Path


@dataclass
class TrimResult:
    success: bool
    output: Path | None = None
    message: str = ""


def trim_audio(
    input_path: Path,
    start_time: str,
    end_time: str,
    output_dir: Path | None,
    ffmpeg_bin: Path,
) -> TrimResult:
    out_name = input_path.stem + "_trimmed" + input_path.suffix
    out_path = (output_dir / out_name) if output_dir else (input_path.parent / out_name)

    cmd = [
        str(ffmpeg_bin), "-y",
        "-i", str(input_path),
        "-ss", start_time,
        "-to", end_time,
        "-c", "copy",
        str(out_path),
    ]

    result = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")

    if result.returncode == 0:
        return TrimResult(success=True, output=out_path, message=f"-> {out_path.name}")
    err = result.stderr.strip().splitlines()
    return TrimResult(success=False, message=err[-1] if err else "trim failed")
