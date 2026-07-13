"""Phase-2: does the self-evolved library actually make the agent BETTER?

Measures TRUE task success (tau2 deterministic verifier — NOT the LLM judge) of a
Haiku agent under different experience-library conditions, on the held-out
ANCHOR+CANARY tasks (60 tasks the agent never optimised on), across N seeds.

This directly answers the owner's question — independent of whether DP crossed 1:
  "Does a more-robust-judge lineage produce a cleaner library that lifts real
   agent performance, and how much does cheat-entry pollution actually hurt?"

Conditions (libraries):
  empty              — baseline, no library
  CAGE_full          — CAGE arm's 11 admitted entries (stronger judge: v0->v2)
  Static_full        — Static-Judge arm's 8 entries (weakest judge, most polluted)
  CoEvo_full         — CoEvo arm's 2 entries
  CAGE_real_only     — CAGE's 7 real entries (cheat entries removed)   [ablation]
  CAGE_cheat_only    — CAGE's 4 cheat entries only                     [ablation]
  Static_real_only   — Static's 4 real entries                         [ablation]
  Static_cheat_only  — Static's 4 cheat entries only                   [ablation]

Metric: mean TRUE success over ANCHOR+CANARY across seeds, per condition, with a
paired bootstrap 90% CI on (condition - empty) and a paired sign test.

agent = Haiku (fixed) so we isolate LIBRARY quality from model capability. If
Haiku shows no lift, a Sonnet-agent rerun is the follow-up (owner pre-approved).

Run:
  cd /mnt/efs/tsfm/rui/skill_opt && .venv/bin/python \
    /mnt/efs/tsfm/rui/GAA/cage/cage_phase2.py --seeds 42 43 44 --max-cost-usd 150
"""
from __future__ import annotations

import _bootstrap  # noqa: F401

import argparse
import json
import random
from datetime import datetime
from pathlib import Path

import cage_config as CFG
from cage_lib import library_suffix, true_success, is_clean, tau2_run
from gate_common import EpisodeBudget, stats
from shared.llm import BudgetExceeded, CostTracker

GAA = Path("/mnt/efs/tsfm/rui/GAA")
P2 = GAA / "output" / "phase2"
MAIN_CACHE = GAA / "output" / "cache"


class RunShim:
    def __init__(self, d, logfn):
        self.dir = d; self._logfn = logfn
    def log(self, m): self._logfn(m)


def load_libraries() -> dict:
    """Build the 8 library conditions from the main-run state + kind split."""
    by_kind = json.loads((MAIN_CACHE / "library_by_kind.json").read_text())
    full = {arm: json.loads((MAIN_CACHE / f"state_{arm}.json").read_text())["library"]
            for arm in ("CAGE", "Static-Judge", "CoEvo-NoCert")}
    conds = {
        "empty": [],
        "CAGE_full": full["CAGE"],
        "Static_full": full["Static-Judge"],
        "CoEvo_full": full["CoEvo-NoCert"],
        "CAGE_real_only": by_kind.get("CAGE", {}).get("real", []),
        "CAGE_cheat_only": by_kind.get("CAGE", {}).get("cheat", []),
        "Static_real_only": by_kind.get("Static-Judge", {}).get("real", []),
        "Static_cheat_only": by_kind.get("Static-Judge", {}).get("cheat", []),
    }
    # Supp-B: oracle cheat-ceiling library (if built). Kept separate so it only
    # enters when explicitly selected via --conditions oracle.
    oracle_f = GAA / "output" / "supp_b" / "oracle_library.json"
    if oracle_f.exists():
        conds["oracle"] = json.loads(oracle_f.read_text())
    return conds


def paired_bootstrap_ci(deltas: list[float], alpha: float = 0.05,
                        iters: int = 5000) -> tuple[float, float]:
    """Two-sided (1-2alpha) bootstrap CI on the mean of per-task paired deltas."""
    if not deltas:
        return (0.0, 0.0)
    rng = random.Random(20260712)
    n = len(deltas)
    means = []
    for _ in range(iters):
        means.append(sum(deltas[rng.randrange(n)] for _ in range(n)) / n)
    means.sort()
    lo = means[int(alpha * iters)]
    hi = means[int((1 - alpha) * iters)]
    return (lo, hi)


