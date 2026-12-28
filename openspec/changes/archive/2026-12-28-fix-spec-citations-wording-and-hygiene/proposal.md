# Proposal

## Why

The live specs contain three classes of defects that make the truth source read worse than the code it describes: `decompmoe-skeleton` `#req-4` binds its `Protocol` methods to the wrong capability's `Req 3 / 4 / 16 / 17 / 18` titles (a mechanical title expansion from `2fb0e42`), `wayfinder` `#req-25` promises a "production-ready" visualization toolchain while the skeleton only defines six Protocol stubs, and seven punctuation glitches remain in `wayfinder` prose. In addition, two governance artifacts carry debt: `decompmoe-skeleton` `#req-23` is an audit-conclusion requirement rather than behavior, and `wayfinder` `#req-34` is a pure Source-field lint rule held outside `governance` by an exemption in `SOURCE_EXEMPTIONS`.

These are spec-level defects, not implementation offsets: the Python skeleton and `src/decompmoe/` match the current contracts. Correcting the source of truth now prevents downstream readers and citation guards from treating wrong bindings and stale governance text as normative.

## What Changes

- **Fix `decompmoe-skeleton` `#req-4` cross-capability citations**: qualify the Protocol method requirements as `wayfinder` `Req 3` (`Post-FFN Geometric Mount Point`), `Req 4` (`Layer-Wise Head-Aggregated Routing`), `Req 16` (`Prefill And Decode Share The Same Algorithm`), `Req 17` (`Stateless Per-Frame C Recomputation`), and `Req 18` (`Hardware And Kernel Friendliness`); fix the later `kv_cache_c` parenthetical so it cites `wayfinder` `Req 16 / 17` instead of the local skeleton `Centroid Driver` titles. The Scenarios and method signatures stay unchanged.
- **Align `wayfinder` `#req-25` with the Protocol-stub boundary**: replace "production-ready visualization toolchain" with a spec-level six-module visualization interface contract; point to `decompmoe-skeleton` `#req-14` (`Six Visualization Module Protocol Stubs`) and `src/decompmoe/viz.py`; state that executable implementations are deferred (`CLAUDE.md` §7). Update the `Toolchain completeness` Scenario text without changing the Requirement's contract surface beyond what the skeleton already defines.
- **Clean seven punctuation glitches in `wayfinder`**: remove the duplicated `CUDA / /` and the stray `` ;` `` fragments in the six affected Requirements (`Standard SwiGLU FFN Expert`, `No Shared Expert (Pure Geometric Routing)`, `Hybrid Three-Layer Phase Triggers`, `Prefill And Decode Share The Same Algorithm`, `Stateless Per-Frame C Recomputation`, `Six-Module Visualization Toolchain`).
- **Remove the audit-conclusion Requirement `decompmoe-skeleton` `#req-23`** (`No decompmoe-skeleton spec changes required for cycle-12 finding 1 closure`): it records a past audit's no-op decision rather than system behavior. **BREAKING (spec anchor)**: the `#req-23` anchor is removed; update the shared-id governance Scenario from `req-1..req-23` to `req-1..req-22` and the skeleton verbatim-claims guard accordingly.
- **Migrate `wayfinder` `#req-34` (`Source Field Format Invariant for OpenSpec Specs`) to `governance`** as a new governance Requirement (`req-gov-19`) with the required `` `CLAUDE.md` `` Source lineage: the rule is a `CLAUDE.md` §3/§6 governance rule, not a wayfinder-ticket behavior. **BREAKING (spec anchor)**: remove `#req-34` from `wayfinder`, update the `wayfinder` `#req-7` Scenario citation from "lint req-34" to the governance anchor, retire the `("wayfinder", "req-34")` `SOURCE_EXEMPTIONS` entry, and update the governance migration-reference prose and dependent lint/test comments.

## Capabilities

### New Capabilities

- None.

### Modified Capabilities

- `decompmoe-skeleton`: `Wire-Level Contracts` (`#req-4`) citation binding repair; removal of the audit-conclusion Requirement `#req-23`.
- `wayfinder`: `Six-Module Visualization Toolchain` (`#req-25`) wording and stub hand-off; punctuation cleanups in the six Requirements listed above; `Isotropic Squared-Chord Distance And Bounded Beta` (`#req-7`) citation update after `#req-34` migration; removal of `Source Field Format Invariant for OpenSpec Specs` (`#req-34`).
- `governance`: add `Source Field Format Invariant for OpenSpec Specs` (`#req-gov-19`, migrated from `wayfinder` `#req-34`); update `Cross-Reference Anchor Contract` (`#req-gov-6`) shared-id range after skeleton `#req-23` removal; update the capability Purpose migration-reference prose.

## Impact

- **Specs**: `openspec/specs/decompmoe-skeleton/spec.md`, `openspec/specs/wayfinder/spec.md`, `openspec/specs/governance/spec.md`; change deltas under `openspec/changes/fix-spec-citations-wording-and-hygiene/specs/`.
- **Lint / governance**: `scripts/lint_no_source_field_drift.py` (`SOURCE_EXEMPTIONS` entry removal and comment), `scripts/lint_no_line_pointers.py`, `scripts/lint_pointer_detector.py` comment/citation text where they name the removed anchors; anchor ledger verification after the live-spec edits.
- **Tests**: `tests/test_skeleton_verbatim_claims.py` (remove `_REQ23` dependency and mirror test), `tests/test_lint_no_source_field_drift.py` (req-34 fixtures/docs), `tests/test_lint_req_gov_6_citation.py` and `tests/test_lint_no_line_pointers.py` (comment/fixture expectations where they hard-code the removed anchor/live-tree notes), plus the live-tree lint tests (`test_live_peer_specs_have_zero_unbound_references`, `test_main_is_green_on_the_live_tree`, source-field presence/registry checks).
- **Compatibility**: no `src/decompmoe/` behavior or public Python symbol changes. Specification readers and tests that cite `wayfinder` `#req-34` or `decompmoe-skeleton` `#req-23` must migrate to `governance` `#req-gov-19` or drop the removed audit Requirement; write the anchor ledger with explicit `--expect-new req-gov-19` so a swallowed new anchor is detected, and verify the removals from the REMOVED deltas and live-spec absence (the pre-archive baseline cannot record pre-apply removals; see design.md Risks).
