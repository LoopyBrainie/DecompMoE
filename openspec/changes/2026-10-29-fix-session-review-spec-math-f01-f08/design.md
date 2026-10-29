# Design — 修复本 session reviewer 的 8 条规范层数值缺陷

测量点：`HEAD 4f3fd3d`，分支 `dev`。来源：`.audit/session-review-2026-10-26/01-spec-math-audit.md`（本 session 的规范层数学审计，§2 的 F-01 … F-08）。

## D1 — 只 `MODIFIED`，不 `ADDED`；anchor 一个都不动

8 条发现（计数基线：`grep -c '^### F-' .audit/session-review-2026-10-26/01-spec-math-audit.md` = 8）全部落在**既有 Requirement 的既有句子**上，没有一条要求新的行为条款。因此：

- delta 只用 `## MODIFIED Requirements`，不新增 Requirement、不删改任何 `<a id="req-N">`。
- MODIFIED 的正文 = 该 Requirement 的**当前 live 全文**（含其全部 Scenario）减去外科式替换。OpenSpec 校验器对 MODIFIED **不施加** 500 字符上限（基线：`dist/core/validation/validator.js` 的 `MAX_REQUIREMENT_TEXT_LENGTH` 常量 = 500；该文件注释明写 "MODIFIED is left alone: its text is the existing requirement, which the specs instruction says to keep whole"），因此长 Requirement 可以整体重述。
- **delta 由脚本生成**，不手抄：`evidence/tools/build_deltas.py` 从 live spec 读出目标 Requirement 的原文，逐条施加「锚点恰好命中一次」的替换，写出 delta。锚点命中次数不等于 1 即报错退出——这保证 delta 不可能变成空操作、也不可能把同一句改写两遍。

## D2 — 每个被更正的数值都要带三要素（`governance` req-gov-5）

req-gov-5 要求数值字面量陈述 (a) 值、(b) **是什么决定该值**、(c) 重算入口。本轮每个更正后的数值都必须三者齐备：

| 数值 | 决定它的量 | 重算入口 |
|---|---|---|
| `σ(γ*) = 0.498420062695924765` | `σ(γ*) = (cap − 0.1)/31.9`，`cap = phase_beta_max(3, 55_999) = 15.9996` | `schedule.phase_beta_max(3, 55_999)` → `0.1 + 31.9·σ(γ)` 求根 |
| `γ* = −0.0063197702502534928936` | `γ* = logit(σ(γ*))` | 同上 |
| 裕度 `−2.507862e-07` | `logit(0.498420) − γ*` | 同上（两个已陈述量之差） |
| β 空间裕度 `1.4117605e-05` / γ 空间间隙 `1.7702503e-06` | `β^param(−0.006318) − cap` / `|γ* − (−0.006318)|` | `schedule.beta_effective` 与 `schedule.phase_beta_max` |
| req-6 的三组残差 | `_betainc_regularized` 与精确 `betainc` 之差（纯求积）/ 与精确 `G` 之差（总残差） | `sphere._betainc_regularized` vs `mpmath.betainc` |
| `ln(15/16) = −0.064538521137571081` | `γ' = ln((β_{p3} − 1)/(32 − β_{p3}))`，`β_{p3} = 16` | `schedule.gamma_reset_for_phase4(16.0)` |
| 跨种子 spread `3.6779e-05°` / SD `1.5331e-05°` | 8 个种子上 `voronoi_angle` 的 MC 估计量 | **必须**逐种子设置 `sphere.VORONOI_AREA_SEED` 后重跑（D6） |

## D3 — 跨 spec 冲突按「谁后漂移」裁决，不按「谁更方便改」

F-01、F-05、F-08 都是两份 peer spec 对同一对象的互斥描述。裁决依据必须是**证据**，不是偏好：

- **F-01**：`skeleton` req-7 明写「先前是无条件断言、与 req-19 矛盾」并已收窄，`wayfinder` req-5 保留的正是被判定为错误的旧形态 → **wayfinder 侧后漂移**，改 wayfinder req-5。
- **F-05**：`wayfinder` req-26 逐字量化了旧 `abs=1e-4` 是半单位的 `20 ×` 并**点名否决**该形式，`skeleton` req-20 仍写着 `abs=1e-4` → **skeleton 侧后漂移**，改 skeleton req-20（含其测试）。
- **F-08**：`wayfinder` req-11 与 `skeleton` req-6 都逐字记录了实现输出与精确根之间 `3.53844e-14` 的非零偏差并归因于 `_cap_radius` 的 `break < 1e-13`，`governance` 括注却写成「落到规范根上」→ **governance 侧后漂移**，改 governance 括注。

## D4 — 更正后的措辞纪律

- **禁止用概括词覆盖量级差异**：F-02 的病根就是「flat at `≤ 3.23e-16`」这个概括词与它给出的两个上界互相打架；更正后必须分读法、分点、分极值位置陈述，**并写明旧措辞不得再被复述**。
- **空间必须命名**：F-04 的 `1.41e-5` 在 β 空间正确、在 γ 空间差 `7.97×`；同一段落里紧邻 `γ*` 时读者会默认 γ 空间。更正后两个空间各给一个值，并说明因子 `≈ 3570`（精确比值；旧 `≈ 3574` 来自把已舍入的 `1.41e-5` 回代）。
- **`≈` 只覆盖显示精度**：旧 `−2.0e-6` 与真值 `−2.507862e-07` 差 `7.97×`，**不是**显示精度问题，故必须写成确切值。

