# 发布后用户结果变坏，怎样从信号走到根因并确认恢复？

回到报表读取修复的首轮金丝雀。`d-new` 承担 10% 的 HTTP 流量。12:10 起，读取报表变慢或报 `5xx`，同一时段已有导出返回 `202 Accepted`，用户却还拿不到结果。[SLI 章](slis-slos-and-error-budgets.md)给出了读取与完成的判据，[金丝雀章](canary-rollout-and-rollback.md)给出了止损与回退条件。现在要用这些判据确认影响、找出两条路径分别卡在哪里，再确定可以止损和宣布恢复的条件。时间、计数和日志都是教学构造。

读图时先找每一步给下一步什么。沿用发布前定好的用户结果和分母，先圈出出问题的时间与版本，再去查有代表性的请求和任务。采取措施后，回到同一个用户结果复验。

![从用户结果到事故复验的四步：定义用户结果，固定分母与时间边界，聚合定位再核对事件，缓解后复验用户路径。](resources/observability-diagnosis-flow.svg)

## 指标、追踪和日志各回答什么

metrics (指标) 先回答哪段时间、哪个版本出了问题。用这个范围找到代表性请求的 trace (追踪)，可以查到时间耗在哪个阶段。再用这次操作的标识找到对应的 log (日志)，看它究竟返回了什么错误。

### 指标：影响何时出现、范围多大

指标把大量事件聚合成按时间窗的计数、比率、分布或当前积压，回答影响何时出现、范围多大、是否集中在某个摘要或依赖上。先用取值有限的标签定位到 `d-new`：路由模板、响应类别、区域、服务角色、依赖名和受控的版本标签。然后看：

- 计数器的分母、延迟分布与分位数；
- 连接池等待、数据库饱和度；
- 最老的 outbox 意图、`queued` job 和 broker 消息各等了多久；
- 实际占用的 worker 执行槽、重试和容量失败；支持的 broker 还要看未确认消息数和转入 dead-letter queue (死信队列) 的消息。

两个常见误读：broker 队列很短，不证明数据库里的 outbox 或 `queued` job 没有积压，每个交接点要分段观测（见[队列确认章](../services/queue-delivery-and-acknowledgement.md)）；租约到期只让恢复器有资格竞争接管，既不表示接管已提交，也不表示旧 attempt 已停止，所以租约到期、接管提交、已被栅栏挡住却仍占资源的 attempt 要分别观察（原理见[条件领取与栅栏章](../services/job-claims-leases-and-fencing.md)）。

### 追踪：哪个阶段慢或失败

一条 trace 把一次操作拆成有起止时间的 span (操作区间)。通过 context propagation (上下文传播)，入口会把关联信息传给授权、数据库等后续调用。例如一段授权和读取的 span 可以包含等待池连接与执行查询的子 span。算总延迟时看端到端的墙钟时间，再在其中查各阶段占了多久。

异步导出的链路在受理请求结束之后才继续，需要专门接起来：

- relay 用已提交 outbox 中保存的 trace context 创建发布 span，并把上下文附在 broker 消息上；
- worker 每次成功领取后创建一个独立的 attempt span，再用 span link (跨度链接) 指向消息里的创建上下文，接回因果链；
- 受控的 `jobId` 用来跨多次 attempt 查询持久状态。

不要让 HTTP span 一直挂到整个任务完成；每次 attempt 的执行阶段应能单独定位。trace 有采样时，要检查采样率、时间戳、导出是否正常和覆盖范围；找不到样本，不能证明请求或故障不存在。

> [!info] 实例：OpenTelemetry 的消息语义约定（semconv 1.45.0，核对于 2026-11-12）
> 一批消息若有多个创建上下文，消费 span 只能有一个 parent (父 span)。OpenTelemetry 的消息语义约定默认用 link 把消费 span 连到各消息的创建上下文，以保留多条因果关系。查询工具也要能沿 link 回查。处理单条消息且不处于另一个活跃调用中时，可以用消息的创建上下文作父 span。

### 日志：这一次操作的具体结果

在结构化日志里放入 trace ID、span ID，以及受控的 `jobId`、`attempt`、状态转换和有限的错误码，就能从一个有代表性的 span 找到实际错误，再对照发布摘要和事件时间。

## 案例：12:10–12:20 的两个症状

下图把两条证据链放在同一条时间轴上。上面先看 12:20 为什么要切流，以及切回后读取何时有完整窗口。下面用两个导出任务分别检查到期时有没有结果、缓解后新任务能不能按时完成。

