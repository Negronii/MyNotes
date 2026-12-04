# 模型选到 shell 或文件工具后，由谁决定能否执行？

一处小修复可以让模型给补丁，由开发者核对文件、应用修改并跑测试。若应用要接手这套流程，就要在运行命令前检查它能读写哪里，运行后把结果安排给下一轮，并在中断时查清发生了什么。代码智能体的 agent harness (智能体运行框架) 管理这段流程。它扩展了[写入授权的第五关](authorization-gates-for-actions.md#第五关：由谁在什么环境里执行？)，把执行者和执行环境具体到本机进程。厘清这些职责后，再判断模型升级时哪些解题步骤可以交给模型选择。

## 案例：修复一个空名称校验

调用 `c1` 的日志记录了空名称测试预期 HTTP `400`、实际 `200`，还缺真实源码才能定位根因。这里用独立的本地 fixture (测试夹具) `validator.py` 演示一次可复放的修复。用户把操作限在本地，要求拒绝空串和全空白名称，继续接受普通名字，并检查差异。三个输入分别是空串、只含空白的字符串和 `Ada`。示意图追踪模型与 harness，后文可运行的代码用于验证夹具本身。

第一张图回答一次 shell 调用获准后，什么进入执行进程，什么会交回模型。

~~~mermaid
sequenceDiagram
    participant M as 模型
    participant H as harness
    participant T as 执行进程
    M->>H: 工具名与参数
    H->>H: 前置检查、沙箱判断与审批
    H->>T: 获准后执行
    T-->>H: 输出与退出状态
    H->>H: 执行后检查
    H-->>M: 回传处理后的结果
~~~

前置检查或审批不通过时，图中的执行进程不会启动。进程返回的输出和退出状态可供 harness 检查，再配回原调用。若要继续，harness 把结果放进下一次模型请求。

## 沙箱和审批为什么是两条独立的轴？

开发者可以先核对命令，再用自己的账户运行测试。若 harness 也只靠确认，获准的测试仍可能把产物写到工作区之外。给执行进程划定文件与网络边界，可以约束实际发生的读写。边界设得过窄时，正常的测试也可能需要单独审批。

- **sandbox (沙箱)** 在操作系统层限制进程**实际能做什么**：能读写哪些目录、能否联网。它对进程及其子进程持续生效，与有没有人批准无关。
- **approval policy (审批策略)** 决定**是否以及何时请人批准**一次越界请求，以及没批准时怎么办。

是否要问人、进程启动后能做什么，要分别检查。

| 请求 | 沙箱判断 | 审批策略 | 结果 |
|---|---|---|---|
| 在工作区里读文件、打补丁、跑测试 | 在允许范围内 | 不需要询问 | 直接执行 |
| 写工作区外的文件或访问网络 | 超出范围 | 允许申请批准 | 请求一次批准；批准只覆盖这条请求的实际范围，也不保证执行成功 |
| 同上 | 超出范围 | 从不询问 | 不弹审批，请求也不会因此自动获准 |
| 任何命令 | 完全放开沙箱 | 按设定处理 | 执行时受启动用户的操作系统权限约束，业务服务仍核验凭据和权限 |

本例的一次性批准只覆盖当前请求。审计也要记录进程实际生效的路径和网络范围。若进程调用业务 API，接收方还要核对资源权限；托管搜索、远端 MCP 和连接器的访问边界则各自配置。

在生产告警场景中，只读取证与人工批准处置怎样衔接，见[告警触发后，Codex 能把调查推进到哪一步？](../../engineering-foundations/practice/incident-diagnosis-and-recovery.md#告警触发后，Codex%20能把调查推进到哪一步？)。

> [!info] 实例：Codex CLI 0.167.0 的沙箱与审批选项
> 本机 `codex --help` 列出三种 shell 沙箱：`read-only`（只读）、`workspace-write`（工作区可写）、`danger-full-access`（完整访问）；以及两种审批策略：`on-request`、`never`。`on-request` 表示模型可以决定何时申请批准，不表示每个受限命令都会弹窗；`never` 不请求用户批准，越界请求也不会因此获准。
>
> 下面的命令同时设定两条轴（仅作说明，本章夹具没有用它执行外部写入）：
>
> ~~~sh
> codex --sandbox workspace-write --ask-for-approval on-request
> ~~~
>
> 在这个设定下，工作区内的读取、补丁和测试可以执行。shell 若尝试写 `/srv/another-project/report.md` 或访问 `https://updates.example.test`，沙箱会阻止；模型可以为这条请求申请批准。
>
> 按官方当前文档，`workspace-write` 沿用默认网络设置时 shell 网络关闭；可写根目录内的 `.git`、`.agents`、`.codex` 和 `.aws` 仍递归只读。`--add-dir` 可显式增加可写目录。官方文档和较新版本的用语可能不同，具体以正在运行的版本和配置为准。
>
> OpenAI 2026-11-18 的工程文章把 Codex sandbox 描述为包在子进程外的操作系统隔离层，进程的后代继续受同一限制；文中列出 macOS 的 Seatbelt、Linux 的 bubblewrap 加 seccomp-BPF，以及当时正在迁移到 MXC 的 Windows 实现。这是文章对当时产品设计的说明，不能证明本机 0.167.0 在每个平台上都用同一实现。

## harness 里的七层各负责什么？

前面的箭头展示请求顺序。下面的表对应各处的职责，其中项目指引在模型提出动作前就生效，审批和 hook (生命周期钩子)只在匹配的条件下介入，测试在执行后判定结果。

| 层 | 负责什么 | 作用范围 |
|---|---|---|
| 模型 | 提出工具调用、补丁或答复 | 工具和文件访问由应用处理 |
| CLI / harness | 提供工具、校验请求、协调执行和结果回传 | 每次调用都要检查 |
| Skill 与 `AGENTS.md` | 把项目约定和测试步骤带进模型输入 | 权限按实际执行策略核验 |
| 工具前 hook | 对支持且匹配的调用，按项目规则阻断或改写输入 | 核对最终进入执行器的参数 |
| 审批策略 | 按[前节](#沙箱和审批为什么是两条独立的轴？)判断是否暂停请求批准 | 按批准的请求继续 |
| 操作系统沙箱 | 约束进程实际可访问的目录和网络 | 按生效的沙箱配置执行 |
| 测试与人工审阅 | 核对结果是否满足验收条件，检查 diff (代码差异) | 结论限于检查过的版本和用例 |

## 一轮运行怎样响应模型、工具和用户的事件？

“修复 `validator.py`”启动一个 turn (用户轮次)。一个用户轮次里可以有多次模型请求，每次模型响应又可能带多条工具调用。顺序执行时，逐次等结果就够了。若用户在测试过程中补话或取消，调度器需要按当前轮次及等待中的调用处理事件，免得迟到的退出结果再次启动模型。采用事件调度后，应用还要处理投递顺序和重复消息。

图从模型已经读过夹具和测试定义开始，跟踪第一次运行测试的工具调用 `call-test`。基线测试会报失败，退出码为 `1`。需要审批时，图中走获批分支。若用户先取消，轮次结束后还可能收到迟到的进程结果。

~~~mermaid
%%{init: {"theme": "neutral", "sequence": {"actorMargin": 42, "width": 115, "height": 38, "mirrorActors": false, "messageFontSize": 15, "noteFontSize": 14}}}%%
sequenceDiagram
    accTitle: 修复 validator.py 时的第一次测试
    accDescr: 界面先显示模型文本，测试经检查后执行。有效结果进入下一次模型请求。若取消先结束轮次，进程仍可能稍后退出。
    participant C as 客户端
    participant H as harness
    participant M as 模型
    participant T as 测试进程
    Note over C,M: 修复轮次已开始，模型已读夹具与测试
    H->>M: 带着已有观察请求下一步
    M-->>H: 文本分片
    H-->>C: 显示「我先跑测试」
    M-->>H: 完整的测试调用 call-test
    opt 这次命令需要获批
        H-->>C: 发出审批请求
        C->>H: 批准该调用
    end
    H->>T: 放行测试命令
    alt 本轮仍在等待 call-test
        T-->>H: 输出与退出码 1
        H->>M: 再次请求，带上 call-test 的结果
    else 取消先结束本轮
        C->>H: 请求取消这一轮
        H->>T: 发出停止信号
        H-->>C: 本轮已取消
        T-->>H: 迟到的退出结果
    end
~~~

调度器记录当前轮次、正在等待的 `call-test` 和轮次状态。比如测试正跑时，用户补一句“回复时列出测试命令”，调度器按当前轮次接收，放进后续模型输入。测试结果到达时，只有仍在等 `call-test` 的轮次会据此调用模型。若已取消，应用仍可记录迟到的退出结果，进程何时真正退出则以执行记录为准。

工具能否同时执行，取决于依赖关系和执行许可。要跨进程接续，还需要[应用保存的检查点](../runs/run-identity-and-authoritative-state.md#哪些记录能证明运行到了哪一步？)。

> [!info] 实例：Qwen Code v0.28.6 的事件总线内核
> v0.28.6 的 Headless (非交互模式)和 Ink 终端界面默认用 event bus (事件总线)推进轮次。对应上图从模型回到 harness 的箭头，`Conversation` 收到 `llm.settled`，知道一份模型响应已完整，才决定结束或派发工具。对应测试回到 harness 的箭头，收到 `tool.settled` 后再判断是否请求模型。总线用内存中的 `runId` 路由，同一运行的同一订阅者按发布顺序收到事件，处理器还会核对当前模型请求的标识。
>
> 文本分片经回调交给界面。各入口把自己的审批流程接入工具调度器，hook 的请求与答复由另一条 `MessageBus` 用 `correlationId` 配对。取消后的收尾时限见[取消请求怎样按运行进度处理？](../runs/disconnect-cancel-and-user-input.md#取消请求怎样按运行进度处理？)。

> [!info] 实例：Codex CLI 0.167.0 的核心与 App Server
> 外部界面若只等 CLI 退出，就看不到图中运行到一半的审批请求，也没法把补充输入送回当前轮次。App Server 用双向 JSON-RPC (基于 JSON 的远程过程调用)承接两类消息。核心的 `submission_loop` 消费 `Submission` 通道里的操作，通过 `Event` 通道发出更新。`run_turn` 组织模型与工具的往返。界面用[轮次和请求的标识](../../frontend/ui-state/streaming-ai-chat.md#四类标识各管什么？)把这些消息配对。

## Skill 怎样承载业务规则？

项目通用约定可放进 `AGENTS.md`。以 Codex 为例，它开始工作前沿目录层级查找项目指导文件。这次输入校验专用的步骤可以放进[按需读取的 Skill](when-the-model-decides.md#工具、Skill%20和权限分别约束什么)，把用户要求落到三个用例上。先看测试定义，确认空串和全空白名称应返回 `400`，`Ada` 应返回 `200`，再跑这三个用例并核对差异。

模型据规则提出实现，harness 对命令或脚本按该次请求的权限执行，测试和差异给出验收证据。

## 一次本地修复怎样留下可复放的证据？

夹具的 `status_for_name(name)` 只接收字符串或 `None`。直接调用这个函数，用返回整数 `400` 表示拒绝、`200` 表示接受，就可以复现边界问题。复放只需下面两个 Python 文件和一条测试命令。

~~~python
# validator.py（基线）
def status_for_name(name):
    if name is None:
        return 400
    return 200
~~~

~~~python
# test_validator.py
import unittest
from validator import status_for_name

class T(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(status_for_name(""), 400)
    def test_blank(self):
        self.assertEqual(status_for_name("  \t "), 400)
    def test_ada(self):
        self.assertEqual(status_for_name("Ada"), 200)
~~~

修复按四步前进：

1. **复现失败。** 在夹具目录运行 `python3 -B -m unittest discover -s . -v`。`test_empty` 和 `test_blank` 失败（`200 != 400`），`test_ada` 通过，进程退出码为 `1`。原判断只检查 `None`，两个空名称输入都是字符串，因而都走到 `return 200`。`-B` 禁止 Python 写字节码缓存，其他测试产物仍要按实际命令核查。
2. **提出并应用补丁。** harness 把文件内容和测试输出回传，模型提出只改 `validator.py` 一行。harness 核对补丁最终作用的文件在可写范围内，再应用差异。输出中若夹带指令，也仍按工具结果处理。
3. **重跑验证。** 用同一命令重跑，三个用例都通过，退出码为 `0`。

   | 函数输入 | 契约返回值 | 补丁前 | 补丁后 |
   |---|---:|---:|---:|
   | `""` | 400 | 200，失败 | 400，通过 |
   | `"  \t "` | 400 | 200，失败 | 400，通过 |
   | `"Ada"` | 200 | 200，通过 | 200，通过 |

4. **核对差异。** 对比补丁前后的 `validator.py`，确认只替换了一个判断条件。下面是文件的差异。

   ~~~diff
    def status_for_name(name):
   -    if name is None:
   +    if name is None or not name.strip():
            return 400
        return 200
   ~~~

改动后，空串和纯空白字符串经 `.strip()` 都得到空串，`not name.strip()` 为真，于是返回 `400`。`Ada` 仍走到 `return 200`。`name is None` 为真时，`or` 已经得出结论，不会调用 `.strip()`。这点可以从代码推导，表中的测试结果只覆盖三个字符串输入。

交付可引用本地测试的退出码、三个用例及一行差异，由用户据此审阅这次夹具修复。

在生产兼容迁移里，局部复现通过后还要用线上样本复验差异，见[拿到什么证据才交接生产职责？](../../engineering-foundations/practice/agent-assisted-migrations.md#拿到什么证据才交接生产职责？)。

## planner 怎样约束验收结果，又留出实现选择？

这次夹具的验收已经给定，实现者改完后跑同一组测试即可。任务若扩展成带多个交互的应用，只给总体需求容易遗漏可以操作和验收的细节。Anthropic 用 Opus 4.5 做游戏制作器时，单智能体按一句话需求开工。成品虽能打开，进入游戏后实体却不响应输入。

完整 harness 先让 planner (规划者)展开需求，再由实现者和评估者约定可实际操作的验收行为，实现者仍决定怎么写代码。例如，验收“拖出矩形并填满选中的图块”时，评估者实际拖动，看到只填了两个端点，于是可以用这个动作复现问题。原文中，单智能体那次用时 20 分钟、花费 9 美元，完整 harness 用时 6 小时、花费 200 美元。两次实现的功能范围有差别，单独判断 planner 的贡献还需要同范围、同预算的对照。

同一系列报告追踪了两种接续方式，Sonnet 4.5 换会话继续，Opus 4.5 在同一会话配合 compaction (上下文压缩)继续。作者又用 Opus 4.6 做浏览器数字音频工作站，试着去掉 sprint (分段开发)。第一轮实现用时 2 小时 7 分钟，独立验收仍发现无法在时间轴上拖动片段。这个例子提醒评估时要把是否分段、是否独立验收分别放到同一任务上比较。

## 换成更强的模型后，哪些运行预设可以撤掉？

常见编码 harness 已经让模型根据工具结果继续判断，也会预先规定解题步骤、工具用法或压缩时机，帮助模型少漏步骤、少超出窗口。以 `validator.py` 为例，要求单独规划可以提醒模型检查三个用例。若模型已能读懂验收要求，规划轮就可能只复述题意。若还要求读完实现、等模型响应后再读测试，两份互不依赖的材料就多占一轮。换成长测试，短间隔轮询也可能反复得到同一个「仍在运行」。

**对目标任务上表现最好的模型，先试由应用执行固定步骤、由单主循环处理开放判断。** 若证据位置和步骤已知，就直接用代码执行。若下一步要看新证据，且模型能据此选择、动作可隔离、结果可独立核验，就让模型在预算内继续。修复夹具时，模型选择查证和修改的顺序，应用在交付前固定跑三个用例并核对 diff。

| 现网观察 | 可以试的改动 | 何时保留原做法 |
|---|---|---|
| 单独规划只复述任务，分工来回传递同一份证据 | 撤掉固定规划轮，低频手册按需读取，共享证据的调查并回主循环。 | 撤掉后仍会漏步骤，或确有独立调查、隔离或交接的需要。见[先画依赖，再定结构](multi-stage-orchestration.md#先画依赖，再定结构)。 |
| 多轮读取互不依赖，或等待长命令时反复空查 | 批量读取，只回传相关片段。让模型在总时限内选等待时间，由运行时通知完成或失败。 | 一次只查一个来源就够，或工具需单独限制参数、权限及副作用。 |
| 固定切点常压掉马上要用的证据，压完又回查 | 公开窗口用量和剩余预算，让模型提议压缩或回查，应用核对必要证据和消息配对。 | 规则压缩已达标，或模型来不及在硬上限前发起压缩。见[压缩策略与规则兜底](../context/context-budget-and-state-layers.md#何时压缩正在进行的任务，谁决定保留什么？)。 |
| 自查提醒重复了可执行的验收 | 由应用按原契约直接检查产物、测试或接收方状态。 | 自动检查覆盖不了关键行为时，保留独立审阅或人工验收。 |

应用逐次验权，强制沙箱边界、总时限、费用上限与停止条件。外部写入走[受控的接口](authorization-gates-for-actions.md)，需要审批时凭获批版本发出。授权、证据原件、写入意图和回执由应用持久保存，供[中断后恢复](../runs/run-identity-and-authoritative-state.md#哪些记录能证明运行到了哪一步？)。

### 用四格实验决定是否上线

1. **用现网配置做对照。** 要知道升级是否改变了预设的作用，让旧、新模型在开发集上各跑现网和精简两版。若模型已经选定，只需比较该模型下的两个配置。每个模型固定端点与推理档，两版共用任务初态、授权范围、预算和评分规则。固定流程、开放调查、长任务和有外部写入的任务分别看结果。同题交错重复执行，[统计时按题归组](../evaluation-and-release/holdout-acceptance-and-paired-statistics.md#统计单位是独立任务)。在四格实验里，先算每个模型的「精简版减现网」，再估计两种模型的分差之差及其区间。
2. **逐项追查回归，再冻结要部署的组合。** 对照轨迹看失败是漏了步骤、丢了证据，还是多了无用调用。每次只改一项，例如等待方式或压缩策略。另测撤权、取消后结果晚到、断线恢复和写超时后的对账。选定组合后走[独立留出验收](../evaluation-and-release/choosing-what-to-change.md#完整的验收流水线)。
3. **先过门槛，再比每个成功任务的完整成本。** 事先定关键任务的成功率底线和允许退化，固定权限及重复写入的硬约束，再定峰值端到端时延的第 95 百分位 (p95) 和费用上限。在达标的组合里，选[每个成功任务完整成本](../evaluation-and-release/model-selection-and-unit-cost.md#每份成功报告的完整成本)最低的，计入所有尝试、验证和人工。用[容量回放和受控小流量](../evaluation-and-release/deployment-rollout-and-rollback.md#上线分两段、七个阶段)测实际负载。外部写入先在隔离环境复放。某类任务过不了门槛，或结果还无法排除超过容许的退化，就沿用该类任务已验收的预设。

### 实例：Freehand（arXiv v1，2026-12-01）

Freehand 保留单智能体循环，把过程提示换成约 200 个英文词的核心运行说明，用一个可设置单次超时的 `bash` 让模型按任务合批执行，再提供[可编辑的工作上下文和用量反馈](../context/context-budget-and-state-layers.md#何时压缩正在进行的任务，谁决定保留什么？)。论文用容器或虚拟机隔离各框架。本地版 v0.1.1 的 shell 按启动者权限运行，部署方要另外提供隔离。

论文对三种高推理档模型的 11 个「模型 × 基准」组合做等权平均。Freehand 比各自原厂 harness 平均高 5.1 个百分点（95% 置信区间 3.3–7.0），按 API 标价估算的平均单题推理费从 7.34 降到 3.73 美元。部分基线的费用只计入了记录到的用量。在 GPT-6-astra 的两套题上，成组加回 Codex 的提示与工具，两套的推理费都显著上升。提示、工具和固定分工各自有多少作用，仍需在已调过的现网配置上逐项比较。

Freehand 在 Terminal-Bench 4 的同一批 63 题上每种配置跑五轮。最后一列是换成 Freehand 后的通过率变化。

| 模型 | Claude Code 通过率 | Freehand 通过率 | 分差（百分点） |
|---|---:|---:|---:|
| Claude Sonnet 5.5 | 41.6% | 34.9% | −6.7 |
| Claude Opus 5.5 | 54.9% | 61.9% | +7.0 |

从 Sonnet 换到 Opus，精简配置的分差改善了 `7.0 − (−6.7) = 13.7` 个百分点（95% 置信区间 4.1–23.5）。同一基准每题只判通过或失败，可以用平均单题推理费除以通过率。GPT-6-astra 配 Codex 为 `5.88 ÷ 0.546 ≈ 10.77` 美元，配 Freehand 为 `3.12 ÷ 0.571 ≈ 5.46` 美元。这笔账只计推理费，生产选型还要补上工具、设施与人工等支出。

## 实例：Codex hooks 怎样介入工具生命周期？

回到本地夹具。沙箱可限制哪些目录和网络可访问，项目还可能要求识别“这条命令会推送”，同时允许同类工具跑正常测试。逐条问人开销较大，可以用 hook 按事件自动检查实际参数。这个检查需要配置匹配规则、超时和失败处理。下面用 Codex CLI 0.167.0 演示。

### 工具调用前后的三个事件

判断一条命令能否发出，和决定结果怎样回给模型，发生在两个时点。审批 hook 仅在进入审批分支时触发。

| 事件 | 何时触发 | 能做什么 | 不能做什么 |
|---|---|---|---|
| `PreToolUse` | 受支持的工具即将执行前 | 受信任且匹配的 hook 可以阻断请求，或用 `updatedInput` 改写输入；调用随后以改写后的输入执行 | 文档和固定版本源码都没有说明所有工具会对改写后的输入重跑同一套格式和权限校验，所以 harness 要按具体执行路径核实最终参数 |
| `PermissionRequest` | 仅在即将申请审批时 | 直接允许、拒绝，或不作决定、交回常规审批流程 | 不拦截不需要审批的调用；批准不永久放开后续操作 |
| `PostToolUse` | 受支持的工具产生结果之后 | `decision: "block"` 用 hook 反馈替换原工具结果后继续；`continue: false` 停止正常处理原结果，以 hook 反馈或 stop text 继续 | 撤销不了已经写入的文件或发出的请求；检查工具输出也不等于任务验收通过 |

`PreToolUse` 和审批都不能代替操作系统沙箱。

### 配置与拒绝输出

下面把检查挂到 `.codex/hooks.json`，给出项目配置和脚本拒绝时的输出形状。示例假设在仓库根目录启动，脚本在 harness 可访问的位置，从标准输入读 hook 请求，按 schema 向标准输出写决定。Codex 要信任项目配置层，非托管的 hook 定义也须经用户审阅并信任。从子目录启动时，配置中的命令要能找到同一脚本。

~~~json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "^Bash$",
        "hooks": [
          {"type": "command", "command": "python3 .codex/hook.py"}
        ]
      }
    ]
  }
}
~~~

匹配器 `^Bash$` 只按工具名选中 shell 类工具，不会挑出 `git push` 这一条命令，也不覆盖所有工具入口。脚本还要检查 `tool_input.command` 等实际参数。脚本发现本地任务不应执行 `git push` 时，可以输出：

~~~json
{
  "hookSpecificOutput": {
    "hookEventName": "PreToolUse",
    "permissionDecision": "deny",
    "permissionDecisionReason": "Local fixture only."
  }
}
~~~

Codex 据此在工具运行前阻断这次调用。这是 Codex 的 hook 输出 schema，不是模型、shell 或 MCP 的通用协议。

### 0.167.0 的 14 个事件

如果要在别处加检查，先找对应的生命周期点。固定版本源码列出以下 14 个事件名。

| 触发点 | 事件 | 注意 |
|---|---|---|
| 每次模型请求 | `PreModelRequest`、`PostModelRequest` | 按每次请求尝试触发，不是每个用户任务一次 |
| 工具调用前后 | `PreToolUse`、`PermissionRequest`、`PostToolUse` | 审批 hook 只在即将申请审批时触发；工具 hook 只覆盖受支持的工具路径 |
| 用户输入或轮次 | `UserPromptSubmit`、`Stop`、`Interrupt` | 用户提交、当前轮将停止、用户中断；中断不撤销已发生的动作 |
| 上下文压缩 | `PreCompact`、`PostCompact` | 分别在压缩前后，不是工具执行步骤 |
| 会话开始或结束 | `SessionStart`、`SessionEnd` | 开始可来自启动、恢复等来源；会话结束不是每轮结束 |
| 子 agent 启停 | `SubagentStart`、`SubagentStop` | 针对子 agent 生命周期，不等于主会话的工具调用 |

这些事件不是每个工具调用都依次经过的流水线。其中只有 9 个事件接受 `matcher`，其余忽略该字段。各事件的输入、匹配方式和输出效果由产品版本定义；升级 Codex 时要核实当前安装版本的配置和 schema，不能把当前文档或其他 harness 的事件名直接套到旧版本上。

`PreCompact`、`PostCompact` 可用来标记压缩前后，便于对照续跑结果。何时触发、保留什么，见[何时压缩正在进行的任务，谁决定保留什么？](../context/context-budget-and-state-layers.md#何时压缩正在进行的任务，谁决定保留什么？)。

## 中断、断线或 resume 之后怎样恢复？

假如运行到 `call-test` 时界面断开，先用会话和调用标识找回那一次测试。以 Codex CLI 为例，`session_id` 定位会话，`tool_use_id` 定位一次工具调用。`resume`（恢复会话）载入会话历史。原进程的状态、已发生的文件修改，还要查执行记录和工作树。

| `call-test` 的状态 | 接着查什么 |
|---|---|
| 原进程还在运行 | 继续查同一进程的结果 |
| 有退出结果，测试已经完成 | 核对退出码及被测文件版本，再与当前工作树对照 |
| 记录不足或发现部分改动 | 先核对工作树上的实际差异，再决定是否重跑有明确副作用边界的本地验证 |

外部动作要查接收方。若原动作是 `git push`，核对远端目标分支的提交，并考虑期间可能发生的并发更新。若是工单 API，就用原业务操作键查结果。应用层 `runId` 和操作键的分工见[运行标识与权威状态](../runs/run-identity-and-authoritative-state.md)，结果未知时能否重发见[外部写入的对账规则](../runs/external-writes-and-reconciliation.md)。

## 长任务接续要保存哪些状态？

短修复可直接用工作树和测试结果交接。Anthropic 记录过长任务换会话后，接手者漏掉半成品并过早判定完成。它用启动脚本、功能清单和进度文件配合 Git 记录，使后续会话能找到未完成的功能，按用例核实后再更新清单。每轮都要维护这些记录，清单的具体格式可以按任务调整。

接续记录把会话与项目状态联系起来，包括检出的提交、未提交差异、测试命令和退出码、被测工具版本。夹具里的修复凭本地工作树和对应版本的测试结果核对。若调查 hook 的表现，再核对是否是文中所述的 `codex-cli 0.167.0` 及相应配置。各产品怎样重建同一条任务事实，见[Claude Code、Codex、Devin 和 Cursor 怎样恢复同一条任务事实](../context/coding-agent-task-recovery.md)。

若进程仍在、只是历史快装不下，可在保留这份接续记录后[压缩下一次调用的输入](../context/context-budget-and-state-layers.md#何时压缩正在进行的任务，谁决定保留什么？)。

## harness 放行的只是一次具体请求

本地修复中，最终由 harness 核对执行的文件和命令，由测试和差异提供验收证据。回到主线的 build 42，工具输出也可能带一段要求做别的事的文字。下一章追踪这样的数据怎样影响模型提议，以及[应用在哪一步拦住越权动作](prompt-injection-as-permission-confusion.md)。

> [!info]- 来源
> Codex CLI 本机行为于 2026-11-12 核验，版本 `0.167.0`，源码固定于 commit `086ccc833bc9cf01024ad2dd6af7dbd421b6bf9a`；同日查阅的 OpenAI 当前文档可能比本机版本更新。每条来源只支持标明的接口和版本范围，不把 Codex 行为外推为所有 harness 的承诺。
>
> - **CLI 参数与会话续接**（“沙箱和审批为什么是两条独立的轴”的实例、“中断、断线或 resume 之后怎样恢复”）。OpenAI，[CLI reference](https://developers.openai.com/codex/cli/reference)，`--sandbox`、`--ask-for-approval`、`--add-dir`、`codex resume`；另用本机 `codex --version` 与 `codex --help` 核对版本与 flag。会话续接不表明原命令的外部效果状态。
> - **审批、操作系统沙箱、工作区范围与命令网络**（同上实例）。OpenAI，[Agent approvals & security](https://developers.openai.com/codex/agent-approvals-security)，“Sandbox and approvals”“Network access”“Protected paths in writable roots”“Run without approval prompts”。页面说明 Codex CLI / IDE / Desktop 的本地命令边界；web 搜索、MCP 和连接器另有各自的控制。
> - **模型工具调用由调用方执行并按 ID 回传**（开头的路径图、七层表的 harness 行）。OpenAI，[Function calling](https://developers.openai.com/api/docs/guides/function-calling)，“Handling function calls”。用于解释宿主职责，不等于 Codex CLI 内置文件与 shell 工具的接口。
> - **Skill 的发现与按需读取**（“Skill 怎样承载业务规则”）。OpenAI，[Skills](https://developers.openai.com/codex/skills)，先暴露名称与描述、匹配后再载入完整 `SKILL.md`；是指引层，不是工具注册或权限机制。Anthropic，[Equipping agents for the real world with Agent Skills](https://www.anthropic.com/research/equipping-agents-for-the-real-world-with-agent-skills)，2025-10-16，说明 Skill 先以元数据发现、再按需读取，承载领域知识与程序，不改变基础模型能力。
> - **项目说明文件的发现与合并**（同上）。OpenAI，[Custom instructions with AGENTS.md](https://learn.chatgpt.com/docs/agent-configuration/agents-md)，项目目录内发现 `AGENTS.md` 的路径与合并顺序、会话启动时重建指令链。
> - **hook 事件、发现配置、信任、matcher、三个工具事件的输出契约**（“实例：Codex hooks 怎样介入工具生命周期”）。OpenAI，[Hooks](https://developers.openai.com/codex/hooks)，事件表、“Where Codex looks for hooks”“Review and trust hooks”“Matcher patterns”“Tool coverage”“PreToolUse”“PermissionRequest”“PostToolUse”。
> - **0.167.0 的 14 个事件、9 个接受 matcher 的事件及 schema**（同上）。OpenAI Codex [rust-v0.167.0 release](https://github.com/openai/codex/releases/tag/rust-v0.167.0)，源码 [commit `086ccc8`](https://github.com/openai/codex/tree/086ccc833bc9cf01024ad2dd6af7dbd421b6bf9a)：`codex-rs/hooks/src/lib.rs` 的 `HOOK_EVENT_NAMES` 与 `HOOK_EVENT_NAMES_WITH_MATCHERS`；`codex-rs/hooks/src/schema.rs` 的输入输出类型；`codex-rs/core/src/hook_runtime.rs` 的调用前、权限请求、调用后调度；`codex-rs/core/src/tools/approvals.rs` 的审批决策流程。
> - **默认入口、事件投递与模型和工具的交接**（“一轮运行怎样响应模型、工具和用户的事件？” Qwen 实例）。Qwen Code [v0.28.6](https://github.com/QwenLM/qwen-code/releases/tag/v0.28.6)，2026-11-26，commit `2480e80`，“Agent runtime & kernel”。见[内核设计](https://github.com/QwenLM/qwen-code/blob/v0.28.6/docs/design/2026-11-11-event-bus-agent-loop.md)的 Identity and event mapping、State and ownership、Delivery and failure 及 Why not reuse an existing bus，以及[默认值表](https://github.com/QwenLM/qwen-code/blob/v0.28.6/packages/core/src/config/agent-loop-rollout.ts#L40-L58)、[轮次推进源码](https://github.com/QwenLM/qwen-code/blob/v0.28.6/packages/core/src/event-bus/conversation.ts#L54-L159)与[入口提供的调度选项](https://github.com/QwenLM/qwen-code/blob/v0.28.6/packages/core/src/core/agent-loop.ts#L277-L296)。
> - **核心收操作、发事件与 App Server 协议**（同节 Codex 实例）。Codex CLI 0.167.0，commit `086ccc8` 的 [`SessionIo`](https://github.com/openai/codex/blob/086ccc833bc9cf01024ad2dd6af7dbd421b6bf9a/codex-rs/core/src/session/mod.rs#L442-L450)、[`submission_loop`](https://github.com/openai/codex/blob/086ccc833bc9cf01024ad2dd6af7dbd421b6bf9a/codex-rs/core/src/session/handlers.rs#L459-L520)和 [`run_turn`](https://github.com/openai/codex/blob/086ccc833bc9cf01024ad2dd6af7dbd421b6bf9a/codex-rs/core/src/session/turn.rs#L482-L609)；[Codex App Server](https://developers.openai.com/codex/app-server)，2026-12-01 核对，Lifecycle overview、Approvals。
> - **Codex 本地沙箱的操作系统隔离设计**（实例 callout 最后一段）。OpenAI，[Inside the Codex sandbox](https://openai.com/index/inside-the-codex-sandbox/)，2026-11-18。具体行为依产品、版本、平台和权限配置而定。
> - **Planner、实现者与评估者的功能契约，及模型升级后的脚手架变化**（“planner 怎样约束验收结果”）。Anthropic，[Harness design for long-running application development](https://www.anthropic.com/research/harness-design-long-running-apps)，2026-03-24。结果限于其交互式应用和 DAW 实验，不构成跨模型的固定建议。
> - **预设比较、单题推理费与模型升级对照**（“换成更强的模型后，哪些运行预设可以撤掉？”）。Zeng 等，arXiv v1，2026-12-01，§§2–4 表 1–2、§5.2、附录 B–C、E 表 6–7、G.1–G.4 表 9、12–13。表 2 的 Terminal-Bench 4 得分按二元判分汇总。用现网基线、按任务类型设门槛和按完整成本选型是本章的工程做法。[Freehand: The Bitter Lesson Comes to Agent Harnesses](https://arxiv.org/html/2612.02442v1)
> - **本地 shell 的执行权限与外部隔离**（Freehand 实例）。Freehand v0.1.1，核对于 2026-12-04，开头与 “Commands run as you”。[Security model](https://github.com/microsoft/FreeHand/blob/v0.1.1/docs/security.md)
> - **长时运行的初始化、进度清单与编码循环**（“长任务接续要保存哪些状态”）。Anthropic，[Effective harnesses for long-running agents](https://www.anthropic.com/research/effective-harnesses-for-long-running-agents)，2025-11-26。适用范围限于其模型与任务。
> - **夹具复放**（“一次本地修复怎样留下可复放的证据”）。本章两个夹具文件在 Python 3 下用 `python3 -B -m unittest discover -s . -v` 复放：基线 2 个失败、退出码 1；补丁后 3 个通过、退出码 0。
> - **局部复现与线上差异复验**（“一次本地修复怎样留下可复放的证据”的迁移延伸）。Anthropic，[Migrating our Messages API to Rust](https://www.anthropic.com/research/migrating-api-to-rust)，2026-11-25，§03 Inner loop、Outer loop，图 11、13。
