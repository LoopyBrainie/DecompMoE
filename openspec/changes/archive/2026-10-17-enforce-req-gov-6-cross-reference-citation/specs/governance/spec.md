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

**Source:** `CLAUDE.md` §3 (source reverse-link rules and archive preconditions), `CLAUDE.md` §6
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
- **AND** `wayfinder` and `decompmoe-skeleton` sharing `req-1` through `req-23` MUST NOT be reported
  as duplicate ids, because clause 3 uniqueness is per-file

#### Scenario: the citation lint discriminates against the pre-change tree

- **WHEN** `scripts/lint_req_gov_6_citation.py` is evaluated against the repository state before this
  change
- **THEN** it MUST report C5 violations for the known unbound references and exit non-zero
- **AND** it MUST report green only against the post-migration state, so that a silently-passing
  check is itself detectable
