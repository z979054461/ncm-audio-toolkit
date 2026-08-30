"""把源 PNG 转成多尺寸 app.ico + 窗口用 app.png。

用法: python make_icon.py <源png路径>
"""

import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"


def main():
    if len(sys.argv) < 2:
        print("用法: python make_icon.py <源png路径>")
        sys.exit(1)
    src = Path(sys.argv[1])
    if not src.is_file():
        print(f"[错误] 找不到 {src}")
        sys.exit(1)

    ASSETS.mkdir(exist_ok=True)
    img = Image.open(src).convert("RGBA")

    # 窗口图标（512px PNG）
    png_out = ASSETS / "app.png"
    img.resize((512, 512), Image.LANCZOS).save(png_out)
    print(f"[OK] {png_out}")

    # 多尺寸 ICO
    sizes = [(16, 16), (24, 24), (32, 32), (48, 48),
             (64, 64), (128, 128), (256, 256)]
    ico_out = ASSETS / "app.ico"
    img.save(ico_out, format="ICO", sizes=sizes)
    print(f"[OK] {ico_out}")


if __name__ == "__main__":
    main()
