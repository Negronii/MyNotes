# 怎样让一次模型 API 调用在限额、失败和截止时间内有界？

退款运行的 attempt 1 把 `call-r1` 读到的订单资料交回模型，等它提出 `call-r2`。这一次模型调用要花多少时间、最多发几次请求，由应用控制。只设 SDK 的超时会漏掉调用开始前的排队，也管不到应用另外发起的重试。先看一次调用的时间预算怎样分给各段等待，再看调用失败后何时值得重试，何时要核对远端结果。

## 两类工作怎样争用同一条调用链？

单笔退款只看到一个运行在等模型。为了看清调用之前为什么也会等待，这里换成一个有两类工作的合成案例。后台索引为 CI (持续集成)手册的 40 个文本块生成向量，在线报表同时收到一条要及时回答的问题。向量用 Embeddings API 生成，报表调用 Responses API。图里的两类请求都沿原 HTTP 连接取结果。应用可以用 Python 的异步客户端同时等待多条连接，结果仍沿各自的连接返回。

后台工作若占满应用的执行槽，报表即使还有供应商额度也发不出请求。槽空着时，也可能要等供应商的限额窗口。两个端点是否争用同一份供应商额度，要看该额度覆盖哪些项目、模型和限额组。报表和索引都要把本地和供应商的等待算进各自的预算。

## 一次尝试要过哪几道边界？

只关心一次直接调用的耗时时，可以用客户端的超时设置。报表这类要排队的任务，则在进入应用时用事件循环的 monotonic clock (单调时钟)设定 absolute deadline (绝对截止时间) `D`。例如预算 150 ms，就把 `D` 设为入口的时钟值加 150 ms。之后每个阶段都用这个 `D` 减掉当前时刻，得到剩余的 `D - now`。

下图从两类请求共用的应用队列出发，画出调用 SDK 前需要拿到什么。应用先按供应商的限额窗口在本地预留本次额度，再等一个并发槽。拿到槽后复核发送条件，进入 SDK 的传输层才从连接池取连接。中途取消或超时，就清理已经取得的资源。

![同步模型 API 从共享队列到配额、并发槽、发送前检查与 SDK 传输层](resources/model-api-attempt-boundaries.svg)

四道边界分别限制积压量、一个时间窗内的消耗、当前有多少调用在途，以及能同时取到多少连接。

| 边界 | 限制对象 | 本例中怎样使用 |
|---|---|---|
| 有界队列 | 尚未启动的工作数和内存 | 队列满时拒绝，或向上游施加 backpressure (背压)。优先级只改变仍在排队的次序，抢不回已被离线工作占用的槽或配额。 |
| 供应商额度 | 一个时间窗内允许的请求数与词元估算量 | 按实际共享范围统计 RPM (每分钟请求数)和 TPM (每分钟词元数)，下一节算一笔两种额度同时生效的账。 |
| 应用并发槽 | 应用当前持有的在途调用数 | 两类工作可共享总量，也可给在线问题预留槽。重试退避时释放槽，下一次发送重新申请。 |
| HTTP 连接池 | 可同时取得的连接与连接复用 | 长期复用一个异步客户端能保留 keep-alive 连接。池满时的等待也消耗 `D - now`；池大小不等于 RPM、TPM 或并发策略。 |

有界队列、执行槽和准入怎样分层拒绝，见[一条异步管线能接多少工作，超出时在哪里拒绝？](../../engineering-foundations/services/capacity-admission-and-backpressure.md)；连接什么时候借出、池为什么会耗尽，见[ORM 会话怎样借用连接，连接池为什么会耗尽？](../../engineering-foundations/data/orm-sessions-and-connection-pools.md)。模型调用多出的一道是供应商额度，它按供应商的时间窗计量，不归本地任何一道门槛管。

流式响应可以逐段校验并交付，每段交付和最终确认前都检查取消状态和 `D`。中途停止时把已展示部分标为中断，等到本地流已关闭、清理完毕，再归还应用并发槽。供应商侧是否结束仍按接口契约判断。

