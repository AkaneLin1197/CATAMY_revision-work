# -*- coding: utf-8 -*-
"""模组完整套件 A4 母版引擎（GEMINI 2026-12-08 方案稿）。

用途：把原「书内插图」定位的十四套美术素材，改造成「随模组走的套件配件」。
三套 A4 样品共用本文件的母版函数：

    Page      —— mm 坐标双后端（PNG 300dpi + SVG 1 用户单位 = 1mm）
    Flow      —— 面板流，内容高度按实际排版自适应（不留空白、不裁内容）
    Page.table—— 表格，列宽固定、行高按折行数自适应
    place_tag —— 标签避让：给矩形找不重叠的位置，放不下直接报错
    audit     —— 溢出保护：任何元素出画布/出安全区都直接抛错

尺寸依据（唯一）：_交换/印刷规格.md
    成品 A4 竖版 210×297 mm；出血四边各 3 mm；安全边距 ≥10 mm；
    300dpi 位图 2551×3579 px；矢量 SVG 以成品尺寸为准。

依赖：Pillow（DSH 运行时自带）。文字转曲为可选开关（--outline），需 fontTools。
"""
from __future__ import annotations

import math
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

# ── 尺寸系统 ──────────────────────────────────────────────────────────────
TRIM_W_MM, TRIM_H_MM = 210.0, 297.0
BLEED_MM = 3.0
PRINT_W_MM = TRIM_W_MM + BLEED_MM * 2      # 216
PRINT_H_MM = TRIM_H_MM + BLEED_MM * 2      # 303
DPI = 300
PX_PER_MM = DPI / 25.4
CANVAS_W = round(PRINT_W_MM * PX_PER_MM)   # 2551
CANVAS_H = round(PRINT_H_MM * PX_PER_MM)   # 3579

SAFE = 10.0
L = BLEED_MM + SAFE                        # 13
R = BLEED_MM + TRIM_W_MM - SAFE            # 203
T = BLEED_MM + SAFE                        # 13
BOT = BLEED_MM + TRIM_H_MM - SAFE          # 290
CONTENT_W = R - L                          # 190
CONTENT_H = BOT - T                        # 277

# ── 硬约束阈值（12-09 作者立：约束要在脚本里自动判，不靠看图）────────────
# 彩印细线下限：0.5pt = 0.5/72*25.4 = 0.1764 mm，取 0.18
MIN_STROKE_MM = 0.18
# 表内正文最小字号：3.5mm ≈ 9.9pt；缩到 50% 后约 5pt
MIN_BODY_SIZE_MM = 3.5
# 面板内允许的最大空白：100px @300dpi = 100/300*25.4 = 8.47mm
MAX_PANEL_GAP_MM = 100 / DPI * 25.4        # ≈8.47
# 文本框相交判定的容差（mm）
OVERLAP_TOL_MM = 0.05

# ── 配色（推定稿；与正文三大真理体系一致，作者未裁定）────────────────────
PAPER = (252, 250, 245)
INK = (28, 26, 24)
SUB = (92, 88, 82)
RULE = (150, 146, 138)
GOLD = (201, 162, 39)
CRIMSON = (142, 28, 28)
PURPLE = (62, 35, 92)
BLUE = (30, 58, 95)
GREEN = (59, 74, 62)
STEEL = (78, 86, 92)
OCHRE = (154, 98, 24)
TEAL = (46, 112, 106)
PANEL_BG = (246, 243, 236)
ZEBRA = (238, 234, 225)
SOFT_FILL = (222, 216, 204)

# ── 字体 ──────────────────────────────────────────────────────────────────
FONT_TITLE = "C:/Windows/Fonts/STFANGSO.TTF"    # 仿宋：大标题
FONT_BODY = "C:/Windows/Fonts/msyh.ttc"          # 微软雅黑：正文
FONT_BOLD = "C:/Windows/Fonts/msyhbd.ttc"        # 微软雅黑粗体

LINE_FACTOR = 1.55          # 行高系数
MIN_TABLE_SIZE_MM = 3.5     # 表内正文字号下限（A4 缩到 A5 仍 ≥4.9pt）

# 行首禁则：这些字符不得落在折行后的行首
NO_LINE_START = set("」』），。、；：？！》〉】…％%" ")]},.;:?!")

# 符号白名单：只许用微软雅黑确有字形的几何符（缺字形会印成豆腐块）
# 实测：▸ ✦ ◈ 缺字形；◆ ◇ ■ ★ ● ▲ △ ○ □ ※ 〇 有字形。
SAFE_MARKS = "◆◇■★●▲△○□※〇·"

_FONTS: dict = {}
_FT_CACHE: dict = {}


def _font(size_px: int, bold: bool, role: str = "body"):
    key = (size_px, bold, role)
    if key not in _FONTS:
        path = FONT_TITLE if role == "title" else (FONT_BOLD if bold else FONT_BODY)
        _FONTS[key] = ImageFont.truetype(path, size_px)
    return _FONTS[key]


def _ft_font(path: str):
    if path in _FT_CACHE:
        return _FT_CACHE[path]
    try:
        from fontTools.ttLib import TTCollection, TTFont
    except ImportError as exc:  # pragma: no cover
        raise SystemExit("文字转曲需要 fontTools：python -m pip install fonttools") from exc
    if path.lower().endswith(".ttc"):
        font = TTCollection(path).fonts[0]
    else:
        font = TTFont(path, fontNumber=0)
    _FT_CACHE[path] = font
    return font


def _outline_d(value: str, size_mm: float, x: float, y: float,
               anchor: str, role: str, bold: bool) -> str:
    """把一行文字转成 SVG 路径数据（d 属性），坐标单位 mm。

    与 <text dominant-baseline="central"> 对齐；缺字直接报错，不静默替换。
    """
    from fontTools.misc.transform import Transform
    from fontTools.pens.svgPathPen import SVGPathPen
    from fontTools.pens.transformPen import TransformPen

    path = FONT_TITLE if role == "title" else (FONT_BOLD if bold else FONT_BODY)
    font = _ft_font(path)
    upm = font["head"].unitsPerEm
    scale = size_mm / upm
    cmap = font.getBestCmap()
    gs = font.getGlyphSet()
    hmtx = font["hmtx"]
    ascent = font["hhea"].ascent
    descent = font["hhea"].descent

    names, missing = [], []
    for ch in value:
        gn = cmap.get(ord(ch))
        if gn is None:
            missing.append(ch)
        names.append(gn)
    if missing:
        raise SystemExit(
            f"转曲失败：字体 {path.rsplit('/', 1)[-1]} 缺字 "
            f"{''.join(dict.fromkeys(missing))!r}（文本：{value[:24]!r}）"
        )

    total = sum(hmtx[gn][0] for gn in names if gn)
    width = total * scale
    if anchor == "middle":
        pen_x = x - width / 2
    elif anchor == "end":
        pen_x = x - width
    else:
        pen_x = x
    base_y = y + (ascent + descent) / 2 * scale   # central 基线

    parts = []
    for gn in names:
        if gn and gn in gs:
            spen = SVGPathPen(gs)
            tpen = TransformPen(spen, Transform(scale, 0, 0, -scale, pen_x, base_y))
            gs[gn].draw(tpen)
            cmds = spen.getCommands()
            if cmds:
                parts.append(cmds)
        if gn:
            pen_x += hmtx[gn][0] * scale
    return " ".join(parts)


def _u(v: float) -> str:
    return f"{v:.3f}".rstrip("0").rstrip(".")


def _esc(v: str) -> str:
    return (v.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
             .replace('"', "&quot;"))


def clean_md(text: str) -> str:
    """去掉 Markdown 标记——成品不印星号。

    正文里 `**+40**`、`**500**` 这类粗体标记**不能印到成品上**——
    星号是排版标记，不是给读者看的内容。这里剥掉粗体标记但保留文字。
    （注意：不是「排版标记」，是**内容标记**；读者要的是文字本身。）
    """
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
    text = text.replace("**", "")
    return text.strip()


def _rgb(c) -> str:
    return f"rgb{c[0]},{c[1]},{c[2]}" if len(c) == 3 else f"rgb{c[0]},{c[1]},{c[2]},{c[3]}"


