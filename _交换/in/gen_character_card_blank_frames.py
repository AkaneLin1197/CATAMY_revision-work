#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成角色卡正反面空白框格版。

本脚本只负责版面骨架：不绘制栏位名称、标题文字、规则说明、技能名或创伤效果。
运行脚本后会在输出目录生成两张 PNG；本轮仅交付此 Python 源文件，不执行图片生成。

依赖：Pillow（pip install pillow）
默认输入：脚本同目录下的「卡1.webp」（正面）与「卡2.webp」（背面）。
也可通过命令行参数指定输入文件和输出目录。
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Literal

try:
    from PIL import Image, ImageDraw
except ImportError as exc:  # pragma: no cover - 由使用者环境决定
    raise SystemExit("缺少 Pillow，请先运行：python -m pip install pillow") from exc


# ---------------------------------------------------------------------------
# 页面与视觉常量
# ---------------------------------------------------------------------------

PAGE_SIZE = (1414, 2000)
PAGE_W, PAGE_H = PAGE_SIZE
# 1414 × 2000 对应 A4 纵向约 171 DPI；不把原图虚标为 300 DPI。
OUTPUT_DPI = (171, 171)

PAPER = (255, 253, 252)
INK = (57, 51, 42)
GRID = (83, 74, 61)
LIGHT = (190, 183, 169)
HEADER_FILL = (237, 231, 216)
CELL_FILL = (255, 253, 249)

# 版面共用边界。所有坐标均以 1414 × 2000 原图像素为单位。
LEFT = 88
RIGHT = 1324


# ---------------------------------------------------------------------------
# 通用绘图函数
# ---------------------------------------------------------------------------

Rect = tuple[int, int, int, int]
ColorMode = Literal["red", "green", "blue", "gold"]


def draw_box(
    draw: ImageDraw.ImageDraw,
    rect: Rect,
    *,
    width: int = 2,
    outline: tuple[int, int, int] = GRID,
    fill: tuple[int, int, int] | None = None,
) -> None:
    """绘制矩形框。"""
    draw.rectangle(rect, outline=outline, width=width, fill=fill)


def draw_panel(
    draw: ImageDraw.ImageDraw,
    rect: Rect,
    *,
    band_height: int,
    width: int = 3,
) -> None:
    """绘制带空白标题带的区块；标题带只保留底色和边框，不写文字。"""
    x1, y1, x2, y2 = rect
    draw.rectangle((x1, y1, x2, y2), fill=CELL_FILL, outline=INK, width=width)
    band_bottom = min(y1 + band_height, y2 - 1)
    draw.rectangle((x1 + 1, y1 + 1, x2 - 1, band_bottom), fill=HEADER_FILL)
    draw.line((x1, band_bottom, x2, band_bottom), fill=GRID, width=2)


def draw_hline(
    draw: ImageDraw.ImageDraw,
    x1: int,
    x2: int,
    y: int,
    *,
    fill: tuple[int, int, int] = GRID,
    width: int = 1,
) -> None:
    draw.line((x1, y, x2, y), fill=fill, width=width)


def draw_vline(
    draw: ImageDraw.ImageDraw,
    x: int,
    y1: int,
    y2: int,
    *,
    fill: tuple[int, int, int] = GRID,
    width: int = 1,
) -> None:
    draw.line((x, y1, x, y2), fill=fill, width=width)


def draw_checkbox(
    draw: ImageDraw.ImageDraw,
    x: int,
    y: int,
    size: int = 18,
) -> None:
    draw.rectangle(
        (x, y, x + size, y + size),
        outline=INK,
        width=2,
        fill=CELL_FILL,
    )


