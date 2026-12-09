#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""【模组套件 11/14】玩家战术速查 A4 单页。

内容来源：**直接解析正文**：
  `text/01_导言与游戏准备.md` —— 一次行动流程（§我的角色可以做什么）
  `text/02_核心规则与子属性.md` —— 检定难度 / 近战 / 远程 / 借机攻击 /
      回合与轮次 / 掩体 / 环境 / 移动消耗 / 疲劳 / 濒死

与 GM 战术速查的分工：
  GM 版 = 表格（掩体/环境/士气/状态/难度）　　本页 = **玩家操作流程**
  —— 面向玩家，答「我现在该做什么、怎么判」。

沿用 `Check` 七条硬约束，不达标不出图。

用法：python _tools/gen_modkit_player.py
产物：_交换/out/美术素材_模组套件/玩家战术速查_A4_300dpi.png + .svg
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
T01 = ROOT / "text" / "01_导言与游戏准备.md"
T02 = ROOT / "text" / "02_核心规则与子属性.md"


def sec(path: Path, start: str, end: str = "") -> str:
    t = path.read_text(encoding="utf-8")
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


def parse_difficulty() -> list[list[str]]:
    body = sec(T02, "| 难度 | 目标值 |", "### ")
    out = []
    for r in table_rows(body, 3):
        if r[0] == "难度" or len(r) < 5:
            continue
        out.append([mk.clean_md(c) for c in r[:5]])
    return out


def parse_cover() -> list[list[str]]:
    rows = table_rows(sec(T02, "| 掩体类型 | 对远程攻击的效果", "多种地形效果重叠时"), 3)
    return [[mk.clean_md(c) for c in r[:3]] for r in rows]


def parse_move_cost() -> list[list[str]]:
    """移动消耗（02 章 地形表，行 425 起）。"""
    body = sec(T02, "| 地形 | 移动消耗/格 | 战术效果 |", "多种地形效果重叠时")
    rows = table_rows(body, 3)
    out = []
    for r in rows:
        if r[0] in ("地形",) or set(r[0]) <= {"-", " "}:
            continue
        out.append([mk.clean_md(c) for c in r[:3]])
    return out


def parse_fatigue() -> list[list[str]]:
    """疲劳（02 章 五、状态）。"""
    body = sec(T02, "### 疲劳", "### 濒死")
    rows = table_rows(body, 3)
    out = []
    for r in rows:
        if r[0] in ("层", "等级", "疲劳") or set(r[0]) <= {"-", " "}:
            continue
        out.append([mk.clean_md(c) for c in r[:3]])
    return out


def parse_action_flow() -> list[str]:
    """一次行动流程（01 章）。"""
    body = sec(T01, "### 一次行动流程如下", "###")
    steps = []
    for line in body.splitlines():
        s = line.strip()
        m = re.match(r"^(\d)\.\s*\*\*(.+?)\*\*：(.+)$", s)
        if m:
            steps.append(f"{m.group(2)}：{m.group(3)}")
    return steps


def parse_check_types() -> list[tuple[str, str]]:
    """三类检定（01 章）。

    ⚠️ 三个检定是**连续的列表项**（- **属性检定**：… / - **子属性检定**：… /
    - **攻击检定**：…）。直接从 "- **属性检定**" 切开会把第一条切掉，
    所以起点要提到它**前面**一行（"游戏使用一套统一的检定机制"那句）。
    """
    body = sec(T01, "游戏使用一套统一的检定机制", "### 一次行动流程如下")
    out = []
    for line in body.splitlines():
        s = line.strip()
        m = re.match(r"^- \*\*(.+?)\*\*：(.+)$", s)
        if m:
            out.append((m.group(1), m.group(2)))
    return out


