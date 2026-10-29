# 普查与发布判定（change `2026-10-25-add-ticket-drift-guard`）

- 测量点：`HEAD eda3d4e`（分支 `dev`）。
- 判定规则：`design.md` D9（**在普查之前写死的常量**，不是随语料漂移的测量值）。
- 复算命令：
  ```bash
  python3 scripts/lint_ticket_drift.py            # 普查式，exit 0
  python3 scripts/lint_ticket_drift.py --json     # 机器可读摘要
  python3 scripts/lint_ticket_drift.py --fixture  # 合成 fixture 自检
  ```

## 1. 普查计数

| 项 | 值 |
|---|---|
| 词表规模（来自 live spec 的 req-gov-17 正文） | 27 token |
| 判定面（ticket × Requirement × 量词 的比较对） | 57 |
| 站点总数 | 82 |
| 被豁免站点 | 15 |
| 不可比站点 | 10 |
| **候选违规** | **10** |
| unbound ticket | 1（`wayfinder/tickets/WF-2.md`） |

**判定面非零**，因此 D9 的第一条（普查空 → 仍发布阻塞式）不适用，进入第二条。

> **口径修订（与初稿的差异及其原因）**：初稿记录 108 站点 / 78 判定面 / 8 候选，是解析器尚未修好时的读数。修复后有两处变化：
> ① **Requirement 的 anchor 归属**：本仓两种 anchor 排布并存——`wayfinder/spec.md` 把 `<a id="req-N"></a>` 放在 `### Requirement:` 标题**之前**，`governance/spec.md` 放在**之后**。初稿只认后者，导致 36 个 Requirement 失锚、ticket 绑到了错误的 Requirement 上（如 A1-1 的 `N_e=64` 曾被比到 `{16}`，而正确绑定的 req-11 的 `N_e` 值集是 `{16, 64}`）。
> ② **正文内的子锚点**：`req-20-mci`（表格行内）与 `req-20-source`（Source 字段上方）是 req-20 **正文内的分区锚点**，初稿让它们覆盖了 req-20 自身的 anchor，使 req-20 整体失锚。
> ③ **连接符语义**：`S^{d_c-1}`、`N_e-1` 这类**指数**曾被读成 `d_c = 1` / `N_e = 1` 的赋值，产生 26 条伪配对；现已把裸减号排除出连接符集（箭头保留，因为它承载 ramp 语义）。

## 2. 逐条人工裁定（10 条候选）

| # | ticket:line | 量词 | ticket 值 | 绑定 Requirement 的值集 | 裁定 | 理由 |
|---|---|---|---|---|---|---|
| 1 | `A1-1.md:93` | `d_model` | 2048 | {1024, 452329984} | **真违规** | 该行陈述「原 spec：d_model=2048, N_e=64, Total 1.076B, Active 33.62M」，即与现行 req-11（`d_model = 1024`）矛盾，却**没有** `(historical, ...)` 标注 → 按 req-gov-17 的字面要求，它应补标注。 |
| 2 | `A4-2.md:58` | `p_i` | 0 | {1.0} | 误报 | 该行写「只在 Top-k 上 softmax，其他 i 的 p_i = 0」——`p_i = 0` 说的是**未选中**专家，与 req-8 的 `p_i = 1.0`（选中者）不是同一命题；规则不区分语境，把两个 case 当成同一量词的两个取值。 |
| 3 | `A5-3.md:56` | `d_model` | 2048 | {1024, 452329984} | **真违规** | 该行写「**vs 原 spec (d_model=2048, N_e=64, Total ~1.076B)**：缩小到 4070 可跑规模」——历史对照值与现行 req-11（`d_model = 1024`）矛盾且无标注 → 应补标注。 |
| 4 | `A5-3.md:104` | `d_model` | 2048 | {1024, 452329984} | 误报 | 该行写「**更大规模**：d_model=2048, N_e=64, L=24+（需要多卡）」——描述的是**另一种规模**的备选配置，不是 MVP 声明。 |
| 5 | `A5-3.md:104` | `L` | 24 | {4} | 误报 | 同 #4，同一行、同一语境。 |
| 6 | `A8-1.md:101` | `N_e` | 256 | {16, 64, 8} | 误报 | 该行是表格行「细粒度 (N_e=256)」——描述**细粒度变体**。 |
| 7 | `A8-1.md:110` | `k` | 1 | {2} | 误报 | 该行写「**Switch Transformer (Top-1)**：k=1 极端 sparse，spec 复杂，留 Future Work」——描述的是**另一种架构**，且该行自带「留 Future Work」的语境。 |
| 8 | `A8-1.md:123` | `d_model` | 2048 | {1024, 452329984} | 误报 | 更大规模语境，同 #4。 |
| 9 | `WF-1.md:56` | `d_k` | 128 | {8} | 误报 | 该行写「C 提取 ≈ 65.5 K FLOPs/token at `H_kv=8, d_k=128, d_c=16`」——FLOPs 核算语句里的**另一套配置**，与 req-18 的 `d_k = 8` 不是同一断言。 |
| 10 | `WF-1.md:56` | `d_c` | 16 | {8} | 误报 | 同 #9，同一行。 |

