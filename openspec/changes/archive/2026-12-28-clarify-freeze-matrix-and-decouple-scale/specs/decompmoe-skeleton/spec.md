# Spec Delta

## MODIFIED Requirements

### Requirement: Standard SwiGLU Expert With No Shared Branch

The package SHALL provide `SwiGLUExpert(cfg) -> nn.Module` whose `forward(x)` computes `(SiLU(x W^g) ⊙ x W^u) W^d`. The `SwiGLUExpert` forward signature SHALL accept ONLY `x` (no `C`, no `c_i`, no router-derived signal). The package SHALL provide `ExpertPool(cfg) -> nn.Module` whose only public attribute is `experts: nn.ModuleList[SwiGLUExpert]` — NO `shared` attribute, NO shared-expert slot, NO plain-Python `list` (the container MUST be `nn.ModuleList` so `ExpertPool.parameters()` reaches the per-expert `W^g, W^u, W^d`). `ExpertPool(MVPConfig())` MUST satisfy `sum(p.numel() for p in pool.parameters()) == N_e · 3 · d_model · d_ffn == 16 · 6_291_456 == 100_663_296` exactly. The `experts` module SHALL NOT import `torch.utils.cpp_extension` or `triton`. (Restates master `wayfinder` Req 9 Standard SwiGLU FFN Expert and `wayfinder` Req 21 No Shared Expert (Pure Geometric Routing); it is not a verbatim copy.)


**Topology scope** — The `ExpertPool` no-shared-slot rule applies to routed experts under both mount topologies. In optional topology (ii) (after-Dense-FFN, `wayfinder` `#req-3`), the resident Dense FFN branch is a block-level component outside `ExpertPool` and does not occupy an `ExpertPool` slot; the `ExpertPool` attribute and slot checks below remain unchanged.

**Initialization distribution**: `SwiGLUExpert` MUST initialize each of `W_g`, `W_u`, `W_d` with independent i.i.d. Gaussian entries of mean `0` and standard deviation `0.02` (`N(0, 0.02²)`), independently across the three matrices; no depth-dependent `0.02/√(2L)` rescaling is adopted in MVP (deferral). `SwiGLUExpert` implements this distribution.

#### Scenario: Parameter count per expert
- **WHEN** `SwiGLUExpert(MVPConfig()).parameters()` is summed
- **THEN** the count equals `3 · d_model · d_ffn = 3 · 1024 · 2048 = 6_291_456` exactly

#### Scenario: ExpertPool is an nn.Module with ModuleList
- **WHEN** `ExpertPool(MVPConfig())` is constructed
- **THEN** `isinstance(pool, nn.Module)` is `True` AND `isinstance(pool.experts, nn.ModuleList)` is `True`

#### Scenario: ExpertPool total parameter count
- **WHEN** `sum(p.numel() for p in ExpertPool(MVPConfig()).parameters())` is computed
- **THEN** the count equals `N_e · 3 · d_model · d_ffn = 16 · 6_291_456 = 100_663_296` exactly

#### Scenario: No shared-expert slot
- **WHEN** `ExpertPool(MVPConfig())` is inspected
- **THEN** it exposes `experts` but does NOT expose `shared`, `shared_expert`, or any analogous attribute

#### Scenario: No custom kernel import
- **WHEN** `experts.py` is grepped for `cpp_extension` and `triton`
- **THEN** zero matches

#### Scenario: Topology (ii) Dense branch is outside ExpertPool
- **WHEN** `ExpertPool(MVPConfig())` is used in optional topology (ii) (after-Dense-FFN)
- **THEN** the block-level resident Dense FFN branch is outside `ExpertPool` and does not occupy a shared slot; `ExpertPool` still exposes only `experts`

### Requirement: Five-Phase Schedule State Machine

The package SHALL provide `phase_id(step: int) -> int` returning `0` for `step ∈ [0, 999]`, `1` for `[1_000, 5_999]`, `2` for `[6_000, 25_999]`, `3` for `[26_000, 55_999]`, `4` for `[56_000, 100_000]`. The package SHALL provide `phase_step_frozen_names(phase: int) -> set[str]` returning the **gradient-channel** parameter-name set to freeze per phase (`{"c_i", "gamma", "proj_W_K", "proj_W_V", "proj_b"}` for phase 1; `{"c_i", "gamma"}` for phase 2 — `proj_W_K`/`proj_W_V`/`proj_b` are unfrozen in phase 2 to allow them to train under the EMA; `{"c_i"}` for phase 3 — `gamma` is unfrozen; empty for phases 0/4). Freeze matching MUST compare exact leaf attribute names: for an `nn.Parameter` path `name` the leaf is `name.rsplit(".", 1)[-1]`, and the parameter is frozen iff `leaf in phase_step_frozen_names(phase)`; substring matching (e.g. `"b" in name` or `leaf in some_string`) MUST NOT be used. The package SHALL provide `should_reset_adam(prev_phase: int, next_phase: int) -> bool` returning `True` exactly when `prev_phase == 3 and next_phase == 4`; this boundary flag scopes the AdamW momentum reset to `gamma` only — the caller clears `gamma`'s `exp_avg`, `exp_avg_sq`, and `step` slots and MUST NOT touch any other parameter's optimizer state. The advisory signals (`R_H`, `S_load`, `R_β-sat`, `L_sep/WB`) SHALL be exposed via `advisory_signals(...)` but SHALL NEVER trigger phase transitions (state-machine invariance under perturbed advisory is asserted).

