# ORM 会话怎样借用连接，连接池为什么会耗尽？

上一章追踪的是 SQL 里的行怎样变成汇总结果。现在顺着一条应用请求追踪另一条时间线：从申请连接、执行 SQL，到还回连接、发送响应。即使 SQL 只需 10 ms，请求也可能在借到连接前就超时。要解释这种故障，得先知道连接究竟在谁手里、从何时开始被占用。

本章用 SQLAlchemy 2.0 的 object-relational mapping (对象关系映射，ORM) 和 PostgreSQL 18 举例。以下借还时点以这里的一会话、一数据库的写法为准。

## 案例：一次报表读取与一个分页导出 worker

用同一个报表服务的两条路径观察占用时长。同属账户 `acct-17`，一个请求取完一行即可返回，一个任务要反复取页。

- **请求读取** `load_report`：查出报表 42，取 ID、状态和版本放进响应。
- **分页导出**：后台 worker 按页读取该账户一个季度的活动记录，每页 100 行、最多 12 页。怎样翻页不重不漏留给下一章，本章只看它怎样借还连接。

池配置是教学设定：每个服务进程一个池，`pool_size=8`、`max_overflow=2`、`pool_timeout=2`（秒）。

## 会话、事务、连接与连接池各管什么？

每次请求都新建连接、执行 SQL 后关闭，是低频脚本里容易管理的做法。对持续处理短查询的服务，同一进程若反复建连，每次都要为数据库握手与认证付费，突发请求还可能同时打开很多连接。连接池让串行请求可以复用空闲连接，并限制并发借出的数量；它也会保留闲置连接，在满载时让新请求排队。SQL 和事务边界照旧。

先看同一次访问中的四个角色。在本例里，应用给 ORM 会话划出事务范围，会话在需要时向长期存活的池借连接，由连接把 SQL 发到数据库。

| 边界 | 保存什么 | 生命周期 |
| --- | --- | --- |
| ORM 会话（SQLAlchemy `Session`） | 这次工作加载的对象和还没发给数据库的修改 | 本例每个请求或每页工作各建一个 |
| 事务 | 一组 SQL 的原子边界：一起提交或一起回滚 | 从开始到 COMMIT 或 ROLLBACK |
| 连接 | 与数据库服务器的一条通信通道，承载事务 | 由池借出给一个事务，事务结束后归还 |
| 连接池（SQLAlchemy `Engine` 内的池） | 可复用的空闲连接，以及同时借出数量的上限 | 每个进程一个，长期存在 |

Session 用 identity map (身份映射) 管理已经加载的对象。同一会话里两次查询得到同一实体时，会复用同一个 Python 对象。按条件重新查询仍可能发送 SQL。

ORM 会话是可变的事务状态，不能被并发的执行者共用：并发线程各用自己的 `Session`，并发的 asyncio Task 各用自己的 `AsyncSession`。不要把某个线程里的会话留给之后的请求。

## 连接在什么时候借出，什么时候归还？

本例每个进程长期持有一个 `Engine` 和它的连接池。进入 `session.begin()` 只是为这次工作划出事务范围。直到执行第一条 `SELECT` 等需要和数据库通信的操作，Session 才借出连接。显式调用 `Session.connection()` 也会提前借出。图中借出的连接在事务结束时先归还，随后再关闭这个局部 Session。

```mermaid
%%{init: {"flowchart": {"wrappingWidth": 320}}}%%
flowchart TD
    Start[创建局部 Session，进入事务范围] --> Need[第一次需要与数据库通信]
    Need --> Pool{"向连接池申请连接"}
    Pool -->|"借到连接"| Q[执行 SQL，在事务内取完结果]
    Pool -->|"等满 pool_timeout"| Timeout[业务 SQL 未发出<br/>没有连接可归还]
    Q -->|正常结束| C[COMMIT]
    Q -->|查询出错| R[ROLLBACK]
    C --> Back[连接归还池]
    R --> Back
    Back --> Close[关闭局部 Session]
    Timeout --> Close
```