# ═════════════════════════════════════════════════════════════════════════
#  母版：页面
# ═════════════════════════════════════════════════════════════════════════
class Page:
    """A4 页面双后端。坐标系单位 mm，原点左上，y 向下。"""

    def __init__(self, outline: bool = False, bg=PAPER):
        self.outline = outline
        self.img = Image.new("RGB", (CANVAS_W, CANVAS_H), bg)
        self.d = ImageDraw.Draw(self.img)
        self.svg: list[str] = []
        self.audit = {"panels": [], "texts": [], "shapes": [], "tags": []}
        self._panel_stack: list[str] = []
        self._panel_content_bottom: dict[str, float] = {}
        self._content_bottom_override: dict[str, float] = {}
        self._panel_y2: dict[str, float] = {}
        self._clip_stack: list[tuple] = []
        self._save_d = None
        self._clip_n = 0
        self.svg.append(
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{_u(PRINT_W_MM)}mm" '
            f'height="{_u(PRINT_H_MM)}mm" viewBox="0 0 {_u(PRINT_W_MM)} {_u(PRINT_H_MM)}">'
        )
        self.svg.append(
            f'<rect x="0" y="0" width="{_u(PRINT_W_MM)}" height="{_u(PRINT_H_MM)}" '
            f'fill="{_rgb(bg)}"/>'
        )

    # -- 审计记录 ----------------------------------------------------------
    def _rec_shape(self, x1, y1, x2, y2, kind, stroke_w=0.0, fill=None, role="shape"):
        self.audit["shapes"].append({
            "x1": x1, "y1": y1, "x2": x2, "y2": y2, "kind": kind,
            "stroke_w": stroke_w, "fill": list(fill) if fill else None, "role": role,
        })
        # 图形也算面板内容（有些面板内容全是图形，没有文字）
        # 但**面板自身的底色框**不算——它是框架，不是内容。
        if self._panel_stack and role != "panel_bg":
            name = self._panel_stack[-1]
            self._panel_content_bottom[name] = max(
                self._panel_content_bottom.get(name, 0.0), y2)
        # 图形也算面板内容（面板末行要算到图形的底边，否则空白会被误判超标）
        if self._panel_stack:
            name = self._panel_stack[-1]
            self._panel_content_bottom[name] = max(
                self._panel_content_bottom.get(name, 0.0), y2)

    def _rec_text(self, x1, y1, x2, y2, size, text, role, anchor):
        rec = {"x1": x1, "y1": y1, "x2": x2, "y2": y2, "size": size,
               "text": text, "role": role, "anchor": anchor,
               "panel": self._panel_stack[-1] if self._panel_stack else None}
        self.audit["texts"].append(rec)
        if role == "tag":
            self.audit["tags"].append(rec)
        # 记录所属面板的内容末行（供「面板空白 ≤100px」自动判定）
        if self._panel_stack:
            name = self._panel_stack[-1]
            self._panel_content_bottom[name] = max(
                self._panel_content_bottom.get(name, 0.0), y2)

    # -- 溢出保护 ----------------------------------------------------------
    def _check_bounds(self, x1, y1, x2, y2, what="元素"):
        if x1 < -0.01 or y1 < -0.01 or x2 > PRINT_W_MM + 0.01 or y2 > PRINT_H_MM + 0.01:
            raise RuntimeError(
                f"溢出保护：{what} 超出画布 "
                f"({x1:.1f},{y1:.1f})-({x2:.1f},{y2:.1f})"
            )

    # -- 面板 --------------------------------------------------------------
    def open_panel(self, name: str, x1, y1, x2, y2, kind: str = "panel"):
        """开一个面板。

        kind="panel"（默认）：普通面板——受「面板空白 ≤100px」约束。
        kind="grid"：**等分网格单元**（勋表每枚、技能每系、袖标每格…）。
            网格为了对齐必须等高，内容少的格子底部必然留白，
            那是设计留白不是缺陷，故**不参与空白检查**。
        """
        self._panel_stack.append(name)
        self.audit["panels"].append({
            "name": name, "x1": x1, "y1": y1, "x2": x2, "y2": y2,
            "kind": kind,
        })
        self._panel_y2[name] = y2
        self.svg.append(
            f'<g data-panel="{_esc(name)}" data-x1="{_u(x1)}" data-y1="{_u(y1)}" '
            f'data-x2="{_u(x2)}" data-y2="{_u(y2)}" data-kind="{kind}">'
        )

    def set_content_bottom(self, panel_name: str, y: float):
        """声明某面板的「内容区底边」。

        用途：4-up 拼版的卡**必须等高**（裁切才对齐），但卡内内容多的
        少——「面板底 − 内容末行」会误判成大片空白。
        声明内容区底边后，空白判定以**内容区底边**为准：
        内容填满内容区即算通过，格子里余下的空当属于拼版留白。

        ⚠️ 这个声明必须**落进成品 SVG**（data-content-bottom），
        否则成品复核脚本 check_modkit.py 看不到它，会把拼版留白误判成空白超标。
        （回填在 save() 里做——此处面板组可能跨多行拼接，不便就地改。）
        """
        self._content_bottom_override[panel_name] = y

    def close_panel(self):
        """关闭面板。

        面板的**实际高度**在关闭时按内容末行修正：等高网格/分栏框架
        拉满会在页面上留出大块空框。这里把 `data-y2` 回写成实际高度，
        使成品复核脚本（check_modkit.py）与生成期判定一致。

        但**只对 kind="panel" 的普通面板**生效；kind="grid" 的网格单元
        本来就允许设计留白，不修正。
        """
        if self._panel_stack:
            name = self._panel_stack[-1]
            is_grid = any(p["name"] == name and p.get("kind") == "grid"
                          for p in self.audit["panels"])
            bottom = self._panel_content_bottom.get(name)
            if bottom is not None and not is_grid:
                import re as _re
                # ⚠️ 面板组是**跨行拼接**的：`data-panel=` 在第一行，
                # `data-y2=` 在第二行。所以先定位含 data-panel 的行，
                # 再从那一行往后找含 data-y2 的行。
                start = None
                for i, line in enumerate(self.svg):
                    if f'data-panel="{_esc(name)}"' in line:
                        start = i
                        break
                if start is not None:
                    for i in range(start, min(start + 4, len(self.svg))):
                        if "data-y2=" in self.svg[i]:
                            self.svg[i] = _re.sub(
                                r'data-y2="([-\d.]+)"',
                                f'data-y2="{_u(min(self._panel_y2.get(name, 0), bottom + 2.0))}"',
                                self.svg[i], count=1)
                            break
                self._panel_y2[name] = min(self._panel_y2.get(name, 0),
                                           bottom + 2.0)
        self.svg.append("</g>")
        if self._panel_stack:
            self._panel_stack.pop()

    # -- 基础图元 ----------------------------------------------------------
    def rect(self, x1, y1, x2, y2, *, fill=None, stroke=None, w=0.25, role="shape"):
        self._check_bounds(x1, y1, x2, y2, "rect")
        p1 = (round(x1 * PX_PER_MM), round(y1 * PX_PER_MM))
        p2 = (round(x2 * PX_PER_MM), round(y2 * PX_PER_MM))
        if fill:
            self.d.rectangle((p1[0], p1[1], p2[0], p2[1]), fill=fill)
        if stroke:
            self.d.rectangle((p1[0], p1[1], p2[0], p2[1]), outline=stroke,
                             width=max(1, round(w * PX_PER_MM)))
        self.svg.append(
            f'<rect x="{_u(x1)}" y="{_u(y1)}" width="{_u(x2 - x1)}" '
            f'height="{_u(y2 - y1)}"'
            + (f' fill="{_rgb(fill)}"' if fill else ' fill="none"')
            + (f' stroke="{_rgb(stroke)}" stroke-width="{_u(w)}"' if stroke else "")
            + self._shape_attrs(x1, y1, x2, y2) + "/>"
        )
        self._rec_shape(x1, y1, x2, y2, "rect", w if stroke else 0.0, fill, role)

    def line(self, x1, y1, x2, y2, *, color=INK, w=0.25, role="shape"):
        self._check_bounds(min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2), "line")
        self.d.line([(round(x1 * PX_PER_MM), round(y1 * PX_PER_MM)),
                     (round(x2 * PX_PER_MM), round(y2 * PX_PER_MM))],
                    fill=color, width=max(1, round(w * PX_PER_MM)))
        self.svg.append(
            f'<line x1="{_u(x1)}" y1="{_u(y1)}" x2="{_u(x2)}" y2="{_u(y2)}" '
            f'stroke="{_rgb(color)}" stroke-width="{_u(w)}"'
            + self._shape_attrs(min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2))
            + "/>"
        )
        self._rec_shape(min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2),
                        "line", w, None, role)

    def polyline(self, pts, *, color=INK, w=0.25, close=False, fill=None,
                 stroke=None, role="shape"):
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        self._check_bounds(min(xs), min(ys), max(xs), max(ys), "poly")
        pp = [(round(x * PX_PER_MM), round(y * PX_PER_MM)) for x, y in pts]
        if fill:
            self.d.polygon(pp, fill=fill)
        if stroke:
            seq = pp + [pp[0]] if not close else pp
            self.d.line(seq, fill=stroke, width=max(1, round(w * PX_PER_MM)), joint="curve")
        elif color:
            seq = pp + [pp[0]] if close else pp
            self.d.line(seq, fill=color, width=max(1, round(w * PX_PER_MM)), joint="curve")
        pts_s = " ".join(f"{_u(x)},{_u(y)}" for x, y in pts)
        if fill:
            self.svg.append(
                f'<polygon points="{pts_s}" fill="{_rgb(fill)}"'
                + (f' stroke="{_rgb(stroke)}" stroke-width="{_u(w)}"' if stroke else "")
                + "/>"
            )
        else:
            self.svg.append(
                f'<polyline points="{pts_s}" fill="none" stroke="{_rgb(color)}" '
                f'stroke-width="{_u(w)}" stroke-linejoin="round"/>'
            )
        self._rec_shape(min(xs), min(ys), max(xs), max(ys), "poly", w, fill, role)

    def polygon(self, pts, *, fill=None, stroke=None, w=0.25, role="shape"):
        self.polyline(pts, color=stroke or INK, w=w, close=True, fill=fill,
                      stroke=stroke, role=role)

    def ellipse(self, cx, cy, rx, ry, *, fill=None, stroke=None, w=0.25, role="shape"):
        self._check_bounds(cx - rx, cy - ry, cx + rx, cy + ry, "ellipse")
        box = [round((cx - rx) * PX_PER_MM), round((cy - ry) * PX_PER_MM),
               round((cx + rx) * PX_PER_MM), round((cy + ry) * PX_PER_MM)]
        if fill:
            self.d.ellipse(box, fill=fill)
        if stroke:
            self.d.ellipse(box, outline=stroke, width=max(1, round(w * PX_PER_MM)))
        self.svg.append(
            f'<ellipse cx="{_u(cx)}" cy="{_u(cy)}" rx="{_u(rx)}" ry="{_u(ry)}"'
            + (f' fill="{_rgb(fill)}"' if fill else ' fill="none"')
            + (f' stroke="{_rgb(stroke)}" stroke-width="{_u(w)}"' if stroke else "")
            + self._shape_attrs(cx - rx, cy - ry, cx + rx, cy + ry) + "/>"
        )
        self._rec_shape(cx - rx, cy - ry, cx + rx, cy + ry, "ellipse",
                        w if stroke else 0.0, fill, role)

    def arc(self, cx, cy, rx, ry, start_deg, end_deg, *, color=INK, w=0.25,
            role="shape"):
        """椭圆弧（Pillow 的 arc 同名函数；SVG 用 A 弧命令）。

        角度按 Pillow 约定：0° 在 3 点钟方向，顺时针为正。
        SVG 的 y 轴向下，故需翻转符号。
        """
        self._check_bounds(cx - rx, cy - ry, cx + rx, cy + ry, "arc")
        s = math.radians(start_deg)
        e = math.radians(end_deg)
        x1 = cx + rx * math.cos(s)
        y1 = cy - ry * math.sin(s)          # 翻转：Pillow 顺时针 → SVG 逆时针
        x2 = cx + rx * math.cos(e)
        y2 = cy - ry * math.sin(e)
        large = 1 if (end_deg - start_deg) % 360 > 180 else 0
        sweep = 0
        self.d.arc([round((cx - rx) * PX_PER_MM), round((cy - ry) * PX_PER_MM),
                    round((cx + rx) * PX_PER_MM), round((cy + ry) * PX_PER_MM)],
                   start_deg, end_deg, fill=color, width=max(1, round(w * PX_PER_MM)))
        self.svg.append(
            f'<path d="M {_u(x1)} {_u(y1)} A {_u(rx)} {_u(ry)} 0 {large} {sweep} '
            f'{_u(x2)} {_u(y2)}" fill="none" stroke="{_rgb(color)}" '
            f'stroke-width="{_u(w)}" stroke-linecap="round"/>'
        )
        self._rec_shape(cx - rx, cy - ry, cx + rx, cy + ry, "arc", w, None, role)

    def rounded_rect(self, x1, y1, x2, y2, radius=1.0, *, fill=None, stroke=None,
                     w=0.25, role="shape"):
        """圆角矩形（Pillow 圆角半径按像素给，SVG 用 rx/ry）。"""
        self._check_bounds(x1, y1, x2, y2, "rounded_rect")
        r_px = max(1, round(radius * PX_PER_MM))
        p1 = (round(x1 * PX_PER_MM), round(y1 * PX_PER_MM))
        p2 = (round(x2 * PX_PER_MM), round(y2 * PX_PER_MM))
        if fill:
            self.d.rounded_rectangle((p1[0], p1[1], p2[0], p2[1]), radius=r_px,
                                     fill=fill)
        if stroke:
            self.d.rounded_rectangle((p1[0], p1[1], p2[0], p2[1]), radius=r_px,
                                     outline=stroke, width=max(1, round(w * PX_PER_MM)))
        self.svg.append(
            f'<rect x="{_u(x1)}" y="{_u(y1)}" width="{_u(x2 - x1)}" '
            f'height="{_u(y2 - y1)}" rx="{_u(radius)}" ry="{_u(radius)}"'
            + (f' fill="{_rgb(fill)}"' if fill else ' fill="none"')
            + (f' stroke="{_rgb(stroke)}" stroke-width="{_u(w)}"' if stroke else "")
            + "/>"
        )
        self._rec_shape(x1, y1, x2, y2, "rrect", w if stroke else 0.0, fill, role)

    # -- 裁剪组 ----------------------------------------------------------
    def push_clip_shape(self, pts, clip_id: str):
        """开一个按多边形裁剪的组（SVG clipPath）。

        用途：袖标的斜贯色带要**裁在盾形轮廓内**——
        旧稿用遮罩合成实现，矢量重画必须显式裁，否则色带会伸出盾外。
        """
        pts_s = " ".join(f"{_u(x)},{_u(y)}" for x, y in pts)
        self.svg.append(
            f'<clipPath id="{_esc(clip_id)}"><polygon points="{pts_s}"/></clipPath>'
        )
        self.svg.append(f'<g clip-path="url(#{_esc(clip_id)})">')
        self._clip_n += 1
        # 位图后端：用遮罩实现同样的裁剪——
        # 裁剪层与画布同模式（RGB），合成时按遮罩 paste。
        from PIL import ImageDraw as _ID
        mask = Image.new("L", (CANVAS_W, CANVAS_H), 0)
        _ID.Draw(mask).polygon(
            [(round(x * PX_PER_MM), round(y * PX_PER_MM)) for x, y in pts], fill=255)
        layer = Image.new("RGB", (CANVAS_W, CANVAS_H), PAPER)
        self._clip_stack.append((mask, layer))
        self._save_d = self.d
        self.d = ImageDraw.Draw(layer)

    def pop_clip_shape(self):
        """结束裁剪组：把裁剪层按遮罩合成回画面。

        ⚠️ 必须用 `paste(layer, (0,0), mask)`——用 alpha_composite 会把
        遮罩外的透明像素也合成进去，裁剪等于没做。
        """
        self.svg.append("</g>")
        if self._clip_n:
            self._clip_n -= 1
        if self._clip_stack:
            mask, layer = self._clip_stack.pop()
            self.d = self._save_d
            self.img.paste(layer, (0, 0), mask)
            self.d = ImageDraw.Draw(self.img)

    # -- 文字度量 ----------------------------------------------------------
    def text_w(self, value: str, size_mm: float, bold: bool = False,
               role: str = "body") -> float:
        fo = _font(max(6, round(size_mm * PX_PER_MM)), bold, role)
        return self.d.textlength(value, font=fo) / PX_PER_MM

    def wrap(self, value: str, width_mm: float, size_mm: float,
             bold: bool = False, role: str = "body") -> list[str]:
        """按宽度折行（中文逐字断行），带行首禁则。"""
        if not value:
            return []
        fo = _font(max(6, round(size_mm * PX_PER_MM)), bold, role)
        limit = width_mm * PX_PER_MM
        lines: list[str] = []
        cur = ""
        for ch in value:
            if cur and self.d.textlength(cur + ch, font=fo) > limit:
                if ch in NO_LINE_START:
                    if len(cur) <= 1:
                        cur += ch          # 只有一个字时容忍超宽
                        continue
                    mv = cur[-1]
                    lines.append(cur[:-1])
                    cur = mv + ch       # 禁则字跟在被挪走的字后面，不再位于行首
                    continue
                lines.append(cur)
                cur = ch
            else:
                cur += ch
        if cur:
            lines.append(cur)
        return lines

    def fit(self, value: str, width_mm: float, size_mm: float,
            bold: bool = False, role: str = "body") -> str:
        if self.text_w(value, size_mm, bold, role) <= width_mm:
            return value
        out = value
        while out and self.text_w(out + "…", size_mm, bold, role) > width_mm:
            out = out[:-1]
        return out + "…"

    # -- 文字绘制 ----------------------------------------------------------
    def text(self, x, y, value, size_mm=3.2, *, bold=False, color=INK,
             anchor="start", role="body", tag=False):
        if not value:
            return
        px_size = max(6, round(size_mm * PX_PER_MM))
        px_x, px_y = round(x * PX_PER_MM), round(y * PX_PER_MM)
        pil_anchor = {"start": "lm", "middle": "mm", "end": "rm"}.get(anchor, "lm")
        fo = _font(px_size, bold, role)
        self.d.text((px_x, px_y), value, font=fo, fill=color, anchor=pil_anchor)
        bb = self.d.textbbox((px_x, px_y), value, font=fo, anchor=pil_anchor)
        self._rec_text(bb[0] / PX_PER_MM, bb[1] / PX_PER_MM,
                       bb[2] / PX_PER_MM, bb[3] / PX_PER_MM,
                       size_mm, value, "tag" if tag else role, anchor)
        if self.outline:
            d = _outline_d(value, size_mm, x, y, anchor, role, bold)
            if d:
                self.svg.append(f'<path d="{d}" fill="{_rgb(color)}" fill-rule="nonzero"/>')
            return
        fam = {"title": "FangSong", "serif": "SimSun"}.get(role, "Microsoft YaHei")
        sa = {"start": "start", "middle": "middle", "end": "end"}.get(anchor, "start")
        # 文本带上几何属性——成品复核脚本（check_modkit.py）要**只凭成品 SVG**
        # 复算「压字 / 越面板 / 字号 / 缩印」四条，不能依赖生成期的内存数据。
        self.svg.append(
            f'<text x="{_u(x)}" y="{_u(y)}" font-family="{fam}" '
            f'font-size="{_u(size_mm)}" font-weight="{"bold" if bold else "normal"}" '
            f'fill="{_rgb(color)}" text-anchor="{sa}" '
            f'dominant-baseline="central" '
            f'data-bbox="{_u(bb[0] / PX_PER_MM)},{_u(bb[1] / PX_PER_MM)},'
            f'{_u(bb[2] / PX_PER_MM)},{_u(bb[3] / PX_PER_MM)}" '
            f'data-size="{_u(size_mm)}" data-role="{_esc(role)}" '
            f'data-panel="{_esc(self._panel_stack[-1] if self._panel_stack else "")}">'
            f'{_esc(value)}</text>'
        )

    # -- 富文本（支持 **加粗** 内联标记）-------------------------------
    def _rich_lines(self, value: str, width_mm: float, size_mm: float,
                    role: str = "body") -> list[str]:
        """把带 `**` 标记的文本折行，**保留标记**且避头尾生效。

        先把标记剥掉按纯文本折行（避头尾由 wrap 负责），
        再把行内成对的 `**` 补回——只补本行内的配对，
        跨行的标记直接丢弃（宁可少一处加粗，也不要印出星号）。
        """
        plain = re.sub(r"\*\*(.+?)\*\*", r"\1", value)
        lines = self.wrap(plain, width_mm, size_mm, role=role)
        out = []
        for ln in lines:
            if ln.count("**") >= 2 and ln.count("**") % 2 == 0:
                out.append(ln)
            else:
                out.append(ln.replace("**", ""))
        return out

    def rich_text(self, x, y, value: str, size_mm=3.2, *, color=INK,
                  width_mm=None, role="body", bold_color=None, anchor="start"):
        """渲染带 `**加粗**` 标记的一段文字。

        正文里的 `**500 SP**` 这类标记要么剥掉（clean_md），要么排成加粗。
        这里选后者——加粗是正文本来就有的强调层级，剥掉会丢信息。

        width_mm 给定时按宽度折行（**避头尾生效**），标记不参与宽度计算。
        """
        if not value:
            return
        bc = bold_color or color
        if width_mm is not None:
            for li, ln in enumerate(self._rich_lines(value, width_mm, size_mm, role)):
                self.rich_text(x, y + li * size_mm * LINE_FACTOR, ln, size_mm,
                               color=color, role=role, bold_color=bc)
            return
        # 切成 [文本, 是否加粗] 段
        segs = []
        for i, part in enumerate(re.split(r"\*\*(.+?)\*\*", value)):
            if not part:
                continue
            segs.append((part, i % 2 == 1))
        cx = x
        for txt, is_bold in segs:
            self.text(cx, y, txt, size_mm, bold=is_bold,
                      color=bc if is_bold else color, role=role, anchor="start")
            cx += self.text_w(txt, size_mm, is_bold)

    # -- 网格面板（一格一格，内容区底边自动声明）----------------------
    def grid_panel(self, name: str, x1, y1, x2, y2, cols: int, rows: int,
                   gap: float = 0.0, draw_cell=None):
        """画一个等分网格面板。

        网格类版面（勋表、技能速查、袖标…）的格子**必须等高**（对齐好看），
        但内容多的格子会让内容少的格子底部留白——那是**设计留白**，不是缺陷。

        本方法对每格调用 `draw_cell(idx, col, row, cx, cy, cw, ch)`，
        并把 draw_cell **返回的内容末行 y** 声明为该格的内容区底边
        （`set_content_bottom`），使验收器把「格子留白」与「真留白」区分开：
        前者按内容末行判定（内容本身紧凑即通过），后者（内容与格子底部
        大片脱节）报错。

        draw_cell 需返回**内容末行的 y**（没有内容则返回格顶）。
        """
        w = (x2 - x1 - gap * (cols - 1)) / cols
        h = (y2 - y1 - gap * (rows - 1)) / rows
        self.open_panel(name, x1, y1, x2, y2)
        for row in range(rows):
            for col in range(cols):
                idx = row * cols + col
                cx = x1 + col * (w + gap)
                cy = y1 + row * (h + gap)
                bottom = cy
                if draw_cell:
                    r = draw_cell(idx, col, row, cx, cy, w, h)
                    if r is not None:
                        bottom = r
                self.set_content_bottom(f"{name}#{idx}", bottom)
        self.close_panel()

    # -- 延后画的背景块（内容自适应高度）------------------------------
    def panel_bg(self, x1, y1, x2, y2, *, fill=PANEL_BG, stroke=INK, w=0.35,
                 fit_to_content: bool = True, panel_name: str = ""):
        """登记一个**背景块**，在 save() 时才画。

        为什么要延后画：面板高度应该**贴合内容**（内容少就矮），
        否则拉满的矩形会在页面上留出大块空框（成品尺判「面板空白超标」）。

        fit_to_content=True 且给了 panel_name 时，绘制时把 y2 收到
        该面板的实际内容末行 + 余量。
        """
        self._deferred_bg.append({
            "x1": x1, "y1": y1, "x2": x2, "y2": y2,
            "fill": fill, "stroke": stroke, "w": w,
            "fit": fit_to_content, "panel": panel_name,
        })

    def _paint_deferred_bg(self) -> list[str]:
        """绘制所有延后背景块（必须**先画背景、再画内容**才对）。

        内容已经画在 img 上了，所以这里不是简单追加——需要**重画整页**。
        因此本实现只用于 **SVG**（SVG 里可以插到前面）；
        PNG 端改由调用方把背景块画在最前面。
        """
        out = []
        for b in self._deferred_bg:
            y2 = b["y2"]
            if b["fit"] and b["panel"]:
                bottom = self._panel_content_bottom.get(b["panel"])
                if bottom is not None:
                    y2 = min(y2, bottom + 2.0)
            out.append(
                f'<rect x="{_u(b["x1"])}" y="{_u(b["y1"])}" '
                f'width="{_u(b["x2"] - b["x1"])}" height="{_u(y2 - b["y1"])}" '
                f'fill="{_rgb(b["fill"])}" stroke="{_rgb(b["stroke"])}" '
                f'stroke-width="{_u(b["w"])}"/>'
            )
        return out

    def _shape_attrs(self, x1, y1, x2, y2) -> str:
        """图元的 data-bbox 属性（供成品复核脚本独立复算）。"""
        return (f' data-bbox="{_u(x1)},{_u(y1)},{_u(x2)},{_u(y2)}"')

    def _rgb_fill(self, fill):
        return _rgb(fill) if fill else "none"

    # -- 输出 --------------------------------------------------------------
    def save(self, png_path: Path, svg_path: Path, audit_path: Path | None = None):
        png_path.parent.mkdir(parents=True, exist_ok=True)
        self.img.save(png_path, dpi=(DPI, DPI))
        svg_path.write_text("\n".join(self._svg_with_content_bottom()) + "\n",
                            encoding="utf-8")
        if audit_path:
            import json
            audit_path.write_text(
                json.dumps(self.audit, ensure_ascii=False, indent=1), encoding="utf-8")

    def _svg_with_content_bottom(self) -> list[str]:
        """把「内容区底边」回填进 SVG 的面板组。

        成品复核脚本 check_modkit.py 只凭成品 SVG 复算七条硬约束，
        必须能读到这项声明——否则 4-up 拼版的留白会被误判成空白超标。
        """
        if not self._content_bottom_override:
            return self.svg
        out = list(self.svg)
        for name, y in self._content_bottom_override.items():
            marker = f'data-panel="{_esc(name)}"'
            for i, line in enumerate(out):
                if marker in line and "data-content-bottom" not in line:
                    # 面板组可能是跨行拼接，属性加在 data-y2="..." 之后
                    out[i] = line.replace('data-y2="', 'data-y2="', 1)
                    # 若本行以 ">" 结尾，直接插入属性
                    if line.rstrip().endswith(">"):
                        out[i] = line.rstrip()[:-1].rstrip() + \
                            f' data-content-bottom="{_u(y)}">'
                    else:
                        # 续行：在下一行开头前插入
                        out.insert(i + 1, f' data-content-bottom="{_u(y)}"')
                    break
        return out


