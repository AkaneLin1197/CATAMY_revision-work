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

    def _rec_text(self, x1, y1, x2, y2, size, text, role, anchor):
        rec = {"x1": x1, "y1": y1, "x2": x2, "y2": y2, "size": size,
               "text": text, "role": role, "anchor": anchor,
               "panel": self._panel_stack[-1] if self._panel_stack else None}
        self.audit["texts"].append(rec)
        if role == "tag":
            self.audit["tags"].append(rec)

    # -- 溢出保护 ----------------------------------------------------------
    def _check_bounds(self, x1, y1, x2, y2, what="元素"):
        if x1 < -0.01 or y1 < -0.01 or x2 > PRINT_W_MM + 0.01 or y2 > PRINT_H_MM + 0.01:
            raise RuntimeError(
                f"溢出保护：{what} 超出画布 "
                f"({x1:.1f},{y1:.1f})-({x2:.1f},{y2:.1f})"
            )

    # -- 面板 --------------------------------------------------------------
    def open_panel(self, name: str, x1, y1, x2, y2):
        self._panel_stack.append(name)
        self.audit["panels"].append({
            "name": name, "x1": x1, "y1": y1, "x2": x2, "y2": y2,
        })
        self.svg.append(
            f'<g data-panel="{_esc(name)}" data-x1="{_u(x1)}" data-y1="{_u(y1)}" '
            f'data-x2="{_u(x2)}" data-y2="{_u(y2)}">'
        )

    def close_panel(self):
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
            + "/>"
        )
        self._rec_shape(x1, y1, x2, y2, "rect", w if stroke else 0.0, fill, role)

    def line(self, x1, y1, x2, y2, *, color=INK, w=0.25, role="shape"):
        self._check_bounds(min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2), "line")
        self.d.line([(round(x1 * PX_PER_MM), round(y1 * PX_PER_MM)),
                     (round(x2 * PX_PER_MM), round(y2 * PX_PER_MM))],
                    fill=color, width=max(1, round(w * PX_PER_MM)))
        self.svg.append(
            f'<line x1="{_u(x1)}" y1="{_u(y1)}" x2="{_u(x2)}" y2="{_u(y2)}" '
            f'stroke="{_rgb(color)}" stroke-width="{_u(w)}"/>'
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
            + "/>"
        )
        self._rec_shape(cx - rx, cy - ry, cx + rx, cy + ry, "ellipse",
                        w if stroke else 0.0, fill, role)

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
        self.svg.append(
            f'<text x="{_u(x)}" y="{_u(y)}" font-family="{fam}" '
            f'font-size="{_u(size_mm)}" font-weight="{"bold" if bold else "normal"}" '
            f'fill="{_rgb(color)}" text-anchor="{sa}" '
            f'dominant-baseline="central">{_esc(value)}</text>'
        )

    # -- 输出 --------------------------------------------------------------
    def save(self, png_path: Path, svg_path: Path, audit_path: Path | None = None):
        png_path.parent.mkdir(parents=True, exist_ok=True)
        self.img.save(png_path, dpi=(DPI, DPI))
        svg_path.write_text("\n".join(self.svg) + "\n", encoding="utf-8")
        if audit_path:
            import json
            audit_path.write_text(
                json.dumps(self.audit, ensure_ascii=False, indent=1), encoding="utf-8")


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
             role="body", indent=0.0):
        self.items.append(("para", dict(text=text, size=size, color=color,
                                        gap=gap, bold=bold, role=role, indent=indent)))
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
                lines = self.page.wrap(data["text"], self.w - data["indent"], data["size"],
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
                lines = page.wrap(data["text"], w - 2 * self.pad - data["indent"],
                                  data["size"], data["bold"], data["role"])
                for ln in lines:
                    page.text(x0 + self.pad + data["indent"], y + data["size"] * 0.7,
                              ln, data["size"], bold=data["bold"], color=data["color"],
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
        """把块按 meta['group'] 聚成不可拆的段。"""
        segs: list[list[tuple[Block, float]]] = []
        for b, bh in zip(blocks, hs):
            g = b.meta.get("group")
            if g is not None and segs and segs[-1][0][0].meta.get("group") == g:
                segs[-1].append((b, bh))
            else:
                segs.append([(b, bh)])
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

    # -- 装箱 --------------------------------------------------------------
    def _pack(self, factories, size):
        blocks = [f(size) for f in factories]
        hs = [b.measure(self.col_w, size) for b in blocks]
        segs = self._segments(blocks, hs)
        cuts = self._partition(segs)
        if cuts is None:
            return [], 1e9
        cols: list[list[Block]] = []
        for a, b in cuts:
            col: list[Block] = []
            for seg in segs[a:b]:
                col.extend(x for x, _ in seg)
            cols.append(col)
        fill = max(sum(h for _, h in seg) for seg in segs[:1]) if segs else 0.0
        heights = []
        for a, b in cuts:
            heights.append(sum(sum(h for _, h in s) for s in segs[a:b]))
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
    """页面抬头（仿宋大标题 + 细色条 + 副题）。返回下方 y。"""
    y = T
    page.text(L, y + 4.4, title, 7.2, color=INK, role="title")
    page.rect(L, y + 9.6, L + 46, y + 11.0, fill=accent)
    page.line(L + 48, y + 10.3, R, y + 10.3, color=RULE, w=0.3)
    if subtitle:
        page.text(L, y + 14.6, subtitle, 3.4, color=SUB)
    if tag:
        page.text(R, y + 4.4, tag, 3.4, color=accent, anchor="end", bold=True)
    return y + (17.5 if subtitle else 13.0)


def page_footer(page: Page, left: str, right: str = "") -> None:
    page.line(L, BOT - 5.4, R, BOT - 5.4, color=RULE, w=0.25)
    page.text(L, BOT - 2.4, left, 2.9, color=SUB)
    if right:
        page.text(R, BOT - 2.4, right, 2.9, color=SUB, anchor="end")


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
