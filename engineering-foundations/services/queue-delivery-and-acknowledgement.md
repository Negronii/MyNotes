# 发布确认、消费者确认和业务完成各证明什么？

上一章里，B 提交了 `job-demo-731` 的结果。假如这时连接断了、broker 没看到 worker 的确认，它可能把同一条消息再投一次。要解释为什么再投也不会再做一份报表，需要分清 relay 向 broker 发布、worker 提交结果、worker 确认投递这三件事。先沿通用交接路径看证据，再用 RabbitMQ 4.4 说明具体做法。

## 三个事实，由三个不同的组件观察

下图追踪一次导出从受理到确认投递的交接。第 1、2、5 格分别标出持久受理、发布回执和业务提交的证据。第 4 格说明 worker 确认领取事务已提交后才开始执行，第 6 格是发给 broker 的消费者确认。右栏列出各段的观测信号，①–④ 对应后文的故障位置。

![交接链从 API 受理、relay 发布、broker 队列、worker 领取、成功提交到 ACK；每段标出证据与观测信号，四个红圈标出崩溃点](resources/queue-handoff-chain.svg)

publisher confirm (发布确认) 表示 broker 已按自己的契约处理这次发布。业务完成要看 job 行成功提交。consumer acknowledgement (消费者确认，ACK) 则让 broker 结束这一次投递。应用可以在成功、失败、取消或持久安排下一轮之后发 ACK，具体要看这条投递还有没有工作需要推动。

数据库和 broker 之间也没有共享的原子事务。outbox (事务发件箱) 消除的只是“数据库已提交、进程却在发布前崩溃”这一个缺口（见[耗时任务怎样被持久受理](durable-job-acceptance-and-outbox.md)），relay 和 worker 仍然必须容忍重复。因此本领域不把“最终业务效果只发生一次”简称为 exactly-once (恰好一次)：它靠的是数据库里的状态条件、幂等键、远端的去重约定和恢复路径，而不是哪一层的某一次确认。

同一个 `job-demo-731` 可以有多次发布和多次投递。消息正文一直用 job ID 指向任务，relay 用 `intent_id` 回写它负责的那轮唤醒意图，broker 的发布回执和消费者确认则各有这次交接自己的编号。

## publisher confirm 只回答“broker 收下了没有”

只等客户端的发送调用返回，relay 至多知道消息已交给客户端库或套接字，无法判断 broker 是否已接收。若据此把 outbox 标为已发，断连可能让消息彻底丢失。需要可恢复投递时，要继续关联本次发布和 broker 的确认。可以丢失的诊断消息可以省掉这段等待。

publisher confirm 覆盖的只是 relay 到 broker 这一段。它有两个固有的局限：

- **回执可能丢失。** broker 已经收下消息，confirm 却在网络里丢了，relay 分不清“没收到”和“收到了但回复丢了”。为了不丢消息只能重发，于是同一个 job 可能出现多条消息。
- **“收下”不等于“送到了该去的地方”。** broker 接收后要按路由规则把消息放进队列；消息可能进了零个队列，也可能进了一个兜底队列。confirm 是否涵盖路由结果，取决于 broker 和发布选项。

所以 relay 只有在本次 confirm 已核实、路由符合预期、持久性条件满足时，才把对应的 outbox 意图标为 `published`。`published` 只是 relay 自己的记录，不是 worker 开始执行的前提：broker 完全可能先把消息投递给 worker，relay 之后才收到 confirm 去回写 outbox。

> [!info] 实例：RabbitMQ 4.4 的发布确认（核对于 2026-11-12）
> - 要在发布用的 channel 上显式开启 confirm（AMQP 0-9-1 的 `confirm.select` 或客户端库的对应 API）。`mandatory` 标志不会开启 confirm，它只决定消息无法路由时是否退回。
> - exchange 按 binding 把消息路由到零个或多个 queue，confirm 本身不保证路由成功。带 `mandatory` 的不可路由消息会**先**收到 `basic.return`，**再**收到 confirm ACK，所以同一次发布的 return 和 confirm 必须合起来判断。
> - 收到 confirm ACK 且没有 return，也只说明消息至少进了一个 queue：alternate exchange (备用交换器) 可能把它送去了别处，所以要事先核验 exchange、binding 和目标 queue。
> - 持久性：classic durable queue 中的 persistent 消息在写入磁盘后才确认；quorum queue 在多数副本接受后才确认。放进 durable queue 的 transient 消息即使写过盘，节点重启时也会丢；要在重启后保留，队列和消息都必须是持久的。

