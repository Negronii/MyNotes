# 用户断线、取消或要回答一个问题时，同一次运行怎样继续？

`run-o73-1` 等退款回执时，客户的浏览器也断线了。应用随后找到了退款，并保存了答复。本章先让客户重连取回这份答复，再沿同一笔退款看两个变体：客户在发送前后点取消，或者拟方案之前先补答一个问题。断线要恢复交付位置，取消要核验写入进度，答复要交给原来的等待点。[退款运行总图](run-identity-and-authoritative-state.md#退款运行会经过哪些状态？)

## 断线结束了什么，没结束什么？

一次短任务可以直接返回答复。退款还要等客户确认或支付方处理，可能比连接活得更久，所以本例先返回 `202` 和可查询的 `runId`。运行在后台凭保存的状态继续，浏览器同时可以打开一条事件流看进度。浏览器断线时，结束的是这次交付：`run-o73-1` 仍可能在执行、等客户或对账。流里的“正在处理”只反映发送这条进度时的状态，最终答复以运行记录为准。[返回 202 之前要存下什么？](accepting-queuing-and-claiming-runs.md#返回%20`202%20Accepted`%20之前要存下什么？)

## 重连后怎样回到同一个运行？

客户重新打开页面，用 `GET /runs/run-o73-1` 查询。服务用 `runId` 定位，再核验调用者当前是否有权读取该运行和订单。续读事件也要做同样的读取核验，确认、取消和答复分别按各自操作检查权限。页面随保存的状态决定怎么展示：

| 当前状态 | 页面恢复什么 |
|---|---|
| `awaiting_input`、`awaiting_approval` | 展示原待答问题或原待审方案 `Q-204` |
| `effect_unknown` | 显示“正在查证是否已受理退款” |
| `provider_pending` | 已有核实的退款 ID，显示“支付方正在处理”或所需的下一步 |
| `cancel_requested` | 显示已收到取消请求，正在核对已发出或可能发出的退款 |
| `completed`、`rejected`、`failed`、`canceled` | 直接显示已保存的答复或错误 |

只想知道现在到了哪一步，读取最新状态就够了。若还要在原界面上逐条补齐消息和卡片更新，需记下已连续应用到哪条事件。这个序号是应用交付流的 cursor (游标)。[只要最新状态，还是要逐条恢复？](../../engineering-foundations/services/real-time-channels-and-resume.md#先定恢复目标：只要最新状态，还是每条事件都不能丢)

假设断线前浏览器已连续应用到 `seq=10`，卡片显示“退款结果待核对”。界面还保留这张卡片、服务端也还保留后续事件时，客户端用 `GET /runs/run-o73-1/events?after=10` 续读。第 11 条把核实过的 `re_demo_204` 填进原卡片。支付方结果确定后，第 12 条交付保存的答复，第 13 条把界面标记为完成。客户端在应用各条事件后再推进自己的游标。[聊天界面怎样重放事件而不重复消息或工具卡？](../../frontend/ui-state/streaming-ai-chat.md#怎样应用重放事件而不重复消息或工具卡？)

若卡片已经丢了，或服务器已清掉游标之后的部分事件，就重新取一份完整界面快照和它对应的序号，或从仍保留的完整历史重建。快照若只包含截至第 10 条的状态，游标却取到第 11 条，续读就会从第 12 条开始，漏掉把退款 ID 填进卡片的更新。浏览器的 `Last-Event-ID` 定位的是解析进度，业务续读仍应使用已经应用的游标。[快照和订阅怎样衔接在同一日志位置？](../../engineering-foundations/services/real-time-channels-and-resume.md#快照和订阅怎样衔接在同一日志位置)

## 连受理回执都丢了，怎样找回运行？

如果连 `202` 都没收到，客户端还可用原键 `cli-o73-1` 重试完全相同的 `POST /runs`。原提交已经持久受理、去重记录仍有效时，返回原 `run-o73-1`。原提交尚未落库时，这次重试就可以完成首次受理。应用若另提供按键查询，也要按原调用者和订单范围核验。[客户端提交怎样绑定到原 runId？](accepting-queuing-and-claiming-runs.md#客户的提交怎样变成唯一的%20`runId`？)

## 取消请求怎样按运行进度处理？

客户点取消时，应用先核验他有权取消这次运行。取消和登记首次发送意图都要先取得同一条运行记录的更新权，再按当时的状态核验提交条件。下图对比尚未核实支付方结果时，两种提交顺序怎样改变运行状态，以及何时结束已有的 lease (租约)。

~~~mermaid
%%{init: {"theme": "neutral", "sequence": {"actorMargin": 28, "width": 125, "height": 38, "mirrorActors": false, "messageFontSize": 16, "noteFontSize": 15}}}%%
sequenceDiagram
    accTitle: 取消与登记发送意图竞争同一次退款运行
    accDescr: 取消先提交且没有意图时可以直接结束。意图先提交、结果尚未确定时进入只读对账。
    participant C as 取消处理器
    participant D as 运行记录与账本
    participant W as 发送 worker
    alt 取消先提交
        C->>D: 核验运行可取消且无发送意图<br/>同一事务改为 canceled<br/>结束已有租约，关闭待答记录
        W->>D: 尝试登记发送意图
        D-->>W: 闸门拒绝，停止发送
    else 发送意图先提交
        W->>D: 同一事务登记 R-204 的发送意图<br/>并改为 effect_in_flight
        C->>D: 同一事务改为 cancel_requested<br/>结束旧租约，登记只读对账唤醒
        Note over D,W: 旧 worker 仍可能发出原请求<br/>请求也可能在途或已被支付方受理
    end
~~~

刚受理、排队、执行、等待答复或等待确认的运行，只要尚无发送意图，都可以直接取消。待答记录一旦关闭，迟到的答复无法唤醒这次运行。

已经是 `effect_unknown` 时，取消也沿图中的只读对账分支。处于 `provider_pending` 时，保存取消决定，停止其余步骤并跟踪已核实的退款对象。运行已结束或收到重复取消时，读回已保存的结果或决定。更新权怎样裁决，见[取消和领取同时发生，谁赢？](../../engineering-foundations/services/job-retries-cancellation-and-cleanup.md#取消和领取同时发生，谁赢？)。

`cancel_requested` 保留原 `R-204` 和全部发送意图，停掉新动作及重放。查到可信对象时，按[支付方状态映射](external-writes-and-reconciliation.md#提供方状态怎样映射回运行？)写回终态，仍在处理就继续查。即使最后查到 `succeeded`，也只能确认这笔退款发生了，是否在取消之前发生要看实际证据。

若查不到对象，要结束为 `canceled`，还需同时证实现在没有与 `R-204` 关联的退款，将来也不会出现。逐一查看已登记意图：旧 worker 或 SDK 还能发出的请求、网络里可能迟到的请求，都必须已被阻止，或确定会被支付方拒绝。已受理的请求也要确认不会再生效。任何一项无法确认，就保留 `cancel_requested`，继续只读对账或交人工。[查询和写回各需要什么授权？](external-writes-and-reconciliation.md#查询、重放和披露结果各要什么授权？)

若取消时已经是 `provider_pending`，并且原退款处于支付方允许取消的状态，应用可以按政策另发一个针对同一退款 ID 的取消请求。这是另一项外部写入，要独立核验当前写权限并单独登记发送意图，然后用同一退款对象的状态核实结果。支付方把对象置为 `canceled` 时，原退款运行记为 `failed` 并附提供方原因；本地直接 `canceled` 表示已确认没有发生原退款。

> [!example] 实例：Stripe 退款何时能经 API 取消
> 按 Stripe 官方文档核对于 2026-11-26：只有 `requires_action` 的退款（需要客户补充收款信息的支付方式才会进入这个状态）能经 `POST /v1/refunds/{id}/cancel` 取消，成功后对象变为 `canceled`，`failure_reason` 为 `merchant_request`；其他状态的退款 API 不能取消，调用会报错。部分卡退款只能在创建后的短时间内从 Dashboard 取消，API 不支持。所以 `provider_pending` 中读到 `pending` 的卡退款，应用通常只能读到终态；读到 `requires_action` 时才有 API 取消这条路。

> [!info] 实例：Qwen Code v0.28.6 给 Headless 循环设收尾时限
> 循环发出取消信号后，若一直等轮次或工具回调结束，回调卡住就会拖住整个循环。Qwen Code v0.28.6 的 Headless (非交互模式)给收尾设了 10 秒时限。以第 3 秒收到取消、计时器准时触发为例，循环可在第 `3 + 10 = 13` 秒报告 `cancelled`，进程也可能到第 14 秒才退出。调度器可以丢弃迟到的本地结果，已发送的远端写入仍按意图对账。[一轮内的事件调度](../actions/coding-agent-harness.md#一轮运行怎样响应模型、工具和用户的事件？)

## 助手需要问客户一句时，运行怎样等待？

回到还没拟出 `Q-204` 的时候。假设 `O-73` 有两件商品，客户只说要退“坏了的那件”。attempt 1 要等客户指出商品才能定金额，却可以先查两件商品通用的退货政策。若后续每一步都依赖答案，直接挂起就够了。

应用在展示问题之前，保存待答记录，包含问题内容、提问的 `tool_call_id=call-q1`、发问时刻、等待版本和绝对截止时刻 `deadline_at`。这条记录属于 `run-o73-1`，会从待答转为 `answered` (已答)或 `no_answer` (到期无答)，也会在运行取消时关闭。运行的 `awaiting_input` 表示 worker 已经交还 lease，正在等这条记录的结果。下图画的是查完政策准备挂起时，会不会已经有答复或超时结果。

```mermaid
%%{init: {"sequence": {"actorMargin": 20, "width": 100, "noteMargin": 6, "mirrorActors": false}}}%%
sequenceDiagram
    participant W as attempt 1
    participant DB as 运行与待答记录
    participant H as 答复或超时处理器
    W->>DB: 保存 call-q1、等待版本与截止时刻
    Note over DB: 运行仍为 running
    Note over W: 查退货政策
    alt 答复或超时先提交
        H->>DB: 写 answered 或 no_answer<br/>运行仍为 running
        W->>DB: 准备挂起，读到已有结果
        Note over W: 用原 attempt 继续
    else 挂起先提交
        W->>DB: 确认仍待答且有推进权<br/>存检查点，改 awaiting_input<br/>释放 lease
        H->>DB: 写 answered 或 no_answer<br/>同一事务改 queued，写 outbox
        Note over DB: 下一 attempt 从检查点继续
    end
```

若答复先提交，当前 attempt 仍能直接使用它；如果挂起先提交，答复或超时事务就要负责唤醒一个新 attempt。两边用事务检查同一条待答记录，避免 worker 刚释放 lease、答复却以为有人在等而漏掉唤醒。到期由按 `deadline_at` 调度的超时 worker 处理。续跑读到 `answered` 时，用客户指出的商品拟方案；读到 `no_answer` 时，走预先规定的结束或无需答案的分支。

### 答复与超时谁先提交？

模型调用的 `D` 是这次调用使用的单调时钟上的截止点。这里的 `deadline_at` 要保存给多个进程使用，所以“今晚 8 点”要解析为包含时区的绝对时刻。答复处理器和超时 worker 按同一顺序取得运行和待答记录的更新权，再读数据库的实际时间。这样把等锁的时间也算进去。[为什么用取锁后的数据库时间？](../../engineering-foundations/services/job-claims-leases-and-fencing.md#租约要用数据库的时钟判断)

两笔事务都核对运行仍引用这条待答记录，可以是在 `running` 或 `awaiting_input`。`runId`、`tool_call_id` 和等待版本要相符，问题还处于待答。答复使用取锁后读到的时间作为 `received_at`，满足 `received_at ≤ deadline_at` 就保存答复及 `answered`。超时事务要求数据库时间已经晚于 `deadline_at`，才写 `no_answer`。若运行已挂起，这次事务还要改回 `queued` 并写 outbox。

同一个等待版本只能从待答结束一次。网络包先到、拿到更新权时已过截止，仍算迟到。应用可以另记迟到事件，也可以按新输入处理，原问题不会因此重新打开。及时性按事务内的 `received_at` 裁定，答复在事务提交后才算受理。失败可用同一答复事件标识重试，已提交的重复答复返回原结果。续跑的 worker 也核对运行、调用和等待版本，避免拿到另一个问题的回答。

> [!info] 实例：时间提醒与异步用户输入
> OpenAI 的会前简报示例让 Agents API 一边研究公司，一边等用户确认简报重点。time awareness (时间感知)提醒把当前时刻和剩余时间交给模型，供模型决定还来得及做什么。应用仍按会话、轮次和调用 ID 交回答复，每个待答调用只交一份结果，并用已保存的截止时刻裁定是否及时。

> [!info] 实例：Codex CLI 0.167.0 的 App Server 控制操作
> 启动新轮次适合独立请求。进行中的修复若收到“也测全空白名称”，就要把这句话送给原轮次。若用户在回答工具的提问，则要配回原请求。[App Server 的双向通信](../actions/coding-agent-harness.md#一轮运行怎样响应模型、工具和用户的事件？)用不同入口承接这些操作。
>
> **追加要求时**，客户端用 `turn/steer` 发送补充消息，`expectedTurnId` 必须匹配进行中的轮次。**回答指定问题时**，若服务端通过实验接口 `item/tool/requestUserInput` 提问，客户端用该 JSON-RPC (基于 JSON 的远程过程调用) 请求的 `id` 交回答复。接到业务应用时，是否仍接收答复由[等待版本与截止时间](#答复与超时谁先提交？)决定。
>
> 用户点停止时，客户端用 `turn/interrupt` 指定 `threadId` 和 `turnId`。随后可从 `turn/completed` 的 `turn.status=interrupted` 确认这个轮次已中断。应用另外按[发送意图](#取消请求怎样按运行进度处理？)查证外部写入。

### 答复会不会改变已经确认的内容？

客户答“坏的是第二件”提供了拟方案所需的信息。要发退款，还要另外把计划的商品和金额交给客户确认。若补充消息改变的是已确认的方案，按发送意图决定能否替换旧方案：没有意图，可以结束旧操作并重新确认；有意图，先把原 `R-204` 对账至结清。[怎样修改已确认的方案？](external-writes-and-reconciliation.md#确认怎样绑定一份不可变方案？)

## 断线、取消和答复都落回同一份运行记录

原案例中，客户重连后在 `run-o73-1` 看到的是应用保存的答复，账本也能追到提供方的 `re_demo_204`。遇到取消或补答的变体，服务同样读这次运行里发生过的事，再决定该接着做什么。下一条主线从用户看到的这份结果出发，问怎样检验它是否做对了，以及新版本上线前应检查哪些条件。[“回答得好”怎样写成可检查的任务契约？](../evaluation-and-release/task-contracts-and-quality-dimensions.md)

> [!info]- 来源
>
> - **`202 Accepted` 表示已受理**（“断线结束了什么，没结束什么？”）。IETF，[RFC 9110: HTTP Semantics](https://www.rfc-editor.org/rfc/rfc9110.html)，2022，§15.3.3，核对日期 2026-11-06。
> - **只有 `requires_action` 的退款能经 API 取消；部分卡退款只能短时间内从 Dashboard 取消**（“取消请求怎样按运行进度处理”、“实例：Stripe 退款何时能经 API 取消”）。Stripe，[Cancel a refund](https://docs.stripe.com/api/refunds/cancel) 与 [Refunds](https://docs.stripe.com/refunds)，“Cancel a refund”，核对日期 2026-11-26。
> - **时间提醒与异步用户答复**（“实例：时间提醒与异步用户输入”）。OpenAI，[“Time awareness and async input for personal agents”](https://developers.openai.com/blog/time-awareness-and-async-input-for-personal-agents)，2026-11-20。文章以 Agents API 实验说明注入时间提醒、异步等待用户答复并关联回原调用；运行标识、绝对截止时刻、迟到处理和外部动作状态由应用负责。
> - **10 秒收尾计时与迟到结果**（取消小节的 Qwen 实例）。Qwen Code v0.28.6，2026-11-26，[事件总线设计的 Cancellation](https://github.com/QwenLM/qwen-code/blob/v0.28.6/docs/design/2026-11-11-event-bus-agent-loop.md#cancellation)、[`ConversationHandler` 取消分支](https://github.com/QwenLM/qwen-code/blob/v0.28.6/packages/core/src/event-bus/conversation.ts#L35-L95)与[Headless 切换 PR #18154 评审](https://github.com/QwenLM/qwen-code/pull/18154#discussion_r4662930658)。
> - **追加消息、回答指定提问、请求中断的协议**（App Server 控制操作实例）。OpenAI，[Codex App Server](https://developers.openai.com/codex/app-server)，2026-12-01 核对，Steer an active turn、Interrupt a turn、Turn events、`tool/requestUserInput`。CLI 0.167.0、commit `086ccc8` 的[控制请求定义](https://github.com/openai/codex/blob/086ccc833bc9cf01024ad2dd6af7dbd421b6bf9a/codex-rs/app-server-protocol/src/protocol/common.rs#L1098-L1112)、[实验提问定义](https://github.com/openai/codex/blob/086ccc833bc9cf01024ad2dd6af7dbd421b6bf9a/codex-rs/app-server-protocol/src/protocol/common.rs#L1867-L1871)与[中断事件映射](https://github.com/openai/codex/blob/086ccc833bc9cf01024ad2dd6af7dbd421b6bf9a/codex-rs/app-server/src/bespoke_event_handling.rs#L1261-L1285)。
