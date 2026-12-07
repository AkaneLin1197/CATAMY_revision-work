# -*- coding: utf-8 -*-
"""技能数据查询与校验（12-09 前置，供 DS 技能数值实验取数）。

用法（任意目录，用 DSH 运行时）：
  python skills_query.py dist             按系/档位分布（含每系实际档位数，核操作系 7/5/6/4/2 例外）
  python skills_query.py dup              重复技能名检查
  python skills_query.py check            计数校验（144；六系各 24；档位分布）
  python skills_query.py show <关键字>     单条详情
  python skills_query.py list <系>         按系列出

数据源：技能.csv（由 07 章总表 144 行 + 正文条目机械解析生成，见 rev_tmp/skills_build.py）。
字段口径（lead 12-09 钉死）：
  类型 = 通用 / 军种限定 / 兵种类别 / 身份限定 / 混合（按正文技能名后括号标签判定）
         军种限定=具体军种名；兵种类别=步兵/骑兵（G-新94/116，不并入身份）；
         身份限定=军官/精锐部队；需求…不参与分类；多类别=混合。不填主动/被动（正文没标）。
  标签原文 = 技能名后括号串一字不改（含需求…），供复核回滚
  成本或解锁条件 = 总表「前置」列原文
  效果摘要 = 正文条目首段原意压缩（不改写、不发明；完整效果看正文锚点）
  正文锚点 = 07:行号
"""
import csv
import os
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
CSV = os.path.join(HERE, "技能.csv")
SYSTEMS = ["搏斗", "射击", "体格", "意志", "特战", "操作"]
EXPECT_TOTAL = 144
# 各系每档技能数；操作系 3 档 5 / 6 档 6，体格系因灵尾协攻移 6 档 = 6/6/6/4/2，其余四系 7/6/5/4/2（07:3、07:941、07:970）
EXPECT_PER_SYS = {
    "搏斗": {1: 7, 3: 6, 6: 5, 9: 4, 12: 2},
    "射击": {1: 7, 3: 6, 6: 5, 9: 4, 12: 2},
    "体格": {1: 6, 3: 6, 6: 6, 9: 4, 12: 2},  # 灵尾协攻移至 6 档（G-新126）
    "意志": {1: 7, 3: 6, 6: 5, 9: 4, 12: 2},
    "特战": {1: 7, 3: 6, 6: 5, 9: 4, 12: 2},
    "操作": {1: 7, 3: 5, 6: 6, 9: 4, 12: 2},  # 例外：3 档 5、6 档 6
}


