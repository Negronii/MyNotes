# 工程基础

学会沿一次系统操作追查成本和结果。从内存查找、并发执行到数据库、服务请求和生产发布，判断时间花在哪一步、哪个结果已经成立、失败后能从哪里恢复。

第一次读，从[选算法时，复杂度结论在什么条件下才成立？](computation/invariants-and-cost-models.md)开始，拿报表 42 的一页事件算一遍查找成本。想先弄懂并发和重试，则从[两个请求争夺最后一件库存时，怎样保证只预留一次？](data/conditional-writes-and-idempotent-records.md)开始。同一套条件写入和操作身份也用来解释报表导出怎样恢复。

## 五条主线

### 一、数据怎样表示，算法怎样利用顺序和状态，成本落在哪里？

报表事件按时间和编号排好，二分才有依据排除一半候选。依照同样的思路，为查找、取队首或取最高优先级选表示，为移动窗口和搜索状态写下每步都要维持的条件。比较次数相同时，再看扫描要搬多少缓存行、能否提前知道下一个地址。

- [选算法时，复杂度结论在什么条件下才成立？](computation/invariants-and-cost-models.md)
- [数组、链表、树和哈希表各靠什么找到目标、维护顺序？](computation/data-structures-by-access-pattern.md)
  - 支线：[怎样遍历一棵树，又怎样把扁平记录安全地还原成树？](computation/trees-traversal-and-reconstruction.md)
  - 支线：[怎样同时按键查找并维护最近使用顺序？](computation/lru-cache.md)
- [待处理的工作该用队列还是栈，各怎样实现？](computation/queues-stacks-and-empty-states.md)
- [不断加入任务时，怎样持续取出最高优先级？](computation/heaps-and-priority-queues.md)
- [有序数据怎样让二分查找和双指针安全排除候选？](computation/ordered-search-and-two-pointers.md)
  - 支线：[分区怎样改变快速排序的时间和空间代价？](computation/partitioning-and-sorting-costs.md)
  - 支线：[文本算法应按码元、码点还是字素簇处理？](computation/text-units-and-unicode.md)
- [边界向前推进时，怎样维护一个有效窗口或活动区间？](computation/sliding-windows-and-sweep-lines.md)
- [搜索状态图时，何时永久标记节点，何时必须回退？](computation/graph-search-and-backtracking.md)
- [动态规划怎样定义状态并安排更新顺序？](computation/dynamic-programming.md)
- [同样是 O(n)，为什么连续扫描往往比链表遍历快？](computation/memory-hierarchy-and-locality.md)

### 二、程序在一台机器上怎样并发、等待和释放资源？

跟着一次报表导出，看进程和线程各负责什么、读写等待时谁能继续执行。共享状态要限制谁能改，CPU 工作和下游缓冲要有上限，写不动时用背压让读取减速。接到取消或停机请求后，先停止接新工作，再核对在途任务和资源怎样收尾。

- [一份工作该交给进程、线程还是异步 I/O？](runtime/processes-threads-and-async-io.md)
- [多个执行者共享状态时，怎样不丢更新、不互相卡死？](runtime/shared-state-races-and-deadlocks.md)
- [Node.js 的事件循环怎样安排计时器、I/O 回调和微任务？](runtime/node-event-loop-and-microtasks.md)
- [Node.js 的工作实际在哪个线程或进程上执行？](runtime/node-threads-processes-and-workers.md)
- [异步 FastAPI 接口为什么仍会阻塞，取消和资源又怎样收尾？](runtime/python-asyncio-and-fastapi.md)
  - 支线：[Python 的名字、对象和属性按什么规则工作？](runtime/python-object-model.md)
- [流怎样把“慢下来”逐段传回源头，中途失败又留下什么？](runtime/stream-backpressure-and-partial-output.md)
- [服务进程收到停止信号后，怎样排空工作并安全退出？](runtime/graceful-shutdown.md)

### 三、数据怎样存得对、读得快？

