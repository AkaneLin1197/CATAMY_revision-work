#!/usr/bin/env python3
"""载具与小队共用状态卡（可手填）生成器。

来源：Gemini 2026-12-08 方案稿；本机管理员实测跑通后入库，视觉逻辑未改动。
依赖：Pillow（DSH 自带运行时已含）。
用法：
    "C:/Users/huawei/.dsh/dsh-runtimes/dsh-next-primary-runtime/dependencies/python/python.exe" _tools/gen_squad_status_card.py
产物：_交换/out/美术素材_状态卡/（派生物，.gitignore 已挡，只留本地）
改造说明见 _交换/美术素材_使用说明.md。
"""
import os
import random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont


MORALE_LEVELS = [
    ("0 战意非常", "+10"),
    ("1 坚定", "±0"),
    ("2 动摇", "−10"),
    ("3 低落", "−20"),
    ("4 恐慌", "−30"),
    ("5 军心涣散", "−40"),
]

SUPPLY_LEVELS = [
    ("充裕 (Full)", "弹药/消耗品战前自动补满"),
    ("紧缺 (Strained)", "断补1–3天/前线：按携带上限算，战后不自回血"),
    ("枯竭 (Depleted)", "断补第4天起：每晚体/意检定，失利损1血/减益，缺油停摆"),
]

