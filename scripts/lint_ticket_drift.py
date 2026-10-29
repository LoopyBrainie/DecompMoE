#!/usr/bin/env python3
"""Gate: a ticket's numeric value must not contradict the Requirement it is bound to.

WHAT THIS GATE IS
-----------------
`wayfinder/tickets/**` are advisory (CLAUDE.md §8), but governance req-gov-17
makes the *numeric* half of their monitoring obligation mechanical: a ticket
value that contradicts the bound Requirement must carry a `(historical, ...)`
supersede annotation naming that Requirement. The binding is derived from the
`**Source:**` fields and the annotations themselves; no registry is kept.

The judgement lives in `scripts/ticket_drift.py`. This file is the ORCHESTRATION
only: it reads the tree, runs the check, prints a summary that discloses the
judged population, and sets the exit code.

PUBLICATION MODE (design.md D9)
-------------------------------
The release threshold was fixed BEFORE the survey was run:

  * survey empty (0 compared pairs) -> publish the blocking gate, and the
    summary says 0;
  * survey non-empty but the true-drift share below 70% -> publish SURVEY-ONLY
    (report, exit 0) and record the limitation in req-gov-17;
  * otherwise -> publish the blocking gate.

The measured result and the threshold comparison are recorded in this change's
`evidence/`. The mode this gate runs in is stated in `--mode` and in the
summary, so a reader never has to guess whether a zero exit means "no drift"
or "not blocking".

THE GATE MUST BE ABLE TO GO RED (design.md D7)
----------------------------------------------
The audit's named drift families are all already annotated on the current
tree, so they cannot serve as live positive examples. `--fixture` therefore
runs a SYNTHETIC ticket-and-Requirement pair whose values contradict each
other, and must report it and exit non-zero. That is the "can go red" proof,
and it does not depend on the corpus's current state.

EXIT CODES
----------
0  no violation (survey mode) or the mode is survey-only
1  at least one violation (blocking mode), or the fixture failed to go red
2  the gate could not decide (e.g. the spec declares no vocabulary)
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ticket_drift as _td

#: The publication mode this gate runs in. Fixed by the survey recorded in
#: this change's `evidence/` (design.md D9).
MODE = "survey"

#: A synthetic ticket and Requirement whose values contradict each other.
#: `β_0` is the quantity; the ticket says 1.0, the Requirement says 1.035060.
FIXTURE_SPEC = """### Requirement: Fixture Beta Initialisation
<a id="req-fixture-1"></a>

**Source:** `wayfinder/tickets/FIXTURE-1.md`

The closed-form initial gate width MUST be `β_0 = 1.035060`.
"""

FIXTURE_TICKET = """# Fixture

- The initial gate width is `β_0 = 1.0` for the MVP.
"""


def run_fixture() -> tuple[int, str]:
    """Run the synthetic fixture; it MUST be reported and MUST go red."""
    specs = {"fixture": FIXTURE_SPEC}
    tickets = {"wayfinder/tickets/FIXTURE-1.md": FIXTURE_TICKET}
    report = _td.run_check(specs, tickets, _td.DEFAULT_VOCABULARY)
    drifts = [f for f in report.findings if f.kind == "drift"]
    if not drifts:
        return 1, (
            "fixture FAILED: the synthetic contradicting pair was NOT reported; "
            "the gate cannot go red"
        )
    return 0, (
        f"fixture OK: the synthetic contradicting pair was reported "
        f"({len(drifts)} finding(s)), so the gate CAN go red"
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--strict", action="store_true",
                        help="blocking mode: exit non-zero on any violation")
    parser.add_argument("--fixture", action="store_true",
                        help="run the synthetic red-proof and exit")
    parser.add_argument("--json", action="store_true", help="machine-readable summary")
    parser.add_argument("--root", default=None, help="repository root")
    args = parser.parse_args(argv)

    if args.fixture:
        code, message = run_fixture()
        print(message)
        return code

    root = Path(args.root).resolve() if args.root else _td.REPO_ROOT
    specs = _td.read_specs(root)
    tickets = _td.read_tickets(root)
    vocabulary = _td.live_vocabulary(specs)
    report = _td.run_check(specs, tickets, vocabulary)

    blocking = args.strict and MODE == "blocking"
    summary = {
        "mode": MODE,
        "blocking": blocking,
        "judged_population": report.judged,
        "violations": report.violations,
        "sites": report.sites,
        "exempt_sites": report.exempt_sites,
        "incomparable_sites": report.incomparable_sites,
        "vocabulary_size": len(report.vocabulary),
        "unbound_tickets": report.unbound_tickets,
        "findings": [
            {
                "kind": finding.kind,
                "ticket": finding.ticket,
                "line": finding.line,
                "site": finding.site,
                "requirement": finding.requirement,
                "quantity": finding.quantity,
                "ticket_value": finding.ticket_value,
                "requirement_values": finding.requirement_values,
                "detail": finding.detail,
            }
            for finding in report.findings
        ],
    }
    if args.json:
        print(json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print("ticket-drift guard")
        print(f"  mode                 : {MODE}"
              f"{' (blocking)' if blocking else ' (survey-only: violations are reported, not fatal)'}")
        print(f"  vocabulary           : {len(report.vocabulary)} token(s)")
        print(f"  judged population    : {report.judged} "
              f"(ticket, Requirement, quantity) comparison(s)")
        print(f"  sites / exempt / n-a : {report.sites} / {report.exempt_sites} / {report.incomparable_sites}")
        print(f"  violations           : {report.violations}")
        print(f"  unbound tickets      : {len(report.unbound_tickets)}"
              + (f" -> {', '.join(report.unbound_tickets)}" if report.unbound_tickets else ""))
        print()
        print("  NOTE: a zero violation count does not mean the corpus was covered;")
        print("        read it against the judged population above.")
        if report.findings:
            print()
            for finding in report.findings:
                print(f"  [{finding.kind}] {finding.ticket}:{finding.line} "
                      f"{finding.quantity}={finding.ticket_value} "
                      f"vs {finding.requirement} {{{finding.requirement_values}}} "
                      f"— {finding.detail}")

    if blocking and report.violations:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
