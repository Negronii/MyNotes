# 前端测试该在哪一层证明什么？

发布时要确认旧报表页还能打开编辑抽屉。在新页面上，也要确认用户点“最早优先”能看到正确的顺序，按 Back 又能恢复。这些检查所需的条件不同。用一次浏览器测试覆盖所有情况，难以稳定复现请求失败；只测函数或组件，又看不到真实的历史记录和产物 URL。本章沿排序流程选择测试边界，最后把关键操作放回将要发布的产物上检查。

## 要证明的结论

沿用[主线一的报表页](../browser/from-url-to-interactive-page.md)。本章要证明的是排序这条流程：

1. 用户打开 `/reports/42?sort=recent#summary`，`ol#reports` 里是 May、April 两行（业务 ID `r-104`、`r-103`），“最近优先”（`Most recent`）按钮处于按下状态（`aria-pressed="true"`）。
2. 点击“最早优先”（`Oldest first`）后，地址变成 `/reports/42?sort=oldest#summary` 并新增一条历史记录，列表变为 April、May，“最早优先”变为按下状态。
3. 按 Back，地址回到 `sort=recent`，列表恢复 May、April。

本例由服务端决定行序。页面把 URL 中的 `sort` 传给同源的 `GET /api/reports/42?sort=…`，按响应给出的顺序显示各行的文字。`r-104` 这一行的数据形如 `{ id: "r-104", label: "May report" }`。

“点击事件触发了”或“组件内部 state 等于 `oldest`”都不足以证明这条流程可用。测试要验证的是用户看到的结果、真实的地址与历史，以及请求边界上发生了什么。

## 按风险选测试边界

| 测试边界 | 适合证明 | 报表排序中的例子 |
|---|---|---|
| 单元测试 | 不涉及 DOM 的纯转换与解析 | 非法的 `sort` 值被拒绝；接口字段正确映射成行数据 |
| 组件集成测试 | 组件、Hook、可访问控件和请求边界一起工作 | 点“最早优先”后显示等待状态并保留旧行；成功后行序变为 April、May；失败时出现错误提示 |
| 浏览器端到端测试 | 浏览器历史、真实 URL、路由、资源加载和服务组合 | 从 recent 点“最早优先”，确认 URL 和行序，再按 Back 恢复 recent |

先找能直接观察失败的边界。检查 `sort` 解析只需调用函数；检查等待或报错需要渲染组件，并用 mock (替身)控制依赖何时返回；检查 Back 和深链需要让真实浏览器执行历史导航。到交付时仍用浏览器，再把被测页面换成实际要发布的构建，覆盖真实的资源路径和服务器行为。

把风险对应到可证明边界的通用方法见[一次改动该在哪一层测试，怎样证明测试能区分对错？](../../engineering-foundations/practice/testing-by-failure-boundary.md)；本章只讲前端特有的边界。

## 组件测试：按用户能找到的角色和名称查询

用 CSS 选择器或测试 ID 能定位特定节点，适合没有稳定语义入口的部件。但测试即使找到旧的排序节点，也可能漏掉按钮丢了角色或可访问名称的问题。排序按钮本来就有名称、角色和按下状态，可以让组件测试用这些公开特征定位它。

以 React Testing Library (RTL) 为例，`getByRole("button", { name: "Oldest first" })` 按角色和可访问名称找按钮，带 `pressed: true` 时还要求它处于按下状态。按钮内的文字提供名称，`aria-hidden` 的箭头图标不参与计算。根据要观察的时机和数量，选择同类查询的不同变体。

| 查询 | 没有匹配 | 多个匹配 | 适合 |
|---|---|---|---|
| `getByRole` | 立即抛错 | 抛错 | 断言元素此刻存在且唯一 |
| `queryByRole` | 返回 `null` | 抛错 | 断言元素不存在 |
| `findByRole` | 重试，超时仍没有就拒绝 | 重试，超时仍不唯一就拒绝 | 等待一个异步出现的唯一元素 |

每种都有 `getAllBy…`、`queryAllBy…`、`findAllBy…` 的复数版本，用于本来就有多个匹配的场合，例如列表项。

只要按钮的角色、名称和状态还符合契约，重构内部 state、样式类名或 Hook 时就不必改这个查询。

其余几条约定：

