"""Guards for change `2026-12-23-fix-spec-metadata-and-cross-spec-consistency`.

B4-11: the decompmoe-skeleton claims of a *verbatim* mirror of the wayfinder
metric / loss / FLOPs definitions were false; the text now says the closed
forms are *mathematically equivalent* and that it is NOT a verbatim copy.
AC-95: `wayfinder/map.md` no longer states a live Scenario count that drifts
on every Scenario-adding change.

The text guards assert the false wording is gone. The numeric guards recompute
the closed-form equivalences that the downgraded wording still claims (`L_sep`
two forms, FLOPs parity, the `D_chord` per-pair mean, MCI endpoints) so the
replacement claim is verified rather than restated.
"""

from __future__ import annotations

import math
import re
import subprocess
from functools import cache
from pathlib import Path

import pytest
import torch

from decompmoe import config, loss, metrics

_ROOT = Path(__file__).resolve().parents[1]
_SKELETON = _ROOT / "openspec" / "specs" / "decompmoe-skeleton" / "spec.md"
_MAP = _ROOT / "wayfinder" / "map.md"
_CHANGE = "2026-12-23-fix-spec-metadata-and-cross-spec-consistency"
_ANCHOR = re.compile(r'^<a id="[^"]+"></a>$')


@cache
def _last_commit_ts(relative_path: str) -> int:
    """Unix time of the last commit touching a file; a huge value if untracked."""
    out = subprocess.run(
        ["git", "log", "-1", "--format=%ct", "--", relative_path],
        cwd=_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    text = out.stdout.strip()
    return int(text) if text.isdigit() else 1 << 62


def _delta_paths(capability: str) -> list[Path]:
    """Every delta for `capability`, newest first by last-commit chronology.

    The newest delta that carries a heading governs it: a Requirement edited
    by a newer change (open or archived) is no longer governed by the delta
    of the older change that first introduced it.
    """
    changes = _ROOT / "openspec" / "changes"
    roots = [
        p for p in changes.iterdir() if p.is_dir() and p.name != "archive"
    ] + [p for p in (changes / "archive").iterdir() if p.is_dir()]
    candidates = [
        root / "specs" / capability / "spec.md"
        for root in sorted(roots, key=lambda path: path.name, reverse=True)
    ]
    present = [path for path in candidates if path.exists()]
    return sorted(
        present,
        key=lambda path: (
            _last_commit_ts(str(path.relative_to(_ROOT))),
            path.name,
        ),
        reverse=True,
    )


def _delta_for(capability: str, heading: str) -> Path | None:
    for path in _delta_paths(capability):
        if heading in path.read_text(encoding="utf-8").split("\n"):
            return path
    return None

_REQ22 = "### Requirement: Eight Metrics And Classification — CG Type Guard"
_REQ23 = (
    "### Requirement: No decompmoe-skeleton spec changes required for "
    "cycle-12 finding 1 closure"
)
_REQ3 = "### Requirement: Active FLOPs Parity Against Dense Baseline"
_REQ11 = "### Requirement: Loss Composition With Staged Lambda"


def _requirement(title: str) -> str:
    text = _SKELETON.read_text(encoding="utf-8")
    start = text.index(title)
    end = text.find("\n### Requirement: ", start + 1)
    return text[start:] if end == -1 else text[start:end]


def _cut(text: str, heading: str) -> str:
    """One Requirement block, ending at the earlier of next heading and next anchor."""
    lines = text.split("\n")
    start = lines.index(heading)
    end = len(lines)
    for i in range(start + 1, len(lines)):
        if (
            lines[i].startswith("### Requirement: ")
            or lines[i].startswith("## ")
            or _ANCHOR.match(lines[i].strip())
        ):
            end = i
            break
    return "\n".join(lines[start:end]).rstrip() + "\n"


def test_change_delta_matches_live_spec_for_the_edited_requirements() -> None:
    """The newest delta touching each tracked Requirement equals the live spec."""
    live = _SKELETON.read_text(encoding="utf-8")
    for heading in (_REQ3, _REQ11, _REQ22, _REQ23):
        delta_path = _delta_for("decompmoe-skeleton", heading)
        assert delta_path is not None, (
            f"actual=no delta found for {heading!r} under openspec/changes"
        )
        delta = delta_path.read_text(encoding="utf-8")
        assert _cut(delta, heading) == _cut(live, heading), (
            f"actual=delta/live disagree about {heading!r} in {delta_path.name}"
        )


def test_req22_metric_table_claims_equivalence_not_verbatim() -> None:
    block = _requirement(_REQ22)
    assert "MUST match the master `wayfinder` Req 20 verbatim" not in block
    assert "Matches master `wayfinder` Req 20 verbatim" not in block
    assert "MUST be mathematically equivalent to the `wayfinder` Req 20" in block
    assert "NOT a verbatim copy" in block


def test_req23_mirror_claims_are_downgraded() -> None:
    block = _requirement(_REQ23)
    assert "verbatim mirrors" not in block
    assert "verbatim contains" not in block
    assert "mirroring wayfinder `#req-20-mci` verbatim" not in block
    assert "restates" in block
    assert "not verbatim" in block


def test_req3_and_req11_drop_the_verbatim_match_claims() -> None:
    block3 = _requirement(_REQ3)
    assert "Matches master" not in block3
    assert "Mathematically equivalent to `wayfinder` Req 19" in block3, (
        "actual=missing equivalence clause in req-3"
    )

    block11 = _requirement(_REQ11)
    assert "Matches master" not in block11
    assert (
        "The `L_lb` / `L_sep` / `λ(t)` closed forms above are mathematically "
        "equivalent to the corresponding expressions in `wayfinder` Req 12"
    ) in block11, "actual=req-11 equivalence clause must be scoped to the closed forms"
    assert "does not restate the total-loss composition formula" in block11, (
        "actual=req-11 must not claim Requirement-level equivalence without the combination"
    )


def test_map_md_no_longer_claims_a_live_scenario_count() -> None:
    text = _MAP.read_text(encoding="utf-8")
    assert "当前实况 23 ticket" not in text
    assert "103 Scenarios" not in text
    assert "实数为准" in text


def test_l_sep_two_forms_agree_numerically() -> None:
    """`(‖CᵀC‖_F² − N_e)/(N_e(N_e−1))` == `2/(N_e(N_e−1))·Σ_{i<j}(c_iᵀc_j)²`."""
    torch.manual_seed(0)
    n_e, d_c = 16, 16
    c = torch.nn.functional.normalize(
        torch.randn(n_e, d_c, dtype=torch.float64), dim=-1
    )
    canonical = float(loss.compute_L_sep(c))
    gram = c @ c.T
    iu = torch.triu_indices(n_e, n_e, offset=1)
    pair_sum = float((gram[iu[0], iu[1]] ** 2).sum())
    closed = 2.0 / (n_e * (n_e - 1)) * pair_sum
    assert closed == pytest.approx(canonical, abs=1e-12), (
        f"actual={closed!r}; canonical={canonical!r}"
    )
    # The `1/(N_e(N_e−1))` form the spec calls INCORRECT is exactly half.
    half = 1.0 / (n_e * (n_e - 1)) * pair_sum
    assert half == pytest.approx(canonical / 2.0, abs=1e-12), (
        f"actual={half!r}; canonical/2={canonical / 2.0!r}"
    )


def test_flops_parity_closed_forms_hold_at_mvp() -> None:
    """`flops_per_token(MOE_MVP)`: per-layer `33_554_432`, `L=4` total `134_217_728`."""
    cfg = config.MVPConfig()
    total = config.flops_per_token(cfg, "MOE")
    assert total // cfg.L == 33_554_432, f"actual=per_layer={total // cfg.L}"
    assert total == 134_217_728, f"actual={total}"


def test_d_chord_is_mean_per_pair_chord_not_sqrt_of_twice_mean_versine() -> None:
    """The `wayfinder` Req 20 per-pair `D_chord` note the skeleton restates."""
    c = torch.zeros(3, 16, dtype=torch.float64)
    c[0, 0] = 1.0
    c[1, 1] = 1.0
    c[2, 0] = c[2, 1] = 1.0 / math.sqrt(2.0)

    d_chord = float(metrics.D_chord(c))
    assert d_chord == pytest.approx(0.9816490972778182, abs=5e-17), (
        f"actual={d_chord!r}"
    )
    sims = c @ c.T
    iu = torch.triu_indices(3, 3, offset=1)
    versines = 1.0 - sims[iu[0], iu[1]]
    sqrt_twice_mean = math.sqrt(2.0 * float(versines.mean()))
    assert sqrt_twice_mean == pytest.approx(1.028197917921417, abs=5e-16), (
        f"actual={sqrt_twice_mean!r}"
    )
    per_pair_mean = float(torch.sqrt(2.0 * versines).mean())
    assert d_chord == pytest.approx(per_pair_mean, abs=1e-15), (
        f"actual={d_chord!r}; per_pair_mean={per_pair_mean!r}"
    )


def test_mci_closed_form_endpoints() -> None:
    """Uniform token distribution → `1.0`; rank-1 → `1/d_c`."""
    d_c, k = 16, 2
    uniform = torch.stack([torch.eye(d_c)[j] for j in range(d_c) for _ in range(k)])
    mci_uniform = float(metrics.MCI(uniform))
    assert mci_uniform == pytest.approx(1.0, abs=1e-12), (
        f"actual={mci_uniform!r}"
    )

    rank1 = torch.zeros(32, d_c)
    rank1[:, 0] = 1.0
    mci_rank1 = float(metrics.MCI(rank1))
    assert mci_rank1 == pytest.approx(1.0 / d_c, abs=1e-12), (
        f"actual={mci_rank1!r}"
    )
