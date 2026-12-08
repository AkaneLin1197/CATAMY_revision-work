#!/usr/bin/env python3
"""13 辆战车档案卡生成器。

来源：Gemini 2026-12-08 方案稿；本机管理员实测跑通后入库，视觉逻辑未改动。
依赖：Pillow（DSH 自带运行时已含）。
用法：
    "C:/Users/huawei/.dsh/dsh-runtimes/dsh-next-primary-runtime/dependencies/python/python.exe" _tools/gen_vehicles.py
产物：_交换/out/美术素材_战车卡/（派生物，.gitignore 已挡，只留本地）
改造说明见 _交换/美术素材_使用说明.md。
"""
import json
import os
import random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont


VEHICLES = [
    {
        "code": "V-A01",
        "name": "斥候骑兵级“长刀”",
        "maker": "强力机械公司",
        "role": "反轻型载具 / 反步兵",
        "tier": "scout",
        "stats": "结构值 30 ｜ 装甲车辆 ｜ 减伤 9 ｜ 撞击值 30 ｜ 二型掩体",
        "tags": "【坚韧底盘】【外挂步兵 3】",
        "weapons": "LR-25mm机炮：弹幕；20伤害(穿甲2)+5范围(半径1)，多重3。连射3回合换弹链(1整回合)",
        "note": "3座型装甲战车，可外挂3猫(无防护)；正面25mm钢板，断履带仍可驱动",
    },
    {
        "code": "V-A02",
        "name": "斥候骑兵级“匕首雨”",
        "maker": "强力机械公司",
        "role": "专业反步兵",
        "tier": "scout",
        "stats": "结构值 30 ｜ 装甲车辆 ｜ 减伤 9 ｜ 撞击值 30 ｜ 二型掩体",
        "tags": "【坚韧底盘】",
        "weapons": "四联装四式防空重机枪：弹幕；半径1(7格)内全目标32伤害(穿甲2)。连射3回合换弹链(1整回合)",
        "note": "3座型装甲战车，正面25mm防弹金属板，驾驶舱与炮塔同轴",
    },
    {
        "code": "V-A03",
        "name": "斥候骑兵级“长枪”",
        "maker": "西北工业装备制造厂",
        "role": "反装甲",
        "tier": "scout",
        "stats": "结构值 30 ｜ 装甲车辆 ｜ 减伤 9 ｜ 撞击值 30 ｜ 二型掩体",
        "tags": "【乘员 2】（驾驶员/炮手）",
        "weapons": "73mm 28倍反装甲炮：基础15，伤害30(无视护甲)，穿甲2，无视轻型掩体。装填：1整回合",
        "note": "轻型坦克，炮塔负荷大；攻击体型小于载具的目标时，目标值 +40",
    },
    {
        "code": "V-A04",
        "name": "重骑兵级“焚化”",
        "maker": "帝国中央机械设备制造厂",
        "role": "专业反步兵",
        "tier": "medium",
        "stats": "结构值 70 ｜ 重装甲车辆 ｜ 减伤 15 ｜ 撞击值 140 ｜ 二型掩体",
        "tags": "【乘员 4】（车长/驾驶员/喷火器射手/观察手）",
        "weapons": "标准喷火器：不检定，射程0–6，伤害5(附加燃烧)，无视掩体。不装填(打完回补给站重装)",
        "note": "中型坦克，主炮替换为喷火器，对步兵压制与驱逐极为有效",
    },
    {
        "code": "V-A05",
        "name": "重骑兵级“征服”",
        "maker": "西北工业装备制造厂",
        "role": "反装甲",
        "tier": "medium",
        "stats": "结构值 70 ｜ 重装甲车辆 ｜ 减伤 15 ｜ 撞击值 140 ｜ 二型掩体",
        "tags": "【乘员 4】【可模块化组装】（推土铲）",
        "weapons": "73mm主炮：基础15，伤害20(无视护甲)，范围10(半径1)，穿甲3。装填：1整回合",
        "note": "中型坦克，前装甲安装推土铲，可移除复杂地形",
    },
    {
        "code": "V-A06",
        "name": "重骑兵级“毁灭”",
        "maker": "帝国中央机械设备制造厂",
        "role": "反装甲 / 反建筑",
        "tier": "medium",
        "stats": "结构值 70 ｜ 重装甲车辆 ｜ 减伤 15 ｜ 撞击值 140 ｜ 二型掩体",
        "tags": "【乘员 4】",
        "weapons": "125mm榴弹炮：基础20，伤害25(无视护甲)，范围10(半径1)，最小射程3。装填：2整回合",
        "note": "中型榴弹炮战车，曲线炮击可无视复杂地形",
    },
    {
        "code": "V-A07",
        "name": "具装骑兵级“典范”",
        "maker": "帝国中央机械设备制造厂",
        "role": "反装甲 / 反步兵",
        "tier": "heavy",
        "stats": "结构值 120 ｜ 重装甲车辆 ｜ 减伤 15 ｜ 撞击值 240 ｜ 二型掩体",
        "tags": "【乘员 6】",
        "weapons": "90mm主炮(基础15/伤35无视护甲/范围15/穿甲6/装填2回合) + 两侧重机枪塔x2(弹幕/伤8/多重3)",
        "note": "重型坦克，两侧机枪连射3回合后换弹链(1整回合)",
    },
    {
        "code": "V-A08",
        "name": "具装骑兵级歼击车“撞角”",
        "maker": "西北工业装备制造厂",
        "role": "反装甲",
        "tier": "heavy",
        "stats": "结构值 120 ｜ 重装甲车辆 ｜ 减伤 15 ｜ 撞击值 240 ｜ 二型掩体",
        "tags": "【乘员 6】",
        "weapons": "90mm 75倍反装甲炮(基础15/伤50无视护甲/穿甲9/装填2回合) + 车顶自卫机枪x1(弹幕/伤8)",
        "note": "重型无炮塔歼击车，固定战斗室火力专精；自卫机枪连射3回合换弹",
    },
    {
        "code": "V-A09",
        "name": "敕令骑兵级“高塔”",
        "maker": "费尔迪南-维塔博士汽车公司",
        "role": "专业反工事",
        "tier": "superheavy",
        "stats": "结构值 170 ｜ 重装甲车辆 ｜ 减伤 15 ｜ 撞击值 340 ｜ 三型掩体",
        "tags": "【乘员 10】【外挂步兵 10】",
        "weapons": "120mm主炮(基础20/伤60/范围20/穿甲9) + 230mm臼炮(抛射55/直瞄80) + 25mm机炮x4",
        "note": "16座型重型战车，可外挂10猫(基础保护)；启动后为周围步兵提供三型掩体",
    },
    {
        "code": "V-A10",
        "name": "敕令骑兵级“军团”",
        "maker": "费尔迪南-维塔博士汽车公司",
        "role": "反工事 / 反载具 / 反集群",
        "tier": "superheavy",
        "stats": "结构值 190 ｜ 超重装甲车辆 ｜ 减伤 20 ｜ 撞击值 760 ｜ 三型掩体",
        "tags": "【乘员 12】【外挂步兵 10】",
        "weapons": "203mm滑膛炮(基础20/伤100/范围40/穿甲13) + 73mm炮x2 + 四联防空重机枪x2",
        "note": "20座型30米超重巨兽，设计时速5km/h；启动后为周围步兵提供三型掩体",
    },
    {
        "code": "V-A11",
        "name": "装甲一号（双足平台）",
        "maker": "佩宝机械公司",
        "role": "全地形武装平台",
        "tier": "mech",
        "stats": "结构值 25 ｜ 作战车辆 ｜ 减伤 5 ｜ 撞击值 20 ｜ 不提供掩体",
        "tags": "【乘员 2】【高射界】【全地形适应】",
        "weapons": "撞击：按1.5碾压结算(25x2x速度系数)，被撞目标掩体降一型(发动当回合另一乘员远程精准-50)",
        "note": "高约3m，轮式/履带/双腿三用，无视任何地形移动",
    },
    {
        "code": "V-A12",
        "name": "装甲一号二型",
        "maker": "佩宝机械公司",
        "role": "双臂武装平台",
        "tier": "mech",
        "stats": "结构值 25 ｜ 作战车辆 ｜ 减伤 5 ｜ 撞击值 20 ｜ 不提供掩体",
        "tags": "【乘员 2】【高射界】",
        "weapons": "重机枪：弹幕；伤害8，多重射击3，射击次数3(连射3回合换弹链1整回合)；兼有撞击",
        "note": "在装甲一号基础上加装一挺重机枪的双座平台，其余结构同基础型",
    },
    {
        "code": "V-A13",
        "name": "HGT.670“花豹”（实验性）",
        "maker": "骏马飞机与摩托制造公司",
        "role": "全地形轻型装甲运载车",
        "tier": "experimental",
        "stats": "结构值 25 ｜ 作战车辆 ｜ 减伤 5 ｜ 撞击值 20 ｜ 二型掩体",
        "tags": "【乘员 8】",
        "weapons": "无固定重武器（高速全地形装甲输送平台）",
        "note": "25mm装甲、8轮直驱履带，脱履后仍超60km/h，可拉一队步兵高速攀爬近40°山坡",
    },
]

