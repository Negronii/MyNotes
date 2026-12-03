# 模型“调用工具”时实际发生了什么，工具契约该怎样设计？

在[合成的 build 42 诊断案例](./when-the-model-decides.md)中，模型选了 `read_build_log(build_id=42)`。它发出的 tool call (工具调用)是一条待处理的结构化请求，应用还要决定能否执行，然后把结果交回。沿着同一次调用 `c1`，可以看清工具契约该约束哪些内容，以及哪些判断必须由应用完成。

## 一次请求怎样变成下一轮的观察

只需读一份日志时，应用可以先读再请模型解释。若要由模型决定查哪份材料，从回答里匹配动词和编号，会把“查 42”和“还需要查 42 吗？”当成同一个动作。工具调用用独立条目标明动作名和参数，应用核验后执行。模型若还要依据结果继续判断，就需要应用回传结果并再发一次模型请求。

用户问“build 42 为什么失败？”第一次模型输入带有问题和只读工具 `read_build_log` 的定义。模型答复里有工具请求 `c1`，工具名是 `read_build_log`，参数是整数 `42`。图中回到模型的箭头表示应用再次组装输入并发起请求。

~~~mermaid
%%{init: {"flowchart": {"wrappingWidth": 320}}}%%
flowchart TD
    A["应用组装第一次模型输入<br/>用户问题和本轮工具"] --> B[模型生成下一步]
    B --> C{{"输出里有待处理的工具请求？"}}
    C -->|没有| G[应用按运行状态与策略处理答复]
    C -->|有 c1| D[解析工具名和参数]
    D --> E{{"解析成功、工具本轮可用、<br/>参数合规？"}}
    E -->|否| X[形成可识别的失败结果]
    E -->|是| F[runtime 核对调用者与目标资源]
    F -->|拒绝| X
    F -->|允许| H["执行 read_build_log<br/>得到日志或读失败"]
    H --> I["用原调用 ID 保存结果<br/>c1 对应日志或失败原因"]
    X --> I
    I --> J[应用准备下一次模型输入]
    J --> B
~~~

如果模型同时说“我先查日志”，应用仍需处理 `c1`。读取成功后，应用拿到测试 `reject_empty_name` 的预期 HTTP `400`、实际 `200`，以及 `unit-tests` 步骤退出状态 `1`。第二次模型输入同时保留 `c1` 的调用与对应结果，模型这时才有材料解释构建失败。读取失败时，同一位置交回失败原因，模型就知道哪里还缺证据。

## 请求和结果靠调用 ID 配对

模型 API 的响应给每条工具请求一个调用 ID。应用按 ID 回传结果。假如同一次响应还提出另一个读取请求，后者即使先完成，它的结果也得配给自己的 ID。`c1` 执行失败时，应用用 `c1` 回传失败条目，结束这次调用；如果还在等待审批，就先保留为待处理。后续模型再次发出同名、同参的请求，也会对应另一次调用。

用户看过答复后再问“按当前手册该不该重跑”，是新的用户轮次。前面的 `c1` 若已结束，可以作为注明来源的历史证据纳入新输入，仍需按当前权限筛选。怎样选取历史材料与工具，见[每次调用的上下文预算该怎样分配](../context/context-budget-and-state-layers.md)。

调用 ID 只配对这一次**工具**请求和结果。应用用运行 ID 找整次任务，用外部操作键查业务写入，见[一次 AI 运行断线或崩溃后，凭什么恢复？](../runs/run-identity-and-authoritative-state.md)。

应用可自行保存和回传请求与结果。服务端若保留了上次响应，也可以引用它来续接 `c1`，少传一遍历史条目，但能否续接取决于服务端的保留设置。

> [!info] 实例：OpenAI Responses API 的条目形状（核对于 2026-11-12）
> 模型用 `function_call` 条目提出请求，应用用 `function_call_output` 条目返回结果，两者靠同一个 `call_id` 配对。响应的 `output` 是条目数组，文本和多个 `function_call` 可以同时出现。
>
> ~~~json
> {"type": "function_call", "call_id": "c1", "name": "read_build_log", "arguments": "{\"build_id\":42}"}
> ~~~
>
> ~~~json
> {"type": "function_call_output", "call_id": "c1", "output": "{\"status\":\"ok\",\"build_id\":42,\"step\":\"unit-tests\",\"failed_test\":\"reject_empty_name\",\"expected\":\"HTTP 400\",\"actual\":\"HTTP 200\",\"exit_status\":1}"}
> ~~~
>
> `output` 这里是序列化的字符串，也可以是文本、图像或文件内容块组成的数组；`status`、`build_id` 等字段是本例应用自定的结果格式，不是 API 规定的。处理完 `c1` 后，应用发起下一次请求，把 `function_call_output` 放进 `input`。续接上下文有两种做法：用 `previous_response_id` 引用上一次响应，或手动传回必要的条目和工具结果。`previous_response_id` 不继承上一次请求的 `instructions`，常驻指令要每次重新提供；手动管理上下文并使用推理模型时，还要按模型要求回传 reasoning items (推理条目)。

