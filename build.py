import subprocess
import sys
from pathlib import Path


def main():
    args = sys.argv[1:]
    ncm_src = Path(args[0]) if len(args) >= 1 and Path(args[0]).is_file() else None
    ffm_src = Path(args[1]) if len(args) >= 2 and Path(args[1]).is_file() else None

    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--onefile",
        "--windowed",
        "--name", "audio-toolbox",
        "--clean",
        "--hidden-import", "tkinterdnd2",
        "--hidden-import", "mutagen",
        "--hidden-import", "ncm_toolkit",
        "--hidden-import", "ncm_toolkit.tabs",
        "--paths", ".",
    ]

    if ncm_src:
        cmd += ["--add-binary", f"{ncm_src};."]
        print(f"[Bundle] ncmdump: {ncm_src}")
    if ffm_src:
        cmd += ["--add-binary", f"{ffm_src};."]
        print(f"[Bundle] ffmpeg: {ffm_src}")

    cmd.append("run.py")
    print(f"[Build] {' '.join(cmd)}")
    subprocess.run(cmd, check=True)

    print("\n[Done] dist/audio-toolbox.exe ready.")


if __name__ == "__main__":
    main()
