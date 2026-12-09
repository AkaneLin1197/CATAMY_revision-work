#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""【模组套件 10/14】GM 战术速查 A4 单页。

内容来源：**直接解析 `text/02_核心规则与子属性.md`**：
  掩体速查表（§六）｜ 环境效果表（§六）｜ 士气档表（§五 士气）
  状态表（§五 状态）｜ 检定难度表（§一）

沿用 `Check` 七条硬约束，不达标不出图。

用法：python _tools/gen_modkit_tactical.py
产物：_交换/out/美术素材_模组套件/GM战术速查_A4_300dpi.png + .svg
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
SRC = ROOT / "text" / "02_核心规则与子属性.md"


def sec(start: str, end: str = "") -> str:
    t = SRC.read_text(encoding="utf-8")
    body = t.split(start, 1)[-1]
    return body.split(end, 1)[0] if end else body


def table_rows(text: str, min_cols: int = 2) -> list[list[str]]:
    rows = []
    for line in text.splitlines():
        line = line.strip()
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) < min_cols:
            continue
        if not cells[0] or set(cells[0]) <= {"-", " ", ":"}:
            continue
        rows.append(cells)
    return rows


def parse_cover() -> list[list[str]]:
    """掩体速查表（§六 地形与掩体）。"""
    rows = table_rows(sec("| 掩体类型 | 对远程攻击的效果", "多种地形效果重叠时"))
    return [[mk.clean_md(c) for c in r[:3]] for r in rows]


def parse_env() -> tuple[list[list[str]], list[list[str]]]:
    """环境效果：两张表——天气（§六）与战场遮蔽（§六）。

    ⚠️ 正文里是**两张表**，不是一张：天气表是「天气｜档位｜加值」，
    战场遮蔽表是「来源｜档位｜加值」。混在一起解析会串行。
    """
    body = sec("### 环境效果", "### ")
    weather = []
    cover = []
    in_cover = False
    for line in body.splitlines():
        s = line.strip()
        if s.startswith("战场遮蔽按同一套档位"):
            in_cover = True
            continue
        if not s.startswith("|"):
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if len(cells) < 3:
            continue
        if set(cells[0]) <= {"-", " ", ":"}:
            continue
        # 表头行要滤掉（第一列是「天气」「来源」「环境」「档位」这类）
        if cells[0] in ("天气", "来源", "环境", "档位", "环境（档位）"):
            continue
        row = [mk.clean_md(c) for c in cells[:3]]
        (cover if in_cover else weather).append(row)
    return weather, cover


def parse_morale() -> list[list[str]]:
    """士气档表。"""
    rows = table_rows(sec("| 档 | 名称 | 全队所有检定 |", "士气只影响"))
    return [[mk.clean_md(c) for c in r[:3]] for r in rows]


def parse_status() -> list[list[str]]:
    """状态表（§五 状态）。"""
    body = sec("## 五、状态", "### 士气")
    rows = table_rows(body, 2)
    out = []
    for r in rows:
        name = r[0]
        if name in ("状态", "效果") or set(name) <= {"-", " "}:
            continue
        out.append([mk.clean_md(c) for c in r])
    return out


def parse_difficulty() -> list[list[str]]:
    """检定难度表（§一 目标值难度）。5 列：难度/目标值/三档成功率。

    ⚠️ 起始标记必须落在**表头整行之前**——用 "| 难度 | 目标值" 会从表头
    中间切开，把表头截成两半（"难度|目标值" + "加值…|加值…|加值…"）。
    """
    body = sec("| 难度 | 目标值 |", "### ")
    rows = table_rows(body, 3)
    out = []
    for r in rows:
        if r[0] in ("难度",) or set(r[0]) <= {"-", " "}:
            continue
        if len(r) < 5:
            continue
        out.append([mk.clean_md(c) for c in r[:5]])
    return out