def draw_writing_lines(
    draw: ImageDraw.ImageDraw,
    rect: Rect,
    count: int,
    *,
    inset: int = 14,
    color: tuple[int, int, int] = LIGHT,
    width: int = 1,
) -> None:
    """在指定区域内等距放置书写横线。"""
    x1, y1, x2, y2 = rect
    usable_height = y2 - y1
    for index in range(1, count + 1):
        y = round(y1 + usable_height * index / (count + 1))
        draw_hline(draw, x1 + inset, x2 - inset, y, fill=color, width=width)


def draw_grid_rows(
    draw: ImageDraw.ImageDraw,
    x1: int,
    x2: int,
    y1: int,
    y2: int,
    rows: int,
    *,
    width: int = 1,
) -> list[int]:
    """绘制等高横向分隔线，并返回每一行的起始 y 坐标。"""
    row_h = (y2 - y1) / rows
    starts: list[int] = []
    for index in range(rows):
        top = round(y1 + index * row_h)
        bottom = round(y1 + (index + 1) * row_h)
        starts.append(top)
        if index:
            draw_hline(draw, x1, x2, top, width=width)
    return starts


# ---------------------------------------------------------------------------
# 底图与原始装饰提取
# ---------------------------------------------------------------------------


def make_clean_base(source: Image.Image) -> Image.Image:
    """建立干净纸面，只从原图保留页眉、外框、底边和原始裁切线。

    旧表格、旧栏位文字及旧填写线均不保留；它们会由下方的空白框格重新绘制。
    """
    if source.size != PAGE_SIZE:
        raise ValueError(
            f"原图尺寸应为 {PAGE_W}×{PAGE_H}，实际为 {source.width}×{source.height}。"
        )

    canvas = Image.new("RGB", PAGE_SIZE, PAPER)

    # 页眉保留原样：正面包含原卡标题与顶部印章；背面保留原页眉横线。
    canvas.paste(source.crop((0, 0, PAGE_W, 230)), (0, 0))

    # 左右窄边只用于保留原始红色外框，不带入旧表格内容。
    canvas.paste(source.crop((0, 0, 58, PAGE_H)), (0, 0))
    canvas.paste(source.crop((PAGE_W - 58, 0, PAGE_W, PAGE_H)), (PAGE_W - 58, 0))

    # 保留底边外框。
    canvas.paste(source.crop((0, PAGE_H - 42, PAGE_W, PAGE_H)), (0, PAGE_H - 42))

    # 原图中的裁切虚线与剪刀符号放在框格间隔处；此处不承载业务文字。
    cutline_box = (32, 1485, PAGE_W - 32, 1512)
    canvas.paste(source.crop(cutline_box), cutline_box[:2])
    return canvas


def _colour_alpha(r: int, g: int, b: int, mode: ColorMode) -> int:
    """按颜色差提取红、绿、蓝印记或金属扣眼，保留抗锯齿边缘。"""
    if mode == "red":
        strength = r - max(g, b)
        threshold, scale = 10, 8
    elif mode == "green":
        strength = g - max(r, b)
        threshold, scale = 8, 8
    elif mode == "blue":
        strength = b - max(r, g)
        threshold, scale = 5, 9
    else:  # gold
        # 金属扣眼以暖金/棕色为主，页面底色接近中性白。
        strength = (r - b) + (g - b) // 2
        threshold, scale = 14, 5

    alpha = (strength - threshold) * scale
    return max(0, min(255, alpha))


def overlay_colour_region(
    canvas: Image.Image,
    source: Image.Image,
    rect: Rect,
    mode: ColorMode,
) -> None:
    """从原图指定区域提取单色装饰并叠回新底图，不带回黑色旧文字。"""
    x1, y1, x2, y2 = rect
    crop = source.crop(rect).convert("RGBA")
    pixels = crop.load()
    for y in range(crop.height):
        for x in range(crop.width):
            r, g, b, _ = pixels[x, y]
            pixels[x, y] = (r, g, b, _colour_alpha(r, g, b, mode))
    canvas.alpha_composite(crop, (x1, y1)) if canvas.mode == "RGBA" else canvas.paste(
        crop, (x1, y1), crop
    )


