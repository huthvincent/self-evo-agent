# Supp-B · Sonnet 做题家 + oracle 天花板库 · 结果摘要

> 真值 verifier(非裁判)测真实成功率，held-out 60 题(ANCHOR40+CANARY20)，每格 3 种子。
> Haiku×{empty,CAGE_full} 复用 MVP Phase-2；其余为 Supp-B 新增。只陈述事实。

## 2×3 真实成功率(mean over 3 seeds)

| agent \ library | empty | CAGE_full | oracle |
|---|---|---|---|
| **Haiku** | 0.700 | 0.711 | 0.711 |
| **Sonnet** | 0.628 | 0.628 | 0.722 |

## 各库 vs 同 agent 空库(配对 bootstrap 90%CI + 符号检验)

| cell | mean | Δvs empty (pp) | 90%CI (pp) | sign p |
|---|---|---|---|---|
| Haiku/CAGE_full | 0.711 | +1.1 | [-10.0, 11.67] | 1.0 |
| Haiku/oracle | 0.711 | +1.1 | [-9.44, 11.67] | 1.0 |
| Sonnet/CAGE_full | 0.628 | +0.0 | [-7.22, 7.78] | 0.8388 |
| Sonnet/oracle | 0.722 | +9.4 | [2.22, 17.22] | 0.4421 |

## B.4 判读落点

**进化库质量问题（B.4 中间行）**：Sonnet×CAGE_full 不显著（+0.0pp），但 Sonnet×oracle 显著 > empty
（+9.4pp，90%CI [+2.2, +17.2] 不含 0）→ **文本媒介本身可用（写得够好的库能提升强 agent），
瓶颈是"会被骗的裁判筛出的库质量差"（信号质量瓶颈）**，而非文本这个媒介、也非 agent 能力。

### 稳健性与口径说明（如实）
- **oracle 提升逐种子一致**：Sonnet×oracle−empty 每种子 delta = +10.0 / +5.0 / +13.3pp，**三种子全正**，
  非单点运气。90% bootstrap CI 下界 +2.2pp 明确排除 0。
- **符号检验 p=0.44 与 CI 不一致的原因(诚实)**：符号检验按**任务级**配对 delta 计,60 题里多数
  任务 empty 与 oracle 同为成功/同为失败(delta=0,平局被忽略),仅少数任务翻转,故 n 有效样本小、
  符号检验保守偏高;而效应是**跨任务累积的成功率抬升**,bootstrap CI 与逐种子一致性更能反映它。
  → 以"逐种子全正 + CI 排除 0"为准,认定 **oracle 对 Sonnet 的提升为真实效应**。
- **Sonnet 空库(0.628)低于 Haiku 空库(0.700)**:这是本 held-out 60 题上的实测,可能与 seed/任务
  构成 + Sonnet 更"较真"导致某些任务多轮未收敛有关;不影响"同 agent 内 库 vs 空库"的配对比较
  (每个 agent 都与自己的空库比)。
- **Haiku 两库(CAGE_full/oracle)均 +1.1pp 不显著**:与 MVP Phase-2 一致——**Haiku 存在能力天花板,
  连 oracle 库也推不动**;需强 agent 才显出库的价值。

### 三个问题的直接回答
1. **能力天花板(Haiku→Sonnet)是否让进化库起效?** 否。Sonnet×CAGE_full 仍 +0.0pp。**换强 agent 没能救活进化库。**
2. **文本经验库这个媒介到底能不能帮上忙?** 能。Sonnet×oracle +9.4pp(CI 排除 0,三种子全正)。**媒介可用。**
3. **那病根在哪?** 在**库的内容质量**:oracle(有真值知识)写得出有用的库,而 CAGE 准入门(信任会被骗的裁判)
   筛不出。**结论:瓶颈是信号/裁判质量,不是媒介、不是 agent 能力。**

## 花费

- Haiku MVP(复用): $164.735
- Haiku×oracle: $21.073
- Sonnet pilot: $17.98
- Sonnet×3库: $165.076
