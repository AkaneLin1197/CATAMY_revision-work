#!/usr/bin/env python3
"""战役行军与补给速查卡生成器。

来源：Gemini 2026-12-08 方案稿；本机管理员实测跑通后入库，视觉逻辑未改动。
依赖：Pillow（DSH 自带运行时已含）。
用法：
    "C:/Users/huawei/.dsh/dsh-runtimes/dsh-next-primary-runtime/dependencies/python/python.exe" _tools/gen_campaign_cheatsheet.py
产物：_交换/out/美术素材_战役速查/（派生物，.gitignore 已挡，只留本地）
改造说明见 _交换/美术素材_使用说明.md。
"""
import os
import random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont


ROUTE_TIERS = [
    ("一等铁路干线", "0.5 SP", "须铁路枢纽登车；受损降级为二等公路", "完全畅通（最高优）"),
    ("二等硬质公路", "1.0 SP", "轮式/半履带/骑兵适用（大北方公路）", "畅通（每50km兵站）"),
    ("三等泥泞/荒野", "1.5 SP", "重卡需驾驶检定，失利多耗0.5 SP", "受限（轻装/骑兵）"),
    ("无路险境/禁区", "2.0 SP", "仅步兵/骑兵/全地形半履带；重卡禁行", "完全断绝"),
]

SUPPLY_TIERS = [
    (
        "充裕 (Full)",
        "补给线畅通据点",
        "重武器弹药、手榴弹、医疗包与常规口粮在每场战术战斗开始前自动补满。",
        "good",
    ),
    (
        "紧缺 (Strained)",
        "断补第 1–3 天 / 前沿交战区",
        "弹药与消耗品按随身携带上限严格计算，无法免费补充；每场战斗后不自动回复生命值。",
        "warn",
    ),
    (
        "枯竭 (Depleted)",
        "断补第 4 天起",
        "每日夜间全队须做体格/意志检定，失败者损1点生命值或获虚弱/严寒减益；载具缺油停摆，战马多耗草料。",
        "danger",
    ),
]

