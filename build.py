import subprocess
import sys
from pathlib import Path


def main():
    # Optional: pass paths to ncmdump/ffmpeg to bundle them inside the exe
    # Usage: python build.py [ncmdump.exe] [ffmpeg.exe]
    args = sys.argv[1:]
    ncm_src = Path(args[0]) if len(args) >= 1 and Path(args[0]).is_file() else None
    ffm_src = Path(args[1]) if len(args) >= 2 and Path(args[1]).is_file() else None

    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--onefile",
        "--windowed",
        "--name", "ncm-toolkit",
        "--clean",
        "--hidden-import", "tkinterdnd2",
    ]

    if ncm_src:
        cmd += ["--add-binary", f"{ncm_src};."]
        print(f"[Bundle] ncmdump: {ncm_src}")
    if ffm_src:
        cmd += ["--add-binary", f"{ffm_src};."]
        print(f"[Bundle] ffmpeg: {ffm_src}")

    cmd.append("ncm_toolkit/gui.py")
    print(f"[Build] {' '.join(cmd)}")
    subprocess.run(cmd, check=True)

    print("\n[Done] dist/ncm-toolkit.exe ready.")
    if ncm_src or ffm_src:
        print("[Info] 已捆绑工具，用户无需额外安装任何依赖。")


if __name__ == "__main__":
    main()
