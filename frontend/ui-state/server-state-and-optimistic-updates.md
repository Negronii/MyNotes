# 服务端数据怎样缓存、刷新和乐观更新，迟到的响应又归谁？

从 oldest 按 Back 回到 recent 时，路由能恢复读取条件。如果 recent 的行刚读过，页面能否立即用上它们？当 oldest 的响应这时才到，又该写到哪里？本章让路由继续交付已提交的 `sort`，把浏览器里的报表行副本交给查询缓存。读路径走通后，再看怎样在服务端确认之前显示一次行内修改。[路由与 loader](routing-and-loaders.md)

## 案例：同一份报表、两个排序、两个账户

打开账户 `acct-a` 下的 `/reports/42?sort=recent#summary`。首屏附带 May（`r-104`）、April（`r-103`）两行和它们所属的账户、报表、排序。查询缓存接过这份结果，负责后续读取和刷新。每行多了一个“标为已审阅”按钮，用来把 `reviewed` 从 `false` 改为 `true`。

用户依次做这些事：先看 recent（May、April），切到 oldest（April、May），在 oldest 下把 April 标为已审阅，最后切换到账户 `acct-b`。我们要保证三件事：每个排序显示自己那份服务端结果；April 的已审阅状态在保存期间立即可见、失败后撤去、成功后与服务器一致；`acct-a` 的行永远不会出现在 `acct-b` 下。

只在导航时取数，用[路由 loader](routing-and-loaders.md)就够了。留在页面时也要刷新，可以用 [Effect 读取并守住结果归属](react-update-model.md)。若列表和详情都要读同一份行，两处各自读取会重复请求。从 oldest 切回 recent 时，也要另存 recent 才能复用。

查询缓存按键存储结果，让组件订阅当前这份数据。路由仍管理排序，取数函数仍负责访问服务和校验响应。应用要定义键的输入、失效时机，以及换账户时怎样清理。

示例用 TanStack Query v5（官方 v5 Latest 文档，核对于 2026-11-12；相关章节的本地复现版本为 5.107.1）。机制本身不依赖这个库，本章末尾另给 ahooks 的对应实例。

## 查询键就是结果的身份

若缓存只用报表号 `42` 作键，oldest 的行会覆盖 recent，两个账户也会共用一格。把决定结果的参数都列进 query key (查询键)，每种读取条件就有自己的格。查询函数 `queryFn` 用这一组参数去取数。本例的键是：

~~~ts
["reports", "acct-a", "42", "rows", "recent"]
~~~

图中从左到右沿账户、报表、数据类型、排序走到具体结果。完整键读写一格。对单张报表标记数据失效时，选到 `"rows"` 为止的前缀，可以覆盖其全部排序。退出账户时用更短的账户前缀移除整组缓存。图展示的是 A 的两个排序都已有结果后、B 尚未读取的时刻。

![报表行查询键按账户、报表、rows、排序分层；报表前缀用于失效全部排序，账户前缀用于整体移除，acct-b 下没有缓存](resources/react-query-key-tree.svg)

若再加筛选、搜索词或页码，将它们放进键的各段或同一个参数对象。默认的 `#summary` 只负责浏览器定位。如果应用主动把某个片段转换为读取条件，才把转换后的值放进键。

| 阶段 | 当前键 | 列表与提示 |
|---|---|---|
| 初始路由 | `…/rows/recent` | 路由随页面交付的 May、April 作为这个键的初始数据，直接显示 |
| 点“最早优先” | 路由提交 `sort=oldest`，键变为 `…/rows/oldest` | 该键无缓存时，将同账户、同报表的完整首屏行排成 April、May，标明尚待确认，禁用行内操作 |
| oldest 响应到达 | 只写 `…/rows/oldest` | 列表显示这份结果。若 recent 原先还在后台刷新，其响应只能写 recent 键 |
| 切换到 `acct-b` | `["reports", "acct-b", "42", "rows", sort]` | 没有 B 的缓存或路由行时，显示等待或空状态；绝不把 A 的行当成 B 的结果 |

第二行的本地重排只适用于同一账户下同一报表、成员完全相同的一组行。换报表或改变筛选、搜索、页码时，旧集合即使重新排序也无法补出缺少的行，页面要等当前键的结果。

## 异步结果按身份归属

先发 recent，再发 oldest。如果回调都只负责“把响应设为当前列表”，先返回的 oldest 会被后返回的 recent 覆盖。解决办法是在发起时保留请求所属的账户、筛选等输入，收到结果时用那组值选择落点。身份可以保存在闭包、查询键、提交参数或 Redux action 的 `meta`（元数据）里。

- **存哪一份结果。** 有多个缓存格时，仍可采用的响应写进自己的格，当前视图只订阅当前键。只有一个预览或表单槽时，响应要匹配那里当前等待的身份才可写入。
- **同一份结果的哪一轮。** 从 recent 切到 oldest 又回 recent，查询键可以相同，两次读取却是不同的尝试。若自己的实现允许它们同时在途，需用请求编号判断当前等哪一轮。服务端数据能否替换已知结果，还要看读写契约或服务端提供的版本。请求先后本身说明的是客户端在等什么。
- **写入成功后的两个去向。** 回执即使已不属于当前表单，仍要用提交时的身份处理原资源的缓存，例如核对并更新仍可用的副本，或让它下次读取时重新验证。是否更新当前表单，要另查编辑会话和提交身份。

