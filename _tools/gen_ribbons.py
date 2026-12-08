#!/usr/bin/env python3
"""20 枚帝国军用勋表（简略章）批量生成器。

来源：Gemini 2026-12-08 方案稿；本机管理员实测跑通后入库，逻辑未改动。
依赖：Pillow（DSH 自带运行时已含，无需另装）。
用法：
    "C:/Users/huawei/.dsh/dsh-runtimes/dsh-next-primary-runtime/dependencies/python/python.exe" _tools/gen_ribbons.py
产物（路径按脚本位置解析，parents[1] = 修订版/）：
    _交换/out/美术素材_勋表/ribbons/*.png        20 枚单章 700x200 透明 PNG
    _交换/out/美术素材_勋表/racks/*.png          3 个示例勋表架
    _交换/out/美术素材_勋表/ribbons_catalog.jpg  20 枚总览图鉴
    _交换/out/美术素材_勋表/medals_meta.json     数据表导出
改造说明见 _交换/美术素材_使用说明.md。
"""
import json
import math
import os
import random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont


# ---------------------------------------------------------------------------
# 1. 20 枚勋章简略章定义
#    stripes: 水平条纹列表 [(hex_color, relative_width), ...]
#    device:  ("none" | "star" | "crown" | "cross" | "eye" | "laurel" |
#              "crossed" | "claw" | "mask" | "shrine" | "burst", hex_color)
# ---------------------------------------------------------------------------
MEDALS = [
    {
        "id": "01_wound",
        "name": "战伤勋章",
        "category": "血火线",
        "stripes": [("#3B3F42", 0.38), ("#8E1C1C", 0.24), ("#3B3F42", 0.38)],
        "device": ("cross", "#222426"),
    },
    {
        "id": "02_service",
        "name": "服役奖章",
        "category": "资历线",
        "stripes": [("#6B7075", 0.10), ("#4F5D46", 0.80), ("#6B7075", 0.10)],
        "device": ("none", "#D4AF37"),
    },
    {
        "id": "03_iron_star",
        "name": "铁星勋章",
        "category": "战功线",
        "stripes": [
            ("#55595C", 0.34),
            ("#9E2424", 0.08),
            ("#E6E2D8", 0.08),
            ("#9E2424", 0.08),
            ("#55595C", 0.42),
        ],
        "device": ("star", "#3A3D40"),
    },
    {
        "id": "04_golden_crown",
        "name": "金冠奖章",
        "category": "国王真理",
        "stripes": [("#C9A227", 0.14), ("#3E235C", 0.72), ("#C9A227", 0.14)],
        "device": ("crown", "#E3BE42"),
    },
    {
        "id": "05_kinship",
        "name": "血亲纪念章",
        "category": "母亲真理",
        "stripes": [("#A8382B", 0.30), ("#F2ECE1", 0.40), ("#A8382B", 0.30)],
        "device": ("cross", "#D8DCE0"),
    },
    {
        "id": "06_white_pupil",
        "name": "白瞳科研奖章",
        "category": "学者真理",
        "stripes": [("#1E3A5F", 0.34), ("#EAF2F8", 0.32), ("#1E3A5F", 0.34)],
        "device": ("eye", "#DCE6F1"),
    },
    {
        "id": "07_unit_merit",
        "name": "优异军团章",
        "category": "集体线",
        "stripes": [("#4F5D46", 0.50), ("#C9A227", 0.50)],
        "device": ("laurel", "#B8862D"),
    },
    {
        "id": "08_assault",
        "name": "突击作战奖章",
        "category": "战功线",
        "stripes": [("#C84B21", 0.14), ("#26282A", 0.72), ("#C84B21", 0.14)],
        "device": ("crossed", "#D6DCE0"),
    },
    {
        "id": "09_great_assault",
        "name": "大突击行动纪念章",
        "category": "远征线",
        "stripes": [("#7A284B", 0.40), ("#D9D2C5", 0.20), ("#7A284B", 0.40)],
        "device": ("crossed", "#E5E0D5"),
    },
    {
        "id": "10_sharpshooter",
        "name": "神射手奖章",
        "category": "战功线",
        "stripes": [("#2D4739", 0.44), ("#D4AF37", 0.12), ("#2D4739", 0.44)],
        "device": ("star", "#E3BE42"),
    },
    {
        "id": "11_iron_claw",
        "name": "铁爪突击章",
        "category": "战功线",
        "stripes": [
            ("#63686C", 0.22),
            ("#8E1C1C", 0.09),
            ("#63686C", 0.10),
            ("#8E1C1C", 0.09),
            ("#63686C", 0.10),
            ("#8E1C1C", 0.09),
            ("#63686C", 0.31),
        ],
        "device": ("claw", "#363A3D"),
    },
    {
        "id": "12_saint_leme",
        "name": "圣勒梅奖章",
        "category": "远征线",
        "stripes": [("#222426", 0.14), ("#C49A28", 0.72), ("#222426", 0.14)],
        "device": ("mask", "#3A3D40"),
    },
    {
        "id": "13_blood_claw",
        "name": "近战奖章（血爪章）",
        "category": "血火线",
        "stripes": [("#3B526B", 0.16), ("#7A1818", 0.68), ("#3B526B", 0.16)],
        "device": ("crossed", "#8E1C1C"),
    },
    {
        "id": "14_loyal_guard",
        "name": "忠诚守护勋章",
        "category": "国王真理",
        "stripes": [
            ("#3A4754", 0.36),
            ("#C9A227", 0.08),
            ("#3A4754", 0.12),
            ("#C9A227", 0.08),
            ("#3A4754", 0.36),
        ],
        "device": ("crown", "#B8862D"),
    },
    {
        "id": "15_loyal_service",
        "name": "忠诚服役章",
        "category": "资历线",
        "stripes": [("#C9A227", 0.20), ("#232527", 0.60), ("#C9A227", 0.20)],
        "device": ("laurel", "#E3BE42"),
    },
    {
        "id": "16_tundra_exp",
        "name": "霜原远征章",
        "category": "远征线",
        "stripes": [("#E8EEF2", 0.28), ("#6B8299", 0.44), ("#E8EEF2", 0.28)],
        "device": ("star", "#DCE6F1"),
    },
    {
        "id": "17_anti_sorcery",
        "name": "破魔奖章",
        "category": "反法术线",
        "stripes": [
            ("#C9A227", 0.20),
            ("#3E235C", 0.20),
            ("#C9A227", 0.20),
            ("#3E235C", 0.20),
            ("#C9A227", 0.20),
        ],
        "device": ("shrine", "#E8EEF2"),
    },
    {
        "id": "18_three_campaigns",
        "name": "征战三席勋章",
        "category": "最高荣誉",
        "stripes": [
            ("#C9A227", 0.22),
            ("#8E1C1C", 0.10),
            ("#C9A227", 0.12),
            ("#8E1C1C", 0.10),
            ("#C9A227", 0.12),
            ("#8E1C1C", 0.10),
            ("#C9A227", 0.24),
        ],
        "device": ("burst", "#E3BE42"),
    },
    {
        "id": "19_three_truths_hero",
        "name": "三大真理英勇勋章",
        "category": "最高荣誉",
        "stripes": [("#A8382B", 0.34), ("#3E235C", 0.33), ("#1E3A5F", 0.33)],
        "device": ("shrine", "#E3BE42"),
    },
    {
        "id": "20_empire_star",
        "name": "帝国星芒勋章",
        "category": "最高荣誉",
        "stripes": [
            ("#C9A227", 0.20),
            ("#9E2424", 0.05),
            ("#F7F4EC", 0.50),
            ("#9E2424", 0.05),
            ("#C9A227", 0.20),
        ],
        "device": ("burst", "#E3BE42"),
    },
]


