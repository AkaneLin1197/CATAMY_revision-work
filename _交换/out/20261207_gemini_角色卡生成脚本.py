#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# ⚠️ 2026-12-08 工作区迁移后本脚本失效：第 51 行 `ROOT = Path(__file__).resolve().parents[2]`
#    少了一层，拼不出 `_Other Documents/刻章/`（该目录在仓库外的工作区根），跑必 FileNotFoundError。
#    卡面任务已由作者收回（作者在可画完成），脚本当前不是活产线，故只加提示不改逻辑。
#    重开卡面时二选一：甲 = 改 parents[3]（把仓库外的 `_Other Documents/` 位置写死，
#    工作区再动一次会再坏）／乙 = 把 `刻章/` 搬进仓库（素材入仓，与底图脚本同等待遇）。
#    处置见 `20261208_lead_回复GEMINI_路径与入库三问.md` §一。
"""生成角色卡正反面「正式稿」——成品 210×285mm，含 3mm 出血。

尺寸规格（2026-12-07 作者定案）
--------------------------------
  成品裁切尺寸：210 × 297 mm（A4 竖版，依 lead《印刷规格.md》）
  出血：每边 3 mm → 印刷尺寸 216 × 303 mm
  安全边距：距成品边 ≥ 10 mm
  位图输出：300 dpi，2551 × 3579 px（含出血）
  矢量输出：SVG（1 用户单位 = 1 mm），可直接交印厂

相对旧版（1414×2000 px @171dpi）的改动
--------------------------------------
  1. 尺寸系统重建：页高按 285mm 重排，页眉横线位置按新比例定位；
  2. 修 P0 缺陷——子属性 36 个填写框原为 3px 高、攻击速查 18 格原为 6px 高，
     铅笔写不进去，现分别放宽到 42px / 40px；
  3. 主要属性框行高由 22.9px 提到 34px，「闪避／护甲／移动力」不再挤压；
  4. 子属性改为 6 列 × 3 行（每系一行），单格获得 56px 高书写区；
  5. 攻击速查 3 行 → 5 行，武器列加宽；
  6. 背面技能区每档 6 格 → 7 格（07 章 1 级档实有 7 个技能）；
  7. 勋章贴章位 32px → 40px，改 4 列 × 3 行并印 1–12 序号；
  8. 创伤勾选框 17px → 20px，士气勾选框 22px → 26px；
  9. 生命值格宽加大到 34px，3 组 × 15 格 = 45 格，标 15/30/45；
 10. 新增 SVG 矢量后端，装饰（印章/笔迹）以原始像素内嵌为独立图层。

依赖：Pillow。运行后生成：
  角色卡_正面_正式稿_300dpi.png / 角色卡_背面_正式稿_300dpi.png
  角色卡_正面_正式稿.svg      / 角色卡_背面_正式稿.svg
"""

from __future__ import annotations

import argparse
import base64
import io
from functools import lru_cache
from pathlib import Path
from typing import Literal

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError as exc:  # pragma: no cover
    raise SystemExit("缺少 Pillow，请先运行：python -m pip install pillow") from exc


# ---------------------------------------------------------------------------
# 尺寸系统
# ---------------------------------------------------------------------------

ROOT = Path(__file__).resolve().parents[2]
MM = 12.0                      # 1 mm = 12 用户单位（SVG 用 mm，PNG 用 px）
BLEED_MM = 3.0
TRIM_W_MM, TRIM_H_MM = 210.0, 297.0   # A4 竖版（lead《印刷规格.md》）
PRINT_W_MM = TRIM_W_MM + BLEED_MM * 2      # 216 mm
PRINT_H_MM = TRIM_H_MM + BLEED_MM * 2      # 291 mm
DPI = 300

# 位图：以出血后的整张纸为画布，300dpi
PX_PER_MM = DPI / 25.4
CANVAS_W = round(PRINT_W_MM * PX_PER_MM)   # 2551
CANVAS_H = round(PRINT_H_MM * PX_PER_MM)   # 3437
BLEED_PX = round(BLEED_MM * PX_PER_MM)     # 35 px

# 出血框（成品区）在位图中的位置
TRIM_X0, TRIM_Y0 = BLEED_PX, BLEED_PX
TRIM_X1, TRIM_Y1 = CANVAS_W - BLEED_PX, CANVAS_H - BLEED_PX
TRIM_W_PX = TRIM_X1 - TRIM_X0
TRIM_H_PX = TRIM_Y1 - TRIM_Y0

# SVG 画布：mm 单位，含出血
SVG_W_MM, SVG_H_MM = PRINT_W_MM, PRINT_H_MM


def mm(value: float) -> int:
    """mm → 位图像素。"""
    return round(value * PX_PER_MM)


def u(value: float) -> float:
    """mm → SVG 用户单位（1 用户单位 = 1 mm）。"""
    return round(value, 3)


# 旧版 1414px 宽的版面比例（内容区 x 34..1379 → 相对整卡）折算到新宽度。
# 旧内容区：x 34..1379（1345px），对应成品 210mm 中同样比例。
# 换算系数 = 成品宽 mm / 旧内容宽 px
OLD_CONTENT_X0, OLD_CONTENT_X1 = 34.0, 1379.0
OLD_CONTENT_W = OLD_CONTENT_X1 - OLD_CONTENT_X0
SCALE_MM_PER_OLD_PX = TRIM_W_MM / OLD_CONTENT_W   # ≈ 0.1562 mm/px


# 章素材目录（原始透明 PNG，RGBA）
SEAL_DIR = ROOT / "_Other Documents" / "刻章"

# 视觉常量
PAPER = (255, 253, 252)
INK = (57, 51, 42)
GRID = (83, 74, 61)
LIGHT = (190, 183, 169)
HEADER_FILL = (237, 231, 216)
CELL_FILL = (255, 253, 249)
ACCENT = (139, 37, 34)
HINT = (198, 192, 180)

REGULAR = "C:/Windows/Fonts/msyh.ttc"        # 正文与表格小字（清晰度优先）
BOLD = "C:/Windows/Fonts/msyhbd.ttc"
SERIF = "C:/Windows/Fonts/simsun.ttc"
# 标题字体：仿宋，中文公文标准字体（Courier 的中文对应物）
# 大字号下笔画不虚，公文感强；小字不可用，笔画会发虚。
TITLE_FONT = "C:/Windows/Fonts/STFANGSO.TTF"

Rect = tuple[float, float, float, float]
ColorMode = Literal["red", "green", "blue", "gold"]


# ---------------------------------------------------------------------------
# 双后端绘图层
# ---------------------------------------------------------------------------

