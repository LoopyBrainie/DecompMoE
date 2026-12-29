"""Tests for `decompmoe.viz`: 6 Protocol stubs + IMPLEMENTATION_STACK.

ST-12 / wayfinder req-25 (Six-Module Visualization Toolchain) /
decompmoe-skeleton req-14 (Six Visualization Module Protocol Stubs).
"""
from __future__ import annotations

import ast
import re
from pathlib import Path

import pytest

from decompmoe import viz


def test_viz_modules_complete() -> None:
    """viz.__all__ has exactly 6 module names."""
    assert len(viz.__all__) == 6
    expected = {
        "PCA3D", "DcHeatmap", "Voronoi2D", "TrajectoryAnimation",
        "TensorBoardDashboard", "PlantUMLDiagram",
    }
    assert set(viz.__all__) == expected


def test_viz_stack_pinned() -> None:
    """IMPLEMENTATION_STACK must be the 6-element frozenset.

    Per wayfinder req-25 (Six-Module Visualization Toolchain) and
    decompmoe-skeleton req-14 (Six Visualization Module Protocol Stubs).
    """
    assert viz.IMPLEMENTATION_STACK == frozenset(
        {"matplotlib", "scikit-learn", "scipy", "imageio", "tensorboard", "plantuml"}
    )


def test_PCA_camera_angles_fixed() -> None:
    """PCA3D.camera_angles must equal (25.0, 135.0).

    Float closed-form → `pytest.approx(abs=...)` per `governance/spec.md`
    req-gov-1 §2. Disclosing the cost: both constants are exactly representable
    (`0x1.9000000000000p+4`, `0x1.0e00000000000p+7`), so obligation 2's
    "carries floating-point rounding" rationale does not literally bite; the
    migration is compliance-driven and marginally weaker than `==`.
    """
    assert viz.PCA3D.camera_angles[0] == pytest.approx(25.0, abs=1e-12), (
        f"actual={viz.PCA3D.camera_angles[0]}"
    )
    assert viz.PCA3D.camera_angles[1] == pytest.approx(135.0, abs=1e-12), (
        f"actual={viz.PCA3D.camera_angles[1]}"
    )


def _module_docstring(path: Path) -> str:
    return ast.get_docstring(ast.parse(path.read_text(encoding="utf-8"))) or ""


def test_viz_module_docstring_cites_wayfinder_req25_and_skeleton_req14() -> None:
    flat = " ".join((viz.__doc__ or "").split())
    assert "wayfinder req-25" in flat
    assert "decompmoe-skeleton req-14" in flat
    assert "Six-Module Visualization Toolchain" in flat
    assert "Six Visualization Module Protocol Stubs" in flat
    assert re.search(r"\bReq\.?\s*21\b", viz.__doc__ or "") is None


def test_viz_module_docstring_has_no_waiver_pointer() -> None:
    flat = " ".join((viz.__doc__ or "").split())
    assert "waiver" not in flat.lower()
    assert "§6/§7" not in flat
    assert "deferred to a later training/inference-tooling effort" in flat
    source = Path(viz.__file__).read_text(encoding="utf-8")
    assert "waiver" not in source.lower()


def test_viz_test_module_docstring_cites_wayfinder_req25_and_skeleton_req14() -> None:
    doc = _module_docstring(Path(__file__))
    flat = " ".join(doc.split())
    assert "wayfinder req-25" in flat
    assert "decompmoe-skeleton req-14" in flat
    assert "Six-Module Visualization Toolchain" in flat
    assert "Six Visualization Module Protocol Stubs" in flat
    assert re.search(r"\bReq\.?\s*21\b", doc) is None


def test_viz_stack_pinned_docstring_cites_wayfinder_req25_and_skeleton_req14() -> None:
    doc = test_viz_stack_pinned.__doc__ or ""
    flat = " ".join(doc.split())
    assert "wayfinder req-25" in flat
    assert "decompmoe-skeleton req-14" in flat
    assert "Six-Module Visualization Toolchain" in flat
    assert "Six Visualization Module Protocol Stubs" in flat
    assert re.search(r"\bReq\.?\s*21\b", doc) is None
