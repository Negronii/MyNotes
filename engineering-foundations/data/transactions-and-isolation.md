# 事务能保证什么，并发事务各能看见什么？

在[库存案例](conditional-writes-and-idempotent-records.md)里，A 提交后，B 能在新的查询里读到 A 的预留。为什么必须等提交，为什么同一事务两次读也可能不同？本章以 PostgreSQL 18 为例，从库存扣减和预留记录怎样一起生效讲起，再看并发事务读到的数据能否支撑它的写入决策。

## ACID 各描述什么边界？

若两条 SQL 各自自动提交，库存扣减后、预留记录写入前出了错，就会少一件库存，也查不到对应的预留。

transaction (事务) 把多条语句放进同一次提交或回滚。ACID 的四个字母分别对应以下四种保证。

- **atomicity (原子性)**：同一事务里的写入一起提交，或一起被回滚撤销。库存扣减和预留记录要么都在，要么都不在。
- **consistency (一致性)**：事务应把一个合法状态变成另一个合法状态。库存非负由 `CHECK` 检查，扣减要与预留一起提交则由应用划定事务范围。
- **isolation (隔离性)**：并发事务按隔离级别观察或等待彼此的写入。级别不同，看到的东西不同，下文逐级说明。
- **durability (持久性)**：成功提交能扛住配置与存储所承诺范围内的故障。异步提交或不兑现刷盘的存储会缩小这个范围，见[下一章](write-ahead-logging-and-recovery.md)。

## 一笔事务失败后，该回滚、重试还是回查？

如果数据库给出明确错误，先判断这笔写入是否需要重新做决策。如果只等不到 `COMMIT` 的答复，第一件事是查清原操作的去向。

| 观察到的情况 | 典型信号 | 处置 |
|---|---|---|
| 约束检查失败 | 唯一冲突、外键违规、CHECK 失败 | 本例整笔 `ROLLBACK`，再按约束错误解释结果 |
| serialization failure (序列化失败) | 数据库返回 SQLSTATE `40001` | 从事务**开头**重试，重新读取并作决策 |
| 提交结果未知 | 发出 `COMMIT` 后连接断开或响应丢失 | 保留**原幂等键和原指纹**回查，或以原键沿条件更新与唯一约束路径重试 |

