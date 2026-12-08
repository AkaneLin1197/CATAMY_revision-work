#!/usr/bin/env python3
"""玩家战术行动速查卡生成器。

来源：Gemini 2026-12-08 方案稿；本机管理员实测跑通后入库，视觉逻辑未改动。
依赖：Pillow（DSH 自带运行时已含）。
用法：
    "C:/Users/huawei/.dsh/dsh-runtimes/dsh-next-primary-runtime/dependencies/python/python.exe" _tools/gen_player_cheatsheet.py
产物：_交换/out/美术素材_战术速查_玩家/（派生物，.gitignore 已挡，只留本地）
改造说明见 _交换/美术素材_使用说明.md。
"""
import os
import random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont


COVER_SUMMARY = [
    ("开阔地", "目标值 −10", "无遮蔽平地/街面"),
    ("一型掩体", "目标值 +15", "弹坑、洼地、窗框、低土堆、草丛"),
    ("二型掩体", "目标值 +30", "沙袋墙、矮墙、战壕、载具侧面、室内"),
    ("三型掩体", "目标值 +50｜仅裸骰 96–100 命中", "坚固工事射击孔、坦克内（“无视掩体”不破此限制）"),
]

MORALE_PLAYER = [
    ("0 战意非常", "+10", "士气高昂，全队检定加值"),
    ("1 坚定（默认）", "±0", "常规作战状态"),
    ("2 动摇", "−10", "受挫，注意控制风险"),
    ("3 低落", "−20", "全员检定承压"),
    ("4 恐慌", "−30", "高危状态，优先稳住阵脚"),
    ("5 军心涣散", "−40", "玩家仍可自行决定进退（NPC 溃散）"),
]

