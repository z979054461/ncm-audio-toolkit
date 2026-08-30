"""一键发布: 构建 exe + 编译安装程序.

用法:
    python make_release.py [ncmdump.exe路径] [ffmpeg.exe路径]
"""

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

ISCC_CANDIDATES = [
    r"C:\Program Files (x86)\Inno Setup 6\ISCC.exe",
    r"C:\Program Files\Inno Setup 6\ISCC.exe",
    Path.home() / "AppData" / "Local" / "Programs" / "Inno Setup 6" / "ISCC.exe",
]


def find_iscc() -> Path | None:
    import shutil
    found = shutil.which("iscc")
    if found:
        return Path(found)
    for c in ISCC_CANDIDATES:
        p = Path(c)
        if p.is_file():
            return p
    return None


def main():
    args = sys.argv[1:]
    ncm_src = args[0] if len(args) >= 1 else None
    ffm_src = args[1] if len(args) >= 2 else None

    # ── Step 1: build exe ──────────────────────────────
    print("=" * 50)
    print("[1/2] 构建 exe (PyInstaller)")
    print("=" * 50)
    build_cmd = [sys.executable, "build.py"]
    if ncm_src:
        build_cmd.append(ncm_src)
    if ffm_src:
        build_cmd.append(ffm_src)
    subprocess.run(build_cmd, check=True, cwd=ROOT)

    exe = ROOT / "dist" / "audio-toolbox.exe"
    if not exe.is_file():
        print("[错误] 未生成 dist/audio-toolbox.exe")
        sys.exit(1)

    # ── Step 2: compile installer ──────────────────────
    print("\n" + "=" * 50)
    print("[2/2] 编译安装程序 (Inno Setup)")
    print("=" * 50)
    iscc = find_iscc()
    if not iscc:
        print("[错误] 未找到 ISCC.exe。请安装 Inno Setup 6:")
        print("  winget install JRSoftware.InnoSetup")
        sys.exit(1)
    print(f"ISCC: {iscc}")

    subprocess.run([str(iscc), "installer.iss"], check=True, cwd=ROOT)

    # ── Report ─────────────────────────────────────────
    release_dir = ROOT / "release"
    installers = list(release_dir.glob("*.exe"))
    print("\n" + "=" * 50)
    print("发布完成！产物:")
    for f in installers:
        print(f"  {f}  ({f.stat().st_size / 1024 / 1024:.1f} MB)")
    print("=" * 50)


if __name__ == "__main__":
    main()
