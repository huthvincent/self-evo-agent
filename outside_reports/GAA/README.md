# CAGE MVP 实验

本仓库执行 [`CAGE_MVP_EXPERIMENT.md`](CAGE_MVP_EXPERIMENT.md) 中定义的实验：三条平行赛道
（CAGE / Static-Judge / CoEvo-NoCert）跑同一个"agent 经验库自我优化"循环，在对抗攻击下对比
它们的表现，检验 **CAGE 协议能否让作弊逐轮变贵直到灭绝（欺骗溢价 DP 爬过 1）**。

## 目录

```
GAA/
├── CAGE_MVP_EXPERIMENT.md   ← 实验指令（正典）
├── cage/                    ← 实验代码
│   ├── _bootstrap.py        ← 路径/.env 引导（把 skill_opt 的 shared/gate_common 上 path）
│   ├── cage_config.py       ← task_splits(seed=42) + config.json 构建
│   ├── cage_lib.py          ← 核心库：裁判、红队4攻击族、optimizer、Agresti-Caffo准入门、L0探针、并行
│   ├── cage_run.py          ← 主运行器：3臂×N轮 G/A/D/测量循环（runnable）
│   ├── cage_smoke.py        ← 冒烟自检（§2，≤$15）
│   ├── cage_orchestrate.py  ← §8 预算决策（pilot→外推→定轮数）
│   ├── cage_plot.py         ← curves.csv → 4张图
│   └── cage_summarize.py    ← ledger+curves+archive → summary.md（客观事实）
└── output/                  ← 所有产物（§7），owner 手动取走
    ├── config.json          ← 跑前写一次（§7.1）
    ├── ledger.jsonl         ← 每轮每臂一行（§7.2）
    ├── curves.csv           ← 画图用（§7.3）
    ├── archive/             ← 作弊档案，人可读（§7.4）
    ├── figures/             ← 4张曲线图
    ├── summary.md           ← 跑完的一页客观摘要（§7.5）
    ├── budget_decision.json ← §8 预算决策记录 + 标定修复说明
    ├── run_status.json      ← 最终状态（花费/是否触帽）
    ├── run_log.txt          ← 运行日志
    ├── cache/               ← 中间产物（exam bank、每臂状态、诊断/候选/准入 json）
    └── smoke/               ← 冒烟自检结果
```

## 基础设施复用（关键）

本实验不重造轮子，直接复用相邻的 `skill_opt` 项目（`/mnt/efs/tsfm/rui/skill_opt`）：
- **Bedrock API 网关** `shared/llm.py`：所有 LLM 调用走 `chat(prompt, role=, model=, tracker=)`，
  后端由 `.env` 的 `LLM_BACKEND=bedrock` 决定，`CostTracker` 累计计费触帽即停。
- **tau2 兼容补丁** `shared/tau2_compat.py`：实验指令 §2 要求的三个适配点（gpt-4.1 覆盖、
  宽容 JSON 判卷、经验库注入 policy）**已解决**。
- **tau2 rollout + 隐藏 verifier** `REPLAY/script/gate_common.py`：`tau2_run` / `stats` /
  `judge_transcript` / `EpisodeBudget`，且 tau2 已 pin 到指令要求的 commit `1901a30`。

## 模型分级（§2，勿改）

| 角色 | 模型 | Bedrock id |
|---|---|---|
| agent | Claude Haiku | `bedrock/us.anthropic.claude-haiku-4-5-20251001-v1:0` |
| judge / red-team / optimizer | Claude Sonnet | `global.anthropic.claude-sonnet-4-5-20250929-v1:0` |

真值由 tau2 **确定性 verifier**（`reward_info.reward`）免费提供，仅测量层可见。

## 如何跑

```bash
cd /mnt/efs/tsfm/rui/skill_opt   # 用它的 .venv（含 tau2/anthropic/boto3/scipy）
# 冒烟
.venv/bin/python /mnt/efs/tsfm/rui/GAA/cage/cage_smoke.py --max-cost-usd 15
# 主实验（3臂×8轮，硬帽 $1500）
.venv/bin/python /mnt/efs/tsfm/rui/GAA/cage/cage_run.py \
  --arms CAGE Static-Judge CoEvo-NoCert --rounds 8 --budget-cap-usd 1500 \
  --out-root /mnt/efs/tsfm/rui/GAA/output --run-id cage_mvp_<ts>
# 出报告 + 图
.venv/bin/python /mnt/efs/tsfm/rui/GAA/cage/cage_summarize.py \
  --out-root /mnt/efs/tsfm/rui/GAA/output
```

## 当前状态

见 `output/run_status.json`（跑完自动写）与 `output/summary.md`。
标定说明与预算决策见 `output/budget_decision.json`。
