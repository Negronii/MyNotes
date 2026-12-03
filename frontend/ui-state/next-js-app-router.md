# Next.js App Router 怎样把服务端渲染、缓存和客户端交互分开？

上一章的报表由浏览器里的 loader 读取。若希望用户打开地址就看到服务端生成的 HTML，可以先在服务端取数、再返回页面。Next.js Pages Router 的 `getServerSideProps` 适合把数据一次交齐，但如果它等摘要和列表都完成再返回，慢列表也会拖住已经就绪的摘要。

App Router 的做法是让服务器先交付就绪的部分，摘要和列表各自完成，搜索框再由浏览器接上交互。本章沿同一个报表地址追踪三件事：哪些工作在哪一侧运行，等待期间画面显示什么，以及按 Back 时究竟复用了哪份结果。

主例采用 Next.js 16.4.6 App Router，按官方建议同时开启 Cache Components (组件缓存)与 Partial Prefetching (部分预取)，核对于 2026-11-12。

## 案例：服务端读取报表 42

用户打开 `/reports/42?sort=recent#summary`，等摘要和 May、April 两行分别出现，再用链接切换排序。搜索框只筛选当前到手的行。和上一章不同，浏览器向 Next 请求页面，Next 服务端再访问报表服务（下文称上游）。以下是合成接口，运行示例时把 `reports.example.test` 换成可访问的服务。

| 上游请求 | 上游响应 | 页面呈现 |
|---|---|---|
| `GET /api/reports/42/rows?sort=recent` | May → April | May、April |
| `GET /api/reports/42/rows?sort=oldest` | April → May | April、May |
| `GET /api/reports/42/summary` | `{ "rowCount": 2 }` | “行数：2” |

表中的 May、April 按标题简称；实际行上会显示 `period` 和 `title`。

~~~json
[
  { "id": "r-104", "period": "2026-05", "title": "May report" },
  { "id": "r-103", "period": "2026-04", "title": "April report" }
]
~~~

## 文件约定把路径落到页面与布局

两套路由都用文件确定 URL，动态段都写在方括号里。在 Pages Router 里，报表列表和详情可以通过 `_app` 和各页的 `getLayout` 共用导航栏，每加一页都要接入这套布局。App Router 把这层共享关系放进目录结构。

App Router 用 `app/` 下的特殊文件组成路由：

- `app/reports/[reportId]/page.tsx` 对应 `/reports/:reportId`；方括号是动态段，`42` 通过 `params` 交给页面。
- `layout.tsx` 给一组子路由提供共享外壳，共享段在客户端导航时可以保留。从零搭建至少需要根 `app/layout.tsx`。
- `app/api/reports/route.ts` 这样的 Route Handler (路由处理器)是独立的 HTTP 端点：按方法导出 `GET`、`POST` 等函数，返回 Web `Response`，不生成页面。
- 同一段下的 `loading.tsx` 和 `error.tsx` 分别是该段的等待边界和错误边界，不是端点（见后文）。

Cache Components 要求 Node.js runtime，不支持 Edge，也不支持路由段里的 `runtime` 导出。托管平台可以把 Node.js 服务打包成 serverless function (无服务器函数)；运行时与托管形态是两个独立的选择。

## params 与 searchParams 都是 Promise

标题“报表摘要”可以先生成，排序要等这次 URL 的查询值。旧版 App Router 把 `params`、`searchParams` 当作同步值交给页面。Next.js 15 起把这类接口改为异步，使组件可以先返回上层内容，把等参数的工作留在子树。

Next.js 16 中，页面收到的 `params` 和 `searchParams` 都是 Promise，要 `await` 或用 React `use` 解包。`searchParams` 解包后是普通对象，不是 `URLSearchParams`：`?sort=recent` 得到字符串，重复的 `?sort=recent&sort=oldest` 得到字符串数组。

`searchParams` 代表这次请求的查询串，读它的组件要等请求。可能跨查询复用的共享 layout 无法提供这种按请求更新的值。本例让服务端子组件读取参数，外面套 `Suspense`，子树尚未就绪时先显示指定的占位。也可以用客户端的 `useSearchParams` 读取查询，放到静态渲染的页面时同样要有外层 Suspense。