几个时点容易混淆：

- **flush (写出待处理变更) 仍在事务内。** `flush()` 把待写的对象变更发成 SQL。数据库在 `INSERT` 时生成的主键，此时可能已能在对象上读到，若事务随后回滚，对应的行仍会撤销。
- **flush 出错后，会话要先清理。** 异常从 `session.begin()` 上下文传播出去时，事务自动回滚。若代码捕获异常后还想复用同一个会话，必须先显式回滚，或关闭并丢弃它。
- **close 不是关库。** `Session.close()` 结束未完成的事务并归还连接，数据库服务器不受影响。
- **一个会话可以先后跑多笔事务，**但每笔都有自己的结束点，连接在每笔结束时归还。

## 一次请求怎样有界地读数据库？

下面是 `load_report` 的同步写法。`Report` 已映射；`require_account_permission` 是示意的授权函数，不是 SQLAlchemy API。

~~~python
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import QueuePool

engine = create_engine(
    database_url,
    poolclass=QueuePool,
    pool_size=8,
    max_overflow=2,
    pool_timeout=2,
)

def load_report(principal_id: str, requested_account_id: str, report_id: int):
    account_id = require_account_permission(
        principal_id, requested_account_id, action="report:read"
    )
    with Session(engine) as session, session.begin():
        report = session.scalar(
            select(Report).where(
                Report.account_id == account_id,
                Report.id == report_id,
            )
        )
        if report is None:
            return None
        return {"id": report.id, "status": report.status, "version": report.version}
~~~

这段代码有四个有意的选择：

1. **先授权，再按可信的账户范围和报表 ID 一起查。** 只按报表 ID 取数会越过账户边界；为什么每次请求都要重新授权，见[服务怎样逐次确认这个主体能对这份资源做这个动作？](../services/per-request-authorization.md)。
2. **`session.begin()` 给事务一个明确的结束点。** 执行 `return` 时先算出要返回的值，随后退出两个上下文：内层正常提交、归还连接，外层再关闭会话。调用方拿到返回值时，连接已经可供下一次访问使用。
3. **在提交前复制出响应字段。** SQLAlchemy 默认在提交时让已加载对象的属性过期（`expire_on_commit`）。提交后会话仍打开时读 `report.status`，会再发一次查询、再借一次连接；会话关闭后再读，则可能抛 `DetachedInstanceError`。返回普通字典，就不会把懒加载带出事务边界。
4. **检查 ORM 实际发出的 SQL。** ORM 适合表达实体关系和变更跟踪；批量操作或数据库特有的查询可以直接用参数化 SQL。无论哪种写法，查询计划、唯一约束和隔离语义都由数据库针对实际语句决定。

分页导出 worker 也先把这一页需要的字段取完，在同一页的短事务结束后归还连接，再格式化、压缩和写出。事务结束到下一页开始之间，连接可供别的请求使用。下一章会用这个间隔解释两页为何可能看到不同数据。

## 长时间持有连接怎样让池耗尽？

池有空闲连接就直接借，没有空闲但还没到上限就按需建连。先看已到上限的情形：调用者排队等别人归还，等满 `pool_timeout` 仍未借到就失败。此时业务 SQL 还没发出去。

借出之后，到事务结束归还之前，这条连接一直被占着。占用它的不只是 SQL：事务内等待远端 HTTP、边持有事务边发送长响应、排队等别的资源、做与数据库无关的 CPU 工作，都算。

> [!example] 一条连接怎样让 10 ms 的查询在发出之前超时
> 合成配置：`pool_size=1`、`max_overflow=0`、`pool_timeout=2` 秒。
>
> - `t=0`：请求 A 借到唯一的连接，查完报表后仍在事务里等远端服务。从借到还合计占用 3 秒。
> - `t=0.1`：请求 B 到达并申请连接。它的 SQL 只需 10 ms，但连接被 A 占着，B 开始排队。
> - `t=2.1`：B 等满 2 秒，池等待超时。B 的 SQL 一次也没执行。
> - `t=3`：A 结束事务并归还连接，B 已经失败。
>
> 如果读完报表即可结束事务，就先还连接，再发远端请求。调大 `pool_timeout` 可能让这次 B 等到连接，但 A 仍会占用这条连接 3 秒。

