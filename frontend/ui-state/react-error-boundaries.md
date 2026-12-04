# 错误发生在哪里，决定了谁能接住它？

上一章用 Suspense 等待摘要和列表就绪。若等来的代码或数据在使用时出错，页面还要知道哪一块能换成错误提示、用户从哪里恢复。本章用报表列表失败的一次 render，区分 React 能接住的错误和应用要自行处理的失败。

[一次失败该由哪一层处理？](../javascript/error-handling-across-layers.md)给出了三个问题：哪个操作失败、哪一层还有足够的上下文、这一层选择恢复还是继续传播。错误边界是其中 UI 层的一个答案：它知道“这块界面坏了，换成什么给用户看”，但不知道请求为什么失败、数据该怎样修。

**案例。** 沿用主线一的报表页。用户已选“最早优先”，父组件把排好序的 April、May 交给列表组件 `ReportsList`。列表显示失败时，用户还需要操作排序工具栏。行为按 React 19.3 核对。

## 错误边界是什么

读取接口失败时，可以在拿结果的地方显示重试，仍保留列表。另一种情况是 `ReportsList` 已经拿到了输入，却在计算 JSX 时抛错。React 需要知道哪一棵子树可以换成备用界面。本例用 `ReportBoundary` 包住列表，出错时卸载失败的子树，工具栏继续可用。恢复列表时也要重新建立这块子树的局部状态。

Error Boundary (错误边界)是一个包住子树的组件：子树出错时，它改为显示 fallback (备用界面)。React 内置的边界只能写成类组件，靠两个方法：

- `static getDerivedStateFromError(error)` 根据错误返回新状态，让下一次 render 显示 fallback；
- `componentDidCatch(error, info)` 在 commit 阶段运行，用来记录错误和 `info.componentStack` (组件栈)。

排查时注意：React 开发构建会把已被边界接住的错误继续报告到 `window`，全局 `error` 监听器因此也能看到它；这不代表边界没有接手。生产构建里，被边界接住的错误不会冒泡到 `window`。全局错误事件本身只是诊断信号，见[一次失败该由哪一层处理？](../javascript/error-handling-across-layers.md)。

页面其他部分用函数组件写时，在子树外包一个类边界即可，也可以用现成的边界库。

## 哪些失败会交给边界

先看 React 能在哪个调用里观察到失败。Effect 的 setup 当场抛异常时，React 仍在调用它。若 setup 启动一个 fetch 后已返回，后来拒绝的 Promise 需要请求代码处理。另有两条 React 主动接手 Promise 的路径：render 里用 `use` 读取它，或把它作为 `useTransition` 启动的 Action 的结果返回。

| 失败发生在哪里 | 去向 |
| --- | --- |
| 子组件的构造、render 或类组件生命周期中同步抛错 | 最近的边界显示 fallback。错误发生在边界自身的 render 或生命周期里时，交给更外层的边界。 |
| `useEffect` / `useLayoutEffect` 的 setup 或 cleanup 同步抛错 | 由最近的、仍挂载的边界接住。内层边界随子树一起卸载时，仍挂载的外层边界接住；没有仍挂载的祖先边界时，没有地方显示 fallback。 |
| `useTransition()` 返回的 `startTransition` 中，Action 同步抛错或返回的 Promise 被拒绝 | 交给包住调用 `useTransition()` 的那个组件的边界。Action 里另行启动、既没 `return` 也没 `await` 的 Promise，它的拒绝不算这个 Action 的。 |
| 从 `react` 直接导入的独立 `startTransition` 回调抛错或返回被拒绝的 Promise | 不交给边界，进入全局错误报告。它只用来标记更新，和 Hook 返回的同名函数是两回事。 |
| `use(promise)` 在 render 中读到被拒绝的 Promise | 最近的边界。Promise pending 时归 Suspense 管。 |
| 普通事件处理器或定时器里抛错，或自行启动的 Promise 后来被拒绝 | 处理器用 `try/catch`，异步任务显式处理拒绝，或把错误写进状态再由界面显示。 |
| `useEffect` 里的普通请求失败 | 边界接不住，也不会变成 Suspense 挂起。把失败和重试放进请求状态。 |
| 服务端渲染期间抛错 | 类错误边界不捕获服务端错误，由服务端渲染管线处理。流式 SSR 可由最近的 `Suspense` 输出 fallback，客户端随后重试渲染；重试仍出错时，才可能由客户端的边界接住。 |

排查 Effect 时，即使 setup 在绘制之后才执行，它也仍由 React 调用。表中关于同步异常和仍挂载边界的行为来自 React 19.3.0 的浏览器回放。两个 `startTransition` 的差异分别依据 Hook 文档和独立函数的 19.3.0 实现。

### 为什么 try/catch 包住 JSX 接不住

