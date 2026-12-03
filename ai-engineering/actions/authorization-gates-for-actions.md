# 模型提出 `create_issue` 后，应用要过哪几道关才能放行？

模型提出一张缺陷单草稿后，应用已经能[按工具契约读出仓库、标题和正文](tool-calls-are-requests.md)。真正开单前还有五个决定，涵盖本轮工具、调用者、凭据、草稿审批和执行环境。案例会走到真正发请求的那一步，并留下中断后可以查的记录。

## 案例：为 build 42 建一张缺陷单

本章沿用合成的诊断运行 `run-r42-6`。本地用户 `user-17` 属于租户 `team-4`，这次提出“解释 build 42 为什么失败，给 `build-service` 仓库准备一张缺陷单，提交前让我看”。日志服务提供证据，工单 API 属于另一个服务，用户在那里使用账号 `repo-owner-2`。

只读调用 `c1` 已取回日志。测试 `reject_empty_name` 预期 HTTP `400`，实际为 `200`，`unit-tests` 步骤的退出状态为 `1`。模型基于这份观察提出写入请求 `c2`。

~~~text
create_issue(
  repository_id = "build-service",
  title = "build 42：空名称测试未按预期拒绝请求",
  body  = "测试 reject_empty_name 预期 HTTP 400，实际 200。unit-tests 步骤的退出状态为 1。请维护者检查空名称输入的校验路径。"
)
~~~

