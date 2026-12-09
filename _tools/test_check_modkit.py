# -*- coding: utf-8 -*-
"""成品复核脚本 `check_modkit.py` 的自测：造坏 SVG，验证它真能抓。

原则同 `test_modkit_check.py`：**尺子自己先被量过**。
复核脚本若漏检，等于没检查——所以每条硬约束都要有对应的「故意造错」用例。
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import check_modkit as cm

BASE = '''<svg xmlns="http://www.w3.org/2000/svg" width="216mm" height="303mm" viewBox="0 0 216 303">
<g data-panel="P1" data-x1="13" data-y1="13" data-x2="203" data-y2="60" data-kind="panel"{CB}>
<rect x="13" y="13" width="190" height="47" fill="none" stroke="rgb(0,0,0)" stroke-width="{SW}"/>
<text x="20" y="20" font-size="3.6" data-bbox="20,18,40,23" data-size="3.6" data-role="body" data-panel="P1">正常文字</text>
<text x="60" y="30" font-size="3.6" data-bbox="60,28,80,33" data-size="3.6" data-role="body" data-panel="P1">另一段</text>
</g>
</svg>'''


def svg_with(extra_text="", cb="", stroke_w="0.35"):
    s = BASE.replace("{CB}", cb).replace("{SW}", stroke_w)
    if extra_text:
        s = s.replace("</g>", extra_text + "\n</g>")
    return s


def run(svg_text, tmp: Path):
    p = tmp / "t.svg"
    p.write_text(svg_text, encoding="utf-8")
    ok, failures, stats = cm.check(p)
    return ok, failures, stats


CASES = [
    ("压字", svg_with(
        '<text x="30" y="20" font-size="3.6" data-bbox="30,18,50,23" '
        'data-size="3.6" data-role="body" data-panel="P1">压上去</text>'), "overlap"),
    ("越面板", svg_with(
        '<text x="210" y="20" font-size="3.6" data-bbox="210,18,230,23" '
        'data-size="3.6" data-role="body" data-panel="P1">出框</text>'), "out_of_panel"),
    ("面板空白", svg_with(cb=' data-content-bottom="60"'), "panel_gap"),
    ("字号过小", svg_with(
        '<text x="20" y="40" font-size="3.6" data-bbox="20,38,40,42" '
        'data-size="2.0" data-role="body" data-panel="P1">太小</text>'), "small_font"),
    ("缩印不可读", svg_with(
        '<text x="20" y="40" font-size="3.6" data-bbox="20,38,40,42" '
        'data-size="1.8" data-role="body" data-panel="P1">太小</text>'), "unreadable"),
    ("细线过细", svg_with(stroke_w="0.05"), "thin_stroke"),
]


def main():
    tmp = Path(__file__).resolve().parent.parent / "rev_tmp" / "check_modkit_selftest"
    tmp.mkdir(parents=True, exist_ok=True)
    print("=== 成品复核脚本自测 ===")
    all_ok = True
    for name, svg, key in CASES:
        ok, failures, stats = run(svg, tmp)
        caught = stats.get(key, 0) > 0 or any(key in f for f in failures)
        mark = "ok " if caught else "FAIL"
        if not caught:
            all_ok = False
        print(f"  [{mark}] {name:12s} {key}={stats.get(key, 0)}")
        if not caught:
            for f in failures[:3]:
                print(f"          · {f}")
    # 干净版面应全过
    ok, failures, stats = run(svg_with(cb=' data-content-bottom="40"'), tmp)
    clean_ok = (not failures)
    if not clean_ok:
        all_ok = False
    print(f"  [{'ok ' if clean_ok else 'FAIL'}] 干净版面    告警 {len(failures)} 条")
    print("=== 自测结论：" + ("复核脚本可信" if all_ok else "复核脚本有漏检") + " ===")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
