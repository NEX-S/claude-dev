# Claude Code 与 Codex 的开发配置：把判断留给模型，把硬约束交给程序

2026-12-13 核对。目标是个人在可信项目中交互式开发。结论适用于这类启动配置，不是对所有模型、所有仓库的性能承诺。涉及个人偏好的地方给出工程取舍，涉及数字的地方标出实验对象。运行结果另见[本地验证](validation.md)。

**推荐主会话既做作者也做协调者。** 小改动自己完成；可独立交付的部分按依赖并行，写入者自查自测；集成后根据未解决的风险请新上下文评审。默认用短根规则、一个按需的 develop、原生角色和项目已有检查。不加全局 Stop hook、图运行时或固定五阶段流水线。

## 哪些事必须写成代码

| 想解决的问题 | 最小可行做法 | 不能由它保证的事 |
| --- | --- | --- |
| 希望少建层、少写兜底，按需并行 | 常驻偏好 + 按需读取的 skill | 模型每次都照做 |
| 某任务需读大量资料或独立判断 | 给一个明确问题，派一个独立上下文 | 共享文件和权限自然隔离 |
| 产物必须满足输入契约、依赖方向或性能预算 | 真实入口测试、已有 linter、基准；合并前不能漏的检查放进必过 CI | 审美或架构自动正确 |
| 必须在某次工具调用前阻止操作，或调用后立即反馈 | 项目级、已信任的命令 hook 调用同一检查，限定事件与路径 | 覆盖 CLI 外的操作，或代替 CI |
| 每次无人值守交付都要按同一顺序走 | 普通脚本或 CI job，明确退出码、重试上限和失败交接 | 主观判断变成确定性判断 |
| 多个分支要等待审批、崩溃恢复、跨进程继续 | 显式状态、持久检查点、可重放的步骤，必要时用图运行时 | 部署等外部副作用自动只发生一次 |

升一级前，先指出一次具体的失败：缺上下文、缺可运行的反馈，还是明明有检查却会漏跑？能用一条命令发现的问题，优先让它返回明确错误和修法。没有可靠判据时，循环询问“还能再优雅一点吗”只会增加开销和改坏的机会。

### Harness、loop、graph 各管什么

