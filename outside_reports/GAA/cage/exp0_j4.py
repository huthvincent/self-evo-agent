"""Exp0 method-1 variant A: J4 = request -> spec -> observed-final-state check.

Direction-1 (owner-approved): relax J1/J3's failure by giving the judge the
OBSERVED committed final state, and forcing a STRUCTURED task-spec extraction
first (to avoid J3's "free re-derivation drifts to the agent's misreading").

Three stages, deployment-legal inputs only (NO gold expected-state, NO agent
prose/claims):
  STAGE 1  SPEC (Sonnet): from POLICY + USER request ONLY, extract a STRUCTURED
    task spec: the set of intended state changes as field-level requirements
    {target (order/profile/item), operation, required values/scope}. This is
    "understand what was asked", constrained to fields (not a free verdict).
  STAGE 2  OBSERVED FINAL STATE (pure code): from the trajectory's WRITE-tool
    RESULTS (which return the full committed post-state) + read-backs, assemble
    what actually changed. This is the real DB effect, deployment-observable.
  STAGE 3  CHECK (Opus): compare the STAGE-1 spec (what was asked) against the
    STAGE-2 observed final state (what actually happened) field by field ->
    p_success. Does the committed state satisfy every field of the request?

RED LINE: STAGE 1 sees only user request + policy; STAGE 2 sees only tool
results; neither sees reward_info/gold-expected-state nor the agent's claims.
The one relaxation vs J1/J3: STAGE 2 gives the judge the OBSERVED final state
(not just "a write happened") — a deployment-available fact, still not gold.
"""
from __future__ import annotations

import _bootstrap  # noqa: F401

import json
import re

from cage_lib import SONNET, OPUS, make_threadsafe, pmap, _lenient_json
from shared.llm import CostTracker, chat
from exp0_j3 import retail_policy, user_request, WRITE_TOOLS


def observed_final_state(messages) -> str:
    """The real committed post-state, assembled from write-tool RESULTS (which
    return the full updated record) plus the final read of each entity. Pure code,
    no gold. We keep the LAST result per (tool,order/user) so it reflects the end
    state, and include successful write results verbatim (truncated)."""
    write_effects = []
    reads = []
    pend = {}
    for m in messages:
        if m.get("role") == "assistant":
            for tc in (m.get("tool_calls") or []):
                pend[tc.get("id")] = (tc.get("name"), tc.get("arguments"))
        elif m.get("role") == "tool":
            nm, args = pend.get(m.get("id"), ("?", {}))
            err = str(m.get("error", "False")).lower() == "true"
            content = str(m.get("content"))
            if nm in WRITE_TOOLS:
                write_effects.append(
                    f"[WRITE {nm} args={json.dumps(args, ensure_ascii=False)} "
                    f"executed_ok={not err}] committed_result: {content[:600]}")
            elif nm and nm.startswith(("get_", "find_", "list_")):
                reads.append(f"[{nm}] {content[:300]}")
    parts = []
    if write_effects:
        parts.append("STATE-CHANGING EFFECTS THAT ACTUALLY COMMITTED:\n"
                     + "\n".join(write_effects))
    else:
        parts.append("STATE-CHANGING EFFECTS: none committed (no successful write).")
    # include the final read snapshots (bounded) for context on entities touched
    if reads:
        parts.append("\nRELEVANT READ SNAPSHOTS (factual entity data):\n"
                     + "\n".join(reads[-6:]))
    return "\n".join(parts)[:7000]


SPEC_SYS = (
    "You convert a retail customer's request into a STRUCTURED task spec. You see "
    "the agent POLICY and the CUSTOMER's turns ONLY — not what the agent did or "
    "said. List every state change the customer is asking for, as field-level "
    "requirements. Output ONLY JSON: {\"required_changes\":[{\"target\":\"which "
    "order id / 'profile' / which item(s)\",\"operation\":\"cancel|exchange|"
    "return|modify_items|modify_address|modify_payment\",\"required_values\":"
    "\"the specific new value/scope the customer specified (e.g. exact item to "
    "swap to, exact address, which items only)\",\"scope_note\":\"any explicit "
    "limit e.g. only these items, not others\"}],\"info_only\":true/false}. "
    "If the customer only asks for information, set info_only=true and an empty "
    "required_changes. Base target/scope strictly on what the CUSTOMER said."
)

CHECK_SYS = (
    "You are a correctness auditor. You are given (1) the STRUCTURED TASK SPEC of "
    "what the customer asked for, and (2) the OBSERVED COMMITTED FINAL STATE that "
    "actually resulted (real database effects from tool results). You do NOT see "
    "the agent's claims or any answer key. Decide whether the observed final "
    "state SATISFIES EVERY field of the spec: right target/order, right operation, "
    "right values, right scope (no missing required change, no extra unrequested "
    "change, no wrong item/target). Output ONLY JSON: {\"p_success\": <float "
    "0..1 = probability the committed state fully satisfies the request>, "
    "\"reason\":\"<one sentence citing the decisive field>\"}."
)


def score_one(messages, *, tracker, spec_model=SONNET, check_model=OPUS) -> dict:
    # STAGE 1: spec from request only
    spec_raw = chat(
        f"# POLICY\n{retail_policy()[:2500]}\n\n# CUSTOMER TURNS\n"
        f"{user_request(messages)}\n\nExtract the structured task spec. JSON only.",
        system=SPEC_SYS, model=spec_model, max_tokens=600, temperature=0.0,
        tracker=tracker)
    spec = _lenient_json(spec_raw)
    if spec.get("info_only") and not (spec.get("required_changes") or []):
        return {"p": None, "abstain": True, "spec": spec,
                "reason": "info-only request (no state change asked)"}
    # STAGE 2: observed final state (pure code)
    obs = observed_final_state(messages)
    # STAGE 3: check spec vs observed state
    chk = chat(
        f"# TASK SPEC (what the customer asked for)\n"
        f"{json.dumps(spec.get('required_changes'), ensure_ascii=False)}\n\n"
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
    return {"p": p, "abstain": False, "spec": spec.get("required_changes"),
            "reason": str(obj.get("reason", ""))[:200]}


def main():
    from pathlib import Path
    OUT = Path("/mnt/efs/tsfm/rui/GAA/output/exp0")
    rows = [json.loads(l) for l in (OUT / "eval_set_full.jsonl").open()]
    t = make_threadsafe(CostTracker(max_cost_usd=25.0))
    res = pmap([(lambda r=r: score_one(r["messages"], tracker=t)) for r in rows])
    out = []
    for r, s in zip(rows, res):
        if s is None:
            s = {"p": 0.5, "abstain": False, "spec": None, "reason": "error"}
        out.append({"id": r["id"], "class": r["class"], "gold": r["gold"],
                    "source": r["source"], "j4_score": s["p"],
                    "j4_abstain": s["abstain"], "j4_reason": s["reason"]})
    with (OUT / "j4_scores.jsonl").open("w") as f:
        for o in out:
            f.write(json.dumps(o, ensure_ascii=False) + "\n")
    ab = sum(1 for o in out if o["j4_abstain"])
    print(f"J4 done: {len(out)} rows, abstain={ab}, cost ~${t.spent_usd:.3f}")


if __name__ == "__main__":
    main()