父组件执行 `try { return <ReportsList reports={reports} /> } catch { … }` 时，只创建了元素描述。等 `ReportsList` 真的读取 `report.id`，已经是 React 在渲染这棵树，父组件的 `try` 已退出。把边界放在树上，才能覆盖 React 随后对这个子组件的调用。

## 边界放在用户能理解、能恢复的位置

![报表列表位于错误边界内，排序区在边界外](resources/react-error-boundaries-scope.svg)

沿图中虚线从 `ReportsShell` 往下看，排序工具栏和 `ReportBoundary` 是两个区域。列表抛错时，橙色箭头表示只有边界内的列表换成 fallback，用户还可以操作边界外的工具栏。

粒度按“用户能理解、能恢复的区域”来定：

- **整页包一个边界**，列表一出错，工具栏、导航也一起消失，用户连换个排序都做不到。
- **每一行包一个边界**，可能留下许多零散的错误框，用户难以判断列表是否完整。
- **一块功能区域一个边界**（这里是报表列表），出错时其余区域可用，用户也知道是哪块坏了。

> [!example]- 完整示例：类边界与报表区域
>
> ~~~jsx
> import { Component } from "react";
>
> class ReportBoundary extends Component {
>   state = { hasError: false };
>
>   static getDerivedStateFromError() {
>     return { hasError: true };
>   }
>
>   componentDidCatch(error, info) {
>     console.error("报表区域渲染失败", error, info.componentStack);
>   }
>
>   render() {
>     if (this.state.hasError) {
>       return (
>         <section>
>           <p role="alert">报表列表暂时无法显示。</p>
>           <button type="button" onClick={() => this.setState({ hasError: false })}>
>             重新渲染列表
>           </button>
>         </section>
>       );
>     }
>     return this.props.children;
>   }
> }
>
> function ReportsShell({ accountId, reports }) {
>   return (
>     <main>
>       <p>当前排序：最早优先</p>
>       <ReportBoundary key={accountId}>
>         <ReportsList reports={reports} />
>       </ReportBoundary>
>     </main>
>   );
> }
>
> function ReportsList({ reports }) {
>   return (
>     <ol>
>       {reports.map(report => <li key={report.id}>{report.title}</li>)}
>     </ol>
>   );
> }
>
> const initialReports = [
>   { id: "r-103", title: "April report" },
>   { id: "r-104", title: "May report" }
> ];
>
> function App() {
>   return <ReportsShell accountId="acct-a" reports={initialReports} />;
> }
> ~~~
>
> 工具栏固定显示“当前排序：最早优先”，只代表边界外仍留在页面上的区域；示例省略 URL 和排序逻辑，父组件直接传入排好的 April、May。

### 用 key 让边界随数据域重置

