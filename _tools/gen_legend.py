# -*- coding: utf-8 -*-
"""
地图图例页生成器（《夺宝猫奇兵》修订项目 · 书末附录）

依据：
  - _交换/印刷规格.md                        成品 A4 竖版 210×297 mm，出血 3 mm，300 dpi，安全边距 ≥10 mm
  - _交换/out/20261207_glm_地图与图例规格.md  图例结构与美术分工
  - 修订版/text/02_核心规则与子属性.md         数值口径
        地形表 02:381–398｜掩体速查 02:404–407｜环境 02:415–432｜影响半径 02:67｜高度层 02:65
  - _交换/out/空白战术地图_15x15_底图_行号对位偶数列.png  配套底图（平顶六角，列 A–O / 行 1–15，
        行号印在偶数列行首位置，「A1 = A 列第 1 格」无歧义；旧稿 ..._底图_GLM.png 按作者决定保留未动）

原则：
  1. 一切区分靠图案 + 字母，不靠颜色——本书核心用法是「为每位玩家复印」（01:25–26）。
  2. 数值一律抄 02 章；脚本不造数值，只排版。
  3. 双后端：同一套绘制调用同时产出 PNG（300 dpi 位图）与 SVG（1 用户单位 = 1 mm）。

输出：
  _交换/out/地图图例_正式稿_300dpi.png
  _交换/out/地图图例_正式稿.svg

路径按脚本位置解析：_tools/ 的上一级是仓库根，产物进 修订版/_交换/out/（与 gen_hex_map.py 同写法）。
"""
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

# ── 尺寸系统（唯一依据：_交换/印刷规格.md）────────────────────────────────
TRIM_W_MM, TRIM_H_MM = 210.0, 297.0
BLEED_MM = 3.0
PRINT_W_MM = TRIM_W_MM + BLEED_MM * 2      # 216 mm（含出血）
PRINT_H_MM = TRIM_H_MM + BLEED_MM * 2      # 303 mm
DPI = 300
PX_PER_MM = DPI / 25.4
CANVAS_W = round(PRINT_W_MM * PX_PER_MM)   # 2551
CANVAS_H = round(PRINT_H_MM * PX_PER_MM)   # 3579

SAFE = 10.0
L = BLEED_MM + SAFE                       # 13
R = BLEED_MM + TRIM_W_MM - SAFE            # 203
T = BLEED_MM + SAFE                       # 13
BOT = BLEED_MM + TRIM_H_MM - SAFE          # 290（安全边距下界）

# ── 颜色（纯黑白，为复印而设）────────────────────────────────────────────
PAPER = (255, 255, 255)
INK = (25, 25, 25)
GRID = (95, 95, 95)
LIGHT = (185, 185, 185)
SOFT = (228, 228, 228)

# ── 字体 ─────────────────────────────────────────────────────────────────
TITLE_FONT = "C:/Windows/Fonts/STFANGSO.TTF"   # 仿宋，标题
REGULAR = "C:/Windows/Fonts/msyh.ttc"          # 微软雅黑，正文
BOLD = "C:/Windows/Fonts/msyhbd.ttc"

# ── 文字转曲（--outline）所需的字体工具 ───────────────────────────────────
# 转曲＝把文字换成矢量路径，印厂不再需要装字体（作者三问之一，备用开关）。
# 依赖 fontTools（DSH 运行时未预装，用 `pip install fonttools` 补）。
# 缺库或缺字时**不静默降级**：直接报错，避免交出半转曲的稿子。
_FT_CACHE: dict = {}


def _ft_font(path: str):
    """取 fontTools 字体对象（带缓存）。.ttc 取第 0 号子字体。"""
    if path in _FT_CACHE:
        return _FT_CACHE[path]
    try:
        from fontTools.ttLib import TTFont, TTCollection
    except ImportError as exc:  # pragma: no cover
        raise SystemExit(
            "文字转曲需要 fontTools，请先运行："
            "python -m pip install fonttools"
        ) from exc
    if path.lower().endswith(".ttc"):
        font = TTCollection(path).fonts[0]
    else:
        font = TTFont(path, fontNumber=0)
    _FT_CACHE[path] = font
    return font


def _outline_d(value: str, size_mm: float, x: float, y: float,
               anchor: str, role: str, bold: bool) -> str:
    """把一行文字转成 SVG 路径数据（d 属性），坐标单位 mm。

    与 <text dominant-baseline="central"> 对齐：
      · 水平按 text-anchor（start/middle/end）定位；
      · 垂直按 em 框中心对齐 y（与 central 基线一致）。
    缺字直接报错，不做静默替换。
    """
    from fontTools.misc.transform import Transform
    from fontTools.pens.svgPathPen import SVGPathPen
    from fontTools.pens.transformPen import TransformPen

    path = TITLE_FONT if role == "title" else (BOLD if bold else REGULAR)
    font = _ft_font(path)
    upm = font["head"].unitsPerEm
    scale = size_mm / upm
    cmap = font.getBestCmap()
    gs = font.getGlyphSet()
    hmtx = font["hmtx"]
    ascent = font["hhea"].ascent
    descent = font["hhea"].descent          # 负值

    names = []
    missing = []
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

# 行首禁则：这些字符不得出现在折行后的行首（lead 12-08 决断）
NO_LINE_START = set("」』），。、；：？！》〉】…％%" ")]},.;:?!")

_FONTS: dict = {}


def _font(size_px: int, bold: bool, role: str = "body"):
    key = (size_px, bold, role)
    if key not in _FONTS:
        path = TITLE_FONT if role == "title" else (BOLD if bold else REGULAR)
        _FONTS[key] = ImageFont.truetype(path, size_px)
    return _FONTS[key]


def _esc(v: str) -> str:
    return v.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _u(v: float) -> str:
    return f"{v:.3f}".rstrip("0").rstrip(".")