- **用户操作用 `user-event`。** 它按真实用户的事件序列执行点击和键盘输入，比直接派发单个事件更接近浏览器行为。
- **等待可见结果，不固定睡眠。** 异步数据出现时等可见的行或状态提示；等待和重试的细节、`act` 边界和假时钟见下一章[异步代码和外部依赖怎样测才可信？](async-tests-and-mocks.md)。
- **Hook 契约用 `renderHook`。** 作为复用接口发布的 Hook 可以单独测；只被一个组件使用的 Hook，直接测那个组件更能表达用户行为。
- **快照只记录稳定的小结构。** 大快照说不清用户需要看到什么，排序和错误行为应写有含义的断言。

## 浏览器测试：走一遍真实的 URL 与 Back

组件测试里可以看到新行。要检查排序是否正确改变了浏览器历史，还得真的按一次 Back。下面用 Playwright 驱动浏览器，保留页面的路由和渲染逻辑，在 API 边界为两种 `sort` 配好可重复的响应。`baseURL` 给出站点 origin (源)，比如 `http://localhost:4173`，测试再拼接完整的报表路径。两份返回的行文字各有一个前缀，下一节说明它能查出哪种错误。

| 用户步骤 | 地址中的排序 | “最早优先”按下 | 应看到的列表 |
| --- | --- | --- | --- |
| 打开报表 | `sort=recent` | 否 | May、April，行文字带 `Recent API:` |
| 点击“最早优先” | `sort=oldest` | 是 | April、May，行文字带 `Oldest API:` |
| 按 Back | `sort=recent` | 否 | 恢复 May、April 及 `Recent API:` 前缀 |

三个地址都保留 `#summary`。

## 怎样证明页面真的用了拦截返回的数据

只检查行序时，发了 oldest 请求却丢弃响应的页面也可能通过。它只要把 recent 的旧行倒过来，就会呈现 April、May。要区分这两种实现，先在替身响应里放入只有这份响应才有的内容，例如 `Oldest API: April report`，再检查浏览器里是否真的出现了这行文字。

下面的测试从三处取证。

1. **看页面显示了哪份响应。** 点击后的文本必须带 `Oldest API:`，而 Back 后要恢复 `Recent API:`。只把旧行倒过来的实现在点击后还会显示 `Recent API:`。
2. **看被拦截的请求是否符合契约。** `page.route` 按源和路径匹配报表 API，处理函数再检查方法是 `GET`，并且 `sort` 恰好出现一次、取值合法。
3. **看两种排序是否都请求过。** `servedSorts` 最后须包含 recent 和 oldest。预取、在 Back 时使用已得到的数据或重新请求都可能是正确实现，因此只要求两种响应都经过了拦截。

> [!example]- 完整 Playwright 测试
>
> 项目配置需要设置 `baseURL`，并在 `use` 中设置 `serviceWorkers: "block"`（原因见下文“page.route 拦得到什么”）。报表页只有 `ol#reports` 一个列表，所以直接按 `list` 角色定位；页面有多个列表时，应给它一个可访问名称再按名称查询。
>
> ~~~ts
> import { expect, test } from "@playwright/test";
>
> type Sort = "recent" | "oldest";
>
> const rowsBySort: Record<Sort, { id: string; label: string }[]> = {
>   recent: [
>     { id: "r-104", label: "Recent API: May report" },
>     { id: "r-103", label: "Recent API: April report" }
>   ],
>   oldest: [
>     { id: "r-103", label: "Oldest API: April report" },
>     { id: "r-104", label: "Oldest API: May report" }
>   ]
> };
>
> test("sorts the report and restores the previous URL with Back", async ({ page }) => {
>   const baseURL = test.info().project.use.baseURL;
>   if (typeof baseURL !== "string") {
>     throw new Error("This test requires a configured Playwright baseURL.");
>   }
>   const appOrigin = new URL(baseURL).origin;
>   const reportURL = (sort: Sort) => {
>     const url = new URL("/reports/42", baseURL);
>     url.searchParams.set("sort", sort);
>     url.hash = "summary";
>     return url.href;
>   };
>   const servedSorts = new Set<Sort>();
>
>   await page.route(
>     url => url.origin === appOrigin && url.pathname === "/api/reports/42",
>     async route => {
>       expect(route.request().method()).toBe("GET");
>       const sorts = new URL(route.request().url()).searchParams.getAll("sort");
>       expect(sorts).toHaveLength(1);
>       const sort = sorts[0];
>       if (sort !== "recent" && sort !== "oldest") {
>         throw new Error(`Unexpected sort value: ${sort ?? "(missing)"}`);
>       }
>       servedSorts.add(sort);
>       await route.fulfill({ json: rowsBySort[sort] });
>     }
>   );
>
>   const rows = page.getByRole("list").getByRole("listitem");
>   const recentButton = page.getByRole("button", { name: "Most recent" });
>   const oldestButton = page.getByRole("button", { name: "Oldest first" });
>
>   await page.goto(reportURL("recent"));
>   await expect(page).toHaveURL(reportURL("recent"));
>   await expect(rows).toHaveText(["Recent API: May report", "Recent API: April report"]);
>   await expect(recentButton).toHaveAttribute("aria-pressed", "true");
>   await expect(oldestButton).toHaveAttribute("aria-pressed", "false");
>
>   await oldestButton.click();
>   await expect(page).toHaveURL(reportURL("oldest"));
>   await expect(recentButton).toHaveAttribute("aria-pressed", "false");
>   await expect(oldestButton).toHaveAttribute("aria-pressed", "true");
>   await expect(rows).toHaveText(["Oldest API: April report", "Oldest API: May report"]);
>
>   await page.goBack();
>   await expect(page).toHaveURL(reportURL("recent"));
>   await expect(recentButton).toHaveAttribute("aria-pressed", "true");
>   await expect(oldestButton).toHaveAttribute("aria-pressed", "false");
>   await expect(rows).toHaveText(["Recent API: May report", "Recent API: April report"]);
>
>   expect([...servedSorts].sort()).toEqual(["oldest", "recent"]);
> });
> ~~~

