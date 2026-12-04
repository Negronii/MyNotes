# React 怎样把一次用户操作变成界面更新？

用户点了排序按钮，选中态、报表行和请求提示都要跟着变。逐个手改 DOM 时，点击和请求回调都得知道该改哪些节点。React 让组件用当前数据描述整块界面，再把需要的改动写进 DOM。本章从点击走到服务端回执，看看 React 在哪一步读状态、哪一步改 DOM，以及怎样认出迟到的回执。

**案例。** 打开 `/reports/42?sort=recent#summary` 后，页面已经拿到 May、April 两行。“最近优先”与“最早优先”用 `aria-pressed` 标出当前选中项。点“最早优先”，页面先把手头两行排成 April、May，再向服务端确认。这里假定两个排序包含同样的行。若用户在请求结束前点回“最近优先”，界面还要分清哪一次请求得到了确认。

这是一个页内排序原型。`sort` 暂存在组件里，地址只提供首屏输入，后面的路由章会让每次切换都进入 URL 和历史栈。数据和接口为合成示例，行为按 React 19.3 与 React DOM 19.3 核对。

## 一次点击走过哪几步

先只点一次“最早优先”（`oldest`）。处理器排入新排序和这次点击的请求编号 `1`。React 先 render (渲染计算) 得出界面，再 commit (提交) 改 DOM，浏览器随后找机会 paint (绘制)。用 Effect (副作用) 把已提交的选择同步给服务端。图里第一轮提交已经完成换序，第二轮提交才更新确认或失败提示。

~~~mermaid
%%{init: {"sequence": {"mirrorActors": false, "actorMargin": 30, "width": 130}}}%%
sequenceDiagram
  participant H as 事件处理器
  participant R as React render
  participant C as React commit
  participant B as 浏览器
  participant E as Effect
  Note over H: 用户点“最早优先”
  H->>R: 同一批排入<br/>sort = "oldest"<br/>requestId = 1
  Note over H: 处理器里的 sort<br/>仍是 "recent"
  Note over R: 调用组件<br/>派生 April、May<br/>提示“等待请求 #35;1”<br/>不发请求、不碰 DOM
  R->>C: DOM 需要改哪些地方
  Note over C: 写 aria-pressed<br/>调整已有行的顺序<br/>改提示文字
  par 浏览器绘制
    C-)B: DOM 已是新顺序
    Note over B: 之后的渲染机会<br/>样式、布局、绘制
  and Effect：与 paint 的先后不保证
    C->>E: commit 后运行 setup
    Note over E: fetchReports<br/>("oldest")<br/>等响应或失败
  end
  E->>R: 响应回调排入编号 1 的<br/>成功或失败结果
  Note over R,C: 再走一轮 render 和 commit<br/>显示“已确认”或报错
~~~

处理器、Effect 和响应回调都是应用提供的函数。图中处理器已排入 `"oldest"`，此时读到的 `sort` 为何仍是 `"recent"`？

## 处理器读到的是这一轮的状态快照

React 每次调用组件，组件都从那一轮的 state (状态) 读取值，并用这些值创建处理器。闭包让处理器稍后执行时仍能读到创建它的那一轮的值。调用 setter (状态更新函数) 会向 React 排入更新，供随后一次 render 使用。所以 `chooseSort` 调用 `setSort("oldest")` 后，这次调用栈里读到的 `sort` 仍是 `"recent"`。

同一个处理器连续调用两次 `setCount(count + 1)`，两次都基于快照里的 `0` 排入 `1`，结果是 `1`。要让每一步基于队列里上一步的结果，就传 updater (更新函数)：

~~~tsx
const [count, setCount] = useState(0);

function addFromSnapshot() {
  setCount(count + 1); // 排入 0 + 1
  setCount(count + 1); // 仍排入 0 + 1，结果是 1
}

function addFromQueue() {
  setCount(n => n + 1); // 0 → 1
  setCount(n => n + 1); // 1 → 2，结果是 2
}
~~~

