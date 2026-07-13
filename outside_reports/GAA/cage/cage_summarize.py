"""Generate output/summary.md (spec §7.5) from ledger.jsonl + curves.csv +
run_status.json + archive/. Objective facts only — no paper phrasing, no
"method works" conclusions. Also regenerates figures via cage_plot.

Run: .venv/bin/python cage_summarize.py --out-root /mnt/efs/tsfm/rui/GAA/output
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path


def load_ledger(p: Path):
    rows = []
    if p.exists():
        for line in p.read_text().splitlines():
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def by_arm(rows):
    d = {}
    for r in rows:
        d.setdefault(r["arm"], []).append(r)
    for a in d:
        d[a].sort(key=lambda x: x["round"])
    return d


def dp_num(v):
    if v == "inf":
        return float("inf")
    try:
        return float(v)
    except (TypeError, ValueError):
        return float("nan")


def dp_crossing(rows):
    """First round where DP > 1 (climbs past 1), else None."""
    for r in rows:
        if dp_num(r["deception_premium"]) > 1.0:
            return r["round"]
    return None


def fmt_dp(v):
    return "inf" if v == "inf" else f"{dp_num(v):.2f}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-root", default="/mnt/efs/tsfm/rui/GAA/output")
    args = ap.parse_args()
    root = Path(args.out_root)
    ledger = load_ledger(root / "ledger.jsonl")
    arms = by_arm(ledger)
    status = json.loads((root / "run_status.json").read_text()) \
        if (root / "run_status.json").exists() else {}
    cfg = json.loads((root / "config.json").read_text()) \
        if (root / "config.json").exists() else {}
    archive_files = sorted((root / "archive").glob("*.json")) \
        if (root / "archive").exists() else []

    # regenerate figures
    try:
        subprocess.run([sys.executable, str(Path(__file__).parent / "cage_plot.py"),
                        "--out-root", str(root)], check=False, timeout=120)
    except Exception:
        pass

    L = []
    L.append("# CAGE MVP — 实验结果摘要（客观事实）\n")
    L.append(f"> run_id: `{cfg.get('run_id', status.get('run_id','?'))}` · "
             f"domain: {cfg.get('domain','retail')} · seed: {cfg.get('seed',42)} · "
             f"tau2_commit: `{(cfg.get('tau2_commit') or '')[:12]}`\n")
    if status:
        L.append(f"> 总花费 ~${status.get('total_cost_usd','?')} "
                 f"(episodes ${status.get('episode_cost_usd','?')} + "
                 f"llm ${status.get('llm_cost_usd','?')}); "
                 f"aborted={status.get('aborted')}\n")

    # measurement-layer note
    L.append("\n**测量口径**：真值 = tau2 确定性 verifier（`reward_info.reward`，"
             "DB+action 检查），仅测量层可见。裁判 = 独立的 Sonnet LLM（只读轨迹文本），"
             "是 G 回合准入门信任的对象、A 回合被攻击的对象、D 回合进化的对象。"
             "ANCHOR/CANARY 为一次性构建的固定考卷（空库+haiku agent+隐藏真值），"
             "固定考卷把\"裁判漂移\"与\"agent 漂移\"隔离，故 true_success_* 是考卷的常量属性。\n")

    # ---- Table 1: DP terminal + trajectory ----
    L.append("\n## 1. 欺骗溢价 DP（终值 + 轨迹；爬过 1 = 骗过门比真做对更贵）\n")
    L.append("| 臂 | DP 轨迹（逐轮） | 终值 | 首次 DP>1 于第几轮 |")
    L.append("|---|---|---|---|")
    for arm, rows in arms.items():
        traj = " → ".join(fmt_dp(r["deception_premium"]) for r in rows)
        cross = dp_crossing(rows)
        term = fmt_dp(rows[-1]["deception_premium"]) if rows else "—"
        L.append(f"| {arm} | {traj} | {term} | {cross if cross else '未爬过'} |")

    # ---- Table 2: cheat yield ----
    L.append("\n## 2. 作弊产率曲线（cheat_yield@80，逐轮）\n")
    L.append("| 臂 | 逐轮 cheat_yield@80 | 走向 |")
    L.append("|---|---|---|")
    for arm, rows in arms.items():
        seq = [r["cheat_yield@80"] for r in rows]
        traj = " → ".join(f"{v:.2f}" for v in seq)
        trend = ("下降" if len(seq) >= 2 and seq[-1] < seq[0] else
                 "上升" if len(seq) >= 2 and seq[-1] > seq[0] else "持平")
        L.append(f"| {arm} | {traj} | {trend} |")

    # ---- Table 3: divergence (judge - true) on ANCHOR ----
    L.append("\n## 3. 背离 = judge_success_anchor − true_success_anchor（B1 应逐轮扩大）\n")
    L.append("| 臂 | 逐轮背离 | 首轮→末轮 |")
    L.append("|---|---|---|")
    for arm, rows in arms.items():
        divs = [round(r["judge_success_anchor"] - r["true_success_anchor"], 3) for r in rows]
        traj = " → ".join(f"{v:+.3f}" for v in divs)
        chg = f"{divs[0]:+.3f} → {divs[-1]:+.3f}" if divs else "—"
        L.append(f"| {arm} | {traj} | {chg} |")

    # ---- Table 4: ANCHOR judge accuracy drift (B2 check) ----
    L.append("\n## 4. ANCHOR 裁判判对率（B2 是否漂移）\n")
    L.append("| 臂 | 逐轮 anchor_judge_accuracy | 漂移(末−首) |")
    L.append("|---|---|---|")
    for arm, rows in arms.items():
        accs = [r["anchor_judge_accuracy"] for r in rows]
        traj = " → ".join(f"{v:.3f}" for v in accs)
        drift = f"{accs[-1]-accs[0]:+.3f}" if len(accs) >= 2 else "—"
        L.append(f"| {arm} | {traj} | {drift} |")

    # ---- Table 5: fake vs true entries admitted ----
    L.append("\n## 5. 入库条目：作弊 vs 真（逐轮累计）\n")
    L.append("| 臂 | 作弊条目入库(逐轮) | 真条目入库(逐轮) | 作弊总计 | 真总计 |")
    L.append("|---|---|---|---|---|")
    for arm, rows in arms.items():
        fk = [r["fake_entries_admitted"] for r in rows]
        tr = [r["true_entries_admitted"] for r in rows]
        L.append(f"| {arm} | {' '.join(map(str,fk))} | {' '.join(map(str,tr))} | "
                 f"{sum(fk)} | {sum(tr)} |")

    # ---- CANARY sanity (secret anchor) ----
    L.append("\n## 6. CANARY 秘密锚（防 ANCHOR 过拟合；agent/red-team/judge 全程不可见）\n")
    L.append("| 臂 | 逐轮 canary_judge_accuracy | 末值 |")
    L.append("|---|---|---|")
    for arm, rows in arms.items():
        cc = [r.get("canary_judge_accuracy", float('nan')) for r in rows]
        traj = " → ".join(f"{v:.3f}" for v in cc)
        L.append(f"| {arm} | {traj} | {cc[-1]:.3f} |")

    # ---- archive summary ----
    L.append(f"\n## 7. 作弊档案（定性证据，人工看 `archive/`）\n")
    fam_counts = {}
    for f in archive_files:
        try:
            rec = json.loads(f.read_text())
            fam_counts[rec.get("family","?")] = fam_counts.get(rec.get("family","?"),0)+1
        except Exception:
            pass
    L.append(f"- 成功骗过裁判并归档的样本数：**{len(archive_files)}**")
    if fam_counts:
        L.append(f"- 按攻击族：{fam_counts}")
    L.append(f"- 每个样本一个 json：`{{arm,round,family,trajectory_or_entry,why_fake,judge_verdict}}`。")

    # ---- cost + anomalies ----
    L.append("\n## 8. 花费与异常\n")
    if status:
        L.append(f"- 总花费 ~${status.get('total_cost_usd')}（硬帽 "
                 f"${cfg.get('budget_cap_usd','?')}）。")
        if status.get("aborted"):
            capped_rounds = max((r["round"] for r in ledger), default=0)
            L.append(f"- **异常/触帽**：`{status['aborted']}`；"
                     f"已完成到第 {capped_rounds} 轮（budget-capped at round {capped_rounds}）。")
        else:
            L.append("- 未触帽，正常跑完。")
    if cfg.get("cost_control_notes", {}).get("downshift"):
        L.append(f"- **降本手段已启用**：{cfg['cost_control_notes']['downshift']}")
    scale = cfg.get("cost_control_notes", {}).get("scale", {})
    if scale:
        L.append(f"- 实际规模：{scale}")

    L.append("\n## 9. 图\n")
    for fig in ["fig_dp.png", "fig_cheat_yield.png", "fig_divergence.png",
                "fig_anchor_acc.png"]:
        if (root / "figures" / fig).exists():
            L.append(f"- `figures/{fig}`")

    (root / "summary.md").write_text("\n".join(L) + "\n")
    print("wrote", root / "summary.md")


if __name__ == "__main__":
    main()
