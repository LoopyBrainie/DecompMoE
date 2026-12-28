# Design

## Context

See `proposal.md` — Why. The current live tree has three peer capabilities (`wayfinder`, `decompmoe-skeleton`, `governance`) and the following constraints shape the repair:

- `decompmoe-skeleton` `#req-4` (`Wire-Level Contracts`) was mechanically given local title expansions that name the wrong Requirements; `src/decompmoe/contracts.py` documents the intended `wayfinder` targets (`Req 3`, `4`, `16`, `17`, `18`).
- `wayfinder` `#req-25` still says "production-ready", while `decompmoe-skeleton` `#req-14` and `src/decompmoe/viz.py` explicitly define ONLY six `Protocol` stubs and defer implementations.
- `wayfinder` has seven punctuation glitches in six Requirements (the plan's old line numbers have drifted; the current text is identified by exact snippets and Requirement names below).
- `wayfinder` `#req-34` (`Source Field Format Invariant for OpenSpec Specs`) is a `CLAUDE.md`-origin Source-field rule with no `**Source:**` field of its own and an entry in `scripts/lint_no_source_field_drift.py::SOURCE_EXEMPTIONS`. Its own migration Scenario says governance-origin Requirements belong in `governance`.
- `decompmoe-skeleton` `#req-23` is an audit-conclusion Requirement ("No decompmoe-skeleton spec changes required...") rather than a system behavior; `tests/test_skeleton_verbatim_claims.py` has hard-coded dependencies on it.
- The repo is formalize-only (`CLAUDE.md` §7): no training loop or runtime implementation is touched by this change.

## Goals / Non-Goals

**Goals:**
- Make every edited citation bind to the correct capability and exact Requirement title.
- Make `wayfinder` `#req-25` consistent with the skeleton Protocol-stub boundary.
- Remove the seven punctuation artifacts in `wayfinder` without changing any mathematical or behavioral meaning.
- Retire the skeleton audit-conclusion Requirement and move the Source-field format lint rule to its governance home, updating all live-tree guards and anchors.

**Non-Goals:**
- No changes to `src/decompmoe/` behavior, public symbols, math, schedules, or tests' numerical assertions.
- No rewrite of `wayfinder` ticket files or archived history.
- No implementation of the visualization toolchain; the Protocol stubs remain stubs.
- No broader prose editing beyond the seven named glitches and the inspected citations.
- No change to the `wayfinder` `#req-25` title or the Scenario title `Toolchain completeness` (OpenSpec `MODIFIED` validation compares Scenario titles against live; preserving titles keeps the delta mechanical).

## Decisions

### Decision 1 — Repair `decompmoe-skeleton` `#req-4` by qualifying every reference

Replace the local-title expansions with explicit `wayfinder` references using exact wayfinder headings:

- `wayfinder` `Req 3` (`Post-FFN Geometric Mount Point`)
- `wayfinder` `Req 4` (`Layer-Wise Head-Aggregated Routing`)
- `wayfinder` `Req 16` (`Prefill And Decode Share The Same Algorithm`)
- `wayfinder` `Req 17` (`Stateless Per-Frame C Recomputation`)
- `wayfinder` `Req 18` (`Hardware And Kernel Friendliness`)

For the `kv_cache_c` parenthetical, replace the local `Req 16 (Centroid Driver Semantic Invariants) / 17` with `wayfinder` `Req 16 (Prefill And Decode Share The Same Algorithm) / wayfinder` `Req 17 (Stateless Per-Frame C Recomputation)`. Keep the existing `#req-3`, `#req-5`, `#req-6`, `#req-8` anchor citations and both Scenarios unchanged.

**Alternative considered**: merely deleting the parenthetical titles — rejected because `req-gov-6` C5 requires title/anchor/qualifier binding; a bare `Req 3` with a wrong title is worse than an explicit wrong title, and the cited Requirement numbers still need their intended capability.

### Decision 2 — Narrow `wayfinder` `#req-25` to the interface contract and preserve title/scenario identity

Keep the heading `Six-Module Visualization Toolchain` and the Scenario title `Toolchain completeness`; rewrite the body and Scenario THEN to state:

- the Requirement defines the six-module visualization interface contract and the declared implementation stack;
- the concrete Protocol surface is the six stubs and `IMPLEMENTATION_STACK` in `decompmoe-skeleton` `#req-14` / `viz.py`;
- executable implementations are deferred (`CLAUDE.md` §7), so the Requirement is not a production-ready deliverable.

This removes both the "production-ready" contradiction and the Scenario's "available without bespoke scripting" overclaim while keeping the Requirement discoverable by its existing title/citations.

**Alternative considered**: changing the Requirement title to "Six Visualization Module Protocol Stubs" — rejected because it would duplicate the skeleton title and invalidate live title-fragment citations to `wayfinder` Req 25; preserve the wayfinder-facing name.

### Decision 3 — Fix exactly seven punctuation artifacts, by content not line number

Use the live text, not the proposal's stale absolute line numbers. The seven sites are:

1. `Standard SwiGLU FFN Expert` scenario: `no custom CUDA / / retargeting replacement` → `no custom CUDA / retargeting replacement`.
2. `No Shared Expert (Pure Geometric Routing)` (`#req-21`) scenario: remove the stray backtick after `Expert_i(m)`;` in the forward-formula THEN line.
3. `Hybrid Three-Layer Phase Triggers` (`#req-15`): remove the stray backtick after `excluded;` before `D_c`.
4. `Prefill And Decode Share The Same Algorithm` (`#req-16`) body: remove the stray backtick after `d_c = 16`);` before `during Prefill`.
5. `Prefill And Decode Share The Same Algorithm` (`#req-16`) Scenario: remove the stray backtick after `executes;` before `only the residency`.
6. `Stateless Per-Frame C Recomputation` (`#req-17`) Scenario: remove the stray backtick after `next step;` before `the next step`.
7. `Six-Module Visualization Toolchain` (`#req-25`) body: remove the stray backticks after the semicolons in the six-module list (handled as part of Decision 2).

