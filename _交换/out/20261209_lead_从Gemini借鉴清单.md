# 从外链 Gemini 两版代码里借鉴什么（给 Hy4 / DS 的对照清单）

> 2026-12-08 · lead ｜ 对象：Gemini 给的两版 `sim_encounter.py`（六角格版 + 修正版）
> 结论先说：**结构可搬，判定不可用，技能内容全部作废。**

---

## 一、搬（结构层，值得并进 `rev_tmp/wsim/`）

| # | 结构 | 为什么搬 | 落点 |
|---|---|---|---|
| 1 | **`HexCoord`** 轴向坐标 + `distance_to` + `step_toward`（避让占用格） | 我们的 `core` 是「一维距离」抽象，走位只能前后；六角格是 02 章正式地图 | `core.py` 或新 `grid.py` |
| 2 | **`GridMap`**：`tile_cover` / `tile_hazard` / `env` | 掩体从「全局参数」变成「格子属性」，才能做「找掩体」「贴脸 vs 拉开」 | 新 `grid.py` |
| 3 | **`StatusEffect`** 统一状态对象（`dot_dmg` / `acc_mod` / `dodge_mod` / `move_mult` / `cannot_act` / `cannot_attack`） | 我们散在字段里的 suppressed/was_shot/burning 可收成一个列表，燃烧、伊钠毒雾、震撼都用得上 | `units.py` |
| 4 | **`GlobalEffectHook`**（毒雾、暴雪、天启） | 骨架里没有「全场效果」层，以后伊钠雾战必须用 | 新 `hooks.py` |
| 5 | **`SkillHook` 7 钩子 + `mods` 字典** | 我们 4 个钩子太粗；`mods` 传 `acc_bonus/target_bonus/flat_reduce/morale_bonus` 比直接改参数干净 | `skills.py` |
| 6 | **`choose_tactical_action` 决策树** | 比 ds 的 dumb/smart 细：贴身先判「打得过就拼、打不过后撤一步开火」、冲锋窗口单独判 | `ai.py` |
| 7 | `check()` 同时支持 advantage + disadvantage | 我们的只有 advantage | `core.py` |

## 二、弃（判定层，7 处偏差，一律不用）

| # | Gemini 写法 | 正文 | 影响 |
|---|---|---|---|
| 1 | `hp==0 and side!="player" and role=="regular"` 才算死 | 所有人 0 血进濒死 | 玩家 0 血无限行动（第 3 版已修，第 1 版有） |
| 2 | 士气固定第 1 档（第 1 版） | 六档 + 掉级 | 结论方向会反 |
| 3 | 远程每回合自由射击 | 装填：单发＝移动、管式整回合、弹链 3 回合停火 | 远程 DPS 偏高 |
| 4 | `dealt = dmg - armor` | 固定减伤 → 护甲减免 → 保底 1；破甲无视轻甲 1–3 | 厚皮毛/破甲全部失效 |
| 5 | 防御方近战 `def_b` 不吃士气/状态 | 士气影响所有 d% | 防御方白赚 |
| 6 | `move_speed = 4 + (brawl + physique//2)//2` | `4 + 运动等级÷2`（运动 = 体格 + 搏斗÷2） | 速度偏低 |
| 7 | 濒死挣脱 `hp=1` 后正常行动 | 转**昏迷**，持续到战斗结束 | 玩家/精锐白赚复活 |

## 三、改（Gemini 有但必须对接我们的口径）

1. **字段名**：`dying_turns` / `suppressed` / `pos_x` → 对接 `core`/`units` 的 `down`/`down_t`/`was_shot`/`dist`
2. **技能内容作废**：它写的 4 个技能里 3 个不是 07 章原文——
   - 【命运之舟】原文是「近战对抗随目标搏斗等级 ±20」，它写成「每场一次重掷取高」
   - 【底力爆发】原文只有「移动 +50%」，它加了「免反噬/抗击退/优势」
   - 【死战不退】原文后半是「友方**不会**因阵亡触发士气检定」，它写成「+15」
   - 【无尽炼狱】只对了「不杀死」，【伤残】状态没实现
3. **`on_incoming_hit_or_contest` 接口不存在**：第 2 版 `SkillHook` 基类没定义，第 3 版调用了 → 一挂技能就 `AttributeError`
4. **濒死细则缺三条**：队友急救（邻接、标准动作、医疗 ≥45）、再受伤 −1 回合、暴击直接死

## 四、给 Hy4 的落地顺序

1. **先接 `units.py` 解析器**（DS 没做完，`text/11` → 44 条；缺 `damage_dice`，红巫师 `3d4` 被读成 `3`）
2. **再搬 `StatusEffect`**（伊钠毒雾、燃烧都要用，且能替代现有的 `suppressed` 散字段）
3. **`HexCoord`/`GridMap` 看需求**：要做走位才接，不做就留一维距离（简单、回归好对）
4. **`GlobalEffectHook` 最后**，等伊钠雾战场景真正要用时再接
5. 技能层**等 07 章逐条重写后再接**，现在只留空钩子

## 五、一句话

**Gemini 的两版是「结构参考」，不是「实现参考」**——它的六角格数学、状态对象、双层钩子是好的；它的判定、技能内容、濒死处理都要重来。谁抄判定层，一定翻车。
