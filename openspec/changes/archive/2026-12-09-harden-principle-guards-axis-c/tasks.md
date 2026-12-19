# Tasks

## 1. 定位与基线

- [x] 1.1 复核 C-5 事实：`grep -n parametrize tests/test_config.py` 无命中；`tests/test_config.py` 9 个测试全部用 `MVPConfig()`；`tests/test_extraction.py:229-326` 仅有测试局部 `macs` 的 `d_c`/`d_k` 手工缩放
- [x] 1.2 复核 spec 闭式：`openspec/specs/wayfinder/spec.md:422`（req-18：`W_proj = H_kv·(2·d_k·d_c) + H_kv·d_c`、workspace `H_kv·d_k·4 B`、三常量 MUST be pinned）、`:453`（req-19：`FLOPs_Routing^(l) = 4·d_c·H_kv·d_k + 2·N_e·d_c`）、`:276`（req-11 参数闭式）
- [x] 1.3 复核 MVP 假设域：`wayfinder/spec.md:272` assumption 2 —— `H_kv·d_k = d_model` 时 `P_attn = 4·d_model²`；true GQA（`H_kv·d_k < d_model`）MUST 用 `2·d_model² + 2·d_model·(H_kv·d_k)`；`src/decompmoe/config.py:_attention_params_per_layer` 恒返 `4·d_model²`（分支缺失 → Step 6 REV-A2-03 修）

## 2. 实现（族测试）

- [x] 2.1 `tests/test_config.py` 新增 `_C5_Point`（frozen dataclass，含手算字面量 `p_router` / `w_proj_bf16` / `workspace` / `four_tensors` / `flops_routing` / `attn_params`）与 `_C5_FAMILY`：`pytest.param` 覆盖 MVP `(16, 8, 128)` 与三个变量各自 halved / doubled 共 7 点（各自 id）
- [x] 2.2 `test_router_params_scaling_law_family`（parametrized）：`config._router_params_per_layer(cfg) == pt.p_router`（独立字面量），整数 `==`，附 `actual=`
- [x] 2.3 `test_residency_closed_forms_scaling_law_family`（parametrized）：req-18 `W_proj`（对照 `pt.p_router`）、BF16 字节（`pt.w_proj_bf16`）、workspace（`pt.workspace`）、四张量（`pt.four_tensors`）
- [x] 2.4 `test_routing_flops_closed_form_family`（parametrized）：req-19 `FLOPs_Routing^(l) = 4·d_c·H_kv·d_k + 2·N_e·d_c == pt.flops_routing`
- [x] 2.5 缩放律（字面量表，Decision 3）：`P_router` 对 `d_c` / `H_kv` 线性、对 `d_k` 仿射（差 `32_768`）；`FLOPs_Routing` 对 `d_c` 线性（`66_048` → `132_096`）、对 `H_kv` / `d_k` 仅投影项 `65_536` 变
- [x] 2.0 `tests/test_config.py` L76/L78/L271：3 条 pre-existing `ty` 诊断加 `# ty: ignore[...]` 注释（`uv run ty check tests/test_config.py` → All checks passed）
- [x] 2.6 `test_attention_params_scaling_law_family`（parametrized）：`config._attention_params_per_layer(cfg) == pt.attn_params`（`2·d_model² + 2·d_model·(H_kv·d_k)` 字面量）
- [x] 2.7 `test_total_and_active_closed_form_family`（parametrized，全 7 点族）：`compute_total_and_active(cfg)` 对照字面量 `attn_params` / `p_router` + `emb=32_768_000` + `expert=6_291_456` 的 total / active 闭式
- [x] 2.8 `test_active_core_flops_is_invariant_to_routing_dims`（parametrized）：`flops_per_token(cfg, "MOE"/"DENSE") == 134_217_728`（字符串字面量）

## 3. 验证

- [x] 3.1 `uv run pytest tests/test_config.py -q` → 61 passed（含新族测试）
- [x] 3.2 反向自检（TDD）：临时把 `_router_params_per_layer` 的 `+ cfg.d_c` 去掉 → 族测试报红；临时把 `_attention_params_per_layer` 改回 `4·d_model²` → 8 failed（均复原）
- [x] 3.3 `uv run pytest -q` → 807 passed, 1 skipped
- [x] 3.4 `uv run ty check tests/test_config.py src/decompmoe/config.py` → All checks passed

## 4. 门禁与归档

- [x] 4.1 `uv run python scripts/run_gates.py --change 2026-12-09-harden-principle-guards-axis-c` → exit 0
- [x] 4.2 `openspec validate 2026-12-09-harden-principle-guards-axis-c --type change --strict` → valid

## 5. Step 6 · reviewer findings（Python-reviewer）

- [x] 5.1 REV-A2-01（MAJOR）：`FLOPs_Routing` 断言改对照独立字面量 `pt.flops_routing` + 缩放律字面量表（不再自证 tautology）
- [x] 5.2 REV-A2-02（MAJOR）：residency 断言改对照独立字面量（`w_proj_bf16` / `workspace` / `four_tensors`），删同乘 2 与纯恒等式
- [x] 5.3 REV-A2-03（MAJOR）：`src/decompmoe/config.py:_attention_params_per_layer` 实现 req-11 assumption 2 的一般 GQA 闭式 `2·d_model² + 2·d_model·(H_kv·d_k)`（MVP 处 == `4·d_model²`），total/active 族扩到全 7 点
- [x] 5.4 REV-A2-04（MINOR）：total/active 族不再依赖 `H_kv·d_k = d_model` 前提（改用一般 GQA 公式断言全族，含 true-GQA 与 `>d_model` 点）
- [x] 5.5 REV-A2-05（LOW）：既有 wayfinder ticket `~65.5K` / `50.4M` 口径 ↔ spec 冲突，非本 change 引入 → 按用户 10:04 补充约束「只处理当轮相关」只记录不修（写入 run 记录与 task 观察）

## Workflow follow-up

- 分支 `loop/2026-12-20-reviews-A-2` → commit → `--ff-only` 合并回 `dev` → `loopctl close`（bucket `reviews / A-2`，认领ID C1）
- 归档依 `/opsx-archive` + `req-gov-10` anchor-ledger 协议；`skip_specs: true`（无 spec delta）
