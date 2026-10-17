# Design

## Context

See `proposal.md` — Why for the motivation and `specs/` for the requirements. What follows is only the current state and constraints that shape the approach.

Three facts about the repo constrain this change and none of them are visible from the spec text alone:

**The code fix already landed, uncommitted.** At HEAD `a87c3dc` the working tree carries `src/decompmoe/extraction.py` with the denominator changed from `n_i.clamp_min(1.0)` to `torch.where(n_i > 0, n_i, torch.ones_like(n_i))`, plus `tests/test_extraction_phase.py::test_centroid_driver_masked_mean_below_unit_soft_mass`. Kill-check confirmed the new test turns red on the pre-fix tree with an output delta of `0.0404`. That change is **bit-identical** to the original for `n_i ≥ 1` and for `n_i == 0`, and differs only inside `(0, 1)` — which is what makes this change's specification edit safe to make independently of the code: under the hard top-k reading the new denominator is a provable no-op, and under the soft reading it is the correction.

**The repo already solved the spherical-bound problem once.** `decompmoe-skeleton` Requirement "Spherical L2 Normalization — max(…z…, ε) Formula" (req-19) states that a heading's "equals 1.0" is a DISPLAY FORM rather than a normative equality, derives the dimension-dependent bound `γ_{d_c} := (d_c − 1)·u / (1 − (d_c − 1)·u) ≤ d_c · eps`, and records that **no dimension-independent constant bound exists** — with measured ratios `1.00×` at `d_c = 512` and `1.75×` at `d_c = 4096` against a 4-ulp envelope. `tests/test_sphere.py::test_spherical_l2_normalize_residual_dimension_dependent_bound` (`:1475`) already guards that bound across widths in both float frames. The CentroidDriver's own statement of the same quantity never received this treatment; this change ports it rather than inventing a parallel argument.

**`SOURCE_EXEMPTIONS` gates which Requirements may carry a `**Source:**` field.** `scripts/lint_no_source_field_drift.py:491-492` registers `decompmoe-skeleton` `req-16` and `req-17` as exempt, so neither has a `**Source:**` field today. Governance `req-gov-11` makes the registry self-checking: an entry pointing at a Requirement that has since gained the field is itself reported red. Adding `**Source:**` to req-16 or req-17 during this change would therefore *break the gate* rather than satisfy it. `req-18` is not exempt and carries a real `**Source:**` at `:460`, which is appended to rather than replaced.

## Goals / Non-Goals

**Goals:**

- Make the spec's `n_i` match what the driver is actually given, so the next reader does not re-derive a unit-floor denominator.
- Give the spherical re-projection invariant an arithmetic frame and a bound float32 can meet, without weakening it into vacuity.
- Keep the four bound statements and four display-form statements from drifting apart again.
- Leave the already-landed code fix untouched and un-coupled.

**Non-Goals:**

- No change to any denominator, branch, or numerical behaviour in `src/`. The code fix is already in the tree and this change does not touch it.
- Not re-grading the audit ledger's severity fields, and not closing ledger entries FIX-002 through FIX-005 — that re-grading is a separate裁定 under the ledger's 存目 convention.
- Not touching `req-19`. It is read as precedent and left byte-identical.
- Not touching the two `abs=1e-7` claims in req-18's "Phase-4 SGD-1-step closed form" and "grad=None preserves legacy L2-retraction" Scenarios. Those compare the driver output element-wise against a **closed form**; that is a different quantity from the norm invariant, and re-grading them is out of scope even though they sit at the same magnitude as float32 noise. Recorded here so the omission is deliberate and visible.

## Decisions

### Decision 1 — `n_i` is soft assignment mass, and the empty-cell obligation is carried over unchanged

`n_i = Σ_t p_{t,i}`, replacing `n_i = |T_i| = Σ_t I[i ∈ Top-k(C_t)]` at all four sites.

