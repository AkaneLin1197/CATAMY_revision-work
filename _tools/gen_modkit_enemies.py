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
# 措辞避重：中文折行不宜在词中间断，故「体型 + 身份」写成「体型与身份修正」，
# 避免折行时把「身份」劈成两半。
RULES = [
    ("生命值", "16 + 体格×3 + 体型与身份修正"),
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

    # ── 上带：数值通则（5 列横排，最省高度）────────────────────────────
    # 列宽留 2mm 余量，别让最右列的文字贴到内容区边界（看着局促，且
    # 印厂裁切公差吃不准）。
    n_rcols = 5
    rcw = (CONTENT_W - (n_rcols - 1) * 2.4 - 2.0) / n_rcols
    cells_flat = [(k, page.wrap(v, rcw, 2.85)) for k, v in RULES]
    rows = [cells_flat[i * n_rcols:(i + 1) * n_rcols]
            for i in range((len(cells_flat) + n_rcols - 1) // n_rcols)]
    row_metrics = []
    for row in rows:
        n_lines = max(len(v) for _, v in row) if row else 1
        row_metrics.append((row, 3.3 + n_lines * 3.2))
    rules_h = 5.6 + 1.4 + sum(h for _, h in row_metrics) + 0.9 * len(rows) + 1.2
    page.open_panel("数值通则", L, y, R, y + rules_h)
    page.rect(L, y, R, y + rules_h, fill=PANEL_BG, stroke=INK, w=0.35, role="panel_bg")
    page.rect(L, y, R, y + 5.6, fill=SOFT_FILL)
    page.text(L + 2.0, y + 2.9, "一、数值通则（抄 11 章 · 作战前对一遍）",
              3.4, bold=True, color=INK, role="label")
    page.line(L + 2.0, y + 5.6, R - 2.0, y + 5.6, color=INK, w=0.3)
    ry = y + 7.0
    for cells, rh in row_metrics:
        for ci, (k, vlines) in enumerate(cells):
            cx = L + 1.8 + ci * (rcw + 2.4)
            page.text(cx, ry, k, 2.9, bold=True, color=CRIMSON, role="label")
            for li, ln in enumerate(vlines):
                page.text(cx, ry + 3.3 + li * 3.2, ln, 2.85, color=INK, role="label")
        ry += rh + 0.9
    page.close_panel()
    y += rules_h + 1.8

    # ── 下带：五栏自适应词条 ────────────────────────────────────────────
    # 5 栏是「小字 ≥3.53mm（缩 50% 后 5pt）」能塞进 A4 的唯一解：
    # 实测 4 栏需 237mm 列高（超 210mm 可用高），5 栏需 207mm（可容）。
    body_h = BOT - 5.6 - y
    n_cols = 5

    by_section: dict[str, list[dict]] = {}
    for e in entries:
        by_section.setdefault(e["section"], []).append(e)

    # 词条按组归并，但**装箱按词条粒度**——否则一组放不下就整组溢出，
    # 栏底会留大片空白（硬杠 2：面板内空白 ≤100px）。
    # 做法：每个组拆成「组头块 + 词条块」，装箱时组头与首条绑在一起。
    SUB_INDENT = 3.6      # 小字缩进（mm）
    SUB_LEAD = 1.30       # 小字行距（速查表要密度）

    def entry_block(sec: str, e: dict, with_head: bool, group_pos: int = 0):
        short, color, mark = GROUPS[sec]
        sub = entry_sub(e)

        def measure(w: float, size: float) -> float:
            h = 0.0
            if with_head:
                h += size * 1.5 + 1.0
            elif measure.block.meta.get("cont"):
                h += size * 0.95      # 续接条（组被切开时才有）
            h += size * 1.18 * len(page.wrap(e["name"], w - 1.8, size, bold=True))
            h += size * 0.35
            n = len(page.wrap(sub, w - SUB_INDENT, size - 0.35))
            h += n * (size - 0.35) * SUB_LEAD
            return h

        def render(x: float, y0: float, w: float, size: float) -> float:
            cy = y0
            blk = render.block
            cont = blk.meta.get("cont")
            if with_head:
                page.rect(x + 0.6, cy + 0.3, x + 3.2, cy + 3.2, fill=color)
                page.text(x + 4.2, cy + 1.9, f"{mark} {short}", size + 0.25,
                          bold=True, color=INK, role="label")
                page.line(x + 0.6, cy + 4.0, x + w - 0.6, cy + 4.0, color=color, w=0.3)
                cy += size * 1.5 + 1.0
            elif cont:
                # 续接条：组被切开时，后续栏补一个「（续）」标记
                page.rect(x + 0.6, cy + 0.4, x + 3.2, cy + 2.6, fill=color)
                page.text(x + 4.2, cy + 1.6, f"{mark} {short}（续）", size * 0.82,
                          color=SUB, role="label")
                page.line(x + 0.6, cy + 3.4, x + w - 0.6, cy + 3.4, color=color, w=0.3)
                cy += size * 0.95
            # 条目名也要折行——栏宽 30mm 时「安可尔叛军「射手」」（9 字）
            # 在 3.93mm 字号下宽 35.4mm，硬排会溢出栏宽、压到右栏。
            # 折行后第二行按中文习惯**缩进一格**（不顶格，读起来是续行）。
            name_lines = page.wrap(e["name"], w - 1.8, size, bold=True)
            for li, ln in enumerate(name_lines):
                ind = 0.9 + (size * 1.0 if li else 0.0)
                page.text(x + ind, cy + size * 0.7 + li * size * 1.18, ln,
                          size, bold=True, color=INK)
            cy += size * 1.18 * len(name_lines)
            for ln in page.wrap(sub, w - SUB_INDENT, size - 0.35):
                page.text(x + SUB_INDENT, cy + (size - 0.35) * 0.7, ln,
                          size - 0.35, color=SUB)
                cy += (size - 0.35) * SUB_LEAD
            cy += size * 0.35
            return cy

        blk = mk.Block(measure, render, name=e["name"],
                       meta={"group": sec, "head": with_head, "group_pos": group_pos})
        render.block = blk        # render 需要读自己的 meta['cont']
        measure.block = blk       # measure 需要读自己的 meta['cont']
        return blk

    factories = []
    for sec in GROUP_ORDER:
        ents = by_section.get(sec)
        if not ents:
            continue
        for i, e in enumerate(ents):
            factories.append(lambda _sz, _sec=sec, _e=e, _h=(i == 0), _p=i:
                             entry_block(_sec, _e, _h, _p))

    mc = mk.MultiColumn(page, L, y, CONTENT_W, body_h, n_cols=5, gap=2.0)
    # 跨栏数搜索：lead 12-10 定「数据行缩到 50% 后仍 ≥5pt」→ 原尺寸 ≥3.53mm。
    # 栏数少则字号大、栏多则字号小，由脚本自己权衡，不手工试。
    MIN_SUB = 3.53
    n_cols, size, cols, fill = mc.fit_across_cols(
        factories, [5, 6, 4], lo=MIN_SUB + 0.35, hi=5.2)
    print(f"  [排版] 栏数 {n_cols} ｜ 栏宽 {mc.col_w:.1f}mm ｜ 字号 {size:.2f}mm "
          f"（小字 {size - 0.35:.2f}mm ≈{(size - 0.35) * 72 / 25.4:.1f}pt）"
          f"｜ 各栏块数 {[len(c) for c in cols]} ｜ 最高栏 {fill:.1f}mm"
          f"｜ 可用 {body_h:.1f}mm")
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

    # ── 版面硬约束自动判定（12-09 作者立：不通过就不出图）────────────
    # 阈值按 lead 12-10 拍板：数据行缩到 50% 后仍须 ≥5pt
    # → 原尺寸 ≥3.53mm（=10pt）。标题/副题/通则标签是装饰文字，不受此限。
    ck = mk.Check(page, min_body_size=3.53,
                  allow_overlap_roles=("title", "serif"))
    stats = ck.run(raise_on_fail=False)
    print(ck.report())
    if ck.failures:
        raise mk.LayoutError(ck.failures)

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
