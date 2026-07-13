# self-evo-agent —— 可信自我进化 Agent 研究项目

> **新来的 agent / 读者：先读 [`CONSTITUTION.md`](CONSTITUTION.md)（项目硬性规则），再按下面的"阅读顺序"走。**
> 本仓库是 `skill_Opt` 工作仓库（原 `huthvincent/skill_opt` 私有仓库）+ 实验机 GAA 仓库产物的**整理合并版**，
> 2026-07-12 以全新 git 历史导出。凭证（`.env`）从未入库，也不在本仓库任何历史中。

## 一句话

研究 **self-evolving agent（训练不动权重、只进化文本经验库/skill）的进化信号——LLM 裁判——何时可信**：
从"用真实交互日志做 training-free skill 优化"（REPLAY）立项，经约 **$1,000** 的多阶段实验拿到一组
干净的**负结果 + 机制诊断**（会被骗的裁判筛出的库净收益为零，且亲手放行教 agent 作弊的条目），
当前正在向"把准入信号建在已接地处"的正结果方案（**GRACE**）演进。

## 项目故事（30 秒版）

1. **REPLAY**（07-05 立项）：真实用户日志**提出**经验条目，小预算定向 rollout + 悲观统计门**裁决**准入。批量整库注入被 $18 实验证伪 → 重设计为逐条贪心准入。
2. **GATEKEEPER**（07-06）：63 篇调研发现领域裁判七大缺陷 → 四层裁判栈设计（L0 确定性证据 → L1 廉价筛 → L2 异质小组 → L3 统计准入门）。
3. **CAGE**（07-06 定案主线）：agent / 裁判 / 红队三方对抗共进化 + **认证终点**（三条件均衡 + 欺骗溢价 DP>1 = "作假不如做真"）。MVP 在实验机跑完（$935 累计）：**三臂 DP 均未过 1，进化库无一显著超空库** —— 确证负结果。
4. **诊断**（07-11）：Supp-A/B 分离出病根——不是 agent 能力（Sonnet 同样 +0.0）、不是文本媒介（oracle 库 +9.4pp 显著），而是**把关裁判可信度**；物证 = 裁判亲手放行 4 条教作弊的条目。
5. **CAGE-v2 → 实验0**（07-11~12）：给裁判装"接地的眼睛"。生死测试 RED（真实裁判 AUROC 天花板 ≈0.7），但 oracle 消融 0.90 证明"墙 100% 在从用户意图推规格"，且 68/70 假成功是"做错了"而非"没做"。
6. **GRACE**（07-12，当前最新方案）：停止从对话重建真值，把 harness 建在信号已接地处（Tier-1 执行验证器域拿正结果 + Tier-2 显式约束核查优雅退化）。待第一锤 Exp-P1。

## 阅读顺序

| 步骤 | 文件 | 内容 |
|---|---|---|
| 1 | [`CONSTITUTION.md`](CONSTITUTION.md) | 项目宪法：目录职责、文档义务、预算纪律、红线 |
| 2 | [`docs/SPEC.md`](docs/SPEC.md) | **项目总规格书**：研究问题、方法演进谱系、基础设施、benchmark、竞品与新颖性边界 |
| 3 | [`docs/HISTORY.md`](docs/HISTORY.md) | 完整时间线（2026-07-05 → 07-12）+ 花费台账 |
| 4 | [`docs/RESULTS.md`](docs/RESULTS.md) | 全部实验结果汇总（本机 + 实验机，每个实验的设置/数字/结论/数据位置） |
| 5 | [`docs/STATUS.md`](docs/STATUS.md) | 当前状态、已确证不可复活的结论、待 owner 拍板事项、下一步 |
| 6 | [`REPLAY/PROPOSAL.md`](REPLAY/PROPOSAL.md) | 方法正典（CAGE《Cheating Must Not Pay》全文；文档版本号 v2，对应谱系 CAGE-v1） |
| 7 | [`docs/grace_design_20260712.md`](docs/grace_design_20260712.md) | 最新方案 GRACE 设计 |

## 仓库地图

