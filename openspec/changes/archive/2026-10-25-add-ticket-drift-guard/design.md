# Design

## Context

见 `proposal.md` — Why。此处只记录塑造方案的实测事实：

1. **关联键的两半都已在机器可读的位置**（实测于 `HEAD eda3d4e`）：spec 侧，三个能力的 Requirement 顶层 `**Source:**` 字段共 48 条 backtick 包裹的 ticket 反链（wayfinder 43、decompmoe-skeleton 4、governance 1），覆盖 23 张 ticket 中的 21 张；ticket 侧，26 处 `(historical, ...)` 标注各自声明了取代来源。
2. **既有 tokenizer 可复用**：`scripts/lint_no_source_field_drift.py` 已解析 `**Source:**` 行、做 backtick 原子切分并强制主反链居首；`scripts/lint_ticket_annotation_form.py` 已解析 ticket 侧标注并识别 change slug。两侧的抽取逻辑都已存在。
3. **审计点名的漂移族在当前树上已被标注**：`A1-1` 的 `θ_Voronoi≈52°`、`A3-2` 的 `δ_g` 门控与 `g_i(C_t)` 加权、`A4-1` 与 `A5-3` 的 `β_0 ≈ 1.0`、`A6a-2` 的 `1/128` 阈值与权重克隆步、`A6b-1` 的「四阶段」框架、`A6b-2` 的 `N_e = 64` 实例化，均已带 `(historical, ...)` 标注。⇒ **审计的「已知正例」已被自己消解**，门禁不能拿它们当活体正例。
4. **标注的位置不固定**：`A5-3` 的标注与被取代值**同行**（表格单元格内），`A1-1` 的标注在被取代值的**下一行**（`>` 引用块）。⇒ 豁免判定必须按**块**（同一 bullet / 段落 / 表格行的连续行）而非按行。
5. **现存未标注的漂移不止数值类**：`A4-1` 等 ticket 仍写「A6b-1 (4 阶段)」而 spec 侧是五阶段。这类是**措辞/计数类**漂移，不在「量词 + 数值」规则的覆盖范围内 ⇒ 门禁的作用域必须诚实声明，不得让读者以为已覆盖全部漂移。

## Goals / Non-Goals

**Goals:**

- 把「ticket 值与 spec 冲突」从人工检查变成机械判定，且判定依据写在 spec 里而不是只活在代码里。
- 让门禁**能红**：给出至少一个当场可复现的违规样本（合成 fixture），并披露现场普查的判定面。
- 不改动任何既有 Requirement 语义，不改 `src/**` / `tests/**` 的既有断言。

**Non-Goals:**

- 不覆盖措辞类 / 交叉引用类漂移（例：「A6b-1 (4 阶段)」）。这类漂移仍由 `req-gov-4` 的周期监控义务承担。
- 不维护任何文件级豁免登记表。
- 不改 `wayfinder/map.md`（不在 ticket 目录，且其计数类漂移属审计台账范围）。
- 不动 `openspec/changes/archive/**`。

## Decisions

### D1 · 关联键取双向：Source 血缘 + 标注取代

**选择**：键有两个来源——(a) Requirement 的 `**Source:**` 反链（血缘绑定，主反链为首项）；(b) ticket 内标注声明的 `superseded by spec req-N ... (#req-N)`（取代绑定）。

**理由**：只用 (a) 会漏掉 `A1-1` 的 `52°` 这类——`A1-1` 的血缘绑定指向 `req-2`，而它的陈旧值被 `req-11` 取代，标注里写的是 `req-11`；只用 (b) 会漏掉「从未标注过」的漂移——而那正是要抓的。

**备选**：只用 (a) → 漏取代型漂移；只用 (b) → 漏未标注型漂移（正是目标）。

### D2 · 比较规则用「值集成员」判定，不用「唯一值」判定

**选择**：ticket 站点值 `v_T` 与 Requirement 对该量词的值集 `V_R(q)` 比较：`v_T ∉ V_R(q)` ⇒ 漂移；`V_R(q) = ∅` ⇒ 不可比。

