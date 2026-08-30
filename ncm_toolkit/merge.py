import os
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path


@dataclass
class MergeResult:
    success: bool
    output: Path | None = None
    message: str = ""


def _ffmpeg_create_flags():
    if sys.platform == "win32" and hasattr(sys, "frozen"):
        return subprocess.CREATE_NO_WINDOW
    return 0


def _run_ffmpeg(cmd: list[str], ffmpeg_bin: Path) -> tuple[int, str]:
    kwargs = dict(capture_output=True, text=True, encoding="utf-8", errors="replace")
    if sys.platform == "win32":
        kwargs["creationflags"] = _ffmpeg_create_flags()
    try:
        result = subprocess.run(cmd, **kwargs)
    except FileNotFoundError:
        return -1, "找不到 ffmpeg，请确认 ffmpeg.exe 在程序同目录下"
    except Exception as e:
        return -1, f"执行失败: {e}"
    err = result.stderr.strip()
    return result.returncode, err


def merge_audio(
    file_list: list[Path],
    output_dir: Path | None,
    ffmpeg_bin: Path,
    output_name: str = "merged",
    target_format: str = "mp3",
    bitrate: str = "320k",
) -> MergeResult:
    if len(file_list) < 2:
        return MergeResult(success=False, message="至少需要 2 个文件才能合并")

    target_format = target_format.lower().lstrip(".")
    out_path = (output_dir or file_list[0].parent) / f"{output_name}.{target_format}"

    # Stage 1: Transcode all inputs to unified WAV temp files
    temp_files: list[Path] = []
    for i, f in enumerate(file_list):
        tmp_fd, tmp_path = tempfile.mkstemp(suffix=".wav")
        os.close(tmp_fd)
        tmp_p = Path(tmp_path)
        temp_files.append(tmp_p)

        cmd = [
            str(ffmpeg_bin), "-y", "-v", "error",
            "-i", str(f),
            "-f", "wav", "-ac", "2", "-ar", "44100",
            str(tmp_p),
        ]
        rc, err = _run_ffmpeg(cmd, ffmpeg_bin)
        if rc != 0:
            _cleanup_temps(temp_files)
            return MergeResult(success=False, message=f"转码文件 {i+1} ({f.name}) 失败: {err}")

    # Stage 2: Write concat list and merge
    list_fd, list_path = tempfile.mkstemp(suffix=".txt")
    os.close(list_fd)
    list_p = Path(list_path)

    try:
        with open(list_p, "w", encoding="utf-8") as lf:
            for tp in temp_files:
                safe_path = str(tp).replace("\\", "/")
                lf.write(f"file '{safe_path}'\n")

        cmd = [
            str(ffmpeg_bin), "-y",
            "-f", "concat",
            "-safe", "0",
            "-i", str(list_p),
        ]

        if target_format == "mp3":
            cmd += ["-codec:a", "libmp3lame", "-b:a", bitrate]
        elif target_format == "flac":
            cmd += ["-codec:a", "flac"]
        elif target_format == "wav":
            cmd += ["-codec:a", "pcm_s16le"]
        elif target_format in ("aac", "m4a"):
            cmd += ["-codec:a", "aac", "-b:a", bitrate]
        elif target_format == "ogg":
            cmd += ["-codec:a", "libvorbis", "-b:a", bitrate]
        elif target_format == "opus":
            cmd += ["-codec:a", "libopus", "-b:a", bitrate]
        else:
            cmd += ["-codec:a", "libmp3lame", "-b:a", bitrate]

        cmd.append(str(out_path))
        rc, err = _run_ffmpeg(cmd, ffmpeg_bin)

        if rc != 0:
            err_lines = err.splitlines()
            if err_lines:
                last = err_lines[-1]
                if "No such file" in last:
                    return MergeResult(success=False, message="找不到输入文件，请检查文件路径")
                if "Invalid data" in last or "Invalid argument" in last:
                    return MergeResult(success=False, message="输入文件格式无效或已损坏")
            return MergeResult(success=False, message=err_lines[-1] if err_lines else "合并失败")

        return MergeResult(success=True, output=out_path, message=f"-> {out_path.name}")

    finally:
        list_p.unlink(missing_ok=True)
        _cleanup_temps(temp_files)


def _cleanup_temps(files: list[Path]):
    for f in files:
        f.unlink(missing_ok=True)
