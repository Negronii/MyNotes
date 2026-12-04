# 一次 AI 运行断线或崩溃后，凭什么恢复？

客户在等退款时，浏览器断了，支付请求也没有收到回执。前一个断线让客户看不到进度，后一个超时让应用暂时无法判断钱有没有退。这时要回答两个问题：应用自己已经做到哪一步，支付方已经做到哪一步？两边的答案来自不同的记录。

## 退款助手的一笔退款停在了哪里？

以下是这条主线的合成案例。客户 `cust-55` 说订单 `O-73` 的商品坏了，要求退款。原支付 `P-73` 已成功扣款，还可退 `20.00 USD`，也就是 `2000` 美分。

应用把这次任务记为 `run-o73-1`。模型先用工具请求 `call-r1` 请应用读取订单和可退金额，再根据返回的资料，用 `call-r2` 提议退 `20.00 USD`。应用核验客户、订单和退款政策后，生成不可变的方案 `Q-204`。方案摘要 `plan_digest` 由方案内容计算，用来核对客户确认的是否就是这一份。客户确认后，应用保存退款操作 `R-204`，记录要发送的确切参数和支付方用来识别同一次写入的 idempotency key (幂等键) `K-R204`。

发请求还需要支付账户 `acct-M9` 的写权限。商户 `M-9` 把权限委托给退款助手，应用用 `g-58` 引用这份 OAuth grant (授权委托)。建单案例里，同一个人批准草稿并委托写权限。退款由客户确认方案，商户委托写权限。[应用怎样核验内容确认与写入授权？](../actions/authorization-gates-for-actions.md)

worker (工作进程)在发请求之前，先给 `R-204` 留下一条发送意图，记下谁获准发出哪一份请求。请求发出后等回执超时，几乎同时，客户的浏览器也断了。原方案、确认记录和授权引用说明了准备做什么。发送意图说明请求从什么时候起**可能**已经发出，要确认结果还需查支付方。

## 谁持有运行的权威状态？

可重做的只读问答可以在同一条 HTTP 连接里执行并交付。退款进度若只留在处理请求的进程内存里，进程退出后服务就失去了查找原任务和原退款的依据。应用把状态存进各个 worker 都能访问的持久记录。即使浏览器断线或后台换了进程，也能从同一份记录接续。

之后每次更新都在数据库事务里核对前置条件。例如保存 `Q-204` 的同时，要检查运行仍处在拟方案的状态、提交者仍有推进权。这两件事放在同一笔事务里，才能在其他进程接手或客户取消后拒绝迟到的写入。

## 运行、工具调用和执行各用什么身份？

