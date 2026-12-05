# -*- coding: utf-8 -*-
"""从 09 章 md 生成载具数据库（CSV）。

输出：
  修订版/数据/载具.csv        一辆车一行
  修订版/数据/载具武器.csv     一件武器一行，挂载具编号

数据源唯一：修订版/text/09_载具与坐骑.md。改数据改 md，重新跑本脚本。
"""
import csv
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))        # 修订版/数据
ROOT = os.path.dirname(HERE)                             # 修订版
SRC = os.path.join(ROOT, "text", "09_载具与坐骑.md")
OUT_V = os.path.join(HERE, "载具.csv")
OUT_W = os.path.join(HERE, "载具武器.csv")

with open(SRC, encoding="utf-8") as f:
    lines = f.read().splitlines()

warnings = []

# bullet 里长得像武器、其实是载具全局特性的条目
TRAITS = {"高射界"}


def section_range(start, end):
    s = e = None
    for i, ln in enumerate(lines):
        if s is None and ln.startswith(start):
            s = i
        elif s is not None and ln.startswith(end):
            e = i
            break
    return (s, e if e is not None else len(lines))


def md_rows(s, e):
    rows = []
    for ln in lines[s:e]:
        t = ln.strip()
        if not t.startswith("|") or set(t) <= set("|-: "):
            continue
        rows.append([c.strip() for c in t.strip("|").split("|")])
    return rows[1:]


def clean(s):
    return re.sub(r"\s+", " ", s).strip()


V, W = [], []


# ---------------- 坐骑 ----------------
s, e = section_range("## 二、坐骑", "### 2.1")
for i, c in enumerate(md_rows(s, e), 1):
    if len(c) < 5:
        warnings.append("坐骑行数列数异常：%s" % c)
        continue
    V.append(dict(编号="V-M%02d" % i, 名称=c[0], 类别="坐骑", 座型="—", 乘员需求="—",
                  数值类型="生命值", 数值=c[2], 装甲分级="—", 正面弹开率="—",
                  侧面弹开率="—", 移动力=c[3], 协同掩体="—", 专有兵种=c[1],
                  特性摘要=clean(c[4]), 来源="09章 §2"))

# ---------------- 特殊载具 ----------------
s, e = section_range("## 三、特殊载具", "## 四、通用载具")
for i, c in enumerate(md_rows(s, e), 1):
    if len(c) < 3:
        warnings.append("特殊载具列数异常：%s" % c)
        continue
    m = re.search(r"结构值\s*(\d+)", c[2])
    if not m:
        warnings.append("特殊载具缺结构值：%s" % c[0])
    V.append(dict(编号="V-S%02d" % i, 名称=c[0], 类别="特殊", 座型=c[1], 乘员需求="—",
                  数值类型="结构值", 数值=m.group(1) if m else "", 装甲分级="—",
                  正面弹开率="—", 侧面弹开率="—", 移动力="—", 协同掩体="—",
                  专有兵种="—", 特性摘要=clean(re.sub(r"结构值\s*\d+【推定】", "", c[2])),
                  来源="09章 §3"))

# ---------------- 通用载具 ----------------
s, e = section_range("## 四、通用载具", "## 五、装甲载具")
for i, c in enumerate(md_rows(s, e), 1):
    if len(c) < 6:
        warnings.append("通用载具列数异常：%s" % c)
        continue
    V.append(dict(编号="V-G%02d" % i, 名称=c[0], 类别="通用", 座型=c[1], 乘员需求="—",
                  数值类型="结构值", 数值=re.sub(r"\D", "", c[5]), 装甲分级="—",
                  正面弹开率="—", 侧面弹开率="—", 移动力="—", 协同掩体=c[4],
                  专有兵种="—",
                  特性摘要=clean("%s；%s" % (c[2], c[3]) if c[2] not in ("—", "") else c[3]),
                  来源="09章 §4"))

# ---------------- 装甲载具 ----------------
cur = None
body = []


def flush(cur, body):
    if cur is None:
        return
    text = " ".join(body)
    m = re.match(r"([^。]{2,40}?)制造", text)
    cur["制造商"] = m.group(1) if m else "—"
    cur["座型"] = "—"
    cur["乘员需求"] = "—"
    m = re.search(r"(\d+)\s*座型", text)
    if m:
        cur["座型"] = m.group(1) + " 座"
    m = re.search(r"需\s*(\d+)\s*单位控制", text)
    if m:
        cur["乘员需求"] = m.group(1) + " 单位"
    m = re.search(r"至少需\s*(\d+)\s*猫驱动", text)
    if m:
        cur["乘员需求"] = m.group(1) + " 猫"
    V.append(cur)