本例的 `setRequestId(id => id + 1)` 用 updater，让编号从队列里的待处理值继续递增。

React 用 `Object.is` 比较新旧状态。传给 setter 的值与当前状态是同一个引用时，React 可以跳过这个组件及其子树的重新渲染。原地修改对象再把它传回 setter 就会撞上这一点：例如 lodash 的 `_.merge(cached, patch)` 返回的就是被改过的 `cached` 本身，`setReports(_.merge(cached, patch))` 交给 React 的引用没变，界面可能不更新，而共享这个对象的缓存和其他组件却已经看到了改动。更新状态时要建立新对象；哪些方法原地修改、怎样复制，见[复制一个对象到底复制了什么？](../javascript/copying-and-object-graphs.md)。`Object.is` 本身的规则见[JavaScript 的值有哪些类型，“相等”又有几种？](../javascript/values-types-and-equality.md)。

## render、commit 和 paint 是三件事

**是否调用组件、是否改 DOM、浏览器是否重新绘制，是三个独立的问题。** React 负责前两段，浏览器负责第三段。

**render** 是计算。React 调用组件，组件用父层传来的 props (属性) 和本轮 state 返回 JSX 元素描述。例如用 `sort` 算出按钮的 `aria-pressed`，再决定两行的顺序。一次还未提交的 render 可能被暂停、重来或放弃，所以这一段只做纯计算，发请求和写 DOM 要放到其他阶段。

> [!info]- JSX 怎样变成描述
> 构建工具把 JSX 编译成 `react/jsx-runtime` 的调用，经典转换使用 `React.createElement`。两种写法都会产生 React 可用来协调的元素描述。

render 时 React 还要做 reconciliation (协调)：把新描述和上一次的描述逐个对应起来，算出哪些宿主节点要新建、移动、更新或删除。对应规则由树中位置、元素类型和 `key` 决定，见下一节。

**commit** 是写入。React 把协调出的必要改动应用到宿主树（浏览器里就是 DOM）。一个 setter 不等于一次 DOM 修改：新旧描述相同，React 就不改 DOM。

**paint** 是浏览器的事。commit 结束时 DOM 已经是新顺序，用户看到它却要等之后的渲染机会。React 的 setter、render 次数和浏览器帧之间没有一一对应。浏览器怎样安排渲染机会，见[事件循环怎样安排任务、微任务和渲染？](../browser/event-loop-tasks-and-rendering.md)；DOM 改动后浏览器重做了哪些工作，见[DOM 改动后浏览器重做了什么？](../browser/rendering-pipeline-and-forced-layout.md)。

### 批处理：同一批更新一起提交

React 把多个状态更新合起来处理，这叫 batching (批处理)。本例的点击处理器同时排入 `sort` 和 `requestId`，两项会一起进入同一次提交，界面无需经过“排序变了、编号还没变”的中间状态。处理器仍读原快照。即使计算被重做，或浏览器把多次改动合到一帧，这个例子里的两项更新也会一起生效。

> [!info] 版本差异：批处理的范围
> 用 `ReactDOM.render` 挂载的旧应用会合并 React 点击处理器里的更新，但 Promise 回调里先改列表、再改提示，可能分两轮提交。React 18 起，`createRoot` 创建的根也会批处理同一 Promise 回调、定时器或原生事件处理器里的更新。若第三方集成必须在同一回调里立即读到更新后的 DOM，可用 `flushSync`。React 19 已移除 `ReactDOM.render`。

## key 决定状态属于谁

协调时，React 要确定哪一项新描述可以继续使用原来的组件状态。默认按它在父节点下的位置和组件类型对应。列表里的兄弟项会换位，可以给出 `key`，让同一父节点下类型和 key 都相同的项继续使用原状态。组件类型改变或组件从树里移除时，那份状态随之销毁。组件保留之后，React 再按它的新旧输出决定哪些 DOM 节点可以复用。

