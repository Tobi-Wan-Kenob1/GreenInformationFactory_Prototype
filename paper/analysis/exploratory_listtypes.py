#!/usr/bin/env python3
"""Exploratory C.4 — the registered ranking tests by list type, and the stop-list fix.

Specified in PROTOCOL.md Appendix C.4 and committed before it was run.
Descriptive only: no p-values.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wp3_analysis as A    # noqa: E402

SEEDS = {"A1": 20091236, "A2": 20131236}


def stop_list(analytics_js: Path) -> set:
    src = analytics_js.read_text(encoding="utf-8")
    block = src[src.index("const STOP = new Set(("):]
    block = block[:block.index(").split(")]
    words = "".join(re.findall(r"'([^']*)'", block))
    return {w.strip() for w in words.split(",") if w.strip()}


def by_type(rec, uptake, rng):
    out = {}
    for kind in ("policy", "grant", "bridge"):
        lists = [s["topics"] for run in rec["runs"] for s in run["scopes"]
                 if s["scope"] == kind and len(s["topics"]) >= A.MIN_LIST]
        pt, _ = A.list_rhos(lists, uptake, A.PRIMARY, A.tool_score)
        pf, _ = A.list_rhos(lists, uptake, A.PRIMARY, A.frequency_score)
        rt = [A.spearman(x, y) for x, y in pt]
        rf = [A.spearman(x, y) for x, y in pf]
        h1 = np.array([r for r in rt if r is not None])
        d = np.array([a - b for a, b in zip(rt, rf) if a is not None and b is not None])

        def boot(v):
            if len(v) < 2:
                return [None, None]
            return A.percentile_ci(np.array([v[rng.integers(0, len(v), len(v))].mean()
                                             for _ in range(A.N_DRAWS)]))
        out[kind] = {"lists": len(h1),
                     "h1_mean_rho": float(h1.mean()) if len(h1) else None, "h1_ci95": boot(h1),
                     "h2_mean_delta": float(d.mean()) if len(d) else None, "h2_ci95": boot(d)}
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=Path("paper/data"))
    ap.add_argument("--results", type=Path, default=Path("paper/results"))
    ap.add_argument("--stop-registered", type=Path, required=True, help="analytics.js at 8ff0b35")
    ap.add_argument("--stop-fixed", type=Path, required=True, help="analytics.js at 93b68ff")
    ap.add_argument("--out", type=Path, default=Path("paper/results/exploratory"))
    a = ap.parse_args(argv)
    removed_words = stop_list(a.stop_fixed) - stop_list(a.stop_registered)
    res = {"exploratory": True, "protocol": "Appendix C.4", "seeds": SEEDS,
           "stop_words_added": sorted(removed_words), "arms": {}}
    for arm in ("A1", "A2"):
        rng = np.random.default_rng(SEEDS[arm])
        uptake = json.loads((a.results / f"outcomes-{arm}.json").read_text())["topics"]
        broad = json.loads((a.data / f"frozen-{arm}" / "recorded.json").read_text())
        both = json.loads((a.data / f"frozen-{arm}" / "recorded-both-sides.json").read_text())
        terms = {t["term"] for rec in (broad, both) for run in rec["runs"]
                 for s in run["scopes"] for t in s["topics"]}
        hit = sorted(t for t in terms if any(w in removed_words for w in t.split()))
        h3 = A.distinct_topics(both)
        res["arms"][arm] = {"by_list_type": by_type(broad, uptake, rng),
                            "terms_removed_by_fix": hit,
                            "h3_units_removed": sorted(t for t in hit if t in h3),
                            "h3_units_removed_bridge": sorted(t for t in hit if t in h3 and h3[t]["bridge"])}
    (a.out / "listtypes.json").write_text(json.dumps(res, indent=1) + "\n")
    f = A.fmt
    L = ["# Exploratory C.4 — ranking tests by list type; the stop-list fix", "",
         "**Exploratory, descriptive.** Method fixed in PROTOCOL.md Appendix C.4 before it was run.", "",
         "| List type | " + " | ".join(f"{arm}: lists, mean ρ [95 % CI], mean Δρ [95 % CI]" for arm in res["arms"]) + " |",
         "|---|---|---|"]
    for kind in ("policy", "grant", "bridge"):
        cells = []
        for arm in res["arms"]:
            r = res["arms"][arm]["by_list_type"][kind]
            cells.append(f"{r['lists']}, {f(r['h1_mean_rho'])} [{', '.join(f(x) for x in r['h1_ci95'])}], "
                         f"{f(r['h2_mean_delta'])} [{', '.join(f(x) for x in r['h2_ci95'])}]")
        L.append(f"| {kind} | " + " | ".join(cells) + " |")
    L += ["", f"Stop words added at `93b68ff`: {len(removed_words)}.", ""]
    for arm, r in res["arms"].items():
        L.append(f"- {arm}: {len(r['terms_removed_by_fix'])} recorded terms contain one "
                 f"({', '.join(r['terms_removed_by_fix']) or 'none'}); H3 units among them: "
                 f"{len(r['h3_units_removed'])}, of which bridge: {len(r['h3_units_removed_bridge'])}.")
    text = "\n".join(L) + "\n"
    (a.out / "LISTTYPES.md").write_text(text)
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
