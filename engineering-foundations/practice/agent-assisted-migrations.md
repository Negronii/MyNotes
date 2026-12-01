# Agent 承担大部分编码后，怎样组织一次大规模兼容迁移？

先确定迁移范围和调用方依赖的行为。Agent (智能体) 写出候选实现后，让候选与基线处理可比的输入，把差异变成可复现的修复任务。独立验收通过后，候选才可以开始交付真实结果、执行正式写入。

**案例。** 本章另设一次报表导出迁移，假定跨账户读取的修复版 `d-new` 已稳定运行。团队以它为起始基线，想降低导出的 CPU 开销。沿用 `user-17` 导出 `acct-17` 的报表 42 的例子。API 持久受理请求后，幂等键 `export-demo-415` 对应任务 `job-demo-731`。worker (工作进程) 领取任务，把 CSV (逗号分隔值) 压缩成可下载的 gzip 文件。本例的导出数据和比较计数都是教学构造。

## 换哪一段，调用方的哪些承诺要保住？

先用同一批导出任务测量局部替换的收益。如果只换 CSV 编码器就要逐行跨运行时传值，要把调用、数据拷贝和维护两套依赖的成本一起算进去。交接开销高时，可以按页批量传递，也可以把相邻步骤一起迁移。本例假设逐行交接抵消了单换编码器的收益，于是把交接移到任务领取之后，由候选负责执行时的授权复查、分页读取、编码和压缩。API 受理、任务领取和结果提交沿用已有协议。

负责人先写下要保留的行为和允许的例外。

- **调用方依赖的结果。** 相同的合法任务导出相同的列值与行序。失败或取消时，任务状态和可下载结果仍符合原契约。迁移前先列清调用方依赖的前置条件、结果和不变量。见[替换实现时的行为契约](design-for-change.md#替换实现时，子类型不能改变调用者依赖的行为)。
- **直接按规格验收的行为。** worker 在读取前[重验当前导出权限](../services/per-request-authorization.md#旁路二：导出任务在受理和执行时各授权一次)。原键原请求重放仍指向同一任务，重复投递时仍由[条件领取与提交协议](../services/job-claims-leases-and-fencing.md)裁定哪一次 attempt (执行尝试) 可以提交正式结果。
- **允许的差异。** 本例约定客户端按 CSV 内容消费，gzip 的压缩字节可以不同。若下游按压缩文件的原始字节验签，就要保留字节契约。有意改动的行为也要写清适用条件、预期结果和审批人，随候选一起验收。

## 线上差异怎样变成一条能重跑的证据？

线上可以抽取真实任务做 shadow traffic (影子流量) 比较。稳定版处理已领取的任务，把文件写到这次 attempt 的私有位置，再按原协议提交结果引用、任务状态和用于发通知的 `report.ready` outbox (发件箱) 记录。提交之后，用户才可下载文件。

候选只拿到任务副本，权限只允许读受控的数据和写隔离的临时文件。任务提交、消息确认和通知都走原生产路径。给影子执行单独设资源限额，避免争抢生产容量。线上副作用难以隔离或流量太少时，可以在独立环境回放有代表性的输入。

可比的输入包括同一份任务参数和同一时点的授权与数据快照。本例先比较两版实际读取的范围和行序，再比较解压后的 CSV 与两版拟提交的任务状态。若外部依赖的返回值每次可能不同，可以先比较两版拟发出的调用参数，再把一次实际调用的结果给两版回放。这样可以分清差异是出在调用前，还是出在处理返回值时。用 differential testing (差分测试) 寻找兼容差异时，授权等关键契约还要按[独立判据](testing-by-failure-boundary.md#差分比较需要独立判据)检查。

~~~mermaid
---
config:
  theme: neutral
  sequence:
    width: 112
    height: 40
    actorMargin: 48
    messageMargin: 28
    mirrorActors: false
    actorFontSize: 16
    messageFontSize: 16
    noteFontSize: 16
---
sequenceDiagram
    accTitle: 同一次导出的影子比较
    accDescr: 稳定版领取任务并提交正式结果。候选回放任务副本，两版用同一快照，比较器记录首处差异。
    participant S as 稳定版 d-new
    participant C as 影子 worker
    participant D as 比较器
    participant P as 生产存储
    Note over S: 已领取 job-demo-731<br/>attempt 1
    S--)C: 复制已领取的任务
    Note over S,C: 同一时点的授权与数据快照
    par 稳定版执行
        S--)D: 读取范围、行序
        S--)D: 解压后 CSV、拟提交状态
        S->>P: 写 attempt 私有结果文件
        S->>P: 原子提交引用、状态与 outbox
    and 候选隔离执行
        C--)D: 读取范围、行序
        C--)D: 解压后 CSV、拟提交状态
    end
    Note over D: 记录首个差异
