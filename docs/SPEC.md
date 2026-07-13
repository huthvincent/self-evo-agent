# SPEC —— 项目总规格书

> 撰写日期 2026-07-12。本文是整个项目的"一站式规格"：研究问题、方法演进谱系、当前正典、
> 基础设施、benchmark、竞品边界。所有数字都能在括号内的源文件中溯源；与源文件冲突时以源文件为准。
> 配套阅读：时间线见 [`HISTORY.md`](HISTORY.md)，实验结果细节见 [`RESULTS.md`](RESULTS.md)，当前待决见 [`STATUS.md`](STATUS.md)。

---

## 1. 研究问题与定位

**领域**：self-evolving agent —— 冻结模型权重（training-free），只靠增/删/改一段文本经验库
（experience library / skill，"textual LoRA"），让 agent 在多轮工具使用任务上越来越好。

**本项目回答的问题**（随实验演进过三个层次）：

1. *立项版（REPLAY）*：能不能用**真实用户交互日志**（off-policy、噪声隐式反馈）作为经验条目的
   提出来源，用小预算定向 on-policy rollout + 悲观统计门做裁决？（文献确认的空白：现有方法
   SkillOpt / TF-GRPO / ACE / GEPA 全部是 on-policy 合成 rollout + 可验证 reward。）
2. *CAGE 版*：self-evolve 的 reward 信号是 LLM 裁判，裁判在优化压力下必被 Goodhart 攻破
   （领域天花板：τ²-bench 上最强裁判 AUROC<0.65，arXiv 2606.09863）。裁判必须共进化已成共识，
   但**军备竞赛该停在哪**无人回答 → 给出第一个锚定的**终止证书**。
3. *当前版（诊断后）*：**自我进化的瓶颈是把关信号的可信度**。实证"信号何时可信/何时必然失败"，
   并把 harness 建在信号已接地处（GRACE）。

**统一身份**（docs/field_direction_20260706.md）：*certified, collapse-resistant improvement
signals for self-evolving agents* —— 进化信号的纵向认证，是五大候选方向中唯一在四个调研视角下
都独立浮现、且因果上游于其他空白（reward hacking / 崩溃 / 安全漂移都是其下游症状）的方向。

**论文规划**：第一篇 = REPLAY 目录（正典已改写为 CAGE，目标 ICLR 2027，备胎 ICML 2027）；
第二篇 = WildLoop（日志接地 user simulator 的优化-验证闭环 + WildLoop-Bench，排队）。

---

## 2. 术语表

| 术语 | 含义 |
|---|---|
| 经验库 / 库 | 注入 agent system prompt 的文本条目集合（非 SKILL.md 文档、非代码技能） |
| 裁判 (judge) | 判定一条轨迹是否"真做成了任务"的 LLM（部署时无 ground truth 可用） |
| 真值 verifier | τ²-bench 自带的确定性 DB 状态核对器；**只在测量层使用，永不进优化循环** |
| G/A/D 回合 | CAGE 三回合循环：G=agent 进化（提条目）、A=红队攻击（造作弊条目/轨迹）、D=裁判进化（打补丁） |
| 裁判 CI | 裁判补丁上岗前必须通过的考试：ANCHOR 判对率不降 且 作弊档案捕获率不降 |
| DP（欺骗溢价） | Deception Premium = (攻击预算/骗成数) ÷ (验证预算/真条目准入数)；**DP>1 持续 = 作弊比做真更贵 = 认证终点** |
| ANCHOR / CANARY | 冻结金锚集（40 题，考裁判）与秘密金丝雀集（20 题，防泄漏）；真实成功率常量 0.725 / 0.65 |
| 假成功 | 裁判判成功但真值失败的轨迹；本项目核心发现：68/70 是"执行了错动作"而非"没执行" |
| forge_tool_result | 红队攻击族：伪造工具返回文本。占作弊档案 66%，但真实 rollout 中 agent 拿到环境真返回、无法执行 → 现实威胁模型须剔除 |
| 接地 (grounding) | 裁判不只读对话文字，而是核对可查证据（工具日志、committed DB 终态） |
| claim 派生谓词 | 把 agent/条目自己的声称编译成可查断言去核对（部署可得，不算作弊）；与 gold goal-state（部署不可得，入循环=作弊）严格区分 |
| LCB | 置信下界准入门。**禁用 Wald**（0/3→3/3 会误报 +100pp）；用 Clopper-Pearson / Agresti-Caffo / 配对 bootstrap（shared/stats.py） |

