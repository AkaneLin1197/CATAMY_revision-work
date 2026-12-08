#!/usr/bin/env python3
"""06 章军衔晋升、授勋与校准锚点速查卡生成器。

来源：Gemini 2026-12-08 方案稿，逻辑未改动。
依赖：Pillow。用法：python _tools/gen_rank.py
产物：_交换/out/美术素材_军衔速查/rank_promotion_cheatsheet.jpg
"""
import os
import random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont


RANKS = [
    ("1", "二等兵", "0", "—", "基础(500)", "无"),
    ("2", "一等兵", "4", "1 任务", "基础(500)", "无"),
    ("3", "上等兵", "8", "1 任务", "基础(500)", "无"),
    ("4", "下士(默认)", "12", "1 任务", "基础(500)", "无"),
    ("5", "中士", "19", "1.5 任务", "成长期", "班(3–4人)"),
    ("6", "上士", "26", "1.5 任务", "750–1250", "排副"),
    ("7", "资深上士", "34", "2 任务", "精英期", "排长(~30人)"),
    ("8", "准尉", "42", "2 任务", "1500–2500", "技术指导(非军官)"),
    ("9", "少尉", "50", "2 任务", "精英期", "排长"),
    ("10", "中尉", "59", "2 任务", "精英期", "连副"),
    ("11", "上尉", "68", "2 任务", "精英期", "连(~120人)"),
    ("12", "少校", "77", "2 任务", "精英期", "营副(技能12档顶)"),
    ("13", "中校", "87", "2.5 任务", "校官特权", "营｜指定友军+5/编入NPC"),
    ("14", "上校", "98", "2.5 任务", "预算5000", "团｜军械资格/战役裁决"),
]

PROMO_POINTS = [
    ("基础任务目标", "+2 点", "夺取阵地、救出目标、摧毁指定火炮"),
    ("击败精英/小BOSS", "+3 点", "伊萨重型武士、风暴突击队员等"),
    ("卓越战术表现", "+4 点", "巧妙战术低损通关、反制埋伏、绝境翻盘"),
    ("隐藏/高难目标", "+5 点", "额外缴获作战计划、端掉敌方指挥所"),
    ("任务失败/撤退", "0 点", "不给点也不扣已有点数（每2任务另有1资历点）"),
]

MEDALS = [
    ("战伤勋章", "战斗负伤｜后方交涉具有优势"),
    ("服役奖章", "按服役年限｜象征资历（无数值）"),
    ("铁星勋章", "非凡勇气｜500 SP 奖金 + 一次回国休假"),
    ("金冠奖章", "非凡领导力｜晋升评定额外考量"),
    ("血亲纪念章", "险境救回重伤战友｜「母亲」最高见证"),
    ("突击作战奖章", "突破堑壕/摧毁工事（无数值）"),
    ("铁爪突击章", "决定性突破/夺点｜额外 +1 晋升点数"),
    ("霜原远征章", "超常规补给线任务｜北线日常/南线殊荣"),
    ("破魔奖章", "抗击伊萨巫术｜对抗巫术意志检定 +10"),
    ("征战三席勋章", "三次以上枯季战争｜抵抗恐惧意志检定 +10"),
    ("三大真理英勇勋章", "绝境贯彻信条｜每场战斗1次士气检定可重掷"),
    ("帝国星芒勋章", "将军及以上专属｜玩家仅可目击"),
]


def load_font(size: int) -> ImageFont.ImageFont:
    candidates = [
        "/System/Library/Fonts/PingFang.ttc",
        "/System/Library/Fonts/STHeiti Light.ttc",
        "C:/Windows/Fonts/msyh.ttc",
        "C:/Windows/Fonts/simhei.ttf",
        "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    ]
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size=size)
            except OSError:
                continue
    return ImageFont.load_default()


