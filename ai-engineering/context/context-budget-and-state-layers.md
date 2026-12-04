# 每次调用的上下文预算该怎样分配，哪些状态必须留在应用里？

[提示词一章](model-input-and-prompt-contract.md)用 `c1` 的日志写成了构建 42 的报告。开发者接着问该不该重跑，应用要从旧运行 `run-r42-6` 取回本次还用得上的日志，再取得现行手册。历史越积越多，整段重传既占窗口，也容易把无关材料带进来。本章沿这次追问讲怎样挑选输入，以及哪些原件和状态要由应用保留，供下一轮回查。

## 上下文工程管的是“这一轮看什么”

context (上下文) 是模型一次调用实际收到的输入。聊天文本、提供给模型的工具说明、图片和服务端按会话标识补回的历史，都可能出现在里面。应用另有运行记录，用它查证曾经发生的事，再挑一部分送入模型。

[prompt engineering (提示工程)](model-input-and-prompt-contract.md) 先约定模型怎样作答。短对话可以每轮附上完整的可用历史，多几轮工具调用之后，别的构建的日志就可能挤掉本轮需要的手册。context engineering (上下文工程) 沿用提示里定好的任务和证据要求，每轮按需选材料，并留下原件的回查位置。

## 追问来了：新运行怎样引用旧的工具结果

开发者问：“按当前 CI 手册，这个构建该重跑吗？”应用为此创建新运行 `run-r42-8`。

只带回上次的报告，模型能看到失败概况，仍缺判断能否重跑的规则。应用按当前调用者的权限，从旧运行取回 `c1` 的记录，确认它属于构建 42，并保留测试 `reject_empty_name` 预期 `400`、实际 `200` 的观察。下文用 `run-r42-6#c1` 表示旧运行里的这次调用。

接着应用检索现行手册 `CI-RETRY-v3`。图中的完整标识 `CI-RETRY-v3@fixture-r1` 带有发布修订号。条文规定只对 worker (工作节点) 或网络中断自动重跑。断言失败须先调查，不能自动重跑。

于是这次请求带上应用指令、当前问题、带来源的历史观察和现行手册段落。复用 `c1` 时，可以任选一种接口支持的写法。

- 写成一条**具名观察**，注明它来自构建 42 的旧运行 `run-r42-6#c1`；
- 如果所用接口允许在新输入里保留历史的工具调用与结果配对，也可以按那种格式放入。

两种写法都把已发生的观察交给模型。要是新请求还允许模型继续查日志，再根据任务和权限决定是否附 `read_build_log` 的工具说明。单凭这份历史观察和手册就能判断能否自动重跑。

![应用从持久记录中核验调用者、来源与版本，再组成新运行 run-r42-8 的输入；没传给模型的日志和旧对话仍留在应用侧。](resources/context-source-selection.svg)

图左是应用能按权限回查的记录。顺着箭头看右边，旧调用只带入有关构建 42 的观察，新查到的手册带入现行条文。完整日志和其他对话留在应用侧，后面需要时可按 ID 查询。

有了这份输入，就能把两项证据接起来。`c1` 记录的是断言失败，按 `CI-RETRY-v3` 应先调查，不能自动重跑。调查后能否人工重跑，手册没有规定，需另查适用规则。这样一份材料进入模型前，还要先确认装得下。

## 按 tokenizer 算一遍预算

上下文按 token (词元) 计量。用目标 tokenizer (分词器) 算每段的长度，再在预算内挑选能回答问题的材料。

