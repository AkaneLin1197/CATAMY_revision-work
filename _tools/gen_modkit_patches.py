#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""【模组套件样品 3/3】营部袖标总览 A4 单页（SVG 矢量重画）。

口径依据（lead 12-10）：
  - 作者已授权**矢量重画**；旧 512px 位图只作参考，不直接铺
  - **不要自己发明图案**——徽记严格照搬 `_tools/gen_patches.py` 的几何与配色
  - 重画后尺寸/比例与原图差异大的，在报告里单列
  - 沿用 `Check` 七条硬约束，不达标不出图

做法：
  把 `gen_patches.py` 的 Pillow 绘制**逐笔换成 SVG 路径**（同坐标、同比例、
  同配色），放大到 A3 也不糊。图案本身一字未改。

内容来源：`gen_patches.UNITS`（20 个营部单位定义，番号以 03 章为准）。
**文字直接取单位全名，不截断**（旧总览图超 16 字截断加「…」，信息不全）。

用法：
    python _tools/gen_modkit_patches.py
    python _tools/gen_modkit_patches.py --outline    # 文字转曲
产物：_交换/out/美术素材_模组套件/营部袖标总览_A4_300dpi.png + .svg
"""
import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import modkit_core as mk
from modkit_core import (BLUE, BOT, CONTENT_H, CONTENT_W, CRIMSON, GOLD, INK, L,
                         OCHRE, PANEL_BG, RULE, STEEL, SUB, T)

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "_交换" / "out" / "美术素材_模组套件"


# ═════════════════════════════════════════════════════════════════════════
#  矢量重画：几何与配色严格照搬 gen_patches.py
# ═════════════════════════════════════════════════════════════════════════
def hex_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def shape_points(shape: str, w: float, h: float, inset: float = 0.0):
    """同 gen_patches.shape_points（坐标按 mm 给，比例一致）。"""
    mx = w * inset
    my = h * inset
    rw = w - mx * 2
    rh = h - my * 2
    cx, cy = mx + rw * 0.5, my + rh * 0.5
    if shape == "diamond":
        return [(cx, my), (mx + rw, cy), (cx, my + rh), (mx, cy)]
    top_y = my
    shoulder_y = my + rh * 0.52
    tip_y = my + rh
    return [(mx, top_y), (mx + rw, top_y), (mx + rw, shoulder_y),
            (cx, tip_y), (mx, shoulder_y)]


def draw_emblem_svg(c: mk.Page, cx: float, cy: float, rad: float,
                    kind: str, color_hex: str) -> None:
    """中央徽记——同 gen_patches.draw_emblem 的几何，逐笔转 SVG。

    ⚠️ 图案**一字未改**：只是把 Pillow 的画法换成 SVG 路径。
    """
    fill = hex_rgb(color_hex)
    dark = (22, 22, 24)
    lw = max(0.35, rad * 0.14)

    if kind == "eye":
        c.ellipse(cx, cy, rad, rad * 0.56, fill=fill, stroke=dark, w=lw)
        c.ellipse(cx, cy, rad * 0.3, rad * 0.3, fill=dark)
    elif kind == "chain":
        c.ellipse(cx - rad * 0.45, cy, rad * 0.40, rad * 0.45,
                  fill=None, stroke=fill, w=lw * 2)
        c.ellipse(cx + rad * 0.45, cy, rad * 0.40, rad * 0.45,
                  fill=None, stroke=fill, w=lw * 2)
    elif kind == "crown":
        pts = [(cx - rad * 0.9, cy + rad * 0.6), (cx - rad * 0.9, cy - rad * 0.3),
               (cx - rad * 0.42, cy + rad * 0.12), (cx, cy - rad * 0.72),
               (cx + rad * 0.42, cy + rad * 0.12), (cx + rad * 0.9, cy - rad * 0.3),
               (cx + rad * 0.9, cy + rad * 0.6)]
        c.polygon(pts, fill=fill, stroke=dark, w=lw)
    elif kind == "cannon":
        c.line(cx - rad * 0.85, cy + rad * 0.45, cx + rad * 0.85, cy - rad * 0.35,
               color=dark, w=lw * 3)
        c.line(cx - rad * 0.85, cy + rad * 0.45, cx + rad * 0.85, cy - rad * 0.35,
               color=fill, w=lw * 2)
        c.ellipse(cx - rad * 0.05, cy + rad * 0.45, rad * 0.35, rad * 0.35,
                  fill=fill, stroke=dark, w=lw)
    elif kind == "bridge":
        c.line(cx - rad * 0.95, cy, cx + rad * 0.95, cy, color=fill, w=lw * 2)
        for dx in (-0.65, -0.22, 0.22, 0.65):
            c.line(cx + rad * dx, cy, cx + rad * dx, cy + rad * 0.65,
                   color=fill, w=lw)
    elif kind == "cross":
        bw = rad * 0.34
        c.rect(cx - bw, cy - rad * 0.9, cx + bw, cy + rad * 0.9,
               fill=fill, stroke=dark, w=lw * 0.6)
        c.rect(cx - rad * 0.9, cy - bw, cx + rad * 0.9, cy + bw,
               fill=fill, stroke=dark, w=lw * 0.6)
    elif kind == "horseshoe":
        # 原图是 Pillow arc（130°–410°，开口朝右下）；SVG 用弧路径等价表达
        c.arc(cx, cy, rad * 0.78, rad * 0.82, 130, 410, color=fill, w=lw * 2)
    elif kind == "bolt":
        pts = [(cx + rad * 0.2, cy - rad * 0.95), (cx - rad * 0.45, cy + rad * 0.05),
               (cx + rad * 0.05, cy + rad * 0.05), (cx - rad * 0.25, cy + rad * 0.95),
               (cx + rad * 0.5, cy - rad * 0.1), (cx, cy - rad * 0.1)]
        c.polygon(pts, fill=fill, stroke=dark, w=lw)
    elif kind == "star":
        pts = []
        for i in range(10):
            ang = math.radians(-90 + i * 36)
            r = rad * 0.95 if i % 2 == 0 else rad * 0.42
            pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
        c.polygon(pts, fill=fill, stroke=dark, w=lw)
    elif kind == "sabers":
        d = rad * 0.82
        c.line(cx - d, cy - d, cx + d, cy + d, color=dark, w=lw * 2)
        c.line(cx - d, cy - d, cx + d, cy + d, color=fill, w=lw * 1.5)
        c.line(cx - d, cy + d, cx + d, cy - d, color=dark, w=lw * 2)
        c.line(cx - d, cy + d, cx + d, cy - d, color=fill, w=lw * 1.5)
    elif kind == "lance":
        c.line(cx - rad * 0.85, cy + rad * 0.85, cx + rad * 0.85, cy - rad * 0.85,
               color=fill, w=lw * 2)
        pts = [(cx + rad * 0.95, cy - rad * 0.95), (cx + rad * 0.35, cy - rad * 0.75),
               (cx + rad * 0.75, cy - rad * 0.35)]
        c.polygon(pts, fill=fill, stroke=dark, w=lw * 0.6)
    elif kind == "shrine":
        pts = [(cx, cy - rad * 0.92), (cx - rad * 0.88, cy + rad * 0.75),
               (cx + rad * 0.88, cy + rad * 0.75)]
        c.polygon(pts, fill=fill, stroke=dark, w=lw)
    elif kind == "skull":
        c.ellipse(cx, cy - rad * 0.2, rad * 0.65, rad * 0.55,
                  fill=fill, stroke=dark, w=lw)
        c.rect(cx - rad * 0.35, cy + rad * 0.25, cx + rad * 0.35, cy + rad * 0.82,
               fill=fill, stroke=dark, w=lw)
        c.ellipse(cx - rad * 0.23, cy - rad * 0.15, rad * 0.15, rad * 0.17, fill=dark)
        c.ellipse(cx + rad * 0.23, cy - rad * 0.15, rad * 0.15, rad * 0.17, fill=dark)
    else:
        raise RuntimeError(f"未实现的徽记：{kind}")


def draw_patch_svg(c: mk.Page, unit: dict, x: float, y: float, size: float,
                   clip_id: str = "") -> None:
    """画一枚袖标（矢量）。几何比例照搬 gen_patches.render_patch。

    关键：**色带裁在轮廓内**——旧稿用遮罩合成（mask），色带只在盾形里可见；
    矢量重画若不显式裁剪，斜带会伸出盾外（与旧稿不一致）。
    """
    shape = unit["shape"]
    inset = 0.06
    outer = shape_points(shape, size, size, inset=inset)
    bg = hex_rgb(unit["bg"])

    # 底色 + 色带都放进**裁剪层**一起画——
    # 否则色带单独裁剪合成时，会把底色一起覆盖掉（盾形变纸色）。
    if clip_id:
        if shape == "roundel":
            cx0, cy0 = x + size / 2, y + size / 2
            r = size * 0.42
            clip_pts = [(cx0 + r * math.cos(math.radians(a)),
                         cy0 + r * math.sin(math.radians(a)))
                        for a in range(0, 360, 6)]
        else:
            clip_pts = [(x + px, y + py) for px, py in outer]
        c.push_clip_shape(clip_pts, clip_id)
        # 底色
        if shape == "roundel":
            c.ellipse(x + size / 2, y + size / 2, size * 0.42, size * 0.42, fill=bg)
        else:
            c.polygon(clip_pts, fill=bg)
        # 色带
        band = unit.get("band")
        if band:
            bc = hex_rgb(band)
            if shape == "roundel":
                c.rect(x, y + size * 0.40, x + size, y + size * 0.60, fill=bc)
            else:
                c.polygon([(x, y + size * 0.36), (x + size, y + size * 0.54),
                           (x + size, y + size * 0.72), (x, y + size * 0.54)], fill=bc)
        c.pop_clip_shape()
    else:
        # 底色
        if shape == "roundel":
            c.ellipse(x + size / 2, y + size / 2, size * 0.42, size * 0.42, fill=bg)
        else:
            c.polygon([(x + px, y + py) for px, py in outer], fill=bg)
        band = unit.get("band")
        if band:
            bc = hex_rgb(band)
            if shape == "roundel":
                c.rect(x, y + size * 0.40, x + size, y + size * 0.60, fill=bc)
            else:
                c.polygon([(x, y + size * 0.36), (x + size, y + size * 0.54),
                           (x + size, y + size * 0.72), (x, y + size * 0.54)], fill=bc)

    # 中心徽记
    cy = y + size * (0.45 if shape == "shield" else 0.50)
    draw_emblem_svg(c, x + size * 0.5, cy, size * 0.17, unit["emblem"],
                    unit["emblem_color"])

    # 外框：精锐加金边（形状 + 明度双通道，黑白也分得出）
    if unit["tier"] == "精锐":
        border = GOLD
        bw = 0.9
    else:
        border = (165, 152, 132)
        bw = 0.55
    if shape == "roundel":
        c.ellipse(x + size / 2, y + size / 2, size * 0.42, size * 0.42,
                  fill=None, stroke=border, w=bw)
    else:
        c.polyline([(x + px, y + py) for px, py in outer], color=border, w=bw,
                   close=True)


def build(outline: bool = False):
    import gen_patches as gp

    page = mk.Page(outline=outline)
    units = gp.UNITS

    y = mk.page_header(
        page,
        "营部袖标总览",
        "《夺宝猫奇兵》· 第三章 营部臂章 20 枚 ｜ 矢量重绘，缩到 A3 彩印不糊",
        accent=CRIMSON,
        tag="GM 专用",
    )

    # ── 网格几何：4 列 × 5 行 ──────────────────────────────────────
    cols, rows = 4, 5
    gap = 2.4
    cell_w = (CONTENT_W - gap * (cols - 1)) / cols
    body_top = y
    body_h = BOT - 6.0 - body_top
    cell_h = (body_h - gap * (rows - 1)) / rows

    # 每格：袖标 + 全名（不截断）+ 档位
    patch_size = min(cell_w * 0.60, cell_h * 0.52)
    name_size = 3.6
    for idx, u in enumerate(units):
        r, c = idx // cols, idx % cols
        cx = L + c * (cell_w + gap)
        cy = body_top + r * (cell_h + gap)
        name = u["name"]
        # 全名折行（不截断——旧总览图超 16 字截断，信息不全）
        nlines = page.wrap(name, cell_w - 4.0, name_size)
        tag_h = 4.6
        name_h = len(nlines) * name_size * 1.35

        page.open_panel(f"袖标 {u['id']}", cx, cy, cx + cell_w, cy + cell_h, kind="grid")
        # 卡片底：精锐用暖金调，普通用素色（明度差，黑白也分得出）
        card_bg = (252, 248, 238) if u["tier"] == "精锐" else (249, 245, 236)
        card_bd = GOLD if u["tier"] == "精锐" else (165, 152, 132)
        page.rect(cx + 0.6, cy + 0.6, cx + cell_w - 0.6, cy + cell_h - 0.6,
                  fill=card_bg, stroke=card_bd, w=0.35)

        # 袖标居中
        px = cx + (cell_w - patch_size) / 2
        py = cy + 2.0
        draw_patch_svg(page, u, px, py, patch_size, clip_id=f"clip_{u['id']}")

        # 名称
        ny = py + patch_size + 2.2
        for ln in nlines:
            page.text(cx + cell_w / 2, ny, ln, name_size, color=INK, anchor="middle")
            ny += name_size * 1.35
        # 档位：【普通】/【精锐】——形状+明度双通道
        tier_txt = f"【{u['tier']}】"
        ty = ny + 0.4
        if u["tier"] == "精锐":
            page.rect(cx + cell_w / 2 - 9.0, ty - 2.2, cx + cell_w / 2 + 9.0,
                      ty + 2.2, fill=None, stroke=GOLD, w=0.4)
        page.text(cx + cell_w / 2, ty, tier_txt, 3.6,
                  color=CRIMSON if u["tier"] == "精锐" else SUB, anchor="middle",
                  bold=(u["tier"] == "精锐"))
        # 内容区底边：网格等高（20 格要对齐），格内余白属拼版留白，
        # 用声明告诉复核脚本「空白到此为止」。
        page.set_content_bottom(f"袖标 {u['id']}", ty + 3.0)
        page.close_panel()

    mk.page_footer(page, "《夺宝猫奇兵》模组套件 · 营部袖标总览",
                   "番号以 03 章正文为准 ｜ 图案照旧稿矢量重绘，未作改动")

    # ── 版面硬约束自动判定 ──────────────────────────────────────────
    ck = mk.Check(page, min_body_size=3.53)
    ck.run(raise_on_fail=False)
    print(ck.report())
    if ck.failures:
        raise mk.LayoutError(ck.failures)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    page.save(OUT_DIR / "营部袖标总览_A4_300dpi.png",
              OUT_DIR / "营部袖标总览_A4.svg",
              OUT_DIR / "营部袖标总览_A4_audit.json")
    print(f"营部袖标总览 A4 完成：{OUT_DIR / '营部袖标总览_A4_300dpi.png'}")
    print(f"  {len(units)} 枚 ｜ {cols}列×{rows}行 ｜ 袖标 {patch_size:.1f}mm")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--outline", action="store_true", help="文字转曲（需 fontTools）")
    args = ap.parse_args()
    build(outline=args.outline)
