# AI 运行怎样持久受理、补投唤醒，并在接手时守住状态推进权？

客户提交订单 `O-73` 的退款请求后，服务可能在回执送达前重启，也可能在拟方案时换 worker (工作进程)。回执丢了，客户要能找回同一次提交。执行者失联了，接手者要能接上已完成的步骤，数据库只接受当前持有推进权的 worker 提交新状态。本章沿用[退款案例](run-identity-and-authoritative-state.md)，从受理走到 `run-o73-1` 等客户确认 `Q-204`。上一章给了单次模型调用的时限，这里让整个运行可由其他 worker 接手。

## 客户的提交怎样变成唯一的 `runId`？

若每次 `POST /runs` 都创建任务，服务已受理但 `202` 丢失时，客户重试就可能拿到第二个待审方案。客户端用 `Idempotency-Key` (幂等键) `cli-o73-1` 标明同一次提交。服务核验客户对订单的权限，再按调用者和键查找持久去重记录。记录里保存订单范围与 `request_digest`（规范化后的原始请求内容摘要），用来判断这次是否还在提交同一件事。

| 再次到达的提交 | 服务端的处理 |
|---|---|
| 同一调用者、同一范围、同一键、同一摘要 | 返回原来的 `run-o73-1`，不新建运行 |
| 同一调用者、同一键，但范围或摘要不同（例如改了订单或诉求） | 返回冲突；不能借用旧运行，也不能新建第二个动作 |
| 换了新键 | 可能创建第二个运行；去重只在客户端沿用原键时成立 |

`request_digest` 只识别原始请求。之后客户确认的退款方案另有 `plan_digest`，两者不能互相代替：同一个请求可能先后生成不同版本的方案。