The load-bearing argument is that this redefinition is **free** for every existing obligation. Under non-negative weights `n_i = 0` holds exactly when `p_{t,i} = 0` for every `t`, so the hard-indicator reading and the soft reading coincide *identically* on the `n_i = 0` branch — and that is the only branch any current invariant constrains. The readings diverge only for `n_i > 0`, where Invariant 1 says nothing today. So no existing MUST changes meaning; what changes is that the previously-unspecified `n_i > 0` branch now has a defined meaning that the implementation satisfies.

This is what makes the change safe to land as spec-only: the landed code fix is a no-op under the old reading and a correction under the new one, so no ordering between code and spec is forced.

*Alternative considered — change the code to build hard top-k indicators instead.* Rejected. `mask` is the routing distribution `p_i` produced by `local_softmax`, the gating contract is `x_out = x + Σ_{i∈I_k} p_i · Expert_i(x)` over softmax probabilities, and every test fixture already supplies soft weights. Making the spec agree with the code is one edit; making the code agree with a stale formula would contradict the routing mathematics and discard the top-k weighting the method is built on.

*Alternative considered — delete the `n_i` formula and describe `mask` informally.* Rejected. The formula is load-bearing for readers reasoning about the empty cell; removing it loses more than it fixes.

### Decision 2 — The spherical bound is a width-scoped float32 envelope, not a constant

`max_i |‖c_i‖₂ − 1.0| < 3×10⁻⁷`, stated in float32 at the frozen MVP width `d_c = 16`, carrying req-19's warning that it MUST NOT be generalised.

Why a constant at all, given req-19 says no dimension-independent constant exists? Because `d_c` is **frozen** at 16 for the MVP (`CLAUDE.md §5`; `decompmoe-skeleton` req-21 "Frozen MVP Hyperparameter Set"). At a frozen width the dimension-dependent bound collapses to a number, and stating it as such is honest — provided the width is named at every site, which is what the deltas do.

The chosen value sits deliberately between the two available numbers:

| quantity | value | relation |
|---|---|---|
| one driver step, measured | `5.96e-08` (0.50 × eps32) | observed |
| `normalize(normalize(x))` round-trip, measured | `1.1920928955078125e-07` (1.00 × eps32) | observed |
| 3000 draws × 4 phases at `N_e = 16`, measured | `1.7881393432617188e-07` (1.5 × eps32) | **observed worst case**; identical at 400 draws, so a stable limit rather than a tail |
| **chosen bound** | **`3×10⁻⁷`** | 1.7× the observed worst case |
| req-19's dimension-dependent float32 envelope `d_c · eps32` | `1.91e-06` | the chosen bound is ~5× *tighter* |

That the bound is tighter than req-19's own envelope is the reason the width scoping is mandatory rather than cosmetic: `3×10⁻⁷` is an **empirical envelope at `d_c = 16`**, and at any other width it is simply false. The deltas say so explicitly and add a Scenario ("The bound is an envelope at the frozen width, not a general constant") that fails if the constant is read across widths.

*Alternative considered — keep `10⁻⁷` and evaluate the test in float64.* Rejected. The driver executes in float32 and would still violate the invariant in its own arithmetic; moving the assertion to float64 relocates the discrepancy instead of resolving it, and the reader would no longer learn what the implementation guarantees.

*Alternative considered — adopt req-19's `γ_{d_c}` bound verbatim for the driver too.* Not chosen. It is the more rigorous statement, and it is the right answer the moment `d_c` unfreezes; but the MVP pins `d_c`, and carrying a dimension-dependent formula through four Requirements would obscure the operative number. The deltas name req-19 as the authority for other widths, so adopting it later is a substitution rather than a rewrite.

*Alternative considered — drop the numeric bound and assert only "normalized".* Rejected. That removes the invariant's teeth; the bound is what makes a defective normalization observable.

### Decision 3 — The `≡ 1.0` sites are marked as display forms and pointed at the owner, not restated

Four sites state `‖c_i‖₂ ≡ 1.0`: `wayfinder` req-6, `wayfinder` req-23, `decompmoe-skeleton` req-18's driver invariant, and req-18's Phase-0 caller precondition. Each is annotated as a DISPLAY FORM with a pointer to the owning Requirement. The two req-18 sites state no number of their own and point at Invariant 2 rather than carrying a copy.

