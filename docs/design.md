# 设计

本项目只做两件事：用提示词表达个人开发偏好，用安装器把它们发布到四个原生客户端。会话、工具循环、子代理、权限与模型选择全部由原生客户端负责。提示词指导决策，原生工具控制能力，项目自己的检查证明行为，三者互不替代。

## 提示词怎么写

常驻规则只保留会反复影响决策的偏好。用具体反例约束范围：只要求添加，就不顺带造编辑、删除和导出。一个机制是否值得保留，取决于删掉它会破坏哪个现有行为、暴露什么复杂性或错过什么可测目标。按需加载的 develop 负责工作之间的关系，角色只处理各自的任务。研究过程、评估记录和设计解释不随会话加载。

“进攻性”是让错误尽早可见，避免在每层重复猜测输入。比如 JSON 解码不保证数量是正整数，在入口检查一次，后面直接使用。没有恢复动作时让异常传播；不能把读取失败当成空结果。不要为少写几行删除数据约束、资源释放、取消处理或有效的回归测试。

## 四端加载

| 内容 | Claude | Codex | Grok | Antigravity CLI（agy） |
| --- | --- | --- | --- | --- |
| 根规则 `templates/CLAUDE.md` | 用户级 CLAUDE.md | dev profile 的 `developer_instructions` | `--rules` 追加到系统提示 | 附加工作区的 `AGENTS.md` |
| develop `templates/skills/develop/SKILL.md` | 原生 skill | 根规则中的绝对路径，按需读取 | 同 Codex | 附加工作区的 `.agents/skills/` |
| 角色 | `agents/*.md`，带工具白名单 | `codex/agents/*.toml`，在 `config.toml` 注册 | `~/.grok/agents/*.md`，只读角色带工具声明 | 附加工作区的 `.agents/agents/*.md`，仅用于委派 |

Claude 通过原生 Skill 工具读取 develop；Codex 和 Grok 使用根规则里的绝对路径，不依赖全局注册。Codex 的 `~/.codex-dev/AGENTS.md` 是安装器生成的根规则副本，实际注入来自 `~/.codex/dev.config.toml` 的 `developer_instructions`。仓库自己的项目指令仍然生效。

