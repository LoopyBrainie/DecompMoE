# Design

## Context

见 proposal.md — Why。关键事实（Step 2 explorer 实测）：

- `safeguards._dead_expert_threshold(N_e) = 1/(2·N_e)`（`src/decompmoe/safeguards.py:42-44`），测试只调 `N_e=16` / `64`。
- `tests/test_extraction.py:406-419` 只读 `extraction.__file__`；skeleton req-15 `openspec/specs/decompmoe-skeleton/spec.md:389` 要求整包无 STE。
- `sphere.VORONOI_AREA_SAMPLES = 1_000_000`、`VORONOI_AREA_SEED = 20260929`（`src/decompmoe/sphere.py:252,269`），skeleton req-6 `:115` 要求常量值固定；测试只引符号名。
- `tests/test_schedule.py:178-184` 的 5 个 `phase_beta_max` 精确值断言无失败消息（governance req-gov-1 obligation 5 要求 `actual=`）。
- `schedule.gamma_reset_for_phase4(beta_p3)`（`src/decompmoe/schedule.py:173-184`）无域守卫：`β_p3 ∈ {1.0, 32.0, 0.5, 33.0}` 直接抛 `math domain error`。
- `tests/test_beta.py:160-163` 的 γ-gap / β-residual / slope 只在注释；`wayfinder/spec.md:712`（req-24 Scenario）引用三值。
- `tests/test_config.py` 有 `452_329_984` / `100_008_448` / `32_896` / `4_194_304` 断言；`P_emb=32_768_000` 与 `P_expert=6_291_456` 未作独立字面量断言。

## Goals / Non-Goals

**Goals:** 把 7 条仍成立的数值守卫缺口补成原理级断言（整数 `==` / 浮点 `pytest.approx(..., abs=...)` 附 `actual=`）；AC-77 加定义域守卫。

**Non-Goals:** 不重跑 AC-02 的 8 组变异实验（证据 `_handoff_mutations.json` 不在仓内）；不强化 AC-48 的幅度界（spec 已明写 direction check）。spec 改动仅限 `skeleton req-20` 的 delta（REV-A1-01 定义域条款 + REV-A1-02 exact 值帧更正）。

## Decisions

### Decision 1: 单 change 覆盖 7 条仍成立项（explorer 建议拆分，但余下 4 条不走 change）

explorer 建议 3 拆分：数值守卫 change + 契约裁决 change（AC-48/AC-77）+ 台账评估（AC-02/AC-83）。
按 10:13 ⚡ 以事实为准：AC-48 的 `theta_conv` 指控已被证伪（`e50cc02` 删除，spec `:115` 明写 direction check）→ 记 `PARTIALLY_REAL` / `NO_ACTION`；
AC-02 聚合总账三个独立证据均已不成立 → 记 `FIXED_BY_COMMIT`（残项 AC-37 在本 change）。
AC-77 的「缺守卫」成立、但「β_p3=1.0 在 Phase 3 可达」论据被实测证否（Phase 3 box `(4.0, 16.0)`）→ 仍加守卫（spec 闭式的对数域客观要求 `1 < β_p3 < 32`）。

### Decision 2: AC-37 —— 参数化 `N_e` 族（`pytest.mark.parametrize`）

`[(8, 0.0625), (16, 0.03125), (32, 0.015625), (64, 0.0078125)]`，每点两条断言：
`thr == pytest.approx(1.0/(2.0*N_e), abs=1e-12)` 与 `thr == pytest.approx(expected, abs=1e-12)`，均附 `actual={thr}`。
判据：MUT4 在 `N_e=16` 与 `N_e=64` 与真值相等、在 `N_e=8` 与 `N_e=32` 偏离（0.055556 vs 0.0625；0.013889 vs 0.015625）→ 族点必杀。

### Decision 3: AC-39 —— STE 禁令扫整包

