# DecompMoE Tests（测试套件）

## Overview

`tests/` 是 DecompMoE 的 pytest 测试套件目录，**仅包含测试代码**，没有子目录、没有 `conftest.py`、没有可直接导入的包入口；测试参数由仓库根 `pyproject.toml` 的 `[tool.pytest.ini_options]` 提供（`pythonpath = ["src"]`、`testpaths = ["tests"]`）。

当前共 43 个 `test_*.py` 文件、855 个 `test_*` 函数（含 `parametrize` 前的定义数）。整套测试按职责分为四族：

1. **`src/decompmoe` 数值与接口契约测试**：覆盖 `config`、`contracts`、`beta`、`distance`、`sphere`、`extraction`、`gating`、`experts`、`loss`、`safeguards`、`schedule`、`metrics`、`viz` 的闭式公式、接口签名和不变量。
2. **历史 change 裁决的契约守卫**：把审计台账已裁决的条目（A-2/A-3/A-4/A-5 等）钉成测试，防止后续重构静默回退。
3. **spec 文本与数值守卫**：从 `openspec/specs/**`（或未归档 change 的 delta）读取字面量并重新推导/复算，保证规范文本中的数字与算式不漂移。
4. **lint 与门禁基础设施测试**：覆盖 `scripts/` 下 `lint_*.py`、`pointer_scan.py`、`run_gates.py`、`ticket_drift.py`、`merge_spec_deltas.py` 及测量脚本；另含环境钉死守卫。

测试为 formalize-only 仓库服务（见 `CLAUDE.md` §7）：只验证规格、数值与门禁，不执行训练或 benchmark。

## Interface

### 被测库模块（`decompmoe.*`）

| 测试文件 | 覆盖对象与关键属性 |
|---|---|
| `test_config.py` | `config.MVPConfig` 默认超参、`compute_total_and_active`、`flops_per_token` |
| `test_contracts.py` | `contracts` 的 wire-level `Protocol` 存根（无函数体） |
| `test_beta.py` | `beta.inverse_temperature` 端点（0.1/32）、单调性、梯度界；`_MAX_GRAD_BETA_PHASE4_INTERNAL` |
| `test_distance.py` | `distance` 的平方弦距 `d ∈ [0, 2]` 与 `logit = β·(Cᵀc − 1)` |
| `test_sphere.py` | `sphere.spherical_l2_normalize`、Voronoi 自洽性（β = 16 / d_c = 16） |
| `test_extraction.py` | `extraction` 四步 C-extraction 管线、可微性与无 STE |
| `test_extraction_phase.py` | `extraction.CentroidDriver`、`Phase` 枚举、四阶段质心生命周期（`step` 的 `mask` 为必填位置参数） |
| `test_gating.py` | `gating` 的 top-k（k=2）掩码、−∞ 哨兵、局部 softmax、前向公式严格性 |
| `test_experts.py` | `experts.SwiGLUExpert` / `ExpertPool`（标准 SwiGLU，无 shared expert） |
| `test_loss.py` | `loss`：L_CE + α·L_lb（α = 0.01）+ λ(t)·L_sep 暂态调度 |
| `test_safeguards.py` | `safeguards` 5 个辅助函数与 `STEP_ORDER`（Backward → clip_grad_norm_(1.0) → optimizer.step() → CentroidDriver.step()） |
| `test_schedule.py` | `schedule` 五阶段调度器、三层触发、`phase_step_frozen_names`、`should_reset_adam` |
| `test_metrics.py` | `metrics` 8 个指标与 REALTIME/OFFLINE 分类，含 `L_sep` 与 `loss.compute_L_sep` 一致性 |
| `test_viz_protocols.py` | `viz.__all__` 的 6 个 Protocol 存根与 `IMPLEMENTATION_STACK` |
| `test_sphere_residual_ratio_protocol.py` | `decompmoe-skeleton` req-19 的残差界文本与闭式，复用 `scripts/verify_residual_ratio_protocol.py` |
| `test_sphere_docstring_numeric_recompute.py` | 复算 `decompmoe.sphere` docstring 中引用的 float64 数值（读取 `scripts/recompute_docstring_numbers.py`） |
| `test_metrics_docstring_union_count.py` | `decompmoe.metrics` 注释中的公开符号/union 计数（裸 `==`） |

### 历史 change 契约守卫

- `test_a3_contract_alignment.py` — A-3 修复的契约对齐守卫（`__all__` union、`extract_C` 签名、`clip_global_grad_norm_`、`resurrect_expert`、`CentroidDriver.step(mask)`、`λ(step)` 与 `total_steps` 等）。
- `test_a5_evidence_paths.py` — 归档 change `2026-10-03-a5-archive-gate-executability` 中 `evidence/_paths.py` 的仓库根解析，通过 `tmp_path` 构造归档前/后两种布局。
- `test_phase_lifecycle_and_param_groups_contract.py` — 阶段生命周期与参数分组的 A3-02/A3-03 裁决。
- `test_expert_lifecycle_and_precision_contract.py` — A-4 桶裁决（复活权重同步、SwiGLU 初始化、FP32/BF16 精度边界）。
- `test_router_block_and_grad_accum_contract.py` — A-2 桶裁决（post-RoPE K、Pre-Norm 挂载公式、detach 边界、全局 batch 梯度累积、layer 聚合）。

### spec 文本与数值守卫