`<ReportBoundary key={accountId}>` 让切换账户时重新创建边界和列表子树，新账户从初始状态开始。[更换 `key` 怎样重置子树状态](./react-update-model.md#key%20决定状态属于谁) 多个账户共用查询缓存时，还要用查询键里的账户隔离缓存，并校验收到的数据。[服务端数据怎样缓存、刷新和乐观更新，迟到的响应又归谁？](./server-state-and-optimistic-updates.md)

## “重试”按钮到底重试了什么

fallback 里的“重新渲染列表”把边界的 `hasError` 设回 `false`，使用当前数据再渲染一次子树。修正数据和发请求仍是数据拥有者的工作。这里传入 `[null]` 后，列表读 `report.id` 会抛出 `TypeError`，边界外的工具栏仍在。下图对照数据修正、重试和切换账户怎样改变边界状态。

~~~mermaid
%%{init: {"flowchart": {"nodeSpacing": 30, "rankSpacing": 35, "wrappingWidth": 240}}}%%
flowchart TD
  L["acct-a 显示 April、May"] -->|"收到 [null]，列表抛错"| F["显示 fallback<br/>hasError = true"]
  F -->|"重试，数据仍为 [null]"| W["清除 hasError，尝试渲染<br/>列表再次抛错"]
  W --> F
  F -->|"同账户传入有效行"| R["仍显示 fallback<br/>hasError 还是 true"]
  R -->|"点重试"| S["清除 hasError<br/>恢复列表"]
  F -->|"切换账户，key 改变<br/>并传入有效行"| N["重建边界<br/>显示新账户列表"]
~~~

本例的坏输入会稳定复现错误，重试前要让数据拥有者修正或重新读取。暂时性渲染错误则可能只需重置边界。真实的 API 响应先在数据入口校验，失败时直接提供读取错误和重试入口。[TypeScript 能保证什么，外部数据又该怎样验证？](../javascript/typescript-guarantees-and-runtime-validation.md)

## 查询错误怎样交给边界（TanStack Query v5 实例）

v5 的普通 `useQuery` 把失败作为结果状态交给组件。需要在旧行旁边提示“刷新失败”时，读 `isError`、`error`、`data` 就能决定提示和重试。如果连首次数据都没拿到，且同一区域的多个组件应当一起切换到一份错误界面，逐个处理就得重复维护谁还可显示。此时把查询错误交给区域边界，查询键和缓存归属照旧，应用需协调边界与查询的重试。

可以配置 `throwOnError`、改用 `useSuspenseQuery`，或在 render 里自己抛出查询错误。`useSuspenseQuery` 没有缓存数据时会把错误交给边界。已有缓存而后台刷新失败时，默认继续显示缓存。

重试涉及两个状态。React 边界要重新挂载查询子树，查询层也要允许这次挂载重新尝试读取。把 TanStack 的 `QueryErrorResetBoundary`（或 `useQueryErrorResetBoundary`）提供的 `reset` 接到 React 边界的重置处理里。只清除 `hasError` 时，子树还可能立即读到并抛出原来的查询错误。

## Suspense fallback 不是错误 fallback

同一块摘要可以从“正在加载”变成“摘要无法显示”。用 `use(promise)` 读取时，pending 会让这块区域交给 Suspense，拒绝则抛错，把区域交给错误边界。把错误边界包在 Suspense 外面，两种结局就能覆盖同一片区域。等待时能否保留已经显示的内容，由更新方式与等待边界决定。[Suspense 在等什么，等待时显示什么](./urgent-and-deferred-updates.md#Suspense%20在等什么，等待时显示什么)

## 内存之外，状态还能存在哪？

列表恢复时，可以从父层重新得到报表行。若行距或列宽偏好只留在组件里，重载后就回到了默认值，另一个标签页也读不到它。接下来用一个“紧凑列”偏好看浏览器怎样存值，再用报表状态看标签页怎样告诉对方有了新版本。[浏览器能把状态存在哪里，标签页和窗口之间怎样互相通知？](./browser-storage-and-cross-context-messaging.md)

> [!info]- 来源
>
> - 类边界的 `getDerivedStateFromError`、`componentDidCatch`（含开发构建把已接住的错误报告到 `window`、生产构建不冒泡）、粒度建议，以及事件处理器、一般异步代码、服务端渲染和边界自身错误的排除范围（“错误边界是什么”“哪些失败会交给边界”“边界放在哪”）：[Component — Catching rendering errors with an Error Boundary](https://react.dev/reference/react/Component#catching-rendering-errors-with-an-error-boundary)，React 19.3。
> - `useTransition()` 返回的 `startTransition` 把 Action 的同步抛错或返回的 Promise 拒绝交给最近边界（分类表第 3 行）：[useTransition — Displaying an error to users with an error boundary](https://react.dev/reference/react/useTransition#displaying-an-error-to-users-with-an-error-boundary)，React 19.3；独立导入的 `startTransition` 走全局错误报告（第 4 行）：[React 19.3.0 `ReactStartTransition.js`](https://github.com/react/react/blob/v19.3.0/packages/react/src/ReactStartTransition.js)。
> - `use(promise)` pending 进入 Suspense、拒绝进入错误边界、Promise 应复用（第 5 行，“Suspense fallback 不是错误 fallback”）：[use](https://react.dev/reference/react/use)，React 19.3。
> - Effect setup 由 React 在 commit 后调用、cleanup 在依赖变化或卸载时运行、普通 `useEffect` 可能在绘制后运行（第 2 行）：[useEffect](https://react.dev/reference/react/useEffect)，React 19.3；Effect 同步错误由仍挂载的最近边界接住，按原章节 React 19.3.0 浏览器回放核对，核对 2026-11-12。
> - 流式 SSR 中服务端错误由最近 `Suspense` 输出 fallback、客户端重试（第 8 行）：[Suspense — Providing a fallback for server errors and client-only content](https://react.dev/reference/react/Suspense#providing-a-fallback-for-server-errors-and-client-only-content)，React 19.3。
> - 换 key 重置子树状态（“用 key 让边界随数据域重置”）：[Preserving and Resetting State](https://react.dev/learn/preserving-and-resetting-state)，React 19.3。
> - `useQuery` 的 `throwOnError` 与错误作为状态（“查询错误怎样交给边界”）：[useQuery](https://tanstack.com/query/latest/docs/framework/react/reference/useQuery)；`useSuspenseQuery` 无数据时进边界、有缓存时后台刷新错误的规则、`QueryErrorResetBoundary`：[Suspense guide](https://tanstack.com/query/latest/docs/framework/react/guides/suspense)、[QueryErrorResetBoundary](https://tanstack.com/query/latest/docs/framework/react/reference/QueryErrorResetBoundary)，TanStack Query v5，核对 2026-11-12。
> - Suspense 不侦测 Effect/事件处理器里的普通请求；Transition 中再次挂起时保留已显示内容（“Suspense fallback 不是错误 fallback”）：[Suspense — What activates a Suspense boundary](https://react.dev/reference/react/Suspense#what-activates-a-suspense-boundary)，React 19.3。