**Frozen-name helper scope**: `phase_step_frozen_names` returns only the **routing-chain** freeze set; it is not a whole-model freeze mask — non-routing parameters (attention, embedding/head, `rmsnorm_gain`, biases) are governed by the training loop's phase policy (see `wayfinder` `#req-14`). **Phase-3 entry gamma reset**: at the Phase 2 → 3 boundary the caller applies `wayfinder` `#req-7` / `#req-14`; every slot with `β^param(γ_i) > 4.0` is reset to `γ_p3_init = ln(3.9/28.0) ≈ −1.971228` while slots with `β^param(γ_i) ≤ 4.0` (Phase-2 resurrected slots in `[1.0, 3.4]`) retain their values; this reset does not change `phase_step_frozen_names(3) == {"c_i"}`. **Full-model freeze matrix pointer**: the full-model Phase × module freeze matrix in `wayfinder` `#req-14` additionally freezes Expert FFNs (`W_g, W_u, W_d`) and the non-routing backbone in Phases 2–3; those names are NOT returned by `phase_step_frozen_names` and MUST be enforced by the training loop, leaving the helper return sets unchanged. **Hand-off note**: no parameter-registration or optimizer-group consumer exists in `src/` (formalize-only, `CLAUDE.md` §7); the exact-leaf matching rule and the γ-only reset scope bind the downstream training loop (`phase_step_frozen_names` itself is the producer of the name sets).

#### Scenario: Phase boundaries at 100K
- **WHEN** `total_steps == 100_000`
- **THEN** the phase boundaries are `(1_000, 6_000, 26_000, 56_000, 100_000)` and phase `0 / 1 / 2 / 3 / 4` step ratios are `1% / 5% / 20% / 30% / 44%`

#### Scenario: Phase-0 and Phase-4 freeze-name set is empty
- **WHEN** `phase_step_frozen_names(0)` or `phase_step_frozen_names(4)` is called
- **THEN** the result is exactly `set()` in both cases — NOT `frozenset()`, NOT `None`, and NOT a non-empty set. Phase 0 is spherical K-Means seeding and has **no gradient channel at all** (`wayfinder` `#req-6` (Req 6 C Extraction Differentiability And Centroid Lifecycle): "Spherical K-Means seeding (no gradient, no EMA)"; the phase table under `wayfinder` `#req-27` (Req 27 CentroidDriver Dual-Channel Architecture Contract) records `| 0 | K-Means seeding | Frozen (requires_grad=False) | N/A |`), so the freeze-name set is vacuously empty. This is **not** "everything is frozen", which would instead be the full name set. Phase 4 unfreezes the entire gradient channel (wayfinder req-14), so nothing is frozen. Guarded by `tests/test_schedule.py::test_phase_step_frozen_names_phase_0_and_4_empty_set`.

#### Scenario: Phase-1 router freeze
- **WHEN** `phase_step_frozen_names(1)` is called
- **THEN** the result equals `{"c_i", "gamma", "proj_W_K", "proj_W_V", "proj_b"}` (the gradient-channel frozen set; driver channel still updates `c_i` via EMA at `α = 0.90`)

#### Scenario: Phase-2 centroid/gamma freeze
- **WHEN** `phase_step_frozen_names(2)` is called
- **THEN** the result equals `{"c_i", "gamma"}` (gradient-channel frozen; `proj_W_K`/`proj_W_V`/`proj_b` are unfrozen to learn under the driver-channel EMA at `α = 0.95`)

#### Scenario: Phase-3 centroid-only freeze
- **WHEN** `phase_step_frozen_names(3)` is called
- **THEN** the result equals `{"c_i"}` — only `c_i` stays gradient-channel frozen in Phase 3; `gamma` is unfrozen
#### Scenario: Adam reset boundary
- **WHEN** `should_reset_adam(3, 4)` is called
- **THEN** it returns `True`; for every other `(prev, next)` pair it returns `False`; at the `True` boundary the caller resets only `gamma`'s AdamW state (`exp_avg`, `exp_avg_sq`, `step`) and leaves every other parameter's optimizer buffers untouched

#### Scenario: freeze matching uses exact leaf attribute names
- **WHEN** a parameter path such as `experts.0.proj_b`, `router.gamma`, or `router.proj_W_K` is tested against `phase_step_frozen_names(phase)`
- **THEN** the leaf is `name.rsplit(".", 1)[-1]` and membership is exact (`leaf in frozen_set`); a parameter whose leaf merely contains a frozen name as a substring (e.g. `experts.0.bias` or `router.beta_i`; neither is in the Phase-1 set) MUST NOT be considered frozen — note `proj_b` IS in the Phase-1 set by exact leaf equality, not because its spelling contains `"b"`; Phase 1 set is exactly `{"c_i", "gamma", "proj_W_K", "proj_W_V", "proj_b"}`, Phase 2 `{"c_i", "gamma"}`, Phase 3 `{"c_i"}`, Phase 0/4 `set()`

#### Scenario: Phase-3 entry reset preserves the Phase-3 freeze set

- **WHEN** Phase 3 is entered from Phase 2
- **THEN** the caller resets normal slots to `γ_p3_init = ln(3.9/28.0) ≈ −1.971228` while `phase_step_frozen_names(3)` remains exactly `{"c_i"}` and `phase_step_frozen_names(2)` remains `{"c_i", "gamma"}`

#### Scenario: Full-model matrix does not alter helper return sets
- **WHEN** training is in Phase 2 or Phase 3 under the full-model freeze matrix of `wayfinder` `#req-14`
- **THEN** `phase_step_frozen_names(2)` equals `{"c_i", "gamma"}` and `phase_step_frozen_names(3)` equals `{"c_i"}`; Expert FFN and backbone freezing does not add names to these sets and is enforced by the training loop
