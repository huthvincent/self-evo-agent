# docs/ —— 跨论文文档

> 单篇论文自己的分析放各论文的 `Doc/`；只有两篇都相关的放这里。

## 综合四件套（2026-07-12 整理导出时新写，新读者从这里入门）

| 文件 | 内容 |
|---|---|
| `SPEC.md` | **项目总规格书**：研究问题、术语表、方法演进谱系（v0→REPLAY→GATEKEEPER→CAGE v1/v2→GRACE）、基础设施、benchmark、竞品与新颖性红线 |
| `HISTORY.md` | 完整时间线（07-05→07-12）+ 花费总账（~$1,012）+ 决策存档索引 |
| `RESULTS.md` | 全部实验结果：本机 E0/Gate1 + 实验机 MVP/Phase1/Phase2/Supp-A/B/Exp-0 + 贯穿性发现 |
| `STATUS.md` | 当前状态、不可复活结论清单、待 owner 拍板事项、零成本待办、已知不一致 |

## 按时间的原始文档

| 文件 | 内容 |
|---|---|
| `gaa_cage_proposal_20260706.md` | **对抗共进化方案（owner 的 GAA idea → CAGE，当前最新提案）**：GAN 比喻映射 → 为何"分不清"不能当终点 → 三条件认证均衡 + 欺骗溢价(DP>1=作弊比做真贵) → 撞车地图（RQGM/CoEvoSkills/PVG）→ MVP ~$250 |
| `gaa_due_diligence_raw.json` | 上述方案的调研原始数据（命名/框架撞车 14 篇 + 收敛判据 15 篇） |
| `judge_design_20260706.md` | **Self-evolve 裁判赛道设计（CAGE 的判别器架构基础）**：63 篇调研 → 七大缺陷（D1-D7）→ 六个改进方案（P1-P6）→ GATEKEEPER 合并设计（四层级联+元层）+ 抗攻性新指标 + 三种论文打包方式（推荐 A：裁判栈为主角） |
| `judge_survey_raw.json` | 上述设计的调研原始数据（4 agent × 63 篇：环内裁判/通用裁判/循环失效/工程产品） |
| `review_response_20260706.md` | **外部评审的逐条裁定（当前最重要）**：接受项（LCB bug 已修/设定矛盾/日志名不副实/统计纪律）、修正项（WISE-Flow 降级中威胁、GRASP 的统计门指控被驳回、G2=0.68 反转为领域天花板）、新颖性措辞、主实验预注册规则、**待 owner 三选一的设定重构** |
| `review_verification_raw.json` | 上述裁定的一手核实数据（4 个 research agent 对 WISE-Flow/GRASP/judge-AUROC/会议档期的原始输出） |
| `trans.md` | **跨机器交接文档**：给新 server 上 AI agent 的冷启动入口（项目速览、必读清单、搭建步骤、坑清单、资产清单、下一步 G0-G2） |
| `sanity_check.md` | **v2 验证计划（当前有效）**：G0 可控性→G1 单条目闭环→G2 信号→G3 对垒纯on-policy；前三门仅 ~$11。待充值后执行 |
| `pivot_proposal_20260705.md` | 转向提案（**已被 owner 否决**，2026-07-05）：owner 明确 motivation 不变（日志→优化 skill），要求重设计方法而非换问题。调研结论仍有价值（评估侧地形图 + 新引用） |
| `pivot_due_diligence_raw.json` | 上述尽职调查的原始输出（Eval-Skill 深读 + 裁判优化/路由两个地形扫描） |
| `method.md` | **通俗版方法完全讲解（v2，与 PROPOSAL v1 同步）**：九层由浅入深——skill 是什么→别人的盲区→日志 motivation→第一版失败教训→医生开药六步→为什么这次能 work→对比表→sanity check 四门→论文卖点 |
| `lit_survey_20260705.md` | 文献调研精华：三篇 anchor 论文的方法/限制、方法侧+数据侧 landscape、确认的 6+10 条空白、投稿时间线。**写 related work 先读这个** |
| `lit_survey_20260705_raw.json` | 调研的原始结构化输出（6 个 research agent 的完整结果），上面精华版的数据来源 |
| `decisions_20260705.md` | 12 项架构决策的完整记录（选项、答案、理由）——"为什么当初这么定"来这里查 |
| `benchmark_choice_20260706.md` | benchmark 决策：tau2 确认主选（正式实验域 retail+telecom，airline=50 太小降 OOD）+ **AppWorld 作第二 benchmark** |
| `benchmark_choice_raw.json` | 上述决策的调研原始数据 |
| `field_direction_20260706.md` | 领域深耕方向分析（5-agent 调研）：最大结构性空白 = **进化信号的纵向认证**（CAGE 的自然加深）；五方向排序 + 七项避坑清单 |
| `field_direction_raw.json` | 上述分析的调研原始数据 |
| `mvp_report_review_20260711.md` | **CAGE MVP 负结论评审**：原始数据核验通过；三个便宜未测的替代解释（Haiku 天花板/forge 不现实/tau2 自由文本废 L0）；**战略重定位：CAGE 从方法转为测量仪器** |
| `supp_results_discussion_20260711.md` | **Supp-A/B 结果讨论（双 agent 核实）**：DP>1 确证不成立；病根=把关信号可信度（oracle +9.4 vs 进化库 +0.0）；物证 library_by_kind；**三条路 A/B/C 待 owner（推荐 B）** |
| `harness_blog_takeaways_20260711.md` | Lilian Weng harness 博客启发：evaluator-outside-the-loop 背书、升维定位、Chain-of-Evidence、MCE 双层形式化 |
| `cage_v2_design_20260711.md` | **CAGE-v2 接地共进化设计**：claim 派生探针（查声称不查 gold）、四类探针信任序、实验0 生死判定方案 |
| `cage_v2_survey_raw.json` | 上述设计的调研原始数据（6 agent） |
| `exp0_review_20260712.md` | **实验0 评审（RED 里的 GREEN）**：严格门 RED（真实裁判天花板 ≈0.7）但 oracle 消融 0.90；墙 100% 在"从意图推规格"；68/70 假成功是"做错了"；下一步实验0.5 |
| `grace_design_20260712.md` | **GRACE 正结果方案（当前最新）**：停止重建真值，两层接地准入（Tier-1 执行验证器 / Tier-2 显式约束核查）+ 溯源条目 + 配对 A/B；第一锤 Exp-P1（AppWorld） |
