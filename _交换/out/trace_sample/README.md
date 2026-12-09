# 留痕样例：一场典型战斗（M3 trace 三视图）

## 这场是什么配置

- **场景**：`one_d` 八格（基准路径，非六角格）
- **双方**：4 名玩家老兵（掷弹兵 / 猎骑兵 / 战斗工兵 / 医疗兵） vs 5 名安可尔叛军（3 突击兵 + 1 射手 + 1 医疗兵）
- **AI**：聪明（`smart`）
- **种子**：`20261208`，**只跑 1 场**（不是矩阵、不取平均）
- **单场结果**：玩家撤退；6 回合；敌方阵亡 2、逃离 3；玩家濒死 1、昏迷 2；事件 153 条

## 怎么跑出来的

导出脚本（不入库）：`rev_tmp/wsim/export_trace_sample.py`

```
cd rev_tmp/wsim
"C:/Users/huawei/.dsh/dsh-runtimes/dsh-next-primary-runtime/dependencies/python/python.exe" export_trace_sample.py
```

脚本做三件事：建 `EventBus` → 给 `core.Battle(..., bus=bus)` 挂 `TraceSubscriber` → `run()` 后写三份视图。
等价的 CLI 路径：`run.py --scenario scenarios/<配置>.yaml --n 1 --seed 20261208 --trace`（产物落 `results/<name>_trace/`）。

## 三份文件

| 文件 | 用途 | 内容 |
|---|---|---|
| `battle_0.md` | **作者复审主对象** | 按回合分节；每回合列出移动、决策、掷骰（骰值+加值+目标+结果+修正分解）、伤害（`raw → crit → flat → armor → final`）、状态、倒下/救回；开头有编制摘要、结尾有结局摘要 |
| `battle_0.replay.json` | 回放器 | `{scenario, seed, initial_units, meta, events[]}`；按 `seq` 重放，不重算骰子 |
| `battle_0.jsonl` | 机器核对 | 逐行 JSON 事件，可 grep / diff；字段与 md 完全同源 |

## 这一版补了什么（作者复审五处卡点）

1. **同名单位编号**：安可尔突击兵 ×3 显示为 `#1/#2/#3`，开局编制、先攻序列、每次行动的 `who/vs` 都带编号；`jsonl` 事件里同步带 `label` 字段。编号按构建顺序固定，不随战斗变化。
2. **先攻顺序**：每回合开头明写「先攻顺序：A → B → …」，来自引擎新发的 `initiative_order` 事件（在先攻掷骰后、第一个行动前发出，不消耗 rng）。
3. **倒下说法中文化**：`down=1/3` 不再直摊给读者，改为「濒死（可挣扎，未死亡）」「死亡」；快照表中用「正常/濒死/昏迷/死亡」。
4. **状态中文化**：`suppressed` → 「被压制（suppressed）」，`comatose` → 「昏迷（comatose）」等；括注保留内部名便于对照 jsonl。
5. **回合开始状态快照**：每回合开头一张表，列出各单位编号、阵营、位置、生命（含 down 说法）、当前状态——作者可据此判断「她为什么往左走」。

> 以上只改事件字段与渲染，**未改判定、未改随机流**：八格回归（种子序列 20261208+i × 500 场 × 3 次）仍逐项零偏差。事件数由 153 增至 164（每回合多 1 条 `turn_snapshot` + 1 条 `initiative_order`）。

## 口径提醒

- `roll` 事件的 `mods` 只记**修正项**（射程 / 掩体 / 贴脸 / 士气 / 闪避 / 技能）；武器基础精准含在 `bonus` 里。
- `result` 取自真实判定结果（含三型掩体 96–100 的特殊 miss）；`total` 是展示用重算值，大成功/大失败按骰值口径。回放只读事件、不重算。
- 快照表里死亡单位若仍挂压制会照实显示——这是事件原样，未做清理。
