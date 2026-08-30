"""把源 PNG 转成多尺寸 app.ico + 窗口用 app.png。

自动裁切外围透明/白边，然后拉伸填满正方形画布，
避免桌面图标出现圆角容器白边。

用法: python make_icon.py <源png路径>
"""

import sys
from pathlib import Path

from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"

# 被认为是"背景"的颜色容差（用于裁切白边）
BG_TOLERANCE = 30


def _is_bg(pixel: tuple, threshold: int = 255 - BG_TOLERANCE) -> bool:
    """判断一个像素是否接近白色或完全透明。"""
    r, g, b, a = pixel
    return a < BG_TOLERANCE or (r > threshold and g > threshold and b > threshold)


def crop_to_content(img: Image.Image) -> Image.Image:
    """裁切掉四周的透明/白色背景，只保留图标内容。"""
    pixels = img.load()
    w, h = img.size
    left, top, right, bottom = w, h, 0, 0

    # 找左/右边界：逐列扫描，找到第一个非背景列
    for x in range(w):
        for y in range(0, h, max(1, h // 200)):
            if not _is_bg(pixels[x, y]):
                left = min(left, x)
                right = max(right, x)
                break

    # 找上/下边界：逐行扫描
    for y in range(h):
        for x in range(0, w, max(1, w // 200)):
            if not _is_bg(pixels[x, y]):
                top = min(top, y)
                bottom = max(bottom, y)
                break

    if right < left or bottom < top:
        return img
    return img.crop((left, top, right + 1, bottom + 1))


def fill_square(img: Image.Image, size: int = 1024) -> Image.Image:
    """把裁切后的内容拉伸到 size×size，让渐变直接到边。"""
    return img.resize((size, size), Image.LANCZOS)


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

    # 1. 裁切白边/透明边
    cropped = crop_to_content(img)
    print(f"[裁切] {img.size} → {cropped.size}")

    # 2. 拉伸填满 1024×1024
    filled = fill_square(cropped, 1024)

    # 窗口图标（512px PNG）
    png_out = ASSETS / "app.png"
    filled.resize((512, 512), Image.LANCZOS).save(png_out)
    print(f"[OK] {png_out}")

    # 多尺寸 ICO
    sizes = [(16, 16), (24, 24), (32, 32), (48, 48),
             (64, 64), (128, 128), (256, 256)]
    ico_out = ASSETS / "app.ico"
    filled.save(ico_out, format="ICO", sizes=sizes)
    print(f"[OK] {ico_out}")


if __name__ == "__main__":
    main()
