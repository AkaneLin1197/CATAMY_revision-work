# -*- coding: utf-8 -*-
"""全书一致性扫描：术语对、同步点原文、交叉引用、禁用句式。只读不改。"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "text"
FILES = sorted(ROOT.glob("[0-9][0-9]_*.md"))

def lines():
    for f in FILES:
        for i, ln in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            yield f.name, i, ln

TERMS = [
    ("判定", r"判定"),
    ("检定", r"检定"),
    ("六角格", r"六角格"),
    ("地格", r"地格"),
    ("即时动作", r"即时动作"),
    ("临时动作", r"临时动作"),
    ("拼刀", r"拼刀"),
    ("先攻权检定", r"先攻权检定"),
    ("先攻检定", r"先攻检定"),
    ("影响半径", r"影响半径"),
    ("标准难度", r"标准难度"),
    ("近战对抗", r"近战对抗"),
    ("近战攻击", r"近战攻击"),
]

print("=" * 60)
print("【术语分布】")
for name, pat in TERMS:
    hits = [(f, i) for f, i, ln in lines() if re.search(pat, ln)]
    files = {}
    for f, _ in hits:
        files[f] = files.get(f, 0) + 1
    detail = " ".join(f"{f.split('_')[0]}:{n}" for f, n in sorted(files.items()))
    print(f"{name:<8} {len(hits):>4}  {detail}")

print()
print("=" * 60)
print("【同步点原文】")
SYNC = [
    ("生命公式", r"16\s*\+\s*体格\s*[×x*]\s*3"),
    ("载具五档", r"2\s*/\s*5\s*/\s*9\s*/\s*15\s*/\s*20"),
    ("属性上限9", r"属性上限.{0,6}9|上限为\s*9|封顶\s*9"),
    ("移动力公式", r"4\s*\+\s*运动\s*[÷/]\s*2"),
    ("18子属性", r"18\s*(项|个)\s*子属性"),
    ("濒死85", r"挣脱.{0,10}85|85.{0,6}挣脱"),
]
for name, pat in SYNC:
    print(f"\n-- {name} --")
    for f, i, ln in lines():
        if re.search(pat, ln):
            print(f"{f}:{i}  {ln.strip()[:150]}")

print()
print("=" * 60)
print("【禁用句式（正文）】")
for f, i, ln in lines():
    if re.search(r"不是[^。；]{0,40}而是|并非[^。；]{0,40}而是|与其说", ln):
        print(f"{f}:{i}  {ln.strip()[:120]}")

print()
print("=" * 60)
print("【交叉引用清单】")
pat = re.compile(r"第[一二三四五六七八九十]+章(?:\s*[0-9]+\.[0-9]+)?|§[0-9.]+")
refs = {}
for f, i, ln in lines():
    for m in pat.finditer(ln):
        refs.setdefault(m.group(0), []).append(f"{f.split('_')[0]}:{i}")
for k in sorted(refs):
    v = refs[k]
    print(f"{k:<16} {len(v):>3}  {' '.join(v[:6])}{' …' if len(v) > 6 else ''}")
