# Proposal

## Why

The CentroidDriver's numeric contract is written against a data shape the implementation does not use, and the mismatch has already produced one real defect.

**`n_i` is defined four times as an integer top-k count** — `n_i = |T_i| = Σ_t I[i ∈ Top-k(C_t)]` — in `wayfinder` req-6 (`:108`), `wayfinder` req-22 (`:638`), `decompmoe-skeleton` req-16 (`:405`) and req-18 (`:458`). The implementation and every test fixture instead pass a **soft assignment**: `src/decompmoe/extraction.py:150` documents `mask` as "soft assignment per token" and `tests/test_extraction.py:458` / `:539` construct it as `torch.softmax(torch.randn(T, N_e), dim=-1)`. So `n_i = Σ_t p_{t,i}` is a real number, not a count.

This is the proximate cause of the defect closed earlier today in the working tree: an implementer who reads "integer count" concludes `n_i ≥ 1` whenever `n_i > 0`, and therefore writes a denominator that is a no-op on exactly the wrong domain. `clamp_min(1.0)` under-scaled the masked mean by the factor `n_i` for `0 < n_i < 1` — the regime of a **dying expert**, which is precisely what `safeguards.should_resurrect` exists to manage. Measured output deviation was `0.0662`; the spherical invariant held on both sides, so no norm-based test could see it.

**Separately, the spherical re-projection invariant is unsatisfiable as written.** `decompmoe-skeleton` req-16 Invariant 2 and req-17 both state a dimension-independent `max_i |‖c_i‖₂ − 1.0| < 10⁻⁷` with **no arithmetic frame**. In float32 — the dtype the model actually runs in — one `normalize` round-trip carries error `1.1920928955078125e-07`, already above the threshold. The identity itself violates the invariant; `test_spherical_norm_is_strictly_one` passes only because its fixture happens to land underneath it.

Neither problem is new to this cycle: both were surfaced while re-verifying ledger entries FIX-003 and FIX-004, and the repo already contains a **complete, correct treatment** of the second one in req-19, which states that the heading's "equals 1.0" is a DISPLAY FORM, that the bound is dimension-dependent, and that no dimension-independent constant bound exists. req-16 / req-17 never received that treatment.

## What Changes

1. **`n_i` redefined as soft assignment mass** in all four locations, from `n_i = |T_i| = Σ_t I[i ∈ Top-k(C_t)]` to `n_i = Σ_t p_{t,i}`. The empty-cell semantics are **unchanged and provably so**: under non-negative weights `n_i = 0` if and only if `p_{t,i} = 0` for every `t`, so both readings coincide exactly on the `n_i = 0` branch — the only branch any existing invariant constrains. The two readings diverge only for `n_i > 0`, where Invariant 1 currently says nothing.

2. **Spherical re-projection invariant gains an explicit float32 arithmetic frame** and a bound that float32 can actually meet, in all four places it is currently stated: `wayfinder` req-6 Scenario "Spherical re-projection holds after every update", `wayfinder` req-23 (the owning Requirement for Phase 1–4, both body and Scenario), `decompmoe-skeleton` req-16 Invariant 2, and req-17's `test_spherical_norm_is_strictly_one` Scenario. Measured at the frozen MVP width `d_c = 16`: one driver step `5.96e-08` (0.50 × eps32), two driver steps and the bare `normalize` round-trip `1.1920928955078125e-07` (1.00 × eps32).

3. **The relaxed constant is scoped to the frozen width and marked non-generalizable.** `< 3×10⁻⁷` is an empirical envelope at `d_c = 16`, roughly **1.7×** the observed worst case (`1.7881393432617188e-07`, itself 1.5 × eps32) but about 5× *tighter* than req-19's own dimension-dependent float32 envelope `d_c · eps32 = 1.91e-06`. It is defensible only because `d_c` is frozen at 16; the delta therefore states the width it holds at and carries req-19's warning that no dimension-independent constant bound exists. Without that scoping the constant would assert something req-19 explicitly refutes.

4. **Every `‖c_i‖₂ ≡ 1.0` display form is marked as such** — `wayfinder` req-6 and req-23, and `decompmoe-skeleton` req-18's driver invariant and Phase-0 caller precondition — applying req-19's existing convention rather than inventing a new one. The two req-18 sites state no number of their own and will point at the owning bound rather than restate it, so the four sites cannot drift apart again.

Not breaking: no API signature changes, no requirement is removed, and every pre-existing empty-cell and near-zero-fallback obligation is carried over verbatim.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `wayfinder`: **req-6** (`:108` `n_i` definition, `:110` and `:128` the spherical bound and its Scenario), **req-22** (`:638` `n_i` definition), **req-23** (`:654` body bound, `:660` Scenario bound) — `n_i` redefined as above; the spherical re-projection invariant given a float32 frame with a width-scoped relaxed bound.
- `decompmoe-skeleton`: **req-16** (`:405` `n_i` definition, `:407` Invariant 2 bound), **req-17** (`:438` `test_spherical_norm_is_strictly_one` Scenario bound), **req-18** (`:452` Phase-0 caller precondition, `:458` `n_i` definition and the `m_i` masked-mean wording) — `n_i` redefined as above; the spherical bound given its float32 frame, and req-18's two display-form sites marked as such and pointed at the owning bound.

**Six Requirements across two capabilities.** `req-19` is the in-repo precedent for the bound's discipline and is **not** modified.

## Impact

- **Specs**: two capability deltas. Four `n_i` definition sites; four bound statements; four `≡ 1.0` display-form sites. `req-19` is read as precedent, never edited.
- **Code**: none required. The `clamp_min(1.0)` → `torch.where(n_i > 0, n_i, ones)` change and its deterministic regression test (`test_centroid_driver_masked_mean_below_unit_soft_mass`) already landed uncommitted in the working tree at HEAD `a87c3dc`; that change is bit-identical to the original for `n_i ≥ 1` and `n_i = 0`, so it holds under either reading of `n_i`.
- **Tests**: `test_spherical_norm_is_strictly_one` must assert the new bound and stop relying on a fixture that happens to land under it. `tests/test_sphere.py::test_spherical_l2_normalize_residual_dimension_dependent_bound` (`:1475`) is the existing in-repo precedent for guarding this class of bound across widths and both float frames.
- **Lint**: `scripts/run_gates.py` remains the gate; `req-gov-1` requires every new or amended Requirement to carry a `**Source:**` ticket back-link, and `req-gov-10` governs the anchor ledger write → archive → compare → surgical-restore sequence.
- **Audit trail**: recorded in `.audit/gradual-review-2026-10-07/lists/direct-fixes.md` under FIX-003 (`NARROWED`) and FIX-004 (`ENTRY_MISSTATED`). That directory is git-ignored (`.gitignore:37`), so the ledger itself carries no git provenance.
