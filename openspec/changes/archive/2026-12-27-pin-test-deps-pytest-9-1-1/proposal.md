# Proposal

## Why

`pyproject.toml` declares only runtime dependencies (`torch`, `torchvision`); `pytest` is absent from the locked environment, so a clean `uv run python scripts/run_gates.py` fails at the pytest gate with `No module named pytest`. Resolving `pytest` ad hoc pulls `9.2.0`, which rejects the spec-mandated `pytest.approx(..., abs=mpmath.mpf("1e-30"))` in `tests/test_beta.py:84` (`TypeError: absolute tolerance for a scalar value must be an int, float or Decimal, got mpf`) and fails `tests/test_router_block_and_grad_accum_contract.py:311` (`TypeError: iteration over a 0-d tensor`), while `pytest 9.1.1` passes the full suite. The `governance` req-gov-1 environment notes also state that `pyproject.toml` does not pin pytest, which becomes false once the dependency is pinned.

A5-02 was verified against HEAD and the audit baseline: `wayfinder` req-19 already states that the 1:1 contract covers only the parity-representable subset and that deferred external QLoRA/GMoE checkpoints `MUST NOT be claimed at parity` (`openspec/specs/wayfinder/spec.md` req-19). The audit premise `0.8B active` repeats a stale advisory ticket value (official Qwen card: 14.3B total / 2.7B activated), and ticket edits are not used to reconcile spec; A5-02 is closed in the audit ledger as `NEVER_EXISTED` / `NO_ACTION` with no change.

## What Changes

- Pin the test environment in `pyproject.toml` `[dependency-groups].dev` to `pytest==9.1.1` and `mpmath==1.3.0`, and regenerate `uv.lock` so `uv run python scripts/run_gates.py` runs with the measured pytest/mpmath frame.
- Update `governance` req-gov-1's two environment-scoped bracketed notes so they name the pin instead of saying pytest is unpinned, and add obligation 8 + a Scenario making the pin a normative test-environment contract.
- Add a small contract test asserting the `pyproject.toml` pins and record the pytest version frame; update the stale docstring note in `tests/test_a3_contract_alignment.py` that says pyproject pins no pytest version.

## Capabilities

### New Capabilities
- none

### Modified Capabilities
- `governance`: req-gov-1 ("Test Guard Precision for Closed-Form Numerical Claims") — replace the unpinned-pytest environment note with the pinned test environment contract and add obligation 8.

## Impact

- `pyproject.toml`, `uv.lock` (test-only dev dependency group; runtime deps unchanged).
- `openspec/specs/governance/spec.md` (req-gov-1 wording + obligation 8 + Scenario).
- `tests/` (new pin guard; docstring-only update in `tests/test_a3_contract_alignment.py`).
- No `src/` behavior change, no public API change, no wayfinder/skeleton spec change.