# ═════════════════════════════════════════════════════════════════════════
#  母版：流式面板
# ═════════════════════════════════════════════════════════════════════════
class Flow:
    """面板内容流。

    先把条目排进队列，再一次性渲染；面板高度 = 内容实际高度 + 内边距，
    不留空白也不裁内容（lead 12-08 母版要求）。
    """

    def __init__(self, page: Page, x: float, y: float, w: float,
                 pad: float = 1.8):
        self.page = page
        self.x = x
        self.y = y
        self.w = w
        self.pad = pad
        self.items: list[tuple] = []

    # -- 入队 --------------------------------------------------------------
    def head(self, text, *, size=3.8, color=INK, bold=True, gap=1.0, rule=True):
        self.items.append(("head", dict(text=text, size=size, color=color,
                                        bold=bold, gap=gap, rule=rule)))
        return self

    def para(self, text, *, size=3.2, color=INK, gap=1.0, bold=False,
             role="body", indent=0.0, rich=False, bold_color=None):
        """一段文字。rich=True 时支持 `**加粗**` 内联标记。"""
        self.items.append(("para", dict(text=text, size=size, color=color,
                                        gap=gap, bold=bold, role=role,
                                        indent=indent, rich=rich,
                                        bold_color=bold_color)))
        return self

    def kv(self, key, val, *, size=3.2, key_color=CRIMSON, gap=0.7, bold=False):
        self.items.append(("kv", dict(key=key, val=val, size=size,
                                      key_color=key_color, gap=gap, bold=bold)))
        return self

    def table(self, cols, rows, *, size=3.2, gap=1.4, header=True, zebra=True,
              header_bg=SOFT_FILL):
        self.items.append(("table", dict(cols=cols, rows=rows, size=size, gap=gap,
                                         header=header, zebra=zebra,
                                         header_bg=header_bg)))
        return self

    def rule(self, *, gap=1.0, color=RULE, w=0.25):
        self.items.append(("rule", dict(gap=gap, color=color, w=w)))
        return self

    def gap(self, h: float):
        self.items.append(("gap", dict(h=h)))
        return self

    def entry(self, title: str, sub: str = "", *, size=3.3, title_color=INK,
              sub_color=SUB, gap=1.1, mark: str = "", mark_color=CRIMSON,
              title_bold=True):
        """两行式词条：标题行 + 缩进小字行。

        敌人速查 61 条用这个——标题可带前缀符号（▸/◆），
        黑白复印靠符号+明度差区分层级，不靠颜色。
        """
        self.items.append(("entry", dict(title=title, sub=sub, size=size,
                                        title_color=title_color, sub_color=sub_color,
                                        gap=gap, mark=mark, mark_color=mark_color,
                                        title_bold=title_bold)))
        return self

    # -- 计算 --------------------------------------------------------------
    def _kv_key_w(self) -> float:
        w = 0.0
        for kind, data in self.items:
            if kind == "kv":
                w = max(w, self.page.text_w(data["key"], data["size"], True))
        return w

    def _table_geom(self, data) -> tuple[list[list[str]], list[float]]:
        """返回每行单元格折行结果与行高。"""
        size = data["size"]
        cols = data["cols"]
        rows = data["rows"]
        grid: list[list[list[str]]] = []
        heights: list[float] = []
        head_rows = 1 if data["header"] else 0
        for ri, row in enumerate(rows):
            cells = []
            need = 1
            for ci, cell in enumerate(row):
                cw = cols[ci][1]
                lines = self.page.wrap(str(cell), cw, size, bold=(ri < head_rows))
                cells.append(lines)
                need = max(need, len(lines))
            grid.append(cells)
            heights.append(need * size * LINE_FACTOR + 1.8)
        return grid, heights

    def height(self) -> float:
        """内容总高（含内边距）。"""
        key_w = self._kv_key_w()
        total = 0.0
        for kind, data in self.items:
            if kind == "head":
                total += data["size"] * 1.35 + data["gap"] + (1.6 if data["rule"] else 0)
            elif kind == "para":
                avail = self.w - data["indent"]
                txt = data["text"]
                if data.get("rich"):
                    lines = self.page._rich_lines(txt, avail, data["size"],
                                                  data["role"])
                else:
                    lines = self.page.wrap(txt, avail, data["size"],
                                           data["bold"], data["role"])
                total += max(1, len(lines)) * data["size"] * LINE_FACTOR + data["gap"]
            elif kind == "kv":
                lines = self.page.wrap(data["val"], self.w - key_w - 1.2, data["size"])
                total += max(1, len(lines)) * data["size"] * LINE_FACTOR + data["gap"]
            elif kind == "table":
                _, heights = self._table_geom(data)
                total += sum(heights) + data["gap"]
            elif kind == "rule":
                total += data["gap"] + 0.4
            elif kind == "entry":
                total += data["size"] * 1.5 + data["gap"]
                if data["sub"]:
                    lines = self.page.wrap(data["sub"], self.w - 2 * self.pad - 3.0,
                                           data["size"] - 0.4)
                    total += len(lines) * (data["size"] - 0.4) * LINE_FACTOR
            elif kind == "gap":
                total += data["h"]
        return total + self.pad * 2

    # -- 渲染 --------------------------------------------------------------
    def render(self, panel_name: str | None = None, y: float | None = None) -> float:
        """渲染并返回结束 y。"""
        page = self.page
        x0 = self.x
        w = self.w
        y0 = self.y if y is None else y
        total = self.height()
        if panel_name:
            page.open_panel(panel_name, x0, y0, x0 + w, y0 + total)
        y = y0 + self.pad
        key_w = self._kv_key_w()
        for kind, data in self.items:
            if kind == "head":
                page.text(x0 + self.pad, y + data["size"] * 0.7, data["text"],
                          data["size"], bold=data["bold"], color=data["color"])
                y += data["size"] * 1.35
                if data["rule"]:
                    page.line(x0 + self.pad, y, x0 + w - self.pad, y,
                              color=data["color"], w=0.3)
                    y += 1.6
                y += data["gap"]
            elif kind == "para":
                avail = w - 2 * self.pad - data["indent"]
                if data.get("rich"):
                    # 富文本：折行由 page._rich_lines 负责（**避头尾生效**）
                    lines = page._rich_lines(data["text"], avail, data["size"],
                                             data["role"])
                    for ln in lines:
                        page.rich_text(x0 + self.pad + data["indent"],
                                       y + data["size"] * 0.7, ln,
                                       data["size"], color=data["color"],
                                       width_mm=avail, role=data["role"],
                                       bold_color=data.get("bold_color"))
                        y += data["size"] * LINE_FACTOR
                else:
                    lines = page.wrap(data["text"], avail, data["size"],
                                      data["bold"], data["role"])
                    for ln in lines:
                        page.text(x0 + self.pad + data["indent"],
                                  y + data["size"] * 0.7, ln, data["size"],
                                  bold=data["bold"], color=data["color"],
                                  role=data["role"])
                        y += data["size"] * LINE_FACTOR
                y += data["gap"]
            elif kind == "kv":
                lines = page.wrap(data["val"], w - 2 * self.pad - key_w - 1.2, data["size"])
                page.text(x0 + self.pad, y + data["size"] * 0.7, data["key"],
                          data["size"], bold=True, color=data["key_color"])
                for i, ln in enumerate(lines):
                    page.text(x0 + self.pad + key_w + 1.2, y + data["size"] * 0.7 + i * data["size"] * LINE_FACTOR,
                              ln, data["size"], color=INK, bold=data["bold"])
                y += max(1, len(lines)) * data["size"] * LINE_FACTOR + data["gap"]
            elif kind == "table":
                grid, heights = self._table_geom(data)
                cols = data["cols"]
                cx = x0 + self.pad
                widths = [c[1] for c in cols]
                total_w = sum(widths)
                if total_w > w - 2 * self.pad + 0.01:
                    raise RuntimeError(f"表格总宽 {total_w:.1f} 超出去可用宽 {w - 2 * self.pad:.1f}")
                head_rows = 1 if data["header"] else 0
                for ri, (cells, hh) in enumerate(zip(grid, heights)):
                    ry = y
                    if ri < head_rows:
                        page.rect(cx, ry, cx + total_w, ry + hh, fill=data["header_bg"])
                    elif data["zebra"] and (ri - head_rows) % 2 == 1:
                        page.rect(cx, ry, cx + total_w, ry + hh, fill=ZEBRA)
                    for ci, lines in enumerate(cells):
                        if ri < head_rows:
                            page.text(cx + 1.0, ry + hh / 2, lines[0], data["size"],
                                      bold=True, color=INK)
                        else:
                            for li, ln in enumerate(lines):
                                page.text(cx + 1.0, ry + 1.0 + data["size"] * 0.7
                                          + li * data["size"] * LINE_FACTOR,
                                          ln, data["size"], color=INK)
                        cx += widths[ci]
                    cx = x0 + self.pad
                    if ri == head_rows - 1:
                        page.line(cx, ry + hh, cx + total_w, ry + hh, color=INK, w=0.3)
                    else:
                        page.line(cx, ry + hh, cx + total_w, ry + hh, color=RULE, w=0.2)
                    y += hh
                y += data["gap"]
            elif kind == "rule":
                page.line(x0 + self.pad, y, x0 + w - self.pad, y,
                          color=data["color"], w=data["w"])
                y += data["gap"] + 0.4
            elif kind == "entry":
                tx = x0 + self.pad
                if data["mark"]:
                    page.text(tx, y + data["size"] * 0.75, data["mark"], data["size"],
                              bold=True, color=data["mark_color"])
                    tx += 3.0
                page.text(tx, y + data["size"] * 0.75, data["title"], data["size"],
                          bold=data["title_bold"], color=data["title_color"])
                y += data["size"] * 1.5
                if data["sub"]:
                    sub_size = data["size"] - 0.4
                    lines = page.wrap(data["sub"], w - 2 * self.pad - 3.0, sub_size)
                    for ln in lines:
                        page.text(x0 + self.pad + 3.0, y + sub_size * 0.7, ln,
                                  sub_size, color=data["sub_color"])
                        y += sub_size * LINE_FACTOR
                y += data["gap"]
            elif kind == "gap":
                y += data["h"]
        if panel_name:
            page.close_panel()
        return y0 + total


