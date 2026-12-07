# -*- coding: utf-8 -*-
"""武器数据查询与校验（D1 产物，供 DS 武器实验取数）。

用法（任意目录，用 DSH 运行时）：
  python weapons_query.py dist                 类别分布 + 特性分布
  python weapons_query.py dom                  支配关系（近战按触及，远程按射程档）
  python weapons_query.py check                计数校验（各类别条数、字段完整性、与 14 章对表）
  python weapons_query.py show <名称关键字>     单条详情
  python weapons_query.py list <类别>           按类别列出

数据源：武器.csv（由 14 章速查表 + 08 章特性词生成，见 rev_tmp/weapons_build.py）。
价格档：08 章 1.2 明示的才填；空档按标配推定并在 check 里提示（【推定】）。
支配关系里的「不更贵」按价格档序 标配<升级<精锐<实验；空档按标配推定。
"""
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CSV = os.path.join(HERE, "武器.csv")
PRICE_ORDER = {"": 0, "标配": 0, "升级": 1, "精锐": 2, "实验": 3}
EXPECT = {"步枪卡宾": 15, "手枪": 11, "机枪霰弹": 8, "特种": 2, "近战": 23, "投掷爆炸": 13}
TOTAL = 72


def load():
    with open(CSV, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def dw(s):
    return sum(2 if ord(c) > 127 else 1 for c in str(s))


def pad(s, n):
    s = str(s)
    return s + " " * max(0, n - dw(s))


def num(s):
    """数值化；'—'/空/非数字返回 None。"""
    s = str(s).strip()
    try:
        return float(s)
    except ValueError:
        return None


def reach(w):
    """射程/触及归一：近战用触及数值；远程用射程上界（去掉 +体格）。"""
    v = str(w["射程/触及"]).strip()
    if w["类别"] == "近战":
        return num(v)
    if "–" in v:
        hi = v.split("–", 1)[1].replace("+体格", "").strip()
        return num(hi)
    return None


def cmd_dist(args):
    ws = load()
    print("== 类别分布（共 %d 条）==" % len(ws))
    for k in EXPECT:
        sub = [w for w in ws if w["类别"] == k]
        print("  %-6s %2d 条" % (k, len(sub)))
    print("\n== 特性词分布（按 08 章 2.3 口径，'无'单列）==")
    from collections import Counter
    c = Counter()
    for w in ws:
        t = w["特性(08章补)"].strip() or "无"
        for tok in t.split("、"):
            c[tok] += 1
    for tok, n in c.most_common():
        print("  %-8s %2d" % (tok, n))


def dominates(a, b):
    """a 支配 b：触及/射程不劣，基础值与伤害均不劣、至少一项严格优，且不更贵。
    仅比较有数值者；空值（投掷物无基础值）不参与支配。"""
    ra, rb = reach(a), reach(b)
    if ra is None or rb is None or ra < rb:
        return False
    ba, bb = num(a["基础值"]), num(b["基础值"])
    da, db = num(a["伤害"]), num(b["伤害"])
    if ba is None or bb is None or da is None or db is None:
        return False
    if ba < bb or da < db:
        return False
    if ba == bb and da == db:
        return False
    pa = PRICE_ORDER.get(a["价格档"], 0)
    pb = PRICE_ORDER.get(b["价格档"], 0)
    return pa <= pb


def cmd_dom(args):
    ws = load()
    scope = args[0] if args else "all"
    # 只在同类内比较：跨类别（手枪 vs 步枪 vs 机枪）用途不同，支配无意义。
    groups = {}
    for k in ("步枪卡宾", "手枪", "机枪霰弹", "特种", "近战"):
        if scope in ("all", k):
            groups[k] = [w for w in ws if w["类别"] == k]
    print("== 支配关系（同类内、触及/射程不劣、数值不劣、价格不更贵）==")
    print("   注：空价格档按标配【推定】；投掷爆炸无基础值不参与；跨类别不比较。")
    for gname, items in groups.items():
        print("\n[%s] %d 条" % (gname, len(items)))
        found = 0
        for a in items:
            for b in items:
                if a is b:
                    continue
                if dominates(a, b):
                    print("  %s(%s/%s/触%s) 支配 %s(%s/%s/触%s)"
                          % (a["名称"], a["基础值"], a["伤害"], a["射程/触及"],
                             b["名称"], b["基础值"], b["伤害"], b["射程/触及"]))
                    found += 1
        if not found:
            print("  无支配对")


def cmd_check(args):
    ws = load()
    bad = []
    print("== 计数校验 ==")
    print("CSV 共 %d 条（期望 %d）" % (len(ws), TOTAL))
    if len(ws) != TOTAL:
        bad.append("总数不符")
    for k, n in EXPECT.items():
        got = len([w for w in ws if w["类别"] == k])
        flag = "OK" if got == n else "不符（期望 %d）" % n
        print("  %-6s %2d %s" % (k, got, flag))
        if got != n:
            bad.append("%s 计数" % k)
    # 字段完整性：名称不空、基础值/伤害（投掷物允许空伤害是 —）
    for w in ws:
        tag = "%s %s" % (w["类别"], w["名称"])
        if not w["名称"]:
            bad.append("空名称")
        if w["类别"] != "投掷爆炸" and (num(w["基础值"]) is None or (num(w["伤害"]) is None and w["伤害"] != "—")):
            bad.append("%s 数值缺失" % tag)
    # 价格档空值提示【推定】
    blank = [w["名称"] for w in ws if not w["价格档"]]
    print("\n价格档空档（【推定】按标配）%d 条：%s" % (len(blank), "、".join(blank[:8]) + ("…" if len(blank) > 8 else "")))
    print("\n断点 §3 第 19 项旧记「71 条／近战 22」——正文 14 章为 72 条／近战 23，以正文为准。")
    if bad:
        print("\n发现 %d 处问题：" % len(bad))
        for b in bad:
            print("  -", b)
        sys.exit(1)
    print("\n✅ 计数与字段校验通过（价格档空档为【推定】，非错误）")


def cmd_show(args):
    if not args:
        print("用法：show <名称关键字>")
        return
    key = args[0]
    hits = [w for w in load() if key in w["名称"]]
    if not hits:
        print("没有匹配：", key)
        return
    for w in hits:
        print("—— %s ——" % w["名称"])
        for k, v in w.items():
            if v and v != "无":
                print("  %-12s %s" % (k, v))


def cmd_list(args):
    ws = load()
    if args:
        ws = [w for w in ws if w["类别"] == args[0]]
    print(pad("类别", 10) + pad("名称", 28) + pad("基值", 6) + pad("伤害", 6) + pad("射程/触及", 12) + "特性")
    for w in ws:
        print(pad(w["类别"], 10) + pad(w["名称"][:13], 28) + pad(w["基础值"], 6)
              + pad(w["伤害"], 6) + pad(w["射程/触及"], 12) + w["特性(08章补)"])


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "check"
    rest = sys.argv[2:]
    table = {"dist": cmd_dist, "dom": cmd_dom, "check": cmd_check, "show": cmd_show, "list": cmd_list}
    if cmd not in table:
        print(__doc__)
    else:
        table[cmd](rest)
