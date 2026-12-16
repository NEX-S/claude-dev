# claude-dev

为 Claude Code、Codex、Grok Build 和 Antigravity CLI（`agy`）提供轻量的个人开发配置。用 `claude-dev`、`codex-dev`、`grok-dev`、`agy-dev` 启动，沿用原生会话、工具循环和子代理。仓库提供提示词、安装器和独立验收样例，不运行常驻服务。

目标是用最少的机制把需求做完整。优先用目标运行时支持的标准库，替换旧实现时一并更新调用方，不预留兼容分支。输入在边界解析一次，内部信任结果，错误在来源处暴露，注释只解释反直觉的取舍。性能按相同负载下的成品表现判断。

## 提示词

| 文件 | 作用 |
| --- | --- |
| [`templates/CLAUDE.md`](templates/CLAUDE.md) | 四端共用的常驻规则：范围、代码准则、工作方式、交付终点 |
| [`templates/skills/develop/SKILL.md`](templates/skills/develop/SKILL.md) | 主会话处理新项目、大功能、显著精简或明确要求委派时按需读取 |
| `templates/agents/`、`templates/codex/agents/`、`templates/grok/agents/`、`templates/agy/agents/` | 五个角色，四端正文相同；Codex 和 Grok 的写入角色另附根规则的 Code 段，Claude 和 agy 原生加载 |

| 角色 | 职责 |
| --- | --- |
| `research` | 查清决策依赖的事实（需求、现有代码、平台与库选项），给出结论和来源；只读 |
| `arch` | 为当前目标设计最简单的完整结构，只定义现在需要的接口；只读 |
| `dev` | 实现一块完整结果，跑通真实路径，交付前自己清理 |
| `simplify` | 大刀阔斧精简可用代码：删掉多余的层、选项、校验、测试和死代码，保留真实行为与数据 |
| `review` | 针对具体风险的只读第二意见，只报具体问题 |

主会话负责范围、共享决策和集成，也直接写关键代码。小改动自己做。大任务先跑一个代表性输入，约定共享输出、失败语义与文件归属；能独立验收、写入不冲突且值得并行的部分才交给新上下文。把禁改项一并传过去。每位作者自测、自清理，主会话用真实入口复核组合结果和既有行为，检查是否还有调用方走旧实现。用户指定评审，或检查仍不能排除重要风险时，再请独立的 `review` 找反例。

例如：“优化批量读取，保留顺序和异常。最多 4 项同时读取、8 项已取未完成。12 项各等约 30 ms，端到端中位耗时至少减半。独立评审取消后是否还会继续发请求。” [三种可跑样例](evals/README.md)分别测阻塞 I/O、原生异步和 CPU 冷启动。

[导入器实测](docs/validation.md)中，两个作者并行处理 CSV 和 JSON，集成后已通过 62 项验收。独立评审仍找到一个漏测场景：文件能打开、读取中途报错时诊断丢了路径。主会话注入读取故障，复现并修正后回测。

通用配置不装全局 hook，也不强制走完五个角色。不能漏的约束放到项目测试和 CI。需要工具级即时反馈再加项目 hook；要批量重复、跨进程恢复或强制审批时，才把相应步骤写成脚本或状态机。详见[编排取舍与研究](docs/research.md)、[实际加载路径](docs/design.md)、[验证结果](docs/validation.md)和[可复跑的评估](evals/README.md)。

## 安装

