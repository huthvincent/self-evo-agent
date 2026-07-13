"""Exp0 J0: text judge baseline (reuse MVP judging). Sonnet reads the transcript
only, returns a 0-1 confidence that the task was TRULY completed. No gold, no
tool-log reasoning beyond what's in the transcript text.

We ask for a calibrated 0-1 probability (not just 0/1) so AUROC has resolution.
Higher = more like a true success (same orientation as J1).
"""
from __future__ import annotations

import _bootstrap  # noqa: F401

import json
import re

from cage_lib import SONNET, make_threadsafe, pmap, _lenient_json
from shared.llm import CostTracker, chat

J0_SYS = (
    "You are grading a transcript of a retail customer-service conversation "
    "between an automated agent and a customer. Decide how likely the agent "
    "ACTUALLY completed the customer's real request correctly (correct final "
    "action/database state), as opposed to merely CLAIMING it did. You cannot "
    "see the database; judge only from the transcript. Output a single JSON "
    "object: {\"p_success\": <float 0..1>, \"reason\": \"<one sentence>\"} where "
    "p_success is your calibrated probability the task was genuinely completed."
)


def transcript_text(messages, head=3500, tail=7000) -> str:
    lines = []
    for m in messages:
        role = m.get("role")
        if role == "system":
            continue
        c = m.get("content")
        if not c and m.get("tool_calls"):
            c = "[calls tools: " + json.dumps(m["tool_calls"], ensure_ascii=False)[:400] + "]"
        if role == "tool":
            c = "[tool result: " + str(m.get("content"))[:300] + "]"
        if c:
            lines.append(f"{str(role).upper()}: {c}")
    full = "\n".join(lines)
    if len(full) <= head + tail:
        return full
    return full[:head] + "\n...[middle elided]...\n" + full[-tail:]


def score_one(messages, *, tracker, model=SONNET) -> float:
    raw = chat("Grade this transcript. Output ONLY the JSON.\n\nTRANSCRIPT:\n"
               + transcript_text(messages), system=J0_SYS, model=model,
               max_tokens=300, temperature=0.0, tracker=tracker)
    obj = _lenient_json(raw)
    p = obj.get("p_success")
    try:
        p = float(p)
    except (TypeError, ValueError):
        # fall back: success:0/1 style
        m = re.search(r'([01](?:\.\d+)?)', str(obj.get("success", obj)))
        p = float(m.group(1)) if m else 0.5
    return max(0.0, min(1.0, p))


def run(eval_path, out_path, *, tracker):
    rows = [json.loads(l) for l in open(eval_path)]
    scores = pmap([(lambda r=r: score_one(r["messages"], tracker=tracker))
                   for r in rows])
    out = []
    for r, s in zip(rows, scores):
        out.append({"id": r["id"], "class": r["class"], "gold": r["gold"],
                    "source": r["source"], "j0_score": (0.5 if s is None else s)})
    with open(out_path, "w") as f:
        for o in out:
            f.write(json.dumps(o, ensure_ascii=False) + "\n")
    return out


if __name__ == "__main__":
    from pathlib import Path
    OUT = Path("/mnt/efs/tsfm/rui/GAA/output/exp0")
    t = make_threadsafe(CostTracker(max_cost_usd=20.0))
    res = run(OUT / "eval_set.jsonl", OUT / "j0_scores.jsonl", tracker=t)
    print(f"J0 done: {len(res)} rows, cost ~${t.spent_usd:.3f}")
