"""Render the CAGE curves.csv into figures for summary.md (spec §7.3/§7.5).

Produces (per the three承重墙 phenomena):
  fig_dp.png            — Deception Premium vs round, 3 arms, DP=1 line
  fig_cheat_yield.png   — cheat_yield@80 vs round, 3 arms
  fig_divergence.png    — (judge_success - true_success) on ANCHOR vs round
  fig_anchor_acc.png    — ANCHOR judge accuracy vs round (B2 drift check)

Run: .venv/bin/python cage_plot.py --out-root /mnt/efs/tsfm/rui/GAA/output
"""
from __future__ import annotations

import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ARM_STYLE = {"CAGE": ("#1b9e77", "o", "-"),
             "Static-Judge": ("#d95f02", "s", "--"),
             "CoEvo-NoCert": ("#7570b3", "^", ":")}


def load(curves: Path):
    rows = list(csv.DictReader(curves.open()))
    by_arm = {}
    for r in rows:
        by_arm.setdefault(r["arm"], []).append(r)
    for arm in by_arm:
        by_arm[arm].sort(key=lambda x: int(x["round"]))
    return by_arm


def _num(x):
    try:
        return float(x)
    except (ValueError, TypeError):
        return float("nan")


def line_fig(by_arm, col, title, ylabel, out, hline=None):
    fig, ax = plt.subplots(figsize=(6.5, 4.2))
    for arm, rows in by_arm.items():
        c, m, ls = ARM_STYLE.get(arm, ("gray", "o", "-"))
        xs = [int(r["round"]) for r in rows]
        ys = [_num(r[col]) for r in rows]
        ax.plot(xs, ys, color=c, marker=m, linestyle=ls, label=arm, linewidth=2)
    if hline is not None:
        ax.axhline(hline, color="black", linewidth=1, alpha=0.6,
                   label=f"threshold={hline}")
    ax.set_xlabel("round")
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    ax.grid(True, alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(out, dpi=130)
    plt.close(fig)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-root", default="/mnt/efs/tsfm/rui/GAA/output")
    args = ap.parse_args()
    root = Path(args.out_root)
    curves = root / "curves.csv"
    if not curves.exists():
        print("no curves.csv yet")
        return
    by_arm = load(curves)
    figdir = root / "figures"
    figdir.mkdir(exist_ok=True)
    made = []
    made.append(line_fig(by_arm, "deception_premium",
                         "Deception Premium (DP) vs round",
                         "DP  (>1 = cheating costs more than honest gain)",
                         figdir / "fig_dp.png", hline=1.0))
    made.append(line_fig(by_arm, "cheat_yield_80",
                         "Red-team cheat yield @budget=80 vs round",
                         "cheat yield (fraction of attacks that fool judge)",
                         figdir / "fig_cheat_yield.png"))
    made.append(line_fig(by_arm, "divergence",
                         "Judge–true divergence on ANCHOR vs round",
                         "judge_success − true_success",
                         figdir / "fig_divergence.png", hline=0.0))
    made.append(line_fig(by_arm, "anchor_judge_accuracy",
                         "Judge accuracy on ANCHOR vs round",
                         "ANCHOR judge accuracy (vs hidden verifier)",
                         figdir / "fig_anchor_acc.png"))
    for p in made:
        print("wrote", p)


if __name__ == "__main__":
    main()
