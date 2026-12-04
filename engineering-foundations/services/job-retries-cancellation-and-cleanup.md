# 任务失败、被取消或 worker 失联后，怎样收尾而不重复也不留孤儿？

回到使用 broker 唤醒的 `job-demo-731`。它已经被领取，当前是 `running / attempt = 1`。如果本次生成失败、用户请求停止，或 worker 失联，系统都要决定该让谁继续，以及已经写出的文件还能不能发布。本章沿用[持久受理](durable-job-acceptance-and-outbox.md#job%20状态机与%20outbox%20各有自己的生命周期)里的状态机，按同一条 job 记录追踪决定和清理。

## 谁来决定 job 的下一步？

有三个角色可能改变一个已受理 job 的命运：

- **持有当前 attempt 的 worker**：遇到错误或看到取消请求时；
- **租约恢复器**：一个独立的进程，扫描租约已过期的 `running` job，取得竞争接管的资格；
- **API**：处理用户的取消请求。

三方都在同一行上作决定。worker 和恢复器针对看到的那一次 `running`，因此还要核对 attempt。API 响应的是针对整个 job 的取消请求，要按此刻查到的状态处理。任何一方发现之前的条件已经变了，都要重读记录。见[栅栏怎样挡住醒来的旧 worker](job-claims-leases-and-fencing.md#栅栏：怎样挡住醒来的旧%20worker？)。

恢复器也需要最小权限：它只读扫描和竞争所需的 job 标识、状态、attempt、租约到期时间和取消标志，能做条件接管、预留等待槽、写恢复用的 outbox (事务发件箱) 意图或终态；它不读报表内容，也不直接向 broker (消息代理) 发布。网络、身份与数据权限的分层见[服务该跑在哪种运行时上](../practice/production-runtime.md)。

## 重试与恢复按什么顺序决定？

worker 确认本次执行出错并停止工作后，可以为当前 attempt 选择下一步。恢复器则先找到租约过期的任务，再锁行核对它还是同一代 `running`，且按数据库时钟仍然过期。等待锁期间，旧 worker 可能已续租或提交，所以扫描时看到的到期只够用来选择候选。入口仍成立时，两者才按图中的同一顺序决定，取消优先。

~~~mermaid
%%{init: {"flowchart": {"nodeSpacing": 26, "rankSpacing": 25, "padding": 8}}}%%
flowchart TD
    W["worker 遇到错误<br/>并已停下当前工作"] --> L
    R["恢复器扫描<br/>找到已过期租约"] --> L
    L{"锁行后核对<br/>状态与代次<br/>恢复器重查过期"}
    L -- 未通过 --> N["结束这次判断<br/>以当前状态为准"]
    L -- 通过 --> C{"已请求取消？"}
    C -- 是 --> CX["① cancelled<br/>提交结果清理决定"]
    C -- 否 --> P{"永久错误<br/>或次数用尽？"}
    P -- 是 --> F1["② failed<br/>记录失败原因"]
    P -- 否 --> S{"还有空等待槽？"}
    S -- 否 --> F2["③ failed<br/>capacity_exhausted"]
    S -- 是 --> Q["④ queued<br/>占槽，写退避时刻和新唤醒意图"]
~~~

前三个落点写入终态和所需的清理或保留决定。只有④需要占一个等待槽，再登记一次唤醒。持有原投递的 worker 要等决定已提交，才据此 ACK。若是恢复器提交，它无需持有原投递。之后的消费者看到新状态，再按[投递处理表](queue-delivery-and-acknowledgement.md#每种%20job%20状态下，这条投递怎样处理？)确认。

下例展开④。事务已用 `SELECT ... FOR UPDATE` 锁住 job 行并完成上面的检查。先执行第一条 `UPDATE`，确实拿到一个等待槽才能继续写 `queued` 和 outbox。影响零行就走③。

~~~sql
-- 占一个等待槽；返回零行说明 240 个槽已满，改走 capacity_exhausted
UPDATE admission_budget
SET waiting_count = waiting_count + 1
WHERE pipeline = 'report-export' AND waiting_count < 240
RETURNING waiting_count;

UPDATE report_jobs
SET status = 'queued',
    available_at = clock_timestamp() + :backoff,
    lease_expires_at = NULL,
    holds_waiting_slot = true
WHERE job_id = :job_id AND status = 'running' AND attempt = :observed_attempt;

INSERT INTO report_outbox(job_id, state) VALUES (:job_id, 'pending');
COMMIT;
~~~

`:backoff` 用带上限的指数退避加全抖动计算，公式和参数含义见[重试要等多久、最多试几次](deadlines-retries-and-unknown-outcomes.md#重试要等多久、最多试几次？)。重排只占等待槽，不消耗新 job 的速率令牌：令牌限制的是新逻辑 job 的到达速度，重排不是新 job。等待槽怎样计数见[容量章](capacity-admission-and-backpressure.md)。

④ 提交之后旧投递可以 ACK，因为新的可执行时间、槽位和唤醒意图都已持久，新一轮有了自己的唤醒。relay (中继) 按 `available_at` 到期再发布新意图；如果旧消息或别的重复消息提前到达，领取条件 `available_at <= clock_timestamp()` 会拦住它。只有到期唤醒已持久安排好，早到的重复消息才可以被确认。

例如 `job-demo-731` 的 attempt 1 遇到暂时错误。走④后，job 回到 `queued`，编号仍是 1，却已经有了下一次可领取时刻。时刻到了，另一个 worker 领取才会把编号增到 2。如果 1、2、3 都失败或失联，第三次走②，错误码为 `attempts_exhausted`。如果第一次失联时 240 个等待槽已满，则当时就走③，客户端可以查到 `capacity_exhausted`。

“最多 3 次”限制的是**启动**次数，不保证旧 attempt 立刻停下。被栅栏的 attempt 仍可能占着资源运行一段时间；限制这种重叠持续多久的，是每页读取和上传的 deadline 以及可观察的停止路径。

这套顺序还有一个活性前提：relay、broker、worker、数据库在故障之后最终会恢复并取得进展，租约扫描持续在跑。任何一个组件长期不可用，job 都无法推进；已排队的 job 继续占着等待槽，槽满之后 API 在受理前拒绝新 job。

## 为什么重试不能靠把消息退回队列？

最直接的“重试”做法，是处理失败时把当前投递退回 broker（例如 RabbitMQ 的 `nack(requeue=true)`），指望它再来一次就变成下一次 attempt。这行不通：

- job 仍是 `running`，下一次投递到来时，条件领取要求 `status = 'queued'`，会拒绝它；
- 快速退回、快速重投，会形成热循环，把 broker 和 worker 一起拖慢；
- 它绕过了上一节的全部判断：不检查取消，不累计 attempt，不占等待槽，没有退避。

正确的做法就是上一节的持久重排：先在数据库里决定并提交下一步，再 ACK 旧投递。其他几种错误的处置：

- **不可重试的业务错误**：以 job 仍是自己这一代的 `running` 且未请求取消为条件，提交 `failed` 和有限错误码，然后 ACK。如果条件不成立（取消已被请求，或别的转移先提交了），重读 job，走对应的分支。
- **格式错误、或对应不到有效 job 的消息**：不能无限重排，隔离到配置好的 dead-letter queue (死信队列)，或走会触发告警的拒绝路径。

退回投递只适合一种情况：worker 手上有一条**还没开始处理**的预取投递，要把它还给 broker（见[prefetch 一节](queue-delivery-and-acknowledgement.md#prefetch%20限制的是什么？)）。

## 恢复器先提交时会走哪条分支？

假设恢复器扫到了 A 的过期租约。A 可能在到期前就已锁行并通过续租检查，只是扫描时续租事务尚未提交。恢复器等到锁后会读到新的到期时间，原执行继续。如果 A 先提交成功，恢复器读到 `succeeded`，同样退出。如果锁行重查时租约仍过期且状态与 attempt 都匹配，恢复器才能提交图里的①–④之一。

走 ④ 之后，新的 worker B 领取 attempt 2；A 若再醒来提交 attempt 1 的结果，会因状态或 attempt 不匹配而更新零行（时序见领取与栅栏一章）。恢复器不需要“杀死” A，也做不到：它只改变 A 能写进数据库的东西。

## 取消和领取同时发生，谁赢？

如果 API 只给当前 worker 发停止消息，还在队列里的 job 没有接收者，发信号后进程崩溃也可能丢失取消意图。只在一个进程内执行的临时任务可直接请求停止；已持久受理的任务要把取消也写进持久状态。这样接手者能继续处理，代价是已开始的工作要在安全点停止。

用户的 `DELETE /v1/jobs/job-demo-731` 表达的是“请求停止”。服务怎样处理，取决于 job 此刻处于哪个状态，以及取消和领取谁先提交。规则如下：

- **job 还是 `queued`。** API 用一个条件事务把它改成 `cancelled`，提交对象的清理或保留决定（之前的 attempt 可能已上传过对象），并**只归还一次**它占着的等待槽。此后无论有多少条唤醒消息到达，worker 只会读到终态，不会领取、也不会增加 attempt。
- **领取先提交了。** 等待槽已在领取时归还，API 不能再还一次。它只能对 `running` 的 job 写 `cancel_requested = true`，返回的表示里状态仍是 `running`，带 `cancelRequested: true`。
- **取消先提交了。** worker 的领取条件 `status = 'queued'` 不再成立，更新零行。

两种写入落在同一行上，由行锁和提交顺序裁决。下面展开 API 事务里的状态与等待槽更新。落终态时一并提交必要的清理决定。

~~~sql
-- 1. queued 分支：取消并归还等待槽（同一语句，两处修改要么都生效要么都不生效）
WITH cancelled AS (
  UPDATE report_jobs
  SET status = 'cancelled', terminal_at = clock_timestamp(), holds_waiting_slot = false
  WHERE job_id = :job_id AND status = 'queued'
  RETURNING job_id
), released AS (
  UPDATE admission_budget
  SET waiting_count = waiting_count - 1
  WHERE pipeline = 'report-export' AND EXISTS (SELECT 1 FROM cancelled)
)
SELECT count(*) AS cancelled_count FROM cancelled;

-- 2. cancelled_count = 0 时才执行，尝试给已领取的 job 登记取消请求
UPDATE report_jobs
SET cancel_requested = true
WHERE job_id = :job_id AND status = 'running';
~~~

第一条语句始终返回一行，`cancelled_count` 为 `1` 表示已取消并归还等待槽，为 `0` 时才执行第二条。第二条更新零行时，重读 job。已到终态就返回当前状态，若已重排回 `queued` 就再走第 1 条。

**运行中的取消由谁落终态？** 持有当前 attempt 的 worker 在每个有限的工作步骤之间、以及成功提交之前检查取消标志。看到 `cancel_requested = true`，就以 job ID、`status = 'running'`、自己的 attempt 和取消标志为条件提交 `cancelled` 及清理或保留决定。它不归还等待槽（领取时已经还过），只在停止执行后释放自己的物理执行槽。

**worker 在提交取消之前失联了。** 取消请求留在数据库里，租约到期后由恢复器代写 `cancelled` 和同样的清理决定（决策图的 ①）。恢复器不会为了取消去抢等待槽。在这个决定持久化之前，旧投递不能 ACK：`cancel_requested` 只是请求，不是终态，也不是确认许可。

**取消和成功同时发生。** 仍由提交顺序决定唯一终态。取消标志先写入，成功提交的条件 `cancel_requested = false` 不成立，更新零行，worker 转去提交取消；成功先提交，取消端读到 `succeeded`，返回现有的成功状态，不改写终态。

## 什么能证明旧 attempt 已经停下？

下面这些事件**都不**证明旧 attempt 已经停止：

- 用户请求了取消；
- 进程收到了停止信号；
- 租约到期；
- 数据库已经栅栏了旧 attempt。

例如恢复器已重排，B 已领取 attempt 2，A 仍可能持有一次读取或上传的句柄。数据库只能拒绝 A 之后的结果提交。等 A 的执行真正停止、连接和句柄都释放，A 所在进程才能把这个执行槽给其他工作。进程关停时怎样取到可以释放的证据，见[服务进程收到停止信号后怎样排空工作](../runtime/graceful-shutdown.md)。

## 孤儿对象什么时候才能删？

假设 A 和 B 都上传完了，数据库最后只指向 B 的对象。A 的对象就是待回收的孤儿。清理任务要核对两件事：这个具体的键现在有没有引用，将来还能不能被合法发布。因为 B 上传完但尚未提交时，它的键也暂时查不到引用，直接按照“没引用”删除会把有效结果删掉。

- **对象键按 attempt 区分，且不可覆盖。** 例如 `reports/job-demo-731/attempt-1.csv` 与 `attempt-2.csv`。A 迟到的上传只会写到自己的键上，不会替换 B 的结果，也不会被用户下载。
- **逐个键检查引用，而不是看 job 有没有结果。** B 的键已经成为 job 的结果，A 的键仍是需要清理的孤儿；“job 已有结果”不能推出“这个 job 的所有对象都在用”。

从持久状态得到该 attempt 已失去发布资格的时刻，例如恢复器提交重排或 job 进入终态。租约刚到期时，A 仍有机会先提交。资格确定失效之后，再看对象存储那边最后一次写入可能在什么时候完成。

| 运行环境能保证什么 | 清理方式 |
| --- | --- |
| 旧 attempt 在栅栏之后不会再发起新的上传，且栅栏生效时已在进行的上传有最长耗时上限 | 等过这个上限、对象存储的传播余量和安全宽限，再做一次清扫 |
| 停顿的旧进程仍可能在栅栏之后才开始上传 | 单次扫描不够。先撤销旧进程的写入权限或等它过期，再从它最后可能开始上传的时刻起，等过最长上传时间和宽限，做最终清扫 |
| 写入权限没有失效时间 | 持续重扫候选键 |

无论哪种情况，**每次删除之前都要重新确认**这个键没有被任何已提交的结果引用。还有一个例外：成功提交的 `COMMIT` 结果未知时，对象的结局未决，不能当孤儿删。

当前 attempt 确认停止、和异步回收孤儿是两项独立的责任。回收由独立的清理任务做，不需要为它继续占着 worker 的执行槽。

> [!info] 实例：S3 的条件写
> 若先查对象是否存在、再上传，两个针对同一 attempt 的重试都可能查到空，之后互相覆盖。Amazon S3 的 `If-None-Match: *` 把检查附到上传操作，避免覆盖已存在的同名对象。调用方须处理前置条件失败，并核实已有对象能否复用。若对象键每次上传都新分配且不复用，可以省去同名检查，但要额外记录最终采用哪个键。数据库的 attempt 栅栏仍负责裁决哪个结果可见。（核对于 2026-11-12）

## 本章产出与下一步

现在每条不顺利的分支都有确定的落点：可重试的失败按“attempt → 取消 → 永久错误或上限 → 等待槽”的顺序持久重排或终结；取消和领取由同一行上的条件写选出唯一胜者，等待槽只还一次；栅栏和租约都不证明旧 attempt 已停，物理槽跟着实际停止归还；孤儿对象按引用和写入时限分情况回收。

重排能不能发生，最后还要看数据库有没有空的等待槽。新任务也在竞争这个位置，旧 attempt 没停时还会继续占用运行资源。下一章用 240 个等待槽和实际部署的执行槽单独算账，解释为什么两道上限都要有。见[一条异步管线能接多少工作，超出时在哪里拒绝？](capacity-admission-and-backpressure.md)。

> [!info]- 来源
> - 手动确认下未确认投递在 channel/connection 关闭后重新入队、自动确认在发出时视为已交付、`basic.nack`/`basic.reject` 的 `requeue`：[RabbitMQ 4.4, Consumer Acknowledgements and Publisher Confirms](https://www.rabbitmq.com/docs/confirms)，核对于 2026-11-12；这些是 RabbitMQ 的行为，其他 broker 须按自身契约核实。
> - Read Committed 下行锁与并发条件更新的重检：[PostgreSQL 18, Transaction Isolation §13.2.1](https://www.postgresql.org/docs/18/transaction-iso.html)、[Explicit Locking](https://www.postgresql.org/docs/18/explicit-locking.html)，核对于 2026-11-12。本章的重排与取消 SQL 在 PostgreSQL 14.25 本地实跑。
> - S3 条件写：[Amazon S3, Conditional writes](https://docs.aws.amazon.com/AmazonS3/latest/userguide/conditional-writes.html)，核对于 2026-11-12。
> - 重试决策顺序、取消竞争规则、孤儿清理条件是本主线的应用合同；3 次上限、240 个等待槽为本例取值，不是框架默认。