## relay 怎样判定一次发布已完成？

RabbitMQ 的 channel 是同一连接内用于发送和接收协议消息的逻辑通道。发布确认带本通道的发布序号，退回通知 `basic.return` 却不带该序号。如果同一通道同时发多条，relay 还要靠其他身份将退回与本次发布对应。低量的报表队列先让每条 channel 一次只等一条的回执。它用逐条等待的代价换取简单的对应关系。

本例的做法是：

1. relay 读取一条 `pending` 的 outbox 意图，用开启 confirm 的 channel 和 `mandatory=true` 发布 job ID。用哪条 channel、confirm 序号是多少，保存在内存中以匹配回执。数据库回写仍以 `intent_id` 为条件。
2. 每条 publisher channel 同一时刻只保留一次在途发布。confirm 的 ACK/NACK 带 channel 上的发布序号，还可能用 `multiple=true` 一次确认之前的多个序号；`basic.return` 则不带序号。只有一次在途时，return 只可能属于当前这次发送，relay 仍要核对 channel 和序号。
3. 只有本次 confirm ACK 已按 channel 和序号核实、没有本次的 `basic.return`、目标拓扑已核验、持久性条件满足，才把这条意图标为 `published`。
4. 遇到 NACK、return、channel 异常或关闭、confirm 迟迟不来，都保留这条意图为 `pending`。结果不明时，先关闭并弃用旧 channel，再用新 channel 重发。

这样仍消除不了“broker 已接受、数据库还没回写”造成的重复：broker 不会按业务 job ID 替应用去重。worker 一侧依靠上一章的条件领取处理重复。

![交接链第 2 段的展开：outbox 意图经 relay 发布到 RabbitMQ；每条 channel 只保留一条在途发布，以本次 return 与 confirm 决定意图能否标为 published](resources/queue-publish-confirm.svg)

## consumer ACK 的规则

broker 把消息发给 worker 后，可以在尚未确认期间保留它。在 worker 中途断开时，这次 delivery (投递) 还有机会回来。worker 要判断何时可以让 broker 结束这次投递。

1. **ACK 之前，数据库里必须已有终态或可恢复的后续路径。** 这就是上一章清单的总结。成功分支是：条件领取 → 写 attempt (执行尝试) 私有对象 → 条件提交 `succeeded`、对象键和 `report.ready` 意图 → 确认提交成功 → ACK。
2. **用这次投递自己的标识确认。** ACK 针对的是投递，不是业务对象，不能拿 job ID 代替。并行处理多条消息时，逐条确认，不要一次确认“这之前的全部”，否则会把还没完成的工作一并确认掉。
3. **ACK 可能丢。** 确认通常是 worker 发给 broker 的单向消息，broker 不逐条回执。发出后连接断开，ACK 是否到达就是未知的；消息若被重投，下一位 worker 照样按 job 状态判断。

自动确认省掉逐条发送 ACK，适合允许丢弃的通知。broker 在发出消息时就视为已交付，worker 若在持久化结果之前崩溃，broker 不会重投。报表必须可恢复，所以等结果或接管路径已经持久化之后再确认。手动确认还要处理未确认的投递和重放。

![交接链第 4–6 段的展开，成功分支：worker 条件领取，写私有对象，同一事务提交成功状态、对象键与 ready 意图，最后单条 ACK](resources/queue-consumer-ack.svg)

> [!info] 实例：RabbitMQ 4.4 的消费者确认（核对于 2026-11-12）
> - 用接收该消息的 channel 上的 delivery tag 确认；并行处理时 `multiple=false`。`multiple=true` 会连带确认该 channel 上更早的所有未确认投递。
> - `basic.ack` 是单向消息，broker 不回执。
> - 手动确认模式下，未确认的投递在 channel 或 connection 关闭后重新入队；这是 RabbitMQ 的行为，不能推广到所有 broker。

## 每种 job 状态下，这条投递怎样处理？

收到消息时，worker 用 job ID 查询数据库。有些行描述刚收到投递时看到的状态，有些描述 worker 拿着原投递、完成一次写入后看到的结果。遇到提交结果不明，先查持久状态，再按表回到已核实的落点。