PLAYER_STATUS = [
    ("震撼", "下回合不能攻击；1回合后自动结束（【精神注入】可解）"),
    ("晕厥", "昏迷无法行动；队友做医疗检定（困难60）可唤醒"),
    ("失明 / 目眩", "失明：视觉行动不能、侦察自败、远程劣势；目眩：远程/侦察劣势"),
    ("困惑", "行为混乱，可能打错目标；1回合后结束或意志检定提前结束"),
    ("恐慌 / 恐惧", "恐慌：难做复杂动作；恐惧：属性降/受限；远离源或意志检定解除"),
    ("燃烧", "每回合初受 4 点火伤；移动动作 + 体格检定（困难60）扑灭，或入水熄灭"),
    ("恶毒燃烧", "常规扑打与浸水无效；需化学灭火器或【ICP-Q4“净化者”消毒喷剂】"),
    ("伊钠毒素", "每回合失 2 生命；累计 6 点永久降 2 生命上限；离毒雾停伤，极难70医疗缓上限"),
    ("伤残", "相关行动受罚；战场急救（困难60）去劣势，移动惩罚需后方医院"),
    ("倒地", "近战打你优势、你远程劣势；耗移动动作起身（主动“卧倒”非倒地）"),
    ("纠缠", "被铁丝网/绳索束缚，移动受限或不能移；整回合动作+搏斗/特战（困难60）或剪线钳"),
    ("精神震荡", "全检定 −30（−6等级）；3回合后消退（精神类仅5种：困惑/恐慌/恐惧/震荡/犹豫）"),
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


def render_player_cheatsheet(output_path: Path, width: int = 2400, height: int = 1600) -> None:
    rng = random.Random(1934)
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
    draw.rectangle([32, 26, width - 32, 98], fill=(44, 58, 46, 255), outline=(185, 145, 52, 255), width=3)
    draw.text((54, 35), "《诺森苔原战地手册》玩家战术行动速查卡", fill=(246, 224, 152, 255), font=f_banner)
    draw.text((54, 73), "桌面随身参考 ｜ 优势取高、劣势取低 ｜ 掩体 + 环境可叠加（环境取最不利一档，同类不叠加）", fill=(224, 228, 220, 255), font=f_sub)

    # --- 左上：掩体、环境与地形 ---
    y_l = draw_panel(draw, 32, 114, 1220, 745, "一、掩体、环境遮蔽与地形移动", (54, 82, 112, 255), f_panel)
    for cname, ceff, cexp in COVER_SUMMARY:
        draw.text((48, y_l), cname, fill=(28, 24, 20, 255), font=f_th)
        draw.text((215, y_l), ceff, fill=(136, 46, 36, 255), font=f_td)
        draw.text((615, y_l + 1), cexp, fill=(64, 56, 48, 255), font=f_note)
        y_l += 34

    draw.line([(48, y_l + 4), (1204, y_l + 4)], fill=(120, 106, 88, 180), width=2)
    y_l += 14
    draw.text((48, y_l), "• 环境遮蔽：轻度 +10（晴朗/逆光/雪反光、小雨/薄雾/小雪/黄昏、大风、火焰/扬尘）", fill=(32, 28, 24, 255), font=f_note)
    draw.text((48, y_l + 26), "• 重度遮蔽：+20（大雨/浓雾/暴雪/深夜、强风/暴风、烟幕）；【灵活射击姿态】减半、【食尸鸟之瞳】无视", fill=(32, 28, 24, 255), font=f_note)
    draw.text((48, y_l + 56), "• 地形移动：困难地形 2 移（草丛/沼泽/铁丝网/毒雾/浅水）、险恶地形 3 移（深雪/流沙/深水），重叠取最高", fill=(54, 82, 112, 255), font=f_note)
    draw.text((48, y_l + 82), "• 卧倒 vs 倒地：主动“卧倒”是姿势选择，不直接加减值；被打倒地近战吃优势、远程吃劣势，移动动作起身", fill=(88, 72, 54, 255), font=f_note)

    # --- 右上：士气档位与濒死/创伤 ---
    y_r = draw_panel(draw, 1244, 114, width - 32, 745, "二、全队士气档位与濒死 / 创伤保命", (72, 102, 74, 255), f_panel)
    for mname, mmod, mdesc in MORALE_PLAYER:
        draw.text((1262, y_r), mname, fill=(28, 24, 20, 255), font=f_td)
        draw.text((1485, y_r), mmod, fill=(136, 46, 36, 255), font=f_th)
        draw.text((1585, y_r + 1), mdesc, fill=(64, 56, 48, 255), font=f_note)
        y_r += 32

    draw.line([(1262, y_r + 4), (width - 50, y_r + 4)], fill=(120, 106, 88, 180), width=2)
    y_p = y_r + 14
    draw.text((1262, y_p), "• 濒死（3回合）：每回合末掷 d%+体格或意志，≥85 脱险转昏迷；掷出 100 以 (体+意)/2 爬起。", fill=(32, 28, 24, 255), font=f_note)
    draw.text((1262, y_p + 25), "• 队友急救：邻接友军耗标准动作做医疗检定（普通 45）可救转昏迷；濒死再挨伤减 1 回合、暴击直死。", fill=(32, 28, 24, 255), font=f_note)
    draw.text((1262, y_p + 50), "• 创伤翻面：生命值低于 20% 且挨致死伤时，角色卡翻面自选 1 条 d24 创伤（跨任务保留）。", fill=(136, 46, 36, 255), font=f_note)

    # --- 下半区：高频状态速查（2 列 × 6 行） ---
    y_s = draw_panel(
        draw,
        32,
        763,
        width - 32,
        height - 26,
        "三、高频状态与自救速查（持续状态：每过完施加者回合 −1；施加者不在场则轮次初结算）",
        (136, 46, 36, 255),
        f_panel,
    )

    col_w = (width - 96) // 2
    row_h = 104
    for idx, (st_name, st_desc) in enumerate(PLAYER_STATUS):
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
    print(f"玩家战术速查卡生成完成：{output_path.resolve()}")


if __name__ == "__main__":
    d = Path(__file__).resolve().parents[1] / "_交换" / "out" / "美术素材_战术速查_玩家"
    d.mkdir(parents=True, exist_ok=True)
    render_player_cheatsheet(d / "player_tactical_cheatsheet.jpg")