class Canvas:
    """统一封装 PNG 与 SVG 两种输出。

    坐标系一律用「成品区 mm」（左下角为 (0,0) 原点），由后端各自换算：
      PNG：加出血偏移，再乘 px/mm
      SVG：直接用 mm 作为用户单位
    """

    def __init__(self, source: Image.Image, *, header_bottom_mm: float):
        self.source = source
        self.header_bottom_mm = header_bottom_mm
        self.svg: list[str] = []
        self._embeds: dict[str, str] = {}
        self._img = Image.new("RGB", (CANVAS_W, CANVAS_H), PAPER)
        self._draw = ImageDraw.Draw(self._img)
        self._svg_header()

    # -- 坐标换算 ---------------------------------------------------------
    def px(self, x_mm: float, y_mm: float) -> tuple[int, int]:
        return (round(x_mm * PX_PER_MM) + BLEED_PX,
                round(y_mm * PX_PER_MM) + BLEED_PX)

    def _svg_header(self) -> None:
        self.svg.append(
            f'<svg xmlns="http://www.w3.org/2000/svg" '
            f'xmlns:xlink="http://www.w3.org/1999/xlink" '
            f'width="{u(SVG_W_MM)}mm" height="{u(SVG_H_MM)}mm" '
            f'viewBox="0 0 {u(SVG_W_MM)} {u(SVG_H_MM)}">'
        )
        self.svg.append(
            f'<rect x="0" y="0" width="{u(SVG_W_MM)}" height="{u(SVG_H_MM)}" '
            f'fill="rgb{PAPER}"/>'
        )

    # -- 基础图元 ---------------------------------------------------------
    def rect(self, x1: float, y1: float, x2: float, y2: float, *,
             fill: tuple[int, int, int] | None = None,
             stroke: tuple[int, int, int] | None = None,
             stroke_w: float = 0.35) -> None:
        px1, py1 = self.px(x1, y1)
        px2, py2 = self.px(x2, y2)
        if px2 < px1:
            px1, px2 = px2, px1
        if py2 < py1:
            py1, py2 = py2, py1
        f = fill if fill is not None else None
        s = stroke if stroke is not None else None
        self._draw.rectangle((px1, py1, px2, py2), fill=f,
                             outline=s, width=max(1, round(stroke_w * PX_PER_MM)))
        fa = f"rgb{f}" if f else "none"
        sa = f"rgb{s}" if s else "none"
        self.svg.append(
            f'<rect x="{u(x1)}" y="{u(y1)}" width="{u(x2 - x1)}" '
            f'height="{u(y2 - y1)}" fill="{fa}" stroke="{sa}" '
            f'stroke-width="{u(stroke_w)}"/>'
        )

    def hline(self, x1: float, x2: float, y: float, *,
              color: tuple[int, int, int] = GRID, w: float = 0.25) -> None:
        p1 = self.px(x1, y)
        p2 = self.px(x2, y)
        self._draw.line((p1, p2), fill=color,
                        width=max(1, round(w * PX_PER_MM)))
        self.svg.append(
            f'<line x1="{u(x1)}" y1="{u(y)}" x2="{u(x2)}" y2="{u(y)}" '
            f'stroke="rgb{color}" stroke-width="{u(w)}"/>'
        )

    def vline(self, x: float, y1: float, y2: float, *,
              color: tuple[int, int, int] = GRID, w: float = 0.25) -> None:
        p1 = self.px(x, y1)
        p2 = self.px(x, y2)
        self._draw.line((p1, p2), fill=color,
                        width=max(1, round(w * PX_PER_MM)))
        self.svg.append(
            f'<line x1="{u(x)}" y1="{u(y1)}" x2="{u(x)}" y2="{u(y2)}" '
            f'stroke="rgb{color}" stroke-width="{u(w)}"/>'
        )

    def fit(self, value: str, width_mm: float, size_mm: float) -> str:
        """按可用宽度截断过长文本。"""
        limit = width_mm * PX_PER_MM
        fo = _font(max(6, round(size_mm * PX_PER_MM)), False)
        if self._draw.textlength(value, font=fo) <= limit:
            return value
        out = value
        while out and self._draw.textlength(out + "…", font=fo) > limit:
            out = out[:-1]
        return out + "…"

    def text(self, x: float, y: float, value: str, size_mm: float = 3.0, *,
             bold: bool = False, color: tuple[int, int, int] = INK,
             anchor: str = "start", role: str = "body",
             tracking: float = 0.0) -> None:
        """锚点语义对齐 Pillow：start=左中, middle=居中, end=右中。

        tracking 为字间距（mm），标题用仿宋时加一点，模拟打字机字距。
        """
        px_size = max(6, round(size_mm * PX_PER_MM))
        px_x, px_y = self.px(x, y)
        pil_anchor = {
            "start": "lm", "middle": "mm", "end": "rm",
            "mm": "mm", "ma": "ma", "ms": "ms", "lm": "lm",
        }.get(anchor, "lm")
        fo = _font(px_size, bold, role)
        if tracking:
            # 逐字绘制以加字距
            track_px = tracking * PX_PER_MM
            widths = [self._draw.textlength(ch, font=fo) for ch in value]
            total = sum(widths) + track_px * max(0, len(value) - 1)
            if anchor == "middle":
                cursor = px_x - total / 2
            elif anchor == "end":
                cursor = px_x - total
            else:
                cursor = px_x
            for ch, w in zip(value, widths):
                self._draw.text((cursor, px_y), ch, font=fo, fill=color,
                                anchor="lm")
                cursor += w + track_px
        else:
            self._draw.text((px_x, px_y), value, font=fo,
                            fill=color, anchor=pil_anchor)
        weight = "bold" if bold else "normal"
        fam = {"title": "FangSong", "serif": "SimSun"}.get(role, "Microsoft YaHei")
        spacing = f' letter-spacing="{u(tracking)}"' if tracking else ""
        # Pillow 锚点 → SVG 对应
        svg_anchor = {"start": "start", "middle": "middle", "end": "end",
                      "mm": "middle", "ma": "middle", "ms": "middle",
                      "lm": "start"}.get(anchor, "start")
        self.svg.append(
            f'<text x="{u(x)}" y="{u(y)}" font-family="{fam}" '
            f'font-size="{u(size_mm)}" font-weight="{weight}" '
            f'fill="rgb{color}" text-anchor="{svg_anchor}"{spacing} '
            f'dominant-baseline="central">{_esc(value)}</text>'
        )

    # -- 复合图元 ---------------------------------------------------------
    def panel(self, x1: float, y1: float, x2: float, y2: float, *,
              band: float, title: str = "", title_size: float = 3.2,
              band_fill: tuple[int, int, int] = HEADER_FILL) -> None:
        """区块：外框 + 顶部标题带 + 标题文字。"""
        self.rect(x1, y1, x2, y2, fill=CELL_FILL, stroke=INK, stroke_w=0.5)
        self.rect(x1, y1, x2, y1 + band, fill=band_fill)
        self.hline(x1, x2, y1 + band, color=GRID, w=0.4)
        if title:
            self.text((x1 + x2) / 2, y1 + band / 2, title, title_size,
                      bold=True, anchor="middle", role="title",
                      tracking=0.12)

    def checkbox(self, x: float, y: float, size: float) -> None:
        self.rect(x, y, x + size, y + size, fill=CELL_FILL, stroke=INK,
                  stroke_w=0.4)

    def writing_lines(self, x1: float, y1: float, x2: float, y2: float,
                      count: int, *, inset: float = 2.4) -> None:
        step = (y2 - y1) / (count + 1)
        for i in range(1, count + 1):
            self.hline(x1 + inset, x2 - inset, y1 + step * i,
                       color=LIGHT, w=0.22)

    # -- 装饰（原图像素，内嵌为独立图层）--------------------------------
    def embed(self, rect_old: Rect, mode: ColorMode) -> None:
        """从原图按颜色分离装饰，PNG 直接叠印，SVG 以 <image> 内嵌。"""
        x1, y1, x2, y2 = (round(v) for v in rect_old)
        crop = self.source.crop((x1, y1, x2, y2)).convert("RGBA")
        px = crop.load()
        for y in range(crop.height):
            for x in range(crop.width):
                r, g, b, _ = px[x, y]
                px[x, y] = (r, g, b, _alpha(r, g, b, mode))
        # PNG：按新坐标贴回（等比缩放，不失真）。
        # 注意 mask 必须与目标区域同尺寸，故先 resize 再取其 alpha。
        px1, py1 = self.px(_map_x(x1), _map_y(y1))
        px2, py2 = self.px(_map_x(x2), _map_y(y2))
        tw, th = max(1, px2 - px1), max(1, py2 - py1)
        scaled = crop.resize((tw, th), Image.LANCZOS)
        self._img.paste(scaled, (px1, py1), scaled)
        # SVG：base64 内嵌，保持原始像素不失真
        buf = io.BytesIO()
        crop.save(buf, format="PNG")
        key = f"dec{len(self._embeds)}"
        self._embeds[key] = base64.b64encode(buf.getvalue()).decode()
        self.svg.append(
            f'<image x="{u(_map_x(x1))}" y="{u(_map_y(y1))}" '
            f'width="{u(_map_x(x2) - _map_x(x1))}" '
            f'height="{u(_map_y(y2) - _map_y(y1))}" '
            f'xlink:href="data:image/png;base64,{self._embeds[key]}" '
            f'preserveAspectRatio="none"/>'
        )

    def place_seal(self, filename: str, box_old: Rect, *, angle: float = 0.0) -> None:
        """按原卡实际边界贴入原始透明章素材。

        box_old 为原卡 1414×2000 画布上的边界 (x1,y1,x2,y2)；
        素材等比缩放后居中放入该框，angle 为旋转角（逆时针为正）。
        """
        path = SEAL_DIR / filename
        if not path.is_file():
            return
        im = Image.open(path).convert("RGBA")
        x1, y1, x2, y2 = box_old
        tw, th = x2 - x1, y2 - y1
        scale = min(tw / im.width, th / im.height)
        im = im.resize((max(1, int(im.width * scale)),
                        max(1, int(im.height * scale))), Image.LANCZOS)
        if angle:
            im = im.rotate(angle, expand=True, resample=Image.BICUBIC)
        # 目标框在新卡上的位置
        dx1, dy1 = _map_x(x1), _map_y(y1)
        dx2, dy2 = _map_x(x2), _map_y(y2)
        px1, py1 = self.px(dx1, dy1)
        px2, py2 = self.px(dx2, dy2)
        tw_px, th_px = max(1, px2 - px1), max(1, py2 - py1)
        # 等比缩放到框内并居中
        scale2 = min(tw_px / im.width, th_px / im.height)
        fw = max(1, int(im.width * scale2))
        fh = max(1, int(im.height * scale2))
        im = im.resize((fw, fh), Image.LANCZOS)
        ox = px1 + (tw_px - fw) // 2
        oy = py1 + (th_px - fh) // 2
        self._img.paste(im, (ox, oy), im)
        buf = io.BytesIO()
        im.save(buf, format="PNG")
        key = f"seal{len(self._embeds)}"
        self._embeds[key] = base64.b64encode(buf.getvalue()).decode()
        self.svg.append(
            f'<image x="{u(ox / PX_PER_MM)}" y="{u(oy / PX_PER_MM)}" '
            f'width="{u(fw / PX_PER_MM)}" height="{u(fh / PX_PER_MM)}" '
            f'xlink:href="data:image/png;base64,{self._embeds[key]}" '
            f'preserveAspectRatio="none"/>'
        )

    def place_seal_at(self, filename: str, x_mm: float, y_mm: float,
                      w_mm: float, h_mm: float) -> None:
        """直接按成品坐标（mm，左上原点）贴章，用于压在标题上的红头章。"""
        path = SEAL_DIR / filename
        if not path.is_file():
            return
        im = Image.open(path).convert("RGBA")
        px1, py1 = self.px(x_mm, y_mm)
        px2, py2 = self.px(x_mm + w_mm, y_mm + h_mm)
        tw_px, th_px = max(1, px2 - px1), max(1, py2 - py1)
        im = im.resize((tw_px, th_px), Image.LANCZOS)
        self._img.paste(im, (px1, py1), im)
        buf = io.BytesIO()
        im.save(buf, format="PNG")
        key = f"seal{len(self._embeds)}"
        self._embeds[key] = base64.b64encode(buf.getvalue()).decode()
        self.svg.append(
            f'<image x="{u(x_mm)}" y="{u(y_mm)}" '
            f'width="{u(w_mm)}" height="{u(h_mm)}" '
            f'xlink:href="data:image/png;base64,{self._embeds[key]}" '
            f'preserveAspectRatio="none"/>'
        )

    def cut_line(self, y_mm: float) -> None:
        """贯穿全宽的裁切虚线 + 左端剪刀符号。正反面同一坐标与断口。

        断口：为避开原图右下角的「战地物资分发处」蓝章（位置固定，不可移动），
        该区域不画线。正反两面用同一套断口规则，保证对得上。
        """
        # 底部蓝章占位（新卡坐标）：x 192..231mm
        GAP = (178.0, 212.0)
        x = BLEED_MM + 1.0
        right = SVG_W_MM - BLEED_MM - 1.0
        on = True
        while x < right:
            seg = 3.0 if on else 1.6
            xe = min(right, x + seg)
            in_gap = not (xe <= GAP[0] or x >= GAP[1])
            if on and not in_gap:
                self.hline(x, xe, y_mm, color=(110, 104, 94), w=0.28)
            x = xe
            on = not on
        sx = BLEED_MM + 0.6
        for dy in (-1.5, 1.5):
            self.hline(sx + 0.3, sx + 3.4, y_mm + dy - 1.5,
                       color=(110, 104, 94), w=0.32)
            self.hline(sx + 0.3, sx + 3.4, y_mm + dy + 1.5,
                       color=(110, 104, 94), w=0.32)
            self.vline(sx + 1.7, y_mm + dy - 1.5, y_mm + dy + 1.5,
                       color=(110, 104, 94), w=0.32)

    def place_seal_at_ratio(self, filename: str, x_mm: float, y_mm: float,
                            w_mm: float) -> None:
        """按素材原始宽高比等比放置印章，指定左上角与宽度。"""
        path = SEAL_DIR / filename
        if not path.is_file():
            return
        im = Image.open(path).convert("RGBA")
        ratio = im.height / im.width
        h_mm = w_mm * ratio
        px1, py1 = self.px(x_mm, y_mm)
        px2, py2 = self.px(x_mm + w_mm, y_mm + h_mm)
        tw_px, th_px = max(1, px2 - px1), max(1, py2 - py1)
        im = im.resize((tw_px, th_px), Image.LANCZOS)
        self._img.paste(im, (px1, py1), im)
        buf = io.BytesIO()
        im.save(buf, format="PNG")
        key = f"seal{len(self._embeds)}"
        self._embeds[key] = base64.b64encode(buf.getvalue()).decode()
        self.svg.append(
            f'<image x="{u(x_mm)}" y="{u(y_mm)}" width="{u(w_mm)}" '
            f'height="{u(h_mm)}" '
            f'xlink:href="data:image/png;base64,{self._embeds[key]}" '
            f'preserveAspectRatio="none"/>'
        )

    def place_rivet_at(self, x_mm: float, y_mm: float, d_mm: float) -> None:
        """在指定位置画一枚金色铆钉（径向渐变 + 高光），压在框线上。"""
        from PIL import ImageDraw
        px1, py1 = self.px(x_mm, y_mm)
        px2, py2 = self.px(x_mm + d_mm, y_mm + d_mm)
        d = max(4, px2 - px1)
        # 画一枚独立的圆形贴图，再叠到画布上
        rivet = Image.new("RGBA", (d, d), (0, 0, 0, 0))
        rd = ImageDraw.Draw(rivet)
        cx = cy = d / 2
        steps = 26
        for i in range(steps, 0, -1):
            t = i / steps
            # 外圈偏金、内芯偏亮
            r = int(198 - 40 * (1 - t))
            g = int(168 - 34 * (1 - t))
            b = int(118 - 26 * (1 - t))
            rad = cx * t
            rd.ellipse((cx - rad, cy - rad, cx + rad, cy + rad),
                       fill=(r, g, b, 255))
        # 高光
        hl = ImageDraw.Draw(rivet)
        hr = cx * 0.42
        hl.ellipse((cx - hr, cy - hr, cx + hr, cy + hr),
                   fill=(238, 226, 196, 255))
        self._img.paste(rivet, (px1, py1), rivet)
        buf = io.BytesIO()
        rivet.save(buf, format="PNG")
        key = f"rivet{len(self._embeds)}"
        self._embeds[key] = base64.b64encode(buf.getvalue()).decode()
        self.svg.append(
            f'<image x="{u(x_mm)}" y="{u(y_mm)}" width="{u(d_mm)}" '
            f'height="{u(d_mm)}" '
            f'xlink:href="data:image/png;base64,{self._embeds[key]}" '
            f'preserveAspectRatio="none"/>'
        )

    # -- 输出 -------------------------------------------------------------
    def save_png(self, path: Path) -> None:
        self._img.save(path, format="PNG", dpi=(DPI, DPI))

    def save_svg(self, path: Path) -> None:
        body = "\n".join(self.svg)
        path.write_text(
            body + "\n</svg>\n", encoding="utf-8"
        )


