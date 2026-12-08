#!/usr/bin/env python3
"""07 章 144 技能六系速查卡生成器。

来源：Gemini 2026-12-08 方案稿。**本机修过一处硬编码**：原稿把体格系 1/6 档与操作系
全部档位写死成错误字符串（显示 "1/3/6/4/2"、"3/5/6/4/2"），现改为按解析结果统计。
依赖：Pillow。直接读 text/07_技能清单.md，无需另存 md。
用法：python _tools/gen_skills.py
产物：_交换/out/美术素材_技能速查/（skills_overview_cheatsheet.jpg + skills_144.json）
"""
import json
import os
import random
import re
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont


SERIES_LIST = ["搏斗", "射击", "体格", "意志", "特战", "操作"]

SERIES_META = {
    "搏斗": {
        "accent": (136, 46, 36, 255),
        "attr": "搏斗等级",
        "focus": "近战拼刀、冲锋突进、双持/长柄连击与反制",
        "key_skills": "鲁莽突击、眩目武技、双重切割、穿阵、千刃、寸步不让",
    },
    "射击": {
        "accent": (54, 82, 112, 255),
        "attr": "射击等级",
        "focus": "枪械精准、高地/静止瞄准、弹幕压制与多段射击",
        "key_skills": "修正射击、固定靶、火力压制、抵近射击、一枪一命、特技枪手",
    },
    "体格": {
        "accent": (72, 102, 74, 255),
        "attr": "体格等级",
        "focus": "承伤减免、临时生命、重甲冲锋、灵尾协攻与免死/创伤豁免",
        "key_skills": "灵尾协攻、麻木不仁、圣兽之躯、以身为墙、九命、攻城锤",
    },
    "意志": {
        "accent": (112, 42, 118, 255),
        "attr": "意志等级",
        "focus": "抗恐慌/精神类状态、劝降/督战、三大真理祈祷与巫术反制",
        "key_skills": "精神注入、死战不退、劝降、绝望祈祷、破魔、显圣/不死者",
    },
    "特战": {
        "accent": (46, 112, 106, 255),
        "attr": "特战等级",
        "focus": "潜行渗透、诡雷/地雷/炸药、侦察与破坏敌方通讯/增援",
        "key_skills": "111微声弹、阴影迹行、拆弹专家、切断线路、渗透作战、斩首",
    },
    "操作": {
        "accent": (154, 98, 24, 255),
        "attr": "操作等级",
        "focus": "载具驾驶/修车、战场急救/野战外科、武器切换与机动连携",
        "key_skills": "应急维修、战地治疗、马背枪手、钢铁掌控者、铁骑驭手、死神的对手",
    },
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


def parse_skills_markdown(md_text: str) -> list[dict]:
    """从第七章 Markdown 文本中提取技能与前置，兼容总表与正文。"""
    table_prereq: dict[tuple[str, int, str], str] = {}
    for line in md_text.splitlines():
        if line.startswith("|") and not line.startswith("| 系列") and not line.startswith("|---"):
            parts = [p.strip() for p in line.strip("|").split("|")]
            if len(parts) >= 4 and parts[0] in SERIES_LIST:
                try:
                    tier = int(parts[1])
                except ValueError:
                    continue
                table_prereq[(parts[0], tier, parts[2])] = parts[3]

    skills: list[dict] = []
    cur_series = ""
    cur_tier = 0
    cur_skill: dict | None = None

    for raw_line in md_text.splitlines():
        line = raw_line.strip()
        if line.startswith("## ") and line.endswith("系（24）"):
            s_name = line[3:].replace("系（24）", "").strip()
            if s_name in SERIES_LIST:
                if cur_skill:
                    skills.append(cur_skill)
                    cur_skill = None
                cur_series = s_name
                cur_tier = 0
            continue

        m_tier = re.match(r"^###\s+(1|3|6|9|12)\s*级（\d+）$", line)
        if m_tier and cur_series:
            if cur_skill:
                skills.append(cur_skill)
                cur_skill = None
            cur_tier = int(m_tier.group(1))
            continue

        if line.startswith("#### 知识：") or line.startswith("<!--"):
            if cur_skill:
                skills.append(cur_skill)
                cur_skill = None
            continue

        m_skill = re.match(r"^【([^】]+)】(.*)$", line)
        if m_skill and cur_series and cur_tier:
            if cur_skill:
                skills.append(cur_skill)
            name = m_skill.group(1).strip()
            tail = m_skill.group(2).strip()
            inline_tags = re.findall(r"（([^）]+)）", tail)
            prereq = table_prereq.get((cur_series, cur_tier, name), "—")
            cur_skill = {
                "series": cur_series,
                "tier": cur_tier,
                "name": name,
                "prereq": prereq,
                "inline_tags": inline_tags,
                "body_lines": [],
            }
            continue

        if cur_skill is not None and line:
            cur_skill["body_lines"].append(line)

    if cur_skill:
        skills.append(cur_skill)

    cleaned = []
    for item in skills:
        body = "\n".join(item["body_lines"])
        cleaned.append(
            {
                "series": item["series"],
                "tier": item["tier"],
                "name": item["name"],
                "prereq": item["prereq"],
                "inline_tags": item["inline_tags"],
                "effect": body,
            }
        )
    return cleaned


def render_skills_cheatsheet(output_path: Path, total_count: int, stats: dict | None = None, width: int = 2400, height: int = 1600) -> None:
    rng = random.Random(1938)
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

    # 顶部横幅
    draw.rectangle([32, 26, width - 32, 98], fill=(42, 38, 34, 255), outline=(185, 145, 52, 255), width=3)
    draw.text((54, 35), f"《诺森苔原战地手册》第七章：六系技能进阶与速查（共 {total_count} 技）", fill=(246, 224, 152, 255), font=f_banner)
    draw.text((54, 73), "五档解锁：1 / 3 / 6 / 9 / 12 ｜ 晋升二选一：2 点属性点 或 1 技能槽 ｜ 属性加值 = 等级 × 5 ｜ 13 级起不再开新档", fill=(224, 216, 198, 255), font=f_sub)

    # 上方通栏：档位结构与晋升规则
    draw.rounded_rectangle([32, 114, width - 32, 336], radius=12, fill=(248, 242, 228, 245), outline=(64, 54, 44, 225), width=2)
    draw.text((52, 128), "【档位数量与解锁规则】", fill=(136, 46, 36, 255), font=f_panel)
    draw.text((52, 162), "• 标准每系 24 技（1 档 7 个 / 3 档 6 个 / 6 档 5 个 / 9 档 4 个 / 12 档 2 个）；操作系 3 档 5 个、6 档 6 个；体格系因“灵尾协攻”移至 6 档（1 档 6 个、6 档 6 个）。", fill=(30, 26, 22, 255), font=f_td)
    draw.text((52, 192), "• 解锁条件：按该系首要属性等级解锁（如搏斗看搏斗、射击看射击、体格看体格）；属性等级达到对应档位即可从已解锁档位中用技能槽选学。", fill=(30, 26, 22, 255), font=f_td)
    draw.text((52, 222), "• 晋升选择：每次晋升二选一——【2 点属性点】或【1 个技能槽】；标有“需求 X”者须先满足前置属性或前置技能。13 级起仅选属性点或校官特权。", fill=(54, 82, 112, 255), font=f_td)
    draw.text((52, 256), "• 重要提醒：技能本身不是第四类独立检定，加值作用于对应子属性/攻击检定；“无视掩体”仅去掩体目标值加值，不破三型掩体 96–100 裸骰限制。", fill=(88, 72, 54, 255), font=f_note)
    draw.text((52, 286), "• 附带【知识】设定块：宪兵队（蓝帽子）、信仰的实践（三大真理/戴尔莫斯）、军队文官（人事/后勤/财务/军事法务）。", fill=(88, 72, 54, 255), font=f_note)

    # 下方 2 列 × 3 行：六系卡片
    col_w = (width - 80) // 2
    row_h = 402
    start_y = 352

    for idx, s_name in enumerate(SERIES_LIST):
        c = idx % 2
        r = idx // 2
        x0 = 32 + c * (col_w + 16)
        y0 = start_y + r * row_h
        x1 = x0 + col_w
        y1 = y0 + row_h - 12

        meta = SERIES_META[s_name]
        accent = meta["accent"]

        draw.rounded_rectangle([x0, y0, x1, y1], radius=12, fill=(248, 242, 228, 245), outline=(64, 54, 44, 225), width=2)
        draw.rounded_rectangle([x0, y0, x1, y0 + 42], radius=12, fill=accent)
        draw.rectangle([x0, y0 + 22, x1, y0 + 42], fill=accent)
        draw.text((x0 + 18, y0 + 8), f"{s_name}系（24 技能 · 解锁看 {meta['attr']}）", fill=(250, 246, 238, 255), font=f_th)

        draw.text((x0 + 18, y0 + 54), f"核心方向：{meta['focus']}", fill=(32, 28, 24, 255), font=f_td)
        draw.text((x0 + 18, y0 + 84), f"代表技能：{meta['key_skills']}", fill=accent, font=f_note)

        # 5 档阶梯条
        tiers = [1, 3, 6, 9, 12]
        tw = (col_w - 56) // 5
        ty0 = y0 + 118
        ty1 = ty0 + 72
        for ti, t_val in enumerate(tiers):
            tx0 = x0 + 18 + ti * (tw + 5)
            tx1 = tx0 + tw
            draw.rounded_rectangle([tx0, ty0, tx1, ty1], radius=6, fill=(236, 228, 210, 255), outline=accent, width=2)
            draw.text((tx0 + 10, ty0 + 8), f"第 {t_val} 档", fill=accent, font=f_td)
            default_cnt = {1: 7, 3: 6, 6: 5, 9: 4, 12: 2}[t_val]
            cnt_val = stats.get((s_name, t_val), default_cnt) if stats else default_cnt
            cnt_txt = f"{cnt_val} 技"
            draw.text((tx0 + 10, ty0 + 36), cnt_txt, fill=(48, 42, 36, 255), font=f_note)

        # 关键机制与高阶亮点
        highlights = {
            "搏斗": [
                "• 1 级：鲁莽突击（刺刀冲锋+20，闪避-50）、奇兵（回合外闲置武器快攻）、利爪猛扑",
                "• 3/6 级：隔阂之心（手枪视作霰弹枪+多重+1）、眩目武技、双重切割、侵略性格挡",
                "• 9/12 级：分而治之（偶数连击）、穿阵（骑乘冲锋穿阵推人）、千刃、寸步不让",
            ],
            "射击": [
                "• 1 级：金冠的启示、备用弹药、突击火力、修正射击（失手下发+20并削掩体加值）",
                "• 3/6 级：固定靶（连静2回合第3起+40无视掩体）、火力压制、抵近射击、跃空射击",
                "• 9/12 级：多重射击姿态、三重射击、无尽炼狱、一枪一命（破三型限制）、特技枪手",
            ],
            "体格": [
                "• 1 级：灵尾协攻（第3只手独立攻击，与尾刺共用每回合1事）、我身似钢（免创伤）",
                "• 3/6 级：装具战士、麻木不仁（每伤-1，累计5次掉血获至死方休）、圣兽之躯、坚卫",
                "• 9/12 级：神明之赐、晦暗恶土（致死撑3回合）、以身为墙、九命（9命数）、攻城锤",
            ],
            "意志": [
                "• 1 级：精神注入（解精神类+震撼，扣1血不致死）、死战不退、劝降（意志对抗压制）",
                "• 3/6 级：第二个真相（改信戴尔莫斯）、战斗收藏、督战、绝望祈祷（1d3真理×1d2赐福/诅咒）",
                "• 9/12 级：亵渎重生、自由引领者、破魔（对抗巫术）、殉道者、显圣（践行我道）、不死者",
            ],
            "特战": [
                "• 1 级：自制诡雷、111微声尖头弹（击杀耗次，不破潜行）、反装甲地雷、工程炸药套装",
                "• 3/6 级：抢占先机、阴影迹行（潜行移速减半不破隐）、拆弹专家、切断线路（推迟增援2回合）",
                "• 9/12 级：棘手的地狱守护者、缴获、殉爆、渗透作战、爆破拆除、斩首（断增援/士气-20）",
            ],
            "操作": [
                "• 1 级：白瞳的启示、双手兼用、如履平地、快速换弹、连打带跑、应急维修（20%结构）、战地治疗",
                "• 3/6 级：快枪手、援护射击、互惠共利、铁壁、压迫止血、马背枪手、钢铁掌控者",
                "• 9/12 级：速射重炮、野战外科、铁骑驭手、闻声卧倒、死神的对手（濒死+2回合）、换手如风",
            ],
        }[s_name]

        hy = ty1 + 16
        for hline in highlights:
            draw.text((x0 + 18, hy), hline, fill=(32, 28, 24, 255), font=f_note)
            hy += 34

    canvas.convert("RGB").save(output_path, quality=95)
    print(f"技能速查卡生成完成：{output_path.resolve()}")


def main() -> None:
    from collections import Counter

    out_dir = Path(__file__).resolve().parents[1] / "_交换" / "out" / "美术素材_技能速查"
    out_dir.mkdir(parents=True, exist_ok=True)
    md_path = Path(__file__).resolve().parents[1] / "text" / "07_技能清单.md"

    if not md_path.exists():
        print(f"未找到 {md_path}，仅出速查总览图（档位数字用内置默认值）。")
        render_skills_cheatsheet(out_dir / "skills_overview_cheatsheet.jpg", total_count=144)
        return

    text = md_path.read_text(encoding="utf-8")
    parsed = parse_skills_markdown(text)
    stats = Counter((x["series"], x["tier"]) for x in parsed)
    (out_dir / "skills_144.json").write_text(
        json.dumps(parsed, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    render_skills_cheatsheet(
        out_dir / "skills_overview_cheatsheet.jpg",
        total_count=len(parsed),
        stats=stats,
    )
    print(f"已解析 {len(parsed)} 个技能 → {out_dir}")


if __name__ == "__main__":
    main()
