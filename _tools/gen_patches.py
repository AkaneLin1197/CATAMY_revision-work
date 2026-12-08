#!/usr/bin/env python3
"""20 个营部袖标（臂章）批量生成器。

来源：Gemini 2026-12-08 方案稿；本机管理员实测跑通后入库，逻辑未改动。
依赖：Pillow（DSH 自带运行时已含，无需另装）。
用法：
    "C:/Users/huawei/.dsh/dsh-runtimes/dsh-next-primary-runtime/dependencies/python/python.exe" _tools/gen_patches.py
产物（路径按脚本位置解析，parents[1] = 修订版/）：
    _交换/out/美术素材_营部袖标/patches/*.png        20 枚袖标 512x512 透明 PNG
    _交换/out/美术素材_营部袖标/patches_catalog.jpg  20 枚总览图鉴
    _交换/out/美术素材_营部袖标/units_meta.json      数据表导出
改造说明见 _交换/美术素材_使用说明.md。
"""
import json
import math
import os
import random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont


# ---------------------------------------------------------------------------
# 20 个营部袖标定义
#   tier:  "普通" | "精锐"（精锐袖章外框会多一圈帝国金镶边）
#   shape: "shield"（盾形） | "roundel"（圆形臂章） | "diamond"（菱形/斜方）
#   bg:    底色 hex
#   band:  横贯/斜贯色带 hex（可为 None）
#   emblem: 中心徽记代号
# ---------------------------------------------------------------------------
UNITS = [
    # --- 标准部队（13） ---
    {
        "id": "01_40th_vigilance",
        "name": "第十二军第四十师警戒营",
        "tier": "普通",
        "shape": "shield",
        "bg": "#3B4A3E",
        "band": "#8E968E",
        "emblem": "eye",
        "emblem_color": "#E6E2D8",
    },
    {
        "id": "02_8th_penal",
        "name": "第十六军第八防卫师惩戒营",
        "tier": "普通",
        "shape": "shield",
        "bg": "#2B2927",
        "band": "#8E1C1C",
        "emblem": "chain",
        "emblem_color": "#C8C2B8",
    },
    {
        "id": "03_2nd_guards_3rd",
        "name": "第二军第二近卫师近卫步兵团第三营",
        "tier": "普通",
        "shape": "shield",
        "bg": "#233554",
        "band": "#C9A227",
        "emblem": "crown",
        "emblem_color": "#E3BE42",
    },
    {
        "id": "04_6th_artillery",
        "name": "第十六军第六师炮兵营",
        "tier": "普通",
        "shape": "roundel",
        "bg": "#33373A",
        "band": "#B84A27",
        "emblem": "cannon",
        "emblem_color": "#E3BE42",
    },
    {
        "id": "05_14th_bridging",
        "name": "第十一军第十四师工程架桥连队",
        "tier": "普通",
        "shape": "shield",
        "bg": "#4A463B",
        "band": "#C9A227",
        "emblem": "bridge",
        "emblem_color": "#DCE2E6",
    },
    {
        "id": "06_14th_medical",
        "name": "第十一军第十四师野战医疗队",
        "tier": "普通",
        "shape": "roundel",
        "bg": "#EAE6DF",
        "band": None,
        "emblem": "cross",
        "emblem_color": "#A82828",
    },
    {
        "id": "07_3rd_vet",
        "name": "第六军第三机动师师属战地兽医分队",
        "tier": "普通",
        "shape": "roundel",
        "bg": "#3E5245",
        "band": "#C49A28",
        "emblem": "horseshoe",
        "emblem_color": "#EAE6DF",
    },
    {
        "id": "08_1st_clerk",
        "name": "第一集团军总参谋部直属文书班下派干事",
        "tier": "普通",
        "shape": "diamond",
        "bg": "#2E3A4A",
        "band": "#D4AF37",
        "emblem": "bolt",
        "emblem_color": "#E6E2D8",
    },
    {
        "id": "09_17th_mounted_rifles",
        "name": "第十七军第一百零三/零四师猎骑兵营",
        "tier": "普通",
        "shape": "shield",
        "bg": "#3A4D38",
        "band": "#7A6A4F",
        "emblem": "star",
        "emblem_color": "#DCE2E6",
    },
    {
        "id": "10_12th_dragoons",
        "name": "第十二军第三十八师龙骑兵营",
        "tier": "普通",
        "shape": "shield",
        "bg": "#464B4F",
        "band": "#3E235C",
        "emblem": "sabers",
        "emblem_color": "#D4AF37",
    },
    {
        "id": "11_2nd_hussar_patrol",
        "name": "第二军第九师骠骑巡逻营",
        "tier": "普通",
        "shape": "diamond",
        "bg": "#2D4739",
        "band": "#C9A227",
        "emblem": "star",
        "emblem_color": "#E3BE42",
    },
    {
        "id": "12_14th_recon",
        "name": "第十四军第二十二师师属侦察连",
        "tier": "普通",
        "shape": "diamond",
        "bg": "#25292C",
        "band": "#6B8299",
        "emblem": "eye",
        "emblem_color": "#DCE6F1",
    },
    {
        "id": "13_40th_chaplains",
        "name": "第十二军第四十师随军修士班",
        "tier": "普通",
        "shape": "shield",
        "bg": "#3E235C",
        "band": "#C9A227",
        "emblem": "shrine",
        "emblem_color": "#F2ECE1",
    },
    # --- 精锐部队（7） ---
    {
        "id": "14_7th_assault",
        "name": "第七军第八师突击营",
        "tier": "精锐",
        "shape": "shield",
        "bg": "#7A1818",
        "band": "#222426",
        "emblem": "sabers",
        "emblem_color": "#E3BE42",
    },
    {
        "id": "15_2nd_tradewind",
        "name": "第二军“信风”快速通讯中队",
        "tier": "精锐",
        "shape": "diamond",
        "bg": "#1E3A5F",
        "band": "#EAF2F8",
        "emblem": "bolt",
        "emblem_color": "#E3BE42",
    },
    {
        "id": "16_stormtroopers",
        "name": "风暴突击队",
        "tier": "精锐",
        "shape": "shield",
        "bg": "#1B1C1E",
        "band": "#8E1C1C",
        "emblem": "skull",
        "emblem_color": "#EAE6DF",
    },
    {
        "id": "17_9th_black_hussars",
        "name": "第九军“黑色的”骠骑兵营",
        "tier": "精锐",
        "shape": "shield",
        "bg": "#18191B",
        "band": "#C9A227",
        "emblem": "sabers",
        "emblem_color": "#E3BE42",
    },
    {
        "id": "18_12th_kamperd_cuirassiers",
        "name": "第十二军第三骑兵师“坎佩德将军”重装骑兵营",
        "tier": "精锐",
        "shape": "shield",
        "bg": "#5A1E24",
        "band": "#C9A227",
        "emblem": "lance",
        "emblem_color": "#E3BE42",
    },
    {
        "id": "19_1st_jaegers",
        "name": "第一集团军直属猎兵营",
        "tier": "精锐",
        "shape": "diamond",
        "bg": "#1E3328",
        "band": "#C9A227",
        "emblem": "star",
        "emblem_color": "#E3BE42",
    },
    {
        "id": "20_9th_proclaimers",
        "name": "第九军独立营「宣圣者」机动反法术营",
        "tier": "精锐",
        "shape": "shield",
        "bg": "#2B193D",
        "band": "#C9A227",
        "emblem": "shrine",
        "emblem_color": "#F7F4EC",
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


def shape_points(shape: str, w: int, h: int, inset: float = 0.0) -> list[tuple[float, float]]:
    mx = w * inset
    my = h * inset
    rw = w - mx * 2
    rh = h - my * 2
    cx, cy = mx + rw * 0.5, my + rh * 0.5

    if shape == "diamond":
        return [
            (cx, my),
            (mx + rw, cy),
            (cx, my + rh),
            (mx, cy),
        ]
    # shield（经典军用盾徽，底部收尖）
    top_y = my
    shoulder_y = my + rh * 0.52
    tip_y = my + rh
    return [
        (mx, top_y),
        (mx + rw, top_y),
        (mx + rw, shoulder_y),
        (cx, tip_y),
        (mx, shoulder_y),
    ]


def draw_emblem(
    draw: ImageDraw.ImageDraw,
    cx: float,
    cy: float,
    rad: float,
    kind: str,
    color_hex: str,
) -> None:
    fill = hex_to_rgba(color_hex, 250)
    dark = (22, 22, 24, 230)
    lw = max(3, int(rad * 0.14))

    if kind == "eye":
        draw.ellipse(
            [cx - rad, cy - rad * 0.56, cx + rad, cy + rad * 0.56],
            fill=fill,
            outline=dark,
            width=lw,
        )
        draw.ellipse(
            [cx - rad * 0.3, cy - rad * 0.3, cx + rad * 0.3, cy + rad * 0.3],
            fill=dark,
        )
    elif kind == "chain":
        draw.ellipse(
            [cx - rad * 0.85, cy - rad * 0.45, cx - rad * 0.05, cy + rad * 0.45],
            outline=fill,
            width=lw * 2,
        )
        draw.ellipse(
            [cx + rad * 0.05, cy - rad * 0.45, cx + rad * 0.85, cy + rad * 0.45],
            outline=fill,
            width=lw * 2,
        )
    elif kind == "crown":
        pts = [
            (cx - rad * 0.9, cy + rad * 0.6),
            (cx - rad * 0.9, cy - rad * 0.3),
            (cx - rad * 0.42, cy + rad * 0.12),
            (cx, cy - rad * 0.72),
            (cx + rad * 0.42, cy + rad * 0.12),
            (cx + rad * 0.9, cy - rad * 0.3),
            (cx + rad * 0.9, cy + rad * 0.6),
        ]
        draw.polygon(pts, fill=fill, outline=dark)
    elif kind == "cannon":
        draw.line(
            [cx - rad * 0.85, cy + rad * 0.45, cx + rad * 0.85, cy - rad * 0.35],
            fill=dark,
            width=lw * 3 + 3,
        )
        draw.line(
            [cx - rad * 0.85, cy + rad * 0.45, cx + rad * 0.85, cy - rad * 0.35],
            fill=fill,
            width=lw * 3,
        )
        draw.ellipse(
            [cx - rad * 0.4, cy + rad * 0.1, cx + rad * 0.3, cy + rad * 0.8],
            fill=fill,
            outline=dark,
            width=lw,
        )
    elif kind == "bridge":
        draw.line(
            [cx - rad * 0.95, cy, cx + rad * 0.95, cy], fill=fill, width=lw * 2
        )
        for dx in (-0.65, -0.22, 0.22, 0.65):
            draw.line(
                [cx + rad * dx, cy, cx + rad * dx, cy + rad * 0.65],
                fill=fill,
                width=lw,
            )
    elif kind == "cross":
        bw = rad * 0.34
        draw.rectangle(
            [cx - bw, cy - rad * 0.9, cx + bw, cy + rad * 0.9],
            fill=fill,
            outline=dark,
            width=2,
        )
        draw.rectangle(
            [cx - rad * 0.9, cy - bw, cx + rad * 0.9, cy + bw],
            fill=fill,
            outline=dark,
            width=2,
        )
    elif kind == "horseshoe":
        draw.arc(
            [cx - rad * 0.78, cy - rad * 0.82, cx + rad * 0.78, cy + rad * 0.82],
            start=130,
            end=410,
            fill=fill,
            width=lw * 2 + 2,
        )
    elif kind == "bolt":
        pts = [
            (cx + rad * 0.2, cy - rad * 0.95),
            (cx - rad * 0.45, cy + rad * 0.05),
            (cx + rad * 0.05, cy + rad * 0.05),
            (cx - rad * 0.25, cy + rad * 0.95),
            (cx + rad * 0.5, cy - rad * 0.1),
            (cx, cy - rad * 0.1),
        ]
        draw.polygon(pts, fill=fill, outline=dark)
    elif kind == "star":
        pts = []
        for i in range(10):
            ang = math.radians(-90 + i * 36)
            r = rad * 0.95 if i % 2 == 0 else rad * 0.42
            pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
        draw.polygon(pts, fill=fill, outline=dark)
    elif kind == "sabers":
        d = rad * 0.82
        draw.line(
            [cx - d, cy - d, cx + d, cy + d], fill=dark, width=lw * 2 + 3
        )
        draw.line(
            [cx - d, cy - d, cx + d, cy + d], fill=fill, width=lw * 2
        )
        draw.line(
            [cx - d, cy + d, cx + d, cy - d], fill=dark, width=lw * 2 + 3
        )
        draw.line(
            [cx - d, cy + d, cx + d, cy - d], fill=fill, width=lw * 2
        )
    elif kind == "lance":
        draw.line(
            [cx - rad * 0.85, cy + rad * 0.85, cx + rad * 0.85, cy - rad * 0.85],
            fill=fill,
            width=lw * 2,
        )
        pts = [
            (cx + rad * 0.95, cy - rad * 0.95),
            (cx + rad * 0.35, cy - rad * 0.75),
            (cx + rad * 0.75, cy - rad * 0.35),
        ]
        draw.polygon(pts, fill=fill, outline=dark)
    elif kind == "shrine":
        pts = [
            (cx, cy - rad * 0.92),
            (cx - rad * 0.88, cy + rad * 0.75),
            (cx + rad * 0.88, cy + rad * 0.75),
        ]
        draw.polygon(pts, fill=fill, outline=dark)
    elif kind == "skull":
        draw.ellipse(
            [cx - rad * 0.65, cy - rad * 0.75, cx + rad * 0.65, cy + rad * 0.35],
            fill=fill,
            outline=dark,
            width=lw,
        )
        draw.rectangle(
            [cx - rad * 0.35, cy + rad * 0.25, cx + rad * 0.35, cy + rad * 0.82],
            fill=fill,
            outline=dark,
            width=lw,
        )
        draw.ellipse(
            [cx - rad * 0.38, cy - rad * 0.32, cx - rad * 0.08, cy + rad * 0.02],
            fill=dark,
        )
        draw.ellipse(
            [cx + rad * 0.08, cy - rad * 0.32, cx + rad * 0.38, cy + rad * 0.02],
            fill=dark,
        )


def render_patch(
    unit: dict,
    size: int = 512,
    weathering: float = 0.22,
    seed: int = 108,
) -> Image.Image:
    rng = random.Random(f"{seed}_{unit['id']}")
    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)

    shape = unit["shape"]
    outer_pts = shape_points(shape, size, size, inset=0.06)

    # 圆形与多边形分开绘制底色遮罩
    mask = Image.new("L", (size, size), 0)
    m_draw = ImageDraw.Draw(mask)
    if shape == "roundel":
        m_draw.ellipse([size * 0.08, size * 0.08, size * 0.92, size * 0.92], fill=255)
    else:
        m_draw.polygon(outer_pts, fill=255)

    body = Image.new("RGBA", (size, size), hex_to_rgba(unit["bg"], 255))
    b_draw = ImageDraw.Draw(body)

    # 可选斜贯/横贯色带
    if unit.get("band"):
        band_col = hex_to_rgba(unit["band"], 235)
        if shape == "roundel":
            b_draw.rectangle(
                [0, size * 0.40, size, size * 0.60], fill=band_col
            )
        else:
            b_draw.polygon(
                [
                    (0, size * 0.36),
                    (size, size * 0.54),
                    (size, size * 0.72),
                    (0, size * 0.54),
                ],
                fill=band_col,
            )

    # 帆布/绣花细纹
    tex = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    t_draw = ImageDraw.Draw(tex)
    for y in range(0, size, 5):
        t_draw.line([(0, y), (size, y)], fill=(255, 255, 255, 12), width=1)
        t_draw.line([(0, y + 2), (size, y + 2)], fill=(0, 0, 0, 16), width=1)
    body = Image.alpha_composite(body, tex)

    # 战损做旧
    if weathering > 0:
        grime = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        g_draw = ImageDraw.Draw(grime)
        for _ in range(int(140 * weathering)):
            px = rng.randint(0, size)
            py = rng.randint(0, size)
            rad = rng.randint(2, 8)
            g_draw.ellipse(
                [px - rad, py - rad, px + rad, py + rad],
                fill=(55, 46, 36, int(42 * weathering)),
            )
        grime = grime.filter(ImageFilter.GaussianBlur(radius=1.6))
        body = Image.alpha_composite(body, grime)

    canvas = Image.composite(body, canvas, mask)
    draw = ImageDraw.Draw(canvas)

    # 中心徽记
    cy = size * (0.45 if shape == "shield" else 0.50)
    draw_emblem(
        draw,
        cx=size * 0.5,
        cy=cy,
        rad=size * 0.17,
        kind=unit["emblem"],
        color_hex=unit["emblem_color"],
    )

    # 绣线外框（精锐加金边）
    border_col = (212, 175, 55, 235) if unit["tier"] == "精锐" else (215, 210, 198, 210)
    border_w = 10 if unit["tier"] == "精锐" else 7
    if shape == "roundel":
        draw.ellipse(
            [size * 0.08, size * 0.08, size * 0.92, size * 0.92],
            outline=border_col,
            width=border_w,
        )
    else:
        draw.polygon(outer_pts, outline=border_col)
        # 加粗多边形轮廓
        for k in range(len(outer_pts)):
            p1 = outer_pts[k]
            p2 = outer_pts[(k + 1) % len(outer_pts)]
            draw.line([p1, p2], fill=border_col, width=border_w)

    return canvas


def build_catalog(patch_dir: Path, output_path: Path) -> None:
    cols, rows = 4, 5
    cell_w, cell_h = 340, 290
    sheet = Image.new(
        "RGBA", (cols * cell_w + 40, rows * cell_h + 40), (244, 238, 225, 255)
    )
    draw = ImageDraw.Draw(sheet)
    font_title = load_font(17)
    font_sub = load_font(15)

    for idx, u in enumerate(UNITS):
        r = idx // cols
        c = idx % cols
        x0 = 20 + c * cell_w
        y0 = 20 + r * cell_h

        card_bg = (252, 248, 238, 255) if u["tier"] == "精锐" else (249, 245, 236, 255)
        card_bd = (184, 134, 45, 255) if u["tier"] == "精锐" else (165, 152, 132, 255)
        draw.rectangle(
            [x0 + 6, y0 + 6, x0 + cell_w - 6, y0 + cell_h - 6],
            fill=card_bg,
            outline=card_bd,
            width=2,
        )

        patch = Image.open(patch_dir / f"{u['id']}.png").resize((170, 170))
        sheet.alpha_composite(patch, (x0 + (cell_w - 170) // 2, y0 + 18))

        short_name = u["name"] if len(u["name"]) <= 16 else u["name"][:15] + "…"
        b1 = draw.textbbox((0, 0), short_name, font=font_title)
        draw.text(
            (x0 + (cell_w - (b1[2] - b1[0])) // 2, y0 + 198),
            short_name,
            fill=(34, 30, 26, 255),
            font=font_title,
        )

        sub = f"【{u['tier']}】"
        b2 = draw.textbbox((0, 0), sub, font=font_sub)
        sub_col = (145, 96, 15, 255) if u["tier"] == "精锐" else (85, 80, 75, 255)
        draw.text(
            (x0 + (cell_w - (b2[2] - b2[0])) // 2, y0 + 226),
            sub,
            fill=sub_col,
            font=font_sub,
        )

    sheet.convert("RGB").save(output_path, quality=95)


def main() -> None:
    out_root = Path(__file__).resolve().parents[1] / "_交换" / "out" / "美术素材_营部袖标"
    patch_dir = out_root / "patches"
    patch_dir.mkdir(parents=True, exist_ok=True)

    for u in UNITS:
        img = render_patch(u, size=512, weathering=0.22)
        img.save(patch_dir / f"{u['id']}.png")

    build_catalog(patch_dir, out_root / "patches_catalog.jpg")
    (out_root / "units_meta.json").write_text(
        json.dumps(UNITS, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"完成！共生成 {len(UNITS)} 枚营部袖标，输出目录：{out_root.resolve()}")


if __name__ == "__main__":
    main()