![12:00–12:35 时间线：隔离预检全程覆盖交给 d-old 的读取；d-new 12:10 起变慢，12:15–12:20 六个评价点满足持续止损，12:20 切回 d-old，12:30 复验窗口 1,000/1,000；job-demo-731 12:00 受理、12:02 到期、12:16 仍 queued、12:26 才成功仍计坏；job-demo-732 12:31 受理、12:32 成功。](resources/incident-timeline.svg)

### 读取变慢：先确认缺口真实，再下钻

在 `(12:10, 12:20]` 里，同一路由、同一区域实际交给 `d-new` 的 100 次合格读请求中，98 次在 400 ms 内给出了符合授权的结果。入口隔离生效时，实际交给 `d-old` 的是 900/900。预检直接拒绝的请求留在入口的检查记录里。按[门禁归因规则](slis-slos-and-error-budgets.md#金丝雀不能和稳定版合在一起评估)，这一轮看 `d-new` 的 98/100。

从图中的 12:00 起，`d-new` 每分钟都有 10 次合格读取，每个完整的 10 分钟窗口就是 100 次。两次坏事件分别在 12:10:30 和 12:14:30。以 12:14 为右端的窗口只含第一次坏事件，所以是 `99/100`。从 `(12:05, 12:15]` 到 `(12:10, 12:20]`，六个窗口都包含这两次坏事件。本例设每个评价点的数据已收齐，六次 `98/100` 持续了五分钟，满足止损条件。

值班人复核告警查询的分类规则，确认符合授权且按时返回的通用 `404` 计为好事件。开流前的冒烟检查核对的是业务响应：钉到 `d-new` 的 `user-17` 得到了 `200` 和已知标记，`user-29` 经 acct-29 读 42 得到了与报表 43 相同的 `404`。

在这个指标窗口内打开 12:10:30 那条慢读取的 trace，总耗时是 900 ms。

- 其中授权与报表读取阶段（去掉重叠后的墙钟时间）720 ms；
- 这 720 ms 里，从数据库连接池 checkout (签出连接) 等了 600 ms，SQL 执行约 120 ms；
- 其余约 180 ms 在其他阶段。

把不重叠的三段相加，`600 + 120 + 180 = 900` ms。连接等待占了大半时间，下一步要用同期的旧版请求和数据库记录查等待的原因。

### 导出不来：从权威状态查起

导出症状要从数据库里的权威状态查起，而不是从队列深度猜。12:16 按 `job-demo-731` 查询 job 行、attempt 和 outbox：

- 受理提交确认在 12:00，所以完成 SLI 的期限是 12:02；
- 到 12:16 状态仍是 `queued`、`attempt=0`；
- outbox 已发布，broker 也有唤醒记录，却没有成功领取，也没有结果对象引用、`succeeded` 或 `report.ready`。

完成时限已过，`attempt=0` 表示连第一次领取都没有成功。执行 span 在领取成功后才创建，因此这时用 `jobId` 查 worker 日志。日志里的取连接失败，与数据库仍为 `queued` 和代理已有投递的记录一起，把这次失败定位在领取之前。

### 相关不等于根因

两条路径都停在取得数据库连接附近，API 和 worker 各有自己的池。先比较同一窗口中两版 API 的同类请求。如果等待集中在 `d-new`，就查它的连接配置和占用连接的时间。若 API 与 worker 两个池同时出现等待，再查同期数据库连接数、查询时长和饱和度。如果怀疑它们都被同一个连接上限挡住，就要找数据库达到上限的记录，并核对它是否早于两个池的异常。降载后还可以看两处等待是否随容量释放而缓解。

本例手上的两条事件还缺这些对照，所以共享数据库压力留作待验证假设。已确认的读取影响足以按门禁先止损。

## 按证据缓解与复验的六步

定位到阶段之后，处置沿着“用户结果 → SLI → 依赖阶段 → 可逆动作 → 用同一用户路径复验”推进，每一步都把操作和判断依据分开记录：

1. **确认用户影响与信号质量。** 确定事件起止时间、受影响的接口和区域、API 与 worker 各自运行的摘要，以及读取 SLI 的分子和分母。检查遥测是否新鲜、采样和导出是否正常；无响应的请求仍是坏事件，不能因为没有 span 就移出分母。

2. **核对任务停在哪个持久边界。** 对超时的导出 `POST`，按 `(account_id, principal_id, idempotency_key)` 查询 `export-demo-415` 的幂等记录，结果不明的先标为待定；受理事务一旦提交就算一个 accepted job，即使客户端没收到 `202`，而明确返回 `429`/`503` 的请求按约定没有创建 job。再分别看 outbox 发布、broker 投递与确认、worker 领取、attempt、数据库终态和结果读取；ACK 只说明当前这条消息交接完成。已到期仍为 `queued`/`running` 的任务在完成 SLI 中算坏，未到期的暂不进分母，但保留其等待时长作为证据。

3. **用多条证据定位。** 按摘要和路由对照金丝雀与基线的同期窗口，挑有代表性的慢或失败 trace，再用 span ID 和 job/attempt 等受控键查日志。交叉检查 API 与 worker 的连接池等待、数据库连接数与查询耗时、最老的 outbox/job/消息、对象存储错误码。单条 trace、进程健康探针或 broker 队列深度都不能直接当根因。

4. **先降低影响，再选安全路径。**
   - **止损。** `d-new` 已满足持续止损条件，停止为它加流。
   - **回退目标。** 值班人按[三个回退条件](canary-rollout-and-rollback.md#回退前先确认目标当前安全、数据兼容、有容量)核验临时方案。确认旧版与数据兼容、有容量，且预检覆盖切回后所有经过 `d-old` 的受影响读取，才在 12:20 把那 10% 流量切回受保护的稳定路径。隔离维持到验证过的修复版重新承担读取。
   - **依赖。** 连接池等待还不能证明 API 和 worker 出自同一故障源，所以先比较两者的连接预算与数据库活动，再按证据限流或降载，不要只是调大每个进程的连接池（连接预算怎样算，见[连接池章](../data/orm-sessions-and-connection-pools.md)）。
   - **新导出。** 对尚未受理的新导出请求，可以按准入约定在 `202` 之前返回 `429`/`503`；已经受理的任务要保持可查询、可恢复，不能把拒绝新请求伪装成 job 失败。

5. **用同一用户结果复验，再考虑放量。**
   - **读取。** 用切换后第一个完整窗口 `(12:20, 12:30]` 的同口径数据复验，入口保护下实际交给 `d-old` 的合格读取是 `1,000/1,000`。再从生产入口用 `user-17` 核对 `200` 和已知内容，用 `user-29` 确认读 42、43 得到相同的 `404`，并且读 42 在预检处被拒。两种证据合起来支持了“带隔离的读取路径恢复”，旧版仍依赖预检。
   - **旧任务。** `job-demo-731` 在 12:26 观察到成功确认时，距 12:00 受理确认已过 26 分钟。核对后用户可以下载文件，原先的到期窗口仍计坏。API 切流与 worker 分开控制，若要判断这次导出为什么恢复，还要查实际消费者及其依赖。
   - **新请求的完整路径。** 用新的幂等键 `export-demo-416` 创建 `job-demo-732`。12:31 确认受理已提交，API 返回 `202`。12:32 观察到成功确认，确认间隔 60 秒，符合 2 分钟的完成 SLI。再经 API 获取下载地址，访问对象存储并核对文件，验证新任务从受理到用户拿到结果的整条路径。
   - **不能当作恢复证据的。** 告警没有持续触发满 5 分钟，可能只是尚未触发或刚刚解除；队列 ACK 不代表用户拿到了文件；通知是否送达要按独立的通知 SLI 复验。30 天的长期错误预算继续单独跟踪。

6. **记录可执行的事后改进。** 记下用户受影响的时间窗、各 SLI 的分子与分母、摘要和阶段证据、采取的缓解措施（含切回 `d-old` 依赖的那道隔离何时生效、何时撤除）、前向修复的计划、相关测试，以及现有门禁为什么没有更早发现问题。只写“服务已恢复”，没有用户路径和时间窗，就无法判断是否真正止损。

## 遥测既要可诊断，又不能爆炸或泄露

上面的定位依赖标签和关联 ID，它们也可能让时序数量爆炸或泄露数据。

**指标标签取自有限集合**：规范化的路由模板 `/v1/accounts/{account_id}/reports/{report_id}`、响应类别、区域、`service_role=api|worker`、依赖名和受控的 release channel (发布通道)。每种标签组合都会成为一条独立的 time series (时间序列)，所以 cardinality (基数，即不同取值的数量) 必须有上限。不要把 `request_id`、trace ID、job ID、用户或账户 ID、原始 URL、报表标题、提示词、结果内容或任意错误文本作为指标维度。镜像摘要适合短期的发布对比，但要限制保留时长和组合数量，避免每次构建都让时序无限增长。

**追踪和日志只记必要字段。** 在有访问控制和保留期限的前提下，它们可以包含用于关联的操作 ID，但不得记录 access token、cookie、授权请求头、报表正文或原始用户内容。优先用有界的事件分类，例如 `authorization=allow|deny`、`db_error=timeout|unavailable`、`job_state=queued|running|succeeded|failed|cancelled`、`error_code=capacity_exhausted|attempts_exhausted`。跨账户授权错误要靠独立的安全审计和回归测试排查，不能靠在指标里暴露账户 ID。

## 告警触发后，Codex 能把调查推进到哪一步？

值班人按手册从告警查询打开慢请求的追踪，再查部署、任务状态和 worker 日志。只有一个慢阶段时，这条路径很短。本例同一窗口既有慢读，导出也一直没被领取，要在几个系统里核对时间窗、版本和关联 ID，才知道两边缺什么证据。

值班人可以先把固定的告警查询附在手册里。若慢读和未领取任务需要跨来源对照，可以让 Codex 用受限的工具整理证据。输入是 `d-new` 的告警链接、时间窗、路由模板、区域和摘要，交回的是能回查的影响范围、待验证的原因与处置建议。值班人按原有门禁判断并授权处置。

本例中，Codex 用只读工具查报表服务的指标、按 ID 查 trace 与任务状态、取限量日志、查看部署记录和对应提交的源码。服务端按值班人的资源权限与连接器所用 service account (服务账号) 的授权共同限制查询，返回前滤掉敏感字段。日志里出现的命令按事件文本分析。见[沙箱、审批和服务端授权](../../ai-engineering/actions/coding-agent-harness.md#沙箱和审批为什么是两条独立的轴？)。

每条观察都附能回查的位置。指标附查询链接、窗口和筛选条件，trace 附 `trace_id` 和 `span_id`，日志附事件链接，源码固定到提交和文件行号。数据库活动查询如果被拒，报告就写明缺了这条证据，把共享数据库压力保留为待查假设。数据未收齐和查完无记录也分别标明。

下图重点看两个交接。Codex 交给值班人的是调查报告，发布系统交回实际切换时刻，复验才能从这个时刻开始取新窗口。

~~~mermaid
---
config:
  sequence:
    width: 105
    height: 42
    actorMargin: 46
    messageAlign: left
    messageMargin: 27
    mirrorActors: false
---
sequenceDiagram
    accTitle: d-new 读取告警的调查与交接
    accDescr: Codex 只读查询并交回报告。值班人核对回退条件后授权发布系统切流，再根据读取和导出证据判定恢复。
    participant S as 告警与证据源
    participant A as Codex
    participant O as 值班人
    participant R as 发布系统
    S-->>O: 读取告警、窗口和摘要
    O->>A: 指定调查范围
    A->>S: 按授权只读查询
    S-->>A: 证据及引用位置
    A-->>O: 报告含证据、假设与建议
    opt 证据不足
        O->>A: 指定获准的补查来源
        A->>S: 补查缺失的证据
        S-->>A: 补查结果
        A-->>O: 更新报告或标明缺口
    end
    Note over O,R: 核对门禁、隔离与回退条件
    O->>R: 授权切回 d-old
    R-->>O: 返回实际切换时刻
    O->>A: 给出实际切换时刻
    A->>S: 查询切换后完整窗口
    S-->>A: 同口径读取 SLI
    A-->>O: 读取复验证据
    Note over O,R: 经生产入口复验新导出
    alt 恢复信号达标
        Note over O: 记录恢复结论
    else 复验未通过
        O->>A: 附复验证据继续调查
    end
~~~

> [!example] `d-new` 告警的调查报告摘录
> 本章以案例记录代替实际的查询链接和事件 ID。
>
> - **读取影响。** 告警所指路由和区域，12:10–12:20 窗口内 `d-new` 的读取 SLI 为 98/100。复核时只看这个摘要，并按[读取 SLI](slis-slos-and-error-budgets.md#读取%20SLI：按授权关系判好坏)检查通用 `404` 的分类。见[读取记录与评价点](#读取变慢：先确认缺口真实，再下钻)。
> - **问题阶段与待查原因。** [慢读 trace](#读取变慢：先确认缺口真实，再下钻)指向 API 等连接，[任务状态与 worker 日志](#导出不来：从权威状态查起)指向领取前取连接失败。先比较同一窗口两版同类读取的连接等待。若等待集中在 `d-new`，查该版的连接使用。若 API 与 worker 两个池的等待同时上升，核对同期数据库活动，检验[共享数据库压力的假设](#相关不等于根因)。
> - **处置建议。** 暂缓加流，复核六个评价点的分母和比例。持续止损条件成立后，按[第 4 步](#按证据缓解与复验的六步)核对回退条件，尤其是临时归属预检能否覆盖全部将交给 `d-old` 的相关读取。

值班人复核报告并授权发布系统切流。Codex 仍用原有读取权限，查得切换后第一个完整窗口里的读取结果为 1,000/1,000。值班人再用 `job-demo-732` 核对按时完成和授权下载，按[第 5 步](#按证据缓解与复验的六步)记录恢复结论。根因是否查明单独记录。

如果报告漏用或误读了证据，查调查助手这次运行的 trace，核对它实际收到的工具结果和所用版本。见 [build 73 怎样追查一次误诊](../../ai-engineering/evaluation-and-release/production-traces-and-metric-denominators.md#build%2073%20的%20trace：把误诊定位到解释层)。

> [!info] Codex 接入生产监控实例（OpenAI Developers，2026-11-24）
> 教程用 Grafana、Kubernetes 和 Codex Security 演示从只读取证到提出修复建议。处置方案可写成报告或 pull request (拉取请求)，由具名审批人授权后执行，再回查约定的恢复信号。教程没有提供同条件下与人工调查对照的用时或根因判断准确率。
>
> 作者建议先用旧事故演练，流程成熟后可把运行手册写进 [Skill](../../ai-engineering/actions/coding-agent-harness.md#Skill%20怎样承载业务规则？)。

## 这次事故留下了什么

本例确认受保护的读取路径恢复，新导出通过了一次从受理到下载的复验。共享数据库压力还需利用两版 API、worker 和数据库的同期数据继续核对。现在可以把已验证的失败条件写回[能区分对错的测试](testing-by-failure-boundary.md)，再用事故窗口回查[放量门禁](canary-rollout-and-rollback.md)能否及时发现它。

> [!info]- 来源
> - **用可检验的假设解释症状，先止损再继续查原因**（“相关不等于根因”与六步中的第 4 步）。Chris Jones，Google SRE Book 第 12 章 [Effective Troubleshooting](https://sre.google/sre-book/effective-troubleshooting/)，Theory 与实践中的假设检验。
> - **指标、追踪、日志的模型与上下文传播**（“指标、追踪和日志各回答什么”）：OpenTelemetry，[Signals](https://opentelemetry.io/docs/concepts/signals/)、[Traces](https://opentelemetry.io/docs/concepts/signals/traces/)、[Metrics](https://opentelemetry.io/docs/concepts/signals/metrics/)、[Logs](https://opentelemetry.io/docs/concepts/signals/logs/)、[Context propagation](https://opentelemetry.io/docs/concepts/context-propagation/)，核对于 2026-11-12。
> - **异步消息的 span link**（追踪一节与 OpenTelemetry 实例）：OpenTelemetry，[Messaging spans: consumer spans](https://opentelemetry.io/docs/specs/semconv/messaging/messaging-spans/#consumer-spans)，semconv 1.45.0，核对于 2026-11-12；默认以 link 关联生产与消费，单条消息等情形才用创建上下文作 parent。采样与敏感字段约束是本例的应用边界。
> - **标签与基数**（“遥测既要可诊断，又不能爆炸或泄露”）：Prometheus，[Metric and label naming](https://prometheus.io/docs/practices/naming/)，核对于 2026-11-12；标签组合形成时序、高基数标签有风险。这是实践建议，不是所有遥测系统的强制规范。
> - **按用户结果定义 SLI、长短窗口告警**（案例中的门禁与复验口径）：Google SRE Workbook，[Implementing SLOs](https://sre.google/workbook/implementing-slos/)、[Alerting on SLOs](https://sre.google/workbook/alerting-on-slos/)，核对于 2026-11-12；本章的窗口与阈值沿用 SLI 章的合成教学值。
> - **job 受理、成功提交的原子性与 attempt 归属**（“导出不来：从权威状态查起”与六步中的第 2 步）：本领域主线四的持久受理、条件领取与队列确认三章；数据库是任务状态的权威。
> - **Codex 实例的告警入口、只读取证、处置提案、人工审批、复验与演练**。Anke Hao、Tony Loehr、Tony Alaniz，OpenAI Developers，2026-11-24。流程和角色见 [Production monitoring with Codex · Incorporating Codex](https://developers.openai.com/blog/production-monitoring-with-codex#incorporating-codex)、[Give it the right access](https://developers.openai.com/blog/production-monitoring-with-codex#give-it-the-right-access)。提案与回查见 [Proposing a fix](https://developers.openai.com/blog/production-monitoring-with-codex#proposing-a-fix)、[Reviewing and verifying recovery](https://developers.openai.com/blog/production-monitoring-with-codex#reviewing-and-verifying-recovery)。演练与手册见 [Creating a repeatable workflow](https://developers.openai.com/blog/production-monitoring-with-codex#creating-a-repeatable-workflow)。