class Canvas:
    """PNG + SVG 双后端。坐标系 = 画布 mm，原点在左上，y 向下。"""

    def __init__(self, outline: bool = False):
        self.img = Image.new("RGB", (CANVAS_W, CANVAS_H), PAPER)
        self.d = ImageDraw.Draw(self.img)
        self.svg: list[str] = []
        self._clip_n = 0
        self._defs: list[str] = []
        self.outline = outline
        self.svg.append(
            f'<svg xmlns="http://www.w3.org/2000/svg" '
            f'xmlns:xlink="http://www.w3.org/1999/xlink" '
            f'width="{_u(PRINT_W_MM)}mm" height="{_u(PRINT_H_MM)}mm" '
            f'viewBox="0 0 {_u(PRINT_W_MM)} {_u(PRINT_H_MM)}">'
        )
        self.svg.append(
            f'<rect x="0" y="0" width="{_u(PRINT_W_MM)}" '
            f'height="{_u(PRINT_H_MM)}" fill="rgb{PAPER}"/>'
        )
        # 45° 斜纹填充图案（毫米单位，间距 1.1 mm）
        self._defs.append(
            '<pattern id="diag" patternUnits="userSpaceOnUse" '
            'width="1.1" height="1.1" patternTransform="rotate(-45)">'
            f'<rect x="0" y="0" width="0.42" height="1.1" fill="rgb{INK}"/>'
            '</pattern>'
        )

    # -- 换算 --------------------------------------------------------------
    def px(self, x: float, y: float):
        return (round(x * PX_PER_MM), round(y * PX_PER_MM))

    # -- 基本图元 ----------------------------------------------------------
    def rect(self, x1, y1, x2, y2, *, fill=None, stroke=None, w=0.25):
        p1, p2 = self.px(x1, y1), self.px(x2, y2)
        self.d.rectangle((p1[0], p1[1], p2[0], p2[1]), fill=fill,
                         outline=stroke, width=max(1, round(w * PX_PER_MM)))
        fa = f"rgb{fill}" if fill else "none"
        sa = f"rgb{stroke}" if stroke else "none"
        self.svg.append(
            f'<rect x="{_u(x1)}" y="{_u(y1)}" width="{_u(x2 - x1)}" '
            f'height="{_u(y2 - y1)}" fill="{fa}" stroke="{sa}" '
            f'stroke-width="{_u(w)}"/>'
        )

    def line(self, x1, y1, x2, y2, *, color=INK, w=0.25):
        p1, p2 = self.px(x1, y1), self.px(x2, y2)
        self.d.line((p1[0], p1[1], p2[0], p2[1]), fill=color,
                    width=max(1, round(w * PX_PER_MM)))
        self.svg.append(
            f'<line x1="{_u(x1)}" y1="{_u(y1)}" x2="{_u(x2)}" '
            f'y2="{_u(y2)}" stroke="rgb{color}" stroke-width="{_u(w)}"/>'
        )

    def polyline(self, pts, *, color=INK, w=0.25):
        p = [self.px(x, y) for x, y in pts]
        self.d.line(p, fill=color, width=max(1, round(w * PX_PER_MM)),
                    joint="curve")
        sp = " ".join(f"{_u(x)},{_u(y)}" for x, y in pts)
        self.svg.append(
            f'<polyline points="{sp}" fill="none" stroke="rgb{color}" '
            f'stroke-width="{_u(w)}" stroke-linejoin="round" '
            f'stroke-linecap="round"/>'
        )

    def polygon(self, pts, *, fill=None, stroke=None, w=0.25):
        p = [self.px(x, y) for x, y in pts]
        self.d.polygon(p, fill=fill, outline=stroke,
                       width=max(1, round(w * PX_PER_MM)))
        fa = f"rgb{fill}" if fill else "none"
        sa = f"rgb{stroke}" if stroke else "none"
        sp = " ".join(f"{_u(x)},{_u(y)}" for x, y in pts)
        self.svg.append(
            f'<polygon points="{sp}" fill="{fa}" stroke="{sa}" '
            f'stroke-width="{_u(w)}"/>'
        )

    def circle(self, cx, cy, r, *, fill=None, stroke=INK, w=0.3):
        p = self.px(cx - r, cy - r)
        pr = self.px(cx + r, cy + r)
        self.d.ellipse((p[0], p[1], pr[0], pr[1]), fill=fill, outline=stroke,
                       width=max(1, round(w * PX_PER_MM)))
        fa = f"rgb{fill}" if fill else "none"
        self.svg.append(
            f'<circle cx="{_u(cx)}" cy="{_u(cy)}" r="{_u(r)}" fill="{fa}" '
            f'stroke="rgb{stroke}" stroke-width="{_u(w)}"/>'
        )

    def half_disc(self, cx, cy, r, *, side="left", fill=INK):
        """半填充圆：左半或右半。"""
        p = self.px(cx - r, cy - r)
        pr = self.px(cx + r, cy + r)
        box = (p[0], p[1], pr[0], pr[1])
        if side == "left":
            self.d.pieslice(box, 90, 270, fill=fill)
            sweep = 0
        else:
            self.d.pieslice(box, 270, 90, fill=fill)
            sweep = 1
        self.svg.append(
            f'<path d="M {_u(cx)} {_u(cy - r)} '
            f'A {_u(r)} {_u(r)} 0 0 {sweep} {_u(cx)} {_u(cy + r)} Z" '
            f'fill="rgb{fill}"/>'
        )

    # -- 斜纹填充（裁剪到任意形状）-----------------------------------------
    def hatch(self, bbox_px, svg_shape, mask_fn, *, step=13, lw=4):
        """bbox_px = (x0,y0,x1,y1)；svg_shape = 裁剪用的 SVG 元素串；
        mask_fn(md) 在局部坐标 (0,0,w,h) 内画白色剪裁形状。
        step / lw 单位为 px（300 dpi 下 1 px ≈ 0.085 mm）。"""
        x0, y0, x1, y1 = bbox_px
        w, h = max(1, x1 - x0), max(1, y1 - y0)
        mask = Image.new("L", (w, h), 0)
        md = ImageDraw.Draw(mask)
        mask_fn(md)
        layer = Image.new("RGB", (w, h), (255, 255, 255))
        ld = ImageDraw.Draw(layer)
        for k in range(-h, w + h, step):
            ld.line([(k, 0), (k + h, h)], fill=INK, width=lw)
        self.img.paste(layer, (x0, y0), mask)
        self._clip_n += 1
        cid = f"clip{self._clip_n}"
        self.svg.append(f'<clipPath id="{cid}">{svg_shape}</clipPath>')
        self.svg.append(
            f'<g clip-path="url(#{cid})">'
            f'<rect x="{_u(x0 / PX_PER_MM)}" y="{_u(y0 / PX_PER_MM)}" '
            f'width="{_u(w / PX_PER_MM)}" height="{_u(h / PX_PER_MM)}" '
            f'fill="url(#diag)"/></g>'
        )

    # -- 文本 --------------------------------------------------------------
    def fit(self, value: str, width_mm: float, size_mm: float) -> str:
        limit = width_mm * PX_PER_MM
        fo = _font(max(6, round(size_mm * PX_PER_MM)), False)
        if self.d.textlength(value, font=fo) <= limit:
            return value
        out = value
        while out and self.d.textlength(out + "…", font=fo) > limit:
            out = out[:-1]
        return out + "…"

    def wrap(self, value: str, width_mm: float, size_mm: float) -> list[str]:
        """按宽度折行（中文逐字断行）。

        行首禁则：闭引号与句读不得落在行首（lead 12-08 决断）。
        禁则集：」』），。、；：？！》〉】… 及 ASCII 闭合标点。
        """
        limit = width_mm * PX_PER_MM
        fo = _font(max(6, round(size_mm * PX_PER_MM)), False)
        lines: list[str] = []
        cur = ""
        for ch in value:
            if cur and self.d.textlength(cur + ch, font=fo) > limit:
                if ch in NO_LINE_START:
                    # 该字不能起行：把它留在本行（宁可本行略超宽）
                    cur += ch
                    lines.append(cur)
                    cur = ""
                    continue
                lines.append(cur)
                cur = ch
            else:
                cur += ch
        if cur:
            lines.append(cur)
        return lines

    def text(self, x, y, value, size_mm=3.0, *, bold=False, color=INK,
             anchor="start", role="body"):
        px_size = max(6, round(size_mm * PX_PER_MM))
        px_x, px_y = self.px(x, y)
        pil_anchor = {"start": "lm", "middle": "mm", "end": "rm"}.get(anchor, "lm")
        fo = _font(px_size, bold, role)
        self.d.text((px_x, px_y), value, font=fo, fill=color, anchor=pil_anchor)
        if self.outline:
            # 转曲模式：只出路径，不出 <text>（印厂无需装字体）
            d = _outline_d(value, size_mm, x, y, anchor, role, bold)
            if d:
                self.svg.append(
                    f'<path d="{d}" fill="rgb{color}" fill-rule="nonzero"/>'
                )
            return
        fam = {"title": "FangSong", "serif": "SimSun"}.get(role, "Microsoft YaHei")
        sa = {"start": "start", "middle": "middle", "end": "end"}.get(anchor, "start")
        self.svg.append(
            f'<text x="{_u(x)}" y="{_u(y)}" font-family="{fam}" '
            f'font-size="{_u(size_mm)}" '
            f'font-weight="{"bold" if bold else "normal"}" '
            f'fill="rgb{color}" text-anchor="{sa}" '
            f'dominant-baseline="central">{_esc(value)}</text>'
        )