TIER_STYLE = {
    "scout": {"tag": "斥候骑兵级 · 轻装", "accent": (72, 102, 74, 255)},
    "medium": {"tag": "重骑兵级 · 中型", "accent": (54, 82, 112, 255)},
    "heavy": {"tag": "具装骑兵级 · 重装", "accent": (136, 46, 36, 255)},
    "superheavy": {"tag": "敕令骑兵级 · 超重", "accent": (112, 42, 118, 255)},
    "mech": {"tag": "双足平台 · 机甲", "accent": (154, 98, 24, 255)},
    "experimental": {"tag": "实验载具 · 运载", "accent": (46, 112, 106, 255)},
}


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


def wrap_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont, max_w: int) -> list[str]:
    lines = []
    cur = ""
    for ch in text:
        test = cur + ch
        if draw.textbbox((0, 0), test, font=font)[2] <= max_w:
            cur = test
        else:
            lines.append(cur)
            cur = ch
    if cur:
        lines.append(cur)
    return lines


def draw_silhouette(
    draw: ImageDraw.ImageDraw,
    x0: int,
    y0: int,
    w: int,
    h: int,
    tier: str,
    accent: tuple[int, int, int, int],
) -> None:
    draw.rounded_rectangle([x0, y0, x0 + w, y0 + h], radius=10, fill=(228, 219, 200, 225), outline=(110, 98, 82, 200), width=2)
    for gx in range(x0 + 24, x0 + w, 24):
        draw.line([(gx, y0 + 4), (gx, y0 + h - 4)], fill=(155, 142, 122, 65), width=1)
    for gy in range(y0 + 24, y0 + h, 24):
        draw.line([(x0 + 4, gy), (x0 + w - 4, gy)], fill=(155, 142, 122, 65), width=1)

    base_y = y0 + h - 28
    cx = x0 + w // 2

    if tier == "mech":
        draw.rounded_rectangle([cx - 34, y0 + 28, cx + 34, y0 + 82], radius=8, fill=accent, outline=(30, 26, 22, 255), width=2)
        draw.line([(cx - 16, y0 + 82), (cx - 30, y0 + 116), (cx - 22, base_y)], fill=(38, 34, 30, 255), width=7)
        draw.line([(cx + 16, y0 + 82), (cx + 30, y0 + 116), (cx + 22, base_y)], fill=(38, 34, 30, 255), width=7)
        draw.rectangle([cx + 34, y0 + 44, cx + 70, y0 + 58], fill=(55, 52, 48, 255), outline=(25, 22, 20, 255), width=2)
    elif tier == "experimental":
        hx0, hx1 = cx - 96, cx + 96
        hy0, hy1 = base_y - 42, base_y - 12
        draw.polygon([(hx0, hy1), (hx0 + 18, hy0), (hx1 - 12, hy0), (hx1, hy1)], fill=accent, outline=(30, 26, 22, 255))
        draw.rounded_rectangle([hx0 - 4, hy1 - 3, hx1 + 4, base_y + 3], radius=8, fill=(44, 40, 36, 255))
        for i in range(4):
            wx = hx0 + 22 + i * 48
            draw.ellipse([wx - 10, hy1 - 4, wx + 10, base_y + 4], fill=(135, 126, 114, 255), outline=(25, 22, 20, 255), width=2)
    else:
        scale_w = {"scout": 0.56, "medium": 0.68, "heavy": 0.78, "superheavy": 0.90}[tier]
        hull_w = int(w * scale_w)
        hull_h = 30 if tier != "superheavy" else 40
        hx0, hx1 = cx - hull_w // 2, cx + hull_w // 2
        hy1 = base_y - 12
        hy0 = hy1 - hull_h
        draw.rounded_rectangle([hx0, hy0, hx1, hy1], radius=7, fill=accent, outline=(30, 26, 22, 255), width=2)
        turret_w = int(hull_w * 0.44)
        tx0, tx1 = cx - turret_w // 2, cx + turret_w // 2
        ty0 = hy0 - (22 if tier == "superheavy" else 16)
        draw.rounded_rectangle([tx0, ty0, tx1, hy0 + 2], radius=5, fill=accent, outline=(30, 26, 22, 255), width=2)
        barrel = 48 if tier in ("heavy", "superheavy") else 34
        draw.rectangle([tx1, ty0 + 5, tx1 + barrel, ty0 + 11], fill=(42, 38, 34, 255))
        draw.rounded_rectangle([hx0 - 4, hy1 - 3, hx1 + 4, base_y + 3], radius=8, fill=(44, 40, 36, 255))
        wheels = 4 if tier == "scout" else (5 if tier == "medium" else 7)
        for i in range(wheels):
            wx = hx0 + 14 + int((hull_w - 28) * (i / max(1, wheels - 1)))
            draw.ellipse([wx - 7, hy1 - 2, wx + 7, base_y + 2], fill=(130, 122, 110, 255), outline=(25, 22, 20, 255), width=2)


