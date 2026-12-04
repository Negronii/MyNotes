# InnoDB 怎样用索引记录、旧版本和日志处理同一笔库存事务？

本支线把同一笔库存事务搬到 MySQL 8.4 LTS 的 InnoDB。先跟 B 找到库存行，看为什么普通查询仍返回 1、条件扣减却看到 0。再用找到这行的索引路径解释锁会挡住哪些写入。最后回到 A 的提交，观察开启 binlog 后多了哪一项恢复判断。

> [!info] 示例配置
> MySQL 8.4 默认用 Repeatable Read (可重复读)，下文仍显式设定。单条独立语句以 `autocommit=1` 执行，需要跨语句持锁时显式开启事务。

## 案例：同一笔预留搬到 InnoDB

沿用主线三的案例。`SKU-7` 只剩一件，`reserve-demo-208` 的预留还没写入。请求 A 为 `acct-17` 和 `user-17` 发起首次尝试，B 带同一个键和 `fingerprint-A` 并发重放。两笔尝试扣的是同一行库存。

为了把两个版本都读出来，让 B 在 A 扣减前先开事务，用普通 `SELECT` 读库存，得到 1。这一步固定了 B 的读快照。A 接着提交扣减，B 再查库存并尝试更新。这个顺序能直接观察同一事务的读和写各用哪个值。

> [!example]- 示例表结构和初始数据
> ~~~sql
> CREATE TABLE inventory (
>     sku_id INT NOT NULL PRIMARY KEY,
>     warehouse_id VARCHAR(16) NOT NULL,
>     available INT NOT NULL CHECK (available >= 0),
>     note VARCHAR(64) NOT NULL
> ) ENGINE = InnoDB;
>
> CREATE INDEX inventory_by_warehouse_stock
>     ON inventory (warehouse_id, available);
>
> CREATE TABLE reservations (
>     account_id VARCHAR(32) NOT NULL,
>     principal_id VARCHAR(32) NOT NULL,
>     idempotency_key VARCHAR(64) NOT NULL,
>     request_fingerprint CHAR(64) NOT NULL,
>     sku_id INT NOT NULL,
>     status VARCHAR(16) NOT NULL,
>     PRIMARY KEY (account_id, principal_id, idempotency_key),
>     FOREIGN KEY (sku_id) REFERENCES inventory(sku_id)
> ) ENGINE = InnoDB;
>
> INSERT INTO inventory VALUES
>     (5,  'W-2', 2, 'point-query neighbor'),
>     (7,  'W-1', 1, 'last unit'),
>     (9,  'W-2', 2, 'point-query neighbor'),
>     (10, 'W-1', 5, 'range example'),
>     (11, 'W-1', 4, 'range example'),
>     (13, 'W-2', 2, 'range example'),
>     (20, 'W-2', 1, 'range example');
> ~~~
>
> `fingerprint-A` 只是符号标签；实际指纹应是规范化业务参数的稳定摘要。

## 一次读取先走哪棵索引？

在 PostgreSQL 版库存表里，主键 `sku = 'SKU-7'` 的索引能定位库存行。要读索引里没有的 `available`，还得回表。这里用整数 `sku_id = 7` 表示同一件商品。InnoDB 把整行组织在主键索引里，查主键就能拿到整行。

- InnoDB 的主键组织为 clustered index (聚簇索引)：叶记录保存整行。
- 每个 secondary index (二级索引) 的叶项保存二级键列和该行的主键。查询若还要非索引列，就拿叶项里的主键回聚簇索引取行。

主键越长，携带这个主键的二级索引越占空间。本例用短整数键。下图上方按主键找一行，下方按仓库和库存量找一组候选项。

![InnoDB 主键点查与二级索引的候选访问路径](resources/d4-innodb-index-path.svg)

*二级索引只有在字段齐全、且不必回聚簇索引检查版本可见性时，才能直接给出结果。*