# ═════════════════════════════════════════════════════════════════════════
#  图形零件
# ═════════════════════════════════════════════════════════════════════════

def hex_pts(cx, cy, s):
    """平顶六角（角在 0°/60°/…，顶边为平边），与配套底图同向。"""
    return [(cx + s * math.cos(math.radians(a)),
             cy + s * math.sin(math.radians(a))) for a in range(0, 360, 60)]


def wave(x0, x1, y, amp, n=16):
    return [(x0 + (x1 - x0) * (i / n),
             y + amp * math.sin((i / n) * 2 * math.pi)) for i in range(n + 1)]


def draw_terrain_symbol(c: Canvas, kind: str, cx: float, cy: float, s: float):
    """在地形符号列画一枚六角格内的图案。inner = 内切半径系数。"""
    inner = s * 0.66

    if kind == "open":                      # K 开阔地：空
        pass
    elif kind == "grass":                   # C 草丛：草叶
        for dx in (-2.0, 0.0, 2.0):
            c.polyline([(cx + dx - 0.55, cy + inner * 0.74),
                        (cx + dx, cy - inner * 0.10),
                        (cx + dx - 0.95, cy - inner * 0.88)],
                       color=INK, w=0.32)
    elif kind == "swamp":                   # S 沼泽：泥块
        c.polygon(hex_pts(cx, cy, inner), fill=SOFT)
        for dx, dy, r in ((-1.6, -0.5, 0.62), (0.6, -1.3, 0.50),
                          (1.7, 0.4, 0.66), (-0.5, 1.4, 0.55),
                          (1.0, 1.7, 0.44)):
            c.circle(cx + dx, cy + dy, r, fill=INK, stroke=None)
    elif kind == "rubble":                  # R 瓦砾：碎石块
        for dx, dy, r in ((-1.6, -1.0, 0.78), (1.5, -0.5, 0.64),
                          (-0.5, 1.3, 0.70)):
            c.polygon([(cx + dx - r, cy + dy + r * 0.5),
                       (cx + dx - r * 0.4, cy + dy - r * 0.9),
                       (cx + dx + r * 0.9, cy + dy - r * 0.2),
                       (cx + dx + r * 0.5, cy + dy + r * 0.8)],
                      fill=INK, stroke=None)
    elif kind == "snow":                    # D 深雪：密点阵
        c.polygon(hex_pts(cx, cy, inner), fill=SOFT)
        for dx, dy in ((-1.9, -1.3), (-1.0, -1.7), (-0.2, -1.2),
                       (1.0, -1.6), (1.9, -1.0), (-2.0, -0.2),
                       (-1.1, 0.1), (-0.2, -0.3), (0.8, 0.0),
                       (1.9, 0.5), (-1.9, 0.9), (-1.0, 1.4),
                       (-0.1, 0.9), (0.9, 1.3), (1.8, 1.4),
                       (-0.6, 2.0), (0.6, 2.1)):
            c.circle(cx + dx, cy + dy, 0.22, fill=INK, stroke=None)
    elif kind == "wire":                    # W 铁丝网：一排叉
        for dx in (-2.0, 0.0, 2.0):
            c.polyline([(cx + dx - 0.66, cy - inner * 0.74),
                        (cx + dx + 0.66, cy + inner * 0.74)], color=INK, w=0.3)
            c.polyline([(cx + dx + 0.66, cy - inner * 0.74),
                        (cx + dx - 0.66, cy + inner * 0.74)], color=INK, w=0.3)
    elif kind == "fire":                    # F 燃烧地带：火苗
        for dx, dy, h in ((-1.5, 0.7, 1.6), (0.5, 1.1, 1.3), (1.9, 0.1, 1.1)):
            c.polygon([(cx + dx, cy + dy - h),
                       (cx + dx - 0.74, cy + dy + 0.62),
                       (cx + dx + 0.74, cy + dy + 0.62)],
                      fill=INK, stroke=None)
    elif kind == "gas":                     # T 伊钠毒雾：同心圆
        c.circle(cx, cy, inner * 0.88, fill=None, stroke=INK, w=0.3)
        c.circle(cx, cy, inner * 0.44, fill=None, stroke=INK, w=0.3)
    elif kind == "smoke":                   # M 烟雾：45° 斜纹
        pts = hex_pts(cx, cy, inner)
        ppx = [c.px(x, y) for x, y in pts]
        xs = [p[0] for p in ppx]
        ys = [p[1] for p in ppx]
        bbox = (min(xs), min(ys), max(xs), max(ys))
        sp = " ".join(f"{_u(x)},{_u(y)}" for x, y in pts)
        c.hatch(bbox, f'<polygon points="{sp}"/>',
                lambda md: md.polygon([(p[0] - bbox[0], p[1] - bbox[1])
                                       for p in ppx], fill=255),
                step=26, lw=9)
    elif kind == "wall":                    # H 矮墙/沙袋：实心胶囊
        c.rect(cx - inner * 1.08, cy - 0.72, cx + inner * 1.08, cy + 0.72,
               fill=INK, stroke=None)
    elif kind == "door":                    # E 窗框/门廊：门形
        c.polyline([(cx - 1.6, cy + inner * 0.88), (cx - 1.6, cy - inner * 0.38),
                    (cx + 1.6, cy - inner * 0.38), (cx + 1.6, cy + inner * 0.88)],
                   color=INK, w=0.38)
    elif kind == "trench":                  # G 战壕：双横线
        for dy in (-1.0, 1.0):
            c.line(cx - inner * 1.02, cy + dy, cx + inner * 1.02, cy + dy,
                   color=INK, w=0.42)
    elif kind == "building":                # B 建筑物内部：直角网格
        for dx in (-1.5, 0.0, 1.5):
            c.line(cx + dx, cy - inner * 0.88, cx + dx, cy + inner * 0.88,
                   color=INK, w=0.24)
        for dy in (-1.3, 0.0, 1.3):
            c.line(cx - inner * 0.95, cy + dy, cx + inner * 0.95, cy + dy,
                   color=INK, w=0.24)
    elif kind == "shallow":                 # P 浅水：稀疏波纹
        c.polyline(wave(cx - inner * 0.95, cx + inner * 0.95, cy - 0.95, 0.36),
                   color=INK, w=0.32)
        c.polyline(wave(cx - inner * 0.95, cx + inner * 0.95, cy + 1.15, 0.36),
                   color=INK, w=0.32)
    elif kind == "deep":                    # Q 深水：密集波纹
        for dy in (-1.6, 0.0, 1.6):
            c.polyline(wave(cx - inner * 0.95, cx + inner * 0.95, cy + dy, 0.30),
                       color=INK, w=0.32)


