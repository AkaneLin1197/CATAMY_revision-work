#!/usr/bin/env python3
"""载具交战速查卡生成器（GM 帷幕参考）。

来源：Gemini 2026-12-08 方案稿；本机管理员实测跑通后入库，视觉逻辑未改动。
依赖：Pillow（DSH 自带运行时已含）。
用法：
    "C:/Users/huawei/.dsh/dsh-runtimes/dsh-next-primary-runtime/dependencies/python/python.exe" _tools/gen_vehicle_cheatsheet.py
产物：_交换/out/美术素材_载具速查/（派生物，.gitignore 已挡，只留本地）
改造说明见 _交换/美术素材_使用说明.md。
"""
import os
import random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont


ARMOR_TIERS = [
    ("非作战车辆", "5–15*", "减伤 2", "×0.5", "自行车/摩托/非指挥军官车/医疗车/宣传车"),
    ("作战车辆", "12–30*", "减伤 5", "×0.8", "3T/2.5T卡车/220·221系/半履带/HGT.750C/装甲一号"),
    ("装甲车辆", "30–50", "减伤 9", "×1.0", "长刀 / 匕首雨 / 长枪"),
    ("重装甲车辆", "70–170", "减伤 15", "×2.0", "焚化 / 征服 / 毁灭 / 典范 / 撞角 / 高塔"),
    ("超重装甲车辆", "180–200", "减伤 20", "×4.0", "军团"),
]

MOVE_FIRE = [
    ("未移动", "±0"),
    ("≤ 一半移动力", "−10"),
    ("＞ 一半移动力", "−20"),
    ("全速冲刺", "−30（禁架稳武器：重机枪/炮）"),
]

MOVE_EVADE = [
    ("静止", "闪避值 60（基础）"),
    ("≤ 一半移动力", "闪避值 70"),
    ("＞ 一半移动力", "闪避值 80"),
]

