# 知识导航

选一个眼前的问题，按编号跟着案例走。想补其中一个机制，可以直接打开对应小节。

- [助手怎样凭证据回答](#助手怎样凭证据回答)
- [点击怎样变成界面更新](#点击怎样变成界面更新)
- [请求超时后怎样确认退款结果](#请求超时后怎样确认退款结果)
- [怎样证明改动可以上线](#怎样证明改动可以上线)
- [访问数据的成本从哪来](#访问数据的成本从哪来)
- [按机制查找](#按机制查找)

## 从领域开始

| 领域 | 主线与完整顺序 | 连续阅读 |
| --- | --- | --- |
| AI 工程 | [AI 工程地图](../ai-engineering/index.md) | [AI 工程连续阅读稿](generated/ai-engineering.md) |
| 前端 | [前端地图](../frontend/index.md) | [前端连续阅读稿](generated/frontend.md) |
| 工程基础 | [工程基础地图](../engineering-foundations/index.md) | [工程基础连续阅读稿](generated/engineering-foundations.md) |

## 助手怎样凭证据回答

持续集成（CI）助手收到「构建 42 为什么失败？」接着被问「空名称请求应该返回 400 吗，这次该自动重跑吗？」先查发生了什么，再查按现行规则该怎么做。

1. **拿到日志再回答。** 模型请应用读构建 42 的日志。应用核对当前调用者的读取权限，才取得 `reject_empty_name` 预期 `400`、实际 `200` 的记录。助手据此报告断言失败，应用保存答复。代码根因还需要另查。[一次 AI 回答经过了哪几步？](../ai-engineering/overview/how-an-ai-answer-is-produced.md) · [逐次授权的五步](../engineering-foundations/services/per-request-authorization.md#逐次授权的五步)
2. **用旧日志回答事实，用新检索回答规则。** 追问另开一次运行，按本次权限带入带出处的旧日志 `run-r42-6#c1`。再从授权文档里找现行 HTTP 契约和 CI 手册，分别核对 `400` 的预期、断言失败时禁止自动重跑的规定。[新运行怎样引用旧的工具结果](../ai-engineering/context/context-budget-and-state-layers.md#追问来了：新运行怎样引用旧的工具结果) · [一段依据要同时满足三个条件](../ai-engineering/context/rag-indexing-and-retrieval.md#一段依据要同时满足三个条件)
3. **核验初稿，答错再定位。** 逐条核对所引资料是否在实际输入里、是否仍有效、是否支持结论。若追问「调查后能否手动重跑」，当前条文没有答案，应该说明缺哪条规则。答错时从资料、检索候选、实际输入到回答逐环查。[取不到证据时，用户看到什么](../ai-engineering/context/model-input-and-prompt-contract.md#取不到证据时，用户看到什么) · [主张核验分两步](../ai-engineering/context/claim-verification-and-failure-localization.md#主张核验分两步：先看引用合法，再看来源是否支持) · [答错时沿同一条链找坏掉的一环](../ai-engineering/context/claim-verification-and-failure-localization.md#答错时沿同一条链找坏掉的一环)

想深入模型内部，可读[模型怎样算出下一个词元](../ai-engineering/model/next-token-computation.md)和[历史缓存怎样影响服务容量](../ai-engineering/model/kv-cache-and-serving-capacity.md)。频繁复用历史时，先比较[原文检索和加工后的记忆](../ai-engineering/context/agent-memory-design-and-evaluation.md#记忆和%20RAG%20不互斥，对手是认真调过的原文检索)。线上误诊怎样核对，接着看[怎样证明改动可以上线](#怎样证明改动可以上线)中的助手案例。

## 点击怎样变成界面更新

报表页已显示 May、April。用户点「最早优先」，要看到 April、May。先确认按钮可用，再追踪点击怎样传到处理器、改动怎样变成画面。

1. **从可见到可交互。** HTML 和 CSS 就绪后，两行可以先显示。这个例子里，按钮要等 `/reports.js` 注册处理器才启用。按钮已启用却响应慢，再查主线程上的工作有没有把点击任务排在后面。[两种资源到达顺序下的时间线](../frontend/browser/from-url-to-interactive-page.md#两种资源到达顺序下的时间线) · [一次点击要跨过哪些调度边界](../frontend/browser/event-loop-tasks-and-rendering.md#一次点击要跨过哪些调度边界)
2. **原生实现怎样修改 DOM。** 点击从文字或图标冒泡到工具栏，监听器找到按钮、读出 `oldest`，再移动原来的两个行节点并更新按钮的选中状态。浏览器在后续渲染机会更新画面。若布局已失效，处理器里读取几何值可能迫使它同步计算。[事件委托](../frontend/browser/dom-events.md#事件委托：在父级处理一组子控件) · [移动已有节点](../frontend/browser/dom-queries-and-updates.md#移动已有节点：把报表重排成%20April、May) · [读取必须返回当前值](../frontend/browser/rendering-pipeline-and-forced-layout.md#读取必须返回当前值)
3. **React 实现怎样得到同一结果。** 从同一个点击出发，处理器排入排序和请求编号，React 先用当前两行算出新顺序，再提交 DOM 改动。浏览器择机绘制，Effect 在提交后同步选择到服务端。用户连点时，按请求编号拒绝旧结果；采用查询缓存时，结果留在对应账户和排序的缓存里。[一次点击走过哪几步](../frontend/ui-state/react-update-model.md#一次点击走过哪几步) · [用请求编号和清理标记守住结果](../frontend/ui-state/react-update-model.md#用请求编号和清理标记守住结果) · [异步结果按身份归属](../frontend/ui-state/server-state-and-optimistic-updates.md#异步结果按身份归属)

要让分享链接与浏览器后退恢复同一排序，读[让排序跟随地址栏与前进后退](../frontend/browser/navigation-history-and-url-state.md#让排序跟随地址栏与前进后退)。要查慢在哪里，先[把交互拆成等待、处理与呈现](../frontend/delivery/performance-metrics-and-diagnosis.md#一次慢交互怎样拆成三段？)。实验排序 50,000 条记录，DOM 只写入排序后的前 50 行。主要成本是比较器反复解析日期，预先解析后，这组测试的第 75 百分位交互延迟从 832 毫秒降到 128 毫秒。[50,000 条记录的排序实验](../frontend/delivery/performance-metrics-and-diagnosis.md#50,000%20行排序实验：慢在哪里，怎样修？)

若热点在组件，查[重复渲染](../frontend/delivery/react-rendering-optimization.md)和[怎样让输入保持即时](../frontend/ui-state/urgent-and-deferred-updates.md)。若成本随挂载行数增长，查[分页和虚拟化](../frontend/delivery/long-lists-pagination-and-virtualization.md)。

## 请求超时后怎样确认退款结果

退款助手为订单 `O-73` 发送 20 美元的退款请求，等回执时超时，客户的页面也断线了。应用要先查支付方有没有受理，再让客户回到原来的记录。

1. **找回同一笔操作。** 发出请求前，应用已保存获批方案、退款操作 `R-204`、支付方用来去重的键 `K-R204` 和发送意图。回执超时后，运行 `run-o73-1` 进入 `effect_unknown`，沿用 `R-204` 对账。[退款运行会经过哪些状态？](../ai-engineering/runs/run-identity-and-authoritative-state.md#退款运行会经过哪些状态？)
2. **按原操作只读对账。** 查到候选 `re_demo_204` 后，核对支付账户、原支付、金额、币种和操作编号，再绑定结果。读到 `pending` 时告诉客户支付方正在处理。读到 `succeeded`，才保存最终答复和完成状态。查不清时保留未知，只有满足对方的去重窗口、原参数和当前权限等条件才考虑同键重放。[只读对账怎样找到那笔退款？](../ai-engineering/runs/external-writes-and-reconciliation.md#只读对账怎样找到那笔退款？) · [提供方状态怎样映射回运行？](../ai-engineering/runs/external-writes-and-reconciliation.md#提供方状态怎样映射回运行？) · [同键重放要满足哪些前提？](../ai-engineering/runs/external-writes-and-reconciliation.md#同键重放要满足哪些前提？)
3. **在原运行上恢复页面。** 重连时重新授权，读取保存的状态。有原卡片且服务端仍保留后续事件时，从已应用的第 10 条之后续读，第 11 条更新原卡片，第 12、13 条交付答复和完成状态。记录不全时，重新取状态与游标一致的快照。若连受理回执都丢了，可用原提交键找回运行。[重连后怎样回到同一个运行？](../ai-engineering/runs/disconnect-cancel-and-user-input.md#重连后怎样回到同一个运行？) · [连受理回执都丢了，怎样找回运行？](../ai-engineering/runs/disconnect-cancel-and-user-input.md#连受理回执都丢了，怎样找回运行？)

同样的机制也用在导出任务和实时推送中。

- **超时找回已受理的导出。** 去重保护覆盖所有仍可能提交的请求副本时，沿用键 `export-demo-415` 和原参数重放，可以找回 `job-demo-731`。数据库内的库存预留演示怎样把扣减与去重记录放进同一事务。后台导出先提交任务与待发记录，按任务结果判断做到哪一步。[去重要覆盖多长时间？](../engineering-foundations/services/deadlines-retries-and-unknown-outcomes.md#去重要覆盖多长时间？) · [响应丢失时，记录怎样认出原操作？](../engineering-foundations/data/conditional-writes-and-idempotent-records.md#响应丢失时，记录怎样认出原操作？) · [202 之前必须提交什么？](../engineering-foundations/services/durable-job-acceptance-and-outbox.md#202%20之前必须提交什么？) · [三个事实，由三个不同的组件观察](../engineering-foundations/services/queue-delivery-and-acknowledgement.md#三个事实，由三个不同的组件观察)
- **断线后续读推送。** 报表页断线时保留最后有效的版本 10，等收到更高版本的完整视图再更新。聊天界面还用工具调用 ID 更新原卡片。[快照和订阅怎样衔接在同一日志位置](../engineering-foundations/services/real-time-channels-and-resume.md#快照和订阅怎样衔接在同一日志位置) · [界面怎样接住事件 104 和 105？](../frontend/ui-state/streaming-updates-and-resume.md#界面怎样接住事件%20104%20和%20105？) · [怎样应用重放事件而不重复消息或工具卡？](../frontend/ui-state/streaming-ai-chat.md#怎样应用重放事件而不重复消息或工具卡？)

## 怎样证明改动可以上线

报表 42 属于账户 `acct-17`。另一个账户的成员请求自己账户下的 `/v1/accounts/acct-29/reports/42`，竟读到了它。修复通过测试后，还要确认上线的是同一份修复，以及用户经生产入口实际看到什么。

1. **用反例证明修复有效。** 所有者应得到 `200`，另一账户读取 42 应得到与不存在的报表 43 相同的 `404` 和正文。这条跨账户请求能走到漏掉账户条件的取数代码。让测试通过真实路由验证它，再换回只按主键读取的实现，确认测试会失败。[先把症状写成可证伪的契约](../engineering-foundations/practice/debugging-and-code-review.md#先把症状写成可证伪的契约) · [主键读取不是所有权检查](../engineering-foundations/practice/debugging-and-code-review.md#主键读取不是所有权检查) · [测试必须能区分对错](../engineering-foundations/practice/testing-by-failure-boundary.md#测试必须能区分对错)
2. **让预发布和生产拿到同一份产物。** 把检查绑定到 rebase 后的实际提交 `c4f2a91`。CI 构建一次，记录提交与镜像摘要 `d-new` 的对应关系，预发布和生产用这个摘要拉取镜像。[把提交和验收证据绑在同一个 ID 上](../engineering-foundations/practice/git-snapshots-and-recovery.md#把提交和验收证据绑在同一个%20ID%20上) · [摘要标识内容，不证明来源](../engineering-foundations/practice/container-images-and-builds.md#摘要标识内容，不证明来源) · [为什么只构建一次、按摘要晋级](../engineering-foundations/practice/build-once-promote-by-digest.md#为什么只构建一次、按摘要晋级)
3. **先隔离缺陷，再让新版本接少量真实流量。** 先在旧版 `d-old` 的入口挡住跨账户读取并复测，随后把两条生产冒烟请求固定发给 `d-new`，检查响应与追踪都符合预期。放量后按实际版本分别统计。新版本的 100 次读取中，98 次按时返回符合权限的结果。混入稳定版后，总体却有 99.8% 达标。[就绪之后、开流之前的生产冒烟检查](../engineering-foundations/practice/canary-rollout-and-rollback.md#就绪之后、开流之前：生产冒烟检查) · [金丝雀不能和稳定版合在一起评估](../engineering-foundations/practice/slis-slos-and-error-budgets.md#金丝雀不能和稳定版合在一起评估)
4. **止损后按原口径复验。** 慢读追踪和导出任务的 worker 日志都指向获取数据库连接，先把共同根因作为待查假设。复核隔离仍覆盖旧版流量后，才临时切回旧版。随后用同一读取口径和一份新的导出任务检查恢复。[回退前先确认目标当前安全、数据兼容、有容量](../engineering-foundations/practice/canary-rollout-and-rollback.md#回退前先确认目标当前安全、数据兼容、有容量) · [按证据缓解与复验的六步](../engineering-foundations/practice/incident-diagnosis-and-recovery.md#按证据缓解与复验的六步)

- **前端发布。** 用生产构建产物复跑深链、排序和后退；先上传新文件、再切换入口，旧标签页还能按原 URL 取得资源。[交付检查：测将要发布的那份产物](../frontend/delivery/frontend-testing-strategy.md#交付检查：测将要发布的那份产物) · [发布时先上传什么、后切换什么，旧文件留多久？](../frontend/delivery/hashed-release-and-caching.md#发布时先上传什么、后切换什么，旧文件留多久？)
- **AI 助手改版。** 从 build 73 的误诊找回原日志和回答，用任务契约确认错在解释，再比较提示词改动在同一批验收题上的效果。候选 B 通过 180/200，当前 A 通过 162/200；还要检查一版过、另一版错的题。发布时记录模型、提示词等版本组合，回退后核对已经交付的结果。[从线上失败到可验收的修复](../ai-engineering/evaluation-and-release/production-traces-and-metric-denominators.md#从线上失败到可验收的修复) · [配对比较为什么只看不一致的 30 题](../ai-engineering/evaluation-and-release/holdout-acceptance-and-paired-statistics.md#配对比较：McNemar%20只看不一致的%2030%20题) · [回滚只恢复平台管理的部分](../ai-engineering/evaluation-and-release/deployment-rollout-and-rollback.md#回滚只恢复平台管理的部分)

## 访问数据的成本从哪来

报表 42 的一页事件已有 1,024 条，按发生时间、再按事件编号排序。找键 `(09:02, e08)` 的插入位置要比较多少次？如果改成翻页或从数据库直接查，成本又在哪里？

1. **先按输入保证算比较次数。** 四条示例里，`e08` 应插在同一时刻的 `e03` 与 `e11` 之间。按 1,024 条算，逐条扫描最坏比 1,024 次，`lower_bound` 最坏探测 11 次。若只给事件编号，经常要精确查找，就另建按编号查的索引。[报表 42 的事件页](../engineering-foundations/computation/invariants-and-cost-models.md#案例：报表%2042%20的事件页) · [Big-O 数的是什么](../engineering-foundations/computation/invariants-and-cost-models.md#Big-O%20数的是什么) · [复合键有序的数组，对子字段并不有序](../engineering-foundations/computation/data-structures-by-access-pattern.md#复合键有序的数组，对子字段并不有序)
2. **再看实际搬多少数据。** 同样累加四个数字，数组的下一个地址可提前算出，链表要先读当前节点的指针。索引若在磁盘上，则要数读了几页。B 树一个节点放下许多分隔键，B+ 树还能沿叶页继续读范围。[为什么连续扫描往往比链表遍历快](../engineering-foundations/computation/memory-hierarchy-and-locality.md) · [数据在磁盘上时，为什么按页计成本？](../engineering-foundations/computation/data-structures-by-access-pattern.md#数据在磁盘上时，为什么按页计成本？)
3. **翻页时记住上一页读到了哪。** 用最后一项的完整排序键找到第一个更大的键。数据库里的例子是删掉报表 40 后，从 41 之后续读仍能取到 42。若要导出某一时刻的整个集合，各页还须对应同一个快照。[下一页从哪里开始](../engineering-foundations/computation/ordered-search-and-two-pointers.md#下一页从哪里开始：游标就是%20upper_bound) · [键集分页怎样续读](../engineering-foundations/data/keyset-pagination-and-snapshots.md#键集分页：用最后一行的完整排序键续读) · [每页短事务，还是所有页同一个快照？](../engineering-foundations/data/keyset-pagination-and-snapshots.md#每页短事务，还是所有页同一个快照？)
4. **数据库里分别看访问路径和等待。** 查同一账户最近 20 个任务，索引列按账户、时间、任务 ID 排列，数据库可按序读够就停，计划器仍会比较估算成本。即便 SQL 只需 10 毫秒，也可能先等满连接池的时限。[复合索引的列序怎样定？](../engineering-foundations/data/constraints-and-indexes.md#复合索引的列序怎样定？) · [计划器为什么有时不用已建的索引？](../engineering-foundations/data/constraints-and-indexes.md#计划器为什么有时不用已建的索引？) · [长时间持有连接怎样让池耗尽？](../engineering-foundations/data/orm-sessions-and-connection-pools.md#长时间持有连接怎样让池耗尽？)

若慢在反复读同一份数据，先看[缓存的陈旧时间能否界定](../engineering-foundations/data/caching-and-staleness.md)。单库遇到瓶颈时，看[怎样区分容量不足与热点](../engineering-foundations/data/sharding-and-hot-keys.md)。要推导连接算法的页访问代价，可读[查询代数与连接代价](../archive/uni-subjects/COMP90050ADBS/condensed-note-w2-query-algebra-and-join-cost.md)。

## 按机制查找

已经知道想查的概念时，可以直接进入下面的解释；完整学习顺序仍由各领域地图维护。

| 想查的机制 | 正文入口 |
|---|---|
| MCP、用户委托与本地工具执行 | [MCP 连接与鉴权](../ai-engineering/actions/mcp-protocol.md)、[OAuth 委托凭据](../ai-engineering/actions/authorization-gates-for-actions.md#第三关：凭据面向哪个资源，带哪些%20scope？)、[coding harness](../ai-engineering/actions/coding-agent-harness.md) |
| LangGraph、重规划与记忆 | [LangGraph 的恢复边界](../ai-engineering/runs/langgraph-recovery-boundaries.md)、[计划执行与重规划](../ai-engineering/actions/multi-stage-orchestration.md#计划执行与重规划)、[跨运行的信息](../ai-engineering/context/context-budget-and-state-layers.md#跨运行的信息：范围、写入、读取、更新、遗忘)、[记忆加工的净收益](../ai-engineering/context/agent-memory-design-and-evaluation.md) |
| 模型配额、prompt cache 与向量索引 | [速率额度与截止时间](../ai-engineering/runs/bounded-model-api-calls.md#把速率额度换算成可复算的上限)、[prompt cache 承诺了什么](../ai-engineering/model/prefix-reuse-and-prompt-caching.md#API%20的%20prompt%20cache%20承诺了什么？)、[HNSW](../ai-engineering/context/hnsw-vector-index-search.md) |
| debounce、throttle、Promise 与结构相等 | [防抖与节流](../frontend/javascript/wrapping-functions.md#debounce%20与%20throttle：闭包里的计时状态)、[Promise 组合器](../frontend/javascript/promises-and-async-functions.md#组合器各在什么时候结束)、[有界并发池](../frontend/javascript/cancellation-timeouts-and-concurrency.md#有界并发池：五页明细，同时最多两页)、[结构相等](../frontend/javascript/values-types-and-equality.md#结构相等：先写契约再比较) |
| Context、编辑草稿与聊天状态 | [状态所有权与 Context](../frontend/ui-state/state-ownership-and-composition.md#Context：远距离读取同一份值)、[编辑会话与条件保存](../frontend/ui-state/editing-sessions-and-conditional-writes.md)、[流式聊天](../frontend/ui-state/streaming-ai-chat.md) |
| 会话、授权与 HTTP 缓存 | [Cookie 会话与 OIDC](../engineering-foundations/services/sessions-and-browser-boundaries.md)、[逐次授权](../engineering-foundations/services/per-request-authorization.md)、[HTTP 缓存与条件请求](../engineering-foundations/services/http-caching-and-conditional-requests.md) |
| 条件写、回调与持久队列 | [数据库条件写](../engineering-foundations/data/conditional-writes-and-idempotent-records.md)、[ETag 条件更新](../engineering-foundations/services/conditional-updates-and-etags.md)、[Webhook](../engineering-foundations/services/webhook-delivery-and-verification.md)、[任务领取与栅栏](../engineering-foundations/services/job-claims-leases-and-fencing.md)、[Kafka offset](../engineering-foundations/services/kafka-partitions-and-offsets.md) |
| 类型、构建产物与渐进迁移 | [运行时验证](../frontend/javascript/typescript-guarantees-and-runtime-validation.md)、[构建流水线](../frontend/delivery/build-pipeline-and-bundling.md)、[哈希发布与缓存](../frontend/delivery/hashed-release-and-caching.md)、[微前端共存与回退](../engineering-foundations/practice/canary-rollout-and-rollback.md#微前端：独立部署的前端怎样共存与回退？) |
| 数据分布与存储引擎 | [分片键与热点](../engineering-foundations/data/sharding-and-hot-keys.md)、[分片搬迁](../engineering-foundations/data/shard-migration-and-ownership-transfer.md)、[InnoDB 索引、锁与日志](../engineering-foundations/data/mysql-innodb-locks-and-logs.md)、[预写日志与恢复](../engineering-foundations/data/write-ahead-logging-and-recovery.md) |
| Python 属性解析 | [描述符、方法绑定与 MRO](../engineering-foundations/runtime/python-object-model.md#属性查找与%20MRO) |
| 部署身份与密钥 | [构建期凭据](../engineering-foundations/practice/container-images-and-builds.md#构建期凭据只在一条%20RUN%20里出现)、[运行角色的凭据](../engineering-foundations/practice/production-runtime.md#每个运行角色拿着哪种凭据)、[注入密钥的更新](../engineering-foundations/practice/production-runtime.md#注入的密钥要替换任务才会更新) |
| 窗口、优先级与搜索路径 | [窗口与区间扫描](../engineering-foundations/computation/sliding-windows-and-sweep-lines.md)、[堆](../engineering-foundations/computation/heaps-and-priority-queues.md)、[图搜索与回溯](../engineering-foundations/computation/graph-search-and-backtracking.md)、[文本单位](../engineering-foundations/computation/text-units-and-unicode.md)、[Trie](../engineering-foundations/computation/data-structures-by-access-pattern.md#按前缀查找：Trie) |

## 阅读记录与资料

- [本轮阅读进度](reading-progress.md)只记录本轮读过哪些正文。
- [AI 好文集](ai-literature-index.md)按问题收集来源及其知识落点。
- [归档](../archive/index.md)保留课程推导、作者解法、原始材料和专门参考。