> [!info] 实跑记录（Playwright 1.65.0，Chrome 158.0.8127.89，2026-12-03）
> 用符合本节契约的最小页面复跑通过。保留请求但只倒序 recent 行，测试在点击后的行文本断言处失败。让 `Most recent` 错误地保持未按下，测试在初次打开页面的按钮状态断言处失败。

## page.route 拦得到什么

接测试服务可以验证实际 API 契约。上例的目标是精确指定两份响应，再检查页面怎样读取、解析和渲染，所以把报表 API 的响应交给 `page.route` 控制。选择这个边界后，还要知道有哪些请求绕过它，以及它会改变哪些浏览器行为。

`page.route` 只能拦截**这个浏览器页面**发出的请求，几条边界决定了 Mock 测试能证明的范围：

- **Service Worker 接管的请求拦不到。** 应用若注册了 Service Worker，请求可能由它处理而不经过 `page.route`。本例要求在 Playwright 配置里设置 `serviceWorkers: "block"`。
- **服务端发出的请求拦不到。** 例如 Next.js Server Component 在服务器进程里发出的上游 `fetch` 不经过浏览器，要为它配置测试用的上游服务。
- **启用路由会禁用 HTTP 缓存。** 所以这类测试不能证明浏览器缓存行为；缓存语义见[发布新版本时，怎样让缓存和还开着的旧页面都不出错？](hashed-release-and-caching.md)。
- **替换层决定证据范围。** 可以把 `page.route` 换成测试服务或 Mock Service Worker。保留页面的路由实现，才测得到排序和 Back 怎样改变历史；接实际 API，才能检查真实服务是否遵循约定。

## URL 和 DOM 断言证明不了什么

每种断言只证明它观察到的那一层：

- **地址与滚动位置。** `#summary` 指向 `h1#summary`，浏览器保留这个片段，它不会随 HTTP 请求发送。本例给 API 的排序值来自 `sort` 查询参数。若还要求页面滚到摘要标题，要单独检查标题相对视口的位置。参见 [URL 各部分怎样影响导航](../browser/navigation-history-and-url-state.md)。
- **控件语义与实际读屏。** `getByRole` 根据页面中的角色与可访问名称匹配按钮。要确认某款读屏软件实际怎样播报，还要用它验证。
- **页面与服务。** 拦截过的 API 证明的是给定响应时页面的表现。真实服务要由服务端测试或接实际 API 的测试来验证。

## 交付检查：测将要发布的那份产物

在开发服务器走通的排序流程，换成构建产物后也可能因为公开路径、chunk 加载或路由回退而失败。交付时先构建，再按计划部署的路径提供这组文件，用浏览器复跑关键操作。