def draw_unit_symbol(c: Canvas, shape: str, state: str, cx: float, cy: float,
                     r: float = 3.0):
    """单位标记：圆环 / 菱形 × 四态（实心、半填充、空心、空心+×）。"""
    if shape == "circle":
        c.circle(cx, cy, r, fill=None, stroke=INK, w=0.62)
        if state == "full":
            c.circle(cx, cy, r - 0.28, fill=INK, stroke=None)
        elif state == "half":
            c.half_disc(cx, cy, r - 0.28, side="left", fill=INK)
        elif state == "cross":
            k = r * 0.46
            c.polyline([(cx - k, cy - k), (cx + k, cy + k)], color=INK, w=0.45)
            c.polyline([(cx + k, cy - k), (cx - k, cy + k)], color=INK, w=0.45)
    else:
        d = r * 1.3
        c.polygon([(cx, cy - d), (cx + d, cy), (cx, cy + d), (cx - d, cy)],
                  fill=None, stroke=INK, w=0.62)
        if state == "full":
            c.polygon([(cx, cy - d * 0.72), (cx + d * 0.72, cy),
                       (cx, cy + d * 0.72), (cx - d * 0.72, cy)],
                      fill=INK, stroke=None)
        elif state == "half":
            c.polygon([(cx, cy - d * 0.72), (cx, cy), (cx, cy + d * 0.72),
                       (cx - d * 0.72, cy)], fill=INK, stroke=None)
        elif state == "cross":
            k = r * 0.44
            c.polyline([(cx - k, cy - k), (cx + k, cy + k)], color=INK, w=0.45)
            c.polyline([(cx + k, cy - k), (cx - k, cy + k)], color=INK, w=0.45)


