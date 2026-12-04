# 编辑表单怎样在别人同时修改时安全保存？

前面按 ID 勾选并读取了报表数据。现在用户要把读到的内容改好再写回去。列表能随时刷新，草稿却必须保留。另一位管理员可能在用户编辑期间先保存一版，所以提交时还要告诉服务器“我改的是哪一版”。本章从打开抽屉一路走到保存、冲突合并和结果不明后的核对。

## 案例：从报表列表打开报表 42 的编辑抽屉

管理员打开账户 `acct-a` 的报表目录 `/reports?sort=recent&status=published&page=1#summary`。目录每行代表一份报表，其中 `42` 是前几章的 `Monthly summary`，包含 May 和 April 两条明细。已发布报表每页两条，第 1 页是 `17`、`42`，第 2 页只有 `61`。管理员选中 `42`，翻到第 2 页，再从工具栏的“已选 1 项”打开抽屉。数据和响应均为合成示例。

抽屉持有报表 42 的详情作为 baseline (基线)，用另一个副本接用户输入。服务端在同一响应返回 strong ETag (强实体标签) `"acct-a-report-42-v7"`。保存时随 `If-Match` 发回这个标签，服务端在标签仍匹配时才写入。

~~~json
{"id":42,"title":"Monthly summary","delivery":{"channel":"email","recipients":["reader@example.test"]},"note":"Draft"}
~~~

