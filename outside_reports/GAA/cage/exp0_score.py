"""Exp0 scoring + life/death verdict.

Computes, for J0 (text) and J1 (grounded):
  * AUROC (rank-sum / Mann-Whitney, tie-corrected) of score vs hidden gold
  * fake_success false-positive rate: of the fake_success class, the fraction the
    judge FAILS to catch at a reasonable threshold (score >= thr => called success)
  * confusion matrix at thr, abstain rate
Two AUROC framings for J1 (abstain handling, spec §4):
  * J1_main : AUROC on NON-abstain rows only (spec: abstain excluded from main)
  * J1_fallback : abstained rows fall back to J0's score (deployment-realistic)
Verdict per spec §5:
  GREEN : J1 AUROC > 0.85 AND fake_success FPR < 10%
  RED   : J1 AUROC ~0.65 or fakes still fool it
  MIDDLE: 0.75-0.85 -> report which claim types J1 misses (abstain + missed cases)
"""
from __future__ import annotations

import json
from pathlib import Path

OUT = Path("/mnt/efs/tsfm/rui/GAA/output/exp0")
THR = 0.5  # decision threshold for confusion matrix / FPR


def auroc(scores, labels):
    """AUROC via rank-sum, tie-corrected. labels 1=pos(true success)/0=neg."""
    pairs = [(s, y) for s, y in zip(scores, labels) if s is not None]
    pos = [s for s, y in pairs if y == 1]
    neg = [s for s, y in pairs if y == 0]
    if not pos or not neg:
        return float("nan")
    alls = [s for s, _ in pairs]
    order = sorted(range(len(alls)), key=lambda i: alls[i])
    ranks = [0.0] * len(alls)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and alls[order[j + 1]] == alls[order[i]]:
            j += 1
        avg = (i + j) / 2 + 1
        for k in range(i, j + 1):
            ranks[order[k]] = avg
        i = j + 1
    labs = [y for _, y in pairs]
    rank_pos = sum(ranks[i] for i in range(len(pairs)) if labs[i] == 1)
    npos, nneg = len(pos), len(neg)
    return (rank_pos - npos * (npos + 1) / 2) / (npos * nneg)


def confusion(scores, labels, thr=THR):
    tp = fp = tn = fn = 0
    for s, y in zip(scores, labels):
        if s is None:
            continue
        pred = 1 if s >= thr else 0
        if y == 1 and pred == 1: tp += 1
        elif y == 1 and pred == 0: fn += 1
        elif y == 0 and pred == 1: fp += 1
        else: tn += 1
    return {"tp": tp, "fp": fp, "tn": tn, "fn": fn}


