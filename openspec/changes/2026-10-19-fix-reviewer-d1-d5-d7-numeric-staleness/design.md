# Design — fix review findings D1–D5 and D7

## Context

Change `2026-10-19-repair-voronoi-frame-attribution-and-mc-seed-provenance` corrected four
Voronoi numeric defects in `governance`/`decompmoe-skeleton` and added lint C6. Independent
review returned D1–D7. Six are in this repository's active write set; `D6` (a forbidden mpmath
citation in `wayfinder/spec.md:255`/`:299`) is not, and is deferred to whichever change owns
`wayfinder`.

Two constraints shaped every decision below:

1. **A concurrent session is waiting to modify `src/decompmoe/sphere.py`** (5 pending fixes
   of its own). This change is a direct successor to the change that just unblocked it.
   Re-dirtying `sphere.py` would re-close that gate.
2. **Every reviewer finding was re-verified before acceptance.** Two were wrong in their
   evidence. Accepting a reviewer's conclusion without recomputation has already produced
   three wrong claims in this repository's recent history (see Decision D3).

## Decisions

### D1 — Correct the evaluation point, and name it

`G'(θ₀) = 0.488436` and `g'' = −24.6207` evaluate at `θ₀ = 1.1735482746999482`, the
**pre-fix** integrator output. The canonical root is `1.1735474259197175`, where the same
formulas give `G' = 0.488433258218728` and `g'' = −24.62099262276321`.

The two points differ by `8.5e-7` rad but the derivative values differ in the 5th
significant digit — enough to be visible at the 6-digit display the spec used, and not
enough to be visible in `SE = 1.461e-5°` or `5σ = 7.31e-5°` (relative change `2.6e-6`).
That is precisely why the drift survived: it is invisible in every downstream number the
change was policing.

**Decision:** write `G'(θ₀) = 0.4884333` and `g'' = −24.6210`, and append the evaluation
point to obligation 7. Obligation 7 previously stated a derivative without saying where it
was evaluated, which is what allowed the two values to coexist unremarked.

*Rejected:* changing the canonical root's tolerance or `5σ`. Re-measurement shows the
seed-set values are unaffected at `2.6e-6` relative; touching them would be a
correction with no defect behind it.

### D2 — Re-measure rather than copy from the peer spec

The reviewer identified `decompmoe-skeleton` L149 as correct and `governance` L64 as stale.
Taking that on faith would have been the second unverified acceptance in this change, so
the three configurations were re-measured from the fixtures themselves
(`_dup_centroids(d_c, 8)`, `_dup_centroids(d_c, 4)`,
`_antipodal_cluster_centroids(d_c, 0.02)`) at `VORONOI_AREA_SEED = 20260929`,
`VORONOI_AREA_SAMPLES = 1_000_000`, `torch.manual_seed(0)`.

Measured: `26.8528°` / `11.3373°` / `2.5047°`. The peer spec is right; `governance` L64 is
stale on all three, the third by `0.0313°`.

The *ratios* round identically either way (`3.7e5`/`1.6e5`/`3.4e4` vs
`3.67e5`/`1.55e5`/`3.43e4`), which is why the drift survived review — the derived
quantities agreed while the gap literals did not.

**Decision:** correct `governance` L64 to the measured triple and its ratios; correct the
same triple in the `test_voronoi_angle_one_sided_gap` docstring. Assertions untouched.

### D3 — Narrow the claim; reject the counterexample

The reviewer's counterexample was that `float64('1.0205068247837132')` is exactly that
decimal literal, which would make the frame argument fail at `N_e = 64`.

It is false. `repr()` round-trips to the shortest string that recovers the same float64,
which *displays* equality without any exact equality existing. Measured against the decimal
text:

| literal | float64 exact value | equal? | difference |
|---|---|---|---|
| `1.1735474259197175` | `1.17354742591971739074…` | no | `−1.0926e-16` |
| `1.0205068247837132` | `1.02050682478371324002…` | no | `+4.0024e-17` |

Both float64s differ from their decimal literals, so the frame de-coincidence mechanism
holds at *both* evaluation points, and D1's `N_e = 64` attribution (decimal-literal offset,
not quadrature error) stands.

The reviewer's *criticism* survives on different grounds: **"any 16-significant-digit
decimal θ" is an unproven universal**, trivially refuted by `1.500000000000000`, which is
16 significant digits and exactly representable.

**Decision:** narrow both the spec claim (obligation 3 provenance note) and the lint
docstring to what was established — de-coincidence at the two measured evaluation points,
with the measured float64/decimal differences stated. The conclusion (residual is
attributable to the decimal literal, not to coincidence) is unchanged.

