# 虚拟 DOM 到底声明了什么，框架该怎样选？

上章用 React 把 May 和 April 对应到换序后的列表。本章让三种框架处理同一份新数组，看看它们各自何时计算 DOM 改动，以及 May 的草稿怎样留在原来的行上。再用这次换序划定测量范围，判断换框架能改变报表页的哪一段工作。

**案例。** 初始的 `/reports/42?sort=recent#summary` 显示 May、April。上章在组件里自行排序，这次固定输入，让框架都从路由已经交付的 `[April, May]` 开始。接下来比较的耗时起点是数组到达列表组件的时刻。React 按 19.3、Vue 按 Vue 3 官方指南、Svelte 按 Svelte 5 文档核对（2026-11-13）。

## 界面描述不是 DOM 的副本

只有两条静态记录时，直接按 ID 找节点、按新顺序移动它们就够了，见[移动已有节点](../browser/dom-queries-and-updates.md#移动已有节点：把报表重排成%20April、May)。当排序同时改变按钮状态、提示和列表，手写代码要在每条更新路径里分别保持这些 DOM 状态一致。框架让组件从当前状态描述这些结果，节点创建、复用和移动由框架负责。组件和渲染器自身也要运行。

virtual DOM (虚拟 DOM) 是在应用状态和真实节点之间保留一份元素描述的做法。应用声明界面的结果，渲染器比较前后的描述，再写入必要的 DOM 改动。不同框架把计算放在不同阶段：

- **React** 的组件 render 产生 element (元素)，是描述“这里应该有什么”的普通对象。
- **Vue** 的模板被编译成渲染函数，运行时产生 VNode (virtual node，虚拟节点)，同样是交给渲染器的描述。
- **Svelte** 没有这类运行时描述。编译器把组件转换成 JavaScript 模块，模块里的更新代码在状态变化时直接操作 DOM。

例如元素描述只需写“这里有一行 May”，渲染器根据上次结果决定是否复用现有节点。组件再次计算但结果相同时，DOM 写入这一步可以省下。实际耗时要分别看计算、写入和后续的浏览器绘制。[render、commit 和 paint 是三件事](./react-update-model.md#render、commit%20和%20paint%20是三件事)

## 同一次换序：三种框架怎样保住 May 的草稿

列表排序把两件事放在一起考验：数据顺序变了，条目身份没变。May 从第一位移到第二位，它的 `id` 仍是 `r-104`。三种框架都要求给列表项一个身份键，让它按身份而不是按位置对应前后两次输出。

为了单独观察换序，从同一个初态出发。列表保持挂载，May 行的输入框内已有 `May draft`，焦点也在其中。用脚本替换数组，避免鼠标点击先让焦点离开输入框。检查换序后的两件事：草稿是否仍属于 May，焦点是否仍在它原来的输入框。前者检验行身份，后者还要在浏览器里实测。

### React：元素 key 把 May 对应到新位置

React 用新数组重新计算一组 element。`key={report.id}` 让协调器在同一个父列表下，把旧的 May 对应到第二位的 May。行组件和其输出结构都保持时，React 可以移动原来的 `<li>`，其中的输入框随行复用。下面的浏览器验证会单独检查焦点。

~~~jsx
reports.map(report => <ReportRow key={report.id} report={report} />)
~~~

把 `key` 换成数组下标，第一位上原属 May 的输入框会被 April 复用，草稿和焦点留在第一个位置。key 的完整规则（包括下标 key 错位的逐行推演）见[React 怎样把一次用户操作变成界面更新？](./react-update-model.md#key%20决定状态属于谁)。

路由是否把导航标为可延后的更新，影响 React 何时计算这组元素。优先级与行身份可以分开看。[昂贵更新时，怎样让输入保持即时？](./urgent-and-deferred-updates.md)

### Vue：依赖变化触发重新渲染，再按 key 移动旧行

每次从头计算运行时描述，渲染器可能还要检查没有变化的节点。模板编译时已经能看出固定标题不会随列表变化，却还不知道下一批行的顺序。Vue 保留 VNode 供运行时协调，只对可静态分析的部分提前标记。需要由 JavaScript 动态决定结构时，也可直接写 render 函数。

组件上次渲染时读过响应式的 `reports`，Vue 据此记住它依赖这批数据。数组被替换后，模板生成新的 VNode 列表。编译器事先给动态绑定加上 patch flags (更新标记)，渲染器就能跳过已经知道固定的部分。行顺序仍要等运行时才知道。`v-for` 上的 `:key="report.id"` 让渲染器找到 May 的旧行，把它移到第二位。

~~~vue
<li v-for="report in reports" :key="report.id">
  <ReportRow :report="report" />
</li>
~~~

省略 key 时，Vue 默认按位置原地更新，第一位的输入状态会跟着被复用的位置。多次状态变化可以在 Vue 的下一次 DOM 更新中一起应用。

### Svelte：编译出更新点，运行时按键重排

前两种方案在更新时都生成运行时描述。Svelte 把能在构建时确定的绑定编成更新语句。数组里这次实际有哪些行、它们排在哪，仍要到运行时才知道。

收到新数组时，受影响的模板块执行更新。对应关系写在 `#each` 块的括号里，也就是每行的 `report.id`。

~~~svelte
{#each reports as report (report.id)}
  <ReportRow {report} />
{/each}
~~~

带键的 `#each` 块在运行时按 `report.id` 对应各行，把 May 块从第一位移到第二位，而不是在第一位上改写内容。Svelte 不经过 VNode 描述和协调，但结果相同：DOM 顺序变为 April、May，草稿仍属于 May。

若还要让 Svelte 组件自行排序，可用 `$derived` 得到排序数组。它跟踪计算期间读取的状态，等依赖变化后在下次读取时重新计算。这里三种框架都直接接收排好的数组。

### 探针证明了什么

一个独立的 React 浏览器探针确认了稳定 ID 作 key 和下标作 key 的差异：前者让 May 的输入值、同一个 DOM 节点和焦点都跟着 May，后者把它们留在第一个位置。Vue 和 Svelte 的文档说明带 key 的列表会按身份复用和移动条目，但没有在这两个框架里实测焦点。产品验收应在选定版本的真实浏览器里检查重排后 May 的输入值、DOM 节点和 `document.activeElement` (当前活动元素)。

三种模型的结论是同一个：**列表身份由你提供的键决定，与有没有虚拟 DOM 无关。** 键也只在列表子树持续挂载时起作用；路由若卸载了整个列表，草稿要由更高层的所有者保存。

## 写进 DOM 之后，框架管不到什么

三种框架都只负责把变化写进 DOM。写入之后，浏览器仍要计算样式、布局、绘制和合成。小列表换序若伴随复杂样式，瓶颈可能在浏览器；巨大列表即使框架本身计算很少，也可能因为真的创建了成千上万个节点而变慢。框架的更新次数、组件函数调用次数、DOM 写入次数和用户看到新画面的时刻是四个不同的量，不能用其中一个推断整个页面的体验。

所以先在目标设备上测出时间花在哪，再看换框架能不能改变那一段：

| 时间主要花在 | 换渲染器能否改善 |
| --- | --- |
| 数据到达（请求、服务端查询、重复读取） | 不能；改渲染器不会缩短网络往返。 |
| 主线程计算（排序、筛选、格式化） | 通常应先优化算法、复用计算结果，或移到 Web Worker (网页工作线程)。 |
| 组件 render 工作 | 可能。可以先试把状态放到实际使用的子树，或在输入相同时跳过计算。 |
| 节点很多、布局或滚动慢 | 先减少实际挂载的节点，例如分页或只渲染可见区域，并测量焦点和滚动变化。 |
| 首屏或交互时序 | 看框架怎样先交付 HTML，再通过 hydration (水合) 让客户端代码接管已有页面的交互。 |

从症状找到证据的完整方法见[用户觉得慢时，怎样从指标走到证据？](../delivery/performance-metrics-and-diagnosis.md)；React 侧的测量见[React 渲染慢时，先改什么？](../delivery/react-rendering-optimization.md)；节点数量问题见[长列表的成本在哪里，分页和虚拟化各省掉什么？](../delivery/long-lists-pagination-and-virtualization.md)。

数组到达之前，切换中显示什么要由路由决定。客户端按 Back 时也可能先变地址，等数据到达才换行，这段等待应在产品路径里单独验证。[路由怎样把 URL 变成已提交的数据和界面？](./routing-and-loaders.md)

## 选型：写下可验证的约束

把“虚拟 DOM 更快”“编译器没有运行时”换成可以逐条核对的约束：

| 约束 | 要核对的问题 |
| --- | --- |
| 首屏与服务端 | 报表是否必须在客户端脚本执行前就出现在 HTML 里？hydration 后要恢复哪些交互？ |
| 导航与数据 | `sort`、`#summary`、刷新、错误和 Back 是否恢复同一条状态链？请求和渲染由谁负责？ |
| 交互与无障碍 | 原生语义、键盘、焦点和列表状态在重排后是否仍然正确？ |
| 工程与团队 | 构建、测试、调试、升级、监控和部署能否在团队现有条件下长期维护？ |
| 已测瓶颈 | 耗时在网络、JavaScript 计算、DOM 数量还是浏览器布局绘制？候选方案能改变哪一段？ |

这些能力由框架、路由器、服务端适配器和应用代码共同提供，不能从“有没有虚拟 DOM”一个标签推出来。验证时把候选放进一条真实的产品切片（一条完整的用户操作路径）：从 `/reports/42?sort=recent#summary` 首次打开，点“最早优先”，等待数据，按 Back；同时检查键盘操作、焦点、加载和失败状态、直接刷新、深链接、部署产物和自动化测试。每个时点记录浏览器地址、待定的导航目标、已提交的排序和屏幕上的行：已提交排序必须与屏幕上的行一致，待定目标要明确提示，导航完成后三者重新对齐。Next.js App Router 对服务端组件、导航和数据另有约定，见[Next.js App Router 怎样把服务端渲染、缓存和客户端交互分开？](./next-js-app-router.md)。

### 用同一组门槛淘汰和保留候选

> [!example] 一次合成评审
> 以下候选和核验结果是为演示决策过程设定的输入，不是跑过的跨框架测试。产品额外要求：两条报表在 JavaScript 执行前可见；刷新直达、键盘排序、Back 和 May 草稿全部通过。
>
> - **候选 A：只做客户端渲染的配置。** 响应 HTML 只有挂载容器，没有报表行。“脚本运行前必须看见报表”不能放宽，所以淘汰这种**交付配置**，而不是淘汰 React、Vue 或 Svelte 这个框架。
> - **候选 B 使用 React 的 Server-Side Rendering (服务端渲染，SSR)、hydration 和客户端导航。** 假定两行在脚本执行前已经可见，刷新直达、键盘排序、Back 与 May 草稿检查也都通过。保留这个交付候选。
> - **候选 C：Vue 或 Svelte 的 SSR 配置。** 还没用团队实际的适配器和浏览器跑这组门槛，状态是“待验证”，不是“性能差”或“失败”。跑完同样的验收后，再比较维护成本或已测瓶颈。
>
> 在这组假设下选 B 交付、淘汰 A。这个结论不证明 React 比 Vue 或 Svelte 快。

之后若录制显示耗时主要在服务端请求，换渲染器也不会缩短等待；若在 DOM 布局，就针对节点数和样式优化。只有实测暴露了当前方案无法满足的约束，才构成迁移理由。老系统还要考虑已有组件、插件和服务端集成的迁移成本；新系统则应把路由、服务端数据、渲染模型和交付链路放在一起验证。某个候选只在微基准测试里胜出、却没改善这条真实路径时，它的性能优势还不成立。

## 选型看路径与瓶颈，不看标签

同一份数组可以用三种方式变成换序后的 DOM。选型时用真实路径检验首屏、Back 和草稿是否达到产品要求，再用实测定位性能成本。三种实现都从“有人交付了新数组”开始。完整报表页还要决定谁持有排序、远端行和本地草稿。[一份界面状态该由谁持有？](./state-ownership-and-composition.md)

> [!info]- 来源
>
> - React element 不是 DOM 节点；render、commit 与浏览器绘制是不同阶段（“界面描述不是 DOM 的副本”）：[createElement](https://react.dev/reference/react/createElement)、[Render and Commit](https://react.dev/learn/render-and-commit)；React 当前主版本 19.3，版本页列出 19.3.0（2026-09-09）：[Versions](https://react.dev/versions)，核对 2026-11-13。
> - React key 以稳定身份匹配可移动条目、位置/类型/key 决定状态保留、显式 Transition 更新可中断（“React：元素 key”）：[Rendering Lists](https://react.dev/learn/rendering-lists)、[Preserving and Resetting State](https://react.dev/learn/preserving-and-resetting-state)、[startTransition](https://react.dev/reference/react/startTransition)，核对 2026-11-13。
> - Vue 模板编译为渲染函数、静态提升与 patch flags（“Vue”）：[Rendering Mechanism](https://vuejs.org/guide/extras/rendering-mechanism.html)；运行时依赖追踪：[Reactivity in Depth](https://vuejs.org/guide/extras/reactivity-in-depth.html)；DOM 更新缓冲到下一个 tick：[Reactivity Fundamentals — DOM Update Timing](https://vuejs.org/guide/essentials/reactivity-fundamentals.html)；缺 key 按位置 patch、有 key 复用并移动：[List Rendering — Maintaining State with key](https://vuejs.org/guide/essentials/list#maintaining-state-with-key)；大对象深层响应式的成本：[Performance — Reduce Reactivity Overhead for Large Immutable Structures](https://vuejs.org/guide/best-practices/performance.html)，Vue 当前官方指南，核对 2026-11-13。
> - Svelte 组件编译为 JavaScript 模块（“Svelte”）：[Overview](https://svelte.dev/docs/svelte/overview)、[svelte/compiler](https://svelte.dev/docs/svelte/svelte-compiler)；`$state`：[$state](https://svelte.dev/docs/svelte/%24state)；`$derived` 运行时追踪依赖、下次读取时重算：[$derived — Understanding dependencies](https://svelte.dev/docs/svelte/%24derived#understanding-dependencies)；`$effect` 的时序：[$effect](https://svelte.dev/docs/svelte/%24effect)；带键 each 块按身份插入、移动、删除：[keyed each blocks](https://svelte.dev/docs/svelte/each#keyed-each-blocks)，Svelte 5 文档，核对 2026-11-13。
> - React 稳定 ID key 与下标 key 的输入值、DOM 节点和焦点差异（“探针证明了什么”）：原章节独立 React 浏览器探针；Vue 与 Svelte 的焦点未实测。
> - URL 片段不随请求发给服务端（案例）：[RFC 3986 §3.5](https://www.rfc-editor.org/rfc/rfc3986#section-3.5)，核对 2026-11-13。
