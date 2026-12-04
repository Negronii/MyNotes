# 数据库确认提交后崩溃，靠什么恢复？

数据库已经确认 `COMMIT`，这时断电，刚才的库存扣减和预留记录还在吗？本章以 PostgreSQL 18 单节点为例。先看数据库凭什么能在数据页尚未写回时确认提交，再看重启后如何补齐页面修改，以及怎样判断哪些版本应该对查询可见。

## 提交为什么不必等数据页写回？

数据页是数据库从存储读写的一块数据。库存行和预留行属于不同的表，更新时会先改内存中的页。若每次提交都要等改过的所有页写回持久存储，一次预留就可能等多次分散的写入。write-ahead logging (预写日志，WAL) 把这些修改记入同一条追加式日志，提交时可以先保证日志落盘。写回数据页时仍要遵守一条顺序约束。

> **先把修改记入日志并持久化，才允许对应的数据页写回持久存储。**

下图左侧跟踪同步提交，右侧单独画数据页写回。本例开启 `synchronous_commit` 和 `fsync`，并假定文件系统和设备如实兑现刷盘。这里的“刷盘”是让数据进入断电后仍可读取的持久存储。

1. 事务修改库存行和预留行，在内存里生成相应的 WAL 记录。
2. `COMMIT` 时追加一条提交记录。
3. WAL 刷到提交记录为止，服务端随即可以确认提交。

![同步提交先持久化所需 WAL，数据页可在提交前后独立写回](resources/d4-postgresql-wal-commit.svg)

*库存页和预留页各自在对应日志持久后写回，可以早于提交确认，也可以晚于确认。*

WAL 顺序追加。如果三笔并发事务的提交记录已经进入同一段日志，一次刷盘就能覆盖这三笔。group commit (组提交) 共享这次等待，每笔仍在自己的提交记录持久后才收到确认。

> [!info]- 实例：PostgreSQL 18 的组提交等待
> 默认的 `commit_delay = 0` 不主动为凑批增加等待。前一次刷盘期间也可能已经积累了下一批提交。启用 `fsync` 并且其他会话的活动事务数达到 `commit_siblings` 门槛时，正的 `commit_delay` 可以让发起刷盘的进程再等一会儿，给其他事务加入的机会。

保留 `fsync`、把 `synchronous_commit` 设为 `off` 时，确认可以早于 WAL 刷盘。提交延迟可能下降，崩溃后也可能丢掉最近已确认的事务，恢复到较早的一致状态。若下游已经按成功响应执行了外部动作，也要能处理这些事务消失的情况。

