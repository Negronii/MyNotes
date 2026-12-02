# 昂贵更新时，怎样让输入保持即时？

本章回答：当一次状态更新会触发昂贵的 render 时，怎样让输入框、按钮这类直接反馈先到，让结果列表或新视图稍后跟上，以及在等待代码或数据时是保留旧界面还是显示加载提示。读者已经知道一次更新怎样经过 render 和 commit；这里要区分的是 React 给不同更新安排的优先级。

**案例。** 沿用主线一的报表页，行数据已经取到。本章跟踪两个场景：一是用户在新增的搜索框里输入标题，结果列表 `ReportResults` 按搜索词 `query` 过滤；二是用户点新增的“查看摘要”按钮，切换到一个按需加载的摘要模块 `ReportSummary`。行为按 React 19.3 与 React DOM 19.3 核对。

## 紧急更新与可延后的更新

最直接的写法是让输入框和列表都从 `query` 取值，输入一个字符就一起更新。只有 May、April 两行时，这样写简单，结果也能同步跟上。如果大量行组件的 render 占住主线程，新字符要等列表一起算完才能显示，下一次输入也可能排队。输入框要及时显示新字符，这是 urgent update (紧急更新)。列表短暂显示上一轮结果，用户通常还能继续打字。

React 能把这两类工作分开，先提交紧急的部分，再在后台计算可延后的部分。后台 render 进行中若有新的紧急更新到来，React 可以放弃这轮计算，按最新输入重来。被放弃的那部分可能白算一遍，界面也需要说明列表暂时对应的是旧搜索词。

这里的后台 render 仍在主线程上。React 可以在处理组件之间让出主线程，一个组件内部的 `reports.filter(...)` 一旦开始，仍要运行到结束。

## useDeferredValue：输入先提交，结果后跟上

