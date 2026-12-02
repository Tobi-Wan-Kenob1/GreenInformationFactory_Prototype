#!/usr/bin/env python3
"""How much the two arms share: input documents, outcome projects, measured topics.

Descriptive; reads committed files only. Writes ``results/ARM_OVERLAP.md``.
"""
import json
import sys
from pathlib import Path


def main(data=Path("paper/data"), results=Path("paper/results")) -> int:
    def items(arm, f):
        return {x["id"] for x in json.loads((data / f"frozen-{arm}" / f).read_text())["items"]}
    out = json.loads((results / "outcomes-manifest.json").read_text())["arms"]
    acts = {a: items(a, "policies.json") for a in ("A1", "A2")}
    prj = {a: items(a, "projects.json") for a in ("A1", "A2")}
    top = {a: set(json.loads((results / f"outcomes-{a}.json").read_text())["topics"]) for a in ("A1", "A2")}
    n1, n2 = out["A1"]["denominator"]["projects"], out["A2"]["denominator"]["projects"]
    lines = ["# Overlap between the arms", "",
             "Descriptive. A2's outcome window (2014–2026) lies inside A1's (2010–2026).", "",
             "| | A1 | A2 | Shared |", "|---|---|---|---|",
             f"| Input acts | {len(acts['A1'])} | {len(acts['A2'])} | {len(acts['A1'] & acts['A2'])} |",
             f"| Input funded projects | {len(prj['A1'])} | {len(prj['A2'])} | {len(prj['A1'] & prj['A2'])} |",
             f"| Outcome-window projects | {n1} | {n2} | {n2} ({100 * n2 / n1:.0f} % of A1's) |",
             f"| Topics measured | {len(top['A1'])} | {len(top['A2'])} | {len(top['A1'] & top['A2'])} |"]
    (results / "ARM_OVERLAP.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