取消负责尽早停止工作。采用结果前照样要做归属判断，服务端已经发生的写入则由服务端协议处理。[取消与超时停得住什么？](../javascript/cancellation-timeouts-and-concurrency.md)

下图让两份读取都完成。在第 ④ 步，查询缓存仍可保留 recent 的结果，单槽界面则只认 oldest。这与下文使用 `signal`、可能提前取消 recent 的代码是同一原则下的两个时序。

![同一组发起与到达次序下，查询缓存把迟到的 recent 结果写进自己的格但不显示，单槽状态把它与当前所有者比较后丢弃](resources/async-result-landing.svg)

下表是本书各处的实例。它们的身份长得不一样，机制相同：

| 场景 | 发起时记住什么 | 返回时在哪里核对 | 过期或不匹配时 | 详见 |
|---|---|---|---|---|
| Effect 里手写请求 | 发起时捕获的请求编号和排序 | cleanup 检查本轮回调是否有效，render 检查结果能否确认当前选择 | 清理后丢弃。清理前写入的旧结果也无法确认新选择 | [React 更新模型](react-update-model.md) |
| 页面处理器里的请求 | 递增的请求序号，配合中止 | 组件持有的最新序号 | 丢弃，并中止旧请求 | [失败该由哪一层处理](../javascript/error-handling-across-layers.md) |
| 防抖搜索、请求 Hook | 请求代次（generation），每次输入或参数变化加 1 | ref 里的最新代次 | 丢弃 | [包装函数](../javascript/wrapping-functions.md)；ahooks 实例见本章末 |
| 路由导航 | 每次导航本身 | 路由器的当前导航 | 丢弃，并 abort `request.signal` | [路由与 loader](routing-and-loaders.md) |
| 查询缓存 | query key：输入本身就是身份 | 每个键一格 | 写进自己的格，不显示 | 本章 |
| mutation 回执 | 提交时的 variables（账户、报表、排序、行 ID） | 提交时指向的键和行 | 更新原键里仍存在的副本，按报表前缀标记失效 | 本章 |
| Redux 异步请求 | `createAsyncThunk` 的 `meta.requestId` | state 里的 `currentRequestId` | 丢弃 | [Redux 与异步工作流](redux-state-and-async-workflows.md) |
| 编辑抽屉的打开 | open intent：`sessionId + accountId + reportId` | 当前打开意图 | 只写自己的详情缓存，不初始化抽屉 | [编辑会话与条件写入](editing-sessions-and-conditional-writes.md) |
| 字段异步校验 | validation ticket：`sessionId + clientId + generation + snapshot` | 每个字段的最新 ticket | 返回 stale，不改字段错误 | 同上 |
| 保存尝试 | `sessionId + submitId` | 当前会话的 attempt owner | 只更新缓存，不改当前表单 | 同上 |

用响应到达时的 props 推断它属于谁，可能把 `oldest` 的行写到刚切回的 `recent`。同理，数组下标在换序后可能指向另一行。即使两份结果内容相等，还是要按发起时的键和请求身份判断归属。

## 首屏数据、占位与新鲜度

若必须拿到最新数据才能展示，可以等本次读取完成。这里路由刚交付了 recent，挂载时再发同一请求并不总有必要。可以先展示这份已知归属的数据，再按新鲜期决定是否刷新。

**`initialData` (初始数据)** 可以把首屏随路由交付的行写进空缓存。账户、报表和排序都要与当前键相符。若路由知道这批数据的时间，给 `initialDataUpdatedAt` 传毫秒时间戳。否则缓存会从客户端初始化时刻起算新鲜期，可能把较早的数据多留一会儿。

**`placeholderData` (占位数据)** 不写入缓存，查询结果带 `isPlaceholderData` 标记。它常用来在切换键时暂留上一个键的行。用之前先确认上一个键的账户就是当前账户，在界面上标明这些行尚未得到新条件的确认，并禁止在占位行上操作；绝不能拿其他账户的数据作占位。本例主线不用它，而是在成员完全相同的同账户行上做本地重排。

**`staleTime` (新鲜期)** 决定客户端把数据当作新鲜的时长。本例设 30 秒。在默认策略下，挂载、标签页重新可见或网络恢复时，只有过期了才会自动重取。手动失效可以提前让数据过期。用户切到 oldest 再按 Back 时，路由把 `sort` 恢复成 recent，组件先用该键的缓存，再按新鲜度决定是否后台重取。

## 用 status 和 data 一起决定显示

先看 `data` 是否有可显示的结果。空数组表示读到了零行，`undefined` 表示还无数据。`status` 区分等待首次结果、成功和失败，`fetchStatus` 区分正在读取、暂停待网和空闲。后台刷新失败时，同一个键可能同时有 `status: "error"` 和上次成功的 `data`，可以保留行并说明刷新失败。

