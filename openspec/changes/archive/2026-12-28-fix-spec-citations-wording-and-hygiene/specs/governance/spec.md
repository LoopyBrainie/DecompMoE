# Spec Delta — `governance`

## MODIFIED Requirements

### Requirement: Cross-Reference Anchor Contract

The system MUST NOT use raw line numbers as the identity of a cross-reference in any peer spec
under `openspec/specs/**`, in `src/**`, or in `tests/**`. A reference MUST resolve through a
mechanically checkable identifier instead. This Requirement exists because the absence of such a
rule let the same defect family be "fixed" five times by hand, each pass leaving siblings behind.

1. **Permitted reference forms.**

   | Target | Required form | Example |
   |---|---|---|
   | a whole Requirement | `Req N` / `req-N` / `` `#req-N` `` plus the Requirement title | `` `Req 13` Numerical Safeguards (`#req-13`) `` |
   | a table row or field block | a block-level HTML anchor on that row, referenced as `` `#req-N-slug` `` | `` `#req-20-mci` `` |
   | a code symbol | `module.py::symbol` | `` `safeguards.py::beta_saturation_warning` `` |
   | a test | `file::test_name` | `` `test_sphere.py::test_voronoi_canonical_N_e_dependence` `` |
   | a prose passage | Requirement number + title + a verbatim quotation of at least 8 characters | the quotation itself is greppable |

1a. **Title binding (what "plus the Requirement title" means operationally).** A whole-Requirement
   reference MUST bind its target by at least one of the following, all on the same line as the
   reference itself:

   | Form | Requirement |
   |---|---|
   | title fragment | a **word-aligned contiguous run of at least two words** of the target Requirement's `### Requirement:` heading text (the text after the colon), spanning **at least 8 characters**, appearing after the reference. *Word-aligned* means the fragment begins at the first character of a heading word and ends at the last character of a heading word; a fragment may not begin or end mid-word, and a single word is not a binding form. Quoting is optional; the quotation marks themselves are not part of the fragment |
   | anchor token | a `` `#req-N` `` token (or its `-slug` form) referring to the target, anywhere on the line |
   | capability qualifier | a capability name token (`wayfinder`, `decompmoe-skeleton`, `governance`, or the aliases `master`, `master wayfinder`, `skeleton`) appearing **before** the reference on the same line, **when the id is ambiguous across capabilities** per clause 3a |

   Any other whole-Requirement prose form — `Requirement 11`, `Requirement #11`, `the Requirement 11` — is NOT a permitted form: a whole-Requirement reference MUST be written in one of the forms above. Such a form MUST be reported (check C7) rather than silently ignored, because a form no check recognises is invisible to every check in this Requirement: it binds nothing, so C5 never judges it, and C4 never resolves it, while the prose still reads as a citation. The distinction that matters is between a form that is permitted but UNBOUND (a C5 failure) and a form that is not permitted AT ALL (a C7 failure); both are errors, and the second is invisible until a check can see the form. A form quoted inside a code span is a quotation OF the form, not a citation, and is not itself a C7 violation — otherwise this clause could not be written down at all, and a rule that condemns its own text is a rule that gets switched off.
   
   A capability qualifier reaches its reference only when nothing separates them: an intervening reference (e.g. `Req 9 / Req 21`) or a clause boundary (`;`) ends the qualifier's reach, and the reference then resolves against a capability the line did not name. A qualifier that is present but does not reach MUST be reported (check C8), because the resulting misresolution can bind to the wrong Requirement — and can bind by a title fragment that happens to sit on the same line, which reads as a correct citation.
   A reference that satisfies none of the three forms is a **C5 violation**. A quoted string is **not**
   a title binding merely because it is quoted: clause 1's "prose passage" row permits a verbatim
   quotation of the *passage*, and a quotation of a **guarantee sentence or formula body** does not
   bind the Requirement that contains it. A fragment MUST be compared against the target's heading
   text, never accepted on the strength of quotation alone.

   The word-alignment and two-word constraints are load-bearing, not cosmetic. Without the first,
   the substring `-Driven ` (nine characters) of the heading `Five-Phase Time-Driven Schedule`
   occurs inside `` `β^param`-driven traversal `` on the same line as a `wayfinder` `Req 14` reference and
   binds it, so a genuinely unbound reference is reported as bound. Without the second, the bare
   word `Resurrection` (twelve characters) binds the heading
   `Dead Expert Splitting Resurrection Perturbation Per-Expert Contract` from an ordinary
   sentence that happens to name the mechanism. Both constraints exist so that the count is a
   function of the corpus rather than of substring arithmetic: an unconstrained predicate admits a
   fragment set that depends on how one chooses to slice a heading, which is why the first draft
   of this clause could not reproduce its own census.

   This clause makes clause 1's existing "plus the Requirement title" requirement mechanically
   decidable. It adds no new permitted form and removes none.

2. **Block-anchor minting rule.** A block-level anchor MUST be minted only for a target with **at
   least 2 inbound references**, established by a recorded inbound-reference census rather than by
   judgement. A target with a single inbound reference MUST instead use the Requirement number plus
   a row label or symbol name. This bounds anchor growth: each anchor is a maintenance obligation
   that must be re-checked on every rename of the thing it labels.

3. **Anchor uniqueness and namespace hygiene.** Within a single spec file every `id` MUST be
   unique, and every `### Requirement:` heading MUST be immediately preceded by an HTML anchor
   element on its own line, whose `id` attribute is that Requirement's id. An anchor element
   quoted inside prose or inside a code span MUST NOT
   appear in a Requirement body — a quoted literal still occupies the id namespace when the
   document is parsed, and two Requirements sharing an id makes every anchor reference ambiguous.

