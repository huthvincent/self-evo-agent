# HISTORY —— 项目完整时间线（2026-07-05 → 2026-07-12）

> 撰写日期 2026-07-12。逐日记录"发生了什么 → 花了多少 → 决定了什么"。
> 实验数字细节见 [`RESULTS.md`](RESULTS.md)；每个事件的源文档在括号内。

## 花费总账（约口径）

| 阶段 | 地点 | 花费 | 结果 |
|---|---|---|---|
| E0.0 结构探测 | 本机 | $0 | 通过 |
| E0.1 全链路冒烟（4 run；LEDGER 漏登其一） | 本机 | ~$0.96 | 通过，单集 $0.094 |
| Gate 1 天花板（3 run） | 本机 | ~$18.4（触 $20 帽） | 无干净判定；证伪整库注入 |
| CAGE MVP（冒烟+pilot+主实验+Phase1+Phase2） | 实验机/Bedrock | ~$713（帽 $1500） | 确证负结果 |
| Supp-A + Supp-B | 实验机/Bedrock | ~$222（帽 $600） | 病根定位 |
| Exp-0 接地裁判系列（J0-J6） | 实验机/Bedrock | ~$58 | RED 里的 GREEN（0.90 天花板） |
| **合计** | | **~$1,012** | |

## 2026-07-05（立项日，一天内走完 立项→搭建→冒烟→Gate1→方法重设计）

- **Ideation + 文献调研**：38 篇 + 3 anchor（SkillOpt / TF-GRPO / Skill-RM），确认 6 大空白；
  12 项架构决策拍板（经验库文本条目、τ²+真实日志双轨、纯 training-free、放弃 AAAI-27 主攻 ICLR-27、
  A+B+C 合并为 REPLAY / D 独立为 WildLoop）。（docs/lit_survey_20260705.md、docs/decisions_20260705.md）
- **项目搭建**：monorepo `skill_Opt` 首 commit；CONSTITUTION / 两论文骨架 / shared / latex 骨架 / uv 环境；
  GitHub 私有远程 `skill_opt` 接通。τ²-bench clone 并 pin 1901a30。
- **E0.0**（$0）：零 LLM 结构探测通过——事后 verifier 可算、PersonaConfig 可注入（WildLoop persona 风险解除）。
- **E0.1**（~$0.96）：全链路冒烟两轮诊断后通过（tau2 的 gpt-4.1 硬编码 + markdown JSON 两坑 →
  运行时补丁 shared/tau2_compat.py，不改上游）；单集 $0.094；预算估算 v0（全论文 ~$2,000）。
- **Gate 1**（~$18.4，三次尝试均无干净判定）：fable-5 空输出 bug → API 账户余额耗尽污染。
  沉淀：干净基线 70%(n=60)、16 条天花板库（LEDGER/EXPERIMENTS 叙述误记 12 条，以产物 library.md 为准）、n=60 噪声带 ±10pp 实测。
  **两次带库测试均掉分（−10/−12.1pp）→ 证伪 v0 批量整库注入**。
- **转向提案被否决**（owner：motivation 保持"日志→优化 agent skill"）→ **方法重设计为 v1 REPLAY**
  （逐条贪心准入 + 定向微验证）+ sanity check v2 四门（G0-G3 前三门 ~$11）。
- git 历史重写（作者统一，后二次重写为 GitHub noreply 地址）；trans.md 跨机器交接文档。

## 2026-07-06（评审整合 → 裁判赛道 → CAGE 定案，方向性最强的一天）

- **外部评审整合**（owner 在另一台 server 跑 pilot ~$40 并请独立 AI 评审）：
  ① LCB Wald bug 修复（shared/stats.py，0/3→3/3 正解 +18.4pp，禁 Wald）；
  ② 竞品一手核实（WISE-Flow 降中威胁 / GRASP"统计门"指控驳回 / judge AUROC<0.65 反成设计动机）；
  ③ 新颖性措辞锚定四点组合，禁"first to use logs"；
  ④ 主实验预注册规则；⑤ 放弃 AAAI-27 定案。（docs/review_response_20260706.md）
- **裁判赛道设计**：63 篇调研 → 七大缺陷 → GATEKEEPER 四层裁判栈 + 抗攻性指标。（docs/judge_design_20260706.md）
- **owner 提出 GAN 式对抗共进化 idea** → 29 篇撞车/判据调研 → **CAGE 主线定案**（owner 拍板）：
  证书当标题、GAN 当叙事；三条件认证均衡 + 欺骗溢价 DP；PROPOSAL v2 + method.md v3 重写。
  （docs/gaa_cage_proposal_20260706.md）