**理由**：`req-11` 同时给出 `θ_Voronoi(16,16) ≈ 67.24°` 与 `θ_Voronoi(64,16) ≈ 58.47°`——若按「量词唯一值」判定，`θ_Voronoi` 永远不可比，规则形同虚设；按值集判定，`52° ∉ {67.24, 58.47, …}` ⇒ 仍能报出。**保守方向**：Requirement 声明的值越多，越不容易误报，漏报风险上升——这个方向与仓内「宁可多报一条待分诊」的一贯立场一致。

### D3 · 等价 = 4 位有效数字

**选择**：两个数值按 4 位有效数字相等即等价。

**理由**：仓内既有约定（`req-7` 的 `σ'(−3.5)` Scenario 声明「narrative precision is 4 sig figs to align with `β_0 ≈ 1.035`」）。用它，`β_0 ≈ 1.035`（ticket）对 `1.035060`（spec）判等价，而 `β_0 ≈ 1.0` 对 `1.035060` 判不等价——正好把审计点名的两族分开。

### D4 · 词表写在 spec 里

**选择**：词表写在 `req-gov-17` 正文，代码只执行。

**理由**：`scripts/lint_no_baseline_counts.py` 的 docstring 立场——「判据只活在代码里的门禁，是没人能预测的门禁，也是第一个被关掉的门禁」。扩词表 = 改 spec，不是改代码。

### D5 · 豁免按块判定

**选择**：站点的豁免判定以**块**为单位（同一 bullet / 段落 / 表格行的连续非空行），而非单行。

**理由**：`A1-1` 的 52° 站点与其标注分处两行（见 Context 第 4 条）。按行判定会把已正确标注的站点误报为漂移。

### D6 · 门禁形态：库 + 门禁 + 两组测试

| 件 | 路径 | 职责 |
|---|---|---|
| 库 | `scripts/ticket_drift.py` | 键抽取、量词-值抽取、比较、普查统计、摘要 |
| 门禁 | `scripts/lint_ticket_drift.py` | 扫描 ticket + spec Requirement 正文；违规 exit 非零；摘要披露判定面 |
| 测试 | `tests/test_ticket_drift.py` | 库级单元测试 |
| 测试 | `tests/test_lint_ticket_drift.py` | 门禁级：违规路径 exit 1、干净树 exit 0、合成 fixture 正例、变异测试 |

**理由**：与仓内既有 lint 的形态一致（`pointer_scan.py` + `lint_pointer_detector.py`、`lint_no_line_pointers.py`）。库与门禁分离，使门禁只做编排、判据集中在库内可被直接单测。

### D7 · 已知正例用合成 fixture，不用现存 ticket

**选择**：门禁自带的「能红」证据是一组合成 fixture（一张 ticket + 一个 Requirement，值互相矛盾），而不是仓内某张现存 ticket。

**理由**：Context 第 3 条——审计点名的漂移族在当前树上已全部被标注，拿它们当活体正例需要先撤销标注（改动 ticket 语义），不可接受。合成 fixture 让「门禁能红」这件事**当场可复现**，且不依赖语料的当前状态。

**先例**：`scripts/lint_pointer_detector.py` 的「detector still finds the blind-spot form on synthetic input」检查同款立场。

### D8 · 普查计数必须披露；普查为空不阻塞发布，但摘要必须写明

**选择**：摘要同时给出「判定面」（有多少 (ticket, Requirement, 量词) 比较对被检查）与「违规数」。现场判定面为 0 时，摘要写明 0 并注明「现场无可比较对」，门禁仍以合成 fixture 为其「能红」证据。

**理由**：`req-gov-17` 第 8 条要求的就是这件事（零违规不得读作覆盖）。门禁的价值是**未来回归守卫**（任何新增的陈旧值都会被抓住），它的「能红」证据由合成 fixture 提供，两者分工清楚。

### D9 · 门禁的发布门槛由普查结果决定（预先写死）

