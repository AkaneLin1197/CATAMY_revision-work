#!/usr/bin/env python3
"""GM 战术交战通用速查卡生成器。

来源：Gemini 2026-12-08 方案稿；本机管理员实测跑通后入库，视觉逻辑未改动。
依赖：Pillow（DSH 自带运行时已含）。
用法：
    "C:/Users/huawei/.dsh/dsh-runtimes/dsh-next-primary-runtime/dependencies/python/python.exe" _tools/gen_tactical_cheatsheet.py
产物：_交换/out/美术素材_战术速查/（派生物，.gitignore 已挡，只留本地）
改造说明见 _交换/美术素材_使用说明.md。
"""
import os
import random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont


COVER_ROWS = [
    ("开阔地（无掩体）", "目标值 −10", "平地、无遮蔽街面"),
    ("一型掩体", "目标值 +15", "弹坑、洼地、窗框、低土堆、草丛"),
    ("二型掩体", "目标值 +30", "沙袋墙、矮墙、战壕、载具侧面、室内"),
    ("三型掩体", "目标值 +50｜仅裸骰 96–100 命中", "坚固工事射击孔、坦克内部（“无视掩体”不破此限制）"),
]

ENV_ROWS = [
    ("轻度环境 / 遮蔽（+10）", "晴朗/逆光/雪反光、小雨/薄雾/小雪/黄昏、大风、火焰/扬尘"),
    ("重度环境 / 遮蔽（+20）", "大雨/浓雾/暴雪/深夜、强风/暴风、烟幕类地形（烟幕罐/发烟弹）"),
]

MORALE_ROWS = [
    ("0 战意非常", "+10", "3/4 以上", "简单 30"),
    ("1 坚定（默认）", "±0", "1/2 ～ 3/4", "普通 45"),
    ("2 动摇", "−10", "1/4 ～ 1/2", "困难 60"),
    ("3 低落", "−20", "1/4 以下", "极难 70"),
    ("4 恐慌 / 5 军心涣散", "−30 / −40", "打击触发", "任一人失败即掉1档（NPC溃散）"),
]

