#!/usr/bin/env python3
"""Generate the MODIFIED deltas of this change from the LIVE specs.

WHY A GENERATOR
---------------
A MODIFIED delta carries the WHOLE requirement, so hand-copying it would
silently drop or reword paragraphs that are not under repair. This script
therefore reads the live spec, extracts the target requirement verbatim, and
applies a list of surgical replacements. Every replacement asserts that its
anchor occurs EXACTLY ONCE inside the requirement block: an anchor that
matches zero times (a typo, or the sentence was already fixed) or more than
once (an ambiguous anchor) aborts the run. A delta can therefore never
degrade into a no-op, and never rewrite the same sentence twice.

The replacements themselves are the audited corrections; their justification,
provenance and recomputation entry points live in `design.md` D2/D3/D8 and in
`.audit/session-review-2026-10-26/02-verification-and-corrections.md`.

USAGE
-----
    uv run python openspec/changes/<change>/evidence/tools/build_deltas.py
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[5]
CHANGE_DIR = Path(__file__).resolve().parents[2]
SPECS_DIR = REPO_ROOT / "openspec" / "specs"
ANCHOR_RE = re.compile(r'^<a id="([^"]+)"></a>$')


# --- block extraction --------------------------------------------------------

def _anchor_of(lines: list[str], heading: int) -> str:
    """The anchor id owned by the `### Requirement:` heading at `heading`.

    The corpus uses BOTH layouts: `wayfinder` puts `<a id="req-N"></a>` above
    the heading, `governance` puts it right below. A blank line may separate
    the anchor from the heading in either layout.
    """
    # Forward first (the `governance` layout: the anchor sits below the
    # heading), then backward (the `wayfinder` layout: it sits above). Blank
    # lines are skipped; the first non-blank line ends the search.
    for index in range(heading + 1, min(heading + 4, len(lines))):
        match = ANCHOR_RE.match(lines[index].strip())
        if match:
            return match.group(1)
        if lines[index].strip():
            break
    for index in range(heading - 1, max(heading - 4, -1), -1):
        match = ANCHOR_RE.match(lines[index].strip())
        if match:
            return match.group(1)
        if lines[index].strip():
            break
    return ""


def extract_requirement(text: str, anchor_id: str) -> tuple[str, str]:
    """Return `(title, block)` for the requirement owning `anchor_id`.

    The block starts at the `### Requirement:` heading and ends before the
    next requirement's anchor. The anchor line itself is NOT part of the
    block: a MODIFIED delta carries the requirement's content, and the anchor
    stays where the live spec put it.
    """
    lines = text.split("\n")
    headings = [i for i, line in enumerate(lines)
                if line.startswith("### Requirement:")]
    for position, heading in enumerate(headings):
        if _anchor_of(lines, heading) != anchor_id:
            continue
        end = headings[position + 1] if position + 1 < len(headings) else len(lines)
        block = lines[heading:end]
        # Drop a leading anchor line (the `governance` layout puts the anchor
        # right below the heading) and any trailing anchor/blank lines (the
        # `wayfinder` layout leaves the next anchor inside this slice).
        while len(block) > 1 and ANCHOR_RE.match(block[1].strip()):
            del block[1]
        while block and (not block[-1].strip()
                         or ANCHOR_RE.match(block[-1].strip())):
            block.pop()
        return lines[heading].split(":", 1)[1].strip(), "\n".join(block)
    raise SystemExit(f"requirement anchor not found: {anchor_id}")


# --- the corrections ---------------------------------------------------------

WAYFINDER = [
    # F-01 — the unit-norm assertion must carry the degenerate-regime
    # precondition, stated on the cross-head MEAN, and must record the
    # counterexample that `skeleton` req-7 already records.
    (
        "req-5",
        "- **THEN** `||C_t^l||₂ = 1` (within floating-point tolerance) and "
        "`C_t^l ∈ S^{d_c-1}`",
        "- **THEN** `||C_t^l||₂ = 1` (within floating-point tolerance) and "
        "`C_t^l ∈ S^{d_c-1}` **provided the degenerate regime is excluded** — "
        "i.e. provided the **cross-head mean** `z̄_t^l = (1/H_kv) · Σ_h ẑ^{l,h}` "
        "satisfies `‖z̄_t^l‖₂ ≥ ε` with `ε = 1e-6` (`decompmoe-skeleton` "
        "req-19); the precondition is normative and MUST be stated on the "
        "**mean**, not on the per-head terms, because step (4) divides by "
        "`max(‖z̄_t^l‖₂, ε)`\n"
        "- **AND** conditioning on the per-head norms is **insufficient**: at "
        "`H_kv = 8` with four heads projecting to `+e₀` and four to `−e₀` "
        "(every `‖z^{l,h}‖₂ = 1.0`) the mean is exactly `0` and the pipeline "
        "returns `||C_t^l||₂ = 0.0`, which violates the bound above; that "
        "counterexample and its arithmetic are recorded verbatim in "
        "`decompmoe-skeleton` req-7",
    ),
    # F-03 + F-04 — the saturation threshold gets its derivation, the margin
    # gets its true value, and the `1.41e-5` margin gets its space named.
    (
        "req-24",
        "The exact saturation threshold is `γ* = logit(0.49841943…) = "
        "−0.006319770250253427`, whose margin is `≈ 0` **by construction** — "
        "it is the boundary itself, not a safe operating point. The rounded "
        "literal `−0.006318` does saturate, but only by `1.41e-5` (exact "
        "arithmetic; `1.34e-5` in the float32 frame), so `0.0` is the "
        "boundary-robust choice by a factor of `≈ 3574` in exact arithmetic. "
        "Note that the *derivation* `logit(0.498420) = −0.006320021…` "
        "overshoots into a **negative** margin (`−2.0e-6`) and does not "
        "saturate at all: any γ at or below it violates this clause",
        "The exact saturation threshold is `γ* = logit(σ(γ*))`, where "
        "`σ(γ*) = (cap − 0.1)/31.9 = 0.498420062695924765` with "
        "`cap = phase_beta_max(3, 55_999) = 15.9996` — hence "
        "`γ* = −0.0063197702502534928936` in exact arithmetic "
        "(`−0.006319770250253427` in float64) — whose margin is `≈ 0` "
        "**by construction**: it is the boundary itself, not a safe operating "
        "point. The rounded literal `−0.006318` does saturate, but only by "
        "`1.41e-5` **in β-space** (exact arithmetic; `1.34e-5` in the float32 "
        "frame), while the **γ-space** gap is `1.7702503e-06`, so `0.0` is "
        "the boundary-robust choice by a factor of `≈ 3570` in exact "
        "arithmetic (the earlier `≈ 3574` came from feeding the "
        "already-rounded `1.41e-5` back into the ratio). Note that the "
        "*derivation* `logit(0.498420) = −0.0063200210364567038` overshoots "
        "into a **negative** margin of `−2.507862e-07` relative to `γ*` and "
        "does not saturate at all: any γ at or below it violates this clause",
    ),
]

SKELETON = [
    # F-02 — the reviewer's core claim is DISAGREEd by the independent
    # recomputation: the spec's own three literals (`<= 3.23e-16`,
    # `3.2294e-16`, `<= 3.3798e-16`) ARE reproducible in the reference frame
    # the spec itself names (the half-area comparison `0.5*I_impl` vs
    # `0.5*I_exact` at the SAME float x). What IS a real defect is
    # REPRODUCIBILITY: the dense sweep's maximum is grid-sensitive at the
    # 1e-16 level, so the grid construction must be named.
    (
        "req-6",
        "so that a regression in the quadrature surfaces as a test failure "
        "instead of passing silently behind the conditioning band.",
        "so that a regression in the quadrature surfaces as a test failure "
        "instead of passing silently behind the conditioning band.\n\n"
        "**AND** the dense sweep MUST be constructed as "
        "`θ_i = i · (90° / 2000)` for `i = 1 … 2000` (equivalently "
        "`numpy.linspace(0°, 90°, 2001)`), because the cap-area residual is "
        "grid-sensitive at the `1e-16` level: the dense-sweep maximum "
        "`3.379795e-16` at `81.855°` (with `3.429227e-16` at `82.17°`) is a "
        "property of that grid, not of the quadrature alone, and MUST "
        "therefore NOT be quoted without naming the grid.",
    ),
    # F-07 — the declared signature must match the implementation.
    (
        "req-20",
        "**`beta_effective` signature is exactly 3 positional args `(gamma, "
        "phase, step)`** — there is no `cfg` keyword-only parameter.",
        "**`beta_effective` signature is exactly 3 REQUIRED positional args "
        "`(gamma, phase, step)` plus one optional 4th positional arg "
        "`total_steps` (default `100_000`)** — there is no `cfg` keyword-only "
        "parameter; `phase_beta_max` likewise takes "
        "`(phase, step, total_steps = 100_000)`, and the pinned phase windows "
        "(`[6_000, 26_000)` / `[26_000, 56_000)` / the `55_999` boundary) are "
        "the `total_steps = 100_000` ones — a call with `total_steps ≠ 100_000` "
        "moves the ramp windows and MUST NOT be described by those pins.",
    ),
    # F-05 — the tolerance must not be wider than the display literal's
    # half-unit (`wayfinder` req-26 rules the `abs=1e-4` form out).
    (
        "req-20",
        "the worked example `gamma_reset_for_phase4(16.0) ≈ −0.0645385...` "
        "MUST hold within `abs=1e-4`",
        "the worked example `gamma_reset_for_phase4(16.0) ≈ −0.0645385...` "
        "MUST hold within `abs=5e-6` — the half-unit of its 5-decimal "
        "display literal `−0.06454`, the bound `wayfinder` req-26 requires "
        "(the previous `abs=1e-4` was `20 ×` that half-unit); the exact value "
        "`ln(15/16) = −0.064538521137571081` sits `1.4788e-06` from that "
        "literal",
    ),
    (
        "req-20",
        "the result equals `ln(15/16) ≈ −0.0645385...` within `abs=1e-4`",
        "the result equals `ln(15/16) = −0.064538521137571081` (displayed "
        "`−0.0645385...`, 5-decimal literal `−0.06454`) within `abs=5e-6` — "
        "that literal's half-unit, per `wayfinder` req-26",
    ),
]

GOVERNANCE = [
    # F-06 — the figure is only re-runnable through the seed entry point, and
    # `torch.manual_seed` does NOT reach this estimator.
    (
        "req-gov-1",
        "is decidable by re-running that set, not a matter of tolerance.",
        "is decidable by re-running that set, not a matter of tolerance. "
        "**The re-run entry point MUST be stated together with the figure**: "
        "the `voronoi_angle` estimator seeds a PRIVATE `torch.Generator` from "
        "the module constant `VORONOI_AREA_SEED` (`src/decompmoe/sphere.py`), "
        "so `torch.manual_seed(...)` does **NOT** affect it — a re-run MUST "
        "set that constant per seed (e.g. "
        "`monkeypatch.setattr(sphere, \"VORONOI_AREA_SEED\", sd)`) and "
        "re-invoke; a figure quoted without that entry point is not "
        "re-runnable and MUST be treated as unverified.",
    ),
    # F-08 — the outputs do NOT land on the canonical roots.
    (
        "req-gov-1",
        "moving the bisection outputs onto their canonical values "
        "(`1.1735482746999482 → 1.1735474259197175`; "
        "`1.1658482974306132 → 1.1658476215516009`; "
        "`1.0205068335735599 → 1.0205068247837132`)",
        "moving the bisection outputs onto the canonical roots' neighbourhood "
        "— the implementation returns `1.173547425919682`, "
        "`1.1658476215515672` and `1.0205068247837297`, which differ from the "
        "exact roots `1.173547425919717470035…`, "
        "`1.165847621551600901362…` and `1.02050682478371321196…` by "
        "`3.53843862743e-14`, `3.3701362e-14` and `1.648804e-14` rad "
        "respectively (the `_cap_radius` `break < 1e-13` absolute bracketing "
        "deviation recorded in `wayfinder` req-11 and `decompmoe-skeleton` "
        "req-6 — the outputs do **NOT** equal the roots)",
    ),
]

CAPABILITIES = {
    "wayfinder": WAYFINDER,
    "decompmoe-skeleton": SKELETON,
    "governance": GOVERNANCE,
}


def build(capability: str, corrections: list[tuple[str, str, str]]) -> str:
    """Apply the corrections to one capability and render its delta."""
    text = (SPECS_DIR / capability / "spec.md").read_text(encoding="utf-8")
    blocks: dict[str, str] = {}
    for anchor_id, old, new in corrections:
        if anchor_id not in blocks:
            _title, block = extract_requirement(text, anchor_id)
            # The extracted block ALREADY starts with the `### Requirement:`
            # heading; prepending it again would make the parser see the
            # requirement twice ("Duplicate requirement in MODIFIED").
            blocks[anchor_id] = block
        count = blocks[anchor_id].count(old)
        if count != 1:
            raise SystemExit(
                f"[{capability}] anchor for {anchor_id} matched {count} times "
                f"(expected exactly 1): {old[:70]!r}"
            )
        blocks[anchor_id] = blocks[anchor_id].replace(old, new, 1)
    body = "\n\n".join(blocks[key] for key in dict.fromkeys(
        anchor for anchor, _, _ in corrections))
    return f"## MODIFIED Requirements\n\n{body}\n"


def main() -> int:
    for capability, corrections in CAPABILITIES.items():
        delta = build(capability, corrections)
        target = CHANGE_DIR / "specs" / capability / "spec.md"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(delta, encoding="utf-8")
        print(f"wrote {target.relative_to(REPO_ROOT)} "
              f"({len(corrections)} correction(s))")
    return 0


if __name__ == "__main__":
    sys.exit(main())
