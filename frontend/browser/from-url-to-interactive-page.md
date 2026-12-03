# 打开一个 URL 后，页面怎样变得可见又可交互？

同一张报表可以已经看得见，排序按钮却还用不了。服务器能把报表内容直接写进 HTML，按钮的行为则要等客户端脚本装好。我们从地址栏出发，跟到第一帧和第一次有效点击，看看浏览器分别在等什么，以及 `DOMContentLoaded` 和 `load` 能告诉我们什么。

## 案例：一张能排序的报表页

本章建立的报表页是整个前端领域共用的案例，后面各章都沿用它，只补充各自新增的标识符。

用户在地址栏输入：

```text
https://reports.example/reports/42?sort=recent#summary
```

他想看报表 42 的列表，最近的月份排在前面，打开后直接定位到摘要标题。看完后，他会点“最早优先”按钮（按钮文字 `Oldest first`），期望列表改成按时间正序。服务器返回的 HTML 如下：

```html
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Report 42</title>
  <link rel="stylesheet" href="/reports.css">
  <script type="module" src="/reports.js"></script>
</head>
<body>
<main>
  <h1 id="summary">Recent reports</h1>
  <img src="/report-summary.png" width="320" height="180" alt="Report summary">
  <div id="sort-controls">
    <button type="button" data-sort="recent" aria-pressed="true" disabled>
      <span>Most recent</span>
    </button>
    <button type="button" data-sort="oldest" aria-pressed="false" disabled>
      <svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true">
        <path d="M8 13V3m-4 4 4-4 4 4" fill="none" stroke="currentColor"
              stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" />
      </svg>
      <span>Oldest first</span>
    </button>
  </div>
  <ol id="reports">
    <li data-id="r-104" data-date="2026-05-01">May report</li>
    <li data-id="r-103" data-date="2026-04-01">April report</li>
  </ol>
</main>
</body>
</html>
```

后文反复用到的标识符：

| 标识符 | 含义 |
|---|---|
| `/reports/42` | 报表 42 的页面路径 |
| `sort=recent` / `sort=oldest` | 两种排序；服务器按 `recent` 输出初始行序 |
| `#summary` | 摘要标题 `h1#summary` 的位置 |
| `button[data-sort]` | “最近优先”（`Most recent`）和“最早优先”（`Oldest first`）两个按钮，用 `aria-pressed` 表示当前选中哪一个 |
| `ol#reports` | 报表行列表；初始顺序 May → April |
| `r-104` / `r-103` | May 行和 April 行的业务 ID；`r-104` 的完整数据里还有负责人 `owner`（Ada，用户 ID `u-17`） |
| `/reports.css`、`/reports.js`、`/report-summary.png` | 样式表、客户端模块、摘要图 |

