# -*- coding: utf-8 -*-
"""【外链 Gemini 参考代码 · 第 3 段】修正版：士气 + 濒死 + 主循环

来源：作者转贴（2026-12-08）。**不是本仓产物，仅作结构参考。**
相对第 2 段修好的：玩家/精锐 0 血进濒死、濒死 3 回合倒计时、士气事件（首次阵亡/减员过半/指挥阵亡）、敌人第 5 档溃散。
**仍缺**（lead 已核）：
  - 濒死挣脱成功 hp=1 后「昏迷」未实现（仍会行动）
  - 队友急救、濒死再受伤 −1 回合、暴击直接死——均未实现
  - `on_incoming_hit_or_contest` 在第 2 段 SkillHook 基类里不存在（接口不一致），一挂技能就 AttributeError
  - 原文末尾被截断（`tgt_val = 60 + target.total_dodge_mod()` 之后未贴）
"""
import random
from typing import Any, Dict, List, Optional, Tuple


def morale_difficulty(alive_count: int, initial_count: int) -> int:
    """按剩余人数占编制比例取士气检定目标值（02:320）"""
    ratio = alive_count / max(1, initial_count)
    if ratio > 0.75:
        return 30
    elif ratio > 0.50:
        return 45
    elif ratio > 0.25:
        return 60
    else:
        return 70


def unit_morale_check(
    rng, members, target, base_mod, skills_map, grid, turn, morale_tier, extra=None,
) -> bool:
    """全队每人各掷一次意志检定；只要有一人失败即返回 True（掉 1 档）。"""
    extra_ctx = extra or {}
    for u in members:
        if not u.ok or u.dying_turns > 0:
            continue
        mods: Dict[str, Any] = {"morale_bonus": 0}
        ctx = BattleContext(
            rng=rng, turn=turn, grid=grid, actor=u, allies=members, foes=[],
            morale_tier=morale_tier, extra=extra_ctx,
        )
        for sk in skills_map.get(u.name, []):
            sk.on_incoming_hit_or_contest(ctx, mods)   # ← 第 2 段 SkillHook 无此法，接口 bug

        total_bonus = u.will * 5 + base_mod + int(mods.get("morale_bonus", 0))
        rv = d100(rng)
        if rv == FAIL_ROLL or (rv != CRIT_ROLL and rv + total_bonus < target):
            return True
    return False