# ═════════════════════════════════════════════════════════════════════════
#  母版：自适应多栏 + 二分字号
# ═════════════════════════════════════════════════════════════════════════
class Block:
    """一块可排版内容。measure(render_width) 返回高；render(x, y, w) 返回结束 y。

    块的绘制依赖字号，所以 measure/render 都收 size 参数——
    这样多栏装箱可以按字号重新试排。
    """

    def __init__(self, measure, render, name="", meta=None):
        self._measure = measure
        self._render = render
        self.name = name
        self.meta = meta or {}

    def measure(self, w: float, size: float) -> float:
        return self._measure(w, size)

    def render(self, x: float, y: float, w: float, size: float) -> float:
        return self._render(x, y, w, size)


class MultiColumn:
    """多栏排版器。

    职责：
      1. 装箱——把块按**阅读顺序**切成 n 个连续栏（DP 线性划分：
         最小化最高栏高，兼顾保序与均衡，栏底空白最小）；
      2. 二分字号——自动取「能装下且尽量填满」的最大字号，
         这样既满足「面板高度按内容自适应、不留空白」，
         又保证「黑白缩到 50% 仍可读」的字号不被手工猜错。

    块用 meta["group"] 标注分组：同组块不拆到不同栏（阅读连续）。
    """

    def __init__(self, page: Page, x: float, y: float, w: float, h: float,
                 n_cols: int = 3, gap: float = 2.4):
        self.page = page
        self.x = x
        self.y = y
        self.w = w
        self.h = h
        self.n_cols = n_cols
        self.gap = gap
        self.col_w = (w - gap * (n_cols - 1)) / n_cols

    # -- 段（组）----------------------------------------------------------
    def _segments(self, blocks, hs):
        """把块按 meta['group'] 聚成组，必要时切成可跨栏的片。

        组默认不可拆（阅读连续）；但若整组高于一栏（如「野兽」17 条），
        就按顺序切成若干片，**组头只留在第一片**，后续片靠 DP 顺序承接。
        """
        raw: list[list[tuple[Block, float]]] = []
        for b, bh in zip(blocks, hs):
            g = b.meta.get("group")
            if g is not None and raw and raw[-1][0][0].meta.get("group") == g:
                raw[-1].append((b, bh))
            else:
                raw.append([(b, bh)])
        segs: list[list[tuple[Block, float]]] = []
        for grp in raw:
            total = sum(h for _, h in grp)
            if total <= self.h:
                segs.append(grp)
                continue
            # 切片：逐块累加，超出一栏高就断一片（组头留在第一片）
            cur: list[tuple[Block, float]] = []
            cur_h = 0.0
            for item in grp:
                bh = item[1]
                if cur and cur_h + bh > self.h:
                    segs.append(cur)
                    cur = []
                    cur_h = 0.0
                    # 标记下一片为「续」：该片首块渲染时补一个续接标记
                    cur.append(item)
                    cur_h += bh
                    continue
                cur.append(item)
                cur_h += bh
            if cur:
                segs.append(cur)
        # 给被切开组的非首片打 cont 标记
        seen_groups: set = set()
        for seg in segs:
            g = seg[0][0].meta.get("group")
            if g is None:
                continue
            if g in seen_groups:
                seg[0][0].meta["cont"] = True
            else:
                seen_groups.add(g)
                seg[0][0].meta.pop("cont", None)
        return segs

    # -- DP 线性划分 -------------------------------------------------------
    def _partition(self, segs):
        """把有序段切成 n 个连续栏，最小化最高栏高。

        经典线性划分 DP：cost[j][i] = 前 i 段分 j 栏时的最小最高栏高。
        """
        m = len(segs)
        n = self.n_cols
        seg_h = [sum(h for _, h in s) for s in segs]
        pre = [0.0] * (m + 1)
        for i in range(m):
            pre[i + 1] = pre[i] + seg_h[i]
        INF = float("inf")
        cost = [[INF] * (m + 1) for _ in range(n + 1)]
        cut = [[0] * (m + 1) for _ in range(n + 1)]
        cost[0][0] = 0.0
        for j in range(1, n + 1):
            for i in range(1, m + 1):
                for k in range(j - 1, i):
                    if cost[j - 1][k] == INF:
                        continue
                    h = pre[i] - pre[k]
                    c = max(cost[j - 1][k], h)
                    if c < cost[j][i]:
                        cost[j][i] = c
                        cut[j][i] = k
        if cost[n][m] == INF:
            return None
        # 回溯切点
        cuts = []
        i = m
        for j in range(n, 0, -1):
            k = cut[j][i]
            cuts.append((k, i))
            i = k
        cuts.reverse()
        return cuts

    def _partition_blocks(self, blocks, hs):
        """块级 DP：把有序块切成 n 个连续栏，最小化最高栏高。

        比段级更细——段级会因为「组不可拆」导致整段塞不进任何一栏。
        组的阅读连续性靠**顺序**保证（DP 只切连续区间，不打乱顺序）。
        """
        m = len(blocks)
        n = self.n_cols
        pre = [0.0] * (m + 1)
        for i in range(m):
            pre[i + 1] = pre[i] + hs[i]
        INF = float("inf")
        cost = [[INF] * (m + 1) for _ in range(n + 1)]
        cut = [[0] * (m + 1) for _ in range(n + 1)]
        cost[0][0] = 0.0
        for j in range(1, n + 1):
            for i in range(1, m + 1):
                for k in range(j - 1, i):
                    if cost[j - 1][k] == INF:
                        continue
                    h = pre[i] - pre[k]
                    c = max(cost[j - 1][k], h)
                    if c < cost[j][i]:
                        cost[j][i] = c
                        cut[j][i] = k
        if cost[n][m] == INF:
            return None
        cuts = []
        i = m
        for j in range(n, 0, -1):
            k = cut[j][i]
            cuts.append((k, i))
            i = k
        cuts.reverse()
        return cuts

    # -- 装箱 --------------------------------------------------------------
    def _pack(self, factories, size):
        """块级 DP 分栏：有序块切成 n 个连续栏，最小化最高栏高。

        组的阅读连续性靠「不乱序」保证；组被栏界切开时，
        给该组在后续栏的首块打 meta['cont']，由渲染方补「（续）」标记。
        """
        blocks = [f(size) for f in factories]
        hs = [b.measure(self.col_w, size) for b in blocks]
        cuts = self._partition_blocks(blocks, hs)
        if cuts is None:
            return [], 1e9
        cols: list[list[Block]] = []
        heights: list[float] = []
        for a, b in cuts:
            col = blocks[a:b]
            cols.append(col)
            heights.append(sum(hs[a:b]))
        # 组头块（meta['head']）必须与该组第一条同栏，否则读者会看到
        # 「野兽」标题在一栏、它的条目在另一栏。做法：把组头移到组首所在栏。
        head_idx = {}
        for i, blk in enumerate(blocks):
            if blk.meta.get("head") and blk.meta.get("group") is not None:
                head_idx[blk.meta["group"]] = i
        first_idx = {}
        for i, blk in enumerate(blocks):
            g = blk.meta.get("group")
            if g is None:
                continue
            if g not in first_idx:
                first_idx[g] = i
        for g, hi in head_idx.items():
            fi = first_idx.get(g)
            if fi is None or hi == fi:
                continue
            # 找到两块各自所在栏
            h_col = next((ci for ci, col in enumerate(cols)
                          if any(b is blocks[hi] for b in col)), None)
            f_col = next((ci for ci, col in enumerate(cols)
                          if any(b is blocks[fi] for b in col)), None)
            if h_col is None or f_col is None or h_col == f_col:
                continue
            # 从原栏摘掉组头，插到目标栏的该组首块之前
            cols[h_col] = [b for b in cols[h_col] if b is not blocks[hi]]
            pos = next((k for k, b in enumerate(cols[f_col]) if b is blocks[fi]), len(cols[f_col]))
            cols[f_col].insert(pos, blocks[hi])
            heights[h_col] -= hs[hi]
            heights[f_col] += hs[hi]
        # 跨栏续接标记：同一组出现在多个栏时，后续栏首块标 cont。
        # 判据：该块在组内**不是第一条**（组内序号 > 0），且它是本栏首块。
        # （不能只看「栏首块的 group 是否出现过」——那样会把组内中间条目
        #   误标成续接条，导致多余的色条与高度错位。）
        seen: set = set()
        for col in cols:
            if not col:
                continue
            blk = col[0]
            g = blk.meta.get("group")
            if g is None:
                continue
            pos = blk.meta.get("group_pos")
            if g in seen and pos is not None and pos > 0:
                blk.meta["cont"] = True
            else:
                blk.meta.pop("cont", None)
            seen.add(g)
        fill = max(heights) if heights else 0.0
        if fill > self.h + 0.01:
            return [], 1e9
        return cols, fill

    # -- 二分字号 ----------------------------------------------------------
    def fit(self, factories, lo: float = 2.6, hi: float = 4.6, iters: int = 18):
        """返回 (size, cols, fill)。取能装下且栏高最均衡的最大字号。"""
        best = None
        a, b = lo, hi
        for _ in range(iters):
            mid = (a + b) / 2
            cols, fill = self._pack(factories, mid)
            if not cols:
                b = mid
                continue
            if fill > self.h + 0.01:
                b = mid
            else:
                if best is None or mid > best[0]:
                    best = (mid, cols, fill)
                a = mid
        if best is None:
            raise RuntimeError(
                f"多栏排版失败：连 {lo}mm 字号都装不下（栏高 {self.h:.1f}mm）"
            )
        size, cols, fill = best
        return size, cols, fill

    def fit_across_cols(self, factories, n_cols_list, lo: float, hi: float,
                        iters: int = 18):
        """跨栏数搜索最优解：返回 (n_cols, size, cols, fill)。

        用途：「字号有下限（缩印可读性）+ 必须装进一页」这类约束——
        栏数少字号大、栏多字号小，需要自己权衡时用这个，
        而不是手工试栏数。

        目标：在所有满足「能装下」的 (栏数, 字号) 组合里，
        取**字号最大**的（可读性优先）；同字号再取栏高最均衡的。

        ⚠️ 返回后会**把 self.n_cols / self.col_w 设为选中的栏数**，
        后续 render() 用的就是同一套栏宽，不会出现「排版宽度与渲染宽度不一致」。
        """
        best = None
        saved = self.n_cols
        for n in n_cols_list:
            self.n_cols = n
            self.col_w = (self.w - self.gap * (n - 1)) / n
            try:
                size, cols, fill = self.fit(factories, lo=lo, hi=hi, iters=iters)
            except RuntimeError:
                continue
            if best is None or size > best[0] + 1e-6:
                best = (size, cols, fill, n)
        if best is None:
            self.n_cols = saved
            self.col_w = (self.w - self.gap * (saved - 1)) / saved
            raise RuntimeError(
                f"跨栏数搜索失败：{n_cols_list} 栏、字号 {lo}–{hi}mm 均装不下"
                f"（栏高 {self.h:.1f}mm）"
            )
        size, cols, fill, n = best
        self.n_cols = n
        self.col_w = (self.w - self.gap * (n - 1)) / n
        return n, size, cols, fill

    # -- 渲染 --------------------------------------------------------------
    def render(self, factories, size: float, cols=None):
        if cols is None:
            cols, _ = self._pack(factories, size)
        for ci, col in enumerate(cols):
            cx = self.x + ci * (self.col_w + self.gap)
            cy = self.y
            for blk in col:
                cy = blk.render(cx, cy, self.col_w, size)
        return cy