def load():
    with open(CSV, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def dw(s):
    return sum(2 if ord(c) > 127 else 1 for c in str(s))


def pad(s, n):
    s = str(s)
    return s + " " * max(0, n - dw(s))


def cmd_dist(args):
    ws = load()
    print("== 按系分布（共 %d 条）==" % len(ws))
    for k in SYSTEMS:
        sub = [w for w in ws if w["系"] == k]
        print("  %-4s %2d 条" % (k, len(sub)))
    print("\n== 按档位分布（全书）==")
    c = Counter(int(w["档位/等级"]) for w in ws)
    for k in sorted(c):
        print("  %2d 级档  %2d 条" % (k, c[k]))
    print("\n== 每系 × 档位（核操作系例外 3 档 5 / 6 档 6）==")
    print(pad("系", 6) + pad("1档", 6) + pad("3档", 6) + pad("6档", 6) + pad("9档", 6) + "12档")
    for k in SYSTEMS:
        sub = [w for w in ws if w["系"] == k]
        cc = Counter(int(w["档位/等级"]) for w in sub)
        print(pad(k, 6) + "".join(pad(cc.get(g, 0), 6) for g in (1, 3, 6, 9)) + str(cc.get(12, 0)))
    print("\n== 类型分布 ==")
    for t, n in Counter(w["类型"] for w in ws).most_common():
        print("  %-6s %3d" % (t, n))


def cmd_dup(args):
    ws = load()
    c = Counter(w["技能名"] for w in ws)
    dups = [(k, v) for k, v in c.items() if v > 1]
    print("== 重复技能名检查 ==")
    if not dups:
        print("✅ 无重名（144 个技能名全唯一）")
        return
    print("发现 %d 个重名：" % len(dups))
    for k, v in dups:
        where = [w["系"] + ":" + w["档位/等级"] + "(" + w["正文锚点"] + ")"
                 for w in ws if w["技能名"] == k]
        print("  %s ×%d  %s" % (k, v, "、".join(where)))


def cmd_check(args):
    ws = load()
    bad = []
    print("== 计数校验 ==")
    print("CSV 共 %d 条（正文总表声明 %d）" % (len(ws), EXPECT_TOTAL))
    if len(ws) != EXPECT_TOTAL:
        bad.append("总数不符")
    for k in SYSTEMS:
        got = len([w for w in ws if w["系"] == k])
        flag = "OK" if got == 24 else "不符（期望 24）"
        print("  %-4s %2d %s" % (k, got, flag))
        if got != 24:
            bad.append("%s 系计数" % k)
    # 每系 × 档位对表
    print("\n每系 × 档位对表（含操作系例外）：")
    for k in SYSTEMS:
        sub = [w for w in ws if w["系"] == k]
        cc = Counter(int(w["档位/等级"]) for w in sub)
        for g, n in EXPECT_PER_SYS[k].items():
            if cc.get(g, 0) != n:
                bad.append("%s 系 %d 档 %d≠%d" % (k, g, cc.get(g, 0), n))
        print("  %-4s %s" % (k, " ".join("%d档:%d" % (g, cc.get(g, 0)) for g in (1, 3, 6, 9, 12))))
    # 字段完整性
    for w in ws:
        if not w["技能名"] or not w["效果摘要"] or not w["正文锚点"]:
            bad.append("%s 字段缺失" % w["技能名"])
        if w["类型"] not in VALID_TYPES:
            bad.append("%s 类型非法(%s)" % (w["技能名"], w["类型"]))
    print("\n类型分布：%s" % dict(Counter(w["类型"] for w in ws)))
    print("标签原文非空：%d 条（含需求标签，一字不改）"
          % len([w for w in ws if w["标签原文"]]))
    # 档位例外交叉验证：操作系 3 档应 5、6 档应 6；其余 3 档 6、6 档 5
    op = Counter(int(w["档位/等级"]) for w in ws if w["系"] == "操作")
    print("\n档位例外核验：操作系 3档=%d（期望5）、6档=%d（期望6）；其余五系 3档各6、6档各5（见上表）"
          % (op.get(3, 0), op.get(6, 0)))
    if bad:
        print("\n发现 %d 处问题：" % len(bad))
        for b in bad:
            print("  -", b)
        sys.exit(1)
    print("\n✅ 计数与档位校验通过（含操作系 7/5/6/4/2 例外）")


def cmd_tags(args):
    ws = load()
    print("== 标签原文反查（类型 ← 标签，含需求标签）==")
    print(pad("类型", 10) + pad("标签原文", 40) + "技能名")
    for w in ws:
        if w["标签原文"]:
            print(pad(w["类型"], 10) + pad(w["标签原文"][:19], 40) + w["技能名"])
    if args:
        key = args[0]
        hits = [w for w in ws if key in w["标签原文"]]
        print("\n筛选「%s」：%d 条" % (key, len(hits)))
        for w in hits[:20]:
            print("  %s %s %s" % (w["技能名"], w["类型"], w["标签原文"]))


def cmd_show(args):
    if not args:
        print("用法：show <关键字>")
        return
    key = args[0]
    hits = [w for w in load() if key in w["技能名"] or key in w["效果摘要"]]
    if not hits:
        print("没有匹配：", key)
        return
    for w in hits[:20]:
        print("—— %s（%s系 %s档 %s）%s ——" %
              (w["技能名"], w["系"], w["档位/等级"], w["类型"], w["正文锚点"]))
        print("  解锁:", w["成本或解锁条件"])
        print("  摘要:", w["效果摘要"])


def cmd_list(args):
    ws = load()
    if args:
        ws = [w for w in ws if w["系"] == args[0]]
    print(pad("系", 6) + pad("档", 4) + pad("技能名", 24) + pad("类型", 10) + pad("解锁", 14) + "锚点")
    for w in ws:
        print(pad(w["系"], 6) + pad(w["档位/等级"], 4) + pad(w["技能名"][:11], 24)
              + pad(w["类型"], 10) + pad(w["成本或解锁条件"][:6], 14) + w["正文锚点"])


VALID_TYPES = {"通用", "军种限定", "兵种类别", "身份限定", "混合"}

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "check"
    rest = sys.argv[2:]
    table = {"dist": cmd_dist, "dup": cmd_dup, "check": cmd_check, "show": cmd_show,
             "list": cmd_list, "tags": cmd_tags}
    if cmd not in table:
        print(__doc__)
    else:
        table[cmd](rest)