~~~

`job-demo-731` 的 attempt 1 中，两版编码器都接到同一个 `value` 字段，分成 `A\n` 和 `B` 两片，`\n` 表示换行。解压后用同一个 CSV 解析器读回字段就看到了首处差异。稳定版得到 `A\nB`，候选得到 `AB`。按 UTF-8 编码，字段分别长 3 和 2 字节，第 2 字节一个是换行，一个是 `B`。记录保留两版的构建摘要与配置版本，并用阶段、字段、首处差异的字节位置和长度差等特征组成 fingerprint (指纹)，供后续归组。真实内容留在受控的比较路径内，修复者用这些线索合成复现输入。

计数时先说清有多少任务具备比较条件。例如抽到 520 个任务，缺少快照的 20 个另记为未比较。余下 500 个任务里，字段内无换行的匹配 `480/480`，字段内含换行的匹配 `15/20`。具备比较条件但候选崩溃或超时的任务也计入这 500 个，记为不匹配。总匹配率是 `495/500 = 99%`，含换行的一组只有 `75%`。优先修哪一组，要看出现频率和契约影响。越权读取或重复写入按各自的契约单独判定。

## 多个 Agent 怎样同时修，负责人怎样复核？

先按 fingerprint 归组，再按可能的原因分派。字段位置变了，同一缺陷也可能留下不同 fingerprint。修掉首处差异后，两版继续比较，原先被挡住的差异才会露出来。给每个能独立修复和验收的问题安排一位修复者。若多个问题都要改同一个编码接口，由接口负责人合并处理，合入后重跑受影响的契约。交给 Agent 的任务包含两版的构建与配置引用、差异记录、可写范围和[需要交回的证据](../../ai-engineering/actions/multi-stage-orchestration.md#交给工作者的任务要写清范围和回传)。

1. **在沙箱里复现。** Agent 用 `A\n` 和 `B` 重现差异，定位到候选在拼接前删掉了每片末尾的换行。补丁保留原文本，编码时用双引号包住含换行的字段。保留一条固定断言，要求解析后读回 `A\nB`，用同一份输入证明候选修前失败、修后通过。见[怎样留下可复放的本地证据](../../ai-engineering/actions/coding-agent-harness.md#一次本地修复怎样留下可复放的证据？)。
2. **由工程师裁决。** 工程师确认差异是缺陷还是获准的变化，再检查补丁的依赖和长期维护成本。在本例中，字段内换行属于用户数据。若补丁改成让比较器忽略字段内的换行，就退回修复。审查结论要能回到[对应版本、执行路径和反例](debugging-and-code-review.md#一条审查意见要带什么证据)。
3. **回到同类线上样本复验。** 评审通过的构建重回影子路径。以可比较且含换行的同类任务为分母，比较修复前后的差异比例，核对未比较数，同时检查是否有新的 fingerprint。异常仍出现就补复现材料。观察窗口内相关样本充足，复查仍未重现，才关闭记录。复发时带新版本证据重开。

~~~mermaid
---
config:
  theme: neutral
  themeVariables:
    fontSize: 16px
  flowchart:
    padding: 12
    wrappingWidth: 240
    rankSpacing: 32
---
flowchart TB
    accTitle: 报表导出的差异怎样修复并复验
    accDescr: 先按指纹归组，再把独立问题分给修复者。沙箱修复经过工程师审查，再用同类线上样本复验。仍出现或复发时继续修复，经常出现的审查意见写入检查。
    A["CSV 字段 value 少了换行"] --> B["按指纹归组<br/>为独立问题分派修复者"]
    B --> C["用合成输入复现和修复<br/>同一断言修前失败、修后通过"]
    C --> D["工程师审查契约与补丁"]
    D -->|批准| E["按同类线上样本复验"]
    D -->|退回| C
    E -->|仍出现| C
    E -->|样本充足且未复现| F["关闭差异记录"]
    F -->|复发| B
    D -.->|反复纠正| G["补测试、lint 或合并检查"]
~~~

稳定版仍可发布新功能。每次比较都要记录当时的新旧构建、配置与比较规则。若基线行为变了，负责人确认变更意图，让候选同步或记录获准的例外，再重跑受影响的路径。保存差异的负责人、复现输入与裁决依据，Agent 接到新记录时就可以判断是否已有任务在处理。反复出现的问题可以写成测试、lint (静态代码检查) 或合并检查。

只有当 token (词元) 和执行资源足够、Agent 能持续交出可运行且附有复现证据的补丁，并且交付速度超过团队复验与裁决的速度，瓶颈才会从编码转到验证与裁决。比如换行补丁在沙箱里很快就能验过，线上复验却要等一批含换行的可比任务，工程师也要有足够的时间裁定哪些差异可以保留。按每个阶段单位时间能处理多少条差异、各等了多久，决定同时开工多少。若大部分候选连构建或核心契约都过不了，即使有测试可跑，产出合格实现仍可能是最慢的一步。

## 拿到什么证据才交接生产职责？

准备放量时，冻结候选摘要、对照版本、配置、比较规则和放行门槛，再取一批未参与修补、选版或定门槛的样本做[独立验收](../../ai-engineering/evaluation-and-release/holdout-acceptance-and-paired-statistics.md#开发证据与独立验收)。验收人要看到各类任务的样本数和差异、未比较的范围、关键契约的检查结果，以及获准例外。重要的低频路径可以用单独计数的受控用例补足。

先让候选处理受控的生产冒烟任务，核对受理、领取、提交和下载。取消和重复投递另用覆盖真实写入边界的测试验证。首轮 canary (金丝雀) 才把少量真实任务在领取前分配给候选 worker，由它处理并提交正式结果。每个任务仍由领取与提交协议裁定哪次 attempt 有效。

看任务能否按时完成和下载，也按相近的任务规模复核每次导出的 CPU 开销。结果要能归到实际处理它的 worker 摘要。[worker 的切换单独控制](canary-rollout-and-rollback.md#HTTP%20入口放量管不到%20worker)，加流、保持和止损沿用[各轮放量的判定](canary-rollout-and-rollback.md#每一轮怎样判定：加流、保持、止损)。若还要改变写入权威或持久数据格式，读结果一致只提供读路径的证据。写入路径须按[结构变更的交接条件](canary-rollout-and-rollback.md#数据库结构怎样迁移才能回退：expand/contract)安排两版在兼容期内的读写。

全量后，在约定的回退窗口内保留[当前安全、兼容且有容量的回退目标](canary-rollout-and-rollback.md#回退前先确认目标当前安全、数据兼容、有容量)。全量窗口达标、旧 worker 的在途任务已处理完或交接、获准回退的版本也无需依赖待清理的数据和接口时，才退役对应资源。把处理任务的实际摘要与配置、观察时间窗、按版本的用户指标、代表性任务与回退条件留给值班人。一旦用户结果变坏，可以沿这些记录[定位事故并复验恢复](incident-diagnosis-and-recovery.md)。

## Anthropic 的 Messages API 迁移实例（2026-11-25）

2026 年 3 月，Anthropic 先让 Python 调用 Rust 写的输出解析器。团队报告 API CPU 用量下降约 8%–10%，每个输出 token 仍要跨 Python 和 Rust 三次，团队认为收益低于新增的复杂度和维护成本。随后，团队把模型调用前的请求处理与调用后的输出处理都迁到 Rust，图 2 的入口仍有一次 Python 到 Rust 的交接。Claude 大约一周写出了核心请求路径的首版。

原有约 700 条集成测试在进程内运行 Python API 和计费等替身，随实现一起移植后，审计找出逾 100 条被削弱的断言。4 月，Rust 的测试约 98% 通过，影子请求中最初只有约四分之一的输入匹配。前者按测试用例计数，后者按请求计数，一个常见差异就能影响大量请求。例如，Python 会把工具调用 JSON 里的 emoji 写成转义序列，Rust 保留原字符。解析 JSON 得到的值相同，拼入提示词的字节却不同。

团队逐步比较请求是否受理、设置、提示词等中间产物。模型只调用一次，两版处理同一份输出，限额和计费也只计一次。图 6 末尾标注的 `99.6%` 是当时参与比较的请求中输入匹配的比例，输出另行比较。样本从自有流量扩展到了更广的范围。图中的点按日计算，曲线用 7 日中位数，原文说明省略了六天数据。

团队给修复者差异位置、片段编号和长度等信息，客户请求和回复正文留在比较流程内。脚本每 10–30 分钟归组，由协调 Agent 分派新类型。修复者合成请求或模型回复，在沙箱里复现。输入检查无需调用模型，比较耗时不到一秒。工程师审查 pull request (拉取请求，PR) 后，再按模型和功能对照修复前后构建的 fingerprint 出现频率。

候选一度缺少搜索工具的说明。Agent 把说明复制进文件后通过了本地比较，工程师拒绝合入，因为 Rust 上线后需要从提供说明的服务取当前内容。团队记下这次裁决，后续出现不同 fingerprint 也能归到同一问题。重复出现的问题后来写成了测试、lint 和合并检查。例如改 Python 时，要同步改 Rust 或申请例外。

4 月开始用影子流量调试，9 月公开流量陆续迁到 Rust。团队称服务持续在线，功能开发也继续进行。图 15 比较了切换期间的观测值。一个区域的每请求 CPU 用量约降 70%，整个生产环境的每请求内存用量降逾 80%。较短窗口内，客户 Claude Code 请求等到首个输出 token 的耗时中位数约降 20%。在几乎所有这类请求仍由 Python 处理时，延迟就已出现过下降，图中的约 20% 指随后标出的两点之间。

团队把验证视为这次迁移的瓶颈。文章提到的「逾 80%」是到 2026 年 5 月时全公司合入代码中 Claude 编写的占比。迁移本身的编码分工、token 用量、人时和每轮放量门槛仍缺公开数据。

## 对照实例：Bun 用同一套测试检查两版（2026）

Bun 从 Zig 移到 Rust，原有 TypeScript 测试可以直接检查两版。六个平台的 CI (持续集成) 测试全过后，移植于 5 月 14 日合并。7 月的工程报告记载，合并前历时 11 天，token 用量按 API 价格折算约 16.5 万美元。报告称有 19 个已知回归，均已修复。其中一个回归来自发布构建去掉了 `debug_assert!` 里的表达式，导致热重载依赖图漏更新。首个正式发布的 Rust 版本是 8 月 20 日的 Bun 1.4。可以用独立测试检查两版的行为，也要用准备发布的构建核查关键路径。

> [!info]- 来源
> - **Messages API 的边界成本、测试与影子比较的分母、单次模型调用、差异修复与切流观测**。Lance Martin 等，Anthropic Engineering，2026-11-25 网页版，2026-12-01 核对。见 [§01 图 2 与全公司编码占比](https://www.anthropic.com/research/migrating-api-to-rust#incremental-or-all-at-once)、[§02 图 4–9](https://www.anthropic.com/research/migrating-api-to-rust#how-we-verified-the-migration)、[§03 图 10–14](https://www.anthropic.com/research/migrating-api-to-rust#verification-loops)、[§04 图 15–16](https://www.anthropic.com/research/migrating-api-to-rust#lessons-learned)。
> - **影子副本与生产结果的分工**（“线上差异怎样变成一条能重跑的证据？”）。Istio 1.32 *Mirroring* §Mirroring traffic to httpbin-v2，2026-12-01 核对。GitHub Engineering *Scientist: Measure Twice, Cut Once* §Caveats，2016-02-03 发布、2020-12-03 更新，生产使用限于读操作。[Istio](https://istio.io/latest/docs/tasks/traffic-management/mirroring/#mirroring-traffic-to-httpbin-v2)、[GitHub](https://github.blog/developer-skills/application-development/scientist/#caveats)
> - **含换行的 CSV 字段用双引号包住**（换行差异的修复）。IETF，[RFC 4180 §2 第 6 条](https://www.rfc-editor.org/rfc/rfc4180.html#section-2)。
> - **有可执行测试时，代码生成仍可能卡住迁移**（“多个 Agent 怎样同时修，负责人怎样复核？”）。最佳配置中 32.8% 的受测仓库翻译任务通过全部测试。Wang 等，arXiv v2，2025-12-16，§V-C、§VI-A 表 IV。[RepoTransBench](https://arxiv.org/html/2412.17744v2)
> - **读一致以后再逐步改变写入路径并移除旧存储**（“拿到什么证据才交接生产职责？”）。Stripe Engineering，2017-02-02，Part 2–4。[Online migrations at scale](https://stripe.com/blog/online-migrations)
> - **Bun 的独立测试、合并前投入、已修复回归和正式发版**。Jarred Sumner，2026-07-08，[CI 与合并](https://bun.com/blog/bun-in-rust#get-the-test-suite-passing-in-ci)、[Stats](https://bun.com/blog/bun-in-rust#stats)、[Porting mistakes](https://bun.com/blog/bun-in-rust#porting-mistakes)。[合并 PR](https://github.com/oven-sh/bun/pull/30412)（2026-05-14）、[Bun 1.4](https://bun.com/blog/bun-v1.4#we-rewrote-bun-in-rust)（2026-08-20）。
