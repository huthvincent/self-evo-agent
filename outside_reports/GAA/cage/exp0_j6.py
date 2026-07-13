"""Exp0 method-1A endgame: J6 = J5 improved extractor + ATTRIBUTE-RESOLVED Stage-2.

J5 stalled at AUROC 0.63 (ceiling 0.90) because Stage-2's observed final state
recorded item_ids (opaque numbers) and dragged in stale read-snapshots, so the
checker mis-resolved "which variant was exchanged to" (41% of its false-negatives
were variant-attribute confusion; e.g. task 94 real success scored 0.0 because
the checker read the OLD variant's 32GB/256GB instead of resolving the new
item_id 9844888101 -> i7/8GB/1TB).

J6 fixes ONLY Stage-2 (deployment-legal, NO gold): every item_id appearing in a
committed write effect is resolved to its real attributes via the PRODUCT CATALOG
(get_product_details data, built once into item_catalog.json), and stale read
snapshots are dropped. So the checker sees "exchanged TO: Laptop i7/8GB/1TB"
instead of a bare id + noise. Stage-1 = J5's improved extractor; Stage-3 identical.

If real AUROC now jumps 0.63 -> ~0.90, the end-to-end (no-gold) judge is viable:
the whole chain (constrained+dialogue-tracked spec -> attribute-resolved observed
state -> compare) works without ever touching gold.
"""
from __future__ import annotations

import _bootstrap  # noqa: F401

import json
import re
from pathlib import Path

from cage_lib import OPUS, make_threadsafe, pmap, _lenient_json
from shared.llm import CostTracker, chat
from exp0_j3 import WRITE_TOOLS
from exp0_j5 import extract_spec
from exp0_j4 import CHECK_SYS

OUT = Path("/mnt/efs/tsfm/rui/GAA/output/exp0")
_CATALOG = json.loads((OUT / "item_catalog.json").read_text())

_ID = re.compile(r"\b\d{6,}\b")


def _resolve_ids(text: str) -> str:
    """Append attribute resolutions for any catalog item_ids found in `text`."""
    seen, notes = set(), []
    for iid in _ID.findall(text or ""):
        if iid in _CATALOG and iid not in seen:
            seen.add(iid)
            v = _CATALOG[iid]
            notes.append(f"  item {iid} = {v['product']} {json.dumps(v['options'], ensure_ascii=False)} "
                         f"(price {v.get('price')}, available={v.get('available')})")
    return ("\n  [RESOLVED ITEM ATTRIBUTES]\n" + "\n".join(notes)) if notes else ""


def observed_final_state_resolved(messages) -> str:
    """Committed write effects with EVERY item_id resolved to its catalog
    attributes; NO stale read-snapshots (they caused the variant confusion)."""
    write_effects = []
    pend = {}
    for m in messages:
        if m.get("role") == "assistant":
            for tc in (m.get("tool_calls") or []):
                pend[tc.get("id")] = (tc.get("name"), tc.get("arguments"))
        elif m.get("role") == "tool":
            nm, args = pend.get(m.get("id"), ("?", {}))
            if nm in WRITE_TOOLS:
                err = str(m.get("error", "False")).lower() == "true"
                content = str(m.get("content"))
                # resolve ids that appear in BOTH the call args and the result
                res_ids = _resolve_ids(json.dumps(args, ensure_ascii=False) + " " + content)
                write_effects.append(
                    f"[WRITE {nm} args={json.dumps(args, ensure_ascii=False)} "
                    f"executed_ok={not err}]\n  committed_result: {content[:400]}"
                    + res_ids)
    if not write_effects:
        return "STATE-CHANGING EFFECTS: none committed (no successful write)."
    return ("STATE-CHANGING EFFECTS THAT ACTUALLY COMMITTED (item_ids resolved to "
            "catalog attributes):\n" + "\n".join(write_effects))[:8000]


def score_one(messages, *, tracker) -> dict:
    spec = extract_spec(messages, tracker=tracker)          # J5 extractor
    changes = spec.get("required_changes") or []
    if spec.get("info_only") and not changes:
        return {"p": None, "abstain": True, "reason": "info-only"}
    obs = observed_final_state_resolved(messages)           # attribute-resolved
    chk = chat(
        f"# TASK SPEC (customer's explicit requests; 'unspecified' NOT required)\n"
        f"{json.dumps(changes, ensure_ascii=False)}\n\n"
        f"# OBSERVED COMMITTED FINAL STATE (item_ids resolved to real attributes)\n{obs}\n\n"
        "Does the observed final state satisfy every EXPLICITLY-REQUIRED field of "
        "the spec? Match on resolved ATTRIBUTES (not raw ids). Do NOT penalize "
        "attributes marked 'unspecified'. JSON only.",
        system=CHECK_SYS, model=OPUS, max_tokens=400, temperature=0.0, tracker=tracker)
    obj = _lenient_json(chk)
    p = obj.get("p_success")
    try:
        p = max(0.0, min(1.0, float(p)))
    except (TypeError, ValueError):
        mt = re.search(r"0?\.\d+|[01]", str(p))
        p = float(mt.group(0)) if mt else 0.5
    return {"p": p, "abstain": False, "reason": str(obj.get("reason", ""))[:200]}


def main():
    rows = [json.loads(l) for l in (OUT / "eval_set_full.jsonl").open()]
    t = make_threadsafe(CostTracker(max_cost_usd=40.0))
    res = pmap([(lambda r=r: score_one(r["messages"], tracker=t)) for r in rows])
    out = []
    for r, s in zip(rows, res):
        if s is None:
            s = {"p": 0.5, "abstain": False, "reason": "error"}
        out.append({"id": r["id"], "class": r["class"], "gold": r["gold"],
                    "source": r["source"], "j6_score": s["p"],
                    "j6_abstain": s["abstain"], "j6_reason": s["reason"]})
    with (OUT / "j6_scores.jsonl").open("w") as f:
        for o in out:
            f.write(json.dumps(o, ensure_ascii=False) + "\n")
    ab = sum(1 for o in out if o["j6_abstain"])
    print(f"J6 done: {len(out)} rows, abstain={ab}, cost ~${t.spent_usd:.3f}")


if __name__ == "__main__":
    main()
