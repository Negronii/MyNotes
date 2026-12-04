# 请求怎样带上可信的身份，浏览器又替服务守住哪些边界？

上一章里，报表 42 回源验证时，浏览器带回了 Cookie。要用它认出 `user-17`，BFF 必须能查到当时怎样建立会话、会话里登记了谁。我们先回到登录的那一刻，再顺着 Cookie 找到 BFF、顺着访问令牌到 API。后半章沿同一条路径看浏览器的安全边界，为下一章的资源授权留下可信的请求主体。

## 会话与令牌：谁在请求

### 登录涉及的四种凭据

独立的报表站点可以验证本地密码后建会话。几个应用共用登录时，可以把认证交给同一个 Identity Provider (身份提供方，IdP)。本例的 IdP 是 `https://idp.identity.test`，BFF 以 `reports-bff-client` 的 client ID 注册。用户先去 IdP 登录，BFF 取回结果并建站内会话。日常调用时，浏览器只需带 Cookie，BFF 自己向 API 出示凭据。应用要维护外部身份与本地用户的绑定，登录也依赖 IdP 可用。

用户通过 OAuth 2.0 委托 BFF 访问报表 API。BFF 用代表这份 OAuth grant (授权委托) 的授权码换取 Access Token (访问令牌)，实际授予的 scope (授权范围) 限定令牌可用于哪些访问。OpenID Connect (OIDC) 在这一流程上再交给 BFF 一份 ID Token (身份令牌)，让它核实 IdP 的认证结果。按登录、读报表和续期的顺序看，四种凭据各有接收方。

| 凭据 | 谁持有、发给谁 | 这一步能继续做什么 |
| --- | --- | --- |
| ID Token | 登录时由 IdP 交给 BFF | BFF 核实用户身份，绑定本地用户并建立会话 |
| 会话 Cookie | 浏览器随请求发给 `reports.example.test` | BFF 找回该用户仍有效的服务端会话 |
| Access Token | BFF 用 `Authorization: Bearer …` 发给 API | API 验证令牌，得到请求主体和令牌允许的范围，然后检查这份报表的权限 |
| Refresh Token (刷新令牌) | 由 BFF 保管，用于 IdP 的令牌和撤销端点 | Access Token 到期时，用它换取新令牌 |

### 服务端会话 Cookie 怎样设计

登录成功后，BFF 生成一个新的随机会话 ID，在服务端保存会话记录，再让浏览器以后带回这个 ID：

~~~http
Set-Cookie: __Host-session=<random-opaque-id>; Path=/; Secure; HttpOnly; SameSite=Lax
~~~

会话 Cookie 的设计规则在全领域以这里为准：

