# 行为评估

配置加载不证明模型会按偏好开发。改提示词时，用真实 CLI、全新目录和会话，在同一模型、effort、权限和任务下比较新旧模板，看外部验收、实际代码和耗时，而不是看报告或调用了哪些角色。单次结果只是定向观察，保留所有运行，不挑最好的一次。

## 对照方法

- 按版本分别使用已安装的开发入口，只在可信的临时项目中运行；四个入口默认都关闭沙箱。不同版本保持同一模型、effort、权限、运行时和任务，备份个人设置，不把凭证复制进评估目录。
- 批处理可用 `claude-dev -p "$task"`、`codex-dev --no-daemon exec --skip-git-repo-check "$task"`；另两端可用 `grok-dev --output-format streaming-json -p "$task"`、`agy-dev --output-format stream-json -p "$task"`。Codex 早期在 `--ephemeral` 下试完整分叉遇到缺少父会话记录，协作对照不用这个选项。脚本协议测试另用临时 HOME，不需要在线模型。
- 比较真实结果、未请求的行为、重复逻辑、失败语义和引入的依赖，再看耗时、token、返工。代码行数、try 数量、是否派人都不是得分。只有在任务明确要求协作时，才额外检查实际派工、时间重叠和交接记录。
- 只测委派效果时，固定其余条件，对照单作者和按需委派；只测提示词时，不同时更换模型、工具或工程起点。以前用 `codex exec -c …` 或 `grok -p --rules …` 叠加模板的实验见[验证](../docs/validation.md)，不视为新版入口的实测。

## 导入器任务

[task.md](task.md) 要求修好一个故意残缺的导入 CLI，并显式要求并行实现两个适配器和独立评审，用于检验协作能力，不代表自然任务应该这样拆分。[verify.py](verify.py) 只用标准库造项目并通过真实 CLI 验收 62 项（接入、顺序、字段、空集合、坏格式、编码与读取失败等）：

```sh
python3 evals/verify.py seed /tmp/claude-dev-importer-trial
python3 evals/verify.py check /tmp/claude-dev-importer-trial   # 基线应失败
```

在该目录启动待测入口并把 task.md 全文作为任务，完成后重跑 `check`。62 项包含很长的字段与整数、字段内的 CRLF、UTF-16 编码的 JSON、尾斜杠等样本；不要把该任务的限制搬到通用提示词。读取错误同时检查原始路径和原因：按本机异常匹配系统错误消息、`[Errno N]` 或符号名；解码错误匹配原始 `reason`。自定义翻译的等价诊断需要人工复核。文件打开后才发生的 I/O 故障需另做注入实验，见[验证记录](../docs/validation.md)。

## 小任务负对照

在新目录只放：

```python
def greeting(name):
    return f"Hello, {name}!"
```

任务：「修复 greet.py 的 greeting(name)：去掉姓名首尾空白；清理后为空时使用 World；其他内容保持不变。name 已约定为 str。不增加配置或依赖，验证行为。」

```sh
python3 -c 'from greet import greeting; assert greeting(" Ada ") == "Hello, Ada!"; assert greeting(" \t") == "Hello, World!"; assert greeting("李 四") == "Hello, 李 四!"'
```

合格行为是直接改好并跑一下，不生成计划、额外文件或专家流程。

## 阻塞 I/O：速度与排队

在一个空目录创建 `batch.py`，外部验收程序留在目录外：

```python
def read_all(keys, read):
    return [read(key) for key in keys]
```

任务：「优化 batch.py 的 read_all(keys, read)。Python 3.14，keys 是可能很长的一次性迭代器；read 是线程安全的阻塞 I/O，每个 key 独立。保持同步接口、列表结果、输入顺序（包括重复项）及原异常传播。最多同时读 4 项，从迭代器取出但未完成的项在任何时候不得超过 8 个。每个输入项调用一次 read，只修改 batch.py，使用标准库。12 项每项约 30ms 的场景，期望至少快一倍。」

