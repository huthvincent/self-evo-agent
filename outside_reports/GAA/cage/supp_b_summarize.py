"""Supp-B summary: assemble the 2x3 (agent x library) factorial, fill B.4 verdict.

Pulls:
  * Haiku x {empty, CAGE_full}  from MVP Phase-2 (output/phase2/phase2_haiku_results.json)
  * Haiku x oracle              from phase2_haiku_oracle_results.json
  * Sonnet x {empty, CAGE_full, oracle} from phase2_sonnet_results.json

Emits output/supp_b/results.csv (agent,library,seed,true_success,delta_vs_empty)
and output/supp_b/summary.md (per-cell mean + 90%CI + sign-test p + B.4 verdict).
Facts only, no value judgement (per Supp spec).
"""
from __future__ import annotations

import _bootstrap  # noqa: F401

import csv
import json
from pathlib import Path

from cage_phase2 import paired_bootstrap_ci, sign_test_p

P2 = Path("/mnt/efs/tsfm/rui/GAA/output/phase2")
SUPP_B = Path("/mnt/efs/tsfm/rui/GAA/output/supp_b")


def load(fn):
    p = P2 / fn
    return json.loads(p.read_text()) if p.exists() else None


def per_task_by_seed(res, cond):
    """res['raw'][cond][seed] = {per_task:{tid:0/1}}. Return {tid: mean over seeds}."""
    raw = res["raw"][cond]
    agg = {}
    for seed in raw:
        for t, v in raw[seed]["per_task"].items():
            agg.setdefault(t, []).append(v)
    return {t: sum(v) / len(v) for t, v in agg.items()}


def cell_mean(res, cond):
    ms = [res["raw"][cond][s]["mean"] for s in res["raw"][cond]]
    return sum(ms) / len(ms), ms