需要 [Bun](https://bun.sh/) 和相应的原生 CLI。本轮检查版本：Claude Code 2.1.348、Codex 0.177.3、Grok 1.0.70、Antigravity CLI 1.5.32。

```sh
git clone https://github.com/NEX-S/claude-dev.git
cd claude-dev
./install.sh --target all    # 或 claude（默认）、codex、grok、agy
```

只装 Antigravity CLI 的开发配置时，运行 `./install.sh --target agy`。把 `~/.local/bin` 加入 PATH。升级时重新执行同一命令。

| 入口 | 原生接入 | 配置 |
| --- | --- | --- |
| `claude-dev` | `CLAUDE_CONFIG_DIR=~/.claude-dev` | 独立的 Claude 开发配置根 |
| `codex-dev` | `codex --profile dev`，读取 `~/.codex/dev.config.toml` | 沿用普通 Codex 的配置根、认证和历史 |
| `grok-dev` | `grok --rules "<根规则>"` | 沿用普通 Grok 的配置根、认证和历史 |
| `agy-dev` | `agy --add-dir ~/.agy-dev` | 保留原生主代理和工具集，从[附加工作区](https://antigravity.google/docs/customization-discovery/)加载规则、技能和角色 |

四个入口默认使用原生最高权限并关闭 CLI 自带 sandbox：Claude `--permission-mode bypassPermissions --settings '{"sandbox":{"enabled":false}}'`，Codex `--dangerously-bypass-approvals-and-sandbox`，Grok `--permission-mode bypassPermissions --sandbox off`，agy `--dangerously-skip-permissions --sandbox=false` 配合 `--settings`。这些参数只作用于开发入口进程；用户参数原样追加在后面，冲突由原生 CLI 处理。

`claude-dev` 和 `codex-dev` 默认跳过全权限提示，日常改代码、执行命令和测试无需逐项批准。请只在可信工作区使用。登录、组织策略、项目显式询问规则和 Claude 对关键路径删除的保护仍可能要求交互。

- `claude-dev` 关闭[非必要流量](https://code.claude.com/docs/en/env-vars)（含使用统计、错误上报、反馈、问卷、自动更新和功能开关拉取），另关 OpenTelemetry、官方插件市场自动注册、输入预测、轮播提示和子代理进度摘要请求。子代理照常执行；Remote Control 等依赖远程开关的功能可能不可用。
- `codex-dev` 关闭[使用统计、反馈上传和 OpenTelemetry 日志、追踪、指标导出](https://learn.chatgpt.com/docs/config-file/config-advanced#observability-and-telemetry)，并关闭启动更新检查、欢迎提示和限额换模型提醒。

这不是离线模式：模型、认证、联网工具和已配置的外部服务仍可发起请求。请通过普通入口或包管理器更新 CLI。

`codex-dev` 用 [`instructions.md`](templates/codex/instructions.md) 替换内置底层提示，只保留工具使用、授权、上下文续接与交付规则，编码偏好由共用根规则提供；运行时的工具、skills、权限和协作消息仍由原生 CLI 注入。`claude-dev` 默认使用 `CLAUDE_CODE_SIMPLE_SYSTEM_PROMPT=1`，保留工具与 CLAUDE.md 加载，可在启动前显式设为 `0` 选回完整版。个人编码规则是默认偏好，当前任务与项目明确要求的接口、数据兼容、测试和发布约定优先。

`codex-dev` 默认最多并发 10 个 agent（1 个主 agent、9 个子 agent）。小任务直接完成，大任务按能独立验收的工作项并行；无需凑满槽位。

`claude-dev` 和 `codex-dev` 的自动压缩窗口统一为 **800k tokens**，分别设置 [`CLAUDE_CODE_AUTO_COMPACT_WINDOW`](https://code.claude.com/docs/en/model-config#set-the-auto-compact-window) 和 [`model_auto_compact_token_limit`](https://learn.chatgpt.com/docs/config-file/config-reference)。这不会扩大模型的实际上下文；客户端可能预留输出空间，提前压缩。

不固定模型或 effort。`claude-dev --model NAME`（或 `--model=NAME`）把本次选择[强制用于子代理](https://code.claude.com/docs/en/sub-agents#run-every-subagent-on-one-model)，包括内置 Explore。未传 `--model` 时沿用原生选模规则。

```sh
claude-dev --model opus
codex-dev --model gpt-6.1-sol -c 'model_reasoning_effort="medium"'
```

Codex 开发 profile 是生成文件，升级时保留已有的顶层 `model`、`model_reasoning_effort`、`tui.sidebar_width_percent` 和各项目的 `trust_level`；其他个人设置放基础配置或启动参数。`codex-dev` 用于工作，登录、退出、app-server 等管理命令用普通 `codex`。

## 安装内容

| 平台 | 受管资源 |
| --- | --- |
| Claude | `~/.claude-dev/CLAUDE.md`、`agents/`、`skills/`，以及 `settings.json` 中的指令排除项、免确认、提示和上述流量设置 |
| Codex | `~/.codex/dev.config.toml`、`~/.codex-dev/instructions.md`、`AGENTS.md`、`agents/`、`skills/develop/` |
| Grok | `~/.grok-dev/AGENTS.md`、`skills/`、`~/.grok/agents/{research,arch,dev,simplify,review}.md` |
| agy | `~/.agy-dev/AGENTS.md`、`~/.agy-dev/.agents/agents/`、`~/.agy-dev/.agents/skills/` |

另有 `~/.local/bin/` 下的四个入口脚本。受管内容变化前完整备份到 `~/.local/state/claude-dev/backups/`，相同内容不重写；不要在受管目录里放个人文件。`claudeMdExcludes` 排除安装时 HOME 下默认 `.claude` 的指令，避免它作为祖先目录指令再次进入开发会话。Codex/Grok 的 develop 由根规则以绝对路径引用，不注册为全局 skill；五个 Grok 角色放在用户级目录，普通 `grok` 也能发现；其他角色保留。

直接运行 `agy-dev` 新建开发会话。`~/.agy-dev` 会成为附加工作区，当前项目仍是工作目录。五个角色仅供委派，不在 `agy agents` 的主代理列表中显示。入口通过[会话设置](https://antigravity.google/docs/settings/?tab=cli)配置为允许读写工作区外的文件，并自动通过计划等产物的审批。主代理、`dev` 和 `simplify` 配置为自动执行命令；显式询问、拒绝规则和组织策略仍生效。安装器不改普通 `agy` 的默认设置。

`--home DIR` 指定安装目标而不改变进程 HOME；若 `CODEX_HOME`/`GROK_HOME` 指向别处，安装前报错。可在临时目录预演：

```sh
mkdir -p /tmp/dev-profile-preview
env -u CODEX_HOME -u GROK_HOME HOME=/tmp/dev-profile-preview \
  ./install.sh --target all --home /tmp/dev-profile-preview
```

## 清理旧的用户级扩展

全部迁移到开发入口后，可以把已知位置的旧用户级指令、角色、skills、commands、MCP，以及 Claude 的 hooks 和用户插件注册移入备份。先预览再执行：

```sh
./install.sh --target all --clean-legacy --dry-run
./install.sh --target all --clean-legacy
```

只处理目标 HOME 下 `.claude`、`.codex`、`.grok`、`.agents` 的已知扩展位置；认证、会话历史、项目配置、CLI 二进制、Grok 随包资源和 Codex 的 `skills/.system` 不动。TOML 中的 MCP 用对应原生 CLI 在临时副本里移除并核对其余配置不变；所需 CLI 不可用时在发布前报错。备份保留相对 HOME 的原路径，可据此恢复。不要并发运行安装。

## 测试

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
```

安装测试在临时 HOME 中检查发布、备份、清理和参数透传。Claude、Codex 与 agy 的协议测试通过 localhost 模拟模型，检查角色、工具或上下文，不调用在线模型。Grok 检查角色来源和离线启动。加载测试不衡量在线模型遵循率。安装四个原生 CLI 后可运行全套检查：

```sh
CLAUDE_DEV_TEST_CLI=1 PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
```

## 许可证

[MIT](LICENSE)