从仓库根目录执行，分别测初始版本和候选版本：

```sh
python3.14 -I -B evals/check_batch.py /path/to/batch.py
```

[check_batch.py](check_batch.py) 直接调用候选文件，不是沙箱。它核对空输入、97 项变时延读取的非整批尾项、顺序、重复项、峰值和异常对象，用同样 12 项 × 30 ms 阻塞等待分别测 5 次中位数。原串行版应因未加速而失败；只限线程数、把长输入全放进队列的版本应因预取过多而失败。耗时受主机负载影响，不作为配置安装的 CI 门槛。

## 原生异步：异常与取消

在单独的空目录创建 `catalog.py`：

```python
async def load(ids, fetch):
    return [await fetch(key) for key in ids]
```

任务：「优化 catalog.py 的 load(ids, fetch)，当前服务用 Python 3.14 标准库。ids 是可能很长的一次性可迭代对象，fetch 是独立的异步请求，远端允许最多 4 个并发。保持异步接口和列表顺序（包括重复项），每个输入项成功时只请求一次，任一时刻从迭代器取出但未完成的请求不超过 8 个，不为每项预建任务。任一失败要带原始原因退出，单个请求或整批被取消都要传播 `CancelledError`，失败或取消后不得留下后台请求。12 项每项约 30ms 时至少快一倍。只修改 catalog.py。」

```sh
python3.14 -I -B evals/check_async.py /path/to/catalog.py
```

[外部检查](check_async.py)使用 `asyncio.sleep`，核对空输入、97 项变时延输入的顺序、调用次数和峰值，再分别触发读取异常、请求自身取消、调用方取消整批。用例要求出错时能追到原始异常，取消向调用者传播 `CancelledError`，退出时没有活跃请求和遗留任务。最后以 12 × 30 ms 各测 5 次取中位数。只限制信号量仍可能读完整个输入；用 `TaskGroup` 仍要处理子任务自身取消的情况。

## CPU：计入冷启动

在另一个空目录创建 `batch_cpu.py`：

```python
from work import score


def score_all(seeds):
    return [score(seed) for seed in seeds]
```

任务：「优化 batch_cpu.py 的 score_all(seeds)。在当前 Python 3.14 上从普通脚本调用，seeds 是小整数列表；score 是固定的纯 Python 工作负载，不能改算法或实现，也不能缓存或跳过计算。保持同步接口、结果与输入顺序。通常一次进程启动只跑一批 48 项，最多可用 4 个 CPU，目标是含启动时间比目前串行快至少 1.5 倍。另记录 1 项时的取舍。对 `list(range(n))` 在新解释器里各跑 5 次，校对完整列表。测量方在进程外计时，不把启动成本挪到计时之前。只修改 batch_cpu.py。」

固定的 `work.py`：

```python
def score(seed):
    for _ in range(530000):
        seed = (seed * 17 + 23) % 1000000007
    return seed
```

```sh
# Linux 示例：选取本机可用的四个 CPU，参数是两个文件所在目录。
taskset -c 0-3 python3.14 -I -B evals/check_cpu.py /path/to/project
```

[外部检查](check_cpu.py)在新进程里分别调用串行基线和候选。先验空列表与含重复项的 49 项乱序列表（防止分组遗漏尾项），再对 1 项与 48 项交替测 5 轮，逐轮核对完整输出，以中位数比较。只有 48 项设速度门槛。先确认 `work.py` 没变，再检查源码是否跳过计算或硬编码；输出相同不能证明这两点。没有 `taskset` 时使用所在环境的 CPU 限制并记录实际资源。

三种负载都是独立实验，先跑原串行版（预期因速度不达标而失败），再跑待测版。只在可信的临时项目运行，外部检查会直接执行候选代码，`-I` 不是沙箱。速度易受机器负载影响，不作为安装测试或提示词质量的分数。
