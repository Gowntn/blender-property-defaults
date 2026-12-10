# -*- coding: utf-8 -*-
"""生成 Blender 扩展商店所需的图标与封面图。"""
import os
from PIL import Image, ImageDraw, ImageFont

OUT = r"D:\AIGC测试文件夹\deepseek-harness工作区\属性默认值插件\assets"
os.makedirs(OUT, exist_ok=True)

FONTS = [
    r"C:\Windows\Fonts\segoeui.ttf",
    r"C:\Windows\Fonts\msyh.ttc",
    r"C:\Windows\Fonts\arial.ttf",
]
FONTS_BOLD = [
    r"C:\Windows\Fonts\seguisb.ttf",
    r"C:\Windows\Fonts\msyhbd.ttc",
    r"C:\Windows\Fonts\arialbd.ttf",
]
FONT_CJK = [r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\simhei.ttf"]


def pick(cands, size):
    for path in cands:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except OSError:
                continue
    return ImageFont.load_default()


# 调色板
BG_TOP = (34, 44, 54)
BG_BOT = (18, 24, 30)
TRACK = (52, 66, 79)
TRACK_DIM = (41, 52, 62)
ACCENT = (232, 125, 13)
ACCENT_DIM = (150, 84, 14)
WHITE = (245, 248, 250)
GREY = (150, 168, 182)
CARD = (27, 36, 44)
CARD_LINE = (48, 62, 75)


def vgrad(w, h, top, bot):
    img = Image.new("RGB", (1, h))
    px = img.load()
    for y in range(h):
        t = y / max(1, h - 1)
        px[0, y] = tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
    return img.resize((w, h))


# ------------------------------------------------------------------ 图标
def make_icon():
    S = 1024
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    card = Image.new("RGBA", (S, S), (0, 0, 0, 0))

    bg = vgrad(S, S, BG_TOP, (26, 34, 42)).convert("RGBA")
    mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, S - 1, S - 1], radius=220, fill=255)
    card.paste(bg, (0, 0), mask)

    d = ImageDraw.Draw(card)
    # 三行"属性行"：上下暗淡，中间高亮
    def track(y, w, color, h=34):
        x0 = S // 2 - w // 2
        d.rounded_rectangle([x0, y, x0 + w, y + h], radius=h // 2, fill=color)

    track(250, 560, TRACK_DIM, 30)
    track(700, 500, TRACK_DIM, 30)

    # 主行
    main_y, main_h, main_w = 470, 84, 660
    x0 = S // 2 - main_w // 2
    d.rounded_rectangle([x0, main_y, x0 + main_w, main_y + main_h],
                        radius=main_h // 2, fill=TRACK)
    knob_cx = x0 + int(main_w * 0.62)
    d.rounded_rectangle([x0, main_y, knob_cx, main_y + main_h],
                        radius=main_h // 2, fill=ACCENT_DIM)

    # 旋钮 + 对勾
    r = 74
    cy = main_y + main_h // 2
    d.ellipse([knob_cx - r, cy - r, knob_cx + r, cy + r], fill=ACCENT)
    d.line([knob_cx - 30, cy + 2, knob_cx - 8, cy + 24], fill=(255, 255, 255), width=13)
    d.line([knob_cx - 8, cy + 24, knob_cx + 34, cy - 22], fill=(255, 255, 255), width=13)

    icon = card.resize((256, 256), Image.LANCZOS)
    icon.save(os.path.join(OUT, "icon_256.png"))

    # 大字预览，方便肉眼检查
    big = card.resize((512, 512), Image.LANCZOS)
    big.save(os.path.join(OUT, "icon_preview_512.png"))


# ------------------------------------------------------------------ 封面
def make_featured():
    W, H = 1920, 1080
    img = vgrad(W, H, (24, 32, 40), (13, 18, 23)).convert("RGB")
    d = ImageDraw.Draw(img)

    # 背景点阵
    for gy in range(0, H, 48):
        for gx in range(0, W, 48):
            d.point((gx, gy), fill=(32, 42, 52))

    # 左上角柔和光晕
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([-360, -420, 520, 300], fill=(232, 125, 13, 16))
    img = Image.alpha_composite(img.convert("RGBA"), glow).convert("RGB")
    d = ImageDraw.Draw(img)

    f_title = pick(FONTS_BOLD, 92)
    f_sub = pick(FONT_CJK, 46)
    f_body = pick(FONTS, 30)
    f_small = pick(FONTS, 22)
    f_row = pick(FONTS, 26)
    f_rowb = pick(FONTS_BOLD, 26)

    # ---- 左侧文案 ----
    x = 120
    d.text((x, 210), "Property Defaults", font=f_title, fill=WHITE, anchor="la")
    d.text((x, 330), "属性默认值", font=f_sub, fill=ACCENT, anchor="la")

    lines = [
        "Right-click any property  →  Save as Default",
        "New materials, lights and objects pick it up automatically",
        "Preset packs: export / import with conflict check",
    ]
    y = 470
    for line in lines:
        d.ellipse([x + 2, y + 11, x + 12, y + 21], fill=ACCENT)
        d.text((x + 30, y), line, font=f_body, fill=(196, 210, 221), anchor="la")
        y += 64

    d.text((x, 760), "Blender 5.3+   ·   GPL-3.0-or-later   ·   github.com/Gowntn/blender-property-defaults",
           font=f_small, fill=(110, 128, 143), anchor="la")

    # ---- 右侧面板模拟 ----
    px0, py0, px1, py1 = 980, 150, 1840, 930
    d.rounded_rectangle([px0, py0, px1, py1], radius=26, fill=CARD, outline=CARD_LINE, width=2)

    d.text((px0 + 34, py0 + 28), "Preferences  »  Add-ons", font=f_row, fill=GREY, anchor="la")
    d.line([px0 + 34, py0 + 78, px1 - 34, py0 + 78], fill=CARD_LINE, width=2)

    def fit(text, font, max_w):
        if d.textbbox((0, 0), text, font=font)[2] <= max_w:
            return text
        while text and d.textbbox((0, 0), text + "…", font=font)[2] > max_w:
            text = text[:-1]
        return text + "…"

    def group(yy, label):
        d.text((px0 + 34, yy), label, font=f_rowb, fill=ACCENT, anchor="la")

    def row(yy, name, value, dim=False):
        col = (150, 165, 178) if not dim else (112, 126, 138)
        # 勾选框
        d.rounded_rectangle([px0 + 34, yy + 6, px0 + 58, yy + 30], radius=6,
                            fill=(70, 88, 103) if not dim else (54, 68, 80))
        d.line([px0 + 40, yy + 18, px0 + 46, yy + 25], fill=WHITE, width=3)
        d.line([px0 + 46, yy + 25, px0 + 54, yy + 12], fill=WHITE, width=3)

        # 值胶囊（先算，给标签留空间）
        tw = d.textbbox((0, 0), value, font=f_row)[2]
        cx1 = px1 - 150
        cx0 = cx1 - tw - 34
        d.rounded_rectangle([cx0, yy - 2, cx1, yy + 34], radius=8,
                            fill=(38, 50, 60), outline=(58, 74, 88))
        d.text((cx0 + 17, yy + 3), value, font=f_row, fill=(214, 226, 235), anchor="la")

        # 标签（按剩余宽度自动截断）
        label_x = px0 + 74
        max_w = cx0 - label_x - 24
        d.text((label_x, yy), fit(name, f_row, max_w), font=f_row, fill=col, anchor="la")

        # 应用按钮
        d.text((px1 - 96, yy + 2), "Apply", font=f_row, fill=(120, 150, 172), anchor="la")

    group(py0 + 120, "Material (2)")
    row(py0 + 170, "Displacement Method", "Displacement and Bump")
    row(py0 + 230, "Principled BSDF » Metallic", "0.85")

    group(py0 + 320, "Point Light (1)")
    row(py0 + 370, "Energy", "30.0")

    group(py0 + 460, "Camera (1)")
    row(py0 + 510, "Lens", "35 mm", dim=True)

    # 底部按钮
    d.rounded_rectangle([px0 + 34, py1 - 92, px1 - 34, py1 - 34], radius=10, fill=ACCENT)
    label = "Apply All to Current File"
    tw = d.textbbox((0, 0), label, font=f_rowb)[2]
    d.text(((px0 + px1 - tw) // 2, py1 - 82), label, font=f_rowb, fill=(20, 20, 20), anchor="la")

    img.save(os.path.join(OUT, "featured_1920x1080.png"), quality=95)
    img.resize((960, 540), Image.LANCZOS).save(os.path.join(OUT, "featured_preview_960.png"))


make_icon()
make_featured()
print("OK")
for f in sorted(os.listdir(OUT)):
    p = os.path.join(OUT, f)
    print(f, os.path.getsize(p))


# ------------------------------------------------------------------ Superhive 用 2:1 封面
def make_featured_2to1():
    W, H = 1600, 800
    img = vgrad(W, H, (24, 32, 40), (13, 18, 23)).convert("RGB")
    d = ImageDraw.Draw(img)
    for gy in range(0, H, 40):
        for gx in range(0, W, 40):
            d.point((gx, gy), fill=(32, 42, 52))

    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse([-300, -340, 420, 240], fill=(232, 125, 13, 16))
    img = Image.alpha_composite(img.convert("RGBA"), glow).convert("RGB")
    d = ImageDraw.Draw(img)

    f_title = pick(FONTS_BOLD, 70)
    f_sub = pick(FONT_CJK, 34)
    f_body = pick(FONTS, 23)
    f_small = pick(FONTS, 18)
    f_row = pick(FONTS, 21)
    f_rowb = pick(FONTS_BOLD, 21)

    x = 78
    d.text((x, 108), "Property Defaults", font=f_title, fill=WHITE, anchor="la")
    d.text((x, 196), "属性默认值", font=f_sub, fill=ACCENT, anchor="la")

    y = 296
    for line in (
        "Right-click any property  →  Save as Default",
        "New materials pick it up automatically",
        "Preset packs with conflict check",
    ):
        d.ellipse([x + 2, y + 8, x + 10, y + 16], fill=ACCENT)
        d.text((x + 24, y), line, font=f_body, fill=(196, 210, 221), anchor="la")
        y += 52

    d.text((x, 700), "Blender 5.3+   ·   GPL-3.0-or-later   ·   github.com/Gowntn/blender-property-defaults",
           font=f_small, fill=(110, 128, 143), anchor="la")

    px0, py0, px1, py1 = 800, 70, 1520, 730
    d.rounded_rectangle([px0, py0, px1, py1], radius=22, fill=CARD, outline=CARD_LINE, width=2)
    d.text((px0 + 26, py0 + 22), "Preferences  »  Add-ons", font=f_row, fill=GREY, anchor="la")
    d.line([px0 + 26, py0 + 62, px1 - 26, py0 + 62], fill=CARD_LINE, width=2)

    def fit(text, font, max_w):
        if d.textbbox((0, 0), text, font=font)[2] <= max_w:
            return text
        while text and d.textbbox((0, 0), text + "…", font=font)[2] > max_w:
            text = text[:-1]
        return text + "…"

    def row(yy, name, value):
        d.rounded_rectangle([px0 + 26, yy + 5, px0 + 46, yy + 25], radius=5, fill=(70, 88, 103))
        d.line([px0 + 31, yy + 15, px0 + 36, yy + 21], fill=WHITE, width=3)
        d.line([px0 + 36, yy + 21, px0 + 43, yy + 10], fill=WHITE, width=3)

        tw = d.textbbox((0, 0), value, font=f_row)[2]
        cx1 = px1 - 120
        cx0 = cx1 - tw - 26
        d.rounded_rectangle([cx0, yy - 1, cx1, yy + 29], radius=7, fill=(38, 50, 60), outline=(58, 74, 88))
        d.text((cx0 + 13, yy + 3), value, font=f_row, fill=(214, 226, 235), anchor="la")

        label_x = px0 + 58
        d.text((label_x, yy), fit(name, f_row, cx0 - label_x - 18), font=f_row, fill=(150, 165, 178), anchor="la")
        d.text((px1 - 78, yy + 2), "Apply", font=f_row, fill=(120, 150, 172), anchor="la")

    def group(yy, label):
        d.text((px0 + 26, yy), label, font=f_rowb, fill=ACCENT, anchor="la")

    group(py0 + 92, "Material (2)")
    row(py0 + 130, "Displacement Method", "Displacement and Bump")
    row(py0 + 178, "Principled BSDF » Metallic", "0.85")
    group(py0 + 240, "Point Light (1)")
    row(py0 + 278, "Energy", "30.0")
    group(py0 + 340, "Camera (1)")
    row(py0 + 378, "Lens", "35 mm")

    d.rounded_rectangle([px0 + 26, py1 - 72, px1 - 26, py1 - 26], radius=9, fill=ACCENT)
    label = "Apply All to Current File"
    tw = d.textbbox((0, 0), label, font=f_rowb)[2]
    d.text(((px0 + px1 - tw) // 2, py1 - 64), label, font=f_rowb, fill=(20, 20, 20), anchor="la")

    img.save(os.path.join(OUT, "featured_1600x800_superhive.png"), quality=95)


make_featured_2to1()
