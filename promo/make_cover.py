"""生成小红书封面图：大字标题 + 圆角截图 + 底部引导贴纸。"""

from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1242, 1656  # 小红书 3:4
BG = (17, 18, 23)
ACCENT = (76, 194, 255)
YELLOW = (255, 210, 63)
WHITE = (238, 239, 243)
DIM = (154, 154, 163)

FONT_B = "C:/Windows/Fonts/msyhbd.ttc"
FONT_R = "C:/Windows/Fonts/msyh.ttc"

def font(path, size):
    return ImageFont.truetype(path, size, index=0)

def text_w(d, text, f):
    return d.textlength(text, font=f)

def center_text(d, y, text, f, fill):
    x = (W - text_w(d, text, f)) / 2
    d.text((x, y), text, font=f, fill=fill)

def rounded_mask(size, radius):
    m = Image.new("L", size, 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, size[0] - 1, size[1] - 1], radius=radius, fill=255)
    return m

canvas = Image.new("RGB", (W, H), BG)
d = ImageDraw.Draw(canvas)

# ── 背景点缀：两个模糊光斑 ──────────────────────────
glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
gd = ImageDraw.Draw(glow)
gd.ellipse([-260, -300, 560, 520], fill=(76, 194, 255, 34))
gd.ellipse([W - 520, H - 560, W + 300, H + 260], fill=(122, 92, 255, 30))
glow = glow.filter(ImageFilter.GaussianBlur(90))
canvas = Image.alpha_composite(canvas.convert("RGBA"), glow)
d = ImageDraw.Draw(canvas)

# ── 顶部小标签 ─────────────────────────────────────
pill_f = font(FONT_B, 34)
pill_text = "免费开源 · 免配置 · Windows"
pw = text_w(d, pill_text, pill_f) + 72
px = (W - pw) / 2
py = 96
d.rounded_rectangle([px, py, px + pw, py + 66], radius=33, outline=ACCENT, width=3)
d.text((px + 36, py + 12), pill_text, font=pill_f, fill=ACCENT)

# ── 主标题两行 ─────────────────────────────────────
t1_f = font(FONT_B, 96)
center_text(d, 216, "网易云灰标歌曲", t1_f, WHITE)

t2_f = font(FONT_B, 96)
seg = [("一键转成 ", WHITE), ("MP3", YELLOW), (" 了", WHITE)]
total = sum(text_w(d, s, t2_f) for s, _ in seg)
x = (W - total) / 2
for s, c in seg:
    d.text((x, 352), s, font=t2_f, fill=c)
    x += text_w(d, s, t2_f)

# ── 副标题 ────────────────────────────────────────
sub_f = font(FONT_R, 38)
center_text(d, 500, "NCM解码 ｜ 格式转换 ｜ 裁剪合并 ｜ 标签编辑", sub_f, DIM)

# ── 中部截图（圆角 + 描边 + 阴影）──────────────────
shot = Image.open("E:/workspace/ncm-audio-toolkit/assets/screenshots/app-dark.png").convert("RGBA")
target_w = 1100
target_h = int(shot.height * target_w / shot.width)
shot = shot.resize((target_w, target_h), Image.LANCZOS)

sx = (W - target_w) // 2
sy = 596
radius = 28

shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
sd = ImageDraw.Draw(shadow)
sd.rounded_rectangle([sx - 6, sy + 10, sx + target_w + 6, sy + target_h + 16],
                     radius=radius + 6, fill=(0, 0, 0, 150))
shadow = shadow.filter(ImageFilter.GaussianBlur(22))
canvas = Image.alpha_composite(canvas, shadow)

mask = rounded_mask(shot.size, radius)
canvas.paste(shot, (sx, sy), mask)
d = ImageDraw.Draw(canvas)
d.rounded_rectangle([sx, sy, sx + target_w - 1, sy + target_h - 1],
                    radius=radius, outline=(58, 60, 70), width=2)

# ── 底部贴纸两枚 ───────────────────────────────────
by = sy + target_h + 56
b1_f = font(FONT_B, 40)
b2_f = font(FONT_B, 40)

b1 = "6 大功能 · 拖拽即用"
b2 = "私信「音频」领取"
w1 = text_w(d, b1, b1_f) + 88
w2 = text_w(d, b2, b2_f) + 88
gap = 40
x1 = (W - w1 - w2 - gap) / 2
x2 = x1 + w1 + gap

d.rounded_rectangle([x1, by, x1 + w1, by + 88], radius=44, fill=(40, 42, 52))
d.text((x1 + 44, by + 19), b1, font=b1_f, fill=WHITE)

d.rounded_rectangle([x2, by, x2 + w2, by + 88], radius=44, fill=ACCENT)
d.text((x2 + 44, by + 19), b2, font=b2_f, fill=(15, 16, 20))

out = "E:/workspace/ncm-audio-toolkit/promo/xhs-cover.png"
canvas.convert("RGB").save(out, quality=95)
print("saved:", out)
print("size:", Image.open(out).size)