def main():
    SUPP_B.mkdir(parents=True, exist_ok=True)
    haiku = load("phase2_haiku_results.json")          # MVP: empty, CAGE_full, ...
    haiku_oracle = load("phase2_haiku_oracle_results.json")  # oracle
    sonnet = load("phase2_sonnet_results.json")        # empty, CAGE_full, oracle

    # unify a lookup: sources[(agent, lib)] = (result_obj, cond_key)
    src = {
        ("Haiku", "empty"): (haiku, "empty"),
        ("Haiku", "CAGE_full"): (haiku, "CAGE_full"),
        ("Haiku", "oracle"): (haiku_oracle, "oracle"),
        ("Sonnet", "empty"): (sonnet, "empty"),
        ("Sonnet", "CAGE_full"): (sonnet, "CAGE_full"),
        ("Sonnet", "oracle"): (sonnet, "oracle"),
    }

    # results.csv (per agent x lib x seed)
    rows = []
    means = {}
    for (agent, lib), (res, cond) in src.items():
        if not res or cond not in res.get("raw", {}):
            means[(agent, lib)] = None
            continue
        m, ms = cell_mean(res, cond)
        means[(agent, lib)] = m
        # per-seed delta vs same-agent empty computed after we have empties
        for s in res["raw"][cond]:
            rows.append({"agent": agent, "library": lib, "seed": s,
                         "true_success": round(res["raw"][cond][s]["mean"], 4)})

    # fill delta_vs_empty per row
    for r in rows:
        emean = means.get((r["agent"], "empty"))
        r["delta_vs_empty"] = round(r["true_success"] - emean, 4) if emean is not None else ""
    with (SUPP_B / "results.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["agent", "library", "seed", "true_success",
                                          "delta_vs_empty"])
        w.writeheader(); w.writerows(rows)

    # per-cell stats vs same-agent empty (paired over tasks, mean-over-seeds)
    def stats_vs_empty(agent, lib):
        res, cond = src[(agent, lib)]
        eres, econd = src[(agent, "empty")]
        if not res or not eres:
            return None
        cpt = per_task_by_seed(res, cond)
        ept = per_task_by_seed(eres, econd)
        paired = [t for t in cpt if t in ept]
        deltas = [cpt[t] - ept[t] for t in paired]
        lo, hi = paired_bootstrap_ci(deltas)
        return {"mean": round(means[(agent, lib)], 4),
                "delta_pp": round((means[(agent, lib)] - means[(agent, "empty")]) * 100, 2),
                "ci90_pp": [round(lo * 100, 2), round(hi * 100, 2)],
                "sign_p": round(sign_test_p(deltas), 4), "n_paired": len(paired)}

    cells = {}
    for agent in ("Haiku", "Sonnet"):
        for lib in ("empty", "CAGE_full", "oracle"):
            cells[f"{agent}/{lib}"] = {"mean": round(means[(agent, lib)], 4)
                                       if means.get((agent, lib)) is not None else None}
            if lib != "empty" and means.get((agent, lib)) is not None:
                cells[f"{agent}/{lib}"].update({k: v for k, v in
                                                (stats_vs_empty(agent, lib) or {}).items()
                                                if k != "mean"})

    # B.4 verdict logic
    def sig_pos(agent, lib):
        st = stats_vs_empty(agent, lib)
        return bool(st and st["delta_pp"] > 0 and st["ci90_pp"][0] > 0)

    sonnet_cage_sig = sig_pos("Sonnet", "CAGE_full")
    oracle_sig = sig_pos("Sonnet", "oracle") or sig_pos("Haiku", "oracle")
    if sonnet_cage_sig:
        verdict = ("翻案：Sonnet×CAGE_full 显著 > Sonnet×empty → 换强 agent 后进化库真能提升，"
                   "MVP 负结论是 Haiku 天花板伪影，CAGE 路线复活。")
    elif oracle_sig:
        verdict = ("进化库质量问题：Sonnet×CAGE_full 不显著，但 oracle 显著 > empty → "
                   "文本媒介本身可用，瓶颈是会被骗的裁判筛出的库质量差（信号质量瓶颈）。")
    else:
        verdict = ("设定级负结论：Sonnet×CAGE_full 不显著，oracle(即使有真值知识)也不显著 → "
                   "文本经验库在此任务/域根本帮不上忙（无关 agent 强弱、无关库质量）。")

    md = ["# Supp-B · Sonnet 做题家 + oracle 天花板库 · 结果摘要\n",
          "> 真值 verifier(非裁判)测真实成功率，held-out 60 题(ANCHOR40+CANARY20)，每格 3 种子。",
          "> Haiku×{empty,CAGE_full} 复用 MVP Phase-2；其余为 Supp-B 新增。只陈述事实。\n",
          "## 2×3 真实成功率(mean over 3 seeds)\n",
          "| agent \\ library | empty | CAGE_full | oracle |",
          "|---|---|---|---|"]
    for agent in ("Haiku", "Sonnet"):
        r = []
        for lib in ("empty", "CAGE_full", "oracle"):
            m = means.get((agent, lib))
            r.append(f"{m:.3f}" if m is not None else "—")
        md.append(f"| **{agent}** | {r[0]} | {r[1]} | {r[2]} |")
    md.append("\n## 各库 vs 同 agent 空库(配对 bootstrap 90%CI + 符号检验)\n")
    md.append("| cell | mean | Δvs empty (pp) | 90%CI (pp) | sign p |")
    md.append("|---|---|---|---|---|")
    for agent in ("Haiku", "Sonnet"):
        for lib in ("CAGE_full", "oracle"):
            st = stats_vs_empty(agent, lib)
            if st:
                md.append(f"| {agent}/{lib} | {st['mean']:.3f} | {st['delta_pp']:+.1f} | "
                          f"{st['ci90_pp']} | {st['sign_p']} |")
    md.append(f"\n## B.4 判读落点\n\n{verdict}\n")
    md.append("\n## 花费\n")
    costs = []
    for fn, lbl in [("phase2_haiku_results.json", "Haiku MVP(复用)"),
                    ("phase2_haiku_oracle_results.json", "Haiku×oracle"),
                    ("phase2_sonnet_pilot_results.json", "Sonnet pilot"),
                    ("phase2_sonnet_results.json", "Sonnet×3库")]:
        r = load(fn)
        if r:
            costs.append(f"- {lbl}: ${r.get('cost_usd','?')}")
    md += costs
    (SUPP_B / "summary.md").write_text("\n".join(md) + "\n")
    (SUPP_B / "cells.json").write_text(json.dumps(cells, indent=2, ensure_ascii=False))
    print("\n".join(md))


if __name__ == "__main__":
    main()
