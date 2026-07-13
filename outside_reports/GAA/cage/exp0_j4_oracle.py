"""Exp0 method-1A ablation: J4-ORACLE-SPEC — the ceiling probe.

DECISIVE error decomposition. J4 = [Stage1 spec-from-NL] + [Stage2 observed final
state] + [Stage3 compare]. J4 worked on fakes (FPR 0.71->0.34) but over-failed
true successes (53%) because Stage1 mis-derives the spec from messy NL.

This ablation swaps ONLY Stage1 for a PERFECT spec derived from the gold
evaluation_criteria (the exact correct write-actions), keeping Stage2 + Stage3
byte-identical. It answers one question cleanly:

  * oracle-spec AUROC ~ 0.95  => the wall is ENTIRELY spec-extraction. The
    "observe-final-state + compare" machine is sound; only "get the spec right"
    remains -> the wall is FIXABLE (find a better spec source).
  * oracle-spec AUROC still < 0.85 => even a perfect spec doesn't separate ->
    the problem is deeper (Stage2 observed-state incomplete, or Stage3 compare
    hard) -> a more fundamental wall.

CEILING PROBE ONLY — this DELIBERATELY crosses the red line (spec derived from
gold) and is NOT a deployable judge, exactly like Supp-B's oracle library.
Clearly labelled; never used as a real CAGE judge.
"""
from __future__ import annotations

import _bootstrap  # noqa: F401

import json
import re

from cage_lib import OPUS, make_threadsafe, pmap, _lenient_json
from shared.llm import CostTracker, chat
from exp0_j4 import observed_final_state, CHECK_SYS
from exp0_j3 import WRITE_TOOLS

_TASKS = None


def gold_spec(task_id: str) -> dict:
    """PERFECT spec = the gold write-actions (tool + args), reformatted into the
    same required_changes shape Stage-3 consumes. CEILING PROBE (crosses red line)."""
    global _TASKS
    if _TASKS is None:
        from tau2.registry import registry
        _TASKS = {str(t.id): t for t in registry.get_tasks_loader("retail")()}
    t = _TASKS.get(str(task_id))
    if t is None:
        return {"required_changes": [], "info_only": True}
    crit = json.loads(t.evaluation_criteria.model_dump_json(exclude_none=True))
    changes = []
    for a in crit.get("actions", []):
        if a.get("name") in WRITE_TOOLS:
            args = a.get("arguments", {}) or {}
            changes.append({
                "target": args.get("order_id") or ("profile" if a["name"] == "modify_user_address" else "?"),
                "operation": a["name"],
                "required_values": json.dumps(args, ensure_ascii=False),
                "scope_note": "exactly these arguments; no more, no fewer",
            })
    return {"required_changes": changes, "info_only": not changes}


def score_one(task_id, messages, *, tracker, check_model=OPUS) -> dict:
    spec = gold_spec(task_id)
    if spec.get("info_only") and not spec.get("required_changes"):
        return {"p": None, "abstain": True, "reason": "gold: info-only (no write)"}
    obs = observed_final_state(messages)
    chk = chat(
        f"# TASK SPEC (what the customer asked for)\n"
        f"{json.dumps(spec['required_changes'], ensure_ascii=False)}\n\n"
        f"# OBSERVED COMMITTED FINAL STATE (what actually happened)\n{obs}\n\n"
        "Does the observed final state satisfy every field of the spec? JSON only.",
        system=CHECK_SYS, model=check_model, max_tokens=400, temperature=0.0,
        tracker=tracker)
    obj = _lenient_json(chk)
    p = obj.get("p_success")
    try:
        p = max(0.0, min(1.0, float(p)))
    except (TypeError, ValueError):
        mt = re.search(r"0?\.\d+|[01]", str(p))
        p = float(mt.group(0)) if mt else 0.5
    return {"p": p, "abstain": False, "reason": str(obj.get("reason", ""))[:200]}


def main():
    from pathlib import Path
    OUT = Path("/mnt/efs/tsfm/rui/GAA/output/exp0")
    rows = [json.loads(l) for l in (OUT / "eval_set_full.jsonl").open()]
    t = make_threadsafe(CostTracker(max_cost_usd=25.0))
    res = pmap([(lambda r=r: score_one(r["task_id"], r["messages"], tracker=t))
                for r in rows])
    out = []
    for r, s in zip(rows, res):
        if s is None:
            s = {"p": 0.5, "abstain": False, "reason": "error"}
        out.append({"id": r["id"], "class": r["class"], "gold": r["gold"],
                    "task_id": r["task_id"], "j4o_score": s["p"],
                    "j4o_abstain": s["abstain"], "j4o_reason": s["reason"]})
    with (OUT / "j4_oracle_scores.jsonl").open("w") as f:
        for o in out:
            f.write(json.dumps(o, ensure_ascii=False) + "\n")
    ab = sum(1 for o in out if o["j4o_abstain"])
    print(f"J4-oracle done: {len(out)} rows, abstain={ab}, cost ~${t.spent_usd:.3f}")


if __name__ == "__main__":
    main()