def draw_cover_symbol(c: Canvas, kind: str, cx: float, cy: float,
                       w=9.0, h=2.5):
    """掩体胶囊：一型空心 / 二型斜纹 / 三型实心。"""
    x1, x2 = cx - w / 2, cx + w / 2
    if kind == "outline":
        c.rect(x1, cy - h / 2, x2, cy + h / 2, fill=None, stroke=INK, w=0.42)
    elif kind == "diag":
        p1 = c.px(x1, cy - h / 2)
        p2 = c.px(x2, cy + h / 2)
        bbox = (min(p1[0], p2[0]), min(p1[1], p2[1]),
                max(p1[0], p2[0]), max(p1[1], p2[1]))
        rad = h / 2
        c.hatch(bbox,
                f'<rect x="{_u(x1)}" y="{_u(cy - h / 2)}" width="{_u(w)}" '
                f'height="{_u(h)}" rx="{_u(rad)}"/>',
                lambda md: md.rounded_rectangle(
                    (0, 0, bbox[2] - bbox[0], bbox[3] - bbox[1]),
                    radius=round(rad * PX_PER_MM), fill=255),
                step=22, lw=7)
        c.rect(x1, cy - h / 2, x2, cy + h / 2, fill=None, stroke=INK, w=0.42)
    elif kind == "solid":
        c.rect(x1, cy - h / 2, x2, cy + h / 2, fill=INK, stroke=None)


def draw_radius_template(c: Canvas, cx: float, cy: float, radius: int, s: float):
    """影响半径模板。排布与配套底图一致（odd-q 偏移平顶六角）。"""
    def oddq_to_cube(col, row):
        x = col
        z = row - (col - (col & 1)) // 2
        return x, -x - z, z

    c0 = oddq_to_cube(0, 0)
    for col in range(-radius, radius + 1):
        for row in range(-radius, radius + 1):
            cc = oddq_to_cube(col, row)
            dist = (abs(cc[0] - c0[0]) + abs(cc[1] - c0[1])
                    + abs(cc[2] - c0[2])) // 2
            if dist > radius:
                continue
            hx = cx + 1.5 * s * col
            hy = cy + math.sqrt(3.0) * s * (row + 0.5 * (col & 1))
            pts = hex_pts(hx, hy, s * 0.93)
            if col == 0 and row == 0:
                c.polygon(pts, fill=INK, stroke=INK, w=0.2)
            else:
                c.polygon(pts, fill=None, stroke=INK, w=0.26)


# ═════════════════════════════════════════════════════════════════════════
#  内容（数值抄 02 章；字母码与图案为本页美术决定）
# ═════════════════════════════════════════════════════════════════════════

TERRAIN = [
    ("K", "开阔地", "1", "无",
     "对位于此处的目标进行远程攻击时，目标值 −10", "open"),
    ("—", "普通地面", "1", "无",
     "无特殊效果。空白格即普通地面，不占符号", None),
    ("C", "草丛 / 灌木", "2", "一型",
     "提供一型掩体；潜行具有优势", "grass"),
    ("S", "沼泽 / 浅滩", "2", "一型",
     "提供一型掩体；离开时可能留下痕迹，追踪具有优势", "swamp"),
    ("R", "瓦砾 / 废墟", "1", "一型",
     "提供一型掩体；移动发出噪音，潜行具有劣势", "rubble"),
    ("D", "深雪 / 流沙", "3", "一型",
     "提供一型掩体；移动极其困难", "snow"),
    ("W", "铁丝网", "2", "无",
     "穿越需体格检定，失败受伤（失去 1 点生命）并停止移动", "wire"),
    ("F", "燃烧地带", "2", "无",
     "在范围内结束回合获得燃烧状态（每回合失去 4 点生命）", "fire"),
    ("T", "伊钠毒雾", "2", "无",
     "无防护者结束回合受伊钠毒素影响（每回合 2 点，累计 6 点降上限）", "gas"),
    ("M", "烟雾类地形", "1", "无",
     "其内潜行具有优势；视线遮蔽按重度计（目标值 +20）", "smoke"),
    ("H", "矮墙 / 沙袋", "翻越 2", "一型或二型",
     "按高度与坚固度视为一型或二型掩体", "wall"),
    ("E", "窗框 / 门廊", "1", "一型",
     "提供一型掩体", "door"),
    ("G", "战壕 / 堑壕", "1", "二型",
     "提供二型掩体；壕外对壕内远程攻击具有劣势", "trench"),
    ("B", "建筑物内部", "1", "二型",
     "提供二型掩体，可能阻挡射线；对建筑外目标远程攻击具有优势", "building"),
    ("P", "浅水（及膝）", "2", "一型",
     "提供一型掩体", "shallow"),
    ("Q", "深水（及腰以上）", "3", "一型",
     "提供一型掩体；远程伤害减半；非水生单位近战具有劣势", "deep"),
]

COVERS = [
    ("开阔地", "无掩体", "−10", "平地、无遮蔽的街面", "none"),
    ("一型掩体", "", "+15", "弹坑、洼地、窗框、低土堆、草丛", "outline"),
    ("二型掩体", "", "+30", "沙袋墙、矮墙、战壕、载具侧面、建筑内部", "diag"),
    ("三型掩体", "", "+50", "坚固工事射击孔、坦克内部", "solid"),
]

