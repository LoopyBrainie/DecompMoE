# Design — 2026-12-23-fix-spec-numeric-frames-and-closed-forms

## Context

bucket `session-review-2026-10-30` A-1（拟入 change `fix-spec-numeric-frames-and-closed-forms`）在 `077a658` 上经 Step 2 @Opsx-explorer 逐条复验；本文件只记录裁决与理由，实测命令与输出在
`.pi/loop/runs/2026-12-23-session-review-2026-10-30-A-1.md`。

## Decisions

### D1 · 范围：一个 change 收拢本桶可修子集（三处例外）

- 去重：`F-14=A9`（governance 三角 bias 帧混用）、`F-15=B2-11`（wayfinder β_max 可达性）、`F-20=B3-13`（governance ratios 全称断言）、`F-21=B4-12`（wayfinder `WB` baseline）是同缺陷双记；`B4-7`/`B4-13` 联动；`B3-17` 的帧混用部分与 `A9` 重复，只有 `N_e=17` pre-fix 字面量是新项。
- `AC-84` 已由 `31d9eec`（change `2026-12-20-fix-req11-collapse-threshold-condition`）消解；本轮不建 change，只做台账 §7 改判（`req-11` 的 `β > β*` 条款与 Scenario 在 `077a658` 已存在）。
- `F-01` 的 Requirement 正文已由 `a773a80`（change `2026-12-20-fix-a1-numeric-guard-residuals`）改为 `the exact value ln(15/16) = −0.06453852113757117167292391568`；只剩 Scenario 一句仍把 float64 读数写成 `ln(15/16) = −0.064538521137571081`，由 D10 收尾。
- `S-8`（`G⁻¹(0) = 0` 可验证性断层）不进本 change：审计自陈 `UNVERIFIABLE_BY_ESTIMATOR` 且「不判为缺陷」；且活跃 change `2026-10-19-fix-ne2-plateau-attribution` 的 delta 以 `## MODIFIED Requirements` 重写 `decompmoe-skeleton` req-6 整块，并发修改同一 Requirement 有 archive 顺序风险。台账 §7 记 `UNVERIFIABLE` / `NO_ACTION` 并留证据指针。
- 机械重叠 `A9` 是假阳性：`2026-10-19-fix-ne2-plateau-attribution/proposal.md` 的缺陷表自有编号行 `A9`（其 req-6 body 的第 9 行），与 governance 的 bias 条目 `A9` 无关；已在台账 §7 登记。

### D2 · 角度域 bias 三元组统一到 binary64 帧（`A9` / `F-14`）

`governance` req-gov-1 的 `Superseded in part` 段把三条 bias（`3.53843862743e-14`、`3.3701362e-14`、`1.648804e-14`）放在同一句里，但第一项是 float64 帧、后两项是字面量十进制帧（`mpf(float)` vs `mpf(<decimal 字面量>)` 的差）。同量在 `wayfinder` req-11 用 binary64 帧（`3.53844e-14`、`1.64594e-14`）。本 change 统一到 binary64 帧（float64 bisection 输出值减 mpmath 精确根，50 位精度），后两项改为 `3.37199205163e-14`、`1.64593646749e-14`，并写明该帧与订正依据。three 项在 mpmath `findroot(betainc(regularized=True))` 下复核，见新测试 `test_angle_domain_bias_triple_is_measured_in_one_frame`。

### D3 · `WB = 0.0476` 标为历史、无推导字面量；ticket 回标（`F-21` / `B4-12`）

`wayfinder` req-15 把 `WB = 0.0476` 称作「the natural baseline of the soft orthogonality loss」，但与可解析导出的 `E[L_sep] = 1/d_c = 0.0625`（`d_c = 16`，见 `wayfinder/tickets/A8-2.md`）冲突，且该字面量无推导式、无复算入口（req-gov-5 (b)(c) 缺）。改法取审计给的第一支：spec 明写它是 A6b-2 继承的历史字面量、与 `1/d_c` 不一致、两者不得互换、且都未实现（Layer-2 advisory-only）。Step 6 按 REV-A1-02 把裸数从 MUST 句移入**非规范性 Historical note**（规范句只写 `L_sep / WB`，不再把无 (b)/(c) 的字面量当规范阈值；`governance` req-gov-5 的「(a)-only literal 是 magic number」条款由此不与 req-15 冲突）。`wayfinder/tickets/A6b-2.md` 的 `:90` 与表格行 `:52` 两处均回标 `(historical, …; superseded by spec req-15 …)`（按 req-gov-2 规范式）。是否把 WB 重新定义为 `1/d_c` 属设计选择，本 change 不裁决。