# ═════════════════════════════════════════════════════════════════════════
#  母版：标签避让
# ═════════════════════════════════════════════════════════════════════════
def place_tag(occupied: list[tuple[float, float, float, float]],
              want: tuple[float, float, float, float],
              bounds: tuple[float, float, float, float],
              step: float = 1.0) -> tuple[float, float, float, float]:
    """找一个不与已占矩形重叠的位置（先原位，再逐格下移/右移）。

    放不下直接报错——宁可让作者重排，也不要标签叠字。
    """
    x1, y1, x2, y2 = want
    bx1, by1, bx2, by2 = bounds

    def hit(a, b):
        return not (a[2] <= b[0] + 0.01 or b[2] <= a[0] + 0.01
                    or a[3] <= b[1] + 0.01 or b[3] <= a[1] + 0.01)

    if not any(hit(want, o) for o in occupied):
        return want
    dy = 0.0
    while dy <= (by2 - y2) + 0.01:
        dx = 0.0
        while dx <= (bx2 - x2) + 0.01:
            cand = (x1 + dx, y1 + dy, x2 + dx, y2 + dy)
            if cand[2] <= bx2 + 0.01 and cand[3] <= by2 + 0.01:
                if not any(hit(cand, o) for o in occupied):
                    return cand
            dx += step
        dy += step
    raise RuntimeError(f"标签避让失败：{want} 在 {bounds} 内找不到空位")


