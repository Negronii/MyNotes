# 多阶段 AI 任务该按什么结构组织，怎样知道它在原地打转？

[上一章](./prompt-injection-as-permission-confusion.md)走到应用有一份获准的日志观察和一张待审草稿。要是用户追问代码根因，只有日志就不够了。应用要决定先查什么、哪些能同时查、查到什么程度才可以写进草稿。本章先看什么时候用固定步骤、模型循环或多方协作，再沿合成的 build 42 诊断判断一次次调用是否推进了任务。

## 先画依赖，再定结构

orchestration (编排)安排步骤的顺序、何时可以执行、哪些可以并行，以及谁最后答复。先问每一步需要上一步交来什么。例如，解释要等日志返回。两份只需同一个构建编号的独立查询可以一起发出，汇总时再等两份都到。依赖关系决定哪些结构有用。

| 步骤关系 | 合适的结构 | 先核对的边界 |
|---|---|---|
| 顺序已知，每步都有可验证的中间结果 | 代码控制的串行流程 | 每个门槛能否挡住不合格结果进入下一步 |
| 输入类别对应不同的工具、要求或策略 | 路由到对应流程 | 分类模糊时有没有澄清或安全兜底 |
| 多个只读任务互不依赖，完成后能用证据汇总 | 并行子任务 | 有无共同写入、重复取数或共享资源冲突 |
| 后续任务取决于前一步尚未知的发现 | 单主循环或动态拆分 | 结果怎样回到同一运行状态，何时结束或升级 |
| 某个专家要接管后续用户交互 | 控制权交接 | 专家收到的身份、范围、历史和待办是否足够 |

先用最短的 build 42 任务套一下。用户只问“build 42 为什么失败？”：

| 步骤 | 输入 | 中间结果或门槛 |
|---|---|---|
| 接收问题 | 问题与 `build_id=42` | 目标是解释已有构建结果 |
| 读取日志 | 获准的 `read_build_log(build_id=42)` | `c1` 返回 `reject_empty_name`、预期 HTTP `400`、实际 `200`、`unit-tests` 退出状态 `1` |
| 判断是否够答 | 问题与 `c1` | 能说明测试失败，不能证明代码根因 |
| 结束 | 证据缺口是否影响当前目标 | 不影响，按 `c1` 的范围作答 |

这个依赖固定，读完日志才能解释。若产品总是先查日志，应用可以直接读取再请模型作答，省去模型提出 `c1` 的一轮。若让两个专家分担，解释者仍须等读日志的人交回结果。

## 固定图、单主循环和 harness 可以分层共存

一项任务可以把固定阶段和依观察决定的步骤放在一起。例如建单的审批和发送顺序固定，补查代码时可以让模型选择下一份证据。

