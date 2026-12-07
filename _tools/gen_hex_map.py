# -*- coding: utf-8 -*-
"""
空白战术地图底图生成器（《夺宝猫奇兵》修订项目）
规格：_交换/out/20261207_glm_地图与图例规格.md
- 15 列 × 15 行，平顶六角（flat-top），奇数列向下错半格（odd-q）
- 列标 A–O（左→右），行标 1–15（上→下）
- 白底浅灰线，黑白复印生存；图例区留白由 GEMINI 排版
署名：GLM
"""
import math
from PIL import Image, ImageDraw, ImageFont

S = 78.0                     # 六角外接圆半径（中心到角）
SQ3 = math.sqrt(3.0)
COLS, ROWS = 15, 15
MX, MY = 150.0, 170.0        # 网格左上留白
W = int(MX + S + 1.5 * S * (COLS - 1) + S + 190)
H = int(MY + 15.5 * SQ3 * S + 150)

img = Image.new("RGB", (W, H), "white")
d = ImageDraw.Draw(img)

LINE = (140, 140, 140)       # 浅灰格线（复印后仍可辨，又不压手写）
DARK = (40, 40, 40)

def font(size):
    for name in ("msyh.ttc", "msyhbd.ttc", "simhei.ttf", "simsun.ttc"):
        try:
            return ImageFont.truetype("C:/Windows/Fonts/" + name, size)
        except OSError:
            continue
    return ImageFont.load_default()

f_title = font(46)
f_label = font(30)
f_sign  = font(24)

def hex_points(cx, cy):
    """平顶六角：角在 0°/60°/…/300°（顶边为平边）"""
    return [(cx + S * math.cos(math.radians(a)),
             cy + S * math.sin(math.radians(a))) for a in range(0, 360, 60)]

# —— 网格：列 q（0–14 → A–O），列内行 r（0–14 → 1–15），奇数列下移半格 ——
for q in range(COLS):
    cx = MX + S + 1.5 * S * q
    dy = (SQ3 / 2.0 * S) if q % 2 else 0.0
    for r in range(ROWS):
        cy = MY + SQ3 / 2.0 * S + SQ3 * S * r + dy
        d.polygon(hex_points(cx, cy), outline=LINE, width=2)

# —— 坐标标签：列 A–O 上方；行 1–15 左右两侧 ——
# 行号印在偶数列（A、C、E…）所在行首位置：odd-q 偏移下奇数列下移半格，
# 行号若取奇偶中间位，A1 那排会既不属 A 列也不属 B 列（读者易混）。
# 对准偶数列后「A1 = A 列第 1 格」无歧义。
letters = "ABCDEFGHIJKLMNO"
for q in range(COLS):
    cx = MX + S + 1.5 * S * q
    d.text((cx, MY - 52), letters[q], fill=DARK, font=f_label, anchor="mm")
for r in range(ROWS):
    cy_even = MY + SQ3 / 2.0 * S + SQ3 * S * r   # 偶数列（q=0, A 列）该行的 y
    d.text((MX - 58, cy_even), str(r + 1), fill=DARK, font=f_label, anchor="mm")
    d.text((W - 108, cy_even), str(r + 1), fill=DARK, font=f_label, anchor="mm")

# —— 图框边注明行号对位 ——
d.text((MX - 58, MY - 52), "行号对准偶数列", fill=(120, 120, 120),
       font=f_sign, anchor="mm")
d.text((W - 108, MY - 52), "行号对准偶数列", fill=(120, 120, 120),
       font=f_sign, anchor="mm")

# —— 标题与署名 ——
d.text((W / 2, 56), "空白战术地图（15×15 六角格 · 平顶 · 列 A–O / 行 1–15）",
       fill=DARK, font=f_title, anchor="mm")
d.text((W - 60, H - 46),
       "底图生成：GLM（Python/Pillow）· 2026-12-07 · 《夺宝猫奇兵》修订项目",
       fill=(120, 120, 120), font=f_sign, anchor="rm")
d.text((60, H - 46),
       "地形与单位图例：见配套图例稿（GEMINI）",
       fill=(120, 120, 120), font=f_sign, anchor="lm")
d.text((60, H - 78),
       "行号对准偶数列：A1 指 A 列第 1 格",
       fill=(120, 120, 120), font=f_sign, anchor="lm")
out = r"E:\documents_txtandword\_交换\out\空白战术地图_15x15_底图_行号对位偶数列.png"
img.save(out, "PNG")
print("saved:", out, img.size)
