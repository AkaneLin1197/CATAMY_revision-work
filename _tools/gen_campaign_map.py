#!/usr/bin/env python3
"""诺森苔原战役拓扑图（据点 + 交通线 + SP）生成器。

来源：Gemini 2026-12-08 方案稿；本机管理员实测跑通后入库，视觉逻辑未改动。
依赖：Pillow（DSH 自带运行时已含）。
用法：
    "C:/Users/huawei/.dsh/dsh-runtimes/dsh-next-primary-runtime/dependencies/python/python.exe" _tools/gen_campaign_map.py
产物：_交换/out/美术素材_战役地图/（派生物，.gitignore 已挡，只留本地）
改造说明见 _交换/美术素材_使用说明.md。
"""
import math
import os
import random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont


# ---------------------------------------------------------------------------
# 1. 据点定义（归一化坐标 x, y ∈ [0, 1]）
#    status: "controlled"（帝国稳控） | "unstable"（动荡/渗透）
#            | "contested"（交战前线） | "gate"（传送门/星门枢纽）
# ---------------------------------------------------------------------------
NODES = [
    # --- 北部战线 ---
    {"id": "frost", "name": "伟大霜原", "sub": "无补给禁区", "x": 0.44, "y": 0.11, "status": "contested"},
    {"id": "ironheart", "name": "铁心谷", "sub": "极北矿场", "x": 0.44, "y": 0.22, "status": "unstable"},
    {"id": "vinonad", "name": "维诺纳德“大坑”", "sub": "蜂巢露天矿", "x": 0.44, "y": 0.34, "status": "unstable"},
    {"id": "valley", "name": "河谷城", "sub": "地热温室粮仓", "x": 0.44, "y": 0.46, "status": "controlled"},
    {"id": "gomen", "name": "戈门要塞", "sub": "北部咽喉天险", "x": 0.44, "y": 0.57, "status": "controlled"},

    # --- 南部战线（中央铁路干线：西 → 东） ---
    {"id": "newsouth", "name": "新南湾", "sub": "军港/黑市温床", "x": 0.08, "y": 0.72, "status": "unstable"},
    {"id": "norsenbold", "name": "诺森博得", "sub": "训练与实验堡垒", "x": 0.17, "y": 0.72, "status": "controlled"},
    {"id": "karachimia", "name": "卡拉奇米亚", "sub": "将军港/海军", "x": 0.17, "y": 0.84, "status": "controlled"},
    {"id": "falchian", "name": "法尔奇安城", "sub": "重工业心脏", "x": 0.28, "y": 0.72, "status": "unstable"},
    {"id": "nordnant", "name": "诺德南特", "sub": "工人通勤城", "x": 0.28, "y": 0.84, "status": "controlled"},
    {"id": "flamia", "name": "夫拉米亚", "sub": "西勒聚居区", "x": 0.37, "y": 0.72, "status": "unstable"},
    {"id": "plain", "name": "平原城", "sub": "麦田粮仓", "x": 0.45, "y": 0.72, "status": "controlled"},
    {"id": "compno", "name": "康普诺城", "sub": "后方医疗综合区", "x": 0.53, "y": 0.72, "status": "controlled"},
    {"id": "notravi", "name": "新诺特拉维", "sub": "总指挥部/残阳之门", "x": 0.62, "y": 0.72, "status": "gate"},
    {"id": "licorice", "name": "甘草城", "sub": "日用品/啤酒", "x": 0.62, "y": 0.84, "status": "unstable"},
    {"id": "fulkaya", "name": "弗尔卡娅城", "sub": "军事学院/MSKL", "x": 0.71, "y": 0.72, "status": "unstable"},
    {"id": "newspring", "name": "新泉城", "sub": "军官度假/黑市", "x": 0.71, "y": 0.84, "status": "unstable"},
    {"id": "terracast", "name": "特拉卡斯特", "sub": "长河内港枢纽", "x": 0.79, "y": 0.72, "status": "contested"},
    {"id": "whitecity", "name": "白城", "sub": "前线最后补给站", "x": 0.87, "y": 0.72, "status": "controlled"},
    {"id": "andenin", "name": "安德宁城与防线", "sub": "钢铁长城/绞肉机", "x": 0.94, "y": 0.72, "status": "contested"},
    {"id": "isagate", "name": "伊萨传送门", "sub": "敌军源头", "x": 0.94, "y": 0.86, "status": "gate"},

    # --- 东部战线（沿果戈里山脉南下至大沼泽） ---
    {"id": "pardechia", "name": "帕尔德奇亚寒漠", "sub": "水井游击带", "x": 0.67, "y": 0.24, "status": "contested"},
    {"id": "kole", "name": "科勒城", "sub": "玉米绿洲补给站", "x": 0.74, "y": 0.36, "status": "controlled"},
    {"id": "maramaso", "name": "玛拉玛索", "sub": "荒漠铁路枢纽", "x": 0.79, "y": 0.48, "status": "controlled"},
    {"id": "hetfaya", "name": "赫特法雅山口", "sub": "大沼泽唯一陆路", "x": 0.85, "y": 0.59, "status": "unstable"},
    {"id": "nauti", "name": "纳-乌提大洼地", "sub": "万水之心/自治保护地", "x": 0.92, "y": 0.46, "status": "unstable"},
]