def render_card(v: dict, width: int = 1140, height: int = 500, seed: int = 1926) -> Image.Image:
    rng = random.Random(f"{seed}_{v['code']}")
    style = TIER_STYLE[v["tier"]]
    accent = style["accent"]

    card = Image.new("RGBA", (width, height), (242, 234, 216, 255))
    grain = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    g_draw = ImageDraw.Draw(grain)
    for _ in range(1100):
        px, py = rng.randint(0, width), rng.randint(0, height)
        rad = rng.randint(1, 5)
        g_draw.ellipse([px - rad, py - rad, px + rad, py + rad], fill=(155, 138, 112, 14))
    grain = grain.filter(ImageFilter.GaussianBlur(radius=1.5))
    card = Image.alpha_composite(card, grain)

    draw = ImageDraw.Draw(card)
    draw.rectangle([16, 16, width - 16, height - 16], outline=(52, 44, 36, 235), width=3)
    draw.rectangle([22, 22, width - 22, height - 22], outline=accent, width=2)

    # 顶部标题与制式编号栏
    draw.rectangle([24, 24, width - 24, 86], fill=accent)
    f_code = load_font(26)
    f_title = load_font(28)
    f_badge = load_font(18)
    f_stats = load_font(20)
    f_text = load_font(18)

    # 编号铭牌
    draw.rounded_rectangle([38, 34, 148, 76], radius=6, fill=(32, 28, 24, 235))
    draw.text((52, 41), v["code"], fill=(242, 208, 107, 255), font=f_code)
    draw.text((164, 39), v["name"], fill=(250, 246, 238, 255), font=f_title)

    badge_text = style["tag"]
    bw = draw.textbbox((0, 0), badge_text, font=f_badge)[2]
    draw.rounded_rectangle([width - 42 - bw - 20, 36, width - 42, 74], radius=8, fill=(248, 242, 228, 240))
    draw.text((width - 42 - bw - 10, 43), badge_text, fill=accent, font=f_badge)

    # 制造商与五元组参数高亮条
    draw.text((40, 98), f"制造商：{v['maker']} ｜ 定位：{v['role']}", fill=(64, 54, 44, 255), font=f_text)
    draw.rounded_rectangle([38, 130, width - 38, 174], radius=6, fill=(230, 221, 202, 255), outline=accent, width=2)
    draw.text((52, 139), v["stats"], fill=(28, 24, 20, 255), font=f_stats)

    # 左侧词条、武器与备注
    max_text_w = 685
    y_cur = 190
    draw.text((40, y_cur), f"特性词条：{v['tags']}", fill=accent, font=f_text)
    y_cur += 36

    for line in wrap_text(draw, f"车载武装：{v['weapons']}", f_text, max_text_w):
        draw.text((40, y_cur), line, fill=(32, 28, 24, 255), font=f_text)
        y_cur += 27

    y_cur += 12
    for line in wrap_text(draw, f"构造备注：{v['note']}", f_text, max_text_w):
        draw.text((40, y_cur), line, fill=(78, 68, 58, 255), font=f_text)
        y_cur += 27

    # 右侧轮廓图
    draw_silhouette(draw, x0=755, y0=190, w=345, h=175, tier=v["tier"], accent=accent)

    return card