~~~text
typecheck -> unit/component tests -> production build
  -> serve that build -> critical browser journey
  -> promote the same artifact
~~~

几个要点：

- **从深链开始。** 用接近生产的服务器，在全新的浏览器上下文里直接打开 `/reports/42?sort=recent#summary`，再跑排序和 Back。保留 API 替身时，只能确认这套部署路径下的前端行为。要验证生产缓存时，用没有 `page.route` 拦截的用例。
- **部署配置不同就另测。** 目标环境若使用另一个 base 路径、不同的单页应用（SPA）回退规则、真实 API 代理或 Service Worker，要在相应的 base 路径和服务器配置下再冷开深链和刷新，并按发布风险决定是否接真实 API。
- **跨版本检查旧页面。** 按[发布章的 v41/v42 案例](hashed-release-and-caching.md#发布时先上传什么、后切换什么，旧文件留多久？)在没有旧编辑器副本的浏览器上下文里打开 v41 标签页，部署 v42 后才第一次点编辑。检查旧的 JavaScript URL 返回 200 且抽屉实际打开，另测资源目录中缺失的文件返回 404。
- **晋级同一份产物。** 发布时晋级通过检查的那一份构建产物，而不是重新构建；重新构建可能部署出另一份代码。
- **把 source map 和产物版本配对。** 核对错误收集工具可以映回这份代码，并按[构建章的 source map 检查](build-pipeline-and-bundling.md#source%20map%20怎样把报错映回源码，又会暴露什么？)控制映射文件的访问范围。

> [!info] Vite 的本地预览（Vite 8.3.8，核对于 2026-11-12）
> `vite preview` 可以在本地预览刚构建的 `dist`，适合做上面的冷开检查，但官方不把它定位为生产服务器。

产物晋级、运行时配置和发布门禁的通用做法见[已验证的产物怎样原样晋级到生产？](../../engineering-foundations/practice/build-once-promote-by-digest.md)。

## 分好层之后，组件层的异步断言怎样写

浏览器用例已经给出了排序成功后的观察点。为了单独验证等待和失败，下一章从同一页面抽出列表组件，把报表读取函数作为可控依赖。在请求未返回时先断言旧行与等待提示，再分别让它成功或失败。见[异步代码和外部依赖怎样测才可信？](async-tests-and-mocks.md)。

> [!info]- 来源
> - 测试边界与按角色查询（“组件测试”一节）：React Testing Library 16.3.3（[npm](https://www.npmjs.com/package/@testing-library/react)）；查询变体的契约与 `pressed` 等状态选项：[ByRole](https://testing-library.com/docs/queries/byrole/)、[About Queries](https://testing-library.com/docs/queries/about/)；`findBy` 重试到唯一元素出现或超时：[Async Methods](https://testing-library.com/docs/dom-testing-library/api-async/)及 [DOM Testing Library `makeFindQuery`](https://github.com/testing-library/dom-testing-library/blob/main/src/query-helpers.ts)。`renderHook` 与 `act`：[API](https://testing-library.com/docs/react-testing-library/api/)。
> - `user-event` 的用户交互模型：user-event 14.6.10（[npm](https://www.npmjs.com/package/@testing-library/user-event)），[Introduction](https://testing-library.com/docs/user-event/intro/)，核对于 2026-11-12。
> - Playwright 断言、URL 谓词路由、`route.fulfill`、路由禁用 HTTP 缓存、Service Worker 边界与 `serviceWorkers` 配置（“浏览器测试”“page.route 拦得到什么”两节）：Playwright 1.65.0（[npm](https://www.npmjs.com/package/@playwright/test)），[Assertions](https://playwright.dev/docs/test-assertions)、[Page route](https://playwright.dev/docs/api/class-page#page-route)、[Network](https://playwright.dev/docs/network)、[Configuration (use)](https://playwright.dev/docs/test-use-options)，核对于 2026-11-12。
> - 用测试服务器启动构建产物：[Playwright webServer](https://playwright.dev/docs/test-webserver)，核对于 2026-11-12。
> - `vite preview` 用于本地预览、不是生产服务器：Vite 8.3.8（[npm](https://www.npmjs.com/package/vite)），[Vite CLI](https://vite.dev/guide/cli.html#vite-preview)、[Static deployment](https://vite.dev/guide/static-deploy.html)，核对于 2026-11-12。
