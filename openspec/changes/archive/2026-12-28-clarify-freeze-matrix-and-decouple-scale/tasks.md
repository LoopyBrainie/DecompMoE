# Tasks

## 1. Preconditions and delta review

- [x] 1.1 Confirm topology (ii) authorization: check that the A2-02 optional after-Dense-FFN extension and the explicit exemption from `wayfinder #req-21` / `#req-19` are authorized under the `CLAUDE.md` §6 explicit-ticket rule; if not authorized, remove the topology (ii) exception sentences from the `#req-3` / `#req-11` / `#req-19` / `#req-21` deltas and record the topology (i)-only wording. Authorization record in `design.md` Decision 2: user-approved Change 3 plan is the explicit §6 decision record; archived `2026-12-27-specify-router-block-and-grad-accum` design D2 records the A2-02 after-Dense-FFN mount/norm decision.
- [x] 1.2 Review the `wayfinder` delta (`#req-3`, `#req-11`, `#req-14`, `#req-19`, `#req-21`, `#req-27`) and skeleton delta (`#req-10`, `#req-13`) against the live requirement headers; verify each MODIFIED block contains the full requirement body/scenarios and the exact existing header title, and that `#req-11` / `#req-19` titles remain unchanged.
- [x] 1.3 Verify the freeze-matrix contract: the delta states Phase 2/3 Expert FFN and backbone freezing, retains `phase_step_frozen_names` routing-chain-only sets, and records Phase 1 Top-k supersession of the historical A6b-1 full-data reading; verify by reading the `#req-14` and `#req-13` delta blocks and checking the exact-set tests remain untouched.

## 2. Spec application and local guards

- [x] 2.1 Apply the `wayfinder` and `decompmoe-skeleton` spec deltas through the project OpenSpec workflow; verify `openspec validate clarify-freeze-matrix-and-decouple-scale` exits 0 and inspect the post-archive live `#req-3`, `#req-11`, `#req-14`, `#req-19`, `#req-21`, `#req-27`, and skeleton `#req-10`, `#req-13` blocks match their deltas. Applied live blocks match delta round-trip; `openspec validate` exits 0; post-archive recheck remains in workflow follow-up.
- [x] 2.2 Verify no public API or source-code change is needed: check `git diff --name-only` contains no `src/` changes for this change (one stale test docstring is synchronized), and run `uv run pytest tests/test_phase_lifecycle_and_param_groups_contract.py` to confirm `phase_step_frozen_names` exact sets and `should_reset_adam` behavior remain green.
- [x] 2.3 Verify title and citation stability: run `uv run pytest tests/test_spec_citation_integrity.py tests/test_lint_req_citation_form.py` and confirm `#req-11` / `#req-19` titles and existing citations still bind; run the source-field/citation lint gate via `uv run python scripts/run_gates.py --change clarify-freeze-matrix-and-decouple-scale` (after archive) or the equivalent lint commands before archive and record the result. Pre-archive result: 45 passed; `lint_no_source_field_drift.py`, `lint_req_citation_form.py`, `lint_req_gov_6_citation.py` PASS after binding 18 new bare `Req N` references with anchor tokens.

## 3. Integration verification

- [x] 3.1 Run the full test suite (`uv run pytest`) and verify it is green after applying the spec deltas; confirm no test asserts the removed/old wording or contradicts the freeze matrix, topology scope, Reference Instantiation, or optimizer-scope clauses.
- [x] 3.2 Run the project gate (`uv run python scripts/run_gates.py --change clarify-freeze-matrix-and-decouple-scale`) as the archive precondition and verify exit 0; verify the anchor ledger accounts for the modified requirement blocks and no anchor is lost. Result: `GATE OK` (11 lints, strict validate, anchor coverage 76, pytest 898 passed/1 skipped); clean HEAD baseline written to `evidence/anchor-ledger-before.json` (`worktree_digest: null`) and `anchor-ledger --verify` returns OK (76 anchors intact).

## Workflow follow-up

- The anchor-ledger baseline is already written from clean HEAD `a1698da` to `openspec/changes/clarify-freeze-matrix-and-decouple-scale/evidence/anchor-ledger-before.json` (`worktree_digest: null`) and `anchor-ledger --verify` returns OK; re-run `--write` only if anchors/titles change before archive.
- Archive the change through the project OpenSpec workflow after review; this worktree was based on the post-Change-1 / post-Change-2 state, so keep the `#req-14` delta aligned if Change 2 is merged separately.
- After archive, run the independent post-archive cross-spec check required by `CLAUDE.md` §3: confirm live `wayfinder #req-14` full-model matrix and skeleton `#req-10`/`#req-13` scope agree; confirm `#req-11` Reference Instantiation and `#req-19` topology scope agree; confirm `#req-27` optimizer-scope wording does not contradict `#req-27` weight-decay exemption; then rerun `uv run pytest` and the gate.
- Verify the archived delta and live skeleton `#req-10`/`#req-13` verbatim/delta guards (including `tests/test_skeleton_verbatim_claims.py`) and report any unrelated pre-existing warning separately.