## D5 — F-05 的容差收紧必须自洽

收紧到 `abs=5e-6` 的依据是 `wayfinder` req-26 的硬规则：5 位十进制显示字面量的半单位是 `5e-6`，容差不得宽于它。收紧前必须核对真值仍在容差内：`gamma_reset_for_phase4(16.0) = −0.06453852113757108`，与精确 `ln(15/16) = −0.064538521137571081` 的差在 float64 噪声级；与 5 位显示字面量 `−0.06454` 的差 `1.4788e-06` < `5e-6` ✓。**收紧后不得产生红灯**（`tests/test_schedule.py` 的同一断言同步改）。

## D6 — F-06 只声明重算入口，不动公共接口

本仓是 formalize-only 目的地，`src/decompmoe/**` 的公共接口形状属已冻结契约。F-06 的缺陷是「**入口未声明**且按字面描述不可执行」，不是「入口不存在」——`sphere.VORONOI_AREA_SEED` 模块常量**就是**入口，只是它私有于公共接口。因此修法是**在 req-gov-1 义务 7 里写明该入口**（逐种子设置模块常量 + 重新调用），并写明 `torch.manual_seed` 对该估计量**无效**（它用私有 `torch.Generator`），从而不让读者按字面去 `torch.manual_seed` 后拿到 spread = 0 的假象。不为此新增参数、不改签名。

## D7 — F-07 以 spec 侧声明为准，不改 API

`beta_effective` 的 `total_steps` 是一条**合法**的调度参数（`AC-44` 记录 `loss.py` 已把它一路透传），把它从实现里删掉等于砍功能。因此改 spec 的声明：3 个必需位置参数 + 可选 `total_steps`（默认 `100_000`；计数基线：`inspect.signature(schedule.beta_effective)` 的必需位置参数个数 = 3），并声明被钉住的相位窗口属于 `total_steps = 100_000`；任何 `total_steps ≠ 100_000` 的调用会移动斜坡窗口，故那些 pin 不得被那样调用复用。spec 原文「exactly 3 positional args」按此重写。

## D8 — 复算纪律：独立复算，禁转抄

审计报告的数字**一律不采信**。本轮的做法：

1. 派独立复算 agent，按 `mpmath`（`dps = 80`）+ `torch` + `Decimal` 精确转换重算每条，并给出可直接替换的修正文本；其产物落在 `.audit/session-review-2026-10-26/02-verification-and-corrections.md`。
2. 本地以同一批命令再复算一遍**被写入 spec 的那些数字**（写入前必须能在本机复现）。
3. `Decimal` 纪律：比较 `1e-14` 量级时用 `mp.mpf(Decimal(x))`，**不得**用 `mp.mpf(repr(x))`（`repr` 的最短往返十进制会丢低位有效数字）。

## D9 — 守护：把更正后的量写成闭式断言

`CLAUDE.md` 的数学约束协议要求 spec 里的具体数值有直接对账。本轮新增 `tests/test_spec_math_corrections.py`，逐条守护**被更正**的量：

| 测试 | 守护对象 | 断言形式 |
|---|---|---|
| `test_gamma_star_saturation_threshold_matches_its_derivation` | F-03 | `logit(σ(γ*))` 与 `γ*` 互为反函数，闭式 `pytest.approx` |
| `test_gamma_star_margin_against_the_rounded_derivation` | F-03 | `logit(0.498420) − γ* ≈ −2.507862e-07` |
| `test_rounded_literal_margin_is_named_in_both_spaces` | F-04 | β 空间 `1.4117605e-05`、γ 空间 `1.7702503e-06` |
| `test_gamma_reset_tolerance_is_within_the_display_half_unit` | F-05 | `|gamma_reset_for_phase4(16.0) − (−0.06454)| ≤ 5e-6` |
| `test_voronoi_area_seed_entry_point_is_the_module_constant` | F-06 | `torch.manual_seed` 不改变输出；改 `sphere.VORONOI_AREA_SEED` 改变输出 |
| `test_beta_effective_signature_matches_the_declared_contract` | F-07 | `inspect.signature` 的必需位置参数与 `total_steps` 默认值 |
| `test_degenerate_cross_head_mean_breaks_the_unit_norm_bound` | F-01 | 四头 `+e₀` 四头 `−e₀` 时 `‖C_t‖₂ = 0.0` |

F-02 与 F-08 的数值是**测得量**（MC 估计量与实现-根偏差），按本仓既有惯例（`wayfinder` req-24 的 "It is documentation, NOT a test tolerance"）不写成容差断言；它们的守护是**措辞不再被复述**（旧字面量 `flat at ≤ 3.23e-16` 与「落到规范根上」在 spec 中消失）。
