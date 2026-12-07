#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成角色卡正反面布局草案；只读旧卡，不覆盖交换区原图。"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "_交换" / "out"
OUT = ROOT / "rev_tmp" / "角色卡_布局草案"
OUT.mkdir(parents=True, exist_ok=True)
W, H = 1414, 2000
PAPER = (247, 243, 228)
INK = (49, 43, 34)
RED = (139, 37, 34)
GRID = (77, 66, 51)
LIGHT = (205, 195, 171)
FONT = "C:/Windows/Fonts/msyh.ttc"
BOLD = "C:/Windows/Fonts/msyhbd.ttc"
SERIF = "C:/Windows/Fonts/simsun.ttc"


def f(size, bold=False, serif=False):
    return ImageFont.truetype(SERIF if serif else (BOLD if bold else FONT), size)


def text(d, xy, value, size=23, bold=False, fill=INK, anchor=None, serif=False):
    d.text(xy, value, font=f(size, bold, serif), fill=fill, anchor=anchor)


def fit(d, value, width, size=22, bold=False):
    """按像素宽度截断，避免小字溢出。"""
    font = f(size, bold)
    if d.textlength(value, font=font) <= width:
        return value
    while value and d.textlength(value + "…", font=font) > width:
        value = value[:-1]
    return value + "…"


def wrap(d, value, width, size=21):
    font = f(size)
    lines, line = [], ""
    for ch in value:
        if ch == "\n" or d.textlength(line + ch, font=font) > width:
            lines.append(line)
            line = "" if ch == "\n" else ch
        else:
            line += ch
    if line:
        lines.append(line)
    return lines


def box(d, rect, width=2, fill=None, outline=GRID):
    d.rectangle(rect, fill=fill, outline=outline, width=width)


