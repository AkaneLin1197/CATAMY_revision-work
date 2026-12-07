#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""《诺森苔原战地手册》文本自检

用法：python check_text.py
依赖：无第三方库，标准库即可。

检查五项：
  1. 术语黑名单——已废止的写法是否还在
  2. 同步风险点——同一数值出现在几处，改动时必须全改
  3. 条目计数——与正文声明的数量核对
  4. 半角标点混入中文
  5. 重复字（形近误写）

输出到标准输出。发现问题不等于错，逐条按上下文判断：
「判定」在口语里合法，「师团」在引用 V0.87 原文时合法。
"""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
TEXT = ROOT / "修订版" / "text"

# ── 1 术语黑名单 ──
TERMS = {
    "判定": "术语场合应写「检定」；口语用法（依基本规则判定、直接判定暴露）可留",
    "临时动作": "已统一为「即时动作」",
    "师团": "已统一为「军」；引用 V0.87 原单位名时可留",
    "标准难度": "难度表无此档，应写「普通 45」",
    "弹开率": "载具旧体系，已废止；仅在说明「旧稿废止」时出现",
    "轻型装甲": "载具档名已废；「轻型装甲车」作车型口语可留",
}

# ── 2 同步风险点 ──
SYNC = [
    ("生命公式 `16 + 体格×3 + 体型`", r"16\s*\+\s*体格"),
    ("载具五档减伤 2/5/9/15/20", r"非作战[^\n]{0,10}2[^\n]{0,20}5[^\n]{0,20}9[^\n]{0,20}15[^\n]{0,20}20"),
    ("属性上限 9", r"上限\s*(为\s*)?9|上限定为\s*9"),
    ("移动力 `4 + 运动÷2`", r"4\s*\+\s*运动"),
    ("濒死挣脱 85 / 急救 45", r"85（英雄）|≥\s*85|达到\s*\*\*85"),
    ("子属性口径 18 个", r"18 个子属性|子属性（18"),
]

# ── 3 条目计数 ──
COUNTS = [
    ("08 章 #### 条目（武器+道具）", "08_*.md", r"^#### ", 145),
    ("11 章 #### 敌人条目", "11_*.md", r"^#### ", 61),
    ("09 章载具索引号 V-xNN", "09_*.md", r"V-[MSGA]\d+", 46),
    ("07 章技能总表行", "07_*.md", r"^\| (搏斗|射击|体格|意志|特战|操作) \|", 144),
]


def files():
    return sorted(TEXT.glob("*.md"))


def report_terms():
    print("【1】术语黑名单")
    hit = False
    for p in files():
        s = p.read_text(encoding="utf-8")
        for i, ln in enumerate(s.split("\n"), 1):
            for term, note in TERMS.items():
                if term in ln:
                    hit = True
                    print(f"  {p.name}:{i}  「{term}」— {note}")
                    print(f"      {ln.strip()[:70]}")
    if not hit:
        print("  ✅ 无命中")
    print()


def report_sync():
    print("【2】同步风险点（改一处必须全改）")
    for name, pat in SYNC:
        locs = []
        rx = re.compile(pat)
        for p in files():
            s = p.read_text(encoding="utf-8")
            for i, ln in enumerate(s.split("\n"), 1):
                if rx.search(ln):
                    locs.append(f"{p.name}:{i}")
        flag = "⚠️" if len(locs) > 1 else "✅"
        print(f"  {flag} {name}：{len(locs)} 处")
        if locs:
            print(f"      {'、'.join(locs)}")
    print()


def report_counts():
    print("【3】条目计数")
    for name, globpat, pat, expect in COUNTS:
        rx = re.compile(pat, re.M)
        n = 0
        for p in TEXT.glob(globpat):
            s = p.read_text(encoding="utf-8")
            found = rx.findall(s)
            if "V-" in pat:
                found = set(found)
            n += len(found)
        mark = "✅" if n == expect else "⚠️"
        print(f"  {mark} {name}：{n}（声明 {expect}）")
    print()


def report_punct():
    print("【4】半角标点混入中文")
    rx = re.compile(r"[\u4e00-\u9fff][,?!;]")
    hit = 0
    for p in files():
        for i, ln in enumerate(p.read_text(encoding="utf-8").split("\n"), 1):
            if "`" in ln or ln.strip().startswith("|"):
                continue
            if rx.search(ln):
                hit += 1
                print(f"  {p.name}:{i}  {ln.strip()[:70]}")
    if not hit:
        print("  ✅ 无命中")
    print()


def report_dup():
    print("【5】重复字")
    rx = re.compile(r"(的的|了了|是是|地地|得得|在在|和和|与与|将将|就就)")
    hit = 0
    for p in files():
        s = p.read_text(encoding="utf-8")
        for m in rx.finditer(s):
            hit += 1
            line = s[:m.start()].count("\n") + 1
            print(f"  {p.name}:{line}  「{m.group()}」")
    if not hit:
        print("  ✅ 无命中")
    print()


if __name__ == "__main__":
    print(f"自检范围：{TEXT}")
    print(f"文件数：{len(list(files()))}")
    print("=" * 60)
    report_terms()
    report_sync()
    report_counts()
    report_punct()
    report_dup()
    print("=" * 60)
    print("完成。⚠️ 不等于错误，按上下文逐条判断；确认无问题后不必改动。")
