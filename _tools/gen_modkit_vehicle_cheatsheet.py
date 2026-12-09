#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""【模组套件 6/14】载具交战速查 A4 单页。

内容来源：**直接解析 `text/09_载具与坐骑.md`**：
  §1.8 载具武器（命中公式 / 打小目标 / 弹幕 / 装填表）
  §1.9 近战与冲锋打载具
  §1.11 部件损坏 d100 表
  §六 与步兵协同的掩体速查
  §1.2 载具分档与减伤

沿用 `Check` 七条硬约束，不达标不出图。

用法：python _tools/gen_modkit_vehicle_cheatsheet.py
产物：_交换/out/美术素材_模组套件/载具交战速查_A4_300dpi.png + .svg
"""
import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import modkit_core as mk
from modkit_core import (BLUE, BOT, CONTENT_W, CRIMSON, GOLD, GREEN, INK, L, OCHRE,
                         PANEL_BG, RULE, SOFT_FILL, STEEL, SUB, T)

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "_交换" / "out" / "美术素材_模组套件"
SRC = ROOT / "text" / "09_载具与坐骑.md"


def sec_text(start: str, end: str = "") -> str:
    t = SRC.read_text(encoding="utf-8")
    body = t.split(start, 1)[-1]
    return body.split(end, 1)[0] if end else body


def parse_reload_table() -> list[list[str]]:
    """§1.8 装填表。"""
    rows = []
    for line in sec_text("**装填**：", "### 1.9").splitlines():
        line = line.strip()
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) < 2 or cells[0] in ("武器", "---") or set(cells[0]) <= {"-"}:
            continue
        rows.append(cells)
    return rows


def parse_damage_table() -> list[list[str]]:
    """§1.11 部件损坏 d100 表（7 档）。

    ⚠️ 结束标记必须是 `## 二、坐骑`——用 1.10 会把后面的载具总表也吃进来。
    """
    rows = []
    for line in sec_text("| d100", "## 二、坐骑").splitlines():
        line = line.strip()
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) < 3 or set(cells[0]) <= {"-", " "}:
            continue
        rows.append(cells)
    return rows


def parse_cover_table() -> list[list[str]]:
    """§六 协同掩体表。"""
    rows = []
    for line in sec_text("## 六、与步兵协同的掩体速查", "").splitlines():
        line = line.strip()
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) < 2 or cells[0] in ("载具类别", "---") or set(cells[0]) <= {"-"}:
            continue
        rows.append(cells)
    return rows


def parse_armor_tiers() -> list[list[str]]:
    """§1.2 载具分档与减伤表。"""
    rows = []
    for line in sec_text("### 1.2 载具分档与减伤", "### 1.3").splitlines():
        line = line.strip()
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) < 2 or set(cells[0]) <= {"-"}:
            continue
        rows.append(cells)
    return rows


def build(outline: bool = False):
    page = mk.Page(outline=outline)
    reloads = parse_reload_table()
    damages = parse_damage_table()
    covers = parse_cover_table()
    tiers = parse_armor_tiers()

    y = mk.page_header(
        page,
        "载具交战速查",
        "《夺宝猫奇兵》· 第九章 载具武器与损坏 ｜ 命中 · 装填 · d100 损坏 · 协同掩体",
        accent=BLUE,
        tag="GM 专用",
    )

    body_top = y
    body_h = BOT - 6.0 - body_top

    # ── 上带：命中公式三条（横排三块）────────────────────────────
    rules = [
        ("命中", "d% + 载具武器基础值 + 炮手重武器加值 ≥ 目标值"),
        ("打小目标", "目标体型小于自己 → 目标值 +20；同体型 ±0；更大 −10"),
        ("弹幕", "照常检定，命中后对覆盖范围内所有目标结算伤害"),
    ]
    rh = 22.0
    rw = (CONTENT_W - 2 * 2.4) / 3
    for i, (k, v) in enumerate(rules):
        rx = L + i * (rw + 2.4)
        page.open_panel(f"规 {k}", rx, body_top, rx + rw, body_top + rh)
        page.rect(rx, body_top, rx + rw, body_top + rh, fill=PANEL_BG,
                  stroke=INK, w=0.35)
        page.rect(rx, body_top, rx + rw, body_top + 6.4, fill=SOFT_FILL)
        page.text(rx + 2.0, body_top + 3.4, k, 3.8, bold=True, color=BLUE)
        page.line(rx + 2.0, body_top + 6.4, rx + rw - 2.0, body_top + 6.4,
                  color=INK, w=0.3)
        for j, ln in enumerate(page.wrap(v, rw - 4.4, 3.6)):
            page.text(rx + 2.0, body_top + 10.4 + j * 3.6 * mk.LINE_FACTOR, ln,
                      3.6, color=INK)
        page.close_panel()
    y = body_top + rh + 2.4

    # ── 中带左：装填表 + 协同掩体表 ───────────────────────────────
    left_w = (CONTENT_W - 2.4) * 0.44
    right_x = L + left_w + 2.4
    right_w = CONTENT_W - left_w - 2.4

    f = mk.Flow(page, L, y, left_w, pad=1.8)
    f.head("装填（09 章 1.8）", size=3.8)
    for row in reloads:
        # 键本身较长（"90mm 及以上、臼炮、榴弹炮"），用 para 而非 kv——
        # kv 的键列固定宽，窄栏里会溢出面板。
        f.para(f"**{mk.clean_md(row[0])}** → {mk.clean_md(row[1])}",
               size=3.6, color=INK, gap=1.0, indent=0.0, rich=True)
    fy = f.render("装填")

    # 协同掩体
    g = mk.Flow(page, L, fy + 2.0, left_w, pad=1.8)
    g.head("协同掩体（09 章六）", size=3.8)
    for row in covers:
        g.para(f"{mk.clean_md(row[0])} → **{mk.clean_md(row[1])}**",
               size=3.6, color=INK, gap=1.0, indent=0.0, rich=True)
    gy = g.render("协同掩体")

    # ── 中带右：部件损坏 d100 表（高度按内容自适应，不拉满到页底）────
    # 先量表高，再决定面板高度——拉满会留大片空白。
    col_w = [17.0, 24.0, right_w - 43.0]
    dmg_rows = []
    for row in damages:
        cells = [mk.clean_md(row[0]), mk.clean_md(row[1]), mk.clean_md(row[2])]
        lines = [page.wrap(c, col_w[i] - 2.0, 3.6) for i, c in enumerate(cells)]
        n = max(len(x) for x in lines)
        dmg_rows.append((cells, lines, n, n * 3.6 * mk.LINE_FACTOR + 1.6))
    dmg_h = 13.0 + sum(r[3] for r in dmg_rows)
    panel_h = min(BOT - 5.6 - y, dmg_h)

    page.open_panel("部件损坏", right_x, y, right_x + right_w, y + panel_h)
    page.rect(right_x, y, right_x + right_w, y + panel_h, fill=PANEL_BG,
              stroke=INK, w=0.35)
    page.rect(right_x, y, right_x + right_w, y + 6.4, fill=SOFT_FILL)
    page.text(right_x + 2.0, y + 3.4, "部件损坏 d100（09 章 1.11）", 3.8,
              bold=True, color=CRIMSON)
    page.line(right_x + 2.0, y + 6.4, right_x + right_w - 2.0, y + 6.4,
              color=INK, w=0.3)
    cy = y + 8.0
    heads = ["d100", "损坏", "效果"]
    cx = right_x + 2.0
    for i, h in enumerate(heads):
        page.text(cx + col_w[i] / 2, cy, h, 3.6, bold=True, color=INK,
                  anchor="middle")
        cx += col_w[i]
    cy += 5.0
    for ri, (cells, lines, n, rh2) in enumerate(dmg_rows):
        if ri % 2 == 1:
            page.rect(right_x + 1.4, cy - 1.0, right_x + right_w - 1.4,
                      cy + rh2 - 1.0, fill=mk.ZEBRA)
        cx = right_x + 2.0
        for ci, ls in enumerate(lines):
            for li, ln in enumerate(ls):
                page.text(cx + col_w[ci] / 2,
                          cy + 3.6 * 0.7 + li * 3.6 * mk.LINE_FACTOR,
                          ln, 3.6, bold=(ci == 0), color=CRIMSON if ci == 0 else INK,
                          anchor="middle")
            cx += col_w[ci]
        page.line(right_x + 1.4, cy + rh2 - 1.0, right_x + right_w - 1.4,
                  cy + rh2 - 1.0, color=RULE, w=0.18)
        cy += rh2
    page.close_panel()

    # ── 下带：载具分档与减伤（左栏下方，不占全宽——右栏是损坏表）─────
    if tiers:
        ty = gy + 2.2
        if ty < BOT - 10.0:
            h = mk.Flow(page, L, ty, left_w, pad=1.6)
            h.head("载具分档与减伤（09 章 1.2）", size=3.8)
            for row in tiers:
                h.para(" ｜ ".join(mk.clean_md(c) for c in row),
                       size=3.6, color=INK, gap=0.8, indent=0.0)
            h.render("载具分档")

    mk.page_footer(page, "《夺宝猫奇兵》模组套件 · 载具交战速查",
                   "口径以 09 章正文为准 ｜ 未列载具不提供掩体")

    ck = mk.Check(page, min_body_size=3.53)
    ck.run(raise_on_fail=False)
    print(ck.report())
    if ck.failures:
        raise mk.LayoutError(ck.failures)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    page.save(OUT_DIR / "载具交战速查_A4_300dpi.png",
              OUT_DIR / "载具交战速查_A4.svg",
              OUT_DIR / "载具交战速查_A4_audit.json")
    print(f"载具交战速查 A4 完成：{OUT_DIR / '载具交战速查_A4_300dpi.png'}")
    print(f"  装填 {len(reloads)} 条 ｜ 损坏 {len(damages)} 档 ｜ "
          f"掩体 {len(covers)} 类 ｜ 分档 {len(tiers)} 行")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--outline", action="store_true", help="文字转曲（需 fontTools）")
    args = ap.parse_args()
    build(outline=args.outline)