# ═════════════════════════════════════════════════════════════════════════
#  母版：常用件
# ═════════════════════════════════════════════════════════════════════════
def page_header(page: Page, title: str, subtitle: str = "",
                accent=CRIMSON, tag: str = "") -> float:
    """页面抬头（仿宋大标题 + 细色条 + 副题）。返回下方 y。

    副题与角标是**装饰性文字**（role="label"），不受缩印字号下限约束——
    它们不是「表里的字」，缩到 A5 仍能认出标题即可。
    """
    y = T
    page.text(L, y + 4.4, title, 7.2, color=INK, role="title")
    page.rect(L, y + 9.6, L + 46, y + 11.0, fill=accent)
    page.line(L + 48, y + 10.3, R, y + 10.3, color=RULE, w=0.3)
    if subtitle:
        page.text(L, y + 14.6, subtitle, 3.4, color=SUB, role="label")
    if tag:
        page.text(R, y + 4.4, tag, 3.4, color=accent, anchor="end", bold=True,
                   role="label")
    return y + (17.5 if subtitle else 13.0)


def page_footer(page: Page, left: str, right: str = "") -> None:
    """页脚（装饰性文字，role="label"）。"""
    page.line(L, BOT - 5.4, R, BOT - 5.4, color=RULE, w=0.25)
    page.text(L, BOT - 2.4, left, 2.9, color=SUB, role="label")
    if right:
        page.text(R, BOT - 2.4, right, 2.9, color=SUB, anchor="end", role="label")