# 装饰映射：旧图坐标 → 新成品区 mm
# 原图页眉横线在 y=155..218，底部边框在 y=1958；装饰带按这个区间线性映射到
# 新卡的页眉区（7mm）至底边（281mm）。
_DEC_OLD_TOP = 155.0
_DEC_OLD_BOTTOM = 1958.0


def _map_x(x_old: float) -> float:
    """旧图 x → 新成品区 x（mm）。"""
    return (x_old - OLD_CONTENT_X0) * SCALE_MM_PER_OLD_PX


def _map_y(y_old: float) -> float:
    """旧图 y → 新成品区 y（mm）：页眉横线 155→7mm，底框 1958→281mm。"""
    return 7.0 + (y_old - _DEC_OLD_TOP) / (_DEC_OLD_BOTTOM - _DEC_OLD_TOP) * (
        TRIM_H_MM - 7.0)


def _alpha(r: int, g: int, b: int, mode: ColorMode) -> int:
    if mode == "red":
        strength, threshold, scale = r - max(g, b), 10, 8
    elif mode == "green":
        strength, threshold, scale = g - max(r, b), 8, 8
    elif mode == "blue":
        strength, threshold, scale = b - max(r, g), 5, 9
    else:
        strength, threshold, scale = (r - b) + (g - b) // 2, 14, 5
    return max(0, min(255, (strength - threshold) * scale))


