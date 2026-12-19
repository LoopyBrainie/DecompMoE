# Design

## Context

见 proposal.md — Why。补充现状：

- `tests/test_config.py` 已有 9 个测试，全部围绕单个 `MVPConfig()`；`grep -n parametrize tests/test_config.py` 无命中。
- `src/decompmoe/config.py` 提供：`MVPConfig`（frozen dataclass）、`_router_params_per_layer(cfg)`、
  `compute_total_and_active(cfg)`、`flops_per_token(cfg, arch)`、`_attention_params_per_layer(cfg)`。
- `wayfinder` req-18 (`openspec/specs/wayfinder/spec.md:422`)：`W_proj = H_kv·(2·d_k·d_c) + H_kv·d_c`、
  workspace `H_kv·d_k·4 B`、四张量 `3·(H_kv·d_c·4) + d_c·4`，且 `H_kv` / `d_k` / `d_c` MUST be pinned by tests。
- `wayfinder` req-19 (`:453`)：`FLOPs_Routing^(l) = 4·d_c·H_kv·d_k + 2·N_e·d_c`。
- `wayfinder` req-11 (`:272` assumption 2)：`H_kv·d_k = 8·128 = 1024 = d_model` → attention 参数退化为 `4·d_model²`；
  若 true GQA（`H_kv·d_k < d_model`）则 **MUST** 用 `2·d_model² + 2·d_model·(H_kv·d_k)`。
  现状：`_attention_params_per_layer` 恒返 `4·d_model²` —— true GQA 分支缺失（本 change 修，见 Decision 4）。

## Goals / Non-Goals

**Goals:**
- 用 `pytest.mark.parametrize` 在 7 个 `(d_c, H_kv, d_k)` 配置点上核对上述闭式，使 `d_c` / `H_kv` / `d_k`
  的缩放律有族式守护（单点巧合被族点打掉）。
- 修 `_attention_params_per_layer` 的 true-GQA MUST 分支（否则族测试的 `H_kv`/`d_k` 变点测不了 total/active）。

**Non-Goals:**
- 不改 spec 文本（spec 的闭式与 MUST 均正确）。
- 不改 `MVPConfig` 默认值（`(H_kv, d_k, d_c) = (8, 128, 16)` 保持 frozen）。

## Decisions

### Decision 1: change 形态 = 族测试 + 1 处 src 修复，`skip_specs: true`

**Choice**：`tests/test_config.py` 新增族测试；`src/decompmoe/config.py` 只改 `_attention_params_per_layer` 一个函数体；无 delta spec。

**Rationale**：C-5 是「缺失的测试类型」，spec 已有全部闭式与 req-18 pin 义务，全树无 MUST 要求"配置族 / 缩放律测试"（`grep` 无命中）；
`CLAUDE.md` §7 禁止扩 spec 覆盖面 → `skip_specs: true`。`reviews/lists/README.md:35` 判据「tests 缺守卫且牵动 spec 措辞或数值闭式 → 清单 A · opsx」→
走 `/opsx` 流程。reviewer REV-A2-03 指出 `_attention_params_per_layer` 的 true-GQA 分支缺失（spec 已声明 MUST），
若不修，族测试的 `H_kv` / `d_k` 变点永远测不到 `compute_total_and_active` → 在本 change 一并修（`src` 与 `tests` 同属本轮 C-5 闭环）。

**Alternatives considered**：另立 change 修 `_attention_params_per_layer` —— 拒绝（会留本 change 的 total/active 族验证残缺、
且下一轮又要 3 天循环）；只记录不修 —— 拒绝（loop.md Step 6 不得以「已记录」结案）。

### Decision 2: 族域 = 7 点，每变量独立 halved / doubled；total/active 用一般 GQA attention 公式

**Choice**：`_C5_FAMILY` 7 点：MVP `(16, 8, 128)`、`d_c` ∈ {8, 32}、`H_kv` ∈ {4, 16}、`d_k` ∈ {64, 256}（每次只动一个变量）。
`P_attn/layer` 按一般 GQA 闭式 `2·d_model² + 2·d_model·(H_kv·d_k)`（`H_kv·d_k = d_model` 时 = `4·d_model²`）。

**Rationale**：C-5 点名三变量的**缩放律**；独立变每个变量才能把「线性/仿射」与常数项分开。
修完 `_attention_params_per_layer` 后 full family 全部可断言（`H_kv-doubled` / `d_k-doubled` 的 `H_kv·d_k = 2048 > d_model`：
spec 未定义该域，但一般 GQA 闭式 `2·d_model² + 2·d_model·d_kv` 亦给出物理上自洽的 projection 计数 → 按同一闭式断言，见 Decision 7）。

**Alternatives considered**：只测保持 `H_kv·d_k = d_model` 子族 —— 拒绝（`H_kv` / `d_k` 各自缩放律测不到，reviewer REV-A2-04 也指此）。

### Decision 3: 断言用「独立字面量表」对账（非自证 tautology）

