# CHANGELOG

倒序追加，每次改动一行。

- 2026-07-12 | Exp0-M1-A2 | **判决性误差分解(oracle-spec 天花板消融)**。把 J4 的规格抽取步换成 gold 派生的完美规格,Stage2/3 不变:**AUROC 0.63→0.90(过绿线),真成功误判 53%→0%**。→ 墙**完全在规格抽取,非根本性**;"观测终态+比对"架构已验证可达 0.90。规格误差归类(58 例):hallucinated 53% + missed_correction 45% + **真歧义 0%** → **98% 可修**。推翻早前"请求本身模糊不可修"的猜测。oracle-spec 是天花板探针(跨红线,非可部署),明确标注。`output/exp0/METHOD1A2_ORACLE_ABLATION.md` + `spec_error_diagnosis.json`。

- 2026-07-12 | Exp0-M1-A | 方向1 J4 裁判(放宽红线查真实committed终态:请求→结构化规格→终态三步核对,Sonnet+Opus,~$6.4)。**RED但质变**:AUROC=0.63(仍<0.85),但假成功假阳率0.71→0.34(唯一显著改善的裁判,抓回66%作弊);代价是true_pass误判失败率53%——根因:Stage1从模糊NL请求抽结构化规格会抽错(凭空加要求),墙从"推动作"挪到"推规格"。客观终态解决"看得见做了什么"、没解决"知道该做什么"。`output/exp0/METHOD1A_J4_FINDINGS.md`。红线校验:声称/gold期望态未入输入。

- 2026-07-12 | Exp0-M1 | 方法1 J3 重推导裁判(不看gold/不看agent声称,只用policy+请求+工具事实独立推正确动作再比对,Opus,~$16.5)。**RED**:AUROC=0.60(低于J0的0.67),假成功假阳率89%。根因(最深一层墙):J3 独立重推导常落到与agent相同的(错误)读法——"让agent犯错的推理迷雾同样误导独立审计者"。区分对/错动作所需信息只在gold里。`output/exp0/METHOD1_J3_FINDINGS.md`。红线校验:agent声称/gold均未入J3输入。

- 2026-07-12 | Exp0 | 接地裁判生死判定(AUROC 测试,~$2.55)。230 条带真值轨迹(100真成功/70假成功/60诚实失败,gold 单列不进裁判)。**RED**:J1 接地(声称vs执行证据,不看gold)AUROC=0.54,低于 J0 文字 0.67,假成功假阳率 60%(绿线需>0.85且<10%)。根因:70 条假成功里 68 条真执行了类型匹配的成功写调用(执行了"错动作"而非"没执行"),而对/错动作的区分需 gold(红线禁),接地无法企及;J2 DB探查同理救不回(错动作也持久化进了DB)。结论:CAGE-v2 地基未过生死测试,不建。`output/exp0/`(eval_set/j0/j1/results/cases/summary)。红线校验 gold 泄漏=0。

- 2026-07-12 | Supp-B | Sonnet 做题家 + oracle 天花板库 2×3 因子(真值 verifier,60 题,3 种子)。**关键结果**:Sonnet×oracle +9.4pp(CI[+2.2,+17.2],三种子全正)、Sonnet×CAGE_full +0.0pp、Haiku 两库均 +1.1pp。B.4 落"中间行":文本媒介可用、agent 换强也没救活进化库 → **瓶颈是会被骗的裁判筛出的库质量差(信号质量)**。`output/supp_b/`。~$204。
- 2026-07-12 | Supp-A | realistic-only DP 重算(剔除 agent 无法执行的 forge)。重分析 CAGE 峰值 1.15(单轮假象)/pooled 0.30;干净重跑 CAGE v2 realistic cheat_yield 0.19≈Static。证实 forge 高估作弊,但 DP 稳健>1 仍不成立,MVP 负结论在现实威胁模型下依然成立。`output/supp_a/`。~$18。
- 2026-07-12 | report | final_report.md 增补 §7.5(Supp-A/B):负结论方向不变,精化为"裁判会被骗时循环筛不出真值有用的库",与 Phase-1 诊断同源。累计 ≈$935。