3a. **Cross-capability id ambiguity (qualification, not renumbering).** The uniqueness obligation in
   clause 3 is **deliberately scoped to a single spec file**; it does not require ids to be unique
   across capabilities, and renumbering to achieve such uniqueness is NOT the remediation for an
   ambiguous reference. Where one id exists in more than one capability, a reference to it MUST
   carry a capability qualifier per clause 1a, and MUST otherwise be **counted and reported as
   ambiguous** rather than silently accepted. Reporting is by classified count in the lint summary,
   not by hard failure, because an ambiguous reference is an under-specified reference, not a
   broken one — the same distinction C4 already draws.

4. **Resolvability.** Every `req-N`, `#req-N`, and `#req-N-slug` reference in a peer spec, in
   `src/**`, or in `tests/**` MUST resolve to an anchor that exists in the named capability.
   4a. **Quoted source text freshness.** A spec that quotes a source assignment MUST
   quote the file's CURRENT text. When a spec names a source symbol as
   `module.py::SYMBOL` and then quotes the assignment, the quotation MUST equal that
   assignment line in the named module, with any trailing comment stripped and runs of
   whitespace normalised; a quotation that is only a PREFIX of the current line is
   stale and MUST be reported (check C9), because a whole-file substring test accepts
   such a quotation. The named module MUST exist in this repository: a pointer whose
   module does not exist MUST be reported (check C9), because a renamed module would
   otherwise leave the quotation unchecked forever, with no report. A pointer into
   `tests/` names a test rather than a source assignment, and is outside this clause.

5. **Enforcement.** The checks this Requirement mandates MUST be distributed across the lint scripts
   named below, each of which MUST exit non-zero on any violation it detects:

   | Check | Enforcing script |
   |---|---|
   | C1 (no line-number reference) | `scripts/lint_no_line_pointers.py` |
   | C2 (anchor uniqueness and coverage) | `scripts/lint_no_line_pointers.py` |
   | C3 (no anchor literal inside a code span) | `scripts/lint_no_line_pointers.py` |
   | C4 (reference resolvability) | `scripts/lint_no_line_pointers.py` |
   | C5 (title binding, per clause 1a) | `scripts/lint_req_gov_6_citation.py` |
   | C6 (cross-capability ambiguity report, per clause 3a) | `scripts/lint_req_gov_6_citation.py` |
   | C7 (reference form admissibility, per clause 1a) | `scripts/lint_req_citation_form.py` |
   | C8 (capability qualifier reach, per clause 1a) | `scripts/lint_req_citation_form.py` |
   | C9 (quoted source text freshness, per clause 4a) | `scripts/lint_req_citation_form.py` |

   All of them MUST be discovered by the single entry point `uv run python scripts/run_gates.py`
   through its `scripts/lint_*.py` glob, so that adding a lint requires no edit to any enumerated
   list, per `req-gov-7`.

6. **Historical-citation exemption.** A line-number reference that records history — a
   superseded coordinate, a pre-change location, or a prior-commit citation — is exempt from
   C1 when the line carries an explicit historical marker (`pre-this-change`, `histor`, the
   original-language marker, a prior commit id, `was`, `before`, or an explicit move arrow). The
   exemption is by marker, not by a registry of exempted files, so that the exemption surface
   stays visible in the document itself.

7. **Archive copies are out of scope.** `openspec/changes/**` is NOT scanned. An archived change is
   the historical record of what a past change did; retro-editing it would falsify that record. A
   pointer introduced by a change is corrected in the live spec by the change that closes it.

**Source:** `CLAUDE.md` §3 (source reverse-link rules and archive preconditions), `CLAUDE.md` §6, change `2026-10-23-fix-req-citation-integrity-and-stale-spec-quotations` design.md (Decisions D1–D8)
(anchor coverage requirement), change
`2026-10-03-fix-a4-line-pointer-drift-and-anchor-contract` design.md (Decisions D1-D8), change
`2026-10-17-enforce-req-gov-6-cross-reference-citation` design.md (Decisions D1-D6)

#### Scenario: a line-number reference is rejected

- **WHEN** a peer spec, `src/**` file, or `tests/**` file contains a line-number cross-reference
  such as `<capability> L<line>`, `req-<N> L<line>`, `<capability> L<first>-L<last>`, `line <number>`, or
  `<module>.py:<line>` that is not an exempt historical citation
- **THEN** `scripts/lint_no_line_pointers.py` MUST report a violation naming the file, the line,
  and the matched reference
- **AND** the lint MUST exit non-zero
- **AND** the reference MUST be rewritten to one of the permitted forms in clause (1)

#### Scenario: a technical label is not a line reference

- **WHEN** a document uses `L` followed by a digit as a technical label, for example `d_c[L2-step2]`
  or `L4-postmean`, where the digits denote a layer or step rather than a line
- **THEN** `scripts/lint_no_line_pointers.py` MUST NOT report it
- **AND** the label MUST remain greppable as its own token

#### Scenario: a single-reference target does not earn a block anchor

- **WHEN** the inbound-reference census reports exactly 1 inbound reference for a target
- **THEN** no block-level anchor MUST be minted for it
- **AND** the referring site MUST name the Requirement plus a row label or symbol name instead

#### Scenario: a quoted anchor literal is rejected

- **WHEN** a Requirement body contains an anchor literal inside prose or inside a code span, for
  example — any Requirement's own anchor element, whichever id it carries —
- **THEN** `scripts/lint_no_line_pointers.py` MUST report a C3 violation
- **AND** the id namespace of that spec MUST remain free of the duplicate
- **AND** the body MUST reference the target by `` `#req-20` `` plus its title instead

