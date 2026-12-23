## Context

`spec-code-readiness-2026-12-24` 报告把 `wayfinder` `Req 14`（`openspec/specs/wayfinder/spec.md:368`）里的两处措辞读成冲突：

- A1-02：`Req 14` Phase 1 说 "`L_lb` logged but not back-propagated"，而 `skeleton` `Req 11` / `loss.py` 无条件把 `α·L_lb` 计入 `L_total`。
- A1-03：`Req 14` Phase 3 说 "(only `β_i` is unfrozen)"，而 `gamma_reset_for_phase2() = 0.0` 让 Phase 2–3 的 `β^eff` 上钳位全程饱和。

## Decisions

### D1 — A1-02：保留 `L_lb ∈ L_total`（不动代码/skeleton），把 `Req 14` 改成事实陈述

事实链（HEAD `13f35de` 复验）：
- `wayfinder` `Req 12`（`openspec/specs/wayfinder/spec.md:318`）：`L_total = L_CE + α · L_lb + λ(t) · L_sep`，无相位例外；其 Scenario「L_lb gradient flows through P_i」写 `L_total` 反传时 `∂L_lb/∂P_i ≠ 0`。
- `decompmoe-skeleton` `Req 11` Scenario（`openspec/specs/decompmoe-skeleton/spec.md:256`）：`L_lb` 的贡献是 `0.01 · 1.0 = 0.01` "regardless of phase"。
- `src/decompmoe/loss.py::L_total`（`:139`）`L_total_t = L_CE + L_lb + L_sep` 无条件计入；`tests/test_loss.py` 用 `phase=1` 断言 `L_lb == 0.01`。
- `L_lb = N_e · Σ_i f_i.detach() · P_i`，`P_i = (1/T)·Σ_t p_i(C_t)`，`p_i = local_softmax(β(C_tᵀ c_i − 1))`；`C_t = extract_C(K, V)` 由 `K, V`（即 `W^K, W^V, b`）决定。所以 `L_lb` 的可微路径只经过 **`P_i → logit → C(V, W^K, W^V, b)` 与 `c_i, β_i`** ——正好是 `phase_step_frozen_names(1) = {"c_i", "beta_i", "W_K", "W_V", "b"}`（`src/decompmoe/schedule.py:71`）。

⇒ Phase 1 里**没有任何可训练参数**能收到 `L_lb` 的梯度。把 `α·L_lb` 留在 `L_total` 与「Phase 1 不用 `L_lb` 训练」并不矛盾；矛盾只在不准确的措辞。所以：**不动 `loss.py` / `tests/test_loss.py` / `skeleton` `Req 11` / `wayfinder` `Req 12`**，只把 `Req 14` 的 Phase 1 句改成「`L_lb` 计入 `L_total`（`Req 12`），其梯度路径只落在本相位冻结集内，故无可训练参数收到其梯度」。

被否决替代：按 `Req 14` 字面把 `phase == 1` 的 `L_lb` 从 `L_total` 剔除 → 与 `Req 12` 正文及其 Scenario、`skeleton` `Req 11` Scenario、`loss.py`、`tests/test_loss.py` 四处冲突，且会造一份无参数收益的行为改动（梯度本就被冻结集挡住）。

### D2 — A1-03：接受归档 change 的 D1 裁决，措辞改成「参数组成员资格」

事实链：
- `gamma_reset_for_phase2() = 0.0`（`src/decompmoe/schedule.py:134`），`β^param(0) = 0.1 + 31.9·σ(0) = 16.05`。
- `phase_beta_max(3, 55_999) = 15.9996` ⇒ 上钳位饱和 ⇒ `∂β^eff/∂γ ≡ 0`（Phase 2–3）——已由 `wayfinder` `Req 24` Scenario（`openspec/specs/wayfinder/spec.md:729`）钉住。
- 归档 change `2026-10-04-phase2-gamma-reset-ramp-closure` 的 design.md D1 已裁定：ramp 保留，γ 梯度通路自 Phase 4 起存在，「冻结集描述的是参数组成员资格」。

⇒ `Req 14` Phase 3 的 "(only `β_i` is unfrozen)" 改为「只有 `β_i` 离开冻结集 —— 参数组成员资格，不是非零梯度；`Req 24` 的 Phase 2–3 上钳位饱和使 `∂β^eff/∂γ ≡ 0`」。不重开该 change 的 Open Question（不引入独立 `β^op(t)`）。

### D3 — 不越 capability，不改 `skeleton` `Req 13`（冻结集的同名陈述）

`decompmoe-skeleton` `Req 13`（`openspec/specs/decompmoe-skeleton/spec.md:349`）在列举 `phase_step_frozen_names` 时写「`{"c_i"}` for phase 3 — `beta_i` is unfrozen」——它描述的是**返回集合**的成员（`beta_i ∉ set`），与 `phase_step_frozen_names(3) = {"c_i"}` 一致，不构成「有梯度」的声称；不改。