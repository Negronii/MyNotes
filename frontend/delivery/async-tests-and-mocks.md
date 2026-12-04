# 异步代码和外部依赖怎样测才可信？

上一章在浏览器里观察了排序成功后的结果。要单独验证请求等待和失败，需要让测试控制返回时机。测试先让读取函数保持未完成，看到等待提示以后再决定成功还是失败，最后等 React 把结果提交到 DOM 再断言。下文以 Jest 30.5 与 React Testing Library (RTL) 16.3 跟踪这个过程。

## 要证明的三个结果

把报表页的排序按钮和列表抽成 `ReportPanel`。初始数据显示 `r-104`（May report）和 `r-103`（April report）。点击“最早优先”（`Oldest first`）时，组件调用通过 prop (属性)传入的 `loadReports("oldest")`，等它返回新行。真实页面的读取函数会调用 API，组件测试可以用替身决定这个 Promise 怎样结算。

1. **等待中**：出现 `role="status"` 的等待提示，May、April 旧行仍在。
2. **成功**：行序变为 April、May，等待提示消失，`Oldest first` 变为按下状态（`aria-pressed="true"`）。
3. **失败**：出现 `role="alert"` 的错误提示，旧行保留，等待提示消失。

`loadReports` 的调用记录只说明组件向依赖要了什么。等待提示、行文字和按钮状态要从 DOM 上观察。地址与 Back 由[前一章的浏览器测试](frontend-testing-strategy.md#浏览器测试：走一遍真实的%20URL%20与%20Back)检查。

## Mock 停在真实依赖边界

接真实服务时，请求何时完成、返回成功还是失败，由网络和服务决定。mock (替身)让测试控制这一处，其余代码照常运行。本例替换 `loadReports`，保留 `ReportPanel` 自己的状态管理和渲染。为了检查成功时真的用了返回值，沿用上一章的办法，让返回的行带上 `Oldest API:`；只把旧行倒过来会缺这个标记。

使用 Jest Mock 时要分清几件事：

- **`jest.fn` 记录一次调用的输入和返回值。** 例如 `mock.results[0].value` 在这里是返回的 Promise 对象。检查用户是否看到了响应里的报表，要等它兑现后查行文字。
- **`jest.spyOn(object, method)` 默认仍执行原实现。** 要替换行为，需再调用 `mockReturnValue` / `mockImplementation`；测试后用 `mockRestore` 恢复原方法。
- **模块 Mock 的生效顺序取决于模块系统。** 被测模块在加载时就绑定了它导入的依赖，所以 Mock 必须在被测模块加载前登记。

> [!info]- Jest 30.5 中的模块 Mock 顺序
> 组件直接接收 `loadReports` 时，传一个读取替身就够了。已有的路由数据加载函数如果静态导入服务函数，可以替换那条导入，保留路由的验证逻辑。关键是赶在被测模块绑定依赖之前登记替身。
>
> 在 Babel 把代码转换成 CommonJS 的配置下，`babel-jest` 会把 `jest.mock(...)` 调用提升到所有导入之前，所以写在文件中间也能生效。这是该转换器的行为，不是所有转换器的通用规则。
>
> 原生 ESM 中静态 `import` 总是先于模块体执行（ESM 的加载与链接见[import 写下后，谁负责找到、链接和执行文件？](../javascript/modules-and-host-boundaries.md)），无法提升。做法是先用 `unstable_mockModule` 登记工厂函数，再用动态 `import()` 加载被测模块：
>
> ~~~javascript
> import { jest } from "@jest/globals";
>
> jest.unstable_mockModule("./report-api.js", () => ({
>   fetchReports: jest.fn()
> }));
>
> const { reportsLoader } = await import("./reports-loader.js");
> ~~~
>
> 这里 `reports-loader.js` 静态导入了 `./report-api.js` 的 `fetchReports`，动态导入发生在登记之后，所以它拿到的是 Mock。几个前提：Jest 的 ESM 支持整体仍标为实验性，`unstable_mockModule` 带 unstable 前缀；要关闭转换或让转换器输出 ESM，并用 Node 的 `--experimental-vm-modules` 启动 Jest；文件要用 `.mjs` 或在 `package.json` 里设 `"type": "module"`。Jest 30.5.2 对 Node 24.9+ 上可同步求值的 ESM 图也支持 automock 和手写 Mock；含顶层 `await` 或异步解析器/转换器的图，按当前 ESM 文档选方法。2026-11-26 在 Node 26.13.1 上实跑过上面的登记顺序。

## 假时钟：由测试决定请求何时返回

要同时看到等待状态和成功状态，测试得决定依赖在哪两次断言之间返回。按真实时钟睡 300 ms，容易遇到计时任务还在排队，也拖慢测试。只关心先后时，可以让测试直接兑现 Promise。下面专门演示依赖计时器的写法，把替身设成 300 ms 后完成，再用 fake timers (假时钟)推进这段时间。

下图追踪成功用例的两次断言，说明推进假时钟之后，还要等哪一步才能查询新行。

~~~mermaid
%%{init: {"sequence": {"mirrorActors": false, "actorMargin": 44}}}%%
sequenceDiagram
    participant T as 测试
    participant R as 组件与 DOM
    participant C as 假时钟
    T->>R: render，显示 May、April
    T->>R: await user.click（最早优先）
    R->>C: loadReports("oldest") 的替身<br/>安排 300 ms 计时器
    Note over R: Promise 待定<br/>显示等待提示，保留旧行
    T->>R: 断言调用参数、等待提示和旧顺序
    Note over T,C: 测试在 await act 内异步推进 300 ms
    C-->>R: 计时器到期，兑现 Promise
    Note over R: 处理器从 await 恢复，排入更新<br/>React 提交到 DOM
    Note over T,R: await act 完成
    T->>R: 断言 Oldest API 的 April → May<br/>等待提示消失，最早优先已按下
~~~

失败用例让 `loadReports` 返回已经拒绝的 Promise。等错误提示出现后，检查旧行仍在、等待提示消失、“最早优先”未按下。

这条时间线里，点击和返回都用了计时器，要分别控制。

- **把推进函数交给 `user-event`。** `user-event` 在点击和输入过程中也会安排计时任务；启用假时钟后，它自己的等待也要靠推进，所以 `userEvent.setup` 要传入 `advanceTimers: jest.advanceTimersByTime`。不要用 `delay: null` 绕过。
- **推进时用异步版本。** 计时器回调兑现 Promise 后，后续的 `then` 回调和 `await` 续跑在微任务里执行（时机见[事件循环怎样安排任务、微任务和渲染？](../browser/event-loop-tasks-and-rendering.md)）。`jest.advanceTimersByTimeAsync` 会让已排入的 Promise 回调有机会在推进过程中执行；同步的 `advanceTimersByTime` 不会等它们。异步计时器 API 只在现代假时钟下可用，旧式（legacy）假时钟不支持。

若用例只需立即成功，用 `mockResolvedValue` 就能提供数据；防抖或加载延迟之类的行为才需要为等待指定时间。

## act：等 React 把更新提交到 DOM

计时器兑现 Promise 后，`setRows`、`setSort` 和 `setLoading(false)` 会排入更新。把推进时钟放进 `await act(async () => …)`，是为了等 React 提交这些更新后再同步查询 DOM。render 与 commit 的分工见[React 怎样把一次用户操作变成界面更新？](../ui-state/react-update-model.md)。

本例直接 `await user.click(…)`，RTL 会为普通的渲染和交互处理 `act` 边界。测试主动推进计时器，或直接调用会改状态的回调时，要为这次更新显式使用 `act`。

**等待异步出现的元素用 `findBy`，等待整条断言成立用 `waitFor`。** 失败用例里错误提示要等 Promise 拒绝后才出现，所以用 `await screen.findByRole("alert")`。如果需要反复重试的是一整条断言，用 `waitFor`，它有两条约束：

- 回调在条件未满足时必须**抛出**断言错误；返回 `false` 不会触发重试。
- 不要把点击等副作用放进回调，因为回调会被重复执行。

**本例只定义了一次一个请求。** 按钮在 `loading` 时禁用，所以不会出现两个请求同时在途。产品若允许连续切换或重试，还要另测请求乱序返回时，迟到的旧响应不会覆盖新结果；按身份丢弃过期结果的机制见[服务端数据怎样缓存、刷新和乐观更新，迟到的响应又归谁？](../ui-state/server-state-and-optimistic-updates.md)。

## 测试必须等到断言执行完

即使代码里写了 `act` 或 `findByRole`，用例也得等待它返回的 Promise。用例调用这些函数后直接返回，运行器可能在断言执行前就把它算作完成。以 Jest 为例，可以通过两种方式告诉运行器什么时候算完。

- **返回 Promise**：`async` 测试函数返回的 Promise，或测试中 `return` 的 Promise，运行器会等它结算。
- **`done` 回调**：测试函数声明 `done` 参数，运行器等到它被调用。

同一个用例选择一种方式。下面的成功用例等待 `act`，失败用例等待 `findByRole("alert")`，两者都通过 `async` 测试函数把等待传给 Jest。

两条容易写错的断言：

- `expect(p).resolves` / `.rejects` 自身也返回 Promise，必须 `await` 或 `return`，否则同样不会被等待。
- `toThrow` 只检查同步调用抛错。异步拒绝要写成 `await expect(loadReports("oldest")).rejects.toThrow("unavailable")`。

> [!example]- 完整组件与测试代码
> 在安装 Jest、RTL 和 React 的项目中使用，TSX 转换和 DOM 设置见下文的运行环境。
> 2026-12-03 用 Node.js 26.13.1、Jest 30.5.2、RTL 16.3.3 和 React 19.3.1 复跑，两条用例通过。把组件改为等待响应后只倒序旧行，成功用例会在行文字断言处失败。
>
> ~~~tsx
> import { useState } from "react";
> import { act, render, screen, within } from "@testing-library/react";
> import userEvent from "@testing-library/user-event";
> import "@testing-library/jest-dom/jest-globals";
> import { afterEach, beforeEach, expect, jest, test } from "@jest/globals";
>
> type SortOrder = "recent" | "oldest";
> type Report = { id: string; label: string };
> type LoadReports = (sort: SortOrder) => Promise<Report[]>;
>
> const recentRows: Report[] = [
>   { id: "r-104", label: "May report" },
>   { id: "r-103", label: "April report" }
> ];
> const oldestRows: Report[] = [
>   { id: "r-103", label: "Oldest API: April report" },
>   { id: "r-104", label: "Oldest API: May report" }
> ];
>
> function ReportPanel({ loadReports }: { loadReports: LoadReports }) {
>   const [sort, setSort] = useState<SortOrder>("recent");
>   const [rows, setRows] = useState(recentRows);
>   const [loading, setLoading] = useState(false);
>   const [error, setError] = useState(false);
>
>   async function showSort(next: SortOrder) {
>     setLoading(true);
>     setError(false);
>     try {
>       setRows(await loadReports(next));
>       setSort(next);
>     } catch {
>       setError(true);
>     } finally {
>       setLoading(false);
>     }
>   }
>
>   return (
>     <section>
>       <button
>         type="button"
>         aria-pressed={sort === "recent"}
>         disabled={loading}
>         onClick={() => void showSort("recent")}
>       >
>         Most recent
>       </button>
>       <button
>         type="button"
>         aria-pressed={sort === "oldest"}
>         disabled={loading}
>         onClick={() => void showSort("oldest")}
>       >
>         Oldest first
>       </button>
>       {loading && <p role="status">Loading reports…</p>}
>       {error && <p role="alert">Could not load reports.</p>}
>       <ol id="reports" aria-busy={loading}>
>         {rows.map(report => (
>           <li key={report.id}>{report.label}</li>
>         ))}
>       </ol>
>     </section>
>   );
> }
>
> const rowsText = () =>
>   within(screen.getByRole("list"))
>     .getAllByRole("listitem")
>     .map(row => row.textContent);
>
> beforeEach(() => {
>   jest.useFakeTimers();
> });
>
> afterEach(() => {
>   jest.runOnlyPendingTimers();
>   jest.useRealTimers();
> });
>
> test("keeps the old rows while pending, then shows the oldest order", async () => {
>   const loadReports = jest.fn<LoadReports>(
>     sort =>
>       new Promise(resolve => {
>         setTimeout(() => resolve(sort === "oldest" ? oldestRows : recentRows), 300);
>       })
>   );
>   const user = userEvent.setup({ advanceTimers: jest.advanceTimersByTime });
>
>   render(<ReportPanel loadReports={loadReports} />);
>   await user.click(screen.getByRole("button", { name: "Oldest first" }));
>
>   expect(loadReports).toHaveBeenCalledWith("oldest");
>   expect(screen.getByRole("status")).toBeInTheDocument();
>   expect(rowsText()).toEqual(["May report", "April report"]);
>
>   await act(async () => {
>     await jest.advanceTimersByTimeAsync(300);
>   });
>
>   expect(screen.queryByRole("status")).not.toBeInTheDocument();
>   expect(rowsText()).toEqual(["Oldest API: April report", "Oldest API: May report"]);
>   expect(
>     screen.getByRole("button", { name: "Oldest first", pressed: true })
>   ).toBeInTheDocument();
> });
>
> test("shows an alert and keeps the old rows when loading rejects", async () => {
>   const loadReports = jest
>     .fn<LoadReports>()
>     .mockRejectedValue(new Error("service unavailable"));
>   const user = userEvent.setup({ advanceTimers: jest.advanceTimersByTime });
>
>   render(<ReportPanel loadReports={loadReports} />);
>   await user.click(screen.getByRole("button", { name: "Oldest first" }));
>
>   expect(await screen.findByRole("alert")).toHaveTextContent("Could not load reports.");
>   expect(rowsText()).toEqual(["May report", "April report"]);
>   expect(screen.queryByRole("status")).not.toBeInTheDocument();
>   expect(
>     screen.getByRole("button", { name: "Oldest first", pressed: false })
>   ).toBeInTheDocument();
> });
> ~~~

## 测试文件要先被发现

测试运行器先按配置找到测试文件，再载入并执行其中注册的用例。若新增文件漏在收集范围之外，其他用例依然可能全绿，新增的 `test()` 根本没有执行机会。

> [!info] Jest 30.5 的发现规则
> 默认配置下，`ReportPanel.test.tsx`、`ReportPanel.spec.tsx` 或 `__tests__/ReportPanel.tsx` 都会被收集；放在别处的普通组件文件 `ReportPanel.tsx`，不会因为里面写了 `test()` 就成为测试文件。
>
> 项目可以用 `testMatch`（glob 模式）或 `testRegex`（正则）改变规则，两者不能同时设置；根目录、忽略规则和命令行筛选也会影响实际运行集合。找不到测试时，先用 `jest --listTests` 看实际收集到的列表。

测试出现在收集列表里之后，若仍无法运行，接着查失败发生在转换 TSX 时，还是在渲染组件时。

## 运行环境：DOM 和 JSX 不是默认就有的

测试在 Node 里运行。`Unexpected token` 指向 JSX 时，先查转换器；`document is not defined` 则先查是否启用了模拟浏览器 DOM 的测试环境。示例还依赖 RTL 在每个用例后卸载上一个组件。

> [!info] 本章实例的环境前提（Jest 30.5.2、jest-environment-jsdom 30.5.2）
> - **DOM**：Jest 默认的 `node` 环境没有 DOM。要单独安装 `jest-environment-jsdom`，并设置 `testEnvironment: "jsdom"`。
> - **TSX**：要配置 TypeScript/JSX 转换器。本例用 Babel 的 `@babel/preset-react` 自动 JSX 运行时（automatic runtime），所以组件文件不需要导入 `React`；若用传统运行时（classic runtime），生成 `React.createElement` 的模块必须导入 `React`。
> - **自动清理**：RTL 会在检测到全局 `afterEach` 时自动注册 `cleanup`，卸载上一个测试渲染的组件。这依赖 Jest 默认的 `injectGlobals: true`；测试代码里的 `expect`、`jest`、`test` 等则从 `@jest/globals` 显式导入。关掉全局注入时，要自己在 `afterEach` 里调用 `cleanup`。

## 断言按数据结构和观察方式选

| 断言 | 适合检查 |
|---|---|
| `toBe(value)` | 原始值或同一引用，按 `Object.is` 比较（三种相等规则见[JavaScript 的值有哪些类型，“相等”又有几种？](../javascript/values-types-and-equality.md)） |
| `toEqual(value)` | 数组和对象的递归值相等 |
| `toStrictEqual(value)` | 在 `toEqual` 之上，还区分缺失属性与值为 `undefined` 的属性等结构差异 |
| `toHaveBeenCalledWith(...args)` | Mock 在调用边界实际收到的参数 |
| `toThrow(error)` | 同步抛错；要传入函数本身，而不是已经执行的结果 |

`rowsText()` 每次都创建数组。用 `toEqual` 比较其中每项的文字和顺序，用 `toHaveBeenCalledWith("oldest")` 单独检查组件传给依赖的参数。

## 三种 Mock 清理不等价

Jest 提供三个全局清理方法，名字相近，清掉的东西不同：

| 方法 | 调用记录 | Mock 实现 | 被 `spyOn` / `replaceProperty` 改过的对象属性 |
|---|---|---|---|
| `jest.clearAllMocks()` | 清空（`calls`、`instances`、`contexts`、`results`） | 保留，包括一次性返回值设置 | 不恢复 |
| `jest.resetAllMocks()` | 清空 | 换成返回 `undefined` 的空函数 | 不恢复，属性仍指向 Mock |
| `jest.restoreAllMocks()` | 见下 | 见下 | 恢复为原方法或原值 |

`restoreAllMocks` 只对 `jest.spyOn` 和 `jest.replaceProperty` 生效。独立的 `jest.fn()` 和手动赋值上去的 Mock 不会自动还原，要自己恢复。另外，之前保存在变量里的 spy 仍是 Mock 引用；对象属性恢复成原方法后，不要再通过这个变量的调用记录推断原方法是否被调用。

清理范围要和建立范围配对。`beforeAll` / `afterAll` 管整组共享的资源，`beforeEach` / `afterEach` 管每个用例的假时钟、spy (调用监视)和 DOM。上例每次新建 `jest.fn`，所以不用清除共用 Mock 的记录；在 `afterEach` 中先运行待执行的假计时器，再恢复真实时钟，RTL 则负责卸载组件。

## 覆盖率只说明代码执行过

Jest 的 `--coverage` 报告哪些行和分支执行过。执行过不等于被验证过：一个点击“最早优先”并推进时间、却不写任何断言的测试，同样能让成功分支全部算作“已覆盖”。May、April 的顺序、失败后旧行保留、Back 恢复地址，这些结论只能由对应的断言证明。覆盖率适合找出完全没有测试经过的分支，不适合当作正确性的证据。

## 测试证明了对，下一步证明够快

这组测试验证了等待和结果的内容。真实用户还会关心多久能看到反馈、多久能看到新行。下一章先分开这两个时间点，再把同一个排序动作放进 50,000 条合成记录的本地实验，隔离主线程上的计算和呈现成本。见[用户觉得慢时，怎样从指标走到证据？](performance-metrics-and-diagnosis.md)。

> [!info]- 来源
> - 测试文件发现、`testMatch` 与 `testRegex` 互斥、路径过滤（“测试文件要先被发现”）：[Jest Configuration — testMatch](https://jestjs.io/docs/configuration#testmatch-arraystring)；实际收集结果：[Jest CLI — listTests](https://jestjs.io/docs/cli#--listtests)，Jest 30.5 文档，核对于 2026-11-13。
> - 版本：[Jest](https://www.npmjs.com/package/jest) 30.5.2（发布于 2026-09-18，[release](https://github.com/jestjs/jest/releases/tag/v30.5.2)）、[jest-environment-jsdom](https://www.npmjs.com/package/jest-environment-jsdom) 30.5.2、[React Testing Library](https://www.npmjs.com/package/@testing-library/react) 16.3.3、[user-event](https://www.npmjs.com/package/@testing-library/user-event) 14.6.10、[jest-dom](https://www.npmjs.com/package/@testing-library/jest-dom) 7.0.1，npm registry，核对于 2026-11-12。
> - 等待 Promise、`done` 回调、`resolves`/`rejects`（“测试必须等到断言执行完”）：[Testing Asynchronous Code](https://jestjs.io/docs/asynchronous)。显式导入全局与测试环境配置：[Globals](https://jestjs.io/docs/api)、[Configuring Jest](https://jestjs.io/docs/configuration)。
> - 自动 JSX 运行时与 RTL 自动 cleanup 的前提：[Babel preset-react runtime](https://babeljs.io/docs/babel-preset-react#runtime)、[Jest `injectGlobals`](https://jestjs.io/docs/configuration#injectglobals-boolean)、[RTL cleanup](https://testing-library.com/docs/react-testing-library/api/#cleanup)，核对于 2026-11-12。
> - 现代与旧式假时钟、`advanceTimersByTimeAsync` 让 Promise 回调先执行、`runOnlyPendingTimers`（“假时钟”）：[Timer Mocks](https://jestjs.io/docs/timer-mocks)、[Jest Object API](https://jestjs.io/docs/jest-object)，Jest 30.5，核对于 2026-11-12。
> - 假时钟下 `user-event` 的 `advanceTimers` 选项：[user-event Options](https://testing-library.com/docs/user-event/options/)，v14.6.10；`findBy` 与 `waitFor` 的重试条件：[Async Methods](https://testing-library.com/docs/dom-testing-library/api-async/)；`act` 与自动 cleanup：[React Testing Library API](https://testing-library.com/docs/react-testing-library/api/)，核对于 2026-11-12。
> - `mock.results`、`spyOn`、`mockClear`/`mockReset`/`mockRestore` 及对应全局方法（“Mock 停在真实依赖边界”“三种 Mock 清理不等价”）：[Mock Functions](https://jestjs.io/docs/mock-function-api)、[Jest Object API](https://jestjs.io/docs/jest-object)，Jest 30.5，核对于 2026-11-26。
> - `babel-jest` 提升 `jest.mock`、ESM 静态导入与 `unstable_mockModule`、Node 24.9+ automock 边界：[Manual Mocks](https://jestjs.io/docs/manual-mocks)、[ECMAScript Modules](https://jestjs.io/docs/ecmascript-modules)，Jest 30.5，核对于 2026-11-12。
> - 断言语义（`toBe` 用 `Object.is`、`toStrictEqual` 的额外检查）：[Expect](https://jestjs.io/docs/expect)，Jest 30.5，核对于 2026-11-26。
