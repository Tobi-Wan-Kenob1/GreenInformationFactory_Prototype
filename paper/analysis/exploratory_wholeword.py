#!/usr/bin/env python3
"""Exploratory C.3 — the registered tests under whole-word matching.

Specified in PROTOCOL.md Appendix C.3 and committed before it was run. Reuses
the registered outcome and analysis code unchanged; only the term pattern gains
a trailing word boundary. Everything it writes is labelled exploratory.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Optional

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wp3_analysis as A    # noqa: E402
import wp3_outcomes as O    # noqa: E402

ARCHIVES = {"fp7": "cordis-fp7projects-csv.zip", "h2020": "cordis-h2020projects-csv.zip",
            "horizon": "cordis-HORIZONprojects-csv.zip"}


def whole_word_pattern(terms) -> Optional[re.Pattern]:
    patterns = [re.escape(str(t).strip()).replace(r"\ ", r"\s+") for t in terms if str(t).strip()]
    if not patterns:
        return None
    return re.compile(r"\b(?:" + "|".join(patterns) + r")\b", re.IGNORECASE)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=Path("paper/data"))
    ap.add_argument("--results", type=Path, default=Path("paper/results"))
    ap.add_argument("--codebook", type=Path, required=True)
    ap.add_argument("--archives", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=Path("paper/results/exploratory/wholeword"))
    a = ap.parse_args(argv)

    from gif import cordis
    cordis.term_pattern = whole_word_pattern          # the only change (C.3)
    blobs = {p: (a.archives / f).read_bytes() for p, f in ARCHIVES.items()}
    assert set(blobs) == set(O.PROGRAMMES)
    O.run(a.data, a.codebook, a.out, blobs, ("A1", "A2"), fetch_acts=False,
          archive_urls={p: f"https://cordis.europa.eu/data/{f}" for p, f in ARCHIVES.items()})

    comparison = {}
    results = {}
    for arm in ("A1", "A2"):
        reg = json.loads((a.results / f"outcomes-{arm}.json").read_text())
        path = a.out / f"outcomes-{arm}.json"
        new = json.loads(path.read_text())
        for kind in ("topics", "codes"):          # secondary act measure kept as registered
            for k, v in new[kind].items():
                v["acts"] = reg[kind][k].get("acts")
        new["acts"] = reg["acts"]
        path.write_text(json.dumps(new, indent=1, sort_keys=True) + "\n")
        comparison[arm] = {k: {"projects_registered": reg["topics"][k]["projects"],
                               "projects_wholeword": new["topics"][k]["projects"],
                               "share_registered": reg["topics"][k]["share"],
                               "share_wholeword": new["topics"][k]["share"]}
                           for k in sorted(new["topics"])}
        results[arm] = A.analyse_arm(arm, a.data, a.out)
        (a.out / f"analysis-{arm}.json").write_text(json.dumps(results[arm], indent=1) + "\n")
    (a.out / "matching-comparison.json").write_text(json.dumps(comparison, indent=1) + "\n")
    text = ("# Exploratory C.3 — registered tests under whole-word matching\n\n"
            "**Exploratory, not registered.** Method fixed in PROTOCOL.md Appendix C.3 before it was run.\n\n"
            + A.report(results))
    (a.out / "WHOLEWORD.md").write_text(text)
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