*Alternative considered — restate `3×10⁻⁷` at all four display-form sites.* Rejected. Four copies of one constant is four opportunities to drift, and the drift this change exists to repair was partly caused by exactly that shape. One owner, four pointers.

### Decision 4 — Source fields follow the exemption registry, not the change's convenience

req-16 and req-17 keep their exemption entries and gain **no** `**Source:**` field. req-18's existing field is appended with `; change <this> design.md (Decision 1 …; Decision 2 …)`. `wayfinder` req-6 / req-22 / req-23 each have a real `**Source:**` and are appended the same way.

The trap: `req-gov-11` makes `SOURCE_EXEMPTIONS` self-checking, so adding a `**Source:**` to an exempted Requirement turns a satisfied gate red. A change that amends a Requirement must therefore check the registry before assuming it may add the field.

## Risks / Trade-offs

- **The chosen bound is empirically derived at one width, not proven.** → Mitigation: the width is named at all four bound sites, a Scenario fails if the constant is read across widths, and req-19 is cited as the authority for other widths. If `d_c` unfreezes, a follow-up substitutes req-19's `γ_{d_c}` at all four sites.

- **Six Requirements amended across two peer capabilities in one change.** A reviewer who rejects the bound must also delay the `n_i` correction, and vice versa. → Accepted deliberately: the user chose one change, and the two edits are coupled by a shared rationale — both are instances of a spec statement written against a data shape the implementation does not use, and both were surfaced by the same re-verification of FIX-003. The coupling is real and is recorded here rather than dissolved.

- **`req-18`'s two `abs=1e-7` closed-form claims are left in place** while the norm claim beside them moves to `3×10⁻⁷`. A reader may find the mixed magnitudes odd. → Accepted: they compare against a closed form, not a norm, and re-grading them is a separate judgement. Listed under Non-Goals so it reads as a decision.

- **The landed code fix is uncommitted and co-resident with three unrelated modified files.** → Not this change's to resolve, but the apply phase should not commit `src/decompmoe/extraction.py` under this change's name without confirming with the user first.

- **`test_spherical_norm_is_strictly_one` currently passes and will keep passing.** Loosening `10⁻⁷` → `3×10⁻⁷` cannot turn a passing test red, so the gate gives no signal that the fixture was lucky. → Mitigation: req-17's Scenario in the delta adds a normative obligation that the test MUST probe the frame rather than rely on a fixture landing under the threshold. This is a spec-level obligation with no mechanical guard, and the apply phase must implement it deliberately.

## Review Findings

An independent review of the landed state raised five findings. Scope was judged by **diff attribution**, not by impression: a finding is in-scope only if the offending line appears in *this* change's diff.

