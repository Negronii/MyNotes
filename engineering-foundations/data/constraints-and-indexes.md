# 约束守住哪些规则，索引又怎样服务读取？

上一章用复合主键裁决“这个预留键能不能再写一条”，也用同一组列查回已有记录。这里有两件事：constraint (约束) 规定哪些数据可以写入，index (索引) 提供访问这些数据的路径。先用库存表看数据库拒绝哪些错误，再用同一账户的任务列表看查询如何利用索引。

## 教学 schema 里有哪些表？

这是独立的 PostgreSQL 18 教学 schema (模式)，可在空库里建表。沿用 `inventory` 和 `reservations`，新增 `accounts`，让预留也能检查引用的账户是否存在。索引部分换用同一账户的 `report_jobs` 任务表。任务也要按幂等键回查，还要支持“最近创建的任务”这个新顺序。

~~~sql
CREATE TABLE accounts (
    account_id TEXT PRIMARY KEY
);

CREATE TABLE inventory (
    sku TEXT PRIMARY KEY,
    available INTEGER NOT NULL CHECK (available >= 0)
);

CREATE TABLE reservations (
    account_id TEXT NOT NULL REFERENCES accounts(account_id),
    principal_id TEXT NOT NULL,
    idempotency_key TEXT NOT NULL,
    request_fingerprint TEXT NOT NULL,
    sku TEXT NOT NULL REFERENCES inventory(sku),
    status TEXT NOT NULL CHECK (status IN ('reserved', 'cancelled')),
    PRIMARY KEY (account_id, principal_id, idempotency_key)
);

CREATE TABLE report_jobs (
    job_id TEXT PRIMARY KEY,
    account_id TEXT NOT NULL REFERENCES accounts(account_id),
    principal_id TEXT NOT NULL,
    idempotency_key TEXT NOT NULL,
    request_fingerprint TEXT NOT NULL,
    status TEXT NOT NULL CHECK (
        status IN ('queued', 'running', 'succeeded', 'failed', 'cancelled')
    ),
    created_at TIMESTAMPTZ NOT NULL,
    CONSTRAINT report_jobs_idempotency_scope_key
        UNIQUE (account_id, principal_id, idempotency_key)
);
~~~

![四张表的键与约束：账户和库存是父表，预留与任务通过外键引用它们](resources/database-constraints-and-indexes-schema.svg)

*两张子表中的作用域键都由账户、主体和幂等键三列一起组成。图中三列重复标出的 PK 或 UNIQUE 合在一起才是一个复合约束。`report_jobs` 还有自己的主键 `job_id`。*

`principal_id` 只是存下来的作用域值，没有主体表外键。认证和授权不会因为这一列或某个外键而自动完成。

## 每类约束守住什么，守不住什么？

应用可以先查输入是否合法，给用户即时反馈。可像上一章那样，两次预查都可能看不到同键记录。把必须守住的规则声明成约束，由数据库裁决写入，应用再把拒绝的原因告诉调用方。

| 要保护的事实 | 约束 | 能保证 | 守不住 |
|---|---|---|---|
| 每个账户、SKU、任务只对应一行 | `PRIMARY KEY` | 唯一且非空的行标识；即使没写 `NOT NULL`，PostgreSQL 主键列也拒绝 NULL | — |
| 库存是已知的非负数 | `NOT NULL` + `CHECK (available >= 0)` | 两者并用才拒绝负数和未知值 | 单独的 `CHECK` 放行 NULL |
| 子记录引用存在的父行 | `REFERENCES` | 本例的引用列都非空，所指的账户或 SKU 必须存在。删除仍被引用的父行会失败，级联删除要另外声明 | — |
| 一个作用域键最多一条记录 | 复合主键或 `UNIQUE` | 第二条同键记录被拒绝 | 不规定重放该返回什么，那是上一章的契约 |
| 状态取自允许的集合 | `CHECK (status IN (...))` | 当前值合法 | 不验证 `queued → running → succeeded` 这类转移顺序 |

另外三条规则需要看输入和约束的范围。

