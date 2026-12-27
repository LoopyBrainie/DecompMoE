# Design

## Context

See `proposal.md` — Why. This worktree is based on the post-Change-1 and post-Change-2 live specs: `wayfinder #req-14` already carries the Phase-3 γ reset and the Phase-4 λ cosine ramp, and `phase_step_frozen_names(phase)` is pinned by exact-set tests to the routing-chain sets (`{"c_i","gamma","proj_W_K","proj_W_V","proj_b"}` for phase 1, `{"c_i","gamma"}` for phase 2, `{"c_i"}` for phase 3, `set()` for phases 0/4). The helper's `Frozen-name helper scope` paragraph explicitly says it is not a whole-model mask, so the current live spec lacks a normative statement that Phase 2 and Phase 3 freeze the Expert FFNs (`W_g, W_u, W_d`) and the non-routing backbone.

`wayfinder/tickets/A6b-1.md` supplies the historical phase table, but it also carries stale Phase-1 "all experts receive full data" and old λ/β-schedule readings; the ticket is advisory. `wayfinder #req-11` currently begins with "for the 4070 8 GB MVP target ... MUST adopt ..." and `#req-27` contains optimizer group semantics without an explicit boundary against experiment-specific resource choices. No training loop, optimizer container, or parameter-registration consumer exists in `src/` (`formalize-only`, `CLAUDE.md` §7); the full-model freeze matrix binds the downstream training loop.

## Goals / Non-Goals

**Goals:**
- Record the complete five-phase model-wide freeze matrix in `wayfinder #req-14` and point skeleton `#req-13` at it without changing `phase_step_frozen_names` return sets.
- State the topology (i)/(ii) applicability conditions structurally in `wayfinder #req-3`, `#req-19`, `#req-21`: topology (i) is the canonical replace-FFN architecture subject to no-shared-expert and 1:1 replacement parity; topology (ii) is an optional after-Dense-FFN extension with a resident Dense branch outside those two constraints.
- Reclassify `wayfinder #req-11` as a parameterized Reference Instantiation (retaining its historical title for citation stability) and scope `#req-27` to optimizer algorithm/group semantics, not experiment resource choices.
- Keep all existing public APIs, code, exact-set tests, and citation-title guards untouched.

**Non-Goals:**
- Do not change `phase_step_frozen_names` or add a new freeze-name helper; do not change `src/`.
- Do not rename `#req-11` or `#req-19` titles, and do not edit governance `#req-gov-1` citations that quote the historical title.
- Do not change `MVPConfig` defaults or skeleton `#req-21`; they remain the Python reference implementation's frozen defaults, not an architecture-scale lock.
- Do not modify A6b-1 ticket text; record its historical reading in the requirement Source annotation only.
- Do not add any experiment-configuration module or implement 8-bit optimizer / checkpointing code.

## Decisions

### Decision 1 — Full-model freeze matrix is a training-loop contract; helper stays routing-only

Add a normative table to `wayfinder #req-14`:

| Phase (baseline: `wayfinder` `#req-14`) | Expert FFN (`W_g, W_u, W_d`) | Router `W_proj` | Router `gamma` | Centroid `c_i` (Driver / Gradient) | Backbone (`Embedding`/`Attention`/`Norm`/non-routing biases) |
|---|---|---|---|---|---|
| 0 | N/A (no gradient channel) | N/A (no gradient channel) | N/A (no gradient channel) | K-Means / N/A (no gradient channel) | N/A (no gradient channel) |
| 1 | Train | Frozen | Frozen (`β = 1.0`) | EMA `α = 0.90` / Frozen | Frozen |
| 2 | Frozen (resurrection hard-write exempt) | Train | Frozen (hard ramp `1 → 4`; resurrection hard-write exempt) | EMA `α = 0.95` / Frozen | Frozen |
| 3 | Frozen | Train | Train (envelope `4 → 16`) | EMA `α = 0.99` / Frozen | Frozen |
| 4 | Train | Train | Train (`[1, 32]`) | Projected SGD / gradient source only | Train |

