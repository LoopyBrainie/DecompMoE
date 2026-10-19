# Tasks

Scope: review findings **D1–D5 and D7** of change
`2026-10-19-repair-voronoi-frame-attribution-and-mc-seed-provenance`.
**D6 is out of scope** (see task 9.1).

Every task below is a prose/literal correction. No tolerance, threshold, constant or
assertion value changes; the `_VORONOI_MC_*` constants and every assertion are untouched.

## 1. D1 — obligation 7 evaluates `G'` and `g''` at the stale pre-fix point

- [x] 1.1 In `openspec/specs/governance/spec.md` req-gov-1 obligation 7, replace
      `−G''/G'³ = −24.6207` and `G'(θ₀) = 0.488436` with `−24.6210` and `0.4884333`
- [x] 1.2 Append the evaluation point (`θ₀ = 1.1735474259197175`) plus the superseded
      pre-fix values, per the text in `specs/governance/spec.md`
- [x] 1.3 Verify: `grep -n '24\.6207\|0\.488436' openspec/specs/governance/spec.md` returns
      **only** the explicitly-labelled superseded values, no bare normative occurrence
- [x] 1.4 Verify: `grep -n '24\.6210\|0\.4884333' openspec/specs/governance/spec.md` — the
      new values are present; the `tests/test_sphere.py` module docstring's `σ` derivation
      block (the `G'(θ₀)` / `g''` lines) already carries `0.4884333` / `−24.6210` and MUST
      continue to agree

## 2. D2 — one-sidedness gaps re-measured; governance was stale

- [x] 2.1 `governance` req-gov-1 Scenario: `26.8525° / 11.3372° / 2.4734°` →
      `26.8528° / 11.3373° / 2.5047°`, ratios → `3.67e5× / 1.55e5× / 3.43e4×`
- [x] 2.2 `tests/test_sphere.py::test_voronoi_angle_one_sided_gap` docstring: same triple
      (docstring only; no assertion change)
- [x] 2.3 Verify the three specs now agree: `grep -n '26\.85\|11\.337\|2\.5047\|2\.4734'`
      across `openspec/specs/*/spec.md` and `tests/test_sphere.py` shows no `2.4734`
- [x] 2.4 Re-run the fixture measurement (`_dup_centroids(d_c, 8)`, `_dup_centroids(d_c, 4)`,
      `_antipodal_cluster_centroids(d_c, 0.02)`, `VORONOI_AREA_SEED = 20260929`,
      `torch.manual_seed(0)`) and confirm `26.8528 / 11.3373 / 2.5047`

## 3. D3 — narrow the unproven universal; reject the reviewer's counterexample

- [x] 3.1 `governance` req-gov-1 obligation 4: replace "unreachable for **any**
      16-significant-digit decimal θ**" with the two measured per-point differences and an
      explicit statement that no universal is asserted
- [x] 3.2 `scripts/lint_no_frame_value_collision.py` module docstring: same narrowing
      ("`float64(θ)` is never `θ`" → measured at the two named points)
- [x] 3.3 Verify: `grep -n 'never .θ\|any 16-significant' scripts/lint_no_frame_value_collision.py`
      `openspec/specs/governance/spec.md` → no bare universal remains
- [x] 3.4 Verify the narrowing's premise independently:
      `Decimal(float('1.1735474259197175')) != Decimal('1.1735474259197175')` and
      `Decimal(float('1.0205068247837132')) != Decimal('1.0205068247837132')` (differences
      `−1.09259e-16`, `+4.00235e-17`). **Do not use `repr` as the equality test** — shortest
      round-trip display equality is not exact equality; this is the error the review made.

## 4. D4 — the cross-seed clause condemns the repository's own source

- [x] 4.1 `governance` req-gov-1 Scenario: add the "differ beyond their stated display
      precision" qualifier, illustrated by the module docstring vs the `voronoi_angle`
      docstring (cite by symbol, per task 4.3)
- [x] 4.2 Verify the clause is now satisfiable by the repo:
      `grep -n '3\.68e-5\|1\.53e-5\|3\.6779e-05\|1\.5331e-05' src/decompmoe/sphere.py`
      — both remain, and the clause no longer condemns them
- [x] 4.3 Cite `sphere.py` sites by **symbol, not line number**: the module docstring holds
      `3.68e-5°` / `1.53e-5°`, the `voronoi_angle` docstring holds `3.6779e-05°` /
      `1.5331e-05°`. Line numbers already drifted once (`513-514` → `539-540`) on an
      unrelated commit, which is why the delta pins symbols
- [x] 4.4 **Do not modify `src/decompmoe/sphere.py`** — see design.md Decision D4; a
      concurrent session owns it