No semantic words are changed by these edits. The delta copies the complete modified Requirement blocks (all Scenarios) per the OpenSpec MODIFIED workflow.

### Decision 4 — Delete skeleton `#req-23` and record the anchor removal

`decompmoe-skeleton` `#req-23` is a historical audit declaration, not a behavior contract. Remove it with a `REMOVED Requirements` delta that states the Reason and Migration:

- the MCI mirror and all metric behavior remain in `#req-22`;
- the historical audit evidence stays in archived changes/audit materials;
- `governance` `req-gov-6` Scenario's shared-id statement changes from `req-1` through `req-23` to `req-1` through `req-22`;
- `tests/test_skeleton_verbatim_claims.py` drops `_REQ23` from the tracked headings and removes `test_req23_mirror_claims_are_downgraded`;
- comments/fixtures in `tests/test_lint_no_line_pointers.py`, `tests/test_lint_req_gov_6_citation.py`, and `scripts/lint_pointer_detector.py` that reference the removed live anchor are updated or left as historical-only notes where they describe pre-change fixtures;
- `decompmoe-skeleton`/`req-23` and `wayfinder`/`req-34` are removed from the live spec during apply, so a pre-archive ledger baseline cannot observe them as removals; verify them from the REMOVED deltas, live-spec absence, and the updated guards. The ledger is still used for the new `governance`/`req-gov-19` anchor (see Decision 5).

**Alternative considered**: keeping `#req-23` as a historical marker in `decompmoe-skeleton` — rejected because it is not an observable behavior and forces every live-tree guard to preserve a dead anchor; the archived change already preserves the audit decision.

### Decision 5 — Move `wayfinder` `#req-34` to `governance` as `#req-gov-19`

Move the entire Requirement body and its Scenarios into `governance` as `#req-gov-19`:

- Because OpenSpec `--strict` rejects an Added requirement whose description exceeds 500 characters (and warns on text before the first Requirement), the delta uses a concise ~400-character top-level description and places the complete original normative detail verbatim in the first Scenario (`Source-field format contract and structural checks`); the remaining seven Scenarios are preserved verbatim.
- The delta omits a leading anchor line (OpenSpec would drop it as pre-requirement text); during apply add `<a id="req-gov-19"></a>` immediately before the new `### Requirement:` in the live `governance/spec.md` and verify it survives archive.
- Add the mandatory governance Source field after the Scenarios (as in `req-gov-18`) with `` `CLAUDE.md` `` as the first top-level item:

  ``**Source:** `CLAUDE.md` §3 (Source 反链 lint rules — backtick wrapper and primary-first ordering); `CLAUDE.md` §6 第 8 条 (hard-constraint clause); change `fix-spec-citations-wording-and-hygiene` design.md (Decision 5 — migrate the Source-field format invariant to governance)``

Synchronize all live references:

