#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""【模组套件 14/14】遭遇强度速算 CLI（纯命令行，不出图）。

口径来源：`text/11_敌人与生物.md` §1.7 遭遇构造
  · 基准人数：标准小队 4 人 → 敌人 4±2 个（2–6）；队伍人数每增减 1，区间同步增减 1
  · 基准档次：按队伍平均身份对档（平民/民兵/正规）
  · 精锐背景抬档：每 1 名精锐背景玩家 → 1 名敌人身份档 +1 阶；
    抬档总数 ≤ 敌军一半（向上取整），其中施法者至多 1 名
  · 特殊背景加人：队伍有特殊背景角色 → 敌军 +1

用法：
    python _tools/gen_modkit_encounter_spec.py --party 4 --elite-bg 2 --special-bg 1
    python _tools/gen_modkit_encounter_spec.py --party 4 --elite-bg 0 --roll
    python _tools/gen_modkit_encounter_spec.py --table
"""
import argparse
import math
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# 身份档顺序（11 章 1.7：民兵 → 正规 → 精锐）
TIERS = ["平民", "民兵", "正规", "精锐"]
# 施法者与天启各至多 1 名（11 章 1.7）
MAX_CASTERS = 1
MAX_APOCALYPSE = 1


def enemy_count(party: int) -> tuple[int, int]:
    """敌军人数区间：队伍 n 人 → 敌人 (n-2)–(n+2)，下限不低于 1。"""
    return max(1, party - 2), party + 2


def tier_up(tier: str, steps: int) -> str:
    """身份档抬升（封顶精锐）。"""
    i = TIERS.index(tier)
    return TIERS[min(len(TIERS) - 1, i + steps)]


def compose(party: int, party_tier: str, elite_bg: int, special_bg: int,
             roll: int | None = None, rng: random.Random | None = None) -> dict:
    """算一次遭遇的构成。

    elite_bg  = 队伍里精锐背景的人数
    special_bg = 队伍里特殊背景的人数
    roll      = 指定敌军人数（不给则在区间内取）
    """
    lo, hi = enemy_count(party)
    if special_bg:
        hi += special_bg          # 特殊背景加人（区间上限 +1）
        lo += 1
    if roll is None:
        if rng is None:
            rng = random.Random()
        roll = rng.randint(lo, hi)
    n = roll

    # 基准档次：按队伍平均身份
    base = party_tier
    # 抬档：每 1 名精锐背景 → 1 名敌人 +1 阶；总数不超过敌军一半（向上取整）
    max_ups = math.ceil(n / 2)
    ups = min(elite_bg, max_ups)
    # 施法者至多 1 名（占一个抬档名额）
    casters = min(1, ups)
    elites = max(0, ups - casters)

    # 构成：施法者 + 精锐 + 其余按基准档
    rest = n - casters - elites
    tiers = ([TIERS[TIERS.index(base) + 1]] * elites if base != "精锐"
             else ["精锐"] * elites)
    tiers += [base] * rest
    if casters:
        tiers += ["施法者"]

    return {
        "enemy_count": n,
        "range": (lo, hi),
        "party": party,
        "party_tier": base,
        "elite_bg": elite_bg,
        "special_bg": special_bg,
        "ups_used": ups,
        "max_ups": max_ups,
        "casters": casters,
        "elites": elites,
        "rest": rest,
        "tiers": tiers,
    }


def fmt(r: dict) -> str:
    parts = []
    if r["casters"]:
        parts.append(f"{r['casters']} 施法者")
    if r["elites"]:
        parts.append(f"{r['elites']} 精锐")
    if r["rest"]:
        parts.append(f"{r['rest']} {r['party_tier']}")
    return " + ".join(parts)


def print_table() -> None:
    """队伍人数 × 背景 → 敌军数对照表。"""
    print("队伍人数 → 敌军数区间（4±2，人数每增减 1 同步增减 1）")
    print("  人数  ", "  ".join(f"{n:>5}" for n in range(2, 11)))
    print("  敌军  ", "  ".join(f"{max(1, n - 2)}-{n + 2:<3}" for n in range(2, 11)))
    print()
    print("附加修正：")
    print("  · 精锐背景每人 → 1 名敌人身份档 +1 阶（抬档总数 ≤ 敌军一半）")
    print("  · 特殊背景 → 敌军 +1（不提高档次）")
    print("  · 施法者至多 1 名；天启至多 1 个（不占人数，其余降一档）")


def main() -> int:
    ap = argparse.ArgumentParser(
        description="遭遇强度速算（11 章 1.7 口径）")
    ap.add_argument("--party", type=int, default=4, help="队伍人数（默认 4）")
    ap.add_argument("--tier", default="正规", choices=TIERS,
                    help="队伍平均身份档（默认 正规）")
    ap.add_argument("--elite-bg", type=int, default=0,
                    help="队伍中精锐背景的人数（默认 0）")
    ap.add_argument("--special-bg", type=int, default=0,
                    help="队伍中特殊背景的人数（默认 0）")
    ap.add_argument("--roll", type=int, default=None,
                    help="指定敌军人数（不给则随机取）")
    ap.add_argument("--seed", type=int, default=None, help="随机种子（可复现）")
    ap.add_argument("--table", action="store_true", help="只打对照表")
    args = ap.parse_args()

    if args.table:
        print_table()
        return 0

    rng = random.Random(args.seed)
    r = compose(args.party, args.tier, args.elite_bg, args.special_bg,
                roll=args.roll, rng=rng)

    lo, hi = r["range"]
    print(f"遭遇速算（11 章 1.7 口径）")
    print(f"  队伍：{r['party']} 人 ｜ 平均身份 {r['party_tier']}"
          f" ｜ 精锐背景 {r['elite_bg']} 名"
          f" ｜ 特殊背景 {r['special_bg']} 名")
    print(f"  敌军数：{r['enemy_count']}（区间 {lo}–{hi}）")
    print(f"  抬档：用了 {r['ups_used']} 个名额（上限 {r['max_ups']} = 敌军一半向上取整）")
    print(f"  构成：{fmt(r)}")
    print(f"  提示：施法者至多 {MAX_CASTERS} 名；天启至多 {MAX_APOCALYPSE} 个"
          f"（不占人数，其余降一档）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
