# Design

## Context

See `proposal.md` — Why. The repository currently declares only runtime dependencies in `pyproject.toml`; a clean `uv run python scripts/run_gates.py` cannot import pytest, and an unpinned `--with pytest` resolves `pytest 9.2.0`, which rejects the `mpmath.mpf` absolute tolerance mandated by `wayfinder` req-7 (`tests/test_beta.py:84`) and fails a 0-d Tensor tolerance comparison added in A-2 (`tests/test_router_block_and_grad_accum_contract.py:311`). The main checkout's venv already carries `pytest 9.1.1`, under which the full suite is green (887 passed, 1 skipped).

## Goals / Non-Goals

- Goal: make `uv run python scripts/run_gates.py` reproducible from `pyproject.toml` + `uv.lock` with a pytest/mpmath frame that preserves the existing `wayfinder` req-7 contract.
- Non-Goal: upgrading pytest to 9.2.0 or rewriting `pytest.approx`/`mpmath` guards; that would require a separate `wayfinder` spec change and is not needed by A5-01.
- Non-Goal: editing `wayfinder/tickets/A8-1.md` for A5-02; the finding is already covered by `wayfinder` req-19 and tickets are advisory (`CLAUDE.md` §8).

## Decisions

1. **Pin pytest 9.1.1 and mpmath 1.3.0 in `[dependency-groups].dev`.** `uv run` includes the `dev` group by default, so no extra flag is needed for the gate entry point. `mpmath==1.3.0` is pinned explicitly because `tests/test_beta.py:84` consumes `mpmath.mpf` directly, even though it currently arrives transitively via `torch → sympy`. Alternative: adapt tests and `wayfinder` req-7 to 9.2.0's scalar `abs` restriction — rejected because it would change a spec-level closed-form precision contract for a tooling version bump. Alternative: `[project.optional-dependencies] test` — rejected because `uv run` would not include it without `--extra test`, leaving a clean gate broken.
2. **Update `governance` req-gov-1 rather than leave stale environment notes.** Two bracketed notes (obligation 1 and obligation 3) currently say `pyproject.toml does not pin pytest, so this is environment-scoped`; once the pin lands that sentence is false. Replace it with the pinned-frame statement and add obligation 8 + one testable Scenario so the pin is part of the truth source, not just config trivia.
3. **A5-02 closure via audit ledger §7, no spec/ticket change.** `wayfinder` req-19 (`openspec/specs/wayfinder/spec.md:528-551`) already says the 1:1 contract covers only the parity-representable subset and deferred external QLoRA/GMoE checkpoints `MUST NOT be claimed at parity`; the same clauses existed at audit baseline `1123840` (archived change `2026-10-02-audit-a2-errata-and-spec-math-fixes` D4 E11), and `tests/test_metrics.py::test_flops_per_token_admits_only_moe_and_dense` guards the representable subset. The audit's `0.8B active` premise repeats a stale advisory ticket value; official Qwen card states 14.3B total / 2.7B activated. Per `CLAUDE.md` §8 and `req-gov-4`, tickets are not rewritten to reconcile spec and no `src/` propagation exists. Record `A5-02 = NEVER_EXISTED / NO_ACTION` in `.audit/spec-code-readiness-2026-12-24/LEDGER.md` §7 with these evidence pointers.

## Risks / Trade-offs

- [Pinning an old pytest blocks a future test-runner upgrade] → The pin is explicit in `pyproject.toml` and guarded by a contract test + governance obligation 8; a future upgrade must re-measure `pytest.approx` semantics and update req-gov-1 in its own change.
- [`uv lock` regenerates unrelated entries] → Inspect the lock diff and verify only the new dev dependencies (and their metadata) change; keep runtime dependency pins untouched.
- [Main worktree `.venv` has a manual pytest install not represented in the lock] → After the change, `uv run` resolves the pinned dev group; verify `uv run python -c "import pytest,mpmath; print(pytest.__version__, mpmath.__version__)"` and the gate use the pinned versions.

## Migration Plan

1. Edit `pyproject.toml` to add the dev dependency group; run `uv lock` and inspect the diff.
2. Update `governance` req-gov-1 delta and add the pin guard test; run the targeted pytest.
3. Run `uv run python scripts/run_gates.py --change pin-test-deps-pytest-9-1-1`; archive per loop protocol.
4. No runtime migration or rollback procedure needed; removing the dev group restores the prior state.

## Open Questions

- None.