## 池超时之后，怎样找到占着连接的人？

上例中，B 的日志只能给出等待区间 0.1–2.1 秒。要找占用者，需要拿这段时间去查同一个池的借还记录。A 在 0 秒就已借出，虽然它的借出事件不在 B 的等待区间里，借用仍覆盖了整个区间。

**事先要记录的数据：**

- 每次申请连接：请求或任务执行的 ID、进程标识、池标识、申请时刻。计时从可能借出连接的那个调用之前开始。
- 每次成功借出（checkout）与归还（checkin）：连接标识、时刻、持有者的请求 ID 或任务尝试 ID。若要和数据库侧对照，再记下这条连接的 PostgreSQL 服务端进程号（backend PID）。
- 三种失败分开计数：物理建连失败、池等待超时、SQL 执行超时。

**事后定位的步骤：**

1. 在 B 所在的**同一进程、同一个池**里，找出 B 等待期间处于借出状态、尚未归还的所有连接，包括 B 开始等待之前就已借出的连接。
2. 按持有者的 ID 查应用 trace (追踪)，看它持有连接期间是在执行 SQL、等待远端，还是做其他工作。
3. 用 backend PID 对照故障当时采集的 `pg_stat_activity`。这张视图显示当前活动，故障结束后再查无法重建当时的等待。

| 观察 | 判断 | 下一步 |
| --- | --- | --- |
| 申请到超时很久、借出数达到上限、B 没有任何 SQL 事件 | B 排在池里，没有发出 SQL | 按上面的步骤找持有者 |
| 持有者借出到归还很久；`pg_stat_activity` 显示 `idle in transaction`、`wait_event_type = 'Client'`，且 `xact_start` 很早 | 事务开着，数据库在等客户端发下一条命令；应用可能在事务里等远端或在发送响应 | 对照同一 trace 的远端等待区间，收窄事务 |
| SQL 已开始，执行期间 `wait_event_type = 'Lock'` | SQL 在等数据库锁 | 先找阻塞事务和被锁的资源，不要先扩大池 |
| 等待普遍偏高，但多数连接的借出时长很短，且同时借出已到上限 | 每次占用都短，只是同时到达的请求超过了池的并发 | 限制 API 或 worker 的并发，或在数据库总连接预算内调整池 |

查询慢、查完一批对象后逐个补查（N+1 查询）、锁等待或遗漏结束事务，都会拉长借出到归还的时间。应用还要保留池超时这个信号。

- **重试会再申请连接。** 池已饱和时不设截止时间地重试只会加长队列；应按请求或 job 的总预算拒绝、延后或失败。
- **池超时不是空结果。** 它是一次失败，不能改写成“没有数据”返回给调用方。

> [!info] 实例：SQLAlchemy 2.0 的池事件
> `PoolEvents.checkout` 只在成功借出时触发。B 超时没有 checkout 事件，要用它的等待区间找当时的持有者。`PoolEvents.checkin` 标记归还，`PoolEvents.connect` 标记物理连接建成。若要知道建连耗时，应在驱动的 connect 调用前后各记一次时间。

## 整套部署最多会开多少数据库连接？

上线时需要把同时借满的情形也算进去。配置相同的各服务进程，各自持有一个 `Engine` 和池时，上限是下面三个数的乘积。

**连接预算 = 副本数 × 每副本进程数 × (pool_size + max_overflow)**

本例 4 个副本，每副本 3 个进程，共 12 个池。每个池同时最多借出 `8 + 2 = 10` 条，合计上限 `12 × 10 = 120`。实例启动时按需建连，实际已打开的连接数可以更少。API 和 worker 若各有一组池，就各算一份上限，同其他进程（例如迁移任务）的预算相加，再给管理和恢复留余量。

