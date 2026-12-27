# Spec Delta

## MODIFIED Requirements

### Requirement: Loss Composition With Staged Lambda

The package SHALL provide `L_total(task_logits, targets, f_per_expert, p_per_expert, c_centroids, phase, step, *, cfg=None, total_steps: int = 100_000) -> LossParts` returning a dataclass with `.L_CE`, `.L_lb_raw`, `.L_sep_raw`, `.L_lb`, `.L_sep`, `.L_total` fields (`cfg` is optional — `N_e` is read from `cfg.N_e` when supplied and otherwise falls back to the routing-tensor width `f_per_expert.shape[-1]`; `total_steps` defaults to `100_000` and is threaded into the `λ(t)` schedule exactly as `schedule.phase_id` and `schedule.phase_beta_max` consume it; `total_steps < 2` has a zero or negative Phase-4 window and MUST raise `ValueError` from the λ schedule). The constants SHALL be: `α = 0.01` (Switch-style fixed weight on `L_lb`), `r_ramp = 0.20` (Phase-4 ramp duration fraction), `λ(t)` schedule = `0` for `phase ∈ {0, 1, 2, 3}`, cosine ramp `0 → 0.001` over the front segment of `phase == 4` (closed form `λ(step) = 0.5 · (1 − cos(π · u)) · 0.001` with `u = Clamp((step − t_P4_start) / (r_ramp · T_P4), 0, 1)`, where `t_P4_start = schedule.phase_boundaries(total_steps)[3]` and `T_P4 = schedule.phase_boundaries(total_steps)[4] − schedule.phase_boundaries(total_steps)[3]`; at `total_steps = 100_000`: `t_P4_start = 56_000`, `T_P4 = 44_000`, `r_ramp · T_P4 = 8_800`, `λ(56_000) = 0.0`, `λ(60_400) ≈ 5e-4`, `λ(64_800) ≈ 0.001`), and `0.001` fixed for the remainder of `phase == 4` (`u = 1`, `step ≥ 64_800` at the default budget). At `total_steps = 50_000` the Phase-4 step range is `[28_000, 50_000]` and the ramp ends at `32_400` (midpoint `30_200`). In Phase 4 `c_i.requires_grad = True` provides the gradient source for `λ(t)·L_sep`; in Phases 0–3 `c_i.requires_grad = False` and `λ(t) == 0`. The `L_lb` closed form MUST be `L_lb = N_e · Σ_i f_i.detach() · P_i`, where `P_i = (1/T) · Σ_t p_i(C_t)` is the per-expert differentiable soft routing probability; gradient MUST flow through `P_i` and be blocked through `f_i.detach()`. The previous "verified by source grep" acceptance is incorrect (permits any expression containing `.detach()`); it MUST be replaced by the testable invariant `∂L_lb / ∂P_i ≠ 0` AND `∂L_lb / ∂f_i ≡ 0`. `L_sep` SHALL equal `(‖CᵀC‖_F² − N_e) / (N_e · (N_e − 1))` (canonical Frobenius form); the `Σ_{i<j}` equivalent form MUST use factor `2/(N_e(N_e − 1))` — the factor `1/(N_e(N_e − 1))` is INCORRECT and MUST NOT appear. (The `L_lb` / `L_sep` / `λ(t)` closed forms above are mathematically equivalent to the corresponding expressions in `wayfinder` Req 12; this Requirement does not restate the total-loss composition formula `L_CE + α·L_lb + λ(t)·L_sep`, and it is NOT a verbatim copy.)

**Gradient accumulation and multi-layer aggregation**: Under gradient accumulation over `G` micro-batches with token counts `T_b` and weights `w_b = T_b / Σ_{b'} T_{b'}` (equal lengths give `w_b = 1/G`), the `L_lb` statistics MUST be the global-batch weighted means `f̄_i = Σ_b w_b f_i^b` and `P̄_i = Σ_b w_b P_i^b` with `L_lb = N_e · Σ_i f̄_i.detach() · P̄_i` evaluated once per optimizer step; per-micro-batch averaging differs by the covariance bias `N_e Σ_i Cov^w_b(f_i, P_i)` where `Cov^w_b(f_i, P_i) = Σ_b w_b (f_i^b − f̄_i)(P_i^b − P̄_i)` and MUST NOT be substituted (`wayfinder` `#req-12`). For `L` layers, `L_lb` and `L_sep` aggregate by the arithmetic mean `(1/L) · Σ_l L_lb^l` and `(1/L) · Σ_l L_sep^l`, not by a sum (at `L = 4` a sum would multiply the effective auxiliary weight by 4×). **Hand-off note**: `L_total` in `src/` accepts a single-layer `c_centroids`; accumulation and multi-layer aggregation bind the downstream training loop (formalize-only, `CLAUDE.md` §7).