### D4 · `β_max = 32` 的可达性按帧限定（`B2-11` / `F-15`）

`wayfinder` req-30 的 MUST 句与 Scenario 都说「任何有限 γ 都严格小于 32」，同句又自认 float64 下 `σ` 在 `γ ≳ 36.7368` 达到 `1.0`。实测：float64 下 `γ = 36.73680056967711`（首个 ≥ `53 · ln 2` 的浮点数）起 `σ(γ) == 1.0`，`β == 32.0`。本 change 把断言按帧限定：实数帧 `β < 32` 恒成立（上确界）；float64 实现帧 `β == 32.0` 在有限 γ 可达。测试 `test_sigma_saturates_to_one_at_the_first_float_above_53_ln2`。

### D5 · `γ*` 的 float64 读数点名 cap 求值点（`B2-9`）

审计称 `−0.006319770250253427` 「不是任何 float64 配方的读数」。复核：该串等于 `logit((phase_beta_max(3, 55_999) − 0.1)/31.9)` 的 float64 读数 —— 实现 `phase_beta_max(3, 55_999)` 返回 `15.999600000000001`（比十进制字面量 `15.9996` 高一 ulp）。在字面量 `15.9996` 上同一配方给 `−0.006319770250253539`。所以这不是「标签错配」而是**求值点未注明**（req-gov-1 obligation 4 的 evaluation point 条款）。本 change 不换字面量，改写为点名 cap 的两个读数并注明各自的求值点。测试 `test_gamma_star_float64_reading_names_its_cap`。

### D6 · C1 实例的 decimal-place 数订正；补 `N_e=17` pre-fix 字面量 provenance（`B3-15` / `B3-17`）

`governance` req-gov-5 的 C1 实例写 `5.01e-52` 需要 `50.1` decimal places；实测 `-log10(5.01e-52) = 51.30016`，`51.3 − 16 = 35.3` 才与同句「35 orders」自洽。改为 `51.3`（括注算式）。
`B3-17`：req-gov-1 obligation 3 只给 `N_e=17` 的 diff `1.297e-6`，未给 pre-fix 输出字面量；归档 change `2026-10-02-fix-canonical-literal-residual-frame-and-dead-guard` 的 `evidence/oracle.py` 记有 `1.1658482974306132`，`|1.1658482974306132 − 1.165847| = 1.29743e-6`，故补一句 provenance。

### D7 · `D_chord = √(2 · versine)` 是 per-pair 恒等式（`B4-7` / `B4-13`）

`wayfinder` req-20 Notes 列的 `note: D_chord = √(2 · versine)` 在聚合层不成立。**见证须在同一构型上**（Step 6 订正：审计与初稿用的「正交基 `D_chord = √2` vs `√(2 · versine_Voronoi(16,16)) = 1.10735`」跨了两个构型，对正交基其实两者都等于 `√2`，是 Jensen 等号退化）：取 `C = [e_1, e_2, (e_1 + e_2)/√2]`（`d_c = 16`），`D_chord(C) = 0.98165` 而 `√(2 · mean_{i<j} versine_ij) = 1.02820`，差 `0.046549`。按审计第二支改 Notes 为 per-pair 说明（`chord_ij = √(2 · versine_ij)` 仅对单对成立），并镜像到 `decompmoe-skeleton` req-22 的 `D_chord` 行，消除 `B4-13` 的跨 spec 不一致。测试 `test_d_chord_aggregate_is_not_sqrt_of_twice_mean_versine`。

### D8 · `λ(step)` 闭式显式化（`B4-14`）

`wayfinder` req-12 与 `decompmoe-skeleton` req-11 只写「cosine ramp `0 → 0.001`」。补显式闭式：`λ(step) = 0.5 · (1 − cos(π · (step − 26_000) / 30_000)) · 0.001`，`step ∈ [26_000, 56_000)`。测试 `test_lambda_closed_form_matches_implementation` 对 `26_000` / `41_000` / `55_999` 三点直接对账。

### D9 · resurrection MC 读数的 seed 与复算入口（`B4-16`）

`wayfinder` req-32 引用了 200 000 样本的 MC 读数但无 seed、无复算入口（违 req-gov-5 (c) 与 req-gov-1 obligation 7(a)）。原读数的 seed 无法从归档恢复；本 change 在 `torch.manual_seed(0)` 下重测并替换为 seed-0 读数（`0.196810` / `0.981715` / `10.7900°` / `−0.00010654` / `90.0054°` / `8.34×`），在 spec 内写明 entry：`src/decompmoe/safeguards.py::resurrection_perturb_distribution`（`torch.randn(200_000, 16) * 0.05`，donor 固定 `e_0`）。测试 `test_resurrection_mc_readings_reproduce_at_seed_zero`。

