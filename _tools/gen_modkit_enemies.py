#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""【模组套件样品 1/3】敌人速查 A4 单页。

口径依据（lead 12-08 派单）：
  - A4 竖版 210×297 mm，出血 3 mm，安全边距 ≥10 mm，300 dpi
  - 彩印（不是书内插图），黑白复印也能用
  - 硬杠：黑白缩到 50% 每字可读；面板空白 ≤100px；标签不重叠不出画布；
    缩到 A3 彩印不糊（配色不只靠颜色，形状/明度同时区分）

内容来源：修订版/text/11_敌人与生物.md（直接解析正文，不抄旧产物）。
数值一律抄正文，脚本不造数值。

版面：抬头 + 数值通则横条 + 三栏自适应词条（字号二分自适应）。

用法：
    python _tools/gen_modkit_enemies.py
    python _tools/gen_modkit_enemies.py --outline     # 文字转曲（需 fontTools）
产物：_交换/out/美术素材_模组套件/敌人速查_A4_300dpi.png + .svg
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
SRC = ROOT / "text" / "11_敌人与生物.md"

# ── 分组 → 色 + 符号（形状+明度双通道，黑白复印也分得出）──────────────
# 符号只用微软雅黑确有字形的几何符（▸ ✦ ◈ 会印成豆腐块，已实测排除）。
GROUPS = {
    "二、野生动物": ("野兽", GREEN, "◆"),
    "三、伊萨人": ("伊萨", BLUE, "△"),
    "四、伊萨巫师": ("巫师", PURPLE, "■"),
    "五、安可尔叛军": ("叛军", CRIMSON, "●"),
    "六、西勒人": ("西勒", OCHRE, "◇"),
    "七、铎勒人": ("铎勒", STEEL, "※"),
    "八、天启": ("天启", GOLD, "★"),
}
GROUP_ORDER = list(GROUPS.keys())

# 11 章通则（抄正文 1.1/1.2/1.7）
RULES = [
    ("生命值", "16 + 体格×3 + 体型 + 身份"),
    ("体型修正", "微 −18｜小 −8｜中 0｜大 +2｜巨 +38"),
    ("身份修正", "平民 −25｜民兵 −15｜野兽 −10｜正规 0｜精锐 +5"),
    ("野兽近战", "10 + 搏斗×5"),
    ("天生防御", "近战 −N／远程 −M，独立减伤，不折算护甲等级"),
    ("遭遇基准", "4±2（随队伍人数增减）"),
    ("精锐背景", "抬升 1 名敌人身份档（施法者至多 1）"),
    ("特殊背景", "额外 +1 名敌人"),
    ("天启规则", "每场至多 1 个天启，不占人数、其余降一档"),
]


def parse_entries() -> list[dict]:
    """解析 11 章敌人词条。复用 gen_enemies.py 的分节解析器（不另造解析逻辑）。"""
    import gen_enemies as ge

    raw = ge.parse_chapter11(SRC.read_text(encoding="utf-8"))
    out = []
    for e in raw:
        det = e["detail"]
        hp = re.search(r"(?:生命|结构值)\s*(\d+)", det)
        sg = re.search(r"体格\s*(\d+)", det)
        at = re.findall(r"\*\*攻击：([^*]+)\*\*", det)
        tr = re.search(r"\*\*特性：([^*]+)\*\*", det)
        out.append({
            "section": e["section"],
            "name": e["name"],
            "hp": hp.group(1) if hp else "—",
            "size": sg.group(1) if sg else "—",
            "attack": at[0].strip() if at else "—",
            "traits": tr.group(1).strip() if tr else "",
        })
    return out


def entry_sub(e: dict) -> str:
    """一行小字：生命 / 体格 / 特性。"""
    bits = [f"生命 {e['hp']}"]
    if e["size"] != "—":
        bits.append(f"体格 {e['size']}")
    if e["traits"]:
        bits.append(e["traits"])
    return " ｜ ".join(bits)