- **Benchmark 决策**：tau2 主选（正式实验域 retail+telecom，airline 降 OOD）+ AppWorld 第二 benchmark。
  （docs/benchmark_choice_20260706.md）
- **领域深耕方向分析**：最大结构性空白 = 进化信号的纵向认证（CAGE 的自然加深）。（docs/field_direction_20260706.md）
- **MVP 指令文档推 GAA.git**（CAGE_MVP_EXPERIMENT.md）：3 臂 × 8 轮 × retail；agent=Haiku、
  judge/红队/optimizer=Sonnet；预算帽 $1500；产物只存实验机本地。

## 2026-07-07 ~ 07-10（实验机执行期）

实验机按指令执行：冒烟（$1.82）→ pilot 标定（Arm A 头 2 轮 $46.9，计入主实验；修复"整包补丁必被
CI 拒"→ 逐组件增量过 CI）→ 预算决策（外推 ≈$490，跑满 3 臂 × 8 轮）→ 主实验（$496.80，含 pilot）→
Phase-1（~$50，其中 Sonnet 两测 ~$22 + Opus 复跑）→ Phase-2（$164.74）。
本机侧 07-10 前后整理 REPLAY 目录文档。

## 2026-07-11（结果回传日：负结论 + 诊断 + 重定位）

- **MVP 报告回传**（output.zip 1312 个产物，累计 ~$713）：三臂 DP 均未过 1；Phase-2 无一库显著超空库。
  本机评审：负结论成立但"接受"下早了——三个便宜未测替代解释（Haiku 天花板 / forge 不现实 / tau2
  自由文本废 L0）。**战略重定位：CAGE 从"方法"转为"测量仪器"**。（docs/mvp_report_review_20260711.md）
- **Supp-A/B 回传**（累计 ~$935；实验机台账署期 07-12，本机评审文档署期 07-11，此处从后者）+ 双 agent 核实：DP>1 确证不成立（不可复活）；
  Supp-B 分离病根 = 把关信号可信度（oracle +9.4 vs 进化库 +0.0）；物证 library_by_kind.json。
  三条路 A/B/C 摆上桌（本机推荐 B）。（docs/supp_results_discussion_20260711.md）
- **Lilian Weng harness 博客启发**：evaluator-outside-the-loop 原则背书、升维定位到 harness 评估器瓶颈。
  （docs/harness_blog_takeaways_20260711.md）
- **CAGE-v2 设计**：claim 派生接地裁判 + 实验0 生死判定方案。（docs/cage_v2_design_20260711.md）

## 2026-07-12（实验0 判定 + GRACE 方案 + 本仓库导出）

- **实验0 结果回传与评审**（系列累计 ~$58）：严格门 RED（真实裁判 AUROC 天花板 ≈0.7），
  但 oracle 消融 0.903 + 误差 98% 可修 → 墙 100% 在"从意图推规格"；核心 insight：68/70 假成功是
  "做错了"而非"没做"，意图接地 > 声称接地。CAGE-v2 按原设计不建。（docs/exp0_review_20260712.md）
- **GRACE 正结果方案**：停止重建真值，两层接地准入（Tier-1 执行验证器 / Tier-2 显式约束核查），
  第一锤 Exp-P1（AppWorld，~$100-200）待批。（docs/grace_design_20260712.md）
- **本仓库（self-evo-agent）导出**：skill_Opt + GAA 精选快照整理合并，新写 SPEC/HISTORY/RESULTS/STATUS
  四件套，全新 git 历史，凭证零携带。

## 决策存档索引

| 决策 | 日期 | 结论 | 源 |
|---|---|---|---|
| 12 项架构决策 | 07-05 | 见 SPEC §1 | docs/decisions_20260705.md |
| 转向提案 | 07-05 | **否决**（motivation 不变） | docs/pivot_proposal_20260705.md |
| CAGE 主线 | 07-06 | **拍板**（证书当标题） | docs/gaa_cage_proposal_20260706.md |
| Benchmark | 07-06 | tau2(retail+telecom)+AppWorld | docs/benchmark_choice_20260706.md |
| GATEKEEPER 打包 A/B/C | 07-06 | 未定（后被 CAGE 吸收） | docs/judge_design_20260706.md |
| MVP 负结论三条路 A/B/C | 07-11 | **待 owner**（本机推荐 B） | docs/supp_results_discussion_20260711.md |
| CAGE-v2 建/不建 | 07-12 | 原设计不建；insight 进 GRACE | docs/exp0_review_20260712.md |
| GRACE Exp-P1 | 07-12 | **待 owner 批** | docs/grace_design_20260712.md |
