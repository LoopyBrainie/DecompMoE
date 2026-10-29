# Spec Delta

## ADDED Requirements

### Requirement: Ticket Drift Guard — Association Key And Value Comparison

A ticket's numeric value that contradicts the specification Requirement it is bound to MUST carry a `(historical, ...)` supersede annotation naming that Requirement. The binding MUST be derived mechanically from the specification capabilities' `**Source:**` fields and from the annotations in the ticket corpus; a registry of bindings MUST NOT be maintained. A machine check MUST decide this and MUST report every site where it does not hold.

#### Scenario: the association key is derived, not registered
- **WHEN** the check computes the binding set over the specification capabilities and the ticket corpus
- **THEN** every ticket named by a backtick-wrapped `wayfinder/tickets/<ID>.md` reverse link in a Requirement's top-level `**Source:**` field MUST appear as a lineage binding, the first such link in that field MUST be that Requirement's primary reverse link, and every `(historical, ...)` annotation naming a Requirement MUST appear as a supersession binding
- **AND** the derivation MUST reuse the tokenizer that already enforces the `**Source:**` field form rules, so that the binding set and the field form cannot disagree
- **AND** a ticket that neither surface binds MUST be reported in the summary as unbound, and MUST NOT be silently skipped

#### Scenario: a ticket value contradicting its bound Requirement is reported
- **WHEN** a bound ticket states, for a quantity in the declared vocabulary, a value that is not equivalent to any value the bound Requirement states for that quantity
- **THEN** the check MUST report the ticket file, the site, the bound Requirement, the quantity, and both values, and MUST exit non-zero when it runs in blocking mode

#### Scenario: the comparison decides by value-set membership
- **WHEN** the check compares a ticket site's value for a quantity against the bound Requirement
- **THEN** the site MUST be reported when its value is not a member of the set of values the Requirement states for that quantity
- **AND** the Rule MUST NOT require the Requirement to state exactly one value for the quantity, because a Requirement that tabulates several widths states several values for the same quantity and a single-value rule would make the comparison vacuous for exactly the quantities most worth comparing

#### Scenario: equivalence is decided at four significant digits
- **WHEN** two numeric values are compared for equivalence
- **THEN** they MUST be treated as equivalent when they are equal as numbers rounded to four significant digits, the narrative-precision convention the closed-form claims in this repository already use
- **AND** a value stated with a different unit, as a range, as an inequality, or as an enumeration MUST NOT be compared as a bare number, and MUST be reported as not comparable

#### Scenario: the compared vocabulary is declared here, not only in code
- **WHEN** the check determines which quantity tokens are eligible for comparison
- **THEN** the eligible tokens MUST be exactly `β_0`, `β_min`, `β_max`, `β^eff`, `γ_init`, `γ'`, `σ'`, `N_e`, `k`, `L`, `V`, `H`, `H_kv`, `d_k`, `d_c`, `d_model`, `d_ffn`, `θ_Voronoi`, `θ_{1/e}`, `versine`, `D_chord`, `MCI`, `CG`, `SP`, `n_i`, `p_i`, `w_i`
- **AND** extending that set MUST be a change to this Requirement, not to the implementation alone, so that the check's criterion stays predictable and its growth stays visible

#### Scenario: an annotated site is exempt and a misdirected annotation is reported
- **WHEN** a ticket site is covered by a `(historical, ...)` supersede annotation
- **THEN** the check MUST NOT report the site as a drift violation, and if the annotation names a Requirement that does not contradict that site, the check MUST report a stale annotation and exit non-zero

#### Scenario: the exemption follows the site, not the line
- **WHEN** a ticket site's covering annotation sits in the same block as the site rather than on the site's own line
- **THEN** the check MUST treat the site as exempt, because the annotation form in use places the annotation on the following line as well as inline
- **AND** a site covered by an explicit historical marker, or lying inside a block that quotes the specification verbatim, MUST NOT be reported either
- **AND** no exemption may be granted by a file-level registry: the exemption surface MUST remain visible in the artifacts themselves

#### Scenario: a drift violation is closed by an annotation, not by a silent edit
- **WHEN** a drift violation is closed
- **THEN** the ticket MUST receive a `(historical, ...)` supersede annotation naming the bound Requirement, in the canonical form fixed by `#req-gov-2`
- **AND** changing the ticket's stated value instead of annotating it is permitted only when the ticket's value, not the specification's, is the erroneous one, because a ticket is advisory and MUST NOT be edited in a way that changes the specification's meaning

#### Scenario: archive copies are out of scope
- **WHEN** ticket text carrying a contradicting value also appears inside `openspec/changes/archive/**`
- **THEN** the archived copy MUST be left byte-identical, and the check MUST NOT report it, because an archived change is the historical record of what a past change did

#### Scenario: the check cannot pass vacuously
- **WHEN** the check is evaluated against a synthetic ticket-and-Requirement pair whose values contradict each other
- **THEN** it MUST report that pair and exit non-zero
- **AND** the check's summary MUST disclose the judged population alongside the violation count, so that a zero violation count cannot be read as coverage of the corpus

#### Scenario: the check's publication mode and its corpus reliability are disclosed
- **WHEN** the check runs
- **THEN** its summary MUST state the mode it runs in, so that a zero exit code is never read as "no drift exists" rather than "this mode does not block"
- **AND** the mode MUST be recorded together with the measurement it was decided from, because the mode turns on the true-drift share of the measured candidates and that share is a property of the corpus at one measurement point
- **AND** when the measured candidates are predominantly not drifts, the Requirement's known limitations MUST record that the value comparison is not reliable on that corpus, and the check MUST NOT then be published in blocking mode

**Source:** `CLAUDE.md` §8 (2026-08-21 裁决 — ticket advisory boundary), `CLAUDE.md` §3 (source reverse-link rules), change `2026-10-25-add-ticket-drift-guard` design.md (Decisions D1–D9)