def hex_to_rgba(hex_str: str, alpha: int = 255) -> tuple[int, int, int, int]:
    hex_str = hex_str.lstrip("#")
    r, g, b = (int(hex_str[i : i + 2], 16) for i in (0, 2, 4))
    return (r, g, b, alpha)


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


def draw_device(
    draw: ImageDraw.ImageDraw,
    cx: float,
    cy: float,
    radius: float,
    kind: str,
    color_hex: str,
) -> None:
    if kind == "none":
        return

    fill = hex_to_rgba(color_hex, 245)
    outline = (25, 25, 25, 220)
    w_line = max(2, int(radius * 0.14))

    if kind == "star":
        pts = []
        for i in range(10):
            ang = math.radians(-90 + i * 36)
            r = radius if i % 2 == 0 else radius * 0.44
            pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
        draw.polygon(pts, fill=fill, outline=outline)

    elif kind == "burst":
        pts = []
        for i in range(16):
            ang = math.radians(-90 + i * 22.5)
            r = radius * 1.1 if i % 2 == 0 else radius * 0.42
            pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
        draw.polygon(pts, fill=fill, outline=outline)

    elif kind == "crown":
        pts = [
            (cx - radius, cy + radius * 0.65),
            (cx - radius, cy - radius * 0.35),
            (cx - radius * 0.45, cy + radius * 0.1),
            (cx, cy - radius * 0.7),
            (cx + radius * 0.45, cy + radius * 0.1),
            (cx + radius, cy - radius * 0.35),
            (cx + radius, cy + radius * 0.65),
        ]
        draw.polygon(pts, fill=fill, outline=outline)

    elif kind == "cross":
        bar = radius * 0.36
        draw.rectangle(
            [cx - bar, cy - radius * 0.9, cx + bar, cy + radius * 0.9],
            fill=fill,
            outline=outline,
            width=w_line,
        )
        draw.rectangle(
            [cx - radius * 0.9, cy - bar, cx + radius * 0.9, cy + bar],
            fill=fill,
            outline=outline,
            width=w_line,
        )

    elif kind == "crossed":
        d = radius * 0.85
        draw.line(
            [cx - d, cy - d, cx + d, cy + d], fill=outline, width=w_line * 2 + 2
        )
        draw.line(
            [cx - d, cy - d, cx + d, cy + d], fill=fill, width=w_line * 2
        )
        draw.line(
            [cx - d, cy + d, cx + d, cy - d], fill=outline, width=w_line * 2 + 2
        )
        draw.line(
            [cx - d, cy + d, cx + d, cy - d], fill=fill, width=w_line * 2
        )

    elif kind == "eye":
        draw.ellipse(
            [cx - radius, cy - radius * 0.58, cx + radius, cy + radius * 0.58],
            fill=fill,
            outline=outline,
            width=w_line,
        )
        draw.ellipse(
            [cx - radius * 0.32, cy - radius * 0.32, cx + radius * 0.32, cy + radius * 0.32],
            fill=outline,
        )

    elif kind == "laurel":
        draw.arc(
            [cx - radius * 0.9, cy - radius * 0.8, cx + radius * 0.9, cy + radius * 0.8],
            start=30,
            end=150,
            fill=fill,
            width=w_line * 2,
        )
        draw.arc(
            [cx - radius * 0.9, cy - radius * 0.8, cx + radius * 0.9, cy + radius * 0.8],
            start=210,
            end=330,
            fill=fill,
            width=w_line * 2,
        )

    elif kind == "claw":
        for offset in (-0.55, 0.0, 0.55):
            x0 = cx + offset * radius - radius * 0.2
            x1 = cx + offset * radius + radius * 0.25
            draw.line(
                [x0, cy - radius * 0.85, x1, cy + radius * 0.85],
                fill=fill,
                width=w_line * 2,
            )

    elif kind == "mask":
        draw.rounded_rectangle(
            [cx - radius * 0.8, cy - radius * 0.75, cx + radius * 0.8, cy + radius * 0.75],
            radius=radius * 0.35,
            fill=fill,
            outline=outline,
            width=w_line,
        )
        draw.ellipse(
            [cx - radius * 0.5, cy - radius * 0.3, cx - radius * 0.15, cy + radius * 0.05],
            fill=outline,
        )
        draw.ellipse(
            [cx + radius * 0.15, cy - radius * 0.3, cx + radius * 0.5, cy + radius * 0.05],
            fill=outline,
        )

    elif kind == "shrine":
        pts = [
            (cx, cy - radius * 0.95),
            (cx - radius * 0.9, cy + radius * 0.75),
            (cx + radius * 0.9, cy + radius * 0.75),
        ]
        draw.polygon(pts, fill=fill, outline=outline)


