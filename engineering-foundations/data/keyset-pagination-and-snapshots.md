# 怎样无重复、无遗漏地分页读取一个还在变化的集合？

上一章的导出 worker 每页读完就还连接。集合 API 也常把列表分几次读，两次之间都可能有人增删数据。要先分清两种承诺：按顺序继续列出整个扫描期间都符合条件的行，或完整重现某一时刻的集合。前者要记住翻到了哪儿，后者还要固定每一页看见的数据版本。

## 按偏移翻页为什么会漏项和重复？

`acct-17` 原有报表 40、41、42，按 ID 升序每页取 2 行，第一页读到 40、41。`LIMIT 2 OFFSET 2` 取下一页时，先跳过排序后的前 2 行。下图把删除 40 和插入 39 分成两个场景，对照固定跳过两行与从键 41 续读的结果。

![第一页读取 40、41 后，删除 40 时 OFFSET 2 漏过 42，插入 39 时 OFFSET 2 重复返回 41；两种变化下 id > 41 都只返回 42](resources/keyset-vs-offset-shift.svg)

数据库仍要算出被跳过的行，大偏移量因此会增加查询成本。把上页最后一行的排序键当成边界，下一页就能从同一个键后继续。

## 键集分页：用最后一行的完整排序键续读

keyset pagination (键集分页) 保留原来的筛选和排序，把上一页最后一行的完整排序键存成 cursor (游标)。升序查询从比游标**严格更大**的键开始，对应[有序查找的 upper_bound](../computation/ordered-search-and-two-pointers.md#边界查找：lower_bound%20与%20upper_bound)。图中新插入的 39 落在游标之前，因此不会补读。若列表稳定且需要按页码直跳，偏移分页更直接。

转到导出 worker。不同事件可能在同一时刻发生，所以 `account_events` 要用 `(occurred_at, event_id)` 一起排序。只保存时间，翻页恰好停在同一时刻的一批事件中间时，就不知道这一批读到了哪一条。

~~~sql
SELECT event_id, occurred_at
FROM account_events
WHERE account_id = :account_id
  AND occurred_at >= :start_at AND occurred_at < :end_at
  AND (occurred_at, event_id) > (:after_time, :after_id)   -- 第一页省略这一行
ORDER BY occurred_at, event_id
LIMIT :limit;
~~~

`(occurred_at, event_id) > (:after_time, :after_id)` 是 row value comparison (行值比较)，先比时间，相等时再比事件 ID，与这里两列都升序的 `ORDER BY` 一致。例子取第二季度 `[2026-04-01T00:00:00Z, 2026-07-01T00:00:00Z)`，包括起点，排除结束点。`:name` 表示由应用绑定的参数。

这个构造要成立，排序键必须满足三个条件：

1. **完整排序键唯一。** `occurred_at` 可能重复，所以要接上唯一的 `event_id`。没有唯一的末位键，同一时刻的几行在页边界上没有确定的先后，游标无法区分“读过的”和“没读过的”。
2. **排序键非空。** 行值比较若要靠含 NULL 的列区分先后，结果就是 UNKNOWN，续读时可能漏行。
3. **排序键写入后不改。** 某行的键在扫描期间改变，它可能被读两次或一次也读不到。

游标取**本页最后一行按排序键顺序排列的字段**。上面的 SQL 返回列顺序是 `event_id, occurred_at`，构造游标时要按排序键重排成 `(occurred_at, event_id)`，不能把整行原样当游标。

> [!example] 页大小 2 时的游标
> 为了逐行检查，把页大小从 100 缩到 2。三条都是 `acct-17` 在 2026-04-01 的事件，以下时间为 UTC：`(event_id=100, 10:00)`、`(101, 10:00)`、`(102, 10:01)`。
>
> - 第一页返回 100、101，游标是最后一行的 `(10:00, 101)`。
> - 第二页条件 `(occurred_at, event_id) > (10:00, 101)`，排除同一时刻且 ID 不超过 101 的两条，只返回 102。返回 1 行意味着这次查询所见的候选已取完。
> - 若游标错取成 `(10:00, 100)`，第二页会返回 101、102，101 被重复读出。

如果排序改为 `occurred_at DESC, event_id ASC`，时间更早的排在后面，同一时间则是 ID 更大的排在后面。续页条件要把两个方向展开成 `(occurred_at < :t OR (occurred_at = :t AND event_id > :id))`。对上面的升序查询，可以用 `(account_id, occurred_at, event_id)` 先找账户区间，再按顺序续读，见[从过滤和排序推导索引列序](constraints-and-indexes.md#复合索引的列序怎样定？)。

一次完整扫到结束时，**全程存在、始终符合筛选条件且排序键没变的行恰好返回一次**。还没读到就被删除的行可能消失，在游标之前新插入的行也不会补读。如果要保证读到某时刻的每一行，还得让[所有页来自同一快照](#每页短事务，还是所有页同一个快照？)。

## 集合 API 的分页契约

worker 直接执行 `LIMIT n`，看到短页就知道这条查询所见的结果已取完。API 客户端只看得见响应，服务也可能为控制耗时而少返回几条。因此 API 要明说客户端怎么续页、收到什么才算结束。

- **页大小。** 默认值和上限，例如默认 20、最大 100；下面的演示显式传 `limit=2`。
- **确定性排序。** 完整排序键唯一，同一批结果行的相对顺序由该键决定。
- **显式结束信号。** 例如 `next_cursor` 是必返回字段，最后一页返回 JSON `null`。客户端只在看到结束信号时停止。
- **短页不等于结束。** 服务端可能因资源上限少返回几项，但仍给出游标；客户端只凭“这一页不满”就停，会漏项。
- **不透明游标。** 客户端原样传回，不解析也不拼接。续页可以在允许范围内改 `limit`；筛选条件或排序变了，就要从第一页重新开始。
- **游标绑定上下文。** 游标里（或服务端按游标查到的记录里）绑定筛选条件、授权范围、过期时间和最后一行的完整排序键。未知或过期的游标返回错误（例如 `400`），提示调用方从头开始。
- **每页重新授权。** 游标不是授权凭据；权限可能在两页之间被撤销。

下面是报表列表的两页（报表 40、41 及其标题是合成数据）：

~~~http
GET /v1/accounts/acct-17/reports?limit=2 HTTP/1.1
Accept: application/json
~~~

~~~json
{"items":[{"id":40,"title":"Weekly digest"},{"id":41,"title":"Monthly overview"}],"next_cursor":"opaque-token-A"}
~~~

~~~http
GET /v1/accounts/acct-17/reports?limit=2&cursor=opaque-token-A HTTP/1.1
Accept: application/json
~~~

~~~json
{"items":[{"id":42,"title":"Service health"}],"next_cursor":null}
~~~

第一页读到 41，服务将排序键 `41` 和筛选上下文绑定到 `opaque-token-A`。客户端把它原样传回来，服务据此继续查 `id > 41`。第二页返回 42，客户端看到 `next_cursor: null` 才停止。如果游标内部只存偏移量 2，即使客户端用法完全相同，删除 40 后也还是会漏掉 42。

结束信号的写法因规范而异。Google AIP-158 规定最后一页的 `next_page_token` 为空字符串，并要求续页时除页大小外的参数与首页一致。选哪种写法都行，关键是写进契约、写进 schema（`next_cursor` 必填且允许 `null`），并作为兼容约束对待：改变结束标志会破坏已有调用方。错误怎样表示、契约怎样演进，见[怎样让调用方可靠地判断 API 的成功、失败和变化？](../services/api-contracts-errors-and-evolution.md)。前端长列表怎样使用这类游标，是[长列表的成本在哪里，分页和虚拟化各省掉什么？](../../frontend/delivery/long-lists-pagination-and-virtualization.md)的应用。

## 后台批量读取：页预算与“宁可失败不截断”

API 可以把游标交给下一次请求，后台导出却要在一次任务预算内读完。继续读到短页很简单，但范围过大时会长时间占用 worker。这里从已授权、已持久化的任务记录读取范围和页预算，以每页 100 行、最多 12 次查询为例。达到上限仍未证明读完就报告失败。

~~~python
PAGE_SIZE = 100
MAX_PAGE_BUDGET = 12

def iter_job_pages(job_id):
    job = load_authorized_export_job(job_id)   # 从数据库读任务并复查权限
    if not 1 <= job.max_pages <= MAX_PAGE_BUDGET:
        raise InvalidJobBudget(job_id)
    after = None
    for page_number in range(1, job.max_pages + 1):
        rows = load_account_page(               # 每页一个新会话与短事务
            job.account_id, job.start_at, job.end_at,
            after=after, limit=PAGE_SIZE,
        )
        if len(rows) < PAGE_SIZE:
            yield rows
            return                              # 短页：这个范围读完了
        if page_number == job.max_pages:
            raise RangeExceeded(job_id)         # 页预算用完且这一页仍满
        yield rows
        last = rows[-1]
        after = (last.occurred_at, last.event_id)
~~~

假设扫描期间集合稳定。若有 1,199 行，前 11 页各 100 行，第 12 页 99 行，可以确认读完。恰好 1,200 行时，第 12 页满页，和还有第 1,201 行的情况无法区分。代码在交出最后一页之前抛出“范围超限”。如果契约必须接受恰好 1,200 行，可以在最后一次查询中多取一行作探测。

迭代失败时，调用方丢弃未发布的部分输出。若已在对象存储留下私有产物，按[孤儿对象的删除条件](../services/job-retries-cancellation-and-cleanup.md#孤儿对象什么时候才能删？)清理。正常读完且产物写好后，worker 要[在同一事务中条件提交成功状态、结果引用和完成通知](../services/job-claims-leases-and-fencing.md#成功提交：只有一行加一次确认的提交才算数)。成功路径上，这笔事务确认提交后才[向 broker 发出消费者 ACK](../services/queue-delivery-and-acknowledgement.md#consumer%20ACK%20的规则)。

## 每页短事务，还是所有页同一个快照？

如果报表要求重现开始时的集合，那么已经在集合中、却在后面一页读到之前被删除的行也必须交付。PostgreSQL 的 [Read Committed (读已提交)](transactions-and-isolation.md#快照从什么时候开始？) 为每条查询取新快照。即使 12 次查询都放进同一笔 Read Committed 事务，也可能看到 12 个时间点。要保留开始时的集合，需要固定快照或读取保存下来的历史版本。

| 选择 | 得到什么 | 代价 |
| --- | --- | --- |
| 每页短事务（本例默认） | 读完一页先还连接，再格式化、压缩、写出 | 各页可以来自不同快照，续读保证只适用于全程符合条件且键值稳定的行 |
| 一笔有界的 Repeatable Read (可重复读) 事务覆盖所有页 | 所有页复用事务中首次查询取得的快照 | 一条连接从第一页一直占到最后一页结束，包括页与页之间的处理时间。长事务还会推迟旧行版本的清理 |
| 版本化快照（按快照版本或截至时间读取） | 每页仍可短事务，结果对应一个固定版本 | 数据模型要保存版本，读取要带版本条件 |

改成流式读取时尤其要算清第二种代价。若 worker 一直持有数据库游标，边读边把行推给压缩和写出，下游一慢，背压就沿管线传回读取端：读取暂停，但事务和连接还开着。于是“下游慢”直接变成“连接被占更久”，要计入连接池与 worker 执行槽的预算。背压怎样逐段传回源头，见[流怎样把“慢下来”逐段传回源头，中途失败又留下什么？](../runtime/stream-backpressure-and-partial-output.md)。确需同一快照时，明确选择有界长事务或版本化快照并核算代价，不要悄悄把短事务分页换成长游标。

跨 HTTP 请求若也承诺固定快照，服务续页时得能重新定位所需的数据版本。以报表 42 为例，如果它在第一、二页之间被删了，只查当前表并加 `updated_at <= 截至时间` 仍找不到 42。游标可以记录快照版本或截至时间，前提是数据源能按它读回历史状态。

## 读对之后，重复读取交给缓存

分页使长列表可以分批读。若访问主要集中在报表 42 的同一份展示内容上，仍会有很多相同的查询。下一章考虑复用已经读过的表示，回答[加了缓存之后，读到的数据最多会旧多久？](caching-and-staleness.md)

> [!info]- 来源
> - `LIMIT`/`OFFSET` 需要唯一稳定排序，`OFFSET` 跳过的行仍要计算：[PostgreSQL 18, LIMIT and OFFSET](https://www.postgresql.org/docs/18/queries-limit.html)，§7.6；行值比较从左到右逐列比较：[Row Constructor Comparison](https://www.postgresql.org/docs/18/functions-comparisons.html#ROW-WISE-COMPARISON)，§9.25.5。核对于 2026-11-12。
> - 长事务持有的旧快照会阻止清理仍可能对它可见的旧行版本：[PostgreSQL 18, Routine Vacuuming](https://www.postgresql.org/docs/18/routine-vacuuming.html)，§24.1.2 Recovering Disk Space，核对于 2026-11-26。
> - Read Committed 每条语句取快照、Repeatable Read 在事务内保持同一快照：[PostgreSQL 18, SET TRANSACTION](https://www.postgresql.org/docs/18/sql-set-transaction.html)，`ISOLATION LEVEL`，核对于 2026-11-12。
> - 不透明 page token、除页大小外续页参数须一致、最后一页 `next_page_token` 为空、短页不代表结束：[Google AIP-158, Pagination](https://google.aip.dev/158)，2019-02-18，Guidance，核对于 2026-11-12。
> - 偏移游标在删除后漏项、`[40, 41] → [42] + null` 两页回放、页大小 2 的游标例、12 页 × 100 行预算均为本章合成设定，结果为手算。