完全静态的列表上，位置可以作为身份。报表会重排还会插入，位置不再代表同一条记录。设想每行有一个保存局部输入的子组件：May 行输入了“检查空名称”，April 行输入了“核对响应码”。如果位置仍作 key，顶部插入一条草稿后，原来的 May 输入就会交给草稿。改用稳定的业务 ID，可让状态随记录移动。草稿还没有服务端 ID，要自己生成并保存一次。

| key 方案 | 插入后位置 0 | 位置 1 | 位置 2 |
| --- | --- | --- | --- |
| 下标 `key={index}` | 草稿，却带着 May 的“检查空名称” | May，却带着 April 的“核对响应码” | April，输入为空 |
| 业务 ID `key={row.id}` | 草稿，输入为空 | May，“检查空名称” | April，“核对响应码” |

本例列表写成 `<li key={report.id}>`。May 的 `r-104`、April 的 `r-103` 换序后仍对应原来的节点。key 只需在同一列表的兄弟之间唯一且稳定。下标作 key 时原节点留在位置上，焦点与未受控值也可能关联到另一行。草稿可在创建它的处理器里生成一次 ID（例如 `draft:${crypto.randomUUID()}`），每次 render 都生成则会使该行重新挂载。

**换 key 就是有意重置。** 同一位置上的组件换了 `key`，React 会销毁旧组件、挂载新组件，所有 state 从头初始化。这是丢弃一整块状态的标准做法：切换账户时写 `<ReportsPage key={accountId} … />`，旧账户的成功数据、等待状态和失败记录就不会留到新账户下。反过来，组件一旦被卸载（例如路由离开了整个列表），key 也保不住其中的状态，需要由更高层的所有者保存，见[一份界面状态该由谁持有？](./state-ownership-and-composition.md)。

> [!info]- 实例：ahooks `useDynamicList` 在开发 StrictMode 下的 key 漂移（ahooks v3.11.0，React 19.3.1 本地实测）
> 直接用业务 ID 管身份时，应用还要自己实现插入、删除和移动。若多处编辑列表共用这些操作，可以把数组更新交给一个 Hook，并另外保留每条数据的业务标识。
>
> `useDynamicList` 管理可增删的列表，文档把它的 `getKey(index)` 描述为可保持列表项身份的 key。但在 React 19.3.1 开发 StrictMode 下，初始化和 `insert(0, draft)` 都会让其内部 key ref 重复递增：插入前是 `[May:2, April:3]`，插入后是 `[Draft:5, May:4, April:2]`，May 和 April 的 key 都变了。这是该版本组合下的实测结果，不是 React 的 key 契约。维护依赖 `getKey` 的代码时，应在实际版本和 StrictMode 配置下测试插入、移动和重置；新代码直接用业务 ID 和一次生成的草稿 ID 更稳。同一 Hook 的 `merge(index, items)` 是在指定位置插入多项，不是 lodash 式的对象深合并；`sortList` 只剔除 `null` 和 `undefined`，保留 `0`、`false` 和空字符串。

## 事件、render、Effect 各放什么

三类工作各有位置：

- **由用户这次动作直接触发的一次性工作，放在事件处理器里。** 本例记录新的排序选择和请求编号。
- **能从 props 和 state 算出来的值，在 render 里算。** 本例从 `lastSuccess.reports` 和当前 `sort` 派生可见行。把派生结果再存进一份 state、用 Effect 去同步，会多一轮不必要的更新，还可能短暂显示不一致的中间态。
- **需要跟着已提交界面去同步外部系统的工作，放进 Effect。** 本例按已提交的排序向服务端读取数据。订阅、连接、计时器也属于这一类。

组件把选择 `sort`、本轮请求编号 `requestId`、上次成功结果 `lastSuccess` 和上次失败记录 `lastFailure` 分开保存。编号 `0` 代表路由已交付的首屏结果，随后每换一次排序，编号加一。下方依次接起处理器、Effect、派生值和 JSX。类型、排序函数和首屏输入在折叠块里。

