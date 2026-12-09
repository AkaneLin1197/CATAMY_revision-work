#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""【模组套件 7/14】载具小队状态卡 4-up 拼版 A4（手填卡）。

内容来源：**直接解析 `text/09_载具与坐骑.md`**：
  §1.1 结构值与生命值 ｜ §1.2 载具分档与减伤 ｜ §1.11 部件损坏 d100
  §五 装甲载具条目（13 型的结构值/减伤/撞击值/掩体/乘员）
预印**固定数据**（结构值上限、减伤、撞击值、掩体、乘员），
留**手填区**（当前结构值、损坏状态、弹药、乘员状态）。

沿用 `Check` 七条硬约束，不达标不出图。

用法：python _tools/gen_modkit_squad_status.py
产物：_交换/out/美术素材_模组套件/载具小队状态卡_4up_A4_300dpi.png + .svg
"""
import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import modkit_core as mk
from modkit_core import (BLUE, BOT, CONTENT_W, CRIMSON, GOLD, GREEN, INK, L,
                         OCHRE, PANEL_BG, PURPLE, RULE, SOFT_FILL, STEEL, SUB, T)

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "_交换" / "out" / "美术素材_模组套件"
SRC = ROOT / "text" / "09_载具与坐骑.md"

TIER_COLORS = {
    "装甲车辆": GREEN,
    "重装甲车辆": BLUE,
    "超重装甲车辆": PURPLE,
    "作战车辆": OCHRE,
    "非作战车辆": STEEL,
}


def parse_vehicles() -> list[dict]:
    """解析 09 章 §五 装甲载具 13 型。"""
    text = SRC.read_text(encoding="utf-8")
    sec = text.split("## 五、装甲载具", 1)[-1].split("## 六、", 1)[0]
    entries = []
    cur = None
    for raw in sec.splitlines():
        line = raw.strip()
        m_sec = re.match(r"^###\s+5\.\d+\s+(.+)$", line)
        if m_sec:
            if cur:
                entries.append(cur)
            title = m_sec.group(1).strip()
            cur = {"title": title, "tags": []}
            continue
        if cur is None:
            continue
        m_row = re.match(
            r"^\*\*(V-A\d+)\s*｜\s*结构值\s*(\d+)\s*｜\s*(\S+?)\s*｜\s*减伤\s*(\d+)"
            r"\s*｜\s*撞击值\s*(\d+)\s*｜\s*(\S+?)掩体([^*]*)\*\*", line)
        if m_row:
            cur["code"] = m_row.group(1)
            cur["sv"] = m_row.group(2)
            cur["tier"] = m_row.group(3)
            cur["armor"] = m_row.group(4)
            cur["ram"] = m_row.group(5)
            cur["cover"] = m_row.group(6)
            cur["cover_note"] = m_row.group(7).strip("（）() ")
            continue
        if line.startswith("【") and line.endswith("】"):
            cur["tags"] = [t.strip("【】") for t in line.strip("【】").split("】")]
            continue
    if cur:
        entries.append(cur)
    for e in entries:
        m = re.match(r"^(.+?)(?:（(.+)）)?$", e["title"])
        raw = m.group(1).strip() if m else e["title"]
        # 名称去引号（卡面是标牌；留着会被避头尾挤成孤字）
        for a, b in (("“", ""), ("”", ""), ("「", ""), ("」", "")):
            raw = raw.replace(a, b)
        e["name"] = mk.clean_md(raw)
        e["role"] = (m.group(2) or "").strip() if m else ""
    return entries


def build(outline: bool = False):
    page = mk.Page(outline=outline)
    vehicles = parse_vehicles()

    y = mk.page_header(
        page,
        "载具小队状态卡 · 4-up",
        "《夺宝猫奇兵》· 第九章 装甲载具 13 型 ｜ 打印后沿裁切线裁开，灰线处手填",
        accent=STEEL,
        tag="随队填写",
    )

    # ── 拼版几何：2×2 ─────────────────────────────────────────────
    body_top = y
    body_h = BOT - 6.0 - body_top
    gap = 3.0
    card_w = (CONTENT_W - gap) / 2
    card_h = (body_h - gap) / 2

    for idx, v in enumerate(vehicles[:4]):
        cx = L + (idx % 2) * (card_w + gap)
        cy = body_top + (idx // 2) * (card_h + gap)
        draw_status_card(page, cx, cy, card_w, card_h, v, idx)
        draw_crop_marks(page, cx, cy, card_w, card_h)

    mk.page_footer(page, "《夺宝猫奇兵》模组套件 · 载具小队状态卡",
                   "固定数据以 09 章正文为准 ｜ 灰线框内手填")

    ck = mk.Check(page, min_body_size=3.53)
    ck.run(raise_on_fail=False)
    print(ck.report())
    if ck.failures:
        raise mk.LayoutError(ck.failures)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    page.save(OUT_DIR / "载具小队状态卡_4up_A4_300dpi.png",
              OUT_DIR / "载具小队状态卡_4up_A4.svg",
              OUT_DIR / "载具小队状态卡_4up_A4_audit.json")
    print(f"载具小队状态卡 4-up 第 1 页完成："
          f"{OUT_DIR / '载具小队状态卡_4up_A4_300dpi.png'}")
    print(f"  本页 4 张（{', '.join(v['code'] for v in vehicles[:4])}）｜"
          f"共 {len(vehicles)} 型，需 {((len(vehicles) + 3) // 4)} 页 A4")


def draw_crop_marks(page, x, y, w, h, arm=4.0, off=1.6):
    c = INK
    for cx0, cy0, sx, sy in [(x, y, 1, 1), (x + w, y, -1, 1),
                             (x, y + h, 1, -1), (x + w, y + h, -1, -1)]:
        page.line(cx0 + sx * off, cy0, cx0 + sx * (off + arm), cy0, color=c, w=0.25)
        page.line(cx0, cy0 + sy * off, cx0, cy0 + sy * (off + arm), color=c, w=0.25)


def draw_status_card(page, x, y, w, h, v, idx):
    """画一张载具小队状态卡。

    结构：抬头（编号 + 名称 + 档）→ 预印固定数据 → **手填区**（结构值条 /
    损坏 / 弹药 / 乘员）→ 备注行。
    """
    color = TIER_COLORS.get(v.get("tier", ""), STEEL)
    pad = 2.4
    name_size = 4.0

    page.open_panel(f"状态卡 {v.get('code', idx)}", x, y, x + w, y + h)
    page.rect(x, y, x + w, y + h, fill=PANEL_BG, stroke=INK, w=0.4, role="panel_bg")

    # ── 抬头 ─────────────────────────────────────────────────────
    head_h = 11.5
    page.rect(x + 0.6, y + 0.6, x + w - 0.6, y + head_h, fill=color)
    page.rounded_rect(x + 2.2, y + 2.6, x + 18.6, y + 9.8, radius=1.2,
                      fill=(32, 28, 24, 255), stroke=None)
    page.text(x + 3.4, y + 6.4, v.get("code", ""), 4.4, bold=True, color=GOLD)
    # 名称（缩字号优先，折行次之）
    name = v.get("name", "")
    for cand in (4.0, 3.7, 3.53):
        if page.text_w(name, cand, True) <= w - pad * 2 - 21.0:
            name_size = cand
            break
    for li, ln in enumerate(page.wrap(name, w - pad * 2 - 21.0, name_size, bold=True)):
        page.text(x + 20.4, y + 3.4 + li * name_size * 1.25 + 2.0, ln, name_size,
                  bold=True, color=(250, 246, 238, 255))
    # 档位（形状+明度：白牌）
    tier = v.get("tier", "")
    tw = page.text_w(tier, 3.6, True) + 3.0
    px1 = x + w - tw - 2.0
    page.rect(px1, y + 2.6, px1 + tw, y + 9.6, fill=(250, 246, 238, 255),
              stroke=INK, w=0.3)
    page.text(px1 + (tw - page.text_w(tier, 3.6, True)) / 2, y + 6.1, tier, 3.6,
              bold=True, color=color)

    cy = y + head_h + 1.8

    # ── 预印固定数据 ─────────────────────────────────────────────
    fixed = [("结构值上限", v.get("sv", "—")),
             ("减伤", v.get("armor", "—")),
             ("撞击值", v.get("ram", "—")),
             ("协同掩体", f"{v.get('cover', '—')}型")]
    fw = (w - pad * 2 - 3 * 1.2) / 4
    for i, (k, val) in enumerate(fixed):
        fx = x + pad + i * (fw + 1.2)
        page.rect(fx, cy, fx + fw, cy + 12.0, fill=SOFT_FILL, stroke=color, w=0.25)
        page.text(fx + fw / 2, cy + 3.4, k, 3.6, color=SUB, anchor="middle")
        page.text(fx + fw / 2, cy + 8.6, val, 4.6, bold=True, color=INK,
                  anchor="middle")
    cy += 15.0
    # 特性行起点在固定数据框之下（12.0 高的框 + 3.0 间距，文字不贴框沿）

    # 乘员 / 特性（若有）——行高按实际折行数推进，别压到固定数据框下沿
    tags = v.get("tags") or []
    if tags:
        tag_lines = page.wrap("乘员/特性：" + "、".join(tags), w - pad * 2, 3.6)
        for li, ln in enumerate(tag_lines):
            page.text(x + pad, cy + li * 3.6 * 1.32, ln, 3.6, color=color,
                      bold=True)
        cy += len(tag_lines) * 3.6 * 1.32 + 1.0

    # ── 手填区 ───────────────────────────────────────────────────
    # 灰线框 = 手填（结构值条 / 损坏 / 弹药 / 备注）
    fill_h = y + h - cy - 2.4 - 12.0
    if fill_h > 12.0:
        page.rect(x + pad, cy, x + w - pad, cy + fill_h, fill=(238, 235, 228),
                  stroke=(150, 146, 138), w=0.3)

        # 结构值条：20 格，手填当前值
        bar_y = cy + 3.0
        page.text(x + pad + 1.4, bar_y - 1.6, "结构值", 3.6, bold=True, color=INK)
        cells = 20
        bw = (w - pad * 2 - 22.0) / cells
        for i in range(cells):
            bx = x + pad + 20.0 + i * bw
            page.rect(bx, bar_y - 1.4, bx + bw - 0.25, bar_y + 2.6,
                      fill=(255, 255, 255), stroke=(150, 146, 138), w=0.2)
        bar_y += 5.0

        # 损坏 d100 记号（手填）——7 个选项按**框内可用宽**折行，
        # 不能写死两行（不同卡宽度不同，写死会溢出面板）。
        page.text(x + pad + 1.4, bar_y, "损坏：", 3.6, bold=True, color=CRIMSON)
        opts = "　".join(["□ 外部附件", "□ 武器损坏", "□ 机动受损", "□ 动力损伤",
                          "□ 观察瘫痪", "□ 舱被击穿", "□ 弹药殉爆"])
        opt_x = x + pad + 15.0
        opt_w = x + w - pad - 1.4 - opt_x
        for li, ln in enumerate(page.wrap(opts, opt_w, 3.6)):
            page.text(opt_x, bar_y + li * 4.2, ln, 3.6, color=SUB)
        bar_y += (len(page.wrap(opts, opt_w, 3.6)) + 0.6) * 4.2

        # 弹药 / 乘员状态 / 备注
        page.text(x + pad + 1.4, bar_y, "弹药：", 3.6, bold=True, color=BLUE)
        page.text(x + pad + 15.0, bar_y, "主武器 ____________ 副武器 ____________",
                  3.6, color=SUB)
        bar_y += 5.4
        page.text(x + pad + 1.4, bar_y, "乘员：", 3.6, bold=True, color=GREEN)
        page.text(x + pad + 15.0, bar_y, "车长 ______ 驾驶员 ______ 炮手 ______",
                  3.6, color=SUB)
        bar_y += 5.4
        page.text(x + pad + 1.4, bar_y, "备注：", 3.6, bold=True, color=INK)
        page.line(x + pad + 15.0, bar_y, x + w - pad - 1.0, bar_y,
                  color=(150, 146, 138), w=0.25)

    page.close_panel()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--outline", action="store_true", help="文字转曲（需 fontTools）")
    args = ap.parse_args()
    build(outline=args.outline)
