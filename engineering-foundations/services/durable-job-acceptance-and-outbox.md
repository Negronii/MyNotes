# 耗时任务怎样被持久受理，并保证一定会被唤醒？

上一章从调用方一侧看导出请求：202 丢了，用 `export-demo-415` 重放就能取回 `job-demo-731`。本章换到服务一侧，回答什么工作值得做成后台 job，返回 `202 Accepted` 前要持久化什么，以及进程重启后怎样继续通知 worker (工作进程)。

## 这份工作需要做成后台 job 吗？

先问同步能不能做完。如果一次有界读取能稳定地在调用方 deadline (截止时间) 和尾延迟目标内完成，同步接口只需校验、读取、返回 CSV，不需要状态表、队列、重试和结果清理。只有出现下面任一情况，持久 job 才值得它带来的复杂度：

- 工作可能超出单个请求的时间预算；
- 浏览器断线后工作仍须继续，之后还要能查进度、拿结果；
- 工作需要和 API 进程的执行资源隔离，不能占着处理 HTTP 请求的线程和连接。

还有一条中间路线：在请求里直接流式返回 CSV。它和持久 job 是两种生命周期：

| | 请求内流式响应 | 持久 job |
| --- | --- | --- |
| 资源占用 | 正文发完之前一直占着连接、游标和处理资源 | API 只占受理事务那一小段；执行资源归 worker |
| 断线之后 | 已做的读取作废，不留下可查询的结果 | job 继续，之后可查状态、下载结果 |
| 谁让上游慢下来 | 请求自己的 deadline 和流背压 | 受理前的准入检查（见[容量章](capacity-admission-and-backpressure.md)） |
| 适合 | 小而快、可以整份重来的结果 | 慢、大、必须可恢复的结果 |

流式响应的资源何时释放（例如 FastAPI 的 `yield` 依赖要覆盖整个正文发送），见[异步 FastAPI 接口为什么仍会阻塞](../runtime/python-asyncio-and-fastapi.md)；背压怎样逐段传回源头，见[流怎样把“慢下来”传回源头](../runtime/stream-backpressure-and-partial-output.md)。

任务的进度、输入和结果保存在数据库里，重连的用户可以按 job ID 查询。队列只送唤醒消息，生成能力仍取决于 worker 和下游资源。

## 201 和 202 承诺的是不同的事