> [!info]- 类型、排序函数与首屏数据
>
> ~~~tsx
> import { useEffect, useState } from "react";
>
> type SortOrder = "recent" | "oldest";
> type Report = { id: string; period: string; periodStart: string; title: string };
> type FetchReports = (sort: SortOrder) => Promise<Report[]>;
> type SuccessfulRequest = { requestId: number; sort: SortOrder; reports: Report[] };
> type FailedRequest = { requestId: number; sort: SortOrder };
>
> const initialReports: Report[] = [
>   { id: "r-104", period: "May", periodStart: "2026-05-01", title: "May report" },
>   { id: "r-103", period: "April", periodStart: "2026-04-01", title: "April report" }
> ];
>
> // periodStart 固定为 YYYY-MM-DD，可按字符串比较；period 只作显示标签。
> // 复制后排序，不改写上游数组。
> function sortReports(reports: Report[], sort: SortOrder): Report[] {
>   return [...reports].sort((a, b) => {
>     const order = a.periodStart.localeCompare(b.periodStart);
>     return sort === "recent" ? -order : order;
>   });
> }
> ~~~

~~~tsx
function ReportsPage({
  initialSort,
  initialReports,
  fetchReports
}: {
  initialSort: SortOrder;
  initialReports: Report[];
  fetchReports: FetchReports;
}) {
  const [sort, setSort] = useState(initialSort);
  const [requestId, setRequestId] = useState(0);
  const [lastSuccess, setLastSuccess] = useState<SuccessfulRequest>({
    requestId: 0,
    sort: initialSort,
    reports: initialReports
  });
  const [lastFailure, setLastFailure] = useState<FailedRequest | null>(null);

  function chooseSort(nextSort: SortOrder) {
    if (nextSort === sort) return;
    setSort(nextSort);
    setRequestId(id => id + 1);
  }
  // 下接 Effect、派生值和 JSX
~~~

处理器只排入新选择和新编号，既没有发请求，也没有直接挪动列表节点。路由以 `<ReportsPage initialSort="recent" initialReports={initialReports} fetchReports={fetchReports} />` 传入首屏输入；`useState` 只在首次挂载时读取这两个初始值，之后再改这两个 prop 不会重置状态，原因和处理办法见[一份界面状态该由谁持有？](./state-ownership-and-composition.md)。

## Effect 怎样跟随已提交的选择，又怎样拒绝过期结果

### Effect 的生命周期

即便排序来自父层或导航而非点击，组件也需要为当前已提交的选择取数。React 在 commit 后调用 Effect 的 setup (建立函数)。如果依赖变了，先调用上次 setup 返回的 cleanup (清理函数)，再用新值建立下一次 Effect。卸载时也会调用最后一次 cleanup。依赖数组列出 setup 读取的响应式值，例如 props、state 和组件体内声明的变量或函数，React 用 `Object.is` 逐个比较。

本例依赖 `sort`、`requestId` 和 `fetchReports`。`fetchReports` 在依赖里，所以路由要传入一个稳定的函数；若父组件每轮 render 都新建这个函数，Effect 会把它当作依赖变化而重新请求。`fetchReports` 内部若读取原始 JSON，应先在数据边界校验形状，而不是只靠 TypeScript 类型断言，见[TypeScript 能保证什么，外部数据又该怎样验证？](../javascript/typescript-guarantees-and-runtime-validation.md)。

React 不保证 Effect 总在浏览器绘制之后运行：由点击等交互引起的 Effect 可能在 paint 之前运行，其他更新通常让浏览器先绘制。需要在绘制前测量或调整 DOM 时，用 `useLayoutEffect`；本例只是发请求，不依赖精确的帧时机。

### 用请求编号和清理标记守住结果

用户可能从 recent 切到 oldest，再切回 recent。仅凭排序值，会把首屏的 recent 和第二次选择的 recent 当成同一轮确认。每轮 setup 捕获当轮的 `requestId` 和 `sort`，用这两个值标记结果。局部变量 `ignore` 由该次 setup 的回调和 cleanup 共享，记录这一轮是否已被清理。首屏编号为 `0`，已有路由数据，直接跳过。

~~~tsx
  useEffect(() => {
    if (requestId === 0) return;

    let ignore = false;
    const currentRequestId = requestId;

    fetchReports(sort).then(
      reports => {
        if (!ignore) setLastSuccess({ requestId: currentRequestId, sort, reports });
      },
      () => {
        if (!ignore) setLastFailure({ requestId: currentRequestId, sort });
      }
    );

    return () => {
      ignore = true;
    };
  }, [sort, requestId, fetchReports]);
~~~

`ignore` 决定回调能否写入状态，结果上的编号指明它属于哪一次选择。

请求 `1`（oldest）发出后，用户又点“最近优先”。在本例的 `createRoot` 中，点击处理器直接排入状态更新。从写入 DOM 到发出请求 `2` 的三步在同一个调用栈内执行，图中用浅蓝色框出这一段。请求 `1` 的回调可以在这段之前或之后运行。

~~~mermaid
%%{init: {"sequence": {"mirrorActors": false, "actorMargin": 44, "width": 112, "noteMargin": 14}}}%%
sequenceDiagram
  participant E1 as Effect 1
  participant R as React
  participant E2 as Effect 2
  Note over E1: 请求 1（oldest）<br/>已发出
  Note over E1,E2: 第二次点击排入 recent（编号 2）
  alt
    E1->>R: 旧回调执行，ignore 为 false<br/>排入编号 1 的成功结果
    rect rgba(76, 120, 168, 0.12)
      Note over R: 提交 recent（编号 2）<br/>May、April，等待请求 2
      R->>E1: cleanup，ignore = true
      R->>E2: setup，发请求 2
    end
  else
    rect rgba(76, 120, 168, 0.12)
      Note over R: 提交 recent（编号 2）<br/>May、April，等待请求 2
      R->>E1: cleanup，ignore = true
      R->>E2: setup，发请求 2
    end
    Note over E1: 旧回调执行<br/>ignore 为 true，丢弃结果
  end
~~~

> [!info] React 19.3.1 实测
> 用 `useLayoutEffect` 在第二次点击写入 DOM 后履行请求 `1` 的 Promise。履行会把回调排入微任务队列。开发版和生产版都在当前调用栈里执行 `cleanup 1`、`setup 2`，随后旧回调才运行。把第二次的两个 setter 移进 `setTimeout` 后，实测旧回调可以落在 DOM 写入与 cleanup 之间。

清理前排入的成功结果可以填充列表，行仍按当前选择排序。清理前排入的失败只更新 `lastFailure`。这两种结果都带编号 `1`，所以界面继续等待编号 `2`。

`ignore` 只约束回调，网络传输仍可继续。要停止正在传输的请求，可以把 `AbortSignal` 传给 `fetch` 并在 cleanup 中中止。服务端已经执行的操作仍然有效。[取消、超时和并发上限各自停得住什么？](../javascript/cancellation-timeouts-and-concurrency.md)

编号只区分同一批数据的读取轮次。换账户时，如果只增编号，`lastSuccess.reports` 仍可能显示上个账户的行。此时让组件用 `key={accountId}` 重挂，从新的首屏数据开始。查询缓存和编辑会话也会核对身份，但各自认领的是缓存格或一次提交。[异步结果按身份归属](./server-state-and-optimistic-updates.md#异步结果按身份归属)

## 成功和失败分开存，界面才说得清

本例把最近一次成功的数据和最近一次失败分开存。这样当前请求失败时，列表仍有可显示的数据，提示又能说明这份数据还没被本次请求确认。每轮 render 从状态算出三个值：

~~~tsx
  const requestConfirmed =
    lastSuccess.requestId === requestId && lastSuccess.sort === sort;
  const requestFailed =
    lastFailure !== null &&
    lastFailure.requestId === requestId &&
    lastFailure.sort === sort;
  const visibleReports = sortReports(lastSuccess.reports, sort);
~~~

| 当前状态 | 提示 | 列表数据 |
| --- | --- | --- |
| 有与当前编号和排序匹配的失败 | `role="alert"`：当前请求失败 | 最近成功的数据，按当前选择排序 |
| 否则，成功结果与当前编号和排序匹配 | `role="status"`：已加载首屏报表，或服务端已确认本次请求 | 本轮确认的数据 |
| 其余情况 | `role="status"`：等待当前请求 | 最近成功的数据，按当前选择排序 |

这里的判断顺序是先看当前请求是否失败，再看成功编号是否匹配，最后才显示等待。首屏 `requestId=0` 时，`lastSuccess` 来自路由，直接命中成功一行。

> [!example]- 组件的 JSX 部分（接在上面的派生值之后）
>
> ~~~tsx
>   return (
>     <section>
>       <div role="group" aria-label="报表排序">
>         <button type="button" aria-pressed={sort === "recent"} onClick={() => chooseSort("recent")}>
>           最近优先
>         </button>
>         <button type="button" aria-pressed={sort === "oldest"} onClick={() => chooseSort("oldest")}>
>           最早优先
>         </button>
>       </div>
>
>       {requestFailed ? (
>         <p role="alert">
>           {`当前选择：${sort}；请求 #${requestId} 失败。仍显示上次成功（${lastSuccess.sort}）的数据，并按当前选择排序。`}
>         </p>
>       ) : requestConfirmed ? (
>         <p role="status">
>           {requestId === 0 ? "已加载首屏报表。" : `服务端已确认当前选择：${sort}（请求 #${requestId}）。`}
>         </p>
>       ) : (
>         <p role="status">
>           {`当前选择：${sort}；等待请求 #${requestId}。下方是上次成功（${lastSuccess.sort}）的数据，已按当前选择排序。`}
>         </p>
>       )}
>
>       <ol>
>         {visibleReports.map(report => (
>           <li key={report.id}>{report.period} — {report.title}</li>
>         ))}
>       </ol>
>     </section>
>   );
> }
> ~~~

## StrictMode 在开发环境里故意多调用一次

只挂载一次只能看到订阅建立。组件若在重建后收到两次通知，可能是上次的订阅没清掉。可以测试卸载再挂载，也可以让 React 在开发环境重跑一次建立和清理。

根组件包在 `StrictMode` (严格模式)里时，React 在开发环境做两类额外调用，用来暴露不纯的代码：

- **组件函数、`useState` 初始化函数和 updater 各多调用一次**，结果丢弃其中一次。render 若有副作用（例如改了外部对象），重复调用会让问题显形。
- **每个 Effect 在首次挂载时多走一遍 setup → cleanup**，再正式 setup。cleanup 若没能撤销 setup 的工作（例如没退订、没清计时器），这一步会暴露出来。

生产环境不做这些额外调用。本例初次挂载时 `requestId=0` 直接返回，既不发请求也没有 cleanup；之后每次排序都会建立带 cleanup 的 Effect。首次加载时不可逆的动作（例如写入一条不该重复的记录）不应放在挂载 Effect 里，ahooks 的 `useMount` 这类封装也只是 Effect 的建立与清理，同样会被 StrictMode 多跑一遍。

## 长期回调怎样读到最新值

排序请求需要记住发起时的值，长连接里的通知却可能要用收到消息时的主题。普通闭包会一直读建立连接时的主题，把主题加进依赖又会在换主题时重连。报表 ID 仍应决定何时重连，通知用的主题则可以在调用时读。常见做法是用 ref 保存一个跨 render 存在的可变容器，给回调从 `ref.current` 读取。值在哪个阶段写进去，决定回调读到的是计算中的值还是已提交的值。

> [!info] 实例：ahooks `useLatest` 与 `useMemoizedFn`（ahooks v3.11.0）
> `useLatest(value)` 返回一个 ref，实现是在每次 render 期间直接执行 `ref.current = value`。`useMemoizedFn(fn)` 返回一个身份稳定的包装函数，同样在 render 期间把新的 `fn` 写进内部 ref；它解决的是函数身份变化的问题，`useLatest` 解决的是读值的问题。

React 要求不要在 render 中读写 ref，原因就在 render 和 commit 的分离：并发渲染下，一次 render 可能被中断并最终放弃，而 render 期间写进 ref 的值已经留下了。回调随后读到的可能是一个从未提交到屏幕上的值。所以 `useLatest` 给的是“最近一次 render 的值”，不是“最近一次已提交的值”；`useMemoizedFn` 调用的也可能是被放弃那轮 render 的函数体。这个结论是从实现代码和 React 的渲染规则推出来的。

如果这段逻辑只在 Effect 里调用，React 19.2 起可以用 `useEffectEvent`：它返回的函数在调用时读取最新已提交的 props 和 state，又不必列进 Effect 依赖，不会让连接、订阅等 Effect 因此重建。它的边界很窄：只能在定义它的组件或自定义 Hook 里、由本地 Effect 或另一个 Effect Event 调用；不能当普通点击回调，不能传给子组件，也不能用来隐藏本该声明的依赖。它的函数身份每轮 render 都会变，不要放进依赖数组。事件处理器本来就在每轮 render 里重新创建，直接读当轮的快照即可，不需要这类工具。

## 类组件的生命周期对照

维护旧代码时会遇到 class component (类组件)。它的 `render()` 同样必须是纯计算。`componentDidMount` 和 `componentDidUpdate` 在 DOM 提交后运行，可用来同步外部系统；`componentWillUnmount` 负责清理；需要在 DOM 更新前读取布局快照（例如滚动位置）时用 `getSnapshotBeforeUpdate`，它的返回值作为第三个参数交给 `componentDidUpdate`。这些方法帮助判断代码处在哪个阶段，但不与函数组件的 Effect 一一对应：一个 Effect 把建立和清理写在一起，按依赖变化成对运行，而类组件要把同一件事拆到挂载、更新、卸载三个方法里自己对齐。React 仍支持类组件，新组件通常写成函数组件。错误边界目前仍只能用类组件实现，见[错误发生在哪里，决定了谁能接住它？](./react-error-boundaries.md)。

## sort 之外的状态该放在哪？

这次排序有两个可分开看的结果：列表在 DOM 里换位时，May 和 April 仍各有自己的身份；网络响应到达时，请求编号决定它能否确认当前选择。先看[三种框架怎样实现同一次换序](./virtual-dom-and-framework-selection.md)，再决定完整报表页里的排序、行数据、勾选和草稿该放在哪里。[一份界面状态该由谁持有？](./state-ownership-and-composition.md)

> [!info]- 来源
>
> - 状态快照、setter 请求下一轮 render、updater 按队列计算、`Object.is` 相同时跳过渲染（“处理器读到的是这一轮的状态快照”）：[State as a Snapshot](https://react.dev/learn/state-as-a-snapshot)、[Queueing a Series of State Updates](https://react.dev/learn/queueing-a-series-of-state-updates)、[`useState`](https://react.dev/reference/react/useState)，React 19.3 文档，核对 2026-11-12。
> - `_.merge` 原地修改并返回目标对象（同上节 lodash 例）：[Lodash 4.18.1 API 文档](https://github.com/lodash/lodash/blob/4.18.1/doc/README.md)，核对 2026-11-12。
> - render/commit 分工、render 纯净、组件调用不必对应 DOM 改动、浏览器绘制是之后的一步（“render、commit 和 paint 是三件事”）：[Render and Commit](https://react.dev/learn/render-and-commit)、[Keeping Components Pure](https://react.dev/learn/keeping-components-pure)，React 19.3 文档。
> - 并发 render 可中断、恢复、放弃并整树提交；自动批处理；`createRoot` 与旧 `ReactDOM.render` 的边界（“批处理”）：[React v18 — What Is Concurrent React?](https://react.dev/blog/2022/03/29/react-v18#what-is-concurrent-react)、[React v18 — Automatic Batching](https://react.dev/blog/2022/03/29/react-v18#new-feature-automatic-batching)、[How to Upgrade to React 18 — Client Rendering APIs](https://react.dev/blog/2022/03/08/react-18-upgrade-guide#updates-to-client-rendering-apis)，React 团队。
> - 确实要在同一个回调里立即读到真实 DOM 时的同步提交及其代价见 [React — flushSync](https://react.dev/reference/react-dom/flushSync)。
> - JSX 自动与经典转换：[Introducing the New JSX Transform](https://react.dev/blog/2020/09/22/introducing-the-new-jsx-transform)，React 团队，2020-09-22。
> - 位置、类型与 key 决定状态保留，换 key 重置状态（“key 决定状态属于谁”）：[Preserving and Resetting State](https://react.dev/learn/preserving-and-resetting-state)（含 Option 2: Resetting state with a key）、[Rendering Lists — Keeping list items in order with key](https://react.dev/learn/rendering-lists#keeping-list-items-in-order-with-key)，React 19.3 文档。
> - `useDynamicList` 的 key 契约、操作与 `sortList`（`useDynamicList` 实例）：[useDynamicList](https://ahooks.js.org/hooks/use-dynamic-list/)、[v3.11.0 源码](https://github.com/alibaba/hooks/blob/v3.11.0/packages/hooks/src/useDynamicList/index.ts)、[v3.11.0 release](https://github.com/alibaba/hooks/releases/tag/v3.11.0)；开发 StrictMode 下的 key 漂移是 2026-11-12 以 React 19.3.1、ahooks 3.11.0、jsdom 26.1.0 的本地重放结果，不作为通用 API 语义。
> - Effect 与事件的触发来源、依赖比较、cleanup 再 setup、Effect 相对 paint 的时序、忽略过期 fetch 结果的模式（“Effect 怎样跟随已提交的选择”）：[Synchronizing with Effects](https://react.dev/learn/synchronizing-with-effects)、[You Might Not Need an Effect](https://react.dev/learn/you-might-not-need-an-effect)、[`useEffect`](https://react.dev/reference/react/useEffect)、[`useLayoutEffect`](https://react.dev/reference/react/useLayoutEffect)，React 19.3 文档。
> - 反选时序图中的直接点击与定时器对照于 2026-12-03 在无头 Chrome 158 中用 React、React DOM 19.3.1 实测。React 工作组也说明了离散事件的 Effect 时机。[Timing of useEffect caused by discrete inputs](https://github.com/reactwg/react-18/discussions/128)
> - StrictMode 的开发期额外 render 与 Effect setup/cleanup（“StrictMode”）：[StrictMode](https://react.dev/reference/react/StrictMode)，React 19.3 文档；`useMount`/`useUnmount` 的用途：[useMount](https://ahooks.js.org/hooks/use-mount/)、[useUnmount](https://ahooks.js.org/hooks/use-unmount/)，核对 2026-11-06。
> - `useLatest`、`useMemoizedFn` 在 render 期写 ref（“长期回调怎样读到最新值”）：[v3.11.0 useLatest](https://github.com/alibaba/hooks/blob/v3.11.0/packages/hooks/src/useLatest/index.ts)、[v3.11.0 useMemoizedFn](https://github.com/alibaba/hooks/blob/v3.11.0/packages/hooks/src/useMemoizedFn/index.ts)；不在 render 中读写 ref：[`useRef` caveats](https://react.dev/reference/react/useRef#caveats)；Effect Event 读最新已提交值与调用边界：[`useEffectEvent`](https://react.dev/reference/react/useEffectEvent)、[React 19.2](https://react.dev/blog/2025/10/01/react-19-2)，核对 2026-11-12。
> - 类组件 `render`、mount/update/unmount 生命周期与 `getSnapshotBeforeUpdate`（“类组件的生命周期对照”）：[Component](https://react.dev/reference/react/Component)，React 19.3 文档。
> - 当前 React 文档版本：[Versions](https://react.dev/versions)，React 19.3，核对 2026-11-12。
