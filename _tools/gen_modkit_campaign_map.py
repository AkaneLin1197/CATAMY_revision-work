#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""【模组套件 8/14】战役拓扑图 A4 单页。

口径（lead 12-10 裁定：**混合方案**）：
  · **正文可考地点**——实线连接 + 实心标记 + 正常字重；
  · **推定节点**——虚线连接 + 空心标记 + 「待定」标记，等作者定名。

可考地点（出自 `text/13_专有名词列表.md` 与正文，7 个）：
  新诺特（新诺特拉维简称，安玛殖民时代核心据点）｜新南湾（帝国西部战线南端）
  埃加尔（僵持战线据点）｜阿西涅高地（八小时攻坚旧案发生地）
  休列斯森林（阿拉米厄大胜之地）｜果戈里山（德福瑞斯将军名言中的山）
  残阳之门（铁穹带来的传送门）

推定节点沿用 `_tools/gen_campaign_map.py` 的 NODES/ROUTES（26 点 27 路），
**仅作位置参考，节点名一律标「待定」**。

沿用 `Check` 七条硬约束，不达标不出图。

用法：python _tools/gen_modkit_campaign_map.py
产物：_交换/out/美术素材_模组套件/战役拓扑图_A4_300dpi.png + .svg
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

# 正文可考地点 → 13 章名词表里的说明
SOURCED = {
    "新诺特": "新诺特拉维简称 · 安玛殖民时代核心据点",
    "新南湾": "帝国西部战线推至海边后的控制区南端",
    "埃加尔": "僵持战线据点",
    "阿西涅高地": "八小时攻坚旧案发生地",
    "休列斯森林": "阿拉米厄大胜之地",
    "果戈里山": "德福瑞斯将军名言中的山",
    "残阳之门": "铁穹带来的大型传送门 · 可调频",
}

# 正文名 → 旧稿 NODES 里的节点名（同名不同写，要映射）
LEGACY_ALIAS = {
    "新诺特": "新诺特拉维",
    "残阳之门": "伊萨传送门",
}

# 推定节点沿用 `_tools/gen_campaign_map.py` 的 NODES/ROUTES（26 点 27 路），
# **仅作位置参考，节点名一律标「待定」**。


def load_legacy():
    """取旧稿的推定节点与路线（仅作位置参考）。"""
    import gen_campaign_map as gm
    return gm.NODES, gm.ROUTES


