#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""【模组套件 13/14】遭遇速查 A4 单页（构造规则 + 61 敌人索引）。

内容来源：**直接解析 `text/11_敌人与生物.md`**：
  §1.7 遭遇构造（基准人数 / 基准档次 / 精锐抬档 / 特殊加人 + 三行示例表）
  §二–§八 各敌人条目（族群 / 名称 / 身份标签 / 生命 / 体格）

沿用 `Check` 七条硬约束，不达标不出图。

用法：python _tools/gen_modkit_encounter.py
产物：_交换/out/美术素材_模组套件/遭遇速查_A4_300dpi.png + .svg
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
SRC = ROOT / "text" / "11_敌人与生物.md"

# 族群配色（形状 + 明度双通道）
GROUPS = {
    "二、野生动物": (GREEN, "◆", "野兽"),
    "三、伊萨人": (BLUE, "△", "伊萨"),
    "四、伊萨巫师": (PURPLE, "■", "巫师"),
    "五、安可尔叛军": (CRIMSON, "●", "叛军"),
    "六、西勒人": (OCHRE, "◇", "西勒"),
    "七、铎勒人": (STEEL, "※", "铎勒"),
    "八、天启": (GOLD, "★", "天启"),
}


def parse_construction() -> list[list[str]]:
    """§1.7 遭遇构造示例表。"""
    text = SRC.read_text(encoding="utf-8")
    sec = text.split("### 1.7 遭遇构造", 1)[-1].split("## 二、", 1)[0]
    rows = []
    for line in sec.splitlines():
        s = line.strip()
        if not s.startswith("|"):
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if len(cells) < 3:
            continue
        if cells[0] in ("队伍",) or set(cells[0]) <= {"-", " "}:
            continue
        rows.append([mk.clean_md(c) for c in cells[:3]])
    return rows


def parse_enemies() -> dict:
    """解析各敌人条目：族群 → [(名称, 身份标签, 生命, 体格)]。"""
    import gen_enemies as ge
    text = SRC.read_text(encoding="utf-8")
    raw = ge.parse_chapter11(text)
    out = {}
    for e in raw:
        det = e["detail"]
        hp = re.search(r"(?:生命|结构值)\s*(\d+)", det)
        sg = re.search(r"体格\s*(\d+)", det)
        tags = "、".join(e["tags"]) if e["tags"] else ""
        out.setdefault(e["section"], []).append({
            "name": mk.clean_md(e["name"]),
            "tags": tags,
            "hp": hp.group(1) if hp else "—",
            "sg": sg.group(1) if sg else "—",
        })
    return out


