# 一份界面状态该由谁持有？

重排时，May 的草稿能跟着行移动。若用户离开后再回来，或者两处修改同一份选择，组件 key 还能解决多少？本章从完整报表页的行为反推每份状态的所有者，再看 React 怎样把同一份值交给多个组件。

**案例。** 报表 42 已有排序控件和 May、April 两行。现在管理员可以勾选多行、打开编辑抽屉，并在舒适与紧凑两种行距间切换。用一组 ID 表示选择，用 editing session (编辑会话) 表示从打开抽屉到保存或放弃的这次尝试，后文用 `density` 表示行距。代码按 React 19.3 核对，数据为合成示例。

## 所有权表：每份状态只有一个所有者

所有者负责决定某个值应该是什么，以及何时更新或恢复它。判断的是**哪一种值**。服务端决定已保存的报表内容，查询缓存管理客户端上次确认的那份副本，编辑器持有用户尚未保存的输入。它们回答三个不同问题，可以同时存在。

| 所有者 | 管什么 | 报表页里的例子 | 刷新、Back、分享时 | 什么时候选它 |
| --- | --- | --- | --- | --- |
| URL 与路由 | 决定“看哪一页、按什么条件看”的可序列化参数 | `sort`、筛选 `status`、页码 `page`；`#summary` 供浏览器定位 | 复制地址、刷新、前进后退都能恢复读取条件 | 用户希望通过链接重现的视图 |
| 服务端 | 已保存的数据与版本 | 报表 42 的详情和该版本的 ETag (实体标签) | 以服务端已确认的写入为准，每次读写由服务端授权 | 业务数据的权威来源 |
| 查询缓存 | 服务端数据在客户端的副本，按查询键区分 | 当前排序和页码对应的行、按 ID 读取的详情 | 内存缓存随文档重载消失，文档内按新鲜度复用或重取 | 需要在客户端复用服务端读取结果 |
| 全局 store | 纯客户端、被多个相距较远的组件读写、需要统一可追踪更新的状态 | 已选行 ID，供表格和批量工具栏共享 | 默认只活在本次运行；Back 不会自动改它；刷新后是否恢复取决于是否另做持久化 | 状态提升到共同祖先会穿过太多层，或需要统一的更新日志和中间件 |
| 编辑会话 | 一次编辑尝试的基线、草稿和提交状态 | 抽屉打开时的详情基线、匹配的 ETag、当前草稿、校验和提交状态 | 关闭抽屉、切换记录或账户时整体作废；列表刷新不重置草稿 | 用户正在改一份服务端数据、提交前不能让外部变化覆盖输入 |
| 组件 | 只影响一个组件或一小块子树的展示状态 | 弹层是否打开、输入框的即时文本、报表区域的行距偏好 | 组件卸载即消失 | 只有它自己或它的子树用 |

判断时依次问：

1. **它是不是服务端数据？** 是，真相在服务端，客户端只用查询缓存保存副本。不要再把同一批行复制进 Redux 或 Context，否则两份副本各自更新，迟早不一致。
2. **它定义了链接所指向的视图吗？** 排序、筛选和页码进 URL，刷新、分享和 Back 才能恢复条件。只想让同一浏览器记住行距时，可以单独持久化这项偏好。[浏览器能把状态存在哪里？](./browser-storage-and-cross-context-messaging.md)
3. **它是不是一次编辑尝试的一部分？** 是，放进编辑会话。草稿和服务端已确认的数据是两份状态：表格后台刷新可以换掉列表行，但不能改写用户正在输入的字段。
4. **剩下的纯客户端状态有几个使用者？** 一个组件用就留在组件里；相邻几个组件共用就提升到最近的共同父组件；页面上多处相距较远的部分都要读写，或需要统一、可追踪的更新，再考虑全局 store。