#### Scenario: the lint discriminates against the pre-change tree

- **WHEN** `scripts/lint_no_line_pointers.py` is evaluated against the repository state before this
  change
- **THEN** it MUST report C1 violations and exit non-zero
- **AND** it MUST report green only against the post-change state, so that a silently-passing
  check is itself detectable

#### Scenario: an unbound whole-Requirement reference is rejected

- **WHEN** a line contains a whole-Requirement reference (`Req N`, `req-N`, or `` `#req-N` ``) that
  carries no title fragment of at least 8 characters matching the target Requirement's heading
  text, no `#req-N` anchor token, and — where the id is ambiguous across capabilities — no capability
  qualifier before it
- **THEN** `scripts/lint_req_gov_6_citation.py` MUST report a C5 violation naming the file, the line,
  the reference, and the target id it failed to bind
- **AND** the lint MUST exit non-zero
- **AND** a quotation alone MUST NOT satisfy C5 unless its content is a substring of the target
  Requirement's heading text — quoting a guarantee sentence or a formula body is not title binding

#### Scenario: a bare reference to a cross-capability shared id is counted, not failed

- **WHEN** an id exists in more than one capability and a reference to it carries no capability
  qualifier before it on the same line
- **THEN** `scripts/lint_req_gov_6_citation.py` MUST count it in its ambiguity report, classified by
  cause, and MUST NOT exit non-zero on that ground alone
- **AND** the summary MUST disclose the judged total alongside the ambiguous count, so that the
  ambiguous figure cannot be read as coverage
- **AND** `wayfinder` and `decompmoe-skeleton` sharing `req-1` through `req-22` MUST NOT be reported
  as duplicate ids, because clause 3 uniqueness is per-file

#### Scenario: the citation lint discriminates against the pre-change tree

- **WHEN** `scripts/lint_req_gov_6_citation.py` is evaluated against the repository state before this
  change
- **THEN** it MUST report C5 violations for the known unbound references and exit non-zero
- **AND** it MUST report green only against the post-migration state, so that a silently-passing
  check is itself detectable

### Requirement: Loop Severity Framework Gap Closure

