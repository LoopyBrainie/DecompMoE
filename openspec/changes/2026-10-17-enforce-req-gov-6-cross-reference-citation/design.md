# Design

## Context

`governance` `req-gov-6` clause 1 has required, in prose, that a whole-Requirement reference carry
the Requirement's title. Nothing enforces it. C4 (`scripts/lint_no_line_pointers.py:647`) decides a
reference purely on `rid in inventory.get(cap, set())` — resolvability — so a reference to the wrong
Requirement passes as long as the id exists in the named capability.

All figures below are measured with `census_req_citations.py` under the **corrected** clause 1a
predicate (word-aligned title fragments spanning at least two words **and** the capability-qualifier
form consulted for ambiguous ids — see D3), and reproduce identically at `HEAD a87c3dc`,
at `HEAD 9592b55`, and on the worktree.

| Measurement | Value |
|---|---|
| whole-Requirement references in live specs | 66 |
| bound by an `#req-N` anchor token | 15 |
| bound by a capability qualifier (ambiguous id) | 19 |
| bound by a word-aligned title fragment (≥2 words) | 0 |
| **bound (total)** | **34** |
| **unbound (clause 1 unsatisfied)** | **32** |
| clause 3a ambiguities reported by C6 (non-fatal) | 27 |
| references pointing at the **wrong** Requirement | **3** |
| of which in `wayfinder` / in `decompmoe-skeleton` | 2 / 1 |
| ids shared across `wayfinder` and `decompmoe-skeleton` | **23** (`req-1`…`req-23`) |
| distinct ids / total `<a id=>` elements | 53 / 76 |
| Requirement-introducing anchors (the gate's count) | **74** |

The 32 decompose as `wayfinder` 27 + `decompmoe-skeleton` 5 + `governance` 0 (baseline `9592b55`),
and the per-Requirement site list is in `tasks.md` §4–§5. Note the separation the numbers expose:
of the three wrong references, the `decompmoe-skeleton` one is **already bound** — the line reads
``Matches master `wayfinder` Req 9 / Req 10 verbatim`` and the capability qualifier (baseline `9592b55`) satisfies
clause 1a form (c). It is wrong because `Req 10` names the wrong Requirement, not because it is
unbound. Fixing it therefore does not reduce the C5 count; only two of the three do.

**This figure replaces the first draft's `9 / 15 / 42`, the second draft's `15 / 2 / 49`, and the
third draft's `15 / 19 / 2 / 30`.** The first was produced by an ad-hoc heuristic that was never
expressed as a predicate. The second came from a predicate that resolved own-capability first and
consulted the capability-qualifier form only when the id was *absent* from the owning capability —
the inverse of clause 3a, which requires the qualifier precisely when the id exists in more than one
capability. That inverted rule inflated the count by 19, and the sites it inflated
(`master \`wayfinder\` Req 11` and its siblings) were never violations of anything. The third let a
single twelve-character word bind a Requirement — the same class of loose matching as the mid-word
fragment the second had already eliminated. Three successive corrections, each surfaced by running
the predicate rather than reading it, is the argument for keeping the tool in the tree.

The repo already diagnosed the root cause and left it open: `direct-fixes.md:195` and
`opsx-changes.md:344` (OPX-4) both record that `req-gov-6` clause 3 scoping uniqueness to a single
file *permits* cross-capability conflicts, and that it is **still unfixed**. This change closes it.

## Decisions

### D1 — Amend `req-gov-6`; do not add a parallel Requirement

Clause 1 already states the rule. The defect is enforcement, not wording. Adding a new
"citation style" Requirement would duplicate clause 1 and create a second place to drift.

**Rejected**: a new `governance` Requirement for citation style. Two statements of one rule will
diverge, and the newer one will be the one a reader trusts.

### D2 — Enforce clause 1a; do not renumber to remove ambiguity

The tempting fix for 23 colliding ids is to make ids globally unique. That would renumber 23
Requirements in one capability and rewrite every inbound reference.

**Rejected, concretely**: it would touch 267 sites that C4 already classifies as `ambiguous`, it
would break the in-flight `2026-10-16-centroid-driver-…` delta (whose Requirements are addressed by
their current ids), and it would invalidate the `req-gov-10` anchor ledger for a rename that fixes
nothing the reader actually gets wrong. The ambiguity is a *reader* problem — "which file's Req 10?"
— and qualification answers it directly at the reference site.

### D3 — C5 and C6 are the only two new checks; no semantic number inference

C5: a whole-Requirement reference is unbound unless it carries a **word-aligned fragment spanning at
least two words** of the target's heading text (and at least 8 characters), an `#req-N` token, or —
when the id is ambiguous across capabilities — a capability qualifier preceding it.
Both fragment constraints are load-bearing, and each fixed a defect that surfaced only when the
predicate was executed rather than described. Without word alignment, the nine-character substring
`-Driven ` of `Five-Phase Time-Driven Schedule` matches `` `β^param`-driven traversal `` on the
`Req 14` line of `wayfinder` and binds a reference that is not bound at all. Without the two-word
minimum, the bare word `Resurrection` binds
`Dead Expert Splitting Resurrection Perturbation Per-Expert Contract` from an ordinary sentence
that merely names the mechanism.
The ambiguity condition on the qualifier is equally load-bearing and fails in the opposite direction:
an earlier version consulted the qualifier only when the id was absent from the owning capability.
Since `req-1`…`req-23` are shared across capabilities, that inverted rule — the inverse of clause
3a — reported 19 already-compliant ``master `wayfinder` Req N`` lines as violations and inflated the
baseline from 30 to 49. None of the three defects is a rounding error: each changed the count by a
factor.
C6: an unqualified reference to an id that exists in more than one capability is **counted and
classified**, not failed — the same distinction C4 already draws for `ambiguous`, and for the same
reason: an under-specified reference is not a broken one.

**Rejected**: inferring that "Req 10 guarantee (3)" must mean Req 21. That inference needs a
semantic model of the corpus; a lint that guesses would be wrong the moment a fourth Requirement
numbered 10 appears. Instead, C5 forces the author to *write down* the binding, at which point the
three wrong references become visibly wrong to a human reviewer — which is the class of defect the
repo has actually been bitten by.

### D4 — The migration changes text only; the anchor count is frozen at 74

`run_gates.py:329` counts only anchors whose first non-empty following line is a `### Requirement:`
heading. Of the 76 `<a id=>` elements, 2 are block-level sub-anchors (e.g. `req-20-mci`) outside that
count. Migrating a citation adds no anchor and removes none, so **74 MUST be 74** before and after.
Clause 2 continues to forbid minting a block anchor for a target with fewer than 2 inbound
references.

### D5 — Disclosed delta-fidelity deviation

This change edits the bodies of 17 Requirements across `wayfinder` and `decompmoe-skeleton`
(32 sites, baseline `9592b55`). None of those edits changes normative content — every SHALL/MUST is preserved
verbatim; only citation annotations change.

The delta therefore carries `req-gov-6` alone, and the body edits are carried by `tasks.md` as
per-site commands keyed on **content anchors**, each with its own verification.

**Why not reproduce all 21 Requirements in the delta**: hand-transcribing ~21 Requirement bodies to
alter citation strings is exactly the transcription-drift failure OpenSpec deltas exist to prevent.
A silently-diverged Requirement in a delta is worse than an honestly-scoped one.

**Why content anchors and not line numbers**: another session was measured applying
`2026-10-16-centroid-driver-…` to `wayfinder/spec.md` and `decompmoe-skeleton/spec.md`
**concurrently with this reconnaissance**; line `826` of `wayfinder/spec.md` became `844` within the
same drafting session. Line-number-keyed tasks would have been stale before they were read.

### D6 — Preserve the two empty change directories; record, do not delete

`2026-09-26-followup-…` and `fix-review-findings-voronoi-…` are empty directory shells. Their
artifacts existed at `125d626` and `b23f0e5` and were deleted by `628d5c5`, whose subject describes
archiving a *different* change. That inconsistency is itself the evidence; deleting the shells would
destroy it.

**Rejected**: deleting them as cleanup. **Rejected**: restoring them as a live change — C's task set
is 46/46 complete, and A's 13 remaining items are git-state assertions (`git status` clean, HEAD not
a merge commit, branch `dev`) that are true only at the instant they are checked.