def build(outline: bool = False):
    page = mk.Page(outline=outline)
    examples = parse_construction()
    enemies = parse_enemies()

    y = mk.page_header(
        page,
        "遭遇速查",
        "《夺宝猫奇兵》· 第十一章 遭遇构造与敌人索引 ｜ 人数 × 背景 决定敌人",
        accent=GOLD,
        tag="GM 专用",
    )

    body_top = y
    gap = 2.4

    # ── 上带左：遭遇构造四条规则 ───────────────────────────────────
    lw = (CONTENT_W - gap) * 0.44
    rw = CONTENT_W - lw - gap
    rx = L + lw + gap

    rules = [
        ("基准人数", "标准小队 4 人 → 遭遇同级敌人 4±2 个（2–6）；队伍每增减 1 人，区间上下限同步增减 1"),
        ("基准档次", "按队伍平均身份对档：平民队遇平民、民兵队遇民兵、正规队遇正规"),
        ("精锐抬档", "每 1 名精锐背景玩家 → 1 名敌人身份档 +1 阶；抬档总数不超过敌军一半（向上取整），其中施法者至多 1 名"),
        ("特殊加人", "队伍有特殊背景角色 → 敌军人数 +1；不提高档次，但围上来的人更多"),
    ]
    rh = 132.0
    page.open_panel("遭遇构造", L, body_top, L + lw, body_top + rh)
    page.rect(L, body_top, L + lw, body_top + rh, fill=PANEL_BG, stroke=INK, w=0.35, role="panel_bg")
    page.rect(L, body_top, L + lw, body_top + 7.2, fill=SOFT_FILL)
    page.text(L + 2.0, body_top + 3.8, "遭遇构造（11 章 1.7）", 3.8, bold=True,
              color=GOLD)
    page.line(L + 2.0, body_top + 7.2, L + lw - 2.0, body_top + 7.2, color=INK, w=0.3)
    cy = body_top + 10.4
    for k, v in rules:
        page.text(L + 2.0, cy, k, 3.8, bold=True, color=CRIMSON)
        cy += 4.4
        for ln in page.wrap(v, lw - 4.0, 3.6):
            page.text(L + 2.0, cy, ln, 3.6, color=INK)
            cy += 3.6 * mk.LINE_FACTOR
        cy += 1.4
    # 示例表
    if examples:
        cy += 0.8
        for r in examples:
            page.text(L + 2.0, cy, r[0], 3.6, bold=True, color=BLUE)
            cy += 4.2
            for ln in page.wrap(f"{r[1]} 名｜{r[2]}", lw - 4.0, 3.6):
                page.text(L + 2.0, cy, ln, 3.6, color=SUB)
                cy += 3.6 * mk.LINE_FACTOR
            cy += 0.8
    page.close_panel()

    # ── 上带右：档次速查（谁配什么敌人）────────────────────────────
    # 敌人逐条索引不印在这里——第 1 套「敌人速查」已有 61 条完整词条
    # （名称/生命/体格/特性）。这张聚焦「遭遇构造」：档次怎么对、谁配什么。
    page.open_panel("档次与施法者", rx, body_top, rx + rw, body_top + rh)
    page.rect(rx, body_top, rx + rw, body_top + rh, fill=PANEL_BG, stroke=INK, w=0.35, role="panel_bg")
    page.rect(rx, body_top, rx + rw, body_top + 7.2, fill=SOFT_FILL)
    page.text(rx + 2.0, body_top + 3.8, "档次速查（11 章 1.7 + 各族条目）",
              3.8, bold=True, color=GOLD)
    page.line(rx + 2.0, body_top + 7.2, rx + rw - 2.0, body_top + 7.2, color=INK, w=0.3)
    cy = body_top + 10.4
    tiers = [
        ("平民", "平民队遇平民", "野兽 · 农户 · 牧民 · 叛军新兵"),
        ("民兵", "民兵队遇民兵", "伊萨征召兵 · 西勒民兵 · 叛军新兵"),
        ("正规", "正规队遇正规", "伊萨武士 · 弓手 · 骑兵 · 铎勒正规军"),
        ("精锐", "精锐背景抬档", "伊萨重型武士 · 具装骑士 · 精锐步弓手 · 铎勒精锐"),
        ("施法者", "每场至多 1 名", "伊萨八色巫师 · 黑冠巫师 · 启示修女"),
        ("天启", "每场至多 1 个", "伊萨天武者 · 黑冠巫师 · 启示修女"),
    ]
    for k, when, who in tiers:
        page.rect(rx + 2.0, cy - 2.2, rx + 5.0, cy + 1.8, fill=GOLD)
        page.text(rx + 6.2, cy, k, 3.8, bold=True, color=INK)
        page.text(rx + 22.0, cy, when, 3.6, color=CRIMSON)
        cy += 4.4
        for ln in page.wrap(who, rw - 6.0, 3.6):
            page.text(rx + 6.2, cy, ln, 3.6, color=SUB)
            cy += 3.6 * mk.LINE_FACTOR
        cy += 1.4
    # 各族群条目数（快速掌握敌人池）
    page.line(rx + 2.0, cy - 2.0, rx + rw - 2.0, cy - 2.0, color=RULE, w=0.2)
    page.text(rx + 2.0, cy + 1.4, "各族群条目数", 3.8, bold=True, color=GOLD)
    cy += 6.0
    for gname, (color, mark, short) in GROUPS.items():
        if gname not in enemies:
            continue
        page.rect(rx + 2.0, cy - 2.2, rx + 5.0, cy + 1.8, fill=color)
        page.text(rx + 6.2, cy, f"{mark} {short}", 3.6, color=INK)
        page.text(rx + rw - 4.0, cy, f"{len(enemies[gname])} 条", 3.6, bold=True,
                  color=INK, anchor="end")
        cy += 5.4
    page.close_panel()
    y = body_top + rh + 2.4

    # ── 下带：遭遇强度速算 ─────────────────────────────────────────
    st_y = y
    st_h = BOT - 5.6 - st_y
    page.open_panel("遭遇强度速算", L, st_y, R, st_y + st_h)
    page.rect(L, st_y, R, st_y + st_h, fill=PANEL_BG, stroke=INK, w=0.35, role="panel_bg")
    page.rect(L, st_y, R, st_y + 7.2, fill=SOFT_FILL)
    page.text(L + 2.0, st_y + 3.8, "遭遇强度速算（人数 → 敌军数）", 3.8, bold=True,
              color=CRIMSON)
    page.line(L + 2.0, st_y + 7.2, R - 2.0, st_y + 7.2, color=INK, w=0.3)

    # 上排：队伍人数 → 敌军区间
    cw = (CONTENT_W - 6.0) / 8
    page.text(L + 3.0, st_y + 10.4, "队伍人数", 3.6, bold=True, color=INK)
    for i, n in enumerate(range(2, 10)):
        cx = L + 3.0 + i * cw
        lo = max(1, n - 2)
        hi = n + 2
        page.text(cx + cw / 2, st_y + 15.4, str(n), 4.6, bold=True, color=BLUE,
                  anchor="middle")
        page.text(cx + cw / 2, st_y + 21.0, f"{lo}–{hi}", 3.6, color=INK,
                  anchor="middle")
        page.line(cx + 4.0, st_y + 17.6, cx + cw - 4.0, st_y + 17.6, color=RULE, w=0.2)
    page.text(L + 3.0, st_y + 25.4, "（另有：精锐背景每人 +1 档；特殊背景 +1 人）",
              3.6, color=SUB)

    # 下排：修正项与上限（可算的四条）
    cy2 = st_y + 30.0
    page.line(L + 2.0, cy2 - 2.0, R - 2.0, cy2 - 2.0, color=RULE, w=0.2)
    fixes = [
        ("精锐背景", "每 1 名精锐背景玩家 → 1 名敌人身份档 +1 阶（民兵→正规→精锐）"),
        ("抬档上限", "抬档总数 ≤ 敌军一半（向上取整）；其中施法者至多 1 名"),
        ("特殊背景", "队伍有特殊背景角色 → 敌军人数 +1（不提高档次）"),
        ("施法者 / 天启", "每场至多 1 名施法者；至多 1 个天启（不占人数，其余降一档）"),
    ]
    fx = (CONTENT_W - 6.0) / 2
    for i, (k, v) in enumerate(fixes):
        cx = L + 3.0 + (i % 2) * (fx + 1.0)
        yy = cy2 + 2.0 + (i // 2) * 17.0
        page.rect(cx, yy - 2.2, cx + 3.4, yy + 1.8, fill=CRIMSON)
        page.text(cx + 4.6, yy, k, 3.8, bold=True, color=INK)
        for li, ln in enumerate(page.wrap(v, fx - 5.0, 3.6)):
            page.text(cx + 4.6, yy + 4.6 + li * 3.6 * mk.LINE_FACTOR, ln, 3.6,
                      color=INK)
    page.close_panel()

    mk.page_footer(page, "《夺宝猫奇兵》模组套件 · 遭遇速查",
                   "敌人条目以 11 章正文为准 ｜ 敌数由 GM 在区间内取")

    ck = mk.Check(page, min_body_size=3.53)
    ck.run(raise_on_fail=False)
    print(ck.report())
    if ck.failures:
        raise mk.LayoutError(ck.failures)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    page.save(OUT_DIR / "遭遇速查_A4_300dpi.png",
              OUT_DIR / "遭遇速查_A4.svg",
              OUT_DIR / "遭遇速查_A4_audit.json")
    print(f"遭遇速查 A4 完成：{OUT_DIR / '遭遇速查_A4_300dpi.png'}")
    print(f"  规则 4 条 ｜ 示例 {len(examples)} 行 ｜ "
          f"敌人 {sum(len(v) for v in enemies.values())} 条")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--outline", action="store_true", help="文字转曲（需 fontTools）")
    args = ap.parse_args()
    build(outline=args.outline)