同一种客户端副本也只需一个写入入口。若查询缓存管理报表行，表格和详情就都需要按各自的查询键读，避免再复制进 store 或 Context。[查询键怎样标识结果](./server-state-and-optimistic-updates.md#查询键就是结果的身份)

两个容易混淆的边界：

- **已选 ID 要记住它属于哪个范围。** 本例允许跨页、跨排序操作同一批 ID，约定切换账户或筛选时清除。改筛选的入口也包括 Back，因而要根据已提交的范围检查。[选择怎样跨页保留，又在何时作废](./editing-sessions-and-conditional-writes.md#选择怎样跨页保留，又在何时作废)
- **客户端持有的任何状态都不授予权限。** 勾选、URL 和缓存里的 ID 只表示用户的意图，服务端每次读写仍按当前身份授权。

本章剩下的部分讲表中最后一行：状态留在 React 组件里时，怎样放在合适的层、怎样交给需要它的组件。

## 状态提升：放在共同使用者之上的最近一层

先沿用 React 入门章的页内排序原型，用它演示状态如何在树里移动。工具栏和列表若各存一份 `sort`，按钮可能显示 oldest，行仍是 May 在前。把 `sort` 提到最近的共同父组件 `ReportsPage`，两处就用了同一轮的值。图中的向下箭头是父层给的 props，向上的箭头是点击时调用的回调。

~~~mermaid
flowchart TD
    P["ReportsPage<br/>持有 sort<br/>派生有序 rows"] -->|"排序与回调"| T["ReportToolbar<br/>显示选中按钮"]
    P -->|"有序报表"| L["ReportList<br/>按顺序显示行"]
    T -->|"请求换序"| P
~~~

数据向下，意图向上。工具栏不直接改列表，它接收 `sort` 和 `onSortChange`（就是父组件的 `setSort`），点击“最早优先”时调用回调。父组件下一轮 render 从 `oldest` 派生出 April、May，commit 后工具栏和列表一起更新。`ReportList` 只显示收到的有序数组，用报表 ID 作 `key`。

状态提得比需要的更高，只会让更新路径和职责变宽，不会带来性能好处。两个组件没有共享的状态，就不要上移。

> [!example]- 完整示例：排序状态、工具栏与列表
>
> ~~~tsx
> import { useState } from "react";
>
> type SortOrder = "recent" | "oldest";
> type Report = { id: string; period: string; periodStart: string; title: string };
>
> function sortReports(reports: Report[], sort: SortOrder): Report[] {
>   return [...reports].sort((a, b) => {
>     const order = a.periodStart.localeCompare(b.periodStart);
>     return sort === "recent" ? -order : order;
>   });
> }
>
> export function ReportsPage({ reports, initialSort }: { reports: Report[]; initialSort: SortOrder }) {
>   const [sort, setSort] = useState(initialSort);
>   const rows = sortReports(reports, sort);
>   return (
>     <main>
>       <ReportToolbar sort={sort} onSortChange={setSort} />
>       <ReportList reports={rows} />
>     </main>
>   );
> }
>
> function ReportToolbar({ sort, onSortChange }: { sort: SortOrder; onSortChange: (sort: SortOrder) => void }) {
>   return (
>     <div role="group" aria-label="报表排序">
>       <button type="button" aria-pressed={sort === "recent"} onClick={() => onSortChange("recent")}>
>         最近优先
>       </button>
>       <button type="button" aria-pressed={sort === "oldest"} onClick={() => onSortChange("oldest")}>
>         最早优先
>       </button>
>     </div>
>   );
> }
>
> function ReportList({ reports }: { reports: Report[] }) {
>   return (
>     <ol>
>       {reports.map(report => (
>         <li key={report.id}>{report.period} — {report.title}</li>
>       ))}
>     </ol>
>   );
> }
>
> const reports: Report[] = [
>   { id: "r-104", period: "May", periodStart: "2026-05-01", title: "May report" },
>   { id: "r-103", period: "April", periodStart: "2026-04-01", title: "April report" }
> ];
>
> export function ReportsDemo() {
>   return <ReportsPage reports={reports} initialSort="recent" />;
> }
> ~~~

## 初始值 prop 不会重置 state

`useState(initialSort)` 只在组件首次挂载时读取 `initialSort`。之后父组件把同一实例的 `initialSort` 从 `"recent"` 改成 `"oldest"`，按钮和列表仍停在“最近优先”、May 在前；只有调用 `setSort("oldest")` 才会排入更新。

完整报表页的要求是 Back 恢复排序。这时把 `sort` 交给 URL，路由向组件传入已提交的值，工具栏的 `onSortChange` 改为请求导航。工具栏由外层给定选中值、通过回调表达意图，这就是 controlled component (受控组件)。保留 `useState(initialSort)` 再用 Effect 抄一遍 prop，会先按旧 state render 一轮。

若 prop 只是本地草稿的起点，草稿仍由组件持有。用户明确要求撤销编辑时，可以用 setter 恢复初始值。若切换到账户或记录、整个编辑器都需要一份新状态，就用 key 重建子树。[key 决定状态属于谁](./react-update-model.md#key%20决定状态属于谁)

## Context：远距离读取同一份值

`sort` 只跨一层父子关系，用 props 传很自然。行距按钮和列表则都嵌在布局里，逐层传 props 会让布局组件接收它用不到的值。可以让 `ReportViewProvider` 持有行距 `density`，子树用 Context (上下文) 读取。

![Provider 持有行距状态，布局组件只转交 children，两个消费者读取同一个 Context](resources/report-context-ownership.svg)

图中的框表示组件包含关系。点 `DensityControl` 时，按钮调用 Provider 提供的 setter。下一轮两个消费者各自读取新行距，夹在中间的 `ReportPanel` 只负责摆放它们。

- **Context 对象不保存状态。** 持有 `density` 的是 `ReportViewProvider` 里的 `useState`；Context 只负责把 Provider 给出的值送到子树里。
- **`useContext` 读最近的 Provider。** 子树里再嵌一个同类 Provider，它下面的消费者就改读内层值。消费者上方没有 Provider 时读到 `createContext` 的默认值；本例默认值是 `null`，`useReportView` 遇到 `null` 就抛错，提醒调用方补上 Provider。
- **中间组件只转交 `children`。** `ReportsView` 把按钮和列表作为 children 交给 `ReportPanel`，`ReportPanel` 只把它们放进 `<section>`，不知道 `density` 的存在。

走一遍：初始 `density="comfortable"`，按钮显示“切换紧凑行距”，列表 `lineHeight` 为 1.8。点击调用 `setDensity("compact")`，Provider 给出新值，两个消费者都更新：按钮变成“恢复舒适行距”，列表 `lineHeight` 为 1.2。

**更新语义。** React 用 `Object.is` 比较 Provider 的新旧 `value`。本例每次 Provider render 都新建 `{ density, setDensity }` 对象，引用总在变，所以只要 Provider 重新 render（哪怕是因为别的状态变了、`density` 没变），所有消费者都会更新；把消费者包进 `memo` 也挡不住 Context 值的变化。确认这造成了可见成本后，再用 `useMemo` 稳定 `value`，或把常变和不常变的值拆进不同的 Context。

**适用面。** Context 适合主题、地区、行距这类“很多远处组件要读、很少变”的值。它只是传递通道：报表行放进 Context 并不会获得缓存、请求身份、新鲜度或取消语义，服务端数据仍归查询缓存。TypeScript 里给 Context 值建立类型边界的旧例见[归档中的 TypeScript Context 与自定义 Hook 示例](../../archive/front-end/0-1_Learning_Notes/react_typescript/typed-hooks-and-context.md)。

> [!info] 版本差异：Provider 写法
> React 19 可以直接用 `<ReportViewContext value={…}>` 作 Provider；React 18 及更早要写 `<ReportViewContext.Provider value={…}>`。

> [!example]- 完整示例：Provider、children 与两个消费者
>
> ~~~jsx
> import { createContext, useContext, useState } from "react";
>
> const ReportViewContext = createContext(null);
>
> function ReportViewProvider({ children }) {
>   const [density, setDensity] = useState("comfortable");
>   return (
>     <ReportViewContext value={{ density, setDensity }}>
>       {children}
>     </ReportViewContext>
>   );
> }
>
> function ReportPanel({ children }) {
>   return <section>{children}</section>;
> }
>
> function useReportView() {
>   const value = useContext(ReportViewContext);
>   if (value === null) {
>     throw new Error("useReportView 必须在 ReportViewProvider 内调用");
>   }
>   return value;
> }
>
> function DensityControl() {
>   const { density, setDensity } = useReportView();
>   const next = density === "compact" ? "comfortable" : "compact";
>   return (
>     <button type="button" onClick={() => setDensity(next)}>
>       {density === "compact" ? "恢复舒适行距" : "切换紧凑行距"}
>     </button>
>   );
> }
>
> function ReportRows({ reports }) {
>   const { density } = useReportView();
>   return (
>     <ol style={{ lineHeight: density === "compact" ? 1.2 : 1.8 }}>
>       {reports.map(report => <li key={report.id}>{report.title}</li>)}
>     </ol>
>   );
> }
>
> export function ReportsView({ reports }) {
>   return (
>     <ReportViewProvider>
>       <ReportPanel>
>         <DensityControl />
>         <ReportRows reports={reports} />
>       </ReportPanel>
>     </ReportViewProvider>
>   );
> }
> ~~~

## 自定义 Hook 复用行为，不共享状态

如果只有一个组件要监听窗口尺寸，直接写 Effect 就够了。筛选区和列表都要监听时，复制两份 setup 和 cleanup，改掉一处容易漏掉另一处。把这段行为抽成自定义 Hook，每个调用者仍各自获得状态和监听器：

~~~jsx
import { useEffect, useState } from "react";

export function useWindowSize() {
  const [size, setSize] = useState({ width: 0, height: 0 });

  useEffect(() => {
    function update() {
      setSize({ width: window.innerWidth, height: window.innerHeight });
    }
    window.addEventListener("resize", update);
    update();
    return () => window.removeEventListener("resize", update);
  }, []);

  return size;
}
~~~

每次调用 `useWindowSize()` 都创建自己的 `size` state 和自己的 `resize` 监听器。两个组件都调用它，在 700×900 的窗口里，它们各自从占位值 0×0 更新到 700×900；窗口变成 720×900 后，各自的监听器再更新各自的 state。输出相同只是因为都读了同一个 `window`，不是共用一份 state。卸载时每次调用都移除自己的监听器。

首次 render 返回 0×0，因为 `window` 尺寸要等 Effect 在 commit 后读取。服务端和浏览器接管 HTML 的首轮 render 都使用同一个占位值，后续再更新实际尺寸。[客户端首轮怎样和服务端 HTML 一致](./urgent-and-deferred-updates.md#hydration：客户端首轮必须和服务端%20HTML%20一致)

窗口尺寸实际由 `window` 提供，上面的两个 Hook 各维护自己的副本，要等 Effect 才有实际尺寸。要让 React 在 render 里直接读取外部值，可以用 `useSyncExternalStore`。第一个参数 `subscribe` 负责在变化时通知 React，第二个参数 `getSnapshot` 读取当前值，第三个参数给服务端和浏览器接管 HTML 时使用相同的初始值。React 在提交非阻塞更新前还会核对快照是否变化。是否共用底层监听器由 `subscribe` 决定。

~~~jsx
import { useSyncExternalStore } from "react";

function subscribe(onChange) {
  window.addEventListener("resize", onChange);
  return () => window.removeEventListener("resize", onChange);
}

export function useWindowWidth() {
  // 第三个参数给服务端渲染和 hydration 用。
  return useSyncExternalStore(subscribe, () => window.innerWidth, () => 0);
}
~~~

`getSnapshot` 在数据没变时必须返回同一个值（`Object.is` 相等）。这里返回数字没有问题；若每次都返回新建的 `{ width, height }` 对象，React 会认为快照一直在变而不断重新渲染。

## Hook 的调用规则

大多数 Hook 必须在组件或自定义 Hook 的顶层、以固定顺序调用：不能放进条件、循环或嵌套函数。React 按调用顺序把每个 Hook 和它保存的状态对应起来，顺序一变，状态就会错配。

前面几个 Hook 的调用次数在每轮 render 里都固定。读资源或提供长期 Effect 回调时，再看以下两种调用方式。

- **`use`**。每一轮都要读同一个 Context，顶层的 `useContext` 就足够。只有某个分支才读时，通常要先无条件读，或拆成独立子组件。React 19 的 `use` 允许在条件和循环里读 Context 或 Promise。调用位置仍须在组件或 Hook 里，并且不能放进 `try/catch`。读 Promise 时的等待与复用要求见[昂贵更新时，怎样让输入保持即时？](./urgent-and-deferred-updates.md)。
- **`useEffectEvent`** 仍在顶层创建。自定义 Hook 可以接收一个普通回调，用 `useEffectEvent(callback)` 包装后交给自己内部的 Effect 调用，这样能读取最新值，同时保持订阅继续运行。[长期回调怎样读到最新值](./react-update-model.md#长期回调怎样读到最新值)

> [!info] 版本：`use` 与 `useEffectEvent`
> `use` 自 React 19 提供；`useEffectEvent` 自 React 19.2 起为稳定 API。本章使用 React 19 要求的自动 JSX 转换。

## ref 与窄命令式接口

界面要随值变化时用 state。ref 持有不驱动界面的可变值，也能指向已提交的 DOM 节点。父组件只为聚焦搜索框时，可以把 ref 转发给真实 input。可一旦改成复合搜索框，外部若依赖这个节点的类型和内部结构就得跟着改。若长期只需要聚焦，便只暴露 `focus()`，把 DOM 查询和处理留给搜索组件：

~~~tsx
import { useImperativeHandle, useRef, type Ref } from "react";

type SearchHandle = { focus(): void };

function ReportSearchInput({ ref }: { ref: Ref<SearchHandle> }) {
  const inputRef = useRef<HTMLInputElement>(null);
  useImperativeHandle(ref, () => ({
    focus() {
      inputRef.current?.focus();
    }
  }), []);
  return <input ref={inputRef} aria-label="搜索报表" />;
}

export function ReportFocusControl() {
  const searchRef = useRef<SearchHandle>(null);
  return (
    <>
      <ReportSearchInput ref={searchRef} />
      <button type="button" onClick={() => searchRef.current?.focus()}>聚焦搜索</button>
    </>
  );
}
~~~

输入节点始终由 `ReportSearchInput` 自己持有，父组件只能调用 `focus()`。调用者依赖的是子组件承诺的行为，子组件以后改内部结构也不影响它。

> [!info] 版本差异：把 ref 传给函数组件
> React 18 及更早用 `forwardRef` 包装函数组件，才能接收调用方的 ref。需兼容这些版本的库仍可保留这层包装。React 19 让函数组件直接以 prop 接收 `ref`，少一层包装，原来的命令接口与节点归属照旧。

## children、render prop 与 HOC

组件可以接收调用方传入的内容，也能接收生成内容的规则。旧代码里还常见让外层组件提供数据或行为的包装：

- **children**：调用方提供内容，接收组件决定放在哪。前面的 `ReportPanel` 就是这样把按钮和列表放进 `<section>`。
- **render prop (渲染属性)** 由调用方传一个返回 JSX 的函数。例如 `ReportList` 收到 `renderRow={report => <strong>{report.title}</strong>}`，对每条报表调用一次，把结果放进对应行。
- **Higher-Order Component (高阶组件，HOC)** 是一个接收组件并返回包装组件的函数，由包装层注入数据或行为。

复用带状态的逻辑，现在通常写自定义 Hook。但旧库里的 render prop 或 HOC 若接口稳定清楚，不必只为“改成 Hook”而重写。

## 条件渲染：`{n && <X/>}` 会渲染出 0

二选一用三元表达式，条件为真才渲染用逻辑与 `&&`，能提前返回时用 `if`。`&&` 有一个常见陷阱：

~~~tsx
{/* rows 为空时渲染出 "0" */}{rows.length && <ReportList reports={rows} />}
{/* rows 为空时这个表达式得到 false */}{rows.length > 0 && <ReportList reports={rows} />}
~~~

`rows.length` 为 `0` 时，`0 && …` 的结果是数字 `0`，而 React 会把数字当文本渲染；`false`、`null`、`undefined` 才什么都不渲染。左侧写成明确的布尔表达式即可。

## 排序交给 URL 之后，路由要回答什么？

把工具栏接回完整报表页后，点击“最早优先”会提出一个新的 URL，按钮和列表则读取路由已经提交的结果。新 URL 需要的数据尚未到达时，哪一份排序控制按钮、列表和地址栏？[路由怎样把 URL 变成已提交的数据和界面？](./routing-and-loaders.md)

> [!info]- 来源
>
> - 所有权表中 URL、查询缓存、Redux store、组件本地状态的分工，已选 ID 不随 Back 改变、store 默认不持久化（“所有权表”）：整理自本仓库原 Redux 章节与管理表格章节的案例分析；Redux 何时使用：[Redux FAQ — General: When should I use Redux?](https://redux.js.org/faq/general#when-should-i-use-redux)；查询缓存保存服务端状态：[TanStack Query — Does this replace client state?](https://tanstack.com/query/latest/docs/framework/react/guides/does-this-replace-client-state)，核对 2026-11-12。
> - props 传递、children、状态提升到共同祖先（“状态提升”）：[Passing Props to a Component](https://react.dev/learn/passing-props-to-a-component)（含 Passing JSX as children）、[Sharing State Between Components](https://react.dev/learn/sharing-state-between-components)，React 19.3 文档。
> - `useState` 初始值只在首次 render 使用（“初始值 prop 不会重置 state”）：[useState — Parameters / Returns](https://react.dev/reference/react/useState#returns)；换 key 重置：[Preserving and Resetting State](https://react.dev/learn/preserving-and-resetting-state)，React 19.3 文档。
> - Context 的默认值、最近 Provider、`Object.is` 比较 value、React 19 Provider 新写法与旧 `.Provider`（“Context”）：[Passing Data Deeply with Context](https://react.dev/learn/passing-data-deeply-with-context)、[createContext](https://react.dev/reference/react/createContext)、[useContext](https://react.dev/reference/react/useContext)，React 19.3 文档。
> - 自定义 Hook 复用行为而非状态、Hook 调用规则（“自定义 Hook”“Hook 的调用规则”）：[Reusing Logic with Custom Hooks](https://react.dev/learn/reusing-logic-with-custom-hooks)、[Rules of Hooks](https://react.dev/reference/rules/rules-of-hooks)；订阅外部 store 与快照缓存要求：[useSyncExternalStore](https://react.dev/reference/react/useSyncExternalStore)，React 19.3 文档。
> - `use` 可在条件和循环中调用、不能在 `try/catch` 中：[use](https://react.dev/reference/react/use)；`useEffectEvent` 的定义与调用范围、在自定义 Hook 中使用：[useEffectEvent](https://react.dev/reference/react/useEffectEvent)（Caveats、Using Effect Events in custom Hooks）、[React 19.2](https://react.dev/blog/2025/10/01/react-19-2)；自动 JSX 转换要求：[React 19 Upgrade Guide — New JSX Transform is now required](https://react.dev/blog/2024/04/25/react-19-upgrade-guide#new-jsx-transform-is-now-required)。
> - ref 与命令式 handle，React 19 ref 作 prop、旧版 `forwardRef`（“ref 与窄命令式接口”）：[useRef](https://react.dev/reference/react/useRef)、[useImperativeHandle](https://react.dev/reference/react/useImperativeHandle)、[forwardRef](https://react.dev/reference/react/forwardRef)，React 19.3 文档。
> - render prop 与 HOC（“children、render prop 与 HOC”）：[Render Props](https://legacy.reactjs.org/docs/render-props.html)、[Higher-Order Components](https://legacy.reactjs.org/docs/higher-order-components.html)，React 旧版官方文档。
> - 逻辑与条件渲染与数字 0（“条件渲染”）：[Conditional Rendering — Logical AND operator](https://react.dev/learn/conditional-rendering#logical-and-operator)，React 19.3 文档。
> - 切换按钮的 `aria-pressed`：[WAI-ARIA APG — Button Pattern](https://www.w3.org/WAI/ARIA/apg/patterns/button/)，核对 2026-11-12。
> - 当前 React 文档版本：[Versions](https://react.dev/versions)，React 19.3，核对 2026-11-12。
