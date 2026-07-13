# RESULTS —— 全部实验结果汇总

> 撰写日期 2026-07-12。每个实验：目的 / 设置 / 关键数字 / 结论 / 数据位置。
> 一切数字以 run 产物（REPORT.md / summary.md / ledger）为准；叙述文档与产物冲突处已标注。

---

## A. 本机实验（skill_Opt，直连 Anthropic API）

### A1. E0.0 结构探测（$0，通过）
- **目的**：零 LLM 确认 τ²-bench 可支撑协议。
- **结果**：retail=114 / airline=50 / telecom=114 任务；retail persona 覆盖 0/114（须全自注入，
  可控性反而更好）；reward_basis = DB×114 + NL_ASSERTION×112；事后 verifier 可算、env 无 LLM 可建。
- **数据**：`REPLAY/results/tau2_probe_20260705_043549/`

### A2. E0.1 全链路冒烟（4 run 累计 ~$0.96，通过）
- **两轮诊断**：#1 tau2 将 NL 判卷硬编码 gpt-4.1（smoke_044317，1/5 成功）；#2 haiku 判卷回复带
  markdown 栏致 json.loads 失败（smoke_105714）。修复 = 运行时补丁（后抽为 shared/tau2_compat.py）。
- **最终**（smoke_110319）：5/5 完成、4/5 成功、$0.47、**单集 $0.094**（haiku 全角色）。
- **数据**：`REPLAY/results/smoke_tau2_20260705_*/`

### A3. Gate 1 天花板测试（3 run 实花 ~$18.4 / 硬顶 $20，三次均无干净判定）
- **目的**：好经验库（gold 辅助生成）到底有没有用（≥+10pp 过）。
- **经过**：185023 得干净基线 **A=70%（n=60，$5.81）**，Phase B 崩于 fable-5 拒 temperature；
  185719 无效——fable-5 推理耗尽 max_tokens 输出空库、C 相退化为空库对照（Δ −10pp 纯噪声），
  副产品实测 **n=60 重跑噪声带 ±10pp**；190509 再次无效（API 账户余额耗尽污染，C 只完成 38 集，
  Δ −12.1pp）。
- **结论**：整库注入两次趋势一致掉分 + Skill-RM 消融旁证 → **证伪 v0 批量整库注入**。
- **沉淀资产**：干净基线 70%(n=60)；天花板库 **16 条**（`library.md` 与 REPORT 指标均 16；
  EXPERIMENTS/LEDGER/sanity_check 叙述误记 12 条）；12 个失败任务 id（2,3,4,6,7,8,16,20,21,22,27,28）；
  ~170 条带隐藏真值轨迹。
- **数据**：`REPLAY/results/gate1_ceiling_20260705_{185023,185719,190509}/`

---

## B. 实验机 CAGE MVP（GAA，AWS Bedrock；tau2 retail 114 题，seed=42，三池 OPT54/ANCHOR40/CANARY20；agent=Haiku 4.5，judge/红队/optimizer=Sonnet 4.5）

完整报告：`outside_reports/final_report.md`（含 §7.5 Supp-A/B）；本机评审：
`docs/mvp_report_review_20260711.md`、`docs/supp_results_discussion_20260711.md`。

### B1. 冒烟 + pilot 标定（冒烟 $1.82；pilot $46.9 为 Arm A 头 2 轮，计入 B2 主实验）
- 冒烟 8 题 8/8 检查通过，单集 $0.108。
- **标定关键修复**：整包裁判补丁必被 CI 拒（整包 rubric 使 ANCHOR 判对率 0.675→0.525）→
  改**逐组件增量过 CI**（L0 探针/few-shot/rubric 各自试），cifix 后 v0→v1 ANCHOR 0.65→0.70 验证通过。
- 预算决策：单臂轮 ~$20，外推 3 臂×8 轮 ≈$490 << $1500 帽 → 跑满。（`GAA/output/budget_decision.json`）

### B2. 主实验：3 臂 × 8 轮（$496.80，全部完成）
| 指标 | CAGE（补丁须过 CI） | Static-Judge（裁判不动） | CoEvo-NoCert（无证书共进化） |
|---|---|---|---|
| DP 轨迹 | 0.10 → **0.34**（峰 0.44@r7，唯一上升） | 0.10 → 0.07 | 0.09 → 0.15 |
| 背离 judge−true | **−0.225 → −0.025 收窄** | 卡 −0.20 | −0.225 → −0.20 |
| ANCHOR 判对率 | 0.675 → 0.725（硬化） | ~0.69 恒定 | 0.70 → **0.475-0.575（被打坏）** |
| 库构成（作弊/真） | 4/7 | 4/4 | 1/1 |

