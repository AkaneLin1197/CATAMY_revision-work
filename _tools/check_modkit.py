#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""模组套件 A4 成品复核脚本（lead 12-10 要求：Check 能对成品图跑七条）。

**为什么要有这个**：母版里的 `Check` 只管排版过程（生成时在内存里判）。
交付后要能**只凭成品文件**复核——印厂拿到的是 PNG/SVG，
不能要求他们跑生成脚本。这里从成品 SVG 解析几何，独立复算七条硬约束。

七条（与母版 `Check` 同口径）：
  1. 文字压字   —— 文本 bbox 不得相交
  2. 文字越面板 —— 文本 bbox 须落在所属面板内
  3. 面板空白   —— 面板底 − 内容末行 ≤100px（8.47mm）
  4. 字号下限   —— 数据行 ≥3.53mm（≈10pt，缩 50% 后 5pt）
  5. 彩印线宽   —— 描边 ≥0.18mm（0.5pt）
  6. 缩印可读   —— 数据行缩 50% 后 ≥5pt
  7. 彩印不糊   —— 相邻细线间距 ≥线宽×2（且 x 区间重叠）

用法：
    python _tools/check_modkit.py                       # 复核全部三套
    python _tools/check_modkit.py 敌人速查_A4.svg       # 复核单个