> [!example] 为构建 42 的追问分配 145 个 token
> 假设这些文本合计最多能占 145 个 token。用 `tiktoken 0.12.0` 的 `cl100k_base` 对表里的英文逐行计数。旧的 `c1` 拆成请求和结果两行。为了看清还允许继续查日志时会占多少空间，表里另列了一行可选的工具说明。
>
> | 输入片段 | token 数 |
> |---|---:|
> | 应用指令：`Use only supplied build evidence. Report observed failures separately from causes. Do not infer an unobserved root cause.` | 23 |
> | 用户问题：`According to the current CI guide, should build 42 be retried?` | 15 |
> | 可选的只读工具说明：`read_build_log(build_id: integer) -> {step, test, expected, actual, exit_status}` | 21 |
> | 权威运行记录中的请求：`tool_call(id="c1", name="read_build_log", arguments={"build_id":42})` | 20 |
> | 该请求绑定的结果：`tool_result(id="c1", step="unit-tests", test="reject_empty_name", expected="HTTP 400", actual="HTTP 200", exit_status=1)` | 35 |
> | 当前手册证据：`CI retry policy, v3: Automatically retry only worker or network interruptions. A test assertion failure requires investigation and is not automatically retried.` | 28 |
> | 合计（含可选工具说明） | **142** |
>
> 只回答该不该自动重跑时，省去工具说明，必需材料共 `142 − 21 = 121` 个 token。若本轮还要保留工具，再附无关的旧对话 `Earlier conversation about a different build, already resolved.` 就会多占 10 个，合计 152，超出 7 个。优先排除旧对话，保留能区分断言失败和中断的观察，以及手册版本。

表中只算这些示例文本。真实请求还要计入角色标记、结构化工具字段和其他模态，给输出留空间，并用目标模型支持的方式估算或查看用量。每多一次工具往返，就重新估算下一轮完整输入。

## 窗口变长，不等于每条都用得好

即使窗口装得下别的构建日志，也要先问它能帮模型做哪个判断。输入中有很多无关材料时，模型仍可能漏用 `c1`。评估时，可以固定同一个问题和关键证据，只改变额外输入的数量或安排，观察是否更容易漏用证据。

> [!info]- 研究实例：输入长度和证据位置
> Chroma 的 Context Rot 报告在 18 个模型的受控测试中观察到，任务复杂度固定时，性能随输入变长而下降。问题与证据的相似度、干扰项和材料结构都会改变下降幅度。它在一组把目标信息藏进长输入的测试中比较了 11 个位置，未观察到明显的位置差异，也未解释退化机制。
>
> Lost in the Middle 在所测模型的多文档问答和键值检索中观察到，证据放在长输入中间时更容易漏用。两项研究的设置不同，应用要在自己的任务上核对输入长度和材料摆放。

模型内部怎样访问很长的输入，可参看[DeepSeek 怎样压缩长上下文的注意力状态？](../model/deepseek-compressed-attention.md)。应用还要根据当前任务选择材料。

## 超预算时先保留什么

超预算时，只留最近几轮最容易实现，但旧的 `c1` 可能正是判断失败类型的唯一依据。先按当前问题依赖的证据取舍，再按实际词元数检查：