- **CHECK 对 NULL 放行。** `NULL` 表示这里没有已知的数值，`NULL >= 0` 的比较结果也是未知。CHECK 只拒绝结果明确为假的行，所以要同时拒绝未知库存，需要加上 `NOT NULL`。
- **CHECK 只检查这一行。** “同一班次至少一人值班”要查看多行，需用[能协调这些写入的事务规则](transactions-and-isolation.md#为什么稳定快照仍会破坏跨行规则？)。
- **UNIQUE 默认允许多行在相同位置上为 NULL。** 例如，在有可空列的另一个复合键中，两行 `(acct-17, NULL)` 不算重复。若 NULL 在业务上代表“这个账户的默认项”，可以用 `UNIQUE NULLS NOT DISTINCT` 把这两条默认项判成重复。本例的作用域键每列都是 `NOT NULL`。

## 键约束会自动建哪些索引？

- **主键和唯一约束自动建立唯一 B-tree (B 树) 索引。** 要按三列回查预留，可以直接用主键建出的索引。只给 `account_id` 时也能定位，因为索引先按账户排列，同一账户的键挨在一起。
- **外键的两端要分开看。** 写入预留时，数据库可以用父表的主键索引找到 SKU。删除 SKU 时要反过来检查哪些预留引用它。外键没有自动给子表的 `reservations.sku` 建索引，预留很多且常按 SKU 查询或删改库存键时，可以评估单独建 `reservations(sku)`。删除账户时，检查预留则可以用以 `account_id` 开头的主键索引。

## 约束何时检查，失败后事务里还剩什么？

本例的约束都没有声明 `DEFERRABLE`，所以每条写入语句完成时就要满足约束。能先插账户、再插预留时，立即检查更容易找到出错的语句。若两张表的非空外键互相引用，先插哪一边都可能失败。将有关外键声明为可延迟，并在事务中把检查设为延后，就能先插入两行，再在提交时一并检查。PostgreSQL 的 `CHECK` 和 `NOT NULL` 总是立即检查。

回到库存为 2 的例子。B 先把已提交的 1 临时扣到 0，随后插入预留时撞键。应用要知道这次扣减是否还能被提交，才能正确处理这笔事务。

| 数据库 | 一条语句违反约束后 | 应用要做什么 |
|---|---|---|
| PostgreSQL | 事务进入失败状态 | `ROLLBACK`，或回到报错前建立的 savepoint (保存点) |
| SQLite（默认 ABORT 策略） | 只撤销失败语句的更改，之前语句的更改还在事务里 | 需要全有或全无时，显式回滚整笔 |
| MySQL InnoDB（重复键） | 通常只回滚失败语句 | 同上，见 [InnoDB 支线](mysql-innodb-locks-and-logs.md#重复键错误后，事务里还剩什么？) |

上一章要求“零行或唯一冲突后整笔回滚”，原因就在这里：在后两种数据库里，失败语句之前的库存扣减仍在事务中，不显式回滚就可能被提交。唯一冲突怎样按约束名翻译成“重放、冲突或内部错误”，见[换到抽奖：两条唯一约束怎样分别裁决？](conditional-writes-and-idempotent-records.md#换到抽奖：两条唯一约束怎样分别裁决？)。

## 复合索引的列序怎样定？

调用方已获准查看 `acct-17` 的任务，现在要读最近的 20 个。幂等键索引可以找到这个账户的一段记录，但前 20 项按主体和幂等键排列，未必就是最近的 20 项。新建的读索引把同一账户的任务按时间排列，时间相同再按任务 ID 排列，代价是写入时多维护一个索引。

~~~sql
CREATE INDEX report_jobs_by_account_recent
    ON report_jobs (account_id, created_at DESC, job_id DESC);

SELECT job_id, status, created_at
FROM report_jobs
WHERE account_id = $1          -- $1 = acct-17
ORDER BY created_at DESC, job_id DESC
LIMIT 20;
~~~

B-tree 按复合键的字典序排列，先比 `account_id`，相同才比较后两列。query planner (查询计划器) 选用这个索引时，执行器先找 `acct-17` 的区间，再从该区间最新的一端取结果。

| 索引列 | 在查询里的作用 | 边界 |
|---|---|---|
| `account_id` | 等值条件直接定位这个账户的一段连续键区间 | 前导列等值条件最直接 |
| `created_at DESC` | 在账户区间内按时间从新到旧读出 | 匹配的索引可以省掉排序，但计划器仍会和“顺序扫描加排序”比成本 |
| `job_id DESC` | 同一时刻的任务有确定顺序 | 账户固定后，B-tree 反向扫描会把后两列的方向一起反转。所以全升序索引也能直接产生两列都降序的结果。要直接产生时间降序、ID 升序，就需要匹配的混合方向 |
| `status` | 输出里还需要任务状态 | 索引里没有这一列，执行器要用索引项找到表里的对应行。这一步叫回表 |

如果索引提供了查询所需的全部列，就称它为这个查询的 covering index (覆盖索引)。

> [!info] PostgreSQL 18 实例：B-tree skip scan
> 在 `(x, y)` 索引中，`y = 7700` 的记录按 `x` 分散在各处。若 `x` 只有少数取值，skip scan (跳跃扫描) 可以分别按 `(x, 7700)` 定位，跳过中间无关的索引页。每多一个 `x` 就可能多一次定位。若几乎所有索引页都要访问，计划器通常会选顺序扫描。常按 `y` 单独查询时，也可以为它建索引，代价是写入时要维护该索引。

本例把 `created_at` 存成 `TIMESTAMPTZ`，带时区的输入会统一换算成时间点，输出再按会话时区显示。这样排序比的是时间点。若直接存混合格式的本地时间字符串，字符串的先后未必对应真实时间。

同一套“完整排序键必须唯一”的要求，后面会用在键集分页的游标上，见[怎样无重复、无遗漏地分页读取一个还在变化的集合？](keyset-pagination-and-snapshots.md)。B-tree 为什么适合按页读取，见[数组、链表、树和哈希表各靠什么找到目标、维护顺序？](../computation/data-structures-by-access-pattern.md)。

## 索引什么时候值得？

- **`LIMIT` 让匹配的索引可以提前停。** 计划器选了上面的索引时，执行器收集到 20 条当前查询可见的结果就可以停止。索引里的某些项可能指向当前查询看不见的行版本，因此实际检查项数可能超过 20。行版本的可见性由[下一章的事务快照](transactions-and-isolation.md#快照从什么时候开始？)解释。
- **读取比例大时，顺序扫描可能更便宜。** 如果查询要读整表的很大一部分，顺序读表再排序常比沿索引逐条跳回表便宜。
- **每个索引都有持续成本。** 它占磁盘和缓存，插入任务或改动索引键时还要维护它。多加字段只有在能节省实际查询工作时才有收益。
- **用真实数据验证。** 在目标数据库上，用真实数据量和统计信息看 `EXPLAIN`。`EXPLAIN ANALYZE` 会真的执行语句，评估带写入的语句时它真会改数据。

## 计划器为什么有时不用已建的索引？

计划器按估算成本在路径间选方案。第一例只有两行，扫完再排的成本低。第二例要从 1,000 行里找属于一个客户的 10 行，用来观察索引带来的变化。两例保留了当时的本地计划输出和版本，结果用于比较访问路径。

> [!example]- 实例：两行表上已有匹配索引，仍选顺序扫描（本地 PostgreSQL 14.24）
> 在上面的 `report_jobs` 中只插入两行，并收集统计：
>
> ~~~sql
> INSERT INTO accounts VALUES ('acct-17');
> INSERT INTO report_jobs VALUES
>     ('job-a1', 'acct-17', 'user-17', 'key-1',
>      'fingerprint-1', 'queued', '2026-11-10 12:00:00+00'),
>     ('job-a2', 'acct-17', 'user-17', 'key-2',
>      'fingerprint-2', 'running', '2026-11-11 12:00:00+00');
> ANALYZE report_jobs;
>
> EXPLAIN (COSTS OFF)
> SELECT job_id, status, created_at
> FROM report_jobs
> WHERE account_id = 'acct-17'
> ORDER BY created_at DESC, job_id DESC
> LIMIT 20;
> ~~~
>
> 实际计划：
>
> ~~~text
> Limit
>   ->  Sort
>         Sort Key: created_at DESC, job_id DESC
>         ->  Seq Scan on report_jobs
>               Filter: (account_id = 'acct-17'::text)
> ~~~
>
> 匹配过滤和排序的索引已经存在，计划器估算后仍选了 `Seq Scan → Sort`。

> [!example]- 实例：1,000 个合成订单上建索引前后的计划（本地 SQLite 3.51.0）
> 这是一张独立的教学表，与 [SQL 空值章](sql-nulls-joins-and-aggregates.md)里的同名表结构不同。`customer_id = n % 100`，所以 `customer_id = 17` 恰好对应 10 行（`order_id` 为 17、117、……、917）。
>
> ~~~sql
> PRAGMA automatic_index = OFF;
> CREATE TABLE orders (
>     order_id INTEGER PRIMARY KEY,
>     customer_id INTEGER NOT NULL,
>     amount_cents INTEGER NOT NULL,
>     placed_at INTEGER NOT NULL
> );
> WITH RECURSIVE seq(n) AS (
>     VALUES(1)
>     UNION ALL
>     SELECT n + 1 FROM seq WHERE n < 1000
> )
> INSERT INTO orders SELECT n, n % 100, n * 25, n FROM seq;
>
> EXPLAIN QUERY PLAN
> SELECT order_id, amount_cents, placed_at
> FROM orders WHERE customer_id = 17 ORDER BY placed_at DESC;
> -- SCAN orders；USE TEMP B-TREE FOR ORDER BY
>
> CREATE INDEX orders_by_customer_and_time ON orders(customer_id, placed_at);
>
> EXPLAIN QUERY PLAN
> SELECT order_id, amount_cents, placed_at
> FROM orders WHERE customer_id = 17 ORDER BY placed_at DESC;
> -- SEARCH orders USING INDEX orders_by_customer_and_time (customer_id=?)
> ~~~
>
> 无索引时全表 `SCAN`，再用临时 B-tree 排序；建了 `(customer_id, placed_at)` 后，改为在 `customer_id = 17` 的区间里按索引 `SEARCH`，并反向读取以满足 `placed_at DESC`，临时排序消失。查询要取 `amount_cents`，索引不含该列，所以仍不是覆盖索引。`EXPLAIN QUERY PLAN` 的输出面向调试，格式可能随版本变化。

## 约束和索引之后，下一个问题

主键可以拒绝第二条同键记录，索引可以帮回查找到第一条。至于 B 的回查在某一刻能不能看见 A 的记录，还要知道 A 是否提交，以及 B 这次查询用的是哪份快照。[下一章](transactions-and-isolation.md)从这里接着讲事务。

> [!info]- 来源
> - **主键、唯一、外键与删除动作、CHECK 对 NULL 放行、CHECK 只看当前行、`NULLS NOT DISTINCT`、外键列不自动建索引**（“每类约束守住什么……”“键约束会自动建哪些索引？”）：[PostgreSQL 18, Constraints](https://www.postgresql.org/docs/18/ddl-constraints.html)，§5.5，核对于 2026-11-11。
> - **`TIMESTAMPTZ` 的输入换算、UTC 存储与按会话时区显示**（“复合索引的列序怎样定？”）：[PostgreSQL 18, Date/Time Types](https://www.postgresql.org/docs/18/datatype-datetime.html)，§8.5，核对于 2026-11-11。
> - **可延迟约束与立即检查**（“约束何时检查……”）：[PostgreSQL 18, SET CONSTRAINTS](https://www.postgresql.org/docs/18/sql-set-constraints.html)；**报错后的失败事务与 `ROLLBACK`/savepoint**：[Transactions](https://www.postgresql.org/docs/18/tutorial-transactions.html)，§3.4；[ROLLBACK](https://www.postgresql.org/docs/18/sql-rollback.html)，核对于 2026-11-11。
> - **SQLite 默认 ABORT 只撤销失败语句**（“约束何时检查……”）：[SQLite, The ON CONFLICT Clause](https://www.sqlite.org/lang_conflict.html)，核对于 2026-11-11。
> - **多列 B-tree 的前导列、非前导列条件与 skip scan**（“复合索引的列序怎样定？”）：[PostgreSQL 18, Multicolumn Indexes](https://www.postgresql.org/docs/18/indexes-multicolumn.html)，§11.3；**索引顺序、反向扫描与 `ORDER BY`/`LIMIT`**：[Indexes and ORDER BY](https://www.postgresql.org/docs/18/indexes-ordering.html)，§11.4，核对于 2026-11-11。
> - **覆盖索引包含对应查询所需的列，实际扫描仍要检查可见性**（“复合索引的列序怎样定？”“索引什么时候值得？”）：[PostgreSQL 18, Index-Only Scans and Covering Indexes](https://www.postgresql.org/docs/18/indexes-index-only-scans.html)，§11.9。
> - **索引维护成本、计划器取舍、`EXPLAIN` 与 `EXPLAIN ANALYZE` 会实际执行**（“索引什么时候值得？”）：[PostgreSQL 18, Indexes Introduction](https://www.postgresql.org/docs/18/indexes-intro.html)，§11.1；[EXPLAIN](https://www.postgresql.org/docs/18/sql-explain.html)，核对于 2026-11-11。
> - **SQLite 的 `SCAN`/`SEARCH` 输出与格式边界、多列索引同时筛选与排序**（SQLite 实例）：[EXPLAIN QUERY PLAN](https://www.sqlite.org/eqp.html)；[Query Planning](https://www.sqlite.org/queryplanner.html)，§§2.2、3.1，核对于 2026-11-11。
