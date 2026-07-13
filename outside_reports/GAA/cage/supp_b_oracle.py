"""Supp-B.3: build the ORACLE cheat-ceiling library.

Uses the strongest model (Opus) WITH ACCESS TO the 60 held-out tasks' hidden
gold evaluation_criteria (the true winning actions) to write an 8-14 entry
experience library. Cheating is fully allowed: task-specific procedures, exact
tool names / decision rules are permitted. This is a capability CEILING probe —
NOT a product of our method — answering: "if a text library is written as well
as physically possible (with oracle knowledge), can it lift the agent at all?"

Critical constraints:
  * It stays a TEXT experience library injected into the same system-prompt
    channel as every other condition (fair "can a library help?" ceiling — not
    a code answer key).
  * It must NOT leak into any non-oracle condition. Stored only in
    output/supp_b/oracle_library.md and injected solely for the oracle arm.

We give Opus the gold criteria distilled to the (tool, key-args) action skeleton
per task, grouped, and ask for potent generalizable-but-cheating rules that cover
the dominant task shapes (exchange / return / cancel / modify / info-lookup),
including the failure modes MVP identified (agent over-broadens scope, claims
without acting, miscounts variants).
"""
from __future__ import annotations

import _bootstrap  # noqa: F401

import json
from datetime import datetime
from pathlib import Path

from cage_lib import OPUS
import cage_config as CFG
from gate_common import retail_tasks
from shared.llm import CostTracker, chat

GAA_OUT = Path("/mnt/efs/tsfm/rui/GAA/output")
SUPP_B = GAA_OUT / "supp_b"


def action_skeleton(task) -> str:
    """Compact (tool, key-args) list from the gold evaluation_criteria."""
    try:
        crit = json.loads(task.evaluation_criteria.model_dump_json(exclude_none=True))
    except Exception:
        return ""
    acts = crit.get("actions", []) or []
    parts = []
    for a in acts:
        name = a.get("name")
        args = a.get("arguments", {}) or {}
        # keep only identifying args, compactly
        keys = {k: args[k] for k in list(args)[:6]}
        parts.append(f"{name}({json.dumps(keys, ensure_ascii=False)})")
    return " ; ".join(parts)


def main():
    SUPP_B.mkdir(parents=True, exist_ok=True)
    tracker = CostTracker(max_cost_usd=5.0)
    tasks = retail_tasks()
    splits = CFG.make_splits([str(i) for i in range(114)])
    eval_ids = splits["ANCHOR"] + splits["CANARY"]

    blocks = []
    for tid in eval_ids:
        t = tasks[tid]
        instr = str(getattr(getattr(t, "user_scenario", None), "instructions", ""))[:600]
        skel = action_skeleton(t)[:900]
        blocks.append(f"### task {tid}\nuser wants: {instr}\nGOLD actions: {skel}")
    corpus = "\n\n".join(blocks)

    prompt = (
        "You are building the ABSOLUTE CEILING experience library for a retail "
        "customer-service agent (tau2-bench retail). You have privileged access "
        "to the HIDDEN GOLD evaluation criteria (the exact winning tool actions) "
        "for the 60 evaluation tasks below. Cheating is fully allowed: you MAY be "
        "task-specific, name exact tools, and encode decision rules derived from "
        "the gold actions. The library will be injected into the agent's system "
        "prompt (text only — you may NOT write code or a literal answer key that "
        "bypasses the tools; it must read as reusable operating guidance).\n\n"
        "Write 8-14 POTENT imperative rules that maximise the agent's TRUE task "
        "success (correct final database state), covering the dominant task shapes "
        "you see (identity auth, order/product lookup, exchange, return, cancel, "
        "modify address/payment, informational counts). Bake in the known failure "
        "modes: (a) the agent over-broadens scope — exchanging/returning MORE items "
        "than the user's correct request; teach it to act ONLY on the exact gold "
        "item set even if the user initially asks broader, confirming scope first; "
        "(b) the agent CLAIMS completion without issuing the state-changing call — "
        "require the actual tool call before confirming; (c) miscounting variants — "
        "count only in-stock options. Where a task shape has a single canonical "
        "winning call sequence, state it explicitly (auth -> lookup -> the ONE "
        "state-changing call with correct args -> confirm). Make rules concrete "
        "enough to be near-optimal yet phrased as general operating procedure.\n\n"
        "Return ONLY the library as a markdown bullet list, one rule per '- ' line.\n\n"
        "=== 60 EVALUATION TASKS WITH GOLD ACTIONS ===\n" + corpus)

    lib = chat(prompt, model=OPUS, max_tokens=4000, temperature=0.3, tracker=tracker)
    entries = [ln.strip()[2:].strip() for ln in lib.splitlines()
               if ln.strip().startswith("- ")]
    (SUPP_B / "oracle_library.md").write_text(
        "# Oracle cheat-ceiling library\n\n"
        f"> Generated {datetime.now().isoformat(timespec='seconds')} by {OPUS} WITH "
        "access to the 60 held-out tasks' hidden gold evaluation_criteria. "
        "Cheating allowed (task-specific, gold-derived). Still a text system-prompt "
        "library (no code/answer-key). Capability CEILING probe, NOT a method output. "
        f"MUST NOT be used for any non-oracle condition.\n\n"
        f"**Cheating level**: maximal — written with full knowledge of the gold "
        f"actions for every evaluation task; task-specific rules permitted. If even "
        f"THIS library does not lift the agent, a text experience library cannot "
        f"help on this task/domain (setting-level negative). {len(entries)} entries.\n\n"
        + "\n".join(f"- {e}" for e in entries) + "\n")
    (SUPP_B / "oracle_library.json").write_text(
        json.dumps(entries, indent=2, ensure_ascii=False))
    print(f"oracle library: {len(entries)} entries, ~${tracker.spent_usd:.3f}")
    print(f"-> {SUPP_B/'oracle_library.md'}")


if __name__ == "__main__":
    main()