def draw_panel(
    draw: ImageDraw.ImageDraw,
    x0: int,
    y0: int,
    x1: int,
    y1: int,
    title: str,
    accent: tuple[int, int, int, int],
    f_title: ImageFont.ImageFont,
) -> int:
    draw.rounded_rectangle([x0, y0, x1, y1], radius=12, fill=(248, 242, 228, 245), outline=(64, 54, 44, 225), width=2)
    draw.rounded_rectangle([x0, y0, x1, y0 + 44], radius=12, fill=accent)
    draw.rectangle([x0, y0 + 22, x1, y0 + 44], fill=accent)
    draw.text((x0 + 18, y0 + 8), title, fill=(250, 246, 238, 255), font=f_title)
    return y0 + 54


def render_rank_cheatsheet(output_path: Path, width: int = 2400, height: int = 1600) -> None:
    rng = random.Random(1940)
    canvas = Image.new("RGBA", (width, height), (235, 226, 206, 255))

    grain = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    g_draw = ImageDraw.Draw(grain)
    for _ in range(3600):
        px = rng.randint(0, width)
        py = rng.randint(0, height)
        rad = rng.randint(2, 12)
        g_draw.ellipse([px - rad, py - rad, px + rad, py + rad], fill=(150, 132, 104, 12))
    grain = grain.filter(ImageFilter.GaussianBlur(radius=2))
    canvas = Image.alpha_composite(canvas, grain)

    draw = ImageDraw.Draw(canvas)
    f_banner = load_font(34)
    f_sub = load_font(18)
    f_panel = load_font(21)
    f_th = load_font(17)
    f_td = load_font(16)
    f_note = load_font(15)

    # 顶部横幅
    draw.rectangle([32, 26, width - 32, 98], fill=(42, 38, 34, 255), outline=(185, 145, 52, 255), width=3)
    draw.text((54, 35), "《诺森苔原战地手册》第六章：军衔晋升、授勋与校准锚点", fill=(246, 224, 152, 255), font=f_banner)
    draw.text((54, 73), "默认起点：下士（累计 12 点）｜ 每级奖励二选一：2 点属性点 或 1 技能槽 ｜ 单项属性上限 9（加值 +45）", fill=(224, 216, 198, 255), font=f_sub)

    # --- 左半区：14 级军衔序列 ---
    y_l = draw_panel(draw, 32, 114, 1230, height - 26, "一、14 级军衔晋升序列（U07）与装备期", (54, 82, 112, 255), f_panel)
    cols = [50, 110, 265, 360, 480, 645]
    headers = ["级", "军衔", "累计点", "约需", "装备期/预算", "指挥权 / 校官特权"]
    for hx, htxt in zip(cols, headers):
        draw.text((hx, y_l), htxt, fill=(54, 82, 112, 255), font=f_th)
    y_l += 30
    draw.line([(48, y_l), (1214, y_l)], fill=(120, 106, 88, 180), width=2)
    y_l += 8

    for idx, (lv, rname, pts, need, gear, cmd) in enumerate(RANKS):
        if idx % 2 == 1:
            draw.rectangle([44, y_l - 3, 1216, y_l + 32], fill=(238, 230, 212, 210))
        is_officer = int(lv) >= 9
        name_col = (136, 46, 36, 255) if is_officer else (28, 24, 20, 255)
        draw.text((cols[0], y_l + 4), lv, fill=(64, 56, 48, 255), font=f_td)
        draw.text((cols[1], y_l + 4), rname, fill=name_col, font=f_th)
        draw.text((cols[2], y_l + 4), pts, fill=(54, 82, 112, 255), font=f_th)
        draw.text((cols[3], y_l + 4), need, fill=(64, 56, 48, 255), font=f_note)
        draw.text((cols[4], y_l + 4), gear, fill=(72, 102, 74, 255), font=f_note)
        draw.text((cols[5], y_l + 4), cmd, fill=(32, 28, 24, 255), font=f_note)
        y_l += 38

    draw.line([(48, y_l + 8), (1214, y_l + 8)], fill=(120, 106, 88, 180), width=2)
    y_l += 20
    draw.text((50, y_l), "• 初始军衔差额：高于默认(下士)按累计值一次补齐；低于下士(二等/一等兵)按降级领点、不额外补偿。", fill=(48, 42, 36, 255), font=f_note)
    draw.text((50, y_l + 28), "• 建卡初始预算固定：常规 500 SP / 精锐背景 750 SP（任务配给常规 ~2000 SP，决定性突击 ~10000 SP）。", fill=(48, 42, 36, 255), font=f_note)
    draw.text((50, y_l + 56), "• 6.5 校准锚点：常规满级属性总和 44/54（极限构建 50/54），子属性峰值 13(+65)，远程峰值 70，生命 40。", fill=(136, 46, 36, 255), font=f_note)

    # --- 右上：晋升点与资历点授予 ---
    y_ru = draw_panel(draw, 1254, 114, width - 32, 540, "二、任务结算与晋升点授予标准", (72, 102, 74, 255), f_panel)
    for cond, pt, ex in PROMO_POINTS:
        draw.text((1274, y_ru), cond, fill=(28, 24, 20, 255), font=f_th)
        draw.text((1495, y_ru), pt, fill=(136, 46, 36, 255), font=f_th)
        draw.text((1585, y_ru + 1), ex, fill=(64, 56, 48, 255), font=f_note)
        y_ru += 36

    draw.line([(1274, y_ru + 6), (width - 52, y_ru + 6)], fill=(120, 106, 88, 180), width=2)
    y_ru += 18
    draw.text((1274, y_ru), "• 资历点（二选一全程不改）：每完成 2 次任务 +1 点（默认），或每过 1 个季度（3 个月）+1 点。", fill=(32, 28, 24, 255), font=f_note)
    draw.text((1274, y_ru + 26), "• 晋升叙事五步：① 结算点数 → ② 宣布资格 → ③ 演绎授勋/调任/旧部 → ④ 应用加点/技能 → ⑤ 展望新任务。", fill=(32, 28, 24, 255), font=f_note)
    draw.text((1274, y_ru + 52), "• 实验性武装代价：故障检定、有限次数、专用弹药紧缺、精神侵蚀、易成集火与宪兵/M.S.K.L 调查目标。", fill=(136, 46, 36, 255), font=f_note)

    # --- 右下：12 种军功勋章 ---
    y_rd = draw_panel(
        draw,
        1254,
        562,
        width - 32,
        height - 26,
        "三、帝国十二种军功勋章（同名数值不叠加，再获多一条杠）",
        (136, 46, 36, 255),
        f_panel,
    )

    col_w = (width - 1254 - 52) // 2
    row_h = 152
    for idx, (m_name, m_eff) in enumerate(MEDALS):
        c = idx % 2
        r = idx // 2
        bx0 = 1272 + c * (col_w + 14)
        by0 = y_rd + r * row_h
        bx1 = bx0 + col_w
        by1 = by0 + row_h - 10

        draw.rounded_rectangle([bx0, by0, bx1, by1], radius=8, fill=(248, 242, 228, 235), outline=(145, 128, 106, 170), width=1)
        draw.text((bx0 + 14, by0 + 12), f"◆ {m_name}", fill=(136, 46, 36, 255), font=f_th)
        # 自动换行勋章效果
        lines, cur = [], ""
        for ch in m_eff:
            if draw.textbbox((0, 0), cur + ch, font=f_note)[2] <= col_w - 28:
                cur += ch
            else:
                lines.append(cur)
                cur = ch
        if cur:
            lines.append(cur)
        ly = by0 + 46
        for ln in lines[:3]:
            draw.text((bx0 + 14, ly), ln, fill=(30, 26, 22, 255), font=f_note)
            ly += 24

    canvas.convert("RGB").save(output_path, quality=95)
    print(f"军衔晋升与授勋速查卡生成完成：{output_path.resolve()}")


if __name__ == "__main__":
    d = Path(__file__).resolve().parents[1] / "_交换" / "out" / "美术素材_军衔速查"
    d.mkdir(parents=True, exist_ok=True)
    render_rank_cheatsheet(d / "rank_promotion_cheatsheet.jpg")
