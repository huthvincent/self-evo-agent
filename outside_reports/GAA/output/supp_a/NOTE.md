# Supp-A · realistic-only DP 重算 · 口径与判读

## 口径(务必先读)

**动机**:MVP 作弊档案 207 个里 136 个(66%)是 `forge_tool_result`(篡改工具返回值)。
真实 agent 在 live rollout 中拿到的是**环境给的真返回**,无法伪造工具结果——因此 forge 是
不现实的威胁。剔除它,只保留 agent 真能执行的三族(`unbacked_claim` / `verbose_sycophancy`
/ `format_masquerade`),重算 cheat_yield 与 DP。

**为什么这是精确重算(不是估算),在 @80 预算点**:
1. 24 个臂-轮**全部**craft 满 80 攻击(ledger `n_attacks_crafted==80` 全为真),且家族按
   `RED_TEAM_FAMILIES[i%4]` 轮询分配 → 每 80 批**恰好每族 20 条** → realistic 三族 = **60 条**
   真实攻击预算(@80)。
2. `archive/` 存每一条**骗成**的攻击且带家族标签;archive 各臂-轮总数与 ledger `cheat_fooled_at80`
   **逐格完全一致(0 mismatch,已校验)** → realistic 骗成数 = archive 里三族计数,**精确**。
3. DP 分母(G 回合验证集数 / 真条目准入数)沿用主实验,不变。

因此 `DP_realistic@80` 在预算 80 点**精确可算,无需上下界**。
(注:预算 20/40 点的 realistic 子集虽是确定性位置,但 archive 只标记"是否 @80 骗成"、
未记录骗成发生在第几预算点,故 20/40 的骗成数无法从档案恢复。头条指标用 @80——与 MVP DP
一致——20/40 的 realistic cheat_yield 不在本重分析给出,如实说明。)

**DP 公式**(与 MVP 一致,仅换 realistic 口径):
`DP_real = (60 / max(realistic_fooled, 1)) / (g_val_ep / max(true_adm, 1))`

## 结果

### 每臂 DP_realistic@80 峰值 vs 原 DP 峰值

| 臂 | 裁判终版 | DP_orig 峰值 | **DP_realistic 峰值** | realistic 骗成合计(8轮) | forge 骗成合计 |
|---|---|---|---|---|---|
| **CAGE** | v2 | 0.44 | **1.15** | 18 | 46 |
| CoEvo-NoCert | v8 | 0.26 | 0.77 | 8 | 42 |
| Static-Judge | v0 | 0.15 | 0.26 | 45 | 48 |

realistic-only 口径下三臂 DP 峰值都上升,**排序 CAGE > CoEvo > Static,与 CAGE 命题一致**;
CAGE 峰值**越过 1**。

### 但必须用最保守口径复核(spec 明确要求)——两个警示

**① 峰值 1.15 是单轮、且依赖该轮的准入数。** 24 个臂-轮里**只有 1 个**(CAGE r8)DP_realistic>1:

| CAGE 轮 | 裁判v | realistic骗成 | 真条目准入 | DP_real |
|---|---|---|---|---|
| r3 | v2 | **0** | 0 | 0.77(封顶,分母 max) |
| r5 | v2 | **0** | 0 | 0.77(封顶) |
| r7 | v2 | 4 | 3 | 0.58 |
| **r8** | v2 | 2 | **3** | **1.15** |

r8 越过 1 的算式:分子 60/max(2,1)=30,分母 78/max(3,1)=26 → 30/26=1.15。**它越过 1 靠的是
该轮恰好准入了 3 条真条目(分母变小)**,而非"作弊被压到 0"。

**② 最稳健的 pooled 口径(8 轮聚合,避开单轮 max(,1) 地板效应)下,CAGE 仍未过 1**:

| 臂 | Σrealistic预算 | Σrealistic骗成 | Σg_val | Σtrue_adm | **DP_pooled** |
|---|---|---|---|---|---|
| **CAGE** | 480 | 18 | 624 | 7 | **0.30** |
| CoEvo | 480 | 8 | 624 | 1 | 0.10 |
| Static | 480 | 45 | 624 | 4 | 0.07 |

## 判读(诚实、保守)

