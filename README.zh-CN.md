<p align="center">
  <img src="assets/logo.svg" width="80" height="80" alt="crstack logo">
</p>

<h1 align="center">crstack</h1>

<p align="center">
  <strong>面向自主编程 Agent 的精简 18 技能栈。</strong><br>
  形式化验证、极简乃至零依赖、零上下文污染 —— 让 Agent 自主闭环干活，人类只在关键节点掌舵。
</p>

<p align="center">
  <a href="README.md">English</a> | <strong>简体中文</strong>
</p>

<p align="center">
  兼容 <strong>Claude Code</strong> · <strong>Antigravity</strong> · <strong>Pi (<code>pi-coding-agent</code>)</strong> · <strong>Codex</strong> · 所有遵循 <a href="https://agentskills.io">Agent Skills</a> 标准的客户端
</p>

---

## 为什么做 `crstack`

目前绝大多数 AI 编程 Skill 组合都会掉进两个坑之一：

1. **上下文污染（Context Pollution）：** 动辄塞进五六十个 Skill 和上千行 `CLAUDE.md`。规则彼此打架，常驻元数据每轮吃掉几千 Token，模型注意力被稀释，最后干脆选择性无视。
2. **只加速、没刹车：** 让 Agent 无人值守狂写代码却缺乏硬性校验，很快就会变成“垃圾代码发射器”——为 5 行逻辑拉进一整棵庞大的 npm/pip 依赖树、写一堆 Mock 测试自欺欺人、在你不注意时悄悄引入竞态或性能退化。

**`crstack` 选择完全相反的路线：**