## The new lint

`scripts/lint_req_gov_6_citation.py`, discovered by `run_gates.py`'s `scripts/lint_*.py` glob
(`run_gates.py:66,280-285`), so `CLAUDE.md` needs no edit (`req-gov-7`).

**Scan roots**: `openspec/specs/*/spec.md`, mirroring C4's `SCAN_ROOTS`. `openspec/changes/**` is
excluded per clause 7.

**Reused rather than reimplemented**: the id/capability resolution already exists in
`lint_no_line_pointers.py` (`RE_REF_HASH` :127, `RE_REF_PLAIN` :143, `RE_REF_WORD` :147,
`capability_of_spec` :256, `resolve_capability` :476, `classify_ambiguous` :551). The new lint
imports the heading-text table and the id inventory rather than re-deriving them, so C4 and C6 can
never disagree about what exists where.

**C5 predicate**, per reference site: collect candidate binding evidence on the same line —
(a) any **word-aligned contiguous run of at least two words** of the target's heading text, beginning
and ending on word boundaries and spanning ≥8 characters, appearing after the reference;
(b) a `#req-N` token anywhere on the line;
(c) a capability token before the reference **when the id exists in more than one capability**.
Pass if any holds. A reference that fails all three is a C5 violation.

Both constraints on (a) are what make the count a function of the corpus rather than of substring
arithmetic. The ambiguity condition on (c) is what clause 3a actually mandates, and getting its
polarity wrong is not a rounding error either: an earlier version consulted the qualifier only when
the id was *absent* from the owning capability, the exact inverse of clause 3a. Since
`req-1`…`req-23` are shared, that inversion turned 19 already-compliant
``master `wayfinder` Req N`` lines into phantom violations and inflated the baseline by 62% at `9592b55`.