如果输入会发请求，可以用 [debounce (防抖)](../javascript/wrapping-functions.md#debounce%20与%20throttle：闭包里的计时状态) 合并连打的输入。这里的行已在本地，若设成停止输入 300 ms 后再算，主线程有空也得等满 300 ms。

搜索框的 `query` 是紧急状态，直接由 `onChange` 更新。结果列表用 `useDeferredValue(query)` 返回的 `deferredQuery`。React 会先用上次提交的值渲染，再尝试把新值交给列表。`isStale = query !== deferredQuery` 表示列表暂时对应旧搜索词，可以据此提示用户。

假设初始搜索词为空，列表显示 May、April。用户一次把搜索框填成 `apr`（例如粘贴），React 分两轮处理这次输入：

![useDeferredValue 先在紧急轮提交输入框与陈旧提示并跳过结果列表，再在可被放弃的后台轮提交 April](resources/react-deferred-value-lanes.svg)

图中是 React 的提交次序，不承诺每一步都单独绘制成一帧；第 ② 步为什么能跳过列表，见下文 memo 一节。

> [!example]- 完整示例：输入状态与结果列表
>
> ~~~tsx
> import { memo, useDeferredValue, useState } from "react";
>
> type FilterReport = { id: string; title: string };
>
> export function ReportFilter({ reports }: { reports: FilterReport[] }) {
>   const [query, setQuery] = useState("");
>   const deferredQuery = useDeferredValue(query);
>   const isStale = query !== deferredQuery;
>
>   return (
>     <section>
>       <label>
>         搜索报表
>         <input value={query} onChange={event => setQuery(event.currentTarget.value)} />
>       </label>
>       {isStale && <p role="status">列表仍对应旧的搜索词，正在更新。</p>}
>       <div aria-busy={isStale}>
>         <ReportResults reports={reports} query={deferredQuery} />
>       </div>
>     </section>
>   );
> }
>
> const ReportResults = memo(function ReportResults({
>   reports,
>   query
> }: {
>   reports: FilterReport[];
>   query: string;
> }) {
>   const visible = reports.filter(report =>
>     report.title.toLowerCase().includes(query.toLowerCase())
>   );
>   return (
>     <ol>
>       {visible.map(report => <li key={report.id}>{report.title}</li>)}
>     </ol>
>   );
> });
> ~~~

两个前提决定这个方案是否成立：

- **输入状态必须保持紧急。** 如果把 `setQuery` 本身包进 Transition，`useDeferredValue` 会直接返回新值，不再多安排一轮延后 render，输入框也失去即时响应。
- **结果组件必须能在紧急那一轮被跳过**，下一节解释。

## memo 边界决定能否跳过旧列表

图中第 ② 步能跳过 `ReportResults`，靠的是 `memo` (记忆化组件)：它按浅比较检查 props，`reports` 和 `query` 都没变就跳过这次 render。没有这道边界，紧急 render 会用旧的 `deferredQuery` 把整个列表重算一遍，输入照样变慢。

浅比较比的是引用。`reports` 必须在输入期间保持同一个数组、也不被原地修改；父组件若每次 render 都传一个新数组，`memo` 就会认为 props 变了。`memo` 是性能优化，不是正确性保证。项目配置了 React Compiler (React 编译器)并核对过编译结果时，编译器可能自动建立同样的跳过边界；本例显式写 `memo`，让因果关系在没有编译器时也看得见。怎样测量和建立 memo 边界，见[React 渲染慢时，先改什么？](../delivery/react-rendering-optimization.md)。

## deferred 不是 debounce

`useDeferredValue` 和 debounce (防抖)解决不同的问题：

- **后台 render 不设固定时长。** 紧急更新处理完，React 就可以开始后台 render。
- **请求频率要另行控制。** 远端搜索仍可能在后台 render 时按搜索词发新请求，可以用防抖或查询层策略合并。
- **同步计算要单独优化。** 若全量过滤本身已经是长任务，应缩小数据、改进算法、分块让出主线程，或把工作放进 Web Worker (网页工作线程)。怎样识别这种瓶颈，见[用户觉得慢时，怎样从指标走到证据？](../delivery/performance-metrics-and-diagnosis.md)。

## useTransition：把一次界面切换标为非紧急

第二个场景独立于搜索：搜索框为空，列表按“最早优先”显示 April、May；用户点“查看摘要”，而摘要模块的代码可能还没下载。

摘要已经就绪且渲染很轻时，直接调用 `setView("summary")` 就够了。若摘要模块还在下载，同一等待边界里的列表可能被加载提示换掉。手写“先加载、再切换”需要处理用户中途改点别处的情况。这里仍在点击时设置新视图，让 React 在等待时保留同一边界内已经显示的列表。

`useTransition` 返回 `[isPending, startTransition]`。`startTransition(fn)` 会**立即同步**调用 `fn`，并把 `fn` 里排入的状态更新标为 Transition (过渡更新)。它标记的是更新的优先级，不会推迟处理器的执行。`isPending` 在这次 Transition 完成前为 `true`，可用来给出轻量的等待反馈。Transition 可被更紧急的更新打断，所以不能用它更新受控文本输入的值。

~~~tsx
const ReportSummary = lazy(() => import("./ReportSummary.js"));

function openSummary() {
  startTransition(() => {
    setView("summary");
  });
}
~~~

## Suspense 在等什么，等待时显示什么

摘要可以通过[动态导入](../delivery/build-pipeline-and-bundling.md#动态%20import()%20为什么在构建期就是一条异步边？)移出首包。只有一个按需模块时，在点击后自行维护加载和失败状态就能切换。若同一区域还要等数据，父组件就得协调各个读取的完成状态。

`<Suspense fallback={…}>` 包住一块子树。子树里的组件在 render 时发现所需资源还没就绪，就 suspend (挂起)，由最近的 Suspense 边界决定等待期间显示什么。能让边界进入等待的资源有：

- `lazy` 加载的组件代码；
- 通过 `use(promise)` 读取的 Promise；
- 集成了 Suspense 的框架或数据读取库（例如下面的 TanStack `useSuspenseQuery`）；
- 带 `precedence` 属性的样式表。

边界统一处理这块界面何时能显示，代码或数据仍由各自的读取方提供。写在 `useEffect` 或事件处理器里的普通 `fetch` 仍需自行维护加载状态。

“资源还没就绪”不等于“把已有页面换成加载提示”。同一个边界在等摘要模块时，显示什么取决于它是否已经有内容，以及这次更新是不是 Transition：

| 开始等待时 | 等待期间显示 | 模块就绪后 |
| --- | --- | --- |
| 已显示列表，点击用 Transition 更新 `view` | 保留 April、May；`isPending` 为真，可提示“正在准备摘要” | 重试 render，提交摘要“当前共有 2 条报表” |
| 对照：同一次点击用普通（紧急）更新 `view` | fallback 替换掉列表 | 重试 render，提交摘要 |
| 首次挂载就直接渲染摘要 | fallback，因为没有旧内容可保留 | 首次提交摘要 |

模块很快加载完时，用户可能根本看不到任何等待提示。

模块加载失败时，由最近的错误边界显示错误，见[错误发生在哪里，决定了谁能接住它？](./react-error-boundaries.md)。注意 `lazy` 会缓存它的 loader Promise：同一个 `lazy` 声明失败后，仅仅重置错误边界不会再次调用 loader。可以提供刷新页面的恢复入口，让新页面重新请求模块；前提是发布资源或网络已经恢复。

> [!example]- 完整示例：切换摘要与懒加载模块
>
> ~~~tsx
> // ReportWorkspace.tsx
> import { lazy, Suspense, useState, useTransition } from "react";
>
> type WorkspaceReport = { id: string; title: string };
>
> const ReportSummary = lazy(() => import("./ReportSummary.js"));
>
> export function ReportWorkspace({ reports }: { reports: WorkspaceReport[] }) {
>   const [view, setView] = useState<"rows" | "summary">("rows");
>   const [isPending, startTransition] = useTransition();
>
>   function openSummary() {
>     startTransition(() => {
>       setView("summary");
>     });
>   }
>
>   return (
>     <main>
>       <button type="button" onClick={openSummary}>查看摘要</button>
>       {isPending && <span role="status">正在准备摘要视图…</span>}
>       <Suspense fallback={<p>正在加载摘要模块…</p>}>
>         {view === "summary" ? (
>           <ReportSummary reports={reports} />
>         ) : (
>           <ol>
>             {reports.map(report => <li key={report.id}>{report.title}</li>)}
>           </ol>
>         )}
>       </Suspense>
>     </main>
>   );
> }
>
> // ReportSummary.tsx
> export default function ReportSummary({ reports }: { reports: { id: string; title: string }[] }) {
>   return (
>     <section>
>       <h2>报表摘要</h2>
>       <p>当前共有 {reports.length} 条报表。</p>
>     </section>
>   );
> }
> ~~~

## use(promise) 必须复用同一个 Promise

单个客户端请求可以在 [Effect 中读取并管理结果](react-update-model.md)。如果框架已在服务端启动读取，等客户端提交后再从 Effect 发请求会白等一段时间。把框架提供的 Promise 交给组件，就能在渲染时读取同一次请求的结果。

React 19 的 `use(promise)` 在 render 中读取 Promise：pending 时挂起，交给最近的 Suspense；履行后返回值；拒绝时交给最近的错误边界。

**同一次读取的 render 与重试要复用同一个 Promise。** 若写成 `use(fetchSummary())`，每次 React 重试渲染都会再次发起读取，React 也会对未缓存的 Promise 发出警告。让服务端组件创建 Promise 后传下来，或由支持 Suspense 的数据框架按键缓存。

## 异步 Action：等待期间保持 isPending

摘要显示后，用户可能要刷新摘要数据。只做一个普通请求时，在事件处理器里设 `loading=true`，再在 `finally` 清掉就够了。这里还想保留已经显示的摘要，等新结果提交后再收起反馈。手写标志若在请求完成时清掉，新摘要可能仍在等待 render。

React 19 中，`useTransition` 返回的 `startTransition` 可以接收 async 函数，称为 Action (动作)。`isPending` 一直为 `true`，直到 Action 及其关联的界面更新完成。读取、失败处理和请求归属依然由应用决定。

> [!warning] await 之后的更新要再包一次
> React 目前不会自动把 `await` 之后排入的状态更新算进同一个 Transition。成功或失败后写状态时，要再用一次 `startTransition` 包住，否则这些更新按普通优先级处理。

一次刷新的流程是：等待期间保留当前摘要文字并显示“正在刷新”；成功后在新的 `startTransition` 里写入新摘要并清除错误；失败时只写错误，保留已有摘要。

下面的示例只有一个刷新入口，pending 时禁用按钮即可。如果允许同时刷新两次，先发的读取可能晚到，需要按[请求身份](./server-state-and-optimistic-updates.md#异步结果按身份归属)决定界面用哪份结果。若同一表单的变更必须依次执行，`useActionState` 会让提交排队，每次把上一笔的返回值交给下一笔。

> [!example]- 完整示例：异步刷新、等待与失败
>
> ~~~tsx
> import { useState, useTransition } from "react";
>
> export function SummaryRefresh({ fetchSummary }: { fetchSummary: () => Promise<string> }) {
>   const [summary, setSummary] = useState("尚未加载摘要");
>   const [error, setError] = useState<string | null>(null);
>   const [isPending, startTransition] = useTransition();
>
>   function refresh() {
>     startTransition(async () => {
>       try {
>         const next = await fetchSummary();
>         startTransition(() => {
>           setSummary(next);
>           setError(null);
>         });
>       } catch {
>         startTransition(() => setError("摘要读取失败。"));
>       }
>     });
>   }
>
>   return (
>     <section>
>       <button type="button" onClick={refresh} disabled={isPending}>刷新摘要</button>
>       {isPending && <p role="status">正在刷新摘要…</p>}
>       {error && <p role="alert">{error}</p>}
>       <div aria-busy={isPending}>
>         <p>{summary}</p>
>       </div>
>     </section>
>   );
> }
> ~~~

## 实例：TanStack Query 的 Suspense 读取（v5）

普通 [`useQuery` 由组件根据状态和数据决定显示什么](server-state-and-optimistic-updates.md#用%20status%20和%20data%20一起决定显示)。若摘要和列表要共用首屏占位，就需要协调两份初次读取。

TanStack Query v5（要求 React 18 及以上）提供 `useSuspenseQuery`，沿用查询键和缓存，把首次等待交给边界。组件从调用返回时，`data` 已有值。若两个查询写在同一组件里，第一个挂起后，第二个要等重试 render 才能启动。摘要和列表彼此独立时，可用 `useSuspenseQueries` 并行发起。v4 的 `useQuery({ suspense: true })` 在 v5 已移除。

首次读取失败和后台刷新失败的处理不同，见[查询错误怎样交给边界](./react-error-boundaries.md#查询错误怎样交给边界（TanStack%20Query%20v5%20实例）)。

## hydration：客户端首轮必须和服务端 HTML 一致

本章的例子用 `createRoot` 从空挂载点生成界面。如果服务器已经送来了报表 HTML，`createRoot` 会在首次 render 时清掉已有节点。`hydrateRoot` 则把已有节点与客户端首轮 render 对应起来，接上事件处理。要复用这些节点，服务端输出要与客户端首轮输出一致。

不一致时：

- **文本内容或 DOM 结构不匹配**，hydration 失败，React 改为在客户端重新渲染。不匹配发生在某个 Suspense 边界内时，从最近的边界开始重建；没有边界时重建整个根。
- **属性值不匹配**，React 不保证修补，页面可能保留服务端给出的错误属性。

所以客户端首轮不要读服务端没有的东西（`window` 尺寸、`Date.now()`、浏览器存储），这类值放进 Effect 在挂载后读取，或用 `useSyncExternalStore` 的服务端快照参数提供一致的初始值。

> [!info] 版本差异：根入口与并发特性
> `useDeferredValue` 和 `useTransition` 自 React 18 提供，React 19 加入异步 Action。React 18 中 `ReactDOM.render` 仍可用但已弃用，它按 React 17 的旧模式运行，不启用并发特性；React 19 已移除这个 API，客户端入口是 `createRoot`（新渲染）或 `hydrateRoot`（接管服务端 HTML）。

## 何时选哪个

| 你要的效果 | 用什么 | 不能指望它 |
| --- | --- | --- |
| 输入即时，依赖它的昂贵子树稍后跟上 | `useDeferredValue` + 子树的 `memo` 边界 | 减少请求次数、缩短同步计算 |
| 一次按钮切换不要阻塞其他交互，等待时保留旧界面 | `useTransition` | 控制受控文本输入；保证异步请求顺序 |
| 等代码或数据时，为一块区域指定等待界面 | `<Suspense>` + `lazy` / `use(promise)` / Suspense 数据 Hook | 发现 Effect 里的普通 `fetch` |
| 一次异步操作期间持续显示 pending | async Action（React 19） | 自动把 `await` 后的更新算进 Transition |
| 限制远端搜索请求频率 | debounce 或查询层策略 | 让输入框更即时 |
| 同步计算本身就是长任务 | 分块让出主线程、Web Worker | 由 React 优先级 API 解决 |

## 等待之外，失败交给谁？

本章把一次昂贵更新拆成两部分：紧急的输入和按钮反馈先提交，延后的列表和视图在后台计算；Suspense 决定等待代码和数据时是保留旧界面还是显示 fallback。等待之外的另一种结局是失败：模块加载失败、`use` 读到被拒绝的 Promise、render 抛错。哪些失败会交给错误边界，边界放在哪、重试按钮到底重试了什么，是[错误发生在哪里，决定了谁能接住它？](./react-error-boundaries.md)要回答的问题。若问题来自同时挂载过多结果行，见[长列表的成本在哪里，分页和虚拟化各省掉什么？](../delivery/long-lists-pagination-and-virtualization.md)。

> [!info]- 来源
>
> - `useDeferredValue` 初次直接返回当前值；更新时先用旧值、再可中断地后台 render 新值；在 Transition 内直接返回新值；不设固定延迟、不减少请求（“useDeferredValue”“deferred 不是 debounce”）：[useDeferredValue](https://react.dev/reference/react/useDeferredValue)，React 19.3。
> - `memo` 按 props 浅比较跳过 render；React Compiler 可自动应用等价优化（“memo 边界”）：[memo](https://react.dev/reference/react/memo)、[React Compiler](https://react.dev/learn/react-compiler)，React 19.3。
> - Transition 立即调用回调、可中断、不能控制文本输入；Action 跨 `await` 的更新需再包 `startTransition`；自定义异步工作可能乱序；`useActionState` 与 form Action 管理顺序（“useTransition”“异步 Action”）：[useTransition](https://react.dev/reference/react/useTransition)、[useActionState](https://react.dev/reference/react/useActionState)，React 19.3。
> - 什么能激活 Suspense 边界；已显示内容在 Transition 中被保留；Effect/事件处理器里的普通 fetch 不触发边界（“Suspense 在等什么”）：[Suspense — What activates a Suspense boundary](https://react.dev/reference/react/Suspense#what-activates-a-suspense-boundary)，React 19.3。
> - `lazy` 缓存 loader Promise，同一声明失败后重置错误边界不会再次调用 loader：[lazy](https://react.dev/reference/react/lazy)，React 19.3；整页刷新后发出第二次模块请求由原章节隔离回放实测。
> - `use(promise)` 的挂起、拒绝与 Promise 复用要求（“use(promise)”）：[use — Reading a promise with use vs fetching in an Effect](https://react.dev/reference/react/use#reading-a-promise-with-use-vs-fetching-in-an-effect)，React 19.3。
> - TanStack Query v5 专用 Suspense Hook、移除 `suspense: true`、错误边界与后台刷新错误（“TanStack Query 实例”）：[Suspense](https://tanstack.com/query/latest/docs/framework/react/guides/suspense)、[useSuspenseQuery](https://tanstack.com/query/latest/docs/framework/react/reference/useSuspenseQuery)、[Migrating to v5](https://tanstack.com/query/latest/docs/framework/react/guides/migrating-to-v5)，TanStack 官方文档，核对 2026-11-12。
> - `hydrateRoot` 要求首轮一致；文本/结构不匹配时按最近 Suspense 边界或整个根重建，属性不保证修补（“hydration”）：[hydrateRoot — Caveats](https://react.dev/reference/react-dom/client/hydrateRoot#caveats)、[React error 418](https://react.dev/errors/418)、[React 18 Upgrade Guide — Other Breaking Changes](https://react.dev/blog/2022/03/08/react-18-upgrade-guide#other-breaking-changes)；原章节对 text、boundary、root、attribute 四种情况做了独立回放。
> - React 18 的 `createRoot` 与并发特性、旧 `ReactDOM.render` 的行为；React 19 移除 `ReactDOM.render`（“版本差异”）：[React 18 Upgrade Guide](https://react.dev/blog/2022/03/08/react-18-upgrade-guide)、[React v18](https://react.dev/blog/2022/03/29/react-v18)、[React 19 Upgrade Guide](https://react.dev/blog/2024/04/25/react-19-upgrade-guide)，React 团队。
> - `createRoot` 首次 render 清空挂载点的既有 HTML（“hydration”）见 [createRoot — Caveats](https://react.dev/reference/react-dom/client/createRoot#caveats)。同组件内 Suspense 查询串行启动的条件（“TanStack Query 实例”）见 [Parallel Queries — Manual Parallel Queries](https://tanstack.com/query/latest/docs/framework/react/guides/parallel-queries#manual-parallel-queries)。
> - render 与 commit 的区分；`aria-busy` 标记仍在更新的区域：[Render and Commit](https://react.dev/learn/render-and-commit)，React 19.3；[WAI-ARIA 1.2 `aria-busy`](https://www.w3.org/TR/wai-aria-1.2/#aria-busy)，W3C。
> - 当前 React 文档版本：[Versions](https://react.dev/versions)，React 19.3，核对 2026-11-12。
