#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""【模组套件 9/14】战役行军速查 A4 单页。

内容来源：**全部直接解析正文**（不抄旧稿）：
  `text/01_导言与游戏准备.md` §速成任务生成器 —— 三张 1d6 表
    （任务目标 / 任务地点 / 战场变故）
  `text/08_装备与武装.md` §1.2 定价 —— 四档取价 + 各类装备起价参考
  `text/06_提升等级.md` §6.3 —— 三档装备期（行军期的采购节奏）

⚠️ 旧稿「战役行军速查」的「0.5 SP」「一等铁路干线」「节点状态」等内容
   **在正文里没有出处**（推定稿），本稿不沿用。

沿用 `Check` 七条硬约束，不达标不出图。

用法：python _tools/gen_modkit_campaign_cheatsheet.py
产物：_交换/out/美术素材_模组套件/战役行军速查_A4_300dpi.png + .svg
"""
import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import modkit_core as mk
from modkit_core import (BLUE, BOT, CONTENT_W, CRIMSON, GOLD, GREEN, INK, L, OCHRE,
                         PANEL_BG, PURPLE, R, RULE, SOFT_FILL, STEEL, SUB, T)

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "_交换" / "out" / "美术素材_模组套件"


def parse_d6_table(path: Path, anchor: str, stop: str, ncols: int = 3) -> list[list[str]]:
    """解析「d6 + N 列」的小表（01 章速成任务生成器三张表）。"""
    text = path.read_text(encoding="utf-8")
    sec = text.split(anchor, 1)[-1].split(stop, 1)[0]
    rows = []
    for line in sec.splitlines():
        line = line.strip()
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) < ncols:
            continue
        if cells[0] in ("d6", "---") or set(cells[0]) <= {"-", " "}:
            continue
        rows.append(cells[:ncols])
    return rows


def parse_sp_tiers(path: Path) -> list[list[str]]:
    """解析 08 章 §1.2 四档取价表。"""
    text = path.read_text(encoding="utf-8")
    sec = text.split("武器与道具不逐件标价", 1)[-1].split("护甲与装具的逐项价格", 1)[0]
    rows = []
    for line in sec.splitlines():
        line = line.strip()
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) < 3:
            continue
        if cells[0] in ("档", "---") or set(cells[0]) <= {"-", " "}:
            continue
        rows.append(cells[:3])
    return rows


def parse_price_refs(path: Path) -> list[list[str]]:
    """解析 08 章各类装备起价参考表。"""
    text = path.read_text(encoding="utf-8")
    sec = text.split("下表为各类装备的起价参考", 1)[-1].split("**议价**", 1)[0]
    rows = []
    for line in sec.splitlines():
        line = line.strip()
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) < 4:
            continue
        if cells[0] in ("类别", "---") or set(cells[0]) <= {"-", " "}:
            continue
        rows.append(cells[:4])
    return rows


def parse_gear_periods(path: Path) -> list[list[str]]:
    """解析 06 章 §6.3 三档装备期。"""
    text = path.read_text(encoding="utf-8")
    sec = text.split("### 6.3 三档装备期", 1)[-1].split("### 6.4", 1)[0]
    rows = []
    for line in sec.splitlines():
        line = line.strip()
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) < 4 or cells[0] in ("阶段", "---") or set(cells[0]) <= {"-"}:
            continue
        rows.append(cells[:4])
    return rows


def build(outline: bool = False):
    page = mk.Page(outline=outline)
    root = ROOT / "text"
    goals = parse_d6_table(root / "01_导言与游戏准备.md",
                           "**任务目标（1d6）**", "**任务地点", 3)
    places = parse_d6_table(root / "01_导言与游戏准备.md",
                            "**任务地点（1d6）**", "**战场变故", 3)
    events = parse_d6_table(root / "01_导言与游戏准备.md",
                             "**战场变故（1d6）**", "### ", 3)
    tiers = parse_sp_tiers(root / "08_装备与武装.md")
    prices = parse_price_refs(root / "08_装备与武装.md")
    periods = parse_gear_periods(root / "06_提升等级.md")

    y = mk.page_header(
        page,
        "战役行军速查",
        "《夺宝猫奇兵》· 任务生成三表 × 补给定价 × 装备期 ｜ 三张 1d6 拼出一场任务",
        accent=BLUE,
        tag="GM 专用",
    )

    # ── 上带：速成任务生成器（两表并列 + 第三表在下）────────────────
    # 三表横排时「战场变故」表高达 157mm（说明列文字长），一页放不下；
    # 改为「目标 + 地点」并列（上）、「变故」独占一行（下）。
    gap = 2.4
    tw = (CONTENT_W - gap) / 2
    row1_h = 80.0        # 实测：目标表需 79mm、地点表需 62mm，取大者
    ev_h = 68.0          # 实测：变故表全宽需 68mm

    def draw_d6_table(tx, ty, tw_, th, title, rows, color):
        page.open_panel(title, tx, ty, tx + tw_, ty + th)
        page.rect(tx, ty, tx + tw_, ty + th, fill=PANEL_BG, stroke=INK, w=0.35, role="panel_bg")
        page.rect(tx, ty, tx + tw_, ty + 6.6, fill=SOFT_FILL)
        page.text(tx + 2.0, ty + 3.4, title, 3.8, bold=True, color=color)
        page.line(tx + 2.0, ty + 6.6, tx + tw_ - 2.0, ty + 6.6, color=INK, w=0.3)
        c_d6 = 10.0
        c_main = (tw_ - 4.0 - c_d6) * 0.34
        c_desc = tw_ - 4.0 - c_d6 - c_main
        cy = ty + 8.4
        cx = tx + 2.0
        for i, h in enumerate(["d6", "内容", "说明"]):
            w = [c_d6, c_main, c_desc][i]
            page.text(cx + w / 2, cy, h, 3.6, bold=True, color=INK, anchor="middle")
            cx += w
        cy += 5.2
        for ri, row in enumerate(rows):
            cells = [mk.clean_md(c) for c in row[:3]]
            lines = [page.wrap(cells[1], c_main - 1.6, 3.6),
                     page.wrap(cells[2], c_desc - 1.6, 3.6)]
            n = max(len(lines[0]), len(lines[1]))
            rh = n * 3.6 * mk.LINE_FACTOR + 1.6
            if ri % 2 == 1:
                page.rect(tx + 1.4, cy - 0.8, tx + tw_ - 1.4, cy + rh - 1.2,
                          fill=mk.ZEBRA)
            page.text(tx + 2.0 + c_d6 / 2, cy + 3.6 * 0.7, cells[0], 3.6,
                      bold=True, color=color, anchor="middle")
            for li, ln in enumerate(lines[0]):
                page.text(tx + 2.0 + c_d6 + 0.8,
                          cy + 3.6 * 0.7 + li * 3.6 * mk.LINE_FACTOR,
                          ln, 3.6, bold=True, color=INK)
            for li, ln in enumerate(lines[1]):
                page.text(tx + 2.0 + c_d6 + c_main + 0.8,
                          cy + 3.6 * 0.7 + li * 3.6 * mk.LINE_FACTOR,
                          ln, 3.6, color=SUB)
            page.line(tx + 1.4, cy + rh - 1.2, tx + tw_ - 1.4, cy + rh - 1.2,
                      color=RULE, w=0.18)
            cy += rh
        page.close_panel()
        return cy

    y2 = draw_d6_table(L, y, tw, row1_h, "任务目标（1d6）", goals, CRIMSON)
    draw_d6_table(L + tw + gap, y, tw, row1_h, "任务地点（1d6）", places, OCHRE)

    # 下：战场变故（全宽，说明列宽 → 行数少）
    y3 = y + row1_h + 2.0
    draw_d6_table(L, y3, CONTENT_W, ev_h, "战场变故（1d6）", events, PURPLE)
    y = y3 + ev_h + 2.4

    # ── 下带左：四档取价 ───────────────────────────────────────────
    lw = (CONTENT_W - 2.4) * 0.42
    rw = CONTENT_W - lw - 2.4
    rx = L + lw + 2.4

    f = mk.Flow(page, L, y, lw, pad=1.8)
    f.head("补给定价四档（08 章 1.2）", size=3.8)
    for row in tiers:
        f.para(f"**{mk.clean_md(row[0])}**　{mk.clean_md(row[2])} SP",
               size=3.6, color=INK, gap=0.3, rich=True)
        f.para(mk.clean_md(row[1]), size=3.6, color=SUB, gap=0.8, indent=1.0)
    fy = f.render("定价四档")

    # ── 下带右：起价参考 + 装备期 ──────────────────────────────────
    g = mk.Flow(page, rx, y, rw, pad=1.8)
    g.head("各类装备起价参考（08 章 1.2）", size=3.8)
    for row in prices:
        g.para(f"**{mk.clean_md(row[0])}** {mk.clean_md(row[1])} → {mk.clean_md(row[2])}",
               size=3.6, color=INK, gap=0.6, rich=True)
    gy = g.render("起价参考")

    h = mk.Flow(page, rx, gy + 2.0, rw, pad=1.8)
    h.head("三档装备期（06 章 6.3）", size=3.8)
    for row in periods:
        h.para(f"**{mk.clean_md(row[0])}**（{mk.clean_md(row[1])}）→ 预算 {mk.clean_md(row[3])} SP",
               size=3.6, color=INK, gap=0.6, rich=True)
    h.render("装备期")

    mk.page_footer(page, "《夺宝猫奇兵》模组套件 · 战役行军速查",
                   "任务生成器出自 01 章 ｜ 定价出自 08 章 ｜ 装备期出自 06 章")

    ck = mk.Check(page, min_body_size=3.53)
    ck.run(raise_on_fail=False)
    print(ck.report())
    if ck.failures:
        raise mk.LayoutError(ck.failures)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    page.save(OUT_DIR / "战役行军速查_A4_300dpi.png",
              OUT_DIR / "战役行军速查_A4.svg",
              OUT_DIR / "战役行军速查_A4_audit.json")
    print(f"战役行军速查 A4 完成：{OUT_DIR / '战役行军速查_A4_300dpi.png'}")
    print(f"  目标 {len(goals)} ｜ 地点 {len(places)} ｜ 变故 {len(events)} ｜ "
          f"定价 {len(tiers)} 档 ｜ 起价 {len(prices)} 类 ｜ 装备期 {len(periods)}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--outline", action="store_true", help="文字转曲（需 fontTools）")
    args = ap.parse_args()
    build(outline=args.outline)