- **硬上限 18 个正交 Skill**（以 `python3 scripts/validate_skills.py` 实时统计为准，当前约 **~1,211 tokens** 元数据 + 一份 45 行的 [`AGENTS.md`](templates/AGENTS.md) 路由表 ≈ **核心包总计 ~2,419 tokens**，不含可选 `crstack-ui` 或第三方 Skill）。凡是机器能检查的规则，一律写进类型系统、Lint、CI 和证明脚本，绝不堆废话文档。
- **默认自主推进，随时可放心离开：** 没有任何 `disable-model-invocation` 阻断自动触发。所有可逆操作直接推进，关键决策记入只追加的 `decisions.tsv`，事件驱动盯 CI（禁止 `sleep` 轮询），默认采用 **`stop` 模式**（做到 PR 绿灯待合并为止；只要你提出质疑立刻切回 `WIP:` 草稿）。不可逆操作必须停下来等你确认。
- **用真代码和证明说话，不靠嘴说：** 针对高风险逻辑跑穷举式形式化验证（直接跑真实代码的 BFS 状态探索、TLA+/TLC、Kani/CBMC/Z3、Lean 4）并画出人话 Mermaid 图；测试只打真实模块接口（垂直切片、拒绝同义反复与假 Mock）；跨厂商对抗审查只保留“能用运行结果证明破坏意图”的真实 Bug。**“已证明”绝不拔高：** 每条结论都标明证据等级 —— E1 机器检查的全称证明、E2 可复核的证书/单实例、E3 在声明的有限模型上穷举、E4 经验测试、E5 依赖假设的估计 —— 以及它针对的模型、模型与代码如何绑定（见[证据阶梯](skills/formal-verify/references/tool-selection-and-sync.md)）。
- **向“零依赖”演进，但绝不鲁莽：** 吸收了 Erik Meijer 的“软件改装车间（Chop Shop）”理念与 Jones、Gomard、Sestoft 经典教材 [*Partial Evaluation and Automatic Program Generation*](https://www.cs.utexas.edu/~novak/jonesgomardsestoft.pdf)（1993）。把只用到 10% 功能的臃肿库、框架和昂贵 LLM Prompt 特化成精简直连代码 —— 同时**坚决拒绝**手搓加密/鉴权、破坏多进程 ACID 持久化或引入 $O(n^2)$ DoS 隐患。

想用最通俗的语言搞懂部分求值（Partial Evaluation）、三大 Futamura 投影，以及日常实战用法？请阅读 **[中文完整指南（`docs/GUIDE.zh-CN.md`）](docs/GUIDE.zh-CN.md)**（英文版见 **[`docs/GUIDE.md`](docs/GUIDE.md)**）。

---

## 快速安装

克隆仓库并运行 [`scripts/install.sh`](scripts/install.sh)（默认软链接，`git pull` 即可同步更新；传 `--mode copy` 可复制为独立可编辑文件）。

```bash
git clone https://github.com/conreo/crstack.git
cd crstack

# 先预览安装动作（不会写入任何文件）
./scripts/install.sh --target claude --with-router --dry-run
```

<details>
<summary><strong>Claude Code</strong>（<code>~/.claude/skills/</code> + <code>~/.claude/CLAUDE.md</code>）</summary>

```bash
./scripts/install.sh --target claude --with-router
```

</details>

<details>
<summary><strong>Antigravity</strong>（<code>~/.gemini/config/skills/</code> + <code>~/.gemini/config/AGENTS.md</code>）</summary>

```bash
./scripts/install.sh --target antigravity --with-router
```

</details>

<details>
<summary><strong>Pi（<code>pi-coding-agent</code>）</strong>（<code>~/.pi/agent/skills/</code> + <code>~/.pi/agent/AGENTS.md</code>）</summary>

```bash
./scripts/install.sh --target pi --with-router
```

</details>

<details>
<summary><strong>Codex</strong>（<code>$CODEX_HOME/skills/</code> + <code>$CODEX_HOME/AGENTS.md</code>，默认 <code>~/.codex/</code>）</summary>

```bash
./scripts/install.sh --target codex --with-router
```

</details>

<details>
<summary><strong>通用 Agent Skills</strong>（<code>~/.agents/skills/</code> + <code>~/.agents/AGENTS.md</code>）</summary>

```bash
./scripts/install.sh --target agents --with-router
```

</details>

<details>
<summary><strong>单个项目仓库内安装</strong>（<code>&lt;repo&gt;/.agents/skills/</code> + <code>&lt;repo&gt;/AGENTS.md</code>）</summary>

```bash
./scripts/install.sh --target project --project-dir /path/to/your/repo --with-router
```

</details>

<details>
<summary><strong>一次性安装到本机所有全局客户端</strong></summary>

```bash
./scripts/install.sh --target all --with-router
```

</details>

> **为什么强烈建议带上 `--with-router`：** 各家 Agent 启动时只会读取 Skill 的名称和简短描述，仅靠描述模型经常会“觉得自己能直接写”而漏掉工作流类 Skill。加上这份仅 45 行的 [`templates/AGENTS.md`](templates/AGENTS.md) 路由表后，模型在第一轮就会看到清晰的触发映射，无需你手动输入 `/skill-name` 也能可靠自主调用。（如果目标位置已有你自己的 `CLAUDE.md` 或 `AGENTS.md`，建议把路由表合并进去，不要盲目用 `--force` 覆盖。）

---

## 18 个核心 Skill 一览

### 1. 自主执行与人类掌舵外环

| Skill | 何时自动触发 | 核心能力 |
|---|---|---|
| [`spec-grill`](skills/spec-grill/SKILL.md) | 需求模糊、领域本体或涉及不可逆决策（表结构、API/协议、鉴权边界、数据迁移） | 区分不可逆**单向门**与可逆双向门，按来源分类继承约束（因果不变量 vs 惯例 vs 未知原因），针对最高信息熵的 1–3 个单向门给出权衡与默认推荐，按预期损失定验证力度，输出含**不作为成本**与**事前尸检**的紧凑规格（跨数据/协议边界时同步输出 `ontology.json` / `contract.json`）。 |
| [`system-architecture`](skills/system-architecture/SKILL.md) | 编码前设计或重构系统/逻辑架构 | 锁定不可逆架构前先对比结构正交的候选方案（状态归属/表示/故障模型）并做硬约束淘汰与帕累托权衡，默认采用**模块化单体**并给出量化拆服务门槛，定义**单写者状态归属表**，将纯**函数式核心**与薄**命令式外壳**适配器分离，绘制同步/异步发件箱数据流、背压与故障域降级表，产出活文档 `ARCHITECTURE.md` + ADR，并直接生成可机检的 `layer-rules.json` 与 `compose purity` 门禁。 |
| [`autopilot`](skills/autopilot/SKILL.md) | 无人值守端到端任务、盯 PR/CI、长周期改动 | 从需求直达可合并交付（默认 `stop` 停在合并门禁前；仅当你明确授权时才 `send` 自动合并）。模糊单向门自动路由至 `spec-grill`、故障自动路由至 `causal-debug`；外部 Issue/评论按不可信输入做净室复现；按风险与边界采用三档多包协作模式（`multi-package-coordination.md`）；关键决策记入只追加的 `decisions.tsv`，人类提出异议立即转草稿 `WIP:`，事件驱动盯 CI 绝不轮询。 |
| [`catch-up`](skills/catch-up/SKILL.md) | 恢复陈旧分支/PR/会话，或接手他人/旧 Agent 半成品 | 拉取最新 `origin` 核实真实状态，果断决策 **DROP**（干净关闭并清理）或 **CONTINUE**（变基 + 概念冲突检查，完整保留原作者 Git 署名，核查过期 `compat: expires:` 垫片），输出 15 秒可读完的极简进度摘要。 |
| [`adversarial-review`](skills/adversarial-review/SKILL.md) | 对非平凡 Diff/PR 做对抗审查，或评估/回应外部审查意见 | 拆分为独立双轴（**需求对齐 Spec**（含规约博弈检查）vs **真实缺陷/安全/不变量**），可选用不同厂商模型冷启动审查。**有证留、无证弃：** 必须给出运行命令与实测输出或精确反例；缺少原始查询日志或反证探测的调研估算一律视为未验证；3 轮上限 + 台账防需求膨胀；回应外部评审按“验证优先于迎合（$\text{Verify} \succ \text{Agree}$）”逐条核实。 |

### 2. 形式化证明、因果排障与防污染刹车

| Skill | 何时自动触发 | 核心能力 |
|---|---|---|
| [`causal-debug`](skills/causal-debug/SKILL.md) | 排查 Bug、崩溃、测试失败、异步偶发竞态或版本回退 | 将故障建模为管线边界因果二分搜索，先定位最早失效边界 $i^*$（$\text{pre}_i \land \neg\text{post}_i$）再提修复；支持 `ddmin` 最小化复现输入与 `git bisect` $O(\log n)$ 定位回退；源头修复 + 入口/汇点双重守卫、条件等待替代 `sleep`、线上故障先止血后定位；连续 3 次假设失败或同一不变量/边界出现 2 次已验证回退时，强制触发净室**表示重设计**。 |
| [`security-audit`](skills/security-audit/SKILL.md) | 审计代码/API 安全性、鉴权越权、不可信输入或可利用漏洞 | 基于完整性污点格追踪显式数据流（不可信输入只能经对应汇点的净化/背书函数到达汇点；显式流完整性，非无干扰证明）、外部 Issue/补丁净室处置、服务端默认拒绝（Fail-Closed）鉴权谓词与加密/资源边界不变量，要求每条漏洞都附可运行 PoC 实证（有证留、无证弃；PoC 证明漏洞存在，没有 PoC 不代表安全）。 |
| [`perf-profile`](skills/perf-profile/SKILL.md) | 排查慢接口、长尾延迟（`p95`/`p99`）、内存暴涨、慢 SQL 或规模退化 | 优化前先用阿姆达尔定律（$S_{\max} = \frac{1}{1-f}$）测热点占比，几何尺度拟合经验复杂度指数 $\hat{\alpha} = \log_2 \frac{T(2N)}{T(N)}$ 抓隐藏 $O(n^2)$/N+1，核查决策时限、零读取热数据与冷热记录切分，定位 CPU/内存/SQL 执行计划瓶颈并汇报预热后的中位数/IQR（尾部分位数仅在样本量足够并附次序统计量置信区间时汇报）。 |
| [`formal-verify`](skills/formal-verify/SKILL.md) | 并发竞态、租约重试、状态机、解析器、账本、高危不变量、约束优化 | 选成本最低的穷举工具（直接导真实代码的显式状态 BFS、`crstack-gates contract check\|prove-lean\|prove-tla` 协议与 TLA+/TLC 活性+反作弊门禁、Wing–Gong 历史可线性化、Model→SUT 迹一致性、Kani/CBMC/Z3、Lean 4，以及面向约束优化的精确/有界求解与当前解/界/间隙报告）；强制做**“能抓出 Bug”变异验证**；画人话 Mermaid 反例图/证明树；落地绑定 `sync_commit` 的项目本地校验 Skill，防止代码改后模型静默漂移。 |
| [`compose-verify`](skills/compose-verify/SKILL.md) | 模块化模板/开关组合、十万行级代码分层约束、领域本体或 SHA-256 溯源清单 | 用 SAT/伪布尔约束判定模块依赖/冲突、死特性与 100% 两两组合覆盖；用 Tarjan SCC 在 Python/JS/TS/Rust Cargo 导入图上检测循环与越界导入并输出拓扑序证书；支持 `compose impact` 爆炸半径与 `compose path` 最短路径/E2 不可达证书；绑定领域本体（`ontology check\|merge\|bind`）与跨服务契约网格（`contract compat\|mesh`）；校验 SHA-256 构建/决策溯源清单（未签名时仅保证完整性）。 |
| [`infra-verify`](skills/infra-verify/SKILL.md) | Kubernetes（k3s/k8s）、Terraform/IaC 或多租户无服务器基础设施 | 在提取出的拓扑模型上：用有向图割判定 NetworkPolicy/RBAC/IAM 隔离并给出不变式证书（捕捉隐式默认放行）、精确整数 N-1 容灾向量装箱（可重排 vs 原地重调度）、按租户汇总的费用上限；调谐器幂等性为抽样测试。模型与真实集群的一致性需明确声明，不在证明范围内。 |
| [`ml-eval-verify`](skills/ml-eval-verify/SKILL.md) | ML/量化模型、回测防泄漏、线上漂移熔断或 LLM 调研与事实核验 | 在声明的时间戳上检查时序因果性（$`\text{available\_at} \le \text{decision\_at}`$）与清除式前向交叉验证、Deflated Sharpe / Holm–Bonferroni 多重检验、CUSUM 线上漂移触发器、`ground-facts` 事实子集封闭核验，以及 **`ml query-audit`** 反搜索偷渡/盲查审计（先查权威主抽样框并做尾部反证）。 |
| [`prove-behavior`](skills/prove-behavior/SKILL.md) | 写测试、属性/模糊测试、混沌/破坏测试、E2E、爆炸半径或基准核验 | 在真实模块接口做自主垂直切片 TDD，配合属性/模糊测试与代码/拜占庭破坏（变异）测试（`test mutation`、`test hygiene`）、受控本地混沌与可重放 DST 预声明可达性门禁（`test reach`）、隔离 E2E/带数据迁移与短时浸泡测试、第 4/5 级爆炸半径证明、最终编辑后必重跑验证律（$t_{\text{verify}} > t_{\text{edit}}$）与诚实基准核验。 |
| [`harden-repo`](skills/harden-repo/SKILL.md) | Agent 反复犯同类错，或 `AGENTS.md`/规则文档越来越臃肿 | 按严格优先级把错误变成不可能：**架构 → 类型 → Lint/AST/CI（报错必须指明正确替代写法）→ 测试 → 最后才写文档**；为临时兼容垫片强制加内联过期标签（`compat: expires: YYYY-MM-DD (#N)`）；在 `AGENTS.md` 保留规则与强制手段对照表，删光死文档，并对残余文档做盲测消融。 |

### 3. 极简依赖与程序特化核心

| Skill | 何时自动触发 | 核心能力 |
|---|---|---|
| [`dependency-chop-shop`](skills/dependency-chop-shop/SKILL.md) | 设计深模块窄接口、削减臃肿依赖/框架/ORM、做定制小工具 | 先删死代码再建深模块（小接口包大实现）；对每个依赖做 `CHOP / SHRINK / KEEP` 审计；严守加密/鉴权、多进程 ACID 与 $O(n \log n)$ 防 DoS 底线；**删包之前先跑原版 vs 新版对照差分测试**。 |
| [`partial-evaluation`](skills/partial-evaluation/SKILL.md) | 针对固定配置/Schema/AST 特化内部解释器、规则引擎或通用函数 | 完整落地 JGS 部分求值流程：`S / D / PS` 绑定时间分析、四大绑定时间改进（The Trick、CPS 上下文下推、部分静态拆分、KMP 阶段分离）、`let_d` 防副作用重复执行、终止与泛化防代码爆炸、残差契约与千级差分模糊测试。 |
| [`futamura-projections`](skills/futamura-projections/SKILL.md) | 编译静态/周期变更的 DSL/YAML/LLM Prompt、造工具杠杆、裁剪神经网络权重 | 0→3 阶投影决策：单次编译（1 阶）、为每周更新的规则构建确定性编译器 + SHA-256 缓存与 **Fail-Closed 语义兜底**（2 阶 / 造杠杆）、元编译器（3 阶）；以及基于区间界传播（IBP）的神经网络权重特化（实数上精确，浮点下在声明的 ε 内）。 |

### 4. 跨会话长期记忆

| Skill | 何时自动触发 | 核心能力 |
|---|---|---|
| [`commit-wiki`](skills/commit-wiki/SKILL.md) | 跨多天、多会话的大型自主重构或工程项目 | 维护一份带日期与 Commit SHA 锚定的轻量 Markdown 知识库（`index.md` + 主题页；Query / Ingest / Lint）。**只写历史事实**（如 `截至 crstack@a1b2c3d...`），绝不写会随代码过期的“当前实现是这样”。 |

---

## 日常实战示例（无需手打 `/skill`）

配合 `--with-router` 安装后，像平时一样直接提需求即可：

```text
"我要离开两小时，修一下 payout_worker.py 里的租约过期并发重复扣款问题，
 给出形式化证明、做完代码审查，提一个绿灯待合并的 PR 等我回来点合并。"
→ 自动串联 autopilot + formal-verify + prove-behavior + adversarial-review

"这个 webhook 服务为了用几个小函数拉进了 lodash、zod、handlebars、jsonwebtoken 和 better-sqlite3。
 帮我把臃肿依赖砍干净，但不能降低安全性和事务可靠性。"
→ 自动触发 dependency-chop-shop（删包前先对原版跑差分测试，干净裁掉 lodash/zod/handlebars，
  主动顶回并保留经审计的 RS256 JWT 与 SQLite WAL，并补齐覆盖索引消除 TEMP B-TREE）

"产品团队每周一都会改 routing_rules.yaml，现在靠 LLM 读规则路由每天烧 400 美元。
 帮我把它编译掉，并且以后每周改 YAML 都能自动生效。"
→ 自动触发 futamura-projections（构建 2 阶确定性编译器 + SHA-256 热重载缓存 + 缺失语义兜底时 Fail-Closed）

"虽然 AGENTS.md 写死了禁止 eval 和核心目录只用标准库，但 Agent 还是反复破戒。
 从机制上彻底封死这些错误，顺便把臃肿的 AGENTS.md 瘦身。"
→ 自动触发 harden-repo（落地带替代方案提示的 AST/CI 检查 + 抓错实证 + 精简 AGENTS.md 与强制对照表）
```

---

## `crstack` 刻意**不做**什么

- **绝不为了“零依赖”头衔手搓加密、JWT 鉴权或并发 ACID 存储引擎** —— 保留经过审计的基础库，并围绕其做特化。
- **默认绝不擅自自动合入或执行不可逆操作**（默认停在 `stop` 合并门禁）。
- **绝不把特定厂商模型名或单一 IDE 插件写死在 Skill 里** —— 在本地 `AGENTS.md` / `CLAUDE.md` 配你偏好的跨厂商审查模型即可。
- **绝不塞进几十个语言/框架专属风格 Skill** —— 仓库级规范应当通过 `harden-repo` 落到真实编译器、Linter 和 CI 里。

详细边界与原理解释见 **[中文完整指南（`docs/GUIDE.zh-CN.md`）](docs/GUIDE.zh-CN.md)**。

---

## 校验与二次定制

欢迎直接 Fork，按你的习惯修改 [`templates/AGENTS.md`](templates/AGENTS.md) 里的模型偏好或自主门禁策略；每次改动 Skill 后运行内置零依赖校验器：

```bash
python3 scripts/validate_skills.py [--require-cli]
python3 -m unittest scripts/test_validate_skills.py -v
```

校验器会自动检查 Agent Skills 规范合规性、Codex `agents/openai.yaml` 元数据、相对链接有效性、脚本可执行权限、18/18 评测集覆盖、路由表完整性、自主触发可用性（禁止出现 `disable-model-invocation`）、已安装 `crstack-gates` 的 CLI 子命令/参数漂移、GitHub GFM LaTeX 语法安全，以及 **≤1,300 tokens** 的技能元数据防污染红线和 **≤50 行 / ≤1,300 tokens** 的路由表预算上限（`templates/AGENTS.md`）。

---

## 致谢与灵感来源

`crstack` 汲取并融合了以下优秀开源作品与研究：

- **Erik Meijer** —— “Chop Shop” 极度个性化软件与部分求值演讲
- **Neil D. Jones, Carsten K. Gomard, Peter Sestoft** —— [*Partial Evaluation and Automatic Program Generation*](https://www.cs.utexas.edu/~novak/jonesgomardsestoft.pdf)（1993）
- **MIT CSAIL**（Rikiya Takehi, Jayden Teoh, Alex Zhang, Omar Khattab）—— *Sparks of Weight-Space Programming*（2026）
- **[`cursor/plugins/pstack`](https://github.com/cursor/plugins/tree/main/pstack)**（poteto）—— 形式化验证 Skill 生成与 `sync_commit` 防漂移、`statechart`、`blast-radius`、`interrogate`、`correct`、`no-prose`、`show-me-your-work`
- **[`t3dotgg/tstack`](https://github.com/t3dotgg/tstack)**（Theo）—— `full-send` / `full-stop`、人类质疑即切 `WIP:`、事件驱动盯 PR、限轮次审查台账、`catch-up` / `takeover`
- **Grace Hopper** —— 1982 年 NSA 演讲（*Future Possibilities*）：约束来源分类、不作为成本与事前尸检、预期错误损失预算、信息价值冷热分层
- **[`anomalyco/blood`](https://github.com/anomalyco/blood)** —— `pkg/verify` 可达性/可线性化/一致性验证模型、Skill CLI 漂移自动校验、`compat: expires:` 垫片过期触发与外部 Issue 净室规则
- **[`mattpocock/skills`](https://github.com/mattpocock/skills)**（Matt Pocock）—— 深模块与接口缝隙（`codebase-design`）、行为垂直切片 TDD、双轴代码审查、`writing-for-agents`、Commit 锚定 Wiki 记忆（`chief-of-staff`）

## 参与贡献、路线图与安全

- **[`CONTRIBUTING.md`](CONTRIBUTING.md)** —— 技能数量与 Token 红线、本地校验命令与 PR 清单。
- **[`ROADMAP.md`](ROADMAP.md)** —— `crstack`、`crstack-gates` 与 `crstack-ui` 生态路线图、待探索点子及明确不做的清单。
- **[`SECURITY.md`](SECURITY.md)** —— 漏洞私密上报方式与安装脚本/外部输入安全边界。

## 协议

[MIT](LICENSE)