`phase_step_frozen_names(phase)` remains the exact routing-chain helper described in `wayfinder #req-14` and skeleton `#req-13`; it MUST NOT return Expert FFN or backbone names. Phase 0 is K-Means seeding with no gradient channel, so its matrix cells are `N/A` rather than the helper's full-name freeze set. `Frozen` in the matrix denotes gradient-channel freezing and does not block the Phase-2 resurrection hard-write of Expert FFN weights and `gamma` prescribed by `wayfinder #req-13` (`#req-13`). The training loop is responsible for applying the full-model matrix. This avoids breaking the exact-set tests (`tests/test_phase_lifecycle_and_param_groups_contract.py`, `tests/test_schedule.py`, `tests/test_expert_lifecycle_and_precision_contract.py`) and preserves the existing helper contract.

Also add a uniform-routing clause: Phases 1–4 use the single Top-k sparse routing contract of `Req 9` (`k = 2` at the reference instantiation); Phase 1 has no dense/all-expert dispatch exception. This supersedes the historical A6b-1 Phase-1 "all experts receive full data" reading; the Source annotation records that historical reading while retaining the ticket backlink.

**Backbone assumption (explicitly recorded):** Phase 2 and Phase 3 backbone freezing (`Embedding` / `Attention` / `Norm` / non-routing biases) is a new normative choice made here, not a verbatim A6b-1 clause (A6b-1 names Expert FFN freezing). It is chosen to keep `K, V` and residual distributions stationary while `W_proj` learns the structural mapping; a later change may relax the backbone column without changing the helper return sets.

**Alternative considered:** expand `phase_step_frozen_names` to return full-model names — rejected because it would break exact-set helper contracts and mix routing-chain API with training-loop policy.

### Decision 2 — Topology applicability is structural, not `MVP`-scaled

`wayfinder #req-3` defines the two mount topologies. The delta makes the applicability conditions explicit:

- **Topology (i) — replace-FFN:** canonical architecture; subject to `#req-21` no-shared-expert/no-resident-branch and `#req-19` active-core 1:1 parity when `d_ffn^Dense = k · d_ffn^Expert`.
- **Topology (ii) — after-Dense-FFN:** optional extension originating from the A2-02 decision and the user-approved Change 3 plan; carries a resident full-capacity Dense FFN branch followed by the geometric residual; explicitly **exempt** from `#req-21` no-shared-branch and `#req-19` 1:1 replacement parity. Skeleton `#req-10` scopes its `ExpertPool` no-shared-slot rule to routed experts and records that the topology (ii) Dense branch is a block-level component outside `ExpertPool`.

Parameter/FLOP accounting is made explicit in `#req-11`: topology (ii) adds `P_dense = 3 · d_model · d_ffn^Dense` parameters and `FLOPs_Dense,branch^(l) = 6 · d_model · d_ffn^Dense` active FLOPs per layer, outside the Req-11 reference totals and outside Req-19 parity.

**Authorization record for `CLAUDE.md` §6**: the user's Change 3 plan explicitly authorizes topology (ii) as an optional extension and its exemption from `#req-21`/`#req-19`; this change's Decision 2 is the explicit decision record for that hard-constraint exemption. Archived `2026-12-27-specify-router-block-and-grad-accum` design D2 records the A2-02 user decision adding the after-Dense-FFN mount/norm; historical tickets `A2-1` (replace-FFN) and `A5-2` (no shared expert) remain the earlier state. This change records the decision and does not implement a training configuration.

**Alternative considered:** introduce `MVP` / `non-MVP` labels — rejected because scale labels are precisely what this change removes; structural topology conditions are stable across configurations.

### Decision 3 — Reclassify `#req-11` as Reference Instantiation without title churn

The first paragraph of `wayfinder #req-11` is rewritten to label the requirement as a non-architectural, dimension-parameterized Reference Instantiation table. The normative layer remains the dimension-parameterized closed forms and self-consistency conditions; `1024 / 16 / 2048 / 4 / 452 M / 100 M / 4070 8 GB` are reference values only. The historical title `4070 MVP Hyperparameter Set` is retained so `tests/test_spec_citation_integrity.py:36,408` and `governance/spec.md` citations remain valid. The parity sentence is parameterized as `d_ffn_dense = k · d_ffn`, with `4096` shown as the reference evaluation. Topology (ii) dense-branch terms are explicitly outside the reference totals.