for ln in lines:
    m = re.match(r"^### 5\.(\d+) (.+)$", ln)
    if m:
        flush(cur, body)
        n = int(m.group(1))
        title = m.group(2)
        cur = dict(编号="V-A%02d" % n, 名称=title, 类别="装甲", 座型="", 乘员需求="",
                   数值类型="结构值", 数值="", 装甲分级="", 正面弹开率="", 侧面弹开率="",
                   移动力="—", 协同掩体="", 专有兵种="—", 特性摘要="", 来源="09章 §5.%d" % n)
        body = []
        continue
    if cur is None or ln.startswith("### ") or ln.startswith("## "):
        continue
    t = ln.strip()
    if not t:
        continue
    body.append(t)

    if t.startswith("- **") and "结构值" in t:
        mm = re.search(r"结构值\s*(\d+)", t)
        cur["数值"] = mm.group(1) if mm else ""
        mm = re.search(r"[（(](轻型装甲|重型装甲|超重型装甲)", t)
        cur["装甲分级"] = mm.group(1) if mm else ""
        mm = re.search(r"正面[^，。；]*?(\d+)%\s*弹开", t)
        cur["正面弹开率"] = mm.group(1) if mm else ""
        mm = re.search(r"侧面\s*(\d+)%\s*弹开", t)
        cur["侧面弹开率"] = mm.group(1) if mm else ""
    elif t.startswith("- **"):
        mm = re.match(r"^- \*\*(.+?)\*\*[：:](.*)$", t)
        if mm:
            name, desc = mm.group(1), mm.group(2).strip()
            if name in TRAITS:            # 这些是载具特性，不是武器
                cur["特性摘要"] = (cur["特性摘要"] + "；" + name + "：" + clean(desc)).strip("；")
            else:
                w = dict(载具编号=cur["编号"],
                         序号=len([x for x in W if x["载具编号"] == cur["编号"]]) + 1,
                         类型="攻击" if name == "撞击" else "武器",
                         武器=name, 基础值="", 伤害="", 穿甲="", 范围伤害="", 影响半径="",
                         多重射击="", 射程="", 原文=clean(desc))
                # 范围伤害先抓，避免「N 点…伤害」误吃范围那句
                m2 = (re.search(r"范围伤害\s*(\d+)", desc)
                      or re.search(r"(\d+)\s*点[^，。；+]*?范围伤害", desc))
                if m2:
                    w["范围伤害"] = m2.group(1)
                m2 = re.search(r"伤害\s*(\d+)", desc) or re.search(r"(\d+)\s*点[^，。；+]*?伤害", desc)
                if m2 and m2.group(1) != w["范围伤害"]:
                    w["伤害"] = m2.group(1)
                m2 = re.search(r"基础值\s*(\d+)", desc)
                if m2:
                    w["基础值"] = m2.group(1)
                m2 = re.search(r"穿甲\s*(\d+)", desc)
                if m2:
                    w["穿甲"] = m2.group(1)
                m2 = re.search(r"影响半径\s*(\d+)", desc)
                if m2:
                    w["影响半径"] = m2.group(1)
                m2 = re.search(r"多重射击\s*(\d+)", desc)
                if m2:
                    w["多重射击"] = m2.group(1)
                m2 = re.search(r"射程\s*(\d+[–\-]\d+)", desc)
                if m2:
                    w["射程"] = m2.group(1)
                W.append(w)
    elif "掩体" in t and ("视为" in t or "提供" in t):
        mm = re.search(r"(一型|二型|三型)掩体", t)
        if mm:
            cur["协同掩体"] = mm.group(1)
flush(cur, body)

# ---------------- 校验 ----------------
for v in V:
    if not v["数值"]:
        warnings.append("%s %s 缺数值" % (v["编号"], v["名称"][:16]))
    if v["类别"] == "装甲":
        if not v["装甲分级"]:
            warnings.append("%s %s 缺装甲分级" % (v["编号"], v["名称"][:16]))
        if not v["协同掩体"]:
            warnings.append("%s %s 缺协同掩体" % (v["编号"], v["名称"][:16]))
        if not v["正面弹开率"]:
            warnings.append("%s %s 缺正面弹开率" % (v["编号"], v["名称"][:16]))

# ---------------- 写盘 ----------------
VF = ["编号", "名称", "类别", "制造商", "座型", "乘员需求", "数值类型", "数值", "装甲分级",
      "正面弹开率", "侧面弹开率", "移动力", "协同掩体", "专有兵种", "特性摘要", "来源"]
WF = ["载具编号", "序号", "类型", "武器", "基础值", "伤害", "穿甲", "范围伤害", "影响半径",
      "多重射击", "射程", "原文"]

# 各类别缺的字段统一补空，避免 DictWriter 缺键
for v in V:
    for k in VF:
        v.setdefault(k, "—")
for w in W:
    for k in WF:
        w.setdefault(k, "")

with open(OUT_V, "w", encoding="utf-8-sig", newline="") as f:
    wr = csv.DictWriter(f, fieldnames=VF)
    wr.writeheader()
    wr.writerows(V)
with open(OUT_W, "w", encoding="utf-8-sig", newline="") as f:
    wr = csv.DictWriter(f, fieldnames=WF)
    wr.writeheader()
    wr.writerows(W)

print("载具 %d 条，武器 %d 条" % (len(V), len(W)))
print("按类别：", {k: sum(1 for v in V if v["类别"] == k) for k in ("坐骑", "特殊", "通用", "装甲")})
print("告警 %d 条：" % len(warnings))
for x in warnings:
    print("  -", x)