- `test_governance_absolute_tolerance.py` — `governance` req-gov-18 的 float32/float64 分辨率与绝对容差数值。
- `test_skeleton_verbatim_claims.py` — `decompmoe-skeleton` 非“逐字镜像”措辞与等价闭式复算。
- `test_spec_citation_integrity.py` — 引用与溯源数字（mpmath `dps=120` 复算、字符串比对）。
- `test_spec_math_corrections.py` — change `2026-10-29-fix-session-review-spec-math-f01-f08` 的数值更正。
- `test_spec_numeric_frame_fixes.py` — change `2026-12-23-fix-spec-numeric-frames-and-closed-forms` 的数值帧更正。
- `test_spec_numeric_text_guards.py` — 从 spec 文本取 `ln(15/16)` 等字面量重新计算。

### lint / 门禁基础设施与其它脚本

- `scripts/pointer_scan.py` 共享指针检测器：`test_pointer_scan.py`、`test_lint_pointer_detector.py`。
- `scripts/lint_*.py`：`test_lint_no_baseline_counts.py`、`test_lint_no_dead_defensive.py`、`test_lint_no_implicit_relative_tolerance.py`、`test_lint_no_line_pointers.py`、`test_lint_no_source_field_drift.py`、`test_lint_req_citation_form.py`、`test_lint_req_gov_6_citation.py`、`test_lint_ticket_annotation_form.py`、`test_lint_ticket_drift.py`。
- `scripts/run_gates.py`：`test_run_gates.py`（快照纪律、锚点账本、exit 2 语义）。
- `scripts/ticket_drift.py`：`test_ticket_drift.py`。
- `scripts/merge_spec_deltas.py`：`test_merge_spec_deltas.py`。
- 环境钉死：`test_test_dependency_pins.py`（`pyproject.toml` dev group 中 `pytest==9.1.1`、`mpmath==1.3.0` 与已安装版本一致）。

测试辅助函数均为文件内私有（如 `test_extraction_phase.py::_one_hot_mask`、`test_a5_evidence_paths.py::_make_layout`），不对外导出。

## Invariants

- **数值闭式协议**：整数闭式用裸 `==`，浮点闭式用 `pytest.approx(..., abs=...)`，数值断言失败消息必须内嵌实际值（见 `test_a3_contract_alignment.py` docstring 与 `CLAUDE.md` §6 第 8 条 / `governance` req-gov-1）。
- **命名约定**：测试文件与函数命名 `test_<被测算子>_<具体属性>`；随机性测试首行 `torch.manual_seed(0)`。
- **加载约定**：`scripts/` 与归档 change 的模块一律通过 `importlib.util.spec_from_file_location` 加载，**不得**把 `scripts/` 或 `openspec/` 加入 `sys.path`（lint 基础设施不是 first-party 代码）。
- **spec 有效文本解析**：守卫读取“未归档 delta 若存在，否则 live spec”；同一约定被 `test_sphere_residual_ratio_protocol.py` 与 `test_spec_citation_integrity.py` 使用。
- **lint 自排除前缀**：`tests/test_lint_` 开头文件位于 `pointer_scan.SELF_EXCLUDE`，因此可包含刻意违规的反例字符串。
- **门禁必须可红**：lint/门禁测试同时包含正例与反例（合成 fixture 或 `tmp_path` 临时树），避免“从未报红”的空转绿灯。
- **环境钉死**：pytest 必须为 9.1.1、mpmath 为 1.3.0，否则 `pytest.approx(..., abs=mpmath.mpf(...))` 行为变化。

## Side Effects

- **临时文件**：`test_a5_evidence_paths.py`、`test_lint_no_baseline_counts.py`、`test_lint_no_line_pointers.py`、`test_lint_no_source_field_drift.py`、`test_lint_req_citation_form.py`、`test_lint_ticket_annotation_form.py`、`test_lint_ticket_drift.py`、`test_merge_spec_deltas.py`、`test_run_gates.py` 在 pytest `tmp_path` 下创建合成目录/文件。
- **只读仓库访问**：大量测试读取 `openspec/specs/**`、`openspec/changes/`、`wayfinder/`、`src/decompmoe/*.py`、`scripts/*.py` 与 `pyproject.toml`；不修改这些文件。
- **子进程**：`test_lint_no_line_pointers.py`、`test_lint_ticket_drift.py`、`test_pointer_scan.py`、`test_run_gates.py`、`test_skeleton_verbatim_claims.py`、`test_spec_citation_integrity.py` 会调用 `subprocess`（如 git 查询与脚本 CLI 执行）。
- **monkeypatch**：`test_a3_contract_alignment.py`、`test_lint_no_baseline_counts.py`、`test_lint_no_line_pointers.py`、`test_lint_no_source_field_drift.py`、`test_lint_req_citation_form.py`、`test_lint_ticket_annotation_form.py`、`test_lint_ticket_drift.py`、`test_run_gates.py`、`test_spec_math_corrections.py` 通过 `monkeypatch` 临时替换模块属性/环境；不产生网络调用，不执行 `git commit`/`git add`。
- **CUDA 依赖**：仅 `test_a3_contract_alignment.py::test_voronoi_angle_runs_on_a_non_default_device` 在无 CUDA 时 `skipif` 跳过。另 `test_ticket_drift.py::test_live_governance_spec_declares_the_same_vocabulary_as_the_code` 在 live governance spec 未携带 vocabulary 声明句（`the eligible tokens MUST be exactly`）时 `skipif` 跳过。

## Verification

- Run: `uv run pytest`
