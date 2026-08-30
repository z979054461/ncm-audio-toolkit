import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main():
    args = sys.argv[1:]
    embed = "--embed" in args
    paths = [a for a in args if a != "--embed"]

    ncm_src = Path(paths[0]) if len(paths) >= 1 and Path(paths[0]).is_file() else None
    ffm_src = Path(paths[1]) if len(paths) >= 2 and Path(paths[1]).is_file() else None

    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--onefile",
        "--windowed",
        "--name", "audio-toolbox",
        "--clean",
        "--icon", "assets/app.ico",
        "--add-data", "assets/app.png;assets",
        "--hidden-import", "tkinterdnd2",
        "--hidden-import", "mutagen",
        "--hidden-import", "sv_ttk",
        "--hidden-import", "ncm_toolkit",
        "--hidden-import", "ncm_toolkit.tabs",
        "--hidden-import", "numpy",
        "--hidden-import", "sounddevice",
        "--hidden-import", "cffi",
        "--hidden-import", "pycparser",
        "--paths", ".",
    ]

    if embed:
        # 绿色单文件模式：把工具内置进 exe
        if ncm_src:
            cmd += ["--add-binary", f"{ncm_src};."]
            print(f"[Bundle] ncmdump: {ncm_src}")
        if ffm_src:
            cmd += ["--add-binary", f"{ffm_src};."]
            print(f"[Bundle] ffmpeg: {ffm_src}")
    else:
        print("[Mode] 分文件模式：主程序 + 独立工具（供安装程序使用）")

    cmd.append("run.py")
    print(f"[Build] {' '.join(cmd)}")
    subprocess.run(cmd, check=True)

    dist = ROOT / "dist"
    if not embed:
        # 把工具拷贝到 dist/，与主程序同目录
        for src in (ncm_src, ffm_src):
            if src:
                shutil.copy2(src, dist / src.name)
                print(f"[Copy] {src.name} -> dist/")

    print(f"\n[Done] dist/audio-toolbox.exe ready.")


if __name__ == "__main__":
    main()