普通表单由用户直接填写仓库和正文，提交时后端做[逐次授权](../../engineering-foundations/services/per-request-authorization.md#逐次授权的五步)。这里由模型拟稿，用户看到草稿时还没有提交。应用要记住用户批准的版本，之后才可以复核并发送。下图分开标出等待审批、登记发送意图和真正发出请求。

~~~mermaid
%%{init: {"flowchart": {"wrappingWidth": 320}}}%%
flowchart TD
    Req["c2 参数形状已校验"]
    Pre["依次检查前三关<br/>工具可见 · 用户与目标 · 工单 API 凭据"]
    G4{{"第四关<br/>这份草稿的审批状态？"}}
    Wait["保存草稿，等待决定"]
    G5{{"第五关<br/>能在获准的环境执行？"}}
    Recheck{{"按需刷新令牌<br/>发送条件仍成立？"}}
    Intent["在条件事务里登记发送意图"]
    Send["事务提交后，应用发写请求"]
    Stop["按 c2 记原因，停在发送前"]
    Req --> Pre -->|通过| G4
    Pre -->|有一项不过| Stop
    G4 -->|待审| Wait -->|收到决定| G4
    G4 -->|原稿获批| G5 -->|可以| Recheck -->|仍成立| Intent --> Send
    G4 -->|拒绝或批准失效| Stop
    G5 -->|无法执行| Stop
    Recheck -->|失效| Stop
~~~

等审批超时或用户取消时，这条写入也停在发送前。图中走到发送的一支用登录会话识别用户，靠授权记录取得凭据，再按审批记录核对获批草稿。调用和副作用还各有自己的编号。

## 应用里的五种身份记录各证明什么？

从 `user-17` 点开助手到第三方收到工单，应用用下面的五种记录回答不同问题。最容易混用的是第三方的访问委托和用户对草稿的确认。

| 记录 | 本例 | 能证明什么 | 不能证明什么 |
|---|---|---|---|
| 应用会话 | 本地账号 `user-17` 已登录，租户 `team-4` | 谁在应用里发起了任务 | 不授予任何第三方 API 权限；登录 cookie 不会变成工单 API 的令牌 |
| OAuth grant (授权) | `grantRef=g-31`，用户以 `repo-owner-2` 身份委托应用调用工单 API 建单 | 用户委托了哪个 API、哪些 scope (权限范围) | 每一次写入仍需检查目标和审批 |
| 运行与调用标识 | `runId=run-r42-6`；模型提出的调用 `c2`（模型 API 里叫 `call_id`，运行记录里存为 `tool_call_id`） | 这是哪次持久运行、模型提出的哪一个动作 | 不是凭据；`c2` 也不是外部去重键 |
| 动作审批 | 对“`build-service` + 标题 + 正文 + `c1` 证据”这份精确草稿的批准 | 用户看过并批准了这一份预览 | 内容或目标一变就失效；不授予任何 scope |
| 远端操作键 | `run-r42-6:create-issue:v1` | 接收端据此对这次副作用去重或查询 | 是否真能去重，由接收端的契约决定 |

应用会话怎样建立、OpenID Connect (OIDC) 身份令牌与访问 API 的令牌有什么区别，见[请求怎样带上可信的身份，浏览器又替服务守住哪些边界？](../../engineering-foundations/services/sessions-and-browser-boundaries.md)。

grant 记录保存本地用户和租户、已验证的第三方账号、目标 API、实际授予的 scope、到期与刷新状态以及凭据引用。真正的访问令牌另存于加密的凭据存储。运行或审批需要关联授权时，保存 `grantRef` 即可。应用查 `g-31` 就知道该用什么授权，也知道实际凭据该去哪里取。

## 第一关：`create_issue` 对本轮可见吗？

应用按任务决定本轮给模型开放哪些工具。用户只要求诊断时，不该开放任何写工具；这次用户明确要建单，应用才开放 `create_issue`。模型请求一个本轮没有开放的工具时，应用在解析工具名时就拒绝它，什么也不执行。

通用 HTTP 工具还得判断每个目标和方法是否属于建单任务。应用只提供 `create_issue` 这条受限路径，再按用户核验目标仓库。这是 least privilege (最小权限) 在[工具契约](tool-calls-are-requests.md#按任务边界设计工具契约)上的应用。

工具可见只说明模型可以提出这类请求，不说明每次请求都会被允许。Skill 能教模型“先查证再建单”的流程，但不注册工具、也不授予权限，这条边界见[什么时候该让模型决定下一步](when-the-model-decides.md)。

## 第二关：调用者对目标仓库有权吗？

应用从已认证的会话识别出 `user-17`。然后用自己的策略核对 `c2` 的目标是否属于 `team-4`、用户是否有权写这个仓库，以及把这张单写到这里是否符合本次请求。用户可能有权写两个仓库，本次任务只涉及 `build-service`。

工单 API 收到请求时，会按自己的数据核对 `repo-owner-2` 是否能写入 `build-service`。这是同一个用户在第三方的账号，它对不同仓库可能有不同权限。两次检查各自核对主体、目标、动作，详见[服务怎样逐次确认这个主体能对这份资源做这个动作？](../../engineering-foundations/services/per-request-authorization.md#逐次授权的五步)。

模型如果把目标改成用户无权写入的仓库，在这一关就会被拒绝。日志里的注入文字诱导模型这样做时，结果也一样，见[为什么提示注入防不住“模型听话”](prompt-injection-as-permission-confusion.md)。

## 第三关：凭据面向哪个资源，带哪些 scope？

应用要选能代表当前用户访问工单 API 的 access token (访问令牌)。这里的“资源”指接收凭据的 API。上一关的目标是这次要写入的具体仓库。

### 两条令牌链不能互换，也不能透传

同一 API 可复用仍有效且 scope 足够的令牌。日志服务和工单 API 则是两个资源，应用要分别查授权记录，选出给目标服务用的令牌。两条链的 authorization server (授权服务器)、资源标识和 scope 都可能不同。

| 调用 | 请求去向 | 随请求发送的令牌 | 资源服务器核验 | 应用核验 |
|---|---|---|---|---|
| `c1` 读 build 42 日志 | 日志 MCP server | `T_mcp`，面向日志 MCP 资源 | 令牌有效、scope 允许读、当前用户能读 build 42 | 调用前核对用户、运行和目标记录；结果配回 `c1` |
| `c2` 创建缺陷单 | 工单 API | `T_issue`，面向工单 API | 令牌有效、scope 允许建单、用户能向目标仓库写入 | 发送前核对实际仓库、正文和证据与已批准的草稿一致 |

资源服务器先验签发者与有效性，再依次核对服务、能力和业务记录。

- **audience (受众)** 对应接收令牌的服务。工单 API 只接受面向它的令牌。
- **scope** 划定可请求的能力，如读取构建或建单。
- **记录权限** 根据业务系统里的数据判断。工单 API 查 `repo-owner-2` 能否写 `build-service`。

两枚令牌都能按 Bearer (持有者令牌) 方式传输，仍需各自送到对应 API。若日志 MCP server 的后端还要访问别的服务，应取得适用于该服务的凭据。授权服务器支持时，client 可以在请求令牌时用 OAuth 的 `resource` 参数指明目标资源。

`T_mcp` 和 `T_issue` 只是本例给令牌起的名字。provider 可以发客户端无法解码的令牌，客户端按授权记录选取凭据，资源服务器核验收到的令牌。日志链的协议报文见[MCP 2026-07-28 怎样把工具从发现接到有权限的执行](mcp-protocol.md)。

### grant 怎样取得并绑定到本地用户？

如果还没有 `g-31`，应用先请用户在工单系统同意委托。浏览器把短效授权码带回应用，应用服务端兑换后再绑定账号。应用用 `state` 把回调接回原来的授权交易，用 Proof Key for Code Exchange (授权码交换证明密钥，PKCE)确认兑换方握有发起时保存的随机值。若同时接入多个授权服务器，还要核对回调来自哪个签发者。常用步骤见[授权码登录：每一步防什么](../../engineering-foundations/services/sessions-and-browser-boundaries.md#授权码登录：每一步防什么)。

图 1 从应用保存临时授权交易开始。通过回调和兑换的校验后，才得到可供 `c2` 引用的 grant。

![PKCE 交易校验、一次 code 兑换、provider 账号确认与 grant 绑定](resources/delegated-oauth-grant.svg)

1. **建交易。** 应用生成难以猜测的随机原值 `code_verifier`。S256 对原值做 SHA-256，再用无填充的 base64url 编码得到 `code_challenge`。应用保存原值、`state` 和预期的授权服务器，发送授权请求时用的是 challenge。
2. **去授权。** 浏览器带着 challenge、`state` 和所需 scope 跳到授权端点。用户登录工单系统并同意委托。
3. **验回调。** 授权服务器把一次性短效的授权码和 `state` 重定向回应用。服务端先把回调配回原交易并校验 `state`。若连接多个授权服务器，还要防 mix-up (授权服务器混淆)，可比对授权响应里的 issuer (签发者)标识，或为每个授权服务器用不同的回调地址。是否必须带 RFC 9207 的 `iss`，取决于所用机制和 provider 的能力。
4. **兑换一次。** 校验通过后，应用向原交易记录的 token endpoint (令牌端点)提交授权码和对应的 verifier。授权服务器须核对该 verifier 对应授权时收到的 challenge。`state` 匹配失败、issuer 不符或用户取消时，应用停止在兑换前。
5. **确认账号并绑定。** 兑换后，应用用 provider 支持的身份机制或已获授权的账户接口确认第三方账号是 `repo-owner-2`，然后才把它绑定到本地的 `user-17` 和 `team-4`，记下实际授予的资源和 scope，并加密保存凭据。回调本身不能当作已验证的账号。

RFC 9700 要求 public client (公开客户端)使用 PKCE，也建议 confidential client (机密客户端)使用。如果 provider 发放 refresh token (刷新令牌)，应用把它用于向原授权服务器换取新的访问令牌。

### 凭据只出现在哪里？

访问令牌从凭据存储取出后，只由发送代码放进工单 API 的 HTTPS 请求头 `Authorization: Bearer <T_issue>`。刷新令牌只交给原授权服务器的 token endpoint。日志、事件流和检查点用用户、租户、资源、scope、审批编号、摘要、操作键和结果状态关联动作。模型也只接触完成任务需要的字段，凭据留在执行路径内。

## 实例：scope 名字能说明什么？

实际授权范围要看 provider 文档和这次委托的授予结果。例如 Google Calendar 的两个 scope（2026-11-12 核对），`https://www.googleapis.com/auth/calendar.events.readonly` 只能读取日历事件，`https://www.googleapis.com/auth/calendar.events` 则包含查看和编辑。申请时要让用户知道这项授权实际允许什么。

对本例也一样，应用先确认 `g-31` 的实际 scope 覆盖建单，才能接下来请用户审核这次写入的具体内容。

## 第四关：用户批准的是不是这一份草稿？

若只保存“用户同意了”，用户就可能看见原标题，实际却发出了重生成的标题。应用保存待审版本，并把确认绑定到这份草稿。发送时凭绑定记录核对实际内容。

### 审批要让用户看到什么

用户要看到实际要写入的仓库、标题和正文，以及出错后怎样修正。界面还要展示这张单依据的 `c1` 观察，让用户能核对内容。本例的证据引用留在应用内，发给工单系统的是 `c2` 中的仓库、标题和正文。

> [!example] 本例的精确草稿
> 预览展示本章开头 `c2` 中的仓库 `build-service`、标题和完整正文，并并列显示 `c1` 的日志观察。`user-17` 可以对照正文里的预期、实际和步骤退出状态，批准这一份版本。

### 摘要把批准钉在内容上

应用先冻结仓库、标题、正文和证据引用。引用指向预览时那份 `c1` 结果。应用把这些字段作为一个版本保存，并计算 `payload_digest`（动作载荷摘要）。用户批准时，审批记录写下审批人、时间、决定和这个摘要。发送代码取回已保存的草稿，比对审批指向的版本，再用同一份正文组装请求。

用户改动正文就要保存新版本、计算新摘要并再次送审。运行受理时的 `request_digest`（原始请求摘要）只标识“解释失败并准备缺陷单”这项任务，审批记录用实际草稿的 `payload_digest`。

### 什么会让批准失效

审批还没答复时，运行停在待审。获批后，以下变化会让旧批准无法用于发送。原审批记录仍可供审计。

- **载荷**：标题或正文变了。
- **目标**：`repository_id` 变了。
- **证据**：`c1` 的观察被重读后不同，或其来源被撤回。
- **资格**：用户对仓库的权限、grant 的 scope、审批人的批准资格变了。
- **取消**：用户取消了这次运行。

草稿或证据变化要重新送审，资格或 grant 变化要重新核验授权后再取得有效批准，用户取消时停止发送。等待和超时怎样处理，见[用户断线、取消或要回答一个问题时，同一次运行怎样继续](../runs/disconnect-cancel-and-user-input.md)。

> [!info] 实例：Agents SDK 的审批暂停
> 固定的建单流程可凭待审草稿接续。若工具循环在多处都可能等审批，还要记下停在哪次调用。OpenAI Agents SDK 能在待审批工具处暂停，应用保存可序列化的 `RunState`，收到决定后从该状态续跑（文档核对于 2026-11-12）。应用仍负责核对获批内容、审批人和当前权限。

## 第五关：由谁在什么环境里执行？

`c2` 由应用里专门的发送代码处理。代码只能取已批准的草稿和对应的 grant，并按工单 API 的契约组装请求。模型提供的参数是草稿的输入，真正发送时以冻结的版本为准。

若要执行模型生成的命令或补丁，还要限定进程的文件和网络范围。应用需要同时满足业务授权和这一条请求的执行条件，详见[模型选到 shell 或文件工具后，由谁决定能否执行](coding-agent-harness.md)。

## 发送前为什么还要刷新凭据并复核？

定好执行者后，发送前还要复核。批准到发送之间，访问令牌可能过期，用户权限、任务范围和草稿也可能变化。应用对即将发出的版本重新检查任务是否仍允许该动作，并核对第二到第四关及取消状态。

**按需刷新。** 应用在发送前根据 provider 给的到期信息决定是否刷新。RFC 9700 要求 public client 的 refresh token 采用 sender constraint (发送方约束) 或 rotation (轮换)。采用轮换时，每次刷新都会签发新的 refresh token，旧的随之作废。因此本例按 grant 串行刷新，并可靠地更新秘密引用与版本号，以防并发刷新让新令牌被旧值覆盖。通用做法见[调用、刷新与三种撤销](../../engineering-foundations/services/sessions-and-browser-boundaries.md#调用、刷新与三种撤销)。

**刷新后复核。** 刷新成功只说明拿到了新令牌。应用仍要重新核对用户资格、grant、目标仓库、精确草稿的摘要、审批状态和是否取消，全部成立才进入发送。

**刷新失败。** provider 返回 `invalid_grant`、grant 已被撤回，或出现其他不可恢复的错误时，应用把 grant 标为“需要重新授权”，阻止所有尚未发出的写入，不退回去用应用登录 cookie 或别人的令牌。已经在途的写入和撤权后的恢复走另一套分支，见[用户撤权或令牌失效后，进行中的写入怎样安全恢复](../runs/revocation-and-reauthorization.md)。

## 放行之后，哪些记录交给主线四？

五道关全部通过后，应用在一笔条件事务里再次核对审批、grant 和取消状态，然后登记发送意图。事务提交后才发出请求。因此，如果运行在登记后崩溃，恢复者知道这笔请求可能已发，仍需查接收方的记录。下面是可以据以恢复的材料。

| 记录 | 本例字段 | 恢复时用来回答 |
|---|---|---|
| 获批草稿（不可变待审版本） | `runId=run-r42-6`、`tool_call_id=c2`、`repository_id=build-service`、标题、正文或其不可变引用、证据引用 `c1`、`payload_digest` | 原本要发出的到底是哪一份内容 |
| 审批记录 | 审批编号、审批人 `user-17`、决定时间、决定、所针对的 `payload_digest` | 这份内容是否被有资格的人批准过，现在是否仍有效 |
| grant 引用 | `grantRef=g-31`、目标资源（工单 API）、实际授予的 scope、秘密引用的版本；不含令牌 | 能否以用户名义继续写入或读取对账 |
| 发送意图 | `runId`、`tool_call_id=c2`、当前 attempt (执行代次)、操作键 `run-r42-6:create-issue:v1`、`payload_digest`、`grantRef` | 能否确定停在发送前，或需要凭原键查询接收方 |

这些就是主线四恢复时读取的权威状态。它们为什么必须由应用自己持有、各类标识怎样分层，见[一次 AI 运行断线或崩溃后，凭什么恢复](../runs/run-identity-and-authoritative-state.md)；发送意图之后请求超时、结果未知时怎样查清而不重复，见[退款请求超时后，怎样查清结果而不重复退款](../runs/external-writes-and-reconciliation.md)；用户撤权后进行中的写入怎样处理，见[用户撤权或令牌失效后，进行中的写入怎样安全恢复](../runs/revocation-and-reauthorization.md)。

若第五关执行的是本地命令，先看[代码智能体怎样限制执行进程](coding-agent-harness.md)。回到工单案例，接下来在日志里加入一行指令式文本，追踪模型提出额外动作后[应用在哪一关拦住它们](prompt-injection-as-permission-confusion.md)。

> [!info]- 来源
>
> 授权原则于 2026-11-12 对照 RFC 与 provider 官方文档复核。令牌期限和撤销传播随 provider 而异；Google 的 OAuth 与 Calendar scope 只作 provider 特定的例子。
>
> - **授权码与 PKCE、多授权服务器的 mix-up 防护、令牌受众限制、refresh token 的发送方约束或轮换**（第三关“grant 怎样取得并绑定到本地用户”、“发送前为什么还要刷新凭据并复核”）。IETF，[RFC 9700: Best Current Practice for OAuth 2.0 Security](https://www.rfc-editor.org/rfc/rfc9700.html)，2025-01，§§2.1.1、4.4.2、4.10.2、4.14。受众限制是对当前服务的建议，不保证所有 provider 用相同的令牌格式实现。
> - **PKCE 的授权码校验和 S256 编码、Bearer 令牌的请求位置**（“grant 怎样取得并绑定到本地用户？”“凭据只出现在哪里？”）。IETF，[RFC 7636](https://www.rfc-editor.org/rfc/rfc7636.html)（2015-09）§§1、4 与附录 A，[RFC 6750](https://www.rfc-editor.org/rfc/rfc6750.html)（2012-10）§2.1。
> - **授权响应中的 `iss` 参数及其校验**（第三关第 3 步）。IETF，[RFC 9207: OAuth 2.0 Authorization Server Issuer Identification](https://www.rfc-editor.org/rfc/rfc9207.html)，2022-03。
> - **面向特定资源请求令牌的 `resource` 参数**（第三关“两条令牌链不能互换”）。IETF，[RFC 8707: Resource Indicators for OAuth 2.0](https://www.rfc-editor.org/rfc/rfc8707.html)，2020-02，§§2–3；是否支持由授权服务器决定。
> - **MCP 资源的令牌受众与 `resource` 参数**（第三关的 `T_mcp` 一侧）。Model Context Protocol，[Authorization](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization)，2026-07-28 版，“Resource Parameter Implementation”。
> - **Google 的 refresh token 获取、`invalid_grant` 与撤销**（“发送前为什么还要刷新凭据并复核”）。Google for Developers，[Using OAuth 2.0 for Web Server Applications](https://developers.google.com/identity/protocols/oauth2/web-server)，“Offline access”“Refreshing an access token”“Token revocation”。Google 特定行为，不外推到其他授权服务器。
> - **Calendar scope 的读写范围**（“实例：scope 名字能说明什么”）。Google for Developers，[Choose Google Calendar API scopes](https://developers.google.com/workspace/calendar/api/auth)，确认 `calendar.events.readonly` 只读事件、`calendar.events` 可查看和编辑。
> - **高影响动作的独立策略检查与人工批准、最小工具与最小权限**（第一关、第四关）。OWASP GenAI Security Project，[LLM03:2026 Excessive Agency](https://github.com/GenAI-Security-Project/GenAI-LLM-Top10/blob/main/2026/final/LLM03_ExcessiveAgency.md)，2026 final，“Prevention and Mitigation Strategies” §§1–9。
> - **运行暂停、可序列化的审批状态与续跑**（第四关的 Agents SDK 实例）。OpenAI，[Guardrails and human review](https://developers.openai.com/api/docs/guides/agents/guardrails-approvals)，2026-11-12 核对；[Agents SDK for Python: Human-in-the-loop](https://openai.github.io/openai-agents-python/human_in_the_loop/)，`needs_approval`、`RunState` 与恢复流程。
