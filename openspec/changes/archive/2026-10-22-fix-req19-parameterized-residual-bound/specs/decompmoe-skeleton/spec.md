# Spec Delta

## MODIFIED Requirements

### Requirement: Spherical L2 Normalization — max(…z…, ε) Formula

The package SHALL provide `spherical_l2_normalize(z, eps=1e-6) -> Tensor` returning `z / max(‖z‖₂, eps)` along the last dimension. The default `eps` SHALL equal `1e-6`. The function SHALL be safe at `z = 0` (no NaN / Inf in output; returns the zero vector).

#### Scenario: Output norm equals 1.0 for `‖z‖₂ ≥ ε` (and 0 for `z = 0`)

- **WHEN** `spherical_l2_normalize(z)` is called for any `z` with `ε ≤ ‖z‖₂ < ∞` — a FINITE norm: an input whose computed `‖z‖₂` overflows to `inf` is OUTSIDE this Scenario's domain (the division `z / inf` then yields the zero vector, whose squared sum is `0`, not `1`) — and which subsumes the prior `‖z‖₂ ≥ 1 − ε` regime (the formula's relevant threshold is `ε`, not `1 − ε`)
- **THEN** **the Scenario heading's "equals 1.0" is a DISPLAY FORM, not a normative equality** — the normative claim is the bound below, not an `==`: `|pow(2).sum(-1) − 1.0| ≤ d_c·eps` where `eps = 2.220446049250313e-16` is the float64 machine epsilon (`2^-52`, the spacing of floats at `1.0`), `u = 1.1102230246251565e-16` is the float64 unit roundoff (`2^-53`), and `d_c` is the last-dimension width — **the bound is DIMENSION-DEPENDENT and this Requirement claims NO fixed multiplier**: the relative-error term that governs a `d_c`-term accumulation is `γ_{d_c−1} := (d_c − 1)·u / (1 − (d_c − 1)·u)`, and that term is strictly increasing in `d_c`, so a guarantee accounting for it is a per-width guarantee. `d_c·eps` is a guarantee ON THE MEASURED RESIDUAL; it is **not** a restatement of `γ_{d_c−1}`, which bounds the accumulation term alone and not the normalisation pipeline as a whole — the pipeline accumulates rounding error at the norm's own summation, the square root, the division, the squaring and the final summation, so no single one of those terms bounds the residual. (The `max(‖z‖₂, ε)` denominator equals `‖z‖₂` for `‖z‖₂ ≥ ε`, so `‖out‖₂ = ‖z‖₂ / ‖z‖₂ = 1` **in exact real arithmetic**; **the exact `== 1.0` equality holds only in exact real arithmetic**.) At the frozen MVP width `d_c = 16` the bound reads `|pow(2).sum(-1) − 1.0| ≤ 16·eps`. The bound above is per-dtype, with `eps` that dtype's machine epsilon (float32: `d_c·eps32`, `eps32 = 1.1920928955078125e-07`). Not every row compares bit-equal to `1.0`, so this Scenario MUST NOT be restated as a bare `==`. `tests/test_sphere.py::test_spherical_l2_normalize_residual_dimension_dependent_bound` guards the dimension-dependent bound across `dim ∈ {8, 16, 32, 128, 512, 1024, 4096, 16384}` in both float64 and float32, and `tests/test_sphere_residual_ratio_protocol.py` checks this Requirement's text against a fresh measurement. The prior `[1 − 2ε, 1]` interval bound from the OLD `+ ε` formula is obsolete)

#### Scenario: Idempotence

- **WHEN** the function is applied twice in succession with input satisfying either `z = 0` (output is `0`) or `‖z‖₂ ≥ ε` (output norm is `1`)
- **THEN** the second application leaves the output unchanged (since for `z = 0` the output is `0` and the second `0 / max(0, ε) = 0` is the identity; for `‖z‖₂ ≥ ε` the first output has norm `1`, so the second `max(1, ε) = 1` denominator gives the identity map)
- **AND WHEN** the input is in the degenerate regime `0 < ‖z‖₂ < ε`
- **THEN** the first application yields `‖out‖₂ = ‖z‖₂ / ε < 1` (sub-unit norm), and the second application normalizes to norm `1` (NOT idempotent in this regime)

#### Scenario: A quoted residual ratio is reconstructible from this Scenario alone

- **WHEN** this Requirement quotes a measured value (a multiplier of `4·eps`, or of `d_c·eps`, or an absolute residual, at a named width and dtype) as evidence for a bound
- **THEN** the Scenario that quotes it MUST state, inline: the sampling distribution, the width, the number of rows per draw, the number of draws, the RNG seed and where it is applied, the width ordering, the aggregation statistic, and **every machine-dependent parameter the measurement's arithmetic depends on** — in particular the dtype and, where the summation order depends on it, the CPU numeric capability. A protocol that omits a parameter the measurement depends on is not a protocol, and the figure it governs is not reconstructible off that machine
- **AND** the aggregation MUST be an **extreme-value** statistic whose expectation is monotone non-decreasing in the number of sampled rows. A ratio quoted without its row count is therefore not portable: a smaller sample yields a systematically smaller worst case, and comparing two such ratios across different protocols is a category error rather than a disagreement
- **AND** every width this Requirement quotes MUST appear in the scanned width set of the guarding test, so no quoted width is asserted without a machine check behind it. A width quoted in prose but absent from the guard is an **unverified claim** and MUST be either added to the guard or explicitly labelled as not reproduced
- **AND** the quoted **value** MUST be compared, by a machine check, against a fresh re-measurement under that protocol; a guard that only establishes that the width appears in a scan set does **NOT** discharge this clause, because a width can be scanned while the figure quoted for it is wrong
- **AND** the guard test MUST NOT be the sole carrier of the protocol; the Scenario quoting the figure MUST carry it, so a reader can reconstruct the ratio without reading test source