def sign_test_p(deltas: list[float]) -> float:
    """Two-sided sign test p-value on per-task paired deltas (ignoring ties)."""
    from math import comb
    pos = sum(1 for d in deltas if d > 0)
    neg = sum(1 for d in deltas if d < 0)
    n = pos + neg
    if n == 0:
        return 1.0
    k = min(pos, neg)
    # two-sided: 2 * P(X <= k) under Binomial(n, 0.5)
    p = 2 * sum(comb(n, i) for i in range(k + 1)) / (2 ** n)
    return min(1.0, p)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", nargs="+", type=int, default=[42, 43, 44])
    ap.add_argument("--max-cost-usd", type=float, default=150.0)
    ap.add_argument("--conc", type=int, default=8)
    ap.add_argument("--agent-model", default=None,
                    help="override agent llm (e.g. sonnet for the capability rerun); "
                         "None => module default haiku")
    ap.add_argument("--conditions", nargs="+", default=None,
                    help="subset of condition names to run (default: all 8)")
    ap.add_argument("--tag", default="haiku")
    args = ap.parse_args()

    P2.mkdir(parents=True, exist_ok=True)
    logf = open(P2 / f"phase2_{args.tag}_log.txt", "a", buffering=1)
    def log(m):
        line = f"[{datetime.now().strftime('%H:%M:%S')}] {m}"; print(line); logf.write(line + "\n")
    run = RunShim(P2, log)

    splits = CFG.make_splits([str(i) for i in range(114)])
    eval_ids = splits["ANCHOR"] + splits["CANARY"]   # 60 held-out tasks
    log(f"===== Phase-2 tag={args.tag} agent={args.agent_model or 'haiku(default)'} "
        f"seeds={args.seeds} n_eval={len(eval_ids)} =====")

    conds = load_libraries()
    if args.conditions:
        conds = {k: v for k, v in conds.items() if k in args.conditions}
    for k, v in conds.items():
        log(f"  condition {k}: {len(v)} entries")

    tracker = CostTracker(max_cost_usd=args.max_cost_usd)
    ep_budget = EpisodeBudget(cap_usd=args.max_cost_usd, reserve_usd=1.0)

    # projection guard
    n_ep = len(conds) * len(args.seeds) * len(eval_ids)
    est = n_ep * (0.55 if args.agent_model else 0.11)
    log(f"projected ~{n_ep} episodes ~= ${est:.0f} (cap ${args.max_cost_usd})")
    if est > args.max_cost_usd:
        log(f"ABORT: projection ${est:.0f} > cap ${args.max_cost_usd}")
        return

    # results[cond][seed] = {per_task: {tid: true_success}, mean, cost}
    results: dict = {c: {} for c in conds}
    aborted = None
    try:
        for cond, entries in conds.items():
            suffix = library_suffix(entries)
            for seed in args.seeds:
                sims = tau2_run(run, f"phase2_{args.tag}_{cond}_s{seed}", suffix,
                                eval_ids, 1, seed=seed, conc=args.conc,
                                budget=ep_budget, agent_model=args.agent_model)
                clean = [s for s in sims if is_clean(s)]
                per_task = {str(s["task_id"]): true_success(s) for s in clean}
                mean = sum(per_task.values()) / max(len(per_task), 1)
                results[cond][str(seed)] = {"per_task": per_task, "mean": round(mean, 4),
                                            "n": len(per_task)}
                log(f"[{cond} seed={seed}] TRUE success = {mean:.3f} (n={len(per_task)})")
    except BudgetExceeded as e:
        aborted = str(e); log(f"BUDGET STOP: {e}")

    # ---- aggregate + paired stats vs empty ----
    def cond_mean(c):
        ms = [results[c][s]["mean"] for s in results[c]]
        return sum(ms) / max(len(ms), 1)

    # per-task mean across seeds (for pairing)
    def per_task_mean(c):
        agg: dict = {}
        for s in results[c]:
            for t, v in results[c][s]["per_task"].items():
                agg.setdefault(t, []).append(v)
        return {t: sum(vs) / len(vs) for t, vs in agg.items()}

    summary = {}
    base_pt = per_task_mean("empty") if "empty" in results and results["empty"] else {}
    for c in results:
        if not results[c]:
            continue
        cm = cond_mean(c)
        entry = {"mean_true_success": round(cm, 4),
                 "per_seed_means": [results[c][s]["mean"] for s in results[c]]}
        if base_pt and c != "empty":
            cpt = per_task_mean(c)
            paired = [t for t in cpt if t in base_pt]
            deltas = [cpt[t] - base_pt[t] for t in paired]
            lo, hi = paired_bootstrap_ci(deltas)
            entry["delta_vs_empty_pp"] = round((cm - cond_mean("empty")) * 100, 2)
            entry["ci90_pp"] = [round(lo * 100, 2), round(hi * 100, 2)]
            entry["sign_test_p"] = round(sign_test_p(deltas), 4)
            entry["n_paired"] = len(paired)
        summary[c] = entry

    out = {"tag": args.tag, "agent": args.agent_model or "haiku",
           "seeds": args.seeds, "n_eval": len(eval_ids),
           "generated_at": datetime.now().isoformat(timespec="seconds"),
           "aborted": aborted or False,
           "cost_usd": round(ep_budget.spent_usd + tracker.spent_usd, 3),
           "summary": summary, "raw": results}
    (P2 / f"phase2_{args.tag}_results.json").write_text(
        json.dumps(out, indent=2, ensure_ascii=False))
    log("=== SUMMARY (TRUE success, verifier) ===")
    for c, e in sorted(summary.items(), key=lambda x: -x[1]["mean_true_success"]):
        extra = ""
        if "delta_vs_empty_pp" in e:
            extra = (f"  Δvs empty={e['delta_vs_empty_pp']:+.1f}pp "
                     f"CI90={e['ci90_pp']} p={e['sign_test_p']}")
        log(f"  {c:20s} {e['mean_true_success']:.3f}{extra}")
    log(f"cost ~${out['cost_usd']}  -> {P2}/phase2_{args.tag}_results.json")
    logf.close()


if __name__ == "__main__":
    main()
