# 每次调用的上下文预算该怎样分配，哪些状态必须留在应用里？

[上一章](model-input-and-prompt-contract.md)写好了一次调用的输入约定：模型只看见本次组装的输入。可是一个任务往往跨好几轮、好几次调用，可用的指令、工具、历史、证据和任务状态越积越多，窗口装不下，也不该全装。本章回答两件事：每次调用前怎样从这些材料里挑出一份够用的输入；哪些事实必须保存在应用自己的记录里，而不能只留在上下文、摘要或缓存中。

输入是 CI 诊断助手的旧运行 `run-r42-6`：工具调用 `c1` 读到构建 42 的测试 `reject_empty_name` 预期 HTTP `400`、实际 `200`，`exit_status=1`。开发者看过那次报告，现在提出了新问题。

## 上下文工程管的是“这一轮看什么”

模型在一次调用中能看到的全部输入叫 context (上下文)。它不只是用户看到的聊天文本：消息分属不同角色，请求里还可能有工具 schema、图片等非文本内容、输出格式约束和服务侧的控制字段。如果服务会按会话 ID 自动补回历史，这部分也算在内。

[上一章的 prompt engineering (提示工程)](model-input-and-prompt-contract.md) 解决指令怎么写。短对话可以每轮附上完整可用的历史，几轮工具调用之后，别的构建的日志却可能挤掉本轮要用的手册。Context engineering (上下文工程) 沿用提示里定好的任务和证据要求，改由应用每轮按需选材料，并保留原件的回查位置。

## 追问来了：新运行怎样引用旧的工具结果

开发者问：“按当前 CI 手册，这个构建该重跑吗？”应用为此创建新运行 `run-r42-8`。

只续接上一次的回答，能看到失败概况，却拿不到现行手册。应用按当前调用者的权限，从旧运行的记录里取回已完成的 `c1` 及其日志观察。下文用 `run-r42-6#c1` 指旧运行里的这次调用。

接着应用检索手册，得到当前版本 `CI-RETRY-v3`：只对工作节点（worker）或网络中断重试，断言失败须先调查，不自动重跑。

于是这次请求要包含四样东西：应用指令、当前问题、带来源的历史观察、检索到的当前手册段落。历史观察有两种写法：

- 写成一条**具名观察**，注明它来自构建 42 的旧运行 `run-r42-6#c1`；
- 如果所用接口允许在新输入里保留历史的工具调用与结果配对，也可以按那种格式放入。

两种写法表达的都是已经发生过的证据，不是让模型再调用一次。要不要在新请求里声明 `read_build_log` 的工具 schema，是另一项独立决定：只有本轮确实需要、调用者也仍有权使用这个工具时才声明，和是否引用 `c1` 无关。

![应用从持久记录中核验调用者、来源与版本，再组成新运行 run-r42-8 的输入；没传给模型的日志和旧对话仍留在应用侧。](resources/context-source-selection.svg)

图左是应用持有的持久记录，图右是本轮选进输入的内容。没放进请求的完整日志和其他构建的旧对话并没有被删除；之后需要时，应用可以按 ID 重新读取，并重新核验权限。

有了这份输入，本轮答案应当是：`c1` 记录的是断言失败；按 `CI-RETRY-v3` 不应自动重跑，应先调查。至于调查后能不能由人工重跑，手册没有规定，另按授权流程决定；仅凭 `c1` 也不足以断定代码根因。

## 按 tokenizer 算一遍预算

上下文按 token (词元) 计量。下面用一个小预算演示挑选过程：