**Choice**：每族点一个 `_C5Point`（frozen dataclass）装手算 spec 字面量：
`p_router` / `w_proj_bf16` / `workspace` / `four_tensors` / `flops_routing` / `attn_params`。
断言「实现/闭式 == 字面量」（整数 bare `==`，附 `actual=…`）；缩放律断言也对照字面量：
`P_router`：`d_c` 双倍 → `65_792 = 2·32_896`；`H_kv` 双倍 → `65_792`；`d_k` 双倍 → 差 `32_768 = 2·H_kv·d_c·d_k`。
`FLOPs_Routing`：`d_c` 双倍 → `132_096 = 2·66_048`；`H_kv`/`d_k` 双倍 → 只投影项 `65_536` 变（→ `131_584`）。

**Rationale**：reviewer REV-A2-01 与 REV-A2-02 指出旧写法是自证 tautology（两边同源表达式，或两边同乘 2）。
独立字面量使「公式在 MVP 点上巧合」或「硬编码常量」的突变会在非 MVP 点报红（已实测：mutate `_router_params_per_layer`
去掉 `+cfg.d_c` → 族测试 21 failed；mutate `_attention_params_per_layer` 回 `4·d_model²` → 8 failed）。
整数闭式用 bare `==`（`CLAUDE.md` §6 第 8 条），不写 approx。

**Alternatives considered**：只余 `pytest.approx` 容差 —— 拒绝（整数闭式应精确）；只断言"与 MVP 比例" —— 拒绝（比例在常数项存在时不是线性，需字面量）。

### Decision 4: 修 `_attention_params_per_layer` 的 true-GQA 分支（spec req-11 assumption 2）

**Choice**：`d_kv = cfg.H_kv * cfg.d_k; return 2 * d_model² + 2 * d_model * d_kv`（`H_kv·d_k = d_model` 时等于 `4·d_model²`）。

**Rationale**：spec req-11 assumption 2 明文 `true GQA (H_kv·d_k < d_model)` 时 MUST 用该式；原实现恒 `4·d_model²`。
改写后 MVP 默认配置的值精确不变（`4_194_304`），`compute_total_and_active(MVPConfig())` 仍 `(452_329_984, 100_008_448)`；
`H_kv·d_k < d_model` 的族点（`(16,4,128)`、`(16,8,64)`，`d_kv=512`）得 `3_145_728`。

**Alternatives considered**：条件分支 `if d_kv == d_model: 4·d_model² else 一般式` —— 数值等价（一般式在 `d_kv=d_model` 处精确等于 `4·d_model²`），
直接写一般式更简（无死分支）；reviewer 建议的等价两分支写法未采纳只是风格取舍。

### Decision 5: 顺带清 3 条 pre-existing `ty` 诊断（注释级，无行为变化）

**Choice**：`tests/test_config.py` L76/L78（`cfg.d_model = 2048` / `cfg.N_e = 32` 是 frozen dataclass 的预期
`FrozenInstanceError` 测试，ty 报 `invalid-assignment`）与 L271（AST 节点 `node.lineno` 报 `missing-attribute`）
各加一条 `# ty: ignore[...]` 注释。

**Rationale**：HEAD 已存在（非本 change 引入）；`ty` 只认 `# ty: ignore[...]`（不认 `# type: ignore`）；
加后 `uv run ty check tests/test_config.py` → All checks passed；行为不变。与上一轮 `tests/test_metrics.py:639` 同处置。

**Alternatives considered**：保留只报告 —— 同文件本轮已被编辑，且上一轮有同型先例。

### Decision 6: `_C5Point` 字面量手算 + 用 `python3` 复核

**Choice**：`_C5Point` 的每个字面量手算后用 `python3` 独立复算核对（`emb 32_768_000`、`expert 6_291_456`），
不把实现输出贴成期望值。

**Rationale**：字面量独立性是 REV-A2-01 与 REV-A2-02 的核心；用实现输出反填期望会回到 tautology。

### Decision 7: `H_kv·d_k > d_model` 的域（`H_kv-doubled` / `d_k-doubled` 点）

**Choice**：spec req-11 assumption 2 只定义 `H_kv·d_k < d_model` 的 true GQA 分支；`> d_model` 未定义。
本 change 的一般 GQA 闭式对 `d_kv = 2048` 亦给出 `6_291_456` 并被族测试断言（`attn_params` 字面量）。

**Rationale**：一般式 `2·d_model² + 2·d_model·d_kv` 是从 projection 计数（Q、O 各 `d_model²`，K、V 各 `d_model·d_kv`）直接推出的，
对任意 `d_kv` 成立；`d_kv = d_model` 时精确还原 `4·d_model²`（MVP 无变化）。若 reviewer 认为该域不应断言，可后续收窄族点。

**Alternatives considered**：`H_kv-doubled` / `d_k-doubled` 点不走 total/active 断言 —— 拒绝（`d_kv` 缩放律恰是 C-5 要的）。

## Risks / Trade-offs

- [族测试对常量的"巧合"仍可能不足] → 每变量 halved/doubled + 独立字面量；已实测 mutation（两次反向自检）。
- [改动 `src` 可能影响其它测试] → `uv run pytest` 全量 807 passed, 1 skipped（此前 798 passed）；MVP 处数值不变。
- [lint_no_baseline_counts 抓 CJK 计数] → 本目录制品文字避免无基线计数（已过 `lint_no_baseline_counts`）。
- [reviewer REV-A2-05：wayfinder ticket `~65.5K` / `50.4M` 口径与 spec 冲突] → 非本 change 引入，按用户 10:04 补充约束只记录不修（见 run 记录）。

## Open Questions

（无）