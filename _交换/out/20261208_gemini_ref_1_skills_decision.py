# -*- coding: utf-8 -*-
"""【外链 Gemini 参考代码 · 第 1 段】技能接口 + 战术决策层

来源：作者转贴（2026-12-08）。**不是本仓产物，仅作结构参考。**
已知缺陷（lead 已核，见 `_交换/out/20261209_lead_从Gemini借鉴清单.md`）：
  - 4 个技能里 3 个不是 07 章原文（命运之舟/底力爆发/死战不退），只作钩子写法参考
  - 技能内容一律作废，别抄
"""
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple
import random


@dataclass
class BattleContext:
    """传递给技能钩子的战局上下文"""
    rng: random.Random
    turn: int
    actor: "Unit"
    allies: List["Unit"]
    foes: List["Unit"]
    morale_tier: int
    env: str = "none"
    target: Optional["Unit"] = None
    dist: int = 0
    adjacent: bool = False
    is_charge: bool = False
    extra: Dict[str, Any] = field(default_factory=dict)


class Skill:
    """技能插件基类：按需重写对应钩子"""
    name: str = "未命名技能"
    uses_per_battle: Optional[int] = None  # None 表示不限次数

    def __init__(self):
        self.remaining_uses: Optional[int] = self.uses_per_battle

    def reset(self) -> None:
        self.remaining_uses = self.uses_per_battle

    def can_use(self) -> bool:
        return self.remaining_uses is None or self.remaining_uses > 0

    def consume(self) -> None:
        if self.remaining_uses is not None and self.remaining_uses > 0:
            self.remaining_uses -= 1

    # --- 7 个标准生命周期钩子 ---
    def on_battle_start(self, ctx: BattleContext) -> None:
        pass

    def on_turn_start(self, ctx: BattleContext) -> None:
        pass

    def modify_ranged_attack(self, ctx: BattleContext, mods: Dict[str, Any]) -> None:
        """mods 可修改: acc_bonus, crit_bonus, ignore_cover_mod, allow_lethal"""
        pass

    def on_ranged_hit(self, ctx: BattleContext, dealt: int, is_crit: bool) -> None:
        pass

    def modify_melee_and_charge(self, ctx: BattleContext, mods: Dict[str, Any]) -> None:
        """mods 可修改: melee_bonus, charge_bonus, move_bonus, advantage, disadvantage, immune_charge_recoil"""
        pass

    def on_incoming_hit_or_contest(self, ctx: BattleContext, mods: Dict[str, Any]) -> None:
        """mods 可修改: flat_reduce, target_bonus, allow_reroll, morale_bonus"""
        pass

    def on_turn_end(self, ctx: BattleContext) -> None:
        pass


# --- 示例：4 个技能挂接到接口上（效果未按 07 章核，仅示范写法）---

class SkillDestinyArk(Skill):
    """【命运之舟】（Gemini 改写版，与 07:186 原文不符，勿用）"""
    name = "命运之舟"
    uses_per_battle = 1

    def on_incoming_hit_or_contest(self, ctx: BattleContext, mods: Dict[str, Any]) -> None:
        if ctx.actor.dying_turns > 0 and ctx.extra.get("is_dying_escape"):
            mods["target_bonus"] = mods.get("target_bonus", 0) + 20


class SkillEndlessPurgatory(Skill):
    """【无尽炼狱】（部分符合 07:441，但【伤残】状态未实现）"""
    name = "无尽炼狱"

    def __init__(self, enabled: bool = True, non_lethal: bool = True):
        super().__init__()
        self.enabled = enabled
        self.non_lethal = non_lethal

    def modify_ranged_attack(self, ctx: BattleContext, mods: Dict[str, Any]) -> None:
        if self.enabled and self.non_lethal:
            mods["min_hp_floor"] = 1

    def on_ranged_hit(self, ctx: BattleContext, dealt: int, is_crit: bool) -> None:
        if self.enabled and ctx.target is not None:
            ctx.target.suppressed = True


class SkillBottomSurge(Skill):
    """【底力爆发】（Gemini 改写版，与 07:475 原文不符，勿用）"""
    name = "底力爆发"
    uses_per_battle = 1

    def modify_melee_and_charge(self, ctx: BattleContext, mods: Dict[str, Any]) -> None:
        if self.can_use() and ctx.is_charge:
            self.consume()
            mods["move_bonus"] = mods.get("move_bonus", 0) + 2
            mods["immune_charge_recoil"] = True
            mods["advantage"] = True