子代理是否收到根规则，取决于启动方式。[本机协议检查](validation.md)显示，Claude Code 的具名子代理收到用户级 CLAUDE.md，agy 的五个具名子代理都能读到附加工作区的 AGENTS.md；Codex 的 `fork_turns="none"` 收到项目指令和角色正文，但没有父会话历史或开发根规则。完整分叉会带上父历史和根规则，不能拿来做独立评审。Grok 具名子代理在早期实测中未继承 `--rules`，当前[文档](https://docs.grok.com/build/features/subagents.md)只承诺独立的上下文。只有 Codex、Grok 的写入角色 `dev` 和 `simplify` 各自附带根规则的 Code 段。四端的描述、职责正文和写入角色准则由 [test_contracts.py](../tests/test_contracts.py) 核对。

权限：Claude 角色的 `tools` 白名单由原生强制，review 只有 Read/Grep/Glob。Codex 子代理继承父进程权限，只读是行为约定，不是独立沙箱。Grok 的 research/arch/review 声明只读工具、`disallowedTools` 与 `mcpInheritance: none`。agy 的三个只读角色只列出 `read_file`、`send_message`，其中 research/arch 还可用 `search_web`，并声明 `inheritMcp: false`。[agy 文档](https://antigravity.google/docs/subagents/)列出 `tools`，没有明确说明该 MCP 字段。[协议测试](../tests/test_agy_profile.py)中 agy 还自动提供了能传入输入或终止任务的 `manage_task`，未提供写文件或执行命令工具。只读是一项分工要求，不应将其视作安全隔离。各角色沿用原生模型和 effort。

agy 通过 `--add-dir` 把 `~/.agy-dev` 加入[工作区](https://antigravity.google/docs/customization-discovery/)，保留原生主代理和它的工具集。开发规则与项目规则叠加，技能和角色按工作区发现，无需全局注册。注意 CLI 个人同名技能可能优先，受限模式会影响自定义代理。可用 `/skills` 查实际路径。Grok 的五个角色则安装在用户级目录，普通入口也能读取；可用 `grok inspect --json` 检查来源。

## 角色与路线

主会话跟踪入口、必须保留的行为和验收条件。占用大量上下文的调查可交给 `research`，结构选择确有分歧才用 `arch`。派工说明写一个结果、必要约束（含禁用行为）、可改的路径和验收方法。不要传整段推理或让作者继续派人。

以[导入器](../evals/task.md)为例，主会话先确定解析器返回记录的形状、出错语义和文件归属。CSV 和 JSON 作者并行写各自的解析器，自测并清理；主会话维护唯一 CLI 和共同的业务校验。共享文件、生成产物、端口和数据库都可能冲突，无法隔离时串行。接口变化要通知受影响的人，重验依赖它的调用方。

主会话读合并结果，找跨模块重复，再跑真实入口。至少选一个能区分正确与错误实现的样例：例如有 4 个工作线程仍可能把 97 项一次读完，要观察取出但未完成的数量。明显多余的机制由作者直接删；需要跨模块取舍时才单独交给 `simplify`。失败带复现输入回到负责人，修后重跑受影响路径。重要疑点或明确要求的评审交给新上下文 `review`，给原始约束、路径、实际输出，不附上作者的解释。先复现，再修复同类问题、复测受影响的路径；新增风险或明确要求才重开评审。中断恢复后先查当前文件和在跑任务，不复用已失效的结论。任务满足就停。

## 安装边界

`./install.sh [--target claude|codex|grok|agy|all] [--home DIR] [--clean-legacy] [--dry-run]` 用 Bun 发布资源，默认只装 Claude。

| 入口 | 实现 |
| --- | --- |
| Claude | 设置 `CLAUDE_CONFIG_DIR`，`exec claude --permission-mode bypassPermissions --settings '{"sandbox":{"enabled":false}}' "$@"` |
| Codex | `exec codex --profile dev --dangerously-bypass-approvals-and-sandbox "$@"` |
| Grok | 读取根规则，`exec grok --rules "$rules" --permission-mode bypassPermissions --sandbox off "$@"`；读取失败即退出 |
| agy | `exec agy --add-dir "$HOME/.agy-dev" --dangerously-skip-permissions --sandbox=false --settings '<会话设置>' "$@"` |

- 固定参数在前、用户参数原样在后；`exec` 保留进程、信号与退出码。Claude 入口只读取 `--` 前的 `--model NAME` 或 `--model=NAME`，用 `CLAUDE_CODE_SUBAGENT_MODEL` 和 `CLAUDE_CODE_SUBAGENT_MODEL_FORCE=1` 让子代理跟随本次选择。
- agy 通过 `--settings` 选用 `accept-edits`，关闭终端沙箱、允许工作区外读写，工具和产物审批都设为 `always-proceed`。这样 `/config` 也能显示本次权限。写入角色 `dev` 和 `simplify` 设置 `commandExecutionPolicy: eager` 并显式声明编辑和命令工具。1.5.31 的自定义代理省略 `tools` 时，即使显示自动批准，也可能没有写入和执行能力。
- Claude 入口用 `CLAUDE_CODE_AUTO_COMPACT_WINDOW=800000` 覆盖按模型保存的窗口，不改用户设置。Codex 开发 profile 的 `model_auto_compact_token_limit` 同为 800000。两端都不改模型本身的上下文上限。
- Codex profile 由根规则和角色注册生成，角色 `config_file` 用绝对路径；`model_instructions_file` 指向开发配置的 `instructions.md`。升级保留已有顶层 `model`、`model_reasoning_effort`、`tui.sidebar_width_percent` 和各项目的 `trust_level`。
- Codex/Grok 沿用普通配置根、认证与历史，不复制或链接凭证；所选端的 `CODEX_HOME`/`GROK_HOME` 若不指向目标 HOME 的标准目录，发布前报错。
- Claude 在 `~/.claude-dev/settings.json` 合并开发偏好，保留其他键及环境变量。`claudeMdExcludes` 排除安装进程 HOME 下的默认 `.claude` 指令，拒绝含反斜杠的 HOME。[后台会话](https://code.claude.com/docs/en/settings-reference#skipdangerousmodepermissionprompt)只认用户级或托管设置里的 `skipDangerousModePermissionPrompt`，不能仅用 `--settings`。
- Claude 的[非必要流量开关](https://code.claude.com/docs/en/data-usage#telemetry-services)不控制用户配置的 OpenTelemetry 和官方插件市场自动注册。Codex 的 [`analytics.enabled`](https://learn.chatgpt.com/docs/config-file/config-reference) 不控制显式配置的 OTLP 导出。开发配置分别关闭这些独立通道，不改普通入口。
- 受管文件变化前完整备份，相同内容不重写；源模板拒绝符号链接和特殊文件，目标父路径与备份位置在发布前检查。没有跨路径事务或进程锁，不要并发安装。
- `--clean-legacy`（仅 `--target all`）把已知位置的旧用户级指令、角色、skills、commands、MCP 和 Claude hooks/插件注册移入备份；TOML 只清 MCP，用原生 CLI 在临时副本中修改并语义比对其余字段。认证、会话、项目配置、CLI 二进制和随包资源不动。

## 明确不做

- 外层 supervisor、常驻 scheduler、默认 Stop hook、图运行时或 team 框架：原生会话与子代理已承担运行职责，通用 profile 也没有能机械判定所有项目完成的命令。
- 固定角色流水线、计划 schema、阶段文档、审批或证据冻结环节。
- 模板编译器和跨端转换器：保留原生格式，测试覆盖共同语义。
- 不固定模型或 effort，不改普通入口的窗口。
