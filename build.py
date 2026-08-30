import subprocess
import sys


def main():
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--onefile",
        "--windowed",
        "--name", "ncm-toolkit",
        "--clean",
        "--hidden-import", "tkinterdnd2",
        "ncm_toolkit/gui.py",
    ]
    print(f"[Build] {' '.join(cmd)}")
    subprocess.run(cmd, check=True)
    print("\n[Done] dist/ncm-toolkit.exe ready.")


if __name__ == "__main__":
    main()