`wayfinder #req-19` retains its historical title too, while its body scopes parity to topology (i) and labels "4070 MVP" in the title as the reference evaluation instantiation. Skeleton `#req-21`'s `MVPConfig` defaults are left unchanged: they are frozen Python reference defaults, not an architecture-scale constraint.

**Alternative considered:** rename `#req-11` / `#req-19` — rejected for this change because the exact-title citation tests and governance citations would need a broader cross-repository migration; the semantic reclassification is achieved without that risk. A later dedicated title-cleanup change can rename them if desired.

### Decision 4 — `#req-27` optimizer scope excludes experiment resource choices

Add an explicit boundary paragraph to `wayfinder #req-27`: the Requirement pins optimizer algorithm and parameter-group semantics only (`gamma` / `rmsnorm_gain` / biases no-decay, `c_i` absent from AdamW, `gamma`-only momentum reset, AdamW for matrices). It does not require or forbid 8-bit AdamW states, activation/gradient checkpointing, or a specific GPU memory budget; those are external concrete training-experiment configuration choices and MUST NOT become normative architecture requirements or override Reqs 3, 11, 13, 14, 19, and 21. Precision isolation (routing-chain FP32, BF16-only AMP) remains governed by `#req-13` and skeleton `#req-12`; experiment configuration MUST NOT relax that policy.

**Alternative considered:** add a "training-experiment configuration layer" to this repository — rejected because no such module exists and this change is formalize-only; the clause delegates rather than inventing a new component.

### Decision 5 — Apply order and verification

After proposal/specs/design approval, apply the delta blocks to live specs in the order `wayfinder #req-3`, `#req-11`, `#req-19`, `#req-21`, `#req-14`, `#req-27`, then skeleton `#req-10`, `#req-13`, and run `openspec validate` plus the project gates. The exact-set tests for `phase_step_frozen_names` and title guards for `#req-11` must remain green without code changes.

## Risks / Trade-offs

- **Topology (ii) vs `CLAUDE.md` §6** → `#req-21` is explicitly scoped to topology (i) and `#req-3`/`#req-11`/`#req-19` record the topology (ii) exception. Authorization record: the user-approved Change 3 plan explicitly authorizes the exemption, archived `2026-12-27-specify-router-block-and-grad-accum/design.md` D2 records the A2-02 user decision adding the after-Dense-FFN mount/norm, and historical tickets `A2-1`/`A5-2` remain the earlier state; downstream implementation must cite this change (Decision 2) as the explicit decision record.
- **Full-model matrix vs helper contract** → keep `phase_step_frozen_names` unchanged and test exact sets; the matrix is normative for the training loop, not the helper. Skeleton `#req-13` states the same boundary.
- **Title/citation guards** → retain `#req-11` and `#req-19` titles and keep all existing source backlinks; verify `tests/test_spec_citation_integrity.py` and the citation lint after archive.
- **A6b-1 staleness** → the ticket has historical Phase-1 full-data and old λ/β-schedule readings; only the freeze-matrix reading is adopted, with the Source annotation recording the supersession; do not rewrite the ticket in this change.
- **Spec description length** → OpenSpec may warn on the existing long `#req-14` / `#req-11` requirement descriptions; under MODIFIED we preserve whole blocks and do not split them, matching the existing project convention.

## Migration Plan

Planning artifacts only. After `/opsx:apply`: archive the delta into the live `wayfinder` and `decompmoe-skeleton` specs via the normal OpenSpec archive flow; verify `openspec validate`, the anchor ledger, `tests/test_spec_citation_integrity.py`, `tests/test_phase_lifecycle_and_param_groups_contract.py`, and the full `uv run pytest` / `uv run python scripts/run_gates.py --change clarify-freeze-matrix-and-decouple-scale`. No `src/` or runtime data migration exists; rollback is a spec-only revert of the delta blocks.