库存里撞作用域键后，要[撤销本次扣减，再查胜出的记录](conditional-writes-and-idempotent-records.md#零行或唯一冲突之后怎样下结论？)。外键错误则要查写入所引用的行。SQLSTATE 是驱动可读取的数据库错误代码。

收到 `40001` 时，原本用来决策的读取已经不能支撑这次提交。整笔重试才会重新执行这些读取，只重发最后一条写入还沿用旧决策。下文会看到库存和排班里的两种触发路径。

提交没有答复时，同键同指纹的记录能确认成功。回查为空还可能是原事务没结束，保留原键才能让后续重试受到同一条唯一约束裁决。请求何时重放、何时继续回查，见[写请求超时后，怎样查清结果并安全重试？](../services/deadlines-retries-and-unknown-outcomes.md)。

## 各隔离级别挡住哪些并发现象？

用 B 的读取来理解这四种现象。前三种问 B 会看到什么，最后一种问一组成功提交的事务合起来做了什么。

- dirty read (脏读)：A 还没提交，B 就读到了 A 刚写的库存 0。
- non-repeatable read (不可重复读)：B 在同一事务里读同一件商品，先读到 1，等 A 提交后再读时看到 0。
- phantom read (幻读)：B 用同一条件重查预留列表，A 在两次查询之间提交，第二次列表多出一条。
- serialization anomaly (序列化异常)：一组都成功提交的事务，其结果无法用任何一种逐个串行执行的顺序解释。

SQL 标准规定每个级别**至少**要防住什么，实现可以更强。PostgreSQL 18 的对照如下：

| 级别 | 脏读 | 不可重复读 | 幻读 | 序列化异常 |
|---|---|---|---|---|
| Read Uncommitted (读未提交) | 不发生（行为同 Read Committed） | 可能 | 可能 | 可能 |
| Read Committed (读已提交)，默认 | 不发生 | 可能 | 可能 | 可能 |
| Repeatable Read (可重复读) | 不发生 | 不发生 | 不发生（标准允许） | 可能 |
| Serializable (可串行化) | 不发生 | 不发生 | 不发生 | 不发生 |

## 快照从什么时候开始？

报表查询需要在读到一半时仍能解释自己看到的数据。若用共享读锁一直守住这些行，更新也要一直等。PostgreSQL 用 multi-version concurrency control (多版本并发控制，MVCC) 保留同一行的多个版本：旧快照仍可读原来的版本，普通 `SELECT` 和更新可以各自推进。同一事务也始终能看到自己的先前修改。下面两档区别在于普通查询什么时候重新选一份快照。

- **Read Committed：每条语句一个新快照。** 普通 `SELECT` 可以看到这条语句开始前其他事务已提交的数据。条件写还有一个特殊行为：[等到同行上的更新者完成后，会在新行版本上重检条件](conditional-writes-and-idempotent-records.md#条件%20UPDATE%20怎样让并发请求排队？)。因此库存案例里的 B 返回零行。
- **Repeatable Read：整笔事务一个快照。** 快照始于事务的第一条非事务控制语句，例如第一个 `SELECT`，`BEGIN` 本身不取得快照。若 B 要更新的行在这份快照取得后已经被 A 修改并提交，B 会收到 `40001`。Serializable 在同样的快照机制上进一步检查事务之间的读写关系，后面用排班例子说明。

把库存时序换成 Repeatable Read，并让 B 在 A 提交之前取得快照。B 的 `UPDATE` 等到 A 提交后报 `40001`。B 按原键从头重试，此时预查就能读到 A 的记录。若直接走扣减路径，新的事务看到库存为 0，仍可在扣减零行后回查到它。

隔离级别的名字不说明实现。MySQL InnoDB 也有 Repeatable Read，但它的普通读用首次一致性读的快照，`UPDATE` 却读最新版本，同一时序里 B 得到的是“影响 0 行”而不是 `40001`，见 [InnoDB 支线](mysql-innodb-locks-and-logs.md)。

> [!info] MVCC 不等于“读写都不用等”
> B 更新 A 正在改的库存行时照样要等。若要让多步决策期间的当前库存值保持不变，可显式锁住该行。保留旧版本会占用空间，长时间持有快照也会推迟 `VACUUM` 清理这些版本。

## 为什么稳定快照仍会破坏跨行规则？

要判断还能否再扣一件 `SKU-7`，查一行就够了。判断另一项业务规则时，可能要根据多行状态来决定是否允许写入。即使每笔事务都读到稳定的快照，这种决定也可能相互冲突，造成 write skew (写偏差)。

排班表里医生甲、乙各一行，最初都在岗。甲、乙分别申请退出同一班次，只有退出后还有同事值班，系统才应批准。串行处理时，第一笔读到 2 人，可以让一人退出。第二笔只能读到 1 人，应该拒绝。并发时，两笔事务却可以各自对着同一份旧状态作决定。

~~~mermaid
sequenceDiagram
    participant T1
    participant DB as 排班表（甲、乙各一行）
    participant T2
    Note over T1,T2: 两笔都是 Repeatable Read，快照里甲、乙都在岗
    T1->>DB: 查在岗人数
    DB-->>T1: 2 人
    T2->>DB: 查在岗人数
    DB-->>T2: 2 人（同样的快照内容）
    T1->>DB: 2 人，允许甲退出（只改甲行）
    T2->>DB: 2 人，允许乙退出（只改乙行）
    T1->>DB: COMMIT
    DB-->>T1: 成功
    T2->>DB: COMMIT
    DB-->>T2: 成功：两笔改的是不同行，没有写写冲突
    Note over DB: 结果：没人值班
~~~

甲、乙改的是不同行，各自看到的 2 在自己的快照里也一直成立，所以两笔都能提交。`CHECK` 只能检查单行。要守住“至少一人”这条跨行规则，可以让两笔退出争同一行，或让数据库在发现这组决定无法串行解释时中止一笔。

**修法一：把规则物化成一行，再用条件写守住。** 给这个班次加一行值班人数，初值为 2。每次退出先申请扣减，只有医生行也确实从在岗变成离岗，才和计数一起提交。这样重复退出或改医生行失败时，临时扣减也要撤销。

~~~sql
UPDATE shift_coverage
SET on_call = on_call - 1
WHERE shift_id = $1 AND on_call > 1;
-- $1 = 已初始化的班次 ID。恰好一行才继续更新医生行。
~~~

跨行规则由此变成单行上的条件，两个并发事务在这一行上排队：

~~~mermaid
sequenceDiagram
    participant T1
    participant DB as shift_coverage 计数行
    participant T2
    Note over T1,T2: 修法一，Read Committed：先条件扣减计数行
    T1->>DB: UPDATE ... SET on_call = on_call - 1 WHERE on_call > 1
    DB-->>T1: 1 行（2 → 1），T1 持有行锁
    T2->>DB: 同一条 UPDATE
    Note over DB: T2 在计数行上等待
    T1->>DB: 甲退出（更新甲行），COMMIT
    DB-->>T2: 在新版本 on_call = 1 上重检条件：0 行
    Note over T2: 拒绝乙退出
~~~

**修法二：Read Committed 下所有写方先锁同一控制行，再用下一条语句检查。** 若希望直接数在岗的医生，可以把已有的班次行当作排队入口。两笔事务先争这把锁，拿到以后才发**下一条** `SELECT` 数人数。

~~~mermaid
sequenceDiagram
    participant T1
    participant DB as 班次控制行与排班表
    participant T2
    Note over T1,T2: 修法二，Read Committed：所有写方先锁同一控制行
    T1->>DB: SELECT 班次行 FOR UPDATE
    DB-->>T1: 取得锁
    T2->>DB: SELECT 班次行 FOR UPDATE
    Note over DB: T2 在锁上等待
    T1->>DB: 查在岗人数（2），甲退出，COMMIT
    DB-->>T2: 取得锁
    T2->>DB: 下一条 SELECT 取新快照，查在岗人数
    DB-->>T2: 只剩乙 1 人
    Note over T2: 拒绝乙退出
~~~

拿到锁后才查人数，保证 T2 的查询用到 T1 提交后的新快照。若先查再等锁，刚读到的 2 人可能已经过时。Repeatable Read 下，等完再查仍沿用旧快照。每条可能改变在岗人数的写入路径都要先锁同一行。

前两种做法都让同一班次的写方在一行上排队。班次天然有控制行时，这个约定容易核对。若规则涉及多个重叠的查询范围，就难以为每条写入选出该锁哪一行，用一把更大的锁又会挡住互不冲突的修改。

**修法三：所有维护这条规则的事务都用 Serializable。** PostgreSQL 的 serializable snapshot isolation (可串行化快照隔离，SSI) 沿用 Repeatable Read 的快照，并追踪事务读取的结果随后被谁修改。甲依赖乙还在岗才决定退出，乙也依赖甲还在岗。任一事务放到第二个串行执行，都只会读到一人在岗，所以数据库会让其中一笔以 `40001` 失败。追踪和重试都有成本，保守判定也可能中止原本可以串行解释的事务。下图选取 T2 在提交时失败的一种时序。

~~~mermaid
sequenceDiagram
    participant T1
    participant DB as 排班表
    participant T2
    Note over T1,T2: 修法三：所有维护这条规则的事务都用 Serializable
    T1->>DB: 查在岗人数（2），更新甲为离岗
    T2->>DB: 查在岗人数（2），更新乙为离岗
    T1->>DB: COMMIT
    DB-->>T1: 成功
    T2->>DB: COMMIT
    DB-->>T2: 40001：这组事务无法串行解释
    Note over T2: 从头重试整笔事务
    T2->>DB: 新事务：查在岗人数
    DB-->>T2: 只剩乙 1 人
    Note over T2: 拒绝乙退出
~~~

保护只在参与的事务都运行 Serializable 时成立；只重试最后一条 `UPDATE` 会沿用旧决策，仍然错。

| 修法 | 适用 | 代价 |
|---|---|---|
| 物化为单行计数 + 条件写 | 规则能归结为一个数 | 多维护一行，所有写方都要同时更新它 |
| 先锁控制行（Read Committed） | 规则复杂但有自然的“控制行” | 写入在控制行上串行化；每条写路径都要遵守 |
| 全部 Serializable + 整笔重试 | 规则难以物化，写方都可控 | 要处理 `40001` 重试，冲突多时吞吐下降 |

## 事务管不到哪些副作用？

同库事务能一起提交库存和预留。若还要通知其他服务，就要另外处理两者之间的故障窗口。

- **执行无法撤销的远端操作**，例如调用支付。回滚撤不回远端的扣款，提交结果未知时也不知道远端做了没有。
- **直接发布消息。** 先发后提交，消息可能指向一笔后来回滚的记录；先提交后发，进程可能在两步之间崩溃，消息永远没发。

可以用 [transactional outbox (事务发件箱)](../services/durable-job-acceptance-and-outbox.md) 让待发消息与业务修改一起提交，再交给后台投递。远端操作怎样去重和对账，见[写请求超时后，怎样查清结果并安全重试？](../services/deadlines-retries-and-unknown-outcomes.md)。

事务里也不要等长时间的网络调用。事务持有的行锁和连接会在这段时间里一直被占着，其他请求排队，连接池也会被耗尽，见[ORM 会话怎样借用连接，连接池为什么会耗尽？](orm-sessions-and-connection-pools.md)。

## 提交确认之后还剩什么问题？

A 提交后，B 可以在新查询里看到库存扣减和预留记录。对应的数据页却可能还没写回。若数据库刚确认 `COMMIT` 就崩溃，[下一章](write-ahead-logging-and-recovery.md)解释怎样找回这两项修改。

> [!info]- 来源
> - **隔离现象的定义、标准与 PostgreSQL 18 级别对照（Read Uncommitted 等同 Read Committed、Repeatable Read 不发生幻读）、Read Committed 每语句快照与等锁后重检、Repeatable Read 快照起点与 `40001`、Serializable 检测与整笔重试**（“各隔离级别……”“快照从什么时候开始？”“为什么稳定快照……”）：[PostgreSQL 18, Transaction Isolation](https://www.postgresql.org/docs/18/transaction-iso.html)，§13.2、Table 13.1，核对于 2026-11-12。
> - **`COMMIT` 使改动对其他会话可见并按持久策略保留**（“ACID 各描述什么边界？”）：[PostgreSQL 18, COMMIT](https://www.postgresql.org/docs/18/sql-commit.html)；**报错后事务失败、须回滚**：[Transactions](https://www.postgresql.org/docs/18/tutorial-transactions.html)，§3.4，核对于 2026-11-12。
> - **MVCC 快照可见性与 VACUUM 清理旧版本**（MVCC 说明）：[PostgreSQL 18, Introduction to MVCC](https://www.postgresql.org/docs/18/mvcc-intro.html)，§13.1；[Routine Vacuuming](https://www.postgresql.org/docs/18/routine-vacuuming.html)，§24.1.2，核对于 2026-11-12。
> - **持锁读的等待、SSI 保留快照并追踪读写依赖、保守中止**（MVCC 与写偏差）：[PostgreSQL 18, Explicit Locking](https://www.postgresql.org/docs/18/explicit-locking.html#LOCKING-ROWS) §13.3.2；[Ports 与 Grittner, Serializable Snapshot Isolation in PostgreSQL](https://drkp.net/papers/ssi-vldb12.pdf)，PVLDB 2012，§2–§4。排班时序用于说明正确性，吞吐取决于争用和重试。
> - **InnoDB 同名级别的快照读与锁定读**（“快照从什么时候开始？”的对照）：[MySQL 8.4, Transaction Isolation Levels](https://dev.mysql.com/doc/refman/8.4/en/innodb-transaction-isolation-levels.html)，§17.7.2.1，核对于 2026-11-12。
