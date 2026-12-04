# 长列表的成本在哪里，分页和虚拟化各省掉什么？

上章处理了说明面板变化时，列表为什么被一起重新计算。如果用户确实要浏览大量报表，列表本身的网络、计算和挂载成本还在。先用轨迹分清这次等待由什么工作造成，再决定是分批取数据、减少计算，还是只把视口附近的行放进 DOM。

## 50,000 行都要能浏览时，成本落在哪里？

沿用[排序实验](performance-metrics-and-diagnosis.md#50,000%20行排序实验：慢在哪里，怎样修？)的 50,000 条合成记录。那次排序处理全部记录，随后只生成前 50 行的 HTML 并写入 DOM，轨迹显示主要耗时在排序。现在用户要能翻看全部报表，测量时也要看同时挂载多少行。是否需要虚拟化，由设备上的实际成本决定。

把全部记录交给页面，至少带来三类成本：

1. **传输。** 从服务端拿来多少字节。
2. **客户端计算与内存。** 为筛选、排序和转换跑多少 JavaScript，保留多少数据对象。客户端筛选 50,000 条就要检查 50,000 条：每条的判定成本近似固定时，一次扫描随记录数 `n` 线性增长，记作 `O(n)`。
3. **挂载。** React 和浏览器同时要处理多少组件、DOM 节点、样式和布局。

只看总数或月度趋势时，服务端聚合可以直接返回结果。若要查找或逐页浏览，服务端可以筛选、排序后返回当前页。若要连续滚动，仍可以按需加载后续页，再用 virtualization (虚拟化)限制已加载记录中同时进入 DOM 的行数。加载窗口决定手上有多少数据，挂载窗口决定正在呈现多少行。

同一次交互，分别看传输了多少、计算了多少和挂载了多少行。

| 同一任务录制确认的主要成本 | 优先处理方向 | 要计入的代价或边界 |
|---|---|---|
| 传输了用户尚不需要的记录 | 服务端过滤、排序、分页或按需请求；只需统计时返回聚合 | 加载、错误、重试、结束状态和排序一致性 |
| 客户端全量变换或查询占主线程 | 改算法、缩小输入；若计算仍阻塞主线程，再评估分块或 Web Worker | [让出主线程与 Worker](performance-metrics-and-diagnosis.md#算法已合理、计算仍占主线程时，还能做什么？)处理的是主线程占用，仍要计入计算和消息传递时间 |
| React 组件函数反复执行 | 先按[React 渲染慢时，先改什么？](react-rendering-optimization.md)检查状态位置和 `memo` 边界；成本主要随挂载行数增长时，再评估虚拟化 | 缓存跳过重复计算，虚拟化减少参与工作的行，两者作用不同 |
| 大量已挂载节点让样式、布局或呈现变慢 | 虚拟化当前可视窗口 | 测量、滚动、焦点、键盘、读屏、打印和页内查找都更复杂 |

如果筛选发生在选出挂载窗口之前，浏览器仍要遍历输入数组里的 50,000 条记录。未挂载的行不占这一批 DOM 节点，已经加载且仍放在数组中的数据则继续占用 JavaScript 内存。

## 跨请求分页怎样保证不重不漏？

前端在第一页收到若干报表和一个续读游标，滚到底时把游标交还服务端。这个游标能代表“从哪条报表接着读”，取决于后端的排序契约。本例 `sort=recent` 按 `createdAt` 降序，同一时刻的报表按唯一的 `report.id` 升序。若只用 `OFFSET` 跳过前面若干行，新报表插到列表头就会挤动行号，刚看过的末行可能在下一页再出现。keyset pagination (键集分页)用上一页的末行排序键 `(createdAt, id)` 标记续读边界。原理和排序键的条件见[集合的键集分页与快照](../../engineering-foundations/data/keyset-pagination-and-snapshots.md)。

前端续读时用原筛选、原排序，原样传回服务端给的游标。点“最早优先”后要从第一页开始，已有游标仍指向 `recent` 的续读边界。持续匹配筛选且排序键稳定的行可以沿游标读一遍。若要求所有页都对应同一时刻的集合，需要服务端额外提供快照或版本边界。前端怎样判定可以继续请求，见[集合 API 的分页契约](../../engineering-foundations/data/keyset-pagination-and-snapshots.md#集合%20API%20的分页契约)。

## 固定行高时，怎样从滚动位置算出挂载窗口？

单页行数少时，逐行渲染在原生表格里，页内查找和焦点都照常工作。要在同一个列表连续浏览 50,000 条记录，即使视口只看得见十几条，全量渲染也要创建 50,000 行。

如果只把可见的十几行填进普通列表，滚动条的高度也只剩十几行，就无法滚到后面的记录。虚拟化保留一块完整高度的占位区，再把当前一小段实际的行摆到它们在整条列表里的位置。行下标从 0 开始，`[start, end)` 包含 `start`，到 `end` 就停止。本例每行步长 40px（含行间距），视口高 480px，另在上下各留 4 行 overscan (预渲染缓冲)，让临近的行在刚开始滚动时就有内容可显示。

`scrollTop` 表示视口顶端距列表开头多远。令 `scrollTop = 4000px`，先求视口覆盖的区间，再向两侧扩一小段作为挂载区间。

- 第一个可见行是 `4000 / 40 = 100`。视口底部在 `4000 + 480 = 4480px`，恰好碰到第 112 行的起点，所以可见区间是 `[100, 112)`，共 12 行。
- 加上前后各 4 行缓冲，挂载区间 `[96, 116)`，共 20 行。
- 第 96 行应放在列表坐标 `offsetY = 96 × 40 = 3840px`。它比视口顶端高 `4000 − 3840 = 160px`，属于上方的缓冲区。
- 整条列表的占位高度 `50,000 × 40 = 2,000,000px`，让滚动条仍代表完整列表。

![固定行高时完整占位区与局部挂载窗口的关系](resources/rendering-window-ranges.svg)

左边是给滚动条保留的完整占位区，右边放大实际挂载的 20 行。只有绿色的 12 行落在视口中，上下浅色行是缓冲。占位区在图上未按完整高度缩放。

视口边缘不总落在行的边界上。比如再向下滚 10px 到 `4010px`，顶部仍看得见第 100 行的一部分，视口底端 `4490px` 则进入第 112 行。所以首行对 `4010 / 40` 向下取整，右边界对 `4490 / 40` 向上取整，得到 `[100, 113)`。下面的函数还把滚动位置和区间夹在列表范围内。调用前先取得正的有限行高和视口高度，总行数、缓冲行数用非负整数，滚动位置用有限数。这里给合成记录一次性分配 `id`，之后滚动只会改变数组中取出的区间。

~~~javascript
const items = Array.from({ length: 50_000 }, (_, id) => ({ id }));

function getWindow(totalRows, scrollTop, viewportHeight, rowHeight, overscan = 4) {
  const totalHeight = totalRows * rowHeight;
  const maxScrollTop = Math.max(0, totalHeight - viewportHeight);
  const offset = Math.min(Math.max(scrollTop, 0), maxScrollTop);
  const firstVisible = Math.floor(offset / rowHeight);
  const start = Math.max(0, firstVisible - overscan);
  const end = Math.min(
    totalRows,
    Math.ceil((offset + viewportHeight) / rowHeight) + overscan
  );
  return { start, end, offsetY: start * rowHeight, totalHeight };
}

const range = getWindow(items.length, 4_000, 480, 40);
// { start: 96, end: 116, offsetY: 3840, totalHeight: 2000000 }
const mountedItems = items.slice(range.start, range.end);
~~~

组件取 `items.slice(start, end)` 作为要渲染的数据，把这些行放进从 `range.offsetY` 开始定位的容器。占位区高度仍是 `range.totalHeight`。靠近两端时，`start` 最小是 0，`end` 最大是 `totalRows`；列表比视口短时，最大滚动位置就是 0。实际页面要测量滚动容器的高度。

滚动容器的 `scroll` 事件更新 `scrollTop` 后，组件重新计算窗口并重绘，挂载和卸载在这时发生：

| `scrollTop` | 可见区间 | 挂载区间 | `offsetY` | 与上次相比 |
|---:|---|---|---:|---|
| 4000px | `[100, 112)` | `[96, 116)` | 3840px | 初始窗口，挂载 20 行 |
| 4040px | `[101, 113)` | `[97, 117)` | 3880px | 卸载第 96 行，挂载第 116 行；第 97–115 行留着 |

窗口滚动只改变“挂载哪些下标”，不改变 `items` 本身。虚拟化也可以与分页或增量请求组合，但请求下一页、维护 API 游标和处理失败，是另一条独立的数据加载流程。

## 行被卸载后，它的状态和身份怎样保住？

上表里第 96 行滚出窗口就被卸载，它的组件局部 state 随之结束。这带来三条要求：

- **key 用业务 ID。** 从 `[96, 116)` 滚到 `[97, 117)` 后，窗口第一个位置就换了报表。若按窗口内的位置设 key，React 可能把原来第 96 行的状态交给第 97 行。用固定的 `report.id` 可以让留在树里的行保住身份。见[React 怎样把一次用户操作变成界面更新？](../ui-state/react-update-model.md)。
- **跨窗口保留的状态放在行组件之外。** `key` 能对应仍挂载的实例，卸载的第 96 行却已经没有局部状态了。要保住选中状态或编辑草稿，把它按报表 ID 存在不随窗口卸载的位置，重新挂载行时再取回。
- **用 ID 恢复阅读位置。** 保存第一条可见报表的 ID 和滚到该行内部多少像素。回来时只要它还在当前结果里，就可以找到这行的新位置，再加上行内偏移。

## 行高不固定时，窗口怎样跟上实际尺寸？

定高时，第 `i` 行的起点是 `i × 40px`。如果标题换行造成有些行更高，就得加总第 `i` 行之前的行高。没挂载的行先用估计值，挂载后再用实测值替换。一次修正会改变后续行的起点，也会改变占位区总高度。

沿用 `scrollTop = 4000px` 的算例。只修正视口上方缓冲区里的第 96 行，并选第 100 行的行顶作锚点。行顶的视口坐标等于它在内容里的坐标减去 `scrollTop`。下图比较测量后保持原滚动位置和采用 scroll anchoring (滚动锚定)时，锚点各落在视口的哪里。

![第 96 行增高 12px，使第 100 行的内容坐标变为 4012px；把 scrollTop 也补偿到 4012px 可让第 100 行留在视口顶端](resources/virtual-list-variable-row-anchor.svg)

所以动态尺寸的虚拟器要有三样东西：初始估计、实际测量和滚动锚定策略。要在目标浏览器里检查展开行、异步内容和视口尺寸变化。

> [!info]- 实例：TanStack Virtual v3（核对官方 latest 文档，2026-11-12）
> `estimateSize` 提供初始估计，`measureElement` 取得挂载行的实际尺寸，`getTotalSize` 给出占位总高度，`overscan` 设缓冲行数，`getItemKey` 指定行身份。视口上方的行实测尺寸与估计不同时，实例属性 `shouldAdjustScrollPositionOnItemSizeChange` 控制是否校正滚动位置；默认只在没有反向滚动时校正。文档地址是 `/latest`，具体行为按项目安装的版本核对。

> [!info]- 实例：ahooks `useVirtualList`（v3.11.0）
> v3.11.0 返回 `[visibleRows, scrollTo]`，每项带 `data` 和源数组里的 `index`；用 `containerTarget`、`wrapperTarget` 指定滚动容器和内层包装。`itemHeight` 可以是固定数值，也可以由调用方按行计算，给出的值须与实际布局相符。源数组每次 render 都换引用时，可见范围的 Effect 会重跑并写入新 state，带来额外 render；数据没变时可以沿用它的引用。
>
> 归档的 ahooks v2.6 返回对象 `{ list, containerProps, wrapperProps, scrollTo }`；它的 `itemHeight` 函数按源索引给出高度，没有单独的 `estimateSize` 参数。不要混用两个版本的写法。

## 虚拟化让键盘和读屏用户付出什么代价？

第 96 行卸载时，它的节点也从 DOM 消失。如果该行里有正在操作的按钮，就要处理焦点；如果读屏用户在浏览，还要让当前位置能对应到完整列表。

**焦点会丢。** 键盘焦点落在某行的按钮上，下一次滚动把该行卸载，焦点就没了。交互列表要按报表 ID 跟踪活动项，保证它一直挂载，或在卸载前按控件模式转移、稍后恢复焦点。对用方向键导航的虚拟 `grid` (网格)，目标单元格在窗口外时，先算出目标行的 ID 或索引、滚动到包含它的窗口，等目标行挂载后再把焦点移过去。

**角色不能随手加。** 数据看起来像列表，不等于该用 `role="listbox"`。listbox 是用来选择选项的复合控件，不适合在每个选项里放按钮、复选框这类独立控件；listbox、grid 这些复合控件还各自要求一套方向键和焦点行为。

**先考虑不虚拟化。** 只需展示和浏览报表时，带正确表头的原生 `<table>` 加服务端分页通常更容易用；表格结构见[页面结构怎样让所有人都能读懂和操作？](../html-css/semantic-structure-and-accessibility.md)。单页表格只呈现当前页，要搜索或打印全量结果，还需要应用级的搜索或导出。只有当测量确认挂载行数带来主要成本、且用户需求能接受只挂载部分节点时，才承担虚拟表格的复杂度。

**用 ARIA 报告完整位置。** 只渲染集合的一部分时，WAI-ARIA 让当前挂载的每一项声明自己在完整集合里的位置：

- `table`、`grid`、`treegrid` 用 `aria-rowcount` 和 `aria-rowindex`。行位置相对完整表格从 1 开始，`aria-rowcount` 包含表头行；总行数未知时写 `aria-rowcount="-1"`。
- 适用的 `listitem`、`treeitem` 用 `aria-setsize` 和 `aria-posinset`，位置也从 1 开始；总数未知时 `aria-setsize="-1"`。

> [!example] 50,000 行表格的 ARIA 位置
> 假设把同一窗口用在有一行表头的表格上，窗口区间只数数据行。50,000 条数据加一行表头，完整表格写 `aria-rowcount="50001"`。表头是 `aria-rowindex="1"`，下标为 `i` 的数据行填 `i + 2`。所以 `[96, 116)` 挂载的数据，第一条（下标 96）写 `aria-rowindex="98"`，最后一条（下标 115）写 `aria-rowindex="117"`。每一条当前挂载的行都需要报告自己在完整表格里的位置。

这些属性只描述位置和总数，不会把未挂载的行放回 DOM，也补不上错误的角色、缺失的表头或不完整的键盘模型。最终要在目标浏览器和屏幕阅读器里验证读序、焦点、滚动、加载、空结果和总数未知时的表达。

## 决定虚拟化之后，怎样证明它值得？

用同一设备、数据、加载状态和滚动动作比较两版，分别记录当前挂载的行数、React 计算和浏览器呈现的时间。原先若主要慢在几千行同时挂载，应该看见参与工作的行减少，并且滚动更及时。若仍慢在选窗口之前的全量筛选，就回到轨迹处理那段计算。测量之外还要走一遍滚动、键盘导航和读屏，确认用户仍能继续浏览。复测的口径见[性能诊断章](performance-metrics-and-diagnosis.md#怎样复测，才能分别回答“修好了吗”和“用户受益了吗”？)。

回到报表页的一次改动：构建后测要上线的那组文件，切换入口时用旧标签页检查异步脚本仍可用。用户反馈慢时，先录下实际出问题的动作，再按占时的阶段改代码。优化后的版本也走同样的构建、测试和发布流程，现场复查时按版本比较用户体验。

> [!info]- 来源（核对于 2026-11-12）
> - **三类成本、固定行高公式与窗口数值：** 本章基于合成状态的推演，数值已按公式复算；50,000 行不是库或浏览器规定的阈值。render 与 commit 边界：[React Render and Commit](https://react.dev/learn/render-and-commit)，React 19.3。
> - **分页需唯一排序、`OFFSET` 先跳过前序行：** [PostgreSQL 18, Sorting Rows (`ORDER BY`)](https://www.postgresql.org/docs/18/queries-order.html)（后续排序项在前项相等时决定顺序）；[`LIMIT` and `OFFSET`](https://www.postgresql.org/docs/18/queries-limit.html)（分页查询要用能约束到唯一顺序的 `ORDER BY`）。插入或删除导致页边界移动是基于该规则的跨请求推演，不是 PostgreSQL 特有的承诺。
> - **Worker 结构化复制与 transfer：** [WHATWG HTML, Web Workers](https://html.spec.whatwg.org/multipage/workers.html)、[Safe passing of structured data](https://html.spec.whatwg.org/multipage/structured-data.html#structured-cloning)。
> - **TanStack Virtual 实例：** [Virtualizer API](https://tanstack.com/virtual/latest/docs/api/virtualizer)，v3 latest 文档：`count`、`estimateSize`、`overscan`、`getItemKey`、`measureElement`、`getTotalSize`、`shouldAdjustScrollPositionOnItemSizeChange`（实例属性，默认未反向滚动时校正）。
> - **ahooks `useVirtualList` 实例：** [useVirtualList 文档](https://ahooks.js.org/hooks/use-virtual-list/)、[v3.11.0 实现](https://github.com/alibaba/hooks/blob/v3.11.0/packages/hooks/src/useVirtualList/index.ts)；v2.6.0 结果形状：[v2.6.0 源码](https://github.com/alibaba/hooks/blob/v2.6.0/packages/hooks/src/useVirtualList/index.ts)。
> - **`aria-rowcount` 含表头、每个挂载行（含表头）用 `aria-rowindex` 标 1 起位置、未知为 -1：** [WAI-ARIA 1.2, `aria-rowindex`/`aria-rowcount`](https://www.w3.org/TR/wai-aria-1.2/#aria-rowindex)，W3C Recommendation，2023-06-06；[APG Grid and Table Properties](https://www.w3.org/WAI/ARIA/apg/practices/grid-and-table-properties/#using-aria-rowcount-and-aria-rowindex)。
> - **`aria-setsize`/`aria-posinset`：** [WAI-ARIA 1.2, `aria-setsize`](https://www.w3.org/TR/wai-aria-1.2/#aria-setsize)、[`aria-posinset`](https://www.w3.org/TR/wai-aria-1.2/#aria-posinset)。
> - **grid 需作者管理内部焦点：** [APG Grid Pattern](https://www.w3.org/WAI/ARIA/apg/patterns/grid/)；**listbox 用于选择、不支持选项内的链接、按钮或复选框：** [APG Listbox Pattern](https://www.w3.org/WAI/ARIA/apg/patterns/listbox/)。
