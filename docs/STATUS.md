# STATUS —— 当前状态与待决事项（截至 2026-07-12）

> 本文件回答"现在项目在哪、下一步选什么"。历史见 [`HISTORY.md`](HISTORY.md)，数字见 [`RESULTS.md`](RESULTS.md)。

## 1. 一句话现状

CAGE 作为**方法**已拿到确证负结果（DP>1 不成立，进化库无显著收益）；作为**测量仪器**产出了
领域第一大空白（"进化信号何时可信"）的干净机制诊断；实验0 找到 0.90 天花板与"错动作之墙"；
**GRACE 正结果方案已设计完毕，等 owner 拍板打第一锤。**

## 2. 已确证、不可复活的结论（写作红线）

- **DP>1（作弊灭绝）不成立**——现实威胁口径 pooled CAGE 0.30 / CoEvo 0.10 / Static 0.07（Supp-A 干净重跑确证）。写 pooled，不写 peak 1.15。
- **文字裁判把关的进化库净收益为零**（CAGE_full +0.0~+1.1pp 不显著），且会放行教作弊的条目（物证在库）。
- **裸堆知识有害**（三次独立复现）。
- **声称接地（J1）比文字裁判还差**（0.541 < 0.674）；真实裁判 AUROC 天花板 ≈0.7。

## 3. 有效、可继续押注的资产

- **证书必要性**（CoEvo 打坏裁判 vs CAGE CI 稳住）——全数据集最干净的正向结果。
- **接地"观测终态+比对"机器**（oracle 0.903，规格误差 98% 可修）。
- **"做错了"假成功模式**（68/70）+ "意图接地 > 声称接地"方法论。
- oracle 库 +9.4pp（Sonnet）——文本媒介可用的直接证据（口径：方向稳健、中等强度）。
- 全套基础设施：tau2 三补丁、三池划分、统计门（stats.py）、CostTracker、GAA 管线代码。

## 4. 待 owner 拍板

| # | 决策 | 选项 | 本机建议 | 源 |
|---|---|---|---|---|
| 1 | 论文走哪条路 | A 就此收笔负结果论文（~3-4 周，薄）/ **B 加 AppWorld 补强（~$400-800，4-6 周）** / C 押建设性 verifier-grounded 路线（~$800-1500，6-8 周） | **B**（= A 的证据 + C 的一个关键实验，无输分支，对症 Phase-1 信息缺口） | docs/supp_results_discussion_20260711.md |
| 2 | 实验0.5（只改 Stage1 规格抽取，同 230 条重测） | 做（~$10-20）/ 不做 | 做——AUROC 冲过 ~0.85 则意图接地成立；卡 0.65-0.75 则负结果论文证据更强 | docs/exp0_review_20260712.md |
| 3 | GRACE Exp-P1（AppWorld 接地准入 vs 无库 vs 文字裁判） | 批预算 ~$100-200 / 缓 | 与 #1 联动：选 B/C 则批 | docs/grace_design_20260712.md |
| 4 | venue | ICLR 2027（估 9 月中-下旬；选 B 很紧）/ ICML 2027（约 1 月底；从容） | 8 月盯 iclr.cc 出日期后定 | docs/review_response_20260706.md |

## 5. 零成本可先做（不等拍板）

- 画物证图（library_by_kind 4 作弊条目 vs 7 真条目）+ Supp-B 2×3 柱状图（`supp_b_2x3.png` 已有初版）。
- 锁定诚实口径进写作素材（DP pooled 0.30；oracle "方向稳健、中等强度"）。
- `REPLAY/latex/` 与正典同步（标题、method 章从 v1 Module A/A'/B/C 换 CAGE v2 叙事）。
- CHANGELOG 补 07-11/07-12 两日（当前止于 07-06，docs/ 已领先）。

## 6. 已知的仓库内不一致（防踩坑）

- **名实分离**：`REPLAY/` 目录名与 latex 标题是旧名，正典是 CAGE（`REPLAY/PROPOSAL.md`，文档版本号 "PROPOSAL v2" = 谱系 CAGE-v1；谱系 CAGE-v2 接地设计只在 `docs/cage_v2_design_20260711.md`）。
- Gate 1 天花板库条目数：产物 16 条（REPORT + library.md），台账叙述 12 条——以产物为准。
- 两版 final_report：本仓库 `outside_reports/final_report.md` 已统一为含 Supp-A/B 的全版。
- 待实验机补推：MVP/pilot 的完整原始产物只有精选子集在库（体积原因，见 `outside_reports/README.md`）。
