import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path


@dataclass
class DecryptResult:
    success: bool
    output: Path | None = None
    message: str = ""


def find_executable(name: str, custom_path: str | None = None) -> Path | None:
    if custom_path:
        p = Path(custom_path)
        return p if p.is_file() else None
    found = shutil.which(name)
    return Path(found) if found else None


def _creation_flags():
    if sys.platform == "win32":
        return subprocess.CREATE_NO_WINDOW
    return 0


def decrypt_file(
    ncm_path: Path,
    output_dir: Path | None,
    ncmdump_bin: Path,
    remove_original: bool = False,
) -> DecryptResult:
    cmd = [str(ncmdump_bin), str(ncm_path)]
    if output_dir:
        output_dir.mkdir(parents=True, exist_ok=True)
        cmd += ["-o", str(output_dir)]
    if remove_original:
        cmd.append("-m")

    result = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                            creationflags=_creation_flags())

    for line in result.stdout.splitlines():
        if "[Done]" in line and "->" in line:
            out_part = line.split("->", 1)[1].strip().strip("'\"")
            return DecryptResult(success=True, output=Path(out_part), message=f"-> {Path(out_part).name}")

    if result.returncode != 0:
        err = result.stderr.strip() or result.stdout.strip()
        return DecryptResult(success=False, message=err or "decryption failed")
    return DecryptResult(success=False, message="no output from ncmdump")


def decrypt_directory(
    source_dir: Path,
    output_dir: Path | None,
    ncmdump_bin: Path,
    recursive: bool = False,
    remove_original: bool = False,
) -> list[DecryptResult]:
    cmd = [str(ncmdump_bin), "-d", str(source_dir)]
    if output_dir:
        output_dir.mkdir(parents=True, exist_ok=True)
        cmd += ["-o", str(output_dir)]
    if recursive:
        cmd.append("-r")
    if remove_original:
        cmd.append("-m")

    result = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                            creationflags=_creation_flags())
    results = []

    for line in result.stdout.splitlines():
        if "[Done]" in line and "->" in line:
            out_part = line.split("->", 1)[1].strip().strip("'\"")
            results.append(DecryptResult(success=True, output=Path(out_part), message=f"-> {Path(out_part).name}"))

    if not results and result.returncode != 0:
        err = result.stderr.strip() or result.stdout.strip()
        results.append(DecryptResult(success=False, message=err or "directory decryption failed"))

    return results