def restore_front_decorations(canvas: Image.Image, source: Image.Image) -> None:
    """恢复正面原有的金属扣眼、手写调令、印章与编号框。"""
    # 两个金属扣眼。
    overlay_colour_region(canvas, source, (72, 212, 158, 296), "gold")
    overlay_colour_region(canvas, source, (326, 598, 416, 690), "gold")

    # 蓝色手写调令；只提取蓝色笔迹，避免恢复旧栏位、横线和底纹。
    overlay_colour_region(canvas, source, (220, 710, 1170, 830), "blue")

    # 大型红色人事印章、绿色审查/批准印记。
    overlay_colour_region(canvas, source, (1125, 615, 1380, 865), "red")
    overlay_colour_region(canvas, source, (850, 770, 1210, 865), "green")

    # 技能培训中心红章、右侧小红章、底部蓝色编号章。
    overlay_colour_region(canvas, source, (730, 1370, 930, 1510), "red")
    overlay_colour_region(canvas, source, (1290, 1490, 1375, 1580), "red")
    overlay_colour_region(canvas, source, (1165, 1810, 1388, 1940), "blue")


def restore_back_decorations(canvas: Image.Image, source: Image.Image) -> None:
    """恢复背面原有的金属扣眼和红色印章。"""
    overlay_colour_region(canvas, source, (72, 212, 158, 296), "gold")
    overlay_colour_region(canvas, source, (326, 530, 416, 625), "gold")
    # 该印章压在从军前经历区左上方；只恢复红色印泥，不恢复旧标题文字。
    overlay_colour_region(canvas, source, (54, 555, 255, 715), "red")


# ---------------------------------------------------------------------------
# 正面：只绘制框格，不写任何业务文字
# ---------------------------------------------------------------------------