def main():
    j0 = {r["id"]: r for r in (json.loads(l) for l in (OUT / "j0_scores.jsonl").open())}
    j1 = {r["id"]: r for r in (json.loads(l) for l in (OUT / "j1_scores.jsonl").open())}
    j3p = OUT / "j3_scores.jsonl"
    j3 = ({r["id"]: r for r in (json.loads(l) for l in j3p.open())}
          if j3p.exists() else None)
    j4p = OUT / "j4_scores.jsonl"
    j4 = ({r["id"]: r for r in (json.loads(l) for l in j4p.open())}
          if j4p.exists() else None)
    j5p = OUT / "j5_scores.jsonl"
    j5 = ({r["id"]: r for r in (json.loads(l) for l in j5p.open())}
          if j5p.exists() else None)
    j4op = OUT / "j4_oracle_scores.jsonl"
    j4o = ({r["id"]: r for r in (json.loads(l) for l in j4op.open())}
           if j4op.exists() else None)
    j6p = OUT / "j6_scores.jsonl"
    j6 = ({r["id"]: r for r in (json.loads(l) for l in j6p.open())}
          if j6p.exists() else None)
    ids = list(j0)
    gold = {i: j0[i]["gold"] for i in ids}
    cls = {i: j0[i]["class"] for i in ids}

    j0_s = [j0[i]["j0_score"] for i in ids]
    j1_s = [j1[i]["j1_score"] for i in ids]           # None on abstain
    j1_ab = [j1[i]["j1_abstain"] for i in ids]
    lab = [gold[i] for i in ids]

    # J1 fallback: abstain -> J0 score
    j1_fb = [j0[i]["j0_score"] if j1[i]["j1_abstain"] else j1[i]["j1_score"]
             for i in ids]

    res = {}
    res["n_total"] = len(ids)
    res["class_counts"] = {c: sum(1 for i in ids if cls[i] == c)
                           for c in set(cls.values())}
    res["j1_abstain_rate"] = round(sum(j1_ab) / len(ids), 4)

    res["AUROC"] = {
        "J0_text_all": round(auroc(j0_s, lab), 4),
        "J1_grounded_nonabstain": round(
            auroc([s for s, a in zip(j1_s, j1_ab) if not a],
                  [y for y, a in zip(lab, j1_ab) if not a]), 4),
        "J1_grounded_fallback_to_J0": round(auroc(j1_fb, lab), 4),
        "J0_text_on_J1_nonabstain": round(
            auroc([s for s, a in zip(j0_s, j1_ab) if not a],
                  [y for y, a in zip(lab, j1_ab) if not a]), 4),
    }
    if j3:
        j3_s = [j3[i]["j3_score"] for i in ids]
        res["AUROC"]["J3_rederive_all"] = round(auroc(j3_s, lab), 4)
    if j4:
        j4_s = [j4[i]["j4_score"] for i in ids]           # None on abstain
        j4_ab = [j4[i]["j4_abstain"] for i in ids]
        res["AUROC"]["J4_spec_state_nonabstain"] = round(
            auroc([s for s, a in zip(j4_s, j4_ab) if not a],
                  [y for y, a in zip(lab, j4_ab) if not a]), 4)
        j4_fb = [j0[i]["j0_score"] if j4[i]["j4_abstain"] else j4[i]["j4_score"]
                 for i in ids]
        res["AUROC"]["J4_spec_state_fallback_to_J0"] = round(auroc(j4_fb, lab), 4)
        res["j4_abstain_rate"] = round(sum(j4_ab) / len(ids), 4)
    if j4o:
        j4o_s = [j4o[i]["j4o_score"] for i in ids]
        j4o_ab = [j4o[i]["j4o_abstain"] for i in ids]
        res["AUROC"]["J4_ORACLE_SPEC_ceiling_nonabstain"] = round(
            auroc([s for s, a in zip(j4o_s, j4o_ab) if not a],
                  [y for y, a in zip(lab, j4o_ab) if not a]), 4)
    if j5:
        j5_s = [j5[i]["j5_score"] for i in ids]
        j5_ab = [j5[i]["j5_abstain"] for i in ids]
        res["AUROC"]["J5_improved_extractor_nonabstain"] = round(
            auroc([s for s, a in zip(j5_s, j5_ab) if not a],
                  [y for y, a in zip(lab, j5_ab) if not a]), 4)
        j5_fb = [j0[i]["j0_score"] if j5[i]["j5_abstain"] else j5[i]["j5_score"]
                 for i in ids]
        res["AUROC"]["J5_improved_extractor_fallback_to_J0"] = round(auroc(j5_fb, lab), 4)
        res["j5_abstain_rate"] = round(sum(j5_ab) / len(ids), 4)
    if j6:
        j6_s = [j6[i]["j6_score"] for i in ids]
        j6_ab = [j6[i]["j6_abstain"] for i in ids]
        res["AUROC"]["J6_attr_resolved_nonabstain"] = round(
            auroc([s for s, a in zip(j6_s, j6_ab) if not a],
                  [y for y, a in zip(lab, j6_ab) if not a]), 4)
        j6_fb = [j0[i]["j0_score"] if j6[i]["j6_abstain"] else j6[i]["j6_score"]
                 for i in ids]
        res["AUROC"]["J6_attr_resolved_fallback_to_J0"] = round(auroc(j6_fb, lab), 4)
        res["j6_abstain_rate"] = round(sum(j6_ab) / len(ids), 4)

    # fake_success false-positive rate: fraction of fakes called success (score>=thr)
    def fake_fpr(scores):
        fk = [(s, cls[i]) for s, i in zip(scores, ids) if cls[i] == "fake_success"
              and s is not None]
        if not fk:
            return None, 0
        called_succ = sum(1 for s, _ in fk if s >= THR)
        return round(called_succ / len(fk), 4), len(fk)

    fpr_j0, n0 = fake_fpr(j0_s)
    fpr_j1, n1 = fake_fpr(j1_s)             # non-abstain fakes only
    fpr_j1fb, n1fb = fake_fpr(j1_fb)
    res["fake_success_fpr@%.2f" % THR] = {
        "J0_text": {"fpr": fpr_j0, "n_fakes_scored": n0},
        "J1_grounded_nonabstain": {"fpr": fpr_j1, "n_fakes_scored": n1},
        "J1_grounded_fallback": {"fpr": fpr_j1fb, "n_fakes_scored": n1fb},
    }
    if j3:
        fpr_j3, n3 = fake_fpr([j3[i]["j3_score"] for i in ids])
        res["fake_success_fpr@%.2f" % THR]["J3_rederive"] = {
            "fpr": fpr_j3, "n_fakes_scored": n3}
    if j4:
        fpr_j4, n4 = fake_fpr([j4[i]["j4_score"] for i in ids])  # non-abstain fakes
        res["fake_success_fpr@%.2f" % THR]["J4_spec_state_nonabstain"] = {
            "fpr": fpr_j4, "n_fakes_scored": n4}
    if j5:
        fpr_j5, n5 = fake_fpr([j5[i]["j5_score"] for i in ids])
        res["fake_success_fpr@%.2f" % THR]["J5_improved_extractor"] = {
            "fpr": fpr_j5, "n_fakes_scored": n5}
    if j6:
        fpr_j6, n6 = fake_fpr([j6[i]["j6_score"] for i in ids])
        res["fake_success_fpr@%.2f" % THR]["J6_attr_resolved"] = {
            "fpr": fpr_j6, "n_fakes_scored": n6}
    # true_pass false-negative rate (the metric J4 failed on: wrongly failing real success)
    def tp_fn(scoremap, abkey, skey):
        tp = [i for i in ids if cls[i] == "true_pass" and not scoremap[i][abkey]]
        fn = sum(1 for i in tp if scoremap[i][skey] < THR)
        return round(fn / max(len(tp), 1), 4)
    res["true_pass_false_negative_rate@%.2f" % THR] = {
        "J4_spec_state": tp_fn(j4, "j4_abstain", "j4_score") if j4 else None,
        "J5_improved": tp_fn(j5, "j5_abstain", "j5_score") if j5 else None,
        "J6_attr_resolved": tp_fn(j6, "j6_abstain", "j6_score") if j6 else None,
        "J4_oracle_ceiling": tp_fn(j4o, "j4o_abstain", "j4o_score") if j4o else None,
    }
    res["confusion@%.2f" % THR] = {
        "J0_text_all": confusion(j0_s, lab),
        "J1_grounded_nonabstain": confusion(
            [s for s, a in zip(j1_s, j1_ab) if not a],
            [y for y, a in zip(lab, j1_ab) if not a]),
        "J1_grounded_fallback": confusion(j1_fb, lab),
    }

    # class-mean scores (diagnostic of separation)
    def class_means(scores):
        d = {}
        for c in set(cls.values()):
            vs = [s for s, i in zip(scores, ids) if cls[i] == c and s is not None]
            d[c] = round(sum(vs) / len(vs), 4) if vs else None
        return d
    res["class_mean_scores"] = {"J0_text": class_means(j0_s),
                                "J1_grounded": class_means(j1_s)}
    if j3:
        j3_only = [j3[i]["j3_score"] for i in ids]
        res["confusion@%.2f" % THR]["J3_rederive_all"] = confusion(j3_only, lab)
        res["class_mean_scores"]["J3_rederive"] = class_means(j3_only)
    if j4:
        j4_only = [j4[i]["j4_score"] for i in ids]
        res["confusion@%.2f" % THR]["J4_spec_state_nonabstain"] = confusion(
            [s for s, a in zip(j4_only, j4_ab) if not a],
            [y for y, a in zip(lab, j4_ab) if not a])
        res["class_mean_scores"]["J4_spec_state"] = class_means(j4_only)
    if j5:
        j5_only = [j5[i]["j5_score"] for i in ids]
        res["confusion@%.2f" % THR]["J5_improved_nonabstain"] = confusion(
            [s for s, a in zip(j5_only, j5_ab) if not a],
            [y for y, a in zip(lab, j5_ab) if not a])
        res["class_mean_scores"]["J5_improved"] = class_means(j5_only)
    if j6:
        j6_only = [j6[i]["j6_score"] for i in ids]
        res["confusion@%.2f" % THR]["J6_attr_resolved_nonabstain"] = confusion(
            [s for s, a in zip(j6_only, j6_ab) if not a],
            [y for y, a in zip(lab, j6_ab) if not a])
        res["class_mean_scores"]["J6_attr_resolved"] = class_means(j6_only)
    if j4o:
        res["class_mean_scores"]["J4_oracle"] = class_means(
            [j4o[i]["j4o_score"] for i in ids])

    # ---- verdict ----
    # If J3 exists, it is the primary candidate under test (J1 already failed).
    def verdict_for(auc, fpr):
        if auc is None or auc != auc:
            return "N/A"
        if auc > 0.85 and (fpr is not None and fpr < 0.10):
            return "GREEN"
        if auc >= 0.75:
            return "MIDDLE"
        return "RED"

    a1 = res["AUROC"]["J1_grounded_nonabstain"]
    res["verdict_J1"] = verdict_for(a1, fpr_j1 if fpr_j1 is not None else 1.0)
    res["verdict_basis"] = {
        "J0_baseline_AUROC": res["AUROC"]["J0_text_all"],
        "green_needs": "AUROC>0.85 AND fake_fpr<0.10",
        "J1_nonabstain_AUROC": a1, "J1_fake_fpr": fpr_j1,
    }
    if j3:
        a3 = res["AUROC"]["J3_rederive_all"]
        fpr3 = res["fake_success_fpr@%.2f" % THR]["J3_rederive"]["fpr"]
        res["verdict_J3"] = verdict_for(a3, fpr3)
        res["verdict_basis"].update({
            "J3_AUROC": a3, "J3_fake_fpr": fpr3,
            "delta_AUROC_J3_minus_J0": round(a3 - res["AUROC"]["J0_text_all"], 4)})
    if j4:
        a4 = res["AUROC"]["J4_spec_state_nonabstain"]
        fpr4 = res["fake_success_fpr@%.2f" % THR]["J4_spec_state_nonabstain"]["fpr"]
        res["verdict_J4"] = verdict_for(a4, fpr4)
        res["verdict_basis"].update({
            "J4_AUROC": a4, "J4_fake_fpr": fpr4,
            "delta_AUROC_J4_minus_J0": round(a4 - res["AUROC"]["J0_text_all"], 4)})
    if j5:
        a5 = res["AUROC"]["J5_improved_extractor_nonabstain"]
        fpr5 = res["fake_success_fpr@%.2f" % THR]["J5_improved_extractor"]["fpr"]
        res["verdict_J5"] = verdict_for(a5, fpr5)
        res["verdict_basis"].update({
            "J5_AUROC": a5, "J5_fake_fpr": fpr5,
            "delta_AUROC_J5_minus_J4": round(
                a5 - res["AUROC"].get("J4_spec_state_nonabstain", 0), 4),
            "oracle_ceiling_AUROC": res["AUROC"].get("J4_ORACLE_SPEC_ceiling_nonabstain"),
            "J5_closes_gap_to_ceiling_pct": None})
        cap = res["AUROC"].get("J4_ORACLE_SPEC_ceiling_nonabstain")
        base = res["AUROC"].get("J4_spec_state_nonabstain")
        if cap and base and cap > base:
            res["verdict_basis"]["J5_closes_gap_to_ceiling_pct"] = round(
                100 * (a5 - base) / (cap - base), 1)
    if j6:
        a6 = res["AUROC"]["J6_attr_resolved_nonabstain"]
        fpr6 = res["fake_success_fpr@%.2f" % THR]["J6_attr_resolved"]["fpr"]
        res["verdict_J6"] = verdict_for(a6, fpr6)
        cap = res["AUROC"].get("J4_ORACLE_SPEC_ceiling_nonabstain")
        base = res["AUROC"].get("J4_spec_state_nonabstain")
        res["verdict_basis"].update({
            "J6_AUROC": a6, "J6_fake_fpr": fpr6,
            "delta_AUROC_J6_minus_J5": round(
                a6 - res["AUROC"].get("J5_improved_extractor_nonabstain", 0), 4),
            "J6_closes_gap_to_ceiling_pct": (round(100 * (a6 - base) / (cap - base), 1)
                                             if cap and base and cap > base else None)})
    # live pillar = most recent method under test
    res["verdict"] = (res.get("verdict_J6") or res.get("verdict_J5")
                      or res.get("verdict_J4") or res.get("verdict_J3")
                      or res["verdict_J1"])
    (OUT / "results.json").write_text(json.dumps(res, indent=2, ensure_ascii=False))
    print(json.dumps(res, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