- **`runId`（运行标识）** 定位客户这一次任务。客户换设备，或后台换了 worker，受理、查询、取消指向的仍然是 `run-o73-1`。
- **`tool_call_id`（工具调用标识）** 给模型的工具请求配回结果。`call-r1` 配订单资格，`call-r2` 配已生成的 `Q-204`。应用也可用它追溯方案来自哪次模型提议。支付方凭 `K-R204` 识别退款请求。[模型提出工具请求后，应用怎样把结果交回去？](../actions/tool-calls-are-requests.md)
- **`attempt`（执行代次）** 区分哪一次领取有权推进本地记录。第一次领取的 attempt 1 拟方案后交还 lease (租约)。客户确认后，再领取的 attempt 2 负责发送，超时后由 attempt 3 接手对账。每次领取才增加代次，每次本地提交都要核对当前代次和 lease。旧 worker 即使醒来，代次核验也会挡住它的写入，所以这里的代次是 fencing token (栅栏令牌)。旧 worker 若已拿到发送许可，还有可能把请求发到支付方。[发送闸门如何约束远端请求？](external-writes-and-reconciliation.md#发送前，闸门要核验什么？)

## 哪些记录能证明运行到了哪一步？

接手退款时，先读运行记录定位下一步，再从 checkpoint (检查点)取回已完成的工作。若曾登记发送意图，就到操作账本查这一笔退款的证据。

| 应用保存的记录 | `run-o73-1` 里的内容 | 恢复时怎样用 |
|---|---|---|
| 运行记录 | 调用者 `cust-55`、订单范围 `O-73`、当前状态、attempt、lease 期限、运行截止时间、终态答复或错误 | 找到当前进度，判定谁可以推进。已有终态答复时可直接读取 |
| 检查点 | `call-r1` 的观察、`call-r2` 提议的 `Q-204`、确认记录。方案摘要覆盖运行、提议、订单、原支付、金额、币种及证据引用。确认记录有编号，并绑定确认人、决定、时间、所针对的摘要和 `grantRef=g-58` | 继续用已经核验的资料，并找回客户确认的确切版本 |
| 操作账本 | `R-204` 关联运行与工具调用，保存账户、完整请求参数、`plan_digest`、`K-R204`、各次发送意图，以及核实过的支付方退款标识和状态 | 看到首次意图及其后的发送记录，据此查原操作。只有经核实的回执或对账结果才能确定已知的远端状态 |

授权记录另外保存 `g-58` 的目标资源、实际授予的 scope (授权范围) 和秘密引用版本。恢复时按当前授权核验能不能继续写，或能不能只读查询原账户。确认所绑定的 grant 失效时，重获写权限也要[重新核验客户确认](revocation-and-reauthorization.md#重新授权得到的是一份新%20grant)。

这几份记录供应用判断实际进度。HTTP 响应、事件流或 WebSocket 运送受理回执和进度。模型上下文为这轮生成提供材料。队列消息提示 worker 去数据库查看有没有工作可领，消息重投时运行可能早已推进。[发布确认、消费者确认和业务完成各证明什么？](../../engineering-foundations/services/queue-delivery-and-acknowledgement.md)

## 检查点和推理缓存各恢复什么？

检查点若只存到 `call-r1`，接手者可以用已经读到的订单资料继续拟方案。若 `Q-204` 及其确认也已保存，接手者就直接使用这份方案。要再调用模型时，供应商会话或回复 ID 可以帮应用找回会话消息、组装下一次输入，prefix cache (前缀缓存)和 KV cache 则复用推理计算。再次生成的输出可能不同，也会再次产生费用。操作账本里若还有结果未知的写入，先核对那笔操作，再决定能否继续。[模型调用怎样续接服务端 thread？](../context/context-budget-and-state-layers.md#服务端%20thread%20只改变传输方式) · [缓存怎样复用计算？](../model/prefix-reuse-and-prompt-caching.md)

## 退款运行会经过哪些状态？

如果进度只存“处理中”，接手者就要猜现在该请客户确认，还是到支付方查结果。下面沿一笔退款看每一步留下的状态和记录。第 1 步里的 transactional outbox (事务发件箱)用来把待发布的唤醒和运行一起写入数据库。浏览器在第 5 步断开，客户重连后可以读取第 7 步保存的答复。

```mermaid
%%{init: {"flowchart": {"wrappingWidth": 480, "rankSpacing": 30}}}%%
flowchart TD
    A["1. accepted → queued<br/>保存 run-o73-1 和 outbox，再投递唤醒"]
    B["2. running → awaiting_approval<br/>attempt 1 保存订单观察和方案 Q-204，结束 lease"]
    C["3. queued<br/>客户确认 Q-204，应用保存 R-204 和 K-R204"]
    D["4. running → effect_in_flight<br/>attempt 2 领取，登记发送意图后发请求"]
    E["5. effect_unknown<br/>支付请求读超时，保留 R-204 并安排对账"]
    F["6. provider_pending<br/>attempt 3 从验签后的事件取候选 ID<br/>读取 re_demo_204，核实状态为 pending"]
    G["7. completed<br/>再查读到 succeeded，保存结果与客户答复"]
    A --> B --> C --> D --> E --> F --> G
```

第 6 步找到退款对象后，应用知道支付方在处理哪一笔，仍要等它到达终态。第 7 步先保存答复，之后客户端随时可以查询。

途中若缺资料，可以进入 `awaiting_input` 等客户补充。客户拒绝方案会进入 `rejected`。取消时，有发送意图的运行要先核实外部结果，可能经过 `cancel_requested`。能够确认这次退款没有发生且以后也不会发生，才可以结束为 `canceled`。`failed` 也要有可判定的失败依据，例如读单发现订单不存在，或支付方确认退款失败。[中途输入与取消](disconnect-cancel-and-user-input.md) · [外部写入的状态和转移](external-writes-and-reconciliation.md)

## 事件历史能恢复什么？

这条退款路径在运行表里记下当前状态，就能决定下一步。若应用同时启动两个活动、再设置一个计时器，到期时可能只有一个活动返回。只保存“等待中”就无法恢复这个进度，应用还要记下已经返回的结果、哪些活动仍需等待，以及计时器是否已触发。

Temporal 把调度、计时器和活动结果存入 event history (事件历史)。接手的 worker 重新执行工作流代码，遇到已经记录的步骤便使用事件里的结果。例如，重放时读到计时器已触发、活动 A 已完成，就能重建“按到期分支处理，活动 B 尚未返回”的编排状态。这需要额外的运行时，并要求工作流代码在同一份历史下做出相同的编排决策。模型调用可以放在 Activity (活动)里，使用已经记录的返回值。支付请求若尚无结果记录，仍要按原操作对账。

> [!info] 实例：Qwen Code v0.28.6 的 Action parking (托管会话挂起)
> 能保存等待点以后，还可以在等待期间腾出执行资源。原先 Qwen 的协调进程在等审批时会持续读事件流、给派发 lease 续期。若唯一在途工作是可恢复的待审或待答项 `Action`，Action parking 可以在空闲计时结束后封存会话，凭证记录原输入 `Prompt` 的 ID、唤醒时刻和审批版本。
>
> 控制面核验凭证后释放派发 lease。收到客户决定、取消、审批模式变更，或到了唤醒时刻，再派发原轮次 `Turn`，新的执行进程加载会话并继续同一个 `Action`。功能默认关闭，开启还依赖 `wake-dispatch.enabled`。按默认值，审批在 10 分钟到期，挂起至少要等 10 分钟，另有最多 1 分钟抖动（10 分钟的 10%），所以通常先到审批期限。

## 本主线用到哪些标识符？

| 标识符 | 本例取值 | 由谁生成，在哪里使用 |
|---|---|---|
| 客户端 `Idempotency-Key` | `cli-o73-1` | 客户端标明同一次提交，受理端按调用者和键查找原运行 |
| `request_digest` | 原始请求内容的摘要 | 应用核对同键提交的内容是否一致 |
| `runId` | `run-o73-1` | 应用为逻辑任务分配，供授权后的查询、重连和取消定位 |
| `tool_call_id` | `call-r1`、`call-r2` | 模型 API 用来配对工具请求和结果，应用也可保留作关联 |
| `attempt` 与 lease | `1`、`2`、`3`，各有期限 | 数据库在条件领取时分配，供本地提交时检查推进权 |
| `Q-204` 与 `plan_digest` | 方案编号与该版本的内容摘要 | 应用保存原方案，客户的确认绑定摘要 |
| `grantRef` | `g-58` | 应用引用商户对 `acct-M9` 的退款委托 |
| 外部操作 ID | `R-204` | 应用标识一笔退款动作及其所有发送意图。同一订单可能先后有多笔部分退款 |
| 支付方幂等键 | `K-R204` | 应用随退款请求发送，去重效力以支付方契约为准 |
| 支付方退款 ID | `re_demo_204` | 支付方分配。应用核实对象和操作关联后，把它绑定到 `R-204` |
| 事件序号 | `seq=10`、`11`… | 应用给交付事件编号，浏览器可从最后已应用的事件位置续读 |

接入 agent harness (智能体运行框架) 时，产品的会话或轮次 ID 可以作为运行记录的关联字段。比如 Qwen 在事件调度中也有一个 `runId`，用来定位单次内存循环。应用可以把这一轮关联到本例的 `run-o73-1`，换 worker 后仍沿用应用的运行标识。[Qwen 的一轮运行和事件怎样关联？](../actions/coding-agent-harness.md#一轮运行怎样响应模型、工具和用户的事件？)

## 恢复靠应用持有的记录，接着要让每一步有界并只被一个执行者推进

第 2 步里，attempt 1 拿着 lease 等模型给出退款提议。如果单次调用把时间耗在排队、联网或多层重试，运行就难以按计划推进。下一章先给[一次模型 API 调用设定边界](bounded-model-api-calls.md)，然后回到[第 1 步的受理、唤醒和领取](accepting-queuing-and-claiming-runs.md)。

> [!info]- 来源
>
> - **事件记录、确定性重放与活动结果**（“事件历史能恢复什么？”）。Temporal，[Event History](https://docs.temporal.io/encyclopedia/event-history)、“Replay”及 [Durable execution](https://docs.temporal.io/encyclopedia/durable-execution) 的 worker 恢复说明。活动 A、B 和计时器是教学设定。
> - **驻留等待的资源成本、默认时限、封存凭证与重新派发**（托管会话实例）。Qwen Code v0.28.6，2026-11-26，[Managed Action Parking](https://github.com/QwenLM/qwen-code/blob/v0.28.6/docs/design/2026-11-21-managed-action-parking.md)，§§1.3–1.4、§§3–4、§9，[PR #18115](https://github.com/QwenLM/qwen-code/pull/18115)及[配置表](https://github.com/QwenLM/qwen-code/blob/v0.28.6/docs/users/managed-agent-configuration-reference.md#L37)的 `action-parking.enabled` 和 `wake-dispatch.enabled`。
> - **循环标识的作用域**（“本主线用到哪些标识符？”）。Qwen Code v0.28.6，[事件总线设计](https://github.com/QwenLM/qwen-code/blob/v0.28.6/docs/design/2026-11-11-event-bus-agent-loop.md#identity-and-event-mapping)，Identity and event mapping。
> - **缓存如何复用计算、服务端会话如何重建输入**（“检查点和推理缓存各恢复什么？”）。见[前缀缓存一章](../model/prefix-reuse-and-prompt-caching.md#API%20的%20prompt%20cache%20承诺了什么？)和[服务端 thread 实例](../context/context-budget-and-state-layers.md#服务端%20thread%20只改变传输方式)的来源。
> - **同一支付可以多次部分退款、退款对象的标识和状态**（退款案例与标识符表）。Stripe，[Create a refund](https://docs.stripe.com/api/refunds/create) 与 [Refund object](https://docs.stripe.com/api/refunds/object)，核对日期 2026-11-12。
