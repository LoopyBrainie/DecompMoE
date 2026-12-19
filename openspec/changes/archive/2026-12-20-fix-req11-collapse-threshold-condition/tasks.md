# Tasks

## 1. 定位与基线

- [x] 1.1 复核 `wayfinder/spec.md` req-11 现文本（`:256` 无条件 MUST、`:268` β=16 条款、`:284-286` Scenario）
- [x] 1.2 复核一般条件零命中：`grep -rn "1\.631\|1/(1 − cos\|1/(1-cos" openspec/specs/` → 0 命中
- [x] 1.3 复算 `β* = 1/(1 − cos θ_Voronoi) = 1.6310099132584182`；调度反转区 9207/100000 步（Phase 1 5000 步 β=1.0，margin −22.7607°；Phase 2 4207 步）

## 2. 实现

- [x] 2.1 改 `openspec/specs/wayfinder/spec.md` req-11 的 `:256` 无条件 MUST 句为 β 条件式（`β > β*` + Phase-1 反转区说明 + MUST NOT 无条件断言）
- [x] 2.2 同段 `:268` 条款补一般条件括号说明
- [x] 2.3 新增 Scenario `Geometric self-consistency threshold`
- [x] 2.4 生成 delta `specs/wayfinder/spec.md`（MODIFIED `4070 MVP Hyperparameter Set`，与 live 文本一致）
- [x] 2.5 `tests/test_sphere.py` 新增 `test_voronoi_self_consistency_threshold_beta_star`（`β*`、β=16 真、β=1.0 假、margin）

## 3. 验证

- [x] 3.1 `uv run pytest tests/test_sphere.py -q` 全过
- [x] 3.2 `uv run pytest -q` 全量通过

## 4. 门禁与归档

- [x] 4.1 `uv run python scripts/run_gates.py --change 2026-12-20-fix-req11-collapse-threshold-condition` → exit 0
- [x] 4.2 `openspec validate 2026-12-20-fix-req11-collapse-threshold-condition --type change --strict` → valid

## 5. Step 6 · reviewer findings（Python-reviewer）

- [x] 5.1 REV-01（MINOR）：`β*` 16 位字面量改为显示精度 `≈ 1.6310`（两帧四舍五入一致，不再裸 `=` 钉 impl 帧值）
- [x] 5.2 REV-02（MINOR）：ω `θ_{1/e}(β)` 补定义域 `β ≥ 1/2`（req-11 正文、`:268` 括号、Scenario WHEN/THEN）
- [x] 5.3 REV-03（MINOR）：测试改 `round(beta_star, 4) == 1.6310`、`round(margin_deg, 4) == -22.7607`（4dp 显示守卫）、margin 由 `theta_1_over_e_beta1` 计算、补 iff 临界恒等式 `arccos(1 − 1/β*) == θ_Voronoi`

## Workflow follow-up

- 分支 `loop/2026-12-20-wayfinder-opsx-code-review-A-2` → commit → `--ff-only` 合并回 `dev` → `loopctl close`（bucket `wayfinder-opsx-code-review / A-2`，认领ID C2）
- 台账 §7 改判：AC-84 → `FIXED_BY_COMMIT` / `OPENSPEC_CHANGE`