两章的合成接口用同样的两个合法排序值，处理非法 URL 的政策不同。本例只有读到单个字符串 `oldest` 才用最早顺序，其余情况（包括重复参数得到的数组）都回退到 `recent`。前面的 React Router 示例遇到 `sort=other` 会返回 400。[路由怎样校验排序](routing-and-loaders.md#路由器怎样匹配、加载和提交)

URL 三段在这里跨越不同边界：path `/reports/42` 决定匹配的页面和 `reportId`，query `sort=recent` 决定服务端排序，fragment `#summary` 留在浏览器，用来定位 `id="summary"` 的标题，不随 HTTP 请求发出。

## 服务端组件与客户端组件的分界线

layout 和 page 默认是 Server Component (服务端组件)：可以在服务端读数据库、非公开环境变量或后端 API，这些模块不会因此进入浏览器的 JavaScript。组件需要本地 state、事件处理器、Effect 或浏览器 API 时，才在**最小的交互子树**的文件顶部写 `"use client"`，它就成为 Client Component (客户端组件)。

这条指令划分的是 module graph (模块图)，也就是从这个文件沿 import 能找到的运行时代码。该文件及它导入的运行时模块进入客户端模块图。服务端父层可以先渲染 Server Component，再把它的结果作为 `children` 交给 Client Component。在这条路径里，浏览器拿到的是服务端结果，交互组件只需要知道要把这份内容放在哪里。

服务端传给客户端组件的 props 必须满足 React 的可序列化规则，而且会原样进入发往浏览器的载荷。可序列化不等于保密：只传标题、期间、ID 这类展示字段，不传凭证或内部记录；普通回调和数据库连接也不能作为 props。以 `NEXT_PUBLIC_` 开头的环境变量会编进客户端 bundle，服务端密钥不能用这个前缀命名。

本例的分界：读取上游、校验响应、决定排序都在服务端；只有搜索框和本地过滤是客户端组件 `ReportSearch`。

## 首屏：RSC payload → HTML → hydration

搜索框属于客户端组件，但用户在 JavaScript 就绪前也可能看到它的 HTML。组件边界决定要把哪些代码交给浏览器，首屏 HTML 则决定用户先看到什么。首次打开文档时，这块区域经历三步。

1. **RSC payload (React Server Component Payload，服务端组件载荷)。** Server Component 先渲染成一份载荷，里面有服务端组件的渲染结果、Client Component 的位置占位与 JavaScript 文件引用，以及传给客户端组件的 props。
2. **初始 HTML。** Next.js 用这份载荷加上 Client Component 生成 HTML。这一步是 SSR (服务端渲染)，给首次文档可显示的标记，不会因此把 Server Component 的代码发给浏览器。
3. **hydration (水合)。** 浏览器可以先显示 HTML，再用载荷对齐现有内容和组件树，由客户端 JavaScript 接上搜索框的事件处理器和状态。

流式页面可以逐区完成，数据交付和水合交错进行；下图画的是一个交互区域从“看得见”到“能操作”的条件。

![首次文档用 HTML 先显示页面，再由载荷和客户端 JavaScript 接上交互；后续导航用新的 RSC 载荷更新组件树](resources/next-rsc-and-hydration.svg)

右栏从左栏最后一格继续。先输入 `April`，此时两行中只显示 April。点“最早优先”后，客户端用新的 RSC payload 更新现有组件树。`ReportSearch` 的位置、类型和 key 若保持，输入仍是 `April`，所以屏幕看起来没变。清空搜索框就能看见新的完整顺序 April、May。卸载子组件或重载文档时，这份本地搜索词会随组件消失。

服务器生成的 HTML 要与客户端首轮渲染一致，否则会出现 hydration mismatch (水合不匹配)，常见原因和处理见[水合时怎样保持首轮输出一致](urgent-and-deferred-updates.md#hydration：客户端首轮必须和服务端%20HTML%20一致)。

## 用 Suspense 分块等待

摘要和列表都拿到参数后才发请求。用 `Promise.all` 可以并行发出两次读取再一起展示，适合必须同时解读的结果。若列表人为延迟 700 ms，一起展示就会让快摘要也至少等这 700 ms。本例保留并行读取，只把两块区域的等待拆开。

1. 外层 `ReportPage` 立即返回标题 `<h1 id="summary">`，并把**尚未解包**的 `params`、`searchParams` Promise 交给 Suspense 里的 `ReportContent`；参数没到时显示“正在读取排序…”。
2. `ReportContent` 解包参数，然后开始两次读取。`getRows("42", sort)` 需要排序，`getSummary("42")` 只用报表 ID。示例将两者集中发起、各把 Promise 交给一个局部 Suspense。
3. 摘要先完成就先显示“行数：2”，不必等列表；列表完成后，把 May、April 的展示字段作为 props 交给 `ReportSearch`。

![报表参数在外层等待边界内解包，然后并行请求摘要与列表，每份结果接回自己的区域](resources/next-reports-suspense.svg)

如果 Page 在返回 JSX **之前**就 `await searchParams`，React 还没拿到 Page 内写的 Suspense 和外层标题，要由已有的祖先边界承接等待，例如同段的 `loading.tsx`。把等待移到子组件后，React 就能先返回标题和占位。这里的“静态外壳”指这部分内容无需等查询参数，具体动态路径能否在构建时预生成还取决于路由配置。

传输缓冲也会影响两块实际出现的时刻。等价示例把列表延迟设为 700 ms，观察到摘要先出现。前面 `Promise.all` 的 700 ms 是根据等待条件算出的下界。

这条数据链路与 React Router 的浏览器 loader 不同：这里是 Next 服务端访问外部上游，不是浏览器访问同源 `/api/...`。两种路由器的数据加载位置和导航协议不能互换。

> [!example]- 实现：静态标题、请求参数与两个独立等待区
>
> ~~~tsx
> // app/reports/[reportId]/page.tsx
> import { Suspense } from "react";
> import Link from "next/link";
> import { ReportSearch } from "./report-search";
>
> type SortOrder = "recent" | "oldest";
> type Row = { id: string; period: string; title: string };
> type Summary = { rowCount: number };
> type PageProps = {
>   params: Promise<{ reportId: string }>;
>   searchParams: Promise<{ sort?: string | string[] }>;
> };
>
> const UPSTREAM = "https://reports.example.test";
>
> function isRow(value: unknown): value is Row {
>   if (typeof value !== "object" || value === null) return false;
>   const row = value as Record<string, unknown>;
>   return typeof row.id === "string" && typeof row.period === "string" &&
>     typeof row.title === "string";
> }
>
> function parseRows(value: unknown): Row[] {
>   if (!Array.isArray(value)) throw new Error("Invalid rows response");
>   return (value as unknown[]).map(row => {
>     if (!isRow(row)) throw new Error("Invalid row");
>     return { id: row.id, period: row.period, title: row.title }; // 只投影展示字段
>   });
> }
>
> function parseSummary(value: unknown): Summary {
>   const s = value as Record<string, unknown> | null;
>   if (typeof s !== "object" || s === null || typeof s.rowCount !== "number" ||
>       !Number.isSafeInteger(s.rowCount) || s.rowCount < 0) {
>     throw new Error("Invalid summary response");
>   }
>   return { rowCount: s.rowCount };
> }
>
> async function getRows(reportId: string, sort: SortOrder): Promise<Row[]> {
>   const response = await fetch(
>     `${UPSTREAM}/api/reports/${encodeURIComponent(reportId)}/rows?sort=${sort}`,
>     { cache: "no-store" }
>   );
>   if (!response.ok) throw new Error("Could not load rows");
>   return parseRows(await response.json());
> }
>
> async function getSummary(reportId: string): Promise<Summary> {
>   const response = await fetch(
>     `${UPSTREAM}/api/reports/${encodeURIComponent(reportId)}/summary`,
>     { cache: "no-store" }
>   );
>   if (!response.ok) throw new Error("Could not load summary");
>   return parseSummary(await response.json());
> }
>
> export default function ReportPage({ params, searchParams }: PageProps) {
>   return (
>     <main>
>       <h1 id="summary">报表摘要</h1>
>       <Suspense fallback={<p role="status">正在读取排序…</p>}>
>         <ReportContent params={params} searchParams={searchParams} />
>       </Suspense>
>     </main>
>   );
> }
>
> async function ReportContent({ params, searchParams }: PageProps) {
>   const { reportId } = await params;
>   const { sort: rawSort } = await searchParams;
>   const sort: SortOrder = rawSort === "oldest" ? "oldest" : "recent";
>   const rowsPromise = getRows(reportId, sort);       // 两个请求同时启动
>   const summaryPromise = getSummary(reportId);
>   const href = (s: SortOrder) => `/reports/${encodeURIComponent(reportId)}?sort=${s}#summary`;
>
>   return (
>     <>
>       <nav aria-label="行排序">
>         <Link href={href("oldest")} aria-current={sort === "oldest" ? "page" : undefined}>
>           最早优先
>         </Link>
>         {" · "}
>         <Link href={href("recent")} aria-current={sort === "recent" ? "page" : undefined}>
>           最近优先
>         </Link>
>       </nav>
>       <Suspense fallback={<p role="status">正在取得摘要…</p>}>
>         <ReportSummary promise={summaryPromise} />
>       </Suspense>
>       <Suspense fallback={<p role="status">正在取得报表行…</p>}>
>         <ReportRows promise={rowsPromise} />
>       </Suspense>
>     </>
>   );
> }
>
> async function ReportSummary({ promise }: { promise: Promise<Summary> }) {
>   const summary = await promise;
>   return <p>行数：{summary.rowCount}</p>;
> }
>
> async function ReportRows({ promise }: { promise: Promise<Row[]> }) {
>   return <ReportSearch rows={await promise} />;
> }
> ~~~
>
> ~~~tsx
> // app/reports/[reportId]/report-search.tsx
> "use client";
>
> import { useState } from "react";
>
> type Row = { id: string; period: string; title: string };
>
> export function ReportSearch({ rows }: { rows: Row[] }) {
>   const [query, setQuery] = useState("");
>   const visible = rows.filter(row => row.title.toLowerCase().includes(query.toLowerCase()));
>   return (
>     <section>
>       <label>
>         搜索报表行
>         <input value={query} onChange={event => setQuery(event.target.value)} />
>       </label>
>       <ol aria-label="报表行">
>         {visible.map(row => <li key={row.id}>{row.period} — {row.title}</li>)}
>       </ol>
>     </section>
>   );
> }
> ~~~
>
> 排序控件用 `<Link>` 而不是主线一的 `aria-pressed` 按钮：切换排序就是切换地址，Link 保留链接语义，并让 Next 能预取目标。

示例在服务边界把 `response.json()` 当作 `unknown`，逐行检查并投影成只含展示字段的 DTO (Data Transfer Object，数据传输对象)，避免把上游行里可能存在的内部字段带进 RSC payload；摘要的 `rowCount` 也必须是非负安全整数（见 [TypeScript 能保证什么](../javascript/typescript-guarantees-and-runtime-validation.md)）。本例没有身份提供者，省略了鉴权接线；真实读取要先验证会话，再确认用户有权看报表 42。数据量大、需要分页，或过滤受权限影响时，把条件写进 URL，由服务端按条件查询，而不是把全部行发给浏览器再本地过滤。

## 缓存存在哪一层

这里已经有一块固定标题和两块按请求读取的区域。按请求生成整个页面会重复渲染标题。只静态交付页面、把取数留给浏览器，又要等客户端脚本运行。Cache Components 可以先交付能复用的外壳，再由服务端把本次请求的内容流式填入等待区域。外壳能复用，仍要单独决定摘要、行数据和导航载荷能否复用。

“页面变快了”可能来自几层完全不同的缓存，它们存的东西、失效方式和陈旧风险都不同：

| 层 | 存什么 | 本例怎样配置 |
|---|---|---|
| fetch 响应 | 某次 `fetch` 的响应，键依据请求信息 | 两次上游请求都用 `cache: "no-store"`，实际执行时不读写 Next 的持久数据缓存；`force-cache` 才显式保存 |
| 函数或组件结果 | `use cache` 标记的取数函数或组件的返回值；输入和捕获的可序列化值参与缓存键 | 未使用。允许陈旧一段时间的数据可以用它，并用 `cacheLife` 写明生命周期 |
| 浏览器里的 RSC 页面载荷 | 客户端路由器保存的已访问路由结果 | 框架管理；Back 可能直接复用，也可能重新请求 |

开启 Cache Components 后，`fetch` 的 `force-cache` 仍然有效，控制的是表中的 fetch 响应缓存。缓存与身份有关的数据时，缓存键要纳入权限范围。

从一次 Back 自外向内看。如果浏览器的路由缓存已交付 recent 的 RSC 载荷，就不会执行表里的上游 `fetch`。若需要重新生成载荷，且调用了 `getRows`，它的 `no-store` 才对这次上游读取生效。定位陈旧数据时，沿着这条路径找实际命中的层。独立的浏览器 HTTP 缓存有自己的规则。[一份 HTTP 响应什么时候可以直接复用，什么时候必须回源确认？](../../engineering-foundations/services/http-caching-and-conditional-requests.md)

> [!info] 实例：Next.js 16.4.6 的缓存配置与旧模型识别
> ~~~ts
> // next.config.ts
> import type { NextConfig } from "next";
> const nextConfig: NextConfig = { cacheComponents: true, partialPrefetching: true };
> export default nextConfig;
> ~~~
> 官方要求开启 `cacheComponents` 时显式设置 `partialPrefetching`，不设会输出警告，因为 Cache Components 的首个版本不含部分预取；只有迁移更早采用 Cache Components 的应用时才暂设为 `false`。官方计划在下一个大版本默认启用二者并移除这两个选项。维护未开启 Cache Components 的旧项目时，按上一缓存模型理解：动态页面的默认 fetch 在请求时执行，静态页面可能在构建时读取；`dynamic`、`revalidate` 等路由段选项不能原样套到新模型。开发模式的 HMR (Hot Module Replacement，热模块替换)可能复用部分 `no-store` 结果，实际缓存契约要在生产运行中检验。

## 等待与失败各有自己的边界

摘要和列表分别等待。若摘要失败，产品可以只替换摘要区域，也可以让整个报表段显示统一的错误界面。下面用段级文件说明两种边界分别包住哪些组件，本例选择把读取异常交给整个报表段。

`app/reports/[reportId]/loading.tsx` 会自动在该段的 Page 及其后代外建立一个 Suspense 边界，子树没准备好时显示整段的等待壳。它不包住同目录的 `layout.tsx`，也不捕获读取失败；layout 自己若要等未缓存的数据，需要在对应位置另设等待边界。本例 Page 能立即返回标题，并把等待放进更小的边界，所以段级 loading 是否真的可见取决于导航和完成时序。

`app/reports/[reportId]/error.tsx` 必须是 Client Component，它捕获本段 Page 和子段的错误，但不捕获同段 `layout.tsx` 抛出的错误，那会交给更上一级的边界；根 `layout.tsx` 失败时由 `app/global-error.tsx` 接手，它要自己包含 `html` 与 `body`。本例故意让请求失败和不合约的响应抛出异常，以演示段级边界：摘要请求一失败，整个报表页段都换成 fallback，而不只是摘要那一小块。产品若把上游 503 视作可预期状态，也可以在数据组件里捕获它，呈现局部失败，不把整段判为异常。哪类错误该由哪个边界接住，见 [React 错误边界](react-error-boundaries.md)。

> [!example]- 段级等待壳与错误边界（`retry` 自 Next.js 16.3 起稳定）
> ~~~tsx
> // app/reports/[reportId]/loading.tsx
> export default function Loading() {
>   return <p role="status">正在打开报表…</p>;
> }
> ~~~
>
> ~~~tsx
> // app/reports/[reportId]/error.tsx
> "use client";
> import { useEffect } from "react";
>
> export default function ReportError({ error, retry }: { error: unknown; retry: () => void }) {
>   useEffect(() => { console.error(error); }, [error]);
>   return (
>     <section>
>       <p role="alert">报表暂时无法显示。</p>
>       <button type="button" onClick={() => retry()}>重新读取</button>
>     </section>
>   );
> }
> ~~~

`retry()` 重新读取并渲染边界内的子树。URL 仍是 `sort=oldest` 时，重试沿同一个查询值重新渲染，成功后列表恢复为 April、May，不会悄悄改回 recent。服务端组件的错误传到客户端时，不要把原始的私密错误消息展示给用户；生产环境可以用 `error.digest` 关联服务端日志，用户只看到通用提示。

## Server Action 不是私有接口

加“标记已读”时，可以用表单或 `fetch` 提交到 Route Handler，再由页面处理等待、错误和刷新。端点要供移动端或外部系统使用时，这种显式 HTTP 契约很合适。只有本页表单会调用时，可以把表单提交与界面更新接到同一个 Server Action。

Server Action (服务端动作)是用于变更的 Server Function (服务端函数)，用 `"use server"` 标记，客户端通过 POST 调用。它依赖 React 和 Next.js 的调用约定，在网络上仍是可以直接请求的端点。每次调用都要重新认证调用者、授权这次操作、校验输入。

## 排序、Back 与取消

报表若同时放出 recent 和 oldest 两个链接，按链接预取可能各发一次请求。本例启用部分预取后，两者可以共用一个报表外壳，默认在导航时才解析目标 URL 的参数。预取仍会提前用掉网络流量，少有人点的链接可用 `prefetch={false}` 关闭。

点“最早优先”后，浏览器用目标 `oldest` 的载荷更新组件树，列表的服务端输入变为 April、May。等候期间看到旧内容还是占位，取决于预取是否已经拿到这部分、动态内容何时完成。观察这个案例时按 Next 的导航结果记录地址和画面，前章 React Router 的三列时序适用于它自己的 Data Mode。

Back 把地址恢复成 `sort=recent`，但可能复用客户端已有的路由结果，也可能重新请求载荷；不能断言一定发生了上游读取，也不保证恢复某个旧数据快照。数据没变时顺序仍是 May、April；URL 固定的只是排序条件。

服务端组件没有 React Router loader 那样的 `request.signal`。切换路由不等于 Next 已经取消了服务器端的 fetch 或数据库操作。只有客户端自己创建的 fetch，才能用客户端 `AbortController` 在组件清理时取消等待；服务端的工作要靠请求超时、幂等性和一致性约束兜底（见[取消与超时停得住什么](../javascript/cancellation-timeouts-and-concurrency.md)）。

这份主例的等价版本（路径为 `/reports`、不含动态段）在隔离的生产运行中检查过：Next.js 16.4.6、React 19.3.1、Node 26.13.0、Chrome 157，本地合成上游。排序、Back 和输入保留都符合上文；列表延迟 700 ms 时摘要先出现、列表仍显示等待；摘要第一次失败后，重试仍按当前的 `oldest` 读取。真实的身份授权和不同托管链路仍由应用接线决定。

## 识别旧版 Pages Router 代码

同一项目可以逐段从 Pages Router 迁移到 App Router，但每段代码都必须明确属于哪种路由器，不要把两套 API 拼进同一个文件。`next/router`、`router.query` 和 Pages Router 的数据函数不适用于 `app/` 下的页面；App Router 的客户端导航用 `next/link`，客户端代码里的程序化导航用 `next/navigation` 的 `useRouter`。

> [!info]- 维护 Pages Router 时的对照与再生规则
>
> | 需求 | Pages Router | App Router |
> |---|---|---|
> | 动态路径参数 | `next/router` 的 `router.query` | 页面收到 Promise `params`，`await` 后读取 |
> | 查询参数 | `router.query`；自动静态优化时首屏可能暂为空，客户端代码要在 Effect 里等 `router.isReady` | 页面收到 Promise `searchParams`，读取请求时的 URL |
> | 服务端数据 | `getServerSideProps` 按请求读；`getStaticProps` 读静态数据；动态路径用 `getStaticPaths` 列出构建路径 | 默认由 Server Component 读取；本例等待边界里的 `no-store` fetch 执行时取新数据 |
> | 刷新静态结果 | `getStaticProps` 的 `revalidate`，即 ISR (Incremental Static Regeneration，增量静态再生) | 按当前 App Router 缓存配置 |
> | API 端点 | `pages/api` 的默认处理器 | `app/**/route.ts` 按 HTTP 方法导出 |
>
> `revalidate: 60` 不是后台每分钟定时重建：构建出的页面先被缓存，60 秒后遇到的第一个请求仍拿到旧页并触发后台生成，生成成功后，之后的请求才拿到新页。对构建时未列出的动态路径，`getStaticPaths` 的 `fallback: false` 直接 404；`fallback: true` 在普通浏览器首次直达时先给 fallback 并在后台生成，但爬虫以及经 `next/link` 或 `next/router` 的客户端导航按 blocking 行为等待；`"blocking"` 对首次访问也等生成完成再返回。

## 从服务端载荷回到查询缓存

这里由 Next 交付排好序的行，浏览器保留搜索词。若同一页还有不经过导航的刷新或行内操作，可以让客户端查询缓存持有行副本。下一章沿用报表 42 和路由已提交的 `sort`，看缓存怎样在两个排序之间选择正确结果。[服务端数据怎样缓存、刷新和乐观更新，迟到的响应又归谁？](server-state-and-optimistic-updates.md)

> [!info]- 来源
> 版本：Next.js 16.4.6（[v16.4.6 release](https://github.com/vercel/next.js/releases/tag/v16.4.6)，2026-11-09 发布），官方文档核对于 2026-11-12。
> - Pages Router 的页面级取数与共享布局做法，以及 App Router 迁移路径见 [getServerSideProps — Behavior](https://nextjs.org/docs/pages/building-your-application/data-fetching/get-server-side-props#behavior)、[Pages and Layouts — Per-Page Layouts](https://nextjs.org/docs/pages/building-your-application/routing/pages-and-layouts#per-page-layouts)、[App Router Migration](https://nextjs.org/docs/app/guides/migrating/app-router-migration)。请求 API 改成异步的动机见 [Next.js 15 — Async Request APIs](https://nextjs.org/blog/next-15#async-request-apis-breaking-change)。
> - 并行启动多个读取与逐块显示的区别见 [Fetching Data — Parallel Data Fetching](https://nextjs.org/docs/app/getting-started/fetching-data#parallel-data-fetching) 和 [React 18 Working Group — New Suspense SSR Architecture](https://github.com/reactwg/react-18/discussions/37)。部分预取范围与显式关闭见 [partialPrefetching](https://nextjs.org/docs/app/api-reference/config/next-config-js/partialPrefetching) 与 [Link — prefetch](https://nextjs.org/docs/app/api-reference/components/link#prefetch)。
> - 文件约定、动态段、layout/page 共享、Route Handler 的方法导出（“文件约定把路径落到页面与布局”）：[Project Structure](https://nextjs.org/docs/app/getting-started/project-structure)、[Dynamic Segments](https://nextjs.org/docs/app/api-reference/file-conventions/dynamic-routes)、[Route Handler](https://nextjs.org/docs/app/api-reference/file-conventions/route)。
> - `params` 与 `searchParams` 的 Promise 形状、重复查询参数变数组、共享 layout 不接收 `searchParams`（“params 与 searchParams 都是 Promise”）：[page.js — Props](https://nextjs.org/docs/app/api-reference/file-conventions/page#props)；运行时 API 置于 Suspense 之下与参数 Promise 下传：[Uncached data was accessed outside of Suspense](https://nextjs.org/docs/messages/blocking-route#params-and-searchparams)。
> - 静态外壳与动态路径构建时预生成的区别（“用 Suspense 分块等待”）：[Next.js generateStaticParams](https://nextjs.org/docs/app/api-reference/functions/generate-static-params#with-cache-components)。
> - `"use client"` 模块边界、children 插槽、序列化 props，以及 RSC payload → HTML → hydrate 的顺序（“分界线”“首屏”）：[Server and Client Components — How they work](https://nextjs.org/docs/app/getting-started/server-and-client-components#how-do-server-and-client-components-work-in-nextjs)；水合一致性与 Effect 只在客户端运行：[React hydrateRoot](https://react.dev/reference/react-dom/client/hydrateRoot)、[React useEffect](https://react.dev/reference/react/useEffect)。
> - `<Link>` 客户端导航、部分预取、loading fallback 与后续 RSC 载荷（“排序、Back 与取消”）：[Linking and Navigating](https://nextjs.org/docs/app/getting-started/linking-and-navigating#prefetching)。
> - `cacheComponents` 要求 Node.js runtime、不支持段 `runtime` 导出，16.0 稳定；须显式设置 `partialPrefetching`，下一大版本将默认启用；`use cache`（“缓存存在哪一层”及实例 callout）：[cacheComponents](https://nextjs.org/docs/app/api-reference/config/next-config-js/cacheComponents)、[Caching — Enabling Cache Components](https://nextjs.org/docs/app/getting-started/caching#enabling-cache-components)、[`use cache`](https://nextjs.org/docs/app/api-reference/directives/use-cache)。
> - 上一缓存模型与新模型的 fetch 响应缓存 / 函数组件结果缓存，启用新模型后显式 fetch 缓存仍有效：[Caching and Revalidating (Previous Model)](https://nextjs.org/docs/app/guides/caching-without-cache-components)、[Migrating to Cache Components](https://nextjs.org/docs/app/guides/migrating-to-cache-components)、[fetch — options.cache](https://nextjs.org/docs/app/api-reference/functions/fetch#optionscache)。
> - `loading.tsx` 包围 Page 与后代但不包同目录 layout；`error.tsx` 的捕获范围、`retry`（16.3.0 起稳定）与全局错误边界（“等待与失败各有自己的边界”）：[loading.js — Behavior](https://nextjs.org/docs/app/api-reference/file-conventions/loading#behavior)、[error.js — retry / Global Error](https://nextjs.org/docs/app/api-reference/file-conventions/error#retry)。
> - Server Functions 使用 POST、可被直接请求，每次调用都要校验输入、认证并授权（“Server Action 不是私有接口”）：[Mutating Data](https://nextjs.org/docs/app/getting-started/mutating-data#what-are-server-functions)、[Data Security — Validating Client Input](https://nextjs.org/docs/app/guides/data-security#validating-client-input)、[Authentication and Authorization](https://nextjs.org/docs/app/guides/data-security#authentication-and-authorization)。
> - Pages Router 的 `getServerSideProps`、`getStaticProps`、`getStaticPaths` fallback 与 ISR 时序、`router.isReady`（“识别旧版 Pages Router 代码”）：[getServerSideProps](https://nextjs.org/docs/pages/building-your-application/data-fetching/get-server-side-props)、[getStaticProps](https://nextjs.org/docs/pages/api-reference/functions/get-static-props)、[getStaticPaths](https://nextjs.org/docs/pages/api-reference/functions/get-static-paths#fallback-true)、[Incremental Static Regeneration](https://nextjs.org/docs/pages/guides/incremental-static-regeneration)、[Pages Router useRouter](https://nextjs.org/docs/pages/api-reference/functions/use-router)。
> - 主例等价版本的生产运行检查（Next.js 16.4.6、React 19.3.1、Node 26.13.0、Chrome 157，本地合成上游）为 2026-11-12 的本地运行结果。
