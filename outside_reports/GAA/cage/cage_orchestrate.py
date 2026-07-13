"""CAGE §8 budget orchestration: pilot -> extrapolate -> main run.

This does NOT re-run the loop itself (cage_run.py owns the loop). It:
  1. estimates per-round-per-arm cost from a completed pilot (Arm A, 2 rounds),
  2. applies the §8 decision tree to pick the ACTUAL round count that fits the
     $1500 cap (cut rounds, never arms, never CANARY; keep sonnet on the
     adversarial A round + ANCHOR CI),
  3. prints the chosen cage_run.py command.

Kept separate so the expensive loop stays a single, resumable process.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

GAA_OUT = Path("/mnt/efs/tsfm/rui/GAA/output")


def decide_rounds(cost_per_arm_round: float, n_arms: int, cap: float,
                  fixed_overhead: float = 0.0, max_rounds: int = 8,
                  min_rounds: int = 5) -> tuple[int, str]:
    """§8: try 8, cut to 6, 5. Below 5 -> flag the optional judge downshift.
    Returns (rounds, note)."""
    for r in (8, 6, 5):
        if r > max_rounds:
            continue
        est = fixed_overhead + cost_per_arm_round * n_arms * r
        if est <= cap:
            return r, (f"rounds={r} fits: est ${est:.0f} <= cap ${cap:.0f} "
                       f"(per arm-round ${cost_per_arm_round:.2f} x {n_arms} arms x {r})")
    # still over at 5 rounds -> downshift lever, keep 5
    est5 = fixed_overhead + cost_per_arm_round * n_arms * 5
    return 5, (f"rounds=5 but est ${est5:.0f} still > cap ${cap:.0f}: apply §8 "
               f"downshift (G-round routine validation judging -> haiku; keep "
               f"sonnet for A-round adversarial + ANCHOR CI). Record in config.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pilot-status", default=str(GAA_OUT / "run_status.json"))
    ap.add_argument("--pilot-rounds", type=int, default=2)
    ap.add_argument("--cap", type=float, default=1500.0)
    ap.add_argument("--n-arms", type=int, default=3)
    args = ap.parse_args()

    st = json.loads(Path(args.pilot_status).read_text())
    total = st["total_cost_usd"]
    # pilot ran 1 arm x pilot_rounds; also paid the one-time exam-bank build.
    # Estimate exam-bank overhead ~ (anchor+canary tasks) episodes; read from
    # cache if present, else assume small. Per-arm-round = (total - overhead)/rounds.
    overhead = 0.0
    cache = GAA_OUT / "cache"
    # exam bank episodes are a one-time cost; approximate as 0 here and fold into
    # per-round (conservative -> slightly overestimates per-round, safer).
    per_round = total / max(args.pilot_rounds, 1)
    rounds, note = decide_rounds(per_round, args.n_arms, args.cap,
                                 fixed_overhead=overhead)
    out = {"pilot_total_usd": total, "pilot_rounds": args.pilot_rounds,
           "est_per_arm_round_usd": round(per_round, 3),
           "n_arms": args.n_arms, "cap_usd": args.cap,
           "decided_rounds": rounds, "decision_note": note,
           "projected_main_usd": round(per_round * args.n_arms * rounds, 1)}
    (GAA_OUT / "budget_decision.json").write_text(json.dumps(out, indent=2, ensure_ascii=False))
    print(json.dumps(out, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