| 规则 | 做法 | 理由 |
| --- | --- | --- |
| ID 只是查找键 | 用密码学安全随机数生成器生成，至少 128 位熵；不含 `user-17`、角色或账户 | 身份和权限存在服务端，不能从 ID 解码或伪造 |
| `__Host-` 前缀 | 要求同时带 `Secure`、`Path=/`，且不带 `Domain` | Cookie 只属于设置它的主机，子域不能扩大或覆盖它的作用域 |
| `Secure` | 只经 HTTPS 发送 | 不在明文链路上暴露 |
| `HttpOnly` | 脚本不能通过 `document.cookie` 读取 | 挡住 XSS 直接读值；挡不住脚本借浏览器发请求 |
| `SameSite` | 本例用 `Lax` | 限制部分跨站请求携带 Cookie。站点的含义和本例的防伪校验见[Cookie 自动发送时，怎样防止伪造变更？](#Cookie%20自动发送时，怎样防止伪造变更？) |
| 有 Cookie 不等于已认证 | 每次请求都查服务端记录的过期时间、撤销状态和账户状态 | Cookie 只是 HTTP 字段，也可以装偏好一类的非身份数据 |
| 权限变化时换 ID | 登录成功、密码重置、权限等级变化时销毁旧 ID、签发新 ID | 防会话固定：攻击者预先塞给浏览器的匿名 ID 不能在登录后继续有效 |
| 超时由服务端执行 | 空闲超时和绝对超时都记在服务端 | 浏览器端的过期时间可被篡改或复制 |
| 退出先撤服务端 | 先撤销服务端会话记录，再让浏览器删 Cookie | 删 Cookie 只停止以后的自动发送，已被复制的旧 ID 要靠服务端拒绝 |

这个 Cookie 由 `reports.example.test` 设置并只限该主机，浏览器不会把它发给 `api.reports.example.test`。它只认证到 BFF；BFF 从服务端会话取出 API 访问令牌，再由自己调用 API。

### Bearer 令牌：不透明令牌与 JWT

bearer token (持有者令牌) 可以被持有人拿来向 API 发请求，是否准许仍由 API 校验。用不透明令牌时，要靠状态查询确认它是否仍有效。若频繁查询的往返和对 IdP 的依赖难以接受，且允许撤销延迟，可以改用 API 能本地验证的签名令牌。

- **不透明令牌**：API 调 introspection（令牌状态查询）询问 IdP。API 往往缓存查询结果；缓存越久，撤销后令牌仍被接受的窗口越长。
- **JWT（JSON Web Token）**：API 离线验证签名和声明，不必每次回 IdP。验证项包括受信密钥、允许的算法、`iss`、`aud`、令牌用途、有效期和 scope。代价是已撤销的 JWT 通常会一直被接受到过期，除非 API 另做撤销查询或拒绝列表。

JWT 是一种声明格式，不是“已验证身份”的同义词。签名只证明声明没被篡改、由受信签发者签出；载荷通常可被任何人读取，签名不提供保密性。只做 Base64URL 解码不是验签。ID Token 和 Access Token 即使都是 JWT，也要各自检查自己的受众和用途，不能互换使用。

### BFF 还是浏览器内客户端

页面脚本可以直接拿令牌调用报表 API。它是 public client (公开客户端)，在用户设备上无法保守静态密钥，须采用[授权码与 PKCE 校验](#授权码登录：每一步防什么)。同源恶意脚本可从 `localStorage` 读走 bearer 令牌，并带出浏览器使用。改存内存能减少持久暴露，但恶意脚本仍可能借应用发起请求。若 IdP 签发 Refresh Token，须把它绑定到客户端实例持有的密钥，或每次使用时轮换。

本例让 BFF 保存 Access Token 和 Refresh Token。浏览器带会话 Cookie，BFF 查会话后才把 Access Token 附到固定的 API 请求上。API 沿用原来的验证和授权规则。这样页面脚本拿不到令牌，每个 API 请求则多经一次转发。BFF 还要维护会话、刷新令牌，并限制可代理的主机、路径和方法。恶意同源脚本仍可借会话发请求，基于 Cookie 的会话也需要 CSRF 防护。若只能托管静态页面，且 API 支持浏览器直连，也可以采用公开客户端，但要评估令牌暴露的风险。

### 授权码登录：每一步防什么

早期浏览器应用用 implicit grant (隐式授权) 从授权回调直接取得 Access Token，省去向 Token Endpoint 兑换的往返。令牌若从浏览器泄露，在有效期内就可能被重放。授权码流程保留浏览器跳转，回调返回短期、一次性的授权码（code），令牌在兑换时才交付。公开客户端没有静态密钥，授权码若泄露，也必须能验证兑换来自本次发起者。Proof Key for Code Exchange (授权码交换证明密钥，PKCE) 让客户端在发起时提交随机值的摘要，兑换时再出示原值。应用因此要维护这份短期登录状态。公开客户端须采用 PKCE，本例的 BFF 是 confidential client (机密客户端)，在客户端认证之外也用 PKCE 将授权码绑定到这次事务。

先看浏览器和 BFF 各带回了什么。浏览器负责把用户带到 IdP，再把一次性的 code 带回 BFF。BFF 从服务端向 IdP 的 Token Endpoint 兑换令牌，浏览器最后只收到本站的会话 Cookie。图中的三个随机值分别核对三个交接点。`state` 连起发起登录的浏览器事务和回调，`code_verifier` 是兑换时要出示的原值，`nonce` 让 BFF 能确认 ID Token 对应这次认证。图中编号与下文逐步对应。

```mermaid
%%{init: {"sequence": {"width": 170, "actorMargin": 30, "mirrorActors": false}}}%%
sequenceDiagram
    participant B as 浏览器
    participant F as BFF
    participant A as IdP 授权端点
    participant T as IdP Token Endpoint
    B->>F: 访问登录入口
    Note over F: ① 建事务记录：<br/>state、nonce、<br/>code_verifier、预期 iss、<br/>精确回调地址、未使用标记
    F-->>B: ② 302 到 IdP<br/>Set-Cookie: __Host-oidc-tx<br/>参数：code_challenge（S256）、<br/>state、nonce、redirect_uri
    B->>A: 授权请求
    Note over B,A: 用户在 IdP 完成认证
    A-->>B: 302 到回调：code、state、iss
    B->>F: ③ GET /oidc/callback<br/>（code、state、iss）<br/>带 __Host-oidc-tx
    Note over F: iss 精确等于预期；<br/>凭 Cookie 找到事务；<br/>原子条件更新：state 匹配、<br/>未过期、未消费 → 已消费
    F->>T: ④ code、code_verifier、<br/>相同 redirect_uri、<br/>客户端认证
    Note over T: code 未用过，<br/>绑定本 client 与回调，<br/>PKCE 匹配
    T-->>F: ID Token、Access Token<br/>（可能还有 Refresh Token）
    Note over F: ⑤ 验证 ID Token（含 nonce），<br/>按 (iss, sub) 绑定 user-17
    F-->>B: ⑥ Set-Cookie: __Host-session<br/>（全新 ID）<br/>销毁匿名上下文<br/>与登录前的会话 ID
```

图上没写出的条件，以及每一步防的是什么：

1. **开始事务。** 签发者、各端点、client ID 和回调 `https://reports.example.test/oidc/callback` 都来自受信配置。BFF 给浏览器一个短期的 `__Host-oidc-tx` Cookie，属性为 `Path=/; Secure; HttpOnly; SameSite=Lax`。它是查询本次事务的键。IdP 会用跨站的顶层 `GET` 把浏览器带回这个地址，`Lax` 允许 Cookie 随回调带回。
2. **发起授权。** 对 32 个新随机字节做无填充 Base64URL 编码，得到 43 字符的 `code_verifier`。BFF 保留它，并送出摘要 `code_challenge = BASE64URL(SHA-256(ASCII(code_verifier)))` 和 `code_challenge_method=S256`。省略该方法时，RFC 7636 默认使用 `plain`。请求还带 `response_type=code`、`client_id` 和 `scope=openid reports.read`，其中 `reports.read` 申请读取报表 API 的 scope，账户成员关系仍由 API 核实。
3. **回调校验。** 从 `__Host-oidc-tx` 找到未过期的事务。把回调的 `iss` 与事务里预先记录的签发者比对，以免将一个授权服务器的 code 送给另一个服务器兑换。本例的 IdP 声明支持 RFC 9207，错误响应也须带 `iss`。核对 `state` 后用条件更新把事务由未使用标记为已消费，阻止两个并发回调同时进入兑换。校验失败就在这里结束。
4. **兑换 code。** 经已验证的 TLS 连接调用 Token Endpoint，发送 `grant_type=authorization_code`。截获 code 的人没有 verifier，兑换不了。
5. **验证身份并绑定账户。** 逐项规则见下一小节；防的是 ID Token 被替换或重放。
6. **建立新会话。** 服务端保存身份、会话 ID、有效期与 API grant 的关联；全新的会话 ID 防会话固定。

当客户端接入多个授权服务器时，发起授权就要把预期签发者与该浏览器事务绑定，以防 mix-up (授权服务器混淆)。回调到达后，先核对授权响应里的签发者标识是否与预期一致，例如上面的 RFC 9207 `iss`。无法用这类机制时，可为每个签发者登记不同的回调地址，再核对实际收到回调的地址是否与预期签发者的地址一致。校验失败就结束流程。校验通过后，到与预期签发者绑定的令牌端点兑换授权码。

RFC 9700 允许在确认授权服务器支持 PKCE 时，用 PKCE 防护回调的 Cross-Site Request Forgery (跨站请求伪造，CSRF)。本例仍显式检查 Cookie、`state` 和 `nonce`。报表业务请求进入变更处理器之前，还有[独立的 CSRF 校验](#Cookie%20自动发送时，怎样防止伪造变更？)。

回调端点要尽量小。授权响应里的 code 可能留在浏览器历史、代理日志或 Referer 里，所以回调页不加载第三方脚本、图片和链接，设置 `Referrer-Policy: no-referrer`，日志不记录 code、`state`、令牌或 Cookie，成功后立即转到不含敏感参数的固定页面。若要回到用户原来的路径，只接受服务端允许的站内路径，不能形成开放重定向。固定回调、一次性 code、PKCE 和事务过期缩短了泄漏后的可用时间，但“浏览器绝不会留下回调 URL”不是可依赖的保证。

### 验证 ID Token 并绑定本地账户

第 5 步在使用 ID Token 中的身份之前，按 OIDC 规则逐项验证：

- 签名和受信算法；
- `iss` 精确等于 `https://idp.identity.test`；
- `aud` 只含 `reports-bff-client`（另一部署若允许额外受众，必须逐个列入信任配置，其他值一律拒绝）；
- 有效期，以及与事务记录相同的 `nonce`；
- 若请求带了 `max_age`，还要检查 `auth_time`。

通过后，用签发者 `iss` 和该签发者为用户分配的主体标识 `sub` 一起查绑定。本例查到 `(https://idp.identity.test, idp-user-4821) → user-17`，因此 BFF 把 `user-17` 写入本站会话。归属哪个租户要到 API 的成员表再查。已有用户若要绑定一个 IdP 身份，要先核实该用户近期已在本站认证，再请用户明确确认并建立唯一绑定。email 可能改变或尚未验证，自动合并账号要避开这一字段。

ID Token 只用来让 BFF 确认身份。IdP 没有给报表 API 签发受众和 scope 都匹配的 Access Token 时，BFF 不得把 ID Token 或其他受众的令牌送给 API。

> [!info] 单点登录不会替每个应用建立本地会话
> IdP 的 SSO（Single Sign-On，单点登录）会话能让同一浏览器访问其他已登记应用时免于重新输入密码，但 IdP 的策略、同意要求或认证时效仍可能要求再次交互。每个应用都要独立校验自己的回调、验证 ID Token、绑定本地身份、创建自己的会话。一个应用退出本地会话，不会结束 IdP 的 SSO 会话，也不会让其他应用一并退出。

> [!info] Token Endpoint 的窄例外
> OIDC Core 允许一个例外：授权码流程中，客户端经已验证的 TLS 连接直接从 Token Endpoint 收到的 ID Token，可以用 TLS 的服务器认证代替签名校验。从浏览器、其他 API 或任何不可信渠道拿到的 ID Token 不适用这条例外。

### 调用、刷新与三种撤销

**调用 API。** 浏览器向 BFF 发只读 `GET`，自动带上 `__Host-session`；安全方法不改状态，所以不需要 CSRF token。BFF 查到有效会话后，按 Token Endpoint 返回的 `expires_in`（或经验证的令牌到期声明）维护本地到期时间；未到期才把 bearer 发给 API，已到期则先刷新，此时 API 请求还没发出。API 仍是最终验证者：它验证 Access Token，把令牌代表的主体映射为 `user-17`，再按当前成员关系、报表归属和动作授权。

**刷新令牌。** Access Token 到期时可以让用户重新授权。若用户还在看报表，BFF 可以用 Refresh Token 换取新访问令牌，沿用原会话。假设两个浏览器请求同时撞上过期。第一笔刷新可能已经换了 Refresh Token，第二笔再带旧值去换就会失败。因此，下面先合并对同一 grant 的刷新，再在写回时确认会话仍然有效。后一个检查防止刷新中的用户退出后，迟到的响应把会话恢复成有效。

1. BFF 以 grant 为单位取得刷新锁，或把并发请求合并到同一次进行中的刷新；其他进程上的请求等刷新结束后重读会话，避免同一个旧 Refresh Token 被并发提交。
2. 持锁者经可信 TLS 连接、以机密客户端认证向 Token Endpoint 发送 Refresh Token。
3. 成功时，在释放锁之前以“会话仍有效，且 grant 版本与发起刷新时相同”为条件，原子写回新的 Access Token；IdP 若轮换了 Refresh Token，也在同一次更新里替换。条件不成立就丢弃结果、停止本次调用，迟到的刷新响应不能复活已退出或已撤销的会话。
4. 只有条件写回成功后，才用新令牌第一次发送原来的 API 请求。

刷新失败要按原因处理。没有 Refresh Token，或 IdP 明确返回 `invalid_grant`（grant 已失效、过期或撤销），本例停止 API 调用并要求重新授权；本例的 grant 与会话绑定，失效 grant 也结束这条令牌会话。网络超时、`5xx` 或其他不表示 grant 失效的结果，只让本次调用失败：不能据此推断 grant 失效，也不要盲目重发旧 Refresh Token。

![Access Token 到期时 BFF 在服务端加锁刷新，按 invalid_grant、成功与超时分支处理](resources/web-sessions-and-oidc-refresh.svg)

图中的 AT 和 RT 分别是 Access Token 与 Refresh Token。图按两次网络往返编号。第一次去 IdP 换令牌，写回成功才发第二次，也就是原来等着发出的报表请求。

**三种撤销是三件事。** “退出”可能指三种不同的操作，撤销的对象和可见性各不相同：

| 操作 | 撤销什么 | 什么仍可能有效 |
| --- | --- | --- |
| 撤销本地会话 | BFF 的服务端会话记录；随后清除 Cookie | 已签发给 BFF 的令牌在 IdP 侧仍有效，除非另行撤销 |
| 撤销 Refresh Token | 向 IdP 撤销端点提交 RFC 7009 撤销请求 | 同一 grant 已签发的 Access Token：IdP 是否一并撤销由 IdP 决定；离线验证 JWT 的 API 通常接受到令牌过期 |
| 结束 IdP 的 SSO 会话 | 顶层导航到 IdP 的 `end_session_endpoint` | 其他应用的本地会话，除非另配前通道或后通道退出联动 |

RFC 7009 的撤销响应语义在全领域以这里为准：`200` 只表示请求被处理，不说明令牌在撤销前一定有效，也不说明它刚刚才失效；`503` 表示客户端应假定令牌仍然有效，可以稍后重试。撤销 Refresh Token 不等于撤销已经签发的 JWT Access Token。API 若每次查询令牌状态，可在 IdP 撤销生效后拒绝；introspection 结果被缓存时会有观察延迟。API 对 `acct-17` 报表的授权仍由 API 按自己的数据作出，不会因为浏览器删了 Cookie 而失效。

本例先撤销本站会话。用户若同时选择退出 IdP，BFF 要在删除会话前留下跳转所需的信息，然后由浏览器去 IdP。向撤销端点提交 Refresh Token 是另一条服务端路径，可以独立完成。

1. 页面用 `fetch` 向 BFF 发 `POST /logout`，带会话 Cookie、自定义 CSRF 头和精确的 `Origin`；BFF 先完成这些校验。
2. 若本次要请求 IdP 退出，BFF 从活动会话取出已验证的 ID Token 作为 `id_token_hint`，为一次性退出 `state` 建短期事务；若要撤销上游令牌，先保存要提交的 Refresh Token。
3. 撤销服务端本地会话。此后即使旧 Cookie 被复制，服务端也拒绝它。
4. 响应 `200` JSON：清除 `__Host-session`，设置 host-only 的 `__Host-oidc-logout-tx`（`Secure; HttpOnly; Path=/; SameSite=Lax`），并返回用受信 IdP 元数据中 HTTPS `end_session_endpoint` 拼好的退出地址，含 `id_token_hint`、精确登记的 `post_logout_redirect_uri` 和 `state`。不请求 IdP 退出时，只清 Cookie 并返回已退出状态。
5. 若响应带有 `logoutUrl`，页面用 `window.location.assign(logoutUrl)` 导航到 IdP。这样当前页面才会离开本站，`fetch()` 的重定向只改变取响应的地址。
6. IdP 回跳到登记的地址（顶层 `GET`，`Lax` 的事务 Cookie 随之带回），BFF 用 Cookie 找到事务，精确比对并原子消费 `state`。
7. 独立地，BFF 可经 HTTPS 以机密客户端凭据向 IdP 撤销端点提交 Refresh Token。远端不可用不影响本地会话已撤销，但不能宣称上游令牌已即时撤销。

`id_token_hint` 只发给固定的 IdP 退出端点，不发给 API，也不是 API 凭据；页面和回调使用 `Referrer-Policy: no-referrer`。单个应用退出不构成全局退出。

![本地退出、可选的 IdP SSO 退出与单独的令牌撤销各自产生的结果](resources/web-sessions-and-oidc-logout.svg)

### 本地密码：慢哈希与在线限速

开头提到单站点可以自己验证密码。两条登录路径都能建立本站会话，本地密码路径需要自己承担验证凭据的责任。数据库保存带随机 salt (盐) 的专用密码哈希及其算法和成本参数。数据库一旦泄漏，Argon2id 让每次离线猜测消耗更多内存和计算，在线登录入口则另靠限速。OWASP 给出的 Argon2id 基线示例是 19 MiB 内存、2 次迭代、并行度 1，部署时再按硬件和并发调优。可选的 pepper 存在数据库之外，需要单独保护、轮换和恢复。

密码验证成功后，同样要销毁匿名会话 ID、签发新的随机 ID、建立有服务端超时的本地会话。它只代表本地认证，不会凭空产生 ID Token、OAuth grant 或 API Access Token。

## 浏览器边界：各守什么、都不授予什么

登录后的浏览器能代表 `user-17` 调用 BFF。此时还要判断页面是在显示不可信内容、收到其他页面发起的请求，还是允许对方读取响应或嵌入页面。下表沿这几个交互点说明，应当在哪一步阻止什么。

| 边界 | 控制与成立条件 | 失败时会怎样 | 它不负责什么 |
| --- | --- | --- | --- |
| 网络链路 | HTTPS 证书身份匹配 + TLS 保护（见 [TLS 证明什么](http-semantics-and-transport.md#TLS%20证明什么)） | 连接终止或显示证书错误；退回明文则链路保护消失 | 识别应用用户，判断能否读报表 |
| 页面解释数据 | 按目标上下文使用安全的 DOM 接口或编码；富文本另行消毒 | 不可信标记被 HTML 解析，生成元素、事件处理器或脚本 | 限制已经在运行的同源脚本 |
| Cookie 自动发送 | 状态变更前，服务端校验 CSRF token 或精确来源 | Cookie 仍随请求到达；防护漏掉时伪造操作进入业务逻辑 | 认证本身、对象授权、脚本注入 |
| 跨源读取 | 预检允许本次方法与请求头；实际响应的来源与凭据字段匹配 | 预检失败则不发实际请求；实际响应检查失败则脚本读不到 | 拦住所有请求、管住非浏览器客户端、授权报表 |
| 页面嵌入 | 响应的 CSP `frame-ancestors` 允许每一层祖先来源 | 浏览器拒绝在该框架中呈现页面 | API、附件和后台任务的服务端权限 |

### 不可信报表标题怎样安全显示？

XSS（Cross-Site Scripting，跨站脚本）发生在不可信数据变成可执行内容的时候。假设报表 42 的标题被改成了 `<img src=x onerror=alert(1)>`。`textContent` 把整串当普通字符放进标题元素；`innerHTML` 则把它交给 HTML 片段解析器，生成一个 `img` 元素和 `onerror` 处理器。图片加载失败、又没有有效策略拦住内联处理器时，`alert(1)` 就会运行。

![同一标题经 textContent 成为文本，经 innerHTML 被解析为带事件处理器的图像元素](resources/web-browser-security-boundaries-xss.svg)

安全显示的规则按入口分：

- **普通文本**：用框架默认的文本插值或普通元素的 `textContent`。
- **HTML 属性**：固定元素名和属性名，用该属性上下文对应的编码。属性编码不检查 URL 的语义，`javascript:` 这类地址要另行校验。
- **不要拼进去的地方**：脚本、事件处理器、CSS 规则、标签名、属性名。
- **富文本**：只有产品确实支持用户撰写富文本时，才用维护中的 HTML 消毒器过滤允许的元素和属性；清理之后再改写内容可能重新引入风险。
- **执行入口**：框架的 raw HTML 入口同样需要上述检查；不要把不可信字符串交给 `document.write`、`eval` 或 `new Function`，文本插值的安全性不会传递到这些入口。

CSP（Content Security Policy）的脚本指令可以限制内联脚本和脚本来源，降低某些注入的可利用性。它是纵深防御，不能让 `innerHTML` 变成安全的文本接口。恶意脚本一旦在 `reports.example.test` 上运行，就能以页面的身份调用 BFF；`HttpOnly` 只让它读不到 Cookie 值，挡不住它调用 `fetch` 让浏览器代发 Cookie。所以注入点必须修复，服务端也必须逐次授权。

### origin 与 site：同站子域不可信

origin (源) 由协议、主机和端口组成。site (站点) 按 schemeful site 判定，只比较协议和可注册域。本节引入一个由不可信方控制的旧子域 `https://legacy.example.test`。它和 `https://reports.example.test` 的主机不同，因此跨源。两者都是 HTTPS、可注册域都是 `example.test`，因此同站。稍后的 `api.reports.example.test` 也属于这个站点。

子域可以由不同团队、其他客户或旧系统控制，“同站”不能当作同源或可信身份。`__Host-` 前缀保证旧子域不能把会话 Cookie 的作用域扩大或覆盖到 `reports.example.test`；但用户登录后，浏览器只要主机、路径、`Secure` 和 SameSite 等条件匹配，就会把 Cookie 自动附到发往 `reports.example.test` 的请求上。控制旧子域的人不必读到 Cookie，就可能借用户的现有会话发请求。

### Cookie 自动发送时，怎样防止伪造变更？

CSRF（Cross-Site Request Forgery，跨站请求伪造）利用浏览器自动携带的登录凭据，让别的页面发起用户并不想要的变更。为展示状态变化，设 BFF 有一个书签端点：`user-17` 可以把报表 42 置顶到自己的书签，初始 `pinned=false`，端点接受表单编码 `pinned=true`。用户直接打开了旧子域的页面，它提交了一个普通表单：

~~~html
<form action="https://reports.example.test/v1/accounts/acct-17/reports/42/bookmark" method="post">
  <input name="pinned" value="true">
</form>
<script>document.forms[0].submit();</script>
~~~

两个页面都是 HTTPS 且同站，所以即使会话 Cookie 是 `SameSite=Lax`，这个同站表单 POST 照样带着 Cookie。表单编码属于浏览器可以直接提交的格式，不需要 CORS 预检。攻击页面不需要读回响应，副作用就可能已经发生。

![同站旧子域的表单 POST 带着会话 Cookie 到达 BFF；来源校验拦下变更，漏检则书签被置顶](resources/web-browser-security-boundaries-csrf.svg)

BFF 从会话 Cookie 认出 `user-17`，校验他操作书签的权限。还需要在写入 `pinned` 前验证请求是否从允许的页面发起，两项凭证分别在下面核对。

- **会话绑定的 CSRF token**：服务端为每个已登录会话生成随机值，放在页面启动数据里；页面在非安全方法的自定义请求头中回传，BFF 与服务端会话里的值比较。攻击页面跨源读不到这个值。传统表单若用 token 作主要校验，必须把有效 token 放进表单。
- **精确来源校验**：只接受精确的 `https://reports.example.test`，拒绝缺失、`null` 或不匹配的 `Origin`。

对 BFF 的会话 Cookie，RFC 10017 建议用 `Strict`。本例为了让用户从外部链接点进来时仍处于登录态，选择 `Lax`，同时对所有状态变更（含退出）校验 token 和 `Origin`。图中的旧子域请求带了 Cookie，却没有会话里的 token，`Origin` 也不匹配。写入因而没有发生，`pinned` 仍为 `false`。登录回调用的是短期事务里的 `state`，书签操作用的是已登录会话绑定的 token。

SameSite 的局限要记清：

- `Lax` 通常会限制真正跨站的不安全方法请求，但允许符合规则的跨站顶层安全方法导航带 Cookie。所以 `GET` 等安全方法绝不能改状态。
- `Lax` 和 `Strict` 都不拦同站子域发起的请求，上面的表单就是例子。
- 确需在跨站嵌入时发送 Cookie，`SameSite=None` 要配 `Secure`，同时保留 CSRF 防护。浏览器的第三方 Cookie 策略仍可能阻止发送。
- 同源 XSS 已经执行时，恶意脚本能读出页面里的 token、调用正常接口。CSRF token 不是 XSS 的修复。

### 跨源读取：请求到达和响应可读是两件事

same-origin policy (同源策略，SOP) 默认限制页面脚本读取其他 origin 的响应。上一节的表单 POST 已经跨源到达服务器，仍然读不回响应。当两个来源确实要协作时，Cross-Origin Resource Sharing (跨源资源共享，CORS) 让目标服务在响应上声明哪些页面可以读取，浏览器负责执行这个约定。

本例的页面经同源 BFF 访问 API，不需要 CORS。为说明 CORS，看一个变体部署：页面脚本从 `https://reports.example.test` 直接跨源调用 `https://api.reports.example.test`，API 自己设置了一个 host-only 会话 Cookie `__Host-api-session`。

~~~javascript
const response = await fetch('https://api.reports.example.test/v1/accounts/acct-17/reports/42', {
  credentials: 'include',
  headers: { 'X-Report-View': 'compact' },
});
~~~

跨源 Fetch 默认不带目标源的 Cookie，这里显式用了 `credentials: "include"`。`X-Report-View` 不在 CORS 的安全请求头列表里，于是这次请求要过两道检查。

**第一道是 preflight (预检)。** 预检缓存保存的是协商结果。没有可用结果时，浏览器先发一个不带用户 Cookie 的 `OPTIONS`，问 API 是否允许这个来源带上指定请求头和凭据模式发 `GET`。以下报文只展示这次协商相关的字段。

~~~http
OPTIONS /v1/accounts/acct-17/reports/42 HTTP/1.1
Origin: https://reports.example.test
Access-Control-Request-Method: GET
Access-Control-Request-Headers: x-report-view

HTTP/1.1 204 No Content
Access-Control-Allow-Origin: https://reports.example.test
Access-Control-Allow-Methods: GET
Access-Control-Allow-Headers: X-Report-View
Access-Control-Allow-Credentials: true
Vary: Origin
~~~

![带自定义头的跨源 Fetch 先发不带 Cookie 的 OPTIONS；预检通过才发实际 GET，否则 Fetch 拒绝](resources/web-browser-security-boundaries-cors.svg)

预检不通过，浏览器就不发这个带自定义头的实际请求，`fetch` 以 `TypeError` 拒绝。

**第二道：实际响应。** 预检通过后，浏览器发实际 `GET`。两个 HTTPS 子域同站，Cookie 其余条件也满足，所以请求带上 `__Host-api-session`。API 照常认证 Cookie，确认 `user-17` 当前属于 `acct-17` 且有 `report:read`，再按账户和 ID 读报表 42。只有在允许分享结果时，实际响应才带上匹配的 CORS 字段：

~~~http
HTTP/1.1 200 OK
Content-Type: application/json
Access-Control-Allow-Origin: https://reports.example.test
Access-Control-Allow-Credentials: true
Vary: Origin
~~~

![实际 GET 已到达 API 并经过身份与资源授权；响应的 CORS 字段再决定脚本能否读到状态和正文](resources/web-browser-security-boundaries-cors-response.svg)

带凭据的请求，响应必须给出精确的允许来源和小写字面值 `true`，不能用 `Access-Control-Allow-Origin: *`。实际响应缺少或不匹配这两个字段时，即使服务器已经返回 `200`、请求也已完成读取，`fetch` 仍以 `TypeError` 拒绝，脚本看不到状态和正文。反过来，隐藏式 `404` 若要让页面识别，也得带上可读的 CORS 字段；这时 `fetch` 正常返回 `Response`，`status === 404`、`ok === false`，不是 CORS 造成的网络错误。

两道检查的失败都不能代替 API 的认证和授权：预检失败的请求没发出，但没有预检的简单请求（如上一节的表单）会先到服务器。CORS 是浏览器把跨源响应分享给脚本的协议，不是网络防火墙，管不住 `curl` 这类客户端，也不替服务端授权。`Vary: Origin` 与私有数据的缓存字段见[缓存章](http-caching-and-conditional-requests.md#用户范围的响应怎样写缓存字段)。像本例主线那样把 API 反向代理到页面同源的路径下，可以省去这次协商；会话必须建立在页面主机上，因为 API 主机的 host-only Cookie 不会发给页面主机。

> [!info] Fetch 对 Cookie 字段的边界
> `Cookie` 请求字段由浏览器按目标 URL 和 Cookie 规则管理，网页脚本不能用 Fetch 或 XHR 手动设置。`Set-Cookie` 是禁止暴露给脚本的响应字段，加 `Access-Control-Expose-Headers` 也读不到，与 Cookie 是否 `HttpOnly` 无关。

### 页面能被谁嵌入？

clickjacking (点击劫持) 把真实页面放进攻击者控制的框架里，诱导用户点错位置。旧的 `X-Frame-Options: SAMEORIGIN` 能表达只允同源嵌入；如果要允许一个明确的外部合作来源，旧头的 `ALLOW-FROM` 支持不一致，也不适合检查多层祖先。CSP 的 `frame-ancestors` 用来源列表表达嵌入政策，并逐层检查。此处仍只允同源：

~~~http
Content-Security-Policy: frame-ancestors 'self'
~~~

这里只允许同源祖先；任何一层祖先来源不匹配，浏览器就拒绝在该框架里呈现报表。`frame-ancestors` 必须用响应头发送，写在 `meta` 元素里不生效。需要兼容旧客户端时，可另行评估 `X-Frame-Options`，并在目标浏览器上验证。嵌入控制只防报表界面被伪装成按钮，不阻止攻击者直接请求 API，也不替 API 检查报表 42 的权限。WebSocket 握手的来源校验见[实时通道支线](real-time-channels-and-resume.md#WebSocket%20怎样建立连接并持续授权)。

### 同一页面加载的远程脚本共享宿主权限

前端按团队拆成独立部署的部分（例如微前端）时，信任边界取决于运行位置，而不是脚本从哪里下载。在同一页面加载的远程脚本，与宿主共享同一文档的全部权限；从另一个 origin 下载脚本不构成隔离。只有跨源 iframe 或另一 origin 的独立文档才建立 origin 边界，那时要单独设计跨源消息、身份和 API 访问。同页的子应用之间，只传资源 ID、非敏感显示数据和受限的数据访问接口，不把会话凭据放进路由、DOM 或共享状态广播。客户端“能显示某个路由”不代替服务端授权；服务端的拒绝要按拒绝呈现，不要误判成代码加载失败、再静默切到另一个版本。

## 下一步：可信主体交给逐次授权

`GET` 回到报表 API 时，它已经能从 Access Token 认出 `user-17`。接下来它要把这个可信主体与请求方选的 `acct-17`、报表 42 和读取动作放在一起，查当前权限。下一章用同一条路径换一个已登录的用户，看这个判定怎样改变响应。见[服务怎样逐次确认这个主体能对这份资源做这个动作？](per-request-authorization.md)。

> [!info]- 来源
> - 会话 Cookie 属性、`__Host-` 前缀与 SameSite 发送条件（“服务端会话 Cookie 怎样设计”“origin 与 site”“CSRF”）：[IETF RFC 6265](https://www.rfc-editor.org/rfc/rfc6265.html)，§4–§5；[draft-ietf-httpbis-rfc6265bis-22](https://datatracker.ietf.org/doc/html/draft-ietf-httpbis-rfc6265bis-22)，2025-12，§4.1.2.5–§4.1.3.2、§5.6.7、§8.8。核对于 2026-11-13：后者仍是 Internet-Draft，尚未作为 RFC 发布。
> - BFF 与浏览器内 OAuth 客户端的令牌边界、代理开销、Cookie 建议（含 `Strict`）、刷新与 CSRF，以及从 implicit grant 转向授权码（“BFF 还是浏览器内客户端”“授权码登录”）：[IETF RFC 10017, OAuth 2.0 for Browser-Based Applications](https://www.rfc-editor.org/rfc/rfc10017.html)，2026-08，§4、§6.1、§6.3、§7.2。
> - 会话 ID 熵、权限变化后轮换、服务端失效与超时：[OWASP Session Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html)，Session ID Entropy、Renew the Session ID After Any Privilege Level Change、Session Expiration；核对于 2026-11-12。
> - 不透明令牌 introspection：[IETF RFC 7662](https://www.rfc-editor.org/rfc/rfc7662.html)，§2.2；JWT 验证算法与用途隔离：[IETF RFC 8725](https://www.rfc-editor.org/rfc/rfc8725.html)，§3；Bearer 请求头：[IETF RFC 6750](https://www.rfc-editor.org/rfc/rfc6750.html)，§2.1。
> - 授权委托、scope 与授权码兑换（“登录涉及的四种凭据”“授权码登录”）：[IETF RFC 6749](https://www.rfc-editor.org/rfc/rfc6749.html)，§1.3、§3.3、§4.1.1–§4.1.4；PKCE 与 `S256`、默认 `plain`、verifier 长度：[IETF RFC 7636](https://www.rfc-editor.org/rfc/rfc7636.html)，§4.1–§4.3、Appendix B；`iss` 参数防 mix-up：[IETF RFC 9207](https://www.rfc-editor.org/rfc/rfc9207.html)，§2；资源指示：[IETF RFC 8707](https://www.rfc-editor.org/rfc/rfc8707.html)，§2；回调校验、多签发者防 mix-up、state/PKCE、code 与 Referer 泄漏、开放重定向、受众限制、公开客户端的 Refresh Token 保护：[IETF RFC 9700](https://www.rfc-editor.org/rfc/rfc9700.html)，2025-01，§2.1–§2.3、§4.1–§4.5（多签发者见 §4.4.2）、§4.11、§4.14。
> - ID Token 验证、可依赖的 claim、Token Endpoint 的 TLS 例外（“验证 ID Token 并绑定本地账户”）：[OpenID Connect Core 1.0 incorporating errata set 2](https://openid.net/specs/openid-connect-core-1_0.html)，2023-12-15，§3.1.2.1、§3.1.3.7、§5.7；联邦账户不按 email 自动合并、链接前要求本地认证：[OWASP Authentication Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html)，Secure Federated Account Linking；核对于 2026-11-12。
> - RP 发起的退出、`id_token_hint` 与 `post_logout_redirect_uri`（“三种撤销”）：[OpenID Connect RP-Initiated Logout 1.0](https://openid.net/specs/openid-connect-rpinitiated-1_0-final.html)，§2–§3；令牌撤销与 `200`/`503` 语义：[IETF RFC 7009](https://www.rfc-editor.org/rfc/rfc7009.html)，§2。
> - Argon2id 参数、盐与 pepper（“本地密码”）：[OWASP Password Storage Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html)，Argon2id、Peppering；核对于 2026-11-12。
> - origin 与 schemeful site（“origin 与 site”）：[WHATWG HTML Standard, Origins](https://html.spec.whatwg.org/multipage/browsers.html#origins)，Living Standard，§7.1.1，核对于 2026-11-12。
> - 安全 DOM 接口、上下文编码、危险上下文、富文本消毒、CSP 纵深防御（“不可信报表标题怎样安全显示？”）：[OWASP Cross Site Scripting Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.html)，Safe Sinks、Output Encoding、Dangerous Contexts、HTML Sanitization、Other Controls；核对于 2026-11-12。
> - Synchronizer token、请求头回传、精确 Origin 校验与 SameSite 的局限（“CSRF”）：[OWASP Cross-Site Request Forgery Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html)，Synchronizer Token Pattern、Using Standard Headers to Verify Origin、Limitations of SameSite；核对于 2026-11-12。
> - 预检、CORS 凭据与实际响应检查、`Cookie`/`Set-Cookie` 字段限制（“跨源读取”）：[WHATWG Fetch Standard](https://fetch.spec.whatwg.org/#cors-protocol)，Living Standard，2026-10-19 版，§2.2.2、§3.1、§3.3.1–§3.3.5、§4.8–§4.10。
> - 旧嵌入控制的来源和祖先检查局限：[IETF RFC 7034, X-Frame-Options](https://www.rfc-editor.org/rfc/rfc7034.html)，2013-10，§2.1–§2.3；`frame-ancestors` 的祖先匹配与 `meta` 不生效（“页面能被谁嵌入？”）：[W3C Content Security Policy Level 3](https://www.w3.org/TR/CSP3/#directive-frame-ancestors)，Working Draft，2026-10-27，§6.4.2。
> - 远程脚本共享宿主权限、跨源 iframe 才建立 origin 边界、服务端逐次授权（“同一页面加载的远程脚本”）：[OWASP Micro Frontend Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Micro_Frontend_Security_Cheat_Sheet.html)，Choose and Enforce Runtime Boundaries、Authorize Every Request on the Server；核对于 2026-11-12。