这是 `POST /runs` 在去重记录保留期内的契约。两份相同提交并发到达时，调用者与键的唯一约束让其中一份创建 `run-o73-1`，另一份读回该记录并按上表核对范围和摘要。[同一操作怎样被认出来？](../../engineering-foundations/data/conditional-writes-and-idempotent-records.md#同一操作怎样被认出来？) · [方法幂等和幂等键有什么不同？](../../engineering-foundations/services/deadlines-retries-and-unknown-outcomes.md#方法幂等和幂等键有什么不同？)

## 返回 `202 Accepted` 之前要存下什么？

应用按[持久受理的提交规则](../../engineering-foundations/services/durable-job-acceptance-and-outbox.md#202%20之前必须提交什么？)，在一笔事务里保存状态为 `accepted` 的 `run-o73-1`、指向它的去重记录和一条待发布的唤醒意图。待发消息存入 transactional outbox (事务发件箱，下文 outbox)。这三项一起提交后，服务才回执。

```text
202 Accepted
{"runId": "run-o73-1", "status": "accepted"}
```

`202` 表示[请求已受理](../../engineering-foundations/services/durable-job-acceptance-and-outbox.md#201%20和%20202%20承诺的是不同的事)，本例用 `runId` 查询进度和结果。若回执丢了，客户端可以凭原提交键[找回运行](disconnect-cancel-and-user-input.md#连受理回执都丢了，怎样找回运行？)。

## 运行怎样排队，唤醒怎样补投？

本例用 message broker (消息代理)投递唤醒。每条 outbox 意图保存 `runId`、唤醒用途（执行或对账）和领取前的预期代次。第一次是普通执行唤醒，预期代次为 `0`。发布器先将仍处于 `accepted` 的运行改为 `queued`，再发出唤醒。补投沿用原消息和预期代次。

发布器[核实 broker 接收、路由和持久性](../../engineering-foundations/services/queue-delivery-and-acknowledgement.md#publisher%20confirm%20只回答“broker%20收下了没有”)后，才标记这条意图已发布。最终送达依赖发布器持续补投和 broker 恢复接收，见[数据库和消息代理之间的缺口怎样补上？](../../engineering-foundations/services/durable-job-acceptance-and-outbox.md#数据库和消息代理之间的缺口怎样补上？)

只靠数据库就能承担轮询时，也可以[直接从任务表领取](../../engineering-foundations/services/job-claims-leases-and-fencing.md#变体：直接把%20SQL%20表当队列)。

## worker 怎样领取运行并取得状态推进权？

worker A 收到预期代次为 `0` 的唤醒后，在一次[条件领取](../../engineering-foundations/services/job-claims-leases-and-fencing.md#条件领取：先占执行槽，再改状态)中核对运行仍为 `queued`、代次仍为 `0`、没有有效的 lease (租约)。都成立才写 `running`、attempt 1 和有期限的租约。运行再次排队时，代次仍至少为 `1`，带 `0` 的旧消息领不到下一轮。

提交观察、检查点或新状态前，A 在同一事务里核对预期状态、代次 `1`、租约仍有效且运行未取消。锁住运行记录后才[读取数据库当前时间](../../engineering-foundations/services/job-claims-leases-and-fencing.md#租约要用数据库的时钟判断)判断租约，任何一项不符就停止提交。这里的代次用作 [fencing token (栅栏令牌)](../../engineering-foundations/services/job-claims-leases-and-fencing.md#栅栏：怎样挡住醒来的旧%20worker？)，将持久状态的推进权限制在当前领取。旧进程仍可能持有先前的发送许可，外部请求另由[发送闸门](external-writes-and-reconciliation.md#发送前，闸门要核验什么？)处理。

## 一步做完后，先写检查点还是先确认消息？

worker 等数据库有了终态或可恢复的后续安排，才向 broker 发送 [consumer ACK (消费者确认)](../../engineering-foundations/services/queue-delivery-and-acknowledgement.md#consumer%20ACK%20的规则)。

本例中，attempt 1 先保存 `call-r1` 读到的订单与资格。模型随后经 `call-r2` 提出退款，应用核验后拟出 `Q-204`，再用一笔条件事务保存方案及其 `plan_digest`、检查点和 `awaiting_approval` 状态，同时结束租约。事务提交后，服务能从持久记录展示同一份待审方案并接收客户决定，worker 此时可以确认这条队列消息。

等待客户期间没有执行租约。确认当前版本时，应用保存确认和退款操作 `R-204`，同时改回 `queued`，另写一条预期代次为 `1` 的唤醒。拒绝写 `rejected`，取消写 `canceled`。迟到、重复或针对旧版本的决定按已保存的状态处理。[确认怎样绑定一份不可变方案？](external-writes-and-reconciliation.md#确认怎样绑定一份不可变方案？)

## 扫描器怎样处理租约过期的运行？

扫描器按[恢复时的条件重查](../../engineering-foundations/services/job-retries-cancellation-and-cleanup.md#重试与恢复按什么顺序决定？)，在事务里核对运行的代次与状态仍和扫描时相同、租约仍然过期，再清除租约并安排下一步。已经登记发送意图的运行要去核对原退款，直接重跑可能再发一笔。

| 过期时的状态 | 扫描器的条件变更 | 之后由谁推进 |
|---|---|---|
| `running`，操作账本中没有任何发送意图 | 改为 `queued`，写普通 outbox | 执行 worker 原子领取下一 attempt，从检查点继续 |
| `effect_in_flight` | 保留原退款操作及其全部发送意图，改为 `effect_unknown`，写对账 outbox | 对账 worker 领取下一 attempt，只读查询 |
| `effect_unknown`、`provider_pending` 或 `cancel_requested` 中，对账 attempt 的租约过期 | 保持原状态，写一条新的对账 outbox | 下一个对账 worker 沿用原操作 |
| `awaiting_input`、`awaiting_approval` | 不处理：这两个挂起状态本来就没有执行 lease | 前者只由答复、超时或取消事务推进，后者只由确认、拒绝或取消事务推进 |

若 A 保存 `call-r1` 后失联，租约到期时扫描器将 `run-o73-1` 放回 `queued`，新唤醒的预期代次仍是 `1`。接手者领取后才增加代次，从已保存的 `call-r1` 继续拟方案。主案例里 A 顺利保存了 `Q-204`，所以后文的 attempt 2 负责发送已确认的退款。

对账 worker 也按消息中的预期代次领取，但核对的是对账分支及其租约。原消息重投或领取条件失败时，按[已持久化的后续安排](../../engineering-foundations/services/job-claims-leases-and-fencing.md#什么时候允许确认手上的消息？)决定能否确认投递。对账查不出结论时怎样保存下一步，见[保证不了安全重放时怎样收尾？](external-writes-and-reconciliation.md#保证不了安全重放时怎样收尾？)。

## 什么时候可以把运行记为 `failed`？

attempt 1 读订单时发现订单不存在，或生成方案反复违反格式而达到尝试上限，可以保存错误并结束为 `failed`，因为账本里还没有发送意图。已有意图时，是否能写失败取决于[支付方结果的证据](external-writes-and-reconciliation.md#提供方状态怎样映射回运行？)。

## 确认方案后，下一次领取接到外部写入

`run-o73-1` 现在停在 `awaiting_approval`，检查点里已经有 `Q-204`。客户确认后，下一条唤醒会让 attempt 2 取得本地推进权。退款请求可能在本地失去响应后仍然生效，下一章从[保存退款操作和发送意图](external-writes-and-reconciliation.md)讲起。

> [!info]- 来源
>
> - **`202 Accepted` 只表示接受处理；`POST` 不是幂等方法**（“返回 `202 Accepted` 之前要存下什么”“客户的提交怎样变成唯一的 `runId`”）。IETF，[RFC 9110: HTTP Semantics](https://www.rfc-editor.org/rfc/rfc9110.html)，2022，§9.2.2（幂等方法与失败后重试）、§15.3.3（`202 Accepted`），核对日期 2026-11-06。`POST /runs` 的幂等键是应用契约，不是该 RFC 提供的保证。
> - **客户端重试标识与同键异参**（受理去重）。AWS，[Making retries safe with idempotent APIs](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/)，“Same client request ID, different intent”。