- 普查**空**（0 个比较对）⇒ 按 D8 发布阻塞式门禁，摘要披露 0 判定面；**不**因此降级。（本节两个阈值由 change `2026-10-25-add-ticket-drift-guard` 的 D9 定稿，是设计常量而非随语料漂移的测量值。）
- 普查**非空但真违规占比 < 70%** ⇒ **不发布阻塞式门禁**：改为普查式（报告计数、exit 0），并把「值比较在当前语料上不可靠」写进 `req-gov-17` 的已知限制。理由：仓内对「把判断编码成红灯」有一贯拒斥（`lint_ticket_annotation_form.py` 刻意不断言 EXISTENCE）。
- 词表在普查后若明显过窄（比较对极少且全为不可比）⇒ 归档前以 **spec delta** 增补词表，**不靠代码绕过**（D4）。

## Risks / Trade-offs

- **[现场可能零违规 ⇒ 门禁看似空转]** → D7 的合成 fixture + D8 的摘要披露；门禁在「任何新增陈旧值」上会红，可当场用 fixture 证明。
- **[散文数字、枚举、范围被误判]** → D2 的保守方向 + 第 3 条的不可比规则（范围/不等式/枚举/异单位一律不按裸数比较）+ D5 的块级豁免。
- **[4 位有效数字可能抹平边界差异]**（如 `1.035` 与 `1.0355`）→ 接受：该容差正是仓内叙述精度约定本身；本门禁的职责是抓**换代级**的错值（`1.0` vs `1.035`），不是抓第 5 位小数的抖动。
- **[键覆盖不全]**（`WF-1.md` / `WF-2.md` 无 requirement 归属）→ 摘要列出 unbound ticket，不静默跳过。
- **[新 lint 误伤既有 ticket]** → 先跑普查模式并逐条人工确认，再开阻塞；普查期产生的标注补齐按 D9 的处置执行。
- **[归档吞 anchor]** → `req-gov-10` 流程：写账本 → 归档 → 比对 → 手术式补回 → 复测；**严禁重跑 archive**。
- **[本 change 会改 ticket 文本]** → 故必须**串行**在 `2026-10-25-audit-reverification-ledger-and-ud-bucket-closure` 之后执行：ticket 文本一变，那份台账里 ticket 类条目的实测输入即失效。

## Migration Plan

1. 先以普查模式在全树上跑（exit 0，只出计数与候选清单）；
2. 逐条人工判定候选是真漂移还是误报，据此定 D9 的门槛；
3. 按 D9 决定发布阻塞式门禁还是普查式；
4. 对真漂移站点补 `(historical, ...)` 标注（`req-gov-2` 规范形式），复跑门禁与 `lint_ticket_annotation_form`；
5. 开阻塞式门禁，提交，归档（走 anchor 账本流程）。

回滚：删除本 change 目录即可；因它带 governance delta，回滚须同时把 `req-gov-17` 从 live spec 移除——故**先归档后删除比直接删除安全**。

**新 Requirement 的 anchor 走同一条账本流程，但方向相反**：`openspec` 的 delta 解析器把 `## ADDED Requirements` 段内首个 `### Requirement:` 标题**之前**的文本当作 preamble，归档不携带它，且 `openspec validate --strict` 把它判为错误（strict 下 warning 致命）。故本 change 的 delta **故意不带** `<a id="req-gov-17"></a>` —— 归档后新 Requirement 必然落在无 anchor 状态，由归档后的手术式步骤补入；账本的 `--expect-new req-gov-17` 使这一缺失**可被检出**（`--verify` 报 `NEVER-ADDED`），而不与「anchor 正常落下」混淆。归档流程：先 `uv run python scripts/run_gates.py anchor-ledger --write <file> --expect-new req-gov-17 --change <name>`，归档后 `--verify` 比对，差异则从 `git cat-file blob` 手术式补回并复测，**严禁重跑 archive**。

## Open Questions

无。词表初值、豁免面、发布门槛、已知正例形态均已在 Decisions 中定死；普查结果只影响「是否发布阻塞式门禁」这一项，而该项的判据已预先写死（D9），不需要新的裁决。
