#!/usr/bin/env python3
"""11 章敌人按阵营/档位筛选，导出 GM 遭遇参考表（md + 图）。

来源：Gemini 2026-12-08 方案稿。**本机修过一处**：原稿按 "攻击：" 开头判断，
但正文写作 **攻击：** 包裹，导致摘要列全空；现先剥 Markdown 粗体再匹配。
依赖：Pillow；输入依赖 gen_enemies.py 产出的 enemies_chapter11.json。
用法：
    python _tools/gen_encounter_ref.py --faction 伊萨 --tier 正规 --party-size 4 --elite-bg 1
产物：_交换/out/美术素材_遭遇参考/（encounter_ref_<阵营>_<档位>.md/.jpg）
"""
import argparse
import json
import os
import random
import re
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont


TIER_ORDER = ["平民", "民兵", "正规", "精锐", "天启"]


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


def infer_tier(entry: dict) -> str:
    """从三层标签或文本推断难度/身份档位：平民 / 民兵 / 正规 / 精锐 / 天启 / 野兽。"""
    tags = entry.get("tags") or []
    for t in tags:
        if t in TIER_ORDER:
            return t
    sec = entry.get("section", "")
    sub = entry.get("subsection", "")
    if "天启" in sec:
        return "天启"
    if "野生动物" in sec:
        if "集群" in sub:
            return "集群"
        if "微型" in sub:
            return "微型"
        if "群居与大型" in sub:
            return "大型野兽"
        return "野兽"
    return "未标档"


def extract_summary(entry: dict) -> str:
    """提炼单条敌人的关键攻击与特性摘要。"""
    detail = entry.get("detail", "")
    attacks = []
    traits = []
    for line in detail.splitlines():
        s = line.strip().strip("*").strip()  # 正文用 **攻击：** 包裹，先剥 Markdown 粗体
        if s.startswith("攻击："):
            attacks.append(s.replace("攻击：", "").strip())
        elif s.startswith("特性："):
            traits.append(s.replace("特性：", "").strip())
    atk_str = " / ".join(attacks[:2]) if attacks else "无/法术见详情"
    trt_str = traits[-1] if traits else "—"
    return f"攻：{atk_str}  |  特：{trt_str}"


def filter_entries(entries: list[dict], faction: str | None, tier: str | None) -> list[dict]:
    matched = []
    for e in entries:
        sec = e.get("section", "")
        sub = e.get("subsection", "")
        tags = e.get("tags") or []
        e_tier = infer_tier(e)

        if faction and faction != "全部":
            f_match = (faction in sec) or (faction in sub) or any(faction in t for t in tags)
            if not f_match:
                continue

        if tier and tier != "全部":
            t_match = (tier == e_tier) or (tier in tags)
            if not t_match:
                continue

        enriched = dict(e)
        enriched["inferred_tier"] = e_tier
        enriched["summary"] = extract_summary(e)
        matched.append(enriched)
    return matched


def calc_encounter_guide(party_size: int, elite_count: int, special_count: int, tier: str | None) -> list[str]:
    low = max(1, (party_size - 2) + (party_size - 4))
    high = max(low + 2, (party_size + 2) + (party_size - 4))
    total_with_special = high + special_count
    max_up = (total_with_special + 1) // 2
    actual_up = min(elite_count, max_up)
    caster_cap = 1 if actual_up > 0 else 0
    pure_elite = max(0, actual_up - caster_cap)

    lines = [
        f"• 基准人数（{party_size} 人小队）：同级敌人 {low}–{high} 名；含 {special_count} 名特殊背景角色后上限建议 {total_with_special} 名。",
        f"• 精锐抬档（{elite_count} 名精锐背景）：最多抬升 {actual_up} 名敌人身份档（不超过敌军一半向上取整）——建议含 {caster_cap} 名施法者、{pure_elite} 名精锐。",
        "• 天启与叛军提示：每场至多 1 个天启（不占人数、其余降一档，击退/击杀全队 +1 晋升点）；安可尔叛军多具「被抹去的过去」（意志 0、不主动找掩体）。",
    ]
    if tier == "天启":
        lines.append("• 当前筛选「天启」：建议队伍 6 级以上再正面接战，并留意伊萨巫师法术的掷骰伤害与反制手段。")
    return lines


def write_markdown_ref(md_out: Path, label: str, items: list[dict], guide_lines: list[str]) -> None:
    lines = [f"# GM 遭遇参考表：{label}", "", "## 遭遇规模与调整建议", ""]
    for g in guide_lines:
        lines.append(g)
    lines.extend(["", f"## 候选词条（共 {len(items)} 项）", "", "| 名称 | 分组 / 标签 | 档位 | 生命/结构 | 属性 | 攻防与特性摘要 |", "|---|---|---|---|---|---|"])
    for it in items:
        grp = " / ".join([p for p in [it.get("section", ""), "·".join(it.get("tags") or [])] if p])
        vitals = it.get("vitals") or "—"
        attrs = it.get("attributes") or "—"
        summary = it.get("summary", "").replace("|", "｜")
        lines.append(f"| {it.get('name', '')} | {grp} | {it.get('inferred_tier', '')} | {vitals} | {attrs} | {summary} |")
    md_out.write_text("\n".join(lines) + "\n", encoding="utf-8")