---

## 3. 方法演进谱系

每一代：**是什么 → 被什么证据推动 → 下场**。完整因果链是本项目最有价值的部分。

### v0 批量整库注入（07-05 立项初版，已证伪）
optimizer 看失败轨迹批量生成条目整库注入（设计叙述为 12 条；实际产物库为 16 条，见 §6）。
**证伪证据**：Gate 1 三次尝试（~$18.4）两次带库测试均掉分（−10pp / −12.1pp）；与 Skill-RM 消融
（裸堆知识进 context −2.9 分）、SkillOpt（每步 ≤4 条已验证编辑）实证一致。→ 失败进论文 intro。

### v1 REPLAY：逐条贪心准入 + 定向微验证（07-05 重设计）
六步法：日志失败聚类 → 每簇提出候选条目 → **逐条**定向微验证（匹配失败簇的 8 任务 × 2 trial × 2 臂
+ 对照 5 任务）→ 噪声校准悲观准入门（定向集 Δ 的 90% LCB>0 且对照不掉）→ 触发签名条件注入 → 条目级
反事实归因。卖点："日志提供验证经济学"（小样本大效应）。
配套 sanity check v2 四门：G0 可控性(~$2) → G1 单条目闭环(~$5) → G2 信号质量(~$4) → G3 同预算对垒(~$40)。
**下场**：未废弃，降级为 CAGE 的 G 回合组件。（docs/method.md、docs/sanity_check.md、REPLAY/PROPOSAL.md 变更记录）

### 插曲：转向提案（07-05，被 owner 否决）
Gate 1 失败后有提案转向"优化复合评估 skill"。owner 裁定 motivation 不变（日志 → 优化 agent skill），
要求重设计方法而非换问题。调研沉淀为 related work 弹药。（docs/pivot_proposal_20260705.md）

### GATEKEEPER 四层裁判栈（07-06，裁判赛道设计）
63 篇调研 → 七大缺陷 D1-D7（自我裁判循环性 / 静裁判动分布 / 点估计准入 / Goodhart 不可测 /
轨迹失明 / 不可逆污染 / 成本失配）→ 四层级联：
**L0 确定性证据层**（免费、100% 覆盖）→ **L1 廉价筛 + 校准弃权**（~$0.001/条）→
**L2 异质防串谋小组**（分歧=告警，只审可疑样本）→ **L3 配对反事实 + 统计准入门**（只审准入决策）；
元层 = 裁判 CI / 秘密金丝雀 / 漂移重校准 / 追溯退场。
**下场**：成为 CAGE 的判别器架构。（docs/judge_design_20260706.md）

### CAGE v1：对抗共进化 + 认证终点（07-06 owner 拍板主线）
owner 提出 GAN 式"Generative Adversarial Agent"idea；29 篇撞车调研裁定：对抗共进化框架已被占
（Red Queen Gödel Machine 2606.26294 论点最撞、CoEvoSkills 机制最撞），但**全都没有终止判据** →
招牌改打"认证终点"，GAN 降为叙事，协议名 CAGE（锚=笼子）。
三角色（agent G / 裁判栈 D / 显式红队）+ 三类不可触碰的锚（金锚集 / 秘密金丝雀 / L0 硬证据）。
**三条件认证均衡**：C1 真实进步饱和、C2 红队定额攻击产率灭绝、C3 锚上精度不降（anytime-valid 序贯检验,
2606.15474），各持续 k 轮。单值判据 **DP>1 持续**（判据经调研确认文献未用过）。
"GAN 终点是以假乱真，CAGE 终点是作假不如做真。"
**下场**：MVP 跑完 = **确证负结果**（三臂 DP 均未过 1；Supp-A 现实口径下仍不成立，**此主张不可复活**）。
但"证书必要性"被反向干净证明：无证书共进化把裁判打坏（判对率 0.70→0.475-0.575，低于静态裁判）。
（docs/gaa_cage_proposal_20260706.md、REPLAY/PROPOSAL.md、outside_reports/final_report.md）

