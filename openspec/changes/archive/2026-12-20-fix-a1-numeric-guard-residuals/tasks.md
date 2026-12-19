# Tasks

## 1. 定位与基线

- [x] 1.1 复核 AC-37：`grep -n "_dead_expert_threshold" tests/test_safeguards.py` 仅 N_e=16（`:823`）与 N_e=64（`:845`）；`grep -rn "N_e=8\|N_e=32" tests/test_safeguards.py` 无命中
- [x] 1.2 复核 AC-39：`tests/test_extraction.py:406-419` 只读 `extraction.__file__`；skeleton req-15 `openspec/specs/decompmoe-skeleton/spec.md:389` 要求整包
- [x] 1.3 复核 AC-40：`sphere.VORONOI_AREA_SAMPLES=1_000_000` / `VORONOI_AREA_SEED=20260929`（`src/decompmoe/sphere.py:252,269`），tests 无值断言
- [x] 1.4 复核 AC-61：`tests/test_schedule.py:178-184` 等 `pytest.approx` 断言无 `actual=` 消息
- [x] 1.5 复核 AC-91：`tests/test_beta.py:160-163` 三中间量只在注释；`wayfinder/spec.md:712`（req-24 Scenario）引用三值
- [x] 1.6 复核 AC-77：`schedule.gamma_reset_for_phase4` 无域守卫（`1.0/32.0/0.5/33.0` 均 `ValueError math domain error`）
- [x] 1.7 复核 AC-83：`tests/test_config.py` 有 `452_329_984/100_008_448/32_896/4_194_304`；`P_emb`/`P_expert` 无独立字面量断言

## 2. 实现

- [x] 2.1 AC-37：`tests/test_safeguards.py` 新增 parametrize 测试（`N_e ∈ {8,16,32,64}`），每点 `thr == pytest.approx(1.0/(2.0*N_e), abs=1e-12)` 与字面量 `{8:0.0625,16:0.03125,32:0.015625,64:0.0078125}`，附 `actual=`
- [x] 2.2 AC-39：`tests/test_extraction.py::test_no_surrogate_in_codebase` 扫描 `src/decompmoe/*.py` 整包
- [x] 2.3 AC-40：`tests/test_sphere.py` 新增 `test_voronoi_mc_constants_are_pinned`（`1_000_000` / `20260929` 整数 bare `==`）
- [x] 2.4 AC-61：`tests/test_schedule.py` 浮点断言补 `actual=` 消息（含 5 个 `phase_beta_max` 精确值 + 3 个 `test_phase3_b_ramp`）
- [x] 2.5 AC-91：`tests/test_beta.py` 补 γ-gap `4.5399795e-5` / β-residual `1.5899599e-6` / slope `0.0350220952386` 三条 `pytest.approx(..., abs=1e-12)` 断言
- [x] 2.6 AC-77：`src/decompmoe/schedule.py::gamma_reset_for_phase4` 加定义域守卫（`1 < β_p3 < 32`，越域抛 `ValueError`）+ `tests/test_schedule.py` 新增越域测试
- [x] 2.7 AC-83：`tests/test_config.py` 新增 `test_req11_param_closed_form_intermediate_terms`（`P_emb=32_768_000`、`P_expert=6_291_456`、`P_attn=4_194_304`、`P_router=32_896` 整数 bare `==`）

## 3. 验证

- [x] 3.1 `uv run pytest tests/test_safeguards.py tests/test_extraction.py tests/test_sphere.py tests/test_schedule.py tests/test_beta.py tests/test_config.py -q` 全过
- [x] 3.2 `uv run pytest -q` 全量通过
- [x] 3.3 `uv run ty check <改动文件>` All checks passed

## 4. 门禁与归档

- [x] 4.1 `uv run python scripts/run_gates.py --change 2026-12-20-fix-a1-numeric-guard-residuals` → exit 0
- [x] 4.2 `openspec validate 2026-12-20-fix-a1-numeric-guard-residuals --type change --strict` → valid

## 5. Step 6 · reviewer findings（Python-reviewer）

- [x] 5.1 REV-A1-01（MINOR）：`gamma_reset_for_phase4` 域契约入 spec —— 去掉 `skip_specs`，加 `specs/decompmoe-skeleton/spec.md` delta（MODIFIED `req-20`）并同步 live spec
- [x] 5.2 REV-A1-02（MINOR）：`skeleton req-20` 的 `ln(15/16)` exact 值改为 mpmath 真值 `−0.06453852113757117167292391568`，并标明 float64 实现帧 `−0.064538521137571081`
- [x] 5.3 REV-A1-03（MINOR）：域守卫测补 NaN/±inf（七个点）+ 新增 in-domain 闭式测试（2.0、8.0、16.0、31.0）
- [x] 5.4 REV-A1-04（MINOR）：AC-91 三条容差收紧到显示半单位（`5e-13` / `5e-14` / `5e-14`）
- [x] 5.5 REV-A1-05（LOW）：STE 扫描 `glob("*.py")` → `rglob("*.py")`
- [x] 5.6 REV-A1-06（MINOR）：删 proposal.md 残留 `EOF` / `cat >` 行；tasks.md 补尾换行
- [x] 5.7 REV-A1-07（LOW）：`tests/test_schedule.py` 余 7 条 `pytest.approx` 失败消息统一为 `actual=...`
- [x] 5.8 REV-A1-08（LOW）：新增顶层 def 前补 PEP8 空行（test_config / test_sphere / test_safeguards / test_beta）

## Workflow follow-up

- 分支 `loop/2026-12-20-wayfinder-opsx-code-review-A-1` → commit → `--ff-only` 合并回 `dev` → `loopctl close`（bucket `wayfinder-opsx-code-review / A-1`，认领ID C1）
- 台账 §7 改判：AC-37、AC-39、AC-40、AC-61、AC-77、AC-83、AC-91 → `FIXED_BY_COMMIT` / `OPENSPEC_CHANGE`；AC-48 → `PARTIALLY_REAL` / `NO_ACTION`；AC-02 → `FIXED_BY_COMMIT` / `NO_ACTION`
- 归档依 `/opsx-archive` + `req-gov-10` anchor-ledger 协议；含 `specs/decompmoe-skeleton/spec.md` delta（req-20 MODIFIED）