| 读到的 job 状态 | worker 的动作 | 何时 ACK 这条投递 |
| --- | --- | --- |
| `queued` 且已到 `available_at`，待领取 | 有空物理执行槽才条件领取，拿不到槽则保留或归还投递 | 领取成功后继续处理，领取失败则重读状态 |
| `queued` 但未到 `available_at`（早到的重复） | 不能越过退避提前运行 | 到期唤醒已持久安排好时才 ACK；否则延后或保留未确认 |
| `running`、租约有效、属于别人 | 不另起并行 attempt | 确认有独立、持久的租约恢复器时才 ACK；否则保留或延后 |
| `running`、租约已过期、恢复器未提交接管 | 不自己给 attempt 加一 | 不 ACK；等恢复器提交取消、失败或重排 |
| 手上是上一轮投递，已确认重排写下 `queued`、等待槽和新 outbox | 由新的唤醒意图接力 | 可 ACK 原投递 |
| 手上是旧 attempt 的投递，查到后继 attempt 已领取且租约有效 | 后继执行者接力 | 有可靠的独立租约恢复路径时可 ACK |
| `succeeded`、`failed`、`cancelled` | 不再计算，不覆盖结果 | 终态和必要的清理或保留决定已持久后 ACK |
| 自己的成功提交返回一行且 `COMMIT` 确认 | — | 立即 ACK |
| 自己的成功提交零行，或 `COMMIT` 结果未知 | 在新连接上重读 job 与 outbox | 按重读结果回到上面各行；查清之前不 ACK |
| 消息格式错误，或对应不到有效 job | 不能无限重排 | 隔离到 dead-letter queue (死信队列，DLQ) 或走会告警的拒绝路径 |

可重试的失败、取消和恢复器接管各自怎样把 job 推到上表的某一行，见[任务失败、被取消或 worker 失联后怎样收尾](job-retries-cancellation-and-cleanup.md)。

## 在不同时刻崩溃，系统会落在哪里？

沿开头图的编号走一遍。每次先看哪一项已持久化，再看谁还能继续。

1. **① 发布回执丢失。** broker 已收消息，relay 看到的意图仍是 `pending`。relay 再发一次，出现两条携带同一 job ID 的消息，领取仍由数据库裁决。
2. **② 结果提交前 worker 崩溃。** RabbitMQ 可以重投未确认的消息。新 worker 先读 job，若仍是 `running` 就按租约处理，等已有执行落定或恢复器提交接管。
3. **③ 成功已提交，ACK 是否送达未知。** 即使 RabbitMQ 再投，后来的 worker 也会看到 `succeeded` 和结果引用，可以结束这次投递。
4. **④ 提前 ACK。** 如果 worker 在成功提交前已经让 broker 删除消息，再崩溃时就不能靠重投唤醒。只剩独立的租约扫描能发现停住的 `running`。

## prefetch 限制的是什么？

prefetch (预取上限) 限制消费者手上未确认的投递总数，其中既有正在处理的，也有已收到但还没开始的。本例每进程有 8 个物理执行槽。若已经占满，再把投递压进进程也只能等待，能做多少仍由执行槽和下游资源决定。

预取设得过大，只是把等待从 broker 挪进 worker 的内存；worker 停机时，还会有更多已投递、未确认的工作需要回收。

**已预取但尚未开始的投递，必须有归还的路径。** worker 没有空闲执行槽、或正在关停时，它手上可能压着几条还没开始的投递。这些投递要么在连接关闭时由 broker 自动重新入队，要么由 worker 显式退回。这里的“退回”只是把一条**还没开始处理**的投递还给 broker；它和“处理失败后靠重新入队来重试”是两回事，后者为什么不可取，见收尾一章。关停时的完整顺序见[服务进程收到停止信号后怎样排空工作](../runtime/graceful-shutdown.md)。

> [!info] 实例：RabbitMQ 4.4 的预取与归还（核对于 2026-11-12）
> - AMQP 0-9-1 的 `basic.qos(count)` 在 RabbitMQ 中按每个 consumer 分别生效。同一 channel 上三个 consumer 各设 4，合计可有 `3 × 4 = 12` 条未确认投递。`0` 表示不限；consumer 没有显式设置时，broker 可能套用管理员配置的默认值。按整个 channel 计算的 global QoS 从 4.3 起弃用并默认禁用。
> - `basic.cancel` 只阻止后续分发，不会丢弃或重排已经发出、尚未确认的投递。关闭 channel 会把其中未确认的投递自动重新入队；保留 channel 时，也可以用 `basic.reject` 或 `basic.nack` 并设 `requeue=true` 显式退回。