`WHERE sku_id = 7` 是完整主键点查，直接找到聚簇索引里的整行。按仓库筛库存时，`WHERE warehouse_id = 'W-1' AND available >= 1` 可能走 `(warehouse_id, available)` 二级索引；若只取 `sku_id, available`，这些列都在二级项里，字段层面可以覆盖。

如果结果还要 `note`，二级索引项里没有这个字段，要回到聚簇索引取。图里另一条需要回去的路径是检查这行的版本。下一节会用 B 的旧快照走一遍。排查时可以用 `EXPLAIN` 确认查询实际走的是哪条索引。

## 普通读为什么还能看见已被扣走的库存？

InnoDB 的 consistent read (一致性读) 用 read view (读视图) 决定能看见哪些版本：

- `REPEATABLE READ` 下，同一事务的普通 `SELECT` 使用**第一次一致性读**建立的快照。Read Committed (读已提交) 下每次一致性读都取新快照。
- 别的事务之后改了行，undo log (回滚日志) 保留着重建旧版本所需的信息，普通读据此仍返回旧值。普通读也看得见本事务自己之前的修改。
- 普通 `SELECT` 不锁被读的行，别的事务照样可以更新。

决定还能不能扣库存时，必须面对行现在的值。本例的 `SELECT ... FOR UPDATE` 是 current read (当前读)，取得当前版本并持有排他锁。`UPDATE` 也在当前版本上判定是否还能扣。下面的 SQL 按两条连接的执行顺序排列。`FOR UPDATE` 用来单独观察当前值，直接执行条件 `UPDATE` 也会用当前版本判定条件。

~~~sql
-- 会话 B（同一请求的重放）：先建立一致性读视图
SET SESSION TRANSACTION ISOLATION LEVEL REPEATABLE READ;
START TRANSACTION;
SELECT available FROM inventory WHERE sku_id = 7;
-- 1；这是 B 之后所有普通 SELECT 的快照时点

-- 会话 A（首次尝试）：条件扣减并保存操作记录
SET SESSION TRANSACTION ISOLATION LEVEL REPEATABLE READ;
START TRANSACTION;
UPDATE inventory SET available = available - 1
WHERE sku_id = 7 AND available > 0;
-- 影响 1 行，应用才继续 INSERT；影响 0 行则 ROLLBACK
INSERT INTO reservations
    (account_id, principal_id, idempotency_key, request_fingerprint, sku_id, status)
VALUES ('acct-17', 'user-17', 'reserve-demo-208', 'fingerprint-A', 7, 'reserved');
COMMIT;

-- 会话 B 继续原事务
SELECT available FROM inventory WHERE sku_id = 7;
-- 普通一致性读：沿旧读视图，仍是 1
SELECT available FROM inventory WHERE sku_id = 7 FOR UPDATE;
-- 当前读：最新值是 0，并锁住这条索引记录
UPDATE inventory SET available = available - 1
WHERE sku_id = 7 AND available > 0;
-- 影响 0 行：不能按快照里的 1 再扣一次，也不插入记录
ROLLBACK;

-- B 回滚后，用新事务按作用域键回查
START TRANSACTION;
SELECT request_fingerprint, sku_id, status
FROM reservations
WHERE account_id = 'acct-17' AND principal_id = 'user-17'
  AND idempotency_key = 'reserve-demo-208';
COMMIT;
-- 读到 A 的同指纹记录，返回它的当前状态
~~~

![B 的旧快照读、当前锁定读和条件更新分别看到的值](resources/d4-innodb-snapshot-current-read.svg)

*普通读沿旧快照返回 1；`FOR UPDATE` 和 `UPDATE` 检查 A 提交后的当前值 0。*