def _esc(value: str) -> str:
    return (value.replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;"))


@lru_cache(maxsize=None)
def _font(size: int, bold: bool, role: str = "body") -> ImageFont.FreeTypeFont:
    """role: body=雅黑 / title=仿宋 / serif=宋体。"""
    if role == "title":
        path = TITLE_FONT
    elif role == "serif":
        path = SERIF
    else:
        path = BOLD if bold else REGULAR
    return ImageFont.truetype(path, size)


# ---------------------------------------------------------------------------
# 数据
# ---------------------------------------------------------------------------

SUB_ATTRS = [
    ("搏斗系", [("运动", "搏斗+体格"), ("擒拿", "搏斗+特战"), ("驾驶", "搏斗+操作")]),
    ("射击系", [("侦察", "射击+意志"), ("投弹", "射击+搏斗"), ("观测", "射击+特战")]),
    ("体格系", [("工程", "体格+操作"), ("生存", "体格+意志"), ("重武器", "体格+射击")]),
    ("意志系", [("交涉", "意志+操作"), ("威吓", "意志+搏斗"), ("科研", "意志+特战")]),
    ("操作系", [("医疗", "操作+意志"), ("通讯", "操作+特战"), ("巧手", "操作+射击")]),
    ("特战系", [("潜行", "特战+操作"), ("追踪", "特战+体格"), ("绘图", "特战+射击")]),
]

MORALE = ["坚定", "动摇1", "动摇2", "动摇3", "军心涣散"]
MORALE_VAL = ["±0", "−10", "−20", "−30", "−40"]

MEDALS = ["战伤", "服役", "铁星", "金冠", "血亲纪念", "突击作战",
          "铁爪突击", "霜原远征", "破魔", "征战三席", "三大真理英勇", "帝国星芒"]

TRAUMAS = [
    ("跛足", "移动力 −1"), ("手抖", "远程精准 −5"), ("耳鸣", "依赖听觉的检定具有劣势"),
    ("旧伤", "生命值上限 −3"), ("惊悸", "抗恐惧/恐慌意志 −10"), ("眇目", "远程攻击具有劣势"),
    ("断指", "操作类检定 −10"), ("内出血", "每回合开始失去 1 生命"), ("僵颈", "侦察检定 −10"),
    ("断肋", "冲刺后下一回合所有检定 −10"), ("膝伤", "冲锋距离减半"), ("疤痕挛缩", "近战对抗 −10"),
    ("半盲", "侦察检定具有劣势"), ("失嗅", "追踪检定自动失败"), ("肘伤", "投弹检定 −10"),
    ("梦魇", "任务开始意志检定 45，失败则首个检定劣势"), ("惧火", "火焰/爆炸后下一回合意志 −10"),
    ("战争疲劳", "所有士气检定 −10"), ("失语", "交涉检定具有劣势"), ("冲刺咳血", "每次冲刺失去 1 生命"),
    ("恢复迟缓", "休整恢复生命减半"), ("脏器损伤", "生命值上限 −5"), ("免疫受损", "毒素/疾病伤害额外 +2"),
    ("瘸手", "装填动作提升一档"),
]


# ---------------------------------------------------------------------------
# ---------------------------------------------------------------------------
# 版面常量（成品区 mm，左上原点）
#
# 版面按「先算内容高度、再分配空间」构建：
#   填写框净高 ≥ 7mm；文字行占位 ≥ 4mm；勾选框 4.2mm；
#   标题带 4.6mm；区块之间留 2mm。
# ---------------------------------------------------------------------------

SAFE = 10.0             # 安全边距（距成品边 ≥10mm，lead 印刷规格）
L = SAFE                # 内容左边距 10mm
R = 200.0               # 内容右边距（成品 210 - 安全边距 10）
W = R - L               # 内容宽 190mm

BAND = 4.6              # 标题带高
GAP = 2.0               # 区块间距
TXT_H = 4.0             # 单行文字占位
BOX_H = 7.0             # 填写框净高（可书写高度）

# 正面各区块（纵向 mm）
F_PHOTO = (L, 37.0, 48.0, 83.0)
F_ID = (51.0, 37.0, 79.0, 83.0)
F_MIND = (82.0, 37.0, R, 58.5)
F_SKILL = (82.0, 60.5, R, 83.0)
F_HP = (L, 111.0, 116.0, 126.5)
F_POINTS = (118.0, 111.0, R, 126.5)
F_ATTR = (L, 128.5, 116.0, 163.0)
F_MORALE = (118.0, 128.5, R, 145.0)
F_ATTACK = (118.0, 147.0, R, 177.0)
F_SUB = (L, 165.0, 116.0, 219.0)
F_EQUIP = (L, 221.0, R, 276.0)
F_CUT = 279.0                 # 裁切线（正反面同一 y；在底部物资分发章上沿之上）

# 背面各区块
B_TOP = 24.0
B_SCAR = (L, B_TOP, 51.0, 62.0)
B_MEDAL = (53.0, B_TOP, 118.0, 62.0)
B_SUPPLY = (120.0, B_TOP, R, 62.0)
B_HIST = (L, 64.0, R, 94.0)
B_TRAUMA = (L, 96.0, R, 154.0)
B_SKILL = (L, 156.0, R, 276.0)


# ---------------------------------------------------------------------------
# 正面
# ---------------------------------------------------------------------------

def draw_front(c: Canvas) -> None:
    # --- 页眉：标题 + 红头章 + 横线组 ---
    # 标题（原卡 y 24..147px → 新卡 2..13mm），红头章压在标题中段
    c.text(R / 2, 14.8, "诺森菲尔最高指挥部 - 士兵信息卡", 5.2, bold=True,
           anchor="middle", role="title", tracking=0.35)
    # 红头章：按素材原始比例等比放置（原素材 899×675，横向椭圆），
    # 压在标题右上，不遮字。原卡此处是横向宽椭圆章。
    c.place_seal_at_ratio("红头.png", 128.0, 9.0, 26.0)
    for i in range(7):
        y = 21.2 + i * 1.9
        c.hline(L, R, y, color=(120, 116, 110) if i % 2 else (60, 56, 50),
                w=0.7 if i % 2 else 0.45)

    # --- 照片框 ---
    x1, y1, x2, y2 = F_PHOTO
    c.rect(x1, y1, x2, y2, fill=CELL_FILL, stroke=INK, stroke_w=0.6)
    c.text((x1 + x2) / 2, (y1 + y2) / 2, "照  片", 3.6, bold=True,
           color=HINT, anchor="middle")

    # --- 身份：5 行，行高 8.5mm，净高 8.5mm ---
    x1, y1, x2, y2 = F_ID
    c.panel(x1, y1, x2, y2, band=BAND, title="身份", title_size=3.2)
    body_top = y1 + BAND
    row_h = (y2 - body_top) / 5
    for i, name in enumerate(["姓名", "军种", "营部", "军衔", "玩家"]):
        ry = body_top + row_h * i
        if i:
            c.hline(x1, x2, ry, color=GRID, w=0.3)
        c.text(x1 + 2.2, ry + row_h / 2, name, 3.0, bold=True)
    ry = body_top + row_h * 3
    c.vline(x1 + 18.0, ry, ry + row_h, color=LIGHT, w=0.25)
    c.text(x1 + 18.8, ry + row_h / 2, "等级", 2.4, color=LIGHT)

    # --- 思维：结构化（思维名 + 效果关键词 + 3 行补充）---
    x1, y1, x2, y2 = F_MIND
    c.panel(x1, y1, x2, y2, band=BAND, title="思维", title_size=3.0)
    fy = y1 + BAND + TXT_H / 2
    c.text(x1 + 2.2, fy, "思维名", 2.5, color=HINT)
    c.hline(x1 + 15.0, x1 + 42.0, fy, color=GRID, w=0.3)
    c.text(x1 + 46.0, fy, "效果关键词", 2.5, color=HINT)
    c.hline(x1 + 68.0, x2 - 24.0, fy, color=GRID, w=0.3)
    c.text(x2 - 2.4, y1 + BAND + TXT_H / 2, "只记名称与关键词",
           2.1, color=LIGHT, anchor="end")
    c.writing_lines(x1 + 2.4, fy + TXT_H, x2 - 2.4, y2 - 1.6, 3)

    # --- 营部技能：2 条（名 + 关键词）+ 3 行补充 ---
    x1, y1, x2, y2 = F_SKILL
    c.panel(x1, y1, x2, y2, band=BAND, title="营部技能", title_size=3.0)
    for i in range(2):
        ry = y1 + BAND + TXT_H / 2 + i * TXT_H
        c.text(x1 + 2.2, ry, "技能名", 2.4, color=HINT)
        c.hline(x1 + 14.0, x1 + 38.0, ry, color=GRID, w=0.3)
        c.text(x1 + 42.0, ry, "效果关键词", 2.4, color=HINT)
        c.hline(x1 + 62.0, x2 - 22.0, ry, color=GRID, w=0.3)
    c.text(x2 - 2.4, y1 + BAND + TXT_H / 2, "每条记名称与关键词",
           2.1, color=LIGHT, anchor="end")
    c.writing_lines(x1 + 2.4, y1 + BAND + 2 * TXT_H + 1.0, x2 - 2.4,
                    y2 - 1.6, 3)

    # --- 生命值：50 格 = 2 组 × 25（覆盖 16+体格×3 与 50% 额外加成上限 64）---
    x1, y1, x2, y2 = F_HP
    c.rect(x1, y1, x2, y2, fill=CELL_FILL, stroke=INK, stroke_w=0.6)
    c.text(x1 + 4.0, (y1 + y2) / 2, "生命值", 3.2, bold=True)
    gx = x1 + 17.0
    # 2 组 × 25 格；内容宽 190mm，格宽按可用宽均分，保证不溢出面板
    cell_w, cell_h, gap, group_gap = 2.6, 3.4, 0.5, 0.8
    for row in range(2):
        gy = y1 + 2.4 + row * (cell_h + 1.6)
        x = gx
        for col in range(25):
            thick = (col + 1) % 5 == 0
            c.rect(x, gy, x + cell_w, gy + cell_h,
                   fill=CELL_FILL, stroke=INK if thick else GRID,
                   stroke_w=0.4 if thick else 0.2)
            x += cell_w + gap
            if (col + 1) % 5 == 0 and col < 24:
                x += group_gap
        c.text(x + 0.8, gy + cell_h / 2, f"{25 * (row + 1)}", 2.3,
               bold=True, color=ACCENT)

    # --- 晋升点数 / 资历点 ---
    x1, y1, x2, y2 = F_POINTS
    c.rect(x1, y1, x2, y2, fill=CELL_FILL, stroke=INK, stroke_w=0.6)
    c.vline(x1 + 25.0, y1, y2, color=GRID, w=0.35)
    for bx1, bx2, name in ((x1, x1 + 25.0, "晋升点数"),
                           (x1 + 25.0, x2, "资历点")):
        c.rect(bx1 + 0.3, y1 + 0.3, bx2 - 0.3, y1 + 5.0, fill=HEADER_FILL)
        c.text((bx1 + bx2) / 2, y1 + 2.65, name, 2.7, bold=True,
               anchor="middle")
        c.rect(bx1 + 4.0, y1 + 6.6, bx2 - 4.0, y2 - 1.6, fill=CELL_FILL,
               stroke=GRID, stroke_w=0.22)

    # --- 主要属性：9 行 × 3.1mm 净高 ---
    x1, y1, x2, y2 = F_ATTR
    c.panel(x1, y1, x2, y2, band=BAND, title="主要属性（等级 / 加值）",
            title_size=2.9)
    body_top = y1 + BAND
    row_h = (y2 - body_top) / 9
    for i, name in enumerate(["搏斗", "射击", "体格", "意志", "特战", "操作"]):
        ry = body_top + row_h * i
        if i:
            c.hline(x1, x2, ry, color=GRID, w=0.18)
        c.text(x1 + 2.0, ry + row_h / 2, name, 2.6, bold=True)
    c.vline(x1 + 14.0, body_top, body_top + row_h * 6, color=GRID, w=0.18)
    c.vline(x1 + 32.0, body_top, body_top + row_h * 6, color=GRID, w=0.18)
    ry = body_top + row_h * 6
    c.text(x1 + 2.0, ry + row_h / 2, "移动力", 2.6, bold=True)
    c.vline(x1 + 22.0, ry, ry + row_h * 2, color=LIGHT, w=0.18)
    ry2 = body_top + row_h * 7
    c.text(x1 + 2.0, ry2 + row_h / 2, "闪避（默认 60）", 2.4, bold=True)
    ry3 = body_top + row_h * 8
    c.text(x1 + 2.0, ry3 + row_h / 2, "护甲", 2.4, bold=True)
    for i, part in enumerate(["头", "躯干", "臂", "腿"]):
        cx = x1 + 18.0 + 12.0 * i
        c.text(cx, ry3 + row_h / 2, part, 2.1, color=GRID, anchor="middle")
        if i:
            c.vline(x1 + 18.0 + 12.0 * (i - 0.5), ry3, y2, color=LIGHT, w=0.18)

    # --- 士气：独立块，勾选框 4.6mm ---
    x1, y1, x2, y2 = F_MORALE
    c.panel(x1, y1, x2, y2, band=BAND, title="士气", title_size=3.0)
    c.text(x1 + 2.0, y1 + BAND + TXT_H / 2,
           "全队所有检定 −10 / −20 / −30 / −40", 2.2, color=GRID)
    box = 4.6
    by = y1 + BAND + TXT_H + 1.0
    for i, label in enumerate(MORALE):
        bx = x1 + 1.6 + i * 15.4
        c.checkbox(bx, by, box)
        c.text(bx + box + 0.9, by + box / 2 - 1.4, label, 2.2)
        c.text(bx + box + 0.9, by + box / 2 + 1.5, MORALE_VAL[i], 2.0,
               color=LIGHT)

    # --- 攻击速查：5 行，武器列加宽 ---
    x1, y1, x2, y2 = F_ATTACK
    c.panel(x1, y1, x2, y2, band=BAND, title="攻击速查",
            title_size=2.8)
    cols = [x1, x1 + 25.0, x1 + 35.0, x1 + 45.0, x1 + 57.0, x1 + 66.0, x1 + 75.0, x2]
    heads = ["武器", "基础值", "伤害", "射程/触及", "装填", "弹药"]
    hdr_bottom = y1 + BAND + 4.0
    c.rect(x1 + 0.3, y1 + BAND + 0.3, x2 - 0.3, hdr_bottom, fill=HEADER_FILL)
    for i, head in enumerate(heads):
        cx = (cols[i] + cols[i + 1]) / 2
        c.text(cx, (y1 + BAND + hdr_bottom) / 2, head, 2.35, bold=True,
               anchor="middle")
    for x in cols[1:-1]:
        c.vline(x, y1 + BAND + 0.3, y2, color=GRID, w=0.18)
    row_h = (y2 - hdr_bottom) / 5
    for row in range(5):
        ry = hdr_bottom + row_h * row
        if row:
            c.hline(x1, x2, ry, color=GRID, w=0.28)
        c.text(cols[0] + 1.0, ry + row_h / 2,
               ["主武器", "副武器", "近战", "备用", "投掷"][row], 2.1,
               color=HINT)
        for i in range(6):
            c.rect(cols[i] + 0.7, ry + row_h * 0.2, cols[i + 1] - 0.7,
                   ry + row_h * 0.8, fill=CELL_FILL, stroke=LIGHT,
                   stroke_w=0.18)

    # --- 子属性：6 列 × 3 行（每系占 2 列），每格 17mm 高 ---
    x1, y1, x2, y2 = F_SUB
    c.panel(x1, y1, x2, y2, band=BAND, title="子属性（基础 / 临时）",
            title_size=2.9)
    body_top = y1 + BAND
    row_h = (y2 - body_top) / 3
    gutter = 10.0
    col_w = (x2 - x1 - gutter) / 6
    for idx, (series, items) in enumerate(SUB_ATTRS):
        r, pair = idx // 2, idx % 2
        ry = body_top + row_h * r
        if r:
            c.hline(x1, x2, ry, color=GRID, w=0.18)
        # 系名竖排在左侧窄栏
        if pair == 0:
            c.text(x1 + 1.2, ry + row_h / 2, series, 2.4, bold=True,
                   color=ACCENT)
            c.vline(x1 + gutter - 0.6, ry, ry + row_h, color=LIGHT, w=0.18)
        base = x1 + gutter + (0 if pair == 0 else 3) * col_w
        for ci, (name, formula) in enumerate(items):
            cx1 = base + ci * col_w
            cx2 = cx1 + col_w
            if ci:
                c.vline(cx1, ry, ry + row_h, color=LIGHT, w=0.18)
            c.text(cx1 + 1.4, ry + 2.6, name, 2.9, bold=True)
            c.text(cx1 + 1.4, ry + 5.6, formula + "÷2", 2.0, color=LIGHT)
            c.text(cx1 + 1.4, ry + 8.3, "基础", 2.0, color=GRID)
            c.text(cx1 + 11.0, ry + 8.3, "临时", 2.0, color=GRID)
            c.rect(cx1 + 1.4, ry + 10.0, cx1 + 10.0, ry + 10.0 + BOX_H,
                   fill=CELL_FILL, stroke=LIGHT, stroke_w=0.2)
            c.rect(cx1 + 11.0, ry + 10.0, cx2 - 1.4, ry + 10.0 + BOX_H,
                   fill=CELL_FILL, stroke=LIGHT, stroke_w=0.2)

    # --- 配发装备：8 行，前 6 行配发 + 后 2 行随身 ---
    x1, y1, x2, y2 = F_EQUIP
    c.panel(x1, y1, x2, y2, band=5.0, title="配发装备", title_size=3.2)
    hdr_bottom = y1 + 5.0 + 4.2
    c.rect(x1 + 0.3, y1 + 5.3, x2 - 0.3, hdr_bottom, fill=HEADER_FILL)
    cols = [x1, x1 + 92.0, x1 + 122.0, x2]
    heads = ["装备名称", "数量 / 弹药量", "随身 / 备注"]
    for i, head in enumerate(heads):
        cx = (cols[i] + cols[i + 1]) / 2
        c.text(cx, (y1 + 5.3 + hdr_bottom) / 2, head, 2.7, bold=True,
               anchor="middle")
    for x in cols[1:-1]:
        c.vline(x, y1 + 5.3, y2, color=GRID, w=0.18)
    row_h = (y2 - hdr_bottom) / 8
    for row in range(8):
        ry = hdr_bottom + row_h * row
        if row:
            c.hline(x1, x2, ry, color=GRID, w=0.18)
        if row == 6:
            c.hline(x1, x2, ry, color=INK, w=0.4)
            c.text(cols[0] + 2.0, ry + row_h / 2, "随身物品（自备）", 2.5,
                   bold=True, color=ACCENT)


# ---------------------------------------------------------------------------
# 背面
# ---------------------------------------------------------------------------

def draw_back(c: Canvas) -> None:
    # --- 页眉横线 ---
    c.hline(L, R, 11.0, color=(90, 86, 80), w=0.7)
    c.hline(L, R, 13.2, color=(90, 86, 80), w=0.45)
    c.hline(L, R, 16.0, color=(90, 86, 80), w=0.7)
    c.hline(L, R, 18.2, color=(90, 86, 80), w=0.45)

    # --- 伤疤与后遗症：5 行 ---
    x1, y1, x2, y2 = B_SCAR
    c.panel(x1, y1, x2, y2, band=BAND, title="伤疤与后遗症", title_size=3.0)
    c.text(x1 + 2.0, y1 + BAND + TXT_H / 2,
           "GM 描述的叙事伤疤，长期保留", 2.2, color=LIGHT)
    c.writing_lines(x1 + 2.4, y1 + BAND + TXT_H, x2 - 2.4, y2 - 1.6, 5)

    # --- 勋章：12 个贴章位，4 列 × 3 行，6.6mm，带序号 ---
    x1, y1, x2, y2 = B_MEDAL
    c.panel(x1, y1, x2, y2, band=BAND, title="勋章", title_size=3.0)
    c.text(x1 + 2.0, y1 + BAND + TXT_H / 2,
           "由 GM 发放简略章，粘贴于此", 2.3, color=LIGHT)
    size = 6.6
    for i in range(12):
        col, row = i % 4, i // 4
        bx = x1 + 2.6 + col * 15.0
        by = y1 + BAND + TXT_H + 1.4 + row * 9.2
        c.rect(bx, by, bx + size, by + size, fill=CELL_FILL,
               stroke=(214, 208, 196), stroke_w=0.25)
        c.hline(bx + 1.2, bx + size - 1.2, by + size / 2,
                color=(226, 220, 208), w=0.18)
        c.vline(bx + size / 2, by + 1.2, by + size - 1.2,
                color=(226, 220, 208), w=0.18)
        c.text(bx + size + 0.8, by + size / 2, str(i + 1), 2.1, color=LIGHT)

    # --- 补给点数 ---
    x1, y1, x2, y2 = B_SUPPLY
    c.panel(x1, y1, x2, y2, band=BAND, title="补给点数", title_size=3.0)
    c.text(x1 + 2.0, y1 + BAND + TXT_H / 2, "当前余额", 2.7, bold=True)
    c.rect(x1 + 2.4, y1 + BAND + TXT_H, x2 - 2.4, y1 + BAND + TXT_H + 7.0,
           fill=CELL_FILL, stroke=GRID, stroke_w=0.35)
    c.text(x1 + 2.0, y1 + BAND + TXT_H + 9.4, "每次任务进账", 2.7, bold=True)
    c.rect(x1 + 2.4, y1 + BAND + TXT_H + 11.0, x2 - 2.4,
           y1 + BAND + TXT_H + 18.0, fill=CELL_FILL, stroke=GRID, stroke_w=0.35)
    c.text(x1 + 2.0, y2 - 3.6, "任务结束结算；余额不保留", 2.1, color=LIGHT)

    # --- 从军前经历：8 行 ---
    x1, y1, x2, y2 = B_HIST
    c.panel(x1, y1, x2, y2, band=BAND, title="从军前经历", title_size=3.2)
    c.writing_lines(x1 + 2.4, y1 + BAND, x2 - 2.4, y2 - 1.6, 11)

    # --- 创伤：24 条两列，每行 名称 + 效果 两行文字 ---
    x1, y1, x2, y2 = B_TRAUMA
    c.panel(x1, y1, x2, y2, band=BAND, title="创伤", title_size=3.2)
    for i, line in enumerate([
        "生命值低于最大生命的 20%，且在此状态下承受可能致死的伤害 → 翻到本页，",
        "从下表任选一条记下。创伤跨任务保留，治好伤也不消失。",
    ]):
        c.text(x1 + 2.0, y1 + BAND + TXT_H / 2 + i * TXT_H, line, 2.4,
               color=GRID)
    list_top = y1 + BAND + 2 * TXT_H + 1.0
    col_w = (x2 - x1) / 3
    row_h = (y2 - list_top) / 8
    for i in range(1, 3):
        c.vline(x1 + col_w * i, list_top, y2, color=GRID, w=0.35)
    for row in range(8):
        ry = list_top + row_h * row
        if row:
            c.hline(x1, x2, ry, color=GRID, w=0.18)
        for col in range(3):
            idx = col * 8 + row
            name, effect = TRAUMAS[idx]
            bx1 = x1 + col_w * col
            bx2 = bx1 + col_w
            c.checkbox(bx1 + 1.6, ry + row_h * 0.14, 4.2)
            c.text(bx1 + 7.0, ry + row_h * 0.30, f"{idx + 1:02d} {name}",
                   2.5, bold=True)
            # 效果另起一行，字号 2.4mm（中文印刷可读下限）
            c.text(bx1 + 7.0, ry + row_h * 0.68,
                   c.fit(effect, col_w - 8.0, 2.4), 2.4, color=LIGHT)

    # --- 技能：5 档 × 7 格 ---
    x1, y1, x2, y2 = B_SKILL
    c.panel(x1, y1, x2, y2, band=BAND,
            title="技能",
            title_size=3.0)
    body_top = y1 + BAND
    row_h = (y2 - body_top) / 5
    label_w = 12.0
    for row, level in enumerate(["1 级", "3 级", "6 级", "9 级", "12 级"]):
        ry = body_top + row_h * row
        if row:
            c.hline(x1, x2, ry, color=GRID, w=0.22)
        c.vline(x1 + label_w, ry, ry + row_h, color=LIGHT, w=0.18)
        # 档位标签竖排（数字 + 级），避免被横向行线压住
        c.text(x1 + label_w / 2, ry + row_h / 2 - 2.6,
               level.replace(" 级", ""), 3.6, bold=True, anchor="mm")
        c.text(x1 + label_w / 2, ry + row_h / 2 + 3.0, "级", 2.4,
               color=GRID, anchor="mm")
        cell_w = (x2 - x1 - label_w) / 7
        for cell in range(7):
            cx1 = x1 + label_w + cell_w * cell
            cx2 = cx1 + cell_w
            c.vline(cx2, ry, ry + row_h, color=LIGHT, w=0.18)
            c.text(cx1 + 1.2, ry + 3.2, "技能名", 2.1, color=HINT)
            c.hline(cx1 + 1.2, cx2 - 1.2, ry + 4.4, color=(226, 220, 208),
                    w=0.18)
            c.text(cx1 + 1.2, ry + 7.0, "效果……", 2.0, color=HINT)
            c.hline(cx1 + 1.2, cx2 - 1.2, ry + 8.2, color=(226, 220, 208),
                    w=0.18)



# 装饰贴回
# ---------------------------------------------------------------------------

# 仍从原图提取的装饰（无独立素材）：手写调令
# 金属扣眼改由 place_rivet_at 直接定位（压在照片框左上角与右下角）
FRONT_DECOR = [
    ((220, 710, 1170, 830), "blue"),   # 手写调令
]

# 金色铆钉（压在照片框角上，一半在框内一半在外）
RIVET = (7.4, 7.4)   # 直径 mm
FRONT_RIVETS = [
    (5.0, 34.0),      # 照片框左上角（压在框线上）
    (45.0, 80.0),     # 照片框右下角
]
BACK_RIVETS = [
    (5.0, 24.0),      # 背面左上（与正面同侧）
]

BACK_DECOR = [
    ((220, 710, 1170, 830), "blue"),
]

# 用原始透明素材贴的章：(素材文件, 原卡边界, 旋转角)
# 边界取自原卡实测（rev_tmp/measure_seals.py）。
FRONT_SEALS = [
    ("政治工作部.png", (1143, 615, 1379, 864), -14),   # 战区人事政治工作部 (6)
    ("审查通过.png",  (867, 745, 1000, 812), 0),       # 绿色方章（上移避点数区）
    ("批准转移.png",  (1010, 745, 1191, 812), -7),     # 绿色斜章（上移避点数区）
    ("技能章.png",    (749, 1407, 903, 1509), 0),      # 技能培训中心
    ("军需官印章.png", (1311, 1549, 1347, 1579), 0),    # 右下 CY 08
    ("物资分发.png",  (1179, 1839, 1360, 1939), 0),    # 战地物资分发处
]

BACK_SEALS = [
    ("征兵办公室.png", (76, 570, 245, 695), 0),        # 征兵办公室 审查通过
]


# ---------------------------------------------------------------------------
# 主流程
# ---------------------------------------------------------------------------

def find_default_source(base_dir: Path, stem: str) -> Path:
    names = (f"{stem}.png", f"{stem}.webp", f"{stem}.jpg")
    for directory in (base_dir, base_dir.parent / "_交换" / "out",
                      base_dir.parent):
        for name in names:
            cand = directory / name
            if cand.is_file():
                return cand
    raise FileNotFoundError(f"未找到 {stem} 原图")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="生成角色卡正反面正式稿（成品 210×285mm，含 3mm 出血）。")
    parser.add_argument("--front-source", type=Path, default=None)
    parser.add_argument("--back-source", type=Path, default=None)
    parser.add_argument("--out-dir", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--svg-only", action="store_true", help="只出 SVG")
    parser.add_argument("--png-only", action="store_true", help="只出 PNG")
    args = parser.parse_args()

    base = Path(__file__).resolve().parent
    front_src = Image.open(
        args.front_source or find_default_source(base, "卡1")).convert("RGB")
    back_src = Image.open(
        args.back_source or find_default_source(base, "卡2")).convert("RGB")

    args.out_dir.mkdir(parents=True, exist_ok=True)

    # 正面
    fc = Canvas(front_src, header_bottom_mm=27.0)
    draw_front(fc)
    for rect, mode in FRONT_DECOR:
        fc.embed(rect, mode)
    for fname, box, angle in FRONT_SEALS:
        fc.place_seal(fname, box, angle=angle)
    for rx, ry in FRONT_RIVETS:
        fc.place_rivet_at(rx, ry, RIVET[0])
    fc.cut_line(F_CUT)
    if not args.svg_only:
        fc.save_png(args.out_dir / "角色卡_正面_正式稿_300dpi.png")
    if not args.png_only:
        fc.save_svg(args.out_dir / "角色卡_正面_正式稿.svg")

    # 背面
    bc = Canvas(back_src, header_bottom_mm=17.0)
    draw_back(bc)
    for rect, mode in BACK_DECOR:
        bc.embed(rect, mode)
    for fname, box, angle in BACK_SEALS:
        bc.place_seal(fname, box, angle=angle)
    for rx, ry in BACK_RIVETS:
        bc.place_rivet_at(rx, ry, RIVET[0])
    bc.cut_line(F_CUT)
    if not args.svg_only:
        bc.save_png(args.out_dir / "角色卡_背面_正式稿_300dpi.png")
    if not args.png_only:
        bc.save_svg(args.out_dir / "角色卡_背面_正式稿.svg")

    print(f"成品裁切：{TRIM_W_MM:g}×{TRIM_H_MM:g} mm　出血 {BLEED_MM:g}mm")
    print(f"印刷尺寸：{PRINT_W_MM:g}×{PRINT_H_MM:g} mm")
    print(f"位图：{CANVAS_W}×{CANVAS_H} px @ {DPI} dpi")
    print(f"矢量：1 用户单位 = 1 mm，viewBox 0 0 {SVG_W_MM:g} {SVG_H_MM:g}")
    print("输出目录：", args.out_dir)


if __name__ == "__main__":
    main()