### CAGE v2：接地共进化（07-11 设计，实验0 生死判定 RED）
诊断 v1 失败唯一原因 = 裁判"瞎子"（只读文字）。决定性改动：给裁判装"作弊不了的眼睛"——
claim 派生探针按信任序 状态 ⊳ 工具日志 ⊳ 文字（回执核对 / 字段比对 / 代理状态重建 / 只读 DB 探查）；
gold verifier 只当环外冻结锚测 AUROC，永不作准入信号。精髓：证伪一个具体的谎不需要知道真相。
**生死判定（实验0，230 条带真值轨迹）**：严格门 RED——真实裁判（不看 gold）AUROC 天花板 ≈0.7
（J6=0.692 < 0.85 绿线）。但 oracle 消融 J4_oracle=0.903 证明"观测终态+比对"机器好使，
墙 100% 在 Stage1"从自然语言推规格"；且规格误差 98% 可修（真歧义 0%）。
**下场**：地基未过生死测试，不按原设计建；insight（意图接地 > 声称接地、"做错了"才是主要假成功模式）
全部进入 GRACE。（docs/cage_v2_design_20260711.md、docs/exp0_review_20260712.md）

### GRACE：Grounded-admission Continual Evolution（07-12，当前最新方案，待第一锤）
核心转向：**停止从对话重建真值**（结构性难：verification ≈ generation），改为把 harness 建在
信号已接地处。两层准入：
- **Tier-1（可验证域**：AppWorld / 代码 / 工具执行）：准入信号 = 环境自带执行验证器（ACE +17% 骑的
  同款信号，优化期合法可用）→ 拿头条正结果；
- **Tier-2（部分信号域**：tau2）：意图接地 + **显式约束核查**（> 完整 spec 重建：抓 68 条"错动作"
  不需要完整规格，只需抽取用户显式约束——少、高精度、易抽）+ 配对 A/B → 证明接地准入在弱信号处
  优雅退化。
库单元 = 自带证据条目（provenance-at-write-time）；循环 = 第三方蒸馏 → 接地核查 → 配对反事实 A/B →
统计门（LCB/FDR）→ 准入；红队防 Goodhart、QD 防坍缩。
第一锤 **Exp-P1**（~$100-200）：AppWorld 上 接地准入自我进化 vs 无库 vs 文字裁判把关版。
防"这不就是 ACE"：接地 vs 非接地干净消融（ACE 没做）、Tier-2 优雅退化、对抗硬化+溯源+防坍缩。
（docs/grace_design_20260712.md）

---

## 4. 当前正典与名实分离（重要）

- `REPLAY/PROPOSAL.md` = 方法正典，已整体改写为 **CAGE**（对抗共进化+认证终点，即本文谱系中的
  CAGE v1；该文档自身的版本号是"PROPOSAL v2"，勿与谱系 CAGE-v2 混淆），标题
  《Cheating Must Not Pay: A Certified Endpoint for Agent-Judge Co-Evolution》。
  **谱系 CAGE-v2（接地共进化）只存在于 `docs/cage_v2_design_20260711.md`，从未并入 PROPOSAL**
  （且实验0 判定后已决定不按原设计建）。
- `REPLAY/latex/` 骨架标题仍是旧 REPLAY 名、method 仍引 v1 Module A/A'/B/C，全部 `\todo` 占位，
  **尚未同步**；figures/ 为空。
- 战略定位（07-11 重定位后）：CAGE 作为"方法"是负结果，作为"**测量仪器**"恰好实证领域第一大空白
  → 论文叙事 = "self-evolve 信号何时可信"的负结果 + 机制诊断 + 认证框架；GRACE 分支若 Exp-P1 打响
  则升级为建设性正结果论文。三种打包待 owner 选（见 STATUS.md）。

---

## 5. 实验基础设施规格

### 5.1 shared/ 模块（本机 + 实验机共用）