争最后一件库存时，用数据库的写入条件、唯一约束和事务裁决，提交后靠持久日志恢复。读报表时，先确定 SQL 应返回什么，再用索引、分页和缓存控制访问代价，明确快照和数据新鲜度。连接耗尽要查占用时长，单库遇到瓶颈要分清容量不足和热点，再决定怎样拆分。

- [两个请求争夺最后一件库存时，怎样保证只预留一次？](data/conditional-writes-and-idempotent-records.md)
- [约束守住哪些规则，索引又怎样服务读取？](data/constraints-and-indexes.md)
- [事务能保证什么，并发事务各能看见什么？](data/transactions-and-isolation.md)
- [数据库确认提交后崩溃，靠什么恢复？](data/write-ahead-logging-and-recovery.md)
  - 支线：[InnoDB 怎样用索引记录、旧版本和日志处理同一笔库存事务？](data/mysql-innodb-locks-and-logs.md)
- [空值、外连接和分组会怎样改变一张汇总表的结果？](data/sql-nulls-joins-and-aggregates.md)
- [ORM 会话怎样借用连接，连接池为什么会耗尽？](data/orm-sessions-and-connection-pools.md)
- [怎样无重复、无遗漏地分页读取一个还在变化的集合？](data/keyset-pagination-and-snapshots.md)
- [加了缓存之后，读到的数据最多会旧多久？](data/caching-and-staleness.md)
- [单库接近上限时，怎样选分片键并区分总容量不足与热点？](data/sharding-and-hot-keys.md)
  - 支线：[把一个账户搬到新分片时，怎样保证任一时刻只有一个写入者？](data/shard-migration-and-ownership-transfer.md)

### 四、服务之间怎样交换请求，并在失败和过载下保持正确？

先看一次读写请求怎样带上身份，服务怎样决定能否访问、能否复用缓存、怎样避免覆盖别人的更新。再用原操作身份找回一次超时的导出。任务和可补投的唤醒意图一起入库，最终送达依赖中继持续重试和消息代理恢复接收。接手时新旧 worker 可能短暂同时工作，数据库裁定谁有权推进持久状态。最后核对发布、消费和结果各自的证据，按任务记录决定能否重试或取消，并在容量不足时尽早拒绝新工作。

- [一次 HTTP 请求怎样从浏览器到达服务，又带回什么？](services/http-semantics-and-transport.md)
- [一份 HTTP 响应什么时候可以直接复用，什么时候必须回源确认？](services/http-caching-and-conditional-requests.md)
- [请求怎样带上可信的身份，浏览器又替服务守住哪些边界？](services/sessions-and-browser-boundaries.md)
- [服务怎样逐次确认这个主体能对这份资源做这个动作？](services/per-request-authorization.md)
- [怎样让调用方可靠地判断 API 的成功、失败和变化？](services/api-contracts-errors-and-evolution.md)
- [两个客户端同时修改同一资源时，API 怎样防止互相覆盖？](services/conditional-updates-and-etags.md)
  - 支线：[服务端要持续推送更新时，怎样选通道，断线后又怎样接上？](services/real-time-channels-and-resume.md)
- [写请求超时后，怎样查清结果并安全重试？](services/deadlines-retries-and-unknown-outcomes.md)
- [耗时任务怎样持久受理，唤醒消息怎样补投？](services/durable-job-acceptance-and-outbox.md)
  - 支线：[收到 webhook 时，怎样验证来源、识别重复投递并可靠受理？](services/webhook-delivery-and-verification.md)
- [怎样领取任务，并防止旧 worker 改写持久状态？](services/job-claims-leases-and-fencing.md)
- [发布确认、消费者确认和业务完成各证明什么？](services/queue-delivery-and-acknowledgement.md)
  - 支线：[怎样用 Kafka 分区保序、推进偏移，并在再均衡后安全接手？](services/kafka-partitions-and-offsets.md)
- [任务失败、被取消或 worker 失联后，怎样收尾而不重复也不留孤儿？](services/job-retries-cancellation-and-cleanup.md)
- [一条异步管线能接多少工作，超出时在哪里拒绝？](services/capacity-admission-and-backpressure.md)
  - 支线：[流量远超容量或遭到攻击时，每一层能挡住什么？](services/overload-and-ddos.md)