## 按任务边界设计工具契约

固定流程知道该调用哪个 API 端点。把整套构建接口直接交给模型时，它已有编号 `42`，也可能选构建列表，翻页才能找出目标。一层按任务设计的工具可以把这个选择写清楚，代价是要维护工具说明、参数映射和返回字段。实际读取与授权仍由原服务处理。

- **分清按编号读取与按条件搜索。** `read_build_log` 表示按构建编号读一份失败摘要。订单接口同理，已有订单号就用 `get_order(order_id)`，需按客户或时间查找时才用 `list_orders(customer_id, time_range, page_token)`。
- **写清参数的含义、格式和单位。** `build_id` 是当前 CI 系统的构建编号。如果工具接收金额、时间范围或分页参数，也要写清单位、端点和翻页方式。
- **返回下一步判断所需的信息。** 本次答复需要失败步骤、测试名、预期、实际和退出状态。若还要核对日志原文，可以提供来源和段落位置，让下一次读取指定范围。

下面用 OpenAI Responses API 的函数工具定义来表达这一契约。名称和描述说明何时选这项工具，`parameters` 声明参数的 schema (结构模式)。这里规定必须给出一个整数 `build_id`，应用据此解析，比如从 `c1` 得到构建号 `42`。

~~~json
{
  "type": "function",
  "name": "read_build_log",
  "description": "Read the failure summary for one build ID; return the failed step, test, expected value, actual value, and process exit status.",
  "strict": true,
  "parameters": {
    "type": "object",
    "properties": {
      "build_id": {"type": "integer", "description": "Build number in this CI service"}
    },
    "required": ["build_id"],
    "additionalProperties": false
  }
}
~~~

工具多时，命名空间前缀（如 `browser_search`、`file_read`）可以提示工具归属。Anthropic 的工具评估中，前缀和后缀的效果随模型而变，适合用自己的任务测选对工具的比例。

## 形状、授权和真实是三道不同的检查

假设模型把用户要的 build 42 填成了 `24`，而用户碰巧有权读两个构建。沿着这条请求走一遍，就能看到各项检查关注的是不同问题。

| 检查 | 问的问题 | 在 build 42 的位置 |
|---|---|---|
| 形状 | 能否按契约读出参数？ | 应用能解析整数 `24` 和 `42`，字符串 `"42a"` 会在校验时被拒绝 |
| 授权 | 调用者现在能否对这个目标执行动作，目标是否在本次任务范围内？ | 账号可能有权读 build 24，本次只授权诊断 build 42。应用在发请求前会发现目标不符 |
| 业务事实 | 调用前，目标对象与状态是否满足业务条件？调用后，实际得到什么？ | 日志服务查 build 42 是否存在。应用核对返回的日志确实属于 build 42，再据此作答 |

在合成的退款例子里，正整数金额和枚举原因是形状约束；用户能否操作订单由授权检查决定。订单当前状态和可退总额决定这笔退款能否执行。要确认钱是否已退，则要查接收方的权威记录。

应用有权取回日志后，还要核对结果的来源与字段，再按用途处理。外部文本若夹带指令，应用依然只把它当作收到的数据。见[为什么提示注入防不住“模型听话”](./prompt-injection-as-permission-confusion.md)。答复侧也要核实主张，见[提示词怎样写成可验收的契约](../context/model-input-and-prompt-contract.md)。

### 严格模式和 default 只管形状

非严格模式下，应用可能收到上一节的 `"42a"`，需要在解析参数时拒绝或要求重填。OpenAI 的 `strict: true` 把形状约束放到生成时，前提是工具使用支持的 schema 子集。对象要禁止额外字段，所有字段都列为必需。业务上可选的字段可以允许 `null`，这样模型仍要传这个字段，应用负责解释空值。旧定义还用不了严格模式时，可以保留应用侧校验。授权与业务条件始终由应用核验。