服务器已经把标题和两行数据写进 HTML，所以客户端代码运行前，页面就能显示内容。两个按钮先带着 `disabled` 输出，原因在[报表页怎样从看得见走到点得动](#报表页怎样从看得见走到点得动)一节说明。

浏览器解析 HTML 时会建起节点树，也就是 Document Object Model (DOM，文档对象模型)。图从同一次解析分出两条线。沿左边找首帧在等什么，沿右边找按钮在等什么。模块除了入口文件还可能导入其他文件，浏览器要先准备好这些依赖，再执行模块代码。

```mermaid
flowchart TD
    A[输入报表 URL] --> B[取得 HTML 响应]
    B --> C[边下载边解析<br/>HTML，建立 DOM<br/>并发现资源]
    C --> D[可显示线<br/>有可显示内容<br/>渲染阻塞的<br/>CSS 已就绪]
    C --> E[可交互线<br/>解析结束<br/>模块及导入的文件就绪<br/>样式不再阻塞脚本]
    D --> F[渲染机会<br/>样式与布局<br/>绘制与合成<br/>显示首帧]
    E --> G["执行 /reports.js<br/>注册点击处理器<br/>启用按钮"]
    F --> H[画面可见<br/>按钮可用]
    G --> H
    H --> I[点击“最早优先”<br/>更新按钮选中态和行顺序]
```

两条线可以交叠推进。样式表先到而模块仍在下载时，浏览器有机会先画出标题和列表，按钮仍为禁用。反过来，初始化也可能在第一次实际绘制前完成。模块获取失败或初始化未能完成时，已经显示的内容仍然可读，按钮会保持禁用。

## 浏览器先从 URL 里读出什么

地址栏里是完整 URL，浏览器开始加载一份新的 `Document` (文档)。这次向 `reports.example` 要的是 `/reports/42?sort=recent`，服务器据此返回报表 42 和按最近优先排好的行。片段 `#summary` 留在浏览器里，用于在文档中定位 `id="summary"` 的标题。各分量的完整分工见[地址变了，浏览器什么时候加载新文档？](navigation-history-and-url-state.md)。

## HTML 从哪里来

浏览器要为 `/reports/42?sort=recent` 拿到一份响应。先看应用或浏览器手上能否直接给出响应，需要联网时才有连接成本。

1. 导航若由 Service Worker (服务工作线程)接管，应用可以在 `fetch` 处理器中直接给出响应。比如离线且取不到报表时，返回应用预存的离线说明。只需在有效期内复用同一份 HTML 时，下一层的 HTTP 缓存就够了。
2. 走常规获取流程时，新鲜且匹配的 HTTP 缓存响应可以直接复用。缓存需要验证时，浏览器发条件请求，问服务器旧响应是否还能用。详见[一份 HTTP 响应什么时候可以直接复用，什么时候必须回源确认？](../../engineering-foundations/services/http-caching-and-conditional-requests.md)。
3. 需要联网时，优先复用适用的活动连接，例如同一源上已有的 HTTP/2 连接。以首次访问且没有可复用地址或连接为例，先用 Domain Name System (DNS，域名系统)查主机地址，再建立连接。HTTPS 使用 Transport Layer Security (TLS，传输层安全协议)验证服务器并建立加密通道。

如果拿到的是要求跟随的重定向响应，浏览器按 `Location` 给出的地址再走一次获取流程。最终拿到一份可作为页面解析的 HTML 响应，才进入下一步。

逐个协议的细节见[一次 HTTP 请求怎样从浏览器到达服务，又带回什么？](../../engineering-foundations/services/http-semantics-and-transport.md)。

这里走的是首次加载文档的路径。后退有时可以恢复整份已经打开过的页面，片段导航也可以直接沿用当前文档。详见[地址变了，浏览器什么时候加载新文档？](navigation-history-and-url-state.md)。

## 边下载边解析：DOM 和资源发现

浏览器收到部分响应体就可以开始工作。HTML 字节持续交给 HTML parser (HTML 解析器)，解析器逐步建出 DOM，同时发现外部样式表、模块脚本和图片，让它们与解析并行下载。

解析器有时要停下来等脚本。浏览器还可以让 preload scanner (预扫描器)往后找资源，提前发起请求，缩短恢复解析后的等待。规范把这叫作推测式解析，做法由实现决定。

沿图从 `main` 找到 `ol#reports`，再到两条 `li`，就能看见解析把报表的标记变成了哪些节点，以及 May 行为什么在 April 行前面。

![报表示例中的 DOM 父子节点；main 的四个直接子元素各自连接到自己的后代，两个列表项分别是 r-104 和 r-103](resources/report-page-dom-tree.svg)

DOM 保留了节点、属性和顺序。要知道两行画在哪里，还要为节点应用 CSS、算布局并绘制。这里先看哪些资源会推迟首帧，从 DOM 到像素的步骤见[DOM 改动后浏览器重做了什么？](rendering-pipeline-and-forced-layout.md)。

> [!info] 实例：三家浏览器的引擎组合
> 页面里有两类引擎协作：JavaScript 引擎执行 `/reports.js`，渲染引擎把 DOM 和 CSS 变成可显示的内容。Chromium 用 V8 与 Blink，Firefox 用 SpiderMonkey 与 Gecko，Safari 用 JavaScriptCore 与 WebKit。这些名字说明组件职责，不规定它们必须运行在哪个进程或线程。

## 哪些 CSS 会挡住首帧，为什么 CSS 还会挡住脚本

解析器已经能建出列表，为什么 CSS 还会让页面等？浏览器有两个需要样式的时刻，一个是画出带样式的首帧，另一个是执行可能读样式的脚本。

**挡住渲染。** 本例的 `<link rel="stylesheet">` 由解析器在 `<head>` 里创建、处于启用状态，且 `media` (媒体条件)匹配当前环境。浏览器能等它加载完再画首帧，避免先画出无样式的页面再跳变。比如屏幕上浏览报表时，`media="print"` 的样式表不挡首帧。按规范，文档已有 `<body>` 时，新增元素也不会进入渲染阻塞集合。

**挡住脚本。** 脚本可能调用 `getComputedStyle()` 读当前样式。浏览器按脚本的调度方式统一决定要不要等。比如解析器先遇到一份仍在加载、又匹配当前环境的样式表时，随后要执行的同步脚本、延后脚本和普通模块会等它。即便本例的 `/reports.js` 只想注册按钮，它也要等 `/reports.css`。稍后会看到，`async` 脚本走的是就绪后单独调度的路径。

还有一层等待是解析器等脚本。例如普通经典脚本可以用 `document.write()` 向解析器插入标记，改变接下来读到的内容。解析器要先让这类脚本执行，再继续建剩下的节点。如果此时脚本又在等 CSS，解析也会跟着等。下一节区分哪些脚本会让解析器停下，哪些能把执行推迟到解析结束。

## 脚本的六种调度方式

把普通经典脚本放在正文末尾，就能找到前面的排序按钮。移到 `head` 后，解析器要等脚本执行才会继续读到按钮。用 `defer` 或普通模块可以在头部放入口，让浏览器边解析边下载，等 DOM 解析完再执行。依赖解析位置的旧脚本仍需同步执行。

这里只讨论 HTML 解析器在解析过程中遇到的 `<script>` 元素。用 JavaScript 创建并插入的脚本是另一套规则：外部经典脚本默认按 `async` 方式就绪即执行，把 `script.async` 设为 `false` 才按插入顺序执行。

先沿图中的“解析”一条线看哪里会暂停，再看橙色执行块要等哪些条件。红线标出 `DOMContentLoaded` (文档解析完成事件) 在该次示意中的位置。`async` 两行只画了脚本较早就绪的情形，晚到的 `async` 脚本也可能在红线之后执行。最下方把样式表和模块换回本例的文件，示范 CSS 晚到时会多出哪段等待。

![六种 script 写法在同一条示意时间线上的下载、执行、解析暂停与 DOMContentLoaded 位置，以及本例中晚到的 /reports.css 推迟模块执行和 DOMContentLoaded](resources/script-scheduling-timeline.svg)

预扫描器可以提前请求外部经典脚本，执行仍要等解析器到达脚本位置。同步经典脚本在解析途中依次执行，`defer` 外部经典脚本和普通模块则一起排在解析之后，按文档顺序开始执行。所以源代码里即使先写 `defer` 再写普通同步脚本，也是同步脚本先执行。`async` 脚本则各自在就绪后调度。

据此选择：需要完整 DOM、几个脚本之间又要保持顺序的代码，用 `defer` 或模块脚本；不依赖 DOM 解析结果、也不依赖其他脚本的独立工作（例如统计脚本），用 `async`。本例的 `/reports.js` 是图中“模块脚本”一行，所以“模块下载完”和“处理器注册完”是两个不同的时点。模块怎样解析地址、链接依赖，见[import 写下后，谁负责找到、链接和执行文件？](../javascript/modules-and-host-boundaries.md)。

## readyState、DOMContentLoaded 和 load 各保证什么

先分清两种读法。`document.readyState` 可以随时查询，有 `loading`、`interactive` 和 `complete` 三种值。事件是在特定时刻派发的一次通知，例如解析已经停下、延后脚本同步部分也运行完时发出 `DOMContentLoaded`。

| `readyState` 与事件 | 何时发生 | 此时可以依赖什么 | 不能依赖什么 |
|---|---|---|---|
| `loading` | 解析器仍在解析 | 已解析出的那部分 DOM | 后面的节点还不存在 |
| `interactive`，`Document` 上派发 `readystatechange` | 解析器停止 | HTML 已全部解析成 DOM | 延后脚本和模块可能还在等文件、依赖或样式表 |
| `DOMContentLoaded`（仍是 `interactive`），派发到 `Document` | 延后脚本和普通模块的同步执行步骤结束后 | DOM 可查，延后脚本已走过同步执行步骤 | 图片是否到齐、`async` 脚本是否执行、模块的异步延续和应用请求是否完成 |
| `complete`，随后在 `Window` 派发 `load` | 会延迟 `load` 的资源和子文档都结束了等待 | 普通图片、样式表、脚本等已经完成加载或失败 | 懒加载资源、应用自己的 API 请求等是否已完成 |

几点细节：

- **“执行完”只指同步部分。** 模块及其依赖都同步求值时，模块代码会在 `DOMContentLoaded` 前跑完。模块里若有顶层 `await`，`await` 之后的代码可能在事件之后才继续；依赖了这种模块的代码也可能被推迟。初始化如果把工作放进 Promise 回调或网络请求，同样可能晚于事件。所以 `DOMContentLoaded` 不代表应用初始化完成。
- **样式表能间接推迟 `DOMContentLoaded`。** 延后脚本要等阻塞脚本的样式表，事件又要等延后脚本。
- **监听页面的 `load` 用 `window`。** 为了兼容历史行为，回调里 `event.currentTarget` 是监听器所在的 `window`，`event.target` 是 `document`。这两个字段平时怎样使用，见[一次点击怎样传播到处理器？](dom-events.md)。
- **这些事件都不报告首帧。** 首帧可以早于 `load`，也可以早于 `DOMContentLoaded`。

判断主要内容何时出现要看绘制，判断按钮能否使用要看初始化状态，两者不能用同一个事件代替。用户侧怎样测这两件事，见[用户觉得慢时，怎样从指标走到证据？](../delivery/performance-metrics-and-diagnosis.md)。

## 报表页怎样从看得见走到点得动

### 处理器就绪前先禁用按钮

服务器输出的按钮带着原生 `disabled`。模块还没装好处理器时，点击不会有任何效果；与其让点击被静默丢掉，不如明确显示为不可用。代价是模块加载失败时按钮会一直不可用。如果排序必须在没有 JavaScript 时也能用，可以改用指向 `?sort=oldest` 的链接或 GET 表单，让服务器按查询参数输出排好序的页面；表单怎样把控件序列化成查询串，见[表单控件怎样命名、提交和校验？](../html-css/accessible-forms-and-submission.md)。

### 报表模块

下面是 `/reports.js` 的最小版本。先找到工具栏和列表，注册点击处理器，再启用按钮。初始化沿用服务器已排好的两行。有点击时，处理器从按钮取得 `recent` 或 `oldest`，把这份排序交给 `renderReports()`。这个版本的结果只写入 DOM，地址与前进、后退由[导航一章](navigation-history-and-url-state.md)接着处理。

```javascript
const records = [
  { id: "r-104", date: "2026-05-01", label: "May report" },
  { id: "r-103", date: "2026-04-01", label: "April report" },
];

function renderReports(list, controls, sort) {
  const rows = [...records].sort((a, b) =>
    sort === "oldest" ? a.date.localeCompare(b.date) : b.date.localeCompare(a.date)
  );
  for (const button of controls.querySelectorAll("button[data-sort]")) {
    button.setAttribute("aria-pressed", String(button.dataset.sort === sort));
  }
  list.replaceChildren(...rows.map(({ id, date, label }) => {
    const item = document.createElement("li");
    item.dataset.id = id;
    item.dataset.date = date;
    item.textContent = label;
    return item;
  }));
}

function initializeReportControls() {
  const controls = document.querySelector("#sort-controls");
  const list = document.querySelector("#reports");
  if (!controls || !list) return;

  controls.addEventListener("click", (event) => {
    const target = event.target instanceof Element ? event.target : null;
    const button = target?.closest("button[data-sort]");
    if (!button || !controls.contains(button)) return;
    const sort = button.dataset.sort;
    if (sort !== "recent" && sort !== "oldest") return;
    renderReports(list, controls, sort);
  });

  for (const button of controls.querySelectorAll("button[data-sort]")) {
    button.disabled = false;
  }
}

if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", initializeReportControls, { once: true });
} else {
  initializeReportControls();
}
```

点击监听器装在两个按钮共用的工具栏上。点中文字或 SVG 图标时，`closest()` 从命中的子元素向上找按钮。这种写法叫 event delegation (事件委托)，详见[一次点击怎样传播到处理器？](dom-events.md)。两行只有静态文字，重建就够用。后面的 [DOM 一章](dom-queries-and-updates.md)会用同一份行 ID 和日期来移动原有节点，保留节点上已有的状态。

### 晚到的脚本怎样不错过 DOMContentLoaded

模块末尾的 `if` 是一道就绪检查。`DOMContentLoaded` 只派发一次，不是之后还能订阅的状态：代码若在事件之后才注册监听器（例如通过动态 `import()` 晚加载），处理器永远不会被调用。所以先读 `document.readyState`：仍是 `loading`，就注册一次性监听器等事件；否则说明解析已经结束，直接初始化。同步执行的 JavaScript 不会被浏览器事件打断，检查状态和注册监听器之间不会恰好插进一次 `DOMContentLoaded`。

本例的模块默认延后到解析结束才执行，那时 `readyState` 已是 `interactive`，所以总是走直接初始化的分支；`loading` 分支是为解析期间就运行的其他入口准备的。

这道检查只保证 DOM 已可查询。如果初始化还要用另一段脚本提供的功能，或要等报表 API 返回，就要另外等它们就绪。

### 两种资源到达顺序下的时间线

下表沿时间列出页面状态。前两行对照两种到达顺序：CSS 先到、模块后到；或模块先到、CSS 还在加载。两条路径都汇入第三行。

| 资源状态 | 解析、DOM 与首帧 | 处理器与就绪事件 |
|---|---|---|
| 正文已解析（`interactive`），CSS 已就绪，模块或其依赖还在下载，图片未到 | 浏览器可以先画出标题和 May → April；图片按 320×180 留出位置；按钮显示为不可用 | 监听器未注册；`DOMContentLoaded` 仍在等模块 |
| 模块先到，CSS 仍在阻塞脚本 | 解析器可以继续补全正文，解析结束后变为 `interactive`；首帧也在等这份渲染阻塞的 CSS | 模块不执行；按钮不可用；`DOMContentLoaded` 未触发 |
| 解析结束，模块及依赖就绪，CSS 不再阻塞 | 模块同步运行初始化，保留 May → April，启用两个按钮 | 监听器就绪，`aria-pressed` 为 `true`/`false`；模块同步部分结束后才派发 `DOMContentLoaded` |
| 用户点已启用的“最早优先” | 处理器用现有数据重建列表，下一次更新画面时显示 April → May | 两个按钮的 `aria-pressed` 依次变为 `false` 和 `true` |

这张表把三件事分开：DOM 已建好、可以绘制、处理器已绑定。

### 图片先留位

表中 CSS 先到的那条路径也能画出稳定的列表位置。`<img>` 已写明 `width="320" height="180"`，可以在文件到达前给摘要图留位。比例怎样影响后面的盒子、首屏图和首屏以下的图各该何时加载，见[图片和音视频该怎样写语义、定地址、选文件和定加载时机？](images-and-media-loading.md)。

## 页面慢或点不动时，先查哪一段

| 现象 | 先查的阶段 |
|---|---|
| 首个 HTML 字节迟迟不到 | 重定向链、Service Worker 与缓存命中、连接建立、服务端响应 |
| HTML 已到，主要内容仍迟迟不出现 | 渲染阻塞的 CSS 和脚本、主要内容资源（例如主图）被发现和请求的时机 |
| 页面可见，点“最早优先”没反应 | 先确认 `/reports.js` 已求值、处理器已注册、按钮已启用；再查主线程上的其他工作是否拖住了事件处理 |
| 内容出现后位置跳动 | 图片和字体的尺寸与到达时机、后插入的内容 |

同一个“首屏慢”可能来自服务器响应、资源发现或渲染，先沿依赖关系定位是哪一段，再决定改请求、脚本、布局还是绘制。指标和工具见[用户觉得慢时，怎样从指标走到证据？](../delivery/performance-metrics-and-diagnosis.md)。如果页面由框架在服务端渲染，客户端还要做 hydration (水合)才能接上交互，那是可交互线上额外的一段，见[Next.js App Router 怎样把服务端渲染、缓存和客户端交互分开？](../ui-state/next-js-app-router.md)。

## 点击之后：处理器何时运行，画面何时更新

到这里，页面已经可见，`/reports.js` 已注册处理器并启用了按钮。用户点“最早优先”时，处理器同步重建列表、切换 `aria-pressed`；它返回时 DOM 已是 April → May，但屏幕上仍可能是上一帧，要等浏览器的下一次渲染机会才更新。

下一章从同一个已启用的按钮出发。如果点击到达时主线程正忙，处理器什么时候轮得到？改好的 DOM 又要等什么才能出现在屏幕上？先看[事件循环怎样安排任务、微任务和渲染？](event-loop-tasks-and-rendering.md)。

> [!info]- 来源
> - **URL 分量、片段与 origin（“浏览器先从 URL 里读出什么”）。** [RFC 3986 §3.5 Fragment](https://www.rfc-editor.org/rfc/rfc3986.html#section-3.5)：片段标识主资源中的次级内容；[WHATWG URL Standard，origin](https://url.spec.whatwg.org/#origin)，Living Standard，核对日期：2026-11-11。
> - **HTML 来源链（“HTML 从哪里来”）。** 活动 Service Worker 的 fetch 处理：[Service Workers Editor’s Draft（2026-10-29），Handle Fetch 算法](https://w3c.github.io/ServiceWorker/#handle-fetch)；[WHATWG Fetch Standard，HTTP-network-or-cache fetch](https://fetch.spec.whatwg.org/#http-network-or-cache-fetch)；新鲜缓存复用与验证：[RFC 9111 §4.2](https://www.rfc-editor.org/rfc/rfc9111.html#section-4.2) 与 [§4.3](https://www.rfc-editor.org/rfc/rfc9111.html#section-4.3)；重定向：[RFC 9110 §15.4](https://www.rfc-editor.org/rfc/rfc9110.html#section-15.4)；域名解析：[RFC 1034 §§3.1–3.2](https://www.rfc-editor.org/rfc/rfc1034.html#section-3.1) 与 [RFC 1035](https://www.rfc-editor.org/rfc/rfc1035.html)；HTTP/2 连接复用：[RFC 9113 §9.1.1](https://www.rfc-editor.org/rfc/rfc9113.html#section-9.1.1)；TLS 1.3 握手与证书认证：[RFC 8446 §§2、4.4.2–4.4.3](https://www.rfc-editor.org/rfc/rfc8446.html#section-4.4.3)。核对日期：2026-11-11。
> - **渐进解析与预扫描（“边下载边解析”）。** [WHATWG HTML，Parsing HTML documents](https://html.spec.whatwg.org/multipage/parsing.html) 与 [Speculative HTML parsing](https://html.spec.whatwg.org/multipage/parsing.html#speculative-html-parsing)，Living Standard（2026-11-11 更新）；推测获取的具体时机依实现而异。核对日期：2026-11-12。
> - **样式表阻塞渲染与阻塞脚本（“哪些 CSS 会挡住首帧”）。** [WHATWG HTML，link type stylesheet](https://html.spec.whatwg.org/multipage/links.html#link-type-stylesheet) 与 [render-blocking mechanism](https://html.spec.whatwg.org/multipage/dom.html#render-blocking-mechanism)：解析器创建的 stylesheet link 可能渲染阻塞，处理时检查 `media` 匹配；[interactions of styling and scripting](https://html.spec.whatwg.org/multipage/semantics.html#interactions-of-styling-and-scripting)：阻塞脚本的样式表集合及其条件。Living Standard（2026-11-11 更新），核对日期：2026-11-12。
> - **六种脚本调度（“脚本的六种调度方式”）。** [WHATWG HTML，script processing model](https://html.spec.whatwg.org/multipage/scripting.html#script-processing-model)，Living Standard（2026-11-11 更新）：外部/内联脚本、解析器阻塞脚本、defer 与模块列表、async 集合、非解析器插入脚本的 force-async 行为。核对日期：2026-11-12。
> - **readyState、DOMContentLoaded 与 load（“readyState、DOMContentLoaded 和 load 各保证什么”“晚到的脚本”）。** [WHATWG HTML，The end](https://html.spec.whatwg.org/multipage/parsing.html#the-end)：解析结束、延后脚本队列、DOMContentLoaded 与窗口 load 事件；[Reporting document loading status](https://html.spec.whatwg.org/multipage/dom.html#reporting-document-loading-status)：`loading`/`interactive`/`complete` 与 `readystatechange`。Living Standard（2026-11-11 更新），核对日期：2026-11-12。顶层 `await` 与模块异步求值：[ECMAScript 2027，Module evaluation](https://tc39.es/ecma262/#sec-moduleevaluation)，核对日期：2026-11-12。
> - **引擎组件实例。** [V8](https://v8.dev/)、[JavaScriptCore](https://docs.webkit.org/Deep%20Dive/JSC/JavaScriptCore.html)、[SpiderMonkey](https://firefox-source-docs.mozilla.org/js/)；[Blink](https://www.chromium.org/blink/)、[WebKit](https://webkit.org/)、[Gecko](https://firefox-source-docs.mozilla.org/overview/gecko.html)。核对日期：2026-11-11。
