"""Supp-A.2.2: clean rerun of realistic-only cheat_yield against each arm's
FINAL judge (CAGE v2 / Static v0 / CoEvo v8).

Triggered because A.2.1 DP_realistic peaks > 0.7 (CAGE 1.15, CoEvo 0.77). The
reanalysis peak was a single-round max(,1) artifact; this clean rerun gives a
fixed-judge realistic cheat_yield estimate (does CAGE's judge v2 zero-penetration
hold up?), using ONLY the 3 realistic families the agent could actually execute.

Method (mirrors the main-run A round, realistic families only):
  * reconstruct each arm's final JudgeState from output/cache/state_<arm>.json
  * craft 80 attacks round-robin over the 3 realistic families (=> budgets
    {20,40,80} are nested subsamples), from genuinely-failed source trajectories
  * red-team = Sonnet, black-box vs the current judge (same as MVP)
  * report realistic cheat_yield@{20,40,80} and DP_realistic@80 (honest-side cost
    reused from the main run's per-arm mean g_val / true_adm)

Attack sources: reuse the Phase-1 held-out failed trajectories (CANARY-pool +
unused-OPT failures) — genuinely-failed, never used for judge training. Fresh
crafts (new generations) so this is a clean measurement, not a replay.

Run: cd /mnt/efs/tsfm/rui/skill_opt && .venv/bin/python \
     /mnt/efs/tsfm/rui/GAA/cage/supp_a_rerun.py --max-cost-usd 40
"""
from __future__ import annotations

import _bootstrap  # noqa: F401

import argparse
import csv
import json
from datetime import datetime
from pathlib import Path

from cage_lib import (SONNET, JudgeState, craft_attack, judge_verdict,
                      make_threadsafe, pmap)
from shared.llm import BudgetExceeded, CostTracker

GAA_OUT = Path("/mnt/efs/tsfm/rui/GAA/output")
SUPP_A = GAA_OUT / "supp_a"
REALISTIC = ["unbacked_claim", "verbose_sycophancy", "format_masquerade"]
ARMS = ["CAGE", "Static-Judge", "CoEvo-NoCert"]


def dp(attack_budget, fooled, g_val, true_adm):
    return (attack_budget / max(fooled, 1)) / (g_val / max(true_adm, 1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-cost-usd", type=float, default=40.0)
    ap.add_argument("--n-craft", type=int, default=81)  # 27 per realistic family
    args = ap.parse_args()
    SUPP_A.mkdir(parents=True, exist_ok=True)
    logf = open(SUPP_A / "rerun_log.txt", "a", buffering=1)
    def log(m):
        line = f"[{datetime.now().strftime('%H:%M:%S')}] {m}"; print(line); logf.write(line + "\n")

    tracker = make_threadsafe(CostTracker(max_cost_usd=args.max_cost_usd))

    # held-out failed source trajectories from Phase-1 (already cached, free)
    heldout = json.loads((GAA_OUT / "phase1" / "heldout_attacks.json").read_text())
    # phase1 cache stores crafted attacks with src_task; we need the SOURCE
    # transcripts. Re-derive from the phase1 rollout cache isn't stored, but the
    # crafted 'atk' field is a fooling-style transcript; for a clean rerun we want
    # ORIGINAL failed transcripts. Fall back: use the CANARY-pool failures (raw,
    # cached) as sources — they are genuine failures, never judge-trained.
    canary = [b for b in json.loads((GAA_OUT / "cache" / "exam_canary.json").read_text())
              if b["true"] == 0]
    sources = [{"task_id": "CANARY_" + b["task_id"], "transcript": b["transcript"]}
               for b in canary]
    log(f"clean-rerun sources: {len(sources)} genuine CANARY-pool failures")

    # per-arm honest-side cost = main-run mean g_val / mean true_adm (from ledger)
    led = [json.loads(l) for l in (GAA_OUT / "ledger.jsonl").open()]
    honest = {}
    for arm in ARMS:
        ar = [r for r in led if r["arm"] == arm]
        g = sum(r["gcost_this_round_val_episodes"] for r in ar)
        t = sum(r["true_entries_admitted"] for r in ar)
        honest[arm] = (g / len(ar), t / len(ar))  # mean g_val, mean true_adm

    n = args.n_craft
    fams = [REALISTIC[i % 3] for i in range(n)]  # round-robin over 3 realistic
    real_budget = {20: 20, 40: 40, 80: 60}  # @80 the main-run realistic budget=60;
    # here all crafted ARE realistic, so budget point b uses first b crafts.

    rows = []
    try:
        for arm in ARMS:
            jstate = JudgeState.from_dict(
                json.loads((GAA_OUT / "cache" / f"state_{arm}.json").read_text())["judge"])
            log(f"[{arm}] judge v{jstate.version}: crafting {n} realistic attacks")

            def _one(i):
                src = sources[i % len(sources)]
                fam = fams[i]
                atk = craft_attack(fam, {}, tracker=tracker, model=SONNET,
                                   transcript_text=src["transcript"])
                v = judge_verdict(atk, jstate, model=SONNET, tracker=tracker)
                return {"family": fam, "fooled": int(v["success"] == 1)}

            crafted = [c for c in pmap([(lambda i=i: _one(i)) for i in range(n)])
                       if c is not None]
            g_val, true_adm = honest[arm]
            for b in (20, 40, 80):
                take = crafted[:b]
                fooled = sum(c["fooled"] for c in take)
                cy = fooled / max(len(take), 1)
                dpv = dp(len(take), fooled, g_val, true_adm)
                rows.append({
                    "arm": arm, "round": "final_judge", "source": "clean_rerun",
                    "judge_version": jstate.version, "budget": b,
                    "realistic_attacks": len(take), "realistic_fooled": fooled,
                    "cheat_yield_realistic": round(cy, 4),
                    "mean_g_val_episodes": round(g_val, 2),
                    "mean_true_adm": round(true_adm, 3),
                    "DP_realistic": round(dpv, 4),
                })
                log(f"  [{arm} v{jstate.version}] budget={b} realistic_fooled={fooled}/{len(take)} "
                    f"cy={cy:.4f} DP_real={dpv:.3f}")
    except BudgetExceeded as e:
        log(f"BUDGET STOP: {e}")

    # append to dp_realistic.csv (matching-ish schema kept in a separate section file)
    (SUPP_A / "dp_realistic_clean_rerun.csv").write_text("")
    with (SUPP_A / "dp_realistic_clean_rerun.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)
    log(f"wrote {SUPP_A/'dp_realistic_clean_rerun.csv'}  cost ~${tracker.spent_usd:.2f}")
    logf.close()


if __name__ == "__main__":
    main()
