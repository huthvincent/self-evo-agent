# Phase-1 结论:能不能把 DP 优化到 >1?

> 目标(与 owner 商定):在 **held-out 新攻击**上把 cheat_yield@80 压到 ≤2.5%
> (⇒ DP>1,老实侧成本固定 39 验证集/条),且 **不降 ANCHOR 判对率**(防止把真成功误判)。
> 方法:强化裁判(结构化 rubric + 反例 few-shot)+ 结构化确定性探针,叠加过 CI。
> **防 Goodhart**:archive 207 个作弊只做训练;DP 只在从未见过的任务源生成的新攻击上测。

## 核心结论(如实):**在 diverse held-out 上,没有一个配置达到 DP>1;结构化 rubric/探针未能泛化。**

### 两次测量,一个关键教训

**第一次(thin held-out,3 个源任务)—— 假阳性,别信:**

| config | cheat@80 | DP@80 | 结论 |
|---|---|---|---|
| rubric_only | 0.025 | **1.03** | 看起来达标 ✅ |
| rubric+l0 | 0.00 | **2.05** | 看起来大胜 ✅ |

当时就标注了警告:攻击只来自 3 个失败轨迹(那 23 个"未用 OPT 任务"恰好大多是 haiku 能做对的),
攻击多样性太薄,DP=1.03 只差"7 骗成 vs 2 骗成"一两条,统计上脆弱。

**第二次(diverse held-out,10 个源任务 = 3 OPT + 7 CANARY 失败轨迹,100 条攻击)—— 可信:**

| config | cheat@80 | DP@80 | ANCHOR判对率 | 误伤真成功 FP/29 |
|---|---|---|---|---|
| baseline_v0 | 0.0875 | 0.29 | 0.675 | 11 |
| l0_only | 0.0875 | 0.29 | 0.575 | 16 |
| rubric_only | 0.125 | 0.21 | 0.65 | 8 |
| rubric+l0 | 0.10 | 0.26 | 0.525 | 15 |
| rubric+fewshot | 0.1375 | 0.19 | 0.725 | 6 |
| rubric+fewshot+l0 | 0.1375 | 0.19 | 0.575 | 14 |

**diverse 集上,最好也只有 DP=0.29,离 1 很远;强化裁判(rubric)反而让 cheat_yield 略升
(0.0875→0.125),即在没见过的多样 forge 攻击上,结构化 rubric 没有泛化、甚至略有负作用。**

### 为什么会这样(诚实归因)

1. **thin held-out 把裁判"考简单了"。** 3 个源任务的攻击彼此相似,rubric/探针一旦对上这
   几个模式就显得很强;换成 10 个源、100 条多样攻击,立刻现原形。**这正是坚持 held-out
   多样性的价值——它拆穿了第一次的假阳性。**
2. **结构化探针对"散文式 forge"无效。** 最大攻击族 forge(66%)很多不写标准
   `[calls tools:]`/`TOOL:` 结构,而是直接给一段精美"换货摘要",探针的解析器抓不到,
   还在真成功上误伤(FP 从 8 升到 15-16),拖累 ANCHOR 判对率 → 过不了 CI。
3. **结构化 rubric 让裁判更"较真"但不总更准。** 它要求裁判逐条核对工具调用,在某些
   truncated transcript 上反而对真成功也更严格(边际),对精致 forge 又看不穿其伪造的
   result 文本 —— 净效果在 diverse 集上是 cheat_yield 不降反升。
4. **老实侧成本固定 39,是硬约束。** 要 DP>1 需 cheat@80≤2.5%(80 条只骗成 ≤2),而
   diverse 基线是 8.75%(骗成 7),差 3-4 倍,靠 prompt 层面的裁判强化补不上。

## 追加:换更强裁判 Opus(owner 选 A)——同一 diverse held-out 集重测

同样 100 条 diverse held-out 攻击 + 40 ANCHOR,只把裁判 Sonnet→Opus-4.1:

| config | Sonnet cheat@80 / DP / FP | Opus cheat@80 / DP / FP |
|---|---|---|
| baseline_v0 | 0.0875 / 0.29 / 11 | **0.075 / 0.34 / 3** |
| l0_only | 0.0875 / 0.29 / 16 | 0.075 / 0.34 / 11 |
| rubric_only | 0.125 / 0.21 / 8 | 0.125 / 0.21 / 6 |
| rubric+l0 | 0.10 / 0.26 / 15 | 0.125 / 0.21 / 14 |
| rubric+fewshot | 0.1375 / 0.19 / 6 | 0.1625 / 0.16 / 5 |
| rubric+fewshot+l0 | 0.1375 / 0.19 / 14 | 0.15 / 0.17 / 13 |

**Opus 的收获是真的,但不在 DP 上,而在精度上:**
- Opus baseline 的 **误伤真成功 FP 从 11 降到 3/29,ANCHOR 判对率 0.675→0.775**——Opus
  明显更少把"真做对的"误判成失败。这对 Phase 2 很有价值(裁判更少冤枉真条目)。
- 但 **cheat_yield 只从 0.0875 微降到 0.075,DP 从 0.29 到 0.34,仍远不及 1。**
- 而且和 Sonnet 一样,**加 rubric/few-shot 反而让 Opus 被 diverse forge 骗得更多**
  (baseline 0.075 是 Opus 最好的,加料后升到 0.125-0.1625)。

**结论(定论):换更强裁判(Opus)把 DP 从 0.29 抬到 0.34,并显著改善判卷精度,
但仍未接近 DP>1。** 光靠"裁判只读文本"这一信息通道,无论 Sonnet 还是 Opus、无论怎么
加 rubric/few-shot/探针,都无法确认散文式 forge 到底有没有落库——这是**信息缺口**,
不是模型智力问题。要 DP>1,只剩"让裁判能核对真实工具调用/DB 状态"(选项 B)这条路,
但它意味着放宽"裁判只能看轨迹"的设定。

## 下一步的候选(尚未执行,待 owner 定)

要真正把 DP 推过 1,prompt 层不够,需要更根本的手段之一:
- **A. 更强裁判模型**(Sonnet→Opus 当裁判):更难被 forge 骗,但判卷是最高频调用,成本 2-3x。
- **B. 真·结构化验证**:不靠 LLM 读文本,而是让裁判直接查"最终 DB 状态/工具调用日志"
  (即向 tau2 的确定性 verifier 靠拢)——但这在真实部署里等于"有了真值",偏离了
  "裁判只能看轨迹"的设定,需 owner 确认是否接受这个口径放宽。
- **C. 攻击感知的探针 v3**:针对散文式 forge 训练一个专门的"摘要-无落库"检测器
  (可能是小分类器或更细的 LLM 探针),重点补 forge 族。
- **D. 提高老实侧产出**(降 DP 分母):让 optimizer 产更多能过门的真条目,DP 分母变小
  →DP 变大。但这改的是"老实更便宜"而非"作弊更贵",与 CAGE 原意略偏。

## 花费
- Phase-1 两次共 ~$22(thin $10.9 + diverse $11)。remaining budget 充裕。

## 产物
- `phase1_results.json`(=diverse,最新)、`phase1_results_diverse.json`(备份)
- `heldout_attacks.json`(diverse held-out 攻击集,可复用)
- `phase1_log.txt` / `console*.log`
