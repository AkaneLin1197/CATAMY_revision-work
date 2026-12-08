# -*- coding: utf-8 -*-
"""【外链 Gemini 参考代码 · 第 2 段】六角格版 sim_encounter（第一版）

来源：作者转贴（2026-12-08）。**不是本仓产物，仅作结构参考。**
可用部分：HexCoord / GridMap / StatusEffect / GlobalEffectHook / SkillHook 结构。
已知缺陷（lead 已核）：
  - hp==0 时玩家/精锐不死（第 3 段已修）
  - 士气固定第 1 档、装填缺失、破甲/固定减伤漏算、防御方近战不吃士气、移动力公式可疑
"""
import csv
import random
import statistics
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple


SEED = 20261208
FAIL_ROLL = 1
CRIT_ROLL = 100
COVER3_ROLL = 96

SCALE_TIERS = {"single": 500, "batch": 100, "complex": 20}

MORALE_MODS = {0: 10, 1: 0, 2: -10, 3: -20, 4: -30, 5: -40}
COVER_MODS = {"open": -10, "none": 0, "cover1": 15, "cover2": 30, "cover3": 50}
ENV_MODS = {"none": 0, "light": 10, "heavy": 20}


@dataclass(frozen=True)
class HexCoord:
    """轴向六角格坐标 (q, r)"""
    q: int
    r: int

    def neighbors(self) -> List["HexCoord"]:
        dirs = [(1, 0), (1, -1), (0, -1), (-1, 0), (-1, 1), (0, 1)]
        return [HexCoord(self.q + dq, self.r + dr) for dq, dr in dirs]

    def distance_to(self, other: "HexCoord") -> int:
        dq = self.q - other.q
        dr = self.r - other.r
        ds = (-self.q - self.r) - (-other.q - other.r)
        return (abs(dq) + abs(dr) + abs(ds)) // 2

    def step_toward(self, target: "HexCoord", max_steps: int, occupied: set) -> "HexCoord":
        cur = self
        for _ in range(max_steps):
            if cur == target:
                break
            candidates = [nb for nb in cur.neighbors() if nb not in occupied or nb == target]
            free_candidates = [nb for nb in candidates if nb not in occupied]
            if not free_candidates:
                break
            nxt = min(free_candidates, key=lambda c: c.distance_to(target))
            if nxt.distance_to(target) < cur.distance_to(target):
                cur = nxt
            else:
                break
        return cur


@dataclass
class GridMap:
    radius: int = 8
    tile_cover: Dict[HexCoord, str] = field(default_factory=dict)
    tile_hazard: Dict[HexCoord, str] = field(default_factory=dict)
    env: str = "none"

    def get_cover(self, coord: HexCoord) -> str:
        return self.tile_cover.get(coord, "none")

    def get_hazard(self, coord: HexCoord) -> Optional[str]:
        return self.tile_hazard.get(coord)


@dataclass
class Weapon:
    name: str
    kind: str
    acc_or_melee_base: int
    dmg: int
    rng_max: int = 8
    pierce_light: bool = False
    is_barrage: bool = False
    far_sight: bool = False


@dataclass
class StatusEffect:
    name: str
    remaining_turns: int
    dot_dmg: int = 0
    acc_mod: int = 0
    dodge_mod: int = 0
    move_mult: float = 1.0
    cannot_act: bool = False
    cannot_attack: bool = False


