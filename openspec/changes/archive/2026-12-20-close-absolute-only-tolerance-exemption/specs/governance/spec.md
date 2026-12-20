# Spec Delta

## MODIFIED Requirements

### Requirement: Default Relative Term In A Numerical Comparison Must Be Declared And Derived

A numerical comparison performed by a comparator whose relative-tolerance parameter defaults to a nonzero value MUST supply that parameter explicitly, and the supplied value MUST be derivable from the magnitude of the protected quantity and the precision the spec declares for it. A comparison MUST NOT rely on an unstated default relative term. A comparator whose relative term defaults to absent (an absolute-only form) is not constrained by this Requirement; it is constrained by req-gov-18 (absolute-tolerance derivation) instead, so an absent relative term is not an exemption from declaring a derived absolute bound.

#### Scenario: Relative term left at an unstated default
- **WHEN** a test compares two values with a comparator whose relative-tolerance parameter defaults to a nonzero value (e.g. `torch.allclose` with `rtol` defaulting to `1e-5`) and does not supply `rtol` explicitly
- **THEN** the relative term MUST be treated as undeclared, and the assertion MUST NOT be counted as satisfying a derived-tolerance obligation

#### Scenario: Absolute-only comparator is judged under req-gov-18, not here
- **WHEN** a comparator omits the relative term because its form is absolute-only (the relative term defaults to absent)
- **THEN** the assertion MUST NOT be counted as satisfying this Requirement; its absolute tolerance is judged under req-gov-18 instead

**Source:** `CLAUDE.md` §6 (Hard Constraints — 数值直接对账 / 阈值须可导出), §6 第 8 条 (对账方式依数值类型二分), change `generalize-numeric-comparison-tolerance-obligation` design.md (Decision D2 — originating audit findings FIX-001, 隐式 `rtol` 默认参与判定; FIX-020, req-gov-1 枚举代替一般义务)

<a id="req-gov-14"></a>

## ADDED Requirements

### Requirement: Absolute Tolerance In A Numerical Comparison Must Be Derived And Declared

A numerical comparison supplying an absolute tolerance MUST declare it as a derived bound: derivable from the protected quantity's magnitude with (a) the dtype's machine epsilon, `k·eps·|x|` for an integer `k ≥ 1`; (b) the half-unit of a spec-declared display precision, `½·10^{-m}`; or (c) a derived statistical bound (`5σ`, req-gov-1 obligation 7). An absolute-only comparator is not exempt via req-gov-13, and a tolerance below the dtype's resolution MUST NOT stand as a precision claim.

#### Scenario: Absolute-only comparator with a bound below the dtype resolution
- **WHEN** a test compares a float32 quantity of magnitude 1 against `0` with `pytest.approx(0.0, abs=1e-10)`, a comparator whose relative term defaults to absent and is therefore judged by this Requirement rather than by req-gov-13
- **THEN** the assertion violates this Requirement: `1e-10` is neither a dtype-derived bound (`eps·|x| = 1.1920928955078125e-7`), a display half-unit, nor a derived statistical bound, and it sits `1192.09×` below the float32 resolution at that magnitude (`1.1920928955078125e-7 / 1e-10 = 1192.0928955078125`), so the outcome would be decided by float32 rounding rather than by the claim it guards; the bound MUST be restated as a `k·eps·|x|`-derived bound (integer `k ≥ 1`) in a dtype whose resolution supports it — float64 at `|x| = 1` has `eps = 2.220446049250313e-16` — or as an exact-equality assertion

#### Scenario: Absolute tolerance derived from the dtype's resolution or the display half-unit
- **WHEN** a test supplies an absolute tolerance derived at the dtype's resolution (`k·eps·|x|` for an integer `k ≥ 1`; float64 at `|x| = 1` gives `eps = 2.220446049250313e-16`, so `k = 1` yields that bound) or the half-unit of a declared display precision (`5e-5` at 4 decimals, the half-unit of `round(x, 4) == literal`)
- **THEN** the assertion satisfies this Requirement, and its `f"actual={...}"` failure message is required per obligation 5 of `governance` req-gov-1

**Source:** `CLAUDE.md` §6 (Hard Constraints — 测试须测原理, 阈值须可导出), `CLAUDE.md` §6 第 8 条 (对账方式依数值类型二分), change `2026-12-20-close-absolute-only-tolerance-exemption` design.md (Decision D1 — 关闭 req-gov-13 的 absolute-only 豁免; originating audit finding FIX-020, req-gov-1 枚举代替一般义务的残项)
