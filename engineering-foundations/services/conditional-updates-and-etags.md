# 两个客户端同时修改同一资源时，API 怎样防止互相覆盖？

缓存章用 ETag 判断已存正文还能不能复用。这次两位编辑者都打开 v7。甲把备注删了，乙还在修改自己手上的旧备注。若服务无条件接受乙的提交，甲刚删掉的字段又会出现，这叫 lost update (丢失更新)。本章沿着两次提交，看服务怎样用 `If-Match` 核对编辑基线，以及拒绝旧版本后怎样让乙继续编辑。数据库怎样把检查和写入绑成一次操作，见[两个请求争夺最后一件库存时，怎样保证只预留一次？](../data/conditional-writes-and-idempotent-records.md)。

## 案例：两位编辑者都读到 v7

`acct-17` 里有两位有权读取和编辑的成员甲和乙。两人都打开报表 42（`Service health`），用与缓存章相同的语言偏好读到这份详情表示，并保存返回的强 ETag。

~~~http
HTTP/1.1 200 OK
Content-Type: application/json
ETag: "report-42-v7"

{"id":42,"title":"Service health","status":"ready","delivery":{"channel":"email","recipients":["reader@example.test"]},"note":"Draft"}
~~~

甲想切换到下载并去掉备注，乙想把备注从 `Draft` 改成 `Send after review`。两人都在 `If-Match` 中带上读到的标签，要求当前表示仍匹配时才应用补丁。下图展示两份补丁先后到达时，服务端在哪一步挡下过时的写入。

~~~mermaid
---
config:
  theme: neutral
  sequence:
    width: 100
    actorMargin: 42
    actorFontSize: 16
    messageFontSize: 16
    noteFontSize: 16
    mirrorActors: false
---
sequenceDiagram
    accTitle: 两份基于 v7 的报表补丁
    accDescr: 两人都读到 v7。甲先提交，报表现在是 v8。乙仍带 v7，条件更新零行，授权重查通过后收到 412。
    participant A as 编辑者甲
    participant S as API
    participant D as 数据库
    participant B as 编辑者乙
    Note over A,B: 两人读到报表 42 的 v7，各自保留强 ETag
    A->>S: PATCH，If-Match 带 v7 的 ETag
    S->>D: 按账户、报表与 v7 条件更新
    D-->>S: 更新 1 行，确认提交 v8
    S-->>A: 200 和 v8 的 ETag
    B->>S: PATCH，If-Match 仍带 v7
    S->>D: 按同一版本条件更新
    D-->>S: 更新 0 行
    Note over S,D: 重查后仍可见、可编辑<br/>当前版本已是 v8
    S-->>B: 412
    Note over B: 保留草稿<br/>重读 v8
~~~

## 强 ETag 怎样标记一个版本

只用报表 ID，服务只能找到编辑对象。它还需要区分乙读过的字节与目前的表示，所以校验客户端带来的 strong ETag (强实体标签)。

- **强 ETag 随所标记的表示一起变化。** 本例用 `"report-42-v7"` 标记两位编辑者读到的这份 JSON。版本号随可见字段变化推进，还要保证同一个强标签对应的表示字节保持一致。
- **不同字节的表示要有不同的强标签。** 若内容协商或内容编码产生了字节不同的表示，例如压缩与未压缩、中文与英文，每一种都要有可区分的强标签，不能共用；每个标签都要能映射回写入检查所用的资源版本。
- **`If-Match` 用强比较。** 只有两个标签都是强标签且逐字符相同才算匹配。单个弱标签（如 `W/"report-42-v7"`）语法合法，但永远通不过强比较，结果与陈旧的强标签一样是 `412`。
- **标签只证明“匹配”，不证明“读过”。** 服务端能验证提交的标签是否与当前表示强匹配，却不能证明调用方确实读过那份表示。

ETag 是不透明的：只比较相等，不能按字符串推断新旧；这里的 v7、v8 后缀只为方便追踪案例。

## 带着标签提交补丁

甲只改交付方式和备注。用 `PUT` 整体替换时，客户端要交出完整的新表示。这里用 JSON Merge Patch，只提交要改动的成员。服务在基线仍匹配时合并、规范化并校验，之后把改动一起提交。甲带上刚读到的强 ETag。

