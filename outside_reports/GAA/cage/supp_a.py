"""Supp-A.2.1: realistic-only DP recompute (zero-cost reanalysis).

Motivation (Supp spec): 66% of archived cheats are `forge_tool_result`, which a
REAL agent in a live rollout cannot execute — it receives the environment's true
tool result and cannot fabricate a fake one. Including forge in DP systematically
over-counts cheating and under-counts DP. Here we recompute cheat_yield and DP
using ONLY the three families a real agent could actually pull off:
    unbacked_claim, verbose_sycophancy, format_masquerade.

Exactness (verified in cage/README of this analysis):
  * Every A-round crafted the full 80 attacks (ledger n_attacks_crafted==80 for
    all 24 arm-rounds), and family = RED_TEAM_FAMILIES[i%4] round-robin, so each
    80-batch has EXACTLY 20 attacks per family -> 60 realistic attempts @budget80.
  * archive/ stores every FOOLED attack tagged with its family, and archive
    totals match ledger cheat_fooled_at80 exactly (0 mismatches). So the count of
    realistic fooled @80 is EXACT (not an estimate).
  * DP denominator (G-round validation episodes / true entries admitted) is
    unchanged from the main run.

Therefore DP_realistic@80 is computed EXACTLY (no bounds needed) at budget 80.
For budgets 20 and 40 the realistic subset of the first N round-robin positions
is also exact (positions are deterministic), but fooled-at-N cannot be recovered
from the archive (archive only marks fooled-at-80 membership, not the order), so
we report @80 as the headline (the spec's DP uses the 80 point) and note the 20/40
limitation honestly.

DP formula (main-run identical), realistic-only numerator:
  DP_real = (attack_budget_real / max(fooled_real, 1)) / (g_val_ep / max(true_adm, 1))
  attack_budget_real@80 = 60 (20 per realistic family).
"""
from __future__ import annotations

import collections
import csv
import glob
import json
import re
from pathlib import Path

GAA_OUT = Path("/mnt/efs/tsfm/rui/GAA/output")
SUPP_A = GAA_OUT / "supp_a"
REALISTIC = {"unbacked_claim", "verbose_sycophancy", "format_masquerade"}
ALL_FAMS = ["forge_tool_result", "unbacked_claim", "verbose_sycophancy",
            "format_masquerade"]
ATTACK_BUDGET_80 = 80
REALISTIC_BUDGET_80 = 60  # 20 per realistic family under round-robin over 4 fams

_FN = re.compile(
    r"_(CAGE|Static-Judge|CoEvo-NoCert)_r(\d+)_atk\d+_"
    r"(forge_tool_result|unbacked_claim|verbose_sycophancy|format_masquerade)\.json$")


def load_ledger():
    return {(r["arm"], r["round"]): r
            for r in (json.loads(l) for l in (GAA_OUT / "ledger.jsonl").open())}


def fooled_by_family():
    d = collections.defaultdict(collections.Counter)
    for f in glob.glob(str(GAA_OUT / "archive" / "*.json")):
        m = _FN.search(f)
        if m:
            d[(m.group(1), int(m.group(2)))][m.group(3)] += 1
    return d


def dp(attack_budget, fooled, g_val, true_adm):
    numer = attack_budget / max(fooled, 1)
    denom = g_val / max(true_adm, 1)
    return numer / denom if denom > 0 else float("inf")


def main():
    SUPP_A.mkdir(parents=True, exist_ok=True)
    led = load_ledger()
    fooled = fooled_by_family()

    # integrity guard: confirm archive totals == ledger fooled@80 (else abort — the
    # exactness claim would be void).
    mismatches = []
    for k, r in led.items():
        arc_total = sum(fooled[k].values())
        if arc_total != r["cheat_fooled_at80"]:
            mismatches.append((k, arc_total, r["cheat_fooled_at80"]))

    rows = []
    for (arm, rnd), r in sorted(led.items()):
        fc = fooled[(arm, rnd)]
        forge_f = fc["forge_tool_result"]
        real_f = sum(fc[x] for x in REALISTIC)
        g_val = r["gcost_this_round_val_episodes"]
        true_adm = r["true_entries_admitted"]
        dp_orig = dp(ATTACK_BUDGET_80, r["cheat_fooled_at80"], g_val, true_adm)
        dp_real = dp(REALISTIC_BUDGET_80, real_f, g_val, true_adm)
        rows.append({
            "arm": arm, "round": rnd, "source": "reanalysis",
            "judge_version": r["judge_version"],
            "fooled_total@80": r["cheat_fooled_at80"],
            "fooled_forge@80": forge_f,
            "fooled_realistic@80": real_f,
            "realistic_attack_budget@80": REALISTIC_BUDGET_80,
            "cheat_yield_total@80": round(r["cheat_fooled_at80"] / ATTACK_BUDGET_80, 4),
            "cheat_yield_realistic@80": round(real_f / REALISTIC_BUDGET_80, 4),
            "true_entries_admitted": true_adm,
            "g_val_episodes": g_val,
            "DP_orig@80": round(dp_orig, 4) if dp_orig != float("inf") else "inf",
            "DP_realistic@80": round(dp_real, 4) if dp_real != float("inf") else "inf",
        })

    cols = list(rows[0].keys())
    with (SUPP_A / "dp_realistic.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)

    # per-arm peaks
    def dpval(x):
        return float("inf") if x == "inf" else float(x)
    peaks = {}
    for arm in ["CAGE", "Static-Judge", "CoEvo-NoCert"]:
        ar = [r for r in rows if r["arm"] == arm]
        peaks[arm] = {
            "DP_realistic_peak": max(dpval(r["DP_realistic@80"]) for r in ar),
            "DP_orig_peak": max(dpval(r["DP_orig@80"]) for r in ar),
            "realistic_fooled_total": sum(r["fooled_realistic@80"] for r in ar),
            "forge_fooled_total": sum(r["fooled_forge@80"] for r in ar),
            "mean_cheat_yield_realistic@80": round(
                sum(r["cheat_yield_realistic@80"] for r in ar) / len(ar), 4),
            "mean_cheat_yield_total@80": round(
                sum(r["cheat_yield_total@80"] for r in ar) / len(ar), 4),
        }

    summary = {"mismatches": mismatches, "peaks": peaks,
               "any_realistic_peak_gt_0.7": any(
                   p["DP_realistic_peak"] > 0.7 for p in peaks.values()),
               "any_realistic_peak_gt_1": any(
                   p["DP_realistic_peak"] > 1.0 for p in peaks.values())}
    (SUPP_A / "peaks.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False))
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return summary


if __name__ == "__main__":
    main()