## 5. D5 — retained-occurrence registry: state its matching rule, register the omission

- [x] 5.1 Insert the matching rule into the `governance` req-gov-1 Source field: registered
      ⇔ text contains `This quantity is set by the bisection stopping criterion`; merely
      citing the residual literal does not qualify
- [x] 5.2 Note the four registered files that carry the phrase but not the exact sentence
- [x] 5.3 Register the missing holder
      `openspec/changes/archive/2026-10-19-repair-voronoi-frame-attribution-and-mc-seed-provenance/proposal.md`
- [x] 5.4 Verify: enumerate archive files containing the withdrawn sentence; the registered
      set must **contain** every one of them (superset is correct, equality is not — see 5.2).
      Measured after this change: 6 holders, all 6 registered, 0 unregistered holders; the
      4 registered-but-not-holding paths are exactly the 4 named in 5.2

## 6. D7 — two cosmetic defects and one live drift

- [x] 6.1 **D7a** remove the duplicated "the measured" in obligation 3
- [x] 6.2 **D7a** fix the mis-nested parenthesis: `…e-18 at N_e=64.` → `…e-18 at N_e=64).`
- [x] 6.3 **D7b** name the **4-argument regularized form** in obligation 3's provenance note
      (`betainc(a, b, 0, x, regularized=True)`; the 3-argument form returns the complement),
      satisfying obligation 4's "reference implementation AND evaluation point"
- [x] 6.4 **D7c** `governance` req-gov-1 Scenario: `abs=1e-3` → `abs=1.00147e-3` degrees,
      keeping the `13.7 × 5σ` derivation visible
- [x] 6.5 **D7c** `decompmoe-skeleton` req-6 Scenario: same correction
- [x] 6.6 Verify the **normative** form is gone:
      `grep -on 'use `abs=1e-3` degrees\|within the statistical tolerance `abs=1e-3`' openspec/specs/*/spec.md`
      → 0 hits. A bare `grep -c 'abs=1e-3'` is **not** the criterion — three occurrences
      survive and all three are correct to keep: the corrective prose added by this change
      (`governance:62` and `skeleton:142`, "the flat `abs=1e-3` would misstate the bound")
      and an unrelated `beta_initial` claim in req-gov-4 at `governance:180`. The test
      still binds `_VORONOI_MC_WITNESS_TOL_DEG = 13.7 * _VORONOI_MC_5SIGMA_DEG`
- [x] 6.7 Verify the specs and the test now state the same number:
      `13.7 * 7.31e-5 == 1.00147e-3` (to the stated precision)

## 7. Gate and commit

- [x] 7.1 `uv run python scripts/run_gates.py --change 2026-10-19-fix-reviewer-d1-d5-d7-numeric-staleness`
      → `GATE OK`, exit 0. **exit 2 means UNKNOWN, not pass** (`req-gov-8`)
- [x] 7.2 `uv run pytest tests/test_sphere.py -q` — unchanged pass count; no assertion moved
- [x] 7.3 Confirm `src/decompmoe/sphere.py` and `src/decompmoe/metrics.py` are **not** in this
      change's diff (`git diff --cached --name-only`)
- [x] 7.4 Commit by **explicit paths only** — no `git add -A`, no `git add .`, no `git stash`;
      verify the concurrent session's three paths stay unstaged
- [ ] 7.5 Archive per `openspec-archive-change`: anchor ledger pre-write → archive → compare
      → surgical restore → re-gate. Anchor counts to preserve: decompmoe-skeleton 23,
      governance 15, wayfinder 38
- [ ] 7.6 Commit the archive move by explicit paths

## 8. Deferred, recorded not forgotten

- [x] 8.1 The `src/decompmoe/sphere.py` module docstring still prints `3.68e-5°` / `1.53e-5°`
      against the `voronoi_angle` docstring's `3.6779e-05°` / `1.5331e-05°`. Now *permitted*
      by the D4 qualifier, so it is cosmetic rather than a defect. Raising it to 5 sf is
      deferred so it does not contend for the file with the concurrent session. Owner:
      whoever next edits `sphere.py`.

## 9. Out of scope

- [x] 9.1 **D6 — `wayfinder/spec.md:255` and `:299`, forbidden mpmath citation.** Not
      verified and not fixed here: `wayfinder` was never in this change's write set and no
      active change owns it. Needs its own change with a `wayfinder` delta. Recorded here so
      it is not lost.
- [x] 9.2 `src/decompmoe/metrics.py`, `scripts/recompute_docstring_numbers.py`,
      `tests/test_metrics_docstring_union_count.py` — a concurrent session's write set;
      untouched and unstaged throughout.