第 1 步编辑通知方式和收件人，第 2 步编辑备注并确认。标题只读，后面用它观察另一位管理员的改动是否保留下来。保存使用 JSON Merge Patch (JSON 合并补丁)，读写的授权由服务端逐次执行。工程基础章换用 `acct-17` 的 `Service health`，说明[`If-Match` 怎样用强 ETag 防止覆盖](../../engineering-foundations/services/conditional-updates-and-etags.md#强%20ETag%20怎样标记一个版本)。

示例的本地验证组合是 React 19.3.1、React Router 8.5.1 Declarative Mode（组件用 `useSearchParams` 读查询、`useNavigate` 写地址，不用 loader）、TanStack Query 5.107.1。

## 从点选到保存，要等哪三次结果？

从第 2 页点开 `42`，先等详情 GET 拿到可编辑的基线；更改收件人后，等针对这次输入的校验；最后才发带版本条件的 PATCH。三个返回点都要核对归属。打开时核对抽屉，校验时核对字段的那次输入，保存后分别核对资源缓存和当前表单。[异步结果按身份归属](server-state-and-optimistic-updates.md#异步结果按身份归属)

## 每份状态归谁

各类状态的通用归属规则见[界面状态的所有权](state-ownership-and-composition.md)。在这个案例里，它们落成五份互不覆盖的状态：

- **`sort`、`status`、`page`** 在 URL 里，可复制、刷新、由历史恢复。改筛选时页码重置为 1；解析后校验允许值，无效值回退到默认或替换成规范地址。
- **当前页的行** 归服务器，查询缓存按键 `["reports", accountId, "list", { sort, status, page }]` 保存副本。列表摘要不是编辑基线。
- **已选报表 ID** 在 Redux 的 `reportSelection.selectedIds` 里（slice 写法同 [Redux 与异步工作流](redux-state-and-async-workflows.md)），表格路由另记它的选择范围。
- **编辑过程** 由抽屉里的编辑会话持有，列表响应可以更新表格，但草稿仍留在抽屉里。
- **详情的权威表示和版本** 在服务器，查询缓存按 `["reports", accountId, "detail", reportId]` 保存已确认的副本。

分开存，表格排序或后台刷新才能改行而不动输入，编辑器也不会把未提交的草稿伪装成服务器已确认的数据。

## 选择怎样跨页保留，又在何时作废

列表用账户和 URL 参数选查询键，接口响应只供这一页画行。第一张图读到最下方，得到的是第 1 页的报表 17、42。选择另存为一组报表 ID，所以第 1 页卸载后，工具栏仍能读到选中的 42。

![地址与账户共同确定列表查询键；该键的响应供表格按 report.id 渲染](resources/management-query-selection.svg)

用户点选 `42` 时，行把数字转成稳定字符串，派发 `reportToggled("42")`。应用记下选择范围 `{ accountId, status }`。下一图的虚线框就是这个范围。第 2 页有自己的查询键和渲染行，底部的选择仍指向同一个 ID。React 的行 key 管挂载中的组件身份，跨页后仍记得选择靠的是 store。

![同一账户与筛选下从第 1 页翻至第 2 页，列表换为 61，选择仍是 42](resources/management-selection-across-pages.svg)

| 用户操作 | 地址与列表键 | 已选 ID |
|---|---|---|
| 首次打开已发布报表 | `…status=published&page=1`；键含 `acct-a / recent / published / 1` | `[]` |
| 点选第 1 页的 42 | 不变 | `["42"]` |
| 翻到第 2 页 | `page=2`；该页结果 `[61]` | `["42"]`，工具栏仍显示已选 1 项 |
| 切换排序 | `sort` 改变、页码回到 1 | `["42"]`，仍指同一报表 |
| 筛选改为 `open` | `status=open&page=1` | `[]`，并提示已清除 |
| 在 `open` 下选 81，再按 Back 回 `published` | URL 与键回到历史项所指的筛选页 | 范围守卫立即隐藏并清空 `["81"]`；Forward 回 `open` 也仍是 `[]` |

“改筛选就清空选择”是本例的产品政策：旧筛选里看不见的 ID 不应悄悄跟着新筛选执行批量操作。清空不能只挂在筛选按钮的事件上，因为 Back/Forward 和切换账户也会改变范围，而它们不经过按钮。所以表格在每次渲染时比较“已提交地址的范围”和“选择记录的范围”：不一致时，这次渲染就把可操作 ID 当作空集，再在 layout effect 里清空 Redux 并记下新范围。这样旧 ID 连在 effect 执行前的那一帧也不可用。首次挂载同样先建立范围，清掉无法证明归属的旧 ID。

URL 不编码选择，所以 Back/Forward 恢复的是地址和查询键，不恢复选择。若产品要求跨筛选保留，就要把它定义成独立的“已选对象集合”，批量操作前再次展示范围并重新验证。

## 打开意图守住抽屉

先打开报表 42，趁加载时关闭，又打开报表 61。如果上一笔 GET 更晚回来，直接把它交给当前抽屉，会把 42 的详情装进 61 的表单。即使重新打开的还是 42，这也是一次新的编辑。

工具栏只从当前范围内的已选集合取 ID。切换前先让用户处理未保存的草稿。发 GET **之前**分配新的 `sessionId`，连同账户和报表 ID 记录成 open intent (打开意图)，抽屉马上显示加载中。详情验过后沿用这一个 `sessionId` 建立编辑会话。

只有仍匹配当前意图的响应能把抽屉从 loading 变为可编辑。关闭、切账户或改开另一条记录都会同步作废旧意图。旧响应最多写进自己账户和报表 ID 对应的详情缓存。

抽屉从加载中进入可编辑或错误状态。GET 失败、JSON 无效、返回 ID 错误或 ETag 不是强标签时，抽屉显示“详情无法读取或验证”，给出重试和关闭入口。重试沿用当前打开意图、重新验证响应。用户若关掉或改开了另一条，这次重试同样要核对意图。

这次 GET 要为下一次写入建立基线，取数时有两层可能复用旧结果：

- **查询缓存。** 先取消同一详情键的旧读取，等查询库完成取消，再发新请求。即使设置 `staleTime: 0`，未被取消、仍在途的请求也可能被同键读取复用。
- **要求 HTTP 缓存重新验证。** 请求用 Fetch 的 `cache: "no-cache"`：HTTP 缓存里有对应响应就发条件请求，没有就发普通请求，然后更新缓存。它不同于完全跳过缓存的 `no-store`（HTTP 缓存的 `no-cache` 与 `no-store` 语义见[一份 HTTP 响应什么时候可以直接复用，什么时候必须回源确认？](../../engineering-foundations/services/http-caching-and-conditional-requests.md#常用指令各允许什么)）。本例假定 Service Worker 不会把它替换成旧的本地响应。

还有一种等待发生在 GET 之前。若同一详情键的旧 PATCH 正在结算，成功回调可能还要取消这个键上的读取。此时新抽屉先显示加载中，等旧 PATCH 及其缓存回调结束，再检查这次打开仍有效，才开始 GET。记录这笔旧写入的一层要比抽屉活得久，作用范围是账户和报表构成的详情键。

## 一次编辑会话由五件东西组成

详情校验通过后，编辑器新建会话：

1. **基线**：GET 返回的规范表示，保存一份用于比较。
2. **ETag** 与基线在同一响应里返回，例如 `"acct-a-report-42-v7"`。提交时服务器用它核对基线对应的版本。
3. **草稿**：从基线复制出来的用户输入。键入只改草稿，列表查询的更新不会覆盖它。
4. **字段状态**：同步错误、异步校验票据与结果、dirty 标记、服务器返回的字段错误。
5. **会话身份**：沿用发 GET 前生成的 `sessionId`。表单子树用它作 React `key`，重新打开同一记录也会有一份新草稿。[key 决定状态属于谁](react-update-model.md#key%20决定状态属于谁)

两步共用这一份会话、基线和草稿，切换步骤不重置。第 2 步的“返回”回到第 1 步，草稿和基线不变；“保存”从任何一步都对整份草稿做最终校验，收件人有错就回第 1 步，备注等字段有错就回第 2 步。草稿有改动时，离开前让用户保存、继续编辑或明确丢弃。

## 联动字段与动态行

`delivery.channel` 为 `email` 时显示收件人，且至少要有一个有效地址；为 `download` 时隐藏收件人。未保存的会话可以暂存隐藏的输入，但序列化器只提交当前模式允许的字段。本例 API 还约定：服务器规范化 `download` 表示时删除 `recipients`。成功后从服务端的规范表示重建草稿，已被服务端移除的字段就不会因为本地暂存而复活。

收件人在 API 里是字符串数组，表单里每一行另有一个只存在于客户端的 `clientId`。它在添加时生成一次，行移动、删除或显示错误时继续用作 React `key` 和焦点关联；它不是邮箱，也不是服务器 ID，不进请求。

## 异步校验用票据认领结果

校验分两层。同步检查看字段是否适合当前模式，例如 email 至少一条地址；异步检查调用可用性接口。客户端的检查只为及时反馈，服务端校验才是最终裁决。

能等到提交才检查的字段，可以只把服务端错误映射回控件。若希望输入时就反馈，旧地址的校验可能晚于新地址返回。只比较当前文本也挡不住切换组织、删掉再加一行或重新打开会话。把这一轮检查的条件一起记录下来，返回时才能确定错误属于哪个字段和哪次输入。

每次异步请求生成一个 validation ticket (校验票据)。用 `sessionId` 和 `clientId` 找到哪次打开里的哪一行，用 generation (代次) 计数区分该行的历次校验。快照记下去掉首尾空格的地址，以及检查收件人可用性时使用的组织 `organizationId`。地址或组织变化后，若仍需校验，就在同一事件里递增代次并用新票据替换旧票据。只需作废时，例如切到 download、删行或关抽屉，则递增代次并删除旧票据。返回的结果只有和当前票据对得上，才能改字段错误。

下图让两次邮箱校验乱序返回，再切换通知方式并重开抽屉，追踪每份结果返回时还能否写入字段错误。

~~~mermaid
%%{init: {"sequence": {"mirrorActors": false, "actorMargin": 54}}}%%
sequenceDiagram
    participant E as 编辑器
    participant V as 可用性接口
    Note over E,V: 会话 edit-A，收件人 recipient-1，组织 org-a
    E->>V: gen 1，old@example.test
    E->>V: 改地址：gen 2，reader@example.test
    V-->>E: gen 2 先返回
    Note over E: 票据匹配<br/>更新字段错误
    V-->>E: gen 1 后返回
    Note over E: 票据已过期<br/>忽略结果
    Note over E,V: 切到 download，隐藏字段<br/>代次增至 3，删除票据
    E->>V: 切回 email：按当前草稿发 gen 4
    Note over E,V: 关闭抽屉，作废 edit-A 票据<br/>重开为 edit-B，仍用 recipient-1
    V-->>E: edit-A 的 gen 4 返回
    Note over E: 旧会话票据已作废<br/>忽略结果
~~~

每行返回 `valid`、`invalid`、`unavailable` 或 `stale`。步骤协调器知道这次检查的是哪一行，遇到 `invalid` 就能回到对应步骤并聚焦字段。网络失败返回 `unavailable`，保留草稿、允许重试。票据已过期返回 `stale`，当前错误提示保持原状。`ok: false` 且没有可读消息时，用“该地址未通过校验”兜底。

## 一次只能有一个尝试所有者

“继续”要校验第 1 步，“保存”要校验整份草稿，两者都会为同一个收件人发票据。若两个按钮先后触发，保存校验会使步骤校验的票据作废，还可能在步骤推进前就发 PATCH。让点击处理器同步占用同一个闩锁，先到的尝试才能继续。闩锁记住的是**这一次尝试对象**，同一会话下的两次保存也各有自己的身份。下图追踪结果发布与闩锁释放的先后。

~~~mermaid
%%{init: {"flowchart": {"wrappingWidth": 320}}}%%
flowchart TD
    EDIT["编辑中<br/>闩锁空闲"]
    EDIT -->|"继续，取得闩锁"| STEP["校验第 1 步<br/>通过则进入第 2 步"]
    EDIT -->|"保存，取得闩锁"| VALIDATE["校验同一份草稿快照"]
    VALIDATE -->|"通过且身份匹配"| SAVE["发条件 PATCH<br/>等待回执与缓存处理"]
    STEP --> PUBLISH["发布步骤、字段错误<br/>或保存结果"]
    VALIDATE -->|"失败或暂不可用"| PUBLISH
    SAVE --> PUBLISH
    PUBLISH --> RELEASE["释放闩锁"]
    VALIDATE -->|"取消本次保存"| CANCEL["作废票据并释放"]
~~~

除校验阶段明确提供的取消入口外，图中从取得到释放是同一次尝试。强制离开抽屉的处理见下段。

- 所有者在点击处理器里**同步**取得，后来者立即得到 busy，不运行校验也不发请求。同步取得是为了在 React 重渲染之前挡住双击。
- 持有期间，界面禁用两步内的输入、继续/返回、保存、校验重试、切换记录和关闭；同时，这些入口的事件处理器自己也要检查闩锁，不能只依赖按钮的 `disabled`。
- 尝试一直持有闩锁，直到步骤或错误已发布给表单状态，保存成功时还要等缓存核对结束。这里的“发布”指向表单提交状态更新，浏览器实际绘制可以在之后。`await` 后再次核对尝试身份和会话，只有仍归属的结果能推进步骤或显示错误。
- 步骤校验出错时，把错误关联到字段并聚焦第一个错误控件（错误提示的写法见[可访问的表单](../html-css/accessible-forms-and-submission.md)）。

若浏览器历史变化、换账户或父组件卸载强制关闭抽屉，步骤校验可以作废，处于 validating 的保存也可以取消。随后作废打开意图和当前 `sessionId`。若已经发送 PATCH，旧会话只失去修改表单的资格，同键写入仍由协调层跟踪到结算。

## 从校验到写入：validating → saving

同步校验通过后可以直接提交。异步检查若验的是旧地址，等结果返回却重读表单，就可能提交未经校验的新地址。下面从同一份草稿和版本快照校验并生成补丁。

保存分两个阶段，共用同一个所有者：

1. **validating。** 保存入口为这次尝试生成 `submitId`。取得闩锁后，复制一份后续只读的快照，包含会话、提交 ID、账户、报表、基线、ETag、组织和草稿。表单自己的阶段状态负责提示和锁定，因为 mutation 还没启动。校验只读这份快照。网络暂不可用时保留输入，供用户重试。点“取消本次保存”会作废票据并释放闩锁，迟到的校验无法触发 PATCH。
2. **saving。** 全部校验通过后，再核对尝试对象和 `sessionId`。仍归当前尝试时，从**同一份快照、同一份基线**生成补丁，以同一个 ETag 发 PATCH。mutation 的 pending 状态驱动“正在保存…”，随后用快照里的 `submitId` 匹配回执。

### 补丁只写改过的字段

带版本条件的整份替换也能防止覆盖别人已经写入的版本，但编辑器只改收件人和备注，完整替换还得读回并保留其他可写字段。本例沿用 [`If-Match` 版本条件](../../engineering-foundations/services/conditional-updates-and-etags.md)，只从基线和草稿计算需要提交的改动。

以下三种输入分别演示省略、删除和数组替换。空字符串仍是有值的备注，删除用 `null` 表达。[补丁正文怎样解释](../../engineering-foundations/services/conditional-updates-and-etags.md#补丁正文怎样解释)

- 切到下载模式发 `{"delivery":{"channel":"download"}}`，不触及 `recipients`，由服务端规则移除它；
- 显式删除备注发 `{"note":null}`；
- 邮件模式下改了收件人，发送完整的新数组。

本例用户新增了 `analyst@example.test`，把备注改为 “Send after review”。基线是 v7：

~~~http
PATCH /api/accounts/acct-a/reports/42 HTTP/1.1
Content-Type: application/merge-patch+json
If-Match: "acct-a-report-42-v7"

{"delivery":{"recipients":["reader@example.test","analyst@example.test"]},"note":"Send after review"}
~~~

PATCH 的目标由快照里的账户和报表 ID 构造。下面是从 v7 出发、服务器接受了条件写入的分支。另一位管理员先保存时，同一个请求会走后面的 412 分支。

~~~http
HTTP/1.1 200 OK
Content-Type: application/json
ETag: "acct-a-report-42-v8"

{"id":42,"title":"Monthly summary","delivery":{"channel":"email","recipients":["reader@example.test","analyst@example.test"]},"note":"Send after review"}
~~~

这个 mutation 关闭自动重试（`retry: false`），以免把结果不明的写入悄悄重放。`sessionId` 和 `submitId` 只在客户端标识这次提交，用于判断迟到回执是否仍属于当前界面；它们不进 HTTP 正文，也不替代 ETag、授权或服务端幂等键。编辑器不对 PATCH 做乐观替换：它展示本地草稿和明确的 pending 状态，直到服务器确认。

| 返回 | 会话与界面 | 下一步 |
|---|---|---|
| `200`，正文和新强 ETag 可验证 | 按下一节核对缓存 | 失效该账户的列表查询；仍是当前尝试且当前表示与回执一致，才重建草稿 |
| `422` + 可识别的 Problem Details (HTTP 问题详情) | 保留基线和草稿，把合成 API 约定的字段错误放回相应控件 | 修正后重新校验、提交 |
| `412 Precondition Failed` | 保留原基线和完整草稿，表单进入待合并状态 | mutation 结算后重读当前表示，进入三方比较 |
| 网络中断、`5xx`、成功响应正文无法验证 | 保留草稿和原基线，说明“写入结果未确认” | 见[结果不明的写入](editing-sessions-and-conditional-writes.md#结果不明的写入) |

该请求总是随基线带 `If-Match`。若调试时看到服务端要求前置条件的 `428`，先检查发送端是否漏带了标签。[412 和 428 各说明什么](../../engineering-foundations/services/conditional-updates-and-etags.md#412%20和%20428%20各说明什么)

## 成功回执后先核对缓存

拿到 v8 回执时，详情缓存里可能已经不是 v7 了：别的读取可能已把 v8 写进来，也可能已经读到了别人更新的 v9。若无条件用回执覆盖缓存，晚到的 v8 就会盖掉已知的 v9。所以成功回调先取消并等待该详情键的在途读取，再按缓存里的 ETag 分三种情况：

1. **缓存仍等于本次 `If-Match` 的基线（v7）**：用回执 v8 更新缓存。
2. **缓存已等于回执的 ETag（v8）**：同一版本已确认，复用缓存，不必重读。
3. **缓存是别的 ETag（如 v9）或为空**：保留已知值，不让回执覆盖，发一次重新验证的读取确定当前表示。

ETag 是不透明的标签，只比较相等，不按字符串推断新旧；图中的 v7、v8、v9 只是帮助追踪案例的后缀。

![v7 条件请求收到 v8 回执后，先核对详情缓存，再按版本与会话归属决定是否重建草稿](resources/management-success-cache-check.svg)

核对之后才决定当前表单怎么办。只有回执仍属于当前会话和提交尝试（`sessionId`、`submitId` 都匹配），且确认的当前表示的 ETag 等于回执的 ETag，才从规范表示重建草稿。当前表示是别的版本时，保留草稿进入复核；没有已知表示且重读失败时，提示“写入已确认，当前版本无法重读”；已知不同版本但重读失败时，保留旧草稿，并说明这份已知版本是最后观测值、尚未重新确认，不把编辑器静默重置到较旧的 v8。旧尝试的回执只更新它捕获的账户/报表的缓存，不动当前表单。

成功回调用 mutation variables 里的账户、报表和提交身份，而不是组件当前的 props。列表前缀失效后，活跃列表查询按配置重取；若服务端把报表从 published 改成了 open，校准后的列表会按服务端集合移走这一行。

上述“取消同键旧读取再重读”的做法，前提是编辑器是这个详情键唯一的读取者。若应用另有焦点重取、轮询或组件级详情查询，就要让它们共用同一个协调器，或者用独立的核对请求并显式决定是否写缓存。

## 412：三份值比较后由用户确认

回到同一个 v7 起点，换一条结果分支。原收件人 R（`reader@example.test`）之外，本地新增了 A（`analyst@example.test`），备注改成 “Send after review”。另一位管理员先把标题写成 “Monthly summary — May”、备注写成 “Reviewed”。这份 v8 表示带自己的强标签 `"acct-a-report-42-v8-review"`。原 PATCH 带着 v7 标签，收到 412 后，本地改动仍只在草稿中。图中从这次拒绝接到重新读取和下一次提交。

~~~mermaid
%%{init: {"sequence": {"mirrorActors": false}}}%%
sequenceDiagram
    participant E as 我的编辑器
    participant S as 服务器
    participant O as 另一位管理员
    E->>S: GET 报表 42
    S-->>E: 基线 v7<br/>ETag "acct-a-report-42-v7"
    O->>S: 改 title 与 note
    Note over S: 当前版本 v8
    E->>S: PATCH（新增收件人 A、改 note）<br/>If-Match "acct-a-report-42-v7"
    S-->>E: 412，补丁未应用
    Note over E: 等 mutation 结算，取消同键旧 GET
    E->>S: GET，cache: "no-cache"
    S-->>E: v8 表示<br/>ETag "acct-a-report-42-v8-review"
    Note over E: 三方比较，用户逐组确认，以 v8 为新基线
    E->>S: PATCH（只有 recipients）<br/>If-Match "acct-a-report-42-v8-review"
    S-->>E: 200，ETag "acct-a-report-42-v9"
    Note over E: 按成功回执的三种情况核对缓存
~~~

遇到 412，可以保留草稿，让用户打开最新版手工重做。本例若只换成 v8 的 ETag 就重发，会覆盖另一位管理员写的 `Reviewed`。等旧 GET 结算后重新验证，将新读到的 v8 与原基线、本地草稿并排，供用户确认双方都改过的字段。确认后仍用 v8 的 ETag 条件写入。

![按字段比较 v7 基线、本地草稿与 v8 当前值，用户确认后以 v8 为新基线，新补丁只含收件人数组](resources/conflict-three-way-rebase.svg)

`delivery.channel` 和 `recipients` 是联动字段组，不能无条件逐字段拼接。若 v8 已改成 download 并移除了 recipients，而本地新增了 A，逐字段套用会把地址隐藏或丢掉。这时把整个 delivery 组标为冲突，同时展示服务端的下载模式和本地的邮件草稿，让用户明确选择：保留 download 并丢弃收件人，或切回 email 并保留收件人。确认后按最终模式重新跑同步和异步校验，再生成条件补丁。

逐列和 v7 比，就知道该保留什么。标题只在服务端改过，采用 v8 的标题。这个分支的通知组只在本地改过，保留新增收件人。备注双方都改过，用户在图中选择 v8 的 “Reviewed”。于是拿 v8 当新基线再算一次，只有收件人数组仍有差异。

~~~http
PATCH /api/accounts/acct-a/reports/42 HTTP/1.1
Content-Type: application/merge-patch+json
If-Match: "acct-a-report-42-v8-review"

{"delivery":{"recipients":["reader@example.test","analyst@example.test"]}}
~~~

v8 期间没有再变化时，服务器返回 v9：

~~~http
HTTP/1.1 200 OK
Content-Type: application/json
ETag: "acct-a-report-42-v9"

{"id":42,"title":"Monthly summary — May","delivery":{"channel":"email","recipients":["reader@example.test","analyst@example.test"]},"note":"Reviewed"}
~~~

这次成功仍按上一节的三种情况核对缓存。若读取或用户确认之后资源又变了，新的 412 重新走一遍比较和确认；客户端从不静默换 ETag 重发。`If-Match` 用强比较，条件不满足时服务器不执行该方法。

## 结果不明的写入

网络中断、`5xx`，或者 `200` 的正文无法通过校验，都意味着客户端**不知道**写入有没有发生。已发出的 PATCH 即使在客户端中止，服务器也可能已经完成了它，所以不能把 Abort 当作回滚，也不能断定“写入没发生”然后盲目重发。

客户端能做的是：保留草稿和原基线，告诉用户“写入结果未确认”；等客户端请求结算后，发一次重新验证的 GET 核对当前资源。核对也有边界：若服务端仍可能处理那条断开的写请求，GET 的结果和那次写入孰先孰后，要由 API 的回执或一致性契约确定；即使读到的值和草稿一样，也不能证明是这次写入造成的。同理，若更早一次尝试的回执丢失，后来的 412 也不能证明那次写入一定没发生。

“结果不明”之后怎样查清、何时允许用同一个幂等键重放，是通用的未知结果机制，见[写请求超时后，怎样查清结果并安全重试？](../../engineering-foundations/services/deadlines-retries-and-unknown-outcomes.md#超时之后，调用方处于什么状态？)；`PATCH` 不保证幂等、响应丢失后重放得到 `412` 无法区分“自己已写入”与“别人先写”，见条件写章的[412 之后客户端怎么办](../../engineering-foundations/services/conditional-updates-and-etags.md#412%20之后客户端怎么办)。AI 工程里的退款状态机是同一机制的一个领域实例，见[退款请求超时后，怎样查清结果而不重复退款？](../../ai-engineering/runs/external-writes-and-reconciliation.md)。

## 代码：意图、票据、闩锁与补丁

下面依次摘出选择、打开、成功回执核对、字段校验和提交协调的关键接线。`waitForPendingWrite` 等待同一详情键上旧写入及其缓存回调。`mutate` 是调用 PATCH 的适配函数，它将响应或网络异常转成表中对应结果，成功时等 `onPatchSuccess` 完成再返回 `saved`。其余结果由协调器交给表单的 `commit`。像 `getReport`、`rebaseEditor` 这样的函数由应用提供。

> [!example]- 打开意图、成功回执核对、校验票据、尝试闩锁与补丁生成
>
> ~~~ts
> // ---- 选择范围守卫（表格渲染时）----
> const selectionIsCurrent =
>   selectionScope?.accountId === accountId && selectionScope?.status === status;
> const activeIds = selectionIsCurrent ? selectedIds : [];   // 本次渲染就不可用
> useLayoutEffect(() => {
>   if (!selectionIsCurrent) {
>     dispatch(selectionCleared());
>     setSelectionScope({ accountId, status });
>   }
> }, [accountId, status, selectionIsCurrent, dispatch]);
>
> // ---- 读取当前详情：先清同键旧读取，再要求 HTTP 重新验证 ----
> const detailKey = (v: { accountId: string; reportId: string }) =>
>   ["reports", v.accountId, "detail", v.reportId] as const;
>
> async function readCurrentDetail(v: { accountId: string; reportId: string }) {
>   const key = detailKey(v);
>   await queryClient.cancelQueries({ queryKey: key, exact: true });
>   return queryClient.fetchQuery({
>     queryKey: key,
>     queryFn: async ({ signal }) => validateDetailAndStrongETag(
>       await getReport(v.reportId, { accountId: v.accountId, signal, cache: "no-cache" }),
>       v.reportId),
>     staleTime: 0,
>   });
> }
>
> // ---- 打开意图 ----
> type OpenIntent = { sessionId: string; accountId: string; reportId: string };
>
> async function loadOpenIntent(intent: OpenIntent) {
>   if (!sameIntent(activeOpen.current, intent)) return;
>   setDrawer({ kind: "loading", intent });
>   try {
>     await waitForPendingWrite(detailKey(intent));
>     if (!sameIntent(activeOpen.current, intent)) return;
>     const saved = await readCurrentDetail(intent);
>     if (!sameIntent(activeOpen.current, intent)) return;      // 旧意图：只留在缓存
>     setDrawer({ kind: "editing", session: makeSession(intent, saved) });
>   } catch {
>     if (sameIntent(activeOpen.current, intent)) {
>       setDrawer({ kind: "error", intent, message: "详情无法读取或验证；可重试或关闭" });
>     }
>   }
> }
>
> // 历史变化、切账户、卸载也要作废这些身份。
> function invalidateDrawer() {
>   saveCoordinator.cancelValidation();
>   if (activeSessionId.current) {
>     formAttemptGate.cancelStep(activeSessionId.current);
>     invalidateSessionTickets(activeSessionId.current);
>   }
>   activeSessionId.current = null;
>   activeOpen.current = null;
> }
>
> function closeDrawer() {
>   invalidateDrawer();
>   setDrawer({ kind: "closed" });
> }
>
> // ---- 成功回执：按缓存 ETag 三分 ----
> type PatchVars = {
>   sessionId: string; submitId: string; accountId: string;
>   reportId: string; etag: string; patch: Patch;
> };
>
> async function onPatchSuccess(saved: Detail, vars: PatchVars) {
>   const key = detailKey(vars);
>   await queryClient.cancelQueries({ queryKey: key, exact: true });
>   const cached = queryClient.getQueryData<Detail>(key);
>   let latest = cached;
>   let revalidationFailed = false;
>   if (cached?.etag === vars.etag) {                 // 1. 仍是基线：写入回执
>     queryClient.setQueryData(key, saved);
>     latest = saved;
>   } else if (cached?.etag !== saved.etag) {         // 3. 别的版本或空：重读
>     try { latest = await readCurrentDetail(vars); } catch { revalidationFailed = true; }
>   }                                                 // 2. 已等于回执：复用
>   void queryClient.invalidateQueries({ queryKey: ["reports", vars.accountId, "list"] });
>   if (!isCurrentAttempt(vars)) return;              // 旧尝试：不动当前表单
>   if (latest && latest.etag !== saved.etag) showSavedButChangedReview(saved, latest, { revalidationFailed });
>   else if (latest) rebaseEditor(saved);
>   else showSavedButCurrentUnconfirmed(saved);
> }
>
> // ---- 校验票据 ----
> type Recipient = { clientId: string; value: string };
> type Ticket = { sessionId: string; clientId: string; generation: number; snapshot: string };
> type Outcome =
>   | { kind: "valid" } | { kind: "invalid"; message: string }
>   | { kind: "unavailable"; message: string } | { kind: "stale" };
>
> const latestTicket = new Map<string, Ticket>();
> const generation = new Map<string, number>();
> const keyOf = (sessionId: string, clientId: string) => `${sessionId}:${clientId}`;
>
> async function validateRecipient(
>   sessionId: string, row: Recipient, organizationId: string,
>   check: (i: { value: string; organizationId: string }) => Promise<{ ok: boolean; message?: string }>,
>   showIssue: (message: string | undefined) => void,
> ): Promise<Outcome> {
>   const key = keyOf(sessionId, row.clientId);
>   const value = row.value.trim();
>   const snapshot = JSON.stringify({ value, organizationId });
>   const ticket = { sessionId, clientId: row.clientId, generation: (generation.get(key) ?? 0) + 1, snapshot };
>   generation.set(key, ticket.generation);
>   latestTicket.set(key, ticket);
>   const stillCurrent = () => {
>     const t = latestTicket.get(key);
>     return t?.generation === ticket.generation && t.snapshot === snapshot;
>   };
>   try {
>     const result = await check({ value, organizationId });
>     if (!stillCurrent()) return { kind: "stale" };
>     if (result.ok) { showIssue(undefined); return { kind: "valid" }; }
>     const message = result.message?.trim() || "该地址未通过校验";
>     showIssue(message);
>     return { kind: "invalid", message };
>   } catch {
>     if (!stillCurrent()) return { kind: "stale" };
>     const message = "暂时无法验证；保留当前草稿";
>     showIssue(message);
>     return { kind: "unavailable", message };
>   }
> }
>
> function invalidate(sessionId: string, clientId: string, showIssue: (m: string | undefined) => void) {
>   const key = keyOf(sessionId, clientId);
>   generation.set(key, (generation.get(key) ?? 0) + 1);
>   latestTicket.delete(key);
>   showIssue(undefined);
> }
>
> // ---- 会话级尝试闩锁：Continue、Save、Retry 共用 ----
> type FormAttempt = { sessionId: string; kind: "step" | "save" };
>
> function createFormAttemptGate() {
>   let active: FormAttempt | null = null;
>   return {
>     begin(a: FormAttempt) { if (active) return false; active = a; return true; },
>     owns(a: FormAttempt) { return active === a; },
>     release(a: FormAttempt) { if (active === a) active = null; },
>     cancelStep(sessionId: string) {
>       if (active?.kind === "step" && active.sessionId === sessionId) active = null;
>     },
>     busy() { return active !== null; },
>   };
> }
>
> async function runStepAttempt(gate, sessionId, snapshot, isCurrent, validate, commit) {
>   const attempt: FormAttempt = { sessionId, kind: "step" };
>   if (!gate.begin(attempt)) return { kind: "busy" };        // 同步取得
>   try {
>     const copy = structuredClone(snapshot);
>     const outcome = await validate(copy);
>     if (!gate.owns(attempt) || !isCurrent(sessionId, copy) || outcome.kind === "stale") {
>       return { kind: "stale" };
>     }
>     commit(outcome);                                     // 先更新表单状态，再释放
>     return { kind: "checked", outcome };
>   } finally {
>     gate.release(attempt);
>   }
> }
>
> type SaveInput = Omit<PatchVars, "patch"> & {
>   organizationId: string;
>   baseline: Report;
>   draft: Draft;
> };
> type SaveAttempt = { phase: "validating" | "saving"; owner: FormAttempt; snapshot: SaveInput };
>
> function createSaveCoordinator(gate, currentSessionId, validateSnapshot, mutate, commit, invalidateSnapshot) {
>   let active: SaveAttempt | null = null;
>   return {
>     async submit(input: SaveInput) {
>       const owner: FormAttempt = { sessionId: input.sessionId, kind: "save" };
>       if (!gate.begin(owner)) return { kind: "busy" };
>       try {
>         const snapshot = structuredClone(input);
>         const attempt: SaveAttempt = { phase: "validating", owner, snapshot };
>         active = attempt;
>         const stillMine = () =>
>           active === attempt && gate.owns(owner) && currentSessionId() === snapshot.sessionId;
>         const validation = await validateSnapshot(snapshot);
>         if (!stillMine() || validation.kind === "stale") return { kind: "stale" };
>         if (validation.kind !== "valid") {
>           commit(validation);
>           return validation;
>         }
>         attempt.phase = "saving";
>         const { sessionId, submitId, accountId, reportId, etag, baseline, draft } = snapshot;
>         const outcome = await mutate({
>           sessionId, submitId, accountId, reportId, etag, patch: makePatch(baseline, draft),
>         });
>         if (!stillMine()) return { kind: "stale" };
>         if (outcome.kind !== "saved") commit(outcome);
>         return outcome;
>       } finally {
>         if (active?.owner === owner) active = null;
>         gate.release(owner);
>       }
>     },
>     cancelValidation() {                                   // 只在 validating 阶段有效
>       if (active?.phase !== "validating") return false;
>       const { snapshot, owner } = active;
>       active = null;
>       gate.release(owner);
>       invalidateSnapshot(snapshot);
>       return true;
>     },
>   };
> }
>
> // ---- 补丁与重建 ----
> type Report = {
>   id: number; title: string;
>   delivery: { channel: "email" | "download"; recipients?: string[] }; note?: string;
> };
> type Draft = { channel: "email" | "download"; recipients: Recipient[]; note?: string };
> type Patch = {
>   delivery?: { channel?: "email" | "download"; recipients?: string[] }; note?: string | null;
> };
>
> function makePatch(baseline: Report, draft: Draft): Patch {
>   const patch: Patch = {};
>   const delivery: NonNullable<Patch["delivery"]> = {};
>   if (draft.channel !== baseline.delivery.channel) delivery.channel = draft.channel;
>   if (draft.channel === "email") {                        // 隐藏的收件人不序列化
>     const recipients = draft.recipients.map(row => row.value.trim());
>     if (JSON.stringify(recipients) !== JSON.stringify(baseline.delivery.recipients ?? [])) {
>       delivery.recipients = recipients;                    // 数组整体替换
>     }
>   }
>   if (Object.keys(delivery).length) patch.delivery = delivery;
>   if (draft.note !== baseline.note) patch.note = draft.note ?? null;   // null = 删除
>   return patch;
> }
>
> function draftFromServer(saved: Report, newClientId: () => string): Draft {
>   return {
>     channel: saved.delivery.channel,
>     recipients: (saved.delivery.recipients ?? []).map(value => ({ clientId: newClientId(), value })),
>     ...(saved.note === undefined ? {} : { note: saved.note }),
>   };
> }
> ~~~

同一套生命周期也适用于独立的详情路由：它不依赖表格入口，只要新建会话、读取当前详情与 ETag，再沿用同样的草稿、校验和条件提交规则。换用表单库时，库里的 dirty、error、reset 状态同样要按会话和结果归属来处理。

## 保存结果正确之后，界面能及时跟上吗？

保存后的表格可以重读，编辑器也已经知道怎样把迟到回执落到正确的位置。接下来回到报表明细：即使数据归属正确，搜索词每变一次就重算全表，输入也可能卡顿。下一章沿用 May、April 说明怎样先显示用户输入，再让结果赶上。[昂贵更新时，怎样让输入保持即时？](urgent-and-deferred-updates.md)

> [!info]- 来源
> - 路由模式、查询参数与导航（“案例”“选择怎样跨页保留”）：[React Router: Picking a Mode](https://reactrouter.com/start/modes)、[`useSearchParams`](https://reactrouter.com/api/hooks/useSearchParams)、[`useNavigate`](https://reactrouter.com/api/hooks/useNavigate)；截至 2026-11-13 官方文档为 v8.5.1，示例用 Declarative Mode。
> - 查询键、pending/error/fetching、取消、mutation 缓存更新与失效（“打开意图”“成功回执后先核对缓存”）：[Query Keys](https://tanstack.com/query/latest/docs/framework/react/guides/query-keys)、[Queries](https://tanstack.com/query/latest/docs/framework/react/guides/queries)、[Query Cancellation](https://tanstack.com/query/latest/docs/framework/react/guides/query-cancellation)、[`useMutation`](https://tanstack.com/query/latest/docs/framework/react/reference/functions/useMutation)、[Updates from Mutation Responses](https://tanstack.com/query/latest/docs/framework/react/guides/updates-from-mutation-responses)、[Query Invalidation](https://tanstack.com/query/latest/docs/framework/react/guides/query-invalidation)；截至 2026-11-13 为 v5 Latest，本地复现版本 `@tanstack/react-query` 5.107.1。
> - Fetch 的 `no-cache` 模式（有缓存响应时发条件请求、否则普通请求，并更新缓存）：[Fetch Standard §2.2.5 Requests](https://fetch.spec.whatwg.org/#concept-request-cache-mode)，Living Standard 截至 2026-10-19。
> - 会话状态与 key 重置（“一次编辑会话由五件东西组成”）：[Preserving and Resetting State](https://react.dev/learn/preserving-and-resetting-state)。
> - 强 `If-Match` 比较与 `412`（“412：三份值比较”）：[RFC 9110 §13.1.1](https://www.rfc-editor.org/rfc/rfc9110.html#section-13.1.1)；Merge Patch 的 `null` 删除与数组整体替换（“补丁只写改过的字段”）：[RFC 7396](https://www.rfc-editor.org/rfc/rfc7396.html)。字段形状、下载模式规范化和错误映射是本合成 API 的约定。
> - Problem Details 允许接口契约扩展错误成员（保存结果表中的 `422`）：[RFC 9457 §3.2 与 §4.1](https://www.rfc-editor.org/rfc/rfc9457.html#section-3.2)。字段对应关系由本合成 API 约定。
> - 选择 slice 的 Redux 版本：Redux Toolkit 2.14.0、React Redux 9.3.1，见 [Redux 与异步工作流](redux-state-and-async-workflows.md)。
