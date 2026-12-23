# Spec Delta

## MODIFIED Requirements

### Requirement: Five-Phase Time-Driven Schedule

The system MUST partition training into five phases with the fixed duration ratios `1% / 5% / 20% / 30% / 44%` (i.e., 1 K / 5 K / 20 K / 30 K / 44 K steps under a 100 K total). The phase boundary timestamps MUST be `1 K / 6 K / 26 K / 56 K / 100 K`. Phase 0 MUST be Spherical K-Means seeding (driver Active, gradient Frozen). Phase 1 MUST freeze the gradient channel for `(c_i, β_i, W^K, W^V, b)` and train the expert FFNs only, with `L_lb` logged (the `α · L_lb` term stays in `L_total` per `Req 12` `#req-12`; its gradient path runs only through `P_i` into `(c_i, β_i, W^{K}, W^{V}, b)` — exactly the set frozen in this phase — so no trainable parameter receives an `L_lb` gradient); the driver channel remains Active and executes Masked Spherical EMA at `α = 0.90`. Phase 1 β MUST be 1.0 (fixed). Phase 2 MUST freeze the gradient channel for `(c_i, β_i)` (unfreezing `W^{K, V, b}`), train the router via driver-channel Masked Spherical EMA at `α = 0.95`, with operational `β` ramping `1.0 → 4.0` and Dead Expert Resurrection active. Phase 3 MUST continue router training via driver-channel Masked Spherical EMA at `α = 0.99`, with operational `β` ramping `4.0 → 16.0`, `λ(t)` cosine-ramping `0 → 0.001`, and Loss Spike Defense plus β Saturation Guard active; the gradient channel remains Frozen for `(c_i)` (only `β_i` leaves the frozen set — parameter-group membership, not a nonzero gradient: per `Req 24` `#req-24` the Phase-2/3 upper clamp saturates, so `∂β^eff/∂γ ≡ 0` through Phase 3). Phase 4 MUST unfreeze the entire gradient channel (small learning rate), use Projected SGD + L2 re-projection for `c_i`, switch to the continuous reparameterization `β^eff = 1 + 31 · σ(γ')` (with `γ'` reset on entry for continuity, see Req 7 (Isotropic Squared-Chord Distance And Bounded Beta) Invariant 3), fix `λ = 0.001`, and MUST reset Adam's momentum state at the Phase 3 → 4 boundary.

**Source:** `wayfinder/tickets/A6b-1.md`, change `fix-openspec-doc-bugs` design.md (Decision 2)

#### Scenario: Phase boundary timestamps
- **WHEN** training crosses 1 K, 6 K, 26 K, 56 K, or 100 K steps
- **THEN** the system transitions to Phase 1, 2, 3, 4, or END respectively

#### Scenario: Adam momentum reset on Phase 4 entry
- **WHEN** the schedule enters Phase 4
- **THEN** Adam's first and second moment buffers for all learnable parameters are reset before the first Phase 4 step, and `γ` is reset to `γ' = ln((β_{p3} − 1) / (32 − β_{p3}))` so `β^eff` is continuous at the boundary

#### Scenario: Gradient channel Frozen does not block driver channel
- **WHEN** training is in Phase 1, 2, or 3 with the gradient channel Frozen for the relevant parameter
- **THEN** the driver channel still updates `c_i` via Masked Spherical EMA (Phases 1–3) at the prescribed `α`, while `c_i.requires_grad = False`; `c_i` is NOT registered in the AdamW parameter group