def render_ribbon(
    medal: dict,
    width: int = 700,
    height: int = 200,
    weathering: float = 0.25,
    seed: int = 42,
) -> Image.Image:
    """生成单枚简略章高清透明 PNG（默认 700x200，对应 35mm x 10mm 比例）。"""
    rng = random.Random(f"{seed}_{medal['id']}")
    base = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(base)

    # 绘制水平色带（按标准勋表方向横向排列）
    cursor_x = 0.0
    for color_hex, ratio in medal["stripes"]:
        seg_w = width * ratio
        x0 = int(round(cursor_x))
        x1 = int(round(cursor_x + seg_w))
        draw.rectangle([x0, 0, x1, height], fill=hex_to_rgba(color_hex, 255))
        cursor_x += seg_w

    # 织物经纬细纹
    weave = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    w_draw = ImageDraw.Draw(weave)
    for y in range(0, height, 4):
        w_draw.line([(0, y), (width, y)], fill=(255, 255, 255, 14), width=1)
        w_draw.line([(0, y + 2), (width, y + 2)], fill=(0, 0, 0, 18), width=1)
    for x in range(0, width, 6):
        w_draw.line([(x, 0), (x, height)], fill=(0, 0, 0, 10), width=1)
    base = Image.alpha_composite(base, weave)

    # 轻微战损/泥渍做旧
    if weathering > 0:
        grime = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        g_draw = ImageDraw.Draw(grime)
        specks = int(120 * weathering)
        for _ in range(specks):
            px = rng.randint(0, width)
            py = rng.randint(0, height)
            rad = rng.randint(2, 7)
            g_draw.ellipse(
                [px - rad, py - rad, px + rad, py + rad],
                fill=(62, 52, 41, int(45 * weathering)),
            )
        grime = grime.filter(ImageFilter.GaussianBlur(radius=1.5))
        base = Image.alpha_composite(base, grime)

    # 中央微型金属缀饰
    kind, dev_color = medal["device"]
    draw_device(
        ImageDraw.Draw(base),
        cx=width * 0.5,
        cy=height * 0.5,
        radius=height * 0.28,
        kind=kind,
        color_hex=dev_color,
    )

    # 金属边框与立体高光
    border_draw = ImageDraw.Draw(base)
    border_draw.rectangle(
        [2, 2, width - 3, height - 3],
        outline=(212, 175, 55, 190),
        width=4,
    )
    border_draw.line([(4, 5), (width - 5, 5)], fill=(255, 255, 255, 70), width=2)
    border_draw.line(
        [(4, height - 5), (width - 5, height - 5)], fill=(0, 0, 0, 95), width=2
    )

    return base