### 五、一次改动怎样从设计走到生产，并用证据说明它是对的？

先判断设计改动会影响哪些调用方。报表发生跨账户泄露后，用能区分对错的测试验证修复，再把提交、镜像和检查结果绑定起来。上线前用真实路径做小范围检查，放量时按版本看用户实际结果。出现问题先判断哪里能安全止损，再沿追踪和日志找证据，用同一口径复验。

- [怎样判断一个抽象值不值得引入？](practice/design-for-change.md)
  - 支线：[工厂、策略、观察者和单例各解决什么协作问题，何时多余？](practice/design-patterns-in-practice.md)
  - 支线：[页面编辑器怎样建模文档、编辑会话和发布快照？](practice/page-editor-data-model.md)
- [怎样把一份缺陷报告变成可证伪的反例，并用证据审查修复？](practice/debugging-and-code-review.md)
- [一次改动该在哪一层测试，怎样证明测试能区分对错？](practice/testing-by-failure-boundary.md)
- [Git 怎样记录一次改动，出错时又怎样按层撤回？](practice/git-snapshots-and-recovery.md)
- [源码怎样变成可运行、可追溯的容器镜像？](practice/container-images-and-builds.md)
  - 支线：[用 Compose 在本地起一套服务时，网络、健康检查、密钥和数据各怎样配？](practice/compose-local-stack.md)
- [已验证的产物怎样原样晋级到生产？](practice/build-once-promote-by-digest.md)
- [服务该跑在哪种运行时上，平台怎样启动、探测和停止它？](practice/production-runtime.md)
- [怎样用用户结果衡量一个服务，并决定还能不能放量？](practice/slis-slos-and-error-budgets.md)
- [新版本怎样逐步放量，出问题时能撤回什么？](practice/canary-rollout-and-rollback.md)
  - 支线：[Agent 承担大部分编码后，怎样组织一次大规模兼容迁移？](practice/agent-assisted-migrations.md)
- [发布后用户结果变坏，怎样从信号走到根因并确认恢复？](practice/incident-diagnosis-and-recovery.md)

## 全领域标识符表

各章只引用本主线用到的几行；跨主线查对时看这张表。

