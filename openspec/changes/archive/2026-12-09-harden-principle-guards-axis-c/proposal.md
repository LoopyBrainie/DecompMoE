## Why

`reviews` 审计 `A-2` 桶唯一未闭合条目 **C-5**（`.audit/reviews/lists/opsx-changes.md` A-2 桶；
来源 `.audit/reviews/2026-10-03-spec-math-and-tdd-review.md:271`）：
`wayfinder` req-18 要求 `H_kv`、`d_k`、`d_c` MUST be pinned by tests，但现行测试只在**单一 `MVPConfig()` 点**
上核对闭式数值（`tests/test_config.py` 无任何 `pytest.mark.parametrize`），
`d_c` / `H_kv` / `d_k` 的**缩放律**（如 `FLOPs_Routing^(l) = 4·d_c·H_kv·d_k + 2·N_e·d_c`）没有族式验证——
单一配置点上"恰好对上"的常量/错误公式可以逃过所有现有测试。

说明（避免误读）：req-18 字面的 "MUST be pinned by tests" 已由 `tests/test_config.py:384-398` 的
drift guard（钉死 `(H_kv, d_k, d_c) == (8, 128, 16)`）落实；C-5 剩下的缺口是该审计独立提出的
**测试类型**（参数化配置族 / 缩放律）。

在族验证落到 `compute_total_and_active` 时发现一个 **spec ↔ src 缺口**（reviewer REV-A2-03）：
`wayfinder` req-11 assumption 2 规定 true GQA（`H_kv·d_k < d_model`）时
`P_attn/layer = 2·d_model² + 2·d_model·(H_kv·d_k)` MUST 被使用，而
`src/decompmoe/config.py:_attention_params_per_layer` 恒返 `4·d_model²`（`H_kv·d_k = d_model` 的 MVP 点上碰巧正确）。
族测试若只绕开该分支就测不到 `H_kv`/`d_k` 的缩放律 → 本 change 一并按 spec 修该函数（spec 文本已正确，无需改 spec）。

## What Changes

- `tests/test_config.py` 新增参数化配置族 `_C5_FAMILY`（`pytest.mark.parametrize`，7 点：
  MVP `(16, 8, 128)` + `d_c` / `H_kv` / `d_k` 各自 halved / doubled）与独立字面量表 `_C5Point`，逐点核对：
  - 路由参数闭式 `P_router/layer = H_kv·(2·d_k·d_c + d_c)`（对 `config._router_params_per_layer`，`wayfinder` req-11）；
  - req-18 residency 闭式：`W_proj`（BF16 2 B/param）、per-head K/V workspace `H_kv·d_k·4 B`、
    四张量 `3·(H_kv·d_c·4) + d_c·4`；
  - req-19 routing FLOPs 闭式 `FLOPs_Routing^(l) = 4·d_c·H_kv·d_k + 2·N_e·d_c`；
  - req-11 assumption 2 的 `P_attn/layer = 2·d_model² + 2·d_model·(H_kv·d_k)`（对 `config._attention_params_per_layer`）；
  - `compute_total_and_active` 的 total / active 闭式（用字面量 `attn_params` 与 `p_router`）。
  - 缩放律用独立字面量表断言（`d_c` 线性、`H_kv` 线性、`d_k` 仿射差 `32_768`；`FLOPs_Routing` 对 `d_c` 线性、对 `H_kv`/`d_k` 仅投影项 `65_536` 变）。
- `src/decompmoe/config.py`：`_attention_params_per_layer` 改按 `wayfinder` req-11 assumption 2 的一般 GQA 闭式
  `2·d_model² + 2·d_model·(H_kv·d_k)`；在 `H_kv·d_k = d_model`（MVP）处精确等于 `4·d_model²`，默认配置数值不变；
  true GQA 分支此前缺失（reviewer REV-A2-03）。
- `tests/test_config.py` L76/L78/L271：3 条 pre-existing `ty` 诊断加 `# ty: ignore[...]` 注释（无行为变化，见 design Decision 6）。

## Capabilities

### New Capabilities

（无）

### Modified Capabilities

（无）

> **Note**: 本 change 不改任何 spec Requirement 文本（`wayfinder` / `decompmoe-skeleton` / `governance` 三份 spec 的
> Requirement 均不变，`skip_specs: true`）。依据：现行 spec 已有全部闭式（`openspec/specs/wayfinder/spec.md:422`
> req-18、`:453` req-19、`:276` req-11），且全树无任何 MUST 要求"参数化配置族 / 缩放律测试"——新增 spec 条款会是发明需求。

## Impact

- **Affected code**：`src/decompmoe/config.py`（`_attention_params_per_layer` 一个函数体 + docstring）；
  `tests/test_config.py`（新增 C-5 族测试 + 3 处 `# ty: ignore` 注释）；`openspec/specs/` 0 处；`CLAUDE.md` 0 处；`scripts/` 0 处
- **Affected invariants**：`H_kv·d_k = d_model` 的 MVP 配置下 `_attention_params_per_layer` 数值不变（`4_194_304`）；
  `compute_total_and_active(MVPConfig())` 仍为 `(452_329_984, 100_008_448)`
- **Evidence**：audit 条目 C-5（`.audit/reviews/lists/opsx-changes.md` A-2 桶）；
  `openspec/specs/wayfinder/spec.md:422`（req-18）、`:453`（req-19 routing FLOPs 闭式）、`:276`（req-11 参数闭式）、`:272`（assumption 2）
- **Risk**：new `_attention_params_per_layer` 对 `H_kv·d_k > d_model`（spec 未定义的域）也套用一般闭式；
  族里 `H_kv-doubled` / `d_k-doubled` 正是该域点，按同一闭式断言（见 design Decision 7）