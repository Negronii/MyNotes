# 一次 HTTP 请求怎样从浏览器到达服务，又带回什么？

用户点开一份报表，页面要告诉他是读到了数据、访问被拒，还是连接出了问题。我们跟着这次 `GET` 走一遍，先看请求和响应约定了什么，再看请求怎样抵达服务，最后回到页面，判断收到的结果能不能用。

## 案例：账户报表服务里的一次读取

`user-17` 登录了账户报表服务，想打开标题为 `Service health` 的报表 42。服务把每家客户的数据放在各自的账户里，这里的账户也叫租户。`user-17` 是发起请求的 principal (主体)，是账户 `acct-17` 的成员，可以读取和导出报表，权限分别记为 `report:read`、`report:export`。本主线的主机、账户、权限和报文都是合成的教学数据。

| 主机 | 角色 |
| --- | --- |
| `https://reports.example.test` | 报表页面，以及专门服务这个页面的 Backend for Frontend (BFF)。浏览器先到这里，BFF 再把 `/v1/` 请求转发到 API 的同名路径 |
| `https://api.reports.example.test` | 报表 API，按账户保存报表并做最终授权 |

页面发出 `GET /v1/accounts/acct-17/reports/42`，目标和页面同源，也就是协议、主机和端口一致。浏览器自动附上会话 Cookie。BFF 用它找到这次登录保存在服务端的会话，再带着该会话关联的 API 访问令牌转发请求。API 确认 `user-17` 仍有权读取后，沿原路返回报表。

后续各章在这次读取上加条件：[缓存章](http-caching-and-conditional-requests.md)让浏览器带着已存版本回源验证；[会话章](sessions-and-browser-boundaries.md)说明 Cookie 和令牌怎样变成可信主体；[授权章](per-request-authorization.md)引入另一个账户的主体，看服务端怎样拒绝；[条件写章](conditional-updates-and-etags.md)让两位编辑者同时修改报表 42。导出报表那条异步路线从[未知结果章](deadlines-retries-and-unknown-outcomes.md)开始。

## HTTP 的含义和线上格式是两层

HTTP 先是一套语义：方法表达调用方想对目标资源做什么，目标 URI 标识资源，字段携带元数据，状态码说明这次处理的结果类别，正文承载资源的一种表示。这些含义由 RFC 9110 统一规定。HTTP/1.1、HTTP/2、HTTP/3 是三种线上格式，各自决定字段和正文怎样编码、一条连接上怎样并发多个请求。

同一个 `GET → 200 + JSON` 可以由三个版本中的任何一个承载，应用看到的方法、状态码和表示都一样。所以讨论“这个请求能否重试”“这个响应能否缓存”时，看的是语义层；讨论“丢一个包谁要等”时，才看版本和传输层。本章先讲语义，再讲连接，最后回到页面怎样判定结果。

## 请求怎样说明“想要什么”

下面用 HTTP/1.1 的文本格式展示这次请求。HTTP/2 和 HTTP/3 传输同样的语义，只是线上没有这段逐行文本：

~~~http
GET /v1/accounts/acct-17/reports/42 HTTP/1.1
Host: reports.example.test
Accept: application/json
Accept-Language: zh-CN, en;q=0.8
Cookie: __Host-session=<opaque-session-id>
~~~

页面只写了方法、路径和偏好；`Cookie` 由浏览器按 Cookie 规则附上，网页脚本不能自己设置这个字段。响应节选如下（省略 `Date` 等与本节无关的字段，缓存相关字段下一章再讲）：

~~~http
HTTP/1.1 200 OK
Content-Type: application/json
Content-Language: zh-CN
Content-Length: 134
Vary: Accept-Language

{"id":42,"title":"Service health","status":"ready","delivery":{"channel":"email","recipients":["reader@example.test"]},"note":"Draft"}
~~~