`Path(extraction.__file__).parent.glob("*.py")` 全部文件，逐文件断言 `StraightThroughEstimator` 不在文本、`straight_through` 不在 lower()。
保持原 `.detach()` 作用域断言（extract_C 函数体）不动。

### Decision 4: AC-40 —— MC 常量值断言

新增 `test_voronoi_mc_constants_are_pinned`：`sphere.VORONOI_AREA_SAMPLES == 1_000_000`（整数 bare `==`）、
`sphere.VORONOI_AREA_SEED == 20260929`（整数 bare `==`），附 `actual=`。

### Decision 5: AC-61 —— 补 `actual=` 失败消息

给 `tests/test_schedule.py` 中无消息的 `pytest.approx(...)` 断言补 `f"actual={...}"` 消息（含 `test_phase_beta_max_is_time_varying`
的 5 个精确值与 `test_phase3_b_ramp` 的 3 个）。加消息不改断言逻辑。

### Decision 6: AC-91 —— req-24 三中间量断言（γ-space 判别 + mpmath 高精度复算）

在 `tests/test_beta.py` 的同一测试里补三条断言：
- `abs(float(mpmath.mpf("-6.7835") - gamma_full)) == pytest.approx(4.5399795e-5, abs=1e-12)`（γ-space gap）
- `β-residual = abs((1 + 31·σ(−6.7835)) − β_0) == pytest.approx(1.5899599e-6, abs=1e-12)`
- `slope = 31·σ(−6.7835)·(1 − σ(−6.7835)) == pytest.approx(0.0350220952386, abs=1e-12)`
`abs=1e-12` 是显示精度对齐（显示 7–10 位有效数字，残差 `< 1e-12`）。

### Decision 7: AC-77 —— `gamma_reset_for_phase4` 定义域守卫

域 `1 < β_p3 < BETA_MAX (32)`：`log(beta_p3-1)` 与 `log(BETA_MAX-beta_p3)` 要求两参数 > 0。
越域抛 `ValueError`（含 `gamma_reset_for_phase4` 与值），消息非 `math domain error`。
域内行为不变（默认 `16.0` 返回 `-0.0645385...`）。

### Decision 8: AC-83 —— 补 `P_emb` / `P_expert` 独立字面量断言（`P_attn` 已有）

新增 `test_req11_param_closed_form_intermediate_terms`：
`cfg.vocab_size * cfg.d_model == 32_768_000`、`3 * cfg.d_model * cfg.d_ffn == 6_291_456`、
`config._attention_params_per_layer(cfg) == 4_194_304`、`config._router_params_per_layer(cfg) == 32_896`（整数 bare `==`，附 `actual=`）。

## Risks / Trade-offs

- [AC-77 域守卫抛 ValueError 会不会破坏既有调用？] → 既有调用只传 16.0（`tests/test_schedule.py:193,225,569`、`tests/test_spec_math_corrections.py:101`），全量 pytest 复核。
- [AC-39 整包扫描会不会命中禁词？] → `grep -rln StraightThroughEstimator\|straight_through src/` 仅 `tests/test_extraction.py` 命中，`src/` 无。
- [AC-61 补消息会不会改断言？] → 只加消息串，断言条件不动。

## Open Questions

（无）

### Decision 9: 以 delta spec 收 REV-A1-01 / REV-A1-02

Step 5 reviewer 指出：`gamma_reset_for_phase4` 的域守卫契约未入 spec（REV-A1-01），且 `skeleton req-20` 把 float64 双 log 相减的实现帧值 `−0.064538521137571081` 误标为 exact（真值 `−0.06453852113757117167292391568`，REV-A1-02）。
按用户 ⚡（错误点在 spec 内 → 通过 change 追加修改）：本 change 去掉 `skip_specs`，新增 `specs/decompmoe-skeleton/spec.md` delta：
MODIFIED `req-20` 增补定义域 `1 < beta_p3 < 32` 与越域 `ValueError` MUST；更正 exact 值并标明 float64 impl 帧；新增 `gamma_reset_for_phase4 domain guard` Scenario。
