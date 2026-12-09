#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""【模组套件 12/14】技能速查 A4 单页（144 条六系）。

内容来源：**直接解析 `text/07_技能清单.md`**：
  §技能总表（144）—— 系 / 等级档 / 技能 / 前置
  各系小节 —— 各等级的技能条数分布

沿用 `Check` 七条硬约束，不达标不出图。

用法：python _tools/gen_modkit_skills.py
产物：_交换/out/美术素材_模组套件/技能速查_A4_300dpi.png + .svg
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
SRC = ROOT / "text" / "07_技能清单.md"

# 六系配色（形状 + 明度双通道：色块 + 档位条）
SERIES = {
    "搏斗": CRIMSON, "射击": OCHRE, "体格": GREEN,
    "意志": PURPLE, "特战": BLUE, "操作": STEEL,
}
TIERS = ["1", "3", "6", "9", "12"]


def parse_total_table() -> list[list[str]]:
    """§技能总表（144）：系 / 等级档 / 技能 / 前置。"""
    text = SRC.read_text(encoding="utf-8")
    sec = text.split("## 技能总表", 1)[-1].split("## 搏斗系", 1)[0]
    rows = []
    for line in sec.splitlines():
        line = line.strip()
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) < 4:
            continue
        if cells[0] in ("系列",) or set(cells[0]) <= {"-", " "}:
            continue
        if cells[0] not in SERIES:
            continue
        rows.append([mk.clean_md(c) for c in cells[:4]])
    return rows


def parse_tier_counts() -> dict:
    """各系 × 等级档的技能条数。

    ⚠️ 起点必须在**第一个系标题之前**——用 "## 搏斗系" 切会把搏斗系的
    标题行切掉，导致 cur_series 为 None、搏斗整系计数变 0。
    """
    text = SRC.read_text(encoding="utf-8")
    body = text.split("## 技能总表", 1)[-1]
    counts = {}
    cur_series = None
    for line in body.splitlines():
        s = line.strip()
        m = re.match(r"^##\s*(\S+?)系（(\d+)）$", s)
        if m:
            cur_series = m.group(1)
            counts[cur_series] = {t: 0 for t in TIERS}
            continue
        m = re.match(r"^###\s*(\d+)\s*级（(\d+)）$", s)
        if m and cur_series:
            lvl = m.group(1)
            n = int(m.group(2))
            counts[cur_series][lvl] = n
    return counts