def settle_dying_and_morale(
    rng, turn, grid, p_team, e_team, p_init_n, e_init_n,
    p_morale, e_morale, p_triggered, e_triggered, skills_map,
) -> Tuple[int, int]:
    """每轮末：①濒死 3 回合挣脱；②不可挽回打击触发士气检定。"""
    for side_name, team, init_n, cur_morale, trig_set in [
        ("player", p_team, p_init_n, p_morale, p_triggered),
        ("enemy", e_team, e_init_n, e_morale, e_triggered),
    ]:
        # 1. 濒死挣脱 / 倒计时
        for u in team:
            if u.ok and u.dying_turns > 0:
                escape_bonus = max(u.physique, u.will) * 5 + MORALE_MODS[cur_morale]
                rv, passed, crit = check(rng, escape_bonus, 85)
                if crit:
                    u.dying_turns = 0
                    u.hp = max(1, (u.physique + u.will) // 2)
                elif passed:
                    # 02:342 应转「昏迷」（持续到战斗结束）；此处 hp=1 且 ok=True，
                    # 未设 cannot_act —— 已知缺口，医生（lead）判定：不可照抄
                    u.dying_turns = 0
                    u.hp = 1
                else:
                    u.dying_turns -= 1
                    if u.dying_turns <= 0:
                        u.ok = False
                        for sk in skills_map.get(u.name, []):
                            sk.on_unit_down(
                                BattleContext(rng=rng, turn=turn, grid=grid, actor=u,
                                              allies=team, foes=[], morale_tier=cur_morale),
                                u,
                            )

        # 2. 不可挽回的打击（同类事件同场战斗最多触发一次）
        dead_n = sum(1 for u in team if not u.ok)
        alive_n = init_n - dead_n
        officer_dead = any((not u.ok and u.role == "officer") for u in team)

        events: List[Tuple[str, Dict[str, Any]]] = []
        if dead_n >= 1 and "first_death" not in trig_set:
            events.append(("first_death", {"is_first_death_morale": True}))
        if dead_n > (init_n / 2.0) and "half_lost" not in trig_set:
            events.append(("half_lost", {"is_half_lost_morale": True}))
        if officer_dead and "officer_dead" not in trig_set:
            events.append(("officer_dead", {"is_officer_dead_morale": True}))

        for ev_key, ev_extra in events:
            trig_set.add(ev_key)
            diff = morale_difficulty(alive_n, init_n)
            failed = unit_morale_check(
                rng=rng, members=team, target=diff, base_mod=MORALE_MODS[cur_morale],
                skills_map=skills_map, grid=grid, turn=turn,
                morale_tier=cur_morale, extra=ev_extra,
            )
            if failed and cur_morale < 5:
                cur_morale += 1
                if side_name == "enemy" and cur_morale == 5:
                    for eu in team:
                        eu.ok = False
                        eu.dying_turns = 0

        if side_name == "player":
            p_morale = cur_morale
        else:
            e_morale = cur_morale

    return p_morale, e_morale


def step_grid_battle(players, enemies, grid, rng, skills_map=None, global_hooks=None, max_turns=15) -> Dict:
    """修正版主循环：0 血进濒死、每轮末结算士气（原文到此截断，后半未贴）。"""
    s_map = skills_map or {}
    g_hooks = global_hooks or []

    p_team = [u.clone() for u in players]
    e_team = [u.clone() for u in enemies]
    p_init_n = len(p_team)
    e_init_n = len(e_team)

    for gh in g_hooks:
        gh.on_battle_start(grid, p_team, e_team, rng)

    for u in p_team + e_team:
        for sk in s_map.get(u.name, []):
            sk.on_battle_start(BattleContext(
                rng=rng, turn=0, grid=grid, actor=u,
                allies=p_team if u.side == "player" else e_team,
                foes=e_team if u.side == "player" else p_team, morale_tier=1))

    all_units = p_team + e_team
    init_scores = {id(u): (d100(rng) + u.recon_bonus, u.recon_bonus, d100(rng)) for u in all_units}
    order = sorted(all_units, key=lambda u: init_scores[id(u)], reverse=True)

    p_morale, e_morale = 1, 1
    p_triggered, e_triggered = set(), set()
    turns = 0
    enemy_routed = False

    while turns < max_turns:
        p_act = [u for u in p_team if u.ok and u.dying_turns == 0]
        e_act = [u for u in e_team if u.ok and u.dying_turns == 0]
        if not p_act or not e_act:
            break

        turns += 1
        for gh in g_hooks:
            gh.on_turn_start(turns, grid, p_team, e_team, rng)

        for actor in order:
            if not actor.ok or actor.dying_turns > 0:
                continue

            for st in list(actor.statuses):
                if st.dot_dmg > 0:
                    actor.hp = max(0, actor.hp - st.dot_dmg)
                    if actor.hp == 0:
                        if actor.side == "player" or actor.role in ("elite", "officer", "named"):
                            actor.dying_turns = 3
                        else:
                            actor.ok = False
                st.remaining_turns -= 1
            actor.statuses = [s for s in actor.statuses if s.remaining_turns > 0]
            if not actor.ok or actor.dying_turns > 0:
                continue

            if any(s.cannot_act for s in actor.statuses):
                continue

            allies = p_team if actor.side == "player" else e_team
            foes = [u for u in (e_team if actor.side == "player" else p_team) if u.ok and u.dying_turns == 0]
            if not foes:
                break

            u_skills = s_map.get(actor.name, [])
            cur_m_tier = p_morale if actor.side == "player" else e_morale
            ctx = BattleContext(rng=rng, turn=turns, grid=grid, actor=actor, allies=allies,
                                foes=foes, morale_tier=cur_m_tier)
            for sk in u_skills:
                sk.on_turn_start(ctx)

            target = max(foes, key=lambda f: score_foe_by_tendency(actor, f, actor.coord.distance_to(f.coord)))
            dist = actor.coord.distance_to(target.coord)
            adjacent = any(actor.coord.distance_to(f.coord) <= 1 for f in foes)
            occupied = {u.coord for u in p_team + e_team if u.ok and u is not actor}

            move_pts = actor.move_speed
            if actor.tendency == "cautious" and grid.get_cover(actor.coord) in ("cover1", "cover2", "cover3"):
                move_pts = max(0, move_pts - 1)

            if dist > 1 and move_pts > 0:
                actor.coord = actor.coord.step_toward(target.coord, move_pts, occupied)
                dist = actor.coord.distance_to(target.coord)
                adjacent = any(actor.coord.distance_to(f.coord) <= 1 for f in foes)

            m_mod = MORALE_MODS[cur_m_tier]
            if dist <= 1 and actor.melee_weapon is not None and not any(s.cannot_attack for s in actor.statuses):
                w_m = actor.melee_weapon
                atk_b = w_m.acc_or_melee_base + actor.brawl * 5 + m_mod + actor.total_acc_mod()
                def_b = (target.melee_weapon.acc_or_melee_base if target.melee_weapon else 0) + target.brawl * 5
                ra, _, ca = check(rng, atk_b, 0, advantage=True)
                rb, _, cb = check(rng, def_b, 0, advantage=False)
                if ra != FAIL_ROLL and (rb == FAIL_ROLL or (ra + atk_b > rb + def_b)):
                    dealt = max(1, w_m.dmg * (2 if ca else 1) - target.armor)
                    target.hp = max(0, target.hp - dealt)
                    if target.hp == 0:
                        if target.side == "player" or target.role in ("elite", "officer", "named"):
                            target.dying_turns = 3
                        else:
                            target.ok = False
            elif actor.ranged_weapon is not None and dist <= actor.ranged_weapon.rng_max and not any(s.cannot_attack for s in actor.statuses):
                w_r = actor.ranged_weapon
                pen = (-10 if dist > w_r.rng_max // 2 and not w_r.far_sight else 0) + (
                    -10 if adjacent and w_r.kind == "smg_pistol_sg" else (-20 if adjacent else 0))
                acc_eff = w_r.acc_or_melee_base + actor.shoot * 5 + m_mod + actor.total_acc_mod() + pen
                cov_name = grid.get_cover(target.coord)
                tgt_val = 60 + target.total_dodge_mod()
                # ── 作者转贴至此截断；其后（命中判定/伤害/回合末士气结算）未贴，参照第 2 段同段逻辑 ──