NODE_STATES = [
    ("帝国稳控", "可安全休整、招募补充兵、使用医院/工坊，并在军需处兑换补给点数。", (42, 68, 96, 255)),
    ("动荡/渗透", "休整正常，但每日夜间须投事件表（宪兵盘查、伊萨间谍、罢工或黑市冲突）。", (196, 134, 28, 255)),
    ("交战前线", "抵达即触发战术遭遇战或防御任务，无法直接进行完整休整。", (158, 28, 28, 255)),
    ("敌占/陷落", "常规路线禁入；仅侦察、猎兵或【无声无息】精锐小队可尝试潜行渗透。", (92, 42, 128, 255)),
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
    draw.rounded_rectangle([x0, y0, x1, y0 + 46], radius=12, fill=accent)
    draw.rectangle([x0, y0 + 24, x1, y0 + 46], fill=accent)
    draw.text((x0 + 18, y0 + 9), title, fill=(250, 246, 238, 255), font=f_title)
    return y0 + 58


def render_campaign_cheatsheet(output_path: Path, width: int = 2400, height: int = 1600) -> None:
    rng = random.Random(1930)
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
    f_panel = load_font(22)
    f_th = load_font(18)
    f_td = load_font(17)
    f_note = load_font(16)

    # 顶部横幅
    draw.rectangle([32, 28, width - 32, 102], fill=(42, 38, 34, 255), outline=(185, 145, 52, 255), width=3)
    draw.text((54, 38), "《诺森苔原战地手册》战役行军与补给速查卡", fill=(246, 224, 152, 255), font=f_banner)
    draw.text((54, 76), "时间单位：战役日（日间推进 / 夜间结算）｜ 每日 2 SP ｜ 接敌切入六角格战术地图，战果回写战略层", fill=(224, 216, 198, 255), font=f_sub)

    # --- 左上：交通线 SP 消耗 ---
    y_l = draw_panel(draw, 32, 120, 1220, 740, "一、交通线等级与 SP 消耗", (54, 82, 112, 255), f_panel)
    cols = [48, 240, 355, 765, 1015]
    headers = ["路线类型", "消耗", "载具与行军要求", "补给线传导"]
    for hx, htxt in zip(cols[:4], headers):
        draw.text((hx, y_l), htxt, fill=(54, 82, 112, 255), font=f_th)
    y_l += 30
    draw.line([(48, y_l), (1204, y_l)], fill=(120, 106, 88, 180), width=2)
    y_l += 10

    for idx, (rname, sp, req, sup) in enumerate(ROUTE_TIERS):
        if idx % 2 == 1:
            draw.rectangle([44, y_l - 4, 1208, y_l + 56], fill=(238, 230, 212, 200))
        draw.text((cols[0], y_l + 12), rname, fill=(28, 24, 20, 255), font=f_td)
        draw.text((cols[1], y_l + 12), sp, fill=(136, 46, 36, 255), font=f_th)
        draw.text((cols[2], y_l + 12), req, fill=(48, 42, 36, 255), font=f_note)
        draw.text((cols[3], y_l + 12), sup, fill=(54, 82, 112, 255), font=f_note)
        y_l += 64

    draw.text((48, 668), "• 骑兵/【苔原向导】：三等道与无路险境 SP −0.5（最低 1 SP）  • 急行军：每日透支 +1 SP，次日全队检定 −10（休整1日恢复）", fill=(92, 76, 58, 255), font=f_note)
    draw.text((48, 698), "• 支援半径：炮兵/列车炮仅在距友军炮阵或完整铁路线 1 个相邻节点内可直呼，超距改飞艇支援或失效", fill=(92, 76, 58, 255), font=f_note)

    # --- 右上：三档补给状态 ---
    y_r = draw_panel(draw, 1244, 120, width - 32, 740, "二、三档补给状态（夜间结算）", (72, 102, 74, 255), f_panel)
    box_colors = {
        "good": (228, 240, 224, 240),
        "warn": (247, 232, 192, 240),
        "danger": (245, 206, 196, 245),
    }
    title_colors = {
        "good": (42, 84, 48, 255),
        "warn": (118, 72, 14, 255),
        "danger": (136, 28, 24, 255),
    }
    for sname, cond, desc, lvl in SUPPLY_TIERS:
        draw.rounded_rectangle([1262, y_r, width - 50, y_r + 146], radius=8, fill=box_colors[lvl], outline=(135, 120, 100, 160), width=1)
        draw.text((1280, y_r + 10), f"{sname}   ——   {cond}", fill=title_colors[lvl], font=f_th)
        draw.text((1280, y_r + 44), desc, fill=(32, 28, 24, 255), font=f_td)
        y_r += 160

    # --- 左下：四类节点状态与战术切入 ---
    y_bl = draw_panel(draw, 32, 762, 1220, height - 28, "三、节点控制状态与战术切入流程", (112, 66, 44, 255), f_panel)
    for nname, ndesc, ncol in NODE_STATES:
        draw.ellipse([54, y_bl + 6, 74, y_bl + 26], fill=ncol, outline=(32, 28, 24, 255), width=2)
        draw.text((88, y_bl + 4), nname, fill=ncol, font=f_th)
        draw.text((215, y_bl + 5), ndesc, fill=(32, 28, 24, 255), font=f_note)
        y_bl += 56

    draw.line([(48, y_bl + 4), (1204, y_bl + 4)], fill=(120, 106, 88, 180), width=2)
    draw.text((54, y_bl + 16), "切入六角格四步法：① 选地图与环境 → ② 继承补给/疲劳/伏击/支援状态 → ③ 六角格交火 → ④ 战果回写战略层", fill=(42, 36, 30, 255), font=f_note)

    # --- 右下：6 格战区危机钟 ---
    y_br = draw_panel(draw, 1244, 762, width - 32, height - 28, "四、6 格“战区危机钟”（GM 宏观局势推进器）", (136, 46, 36, 255), f_panel)
    draw.text((1266, y_br + 6), "触发推进：拖延时间、交战区撤退、放任动荡节点恶化（+1 格/次）；完成关键战略任务可回退 1–2 格。", fill=(48, 42, 36, 255), font=f_note)

    # 绘制 6 格进度钟槽位
    seg_y0 = y_br + 48
    seg_y1 = seg_y0 + 78
    total_w = (width - 64) - 1266
    seg_w = total_w // 6
    for i in range(6):
        sx0 = 1266 + i * seg_w
        sx1 = sx0 + seg_w - 10
        fill_c = (242, 224, 180, 245) if i < 3 else (244, 198, 188, 245)
        draw.rounded_rectangle([sx0, seg_y0, sx1, seg_y1], radius=8, fill=fill_c, outline=(110, 42, 36, 230), width=2)
        draw.text((sx0 + 14, seg_y0 + 26), f"第 {i + 1} 格", fill=(42, 26, 22, 255), font=f_th)

    draw.text((1266, seg_y1 + 18), "• 满 3 格（前半程）：后方工业/补给承压（如法尔奇安罢工、南线弹药延迟 2 天）", fill=(118, 72, 14, 255), font=f_td)
    draw.text((1266, seg_y1 + 52), "• 满 6 格（终局危机）：敌军突破或重点节点告急（如伊萨巫师突入防线、防线段转【交战前线】）", fill=(136, 28, 24, 255), font=f_td)

    canvas.convert("RGB").save(output_path, quality=95)
    print(f"战役速查卡生成完成：{output_path.resolve()}")


if __name__ == "__main__":
    d = Path(__file__).resolve().parents[1] / "_交换" / "out" / "美术素材_战役速查"
    d.mkdir(parents=True, exist_ok=True)
    render_campaign_cheatsheet(d / "campaign_cheatsheet.jpg")