**C6 predicate**: for each reference with no capability qualifier before it, if the id is present in
more than one capability, increment the classified ambiguity counter. Never fails on this ground.

**Baseline disclosure in the summary**: the summary prints the judged total next to the ambiguous
and C5 counts. This mirrors the correction made to C4 at commit `72e436a` and `a87c3dc`, where an
unreported denominator let "coverage" be read as three percent when the measured value at pin
`ded0944` was sixty-six percent.

**Kill-check**: `tests/test_lint_req_gov_6_citation.py` MUST assert the lint exits non-zero against a
fixture carrying an unbound reference and green against the same fixture once bound — the same
discrimination `req-gov-6`'s existing Scenario "the lint discriminates against the pre-change tree"
already demands of C1.

## Migration shape

One site, one command, one verification — never a bulk `sed`. Per site the task records:

1. the **content anchor** (a quoted phrase that must already exist on the line),
2. the exact replacement,
3. a `grep -c` verification whose expected count is stated.

For the three wrong references the replacement is `Req 21`, named explicitly, because "add a title"
is not a sufficient instruction when the title being added is the wrong one.

## Risks

| Risk | Mitigation |
|---|---|
| C5 goes live and reports 32 violations, and someone "fixes" it by disabling the lint | `tasks.md` forbids disabling; the ordering is lint-first-with-baseline, then migrate, then re-verify to zero |
| Concurrent session moves line numbers under the tasks | Content anchors as primary keys (D5); every task's verification is a `grep` on text, not a line read |
| `req-gov-10` anchor ledger mismatch at archive | The count is frozen at 74 and asserted in both directions; archive follows write-ledger → archive → compare → surgical restore → retest, and **re-running archive is forbidden** |
| A future change reintroduces a bare reference and the lint is bypassed | C5/C6 exit non-zero; a green C5 on a tree with unbound references is itself a detectable defect under the kill-check |
