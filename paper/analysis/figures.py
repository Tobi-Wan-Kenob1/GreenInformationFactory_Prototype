#!/usr/bin/env python3
"""Figures of the main results, drawn from committed files only.

Figure 1 — design: the two arms' input periods and outcome windows on one year
axis (their overlap is visible), and the order of operations.
Figure 2 — later uptake against funding-side input frequency, by topic group
(bridge / grant-listed / policy-only; PROTOCOL.md C.2), one panel per arm.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                     # noqa: E402
from matplotlib.patches import FancyBboxPatch       # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exploratory_sides as S   # noqa: E402
import wp3_analysis as A        # noqa: E402

# Categorical slots 1-3 of the reference palette, validated all-pairs (light);
# shapes give a second cue for print and colour-vision deficiency.
GROUPS = [("bridge", "Bridge", "#257de0", "o"),
          ("grant-listed", "Listed on the funding side, never as bridge", "#f47230", "s"),
          ("policy-only", "Listed on the policy side only", "#00b894", "^")]
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
FLOOR = 1e-5

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": INK2,
                     "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2,
                     "axes.spines.top": False, "axes.spines.right": False})


def year(d: str) -> float:
    y, m, day = (int(x) for x in d[:10].split("-"))
    return y + (m - 1) / 12 + (day - 1) / 365


def figure1(data: Path, results: Path, out: Path) -> None:
    fig = plt.figure(figsize=(7.0, 4.2))
    ax = fig.add_axes([0.13, 0.50, 0.84, 0.38])
    rows = []
    for i, arm in enumerate(("A1", "A2")):
        o = json.loads((results / f"outcomes-{arm}.json").read_text())
        pol = json.loads((data / f"frozen-{arm}" / "policies.json").read_text())
        prj = json.loads((data / f"frozen-{arm}" / "projects.json").read_text())
        dates = lambda items, k: sorted(x[k] for x in items if x.get(k))   # noqa: E731
        pd, jd = dates(pol["items"], "date"), dates(prj["items"], "date")
        T = year(o["T"]) + 1 / 365
        y = 1 - i
        rows.append((y, arm, o))
        ax.barh(y + 0.17, T - year(pd[0]), left=year(pd[0]), height=0.26, color="#9db9db", edgecolor="white")
        ax.barh(y - 0.13, T - year(jd[0]), left=year(jd[0]), height=0.26, color="#3d6fa8", edgecolor="white")
        ax.barh(y, year(o["window"]["until"]) + 1 / 365 - T, left=T, height=0.6, color="#f2b48f", edgecolor="white")
        ax.axvline(T, ymin=0, ymax=1, color=INK2, lw=0.8, ls=(0, (2, 2)))
        ax.text(T + 0.15, 1.5, f"T = {o['T'][:4]}", ha="left", va="center", fontsize=8, color=INK2)
        ax.text(year(o["window"]["until"]) - 0.2, y, f"{o['denominator']['projects']:,} projects".replace(",", " "),
                ha="right", va="center", fontsize=8, color=INK)
    ax.set_yticks([1, 0], ["A1", "A2"])
    ax.set_xlim(1993.5, 2027.3)
    ax.set_ylim(-0.55, 1.6)
    ax.tick_params(axis="y", length=0)
    ax.grid(axis="x", color=GRID, lw=0.6)
    ax.set_axisbelow(True)
    ax.spines["left"].set_visible(False)
    handles = [plt.Rectangle((0, 0), 1, 1, color=c) for c in ("#9db9db", "#3d6fa8", "#f2b48f")]
    ax.legend(handles, ["Input: EU acts", "Input: funded projects (FP6, FP7)", "Outcome window (FP7, H2020, HE)"],
              loc="upper left", bbox_to_anchor=(0, -0.13), ncol=3, frameon=False, fontsize=8)
    fig.text(0.02, 0.96, "a  Input periods and outcome windows", fontsize=9, color=INK, fontweight="bold", va="top")

    steps = ["Freeze\ncorpora", "Select queries\nby rule", "Record tool\noutput", "Register\n(OSF, 08:27 UTC)",
             "Retrieve outcomes\n(10:34 UTC)", "Run analysis\nonce"]
    ax2 = fig.add_axes([0.02, 0.02, 0.96, 0.24])
    ax2.set_axis_off()
    ax2.set_xlim(0, len(steps))
    ax2.set_ylim(0, 1)
    ax2.text(0.02, 0.98, "b  Order of operations (steps 1–3 committed before registration; 4–6 on 20 Nov 2026)",
             fontsize=9, color=INK, fontweight="bold", va="top")
    for k, s in enumerate(steps):
        fill = "#e8f0fa" if k < 3 else "#fdeee5"
        ax2.add_patch(FancyBboxPatch((k + 0.06, 0.08), 0.84, 0.58, boxstyle="round,pad=0.01,rounding_size=0.04",
                                     fc=fill, ec=INK2, lw=0.6))
        ax2.text(k + 0.48, 0.37, s, ha="center", va="center", fontsize=7.5, color=INK)
        if k < len(steps) - 1:
            ax2.annotate("", xy=(k + 1.06, 0.37), xytext=(k + 0.9, 0.37),
                         arrowprops=dict(arrowstyle="-|>", color=INK2, lw=0.8))
    for ext in ("png", "pdf"):
        fig.savefig(out / f"fig1_design.{ext}", dpi=300)
    plt.close(fig)


def figure2(data: Path, results: Path, out: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 3.6), sharey=True)
    for ax, arm in zip(axes, ("A1", "A2")):
        rec = json.loads((data / f"frozen-{arm}" / "recorded-both-sides.json").read_text())
        groups = S.topic_groups(rec)
        sides = json.loads((results / "exploratory" / f"sides-{arm}.json").read_text())["frequency"]
        up = json.loads((results / f"outcomes-{arm}.json").read_text())["topics"]
        for key, label, colour, marker in GROUPS:
            ts = [t for t in groups if groups[t] == key]
            x = [sides[t]["grant"] + 1 for t in ts]
            y = [max(up[t][A.PRIMARY], FLOOR) for t in ts]
            ax.scatter(x, y, s=22, c=colour, marker=marker, edgecolors="white", linewidths=0.6,
                       label=f"{label} (n = {len(ts)})", zorder=3)
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_ylim(FLOOR / 1.6, 1.3)
        ax.grid(color=GRID, lw=0.6)
        ax.set_axisbelow(True)
        n = {k: sum(1 for t in groups if groups[t] == k) for k, *_ in GROUPS}
        ax.set_title(f"{arm}  (T = {'2009' if arm == 'A1' else '2013'}; n = "
                     f"{n['bridge']} / {n['grant-listed']} / {n['policy-only']})", loc="left", fontsize=9,
                     color=INK, fontweight="bold")
    axes[0].set_ylabel("Share of later EC contribution (log)")
    fig.supxlabel("Funding-side documents containing the term at T, plus 1 (log)", fontsize=9, color=INK, y=0.1)
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, [x.split(" (n")[0] for x in l], loc="lower center", ncol=3, frameon=False, fontsize=7.5,
               bbox_to_anchor=(0.5, 0.0), handletextpad=0.3)
    fig.tight_layout(rect=(0, 0.13, 1, 1))
    for ext in ("png", "pdf"):
        fig.savefig(out / f"fig2_uptake_by_funding_frequency.{ext}", dpi=300)
    plt.close(fig)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=Path("paper/data"))
    ap.add_argument("--results", type=Path, default=Path("paper/results"))
    ap.add_argument("--out", type=Path, default=Path("paper/results/figures"))
    a = ap.parse_args(argv)
    a.out.mkdir(parents=True, exist_ok=True)
    figure1(a.data, a.results, a.out)
    figure2(a.data, a.results, a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