> [!example] 为构建 42 的追问分配 145 个 token
> 假设这组文本的预算是 145 个 token，用 `tiktoken 0.12.0` 的 `cl100k_base` 编码计数。表中用一对字符串表示旧的 `c1` 请求和结果，它们只是对已完成事件的记录。单列一行工具说明只是为了演算，不表示新请求必须声明工具。这些字符串不是任何提供方的完整请求格式。
>
> | 输入片段 | token 数 |
> |---|---:|
> | 应用指令：`Use only supplied build evidence. Report observed failures separately from causes. Do not infer an unobserved root cause.` | 23 |
> | 用户问题：`According to the current CI guide, should build 42 be retried?` | 15 |
> | 当前仍可调用的只读工具说明：`read_build_log(build_id: integer) -> {step, test, expected, actual, exit_status}` | 21 |
> | 权威运行记录中的请求：`tool_call(id="c1", name="read_build_log", arguments={"build_id":42})` | 20 |
> | 该请求绑定的结果：`tool_result(id="c1", step="unit-tests", test="reject_empty_name", expected="HTTP 400", actual="HTTP 200", exit_status=1)` | 35 |
> | 当前手册证据：`CI retry policy, v3: Retry worker or network interruptions only. A test assertion failure requires investigation and is not automatically retried.` | 27 |
> | 合计 | **141** |
>
> 如果再放进一段已经解决、与构建 42 无关的旧对话 `Earlier conversation about a different build, already resolved.`，它占 10 个 token，合计 151，超出预算 6 个。该删的是这段无关历史；`expected=400`、`actual=200`、`reject_empty_name` 和手册版本都会影响判断，必须保留。

141 只是这些文本在指定 tokenizer (分词器) 下的计数，不是目标模型线上请求的实测值。真实请求还要计入角色标记、结构化工具字段、其他模态和输出预留，并用目标模型支持的方式估算或查看用量。工具循环每多走一步，下一次调用都要重新组装、重新估算。

## 窗口变长，不等于每条都用得好

窗口变长提高了一次能放进去的信息上限，但不保证模型能同样充分、准确地利用其中每一条。

- Chroma 的 Context Rot 报告在 18 个模型的受控测试中观察到，任务复杂度固定时，性能随输入变长而下降；问题与证据的相似度、干扰项和材料结构都会改变下降幅度。它在一组 Needle-in-a-Haystack 设置的 11 个位置上没有观察到明显的位置差异，也没有解释退化机制。
- Lost in the Middle 在其测试的模型和多文档问答、键值检索任务上发现，相关信息放在长输入中间时，模型利用得比放在首尾更差。

这些结果只覆盖各自测试的模型和任务，但工程含义一致：不要因为放得下就全放。模型内部怎样访问很长的历史，见[DeepSeek 怎样压缩长上下文的注意力状态？](../model/deepseek-compressed-attention.md)；替应用决定哪些消息进入请求的，仍是上下文构造逻辑。

## 超预算时先保留什么

超预算时，只留最近几轮最容易实现，但旧的 `c1` 可能正是判断失败类型的唯一依据。先按当前问题依赖的证据取舍，再按实际词元数检查：

