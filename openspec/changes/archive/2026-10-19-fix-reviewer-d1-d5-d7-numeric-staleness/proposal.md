# Fix review findings D1–D5 and D7 in the governance/skeleton numeric claims

## Why

Independent subagent review of change `2026-10-19-repair-voronoi-frame-attribution-and-mc-seed-provenance`
(committed `90bd213`, archived `01f7db8`) returned seven findings, **D1–D7**. Six of them
(`D1`, `D2`, `D3`, `D4`, `D5`, `D7`) land inside the write set of that change and are
in scope here. `D6` (`wayfinder/spec.md:255`/`:299`, a forbidden mpmath citation) is
**out of scope** — `wayfinder` was never touched by that change and no session in this
repository currently owns it.

Every finding below was **independently re-verified before being accepted**. Two of the
reviewer's seven claims did not survive that re-verification (D3's counterexample, D5's
"over-inclusive" rationale); in both cases the *concern* is real but the *evidence* was
wrong, and the fix below rejects the evidence while addressing the concern. The reviewer's
overall verdict on the change is retained and is the reason this change exists at all:
*"All four claimed fixes verified sound"* and *"No number newly introduced by the diff is
wrong"* — the defects are all pre-existing numbers in paragraphs that change touched.

The most consequential item is **D7c**, which is a drift this change itself introduced:
the change moved the real witness tolerance to `13.7 × 7.31e-5° = 1.00147e-3°` in
`tests/test_sphere.py` but left both peer specs asserting a flat `abs=1e-3`.

## What Changes

Six findings, all numeric-claim staleness or over-generalization, in two peer capabilities.

### `openspec/specs/governance/spec.md`

- **D1** (req-gov-1 obligation 7, L28) — `g'' = −24.6207` and `G'(θ₀) = 0.488436` are
  evaluated at the **stale pre-fix bisection output** `1.1735482746999482`, where
  `G' = 0.4884356933202041` and `g'' = −24.62068855018792`. At the canonical root
  `1.1735474259197175` the values are `G' = 0.488433258218728` and `g'' = −24.62099262276321`.
  This change itself inserted the contradicting 16-digit `G'(θ₀) = 0.4884332582187279` at
  L17, two lines above the stale 6-digit value at L28. → **`0.4884333` / `−24.6210`**,
  with the evaluation point named (obligations 4 requires this of every such claim).

- **D2** (req-gov-1 Scenario, L64) — the one-sidedness gaps `26.8525°` / `11.3372°` /
  `2.4734°` are stale. Re-measured on `VORONOI_AREA_SEED = 20260929`,
  `VORONOI_AREA_SAMPLES = 1_000_000`, `torch.manual_seed(0)`: **`26.8528°` / `11.3373°` /
  `2.5047°`**, matching `decompmoe-skeleton` L149. The third value was off by `0.0313°`.
  Ratios → `3.67e5` / `1.55e5` / `3.43e4`.

- **D3** (req-gov-1 obligation 3 provenance note, L17) — the claim *"exact coincidence is
  unreachable for **any** 16-significant-digit decimal θ"* is an unproven universal. It is
  refuted in general by trivially representable 16-significant-digit decimals such as
  `1.500000000000000`. → narrowed to the two evaluation points actually measured.

  **The reviewer's stated counterexample is rejected.** It claimed `float64('1.0205068247837132')`
  *is* exactly that literal, making the argument false at `N_e = 64`. Checked properly
  (`Decimal(float(lit)) == Decimal(lit_text)`): that float64's exact value is
  `1.0205068247837132400235…`, differing from the literal by `+4.00e-17`, and
  `float64('1.1735474259197175')` differs by `−1.09e-16`. The reviewer was misled by
  Python's shortest-round-trip `repr`, which *displays* equality that does not exist. The
  mechanism therefore holds at both measured points; only the universality is wrong.