| # | Sev | Location | Problem | In this change? | Disposition |
|---|---|---|---|---|---|
| F1 | MAJOR | `src/decompmoe/extraction.py:167-170` (comment, reason (b)) | The claim that the `torch.where` denominator guard is required for the **backward** pass is asserted in the comment but guarded by **no test**. Mutant `denom = n_i` (guard removed) passes the full suite **561 passed** — measured. Division's backward is `−grad·weighted/denom²`, NaN at `denom = 0`, and the upstream `torch.where` masks only the forward value. No test backprops through `CentroidDriver.step` at all. | **No** — `src/decompmoe/extraction.py` is in the preceding direct-fix diff, not this change's. | **Deferred** to the change that owns `extraction.py` |
| F2 | MAJOR | `openspec/specs/decompmoe-skeleton/spec.md:479` (req-18 P4 Scenario) | This change's task 2.5 rewrote one of three bound statements inside a single Scenario, leaving the block internally inconsistent: a `3×10⁻⁷ @ d_c = 16` norm claim beside two surviving `abs=1e-7 @ d_c = 8` closed-form claims. The three tests anchoring that Scenario (`tests/test_extraction.py:720` / `:756` / `:792`) use `N_e, d_c = 4, 8` and assert at `1e-7`; `:821` asserts the norm at `atol=1e-7`. **This also violated this change's own Decision 3** ("one owner, four pointers") — task 2.5 restated a number where Decision 3 required a pointer. | **Yes** — the offending line is this change's `+` line. | **Fixed.** The Scenario now carries no bound of its own and inherits req-16 Invariant 2's frame, implementing Decision 3 as written. No inherited test was touched. |
| F3 | MAJOR | `tests/test_extraction_phase.py:196-197` (band fixture pins `n_0 = 0.375` only) | The band test pins a **single point** inside `(0, 1)`. Mutant `denom = n_i.clamp_min(1e-9)` — the form both specs *explicitly forbid* — passes the full suite **561 passed** (measured). Scanned over realistic dying-expert logit gaps it agrees with the correct implementation up to gap ≈ 21 but diverges by ≈ 0.069 (≈ 7% of unit-sphere chord) at gap ≥ 22, i.e. routing confidence `e²² ≈ 3.6×10⁹`. The `0.375` fixture cannot tell the two apart. | **No** — `tests/test_extraction_phase.py` is in the preceding direct-fix diff. | **Deferred** to the change that owns the band test |
| F4 | NIT | `tests/test_extraction_phase.py:236` | The `Σ` in an assertion message renders as mojibake on a cp1252 console. Numbers and ASCII survive, so the message stays usable. | **No** — same file as F3. | **Deferred** alongside F3 |
| F5 | NIT | `tests/test_extraction.py:580` | The anti-no-op meta-assertion was written against a literal `1e-7`, coupling it to a chosen decimal rather than to the frame it is meant to probe. | **Yes** — written by this change's task 3.1. | **Fixed.** Restated against `eps32`, the frame's own unit roundoff. Verified still kills the `range(300) → range(0)` no-op mutant, with the message now naming the frame's roundoff scale. |

Two mutants were re-measured directly against the full suite to confirm the attributions: `denom = n_i` and `denom = n_i.clamp_min(1e-9)` each yield **561 passed, 1 skipped** — both survive, substantiating F1 and F3. The repository was restored byte-for-byte (sha256-verified) after each injection.

**Why F1 and F3 are deferred rather than fixed here.** Both live in files this change does not touch. Adopting them would mean widening this change's diff into code owned by the preceding direct fix, which is the same scope error this change was created to repair. They are recorded here with location and problem so a follow-up change can pick them up without re-deriving the measurements.

**Suggested scope for that follow-up change**: one test through `CentroidDriver.step` asserting finite `autograd.grad` over `centroids`, `X` and `mask` (closes F1), plus either a second band expert at `n_i ≈ 1e-10` or an AST assertion barring `clamp_min` in denominator position (closes F3). The AST route reuses the technique already present in `test_empty_cell_mean_selection_is_structural` and directly executes the textual prohibition both specs already state.

## Migration Plan

1. Apply the two capability deltas (spec edits only).
2. Re-run `uv run python scripts/run_gates.py` — expects `exit 0`, anchor coverage still 74 (the count is unchanged; anchors are moved, not added).
3. Write the anchor ledger for the amended requirements **before** archiving, per `req-gov-10`: write → archive → compare → surgically restore anything the archive swallowed → retest. Re-running archive to repair a swallowed anchor is forbidden.
4. Update `tests/test_extraction.py::test_spherical_norm_is_strictly_one` to satisfy the new frame obligation.

**Rollback**: the spec edits are confined to six requirement blocks in two files, each restorable from the pre-archive blobs. Reverting the bound alone leaves the `n_i` correction intact and self-consistent — the two edits do not share a mechanism.

## Open Questions

- Whether `test_spherical_norm_is_strictly_one` should be strengthened to scan an envelope across many draws (the shape `tests/test_sphere.py:1475` uses) or to keep a single deterministic fixture plus a frame assertion. The delta states the obligation behaviourally; the choice of guard shape is an apply-phase decision that does not change the spec, the approach, or the task breakdown.