def render_encounter_image(
    img_out: Path,
    label: str,
    items: list[dict],
    guide_lines: list[str],
    width: int = 2400,
    height: int = 1600,
) -> None:
    rng = random.Random(1950)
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
    f_panel = load_font(21)
    f_th = load_font(17)
    f_td = load_font(16)
    f_note = load_font(15)

    draw.rectangle([32, 26, width - 32, 98], fill=(42, 38, 34, 255), outline=(185, 145, 52, 255), width=3)
    draw.text((54, 35), f"《诺森苔原战地手册》GM 遭遇参考表 — {label}", fill=(246, 224, 152, 255), font=f_banner)
    draw.text((54, 73), f"匹配词条：{len(items)} 项 ｜ 依据第十一章 1.1–1.7 与第八/九章规则自动生成", fill=(224, 216, 198, 255), font=f_sub)

    # 上方：遭遇规模建议面板
    draw.rounded_rectangle([32, 114, width - 32, 286], radius=12, fill=(248, 242, 228, 245), outline=(64, 54, 44, 225), width=2)
    draw.rounded_rectangle([32, 114, width - 32, 154], radius=12, fill=(72, 102, 74, 255))
    draw.rectangle([32, 134, width - 32, 154], fill=(72, 102, 74, 255))
    draw.text((50, 121), "一、遭遇规模与身份抬档参考", fill=(250, 246, 238, 255), font=f_panel)

    gy = 164
    for g in guide_lines[:4]:
        draw.text((52, gy), g, fill=(28, 24, 20, 255), font=f_note)
        gy += 28

    # 下方：筛选出的敌人列表面板
    draw.rounded_rectangle([32, 302, width - 32, height - 26], radius=12, fill=(248, 242, 228, 245), outline=(64, 54, 44, 225), width=2)
    draw.rounded_rectangle([32, 302, width - 32, 344], radius=12, fill=(54, 82, 112, 255))
    draw.rectangle([32, 324, width - 32, 344], fill=(54, 82, 112, 255))
    draw.text((50, 310), f"二、候选敌人与生物明细（显示前 {min(len(items), 24)} 条，完整清单见同名 .md）", fill=(250, 246, 238, 255), font=f_panel)

    cols = [50, 340, 560, 710, 1160]
    headers = ["敌人 / 生物名称", "档位 / 标签", "生命/结构", "属性", "攻防与特性摘要"]
    ty = 356
    for cx, htxt in zip(cols, headers):
        draw.text((cx, ty), htxt, fill=(54, 82, 112, 255), font=f_th)
    ty += 28
    draw.line([(48, ty), (width - 48, ty)], fill=(120, 106, 88, 180), width=2)
    ty += 6

    shown = items[:24]
    row_h = max(36, (height - 26 - ty - 12) // max(1, len(shown)))
    for idx, it in enumerate(shown):
        if idx % 2 == 1:
            draw.rectangle([46, ty - 2, width - 46, ty + row_h - 4], fill=(238, 230, 212, 200))
        tag_str = f"{it.get('inferred_tier', '')}" + (f" · {'/'.join(it['tags'][:2])}" if it.get("tags") else "")
        vitals = it.get("vitals") or "—"
        attrs = (it.get("attributes") or "—")[:46]
        summary = it.get("summary", "")[:92]

        draw.text((cols[0], ty + 4), it.get("name", ""), fill=(28, 24, 20, 255), font=f_td)
        draw.text((cols[1], ty + 4), tag_str[:22], fill=(136, 46, 36, 255), font=f_note)
        draw.text((cols[2], ty + 4), vitals, fill=(54, 82, 112, 255), font=f_note)
        draw.text((cols[3], ty + 4), attrs, fill=(48, 42, 36, 255), font=f_note)
        draw.text((cols[4], ty + 4), summary, fill=(32, 28, 24, 255), font=f_note)
        ty += row_h

    canvas.convert("RGB").save(img_out, quality=95)
    print(f"GM 遭遇参考图已生成：{img_out.resolve()}")


def main() -> None:
    parser = argparse.ArgumentParser(description="按阵营或难度档筛选 enemies_chapter11.json 并导出 GM 遭遇参考表")
    parser.add_argument("--input", default=None, help="输入 JSON（默认读美术素材_敌人/enemies_chapter11.json）")
    parser.add_argument("--faction", default="全部", help="阵营或分组关键词，如：伊萨、安可尔叛军、西勒、铎勒、天启、野生动物、巫师、全部")
    parser.add_argument("--tier", default="全部", help="难度/身份档位，如：平民、民兵、正规、精锐、天启、野兽、集群、全部")
    parser.add_argument("--party-size", type=int, default=4, help="玩家小队人数（默认 4）")
    parser.add_argument("--elite-bg", type=int, default=0, help="精锐背景玩家数量（默认 0）")
    parser.add_argument("--special-bg", type=int, default=0, help="特殊背景玩家数量（默认 0）")
    args = parser.parse_args()

    base = Path(__file__).resolve().parents[1] / "_交换" / "out"
    out_dir = base / "美术素材_遭遇参考"
    out_dir.mkdir(parents=True, exist_ok=True)
    in_path = Path(args.input) if args.input else base / "美术素材_敌人" / "enemies_chapter11.json"
    if not in_path.exists():
        print(f"未找到 {in_path}，请先运行 _tools/gen_enemies.py。")
        return

    entries = json.loads(in_path.read_text(encoding="utf-8"))
    matched = filter_entries(entries, args.faction, args.tier)

    safe_label = re.sub(r"[^\w\u4e00-\u9fff-]+", "_", f"{args.faction}_{args.tier}").strip("_") or "all"
    display_label = f"阵营：{args.faction} ｜ 档位：{args.tier}"

    guide = calc_encounter_guide(args.party_size, args.elite_bg, args.special_bg, args.tier)
    md_out = out_dir / f"encounter_ref_{safe_label}.md"
    img_out = out_dir / f"encounter_ref_{safe_label}.jpg"

    write_markdown_ref(md_out, display_label, matched, guide)
    render_encounter_image(img_out, display_label, matched, guide)
    print(f"已导出 {len(matched)} 条候选词条至 {md_out.resolve()}")


if __name__ == "__main__":
    main()
