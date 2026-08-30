import subprocess
from dataclasses import dataclass
from pathlib import Path

SUPPORTED_FORMATS = ["mp3", "flac", "wav", "aac", "ogg", "m4a", "wma", "opus"]


@dataclass
class ConvertResult:
    success: bool
    output: Path | None = None
    message: str = ""


def convert_file(
    input_path: Path,
    target_format: str,
    output_dir: Path | None,
    ffmpeg_bin: Path,
    bitrate: str | None = None,
) -> ConvertResult:
    target_format = target_format.lower().lstrip(".")
    if target_format not in SUPPORTED_FORMATS:
        return ConvertResult(success=False, message=f"unsupported format '{target_format}'")

    out_name = input_path.stem + f".{target_format}"
    out_path = (output_dir / out_name) if output_dir else (input_path.parent / out_name)

    cmd = [str(ffmpeg_bin), "-y", "-i", str(input_path)]
    if bitrate and target_format in ("mp3", "aac", "ogg", "opus"):
        cmd += ["-b:a", bitrate]
    cmd.append(str(out_path))

    result = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")

    if result.returncode == 0:
        return ConvertResult(success=True, output=out_path, message=f"-> {out_path.name}")
    err = result.stderr.strip().splitlines()
    return ConvertResult(success=False, message=err[-1] if err else "conversion failed")
