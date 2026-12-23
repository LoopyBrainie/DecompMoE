## Why

`spec-code-readiness-2026-12-24` A-1 桶的 **A1-02** 与 **A1-03**（`.audit/spec-code-readiness-2026-12-24/report.md:253`、`:257`）在 `wayfinder` `Req 14`（`openspec/specs/wayfinder/spec.md:368`）里读出了两处与它处不一致的措辞；Step 2 explorer 在 HEAD `13f35de` 逐条复验（`.pi/loop/runs/2026-12-24-spec-code-readiness-2026-12-24-A-1.md`）确认**数值断言全成立、冲突是真的，但方向由事实决定**：

- **A1-02**：`Req 14` 的 Phase 1 写 "with `L_lb` logged but not back-propagated"，而 `wayfinder` `Req 12`（`L_total = L_CE + α · L_lb + λ(t) · L_sep`，无相位例外）＋其 Scenario（`L_total` 反传时 `∂L_lb / ∂P_i ≠ 0`）、`decompmoe-skeleton` `Req 11` Scenario（"regardless of phase"）与 `src/decompmoe/loss.py::L_total`（无条件计入）＋`tests/test_loss.py` 四处一致地说 `L_lb` 计入 `L_total`。**事实**：`L_lb` 的可微路径只经过 `P_i → p_i → logit → C`（由 `K,V` 即 `W^K, W^V, b` 而来）与 `c_i, β_i` ——正是 Phase 1 的冻结集 `phase_step_frozen_names(1) = {"c_i", "beta_i", "W_K", "W_V", "b"}`。所以「not back-propagated」与「`L_lb` 计入 `L_total`」可以同时成立：Phase 1 里没有任何**可训练参数**能收到 `L_lb` 的梯度，因为它的整条路径都在冻结集里。
- **A1-03**：`Req 14` 的 Phase 3 写 "(only `β_i` is unfrozen)"，被读成「Phase 3 的 `β_i` 有非零梯度」。**事实**：`gamma_reset_for_phase2() = 0.0` ⇒ `β^param(0) = 0.1 + 31.9·σ(0) = 16.05 > phase_beta_max(3, 55_999) = 15.9996`，上钳位全程饱和 ⇒ `∂β^eff/∂γ ≡ 0`（已被 `wayfinder` `#req-24` Scenario（`openspec/specs/wayfinder/spec.md:729`）钉住，且归档 change `2026-10-04-phase2-gamma-reset-ramp-closure` 的 D1 已裁定接受该 ramp）。故「unfrozen」说的是**参数组成员资格**（`phase_step_frozen_names(3) = {"c_i"}`），不是「有梯度」。

两处都只需把 `Req 14` 的措辞改成事实陈述；**不改** `src/decompmoe/loss.py`、`tests/test_loss.py`、`decompmoe-skeleton` `Req 11`（它们与 `Req 12` 一致，是正确的）。

## What Changes

- `wayfinder` `Req 14`（`openspec/specs/wayfinder/spec.md:368`）两处措辞：
  - Phase 1："with `L_lb` logged but not back-propagated;" → "with `L_lb` logged (the `α · L_lb` term stays in `L_total` per `Req 12` `#req-12`; its gradient path runs only through `P_i` into `(c_i, β_i, W^{K}, W^{V}, b)` — exactly the set frozen in this phase — so no trainable parameter receives an `L_lb` gradient);"
  - Phase 3："(only `β_i` is unfrozen)" → "(only `β_i` leaves the frozen set — parameter-group membership, not a nonzero gradient: per `Req 24` `#req-24` the Phase-2/3 upper clamp saturates, so `∂β^eff/∂γ ≡ 0` through Phase 3)"

## Capabilities

### New Capabilities

（无）

### Modified Capabilities

- `wayfinder`: req-14

## Impact

- **Affected**：`openspec/specs/wayfinder/spec.md`（仅 `Req 14` 一句内两处括号措辞）
- **Not affected**：`src/decompmoe/loss.py`、`tests/test_loss.py`、`decompmoe-skeleton` `Req 11`、`wayfinder` `Req 12`、`Req 24`（它们是对的）；无行为变化
- **Evidence**：`.pi/loop/runs/2026-12-24-spec-code-readiness-2026-12-24-A-1.md`（explorer 读数：`β^param(0) = 16.05`、`phase_beta_max(3, 55_999) = 15.9996`、`phase_step_frozen_names(1) = {"c_i","beta_i","W_K","W_V","b"}`、`‖∂L_total/∂p_per_expert‖₂ = 0.0141421`）
- **Risk**：纯措辞改动；`Req 14` 的时效、相位边界、冻结集等数值条款一律不动
