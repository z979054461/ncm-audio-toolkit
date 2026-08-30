import subprocess
from dataclasses import dataclass
from pathlib import Path


@dataclass
class ExtractResult:
    success: bool
    output: Path | None = None
    message: str = ""


def extract_audio(
    input_video: Path,
    output_dir: Path | None,
    ffmpeg_bin: Path,
    target_format: str = "mp3",
    bitrate: str = "320k",
) -> ExtractResult:
    target_format = target_format.lower().lstrip(".")
    out_name = input_video.stem + f".{target_format}"
    out_path = (output_dir / out_name) if output_dir else (input_video.parent / out_name)

    cmd = [str(ffmpeg_bin), "-y", "-i", str(input_video), "-vn"]
    if target_format in ("mp3", "aac", "ogg", "opus"):
        cmd += ["-b:a", bitrate]
    cmd.append(str(out_path))

    result = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")

    if result.returncode == 0:
        return ExtractResult(success=True, output=out_path, message=f"-> {out_path.name}")
    err = result.stderr.strip().splitlines()
    return ExtractResult(success=False, message=err[-1] if err else "extraction failed")