# ---------------------------------------------------------------------------
# 2. 交通线定义
#    tier: "rail"（一等铁路 0.5 SP） | "highway"（二等硬质公路 1 SP）
#          | "trail"（三等泥泞/荒野道 1.5 SP） | "wild"（无路险境 2 SP）
# ---------------------------------------------------------------------------
ROUTES = [
    # 北线：大北方快速公路
    ("frost", "ironheart", "wild", "2 SP"),
    ("ironheart", "vinonad", "highway", "1 SP"),
    ("vinonad", "valley", "highway", "1 SP"),
    ("valley", "gomen", "highway", "1 SP"),
    ("gomen", "falchian", "highway", "1 SP"),
    ("gomen", "plain", "trail", "1.5 SP"),

    # 南线：中央铁路干线（主轴）
    ("newsouth", "norsenbold", "rail", "0.5 SP"),
    ("norsenbold", "falchian", "rail", "0.5 SP"),
    ("falchian", "flamia", "rail", "0.5 SP"),
    ("flamia", "plain", "rail", "0.5 SP"),
    ("plain", "compno", "rail", "0.5 SP"),
    ("compno", "notravi", "rail", "0.5 SP"),
    ("notravi", "fulkaya", "rail", "0.5 SP"),
    ("fulkaya", "terracast", "rail", "0.5 SP"),
    ("terracast", "whitecity", "rail", "0.5 SP"),
    ("whitecity", "andenin", "rail", "0.5 SP"),

    # 南线支线与战线前沿
    ("norsenbold", "karachimia", "highway", "1 SP"),
    ("falchian", "nordnant", "rail", "0.5 SP"),
    ("notravi", "licorice", "highway", "1 SP"),
    ("fulkaya", "newspring", "highway", "1 SP"),
    ("andenin", "isagate", "wild", "2 SP"),

    # 东线：寒漠、铁路支线与大沼泽
    ("pardechia", "kole", "trail", "1.5 SP"),
    ("kole", "maramaso", "rail", "0.5 SP"),
    ("notravi", "maramaso", "rail", "0.5 SP"),
    ("maramaso", "hetfaya", "rail", "0.5 SP"),
    ("hetfaya", "nauti", "wild", "2 SP"),
    ("hetfaya", "terracast", "trail", "1.5 SP"),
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


def draw_dashed_line(
    draw: ImageDraw.ImageDraw,
    p0: tuple[float, float],
    p1: tuple[float, float],
    dash: float,
    gap: float,
    fill: tuple[int, int, int, int],
    width: int,
) -> None:
    dx = p1[0] - p0[0]
    dy = p1[1] - p0[1]
    dist = math.hypot(dx, dy)
    if dist < 1:
        return
    ux, uy = dx / dist, dy / dist
    pos = 0.0
    while pos < dist:
        end = min(pos + dash, dist)
        draw.line(
            [(p0[0] + ux * pos, p0[1] + uy * pos), (p0[0] + ux * end, p0[1] + uy * end)],
            fill=fill,
            width=width,
        )
        pos += dash + gap


def draw_rail_line(
    draw: ImageDraw.ImageDraw,
    p0: tuple[float, float],
    p1: tuple[float, float],
    color: tuple[int, int, int, int],
) -> None:
    """绘制双轨铁路与枕木刻度。"""
    dx = p1[0] - p0[0]
    dy = p1[1] - p0[1]
    dist = math.hypot(dx, dy)
    if dist < 1:
        return
    ux, uy = dx / dist, dy / dist
    nx, ny = -uy, ux

    # 枕木
    step = 14.0
    pos = 8.0
    while pos < dist - 8:
        cx, cy = p0[0] + ux * pos, p0[1] + uy * pos
        draw.line(
            [(cx - nx * 7, cy - ny * 7), (cx + nx * 7, cy + ny * 7)],
            fill=(70, 58, 48, 190),
            width=2,
        )
        pos += step

    # 双铁轨
    for offset in (-3.2, 3.2):
        draw.line(
            [
                (p0[0] + nx * offset, p0[1] + ny * offset),
                (p1[0] + nx * offset, p1[1] + ny * offset),
            ],
            fill=color,
            width=3,
        )


def draw_compass(draw: ImageDraw.ImageDraw, cx: int, cy: int, r: int, font: ImageFont.ImageFont) -> None:
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(75, 62, 48, 200), width=2)
    draw.ellipse([cx - r + 7, cy - r + 7, cx + r - 7, cy + r - 7], outline=(75, 62, 48, 130), width=1)
    # 指针
    draw.polygon(
        [(cx, cy - r + 4), (cx - 10, cy), (cx, cy - 12)],
        fill=(145, 32, 32, 230),
    )
    draw.polygon(
        [(cx, cy - r + 4), (cx + 10, cy), (cx, cy - 12)],
        fill=(48, 42, 36, 230),
    )
    draw.polygon(
        [(cx, cy + r - 4), (cx - 8, cy), (cx + 8, cy)],
        fill=(90, 80, 68, 180),
    )
    draw.text((cx - 7, cy - r - 24), "N", fill=(48, 42, 36, 240), font=font)


