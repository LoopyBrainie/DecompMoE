# Proposal

## Why

`governance` req-gov-1 义务 3、义务 4 与 `decompmoe-skeleton` req-6 场景中，**四处共用同一句归因**，且该句在数值上不可能成立：

> This quantity is set by the bisection stopping criterion (|G - 1/N_e| < 1e-13), not by float64 precision

bisection 停在 `|G − 1/N_e| < 1e-13` 时允许 θ 误差达 `1e-13 / G'(θ₀)`，即 **`2.04736e-13` rad**（N_e=16）/ **`6.15829e-13` rad**（N_e=64），对应残差可达 `1e-13`——比被归因的 `1.4636e-17` 高**四个数量级**。该句还断言「而非 float64 精度」，而实测残差恰恰由 float64 路径决定。

同一区域另有一处独立缺陷：req-gov-1 义务 4 把**同一个常数** `1.4635872379108090131680874e-17` 同时印为 **impl-internal reference**（`:20`）与 **true closed-form reference**（`:21`）的值，并称两 frame「coincide exactly」。实测两 frame **不同**：

| N_e | true closed-form frame（mpmath dps=120 @ 精确十进制 θ） | impl-internal frame（`_cap_area`，float64 路径） |
|---|---|---|
| 16 | `1.4635872379108090131680874e-17` | **`9.71445146547012e-17`** |
| 64 | `1.9420345120803994000206689e-18` | **`3.469446951953614e-17`** |

该重合断言**在原理上不可达**：true frame 在精确十进制 θ 上按定义方程求值，impl frame 在 `float64(θ)` 上求值，而 `float64(1.1735474259197175) = 1.1735474259197174`，低于真根 `7.92941e-17`。

关键判据：**本仓自有的 `req-gov-5` 缺陷类 C2（"a bracket tolerance presented as a root property"）已明文禁止此类归因**，其 Scenario 要求「the two MUST NOT be interchanged in the same Requirement」。而被指控方正是同一 `governance` capability 内的 req-gov-1。因此本 change 不需要新立规条，只需让被指控方服从自己已有的规条。

> **基线 = HEAD `a7bd0ca`**（2026-10-19）。全部数值在该 commit 上以 mpmath `dps=120` 实测，并经 `Decimal` 正确舍入校验：两个 spec 常数均为其精确值的**正确舍入 26 位有效数字形式**（`string-identical=True`），故数值本身无误，缺陷纯在 frame 标注与归因。Monte-Carlo 各项以 `sphere.VORONOI_AREA_SEED` 逐种子注入、crosspolytope(32) 实测。

## What Changes

- **BREAKING（`governance` spec 文本）**——req-gov-1 义务 4：撤回「the frames coincide exactly」，改为每个 frame 各自携带**命名求值点**的实测值；保留 `< 1e-9` 一致性界（实测两值均满足，未被违反）；补写两 frame 不可重合的**原理性原因**（`float64(θ) ≠ θ_exact` 叠加 `_betainc_regularized` 积分误差，N_e=16 分解为 `3.87299e-17` + `5.84146e-17`）。
- **BREAKING（`governance` + `decompmoe-skeleton` spec 文本）**——上述四处归因句改写为**十进制字面量归因**：真根 `1.173547425919717470035061837`（N_e=16），16 位有效数字的字面量偏 `+2.99649e-17` rad，经 `G'(θ₀) = 0.4884332582187279` 映为 `1.46359e-17`；N_e=64 同构验证（`−1.19596e-17` × `0.16238262698937345` = `1.94203e-18`）。**双点验证**排除其它来源。
- **`decompmoe-skeleton` req-6**：`:115` 的 `1.173548 rad` 改为 `1.173547 rad`，与义务 3 的 "truncated to 6dp, not rounding-half-up" 统一，消除同一 capability 内两套 6dp 舍入约定。
- **`governance` req-gov-5**：新增缺陷类 **C6 — a single value presented under two different reference frames** 及其 Scenario。编号跳过 C4/C5（已被 `req-gov-6` 占用）以免第三次重复登记。
- **新增 lint** `scripts/lint_no_frame_value_collision.py`：在同一 spec 文件内检出「同一数字字面量出现在两个不同 frame 标签下」，报 `C6` 并 exit non-zero。作用域仅 `openspec/specs/*/spec.md`，按 req-gov-5「Archive copies are not retro-edited」场景排除 `archive/**`。经 `run_gates.py` 的 `lint_*.py` glob 自动入门禁，**不修改** `run_gates.py` 或 `CLAUDE.md`（`req-gov-7`）。
- **BREAKING（`governance` spec 数值）**——req-gov-1 义务 7 与「Monte-Carlo Voronoi equal-area witnesses」场景的两个 Monte-Carlo 实测值**均为错值**。该场景已明文声明种子集 `0 / 1 / 7 / 42 / 123 / 999 / 20260929 / 31337`，故这两个数**可证伪**，实测直接判负：

  | 量 | `governance` 声称 | 同种子集实测 | `sphere.py:267` |
  |---|---|---|---|
  | 跨种子 spread | `4.20e-5°` | **`3.6779e-05`** | `3.68e-5°` ✅ |
  | 逐种子 SD | `1.353e-5°` | **`1.5331e-05`** | `1.53e-5°` ✅ |

  即 `sphere.py:267` 与实测一致，**`governance` 两个数都错**；同一组种子在两处给出两个答案。