1. 先留应用指令、当前问题、影响本轮的约束和还没完成的步骤。应用在选材和执行时仍按调用者权限检查。
2. 按下一步判断留观察、规则和确实需要的工具。判断构建 42 能否重跑，要分得出断言失败和中断，因此保留测试名、预期与实际、日志 ID 和适用手册。其他细节可按 ID 回查。
3. 去掉重复消息和无关旧回合。仍需跨轮使用的长背景，可以[压缩成带来源的摘要](#何时压缩正在进行的任务，谁决定保留什么？)。

## 摘要是有损变换

摘要会丢信息，所以它不是权威记录。构建 42 有两个典型例子：

- 把 `c1` 记成“单测步骤失败”，丢了测试名 `reject_empty_name` 和 `400 → 200` 的断言差异。追问“该不该重跑”时，这句摘要区分不了断言失败和网络中断。
- 把“根因待查”写成“校验代码漏判了空字符串”，就把待查假设写成了已知事实。上一章的 `root_cause_status` 正是用来标记根因有没有得到验证的。

所以摘要要带上原始记录的 ID、版本或位置，让下一步能在需要时回到原文。回到原文也不是无条件的：来源已删除或权限变了，重新读取时必须重新校验访问范围。

## 把原件放在上下文之外，需要时再读

已知要用哪条断言，可以直接附上。若得先判断失败类型才知道该读哪份手册，提前附上所有手册会占用窗口。offload (外置) 把原件留在应用的持久存储，本轮先带已知片段或可查询的 ID。

需要细节时，应用或模型可以发起 just-in-time retrieval (按需检索)，多花一次查询，把符合当前授权和版本的结果送入上下文。当前手册怎样建索引、按权限检索并进入上下文，见[怎样从授权文档里找到回答依据？](rag-indexing-and-retrieval.md)。

## 何时压缩正在进行的任务，谁决定保留什么？

把 `run-r42-8` 拨回到发起手册查询之前。假设应用已经读到 `c1`，中途又积累了其他工具往返，直接追加手册可能挤掉最终答复的空间。可以做 compaction (上下文压缩)，例如把较早的历史换成附有原件引用的摘要。摘要要额外生成，下一步用到漏掉的细节还要回查。

### 给下一次工具往返和模型输出留空间

先把规则放在组装请求的地方。若窗口由输入和输出共享，就用「当前输入 + 预计新增的工具请求与结果 + 下一次模型输出预留」估算下一轮是否放得下。若接口另设输入或输出上限，再分别检查。工具结果可能很长，给带入窗口的内容设置上限，完整输出留在应用侧。

**先定一个规则触发的基线。** 从真实任务记录估计一次工具往返会增加多少词元，据此设置预警线，为继续工作和生成摘要留出空间。超过预警线时，在一批材料读完、工具请求与结果配齐、进度已记下的地方切分。保留最近几组完整往返，把更早的历史换成摘要。实际组装后逐次核对硬上限。还放不下就缩小接下来的读取范围，或保存进度后暂停。

**再判断要不要让模型提议。** 若固定切点经常压掉紧接着要用的证据，或经常压完又取回同一批材料，可以把用量和剩余预算告诉模型，让它提议何时压、合并哪段旧历史。应用仍检查范围是否完整、是否碰到必留内容，并在模型没有及时提议时按同一套预算规则处理。

### 留下任务进度，让精确证据可按 ID 取回

把当前目标、最新用户更正、待办和还没查清的动作结果带到下一轮。下一步就要用的测试名、状态码等精确字段优先直接保留。重复内容或暂时用不到的大段日志可以移出窗口。摘要写明查过什么、还缺什么，由应用从运行记录附上原件 ID 和版本。若只留引用，确认能按它取回所需片段，并把这次查找计入预算。复用摘要里的观察或回查原件时，都按当前权限和适用版本核对。

> [!example] 构建 42 压缩后还能查到断言吗？
> 前面的 145 个词元只用来比较短片段。这里换成累积了多轮历史的例子，窗口为 32K 个词元（K 表示千）。当前输入 25K 由指令和任务状态 5K、近期证据 6K、旧历史 14K 组成。给读取手册的工具请求及结果和模型输出各留 4K，输入的触发线就是 `32 − 4 − 4 = 24K`。当前直接追加会用到 33K。把 14K 的旧历史换成带引用的 2K 摘要，输入降到 `25 − 14 + 2 = 13K`，连预留共 21K。若再回查日志，且请求与结果占用 1K，输入变为 14K，预计用到 22K，还余 10K。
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

候选还须达到事先约定的降本或时延目标，才值得替换基线。上例的 10K 是这一轮填入预计材料后剩下的空间。任务成本要另算每次摘要、回查、失败和重试，按[每个成功任务的完整成本](agent-memory-design-and-evaluation.md#质量提高了，还要算每个成功任务的完整成本)比较。端到端尾部时延、剩余窗口、累计词元和缓存用量各自记录。

回退题用压缩前的同一个检查点来诊断。固定环境、执行模型和剩余动作数，在能装下原历史的诊断窗口分别用原历史、压缩历史续跑。若只有后者答错，加回 `c1` 再测。补回证据能恢复结果，就检查摘要有没有可用引用、回查有没有把证据送入实际请求。证据已经在输入里仍答错，转查模型怎样使用它。具体记录见[答错时沿同一条链找坏掉的一环](claim-verification-and-failure-localization.md#答错时沿同一条链找坏掉的一环)。

> [!info]- 实例：NOOA 的规则触发和模型提议（Devoto 等，arXiv v1，2026-11-25）
> 在 NVIDIA 开源的 NOOA 框架中，规则组用到预算的 80% 时压缩，原样保留初始指令和最近 10 个事件。早先读到的关键段落可能只剩摘要。对照组仍由模型写摘要，还让模型查看用量与历史，收到预警和“达到 85% 再考虑压缩”的提示后，可用 `self.events.collapse` 把选中的连续事件换成摘要，并按事件标识取回归档原文。
>
> 在 OfficeQA Pro v2 的 32K 硬输入预算下，GPT-6.1 Sol 的通过率由 21% 升至 56%，相差 35 个百分点。每次按全部 90 题计分，含执行错误，再对重复试验取平均。跨预算汇总，Sol 至少有 19% 的压缩随后发生归档回查。Opus 5.5 在部分紧预算档落后于规则组，MLE-bench Lite 的差异主要出现在最紧预算档。对照测的是触发时机、保留范围、用量提示和回查的合并效果。

> [!info]- 实例：Freehand 直接编辑工作上下文（arXiv v1，2026-12-01）
> NOOA 用摘要替换一段历史事件。若旧工具输出只剩一两行有用，比如 `c1` 的断言，模型也可以只修剪那条输出。Freehand 把下一轮要用的消息历史写到 `transcript.json`，让模型直接编辑。每轮反馈当前输入词元数、累计用量和费用。harness 把当轮的工具结果附到编辑后的历史上，遇到无效编辑则回退。证据原件和授权仍按[应用侧的记录规则](#六类状态由谁持有)保存。
>
> 论文在同一循环内撤去历史编辑和用量反馈，改为达到 90% 窗口时自动压缩，并加回看图工具。GPT-6-astra 在 Agents’ Last Exam 上的单题平均推理费由 1.92 增至 2.28 美元，得分差的 90% 置信区间为 −2.0 至 +2.6 个百分点，落在等效检验的 ±3 个百分点内。费用变化对应整组改动。怎样在生产任务里做对照，见[运行预设的验收](../actions/coding-agent-harness.md#用四格实验决定是否上线)。

> [!info]- 实例：编码榜单能说明什么（Artificial Analysis，Coding Agent Index v2.1，2026-11-24）
> 只在默认 agent harness (智能体运行框架) 上测一个模型，无法看出换框架后的表现。这个榜单让同一模型在多个 harness 上跑同一组任务。
>
> 在首发的 13 个 harness 中，Codex 搭配 GLM-5.3-Flash 得 28 分，排该模型组第 13，Claude Code 搭配同一模型得 39 分。Codex 搭配 GPT-6 Luna 得 26 分，排该模型组第 1。两组模型都用各自的最高推理档，分数是三个编码任务基准的综合分。
>
> 评测方回放第一轮时，仅引入 Codex 的 `exec_command` 工具定义就有 12/12 次出现短句式推理，Claude Code 的工具定义一组是 0/11 次。这个变化发生在压缩之前，回放测的是首轮推理风格。榜单比较的是模型与 harness 的整套配置。要量出压缩对得分的影响，还需在同一模型、harness 版本、工具和任务下只切换压缩策略。

## 服务端 thread 只改变传输方式

前面压缩的是模型收到的历史。若仍想让模型看同一份历史，又希望少传数据，可以使用服务端 thread (会话线程)。应用传入续接标识和新增消息，由服务端补回对应的历史，重建后的输入仍计入窗口。应用保存重建所需的消息和配置，暂存失效或需要剔除旧证据时重新组装。传输量和模型输入量的差异可对照[算例](../model/prefix-reuse-and-prompt-caching.md#删减输入、续接服务端会话、前缀缓存和%20KV%20缓存各改变什么？)。

> [!info] 实例：Anthropic Message Threads beta（beta header `message-threads-2026-08-12`，核对于 2026-11-25）
> 服务端短暂保存对话，应用用**上一条响应的 ID** 续接；这个 ID 不是应用运行 ID `run-r42-8`。首次请求以 `thread.type="create"` 提交完整对话、系统指令和工具；之后以 `thread.type="continue"` 和 `previous_message_id` 只提交新增消息，由服务重建对话。续接沿用创建时的 `system` 和 `tools`，请求里不得再传这两个字段；要换工具配置或编辑旧消息，得按规则新建 thread。
>
> thread 在最后一次请求 5 分钟后过期，每次成功存储的响应都重新计时；服务端记录最晚在最后一次使用后 1 小时内删除；SDK thread helper 的副本只在进程内存里。续接返回 404 时，应用要用自己保存的消息重新提交完整对话。工具是否执行仍由应用按当前授权判断。

## 子 worker 只拿到交接给它的内容

判断构建 42 能否重跑时，日志和手册要在同一个判断里使用，主循环可以依次取回。若任务改为并行检查多份互不依赖的长日志，可以让每个子 agent 用独立窗口，只读分给它的材料。这里的子 worker 是负责分工的 agent，手册里的 worker 是运行构建的节点。主流程仍负责汇总并核验原文，代价是多发调用、传递材料和补查漏掉的细节。交接需要以下内容。

- 目标；
- 输入证据及其来源；
- 权限范围；
- 输出格式；
- 已知的不确定项。

worker 交回的结论，主流程要对照原证据自己判断，而不是直接采信。如果各个子任务都依赖同一批近期状态，先比较“一个主循环按需加载工具或技能”和“新建独立上下文”在质量、成本和时延上的差别，再决定要不要拆。拆分的判断标准见[多阶段 AI 任务该按什么结构组织，怎样知道它在原地打转？](../actions/multi-stage-orchestration.md)。

## 六类状态由谁持有

应用要能回答“刚才发生了什么”，还要知道“下一轮模型能看到什么”。`run-r42-6#c1` 是前一种记录，把其中一段放进请求才会形成后一种状态。模型参数和推理缓存解决的是另一些问题。

| 数据 | 由谁持有 | 后续推理怎样使用 |
|---|---|---|
| 本次组装的消息与工具配置 | 本次请求；应用也可保存重建请求所需的消息、配置和版本 | 这是应用提交的输入；服务端会话可能补回更多历史。 |
| 工具请求及观察结果 | 应用运行记录 | `run-r42-6#c1` 把旧调用、观察和原日志位置关联起来。新运行可查后引用。 |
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

这条记录停在建议阶段。应用可以记录“本次运行未发起重跑”。要判断别处是否已经重跑，得查外部状态。若反复读同一份记录仍无新观察，也没完成新的步骤，先看看具体缺哪项证据。无进展怎样按可核对的状态变化计数，见[多阶段 AI 任务该按什么结构组织，怎样知道它在原地打转？](../actions/multi-stage-orchestration.md)。

保留还是重置，由任务决定：

- **继续调查构建 42**：保留 `c1`、已确认的断言、当前手册版本和待查步骤；原始日志留在运行记录里。
- **重新开始探索，或在不同任务间复用经验**：把结果和来源存到上下文之外、标上版本，在新任务里重新检验。

无论哪种，清空搜索状态都不能顺带清掉权限、任务契约，或尚未确认结果的外部副作用。

> [!info]- 研究案例：重置与跨任务复用
> - **Manus。** 统一格式追加历史有利于保持缓存前缀，但产品团队观察到批量审阅 20 份简历时，agent 会模仿相似历史里的动作，有时偏离当前任务。团队尝试给序列化加少量结构化变化，文章未报告同题量化对照。
> - **从最佳候选重启。** 搜索停滞时，可以从当前最佳候选重开会话，代价是丢掉失败尝试的细节，见[清空与保留搜索状态的对照](../evaluation-and-release/automated-improvement-research.md#搜索停滞时重启)。
> - **GitSwarm。** 独立尝试用共享分支仓库接力，Git `parent` 记录起始版本，`informed_by=` 声明参考过的产物，见[复用记录的三种口径](../evaluation-and-release/automated-improvement-research.md#复用记录的三种口径)。
> - **Harness²。** 每题从基础框架起步，另为负责提案的框架积累组件与经验，见[改进整个 harness](../evaluation-and-release/automated-improvement-research.md#改进整个%20harness)。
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
> checkpointer (检查点保存器) 按 `thread_id` 保存图状态，同一线程可据此续跑。新线程要读同一用户的偏好，可另用 Store 按 namespace (命名空间) 跨线程读写，免去逐个复制。命名空间怎样对应用户，何时允许读取或清理副本，由应用决定。

什么时候值得把历史进一步加工成偏好摘要、事实索引或过程经验，并与认真调过的原文检索比较得失和成本，见[什么时候值得把历史加工成 Agent 记忆？](agent-memory-design-and-evaluation.md)。

## 过期版本的事故：旧手册还在缓存里

能按 ID 快速取回现行规则时，可以每次读原件。反复读取同一份规则时，应用可以缓存手册正文，省去重复查询。这种缓存保存的是内容，条文可能过期。假设命中已撤回的 `CI-RETRY-v2@fixture-r0`，其中写着“任何失败都可重试一次”。直接使用就会把构建 42 判成可自动重跑，与 v3 的结论相反。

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
> - **token 演算**（“按 tokenizer 算一遍预算”）。用 OpenAI [`tiktoken` 0.12.0 和 `cl100k_base`](https://github.com/openai/tiktoken/tree/0.12.0) 对示例文本逐段计数。预算为 145，含工具说明合计 142，加无关历史后为 152。2026-12-03 复算。
> - **上下文工程与提示工程的边界、按需维护信息**（“上下文工程管的是‘这一轮看什么’”“把原件放在上下文之外”）：Anthropic，[Effective context engineering for AI agents](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents)，2025-09-29，§§1–4；是组织的工程经验，不是通用实验结论。
> - **运行中压缩的两种策略、归档回查及各模型和任务的结果**（“何时压缩正在进行的任务，谁决定保留什么？”）。Devoto et al.，arXiv v1，2026-11-25，§§2–6、8，图 3–4 的任务对照、图 6 的归档回查计量。源码 commit `545de83` 将摘要正文与 `children_tags`、回查提示分别保存。[Letting Models Manage Their Own Context: Where We Stand](https://arxiv.org/html/2611.34147v1)、[NOOA `event_manager.py`](https://github.com/NVIDIA-NeMo/labs-OO-Agents/blob/545de8353f952e2ca11bec0610daafe980d8e151/src/nooa/runtime/event_manager.py#L755-L769)
> - **可编辑历史、用量反馈和阈值压缩对照**（“Freehand 直接编辑工作上下文”）。Zeng 等，arXiv v1，2026-12-01，§3、§5.2、附录 B、E 表 6、G.4 表 12。Agents’ Last Exam 的 90% 得分差区间用于等效检验。[Freehand: The Bitter Lesson Comes to Agent Harnesses](https://arxiv.org/html/2612.02442v1)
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