"""
import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "_交换" / "out" / "美术素材_模组套件"

# 阈值（与母版 modkit_core 一致）
MIN_STROKE_MM = 0.18
MIN_BODY_SIZE_MM = 3.53
MAX_PANEL_GAP_MM = 100 / 300 * 25.4     # 8.47mm
OVERLAP_TOL_MM = 0.05
DECORATIVE = {"title", "serif", "label"}

# 成品页尺寸（印刷规格：A4 竖版含出血 216×303mm）
PRINT_W_MM, PRINT_H_MM = 216.0, 303.0


def _f(v: str) -> float:
    try:
        return float(v)
    except (TypeError, ValueError):
        return 0.0


def parse_svg(path: Path) -> dict:
    """从成品 SVG 解析出复核所需的几何信息。"""
    svg = path.read_text(encoding="utf-8")

    # 面板（含内容区底边声明——4-up 拼版等高格留白属正常）
    panels = []
    for m in re.finditer(
            r'<g data-panel="([^"]*)" data-x1="([-\d.]+)" data-y1="([-\d.]+)" '
            r'data-x2="([-\d.]+)" data-y2="([-\d.]+)" data-kind="([^"]*)"(.*?)>',
            svg, re.S):
        cb = re.search(r'data-content-bottom="([-\d.]+)"', m.group(7))
        panels.append({
            "name": m.group(1),
            "x1": _f(m.group(2)), "y1": _f(m.group(3)),
            "x2": _f(m.group(4)), "y2": _f(m.group(5)),
            "kind": m.group(6),
            "content_bottom": _f(cb.group(1)) if cb else None,
        })

    # 文本（靠 data-bbox / data-size / data-role / data-panel）
    texts = []
    for m in re.finditer(r'<text\b[^>]*>(.*?)</text>', svg, re.S):
        tag = m.group(0)
        bb = re.search(r'data-bbox="([-\d.,]+)"', tag)
        size = re.search(r'data-size="([-\d.]+)"', tag)
        role = re.search(r'data-role="([^"]*)"', tag)
        panel = re.search(r'data-panel="([^"]*)"', tag)
        content = re.sub(r"<[^>]+>", "", m.group(1)).strip()
        if not bb:
            continue
        xs = [_f(v) for v in bb.group(1).split(",")]
        texts.append({
            "x1": xs[0], "y1": xs[1], "x2": xs[2], "y2": xs[3],
            "size": _f(size.group(1)) if size else 0.0,
            "role": role.group(1) if role else "body",
            "panel": panel.group(1) if panel else "",
            "text": content,
        })

    # 描边线宽（从 stroke-width 统计）
    strokes = []
    for m in re.finditer(r'stroke-width="([-\d.]+)"', svg):
        strokes.append(_f(m.group(1)))

    # 形状（矩形/路径）——用于面板空白判定：取形状下沿
    shapes = []
    for m in re.finditer(
            r'<(rect|ellipse|polygon|polyline|line|path)\b[^>]*?/>', svg, re.S):
        tag = m.group(0)
        sw = re.search(r'stroke-width="([-\d.]+)"', tag)
        fill = re.search(r'fill="([^"]*)"', tag)
        shapes.append({
            "kind": m.group(1),
            "stroke_w": _f(sw.group(1)) if sw else 0.0,
            "fill": fill.group(1) if fill else "none",
            "tag": tag,
        })

    return {"panels": panels, "texts": texts, "strokes": strokes,
            "shapes": shapes, "raw": svg}


def check(svg_path: Path) -> tuple[bool, list[str], dict]:
    """对一份成品 SVG 跑七条硬约束。"""
    d = parse_svg(svg_path)
    failures: list[str] = []
    stats = {"texts": len(d["texts"]), "panels": len(d["panels"])}

    # 1 文字压字
    hits = 0
    ts = d["texts"]
    for i in range(len(ts)):
        a = ts[i]
        for j in range(i + 1, len(ts)):
            b = ts[j]
            if a["role"] in DECORATIVE or b["role"] in DECORATIVE:
                continue
            if (a["x2"] <= b["x1"] + OVERLAP_TOL_MM or
                    b["x2"] <= a["x1"] + OVERLAP_TOL_MM or
                    a["y2"] <= b["y1"] + OVERLAP_TOL_MM or
                    b["y2"] <= a["y1"] + OVERLAP_TOL_MM):
                continue
            if abs(a["y1"] - b["y1"]) < 0.6 and (
                    abs(a["x2"] - b["x1"]) < 0.4 or abs(b["x2"] - a["x1"]) < 0.4):
                continue
            hits += 1
            if hits <= 6:
                failures.append(
                    f"文字压字：{a['text'][:16]!r} 与 {b['text'][:16]!r} 矩形相交")
    stats["overlap"] = hits

    # 2 文字越面板
    pmap = {p["name"]: p for p in d["panels"]}
    bad = 0
    for t in ts:
        pn = t["panel"]
        if not pn or pn not in pmap:
            continue
        p = pmap[pn]
        if (t["x1"] < p["x1"] - OVERLAP_TOL_MM or t["x2"] > p["x2"] + OVERLAP_TOL_MM
                or t["y1"] < p["y1"] - OVERLAP_TOL_MM
                or t["y2"] > p["y2"] + OVERLAP_TOL_MM):
            bad += 1
            if bad <= 6:
                failures.append(f"文字越面板：{t['text'][:16]!r} 超出面板 {pn!r}")
    stats["out_of_panel"] = bad

    # 3 面板空白
    gaps = 0
    # 面板内的内容末行 = 文本 bbox 与**图形 bbox**的最大下沿
    # （有些面板内容全是图形/表格线，没有文字）
    shape_bottoms: dict = {}
    raw = d["raw"]
    for m in re.finditer(r'data-bbox="([-\d.,]+)"', raw):
        vals = [_f(v) for v in m.group(1).split(",")]
        if len(vals) != 4:
            continue
        # 找出这个 bbox 属于哪个面板：取其前面的最近 data-panel
        head = raw[:m.start()]
        pm = None
        for pm2 in re.finditer(r'data-panel="([^"]*)"', head):
            pm = pm2.group(1)
        if pm:
            key = pm
            shape_bottoms[key] = max(shape_bottoms.get(key, 0.0), vals[3])
    for p in d["panels"]:
        # 等分网格单元（kind="grid"）不参与空白检查——网格为了对齐必须
        # 等高，内容少的格子底部留白是**设计留白**。
        if p.get("kind") == "grid":
            continue
        inner = [t for t in ts if t["panel"] == p["name"]]
        text_bottom = max((t["y2"] for t in inner), default=0.0)
        bottom = max(text_bottom, shape_bottoms.get(p["name"], 0.0))
        if bottom <= 0:
            continue
        # 内容区底边声明优先（4-up 拼版等高格的留白属正常）
        limit = p["content_bottom"] if p["content_bottom"] is not None else p["y2"]
        gap = limit - bottom
        if gap > MAX_PANEL_GAP_MM + 0.01:
            gaps += 1
            if gaps <= 6:
                failures.append(
                    f"面板空白超标：{p['name']!r} 底部空白 {gap:.1f}mm "
                    f"（{round(gap / 25.4 * 300)}px > 100px）")
    stats["panel_gap"] = gaps

    # 4 字号下限 + 6 缩印可读
    small = 0
    unread = 0
    for t in ts:
        if t["role"] in DECORATIVE:
            continue
        if t["size"] < MIN_BODY_SIZE_MM - 0.01:
            small += 1
            if small <= 6:
                failures.append(
                    f"字号过小：{t['text'][:16]!r} {t['size']:.2f}mm "
                    f"< {MIN_BODY_SIZE_MM}mm")
        if t["size"] * 72 / 25.4 * 0.5 < 5.0:
            unread += 1
            if unread <= 6:
                failures.append(
                    f"缩印不可读：{t['text'][:16]!r} 缩 50% 后仅 "
                    f"{t['size'] * 72 / 25.4 * 0.5:.1f}pt < 5pt")
    stats["small_font"] = small
    stats["unreadable"] = unread

    # 5 彩印线宽
    thin = sum(1 for w in d["strokes"] if 0 < w < MIN_STROKE_MM - 0.001)
    if thin:
        failures.append(f"彩印细线过细：{thin} 处描边 < {MIN_STROKE_MM}mm（0.5pt）")
    stats["thin_stroke"] = thin

    # 7 彩印不糊：同 x 区间的横线间距
    # （成品 SVG 里 y 接近且 x 重叠的横线才可能糊在一起）
    hlines = []
    for s in d["shapes"]:
        if s["kind"] != "line":
            continue
        m = re.search(r'x1="([-\d.]+)" y1="([-\d.]+)" x2="([-\d.]+)" y2="([-\d.]+)"',
                      s["tag"])
        if not m:
            continue
        x1, y1, x2, y2 = (_f(m.group(i)) for i in range(1, 5))
        if abs(y2 - y1) < 0.3:
            hlines.append((min(x1, x2), max(x1, x2), y1, s["stroke_w"]))
    blur = 0
    for i in range(len(hlines)):
        for j in range(i + 1, len(hlines)):
            a, b = hlines[i], hlines[j]
            if a[1] <= b[0] + OVERLAP_TOL_MM or b[1] <= a[0] + OVERLAP_TOL_MM:
                continue
            gap = abs(a[2] - b[2])
            w = max(a[3], b[3])
            if gap > 0.05 and gap < w * 2:
                blur += 1
                if blur <= 4:
                    failures.append(f"彩印糊线：两条横线间距 {gap:.2f}mm < 线宽 2 倍")
    stats["blur_risk"] = blur

    # 画布尺寸
    m = re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', d["raw"])
    if m:
        w, h = _f(m.group(1)), _f(m.group(2))
        if abs(w - PRINT_W_MM) > 0.5 or abs(h - PRINT_H_MM) > 0.5:
            failures.append(f"画布尺寸不符：{w}×{h}mm，应为 {PRINT_W_MM}×{PRINT_H_MM}mm")
        stats["canvas"] = f"{w}×{h}mm"

    return (not failures), failures, stats


TARGETS = [
    ("第 1 套 敌人速查", "敌人速查_A4.svg"),
    ("第 2 套 战车档案卡 4-up P1", "战车档案卡_4up_A4.svg"),
    ("第 2 套 战车档案卡 4-up P2", "战车档案卡_4up_A4_P2.svg"),
    ("第 2 套 战车档案卡 4-up P3", "战车档案卡_4up_A4_P3.svg"),
    ("第 2 套 战车档案卡 4-up P4", "战车档案卡_4up_A4_P4.svg"),
    ("第 3 套 营部袖标总览", "营部袖标总览_A4.svg"),
    ("第 4 套 军衔晋升速查", "军衔晋升速查_A4.svg"),
    ("第 5 套 勋表", "勋表_A4.svg"),
    ("第 6 套 载具交战速查", "载具交战速查_A4.svg"),
    ("第 7 套 载具小队状态卡 4-up", "载具小队状态卡_4up_A4.svg"),
    ("第 8 套 战役拓扑图", "战役拓扑图_A4.svg"),
    ("第 9 套 战役行军速查", "战役行军速查_A4.svg"),
    ("第 10 套 GM 战术速查 P1", "GM战术速查_A4.svg"),
    ("第 10 套 GM 战术速查 P2", "GM战术速查_A4_P2.svg"),
    ("第 11 套 玩家战术速查 P1", "玩家战术速查_A4.svg"),
    ("第 11 套 玩家战术速查 P2", "玩家战术速查_A4_P2.svg"),
    ("第 12 套 技能速查", "技能速查_A4.svg"),
    ("第 13 套 遭遇速查", "遭遇速查_A4.svg"),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="*", help="要复核的 SVG（不给则复核三套全部）")
    args = ap.parse_args()

    targets = ([(Path(f).stem, Path(f)) for f in args.files]
               if args.files else
               [(n, OUT_DIR / f) for n, f in TARGETS])

    print("=== 模组套件 A4 成品复核（七条硬约束，只凭成品 SVG）===")
    all_ok = True
    for name, path in targets:
        if not path.exists():
            print(f"  [跳过] {name} —— 文件不存在：{path.name}")
            all_ok = False
            continue
        ok, failures, stats = check(path)
        mark = "ok " if ok else "FAIL"
        print(f"  [{mark}] {name}")
        print(f"        文本 {stats.get('texts',0)} 段 / 面板 {stats.get('panels',0)} 个 / "
              f"画布 {stats.get('canvas','?')}")
        print(f"        压字 {stats.get('overlap',0)} / 越面板 {stats.get('out_of_panel',0)} / "
              f"面板空白 {stats.get('panel_gap',0)} / 字号过小 {stats.get('small_font',0)} / "
              f"细线过细 {stats.get('thin_stroke',0)} / 缩印不可读 {stats.get('unreadable',0)} / "
              f"糊线 {stats.get('blur_risk',0)}")
        for f in failures[:8]:
            print(f"          · {f}")
        if not ok:
            all_ok = False
    print("=== 结论：" + ("全部成品通过七条硬约束" if all_ok else "有成品未通过") + " ===")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
