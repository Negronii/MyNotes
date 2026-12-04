# React 渲染慢时，先改什么？

[性能诊断章](performance-metrics-and-diagnosis.md)沿着一次慢点击找到了报表排序里重复的日期解析。这里换成另一个动作：在同一报表页打开说明面板。如果浏览器轨迹显示主要在重复计算列表组件，就要查为什么一次局部更新会带上整张列表，以及能不能缩小更新范围。

## 打开说明面板时，React 做了哪些工作？

报表页保留 May、April 两行，新增“显示说明”按钮和每行的“标为已读”按钮。假设开关 `helpOpen` 由 `ReportBoard` 持有，`ReportBoard` 同时生成说明面板和报表行，也还没有给行设置缓存。点“显示说明”会更新父组件，列表虽没换数据，父组件仍会再次生成各行，React 也会调用行组件。

React 在 render (渲染计算) 阶段调用组件函数，算出下一份界面描述，在 commit (提交) 阶段把必要的变化写进 DOM，随后由浏览器计算样式、布局和绘制。这里报表行可以重新计算，实际提交只改变说明面板和按钮文字。这两行用来推演更新范围，是否值得优化，要用目标数据录制各阶段耗时。[render、commit 和 paint 的分工](../ui-state/react-update-model.md#render、commit%20和%20paint%20是三件事)

## 先用浏览器 Performance 定位，什么时候再开 React Profiler？

先在 Chrome DevTools 的 Performance 面板录一次“显示说明”。在 Interactions 轨道找到点击的起点和下一帧，再沿 Main 轨道看这段时间主要花在哪里。下图按这个结果分流。热点在子树的 render 上时，沿左边查具体组件；否则沿右边继续查事件处理、提交或浏览器工作。两条路最后都回到同一次点击复测。

![React 工作与浏览器呈现的诊断路径](resources/react-rendering-triage.svg)

React Developer Tools (React 开发者工具)的 Profiler (性能分析器)可以显示某次提交里哪些组件参与了 render。用 `<Profiler>` 在代码里给同一子树计时时，`phase` 区分首次挂载和后续更新，`actualDuration` 是这一次的实际 render 耗时，`baseDuration` 是根据各组件最近一次 render 估算的全子树成本。两者的差距能提示有多少计算被跳过，再看实际参与的组件来找原因。

开发构建和 profiling 构建适合用 Profiler 定位，都有额外开销。普通生产构建默认不记录 `<Profiler>` 计时。最终用目标构建的浏览器轨迹复测点击到呈现的时间。

## render 不占主导时，时间去了哪里？

如果组件计算很短，留在浏览器轨迹里继续找这次点击到下一帧之间的任务。有些工作发生在组件计算之前，有些随提交执行，有些才是浏览器呈现。

- **点击处理器本身。** 处理器里的同步计算可能比 render 更重。
- **commit 与 layout Effect。** Effect 是 React 更新后运行的副作用代码。`useLayoutEffect` 及其中触发的状态更新在重绘前处理，其中测量 DOM 的操作可能让浏览器立即做布局。
- **其余 Effect。** 普通 `useEffect` 通常在绘制后运行；但由点击这类交互引起时，React 也可能在绘制前运行它。
- **浏览器的样式、布局和绘制。** 阶段边界见[用户觉得慢时，怎样从指标走到证据？](performance-metrics-and-diagnosis.md)，读写几何值引起的同步布局见[DOM 改动后浏览器重做了什么，读几何值为什么会卡住脚本？](../browser/rendering-pipeline-and-forced-layout.md)。

React Profiler 能找到慢组件。要判断同一次点击中，commit 后的时间究竟花在浏览器布局还是 Effect 上，可以用 React Performance tracks (React 性能轨道)，把 render、commit 和 Effect 与浏览器工作放在同一条时间线上。这些轨道只在开发或启用性能分析的构建中出现，也有额外开销。要测生产构建的实际交互延迟，用浏览器轨迹即可。

## 第一选择：把状态移进用它的组件

如果 Profiler 显示每一行随 `ReportBoard` 重跑，先查哪些组件真的需要知道面板开没开。只有 `HelpPanel` 自己使用开关时，就把按钮、面板和 `open` 状态放到同一个组件。`ReportBoard` 仍负责摆放 `<HelpPanel />` 和列表，这次点击的更新从面板开始。

~~~jsx
import { useState } from "react";

function HelpPanel() {
  const [open, setOpen] = useState(false);
  return (
    <section>
      <button type="button" onClick={() => setOpen(value => !value)}>
        {open ? "隐藏说明" : "显示说明"}
      </button>
      {open && <p>说明面板</p>}
    </section>
  );
}
~~~

只有这个开关变化时，列表这棵兄弟子树无需重新计算。一份状态什么时候该上提、什么时候能下移，见[一份界面状态该由谁持有？](../ui-state/state-ownership-and-composition.md)。

## useMemo、useCallback 和 memo 各管哪一段？

如果 `ReportBoard` 也要根据面板开关调整整个报表区的布局，`helpOpen` 就有理由留在父组件。此时可以照常重算两行；若目标数据里筛选和行组件的重复工作已经占主导，再按依赖比较结果。下面省略布局细节，只跟踪打开说明、修改搜索词和标为已读怎样影响筛选和行的输入。

起点仍是先前的两行数据，每行新增一个 `reviewed` 表示是否已读。`query` 是空搜索词，`helpOpen` 初始为 `false`。

| `id` | `label` | `reviewed` |
|---|---|---|
| `r-104` | `May report` | `false` |
| `r-103` | `April report` | `false` |

从父组件的数据流看，`reports` 和 `query` 决定筛选结果，结果中的每个 `report` 和点击回调一起传给行组件。三种 API 分别接在这条路径上。

- **`useMemo` 复用筛选结果。** 首次 render 照常筛选。缓存仍在且 `reports`、`query` 按 `Object.is` 比较相同时，返回上次的 `visible`。
- **`useCallback` 复用函数引用。** 缓存可用且依赖不变时返回原来的回调。这里依赖可以为空，是因为 `setReports` 会把当时的状态作为 `current` 交给更新函数，回调无需从创建自己的那一轮 render 捕获 `reports`。
- **`memo` 让 React 可以跳过行组件。** 它默认逐个用 `Object.is` 比较 prop (属性)。父组件重新 render 时，只要 `report` 和 `onToggle` 都与上次相同，且行没有自身更新，通常就可以跳过行函数。

> [!example]- 带手工缓存的 ReportBoard
> ~~~jsx
> import { memo, useCallback, useMemo, useState } from "react";
>
> function filterReports(reports, query) {
>   const normalizedQuery = query.toLowerCase();
>   return reports.filter(report =>
>     report.label.toLowerCase().includes(normalizedQuery)
>   );
> }
>
> function replaceReviewed(reports, id) {
>   return reports.map(report =>
>     report.id === id
>       ? { ...report, reviewed: !report.reviewed }
>       : report
>   );
> }
>
> function ReportBoard({ initialReports }) {
>   const [reports, setReports] = useState(initialReports);
>   const [query, setQuery] = useState("");
>   const [helpOpen, setHelpOpen] = useState(false);
>
>   const visible = useMemo(
>     () => filterReports(reports, query),
>     [reports, query]
>   );
>   const toggleReviewed = useCallback((id) => {
>     setReports(current => replaceReviewed(current, id));
>   }, []);
>
>   return (
>     <>
>       <input
>         aria-label="筛选报表"
>         value={query}
>         onChange={event => setQuery(event.target.value)}
>       />
>       <button type="button" onClick={() => setHelpOpen(open => !open)}>
>         {helpOpen ? "隐藏说明" : "显示说明"}
>       </button>
>       {helpOpen && <p>说明面板</p>}
>       <ol id="reports">
>         {visible.map(report => (
>           <ReportRow
>             key={report.id}
>             report={report}
>             onToggle={toggleReviewed}
>           />
>         ))}
>       </ol>
>     </>
>   );
> }
>
> const ReportRow = memo(function ReportRow({ report, onToggle }) {
>   return (
>     <li>
>       {report.label}
>       <button type="button" onClick={() => onToggle(report.id)}>
>         {report.reviewed ? "已读" : "标为已读"}
>       </button>
>     </li>
>   );
> });
> ~~~

先看初次显示，再以初次显示完成时为共同起点，分别独立重放后面三次操作。

| 操作 | 状态与引用怎样变化 | 行组件会怎样 |
|---|---|---|
| 初次显示 | 执行筛选，创建 `visible`；第一次创建 `toggleReviewed` | 两行首次 render |
| 打开说明面板 | 只改 `helpOpen`；缓存仍在时，`useMemo` 返回原 `visible`，`useCallback` 返回原函数 | `ReportBoard` 和 `visible.map` 仍执行；两行 props 不变，被 `memo` 跳过 |
| 输入 `apr` | `query` 变了，筛选重新扫描全部 `reports`，`visible` 只剩 April | May 行离开树；April 的对象和回调没变，被跳过 |
| 把 May 标为已读 | 不可变更新生成新 `reports` 数组和新 May 对象；April 对象保持原引用 | 筛选重算；May 行 props 变了，重新 render；April 仍被跳过 |

作为对照，不加任何缓存时打开说明面板，`ReportBoard`、筛选和两行函数都会重新执行，但行的 DOM 不必改变。

几条容易误判的边界：

- **稳定的 prop 是跳过计算的条件。** 普通行组件仍会随父组件 render。用 `memo` 包住行后，React 才能在父组件重新 render 时借助 prop 比较跳过该行。
- **行自己也能发起更新。** 自己的 state 或读取的 Context (上下文)变化时，即使父组件传入的 props 相同，这一行仍会 render。
- **行接收的是单个 `report` 对象，不是 `visible` 数组。** 即使 `useMemo` 的缓存被丢弃、重新生成了数组，只要数组里的行对象引用没变，行的 props 仍然相同。
- **`useMemo` 不能让一次新的全量筛选变成常数时间。** 筛选词变了，每条记录仍要检查一遍。
- **`key` 不是跳过 render 的工具。** 稳定的 `key` 让 React 在排序、插入、删除中认出同一行，保留它的状态；排序后 props 不变的 memo 行可以跳过函数，但 React 仍要协调并移动 DOM 节点。key 与状态身份见[React 怎样把一次用户操作变成界面更新？](../ui-state/react-update-model.md)。

## 为什么这些比较都依赖不可变更新？

当比较对象或数组时，`Object.is` 只检查是不是同一个引用。点 May 的“标为已读”，`replaceReviewed` 返回新数组，使 `useMemo` 重跑筛选；新数组中的 May 是新对象，使 `memo` 看见这一行的 prop 变化，April 沿用原对象，仍可跳过。只复制数组、原地改 May 的 `reviewed`，行组件收到的仍是旧对象引用；把两行都复制，又会使未变的 April 一起重跑。浅复制会保留哪些引用，见[复制一个对象到底复制了什么？](../javascript/copying-and-object-graphs.md)。

`reviewed` 在这里只是本地状态。真实写入服务端还要处理请求身份、确认和失败，见[服务端数据怎样缓存、刷新和乐观更新，迟到的响应又归谁？](../ui-state/server-state-and-optimistic-updates.md)。

> [!info]- 面板的生命周期和额外 DOM
> CSS 隐藏会把面板组件留在 React 树中，保留 state 和 Effect。条件移除会卸载组件并执行 cleanup (清理)，再次显示时创建新实例，适合需要重置内部状态的情形。仅为返回多个元素而需要包一层时，Fragment (片段)可省掉纯包装的 DOM 节点，收益仍以测量为准。

## 实例：React Compiler 怎样改变手工 memo 的默认做法？

按上例推演，手工使用 `useMemo`、`useCallback` 和 `memo`，打开说明时能跳过一次筛选和两次行函数调用。若改在循环里为每行临时创建 `onToggle`，回调每轮都是新引用，两行又都会渲染。类似边界越多，需要维护的依赖和 props 就越多。

React Compiler (React 编译器) v1.0 可以在构建时分析组件与 Hook，为可复用的子树和计算加入缓存，减少手写这些依赖的地方。组件仍要遵守 React 的纯度与 Hook 规则。上面的手工版本给出了可比较的更新范围，接入 Compiler 后要在实际编译了这个组件的产物上复测。

它有几条边界：

- **装了不等于生效。** 先确认项目已接入、构建覆盖了这个文件，再用 Profiler 看结果；只看到插件或版本号不够。
- **只优化组件和 Hook。** 它不会把任意工具函数变成跨组件共享的缓存。同一个昂贵纯函数在多个独立组件里分别调用，不会自然共用一次结果；需要共享缓存时，按实际调用和数据所有权另行设计。
- **手工 API 留给剩下的情况。** 未启用 Compiler、某模块未被覆盖，或 Profiler 显示一个稳定边界仍反复做昂贵工作时，才手写。确有意图的手工 memo 可以保留，但不要只为“更安全”再叠一层。

> [!warning] 依赖缓存的代码仍要行为正确
> React 在特定情况下会丢弃 `useMemo`、`useCallback` 的缓存，例如初次挂载期间发生 Suspense。需要在组件实例中保存的值用 state 或 ref。自定义 `memo` 比较若忽略变化的函数 prop，子组件可能继续使用旧回调，读到回调创建时捕获的旧值。默认比较适合上面的报表行。

## 优化留不留，由什么决定？

按同一交互复测，从点击到界面呈现，并沿 Performance 轨迹比较原先占时的阶段：

- 拆分状态或加入 `memo` 后，确认可见界面仍正确，且目标 render 成本或点击到呈现的时间稳定、可重复地改善。
- 启用 Compiler 后，比较编译前后的同一操作。Compiler 是否覆盖只解释优化从哪来，不单独决定缓存去留。
- 没有可重复的收益，或维护成本超过收益，就移除手工缓存再复测。已有的手工缓存可能影响 Compiler 的编译结果，移除后要重新验证界面行为和性能，不能仅凭启用了 Compiler 就批量删除。

## 成本随挂载行数增长时，下一步是什么？

缩小状态范围后，“显示说明”已经可以绕开列表。如果真正要更新列表时，React 创建行或者浏览器布局仍随同时挂载的行数变慢，就要改变一次呈现多少行。下一章承接这个测量结果，比较少取一些数据与只挂载视口附近的行分别能省什么。见[长列表的成本在哪里，分页和虚拟化各省掉什么？](long-lists-pagination-and-virtualization.md)。

> [!info]- 来源（React 19.3；React Compiler v1.0；核对于 2026-11-12）
> - **版本：** [React Versions](https://react.dev/versions)、[React 19.3 发布](https://react.dev/blog/2026/09/09/react-19-3)（npm `v19.3.0`，2026-09-09）。
> - **render 与 commit、render 不必导致 DOM 变化：** [Render and Commit](https://react.dev/learn/render-and-commit)。
> - **Interactions 与 Main 轨道：** [Chrome DevTools Performance features reference](https://developer.chrome.com/docs/devtools/performance/reference#view-interactions)。
> - **React Performance tracks 的 Update、Render、Commit（含 layout Effects）与剩余 Effects；仅开发/profiling 构建：** [React Performance tracks](https://react.dev/reference/dev-tools/react-performance-tracks#renders)。**`useLayoutEffect` 在重绘前执行：** [useLayoutEffect](https://react.dev/reference/react/useLayoutEffect)。**交互引起的 Effect 可能在绘制前运行：** [useEffect](https://react.dev/reference/react/useEffect)。
> - **Profiler 面板：** [React Developer Tools](https://react.dev/learn/react-developer-tools)；**`<Profiler>` 回调、`actualDuration`、`baseDuration` 与生产 profiling 开销：** [Profiler](https://react.dev/reference/react/Profiler)。
> - **`memo` 用 `Object.is` 比较 props、自身 state 或 Context 变化仍会 render：** [memo](https://react.dev/reference/react/memo)；**`useMemo` 依赖比较与缓存可被丢弃（如初次挂载时 Suspense）：** [useMemo](https://react.dev/reference/react/useMemo)；**`useCallback` 只返回稳定引用：** [useCallback](https://react.dev/reference/react/useCallback)。
> - **条件移除重置 state、卸载时 cleanup、Fragment 不加包装 DOM：** [Preserving and Resetting State](https://react.dev/learn/preserving-and-resetting-state)、[useEffect](https://react.dev/reference/react/useEffect)、[Fragment](https://react.dev/reference/react/Fragment)。
> - **React Compiler 可选、稳定、作用于组件与 Hook，不共享任意函数缓存，先 profile 后加复杂度：** [React Compiler Introduction](https://react.dev/learn/react-compiler/introduction)，v1.0，2025-10-07。
> - 构建期数据流分析、React 规则检查与具体应用的性能结果（“React Compiler”）见 [React Compiler v1.0](https://react.dev/blog/2025/10/07/react-compiler-1#how-does-react-compiler-work)，2025-10-07。按目录或组件逐步启用见 [Incremental Adoption](https://react.dev/learn/react-compiler/incremental-adoption)。