1. 有效的应用指令、调用者范围和本轮必须遵守的约束。
2. 当前问题、尚未完成的步骤，以及影响下一个决定的观察。
3. 当前需要的工具定义和证据。日志很长时，先保留失败测试、预期与实际、退出码和日志 ID；不够再按 ID 读取原日志的相关部分。
4. 删掉重复消息和无关旧回合。确实需要跨轮保留的长背景，可以[压缩成带来源的摘要](#何时压缩正在进行的任务，谁决定保留什么？)。

## 摘要是有损变换

摘要会丢信息，所以它不是权威记录。构建 42 有两个典型例子：

- 把 `c1` 记成“单测步骤失败”，丢了测试名 `reject_empty_name` 和 `400 → 200` 的断言差异。追问“该不该重跑”时，这句摘要区分不了断言失败和网络中断。
- 把“根因待查”写成“校验代码漏判了空字符串”，就把待查假设写成了已知事实。上一章的 `root_cause_status` 正是用来标记根因有没有得到验证的。

所以摘要要带上原始记录的 ID、版本或位置，让下一步能在需要时回到原文。回到原文也不是无条件的：来源已删除或权限变了，重新读取时必须重新校验访问范围。

## 把原件放在上下文之外，需要时再读

已知要用哪条断言，可以直接附上。若得先判断失败类型才知道该读哪份手册，提前附上所有手册会占用窗口。Offload (外置状态) 把原件和定位 ID 留在持久层，本轮只带已知片段或可查询的 ID。

需要细节时，应用或模型可以发起 just-in-time retrieval (按需检索)，多花一次查询，把符合当前授权和版本的结果送入上下文。当前手册怎样建索引、按权限检索并进入上下文，见[怎样从授权文档里找到回答依据？](rag-indexing-and-retrieval.md)。

## 何时压缩正在进行的任务，谁决定保留什么？

设 `run-r42-8` 已读过 `c1`，还在核对手册。完整历史能保住查证细节，但继续追加结果，可能放不下手册和最终答复。此时可以做 compaction (上下文压缩)，例如用附有原件引用的摘要替换较早的历史。摘要要额外生成，漏掉的细节也可能需要回查。

### 给下一次工具往返和模型输出留空间

先把规则放在组装请求的地方。若窗口由输入和输出共享，就用「当前输入 + 预计新增的工具请求与结果 + 下一次模型输出预留」估算下一轮是否放得下。若接口另设输入或输出上限，再分别检查。工具结果可能很长，给带入窗口的内容设置上限，完整输出留在应用侧。

**先定一个规则触发的基线。** 从真实任务记录估计一次工具往返会增加多少词元，据此设置预警线，为继续工作和生成摘要留出空间。超过预警线时，在一批材料读完、工具请求与结果配齐、进度已记下的地方切分。保留最近几组完整往返，把更早的历史换成摘要。实际组装后逐次核对硬上限。还放不下就缩小接下来的读取范围，或保存进度后暂停。

**再判断要不要让模型提议。** 若固定切点经常压掉紧接着要用的证据，或经常压完又取回同一批材料，可以把用量和剩余预算告诉模型，让它提议何时压、合并哪段旧历史。应用仍检查范围是否完整、是否碰到必留内容，并在模型没有及时提议时按同一套预算规则处理。

### 留下任务进度，让精确证据可按 ID 取回

把当前目标、最新用户更正、待办和还没查清的动作结果带到下一轮。下一步就要用的测试名、状态码等精确字段优先直接保留。重复内容或暂时用不到的大段日志可以移出窗口。摘要写明查过什么、还缺什么，由应用从运行记录附上原件 ID 和版本。若只留引用，确认能按它取回所需片段，并把这次查找计入预算。复用摘要里的观察或回查原件时，都按当前权限和适用版本核对。

> [!example] 构建 42 压缩后还能查到断言吗？
> 设窗口为 32K 个词元（K 表示千），当前输入 25K 由指令和任务状态 5K、近期证据 6K、旧历史 14K 组成。给读取手册的工具往返和模型输出各留 4K，压缩触发线就是 `32 − 4 − 4 = 24K`。当前输入若直接加上两项预留，就要 33K。用带引用的 2K 摘要替换旧历史后，输入降到 13K，加上两项预留共 21K。若另一次定向回查日志的请求与结果共占 1K，预计用到 22K，还余 10K。
>
> 假设摘要对 `c1` 只写了“测试失败”和引用 `run-r42-6#c1`。应用按引用取回已完成的 `c1`，把 `reject_empty_name` 预期 `400`、实际 `200` 的证据放回输入。若当前手册仍是 `CI-RETRY-v3`，续跑应认出这是断言失败，按手册先调查，不自动重跑。

~~~mermaid
%%{init: {"theme": "neutral", "themeVariables": {"fontSize": "18px"}, "htmlLabels": false, "flowchart": {"nodeSpacing": 24, "rankSpacing": 20, "padding": 9}}}%%
flowchart LR
    accTitle: 构建 42 压缩后怎样回查日志
    accDescr: 25K 输入压到 13K，按引用核对权限和版本，回填 1K 日志证据。图中词元数只计输入，不含读取手册和输出的预留。
    old["当前输入 25K<br/>旧历史 14K<br/>含 c1"]
    short["压缩后 13K<br/>摘要 2K<br/>附原件引用"]
    log["运行记录<br/>run-r42-6#35;c1"]
    next["补回后 14K<br/>预期 400<br/>实际 200"]
    old -->|"压缩旧历史"| short
    short -->|"核验后回查"| log
    log -->|"补回 1K"| next
~~~

图中只跟踪日志回查。补回 `c1` 后的 14K 加上读取手册和输出的两项预留，才是预计使用的 22K。

### 用同题对照验收能否续跑

先把上例写成回归用例。核对答复是否引用获准使用的 `c1` 和当前手册、是否给出「先调查」的决定，并检查运行记录里没有发起重跑。再测原件权限被撤回、手册已换版等情形。无法取得有效依据时，应指出还缺什么。

上线前，在单独留出的任务上逐题比较已调好的规则基线和候选策略，固定模型、工具、环境、硬预算和评分规则。按模型、任务类型和预算紧张程度看结果。预先定[成功率底线和允许的回退](../evaluation-and-release/holdout-acceptance-and-paired-statistics.md#发布决策：四类条件同时达标)，把越权和误重跑设为硬约束。用[逐题四格比较](agent-memory-design-and-evaluation.md#逐题四格比较：得到多少，失去多少)找出基线通过、候选失败的题，再查必要证据是否保留或找回，有没有重复调用、超限或提前结束。

候选还须达到事先约定的降本或时延目标，才值得替换基线。把摘要、回查、失败和重试计入[每个成功任务的完整成本](agent-memory-design-and-evaluation.md#质量提高了，还要算每个成功任务的完整成本)。端到端尾部时延、腾出的窗口、累计词元和缓存用量各自记录。

回退题用压缩前的同一个检查点来诊断。固定环境、执行模型和剩余动作数，在能装下原历史的诊断窗口分别用原历史、压缩历史续跑。若只有后者答错，加回 `c1` 再测。补回证据能恢复结果，就检查摘要有没有可用引用、回查有没有把证据送入实际请求。证据已经在输入里仍答错，转查模型怎样使用它。具体记录见[答错时沿同一条链找坏掉的一环](claim-verification-and-failure-localization.md#答错时沿同一条链找坏掉的一环)。

> [!info] 实例：NOOA 的规则触发和模型提议（Devoto 等，arXiv v1，2026-11-25）
> 在 NVIDIA 开源的 NOOA 框架中，规则组用到预算的 80% 时压缩，原样保留初始指令和最近 10 个事件。早先读到的关键段落可能只剩摘要。对照组仍由模型写摘要，还让模型查看用量与历史，收到预警和“达到 85% 再考虑压缩”的提示后，可用 `self.events.collapse` 把选中的连续事件换成摘要，并按事件标识取回归档原文。
>
> 在 OfficeQA Pro v2 的 32K 硬输入预算下，GPT-6.1 Sol 的通过率由 21% 升至 56%，相差 35 个百分点。每次按全部 90 题计分，含执行错误，再对重复试验取平均。跨预算汇总，Sol 至少有 19% 的压缩随后发生归档回查。Opus 5.5 在部分紧预算档落后于规则组，MLE-bench Lite 的差异主要出现在最紧预算档。对照测的是触发时机、保留范围、用量提示和回查的合并效果。

> [!info] 实例：编码榜单能说明什么（Artificial Analysis，Coding Agent Index v2.1，2026-11-24）
> 只在默认 harness (运行框架) 上测一个模型，无法看出换框架后的表现。这个榜单让同一模型在多个框架上跑同一组任务。
>
> 在首发的 13 个 harness 中，Codex 搭配 GLM-5.3-Flash 得 28 分，排该模型组第 13，Claude Code 搭配同一模型得 39 分。Codex 搭配 GPT-6 Luna 得 26 分，排该模型组第 1。两组模型都用各自的最高推理档，分数是三个编码任务基准的综合分。
>
> 评测方回放第一轮时，仅引入 Codex 的 `exec_command` 工具定义就有 12/12 次出现短句式推理，Claude Code 的工具定义一组是 0/11 次。这个变化发生在压缩之前，回放测的是首轮推理风格。榜单比较的是模型与 harness 的整套配置。要量出压缩对得分的影响，还需在同一模型、harness 版本、工具和任务下只切换压缩策略。

## 服务端 thread 只改变传输方式

服务端续接用标识和新增消息代替每轮上传旧日志，重建的历史仍计入输入预算，见[传输量和模型输入量的对照算例](../model/prefix-reuse-and-prompt-caching.md#删减输入、续接服务端会话、前缀缓存和%20KV%20缓存各改变什么？)。应用需保留重建所用的消息和配置，在暂存失效或需要剔除旧证据时重新组装请求。

> [!info] 实例：Anthropic Message Threads beta（beta header `message-threads-2026-08-12`，核对于 2026-11-25）
> 服务端短暂保存对话，应用用**上一条响应的 ID** 续接；这个 ID 不是应用运行 ID `run-r42-8`。首次请求以 `thread.type="create"` 提交完整对话、系统指令和工具；之后以 `thread.type="continue"` 和 `previous_message_id` 只提交新增消息，由服务重建对话。续接沿用创建时的 `system` 和 `tools`，请求里不得再传这两个字段；要换工具配置或编辑旧消息，得按规则新建 thread。
>
> thread 在最后一次请求 5 分钟后过期，每次成功存储的响应都重新计时；服务端记录最晚在最后一次使用后 1 小时内删除；SDK thread helper 的副本只在进程内存里。续接返回 404 时，应用要用自己保存的消息重新提交完整对话。工具是否执行仍由应用按当前授权判断。

## 子 worker 只拿到交接给它的内容

在主循环里查 `c1` 再读手册，后一步可以直接用刚读到的断言。并行检查互不依赖的长日志时，可以把每份交给独立的 worker (工作者)，由应用限定它能读的材料，避免把所有日志堆进同一个窗口。主流程仍负责汇总和核验原文，代价是多发调用、交接信息，也可能要追回摘要漏掉的细节。交接写明：

- 目标；
- 输入证据及其来源；
- 权限范围；
- 输出格式；
- 已知的不确定项。

worker 交回的结论，主流程要对照原证据自己判断，而不是直接采信。如果各个子任务都依赖同一批近期状态，先比较“一个主循环按需加载工具或技能”和“新建独立上下文”在质量、成本和时延上的差别，再决定要不要拆。拆分的判断标准见[多阶段 AI 任务该按什么结构组织，怎样知道它在原地打转？](../actions/multi-stage-orchestration.md)。

## 六类状态由谁持有

到这里可以把散落的“状态”放在一起看。它们由不同的持有者保存，解决不同的问题：

| 数据 | 由谁持有 | 后续推理怎样使用 |
|---|---|---|
| 本次组装的消息与工具配置 | 本次请求；应用也可保存重建请求所需的消息、配置和版本 | 这是应用提交的输入；服务端会话可能补回更多历史。 |
| 工具请求及观察结果 | 应用运行记录 | `run-r42-6#c1` 连接旧运行中的调用和结果；新运行引用结果，不重做调用。 |
| 日志原文、文档和授权记录 | 日志库、文档库或业务存储 | 按权限查询；模型没看到的内容，不能假定它用过。 |
| 模型参数 | 已部署的模型 | 训练时更新；一次推理的上下文变化不会改动权重。 |
| KV cache (键值缓存) | 推理执行过程 | 生成时复用先前 token 的键和值，只服务于本次计算。 |
| Prompt cache (提示缓存) | 支持它的推理服务 | 按提供方的条件复用相同前缀的计算；不保存用户会话，也不验证答案。 |

一句话概括：应用状态记录发生过什么；输入上下文决定本轮模型看见什么；模型参数编码训练得到的行为；缓存只减少重复计算。参数与运行时状态的区别见[模型怎样把提示词算成下一个词元？](../model/next-token-computation.md)，两种缓存的命中条件和计费见[重复的前缀怎样在引擎里复用，又怎样体现在 API 账单上？](../model/prefix-reuse-and-prompt-caching.md)。

> [!warning] 压缩和缓存都不替你保存事实
> 摘要、服务端 thread、各种缓存和模型参数都不能代替权威任务记录。影响权限、操作是否已经发生、文档版本或重试是否安全的事实，必须留在应用可查询的状态里；每次取回后再验证当前授权。

## 长任务的短状态，以及重置时不能清掉的东西

压缩后继续调查时，可用[保留的进度和证据引用](#留下任务进度，让精确证据可按%20ID%20取回)接上。对构建 42，可以留下这条记录。

> 旧运行 `run-r42-6#c1` 观察到断言失败（预期 400、实际 200）；按 `CI-RETRY-v3` 已判断应先调查、不自动重跑；调查待进行。

本例既没有再查重跑状态，也没有执行重试。如果反复读取既没带来新的、有权使用的观察，也没让任务完成新的阶段，就把这一轮记为无进展；先查明缺什么证据，再考虑调整上下文。无进展怎样按可核对的状态变化计数，见[多阶段 AI 任务该按什么结构组织，怎样知道它在原地打转？](../actions/multi-stage-orchestration.md)。

保留还是重置，由任务决定：

- **继续调查构建 42**：保留 `c1`、已确认的断言、当前手册版本和待查步骤；原始日志留在运行记录里。
- **重新开始探索，或在不同任务间复用经验**：把结果和来源存到上下文之外、标上版本，在新任务里重新检验。

无论哪种，清空搜索状态都不能顺带清掉权限、任务契约，或尚未确认结果的外部副作用。

> [!info]- 研究案例：重置与跨任务复用
> - **Manus。** 统一格式追加历史有利于保持缓存前缀，但产品团队观察到批量审阅 20 份简历时，agent 会模仿相似历史里的动作，有时偏离当前任务。团队尝试给序列化加少量结构化变化，文章未报告同题量化对照。
> - **从最佳候选重启。** 搜索停滞时，可以从当前最佳候选重开会话，代价是丢掉失败尝试的细节，见[清空与保留搜索状态的对照](../evaluation-and-release/automated-improvement-research.md#搜索停滞时重启)。
> - **GitSwarm。** 独立尝试用共享分支仓库接力，Git `parent` 记录起始版本，`informed_by=` 声明参考过的产物，见[复用记录的三种口径](../evaluation-and-release/automated-improvement-research.md#复用记录的三种口径)。
> - **Harness²。** 每题从基础框架起步，另为负责提案的框架积累组件与经验，见[改进整个脚手架](../evaluation-and-release/automated-improvement-research.md#改进整个脚手架)。
>
> 保存并重读一条经验，不证明它改善了新任务；要按相同验收条件对照。这些研究的证据强度对比见[研究里的自动改进方法，哪些证据能借到工程里？](../evaluation-and-release/automated-improvement-research.md)。

## 跨运行的信息：范围、写入、读取、更新、遗忘

“本轮用中文”随本轮消息保存就够了。如果开发者 `user-42` 在 `run-r42-8` 里说“以后摘要默认用中文”，回填整段旧会话也可能带进已撤权的日志。把偏好独立存成一条带来源的记录，就能按各自的 owner (持有者) 和 scope (范围) 管理偏好、任务证据和规则，并分别处理更新与失效。

| 范围 | 可读记录 | 状态与读取条件 |
|---|---|---|
| 用户偏好 | `user-42：以后摘要默认用中文`，来源是用户在 `run-r42-8` 中的明确要求 | 已确认；本例设 30 天后过期；只供认证后的 `user-42` 使用。 |
| 单次任务证据 | `run-r42-6：c1 显示 build 42 的 reject_empty_name 预期 400、实际 200` | 只属于旧运行。新运行按当前授权引用时，要标成历史证据，不当作当前观察。 |
| 公开规则 | `fixture-publisher：CI-RETRY-v3@fixture-r1`（`@fixture-r1` 标出发布修订） | 只在应用的保留和授权策略允许跨运行保存时共享；读取时核对来源当前版本、状态和适用范围。 |

旧运行 ID 不能当成新任务的身份。这些记录写入后，还会被读取、更新和失效：

| 操作 | 记录怎样变化 |
|---|---|
| 写入 | 只有用户明确要求以后沿用“中文摘要”时才存偏好；只要求本轮用中文，不写长期记录。公开来源是否跨运行保存，按应用既定的保留和授权策略。 |
| 按范围读取 | 先认证调用者，再查其偏好；按权限引用旧运行的 `c1`；取当前可读的手册。每条结果都核对状态、到期条件、当前授权和来源版本。 |
| 纠正或更新 | 用户改为“原文保留英文，只把结论摘要写中文”时，用这次确认更新偏好版本，并让旧值及其缓存、派生摘要停止命中。来源发布新版本时，先标旧版本过期，再按当前授权取新版本。 |
| 失效或遗忘 | 记录到期或所有者撤回时，先把主记录标为失效或删除并阻止读取，再处置索引、缓存、摘要和可恢复检查点里的副本。如果只是某个调用者失去访问权，就禁止该范围读取、清理或隔离该范围的派生副本，不删除其他合法使用者共用的原记录。删除审计只保留必要且不含原文的信息。 |

不同 owner 的记录互不连带。删除用户偏好，不会删掉某次运行里已经发生的外部操作记录，也不会删掉发布者自己的规则；发布者撤回规则，也不应删除用户偏好。

> [!info] 实例：LangGraph 的存储原语不替应用划分范围（LangGraph Python 1.2.20，文档检查于 2026-11-12）
> checkpointer (检查点记录器) 按 `thread_id` 保存图状态，够同一线程内续跑。新线程要读同一用户的偏好，可另用 Store 按 namespace (命名空间) 跨线程读写，免去逐个复制。命名空间怎样对应用户，何时允许读取或清理副本，由应用决定。

什么时候值得把历史进一步加工成偏好摘要、事实索引或过程经验，并与认真调过的原文检索比较得失和成本，见[什么时候值得把历史加工成 Agent 记忆？](agent-memory-design-and-evaluation.md)。

## 过期版本的事故：旧手册还在缓存里

能按 ID 快速取回现行规则时，可以每次读原件。频繁读取同一规则时，缓存可以省去反复取正文的开销，但内容会过期。假设缓存命中已撤回的 `CI-RETRY-v2@fixture-r0`，写着“任何失败都可重试一次”。拿它直接回答，就可能把构建 42 的断言失败判成可自动重试，得出与 v3 相反的结论。

可以沿用缓存，读取时多核对一次授权和版本：

1. `run-r42-8` 取出缓存条目，看它带的版本 `v2@fixture-r0`。
2. 向获准的发布方查询当前版本 ID，或使用可信的同步元数据。本例中 `fixture-publisher` 报告当前版本为 `v3@fixture-r1`。
3. 版本不一致，拒绝旧命中，重新读取 v3 原文再回答。
4. 如果当前版本或授权状态无法核实，就把规则记为未知，不依据可能过期的条目决定是否重跑。

向量检索的相似度只说明文本像，不能证明来源仍然有效。v2 和 v3 讲的是同一件事，相似度可能都很高。

把某次处理方式提升成共享经验，也要由有权的来源确认适用范围，并用独立样本验证；一次运行成功、或者模型“记住了”规则，都不足以推广。验证方法见[候选 B 比 A 好，是真改善还是抽样波动？](../evaluation-and-release/holdout-acceptance-and-paired-statistics.md)。

## 手册证据从哪里来

本章给每次调用划了边界：应用持有身份和事实来源，按预算和依赖组装模型能看到的内容；摘要、服务端 thread 和缓存都只是辅助，权威状态留在应用里，读取时核对授权和版本。

本章里“检索当前手册”只是一句话带过。手册怎样分块、授权、更新、排序并进入上下文，由[怎样从授权文档里找到回答依据？](rag-indexing-and-retrieval.md)从这里接手：已知 `c1`，新任务要取得当前手册的依据。各家编码 agent 怎样压缩和恢复会话、为什么恢复后仍要按本章的规则重建输入，见支线[Claude Code、Codex、Devin 和 Cursor 怎样恢复同一条任务事实？](coding-agent-task-recovery.md)。

> [!info]- 来源
> 构建 42、`run-r42-6`、`run-r42-8`、`CI-RETRY-v2/v3`、`user-42` 与 `fixture-publisher` 均为合成教学数据。
>
> - **token 演算**（“按 tokenizer 算一遍预算”，预算 145、合计 141、加无关历史后 151）：OpenAI [`tiktoken` 0.12.0 源码与 `cl100k_base` 编码](https://github.com/openai/tiktoken/tree/0.12.0)，对表中原始文本逐段计数，2026-11-26 复算一致；该 tokenizer 不等于所有模型的线上请求序列化。
> - **上下文工程与提示工程的边界、按需维护信息**（“上下文工程管的是‘这一轮看什么’”“把原件放在上下文之外”）：Anthropic，[Effective context engineering for AI agents](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents)，2025-09-29，§§1–4；是组织的工程经验，不是通用实验结论。
> - **运行中压缩的两种策略、归档回查及各模型和任务的结果**（“何时压缩正在进行的任务，谁决定保留什么？”）。Devoto et al.，arXiv v1，2026-11-25，§§2–6、8，图 3–4 的任务对照、图 6 的归档回查计量。源码 commit `545de83` 将摘要正文与 `children_tags`、回查提示分别保存。[Letting Models Manage Their Own Context: Where We Stand](https://arxiv.org/html/2611.34147v1)、[NOOA `event_manager.py`](https://github.com/NVIDIA-NeMo/labs-OO-Agents/blob/545de8353f952e2ca11bec0610daafe980d8e151/src/nooa/runtime/event_manager.py#L755-L769)
> - **工具请求和结果配齐后再选切点、在同一检查点验收续跑**（“何时压缩正在进行的任务，谁决定保留什么？”）：Anthropic，[Compaction that keeps recent turns](https://platform.claude.com/docs/en/build-with-claude/compaction-keep-recent-turns)，2026-12-01 核对，“Choose which turns to keep”；Chen et al.，[CompAct-Bench](https://arxiv.org/html/2611.25673v1)，arXiv v1，§2.2、图 1，固定检查点环境、执行者与剩余动作数。把原历史和补回证据作为诊断对照是本节的工程用法。
> - **模型与 harness 配对得分，首轮工具定义回放**（编码榜单实例）：Artificial Analysis，Coding Agent Index v2.1，[2026-11-24 首发排名图](https://x.com/ArtificialAnlys/status/2125069731103453556)、[官方分数表](https://artificialanalysis.ai/agents/coding-agents/comparisons/claude-code-vs-codex#models)、[评分方法的 Harness Comparisons](https://artificialanalysis.ai/methodology/coding-agents-benchmarking#harness-comparisons)及[同日首轮回放](https://x.com/ArtificialAnlys/status/2125069743229125092)。
> - **长输入的位置效应**（“窗口变长，不等于每条都用得好”）：Liu et al.，[Lost in the Middle: How Language Models Use Long Contexts](https://arxiv.org/abs/2307.03172v3)，TACL 2024 / arXiv v3，§§3–4；限于研究中的模型与多文档/键值任务。
> - **输入长度、相似度、干扰项和材料结构的影响**（同上节）：Hong et al.，[Context Rot: How Increasing Input Tokens Impacts LLM Performance](https://www.trychroma.com/research/context-rot)，Chroma technical report，2025-07-14，核对于 2026-11-25；测试 18 个模型，固定任务复杂度改变上下文长度，未识别退化机制。
> - **Message Threads 的续接字段、配置继承与状态期限**（“服务端 thread 只改变传输方式”实例）：Anthropic，[Message threads](https://platform.claude.com/docs/en/build-with-claude/message-threads)，beta header `message-threads-2026-08-12`，核对于 2026-11-25，How message threads work / What to send on each request。
> - **按需加载能力与独立 worker 的比较**（“子 worker 只拿到交接给它的内容”）：Claude Platform，[Building agents: When to fold subagents into your main agent loop](https://claude.com/resources/articles/building-agents-when-to-fold-subagents-into-your-main-agent-loop)，2026-10-22；数据来自若干企业部署，适用于其比较过的工作流。
> - **稳定前缀、追加式历史与重复动作的观察**（重置研究案例中的 Manus 条目）：Manus，[Context Engineering for AI Agents: Lessons from Building Manus](https://www.manus.im/blog/Context-Engineering-for-AI-Agents-Lessons-from-Building-Manus)，2025-07-18；来自 Manus 自有 agent。
> - **开放式搜索重置**（重置研究案例）：Tan et al.，[Scaling Discovery Requires Forgetting](https://arxiv.org/abs/2610.20563v1)，arXiv v1，2026-10-14，§§3–4、Appendix B、§6。
> - **跨 episode 的共享产物与语义依赖**（重置研究案例）：Shah et al.，[GitSwarm: Decentralized Compounding Inference](https://arxiv.org/html/2610.04862v1)，arXiv v1，2026-10-04，§§2.2、3.3–3.4、4；`parent` 与 `informed_by=` 按论文定义理解。
> - **任务级与 harness 级经验积累**（重置研究案例）：Xu et al.，[Harness²: Recursive Agent Harnessing for an Open World](https://arxiv.org/html/2610.14224v1)，arXiv v1，2026-10-09，§2.3。
> - **thread 检查点与跨 thread Store 的边界**（“跨运行的信息”中的 LangGraph 实例）：LangGraph Python [1.2.20](https://pypi.org/project/langgraph/1.2.20/)；文档检查于 2026-11-12：[Persistence](https://docs.langchain.com/oss/python/langgraph/persistence) 的 Checkpointer vs. store 与 thread ID scope，[Stores](https://docs.langchain.com/oss/python/langgraph/stores) 的 Basic usage / Namespace design / Base contract，[Memory](https://docs.langchain.com/oss/python/langgraph/add-memory) 的 short-term / long-term memory。