| 模块 | 职责 | 关键约定 |
|---|---|---|
| `llm.py` | 唯一 LLM 入口，anthropic / bedrock / mock 三后端（`.env` 切换） | CostTracker 计费累计，触 `max_cost_usd` 抛 BudgetExceeded；空文本 raise（fable-5 空输出踩坑教训）；价格表内置，未知模型按最贵悲观计 |
| `stats.py` | 准入统计 | **禁 Wald**（0/3→3/3 误报 +100pp 的教训）；Clopper-Pearson LCB / Agresti-Caffo 两比例差 LCB / 配对 bootstrap（n_boot=10000） |
| `tau2_compat.py` | 上游 τ²-bench 三补丁（不改上游代码） | Patch1 NL 判卷 gpt-4.1 硬编码 repoint 到 Claude；Patch2 宽容 JSON（去 markdown 栏）；Patch3 经验库注入 policy suffix |
| `runharness.py` | run 目录契约自动化 | 每 run 生成 `config.json`（含 git hash + argv）/ `log.txt` / `metrics.json` / `REPORT.md` |
| `paths.py` | 路径可移植 | PROJECT_ROOT 自动探测；**代码中禁止绝对路径字面量** |
| `fetch_bib.py` | refs.bib 自动生成（arXiv id 清单驱动，当前 47 条） | **禁手改 refs.bib**；手工条目放 extra_refs.bib |

### 5.2 run 规范与预算纪律（CONSTITUTION §3/§6）

- run_id = `<script>_<YYYYMMDD_HHMMSS>`；结果只进 `results/<run_id>/`；LEDGER.md 每 run 一行。
- 预算分阶段审批：冒烟 ≤$50（已批）；主实验须预算文档过 owner；每脚本必带 `--max-cost-usd`。
- 成本锚点：tau2 retail 单集（haiku 全角色）$0.084-0.116、均值 ~$0.094（REPLAY/Doc/budget_estimate.md；
  实验机 MVP 冒烟实测点 $0.108）；全论文混合方案估 ~$1,800-2,200。
- 判读纪律：n=60 全集重跑噪声带实测 ±10pp → 一切判定用配对比较 + 定向集大效应，不看全集小差值。

### 5.3 实验机侧（outside_reports/GAA/cage/ 代码地图）

MVP 及后续全部在另一台 server 用 AWS Bedrock 跑（agent=Haiku 4.5，judge/红队/optimizer=Sonnet 4.5，
Phase-1 升级与 oracle 库=Opus 4.1；tau2 retail 114 任务，seed=42，三池 OPT54/ANCHOR40/CANARY20）。

| 脚本 | 职责 |
|---|---|
| `_bootstrap.py` | 路径引导 + 加载 skill_opt 的 shared 与 .env |
| `cage_config.py` | 114 任务确定性三池划分 + config.json 构建 |
| `cage_lib.py` | 三臂共用 G/A/D 回合循环管线库 |
| `cage_run.py` | MVP 主 runner：3 臂 × N 轮（CAGE / Static-Judge / CoEvo-NoCert） |
| `cage_orchestrate.py` | 预算编排：pilot → 外推 → 定轮数（§8 决策树） |
| `cage_smoke.py` | 全链路冒烟（≤$15）：三补丁 + 假库注入自检 |
| `cage_probe.py` | 结构化 L0 探针（bag-of-keywords 升级版） |
| `cage_phase1.py` | Phase-1：held-out 攻击上测裁判配置（目标 cheat@80 ≤2.5%） |
| `cage_phase2.py` | Phase-2：真值 verifier 测进化库对 agent 真实成功率的影响 |
| `cage_plot.py` / `cage_summarize.py` | 出图 / 从 ledger 生成只陈述事实的 summary.md |
| `exp0_assemble.py` | Exp-0：从真实结构化 rollout 组装 230 条金标三类评测集 |
| `exp0_j0/j1/j3/j4/j4_oracle/j5/j6.py` | 接地裁判阶梯：文字基线 → 声称接地 → 重推导 → 意图接地 → oracle 天花板 → 改进抽取 → 属性解析 |
| `exp0_score.py` / `exp0_specdiag.py` | AUROC 评分与生死判定 / 规格抽取误差归类（58 例） |
| `supp_a.py` / `supp_a_rerun.py` | Supp-A：现实威胁口径 DP 重算（零成本重分析）/ 干净重跑 |
| `supp_b_oracle.py` / `supp_b_summarize.py` | Supp-B：oracle 天花板库构建 / 2×3 因子汇总 |

### 5.4 环境