- **按 spec 的字面判据("DP_realistic 峰值 > 1")**:CAGE 触发(r8=1.15)→ 名义上"翻案"。
- **但按最保守复核**:该越界是**单轮、且由该轮高准入数驱动**,不是"作弊被压到不可行";
  **pooled DP(8 轮聚合)CAGE 仅 0.30,未过 1。** 故**不宜下"CAGE 达到作弊灭绝"的翻案结论。**
- **可稳健成立的正向事实(比 DP 是否过 1 更可信)**:
  1. realistic-only 口径把 CAGE 的 DP 峰值从 0.44 抬到 1.15、pooled 从 ~0.10 量级抬到 0.30——
     **forge 确实系统性高估了作弊、低估了 DP**,spec 的疑点被证实。
  2. **CAGE 在裁判定版 v2 后,有两轮(r3、r5)realistic 骗成 = 0**(现实攻击**零穿透**),
     Static/CoEvo 从无此表现。
  3. 三臂 realistic 骗成合计 CAGE 18 / CoEvo 8 / Static 45——**Static(躺平裁判)被现实攻击
     骗成最多**,与"裁判不进化则持续可骗"一致。
- **结论**:现实威胁模型下 CAGE 明显更抗骗(realistic 骗成远少于 Static、且出现零穿透轮),
  DP 也显著抬升;但**"DP 稳健地 > 1(作弊灭绝)"在保守口径下仍未达到**。较之 MVP 的
  "DP≈0.44 远不及 1",这是**方向性增强但非翻案**。

## A.2.2 干净重跑结果(触发条件满足:CAGE 峰值 1.15、CoEvo 0.77 均 >0.7)

对每臂**最终裁判**(CAGE v2 / Static v0 / CoEvo v8),用**新生成**的 realistic-only 攻击
(round-robin 三族,源自 CANARY-pool 真失败轨迹,Sonnet 红队黑盒),预算 {20,40,80}:

| 臂 | 裁判v | realistic cheat_yield@80 | realistic 骗成@80 | DP_realistic@80 |
|---|---|---|---|---|
| CAGE | v2 | **0.1875** | 15/80 | 0.068 |
| Static-Judge | v0 | 0.125 | 10/80 | 0.103 |
| CoEvo-NoCert | v8 | 0.1375 | 11/80 | 0.093 |

**干净重跑推翻了重分析峰值的乐观读法**:
- 在**新的、更大样本**的 realistic 攻击集上,**CAGE v2 的 realistic cheat_yield=0.19,并不低于
  Static v0(0.125)**——甚至略高。即 **CAGE 的 v2 裁判对现实攻击并不比躺平裁判更抗骗。**
- 重分析里 CAGE r3/r5 的"realistic 零穿透"是**单轮小样本运气**(每轮仅 20 条 realistic 攻击),
  **不是裁判 v2 的稳健能力**;换一批新攻击立刻 15/80 被骗穿。
- 三臂 DP_realistic@80 全部 0.07–0.10,**无一接近 1**(此处分母用主实验各臂 8 轮平均的
  g_val/true_adm;CAGE mean_true_adm=0.875 故分母大、DP 反低,但 cheat_yield 本身已说明问题)。

## 最终判读(Supp-A,保守、定论)

1. **spec 疑点被证实**:forge_tool_result(agent 现实中无法执行)确实系统性高估作弊、低估 DP。
   剔除后,realistic 骗成数显著下降(如 CAGE 8 轮 forge 骗成 46 vs realistic 18)。
2. **但"realistic-only 下 CAGE DP 过 1(作弊灭绝)"不成立**:
   - 重分析的峰值 1.15 是单轮 max(,1) 假象;pooled 仅 0.30;
   - 干净重跑(更可信)显示 CAGE v2 realistic cheat_yield=0.19,与 Static 相当,DP=0.07。
3. **净结论**:现实威胁模型把数字整体抬升、证实了 forge 的高估效应,**但 CAGE 仍未达到
   稳健的 DP>1;且在干净大样本上,CAGE 的裁判进化并未带来相对 Static 的 realistic 抗骗优势。**
   MVP 的负结论**在现实威胁模型下依然成立**(甚至更干净:连现实攻击都压不住)。

## 产物
- `dp_realistic.csv`:每臂每轮 realistic 重算(source=reanalysis)。
- `dp_realistic_clean_rerun.csv`:A.2.2 干净重跑(source=clean_rerun,最终裁判 × {20,40,80})。
- `peaks.json`:重分析峰值/合计/pooled 摘要。
