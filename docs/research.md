# Claude Code、Codex、Grok 与 agy：哪些判断交给代理，哪些约束写成代码

2026-12-16（北京时间）更新。目标是个人在可信项目中交互式开发。结论适用于这类启动配置，不是对所有模型、所有仓库的性能承诺。涉及个人偏好的地方给出工程取舍，涉及数字的地方标出实验对象。运行结果另见[本地验证](validation.md)。

**建议：主会话保留关键路径，按依赖派工，用代码验收。** 小改动自己完成；可独立交付的部分按依赖并行，写入者自查自测；集成后根据未解决的风险请新上下文评审。默认用短根规则、一个按需的 develop、原生角色和项目已有检查。不加全局 Stop hook、图运行时或固定五阶段流水线。

判断要不要写编排代码，先做一个反事实：**如果主会话跳过某一步，谁会发现？** 把“读者能否更快理解”留给人和模型；把“只能改哪些资源、输出是否正确、取消后是否还在工作”交给权限、测试与指标。固定了调用顺序，也不能保证实现质量。下文区分产品文档、团队实践、论文实验和本仓库的取舍。论文链接多为预印本，数据仅指对应的版本和工作负载。

## 哪些事必须写成代码

| 想解决的问题 | 最小可行做法 | 不能由它保证的事 |
| --- | --- | --- |
| 希望少建层、少写兜底，按需并行 | 常驻偏好 + 按需读取的 skill | 模型每次都照做 |
| 某任务需读大量资料或独立判断 | 给一个明确问题，派一个独立上下文 | 共享文件和权限自然隔离 |
| 产物必须满足输入契约、依赖方向或性能预算 | 真实入口测试、已有 linter、基准；合并前不能漏的检查放进必过 CI | 审美或架构自动正确 |
| 必须在某次工具调用前阻止操作，或调用后立即反馈 | 项目级、已信任的命令 hook 调用同一检查，限定事件与路径 | 覆盖 CLI 外的操作，或代替 CI |
| 在一个会话中重复分派数十个同构任务、交叉核实结果 | 先用原生命令或 [Claude 动态工作流](https://code.claude.com/docs/en/workflows)，固定遍历、并发上限与汇总 | 模型判断一致，或跨客户端可移植 |
| 每次无人值守交付都要按同一顺序走 | 普通脚本或 CI job，明确退出码、重试上限和失败交接 | 主观判断变成确定性判断 |
| 多个分支要等待审批、崩溃恢复、跨进程继续 | 显式状态、持久检查点、可重放的步骤，必要时用图运行时 | 部署等外部副作用自动只发生一次 |

升一级前，先指出一次具体的失败：缺上下文、缺可运行的反馈，还是明明有检查却会漏跑？能用一条命令发现的问题，优先让它返回明确错误和修法。没有可靠判据时，循环询问“还能再优雅一点吗”只会增加开销和改坏的机会。

### Harness、loop、graph 各管什么

- **Harness 是工作环境。** [OpenAI 对 Codex 内层循环的拆解](https://openai.com/index/unrolling-the-codex-agent-loop/)说明原生 CLI 已处理模型、工具和结果之间的往返。[Böckeler](https://martinfowler.com/articles/harness-engineering.html)把开发者可以调整的部分分为事前引导和事后反馈。[OpenAI 的工程团队](https://openai.com/index/harness-engineering/)用短索引指向仓库知识，让代理能启动应用、看 UI 和指标，把依赖方向等少数规则写成检查。它也采用严格分层和多轮评审，那是一个大型产品的选择，不是小 CLI 的先决条件。
- **Loop 决定“根据什么继续，何时退出”。** 交互任务只需“确定行为 → 跑入口 → 对照预期 → 按失败修正 → 回测”。验收通过就停；相同失败复现，换解释或定位缺失前提。[Codex Goals](https://developers.openai.com/cookbook/examples/codex/using_goals_in_codex) 和 [Claude /goal](https://code.claude.com/docs/en/goal)适合可验证的长目标。它们的完成判断仍需要外部证据。[Osmani](https://addyosmani.com/blog/loop-engineering/) 和 [Claude 团队](https://claude.com/blog/getting-started-with-loops)还讨论了按事件或时间重复启动的自治循环。[Loop Engineering 调研](https://arxiv.org/html/2608.21884v3)在 36,710 个仓库中通过启发式筛选和复核确认 217 个仓库有自治循环，其中 180 个主要靠仓库事件触发，多数是自动 PR 评审。不能把这当成自治开发的普及率；文中的对照实验是设计提案。
- **Graph 明确依赖关系、协作关系与运行状态。** [Graph Engineering 综述](https://arxiv.org/html/2608.21156v2)区分这三个视角，并不要求它们都落成代码。以[导入器](../evals/task.md)为例，任务图是“约定记录结构 → CSV、JSON 两支并行 → 唯一入口集成 → 验收”，失败回到对应作者。协作图是一个主会话联系两个写入者和一个只读评审。状态是当前文件、在跑的任务和最近一次失败。三张图不必同构，两个分支不必对应两个常驻代理，更不用新建数据库。这也不同于 [Aider 的仓库符号关系图](https://aider.chat/docs/repomap.html)，后者用于选择相关上下文。
- **硬流程和自主步骤可以组合。** [Anthropic 的工作流分类](https://www.anthropic.com/engineering/building-effective-agents)和 [LangGraph 示例](https://docs.langchain.com/oss/python/langgraph/workflows-agents)都区分固定路径与动态决策。[Stripe Minions](https://stripe.dev/blog/minions-stripes-one-shot-end-to-end-coding-agents-part-2)面对无人值守的重复 PR 任务，把 lint、推送等写成确定节点，实现和修 CI 留给模型，全量 CI 最多两轮。这个数字不是通用预算。真正要中断再恢复时，先弄清[检查点](https://docs.langchain.com/oss/python/langgraph/checkpointers)和[重放](https://docs.langchain.com/oss/python/langgraph/interrupts#side-effects-called-before-interrupt-must-be-idempotent)：审批前的写操作可能再次执行，需分离副作用或按业务键去重。

使用图运行时和使用多个代理是两个决定。[LangGraph 实证研究，表 2](https://arxiv.org/html/2612.05071v1)检查了 443 个含部署配置的开源系统，152 个是固定工作流、146 个只含一个代理。它描述了现有结构，没测试引入图是否会提效。对交互开发，先在派工里写清依赖边和失效条件就够了；只有重启后必须知道哪些分支还有资格继续时，持久化运行图才有明确的使用者。

### 从一次会话到无人值守

| 场景 | 谁决定下一步 | 依据什么停或继续 |
| --- | --- | --- |
| 交互写功能、排错 | 主会话从已满足的前提里选下一步；参考 [Anthropic 验证循环](https://claude.com/resources/articles/building-verification-loops-in-claude-code-with-skills)。 | 先拿到错误输入或参照输出。复测能区分正确实现和貌似可行的错误实现。失败带最小复现回到作者；缺前提就明确说明，别无变化重试。 |
| 同一批文件重复检查 | Claude [动态工作流](https://code.claude.com/docs/en/workflows#when-to-use-a-workflow)把循环、分支和中间结果放进可阅读、复跑的 JavaScript。普通子代理或 skill 仍由模型逐轮调度。 | 由脚本比较发现、合并结果，原生权限仍有效。复杂且重复才值得；同构的机械改写优先直接写程序。当前开发入口使用 bypass 权限，不能指望每次启动工作流都有确认。可用性以账号和客户端为准。 |
| 任务看板持续来单 | [OpenAI Symphony](https://openai.com/index/open-source-codex-orchestration-symphony/)把 issue、工作区和重启放到服务中，[规范](https://github.com/openai/symphony/blob/main/SPEC.md)要求协调实际状态。 | 作业可从任务系统和磁盘恢复，不靠主会话记住每条消息。它解决多工单调度，不能从合并的 PR 数推出代码更好。 |
| 跨仓一次性大迁移 | 微软 [Compose](https://arxiv.org/html/2612.06202v1)统一迁移约束，各仓独立修改，按重复变更分组审查。 | 350 个仓库中首轮 285 个通过构建与语料回归，反馈后继续两轮。这是有共同验收的迁移案例，不是每个项目都要上工作流的理由。 |

**图上最有价值的是边。** 不只写“解析器完成后做集成”，要说明传什么、谁负责、什么变化会推翻结论。[ReActNet](https://arxiv.org/html/2609.05774v1)把边上应传的内容写成指令；[Co-Coder](https://arxiv.org/html/2606.00953v1)在 28 个仓库级任务中按依赖聚类、单独处理枢纽文件。这里借用设计办法，不照搬图生成器。一个足够小的做法：

1. 先约定 `" Ada ",003` 产生 `(" Ada ", 3)`，主会话独占 CLI 和公共规则。两个解析器只拿到各自范围、共同样例、失败约束、禁改项及验收方法。
2. 两支都可以独立跑，但同一个入口要在两支就绪后再验。如果改了共享记录格式，重验所有消费者；只修 CSV 引号则复跑 CSV 和它经过的入口。不要把已经过时的绿灯带过来。
3. 中断后以当前文件、仍在运行的任务和最新结果为准。跨进程强制交付才需要把版本、输入、命令、结果和外部副作用持久化。结果过期回到对应节点，超出预算时保留失败现场，不能当作通过。

这也解释了为什么不做全局“继续直到满意”。[LoopsBench v2](https://arxiv.org/html/2608.00267v2)把 112 个任务拆成有前置条件、可独立验收的单元；已完成单元保留作回归义务。所测配置的最高整题解决率为 25%，不同循环里都出现过回归。它隐藏了部分阶段反馈，不能用作日常任务通过率预测。[MewDesign 实践](https://arxiv.org/html/2611.18571v1)记录了新增提交使旧审批与 CI 失效的实例，样本只有 26 个工作项，说明可行性而非普遍提效。

## 并行是否值得

最有用的问题是：**不看对方的中间过程，作者能否按约定独立完成并验收？** 能，还要比较并行节约的关键路径时间与派工、等待和集成成本。不能，先统一接口或保持一个作者。并行适合独立模块、互不依赖的调查、可丢弃的上下文，不适合几个代理同时决定同一数据模型。

| 证据 | 结果和适用范围 | 配置取舍 |
| --- | --- | --- |
| [When Are Parallel Subagents Effective for Coding? v1](https://arxiv.org/html/2611.33893v1) | NL2Repo 与 ProgramBench 各分层抽 30 题，研究按规格构建仓库。原生 Codex 并行在自然结束时通常多过约 1–5 个百分点的隐藏测试，成本约为单代理的 2.6–3.8 倍；等成本时没有领先。在部分困难题上，先探查参考程序可追回部分收益；极长预算下，3 个特选困难题还显示了重开上下文和模块化的价值。 | 先跑已有入口或参考实现。小改动不固定委派；这不是修 bug 的提速实验。 |
| [HarnessTax v1，§8.1](https://arxiv.org/html/2612.05657v1) | 在 Terminal-Bench 2.0 选取的 15 题上，对 Codex 0.146.0（GPT-5.6 Sol，high）单独加主动委派指令，成本约 3 倍，平均耗时从 4.4 到 5.4 分钟，成功率 63.3% 与 60.0% 的差异未达到显著水平。另一组任务中子代理有时没收到禁止联网的限制。 | 这是特定模型和委派策略的对照，不是禁止并行的依据。派工时明确原始禁止事项，不能假设新上下文已知。 |
| [ParallACT v1](https://arxiv.org/html/2611.00314v1) | 全集 155 对任务。Claude Opus 4.8 只测其中 85 对：单作者看到两份规格时，互补任务联合通过率 86%，互不知情地并行则为 57%；冲突规格 62% 对 16%。实验没有中央协调者。 | 上下文隔离不能丢掉共同约束。共享输入、输出、失败语义和写入归属先定，变化后通知相关作者。 |
| [CAID v2，表 2](https://arxiv.org/html/2603.21489v2) | Commit0-Lite 上 Claude Sonnet 4.5 从单代理到四名工作者加协调者，分数从 53.1 到 59.1，耗时约为原来的 2.3 倍，成本约为 4.3 倍。隔离工作树优于只靠提示分工。 | 难题能用成本换质量；不要把开更多窗口当作加速。共享构建产物、数据库或端口仍要分开。 |
| [Anthropic 多代理研究](https://www.anthropic.com/research/multi-agent-research-system)与[跨领域规模对照](https://arxiv.org/abs/2512.08296) | 前者的 +90.2% 来自内部广度研究评测，也明确指出许多编码任务共享上下文；后者可拆金融推理与顺序规划相对变化分别可达 +80.8%、−70%。 | 只说明任务结构重要，不能用来预计本项目速度。 |

工业实践也有相反方向。[Cursor 的长任务实验](https://cursor.com/blog/scaling-agents)中，平级抢锁和专门的集成角色都曾成为瓶颈；[Anthropic 的企业实践](https://claude.com/resources/articles/building-agents-when-to-fold-subagents-into-your-main-agent-loop)把一些路由和领域角色并回主循环，用 skill 按需展开知识，以减少交接损失。[并行 C 编译器实验](https://www.anthropic.com/research/building-c-compiler)甚至没有调度代理，但依赖强测试和能切开的工作。保留一个集成负责人，是为了在交互场景里明确谁对完整结果负责，而不是把组织结构复制成角色。

[Superpowers 的子代理开发技能](https://github.com/obra/superpowers/blob/main/skills/subagent-driven-development/SKILL.md)与“每个任务一个新作者，先自查，再独立评审，最后整体复审”的设想很接近。对任务边界已经稳定、局部错误很贵的批量计划很有吸引力。同一项目的 [executing-plans](https://github.com/obra/superpowers/blob/522986dabe61efd8bee711a6ffe30df679cf6195/skills/executing-plans/SKILL.md) 则由一位作者逐项实现并测试，整条分支最后再交给新评审。两种都是实践约定。我们保留新上下文、作者自查和集成负责人；把固定逐项评审换成**有明确代价和反例的问题**：例如两项单独正确、合在一起冲突；数据格式变化可能使旧数据不可读；取消后可能继续扣费。新增一个别名或改拼写一般不需要这套过程。

**派工比拆文件更重要。** 交给作者“只改 CSV；保留名称原文、数量转成整数、坏输入失败；不可改入口和验收；跑过的命令、结果和缺口交回”即可，无需复制主会话记录。给评审看原题与结果，不先宣布“作者证明了没问题”。[预注册交接研究](https://arxiv.org/html/2612.04274v1)在条件约束任务上比较完整请求和摘要、结构化和自由文本交接等，没有发现跨任务组稳定的优胜格式；这不是代码实验，不应据此强制 JSON 交接。衡量并行的净收益，用串行耗时对比**分派 + 最慢依赖链 + 集成与返工**，另算所有代理的总成本和人的评审时间，参见 [The Orchestration Tax](https://addyosmani.com/blog/orchestration-tax/)。

### 评审能发现什么

**建议把一次独立终审花在可能漏掉的行为上。** 一个具体例子是[本地导入器实验](validation.md)：两位作者的自测和集成验收都通过，评审仍指出文件打开后才读失败会丢路径。主会话注入 `EIO`，在两个格式上复现并修复。只看返回码就发现不了它。这是一次有效发现，不能推算平均回报。

| 对照 | 读到的结果 | 不能推出的结论 |
| --- | --- | --- |
| [MergeReady-Bench v1，§6、表 2](https://arxiv.org/html/2612.02506v1) | 在 Claude Code / Opus 5.5 上，C8 自审换为 E2 只读子代理，测试解决数 38 → 44，可合并数 22 → 31，每组 70 次，平均成本 $0.44 → $0.81。再加简洁性检查的 E4 为 34/70，与 E2 无显著差异。 | 只有 7 个 Vue 任务，每题 10 次，筛选和测量用的是同一批题，可合并标准含模型判断。主检验比较的是各组与基线，不能把摘要的 23% → 49% 全归因于评审。 |
| [Autonomous Code Review v1，表 1](https://arxiv.org/pdf/2611.10098v1) | 12 个历史问题，跨厂商单轮评审，计划 48 次、完成 40 次。复评前后都是 4 过、36 败，没有一次翻转。 | 评审只看有限的 diff，不能用工具，8 次未完成。不能据此否定能看调用者、带验证证据的评审。 |
| [Claude Code 团队，图 D](https://claude.dev/blog/solving-code-review-at-anthropic/) | 限制轮次、复评聚焦增量、按缺陷类别反馈并去重后，内部 PR 通过所需平均评审次数 2.08 → 1.32，需五轮以上的比例 8.9% → 1.5%。 | 多项调整同时发生，不是单独增加轮次上限的因果效果。修复有反例和回归检查时，优先重跑该检查，只有新增风险或明确要求才重开评审。 |

1. **作者先跑真实路径。** 只说“看起来对”不能交付。作者删掉顺手加的东西，保留必要测试，返回改动路径、执行结果和缺口。主会话核对组合后的行为，尤其是跨模块丢失的约束。[MAST](https://arxiv.org/abs/2503.13657)在 7 个框架的 1,600 多条轨迹中区分了规格、代理间错位和验证失败；这是分类，不是加一轮检查就一定有效的证据。
2. **独立评审找可证伪的问题。** “一个请求失败后还会返回部分成功吗？”比“看看是否足够优雅”容易验证。评审看原始需求、当前代码、调用方和原始结果，不看作者辩解。只报位置、触发条件、影响和最小修法；没有问题是有效答案。需要执行时由主会话或作者复现。[Claude Code 团队](https://claude.dev/blog/solving-code-review-at-anthropic/)关注真实缺陷与噪声；[长任务实验](https://www.anthropic.com/research/harness-design-long-running-apps)的独立评估者实际操作应用，后续更强模型移除固定 sprint，只在末尾评估。只读代码评审不能替代它的浏览器测试。
3. **不按人数投票。** [When Single Agent Is Enough v1](https://arxiv.org/html/2611.23283v1)的 328 个 Java 样本中，评审意见准确率随实现反转：单/多代理分别为 55.8%/48.6%，换用 ReAct 后为 63.6%/74.9%。这主要是模型评价评论质量，不是真实漏报率。另见[人机评审观察](https://arxiv.org/abs/2603.15911)。因此由具体风险触发第二意见，而不是给每个作者安排一名评审。

## 根规则、技能和角色放在哪里

| 载体 | Claude Code | Codex CLI |
| --- | --- | --- |
| 持久偏好 | [CLAUDE.md](https://code.claude.com/docs/en/memory) 保持简短、具体，项目特例留在项目内。 | [AGENTS.md](https://learn.chatgpt.com/docs/agent-configuration/agents-md) 按全局、项目根到当前目录发现。本仓库特意通过 [dev profile](https://learn.chatgpt.com/docs/config-file/config-reference) 的 `developer_instructions` 注入个人偏好，不覆盖普通入口的全局文件。 |
| 可重复的做法 | [Skill](https://code.claude.com/docs/en/skills) 先提供名称、描述，再加载正文。 | [原生技能](https://learn.chatgpt.com/docs/build-skills)也按需加载。这里的 develop 只供开发入口，根规则指向实际文件，未注册成全局技能。 |
| 委派与隔离 | [普通具名子代理](https://code.claude.com/docs/en/sub-agents#what-loads-at-startup)默认新上下文，仍有项目指令；fork 继承历史。工具白名单可把评审限制为读文件。 | [CLI 委派](https://learn.chatgpt.com/docs/agent-configuration/subagents)可由用户、适用项目规则或技能明确要求。开发入口指示独立工作用 `fork_turns="none"`。只读要求不是独立沙箱，权限继承父会话。 |
| 硬性动作 | [command hook](https://code.claude.com/docs/en/hooks-guide)在指定事件执行；prompt/agent hook 仍依赖模型判断。 | [Codex hooks](https://learn.chatgpt.com/docs/hooks)的非托管定义须按内容信任；已改动但未重新信任的 hook 会跳过。不能当作唯一合并门禁。 |

| 载体 | Grok Build 终端 | Antigravity CLI（agy） |
| --- | --- | --- |
| 持久偏好 | [规则文件](https://docs.grok.com/build/features/project-rules.md)冲突时深层优先。`--rules` 追加系统提示，不据此推断与文件冲突时的优先级。 | [附加工作区](https://antigravity.google/docs/customization-discovery/)也参与发现。规则叠加，不递归找子目录。[规则预算](https://antigravity.google/docs/rules/)超限时大文件可能降为按需读取。 |
| 可重复的做法 | [技能发现](https://docs.grok.com/build/features/skills-plugins-marketplaces.md)默认不含 `~/.grok-dev/skills`，用绝对路径。 | [技能](https://antigravity.google/docs/skills/)先给名称和描述；CLI 的 `~/.gemini/antigravity-cli/skills`、`~/.gemini/skills` 优先于工作区同名技能。根规则也给出文件路径。 |
| 委派与隔离 | [具名子会话](https://docs.grok.com/build/features/subagents.md)有自己的上下文，向主会话返回摘要。用户级角色也能从普通 Grok 发现。 | [新子代理](https://antigravity.google/docs/subagents/)不继承父会话历史，重新唤醒已有代理会保留它的历史。限制工具与隔离文件是两件事。 |
| 硬性动作 | [hook](https://docs.grok.com/build/features/hooks.md) 默认执行失败放行，仅 `PreToolUse` 和 `UserPromptSubmit` 支持 `failClosed`；被动事件忽略 stdout。 | [用户和工作区 hook](https://antigravity.google/docs/hooks/)出错默认放行。拒绝操作须正常退出并返回 `{"decision":"deny"}`；Stop 请求继续前检查 `continuationActive`。 |

这两个客户端也有原生编排：[Grok 工作流](https://docs.grok.com/build/features/workflows.md)用 JavaScript，达到代理预算会暂停；[agy 动态工作流](https://antigravity.google/docs/dynamic-workflows/)用 Python，支持并行和串行阶段。它们适合需要重复分派的任务；功能是否启用要看版本、账号和工作区信任。不能假设一套 hook 或脚本能在四端执行同样的控制流。

事件回调同样需要退出条件。[Claude Stop](https://code.claude.com/docs/en/hooks#stop) 与 [Codex Stop](https://learn.chatgpt.com/docs/hooks#stop) 都提供 `stop_hook_active`。若某个项目确需在退出前跑快速检查，先限定路径与事件，多个步骤有依赖就放在一个命令内；只为可修复的新失败返回具体诊断，已触发续跑仍失败就交还现场，不能把退出当作验收。Codex 同事件的多个命令 hook 并发启动，不能靠声明顺序串行化。[Ralph Loop 的实现](https://github.com/anthropics/claude-plugins-official/blob/main/plugins/ralph-loop/hooks/stop-hook.sh)用迭代上限和完成标记控制重复，标记本身不检查产物。不可漏跑的检查仍放必过 CI。

[OpenAI 的建议](https://learn.chatgpt.com/guides/best-practices)、[GPT-6 Astra 团队复盘](https://developers.openai.com/blog/rethinking-skills-and-prompts-for-gpt-6-astra)、[Claude Code 最佳实践](https://code.claude.com/docs/en/best-practices)和 [HumanLayer 的社区实践](https://www.humanlayer.dev/blog/writing-a-good-claude-md)都指向短而具体的入口和按需展开。这里有三组值得区分的证据：

- **给更多上下文不保证更准。** [Evaluating AGENTS.md v3](https://arxiv.org/html/2602.11988v3)在 SWE-bench Lite、CTXbench 上比较有无上下文文件，自动生成文件平均多花 20%、23%；人工维护的文件相对无文件的成功率差异不显著（p=0.21）。另一项[对 10 个仓库、124 个 PR 的回放](https://arxiv.org/html/2601.20404v2)发现有人工文件时中位耗时从 98.57 降到 70.34 秒，但未验证功能等价。两者不能合并成一条普遍的收益率。
- **技能有价值的前提是提供了缺失的操作知识。** [SkillsBench v4](https://arxiv.org/html/2602.12670v4)的 87 题、18 种模型与执行器配置，精选技能将平均通过率从 33.9% 提升到 50.5%，其中 16 道软件工程题为 37.6% → 49.2%。这是配套技能和固定验收的实验，不是给每个角色写一个 skill 就能复制的增益。参考 [Anthropic 的技能设计](https://www.anthropic.com/research/equipping-agents-for-the-real-world-with-agent-skills)，这里只按需加载派工和集成决策。反例是[四题小样本](https://arxiv.org/html/2612.08318v1)：GPT-5.5 不加技能时通过了 97% 的留出测试。任务选择和基线能力会改变结论，优化 skill 前应有一次不用它的对照。
- **长度只是成本代理。** [Instruction Adherence](https://arxiv.org/abs/2605.10039)在 1,650 次 Claude Code 会话中测的是简单注解，并未检出四种文件结构变量的稳定差异；会话内遵循率变化是探索性结果。它既不证明“每 200 行必须拆文件”，也不证明长提示无代价。另一项[政策措辞实验](https://arxiv.org/html/2611.04367v1)在 86 个任务里只植入一条政策，条件式的遵循率较低，直接指令与解释式谁更好则因模型而异。对硬约束用直接措辞，偏好仍要写适用条件。按 [Osmani 的审计建议](https://addyosmani.com/blog/audit-your-agent-files/)，模型或运行环境变化后，让每条常驻规则重新证明价值。

**把路径和命令当作会过期的工程信息。** [When Instruction Files Go Stale](https://arxiv.org/html/2611.09802v1)用两个模型重放 22 个维护任务；过期测试命令在 80 次中被执行 78 次，另一条与任务无关的过期路径则从未被走过。[架构声明核查](https://arxiv.org/html/2611.29916v1)发现 184 条可核对的依赖规则中有 33 条在写下的当天就已被违反。因此项目应把运行办法放在实际维护的入口附近，检查时也要看跑到了哪些用例。用户级 profile 不内置特定项目的测试命令或分层结构。

## 极简如何落在代码上

[奥卡姆剃刀的前提](https://plato.stanford.edu/entries/simplicity/)是其他条件相当。应用到代码上，先固定行为、资源上限、数据约束和运行环境，再比较需要理解和维护的概念。省一个函数却让三个调用者重复判断，不算更简洁。

| 偏好 | 判断方法 | 应保留的例外 |
| --- | --- | --- |
| 奥卡姆剃刀 | 用同一需求和约束比较两个实现。去掉注册表、接口或配置以后，谁的调用变复杂、哪条规则重复了？没有就删。 | 隐藏真实复杂性的模块；不要把只在表面相似的逻辑合成一串开关。见 [YAGNI](https://martinfowler.com/bliki/Yagni.html)、[The Wrong Abstraction](https://sandimetz.com/blog/2016/1/20/the-wrong-abstraction)。 |
| 现代、轻量 | 先找项目里合适的实现，再用目标运行时已有标准库和平台 API；小逻辑直接写。 | 合适的库能消除协议实现、维护和安全风险时值得引入。比较自己维护的总成本和引入成本，不以包数计分。见 [Russ Cox](https://research.swtch.com/deps)。 |
| 少校验 | 在信任边界把输入变成可用值，内部直接使用。JSON 解析器负责语法，业务负责数量必须是正整数，不在每层重新解析。 | 不可信输入、权限、资源和存储完整性限制是真需求。解析器未保证的条件要查，见 [Parse, don’t validate](https://lexi-lambda.github.io/blog/2019/11/05/parse-don-t-validate/)。 |
| 少错误处理 | 错误尽早暴露，能恢复、释放资源、加必要上下文或隔离单个请求时才处理。 | 首次无文件和已有文件损坏不是一种情况；后者不能当空数据继续写。见 [Jim Shore, Fail Fast](https://martinfowler.com/ieeeSoftware/failFast.pdf)、[Rob Pike](https://go.dev/blog/errors-are-values)。 |
| 少注释、无包袱 | 靠命名和结构说明做了什么，注释解释违反直觉的约束。替换内部实现时改调用方，删除旧分支。 | 项目要求的公开文档、接口和在用数据优先；未经授权不做破坏性变更。只写 why 是个人偏好，[Google 评审指南](https://google.github.io/eng-practices/review/reviewer/looking-for.html)还有例外。 |

这里把“进攻性编程”理解为**让缺陷立刻可见**。它不等于把所有失败都当成程序缺陷。三个判断可以消除大量样板，同时保留真正必要的处理：

1. **内部不变量被打破**：优先用类型、构造过程和清晰前置条件使非法状态难以出现，剩下的让测试、断言或原始错误尽快暴露。不要捕获后填一个看似正常的值。
2. **外部失败可以预期**：找不到文件、输入格式错误、连接中断，向有决策权的调用方返回错误。在 CLI 边界只输出一次带路径和原因的诊断；在服务里隔离失败请求，释放资源。不是每层都加 try，也不是让整台服务退出。参见 [Rust 对预期错误和缺陷的区分](https://doc.rust-lang.org/book/ch09-03-to-panic-or-not-to-panic.html)、[PEP 20](https://peps.python.org/pep-0020/)。
3. **标准库没有保证业务语义**：例如 CSV 严格模式仍会接受未引用字段中的裸引号。题面明令拒绝才补查，用一条解释原因的注释即可。不能因此另写一整套 CSV。相比行数，更重要的是替换实现时，调用方和行为测试是否需要跟着改。参见 [Software Engineering at Google](https://abseil.io/resources/swe-book/html/ch12.html) 和 [Linux 注释规范](https://www.kernel.org/doc/html/latest/process/coding-style.html#commenting)。

[Claude 提示指南](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices#overeagerness)也给出了避免过度工程的具体例子。[社区维护的 Karpathy 风格规则](https://github.com/forrestchang/andrej-karpathy-skills/blob/main/CLAUDE.md)强调不为猜测的未来扩展；[官方 code-simplifier](https://github.com/anthropics/claude-plugins-official/blob/main/plugins/code-simplifier/agents/code-simplifier.md)强调显式、清晰与保留行为。两者相遇时，先问删掉一层会让谁理解更多细节，再决定是否删掉。

不要把“少测试”“不捕获异常”设成绝对指标。[Sonnet 5.5 指南](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-sonnet-5-5)同时记录低 effort 可能漏测，和 max 下限制自行追加评审可节省约三分之一成本的实验。四端通用规则应规定**哪些行为必须证实**，而不是统一规定跑几遍。

[TigerStyle](https://github.com/tigerbeetle/tigerbeetle/blob/main/docs/TIGER_STYLE.md)提供了有用的反例：它也区分程序缺陷和操作失败，却会在持久化系统里积极断言前后条件和不变量。“进攻性”决定**什么时候暴露错误**，断言密度取决于错误代价。一次性脚本内部不必层层检查已经解析的整数，要写回不可替代的账本时，保证写入原子性、失败不覆盖旧数据却比少写几行重要。

### 连续迭代中的劣化

[ReviewBench-M v1](https://arxiv.org/html/2612.07307v1)从 91 个仓库筛出 100 个维护性评审任务，13 个模型共 1,300 次。90.1% 通过第一关，但其中 51.9% 未获三个模型评委一致认可。任务刻意选自已有重构意见的 PR，评分参考人类合入的修复，不能外推到所有绿灯提交。可直接借用的是失败类型：迁移只改一半、薄包装、未覆盖路径坏掉、重构过头。集成者从实际入口追到所有消费者，确认旧路径已退出，能比只读新函数看得更全。

[SlopCodeBench](https://arxiv.org/abs/2603.24755)让 15 种编码代理在 36 题、196 个检查点上扩展自己的代码，77% 的轨迹结构侵蚀增加，75.5% 冗余增加。明确质量提示能改善初始值，却没有改变恶化速率。[More Code, Less Reuse](https://arxiv.org/abs/2601.21276)也指出遗漏项目已有实现的问题。[RECAP](https://arxiv.org/abs/2608.13292)分析 28 种修复方法，已通过测试的补丁仍可能更复杂；专门训练的精简器和简单追加“把补丁缩短”的提示不是同一干预。不能据此强制每轮让新模型改写代码。

因此，作者在交付前删自己引入的多余代码，集成者重点看局部不易看见的重复。已有两份适配器各自定义“什么是合法记录”时，把共同约束收回一处；若少写三行会丢失取消清理，就保留。评判门槛是行为保持和读者理解成本，参见 [Willison](https://simonwillison.net/2026/Aug/19/conceptual-integrity-and-counting-lines-of-code/)。[本仓库早期小样本](validation.md)也没有证明强制“扩展先重构”有用。

## 性能：给程序选并发模型

**先确定端到端指标和负载，再选并发原语。** 例如 12 次独立阻塞读，保序、最多 4 个同时读，单批中位耗时至少减半。不要用子代理的完成时间、CPU 占用率或微基准替代用户等待时间。[Abseil 性能经验](https://abseil.io/fast/7)和 [Brendan Gregg 的方法](https://www.brendangregg.com/methodology.html)都强调先定位影响实际负载的瓶颈。优先改算法、数据结构、批处理、重复工作和复制；简单实现达到目标就停。

| 观察到的瓶颈 | 值得测的最小变化 | 不能遗漏 |
| --- | --- | --- |
| 独立 I/O，有异步 API | 在既有事件循环中并发等待，不再包一层线程。 | 限制任务创建和在途数，失败与取消后回收同伴；[asyncio](https://docs.python.org/3.14/library/asyncio-task.html) 的任务组合会影响异常类型和取消语义。 |
| 独立 I/O，只有阻塞 API | 有界线程池，保留调用方接口。 | 限制工作线程数量不等于限制排队。[Python 3.14 的 map](https://docs.python.org/3.14/library/concurrent.futures.html) 没有 `buffersize` 时会提前收集输入；[Go 管线示例](https://go.dev/blog/pipelines)展示如何限流和通知上游退出。 |
| CPU 热点 | 运行时支持真正并行时测线程；否则比较原生操作、独立解释器或进程池。 | 将启动、序列化、复制、内存和退出算进去。带 GIL 的 CPython 单解释器纯 Python 线程与释放 GIL 的扩展不同；3.14 独立解释器仍需传输数据。[Node worker_threads](https://nodejs.org/api/worker_threads.html)也主要针对 CPU 而非原生异步 I/O。 |

**先证明运行的是改过的路径。** [AMMO，§5.1–5.2](https://arxiv.org/html/2612.15505v1)在 vLLM 上记录了两种相反的结果：一个局部快 1.8 倍的候选端到端收益最多 0.01%，原因是原来的耗时已被其他工作遮住；另一个有效改动只是让调用确实走到已有的快速实现。这是特定部署的工程报告。通用做法是先确认瓶颈和真实调用路径，再关闭会干扰计时的探针，以相同的输入和资源重测。

**取消等待，不等于停止执行。** [Tokio 的 `spawn_blocking`](https://docs.rs/tokio/latest/tokio/task/fn.spawn_blocking.html) 一旦开始，`abort` 就不能终止该操作。线程适合重叠等待，但若必须中止实际工作，需要底层调用支持取消或协作退出。反过来，是否可以用线程并行计算取决于运行时，[CPython 的普通与自由线程构建](https://docs.python.org/3.14/library/threading.html#gil-and-performance-considerations)就不相同。

用同样的输入、资源和测量方式比较，核对结果、顺序和错误；有取消契约时还要看退出后是否仍在干活。分别测典型负载与小批量，报告观察值而非保证倍数。具体反例及数据见[独立检查](validation.md)和[可执行样例](../evals/README.md)。

## 让结论可以被推翻

[Hashimoto](https://mitchellh.com/writing/my-ai-adoption-journey)建议从真实失败改进 harness。[LangChain 的实验](https://www.langchain.com/blog/improving-deep-agents-with-harness-engineering)固定 GPT-5.2-Codex，调整提示、工具和中间件后在 Terminal-Bench 2.0 从 52.8% 到 66.5%；这是组合实验，不能把收益归给某个 hook。相反，[Harness or Model?](https://arxiv.org/abs/2609.11987)在同模型配对的私有任务上没有分辨出原生与通用 harness 的平均优势，置信区间仍然很宽。[176 组组件对照](https://arxiv.org/abs/2609.20804)也发现规划和工具对不同模型的作用不同。

按 [OpenAI 的技能评估](https://developers.openai.com/blog/eval-skills)与 [Anthropic 的代理评估](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)，用固定输入和外部结果做第一判据。先比小任务、跨模块变更、连续扩展和性能任务，再比耗时、token、返工及新增维护面。固定模型、effort、起始文件与资源，每个条件重复并保留失败样本；注意[基础设施噪声](https://www.anthropic.com/research/infrastructure-noise)。若要判断委派本身的价值，必须固定其余规则只改变委派条件。若强制编排没有持续消除一个可复现的失败，或缩短关键路径，就不为它增加运行系统。
