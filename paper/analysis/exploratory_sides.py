#!/usr/bin/env python3
"""Exploratory C.2 — is the bridge advantage more than presence on the funding side?

Specified in PROTOCOL.md Appendix C.2 and committed before it was run. Not
registered; everything it writes is labelled exploratory. Reuses the registered
Mann–Whitney procedure (``wp3_analysis.test_groups``) and the C.1 partial
correlation (``exploratory_frequency.analyse``) unchanged.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Dict

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exploratory_frequency as F   # noqa: E402
import wp3_analysis as A            # noqa: E402

SEEDS = {"A1": 20091235, "A2": 20131235}


def topic_groups(recording: Dict) -> Dict[str, str]:
    """bridge / grant-listed / policy-only, from the lists the tool recorded (C.2)."""
    seen: Dict[str, set] = {}
    for run in recording["runs"]:
        for scope in run["scopes"]:
            for t in scope["topics"]:
                seen.setdefault(t["term"], set()).add(scope["scope"])
    out = {}
    for term, scopes in seen.items():
        if "bridge" in scopes:
            out[term] = "bridge"
        elif "grant" in scopes:
            out[term] = "grant-listed"
        else:
            out[term] = "policy-only"
    return out


def side_frequency(arm_dir: Path, terms) -> Dict[str, Dict[str, int]]:
    from gif.codebook_queries import corpus_sides, document_frequency
    sides = corpus_sides(arm_dir)
    return {t: {s: document_frequency(sides[s], [t]) for s in ("grant", "policy")} for t in terms}


def run_arm(arm: str, data: Path, results: Path) -> Dict:
    rng = np.random.default_rng(SEEDS[arm])
    arm_dir = data / f"frozen-{arm}"
    rec = json.loads((arm_dir / "recorded-both-sides.json").read_text())
    outc = json.loads((results / f"outcomes-{arm}.json").read_text())

    groups = topic_groups(rec)
    registered = A.distinct_topics(rec)
    assert set(groups) == set(registered), "groups must cover exactly the registered H3 units"
    assert all((groups[t] == "bridge") == registered[t]["bridge"] for t in groups)
    terms = sorted(groups)
    freq = side_frequency(arm_dir, terms)
    up = {t: outc["topics"][t][A.PRIMARY] for t in terms}

    def sel(g):
        return [t for t in terms if groups[t] == g]
    b, g, p = sel("bridge"), sel("grant-listed"), sel("policy-only")

    s1 = A.test_groups(np.array([up[t] for t in b]), np.array([up[t] for t in g]), "greater", rng)
    s2 = F.analyse([groups[t] == "bridge" for t in terms], [up[t] for t in terms],
                   [freq[t]["grant"] for t in terms], +1, rng)
    bg = b + g
    s3 = F.analyse([groups[t] == "bridge" for t in bg], [up[t] for t in bg],
                   [freq[t]["grant"] for t in bg], +1, rng)
    s4 = (float(A.superiority(np.array([up[t] for t in g]), np.array([up[t] for t in p])))
          if g and p else None)
    describe = {name: {"n": len(ts),
                       "grant_freq_zero": sum(1 for t in ts if freq[t]["grant"] == 0),
                       "median_grant_freq": float(np.median([freq[t]["grant"] for t in ts])) if ts else None,
                       "median_uptake": float(np.median([up[t] for t in ts])) if ts else None}
                for name, ts in (("bridge", b), ("grant-listed", g), ("policy-only", p))}
    return {"arm": arm, "exploratory": True, "protocol": "Appendix C.2", "seed": SEEDS[arm],
            "groups": describe,
            "s1_bridge_vs_grant_listed": s1,
            "s2_bridge_vs_nonbridge_partial_on_grant_freq": s2,
            "s3_bridge_vs_grant_listed_partial_on_grant_freq": s3,
            "s4_grant_listed_vs_policy_only_superiority": s4,
            "frequency": freq}


def report(res: Dict[str, Dict]) -> str:
    f = A.fmt
    arms = list(res)

    def row(label, fn):
        return f"| {label} | " + " | ".join(fn(res[a]) for a in arms) + " |"

    def ci(v):
        return f"[{', '.join(f(x) for x in (v or [None, None]))}]"
    L = ["# Exploratory C.2 — bridge topics against funding-side presence", "",
         "**Exploratory, not registered.** Method fixed in PROTOCOL.md Appendix C.2 before it was run.", "",
         "| | " + " | ".join(arms) + " |", "|---|" + "---|" * len(arms),
         row("Groups: bridge / grant-listed / policy-only (n)",
             lambda r: " / ".join(str(r["groups"][k]["n"]) for k in ("bridge", "grant-listed", "policy-only"))),
         row("Median uptake share: bridge / grant-listed / policy-only",
             lambda r: " / ".join(f(r["groups"][k]["median_uptake"]) for k in ("bridge", "grant-listed", "policy-only"))),
         row("Median funding-side frequency: bridge / grant-listed / policy-only",
             lambda r: " / ".join(f(r["groups"][k]["median_grant_freq"]) for k in ("bridge", "grant-listed", "policy-only"))),
         row("**1** P(bridge > grant-listed) [95 % CI]",
             lambda r: f"**{f(r['s1_bridge_vs_grant_listed']['superiority'])}** {ci(r['s1_bridge_vs_grant_listed'].get('ci95'))}"),
         row("1: one-sided Mann–Whitney p", lambda r: f(r["s1_bridge_vs_grant_listed"]["p"])),
         row("**2** bridge vs all non-bridge, partial r on funding-side frequency [95 % CI]",
             lambda r: f"**{f(r['s2_bridge_vs_nonbridge_partial_on_grant_freq'].get('partial_r'))}** "
                       f"{ci(r['s2_bridge_vs_nonbridge_partial_on_grant_freq'].get('ci95'))}"),
         row("2: one-sided p", lambda r: f(r["s2_bridge_vs_nonbridge_partial_on_grant_freq"].get("p_one_sided"))),
         row("2: P(bridge > non-bridge) by funding-frequency tercile",
             lambda r: ", ".join(f(x) for x in r["s2_bridge_vs_nonbridge_partial_on_grant_freq"]["within_tercile_superiority"])),
         row("**3** bridge vs grant-listed, partial r on funding-side frequency [95 % CI]",
             lambda r: f"**{f(r['s3_bridge_vs_grant_listed_partial_on_grant_freq'].get('partial_r'))}** "
                       f"{ci(r['s3_bridge_vs_grant_listed_partial_on_grant_freq'].get('ci95'))}"),
         row("3: one-sided p", lambda r: f(r["s3_bridge_vs_grant_listed_partial_on_grant_freq"].get("p_one_sided"))),
         row("3: P(bridge > grant-listed) by funding-frequency tercile",
             lambda r: ", ".join(f(x) for x in r["s3_bridge_vs_grant_listed_partial_on_grant_freq"]["within_tercile_superiority"])),
         row("4 (descriptive) P(grant-listed > policy-only)", lambda r: f(r["s4_grant_listed_vs_policy_only_superiority"])),
         ]
    return "\n".join(L) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=Path("paper/data"))
    ap.add_argument("--results", type=Path, default=Path("paper/results"))
    ap.add_argument("--out", type=Path, default=Path("paper/results/exploratory"))
    args = ap.parse_args(argv)
    args.out.mkdir(parents=True, exist_ok=True)
    res = {}
    for arm in ("A1", "A2"):
        res[arm] = run_arm(arm, args.data, args.results)
        (args.out / f"sides-{arm}.json").write_text(json.dumps(res[arm], indent=1) + "\n")
    text = report(res)
    (args.out / "SIDES_CONTROL.md").write_text(text)
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
