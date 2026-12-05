# -*- coding: utf-8 -*-
"""载具数据库查询与校验。

用法（在任意目录）：
  python vehicles_query.py list            列出全部载具
  python vehicles_query.py list armor      只看装甲载具（mount/special/general）
  python vehicles_query.py show V-A09      单条详情（含武器）
  python vehicles_query.py check           一致性检查
  python vehicles_query.py weapons         武器表

数据源是 载具.csv / 载具武器.csv，由 vehicles_build.py 从 09 章 md 生成。
改数据改 md，重跑生成脚本，不要手改 CSV。
"""
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CSV_V = os.path.join(HERE, "载具.csv")
CSV_W = os.path.join(HERE, "载具武器.csv")

KIND = {"mount": "坐骑", "special": "特殊", "general": "通用", "armor": "装甲"}


def load(p):
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def dw(s):
    """显示宽度：中文按 2 格算。"""
    return sum(2 if ord(c) > 127 else 1 for c in str(s))


def pad(s, n):
    s = str(s)
    return s + " " * max(0, n - dw(s))


def cmd_list(args):
    vs = load(CSV_V)
    if args:
        k = KIND.get(args[0].lower())
        if not k:
            print("类别只能是 mount/special/general/armor")
            return
        vs = [v for v in vs if v["类别"] == k]
    print(pad("编号", 8) + pad("名称", 30) + pad("档", 13) + pad("结构", 6)
          + pad("减伤", 6) + pad("撞击", 6) + "掩体")
    for v in vs:
        print(pad(v["编号"], 8) + pad(v["名称"][:13], 30) + pad(v["档"], 13)
              + pad(v["结构值"], 6) + pad(v["减伤"], 6) + pad(v["撞击值"], 6)
              + v["协同掩体"])



def cmd_show(args):
    if not args:
        print("用法：show <编号>，如 V-A09")
        return
    key = args[0].upper()
    vs = [v for v in load(CSV_V) if v["编号"].upper() == key]
    if not vs:
        print("没有这个编号：", key)
        return
    v = vs[0]
    for k, val in v.items():
        if val and val != "—":
            print("%-8s %s" % (k, val))
    ws = [w for w in load(CSV_W) if w["载具编号"] == key]
    if ws:
        print("\n武器：")
        for w in ws:
            nums = "  ".join("%s=%s" % (a, w[a]) for a in
                             ("基础值", "伤害", "穿甲", "范围伤害", "影响半径", "多重射击", "射程")
                             if w[a])
            print("  %d. [%s] %s  %s" % (int(w["序号"]), w["类型"], w["武器"], nums))


def cmd_check(args):
    vs, ws = load(CSV_V), load(CSV_W)
    bad = []
    for v in vs:
        tag = "%s %s" % (v["编号"], v["名称"][:16])
        if not v["结构值"]:
            bad.append((tag, "缺结构值"))
        if v["类别"] == "装甲":
            for f in ("档", "减伤", "撞击值"):
                if not v[f]:
                    bad.append((tag, "缺" + f))
        if v["类别"] != "坐骑" and not v["撞击值"]:
            bad.append((tag, "缺撞击值"))
    # 减伤与档位必须对得上
    EXPECT = {"非作战车辆": 2, "作战车辆": 5, "装甲车辆": 9, "重装甲车辆": 15, "超重装甲车辆": 20}
    for v in vs:
        if v["类别"] == "坐骑" or not v["档"]:
            continue
        want = EXPECT.get(v["档"])
        if want is not None and v["减伤"] != str(want):
            bad.append(("%s %s" % (v["编号"], v["名称"][:16]),
                        "减伤 %s 与档位 %s（应 %d）不符" % (v["减伤"], v["档"], want)))
    # 撞击值 = 结构值 × 系数（四舍五入）
    N = {"非作战车辆": 0.5, "作战车辆": 0.8, "装甲车辆": 1, "重装甲车辆": 2, "超重装甲车辆": 4}
    for v in vs:
        if v["类别"] == "坐骑" or not v["档"] or not v["结构值"].isdigit():
            continue
        exp = int(int(v["结构值"]) * N.get(v["档"], 0) + 0.5)
        if v["撞击值"] != str(exp):
            bad.append(("%s %s" % (v["编号"], v["名称"][:16]),
                        "撞击值 %s，按 %s×%s 应为 %d" % (v["撞击值"], v["结构值"], N.get(v["档"]), exp)))
    # 武器：原文里有数字，字段却全空（撞击与特性不算）
    for w in ws:
        if w["类型"] == "攻击" or w["武器"] == "撞击":
            continue
        nums = ("基础值", "伤害", "穿甲", "范围伤害", "多重射击")
        if not any(w[a] for a in nums) and any(c.isdigit() for c in w["原文"]):
            bad.append(("%s %s" % (w["载具编号"], w["武器"][:16]), "原文有数字，字段未解析"))

    print("载具 %d 条，武器 %d 条" % (len(vs), len(ws)))
    if not bad:
        print("✅ 无异常")
        return
    print("发现 %d 处待处理：" % len(bad))
    for tag, why in bad:
        print("  - %-32s %s" % (tag, why))


def cmd_weapons(args):
    ws = load(CSV_W)
    print(pad("载具", 8) + pad("序号", 5) + pad("武器", 26) + pad("基础值", 7)
          + pad("伤害", 5) + pad("穿甲", 5) + pad("范围", 5) + pad("半径", 5) + "多重")
    for w in ws:
        print(pad(w["载具编号"], 8) + pad(w["序号"], 5) + pad(w["武器"][:12], 26)
              + pad(w["基础值"], 7) + pad(w["伤害"], 5) + pad(w["穿甲"], 5)
              + pad(w["范围伤害"], 5) + pad(w["影响半径"], 5) + w["多重射击"])


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "list"
    rest = sys.argv[2:]
    table = {"list": cmd_list, "show": cmd_show, "check": cmd_check, "weapons": cmd_weapons}
    if cmd not in table:
        print(__doc__)
    else:
        table[cmd](rest)