JSON Schema 的 `default` 是注释，校验器不会补缺。若契约允许省略某个参数，应用可以在校验通过后自行填默认值。缺少必填的 `build_id` 时校验会失败，应用需要重新获取正确的构建号。

## 错误结果也是契约的一部分

如果工具用同一个 `status: "error"` 表示日志没读到和构建失败，模型可能反复读取已经拿到的日志。`c1` 给这两个事实各留一个字段。`status: "ok"` 表示读取成功，`exit_status: 1` 保留构建的失败状态。

执行失败时，应用仍用原调用 ID 回传结果。下面是访问被拒时的结果正文，外层仍配给 `c1`。

~~~json
{"status": "error", "code": "access_denied", "observation": null}
~~~

`observation: null` 表示本次没有拿到日志。错误类别帮助模型判断接下来能做什么。

| 错误类别 | 告诉模型什么 | 合理的下一步 |
|---|---|---|
| `not_found` | 目标不存在 | 核对 ID 或询问用户，不要换参数乱试 |
| 参数结构错误 | 缺哪个字段、哪个字段格式不对 | 修正参数后重提 |
| `access_denied` | 调用者无权访问 | 说明无法读取，或请求授权；不要绕道读取 |
| 临时不可用 | 这次没有可用结果 | 有次数上限地重试，或说明暂时无法读取 |

错误信息不应把内部堆栈或敏感内容原样塞回上下文。

## 读失败和写超时为什么处理不同

这次只读没有业务写入。若日志服务暂时不可用，应用为 `c1` 返回失败结果，可按读取的重试预算再查，或说明暂时没有诊断证据。

写工具超时时，请求可能已经生效，应用却没收到响应。应用先把这笔写入记为结果未知，再向接收方核对原操作。只有满足接收方的去重契约等前提时，才可能用原键重放同一笔写入。完整判断见[退款请求超时后，怎样查清结果而不重复退款？](../runs/external-writes-and-reconciliation.md)。

## 限制模型能提出哪些调用，不等于决定怎样执行

若输入可能已带合格的日志，模型可以选择直接解释或再查。若任务要求引用 build 42 的日志，而输入只带构建号，应用可以指定模型先提议 `read_build_log`。这会增加一次读取与回传，应用执行前仍要核验构建 ID 和调用者权限。

应用还要决定如何调度已经提出的请求。如果一份日志返回后才知道该读哪个测试，必须先取得日志。若已知两个互不依赖的来源，可以同时读取。模型在一次响应里提出几条请求，由模型接口控制；实际依赖、写入顺序和去重由应用负责。

> [!info] 实例：OpenAI 的 `tool_choice` 与 `parallel_tool_calls`（核对于 2026-11-12）
>
> | 模式 | 作用 |
> |---|---|
> | `auto` | 模型可以不用工具，也可以提出一个或多个工具请求 |
> | `required` | 至少提出一个调用 |
> | 指定函数 | 模型必须提出对该函数的调用 |
> | `allowed_tools` | 把本轮可选范围限制为已提供工具的子集 |
> | `none` | 本轮不允许提出工具调用 |
>
> 对支持该设置的模型，`parallel_tool_calls: false` 把单个响应里的工具调用限制为零或一条；与 `required` 一起用时，单个响应恰好提出一条调用，应用仍要校验并决定是否执行。这些名称和支持条件是 OpenAI 自己的定义，不是各家通用接口。

## 用真实任务的反馈改进工具

接口单测可以检验 `read_build_log` 能否接受整数。还需要用真实任务检验模型有没有选对构建，应用有没有最终回答 build 42。比较两个工具定义时，固定初始状态、用户目标和验收标准，每次记录实际提供给模型的工具版本。先按任务结果和必守边界验收，再看工具选择、参数、返回内容、错误和成本来定位差异。

每次运行要保存模型实际看到的工具目录、调用名和参数、应用的处理决定、工具返回值和环境的结束状态。模型对自己为何失败的解释可以当线索，判断依据取自运行记录和结束状态。

