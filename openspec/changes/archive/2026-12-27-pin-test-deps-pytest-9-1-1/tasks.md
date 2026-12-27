# Tasks

## 1. Pin the test environment

- [x] 1.1 Add `pytest==9.1.1` and `mpmath==1.3.0` to `pyproject.toml` `[dependency-groups].dev`, regenerate `uv.lock`, and verify `uv run python -c "import pytest, mpmath; print(pytest.__version__, mpmath.__version__)"` prints `9.1.1 1.3.0`.
- [x] 1.2 Add `tests/test_test_dependency_pins.py` asserting the two exact pins in `[dependency-groups].dev` and the runtime versions; verify with `uv run pytest tests/test_test_dependency_pins.py -q`.
- [x] 1.3 Update `tests/test_a3_contract_alignment.py` docstring that still says pyproject pins no pytest version; verify with `uv run pytest tests/test_a3_contract_alignment.py -q`.
- [x] 1.4 Add the `governance` req-gov-1 delta (resolve the two environment-scoped notes, add obligation 8 + Scenario) and verify `openspec validate pin-test-deps-pytest-9-1-1 --strict`.

## 2. Verification and closure

- [x] 2.1 Run `uv run python scripts/run_gates.py --change pin-test-deps-pytest-9-1-1` and require exit 0 (all 11 lints, openspec validate, anchor coverage 76, pytest under 9.1.1, 890 passed / 1 skipped).

## Workflow follow-up

- Archive `pin-test-deps-pytest-9-1-1` using the anchor-ledger protocol (`req-gov-10`), then commit explicit paths and merge into `dev` with `--ff-only`.
- Run post-archive numeric/contract verification: pinned versions, `pytest.approx` abs semantics on 9.1.1, 890 passed / 1 skipped. Record output in the run log.
- Record A5-02 `NEVER_EXISTED` / `NO_ACTION` in `.audit/spec-code-readiness-2026-12-24/LEDGER.md` §7 with spec/test/official-card evidence; record A5-01 `FIXED_BY_COMMIT` with the archived change and commit SHA.
- Run `loopctl close --audit spec-code-readiness-2026-12-24 --bucket A-5 --commit <dev sha> --archived-change <archived name> --gate-exit 0 --disposition OPENSPEC_CHANGE`.