def build(outline: bool = False):
    page = mk.Page(outline=outline)
    entries = parse_entries()

    # ── 抬头 ────────────────────────────────────────────────────────────
    y = mk.page_header(
        page,
        "敌人速查",
        "《夺宝猫奇兵》· 第十一章 敌人、遭遇与特性 ｜ 61 词条 ｜ 模组套件配件",
        accent=CRIMSON,
        tag="GM 专用",
    )

    # ── 上带：数值通则（3 列 × 3 行，正好 9 条，无空格浪费）────────────
    n_rcols = 3
    rcw = (CONTENT_W - (n_rcols - 1) * 3.0) / n_rcols
    rows = [RULES[i * n_rcols:(i + 1) * n_rcols] for i in range(3)]
    # 每行的高度按该行最大折行数算，行与行不互相压
    row_metrics = []
    for row in rows:
        cells = [(k, page.wrap(v, rcw, 2.9)) for k, v in row]
        n_lines = max(len(v) for _, v in cells)
        row_metrics.append((cells, 3.6 + n_lines * 3.5))
    rules_h = 6.2 + 1.8 + sum(h for _, h in row_metrics) + 1.4 * 3 + 1.8
    page.open_panel("数值通则", L, y, R, y + rules_h)
    page.rect(L, y, R, y + rules_h, fill=PANEL_BG, stroke=INK, w=0.35)
    page.rect(L, y, R, y + 6.2, fill=SOFT_FILL)
    page.text(L + 2.2, y + 3.2, "一、数值通则（抄 11 章 · 作战前对一遍）",
              3.7, bold=True, color=INK)
    page.line(L + 2.2, y + 6.2, R - 2.2, y + 6.2, color=INK, w=0.3)
    ry = y + 8.0
    for cells, rh in row_metrics:
        for ci, (k, vlines) in enumerate(cells):
            cx = L + 2.0 + ci * (rcw + 3.0)
            page.text(cx, ry, k, 3.0, bold=True, color=CRIMSON)
            for li, ln in enumerate(vlines):
                page.text(cx, ry + 3.6 + li * 3.5, ln, 2.9, color=INK)
        ry += rh + 1.4
    page.close_panel()
    y += rules_h + 2.4

    # ── 下带：四栏自适应词条 ────────────────────────────────────────────
    body_h = BOT - 5.6 - y
    n_cols = 4

    by_section: dict[str, list[dict]] = {}
    for e in entries:
        by_section.setdefault(e["section"], []).append(e)

    # 词条按组归并，但**装箱按词条粒度**——否则一组放不下就整组溢出，
    # 栏底会留大片空白（硬杠 2：面板内空白 ≤100px）。
    # 做法：每个组拆成「组头块 + 词条块」，装箱时组头与首条绑在一起。
    def entry_block(sec: str, e: dict, with_head: bool):
        short, color, mark = GROUPS[sec]
        sub = entry_sub(e)
        SUB_LEAD = 1.38      # 小字行距（比正文 1.55 紧，速查表要密度）

        def measure(w: float, size: float) -> float:
            h = 0.0
            if with_head:
                h += size * 1.5 + 1.2
            h += size * 1.22 + size * 0.42
            n = len(page.wrap(sub, w - 5.2, size - 0.35))
            h += n * (size - 0.35) * SUB_LEAD
            return h

        def render(x: float, y0: float, w: float, size: float) -> float:
            cy = y0
            if with_head:
                page.rect(x + 1.0, cy + 0.4, x + 4.0, cy + 3.6, fill=color)
                page.text(x + 5.2, cy + 2.2, f"{mark} {short}", size + 0.3,
                          bold=True, color=INK)
                page.line(x + 1.0, cy + 4.6, x + w - 1.0, cy + 4.6, color=color, w=0.3)
                cy += size * 1.5 + 1.2
            page.text(x + 1.4, cy + size * 0.7, e["name"], size, bold=True, color=INK)
            cy += size * 1.22
            for ln in page.wrap(sub, w - 5.2, size - 0.35):
                page.text(x + 4.6, cy + (size - 0.35) * 0.7, ln, size - 0.35, color=SUB)
                cy += (size - 0.35) * SUB_LEAD
            cy += size * 0.42
            return cy

        return mk.Block(measure, render, name=e["name"], meta={"group": sec})

    factories = []
    for sec in GROUP_ORDER:
        ents = by_section.get(sec)
        if not ents:
            continue
        for i, e in enumerate(ents):
            factories.append(lambda _sz, _sec=sec, _e=e, _h=(i == 0):
                             entry_block(_sec, _e, _h))

    mc = mk.MultiColumn(page, L, y, CONTENT_W, body_h, n_cols=n_cols, gap=2.4)
    size, cols, fill = mc.fit(factories, lo=2.5, hi=4.4)
    # 栏高按**实际内容**取，不拉满到安全区（硬杠 2：面板内空白 ≤100px）
    col_heights = []
    for col in cols:
        h = 0.0
        for blk in col:
            h += blk.measure(mc.col_w, size)
        col_heights.append(h)
    used_h = max(col_heights)

    mc.render(factories, size, cols)

    # 栏框（画完词条再补框，避免压字）；栏高取实际内容高
    for ci in range(len(cols)):
        cx = L + ci * (mc.col_w + mc.gap)
        page.open_panel(f"敌人群 {ci + 1}", cx, y, cx + mc.col_w, y + used_h)
        page.rect(cx, y, cx + mc.col_w, y + used_h, fill=None, stroke=INK, w=0.35)
        page.close_panel()

    mk.page_footer(page, "《夺宝猫奇兵》模组套件 · 敌人速查",
                   f"{len(entries)} 词条 ｜ 数值以 11 章正文为准")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    page.save(OUT_DIR / "敌人速查_A4_300dpi.png",
              OUT_DIR / "敌人速查_A4.svg",
              OUT_DIR / "敌人速查_A4_audit.json")
    print(f"敌人速查 A4 完成：{OUT_DIR / '敌人速查_A4_300dpi.png'}")
    print(f"  {len(entries)} 词条 ｜ {len(cols)} 栏 ｜ 字号 {size:.2f}mm "
          f"（≈{size * 72 / 25.4:.1f}pt）｜ 栏高 {body_h:.1f}mm 填满 {fill:.1f}mm")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--outline", action="store_true", help="文字转曲（需 fontTools）")
    args = ap.parse_args()
    build(outline=args.outline)