def render_campaign_map(output_path: Path, width: int = 2400, height: int = 1600) -> None:
    rng = random.Random(1926)
    # 1. 羊皮纸底色与做旧颗粒
    base = Image.new("RGBA", (width, height), (239, 230, 212, 255))
    noise = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    n_draw = ImageDraw.Draw(noise)
    for _ in range(4500):
        px = rng.randint(0, width)
        py = rng.randint(0, height)
        rad = rng.randint(2, 16)
        col = (185, 168, 140, rng.randint(8, 22)) if rng.random() > 0.4 else (120, 105, 85, rng.randint(6, 16))
        n_draw.ellipse([px - rad, py - rad, px + rad, py + rad], fill=col)
    noise = noise.filter(ImageFilter.GaussianBlur(radius=3))
    base = Image.alpha_composite(base, noise)

    # 2. 三大战区淡彩分区色块
    zones = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    z_draw = ImageDraw.Draw(zones)
    # 北部冻土矿区
    z_draw.rounded_rectangle(
        [int(width * 0.31), int(height * 0.06), int(width * 0.57), int(height * 0.62)],
        radius=45,
        fill=(178, 194, 206, 55),
        outline=(110, 130, 145, 95),
        width=2,
    )
    # 东部寒漠与大沼泽
    z_draw.rounded_rectangle(
        [int(width * 0.60), int(height * 0.16), int(width * 0.97), int(height * 0.64)],
        radius=45,
        fill=(196, 182, 136, 55),
        outline=(140, 122, 78, 95),
        width=2,
    )
    # 南部中央铁路腹地
    z_draw.rounded_rectangle(
        [int(width * 0.03), int(height * 0.65), int(width * 0.97), int(height * 0.94)],
        radius=45,
        fill=(194, 168, 142, 52),
        outline=(135, 98, 72, 95),
        width=2,
    )
    base = Image.alpha_composite(base, zones)

    draw = ImageDraw.Draw(base)

    # 3. 军事坐标经纬网格与外框
    margin = 36
    draw.rectangle([margin, margin, width - margin, height - margin], outline=(52, 44, 36, 230), width=4)
    draw.rectangle([margin + 8, margin + 8, width - margin - 8, height - margin - 8], outline=(52, 44, 36, 140), width=1)
    for gx in range(200, width - 100, 200):
        draw.line([(gx, margin + 8), (gx, height - margin - 8)], fill=(120, 108, 92, 42), width=1)
    for gy in range(200, height - 100, 200):
        draw.line([(margin + 8, gy), (width - margin - 8, gy)], fill=(120, 108, 92, 42), width=1)

    font_title = load_font(36)
    font_zone = load_font(24)
    font_node = load_font(20)
    font_sub = load_font(15)
    font_sp = load_font(15)
    font_leg = load_font(17)

    # 战区水印标题
    draw.text((int(width * 0.33), int(height * 0.075)), "Ⅰ. 北部战线（矿业公路与永冻带）", fill=(62, 82, 98, 210), font=font_zone)
    draw.text((int(width * 0.62), int(height * 0.175)), "Ⅱ. 东部战线（帕尔德奇亚寒漠 — 大沼泽）", fill=(108, 92, 48, 210), font=font_zone)
    draw.text((int(width * 0.05), int(height * 0.662)), "Ⅲ. 南部战线（中央铁路干线 / 帝国殖民大动脉）", fill=(112, 66, 44, 210), font=font_zone)

    # 4. 绘制交通线与 SP 消耗标签
    node_map = {n["id"]: (int(n["x"] * width), int(n["y"] * height)) for n in NODES}

    for src, dst, tier, sp_text in ROUTES:
        p0 = node_map[src]
        p1 = node_map[dst]

        if tier == "rail":
            draw_rail_line(draw, p0, p1, color=(42, 44, 48, 235))
        elif tier == "highway":
            draw.line([p0, p1], fill=(78, 72, 64, 225), width=7)
            draw.line([p0, p1], fill=(224, 214, 194, 180), width=1)
        elif tier == "trail":
            draw_dashed_line(draw, p0, p1, dash=16, gap=10, fill=(138, 96, 44, 225), width=4)
        else:  # wild
            draw_dashed_line(draw, p0, p1, dash=6, gap=9, fill=(148, 36, 36, 225), width=4)

        # 中点 SP 徽标
        mx = (p0[0] + p1[0]) // 2
        my = (p0[1] + p1[1]) // 2
        bbox = draw.textbbox((0, 0), sp_text, font=font_sp)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        pad_x, pad_y = 7, 3
        draw.rounded_rectangle(
            [mx - tw // 2 - pad_x, my - th // 2 - pad_y, mx + tw // 2 + pad_x, my + th // 2 + pad_y],
            radius=6,
            fill=(248, 242, 228, 240),
            outline=(92, 80, 66, 210),
            width=1,
        )
        draw.text((mx - tw // 2, my - th // 2 - 1), sp_text, fill=(44, 36, 28, 255), font=font_sp)

    # 5. 绘制据点图标与名称
    for n in NODES:
        cx, cy = node_map[n["id"]]
        st = n["status"]

        if st == "controlled":
            draw.ellipse([cx - 14, cy - 14, cx + 14, cy + 14], fill=(42, 68, 96, 255), outline=(245, 240, 230, 255), width=3)
            draw.ellipse([cx - 6, cy - 6, cx + 6, cy + 6], fill=(245, 240, 230, 255))
        elif st == "unstable":
            draw.ellipse([cx - 15, cy - 15, cx + 15, cy + 15], fill=(196, 134, 28, 255), outline=(38, 32, 26, 255), width=3)
            draw.ellipse([cx - 5, cy - 5, cx + 5, cy + 5], fill=(38, 32, 26, 255))
        elif st == "contested":
            draw.ellipse([cx - 16, cy - 16, cx + 16, cy + 16], fill=(158, 28, 28, 255), outline=(245, 240, 230, 255), width=3)
            draw.line([(cx - 21, cy), (cx + 21, cy)], fill=(158, 28, 28, 255), width=3)
            draw.line([(cx, cy - 21), (cx, cy + 21)], fill=(158, 28, 28, 255), width=3)
        else:  # gate
            pts = [(cx, cy - 19), (cx + 19, cy), (cx, cy + 19), (cx - 19, cy)]
            draw.polygon(pts, fill=(92, 42, 128, 255), outline=(245, 240, 230, 255))
            draw.ellipse([cx - 6, cy - 6, cx + 6, cy + 6], fill=(245, 240, 230, 255))

        # 文字偏移（南线上下错落避免文字重叠）
        label_x = cx + 20
        label_y = cy - 18
        if n["id"] in ("norsenbold", "flamia", "compno", "fulkaya", "whitecity"):
            label_x = cx - 48
            label_y = cy - 48
        elif n["id"] in ("falchian", "plain", "notravi", "terracast"):
            label_x = cx - 44
            label_y = cy + 20
        elif n["id"] == "andenin":
            label_x = cx - 125
            label_y = cy - 48

        draw.text((label_x, label_y), n["name"], fill=(28, 24, 20, 255), font=font_node)
        draw.text((label_x, label_y + 23), n["sub"], fill=(96, 84, 72, 235), font=font_sub)

    # 6. 左上角标题栏与图例框
    draw.rounded_rectangle([64, 64, 660, 445], radius=14, fill=(246, 239, 224, 242), outline=(64, 54, 44, 230), width=3)
    draw.text((88, 82), "诺森苔原战区战役拓扑图", fill=(32, 26, 20, 255), font=font_title)
    draw.text((88, 128), "战略比例：每日 2 SP | 接敌自动切入六角格战术地图", fill=(115, 42, 32, 255), font=font_leg)
    draw.line([(88, 158), (636, 158)], fill=(120, 108, 92, 180), width=2)

    # 路线图例
    ly = 172
    draw_rail_line(draw, (92, ly + 10), (168, ly + 10), color=(42, 44, 48, 235))
    draw.text((182, ly), "一等铁路干线（0.5 SP | 补给完全畅通）", fill=(36, 32, 28, 255), font=font_leg)

    ly += 36
    draw.line([(92, ly + 10), (168, ly + 10)], fill=(78, 72, 64, 225), width=6)
    draw.text((182, ly), "二等硬质公路（1.0 SP | 依赖沿线兵站）", fill=(36, 32, 28, 255), font=font_leg)

    ly += 36
    draw_dashed_line(draw, (92, ly + 10), (168, ly + 10), dash=14, gap=8, fill=(138, 96, 44, 225), width=4)
    draw.text((182, ly), "三等泥泞/荒野道（1.5 SP | 补给受限）", fill=(36, 32, 28, 255), font=font_leg)

    ly += 36
    draw_dashed_line(draw, (92, ly + 10), (168, ly + 10), dash=6, gap=8, fill=(148, 36, 36, 225), width=4)
    draw.text((182, ly), "无路险境/禁区（2.0 SP | 补给完全断绝）", fill=(36, 32, 28, 255), font=font_leg)

    # 据点状态图例
    ly += 44
    draw.ellipse([100, ly + 2, 118, ly + 20], fill=(42, 68, 96, 255))
    draw.text((130, ly), "帝国稳控", fill=(36, 32, 28, 255), font=font_leg)

    draw.ellipse([235, ly + 2, 253, ly + 20], fill=(196, 134, 28, 255))
    draw.text((265, ly), "动荡/渗透", fill=(36, 32, 28, 255), font=font_leg)

    draw.ellipse([380, ly + 2, 398, ly + 20], fill=(158, 28, 28, 255))
    draw.text((410, ly), "交战前线", fill=(36, 32, 28, 255), font=font_leg)

    draw.polygon([(522, ly), (533, ly + 11), (522, ly + 22), (511, ly + 11)], fill=(92, 42, 128, 255))
    draw.text((544, ly), "传送门枢纽", fill=(36, 32, 28, 255), font=font_leg)

    # 右上角罗盘
    draw_compass(draw, width - 120, 135, 48, font_zone)

    base.convert("RGB").save(output_path, quality=95)
    print(f"战役地图生成完成：{output_path.resolve()}")


if __name__ == "__main__":
    d = Path(__file__).resolve().parents[1] / "_交换" / "out" / "美术素材_战役地图"
    d.mkdir(parents=True, exist_ok=True)
    render_campaign_map(d / "norsen_campaign_map.jpg")