~~~http
PATCH /v1/accounts/acct-17/reports/42 HTTP/1.1
Content-Type: application/merge-patch+json
Accept-Language: zh-CN, en;q=0.8
If-Match: "report-42-v7"

{"delivery":{"channel":"download"},"note":null}
~~~

### 补丁正文怎样解释

对本例的对象补丁，JSON Merge Patch 按成员名处理。成员本身是对象时，再按它内部的成员名处理。

- 补丁里没出现的成员保持不变；
- 值为 `null` 的成员被删除；
- 数组整体替换，没有元素级的增删。

合并刚完成时，`note` 已删除，`delivery` 是 `{"channel":"download","recipients":["reader@example.test"]}`。补丁没提到 `recipients`，所以合并保留了旧值。下一步才执行本 API 的业务规则。下载模式清掉收件人，邮件模式则校验至少有一个合法收件人。甲的最终表示通过校验并提交，服务回 `200` 和新的强 ETag。

~~~http
HTTP/1.1 200 OK
Content-Type: application/json
ETag: "report-42-v8"

{"id":42,"title":"Service health","status":"ready","delivery":{"channel":"download"}}
~~~

以后切回邮件模式时，客户端要提供新的完整数组，例如 `["editor@example.test","audit@example.test"]`。若客户端本来就持有完整的新表示，也可以由端点用带版本条件的 `PUT` 提供整体替换。

Merge Patch 的 `null` 一律表示删除，无法表达“字段存在且值为 `null`”。资源必须保留显式 `null` 时，要为该字段另定表示，或换一种补丁格式。

若只要改收件人数组中的一项，Merge Patch 也得重发整个数组。JSON Patch（`application/json-patch+json`）可以按路径改一个元素，并用 `replace` 把字段设成显式 `null`。正文是由 `add`、`remove`、`replace`、`move`、`copy`、`test` 组成的操作数组，客户端须知道路径和操作顺序，服务端也要验证它们。像本例这样以简单的对象成员合并为主，Merge Patch 更短。服务端应公布接受的格式，例如在 `OPTIONS` 响应里用 `Accept-Patch`，并对不支持的格式回 `415`。

无论哪种格式，整份补丁都必须原子地生效：要么所有修改一起可见，要么一项也不应用。

## 写入时怎样检查版本

把 `version = 7` 和账户谓词放进同一条 `UPDATE` 的条件里，影响 0 行只说明这次没有写入，不说明为什么。先在事务外读到 v7、再无条件写入是错的：两个并发请求可能都检查到 v7，然后依次覆盖对方。条件写入、返回行数的含义、等锁后的重新检查，见[数据库条件写入一章](../data/conditional-writes-and-idempotent-records.md)。

条件写入影响 0 行时，API 要给出调用方还能采取的下一步。它按当前权限重新检查，结果有三类。