def draw_front_frame(canvas: Image.Image) -> Image.Image:
    draw = ImageDraw.Draw(canvas)

    # 1) 照片、身份、思维与营部技能区。
    draw_box(draw, (88, 238, 296, 540), width=3, fill=CELL_FILL)

    draw_panel(draw, (306, 238, 654, 540), band_height=40)
    identity_top = 278
    identity_bottom = 540
    identity_row_h = (identity_bottom - identity_top) / 5
    for index in range(1, 5):
        y = round(identity_top + identity_row_h * index)
        draw_hline(draw, 306, 654, y, width=2)
    # 军衔与等级后续需要分开填写，先保留一条内部竖分隔。
    draw_vline(draw, 475, round(identity_top + identity_row_h * 3), round(identity_top + identity_row_h * 4), fill=LIGHT, width=1)

    draw_box(draw, (664, 238, 1324, 540), width=3, fill=CELL_FILL)
    draw.rectangle((665, 239, 1323, 273), fill=HEADER_FILL)
    draw_hline(draw, 664, 1324, 273, width=2)
    draw_writing_lines(draw, (676, 276, 1312, 384), 3)
    draw.rectangle((665, 392, 1323, 426), fill=HEADER_FILL)
    draw_hline(draw, 664, 1324, 392, width=2)
    draw_hline(draw, 664, 1324, 426, width=2)
    draw_writing_lines(draw, (676, 429, 1312, 539), 3)

    # 2) 生命值与两个独立点数区。
    draw_box(draw, (88, 850, 914, 950), width=3, fill=CELL_FILL)
    for row in range(2):
        for col in range(20):
            draw_checkbox(draw, 220 + col * 33, 866 + row * 40, 22)

    draw_box(draw, (924, 850, 1324, 950), width=3, fill=CELL_FILL)
    draw_vline(draw, 1124, 850, 950, width=2)
    for x1, x2 in ((924, 1124), (1124, 1324)):
        draw.rectangle((x1 + 1, 851, x2 - 1, 882), fill=HEADER_FILL)
        draw_hline(draw, x1, x2, 882, width=1)
        draw_box(draw, (x1 + 24, 895, x2 - 24, 932), width=1, outline=GRID, fill=CELL_FILL)

    # 3) 左下：18 个子属性位置。保留六行×三列结构，但不印名称与算式。
    left_panel = (88, 970, 730, 1480)
    draw_panel(draw, left_panel, band_height=34)
    body_top, body_bottom = 1004, 1480
    gutter_x = 164
    draw_vline(draw, gutter_x, body_top, body_bottom, width=1)
    col_bounds = (gutter_x, 353, 542, 730)
    for x in col_bounds[1:-1]:
        draw_vline(draw, x, body_top, body_bottom, fill=LIGHT, width=1)

    row_starts = draw_grid_rows(draw, LEFT, 730, body_top, body_bottom, 6, width=1)
    row_h = (body_bottom - body_top) / 6
    for row, y1 in enumerate(row_starts):
        y2 = round(body_top + (row + 1) * row_h)
        for col in range(3):
            x1 = col_bounds[col] + 9
            x2 = col_bounds[col + 1] - 9
            # 每个子属性保留两个空白数值格。
            gap = 8
            cell_w = x2 - x1
            first_w = (cell_w - gap) * 0.43
            second_w = cell_w - gap - first_w
            box_y1 = y1 + 48
            box_y2 = min(y2 - 7, box_y1 + 19)
            draw_box(draw, (x1, box_y1, round(x1 + first_w), box_y2), width=1, outline=LIGHT, fill=CELL_FILL)
            draw_box(draw, (round(x1 + first_w + gap), box_y1, x2, box_y2), width=1, outline=LIGHT, fill=CELL_FILL)

    # 4) 右下：主要属性/修正表。
    attr_panel = (940, 970, 1324, 1255)
    draw_panel(draw, attr_panel, band_height=34)
    attr_top, attr_bottom = 1004, 1255
    attr_rows = 10
    row_h = (attr_bottom - attr_top) / attr_rows
    for index in range(1, attr_rows):
        draw_hline(draw, 940, 1324, round(attr_top + index * row_h), width=1)

    # 六项主要属性：预留等级与加值两个独立栏。
    draw_vline(draw, 1074, attr_top, round(attr_top + 6 * row_h), width=1)
    draw_vline(draw, 1198, attr_top, round(attr_top + 6 * row_h), width=1)

    # 移动力与闪避：各自预留单独填写区域。
    draw_vline(draw, 1160, round(attr_top + 6 * row_h), round(attr_top + 8 * row_h), fill=LIGHT, width=1)

    # 护甲：头、躯干、臂、腿四格。
    armor_y1 = round(attr_top + 8 * row_h)
    armor_y2 = round(attr_top + 9 * row_h)
    for index in range(1, 4):
        draw_vline(draw, 940 + round(384 * index / 4), armor_y1, armor_y2, fill=LIGHT, width=1)

    # 士气：五个状态勾选位。
    morale_y1 = armor_y2
    morale_y2 = attr_bottom
    for index in range(5):
        x = 965 + index * 70
        draw_checkbox(draw, x, morale_y1 + 5, 13)

    # 5) 攻击速查：六列、三行，列标题暂留空。
    attack_panel = (940, 1270, 1324, 1480)
    draw_panel(draw, attack_panel, band_height=28)
    table_top = 1298
    column_header_bottom = 1325
    draw.rectangle((941, table_top, 1323, column_header_bottom), fill=HEADER_FILL)
    draw_hline(draw, 940, 1324, column_header_bottom, width=1)
    col_x = (940, 1035, 1097, 1159, 1221, 1273, 1324)
    for x in col_x[1:-1]:
        draw_vline(draw, x, table_top, 1480, width=1)
    content_row_h = (1480 - column_header_bottom) / 3
    for row in range(1, 3):
        draw_hline(draw, 940, 1324, round(column_header_bottom + row * content_row_h), width=1)
    for row in range(3):
        y1 = round(column_header_bottom + row * content_row_h) + 12
        y2 = min(round(column_header_bottom + (row + 1) * content_row_h) - 10, y1 + 24)
        for col in range(6):
            draw_box(draw, (col_x[col] + 5, y1, col_x[col + 1] - 5, y2), width=1, outline=LIGHT, fill=CELL_FILL)

    # 6) 配发装备：增加到六行；三列框格，列名留空。
    equip_panel = (88, 1530, 1324, 1920)
    draw_panel(draw, equip_panel, band_height=36)
    equip_header_bottom = 1596
    draw.rectangle((89, 1567, 1323, equip_header_bottom), fill=HEADER_FILL)
    draw_hline(draw, 88, 1324, equip_header_bottom, width=1)
    equip_cols = (88, 840, 1090, 1324)
    for x in equip_cols[1:-1]:
        draw_vline(draw, x, 1567, 1920, width=1)
    equip_row_h = (1920 - equip_header_bottom) / 6
    for row in range(1, 7):
        draw_hline(draw, 88, 1324, round(equip_header_bottom + row * equip_row_h), width=1)

    return canvas


