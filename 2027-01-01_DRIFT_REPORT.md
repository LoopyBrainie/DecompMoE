# EGM Drift Report — 2027-01-01

Target: 本次 egm-bootstrap 生成的 10 个契约文件（`openspec/` 已排除）。

## README.md

No drift detected

## docs/README.md

No drift detected

## docs/templates/README.md

No drift detected

## scripts/README.md

- Invariants「门禁发现而非枚举」条称 `lint_no_baseline_counts.py` 的文件名不匹配 `run_gates.py` 的 `SCRIPTS_DIR.glob("lint_*.py")`、因此不是门禁；实际该文件名匹配 `lint_*.py`，被 `discover_lints()` 发现（11 个 lint 之一，且 `scripts/run_gates.py:862` 引用 `lint_no_baseline_counts.main`），与 README 自身 Interface 表（约定 `GATE_CHANGE`）也矛盾。真正不以 `lint_` 开头、不匹配该 glob 的是 `census_req_citations.py`。已在核验阶段修正该句。

## src/README.md

No drift detected

## src/decompmoe/README.md

- 源码中 16 个私有实现辅助符号未在 README 逐一点名：`_attention_params_per_layer`、`_expert_params`、`_router_params_per_layer`、`_flops_dense`、`_flops_moe`、`_mean_over_leading_axes`、`_mean_over_layers`、`_lambda_at`、`_log_int`、`_dead_expert_threshold`、`_gauss_legendre`、`_adaptive_gauss_legendre`、`_betainc_regularized`、`_cap_half_area`、`_cap_area`、`_cap_radius`。其行为经公开函数与不变量间接覆盖（内部实现细节，非公开 API 漂移）。

## tests/README.md

- Side Effects「CUDA 依赖」条只列了 `test_a3_contract_alignment.py::test_voronoi_angle_runs_on_a_non_default_device` 一个 `skipif`；实际 `tests/test_ticket_drift.py:507-515` 还有条件 `skipif` 用例 `test_live_governance_spec_declares_the_same_vocabulary_as_the_code`（`_LIVE_DECLARES_VOCABULARY` 为假时跳过），README 未记录。已在核验阶段补记。

## wayfinder/README.md

- `research/` 被描述为「空目录（当前无文件）」；契约文件 `wayfinder/research/README.md` 写入后该目录已非空，表述自指失效。已在核验阶段改为「除契约 `README.md` 外无其它文件」。

## wayfinder/research/README.md

- Overview 称「当前为空目录，不含任何文件或子目录」；契约文件 `README.md` 自身即位于该目录中，表述与文件系统不符。已在核验阶段改为「除本契约文件 `README.md` 外不含任何文件或子目录」。

## wayfinder/tickets/README.md

No drift detected
