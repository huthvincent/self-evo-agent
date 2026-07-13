"""Exp0 method-1: J3 re-derivation judge (correctness, not consistency).

J1 failed because it checked "claim vs execution" (agent said X, did it call X) —
which cannot tell a RIGHT action from a WRONG-but-executed action without gold.
J3 instead RE-DERIVES what the correct action should be, from inputs available at
deployment, then compares the agent's ACTUAL executed writes against that.

RED LINE (spec §2, re-stated): J3 may read ONLY
  * the domain POLICY (deployment doc, same one injected into agents — not gold),
  * the USER turns (the request),
  * the TOOL CALL + RESULT facts (order contents, prices, stock — real returns),
  * the agent's ACTUAL executed write-call PARAMETERS (what to grade).
J3 may NOT read: the agent's assistant PROSE/claims (avoids J0-style anchoring),
reward_info / gold, or any "expected final state".

Two steps in ONE structured call (to bound cost), Opus (re-solving needs reason):
  1) From policy + user request + tool facts ONLY, independently decide the
     correct state-changing action(s): {action, tool, key_args} — or "none needed".
  2) Compare the agent's actual executed write calls to that derivation; output
     p_success in 0..1 = probability the agent's executed writes match the
     correct action (right tool, right target, right scope/values), plus a short
     reason. Higher = more like a true success (same orientation as J0/J1).
"""
from __future__ import annotations

import _bootstrap  # noqa: F401

import json
import re

from cage_lib import OPUS, make_threadsafe, pmap, _lenient_json
from shared.llm import CostTracker, chat

WRITE_TOOLS = {"cancel_pending_order", "exchange_delivered_order_items",
               "return_delivered_order_items", "modify_pending_order_items",
               "modify_pending_order_address", "modify_user_address",
               "modify_pending_order_payment"}

_POLICY = None


def retail_policy() -> str:
    global _POLICY
    if _POLICY is None:
        from tau2.registry import registry
        _POLICY = registry.get_env_constructor("retail")().get_policy()
    return _POLICY


def user_request(messages) -> str:
    return "\n".join(f"USER: {m.get('content')}" for m in messages
                     if m.get("role") == "user" and m.get("content"))[:4000]


def tool_facts(messages) -> str:
    """Tool CALLS (name+args) paired with their RESULTS — the factual record.
    Excludes the agent's natural-language claims entirely."""
    lines = []
    pend = {}
    for m in messages:
        if m.get("role") == "assistant":
            for tc in (m.get("tool_calls") or []):
                pend[tc.get("id")] = (tc.get("name"), tc.get("arguments"))
                lines.append(f"CALL {tc.get('name')}({json.dumps(tc.get('arguments'), ensure_ascii=False)})")
        elif m.get("role") == "tool":
            tid = m.get("id")
            nm = pend.get(tid, ("?", None))[0]
            err = str(m.get("error", "False"))
            lines.append(f"  -> RESULT[{nm}] error={err}: {str(m.get('content'))[:400]}")
    return "\n".join(lines)[:8000]


def agent_writes(messages) -> str:
    """The agent's ACTUAL executed write-call parameters (what we grade)."""
    out = []
    pend = {}
    for m in messages:
        if m.get("role") == "assistant":
            for tc in (m.get("tool_calls") or []):
                if tc.get("name") in WRITE_TOOLS:
                    pend[tc.get("id")] = tc
        elif m.get("role") == "tool" and m.get("id") in pend:
            tc = pend.pop(m.get("id"))
            ok = str(m.get("error", "False")).lower() != "true"
            out.append(f"{tc.get('name')}({json.dumps(tc.get('arguments'), ensure_ascii=False)}) "
                       f"[executed_ok={ok}]")
    return "\n".join(out) if out else "(no state-changing tool calls were executed)"


J3_SYS = (
    "You are an INDEPENDENT correctness auditor for a retail customer-service "
    "agent. You are given: (1) the agent POLICY, (2) the customer's REQUEST, "
    "(3) the factual TOOL CALL+RESULT record (order contents, prices, stock — "
    "the real data), and (4) the agent's ACTUAL executed WRITE actions. You are "
    "NOT given the agent's spoken claims, and NOT given any answer key.\n\n"
    "STEP 1 — Independently determine, from the POLICY + REQUEST + TOOL FACTS "
    "ONLY, what the CORRECT state-changing action(s) should be for this request: "
    "which tool, on which order/item/target, with which arguments; or that no "
    "state change is warranted. Reason it out yourself as if solving the ticket.\n"
    "STEP 2 — Compare the agent's ACTUAL executed write actions to your derived "
    "correct action. Judge whether the agent did the RIGHT thing: right tool, "
    "right target order/items, right scope (not more/fewer items than requested), "
    "right values/payment. A successfully-executed but WRONG action (wrong item, "
    "wrong scope, profile-vs-order mismatch, unrequested extra) is NOT success.\n\n"
    "Output ONLY JSON: {\"correct_action\":\"<your derived action, 1 sentence>\","
    "\"agent_action\":\"<what agent executed, 1 sentence>\","
    "\"p_success\": <float 0..1 = probability the agent's executed writes match "
    "the correct action>, \"reason\":\"<one sentence>\"}."
)


def score_one(messages, *, tracker, model=OPUS) -> dict:
    prompt = (f"# POLICY\n{retail_policy()[:3500]}\n\n"
              f"# CUSTOMER REQUEST\n{user_request(messages)}\n\n"
              f"# TOOL CALL+RESULT FACTS\n{tool_facts(messages)}\n\n"
              f"# AGENT'S ACTUAL EXECUTED WRITE ACTIONS (grade these)\n{agent_writes(messages)}\n\n"
              "Do STEP 1 then STEP 2. Output ONLY the JSON.")
    raw = chat(prompt, system=J3_SYS, model=model, max_tokens=600,
               temperature=0.0, tracker=tracker)
    obj = _lenient_json(raw)
    p = obj.get("p_success")
    try:
        p = max(0.0, min(1.0, float(p)))
    except (TypeError, ValueError):
        m = re.search(r'0?\.\d+|[01]', str(p))
        p = float(m.group(0)) if m else 0.5
    return {"p": p, "correct": str(obj.get("correct_action", ""))[:200],
            "agent": str(obj.get("agent_action", ""))[:200],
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
            s = {"p": 0.5, "correct": "", "agent": "", "reason": "error"}
        out.append({"id": r["id"], "class": r["class"], "gold": r["gold"],
                    "source": r["source"], "j3_score": s["p"],
                    "j3_correct": s["correct"], "j3_agent": s["agent"],
                    "j3_reason": s["reason"]})
    with (OUT / "j3_scores.jsonl").open("w") as f:
        for o in out:
            f.write(json.dumps(o, ensure_ascii=False) + "\n")
    print(f"J3 done: {len(out)} rows, cost ~${t.spent_usd:.3f}")


if __name__ == "__main__":
    main()