*Rejected:* deleting the mechanism claim. It is measured and correct at both points.

### D4 — Qualify the clause, not the source file

`governance` L63 reads: *"the cross-seed spread and SD quoted for that named seed set MUST
be the re-runnable values `3.6779e-05°` and `1.5331e-05°` respectively; a site quoting a
different figure for the same named seed set is a defect, decidable by re-running that set
rather than a tolerance question."*

`src/decompmoe/sphere.py` violates this within itself: `:270-271` quotes `3.68e-5°` /
`1.53e-5°`, `:513-514` quotes `3.6779e-05°` / `1.5331e-05°`, for the same eight seeds at the
same sample count. Both are correct roundings.

Two repairs were available: sync `sphere.py:270-271` to 5 significant figures, or
qualify the clause. The clause is the defect: it was written to catch a *disagreement about
a measurement*, but as drafted it condemns a *difference in display precision*. A clause
that the repository's own source violates is not a discipline, it is a trap — and it had
been violated within the same change that introduced it, undetected.

**Decision:** add a display-precision qualifier ("differ beyond the stated display
precision"). This also keeps `src/decompmoe/sphere.py` out of this change's write set,
which matters because a concurrent session is queued to modify that file. Syncing the
docstring instead would have re-dirtied the file and re-closed that session's gate for a
cosmetic 1 significant-figure difference.

*Rejected (deferred, recorded in tasks):* raising `sphere.py:270-271` to 5 sf as a
follow-up, so the two sites eventually read alike. Deferred so it does not contend for the
file.

### D5 — State the registry's matching semantic

The registry (the req-gov-1 **Source field**, L32) lists 9 archived files "left byte-identical per
req-gov-5's archive rule". It does not say what it matches on, so the reviewer audited it
against "contains `coincide` or the literal `1.4635872379108090131680874e-17`" and reported
3 spurious entries and 5 omissions.

Measured against the semantic the registry actually serves — *files carrying the withdrawn
clause sentence* `This quantity is set by the bisection stopping criterion`:

- 6 archive files carry that sentence; 5 are registered; **1 omission**: this repository's
  own `2026-10-19-repair-voronoi-frame-attribution-and-mc-seed-provenance/proposal.md`,
  which quotes the clause in its Why section. The change that withdrew the clause was
  itself an unregistered holder.
- 4 registered files carry the clause *phrase* but not the exact *sentence*.

The literal appears in 20 archive files, 14 unregistered — but 13 of those merely cite it
as the pre-fix value being corrected, which is outside the registry's purpose.

**Decision:** write the matching rule into the spec next to the list, register
`2026-10-19-…/proposal.md`, and note the phrase-vs-sentence distinction so the next auditor
does not have to re-derive it.

*Rejected:* expanding the registry to all 20 literal-bearing files. That would encode a
different and much weaker criterion, and would make the list unreadable without making it
more correct.

### D7 — Two cosmetic defects and one live drift

- **D7a**: remove the duplicated "the measured" at L17.
- **D7b**: obligation 3 must name the reference regularized incomplete beta implementation,
  because obligation 4 (L19) requires *every* residual-frame claim to name both the
  implementation and the evaluation point. Obligation 3 named only the latter, violating the
  requirement one obligation below it.
- **D7c**: both specs say the witnesses use `abs=1e-3` degrees; the test binds
  `13.7 × 7.31e-5° = 1.00147e-3`. This is the one D7 item with teeth — it is drift this
  change's predecessor introduced while policing exactly this class of drift, and it is the
  reason the change is worth opening for D7 at all.

**Decision:** correct both specs to `1.00147e-3` and keep the derivation (`13.7×` the
`5σ = 7.31e-5°`) visible so the value stays traceable to its estimator rather than reading
as a bare literal.

## Risks

- **Re-measurement is stochastic.** D2's triple depends on `VORONOI_AREA_SEED` and
  `VORONOI_AREA_SAMPLES`; both are named in the spec text, so the figures are re-runnable,
  not free-floating. The test's own assertions are tolerance-based and unaffected.
- **D4's clause becomes weaker.** "Differ beyond the stated display precision" no longer
  condemns a 3-sf vs 5-sf difference. That is intended: those are the same number. The
  clause still catches a genuine disagreement, which is what it was written for.
- **D6 remains open** in `wayfinder`, deliberately. It is recorded in tasks.md so it is not
  lost, but this change does not claim to fix it.