### D10 · `skeleton` req-20 Scenario：把 float64 读数写成帧而非 exact（`F-01` 残项）

原句 `the result equals ln(15/16) = −0.064538521137571081` 把 float64 读数与 exact 值等同，与同 Requirement 正文（已由 `a773a80` 写明 exact 为 `−0.06453852113757117167292391568`）不一致。改为 `the float64 result equals the impl-frame reading −0.064538521137571081 — the math.log(15) − math.log(16) value of ln(15/16), NOT the exact value (…, see this Requirement's body)`。

### D11 · `the ratios round identically either way` 为假（`B3-13` / `F-20`）

`governance` req-gov-1 obligation 7 的第三对（`2.4734°` → `2.5047°`）比值实为 `3.38e4×` → `3.43e4×`（`1.27%` higher，`(2.5047 − 2.4734)/2.4734`），并不相同；前两对相同（`3.67e5×`、`1.55e5×`）。改句为事实陈述：只有前两对四舍五入后相同，第三对正是漂移未被发现的地方。`tests/test_sphere.py` 对应 docstring 同步改写。

### D12 · 测试

新 `tests/test_spec_numeric_frame_fixes.py` 覆盖 D2、D4、D5、D6、D7、D8、D9、D10、D11 的数值闭式（浮点 `pytest.approx(..., abs=...)`、整数裸 `==`，每条带 `actual=`；`D11` 三对 gap 比值、`D6` 的 `N_e=17` pre-fix 差、`D10` 的 two-log 读数各有直接断言）。`tests/test_spec_math_corrections.py` 与 `tests/test_sphere.py` 的对应 docstring 按事实同步。

## Step 6 · reviewer findings 处理

Python-reviewer（Step 5）返回 REV-A1-01 … REV-A1-11，全部在本 change 内修复：

- **REV-A1-01**（MAJOR）：`D_chord` 聚合反例的「正交基见证」跨构型无效 → 换为同构型见证 `C = [e_1, e_2, (e_1+e_2)/√2]`（`0.98165` vs `1.02820`，见 D7），wayfinder req-20 / skeleton req-22 同步。
- **REV-A1-02**（MINOR）：`WB = 0.0476` 仍在 MUST 句内 → 移入非规范 Historical note（见 D3）。
- **REV-A1-03**（LOW）：`1.58%` → `1.57%`；`1.25%` 改 `1.27%` 并给基数 `(2.5047 − 2.4734)/2.4734`。
- **REV-A1-04**（MINOR）：`wayfinder/tickets/A6b-2.md:52` 表格行补 `(historical, …)` 回标。
- **REV-A1-05**（LOW）：`src/decompmoe/schedule.py` `gamma_reset_for_phase2` docstring 改点名两个 cap 求值点。
- **REV-A1-06**（LOW）：`src/decompmoe/safeguards.py` `resurrect_expert` docstring 的 `E‖ε‖₂` 改闭式 `0.196901`（RMS `0.2` 为上界）。
- **REV-A1-07**（MAJOR）：`d_chord` 测试改为同构型双侧对账（含 Jensen 等号的正交基对照）。
- **REV-A1-08**（MAJOR）：resurrection MC 测试改用 `safeguards.resurrection_perturb_distribution` 且 `abs` 抬到 5σ（docstring 记 `N`/seed/σ 推导），并补 `pytest.approx(0.196901, abs=1e-3)` 闭式断言。
- **REV-A1-09**（MINOR）：sigma 测试加 `math.nextafter` 边界断言与 `beta.inverse_temperature` float64 路径对账。
- **REV-A1-10**（MINOR）：补 D11 / D6 / D10 的直接数值守卫（见 D12）。
- **REV-A1-11**（LOW）：各 `abs` 收到显示字面量半单位以内（`5e-6` / `5e-19` / `5e-26` / `5e-16` 等）。

## Risks / Out of scope

- 只改 spec 数值帧 / 措辞 / provenance 与测试，不改 `src/` 行为（`src/decompmoe/schedule.py` 仅在 D5 复核后保持原文）。
- `S-8`、`req-6` 的整块改写留给活跃 change `2026-10-19-fix-ne2-plateau-attribution`。
- 本 change 不改 `wayfinder` req-11 的 bias 值（已与 D2 统一帧一致，无需改动）。