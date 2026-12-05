# -*- coding: utf-8 -*-
"""扫描全书同步点，输出锚点命中位置。只读。"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "text"
FILES = sorted(ROOT.glob("[0-9][0-9]_*.md"))

ANCHORS = [
    ("生命公式", r"16\s*\+\s*体格"),
    ("生命加成上限", r"生命值?的?\s*50%|不超过基础生命值"),
    ("移动力公式", r"4\s*\+\s*运动"),
    ("属性上限", r"属性上限|上限\s*9|封顶\s*9"),
    ("18 子属性", r"18\s*(?:项|个)\s*子属性|6\s*×\s*3"),
    ("子属性公式", r"首要.{0,6}次要|首要属性.{0,10}÷\s*2"),
    ("难度档", r"30\s*/\s*45\s*/\s*60\s*/\s*70\s*/\s*85"),
    ("濒死挣脱", r"挣脱.{0,20}85|85.{0,10}挣脱|每回合结束时"),
    ("急救", r"急救.{0,10}45|45.{0,10}急救"),
    ("装甲等级", r"30\s*\+\s*护甲值"),
    ("携带上限", r"特战等级\s*\+\s*体格等级|携带上限"),
    ("载具五档", r"2\s*/\s*5\s*/\s*9\s*/\s*15\s*/\s*20"),
    ("撞击值", r"撞击值"),
    ("冲锋", r"冲锋.{0,10}移动力|冲锋距离"),
    ("溢出精准", r"溢出精准"),
    ("近战对抗", r"近战对抗"),
    ("地格", r"地格"),
    ("影响半径", r"影响半径"),
]

for name, pat in ANCHORS:
    hits = []
    for f in FILES:
        for i, ln in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            if re.search(pat, ln):
                hits.append((f.name, i, ln.strip()))
    print(f"\n## {name}  （{len(hits)} 处）")
    for fn, i, ln in hits:
        print(f"- {fn}:{i}  {ln[:110]}")