- **BREAKING（`tests` docstring 数值）**：`tests/test_sphere.py:552` 的 `Measured gaps: 6.5e-5 / 1.0e-4 / 0.0 deg` **确证陈旧**。按该测试自身设定（`torch.manual_seed(0)`、`VORONOI_AREA_SEED = 20260929`、`VORONOI_AREA_SAMPLES = 1_000_000`）实测为 `6.456073e-05` / `2.481706e-05` / `2.266677e-05`，与 `decompmoe-skeleton` req-6 所印 `6.4561e-5` / `2.4817e-5` / `2.2667e-5` **逐位吻合**，且三者皆正、符合 Jensen 单侧界。`_great_circle_centroids` 是确定性的（无 RNG），故 `torch.manual_seed(0)` 对该夹具无影响，陈旧值不可归因于夹具漂移。
- **`tests` 单一真相源**：`tests/test_sphere.py:326` 的 `_VORONOI_MC_5SIGMA_DEG` 当前是**死常量**（全仓仅 `sphere.py:490` 散文提及），而同一数值在 `:550` 被复写为散文副本——正是 `sphere.py:490` 明文警告的 "two copies drifted apart" 失效模式，且本次已实测出该失效模式的**反向实例**（真值在 `sphere.py`，错值在 `governance`）。使其成为真正 load-bearing 的单一真相源，并令四处容差由其导出（见 Impact）。
- **归档副本登记**：9 个归档文件、跨 4 个已归档 change 携带被修正的从句，按 req-gov-5 场景**保持逐字节不变**，仅在 req-gov-1 的 `**Source:**` 字段登记 retained occurrence。

## Capabilities

### New Capabilities

（无。本 change 不引入新 capability。）

### Modified Capabilities

- `governance`: req-gov-1 *Test Guard Precision for Closed-Form Numerical Claims*（义务 4 frame 标注、义务 3/4 归因、`**Source:**` 登记）与 req-gov-5 *Numeric Literal Provenance in Specs*（新增缺陷类 C6 及其 Scenario）。
- `decompmoe-skeleton`: req-6 *Voronoi Self-Consistency Threshold*（`:131` 归因句与 `:115` 的 6dp 舍入统一）。

## Impact

**无公开 API 变更，无数据格式变更，无迁移。**

- `src/decompmoe/sphere.py`：**行为不改**；仅 `:267` 与 `:490` 的 docstring 文本改动（`clamp`/数值路径零变更）。
- `tests/test_sphere.py`：容差表达式**形式**改变、数值不变（`13.7 × 7.31e-5 = 1.00147e-3`，仍远大于实测最大 gap `1.024098e-04°`——该最大值出现在连续种子 `20260935`，非 `governance` 声明的种子集，故 `13.7×` 的余量对两组种子均成立），故测试判定结果逐条不变。`:552` 的 docstring 数值按上文实测更正。
- `scripts/`：新增 1 个 lint（自动入门禁），不改动门禁在基线 `a7bd0ca` 上由 `run_gates.py` 的 `lint_*.py` glob 发现的现有 **8 个** lint（`lint_no_baseline_counts` / `lint_no_dead_defensive` / `lint_no_implicit_relative_tolerance` / `lint_no_line_pointers` / `lint_no_source_field_drift` / `lint_pointer_detector` / `lint_req_gov_6_citation` / `lint_ticket_annotation_form`；复算命令 `uv run python scripts/run_gates.py`），亦不改动 `run_gates.py`。
- 门禁影响面：`openspec/specs/governance/spec.md` 与 `openspec/specs/decompmoe-skeleton/spec.md` 的正文变更会触发 `lint_no_line_pointers.py`（C4 行号指针）与 `lint_req_gov_6_citation.py`（标题绑定），故 delta 全文替换时必须保持锚点与引用形式合法——锚点数量不变，故 `req-gov-10` 的 anchor ledger 比对预期为零丢失。
- **工作树状态**：`a7bd0ca` 上工作树有 2 个并发 session 留下的 `openspec/changes/archive/2026-10-18-correct-audit-ledger-claim-drift-fix015-032-035/evidence/` 修改（`reverify_fix015_032_035.py` / `.txt`）。本 change 不触碰这两个文件；若 `run_gates.py` 在其被写入期间运行，按 `req-gov-8` 报 `GATE RESULT INVALID` exit 2，该结果**不可读作通过或失败**。
