import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path


@dataclass
class MergeResult:
    success: bool
    output: Path | None = None
    message: str = ""


def merge_audio(
    file_list: list[Path],
    output_dir: Path | None,
    ffmpeg_bin: Path,
    output_name: str = "merged",
    target_format: str = "mp3",
) -> MergeResult:
    if len(file_list) < 2:
        return MergeResult(success=False, message="need at least 2 files to merge")

    target_format = target_format.lower().lstrip(".")
    out_path = (output_dir or file_list[0].parent) / f"{output_name}.{target_format}"

    # Write concat list file
    with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False, encoding="utf-8") as f:
        for p in file_list:
            f.write(f"file '{p}'\n")
        list_path = f.name

    cmd = [
        str(ffmpeg_bin), "-y",
        "-f", "concat",
        "-safe", "0",
        "-i", list_path,
        "-c", "copy",
        str(out_path),
    ]

    result = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    Path(list_path).unlink(missing_ok=True)

    if result.returncode == 0:
        return MergeResult(success=True, output=out_path, message=f"-> {out_path.name}")
    err = result.stderr.strip().splitlines()
    return MergeResult(success=False, message=err[-1] if err else "merge failed")
