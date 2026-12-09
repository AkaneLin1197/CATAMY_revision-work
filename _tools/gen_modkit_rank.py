#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""【模组套件 4/14】军衔晋升速查 A4 单页。

内容来源：**直接解析 `text/06_提升等级.md` §六**（军衔序列 14 级 + 三档装备期 + 校官特权）。
不抄旧产物；旧稿（`美术素材_军衔速查/`）只作对照。

版面：抬头 + 军衔阶梯表（14 级）+ 装备期三档 + 校官特权。
沿用 `Check` 七条硬约束，不达标不出图。

用法：python _tools/gen_modkit_rank.py
产物：_交换/out/美术素材_模组套件/军衔晋升速查_A4_300dpi.png + .svg
"""
import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import modkit_core as mk
from modkit_core import (BLUE, BOT, CONTENT_W, CRIMSON, GOLD, GREEN, INK, L,
                         OCHRE, PANEL_BG, PURPLE, R, RULE, SOFT_FILL, STEEL, SUB, T)

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "_交换" / "out" / "美术素材_模组套件"
SRC = ROOT / "text" / "06_提升等级.md"

# 军衔色阶（低→高，形状+明度双通道：色块 + 左侧条）
TIER_COLORS = [
    (GREEN, "普通"), (GREEN, "普通"), (GREEN, "普通"), (GREEN, "普通"),
    (BLUE, "骨干"), (BLUE, "骨干"), (BLUE, "骨干"), (OCHRE, "军官"),
    (OCHRE, "军官"), (PURPLE, "将校"), (PURPLE, "将校"),
    (PURPLE, "将校"), (CRIMSON, "校官"), (CRIMSON, "校官"),
]


def parse_rank() -> list[dict]:
    """解析 06 章 §6.1 军衔序列表。"""
    text = SRC.read_text(encoding="utf-8")
    sec = text.split("### 6.1 军衔序列", 1)[-1].split("### 6.2", 1)[0]
    rows = []
    for line in sec.splitlines():
        line = line.strip()
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) < 6 or not cells[0].isdigit():
            continue
        rows.append({
            "level": cells[0],
            "rank": cells[1],
            "points": cells[2],
            "tasks": cells[3],
            "gear": cells[4],
            "cmd": cells[5],
        })
    return rows


def parse_gear_tiers() -> list[list[str]]:
    """解析 06 章 §6.3 三档装备期表。"""
    text = SRC.read_text(encoding="utf-8")
    sec = text.split("### 6.3 三档装备期", 1)[-1].split("### 6.4", 1)[0]
    rows = []
    for line in sec.splitlines():
        line = line.strip()
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) < 4 or cells[0] in ("阶段", "---"):
            continue
        rows.append(cells)
    return rows


def parse_priviledges() -> list[list[str]]:
    """解析 06 章 §6.4 校官特权表。"""
    text = SRC.read_text(encoding="utf-8")
    sec = text.split("### 6.4 校官特权", 1)[-1].split("### 6.5", 1)[0]
    rows = []
    for line in sec.splitlines():
        line = line.strip()
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) < 3 or not cells[0].isdigit():
            continue
        rows.append(cells)
    return rows


def build(outline: bool = False):
    page = mk.Page(outline=outline)
    rows = parse_rank()
    gears = parse_gear_tiers()
    privs = parse_priviledges()

    y = mk.page_header(
        page,
        "军衔晋升速查",
        "《夺宝猫奇兵》· 第六章 军衔与晋升 ｜ 14 级军衔 · 装备期 · 校官特权",
        accent=CRIMSON,
        tag="GM 专用",
    )

    # ── 军衔阶梯表：14 行 6 列 ────────────────────────────────────
    # 行高按内容自适应；指挥权列文字较长，占宽最多
    name_size = 4.0
    body_size = 3.8
    col_w = [12.0, 26.0, 20.0, 22.0, 18.0, 88.0]     # 合计 186 ≤ 190-内边距
    if sum(col_w) > CONTENT_W - 3.0:
        col_w[-1] = CONTENT_W - 3.0 - sum(col_w[:-1])

    head_h = 7.2
    # 先量每行高（最小），再按**可用高度**把余量摊到各行——
    # 否则 14 级表只占半页，页底留大片空白。
    row_lines = []
    for r in rows:
        cells = [r["level"], r["rank"], r["points"], r["tasks"], r["gear"], r["cmd"]]
        lines = [page.wrap(c, col_w[i] - 2.0, body_size) for i, c in enumerate(cells)]
        n = max(len(x) for x in lines)
        row_lines.append((cells, lines, n))

    min_rows_h = sum(n * body_size * mk.LINE_FACTOR + 2.0 for _, _, n in row_lines)
    # 下带（装备期 + 校官特权）实测约 82mm
    lower_h = 82.0
    avail = BOT - 6.0 - y - head_h - lower_h - 3.2
    extra = max(0.0, avail - min_rows_h)
    per_row_extra = extra / len(row_lines)
    row_hs = [n * body_size * mk.LINE_FACTOR + 2.0 + per_row_extra
              for _, _, n in row_lines]
    body_h = head_h + sum(row_hs)

    page.open_panel("军衔序列", L, y, R, y + body_h)
    page.rect(L, y, R, y + body_h, fill=PANEL_BG, stroke=INK, w=0.4, role="panel_bg")
    page.rect(L, y, R, y + head_h, fill=SOFT_FILL)
    heads = ["级", "军衔", "累计点数", "约需", "装备期", "指挥权"]
    cx = L + 1.5
    for i, h in enumerate(heads):
        page.text(cx + col_w[i] / 2, y + head_h / 2, h, body_size, bold=True,
                  color=INK, anchor="middle")
        cx += col_w[i]
    page.line(L + 1.5, y + head_h, R - 1.5, y + head_h, color=INK, w=0.3)

    cy = y + head_h
    for ri, (cells, lines, n) in enumerate(row_lines):
        rh = row_hs[ri]
        color = TIER_COLORS[ri][0] if ri < len(TIER_COLORS) else STEEL
        # 斑马纹**先画**（在文字下面）——反过来会把这一行的文字盖掉，
        # 表现为「偶数级整行消失」。
        if ri % 2 == 1:
            page.rect(L + 1.5, cy, R - 1.5, cy + rh - 1.0, fill=mk.ZEBRA)
        # 左侧色条：形状+明度双通道（色条 + 粗细分级）
        page.rect(L + 1.5, cy, L + 3.1, cy + rh - 1.0, fill=color)
        cx = L + 1.5 + col_w[0]
        for ci, (txt, ls) in enumerate(zip(cells, lines)):
            bold = ci == 1
            col = color if ci == 1 else INK
            # 文字垂直居中于行内
            ty = cy + (rh - 1.0 - len(ls) * body_size * mk.LINE_FACTOR) / 2
            for li, ln in enumerate(ls):
                page.text(cx + col_w[ci] / 2,
                          ty + body_size * 0.7 + li * body_size * mk.LINE_FACTOR,
                          ln, body_size, bold=bold, color=col, anchor="middle")
            cx += col_w[ci]
        page.line(L + 1.5, cy + rh - 1.0, R - 1.5, cy + rh - 1.0, color=RULE, w=0.18)
        cy += rh
    page.close_panel()
    y += body_h + 3.2

    # ── 下带：装备期三档 + 校官特权（上下堆叠，各占全宽）───────────
    # 原为左右并排，但校官特权最长 84 字，右栏窄到会溢出（Check 报越面板）。
    f = mk.Flow(page, L, y, CONTENT_W, pad=1.6)
    f.head("装备期三档（06 章 6.3）", size=3.8)
    for row in gears:
        f.kv(f"{row[0]}（{row[1]}）", f"预算 {mk.clean_md(row[3])}",
             size=3.6, key_color=BLUE, gap=0.5)
        f.para(mk.clean_md(row[2]), size=3.6, color=SUB, gap=1.0, indent=2.0)
    fy = f.render("装备期")

    g = mk.Flow(page, L, fy + 2.2, CONTENT_W, pad=1.6)
    g.head("校官特权（13–14 级）", size=3.8)
    for row in privs:
        g.kv(f"{row[0]} 级 {row[1]}", mk.clean_md(row[2]), size=3.6,
             key_color=CRIMSON, gap=0.6)
    g.render("校官特权")

    mk.page_footer(page, "《夺宝猫奇兵》模组套件 · 军衔晋升速查",
                   "军衔以 06 章正文为准 ｜ 默认起点下士")

    ck = mk.Check(page, min_body_size=3.53)
    ck.run(raise_on_fail=False)
    print(ck.report())
    if ck.failures:
        raise mk.LayoutError(ck.failures)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    page.save(OUT_DIR / "军衔晋升速查_A4_300dpi.png",
              OUT_DIR / "军衔晋升速查_A4.svg",
              OUT_DIR / "军衔晋升速查_A4_audit.json")
    print(f"军衔晋升速查 A4 完成：{OUT_DIR / '军衔晋升速查_A4_300dpi.png'}")
    print(f"  军衔 {len(rows)} 级 ｜ 装备期 {len(gears)} 档 ｜ 校官特权 {len(privs)} 条")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--outline", action="store_true", help="文字转曲（需 fontTools）")
    args = ap.parse_args()
    build(outline=args.outline)