- **D4** (req-gov-1 Scenario, L63) — the clause *"a site quoting a different figure for the
  same named seed set is a defect"* condemns the repository's own
  `src/decompmoe/sphere.py`, which quotes `3.68e-5°` / `1.53e-5°` at `:270-271` and
  `3.6779e-05°` / `1.5331e-05°` at `:513-514` for exactly that seed set. Both are correct
  roundings of the same measurement. → add a display-precision qualifier.

  **Resolved without touching `src/decompmoe/sphere.py`.** The clause's intent is "two sites
  must not disagree about a measurement", not "two sites must print identical digits"; a
  rounding difference at different display precision is not a disagreement. Qualifying the
  clause keeps this change's write set clear of `sphere.py`, which a concurrent session is
  waiting to modify — see design.md Decision D4.

- **D5** (req-gov-1 Source field registry, L32) — the retained-occurrence registry does not state
  its own matching semantic, so it can be audited against the wrong criterion. Re-verified:
  the registry is **complete** for "files carrying the withdrawn clause"
  (`This quantity is set by the bisection stopping criterion`) except for **one** omission —
  the archived `2026-10-19-repair-voronoi-frame-attribution-and-mc-seed-provenance/proposal.md`,
  i.e. the change that withdrew the clause quotes it in its own Why section. Separately, **four**
  registered files carry the clause *phrase* but not the exact withdrawn *sentence*.
  → state the semantic explicitly and register the missing file.

  **The reviewer's rationale is rejected on both counts.** It claimed 3 registered files
  contain neither `coincide` nor the shared literal `1.4635872379108090131680874e-17`; all
  nine do contain the clause phrase, and the literal appears in 20 archive files of which
  14 are unregistered — but 13 of those 14 merely *mention* the literal as the pre-fix value
  and are outside the registry's semantics.

- **D7** — three defects, of which two are cosmetic and one is a live drift:
  - **D7a** (L17) — duplicated word: *"(measured **the measured** residual …"*.
  - **D7b** (obligation 3, L17) — obligation 3 names the evaluation point but not the
    reference regularized-incomplete-beta implementation, which obligation 4 (L19) requires
    of every such claim.
  - **D7c** (Scenario L62, and `decompmoe-skeleton` L142) — both specs state the witnesses
    *use* `abs=1e-3` degrees, but `tests/test_sphere.py:374` binds
    `_VORONOI_MC_WITNESS_TOL_DEG = 13.7 * _VORONOI_MC_5SIGMA_DEG = 1.00147e-3`,
    a `0.15%` drift on the exact value this change was policing.

### `openspec/specs/decompmoe-skeleton/spec.md`

- **D7c** only (L142) — same `abs=1e-3` → `1.00147e-3` correction as above.

### `tests/test_sphere.py`

- **D2** — the `test_voronoi_angle_one_sided_gap` docstring carries the same stale
  `26.8525°, 11.3372°, 2.4734°` triple as `governance` L64. Docstring only; no assertion
  changes.

### `scripts/lint_no_frame_value_collision.py`

- **D3** — the module docstring repeats the same false universal (*"`float64(θ)` is never
  `θ`"*). Narrowed to the two measured evaluation points.

## Impact

- Affected specs: `governance` (req-gov-1 — obligations 3/4/7, the Monte-Carlo Scenario, and
  the Source-field registry), `decompmoe-skeleton` (req-6 Scenario). Both are MODIFIED
  deltas; no ADDED/REMOVED.
- Affected code: `tests/test_sphere.py` (docstring prose only — the assertions and the
  `_VORONOI_MC_*` constants are untouched) and `scripts/lint_no_frame_value_collision.py`
  (docstring prose only — the detector logic is untouched).
- `src/decompmoe/sphere.py` is **not** modified. `src/decompmoe/metrics.py` is **not**
  modified. `wayfinder` is **not** modified.
- No tolerance, threshold, constant or assertion value changes: every fix is either a
  measured literal being corrected to its re-measured value, or a prose claim being
  narrowed to what was actually established.