服务端返回按本次请求选定的一份 representation (表示)。例如浏览器要 JSON，服务端把报表组织成页面能用的 JSON，数据库里可能分开存着标题和交付设置。请求字段表达偏好，响应字段告诉客户端实际拿到了什么。上例的 `zh-CN` 表示这份表示面向中文读者，标题仍可以保留英文原文。

| 请求字段：调用方想要 | 响应字段：实际给了 | 说明 |
| --- | --- | --- |
| `Accept` | `Content-Type` | 媒体类型。请求若带正文，请求里的 `Content-Type` 描述的是请求正文 |
| `Accept-Encoding` | `Content-Encoding` | `gzip`、`br` 等内容编码；解码后仍是同一媒体类型 |
| `Accept-Language` | `Content-Language` | 自然语言；服务器不一定有首选语言的版本 |

`Vary: Accept-Language` 把语言偏好纳入缓存的匹配条件，下一章会用它判断能否复用这份响应。`Content-Length: 134` 是上面 JSON 的 UTF-8 字节数。本次 HTTP/1.1 响应在正文开始后数满 134 个字节就结束，接收方可以继续用同一条连接。

## 方法的两个性质：安全与幂等

浏览器可能提前读一份报表，客户端也可能在连接中断后再发一次请求。能不能这么做，要分别判断请求是否预期会改状态，以及重复执行会不会多产生一次业务效果。

- **safe method (安全方法)**：调用方预期它只读取，不改变目标资源的状态。服务端仍可以记访问日志一类的附带效果，但调用方不为它们负责。
- **idempotent method (幂等方法)**：同一请求重复执行多次，预期的服务器效果与执行一次相同。它不要求每次响应相同：第一次 `DELETE` 回 `204`，第二次回 `404`，资源最终都不存在。

