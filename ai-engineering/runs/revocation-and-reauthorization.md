# 用户撤权或令牌失效后，进行中的写入怎样安全恢复？

客户 `cust-55` 确认的是退款方案 `Q-204`，支付账户 `acct-M9` 的写权限则来自商户 `M-9` 的 OAuth grant (授权委托) `g-58`。沿用[同一笔退款](run-identity-and-authoritative-state.md#退款助手的一笔退款停在了哪里？)，假设商户在 attempt 2 发送前后断开授权。应用首先要停止放行新的写请求，同时判断原 `R-204` 是否已经有可能发出。两件事的答案分别来自当前授权和操作账本。

## 撤权信号到达时，运行时先做什么？

access token (访问令牌)过期时，正常做法是用 refresh token (刷新令牌)续期。商户明确撤权时，若仍等访问令牌自然过期，排队的退款可能抢先发出。应用一收到撤权信号，就立即把当前委托标为不可写。刷新若返回 `invalid_grant`，该刷新令牌无法用于这次兑换，可能因为过期、被撤销或不属于当前客户端。本例同样停用这份委托的写入资格，等新的授权证据。

应用停用 `g-58` 的凭据引用，保留授权变更和历史发送意图以供对账。本例的确认记录绑定 `grantRef=g-58`，因此这份确认也随授权失效。新的发送闸门检查会读到不可写，只有原账户当前有效的写权限才有资格重新放行。[内容审批、grant 与登录会话怎样分工？](../actions/authorization-gates-for-actions.md)

## 写入走到哪一步，决定走哪一支

授权失效后，先看 `R-204` 有没有发送意图。没有意图，等待的是新的授权。有意图，还要判断这笔操作是否已经在支付方产生结果。下图用这两个问题决定接下来是停在发送前、核实回执，还是只读对账。

```mermaid
flowchart TD
    A["停用 g-58 的写入资格"] --> B{"R-204 有发送意图？"}
    B -- 没有 --> C["等待重新授权<br/>已取消则结束"]
    B -- 有 --> D{"已有可信结果？"}
    D -- 有 --> E["按支付方状态推进<br/>仍在处理则继续查"]
    D -- 尚无 --> F["保留原操作<br/>回执不明则只读对账"]
```

商户若在登记意图前撤权，闸门会拦住首次发送。尚未取消的运行先记录等待重新授权的原因，授权和确认恢复后才能重新安排发送。若商户在 attempt 2 发出请求后撤权，仍可能收到可信回执。`pending`、已成功和明确失败各按支付方状态记录，由持有有效执行权的 worker 写回。若读超时或 attempt 失联，保留原操作并进入对账。已收到取消决定时，沿取消分支继续。[回执回来时，谁能写回结果？](external-writes-and-reconciliation.md#回执回来时，谁能写回结果？) · [何时进入 effect_unknown？](external-writes-and-reconciliation.md#什么情况进入%20effect_unknown？)

## 撤销令牌意味着什么，不意味着什么？

本地标记授权失效后，发送闸门就可以拦住新的意图。资源服务器何时拒绝旧 access token，还取决于撤销通知怎样传播、服务器如何校验令牌。已在途的请求可能被拒绝，也可能已经被接受或执行。账本仍要按实际回执和查询结果收尾。[调用、刷新与三种撤销](../../engineering-foundations/services/sessions-and-browser-boundaries.md#调用、刷新与三种撤销)

## 撤权之后，还能查那笔退款吗？

平时 `g-58` 的 scope (授权范围) 若也允许读取退款，就可以用它查询。撤销之后，还能用独立且有效的只读 grant，或获准访问 `acct-M9` 的审计接口。查询者有权读取原账户时，当前对账 attempt 才能核实对象并写回。若 `g-58` 是唯一授权，先保留已有状态和意图，等合法读取能力恢复或转人工。即使已查过一次列表，没找到退款也只是这一查的结果，仍要考虑旧请求晚发或延迟提交。[只读对账怎样查证结果？](external-writes-and-reconciliation.md#只读对账怎样找到那笔退款？) · [查询、重放和披露结果各要什么授权？](external-writes-and-reconciliation.md#查询、重放和披露结果各要什么授权？)

## 重新授权得到的是一份新 grant

正常刷新只更新原 grant 下的令牌，授权与方案仍有效时可以沿用确认。撤权后重连，本例记为新 grant `g-59`，先核对商户选中的账户仍是 `acct-M9`。`R-204` 绑定原账户，换选账户也不能迁移这笔操作。

已有发送意图时，先用 `g-59` 实际授予的读取权限或其他合法授权对账。若查到原退款已完成，就记录结果。若还需要发写请求，之前绑定 `g-58` 的确认已经失效，由 `cust-55` 重新确认同一份 `Q-204`。应用追加绑定 `g-59` 的确认，原来的 `plan_digest`、`R-204`、`K-R204` 和发送历史留作本次操作的依据。

## 恢复写入要过哪些门槛？

有了有效的新确认和 `g-59` 的写权限，仍要根据原操作的进度选择路径。还没有意图、运行仍可发送时，走[首次发送闸门](external-writes-and-reconciliation.md#发送前，闸门要核验什么？)。已经有意图、对账后仍处于 `effect_unknown`，只有满足[同键重放的全部前提](external-writes-and-reconciliation.md#同键重放要满足哪些前提？)时才可重放，并在意图里记下本次使用的 `g-59`。

已经证实的结果按原操作收尾。若仍有未解的发送意图且重放条件不足，就继续只读对账或转人工。`cancel_requested` 的运行沿着取消分支查到终态。新授权也无法替代改动原金额或目标所需的审批。[修改已确认的方案怎样处理？](external-writes-and-reconciliation.md#确认怎样绑定一份不可变方案？)

## 授权会变，写入的恢复规则不变

商户撤权改变了应用接下来能用什么权限。下一章换回客户的视角，沿同一份账本判断[关页面、请求取消或补充答复时，运行各要做什么](disconnect-cancel-and-user-input.md)。

> [!info]- 来源
>
> 授权原则于 2026-11-12 对照 RFC 与 provider 官方文档复核；令牌期限和撤销传播随 provider 而异。
>
> - **令牌撤销接口，以及对同一 grant 下其他令牌的可能影响**（“撤销令牌意味着什么，不意味着什么”）。IETF，[RFC 7009: OAuth 2.0 Token Revocation](https://www.rfc-editor.org/rfc/rfc7009.html)，2013-08，§§2–2.2。规范没有让调用方据此推断任意资源服务器已同步停止接受所有自包含访问令牌。
> - **刷新令牌的发送方约束或轮换、受众限制**（“撤权信号到达时，运行时先做什么”中刷新失败的来源）。IETF，[RFC 9700: Best Current Practice for OAuth 2.0 Security](https://www.rfc-editor.org/rfc/rfc9700.html)，2025-01，§§2.1.1、4.14。
> - **provider 特定的 `invalid_grant` 与令牌撤销示例**（同上）。Google for Developers，[Using OAuth 2.0 for Web Server Applications](https://developers.google.com/identity/protocols/oauth2/web-server)，“Refreshing an access token”“Token revocation”及 `invalid_grant` 说明。这是 Google 特定行为，不外推到其他授权服务器。
> - **令牌兑换中的 `invalid_grant`**（“撤权信号到达时，运行时先做什么？”）。IETF，[RFC 6749 §5.2](https://www.rfc-editor.org/rfc/rfc6749.html#section-5.2)。本例对本地 grant 与审批的绑定是应用契约。