def build(outline: bool = False):
    page = mk.Page(outline=outline)
    rows = parse_total_table()
    counts = parse_tier_counts()

    y = mk.page_header(
        page,
        "技能速查",
        "《夺宝猫奇兵》· 第七章 技能 144 条 ｜ 六系 × 五档（1/3/6/9/12）解锁",
        accent=PURPLE,
        tag="玩家用",
    )

    body_top = y
    gap = 2.4

    # ── 上带：六系 × 五档 的数量矩阵 ───────────────────────────────
    mw = 92.0
    page.open_panel("解锁矩阵", L, body_top, L + mw, body_top + 74.0)
    page.rect(L, body_top, L + mw, body_top + 74.0, fill=PANEL_BG, stroke=INK, w=0.35, role="panel_bg")
    page.rect(L, body_top, L + mw, body_top + 7.2, fill=SOFT_FILL)
    page.text(L + 2.0, body_top + 3.8, "各系技能条数（等级档）", 3.8, bold=True,
              color=PURPLE)
    page.line(L + 2.0, body_top + 7.2, L + mw - 2.0, body_top + 7.2, color=INK, w=0.3)
    c_lab = 20.0
    c_cell = (mw - 4.0 - c_lab) / 5
    cy = body_top + 10.0
    for ti, t in enumerate(TIERS):
        page.text(L + 2.0 + c_lab + ti * c_cell + c_cell / 2, cy, f"{t} 档",
                  3.6, bold=True, color=INK, anchor="middle")
    cy += 5.2
    for sname, color in SERIES.items():
        cc = counts.get(sname, {})
        page.rect(L + 2.0, cy - 2.2, L + 4.2, cy + 3.4, fill=color)
        page.text(L + 5.6, cy, f"{sname}系", 3.6, bold=True, color=INK)
        for ti, t in enumerate(TIERS):
            n = cc.get(t, 0)
            cx = L + 2.0 + c_lab + ti * c_cell
            page.text(cx + c_cell / 2, cy, str(n), 4.0, bold=True,
                      color=color, anchor="middle")
        cy += 8.4
    # 合计行
    page.line(L + 2.0 + c_lab, cy - 3.6, L + mw - 2.0, cy - 3.6, color=RULE, w=0.2)
    page.text(L + 5.6, cy + 2.4, "合计", 3.6, bold=True, color=INK)
    for ti, t in enumerate(TIERS):
        tot = sum(counts.get(s, {}).get(t, 0) for s in SERIES)
        cx = L + 2.0 + c_lab + ti * c_cell
        page.text(cx + c_cell / 2, cy + 2.6, str(tot), 4.0, bold=True, color=CRIMSON,
                  anchor="middle")
    page.close_panel()

    # ── 上带右：解锁规则 ───────────────────────────────────────────
    rx = L + mw + gap
    rw = CONTENT_W - mw - gap
    page.open_panel("解锁规则", rx, body_top, rx + rw, body_top + 74.0)
    page.rect(rx, body_top, rx + rw, body_top + 74.0, fill=PANEL_BG, stroke=INK, w=0.35, role="panel_bg")
    page.rect(rx, body_top, rx + rw, body_top + 7.2, fill=SOFT_FILL)
    page.text(rx + 2.0, body_top + 3.8, "解锁与前置（06 / 07 章）", 3.8, bold=True,
              color=GOLD)
    page.line(rx + 2.0, body_top + 7.2, rx + rw - 2.0, body_top + 7.2, color=INK, w=0.3)
    rules = [
        ("五档解锁", "技能按 1/3/6/9/12 五档解锁，档位对应属性等级要求"),
        ("前置技能", "学一个技能前必须先满足它的前置技能与属性门槛"),
        ("12 档 = 少校", "12 档对应少校（第 12 级）；中校、上校无新技能档可开"),
        ("每级奖励", "每次晋升：2 点属性点 或 1 个技能槽（二选一）"),
        ("技能槽上限", "技能槽按 1/3/6/9/12 五档解锁，与属性等级挂钩"),
    ]
    cy = body_top + 10.6
    for k, v in rules:
        page.text(rx + 2.0, cy, k, 3.6, bold=True, color=INK)
        cy += 4.2
        for ln in page.wrap(v, rw - 4.0, 3.6):
            page.text(rx + 2.0, cy, ln, 3.6, color=SUB)
            cy += 3.6 * mk.LINE_FACTOR
        cy += 1.2
    page.close_panel()
    y = body_top + 74.0 + 2.4

    # ── 下带：144 条技能名清单（六列，按系分组）────────────────────
    # 每条只印「名称 + 有无前置」——前置全文 69 条印不下，
    # 速查表的本分是「有哪些技能、几档能开」，前置查 07 章。
    by_series: dict[str, list[list[str]]] = {s: [] for s in SERIES}
    for r in rows:
        by_series.setdefault(r[0], []).append(r)

    n_cols = 6
    tw = (CONTENT_W - gap * (n_cols - 1)) / n_cols
    st_h = BOT - 5.6 - y
    for ci, (sname, color) in enumerate(SERIES.items()):
        items = by_series.get(sname, [])
        tx = L + ci * (tw + gap)
        page.open_panel(f"系 {sname}", tx, y, tx + tw, y + st_h, kind="grid")
        page.rect(tx, y, tx + tw, y + st_h, fill=PANEL_BG, stroke=INK, w=0.35, role="panel_bg")
        page.rect(tx, y, tx + tw, y + 7.0, fill=color)
        page.text(tx + tw / 2, y + 3.8, f"{sname}系（{len(items)}）", 3.8,
                  bold=True, color=(250, 246, 238, 255), anchor="middle")
        cy = y + 10.4
        # 按等级档分组，档头用色条
        for t in TIERS:
            grp = [r for r in items if r[1] == t]
            if not grp:
                continue
            page.rect(tx + 1.4, cy - 2.2, tx + 4.0, cy + 2.0, fill=color)
            page.text(tx + 5.0, cy, f"{t} 档（{len(grp)}）", 3.6, bold=True,
                      color=color)
            cy += 5.2
            for r in grp:
                nm = r[2]
                pre = r[3] if len(r) > 3 else "—"
                has_pre = bool(pre) and pre != "—"
                # 名称（过长则折行）
                nm_lines = page.wrap(nm, tw - 7.0, 3.6, bold=True)
                page.text(tx + 2.4, cy, nm_lines[0], 3.6, bold=True, color=INK)
                if has_pre:
                    # 有前置：右上角标 ◆（形状标记，黑白也看得出）
                    page.text(tx + tw - 3.4, cy, "◆", 3.6, bold=True,
                              color=CRIMSON, anchor="middle")
                cy += 3.9
                for ln in nm_lines[1:]:
                    page.text(tx + 2.4, cy, ln, 3.6, bold=True, color=INK)
                    cy += 3.6 * mk.LINE_FACTOR
                cy += 0.6
        page.close_panel()

    mk.page_footer(page, "《夺宝猫奇兵》模组套件 · 技能速查",
                   "技能与前置以 07 章正文为准 ｜ 144 条")

    ck = mk.Check(page, min_body_size=3.53)
    ck.run(raise_on_fail=False)
    print(ck.report())
    if ck.failures:
        raise mk.LayoutError(ck.failures)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    page.save(OUT_DIR / "技能速查_A4_300dpi.png",
              OUT_DIR / "技能速查_A4.svg",
              OUT_DIR / "技能速查_A4_audit.json")
    print(f"技能速查 A4 完成：{OUT_DIR / '技能速查_A4_300dpi.png'}")
    print(f"  {len(rows)} 条 ｜ 六系 ｜ 各系 " +
          "、".join(f"{s}{len(v)}" for s, v in by_series.items()))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--outline", action="store_true", help="文字转曲（需 fontTools）")
    args = ap.parse_args()
    build(outline=args.outline)