@dataclass
class Unit:
    name: str
    side: str
    role: str
    tendency: str = "balanced"
    brawl: int = 3
    shoot: int = 3
    physique: int = 3
    will: int = 3
    spec_ops: int = 3
    operate: int = 3
    armor: int = 1
    ranged_dodge_mod: int = 0
    size_hp_mod: int = 0
    bonus_hp: int = 0
    coord: HexCoord = field(default_factory=lambda: HexCoord(0, 0))
    ranged_weapon: Optional[Weapon] = None
    melee_weapon: Optional[Weapon] = None
    statuses: List[StatusEffect] = field(default_factory=list)
    hp: int = field(init=False)
    max_hp: int = field(init=False)
    dying_turns: int = field(default=0, init=False)
    ok: bool = field(default=True, init=False)

    def __post_init__(self):
        base_hp = 16 + self.physique * 3 + self.size_hp_mod
        capped_bonus = min(self.bonus_hp, base_hp // 2)
        self.max_hp = max(1, base_hp + capped_bonus)
        self.hp = self.max_hp

    @property
    def move_speed(self) -> int:
        athletics = self.brawl + self.physique // 2
        spd = 4 + athletics // 2
        for st in self.statuses:
            spd = int(spd * st.move_mult)
        return max(0, spd)

    @property
    def recon_bonus(self) -> int:
        return (self.shoot + self.will // 2) * 5

    @property
    def armor_rating(self) -> int:
        return min(100, 30 + self.armor * 10)

    def add_status(self, st: StatusEffect) -> None:
        for existing in self.statuses:
            if existing.name == st.name:
                existing.remaining_turns = max(existing.remaining_turns, st.remaining_turns)
                return
        self.statuses.append(st)

    def has_status(self, name: str) -> bool:
        return any(s.name == name and s.remaining_turns > 0 for s in self.statuses)

    def total_acc_mod(self) -> int:
        return sum(s.acc_mod for s in self.statuses if s.remaining_turns > 0)

    def total_dodge_mod(self) -> int:
        return self.ranged_dodge_mod + sum(s.dodge_mod for s in self.statuses if s.remaining_turns > 0)

    def clone(self) -> "Unit":
        return Unit(
            name=self.name, side=self.side, role=self.role, tendency=self.tendency,
            brawl=self.brawl, shoot=self.shoot, physique=self.physique, will=self.will,
            spec_ops=self.spec_ops, operate=self.operate, armor=self.armor,
            ranged_dodge_mod=self.ranged_dodge_mod, size_hp_mod=self.size_hp_mod,
            bonus_hp=self.bonus_hp, coord=HexCoord(self.coord.q, self.coord.r),
            ranged_weapon=self.ranged_weapon, melee_weapon=self.melee_weapon,
            statuses=[StatusEffect(**vars(s)) for s in self.statuses],
        )


@dataclass
class BattleContext:
    rng: random.Random
    turn: int
    grid: GridMap
    actor: Unit
    allies: List[Unit]
    foes: List[Unit]
    morale_tier: int
    target: Optional[Unit] = None
    dist: int = 0
    adjacent: bool = False
    extra: Dict[str, Any] = field(default_factory=dict)


class SkillHook:
    """可接入第 07 章技能的统一钩子"""
    name: str = "技能钩子"

    def on_battle_start(self, ctx: BattleContext) -> None: pass
    def on_turn_start(self, ctx: BattleContext) -> None: pass
    def modify_ranged(self, ctx: BattleContext, mods: Dict[str, Any]) -> None: pass
    def modify_melee(self, ctx: BattleContext, mods: Dict[str, Any]) -> None: pass

    def on_status_assigned(self, ctx: BattleContext, status: StatusEffect) -> bool:
        return True

    def on_unit_down(self, ctx: BattleContext, down_unit: Unit) -> None: pass


class GlobalEffectHook:
    """全场效果接入点（如伊钠毒雾、暴雪、天启规则）"""
    name: str = "全场效果"

    def on_battle_start(self, grid, players, enemies, rng) -> None: pass
    def on_turn_start(self, turn, grid, players, enemies, rng) -> None: pass


def build_player_squad(archetype: str) -> List[Unit]:
    r_rifle = Weapon("89式步枪", "rifle", 10, 7, rng_max=8)
    r_carbine = Weapon("90式卡宾", "rifle", 20, 7, rng_max=6)
    r_smg = Weapon("冲锋枪", "smg_pistol_sg", 15, 6, rng_max=5)
    m_bayonet = Weapon("刺刀", "melee", 15, 5)
    m_blade = Weapon("军用格斗刀", "melee", 25, 6)

    if archetype == "assault":
        return [
            Unit(f"突击手{i+1}", "player", "regular", tendency="aggressive", brawl=6, shoot=3,
                 physique=6, will=4, spec_ops=3, operate=3, armor=2, coord=HexCoord(-4, i),
                 ranged_weapon=r_smg, melee_weapon=m_blade)
            for i in range(4)
        ]
    if archetype == "fire_support":
        return [
            Unit(f"射手{i+1}", "player", "regular", tendency="cautious", brawl=2, shoot=7,
                 physique=4, will=4, spec_ops=4, operate=3, armor=1, coord=HexCoord(-6, i),
                 ranged_weapon=r_rifle, melee_weapon=m_bayonet)
            for i in range(4)
        ]
    return [
        Unit("指挥官", "player", "officer", tendency="balanced", brawl=4, shoot=5, physique=5,
             will=6, spec_ops=3, operate=4, armor=2, coord=HexCoord(-5, 0),
             ranged_weapon=r_carbine, melee_weapon=m_bayonet),
        Unit("步枪手A", "player", "regular", tendency="balanced", brawl=4, shoot=5, physique=6,
             will=4, spec_ops=2, operate=2, armor=1, coord=HexCoord(-5, 1),
             ranged_weapon=r_rifle, melee_weapon=m_bayonet),
        Unit("步枪手B", "player", "regular", tendency="cautious", brawl=3, shoot=6, physique=5,
             will=4, spec_ops=3, operate=3, armor=1, coord=HexCoord(-5, -1),
             ranged_weapon=r_rifle, melee_weapon=m_bayonet),
        Unit("突击兵", "player", "regular", tendency="aggressive", brawl=5, shoot=4, physique=6,
             will=4, spec_ops=3, operate=4, armor=2, coord=HexCoord(-4, 2),
             ranged_weapon=r_smg, melee_weapon=m_blade),
    ]


def d100(rng: random.Random) -> int:
    return rng.randint(1, 100)


def check(rng, bonus, target, advantage=False, disadvantage=False):
    a = d100(rng)
    if advantage and not disadvantage:
        b = d100(rng)
        a = max(a, b)
    elif disadvantage and not advantage:
        b = d100(rng)
        a = min(a, b)
    if a == FAIL_ROLL:
        return a, False, False
    if a == CRIT_ROLL:
        return a, True, True
    return a, (a + bonus >= target), False


def assign_status(unit, status, skills, ctx):
    for sk in skills:
        if not sk.on_status_assigned(ctx, status):
            return
    unit.add_status(status)


def score_foe_by_tendency(actor, foe, dist) -> float:
    base = (foe.max_hp - foe.hp) * 1.4 + (15.0 / max(1, foe.hp))
    if actor.tendency == "focus_threat":
        if foe.role in ("officer", "named"):
            base += 15.0
        elif foe.role == "elite":
            base += 8.0
    elif actor.tendency == "aggressive":
        base -= dist * 1.5
    elif actor.tendency == "cautious":
        base -= max(0, 3 - dist) * 2.0
    return base


def step_grid_battle(players, enemies, grid, rng, skills_map, global_hooks, max_turns=15) -> Dict:
    """主循环（第一版：士气固定 1 档、装填缺失、玩家 0 血不死——均见文件头缺陷清单）"""
    p_team = [u.clone() for u in players]
    e_team = [u.clone() for u in enemies]

    for gh in global_hooks:
        gh.on_battle_start(grid, p_team, e_team, rng)

    for u in p_team + e_team:
        for sk in skills_map.get(u.name, []):
            sk.on_battle_start(BattleContext(rng=rng, turn=0, grid=grid, actor=u,
                                             allies=p_team if u.side == "player" else e_team,
                                             foes=e_team if u.side == "player" else p_team,
                                             morale_tier=1))

    all_units = p_team + e_team
    init_scores = {id(u): (d100(rng) + u.recon_bonus, u.recon_bonus, d100(rng)) for u in all_units}
    order = sorted(all_units, key=lambda u: init_scores[id(u)], reverse=True)

    p_morale, e_morale = 1, 1
    turns = 0

    while turns < max_turns:
        p_act = [u for u in p_team if u.ok and u.dying_turns == 0]
        e_act = [u for u in e_team if u.ok and u.dying_turns == 0]
        if not p_act or not e_act:
            break

        turns += 1
        for gh in global_hooks:
            gh.on_turn_start(turns, grid, p_team, e_team, rng)

        for actor in order:
            if not actor.ok or actor.dying_turns > 0:
                continue

            for st in list(actor.statuses):
                if st.dot_dmg > 0:
                    actor.hp = max(0, actor.hp - st.dot_dmg)
                    if actor.hp == 0 and actor.side != "player" and actor.role == "regular":
                        actor.ok = False
                st.remaining_turns -= 1
            actor.statuses = [s for s in actor.statuses if s.remaining_turns > 0]
            if not actor.ok:
                continue

            if any(s.cannot_act for s in actor.statuses):
                continue

            allies = p_team if actor.side == "player" else e_team
            foes = [u for u in (e_team if actor.side == "player" else p_team) if u.ok and u.dying_turns == 0]
            if not foes:
                break

            u_skills = skills_map.get(actor.name, [])
            ctx = BattleContext(rng=rng, turn=turns, grid=grid, actor=actor, allies=allies,
                                foes=foes, morale_tier=p_morale if actor.side == "player" else e_morale)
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

            m_mod = MORALE_MODS[p_morale if actor.side == "player" else e_morale]
            if dist <= 1 and actor.melee_weapon is not None and not any(s.cannot_attack for s in actor.statuses):
                w_m = actor.melee_weapon
                atk_b = w_m.acc_or_melee_base + actor.brawl * 5 + m_mod + actor.total_acc_mod()
                def_b = (target.melee_weapon.acc_or_melee_base if target.melee_weapon else 0) + target.brawl * 5
                ra, _, ca = check(rng, atk_b, 0, advantage=True)
                rb, _, cb = check(rng, def_b, 0, advantage=False)
                if ra != FAIL_ROLL and (rb == FAIL_ROLL or (ra + atk_b > rb + def_b)):
                    dealt = max(1, w_m.dmg * (2 if ca else 1) - target.armor)
                    target.hp = max(0, target.hp - dealt)
                    if target.hp == 0 and target.side != "player" and target.role == "regular":
                        target.ok = False
            elif actor.ranged_weapon is not None and dist <= actor.ranged_weapon.rng_max and not any(s.cannot_attack for s in actor.statuses):
                w_r = actor.ranged_weapon
                pen = (-10 if dist > w_r.rng_max // 2 and not w_r.far_sight else 0) + (
                    -10 if adjacent and w_r.kind == "smg_pistol_sg" else (-20 if adjacent else 0))
                acc_eff = w_r.acc_or_melee_base + actor.shoot * 5 + m_mod + actor.total_acc_mod() + pen
                cov_name = grid.get_cover(target.coord)
                tgt_val = 60 + target.total_dodge_mod() + COVER_MODS.get(cov_name, 0) + ENV_MODS.get(grid.env, 0)
                rv = d100(rng)
                if rv != FAIL_ROLL and not (cov_name == "cover3" and rv < COVER3_ROLL):
                    total = rv + acc_eff
                    if rv == CRIT_ROLL or total >= tgt_val:
                        ov = 0 if (w_r.is_barrage or w_r.kind == "thrown") else max(0, (total - 100) // 10)
                        dealt = max(1, (w_r.dmg + ov) * (2 if rv == CRIT_ROLL else 1) - target.armor)
                        target.hp = max(0, target.hp - dealt)
                        if target.hp == 0 and target.side != "player" and target.role == "regular":
                            target.ok = False

    p_surv = sum(1 for u in p_team if u.ok)
    e_surv = sum(1 for u in e_team if u.ok)
    return {"win": p_surv > 0 and e_surv == 0, "turns": turns, "p_surv": p_surv, "e_surv": e_surv}


def run_grid_experiment(name, archetype, enemies, grid, tier="batch",
                        skills_map=None, global_hooks=None) -> Dict:
    n_runs = SCALE_TIERS.get(tier, 100)
    rng = random.Random(SEED)
    s_map = skills_map or {}
    g_hooks = global_hooks or []
    rows = []
    for _ in range(n_runs):
        squad = build_player_squad(archetype)
        rows.append(step_grid_battle(squad, enemies, grid, rng, s_map, g_hooks))

    win_rate = sum(1 for r in rows if r["win"]) / n_runs
    avg_turns = statistics.mean(r["turns"] for r in rows)
    avg_p_surv = statistics.mean(r["p_surv"] for r in rows)
    se = (win_rate * (1 - win_rate) / n_runs) ** 0.5
    return {
        "experiment": name, "archetype": archetype, "tier": tier, "n_runs": n_runs,
        "win_rate_pct": round(win_rate * 100, 1), "moe_95_pct": round(1.96 * se * 100, 1),
        "avg_turns": round(avg_turns, 2), "avg_p_surv": round(avg_p_surv, 2),
    }
