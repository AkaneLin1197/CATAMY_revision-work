# -*- coding: utf-8 -*-
"""验收器自测：故意造错，验证 Check 真能抓到。

原则：**尺子自己要先被量过**——不能只跑一遍「全过」就当尺子准。
每个用例造一种错，看 Check 是否报出来。
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import modkit_core as mk


def case_overlap():
    """两块文字叠在一起 → 应报「文字压字」。"""
    p = mk.Page()
    p.open_panel("T", 10, 10, 100, 60)
    p.text(20, 30, "重叠文字甲", 4.0)
    p.text(24, 31, "重叠文字乙", 4.0)
    p.close_panel()
    return p, "overlap_hits"


def case_panel_bounds():
    """文字画出面板 → 应报「文字越面板」。"""
    p = mk.Page()
    p.open_panel("T", 10, 10, 60, 60)
    p.text(12, 30, "正常文字", 4.0)
    p.text(200, 30, "跑出面板外的文字", 4.0)
    p.close_panel()
    return p, "panel_bound_violations"


def case_panel_gap():
    """面板底部大片空白 → 应报「面板空白超标」。"""
    p = mk.Page()
    p.open_panel("T", 10, 10, 100, 80)
    p.text(12, 20, "只有一行", 4.0)
    p.close_panel()
    return p, "panel_gap_violations"


def case_small_font():
    """正文字号过小 → 应报「字号过小」。"""
    p = mk.Page()
    p.open_panel("T", 10, 10, 100, 60)
    p.text(12, 30, "太小", 2.0)
    p.close_panel()
    return p, "small_font_count"


def case_thin_stroke():
    """描边过细 → 应报「彩印细线过细」。"""
    p = mk.Page()
    p.open_panel("T", 10, 10, 100, 60)
    p.rect(12, 12, 90, 55, fill=None, stroke=mk.INK, w=0.05)
    p.close_panel()
    return p, "thin_stroke_count"


def case_bw_unreadable():
    """缩到 50% 后不足 5pt → 应报「缩印不可读」。"""
    p = mk.Page()
    p.open_panel("T", 10, 10, 100, 60)
    p.text(12, 30, "缩到一半就没了", 1.8)
    p.close_panel()
    return p, "bw_unreadable_count"


def case_a3_blur():
    """两条横线贴太近 → 彩印会糊成一片 → 应报「彩印糊线」。"""
    p = mk.Page()
    p.open_panel("T", 10, 10, 100, 60)
    p.line(12, 30, 90, 30, color=mk.INK, w=0.2)
    p.line(12, 30.25, 90, 30.25, color=mk.INK, w=0.2)
    p.close_panel()
    return p, "a3_ink_risk_count"


def case_clean():
    """干净版面 → 应全过。"""
    p = mk.Page()
    p.open_panel("T", 10, 10, 100, 60)
    p.text(12, 20, "第一行", 4.0)
    p.text(12, 30, "第二行", 4.0)
    p.rect(12, 40, 90, 55, fill=None, stroke=mk.INK, w=0.35)
    p.close_panel()
    return p, None


CASES = [
    ("文字压字", case_overlap),
    ("文字越面板", case_panel_bounds),
    ("面板空白超标", case_panel_gap),
    ("字号过小", case_small_font),
    ("彩印细线过细", case_thin_stroke),
    ("缩印不可读", case_bw_unreadable),
    ("彩印糊线", case_a3_blur),
    ("干净版面（应全过）", case_clean),
]


def main():
    print("=== 验收器自测 ===")
    all_ok = True
    for name, fn in CASES:
        page, expect_key = fn()
        ck = mk.Check(page)
        stats = ck.run(raise_on_fail=False)
        if expect_key is None:
            ok = not ck.failures
            detail = "无告警" if ok else f"{len(ck.failures)} 条告警"
        else:
            ok = stats.get(expect_key, 0) > 0
            detail = f"{expect_key}={stats.get(expect_key, 0)}"
        mark = "ok " if ok else "FAIL"
        if not ok:
            all_ok = False
        print(f"  [{mark}] {name:22s} {detail}")
        if not ok and ck.failures:
            for f in ck.failures[:3]:
                print(f"          · {f}")
    print("=== 自测结论：" + ("全部通过，尺子可信" if all_ok else "有漏检，尺子不可信") + " ===")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