class SkillStandFast(Skill):
    """【死战不退】（前半符合 07:614，后半把「不触发」写成「+15」，勿用）"""
    name = "死战不退"

    def on_incoming_hit_or_contest(self, ctx: BattleContext, mods: Dict[str, Any]) -> None:
        if ctx.extra.get("is_mental_check"):
            mods["target_bonus"] = mods.get("target_bonus", 0) + 20
        if ctx.extra.get("is_first_death_morale"):
            mods["morale_bonus"] = mods.get("morale_bonus", 0) + 15


# --- 战术行为选择逻辑（结构可参考，位置是一维 pos_x）---

def score_target(actor: "Unit", foe: "Unit", dist: int, weapon: Optional["Weapon"]) -> float:
    hp_factor = (foe.max_hp - foe.hp) * 1.5 + (20.0 / max(1, foe.hp))
    threat_bonus = 0.0
    if foe.role in ("officer", "named"):
        threat_bonus += 12.0
    elif foe.role == "elite":
        threat_bonus += 6.0
    if foe.ranged_weapon and foe.ranged_weapon.kind == "heavy":
        threat_bonus += 5.0

    range_pen = 0.0
    if weapon and dist > weapon.rng_max // 2:
        range_pen -= 8.0
    if weapon and dist > weapon.rng_max:
        range_pen -= 50.0

    return hp_factor + threat_bonus + range_pen


def choose_tactical_action(
    actor, allies, foes, skills, turn, morale_tier, env, rng,
) -> Tuple[str, Optional["Unit"], Dict[str, Any]]:
    """返回 (action_type, target_unit, params)；action_type: melee/charge/ranged_move_shoot/ranged_shoot/reposition/hold"""
    ctx = BattleContext(rng=rng, turn=turn, actor=actor, allies=allies, foes=foes, morale_tier=morale_tier, env=env)
    for sk in skills:
        sk.on_turn_start(ctx)

    active_foes = [f for f in foes if f.ok and f.dying_turns == 0]
    if not active_foes:
        return "hold", None, {}

    w_ranged = actor.ranged_weapon
    w_melee = actor.melee_weapon

    best_foe = max(active_foes, key=lambda f: score_target(actor, f, abs(f.pos_x - actor.pos_x), w_ranged))
    dist = abs(best_foe.pos_x - actor.pos_x)
    adjacent = any(abs(f.pos_x - actor.pos_x) <= 1 for f in active_foes)

    melee_mods: Dict[str, Any] = {}
    for sk in skills:
        sk.modify_melee_and_charge(
            BattleContext(rng=rng, turn=turn, actor=actor, allies=allies, foes=active_foes,
                          morale_tier=morale_tier, env=env, target=best_foe, dist=dist,
                          adjacent=adjacent, is_charge=(dist >= 2)),
            melee_mods,
        )

    eff_move = actor.move_speed + int(melee_mods.get("move_bonus", 0))
    if actor.suppressed:
        eff_move = eff_move // 2

    if dist <= 1 and w_melee is not None:
        if w_ranged is not None and (w_melee.acc_or_melee_base + actor.brawl * 5) < 35 and eff_move >= 1:
            return "reposition", best_foe, {"step": -1 if best_foe.pos_x > actor.pos_x else 1}
        return "melee", best_foe, {"mods": melee_mods}

    if w_ranged is not None and dist <= w_ranged.rng_max and not adjacent:
        return "ranged_shoot", best_foe, {"dist": dist, "adjacent": adjacent}

    if w_melee is not None and dist >= 2 and dist <= eff_move:
        return "charge", best_foe, {"dist": dist, "mods": melee_mods}

    if w_ranged is not None:
        desired_step = min(eff_move, max(0, dist - max(1, w_ranged.rng_max // 2)))
        if desired_step > 0:
            direction = 1 if best_foe.pos_x > actor.pos_x else -1
            return "ranged_move_shoot", best_foe, {"step": direction * desired_step, "adjacent": adjacent}
        if dist <= w_ranged.rng_max:
            return "ranged_shoot", best_foe, {"dist": dist, "adjacent": adjacent}

    direction = 1 if best_foe.pos_x > actor.pos_x else -1
    step = min(eff_move, max(0, dist - 1))
    if step > 0:
        return "reposition", best_foe, {"step": direction * step}
    return "hold", None, {}