两个参数的含义要准确：

- `pool_size` 是池最多能保留的空闲连接数。`max_overflow` 是超过它之后还允许同时多借出的连接数。两者之和限制同时借出的峰值。
- 连接没有永久的“基数”或“overflow”身份。归还时若空闲队列还有位置，这条连接就被保留，不论它当初是不是额外借出的；队列满了，这次归还的连接才被关闭。

不要跨 `fork` 共享父进程已经打开的连接，两个进程会在同一条套接字上交错收发。做法二选一：在每个子进程里创建 `Engine`；或在子进程初始化时对继承来的 `Engine` 调用 `engine.dispose(close=False)`，丢弃继承的池而不关闭父进程的连接，让子进程建自己的池。

## 连接预算交给容量规划，翻页交给下一章

连接预算决定[一条异步管线有多少工作能同时进入数据库](../services/capacity-admission-and-backpressure.md)。对当前的导出 worker，每页还连接是为了缩短占用。下一章从这个选择接着问：[两页之间若发生插入或删除，下一页究竟从哪里读起？](keyset-pagination-and-snapshots.md)

> [!info]- 来源
> - 会话的身份映射、工作单元、flush/commit/rollback、close 归还连接，`Session` 不是查询缓存，`Session`/`AsyncSession` 不能被并发线程或 Task 共享：[SQLAlchemy 2.0, Session Basics](https://docs.sqlalchemy.org/en/20/orm/session_basics.html)，`What does the Session do?`、`Flushing`、`Closing`、`Is the Session a cache?`、`Is the Session thread-safe?`，核对于 2026-11-12。
> - 提交时属性过期与事务边界：[Transactions and Connection Management](https://docs.sqlalchemy.org/en/20/orm/session_transaction.html#managing-transactions)；`Session.connection()` 借出连接的时点：[Session API](https://docs.sqlalchemy.org/en/20/orm/session_api.html#sqlalchemy.orm.Session.connection)。核对于 2026-11-12。
> - `QueuePool` 参数、按需建连、`pool_size + max_overflow` 并发上限、fork 后不共享连接与 `dispose(close=False)`：[SQLAlchemy 2.0, Connection Pooling](https://docs.sqlalchemy.org/en/20/core/pooling.html)，`Connection Pool Configuration`、`QueuePool`、`Using Connection Pools with Multiprocessing or os.fork()`，核对于 2026-11-12。归还时按空闲队列容量决定保留或关闭，对照 [SQLAlchemy 2.0.44 QueuePool 实现](https://github.com/sqlalchemy/sqlalchemy/blob/rel_2_0_44/lib/sqlalchemy/pool/impl.py#L129-L166)。异步 Engine 使用兼容 asyncio 的池实现，本章代码是同步路径。
> - 池事件：[PoolEvents.checkout](https://docs.sqlalchemy.org/en/20/core/events.html#sqlalchemy.events.PoolEvents.checkout)、[PoolEvents.checkin](https://docs.sqlalchemy.org/en/20/core/events.html#sqlalchemy.events.PoolEvents.checkin)、[PoolEvents.connect](https://docs.sqlalchemy.org/en/20/core/events.html#sqlalchemy.events.PoolEvents.connect)；池达到上限后的等待超时：[SQLAlchemy 2.0 Error Messages, QueuePool limit … reached](https://docs.sqlalchemy.org/en/20/errors.html#queuepool-limit-of-size-x-overflow-y-reached-connection-timed-out-timeout-z)。核对于 2026-11-12。
> - `pg_stat_activity` 的 `state`、`xact_start`、`wait_event_type` 字段与 `idle in transaction`、`Client`、`Lock` 等取值：[PostgreSQL 18, The Cumulative Statistics System](https://www.postgresql.org/docs/18/monitoring-stats.html#MONITORING-PG-STAT-ACTIVITY-VIEW)，§27.2.3，核对于 2026-11-12。
> - 池配置、副本与进程数、一槽连接时间线为本章合成设定，数值为手算。