PART_DAMAGE_BOXES = [
    "外部附件(侦察劣势)",
    "武器损坏(主武优先)",
    "机动受损(移力减半)",
    "动力损伤(移力25%/熄火)",
    "观察瘫痪(乘员攻劣势)",
    "乘员舱击穿(无视减伤)",
    "弹药殉爆(瘫痪+燃烧)",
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


def draw_fill_line(draw: ImageDraw.ImageDraw, x0: int, y: int, x1: int, label: str, f_lbl: ImageFont.ImageFont) -> None:
    draw.text((x0, y), label, fill=(48, 40, 32, 255), font=f_lbl)
    lw = draw.textbbox((0, 0), label, font=f_lbl)[2]
    draw.line([(x0 + lw + 6, y + 22), (x1, y + 22)], fill=(125, 110, 90, 200), width=2)


def render_squad_vehicle_card(output_path: Path, width: int = 2400, height: int = 1600) -> None:
    rng = random.Random(1936)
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
    draw.text((54, 35), "《诺森苔原战地手册》载具与小队共用状态卡", fill=(246, 224, 152, 255), font=f_banner)
    draw.text((54, 73), "车组编制 / 模块挂载 / 结构与装填记录 ｜ 全队共用士气与战役补给记账（支持打印手填或塑封白板笔）", fill=(224, 216, 198, 255), font=f_sub)

    # --- 左半区：载具档案与战况记录 ---
    y_l = draw_panel(draw, 32, 114, 1250, height - 26, "一、载具状态、乘员与模块化装配", (54, 82, 112, 255), f_panel)

    draw_fill_line(draw, 52, y_l, 820, "载具型号/名称：", f_th)
    draw_fill_line(draw, 845, y_l, 1228, "索引号(如V-A05)：", f_th)
    y_l += 42

    draw_fill_line(draw, 52, y_l, 430, "装甲档位：", f_th)
    draw_fill_line(draw, 450, y_l, 650, "减伤：", f_th)
    draw_fill_line(draw, 670, y_l, 895, "撞击值：", f_th)
    draw_fill_line(draw, 915, y_l, 1228, "协同掩体：", f_th)
    y_l += 44

    # 结构值与装填格
    draw.rounded_rectangle([52, y_l, 625, y_l + 96], radius=8, fill=(240, 232, 214, 255), outline=(110, 96, 78, 200), width=2)
    draw.text((68, y_l + 10), "当前结构值 / 最大结构值", fill=(54, 82, 112, 255), font=f_th)
    draw.text((68, y_l + 44), "现值：________ / 上限：________  （归0瘫痪，未必爆炸）", fill=(28, 24, 20, 255), font=f_td)

    draw.rounded_rectangle([645, y_l, 1228, y_l + 96], radius=8, fill=(240, 232, 214, 255), outline=(110, 96, 78, 200), width=2)
    draw.text((662, y_l + 10), "武器装填 / 冷却回合记录", fill=(136, 46, 36, 255), font=f_th)
    draw.text((662, y_l + 44), "主武/机枪连射计数：□ □ □  ｜  装填剩余回合：______", fill=(28, 24, 20, 255), font=f_td)
    y_l += 114

    # 乘员与外挂步兵
    draw.text((52, y_l), "【车内乘员分工】（缺1人则对应武器无法开火）", fill=(54, 82, 112, 255), font=f_th)
    y_l += 30
    for r in range(2):
        draw_fill_line(draw, 52, y_l, 625, f"席位 {r*2+1}：", f_td)
        draw_fill_line(draw, 645, y_l, 1228, f"席位 {r*2+2}：", f_td)
        y_l += 36

    draw_fill_line(draw, 52, y_l, 1228, "【外挂步兵 / 载员】（车外射击吃全额伤害；载员射击孔按车内掩体）：", f_td)
    y_l += 44

    # 模块化装配
    draw.text((52, y_l), "【已装配模块】（补给点更换约1小时；战斗中不可更换）", fill=(72, 102, 74, 255), font=f_th)
    y_l += 30
    for m_idx in range(3):
        draw_fill_line(draw, 52, y_l, 1228, f"模块槽 {m_idx+1}（普通/负面/稀有）：", f_td)
        y_l += 36

    y_l += 6
    # 部件损坏勾选项
    draw.text((52, y_l), "【已发生部件损坏标记】（跨战斗保留，需应急维修或后方大修）", fill=(136, 46, 36, 255), font=f_th)
    y_l += 30
    for idx, p_label in enumerate(PART_DAMAGE_BOXES):
        c = idx % 2
        r = idx // 2
        bx = 52 + c * 595
        by = y_l + r * 34
        draw.rectangle([bx, by + 3, bx + 18, by + 21], outline=(136, 46, 36, 255), width=2)
        draw.text((bx + 26, by + 1), p_label, fill=(32, 28, 24, 255), font=f_note)

    # --- 右上：小队共用士气与战役补给 ---
    y_ru = draw_panel(draw, 1274, 114, width - 32, 960, "二、小队共用士气与战役补给状态", (72, 102, 74, 255), f_panel)

    draw.text((1294, y_ru), "【当前小队士气档位】（全队共用；任务结束回“1 坚定”）", fill=(72, 102, 74, 255), font=f_th)
    y_ru += 30
    for idx, (m_name, m_mod) in enumerate(MORALE_LEVELS):
        c = idx % 2
        r = idx // 2
        mx = 1294 + c * 535
        my = y_ru + r * 36
        draw.ellipse([mx, my + 2, mx + 20, my + 22], outline=(72, 102, 74, 255), width=2)
        draw.text((mx + 28, my), f"{m_name}  ({m_mod})", fill=(28, 24, 20, 255), font=f_td)
    y_ru += 118

    draw.line([(1294, y_ru), (width - 52, y_ru)], fill=(120, 106, 88, 180), width=2)
    y_ru += 14
    draw.text((1294, y_ru), "【当前战役补给档位】（每日夜间结算）", fill=(112, 66, 44, 255), font=f_th)
    y_ru += 30
    for s_name, s_desc in SUPPLY_LEVELS:
        draw.ellipse([1294, y_ru + 3, 1314, y_ru + 23], outline=(112, 66, 44, 255), width=2)
        draw.text((1324, y_ru), f"{s_name}：", fill=(28, 24, 20, 255), font=f_th)
        draw.text((1475, y_ru + 1), s_desc, fill=(64, 56, 48, 255), font=f_note)
        y_ru += 36

    y_ru += 8
    draw_fill_line(draw, 1294, y_ru, 1820, "当前据点/路线：", f_td)
    draw_fill_line(draw, 1845, y_ru, width - 52, "今日剩余 SP：", f_td)
    y_ru += 40
    draw_fill_line(draw, 1294, y_ru, 1820, "断补累计天数：", f_td)
    draw_fill_line(draw, 1845, y_ru, width - 52, "补给点数/战利品：", f_td)
    y_ru += 44
    draw_fill_line(draw, 1294, y_ru, width - 52, "当前任务目标 / 备注：", f_td)

    # --- 右下：车组交战速记 ---
    y_rd = draw_panel(draw, 1274, 982, width - 32, height - 26, "三、车组移动开火与模块随手提醒", (136, 46, 36, 255), f_panel)
    draw.text((1294, y_rd), "• 移动开火：未移 ±0 ｜ ≤半移 −10 ｜ ＞半移 −20 ｜ 全速冲刺 −30（禁架稳重机枪/炮）", fill=(32, 28, 24, 255), font=f_note)
    draw.text((1294, y_rd + 28), "• 移动被射闪避值：静止 60 ｜ ≤半移 70 ｜ ＞半移 80  • 命中：d%+武器基础+炮手重武器加值", fill=(32, 28, 24, 255), font=f_note)
    draw.text((1294, y_rd + 56), "• 打小目标：目标值 +20（长枪 +40） ｜ 近战与骑兵冲锋对载具无效（马死车不损）", fill=(136, 46, 36, 255), font=f_note)
    draw.text((1294, y_rd + 84), "• 牵引 vs 绞盘：牵引接上带走（移力减半）；救援绞盘车不动拉8格内瘫痪车/困员（拉车整回合）", fill=(54, 82, 112, 255), font=f_note)
    draw.text((1294, y_rd + 112), "• 负面土办法：外挂油桶(96–100伤损再−10)｜低矮轮廓(被射+10)｜封闭战斗室(防毒但舱穿+5)", fill=(72, 102, 74, 255), font=f_note)

    canvas.convert("RGB").save(output_path, quality=95)
    print(f"载具与小队状态卡生成完成：{output_path.resolve()}")


out_dir = Path(__file__).resolve().parents[1] / "_交换" / "out" / "美术素材_状态卡"
out_dir.mkdir(parents=True, exist_ok=True)
render_squad_vehicle_card(out_dir / "squad_vehicle_status_card.jpg")