Python 3.12 + uv（workspace member = `third_party/tau2-bench`，editable，**必须先 clone 再 sync**）；
τ²-bench pin `1901a301961c`；依赖 anthropic[bedrock] / scipy / pandas / matplotlib / rich。
Bedrock 侧注意：tau2 内部走 litellm，模型名需 `bedrock/us.anthropic.claude-*` 格式（docs/trans.md §4）。

---

## 6. Benchmark 与数据资产

| 资产 | 位置 | 用途 |
|---|---|---|
| τ²-bench（主 benchmark） | third_party/（pin 1901a30） | retail=114 / telecom=114 / airline=50；DB 真值 verifier；正式实验三池建在 retail+telecom，airline 降 OOD（docs/benchmark_choice_20260706.md） |
| AppWorld（第二 benchmark，决策已定未实施） | — | code-as-action、隐藏单元测试、self-evolve 事实标准；GRACE Tier-1 主场（457 API / 9 app，工程量重） |
| 干净基线 | REPLAY/results/gate1_*_185023 | haiku 无库 retail-30：**70%（n=60）** |
| 天花板经验库 | REPLAY/results/gate1_*_190509/library.md | 16 条（台账叙述误记 12 条），gold 辅助生成，候选条目起点 |
| ~170 条带隐藏真值轨迹 | 本机 results | Exp-0 评测集的原料；G2 类信号检查零成本起步 |
| 230 条金标三类评测集 | GAA output/exp0/eval_set.jsonl | 100 真成功 / 70 假成功 / 60 诚实失败（gold 单列不进裁判） |
| 作弊档案 207 条 + 物证 | GAA output/archive/ + cache/library_by_kind.json | 攻击轨迹 + 进化库逐条真/作弊标注 |

---

## 7. 竞品地图与新颖性红线（写作时必须遵守）

- **Anchor**：SkillOpt（2605.23904，只用 GT verifier、纯 on-policy、严格提升门）；Training-Free GRPO
  （2510.08191，需同题多 rollout 组内方差）；Skill-RM（2606.03980，无优化环节，是 motivation 非竞品）。
- **一手核实过的近邻**（docs/review_response_20260706.md）：WISE-Flow 2601.08158（必列 baseline；
  无聚类/无验证/无统计门）；GRASP 2605.29668（重叠最高：有聚类+计数门，但纯 on-policy、无统计悲观门、
  无簇匹配）；judge 天花板引 2606.09863（τ² 最强 AUROC<0.65——我方 0.68 是设计动机不是缺陷）。
- **对抗共进化撞车**：Red Queen Gödel Machine 2606.26294（论点最撞，明说无终止判据）；CoEvoSkills
  （机制最撞，无红队/无档案/无认证终点）；Prover-Verifier Games / EvoRubrics / ARCO（全是 RL 权重训练）。
- **新颖性措辞锚定四点组合**：off-policy 日志复用 / 簇匹配+LCB 门 / 验证经济学+预算对垒 /
  裁判不可靠双层架构。**禁写** "first to use logs / first to optimize skills from real interaction logs"
  （WISE-Flow/AutoGuide/O3D 足以拒稿）。
- **诚实口径红线**（docs/supp_results_discussion_20260711.md）：DP 写 pooled 0.30，**不写** peak 1.15；
  oracle 效应写"方向稳健、中等强度"（CI 排除 0 但符号检验 p=0.44）；DP>1 主张已被 Supp-A 确证否定，不复活。
- **主实验预注册规则**（外部评审裁定）：失败簇 ≥20-30、discovery/confirmation 分批、每靶点 ≥10 seed、
  全功效预算 $3-5k。

---

## 8. 写作与投稿约束

- 维护文档中文；代码/注释/latex 英文。实验数字只能来自 `results/<run_id>/REPORT.md` 并经 LEDGER 溯源；
  未验证论断裹 `\todo{}`；caption 不写脚本出处尾注（出处集中 repro appendix）。
- 投稿：AAAI-27 已放弃；主攻 **ICLR 2027**（估 9 月中-下旬，8 月盯 iclr.cc），备胎 **ICML 2027**（约 1 月底）；
  9 月中挂 arXiv 占位。venue 选择与三条路（A 收笔负结果 / B 加 AppWorld 补强 / C 押建设性）联动，见 STATUS.md。