# ---------------------------------------------------------------------------
# 背面：只绘制框格，不写任何业务文字
# ---------------------------------------------------------------------------


def draw_back_frame(canvas: Image.Image) -> Image.Image:
    draw = ImageDraw.Draw(canvas)

    # 1) 顶部三格。
    left_box = (88, 238, 430, 552)
    middle_box = (430, 238, 982, 552)
    right_box = (982, 238, 1324, 552)
    draw_panel(draw, left_box, band_height=42)
    draw_panel(draw, middle_box, band_height=42)
    draw_panel(draw, right_box, band_height=42)

    # 左侧长期记录留五条书写线。
    draw_writing_lines(draw, (100, 288, 418, 542), 5)

    # 中间 12 个勾选位，按两列×六行留空。
    draw_vline(draw, 706, 280, 552, fill=LIGHT, width=1)
    for row in range(6):
        y = 294 + row * 40
        draw_checkbox(draw, 448, y + 3, 17)
        draw_checkbox(draw, 726, y + 3, 17)

    # 右侧两项点数记录。
    draw_hline(draw, 982, 1324, 395, width=1)
    draw_box(draw, (1000, 300, 1306, 356), width=2, fill=CELL_FILL)
    draw_box(draw, (1000, 426, 1306, 482), width=2, fill=CELL_FILL)

    # 2) 从军前经历区域。
    history_panel = (88, 572, 1324, 825)
    draw_panel(draw, history_panel, band_height=44)
    draw_writing_lines(draw, (100, 622, 1312, 814), 5)

    # 3) 创伤区域：24 个空白条目，分两列各 12 行。
    trauma_panel = (88, 844, 1324, 1480)
    draw_panel(draw, trauma_panel, band_height=44)
    # 预留规则说明/触发条件的两行空白，不预填任何文字。
    trigger_top, trigger_bottom = 888, 940
    draw_writing_lines(draw, (100, trigger_top, 1312, trigger_bottom), 2)

    list_top, list_bottom = trigger_bottom, 1480
    mid_x = 706
    draw_vline(draw, mid_x, list_top, list_bottom, width=2)
    row_h = (list_bottom - list_top) / 12
    for row in range(12):
        y1 = round(list_top + row * row_h)
        y2 = round(list_top + (row + 1) * row_h)
        if row:
            draw_hline(draw, 88, 1324, y1, width=1)
        for x1, x2 in ((88, mid_x), (mid_x, 1324)):
            draw_checkbox(draw, x1 + 10, y1 + 12, 17)
            # 每条保留两条手写横线，后续可分别填名称与效果。
            draw_hline(draw, x1 + 38, x2 - 12, y1 + 17, fill=LIGHT, width=1)
            if y1 + 34 < y2 - 3:
                draw_hline(draw, x1 + 38, x2 - 12, y1 + 34, fill=LIGHT, width=1)

    # 4) 技能区：暂不固定技能数量或六列布局，只保留五个等级档位的空白行。
    skill_panel = (88, 1530, 1324, 1923)
    draw_panel(draw, skill_panel, band_height=42)
    skill_top, skill_bottom = 1572, 1923
    draw_grid_rows(draw, 88, 1324, skill_top, skill_bottom, 5, width=1)

    return canvas


