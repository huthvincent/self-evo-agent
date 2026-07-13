# outside_reports/ —— 外部实验机回传产物

本项目的大规模实验在另一台 server（AWS Bedrock 后端）上执行，产物打包回传后解包到这里。
本目录是**证据目录**：只读、不改写；分析与结论写到 `docs/` 或各论文 `Doc/`。

## 内容

| 路径 | 内容 |
|---|---|
| `final_report.md` | **CAGE MVP 实验完整报告（含 §7.5 Supp-A/B 补充实验）**。所有数字可在 `GAA/output/` 原始产物中追溯。本机评审见 `docs/mvp_report_review_20260711.md` 与 `docs/supp_results_discussion_20260711.md` |
| `GAA/` | 实验机 GAA 仓库的精选快照（代码 + 报告 + 关键产物），见下 |

## `GAA/` 快照构成

来源：实验机 GAA 仓库（原 git@github.com:huthvincent/GAA.git 的工作目录，含本地未 push 的产物），
快照时间 2026-07-12。收录规则：**代码、报告、图表、账本、物证全收；大体积轨迹缓存不收**。

| 路径 | 内容 | 备注 |
|---|---|---|
| `CAGE_MVP_EXPERIMENT.md` | MVP 实验总指令（另一台机器照此执行） | |
| `final_report.md` | 与上层 `final_report.md` 相同（快照原件） | |
| `CHANGELOG.md` / `README.md` | 实验机侧的变更记录与说明 | |
| `cage/*.py` | 全部实验代码：MVP 三臂主实验、Phase1/2、Supp-A/B、Exp-0 (j0–j6) | **只读归档，不保证可跑**：从实验机原样冻结，内部硬编码实验机绝对路径（`/mnt/efs/...`）；依赖 tau2-bench，见 `third_party/README.md` |
| `cheating_exp/` | 两个手工构造的作弊 case（unbacked_claim / forge_tool_result） | |
| `output/summary.md` | 实验机自动生成的结果摘要 | |
| `output/ledger.jsonl` / `curves.csv` / `budget_decision.json` / `run_status.json` / `config.json` | 逐轮账本、曲线数据、预算决策、运行状态、完整实验配置 | |
| `output/figures/` | 论文候选图：DP / cheat_yield / anchor 精度 / divergence / phase2 柱状 / Supp-B 2×3 | |
| `output/archive/` | 作弊档案：每条被裁判评为"骗过"的攻击轨迹 JSON | 1.6M，物证 |
| `output/phase1/` | Phase-1（穷尽攻击手段找 DP 上限）完整产物含 `PHASE1_FINDINGS.md` | |
| `output/supp_a/` / `output/supp_b/` | Supp-A（现实威胁模型重算 DP）、Supp-B（2×3 真值因子实验）产物，含 oracle 天花板库原文 | |
| `output/exp0/` | Exp-0（接地裁判 j0–j6 阶梯）评分产物与逐级 FINDINGS | 未收 `eval_set_full.jsonl`（3.9M 派生数据，可由 `cage/exp0_assemble.py` 重建） |
| `output/cache/` | 仅收物证类小文件：`library_by_kind.json`（**核心物证**：进化库逐条真/作弊标注）、`state_*.json`（三臂最终状态）、`exam_anchor/canary.json`（锚题/金丝雀题）、`*_diagnosis.md`（逐轮诊断） | |

## 未收录（体积原因）与重建方式

以下仍留在本机 `skill_Opt/outside_reports/`（zip 原包 + 全量解包），未进本仓库：

- `output/cache/` 的全量 rollout 轨迹与逐轮库产物（`*_val_*.json`、`*_candidates.json`、`*_admissions.json`、`*_g_opt.json` 等，约 211M）
- `output/phase2/`（Phase-2 全量轨迹，约 171M）
- `output/exp0/eval_set_full.jsonl`（3.9M）
- 原始 zip 包（`GAA.zip`）

需要全量数据时：用原 zip 解包，或联系 owner 从实验机重新回传。
