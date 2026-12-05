# -*- coding: utf-8 -*-
"""从 09 章 md 生成载具数据库（CSV）。

输出：
  修订版/数据/载具.csv        一辆车一行
  修订版/数据/载具武器.csv     一件武器一行，挂载具编号

数据源唯一：修订版/text/09_载具与坐骑.md。改数据改 md，重跑本脚本。
表结构 2026-12-05 改版：五档 + 固定减伤 + 撞击值 + 载具特性词。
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
    """返回 (表头, 数据行)。"""
    header, rows = None, []
    for ln in lines[s:e]:
        t = ln.strip()
        if not t.startswith("|"):
            continue
        if set(t) <= set("|-: "):
            continue
        cells = [c.strip() for c in t.strip("|").split("|")]
        if header is None:
            header = cells
        else:
            rows.append(cells)
    return header or [], rows


def clean(s):
    return re.sub(r"\s+", " ", s).strip()


V, W = [], []

# 档位 -> (减伤, 撞击系数)
GRADE = {
    "非作战车辆": (2, 0.5),
    "作战车辆": (5, 0.8),
    "装甲车辆": (9, 1),
    "重装甲车辆": (15, 2),
    "超重装甲车辆": (20, 4),
}


def add_row(kind, header, cells, src):
    d = dict(zip(header, cells))
    grade = d.get("档", "—")
    red = GRADE.get(grade, ("—", 0))[0]
    rec = dict(编号=d.get("编号", ""), 名称=d.get("载具") or d.get("坐骑") or "",
               类别=kind, 档=grade,
               座型=d.get("座型", "—"), 乘员需求="—",
               数值类型="生命值" if kind == "坐骑" else "结构值",
               结构值=d.get("生命值") if kind == "坐骑" else d.get("结构值", ""),
               减伤=red, 撞击值=d.get("撞击值", ""),
               协同掩体="", 特性词="", 特性摘要=clean(d.get("特性", "")),
               制造商="—", 来源=src)
    # 特性词从特性列里抠出来
    words = re.findall(r"【([^】]+)】", rec["特性摘要"])
    rec["特性词"] = "、".join(w for w in words if w in
                             ("全地形适应", "两栖", "坚韧底盘", "高射界",
                              "载员射击孔", "化学战", "可模块化组装", "牵引")
                             or w.startswith("乘员") or w.startswith("外挂步兵"))
    # 掩体从特性列里抠
    m = re.search(r"([一二三])型掩体", rec["特性摘要"])
    if m:
        rec["协同掩体"] = m.group(1) + "型"
    V.append(rec)


# ---------------- 二、坐骑 ----------------
s, e = section_range("## 二、坐骑", "### 2.1")
h, rs = md_rows(s, e)
for c in rs:
    add_row("坐骑", h, c, "09章 §2")

# ---------------- 三、特殊载具 ----------------
s, e = section_range("## 三、特殊载具", "## 四、通用载具")
h, rs = md_rows(s, e)
for c in rs:
    add_row("特殊", h, c, "09章 §3")

# ---------------- 四、通用载具 ----------------
s, e = section_range("## 四、通用载具", "## 五、装甲载具")
h, rs = md_rows(s, e)
for c in rs:
    add_row("通用", h, c, "09章 §4")

# ---------------- 五、装甲载具 ----------------
cur = None
body = []


def flush_armor(cur, body):
    if cur is None:
        return
    text = " ".join(body)
    m = re.match(r"([^。]{2,40}?)制造", text)
    cur["制造商"] = m.group(1) if m else "—"
    m = re.search(r"占 (\d+) |(\d+) 座", text)
    m2 = re.search(r"(\d+) 座型", text)
    cur["座型"] = (m2.group(1) + " 座") if m2 else "—"
    V.append(cur)


for ln in lines:
    m = re.match(r"^### 5\.\d+ (.+)$", ln)
    if m:
        flush_armor(cur, body)
        cur = dict(编号="", 名称=m.group(1), 类别="装甲", 档="", 座型="—",
                   乘员需求="—", 数值类型="结构值", 结构值="", 减伤="",
                   撞击值="", 协同掩体="", 特性词="", 特性摘要="",
                   制造商="—", 来源="")
        body = []
        continue
    if cur is None or ln.startswith("## "):
        continue
    t = ln.strip()
    if not t:
        continue
    body.append(t)

    mm = re.match(r"^\*\*(V-A\d\d) ｜ 结构值 (\d+) ｜ (.+?) ｜ 减伤 (\d+) ｜ 撞击值 (\d+) ｜ (.+?)\*\*$", t)
    if mm:
        cur["编号"] = mm.group(1)
        cur["结构值"] = mm.group(2)
        cur["档"] = mm.group(3)
        cur["减伤"] = mm.group(4)
        cur["撞击值"] = mm.group(5)
        mask = mm.group(6)
        cur["协同掩体"] = "不提供" if "不提供" in mask else (
            re.search(r"([一二三])型", mask).group(1) + "型" if re.search(r"([一二三])型", mask) else "")
        continue
    if t.startswith("【"):
        cur["特性词"] = "、".join(re.findall(r"【([^】]+)】", t))
        continue
    if t.startswith("- **"):
        mm = re.match(r"^- \*\*(.+?)\*\*[：:](.*)$", t)
        if not mm:
            continue
        name, desc = mm.group(1), mm.group(2).strip()
        if name in TRAITS:
            cur["特性摘要"] = (cur["特性摘要"] + "；" + name + "：" + clean(desc)).strip("；")
            continue
        w = dict(载具编号=cur["编号"], 序号=len([x for x in W if x["载具编号"] == cur["编号"]]) + 1,
                 类型="弹幕" if "弹幕" in desc else ("攻击" if name == "撞击" else "武器"),
                 武器=name, 基础值="", 伤害="", 穿甲="", 范围伤害="", 影响半径="",
                 多重射击="", 射程="", 装填="", 原文=clean(desc))
        m2 = (re.search(r"范围伤害\s*(\d+)", desc)
              or re.search(r"(\d+)\s*点[^，。；+]*?范围伤害", desc))
        if m2:
            w["范围伤害"] = m2.group(1)
        m2 = re.search(r"伤害\s*(\d+)", desc) or re.search(r"(\d+)\s*点[^，。；+]*?伤害", desc)
        if m2 and m2.group(1) != w["范围伤害"]:
            w["伤害"] = m2.group(1)
        for key, pat in (("基础值", r"基础值\s*(\d+)"), ("穿甲", r"穿甲\s*(\d+)"),
                         ("影响半径", r"影响半径\s*(\d+)"), ("多重射击", r"多重射击\s*(\d+)"),
                         ("射程", r"射程\s*(\d+[–\-]\d+)")):
            m2 = re.search(pat, desc)
            if m2:
                w[key] = m2.group(1)
        m2 = re.search(r"装填[：:](.+)$", desc)
        if m2:
            w["装填"] = clean(m2.group(1))
        W.append(w)
flush_armor(cur, body)

# ---------------- 校验 ----------------
for v in V:
    tag = "%s %s" % (v["编号"], v["名称"][:16])
    if not v["编号"]:
        warnings.append(tag + " 缺索引号")
    if not v["结构值"]:
        warnings.append(tag + " 缺结构值")
    if v["类别"] == "装甲":
        for f in ("档", "减伤", "撞击值"):
            if not v[k] if False else not v[f]:
                warnings.append(tag + " 缺" + f)

# ---------------- 写盘 ----------------
VF = ["编号", "名称", "类别", "档", "制造商", "座型", "乘员需求", "数值类型", "结构值",
      "减伤", "撞击值", "协同掩体", "特性词", "特性摘要", "来源"]
WF = ["载具编号", "序号", "类型", "武器", "基础值", "伤害", "穿甲", "范围伤害",
      "影响半径", "多重射击", "射程", "装填", "原文"]

for v in V:
    for k in VF:
        v.setdefault(k, "")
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
print("按档：", {k: sum(1 for v in V if v["档"] == k) for k in ("非作战车辆", "作战车辆", "装甲车辆", "重装甲车辆", "超重装甲车辆", "—")})
print("告警 %d 条：" % len(warnings))
for x in warnings:
    print("  -", x)
