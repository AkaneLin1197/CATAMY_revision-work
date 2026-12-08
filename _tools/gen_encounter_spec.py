#!/usr/bin/env python3
"""角色精锐等级 — 敌人强度速查小工具（纯命令行，不出图）。

来源：Gemini 2026-12-08 方案稿，逻辑与算法未改动，本机验算 2/4/6 人三档全部正确。
依赖：仅标准库。可选读取 gen_enemies.py 产出的 JSON 以列出匹配词条。
用法：python _tools/gen_encounter_spec.py --party 4 --elite-bg 2 --special-bg 1
"""
import argparse
import json
import math
from pathlib import Path

TIER_MODS = {
    "平民": -25,
    "民兵": -15,
    "正规": 0,
    "精锐": 5,
}

TIER_RANK = ["平民", "民兵", "正规", "精锐"]


def compute_encounter_spec(
    party_size: int,
    elite_bg_count: int,
    special_bg_count: int = 0,
    base_tier: str = "正规",
) -> dict:
    party_size = max(1, party_size)
    elite_bg_count = max(0, elite_bg_count)
    special_bg_count = max(0, special_bg_count)

    # 基准 4±2（4 人队为 2~6）；人数每增减 1，基准区间同步平移
    offset = party_size - 4
    base_min = max(1, 2 + offset)
    base_max = max(base_min + 2, 6 + offset)

    # 特殊背景：每有特殊背景角色敌军人数 +1
    adjusted_min = base_min + special_bg_count
    adjusted_max = base_max + special_bg_count

    # 精锐背景：每 1 人抬 1 档，抬档总数 <= 敌军一半（向上取整），施法者 <= 1
    max_elevated_at_min = math.ceil(adjusted_min / 2)
    max_elevated_at_max = math.ceil(adjusted_max / 2)

    elevated_at_min = min(elite_bg_count, max_elevated_at_min)
    elevated_at_max = min(elite_bg_count, max_elevated_at_max)

    idx = TIER_RANK.index(base_tier) if base_tier in TIER_RANK else 2
    next_tier = TIER_RANK[min(len(TIER_RANK) - 1, idx + 1)]

    return {
        "party_size": party_size,
        "elite_bg_count": elite_bg_count,
        "special_bg_count": special_bg_count,
        "base_tier": base_tier,
        "next_tier": next_tier,
        "base_range": (base_min, base_max),
        "adjusted_range": (adjusted_min, adjusted_max),
        "elevated_range": (elevated_at_min, elevated_at_max),
        "caster_cap": 1 if elevated_at_max > 0 else 0,
    }


def sample_hp_table(tier: str) -> list[tuple[int, int]]:
    mod = TIER_MODS.get(tier, 0)
    return [(phys, 16 + phys * 3 + mod) for phys in range(1, 8)]


def print_report(spec: dict, json_path: Path | None = None, faction: str | None = None) -> None:
    b_lo, b_hi = spec["base_range"]
    a_lo, a_hi = spec["adjusted_range"]
    e_lo, e_hi = spec["elevated_range"]

    print("=" * 64)
    print("【诺森苔原战地手册】角色精锐等级 — 敌人强度速查")
    print("=" * 64)
    print(f"小队人数：{spec['party_size']} 人 | 精锐背景：{spec['elite_bg_count']} 人 | 特殊背景：{spec['special_bg_count']} 人")
    print(f"基准同级敌军（4±2 随人数调整）：{b_lo} – {b_hi} 名")
    if spec["special_bg_count"] > 0:
        print(f"含特殊背景加人后建议敌军：{a_lo} – {a_hi} 名（+{spec['special_bg_count']}）")
    print(f"精锐抬档上限（≤ 敌军一半向上取整）：{e_lo} – {e_hi} 名可从「{spec['base_tier']}」抬至「{spec['next_tier']}」")
    print(f"施法者上限：至多 {spec['caster_cap']} 名 ｜ 天启规则：每场至多 1 个（不占人数、其余降一档；击退/击杀全队 +1 晋升点）")
    print("-" * 64)

    for t in (spec["base_tier"], spec["next_tier"]):
        mod = TIER_MODS.get(t, 0)
        hp_pairs = [f"体格{p}→{hp}HP" for p, hp in sample_hp_table(t)]
        print(f"[{t}档 | 生命修正 {mod:+d}] " + " / ".join(hp_pairs))

    if json_path and json_path.exists():
        try:
            data = json.loads(json_path.read_text(encoding="utf-8"))
            if isinstance(data, list):
                filtered = []
                for item in data:
                    sec = str(item.get("section", ""))
                    tags = item.get("tags") or []
                    if faction and faction != "全部" and faction not in sec and not any(faction in str(x) for x in tags):
                        continue
                    if spec["base_tier"] in tags or spec["next_tier"] in tags:
                        filtered.append(item)
                if filtered:
                    print("-" * 64)
                    print(f"匹配「{spec['base_tier']} / {spec['next_tier']}」词条（前 12 条）：")
                    for it in filtered[:12]:
                        print(f"  - {it.get('name', '未命名')} | {it.get('vitals', '')} | 标签: {'·'.join(it.get('tags') or [])}")
        except Exception as exc:
            print(f"[提示] 读取 {json_path} 失败：{exc}")
    print("=" * 64)


def interactive_loop(json_path: Path | None) -> None:
    print("进入交互速查模式（直接回车使用默认值，输入 q 退出）：")
    while True:
        raw_p = input("小队人数 [4]: ").strip()
        if raw_p.lower() == "q":
            break
        party = int(raw_p) if raw_p.isdigit() else 4

        raw_e = input("精锐背景人数 [1]: ").strip()
        if raw_e.lower() == "q":
            break
        elite = int(raw_e) if raw_e.isdigit() else 1

        raw_s = input("特殊背景人数 [0]: ").strip()
        if raw_s.lower() == "q":
            break
        special = int(raw_s) if raw_s.isdigit() else 0

        raw_t = input("基准身份档 (平民/民兵/正规/精锐) [正规]: ").strip()
        if raw_t.lower() == "q":
            break
        tier = raw_t if raw_t in TIER_MODS else "正规"

        spec = compute_encounter_spec(party, elite, special, tier)
        print_report(spec, json_path=json_path)


def main() -> None:
    parser = argparse.ArgumentParser(description="角色精锐等级 - 敌人强度速查小工具")
    parser.add_argument("--party", type=int, default=4, help="小队人数（默认 4）")
    parser.add_argument("--elite-bg", type=int, default=1, help="精锐背景角色数量（默认 1）")
    parser.add_argument("--special-bg", type=int, default=0, help="特殊背景角色数量（默认 0）")
    parser.add_argument("--tier", default="正规", choices=list(TIER_MODS.keys()), help="基准身份档（默认 正规）")
    parser.add_argument("--faction", default=None, help="可选：按阵营关键词过滤 JSON 词条")
    parser.add_argument("--enemies-json", type=Path, default=None, help="可选：敌人 JSON 路径（默认读美术素材_敌人/enemies_chapter11.json）")
    parser.add_argument("--interactive", action="store_true", help="启动交互式连续速查")
    args = parser.parse_args()

    if args.enemies_json is None:
        args.enemies_json = Path(__file__).resolve().parents[1] / "_交换" / "out" / "美术素材_敌人" / "enemies_chapter11.json"

    if args.interactive:
        interactive_loop(args.enemies_json)
        return

    spec = compute_encounter_spec(args.party, args.elite_bg, args.special_bg, args.tier)
    print_report(spec, json_path=args.enemies_json, faction=args.faction)


if __name__ == "__main__":
    main()