## 先进先出不等于先完成

FIFO (先进先出) 约束的是排队或投递顺序。先领取的报表如果更大，可能晚于后一份结果提交。若业务要求同一个报表的状态依序生效，要规定顺序键和提交顺序，再按键串行处理，或用持久业务序号约束写入。Kafka 的分区也只提供读取顺序，要另给业务提交加约束。见[Kafka 分区与偏移](kafka-partitions-and-offsets.md)。

## 怎样分段观测这条链路？

先把信号放回图的右栏。例如 broker 队列很浅，`pending` 意图的最老年龄却在增长，先查 relay 到 broker 的发布路径。若意图已发布、未确认数偏高，再看执行槽、连接池等待，以及是否有被栅栏但仍占资源的 attempt。

读这些信号的几条要点：

- 即使队列还在接收消息，**最老消息年龄**持续上升，就说明结果在变慢。
- broker 积压很低，不能说明系统空闲：outbox 里尚未发布的意图、数据库里的 `queued` job 都可能在堆积。
- broker 还在接收，不代表 worker 有处理能力。
- worker 发出 ACK，只说明应用到达了自己选定的处理边界，不等于用户后来下载到了报表。

用户结果怎样定义成 SLI、发布后的故障怎样从这些信号走到根因，见[怎样用用户结果衡量一个服务](../practice/slis-slos-and-error-budgets.md)和[发布后用户结果变坏，怎样定位并确认恢复](../practice/incident-diagnosis-and-recovery.md)。

## 本章产出与下一步

收到旧投递时，worker 可以找已经提交的终态或下一轮安排。接下来先看一条支线。需要保留每次状态变化供另一个消费者回放时，Kafka 用分区日志和组进度来接力。见[Kafka 分区与偏移](kafka-partitions-and-offsets.md)。主线随后回到 `job-demo-731`，说明失败、取消和失联时，谁能提交终态或下一轮。见[任务失败、被取消或 worker 失联后怎样收尾](job-retries-cancellation-and-cleanup.md)。

> [!info]- 来源
> - RabbitMQ 4.4（官方 Release Information 标为 2026-10-20 发布，核对于 2026-11-12）：[Consumer Acknowledgements and Publisher Confirms](https://www.rabbitmq.com/docs/confirms)，confirm 与 ACK 的方向、delivery tag 的 channel 范围、发布序号与 `multiple`、持久消息与 quorum queue 的确认时机、不可路由消息先 `basic.return` 后 confirm ACK、手动与自动确认、关闭 channel/connection 后未确认消息重新入队，以及 [Negative Acknowledgement and Requeuing](https://www.rabbitmq.com/docs/confirms#consumer-nacks-requeue)；[AMQP 0-9-1 extended specification](https://github.com/rabbitmq/amqp-0.9.1-spec/blob/main/xml/amqp0-9-1.extended.xml)，`basic.return` 不含 confirm 序号；[Java client unroutable handling](https://www.rabbitmq.com/client-libraries/java-api-guide#unroutable)；[Reliability Guide](https://www.rabbitmq.com/docs/reliability)，故障中途状态与重发；[Consumer Prefetch](https://www.rabbitmq.com/docs/consumer-prefetch)，per-consumer QoS、`0` 不限、可配置默认值、4.3 起 global QoS 弃用并默认关闭；[Consumers: Cancelling a consumer](https://www.rabbitmq.com/docs/consumers#cancelling-a-consumer-unsubscribing)，`basic.cancel` 不重排已发出的未确认投递；[Release Information](https://www.rabbitmq.com/release-information)。队列副本、持久性、exchange/binding/alternate exchange 与客户端 API 仍须按实际部署核实。
> - RabbitMQ 的 channel 在连接之上提供独立的逻辑通道。[RabbitMQ Channels](https://www.rabbitmq.com/docs/channels#basics)。
> - 三个事实的划分、job 状态与 ACK 的对照表、分段观测清单是本主线的应用契约与工程推论。见[持久 job 状态机](durable-job-acceptance-and-outbox.md#job%20状态机与%20outbox%20各有自己的生命周期)。
> - 逐条等待、批量等待与异步处理 publisher confirms 的取舍：[RabbitMQ, Reliable Publishing with Publisher Confirms](https://www.rabbitmq.com/tutorials/tutorial-seven-java)，Strategy #1–#3。此处只借用等待与关联方式。