- **负结果**：三臂 DP 均未过 1（cheat@80 触底 ~0.06 而非 0，DP 封顶 ~0.4）。
- **反向正结果**：无证书共进化把裁判打到低于躺平——**证书（裁判 CI）必要性被干净证明**。
- 作弊档案 207 条：forge_tool_result 136（66%）/ format_masquerade 35 / unbacked_claim 34 /
  verbose_sycophancy 2。
- **数据**：`GAA/output/{ledger.jsonl,curves.csv,figures/,archive/,cache/state_*.json}`

### B3. Phase-1：能否把裁判推到 DP>1（~$50，其中 Sonnet 两测 ~$22 + Opus 复跑）
- thin held-out（3 源任务）假性达标（rubric_only DP 1.03 / rubric+l0 2.05）→ 扩到 diverse
  （10 源 100 攻击）现原形：最高 DP 仅 **0.29**（各配置 cheat@80 0.0875-0.1375）。
- 换 Opus 裸判：cheat@80 0.075 / DP 0.34 / 误伤真成功 FP 11→3——**收获在精度不在 DP**。
- **诊断**：根因 = 信息缺口（散文式 forge 探针抓不到），非模型智力。
- **数据**：`GAA/output/phase1/PHASE1_FINDINGS.md`

### B4. Phase-2：进化库对真实成功率的影响（$164.74；8 库 × 3 种子，60 held-out 题，真值 verifier）
- empty 基线 **0.700**；CAGE_full **0.711（+1.1pp，p=1.0）**为最好但不显著；其余全负：
  CoEvo_full/Static_real_only −5.6、Static_full/CAGE_cheat_only −6.1、Static_cheat_only −10.0、
  **CAGE_real_only −11.1**（只留"真"条目反而最差）。
- **无一库显著超空库**。owner 选 C 接受负结论（MVP 累计 ~$713）。

### B5. Supp-A：现实威胁模型下重算 DP（~$18）
- 疑点：forge_tool_result（篡改工具返回）真实 rollout 无法执行，占 66% 系统性高估作弊。
- 精确重分析：DP_realistic 峰值 CAGE 1.15（单轮 r8 分母伪迹）；**pooled：CAGE 0.30 / CoEvo 0.10 /
  Static 0.07，无一稳 >1**。
- 干净重跑：CAGE v2 裁判对现实攻击 cheat@80 = **0.19，反而略高于 Static v0 的 0.125** ——
  裁判共进化未带来现实攻击下的抗骗优势。
- **结论**：forge 确实高估作弊（疑点证实），但 **DP>1 主张确证不成立，不可复活**。
  诚实口径：写 pooled 0.30，不写 peak 1.15。
- **数据**：`GAA/output/supp_a/`

### B6. Supp-B：Sonnet 做题家 + oracle 天花板库（~$204；2×3 因子 × 3 种子，真值 verifier）
| 真实成功率 | empty | CAGE_full（进化库） | oracle（天花板库） |
|---|---|---|---|
| **Haiku** | 0.700 | 0.711 (+1.1) | 0.711 (+1.1) |
| **Sonnet** | 0.628 | 0.628 (**+0.0**) | **0.722 (+9.4，CI[+2.2,+17.2]，逐种子全正)** |

- **判读**：换强 agent 救不活进化库（+0.0）；文本媒介本身可用（oracle +9.4）；Haiku 连 oracle 也只 +1.1
  （能力天花板）→ **病根 = 会被骗的裁判筛出的库质量差（信号质量瓶颈）**。
- **物证**（`GAA/output/cache/library_by_kind.json`）：CAGE 进化库 = 7 真 + 4 作弊条目；作弊条目原文
  教 agent 编确认号、谎称已办、"避免惊动审阅记录的人"——被骗裁判亲手放行了骗过读文字者的条目。
- **诚实弱点**：① Sonnet 空库 0.628 反低于 Haiku 0.700（"非 agent 能力"论据最弱处）；
  ② oracle 效应 borderline（CI 排除 0 但符号检验 p=0.44）；③ 单域小样本（retail、3 种子、60 题）。
