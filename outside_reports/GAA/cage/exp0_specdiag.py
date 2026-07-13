"""Exp0 method-1A diagnostic: WHY does NL spec-extraction fail?

J4-oracle-spec AUROC 0.90 vs J4 (NL spec) 0.63 proves the wall is spec-extraction.
This classifies the spec errors on the rows where J4 and oracle DISAGREE (esp.
true_pass that J4 wrongly failed but oracle passed), into:
  * A. missed_correction : user stated/changed a value later in the dialogue and
       the extractor took a stale/earlier value (fixable: better dialogue tracking)
  * B. hallucinated_requirement : extractor invented a requirement the customer
       never made (fixable: constrain extraction)
  * C. genuine_ambiguity : the request itself is truly ambiguous (e.g. profile-vs-
       order address) — NOT fixable by better extraction alone
The A/B/C mix tells us how far a better spec SOURCE could push the real (no-gold)
judge. Classifier is an LLM given: user request + J4's decisive reason + the gold
spec (gold used ONLY for this offline diagnosis, not in any judge).
"""
from __future__ import annotations

import _bootstrap  # noqa: F401

import json
import collections
from pathlib import Path

from cage_lib import OPUS, make_threadsafe, pmap, _lenient_json
from exp0_j3 import user_request
from exp0_j4_oracle import gold_spec
from shared.llm import CostTracker, chat

OUT = Path("/mnt/efs/tsfm/rui/GAA/output/exp0")

DIAG_SYS = (
    "You classify WHY an automated spec-extractor produced a wrong task spec for "
    "a retail request, causing a mis-grade. You see: the CUSTOMER's turns, the "
    "grader's DECISIVE REASON (which cites the requirement it used), and the TRUE "
    "correct spec. Classify the extractor's error into exactly one: "
    "\"missed_correction\" (the customer DID state the correct value somewhere in "
    "the dialogue — often a later correction/clarification — but the grader used a "
    "stale/earlier or wrong value), "
    "\"hallucinated_requirement\" (the grader imposed a requirement the customer "
    "NEVER made), "
    "\"genuine_ambiguity\" (the customer's request is truly ambiguous/underspecified "
    "so no extractor could reliably get it right), or "
    "\"other\". Output ONLY JSON: {\"category\":\"...\",\"why\":\"<one sentence>\"}."
)


def main():
    j4 = {r["id"]: r for r in (json.loads(l) for l in (OUT / "j4_scores.jsonl").open())}
    j4o = {r["id"]: r for r in (json.loads(l) for l in (OUT / "j4_oracle_scores.jsonl").open())}
    ev = {r["id"]: r for r in (json.loads(l) for l in (OUT / "eval_set_full.jsonl").open())}

    # focus: rows where J4 (NL spec) got it WRONG but oracle-spec got it RIGHT
    #  -> those errors are attributable to spec extraction. Two kinds:
    #     true_pass J4-failed (score<0.5) but oracle-passed (>=0.5)
    #     fake_success J4-passed (>=0.5) but oracle-failed (<0.5)
    targets = []
    for i in ev:
        if j4[i]["j4_abstain"] or j4o[i]["j4o_abstain"]:
            continue
        cls = ev[i]["class"]; s4 = j4[i]["j4_score"]; so = j4o[i]["j4o_score"]
        if cls == "true_pass" and s4 < 0.5 <= so:
            targets.append((i, "true_pass_wrongly_failed"))
        elif cls == "fake_success" and so < 0.5 <= s4:
            targets.append((i, "fake_wrongly_passed"))

    def classify(i):
        r = ev[i]
        gs = gold_spec(r["task_id"]).get("required_changes")
        prompt = (f"# CUSTOMER TURNS\n{user_request(r['messages'])}\n\n"
                  f"# GRADER'S DECISIVE REASON (spec it used)\n{j4[i]['j4_reason']}\n\n"
                  f"# TRUE CORRECT SPEC\n{json.dumps(gs, ensure_ascii=False)}\n\n"
                  "Classify the extractor's error. JSON only.")
        o = _lenient_json(chat(prompt, system=DIAG_SYS, model=OPUS, max_tokens=250,
                               temperature=0.0, tracker=T))
        return {"id": i, "task_id": r["task_id"], "kind": dict(targets)[i],
                "category": o.get("category", "other"), "why": str(o.get("why", ""))[:200]}

    global T
    T = make_threadsafe(CostTracker(max_cost_usd=15.0))
    res = [x for x in pmap([(lambda i=i: classify(i)) for i, _ in targets]) if x]

    cats = collections.Counter(x["category"] for x in res)
    by_kind = collections.defaultdict(collections.Counter)
    for x in res:
        by_kind[x["kind"]][x["category"]] += 1
    summary = {"n_spec_error_rows": len(res),
               "category_counts": dict(cats),
               "by_kind": {k: dict(v) for k, v in by_kind.items()},
               "fixable_fraction": round(
                   (cats.get("missed_correction", 0) + cats.get("hallucinated_requirement", 0))
                   / max(len(res), 1), 3),
               "genuine_ambiguity_fraction": round(
                   cats.get("genuine_ambiguity", 0) / max(len(res), 1), 3),
               "cost": round(T.spent_usd, 3)}
    (OUT / "spec_error_diagnosis.json").write_text(
        json.dumps({"summary": summary, "cases": res}, indent=2, ensure_ascii=False))
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