| 方法 | 安全 | 幂等 | 备注 |
| --- | --- | --- | --- |
| `GET`、`HEAD` | 是 | 是 | 可被缓存、预取 |
| `PUT` | 否 | 是 | 正文描述成功后目标资源应呈现的状态；未提交的字段是否清空由资源契约决定 |
| `DELETE` | 否 | 是 | 重复删除不改变最终结果 |
| `PATCH` | 否 | 由补丁格式和 API 契约决定 | 见[条件写章](conditional-updates-and-etags.md#412%20之后客户端怎么办) |
| `POST` | 否 | 默认不保证 | 需要重放时，可由端点用 idempotency key (幂等键) 识别同一次操作 |

浏览器和爬虫可以预取安全方法。连接在读到响应前断开时，方法的幂等性可以作为自动重试的依据。对于 `POST` 这类默认不保证幂等的方法，客户端需要额外依据，例如该端点保证同一个幂等键在约定窗口内只受理一次。两次请求之间资源仍可能被其他操作修改。要查清上一次写入有没有提交，需要按原操作的标识回查。见[写请求超时后，怎样查清结果并安全重试？](deadlines-retries-and-unknown-outcomes.md)。

> [!info] HTTP 方法与 REST 不是一回事
> 如果每个服务都自定义方法和响应的含义，缓存和代理就得逐个适配。Fielding 提出的 Representational State Transfer (REST) 用一组架构约束支持各方独立演进，包括客户端与服务端分离、分层系统、可缓存、统一接口、可选的按需代码，以及无状态交互。这里的无状态指每次请求都带齐服务端解释它所需的交互上下文，服务端仍然保存报表等资源状态。本例面向浏览器的 BFF 采用服务端会话来保存登录上下文。
>
> 统一接口要求请求标识资源，通过表示操作资源，让消息足以说明自己的含义。客户端还可以从表示里的链接发现后续操作。比如界面从报表详情里找到导出入口，API 就能在约定的关系名不变时迁移地址。见 [API 契约章](api-contracts-errors-and-evolution.md#返回的链接能替客户端做什么)。调用双方总是一起发布且只需要少量专用操作时，也可以采用简洁的 Remote Procedure Call (远程过程调用，RPC) 接口。

## 字段只描述意图：认证、授权和 CORS 各管一段

请求字段说的是“想要什么”，“能不能拿”要另外判断，而且分三处判断：

- `Cookie` 或 `Authorization` 只携带认证信息。服务端据此确认请求代表谁，见[会话章](sessions-and-browser-boundaries.md)。
- 认出主体以后，API 还要按当前主体、账户和资源逐次检查这个动作是否允许，见[授权章](per-request-authorization.md)。路径里的 `acct-17` 和 `42` 是调用方选的值，不是权限证明。
- 页面脚本跨源读取响应时，浏览器按 Cross-Origin Resource Sharing (跨源资源共享，CORS) 规则检查目标服务是否允许把响应交给这个页面。报表权限仍由 API 判断。见[会话章的跨源读取一节](sessions-and-browser-boundaries.md#跨源读取：请求到达和响应可读是两件事)。

本例的请求与页面同源，发往 BFF，所以不涉及 CORS；认证和授权两步一步都不能少。

## 发到网络之前：四层快路径

页面调用 `fetch()` 后，浏览器先看本地能提供什么。Service Worker (服务工作线程) 或 HTTP 缓存可能直接交出响应。需要联网时，浏览器先找可用的旧连接，只有要建新连接时才需要目标地址。下图标出了各个判断点，也画出了本地交不出响应、新建连接时，经 BFF 到达 API 的两段 HTTPS 路径。

![页面 fetch() 依次经过 Service Worker、HTTP 缓存、连接池和 DNS，再建立连接，经 BFF 与第二段 TLS 到达 API；右侧标出各层命中时的短路和 TLS 证明与不知道的内容](resources/http-request-outbound-path.svg)

命中其中一层，不代表其他几层也命中。几点图上放不下：

- Service Worker 是页面注册的脚本，可以拦截、合成或继续转发请求；本例假设它原样转发。
- HTTP 缓存怎样决定复用、回源验证或走网络，见[下一章](http-caching-and-conditional-requests.md)。
- 本地没有仍有效的 DNS 缓存结果时，浏览器才会往上查。递归解析器可以用缓存回答，也可以沿 DNS 委派逐级查询。肯定和否定结果都有各自的缓存时限。查到地址时，按 DNS 记录的 time to live (生存时间，TTL) 限制缓存可复用这条记录多久。

连接和地址记录的生命周期互不约束：连接关闭后地址可能仍在缓存里；DNS 记录过期也不要求关闭现有连接。

> [!info] 资源提示提前准备的是哪一层
> 浏览器通常发现资源后才调度它。关键字体若要等 CSS 下载并解析才被发现，会晚一轮进入请求队列。HTML 的资源提示让页面提前做上面某一层的工作。`preload` 尽早取得当前页面确定要用的关键资源；`prefetch` 以低优先级准备后续导航可能用到的资源；`preconnect` 提前解析域名并建立连接；`dns-prefetch` 只提前查域名。浏览器按自身策略处理提示。提前请求占用带宽，提前建连也占用连接；资源本来就会很早被发现，或用户很少走到那一步时，按需调度更合适。
>
> ~~~html
> <link rel="preload" href="/fonts/main.woff2" as="font" crossorigin>
> <link rel="prefetch" href="/next-page.js">
> <link rel="preconnect" href="https://assets.example.test">
> <link rel="dns-prefetch" href="//assets.example.test">
> ~~~
>
> 后两条假设页面确实会直连一个静态资源主机。报表 API 由 BFF 调用，浏览器预连 API 主机用不到那条连接。

## 建立连接：TCP、QUIC 与版本协商

没有可复用的连接时，浏览器要新建一条。HTTP/1.1 和 HTTP/2 跑在 TCP 上，HTTP/3 跑在 QUIC 上。

**TCP 给应用一条有序、可靠的字节流。** 建连时客户端发 SYN 同步初始序号，服务端回 SYN-ACK 确认并给出自己的初始序号，客户端再回 ACK。这条字节流不保留消息边界：一次 `write()` 不对应对端的一次 `read()`。所谓“粘包”，其实是把字节流误当成了消息队列；应用协议必须自己用长度、分隔符等规则划分消息。关闭时两个方向可以分别结束，一方关闭发送后另一方仍能继续发数据，所以常见的“四次挥手”图不代表每次都恰好有四个独立报文。

一条连接可以承载报表和图片两组独立的请求与响应，每组都有自己的 stream (流)。HTTP/2 把不同流的数据一起放进 TCP 的同一条有序字节流，所以一个 TCP 数据段丢失时，别的流也可能等重传。QUIC 在 UDP 上建连，分别整理每个流内的字节顺序，并把 TLS 1.3 密钥协商并入建连。下文会对照同一次丢包在两种承载方式下的结果。

**版本靠协商确定。** HTTPS 上的 HTTP/2 通过 TLS 的 ALPN（Application-Layer Protocol Negotiation）选出 `h2`。HTTP/3 端点通常由 `Alt-Svc` 等方式告知，浏览器随后尝试 QUIC；若网络阻断 UDP，客户端应退回 TCP 上的版本。复用连接时，这些步骤都已在早先完成。

传输层只负责把字节可靠地送到对端。它不验证用户身份，不做授权，也不能确认一个超时的业务操作是否已经提交。

## TLS 证明什么

HTTP 直接走明文 TCP 时，网络上的中间节点可能读到或篡改请求。对报表读取而言，请求里的会话 Cookie 和响应里的账户数据都需要保护。HTTPS 保留 HTTP 的请求与响应语义，把这段流量交给 TLS。建立连接时要协商密钥并验证证书，也要维护服务身份。只用合成数据的本地协议示例仍可用明文走通。

- **证明了什么。** 浏览器验证服务器证书中的身份与访问的主机名相符，并且握手成功之后，TLS 保护这条连接上后续应用数据的机密性和完整性。证书身份匹配说明客户端连到了预期的服务端。
- **依赖什么。** 证书撤销状态取决于客户端采用的机制及其数据新鲜度，例如浏览器自己分发的撤销列表；不能假设浏览器在每个请求上都实时查询撤销状态。
- **不知道什么。** TLS 不知道这次请求代表 `user-17`，也不判断报表 42 属于哪个账户。HTTPS 完全正常时，BFF 仍须验证会话，API 仍须逐次授权；本例两段 TLS 各自只证明自己那一跳，API 靠 BFF 附上的访问令牌知道请求代表谁（见上文去程图）。
- **失败长什么样。** 证书错误、主机名不匹配或握手失败时，根本没有 HTTP 响应：浏览器终止连接或显示证书错误，页面得到的是网络错误，不是 API 返回的 `500`。

### 0-RTT 早期数据可以被重放

用 TLS 1.3 的会话恢复来建立新连接时，客户端通常先等服务端的握手消息，再发报表请求。双方支持时，可以把请求作为 0-RTT（zero round-trip time）early data (早期数据) 随首批握手消息发送。若早期数据被接受，就少等一次网络往返，代价是请求可能被重放。在缺少服务端额外信息时，HTTP 客户端只能提前发安全方法的请求。服务端可推迟处理、部署防重放措施，或回 `425 Too Early`，让客户端在握手完成后重发。有不可重复的副作用时，先等正常握手。业务重试仍要按[未知结果的约定](deadlines-retries-and-unknown-outcomes.md)去重和回查。

## 三个 HTTP 版本怎样承载同一请求

连接就绪后，请求按协商出的版本编码发出。三个版本都能表达本例的 `GET`、目标 URI、协商字段和响应状态；区别在帧格式、一条连接上怎样并发，以及丢包时谁要等。

![同一 HTTP 语义在 HTTP/1.1、HTTP/2、HTTP/3 中的帧与传输承载](resources/http-version-layers.svg)

- **HTTP/1.1** 用文本起始行和字段，正文本身可以是二进制。消息有没有正文、正文在哪里结束，由方法、状态码、`Content-Length`、分块传输编码或关闭连接等规则确定。持久连接可以复用，但没有流多路复用：流水线可以连发多个请求，服务器仍须按请求顺序返回响应，前一个响应慢，后一个就得等。客户端也可以开多条连接并发。持久连接只复用请求—响应通道，不意味着服务端能在没有请求时主动推送响应。
- **HTTP/2** 把字段块和正文装进二进制 `HEADERS`、`DATA` 等帧，用流 ID 区分并发的请求—响应，用 HPACK 压缩字段块。不同流的帧在同一条 TCP 连接上交错，应用不必等前一个响应结束。它有逐流和整条连接两级流量控制，额度耗尽时相应的发送等待补额。但 TCP 要求按字节序交付：较早的段丢失时，后面已到的字节也要等重传补齐，这条连接上的多个 HTTP/2 流可能一起停住。
- **HTTP/3** 保持同一语义，把帧放到 QUIC 流上，用 QPACK 压缩字段块。QUIC 对每条流单独做可靠交付和流量控制，连接总量也有额度；拥塞控制则由整条连接共享。

![同一连接丢失一段数据时，HTTP/2 与 HTTP/3 中哪些流要等待](resources/http-head-of-line.svg)

图中 HTTP/2 一侧，携带图片数据的 TCP 片段 2 丢失。即使 TCP 已收到片段 3 里的报表字节，也要等片段 2 补齐才会交给 HTTP/2。换成 HTTP/3，图片流留着缺口，报表流的数据和结束标志 FIN 已经到齐。图还假设解码报表字段所需的 QPACK 表项已经收到，也就是接收端读得懂字段块里引用的压缩表项。在这些条件下，报表可以先交付。若报表自身缺数据或压缩表项，它仍需等缺失部分。两个流也仍共享同一条连接的发送能力。

这里有两种不同层次的 head-of-line blocking (队头阻塞，HOL)：HTTP/1.1 流水线的等待来自应用协议要求按序响应；HTTP/2 的跨流等待来自共享 TCP 的按序交付。

HTTP/3 需要客户端、服务端和网络路径都支持 QUIC。单个请求走一条已建好的连接时，本例的跨流等待原本就不存在。实际延迟还取决于流数、丢包和连接能否复用。

## 消息在哪里结束：分帧、内容编码与应用消息

报表详情只有一段 JSON，读完整个正文就可以解析。若同一个响应持续传输多条报表进度，客户端则要在响应结束以前逐条解析。下表沿着接收顺序，区分怎样读完 HTTP 消息、怎样解开压缩、怎样从解码后的内容分出一条事件。

| 层次 | 例子 | 回答的问题 |
| --- | --- | --- |
| HTTP 消息分帧 | HTTP/1.1 的 `Content-Length` 或 `Transfer-Encoding: chunked`；HTTP/2 最后一个 `HEADERS` 或 `DATA` 帧上的 `END_STREAM`；HTTP/3 中 QUIC 流发送方向的 FIN | 这条 HTTP 消息到哪里结束 |
| 表示的内容编码 | `Content-Encoding: gzip`、`br` | 正文是否压缩过；解码前后媒体类型相同 |
| 应用消息边界 | SSE 的空行、WebSocket 的消息、自定义长度前缀 | 应用自己的一条事件或记录到哪里结束 |

HTTP/2 和 HTTP/3 不使用 HTTP/1.1 的 transfer-coding；它们的 `DATA` 帧也不一定代表响应结束。TCP 的字节流边界、QUIC 的流边界都不是 SSE 或 WebSocket 消息的边界，应用协议要自己解释帧、分隔符或事件。持续推送的消息怎样切分，见[实时通道支线](real-time-channels-and-resume.md)。

## 状态码只描述这一次请求

服务端（本例是 API，经 BFF 转回）完成认证和授权，读取资源，再选择状态码和表示。状态码只给出这次 HTTP 请求的结果类别，不描述整个业务生命周期，也不代表正文已经完整到达。

| 类别与常见含义 | 需要留意 |
| --- | --- |
| **`1xx`** 中间信息，如 `100 Continue` | 不是最终结果 |
| **`2xx`** `200` 返回当前表示；`201` 已创建资源；`202` 已受理、尚未完成 | `202` 不说明作业会成功，受理语义见[耗时任务怎样被持久受理？](durable-job-acceptance-and-outbox.md) |
| **`3xx`** 如 `304` 表示条件请求可复用已存表示 | `304` 没有正文，只用于条件 `GET`/`HEAD` |
| **`4xx`** `400` 请求无效；`401` 缺少或无效凭据；`403` 拒绝；`404` 不存在或按策略隐藏；`409` 冲突；`429` 请求过多 | `401` 必须带适用的 `WWW-Authenticate` 质询；`403` 与隐藏式 `404` 的选择见[授权章](per-request-authorization.md) |
| **`5xx`** `500` 未预期的服务端错误；`502` 上游响应无效；`503` 暂时不能处理；`504` 网关等上游超时 | 它们来自服务端或网关；客户端自己等到超时，没有任何状态码 |

本例中，`user-17` 仍有权限时，API 回 `200` 和上面的表示；请求没有带有效凭据时回 `401` 加 `WWW-Authenticate`。各错误怎样写成可判定的正文、多个错误同时成立时先报哪个，见 [API 契约章](api-contracts-errors-and-evolution.md)。

## 页面什么时候才算拿到结果

页面收到 `fetch()` 交出的 `Response` 时，已经能读状态和响应头。`404`、`500` 也会交出 `Response`，所以代码先查 `response.ok` 或 `status`，再读正文。报表即使回了 `200`，读正文时断线或拿到不合法的 JSON，页面也还没有可显示的数据。TLS 握手失败或浏览器不允许脚本读取响应时，`fetch()` 会直接拒绝。完整规则见 [fetch 履行不等于请求成功](../../frontend/javascript/promises-and-async-functions.md#fetch%20履行不等于请求成功)。其他客户端各有判定点。Axios 默认按 `validateStatus` 决定哪些状态进入错误分支。使用 XMLHttpRequest 时，即使触发了 `load`，也要再检查状态码。

## 下一步：这份 200 能不能被缓存复用？

页面现在拿到了报表 42 的 `200` 和完整 JSON。用户第二次打开同一份报表时，浏览器也许还存着这份响应。接下来要判断能否直接用旧副本，以及服务端什么时候需要重新确认版本和访问权。见[一份 HTTP 响应什么时候可以直接复用，什么时候必须回源确认？](http-caching-and-conditional-requests.md)。

> [!info]- 来源
> - HTTP 语义、表示与内容协商、方法的安全与幂等性及自动重试、状态码、`401` 质询（“HTTP 的含义和线上格式是两层”“请求怎样说明‘想要什么’”“方法的两个性质”“状态码只描述这一次请求”）：[IETF RFC 9110, HTTP Semantics](https://www.rfc-editor.org/rfc/rfc9110.html)，2022-06，§3、§6–§9（§9.2.1–§9.2.2）、§11.6.1、§12、§15；核对于 2026-11-12。
> - HTTP/1.1 消息语法、正文定界、持久连接与流水线：[IETF RFC 9112](https://www.rfc-editor.org/rfc/rfc9112.html)，2022-06，§2、§6、§9；HTTP/2 流、帧、流量控制与 TCP 队头阻塞：[IETF RFC 9113](https://www.rfc-editor.org/rfc/rfc9113.html)，2022-06，§1、§3–§6；HTTP/3 与 QUIC 流的映射：[IETF RFC 9114](https://www.rfc-editor.org/rfc/rfc9114.html)，2022-06，§1–§4。均核对于 2026-11-12。
> - HPACK：[IETF RFC 7541](https://www.rfc-editor.org/rfc/rfc7541.html)，2015-05，§1–§2；QPACK 与动态表阻塞：[IETF RFC 9204](https://www.rfc-editor.org/rfc/rfc9204.html)，2022-06，§1–§2.1.2。
> - TCP 建连、字节流与半关闭（“建立连接”）：[IETF RFC 9293](https://www.rfc-editor.org/rfc/rfc9293.html)，2022-08，§3、§3.5–§3.6.1；QUIC 流与流量控制：[IETF RFC 9000](https://www.rfc-editor.org/rfc/rfc9000.html)，2021-05，§2–§4；连接级拥塞控制：[IETF RFC 9002](https://www.rfc-editor.org/rfc/rfc9002.html)，2021-05，§7；QUIC 中的 TLS：[IETF RFC 9001](https://www.rfc-editor.org/rfc/rfc9001.html)，2021-05，§4–§5。均核对于 2026-11-12。
> - TLS 1.3 的握手认证、数据机密性与完整性、早期数据重放（“TLS 证明什么”“0-RTT”）：[IETF RFC 9846, TLS 1.3](https://www.rfc-editor.org/info/rfc9846/)，2026-07，§1.2、§2、§4.5、§5.2、§8；该版本已取代 RFC 8446。服务身份与访问名称匹配：[IETF RFC 9525](https://www.rfc-editor.org/rfc/rfc9525.html)，2023-11，§1.1、§6；证书撤销没有通用的完整高效检查方案：[IETF RFC 9325](https://www.rfc-editor.org/rfc/rfc9325.html)，2022-11，§7.5；浏览器端撤销数据的一个实例：[Chromium CRLSets](https://www.chromium.org/Home/chromium-security/crlsets/)。HTTP 早期数据与 `425 Too Early`：[IETF RFC 8470](https://www.rfc-editor.org/rfc/rfc8470.html)，2018-09，§2–§5。均核对于 2026-11-12。
> - DNS 委派与解析器缓存（“发到网络之前”）：[IETF RFC 1034](https://www.rfc-editor.org/rfc/rfc1034.html)，1987-11，§4–§5；DNS 负缓存：[IETF RFC 2308](https://www.rfc-editor.org/rfc/rfc2308.html)，1998-03，§3–§5。
> - Fetch 的 Service Worker、HTTP 缓存与连接获取分层，脚本不能设置 `Cookie`：[WHATWG Fetch Standard](https://fetch.spec.whatwg.org/)，Living Standard，2026-10-19 版，核对于 2026-11-12。XMLHttpRequest 事件：[WHATWG XMLHttpRequest Standard](https://xhr.spec.whatwg.org/)，Living Standard，2026-11-11 版；Axios 非 2xx 与 `validateStatus`：[Axios Handling Errors](https://axios-http.com/docs/handling_errors)，核对于 2026-11-12。
> - `429 Too Many Requests`：[IETF RFC 6585](https://www.rfc-editor.org/rfc/rfc6585.html)，2012-04，§4。资源提示：[WHATWG HTML Living Standard, Link types](https://html.spec.whatwg.org/multipage/links.html#linkTypes)，§4.6.8.5、§4.6.8.18–§4.6.8.20，核对于 2026-11-12。
> - REST 约束（callout）：[Roy T. Fielding, Architectural Styles and the Design of Network-based Software Architectures](https://www.ics.uci.edu/~fielding/pubs/dissertation/rest_arch_style.htm)，2000，第 5 章。