def build(outline: bool = False, page_no: int = 1):
    page = mk.Page(outline=outline)
    covers = parse_cover()
    weathers, env_cover = parse_env()
    morales = parse_morale()
    statuses = parse_status()
    diffs = parse_difficulty()

    y = mk.page_header(
        page,
        "GM 战术速查" + (" 2/2" if page_no == 2 else " 1/2"),
        "《夺宝猫奇兵》· 第二章 核心规则 ｜ 掩体 · 环境 · 士气 · 状态 · 难度",
        accent=CRIMSON,
        tag="GM 专用",
    )

    body_top = y
    body_top = y
    gap = 2.4

    # ── 两页分册 ──────────────────────────────────────────────────
    # 内容太多（掩体/环境/士气/难度 + 状态 22 条），一页塞不下就分两页：
    #   P1 = 掩体 / 天气 / 战场遮蔽 / 士气 / 难度（GM 查得最多的）
    #   P2 = 状态一览 22 条（按名 + 效果，两列）
    if page_no == 2:
        st_h = BOT - 5.6 - body_top
        page.open_panel("状态", L, body_top, R, body_top + st_h)
        page.rect(L, body_top, R, body_top + st_h, fill=PANEL_BG, stroke=INK, w=0.35, role="panel_bg")
        page.rect(L, body_top, R, body_top + 6.6, fill=SOFT_FILL)
        page.text(L + 2.0, body_top + 3.4,
                  f"状态一览（02 章五 · {len(statuses)} 条）", 3.8, bold=True,
                  color=CRIMSON)
        page.line(L + 2.0, body_top + 6.6, R - 2.0, body_top + 6.6, color=INK, w=0.3)
        half = (len(statuses) + 1) // 2
        col_w = (CONTENT_W - 4.0 - 3.0) / 2
        for ci in range(2):
            chunk = statuses[ci * half:(ci + 1) * half]
            sx = L + 2.0 + ci * (col_w + 3.0)
            syy = body_top + 9.0
            for r in chunk:
                nm = r[0]
                eff = r[1] if len(r) >= 2 else ""
                page.text(sx, syy, nm, 3.8, bold=True, color=INK)
                syy += 4.4
                for ln in page.wrap(eff, col_w, 3.6):
                    page.text(sx, syy, ln, 3.6, color=SUB)
                    syy += 3.6 * mk.LINE_FACTOR
                syy += 1.2
        page.close_panel()
        mk.page_footer(page, "《夺宝猫奇兵》模组套件 · GM 战术速查 2/2",
                       "状态以 02 章正文为准")
        ck = mk.Check(page, min_body_size=3.53)
        ck.run(raise_on_fail=False)
        print(f"第 2 页：{ck.report()}")
        if ck.failures:
            raise mk.LayoutError(ck.failures)
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        page.save(OUT_DIR / "GM战术速查_A4_P2_300dpi.png",
                  OUT_DIR / "GM战术速查_A4_P2.svg",
                  OUT_DIR / "GM战术速查_A4_P2_audit.json")
        print(f"GM 战术速查 P2 完成：{OUT_DIR / 'GM战术速查_A4_P2_300dpi.png'}")
        return

    # ── P1：四块速查（2×2 布局，填满整页）──────────────────────────
    # 一版四栏并排时，内容少的两栏底部留大片空白；改 2×2 两层排，
    # 每块宽度翻倍、行数减半，整页填满。
    gap = 2.4
    tw = (CONTENT_W - gap) / 2
    # 两排不等高：上排给内容多的「环境效果」，下排给内容少的（士气/难度）
    row1_h = 140.0
    row2_h = BOT - 5.6 - body_top - gap - row1_h

    def block_h(title, lines_):
        """量一块的内容高（标题占高 + 内容行数）。"""
        tls = page.wrap(title, tw - 4.0, 3.6, bold=True)
        h = 2.6 + len(tls) * 3.6 * mk.LINE_FACTOR + 1.4 + 3.0
        for head, body_txt in lines_:
            h += len(page.wrap(head, tw - 4.0, 3.6)) * 3.6 * mk.LINE_FACTOR + 0.8
            h += len(page.wrap(body_txt, tw - 4.0, 3.6)) * 3.6 * mk.LINE_FACTOR + 1.6
        return h

    def block(tx, ty, th, title, lines_, color):
        # 标题可能折行——标题占高必须按**实际行数**算，
        # 否则第二行标题会压到块内第一行内容上。
        tls = page.wrap(title, tw - 4.0, 3.6, bold=True)
        title_h = 2.6 + len(tls) * 3.6 * mk.LINE_FACTOR + 1.4
        page.open_panel(title, tx, ty, tx + tw, ty + th)
        # 背景整块先铺（无边框），边框在内容画完后按**实际内容高**补——
        # 边框拉满会在页面上留出大块空框（成品尺判「面板空白超标」）。
        page.rect(tx, ty, tx + tw, ty + th, fill=PANEL_BG, stroke=None, role="panel_bg")
        page.rect(tx, ty, tx + tw, ty + title_h, fill=SOFT_FILL)
        for li, tl in enumerate(tls):
            page.text(tx + 2.0, ty + 2.6 + li * 3.6 * mk.LINE_FACTOR, tl,
                      3.6, bold=True, color=color)
        page.line(tx + 2.0, ty + title_h, tx + tw - 2.0, ty + title_h,
                  color=INK, w=0.3)
        cy = ty + title_h + 3.0
        for head, body_txt in lines_:
            for hl in page.wrap(head, tw - 4.0, 3.6):
                page.text(tx + 2.0, cy, hl, 3.6, bold=True, color=INK)
                cy += 3.6 * mk.LINE_FACTOR
            cy += 0.8
            for ln in page.wrap(body_txt, tw - 4.0, 3.6):
                page.text(tx + 2.0, cy, ln, 3.6, color=SUB)
                cy += 3.6 * mk.LINE_FACTOR
            cy += 1.6
        # 边框按内容末行收
        bh = min(th, cy - ty)
        page.line(tx, ty + bh, tx + tw, ty + bh, color=INK, w=0.35)
        page.line(tx, ty, tx, ty + bh, color=INK, w=0.35)
        page.line(tx + tw, ty, tx + tw, ty + bh, color=INK, w=0.35)
        page.close_panel()

    cover_lines = [(r[0], (f"{r[1]}　{r[2]}" if len(r) > 2 else r[1]))
                   for r in covers]
    env_lines = [(f"{r[0]}（{r[1]}）", r[2]) for r in weathers]
    env_lines += [(f"遮蔽·{r[0]}（{r[1]}）", r[2]) for r in env_cover]
    mor_lines = [(f"{r[0]} {r[1]}", f"全队检定 {r[2]}") for r in morales]
    diff_lines = [(r[0], f"目标值 {r[1]}") for r in diffs]
    if diffs:
        diff_lines.append((
            "成功率（+0/+20/+40）",
            "　".join(f"{r[0]} {r[2]}/{r[3]}/{r[4]}" for r in diffs)))

    # 每块栏高按**自身内容**算——四块不等高，避免内容少的块底部留白
    def blk_h(t, ls):
        return block_h(t, ls)

    h_cover = blk_h("掩体速查（02 章六）", cover_lines)
    h_env = blk_h("环境效果（只取最不利一档）", env_lines)
    h_mor = blk_h("士气档（02 章五）", mor_lines)
    h_diff = blk_h("检定难度（02 章一）", diff_lines)
    r1 = max(h_cover, h_env)
    r2 = max(h_mor, h_diff)
    block(L, body_top, r1, "掩体速查（02 章六）", cover_lines, BLUE)
    block(L + tw + gap, body_top, r1,
          "环境效果（只取最不利一档）", env_lines, OCHRE)
    block(L, body_top + r1 + gap, r2, "士气档（02 章五）", mor_lines, CRIMSON)
    block(L + tw + gap, body_top + r1 + gap, r2,
          "检定难度（02 章一）", diff_lines, PURPLE)

    mk.page_footer(page, "《夺宝猫奇兵》模组套件 · GM 战术速查",
                   "口径以 02 章正文为准 ｜ 环境加值与掩体加值叠加")

    ck = mk.Check(page, min_body_size=3.53)
    ck.run(raise_on_fail=False)
    print(ck.report())
    if ck.failures:
        raise mk.LayoutError(ck.failures)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    page.save(OUT_DIR / "GM战术速查_A4_300dpi.png",
              OUT_DIR / "GM战术速查_A4.svg",
              OUT_DIR / "GM战术速查_A4_audit.json")
    print(f"GM 战术速查 A4 完成：{OUT_DIR / 'GM战术速查_A4_300dpi.png'}")
    print(f"  掩体 {len(covers)} ｜ 天气 {len(weathers)} ｜ 遮蔽 {len(env_cover)} ｜ "
          f"士气 {len(morales)} ｜ 状态 {len(statuses)} ｜ 难度 {len(diffs)}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--outline", action="store_true", help="文字转曲（需 fontTools）")
    ap.add_argument("--page", type=int, default=0, help="第几页（1/2）；不填 = 全部")
    args = ap.parse_args()
    if args.page:
        build(outline=args.outline, page_no=args.page)
    else:
        build(outline=args.outline, page_no=1)
        build(outline=args.outline, page_no=2)