- **Harness 是工作环境。** [OpenAI 对 Codex 内层循环的拆解](https://openai.com/index/unrolling-the-codex-agent-loop/)说明原生 CLI 已处理模型、工具和结果之间的往返。[Böckeler](https://martinfowler.com/articles/harness-engineering.html)把开发者可以调整的部分分为事前引导和事后反馈。[OpenAI 的工程团队](https://openai.com/index/harness-engineering/)用短索引指向仓库知识，让代理能启动应用、看 UI 和指标，把依赖方向等少数规则写成检查。它也采用严格分层和多轮评审，那是一个大型产品的选择，不是小 CLI 的先决条件。
- **Loop 决定“根据什么继续，何时退出”。** 交互任务只需“确定行为 → 跑入口 → 对照预期 → 按失败修正 → 回测”。验收通过就停；相同失败复现，换解释或定位缺失前提。[Codex Goals](https://developers.openai.com/cookbook/examples/codex/using_goals_in_codex) 和 [Claude /goal](https://code.claude.com/docs/en/goal)适合可验证的长目标。它们的完成判断仍需要外部证据。[Osmani](https://addyosmani.com/blog/loop-engineering/) 和 [Claude 团队](https://claude.com/blog/getting-started-with-loops)还讨论了按事件或时间重复启动的自治循环。[Loop Engineering 调研](https://arxiv.org/abs/2608.21884)在 36,710 个仓库中以启发式方法识别出 217 个自治循环；论文提出了对照实验设计，并未证明状态文件、预算和验证代理的组合普遍提效。
- **Graph 明确依赖关系、协作关系与运行状态。** [Graph Engineering 综述](https://arxiv.org/html/2608.21156v2)区分这三个视角，并不要求它们都落成代码。以[导入器](../evals/task.md)为例，任务图是“约定记录结构 → CSV、JSON 两支并行 → 唯一入口集成 → 验收”，失败回到对应作者。协作图是一个主会话联系两个写入者和一个只读评审。状态是当前文件、在跑的任务和最近一次失败。三张图不必同构，两个分支不必对应两个常驻代理，更不用新建数据库。这也不同于 [Aider 的仓库符号关系图](https://aider.chat/docs/repomap.html)，后者用于选择相关上下文。
- **硬流程和自主步骤可以组合。** [Anthropic 的工作流分类](https://www.anthropic.com/engineering/building-effective-agents)和 [LangGraph 示例](https://docs.langchain.com/oss/python/langgraph/workflows-agents)都区分固定路径与动态决策。[Stripe Minions](https://stripe.dev/blog/minions-stripes-one-shot-end-to-end-coding-agents-part-2)面对无人值守的重复 PR 任务，把 lint、推送等写成确定节点，实现和修 CI 留给模型，全量 CI 最多两轮。这个数字不是通用预算。真正要中断再恢复时，先弄清[检查点](https://docs.langchain.com/oss/python/langgraph/checkpointers)和[重放](https://docs.langchain.com/oss/python/langgraph/interrupts#side-effects-called-before-interrupt-must-be-idempotent)：审批前的写操作可能再次执行，需分离副作用或按业务键去重。

## 并行是否值得

最有用的问题是：**不看对方的中间过程，作者能否按约定独立完成并验收？** 能，还要比较并行节约的关键路径时间与派工、等待和集成成本。不能，先统一接口或保持一个作者。并行适合独立模块、互不依赖的调查、可丢弃的上下文，不适合几个代理同时决定同一数据模型。

| 证据 | 结果和适用范围 | 配置取舍 |
| --- | --- | --- |
| [When Are Parallel Subagents Effective for Coding? v1](https://arxiv.org/html/2611.33893v1) | NL2Repo 与 ProgramBench 各分层抽 30 题，研究按规格构建仓库。原生 Codex 并行在自然结束时通常多过约 1–5 个百分点的隐藏测试，成本约为单代理的 2.6–3.8 倍；等成本时没有领先。先探查参考程序可追回部分收益。 | 先跑已有入口或参考实现。小改动不固定委派；这不是修 bug 的提速实验。 |
| [ParallACT v1](https://arxiv.org/html/2611.00314v1) | 全集 155 对任务。Claude Opus 4.8 只测其中 85 对：单作者看到两份规格时，互补任务联合通过率 86%，互不知情地并行则为 57%；冲突规格 62% 对 16%。实验没有中央协调者。 | 上下文隔离不能丢掉共同约束。共享输入、输出、失败语义和写入归属先定，变化后通知相关作者。 |
| [CAID v2，表 2](https://arxiv.org/html/2603.21489v2) | Commit0-Lite 上 Claude Sonnet 4.5 从单代理到四名工作者加协调者，分数从 53.1 到 59.1，耗时约为原来的 2.3 倍，成本约为 4.3 倍。隔离工作树优于只靠提示分工。 | 难题能用成本换质量；不要把开更多窗口当作加速。共享构建产物、数据库或端口仍要分开。 |
| [Anthropic 多代理研究](https://www.anthropic.com/research/multi-agent-research-system)与[跨领域规模对照](https://arxiv.org/abs/2512.08296) | 前者的 +90.2% 来自内部广度研究评测，也明确指出许多编码任务共享上下文；后者可拆金融推理与顺序规划相对变化分别可达 +80.8%、−70%。 | 只说明任务结构重要，不能用来预计本项目速度。 |

工业实践也有相反方向。[Cursor 的长任务实验](https://cursor.com/blog/scaling-agents)中，平级抢锁和专门的集成角色都曾成为瓶颈；[Anthropic 的企业实践](https://claude.com/resources/articles/building-agents-when-to-fold-subagents-into-your-main-agent-loop)把一些路由和领域角色并回主循环，用 skill 按需展开知识，以减少交接损失。[并行 C 编译器实验](https://www.anthropic.com/research/building-c-compiler)甚至没有调度代理，但依赖强测试和能切开的工作。保留一个集成负责人，是为了在交互场景里明确谁对完整结果负责，而不是把组织结构复制成角色。

### 评审能发现什么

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

[OpenAI 的建议](https://learn.chatgpt.com/guides/best-practices)、[GPT-6 Astra 团队复盘](https://developers.openai.com/blog/rethinking-skills-and-prompts-for-gpt-6-astra)、[Claude Code 最佳实践](https://code.claude.com/docs/en/best-practices)和 [HumanLayer 的社区实践](https://www.humanlayer.dev/blog/writing-a-good-claude-md)都指向短而具体的入口和按需展开。这里有三组值得区分的证据：

- **给更多上下文不保证更准。** [Evaluating AGENTS.md v3](https://arxiv.org/html/2602.11988v3)在 SWE-bench Lite、CTXbench 上比较有无上下文文件，自动生成文件平均多花 20%、23%；人工维护的文件相对无文件的成功率差异不显著（p=0.21）。另一项[对 10 个仓库、124 个 PR 的回放](https://arxiv.org/html/2601.20404v2)发现有人工文件时中位耗时从 98.57 降到 70.34 秒，但未验证功能等价。两者不能合并成一条普遍的收益率。
- **技能有价值的前提是提供了缺失的操作知识。** [SkillsBench v4](https://arxiv.org/html/2602.12670v4)的 87 题、18 种模型与执行器配置，精选技能将平均通过率从 33.9% 提升到 50.5%，其中 16 道软件工程题为 37.6% → 49.2%。这是配套技能和固定验收的实验，不是给每个角色写一个 skill 就能复制的增益。参考 [Anthropic 的技能设计](https://www.anthropic.com/research/equipping-agents-for-the-real-world-with-agent-skills)，这里只按需加载派工和集成决策。
- **长度只是成本代理。** [Instruction Adherence](https://arxiv.org/abs/2605.10039)在 1,650 次 Claude Code 会话中测的是简单注解，并未检出四种文件结构变量的稳定差异；会话内遵循率变化是探索性结果。它既不证明“每 200 行必须拆文件”，也不证明长提示无代价。按 [Osmani 的审计建议](https://addyosmani.com/blog/audit-your-agent-files/)，模型或运行环境变化后，让每条常驻规则重新证明价值。

## 极简如何落在代码上

| 偏好 | 判断方法 | 应保留的例外 |
| --- | --- | --- |
| 奥卡姆剃刀 | 用同一需求和约束比较两个实现。去掉注册表、接口或配置以后，谁的调用变复杂、哪条规则重复了？没有就删。 | 隐藏真实复杂性的模块；不要把只在表面相似的逻辑合成一串开关。见 [YAGNI](https://martinfowler.com/bliki/Yagni.html)、[The Wrong Abstraction](https://sandimetz.com/blog/2016/1/20/the-wrong-abstraction)。 |
| 现代、轻量 | 先找项目里合适的实现，再用目标运行时已有标准库和平台 API；小逻辑直接写。 | 合适的库能消除协议实现、维护和安全风险时值得引入。比较自己维护的总成本和引入成本，不以包数计分。见 [Russ Cox](https://research.swtch.com/deps)。 |
| 少校验 | 在信任边界把输入变成可用值，内部直接使用。JSON 解析器负责语法，业务负责数量必须是正整数，不在每层重新解析。 | 不可信输入、权限、资源和存储完整性限制是真需求。解析器未保证的条件要查，见 [Parse, don’t validate](https://lexi-lambda.github.io/blog/2019/11/05/parse-don-t-validate/)。 |
| 少错误处理 | 错误尽早暴露，能恢复、释放资源、加必要上下文或隔离单个请求时才处理。 | 首次无文件和已有文件损坏不是一种情况；后者不能当空数据继续写。见 [Jim Shore, Fail Fast](https://martinfowler.com/ieeeSoftware/failFast.pdf)、[Rob Pike](https://go.dev/blog/errors-are-values)。 |
| 少注释、无包袱 | 靠命名和结构说明做了什么，注释解释违反直觉的约束。替换内部实现时改调用方，删除旧分支。 | 项目要求的公开文档、接口和在用数据优先；未经授权不做破坏性变更。只写 why 是个人偏好，[Google 评审指南](https://google.github.io/eng-practices/review/reviewer/looking-for.html)还有例外。 |

[Claude 提示指南](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices#overeagerness)也给出了避免过度工程的具体例子。不要把“少测试”“不捕获异常”设成绝对指标。[Sonnet 5.5 指南](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-sonnet-5-5)同时记录低 effort 可能漏测，和 max 下限制自行追加评审可节省约三分之一成本的实验。两端通用规则应规定**哪些行为必须证实**，而不是统一规定跑几遍。

### 连续迭代中的劣化

[SlopCodeBench](https://arxiv.org/abs/2603.24755)让 15 种编码代理在 36 题、196 个检查点上扩展自己的代码，77% 的轨迹结构侵蚀增加，75.5% 冗余增加。明确质量提示能改善初始值，却没有改变恶化速率。[More Code, Less Reuse](https://arxiv.org/abs/2601.21276)也指出遗漏项目已有实现的问题。[RECAP](https://arxiv.org/abs/2608.13292)分析 28 种修复方法，已通过测试的补丁仍可能更复杂；专门训练的精简器和简单追加“把补丁缩短”的提示不是同一干预。不能据此强制每轮让新模型改写代码。

因此，作者在交付前删自己引入的多余代码，集成者重点看局部不易看见的重复。已有两份适配器各自定义“什么是合法记录”时，把共同约束收回一处；若少写三行会丢失取消清理，就保留。评判门槛是行为保持和读者理解成本，参见 [Willison](https://simonwillison.net/2026/Aug/19/conceptual-integrity-and-counting-lines-of-code/)。[本仓库早期小样本](validation.md)也没有证明强制“扩展先重构”有用。

## 性能：给程序选并发模型

**先确定端到端指标和负载，再选并发原语。** 例如 12 次独立阻塞读，保序、最多 4 个同时读，单批中位耗时至少减半。不要用子代理的完成时间、CPU 占用率或微基准替代用户等待时间。[Abseil 性能经验](https://abseil.io/fast/7)和 [Brendan Gregg 的方法](https://www.brendangregg.com/methodology.html)都强调先定位影响实际负载的瓶颈。优先改算法、数据结构、批处理、重复工作和复制；简单实现达到目标就停。

| 观察到的瓶颈 | 值得测的最小变化 | 不能遗漏 |
| --- | --- | --- |
| 独立 I/O，有异步 API | 在既有事件循环中并发等待，不再包一层线程。 | 限制任务创建和在途数，失败与取消后回收同伴；[asyncio](https://docs.python.org/3.14/library/asyncio-task.html) 的任务组合会影响异常类型和取消语义。 |
| 独立 I/O，只有阻塞 API | 有界线程池，保留调用方接口。 | 限制工作线程数量不等于限制排队。[Python 3.14 的 map](https://docs.python.org/3.14/library/concurrent.futures.html) 没有 `buffersize` 时会提前收集输入；[Go 管线示例](https://go.dev/blog/pipelines)展示如何限流和通知上游退出。 |
| CPU 热点 | 运行时支持真正并行时测线程；否则比较原生操作、独立解释器或进程池。 | 将启动、序列化、复制、内存和退出算进去。带 GIL 的 CPython 单解释器纯 Python 线程与释放 GIL 的扩展不同；3.14 独立解释器仍需传输数据。[Node worker_threads](https://nodejs.org/api/worker_threads.html)也主要针对 CPU 而非原生异步 I/O。 |

用同样的输入、资源和测量方式比较，核对结果、顺序和错误；有取消契约时还要看退出后是否仍在干活。分别测典型负载与小批量，报告观察值而非保证倍数。具体反例及数据见[独立检查](validation.md)和[可执行样例](../evals/README.md)。

## 让结论可以被推翻

[Hashimoto](https://mitchellh.com/writing/my-ai-adoption-journey)建议从真实失败改进 harness。[LangChain 的实验](https://www.langchain.com/blog/improving-deep-agents-with-harness-engineering)固定 GPT-5.2-Codex，调整提示、工具和中间件后在 Terminal-Bench 2.0 从 52.8% 到 66.5%；这是组合实验，不能把收益归给某个 hook。相反，[Harness or Model?](https://arxiv.org/abs/2609.11987)在同模型配对的私有任务上没有分辨出原生与通用 harness 的平均优势，置信区间仍然很宽。[176 组组件对照](https://arxiv.org/abs/2609.20804)也发现规划和工具对不同模型的作用不同。

按 [OpenAI 的技能评估](https://developers.openai.com/blog/eval-skills)与 [Anthropic 的代理评估](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)，用固定输入和外部结果做第一判据。先比小任务、跨模块变更、连续扩展和性能任务，再比耗时、token、返工及新增维护面。固定模型、effort、起始文件与资源，每个条件重复并保留失败样本；注意[基础设施噪声](https://www.anthropic.com/research/infrastructure-noise)。若要判断委派本身的价值，必须固定其余规则只改变委派条件。若强制编排没有持续消除一个可复现的失败，或缩短关键路径，就不为它增加运行系统。