ENV = [
    ("无", "—", "无风的阴天、多云"),
    ("轻度", "+10", "晴朗直射／小雨／薄雾／小雪／黄昏／大风"),
    ("重度", "+20", "大雨／浓雾／暴雪／深夜／强风／暴风"),
]

SHIELD = [
    ("烟幕（手持烟幕罐、发烟弹）", "重度 +20"),
    ("火焰与燃烧地带；扬尘、碎屑、建筑倒塌后的粉尘", "轻度 +10"),
]

# 战场遮蔽在窄列里折行，括号需跟随上一行，故拆成可断点两段
SHIELD_SPLIT = [
    ("烟幕（手持烟幕罐、", "发烟弹）", "重度 +20"),
    ("火焰与燃烧地带；", "扬尘、碎屑、建筑倒塌后的粉尘", "轻度 +10"),
]

# 单位标记四态（形状 × 状态）
UNIT_STATES = [
    ("full", "玩家单位", "实心"),
    ("half", "友军单位", "左半填充"),
    ("empty", "中立单位", "空心"),
    ("cross", "敌对单位", "空心 + ×"),
]


# ═════════════════════════════════════════════════════════════════════════
#  排版
# ═════════════════════════════════════════════════════════════════════════

def build(outline: bool = False, suffix: str = ""):
    c = Canvas(outline=outline)

    # ── 标题 ──────────────────────────────────────────────────────────
    c.text((L + R) / 2, T + 3.6, "战术地图图例", 6.4, color=INK,
           anchor="middle", role="title")
    c.text((L + R) / 2, T + 11.2,
           "《夺宝猫奇兵》· 15×15 平顶六角格 · 一格两米",
           3.0, color=GRID, anchor="middle")

    # ── 结算提示条 ────────────────────────────────────────────────────
    # 环境叠加规则只在「环境效果」栏写一次；此处只留地形叠加与无视掩体两条。
    ny1, ny2 = T + 14.5, T + 28.5
    c.rect(L, ny1, R, ny2, fill=SOFT, stroke=None)
    c.rect(L, ny1, L + 0.7, ny2, fill=INK, stroke=None)
    for j, ln in enumerate(c.wrap(
            "地形重叠时，移动消耗取最高、战术效果取最不利；同类效果不叠加。"
            "「无视掩体」只取消掩体的目标值加值，不改变三型掩体的骰子限制。",
            184.0, 2.9)):
        c.text(L + 2.8, ny1 + 3.4 + j * 4.6, ln, 2.9, color=INK)

    # ── 地形表 ────────────────────────────────────────────────────────
    ty1 = ny2 + 2.2
    head_h = 6.2
    row_h = 6.9
    cols = [L, L + 15.0, L + 24.0, L + 58.0, L + 73.0, L + 91.0, R]
    ty2 = ty1 + head_h + row_h * len(TERRAIN)

    c.rect(cols[0], ty1, cols[6], ty2, fill=None, stroke=INK, w=0.35)
    c.rect(cols[0], ty1, cols[6], ty1 + head_h, fill=SOFT, stroke=None)
    c.line(cols[0], ty1 + head_h, cols[6], ty1 + head_h, color=INK, w=0.3)

    heads = ["符号", "码", "名称", "移动消耗", "掩体", "战术效果"]
    for i, htxt in enumerate(heads):
        c.text(cols[i] + 2.0, ty1 + head_h / 2, htxt, 3.0, bold=True, color=INK)

    for r_i, (code, name, cost, cover, effect, sym) in enumerate(TERRAIN):
        ry1 = ty1 + head_h + row_h * r_i
        ry2 = ry1 + row_h
        if r_i:
            c.line(cols[0], ry1, cols[6], ry1, color=LIGHT, w=0.18)
        mid = (ry1 + ry2) / 2
        if sym:
            ccx = (cols[0] + cols[1]) / 2
            c.polygon(hex_pts(ccx, mid, 3.5), fill=None, stroke=GRID, w=0.28)
            draw_terrain_symbol(c, sym, ccx, mid, 3.5)
        c.text(cols[1] + 1.4, mid, code, 3.5, bold=True, color=INK)
        c.text(cols[2] + 1.4, mid, name, 3.1, color=INK)
        c.text(cols[3] + 1.4, mid, cost, 3.0, color=INK)
        c.text(cols[4] + 1.4, mid, cover, 3.0, color=INK)
        c.text(cols[5] + 1.4, mid, effect, 2.9, color=INK)

    for cx in cols[1:6]:
        c.line(cx, ty1, cx, ty2, color=LIGHT, w=0.18)

    # ── 第二带：影响半径 ｜ 环境 + 战场遮蔽 ｜ 掩体 ───────────────────
    # 先算各列内容实际占高，取最大值作带高（避免目视迭代）
    b_y = ty2 + 4.5
    # 横向预算（实测文本宽度，mm）：
    #   影响半径说明 92.5 → 折 2 行（每行 ≤46）→ 列宽 52
    #   环境说明 48.3 → 折 2 行（每行 ≤26）→ 19.0 + 26.0 = 45 → 列宽 45
    #   掩体示例 45.0 → 折 2 行（每行 ≤50）→ 符号 8 + 名称 9 → 加值 24.1 → 列宽 51
    # 列宽合计 52+45+51 = 148 + 2×4 间隙 = 156 ≤ 190 ✓
    col_l = (L, L + 52.0)
    col_m = (L + 56.0, L + 102.0)
    col_r = (L + 106.0, R)

    def block_title(x1, x2, y, label, sub=""):
        c.text(x1, y, label, 3.4, bold=True, color=INK)
        c.line(x1, y + 2.6, x2, y + 2.6, color=INK, w=0.3)
        if sub:
            c.text(x2, y, sub, 2.6, color=GRID, anchor="end")

    # — 影响半径 —
    # 列宽 52mm：两个模板上下排，各占 52mm 宽
    block_title(col_l[0], col_l[1], b_y, "影响半径")
    c.text(col_l[0] + 13.0, b_y + 8.0, "半径 1 = 7 格", 2.9, color=INK,
           anchor="middle")
    draw_radius_template(c, col_l[0] + 13.0, b_y + 21.0, 1, 3.6)
    c.text(col_l[0] + 38.0, b_y + 8.0, "半径 2 = 19 格", 2.9, color=INK,
           anchor="middle")
    draw_radius_template(c, col_l[0] + 38.0, b_y + 21.0, 2, 2.3)
    for j, ln in enumerate(c.wrap(
            "范围按影响半径计算：半径 1 是中心格加周围一圈，共 7 格；半径 2 是 19 格。"
            "地格有六个相邻方向：左、右、左上、右上、左下、右下，垂直方向另计。",
            50.0, 2.6)):
        c.text(col_l[0], b_y + 33.0 + j * 3.8, ln, 2.6, color=GRID)
    h_l = 33.0 + 4 * 3.8 + 3.0

    # — 环境 + 战场遮蔽 —
    # 列宽 46mm：档位 9.5 + 值 9.5 + 说明 26.0
    block_title(col_m[0], col_m[1], b_y, "环境效果")
    c.text(col_m[0], b_y + 7.5, "同一时刻只取最不利的一档，不叠加。", 2.6, color=GRID)
    ey = b_y + 12.5
    for i, (tier, val, ex) in enumerate(ENV):
        ry = ey + i * 10.0
        c.text(col_m[0], ry, tier, 2.9, bold=True, color=INK)
        c.text(col_m[0] + 9.5, ry, val, 2.9, bold=True, color=INK)
        for j, ln in enumerate(c.wrap(ex, 26.0, 2.5)):
            c.text(col_m[0] + 19.0, ry + j * 3.3, ln, 2.5, color=INK)
    ry = ey + len(ENV) * 10.0 + 0.5
    c.line(col_m[0], ry - 3.6, col_m[1], ry - 3.6, color=LIGHT, w=0.18)
    c.text(col_m[0], ry, "战场遮蔽", 2.9, bold=True, color=INK)
    # 「与掩体加值叠加」全文只此一处（lead 12-08 决断：去重）
    c.text(col_m[1], ry, "与掩体加值叠加", 2.4, color=GRID, anchor="end")
    for i, (l1, l2, val) in enumerate(SHIELD_SPLIT):
        c.text(col_m[0] + 1.0, ry + 5.6 + i * 10.4, l1, 2.5, color=INK)
        c.text(col_m[0] + 35.0, ry + 5.6 + i * 10.4, val, 2.5, color=INK)
        c.text(col_m[0] + 1.0, ry + 5.6 + i * 10.4 + 3.4, l2, 2.5, color=INK)
    h_m = (ry + 5.6 + len(SHIELD) * 10.4 + 2.0) - b_y

    # — 掩体 —
    # 列宽 53mm：符号 8.0 + 名称 9 + 间距；加值「远程攻击目标值 +15」24.1mm
    # 示例文字（弹坑、洼地…）与地形表重复，此处不重复列，只列加值与骰子限制。
    block_title(col_r[0], col_r[1], b_y, "掩体")
    for i, (name, _x, val, ex, kind) in enumerate(COVERS):
        ry = b_y + 10.0 + i * 12.6
        if kind == "none":
            c.text(col_r[0] + 1.0, ry, "无符号", 2.5, color=GRID)
        else:
            draw_cover_symbol(c, kind, col_r[0] + 5.5, ry, w=8.0, h=2.3)
        c.text(col_r[0] + 12.0, ry - 2.0, name, 3.0, bold=True, color=INK)
        c.text(col_r[0] + 12.0, ry + 2.2, f"远程攻击目标值 {val}", 2.6, color=INK)
        for j, ln in enumerate(c.wrap(ex, 50.0, 2.4)):
            c.text(col_r[0] + 1.0, ry + 6.2 + j * 3.1, ln, 2.4, color=GRID)
    note_y = b_y + 10.0 + len(COVERS) * 12.6 + 1.5
    for j, ln in enumerate(c.wrap(
            "三型掩体：只有骰子本身掷出 96–100 才能命中。", 50.0, 2.6)):
        c.text(col_r[0], note_y + j * 3.6, ln, 2.6, color=INK)
    h_r = (note_y + 3.6) - b_y

    band_h = max(h_l, h_m, h_r, 30.0)

    # ── 第三带：单位标记（左右两组并排，各组 4 项横向）｜ 高度层 ──────
    # 横向预算：每项 = 符号 5.4 + 文字 11.2 + 间距 8 ≈ 24.6mm；4 项 = 98.4mm。
    # 两组并排需 196.8mm > 190mm，故两组改为上下叠放，高度各 11mm。
    u_y = b_y + band_h + 4.0
    block_title(L, L + 112.0, u_y, "单位标记", "颜色只作辅助，一切区分靠图案与填充")
    c.text(L, u_y + 8.0, "圆环 = 人员单位", 2.7, bold=True, color=GRID)
    for i, (state, label, desc) in enumerate(UNIT_STATES):
        uy = u_y + 15.5
        ux = L + 8.0 + i * 26.0
        draw_unit_symbol(c, "circle", state, ux, uy, r=2.7)
        c.text(ux + 5.4, uy - 1.6, label, 2.8, color=INK)
        c.text(ux + 5.4, uy + 2.0, desc, 2.3, color=GRID)
    c.text(L, u_y + 24.0, "菱形 = 载具单位", 2.7, bold=True, color=GRID)
    for i, (state, label, desc) in enumerate(UNIT_STATES):
        uy = u_y + 31.5
        ux = L + 8.0 + i * 26.0
        draw_unit_symbol(c, "diamond", state, ux, uy, r=2.7)
        c.text(ux + 5.4, uy - 1.6, label.replace("单位", "载具"), 2.8, color=INK)
        c.text(ux + 5.4, uy + 2.0, desc, 2.3, color=GRID)

    # 高度层
    block_title(L + 116.0, R, u_y, "高度层")
    c.text(L + 116.0, u_y + 8.0, "▲ 高一层", 2.9, bold=True, color=INK)
    c.text(L + 131.0, u_y + 8.0, "屋顶、二楼、胸墙", 2.7, color=INK)
    c.text(L + 116.0, u_y + 13.5, "▼ 低一层", 2.9, bold=True, color=INK)
    c.text(L + 131.0, u_y + 13.5, "战壕、弹坑、地下室", 2.7, color=INK)
    c.text(L + 116.0, u_y + 19.0,
           "写在单位标记旁，垂直方向另计。", 2.5, color=GRID)

    # ── 第四带：使用提示 ──────────────────────────────────────────────
    # 高度层说明只在「高度层」栏写一次；此处只留占格与坐标对位两条。
    f_y = u_y + 38.0
    c.rect(L, f_y, R, BOT, fill=SOFT, stroke=None)
    c.rect(L, f_y, L + 0.7, BOT, fill=INK, stroke=None)
    for j, ln in enumerate(c.wrap(
            "占多格的单位按尺寸换算：一辆军车往往占有 4 格以上。"
            "坐标看地图图框边缘的列标与行标，格内留给地形符号与手写标记。"
            "行号印在偶数列一侧；A1 指 A 列第 1 格。",
            184.0, 2.7)):
        c.text(L + 2.8, f_y + 3.6 + j * 4.0, ln, 2.7, color=INK)

    # ── 裁切标记（出血区内，距成品边 1 mm）────────────────────────────
    tx0, tx1 = BLEED_MM, BLEED_MM + TRIM_W_MM
    ty0, ty1c = BLEED_MM, BLEED_MM + TRIM_H_MM
    mk, gp = 2.0, 1.0
    for (mx, my, dx, dy) in ((tx0, ty0, -1, -1), (tx1, ty0, 1, -1),
                             (tx0, ty1c, -1, 1), (tx1, ty1c, 1, 1)):
        c.line(mx + dx * gp, my, mx + dx * (gp + mk), my, color=INK, w=0.25)
        c.line(mx, my + dy * gp, mx, my + dy * (gp + mk), color=INK, w=0.25)

    # ── 版面预算自检（目视之前先算）────────────────────────────────
    used = BOT - f_y
    print(f"[layout] 地形表 {ty1:.1f}–{ty2:.1f} | 第二带 {b_y:.1f}–{b_y + band_h:.1f}"
          f"（列高 {h_l:.1f}/{h_m:.1f}/{h_r:.1f}） | 单位带 {u_y:.1f}–{u_y + 44:.1f}"
          f" | 提示条 {f_y:.1f}–{BOT:.1f}（{used:.1f}mm）")
    assert ty2 < b_y, "地形表压到第二带"
    assert b_y + band_h <= u_y, "第二带压到单位带"
    assert u_y + 38.0 <= f_y, "单位带压到提示条"
    assert f_y + 11.0 <= BOT, "提示条超出安全边距"
    # 横向：单位标记每项 = 符号 5.4 + 文字 11.2 + 间距 → 4 项须 ≤ 112mm
    unit_item_w = 5.4 + 11.2 + 9.4
    assert unit_item_w * 4 <= 112.0, "单位标记一组放不下"
    # 横向：掩体列文字宽度
    assert 12.0 + 24.1 <= (col_r[1] - col_r[0]), "掩体列文字溢出"
    # 横向：环境列「轻度 +10 + 说明」须 ≤ 45mm
    assert 19.0 + 26.0 <= (col_m[1] - col_m[0]), "环境列文字溢出"
    # 横向：影响半径说明须 ≤ 52mm
    assert 50.0 <= (col_l[1] - col_l[0]), "影响半径说明溢出"
    # 横向：三列合计 ≤ 内容宽
    assert ((col_l[1] - col_l[0]) + (col_m[1] - col_m[0])
            + (col_r[1] - col_r[0])) <= (R - L), "三列超出内容宽"
    # 三列不重叠
    assert col_l[1] <= col_m[0] and col_m[1] <= col_r[0], "列区间重叠"

    # ── 输出 ──────────────────────────────────────────────────────────
    # 输出路径按脚本位置解析：_tools/ 的上一级是仓库根，产物进 修订版/_交换/out/
    out_dir = Path(__file__).resolve().parents[1] / "_交换" / "out"
    out_dir.mkdir(parents=True, exist_ok=True)
    png = out_dir / f"地图图例_正式稿{suffix}_300dpi.png"
    svg = out_dir / f"地图图例_正式稿{suffix}.svg"
    c.img.save(png, "PNG", dpi=(DPI, DPI))
    body = "\n".join(c.svg)
    if c._defs:
        head, rest = body.split(">", 1)
        body = head + ">\n<defs>\n" + "\n".join(c._defs) + "\n</defs>" + rest
    svg.write_text(body + "\n</svg>\n", encoding="utf-8")
    print("saved:", png.name, c.img.size)
    print("saved:", svg.name)


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser(
        description="地图图例页生成器（双后端：PNG + SVG）",
        epilog="开关：--outline 出文字转曲版（印厂不需装字体）；"
               "--suffix 后缀（转曲版用 _转曲）；--all 同时出两版",
    )
    ap.add_argument("--outline", action="store_true",
                    help="文字转曲：SVG 内文字换成矢量路径")
    ap.add_argument("--suffix", default="",
                    help="产物文件名后缀，如 _转曲")
    ap.add_argument("--all", action="store_true",
                    help="同时出普通版与转曲版")
    args = ap.parse_args()

    if args.all:
        build(outline=False, suffix="")
        build(outline=True, suffix="_转曲")
    else:
        build(outline=args.outline, suffix=args.suffix)
