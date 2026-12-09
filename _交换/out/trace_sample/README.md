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

## 口径提醒

- `roll` 事件的 `mods` 只记**修正项**（range / cover / close / morale / evade / skill）；武器基础精准含在 `bonus` 里。
- `result` 取自真实判定结果（含三型掩体 96–100 的特殊 miss）；`total` 是展示用重算值，大成功/大失败按骰值口径。回放只读事件、不重算。
- 同名单位（如 3 个安可尔突击兵）在事件里没有个体编号，按实战中各自行动分别成行。
