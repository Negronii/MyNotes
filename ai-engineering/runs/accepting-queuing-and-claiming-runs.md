# 请求受理后，怎样保证任务最终被执行且不被两个 worker 同时推进？

客户提交订单 `O-73` 的退款请求后，服务可能在回执送达前重启，或者在拟方案时换 worker (工作进程)。回执丢了，要找回同一次提交。执行者失联了，要接上已经完成的步骤，并且只让一个 worker 有权写入下一步。本章沿用[退款案例](run-identity-and-authoritative-state.md)，从受理走到 `run-o73-1` 等客户确认 `Q-204`。上一章给了单次模型调用的时限，这里把调用所在的整个运行交给能够接手的 worker。

## 客户的提交怎样变成唯一的 `runId`？

若每次 `POST /runs` 都创建任务，服务已受理但 `202` 丢失时，客户重试就可能拿到第二个待审方案。客户端用 `Idempotency-Key` (幂等键) `cli-o73-1` 标明同一次提交。服务核验客户对订单的权限，再按调用者和键查找持久去重记录。记录里保存订单范围与 `request_digest`（规范化后的原始请求内容摘要），用来判断这次是否还在提交同一件事。

| 再次到达的提交 | 服务端的处理 |
|---|---|
| 同一调用者、同一范围、同一键、同一摘要 | 返回原来的 `run-o73-1`，不新建运行 |
| 同一调用者、同一键，但范围或摘要不同（例如改了订单或诉求） | 返回冲突；不能借用旧运行，也不能新建第二个动作 |
| 换了新键 | 可能创建第二个运行；去重只在客户端沿用原键时成立 |

`request_digest` 只识别原始请求。之后客户确认的退款方案另有 `plan_digest`，两者不能互相代替：同一个请求可能先后生成不同版本的方案。