1. 对象已删除或主体已看不到它，回隐藏式 `404`。
2. 主体仍能看到对象，但已经没有编辑权限，回 `403`。两种拒绝沿用[逐次授权的可见性规则](per-request-authorization.md#隐藏式%20404%20还是%20403)。
3. 主体仍有权编辑，但版本已经不匹配，回 `412`。乙遇到的是这种情况。

这次重读发生在写入被拒之后，只用来选择回应。要在并发撤权时保证权限仍有效，写入事务本身也要核对授权，并与撤权操作有共同的裁决点。例如在 PostgreSQL 中，编辑事务锁住并检查成员记录直到提交，撤权事务修改同一行。谁先持锁推进事务，另一方就按更新后的状态继续检查。补丁若涉及多行，也要在同一个事务内完成改动和最终校验。

## 412 和 428 各说明什么

| 情况 | 结果 | 含义 |
| --- | --- | --- |
| `If-Match` 的强标签与当前表示不匹配，或给的是单个弱标签 | `412 Precondition Failed` | 前置条件为假，方法没有执行；客户端要重读当前表示 |
| 端点要求 `If-Match`，请求却没带 | `428 Precondition Required` | 本 API 的端点政策：拒绝无条件写入。`428` 响应不得被缓存 |
| `If-Match` 语法错误；或 `*`、标签列表这类 HTTP 合法、但本端点规定只接受单个标签的写法 | `400` | 单个弱标签语法合法，不属于这一行，而是 `412` |

乙收到的 `412`：

~~~http
HTTP/1.1 412 Precondition Failed
Content-Type: application/problem+json

{"type":"https://api.reports.example.test/problems/version-mismatch","title":"The report changed","status":412}
~~~

这些结果排在认证、对象可见性和 `415` 之后：隐藏对象带陈旧标签仍回 `404`，媒体类型不受支持时先回 `415`。完整顺序见[多个错误同时成立时先报哪个](api-contracts-errors-and-evolution.md#多个错误同时成立时先报哪个)。

## 412 之后客户端怎么办

收到 `412` 后，乙的客户端保留 v7 和草稿，并重读 v8。备注在 v7 是 `Draft`，乙改成了 `Send after review`，甲提交的 v8 则删除了这一字段。两边都改了备注，需要乙决定是否恢复它。若乙确认要恢复，客户端以 v8 为新基线，只把确认过的备注放进补丁，带上 `"report-42-v8"`。如果提交前版本再次改变，就重新比较。前端章节换用 `acct-a` 的报表 42（`Monthly summary`），展示[界面收到 412 后怎样比较三份值并由用户确认](../../frontend/ui-state/editing-sessions-and-conditional-writes.md#412：三份值比较后由用户确认)。

`PATCH` 方法本身不承诺幂等，`If-Match` 也只解决“基于旧版本的写入不能生效”。它留下一个盲区：甲的提交若已成功、响应却在途中丢失，甲用原标签重发，得到的也是 `412`。仅凭这个 `412`，甲分不清是自己的第一次写入已生效，还是别人改了报表。一般的处理是重读并比较；需要精确确认首次副作用是否发生的端点，还要为操作保存幂等记录，用稳定的操作键回查，见[写请求超时后，怎样查清结果并安全重试？](deadlines-retries-and-unknown-outcomes.md)。`412` 也不能替代授权结果：授权始终在版本比较之前。

## 下一步：请求组到此结束

目前报表仍是甲提交的 v8。有两个后续问题。页面若要一直显示报表生成的进度，可以沿 v8 进入[实时通道支线](real-time-channels-and-resume.md)。若调用方连第一次写入的回复都没收到，则要先找出是哪次操作、现在是什么状态，这是后半条主线的起点。见[写请求超时后，怎样查清结果并安全重试？](deadlines-retries-and-unknown-outcomes.md)。

> [!info]- 来源
> - 强弱 ETag、不同内容编码须用不同强标签、`If-Match` 强比较与评估、`412`（“强 ETag 怎样标记一个版本”“412 和 428 各说明什么”）：[IETF RFC 9110, HTTP Semantics](https://www.rfc-editor.org/rfc/rfc9110.html)，2022-06，§8.8.1、§8.8.3.2–§8.8.3.3、§13.1.1、§13.2、§15.5.13；核对于 2026-11-12。
> - `428 Precondition Required` 及其不得缓存：[IETF RFC 6585](https://www.rfc-editor.org/rfc/rfc6585.html)，2012-04，§3；核对于 2026-11-12。
> - `PATCH` 的方法语义、整份补丁原子应用、`Accept-Patch`、不承诺幂等（“补丁正文怎样解释”“412 之后客户端怎么办”）：[IETF RFC 5789, PATCH Method for HTTP](https://www.rfc-editor.org/rfc/rfc5789.html)，2010-03，§2、§3.1；核对于 2026-11-12。
> - JSON Merge Patch 的成员省略、`null` 删除与数组整体替换：[IETF RFC 7396](https://www.rfc-editor.org/rfc/rfc7396.html)，2014-10，§2；JSON Patch 的媒体类型与操作数组：[IETF RFC 6902](https://www.rfc-editor.org/rfc/rfc6902.html)，2013-04，§3–§4；核对于 2026-11-12。
> - 0 行后按当前授权映射为 `404` 或 `412`、授权须在写入的一致性边界内重核、`If-Match` 单标签政策：本例 API 选定的契约，依据上述 RFC 的语义推出。
> - 编辑与撤权使用同一行作为裁决点，依赖行锁持有到事务结束的语义。[PostgreSQL 18, Explicit Locking §13.3.2](https://www.postgresql.org/docs/18/explicit-locking.html#LOCKING-ROWS)。