多个 worker 共用一个供应商额度作用域时，要按共享总量准入，可以用共享协调层或集中调度器。估算本地槽的容量时，假设 4 个槽持续占满，每次平均在途 0.5 秒，按 Little 定律平均通过 `4 / 0.5 = 8` 次/秒。配置时还要看尾延迟、突发流量和供应商 RPM/TPM。[Little 定律能算什么、不能算什么？](../../engineering-foundations/services/capacity-admission-and-backpressure.md#Little%20定律能算什么、不能算什么？)

### 把速率额度换算成可复算的上限

计算能发几次请求，先要知道每次预留多少词元。下面用两种估算规则来算同一组教学数字，说明为什么仅知道 RPM 和 TPM，还算不出发送上限。

设一个教学端点的固定一分钟窗口允许 60 个请求、12,000 个词元，报表单次输入估算为 900，输出上限为 300。若每次取两者较大值，就按 `max(900, 300) = 900` 预留。13 次用掉 `13 × 900 = 11,700`，余下 300 不够下一次，所以 RPM 和 TPM 的上限取小，得到 `min(60, 13) = 13` 次。若计量规则改为相加，则每次预留 `900 + 300 = 1,200`，得到 `min(60, ⌊12,000 / 1,200⌋) = 10` 次。

接入时按实际端点核对计量规则和时间窗。失败请求也可能计入每分钟额度，每次重试要重新准入。返回的 usage (实际用量)可以算成本。要据此调整本地额度预留，还需要供应商明确支持这种计量方式。

### 预留额度之后，发送前还要检查什么？

等待并发槽时，原来预留的窗口可能已过。拿到槽后，先复核取消状态、剩余时间和预留是否有效，再调用 SDK。若只是预留过期，就释放槽，按原来的 `D` 决定是否还来得及重新准入。

SDK 入口检查通过以后，仍可能在等连接时跨过额度窗口。内部重试和重定向也会在入口检查之后发请求。若要求每条 HTTP 请求都按实际窗口准入，要把检查放到池等待之后、能拦住每次发送的位置。确认没发出时，才按本地协调器的规则归还预留。

## 怎样让所有等待共用一个截止时间？

报表总预算为 150 ms，假设在应用队列里先耗掉 70 ms，出队时还剩 80 ms。若此时给调用重新计 150 ms，光排队加调用就可能耗掉 `70 + 150 = 220 ms`。本例让额度、槽、连接池、网络、退避和交付都用原 `D` 计算剩余时间。[timeout 和 deadline 各限定什么？](../../engineering-foundations/services/deadlines-retries-and-unknown-outcomes.md#timeout%20和%20deadline%20各限定什么？)

SDK 自己的阶段超时是另一份契约。传输层通常分别限制建连（connect）、等待响应或请求体的下一个数据块（read/write）和从池中取连接（pool）。它们限制的是单个阶段，不是整项业务的等待；应用队列和退避更是在它们之外。所以 SDK 默认超时再大，也替代不了应用的 `D`。

以 Python 3.11 为例，`asyncio.wait_for()` 接收还可以等多久，`asyncio.timeout_at(D)` 接收同一单调时钟上的截止时点。两者都靠 cooperative cancellation (协作式取消)。底层接到取消后仍要关连接、清理资源。界面若必须按 `D` 停止等待，可以让外层独立返回，安排受追踪的后台任务清理，交付前拒收迟到结果。

任何本地 timeout 都不能证明服务端已经停止。远端对账有自己的生命周期，不会延长这一次用户等待。

## 哪些错误值得重试？

收到一条 HTTP 429 后，先确认是速率暂时超限，还是账户余额已经耗尽。前一种等额度恢复可能有用，后一种原样重试只会耗掉报表预算。下表先判定原因，再用剩余时限和端点契约决定这次能不能试。

| 错误类别 | 对本次调用的处理 |
|---|---|
| 临时限流：请求数或词元速率暂时超限、流量爬升过快 | 等额度窗口恢复，按下面的判断顺序决定是否重新准入 |
| 服务端临时过载 | 按下面的判断顺序决定是否重试 |
| 账户或用量限制：余额耗尽、花费上限 | 原样重发不会恢复额度，停止自动重试，交给账户处理 |
| 稳定错误：格式、认证、权限 | 先修正输入、凭据或权限；原样重发不会改变原因 |
| 连接错误、超时、其他 5xx | 请求可能没出网，也可能已到服务端而响应丢失；按端点的副作用、可查询状态和幂等契约决定能否重放 |

可考虑重试时，先检查是否取消、`D` 是否已到、尝试和实际发送的预算是否还有余量、端点契约是否允许重放。都通过后，用有效的 `Retry-After` 确定最早能何时再试。该字段缺失或无效时，用有上限的指数退避加全抖动。剩余时间够等完并启动下一次尝试时才开始等，等待时释放槽。等完再复核取消与 `D`，并重新检查额度和槽。[重试要等多久、最多试几次？](../../engineering-foundations/services/deadlines-retries-and-unknown-outcomes.md#重试要等多久、最多试几次？)

## 重试为什么只能由一处负责？

上一章的 attempt 指 worker 对整个运行的一次领取。这里的 application attempt (应用尝试)只指应用调用 SDK 一次。一回 SDK 调用内部可能走几轮请求流程，每轮实际发出几条 HTTP 请求，又取决于传输层的行为。

层层重试会相乘。若应用最多调用 SDK 3 次，SDK 每次又最多走 3 轮请求流程（首次加两次内部重试），就最多是 `3 × 3 = 9` 轮请求流程。这还不是网络发送的严格上限：一轮流程可能因重定向发出多条 HTTP 请求；反过来，DNS 或取连接在发送前就失败时，一条请求都没有。只有额外假设每轮至多发送一次、且没有重定向或其他传输层重发，才能把 9 当成发送上限。

重试层叠会同时放大等待时间、重复成本和额度消耗（多层调用链上的乘法放大见[为什么只能让一层重试？](../../engineering-foundations/services/deadlines-retries-and-unknown-outcomes.md#为什么只能让一层重试？)），所以最好只保留一个重试所有者：要么关闭 SDK 自动重试由应用统一负责，要么只用 SDK 的重试并让应用不再叠加。若要按错误码精细决定（例如账户额度类 429 应停止），通常由应用负责更合适，因为 SDK 未必区分这些错误码。要对每条实际发送做 RPM/TPM 准入，计数和闸门就必须覆盖内部重试和重定向的发送位置；只预留一个保守的总次数，保证不了正确的时间窗额度。

SDK 能重新传一份请求体，只说明可以再发送。若端点会创建作业、触发外部工具或写入数据，还要核实重复发送会产生几次业务效果、有没有办法查结果。[退款请求超时后，怎样查清结果而不重复退款？](external-writes-and-reconciliation.md)

前一张图把请求交到 SDK，下一张图接在调用结束、释放本地槽之后。左下的临时错误分支如果允许重试，就带原 `D` 回到前图的额度准入。右下的超时或断线分支，先判断请求有没有可能发出，再决定该查哪个远端状态。若 SDK 前一轮可能已经发出，最后一轮的连接池超时只能说明最后一轮在本地等过。

![非流式调用或流读取完成并清理后，按成功、稳定错误、可重试错误或远端结果未知收尾](resources/model-api-results-and-retries.svg)

## 用例：一条报表问题遇到两秒 Retry-After

报表出队后，假设取得额度、槽并完成第一次请求又用了 30 ms。此时共花了 `70 + 30 = 100 ms`，离 `D` 还有 `150 - 100 = 50 ms`。响应是一个临时 429，`Retry-After: 2` 要求至少再等 2 秒。`2,000 ms > 50 ms`，所以本次等待结束为“暂未完成”，只发过一次。后台索引按自己的时间预算和供应商额度继续处理那 40 个文本块。

嵌入向量任务若发出请求后读超时，可以按本地文本块编号 `chunk_id` 查是否已有向量。若本地没有，就还有一块索引待补。应用可以重算这块向量，并承担可能的重复计费。原请求在远端是否完成仍是未知。

下列轨迹由文末假客户端复算。`Retry-After` 那一行直接从 50ms 剩余预算开始，不模拟前面的 100ms。每次 `create` 只算一次模拟客户端调用，不模拟真实 HTTP 或 SDK 内部重试：

| 轨迹 | 模拟调用数 | 应用结果 |
|---|---:|---|
| 临时 429 后成功，最多允许三次 | 2 | 第二次返回 |
| 连续 503，最多允许三次 | 3 | 不启动第四次 |
| `Retry-After=2s`，距 `D` 只剩 `0.05s` | 1 | 等不起退避，不启动下一次 |
| 请求开始后调用方取消 | 1 | 传播取消，不启动下一次 |
| 总预算 `10ms`，底层收到取消后再清理 `40ms` | 1 | 约 `50ms` 才交回本地控制权；拒收迟到结果 |

最后一行说明协作式取消不是硬实时中断：界面在 `D` 停止等待，与本地清理结束，是两个不同的时点。

## 取消或断线后，远端处于什么状态？

任务还没发送时，可以把它从队列移出，按协调器的规则归还本地预留。已经发出时，应用仍可停止本地等待和后续重试。若还想读取、取消或重放远端工作，要分别查看端点提供的操作。

远端若支持查或取消，通常要提供它分配的响应或作业 ID。`chunk_id` 只能找回应用自己的向量，排障用的请求 ID 也要看接口是否接受它来读取结果。流若已显示部分内容就断开，先把已有内容标为中断。持有远端响应标识、已保存事件位置且端点支持续流时，才能接着读取同一轮生成。重新生成的文本应作为一次独立结果处理。

排障时用逻辑任务 ID 关联应用尝试数、可观测的 SDK 请求轮数和实际 HTTP 发送数，同时记录可查到的请求或作业 ID、终态和状态查询结果。首段内容的交付时刻按用户可见的正文统计，日志记录时刻即可。`chunk_id` 和文档版本留在索引的结果映射里。

## 实例：OpenAI API 与 Python SDK `v3.49.0`

本节按 OpenAI 文档与 Python SDK `v3.49.0` 说明具体契约。OpenAI 的 Rate limits 指南对适用 `max_tokens` 的请求，用字符数估算输入，再取输入估值和输出上限的较大者作速率计量。Responses 用的是 `max_output_tokens`，应查目标端点的计量说明和响应头来设置预留。

### 错误码怎样对应到分类

OpenAI 文档把 429 `rate_limit_error` / `slow_down` 定义为流量增加过快，把 503 `service_unavailable_error` / `server_is_overloaded` 定义为模型暂时过载。JSON 里的 `error.type` 和 `error.code` 要分开读：

| OpenAI 响应 | 对应上文的类别 |
|---|---|
| HTTP 429；普通请求数或词元速率暂时超限 | 临时限流 |
| HTTP 429；`error.type=rate_limit_error`；`error.code=slow_down` | 临时限流；可能发生在 RPM/TPM 数字以内 |
| HTTP 503；`error.type=service_unavailable_error`；`error.code=server_is_overloaded` | 服务端临时过载 |
| HTTP 429；`error.code` 如 `credit_balance_exhausted`、`organization_spend_limit_exceeded`、`project_spend_limit_exceeded`、`organization_usage_limit_exceeded` | 账户或用量限制，停止自动重试；实际 `error.type` 以响应体为准 |
| HTTP 400、401、403 等 | 稳定错误 |

### SDK 的阶段超时与内部重试

OpenAI Python SDK `v3.49.0`（2026-11-10 发布）的默认超时对象是 `httpx2.Timeout(600, connect=5.0)`，默认 `max_retries=2`。600 秒不是整项业务等待的上限：connect 限制建连，read/write 限制等待下一个数据块，pool 限制取连接。SDK 提供的默认客户端类还设置了连接池上限和 `follow_redirects=True`；若传入自己创建的 HTTPX2 客户端，要核实它自己的配置。

该版本按响应状态和 `x-should-retry` 头决定是否重试，还会检查请求体能否安全重发并参考 `Retry-After`。没有 `x-should-retry: false` 覆盖时，它会重试连接错误、SDK 捕获的传输超时、HTTP 408、409、429 和 5xx，但不替应用解释 429 的 `error.code`，所以账户额度类 429 也可能触发内部重试。服务端要求的等待超过 120 秒时，SDK 跳过重试。`max_retries=2` 意味着最多三轮请求流程，加上默认跟随重定向，这正是上文 `3 × 3 = 9` 只是“轮次”而非发送上限的原因。

### 离线向量任务何时改用 Batch？

想尽快拿到 40 个手册块的向量时，可用同步的 `POST /v1/embeddings` 合批，减少请求数，仍须遵守单条和整批的词元上限。若同步任务占着在线报表也要用的本地槽，离线工作长时排队就需要另行调度。

离线工作能接受更晚拿结果时，可以把同一批向量输入交给 Batch API。提交的是 JSON Lines (JSONL)文件，每行一项请求，并带作业内唯一的 `custom_id`。保存 `batch_id`，以后用它查作业进度，再从 `output_file_id` 和 `error_file_id` 读取结果。结果可以乱序，先用 `custom_id` 找回原请求行，再按行内输入的位置配回每一块。比如 `ci-part-a` 依次提交了 `handbook-17`、`handbook-18`，则 `response.body.data[].index=0` 配第一个块，`index=1` 配第二个块。

Batch 有独立于同步端点的速率池和待处理词元限制，当前完成窗口为 24 小时，过期时未完成的请求会取消。如果创建 Batch 的响应丢了，作业仍可能存在。应用可以事先保存上传的 `input_file_id`，把任务标记写进 Batch 的 `metadata`，之后按文件和标记列举作业对账。这些字段只提供查找线索，暂时查不到时应继续核实。取消要用 `batch_id` 调用取消端点，状态可能停在 `cancelling` 最多 10 分钟。已完成的行仍要从输出和错误文件核对。

### Responses 的读取、取消与续流

短时限的报表可以直接用同步响应，通过终止连接请求取消。只要响应仍被保留，就可凭 `response_id` 读取它。需要把较长的生成交成可独立查询或取消的作业时，可以用 `background=true`。应用保存 `response_id`，用它轮询或调用 `/v1/responses/{response_id}/cancel`，并自行管理用户等待时限。

若还要续读后台流，创建时须同时设置 `background=true, stream=true`。从 `response.created` 记下 `event.response.id`，每处理一个有效事件再保存其 `sequence_number`，keepalive (保活事件)跳过。断线后持这个 ID 和最后已处理位置，通过 `stream=true&starting_after=<最后处理序号>` 继续读。这个位置属于供应商的流，应用向浏览器交付时还要维护[自己的事件游标](disconnect-cancel-and-user-input.md#重连后怎样回到同一个运行？)。后台模式的首词元时延可能较高，读取和续流也受项目的存储设置约束。普通同步响应只能按其读取契约取结果。

## 可选：用假客户端复算应用尝试和截止边界

> [!example]- 完整可运行的异步假客户端（CPython 3.11.13 实跑）
> 假客户端复算上表的应用尝试次数和截止边界。测试轨迹关闭抖动，所以每次退避时长可以直接复算。错误是否可重试由预设响应标明，单次传输超时抛出 `OutcomeUnknown` 并停止。适配器把有效的 `Retry-After` 转成秒数，缺失或无效时传 `None`。
>
> ~~~python
> import asyncio
> import random
>
>
> class ApiError(Exception):
>     def __init__(self, status, error_type, code, *,
>                  retry_after_s=None, retryable=False):
>         super().__init__(f"{status} {error_type} {code}")
>         self.status = status
>         self.error_type = error_type
>         self.code = code
>         self.retry_after_s = retry_after_s
>         self.retryable = retryable
>
>
> class DeadlineExceeded(Exception):
>     pass
>
>
> class OutcomeUnknown(Exception):
>     pass
>
>
> class LateResponse(Exception):
>     pass
>
>
> class FakeAPI:
>     """调用计数是模拟的客户端调用数，不是真实 HTTP 数。"""
>     def __init__(self, outcomes):
>         self.outcomes = list(outcomes)
>         self.simulated_calls = 0
>
>     async def create(self, payload):
>         self.simulated_calls += 1
>         await asyncio.sleep(0)
>         if not self.outcomes:
>             raise AssertionError("假客户端没有预设响应")
>         outcome = self.outcomes.pop(0)
>         if isinstance(outcome, BaseException):
>             raise outcome
>         return outcome
>
>
> class SlowCleanupAPI:
>     """模拟时限取消后仍需 40ms 本地清理才返回的客户端。"""
>     def __init__(self):
>         self.simulated_calls = 0
>
>     async def create(self, payload):
>         self.simulated_calls += 1
>         try:
>             await asyncio.sleep(10)
>         except asyncio.CancelledError:
>             await asyncio.sleep(0.04)
>             return {"late": True}
>
>
> def reject_external_cancel(task, timeout_scope=None):
>     """区分调用方取消与当前 timeout_at 自己发出的那一次取消。"""
>     own_timeout_cancel = int(
>         timeout_scope is not None and timeout_scope.expired()
>     )
>     if task.cancelling() > own_timeout_cancel:
>         raise asyncio.CancelledError
>
>
> def ensure_may_send(deadline, *, loop, task):
>     """应用级检查；SDK 内逐 HTTP 发送须由传输层另行准入。"""
>     reject_external_cancel(task)
>     if loop.time() >= deadline:
>         raise DeadlineExceeded("D 已到，尚未发送")
>
>
> async def bounded_call(
>     client,
>     payload,
>     *,
>     deadline,
>     max_attempts,
>     attempt_timeout_s,
>     base_delay_s=0.05,
>     max_delay_s=1.0,
>     jitter_s=0.02,
>     rng=None,
> ):
>     if max_attempts < 1:
>         raise ValueError("max_attempts 必须至少为 1")
>     if attempt_timeout_s <= 0 or jitter_s < 0:
>         raise ValueError("时限须为正数，抖动不得为负数")
>
>     rng = rng or random.Random()
>     loop = asyncio.get_running_loop()
>     task = asyncio.current_task()
>     if task is None:
>         raise RuntimeError("需要在 asyncio Task 中运行")
>
>     for attempt in range(1, max_attempts + 1):
>         ensure_may_send(deadline, loop=loop, task=task)
>         now = loop.time()
>         attempt_deadline = min(deadline, now + attempt_timeout_s)
>         if now >= attempt_deadline:
>             raise DeadlineExceeded("D 已到，未开始下一次尝试")
>
>         timeout_scope = asyncio.timeout_at(attempt_deadline)
>         try:
>             async with timeout_scope:
>                 # 这是 SDK 方法入口 gate；内部重试/重定向须由传输层逐条准入。
>                 ensure_may_send(deadline, loop=loop, task=task)
>                 if loop.time() >= attempt_deadline:
>                     raise DeadlineExceeded("尝试时限已到，尚未发送")
>                 response = await client.create(payload)
>                 reject_external_cancel(task, timeout_scope)
>                 if (timeout_scope.expired()
>                         or loop.time() >= attempt_deadline):
>                     raise LateResponse("底层清理后返回迟到结果")
>                 return response
>         except asyncio.CancelledError:
>             # 外部取消在同一 Task 中传播，不启动后续尝试。
>             raise
>         except ApiError as exc:
>             # timeout_at.__aexit__ 已撤销自身取消，只检查外部取消。
>             reject_external_cancel(task)
>             if (timeout_scope.expired()
>                     or loop.time() >= attempt_deadline):
>                 raise LateResponse("超时后的错误不进入重试") from exc
>             if not exc.retryable or attempt == max_attempts:
>                 raise
>
>             remaining = deadline - loop.time()
>             if exc.retry_after_s is not None:
>                 # 该值已由适配器解析；负数归零，再加小抖动。
>                 delay = max(0.0, exc.retry_after_s)
>                 delay += rng.uniform(0.0, jitter_s)
>             else:
>                 backoff = min(
>                     max_delay_s,
>                     base_delay_s * (2 ** (attempt - 1)),
>                 )
>                 delay = backoff + rng.uniform(0.0, jitter_s)
>
>             if delay >= remaining:
>                 raise DeadlineExceeded(
>                     "剩余时间不足以等完退避后开始下一次尝试"
>                 ) from exc
>             await asyncio.sleep(delay)
>         except TimeoutError as exc:
>             # timeout_at.__aexit__ 已撤销自身取消，只检查外部取消。
>             reject_external_cancel(task)
>             # 本地请求可能已发出；超时不能证明远端未执行。
>             raise OutcomeUnknown("请求等待超时；远端结果未知") from exc
>
>     raise AssertionError("循环只会返回或抛出异常")
>
>
> def deadline_after(seconds):
>     return asyncio.get_running_loop().time() + seconds
>
>
> async def demo():
>     success_api = FakeAPI([
>         ApiError(
>             429, "rate_limit_error", "slow_down",
>             retry_after_s=0.001, retryable=True,
>         ),
>         {"chunk_id": "handbook-17", "embedding": [0.2, -0.1]},
>     ])
>     # 真实应用应在入队时创建 D；这里用很短的等待代表排队时间。
>     success_deadline = deadline_after(1.0)
>     await asyncio.sleep(0.001)
>     result = await bounded_call(
>         success_api,
>         {"text": "synthetic public CI rule"},
>         deadline=success_deadline,
>         max_attempts=3,
>         attempt_timeout_s=0.5,
>         jitter_s=0,
>     )
>     print("recovered:", result,
>           "模拟客户端调用:", success_api.simulated_calls)
>
>     failed_api = FakeAPI([
>         ApiError(503, "service_unavailable_error",
>                  "server_is_overloaded", retryable=True),
>         ApiError(503, "service_unavailable_error",
>                  "server_is_overloaded", retryable=True),
>         ApiError(503, "service_unavailable_error",
>                  "server_is_overloaded", retryable=True),
>     ])
>     try:
>         await bounded_call(
>             failed_api, {"text": "synthetic public CI rule"},
>             deadline=deadline_after(1.0), max_attempts=3,
>             attempt_timeout_s=0.5, base_delay_s=0.001,
>             max_delay_s=0.01, jitter_s=0,
>         )
>     except ApiError as exc:
>         print("failed:", exc,
>               "模拟客户端调用:", failed_api.simulated_calls)
>
>     retry_after_api = FakeAPI([
>         ApiError(429, "rate_limit_error", "slow_down",
>                  retry_after_s=2, retryable=True),
>     ])
>     try:
>         await bounded_call(
>             retry_after_api, {}, deadline=deadline_after(0.05),
>             max_attempts=3, attempt_timeout_s=0.5, jitter_s=0,
>         )
>     except DeadlineExceeded as exc:
>         print("retry-after:", type(exc).__name__,
>               "模拟客户端调用:", retry_after_api.simulated_calls)
>
>     class SlowAPI:
>         def __init__(self):
>             self.simulated_calls = 0
>             self.started = asyncio.Event()
>
>         async def create(self, payload):
>             self.simulated_calls += 1
>             self.started.set()
>             await asyncio.sleep(10)
>
>     slow_api = SlowAPI()
>     slow_deadline = deadline_after(1.0)
>     task = asyncio.create_task(
>         bounded_call(
>             slow_api, {}, deadline=slow_deadline,
>             max_attempts=3, attempt_timeout_s=0.5,
>         )
>     )
>     await slow_api.started.wait()
>     task.cancel()
>     try:
>         await task
>     except asyncio.CancelledError:
>         print("cancelled locally; simulated calls:",
>               slow_api.simulated_calls)
>
>     late_api = SlowCleanupAPI()
>     late_deadline = deadline_after(0.01)
>     started_at = asyncio.get_running_loop().time()
>     try:
>         await bounded_call(
>             late_api, {}, deadline=late_deadline,
>             max_attempts=3, attempt_timeout_s=0.5,
>         )
>     except LateResponse as exc:
>         elapsed_ms = (
>             asyncio.get_running_loop().time() - started_at
>         ) * 1000
>         print("late result rejected:", type(exc).__name__,
>               "local wait ms:", round(elapsed_ms),
>               "模拟客户端调用:", late_api.simulated_calls)
>
>
> if __name__ == "__main__":
>     asyncio.run(demo())
> ~~~
>
> 实跑的五条轨迹依次调用 2、3、1、1、1 次。`retry-after` 抛出 `DeadlineExceeded`，`late result rejected` 这次在第 55 ms 返回，约是 10 ms 预算加 40 ms 清理，另有调度开销。示例在模拟排队之前调用 `deadline_after()`，体现的是在入口建立 `D` 并传过各等待层。

## 模型调用有界之后，运行本身还要被可靠领取

回到退款助手，模型调用只把这一步的结果交给当前 attempt。若调用超时，仍由持有 lease 的 worker 按运行规则决定写下错误、重试安排还是其他进度。下一章回到客户提交的时刻，说明[这个 worker 怎样领取运行，换人时怎样接手](accepting-queuing-and-claiming-runs.md)。手册向量怎样进入索引、调用花费怎样算进成功任务，另见[检索一章](../context/rag-indexing-and-retrieval.md)和[单位成本一章](../evaluation-and-release/model-selection-and-unit-cost.md)。

> [!info]- 来源
> - **同步向量与报表端点**（“两类工作怎样争用同一条调用链”）。OpenAI，[Create embeddings](https://developers.openai.com/api/reference/resources/embeddings/methods/create) 与 [Create a model response](https://developers.openai.com/api/reference/resources/responses/methods/create)，在线 API 参考，核对于 2026-11-12；核实 `POST /embeddings` 与 `POST /responses` 的创建接口和请求参数。没有按应用自定义 `chunk_id` 读取同步结果的接口。
> - **RPM/TPM、限额作用域、`Retry-After`、退避与预留估算**（“把速率额度换算成可复算的上限”“哪些错误值得重试”）。OpenAI，[Rate limits](https://developers.openai.com/api/docs/guides/rate-limits)，核对于 2026-11-12，“How do these rate limits work?”“Rate limits in headers”“Retrying with exponential backoff”“Reduce the `max_tokens` to match the size of your completions”。限额可按模型、项目和组织生效，失败请求可能计入每分钟额度，适用 `max_tokens` 的估算取输入估值和输出上限中的较大者；本文没有据此推断 `max_output_tokens` 在所有 Responses 调用中的计量。
> - **429 与 503 的字段及账户额度错误**（“实例：错误码怎样对应到分类”）。OpenAI，[Error codes](https://developers.openai.com/api/docs/guides/error-codes) 与上述 Rate limits，核对于 2026-11-12。
> - **SDK `v3.49.0` 的超时、重试、请求体与默认 HTTP 客户端**（“实例：SDK 的阶段超时与内部重试”“重试为什么只能由一处负责”）。OpenAI Python SDK [release `v3.49.0`](https://github.com/openai/openai-python/releases/tag/v3.49.0)（2026-11-10）、[`v3.49.0` README](https://github.com/openai/openai-python/blob/v3.49.0/README.md)、[`_constants.py`](https://github.com/openai/openai-python/blob/v3.49.0/src/openai/_constants.py)、[`_base_client.py`](https://github.com/openai/openai-python/blob/v3.49.0/src/openai/_base_client.py)、[HTTPX2 migration notes](https://github.com/openai/openai-python/blob/v3.49.0/httpx2.md)。源码常量为默认 `Timeout(600, connect=5.0)`、`max_retries=2`、`MAX_RETRY_AFTER_DELAY=120`；默认 HTTPX2 客户端跟随重定向；重试判断检查状态、`x-should-retry`、可重发请求体和 `Retry-After`。
> - **HTTPX2 的阶段超时与连接池**（“怎样让所有等待共用一个截止时间”“一次尝试要过哪几道边界”）。Pydantic，[Timeouts](https://pydantic.dev/docs/httpx2/advanced/timeouts/)、[connection pool limits](https://pydantic.dev/docs/httpx2/httpcore2/connection-pools/)、[async client](https://pydantic.dev/docs/httpx2/guides/async/)，核对于 2026-11-12；pool、connect、read、write 分别配置，read/write 是等待下一个数据块的时限。
> - **`asyncio` 的单调时钟、绝对超时与协作式取消**（调用边界、截止时间、假客户端）。Python 3.11 [事件循环的 `loop.time()`](https://docs.python.org/3.11/library/asyncio-eventloop.html#asyncio.loop.time) 和 [`asyncio.timeout_at`](https://docs.python.org/3.11/library/asyncio-task.html#asyncio.timeout_at)。`wait_for` 会等待子任务实际取消，总等待可能超过时限。取消竞态参考 CPython [#86296](https://github.com/python/cpython/issues/86296) 与 [Python 3.11.18 `asyncio/tasks.py`](https://github.com/python/cpython/blob/v3.11.18/Lib/asyncio/tasks.py#L438)。示例在 CPython 3.11.13 实跑。
> - **Batch 作业、结果映射与取消**（“实例：离线向量任务何时改用 Batch”）。OpenAI，[Batch API](https://developers.openai.com/api/docs/guides/batch)、[Cancel batch](https://developers.openai.com/api/reference/resources/batches/methods/cancel)，核对于 2026-11-12；JSONL 每行一个请求，`custom_id` 标识请求行，输出行的 `response.body.data[].index` 是请求内的输入位置；Batch 有独立限额、24 小时完成窗口，取消后可处于 `cancelling` 最多 10 分钟。
> - **Batch 创建响应丢失后的对账线索**（同上）。OpenAI，[Create Batch](https://developers.openai.com/api/reference/resources/batches/methods/create) 与 [List Batches](https://developers.openai.com/api/reference/resources/batches/methods/list)，核对于 2026-11-12；创建接受 `input_file_id` 与 `metadata`，列表返回这些字段。用它们匹配应用任务是本文的对账设计，不是 API 的去重承诺。
> - **Responses 的读取、后台取消与续流**（“实例：Responses 的读取、取消与续流”）。OpenAI，[Background mode](https://developers.openai.com/api/docs/guides/background)、[Retrieve response](https://developers.openai.com/api/reference/resources/responses/methods/retrieve)、[Cancel response](https://developers.openai.com/api/reference/resources/responses/methods/cancel)、[Conversation state](https://developers.openai.com/api/docs/guides/conversation-state)，核对于 2026-11-12；读取已保留的 Response 不限后台模式，后台取消端点只适用于 `background=true`，`background=true, stream=true` 可按事件序号续流，keepalive 不推进游标，保留取决于项目存储设置。
> - **`Retry-After` 字段**（“哪些错误值得重试”）。IETF，[RFC 9110 §10.2.3](https://www.rfc-editor.org/rfc/rfc9110.html#section-10.2.3)，2022；定义服务端给出的最早等待时间。
> - **阶段超时遗漏端到端开销、重试放大与退避**（“怎样让所有等待共用一个截止时间”“重试为什么只能由一处负责”）。AWS，[Timeouts, retries, and backoff with jitter](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/)，“Timeouts”“Retries and backoff”“Jitter”。150ms 是本章的教学时限。
