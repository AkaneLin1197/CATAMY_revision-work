#!/usr/bin/env python3
"""11 章敌人、遭遇与特性速查卡生成器（附章节解析器）。

来源：Gemini 2026-12-08 方案稿，逻辑未改动。直接读 text/11_敌人与生物.md。
依赖：Pillow。用法：python _tools/gen_enemies.py
产物：_交换/out/美术素材_敌人/（速查图 + enemies_chapter11.json 词条数据）
后续：gen_encounter_ref.py / gen_encounter_spec.py 读取本套产出的 JSON。
"""
import json
import os
import random
import re
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont


SECTIONS = [
    ("二、野生动物", "2.1 捕食者 / 2.2 群居与大型 / 2.3 微型 / 2.4 集群 / 2.5 狩猎捕捞"),
    ("三、伊萨人", "3.1 步兵 / 3.2 骑兵 / 3.3 远程 / 3.4 征召与农户（弓/弩/长戟/投矛）"),
    ("四、伊萨巫师", "红·黄·绿·蓝·橙·青·紫·白 八色巫师，意志施法 + 法术掷骰伤害"),
    ("五、安可尔叛军", "射手/突击/工兵/掷弹/医疗/战士/新兵；多具「被抹去的过去」意志0"),
    ("六、西勒人", "牧民/民兵/游击队/射手/指挥/狙击/工兵；天生「向导」+「厚皮毛」"),
    ("七、铎勒人 & 八、天启", "铎勒正规/精锐/装甲队 + 天启（天武者/黑冠巫师/启示修女）"),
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


def parse_chapter11(md_text: str) -> list[dict]:
    entries: list[dict] = []
    cur_sec = ""
    cur_sub = ""
    cur_entry: dict | None = None

    for raw_line in md_text.splitlines():
        line = raw_line.strip()
        if line.startswith("## ") and not line.startswith("## 本章") and not line.startswith("## 一、"):
            if cur_entry:
                entries.append(cur_entry)
                cur_entry = None
            cur_sec = line[3:].strip()
            cur_sub = ""
            continue

        if line.startswith("### "):
            if cur_entry:
                entries.append(cur_entry)
                cur_entry = None
            cur_sub = line[4:].strip()
            continue

        m_entry = re.match(r"^####\s+(.+)$", line)
        if m_entry:
            if cur_entry:
                entries.append(cur_entry)
            title_full = m_entry.group(1).strip()
            m_tags = re.match(r"^([^\（]+?)\s*（([^）]+)）$", title_full)
            if m_tags:
                name = m_tags.group(1).strip()
                tags = [t.strip() for t in m_tags.group(2).split("·")]
            else:
                name = title_full
                tags = []
            cur_entry = {
                "section": cur_sec,
                "subsection": cur_sub,
                "name": name,
                "tags": tags,
                "lines": [],
            }
            continue

        if cur_entry is not None and line and not line.startswith(">"):
            cur_entry["lines"].append(line)

    if cur_entry:
        entries.append(cur_entry)

    result = []
    for e in entries:
        text = "\n".join(e["lines"])
        hp_match = re.search(r"生命\s*\d+|结构值\s*\d+", text)
        attr_match = re.search(r"属性\s*[^\n]+", text)
        result.append(
            {
                "section": e["section"],
                "subsection": e["subsection"],
                "name": e["name"],
                "tags": e["tags"],
                "vitals": hp_match.group(0) if hp_match else "",
                "attributes": attr_match.group(0).replace("属性 ", "") if attr_match else "",
                "detail": text,
            }
        )
    return result


def render_enemies_cheatsheet(output_path: Path, count: int, width: int = 2400, height: int = 1600) -> None:
    rng = random.Random(1945)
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
    draw.text((54, 35), f"《诺森苔原战地手册》第十一章：敌人、遭遇与特性速查（解析 {count} 词条）", fill=(246, 224, 152, 255), font=f_banner)
    draw.text((54, 73), "生命 = 16 + 体格×3 + 体型(-18/-8/0/+2/+38) + 身份(-25/-15/-10/0/+5) ｜ 野兽近战 = 10 + 搏斗×5 ｜ 遭遇基准：4±2", fill=(224, 216, 198, 255), font=f_sub)

    # 左上：生命、攻击、防御与三层类人模板
    draw.rounded_rectangle([32, 114, 1185, 760], radius=12, fill=(248, 242, 228, 245), outline=(64, 54, 44, 225), width=2)
    draw.rounded_rectangle([32, 114, 1185, 158], radius=12, fill=(54, 82, 112, 255))
    draw.rectangle([32, 136, 1185, 158], fill=(54, 82, 112, 255))
    draw.text((50, 122), "一、数值通则、三层类人模板与遭遇构造", fill=(250, 246, 238, 255), font=f_panel)

    left_lines = [
        ("体型修正：", "微型 -18 / 小型 -8 / 中型 0 / 大型 +2 / 巨型 +38（伤害加成：0 / +1 / +2 / +4 / +6）"),
        ("身份修正：", "平民 -25 / 民兵 -15 / 野兽 -10 / 正规 0 / 精锐 +5（微型、集群、2.2 群居与天启不套公式）"),
        ("天生防御：", "记作「近战 -N / 远程 -M」，独立减伤，不折算护甲等级，也不吃穿甲"),
        ("三层模板：", "族裔（伊萨/安可尔/西勒/铎勒）× 身份（平民/民兵/正规/精锐）× 职能（步兵/骑兵/弓手/工兵/医疗/指挥/狙击/术士）"),
        ("伊萨族裔：", "体格 3–7、搏斗 3–9、射击 0–3、身高 ~1.9m；不用枪，远程用弓/弩/投矛，法术伤害保留掷骰"),
        ("安可尔族裔：", "体格 3–6、六项均衡、身高 ~1.1m、母系社会（用「她们」）；叛军多具「被抹去的过去」意志 0"),
        ("西勒族裔：", "体格 2–7、圆胖海豹形原住民；天生「向导」（环境检定优势）+「厚皮毛」（物理伤害 -1）"),
        ("铎勒族裔：", "体格 4–6、搏斗偏高、操作偏低、狼形高大；铁穹「征服者」阶层，装甲队走载具结构值结算"),
        ("遭遇构造：", "基准 4±2（随队伍人数增减）；每名精锐背景玩家抬升 1 名敌人身份档（施法者至多 1）；特殊背景 +1 人"),
        ("天启规则：", "每场至多 1 个天启，不占人数、其余降一档；击退/击杀全队 +1 晋升点（建议 6 级以上再正面撞上）"),
        ("狩猎/垂钓：", "狩猎先潜行/生存接近，再攻击；开枪按区域危险度（10/30/60）引敌。垂钓无反噬，陷阱静默产出减半"),
    ]
    ly = 172
    for k, v in left_lines:
        draw.text((50, ly), k, fill=(136, 46, 36, 255), font=f_th)
        draw.text((155, ly + 1), v, fill=(28, 24, 20, 255), font=f_note)
        ly += 52

    # 左下：六大阵营/分组速览
    draw.rounded_rectangle([32, 778, 1185, height - 26], radius=12, fill=(248, 242, 228, 245), outline=(64, 54, 44, 225), width=2)
    draw.rounded_rectangle([32, 778, 1185, 822], radius=12, fill=(72, 102, 74, 255))
    draw.rectangle([32, 800, 1185, 822], fill=(72, 102, 74, 255))
    draw.text((50, 786), "二、全章分组与核心威胁一览", fill=(250, 246, 238, 255), font=f_panel)

    sy = 838
    for sec_title, sec_desc in SECTIONS:
        draw.text((50, sy), f"◆ {sec_title}", fill=(72, 102, 74, 255), font=f_th)
        draw.text((295, sy + 1), sec_desc, fill=(32, 28, 24, 255), font=f_note)
        sy += 112

    # 右侧：第九章特性汇总速查（攻击 / 被动 / 触发 / 主动 / 集群）
    draw.rounded_rectangle([1209, 114, width - 32, height - 26], radius=12, fill=(248, 242, 228, 245), outline=(64, 54, 44, 225), width=2)
    draw.rounded_rectangle([1209, 114, width - 32, 158], radius=12, fill=(136, 46, 36, 255))
    draw.rectangle([1209, 136, width - 32, 158], fill=(136, 46, 36, 255))
    draw.text((1227, 122), "三、第九章 敌人特性汇总（按机制归类）", fill=(250, 246, 238, 255), font=f_panel)

    trait_groups = [
        ("9.1 攻击类（主动出击）", [
            "顶撞：直线移动 ≥3 格攻击 +3 伤，体格(45)失败击倒",
            "践踏：1 格内所有生物受 体格+6 不可阻挡近战伤",
            "咆哮：听觉可见目标意志/体格对抗，失败震撼 1 回合",
            "毒牙：命中后体格检定失败受 5 点毒素伤害",
        ]),
        ("9.2 被动类（高频/关键机制）", [
            "多重攻击 / 多重打击：每回合 2 次攻击（持短剑再加 1 短剑）",
            "集群战术：1 格内有未失能盟友则攻击优势（原集群狩猎）",
            "格挡 / 锋行穿刺：格挡近战对抗+10；穿刺周边≥3敌攻防+20",
            "厚皮毛 / 向导 / 夜袭：西勒物理伤-1、环境优势、夜侦察+10",
            "被抹去的过去：叛军意志视作 0，不撤退不找掩体机械执行",
            "法术抗性 / 面纱 / 反启示 / 诸武皆通 / 神选 / 圣佑 / 圣战",
        ]),
        ("9.3 触发类（条件自动发生）", [
            "闪光（1/战）：3 格视距内震撼 1 回合 ｜ 追击：击杀半速再咬",
            "夹住：钳击改夹住移速 0、手部动作劣势 ｜ 粘液喷射：近战劣势",
            "受惊逃窜：受范围/火伤意志视作 1，生命<一半集群溃散逃跑",
            "骑乘冲锋：冲锋命中 +12 固伤 ｜ 嗜血：命中多掷 1d6",
            "分而治之：近战命中掷 d100 偶数再攻（同回合至奇数止）",
            "溃散：同类损 1/3 时意志(45)失败退战 ｜ 黑冠：亡时 2 格 2d6",
        ]),
        ("9.4 主动类 & 9.5 集群规则", [
            "速成掩体(1/轮建一型) ｜ 游走奔行(即时移/脱战/潜行无借机)",
            "闪现(移动动作 10 格无借机) ｜ 精神震爆/圣裁(困难 60)",
            "涤罪(5 格解法术、召唤物 3d8) ｜ 陷阱制作(1h 布置，困难 60)",
            "集群共用：可同格/穿微型通道；不能回血/临生；范围/霰弹/喷火双倍伤",
        ]),
    ]

    ty = 172
    for g_title, g_items in trait_groups:
        draw.text((1227, ty), g_title, fill=(136, 46, 36, 255), font=f_th)
        ty += 30
        for it in g_items:
            draw.text((1242, ty), f"• {it}", fill=(28, 24, 20, 255), font=f_note)
            ty += 28
        ty += 12

    canvas.convert("RGB").save(output_path, quality=95)
    print(f"敌人与特性速查图生成完成：{output_path.resolve()}")


def main() -> None:
    out_dir = Path(__file__).resolve().parents[1] / "_交换" / "out" / "美术素材_敌人"
    out_dir.mkdir(parents=True, exist_ok=True)
    md_path = Path(__file__).resolve().parents[1] / "text" / "11_敌人与生物.md"
    if not md_path.exists():
        print("提示：请把第十一章文本保存为 chapter11_enemies.md 后再运行解析；当前先生成速查总览图。")
        render_enemies_cheatsheet(out_dir / "enemies_overview_cheatsheet.jpg", count=61)
        return

    text = md_path.read_text(encoding="utf-8")
    parsed = parse_chapter11(text)
    (out_dir / "enemies_chapter11.json").write_text(json.dumps(parsed, ensure_ascii=False, indent=2), encoding="utf-8")
    render_enemies_cheatsheet(out_dir / "enemies_overview_cheatsheet.jpg", count=len(parsed))
    print(f"已解析 {len(parsed)} 个敌人/生物词条至 enemies_chapter11.json")


if __name__ == "__main__":
    main()