STATUS_CARDS = [
    ("震撼", "下回合不能攻；1回合后结束（【精神注入】可解）"),
    ("晕厥", "昏迷无法行动；医疗检定（困难60）唤醒"),
    ("濒死", "3回合倒数；每回合末d%+体/意≥85脱险转昏迷，100爬起"),
    ("失明 / 目眩", "失明：视觉行动不能、侦察自败、远程劣势；目眩：远程/侦察劣势"),
    ("困惑", "行为混乱；1回合后结束或意志检定提前结束"),
    ("恐慌 / 恐惧", "恐慌：难做复杂动作；恐惧：属性降/受限；脱离源或意志检定解除"),
    ("燃烧 / 恶毒燃烧", "燃烧：每回合初4火伤，移动+体格（困难60）或入水灭；恶毒：需灭火器/净化喷剂"),
    ("伊钠毒素", "每回合2伤；累计6伤永久降2生命上限；离毒雾停伤，极难70医疗缓上限"),
    ("伤残", "相关行动受罚；困难60急救去劣势，移动惩罚需后方医院"),
    ("倒地", "近战打之优势、其远程劣势；移动动作起身（≠主动卧倒）"),
    ("瘫痪 / 纠缠", "瘫痪：载具结构0停摆（极难70操作修）；纠缠：束缚，困难60挣脱或剪线钳"),
    ("精神震荡", "全检定 −30（−6等级）；3回合后消退（【精神类】含困惑/恐慌/恐惧/震荡/犹豫）"),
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


def render_tactical_cheatsheet(output_path: Path, width: int = 2400, height: int = 1600) -> None:
    rng = random.Random(1932)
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
    draw.text((54, 35), "《诺森苔原战地手册》战术交战通用速查卡", fill=(246, 224, 152, 255), font=f_banner)
    draw.text((54, 73), "掩体与环境叠加结算 ｜ 小队士气与濒死创伤 ｜ 高频异常状态速查（优势取高/劣势取低）", fill=(224, 216, 198, 255), font=f_sub)

    # --- 左上：掩体、地形与环境 ---
    y_l = draw_panel(draw, 32, 114, 1220, 745, "一、掩体、地形移动与环境遮蔽", (54, 82, 112, 255), f_panel)
    for cname, ceff, cexp in COVER_ROWS:
        draw.text((48, y_l), cname, fill=(28, 24, 20, 255), font=f_th)
        draw.text((255, y_l), ceff, fill=(136, 46, 36, 255), font=f_td)
        draw.text((645, y_l + 1), cexp, fill=(64, 56, 48, 255), font=f_note)
        y_l += 34

    draw.line([(48, y_l + 4), (1204, y_l + 4)], fill=(120, 106, 88, 180), width=2)
    y_l += 14
    for ename, edesc in ENV_ROWS:
        draw.text((48, y_l), ename, fill=(54, 82, 112, 255), font=f_th)
        draw.text((310, y_l + 1), edesc, fill=(32, 28, 24, 255), font=f_note)
        y_l += 32

    y_l += 6
    draw.text((48, y_l), "地形与叠加：困难地形耗 2 移、险恶地形耗 3 移（重叠取最高/最不利）；环境取最不利一档并叠加掩体。", fill=(88, 72, 54, 255), font=f_note)
    draw.text((48, y_l + 26), "特技修正：【灵活射击姿态】环境减半（+10→+5/+20→+10）；【食尸鸟之瞳】无视环境加值（均不影响掩体）。", fill=(88, 72, 54, 255), font=f_note)

    # --- 右上：士气档位与濒死/创伤 ---
    y_r = draw_panel(draw, 1244, 114, width - 32, 745, "二、小队士气与濒死 / 创伤速查", (72, 102, 74, 255), f_panel)
    draw.text((1262, y_r), "士气档位（全队检定）", fill=(72, 102, 74, 255), font=f_th)
    draw.text((1525, y_r), "加值", fill=(72, 102, 74, 255), font=f_th)
    draw.text((1620, y_r), "剩余编制", fill=(72, 102, 74, 255), font=f_th)
    draw.text((1805, y_r), "打击检定难度", fill=(72, 102, 74, 255), font=f_th)
    y_m = y_r + 28
    for mname, mmod, mrem, mdiff in MORALE_ROWS:
        draw.text((1262, y_m), mname, fill=(28, 24, 20, 255), font=f_td)
        draw.text((1525, y_m), mmod, fill=(136, 46, 36, 255), font=f_th)
        draw.text((1620, y_m), mrem, fill=(48, 42, 36, 255), font=f_note)
        draw.text((1805, y_m), mdiff, fill=(54, 82, 112, 255), font=f_note)
        y_m += 31

    draw.line([(1262, y_m + 6), (width - 50, y_m + 6)], fill=(120, 106, 88, 180), width=2)
    y_p = y_m + 18
    draw.text((1262, y_p), "濒死与创伤：血归 0 进濒死（3回合）；每回合末 d%+体/意≥85 转昏迷，100 以 (体+意)/2 爬起；邻接普通45医疗救转昏迷。", fill=(32, 28, 24, 255), font=f_note)
    draw.text((1262, y_p + 26), "濒死中再挨伤减 1 回合、暴击直死；任务末士气回 1 档（击杀敌指挥或救濒死可翻盘升1档）。", fill=(48, 42, 36, 255), font=f_note)
    draw.text((1262, y_p + 52), "生命值＜20% 且挨致死伤：翻面记 d24 创伤（跨任务保留）；精神类仅5种：困惑/恐慌/恐惧/精神震荡/犹豫。", fill=(136, 46, 36, 255), font=f_note)

    # --- 下半区：高频状态速查（2 列 × 6 行） ---
    y_s = draw_panel(
        draw,
        32,
        763,
        width - 32,
        height - 26,
        "三、高频状态速查（持续回合：每过完施加者回合 −1；施加者不在场则轮次初结算）",
        (136, 46, 36, 255),
        f_panel,
    )

    col_w = (width - 96) // 2
    row_h = 104
    for idx, (st_name, st_desc) in enumerate(STATUS_CARDS):
        c = idx % 2
        r = idx // 2
        bx0 = 48 + c * (col_w + 16)
        by0 = y_s + r * row_h
        bx1 = bx0 + col_w
        by1 = by0 + row_h - 8

        draw.rounded_rectangle([bx0, by0, bx1, by1], radius=8, fill=(248, 242, 228, 235), outline=(145, 128, 106, 170), width=1)
        draw.text((bx0 + 14, by0 + 10), f"【{st_name}】", fill=(136, 46, 36, 255), font=f_th)
        draw.text((bx0 + 14, by0 + 40), st_desc, fill=(30, 26, 22, 255), font=f_td)

    canvas.convert("RGB").save(output_path, quality=95)
    print(f"战术速查卡生成完成：{output_path.resolve()}")


if __name__ == "__main__":
    d = Path(__file__).resolve().parents[1] / "_交换" / "out" / "美术素材_战术速查"
    d.mkdir(parents=True, exist_ok=True)
    render_tactical_cheatsheet(d / "tactical_combat_cheatsheet.jpg")