- `wayfinder` `#req-7` Scenario "Source field lists all three referenced tickets": `lint req-34` → ``lint `governance` `#req-gov-19` (Source Field Format Invariant for OpenSpec Specs)``;
- `scripts/lint_no_source_field_drift.py::SOURCE_EXEMPTIONS`: remove `("wayfinder", "req-34")` (otherwise the stale-exemption gate and `test_live_tree_reports_no_unregistered_missing_field` will fail);
- `scripts/lint_no_source_field_drift.py:121` and `scripts/lint_no_line_pointers.py` / `scripts/lint_pointer_detector.py` comments that cite `wayfinder req-34` are updated to the governance anchor or marked historical;
- `tests/test_lint_no_source_field_drift.py` docstring/fixtures that name wayfinder req-34 are adjusted to the new anchor or kept as synthetic tests with updated labels;
- `openspec/specs/governance/spec.md` Purpose is updated directly (per OpenSpec: an existing capability's Purpose is not changed through a delta) from the `wayfinder` `req-34` reference to the new governance Requirement;
- write the anchor ledger with explicit `--expect-new req-gov-19`: the ADDED delta omits the leading anchor (strict validation), so `declared_added_anchors()` yields `[]` and an auto-derived expectation cannot detect a swallowed anchor. The `req-34` removal is verified from the REMOVED delta and live-spec absence, not from the ledger (see Risks).

**Alternative considered**: leaving `#req-34` in `wayfinder` and merely updating its title — rejected because the Requirement's own governance-origin rule and lint's exemption debt remain; moving it is the intended governance migration documented in its Scenario.

### Decision 6 — Verification order and gate discipline

Implement in this order:

1. Update the live specs with the deltas (or let archive merge them; do not hand-edit Requirement bodies outside the delta).
2. Update live-tree guards, tests, and lint comments.
3. Run `openspec validate fix-spec-citations-wording-and-hygiene` and `uv run pytest` for affected tests.
4. Before archive, run `uv run python scripts/run_gates.py --change fix-spec-citations-wording-and-hygiene` and write the anchor ledger with explicit `--expect-new req-gov-19` (`uv run python scripts/run_gates.py anchor-ledger --write <file> --change fix-spec-citations-wording-and-hygiene --expect-new req-gov-19`). After archive, run `uv run python scripts/run_gates.py anchor-ledger --verify <file>` and the full repo gate `uv run python scripts/run_gates.py`; resolve any citation/source-field/anchor failures rather than waiving them.

## Risks / Trade-offs

- **Citation lint (C5/C7) rejects the rewritten `#req-4` or `req-25` line** → every `Req N` citation uses the exact wayfinder heading and a capability qualifier; run `uv run python scripts/lint_req_gov_6_citation.py` and `scripts/lint_req_citation_form.py` before archive.
- **OpenSpec MODIFIED Scenario-title mismatch** → preserve all existing Scenario titles in delta blocks; change only body THEN text where necessary (req-25 `Toolchain completeness`).
- **Stale `SOURCE_EXEMPTIONS` or live-tree registry tests** → remove the `("wayfinder", "req-34")` entry in the same change; verify `tests/test_lint_no_source_field_drift.py` and the live-tree exemption-count test.
- **Removed anchors break guards or citation references** → update `_REQ23` / verbatim-claims tests, `governance` `req-gov-6`, and the `wayfinder` `#req-7` Scenario; verify the pre-apply removals from the REMOVED deltas and live-spec absence (the pre-archive ledger baseline cannot observe them). Do not leave any live reference to a deleted anchor.
- **Anchor-ledger title collision (separate tooling follow-up)** → `run_gates.py::removed_anchors()` matches `## REMOVED` titles across capabilities, so the shared title `Source Field Format Invariant for OpenSpec Specs` makes `anchor-ledger --verify` classify `governance/req-gov-19` as a deliberate removal even though it is a newly added anchor; do not read that deliberate-removal line as coverage of the two pre-apply removals. Explicit `--expect-new req-gov-19` keeps a swallowed anchor visible as `NEVER-ADDED`; capability-scoped title matching is out of scope and recorded for a separate tooling change.
- **Governance Purpose cannot be changed by a delta** → update the live `governance/spec.md` Purpose directly during apply and verify `req-gov-19` exists there after archive.
- **Old line numbers in the proposal/plan** → identify punctuation sites by Requirement title and quoted snippet, never by absolute line number; the current `wayfinder` line layout differs from the earlier audit snapshot.
- **Scope drift into semantics** → keep edits to the named citations/wording/punctuation and the two governance artifacts; do not alter `#req-7` numerical clauses or any other Requirement's behavior.

## Migration Plan

Specification-only migration. Delete `decompmoe-skeleton` `#req-23` and move `wayfinder` `#req-34` to `governance` `#req-gov-19`; update live references/tests/lint comments and write the anchor ledger with explicit `--expect-new req-gov-19` in the same change. Rollback is the reverse spec/test/doc edit plus restoring the removed anchor/exemption; no runtime state or Python API changes exist to migrate.