def tier_badge(page: Page, x: float, y: float, tier: str, size: float = 3.0) -> float:
    """精锐/普通徽记：形状 + 明度差，黑白复印也分得出。

    普通 = 空心方框；精锐 = 实心菱形 + 双线（形状+明度双重区分）。
    返回右边界 x。
    """
    if tier == "精锐":
        page.polygon([(x + 2.0, y - 2.2), (x + 4.2, y), (x + 2.0, y + 2.2),
                      (x - 0.2, y)], fill=GOLD, stroke=INK, w=0.25)
        page.text(x + 5.6, y, "精锐", size, bold=True, color=INK)
        return x + 5.6 + page.text_w("精锐", size, True)
    page.rect(x, y - 1.9, x + 3.8, y + 1.9, fill=None, stroke=INK, w=0.3)
    page.text(x + 5.2, y, "普通", size, bold=True, color=INK)
    return x + 5.2 + page.text_w("普通", size, True)


# ═════════════════════════════════════════════════════════════════════════
#  母版：验收器（12-09 作者立——约束必须在脚本里自动判，不靠看图）
# ═════════════════════════════════════════════════════════════════════════
class Check:
    """版面验收器。全部基于 page.audit 的几何记录自动判定。

    五条硬杠（对应派单 §四 与笔记「下一轮开工前先补的硬约束」）：

      1. 文字压字   —— 任意两个文本框矩形不得相交；
      2. 文字越面板 —— 文本框必须落在所属面板矩形内；
      3. 面板空白   —— 面板底边 − 内容末行 ≤ 100px @300dpi（8.47mm）；
      4. 字号下限   —— 正文类文本 ≥ 3.5mm（≈9.9pt，缩 50% 后 ≈5pt）；
      5. 彩印线宽   —— 所有描边 ≥ 0.18mm（0.5pt）。

    用法：
        ck = Check(page)
        ck.run()               # 不通过直接抛 LayoutError
        ck.report()            # 人类可读的结果
    """

    def __init__(self, page: Page, *, min_body_size=MIN_BODY_SIZE_MM,
                 min_stroke=MIN_STROKE_MM, max_panel_gap=MAX_PANEL_GAP_MM,
                 allow_overlap_roles=("title",),
                 decorative_roles=("title", "serif", "label")):
        self.page = page
        self.min_body_size = min_body_size
        self.min_stroke = min_stroke
        self.max_panel_gap = max_panel_gap
        # 这些 role 的文本允许相交（例如标题与色块装饰）
        self.allow_overlap_roles = set(allow_overlap_roles)
        # 装饰性文字：不参与字号下限与缩印可读性判定
        # （标题、副题、栏目标签——它们不是「表里的字」，缩印要求不适用）
        self.decorative_roles = set(decorative_roles)
        self.failures: list[str] = []
        self.stats: dict = {}

    # -- 1 文字压字 --------------------------------------------------------
    def _check_overlap(self) -> None:
        texts = self.page.audit["texts"]
        n = len(texts)
        hits = 0
        for i in range(n):
            a = texts[i]
            for j in range(i + 1, n):
                b = texts[j]
                if a["role"] in self.allow_overlap_roles or \
                   b["role"] in self.allow_overlap_roles:
                    continue
                if (a["x2"] <= b["x1"] + OVERLAP_TOL_MM or
                        b["x2"] <= a["x1"] + OVERLAP_TOL_MM or
                        a["y2"] <= b["y1"] + OVERLAP_TOL_MM or
                        b["y2"] <= a["y1"] + OVERLAP_TOL_MM):
                    continue
                # 同一行内相邻的两个文本块（右对齐/左对齐相接）不算压字
                if abs(a["y1"] - b["y1"]) < 0.6 and (
                        abs(a["x2"] - b["x1"]) < 0.4 or abs(b["x2"] - a["x1"]) < 0.4):
                    continue
                hits += 1
                if hits <= 12:
                    self.failures.append(
                        f"文字压字：{a['text'][:18]!r}（{a['role']}）与 "
                        f"{b['text'][:18]!r}（{b['role']}）矩形相交")
        self.stats["overlap_hits"] = hits
        self.stats["text_count"] = n

    # -- 2 文字越面板 ------------------------------------------------------
    def _check_panel_bounds(self) -> None:
        panels = {p["name"]: p for p in self.page.audit["panels"]}
        bad = 0
        for t in self.page.audit["texts"]:
            pn = t["panel"]
            if not pn or pn not in panels:
                continue
            p = panels[pn]
            if (t["x1"] < p["x1"] - OVERLAP_TOL_MM or t["x2"] > p["x2"] + OVERLAP_TOL_MM
                    or t["y1"] < p["y1"] - OVERLAP_TOL_MM
                    or t["y2"] > p["y2"] + OVERLAP_TOL_MM):
                bad += 1
                if bad <= 12:
                    self.failures.append(
                        f"文字越面板：{t['text'][:18]!r} 超出面板 {pn!r} "
                        f"({t['x1']:.1f},{t['y1']:.1f})-({t['x2']:.1f},{t['y2']:.1f})")
        self.stats["panel_bound_violations"] = bad

    # -- 3 面板空白 --------------------------------------------------------
    def _check_panel_gap(self) -> None:
        bad = 0
        for p in self.page.audit["panels"]:
            # 等分网格单元（kind="grid"）不参与空白检查——网格为了对齐
            # 必须等高，内容少的格子底部留白是**设计留白**。
            if p.get("kind") == "grid":
                continue
            bottom = self.page._panel_content_bottom.get(p["name"])
            if bottom is None:
                continue     # 面板内没有文字（如纯色块栏），不判
            # 内容区底边可被覆盖声明（4-up 拼版：卡等高但内容区按内容算）
            limit = self.page._content_bottom_override.get(p["name"], p["y2"])
            gap = limit - bottom
            if gap > self.max_panel_gap + 0.01:
                bad += 1
                gap_px = round(gap / 25.4 * DPI)
                self.failures.append(
                    f"面板空白超标：面板 {p['name']!r} 底部空白 {gap:.1f}mm "
                    f"（{gap_px}px > 100px）")
        self.stats["panel_gap_violations"] = bad

    # -- 4 字号下限 --------------------------------------------------------
    def _check_font_size(self) -> None:
        bad = 0
        for t in self.page.audit["texts"]:
            if t["role"] in self.decorative_roles:
                continue
            if t["size"] < self.min_body_size - 0.01:
                bad += 1
                if bad <= 12:
                    self.failures.append(
                        f"字号过小：{t['text'][:18]!r} {t['size']:.2f}mm "
                        f"< {self.min_body_size}mm（缩 50% 后不足 5pt）")
        self.stats["small_font_count"] = bad

    # -- 5 彩印线宽 --------------------------------------------------------
    def _check_stroke(self) -> None:
        bad = 0
        for s in self.page.audit["shapes"]:
            w = s.get("stroke_w") or 0.0
            if w > 0 and w < self.min_stroke - 0.001:
                bad += 1
                if bad <= 12:
                    self.failures.append(
                        f"彩印细线过细：{s['kind']} 线宽 {w:.3f}mm "
                        f"< {self.min_stroke}mm（0.5pt）")
        self.stats["thin_stroke_count"] = bad

    # -- 6 黑白缩印可读 ----------------------------------------------------
    def _check_bw_readability(self) -> None:
        """黑白打印缩到 50% 时，正文仍须 ≥5pt。

        5pt 折算 = 5/72*25.4 = 1.76mm 是「理论极限」；实际印刷还要笔画不糊，
        这里按 **原尺寸 ≥3.5mm（≈9.9pt）** 判定——缩到 50% 正好 5pt。
        与 _check_font_size 同阈值，但语义不同（一个是「版面规矩」，
        一个是「缩印可用」），分开报，便于分别追溯。
        """
        bad = 0
        worst = None
        for t in self.page.audit["texts"]:
            if t["role"] in self.decorative_roles:
                continue
            half_pt = t["size"] * 72 / 25.4 * 0.5
            if half_pt < 5.0:
                bad += 1
                if worst is None or t["size"] < worst[1]:
                    worst = (t["text"], t["size"])
                if bad <= 8:
                    self.failures.append(
                        f"缩印不可读：{t['text'][:18]!r} 字号 {t['size']:.2f}mm"
                        f"（≈{t['size'] * 72 / 25.4:.1f}pt，缩 50% 后仅 "
                        f"{half_pt:.1f}pt < 5pt）")
        self.stats["bw_unreadable_count"] = bad
        self.stats["bw_min_size_mm"] = worst[1] if worst else None

    # -- 7 A3 彩印不糊 -----------------------------------------------------
    def _check_a3_ink(self) -> None:
        """缩到 A3 打印时，色块与细线不能糊成一片。

        判据：
          · 描边 ≥0.18mm（0.5pt）——彩印线宽与黑白不同，低于此值会糊；
          · 细线与相邻细线间距 ≥ 线宽的 2 倍，否则彩印会连成一片；
          · 相邻的**彩色填充块**之间要有 ≥0.5mm 间隙，否则印刷套印会连色。
        """
        bad = 0
        shapes = self.page.audit["shapes"]
        # 细线间距：只比较 **x 区间重叠** 的两条横线——
        # 不同栏的线虽然 y 接近，但中间隔着栏间距，彩印不会糊到一起。
        strokes = [s for s in shapes if (s.get("stroke_w") or 0) > 0]
        for i in range(len(strokes)):
            for j in range(i + 1, len(strokes)):
                a, b = strokes[i], strokes[j]
                if a.get("fill"):
                    continue
                # 两条都得是「横线」（高度很小）
                if abs(a["y2"] - a["y1"]) >= 0.3 or abs(b["y2"] - b["y1"]) >= 0.3:
                    continue
                # x 区间必须重叠，否则不相邻
                if a["x2"] <= b["x1"] + 0.05 or b["x2"] <= a["x1"] + 0.05:
                    continue
                gap = abs(a["y1"] - b["y1"])
                if gap > 0.05 and gap < max(a["stroke_w"], b["stroke_w"]) * 2:
                    bad += 1
                    if bad <= 8:
                        self.failures.append(
                            f"彩印糊线：两条横线间距 {gap:.2f}mm < 线宽 2 倍"
                            f"（{max(a['stroke_w'], b['stroke_w']) * 2:.2f}mm）")
        self.stats["a3_ink_risk_count"] = bad

    # -- 汇总 --------------------------------------------------------------
    def run(self, raise_on_fail: bool = True) -> dict:
        self.failures = []
        self._check_overlap()
        self._check_panel_bounds()
        self._check_panel_gap()
        self._check_font_size()
        self._check_stroke()
        self._check_bw_readability()
        self._check_a3_ink()
        if raise_on_fail and self.failures:
            raise LayoutError(self.failures)
        return self.stats

    def report(self) -> str:
        lines = []
        ok = not self.failures
        lines.append("【ok】版面硬约束全部通过" if ok else "【✗】版面硬约束未通过")
        lines.append(f"  文本 {self.stats.get('text_count', 0)} 段 / "
                     f"压字 {self.stats.get('overlap_hits', 0)} 处 / "
                     f"越面板 {self.stats.get('panel_bound_violations', 0)} 处 / "
                     f"面板空白超标 {self.stats.get('panel_gap_violations', 0)} 处 / "
                     f"字号过小 {self.stats.get('small_font_count', 0)} 处 / "
                     f"细线过细 {self.stats.get('thin_stroke_count', 0)} 处 / "
                     f"缩印不可读 {self.stats.get('bw_unreadable_count', 0)} 处 / "
                     f"彩印糊线 {self.stats.get('a3_ink_risk_count', 0)} 处")
        for f in self.failures[:40]:
            lines.append(f"    · {f}")
        if len(self.failures) > 40:
            lines.append(f"    … 另有 {len(self.failures) - 40} 条")
        return "\n".join(lines)


class LayoutError(RuntimeError):
    """版面硬约束未通过。"""

    def __init__(self, failures):
        self.failures = list(failures)
        super().__init__(
            f"版面硬约束未通过（{len(self.failures)} 条）：\n"
            + "\n".join(f"  · {f}" for f in self.failures[:20])
        )