图里还有一个容易忽略的点：确认本身也可能在返回途中丢失。客户端收不到确认，不等于没提交，这属于上一章的“提交结果未知”，要按原键回查，见[一笔事务失败后，该回滚、重试还是回查？](transactions-and-isolation.md#一笔事务失败后，该回滚、重试还是回查？)。

## 崩溃后，恢复怎样决定哪些修改可见？

从 `SKU-7.available = 1` 且没有 `reserve-demo-208` 的记录开始。A 和同键重试 B 是仅有的两次写入尝试，至多一笔能扣成。崩溃后，先问页面上的修改能不能找回来，再问恢复出的行版本能不能被查询看到。

![PostgreSQL 崩溃恢复：重放 WAL 后按提交状态决定可见结果](resources/d4-postgresql-wal-crash.svg)

*重放页面修改不等于事务已提交；可见结果取决于有没有持久的提交记录。*

启动时，数据库读取最新的 checkpoint (检查点) 记录，从它指明的 WAL 重做位置开始。这个位置之前的页面修改已经持久，后面的修改可能还在日志里，要靠重放补齐。恢复出页面修改之后，仍要使用提交状态判断[行版本是否可见](transactions-and-isolation.md#快照从什么时候开始？)。

- **有一笔的提交记录已经持久。** 恢复补齐缺失的扣减和预留。重启后查到 `available = 0` 和一条 `reserved` 记录。
- **两笔都没有持久的提交记录。** 页面上可能已有写过的库存版本 0 或预留行。PostgreSQL 根据事务状态让这些版本保持不可见，查询读到原来的库存 1，也查不到预留记录。

以上是原存储仍可读取、数据库已完成重启恢复后的结果。整块盘损坏、机房故障等情况，要靠跨故障域的复制或备份。

> [!info] 实例：其他引擎各有自己的日志
> SQLite 默认的回滚日志保存修改前的页面，写方更新数据库文件时要等读方让出读锁。SQLite 的 WAL 模式追加新内容，让已有的读事务继续读取自己的快照，也需要管理日志的检查点，且参与进程必须在同一台主机上。MySQL 启用 binlog 时怎样恢复同一笔预留，见 [InnoDB 支线](mysql-innodb-locks-and-logs.md)。

> [!info]- 课程背景：ARIES 怎样确定重做和撤销的范围
> 若只在提交时同步写页，并保证未提交的脏页不被其他操作写回，恢复时要处理的未落盘修改更少，运行时却要等分散的页面写回，并为未提交修改腾出内存。ARIES 允许未提交的脏页提前写回，也允许提交后再写页，因此恢复时既要补回已提交却未写盘的修改，也要撤销未完成的事务。它用 WAL 和检查点来界定范围，分三个阶段：
> - **analysis (分析)**：建立 dirty page table (脏页表)，记录哪些修改过的页可能还未写回。`recLSN` 记录每页最早可能需要重做的日志位置。其中最小的位置交给下一阶段，作为重做起点。
> - **redo (重做)**：从该位置重演崩溃前的历史，按需补做页面修改，包括未提交事务的修改。
> - **undo (撤销)**：撤销崩溃时未完成的事务。
>
> 这是通用的课程算法。PostgreSQL 和 InnoDB 都使用预写日志，但都不按原版 ARIES 执行恢复；上文 PostgreSQL 不撤销页面、而靠提交状态判断可见性，就是一处差别。逐步推演的例题见[WAL 与 ARIES 的逐步恢复例题](../../archive/uni-subjects/COMP90050ADBS/condensed-note-w4-wal-and-aries-recovery.md)。

## 恢复到过去某个时点还需要什么？

误删也是一次合法提交，原地重启会把它一起恢复。如果每天零点备份，下午两点误删，只靠这份备份会停在零点。point-in-time recovery (时间点恢复，PITR) 要保留一份 base backup (基础备份)，再从这份备份的起点用连续的 WAL 归档往前重放，到误删事务提交前停住。

中间缺了一段 WAL，之后的日志不足以补齐这段页面变更。若缺口之后另有一份适用的基础备份，才能从那里重新开始。只要求恢复到备份时刻时，定期备份便少了持续归档和回放的负担。

## 存得对之后，怎样读得对？

库存写入已经走完并发裁决、提交和恢复。[InnoDB 支线](mysql-innodb-locks-and-logs.md)用同一笔预留对照另一个引擎，尤其是怎么读到旧版本、在哪里加锁、崩溃后凭什么认定提交。主线接下来换成[一张客户订单汇总表](sql-nulls-joins-and-aggregates.md)。即使每行都存得正确，把它们连起来统计时也可能漏客户或多算订单。

> [!info]- 来源
> - **WAL 先于相关数据页持久、提交只需刷 WAL、崩溃后重放、基础备份加连续日志的时间点恢复**（“提交为什么不必等数据页写回？”“崩溃后……”）：[PostgreSQL 18, WAL Introduction](https://www.postgresql.org/docs/18/wal-intro.html)，§28.3，核对于 2026-11-12。
> - **同步与异步提交的确认差异**（“提交为什么不必等数据页写回？”）：[PostgreSQL 18, Asynchronous Commit](https://www.postgresql.org/docs/18/wal-async-commit.html)，§28.4。**检查点记录如何指明重做起点、刷页与组提交相关配置**：[WAL Configuration](https://www.postgresql.org/docs/18/wal-configuration.html)，§28.5。
> - **PITR 需要基础备份与连续 WAL 归档**（“恢复到过去某个时点……”）：[PostgreSQL 18, Continuous Archiving and Point-in-Time Recovery](https://www.postgresql.org/docs/18/continuous-archiving.html)，§25.3，核对于 2026-11-12。
> - **行版本可见性取决于事务提交状态**（“崩溃后……”）：[PostgreSQL 18, Introduction to MVCC](https://www.postgresql.org/docs/18/mvcc-intro.html)，§13.1，核对于 2026-11-12。
> - **SQLite 的独立事务与 WAL 机制**（实例）：[SQLite Transactions](https://www.sqlite.org/lang_transaction.html)；[Write-Ahead Logging](https://www.sqlite.org/wal.html)，核对于 2026-11-12。
> - **ARIES 的分析、重做、撤销与 recLSN**（课程背景）：[Mohan et al., ARIES: A Transaction Recovery Method Supporting Fine-Granularity Locking and Partial Rollbacks Using Write-Ahead Logging](https://research.ibm.com/publications/aries-a-transaction-recovery-method-supporting-fine-granularity-locking-and-partial-rollbacks-using-write-ahead-logging)，ACM TODS 1992。
> - **提交刷页与禁止提前写回的代价**（ARIES 的缓冲策略背景）：[UC Berkeley CS186, Recovery](https://cs186berkeley.net/notes/note14/)，Force/No Force 与 Steal/No-Steal。