| 目录 | 职责 |
|---|---|
| `docs/` | 跨论文文档：**新写的 SPEC/HISTORY/RESULTS/STATUS 四件套** + 全部调研/设计/评审/决策文档（含 `*_raw.json` 调研原始数据），索引见 [`docs/README.md`](docs/README.md) |
| `REPLAY/` | 第一篇论文工作区：PROPOSAL（正典）/ EXPERIMENTS / LEDGER / script（本机实验脚本）/ results（8 个 run 全产物）/ latex 骨架。**注意名实分离**：目录与 latex 仍叫 REPLAY，正典方法已是 CAGE v2 |
| `WildLoop/` | 第二篇论文（日志接地 simulator 闭环 + WildLoop-Bench），排队中，骨架已建 |
| `shared/` | 共用代码：`llm.py`（anthropic/bedrock/mock 三后端 + 计费熔断）、`stats.py`（LCB 家族，禁 Wald）、`tau2_compat.py`（上游三补丁）、`runharness.py`（run 目录契约）、`paths.py`、`fetch_bib.py` |
| `outside_reports/` | **实验机回传产物**：CAGE MVP 完整报告 + GAA 仓库精选快照（全部实验代码 + 结果 + 物证），见 [`outside_reports/README.md`](outside_reports/README.md) |
| `data/` / `third_party/` | 数据与上游仓库位（τ²-bench pin `1901a30`，重建方式见各自 README） |

## 核心结论速览（截至 2026-07-12）

- **确证负结果**：CAGE 三臂 8 轮，欺骗溢价 DP 无一过 1（pooled：CAGE 0.30 / CoEvo 0.10 / Static 0.07，现实威胁口径）；进化库对真实成功率无一显著超空库（最好 +1.1pp，p=1.0）。
- **干净的机制诊断**（三证据链）：① Phase-1 穷尽手段，文本裁判判不出散文式伪造背后有无落库（信息缺口）；② Supp-B：好库有用（oracle +9.4pp 显著）、进化库没用（+0.0）→ 病根在筛选信号；③ 物证 `library_by_kind.json`：被骗裁判放行的 4 条作弊条目原文教 agent 编确认号、"避免惊动审阅记录的人"。
- **同一现象三次独立复现**：Gate 1 整库注入有害（−10/−12pp）≈ Skill-RM 消融（裸堆知识 −2.9）≈ CAGE_real_only（−11.1pp）。
- **RED 里的 GREEN**：接地裁判"观测终态+比对"架构天花板 AUROC 0.90（oracle 消融），墙 100% 在"从自然语言推规格"这一步；68/70 假成功是"执行了错动作"而非"没执行"。
- **裁判共进化的价值被反向证明**：无证书共进化（CoEvo）把裁判判对率从 0.70 打到 0.475–0.575，低于躺平的静态裁判——证书（裁判 CI）是必要的。

## 快速上手

```bash
# 新机器第一步：先恢复 third_party（见 third_party/README.md），否则 uv sync 会失败
uv sync                              # .venv（Python 3.12，含 τ²-bench editable）
cp .env.example .env                 # 填入你自己的 API key（.env 已 gitignore，永不 commit）
uv run python -m shared.llm --selftest   # 验证 LLM 通路
cd REPLAY/latex && latexmk -pdf main.tex # 编译论文骨架 PDF
```

LLM 后端由 `.env` 的 `LLM_BACKEND` 切换（`anthropic` 直连 / `bedrock` AWS / `mock` 零成本离线）。
所有实验脚本必须带 `--max-cost-usd` 熔断（`shared/llm.py` 内置计费累计，触顶自动停）。

## 三个仓库的关系

| 仓库 | 角色 |
|---|---|
| `huthvincent/skill_opt`（私有） | 原工作仓库（本机日常 commit） |
| `huthvincent/GAA`（私有） | 发给实验机的 MVP 指令仓库；实验产物只存实验机本地、打包回传 |
| `huthvincent/self-evo-agent`（本仓库） | 两者的整理合并版：完整文档 + 代码 + 精选实验产物，作为项目的可读全貌 |

## 安全说明

- 真实凭证只存在于本机 `.env`（gitignored，从未进任何 git 历史）；本仓库以全新历史导出，逐文件扫描过 API key / AWS 凭证 / token / 私钥，全部为零。
- `REPLAY/results/` 与 `outside_reports/` 内的 run 产物含本机/实验机的绝对路径字符串（如 `/data2/.../skill_Opt`、`/mnt/efs/.../GAA`），属运行证据按原样保留，不含任何凭证。
- 实验轨迹中出现的"客户姓名/订单号/卡尾号"等均为 τ²-bench 公开合成数据，非真实个人信息。