B 的 `UPDATE` 影响 0 行后，先回滚再查是为了换掉旧快照。新查询能看到 A 已提交的预留，按[原操作的幂等契约](conditional-writes-and-idempotent-records.md#零行或唯一冲突之后怎样下结论？)返回 A 的结果。

若 B 用仓库二级索引查同一份旧快照，也可能需要 undo。A 把 `SKU-7` 从 1 改成 0 时，旧索引项 `(W-1, 1, 7)` 被标记删除。要知道这次删除对 B 是否可见，InnoDB 按主键回到聚簇记录，再用 undo 找回 B 可见的库存 1。只要有快照仍需要这个旧值，相关的 update undo 就不能清理。

若 A 尚未提交时 B 就执行 `FOR UPDATE`，B 会等 A 结束：在本例没有其他写入的前提下，A 提交则 B 看到 0，A 回滚则看到 1。

与 PostgreSQL 对照：同样叫 Repeatable Read，PostgreSQL 里 B 的 `UPDATE` 会因为这行在它的快照之后被并发修改而以 `40001` 失败，要整笔重试；InnoDB 的 `UPDATE` 直接读当前版本，结果是影响 0 行。两条路径最后都走到回查，但应用要处理的信号不同，见[快照从什么时候开始？](transactions-and-isolation.md#快照从什么时候开始？)。另外，通常不要在 `REPEATABLE READ` 的同一事务里随意混用快照读和锁定读；这里混用只是为了展示两条读取路径为什么得出不同的值。

## 重复键错误后，事务里还剩什么？

回到[初始库存为 2 的变体](conditional-writes-and-idempotent-records.md#库存还有余量时，谁挡住重复的同一操作？)。A 先提交，库存剩 1。B 临时扣到 0，随后向同一作用域键插入时撞键。按[约束报错后的事务规则](constraints-and-indexes.md#约束何时检查，失败后事务里还剩什么？)，InnoDB 的这次重复键错误只撤销失败的插入，之前的扣减仍留在未结束的事务里。

应用显式 `ROLLBACK` 才会撤销 B 的临时扣减，保住已提交的库存 1，随后才能用新事务回查 A 的结果。

## 唯一命中和范围扫描为什么锁的范围不同？

上面的 `FOR UPDATE` 和 `UPDATE` 都要加锁。InnoDB 的行锁实际落在**索引记录**上，所以锁住多大范围，取决于语句走哪棵索引、是点查还是范围扫描：

- 完整唯一索引的等值条件只命中一条已存在的记录时，通常只锁这条索引记录，不锁它前面的间隙。
- 排他搜索经由二级索引完成时，InnoDB 还会锁对应的聚簇索引记录。
- 复合唯一索引只给了部分键列，就不是完整唯一命中，可能要扫描并锁住一段索引范围。

如果事务要根据 `BETWEEN 10 AND 20` 里的现有行作决定，只锁 10、11、13、20 四行，另一个事务仍能插入 15。锁全表能挡住它，但也会阻塞无关的写入。InnoDB 的 Repeatable Read 锁定读可用 next-key lock (临键锁)。它由记录锁及记录之前的 gap lock (间隙锁) 组成，在扫描的索引范围内挡住新插入。

下面用同一批 SKU 另起两个实验。先单独锁记录 7，观察它两侧的间隙。再由 A 锁住 10 到 20 的范围，由 B 尝试插入 15。

~~~sql
-- 示例一：完整主键点查，只锁 sku_id = 7 这条记录
SET SESSION TRANSACTION ISOLATION LEVEL REPEATABLE READ;
START TRANSACTION;
SELECT available FROM inventory WHERE sku_id = 7 FOR UPDATE;
ROLLBACK;

-- 示例二：主键范围扫描
-- 会话 A
SET SESSION TRANSACTION ISOLATION LEVEL REPEATABLE READ;
START TRANSACTION;
SELECT sku_id FROM inventory FORCE INDEX (PRIMARY)
WHERE sku_id BETWEEN 10 AND 20
FOR UPDATE;
-- 命中 10、11、13、20；A 暂不结束事务

-- 会话 B（autocommit=1 的单条 INSERT）
INSERT INTO inventory VALUES (15, 'W-1', 2, 'insert in protected gap');
-- 等待：15 落在被锁住的间隙里

-- 会话 A
COMMIT;
-- A 释放范围锁后，B 的 INSERT 才继续并提交
~~~

![完整唯一点查的记录锁与范围扫描的 next-key 锁](resources/d4-innodb-lock-interval.svg)

*点查只锁记录 7，6 和 8 仍可插入；范围扫描在记录 20 上的 next-key 锁覆盖 (13, 20]，插入 15 要等待。*

在第二个实验中，20 的前一条索引记录是 13。记录 20 上的 next-key lock 覆盖 `(13, 20]`，包含端点 20 和两条记录之间的空位。15 正好落在这个间隙，B 要等 A 结束才能插入。

`READ COMMITTED` 下的搜索和扫描通常不用间隙锁，但外键检查和重复键检查仍可能用。具体锁范围取决于实际扫描的索引、谓词和计划；遇到锁等待，先用 `EXPLAIN` 确认访问路径，再看 InnoDB 的锁信息。

## 崩溃时 redo 和 undo 各做什么？

假设 A 已改了库存和预留，数据库在提交途中崩溃。和 [WAL 一章](write-ahead-logging-and-recovery.md#崩溃后，恢复怎样决定哪些修改可见？)一样，先要恢复页面变化，再决定事务是提交还是撤销。InnoDB 在这两步分别用到两种日志。

- **redo log (重做日志)** 记录页面修改，用于把尚未写回表空间的变更前滚。它也可能记录了后来被判为未提交的事务的修改。
- **undo log** 一方面供一致性读重建旧版本，另一方面用于撤销未完成的事务。

因此，“redo 重放过页面变化”不等于“这笔业务事务已经提交”。这与[主线 WAL 章](write-ahead-logging-and-recovery.md)的结论相同；不同的是，PostgreSQL 靠提交状态让未提交版本不可见，InnoDB 则用 undo 把未完成事务撤回去。

## binlog 与 InnoDB 怎样对同一笔提交达成一致？

关闭 binary log (二进制日志，binlog) 时，引擎自己的日志就能决定本地提交的去留。可是复制和时间点恢复需要 binlog 也记下同一笔事务。若先完成 InnoDB 提交再单独写 binlog，中途崩溃后，主库保留了 A 的预留，从库却没有这笔写入。反过来，先让 binlog 记录一笔已完成事务，万一引擎随后回滚，从库就会重放一笔主库没有的预留。

MySQL 用内部 XA two-phase commit (两阶段提交) 协调这两个结果。引擎先把事务做到可以接着提交、也可以撤销的 prepared (已准备) 状态。此后，binlog 里留存的完整事务及其 transaction identifier (事务标识，XID) 提供决定依据。XID 供 MySQL 恢复时核对事务，API 仍用 `reserve-demo-208` 查业务结果。

图中 binlog 已启用，两套日志都按[下面的配置](#恢复结论在什么配置下可信？)可靠刷盘。顺着箭头看 A 在崩溃前可能留下哪一步证据。

![库存更新、prepare、redo 持久化、binlog 同步与 InnoDB 提交的五步顺序](resources/d4-mysql-binlog-crash-recovery.svg)

*prepare 只进日志缓冲；组提交先持久化 redo，再写并同步 binlog 与 XID，最后引擎提交。*

1. 更新库存、插入预留记录，产生相应的 redo 与 undo。
2. InnoDB `PREPARE`：准备记录追加到 redo 日志缓冲。这一步本身还不表示已持久化。
3. 组提交的刷新阶段先持久化 prepare 记录及此前的 redo。
4. 把完整的事务和 XID 写入 binlog 并同步到磁盘。到这里，完整有效的提交证据已经持久。
5. InnoDB 完成提交。

图中只追踪 A。同组的多笔事务可以共用一次日志刷盘。第 3 步结束后若立刻崩溃，引擎可以找回已准备的事务，但还缺持久的 binlog 决定。第 4 步结束后即使来不及完成第 5 步，恢复也已经有了把它提交的依据。

恢复时，redo 先恢复页面和可恢复的事务状态，再以 binlog 里是否有完整、有效、持久的 XID 作决定。从独立初态 `available = 1`、无 `reserve-demo-208` 记录出发，并假定只有 A 修改这件库存：

![崩溃后按是否存在完整有效的持久 XID 完成提交或回滚](resources/d4-mysql-crash-decision.svg)

*有完整有效的持久 XID 就完成提交；没有就用 undo 回滚，库存与预留记录始终一起保留或一起消失。*

| 崩溃时可恢复的提交证据 | 恢复路径 | 恢复后的业务状态 |
|---|---|---|
| binlog 里已有完整、持久、可恢复的事务和 XID（客户端可能没收到响应） | redo 恢复页面修改；事务仍处于 prepared 时，MySQL 通知 InnoDB 完成提交；已完成的提交保持不变 | `available = 0`，预留记录存在；重放查询可确认结果 |
| 没有完整有效的持久 XID，包括第 4 步途中崩溃、未留下有效 XID 的情形 | redo 可先重放页面修改；未提交事务用 undo 回滚；不在有效 XID 集合中的 prepared 事务也回滚 | `available = 1`，没有该预留记录 |

## 恢复结论在什么配置下可信？

要用上表判断掉电后能恢复到哪一步，必须知道两个日志各在什么时刻可靠刷盘。

- `innodb_flush_log_at_trx_commit = 1` 让提交路径持久化 redo。
- `sync_binlog = 1` 让每个提交组在完成提交前把 binlog 同步到磁盘。
- 文件系统、控制器和设备都要如实兑现刷盘。

恢复后的几个运行细节：

- MySQL 可以在 redo 应用完后就接受新连接，未完成事务的回滚可能在后台继续，期间新事务仍可能在这些行上遇到锁等待。
- 时间点恢复仍需要一份合适的备份和其后连续的 binlog；redo 和 undo 不能代替备份。
- 这套 XID 协调是 MySQL 的具体实现，不能因为同样使用预写日志，就把它当成 PostgreSQL 或课程里 ARIES 的同一算法。

## 哪些结论在 InnoDB 上变了，哪些没变？

同一笔预留在两个引擎里都要守住条件扣减、记录唯一和一起提交。排查时，要用各自的索引路径、事务错误和提交日志解释观察到的结果。主线接下来转向应用中的读取，先看[一张客户订单汇总表是怎样算出来的](sql-nulls-joins-and-aggregates.md)。

> [!info]- 来源
> - **版本基线**（版本说明）：MySQL 8.4 LTS 手册与 9.7 手册交叉核对；[Changes in MySQL 9.7.0 (2026-04-21)](https://dev.mysql.com/doc/relnotes/mysql/9.7/en/news-9-7-0.html)；[MySQL 26.10.0 Release Notes](https://dev.mysql.com/doc/relnotes/mysql/26.10/en/news-26-10-0.html)，版本状态核对于 2026-11-16。
> - **聚簇索引存整行、二级索引叶项含二级键与主键**（“一次读取先走哪棵索引？”）：[MySQL 8.4, Clustered and Secondary Indexes](https://dev.mysql.com/doc/refman/8.4/en/innodb-index-types.html)，§17.6.2.1；**二级项删除标记或页内较新更新时回聚簇核对可见性，覆盖索引只说明字段齐全**：[InnoDB Multi-Versioning](https://dev.mysql.com/doc/refman/8.4/en/innodb-multi-versioning.html)，§17.3，核对于 2026-11-12。
> - **堆表与单独索引、InnoDB 主键长度与幻行**（“一次读取先走哪棵索引？”“唯一命中和范围扫描……”）：[PostgreSQL 18, Index-Only Scans](https://www.postgresql.org/docs/18/indexes-index-only-scans.html)，§11.9；[MySQL 8.4, Clustered and Secondary Indexes](https://docs.oracle.com/cd/E17952_01/mysql-8.4-en/innodb-index-types.html)，§17.6.2.1；[Phantom Rows](https://docs.oracle.com/cd/E17952_01/mysql-8.4-en/innodb-next-key-locking.html)，§17.7.4。
> - **`CHECK (available >= 0)` 的约束语义**（示例表）：[MySQL 8.4, CHECK Constraints](https://dev.mysql.com/doc/refman/8.4/en/create-table-check-constraints.html)，§15.1.20.6。
> - **REPEATABLE READ 用首次一致性读的快照、READ COMMITTED 每次新快照、普通读与 DML/锁定读看到不同状态**（“普通读为什么还能看见……”）：[MySQL 8.4, Consistent Nonlocking Reads](https://dev.mysql.com/doc/refman/8.4/en/innodb-consistent-read.html)，§17.7.2.3；[Transaction Isolation Levels](https://dev.mysql.com/doc/refman/8.4/en/innodb-transaction-isolation-levels.html)，§17.7.2.1（9.7 同节交叉核对）；**`FOR UPDATE` 读最新可用记录并持锁到事务结束**：[Locking Reads](https://dev.mysql.com/doc/refman/8.4/en/innodb-locking-reads.html)，§17.7.2.4；**undo 支持旧版本重建**：[Undo Logs](https://dev.mysql.com/doc/refman/8.4/en/innodb-undo-logs.html)，§17.6.6，核对于 2026-11-12。
> - **PostgreSQL 同名级别的不同行为**（对照）：[PostgreSQL 18, Transaction Isolation](https://www.postgresql.org/docs/18/transaction-iso.html)，§13.2.2。
> - **重复键错误通常只回滚失败语句**（“重复键错误后……”）：[MySQL 8.4, InnoDB Error Handling](https://dev.mysql.com/doc/refman/8.4/en/innodb-error-handling.html)，§17.20.5，核对于 2026-11-12。
> - **记录锁、间隙锁、next-key 锁，完整唯一命中与范围扫描，READ COMMITTED 的例外**（“唯一命中和范围扫描……”）：[MySQL 8.4, InnoDB Locking](https://dev.mysql.com/doc/refman/8.4/en/innodb-locking.html)，§17.7.1；**各语句的锁范围、经二级索引的排他搜索锁对应聚簇记录**：[Locks Set by Different SQL Statements](https://dev.mysql.com/doc/refman/8.4/en/innodb-locks-set.html)，§17.7.3，核对于 2026-11-12。
> - **redo 前滚、不完整事务后台回滚、恢复后提前接受连接**（“崩溃时 redo 和 undo……”“恢复结论……”）：[MySQL 8.4, InnoDB Recovery](https://dev.mysql.com/doc/refman/8.4/en/innodb-recovery.html)，§17.18.2；[Redo Log](https://dev.mysql.com/doc/refman/8.4/en/innodb-redo-log.html)，§17.6.5；**用完整备份后的 binlog 做时间点恢复**：[Point-in-Time Recovery Using Binary Log](https://dev.mysql.com/doc/refman/8.4/en/point-in-time-recovery-binlog.html)，§9.5.1。
> - **binlog 与 InnoDB 的内部 XA 两阶段提交、恢复时扫描完整 XID 并完成 prepared 事务**（“binlog 与 InnoDB 怎样……”）：[MySQL 8.4, The Binary Log](https://dev.mysql.com/doc/refman/8.4/en/binary-log.html)，§7.4.4（9.7 同节交叉核对）。`prepare()` 先写日志缓冲、组提交刷新阶段先刷引擎日志，依据 MySQL 8.4.13 源码 [sql/binlog.cc](https://github.com/mysql/mysql-server/blob/mysql-8.4.13/sql/binlog.cc) 与 [storage/innobase/handler/ha_innodb.cc](https://github.com/mysql/mysql-server/blob/mysql-8.4.13/storage/innobase/handler/ha_innodb.cc)。**两个刷盘参数与设备假设**：[InnoDB System Variables](https://dev.mysql.com/doc/refman/8.4/en/innodb-parameters.html) 的 `innodb_flush_log_at_trx_commit`；**同组事务共用 binlog 同步**：[Binary Logging Options and Variables](https://dev.mysql.com/doc/refman/8.4/en/replication-options-binary-log.html) 的 `binlog_group_commit_sync_delay` 与 `sync_binlog`，核对于 2026-11-12。