def build_ribbon_rack(
    medal_ids: list[str],
    output_path: Path,
    cols: int = 3,
    ribbon_w: int = 350,
    ribbon_h: int = 100,
    gap: int = 14,
    pad: int = 24,
) -> None:
    """将指定勋章 ID 列表拼成多排勋表架 PNG。"""
    lookup = {m["id"]: m for m in MEDALS}
    selected = [lookup[mid] for mid in medal_ids if mid in lookup]
    if not selected:
        return

    rows = math.ceil(len(selected) / cols)
    rack_w = pad * 2 + cols * ribbon_w + max(0, cols - 1) * gap
    rack_h = pad * 2 + rows * ribbon_h + max(0, rows - 1) * gap

    rack = Image.new("RGBA", (rack_w, rack_h), (28, 26, 24, 245))
    draw = ImageDraw.Draw(rack)
    draw.rectangle(
        [6, 6, rack_w - 7, rack_h - 7],
        outline=(184, 134, 45, 210),
        width=3,
    )

    for idx, m in enumerate(selected):
        r = idx // cols
        c = idx % cols
        x = pad + c * (ribbon_w + gap)
        y = pad + r * (ribbon_h + gap)
        icon = render_ribbon(m, width=ribbon_w, height=ribbon_h)
        rack.alpha_composite(icon, (x, y))

    rack.save(output_path)