本例用普通 `useQuery` 从返回值画错误提示。若要把无数据时的失败交给区域错误边界，可以接上 `throwOnError` 或使用 `useSuspenseQuery`。已有数据时，是否保留旧画面要看查询的错误策略。[查询错误怎样交给边界](react-error-boundaries.md#查询错误怎样交给边界（TanStack%20Query%20v5%20实例）)

| 查询状态 | 判断 | 显示 |
|---|---|---|
| 新键尚无缓存 | `status: pending`，通常 `fetching`；断网时 `paused` | 能用同账户、同报表的完整路由行时先排好并提示未确认。等待或断网暂停时禁用行操作 |
| 已有缓存，后台刷新中 | `success` + `fetching` | 保留行，加轻量的“正在更新”提示 |
| 成功但没有行 | `success`，`data` 为 `[]` | “此报表没有匹配的行”；这是空结果，不是错误 |
| 首次读取失败 | `error`，`data` 为 `undefined` | 有可用的路由行时保留并说明“确认失败”。提供重新读取的入口 |
| 后台刷新失败 | `error`，`data` 仍在 | 保留上次成功的行，说明“刷新失败” |
| 旧键的请求在切换后完成 | 结果属于旧键 | 旧结果留在自己的格里，不显示在当前键下 |

## 乐观更新：在界面层叠加待处理的值

等服务器确认后再显示“已审阅”，适合必须先知道服务端裁决的操作。这里想让 April 的标记立即变化，可以先改查询缓存并在失败时恢复快照。但如果保存期间读到了 May 的新标题，整表回滚也会抹掉这个新结果。

假设 `acct-a` 的报表 42 已经显示 oldest 的结果，用户点 April 的“标为已审阅”。这次 mutation (服务端变更) 的提交参数是 `{ accountId: "acct-a", reportId: "42", sort: "oldest", id: "r-103", reviewed: true }`。保存期间，组件把这份待处理的 variables (提交变量) 与当前账户、报表、排序和行 ID 对上，只在显示时把 April 的 `reviewed` 改成 `true`。查询缓存仍保存已确认的行。

![保存期间查询缓存与待处理 mutation 变量合成界面的状态图](resources/react-server-state-overlay.svg)

这层待处理的显示称为 overlay (界面覆盖层)。图里的两份输入都属于报表 42，对应的读取已因标签页重新可见而更新。缓存中的 April 仍是 `false`，May 已经有了新标题。叠上 April 的待处理变量，两个变化就能一起显示。接下来假设保存失败，保存结算回调 `onSettled` 发起的校准重取也失败。

| 时点 | `acct-a/oldest` 的缓存；匹配的待处理变量 | 界面 |
|---|---|---|
| 标签页重新可见后取到结果，保存仍在等待 | April `reviewed=false`，May 是新标题；变量为 April `reviewed=true` | April 显示 `true`；May 显示新标题 |
| 保存失败，`onSettled` 重取中 | 缓存不变；mutation 仍算 pending | 同上 |
| `onSettled` 重取结束（也失败） | 缓存保留上次重取结果，提交变量退出 pending | overlay 消失，April 回到 `false`，May 新标题仍在 |

成功分支更简单：`onSuccess` 用这次提交的 variables（而不是可能已切换的组件 props）找到原来的键，把服务器返回的 April 行写进去；`onSettled` 让该报表的整个行前缀失效。联网且查询活跃时，匹配的活跃查询立即重取；非活跃的排序只标为失效，等下次使用时再读。`onSettled` 返回的 Promise 完成前，mutation 仍处于 pending，所以 overlay 会一直盖到校准读取结束，不会在“保存成功、校准未到”的间隙闪回旧值。

## 整表快照回滚为什么会丢数据

另一种常见做法是在 `onMutate` 里直接改缓存，并保存整表快照：

~~~tsx
onMutate: async (change, context) => {
  const key = rowKeys.list(change.accountId, change.reportId, change.sort);
  await context.client.cancelQueries({ queryKey: key, exact: true });
  const previous = context.client.getQueryData<Row[]>(key);
  context.client.setQueryData<Row[]>(key, rows =>
    rows?.map(row => row.id === change.id ? { ...row, reviewed: change.reviewed } : row));
  return { key, previous };
},
onError: (_error, _change, snapshot, context) => {
  if (snapshot?.previous !== undefined) {
    context.client.setQueryData(snapshot.key, snapshot.previous);
  }
},
~~~

整表回滚要求保存期间没有其他写入碰这个键。`cancelQueries` 只取消调用那一刻在途的读取。图中从写入乐观缓存后推进 31 秒，已超过 30 秒新鲜期，标签页重新可见又触发一次读取。这个新请求能写入缓存，所以随后回滚会把 May 的新标题擦掉。

~~~mermaid
%%{init: {"sequence": {"mirrorActors": false, "actorMargin": 40, "width": 130}}}%%
sequenceDiagram
    participant UI as 界面
    participant C as 查询缓存<br/>acct-a/oldest
    participant M as mutation
    participant S as 服务端
    UI->>M: 点 April“标为已审阅”
    M->>C: onMutate：cancelQueries<br/>只取消此刻在途的读取
    Note over M: 存快照 previous<br/>April false，May 旧标题
    M->>C: 写入 April reviewed=true<br/>（乐观值）
    M->>S: 发出保存请求
    Note over UI,S: 时钟推进 31 秒，超过 30 秒的 staleTime；标签页重新可见
    C->>S: 标签页重新可见触发重取
    S-->>C: April false，May 新标题
    Note over C: 乐观的 true 被盖掉
    S-->>M: 保存失败
    M->>C: onError：写回快照 previous
    Note over C: April false，May 旧标题<br/>✕ May 的新标题丢失
~~~

快照代表的是“某一刻的整张表”，回滚时它已不是权威值。

选择 overlay 时，需要在每个想提前显示的地方按身份合成待处理值。只读查询缓存的组件仍显示权威副本。直接改缓存可让多个读者一起看到乐观值。使用整表快照回滚时，要保证同一个键在保存期间没有并行写入。

## 同时只允许一次保存

单个按钮可以靠自身的 pending 状态防止重复点击，但这里还会从其他报表行或快捷键触发保存。新的组件实例也未必知道上一笔尚未结束。为简化本例的成功与校准顺序，共享门闩让所有入口看到同一笔正在运行的保存。代价是不同报表行也要串行等待。

本例在同一个 QueryClient 内共享 mutation key。`useIsMutating({ mutationKey })` 控制所有行按钮的可用状态。`submit` 启动前再读 `client.isMutating({ mutationKey })`，这样快捷键也要经过相同检查。调用方统一用 `submit` 进入写入。

若允许多行并发提交，`useMutationState` 会返回多份 pending variables。先按账户、报表、排序和行 ID 过滤。同一行有多份时，还要定一条冲突规则，例如按 `submittedAt` 显示最近提交的待处理值。

## 保存成功之后，读取仍可能更旧

上面的成功路径假设：保存之后发起的校准读取能看到刚才的写入。这叫 read-your-writes (读己之写)，它是服务端读取契约的一部分，客户端无法自行保证；它能保证什么、版本门槛怎样设，见[版本号和 read-your-writes 能保证什么？](../../engineering-foundations/data/caching-and-staleness.md#版本号和%20read-your-writes%20能保证什么？)。若这次读取落到落后的副本上，它会把刚确认的新行换回旧值，而且客户端看到的只是“一次正常的成功读取”。

要么让校准读取到达能看到刚才写入的来源，要么由服务端提供可比较大小的修订号，客户端据此拒绝旧副本。编辑章使用的 ETag 只能判断两个表示是否具有相同标签。遇到另一个标签时，编辑器会重新核实当前表示。[成功回执后先核对缓存](editing-sessions-and-conditional-writes.md#成功回执后先核对缓存)

## 取消停在哪一层

取消分三层，每层只停得住自己那一段：

1. **查询状态。** `queryFn` 读取了 TanStack Query 提供的 `signal` 时，最后一个观察者离开可能触发取消，查询状态回退。若没有读取 `signal`，切键后在途读取通常会完成，并写回旧键。这里讨论的是在途请求的生命周期。
2. **传输。** 网络适配器要把 `signal` 继续传给 `fetch`，浏览器才会中止底层请求。适配器忽略它时，请求仍会完成，但已取消的查询不会接收结果。
3. **服务端。** 无论前两层做了什么，请求一旦到达服务器，服务器都可能继续执行。客户端取消读取只是节省工作，不是授权或写入回滚。

这三层的通用语义见[取消与超时停得住什么](../javascript/cancellation-timeouts-and-concurrency.md)。

下方代码把 `signal` 传给网络层。切走 recent 时如果已无人观察它，查询可以被取消。归属图画的是原读取仍能完成的情形，例如请求没有使用 `signal`，并非每次切键都一定回填旧缓存。

## 缓存生命周期与账户隔离

查询缓存和页面上任何“已确认”的数据，都只是服务端状态的副本，不是授权来源：每次读写仍由服务端按当前主体逐次授权，见[服务怎样逐次确认这个主体能对这份资源做这个动作？](../../engineering-foundations/services/per-request-authorization.md)。客户端这一侧的账户隔离要分三处做：

- **键。** 账户进键，组件读到的缓存自然按账户隔开。
- **组件身份。** 示例以账户和报表共同作为 React key。切换其中任一项时重建列表组件，清除旧视图的本地状态。
- **生命周期。** 退出登录或权限范围变化时，若旧账户的数据不该留在客户端，要按账户前缀显式移除缓存（`removeQueries`），而不只是失效。

同一份行若另有详情键，也要按账户更新或失效，不能只修当前列表。任何账户对不上的备用显示，都不应临时展示旧账户的行。

## 实例：TanStack Query v5 的报表行组件

下面的组件从路由接收已提交的 `accountId`、`reportId`、`sort` 和排序回调。首屏行另带它实际所属的账户、报表、排序和时间。三个条件都相符才写入初始缓存，仅排序不同时才可在这组完整行上本地重排。`QueryClient` 由祖先的 `<QueryClientProvider>` 提供。

`fetchRows` 和 `saveReviewed` 代表应用的网络函数。它们按参数请求指定报表，由服务端逐次授权，再检查 HTTP 状态和 JSON 结构。保存回执还需验证 `saved.id` 与提交 ID 相同，才交给 `onSuccess` 更新行。[TypeScript 能保证什么，外部数据又该怎样验证？](../javascript/typescript-guarantees-and-runtime-validation.md)

> [!example]- 报表行查询与 overlay 乐观更新（TanStack Query v5）
>
> ~~~tsx
> import {
>   useIsMutating, useMutation, useMutationState, useQuery, useQueryClient
> } from "@tanstack/react-query";
>
> type SortOrder = "recent" | "oldest";
> type Row = {
>   id: string;
>   period: string;
>   periodStart: string; // 规范化的 YYYY-MM-DD，可按字典序排序
>   title: string;
>   reviewed: boolean;
> };
>
> const rowKeys = {
>   account: (accountId: string) => ["reports", accountId] as const,
>   lists: (accountId: string, reportId: string) =>
>     [...rowKeys.account(accountId), reportId, "rows"] as const,
>   list: (accountId: string, reportId: string, sort: SortOrder) =>
>     [...rowKeys.lists(accountId, reportId), sort] as const,
>   markReviewed: () => ["reports", "mark-reviewed"] as const
> };
>
> type MarkReviewed = {
>   accountId: string; reportId: string; sort: SortOrder; id: string; reviewed: boolean;
> };
>
> declare function fetchRows(
>   accountId: string, reportId: string, sort: SortOrder, signal: AbortSignal
> ): Promise<Row[]>;
> declare function saveReviewed(
>   accountId: string, reportId: string, id: string, reviewed: boolean
> ): Promise<Row>;
>
> function sortRows(rows: Row[], sort: SortOrder) {
>   return [...rows].sort((a, b) => {
>     const order = a.periodStart.localeCompare(b.periodStart);
>     return sort === "recent" ? -order : order;
>   });
> }
>
> type ReportRowsProps = {
>   accountId: string;            // 当前已登录/选中的账户
>   reportId: string;             // 路由参数
>   sort: SortOrder;              // 已提交的排序
>   onSortChange: (sort: SortOrder) => void;
>   initialAccountId: string;     // 初始行所属的账户、报表与排序
>   initialReportId: string;
>   initialSort: SortOrder;
>   initialRows: Row[];
>   initialRowsUpdatedAt: number | undefined;
> };
>
> function useRows(p: ReportRowsProps, hasMatchingInitialRows: boolean) {
>   const routeRowsMatchKey = hasMatchingInitialRows && p.sort === p.initialSort;
>   return useQuery({
>     queryKey: rowKeys.list(p.accountId, p.reportId, p.sort),
>     queryFn: ({ signal }) => fetchRows(p.accountId, p.reportId, p.sort, signal),
>     initialData: routeRowsMatchKey ? p.initialRows : undefined,
>     initialDataUpdatedAt: routeRowsMatchKey ? p.initialRowsUpdatedAt : undefined,
>     staleTime: 30_000
>   });
> }
>
> function useMarkReviewed() {
>   const client = useQueryClient();
>   const mutation = useMutation({
>     mutationKey: rowKeys.markReviewed(),
>     mutationFn: (c: MarkReviewed) => saveReviewed(c.accountId, c.reportId, c.id, c.reviewed),
>     // 用提交时的 variables 定位键，不读组件当前 props。
>     onSuccess: (saved, c, _onMutateResult, context) => {
>       context.client.setQueryData<Row[]>(
>         rowKeys.list(c.accountId, c.reportId, c.sort),
>         rows => rows?.map(row => (row.id === saved.id ? saved : row))
>       );
>     },
>     // 返回 Promise：校准重取结束前 mutation 仍为 pending，overlay 不会闪回。
>     onSettled: (_data, _error, c, _onMutateResult, context) =>
>       context.client.invalidateQueries({ queryKey: rowKeys.lists(c.accountId, c.reportId) })
>   });
>
>   function submit(change: MarkReviewed) {
>     // 提交级门闩：其他入口也必须经过这里。
>     if (client.isMutating({ mutationKey: rowKeys.markReviewed() }) > 0) return;
>     mutation.mutate(change);
>   }
>   return { isError: mutation.isError, isPending: mutation.isPending, submit };
> }
>
> export function ReportRowsRoute(props: ReportRowsProps) {
>   const scopeKey = JSON.stringify([props.accountId, props.reportId]);
>   return <ReportRows key={scopeKey} {...props} />;
> }
>
> function ReportRows(props: ReportRowsProps) {
>   const { accountId, reportId, sort, onSortChange, initialAccountId, initialReportId, initialRows } = props;
>   const hasMatchingInitialRows = accountId === initialAccountId && reportId === initialReportId;
>   const query = useRows(props, hasMatchingInitialRows);
>   const update = useMarkReviewed();
>   const saving = useIsMutating({ mutationKey: rowKeys.markReviewed() }) > 0;
>   const baseRows = query.data ?? (hasMatchingInitialRows ? sortRows(initialRows, sort) : []);
>   const pending = useMutationState<MarkReviewed>({
>     filters: { mutationKey: rowKeys.markReviewed(), status: "pending" },
>     select: m => m.state.variables as MarkReviewed
>   });
>   const visibleRows = baseRows.map(row => {
>     const change = pending.find(c =>
>       c.accountId === accountId && c.reportId === reportId &&
>       c.sort === sort && c.id === row.id);
>     return change ? { ...row, reviewed: change.reviewed } : row;
>   });
>
>   return (
>     <section>
>       <div role="group" aria-label="行排序">
>         <button type="button" aria-pressed={sort === "recent"}
>           onClick={() => onSortChange("recent")}>最近优先</button>
>         <button type="button" aria-pressed={sort === "oldest"}
>           onClick={() => onSortChange("oldest")}>最早优先</button>
>       </div>
>       {query.isPending && (
>         <p role="status">
>           {query.fetchStatus === "paused" ? "等待网络连接…"
>             : hasMatchingInitialRows ? "正在等待服务端确认当前排序…"
>             : "正在读取当前报表…"}
>         </p>
>       )}
>       {query.isFetching && !query.isPending && <p role="status">正在更新…</p>}
>       {query.isError && (
>         <div>
>           <p role="alert">
>             {query.data === undefined
>               ? hasMatchingInitialRows
>                 ? "确认失败，仍显示这张报表的首屏行。"
>                 : "当前报表读取失败。"
>               : "刷新失败；仍显示上次成功的结果。"}
>           </p>
>           <button type="button" onClick={() => query.refetch()}>重试读取</button>
>         </div>
>       )}
>       {update.isError && <p role="alert">保存失败；已撤去待处理显示，可再次提交。</p>}
>       {update.isPending && <p role="status">正在保存…</p>}
>       {query.data?.length === 0 && <p>此报表没有匹配的行。</p>}
>       <ol aria-busy={query.isFetching}>
>         {visibleRows.map(row => (
>           <li key={row.id}>
>             {row.period} — {row.title}
>             <span>{row.reviewed ? "已审阅" : "未审阅"}</span>
>             <button
>               type="button"
>               disabled={!query.data || query.isPlaceholderData || row.reviewed || saving}
>               onClick={() => update.submit({ accountId, reportId, sort, id: row.id, reviewed: true })}
>             >
>               标为已审阅
>             </button>
>           </li>
>         ))}
>       </ol>
>     </section>
>   );
> }
> ~~~

## 实例：ahooks v3.11 的请求 Hook

一个组件只读一次数据时，可以用 [Effect 的清理函数守住结果归属](react-update-model.md)。若还需要刷新、重试和防抖，ahooks（阿里巴巴开源的 React Hooks 库，按 v3.11.0 核对）把这些请求状态封装进 Hook，应用仍负责取数和传输取消。下例只用组件本地状态，省略了可选的 `cacheKey` 共享缓存。

### useRequest：代次判断过期，cancel 只是忽略

`useRequest(service, options)` 默认在首次渲染后自动请求；`refreshDeps` 里的值变化时，用最新的服务函数再请求一次；等新结果期间，`data` 保留上次成功的值。报表页把已提交的 `sort` 和防抖后的搜索词放进 `refreshDeps`，请求序列就是[路由章给出的那一串](routing-and-loaders.md#页面里另起的请求也要跟已提交值走)。`data` 在新结果到达前仍是旧条件的结果，不代表它已经符合新条件。

它判断过期的方式正是“按身份归属”的单槽版本：每次发起请求，Hook 递增内部的请求代次（count）。v3.11.0 的 `Fetch.runAsync` 在服务 Promise 结算**之后**才比较代次；已过期的请求以 `CancelledError` 拒绝，`run` 会在内部吞掉这个错误。

| 返回值 | 契约 |
|---|---|
| `data / error / loading / params` | 保留的数据、最近记录的错误、当前等待状态、最近一次传给 `run` 的参数；这几项可能来自不同请求 |
| `run` | 启动服务，返回 `void`；失败走 `onError` 等回调 |
| `runAsync` | 启动服务并返回 Promise；调用方要处理失败，被取消的调用也会拒绝 |
| `refresh / refreshAsync` | 用最近一次参数重新请求 |
| `mutate` | 只改 Hook 当前展示的数据；不写服务端，也不同步其他数据所有者 |
| `cancel` | 立即忽略当前请求的结果并结束 `loading`；不是 `AbortController` |

`cancel()` 有两个容易误解的边界。`runAsync` 返回的 Promise 仍要等原服务 Promise 结算后才拒绝，服务 Promise 若永不结算，它也一直 pending；`cancel()` 也不撤销已经发出的网络请求。要停止传输，服务函数本身得接收 `AbortSignal` 并交给 `fetch`。

其他契约：`ready: false` 会阻止请求，手动调用 `run` 也绕不过去；`manual: true` 时要调用 `run` 或 `runAsync` 才请求。服务通过闭包读取 `sort` 时，自动请求不会把它作为参数传给 `run`，所以 `params` 里没有它。v3.11.0 还有 `defaultParams`、`onBefore` / `onSuccess` / `onError` / `onFinally`，以及适合可安全重放读取的 `retryCount` / `retryInterval`。

> [!info] 从 ahooks v2 迁移时的名称变化
> v2 的 `debounceInterval` / `throttleInterval` 在 v3 改名为 `debounceWait` / `throttleWait`；v2 的 `pagination`、`loadMore` 请求选项由 `usePagination`、`useInfiniteScroll` 取代；原来的 `formatResult` 转换要移到服务层。升级前先核对实际依赖版本，不要混用两代选项。

### usePagination：current 来自最近一次调用

为说明分页，单独把报表 42 的合成行数扩为 45，每页 20。用普通 `useRequest` 时，应用要自己记录页码和总数。从 recent 的第 3 页换到 oldest，若保留页码，就只能看到新排序末尾的 5 行。`usePagination` 可以在排序依赖变化时重新从第 1 页读。

`usePagination` 的服务函数接收 `{ current, pageSize }`，返回解析为 `{ total, list }` 的 Promise。前两页各返回 20 行，第 3 页剩 `45 - 2 × 20 = 5` 行。下表里页码由 Hook 控制。

| 操作 | 服务收到的参数 | 返回行数 | `current` 与总数 |
|---|---|---:|---|
| 打开 recent | `(recent, 1, 20)` | 20 | 1，共 45 |
| 下一页 | `(recent, 2, 20)` | 20 | 2，共 45 |
| 再下一页 | `(recent, 3, 20)` | 5 | 3，已到末页（3 × 20 ≥ 45） |
| 排序切到 oldest | `(oldest, 1, 20)` | 20 | 重置为 1，共 45 |

`pagination.current` 按最近一次**调用**的参数计算，不是按最近一次**成功**。所以第 2 页失败时，`data` 仍可能是第 1 页的行，而 `current` 已是 2；界面要把两者分开说：“第 2 页读取失败；下方仍是最近一次成功结果”，并用 `refresh()` 重试当前页。首次请求失败时没有任何行。若 URL 是页码的来源，分页控件也要从 URL 读、通过导航写；只把 URL 页码传进服务函数，不会让 Hook 自己的 `current` 跟着路由走。

~~~tsx
const { data, loading, error, refresh, pagination } = usePagination(
  ({ current, pageSize }) => fetchRowPage({ reportId, sort, current, pageSize }),
  { defaultPageSize: 20, refreshDeps: [reportId, sort] }
);
const lastPage = !data || pagination.current * pagination.pageSize >= data.total;
// “下一页”在 loading、error 或 lastPage 时禁用；错误时用 refresh() 重试当前页。
~~~

### useInfiniteScroll：游标属于排序

按页号跳转时继续用分页控件。若读者要顺着列表往下看，就要累积已经拿到的行，并记住下一段从哪里读。`useInfiniteScroll` 把已累计的数据交给服务函数，由它用 cursor (游标，下一段的读取起点)取下一段，再由 Hook 追加新行。游标属于生成它的查询条件，把 recent 的游标交给 oldest 可能被服务端拒绝。

本例固定在同一账户，用报表 ID 和已提交的 `sort` 给子组件定身份。切排序或报表时，新的 Hook 从空列表和空游标开始，旧行会暂时消失。若产品要保留旧行，就要记下它们来自哪个条件，等新首页成功后再允许继续加载。

~~~tsx
type RowPage = { list: Row[]; nextCursor: string | null };

function SortedRowFeed({ reportId, sort }: { reportId: string; sort: SortOrder }) {
  return <RowFeed key={JSON.stringify([reportId, sort])} reportId={reportId} sort={sort} />;
}

function RowFeed({ reportId, sort }: { reportId: string; sort: SortOrder }) {
  const { data, loading, loadingMore, error, noMore, loadMore, reload } = useInfiniteScroll(
    (current?: RowPage) =>
      fetchNextRowPage({ reportId, sort, cursor: current?.nextCursor ?? null }),
    { isNoMore: current => current != null && current.nextCursor === null }
  );
  // 有 data 时失败按钮调用 loadMore（重试同一游标），没有 data 时调用 reload（重试首页）。
  // ...
}
~~~

续页示例回到 May、April 两行，每次只返回一行，便于看出两种排序的游标如何不同。这里分开走一次首页失败和一次续页失败。

| 操作 | 服务输入 → 返回 | 累计 `data.list` | 界面与下一步 |
|---|---|---|---|
| 首次读取 recent | `(recent, null) → [May], recent:page-2` | `[May]` | 可加载下一页 |
| 加载 recent 下一页 | `(recent, recent:page-2) → [April], null` | `[May, April]` | `noMore` 为真 |
| 提交 oldest；key 更换后首页失败 | `(oldest, null) → error` | 空 | 只有“重试首页”；旧 recent 游标已随旧组件丢弃 |
| 重试 oldest 首页 | `reload() → (oldest, null) → [April], oldest:page-2` | `[April]` | 可加载下一页 |
| oldest 续页失败 | `(oldest, oldest:page-2) → error` | `[April]` | 保留首页；“重试这一页”再用同一游标 |
| 续页重试成功 | `(oldest, oldest:page-2) → [May], null` | `[April, May]` | `noMore` 为真 |

改成滚动自动续页时，可另传滚动容器 `target` 与 `threshold`；首屏太短、没填满容器时，Hook 可能自动继续取下一页。若自动滚动和按钮同时存在，两者可能撞上同一个在途游标，应在服务边界合并相同的 `(sort, cursor)` 请求。v3.11.0 修复了空页导致连续自动请求的问题，但仍要处理空列表、错误和没有下一页这三种状态。

## 单个预览槽和有草稿的写入

报表行继续由查询缓存按键管理。先看一条支线：如果用户勾选的多行只需一份当前预览，Redux 怎样在勾选变化时让旧预览作废？[Redux 怎样管理跨组件的客户端状态和异步请求？](redux-state-and-async-workflows.md)

标为已审阅只改一个字段。用户在抽屉里修改多个字段时，还要保留自己的草稿，并防止覆盖另一位管理员先提交的版本。[编辑表单怎样在别人同时修改时安全保存？](editing-sessions-and-conditional-writes.md)

> [!info]- 来源
> TanStack Query 按官方 v5 Latest 文档核对于 2026-11-12；React 按 19.3 文档；ahooks 按 v3.11.0 源码与文档核对于 2026-11-12。
> - 组件内读取的重复请求、竞态和复用成本（本章案例）见 [React — Fetching data](https://react.dev/learn/synchronizing-with-effects#fetching-data) 与 [TanStack Query v5 — Motivation](https://tanstack.com/query/latest/docs/framework/react/overview#motivation)。ahooks 的共享缓存由 [Cache and SWR（v3.11.0）](https://github.com/alibaba/hooks/blob/v3.11.0/packages/hooks/src/useRequest/doc/cache/cache.en-US.md) 中的 `cacheKey` 开启。
> - v5 默认用 `visibilitychange` 触发浏览器中的焦点重取，见 [Migrating to v5 — Window focus refetching](https://tanstack.com/query/latest/docs/framework/react/guides/migrating-to-v5#window-focus-refetching-no-longer-listens-to-the-focus-event)。
> - 查询键应包含会改变 `queryFn` 结果的变量（“查询键就是结果的身份”）：[Query Keys](https://tanstack.com/query/latest/docs/framework/react/guides/query-keys)。fragment 不作为请求目标发送：[RFC 3986 §3.5](https://www.rfc-editor.org/rfc/rfc3986#section-3.5)。
> - “异步结果按身份归属”汇总的各实例：Effect cleanup 防止过期读取写回：[Synchronizing with Effects](https://react.dev/learn/synchronizing-with-effects)；`createAsyncThunk` 的 `meta.requestId`：[createAsyncThunk](https://redux-toolkit.js.org/api/createAsyncThunk)；ahooks 请求代次：[v3.11.0 Fetch.ts](https://github.com/alibaba/hooks/blob/v3.11.0/packages/hooks/src/useRequest/src/Fetch.ts) L61–65、L90–114、L142–154；路由导航取消见 [React Router Race Conditions（v8.5.1）](https://raw.githubusercontent.com/remix-run/react-router/refs/tags/react-router@8.5.1/docs/explanation/race-conditions.md)。原理归纳是本书的综合。
> - `initialData` 写入缓存、`initialDataUpdatedAt`；`placeholderData` 不进缓存并带 `isPlaceholderData`：[Initial Query Data](https://tanstack.com/query/latest/docs/framework/react/guides/initial-query-data)、[Placeholder Query Data](https://tanstack.com/query/latest/docs/framework/react/guides/placeholder-query-data)。
> - `staleTime` 与过期查询的自动重取入口、按前缀失效：[Important Defaults](https://tanstack.com/query/latest/docs/framework/react/guides/important-defaults)、[Query Invalidation](https://tanstack.com/query/latest/docs/framework/react/guides/query-invalidation)；`invalidateQueries` 默认立即重取活跃查询、非活跃查询等下次使用：[QueryClient.invalidateQueries](https://tanstack.com/query/latest/docs/framework/react/reference/classes/QueryClient#invalidatequeries)。
> - `status` 与 `fetchStatus` 分离、`throwOnError`（“用 status 和 data 一起决定显示”）：[Queries](https://tanstack.com/query/latest/docs/framework/react/guides/queries)、[useQuery](https://tanstack.com/query/latest/docs/framework/react/reference/functions/useQuery)。
> - overlay 与缓存乐观更新两条受支持路径、多笔 pending variables 与 `submittedAt`；mutation 回调收到 variables，`onSettled` 返回的 Promise 会被等待（“乐观更新”“整表快照回滚”“同时只允许一次保存”）：[Optimistic Updates](https://tanstack.com/query/latest/docs/framework/react/guides/optimistic-updates)、[useMutation](https://tanstack.com/query/latest/docs/framework/react/reference/functions/useMutation)。31 秒焦点重取覆盖乐观值、快照回滚丢失新标题的时序，是对等价合成列表的本地回放结果。
> - `queryFn` 的 `AbortSignal`、取消回退查询状态、服务器不一定停止（“取消停在哪一层”）：[Query Functions](https://tanstack.com/query/latest/docs/framework/react/guides/query-functions)、[Query Cancellation](https://tanstack.com/query/latest/docs/framework/react/guides/query-cancellation)。
> - `QueryClientProvider` 与按前缀移除缓存（“缓存生命周期与账户隔离”）：[QueryClientProvider](https://tanstack.com/query/latest/docs/framework/react/reference/functions/QueryClientProvider)、[QueryClient](https://tanstack.com/query/latest/docs/framework/react/reference/classes/QueryClient)。
> - ahooks `useRequest` 自动执行、手动控制与状态：[useRequest](https://ahooks.js.org/hooks/use-request/)；`ready` 阻止调用：[v3.11.0 useAutoRunPlugin](https://github.com/alibaba/hooks/blob/v3.11.0/packages/hooks/src/useRequest/src/plugins/useAutoRunPlugin.ts) L34–41；选项类型：[v3.11.0 types.ts](https://github.com/alibaba/hooks/blob/v3.11.0/packages/hooks/src/useRequest/src/types.ts)；v2→v3 迁移：[upgrade guide](https://ahooks.js.org/guide/upgrade/)（2026-11-06）；版本：[v3.11.0 release](https://github.com/alibaba/hooks/releases/tag/v3.11.0)（2026-10-27 发布，含空页连续请求修复）。
> - `usePagination` 响应形状、页码与 `refreshDeps`：[usePagination](https://ahooks.js.org/hooks/use-pagination/)、[v3.11.0 实现](https://github.com/alibaba/hooks/blob/v3.11.0/packages/hooks/src/usePagination/index.ts) L32–45、L57–67；`useInfiniteScroll` 累积、游标、`loadMore` 与 `reload()`：[useInfiniteScroll](https://ahooks.js.org/hooks/use-infinite-scroll/)、[v3.11.0 实现](https://github.com/alibaba/hooks/blob/v3.11.0/packages/hooks/src/useInfiniteScroll/index.tsx) L29–30、L46–70、L94–100、L115–118。分页重置、续页同游标重试、短首屏自动加载与按钮并用可重复请求同一游标：2026-11-06 / 2026-11-12 以等价合成列表在 React 19.3.1、ahooks 3.11.0 下隔离重放，服务为模拟 Promise，不涵盖真实 HTTP 或滚动。
> - 以 key 重置子组件状态：[Preserving and Resetting State](https://react.dev/learn/preserving-and-resetting-state#option-2-resetting-state-with-a-key)。