def build(outline: bool = False, page_no: int = 1):
    page = mk.Page(outline=outline)
    diffs = parse_difficulty()
    covers = parse_cover()
    moves = parse_move_cost()
    fatigues = parse_fatigue()
    flow = parse_action_flow()
    checks = parse_check_types()

    y = mk.page_header(
        page,
        "玩家战术速查" + (" 2/2" if page_no == 2 else " 1/2"),
        "《夺宝猫奇兵》· 你的回合怎么打 ｜ 行动流程 · 检定 · 攻击 · 回合 · 掩体 · 移动 · 疲劳",
        accent=BLUE,
        tag="玩家用",
    )

    body_top = y
    gap = 2.4

    # ── 两页分册 ──────────────────────────────────────────────────
    # 内容太多（流程 + 检定 + 难度 + 掩体 + 移动 21 行 + 回合 + 疲劳），
    # 一页塞不下就分两页：
    #   P1 = 行动流程 / 三类检定 / 目标值难度 / 掩体（最常查）
    #   P2 = 移动消耗 21 行 / 回合顺序 / 疲劳 / 濒死
    if page_no == 2:
        # 移动消耗 21 行放不下（两列也不够）——速查表取**常用 10 种地形**，
        # 完整地形表指 02 章（页脚注明）。这是速查表的本分，不是偷工。
        MOVES_SHOWN = 10
        moves_shown = moves[:MOVES_SHOWN]
        mv_h = 118.0
        page.open_panel("移动消耗", L, body_top, R, body_top + mv_h)
        page.rect(L, body_top, R, body_top + mv_h, fill=PANEL_BG, stroke=INK, w=0.35, role="panel_bg")
        page.rect(L, body_top, R, body_top + 7.2, fill=SOFT_FILL)
        page.text(L + 2.0, body_top + 3.8,
                  f"移动消耗 · 常用 {MOVES_SHOWN} 种（02 章地形表，共 {len(moves)} 种）",
                  3.8, bold=True, color=BLUE)
        page.line(L + 2.0, body_top + 7.2, R - 2.0, body_top + 7.2, color=INK, w=0.3)
        # 两列排
        half = (len(moves_shown) + 1) // 2
        cw = (CONTENT_W - 6.0) / 2
        for ci in range(2):
            cx = L + 2.0 + ci * (cw + 2.0)
            cy = body_top + 10.4
            for r in moves_shown[ci * half:(ci + 1) * half]:
                # 名称与消耗**同一流动行**（名称 → 消耗 → 换行）。
                head_txt = f"{r[0]}　消耗 {r[1]}"
                head_lines = page.wrap(head_txt, cw - 1.0, 3.6)
                for li, hl in enumerate(head_lines):
                    if "　消耗 " in hl:
                        nm_part, _, cost_part = hl.partition("　消耗 ")
                        page.text(cx, cy + li * 3.6 * mk.LINE_FACTOR, nm_part,
                                  3.6, bold=True, color=INK)
                        page.text(cx + page.text_w(nm_part, 3.6, True) + 1.0,
                                  cy + li * 3.6 * mk.LINE_FACTOR, "消耗 " + cost_part,
                                  3.6, color=CRIMSON)
                    else:
                        page.text(cx, cy + li * 3.6 * mk.LINE_FACTOR, hl, 3.6,
                                  bold=True, color=INK)
                cy += len(head_lines) * 3.6 * mk.LINE_FACTOR + 0.4
                for ln in page.wrap(r[2], cw - 1.0, 3.6):
                    page.text(cx, cy, ln, 3.6, color=SUB)
                    cy += 3.6 * mk.LINE_FACTOR
                cy += 0.8
        page.close_panel()

        # 下带：回合顺序 + 疲劳 + 濒死
        st_y = body_top + mv_h + 2.4
        st_h = BOT - 5.6 - st_y
        page.open_panel("回合与状态", L, st_y, R, st_y + st_h)
        page.rect(L, st_y, R, st_y + st_h, fill=PANEL_BG, stroke=INK, w=0.35, role="panel_bg")
        page.rect(L, st_y, R, st_y + 7.2, fill=SOFT_FILL)
        page.text(L + 2.0, st_y + 3.8, "回合顺序 · 疲劳 · 濒死（02 章）", 3.8,
                  bold=True, color=CRIMSON)
        page.line(L + 2.0, st_y + 7.2, R - 2.0, st_y + 7.2, color=INK, w=0.3)
        cw2 = (CONTENT_W - 6.0 - 2.0) / 2
        cols = [
            ("先攻与回合", [
                ("先攻", "先攻检定决定谁先动"),
                ("一轮", "每个单位各行动一次"),
                ("借机攻击", "离开威胁区时对方可追击"),
                ("近战", "近战对抗 + 触及"),
                ("远程", "射击 + 目标闪避"),
            ]),
            ("疲劳 · 濒死", [
                (r[1] if len(r) > 1 else r[0],
                 r[2] if len(r) > 2 else "") for r in fatigues
            ] + [
                ("濒死", "生命归零进入濒死（非立即死亡）；3 回合内可挣脱"),
            ]),
        ]
        for ci, (title, items) in enumerate(cols):
            cx = L + 2.0 + ci * (cw2 + 2.0)
            cy = st_y + 10.4
            page.text(cx, cy, title, 3.8, bold=True, color=BLUE)
            cy += 5.0
            for k, v in items:
                page.text(cx, cy, k, 3.6, bold=True, color=INK)
                cy += 4.2
                for ln in page.wrap(v, cw2 - 1.0, 3.6):
                    page.text(cx, cy, ln, 3.6, color=SUB)
                    cy += 3.6 * mk.LINE_FACTOR
                cy += 0.8
        page.close_panel()

        mk.page_footer(page, "《夺宝猫奇兵》模组套件 · 玩家战术速查 2/2",
                       "口径以 01 / 02 章正文为准")
        ck = mk.Check(page, min_body_size=3.53)
        ck.run(raise_on_fail=False)
        print(f"第 2 页：{ck.report()}")
        if ck.failures:
            raise mk.LayoutError(ck.failures)
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        page.save(OUT_DIR / "玩家战术速查_A4_P2_300dpi.png",
                  OUT_DIR / "玩家战术速查_A4_P2.svg",
                  OUT_DIR / "玩家战术速查_A4_P2_audit.json")
        print(f"玩家战术速查 P2 完成：{OUT_DIR / '玩家战术速查_A4_P2_300dpi.png'}")
        return

    # ── P1：行动流程 + 三类检定 + 难度 + 掩体 ─────────────────────
    n = 4
    tw = (CONTENT_W - gap * (n - 1)) / n
    flow_h = 42.0
    for i, step in enumerate(flow[:4]):
        tx = L + i * (tw + gap)
        head, _, rest = step.partition("：")
        page.open_panel(f"步 {i + 1}", tx, body_top, tx + tw, body_top + flow_h, kind="grid")
        page.rect(tx, body_top, tx + tw, body_top + flow_h, fill=PANEL_BG,
                  stroke=INK, w=0.35)
        page.rect(tx, body_top, tx + tw, body_top + 8.0, fill=SOFT_FILL)
        page.text(tx + 2.0, body_top + 4.2, f"{i + 1}　{head}", 4.0, bold=True,
                  color=BLUE)
        page.line(tx + 2.0, body_top + 8.0, tx + tw - 2.0, body_top + 8.0,
                  color=INK, w=0.3)
        for li, ln in enumerate(page.wrap(rest, tw - 4.0, 3.6)):
            page.text(tx + 2.0, body_top + 12.4 + li * 3.6 * mk.LINE_FACTOR, ln,
                      3.6, color=INK)
        page.close_panel()
    y = body_top + flow_h + 2.4

    # 左栏：三类检定 + 掷骰 + 难度表
    lw = (CONTENT_W - gap) * 0.46
    rw = CONTENT_W - lw - gap
    rx = L + lw + gap

    f = mk.Flow(page, L, y, lw, pad=1.8)
    f.head("三类检定（01 章）", size=3.8)
    for k, v in checks:
        f.para(f"**{k}**", size=3.6, color=INK, gap=0.3, rich=True)
        f.para(v, size=3.6, color=SUB, gap=0.9, indent=1.0)
    f.para("**掷骰**：d%（两个十面骰）得 1–100，加上相应加值，≥ 目标值即成功。",
           size=3.6, color=CRIMSON, gap=0.6, rich=True)
    f.para("**特例优先**：营部技能、思维、实验性武器等与通用规则冲突时，"
           "以特例为准（01 章）。", size=3.6, color=CRIMSON, gap=0.6, rich=True)
    fy = f.render("三类检定")

    d = mk.Flow(page, L, fy + 2.0, lw, pad=1.8)
    d.head("目标值难度（02 章一）", size=3.8)
    for r in diffs:
        d.para(f"**{r[0]}** 目标值 {r[1]}　（+0/+20/+40 加值 → "
               f"{r[2]}/{r[3]}/{r[4]}）", size=3.6, color=INK, gap=0.7, rich=True)
    d.render("难度")

    # 右栏：掩体 + 提示
    g = mk.Flow(page, rx, y, rw, pad=1.8)
    g.head("掩体速查（02 章六）", size=3.8)
    for r in covers:
        g.para(f"**{r[0]}**　{r[1]}", size=3.6, color=INK, gap=0.4, rich=True)
        if len(r) > 2 and r[2]:
            g.para(r[2], size=3.6, color=SUB, gap=0.9, indent=1.0)
    gy = g.render("掩体")

    h = mk.Flow(page, rx, gy + 2.0, rw, pad=1.8)
    h.head("玩家提示", size=3.8)
    h.para("**掩体只加目标值**，不影响你能不能看见；「无视掩体」只取消加值，"
           "不改三型掩体「掷出 96–100 才命中」的限制。",
           size=3.6, color=INK, gap=0.9, rich=True)
    h.para("**环境加值与掩体加值叠加**，但环境本身只取最不利一档。",
           size=3.6, color=INK, gap=0.9, rich=True)
    h.para("**移动消耗**按地形逐格累加；地形效果重叠时，消耗取最高、"
           "战术效果取最不利者。", size=3.6, color=INK, gap=0.9, rich=True)
    h.render("提示")

    mk.page_footer(page, "《夺宝猫奇兵》模组套件 · 玩家战术速查",
                   "口径以 01 / 02 章正文为准 ｜ 有疑问问你的 GM")

    ck = mk.Check(page, min_body_size=3.53)
    ck.run(raise_on_fail=False)
    print(ck.report())
    if ck.failures:
        raise mk.LayoutError(ck.failures)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    page.save(OUT_DIR / "玩家战术速查_A4_300dpi.png",
              OUT_DIR / "玩家战术速查_A4.svg",
              OUT_DIR / "玩家战术速查_A4_audit.json")
    print(f"玩家战术速查 A4 完成：{OUT_DIR / '玩家战术速查_A4_300dpi.png'}")
    print(f"  流程 {len(flow)} 步 ｜ 检定 {len(checks)} 类 ｜ 难度 {len(diffs)} ｜ "
          f"掩体 {len(covers)} ｜ 移动 {len(moves)} ｜ 疲劳 {len(fatigues)}")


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
