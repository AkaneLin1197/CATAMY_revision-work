#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""【模组套件样品 2/3】战车档案卡 4-up 拼版 A4。

口径依据（lead 12-08 派单 §二 第二类 + 12-10 补充）：
  - 13 张战车档案卡做 **4-up 拼版 A4（2×2）**，不是每张一张 A4
  - 打完裁纸刀裁开就是一套
  - 沿用 `Check` 七条硬约束，不达标不出图

内容来源：**直接解析 `text/09_载具与坐骑.md` §五**，不抄旧产物、不造数值。
结构值/减伤/撞击值/掩体 从正文条目首行取；武器与特性从条目内取。

用法：
    python _tools/gen_modkit_vehicles.py
    python _tools/gen_modkit_vehicles.py --outline     # 文字转曲
产物：_交换/out/美术素材_模组套件/战车档案卡_4up_A4_300dpi.png + .svg
"""
import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import modkit_core as mk
from modkit_core import (BLUE, BOT, CONTENT_W, CRIMSON, GOLD, GREEN, INK, L,
                         OCHRE, PANEL_BG, PURPLE, R, RULE, SOFT_FILL, STEEL, SUB, T)

CARD_HEAD_H = 12.5      # 卡片抬头条高度（mm），measure 与 draw 必须一致

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "_交换" / "out" / "美术素材_模组套件"
SRC = ROOT / "text" / "09_载具与坐骑.md"

# 档 → 色（形状 + 明度双通道：色块 + 左侧竖条粗细）
TIER = {
    "斥候骑兵级": (GREEN, "斥候 · 轻装"),
    "重骑兵级": (BLUE, "重骑兵 · 中型"),
    "具装骑兵级": (CRIMSON, "具装 · 重装"),
    "敕令骑兵级": (PURPLE, "敕令 · 超重"),
    "双足平台": (OCHRE, "双足 · 机甲"),
    "作战车辆": (STEEL, "作战 · 轻型"),
    "实验性": (GOLD, "实验 · 运载"),
}


def card_name(name: str) -> str:
    """卡面名称：去掉成对引号（正文行文引号，卡面标牌不必保留）。

    留着引号会在折行时被避头尾挤成孤字（右引号不能落行首）。
    """
    for a, b in (("“", ""), ("”", ""), ("「", ""), ("」", ""),
                 ('"', ""), ("'", "")):
        name = name.replace(a, b)
    return name.strip()


def clean_md(text: str) -> str:
    """去掉 Markdown 标记，成品不印星号。

    正文里 `**+40**`、`**无视护甲**` 这类粗体标记**不能印到成品上**——
    星号是排版标记，不是给读者看的内容。这里剥掉粗体标记但保留文字。
    """
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
    text = text.replace("**", "")
    return text.strip()


def parse_vehicles() -> list[dict]:
    """解析 09 章 §五 装甲载具。每条：编号/结构值/档/减伤/撞击值/掩体/特性/武器/描述。"""
    text = SRC.read_text(encoding="utf-8")
    sec5 = text.split("## 五、装甲载具", 1)[-1].split("## 六、", 1)[0]
    lines = sec5.splitlines()
    entries: list[dict] = []
    cur: dict | None = None
    for raw in lines:
        line = raw.strip()
        m_sec = re.match(r"^###\s+5\.\d+\s+(.+)$", line)
        if m_sec:
            if cur:
                entries.append(cur)
            title = m_sec.group(1).strip()
            cur = {"title": title, "tags": [], "weapons": [], "desc": ""}
            continue
        if cur is None:
            continue
        m_row = re.match(
            r"^\*\*(V-A\d+)\s*｜\s*结构值\s*(\d+)\s*｜\s*(\S+?)\s*｜\s*减伤\s*(\d+)"
            r"\s*｜\s*撞击值\s*(\d+)\s*｜\s*(\S+?)掩体([^*]*)\*\*", line)
        if m_row:
            cur["code"] = m_row.group(1)
            cur["sv"] = m_row.group(2)
            cur["tier_raw"] = m_row.group(3)
            cur["armor"] = m_row.group(4)
            cur["ram"] = m_row.group(5)
            cur["cover"] = m_row.group(6)
            # 掩体后可能带括号补充（如「三型掩体（一旦启动，为周围步兵提供）」）
            cur["cover_note"] = m_row.group(7).strip("（）() ")
            continue
        if line.startswith("【") and line.endswith("】"):
            cur["tags"] = [clean_md(t.strip("【】")) for t in line.strip("【】").split("】")]
            continue
        m_w = re.match(r"^-\s*\*\*(.+?)\*\*：(.+)$", line)
        if m_w:
            cur["weapons"].append((m_w.group(1), clean_md(m_w.group(2))))
            continue
        if line.startswith("- "):
            cur["weapons"].append(("", clean_md(line[2:])))
            continue
        if line and not line.startswith(">"):
            cur["desc"] = (cur["desc"] + " " + clean_md(line)).strip()
    if cur:
        entries.append(cur)

    # 拆标题：名称 + 定位
    for e in entries:
        m = re.match(r"^(.+?)(?:（(.+)）)?$", e["title"])
        e["name"] = m.group(1).strip() if m else e["title"]
        e["role"] = (m.group(2) or "").strip() if m else ""
    return entries


def tier_style(tier_raw: str, name: str):
    """按正文档位名配色；双足/作战/实验型按名称判定。"""
    for k, v in TIER.items():
        if k in tier_raw or k in name:
            return v
    return (STEEL, "作战 · 轻型")


def build(outline: bool = False, page_no: int = 1):
    page = mk.Page(outline=outline)
    entries = parse_vehicles()
    per_page = 4
    total_pages = (len(entries) + per_page - 1) // per_page
    idx0 = (page_no - 1) * per_page
    this_page = entries[idx0:idx0 + per_page]

    y = mk.page_header(
        page,
        "战车档案卡 · 4-up 拼版",
        "《夺宝猫奇兵》· 第九章 装甲载具 13 型 ｜ 打印后沿裁切线裁开即成 13 张卡",
        accent=BLUE,
        tag="GM 专用",
    )

    # ── 拼版几何：2×2，卡片 + 裁切线 ───────────────────────────────
    # A4 内容区 190×277；四张卡 2×2，每格 95×138.5mm（含卡间距）
    # 卡片本身取 92×132mm，四周留 1.5mm 裁切余量。
    body_top = y
    body_h = BOT - 6.0 - body_top
    gap = 3.0
    card_w = (CONTENT_W - gap) / 2
    card_h = (body_h - gap) / 2

    # 4-up 拼版的关键：**四张卡必须等高**（裁切才对齐）。
    # 卡内空白按「内容区底边」判定——用 page.set_content_bottom() 声明，
    # 这样「等高卡里内容少的」不会被误判成大片空白。
    heights = [measure_card(page, card_w, e) for e in this_page]
    uniform_h = min(card_h, max(heights)) if heights else card_h

    for idx, e in enumerate(this_page):
        cx = L + (idx % 2) * (card_w + gap)
        cy = body_top + (idx // 2) * (card_h + gap)
        draw_card(page, cx, cy, card_w, uniform_h, e, idx)
        # 裁切标记：格子四角的短角线（裁切刀沿此下刀，四张卡拼成一页）
        draw_crop_marks(page, cx, cy, card_w, uniform_h)

    mk.page_footer(page, "《夺宝猫奇兵》模组套件 · 战车档案卡",
                   f"第 {page_no} 页（{idx0 + len(this_page)}/13）｜ 数值以 09 章正文为准")

    # ── 版面硬约束自动判定（12-10 lead：不达标不出图）────────────────
    ck = mk.Check(page, min_body_size=3.53)
    stats = ck.run(raise_on_fail=False)
    print(f"第 {page_no} 页：{ck.report()}")
    if ck.failures:
        raise mk.LayoutError(ck.failures)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    suf = "" if page_no == 1 else f"_P{page_no}"
    page.save(OUT_DIR / f"战车档案卡_4up_A4{suf}_300dpi.png",
              OUT_DIR / f"战车档案卡_4up_A4{suf}.svg",
              OUT_DIR / f"战车档案卡_4up_A4{suf}_audit.json")
    print(f"  本页 {len(this_page)} 张（{', '.join(e['code'] for e in this_page)}）"
          f"｜共 {len(entries)} 型，需 {total_pages} 页 A4")
    return OUT_DIR / f"战车档案卡_4up_A4{suf}_300dpi.png"


def draw_crop_marks(page, x, y, w, h, arm=4.0, off=1.6):
    """格子四角的裁切标记（短角线，不进卡内）。

    4-up 拼版：打印后沿这些角线下刀裁开，四张卡成为独立卡片。
    标记画在**格子边界外侧**，不压内容、不影响卡面。
    """
    c = INK
    corners = [
        (x, y, 1, 1), (x + w, y, -1, 1),
        (x, y + h, 1, -1), (x + w, y + h, -1, -1),
    ]
    for cx0, cy0, sx, sy in corners:
        page.line(cx0 + sx * off, cy0, cx0 + sx * (off + arm), cy0, color=c, w=0.25)
        page.line(cx0, cy0 + sy * off, cx0, cy0 + sy * (off + arm), color=c, w=0.25)


def fit_name(page, e, name_w):
    """名称排版：优先缩字号放进 1 行，放不下再折行。

    返回 (字号, 行列表)。measure 与 draw 必须用同一套算法，
    否则卡高算错（Check 会报越面板）。

    **卡面上名称不带引号**：正文用「"长刀"」是行文里的引号，
    卡面是标牌，去掉更干净；留着会在折行时被避头尾挤成孤字
    （右引号不能落行首 → 第二行只剩一个「"」）。
    """
    name = card_name(e.get("name", ""))
    for cand in (4.4, 4.0, 3.7, 3.53):
        if page.text_w(name, cand, True) <= name_w:
            return cand, page.wrap(name, name_w, cand, bold=True)
    return 3.53, page.wrap(name, name_w, 3.53, bold=True)


def measure_card(page, w, e):
    """量一张卡的**总高**（抬头条 + 内容）。"""
    color, tier_tag = tier_style(e.get("tier_raw", ""), e.get("name", ""))
    pad = 2.4
    stats_size, body_size, wpn_size, desc_size = 3.6, 3.6, 3.6, 3.6

    # 抬头高度随名称行数变化（与 draw_card 同一算法）
    tier_size = 3.6
    tier_w = page.text_w(tier_tag, tier_size, True) + 3.2
    name_w = w - pad * 2 - 20.0 - tier_w - 3.0
    name_size, name_lines = fit_name(page, e, name_w)
    head_h = max(CARD_HEAD_H, 2.4 + len(name_lines) * name_size * 1.25 + 3.0)

    stats_text = (f"结构值 {e.get('sv','')} ｜ {e.get('tier_raw','')} ｜ "
                  f"减伤 {e.get('armor','')} ｜ 撞击值 {e.get('ram','')} ｜ "
                  f"{e.get('cover','')}掩体")
    if e.get("cover_note"):
        stats_text += f"（{e['cover_note']}）"
    stats_lines = page.wrap(stats_text, w - pad * 2 - 2.4, stats_size)
    role_lines = page.wrap(f"定位：{e['role']}", w - pad * 2, body_size) if e.get("role") else []
    tag_text = "特性：" + "、".join(e.get("tags") or [])
    tag_lines = page.wrap(tag_text, w - pad * 2, body_size) if tag_text != "特性：" else []

    h = stats_size * 1.35 * len(stats_lines) + 2.4
    h += body_size * 1.35 * len(role_lines) + (1.0 if role_lines else 0)
    h += body_size * 1.35 * len(tag_lines) + (1.0 if tag_lines else 0)
    for wname, wdesc in e.get("weapons", []):
        lines = page.wrap(wdesc, w - pad * 2 - 4.0, wpn_size)
        h += wpn_size * 1.35 * (1 + len(lines)) + 0.7
    if e.get("desc"):
        lines = page.wrap(e.get("desc", ""), w - pad * 2, desc_size)
        h += 1.0 + 3.6 * 1.3 + desc_size * 1.32 * len(lines)
    return head_h + h


def draw_card(page, x, y, w, h, e, idx):
    """画一张战车档案卡（高度由调用方给定，4-up 拼版要求等高）。"""
    color, tier_tag = tier_style(e.get("tier_raw", ""), e.get("name", ""))
    pad = 2.4

    # ── 头部尺寸（先算，供名称区宽度使用）──────────────────────────
    # 抬头条高度随名称行数增长——名称折行到第二行时，条不够高会压到参数条
    # （Check 报「压字」）。V-A13「骏马 HGT.670 全地形轻型装甲运载车"花豹"」
    # 就是这种情况。
    #
    # 名称**优先缩字号而不是折行**：中文名称折到 3 行会出现孤字（如末尾只剩
    # 一个右引号），很难看。先试着在 1 行内放下，放不下再折行。
    name_size = 4.4
    tier_size = 3.6
    tier_w = page.text_w(tier_tag, tier_size, True) + 3.2
    name_w = w - pad * 2 - 20.0 - tier_w - 3.0
    name_size, name_lines = fit_name(page, e, name_w)
    head_h = max(CARD_HEAD_H, 2.4 + len(name_lines) * name_size * 1.25 + 3.0)

    stats_size = 3.6
    stats_text = (f"结构值 {e.get('sv','')} ｜ {e.get('tier_raw','')} ｜ "
                  f"减伤 {e.get('armor','')} ｜ 撞击值 {e.get('ram','')} ｜ "
                  f"{e.get('cover','')}掩体")
    if e.get("cover_note"):
        stats_text += f"（{e['cover_note']}）"
    stats_lines = page.wrap(stats_text, w - pad * 2 - 2.4, stats_size)

    body_size = 3.6
    role_lines = page.wrap(f"定位：{e['role']}", w - pad * 2, body_size) if e.get("role") else []
    tag_text = "特性：" + "、".join(e.get("tags") or [])
    tag_lines = page.wrap(tag_text, w - pad * 2, body_size) if tag_text != "特性：" else []

    wpn_size = 3.6
    wpn_blocks = []
    for wname, wdesc in e.get("weapons", []):
        head = f"◆ {wname}" if wname else "◆"
        wpn_blocks.append((head, page.wrap(wdesc, w - pad * 2 - 4.0, wpn_size)))

    desc_size = 3.6
    desc_lines = page.wrap(e.get("desc", ""), w - pad * 2, desc_size) if e.get("desc") else []

    page.open_panel(f"卡 {e.get('code', idx)}", x, y, x + w, y + h)
    page.rect(x, y, x + w, y + h, fill=PANEL_BG, stroke=INK, w=0.4, role="panel_bg")
    # ── 顶部标题条 ────────────────────────────────────────────────
    page.rect(x + 0.6, y + 0.6, x + w - 0.6, y + head_h, fill=color)
    page.rounded_rect(x + 2.2, y + 2.8, x + 19.6, y + 10.6, radius=1.2,
                      fill=(32, 28, 24, 255), stroke=None)
    page.text(x + 3.4, y + 6.8, e.get("code", ""), 4.8, bold=True, color=GOLD)
    ny = y + 2.4
    for ln in name_lines:
        page.text(x + 21.6, ny + 2.1, ln, name_size, bold=True,
                  color=(250, 246, 238, 255))
        ny += name_size * 1.25
    # 档位标签：右端白牌（形状+明度区分，不只靠颜色）
    # 牌宽 = 字宽 + 两侧内边距；文字在牌内**居中**——
    # 起点 = 牌左 + (牌宽 - 字宽)/2，不能用「牌心 - 字宽/2」再减内边距
    # （那样会偏出牌外，正是 Check 报「越面板」的原因）。
    plate_x1 = x + w - tier_w - 2.0
    page.rect(plate_x1, y + 2.8, plate_x1 + tier_w, y + 10.4,
              fill=(250, 246, 238, 255), stroke=INK, w=0.3)
    page.text(plate_x1 + (tier_w - page.text_w(tier_tag, tier_size, True)) / 2,
              y + 6.6, tier_tag, tier_size, bold=True, color=color)

    cy = y + head_h + 1.6

    # ── 五元组参数条（按宽度折行）──────────────────────────────────
    stats_h = stats_size * 1.35 * len(stats_lines) + 1.8
    page.rect(x + 1.4, cy, x + w - 1.4, cy + stats_h, fill=SOFT_FILL,
              stroke=color, w=0.3)
    sy = cy + 1.6
    for ln in stats_lines:
        page.text(x + 2.6, sy, ln, stats_size, bold=True, color=INK)
        sy += stats_size * 1.35
    cy += stats_h + 1.6

    # ── 定位 ──────────────────────────────────────────────────────
    for ln in role_lines:
        page.text(x + pad, cy, ln, body_size, color=CRIMSON)
        cy += body_size * 1.35
    if role_lines:
        cy += 1.0

    # ── 特性词 ────────────────────────────────────────────────────
    for ln in tag_lines:
        page.text(x + pad, cy, ln, body_size, bold=True, color=color)
        cy += body_size * 1.35
    if tag_lines:
        cy += 1.0

    # ── 武器 ──────────────────────────────────────────────────────
    for head, lines in wpn_blocks:
        page.text(x + pad, cy, head, wpn_size, bold=True, color=INK)
        cy += wpn_size * 1.35
        for ln in lines:
            page.text(x + pad + 3.6, cy, ln, wpn_size, color=INK)
            cy += wpn_size * 1.35
        cy += 0.7

    # ── 备注 ──────────────────────────────────────────────────────
    if desc_lines:
        cy += 0.4
        page.text(x + pad, cy, "备注", 3.6, bold=True, color=SUB, role="label")
        cy += 3.6 * 1.3
        for ln in desc_lines:
            page.text(x + pad, cy, ln, desc_size, color=SUB)
            cy += desc_size * 1.32

    # 内容区底边声明：4-up 卡等高，空白按「内容区」判定，不按整卡
    page.set_content_bottom(f"卡 {e.get('code', idx)}", cy + 1.0)

    page.close_panel()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--outline", action="store_true", help="文字转曲（需 fontTools）")
    ap.add_argument("--page", type=int, default=0,
                    help="第几页（1 起，每页 4 张）；不填 = 全部页")
    args = ap.parse_args()
    if args.page:
        build(outline=args.outline, page_no=args.page)
    else:
        for pn in range(1, 5):
            build(outline=args.outline, page_no=pn)