def title_bar(d, rect, label, size=25):
    box(d, rect, fill=(232, 224, 201))
    x1, y1, x2, _ = rect
    text(d, ((x1 + x2) // 2, y1 + 8), label, size, True, anchor="mt")


def checkbox(d, x, y, s=18):
    box(d, (x, y, x + s, y + s), 2, PAPER)


def writing_lines(d, rect, count=3, gap=None):
    x1, y1, x2, y2 = rect
    gap = gap or (y2 - y1) / max(count, 1)
    for i in range(count):
        y = int(y1 + gap * (i + 1)) - 7
        d.line((x1 + 12, y, x2 - 12, y), fill=LIGHT, width=2)


def blank_canvas(old):
    im = old.copy()
    d = ImageDraw.Draw(im)
    # 保留页眉、外框、底部编号与裁切线，只清理内部旧栏位。
    d.rectangle((58, 225, 1357, 1934), fill=PAPER)
    text(d, (90, 14), "A 段 · 布局草案（非成品）", 20, True, RED)
    return im


def paste_decor(im, old, rect, mode="ink"):
    """只贴回装饰笔迹，不用旧图纸色遮住新表格。"""
    crop = old.crop(rect).convert("RGB")
    pixels = crop.load()
    mask = Image.new("L", crop.size, 0)
    mp = mask.load()
    for y in range(crop.height):
        for x in range(crop.width):
            r, g, b = pixels[x, y]
            if mode == "red":
                visible = r > g * 1.18 and r > b * 1.18 and r < 235
            else:
                visible = min(r, g, b) < 205
            if visible:
                mp[x, y] = 255
    im.paste(crop, rect[:2], mask)


def make_front(old):
    im = blank_canvas(old)
    d = ImageDraw.Draw(im)

    # 身份、思维、营部技能：保留原身份区位置，右侧改为上下两栏。
    box(d, (88, 238, 296, 594), 3)
    text(d, (192, 258), "照  片", 24, True, anchor="mt")
    box(d, (306, 238, 654, 594), 3)
    title_bar(d, (306, 238, 654, 280), "身份")
    identity = ["姓名", "军种", "营部", "军衔 / 等级", "玩家"]
    for i, label in enumerate(identity):
        y1 = 280 + i * 62
        d.line((306, y1, 654, y1), fill=GRID, width=2)
        text(d, (320, y1 + 17), label, 22, True)
        if label == "军衔 / 等级":
            d.line((475, y1 + 10, 475, y1 + 56), fill=LIGHT, width=2)
    box(d, (664, 238, 1324, 594), 3)
    title_bar(d, (664, 238, 1324, 280), "思维")
    text(d, (680, 292), "【背景自带思维全文 / 备注】", 20, fill=(125, 113, 92))
    writing_lines(d, (676, 310, 1312, 410), 3)
    d.line((664, 416, 1324, 416), fill=GRID, width=2)
    title_bar(d, (664, 416, 1324, 458), "营部技能")
    text(d, (680, 468), "【技能全文；改写数值时注明栏位】", 20, fill=(125, 113, 92))
    writing_lines(d, (676, 485, 1312, 586), 3)

    # 生命值、晋升点数与资历点。
    box(d, (88, 727, 914, 837), 3)
    text(d, (104, 748), "生命值", 26, True)
    for row in range(2):
        for col in range(20):
            x = 220 + col * 33
            y = 744 + row * 40
            checkbox(d, x, y, 22)
    box(d, (924, 727, 1324, 837), 3)
    d.line((1124, 727, 1124, 837), fill=GRID, width=2)
    text(d, (1024, 742), "晋升点数", 23, True, anchor="mt")
    text(d, (1224, 742), "资历点", 23, True, anchor="mt")
    text(d, (1024, 788), "________", 22, anchor="mt", serif=True)
    text(d, (1224, 788), "________", 22, anchor="mt", serif=True)

    # 18 个子属性：六系 × 三项，每项均留等级与加值格。
    box(d, (88, 855, 816, 1692), 3)
    title_bar(d, (88, 855, 816, 897), "子属性（等级 / 加值）")
    skills = [
        ("搏斗系", [("运动", "搏斗+体格"), ("擒拿", "搏斗+特战"), ("驾驶", "搏斗+操作")]),
        ("射击系", [("侦察", "射击+意志"), ("投弹", "射击+搏斗"), ("观测", "射击+特战")]),
        ("体格系", [("工程", "体格+操作"), ("生存", "体格+意志"), ("重武器", "体格+射击")]),
        ("意志系", [("交涉", "意志+操作"), ("威吓", "意志+搏斗"), ("科研", "意志+特战")]),
        ("操作系", [("医疗", "操作+意志"), ("通讯", "操作+特战"), ("巧手", "操作+射击")]),
        ("特战系", [("潜行", "特战+操作"), ("追踪", "特战+体格"), ("绘图", "特战+射击")]),
    ]
    for r, (series, items) in enumerate(skills):
        y1 = 897 + r * 132
        d.line((88, y1, 816, y1), fill=GRID, width=2)
        text(d, (99, y1 + 9), series, 19, True, RED)
        for c, (name, formula) in enumerate(items):
            x1 = 174 + c * 214
            if c:
                d.line((x1, y1, x1, y1 + 132), fill=LIGHT, width=2)
            text(d, (x1 + 10, y1 + 11), name, 24, True)
            text(d, (x1 + 10, y1 + 44), formula + "÷2", 16, fill=(105, 94, 77))
            text(d, (x1 + 10, y1 + 84), "等级", 18)
            text(d, (x1 + 108, y1 + 84), "加值", 18)
            box(d, (x1 + 8, y1 + 108, x1 + 92, y1 + 127), 1)
            box(d, (x1 + 102, y1 + 108, x1 + 204, y1 + 127), 1)

    # 主要属性与战斗修正。
    box(d, (834, 855, 1324, 1302), 3)
    title_bar(d, (834, 855, 1324, 897), "主要属性 / 战斗修正")
    attrs = ["搏斗", "射击", "体格", "意志", "特战", "操作", "移动力", "闪避（默认 60）", "护甲：头 / 躯干 / 臂 / 腿", "士气"]
    for i, label in enumerate(attrs):
        y1 = 897 + i * 40
        d.line((834, y1, 1324, y1), fill=GRID, width=2)
        text(d, (846, y1 + 8), label, 20, i < 6)
        if i < 6:
            text(d, (1130, y1 + 8), "等级", 17)
            text(d, (1230, y1 + 8), "加值", 17)
            d.line((1118, y1, 1118, y1 + 40), fill=LIGHT, width=1)
            d.line((1220, y1, 1220, y1 + 40), fill=LIGHT, width=1)
        elif label == "士气":
            for j, mood in enumerate(["坚定", "动摇1", "动摇2", "动摇3", "溃散"]):
                x = 1005 + j * 62
                checkbox(d, x, y1 + 11, 14)
                text(d, (x + 18, y1 + 8), mood, 13)

    # 攻击速查：三行，基础值栏同时容纳武器基础值 / 实际攻击值。
    box(d, (834, 1320, 1324, 1692), 3)
    title_bar(d, (834, 1320, 1324, 1362), "攻击速查")
    cols = [834, 984, 1080, 1160, 1236, 1324]
    heads = ["武器", "基础值", "伤害", "射程/触及", "装填/弹药"]
    box(d, (834, 1362, 1324, 1396), 1, (237, 230, 210))
    for i, head in enumerate(heads):
        text(d, ((cols[i] + cols[i + 1]) // 2, 1369), head, 16, True, anchor="mt")
    for x in cols[1:-1]:
        d.line((x, 1362, x, 1692), fill=GRID, width=1)
    for r in range(3):
        y1 = 1396 + r * 98
        d.line((834, y1, 1324, y1), fill=GRID, width=2)
        text(d, (848, y1 + 12), ["主武器", "副武器", "近战"][r], 17, fill=(120, 108, 88))
        for c in range(5):
            box(d, (cols[c] + 7, y1 + 37, cols[c + 1] - 7, y1 + 65), 1)

    # 配发装备：保留底部区域，旧印章稍后原样贴回。
    box(d, (88, 1710, 1324, 1923), 3)
    title_bar(d, (88, 1710, 1324, 1752), "配发装备")
    cols = [88, 840, 1090, 1324]
    heads = ["配发装备", "数量 / 弹药量", "备注"]
    box(d, (88, 1752, 1324, 1785), 1, (237, 230, 210))
    for i, head in enumerate(heads):
        text(d, ((cols[i] + cols[i + 1]) // 2, 1758), head, 18, True, anchor="mt")
    for x in cols[1:-1]:
        d.line((x, 1752, x, 1923), fill=GRID, width=1)
    for r in range(1, 5):
        y = 1752 + r * 34
        d.line((88, y, 1324, y), fill=GRID, width=1)

    # 原样保留照片位扣眼、手写调令及叠印装饰；只提取笔迹，避免遮住新栏位。
    paste_decor(im, old, (101, 310, 164, 371))
    paste_decor(im, old, (360, 625, 1340, 718))
    paste_decor(im, old, (205, 1588, 480, 1788), "red")
    paste_decor(im, old, (1005, 1705, 1255, 1850), "red")
    paste_decor(im, old, (1288, 1780, 1368, 1880), "red")
    return im


def make_back(old):
    im = blank_canvas(old)
    d = ImageDraw.Draw(im)

    # 顶部三格。
    box(d, (88, 238, 1324, 552), 3)
    for x in (430, 982):
        d.line((x, 238, x, 552), fill=GRID, width=2)
    title_bar(d, (88, 238, 430, 280), "伤疤与后遗症")
    text(d, (104, 292), "【叙事伤疤 / 长期效果】", 18, fill=(125, 113, 92))
    writing_lines(d, (100, 315, 418, 542), 5)
    title_bar(d, (430, 238, 982, 280), "勋章")
    medals = ["战伤", "服役", "铁星", "金冠", "血亲纪念", "突击作战", "铁爪突击", "霜原远征", "破魔", "征战三席", "三大真理英勇", "帝国星芒"]
    for i, name in enumerate(medals):
        col, row = i // 6, i % 6
        x, y = 446 + col * 266, 294 + row * 40
        checkbox(d, x, y + 3, 17)
        text(d, (x + 26, y), name, 19)
    title_bar(d, (982, 238, 1324, 280), "补给点数")
    text(d, (1000, 298), "当前余额", 20, True)
    box(d, (1000, 330, 1306, 374), 2)
    text(d, (1000, 394), "每次任务进账", 20, True)
    box(d, (1000, 426, 1306, 470), 2)
    text(d, (1000, 492), "任务结束结算；余额不保留", 16, fill=(120, 108, 88))

    # 从军前经历保留原标题和印章位置，增加书写行。
    box(d, (88, 572, 1324, 825), 3)
    title_bar(d, (88, 572, 1324, 616), "从军前经历")
    writing_lines(d, (100, 622, 1312, 814), 5)

    # 创伤：两列各 12 条，勾选后记录。
    box(d, (88, 844, 1324, 1536), 3)
    title_bar(d, (88, 844, 1324, 888), "创伤")
    trigger = "生命值低于最大生命的 20%，且在此状态下承受可能致死的伤害时，翻到本页任选一条记下。\n创伤跨任务保留，治好伤也不消失。"
    for i, line in enumerate(wrap(d, trigger, 1200, 19)):
        text(d, (104, 898 + i * 26), line, 19)
    traumas = [
        ("跛足", "移动力 −1"), ("手抖", "远程精准 −5"), ("耳鸣", "听觉检定具有劣势"),
        ("旧伤", "生命值上限 −3"), ("惊悸", "抗恐惧/恐慌意志 −10"), ("眇目", "远程攻击具有劣势"),
        ("断指", "操作类检定 −10"), ("内出血", "每回合开始失去 1 生命"), ("僵颈", "侦察检定 −10"),
        ("断肋", "冲刺后下一回合检定 −10"), ("膝伤", "冲锋距离减半"), ("疤痕挛缩", "近战对抗 −10"),
        ("半盲", "侦察检定具有劣势"), ("失嗅", "追踪检定自动失败"), ("肘伤", "投弹检定 −10"),
        ("梦魇", "任务开始意志检定 45；失败则首个检定劣势"), ("惧火", "火焰/爆炸伤害后下一回合意志 −10"),
        ("战争疲劳", "所有士气检定 −10"), ("失语", "交涉检定具有劣势"), ("冲刺咳血", "每次冲刺失去 1 生命"),
        ("恢复迟缓", "休整恢复生命减半"), ("脏器损伤", "生命值上限 −5"), ("免疫受损", "毒素/疾病伤害额外 +2"),
        ("瘸手", "装填动作提升一档（移动→整回合）"),
    ]
    for half in range(2):
        x1 = 88 + half * 618
        d.line((x1 + 618, 948, x1 + 618, 1536), fill=GRID, width=2)
        for r in range(12):
            idx = half * 12 + r
            name, effect = traumas[idx]
            y1 = 948 + r * 49
            d.line((x1, y1, x1 + 618, y1), fill=GRID, width=1)
            checkbox(d, x1 + 10, y1 + 15, 17)
            text(d, (x1 + 36, y1 + 5), f"{idx + 1:02d} {name}", 18, True)
            lines = wrap(d, effect, 400, 16)
            for j, line in enumerate(lines[:2]):
                text(d, (x1 + 36, y1 + 27 + j * 17), line, 16, fill=(91, 80, 64))

    # 技能：五档，每档给 6 个技能格；是否足够留待 B 段核对。
    box(d, (88, 1555, 1324, 1923), 3)
    title_bar(d, (88, 1555, 1324, 1597), "技能（按解锁等级分组）")
    levels = ["1 级", "3 级", "6 级", "9 级", "12 级"]
    for r, level in enumerate(levels):
        y1 = 1597 + r * 65
        d.line((88, y1, 1324, y1), fill=GRID, width=2)
        box(d, (88, y1, 176, y1 + 65), 1, (237, 230, 210))
        text(d, (132, y1 + 20), level, 23, True, anchor="mt")
        for c in range(6):
            x1 = 176 + c * 191
            if c:
                d.line((x1, y1, x1, y1 + 65), fill=LIGHT, width=1)
            text(d, (x1 + 8, y1 + 6), "技能名", 15, fill=(135, 122, 101))
            text(d, (x1 + 8, y1 + 29), "一句话效果……", 14, fill=(135, 122, 101))

    paste_decor(im, old, (101, 310, 164, 371))
    paste_decor(im, old, (95, 685, 420, 840), "red")
    paste_decor(im, old, (1288, 1780, 1368, 1880), "red")
    return im


front = make_front(Image.open(SRC / "卡1.png").convert("RGB"))
back = make_back(Image.open(SRC / "卡2.png").convert("RGB"))
front.save(OUT / "角色卡_正面_布局草案.png", dpi=(300, 300))
back.save(OUT / "角色卡_背面_布局草案.png", dpi=(300, 300))
print(f"已生成：{OUT}")
print(front.size, back.size)
