# 把一个账户搬到新分片时，怎样保证任一时刻只有一个写入者？

上一章给 `acct-17` 选了新节点 D。搬迁期间 B、D 都有这个账户的数据，但任一时刻至多允许一个库提交业务写入。否则同一个幂等键可能在两个库里各生效一次。我们跟着一次对报表 42 的更新 `op-9`，看它究竟在哪个库提交，超时后的重试又从哪里找回结果。

能接受维护窗口时，可以先停掉账户的写入并排空在途事务，完整复制并核验后让 D 接手。这样只需复制一份静止的数据。若单次复制就可能用掉整个停写预算，可以在 B 仍接受写入时先复制，最后只为排空、追平末尾变更和切换留出停写窗口；代价是维护一条变更流，并证明切换时 D 已包含 B 的全部提交。

连到 B 的旧请求不会随路由切换一同消失。两个库都要在本地事务里检查写权限，检查结果保持有效直到提交。这个用递增代次挡住旧请求的办法称为 fencing (栅栏)，同样用于[挡住已经失去任务的旧 worker](../services/job-claims-leases-and-fencing.md#栅栏：怎样挡住醒来的旧%20worker？)。

## 搬迁的四步与两个要分开的问题

这个教学协议需要在开放 D 前拿到两项证据。其一，D 已经复制到 B 最后一笔可提交的写入。其二，B 的写入口已经冻结，目录也已经批准 D 接手。以下四步依次产生这些证据。

1. B 仍可对外写。先在 D 准备一条候选记录，给本次复制一个固定身份。取得一致快照 S，把 `acct-17` 的数据复制到 D 作为基线。
2. B 继续服务。捕获 S 之后的提交，等基线写完再顺序重放，直到 D 接近追平。
3. 冻结 B 的写权限，并在同一个事务里留下日志屏障。该事务的提交位置 L 标出了 B 停写前要复制到哪里。
4. D 连续应用到 L 后结束复制，终验数据。目录选定新写者后，D 才接受业务写。

D 在复制期间只接收源端的既有变更。两库能否接收新的业务写，由各自事务里检查的所有权行决定。

## 所有权记录：owner、epoch 与本地状态

**路由目录**为每个账户记录权威的 owner (写所有者) 和单调递增的 epoch (路由代次)。`B/7` 表示当前归 B、代次为 7。请求按目录或缓存带上目标和代次，实际写入时还要核对分片里的状态。目录的条件更新和用于确认它的读取都以同一处权威记录为准。

**每个分片**还有一张可在事务里加锁的本地所有权表：

~~~text
account_ownership(account_id, owner_shard, epoch, candidate_id, state, copy_open, decision_id)
~~~

以下标识贯穿这次迁移。目标是 `D/8`，先准备复制用的候选 `C8`，等数据核验通过才竞争写权限。

- **prepare (准备候选)** 把 D 的所有权行置为 `D/8/closed`，绑定不可变的 `candidate_id = C8`。从迁移一开始，回填和变更流就携带 `C8`，只在该候选的 `copy_open` 为真时写入。
- **compare-and-swap (比较并交换，CAS)** 是目录上的条件更新。每个候选都要提交预期的旧目录值。只有当它仍是 `B/7` 时，才能原子地发布一个新写者。
- **`decision_id`** 标识目录实际选中的决策。若 `C8` 胜出，目录同时写入 `K8`，D 凭这条与自身候选匹配的决定开放写入。

D 准备好复制时是 `closed`，持有效决策开放后成为 `open`。旧写者 B 要从 `open` 进入 `frozen`。下图跟踪的是**一条本地所有权行**接受业务写的状态。D 开始和结束复制都保持 `closed`，仅由 `copy_open` 决定复制事务能否写入。

```mermaid
stateDiagram-v2
    direction TB
    state "进入本代之前" as Before {
        state "此分片无该账户的行" as None
        state "较低代次 frozen" as LowFrozen
    }
    state "closed：已准备的候选<br/>(owner, epoch, candidate_id)" as Closed
    state "open：接受业务写" as Open
    state "frozen：本代终态" as Frozen

    None --> Open: 首次初始化<br/>权威目录唯一指定初始 owner
    None --> Closed: prepare<br/>由当前权威代次授权
    LowFrozen --> Closed: prepare<br/>新 epoch 高于持久下限
    Closed --> Closed: 相同 prepare 重试<br/>读回同一候选
    Closed --> Open: 开门<br/>匹配目录 CAS 写入的 decision_id
    Closed --> Frozen: 同行条件更新<br/>中止复制、败选或回退
    Open --> Frozen: 同行条件更新<br/>等持锁业务事务结束
    note right of Frozen
        本代保持 frozen
        下一次 prepare 要用更高 epoch
        从上方“较低代次 frozen”进入新代
    end note
```

图上的边还有几条容易漏掉的条件：

- 首次初始化只适用于此分片从未有过该账户的行；后续迁移不能伪装成首次初始化。
- 开门命令必须同时匹配账户、owner、epoch、`candidate_id` 和目录里的 `decision_id`。只看到 owner/epoch 相同不构成授权。
- 冻结与业务写作用在同一行上，所以原为 `open` 时，冻结要等已持锁的业务事务结束才完成（见下一节）。

除了“同代 `frozen` 不回退”，还有两条不变量让旧代次无法复活：

- **保留行或等价的代次下限。** `frozen` 是同一代的终态。删除这一证据会让旧指令有机会把分片当成从未初始化。提升副本为写主时，要保留这个下限或在对外开放前重新从权威端核对。
- **待定候选需要有明确去向。** 还在复制的候选可以用同一行上的 `closed` 且 `copy_open` 条件冻结。这个更新与关闭复制、准备终验争同一行，成功就能阻止旧候选再申请切换。若尚未发布的候选已经封住复制并申请切换，先从权威目录证实旧 CAS 已经落败，再冻结它、准备更高代次。目录离开已经发布的 owner/epoch 之前，该 owner 必须先在本地持久化冻结状态。

### 每笔业务写怎样检查所有权

假设 `op-9` 经授权后带着 `B/7` 到达 B，要把 `acct-17` 的报表 42 从 `queued` 改成 `ready`。只在事务外看见一次 `open` 不够，冻结可能在检查和写入之间插入。应用先用共享锁锁住本地所有权行，检查状态，再在**同一事务**里完成业务写。以下是 PostgreSQL 18 的应用伪码。

```text
BEGIN ISOLATION LEVEL READ COMMITTED
row = SELECT owner_shard, epoch, state
      FROM account_ownership
      WHERE account_id = :account_id
      FOR SHARE
if row_count != 1 or row != (request_owner, request_epoch, open):
    ROLLBACK
    reject, or refresh the authoritative route
else:
    result = apply the update and save or reuse its idempotent result for :operation_key
    if result created a new business effect:
        INSERT local_business_commits(account_id, owner, epoch, operation_key)
        VALUES (:account_id, :request_owner, :request_epoch, :operation_key)
    COMMIT
```

`FOR SHARE` 让多笔业务事务可以同时持锁，而冻结用的 `UPDATE` 要等它们全部结束。在 Read Committed 下，等到并发更新提交后，加锁语句返回的是更新后的行版本，所以应用必须在拿到锁之后再检查状态。若改用互斥锁，账户内所有写入都会被串行化，本协议不需要付这个代价。

`op-9` 首次生效时，把 `ready`、按[原操作键保存的结果](conditional-writes-and-idempotent-records.md#同一操作怎样被认出来？)和 `local_business_commits` 中的一行一起提交。目标 D 要复制报表和幂等结果，这样重试才能读到它。**本地提交账本**只记录本节点本代新产生的业务效果，因此从 B 复制的结果和只读回原结果的重试都不计入 D 的账本。回退时会用它判断 D 有没有新增效果。

![写请求先解析账户并授权，再按 owner/epoch 路由，由分片内所有权行决定接受、刷新或暂停](resources/i7-sharding-request-route.svg)

*图中授权后的请求先带着目录里的 B/7 到 B，最终由分片本地的事务检查决定能否写入。*

## 快照 S 与变更流：怎样无缝追平

consistent snapshot (一致快照) S 提供 `acct-17` 的基线。假设报表 42 在 S 中还是 `queued`，而 `op-9` 在取得 S 后才提交。仅复制快照，D 会停留在 `queued`，也没有 `op-9` 的幂等结果。要补上这两项，需要把基线之后的源端提交一起保存，并在基线写完后重放。

![快照 S 提供回填基线，S 之后的变更在基线完成后按源端顺序重放到 D](resources/i7-snapshot-cdc.svg)

要做到无缝，需要满足三条：

1. **没有复制缺口。** 快照 S 和 change data capture (变更数据捕获，CDC) 的起点必须属于同一份复制约定。源端在快照期间继续服务时，S 之后的变更要可靠保留到目标追上；复制槽、日志保留空间或 CDC 缓冲一旦丢了必要的区间，“后来重新连上”不等于没有缺口，必须重建快照或重新建立起点。还要监控消费积压和源端剩余空间：复制槽会阻止尚需的日志被清理，长期不推进会占满磁盘。
2. **先写基线，再应用变更。** 按源端事务顺序应用 `op-9` 后，D 应保持 `ready`。若并行回填，一次迟到的快照写入就可能把这行盖回 `queued`。并行方案需要用行版本或日志位置判定先后。
3. **复制完整的业务效果。** CDC 要包含该账户的插入、更新和删除，保留稳定主键和事务顺序，每条变更都带有能定位到账户的键列。同一候选内按源位置或等价的变更标识去重。D 的本地所有权行在回填前单独准备，复制流只应用业务数据。

追平的日志位置里可能夹着别的账户的事件，但这次只应用 `acct-17` 的数据。这要求应用的事务以账户为边界：若一笔源事务原子地改了多个账户，协议把它拆开应用后，那笔事务的原子性就丢了，需要重新设计事务边界或改用能保留原子性的协调方案。

> [!info] 实例：PostgreSQL 18 的逻辑解码（核对于 2026-11-13）
> 若先导出快照、再独立启动捕获，两步之间的提交可能两边都没记录。除了停写后取得一致起点，也可以用 PostgreSQL 18 的 logical decoding (逻辑解码)，通过流复制接口创建逻辑复制槽时导出配套快照。变更位置用 LSN (log sequence number，日志序列号) 表示。复制槽要保留仍需的预写日志，崩溃重启后也可能重发。UPDATE 和 DELETE 带出哪些旧行列，取决于 replica identity (复制标识)。

## 冻结源端：同一行上的兼容锁与冲突锁

D 接近追平时，先让 B 的入口停止接收**新的**业务事务，免得队列继续变长。但入口关闭并不会让已经准入、正在执行或正在等所有权行锁的事务消失；它们必须由数据库来排序。

冻结事务更新同一行所有权记录：

```text
BEGIN
changed = UPDATE account_ownership
          SET state = 'frozen'
          WHERE account_id = $1
            AND owner_shard = 'B' AND epoch = 7 AND state = 'open'
          RETURNING account_id
if changed != exactly one account_id:
    ROLLBACK
    reread the authoritative state; do not claim B/7 was frozen
else:
    emit the barrier message (next section) in this same transaction
    COMMIT
```

若 `op-9` 先拿到 `FOR SHARE` 锁，冻结 `UPDATE` 就要等它提交或回滚。若冻结先拿到锁并提交，`op-9` 拿到锁时读到 `frozen`，便停止。下面的图顺着同一条所有权行画出两条路径，并展示两者如何汇到同一个日志屏障。

![停止准入后，业务事务 op-9 与冻结事务在同一所有权行上排序](resources/i7-freeze-barrier.svg)

## 屏障位置 L：怎样证明目标已包含所有已提交写

冻结事务和所有获准的 B/7 写入已经在同一行上排好顺序。为了让 D 在流里认出这个分界，冻结事务同时写一条**事务性逻辑消息**。消息所在源事务的**提交位置**定义为 L，排在全部获准的 B/7 提交之后。PostgreSQL 可用 `pg_logical_emit_message(true, …)` 写这条消息，使用 `pgoutput` 捕获时要启用 `messages` 选项。

收到 L 这条消息时，之前收到的变更可能还在排队。D 要等从 S 到 L 的提交都已按序处理，才能把**连续应用位置**推进到 L。流里别的账户的事务可以跳过其数据效果，但仍要确认该位置已经处理。复制延迟低或服务器已收到更大的 LSN，都无法证明这段没有漏应用。

D 应用每笔源事务时，把业务效果、复制来的幂等结果和“已连续应用到哪里”的检查点放在**同一个目标事务**里提交。检查点只有随事务提交后，才代表这些效果已持久可见。

> [!example] op-9 与冻结的两种先后
> 从快照 S 中状态为 `queued` 的报表 42 出发。
>
> - **op-9 先拿到共享锁并提交：** 冻结要等它结束，L 在它之后。D 追到 L 时，已在同一目标事务里应用了 `ready`、复制了幂等结果并推进了检查点。D/8 开放后，`op-9` 的超时重试读到已复制的幂等结果，不会再生成一份业务效果。
> - **冻结先拿到锁：** `op-9` 读到 `frozen` 并回滚，B 上没有 `ready` 更新，也没有幂等结果；它的重试最终到 D 上正常执行。

L 给出了复制该停在哪儿。数据是否正确还要核对：迁移范围的主键覆盖完整，报表 42、作业和幂等记录可查，账户内唯一约束成立。可按风险核对行数、按稳定主键范围的摘要或校验和、关键聚合值。只比总行数会让缺一行和多一行互相抵消。初验发现差异时先修数据，最终校验在封住复制写入之后做。

## 切换目录并开放目标

D 作为 `D/8/closed/C8` 已经连续应用到 L 并通过初验。现在要固定这份数据，再把接受业务写的权力交给 D。

1. **封住复制写入并终验。** 每笔复制事务在 `C8` 的所有权行上持共享锁，只在 `closed` 且 `copy_open` 为真时写。用同一行上的条件更新关掉 `copy_open`，这样会等已持锁的复制结束，也会拒绝之后到达的旧复制。此时业务写仍关着，可以校验静止的数据。
2. **目录 CAS。** 以已冻结的 B/7 对应的完整目录记录为预期值，原子写入 `D/8 + C8 + decision_id=K8`。CAS 未命中或应答未知时，重读权威目录确认谁赢。确认 `C8` 已不可逆地落败，才能在 D 上冻结候选，再准备更高代次。
3. **开放目标。** 拿到目录选定 `D/8 + C8 + K8` 的证据后，D 才执行 `D/8/closed/C8 → D/8/open/C8`，并在同一次更新里记录 K8。授权须匹配账户、owner、epoch、候选和目录决策，本地行还要处于 `closed` 且复制写入已关闭。

从 B/7 冻结到 D/8 开放之间，可能暂时没有写者。即使目录已指向 D/8，只要本地还在 `closed`，D 就继续拒绝业务写。

切换后，请求可能拿着旧路由到达 B：

- B 本地已是 `frozen`，拒绝写入。
- 入口能查到权威目录、确认 owner/epoch 已变时，返回 stale-route (路由过期)，客户端刷新路由后重试。
- B 只知道自己被冻结、查不到目录时，返回可重试的暂时不可用；目标与代次匹配但本地仍为 `closed` 时也一样。这两种情况都不能报 stale-route。
- 超时的写入要保留原操作键，并在新的写者上查询结果或安全重试。刷新路由只解决这一轮该发往哪里，每次重试仍要授权。原请求的结果为什么可能已经提交，见[写请求超时后，怎样查清结果并安全重试？](../services/deadlines-retries-and-unknown-outcomes.md)。

这套栅栏只管写。按旧缓存仍读 B 的请求不会被拦截，也没有新鲜度保证；副本读的延迟、旧路由读的处理、read-your-writes 要由单独的读取契约规定。一次陈旧读的结果也不能用来证明旧库没有提交。

## 出错时能不能退回旧库？

先看目录是否已经选了 D。若还在 B/7，回 B 与继续迁 D 仍可争同一个目录条件。若已选 D/8，先冻结 D/8，再判断 D 有无新的业务提交。只在冻结后确证账本为零，才知道 B 可以直接接回写入。

| 失败时的状态 | 能否回 B | 做法 |
| --- | --- | --- |
| B/7 冻结之前（快照、捕获或回填失败） | B 本来就是唯一写者 | CDC 区间完整时，可从已提交的检查点续跑。若有缺口，冻结还在复制的候选。用更高代次准备 D，清理旧候选的残留，再用新快照和配套的流重建 |
| B/7 已冻结，目录仍是 `B/7` | 可以，但只认 CAS 的赢家 | B 有冻结时的完整数据，可在本地准备 `B/8/closed`。它和 `D/8/closed` 的 CAS 都要求目录仍为 B/7，只有胜出者能开放。输家先确认落败，再冻结自己的候选行 |
| 目录已是 `D/8`，冻结后确认 D/8 账本为零 | 可以 | 在 D 上将 `closed` 或 `open` 冻结并排空写入后，从权威写主以新快照读 epoch 8 的本地账本。若确认为零，先处理 B 上可能遗留的落败候选，再准备 `B/9/closed`，经目录 CAS 获胜后开放 B/9 |
| 目录已是 `D/8`，账本有提交或无法确认 | 不能直接回 B | 保持 D 为权威。能证明 D 数据完整后，可以经目录开放新代次 `D/9`。若需要退回 B，先把 D 的效果反向追平到 B，核验后再切 |

暂停接流量后仍要等冻结提交再查账本。否则账本刚查到零时，之前已经取得写资格的事务还可能提交。一旦 D/8 成为 `frozen`，迟到的 K8 开门命令匹配不到 `closed`。若 K8 先开门，冻结要等已获准进入的事务结束。账本缺失或无法确认写主保留了全部提交时，无法用空账本证明零提交。

![目录切换与目标开门分开提交；安全回退取决于目标是否已有业务提交](resources/i7-owner-cutover-rollback.svg)

*图从 C8 追到 L 开始。先封住复制并终验，再争目录 CAS。若 C8 胜出，开放与回退仍要在 D 的同一行上排队。*

> [!info] 实例：Vitess 24.0 的重分片流程（核对于 2026-11-13）
> 手工重分片要自行跟踪复制、核对数据并修改路由。Vitess 24.0 把这些步骤放进工作流，提供 VDiff 核对数据。旧流程要分别切读和写，`SwitchTraffic` 可以按 tablet（数据库实例）的角色切换，也可以一次切换全部流量。操作者仍要确认复制进度和回退条件。本章的所有权行、CAS 条件和零提交回退规则属于教学协议。

## 单写者搬迁是栅栏原理的一个实例

即使 `op-9` 已路由到旧库，B/7 一旦冻结就无法再提交它。如果它赶在冻结前提交，结果随变更流到了 D/8，后续重试可凭原键查回。条件写、原操作键和事务边界接下来会用在服务主线中，入口是[一次 HTTP 请求怎样从浏览器到达服务，又带回什么？](../services/http-semantics-and-transport.md)

> [!info]- 来源
> - 快照与逻辑复制流衔接、复制槽保留 WAL 并可能在崩溃后重发、消费者去重：[PostgreSQL 18, Logical Decoding Concepts](https://www.postgresql.org/docs/18/logicaldecoding-explanation.html)，§47.2；UPDATE/DELETE 旧行列取决于 replica identity：[Logical Decoding](https://www.postgresql.org/docs/18/logicaldecoding.html)，§47 开篇；LSN 与 WAL 位置：[WAL Internals](https://www.postgresql.org/docs/18/wal-internals.html)，§28.6；复制进度跟踪：[Replication Progress Tracking](https://www.postgresql.org/docs/18/replication-origins.html)，§48。核对于 2026-11-13。
> - 事务性逻辑消息 `pg_logical_emit_message(true, …)`：[System Administration Functions](https://www.postgresql.org/docs/18/functions-admin.html#FUNCTIONS-REPLICATION)，§9.28.6；`pgoutput` 需启用 `messages` 选项才输出这类消息：[Logical Streaming Replication Protocol](https://www.postgresql.org/docs/18/protocol-logical-replication.html)，§54.5。核对于 2026-11-13。
> - 行级锁阻塞冲突的更新直到持锁事务结束、`FOR SHARE` 与更新冲突：[PostgreSQL 18, Explicit Locking](https://www.postgresql.org/docs/18/explicit-locking.html)，§13.3.2；Read Committed 下等待后返回并重检更新后的行版本：[Transaction Isolation](https://www.postgresql.org/docs/18/transaction-iso.html)，§13.2.1。核对于 2026-11-13。
> - Vitess 重分片、VDiff、替换 `SwitchReads` / `SwitchWrites` 的 `SwitchTraffic` 及反向切流：[Vitess 24.0, Reshard](https://vitess.io/docs/24.0/reference/vreplication/reshard/)，“Workflow options”下的操作说明。
> - 所有权表、状态转换、本地提交账本、目录 CAS 与回退规则是本章定义的教学协议，不是 PostgreSQL 或 Vitess 的功能；B/7、D/8、C8、K8、L、op-9 为本章合成标识。