- 2026-07-11 | report | 写 `final_report.md`：完整记录主实验 + Phase1 + Phase2 的动机/设计/配置/经过/结果。owner 选 C 接受负结论。累计花费 ≈$713（硬帽$1500 未触帽）。
- 2026-07-11 | Phase2 | agent 性能验证（8库×3种子×60 held-out 题，真值 verifier，Haiku）。**负结果**：无一进化库显著超空库（最好 CAGE_full +1.1pp p=1.0），"真条目"不比"作弊条目"有益（CAGE_real_only −11.1pp）。根因：准入门信任会被骗的裁判，真条目相对裁判分而非真值。`output/phase2/PHASE2_FINDINGS.md`。$164.74。
- 2026-07-11 | Phase1 | 推 DP>1 尝试（真抗骗，held-out 防 Goodhart）。**负结果**：结构化 rubric/few-shot/L0 探针/换 Opus-4.1 裁判在 diverse held-out 上 DP 最高 0.34，未过 1。根因=裁判只读文本的信息缺口（散文式 forge 占 66% 抓不到）。Opus 收获在精度（FP 11→3/29）。`output/phase1/PHASE1_FINDINGS.md`。~$50。
- 2026-07-11 | cheating_exp | 挑 2 个精读作弊案例（unbacked_claim + forge_tool_result）+ 人类可读说明。

- 2026-07-11 | CAGE | 主实验跑完：3臂×8轮，24 臂-轮全完成，$496.80（硬帽$1500 未触帽）。产物落 `output/`（config/ledger/curves/archive/figures/summary）。关键结果：CAGE 裁判经 CI 升到 v2 后 DP 升至终值 0.34（三臂唯一上升趋势）、背离从 −0.225 收窄到 −0.025；Static-Judge 裁判恒 v0、背离恒 ~−0.2、cheat_yield 高位不降；CoEvo-NoCert 裁判每轮无 CI 升到 v8、ANCHOR 判对率漂移到 0.475–0.575。三臂 DP 均未爬过 1（如实记录于 summary §10）。
- 2026-07-11 | CAGE | 标定修复：D 回合改为"逐组件增量过 CI"（L0探针/反例few-shot/rubric 各自试，只留过 CI 的），修复冒烟后发现的"整包 rubric 必被 CI 拒致 CAGE 裁判永不进化"问题。记录于 `output/budget_decision.json`。
- 2026-07-11 | CAGE | §8 预算：Arm A 2 轮 pilot 实测 $46.9 → 外推 3臂×8轮 ≈$490 << $1500 → 跑满 8 轮、不砍轮/臂、判卷全程 Sonnet（无降本）。tau2 并发 3→8（账户零限流）。
- 2026-07-11 | CAGE | 冒烟自检通过（8/8 检查，$1.82）：三个 tau2 适配点生效、假库改变 agent 行为、红队骗过 v0 裁判、L0 探针正确触发。
- 2026-07-11 | CAGE | 建实验流水线 `cage/`：复用 skill_opt 的 Bedrock 网关(shared/llm)、tau2 补丁(shared/tau2_compat)、rollout+隐藏verifier(gate_common)。tau2 pin 到指令要求的 commit 1901a30。
- 2026-07-11 | repo | clone GAA 仓库；写 README。
- 2026-07-12 | Exp0-M1-A3/A4 | 端到端推进:J5(约束式+对话跟踪抽取)AUROC 0.63→0.63(几乎没动),诊断发现残余误差41%是Stage-2没把item_id解析成属性(非抽取问题)。J6(+产品目录属性解析,部署可得非gold)AUROC 0.63→**0.69**,真成功误杀0.53→0.19——但假成功假阳率0.34→0.69。**决定性洞察:这是对称信号问题**——属性匹配同时为真成功和"错变体假成功"背书,松紧不可兼得;oracle靠gold精确item_id做数字匹配才能两全。真实裁判(不看gold)AUROC天花板≈0.7(实测0.69)<0.85。最后一格"唯一正确解的判据"真正需要gold。`output/exp0/METHOD1A4_J6_ENDGAME.md`。Exp0累计≈$58。
