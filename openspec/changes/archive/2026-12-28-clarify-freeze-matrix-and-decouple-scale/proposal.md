# Proposal

## Why

The live `wayfinder #req-14` schedule specifies the routing-chain freeze helper (`phase_step_frozen_names`) and Phase-1 non-expert freezing, but it does **not** state the complete five-phase model-wide freeze matrix: in particular, Phase 2 and Phase 3 freeze of the Expert FFNs (`W_g, W_u, W_d`) and of the non-routing backbone is only implicit in historical ticket `A6b-1`. At the same time, the `4070 8 GB MVP` framing in `#req-11` and the implicit assumptions around `#req-19` / `#req-21` let one reference experiment instance reach back into architectural definitions, and `#req-27` states no explicit boundary between optimizer semantics and experiment-specific resource choices.

This change closes the freeze-matrix gap, records the two mount-topology applicability conditions structurally (without an `MVP` label), and separates the Reference Instantiation hyperparameters from architecture-level obligations.

## What Changes

- **Full five-phase freeze matrix** (`wayfinder #req-14`, `decompmoe-skeleton #req-13`):
  - Add the normative Phase × module matrix: Phase 0 all frozen; Phase 1 Expert FFN train, Router `W_proj` / `gamma` / `c_i` / Backbone frozen; Phase 2 Expert FFN frozen, Router `W_proj` train, `gamma` frozen, `c_i` EMA, Backbone frozen; Phase 3 Expert FFN frozen, Router `W_proj` train, `gamma` train, `c_i` EMA, Backbone frozen; Phase 4 all train (with `c_i` driver-only gradient source).
  - State explicitly that `phase_step_frozen_names(phase)` remains the **routing-chain-only** helper and is unchanged; `phase_step_frozen_names(2)` / `(3)` do not include Expert FFN or backbone names; the training loop enforces the full-model matrix.
  - Record that Phases 1–4 use the unified Top-k sparse routing contract (`Req 9`), superseding the historical `A6b-1` Phase-1 "all experts receive full data" reading.
- **Topology applicability boundary** (`wayfinder #req-3`, `#req-19`, `#req-21`):
  - Make explicit that topology (i) (replace the Dense FFN sublayer) is the canonical architecture satisfying the no-shared-branch rule of `#req-21` and the active-core 1:1 parity of `#req-19` when `d_ffn^Dense = k · d_ffn^Expert`.
  - Explicitly scope optional topology (ii) (after-Dense-FFN mount, from the A2-02 decision and the user-approved Change 3 decision) as an extension with a resident Dense FFN branch; topology (ii) is **not** subject to the `#req-21` no-shared-branch constraint or the `#req-19` 1:1 replacement parity, and its dense-branch parameters/FLOPs are outside the `#req-11` reference totals.
- **Reference Instantiation decoupling** (`wayfinder #req-11`, `#req-27`):
  - Reclassify `#req-11` as a non-architectural **Reference Instantiation** parameter table (historical title retained for citation stability): the normative layer is the dimension-parameterized formulas/relationships; `d_model=1024, N_e=16, ...`, `452 M / 100 M`, `4070 8 GB` are reference values, not constraints on other configurations. State that the reference totals apply to topology (i); topology (ii) adds the dense branch contribution.
  - In `#req-27`, state that the spec pins optimizer **algorithm and parameter-group semantics** only (`gamma`/`rmsnorm_gain`/biases no-decay, `c_i` absent from AdamW, `gamma`-only momentum reset); 8-bit AdamW, activation/gradient checkpointing, and GPU memory budgets are experiment-configuration concerns and are not normative architectural requirements.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `wayfinder`: `Post-FFN Geometric Mount Point` (`#req-3`), `4070 MVP Hyperparameter Set` (`#req-11`, reclassified as Reference Instantiation), `Five-Phase Time-Driven Schedule` (`#req-14`), `Six Baseline Set On 4070 MVP` (`#req-19`), `No Shared Expert (Pure Geometric Routing)` (`#req-21`), and `CentroidDriver Dual-Channel Architecture Contract` (`#req-27`).
- `decompmoe-skeleton`: `Standard SwiGLU Expert With No Shared Branch` (`#req-10`) — scope the `ExpertPool` no-shared-slot rule for topology (ii)'s block-level Dense branch; `Five-Phase Schedule State Machine` (`#req-13`) — align the helper-scope and full-model freeze-matrix pointer while keeping `phase_step_frozen_names` return sets unchanged.

## Impact

- **Specs**: `openspec/specs/wayfinder/spec.md` (`#req-3`, `#req-11`, `#req-14`, `#req-19`, `#req-21`, `#req-27`), `openspec/specs/decompmoe-skeleton/spec.md` (`#req-10`, `#req-13`).
- **Code/API**: no `src/` change is planned: `phase_step_frozen_names` keeps its exact return sets; `MVPConfig` reference defaults and public exports are unchanged.
- **Tests**: existing exact-set tests and `tests/test_spec_citation_integrity.py` title assertions remain valid because `#req-11` / `#req-19` titles are retained; one stale `tests/test_schedule.py` docstring is synchronized to the full-model matrix wording; spec-text validation and the normal gate/archive process are required after apply. No runtime training loop exists in `src/` (`CLAUDE.md` §7); the full freeze matrix binds the downstream training loop.
- **Authorization record**: topology (ii) is an optional extension recorded from archived A2-02 design D2 and explicitly approved by the user's Change 3 plan; this change's Decision 2 is the explicit `CLAUDE.md` §6 decision record for the `#req-21`/`#req-19` topology-(ii) exemption. Historical tickets `A2-1` (replace-FFN) and `A5-2` (no shared expert) remain the earlier state; downstream implementation must cite this change.