- **应用**保存任务阶段，强制资源授权、审批、执行和停止条件。进入发送阶段要有获批版本。
- **需要根据观察决定下一步的阶段**，可复用 agent harness (智能体运行框架)的模型循环、工具执行和会话管理。循环怎样接收模型、工具和用户的消息，见[一轮内的事件调度](coding-agent-harness.md#一轮运行怎样响应模型、工具和用户的事件？)。
- **循环内部**按需读取 Skill 或调用工具。当不同调查要分别在独立的上下文中推进时，才考虑委托子任务。

若现成 harness 能组织所需的模型循环和本地执行，配置它并接入所需工具即可。需要跨系统持久化、固定审批顺序，或按调用者核对业务 API、证据版本和写入去重时，由应用的工具和服务实现相应契约。

> [!info] 实例：现成的执行层（核对于 2026-11-12）
> Claude Agent SDK 复用 Claude Code 的工具、agent loop 和上下文管理，并提供 sessions、permissions、hooks、subagents、MCP 等能力。Codex CLI 让模型在终端里检查和编辑本地仓库、运行已安装的工具，可接 Skills、plugins 和 MCP。两者都是可复用的执行层，不是业务决策层。

## 固定流程的五种构件

单次调用达到验收要求时，无需增加往返。若有步骤需要单独校验、输入有明确分支，或处理量超出一次输入，才按依赖拆开。下面沿用 Anthropic 的 *Building effective agents*，把并行中的分片和投票各作为一种固定做法。

- **prompt chaining (提示词链)** 把“起草、抽取字段、写最终文本”拆成顺序步骤，先用程序检查草稿字段，再写最终文本，代价是多次模型往返。见[提示词链适合怎样的阶段](../context/prompting-techniques-after-failure.md#提示词链：只有阶段能独立检查时才串联)。
- **routing (路由)** 把退款、售前、技术支持的分类提到入口，后续只提供对应规则和工具。分类含糊时再澄清，类别能从表单可靠读出时直接用代码分派。
- **sectioning (分片并行)** 整书放不进一次输入、各章可独立阅读时，可以分别总结再汇总。各段保留来源，汇总还要检查覆盖和冲突。各章结论相互依赖时，按依赖顺序读。
- **voting (投票并行)** 单次判断不稳时，可以让多个评审各自看同一草稿，按预设票数决定是否送人工，代价是多次评审且可能遇到共同偏差。能用确定性测试判定的事项，执行一次测试就够。
- **evaluator-optimizer (评估器—优化器)** 一次生成未通过验收时，按可操作的反馈修订，例如按测试失败信息改代码。沿用同一验收标准并限制返工次数。反馈无法指导修改时，先补独立测试或人工评审。

这些构件可以组合。比如先分类，再用 prompt chaining 组织后续步骤，其中一段可以并行生成候选。按步骤之间的依赖选择构件。

## 路径事先未知时才让模型拆分任务

若 build 42 的日志只指向一个模块，还得先读模块，再判断该查哪套测试、配置或实现。这样的调查路径到运行时才显现，Anthropic 的 orchestrator-workers (编排者—工作者)模式可以让主模型选择调查并汇总，代价是多出规划、分派和核对回传。

先走一遍来源已知的基线。下面用独立的合成运行 `run-r42-10` 演示这个建单任务。启动时用户说“解释 build 42 失败，并准备一份待我审核的缺陷单”。应用在当前会话重新核对权限和构建身份，引用已保存的 `run-r42-6#c1`。下文简称这条旧结果为 `c1`，其来源仍是 `run-r42-6`。

起草前，用户追加“找出 `reject_empty_name` 的代码级根因”。应用从 build 42 的构建元数据查到实际使用的提交是 `a17d92e`，据此限定两处已知的只读来源，即该提交上的测试定义 `c-test` 和代码差异 `c-diff`。两次读取都以同一个提交为输入，可以由代码并发发出。下文把这段补证据的阶段称为 P2。

> [!example] 从 `c1` 到可复核的并行调查
> - **输入状态：** `build_id=42`，目标提交 `a17d92e`；证据 `c1` 已持久化，字段为 `step=unit-tests`、`failed_test=reject_empty_name`、`expected="HTTP 400"`、`actual="HTTP 200"`、`exit_status=1`。
> - **任务 A（`c-test`）交回测试输入和断言。** `tests/test_reject_empty_name.py:18` 给 `/items` 传 `{"name": ""}`，断言返回 HTTP `400`。
> - **任务 B（`c-diff`）交回实现的变化。** `app/routes.py:42` 从请求里读到 `name`，检查命中时返回 `400`，否则返回 `200`。本例只有这项校验。旧判断 `name is None or not name.strip()` 会拒绝 `""`，因为去掉首尾空白后仍是空串，`not name.strip()` 为真。新判断只剩 `name is None`，空串使它为假，就走到 `200`。
> - **主运行核对日志。** 先确认两份产物都属于 build 42 所用的 `a17d92e`。把 A 提供的空串代入 B 的新逻辑，得到的 `200` 与 `c1` 对上。至此可报告这次校验变更怎样让这项测试失败，结论限于该提交和该测试。

## 汇合时回到原证据核对

如果任务 A 的测试取自旧提交，任务 B 的差异取自新提交，即使两份说明分别正确，也无法推出 build 42 的行为。主运行要核对各条证据的来源与版本，并回读原文，检查测试输入、实现路径和日志现象能否组成同一个解释。

下图从 P2 的两项只读取证开始，看汇合后的结果是否足以进入 P3。P3 是拟稿和审批，P4 是提交。

![run-r42-10 中 A/B 只读证据汇合、版本校验和人工批准写入](./resources/orchestration-build42-evidence.svg)

图左的失败分支包含版本不符、差异解释不了 `c1` 的 `200` 两种情况。这次运行最多对构建元数据指明的提交再补读一次。仍无法核实时，保留 `c1`，根因标为未知。若任务允许草稿如实写“根因未知”，可以进入 P3。若明确要求根因，就停在取证阶段请求来源。

任务 A 先到时，应用可以先保存。两份都到且版本一致，再触发模型汇总，省去一次无从核对实现的调用。*Unfold your Agents* 用发票重提说明了类似做法，由应用记录依赖和能触发下一步的事件。

## 共享事实不等于共享语义

即使都引用 `a17d92e`，接口也可能把两件事都写成 `passed`。例如 A 成功读到一条要求返回 `400` 的断言，而构建里的测试实际失败了。若 A 写 `passed: true` 表示“契约已读到”，主运行却按“测试执行成功”解读，就会把同一份证据报反。下表是两套合成的回传约定。

| 生产者 / 消费者 | `passed` 的约定 | 对 build 42 的解释 |
|---|---|---|
| 契约版 / 契约版 | `true` 表示测试契约已正确读取；消费者另外比较执行观察 | `expected=400`、`actual=200`、`exit_status=1`，测试失败；含义一致 |
| 执行版 / 执行版 | `true` 表示测试进程退出码为 `0` | 退出码为 `1`，写入和读取的都是 `false`，测试失败；含义一致 |
| 契约版 / 执行版 | 契约版写的 `true` 被执行版当成“测试执行通过” | 消费者只看这个标志，就会把失败误报为通过 |

回传应带协议版本，用 `contract_verified` 和 `execution_exit_status` 这类字段区分含义。主运行先确认理解这套约定，再核对证据与来源版本。单靠 schema，表中三行的布尔值都可能合法。

> [!example]- Cat & Dog：同一信号可以有不同含义
> Zero-Shot Coordination 论文用一个小游戏研究同样的问题。Alice 能看见猫或狗，Bob 隔着墙，只看到灯的状态。Alice 看见猫并亮灯。Bob 若也采用“亮灯表示猫”，猜中共得 `+10`。若采用“亮灯表示狗”，猜错共得 `−10`。双方没有共享约定时，Alice 可以花 `5` 拆墙，让 Bob 直接看见动物后猜对，净得 `10 − 5 = +5`。
>
> self-play (自我对弈)用同一模型或同一套联合策略扮演双方。cross-play (交叉对弈)把独立配置的模型或独立生成的策略配起来，检验双方能否协调。论文还给任务提示加入 coordination-friendly definition (便于协调的定义，CFD)，例如提醒双方避免依赖未经约定的信号。受测智能体在 Cat & Dog 中更常拆墙，以固定成本取得 `+5`。在可以互动约定信号的游戏里，这些原则也可能过于保守。论文中的 code agents 负责生成可执行的联合策略。

回到工程里，已知含义就把它写成版本化的回传约定，并测试实际会混用的组合。遇到不认识的字段语义时，由主运行拒收或要求澄清，再判断能否进入下一阶段。

## 交给工作者的任务要写清范围和回传

若路径未定，要让 worker (工作者)各自调查，先把上面的 A、B 写成可独立开工的 task scope (任务范围)。给 A 测试名和目标提交，请它交回测试路径、版本、输入与断言。给 B 同一提交和要解释的观察，请它交回实现差异及文件位置。各自持有够用的 `c1` 字段或可靠引用，并且只能走已授权的只读路径。

主运行保留用户目标、运行状态和能否写入的决定。工作者回传原始证据引用、局部结论及未查实的内容。若缺少权限或来源，回传失败和缺口，主运行才能决定是继续补查还是停止。

每次交接都要传送状态、等待结果、核验回传。如果 B 每读一份代码都需要 A 刚找到的测试条件，拆给两个工作者后仍要轮流等待，还多了传递状态的成本。

大规模兼容迁移可以先把同类线上差异归组，再按组分派复现和修复，见[多个 Agent 怎样同时修，负责人怎样复核？](../../engineering-foundations/practice/agent-assisted-migrations.md#多个%20Agent%20怎样同时修，负责人怎样复核？)。

## 什么时候拆出子智能体

single-agent loop (单智能体循环)可以在同一份已验证的上下文中多次调用工具，也可以并发发出互不依赖的查询。要考虑 subagent (子智能体)，应先找到单循环里遇到的实际困难。

1. 测量显示长上下文正在降低任务质量；
2. 确实有可并行的任务，而且它们需要各自独立的上下文；
3. 不同调查需要隔离上下文，并应用各自的工具、指令或权限约束。

短任务和有依赖的步骤，通常留在主循环里。

主循环自己也有几种组织手段。多个输入的处理步骤相同、只是几个含义一致的变量不同，用同一个 prompt template (提示模板)即可；变量过多、规则冲突或需要不同权限时，再拆模板或调整工具边界。

如果诊断与准备草稿共享同一份运行状态，两步的差别只是各自该读哪份手册，在主循环按需载入 [Skill](./when-the-model-decides.md#工具、Skill%20和权限分别约束什么)即可。首次读取手册可能要一次工具调用，但省去了专家交接。Anthropic 的电商案例也有类似约束，购物车、用户偏好和历史记录要在同一段会话里持续使用。

若政策互斥、数据必须隔离或后续要由专家对话，可在入口保留路由或交接，并测试含糊请求怎样落到正确分支。工具始终按当前调用者核验权限。

回到 build 42，三种设计各有适用条件：

- 测试契约和代码差异的位置都已知：主运行并行发出两次只读调用（就是上文的 `c-test`、`c-diff`）。
- 两条线索各要翻查许多文件，且能分别开工：可让 A 找契约、B 追踪处理逻辑，各自交回提交号和证据。Anthropic 的研究系统也并行调查开放问题。其内部对照比较了 Opus 4 单智能体与 Opus 4 主智能体加 Sonnet 4 工作者，结果同时受模型组合和编排影响。
- B 每一步都要问 A 刚查到了什么：一个循环连续读取更容易保住条件。Anthropic 2026 年的企业部署文章，就把这类频繁交接的专门流程折回主循环，改为按需载入 Skill。

## 专家是被调用的工具，还是接管对话

若让专家 A、B 各交一份证据，主运行核对并继续答复，就是 agents as tools (把智能体当工具调用)。如果接下来得由一位专家反复向用户澄清领域条件，主运行逐轮转述可能丢掉上下文。handoff (控制权交接)让专家接手这段对话，交接时要带上身份、权限、证据和未决事项。

| 结构 | 谁继续对用户负责 | 例子 |
|---|---|---|
| agents as tools / 管理者模式 | 主智能体收集专家结果、比较证据并给出最终答复 | build 42 的主运行委托只读来源检查，再自己核对来源与 `c1` |
| handoff | 专家接手该分支的后续对话和决策 | 分类器确认用户要技术支持后，把问题交给负责下一轮澄清的支持专家 |

交接前要传递足够的背景和当前状态：接手方要知道谁授权了什么、已经读过哪些材料、哪些结论仍未知。不要不加筛选地转发整段对话，也不能把有损摘要当成权威运行记录。handoff 只改变后续由谁与用户交互；运行记录、授权和外部操作状态仍由应用维护。

## 同一笔写入由谁发出

A、B 可以各查一份证据，应用负责合成一份草稿并为它安排审批。等草稿获批后，只有应用指定的执行者可以登记并发送这笔写入，操作键与获批草稿绑定。先按[写入授权的五道关](./authorization-gates-for-actions.md)复核和登记，遇到超时则用原操作查[结果未知时的对账规则](../runs/external-writes-and-reconciliation.md)。

## 计划执行与重规划

短诊断可以让主循环每次按观察继续判断。若用户中途追加根因要求，而应用还按原流程直接拟稿，就会漏掉新增的验收条件。plan-and-execute (先计划、再执行)把前提、阶段和验收条件保存成可修订的计划，后续知道哪些阶段需要重做。

`run-r42-10` 的初始计划 v1 是 P1 核对日志、P3 起草并送审、P4 获批后发送。用户追加根因要求后，应用把补充内容作为同一次运行的事件保存，计划 v2 在 P1 和 P3 之间加入 P2。最初的请求摘要保持原值，实际批准和发送分别使用[草稿摘要与外部操作键](./authorization-gates-for-actions.md)。

下表记录 v2 已完成取证、刚进入草稿阶段时的状态。

| 阶段 | 前提与动作 | 完成条件 | 当前结果 |
|---|---|---|---|
| P1 核对证据 | 对照 `run-r42-6#c1` 与 build 42 的构建身份、失败测试和原始日志引用 | 断言差异与来源匹配，结论不超过日志 | 已完成：已核实日志中的预期与实际值 |
| P2 补充根因证据 | 读测试契约（`c-test`）和差异（`c-diff`） | 由构建元数据核对两份来源都属于目标提交，差异能解释 `c1` 的 `200` | 已完成，目标提交为 `a17d92e` |
| P3 形成并审核草稿 | 模型以 `c2` 提议 `create_issue`，应用冻结仓库、标题、正文和证据，给用户预览 | 本版本获批，若拒绝则停在 P3 | 待起草，尚未提出 `c2` |
| P4 提交 | 应用复核 P3 的同一份 `c2` 草稿与当前权限，以操作键 `run-r42-10:create-issue:v1` 登记发送意图后发请求 | 记录核实的远端工单 ID，或留下结果未知并对账 | 尚未进入，无写请求发出 |

两个合成运行各有自己的 `c2`，应用按运行与调用 ID 查记录。操作键也带着各自的运行 ID。短答任务解释完 `c1` 就可结束；这次任务承诺了待审草稿，即使没有追加根因要求、沿 v1 跳过 P2，也要走到 P3。若 P2 无法核实根因，是否继续拟稿取决于用户是否接受只报告已知现象。

要不要显式计划、什么时候修订，可以这样判断：

- 步骤、依赖、分支都已知且无回边时，可以用固定的 directed acyclic graph (有向无环图，DAG)表达。每条边指明一个步骤要等谁的结果。
- 下一步确实取决于尚未得到的观察：执行一步、评估一次、再修订计划。
- 只是几个短步骤，每步取决于上一次调用的发现：留在单主循环里，不必生成冗长的计划。

观察推翻前提，或来源、授权、目标发生变化时，再修订计划。仍有效的观察可以保留，依赖失效材料的阶段要回到取证或等待。在新计划下执行写入时，应用照样核对当前批准与权限。

## 三种“又调用了一次”要分开记录

排查“又调用了一次”时，先查重复发生在哪一层。SDK 重发一次 HTTP 请求，仍属于同一次应用发起的模型调用。worker 崩溃后接手，可能只从 checkpoint (检查点)读取已保存的结果。应用也可能再次请求模型，模型给出新工具调用，实际却要查同一份资料。三个变化要分别记录，才能判断新的工作发生在哪里。

下面是一段合成的 trace (追踪)。这一实现让模型在 P2 提出取证请求，应用仍限定那两个已知来源并负责并行执行。五个事件共用 `run-r42-10` 和一个定位图执行状态的 thread，见[LangGraph 能恢复什么](../runs/langgraph-recovery-boundaries.md)。图中 `mi-17` 一类 ID 标识应用发起的模型调用，SDK attempt 数底层传输，worker attempt 标识接手执行的代次。

![同一运行里的计划更新、SDK 重试、worker 恢复、重复提议和验收进展](resources/orchestration-repeat-call-layers.svg)

1. **用户补充目标。** 用户追加“请查代码级根因”，计划从 v1 升为 v2，启动请求摘要不变。
2. **底层请求重试。** `mi-17` 的第一次传输只收到 HTTP `503`，没有模型输出。SDK 在同一个 `mi-17` 下按预算重发，第二次响应提出 `c-test`、`c-diff`，应用验权后并发取回两份新观察。服务方的 request ID 只标识一次传输。
3. **执行进程恢复。** 两份结果持久化以后进程崩溃，接手的 worker 提升执行代次，从检查点重新载入结果，这一步没有发新的模型请求。如果崩溃在一次调用返回但状态还未提交时，恢复者需要按已存记录和服务契约查清该步到了哪里。
4. **模型重复提议。** `mi-18` 发出 `c-reread-1`，规范化参数仍是 `read_build_log(build_id=42)`，应用确认来源版本与 `c1` 相同，当前用户仍有权复用原观察，便把已存结果配给这个新 ID，注明来源仍是 `c1`。
5. **证据使阶段完成。** `mi-19` 对照 `c1`、`c-test`、`c-diff` 给出解释；应用核对三者与构建元数据都指向 `a17d92e`，P2 完成，计划进入 P3。

> [!info] 实例：middleware 里的重试也要单独观测（核对于 2026-11-12）
> 需要按任务预算决定是否再调模型时，可以用 LangChain 的 `wrap_model_call` 中间件按应用策略调用内部处理器零次、一次或多次。轨迹要记下这层调用次数，SDK 重试也要单独记录，参见[SDK 请求轮次与实际 HTTP 发送次数](../runs/bounded-model-api-calls.md#九轮%20SDK%20请求流程会发几次%20HTTP%20请求？)。

## 无进展要用可核对的状态变化定义

本例把一次应用发起的模型调用及其工具处理算作一轮。在轮首和轮末比较三类变化：与当前目标相关且通过授权的观察是否增加、验收阶段是否完成、用户确认的约束是否改变。比较观察时看来源、版本和规范化参数，避免同一份已知日志因换了调用 ID 就被当作新证据。

沿图从左到右数，用户追加目标后计数为 `0`。`mi-17` 内的 SDK 重试不额外计轮，取回两份新观察后仍为 `0`。接手进程只恢复状态，仍为 `0`。`mi-18` 完成一轮却没有新证据或阶段变化，计为 `1`。`mi-19` 通过证据验收，P2 完成，计数清零。

这个合成案例用连续 `2` 轮无进展作为停止门槛。若 `mi-19` 也没带来变化，就会达到门槛并报告缺口。应用还同时限制总调用次数、截止时间和费用，写入继续按既有审批与操作记录处理。

## 长程任务怎样留下可复用的中间成果

build 42 的两项查询有原文和提交引用，主运行可以独立复核。若子任务本身要产出代码、配置或一份实验结果，只回传“这条路线失败”就不够了。下一位接手者要能打开上一轮产物，判断能否验证、延续或组合。

> [!info] 实例：GitSwarm 用可分支的仓库保存中间产物
> GitSwarm 保留多个工作者的独立尝试，用可分支的 Git 仓库和原子提交留下产物。工作者自己选要延续的分支，可声明对其他分支成果的依赖。harness 负责并发、隔离和发布检查，工作者还要读仓库、维护依赖，发布检查只验证提交要求，正确性仍需单独核验。
>
> ProgramBench 图 3 对比了各配置共有的 50 道题。GitSwarm 在 500 个 Codex 工作者的预算点上平均得分 `79.4%`，让同一个 Codex 智能体反复接续的基线在图中最高为 `65.1%`。图分别用输入和输出 token 标明开销。要判断把产物存入分支本身有多少收益，还需要单独控制其他编排差异。

## 怎样验证编排值得维护

先用最简单的结构跑同一批任务作基线。来源固定时，比较直接并发读取与委派；路径需要多轮查证时，比较单循环与分开调查。每项用相同预算，核对证据与结论、外部状态、权限和重复副作用，再比较成功率、总开销、时延与接管率。

再按依赖设计少量成对用例：

- 子任务无需等待彼此的产物时，检查是否真的并行；
- 上一步内容改变时，检查后续是否重新校验；
- 工作者回传缺字段或来源错误时，检查主运行能否拒收；
- 专家接管失败时，检查回退路径；
- 把“契约版生产者 + 执行版消费者”及反向组合加入回归，检查协议不兼容时能否拒收或澄清，而不只是 JSON 能否解析。模型、提示词、角色或工具版本变化后，重测实际会出现的组合。

运行记录要能从失败追到具体子任务的所有者、输入、证据引用、模型和工具调用、重试与外部操作键，只保存诊断所需内容。把确认的路由错误、回传失真或重复动作加进端到端回归。如何比较候选，见[候选 B 比 A 好，是真改善还是抽样波动？](../evaluation-and-release/holdout-acceptance-and-paired-statistics.md)。

模型升级后，可以固定验收来比较单循环和固定分工，再单独比较独立审阅是否值得留，见[怎样逐项试改运行预设](coding-agent-harness.md#用四格实验决定是否上线)。

> [!info] 实例：单智能体与协作的对照研究
> 单智能体在同一上下文里更新状态，能用工具同时读取的材料可直接并发取回。若每份材料还要独立调查多轮，委派能让几条调查同时推进，也会增加消息、上下文交接和汇总。Google 等团队固定工具、任务提示和计算预算，在六个基准上比较了 260 种配置。可拆分的财务推理与逐步更新状态的规划任务表现不同，单智能体在任务上的基准成绩是研究中最稳健的预测因素。经验分界来自所测配置，新任务仍应先测单智能体的表现。

## 运行中途断掉时，计划、证据和写入意图要由应用保存

`run-r42-10` 进入 P3 时，应用保存了计划 v2 与三份证据。接下来将模型的 `c2` 保存为待审版本，批准后才进入 P4，按外部操作键登记发送意图。如果在 P3 断线，恢复者要查草稿和审批。如果 P4 已登记意图而没有回执，就要核对远端结果。主线四换成退款案例，从同样的草稿、批准、grant 引用和发送意图讲起，见[一次 AI 运行断线或崩溃后，凭什么恢复？](../runs/run-identity-and-authoritative-state.md)。

> [!info]- 来源
> - **prompt chaining、路由、并行（分片与投票）、orchestrator-workers、评估器—优化器**（“固定流程的五种构件”“路径事先未知时才让模型拆分任务”）。Anthropic，[Building effective agents](https://www.anthropic.com/research/building-effective-agents)，2024-12-19，“Building blocks, workflows, and agents”“Combining and customizing these patterns”。页面注明旧工具生态描述已变化，本章沿用模式结构与适用条件。
> - **管理者保留最终答复与专家接管（“专家是被调用的工具，还是接管对话”）：** OpenAI，[Orchestration and handoffs](https://developers.openai.com/api/docs/guides/agents/orchestration)，核对于 2026-11-12，Agents SDK 文档“Choose the orchestration pattern”；区分 handoffs 与 agents as tools，建议专家职责窄；代码接口属于该 SDK。
> - **独立子任务与结果契约（“交给工作者的任务要写清范围和回传”“什么时候拆出子智能体”）：** OpenAI，[Multi-agent](https://developers.openai.com/api/docs/guides/agents-api/multi-agent)，核对于 2026-11-12，Agents API beta 文档“When to use subagents”；建议并行处理独立工作、写清问题与预期结果、短任务和依赖步骤留在主智能体；`agent.multi_agent.enabled` 是此 API 的配置。
> - **开放式研究中的并行调查（“什么时候拆出子智能体”）：** Anthropic，[How we built our multi-agent research system](https://www.anthropic.com/research/multi-agent-research-system)，2025-06-13，“Benefits of a multi-agent system”“Production reliability and engineering challenges”；Anthropic Research 功能的工程经验，来源也强调协调、评估与可靠性挑战。
> - **折回主循环与渐进式披露（“什么时候拆出子智能体”）：** Anthropic，[Building agents: When to fold subagents into your main agent loop](https://claude.com/resources/articles/building-agents-when-to-fold-subagents-into-your-main-agent-loop)，2026-10-22，“Using an agent loop with progressive disclosure”“Task-completion evals”；基于 Anthropic 若干企业部署的对照，不是普遍因果结论。
> - **共享会话状态与业务 handoff 的边界（“什么时候拆出子智能体”）：** Anthropic，[A guide to the anatomy of effective commerce agents](https://claude.com/resources/articles/the-anatomy-of-effective-commerce-agents)，2026-09-02，“Skills, not subagents”“System prompt or skill: decide by frequency”“handoff”；商业 agent 场景的工程报告，不能据此推断跨领域的路由阈值。
> - **Skill 的结构（“什么时候拆出子智能体”）：** Anthropic，[Equipping agents for the real world with Agent Skills](https://www.anthropic.com/research/equipping-agents-for-the-real-world-with-agent-skills)，2025-10-16，2025-12-18 更新为开放标准；“The anatomy of a skill”“Skills and the context window”。
> - **把已知依赖交给程序（“汇合时回到原证据核对”）：** Peter Hollows，[Unfold your Agents](https://dojo7.com/2026/02/28/unfold-your-agents/)，2026-02-28；用发票重提和审批记录说明把循环展开为事件和依赖，属于设计论述。
> - **共享事实与协调约定（“共享事实不等于共享语义”、Cat & Dog callout）：** Hayler et al.，[Zero-Shot Coordination among LLM Agents](https://arxiv.org/html/2611.06409v1)，arXiv v1，2026-11-04，§2 Figure 1、§3、§4、§§6–7；Cat & Dog 的收益与两种不兼容灯光约定见 Figure 1 与 §4，`text agents` / `code agents` 定义见 §3。CFD 是自然语言的一般协调原则，不是字段 schema 或生产协议；`passed` 字段表是本章的合成工程例子。
> - **可复用执行层（“固定图、单主循环和 harness 可以分层共存”实例）：** Anthropic，[Agent SDK overview](https://code.claude.com/docs/en/agent-sdk/overview)，滚动文档，核对于 2026-11-12，“Compare the Agent SDK to other Claude tools”“Capabilities”；OpenAI，[Codex CLI](https://learn.chatgpt.com/docs/codex/cli)，滚动文档，核对于 2026-11-12，“Work against your local repository”“Use skills and plugins”“Connect external tools with MCP”。本章只据此说明它们是执行层，不推断其替应用实现业务授权。
> - **workflow 与 agent 的图式表达（“计划执行与重规划”）：** LangGraph，[Workflows and agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents)，核对于 2026-11-12；计划状态表和无进展门槛是本章的应用层设计。
> - **middleware 重试（“三种‘又调用了一次’”实例）：** LangChain，[Middleware overview](https://docs.langchain.com/oss/python/langchain/middleware/overview)，“The agent loop”“Use middleware inside a LangGraph workflow”；[Custom middleware](https://docs.langchain.com/oss/python/langchain/middleware/custom)，“Wrap-style hooks”；核对于 2026-11-12。
> - **持久中间产物、程序重建对照与归因限制（GitSwarm 实例）**。Shah et al.，[GitSwarm: Decentralized Compounding Inference](https://arxiv.org/html/2610.04862v1)，arXiv v1，2026-10-04，§§2.1–2.5、§3.2 图 3、§4 和 “Causal attribution”。
> - **按差异字段归组并分派复现、修复**（“交给工作者的任务要写清范围和回传”）。Anthropic，[Migrating our Messages API to Rust](https://www.anthropic.com/research/migrating-api-to-rust)，2026-11-25，§03 Verification loops、Inner loop，图 10–11。
> - **单智能体与协作的对照（“怎样验证编排值得维护”实例）：** Google Research，[Towards a science of scaling agent systems](https://research.google/blog/towards-a-science-of-scaling-agent-systems-when-and-why-agent-systems-work/)，2026-01-28，基于 180 种配置的初期解读；Kim et al.，[Capable language models can outgrow the benefits of collaboration](https://www.nature.com/articles/s42256-026-01268-y)，2026-07-24，Results、Methods，扩展到 260 种配置并说明经验分界的验证范围与统计限制；[作者实现 v2.2.3](https://github.com/ybkim95/agent-scaling/tree/v2.2.3) 提供配置与分析脚本。