def build_catalog_sheet(ribbon_dir: Path, output_path: Path) -> None:
    """生成 20 枚简略章总览图鉴（4 列 x 5 行），方便规则书排版查阅。"""
    cols, rows = 4, 5
    cell_w, cell_h = 420, 175
    sheet = Image.new(
        "RGBA", (cols * cell_w + 40, rows * cell_h + 40), (244, 238, 225, 255)
    )
    draw = ImageDraw.Draw(sheet)
    font = load_font(20)

    for idx, m in enumerate(MEDALS):
        r = idx // cols
        c = idx % cols
        x0 = 20 + c * cell_w
        y0 = 20 + r * cell_h

        draw.rectangle(
            [x0 + 6, y0 + 6, x0 + cell_w - 6, y0 + cell_h - 6],
            fill=(250, 246, 238, 255),
            outline=(165, 152, 132, 255),
            width=2,
        )

        rib = Image.open(ribbon_dir / f"{m['id']}.png").resize((240, 68))
        sheet.alpha_composite(rib, (x0 + (cell_w - 240) // 2, y0 + 20))

        label = f"{m['name']} · {m['category']}"
        bbox = draw.textbbox((0, 0), label, font=font)
        tw = bbox[2] - bbox[0]
        draw.text(
            (x0 + (cell_w - tw) // 2, y0 + 102),
            label,
            fill=(38, 34, 30, 255),
            font=font,
        )

    sheet.convert("RGB").save(output_path, quality=95)


def main() -> None:
    out_root = Path(__file__).resolve().parents[1] / "_交换" / "out" / "美术素材_勋表"
    single_dir = out_root / "ribbons"
    racks_dir = out_root / "racks"
    single_dir.mkdir(parents=True, exist_ok=True)
    racks_dir.mkdir(parents=True, exist_ok=True)

    # 1. 批量生成 20 枚高清单枚简略章
    for m in MEDALS:
        img = render_ribbon(m, width=700, height=200, weathering=0.25)
        img.save(single_dir / f"{m['id']}.png")

    # 2. 生成示例角色勋表架（可按需改成你的 NPC / 玩家角色）
    sample_racks = {
        "cavalry_major": [
            "15_loyal_service",
            "13_blood_claw",
            "18_three_campaigns",
            "03_iron_star",
            "04_golden_crown",
            "02_service",
        ],
        "tundra_vet": [
            "16_tundra_exp",
            "17_anti_sorcery",
            "05_kinship",
            "12_saint_leme",
            "01_wound",
            "07_unit_merit",
        ],
        "gas_conscript": [
            "02_service",
        ],
    }
    for name, ids in sample_racks.items():
        build_ribbon_rack(ids, racks_dir / f"rack_{name}.png", cols=3)

    # 3. 生成总览图鉴
    build_catalog_sheet(single_dir, out_root / "ribbons_catalog.jpg")

    # 4. 导出 JSON 清单方便后续其他脚本读取
    (out_root / "medals_meta.json").write_text(
        json.dumps(MEDALS, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"完成！共生成 {len(MEDALS)} 枚勋章，输出目录：{out_root.resolve()}")


if __name__ == "__main__":
    main()