DAMAGE_TABLE = [
    ("01–30", "外部附件", "天线/车灯/护板损毁；侦察检定劣势", "normal"),
    ("31–50", "武器损坏", "随机武器（主武器优先）卡壳/失效；整回合动作+操作检定（困难60）修复", "normal"),
    ("51–65", "机动受损", "履带断/胎漏气/转向卡死；移动力减半，驾驶检定劣势", "normal"),
    ("66–80", "动力损伤", "发动机冒烟/功率降；移动力25%，每回合初掷d%≤30熄火停移", "warn"),
    ("81–90", "观察瘫痪", "潜望镜/观测窗损毁；车内乘员所有攻击检定劣势", "warn"),
    ("91–95", "乘员舱击穿", "随机1名乘员直接承受本次攻击伤害，无视载具减伤", "danger"),
    ("96–100", "弹药殉爆", "车内爆炸，全乘员受范围伤害（GM裁定），载具立即瘫痪并燃烧", "critical"),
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


def draw_panel(draw: ImageDraw.ImageDraw, x0: int, y0: int, x1: int, y1: int, title: str, accent: tuple[int, int, int, int], f_title: ImageFont.ImageFont) -> int:
    draw.rounded_rectangle([x0, y0, x1, y1], radius=12, fill=(248, 242, 228, 245), outline=(64, 54, 44, 225), width=2)
    draw.rounded_rectangle([x0, y0, x1, y0 + 46], radius=12, fill=accent)
    draw.rectangle([x0, y0 + 24, x1, y0 + 46], fill=accent)
    draw.text((x0 + 18, y0 + 9), title, fill=(250, 246, 238, 255), font=f_title)
    return y0 + 58


def render_cheatsheet(output_path: Path, width: int = 2400, height: int = 1600) -> None:
    rng = random.Random(1928)
    canvas = Image.new("RGBA", (width, height), (235, 226, 206, 255))

    # 复古纸张颗粒
    grain = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    g_draw = ImageDraw.Draw(grain)
    for _ in range(3600):
        px, py = rng.randint(0, width), rng.randint(0, height)
        rad = rng.randint(2, 12)
        g_draw.ellipse([px - rad, py - rad, px + rad, py + rad], fill=(150, 132, 104, 12))
    grain = grain.filter(ImageFilter.GaussianBlur(radius=2))
    canvas = Image.alpha_composite(canvas, grain)

    draw = ImageDraw.Draw(canvas)
    f_banner = load_font(34)
    f_sub = load_font(18)
    f_panel = load_font(22)
    f_th = load_font(18)
    f_td = load_font(17)
    f_note = load_font(16)

    # 顶部军工横幅
    draw.rectangle([32, 28, width - 32, 102], fill=(42, 38, 34, 255), outline=(185, 145, 52, 255), width=3)
    draw.text((54, 38), "《诺森苔原战地手册》载具交战速查卡（GM 帷幕参考）", fill=(246, 224, 152, 255), font=f_banner)
    draw.text((54, 76), "实际扣结构值 = 伤害 − max(0, 减伤 − 穿甲) ｜ 减伤只管伤害，特殊效果（瘫痪/燃烧/震撼/断履带）命中即生效", fill=(224, 216, 198, 255), font=f_sub)

    # --- 左上：五档分档与减伤/撞击系数 ---
    y_t = draw_panel(draw, 32, 120, 1220, 650, "一、载具分档、减伤与撞击系数", (54, 82, 112, 255), f_panel)
    cols_x = [48, 235, 365, 480, 580]
    headers = ["档位", "结构值*", "减伤", "撞击系数", "代表载具 / 备注"]
    for hx, htxt in zip(cols_x, headers):
        draw.text((hx, y_t), htxt, fill=(54, 82, 112, 255), font=f_th)
    y_t += 30
    draw.line([(48, y_t), (1204, y_t)], fill=(120, 106, 88, 180), width=2)
    y_t += 10

    for idx, (tier, hp, dr, ram_k, rep) in enumerate(ARMOR_TIERS):
        if idx % 2 == 1:
            draw.rectangle([44, y_t - 4, 1208, y_t + 46], fill=(238, 230, 212, 200))
        draw.text((cols_x[0], y_t + 8), tier, fill=(28, 24, 20, 255), font=f_td)
        draw.text((cols_x[1], y_t + 8), hp, fill=(48, 42, 36, 255), font=f_td)
        draw.text((cols_x[2], y_t + 8), dr, fill=(136, 46, 36, 255), font=f_th)
        draw.text((cols_x[3], y_t + 8), ram_k, fill=(54, 82, 112, 255), font=f_th)
        draw.text((cols_x[4], y_t + 8), rep, fill=(64, 56, 48, 255), font=f_note)
        y_t += 54

    draw.text((48, 616), "*档位按用途与装甲判定，结构值区间供参考；撞击值 = 结构值 × 撞击系数（四舍五入）。正面含前+左右两侧。", fill=(102, 86, 68, 255), font=f_note)

    # --- 右上：移动与射击双表 + 碾压与对撞 ---
    y_r = draw_panel(draw, 1244, 120, width - 32, 650, "二、移动射击双表、碾压与对撞", (72, 102, 74, 255), f_panel)

    # 甲表
    draw.text((1262, y_r), "【甲表】载具移动中开火（武器攻击修正）", fill=(72, 102, 74, 255), font=f_th)
    y_mf = y_r + 28
    for cond, mod in MOVE_FIRE:
        draw.text((1272, y_mf), f"• {cond}：", fill=(32, 28, 24, 255), font=f_td)
        draw.text((1445, y_mf), mod, fill=(136, 46, 36, 255), font=f_td)
        y_mf += 26

    # 乙表
    draw.text((1810, y_r), "【乙表】载具移动中被射（闪避目标值）", fill=(72, 102, 74, 255), font=f_th)
    y_me = y_r + 28
    for cond, ev in MOVE_EVADE:
        draw.text((1820, y_me), f"• {cond}：", fill=(32, 28, 24, 255), font=f_td)
        draw.text((1990, y_me), ev, fill=(54, 82, 112, 255), font=f_td)
        y_me += 26

    draw.line([(1262, y_r + 140), (width - 50, y_r + 140)], fill=(120, 106, 88, 180), width=2)

    # 碾压与对撞
    y_c = y_r + 154
    draw.text((1262, y_c), "【碾压】仅作战车辆及以上可碾压（伤害 = 结构值 × 2 × 速度系数[0.5/1/1.5/2]）", fill=(32, 28, 24, 255), font=f_td)
    draw.text((1276, y_c + 28), "步兵二选一：躲开（运动检定 困难60，成功零伤脱离）｜ 对抗（体格检定 普通45，成功减半）", fill=(64, 56, 48, 255), font=f_note)

    y_c += 72
    draw.text((1262, y_c), "【对撞】双方各掷 d% + 近战对抗；各受对方撞击值伤害，掷赢方所受伤害减半", fill=(32, 28, 24, 255), font=f_td)
    draw.text((1276, y_c + 28), "近战攻击与骑兵冲锋对载具无效（马死车不损）；打小目标目标值 +20（长枪为 +40）", fill=(136, 46, 36, 255), font=f_note)

    # --- 下半区：1d100 部件损坏表 ---
    y_d = draw_panel(
        draw,
        32,
        672,
        width - 32,
        height - 28,
        "三、1d100 部件损坏表（触发：结构值首降≤50% / 暴击100 / 碰撞或爆炸伤害）",
        (136, 46, 36, 255),
        f_panel,
    )

    row_colors = {
        "normal": (248, 242, 228, 220),
        "warn": (247, 232, 192, 235),
        "danger": (245, 208, 196, 240),
        "critical": (228, 152, 146, 245),
    }
    text_colors = {
        "normal": (30, 26, 22, 255),
        "warn": (68, 44, 12, 255),
        "danger": (118, 26, 22, 255),
        "critical": (82, 10, 10, 255),
    }

    draw.text((54, y_d), "d100", fill=(136, 46, 36, 255), font=f_th)
    draw.text((175, y_d), "损坏部位", fill=(136, 46, 36, 255), font=f_th)
    draw.text((370, y_d), "战术效果与结算说明", fill=(136, 46, 36, 255), font=f_th)
    y_d += 32

    for roll, part, eff, level in DAMAGE_TABLE:
        draw.rounded_rectangle([48, y_d, width - 48, y_d + 98], radius=8, fill=row_colors[level], outline=(140, 124, 104, 150), width=1)
        tc = text_colors[level]
        draw.text((64, y_d + 35), roll, fill=tc, font=f_th)
        draw.text((175, y_d + 35), part, fill=tc, font=f_th)
        draw.text((370, y_d + 36), eff, fill=tc, font=f_td)
        y_d += 108

    canvas.convert("RGB").save(output_path, quality=95)
    print(f"载具速查卡生成完成：{output_path.resolve()}")


if __name__ == "__main__":
    d = Path(__file__).resolve().parents[1] / "_交换" / "out" / "美术素材_载具速查"
    d.mkdir(parents=True, exist_ok=True)
    render_cheatsheet(d / "vehicle_combat_cheatsheet.jpg")