这是应用为 `POST /runs` 定义的契约，适用于去重记录仍保留时的重试。两份相同提交并发到达，数据库用调用者与键的唯一约束裁决：先提交的一方建成 `run-o73-1`，另一方读回该记录并按上表核对。[唯一约束如何裁决并发写入](../../engineering-foundations/data/conditional-writes-and-idempotent-records.md) · [方法幂等和幂等键有什么不同？](../../engineering-foundations/services/deadlines-retries-and-unknown-outcomes.md#方法幂等和幂等键有什么不同？)

## 返回 `202 Accepted` 之前要存下什么？

只把任务放进内存就返回 `202`，进程退出后，客户手里的运行号就查不到任务。本例在一笔数据库事务里保存 `accepted` 的运行记录、指向它的去重记录，以及一条待发布的唤醒事件。保存待发消息的数据库表叫 outbox (事务发件箱)。这三项一起提交后，服务才回执。

```text
202 Accepted
{"runId": "run-o73-1", "status": "accepted"}
```

按 RFC 9110，`202` 表示请求已被接受处理，最终结果留待之后查询。本例返回的 `runId` 就是查询入口。若回执在路上丢了，客户端还可以凭原提交键[找回运行](disconnect-cancel-and-user-input.md#连受理回执都丢了，怎样找回运行？)。[201 和 202 各承诺什么？](../../engineering-foundations/services/durable-job-acceptance-and-outbox.md#201%20和%20202%20承诺的是不同的事)

## 运行记录写了，唤醒消息怎样保证发出去？

写完 `run-o73-1` 后再单独发队列消息，两步之间崩溃会留下已受理、却没人领取的运行。受理事务留下的 outbox 让发布器重启后还有一条待办可以补投。只靠数据库就能承担轮询时，也可以[直接从任务表领取](../../engineering-foundations/services/job-claims-leases-and-fencing.md#变体：直接把%20SQL%20表当队列)。

发布器先把仍处于 `accepted` 的运行改为可领取的 `queued`，再投递唤醒。消息带 `runId` 和领取前应看到的代次，首次为 `0`。发布器核实 message broker (消息代理)接收后，才把 outbox 标为已发布。

若在写成 `queued` 后、发布前崩溃，outbox 里还有待办，重启后可补投。若 broker 已接收、发布器还没标记已发布就崩溃，补投可能发出第二条唤醒。两条消息沿用同一个预期代次，由下一节的条件领取裁决。最终送达依赖发布器持续补投、broker 恢复接收。[数据库和消息代理之间的缺口怎样补上？](../../engineering-foundations/services/durable-job-acceptance-and-outbox.md#数据库和消息代理之间的缺口怎样补上？)

## worker 怎样领取运行，旧 worker 怎样被挡在外面？

短任务可以持行锁完成更新。拟退款方案还要等模型和网络，长时间占锁会拖住接手和取消。worker A 可以用一笔短事务取得限时的 lease (租约)，放锁后再做耗时工作。租约过期后，worker B 可以接手。数据库靠递增代次认出 A 的迟到写入。[任务领取、租约与栅栏](../../engineering-foundations/services/job-claims-leases-and-fencing.md)

收到第一次唤醒时，A 在一笔事务里核对运行仍为 `queued`、代次仍为 `0`、没有有效租约。都成立才写 `running`，把代次加一，取得 attempt 1 与有期限的租约。此后再收到带 `0` 的旧消息，即使运行重新排队，代次也已经变了。查租约要用拿到行锁之后的数据库实际时间，否则等锁时流逝的时间就漏算了。[租约要用数据库的时钟判断](../../engineering-foundations/services/job-claims-leases-and-fencing.md#租约要用数据库的时钟判断)

代次是 fencing token (栅栏令牌)。每次保存观察、检查点或推进状态时，A 都要在短事务里核对预期状态、代次 `1`、租约仍有效且运行未取消。条件失败就停止这次推进。这个检查只约束本地数据库，旧进程可能仍持有一份先前的发送许可，处理方式见[发送闸门](external-writes-and-reconciliation.md#发送前，闸门要核验什么？)。

## 一步做完后，先写检查点还是先确认消息？

检查点让下一次执行知道哪些步骤做过。consumer ACK (消费者确认)告诉 broker 可以收掉这次投递。先持久化接下来的处理安排，再确认当前消息，否则进程刚确认就挂掉时，broker 已无须重投，应用也没留下可靠的接手路径。[消费者何时可以确认消息？](../../engineering-foundations/services/queue-delivery-and-acknowledgement.md#consumer%20ACK%20的规则)

本例中，attempt 1 先保存 `call-r1` 读到的订单与资格。模型随后经 `call-r2` 提出退款，应用核验后拟出 `Q-204`，再用一笔条件事务保存方案及其 `plan_digest`、检查点和 `awaiting_approval` 状态，同时结束租约。这笔事务成功后，客户在任何设备上看到的都是同一个待审版本，客户的决定负责唤醒下一步，worker 就可以确认这条队列消息。

等待客户期间没有执行租约。确认当前版本时，应用保存确认和退款操作 `R-204`，同时改回 `queued`，另写一条唤醒。拒绝写 `rejected`，取消写 `canceled`。迟到、重复或针对旧版本的决定按已保存的状态处理。[确认怎样绑定一份不可变方案？](external-writes-and-reconciliation.md#确认怎样绑定一份不可变方案？)

如果 A 在保存 `call-r1` 后就崩溃，原消息可能重投。它还带着代次 `0`，而数据库已经是 `running`、代次 `1`。数据库里的检查点保存了工作进度，下一节的扫描器负责给接手者生成能领取这一轮工作的唤醒。

## 扫描器怎样处理租约过期的运行？

一条消息是否重投，由 broker 决定。一次执行能否接手，由数据库里的状态与租约决定。扫描器定期找已经到期的租约，在同一笔事务里复核观察到的代次、租约和运行状态，清除过期租约，并按下表安排下一步。已经登记发送意图的运行要去核对原退款，直接重跑可能再发一笔。[重试与恢复按什么顺序决定？](../../engineering-foundations/services/job-retries-cancellation-and-cleanup.md#重试与恢复按什么顺序决定？)

| 过期时的状态 | 扫描器的条件变更 | 之后由谁推进 |
|---|---|---|
| `running`，操作账本中没有任何发送意图 | 改为 `queued`，写普通 outbox | 执行 worker 原子领取下一 attempt，从检查点继续 |
| `effect_in_flight` | 保留原退款操作及其全部发送意图，改为 `effect_unknown`，写对账 outbox | 对账 worker 领取下一 attempt，只读查询 |
| `effect_unknown`、`provider_pending` 或 `cancel_requested` 中，对账 attempt 的租约过期 | 保持原状态，写一条新的对账 outbox | 下一个对账 worker 沿用原操作 |
| `awaiting_input`、`awaiting_approval` | 不处理：这两个挂起状态本来就没有执行 lease | 前者只由答复、超时或取消事务推进，后者只由确认、拒绝或取消事务推进 |

扫描器安排唤醒，由下一位 worker 在领取时增加代次。若原 attempt 抢先保存了 `awaiting_approval`，扫描器的恢复条件就不成立。下图演示 A 在拟方案前失联的变体。主案例里 A 顺利保存了方案，所以后文的 attempt 2 仍负责发送退款。

```mermaid
%%{init: {"sequence": {"actorMargin": 30, "width": 110, "noteMargin": 6, "mirrorActors": false}}}%%
sequenceDiagram
    participant MQ as 队列消息
    participant A as worker A
    participant DB as 运行记录<br/>run-o73-1
    participant B as worker B
    participant S as 扫描器
    MQ->>A: 唤醒 run-o73-1<br/>预期代次 0
    A->>DB: 条件领取：仍为 queued、<br/>代次为 0、无有效 lease
    Note over DB: running<br/>attempt 1<br/>lease 归 A
    A->>DB: 保存 call-r1 观察与检查点<br/>同一事务复核：running、<br/>代次 1、lease 有效、未取消
    Note over A: 停顿，租约到期<br/>进程仍可能醒来
    S->>DB: 条件恢复<br/>running<br/>lease 到期<br/>无发送意图
    Note over DB: queued，代次仍为 1<br/>清除过期租约<br/>写普通 outbox
    MQ->>B: 新唤醒<br/>预期代次 1
    B->>DB: 条件领取：仍为 queued、<br/>代次为 1、无有效 lease
    Note over DB: running<br/>attempt 2<br/>lease 归 B
    DB-->>B: 检查点里的 call-r1 观察<br/>接着拟方案
    A->>DB: 醒来后继续写入<br/>条件含“代次 = 1”
    DB-->>A: 条件不成立<br/>回滚并停止
```

对账 worker 也按消息中的预期代次领取，但核对的是对账分支及其租约。原消息重投或领取条件失败时，按[已持久化的后续安排](../../engineering-foundations/services/job-claims-leases-and-fencing.md#什么时候允许确认手上的消息？)决定能否确认投递。对账查不出结论时怎样保存下一步，见[保证不了安全重放时怎样收尾？](external-writes-and-reconciliation.md#保证不了安全重放时怎样收尾？)。

## 什么时候可以把运行记为 `failed`？

attempt 1 读订单时发现订单不存在，或生成方案反复违反格式而达到尝试上限，可以保存错误并结束为 `failed`，因为账本里还没有发送意图。已有意图时，是否能写失败取决于[支付方结果的证据](external-writes-and-reconciliation.md#提供方状态怎样映射回运行？)。

## 只被一个 attempt 推进之后，才轮到外部写入

`run-o73-1` 现在停在 `awaiting_approval`，检查点里已经有 `Q-204`。客户确认后，下一条唤醒会让 attempt 2 取得本地推进权。退款请求可能在本地失去响应后仍然生效，下一章从[保存退款操作和发送意图](external-writes-and-reconciliation.md)讲起。

> [!info]- 来源
>
> - **`202 Accepted` 只表示接受处理；`POST` 不是幂等方法**（“返回 `202 Accepted` 之前要存下什么”“客户的提交怎样变成唯一的 `runId`”）。IETF，[RFC 9110: HTTP Semantics](https://www.rfc-editor.org/rfc/rfc9110.html)，2022，§9.2.2（幂等方法与失败后重试）、§15.3.3（`202 Accepted`），核对日期 2026-11-06。`POST /runs` 的幂等键是应用契约，不是该 RFC 提供的保证。
> - **客户端重试标识、同键异参和写库后发布的失败窗口**（受理去重与 outbox）。AWS，[Making retries safe with idempotent APIs](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/)，“Same client request ID, different intent”，以及 [Transactional outbox pattern](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/transactional-outbox.html)，“Issues and considerations”。
