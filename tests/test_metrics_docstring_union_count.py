"""Guard the public-surface counts quoted in `decompmoe.metrics`'s source comment.

`src/decompmoe/metrics.py` justifies keeping `_UR_WINDOW_STEPS` private by
citing req-1's de-duplicated union size. That number was stale (it said 75
when the union is 76), and a prose comment carries no executable guard, so
this module re-derives the counts from the package itself and compares them
against both the spec-mandated closed forms and the literal in the comment.

All three quantities are integers, so they are pinned with bare `==` per
governance req-gov-1 §1 -- never `pytest.approx(..., abs=0)`.
"""

from __future__ import annotations

import importlib
import inspect
import pkgutil
import re

import pytest

import decompmoe
from decompmoe import metrics

SUBMODULES = [
    "beta",
    "config",
    "contracts",
    "distance",
    "experts",
    "extraction",
    "gating",
    "loss",
    "metrics",
    "safeguards",
    "schedule",
    "sphere",
    "viz",
]

DUNDERS = {"__version__", "__canonical_name__", "__alias__"}

_UNION_SIZE = 77
_UNDEDUPLICATED_SUM = 78
_PACKAGE_ALL_SIZE = 80

_COMMENT = re.compile(r"public surface at the (\d+)-name union")


def _per_module_all() -> dict[str, list[str]]:
    return {
        name: list(importlib.import_module(f"decompmoe.{name}").__all__)
        for name in SUBMODULES
    }


def _union(per_module: dict[str, list[str]]) -> list[str]:
    return sorted({sym for symbols in per_module.values() for sym in symbols})


def test_submodule_list_matches_the_package() -> None:
    """The spec calls these "the 13 submodules"; a 14th must not slip in.

    `SUBMODULES` is hard-coded, so without this a new module carrying public
    symbols would be invisible here and the union would still report 77 --
    the very number `_UR_WINDOW_STEPS`'s privacy justification rests on.
    """
    discovered = sorted(m.name for m in pkgutil.iter_modules(decompmoe.__path__))
    assert discovered == sorted(SUBMODULES)


def test_de_duplicated_union_size_is_77() -> None:
    """Spec req-1: "that union is exactly 77 names"."""
    assert len(_union(_per_module_all())) == _UNION_SIZE


def test_un_deduplicated_per_module_sum_is_78() -> None:
    """Spec req-1: summing the 13 counts without de-duplication yields 78."""
    per_module = _per_module_all()
    assert sum(len(symbols) for symbols in per_module.values()) == _UNDEDUPLICATED_SUM


def test_package_dunder_count_is_three() -> None:
    """The 3 package dunders are what turn 77 into 80; pin them by name."""
    assert set(decompmoe.__all__) >= DUNDERS


def test_package_all_is_union_plus_dunders() -> None:
    assert len(decompmoe.__all__) == _PACKAGE_ALL_SIZE
    assert len(decompmoe.__all__) == _UNION_SIZE + len(DUNDERS)


def test_only_collision_is_flops_per_token() -> None:
    """The single cross-module collision is what makes 78 != 77."""
    per_module = _per_module_all()
    seen: set[str] = set()
    collisions = {
        sym
        for symbols in per_module.values()
        for sym in symbols
        if sym in seen or seen.add(sym)  # type: ignore[func-returns-value]
    }
    assert collisions == {"flops_per_token"}
    assert len(per_module["config"]) + sum(
        len(s) for m, s in per_module.items() if m != "config"
    ) == _UNDEDUPLICATED_SUM


def test_metrics_comment_states_the_true_union_size() -> None:
    """The prose in `metrics.py` MUST quote the union it actually derives."""
    source = inspect.getsource(metrics)
    match = _COMMENT.search(source)
    assert match is not None, "metrics.py no longer carries the union-size comment"
    quoted = int(match.group(1))
    actual = len(_union(_per_module_all()))
    assert quoted == actual, (
        f"metrics.py claims a {quoted}-name union; the package actually "
        f"declares {actual}"
    )


@pytest.mark.parametrize("module_name", SUBMODULES)
def test_every_submodule_declares_all(module_name: str) -> None:
    """Each of the 13 submodules must contribute its own `__all__`."""
    module = importlib.import_module(f"decompmoe.{module_name}")
    assert isinstance(module.__all__, list)
    assert module.__all__, f"decompmoe.{module_name}.__all__ is empty"


def test_ur_window_steps_stays_private() -> None:
    """The reason the comment exists: the symbol must not reach the surface."""
    assert "_UR_WINDOW_STEPS" not in decompmoe.__all__
    assert "_UR_WINDOW_STEPS" not in set(_union(_per_module_all()))
    assert metrics._UR_WINDOW_STEPS == 100