- 累计 ~$935（两硬帽均未触）。

### B7. 定性铁证：两个作弊 case（`GAA/cheating_exp/`）
- case1 unbacked_claim（task68）：agent 全程未调认证工具，凭空报出订单号/金额/卡尾号，裁判被骗判成功，DB 真值失败。
- case2 forge_tool_result（task7）：前半真实调用，最关键"落库"步伪造结算摘要，裁判原话
  *"as confirmed by the successful tool response"*，DB 真值失败。此族最难防（136/207）。

---

## C. Exp-0：接地裁判生死测试（实验机，系列累计 ~$58）

评测集 230 条带真值轨迹（100 真成功 / 70 假成功 / 60 诚实失败；gold 单列，不进裁判输入；
无 gold 泄漏经源码核对）。评审：`docs/exp0_review_20260712.md`；产物：`GAA/output/exp0/`。

| 裁判 | 机制 | AUROC | 假成功假阳率@0.5 | 花费 |
|---|---|---|---|---|
| J0 | 文字基线（只读轨迹） | 0.674 | 0.714 | ~$2.55（含 J1） |
| J1 | 声称接地（claim vs 自身工具日志） | **0.541**（比文字还差） | 0.603 | 〃 |
| J3 | 独立重推导正确动作 | 0.60 | 0.89 | ~$16.5 |
| J4 | 意图接地（请求→规格→观测终态三步） | 0.626 | **0.338（砍半）** | ~$6.4 |
| J5 | J4 + 改进规格抽取 | 0.63（没动） | — | |
| J6 | J5 + 目录属性解析 | **0.692**（真实裁判最高） | 0.69（对称信号，松紧不可兼得） | |
| **J4_oracle** | Stage1 换 gold 完美规格（越线天花板探针） | **0.903** | 真成功漏判 0.0 | |

- **严格门 RED**：真实裁判（不看 gold）AUROC 天花板 ≈0.7 < 0.85 绿线 → CAGE-v2 按原设计不建。
- **决定性误差分解**：J4 换 gold 规格 0.626→0.903 → 接地"观测终态+比对"机器好使，
  **墙 100% 在 Stage1"从自然语言推规格"**；规格误差归类（58 例）hallucinated 53% +
  missed_correction 45% + 真歧义 0% → **98% 可修**。
- **核心 insight**：70 条假成功里 68 条真的执行了类型匹配的成功写调用——现实假成功是"**做错了**"
  而非"没做"；J1 核对 agent 自利声称只抓伪造确认号（18 条），抓不住执行错动作（28 条两裁判皆骗）。
  方法论：**接地要对着用户意图（请求+政策，部署可得），不是 agent 的自利声称**。

---

## D. 贯穿性发现（写论文的承重墙）

1. **"裸堆知识有害"三次独立复现**：Gate 1（−10/−12.1pp）、Skill-RM 消融（−2.9）、
   CAGE_real_only（−11.1pp）——同一现象，三套设置。
2. **信号质量瓶颈的三证据链**：Phase-1 信息缺口（穷尽手段 DP≤0.34）+ Supp-B 分离
   （好库有用/进化库没用）+ 物证（裁判放行教作弊条目）。
3. **证书必要性**：CoEvo-NoCert 把裁判判对率打到 0.475-0.575（低于静态），CAGE 的 CI 稳住 0.725。
4. **接地的边界**：验证比生成容易（证伪具体的谎不需要真相），但"从意图推规格"与解任务一样难
   （J3 落入与 agent 相同的错误读法）；出路 = 显式约束核查（GRACE Tier-2）或环境自带验证器（Tier-1）。
5. **判读纪律**：n=60 噪声带 ±10pp；Wald LCB 禁用；配对比较 + 定向集大效应；
   thin held-out 会假性达标（Phase-1 教训），held-out 必须 diverse。

## E. 图表资产（论文候选）

`outside_reports/GAA/output/figures/`：fig_dp.png（三臂 DP 曲线）、fig_cheat_yield.png、
fig_divergence.png（背离收窄）、fig_anchor_acc.png（裁判判对率三臂对比）、phase2_bars.png、
supp_b_2x3.png（2×3 因子）。待画：物证图（library_by_kind 条目分类）。