## 3. D9 判定

- 真违规占比 = **2 / 10 = 20%**。
- D9 的门槛是「真违规占比 < 70% ⇒ **不发布阻塞式门禁**」。
- 25% < 70% ⇒ **发布普查式门禁**（报告计数与候选清单，exit 0），并把「值比较在当前语料上不可靠」写进 `req-gov-17` 的已知限制。

`scripts/lint_ticket_drift.py` 的 `MODE = "survey"` 即此判定的落地；`--strict` 保留为**未来**转阻塞式的入口，但在当前语料上不得启用（启用会使 6 条误报变成红灯，而它们不是缺陷）。

## 4. 误报的机制（限制文本的依据）

10 条候选里 8 条误报，**全部**来自同一个机制：**规则只认「量词 → 值」，不认「这个值说的是哪套配置 / 哪个 case / 哪个架构」**。语料里合法的对照陈述有四种形态：

1. **历史对照**：「原 spec：d_model=2048, N_e=64」（→ 真违规，可由标注消解）
2. **规模变体**：「更大规模：d_model=2048, N_e=64, L=24+」
3. **架构变体**：「Switch Transformer (Top-1)：k=1」
4. **case 区分**：「其他 i 的 p_i = 0」vs「选中者 p_i = 1」
5. **核算配置**：「FLOPs/token at H_kv=8, d_k=128, d_c=16」

其中 1 是**真违规**（缺标注），2/3/4 是**真陈述**（不是漂移）。规则无法区分它们，因为区分所需的语境（"原 spec" / "更大规模" / "Switch" / "其他 i"）不在 req-gov-17 声明的词表里，而词表是 spec 契约，扩它就是改 spec。

⇒ 这不是实现 bug，是**契约的作用域**问题：req-gov-17 声明的「量词 + 数值」族在散文式 ticket 上不足以唯一确定「这个数值断言的是哪套配置」。修法有两条，都超出本 change 的范围：(a) 扩词表并引入「语境限定词」（须改 spec），(b) 要求 ticket 的配置上下文用固定字段承载（须改 ticket 形态）。本轮**不绕过**这两条，直接按 D9 发布普查式门禁。

## 5. 门禁的「能红」证据

审计点名的漂移族在当前树上**已全部被标注**（`design.md` Context 第 3 条），因此不能当活体正例；门禁的「能红」证据是**合成 fixture**：

```bash
$ python3 scripts/lint_ticket_drift.py --fixture
fixture OK: the synthetic contradicting pair was reported (1 finding(s)), so the gate CAN go red
```

fixture = 一张合成 ticket（`β_0 = 1.0`）+ 一个合成 Requirement（`β_0 = 1.035060`），二者经 `**Source:**` 绑定。4 位有效数字下 `1.0 ≠ 1.035060` ⇒ 必报。

## 6. 未覆盖与如实声明

- 本次普查只覆盖「量词 + 数值」族。措辞/计数类漂移（如「A6b-1 (4 阶段)」而 spec 是五阶段）**不在**本门禁作用域内，仍由 `req-gov-4` 的周期监控义务承担。
- `wayfinder/map.md` 不在 ticket 目录内，不在扫描范围。
- `openspec/changes/archive/**` 按 req-gov-17 的 Scenario「archive copies are out of scope」不扫。
- 判定面 78 对 167 条审计台账条目不是同一个量：台账条目是「审计清单的条目」，本门禁判定面是「ticket × Requirement × 量词」的比较对。