#### Scenario: Alpha pinned to 0.01
- **WHEN** `L_total(...)` is evaluated with uniform `f = P = 1/N_e`
- **THEN** `L_lb_raw = N_e · Σ (1/N_e) · (1/N_e) = 1.0` exactly and the `L_lb` contribution equals `0.01 · 1.0 = 0.01` exactly regardless of phase

#### Scenario: Lambda zero in phases 1 and 2
- **WHEN** `phase ∈ {1, 2}`
- **THEN** the `L_sep` contribution equals `0.0` within `abs=1e-12` (i.e. `λ(t) == 0`)

#### Scenario: Lambda zero in phase 0 and phase 3
- **WHEN** `phase == 0` or (`phase == 3` and `step ∈ {26_000, 41_000, 55_999}`, the former ramp steps)
- **THEN** the `L_sep` contribution equals `0.0` within `abs=1e-12` (i.e. `λ(t) == 0`); the Phase-3 ramp is removed and relocated to the front of Phase 4 (the live endpoints are pinned in `Lambda cosine ramp endpoints in phase 4`)

#### Scenario: Lambda cosine ramp endpoints in phase 4
- **WHEN** `phase == 4` at `total_steps = 100_000` and `step ∈ {56_000, 60_400, 64_800, 100_000}` (phase boundary, ramp midpoint, ramp end, near-end)
- **THEN** `λ(56_000) == 0.0`, `λ(60_400) ≈ 5e-4` (`0.5 · (1 − cos(π/2)) · 0.001`), `λ(64_800) ≈ 0.001`, and `λ(100_000) == 0.001`

#### Scenario: Lambda ramp rescales with total_steps
- **WHEN** `phase == 4` at `total_steps = 50_000`, whose Phase-4 step range is `[28_000, 50_000]` (`T_P4 = 22_000`, `r_ramp · T_P4 = 4_400`), and `step ∈ {28_000, 30_200, 32_400}`
- **THEN** `λ(28_000) == 0.0`, `λ(30_200) ≈ 5e-4`, and `λ(32_400) ≈ 0.001`; the ramp recomputes `t_P4_start` and `T_P4` from `schedule.phase_boundaries(total_steps)` rather than hard-coding the 100K steps

#### Scenario: Lambda fixed in phase 4
- **WHEN** `phase == 4` and `step ≥ 64_800` at `total_steps = 100_000` (the post-ramp tail)
- **THEN** `λ(t) == 0.001` constant across `step` (including `step = 100_000`)

#### Scenario: Phase-4 L_sep gradient path
- **WHEN** `L_total` is evaluated at `phase = 4`, `step = 60_400` with `c_centroids` a leaf tensor having `requires_grad = True` at a generic non-orthogonal configuration
- **THEN** `L_sep` equals `λ(60_400) · L_sep_raw` and `∂L_sep/∂c_centroids` is non-zero; at `phase = 3`, `step = 41_000`, `λ == 0` makes the `L_sep` contribution identically zero

#### Scenario: L_sep closed form
- **WHEN** `c_centroids ∈ R^{N_e × d_c}` is on the unit sphere AND forms an orthogonal basis (e.g. `c = I_d` truncated to `N_e` rows when `N_e = d_c`)
- **THEN** `L_sep == (‖CᵀC‖_F² − N_e) / (N_e · (N_e − 1)) == 0.0` exactly (within `abs=1e-12`)

#### Scenario: L_lb gradient flows through P_i only
- **WHEN** `L_lb` is back-propagated
- **THEN** `∂L_lb / ∂P_i ≠ 0` (differentiable through `P_i`) and `∂L_lb / ∂f_i ≡ 0` (blocked by `.detach()`)

#### Scenario: accumulation uses global-batch statistics and layer mean
- **WHEN** `G` micro-batches are accumulated into one optimizer step and `L = 4` layers each produce `L_lb^l`, `L_sep^l`
- **THEN** `L_lb` uses the global-batch weighted means `f̄_i`, `P̄_i` (identity difference = `N_e Σ_i Cov^w_b(f_i, P_i)`) and the layer aggregate is the mean over layers (`(1/L) · Σ_l`), not the sum