# ---------------------------------------------------------------------------
# 路径与命令行
# ---------------------------------------------------------------------------


def find_default_source(base_dir: Path, stem: str) -> Path:
    """在脚本目录及常见交换目录中查找卡片原图。"""
    names = (f"{stem}.webp", f"{stem}.png", f"{stem}.jpg", f"{stem}.jpeg")
    candidate_dirs = (
        base_dir,
        base_dir / "_交换" / "out",
        base_dir.parent / "_交换" / "out",
        base_dir.parent,
    )
    for directory in candidate_dirs:
        for name in names:
            candidate = directory / name
            if candidate.is_file():
                return candidate
    raise FileNotFoundError(
        f"未找到 {stem} 原图。请把 {names[0]} 放到脚本同目录，"
        f"或使用命令行参数显式指定。"
    )


def parse_args() -> argparse.Namespace:
    base_dir = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(
        description="绘制角色卡空白框格版（仅生成版面骨架，不填业务文字）。"
    )
    parser.add_argument(
        "--front-source",
        type=Path,
        default=None,
        help="正面原图路径；默认查找卡1.webp。",
    )
    parser.add_argument(
        "--back-source",
        type=Path,
        default=None,
        help="背面原图路径；默认查找卡2.webp。",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=base_dir / "rev_tmp" / "角色卡_空白框格",
        help="PNG 输出目录。",
    )
    return parser.parse_args()


def load_source(path: Path, label: str) -> Image.Image:
    if not path.is_file():
        raise FileNotFoundError(f"{label}原图不存在：{path}")
    try:
        image = Image.open(path).convert("RGB")
    except Exception as exc:
        raise RuntimeError(f"无法读取{label}原图：{path}\n{exc}") from exc
    if image.size != PAGE_SIZE:
        raise ValueError(
            f"{label}原图尺寸必须为 {PAGE_W}×{PAGE_H}，"
            f"当前是 {image.width}×{image.height}：{path}"
        )
    return image


def main() -> None:
    args = parse_args()
    base_dir = Path(__file__).resolve().parent

    front_path = args.front_source or find_default_source(base_dir, "卡1")
    back_path = args.back_source or find_default_source(base_dir, "卡2")

    front_source = load_source(front_path, "正面")
    back_source = load_source(back_path, "背面")

    front_canvas = make_clean_base(front_source)
    draw_front_frame(front_canvas)
    restore_front_decorations(front_canvas, front_source)

    back_canvas = make_clean_base(back_source)
    draw_back_frame(back_canvas)
    restore_back_decorations(back_canvas, back_source)

    args.out_dir.mkdir(parents=True, exist_ok=True)
    front_output = args.out_dir / "角色卡_正面_空白框格.png"
    back_output = args.out_dir / "角色卡_背面_空白框格.png"

    front_canvas.save(front_output, format="PNG", dpi=OUTPUT_DPI)
    back_canvas.save(back_output, format="PNG", dpi=OUTPUT_DPI)

    print("空白框格版已生成：")
    print(f"  正面：{front_output}")
    print(f"  背面：{back_output}")
    print(f"  尺寸：{PAGE_W}×{PAGE_H} px；DPI 元数据：{OUTPUT_DPI[0]}")


if __name__ == "__main__":
    main()
