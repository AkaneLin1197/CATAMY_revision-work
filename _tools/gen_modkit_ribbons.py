#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""【模组套件 5/14】勋表 A4 单页（12 枚，SVG 矢量重画）。

内容来源：**勋章名与效果直接解析 `text/06_提升等级.md`**（§四「勋章共 12 种」表）；
**条纹配色与中央徽记沿用 `_tools/gen_ribbons.py` 的 MEDALS 定义**（作者 12-10 裁定
「三套配色与徽记规范按推定稿执行，后续十一套沿用」）——图案逐笔照搬，不发明新图案。

⚠️ 旧稿有 20 枚，正文只有 **12 枚**——按「内容从正文解析」，
    **本稿只做正文有的 12 枚**；旧稿多出的 8 枚（优异军团章 / 白瞳科研奖章 /
    大突击行动纪念章 / 神射手奖章 / 圣勒梅奖章 / 近战奖章 / 忠诚守护勋章 /
    忠诚服役章）**正文没有，未收入**。

用法：python _tools/gen_modkit_ribbons.py
产物：_交换/out/美术素材_模组套件/勋表_A4_300dpi.png + .svg
"""
import argparse
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import modkit_core as mk
from modkit_core import (BLUE, BOT, CONTENT_W, CRIMSON, GOLD, GREEN, INK, L,
                         PANEL_BG, PURPLE, R, RULE, SOFT_FILL, SUB, T)

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "_交换" / "out" / "美术素材_模组套件"
SRC = ROOT / "text" / "06_提升等级.md"

# 正文 12 枚勋章 → 旧稿 MEDALS 的 id（图案与配色沿用旧稿）
TEXT_TO_LEGACY = {
    "战伤勋章": "01_wound",
    "服役奖章": "02_service",
    "铁星勋章": "03_iron_star",
    "金冠奖章": "04_golden_crown",
    "血亲纪念章": "05_kinship",
    "突击作战奖章": "08_assault",
    "铁爪突击章": "11_iron_claw",
    "霜原远征章": "16_tundra_exp",
    "破魔奖章": "17_anti_sorcery",
    "征战三席勋章": "18_three_campaigns",
    "三大真理英勇勋章": "19_three_truths_hero",
    "帝国星芒勋章": "20_empire_star",
}


def parse_medals() -> list[dict]:
    """解析 06 章勋章表（12 种）：名称 / 授予条件 / 效果。"""
    text = SRC.read_text(encoding="utf-8")
    sec = text.split("**勋章共 12 种**", 1)[-1]
    out = []
    for line in sec.splitlines():
        line = line.strip()
        m = re.match(r"^\|\s*\*\*(.+?)\*\*\s*\|\s*(.+?)\s*\|\s*(.+?)\s*\|$", line)
        if not m:
            continue
        name = m.group(1).strip()
        if name not in TEXT_TO_LEGACY:
            continue
        out.append({
            "name": name,
            "cond": m.group(2).strip(),
            "effect": m.group(3).strip(),
            "legacy": TEXT_TO_LEGACY[name],
        })
    return out


def draw_device_svg(c: mk.Page, cx: float, cy: float, radius: float,
                    kind: str, color_hex: str) -> None:
    """中央徽记——同 gen_ribbons.draw_device 的几何，逐笔转 SVG。

    ⚠️ 图案**一字未改**：只是把 Pillow 的画法换成 SVG 路径。
    """
    if kind == "none":
        return
    h = color_hex.lstrip("#")
    fill = tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    outline = (25, 25, 25)
    w_line = max(0.18, radius * 0.14)

    if kind == "star":
        pts = []
        for i in range(10):
            ang = math.radians(-90 + i * 36)
            r = radius if i % 2 == 0 else radius * 0.44
            pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
        c.polygon(pts, fill=fill, stroke=outline, w=w_line)
    elif kind == "burst":
        pts = []
        for i in range(16):
            ang = math.radians(-90 + i * 22.5)
            r = radius * 1.1 if i % 2 == 0 else radius * 0.42
            pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
        c.polygon(pts, fill=fill, stroke=outline, w=w_line)
    elif kind == "crown":
        pts = [(cx - radius, cy + radius * 0.65), (cx - radius, cy - radius * 0.35),
               (cx - radius * 0.45, cy + radius * 0.1), (cx, cy - radius * 0.7),
               (cx + radius * 0.45, cy + radius * 0.1), (cx + radius, cy - radius * 0.35),
               (cx + radius, cy + radius * 0.65)]
        c.polygon(pts, fill=fill, stroke=outline, w=w_line)
    elif kind == "cross":
        bar = radius * 0.36
        c.rect(cx - bar, cy - radius * 0.9, cx + bar, cy + radius * 0.9,
               fill=fill, stroke=outline, w=w_line)
        c.rect(cx - radius * 0.9, cy - bar, cx + radius * 0.9, cy + bar,
               fill=fill, stroke=outline, w=w_line)
    elif kind == "crossed":
        d = radius * 0.85
        c.line(cx - d, cy - d, cx + d, cy + d, color=outline, w=w_line * 1.6)
        c.line(cx - d, cy - d, cx + d, cy + d, color=fill, w=w_line)
        c.line(cx - d, cy + d, cx + d, cy - d, color=outline, w=w_line * 1.6)
        c.line(cx - d, cy + d, cx + d, cy - d, color=fill, w=w_line)
    elif kind == "eye":
        c.ellipse(cx, cy, radius, radius * 0.62, fill=fill, stroke=outline, w=w_line)
        c.ellipse(cx, cy, radius * 0.34, radius * 0.34, fill=outline)
    elif kind == "shrine":
        pts = [(cx, cy - radius * 0.92), (cx - radius * 0.88, cy + radius * 0.75),
               (cx + radius * 0.88, cy + radius * 0.75)]
        c.polygon(pts, fill=fill, stroke=outline, w=w_line)
    elif kind == "claw":
        for dx in (-0.62, 0.0, 0.62):
            c.line(cx + radius * dx - radius * 0.22, cy - radius * 0.8,
                   cx + radius * dx + radius * 0.26, cy + radius * 0.8,
                   color=fill, w=w_line * 1.5)
    elif kind == "laurel":
        # 月桂叶（开口环）——旧稿画法：两段弧 + 叶
        for sgn in (-1, 1):
            c.arc(cx, cy, radius * 0.92, radius * 0.92,
                  200 if sgn < 0 else -20, 340 if sgn < 0 else 160,
                  color=fill, w=w_line * 1.4)
    elif kind == "mask":
        c.rect(cx - radius * 0.62, cy - radius * 0.78,
               cx + radius * 0.62, cy + radius * 0.5,
               fill=fill, stroke=outline, w=w_line)
        c.ellipse(cx - radius * 0.34, cy - radius * 0.24, radius * 0.16, radius * 0.16,
                  fill=outline)
        c.ellipse(cx + radius * 0.34, cy - radius * 0.24, radius * 0.16, radius * 0.16,
                  fill=outline)
    else:
        raise RuntimeError(f"未实现的徽记：{kind}")


def draw_ribbon_svg(c: mk.Page, legacy: dict, x: float, y: float,
                    w: float, h: float) -> None:
    """画一枚勋带（横向色带 + 中央徽记）。

    条纹比例沿用旧稿 MEDALS 的 stripes 定义（相对宽度，浮点累加后换算）。
    """
    stripes = legacy.get("stripes") or []
    if not stripes:
        return
    total = sum(wt for _, wt in stripes)
    cx0 = x
    for hexcol, wt in stripes:
        seg_w = w * wt / total
        hx = hexcol.lstrip("#")
        col = tuple(int(hx[i:i + 2], 16) for i in (0, 2, 4))
        c.rect(cx0, y, cx0 + seg_w, y + h, fill=col)
        cx0 += seg_w
    # 外框
    c.rect(x, y, x + w, y + h, fill=None, stroke=(40, 38, 34), w=0.2)
    # 中央徽记
    dev = legacy.get("device") or ("none", None)
    kind, dcol = dev[0], dev[1]
    if kind != "none" and dcol:
        draw_device_svg(c, x + w / 2, y + h / 2, h * 0.34, kind, dcol)


def build(outline: bool = False):
    import gen_ribbons as gr

    page = mk.Page(outline=outline)
    medals = parse_medals()
    legacy_by_id = {m["id"]: m for m in gr.MEDALS}

    y = mk.page_header(
        page,
        "勋表",
        "《夺宝猫奇兵》· 第六章 勋章 12 种 ｜ 矢量重绘，缩到 A3 彩印不糊",
        accent=GOLD,
        tag="GM 发放",
    )

    # ── 网格：3 列 × 4 行 ────────────────────────────────────────
    cols, rows = 3, 4
    gap = 2.6
    cell_w = (CONTENT_W - gap * (cols - 1)) / cols
    body_top = y
    body_h = BOT - 6.0 - body_top
    cell_h = (body_h - gap * (rows - 1)) / rows

    rib_w = cell_w * 0.78
    rib_h = rib_w * 200 / 700      # 沿用旧稿勋带比例 700×200
    name_size = 3.8
    cond_size = 3.6

    for idx, m in enumerate(medals):
        r, c = idx // cols, idx % cols
        cx = L + c * (cell_w + gap)
        cy = body_top + r * (cell_h + gap)
        legacy = legacy_by_id[m["legacy"]]

        page.open_panel(f"勋 {m['name']}", cx, cy, cx + cell_w, cy + cell_h, kind="grid")
        page.rect(cx + 0.6, cy + 0.6, cx + cell_w - 0.6, cy + cell_h - 0.6,
                  fill=PANEL_BG, stroke=RULE, w=0.35, role="panel_bg")

        # 勋带（居中）
        rx = cx + (cell_w - rib_w) / 2
        ry = cy + 4.0
        draw_ribbon_svg(page, legacy, rx, ry, rib_w, rib_h)

        # 名称
        ny = ry + rib_h + 4.6
        for ln in page.wrap(m["name"], cell_w - 4.0, name_size, bold=True):
            page.text(cx + cell_w / 2, ny, ln, name_size, bold=True, color=INK,
                      anchor="middle")
            ny += name_size * 1.35

        # 类别标签（沿用旧稿 category：血火线/资历线/战斗线/最高荣誉…）
        cat = legacy.get("category") or ""
        if cat:
            page.text(cx + cell_w / 2, ny, f"【{cat}】", 3.6, bold=True,
                      color=GOLD, anchor="middle")
            ny += 3.6 * 1.35

        # 授予条件（小字）
        for ln in page.wrap(m["cond"], cell_w - 4.0, cond_size):
            page.text(cx + cell_w / 2, ny, ln, cond_size, color=SUB, anchor="middle")
            ny += cond_size * 1.32

        # 效果 / 说明——正文里有些是「无游戏效果；只是象征」，有些是纯说明
        # （如帝国星芒「玩家基本拿不到，但可以目击」），后者不作效果列。
        eff = mk.clean_md(m["effect"])
        if not eff.startswith("无游戏效果") and "拿不到" not in eff:
            eff_lines = page.wrap(f"效果：{eff}", cell_w - 4.0, cond_size)
            for ln in eff_lines:
                page.text(cx + cell_w / 2, ny + 0.6, ln, cond_size, color=CRIMSON,
                          anchor="middle")
                ny += cond_size * 1.32
        page.close_panel()

    mk.page_footer(page, "《夺宝猫奇兵》模组套件 · 勋表",
                   "勋章以 06 章正文 12 种为准 ｜ 图案沿用规范，未作改动")

    ck = mk.Check(page, min_body_size=3.53)
    ck.run(raise_on_fail=False)
    print(ck.report())
    if ck.failures:
        raise mk.LayoutError(ck.failures)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    page.save(OUT_DIR / "勋表_A4_300dpi.png",
              OUT_DIR / "勋表_A4.svg",
              OUT_DIR / "勋表_A4_audit.json")
    print(f"勋表 A4 完成：{OUT_DIR / '勋表_A4_300dpi.png'}")
    print(f"  {len(medals)} 枚（正文 12 种）｜ {cols}列×{rows}行 ｜ 勋带 {rib_w:.0f}×{rib_h:.1f}mm")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--outline", action="store_true", help="文字转曲（需 fontTools）")
    args = ap.parse_args()
    build(outline=args.outline)
