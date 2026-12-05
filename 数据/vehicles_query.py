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
    print(pad("编号", 8) + pad("名称", 34) + pad("数值", 6) + pad("分级", 11)
          + pad("弹开", 7) + pad("掩体", 7) + "座型")
    for v in vs:
        print(pad(v["编号"], 8) + pad(v["名称"][:16], 34) + pad(v["数值"], 6)
              + pad(v["装甲分级"], 11) + pad(v["正面弹开率"], 7)
              + pad(v["协同掩体"], 7) + v["座型"])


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
        if not v["数值"]:
            bad.append((tag, "缺数值"))
        if v["类别"] == "装甲":
            for f in ("装甲分级", "正面弹开率", "协同掩体"):
                if not v[f]:
                    bad.append((tag, "缺" + f))
    # 分级与结构值的粗略合理性（只是提示，不是判定）
    for v in vs:
        if v["类别"] != "装甲" or not v["数值"].isdigit():
            continue
        s, g = int(v["数值"]), v["装甲分级"]
        if g == "轻型装甲" and s > 50:
            bad.append(("%s %s" % (v["编号"], v["名称"][:16]), "轻型装甲但结构值 %d 偏高" % s))
        if g == "重型装甲" and s < 50:
            bad.append(("%s %s" % (v["编号"], v["名称"][:16]), "重型装甲但结构值 %d 偏低" % s))
        if g == "超重型装甲" and s < 100:
            bad.append(("%s %s" % (v["编号"], v["名称"][:16]), "超重型但结构值 %d 偏低" % s))
    # 武器：原文里有数字，字段却全空
    for w in ws:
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
