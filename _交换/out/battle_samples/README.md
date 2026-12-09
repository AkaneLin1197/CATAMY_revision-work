# 四场战斗示例（供挑选做战斗示例）

> 2026-12-10 · Hy4 ｜ 全部为**单场**战斗，非矩阵、不取平均；种子统一 `20261208`。
> 配置固定：`one_d` 八格 / 聪明 AI / 4 名玩家老兵 vs 5 名对应族裔敌人。判定与随机流未动。

## 四场一览

| 目录 | 对手 | 结局 | 胜方 | 回合 | 玩家存活 | 战损% | 事件数 |
|---|---|---|---|---|---|---|---|
| [isa/](isa/) | 伊萨（3 武士 + 步弓手 + 红巫师） | 全歼 | 玩家 | 8 | 见 md | 见索引 | 152 |
| [ankoer/](ankoer/) | 安可尔（3 突击兵 + 射手 + 医疗兵） | 撤退 | 敌方 | 6 | 见 md | 见索引 | 164 |
| [xile/](xile/) | 西勒（3 游击队员 + 射手 + 指挥官） | 全歼 | 玩家 | 10 | 见 md | 见索引 | 189 |
| [duole/](duole/) | 铎勒（5 正规军） | 全歼 | 玩家 | 9 | 见 md | 见索引 | 207 |

> 精确数值见 [index.json](index.json)（含 win/rounds/survivors/loss/events）。

## 每场目录内容

- `battle_0.md`：**作者复审主对象**，按回合分节，含状态快照、先攻序列、每次掷骰的修正分解、伤害每步结算、中文状态/倒下说法、名称编号。
- `battle_0.replay.json`：回放器输入（初始单位 + 事件序列）。
- `battle_0.jsonl`：逐行事件，便于 grep/diff 核对。
- `battle_0.html`：**单文件回放器，双击即开**（内嵌 JSON + 纯 JS、无外链），可逐回合前后翻、点事件跳转、看逐格射程高亮。

## 怎么跑出来

脚本：`rev_tmp/wsim/export_battle_samples.py`
```
cd rev_tmp/wsim
"C:/Users/huawei/.dsh/dsh-runtimes/dsh-next-primary-runtime/dependencies/python/python.exe" export_battle_samples.py
```
每场：建 `EventBus` → 挂 `TraceSubscriber` → `Battle(...).run()` → 写三视图 → `obs.render_html` 合成单文件 HTML。
字段 `reach={n,min,extend}` 已随 `decision`/`roll` 事件写入，回放器据此逐格高亮射程。

## 说明

四场都来自同一固定种子，胜率层面的代表性以 `baseline.BASE` 为准；这里只提供**可看、可回放的单场样本**，
请按叙事/审核需要挑一份（例如想展示「惨胜」选西勒 10 回合，想展示「不利战例」选安可尔撤退）。
挑定后若要我把它扩成正式示例（配文字说明、对齐正文数值），给一句指令即可。