| 标识符 | 含义 | 主线 | 首次引入 |
|---|---|---|---|
| `acct-17`、`user-17`、报表 42（`Service health`） | 账户、主体、报表；全领域共用 | 全部 | 各主线首个用到的章 |
| 1,024 条事件；`e07`/`e03`/`e11`/`e18`；目标 `(09:02, e08)` | 报表 42 的事件页，按 `(occurred_at, event_id)` 排序 | 一 | computation/invariants-and-cost-models |
| `job-demo-731` attempt 1，每页 100 行、最多 12 页 | worker 进程里已领取的一次导出执行和读页预算 | 二 | [案例：一次导出要等什么、算什么](runtime/processes-threads-and-async-io.md#案例：一次导出要等什么、算什么) |
| 三行 CSV，每行间隔 100 或 600 ms，排空预算 1 s | API 进程在请求内流出 CSV，用不同速度回放停机 | 二 | [关停代码怎样组织？](runtime/graceful-shutdown.md#关停代码怎样组织？) |
| `jobs/job-demo-731/attempt-1/report-42.csv.gz` | 结果的最终路径，按 job 和 attempt 区分；临时文件关闭后 `rename` 到这里 | 二 | runtime/stream-backpressure-and-partial-output |
| `SKU-7`（`available` = 1，变体 2）；`reserve-demo-208`；`fingerprint-A`；请求 A、B | 最后一件库存的预留；A 是首次尝试，B 可能是同一请求的并发重放，二者共用幂等键和请求指纹 | 三 | data/conditional-writes-and-idempotent-records |
| `SKU-8` | B 复用 `reserve-demo-208` 却改请求的无货 SKU，与 A 不竞争同一库存行 | 三 | data/conditional-writes-and-idempotent-records |
| 报表 40、41（`Weekly digest`、`Monthly overview`） | `acct-17` 的普通报表，与 42 一起演示偏移分页漏项和键集分页 | 三 | data/keyset-pagination-and-snapshots |
| `report:v1:acct-17:42:zh-CN`；版本 v3/v4 | 缓存章的语言变体表示 | 三 | data/caching-and-staleness |
| 库 B/7 → D/8、候选 C8、决策 K8、屏障位置 L；`op-9` | 把 `acct-17` 搬到新分片；`op-9` 是与冻结事务争同一所有权行的业务写 | 三 | data/sharding-and-hot-keys、data/shard-migration-and-ownership-transfer |
| `reports.example.test`、`api.reports.example.test` | 页面与 BFF、报表 API | 四 | [账户报表服务里的一次读取](services/http-semantics-and-transport.md#案例：账户报表服务里的一次读取) |
| `idp.identity.test`、`reports-bff-client`、`idp-user-4821` | IdP、OIDC client 与 IdP 主体（绑定到 `user-17`） | 四 | [登录涉及的四种凭据](services/sessions-and-browser-boundaries.md#登录涉及的四种凭据) · [验证 ID Token 并绑定本地账户](services/sessions-and-browser-boundaries.md#验证%20ID%20Token%20并绑定本地账户) |
| `legacy.example.test` | 与报表页面同站的不可信旧子域 | 四 | [origin 与 site：同站子域不可信](services/sessions-and-browser-boundaries.md#origin%20与%20site：同站子域不可信) |
| `user-17`（`acct-17` 的 `analyst`）；`user-29`（`acct-29` 的 `viewer`） | `analyst` 有 `report:read` 与 `report:export`，`viewer` 只有 `report:read`；`user-29` 是跨账户猜 ID 的已认证主体 | 四、五 | services/per-request-authorization；主线五在 practice/debugging-and-code-review |
| 报表 73（`acct-29`，`Usage summary`） | `user-29` 自己账户的报表；`viewer` 请求导出它得到 `403` | 四 | services/per-request-authorization |
| 报表 43 | 不存在的对照报表；跨账户读取 42 要返回与它相同的通用 `404` | 四、五 | services/per-request-authorization；主线五在 practice/debugging-and-code-review |
| `"report-42-v7"` → `"report-42-v8"` | 报表 42 的强 ETag | 四 | services/http-caching-and-conditional-requests |
| `version=9`/`10`、游标 `103`/`104`、`progress=80` | 推送与续读 | 四 | services/real-time-channels-and-resume |
| `export-demo-415` → `job-demo-731`；`/v1/jobs/job-demo-731`；`report.ready` | 导出幂等键与它创建的 job、job 端点、完成事件 | 四 | services/deadlines-retries-and-unknown-outcomes、services/durable-job-acceptance-and-outbox |
| `d-old`、`d-new` | 带跨账户缺陷的生产稳定版镜像、修复版镜像（按摘要记） | 五 | practice/debugging-and-code-review |
| `fix/report-account-scope`；`c4f2a91` | 修复所在分支；rebase 后的修复提交，构建与验收都绑定这个 ID | 五 | practice/git-snapshots-and-recovery |
| `registry.example.com/team/report-api` | 镜像仓库路径；核验后的 `registry.example.com/team/report-api@sha256:…` 即 `d-new` | 五 | practice/container-images-and-builds |
| 窗口 12:10–12:20 | 事故窗口：`d-new` 100 次读 98 次好，`d-old` 900/900 | 五 | practice/incident-diagnosis-and-recovery |
| `export-demo-416` → `job-demo-732` | 事故恢复后用新幂等键走一遍完整导出路径的复验 | 五 | practice/incident-diagnosis-and-recovery |
| `page-home`；r12→r18 | 页面编辑器独立例的页面与修订号：r16 为公开版，r17 因 `alt` 为空发布被拒，r18 发布 | 五（独立例） | practice/design-for-change；`page-home` 与 r12 在 practice/page-editor-data-model |

## Reading order / 阅读顺序

### 数据怎样表示，算法怎样利用顺序和状态，成本落在哪里？

- [选算法时，复杂度结论在什么条件下才成立？](computation/invariants-and-cost-models.md)
- [数组、链表、树和哈希表各靠什么找到目标、维护顺序？](computation/data-structures-by-access-pattern.md)
- [怎样遍历一棵树，又怎样把扁平记录安全地还原成树？](computation/trees-traversal-and-reconstruction.md)
- [怎样同时按键查找并维护最近使用顺序？](computation/lru-cache.md)
- [待处理的工作该用队列还是栈，各怎样实现？](computation/queues-stacks-and-empty-states.md)
- [不断加入任务时，怎样持续取出最高优先级？](computation/heaps-and-priority-queues.md)
- [有序数据怎样让二分查找和双指针安全排除候选？](computation/ordered-search-and-two-pointers.md)
- [分区怎样改变快速排序的时间和空间代价？](computation/partitioning-and-sorting-costs.md)
- [文本算法应按码元、码点还是字素簇处理？](computation/text-units-and-unicode.md)
- [边界向前推进时，怎样维护一个有效窗口或活动区间？](computation/sliding-windows-and-sweep-lines.md)
- [搜索状态图时，何时永久标记节点，何时必须回退？](computation/graph-search-and-backtracking.md)
- [动态规划怎样定义状态并安排更新顺序？](computation/dynamic-programming.md)
- [同样是 O(n)，为什么连续扫描往往比链表遍历快？](computation/memory-hierarchy-and-locality.md)

### 程序在一台机器上怎样并发、等待和释放资源？

- [一份工作该交给进程、线程还是异步 I/O？](runtime/processes-threads-and-async-io.md)
- [多个执行者共享状态时，怎样不丢更新、不互相卡死？](runtime/shared-state-races-and-deadlocks.md)
- [Node.js 的事件循环怎样安排计时器、I/O 回调和微任务？](runtime/node-event-loop-and-microtasks.md)
- [Node.js 的工作实际在哪个线程或进程上执行？](runtime/node-threads-processes-and-workers.md)
- [异步 FastAPI 接口为什么仍会阻塞，取消和资源又怎样收尾？](runtime/python-asyncio-and-fastapi.md)
- [Python 的名字、对象和属性按什么规则工作？](runtime/python-object-model.md)
- [流怎样把“慢下来”逐段传回源头，中途失败又留下什么？](runtime/stream-backpressure-and-partial-output.md)
- [服务进程收到停止信号后，怎样排空工作并安全退出？](runtime/graceful-shutdown.md)

### 数据怎样存得对、读得快？

- [两个请求争夺最后一件库存时，怎样保证只预留一次？](data/conditional-writes-and-idempotent-records.md)
- [约束守住哪些规则，索引又怎样服务读取？](data/constraints-and-indexes.md)
- [事务能保证什么，并发事务各能看见什么？](data/transactions-and-isolation.md)
- [数据库确认提交后崩溃，靠什么恢复？](data/write-ahead-logging-and-recovery.md)
- [InnoDB 怎样用索引记录、旧版本和日志处理同一笔库存事务？](data/mysql-innodb-locks-and-logs.md)
- [空值、外连接和分组会怎样改变一张汇总表的结果？](data/sql-nulls-joins-and-aggregates.md)
- [ORM 会话怎样借用连接，连接池为什么会耗尽？](data/orm-sessions-and-connection-pools.md)
- [怎样无重复、无遗漏地分页读取一个还在变化的集合？](data/keyset-pagination-and-snapshots.md)
- [加了缓存之后，读到的数据最多会旧多久？](data/caching-and-staleness.md)
- [单库接近上限时，怎样选分片键并区分总容量不足与热点？](data/sharding-and-hot-keys.md)
- [把一个账户搬到新分片时，怎样保证任一时刻只有一个写入者？](data/shard-migration-and-ownership-transfer.md)

### 服务之间怎样交换请求，并在失败和过载下保持正确？

- [一次 HTTP 请求怎样从浏览器到达服务，又带回什么？](services/http-semantics-and-transport.md)
- [一份 HTTP 响应什么时候可以直接复用，什么时候必须回源确认？](services/http-caching-and-conditional-requests.md)
- [请求怎样带上可信的身份，浏览器又替服务守住哪些边界？](services/sessions-and-browser-boundaries.md)
- [服务怎样逐次确认这个主体能对这份资源做这个动作？](services/per-request-authorization.md)
- [怎样让调用方可靠地判断 API 的成功、失败和变化？](services/api-contracts-errors-and-evolution.md)
- [两个客户端同时修改同一资源时，API 怎样防止互相覆盖？](services/conditional-updates-and-etags.md)
- [服务端要持续推送更新时，怎样选通道，断线后又怎样接上？](services/real-time-channels-and-resume.md)
- [写请求超时后，怎样查清结果并安全重试？](services/deadlines-retries-and-unknown-outcomes.md)
- [耗时任务怎样持久受理，唤醒消息怎样补投？](services/durable-job-acceptance-and-outbox.md)
- [收到 webhook 时，怎样验证来源、识别重复投递并可靠受理？](services/webhook-delivery-and-verification.md)
- [怎样领取任务，并防止旧 worker 改写持久状态？](services/job-claims-leases-and-fencing.md)
- [发布确认、消费者确认和业务完成各证明什么？](services/queue-delivery-and-acknowledgement.md)
- [怎样用 Kafka 分区保序、推进偏移，并在再均衡后安全接手？](services/kafka-partitions-and-offsets.md)
- [任务失败、被取消或 worker 失联后，怎样收尾而不重复也不留孤儿？](services/job-retries-cancellation-and-cleanup.md)
- [一条异步管线能接多少工作，超出时在哪里拒绝？](services/capacity-admission-and-backpressure.md)
- [流量远超容量或遭到攻击时，每一层能挡住什么？](services/overload-and-ddos.md)

### 一次改动怎样从设计走到生产，并用证据说明它是对的？

- [怎样判断一个抽象值不值得引入？](practice/design-for-change.md)
- [工厂、策略、观察者和单例各解决什么协作问题，何时多余？](practice/design-patterns-in-practice.md)
- [页面编辑器怎样建模文档、编辑会话和发布快照？](practice/page-editor-data-model.md)
- [怎样把一份缺陷报告变成可证伪的反例，并用证据审查修复？](practice/debugging-and-code-review.md)
- [一次改动该在哪一层测试，怎样证明测试能区分对错？](practice/testing-by-failure-boundary.md)
- [Git 怎样记录一次改动，出错时又怎样按层撤回？](practice/git-snapshots-and-recovery.md)
- [源码怎样变成可运行、可追溯的容器镜像？](practice/container-images-and-builds.md)
- [用 Compose 在本地起一套服务时，网络、健康检查、密钥和数据各怎样配？](practice/compose-local-stack.md)
- [已验证的产物怎样原样晋级到生产？](practice/build-once-promote-by-digest.md)
- [服务该跑在哪种运行时上，平台怎样启动、探测和停止它？](practice/production-runtime.md)
- [怎样用用户结果衡量一个服务，并决定还能不能放量？](practice/slis-slos-and-error-budgets.md)
- [新版本怎样逐步放量，出问题时能撤回什么？](practice/canary-rollout-and-rollback.md)
- [Agent 承担大部分编码后，怎样组织一次大规模兼容迁移？](practice/agent-assisted-migrations.md)
- [发布后用户结果变坏，怎样从信号走到根因并确认恢复？](practice/incident-diagnosis-and-recovery.md)

## 与 AI 工程、前端的关系

幂等与未知结果、outbox、队列确认、条件领取与栅栏、HTTP 语义与缓存、认证与授权、事务、缓存陈旧和键集分页都在这里讲完整。[AI 工程](../ai-engineering/index.md)与[前端](../frontend/index.md)只讲这些机制在各自领域的状态名、产品和界面，并链回这里。