def build_catalog(card_dir: Path, output_path: Path) -> None:
    cols, rows = 2, 7
    cw, ch = 580, 255
    sheet = Image.new("RGBA", (cols * cw + 40, rows * ch + 40), (234, 225, 206, 255))
    for idx, v in enumerate(VEHICLES):
        r, c = idx // cols, idx % cols
        thumb = Image.open(card_dir / f"{v['code']}.png").resize((cw - 12, ch - 12))
        sheet.alpha_composite(thumb, (20 + c * cw + 6, 20 + r * ch + 6))
    sheet.convert("RGB").save(output_path, quality=95)


def main() -> None:
    out_root = Path(__file__).resolve().parents[1] / "_交换" / "out" / "美术素材_战车卡"
    card_dir = out_root / "cards"
    card_dir.mkdir(parents=True, exist_ok=True)

    for v in VEHICLES:
        img = render_card(v)
        img.save(card_dir / f"{v['code']}.png")

    build_catalog(card_dir, out_root / "vehicles_catalog_v2.jpg")
    (out_root / "vehicles_v2.json").write_text(
        json.dumps(VEHICLES, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"完成！共生成 {len(VEHICLES)} 张解耦版战车档案卡，输出目录：{out_root.resolve()}")


if __name__ == "__main__":
    main()