创建命名视图 `Weekly` 时，`201 Created` 的 `Location` 指向已经保存好的新视图。资源已创建和所有后续工作完成是两个时间点。即使新资源有字段 `status: "queued"`，`201` 说的也仍是这个资源已经创建。见[API 契约的视图示例](api-contracts-errors-and-evolution.md#契约约定什么)。

本例的 `POST /v1/accounts/acct-17/reports` 受理的是一次导出请求。`202 Accepted` 表示服务接受了待处理的工作，最终可能失败。响应里的 `Location` 指向 job 的状态地址。用户稍后沿这个地址查状态，成功之后才有 CSV 下载地址可用。

## 受理之前要检查什么？

API 先确认自己的输入够不够建立一条可执行的任务。`acct-17` 来自路径，报表 42 和时间范围来自正文，需要分阶段核对。任何一项不通过，就在创建 job 之前拒绝。请求错误的检查顺序见[API 契约章](api-contracts-errors-and-evolution.md#多个错误同时成立时先报哪个)。

1. **认证与授权。** 认出当前主体并查他在 `acct-17` 的成员关系。解析到 `reportId` 后，再核对该主体对报表 42 的 `report:export`。授权的完整步骤见[服务怎样逐次确认主体能做这个动作](per-request-authorization.md)。
2. **范围与上限。** 时间范围、格式、预计页数。本例每个 job 最多读 12 页；如果从参数就能判断会超过 12 页，在受理前拒绝。
3. **参数规范化。** 把影响执行的参数整理成规范形式（例如统一期间写法、去掉无关字段），再据此计算请求指纹。指纹只用于比较“是不是同一个意图”，worker 执行所需的参数另存在 job 行里。

执行期还有两条边界在这里一并约定：读到第 12 页仍未读完，worker 提交一个明确的失败，而不是无限分页；页数上限管不住单次 I/O 的无限等待，所以每页读取和对象上传各自要有强制执行的 deadline。

## 202 之前必须提交什么？

把后台函数放进 API 进程的内存队列也能很快返回 `202`，但进程一重启，用户拿着状态地址也查不到任务。只把任务存进数据库仍有缺口，API 可能刚提交就崩溃，来不及通知 worker。因此这笔事务既要存 job，也要在 transactional outbox (事务发件箱) 留一条可恢复的唤醒记录。同时要为新工作占一个等待槽，限制已经受理、尚未领取的任务轮次。三项一起落定，API 才能回应 `202`。

受理事务按顺序做四件事：

~~~text
BEGIN
  1. 插入 job 身份：(account_id, principal_id, idempotency_key) 唯一，附请求指纹
     → 唯一约束说这不是新意图：回滚，新事务读胜者（同指纹返回原 job，异指纹报冲突）
  2. 只有新意图才继续：锁定全管线共享的额度行，扣 1 枚速率令牌、占 1 个等待槽
     → 令牌或等待槽不足：回滚，在 202 之前拒绝（429 / 503）
  3. 补齐 job：规范化参数、status = 'queued'、attempt = 0、available_at = 数据库当前时间
  4. 插入 outbox 意图：新的 intent_id、job_id、state = 'pending'
COMMIT  → 只有收到提交成功，才返回 202 + Location: /v1/jobs/job-demo-731
~~~

三处细节分别由别的章节负责：

- 第 1 步的唯一裁决和“败方整笔回滚、新事务回查”，是主线三的结论，见[两个请求争夺最后一件库存时怎样只预留一次](../data/conditional-writes-and-idempotent-records.md)。同键重放不创建第二个 job，也不再扣令牌、不再占槽。
- 第 2 步为什么必须是一条共享的额度行，以及 429 与 503 怎样区分，见[一条异步管线能接多少工作](capacity-admission-and-backpressure.md)。
- 如果 `COMMIT` 发出后没收到结果，API 不能假定成功，也不能宣称失败；客户端用原幂等键重放即可，唯一键会把重放和可能已提交的记录对应起来（见[上一章](deadlines-retries-and-unknown-outcomes.md)）。

![新请求经过认证、授权和范围限制后，在 job、outbox 与等待槽同事务提交后才返回 202](resources/system-design-admission.svg)

图里只画了首次受理成功的路径。受理成功后的响应：

~~~http
HTTP/1.1 202 Accepted
Location: /v1/jobs/job-demo-731
Content-Type: application/json

{"jobId":"job-demo-731","status":"queued","cancelRequested":false,"statusUrl":"/v1/jobs/job-demo-731"}
~~~

## 数据库和消息代理之间的缺口怎样补上？

若只有本服务的 worker、数据库也承受得住轮询，可以[直接从 job 表领取](job-claims-leases-and-fencing.md#变体：直接把%20SQL%20表当队列)。本例另用 message broker (消息代理，下文 broker) 分发唤醒消息，让 worker 不必靠频繁查表发现工作。加了 broker 后，数据库提交与发布成为两次独立操作。只在 API 里依次做这两件事，就会留下 dual write (双写) 缺口。

| 顺序 | 中途崩溃的后果 |
| --- | --- |
| 先提交 job，再直接发消息 | 进程在两步之间崩溃，数据库留下 job，却没有可重试的通知记录 |
| 先发消息，再提交 job | 事务回滚后，消息指向一个不存在的 job |

outbox 沿用数据库受理和 broker 投递，在受理事务的第 4 步多存一条待发意图。独立的 relay (中继) 要扫描这些记录，发布后再回写状态。

有了持久意图，中继重启后可以继续投递。最终发出仍要靠中继持续重试和 broker 恢复接收。若中继在 broker 已接收、自己还没回写状态时崩溃，也可能把同一意图再发一次。所以：

- **消息会重复。** worker 必须依据数据库里的 job 状态做条件领取来去重，不能假设每条消息只投递一次（见[下一章](job-claims-leases-and-fencing.md)）。
- **发布成功不代表已处理。** relay 只有按所选 broker 的契约核实发布结果、路由和持久性之后，才把意图标为已发布；即使如此，这也只说明 broker 收下了消息，不说明 worker 收到、处理或完成。三种确认各证明什么，见[发布确认、消费者确认和业务完成各证明什么](queue-delivery-and-acknowledgement.md)。
- **消息只带稳定的 job ID。** 不把原始请求正文或敏感筛选条件塞进消息；worker 需要的规范化参数在 job 行里，worker 拿到 ID 后去数据库读。

outbox 只保证本地意图不丢。它不替远端系统去重：如果 worker 之后还要调用外部服务，重复与未知结果的处理见[远端副作用的决策表](deadlines-retries-and-unknown-outcomes.md#远端副作用超时后，什么时候可以重发？)。

## job 状态机与 outbox 各有自己的生命周期

刚受理时，`job-demo-731` 是 `queued`，还没有启动任何 attempt (执行尝试)。worker 领取后编号从 0 变为 1，任务进入 `running`。下面的图沿 job 行追踪领取、重排和三个终态。箭头上写着同一次事务完成的配套修改。比如从 `queued` 到 `running`，数据库里的等待槽就在领取时归还。

~~~mermaid
stateDiagram-v2
    [*] --> queued : API 受理事务提交<br/>占等待槽，插入 pending 意图
    queued --> running : worker 条件领取<br/>attempt + 1，写租约，归还等待槽
    running --> queued : worker 重试或恢复器重排<br/>预留等待槽，新 available_at，新 outbox 意图
    queued --> cancelled : API 取消<br/>归还等待槽（只还一次）
    running --> cancelled : 已有 cancel_requested<br/>由当前 attempt 或恢复器提交
    running --> failed : 不可重试错误、attempt 用尽或重排无槽<br/>authorization_revoked / attempts_exhausted / capacity_exhausted
    running --> succeeded : 当前 attempt 条件提交<br/>结果引用 + report.ready 意图同事务
    note right of running
        cancel_requested 是 running 上的标志，不是状态
    end note
~~~

每条边都是一次条件写入：条件里带着写入者看到的状态，离开 `running` 的边还带 attempt，后到者更新零行。领取的条件与栅栏见[下一章](job-claims-leases-and-fencing.md)，重排、取消与恢复器的判断顺序见[收尾一章](job-retries-cancellation-and-cleanup.md)。各状态在行上留下的事实：

| 状态 | 持久字段与对外表现 |
| --- | --- |
| `queued` | 持有一个等待槽；`available_at` 到了才能领取。唤醒消息此刻可能还在 outbox 里，也可能已进入 broker |
| `running` | 等待槽已归还；当前 attempt (执行尝试) 编号和 lease (租约) 到期时间已写入 |
| `succeeded` | 当前 attempt 的私有结果对象引用 |
| `failed` | 有限错误码，如 `authorization_revoked`、`attempts_exhausted`、`capacity_exhausted` |
| `cancelled` | 不暴露结果对象 |

另外几条不变的规则：

- 每个 job 最多 3 次 attempt，包含首次领取，即最多两次重试。这个上限在受理时写进 job 行（`max_attempts = 3`），之后改部署配置不能悄悄改变已有 job 的上限。
- job 行至少保存：job ID、账户与原请求主体、`report_id`、规范化参数、请求指纹与幂等键、创建时间、`max_attempts`、当前 attempt、租约到期时间、`available_at`、是否持有等待槽、`cancel_requested`、终态与成功时间、结果到期时间、私有结果引用、有限错误码。
- 所有时间判断用数据库时钟。首次受理时 `available_at` 取数据库当前时间；延迟重试时保存退避到期的时刻。relay 和 worker 用同一个时间基准，不各自看本地时钟。

上一张图跟踪 job。下面只跟踪每一轮排队产生的唤醒意图。假如 `job-demo-731` 的第一次唤醒已经发布，relay 等回执时它被 worker 领走并重排。若重排只是把同一行改回 `pending`，上一轮迟到的回执就可能把这轮也标成已发。所以新排队轮次沿用同一个 job ID，另插一个带新 `intent_id` 的意图。成功时的 `report.ready` 是另一条意图，供通知方对外告知结果就绪。

~~~mermaid
stateDiagram-v2
    direction LR
    [*] --> pending : 首次受理或每次重排<br/>插入新的 intent_id
    pending --> published : relay 核实发布结果后<br/>以 intent_id 和 pending 为条件回写
    published --> [*] : 过了审计与排障保留期<br/>按策略删除
~~~

relay 的回写语句：

~~~sql
UPDATE report_outbox
SET state = 'published', published_at = clock_timestamp()
WHERE intent_id = :intent_id AND state = 'pending';
~~~

这样，上一轮意图迟到的发布回执只会改它自己那一行，不会把新一轮的意图误标为已发布。这种“按身份条件回写”是栅栏原理的一个实例，原理本身在[怎样保证一个任务同一时刻只由一个 worker 推进](job-claims-leases-and-fencing.md)讲。

清理也按各自的生命周期：未发布的意图必须保留，不能和结果对象用同一个删除条件。

## 状态、取消、结果与保留期怎样约定？

调用方之后通过三个端点和 job 打交道，每个端点都按当前调用者重新授权：

- `GET /v1/jobs/job-demo-731`：返回持久状态和有限错误码。
- `DELETE /v1/jobs/job-demo-731`：表达“请求停止”，不代表计算已经停止。运行中的 job 可以继续显示 `running`，同时带 `cancelRequested: true`。取消和领取、和成功提交怎样竞争，见[任务失败、被取消或 worker 失联后怎样收尾](job-retries-cancellation-and-cleanup.md)。
- `GET /v1/jobs/job-demo-731/result`：只有 `succeeded` 且结果仍在保留期内才允许下载。

保留期分两层，解决不同问题：

| 记录 | 本例保留期 | 计时起点 | 到期之后 |
| --- | --- | --- | --- |
| 结果对象 | 7 天 | 成功事务用数据库时钟写入 `succeeded_at`，同次写入 `result_expires_at = succeeded_at + 7 天`，提交后一同生效 | job 仍是 `succeeded`，下载端点返回 `result_expired`，同一幂等键仍指向原 job |
| job 行与最小幂等映射 | 14 天 | 每种终态都写 `terminal_at`，从这里起算 | 不再提供重放保证；若仍要拒绝这个旧键，只能保留一条墓碑 |

例如成功后第 8 天，客户端用原键重放仍能找到 `job-demo-731`。状态是 `succeeded`，下载端点会回 `result_expired`。留出这段时间是为了让调用方在文件删除后仍能辨认原操作。到 14 天的保留期结束后，按重放窗口外的约定处理。见[去重要覆盖多长时间](deadlines-retries-and-unknown-outcomes.md#去重要覆盖多长时间？)。

最后一条容易漏掉：job 的 `status` 和 `attempt` 只描述执行过程。如果产品要告诉用户“这份报表是截至哪个时点的数据”，就要另存数据水位或快照语义作为结果元数据；给查询加一个时间过滤，并不能保证 12 页分页读取都来自同一个快照（见[怎样无重复、无遗漏地分页读取一个还在变化的集合](../data/keyset-pagination-and-snapshots.md)）。

## 本章产出与下一步

受理提交后，`job-demo-731` 带着一个等待槽和一条待发唤醒意图。relay 可以把只带 job ID 的消息发给 broker。多个 worker 收到它时，由谁把 `queued` 推成 `running`，见[怎样保证一个任务同一时刻只由一个 worker 推进？](job-claims-leases-and-fencing.md)。

目录里的下一篇先看下游服务收到 `report.ready` 通知的一次交接。它从 job 成功之后开始，处理的是 HTTP 回调的受理。见[webhook 支线](webhook-delivery-and-verification.md)。

> [!info]- 来源
> - `202 Accepted` 表示已接受处理但未完成、不承诺最终成功；`201 Created` 表示资源已创建并可用 `Location` 指向它：[IETF RFC 9110](https://www.rfc-editor.org/rfc/rfc9110.html)，§15.3.3、§15.3.2，2022-06，核对于 2026-11-12。“job、outbox 与等待槽同事务提交后才回 202”是本例比 HTTP 通用语义更强的应用合同。
> - 数据库提交与消息发布的双写缺口、重复消息与消费者幂等：[AWS Prescriptive Guidance, Transactional outbox pattern](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/transactional-outbox.html)，核对于 2026-11-12。
> - 唯一约束、并发插入与 `ON CONFLICT` 的行为：[PostgreSQL 18, Index Uniqueness Checks](https://www.postgresql.org/docs/18/index-unique-checks.html)、[INSERT](https://www.postgresql.org/docs/18/sql-insert.html)，核对于 2026-11-12；数据库侧的完整论证在主线三。
> - 请求内流式响应与持久 job 的生命周期对照，依据 FastAPI 对 `StreamingResponse` 与 request scope 依赖的实测（FastAPI 0.128.0、Starlette 0.47.2，2026-11-12）；细节在 runtime 主线。