| 现象 | 要核对的证据 | 可尝试的改动 |
|---|---|---|
| 没选工具或选错工具 | 用户任务、本轮可用工具、模型的实际选择和结束状态 | 改清名称与用途说明，按任务收窄可见工具 |
| 参数缺失、格式错误或反复重试 | 原始参数、schema、校验结果和返回的错误类别 | 写清字段含义、单位和可选条件，返回可执行的结构化错误 |
| 调用成功却仍未完成任务 | 工具实际返回的内容、来源标识、最终回答和权威状态 | 补上后续决策需要的字段，调整筛选、分页或确定性预处理 |
| 调用冗余或成本升高 | 完整调用轨迹、调用数、时延和费用 | 检查工具边界和返回规模，看能否由确定性代码完成一段工作 |

改工具是改进循环的一个实例：先用已复现的失败定位到名称和描述、参数契约、执行语义或返回数据中的具体缺口，改出候选版本，再按独立验收的规则决定是否保留，见[让助手以后不再误诊，该改提示词、工具、脚手架还是权重？](../evaluation-and-release/choosing-what-to-change.md)。线上反馈要先核验、归类，才成为新的测试任务，见[上线后，怎样从一条错误建议找回可修复的证据？](../evaluation-and-release/production-traces-and-metric-denominators.md)。

## 经 MCP 接入时多出一层请求 ID

如果 `read_build_log` 由远端服务提供，两段通信各有一次配对。模型 API 这段用 `c1`，Model Context Protocol (模型上下文协议，MCP) 这段用协议自己的请求 ID。支线沿同一次读取说明怎样发现、调用并[把结果配回 `c1`](./mcp-protocol.md#结果怎样关联回%20%60c1%60？)。

## 形状合格的请求，接下来要过授权的关

主线接着看一次写入。日志已经作为 `c1` 的结果返回，用户现在还要求为 build 42 准备一张缺陷单，发出前先给自己看。模型据此提出新的调用 `c2`，附上拟写入的仓库、标题和正文。这份尚未发送的提议交给[模型提出 `create_issue` 后，应用要过哪几道关才能放行？](./authorization-gates-for-actions.md)。

> [!info]- 来源
> 下列公开来源复核于 2026-11-12；MCP 条目限定在 2026-07-28 协议版本。
>
> - **模型请求、应用执行、结果配对、工具选择控制、并行调用和严格模式（“一次请求怎样变成下一轮的观察”“请求和结果靠调用 ID 配对”“严格模式和 default 只管形状”“限制模型能提出哪些调用”及两个实例）：** OpenAI API，[Function calling](https://developers.openai.com/api/docs/guides/function-calling)，复核于 2026-11-12，“The tool calling flow”“Tool call outputs”“Formatting results”“Incorporating results into response”“Tool choice”“Parallel function calling”“Strict mode”；模型支持和默认严格行为可能不同。`previous_response_id` 与 `instructions` 的续接规则见 [Responses Create](https://developers.openai.com/api/reference/resources/responses/methods/create.md)；手动上下文回传推理条目见 [Reasoning guide](https://developers.openai.com/api/docs/guides/reasoning)。
> - **JSON Schema `default` 的语义（“严格模式和 default 只管形状”）：** [JSON Schema 2020-12: Annotations](https://json-schema.org/understanding-json-schema/reference/annotations)，`default`；默认值是注释，验证时不填入缺失字段。
> - **工具用途、命名、描述和返回内容（“按任务边界设计工具契约”“错误结果也是契约的一部分”）：** Anthropic Research，[Writing effective tools for AI agents — with agents](https://www.anthropic.com/research/writing-tools-for-agents)，2025-09-11，“Choosing the right tools for agents”“Namespacing your tools”“Returning meaningful context from tools”“Prompt-engineering your tool descriptions”；效果结果属于作者的内部任务与留出评估。
> - **用任务结果评估工具（“用真实任务的反馈改进工具”）：** Anthropic Research，[Demystifying evals for AI agents](https://www.anthropic.com/research/demystifying-evals-for-ai-agents)，2026-01-09，“The structure of an eval”“Types of graders for agents”“Analyzing results and closing the loop”；说明应保存任务上下文和运行轨迹，并按可验证结果选择程序、人或模型评分器。
> - **MCP 的工具发现与调用（“经 MCP 接入时多出一层请求 ID”）：** Model Context Protocol，[2026-07-28 Specification](https://modelcontextprotocol.io/specification/2026-07-28)，“Overview”；[Tools](https://modelcontextprotocol.io/specification/2026-07-28/server/tools) 说明 `tools/list` 与 `tools/call`。