def build(outline: bool = False):
    page = mk.Page(outline=outline)
    nodes, routes = load_legacy()
    by_id = {n["id"]: n for n in nodes}

    # ── 位置布局 ──────────────────────────────────────────────────
    def legacy_name(nid):
        for n in nodes:
            if n["id"] == nid:
                return n["name"]
        return None

    # 正文可考地点：手工定位置（据 13 章描述的相对关系）
    #   西部战线（埃加尔/阿西涅高地/果戈里山/休列斯森林）→ 新南湾（新南湾是西线南端）
    #   新诺特是殖民时代核心据点（东部/腹地）｜残阳之门是门户（东南角）
    SRC_POS = {
        "新诺特": (0.30, 0.50),
        "埃加尔": (0.08, 0.22),
        "阿西涅高地": (0.20, 0.10),
        "果戈里山": (0.08, 0.40),
        "休列斯森林": (0.34, 0.16),
        "新南湾": (0.08, 0.66),
        "残阳之门": (0.60, 0.80),
    }

    # ── 画布几何 ──────────────────────────────────────────────────
    y = mk.page_header(
        page,
        "战役拓扑图",
        "《夺宝猫奇兵》· 诺森苔原战区 ｜ 实线=正文可考地点　虚线=推定节点（待定）",
        accent=STEEL,
        tag="GM 专用",
    )

    map_h = BOT - 6.0 - y - 37.0        # 下方留图例（4 行 + 余量）
    map_x, map_y = L, y
    map_w = CONTENT_W

    pos_all = {}
    src_nodes = {}          # 正文名 → 旧稿节点（用于画状态色）
    legacy_only = []
    # 正文可考地点 → 旧稿节点名的映射（LEGACY_ALIAS 优先，其次同名）
    rev_alias = {v: k for k, v in LEGACY_ALIAS.items()}
    for n in nodes:
        lname = n["name"]
        base = lname.replace("“", "").replace("”", "")
        text_name = rev_alias.get(base)
        if text_name is None and base in SRC_POS:
            text_name = base
        if text_name:
            px, py = SRC_POS[text_name]
            pos_all[lname] = (map_x + 12 + px * (map_w - 24),
                              map_y + 10 + py * (map_h - 20))
            src_nodes[lname] = (text_name, n)
        else:
            legacy_only.append(n)

    # 正文可考但旧稿里**没有对应节点**的地点（埃加尔/阿西涅高地/果戈里山/休列斯森林）
    # ——它们在 13 章名词表里有，但旧稿的 26 个推定节点里没有。
    extra_src = []
    for tname, (px, py) in SRC_POS.items():
        if any(tn == tname for tn, _ in src_nodes.values()):
            continue
        lname = f"__src__{tname}"
        pos_all[lname] = (map_x + 12 + px * (map_w - 24),
                          map_y + 10 + py * (map_h - 20))
        src_nodes[lname] = (tname, {"status": "contested"})
        extra_src.append(lname)

    # 推定节点：**重新网格排布**，不沿用旧稿坐标——
    # 旧稿的南线 13 个节点挤在同一高度，标签大面积重叠（已知缺陷）。
    gcols = 5
    for i, n in enumerate(legacy_only):
        c, r = i % gcols, i // gcols
        px = 0.62 + c * 0.086
        py = 0.10 + r * 0.135
        pos_all[n["name"]] = (map_x + 12 + px * (map_w - 24),
                              map_y + 10 + py * (map_h - 20))

    page.open_panel("拓扑图", map_x, map_y, map_x + map_w, map_y + map_h)
    page.rect(map_x, map_y, map_x + map_w, map_y + map_h, fill=PANEL_BG,
              stroke=INK, w=0.4)

    # 网格（背景，只作定位参考）
    for i in range(1, 8):
        gx = map_x + map_w * i / 8
        page.line(gx, map_y + 2, gx, map_y + map_h - 2, color=(228, 224, 216), w=0.2)
    for i in range(1, 6):
        gy = map_y + map_h * i / 6
        page.line(map_x + 2, gy, map_x + map_w - 2, gy, color=(228, 224, 216), w=0.2)

    # ── 路线 ──────────────────────────────────────────────────────
    # **只画正文可考地点之间的路线**——推定节点已重新排布（不沿用旧坐标），
    # 旧稿路线按旧坐标连，按新位置连会变成乱线，没有意义。
    # 推定路线待作者定名定图后再补。
    src_by_id = {n.get("id"): lname for lname, (tn, n) in src_nodes.items()
                 if n.get("id")}
    for a, b, kind, sp in routes:
        na, nb = src_by_id.get(a), src_by_id.get(b)
        if not na or not nb:
            continue
        x1, y1 = pos_all[na]
        x2, y2 = pos_all[nb]
        page.line(x1, y1, x2, y2, color=BLUE, w=0.5)

    # ── 节点 ──────────────────────────────────────────────────────
    def draw_node(lname, status, sourced):
        x, yy = pos_all[lname]
        col = {"controlled": GREEN, "unstable": OCHRE, "contested": CRIMSON,
               "enemy": PURPLE}.get(status, STEEL)
        if sourced:
            # 实心 + 双环（形状 + 明度双通道）
            page.ellipse(x, yy, 3.4, 3.4, fill=col, stroke=INK, w=0.3)
            page.ellipse(x, yy, 5.4, 5.4, fill=None, stroke=col, w=0.35)
        else:
            # 空心方块 = 推定待定
            page.rect(x - 2.6, yy - 2.6, x + 2.6, yy + 2.6, fill=None,
                      stroke=col, w=0.45)

    for n in nodes:
        lname = n["name"]
        if lname in pos_all:
            draw_node(lname, n.get("status", ""), lname in src_nodes)
    for lname in extra_src:
        draw_node(lname, src_nodes[lname][1].get("status", ""), True)

    # 标签（可考地点用真名 + 说明；推定节点标「待定NN」）
    def draw_label(lname, sourced, text_name, idx=None):
        x, yy = pos_all[lname]
        if sourced:
            page.text(x + 7.4, yy - 1.6, text_name, 3.8, bold=True, color=INK)
            sub = SOURCED.get(text_name, "")
            if sub:
                for li, ln in enumerate(page.wrap(sub, 36.0, 3.6)):
                    page.text(x + 7.4, yy + 2.8 + li * 3.6, ln, 3.6, color=SUB)
        else:
            # 推定：只标「待定NN」——旧名太长（26 个节点挤一起必压字），
            # 旧名清单在交付报告里列，不印在图上。
            # 标签放在方块**正上方居中**：放右侧会与下一列的方块撞上。
            page.text(x, yy - 5.6, f"待定{idx:02d}", 3.6, bold=True,
                      color=CRIMSON, anchor="middle")

    for n in nodes:
        lname = n["name"]
        if lname not in pos_all:
            continue
        if lname in src_nodes:
            draw_label(lname, True, src_nodes[lname][0])
        else:
            idx = [x["name"] for x in nodes].index(lname) + 1
            draw_label(lname, False, "", idx)
    for lname in extra_src:
        draw_label(lname, True, src_nodes[lname][0])

    page.close_panel()
    y = map_y + map_h + 2.6

    # ── 图例 ──────────────────────────────────────────────────────
    lg = mk.Flow(page, L, y, CONTENT_W, pad=1.6)
    lg.head("图例", size=3.8)
    lg.para("**实线 + 实心圆** = 正文可考地点（名称与说明出自 13 章专有名词列表）",
            size=3.6, color=INK, gap=0.6, rich=True)
    lg.para("**空心方块** = 推定节点占位（名称待作者定；旧名清单见交付报告）",
            size=3.6, color=INK, gap=0.6, rich=True)
    lg.para("**连线** = 正文可考地点之间的行军路线（推定节点定名后再连）",
            size=3.6, color=INK, gap=0.6, rich=True)
    lg.para("节点底色 = 状态：■ 帝国稳控　■ 动荡/渗透　■ 交战前线　■ 敌占/陷落",
            size=3.6, color=INK, gap=0.6)
    lg.render("图例")

    mk.page_footer(page, "《夺宝猫奇兵》模组套件 · 战役拓扑图",
                   "地点以 13 章正文为准 ｜ 推定节点待作者定名")

    ck = mk.Check(page, min_body_size=3.53)
    ck.run(raise_on_fail=False)
    print(ck.report())
    if ck.failures:
        raise mk.LayoutError(ck.failures)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    page.save(OUT_DIR / "战役拓扑图_A4_300dpi.png",
              OUT_DIR / "战役拓扑图_A4.svg",
              OUT_DIR / "战役拓扑图_A4_audit.json")
    print(f"战役拓扑图 A4 完成：{OUT_DIR / '战役拓扑图_A4_300dpi.png'}")
    print(f"  正文可考 {len(SRC_POS)} 点 ｜ 推定 {len(nodes) - len(SRC_POS)} 点待定")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--outline", action="store_true", help="文字转曲（需 fontTools）")
    args = ap.parse_args()
    build(outline=args.outline)