The system MUST close two severity-framework gaps observed in the DecompMoE audit-verification loop (per `.audit/audit-verification/audit-verification.md` 9 meta-发现清单 #6 severity 误标 pattern + #8 dormant bug framework gap, both surfaced after verify-30 三轴收官 2026-09-19): (a) the current `LOOPS.md` severity framework is **pure reactive** — only upgrading to HIGH when finding has already infected `src/`, leaving dormant bugs (0 active impact but high latent risk × trigger probability) unaddressed; (b) the audit-verification loop has a **default-MEDIUM inertia** bias — when finding text already contains explicit severity keywords (`低危`/`正面记录`/`不构成硬冲突`), audit-verification verdicts still tend to use MEDIUM rather than adopting the finding's self-graded severity.

Concrete obligations:

1. **Dormant bug escalation trigger** — if a finding's `latent_risk ∈ {MEDIUM, HIGH}` OR `trigger_probability ∈ {MEDIUM, HIGH}` (either-dimension rule, per independent-dimension criterion), the audit-verification verdict severity MUST escalate to `HIGH dormant-bug`, even when the current functional impact is 0. The dormant-bug classification is **proactive risk management**, distinct from the reactive HIGH-upgrade rule (which requires "已传染 src/"); the two rules coexist and are applied independently.

   - `latent_risk ∈ {LOW, MEDIUM, HIGH}` evaluation criteria:
     - `LOW` — finding stale value not currently in any foreseeable code path (e.g. doc-level only)
     - `MEDIUM` — finding stale value will affect a deferred feature with limited blast radius (e.g. optional debug metric, optional aux loss)
     - `HIGH` — finding stale value will cause fatal error or 10x+ performance regression if the deferred feature is implemented (e.g. 48 orphan clusters, NaN propagation, security bug)
   - `trigger_probability ∈ {LOW, MEDIUM, HIGH}` evaluation criteria:
     - `LOW` — finding stale value lives in an unused stub / never-read dead code / explicitly-archived ticket
     - `MEDIUM` — finding stale value lives in a ticket that may be read for related-but-not-immediate work
     - `HIGH` — finding stale value lives in the ONLY explicit spec for a deferred feature that the next implementer will read first
   - **Escalation rule**: severity up to `HIGH dormant-bug` ⟺ `latent_risk ∈ {MEDIUM, HIGH} ∨ trigger_probability ∈ {MEDIUM, HIGH}` (either-dimension rule — conservative, max coverage). When both dimensions are `LOW`, finding retains its current MEDIUM (no escalation).

2. **Audit self-correction (reading-finding-text-first rule)** — before the audit-verification loop decides verdict severity in axis-γ 复核, the loop MUST first grep the finding text against the keyword set `{"低危", "正面记录", "正面alignment", "不构成硬冲突", "phasing deferred", "not implemented", "NOT IMPLEMENTED", "no_op", "deferred"}`. If any keyword matches, the loop MUST adopt the finding's self-graded severity:
   - `{"低危", "不构成硬冲突"}` → verdict-LOW
   - `{"正面记录", "正面alignment"}` → verdict-INFO
   - `{"phasing deferred", "not implemented", "NOT IMPLEMENTED", "no_op", "deferred"}` → trigger dormant-bug assessment (per obligation 1)

   The verdict text MUST cite which keyword triggered the auto-adoption (e.g. `finding-keyword "低危文字漂移" → verdict-LOW`). The loop MUST NOT default to MEDIUM if finding-text-explicit severity is detectable from keywords. This rule is **preventive** (applied before default-MEDIUM inertia kicks in), not post-hoc.

3. **Verdict embedding obligation** — every audit-verification verdict MUST embed in its severity-decision text the form `finding-keyword "<kw>" × finding-text-self-grade "<grade>" ⇒ verdict-<severity>` (e.g. `finding-keyword "低危文字漂移" × finding-text-self-grade "LOW" ⇒ verdict-LOW`; for dormant-bug case, `finding-keyword "NOT IMPLEMENTED" × latent_risk "HIGH (48 orphan clusters fatal)" × trigger_probability "HIGH (any Phase 0 reader reads ticket L100)" ⇒ verdict-HIGH dormant-bug`). The embedded form is the audit trail that the rule was honored.

4. **`LOOPS.md` reference binding** — `LOOPS.md` §DecompMoE audit-verification loop "Cycle 单元"段 axis-γ 子段 and §DecompMoE spec-math audit loop "Finding 升格路径"段 MUST each reference this Requirement as the single source of truth for the dormant-bug escalation and audit self-correction clauses. `LOOPS.md` MUST NOT restate the rule in different wording (drift risk); instead it cites this Requirement by capability path (`governance/spec.md` req `Loop Severity Framework Gap Closure`) and Scenario ID.

5. **LOOPS.md version-control prerequisite** — any `LOOPS.md` surgical edit MUST operate on a `LOOPS.md` that is tracked in the repository's git history (not untracked). The change that first adds new content to `LOOPS.md` MUST split into two commits: (i) `chore(audit): import LOOPS.md to version control` (pure import with no content change), then (ii) the substantive edit commit. This prerequisite ensures the audit-verification loop has stable anchors when grepping `LOOPS.md` line numbers in future cycles.

**Source:** `CLAUDE.md` §3 (LOOPS.md is a project-level process doc parallel to `CLAUDE.md`, both governance-origin); `CLAUDE.md` §2 (truth-source hierarchy — spec > doc > code, so process rules live in spec not in LOOPS.md); change `08-fix-loops-md-dormant-bug-framework` design.md (Decision 1 — closed-form dormant-bug risk function `latent_risk ∈ {MEDIUM, HIGH} ∨ trigger_probability ∈ {MEDIUM, HIGH}` ⇒ HIGH dormant-bug; Decision 2 — reading-finding-text-first rule). Test anchors unchanged from the meta-finding surface (in `.audit/audit-verification/audit-verification.md` `verify-30` 三轴收官 evidence): meta-06 (severity 误标 pattern, 2/24 = 8.3% 误标率, verify-21 + verify-24 实证 cycle-17 INFO + cycle-1 LOW 双误标); meta-08 (dormant bug framework gap, verify-18 实证 cycle-13 latent_risk=HIGH × trigger_probability=HIGH ⇒ dormant-bug, 原话建议 L1358-1359 "建议 LOOPS.md 修订: 在 LOOPS.md severity 框架中加 dormant bug 升级条款"); cycle-5 retro-application as no-op boundary case (L1349 latent_risk=LOW + spec 已 supersede ⇒ MEDIUM retained); cycle-17 finding-keyword "正面记录" → verdict-INFO (L1542); cycle-1 finding-keyword "低危文字漂移" → verdict-LOW (cycle-1 finding-1 record); `LOOPS.md` "Finding 升格路径" 段 (scope of LOOPS-B edit); `LOOPS.md` "audit-verification loop axis-γ" 子段 (scope of LOOPS-A edit); `LOOPS.md` "修改记录" 段 (scope of LOOPS-C edit); `openspec/specs/governance/spec.md` req-gov-19 "Source Field Format Invariant for OpenSpec Specs" "governance-origin requirements trigger lint failure" Scenario (governance-migration justification for this Requirement living in `governance/spec.md` not `wayfinder/spec.md`); `openspec/specs/governance/spec.md` req-gov-1 (Test Guard Precision for Closed-Form Numerical Claims — design precedent for governance-origin Requirement); `openspec/specs/governance/spec.md` req-gov-2 (Ticket `(historical, ...)` supersede annotation pattern — pre-existing meta Requirement, NOT modified by this delta; `req-gov-3` chosen to avoid anchor collision).

> **Note**: The `LOOPS.md` line ranges (L64-69, L118-122, L178-198) reference **pre-edit** positions; post this change's surgical edits, those sections shift to L64-70 (Finding 升格路径 +1 bullet for dormant bug 升级条款), L118-124 (axis-γ 子段 +1 line for Reading finding text first rule + 1 line for dormant bug HIGH bullet), L180-201 (修改记录段 + 1 entry). Future readers using these references should `git log --follow LOOPS.md` for line-range history.

#### Scenario: Dormant bug latent risk × trigger probability escalates to HIGH

- **WHEN** an audit-verification loop's axis-γ 复核 finds that a finding satisfies the dormant-bug risk function (`latent_risk ∈ {MEDIUM, HIGH} ∨ trigger_probability ∈ {MEDIUM, HIGH}`, the either-dimension rule)
- **THEN** the audit-verification verdict severity MUST escalate to `HIGH dormant-bug`, distinct from the reactive HIGH (传染 src/) upgrade
- **AND** the verdict MUST cite both `latent_risk` value and `trigger_probability` value explicitly with reasoning (e.g. `latent_risk=HIGH (48 orphan clusters fatal if Phase 0 implemented) × trigger_probability=HIGH (any future Phase 0 reader reads ticket `wayfinder/tickets/A6b-1.md`) ⇒ HIGH dormant-bug`)
- **AND** the cited reasoning MUST be retrievable from the finding's own evidence section (no external reference required); the audit trail is self-contained
- **AND** when both `latent_risk` and `trigger_probability` are `LOW`, finding retains its current MEDIUM (no escalation); this case is the no-op boundary that distinguishes dormant-bug from ordinary stale-finding
- **AND** the scenario is verified by retro-application to `.audit/audit-verification/audit-verification.md` cycle-13 finding 1 (verify-18 evidence L1316-1322): `latent_risk=HIGH` (48 orphan clusters fatal if Phase 0 implemented) × `trigger_probability=HIGH` (any future Phase 0 reader reads ticket `A6b-1.md` "各阶段详细动作" 段) ⇒ dormant-bug HIGH upgrade (was MEDIUM borderline + dormant bug 标注 pre-this-change, becomes HIGH dormant-bug post-this-change)
- **AND** the scenario is verified by retro-application to `.audit/audit-verification/audit-verification.md` historical cycle-5 finding 1 (verify-18 evidence L1349): `latent_risk=LOW` (spec 已 supersede) × `trigger_probability=LOW` (ticket 已 deprecated for forward Phase 0 — **inferred**; source L1349 comparison table has only `finding / 当前 impact / latent risk / severity 评级` 4 columns and **no `trigger_probability` column**; inference: cycle-5 stale claim is doc-level θ_Voronoi drift (52° vs 67.24°) per the table's "低 (spec 已 supersede)" annotation, AND cycle-5 ticket has been superseded by spec req-11 (4070 MVP Hyperparameter Set; the audit log cited this point as req-1) verbatim (verify-2 axis-β CITE-OK×4 records this supersede), so trigger_probability meets the LOW criterion "explicitly-archived ticket" from this Requirement's obligation 1 evaluation criteria — cross-referenced from cycle-13 evidence base showing the same author flagged `trigger_probability` as inferable from spec/ticket state) ⇒ MEDIUM retained (no dormant-bug escalation); cycle-5 is the no-op boundary case

#### Scenario: Audit self-correction reads finding-text-explicit severity before defaulting to MEDIUM

- **WHEN** audit-verification axis-γ 复核 begins for any finding
- **THEN** the loop MUST grep finding text against the keyword set `{"低危", "正面记录", "正面alignment", "不构成硬冲突", "phasing deferred", "not implemented", "NOT IMPLEMENTED", "no_op", "deferred"}` BEFORE deciding verdict severity (preventive step)
- **AND** if `{"低危", "不构成硬冲突"}` matches, the verdict MUST adopt `LOW` (not MEDIUM)
- **AND** if `{"正面记录", "正面alignment"}` matches, the verdict MUST adopt `INFO` (not MEDIUM)
- **AND** if `{"phasing deferred", "not implemented", "NOT IMPLEMENTED", "no_op", "deferred"}` matches, the verdict MUST trigger dormant-bug assessment per Scenario above (not direct MEDIUM)
- **AND** the verdict text MUST cite which keyword triggered the auto-adoption (e.g. `finding-keyword "低危文字漂移" → verdict-LOW`; `finding-keyword "正面记录" → verdict-INFO`; `finding-keyword "NOT IMPLEMENTED" → trigger dormant-bug assessment`)
- **AND** the loop MUST NOT default to MEDIUM if finding-text-explicit severity is detectable from keywords (preventive override)
- **AND** the scenario is verified by retro-application to `.audit/audit-verification/audit-verification.md` cycle-17 finding 1 (verify-21 evidence L1534-1564): finding text contains `正面记录` + `alignment 完美` ⇒ verdict MUST be INFO (was MEDIUM 误标 pre-this-change, becomes INFO post-this-change via finding-keyword "正面记录" auto-adoption)
- **AND** the scenario is verified by retro-application to `.audit/audit-verification/audit-verification.md` cycle-1 finding 1 (verify-24 evidence L1795-1813): finding text contains `不构成硬冲突` + `低危文字漂移` ⇒ verdict MUST be LOW (was MEDIUM 误标 pre-this-change, becomes LOW post-this-change via finding-keyword "低危文字漂移" auto-adoption)
- **AND** the scenario's mislabeling-rate target is 0% (was 8.3% = 2/24 pre-this-change, per verify-21 + verify-24 evidence); future audit-verification loops MUST track this metric and any regression to >0% indicates reading-finding-text-first rule violation


### Requirement: Ticket Advisory Boundary — Stale Contamination Monitoring

The advisory status of `wayfinder/tickets/*.md` (per `CLAUDE.md` §8 "2026-08-21 裁决") SHALL NOT be interpreted as "ticket stale has no operational impact". Specifically:

1. **Advisory non-binding scope** — tickets MAY be superseded by OpenSpec changes without amending the ticket itself; this is the ONLY meaning of "advisory". The advisory scope covers ticket-edit policy (whether ticket text may diverge from spec) and does NOT extend to claims about ticket-side information having no downstream effect on `src/` or `tests/`.

2. **Operational impact** — ticket stale values MAY propagate to `src/` via three empirically-observed channels: (i) MVPConfig default values copied directly from ticket numbers (per `commit adf41ef` 2026-09-19 history: `MVPConfig.beta_initial = 1.0` was originally sourced from `wayfinder/tickets/A4-1.md` `β_0 ≈ 1.0`; closed by `commit adf41ef` migrating to spec closed-form `0.1 + 31.9 · Sigmoid(γ_init)`); (ii) tests `assert MVPConfig().field == stale_value` LOCKS the propagation (per `commit adf41ef` history: `tests/test_beta.py::test_beta_param_init_default` originally had `assert MVPConfig().beta_initial == 1.0`; closed by migration to `pytest.approx(expected, abs=1e-3)` deriving expected from spec closed form); (iii) any implementation reading ticket directly without consulting spec reproduces stale values (cycle-9 worst-case: ticket `A6a-2.md` `f_i^avg < 1/128` historical vs spec `1 / (2 · N_e)` parameterized form, the `src/` boundary now uses spec parameterization per `src/decompmoe/safeguards.py::_dead_expert_threshold` `_dead_expert_threshold(N_e) = 1.0 / (2.0 * N_e)`).

3. **Monitoring obligation** — `.audit/audit-verification/audit-verification.md` MUST periodically verify the ticket ↔ spec ↔ src triangle for drift propagation. The empirical evidence base (cycle-9 ticket-stale pattern + remaining MEDIUM finding family across multiple cycles) establishes that "ticket-stale → src-pollution" is a recurring pattern requiring active monitoring, NOT a passive advisory. A "传染链已断" verdict (the spec is the truth source and the stale propagation has been interrupted at the `src/` boundary) does NOT exempt the project from this monitoring obligation — recurrence remains possible whenever a new contributor reads a ticket without consulting the corresponding spec. The path named in this clause is the one that exists in the repository (`.audit/audit-verification/audit-verification.md`); the bare `.audit/audit-verification.md` form previously named here does not resolve.

4. **Drift remediation protocol** — when ticket stale is detected propagating to `src/`: (a) ticket MUST receive a `(historical, <original reading>; superseded by spec req-N <Requirement title> (`#req-N`) via <change> Decision M)` annotation preserving the decision chain (canonical form per `openspec/specs/governance/spec.md` req-gov-19 "Source Field Format Invariant for OpenSpec Specs" Scenario "every Source field contains a wayfinder ticket reference"; the line-addressed `req-N L###` variant is legacy and MUST NOT be newly written); (b) `src/` default values MUST be updated to spec canonical values; (c) tests using `assert == stale_value` MUST migrate to `pytest.approx(spec_value, abs=...)` per `CLAUDE.md` §6 第 8 条 float closed-form convention (formalized by `req-gov-1`).

**Source:** `CLAUDE.md` §8 (cycle-7 audit-verification meta-洞察 boundary clarification, amended by this change)

#### Scenario: ticket advisory scope is bounded to ticket-edit policy

- **WHEN** a developer reads `CLAUDE.md` §8 "ticket 为历史决策记录（参考性、非约束性）" together with this Requirement's clause (1)
- **THEN** the advisory interpretation MUST be limited to ticket-edit policy (whether `wayfinder/tickets/*.md` text may diverge from spec), and MUST NOT be extended to claims that ticket-side numerical values have no downstream effect on `src/` or `tests/`

#### Scenario: three contamination channels are independently verifiable

- **WHEN** audit-verification loop checks ticket ↔ spec ↔ src triangle for drift propagation (per clause (3) monitoring obligation)
- **THEN** the three contamination channels enumerated in clause (2) — (i) MVPConfig default values copied from ticket, (ii) tests `assert == stale_value` LOCKS, (iii) reader-ticket-not-spec reproductions — MUST each be independently verifiable by (a) `grep` of MVPConfig dataclass fields against ticket numerical claims, (b) `grep` of `assert MVPConfig().field ==` patterns in `tests/`, (c) absence of canonical-API guards in any module reading ticket-derived constants directly

#### Scenario: drift remediation protocol enforces three-step closure

- **WHEN** a ticket-stale finding is detected propagating to `src/` (per audit-verification three-axis verdict or independent reviewer)
- **THEN** closure of that finding MUST execute the three steps enumerated in clause (4) — (a) ticket `(historical, ...)` annotation, (b) `src/` default value update, (c) tests `pytest.approx` migration — in that order, and a partial closure (e.g., step (a) without (b) and (c)) MUST NOT be considered a fully-closed finding under this Requirement

#### Scenario: the monitoring obligation names a path that resolves

- **WHEN** a reader resolves the path named in clause (3) against the repository tree
- **THEN** the named path MUST exist as a readable file; a monitoring obligation pointing at a path that does not resolve leaves the obligation without an executable referent and MUST be reported as a defect


## ADDED Requirements

### Requirement: Source Field Format Invariant for OpenSpec Specs

Every `**Source:**` field in `openspec/specs/**/spec.md` MUST carry a backtick-wrapped primary reverse-link as its first top-level item — `CLAUDE.md` for `governance`, `wayfinder/tickets/<ID>.md` for the other capabilities — with optional secondary `change ... design.md` references only after it. The format and zero-exemption checks below are enforced by `scripts/lint_no_source_field_drift.py`.

#### Scenario: Source-field format contract and structural checks
- **WHEN** a `**Source:**` field in `openspec/specs/**/spec.md` is written or audited
- **THEN** the following normative format contract and structural checks MUST hold:

Every `**Source:**` field in `openspec/specs/**/spec.md` MUST carry a **primary reverse-link** to its design lineage as the **first top-level item** of the field, with each reverse-link token **wrapped in backticks** (inline code span). The required primary reverse-link is per-capability:

- `openspec/specs/governance/spec.md` — primary reverse-link MUST be a backtick-wrapped `CLAUDE.md` reference (governance-origin lineage).
- All other `openspec/specs/**/spec.md` (wayfinder-ticketed, decompmoe-skeleton, future peers that cite wayfinder tickets) — primary reverse-link MUST be a backtick-wrapped `wayfinder/tickets/<ID>.md` reference.

A `change <name> design.md (Decision N)` reference MAY appear additionally as a **secondary** link after the primary reverse-link, but its presence does NOT substitute for the primary ticket / governance reverse-link. The primary reverse-link MUST NOT be preceded by any `change \`foo\` design.md (Decision N)` clause or other secondary reference.

When the ticket's value at the time of writing differs from the current spec value (e.g. a threshold changed by a later change), the primary ticket reference MUST use the `(historical, <original-value>; superseded by <change> Decision N)` annotation format — preserving the ticket's original value, marking it as historical, and naming the superseding change explicitly. Naked ticket references that omit the annotation but imply current-value parity with the spec are NOT permitted for tickets whose recorded value has been superseded.

This invariant MUST be enforced at archive time by `scripts/lint_no_source_field_drift.py`. The lint script performs three structural checks on every `**Source:**` line:

1. **Capability-aware presence, two independent parts** — the line MUST contain the per-capability required primary reverse-link marker (`CLAUDE.md` for governance, `wayfinder/tickets/` for all others), AND at least one backtick-wrapped code span MUST name a concrete file in the per-capability required form: `wayfinder/tickets/<ID>.md` for ticket lineage (where `<ID>` is the ticket file's stem, e.g. `A4-1`), or the literal `CLAUDE.md` for governance, which has no file to name. The bare directory form `wayfinder/tickets/` and the extension-less form `wayfinder/tickets/<ID>` MUST each be reported as violations: neither resolves to a file, and at the gate they are indistinguishable from the canonical form, so an untraceable reverse-link could pass.
2. **Backtick wrapping** — every occurrence of the per-capability required primary reverse-link substring MUST appear inside a backtick-delimited code span; a reverse-link that appears outside a code span is a violation regardless of substring presence.
3. **Primary-first ordering** — the first top-level item (the substring from the `**Source:**` marker up to the first `,` or `;` at paren-depth 0, with code-span atomicity so a delimiter inside a backtick pair does NOT split) MUST be a backtick-wrapped code span whose contents include the per-capability required primary reverse-link substring.

The three checks are independent — a line may fail ① while passing ②③ (substring present, backticked, first item is the backticked primary), or fail ②③ while passing ① (substring present in plain text), or fail all three. The lint script reports each violation with a distinct reason code so a developer can fix the right thing.

The rules are content-based (not line-number based) so they survive spec edits without producing chronic exemption-table rot. The rules are zero-exemption: NO lines are permitted to bypass them, including governance-level requirements whose design origin is a `CLAUDE.md` amendment rather than a ticket (governance is honored by the per-capability substring dispatch, NOT by a carve-out).

#### Scenario: every Source field contains a wayfinder ticket reference

- **WHEN** `scripts/lint_no_source_field_drift.py` is run against `openspec/specs/**/spec.md`
- **THEN** the script enumerates every line beginning with `**Source:**` and verifies (a) the line contains the per-capability marker substring `wayfinder/tickets/` (or `CLAUDE.md` for the governance capability), and (b) at least one backtick-wrapped code span matches the per-capability form (`wayfinder/tickets/<ID>.md`, or the literal `CLAUDE.md` for governance)
- **AND** the script exits with code `0` if and only if every such line satisfies the substring check
- **AND** the script outputs a per-line violation report (file path, line number, the violating line content) when any violation exists, with no aggregate-only summary that hides which line failed

#### Scenario: superseded values use the historical annotation format

- **WHEN** a spec Requirement's value differs from the corresponding `wayfinder/tickets/<ID>.md` original value
- **THEN** the Source field MUST be written as `**Source:** \`wayfinder/tickets/<ID>.md\` (historical, <original-value>; superseded by <change-name> Decision <N>), change \`<change-name>\` design.md (Decision <N>)`
- **AND** the `(historical, ...)` annotation MUST include the original value (e.g. a threshold, a constant, a formula term) so a reader can reconstruct the design history without leaving the spec

#### Scenario: governance-origin requirements trigger lint failure

- **WHEN** a spec Requirement's design origin is a `CLAUDE.md` amendment (or a commit amending `CLAUDE.md`) rather than any `wayfinder/tickets/*.md` ticket
- **THEN** the Source field is **required** to still contain a per-capability required reverse-link (`CLAUDE.md` for the governance capability; for wayfinder-ticketed capabilities, a `wayfinder/tickets/<ID>.md` reference with an honest `(historical, ...)` annotation)
- **AND** any such requirement whose honest annotation cannot be written (because no A* ticket is its legitimate design predecessor) MUST be migrated to a separate governance capability (e.g. `openspec/specs/governance/spec.md`) before archive, so the wayfinder main spec never carries Source fields the lint rule cannot validate
- **AND** until such migration occurs, the lint failure on that specific line is the **intended design signal** that the change owning that line is incomplete — it MUST NOT be silently suppressed by an exemption table

#### Scenario: reverse-link must be wrapped in backticks

- **WHEN** a `**Source:**` line in `openspec/specs/**/spec.md` contains the per-capability required primary reverse-link marker (`wayfinder/tickets/` for wayfinder-ticketed / decompmoe-skeleton specs, `CLAUDE.md` for governance specs) OUTSIDE a backtick-delimited code span
- **THEN** `scripts/lint_no_source_field_drift.py` MUST report a violation with reason `"unbackticked reverse-link: <substring>"` for that line
- **AND** the lint script's check is structural: it MUST strip code spans from the line body and verify that the remaining (unbackticked) text does NOT contain the required substring
- **AND** a backtick-wrapped reverse-link on the same line that satisfies ① still passes (multiple backticked reverse-links on a single line are permitted, e.g. `**Source:** \`wayfinder/tickets/A2-1.md\`, \`wayfinder/tickets/A2-2.md\``)
- **AND** the scenario is verified by `tests/test_lint_no_source_field_drift.py::test_unbackticked_refs_flags_bare_substring` and `::test_unbackticked_refs_ignores_backticked_substring`

#### Scenario: primary reverse-link must be the first top-level item

- **WHEN** a `**Source:**` line in `openspec/specs/**/spec.md` is split by `,` or `;` at paren-depth 0 (with code-span atomicity: a backtick toggles an atomic flag so a delimiter inside a code span does NOT split)
- **THEN** the first top-level item MUST be a backtick-wrapped code span whose contents include the per-capability required primary reverse-link substring
- **AND** `scripts/lint_no_source_field_drift.py` MUST report a violation with reason `"first item is not the primary reverse-link (first code span = <...>, required substring = <required>)"` for any line whose first top-level item is not the primary reverse-link
- **AND** the lint script's split is paren-depth aware: a comma inside `(...)` does NOT split (e.g. `**Source:** \`wayfinder/tickets/A6a-2.md\` (initial A6a-2 design intent), change \`fix-openspec-doc-bugs\` design.md (Decision 1, 2)` has only TWO top-level items, not four)
- **AND** the lint script's split is code-span atomic: a comma inside `` `...` `` does NOT split (e.g. `**Source:** \`wayfinder/tickets/A2-1.md\`, change \`foo, bar, baz\` design.md (Decision 1)` has only TWO top-level items, not four)
- **AND** the scenario is verified by `tests/test_lint_no_source_field_drift.py::test_split_top_level_items_paren_depth` and `::test_first_item_must_be_primary_reverse_link`

#### Scenario: secondary references in parenthetical annotations use bare ticket IDs

- **WHEN** a `**Source:**` line's primary reverse-link is backtick-wrapped as the first top-level item, and a parenthetical annotation immediately following the primary contains a ticket reference (e.g. a `supersedes` or `compare with` clause)
- **THEN** the annotation's ticket reference MUST be written as a bare ticket ID (e.g. `A6a-2.md`), NOT as a backtick-prefixed full path (e.g. `` `wayfinder/tickets/A6a-2.md` ``)
- **AND** the reason is: a bare full-path reference inside a paren annotation would (under the strict reading of check ② "every occurrence of the per-capability required primary reverse-link substring MUST appear inside a backtick-delimited code span") trigger an `unbackticked reverse-link` violation on the secondary occurrence — because `wayfinder/tickets/` is a substring prefix that appears in any full-path ticket reference
- **AND** the canonical live example is `openspec/specs/wayfinder/spec.md` `req-13` 的 `**Source:**` 字段: ``**Source:** `wayfinder/tickets/A6a-2.md` (historical, threshold `1/128`), change `fix-openspec-doc-bugs` design.md (Decision 7 — threshold superseded by `1/(2·N_e)`)`` — the paren annotation uses bare `1/128` (the value), bare `1/(2·N_e)` (the superseding formula), and bare ticket IDs in change-decision clauses; it MUST NOT use `` `wayfinder/tickets/...` `` in any non-first-item paren annotation
- **AND** the scenario is verified by `tests/test_lint_no_source_field_drift.py::test_first_item_is_primary_with_historical_annotation`

#### Scenario: tokenizer handles single-backtick code spans only

- **WHEN** a `**Source:**` line uses Markdown constructs that the lint script's hand-rolled tokenizer does NOT support — namely double-backtick code spans (`` ``...`` ``), backslash-escaped backticks (`\\\``), or multi-line Source fields whose `,` / `;` delimiters appear on subsequent lines
- **THEN** the lint script MUST report a violation for the line (rather than silently passing or raising an unhandled exception)
- **AND** the canonical double-backtick behavior: a `` `` `` toggles `in_code_span` to False immediately, so all subsequent text is treated as outside code span. A Source line written with double-backtick spans will be parsed by the lint as if it used single-backtick spans — which will likely produce a false-positive `unbackticked reverse-link` violation on the second half of the double-backtick span content
- **AND** the canonical backslash-escape behavior: `\`` is treated as a regular character (the escape is not recognized), so the next backtick will toggle `in_code_span` normally — producing unpredictable parse state
- **AND** the canonical multi-line behavior: the lint script reads `**Source:**` lines one line at a time; a Source field whose content continues onto subsequent lines is NOT concatenated — the subsequent lines are scanned as separate `**Source:**` lines (none of which will match the regex), and the original line's body is processed as a self-contained single-line Source field, almost certainly failing check ① because the body is incomplete
- **AND** the convention enforced by this Scenario is: Source fields MUST use single-backtick code spans exclusively, MUST NOT use backslash-escapes inside backticks, and MUST be written on a single line. Any violation of these conventions MUST be fixed by rewriting the line, not by expecting the lint script to handle the edge case
#### Scenario: Bare-directory and extension-less reverse-link forms are violations

- **WHEN** a `**Source:**` line's only ticket reverse-link is the bare directory form `` `wayfinder/tickets/` `` or the extension-less form `` `wayfinder/tickets/A4-1` ``
- **THEN** the script MUST report a violation stating that the reverse-link does not name a concrete file
- **AND** it MUST NOT be reported as passing merely because the marker substring is present, backtick-wrapped, and first
- **AND** the canonical form `` `wayfinder/tickets/A4-1.md` `` MUST pass unchanged
- **AND** the governance form `` `CLAUDE.md` `` MUST pass unchanged, since governance lineage names a file already and the tightened form check MUST NOT be asymmetric between capabilities

**Source:** `CLAUDE.md` §3 (Source 反链 lint rules — backtick wrapper and primary-first ordering); `CLAUDE.md` §6 第 8 条 (hard-constraint clause); change `fix-spec-citations-wording-and-hygiene` design.md (Decision 5 — migrate the Source-field format invariant to governance)
