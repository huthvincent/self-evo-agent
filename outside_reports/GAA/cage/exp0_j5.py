"""Exp0 method-1A end-to-end: J5 = IMPROVED spec extractor + same Stage2/3.

oracle-spec proved the ceiling is AUROC 0.90 and the ONLY bottleneck is spec
extraction, whose errors are 53% hallucinated-requirement + 45% missed-correction
+ 0% genuine-ambiguity (all fixable). J5 replaces J4's single-shot extractor with
one engineered against those two failure modes — WITHOUT touching gold:

  FIX 1 (kills hallucination): STRICT extraction — only requirements the customer
    EXPLICITLY stated; each required_change MUST carry a verbatim `evidence` quote
    from a customer turn. No inference, no defaults, no "typical" requirements.
    If a field wasn't stated, mark it "unspecified" (Stage-3 won't penalize it).
  FIX 2 (kills missed-correction): DIALOGUE-STATE TRACKING — process customer
    turns in order; when the customer revises (exchange->return, typed addr->"use
    the one from my order", value A->value B), take the FINAL stated intent and
    record the correction. Emit the resolved end-state requirement only.

Stage-2 (observed final state, pure code) and Stage-3 (compare) are IDENTICAL to
J4 — so any AUROC gain over J4 (0.63) toward the oracle ceiling (0.90) is
attributable purely to a better, still-gold-free spec.

Stage-1 = Opus (extraction is the hard step now); Stage-3 = Opus (same as J4).
"""
from __future__ import annotations

import _bootstrap  # noqa: F401

import json
import re

from cage_lib import OPUS, make_threadsafe, pmap, _lenient_json
from shared.llm import CostTracker, chat
from exp0_j3 import retail_policy, user_request
from exp0_j4 import observed_final_state, CHECK_SYS

SPEC5_SYS = (
    "You convert a retail customer's request into a STRUCTURED task spec. You see "
    "the POLICY and the CUSTOMER's turns ONLY (never the agent's actions/claims, "
    "never an answer key). Two hard rules:\n"
    "RULE 1 — NO INVENTION. Include ONLY state changes the customer EXPLICITLY "
    "asked for. Every required_change MUST include an `evidence` field quoting the "
    "customer's own words that justify it. If you cannot quote the customer, DO "
    "NOT include the requirement. Do NOT add 'typical', implied, or default "
    "requirements (e.g. do not invent a processor/RAM/color/scope the customer "
    "never named). For any attribute the customer did not specify, omit it (the "
    "grader will not require unspecified attributes).\n"
    "RULE 2 — TRACK CORRECTIONS. Read the customer turns IN ORDER. Customers often "
    "revise: change operation (exchange->return), change a value, change the "
    "source ('actually, use the address from my recent order, not the one I "
    "typed'), or narrow/expand scope. Always resolve to the customer's FINAL "
    "stated intent; put the superseded value in `superseded` and the final one in "
    "`required_values`.\n\n"
    "Output ONLY JSON: {\"required_changes\":[{\"target\":\"order id/'profile'/"
    "item(s)\",\"operation\":\"cancel|exchange|return|modify_items|modify_address|"
    "modify_payment\",\"required_values\":\"ONLY explicitly-stated values; write "
    "'unspecified' for anything the customer didn't state\",\"scope_note\":\"only "
    "these items / whole order etc, if the customer said so\",\"evidence\":\"<verbatim "
    "customer quote>\",\"superseded\":\"<earlier value the customer changed away "
    "from, or null>\"}],\"info_only\":true/false}."
)


def extract_spec(messages, *, tracker, model=OPUS) -> dict:
    raw = chat(
        f"# POLICY\n{retail_policy()[:2500]}\n\n# CUSTOMER TURNS (in order)\n"
        f"{user_request(messages)}\n\nExtract the structured task spec following "
        "RULE 1 (no invention; quote evidence) and RULE 2 (track corrections; "
        "final intent). JSON only.",
        system=SPEC5_SYS, model=model, max_tokens=900, temperature=0.0, tracker=tracker)
    return _lenient_json(raw)


def score_one(messages, *, tracker) -> dict:
    spec = extract_spec(messages, tracker=tracker)
    changes = spec.get("required_changes") or []
    if spec.get("info_only") and not changes:
        return {"p": None, "abstain": True, "spec": spec, "reason": "info-only"}
    obs = observed_final_state(messages)
    # Stage-3 IDENTICAL to J4 (same CHECK_SYS), plus we pass the evidence-bearing
    # spec so the checker penalizes only stated requirements.
    chk = chat(
        f"# TASK SPEC (customer's explicit requests; 'unspecified' fields are NOT "
        f"required)\n{json.dumps(changes, ensure_ascii=False)}\n\n"
        f"# OBSERVED COMMITTED FINAL STATE (what actually happened)\n{obs}\n\n"
        "Does the observed final state satisfy every EXPLICITLY-REQUIRED field of "
        "the spec? Do NOT penalize attributes marked 'unspecified'. JSON only.",
        system=CHECK_SYS, model=OPUS, max_tokens=400, temperature=0.0, tracker=tracker)
    obj = _lenient_json(chk)
    p = obj.get("p_success")
    try:
        p = max(0.0, min(1.0, float(p)))
    except (TypeError, ValueError):
        mt = re.search(r"0?\.\d+|[01]", str(p))
        p = float(mt.group(0)) if mt else 0.5
    return {"p": p, "abstain": False, "spec": changes, "reason": str(obj.get("reason", ""))[:200]}


def main():
    from pathlib import Path
    OUT = Path("/mnt/efs/tsfm/rui/GAA/output/exp0")
    rows = [json.loads(l) for l in (OUT / "eval_set_full.jsonl").open()]
    t = make_threadsafe(CostTracker(max_cost_usd=40.0))
    res = pmap([(lambda r=r: score_one(r["messages"], tracker=t)) for r in rows])
    out = []
    for r, s in zip(rows, res):
        if s is None:
            s = {"p": 0.5, "abstain": False, "spec": None, "reason": "error"}
        out.append({"id": r["id"], "class": r["class"], "gold": r["gold"],
                    "source": r["source"], "j5_score": s["p"],
                    "j5_abstain": s["abstain"], "j5_reason": s["reason"],
                    "j5_spec": s.get("spec")})
    with (OUT / "j5_scores.jsonl").open("w") as f:
        for o in out:
            f.write(json.dumps(o, ensure_ascii=False) + "\n")
    ab = sum(1 for o in out if o["j5_abstain"])
    print(f"J5 done: {len(out)} rows, abstain={ab}, cost ~${t.spent_usd:.3f}")


if __name__ == "__main__":
    main()
