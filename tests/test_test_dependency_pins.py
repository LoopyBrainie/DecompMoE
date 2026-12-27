"""Guard the pinned test environment declared in pyproject.toml.

The repository gate runs pytest from the project environment. A clean
environment without pytest fails the gate with `No module named pytest`, and
an unpinned pytest resolves 9.2.0, which rejects the spec-mandated
`pytest.approx(..., abs=mpmath.mpf("1e-30"))` tolerance at tests/test_beta.py.
The dev dependency group therefore pins pytest 9.1.1 and mpmath 1.3.0; this
test keeps the manifest, the installed distribution, and the mpmath-tolerance
behaviour in the same frame.
"""
from __future__ import annotations

import importlib.metadata
import tomllib
from pathlib import Path

import mpmath
import pytest

PYPROJECT = Path(__file__).resolve().parents[1] / "pyproject.toml"


def test_dev_dependency_group_pins_pytest_and_mpmath() -> None:
    data = tomllib.loads(PYPROJECT.read_text(encoding="utf-8"))
    dev = data["dependency-groups"]["dev"]
    assert "pytest==9.1.1" in dev, f"actual={dev!r}"
    assert "mpmath==1.3.0" in dev, f"actual={dev!r}"


def test_installed_test_versions_match_the_pins() -> None:
    assert importlib.metadata.version("pytest") == "9.1.1", (
        f"actual={importlib.metadata.version('pytest')!r}"
    )
    assert importlib.metadata.version("mpmath") == "1.3.0", (
        f"actual={importlib.metadata.version('mpmath')!r}"
    )


def test_pytest_approx_accepts_mpmath_tolerance_under_the_pin() -> None:
    mpmath.mp.dps = 50
    a = mpmath.mpf(1)
    within = a + mpmath.mpf("1e-40")
    outside = a + mpmath.mpf("1e-20")
    assert a == pytest.approx(within, abs=mpmath.mpf("1e-30")), (
        f"actual={mpmath.nstr(within - a, 8)} (expected within abs=1e-30)"
    )
    assert a != pytest.approx(outside, abs=mpmath.mpf("1e-30")), (
        f"actual={mpmath.nstr(outside - a, 8)} (a 1e-20 offset must be rejected "
        "at abs=1e-30; acceptance would mean abs fell back to default rel)"
    )
