# Frontend

> 本卷由[领域地图](../../frontend/index.md)及其中的 Markdown 正文生成。卷内链接按 Obsidian 标题跳转。修订内容请到对应的章节原文。

可从各分部首章开始阅读。

- [页面怎样在浏览器里运行？](#1.%20%E6%89%93%E5%BC%80%E4%B8%80%E4%B8%AA%20URL%20%E5%90%8E%EF%BC%8C%E9%A1%B5%E9%9D%A2%E6%80%8E%E6%A0%B7%E5%8F%98%E5%BE%97%E5%8F%AF%E8%A7%81%E5%8F%88%E5%8F%AF%E4%BA%A4%E4%BA%92%EF%BC%9F)
- [HTML 和 CSS 怎样决定页面的结构、外观和谁能用它？](#9.%20%E9%A1%B5%E9%9D%A2%E7%BB%93%E6%9E%84%E6%80%8E%E6%A0%B7%E8%AE%A9%E6%89%80%E6%9C%89%E4%BA%BA%E9%83%BD%E8%83%BD%E8%AF%BB%E6%87%82%E5%92%8C%E6%93%8D%E4%BD%9C%EF%BC%9F)
- [JavaScript 与 TypeScript 的值、对象、函数和异步按什么规则工作？](#18.%20JavaScript%20%E7%9A%84%E5%80%BC%E6%9C%89%E5%93%AA%E4%BA%9B%E7%B1%BB%E5%9E%8B%EF%BC%8C%E2%80%9C%E7%9B%B8%E7%AD%89%E2%80%9D%E5%8F%88%E6%9C%89%E5%87%A0%E7%A7%8D%EF%BC%9F)
- [界面状态归谁，异步结果怎样按身份落到对的界面上？](#37.%20React%20%E6%80%8E%E6%A0%B7%E6%8A%8A%E4%B8%80%E6%AC%A1%E7%94%A8%E6%88%B7%E6%93%8D%E4%BD%9C%E5%8F%98%E6%88%90%E7%95%8C%E9%9D%A2%E6%9B%B4%E6%96%B0%EF%BC%9F)
- [前端代码怎样构建、测试、发布，并测出慢在哪里？](#50.%20%E6%9E%84%E5%BB%BA%E5%99%A8%E6%80%8E%E6%A0%B7%E6%8A%8A%E6%BA%90%E7%A0%81%E5%8F%98%E6%88%90%E5%8F%AF%E9%83%A8%E7%BD%B2%E7%9A%84%E6%96%87%E4%BB%B6%EF%BC%9F)

## 1. 打开一个 URL 后，页面怎样变得可见又可交互？

同一张报表可以已经看得见，排序按钮却还用不了。服务器能把报表内容直接写进 HTML，按钮的行为则要等客户端脚本装好。我们从地址栏出发，跟到第一帧和第一次有效点击，看看浏览器分别在等什么，以及 `DOMContentLoaded` 和 `load` 能告诉我们什么。

### 案例：一张能排序的报表页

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

服务器已经把标题和两行数据写进 HTML，所以客户端代码运行前，页面就能显示内容。两个按钮先带着 `disabled` 输出，原因在[报表页怎样从看得见走到点得动](#%E6%8A%A5%E8%A1%A8%E9%A1%B5%E6%80%8E%E6%A0%B7%E4%BB%8E%E7%9C%8B%E5%BE%97%E8%A7%81%E8%B5%B0%E5%88%B0%E7%82%B9%E5%BE%97%E5%8A%A8)一节说明。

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

### 浏览器先从 URL 里读出什么

地址栏里是完整 URL，浏览器开始加载一份新的 `Document` (文档)。这次向 `reports.example` 要的是 `/reports/42?sort=recent`，服务器据此返回报表 42 和按最近优先排好的行。片段 `#summary` 留在浏览器里，用于在文档中定位 `id="summary"` 的标题。各分量的完整分工见[地址变了，浏览器什么时候加载新文档？](#7.%20%E5%9C%B0%E5%9D%80%E5%8F%98%E4%BA%86%EF%BC%8C%E6%B5%8F%E8%A7%88%E5%99%A8%E4%BB%80%E4%B9%88%E6%97%B6%E5%80%99%E5%8A%A0%E8%BD%BD%E6%96%B0%E6%96%87%E6%A1%A3%EF%BC%8C%E7%95%8C%E9%9D%A2%E7%8A%B6%E6%80%81%E4%BD%95%E6%97%B6%E8%AF%A5%E5%86%99%E8%BF%9B%20URL%EF%BC%9F)。

### HTML 从哪里来

浏览器要为 `/reports/42?sort=recent` 拿到一份响应。先看应用或浏览器手上能否直接给出响应，需要联网时才有连接成本。

1. 导航若由 Service Worker (服务工作线程)接管，应用可以在 `fetch` 处理器中直接给出响应。比如离线且取不到报表时，返回应用预存的离线说明。只需在有效期内复用同一份 HTML 时，下一层的 HTTP 缓存就够了。
2. 走常规获取流程时，新鲜且匹配的 HTTP 缓存响应可以直接复用。缓存需要验证时，浏览器发条件请求，问服务器旧响应是否还能用。详见[一份 HTTP 响应什么时候可以直接复用，什么时候必须回源确认？](../../engineering-foundations/services/http-caching-and-conditional-requests.md)。
3. 需要联网时，优先复用适用的活动连接，例如同一源上已有的 HTTP/2 连接。以首次访问且没有可复用地址或连接为例，先用 Domain Name System (DNS，域名系统)查主机地址，再建立连接。HTTPS 使用 Transport Layer Security (TLS，传输层安全协议)验证服务器并建立加密通道。

如果拿到的是要求跟随的重定向响应，浏览器按 `Location` 给出的地址再走一次获取流程。最终拿到一份可作为页面解析的 HTML 响应，才进入下一步。

逐个协议的细节见[一次 HTTP 请求怎样从浏览器到达服务，又带回什么？](../../engineering-foundations/services/http-semantics-and-transport.md)。

这里走的是首次加载文档的路径。后退有时可以恢复整份已经打开过的页面，片段导航也可以直接沿用当前文档。详见[地址变了，浏览器什么时候加载新文档？](#7.%20%E5%9C%B0%E5%9D%80%E5%8F%98%E4%BA%86%EF%BC%8C%E6%B5%8F%E8%A7%88%E5%99%A8%E4%BB%80%E4%B9%88%E6%97%B6%E5%80%99%E5%8A%A0%E8%BD%BD%E6%96%B0%E6%96%87%E6%A1%A3%EF%BC%8C%E7%95%8C%E9%9D%A2%E7%8A%B6%E6%80%81%E4%BD%95%E6%97%B6%E8%AF%A5%E5%86%99%E8%BF%9B%20URL%EF%BC%9F)。

### 边下载边解析：DOM 和资源发现

浏览器收到部分响应体就可以开始工作。HTML 字节持续交给 HTML parser (HTML 解析器)，解析器逐步建出 DOM，同时发现外部样式表、模块脚本和图片，让它们与解析并行下载。

解析器有时要停下来等脚本。浏览器还可以让 preload scanner (预扫描器)往后找资源，提前发起请求，缩短恢复解析后的等待。规范把这叫作推测式解析，做法由实现决定。

沿图从 `main` 找到 `ol#reports`，再到两条 `li`，就能看见解析把报表的标记变成了哪些节点，以及 May 行为什么在 April 行前面。

![报表示例中的 DOM 父子节点；main 的四个直接子元素各自连接到自己的后代，两个列表项分别是 r-104 和 r-103](../../frontend/browser/resources/report-page-dom-tree.svg)

DOM 保留了节点、属性和顺序。要知道两行画在哪里，还要为节点应用 CSS、算布局并绘制。这里先看哪些资源会推迟首帧，从 DOM 到像素的步骤见[DOM 改动后浏览器重做了什么？](#5.%20DOM%20%E6%94%B9%E5%8A%A8%E5%90%8E%E6%B5%8F%E8%A7%88%E5%99%A8%E9%87%8D%E5%81%9A%E4%BA%86%E4%BB%80%E4%B9%88%EF%BC%8C%E8%AF%BB%E5%87%A0%E4%BD%95%E5%80%BC%E4%B8%BA%E4%BB%80%E4%B9%88%E4%BC%9A%E5%8D%A1%E4%BD%8F%E8%84%9A%E6%9C%AC%EF%BC%9F)。

> [!info] 实例：三家浏览器的引擎组合
> 页面里有两类引擎协作：JavaScript 引擎执行 `/reports.js`，渲染引擎把 DOM 和 CSS 变成可显示的内容。Chromium 用 V8 与 Blink，Firefox 用 SpiderMonkey 与 Gecko，Safari 用 JavaScriptCore 与 WebKit。这些名字说明组件职责，不规定它们必须运行在哪个进程或线程。

### 哪些 CSS 会挡住首帧，为什么 CSS 还会挡住脚本

解析器已经能建出列表，为什么 CSS 还会让页面等？浏览器有两个需要样式的时刻，一个是画出带样式的首帧，另一个是执行可能读样式的脚本。

**挡住渲染。** 本例的 `<link rel="stylesheet">` 由解析器在 `<head>` 里创建、处于启用状态，且 `media` (媒体条件)匹配当前环境。浏览器能等它加载完再画首帧，避免先画出无样式的页面再跳变。比如屏幕上浏览报表时，`media="print"` 的样式表不挡首帧。按规范，文档已有 `<body>` 时，新增元素也不会进入渲染阻塞集合。

**挡住脚本。** 脚本可能调用 `getComputedStyle()` 读当前样式。浏览器按脚本的调度方式统一决定要不要等。比如解析器先遇到一份仍在加载、又匹配当前环境的样式表时，随后要执行的同步脚本、延后脚本和普通模块会等它。即便本例的 `/reports.js` 只想注册按钮，它也要等 `/reports.css`。稍后会看到，`async` 脚本走的是就绪后单独调度的路径。

还有一层等待是解析器等脚本。例如普通经典脚本可以用 `document.write()` 向解析器插入标记，改变接下来读到的内容。解析器要先让这类脚本执行，再继续建剩下的节点。如果此时脚本又在等 CSS，解析也会跟着等。下一节区分哪些脚本会让解析器停下，哪些能把执行推迟到解析结束。

### 脚本的六种调度方式

把普通经典脚本放在正文末尾，就能找到前面的排序按钮。移到 `head` 后，解析器要等脚本执行才会继续读到按钮。用 `defer` 或普通模块可以在头部放入口，让浏览器边解析边下载，等 DOM 解析完再执行。依赖解析位置的旧脚本仍需同步执行。

这里只讨论 HTML 解析器在解析过程中遇到的 `<script>` 元素。用 JavaScript 创建并插入的脚本是另一套规则：外部经典脚本默认按 `async` 方式就绪即执行，把 `script.async` 设为 `false` 才按插入顺序执行。

先沿图中的“解析”一条线看哪里会暂停，再看橙色执行块要等哪些条件。红线标出 `DOMContentLoaded` (文档解析完成事件) 在该次示意中的位置。`async` 两行只画了脚本较早就绪的情形，晚到的 `async` 脚本也可能在红线之后执行。最下方把样式表和模块换回本例的文件，示范 CSS 晚到时会多出哪段等待。

![六种 script 写法在同一条示意时间线上的下载、执行、解析暂停与 DOMContentLoaded 位置，以及本例中晚到的 /reports.css 推迟模块执行和 DOMContentLoaded](../../frontend/browser/resources/script-scheduling-timeline.svg)

预扫描器可以提前请求外部经典脚本，执行仍要等解析器到达脚本位置。同步经典脚本在解析途中依次执行，`defer` 外部经典脚本和普通模块则一起排在解析之后，按文档顺序开始执行。所以源代码里即使先写 `defer` 再写普通同步脚本，也是同步脚本先执行。`async` 脚本则各自在就绪后调度。

据此选择：需要完整 DOM、几个脚本之间又要保持顺序的代码，用 `defer` 或模块脚本；不依赖 DOM 解析结果、也不依赖其他脚本的独立工作（例如统计脚本），用 `async`。本例的 `/reports.js` 是图中“模块脚本”一行，所以“模块下载完”和“处理器注册完”是两个不同的时点。模块怎样解析地址、链接依赖，见[import 写下后，谁负责找到、链接和执行文件？](#31.%20import%20%E5%86%99%E4%B8%8B%E5%90%8E%EF%BC%8C%E8%B0%81%E8%B4%9F%E8%B4%A3%E6%89%BE%E5%88%B0%E3%80%81%E9%93%BE%E6%8E%A5%E5%92%8C%E6%89%A7%E8%A1%8C%E6%96%87%E4%BB%B6%EF%BC%9F)。

### readyState、DOMContentLoaded 和 load 各保证什么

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
- **监听页面的 `load` 用 `window`。** 为了兼容历史行为，回调里 `event.currentTarget` 是监听器所在的 `window`，`event.target` 是 `document`。这两个字段平时怎样使用，见[一次点击怎样传播到处理器？](#4.%20%E4%B8%80%E6%AC%A1%E7%82%B9%E5%87%BB%E6%80%8E%E6%A0%B7%E4%BC%A0%E6%92%AD%E5%88%B0%E5%A4%84%E7%90%86%E5%99%A8%EF%BC%8C%E5%A4%84%E7%90%86%E5%99%A8%E8%AF%A5%E6%80%8E%E6%A0%B7%E6%B3%A8%E5%86%8C%E5%92%8C%E6%B8%85%E7%90%86%EF%BC%9F)。
- **这些事件都不报告首帧。** 首帧可以早于 `load`，也可以早于 `DOMContentLoaded`。

判断主要内容何时出现要看绘制，判断按钮能否使用要看初始化状态，两者不能用同一个事件代替。用户侧怎样测这两件事，见[用户觉得慢时，怎样从指标走到证据？](#55.%20%E7%94%A8%E6%88%B7%E8%A7%89%E5%BE%97%E6%85%A2%E6%97%B6%EF%BC%8C%E6%80%8E%E6%A0%B7%E4%BB%8E%E6%8C%87%E6%A0%87%E8%B5%B0%E5%88%B0%E8%AF%81%E6%8D%AE%EF%BC%9F)。

### 报表页怎样从看得见走到点得动

#### 处理器就绪前先禁用按钮

服务器输出的按钮带着原生 `disabled`。模块还没装好处理器时，点击不会有任何效果；与其让点击被静默丢掉，不如明确显示为不可用。代价是模块加载失败时按钮会一直不可用。如果排序必须在没有 JavaScript 时也能用，可以改用指向 `?sort=oldest` 的链接或 GET 表单，让服务器按查询参数输出排好序的页面；表单怎样把控件序列化成查询串，见[表单控件怎样命名、提交和校验？](#10.%20%E8%A1%A8%E5%8D%95%E6%8E%A7%E4%BB%B6%E6%80%8E%E6%A0%B7%E5%91%BD%E5%90%8D%E3%80%81%E6%8F%90%E4%BA%A4%E5%92%8C%E6%A0%A1%E9%AA%8C%EF%BC%8C%E6%89%8D%E5%AF%B9%E6%89%80%E6%9C%89%E4%BA%BA%E5%8F%AF%E7%94%A8%EF%BC%9F)。

#### 报表模块

下面是 `/reports.js` 的最小版本。先找到工具栏和列表，注册点击处理器，再启用按钮。初始化沿用服务器已排好的两行。有点击时，处理器从按钮取得 `recent` 或 `oldest`，把这份排序交给 `renderReports()`。这个版本的结果只写入 DOM，地址与前进、后退由[导航一章](#7.%20%E5%9C%B0%E5%9D%80%E5%8F%98%E4%BA%86%EF%BC%8C%E6%B5%8F%E8%A7%88%E5%99%A8%E4%BB%80%E4%B9%88%E6%97%B6%E5%80%99%E5%8A%A0%E8%BD%BD%E6%96%B0%E6%96%87%E6%A1%A3%EF%BC%8C%E7%95%8C%E9%9D%A2%E7%8A%B6%E6%80%81%E4%BD%95%E6%97%B6%E8%AF%A5%E5%86%99%E8%BF%9B%20URL%EF%BC%9F)接着处理。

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

点击监听器装在两个按钮共用的工具栏上。点中文字或 SVG 图标时，`closest()` 从命中的子元素向上找按钮。这种写法叫 event delegation (事件委托)，详见[一次点击怎样传播到处理器？](#4.%20%E4%B8%80%E6%AC%A1%E7%82%B9%E5%87%BB%E6%80%8E%E6%A0%B7%E4%BC%A0%E6%92%AD%E5%88%B0%E5%A4%84%E7%90%86%E5%99%A8%EF%BC%8C%E5%A4%84%E7%90%86%E5%99%A8%E8%AF%A5%E6%80%8E%E6%A0%B7%E6%B3%A8%E5%86%8C%E5%92%8C%E6%B8%85%E7%90%86%EF%BC%9F)。两行只有静态文字，重建就够用。后面的 [DOM 一章](#3.%20%E6%80%8E%E6%A0%B7%E6%9F%A5%E8%AF%A2%E5%92%8C%E4%BF%AE%E6%94%B9%20DOM%EF%BC%8C%E6%89%8D%E6%8B%BF%E5%88%B0%E5%B9%B6%E6%94%B9%E5%88%B0%E9%A2%84%E6%9C%9F%E7%9A%84%E8%8A%82%E7%82%B9%EF%BC%9F)会用同一份行 ID 和日期来移动原有节点，保留节点上已有的状态。

#### 晚到的脚本怎样不错过 DOMContentLoaded

模块末尾的 `if` 是一道就绪检查。`DOMContentLoaded` 只派发一次，不是之后还能订阅的状态：代码若在事件之后才注册监听器（例如通过动态 `import()` 晚加载），处理器永远不会被调用。所以先读 `document.readyState`：仍是 `loading`，就注册一次性监听器等事件；否则说明解析已经结束，直接初始化。同步执行的 JavaScript 不会被浏览器事件打断，检查状态和注册监听器之间不会恰好插进一次 `DOMContentLoaded`。

本例的模块默认延后到解析结束才执行，那时 `readyState` 已是 `interactive`，所以总是走直接初始化的分支；`loading` 分支是为解析期间就运行的其他入口准备的。

这道检查只保证 DOM 已可查询。如果初始化还要用另一段脚本提供的功能，或要等报表 API 返回，就要另外等它们就绪。

#### 两种资源到达顺序下的时间线

下表沿时间列出页面状态。前两行对照两种到达顺序：CSS 先到、模块后到；或模块先到、CSS 还在加载。两条路径都汇入第三行。

| 资源状态 | 解析、DOM 与首帧 | 处理器与就绪事件 |
|---|---|---|
| 正文已解析（`interactive`），CSS 已就绪，模块或其依赖还在下载，图片未到 | 浏览器可以先画出标题和 May → April；图片按 320×180 留出位置；按钮显示为不可用 | 监听器未注册；`DOMContentLoaded` 仍在等模块 |
| 模块先到，CSS 仍在阻塞脚本 | 解析器可以继续补全正文，解析结束后变为 `interactive`；首帧也在等这份渲染阻塞的 CSS | 模块不执行；按钮不可用；`DOMContentLoaded` 未触发 |
| 解析结束，模块及依赖就绪，CSS 不再阻塞 | 模块同步运行初始化，保留 May → April，启用两个按钮 | 监听器就绪，`aria-pressed` 为 `true`/`false`；模块同步部分结束后才派发 `DOMContentLoaded` |
| 用户点已启用的“最早优先” | 处理器用现有数据重建列表，下一次更新画面时显示 April → May | 两个按钮的 `aria-pressed` 依次变为 `false` 和 `true` |

这张表把三件事分开：DOM 已建好、可以绘制、处理器已绑定。

#### 图片先留位

表中 CSS 先到的那条路径也能画出稳定的列表位置。`<img>` 已写明 `width="320" height="180"`，可以在文件到达前给摘要图留位。比例怎样影响后面的盒子、首屏图和首屏以下的图各该何时加载，见[图片和音视频该怎样写语义、定地址、选文件和定加载时机？](#6.%20%E5%9B%BE%E7%89%87%E5%92%8C%E9%9F%B3%E8%A7%86%E9%A2%91%E8%AF%A5%E6%80%8E%E6%A0%B7%E5%86%99%E8%AF%AD%E4%B9%89%E3%80%81%E5%AE%9A%E5%9C%B0%E5%9D%80%E3%80%81%E9%80%89%E6%96%87%E4%BB%B6%E5%92%8C%E5%AE%9A%E5%8A%A0%E8%BD%BD%E6%97%B6%E6%9C%BA%EF%BC%9F)。

### 页面慢或点不动时，先查哪一段

| 现象 | 先查的阶段 |
|---|---|
| 首个 HTML 字节迟迟不到 | 重定向链、Service Worker 与缓存命中、连接建立、服务端响应 |
| HTML 已到，主要内容仍迟迟不出现 | 渲染阻塞的 CSS 和脚本、主要内容资源（例如主图）被发现和请求的时机 |
| 页面可见，点“最早优先”没反应 | 先确认 `/reports.js` 已求值、处理器已注册、按钮已启用；再查主线程上的其他工作是否拖住了事件处理 |
| 内容出现后位置跳动 | 图片和字体的尺寸与到达时机、后插入的内容 |

同一个“首屏慢”可能来自服务器响应、资源发现或渲染，先沿依赖关系定位是哪一段，再决定改请求、脚本、布局还是绘制。指标和工具见[用户觉得慢时，怎样从指标走到证据？](#55.%20%E7%94%A8%E6%88%B7%E8%A7%89%E5%BE%97%E6%85%A2%E6%97%B6%EF%BC%8C%E6%80%8E%E6%A0%B7%E4%BB%8E%E6%8C%87%E6%A0%87%E8%B5%B0%E5%88%B0%E8%AF%81%E6%8D%AE%EF%BC%9F)。如果页面由框架在服务端渲染，客户端还要做 hydration (水合)才能接上交互，那是可交互线上额外的一段，见[Next.js App Router 怎样把服务端渲染、缓存和客户端交互分开？](#41.%20Next.js%20App%20Router%20%E6%80%8E%E6%A0%B7%E6%8A%8A%E6%9C%8D%E5%8A%A1%E7%AB%AF%E6%B8%B2%E6%9F%93%E3%80%81%E7%BC%93%E5%AD%98%E5%92%8C%E5%AE%A2%E6%88%B7%E7%AB%AF%E4%BA%A4%E4%BA%92%E5%88%86%E5%BC%80%EF%BC%9F)。

### 点击之后：处理器何时运行，画面何时更新

到这里，页面已经可见，`/reports.js` 已注册处理器并启用了按钮。用户点“最早优先”时，处理器同步重建列表、切换 `aria-pressed`；它返回时 DOM 已是 April → May，但屏幕上仍可能是上一帧，要等浏览器的下一次渲染机会才更新。

下一章从同一个已启用的按钮出发。如果点击到达时主线程正忙，处理器什么时候轮得到？改好的 DOM 又要等什么才能出现在屏幕上？先看[事件循环怎样安排任务、微任务和渲染？](#2.%20%E4%BA%8B%E4%BB%B6%E5%BE%AA%E7%8E%AF%E6%80%8E%E6%A0%B7%E5%AE%89%E6%8E%92%E4%BB%BB%E5%8A%A1%E3%80%81%E5%BE%AE%E4%BB%BB%E5%8A%A1%E5%92%8C%E6%B8%B2%E6%9F%93%EF%BC%9F)。

> [!info]- 来源
> - **URL 分量、片段与 origin（“浏览器先从 URL 里读出什么”）。** [RFC 3986 §3.5 Fragment](https://www.rfc-editor.org/rfc/rfc3986.html#section-3.5)：片段标识主资源中的次级内容；[WHATWG URL Standard，origin](https://url.spec.whatwg.org/#origin)，Living Standard，核对日期：2026-11-11。
> - **HTML 来源链（“HTML 从哪里来”）。** 活动 Service Worker 的 fetch 处理：[Service Workers Editor’s Draft（2026-10-29），Handle Fetch 算法](https://w3c.github.io/ServiceWorker/#handle-fetch)；[WHATWG Fetch Standard，HTTP-network-or-cache fetch](https://fetch.spec.whatwg.org/#http-network-or-cache-fetch)；新鲜缓存复用与验证：[RFC 9111 §4.2](https://www.rfc-editor.org/rfc/rfc9111.html#section-4.2) 与 [§4.3](https://www.rfc-editor.org/rfc/rfc9111.html#section-4.3)；重定向：[RFC 9110 §15.4](https://www.rfc-editor.org/rfc/rfc9110.html#section-15.4)；域名解析：[RFC 1034 §§3.1–3.2](https://www.rfc-editor.org/rfc/rfc1034.html#section-3.1) 与 [RFC 1035](https://www.rfc-editor.org/rfc/rfc1035.html)；HTTP/2 连接复用：[RFC 9113 §9.1.1](https://www.rfc-editor.org/rfc/rfc9113.html#section-9.1.1)；TLS 1.3 握手与证书认证：[RFC 8446 §§2、4.4.2–4.4.3](https://www.rfc-editor.org/rfc/rfc8446.html#section-4.4.3)。核对日期：2026-11-11。
> - **渐进解析与预扫描（“边下载边解析”）。** [WHATWG HTML，Parsing HTML documents](https://html.spec.whatwg.org/multipage/parsing.html) 与 [Speculative HTML parsing](https://html.spec.whatwg.org/multipage/parsing.html#speculative-html-parsing)，Living Standard（2026-11-11 更新）；推测获取的具体时机依实现而异。核对日期：2026-11-12。
> - **样式表阻塞渲染与阻塞脚本（“哪些 CSS 会挡住首帧”）。** [WHATWG HTML，link type stylesheet](https://html.spec.whatwg.org/multipage/links.html#link-type-stylesheet) 与 [render-blocking mechanism](https://html.spec.whatwg.org/multipage/dom.html#render-blocking-mechanism)：解析器创建的 stylesheet link 可能渲染阻塞，处理时检查 `media` 匹配；[interactions of styling and scripting](https://html.spec.whatwg.org/multipage/semantics.html#interactions-of-styling-and-scripting)：阻塞脚本的样式表集合及其条件。Living Standard（2026-11-11 更新），核对日期：2026-11-12。
> - **六种脚本调度（“脚本的六种调度方式”）。** [WHATWG HTML，script processing model](https://html.spec.whatwg.org/multipage/scripting.html#script-processing-model)，Living Standard（2026-11-11 更新）：外部/内联脚本、解析器阻塞脚本、defer 与模块列表、async 集合、非解析器插入脚本的 force-async 行为。核对日期：2026-11-12。
> - **readyState、DOMContentLoaded 与 load（“readyState、DOMContentLoaded 和 load 各保证什么”“晚到的脚本”）。** [WHATWG HTML，The end](https://html.spec.whatwg.org/multipage/parsing.html#the-end)：解析结束、延后脚本队列、DOMContentLoaded 与窗口 load 事件；[Reporting document loading status](https://html.spec.whatwg.org/multipage/dom.html#reporting-document-loading-status)：`loading`/`interactive`/`complete` 与 `readystatechange`。Living Standard（2026-11-11 更新），核对日期：2026-11-12。顶层 `await` 与模块异步求值：[ECMAScript 2027，Module evaluation](https://tc39.es/ecma262/#sec-moduleevaluation)，核对日期：2026-11-12。
> - **引擎组件实例。** [V8](https://v8.dev/)、[JavaScriptCore](https://docs.webkit.org/Deep%20Dive/JSC/JavaScriptCore.html)、[SpiderMonkey](https://firefox-source-docs.mozilla.org/js/)；[Blink](https://www.chromium.org/blink/)、[WebKit](https://webkit.org/)、[Gecko](https://firefox-source-docs.mozilla.org/overview/gecko.html)。核对日期：2026-11-11。
## 2. 事件循环怎样安排任务、微任务和渲染？

上一章的报表页已经显示 May → April，`/reports.js` 也已在工具栏 `#sort-controls` 上注册点击处理器并启用按钮。点“最早优先”会把两行改成 April → May，同时切换按钮的 `aria-pressed`。这一步沿用[前一章的实现](#1.%20%E6%89%93%E5%BC%80%E4%B8%80%E4%B8%AA%20URL%20%E5%90%8E%EF%BC%8C%E9%A1%B5%E9%9D%A2%E6%80%8E%E6%A0%B7%E5%8F%98%E5%BE%97%E5%8F%AF%E8%A7%81%E5%8F%88%E5%8F%AF%E4%BA%A4%E4%BA%92%EF%BC%9F)，地址仍是 `/reports/42?sort=recent#summary`。

按钮已经启用，点击仍可能等一段时间才生效。同步处理器开始前要等调度，改好 DOM 后还要等画面更新。HTML 定义的 event loop (事件循环)协调窗口中的任务与渲染，本章沿着一次点击看这两段等待分别发生在哪里。

### 一次点击要跨过哪些调度边界

一次点击经过三处交接。

1. **从输入到开始处理。** 用户点击后，浏览器把分发点击安排成一个 task (任务)。当前工作结束、点击任务被选中后，处理器才开始。
2. **从修改 DOM 到结束分发。** 处理器同步改好两行。若它还安排了 microtask (微任务)，例如已兑现 Promise 的后续回调，浏览器会在检查点处理这些延续。检查点可能出现在同一任务的两次监听器调用之间，也会出现在任务结束时。
3. **从新 DOM 到新画面。** 浏览器要在后续的更新渲染任务中把 DOM 变化画出来。`requestAnimationFrame` 可以把动画写入安排在这轮的样式和布局之前。

### task 与 task source：下一项工作从哪里选

如果所有工作共用一条先进先出队列，用户点击就得排在此前到达的一长串计时器后面。HTML 给浏览器留了按类别分开调度的空间。task source (任务源)给任务标明类别，例如用户交互、计时器和更新渲染。一次点击的分发和一次到期的计时器回调各是一项任务。

每个任务源对应一个 task queue (任务队列)，同一个队列也可以接收多个来源的任务。事件循环先选一个有可运行任务的队列，再取其中最早的可运行任务。浏览器可以优先选用户交互所在的队列，跨队列的选择由实现决定。即使点击被优先选中，也得等正在执行的任务做完。

例如，点击到达时主线程正跑一段长脚本，浏览器可以先安排点击任务，处理器仍要等那段脚本返回、相关微任务处理完、点击任务被选中。

### 渲染机会：画面更新也要排队

渲染也有两个时刻。浏览器根据屏幕刷新、页面可见性和性能等条件判断有没有 rendering opportunity (渲染机会)，有机会时可以安排更新渲染任务。规范允许这一步与事件循环主步骤并行发生。因此长脚本运行期间仍可能出现渲染机会，已排入的更新任务要等循环选中才能真正运行。

更新渲染任务和其他任务一样要参与队列选择。若计时器任务和渲染任务都已可运行、又在同一个队列里，先取较早入队的那个；若在不同队列，选哪个由用户代理决定。因此规范不保证每次点击之后立刻更新画面。

已选中的渲染任务也可以跳过某份文档。例如该文档在这一轮没有渲染机会，或者没有待执行的 `requestAnimationFrame` 回调，且浏览器判断更新对画面没有影响。

### 微任务检查点

一项点击任务可以依次调用多个监听器。要知道第一个监听器安排的 Promise 回调会在第二个监听器之前还是之后执行，先要弄清微任务队列怎样排空，再看浏览器在哪里停下来检查这个队列。

#### 微任务按什么顺序运行

例如，对已兑现的 Promise 调用 `.then()` 会安排一个 reaction (处理函数)。ECMAScript 把执行它这件事定义为 Promise job (Promise 作业)，浏览器把这个作业接进微任务队列。`queueMicrotask()` 则直接往同一个队列放回调。两者都得等当前同步代码让出调用栈。

下面的例子里，一个微任务在运行时又排入另一个微任务：

```javascript
console.log("start");
setTimeout(() => console.log("timer task"), 0);
Promise.resolve().then(() => {
  console.log("Promise reaction");
  queueMicrotask(() => console.log("queued by reaction"));
});
queueMicrotask(() => console.log("queued microtask"));
console.log("end");
```

输出顺序是 `start`、`end`、`Promise reaction`、`queued microtask`、`queued by reaction`，之后才是 `timer task`。推演如下：

1. 同步代码依次输出 `start`、`end`，期间登记了一个计时器、入队了 Promise reaction，又入队了 `queued microtask`。此时微任务队列是 `[reaction, queued microtask]`。
2. 脚本结束、调用栈变空，进入微任务检查点。先运行 reaction，它输出后把 `queued by reaction` 排到队尾，队列变成 `[queued microtask, queued by reaction]`。
3. 检查点不会因为某个微任务返回就结束，而是一直取到队列为空，所以接着运行剩下两项。
4. 计时器回调是一个独立的任务，要等延迟到期、并被事件循环选中后才运行。

#### 两个入口：任务结束时，以及调用栈变空时

浏览器自己派发事件时，可以调用一个监听器、收回控制权，再调用下一个。监听器返回后往外看，如果还有一层 JavaScript 在运行，比如调用这次派发的外层脚本，JavaScript 调用栈就还没空。

- **任务结束时。** 整项工作做完，浏览器排空微任务，再选下一项任务。
- **回调返回且调用栈变空时。** 浏览器从 JavaScript 回调收回控制权，弹出这次执行的上下文。如果栈空，就先排空微任务，再回到当前任务的下一步，例如继续分发事件。

两处用的是同一个排空算法。图中左边的实线回到“选任务”，右边的虚线回到“当前任务”。右边的清理是规范对一次回调退出的两个步骤，触发检查的是脚本清理后栈是否已空。排空过程中若再次碰到检查点，防重入标志让原来的排空过程继续处理队列。

![用户输入、计时器与渲染机会怎样成为候选任务，两个微任务检查点分别回到任务选择和当前任务](../../frontend/browser/resources/event-loop-task-selection.svg)

#### 报表点击中的检查点

仍用用户实际点击“最早优先”这一次操作。为了看清检查点，在排序监听器 A 里加上刚才的微任务和计时器，再加一个只记日志的监听器 B，排在 A 之后。

A 返回时，DOM 已按 April → May 排好，两个按钮的 `aria-pressed` 也已互换，画面还要等渲染。下图对照两种点击在 A 返回时的调用栈，说明为什么 B 会排在微任务前面或后面。

~~~mermaid
%%{init: {"flowchart": {"rankSpacing": 32, "nodeSpacing": 34, "wrappingWidth": 300}}}%%
flowchart TD
  A["监听器 A 更新 DOM、排入微任务后返回"] --> S{"调用栈<br/>为空吗？"}
  S -->|"浏览器派发，栈已空"| M1["在同一次点击任务内<br/>排空微任务"]
  M1 --> B1["恢复事件分发，运行 B"]
  S -->|"脚本调用 .click()，栈未空"| B2["继续事件分发，运行 B"]
  B2 --> C[".click() 返回<br/>外层脚本继续运行"]
  C --> M2["外层脚本结束，栈变空<br/>排空微任务"]
  B1 --> T["当前任务结束<br/>再次检查微任务队列"]
  M2 --> T
~~~

两条路径都按前例的入队顺序运行 A 安排的微任务。实际点击时，B 返回后也经过检查点。本例 B 只记日志，此时微任务队列已空。当前任务结束后，渲染任务和计时器任务谁先执行仍取决于队列选择。

#### 脚本调用 `.click()` 时为什么不同

`element.click()` 在调用它的脚本内同步分发事件，因此分发过程中这个调用者始终在栈上。测试里用 `.click()` 模拟点击、又依赖微任务时序的代码，可能观察到与真实点击不同的顺序。

### 计时器：`setTimeout(0)` 与已兑现的 Promise 各等什么

**延迟是下限，不是准点。** `setTimeout(fn, ms)` 登记一个计时器，延迟到期后才把回调作为任务排入计时器任务源。到期之后，任务还要等当前任务结束、等事件循环选中它。所以 `ms` 是最早可运行的时间，实际运行只会更晚。规范还在两处允许更晚：

- 嵌套层级超过 5 层的计时器（计时器回调里再登记计时器，层层嵌套），延迟小于 4 ms 时按 4 ms 处理。
- 用户代理可以再额外等待一段由实现决定的时间。浏览器借此对后台标签页、省电模式下的计时器节流。

**`setTimeout(fn, 0)` 只是安排一个之后的任务。** 它不会在当前同步代码中途切走，也不保证排在下一次渲染更新之前或之后。

**已兑现 Promise 的延续留在微任务里。** 如果在一段长计算的每一批末尾写 `await Promise.resolve()`，下一批就会排进微任务队列。检查点会把后续再追加的批次也一并跑完，输入和渲染仍在等下一次任务选择。若等待的是一个尚未完成的请求 Promise，延续要等它兑现或拒绝才入队。

**真正的让出。** 一段有界计算要给输入和渲染让路，可以拆成多个后续任务（例如每批处理一部分后用 `setTimeout` 安排下一批），交给 Web Worker，或使用框架提供、目标环境支持的调度机制。React 等框架的调度器也建立在这些宿主机制之上，不是 HTML 规范的任务源。50,000 行排序这类计算怎样分块或移进 Worker，见[用户觉得慢时，怎样从指标走到证据？](#55.%20%E7%94%A8%E6%88%B7%E8%A7%89%E5%BE%97%E6%85%A2%E6%97%B6%EF%BC%8C%E6%80%8E%E6%A0%B7%E4%BB%8E%E6%8C%87%E6%A0%87%E8%B5%B0%E5%88%B0%E8%AF%81%E6%8D%AE%EF%BC%9F)。

**按回调次数计时会漂移。** `setInterval(fn, 1000)` 的回调可能晚到。比如主线程忙了两秒，倒数只执行了一次回调，如果只减一秒，显示就会落后。下面用 `performance.now()` 的毫秒数记下 5 秒后的截止时刻，每 250 ms 尝试刷新一次显示。一次回调若在 2.2 秒时运行，剩余 2.8 秒，向上取整就显示 3。

```javascript
const deadline = performance.now() + 5000;
const timer = setInterval(() => {
  const remaining = Math.max(0, Math.ceil((deadline - performance.now()) / 1000));
  render(remaining); // render 是应用自己的显示函数
  if (remaining === 0) clearInterval(timer);
}, 250);
```

`clearTimeout()`/`clearInterval()` 只能阻止尚未开始运行的回调；回调一旦开始，清除计时器撤销不了它已经做的事。异步回调用 `setInterval` 轮询时，上一次请求还没结束下一次就可能开始，这类重叠和取消问题见[取消、超时和并发上限各自停得住什么？](#28.%20%E5%8F%96%E6%B6%88%E3%80%81%E8%B6%85%E6%97%B6%E5%92%8C%E5%B9%B6%E5%8F%91%E4%B8%8A%E9%99%90%E5%90%84%E8%87%AA%E5%81%9C%E5%BE%97%E4%BD%8F%E4%BB%80%E4%B9%88%EF%BC%9F)。

### `requestAnimationFrame`：把写入对齐到渲染更新

用 `setInterval(fn, 16)` 逐次移动元素，计时器每到期就争取运行，即使这时没有新帧可画。刷新节奏不一样或主线程忙时，有的写入会挤在同一帧前。动画需要的是每当浏览器准备更新画面时，按已过去的时间写一次位置。普通轮询仍按时间触发，需要用计时器。

`requestAnimationFrame(callback)`（rAF）把回调登记到文档的动画帧回调列表。它既不是独立任务，也不是微任务：用户代理选中更新渲染任务后，HTML 在这一轮常规样式和布局更新**之前**依次运行这些回调。页面有渲染机会、用户代理又没有跳过更新时，动画相关的写入就和这次更新对齐。普通 DOM 修改不需要 rAF，也会在后续更新渲染中反映出来。

rAF 回调同样经过回调清理和脚本清理：回调返回、栈变空时，在同一个渲染任务里排空微任务，然后回到更新渲染算法，继续运行下一个 rAF 回调，最后才做样式和布局。所以 rAF 回调里排入的 Promise reaction 会在本轮样式与布局之前执行，但不会多得一次输入处理或绘制机会。

rAF 的调用频率跟随渲染机会，不是固定的 60 Hz 计时器；页面隐藏或被节流时，回调可能推迟。回调收到的时间戳适合计算动画经过的时间。回调里的大量计算仍会拖慢本轮渲染；在里面读几何值还可能触发同步布局，把读写放进 rAF 并不保证只做合成。为什么读几何值会强制布局，见[DOM 改动后浏览器重做了什么，读几何值为什么会卡住脚本？](#5.%20DOM%20%E6%94%B9%E5%8A%A8%E5%90%8E%E6%B5%8F%E8%A7%88%E5%99%A8%E9%87%8D%E5%81%9A%E4%BA%86%E4%BB%80%E4%B9%88%EF%BC%8C%E8%AF%BB%E5%87%A0%E4%BD%95%E5%80%BC%E4%B8%BA%E4%BB%80%E4%B9%88%E4%BC%9A%E5%8D%A1%E4%BD%8F%E8%84%9A%E6%9C%AC%EF%BC%9F)。

> [!example] 实例：两次本机 trace（headless Chrome 157.0.8103.50，CDP）
> 测试页给点击监听器 A 加上微任务、两个动画帧回调和一个计时器。第一个动画帧回调 rAF A 再登记一项微任务。点击监听器 B 只记日志。
>
> - 用 CDP `Input.dispatchMouseEvent` 模拟鼠标输入：`click A → promise microtask → queueMicrotask → microtask queued by promise → click B → rAF A → microtask from rAF A → rAF B → timer task`。
> - 在同步脚本里调用 `button.click()`：`click A → click B → outer end → promise microtask → queueMicrotask → microtask queued by promise → timer task → rAF A → microtask from rAF A → rAF B`。
>
> 对照时先找 `click B`。一次是在点击 A 的微任务之后，另一次是在外层脚本结束前。两次运行里，rAF A 的微任务都在 rAF B 前。渲染与计时器的相对顺序是各次运行的调度结果。

### `requestIdleCallback`：只放可推迟的小块工作

例如报表已经可用，页面还想在后台预先整理搜索索引。用 `setTimeout` 分片可以在批次之间让出，但回调到期时仍可能赶上用户点击前的忙碌时段。空闲回调把“什么时候合适”交给浏览器，应用仍负责控制每块大小。索引可以晚点完成时才这样做。有明确业务时限的操作要自己保证进度。

`requestIdleCallback(callback, { timeout })` 让用户代理在它认为空闲时运行低优先级工作。浏览器窗口的事件循环只在没有可运行任务时才开始空闲期；空闲期何时开始、有多长都由用户代理决定，页面忙或隐藏时，回调可能很久都不运行。

- `deadline.timeRemaining()` 估计此时还剩多少毫秒。回调一旦开始，执行超过这个时长也会继续占用主线程，所以每次只做可控的一小块。
- 传了正数 `timeout` 后，一直等不到空闲期的回调可以改由超时任务执行。到期后还要等入队并被选中。回调通过 `deadline.didTimeout` 知道自己是因超时运行的。

```javascript
function runIdleSlice(deadline) {
  if (!workQueue.length) return;
  if (deadline.didTimeout || deadline.timeRemaining() > 0) {
    processNext(workQueue.shift()); // processNext 只处理一个有界项目
  }
  if (workQueue.length) requestIdleCallback(runIdleSlice, { timeout: 2000 });
}

requestIdleCallback(runIdleSlice, { timeout: 2000 });
```

`workQueue` 存的是待整理的索引项，`processNext` 每次只处理一项。有空闲时间或等到了超时任务，就做一项，队列还有内容时再安排下一批。每次登记的 2 秒只管该次回调的等待。使用前先检测能力，环境不支持时可以退回普通任务分片。

### 在 Node.js 里该查哪套调度规则

在 Node.js 中跑脚本时，计时器、I/O 和 `setImmediate()` 要看 libuv 的调度阶段，另有 `process.nextTick()` 队列。CommonJS 和 ES 模块顶层运行时，`nextTick` 与 Promise 微任务的相对顺序也可能不同。若要复现本章的 DOM 点击和渲染时机，测试应在浏览器窗口运行。服务端的调度见[Node.js 的事件循环怎样安排计时器、I/O 回调和微任务？](../../engineering-foundations/runtime/node-event-loop-and-microtasks.md)。

### 处理器返回之后，下一步是什么

浏览器选中点击任务后，才轮到应用写入 DOM。已入队的微任务在相应的检查点运行。画面还要等更新渲染任务把 April → May 画出来。下一章回到处理器正在运行的那一刻，接过 `oldest` 这个值，先看[怎样找到工具栏和报表行、把它们改成想要的状态](#3.%20%E6%80%8E%E6%A0%B7%E6%9F%A5%E8%AF%A2%E5%92%8C%E4%BF%AE%E6%94%B9%20DOM%EF%BC%8C%E6%89%8D%E6%8B%BF%E5%88%B0%E5%B9%B6%E6%94%B9%E5%88%B0%E9%A2%84%E6%9C%9F%E7%9A%84%E8%8A%82%E7%82%B9%EF%BC%9F)。

Promise 本身怎样传递值和失败，见[Promise 和 async 函数怎样传递值和失败？](#27.%20Promise%20%E5%92%8C%20async%20%E5%87%BD%E6%95%B0%E6%80%8E%E6%A0%B7%E4%BC%A0%E9%80%92%E5%80%BC%E5%92%8C%E5%A4%B1%E8%B4%A5%EF%BC%9F)。

> [!info]- 来源
> - **任务源、任务队列、任务选择与渲染机会（“task 与 task source”“渲染机会”）。** [WHATWG HTML §8.1.7 Event loops](https://html.spec.whatwg.org/multipage/webappapis.html#event-loops)，Living Standard，核对日期：2026-11-11；对照 §8.1.7.1 Definitions（任务源怎样映射到任务队列、不同来源可合并）、§8.1.7.2 Queuing tasks 与 [§8.1.7.3 Processing model](https://html.spec.whatwg.org/multipage/webappapis.html#event-loop-processing-model)（从所选队列取最早的可运行任务、任务结束后的微任务检查点、渲染机会在并行步骤中排入 rendering task source、跳过更新的条件）。用户交互优先的例子只是实现自由度示意。
> - **监听器调用、回调清理与空栈检查点（“两个入口”“报表点击中的检查点”“.click()”）。** [WHATWG DOM inner invoke](https://dom.spec.whatwg.org/#concept-event-listener-inner-invoke) 用 Web IDL [§3.11 call a user object's operation](https://webidl.spec.whatwg.org/#call-a-user-objects-operation) 调用事件监听器；rAF 回调走 [§3.12 invoke a callback function](https://webidl.spec.whatwg.org/#invoke-a-callback-function)。两条返回路径依次运行 `clean up after running a callback` 与 [WHATWG HTML §8.1.4.4 clean up after running script](https://html.spec.whatwg.org/multipage/webappapis.html#clean-up-after-running-script)，后者在执行上下文栈为空时调用 [§8.1.7.3 perform a microtask checkpoint](https://html.spec.whatwg.org/multipage/webappapis.html#perform-a-microtask-checkpoint)（含防重入标志）。Living Standard，核对日期：2026-11-11。
> - **Promise reaction 与微任务队列（“微任务按什么顺序运行”）。** [ECMAScript 2026 §27.2.1.8 TriggerPromiseReactions](https://tc39.es/ecma262/2026/#sec-triggerpromisereactions) 与 [§9.5.5 HostEnqueuePromiseJob](https://tc39.es/ecma262/2026/#sec-hostenqueuepromisejob)：按调用顺序运行 Promise job；[WHATWG HTML §8.1.6.6.4 HostEnqueuePromiseJob](https://html.spec.whatwg.org/multipage/webappapis.html#hostenqueuepromisejob) 接入宿主队列；[§8.8 Microtask queuing](https://html.spec.whatwg.org/multipage/timers-and-user-prompts.html#microtask-queuing)：`queueMicrotask()` 使用同一微任务队列。Living Standard，核对日期：2026-11-11。
> - **计时器语义（“计时器”）。** [WHATWG HTML §8.6 Timers，timer initialization steps](https://html.spec.whatwg.org/multipage/timers-and-user-prompts.html#timers)，Living Standard：超时表示最早可运行时间，嵌套层级大于 5 且超时小于 4 ms 时取 4 ms，用户代理可额外等待实现定义的时间；回调作为 timer task source 上的任务排入。核对日期：2026-11-12。
> - **rAF 与更新渲染（“requestAnimationFrame”）。** [WHATWG HTML §8.12 run the animation frame callbacks](https://html.spec.whatwg.org/multipage/imagebitmap-and-animations.html#run-the-animation-frame-callbacks) 与 [§8.1.7 update the rendering](https://html.spec.whatwg.org/multipage/webappapis.html#update-the-rendering)：动画帧回调在样式与布局更新之前运行。Living Standard，核对日期：2026-11-11。
> - **空闲回调（“requestIdleCallback”）。** [W3C requestIdleCallback() Working Draft，2025-05-21，§§2、4.1、4.3、5](https://www.w3.org/TR/requestidlecallback/)：用户代理决定的空闲期、deadline 与超时回调；[WHATWG HTML §8.1.7.3 Processing model](https://html.spec.whatwg.org/multipage/webappapis.html#event-loop-processing-model)：窗口事件循环在没有可运行任务时才启动空闲期。核对日期：2026-11-11。
> - **Node 的宿主调度。** [Node.js v26.13.0 Event Loop](https://nodejs.org/learn/asynchronous-work/event-loop-timers-and-nexttick) 的 libuv 阶段，[process.nextTick() 与 queueMicrotask()](https://nodejs.org/api/process.html#when-to-use-queuemicrotask-vs-processnexttick) 的 nextTick 队列和 CommonJS/ES 模块排序差异。
> - **本机 trace（实例 callout）。** headless Chrome 157.0.8103.50，经 CDP `Input.dispatchMouseEvent` 模拟一次鼠标输入，另一次在同步脚本中调用 `button.click()`，记录见 callout；控制台例子以同一语句块重放（只给 `console.log` 包了一层记录器）。改写时另在 Node.js v26.13.1 复跑控制台例子，顺序一致。
## 3. 怎样查询和修改 DOM，才拿到并改到预期的节点？

事件循环选中点击任务后，处理器拿到排序值 `oldest`，就可以改动内存中的 Document Object Model (DOM，文档对象模型)。报表页的最小脚本会为 April、May 新建两行。本章要做到同样的排序和按钮状态更新，同时保留原来的行节点。为此先要找到正确的节点，再决定各类数据该写到哪里。

### 本章用到的报表页片段

从按钮启用、第一次点击之前的状态开始。下面只保留排序相关的 HTML。两行沿用 [初始报表](#1.%20%E6%89%93%E5%BC%80%E4%B8%80%E4%B8%AA%20URL%20%E5%90%8E%EF%BC%8C%E9%A1%B5%E9%9D%A2%E6%80%8E%E6%A0%B7%E5%8F%98%E5%BE%97%E5%8F%AF%E8%A7%81%E5%8F%88%E5%8F%AF%E4%BA%A4%E4%BA%92%EF%BC%9F)的 `data-id` 和 `data-date`，新增的 `class="sort-label"` 便于下一章单独监听按钮里面的文字元素。

~~~html
<h1 id="summary">Recent reports</h1>
<div id="sort-controls">
  <button type="button" data-sort="recent" aria-pressed="true">
    <span class="sort-label">Most recent</span>
  </button>
  <button type="button" data-sort="oldest" aria-pressed="false">
    <svg width="16" height="16" viewBox="0 0 16 16"
         aria-hidden="true">
      <path d="M8 13V3m-4 4 4-4 4 4" fill="none" stroke="currentColor"
            stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" />
    </svg>
    <span class="sort-label">Oldest first</span>
  </button>
</div>
<ol id="reports">
  <li data-id="r-104" data-date="2026-05-01">May report</li>
  <li data-id="r-103" data-date="2026-04-01">April report</li>
</ol>
~~~

“最早优先”（Oldest first）按钮里有一个 SVG 箭头和一段文字。文字已说明用途，因此用 `aria-hidden="true"` 对辅助技术隐藏箭头。报表排序的示例从这段 HTML 开始。用其他标记演示的片段各自独立运行。

### DOM 树里有哪些节点？

如果用 `firstChild` 找第一行报表，拿到的其实是 `<ol>` 起始标签后的换行和缩进。DOM 是节点树，元素、文字和注释都有自己的节点。元素的 attribute (属性)也有对应的 `Attr` 对象，由元素持有。

| `nodeType` | 节点 | 例子 |
|---:|---|---|
| 1 | Element (元素) | `<ol>`、`<li>`、`<button>` |
| 2 | Attr (属性) | `id="reports"`，附在 `ol` 上 |
| 3 | Text (文本) | `May report` |
| 8 | Comment (注释) | 例如在按钮前加的 `<!-- 排序控件 -->` |
| 9 | Document (文档) | `document` 本身 |

如果目标是标签对应的元素，选“只看元素”这一列。需要检查空白和注释时，再用能读取所有节点的 API。

| 问题 | 看所有节点 | 只看元素 | 差别出现在哪里 |
|---|---|---|---|
| 父节点 | `parentNode` | `parentElement` | `<html>` 的 `parentNode` 是 Document，`parentElement` 是 `null` |
| 第一个子节点 | `firstChild` | `firstElementChild` | 示例中 `<ol>` 的 `firstChild` 是缩进，`firstElementChild` 是 May 行 |
| 下一个兄弟 | `nextSibling` | `nextElementSibling` | 从 May 行找 April 行要用后者 |
| 全部子节点 | `childNodes` | `children` | 前者含文本和注释 |

拿到节点后，`nodeName` 读节点名，元素另外有 `tagName`。例如 May 行的文字节点可以从 `nodeValue` 读出 `"May report"`，对整行元素读 `nodeValue` 则得到 `null`。要直接读元素里的整段文字，用后文的 `textContent`。

### 用选择器查询：拿到一个、拿到全部，或者拿到 null

已知唯一 ID 时，直接用 `getElementById()` 查元素，找不到得到 `null`。报表里的排序按钮没有独立 ID，需要同时检查标签、`data-sort` 与所属容器。可以逐个读属性，也可以把条件写成 CSS 选择器。`querySelector()` 返回第一个匹配的元素或 `null`。`querySelectorAll()` 返回由匹配元素组成的 `NodeList`，没有匹配项时长度为 0。传入无效的 CSS 选择器时，这两个选择器 API 都抛出 `SyntaxError`。

先拿到容器，再在容器内部查询。这样即使页面别处也增加了“最早优先”按钮，脚本仍会找到报表自己的控件。

~~~javascript
const controls = document.getElementById("sort-controls");
const reports = document.getElementById("reports");
const oldest = controls?.querySelector('button[data-sort="oldest"]') ?? null;
const rows = reports?.querySelectorAll(":scope > li[data-date]") ?? [];
~~~

`button[data-sort="oldest"]` 同时匹配标签名和属性值。`:scope` 指这次查询的起点 `#reports`，`>` 限定为它的直接子元素。可选链 `?.` 在容器不存在时跳过查询，`??` 提供后备值。这样 `oldest` 可用 `null` 判断找不到，`rows` 则始终可以遍历，初始页面会按顺序得到 May 和 April 两个元素。

`document.documentElement` 是 `<html>`，`document.body` 是 `<body>`。脚本若在解析器读到 `<body>` 之前运行，`document.body` 可能还是 `null`；报表页的模块脚本在解析结束后才求值，不受影响。

### 集合有两个维度：含什么节点、会不会跟着变

现在拿到了两行。如果紧接着把 May 移出文档，刚才得到的集合会不会少一个成员？选集合 API 时要看两个条件，查询覆盖哪些节点，以及改树后名单是否跟着变。

| 来源 | 返回类型 | 包含什么 | 查询后 DOM 改变时 |
|---|---|---|---|
| `element.children` | `HTMLCollection` | 直接子元素 | 实时反映当前树 |
| `getElementsByClassName()`、`getElementsByTagName()` | `HTMLCollection` | 匹配的后代元素，含更深层 | 实时反映当前树 |
| `element.childNodes` | `NodeList` | 元素、文本、注释等直接子节点 | 实时反映当前树 |
| `element.querySelectorAll()` | `NodeList` | 匹配的元素 | 保持查询时的成员 |

只看类型判断不了是否实时：`childNodes` 和 `querySelectorAll()` 的结果都是 `NodeList`，前者实时，后者静态。两种集合都不是数组，没有 `map()`、`sort()`；`Array.from()` 把当前成员的引用复制进一个新数组。

“静态”只固定成员名单，不冻结节点本身：名单里的节点被移出文档后，引用还在，但它的 `isConnected` 变成 `false`。“实时”也只描述每次读取看到的成员，不规定浏览器内部多久重算一次。

### 边遍历边删除，为什么会漏掉一行？

报表要显示一批新结果时，代码常先清空旧行。如果按递增索引遍历实时集合并逐个删除，就会漏删。

> [!example] 正向删除实时集合会留下 r2
> 用一个独立的三行列表演示。多放一行，是为了能看到删掉第一行后，原来的第三行怎样顶到了下一次要删除的索引上。
>
> ~~~html
> <ul id="old-rows">
>   <li class="report" id="r1">报告 1</li>
>   <li class="report" id="r2">报告 2</li>
>   <li class="report" id="r3">报告 3</li>
> </ul>
> ~~~
>
> ~~~javascript
> const list = document.querySelector("#old-rows");
> const liveRows = list.children;
> const queriedRows = list.querySelectorAll(":scope > .report");
>
> for (let i = 0; i < liveRows.length; i += 1) {
>   liveRows[i].remove();
> }
> // 列表里还剩 r2。
> // queriedRows 仍有 3 个成员；queriedRows[0].isConnected 为 false。
> ~~~
>
> 沿图看橙框所对应的索引。第一次删除让 `r2` 前移到索引 0，循环的 `i` 却加到了 1，第二次删的便是 `r3`。
>
> ![正向删除实时集合的三步索引变化，以及静态查询仍保留三个节点引用](../../frontend/browser/resources/dom-collections-live-static.svg)
>
> 这时再插入新结果，旧的 `r2` 就会和新行一起显示。静态的 `queriedRows` 仍引用三个节点，其中 `r1`、`r3` 已不在文档里。

要删尽眼前的这些行，可以先固定成员名单，也可以倒着走索引，让未处理的行留在原索引。若本来就要清掉全部子节点，`list.replaceChildren()` 可以一次清空。

~~~javascript
// 两种写法二选一，都从同一份初始列表开始。
for (const row of Array.from(liveRows)) row.remove();

for (let i = liveRows.length - 1; i >= 0; i -= 1) {
  liveRows[i].remove();
}
~~~

规律是：实时集合回答“DOM 现在有哪些成员”，静态结果适合对查询那一刻确定的成员逐个操作。一边改树一边按索引读实时集合，索引就不再指向原来的节点。

### 写文字还是写标记：textContent、innerText、innerHTML

拿到 May 行，先问要写什么。报表名称是文字，即使名称里含 `<b>` 也要原样显示。浏览器还提供了读渲染文本和读写 HTML 结构的接口，各有不同的输入和输出。

| 接口 | 读取 | 赋值 | 报表页上的用途 |
|---|---|---|---|
| `textContent` | 全部后代文本 | 用纯文本替换所有子节点，空字符串会清空子节点 | 写入报表名称 |
| `innerText` | 渲染后的文字：隐藏内容不计入；元素未渲染时退回后代文本 | 字符串里的换行变成 `<br>` | 读写用户看得见的文本 |
| `innerHTML` | 子树的 HTML 字符串 | 把字符串当 HTML 解析 | 只插入可信或已净化的标记 |

~~~javascript
const textDemo = document.createElement("div");
document.body.append(textDemo); // 附加到页面后，innerText 才按渲染文本处理
textDemo.textContent = "<b>May</b>";
const literal = [textDemo.textContent, textDemo.children.length];
textDemo.innerText = "May\nReport";
const visibleLines = [textDemo.innerHTML, textDemo.innerText];
console.log(JSON.stringify({ literal, visibleLines }));
// literal: ["<b>May</b>", 0]
// visibleLines: ["May<br>Report", "May\nReport"]
~~~

`textContent` 把 `<b>` 原样当文字，所以没有生成子元素。第二步改用 `innerText` 赋值，换行就在标记中变成了 `<br>`。报表名称这类纯文本输入用 `textContent`。需要把字符串作为标记解析时，先确认[不可信报表标题怎样安全显示](../../engineering-foundations/services/sessions-and-browser-boundaries.md#%E4%B8%8D%E5%8F%AF%E4%BF%A1%E6%8A%A5%E8%A1%A8%E6%A0%87%E9%A2%98%E6%80%8E%E6%A0%B7%E5%AE%89%E5%85%A8%E6%98%BE%E7%A4%BA%EF%BC%9F)。

### attribute 和 property 什么时候会分开？

首章写了 `button.disabled = false`，DOM 上的 `disabled` 属性也随之消失。标记里的 content attribute (内容属性)在解析后保存在元素上。脚本也可以读写元素对象自己的 DOM property (DOM 对象属性)。property 可以 reflect (反射)对应的 attribute，例如 `button.id` 读写的就是元素上的 `id`。接下来用筛选输入框区分默认值和当前值，再看控件自身的属性怎样影响实际禁用状态。

#### 输入框的 value：默认值与当前值

报表筛选框初始显示 May。应用要能改下次重置时的默认值，同时保留用户正在输入的内容。`input.defaultValue` 反射 `value` attribute，`input.value` 是当前值。用户输入或脚本写入当前值时会设置 dirty value flag (值已修改标记)。标记未设时，修改 attribute 会让当前值跟着默认值一起变。标记设上后，修改 attribute 只会更新默认值。下图用同一个输入框演示两种情况，以及 `form.reset()` 怎样恢复当前值并清除标记。

~~~mermaid
%%{init: {"flowchart": {"rankSpacing": 28, "wrappingWidth": 340}}}%%
flowchart TD
  A["初始或重置后<br/>默认 May · 当前 May · dirty 未设"]
  A -->|"value attribute 改为 April"| B["默认 April · 当前 April · dirty 未设"]
  B -->|"写 input.value 为 Ada"| C["默认 April · 当前 Ada · dirty 已设"]
  C -->|"value attribute 改回 May"| D["默认 May · 当前 Ada · dirty 已设"]
  D -->|"form.reset()"| A
~~~

~~~html
<form id="filter-form">
  <label>筛选报表 <input id="report-filter" value="May"></label>
</form>
~~~

~~~javascript
const filter = document.querySelector("#report-filter");
filter.setAttribute("value", "April"); // 尚未 dirty：当前值跟着变
const beforeEdit = [filter.value, filter.defaultValue];

filter.value = "Ada";                   // 改当前值，标记变为 dirty
filter.setAttribute("value", "May");    // dirty 后只改默认值
const afterEdit = [filter.value, filter.defaultValue];

filter.form.reset();                    // 当前值回到默认值，清除 dirty
const afterReset = [filter.value, filter.defaultValue];
console.log(JSON.stringify({ beforeEdit, afterEdit, afterReset }));
// {"beforeEdit":["April","April"],"afterEdit":["Ada","May"],
//  "afterReset":["May","May"]}
~~~

#### 布尔属性只看存不存在

`disabled` 和 `checked` 是 boolean attribute (布尔属性)。只要 attribute 存在，它就表示真，所以 `setAttribute("disabled", "false")` 仍会禁用按钮。要解除按钮自身的禁用，写 `button.disabled = false` 或 `removeAttribute("disabled")`。

#### 禁用状态还会从 fieldset 继承

如果移除了按钮自己的 `disabled`，它仍然点不动，可以查它所在的 `<fieldset>` (表单字段组)。被禁用的字段组也会禁用组里的控件，控件因此匹配 `:disabled`。该字段组的第一个 `<legend>` 子元素是标题，放在这个标题里的控件不受这层禁用影响。

~~~html
<fieldset disabled>
  <legend>
    <button id="legend-button" type="button">例外位置</button>
  </legend>
  <button id="inherited-button" type="button">受 fieldset 禁用</button>
</fieldset>
<button id="own-button" type="button">自己的 disabled 属性</button>
~~~

~~~javascript
const read = (el) => [el.disabled, el.matches(":disabled")];
const own = document.querySelector("#own-button");
const inherited = document.querySelector("#inherited-button");
const legendButton = document.querySelector("#legend-button");

own.setAttribute("disabled", "false");
const ownAttribute = read(own);
own.disabled = false;
const afterClearingOwn = read(own);
inherited.disabled = false;

console.log(JSON.stringify({
  ownAttribute, afterClearingOwn,
  inherited: read(inherited), firstLegend: read(legendButton),
}));
// ownAttribute: [true, true]; afterClearingOwn: [false, false]
// inherited: [false, true]; firstLegend: [false, false]
~~~

| 控件状态 | `disabled` | `matches(":disabled")` | 原因 |
|---|---|---|---|
| 自身 `setAttribute("disabled", "false")` 后 | `true` | `true` | 布尔属性只看是否存在 |
| 再设自身 `disabled = false` 后 | `false` | `false` | 自身属性已移除 |
| 禁用 fieldset 的普通后代 | `false` | `true` | 自身未禁用，祖先 fieldset 生效 |
| fieldset 第一个 `legend` 里的后代 | `false` | `false` | 该位置不继承禁用 |

查控件当前是否处于 HTML 禁用状态，用 `matches(":disabled")`。读写控件自己的 `disabled` 属性，用 `element.disabled`。

### 改外观和附带数据：class、style 与 dataset

排序同时涉及几种信息。行的日期给代码读，按钮的按下状态给界面和辅助技术读，外观则交给 CSS。选对入口，就能只改需要的那一项。

- **class。** `className = "selected"` 整体替换 class 字符串；`classList.add()`、`remove()`、`toggle()` 只改一个类，不会误删别处加上的类。
- **style。** `element.style.backgroundColor` 只读写行内声明，CSS property 名用小驼峰。样式表层叠出来的结果要用 `getComputedStyle(element)` 读；它为什么可能触发同步计算，见[DOM 改动后浏览器重做了什么，读几何值为什么会卡住脚本？](#5.%20DOM%20%E6%94%B9%E5%8A%A8%E5%90%8E%E6%B5%8F%E8%A7%88%E5%99%A8%E9%87%8D%E5%81%9A%E4%BA%86%E4%BB%80%E4%B9%88%EF%BC%8C%E8%AF%BB%E5%87%A0%E4%BD%95%E5%80%BC%E4%B8%BA%E4%BB%80%E4%B9%88%E4%BC%9A%E5%8D%A1%E4%BD%8F%E8%84%9A%E6%9C%AC%EF%BC%9F)。
- **dataset。** `data-*` 属性通过 `dataset` 读写，名称去掉 `data-` 并转成小驼峰：`data-report-id` 对应 `dataset.reportId`。读到的值总是字符串，不存在的键读到 `undefined`。May 行的 `dataset.id` 是 `"r-104"`，`dataset.date` 是 `"2026-05-01"`。

报表页用 `aria-pressed` 表达按钮是否按下。写法和上面的 `disabled` 不同，要把 `"true"` 或 `"false"` 作为属性值写进去，例如 `setAttribute("aria-pressed", "true")`。

### 创建、移动和克隆节点

#### 从数据生成节点

有新数据、还没有对应的 DOM 时，用 `createElement()` 建节点、`textContent` 写值，再用 `append()` 挂到树上。用一张独立的成绩表来演示怎样为一条记录建多个单元格，并让字段对齐 Name、Subject、Grade 三个表头。

~~~html
<table>
  <thead><tr><th>Name</th><th>Subject</th><th>Grade</th></tr></thead>
  <tbody id="students"></tbody>
</table>
~~~

~~~javascript
const students = [
  { name: "Ron", subject: "Math", grade: "100" },
  { name: "Jack", subject: "Calculus", grade: "70" },
  { name: "Mar", subject: "Business", grade: "90" },
];
const columns = ["name", "subject", "grade"];
const body = document.querySelector("#students");

for (const student of students) {
  const row = document.createElement("tr");
  for (const column of columns) {
    const cell = document.createElement("td");
    cell.textContent = student[column];
    row.append(cell);
  }
  body.append(row);
}
~~~

列顺序由 `columns` 数组决定，不依赖对象字段的书写顺序，表头和单元格因此始终对齐；数据值只进入文本节点，不会被当作 HTML 解析。

#### 移动已有节点：把报表重排成 April、May

首章的 `renderReports()` 为两行新建 `<li>`，再用 `replaceChildren()` 换掉旧行。两行只有静态文字时，这样已经能排序。如果 May 行里还有输入框，用户未提交的值就在原节点上，重建会丢掉它。下面用 `applySort(reports, controls, sort)` 接替这个排序步骤，直接重排同样的行对象，后续章节继续用它。

`append()` 把节点放到父节点末尾；传入的节点若已在文档里，它会被**移动**而不是复制。`insertBefore(node, reference)` 把节点放到参考节点之前，`remove()` 把节点移出树。报表页的排序正好利用移动：

~~~javascript
function applySort(reports, controls, sort) {
  if (sort !== "recent" && sort !== "oldest") return;

  const rows = Array.from(reports.querySelectorAll(":scope > li[data-date]"));
  const direction = sort === "oldest" ? 1 : -1;
  rows.sort((a, b) => direction * a.dataset.date.localeCompare(b.dataset.date));
  for (const row of rows) reports.append(row);

  for (const button of controls.querySelectorAll("button[data-sort]")) {
    button.setAttribute("aria-pressed", String(button.dataset.sort === sort));
  }
}
~~~

`applySort()` 先把行引用放进数组。日期固定为 `YYYY-MM-DD`，直接按字符串比较即可。选 `oldest` 时 `direction` 为 1，数组先排成 April → May。现在要按这个数组的顺序移动 DOM 节点。先把 April 放到末尾，它原本就在末尾，行序仍是 May → April。再把 May 放到末尾，行序才成为 April → May。节点本身及它的监听器、输入值都保留下来。普通插入会先移除再插入，有焦点的后代可能需要恢复焦点。

按钮按同一个 `sort` 值更新。`data-sort` 等于它的按钮设为 `aria-pressed="true"`，因此从点击或从地址取得 `oldest` 都可以用同一函数。

| 时点 / 意图 | 行顺序（`data-id`） | `recent` 按钮 | `oldest` 按钮 |
|---|---|---|---|
| 初始 HTML / `recent` | `r-104` → `r-103` | `aria-pressed="true"` | `aria-pressed="false"` |
| `applySort(reports, controls, "oldest")` 之后 | `r-103` → `r-104` | `aria-pressed="false"` | `aria-pressed="true"` |

#### 克隆节点不会带上监听器

如果要在另一处再显示同一条报表，移动原节点会让旧位置少一行。这时可以用 `cloneNode(true)` 复制节点、全部后代和 attribute。写在标记里的 `onclick="..."` 会作为 attribute 一同复制。`element.onclick = handler` 或 `addEventListener()` 注册的行为需要自行装到副本上。副本若带 `id`，插入同一文档前要确保 ID 唯一，并改好需要指向副本的引用，例如 `aria-describedby`。

~~~javascript
function handleReportClick(event) {
  console.log(event.currentTarget.dataset.id);
}

const reports = document.getElementById("reports");
const source = reports.querySelector('[data-id="r-104"]');
source.addEventListener("click", handleReportClick);
const copy = source.cloneNode(true);       // 保留 data-id、data-date
copy.id = "r-104-copy";                    // 新增一个文档内唯一的 id
copy.addEventListener("click", handleReportClick); // 行为要在副本上重新注册
reports.append(copy);
~~~

这一小段单独运行，结果多出第三行。副本的 `data-id="r-104"` 仍指同一份业务报表，新增的 `id="r-104-copy"` 标识的是这个新元素。副本能在点击后打印业务 ID，是因为代码为副本重新注册了监听器。读取 ID 的 `event.currentTarget` 指这个监听器挂在哪个节点上，下一章会在传播路径上具体说明。

### 改完 DOM，谁来调用这些函数？

`applySort()` 已能把 `oldest` 变成新行序和按钮状态。用户实际点到的是按钮里的文字或箭头，下一章接过这个命中位置，追踪[点击怎样找到按钮并把排序值交给处理器](#4.%20%E4%B8%80%E6%AC%A1%E7%82%B9%E5%87%BB%E6%80%8E%E6%A0%B7%E4%BC%A0%E6%92%AD%E5%88%B0%E5%A4%84%E7%90%86%E5%99%A8%EF%BC%8C%E5%A4%84%E7%90%86%E5%99%A8%E8%AF%A5%E6%80%8E%E6%A0%B7%E6%B3%A8%E5%86%8C%E5%92%8C%E6%B8%85%E7%90%86%EF%BC%9F)。

> [!info]- 来源
> - 节点类型、亲属与名称字段（`parentNode` / `parentElement`、`nodeName` / `tagName` / `nodeValue`）：[WHATWG DOM Standard §4.4 Node](https://dom.spec.whatwg.org/#interface-node)、[§4.9 Element](https://dom.spec.whatwg.org/#interface-element)，Living Standard，核对于 2026-11-12。
> - `querySelector()` 返回首个匹配或 `null`，`querySelectorAll()` 返回静态结果、无匹配时为空列表，非法选择器抛 `SyntaxError`：[WHATWG DOM Standard §4.2.6 ParentNode](https://dom.spec.whatwg.org/#interface-parentnode)，Living Standard，核对于 2026-11-12。
> - `NodeList` 与 `HTMLCollection` 的成员与实时性；`children`、`childNodes`、`getElementsBy*()` 按各自接口算法定义：[WHATWG DOM Standard §4.2.10 Old-style collections](https://dom.spec.whatwg.org/#old-style-collections-node-list-and-htmlcollection)、[§4.5 Document](https://dom.spec.whatwg.org/#interface-document)，Living Standard，核对于 2026-11-12。
> - `document.body` 可为 `null`：[WHATWG HTML §3.1.1、§3.1.7 Document tree accessors](https://html.spec.whatwg.org/multipage/dom.html#dom-document-body)，Living Standard，核对于 2026-11-12。
> - 纯文本与清空：[WHATWG DOM，`textContent`](https://dom.spec.whatwg.org/#dom-node-textcontent)、[`replaceChildren()`](https://dom.spec.whatwg.org/#dom-parentnode-replacechildren)。`innerText` 的读写、`data-*` 与 `dataset`：[WHATWG HTML, DOM](https://html.spec.whatwg.org/multipage/dom.html#the-innertext-and-outertext-properties) §3.2.4、§3.2.6.6、§3.2.7，Living Standard。
> - 输入框默认值、dirty value flag 与表单 reset：[WHATWG HTML, The input element](https://html.spec.whatwg.org/multipage/input.html#the-input-element)；控件禁用与 fieldset 继承（含第一个 legend 例外）：[Enabling and disabling form controls](https://html.spec.whatwg.org/multipage/form-control-infrastructure.html#enabling-and-disabling-form-controls:-the-disabled-attribute)、[The fieldset element](https://html.spec.whatwg.org/multipage/form-elements.html#the-fieldset-element)。Living Standard，核对于 2026-11-12。
> - `element.style` 读写行内声明、`getComputedStyle()` 读取解析后的样式：[CSS Object Model (CSSOM)](https://drafts.csswg.org/cssom/) §7，CSS Working Group Editor’s Draft，核对于 2026-11-12。
> - `cloneNode()` 的复制范围（attribute 随节点复制，监听器不复制）：[WHATWG DOM Standard, clone a node](https://dom.spec.whatwg.org/#concept-node-clone)，Living Standard，核对于 2026-11-12。
> - 用普通插入移动节点时先移除再插入，见 [WHATWG DOM — Adopt](https://dom.spec.whatwg.org/#concept-node-adopt) 和 [WHATWG HTML — Focus fixup rule](https://html.spec.whatwg.org/multipage/interaction.html#focus-fixup-rule)。
## 4. 一次点击怎样传播到处理器，处理器该怎样注册和清理？

点中“最早优先”里的文字或箭头时，浏览器命中的可以是按钮里的子元素。排序需要的却是按钮上的 `data-sort`。上一章已经给出了[报表 HTML 和 `applySort(reports, controls, sort)`](#3.%20%E6%80%8E%E6%A0%B7%E6%9F%A5%E8%AF%A2%E5%92%8C%E4%BF%AE%E6%94%B9%20DOM%EF%BC%8C%E6%89%8D%E6%8B%BF%E5%88%B0%E5%B9%B6%E6%94%B9%E5%88%B0%E9%A2%84%E6%9C%9F%E7%9A%84%E8%8A%82%E7%82%B9%EF%BC%9F)，本章用这次点击连起命中的节点、监听器的位置和排序值。再用拖动和尺寸变化看同一类选择：应该监听哪个对象，要保留什么状态，页面区域移除时怎样清理。

### 注册和移除监听器

假设工具栏除了排序还要记录点击。用 `element.onclick = handler` 只有一个槽位，记录函数会覆盖原有的排序函数。用 `addEventListener(type, listener, options)` 可以各自注册，也可以只移除记录功能。事件名写 `"click"` 或 `"keydown"`，省去 `on` 前缀。

监听器的寿命跟着用途走。只关闭日志、只响应一次、撤掉整块区域，可以分别这样处理。

- **`removeEventListener()`。** 在同一目标上用同一事件名、同一个函数引用和相同的 `capture` 设置移除。这里的 `capture` 决定是否在事件向目标传播的路上接收，下节会跟踪这段路径。重写一个箭头函数或重新调用一次 `bind()` 都会得到另一份函数引用。
- **`{ once: true }`。** 监听器第一次运行前就被移除，适合只响应一次的事件。
- **`{ signal }`。** 一个区域可以同时监听自己的点击和窗口尺寸变化。两个监听器共享一个 `AbortSignal` (中止信号)，移除区域时用一次 `abort()` 把它们一起清掉。窗口仍在，即使区域已移除也要清理它上面的监听器。信号的完整语义见[取消、超时和并发上限各自停得住什么？](#28.%20%E5%8F%96%E6%B6%88%E3%80%81%E8%B6%85%E6%97%B6%E5%92%8C%E5%B9%B6%E5%8F%91%E4%B8%8A%E9%99%90%E5%90%84%E8%87%AA%E5%81%9C%E5%BE%97%E4%BD%8F%E4%BB%80%E4%B9%88%EF%BC%9F)。

~~~javascript
const region = new AbortController();
const controls = document.querySelector("#sort-controls");

function logEvent(event) { console.log(event.type); }
controls.addEventListener("click", logEvent);
controls.removeEventListener("click", logEvent); // 同一引用，移除成功

controls.addEventListener("click", logEvent, { signal: region.signal });
window.addEventListener("resize", logEvent, { signal: region.signal });
region.abort(); // 两个监听器一起移除
~~~

### 一次点击沿哪条路径传播？

浏览器先根据命中的节点确定 event path (传播路径)。在报表页的普通 DOM 树里，这条路径从 `Window` 经 `Document` 和各级祖先到达目标。不同监听器按阶段接手同一次点击。

1. **capture phase (捕获阶段)**：从 `Window` 向内，运行用 `{ capture: true }` 注册的监听器。
2. **target phase (目标阶段)**：在目标节点上，先运行捕获监听器，再运行普通监听器。
3. **bubble phase (冒泡阶段)**：从目标的父节点向外，运行普通监听器。只有 `bubbles` 为 true 的事件才有这一段，`click` 会冒泡。

被点中的节点取决于命中位置。点文字，目标是 `.sort-label` 这个 `span`。点 SVG 箭头的可见描边，目标是 `path`。点图标留白，目标可能是 `svg`，取决于 SVG 的可见填充、描边和 `pointer-events` 规则。后两条路径都不经过文字所在的 `span`。

#### target 与 currentTarget

`event.target` 在这次普通 DOM 派发中一直指最初命中的节点。`event.currentTarget` 随监听器变化，指当前监听器挂在哪个对象上。事件派发结束后，`currentTarget` 会重置为 `null`。异步使用时，先在监听器里存下节点或所需字段。

给文字和它的几个祖先各装一个日志，观察同一次点击怎样走过不同节点。点“Oldest first”时，五次回调中的 `target` 都是 `span`，`currentTarget` 则依次是 `body`、`span`、按钮、工具栏、`body`。

~~~javascript
const controls = document.querySelector("#sort-controls");
const button = controls.querySelector('button[data-sort="oldest"]');
const label = button.querySelector(".sort-label");

document.body.addEventListener("click", () => console.log("body capture"), { capture: true });
label.addEventListener("click", () => console.log("span target"));
button.addEventListener("click", () => console.log("button bubble"));
controls.addEventListener("click", () => console.log("controls bubble"));
document.body.addEventListener("click", () => console.log("body bubble"));
// 点“Oldest first”文字：
// body capture → span target → button bubble → controls bubble → body bubble
~~~

图用上面同一条路径。工具栏那一格展示应用实际要装的委托监听器，代替同位置的 `controls bubble` 日志。顺着箭头看 `target` 怎样保持为 `span`，以及应用在哪一格取出 `oldest`。

![普通 DOM 树中 click 的监听器顺序，以及 target 与 currentTarget 的变化](../../frontend/browser/resources/dom-manipulation-and-events-event-path.svg)

#### 监听器里的 this 指向谁

DOM 调用普通函数监听器时，把 `currentTarget` 作为 `this`。如果工具栏用普通函数监听点击，`this` 就是工具栏。箭头函数的 `this` 来自定义处的外层，直接用 `event.currentTarget` 就能用两种写法得到同一个工具栏。

~~~javascript
const controls = document.querySelector("#sort-controls");
const button = controls.querySelector('button[data-sort="oldest"]');
const results = [];

controls.addEventListener("click", function (event) {
  results.push(this === controls && this === event.currentTarget && event.target === button);
});
controls.addEventListener("click", (event) => {
  results.push(event.currentTarget === controls && event.target === button);
});
button.click(); // 脚本点的是 button，不经过对文字或图标的命中检测
results; // [true, true]
~~~

若用 `obj.handle.bind(obj)` 绑定监听器里的 `this`，先存下返回的函数，之后才能用同一引用移除。完整规则见[函数里的变量和 this 从哪来？](#24.%20%E5%87%BD%E6%95%B0%E9%87%8C%E7%9A%84%E5%8F%98%E9%87%8F%E5%92%8C%20this%20%E4%BB%8E%E5%93%AA%E6%9D%A5%EF%BC%9F)。

### 哪些事件不冒泡，影子边界又改变什么？

工具栏用普通监听器接住后代的 `click`，靠的是事件会冒泡。决定把监听器挂在祖先时，先看这种事件会不会走到冒泡阶段。

- **焦点。** 输入框获得、失去焦点时派发的 `focus` 和 `blur` 不冒泡；父级要统一处理焦点变化，监听会冒泡的 `focusin` 和 `focusout`。
- **元素滚动。** 元素滚动时派发的 `scroll` 不冒泡，要监听在实际滚动的那个容器上（见后文）。

组件把按钮放进 Shadow DOM (影子 DOM) 时，还要问这次事件能否穿过影子边界。以影子树内的原生点击为例，外部监听器能收到事件，但 `target` 会被 retarget (重定向)为组件的宿主元素，外部的 `closest()` 无法从这个宿主找回内部按钮。`composed` 决定能否穿过这个边界，`bubbles` 决定是否沿路径冒泡。下面的报表工具栏仍在普通文档树里。

### 事件委托：在父级处理一组子控件

只有两个固定按钮时，可以逐个注册，从 `currentTarget` 读各自的排序值。若工具栏会动态增加按钮，就要在每次插入时注册。点击事件可以冒泡到工具栏，因此可以统一在工具栏监听。

event delegation (事件委托)把一组子控件的监听放到共同的父级。事件要能冒泡到父级，父级要负责这些控件，且能从命中的元素认出具体控件。这样插入新按钮时可以沿用同一个监听器，代价是每次收到点击都需要判断命中的是谁。

报表页的工具栏正好满足这些条件。处理器从命中的节点出发，向上找到带 `data-sort` 的按钮，再交给上一章的 `applySort()`：

~~~javascript
const controls = document.querySelector("#sort-controls");
const reports = document.querySelector("#reports");

controls.addEventListener("click", (event) => {
  const target = event.target instanceof Element ? event.target : null;
  const button = target?.closest("button[data-sort]");
  if (!button || !controls.contains(button)) return;

  const sort = button.dataset.sort; // 点“最早优先”时得到 "oldest"
  applySort(reports, controls, sort);
});
~~~

首章的 `/reports.js` 已使用这段委托。这里接上上一章的新排序函数，以命中文字为例。

1. 事件冒泡到工具栏，`event.target` 仍是 `span`，`currentTarget` 是工具栏。`instanceof Element` 先确认目标能调用元素查询方法。
2. `closest("button[data-sort]")` 从目标自身开始向上找，找到“最早优先”按钮。
3. `closest()` 可能一路找到工具栏之外的祖先，`controls.contains(button)` 确认按钮属于这个工具栏。
4. 读出 `button.dataset.sort` 得到 `"oldest"`，`applySort()` 把行移成 April、May，并把两个按钮的 `aria-pressed` 改为 `"false"`、`"true"`。

处理器同步返回时，DOM 已经是新顺序；画面要等后续的渲染机会才更新。地址栏里仍是 `sort=recent`，让 URL 和前进/后退跟上这次状态变化，见[地址变了，浏览器什么时候加载新文档，界面状态何时该写进 URL？](#7.%20%E5%9C%B0%E5%9D%80%E5%8F%98%E4%BA%86%EF%BC%8C%E6%B5%8F%E8%A7%88%E5%99%A8%E4%BB%80%E4%B9%88%E6%97%B6%E5%80%99%E5%8A%A0%E8%BD%BD%E6%96%B0%E6%96%87%E6%A1%A3%EF%BC%8C%E7%95%8C%E9%9D%A2%E7%8A%B6%E6%80%81%E4%BD%95%E6%97%B6%E8%AF%A5%E5%86%99%E8%BF%9B%20URL%EF%BC%9F)。

不适合委托的情况也来自这三个条件：`focus`、元素 `scroll` 这类不冒泡的事件；子控件归另一个组件管理，父级不该替它决定行为；或者目标无法用选择器可靠识别。

### 默认动作和传播控制是两回事

假设把工具栏放进筛选表单。按钮若没声明 `type="button"`，点击除了运行排序监听器，还可能触发表单提交。表单提交是浏览器的 default action (默认动作)。要保留点击传播、只去掉提交，优先给排序按钮写明类型。需要在监听器里处理时，则看要取消的是默认动作还是后续传播。表单按钮的规则见[表单控件怎样命名、提交和校验](#10.%20%E8%A1%A8%E5%8D%95%E6%8E%A7%E4%BB%B6%E6%80%8E%E6%A0%B7%E5%91%BD%E5%90%8D%E3%80%81%E6%8F%90%E4%BA%A4%E5%92%8C%E6%A0%A1%E9%AA%8C%EF%BC%8C%E6%89%8D%E5%AF%B9%E6%89%80%E6%9C%89%E4%BA%BA%E5%8F%AF%E7%94%A8%EF%BC%9F)。

| 方法 | 作用 | 不做什么 |
|---|---|---|
| `preventDefault()` | 取消默认动作；前提是事件 `cancelable` 为 true，且监听器不是 passive | 不停止传播 |
| `stopPropagation()` | 当前这一组监听器运行完后停止继续传播 | 不取消默认动作 |
| `stopImmediatePropagation()` | 在上一行基础上，跳过当前节点本轮其余监听器 | 不取消默认动作 |

“本轮”指同为捕获或同为普通监听器的一组。目标节点上有一个特例：浏览器先跑目标上的捕获监听器，再跑普通监听器（两轮里 `eventPhase` 都是 `AT_TARGET`）；若捕获监听器调用了 `stopPropagation()`，目标上的普通监听器也会被跳过。

#### passive 监听器

如果监听滚轮或触摸只是为了观察，就把监听器声明为 passive (被动)，即 `{ passive: true }`。浏览器因此可以继续滚动，无须等待回调决定是否取消。注册在 `Window`、`Document`、`documentElement` 或 `body` 上的 `touchstart`、`touchmove`、`wheel`、`mousewheel` 监听器，默认就是 passive。确实需要拦截时，显式写 `{ passive: false }`，并在调用 `preventDefault()` 前检查 `event.cancelable`。

### 移动端的点击延迟与触摸手势

触摸时，浏览器还要区分轻触、滚动和缩放。在部分移动浏览器上，第一次轻触后要等一会儿判断是否还有第二下，以便识别双击缩放。Chrome 的诊断文档把初始视口未适配移动端的这段等待写为最多 300 毫秒。遇到的若是这段等待，解决点在视口和手势设置。

处理顺序是：

1. 先设置与设备宽度一致的视口（viewport 元标签的含义见[页面结构怎样让所有人都能读懂和操作？](#9.%20%E9%A1%B5%E9%9D%A2%E7%BB%93%E6%9E%84%E6%80%8E%E6%A0%B7%E8%AE%A9%E6%89%80%E6%9C%89%E4%BA%BA%E9%83%BD%E8%83%BD%E8%AF%BB%E6%87%82%E5%92%8C%E6%93%8D%E4%BD%9C%EF%BC%9F)），不要为绕开延迟而禁止用户缩放：

   ~~~html
   <meta name="viewport" content="width=device-width, initial-scale=1">
   ~~~

2. 某个控件不需要双击缩放、但仍应允许平移和双指缩放时，对它使用 `touch-action: manipulation`：

   ~~~css
   #sort-controls button[data-sort] { touch-action: manipulation; }
   ~~~

3. 不要用 `touch-action: none` 全局禁止触摸操作；除非在目标设备上实测仍有问题，也不要同时在 `touchend` 和 `click` 上触发同一动作，否则触摸后浏览器派发的 `click` 会让动作执行两次。

使用原生 `<button>` 还有一个好处。聚焦后按 Enter 或空格也会触发激活，排序仍可走同一个 `click` 监听器。像方向键移动卡片这样的额外操作，才需要单独解释按下的是哪个键。

### 键盘事件：按键含义、物理位置与自动重复

键盘事件有三种常用信息。`key` 是当前布局和修饰键下的按键含义，`code` 是物理按键位置，`repeat` 标出按住后的自动重复。`keydown` 表示按下，`keyup` 表示释放。下表用美式键盘上的同一物理键说明这三个值可以怎样变化。

| 收到的 `keydown` | `key` | `code` | `repeat` |
|---|---|---|---|
| 初次按下数字 2 | `"2"` | `"Digit2"` | `false` |
| 按住 Shift 后初次按下同一键 | `"@"` | `"Digit2"` | `false` |
| 不按 Shift，长按 2 的后续自动重复 | `"2"` | `"Digit2"` | `true` |

判断“向左移动”这类语义时读 `key === "ArrowLeft"`；只有游戏控制这类要固定物理位置的场景才考虑 `code`，并要处理不同键盘布局的差异。某个动作若要求每次按下只执行一次，可以忽略 `repeat` 为 true 的事件；但这替代不了限流或服务端去重。旧的 `keypress` 和数字式 `keyCode` / `which` 是兼容接口，新代码不要用它们判断字符。

键盘事件也不等于文本变化：粘贴、语音输入和 Input Method Editor (IME，输入法编辑器)都会改变文本，却不一定一次 `keydown` 对应一个字符。观察编辑结果用 `input` 事件；需要在变化发生前处理编辑意图时，用 `beforeinput`，并结合 composition (组合输入)事件判断输入法是否还在组字。

### 指针拖动：坐标、捕获与三种结束

下面单独做一张可移动的 May 报表卡片，关注用户用鼠标、手指或笔按住并拖出卡片的情况。若只在卡片上监听鼠标移动和松开，出界后就可能收不到事件。用统一的指针事件，再让卡片捕获发起拖动的那根指针，拖出卡片后也能继续更新位置。

Pointer Events (指针事件)把鼠标、触摸和笔统一成 `pointer*` 事件。`setPointerCapture(pointerId)` 让这根指针的后续事件继续发给卡片。移动和结束都要匹配当前的 `pointerId`，避免另一根指针干扰拖动。指针坐标有三个参照系：

| 属性 | 参照系 | 回答的问题 |
|---|---|---|
| `clientX / clientY` | viewport (视口) | 指针在当前可视区域的哪里 |
| `pageX / pageY` | 文档 | 指针在页面内容坐标中的哪里 |
| `screenX / screenY` | 屏幕 | 指针相对设备显示区域的位置 |

卡片放在定位容器里。当容器不滚动、未缩放和旋转时，指针在视口里的位移就是卡片在容器里要加上的位移。按下时保存两份起点，指针的 `clientX` / `clientY`，以及卡片的 `offsetLeft` / `offsetTop`。有变换或滚动时，要先统一坐标参照。卡片起点怎样测，见[几何 API 一章](#offsetLeft%20%E7%9B%B8%E5%AF%B9%E8%B0%81%EF%BC%9AoffsetParent%20%E7%9A%84%E4%B8%89%E7%A7%8D%E6%83%85%E5%86%B5)。

正常松手会触发 `pointerup`，系统接管手势时可能触发 `pointercancel`。若拖动中先收到 `lostpointercapture`，说明捕获已提前释放。下图对照指针从 `(100, 60)` 移到 `(128, 76)` 后，这三种结束怎样改变卡片的位置。

~~~mermaid
%%{init: {"flowchart": {"rankSpacing": 30, "nodeSpacing": 32, "wrappingWidth": 290}}}%%
flowchart TD
  A["卡片在 (0, 0)，drag = null"]
  A -->|"有效的 pointerdown"| B["记录指针起点 (100, 60) 和卡片起点<br/>调用 setPointerCapture(pointerId)"]
  B -->|"pointermove，指针移到 (128, 76)"| C["卡片移到 (28, 16)"]
  C -->|"pointerup"| D["清空 drag<br/>保留 (28, 16)"]
  C -->|"pointercancel 或先收到<br/>lostpointercapture"| E["清空 drag<br/>恢复 (0, 0)"]
~~~

浏览器处理完 `pointerup` 或 `pointercancel` 会自动释放捕获。若随后收到 `lostpointercapture`，此时 `drag` 已清空，处理器直接返回。

~~~html
<div id="report-canvas">
  <button id="movable-report" type="button" aria-describedby="move-report-help">
    May report
  </button>
</div>
<p id="move-report-help">鼠标或触摸拖动卡片；聚焦后也可用方向键移动。</p>
~~~

~~~css
#report-canvas { position: relative; width: 24rem; height: 12rem; border: 1px solid; }
#movable-report { position: absolute; left: 0; top: 0; touch-action: none; }
~~~

~~~javascript
const card = document.querySelector("#movable-report");
let drag = null;

card.addEventListener("pointerdown", (event) => {
  const secondaryMouse = event.pointerType === "mouse" && event.button !== 0;
  if (drag || !event.isPrimary || secondaryMouse) return;
  drag = {
    pointerId: event.pointerId,
    x: event.clientX, y: event.clientY,
    left: card.offsetLeft, top: card.offsetTop,
  };
  card.setPointerCapture(event.pointerId);
});

card.addEventListener("pointermove", (event) => {
  if (!drag || drag.pointerId !== event.pointerId) return;
  card.style.left = `${drag.left + event.clientX - drag.x}px`;
  card.style.top = `${drag.top + event.clientY - drag.y}px`;
});

function finishDrag(event, canceled = false) {
  if (!drag || drag.pointerId !== event.pointerId) return;
  const start = drag;
  drag = null;
  if (canceled) {
    card.style.left = `${start.left}px`;
    card.style.top = `${start.top}px`;
  }
}

card.addEventListener("pointerup", (event) => finishDrag(event));
card.addEventListener("pointercancel", (event) => finishDrag(event, true));
card.addEventListener("lostpointercapture", (event) => finishDrag(event, true));

card.addEventListener("keydown", (event) => {
  const step = event.shiftKey ? 24 : 8;
  const moves = { ArrowLeft: [-step, 0], ArrowRight: [step, 0],
                  ArrowUp: [0, -step], ArrowDown: [0, step] };
  const move = moves[event.key];
  if (!move) return;
  event.preventDefault();
  card.style.left = `${card.offsetLeft + move[0]}px`;
  card.style.top = `${card.offsetTop + move[1]}px`;
});
~~~

方向键走单独的路径，每次 `keydown` 移 8 个 CSS 像素，按住 Shift 时移 24 个。`preventDefault()` 阻止这些方向键再滚动页面。

`touch-action: none` 禁止从卡片上开始的平移和缩放，否则触摸拖动会被浏览器当作滚动并触发 `pointercancel`。它只放在确实需要拖动的小控件上，页面其余区域照常滚动。同理，`contextmenu`、`selectstart` 的默认动作可以在特定的自定义交互上取消，但全页禁用右键菜单或文字选择会拿走浏览器本身的操作，也起不到任何安全作用。

卸载这张卡片时要注意：捕获中的元素被移出文档后，规范建议（SHOULD）把 `lostpointercapture` 改发给 `document`，卡片自己的监听器不一定收得到。所以先清空状态、释放捕获，再移除节点：

~~~javascript
function disposeCard() {
  const activeDrag = drag;
  drag = null;
  if (activeDrag && card.hasPointerCapture(activeDrag.pointerId)) {
    card.releasePointerCapture(activeDrag.pointerId);
  }
  card.remove();
}
~~~

### 窗口尺寸、元素尺寸与滚动该监听在哪里？

布局若只随视口宽度变化，监听 `window.resize` 就够了。展开说明面板却能在视口不变时挤窄列表。只改样式可用 [CSS 容器查询](#15.%20%E9%A1%B5%E9%9D%A2%E6%80%8E%E6%A0%B7%E5%93%8D%E5%BA%94%E8%A7%86%E5%8F%A3%E3%80%81%E5%AE%B9%E5%99%A8%E5%92%8C%E7%94%A8%E6%88%B7%E8%AE%BE%E7%BD%AE%EF%BC%9F)。若代码要按列表的实际宽度重画图表，就用 `ResizeObserver` 观察元素尺寸。

| 想知道 | 监听什么 | 注意 |
|---|---|---|
| 窗口（视口）尺寸变了 | `window` 的 `resize` | 父容器单独变大小时不会触发 |
| 某个元素自身尺寸变了 | `ResizeObserver` (尺寸变化观察器) | 用 `disconnect()` 停止观察 |
| 页面或容器滚动了 | 页面用 `window`，元素用实际滚动的那个容器 | 元素的 `scroll` 不冒泡 |

这些事件都可能高频触发，处理器只做界面确实需要的更新；需要限频时，debounce 和 throttle 的语义见[怎样包装一个函数而不弄丢参数、this 和结果？](#25.%20%E6%80%8E%E6%A0%B7%E5%8C%85%E8%A3%85%E4%B8%80%E4%B8%AA%E5%87%BD%E6%95%B0%E8%80%8C%E4%B8%8D%E5%BC%84%E4%B8%A2%E5%8F%82%E6%95%B0%E3%80%81this%20%E5%92%8C%E7%BB%93%E6%9E%9C%EF%BC%9F)。

下例记录宽度用来诊断图表在哪种尺寸下显示异常。能观察容器时记录其内容盒宽度。否则只记录视口宽度，放在另一个字段，图表仍需要测容器才能按实际宽度重画。用 `typeof ResizeObserver === "function"` 直接检测所需能力。

~~~javascript
const reportList = document.querySelector("#reports");
const lifetime = new AbortController();
let sizeObserver = null;

function recordViewportWidth() {
  reportList.dataset.viewportWidth = String(window.innerWidth);
}

if (reportList && typeof ResizeObserver === "function") {
  sizeObserver = new ResizeObserver(([entry]) => {
    if (entry) reportList.dataset.containerWidth = String(Math.round(entry.contentRect.width));
  });
  sizeObserver.observe(reportList);
} else if (reportList) {
  window.addEventListener("resize", recordViewportWidth, { signal: lifetime.signal });
  recordViewportWidth();
}

function stopObservingReport() {
  lifetime.abort();
  sizeObserver?.disconnect();
}
~~~

支持 `ResizeObserver` 时记录的是报表容器的实际宽度；退回 `resize` 时只能知道视口变化。移除这块页面区域的代码负责调用 `stopObservingReport()`，监听器和观察器一起清理。

`navigator.language` 报告首选语言，`navigator.platform` 和 `navigator.userAgent` 是平台和浏览器标识。这里关心的是接口能否调用，和这些字符串无关。更多例子见[用一个新 API 之前，怎样确认运行时真的支持？](#32.%20%E7%94%A8%E4%B8%80%E4%B8%AA%E6%96%B0%20API%20%E4%B9%8B%E5%89%8D%EF%BC%8C%E6%80%8E%E6%A0%B7%E7%A1%AE%E8%AE%A4%E8%BF%90%E8%A1%8C%E6%97%B6%E7%9C%9F%E7%9A%84%E6%94%AF%E6%8C%81%EF%BC%9F)。

### 交给 React 时交出的是意图

如果报表页改由 React 管理，浏览器照常派发 `click`。应用仍从按钮读出 `oldest`，接下来交给 React 的是一次 state (状态)更新，由 React 计算并提交新行序。直接移动 React 管理的节点，下次提交可能覆盖这次移动。React 接手后的步骤见[React 怎样把一次用户操作变成界面更新？](#37.%20React%20%E6%80%8E%E6%A0%B7%E6%8A%8A%E4%B8%80%E6%AC%A1%E7%94%A8%E6%88%B7%E6%93%8D%E4%BD%9C%E5%8F%98%E6%88%90%E7%95%8C%E9%9D%A2%E6%9B%B4%E6%96%B0%EF%BC%9F)。

> [!info] React 19 实例：事件对象与 currentTarget（核对 React DOM v19.2.0，2026-11-12）
> React 16 及更早的 Web 事件会复用事件对象，处理器结束后异步读字段前需要保存值或调用 `persist()`。React 团队说明，现代浏览器下这份复用带来的性能收益有限，而且容易让异步代码读到空值。React 17 起移除 Web 事件池，事件仍按树传播。每次监听器的 `currentTarget` 仍只在调用期间有效。
>
> - JSX 事件处理器收到的是 SyntheticEvent (合成事件)。`onClick` 在冒泡阶段运行，`onClickCapture` 对应捕获阶段；`currentTarget` 指向写了该事件属性的元素。
> - `persist()` 在 React DOM 中已无作用。在 `await` 之前先把这次处理器所需的 `currentTarget` 字段读成普通字符串：
>
>   ~~~jsx
>   // <button data-sort="oldest" onClick={handleSort}>Oldest first</button>
>   async function handleSort(event) {
>     const intent = event.currentTarget.dataset.sort;
>     await savePreference(intent);
>     setSort(intent); // 用已保存的字符串，不再读 event.currentTarget
>   }
>   ~~~
>
>   若把处理器绑在工具栏上，`currentTarget` 就是工具栏，读不到按钮的 `data-sort`。
> - React 16 及更早把内部监听器委托到 `document`。两棵树嵌套、都在 `document` 接收点击时，内层调用 `stopPropagation()` 仍挡不住同一节点上的外层监听器。React 17 把委托移到各自的根容器，两棵新版树嵌套时，内层可以在事件到达外层根之前截停它。
> - 原生 `focus` / `blur` 不冒泡，React 的 `onFocus` / `onBlur` 却沿 React 树冒泡。React Native 的事件系统另有规则。

### 处理器返回之后

回到原生报表页。工具栏接到点击后得到 `oldest`，`applySort()` 已把两个原有节点移成 April → May，并更新 `aria-pressed`。下一章从这个新 DOM 和屏幕上的旧画面出发，看[哪些结果要重算，以及在处理器里测尺寸为什么可能把布局提前](#5.%20DOM%20%E6%94%B9%E5%8A%A8%E5%90%8E%E6%B5%8F%E8%A7%88%E5%99%A8%E9%87%8D%E5%81%9A%E4%BA%86%E4%BB%80%E4%B9%88%EF%BC%8C%E8%AF%BB%E5%87%A0%E4%BD%95%E5%80%BC%E4%B8%BA%E4%BB%80%E4%B9%88%E4%BC%9A%E5%8D%A1%E4%BD%8F%E8%84%9A%E6%9C%AC%EF%BC%9F)。

如果应用自己实现发布与订阅，可以对照[同步事件总线在分发途中增删监听器会怎样？](#26.%20%E5%90%8C%E6%AD%A5%E4%BA%8B%E4%BB%B6%E6%80%BB%E7%BA%BF%E5%9C%A8%E5%88%86%E5%8F%91%E9%80%94%E4%B8%AD%E5%A2%9E%E5%88%A0%E7%9B%91%E5%90%AC%E5%99%A8%E4%BC%9A%E6%80%8E%E6%A0%B7%EF%BC%9F)。

> [!info]- 来源
> - 监听器注册、移除匹配（回调与 capture）、`once`、`signal`、passive 默认值与 `preventDefault()` 条件：[WHATWG DOM Standard, addEventListener](https://dom.spec.whatwg.org/#dom-eventtarget-addeventlistener)，Living Standard，核对于 2026-11-12。
> - 传播路径、三阶段、目标上先捕获后普通监听器、`target` / `currentTarget`、派发结束清空 `currentTarget`、`stopPropagation` / `stopImmediatePropagation`、影子树重定向与 `composed`：[WHATWG DOM Standard, dispatching events、inner invoke](https://dom.spec.whatwg.org/#concept-event-dispatch)，Living Standard，核对于 2026-11-12。
> - 普通函数监听器以 `currentTarget` 为 `this`：[WHATWG DOM Standard, event listener invoke](https://dom.spec.whatwg.org/#concept-event-listener-invoke)；箭头函数不绑定 `this`、`bind` 返回新函数：[ECMAScript 2026 Arrow Function Definitions](https://tc39.es/ecma262/2026/multipage/ecmascript-language-functions-and-classes.html#sec-arrow-function-definitions)、[Function.prototype.bind](https://tc39.es/ecma262/2026/multipage/fundamental-objects.html#sec-function.prototype.bind)、[OrdinaryCallBindThis](https://tc39.es/ecma262/2026/multipage/ordinary-and-exotic-objects-behaviours.html#sec-ordinarycallbindthis)（§10.2.1.2）。
> - SVG 命中按可见 fill/stroke 和 `pointer-events` 判断：[SVG 2, Pointer Events property](https://www.w3.org/TR/SVG2/interact.html#PointerEventsProperty)，W3C Candidate Recommendation Snapshot（2026-10-06），核对于 2026-11-12。
> - 窗口尺寸、页面与元素滚动的事件目标（元素 `scroll` 不冒泡）：[CSSOM View](https://drafts.csswg.org/cssom-view/)，CSS Working Group Editor’s Draft，核对于 2026-11-12。
> - 初始视口未适配移动设备时，点击可能延迟至多 300 毫秒：[Chrome Performance Insights: Optimize viewport for mobile](https://developer.chrome.com/docs/performance/insights/viewport)，发布于 2025-10-08，核对于 2026-11-12。
> - `key`、`code`、修饰键与自动重复，旧 `keypress` 与文本编辑事件的边界：[UI Events](https://www.w3.org/TR/uievents/)，KeyboardEvent 与 Legacy KeyboardEvent；物理键名：[UI Events code Values](https://www.w3.org/TR/uievents-code/)，核对于 2026-11-13。键盘表按规范中的美式布局说明。
> - 指针捕获、`pointercancel`、`lostpointercapture` 与断开连接后改发 document、`touch-action`：[Pointer Events Level 3](https://www.w3.org/TR/pointerevents3/)，W3C Recommendation，2026-06-30，§§4.1、5.1、7；元素尺寸观察与 `disconnect()`：[Resize Observer](https://drafts.csswg.org/resize-observer/)，CSS Working Group Editor’s Draft。核对于 2026-11-12。
> - Navigator 的语言、平台、userAgent 与隐私要求：[WHATWG HTML, The Navigator object](https://html.spec.whatwg.org/multipage/system-state.html#the-navigator-object)，Living Standard，核对于 2026-11-12。
> - React 事件对象、`currentTarget`、React DOM 不使用 `persist()`：[React event object](https://react.dev/reference/react-dom/components/common#react-event-object)；React 17 移除事件池、委托根移入 root container、`onFocus` / `onBlur` 传播：[React 17 release notes](https://legacy.reactjs.org/blog/2020/10/20/react-v17.html)；处理器返回后清空 `currentTarget`：[React DOM v19.2.0 DOMPluginEventSystem.js L240–L252](https://github.com/facebook/react/blob/v19.2.0/packages/react-dom-bindings/src/events/DOMPluginEventSystem.js#L240-L252)。核对于 2026-11-12。
> - React 团队移除 Web 事件池的性能与易用性理由见 [React v17 RC — No Event Pooling](https://legacy.reactjs.org/blog/2020/08/10/react-v17-rc.html#no-event-pooling)。
## 5. DOM 改动后浏览器重做了什么，读几何值为什么会卡住脚本？

[点击处理器](#4.%20%E4%B8%80%E6%AC%A1%E7%82%B9%E5%87%BB%E6%80%8E%E6%A0%B7%E4%BC%A0%E6%92%AD%E5%88%B0%E5%A4%84%E7%90%86%E5%99%A8%EF%BC%8C%E5%A4%84%E7%90%86%E5%99%A8%E8%AF%A5%E6%80%8E%E6%A0%B7%E6%B3%A8%E5%86%8C%E5%92%8C%E6%B8%85%E7%90%86%EF%BC%9F)已把报表的两个原有节点改成 April → May。屏幕还显示 May 在上方。要画出下一帧，浏览器得先知道哪些已有结果还能用、哪一行现在放在哪。如果处理器还想立即测量 April 的新位置，部分计算就可能在脚本返回前完成。本章把这条依赖关系从样式、布局讲到像素，再用它解释几何读数和强制布局。

### 从 DOM 到像素要更新哪几层？

新 DOM 给出了行序。要让 April 真的画到上面，还需要每一层把下一层要用的数据算出来。

1. **style (样式)**：CSS 规则匹配当前 DOM，为每个元素算出 computed style (计算样式)。
2. **layout (布局)**：为盒子求出尺寸与位置。
3. **paint (绘制)**：把几何、颜色、文字和图片变成有顺序的绘制操作。
4. **raster (栅格化)与 composite (合成)**：需要新像素时把绘制操作转成像素，再把各绘制表面组合成一帧交给显示。

图从处理器写入 DOM 开始。往下看，样式、布局和绘制怎样把这次写入带进画面，取决于原有结果还有哪些能复用。

![点击后的 DOM 状态怎样经过按需的样式、布局与绘制更新进入画面](../../frontend/browser/resources/rendering-update.svg)

### DOM 节点和 CSS 规则怎样变成布局用的盒？

#### 计算样式不是最终几何

`/reports.css` 到达后，CSS 解析器把文本变成样式表和规则，脚本可以用 CSS Object Model (CSSOM，CSS 对象模型)里的 `CSSStyleSheet`、`CSSRule` 访问它们。浏览器先把规则的选择器匹配到 DOM，再为每个元素算出属性的 computed value (计算值)。例如下一节的教学样式把标题字号设为 24px，行高设为 30px。如果两条规则都设置同一属性，裁决规则见[多条 CSS 声明冲突时谁赢，没有声明时值又从哪来？](#11.%20%E5%A4%9A%E6%9D%A1%20CSS%20%E5%A3%B0%E6%98%8E%E5%86%B2%E7%AA%81%E6%97%B6%E8%B0%81%E8%B5%A2%EF%BC%8C%E6%B2%A1%E6%9C%89%E5%A3%B0%E6%98%8E%E6%97%B6%E5%80%BC%E5%8F%88%E4%BB%8E%E5%93%AA%E6%9D%A5%EF%BC%9F)。

标题即使知道了字号和行高，也要等布局给它分配可用宽度才能确定在哪里换行。`width: auto` 这样的计算值也要经过布局，结合所在容器等约束，才能得到 used value (使用值)。

#### DOM 和盒不是一一对应

`display` 等属性决定一个元素生成什么盒，但 DOM 节点和盒不是一一对应的：

- `display: none` 的元素不生成盒（各种隐藏方式的差异见[隐藏内容时，布局、指针、焦点和读屏各受什么影响？](#16.%20%E9%9A%90%E8%97%8F%E5%86%85%E5%AE%B9%E6%97%B6%EF%BC%8C%E5%B8%83%E5%B1%80%E3%80%81%E6%8C%87%E9%92%88%E3%80%81%E7%84%A6%E7%82%B9%E5%92%8C%E8%AF%BB%E5%B1%8F%E5%90%84%E5%8F%97%E4%BB%80%E4%B9%88%E5%BD%B1%E5%93%8D%EF%BC%9F)）。
- `display: contents` 的元素自己不生成盒，子元素照常生成。
- 一个文本节点换行后，会对应多个行内片段。

布局再按父容器约束和前面内容的尺寸，确定各个盒或片段的宽高、坐标和顺序。Blink 的 fragment tree (片段树)和 Gecko 的 frame tree (帧树)都是这类布局数据的具体表示。一个 DOM 节点可以不参与布局，也可以产生多个布局片段。

图里两路输入在计算样式处汇合。注意同一个 `#sort-controls` 怎样从 DOM 节点变成一个 flex 容器，其中的两个按钮由布局横向排开。图中的数值来自下一节的教学样式。

![DOM 节点和 CSS 规则经过匹配、计算样式、盒生成和布局约束，形成片段结构](../../frontend/browser/resources/browser-basics-rules-to-layout.svg)

### 报表页的纵向布局可以手算

要算 April 换到哪里，先算出点击前两个行位的位置。沿用同一棵 `<main>` 子树，给它配一份尺寸固定的教学 CSS。规则清掉默认的标题上外边距和列表缩进，把摘要图变成独立的块，再把 `width`、`height` 统一解释为含内边距和边框的 `border-box` 尺寸。完整规则见[盒子的尺寸怎样计算，块和浮动怎样在流里排开？](#12.%20%E7%9B%92%E5%AD%90%E7%9A%84%E5%B0%BA%E5%AF%B8%E6%80%8E%E6%A0%B7%E8%AE%A1%E7%AE%97%EF%BC%8C%E5%9D%97%E5%92%8C%E6%B5%AE%E5%8A%A8%E6%80%8E%E6%A0%B7%E5%9C%A8%E6%B5%81%E9%87%8C%E6%8E%92%E5%BC%80%EF%BC%9F)。

```css
*, *::before, *::after { box-sizing: border-box; }
html, body { display: block; margin: 0; padding: 0; }
body { font: 16px Arial, sans-serif; }
main { display: block; width: 100%; padding: 24px; }
h1 { display: block; margin: 0 0 12px; font-size: 24px; line-height: 30px; font-weight: 700; }
img { display: block; width: 320px; height: 180px; margin: 0 0 12px; }
#sort-controls { display: flex; gap: 8px; margin: 0 0 12px; }
button { display: inline-flex; width: 128px; height: 36px; margin: 0; padding: 0; border: 1px solid; font: inherit; }
button svg { display: block; width: 16px; height: 16px; flex: none; }
#reports { display: block; margin: 0; padding: 0; list-style: none; }
#reports li { display: block; height: 34px; margin: 0; padding: 0; line-height: 34px; }
```

在宽 720 CSS 像素的视口里，以左上角为 `(0, 0)`，向下累加各块高度和间距。

1. `main` 宽 720，左右各扣 24 的内边距，内容区宽 `720 − 2×24 = 672`。顶部也有 24 的内边距，所以标题从 `y = 24` 开始，高 30，到 `y = 54`。
2. 标题下留 12，图片从 `y = 66` 到 `246`。再留 12 到 `258`，工具栏高 36，到 `294`。工具栏里的两个按钮横排，各宽 128，中间留 8，所以它们的左右边分别是 `24、152` 和 `160、288`。
3. 工具栏下再留 12，第一行从 `y = 306` 开始。两行各高 34，分占 `306–340` 和 `340–374`。`main` 再加底部 24 的内边距，总高 `374 + 24 = 398`。

> [!example] 实测核对：headless Chrome 157.0.8103.50
> 把 `<main>` 子树放进测量页并应用上面的 CSS，图片用本地 `data:` 占位替代。测得 `innerWidth = 720`、`innerHeight = 433`、`devicePixelRatio = 1`。`getBoundingClientRect()`（后文几何 API 一节详解）读数以视口左上为原点、单位 CSS px，与手算一致：
>
> | 元素 | x, y | width × height | 边缘 |
> |---|---:|---:|---:|
> | `main` | `0, 0` | `720 × 398` | 内容区起点 `(24, 24)`，宽 `672` |
> | `h1#summary` | `24, 24` | `672 × 30` | 下边 `54` |
> | `img` | `24, 66` | `320 × 180` | 下边 `246` |
> | `#sort-controls` | `24, 258` | `672 × 36` | 下边 `294` |
> | `ol#reports` | `24, 306` | `672 × 68` | 下边 `374` |
> | May 行 / April 行 | `24, 306` / `24, 340` | 各 `672 × 34` | `306–340`、`340–374` |
>
> 图对应点击前的读数。沿图片、工具栏和两条列表项的上边缘，可以逐段核对纵向坐标。
>
> ![720 CSS 像素视口中报表标题、图片、按钮行与两条列表项的纵向位置](../../frontend/browser/resources/browser-basics-layout-geometry.svg)

这个例子里，点击只交换两个等高行的位置。April 移到 `306–340`，May 移到 `340–374`，前面各块的坐标照旧。如果改的是前面盒子的高度，后面的盒也要跟着移。摘要图能提前留出 `320×180`，在这里是因为 CSS 已给了明确的宽高。只有 HTML 宽高、还要让图片随容器缩放时，怎样留位见[图片的宽高属性](#%E5%AE%BD%E9%AB%98%E5%B1%9E%E6%80%A7%E6%80%8E%E6%A0%B7%E9%98%B2%E6%AD%A2%E5%B8%83%E5%B1%80%E8%B7%B3%E5%8A%A8%EF%BC%9F)。

### 布局结果怎样变成屏幕上的像素？

布局交出盒子和文字片段的几何。绘制还要决定每个位置画什么、按什么顺序画，例如先画一行的背景、再画文字。摘要图的盒子可以已经占位，真正的图像像素则要等图片可用。把这些绘制内容转成像素，再把各部分组装到一起，才能显示一帧。

之后的步骤因引擎而异，下面以一个公开实现为例。

#### Chromium RenderingNG 实例

如果每次滚动都从头生成整个视口的像素，简单静止页尚可承受。报表滚动一小段时，这会反复栅格化大部分没变的内容。Chromium 的这条管线把绘制项和影响它们的变换、裁剪、滚动等属性交给合成器，再按图块生成和复用像素。每个图块要维护失效与资源占用。下图用于说明这种复用的粒度，章节中的测量只核对几何和布局次数。

按 Chromium RenderingNG 架构文档（核对于 2026-11-11）：

1. **Pre-paint** 计算 transform、clip、effect、scroll 四类 property trees (属性树)，并标记失效的显示项或图块。
2. **Paint** 按绘制顺序生成 display items (显示项)，把共享同一属性状态的显示项分组为 paint chunks (绘制块)。
3. **Commit** 把显示列表和属性树交给合成器；**layerize** 按可独立合成的视觉关系把绘制块组织成一层或多层。
4. **Raster** 把可见空间切成相邻的 tile (图块)，每个栅格任务处理覆盖到某个矩形图块的绘制项；互不依赖的图块可以并行。一个绘制项可以跨多个图块，各图块只得到自己那部分像素。长页面可以复用已栅格的图块，滚动时补画新进入视口的区域。
5. **Activate** 产生描述图块摆放和视觉效果的 compositor frame (合成帧)；**Viz** 汇总各可见表面的合成帧，由 GPU 执行 Draw 画出屏幕像素。

![同一报表从已提交的绘制数据与图层进入相邻 tile 栅格区域，再由合成帧描述标题、图片、按钮和两条列表项](../../frontend/browser/resources/browser-basics-tiles-to-frame.svg)

图沿用点击前的报表布局。先在上半部分看一张摘要图从 `(24, 66)` 到 `(344, 246)`，跨了 2 列、3 行。每个相交的 tile 只生成自己范围内的图片像素，组成帧后看不到 tile 的边线。为便于手算，图用 `3×4` 的教学网格，宽 `3×240 = 720`，高 `3×100 + 98 = 398`，正好覆盖 `main`。视口比它高 `433 − 398 = 35px`。真实引擎按图层属性、视口、失效范围和设备条件安排图块。

Firefox 的公开说明也从 DOM/CSS 得到布局 frame，再生成 WebRender 显示列表、场景和帧，具体表示和进程安排不同。所以这些阶段名只描述 Chromium，不是网页标准规定的固定流水线。

### 一次改动会让哪些结果失效？

点击结束，April 和 May 在 DOM 中已交换。对刚才那份固定尺寸的布局，标题和图片还在原位，两行的几何对应关系需要更新。若 CSS 还按行号配色，行序变化也可能使一些旧样式失效。下表用几种改动对照会受影响的结果。

| 对报表页做什么 | 可能要更新什么 | 仅凭操作名称推不出什么 |
|---|---|---|
| 把两行从 May、April 调成 April、May | 受影响的样式、几何和绘制结果 | 失效范围取决于选择器依赖、布局关系与引擎优化 |
| 只把按钮文字颜色改成强调色 | 重算适用样式，更新相应绘制 | 尺寸和换行不变时，几何通常可复用 |
| 改宽度、字体或会占空间的内容 | 受影响盒子的尺寸和后续位置，再更新绘制 | 重新布局的范围不一定只限于被改的节点 |
| 改 `transform` 或 `opacity` | 某些实现路径可跳过布局，甚至复用绘制结果 | 不能凭属性名保证只走合成或使用 GPU |
| DOM 或样式写入后读取几何 | 若所需样式或布局已失效，读取前同步更新 | 同一个几何 API 并非每次调用都触发布局 |

reflow (重排)和 repaint (重绘)是常见的工程说法，指“重新布局”和“重新绘制”，不是可以跨浏览器比较的指标。一个节点尺寸变化后，排在后面的内容可能都要移动；属性变了但几何没失效时，也可能不必重做布局。`transform` 和 `opacity` 常被选作动画属性，是因为它们在某些渲染路径中能绕过布局或复用绘制内容；目标页面是否真走这条路，要看目标浏览器的性能录制（动画层面的取舍见[过渡和关键帧动画怎样选，怎样不伤性能和可访问性？](#17.%20%E8%BF%87%E6%B8%A1%E5%92%8C%E5%85%B3%E9%94%AE%E5%B8%A7%E5%8A%A8%E7%94%BB%E6%80%8E%E6%A0%B7%E9%80%89%EF%BC%8C%E6%80%8E%E6%A0%B7%E4%B8%8D%E4%BC%A4%E6%80%A7%E8%83%BD%E5%92%8C%E5%8F%AF%E8%AE%BF%E9%97%AE%E6%80%A7%EF%BC%9F)）。

处理器返回时 DOM 已是新顺序，但浏览器不保证每个任务结束就画一帧，读取几何也不会让屏幕立即多画一帧。上表最后一行是脚本能直接撞上的成本，下面先看几何 API 各量什么，再看读取为什么会卡住。

### 哪个几何 API 回答哪个测量问题？

几组几何 API 回答的是不同问题。选错时读到的数值看起来正常，回答的却是另一个问题：

| API | 返回什么 | 不含什么 / 要留意 |
|---|---|---|
| `offsetWidth` / `offsetHeight` | 边框盒的整数宽高（多片段时取轴对齐包围范围）；占布局空间的滚动条计入 | 不含 margin；忽略元素和祖先上的 transform |
| `clientWidth` / `clientHeight` | padding 区的整数尺寸 | 不含 border 和占空间的滚动条；普通 inline 元素或无盒元素返回 `0`；标准模式下根元素表示视口尺寸 |
| `scrollWidth` / `scrollHeight` | 滚动区域的整数尺寸，可大于客户区 | 不含 border；大于客户区不保证用户能滚动 |
| `scrollLeft` / `scrollTop` | 当前滚动位置，可写 | 规范类型允许小数，浏览器可能取整；零点和正负方向取决于书写方向 |
| `offsetLeft` / `offsetTop` | 第一个边框盒片段相对 `offsetParent` 的偏移 | 参照系分三种情况（见下文）；忽略 transform |
| `getBoundingClientRect()` | 变换后边框片段相对布局视口的包围矩形，可为小数 | 不含 margin；结果是读取时的快照，不随后续滚动或布局更新 |

单位都是 CSS 像素，不是设备物理像素。占空间的滚动条会减少 `clientWidth` / `clientHeight`；覆盖在内容上的滚动条通常不占这部分空间。普通 inline 元素即使有文字，`clientWidth` 也是 0：本地测试页里一个普通 `span` 读到 `clientWidth = 0`、`offsetWidth = 101`。

#### 用一组固定数字对照 offsetWidth 与 clientWidth

用两个独立的盒子看清同一个 `width` 为什么能读出不同的数。两个盒子都声明宽 320px，左右 padding 各 16px、border 各 1px，`box-sizing` 决定 320px 写在图中哪条边上。假设横排书写、滚动条不占布局空间。

~~~css
.content-box { box-sizing: content-box; width: 320px; padding-inline: 16px; border: 1px solid; }
.border-box  { box-sizing: border-box;  width: 320px; padding-inline: 16px; border: 1px solid; }
~~~

| `box-sizing` | content 宽度 | `clientWidth` | `offsetWidth` | 计算 |
|---|---:|---:|---:|---|
| `content-box` | 320px | 352px | 354px | content `320` + padding `16×2` = 352；再 + border `1×2` = 354 |
| `border-box` | 286px | 318px | 320px | 总宽 `320` − border `1×2` = 318；再 − padding `16×2` = 286 |

![content、padding、border、margin 的层次，以及两种 box-sizing 下 offsetWidth 与 clientWidth 的计算](../../frontend/browser/resources/dom-box-metrics.svg)

margin 不在这两个值里，所以它们都不能直接当作元素与相邻元素的间距。

#### 滚动区域与 scrollTop

例如要判断报表卡片里的说明文字是不是比盒子高，需要比较内容能延伸到哪里和盒子能显示多少。`scrollHeight > clientHeight` 表示内容超出可用高度。还能不能通过拖动或脚本滚动，要再看 `overflow`。

~~~javascript
const hasVerticalOverflow = element.scrollHeight > element.clientHeight;
const currentY = element.scrollTop;
element.scrollTop = 0; // 在普通向下溢出的例子中，回到滚动起点
~~~

`overflow: hidden` 会裁剪内容，用户不能直接滚动，脚本仍可以写 `scrollTop` 移动滚动位置。`overflow: visible` 可以读到溢出的高度，但这个盒子没有形成可滚动的容器，写入 `scrollTop` 不会移动它。

书写方向会改变零点。`direction: rtl` 的横向溢出容器从右端开始，初始 `scrollLeft = 0`，向左滚动时读数为负。设 `scrollWidth = 240`、`clientWidth = 100`，可滚动距离是 `240 − 100 = 140`，合法范围就是 `−140…0`；写入正数会被限制回 0。带弹性回弹的浏览器还可能在用户拖过边界时暴露范围外的偏移，这是实现差异。所以判断“已到顶 / 已到底”时，要结合方向和范围，不能假设偏移总是非负整数。

> [!info] Chrome 157 本地测试页的读数
> 两个盒子 `scrollHeight` 都是 200、`clientHeight` 都是 80；写入 `scrollTop = 30.5` 后，`hidden` 盒读回 `31`，`visible` 盒仍为 `0`。上面的 RTL 容器写入 `-20.5` 读回 `-20`，写入 `25` 被限制为 `0`。规范允许小数，这一版 Chrome 做了取整。

根元素是例外。标准模式下，`document.documentElement.scrollHeight` 返回视口滚动区域高度与视口高度的较大值，`clientHeight` 是扣除占空间滚动条后的视口高度。

#### offsetLeft 相对谁：offsetParent 的三种情况

拖动示例用 `offsetLeft` / `offsetTop` 记卡片在容器里的起点。要把读数加上指针位移，需要先知道这两个值从哪里开始量。

1. **元素是 `body`，或没有布局盒**：返回 0。
2. **其他元素的 `offsetParent` 为 `null`**：返回第一个盒片段的边框边缘相对初始包含块原点的位置。例如没有祖先为固定定位建立包含块时，`position: fixed; left: 55px; top: 30px` 的元素得到 `offsetParent === null`，`(offsetLeft, offsetTop) = (55, 30)`；此时初始包含块原点与布局视口左上角重合。
3. **`offsetParent` 存在**：从元素第一个盒片段的边框外缘，减去 `offsetParent` 第一个盒片段的 padding edge，即内边距靠边框的一侧。

`offsetParent` 的选取由定位方式、表格结构、包含块等条件决定，见[定位元素参照谁](#14.%20%E5%AE%9A%E4%BD%8D%E5%85%83%E7%B4%A0%E5%8F%82%E7%85%A7%E8%B0%81%EF%BC%8C%E4%B8%BA%E4%BB%80%E4%B9%88%E5%A4%A7%20z-index%20%E8%BF%98%E4%BC%9A%E8%A2%AB%E7%9B%96%E4%BD%8F%EF%BC%9F)。拖动卡片时匹配的是第三种。容器设了 `position: relative`，卡片绝对定位，容器就是它的 `offsetParent`。卡片没有外边距，`left: 0; top: 0` 对齐容器边框内侧，起点便是 `(0, 0)`。

#### getBoundingClientRect 与 transform

`offsetWidth` 一类的 offset 属性按布局结果取值，忽略 `transform`。要量变换后的范围，用 `getBoundingClientRect()`。它先拿到每个盒片段经变换后的矩形。对下面这种有宽有高的普通片段，结果是能包住它们的最小轴对齐矩形。没有布局盒时返回全 0 的矩形。坐标以 layout viewport (布局视口)左上角为原点。

用一个单独的元素看布局宽度和变换后矩形为什么不同。把 `#target` 放在 `body` 内，假设没有定位或变换过的祖先，也没有滚动或缩放。

~~~css
#target {
  position: absolute; left: 100px; top: 100px;
  box-sizing: content-box; width: 100px; height: 40px; border: 2px solid;
  transform-origin: 0 0;
  transform: translate(20px, 12px) scale(1.5);
}
~~~

1. 布局边框盒宽 `100 + 2×2 = 104`、高 `40 + 2×2 = 44`。`offsetWidth` / `offsetHeight` 忽略变换，仍是 `104 × 44`。
2. CSS 按声明顺序把变换矩阵相乘，应用到点上时右侧函数先作用。这里以原来的左上角为原点先放大，再平移。左上角在缩放中不动，向右 20、向下 12 后，视口坐标从 `(100, 100)` 变成 `(120, 112)`。
3. 尺寸来自放大倍数，宽 `104 × 1.5 = 156`，高 `44 × 1.5 = 66`。所以图中的 `rect.left = 120` 是从视口原点量到左边缘的坐标，宽度另读 `rect.width`。

![transform 使边框盒从布局尺寸变为视口矩形；rect.left 是从视口原点到左边缘的距离](../../frontend/browser/resources/dom-viewport-rect.svg)

> [!info]- 零宽或零高片段：规范算法与实现不一致
> CSSOM View 草案规定：若每个片段都至少有一边为 0，返回第一个片段；否则对宽或高至少一项非 0 的片段求包围范围，零宽非零高的片段也算在内。Chrome 157.0.8103.51 的合成页里，三个零宽非零高的片段实际返回了最后一个片段；混有普通片段和零宽尾片时，也没有把尾片纳入。依赖这类退化片段时，要按目标浏览器验证。本章的数值例子都用普通非退化盒子。

#### 判断元素是否与视口重叠

如果只是问两个矩形是否有重叠，可以直接比较四条边。标准模式下，根元素的 `clientWidth` / `clientHeight` 给出扣除占位滚动条后的布局视口尺寸。比如元素的左边刚好等于视口宽度时，两者只有边缘相接，交叠面积为零。

~~~javascript
function overlapsLayoutViewport(element) {
  const rect = element.getBoundingClientRect();
  const root = document.documentElement;
  return root.clientWidth > 0 && root.clientHeight > 0 &&
    rect.width > 0 && rect.height > 0 &&
    rect.bottom > 0 && rect.top < root.clientHeight &&
    rect.right > 0 && rect.left < root.clientWidth;
}
~~~

这个函数只检查两个矩形的重叠，裁剪、遮挡和透明度要另看。移动端 pinch-zoom (双指缩放)时，眼前的 visual viewport (视觉视口)可以只盖住布局视口的一部分。要测那一小块，把 `window.visualViewport` 的 `offsetLeft`、`offsetTop` 当作它在布局视口里的左上角，加上 `width` 和 `height` 得到右边和下边，再做同样的矩形比较。

只想异步知道元素何时与视口或某个根相交时，`IntersectionObserver` 通常比反复读矩形更合适，用法见[图片和音视频该怎样写语义、定地址、选文件和定加载时机？](#6.%20%E5%9B%BE%E7%89%87%E5%92%8C%E9%9F%B3%E8%A7%86%E9%A2%91%E8%AF%A5%E6%80%8E%E6%A0%B7%E5%86%99%E8%AF%AD%E4%B9%89%E3%80%81%E5%AE%9A%E5%9C%B0%E5%9D%80%E3%80%81%E9%80%89%E6%96%87%E4%BB%B6%E5%92%8C%E5%AE%9A%E5%8A%A0%E8%BD%BD%E6%97%B6%E6%9C%BA%EF%BC%9F)。

### 为什么读几何值会让脚本停下来？

#### 读取必须返回当前值

假设一次点击里先把 April 移到第一行，紧接着读它的 `getBoundingClientRect().top`。正常情况下，浏览器可以先把布局标为待更新，等脚本结束后再处理。此刻读取却要求给出新位置，浏览器得先把必要的样式和布局算完，才能让 JavaScript 继续。如果早先的改动没影响这次读数，浏览器就可以复用已有结果。图中的分岔取决于读取需要的数据是否已更新。

![几何读取遇到失效布局时，浏览器先同步更新再把当前值交回脚本](../../frontend/browser/resources/geometry-read-flow.svg)

这种同步布局，Chrome 文档称为 forced reflow (强制重排)，也常叫强制布局。脚本要等它算完才继续，等待多久取决于此前哪些数据失效、影响范围多大、实现能复用多少，不是 API 本身的固定成本。同样的契约也适用于 `getComputedStyle()`：它要返回当前样式，所以在样式已失效时也可能先同步重算样式。

#### 把读和写分批

用两个彼此不影响宽度的普通块隔离读写顺序的成本。它们的边框盒分别宽 100px 和 160px，没有最小、最大宽度约束和变换。目标是各加宽 10px，再核对读回的宽度。`border-box` 让脚本可用同一个边框盒口径读写。

~~~html
<div id="width-demo">
  <div class="item" style="width: 100px"></div>
  <div class="item" style="width: 160px"></div>
</div>
~~~

~~~css
#width-demo .item { box-sizing: border-box; padding: 4px; border: 1px solid; }
~~~

两种写法都先取出同一批元素，各自从 100px、160px 开始。

~~~javascript
const items = Array.from(document.querySelectorAll("#width-demo .item"));
~~~

逐项写后读时，每次写入让布局过期，随即又要得到当前宽度。

~~~javascript
const widthsAfterEachWrite = [];
for (const item of items) {
  item.style.width = (item.offsetWidth + 10) + "px";
  widthsAfterEachWrite.push(item.offsetWidth);
}
~~~

如果每个新值只依赖自己的原宽度，不需要观察前一项写入后的中间几何，就先读完所有原值，再统一写入；要验证结果时，在最后集中读：

~~~javascript
const nextWidths = items.map((item) => item.offsetWidth + 10);
items.forEach((item, index) => {
  item.style.width = nextWidths[index] + "px";
});
const widthsAfterBatch = items.map((item) => item.offsetWidth);
~~~

逐项版本写入 110px 就立即读回一次，写入 170px 再读回一次。批量版本先读到 `[100, 160]`，两次写入之间没有读取。末尾第一次读取时可以处理两项变更，第二次就能复用更新后的布局。两个版本最终都读到 `[110, 170]`。

> [!example] 实测：headless Chrome 157.0.8103.51 的布局次数
> 探针在开始记录前先读一次两个元素的 `offsetWidth`，保证初始布局已算好；然后用 Chrome DevTools Protocol（CDP）记录脚本段内的 `Layout` 完成事件。逐项写后读观察到 2 次布局，批量读写并在末尾读回观察到 1 次。若开始时布局本已失效，批量代码开头的读取也会先触发一次更新。这只说明这个小例子里读写次序的影响，不证明任何批量写法在所有页面都更快。

排查时的顺序是：先在性能录制里确认出现了同步布局，再找出让数据失效的写入和紧跟其后的读取，把读集中到写之前。性能录制怎样区分处理时长、布局与绘制成本，见[用户觉得慢时，怎样从指标走到证据？](#55.%20%E7%94%A8%E6%88%B7%E8%A7%89%E5%BE%97%E6%85%A2%E6%97%B6%EF%BC%8C%E6%80%8E%E6%A0%B7%E4%BB%8E%E6%8C%87%E6%A0%87%E8%B5%B0%E5%88%B0%E8%AF%81%E6%8D%AE%EF%BC%9F)。

### 跨浏览器的结论停在哪一层？

用 Web 标准解释点击后的 DOM 状态、应该得到的几何及 API 读数。要判断浏览器为此做了多少工作，再看目标引擎的性能录制。上面的 pre-paint、tile 和 Viz 是读 Chromium 录制时可能用到的名称。

报表增长到成千上万行时，要先分清网络传输、服务端查询、客户端计算和已挂载节点的样式与布局成本。虚拟滚动主要减少同时挂载的 DOM 节点，不会减少已下载的数据，也不消除对全量数据的计算，见[长列表的成本在哪里，分页和虚拟化各省掉什么？](#58.%20%E9%95%BF%E5%88%97%E8%A1%A8%E7%9A%84%E6%88%90%E6%9C%AC%E5%9C%A8%E5%93%AA%E9%87%8C%EF%BC%8C%E5%88%86%E9%A1%B5%E5%92%8C%E8%99%9A%E6%8B%9F%E5%8C%96%E5%90%84%E7%9C%81%E6%8E%89%E4%BB%80%E4%B9%88%EF%BC%9F)。

### 画面跟上了，地址还没有

画面里 April 已在 May 上方。与此同时，摘要图的盒子能先布好局，再等图片到达。顺读可先沿这个问题看[图片和音视频支线](#6.%20%E5%9B%BE%E7%89%87%E5%92%8C%E9%9F%B3%E8%A7%86%E9%A2%91%E8%AF%A5%E6%80%8E%E6%A0%B7%E5%86%99%E8%AF%AD%E4%B9%89%E3%80%81%E5%AE%9A%E5%9C%B0%E5%9D%80%E3%80%81%E9%80%89%E6%96%87%E4%BB%B6%E5%92%8C%E5%AE%9A%E5%8A%A0%E8%BD%BD%E6%97%B6%E6%9C%BA%EF%BC%9F)，弄清资源何时请求、怎样留位。

主线接下来处理点击留下的另一个问题。地址仍是 `/reports/42?sort=recent#summary`，刷新或分享得到的还是最近优先。见[怎样让前进、后退和分享都恢复应有的排序](#7.%20%E5%9C%B0%E5%9D%80%E5%8F%98%E4%BA%86%EF%BC%8C%E6%B5%8F%E8%A7%88%E5%99%A8%E4%BB%80%E4%B9%88%E6%97%B6%E5%80%99%E5%8A%A0%E8%BD%BD%E6%96%B0%E6%96%87%E6%A1%A3%EF%BC%8C%E7%95%8C%E9%9D%A2%E7%8A%B6%E6%80%81%E4%BD%95%E6%97%B6%E8%AF%A5%E5%86%99%E8%BF%9B%20URL%EF%BC%9F)。

> [!info]- 来源
> - **渲染机会与更新渲染（概览、失效表、跨浏览器结论）。** [WHATWG HTML §8.1.7 Event loops, update the rendering](https://html.spec.whatwg.org/multipage/webappapis.html#update-the-rendering)，Living Standard，更新于 2026-11-11，核对于 2026-11-12。规范定义渲染机会和更新渲染中的样式、布局等步骤；绘制、栅格化和合成的分层是概念说明。
> - **样式表、规则与计算值 / 使用值。** [CSS Syntax Level 3 §8.1](https://www.w3.org/TR/css-syntax-3/#style-rules)，W3C Candidate Recommendation Draft（2026-10-01）；[CSSOM §6.1、§6.4](https://www.w3.org/TR/cssom-1/#css-rules)，W3C Working Draft（2021-08-26），`CSSStyleSheet` 与规则对象；[CSS Cascading and Inheritance Level 5 §§4.4–4.5](https://www.w3.org/TR/css-cascade-5/#computed-values)，W3C Candidate Recommendation Snapshot（2022-01-13）。核对于 2026-11-11。
> - **DOM 与盒不一一对应（`display:none`、`display:contents`、盒生成）。** [CSS Display Level 3 §2.5](https://www.w3.org/TR/css-display-3/#box-generation)，W3C Candidate Recommendation Draft（2026-06-05），核对于 2026-11-11。
> - **Chromium RenderingNG 实例与 Firefox 对照。** [RenderingNG architecture, Rendering pipeline structure, stages 2–12](https://developer.chrome.com/docs/chromium/renderingng-architecture#rendering-pipeline-structure)；[Key data structures in RenderingNG](https://developer.chrome.com/docs/chromium/renderingng-data-structures)，§§The immutable fragment tree、Property trees、Display lists and paint chunks、Compositor frames（Tiles、Quads and surfaces）；[Firefox Rendering Overview](https://firefox-source-docs.mozilla.org/gfx/RenderingOverview.html)、[Gecko Layout Overview](https://firefox-source-docs.mozilla.org/layout/LayoutOverview.html)。公开引擎实现说明，核对于 2026-11-11。
> - **报表页布局实测。** 本地 headless Chrome `157.0.8103.50`，720×433 视口、DPR 1，`getBoundingClientRect()` 读数；只核对教学 CSS 下的几何。
> - **几何 API 对照表。** `offsetWidth` / `offsetHeight` 忽略变换、量边框盒片段：[W3C CSSOM View §7, HTMLElement 扩展](https://www.w3.org/TR/cssom-view-1/#extensions-to-the-htmlelement-interface)；`clientWidth` / `clientHeight` 的 inline / 无盒返回 0、边框与滚动条、根元素例外，`scrollHeight` 根元素取较大值：[§6 Element 扩展](https://www.w3.org/TR/cssom-view-1/#extensions-to-the-element-interface)；CSS 像素：[§2.1](https://www.w3.org/TR/cssom-view-1/#css-pixels)。W3C Working Draft，2025-09-16，核对于 2026-11-12。
> - **`box-sizing` 计算。** [CSS Sizing Level 3 §3.3, Box Edges for Sizing](https://www.w3.org/TR/css-sizing-3/#box-sizing)，W3C Working Draft，2026-09-04，核对于 2026-11-12。
> - **滚动尺寸与滚动能力。** [CSSOM View Editor’s Draft §6](https://drafts.csswg.org/cssom-view/#extensions-to-the-element-interface) 定义 `scrollHeight` 的测量和小数滚动位置。[CSS Overflow Level 3 §2.3、§3.1](https://drafts.csswg.org/css-overflow-3/) 定义滚动原点，以及 `hidden` 可用脚本滚动、`visible` 不形成滚动容器。取整读数来自本地 Chrome 157 合成页。
> - **弹性回弹暴露范围外偏移是实现差异。** [CSSWG issue 4011](https://github.com/w3c/csswg-drafts/issues/4011)、[WebKit bug 198597](https://bugs.webkit.org/show_bug.cgi?id=198597)，2026-11-12 核对时仍无统一约定；未实测 Safari。
> - **`offsetParent` 三分支与 `getBoundingClientRect()` 片段联合、快照、零尺寸片段规则；布局视口、视觉视口及其偏移。** [W3C CSSOM View §2、§6–7、§12](https://www.w3.org/TR/cssom-view-1/)，W3C Working Draft，2025-09-16，核对于 2026-11-12。零尺寸片段的 Chrome 行为来自本地 Chrome 157.0.8103.51 合成页。
> - **transform 函数的合成顺序。** [CSS Transforms Level 1 §2, Transform Rendering Model](https://drafts.csswg.org/css-transforms/#transform-rendering)，Editor’s Draft，2025-11-30。
> - **IntersectionObserver 异步报告位置关系、不以像素级显示结果为目标。** [W3C Intersection Observer §1](https://www.w3.org/TR/intersection-observer/#introduction)，Working Draft，2023-10-18，核对于 2026-11-12。
> - **强制重排的条件与读写分批建议。** [Chrome Performance Insights: Forced reflow](https://developer.chrome.com/docs/performance/insights/forced-reflow)，更新于 2025-10-08；描述针对 Chrome 实现。
> - **读写分批的本地探针。** headless Chrome `157.0.8103.51`，CDP 记录 `Layout` 完成事件：记录前先读 `offsetWidth`；逐项写后读 2 次、批量写入末尾读回 1 次；结果均为 `[110, 170]`。不作跨版本性能承诺。
## 6. 图片和音视频该怎样写语义、定地址、选文件和定加载时机？

[上一章](#5.%20DOM%20%E6%94%B9%E5%8A%A8%E5%90%8E%E6%B5%8F%E8%A7%88%E5%99%A8%E9%87%8D%E5%81%9A%E4%BA%86%E4%BB%80%E4%B9%88%EF%BC%8C%E8%AF%BB%E5%87%A0%E4%BD%95%E5%80%BC%E4%B8%BA%E4%BB%80%E4%B9%88%E4%BC%9A%E5%8D%A1%E4%BD%8F%E8%84%9A%E6%9C%AC%EF%BC%9F)算出了首屏摘要图 `/report-summary.png` 的盒子，即使文件尚未到达也能留位。现在在报表 42 的首屏下方加一张趋势图，对比四月和五月的合计。先决定怎样表达这张图和它在哪里，再决定取哪个文件、什么时候取。下例的趋势图用 640×360 的 `report-chart-640.webp` 表示，文件名和尺寸是教学用值。

### 图片在页面里承担什么角色？

趋势图要把“五月合计更高”传给读者。即使加载失败或读者用读屏，也要能得到这条信息。图像用 `<img>`，在它的 `alt` 属性里写 alternative text (替代文本)。每张图要替代的内容，取决于它在页面上的用途。

| 图片用途 | `alt` 怎样写 | 报表页里的例子 |
|---|---|---|
| 纯装饰，不增加信息 | `alt=""`，让辅助技术跳过它 | 标题旁的花纹 |
| 传达信息 | 用一句话说出页面需要的信息 | 趋势图：`四月与五月的报表合计对比，五月更高` |
| 是链接或按钮的唯一内容 | 写控件的用途，而不是图案 | 只有放大镜图标的按钮：`搜索报表` |
| 复杂图表 | 简短 `alt` 说内容和主要结论，完整数据交给旁边的正文或数据表 | 多月趋势图配一张数据表 |

如果图旁边的文字和数据表已经给出了相同结论和数据，图只作重复呈现时可以用 `alt=""`。提示性的 `title` 和替代文本有不同用途。表单控件则通过与它关联的可见 `<label>` 命名，见[表单控件怎样命名和提交](#10.%20%E8%A1%A8%E5%8D%95%E6%8E%A7%E4%BB%B6%E6%80%8E%E6%A0%B7%E5%91%BD%E5%90%8D%E3%80%81%E6%8F%90%E4%BA%A4%E5%92%8C%E6%A0%A1%E9%AA%8C%EF%BC%8C%E6%89%8D%E5%AF%B9%E6%89%80%E6%9C%89%E4%BA%BA%E5%8F%AF%E7%94%A8%EF%BC%9F)。

如果点缩略图是要打开完整图片，就用带 `href` 的链接，文案说明去向。若是切换当前页面中的图表，则用按钮。`href="#"` 本身就是一个片段导航地址，具体怎么定位和记历史见[只改片段时发生什么](#%E5%8F%AA%E6%94%B9%E7%89%87%E6%AE%B5%E6%97%B6%E5%8F%91%E7%94%9F%E4%BB%80%E4%B9%88)。

如果要在另一个标签页打开大图并保留报表，可以写 `target="_blank"`。按当前 HTML 标准，只要没写 `rel="opener"`，它默认具有 `noopener` 效果，新页面无法通过 `opener` 引用报表页。显式写 `rel="noopener"` 可以把意图留在标记上，也照顾较旧的浏览器。

### 资源地址相对哪个基准解析？

替代文本解决了图表达什么，`<img src>` 接着告诉浏览器从哪里取文件。`<a href>` 也用同一套规则把相对地址补全。这里用报表地址说明计算过程，URL 的分量与用途见[导航一章](#7.%20%E5%9C%B0%E5%9D%80%E5%8F%98%E4%BA%86%EF%BC%8C%E6%B5%8F%E8%A7%88%E5%99%A8%E4%BB%80%E4%B9%88%E6%97%B6%E5%80%99%E5%8A%A0%E8%BD%BD%E6%96%B0%E6%96%87%E6%A1%A3%EF%BC%8C%E7%95%8C%E9%9D%A2%E7%8A%B6%E6%80%81%E4%BD%95%E6%97%B6%E8%AF%A5%E5%86%99%E8%BF%9B%20URL%EF%BC%9F)。

| 写法 | 示例 | 解析方式 |
|---|---|---|
| 绝对 URL（带 `https:` 这类 scheme 前缀） | `https://example.com/a.png` | 直接使用自身的 scheme 和地址；`mailto:team@example.com` 也是绝对 URL，只是没有主机 |
| 根相对路径 | `/assets/report-chart-640.webp` | 沿用基准 URL 的 scheme、主机和端口，从路径开头解析 |
| 文档相对路径 | `../assets/report-chart-640.webp` | 从基准 URL 所在目录开始，按路径段解析 |

文档基准 URL 默认就是报表页地址 `https://reports.example/reports/42?sort=recent#summary`。路径末尾是 `42` 且没有斜杠，换算相对路径时会用它所在的 `/reports/` 作为起点。给出新的路径时，原来的查询串和片段不会附过去。

- `assets/report-chart-640.webp` 拼到 `/reports/` 后面，请求 `https://reports.example/reports/assets/report-chart-640.webp`。
- `../assets/report-chart-640.webp` 先从 `/reports/` 上退一级，请求 `https://reports.example/assets/report-chart-640.webp`。
- `/assets/report-chart-640.webp` 从路径根开始，在本例也得到 `https://reports.example/assets/report-chart-640.webp`。

`<base href>` 可以指定另一个解析基准。换成 `https://cdn.example.net/reports/42/` 后，根相对地址请求的是 `https://cdn.example.net/assets/report-chart-640.webp`。新的基准以斜杠结尾，`../assets/report-chart-640.webp` 从 `/reports/42/` 上退一级，所以得到 `https://cdn.example.net/reports/assets/report-chart-640.webp`。这里变的是资源 URL，文档自身的 origin (源)仍由该文档的导航决定。

把本机文件路径 `/project/site/image.png` 写进这份 HTTPS 页面，它也会被当成根相对 URL。浏览器向报表服务器请求 `https://reports.example/project/site/image.png`，因此文件必须由服务器在那个路径上提供。

### 从多个候选里下载哪个文件？

一个 `src` 就能显示趋势图。若所有设备都下载同一份大图，窄屏可能拿到用不上的像素。为同一画面准备 640×360 和 1280×720 两个文件，浏览器就可以结合盒子展示宽度与 device pixel ratio (设备像素比，DPR)选一个。

- `srcset` 列出候选文件。`640w`、`1280w` 是各文件本身的像素宽度。
- `sizes` 告诉浏览器布局会给图片留多宽（CSS 像素）。浏览器往往在能测到盒子之前就要选文件，因此这里把布局条件提前写到标记里。

趋势图沿用报表主栏左右各 24px 的内边距，最多展示到 640px 宽。这个例子假设滚动条不占布局空间。视口宽不超过 `640 + 48 = 688px` 时，图片宽度取视口减去 48px，否则取 640px。`sizes` 与 CSS 表达的是同一个宽度。

~~~html
<img class="report-responsive"
     src="/assets/report-chart-640.webp"
     srcset="/assets/report-chart-640.webp 640w,
             /assets/report-chart-1280.webp 1280w"
     sizes="(max-width: 688px) calc(100vw - 48px), 640px"
     width="640" height="360"
     alt="四月与五月的报表合计对比，五月更高">
~~~

~~~css
.report-responsive {
  display: block;
  width: min(calc(100vw - 48px), 640px);
  height: auto;
}
~~~

> [!example] 理想文件宽度
> DPR 是一个 CSS 像素对应的设备像素数。理想文件宽度 = 展示宽度 × DPR。
>
> - 视口宽 `368px`，留出内边距后可用 `368 − 48 = 320px`。DPR 为 2 时，目标是 `320 × 2 = 640` 像素，通常选 `640w`。
> - 视口宽 `1024px`，内边距之后还有 `1024 − 48 = 976px`，按上限展示 640px。DPR 为 2 时，目标是 `640 × 2 = 1280` 像素，通常选 `1280w`。
>
> 这个乘法只说明目标。浏览器还会综合可用候选、缩放、缓存和自身策略来选，不保证一定选中某个候选。

两个常见错误：

- **宽度描述符没写 `sizes`。** 浏览器默认按 `100vw` 估算。图片实际只占半屏时，可能下载用不上的像素。
- **只改 CSS。** 若图搬到 320px 宽的侧栏而漏改 `sizes`，上例在宽屏仍按 640px 选图。对下一节会用到的 `loading="lazy"`，可以在 `sizes` 列表开头加 `auto,`，让支持的浏览器按布局后的实际宽度选择，后续尺寸仍留给不支持的浏览器。

上面的两个文件保留同一画面，只改变像素多少。若手机上还需要放大关键趋势、裁掉两侧，用 `<picture>` 和带 `media` 条件的 `<source>` 选构图。示例在视口不宽于 640px 时用 800×600（4:3）的裁切，其他时候用 `<img>` 的 640×360（16:9）文件。两种构图各自声明宽高，共用 `<img>` 的替代文本。

~~~html
<picture>
  <source media="(max-width: 640px)"
          srcset="/assets/report-narrow-crop.webp"
          width="800" height="600">
  <img class="report-responsive"
       src="/assets/report-wide-crop.webp"
       width="640" height="360"
       alt="四月与五月的报表合计对比，五月更高">
</picture>
~~~

### 什么时候开始请求？

文件选好后，还要决定什么时候取。首屏摘要图要尽快出现，沿用默认的立即加载。首屏下方的趋势图若也立即请求，慢网上可能占用摘要图的带宽，用户也未必会滚到那里。只需推迟普通图片时，保留真实地址，把 `loading="lazy"` 加到上一节的 `<img>` 上。下面沿用它的展示样式，固定用 640 像素宽的候选，单独看这个属性的作用。用户快速滚到图的位置时，仍可能等一会儿。

~~~html
<img
  class="report-responsive"
  src="/assets/report-chart-640.webp"
  alt="四月与五月的报表合计对比，五月更高"
  width="640"
  height="360"
  loading="lazy">
~~~

几条规则决定这个属性能不能按预期工作：

- **真实地址要写在 `src` 或 `srcset` 里。** 浏览器只认标准属性；只写 `data-src` 时根本不会发起请求。
- **“接近视口”的距离由浏览器决定。** 它不是可依赖的固定值。
- **脚本被禁用时不延迟。** HTML 标准规定此时 `loading="lazy"` 按立即加载处理，否则网站可以在不运行脚本的情况下，从图片请求的时间推测用户滚动到了哪里。因为真实地址留在 HTML 里，脚本被禁用的用户照样能看到图片；这一点与后文用 JavaScript 改写 `src` 的自定义做法不同。

#### 宽高属性怎样防止布局跳动？

浏览器可能在文件到达前就要布局。比如 CSS 把趋势图缩到 320px 宽，又用 `height: auto` 保持比例，浏览器还缺一个比例才能算高度。先用 HTML 的 `width` 和 `height` 提供比例，下载后再用图片的自然比例。

> [!example] 预留高度的演算
> 上例 `width="640" height="360"`，宽高比是 `640 : 360 = 16 : 9`。CSS 让图片宽 `320px`、`height: auto` 时，文件到达前预留高度为 `320 × 9 ÷ 16 = 180px`。
>
> 如果实际文件是 `800 × 600`，比例是 `4 : 3`。浏览器拿到自然尺寸后把高度改成 `320 × 3 ÷ 4 = 240px`，下方内容被推下 `240 − 180 = 60px`。

使用自然比例时，宽高属性应与所选文件的比例一致。若设计要求不同裁切的图都占同样的盒子，可以固定盒子的 `aspect-ratio`，再用 `object-fit` 决定图像怎样放进去。在 DevTools 模拟慢网，用[上一章的 `getBoundingClientRect()`](#5.%20DOM%20%E6%94%B9%E5%8A%A8%E5%90%8E%E6%B5%8F%E8%A7%88%E5%99%A8%E9%87%8D%E5%81%9A%E4%BA%86%E4%BB%80%E4%B9%88%EF%BC%8C%E8%AF%BB%E5%87%A0%E4%BD%95%E5%80%BC%E4%B8%BA%E4%BB%80%E4%B9%88%E4%BC%9A%E5%8D%A1%E4%BD%8F%E8%84%9A%E6%9C%AC%EF%BC%9F)比较自然尺寸可用前后的盒高，就能核对留位是否正确。

#### 首屏主图为什么不能延迟？

Largest Contentful Paint (最大内容绘制，LCP)衡量视口中最大的那块主要内容何时画出。如果首屏摘要图是这块内容，浏览器晚发现它就晚一些才能开始下载，最早能画出的时间也跟着推迟。把图的地址写进初始 HTML，沿用默认的立即加载，让浏览器边解析边发现这张图。

请求已被发现，但性能录制显示它仍被其他资源拖住时，可以给少数关键图加 `fetchpriority="high"`。这是给浏览器的优先级提示，实际调度还要看资源竞争和浏览器实现。

LCP 怎样测、慢在哪一段，见[用户觉得慢时，怎样从指标走到证据？](#55.%20%E7%94%A8%E6%88%B7%E8%A7%89%E5%BE%97%E6%85%A2%E6%97%B6%EF%BC%8C%E6%80%8E%E6%A0%B7%E4%BB%8E%E6%8C%87%E6%A0%87%E8%B5%B0%E5%88%B0%E8%AF%81%E6%8D%AE%EF%BC%9F)。

### CSS 隐藏的图片会被请求吗？

会。CSS 只决定元素显示与否，不推迟普通 `<img src>` 的请求。按 HTML 标准，图片默认立即获取；只要 `<img>` 带着 URL 进入文档，即使它处在 `display: none` 的祖先里，浏览器也可以去取。

横幅轮播一次通常只展示一张。比如归档截图中只能看到当前的中秋活动图。若想知道那些还没显示的图会不会请求，得看初始 HTML 有没有交出地址。

![归档电商横幅：中秋活动图，两侧有左右切换箭头，左侧列出商品分类](../../archive/front-end/0-1_Learning_Notes/HTML/banner.png)

下面用独立的月报和季报横幅复现这个条件。两项都在 HTML 里，样式只展示带 `.current` 的月报。

~~~html
<ul class="report-banner">
  <li class="current">
    <a href="/reports/monthly">
      <img src="/assets/monthly-banner.jpg" alt="查看月度订单报表">
    </a>
  </li>
  <li>
    <a href="/reports/quarterly">
      <img src="/assets/quarterly-banner.jpg" alt="查看季度订单报表">
    </a>
  </li>
</ul>
~~~

~~~css
.report-banner {
  position: relative;
  overflow: hidden;
  aspect-ratio: 16 / 5;
  margin: 0;
  padding: 0;
  list-style: none;
}
.report-banner li { position: absolute; inset: 0; display: none; }
.report-banner li.current { display: block; }
.report-banner img { display: block; width: 100%; height: 100%; object-fit: cover; }
~~~

两个 URL 在 HTML 创建时就已给出，季度项虽然 `display: none`，浏览器仍可以请求它。若要由应用决定请求时机，初始状态不写真实 `src`，选中该项时再设置。

> [!info] 实测：隐藏图片被请求并解码
> Chromium `157.0.8103.51` 的本地小复现中，上例隐藏的季度图片被请求并解码。

这段代码只决定哪项显示，没有自动轮换、前后按钮、键盘操作或暂停控制，因此不是完整的轮播。真正的自动轮播要提供这些操作并照顾焦点、悬停和减少动态效果的偏好；暂停义务见[过渡和关键帧动画怎样选，怎样不伤性能和可访问性？](#17.%20%E8%BF%87%E6%B8%A1%E5%92%8C%E5%85%B3%E9%94%AE%E5%B8%A7%E5%8A%A8%E7%94%BB%E6%80%8E%E6%A0%B7%E9%80%89%EF%BC%8C%E6%80%8E%E6%A0%B7%E4%B8%8D%E4%BC%A4%E6%80%A7%E8%83%BD%E5%92%8C%E5%8F%AF%E8%AE%BF%E9%97%AE%E6%80%A7%EF%BC%9F)。

### 需要自己控制时机时，怎样用 IntersectionObserver？

`loading="lazy"` 由浏览器挑选时机。如果报表要求图一进入距视口 200px 的范围就开始加载，可以监听滚动并逐张读取 `getBoundingClientRect()`。图一多，每次滚动都得读一批坐标，若刚改过 DOM 还可能[同步更新布局](#%E4%B8%BA%E4%BB%80%E4%B9%88%E8%AF%BB%E5%87%A0%E4%BD%95%E5%80%BC%E4%BC%9A%E8%AE%A9%E8%84%9A%E6%9C%AC%E5%81%9C%E4%B8%8B%E6%9D%A5%EF%BC%9F)。`IntersectionObserver` (相交观察器)让浏览器异步报告相交状态，应用在收到通知时设置真实地址。下面这些需求适合自己接管。

- 观察范围是某个滚动容器，而不是视口；
- 要指定提前多远开始加载，或可见到什么比例才触发；
- 目标进入范围时，除了加载图片还要做别的事。

下例先显示占位图。真实趋势图的地址先放在 `data-src` 中，等它进入视口附近的预加载区才交给 `src`。查询和观察都限在这个组件的一批图上。

在这个顶层页面里，假定没有中间容器裁剪图片。`root: null` 使用顶层视口，`rootMargin: "200px 0px"` 把它的上下边各扩 200px。图片上边离视口下缘还有 260px 时，初始通知里的 `isIntersecting` 为 `false`。向下滚动 100px 后只差 160px，图片就进入了扩展区。`threshold: 0` 让这次相交变化产生通知。

~~~html
<div id="report-images">
  <img src="/assets/chart-placeholder.svg"
       data-src="/assets/report-chart-640.webp"
       alt="四月与五月的报表合计对比，五月更高"
       width="640" height="360">
</div>
~~~

~~~javascript
const observer = new IntersectionObserver((entries) => {
  for (const entry of entries) {
    if (!entry.isIntersecting) continue;

    const image = entry.target;
    const src = image.dataset.src;
    if (!src) continue;

    image.src = src;
    image.removeAttribute("data-src");
    observer.unobserve(image);
  }
}, { root: null, rootMargin: "200px 0px", threshold: 0 });

const imageBatch = document.querySelector("#report-images");
for (const image of imageBatch.querySelectorAll("img[data-src]")) {
  observer.observe(image);
}
// 组件卸载时，由拥有该观察器的组件调用 observer.disconnect()。
~~~

一次回调带来多个条目时，逐个处理。

1. `isIntersecting` 为 `false` 时继续观察。已经设置过真实地址的图片没有 `data-src`，也可跳过。
2. 进入范围且仍有 `data-src` 时，给 `src` 赋真实地址。浏览器从这一步开始加载，命中缓存时可以直接拿到文件。
3. 移除 `data-src` 并调用 `unobserve`，这张图便退出观察。

图中虚线框表示原视口，蓝框表示扩展区。看趋势图仍在视口外、刚进入蓝框的那一刻，以及下面哪一步真正触发了加载。

![false 继续观察；true 时赋值 src 触发浏览器加载真实图片，另行移除 data-src 并停止观察](../../frontend/browser/resources/image-lazy-observer-lifecycle.svg)

若改为观察某个滚动容器，用它作为容器内目标的 `root`。根边距扩大的是根矩形，中间祖先的裁剪仍然生效。页面嵌在 iframe 时，`root: null` 仍使用隐式的顶层根。

这套做法还有几处边界：

- **`isIntersecting` 不等于“至少一像素可见”。** 目标与（扩展后的）根矩形边缘刚好接触时，它也可能为 `true`，此时交集面积为零。它也不能证明图片没被其他元素遮挡。
- **回调仍在主线程上运行。** 通知是异步发送的，但回调在页面的事件循环中执行，里面做重活照样占用主线程。
- **观察结束时只代表地址已设置。** 图片是否成功由 `load` / `error` 通知。如果需要重试，由应用另做有上限的重试。
- **脚本未运行时会留在占位图。** 需要在这种情况下也显示趋势图，可以在 `<noscript>` 里另放真实的 `<img>`。

组件卸载时调用 `disconnect()`，停止其余还在观察的目标。

只有必须兼容不支持 IntersectionObserver 的浏览器时，才用 `scroll` / `resize` 事件加几何检查作回退：挂载时先检查一次，之后的检查要节流（见[怎样包装一个函数而不弄丢参数、this 和结果？](#25.%20%E6%80%8E%E6%A0%B7%E5%8C%85%E8%A3%85%E4%B8%80%E4%B8%AA%E5%87%BD%E6%95%B0%E8%80%8C%E4%B8%8D%E5%BC%84%E4%B8%A2%E5%8F%82%E6%95%B0%E3%80%81this%20%E5%92%8C%E7%BB%93%E6%9E%9C%EF%BC%9F)）；卸载时移除监听器，并取消尚未执行的定时检查，避免回调继续引用已移除的 DOM 节点。

### 音频和视频还要写什么？

如果趋势图后面还要放一段报表解说或操作演示，使用 `<audio>` 和 `<video>`。选文件时先考虑设备能播放哪种格式。安排下载时要区分播放器、封面、媒体数据和字幕，用户能看见封面时，视频本身还可以没有开始下载。

语义上：

- 写 `controls`，用户才能用浏览器自带的控件开始、暂停和调节播放。不要用视觉样式冒充媒体控件。
- 各浏览器和平台支持的格式与编解码器不同，可以按目标环境提供多个 `<source>`，浏览器选第一个能播的。
- 字幕用 `<track>` 提供。
- 给视频写宽高或比例，降低播放器加入布局时的跳动。

加载时机上：

- `preload` 提示浏览器怎样预加载媒体数据。示例的 `metadata` 表示先取时长等元数据即可。即使写 `preload="none"`，播放器的 `poster` 封面图仍可能立即下载。
- 在支持媒体懒加载的浏览器里，`loading="lazy"` 把封面和媒体加载推迟到接近视口。恢复加载后，`preload` 仍是给浏览器的提示。首屏需要尽快显示的封面可以沿用默认加载时机。
- `autoplay` 只是自动播放请求，可能被浏览器的自动播放策略拒绝。

~~~html
<audio controls loading="lazy" preload="metadata">
  <source src="/media/summary.ogg" type="audio/ogg">
  <source src="/media/summary.mp3" type="audio/mpeg">
</audio>

<video controls loading="lazy" preload="metadata"
       width="640" height="360" poster="/media/preview.jpg">
  <source src="/media/demo.webm" type="video/webm">
  <source src="/media/demo.mp4" type="video/mp4">
  <track kind="captions" src="/media/demo.zh.vtt" srclang="zh" label="中文字幕">
</video>
~~~

> [!info] 媒体元素 `loading` 的支持情况（核对于 2026-11-12）
> HTML 标准已为 `<audio>`、`<video>` 定义 `loading`。Chrome 148（2026-05 发布）起支持；其他浏览器需按目标环境核验。不支持的浏览器忽略这个属性，按 `preload` 行事。

### 这些选择交给谁检验？

首屏用摘要图尽快显示主要内容，首屏以下的趋势图可以晚些下载。先在网络记录里找选中的候选和开始请求的时刻，再读文件到达前后的盒高，分别核对下载和留位。

对首屏体验的影响见[LCP 的测量和诊断](#55.%20%E7%94%A8%E6%88%B7%E8%A7%89%E5%BE%97%E6%85%A2%E6%97%B6%EF%BC%8C%E6%80%8E%E6%A0%B7%E4%BB%8E%E6%8C%87%E6%A0%87%E8%B5%B0%E5%88%B0%E8%AF%81%E6%8D%AE%EF%BC%9F)。同一张图再次访问时能否用缓存，见[发布新版本时怎样保护缓存和旧页面](#51.%20%E5%8F%91%E5%B8%83%E6%96%B0%E7%89%88%E6%9C%AC%E6%97%B6%EF%BC%8C%E6%80%8E%E6%A0%B7%E8%AE%A9%E7%BC%93%E5%AD%98%E5%92%8C%E8%BF%98%E5%BC%80%E7%9D%80%E7%9A%84%E6%97%A7%E9%A1%B5%E9%9D%A2%E9%83%BD%E4%B8%8D%E5%87%BA%E9%94%99%EF%BC%9F)。若处理的是按钮上的小图标，可以另看[图标载体怎样选](#52.%20%E5%9B%BE%E6%A0%87%E8%AF%A5%E7%94%A8%E8%A1%8C%E5%86%85%20SVG%E3%80%81%E5%A4%96%E9%83%A8%E5%9B%BE%E7%89%87%E3%80%81%E9%9B%AA%E7%A2%A7%E5%9B%BE%E8%BF%98%E6%98%AF%E5%9B%BE%E6%A0%87%E5%AD%97%E4%BD%93%EF%BC%9F)。

图片地址决定浏览器要取哪份资源。回到报表页自身的地址，下一章看[点击改变排序后，怎样让地址和前进、后退也恢复正确的界面](#7.%20%E5%9C%B0%E5%9D%80%E5%8F%98%E4%BA%86%EF%BC%8C%E6%B5%8F%E8%A7%88%E5%99%A8%E4%BB%80%E4%B9%88%E6%97%B6%E5%80%99%E5%8A%A0%E8%BD%BD%E6%96%B0%E6%96%87%E6%A1%A3%EF%BC%8C%E7%95%8C%E9%9D%A2%E7%8A%B6%E6%80%81%E4%BD%95%E6%97%B6%E8%AF%A5%E5%86%99%E8%BF%9B%20URL%EF%BC%9F)。

> [!info]- 来源
> - 替代文本按用途写，邻近正文已重复呈现同一信息时可以使用空 `alt`：W3C WAI [Images Tutorial](https://www.w3.org/WAI/tutorials/images/) 与 [Alt Decision Tree](https://www.w3.org/WAI/tutorials/images/decision-tree/)。表单控件的名称见 [Labeling Controls](https://www.w3.org/WAI/tutorials/forms/labels/)。
> - `target="_blank"` 默认 `noopener`：WHATWG HTML Living Standard，[Links / `noopener`](https://html.spec.whatwg.org/multipage/links.html#link-type-noopener)，最后更新于 2026-11-11，核验于 2026-11-12。
> - 文档基准 URL、`<base>` 与相对 URL 解析：WHATWG HTML Living Standard，[Document base URLs](https://html.spec.whatwg.org/multipage/urls-and-fetching.html#document-base-urls) 和 [Determining the origin](https://html.spec.whatwg.org/multipage/document-sequences.html#determining-the-origin)，以及 URL Standard 的 [Basic URL parser](https://url.spec.whatwg.org/#concept-basic-url-parser)。
> - 图片与媒体 `loading` 的延迟条件（含脚本禁用时不延迟）、`preload` 优先级与 poster 延迟：WHATWG HTML Living Standard，[Lazy loading attributes](https://html.spec.whatwg.org/multipage/urls-and-fetching.html#lazy-loading-attributes)（最后更新于 2026-11-11）与 [Media elements](https://html.spec.whatwg.org/multipage/media.html#attr-media-loading)（最后更新于 2026-11-12）；`fetchpriority`：[Fetch priority attributes](https://html.spec.whatwg.org/multipage/urls-and-fetching.html#fetch-priority-attributes)，最后更新于 2026-11-11，核验于 2026-11-12。
> - `picture`、`source`、`img`、宽高属性、`srcset`、`sizes`（含仅用于懒加载图片的 `sizes="auto"`）、图片默认立即获取与媒体元素：WHATWG HTML Living Standard，[Embedded content](https://html.spec.whatwg.org/multipage/embedded-content.html)、[Images / parsing a sizes attribute](https://html.spec.whatwg.org/multipage/images.html#parsing-a-sizes-attribute)、[Media elements](https://html.spec.whatwg.org/multipage/media.html)，均最后更新于 2026-11-12，核验于 2026-11-12。
> - LCP 图片不宜延迟加载，高优先级提示只给少数关键资源：web.dev，[Optimize Largest Contentful Paint](https://web.dev/articles/optimize-lcp)，最后更新于 2025-03-31，访问于 2026-11-12。
> - 图片按需请求如何替代手写脚本见 [Browser-level image lazy loading](https://web.dev/articles/browser-level-image-lazy-loading)。一张大图与多种分辨率的传输取舍见 [Serve responsive images](https://web.dev/articles/serve-responsive-images)。
> - Chrome 媒体懒加载的版本与使用条件：[New in Chrome 148](https://developer.chrome.com/blog/new-in-chrome-148#lazy_loading_for_video_and_audio_elements)（发布于 2026-05-05）与 [Lazy-load video and audio](https://developer.chrome.com/docs/modern-web-guidance/guides/performance/lazy-load-video-and-audio)，访问于 2026-11-12。
> - `root`、`rootMargin`、初始通知、阈值、异步通知与边缘相接时的 `isIntersecting`：W3C [Intersection Observer](https://www.w3.org/TR/intersection-observer/)，Working Draft 2023-10-18，§2.2–2.4、§3.2.2–3.2.5、§3.2.7–3.2.8；W3C 页面列为最新发布稿，核验于 2026-11-12。
> - `aspect-ratio`：[CSS Box Sizing Module Level 4](https://www.w3.org/TR/css-sizing-4/#aspect-ratio)，Working Draft 2026-09-04；`object-fit`：[CSS Images Module Level 3](https://www.w3.org/TR/css-images-3/#the-object-fit)，Candidate Recommendation Draft 2023-12-18；`getBoundingClientRect`：[CSSOM View Module](https://www.w3.org/TR/cssom-view-1/)，Working Draft 2025-09-16。
> - 轮播需要的操作控制：W3C [WAI-ARIA APG Carousel Pattern](https://www.w3.org/WAI/ARIA/apg/patterns/carousel/)，核验于 2026-11-12。隐藏横幅图片被请求并解码：Chromium `157.0.8103.51` 本地复现（原稿记录），仅说明该版本行为与标准一致。
## 7. 地址变了，浏览器什么时候加载新文档，界面状态何时该写进 URL？

报表 42 打开时是 May → April。点“最早优先”后，[处理器已把两行移成 April → May](#4.%20%E4%B8%80%E6%AC%A1%E7%82%B9%E5%87%BB%E6%80%8E%E6%A0%B7%E4%BC%A0%E6%92%AD%E5%88%B0%E5%A4%84%E7%90%86%E5%99%A8%EF%BC%8C%E5%A4%84%E7%90%86%E5%99%A8%E8%AF%A5%E6%80%8E%E6%A0%B7%E6%B3%A8%E5%86%8C%E5%92%8C%E6%B8%85%E7%90%86%EF%BC%9F)，地址栏却还保留着 `sort=recent`。此时复制链接给同事，对方看到的会是原来的顺序。本章要让初次打开、点排序和按后退都显示地址所表达的排序。

直接打开带新查询参数的链接也能做到，但那会重新加载文档。报表的数据已经在当前页面里，所以先分清导航、页内定位和历史项更新，再决定用哪一种。

### URL 由哪些分量组成，各交给谁

把首次打开的 `https://reports.example/reports/42?sort=recent#summary` 拆开，就能分清哪部分交给服务器，哪部分留给浏览器。

| 分量 | 本例 | 作用 |
|---|---|---|
| scheme (方案) | `https:` | 这类地址按什么规则处理，本例使用 HTTPS |
| host (主机) | `reports.example` | 资源所在的主机名 |
| port (端口) | 省略，HTTPS 默认 443 | 服务器上的哪个端口 |
| path (路径) | `/reports/42` | 要哪份资源 |
| query (查询) | `?sort=recent` | 以什么参数看这份资源 |
| fragment (片段) | `#summary` | 文档里的哪个位置 |

对 HTTP(S) URL，origin (源)由 scheme、host、port 三者确定，本例序列化成 `https://reports.example`。同源策略与这里的 History API 改写规则都会用到 origin。URL 还允许用户名和密码分量，应用地址应避免携带它们。其他 scheme 的结构可以不同，例如 `mailto:reports@example.test` 没有主机分量。

三个分量的分工决定了状态该放哪里：

- **path 标识这份资源。** 服务器用 `/reports/42` 和 `/reports/43` 区分两份报表。
- **query 带上视图参数。** 排序、筛选、页码这类参数可以随请求发给服务器，由它生成对应的 HTML。若响应可以缓存，HTTP 缓存也会按带查询串的请求地址区分 `?sort=recent` 和 `?sort=oldest`。
- **fragment 给浏览器定位。** 它留在浏览器里。`#summary` 用于定位文档中 `id="summary"` 的标题，同文档片段导航的条件在后面说明。

所以本例把排序放进 query：它是同一份报表的视图参数，分享链接时要带上，服务器也可以据此输出首屏。“定位到摘要”放进 fragment：它只关系到浏览器滚到哪里。全部界面状态（URL、查询缓存、全局 store、组件、服务端）怎样分配所有者，见[一份界面状态该由谁持有？](#39.%20%E4%B8%80%E4%BB%BD%E7%95%8C%E9%9D%A2%E7%8A%B6%E6%80%81%E8%AF%A5%E7%94%B1%E8%B0%81%E6%8C%81%E6%9C%89%EF%BC%9F)。

### 在脚本里读写 URL：location、URL 与 URLSearchParams

用 `location` 读当前文档的地址。`search` 取完整查询串，包含开头的问号。

| 属性 | 本例的值 | 说明 |
|---|---|---|
| `href` | 完整 URL | 赋值会触发导航 |
| `protocol` | `"https:"` | 带结尾冒号 |
| `host` / `hostname` | `"reports.example"` | `host` 含非默认端口，`hostname` 不含 |
| `port` | `""` | 非默认端口才有值 |
| `pathname` | `"/reports/42"` | |
| `search` | `"?sort=recent"` | 保留开头的 `?` |
| `hash` | `"#summary"` | 保留开头的 `#` |
| `origin` | `"https://reports.example"` | 只读 |

要从查询串取出 `sort`，或者只改它并保留其余分量，可以先创建一个 `URL` 对象，再用它的 `searchParams`（类型是 `URLSearchParams`）。

```javascript
const url = new URL(location.href);
const sort = url.searchParams.get("sort"); // "recent"
url.searchParams.set("sort", "oldest");
// url.href 为 "https://reports.example/reports/42?sort=oldest#summary"
```

这时改的是内存里的 `url` 对象。下一节的导航和 History API 才会把它交给浏览器使用。

- `searchParams.get("sort")` 在参数缺失时返回 `null`；存在时返回的总是字符串，`?year=2026` 读出来是 `"2026"`，不是数字。
- `getAll()` 读同名的多个值；`set()` 替换所有同名值；`append()` 追加一项。
- 修改后，`URLSearchParams` 按 `application/x-www-form-urlencoded` 规则重新序列化**整个**查询串。例如 `?q=a%20b&sort=recent` 改了 `sort` 之后变成 `?q=a+b&sort=oldest`，没动过的 `q` 也从 `%20` 变成了 `+`。两种写法对它自己的解析器等价，但服务器若按别的规则解析，可能看到不同的值。
- 给 `new URL()` 指定基准，就能解析相对地址。例如 `new URL("?sort=oldest#summary", location.href)` 在本例得到同一个目标。资源路径中斜杠怎样影响基准，见[资源地址相对哪个基准解析](#%E8%B5%84%E6%BA%90%E5%9C%B0%E5%9D%80%E7%9B%B8%E5%AF%B9%E5%93%AA%E4%B8%AA%E5%9F%BA%E5%87%86%E8%A7%A3%E6%9E%90%EF%BC%9F)。

### 五种写地址的方式

用两件事选择 API。先决定要不要保留已加载的文档，再决定后退时应不应该回到旧地址。表中以本例在同一标签页中操作为前提。

| 操作 | 文档 | 历史 |
|---|---|---|
| 打开另一个地址：点击 `<a>`、给 `location.href` 赋值、调用 `location.assign()` | 改 query 时加载新的 `Document`，符合下文条件的片段导航沿用当前文档 | 通常新增一项 |
| `location.replace(url)` | 同上 | 替换当前项 |
| `location.reload()` | 用当前地址重新加载文档，资源仍可能来自缓存 | 不增加 |
| `history.pushState(state, "", url)` | 保留当前文档，不发请求 | 新增一项 |
| `history.replaceState(state, "", url)` | 保留当前文档，不发请求 | 修改当前项 |

对于本例的 HTTPS 文档，History API 可以改 path、query、fragment，其余分量要保留。`pushState()` 和 `replaceState()` 当场改地址和历史项，不触发 `popstate` 或 `hashchange`。页面内容仍由应用更新。若要服务器为新地址生成 HTML，则用普通导航。

在历史中移动用 `history.back()`、`history.forward()` 或 `history.go(n)`。正数前进，负数后退，`go(0)` 重新加载当前页。历史列表中没有目标项时，页面保持原样。它可以包含不同 origin 的页面，后退时浏览器会按原来保存的目标恢复。

`pushState` 还是 `replaceState`，看用户是否期望后退能撤销这次变化。排序是用户主动选择的视图，本例用 `pushState()`，后退回到上一种排序；输入框里每敲一个字都写一次地址时，用 `replaceState()` 更合适，否则历史里会堆满中间状态。

### 让排序跟随地址栏与前进后退

这里用 `pushState()` 保留文档，复用 [DOM 章的 `applySort(reports, controls, sort)`](#%E7%A7%BB%E5%8A%A8%E5%B7%B2%E6%9C%89%E8%8A%82%E7%82%B9%EF%BC%9A%E6%8A%8A%E6%8A%A5%E8%A1%A8%E9%87%8D%E6%8E%92%E6%88%90%20April%E3%80%81May)，把已有行移动成新顺序。首次打开和前进、后退时，从当前 URL 取一个排序值交给它。用户点另一种排序时要多一步，先把新地址推入历史，再更新 DOM。

新版 `/reports.js` 由 DOM 章的 `applySort()`、下方的两个函数和[首章末尾的 `readyState` 检查](#%E6%99%9A%E5%88%B0%E7%9A%84%E8%84%9A%E6%9C%AC%E6%80%8E%E6%A0%B7%E4%B8%8D%E9%94%99%E8%BF%87%20DOMContentLoaded)组成。就绪检查负责调用 `initializeReportControls()`。

```javascript
function sortFromUrl() {
  return new URL(location.href).searchParams.get("sort") === "oldest"
    ? "oldest"
    : "recent";
}

function initializeReportControls() {
  const controls = document.querySelector("#sort-controls");
  const reports = document.querySelector("#reports");
  if (!controls || !reports) return;

  function syncSortFromUrl() {
    applySort(reports, controls, sortFromUrl());
  }

  function chooseSort(sort) {
    if (sort !== "recent" && sort !== "oldest") return;
    if (sort === sortFromUrl()) return;
    const url = new URL(location.href);
    url.searchParams.set("sort", sort);
    history.pushState(null, "", url.href);
    syncSortFromUrl();
  }

  controls.addEventListener("click", (event) => {
    const target = event.target instanceof Element ? event.target : null;
    const button = target?.closest("button[data-sort]");
    if (!button || !controls.contains(button)) return;
    chooseSort(button.dataset.sort);
  });
  window.addEventListener("popstate", syncSortFromUrl);

  syncSortFromUrl();
  for (const button of controls.querySelectorAll("button[data-sort]")) {
    button.disabled = false;
  }
}
// 末尾的 readyState 就绪检查与上一版相同
```

写地址时只改 `sort`，所以路径、其他查询参数的值和 `#summary` 都保留。用户直接打开同事的 `sort=oldest` 链接时，服务器可以按地址输出 April → May 和对应按钮状态，首帧就对得上。若服务器仍只输出最近优先，初始化的 `syncSortFromUrl()` 会把现有行和按钮改对。

会话历史保存这两个地址项。它们共享同一份 DOM 和脚本运行状态，所以每次换到另一项时，要由应用把行序和按钮恢复到该地址应有的样子。

| 操作 | 当前历史项与地址 | 行序和按钮怎样更新 |
|---|---|---|
| 首次打开 | 第 1 项 `?sort=recent#summary` | 初始化读出 `recent`，May → April，两个按钮依次为 `true`、`false` |
| 点“最早优先” | `pushState()` 新增第 2 项 `?sort=oldest#summary` | `chooseSort()` 直接调用同步函数，April → May，按钮变为 `false`、`true` |
| 后退 | 回到第 1 项 `?sort=recent#summary` | `popstate` 触发同步函数，恢复 May → April 和原按钮状态 |
| 前进 | 回到第 2 项 `?sort=oldest#summary` | `popstate` 再按地址恢复 April → May 和对应按钮状态 |

`pushState()` 的第一个参数可以把普通对象等可结构化克隆的值随历史项保存。切换到这项时从 `event.state` 读，平时可从 `history.state` 读。本例传 `null`，排序的来源始终是 URL。

用户继续后退到另一个文档时，浏览器可能从 back/forward cache (前进/后退缓存，BFCache) 恢复整个旧页面，包括当时的 DOM 和 JavaScript 状态。重新加载时，HTTP 缓存可以提供旧响应，再由浏览器建立文档。[页面恢复时怎样重连和对账](#%E9%A1%B5%E9%9D%A2%E7%A6%BB%E5%BC%80%E5%92%8C%E8%BF%94%E5%9B%9E%E6%97%B6%EF%BC%8C%E5%85%B3%E9%97%AD%E9%80%9A%E9%81%93%E5%B9%B6%E9%87%8D%E6%96%B0%E5%AF%B9%E8%B4%A6)

### 只改片段时发生什么

从历史项 2 出发，用户若只想跳到列表，应用可以设 `location.hash = "#reports"`。目标除了 fragment 都相同，且明确带有片段，浏览器就沿用该文档。这个例子会新增历史项 3，`?sort=oldest#reports`。

进入第 3 项时，浏览器先更新地址并同步派发 `popstate`。监听器读到的仍是 `oldest`，因此排序结果保持 April → May。浏览器会定位到 `ol#reports`，另排一项任务来派发 `hashchange`。本机 Chrome 157 记录的事件顺序也是先 `popstate`、后 `hashchange`。

要区分两个看起来相近的操作。

- 在第 1 项执行 `location.assign("?sort=oldest#summary")`，虽然仍定位 `#summary`，但 query 变了，要加载新文档。新 HTML 也可能从缓存获得。
- 在第 2 项用 `pushState()` 写入 `#reports`，只更新地址和历史，页面不会滚动到列表。之后前进或后退到这一项时，仍按历史遍历处理。第 1、2 项之间遍历时，fragment 未变，只会收到 `popstate`。

客户端路由器也建立在这些历史项之上，但改地址和更新视图始终是两件事。路由器怎样在地址变化后加载数据、区分已提交和待定的导航，见[路由怎样把 URL 变成已提交的数据和界面？](#40.%20%E8%B7%AF%E7%94%B1%E6%80%8E%E6%A0%B7%E6%8A%8A%20URL%20%E5%8F%98%E6%88%90%E5%B7%B2%E6%8F%90%E4%BA%A4%E7%9A%84%E6%95%B0%E6%8D%AE%E5%92%8C%E7%95%8C%E9%9D%A2%EF%BC%9F)。

### 什么样的界面状态该写进 URL

写进 URL 的状态能被复制、分享、收藏和后退恢复，代价是它变成了公开的、来自外部的输入。设计时按四条处理：

1. **读出来的值必须校验。** 查询参数来自地址栏或外部链接，可以是任何字符串。本例只接受 `recent` 和 `oldest`；服务器同样要校验，不能因为前端只会写这两个值就信任它。
2. **缺失和未知值要有默认解释。** `sortFromUrl()` 把缺失、未知的值（例如 `sort=other`）都当作 `recent` 显示，但不立即改写地址；点已选中的“最近优先”会提前返回，只有选另一种排序才写回。另一种做法是加载后用 `replaceState()` 把地址规范化成合法值，代价是用户看到的地址和他打开的不同。
3. **写回会重新序列化。** 用 `URLSearchParams` 改一个参数，会按它的规则重写整个查询串（见上文 `%20` 变 `+` 的例子）。依赖查询串原样不变的代码（例如拿完整查询串做签名）要单独处理。
4. **只把可公开的值放进地址。** 人可以复制 URL，浏览器也会保存到历史。带在 path 或 query 里的值还可能进入服务器和代理日志，或由 `Referer` 发送给请求目标。默认的 `strict-origin-when-cross-origin` 会限制跨源请求带出的信息，具体仍看页面策略。会话标识的存放位置见[浏览器能把状态存在哪里？](#47.%20%E6%B5%8F%E8%A7%88%E5%99%A8%E8%83%BD%E6%8A%8A%E7%8A%B6%E6%80%81%E5%AD%98%E5%9C%A8%E5%93%AA%E9%87%8C%EF%BC%8C%E6%A0%87%E7%AD%BE%E9%A1%B5%E5%92%8C%E7%AA%97%E5%8F%A3%E4%B9%8B%E9%97%B4%E6%80%8E%E6%A0%B7%E4%BA%92%E7%9B%B8%E9%80%9A%E7%9F%A5%EF%BC%9F)。

适合写进 URL 的，是“别人打开这个链接时也应该看到”的状态：资源标识、排序、筛选、页码、选中的标签页。只属于这次操作过程的状态（输入框里尚未提交的草稿、弹窗开合、悬停）不写进 URL。

### 可取消的倒计时跳转

另用一个跳转到 `example.com` 的例子看加载新文档的路径。普通链接适合用户主动确认。如果要在 5 秒后自动打开，又要显示倒计时并允许取消，可以用同一个截止时刻决定何时更新提示、何时发起 `location.assign()`。

```html
<p id="countdown" role="status">5 秒后打开 example.com。</p>
<button id="cancel-navigation" type="button">取消</button>
```

```javascript
const message = document.querySelector("#countdown");
const cancel = document.querySelector("#cancel-navigation");
const deadline = performance.now() + 5000;
let shown = 5;

const timer = setInterval(() => {
  const remaining = Math.ceil((deadline - performance.now()) / 1000);
  if (remaining <= 0) {
    clearInterval(timer);
    cancel.disabled = true;
    message.textContent = "正在跳转…";
    location.assign("https://example.com/");
    return;
  }
  if (remaining !== shown) {
    shown = remaining;
    message.textContent = `${remaining} 秒后打开 example.com。`;
  }
}, 250);

cancel.addEventListener("click", () => {
  clearInterval(timer);
  message.textContent = "已取消跳转。";
  cancel.disabled = true;
});
```

倒计时按截止时刻重算。例如首次运行到期回调已经是 5.2 秒之后，剩余秒数就直接取到 0，立即开始导航。`250` 毫秒只决定检查频率。提示文字按秒数变化更新，避免频繁改动读屏使用的状态区域。计时器为何可能晚到，见[事件循环一章](#2.%20%E4%BA%8B%E4%BB%B6%E5%BE%AA%E7%8E%AF%E6%80%8E%E6%A0%B7%E5%AE%89%E6%8E%92%E4%BB%BB%E5%8A%A1%E3%80%81%E5%BE%AE%E4%BB%BB%E5%8A%A1%E5%92%8C%E6%B8%B2%E6%9F%93%EF%BC%9F)。

若取消监听器先运行，`clearInterval()` 会阻止归零回调执行。若归零回调先被选中，它就会禁用取消按钮、发起导航。能否取消取决于哪个处理器先运行。

### 地址与界面的交接

现在报表的两种排序可以从地址恢复，复制链接和使用浏览器后退都能得到对应的顺序。如果把同一个报表装进原生应用，页面还可能需要打开宿主提供的原生详情。紧接着的支线会用到这里的 origin 概念，说明[宿主怎样判断该由哪份文档来请求原生能力](#8.%20%E5%B5%8C%E5%85%A5%E5%8E%9F%E7%94%9F%E5%BA%94%E7%94%A8%E7%9A%84%E9%A1%B5%E9%9D%A2%EF%BC%8C%E6%80%8E%E6%A0%B7%E5%AE%89%E5%85%A8%E5%9C%B0%E8%B0%83%E7%94%A8%E5%8E%9F%E7%94%9F%E8%83%BD%E5%8A%9B%E5%B9%B6%E6%9B%B4%E6%96%B0%E9%A1%B5%E9%9D%A2%E5%8C%85%EF%BC%9F)。

主线二从同一份报表 HTML 出发，看[这份结构怎样让键盘和读屏用户也能找到并操作按钮](#9.%20%E9%A1%B5%E9%9D%A2%E7%BB%93%E6%9E%84%E6%80%8E%E6%A0%B7%E8%AE%A9%E6%89%80%E6%9C%89%E4%BA%BA%E9%83%BD%E8%83%BD%E8%AF%BB%E6%87%82%E5%92%8C%E6%93%8D%E4%BD%9C%EF%BC%9F)。

> [!info]- 来源
> - **URL 分量、origin 与序列化（“URL 由哪些分量组成”）。** [WHATWG URL Standard，URL representation](https://url.spec.whatwg.org/#url-representation) 与 [origin](https://url.spec.whatwg.org/#origin)，Living Standard（2026-10-19 更新）；片段标识次级内容：[RFC 3986 §3.5](https://www.rfc-editor.org/rfc/rfc3986.html#section-3.5)。核对日期：2026-11-12。
> - **查询参数的读取、多值与重新序列化（“在脚本里读写 URL”）。** [WHATWG URL Standard，URLSearchParams](https://url.spec.whatwg.org/#urlsearchparams-class)，Living Standard（2026-10-19 更新）：`get()`、`getAll()`、`set()`、`append()` 与 form-urlencoded 序列化。`%20` → `+` 与相对地址解析的结果在 Node.js v26.13.1 的 WHATWG `URL` 实现中复核。核对日期：2026-11-12。
> - **`location` 分量与 `assign()`/`replace()`/`reload()`（“在脚本里读写 URL”“五种写地址的方式”）。** [WHATWG HTML，Location interface](https://html.spec.whatwg.org/multipage/nav-history-apis.html#the-location-interface)，Living Standard（2026-11-11 更新）。核对日期：2026-11-12。
> - **History API 可改写 URL 的条件、state 与历史遍历（“五种写地址的方式”“让排序跟随地址栏”）。** [WHATWG HTML，History interface](https://html.spec.whatwg.org/multipage/nav-history-apis.html#the-history-interface)，Living Standard（2026-11-11 更新）：同文档 URL 改写规则、`pushState()`/`replaceState()`、`go(delta)`。核对日期：2026-11-12。
> - **普通导航、片段导航与历史步骤（“五种写地址的方式”“只改片段时发生什么”）。** [WHATWG HTML，Navigation and session history](https://html.spec.whatwg.org/multipage/browsing-the-web.html#navigate)：[fragment navigations](https://html.spec.whatwg.org/multipage/browsing-the-web.html#navigate-fragid)、[URL and history update steps](https://html.spec.whatwg.org/multipage/browsing-the-web.html#url-and-history-update-steps)、[updating the document for a history step](https://html.spec.whatwg.org/multipage/browsing-the-web.html#update-document-for-history-step-application)（同文档时先派发 popstate，fragment 变化再排队派发 hashchange）、[reloading](https://html.spec.whatwg.org/multipage/browsing-the-web.html#apply-the-reload-history-step)。Living Standard（2026-11-11 更新），核对日期：2026-11-12。
> - **`popstate`/`hashchange` 事件（“只改片段时发生什么”）。** [WHATWG HTML，Event interfaces](https://html.spec.whatwg.org/multipage/nav-history-apis.html#event-interfaces)，Living Standard（2026-11-11 更新）；事件先后另以本机 Chrome 157 回放核对。核对日期：2026-11-12。
> - **query 是缓存键的一部分、敏感值不进 URL（“URL 由哪些分量组成”“什么样的界面状态该写进 URL”）。** 缓存键至少由请求方法和目标 URI 组成：[RFC 9111 §2](https://www.rfc-editor.org/rfc/rfc9111.html#section-2)；默认 Referrer Policy 为 `strict-origin-when-cross-origin`：[W3C Referrer Policy §3](https://w3c.github.io/webappsec-referrer-policy/#referrer-policies) 与 [WHATWG Fetch，default referrer policy](https://fetch.spec.whatwg.org/#concept-request-referrer-policy)，Editor’s Draft。本轮改写时对照原文核对。
> - **倒计时的文本更新与计时器（“可取消的倒计时跳转”）。** [WHATWG DOM，Node.textContent](https://dom.spec.whatwg.org/#dom-node-textcontent)，[WHATWG HTML，Timers](https://html.spec.whatwg.org/multipage/timers-and-user-prompts.html#timers)，[WAI-ARIA 1.2，status](https://www.w3.org/TR/wai-aria-1.2/#status)。
## 8. 嵌入原生应用的页面，怎样安全地调用原生能力并更新页面包？

[上一章](#7.%20%E5%9C%B0%E5%9D%80%E5%8F%98%E4%BA%86%EF%BC%8C%E6%B5%8F%E8%A7%88%E5%99%A8%E4%BB%80%E4%B9%88%E6%97%B6%E5%80%99%E5%8A%A0%E8%BD%BD%E6%96%B0%E6%96%87%E6%A1%A3%EF%BC%8C%E7%95%8C%E9%9D%A2%E7%8A%B6%E6%80%81%E4%BD%95%E6%97%B6%E8%AF%A5%E5%86%99%E8%BF%9B%20URL%EF%BC%9F)的报表页已能在浏览器里排序和恢复地址。现在把它打包放进原生 App 的 WebView。用户仍在看报表 42，点“打开详情”却要由 App 打开原生界面。网页要向 App（下文称宿主）发送消息并等待回复，这条受控通道称为 bridge (桥接)。宿主要判断谁在请求、请求什么、当前用户能不能做。

先跟踪页面包 **report-web-17** 的一次请求，再看独立更新如何改变宿主加载的页面代码。更新源分别提供 **report-web-18** 和 **report-web-18a**，但宿主的 API 仍是 **2.0**。包名、版本、来源和返回值都是教学用值。

### 包 ID 和两个版本号各管什么

先认清三个标识。包 ID `report-web-17` 指一套具体的 HTML 和资源。bridge API 版本（2.0、2.1）说的是宿主提供哪些能力，页面包更新时用它判断能否在当前宿主上运行。每条消息里的 `protocolVersion: 1` 则让接收方知道怎样解读消息结构。这个结构称为 envelope (信封)，下例用同一个版本装入请求 ID、操作名和参数。

### 一条请求要过哪三道检查？

页面只需提出“打开报表 42”。宿主把 `openReport` 映射到自己选定的原生方法，消息传报表 ID 即可。下面用这个页面实例发出的第 17 条消息演示。

~~~json
{
  "protocolVersion": 1,
  "id": "web-17:request-17",
  "operation": "openReport",
  "payload": { "reportId": 42 }
}
~~~

宿主收到的有两部分，WebView 提供的来源信息和网页写的信封。知道页面想打开哪份报表后，还要从宿主的登录态取用户身份。

| 检查 | 回答的问题 | 依据 |
|---|---|---|
| 来源 | 哪个网页上下文发来的？ | WebView 回调的 origin、frame 信息和宿主的装载记录 |
| 参数 | 请求的是什么，格式对不对？ | 消息正文，按协议严格解析 |
| 授权 | 当前用户此刻能不能做这件事？ | 原生登录态与业务数据 |

`id` 用于把回复送回页面正在等待的请求。来源看 WebView 回调和宿主装载记录，用户是谁则从宿主的登录态取。正文里自己填的 `origin`、`isMainFrame` 或 `userId` 不参与这些判断。

#### 来源检查能证明什么，不能证明什么？

先用[导航一章的 origin (源)](#7.%20%E5%9C%B0%E5%9D%80%E5%8F%98%E4%BA%86%EF%BC%8C%E6%B5%8F%E8%A7%88%E5%99%A8%E4%BB%80%E4%B9%88%E6%97%B6%E5%80%99%E5%8A%A0%E8%BD%BD%E6%96%B0%E6%96%87%E6%A1%A3%EF%BC%8C%E7%95%8C%E9%9D%A2%E7%8A%B6%E6%80%81%E4%BD%95%E6%97%B6%E8%AF%A5%E5%86%99%E8%BF%9B%20URL%EF%BC%9F)概念比较来源。即使同源，消息仍可能来自页面内嵌的 iframe，所以还要检查它来自 main frame (主框架)，即 WebView 顶层的文档。最后用宿主的装载记录确认这次回调属于当前获准的文档，避免同源的其他页面或已替换的旧 WebView 沿用许可。装载绑定怎样建立，见[选中的目录，怎样保证就是 WebView 执行的文件？](#%E9%80%89%E4%B8%AD%E7%9A%84%E7%9B%AE%E5%BD%95%EF%BC%8C%E6%80%8E%E6%A0%B7%E4%BF%9D%E8%AF%81%E5%B0%B1%E6%98%AF%20WebView%20%E6%89%A7%E8%A1%8C%E7%9A%84%E6%96%87%E4%BB%B6%EF%BC%9F)。

文档里各段脚本共享它的来源和 frame。于是能在这份文档里运行的脚本都进入桥接的信任边界，包括第三方脚本，以及因 cross-site scripting (跨站脚本，XSS)而进入的代码。若还要展示宿主控制不了的同源内容，应当用另一来源或另一 WebView 隔离，或者不给它原生能力。页面内容的验证见[不可信报表标题怎样安全显示？](../../engineering-foundations/services/sessions-and-browser-boundaries.md#%E4%B8%8D%E5%8F%AF%E4%BF%A1%E6%8A%A5%E8%A1%A8%E6%A0%87%E9%A2%98%E6%80%8E%E6%A0%B7%E5%AE%89%E5%85%A8%E6%98%BE%E7%A4%BA%EF%BC%9F)。

#### 宿主按什么顺序处理？

以上面这条 `openReport` 为例，逐步看宿主什么时候可以真正打开详情。

1. **确认来源。** 用平台回调和当前装载绑定做上述检查，判断能否处理这份文档的消息。
2. **解析信封。** 限制消息大小和字段，确认 `protocolVersion`、`id`、`operation`、`payload` 符合协议。
3. **判断当前能否接业务。** 每次装载时宿主的 `businessReady` 从 `false` 开始。此时只接收启动用的 `bridgeHello`，等文档通过[握手和健康检查](#%E6%96%B0%E5%8C%85%E6%80%8E%E6%A0%B7%E8%AF%95%E5%90%AF%E5%B9%B6%E6%99%8B%E5%8D%87%E4%B8%BA%E7%A8%B3%E5%AE%9A%E5%8C%85%EF%BC%9F)，再开放业务调用。
4. **核对操作和参数。** 根据允许列表挑选宿主写好的处理函数。`openReport` 只接受正的安全整数 `reportId`，本例是 42。
5. **逐次判断权限。** 从原生登录态取当前主体，检查它是否有对报表 42 的 `report:read` 权限。按钮是否显示和编号是否难猜都不能说明用户权限。详见[服务怎样逐次确认这个主体能对这份资源做这个动作？](../../engineering-foundations/services/per-request-authorization.md)。
6. **执行并回复。** 宿主调用固定方法，按原请求 `id` 回信。在成功信封里，`ok` 为 `true`，`payload` 为 `{ opened: true, reportId: 42 }`。

> [!example]- 宿主入口的业务分支（中立伪代码）
> ~~~text
> handle(platformContext, isMainFrame, untrustedBody):
>   reject without executing unless platformContext.origin == platformContext.packageOrigin
>   reject without executing unless isMainFrame
>   reject without executing unless platformContext.callbackBelongsToBoundDocument
>     # 宿主由实际装载与导航建立的绑定，不是正文字段
>   request = parseAndValidateEnvelope(untrustedBody)
>   if request.operation == "bridgeHello":
>     return handleHello(request)          # 见试启一节
>   reject unless request.operation == "openReport" and businessReady
>   reject unless request.payload.reportId is a positive safe integer
>   reject unless currentNativeUser may perform report:read on request.payload.reportId
>   result = openNativeReportDetail(request.payload.reportId)
>   return { protocolVersion: 1, id: request.id, ok: true, payload: normalize(result) }
> ~~~
>
> `callbackBelongsToBoundDocument` 表示宿主的装载器和导航策略已把这个回调绑定到当前实际加载的已验证包；它不假设平台提供了可直接比较的文档 ID，具体怎样建立见[更新包要过哪三道信任检查？](#%E6%9B%B4%E6%96%B0%E5%8C%85%E8%A6%81%E8%BF%87%E5%93%AA%E4%B8%89%E9%81%93%E4%BF%A1%E4%BB%BB%E6%A3%80%E6%9F%A5%EF%BC%9F)。

#### 被拒绝时回什么？

- 来源或 frame 不满足要求时，宿主拒绝执行。Android 可以忽略，Apple 可以用平台回复接口拒绝这次调用。两条回复路径见下一节。
- 来源通过且能取得合法的 `id` 时，可以回 `{ protocolVersion: 1, id, ok: false, error: { code: "INVALID_REQUEST" } }`。这个码表示参数或格式有误。权限不足可以用 `FORBIDDEN`，信封格式相同。

### Android 与 Apple 的桥接接口有什么不同？

两端复用上面的消息格式和宿主检查。平台决定两件事，宿主从哪里读来源，以及页面从哪里等回复。先看表中 Android 的现代入口和 Apple 的 WithReply，就能跟踪同一条 `openReport` 在两边怎样往返。

| 平台入口 | 桥接形状 | 来源信息 | 回复方式 |
|---|---|---|---|
| Android `addWebMessageListener`（现代） | 异步消息对象 | 回调给 `sourceOrigin`、`isMainFrame` | `JavaScriptReplyProxy`，按 frame 回消息 |
| Android `addJavascriptInterface`（旧） | 注入的 Java 对象 | 没有逐消息来源；所有 frame 可见 | 页面同步等待 Java 方法返回 |
| Apple `WKScriptMessageHandler` | 单向通知 | `WKScriptMessage.frameInfo` | 不返回值 |
| Apple `WKScriptMessageHandlerWithReply` | 逐调用回复 | `WKScriptMessage.frameInfo` | 该次 `postMessage()` 返回的 Promise |

#### Android：addWebMessageListener

在仅加载应用自带内容的旧 WebView 里，`addJavascriptInterface` 可以直接调用受控的 Java 方法。若页面还嵌入其他来源的 frame，旧接口会给所有 frame 暴露对象，宿主无法从调用得知它来自哪里。现代接口保留“网页请求、宿主执行”的分工，把暴露范围和来源信息交给平台，并把调用改成异步消息。页面因此需要处理回复匹配与超时。

这是 AndroidX WebKit 的 `WebViewCompat.addWebMessageListener()`，1.3.0 起提供。

- **要先探测能力。** 运行时用 `WebViewFeature.WEB_MESSAGE_LISTENER` 确认当前 WebView 支持，并在 `loadUrl()` 等导航之前注册。不支持时禁用原生功能或走不含桥接的网页路径，不能静默降级成没有来源检查的旧接口。
- **规则匹配 origin。** 在本例中写 `https://reports.example`。同一源下的 `/app/report-web-17/` 和其他路径都会匹配，具体允许装载哪个包由宿主管。
- **子 frame 也会拿到对象。** 对象注入所有匹配来源的 frame，所以每条消息仍要检查 `isMainFrame` 为真。
- **回复走代理。** 回调提供 `sourceOrigin`、`isMainFrame`、消息和 `JavaScriptReplyProxy`。宿主把序列化后的响应字符串交给 `replyProxy.postMessage()`；页面从注入对象的 `message` 事件收到结果，再按信封 `id` 找到等待项。这个代理对应发消息的 frame，可以保留并多次发送；frame 导航或销毁后再发会被静默忽略。
- **拒绝时可以不回。** 来源或 frame 不可信时，宿主可以不发回任何事件，让页面在本地超时后结束等待。

#### Android：addJavascriptInterface（旧入口）

它把带 `@JavascriptInterface` 的方法放到网页可见的对象上。

- Android 4.2（API 17）起、且应用 target API 17 或更高时，只有带此注解的方法可从 JavaScript 调用；面向更旧 target 的应用可能暴露更多 Java 方法。
- 无论哪种 target，对象都对 WebView 里所有 frame 可见，平台不给逐消息的来源身份。
- Java 方法在 WebView 的后台线程执行，发起调用的 JavaScript 同步等待它返回。

因此它只适合内容与导航都由宿主严格控制的遗留 WebView。

#### Apple：WKScriptMessageHandler 与 WithReply

只记录页面通知时，`WKScriptMessageHandler` 足够。若页面还要知道报表 42 是否真正打开，单向通知就得另造返回通道，并处理页面离开或两次调用乱序。WithReply 由 WebKit 把每个回复交给对应调用的 Promise，保留原来的消息入口和 frame 信息。宿主仍要约定失败时怎样结束这次等待。

在创建 `WKWebView` 之前，把 `WKUserContentController` 放进 configuration，再注册具名 handler。

- **两种 handler。** 普通 `WKScriptMessageHandler` 只通知宿主，不返回值。`WKScriptMessageHandlerWithReply` 的 `postMessage(body)` 返回一个只属于本次调用的 Promise；宿主调用 `replyHandler(responseDictionary, nil)` 让它兑现。reply handler 最多调用一次。
- **版本要求。** WithReply 以及按 `WKContentWorld` 指定 handler 的注册方式要求 iOS 14 / macOS 11 或更新。较旧系统应关闭这条回复式能力，或另行定义并审查平台专属通道。
- **注册时不能限定来源。** Apple 的 handler 注册接口不接受 origin 白名单，所以宿主要在每次回调里读 `frameInfo.securityOrigin` 的 scheme、host、port，并检查 `frameInfo.isMainFrame`。`WKFrameInfo` 是这次回调的瞬时资料，不能存起来当作该 frame 永远不变的身份。
- **比较前统一端口表示。** 本例的包入口使用 `reportassets://bundle/<bundleId>/index.html`。对这样的装载地址，回调中的端口 0 对应“无端口”，比较对象是 `(reportassets, bundle, 无端口)`。若是无显式端口的 HTTPS 入口，则按有效端口 443 比较。
- **拒绝会让 Promise 失败。** 来源不可信时可以调用 `replyHandler(nil, "BRIDGE_REJECTED")`，页面的 Promise 随之 reject。在调用 reply handler 之前就释放它，Promise 也会 reject。所以 Apple 上“没有业务回复”不只表现为超时。
- **WKContentWorld 只隔离变量。** 它隔开宿主脚本与网页脚本的 JavaScript 变量，不隔开 DOM，也不能代替 frame/origin 判断。页面要主动调用的 handler 必须装在网页可调用的 content world 里。

两个平台分别把结果送到 Android 的消息事件和 Apple 的单次 Promise，返回的业务信封仍带原请求 ID。下一步由页面把这个回复还给对应的调用者。

#### 线程、旧式 URL 拦截与已有 Web API

**回调要尽快返回。** Android WebMessageListener 和 Apple 消息回调都运行在应用 UI 线程 / main actor 上，不能在里面等网络或做长耗时数据库工作。异步查询，再把 UI 更新或回复送回平台要求的线程。旧 `addJavascriptInterface()` 是另一套线程模型，不能照搬。

**旧式桥接用导航请求触发原生动作。** 早年可以令隐藏 iframe 打开自定义地址，再由宿主拦截。回复通道、请求 ID 和错误处理都要自己设计，来源尤其难确认。Android `WebResourceRequest.isForMainFrame()` 回答的是该请求要加载哪个框架，URL 则是它要去的地址。Apple 的导航回调另外提供 `WKNavigationAction.sourceFrame`，可以检查请求从哪个框架发起。只有目标 URL 的旧入口，应限于宿主全程控制内容和导航的 WebView，继续逐次校验正文和权限。下文的本地包加载服务则用自定义地址找到包内文件，原生业务调用仍走桥接。

**已有 Web API 不必再桥一次。** 例如 Android WebView 里的 `navigator.geolocation` 不会绕过宿主：在安全 origin 上调用、且 WebView 尚无该 origin 的权限决定时，会进入 `WebChromeClient.onGeolocationPermissionsShowPrompt(origin, callback)`，由宿主通过 callback 决定网页能否用这个 Web API；原生应用自己能否读设备位置，还要走 Android 的运行时位置权限流程。不要只为转发一个已有 Web API 就开放泛化的桥接方法。

### 页面端怎样等待回复、处理超时和离页？

同一个报表页可能连续发两条请求。先为 `web-17:request-17` 建一个等待项，再为 `web-17:request-18` 建第二个。若第二条先完成，按回复的 `id` 就能找到并移除第二个等待项，第一条继续等自己的结果。未知、超时或重复的回复没有对应的等待项，可以丢弃。

这里的 `web-17` 是本次页面实例的代号。同一个包重新装载也要换实例代号，免得迟到的回复撞上新页面的请求。会改变状态的操作还需要宿主层面的幂等规则，页面内的请求 ID 只用来收回复。

> [!example]- 页面端请求管理：按 ID 匹配、超时与清理
> `transport.send()` 是每个平台各自的适配器：
>
> - Android：调用注入对象的 `postMessage(JSON.stringify(envelope))`，并把该对象的 `message` 事件交给 `bridge.receive(event.data)`。
> - Apple：只调用 `window.webkit.messageHandlers.reportBridge.postMessage(envelope)`，把返回的原生 Promise 直接交给 `request()`。`request()` 会用本次 `id` 检查 Promise 结果，所以 Apple 适配器不要再调用一次 `receive()`。
>
> 把一次等待拆成三步。`request()` 先登记 `pending`，再发送消息。`receive()` 按 ID 查表，找到就清计时器并兑现或拒绝相应 Promise。超时或离页也会清表。`generation` 是页面实例代号，生产环境可由宿主提供，或在可用时使用 `crypto.randomUUID()` 等方式生成。
>
> ~~~javascript
> function createPageBridge(transport, generation, timeoutMs = 8000) {
>   if (typeof generation !== "string" || generation.length === 0) {
>     throw new TypeError("A page-instance generation is required");
>   }
>   const pending = new Map();
>   let nextId = 0;
>   let disposed = false;
>
>   function fail(id, code) {
>     const waiter = pending.get(id);
>     if (!waiter) return false;
>     pending.delete(id);
>     clearTimeout(waiter.timer);
>     waiter.reject(new Error(code));
>     return true;
>   }
>
>   function receive(value, expectedId) {
>     let reply;
>     try {
>       reply = typeof value === "string" ? JSON.parse(value) : value;
>     } catch {
>       return false;
>     }
>     if (!reply || reply.protocolVersion !== 1 || typeof reply.id !== "string") return false;
>     if (expectedId !== undefined && reply.id !== expectedId) return false;
>     const waiter = pending.get(reply.id);
>     if (!waiter) return false; // 超时、重复或旧页面代号的迟到响应
>     pending.delete(reply.id);
>     clearTimeout(waiter.timer);
>     if (reply.ok === true) {
>       waiter.resolve(reply.payload);
>     } else if (reply.ok === false && typeof reply.error?.code === "string") {
>       waiter.reject(new Error(reply.error.code));
>     } else {
>       waiter.reject(new Error("INVALID_BRIDGE_REPLY"));
>     }
>     return true;
>   }
>
>   function request(operation, payload, requestTimeoutMs = timeoutMs) {
>     if (disposed) return Promise.reject(new Error("BRIDGE_CONTEXT_GONE"));
>     const id = generation + ":request-" + (++nextId);
>     const envelope = { protocolVersion: 1, id, operation, payload };
>     return new Promise((resolve, reject) => {
>       const timer = setTimeout(() => fail(id, "BRIDGE_TIMEOUT"), requestTimeoutMs);
>       pending.set(id, { resolve, reject, timer });
>       try {
>         const response = transport.send(envelope);
>         if (response && typeof response.then === "function") {
>           response.then(
>             value => {
>               if (!receive(value, id)) fail(id, "INVALID_BRIDGE_REPLY");
>             },
>             () => fail(id, "BRIDGE_TRANSPORT_ERROR"),
>           );
>         }
>       } catch {
>         fail(id, "BRIDGE_SEND_FAILED");
>       }
>     });
>   }
>
>   function dispose() {
>     if (disposed) return;
>     disposed = true;
>     for (const id of pending.keys()) fail(id, "BRIDGE_CONTEXT_GONE");
>   }
>
>   return { request, receive, dispose };
> }
> ~~~
>
> Apple 的 Promise 成功回调会传入本次的 `expectedId`。若 A 的 Promise 意外收到声称属于 B 的信封，`receive` 在查找 B 之前就判为错配，A 以 `INVALID_BRIDGE_REPLY` 结束，B 继续等自己的 Promise。Apple 宿主的 `BRIDGE_REJECTED` 让 Promise reject，在这里映射为 `BRIDGE_TRANSPORT_ERROR`。Android 的 `message` 事件没有逐调用 Promise，只能按信封 `id` 匹配。

超时和离页只结束页面这一侧的等待：

- **离页时调用 `dispose()`。** 它清掉计时器，以本地错误结束所有等待。随后到达的 Android 回复或 Apple Promise 结果会被丢弃，因为对应的 `id` 已从 `pending` 清除。页面从 back/forward cache (前进/后退缓存，BFCache) 恢复后，分配新的页面实例代号并重建通道。
- **没收到回复不等于没发生。** 宿主可能已经打开了详情。有业务副作用的操作要另定取消、查状态或幂等策略，不能自动盲目重放。
- **宿主也要清理。** 更换或销毁 WebView 时撤销 handler，取消对旧页面的回调，释放等待对象。

取消是另一条协议消息，不是页面清掉计时器。只有宿主操作本身可取消、原生侧保存了取消句柄，并校验取消消息的请求 ID 与权限时，取消才停得住工作；已经发生的副作用，超时或取消都不保证回滚。操作不可取消时，宿主照常完成，旧页面的迟到结果被丢弃。超时与取消各停得住什么，通用规则见[取消、超时和并发上限各自停得住什么？](#28.%20%E5%8F%96%E6%B6%88%E3%80%81%E8%B6%85%E6%97%B6%E5%92%8C%E5%B9%B6%E5%8F%91%E4%B8%8A%E9%99%90%E5%90%84%E8%87%AA%E5%81%9C%E5%BE%97%E4%BD%8F%E4%BB%80%E4%B9%88%EF%BC%9F)。

### 更新包要过哪三道信任检查？

页面随 App 一起发布时，两端可以一起验收，但调整网页也得重新发 App。一旦允许单独更新，下载的页面包可能需要当前宿主还没有实现的能力。直接覆盖旧目录还可能把旧 HTML 和新脚本混在一起。为此先保留能启动的稳定包，再检查候选包能否独立加载。

在 `report-web-17` 已能正常处理请求的基础上，更新要解决三个问题。前两项决定候选包有没有资格试启，第三项把已验证的候选落实到真正运行的代码。

| 检查 | 要回答的问题 | 判断依据 |
|---|---|---|
| 发布者与文件 | 下载的是获准发布者发布的那套文件吗？ | 验发布者签名，再比对文件与已签名的清单 |
| API 兼容 | 这套页面代码能在 API 2.0 的宿主上运行吗？ | 当前 API 版本是否落在清单声明的范围内 |
| 实际装载 | 收到请求的 WebView 真正在运行哪一套文件？ | 由宿主控制装载目录、资源和导航，并绑定到当前 WebView |

试启通过后，运行时仍按[每次请求的检查](#%E4%B8%80%E6%9D%A1%E8%AF%B7%E6%B1%82%E8%A6%81%E8%BF%87%E5%93%AA%E4%B8%89%E9%81%93%E6%A3%80%E6%9F%A5%EF%BC%9F)决定某个用户能否打开特定报表。

#### 怎样得到一个可信且兼容的候选包？

1. **先启动稳定包。** 宿主读持久化记录，先处理上次可能中断的试启，再加载稳定包。本次从 `report-web-17` 开始，更新检查在后台做。中断后怎样选回稳定包，见[恢复分界在哪里](#%E6%81%A2%E5%A4%8D%E5%88%86%E7%95%8C%E5%9C%A8%E5%93%AA%E9%87%8C%EF%BC%9F)。
2. **从允许的更新源取候选。** 从 `https://updates.example/packages/<bundleId>.zip` 下载到候选目录，按策略限制重定向。manifest (清单)写明不可变包 ID、所需 API、入口和资源列表，给出每个文件的大小和摘要。应用用内置的发布者信任信息验清单签名。
3. **验证候选文件。** 用已验签的清单比对包 ID、文件大小和摘要。摘要用来确认收到的字节符合签名者声明的内容。若只拿下载响应自己附带的摘要对比，就还缺少发布者身份的依据。不符时放弃候选，继续用 17。
4. **比较 API 范围。** 独立验过签名和文件的 `report-web-18` 最低需要 2.1，当前宿主的 2.0 达不到。另一个候选 `report-web-18a` 用它自己的清单和签名通过验证，声明范围包含 2.0，可以进入试启。

图中两条分支都从自己的候选包出发，目录、签名和兼容性分别判断。

![更新源分别提供 report-web-18 与 report-web-18a：前者最低需要 API 2.1 而被拒绝；后者单独通过完整性校验且兼容 API 2.0，才进入试启](../../frontend/browser/resources/webview-bundle-compatibility.svg)

#### 选中的目录，怎样保证就是 WebView 执行的文件？

现在宿主已经选出可以试启的候选目录。要兑现刚才的逐文件检查，WebView 请求入口和脚本时就得从这个目录取得字节。如果缺失文件时仍能到同源网络上拿脚本，页面的 origin 一样，实际执行的代码却会变。因此要把装载和导航也交给宿主管理。

- **包内资源未命中就失败。** 宿主装载器从选中的不可变目录读入口 HTML、JavaScript 和其他可执行资源；找不到就加载失败，不回源到同域网络。
- **不载入包外可执行脚本。** 产品若确实需要远程脚本，它的供应方也进入可信边界，不能算作已被本地包摘要验证。
- **限制主 frame 导航。** 带原生能力的 WebView 只装载宿主认可的包入口。
- **每次装载建立一份绑定。** 本例换包或重载时新建 WebView 和 handler，handler 关联实际加载的包 ID 与宿主分配的实例代号。这个代号由宿主管理，用于判断回调属于哪个 WebView。切换或销毁前先关闭旧实例的业务入口并撤销绑定。宿主收到回调时只认当前有效的绑定。
- **包 ID 以装载记录为准。** 页面在握手里自报的包 ID 只用来发现不匹配，不单独证明脚本来源。

两个平台把已验证目录映射成页面 origin 的方式不同：

- **Android `WebViewAssetLoader`** 把本例目录映射到 `https://reports.example/app/<bundleId>/index.html`。它本身不验证包签名；默认 path handler 未命中时可以回退到网络，所以持有原生能力的装载器必须对包内资源未命中 fail closed (失败即拒绝)。
- **Apple `WKURLSchemeHandler`** 只服务 WebKit 不原生处理的自定义 scheme，不能注册 `https`。本例用 `reportassets://bundle/<bundleId>/index.html`，在 handler 里从对应不可变目录读入口与资源。

> [!info] 自定义 scheme 页面的 origin 是否 opaque（WebKit 固定提交，核对于 2026-11-13）
> opaque origin (不透明源)不能当成预期的 scheme、host、port 元组比较。WebKit 的 Cocoa 实现按 App 链接的 SDK 分两种行为。旧 SDK 在 URL 有效且通过 no-access 检查后建立元组，新 SDK 还要求自定义 scheme 已注册 handler。本例的 `reportassets` 已注册，在核对的代码中对应 `(reportassets, bundle, 无端口)`。宿主应核对目标 SDK 与系统的实际回调。若换成 `loadFileURL`，也要重新核对来源。

更新包从 `https://updates.example/packages/<bundleId>.zip` 下载，但这个下载地址不会成为 WebView 里文档的 origin。下载源负责“从哪取”，来源门比较的是上面映射出的页面 origin；两者分开配置。

### 新包怎样试启并晋升为稳定包？

最直接的切换是验签、校验版本后就把 18a 标为稳定。如果它实际加载失败，下一次启动仍会选择 18a。先保留稳定指针和恢复记录，再用独立的 WebView 试启，就能在确认之前回到 17。需要暂存两个版本，并把恢复、超时和晋升写进同一个状态机。

#### 先写恢复记录，再切换

先持久化 `{ stable: "report-web-17", trial: "report-web-18a", pending: true }`。`stable` 指向可以恢复的包，`trial` 记录本次候选，`pending` 表示试启还没有确认。确认写入后，宿主才在新的 WebView 里装载 18a 并建立绑定。此刻 18a 是当前正在试的页面，持久化的稳定包仍是 17。

页面加载后通过同一桥接入口发出 `bridgeHello`。在这个新实例里它是第一条消息。

~~~json
{ "protocolVersion": 1, "id": "web-18a:request-1",
  "operation": "bridgeHello", "payload": { "bundleId": "report-web-18a" } }
~~~

`bridgeHello` 先过业务请求也要经过的来源、主 frame、装载绑定和信封检查。它是 `businessReady` 为 `false` 时唯一能继续处理的消息，页面还不能打开报表详情。

#### 15 秒内完成健康检查和晋升

宿主收到这次 hello 后，还要确认文档已真正可用。以下步骤必须在宿主从持久化 pending 记录起算的 15 秒内完成。

1. 用实际绑定的包 ID 核对页面自报的 `bundleId`，确认 API 2.0 符合这份候选清单。
2. 检查文档和资源是否正常加载，并执行无副作用的原生探测，例如确认宿主能调用已注册的 API 处理路径。
3. 原子提交 `stable=18a, pending=false`。从这次提交起，下一次启动会选择 18a。

只有提交成功后，宿主才置 `businessReady=true`，并按原 `id` 回复：

~~~json
{ "protocolVersion": 1, "id": "web-18a:request-1", "ok": true,
  "payload": { "bridgeApi": "2.0", "businessReady": true } }
~~~

页面用 `bridge.request("bridgeHello", { bundleId: "report-web-18a" }, 20_000)` 发出这条消息。得到已匹配 ID 的成功回复后，再根据返回的 `payload.businessReady === true` 启用“打开详情”。

> [!example]- 宿主入口的 bridgeHello 分支（中立伪代码）
> ~~~text
> handleHello(request):
>   require protocol 1, valid id, request.payload.bundleId == boundBundleId
>   require selectedBridgeApi in verifiedManifest.apiRange
>   run host-owned document/API checks and harmless health probe before startupDeadline
>   if trialPending:
>     atomically persist stable=candidate, pending=false before startupDeadline
>     # 这次持久提交就是恢复分界；之后回复迟到也不能撤销它
>   businessReady = true
>   return { protocolVersion: 1, id: request.id, ok: true,
>            payload: { bridgeApi: selectedBridgeApi, businessReady: true } }
>
> while trialPending, on failure or startupDeadline expiry:
>   keep businessReady = false
>   reply { protocolVersion: 1, id: request.id, ok: false, error: { code: "TRIAL_FAILED" } }
>     only when a valid id and live reply channel remain
>   destroy trial WebView; reload stable bundle
>   clear pending durably, or retain it so the next startup restores stable first
> ~~~

两端的计时器各管各的：

| 计时器 | 时长 | 由谁负责 | 到期做什么 |
|---|---|---|---|
| 宿主试启 deadline | 15 秒，从 pending 记录写入成功起算 | 宿主 | 覆盖装载、有效 hello、健康检查和晋升提交；提交前到期就恢复 17 |
| 页面等待 hello | 20 秒，从发起 hello 开始 | 页面 `request()` | 只结束页面等待 |
| 页面等待普通业务请求 | 8 秒，从发起该请求开始 | 页面 `request()` | 只结束页面等待 |

把 pending 写入的时刻记作第 0 秒。如果页面在第 4 秒发 hello，宿主仍须在第 15 秒前完成，页面的本地等待最早在第 `4 + 20 = 24` 秒到期。这给原生侧留出处理失败的余量。宿主要让到期处理和晋升提交服从同一个状态转换，避免一边提交 18a、一边恢复 17。

读图时先沿中间走到健康检查，再看是否已持久化晋升结果。页面只有在提交之后才能收到成功回复。

![report-web-18a 按 Android HTTPS 与 Apple 自定义 scheme 的实际 origin 装载；同 ID bridgeHello 在 15 秒宿主限时内完成健康检查，原子晋升后才报告 businessReady；提交前加载、握手、探测或晋升失败回退 17，晋升提交前进程退出由 pending 启动恢复](../../frontend/browser/resources/webview-bundle-trial-recovery.svg)

#### 恢复分界在哪里？

下次启动该选 17 还是 18a，要看 `stable=18a, pending=false` 是否已经持久化。

| 失败时点 | 宿主如何恢复 |
|---|---|
| 提交前，进程仍在 | 加载、握手、探测或持久提交失败时，业务保持关闭。有可用回复通道就先尝试返回 `TRIAL_FAILED`，然后销毁试启 WebView，装回 17。到期但未提交也走这里。 |
| 提交前，进程已退出 | 下次启动看到 `pending=true`，先恢复 17，再建立有桥接能力的 WebView。 |
| 提交后，启动就绪回复尚未送达 | 18a 已是稳定包。下次装载 18a，重新走该次启动的检查和握手。 |

恢复 17 后清除 `pending`。清除失败时保留记录，下次启动仍可选回 17。本次更新周期内不再试同一个不可变包 ID，后续按更新策略退避。

稳定包（无论 17 还是晋升后的 18a）的每次重载都走同样的检查和健康门，只有 `bridgeHello` 成功才返回业务就绪。稳定页自己加载或握手失败时，桥保持关闭，宿主显示错误与重试界面。

#### 握手证明了什么？

收到合法的 hello，说明这份文档能与宿主用约定的信封通信。收到 `businessReady: true`，说明宿主还完成了装载核验、兼容和健康检查，对试启包也已经持久化晋升。页面自报的 ID 用来核对，文档的内容身份以宿主的实际装载为准。若新包换了 origin，也要同时更新装载和桥接的来源配置。

### 工程信任之外还有哪些约束？

**应用商店政策。** 原子切换、签名和桥接白名单解决的是工程信任，不能替代对分发政策的判断：

- Apple 当前审核指南限制下载或执行会改变 App 功能的代码；若产品属于指南列出的 HTML5/JavaScript 小程序等软件类别，还有额外规则，包括未经 Apple 事先许可不得向这些软件开放原生平台 API。
- Google Play 把 WebView 里的 JavaScript 列为解释执行代码的例外之一，但解释代码仍不得造成违反 Play 政策的功能。这不是对任意热更新的批准。

具体应用是否合规，取决于实际产品与当时的规则。

**密钥与日志。** 页面包不持有长期密钥、原生登录凭证或最终权限。秘密留在原生安全存储或服务端，每次敏感调用仍从当前原生会话和业务数据做授权。按包版本记录签名/摘要验证和兼容结果，按调用记录操作、授权结果和关联 ID，有助于定位错误和决定回滚；日志里不写会话秘密或完整的敏感 payload。

### 本章交出了什么？

对同一个“打开详情”按钮，页面拿到的是一条可以等待结果的消息通道。宿主只有确认当前文档、操作和权限后才打开详情。即使换了包，晋升前仍能恢复旧版本，晋升后每次请求也继续走同一套检查。

浏览器窗口之间通过 `postMessage` 通信时，也要根据平台提供的信息核对来源，再检查正文。对应规则见[浏览器能把状态存在哪里，标签页和窗口之间怎样互相通知？](#47.%20%E6%B5%8F%E8%A7%88%E5%99%A8%E8%83%BD%E6%8A%8A%E7%8A%B6%E6%80%81%E5%AD%98%E5%9C%A8%E5%93%AA%E9%87%8C%EF%BC%8C%E6%A0%87%E7%AD%BE%E9%A1%B5%E5%92%8C%E7%AA%97%E5%8F%A3%E4%B9%8B%E9%97%B4%E6%80%8E%E6%A0%B7%E4%BA%92%E7%9B%B8%E9%80%9A%E7%9F%A5%EF%BC%9F)。

回到主线阅读，下一组章节用同一份报表讨论[页面结构怎样让所有人都能读懂和操作](#9.%20%E9%A1%B5%E9%9D%A2%E7%BB%93%E6%9E%84%E6%80%8E%E6%A0%B7%E8%AE%A9%E6%89%80%E6%9C%89%E4%BA%BA%E9%83%BD%E8%83%BD%E8%AF%BB%E6%87%82%E5%92%8C%E6%93%8D%E4%BD%9C%EF%BC%9F)。

> [!info]- 来源
> - **Android 现代桥接与旧入口概览。** Android Developers，[Access native APIs with JavaScript bridge](https://developer.android.com/develop/ui/views/layout/webapps/native-api-access-jsbridge)：Use addWebMessageListener、Initialization、Key features、addJavascriptInterface 及线程/frame 边界，2026-11-12 核对。支持“Android：addWebMessageListener”“Android：addJavascriptInterface（旧入口）”。
> - **AndroidX 接口细节。** [WebViewCompat.addWebMessageListener](https://developer.android.com/reference/androidx/webkit/WebViewCompat)（1.3.0 起、运行时 feature check、origin rule 格式、对象注入与回复代理）；[WebMessageListener](https://developer.android.com/reference/androidx/webkit/WebViewCompat.WebMessageListener)（`sourceOrigin`、`isMainFrame`、`replyProxy`、UI 线程、`file:`/`content:` 的 opaque origin），2026-11-12 核对。
> - **Android 旧桥接风险与导航拦截语义。** [WebView.addJavascriptInterface](https://developer.android.com/reference/android/webkit/WebView)（全 frame 暴露、旧 target 的注解边界、调用线程与返回行为）；[Insecure WebView native bridges](https://developer.android.com/privacy-and-security/risks/insecure-webview-native-bridges)；[WebResourceRequest](https://developer.android.com/reference/android/webkit/WebResourceRequest)（`isForMainFrame()` 与目标 URL），2026-11-12 核对。支持“线程、旧式 URL 拦截与已有 Web API”。
> - **Apple 消息、回复与 frame。** Apple Developer Documentation：[WKScriptMessageHandler](https://developer.apple.com/documentation/webkit/wkscriptmessagehandler)、[WKScriptMessageHandlerWithReply](https://developer.apple.com/documentation/webkit/wkscriptmessagehandlerwithreply)、[WKUserContentController](https://developer.apple.com/documentation/webkit/wkusercontentcontroller)、[WKFrameInfo](https://developer.apple.com/documentation/webkit/wkframeinfo)、[WKNavigationAction.sourceFrame](https://developer.apple.com/documentation/webkit/wknavigationaction/sourceframe)，2026-11-12 核对。支持“Apple：WKScriptMessageHandler 与 WithReply”。
> - **Apple WithReply 版本与 Promise 失败。** WebKit 头文件 [`WKScriptMessageHandlerWithReply.h`](https://github.com/WebKit/WebKit/blob/main/Source/WebKit/UIProcess/API/Cocoa/WKScriptMessageHandlerWithReply.h)：reply handler 最多调用一次、传入 error 字符串使 Promise reject、调用前释放也 reject；[`WKUserContentController.h`](https://github.com/WebKit/WebKit/blob/main/Source/WebKit/UIProcess/API/Cocoa/WKUserContentController.h)：WithReply 与 contentWorld 注册入口 iOS 14 / macOS 11 起可用。WWDC20 [Discover WKWebView enhancements](https://developer.apple.com/videos/play/wwdc2020/10188/) 09:03–09:55（content world 变量隔离）、13:47–14:45（WithReply Promise）；[WKContentWorld](https://developer.apple.com/documentation/webkit/wkcontentworld)（DOM 由不同 world 共用）。版本边界以公开头文件与文档为准，2026-11-12 核对。
> - **Apple origin 端口规范化。** [WKSecurityOrigin](https://developer.apple.com/documentation/webkit/wksecurityorigin) 的 scheme/host/port 与 [WebKit 实现](https://github.com/WebKit/WebKit/blob/e95d3cb282b586c54897b153b498c4fa46310d0a/Source/WebKit/UIProcess/API/Cocoa/WKSecurityOrigin.mm#L53-L66)，2026-11-12 核对；比较前按 origin 语义换算有效端口。
> - **WebView 中的 Web API 权限。** Android [WebChromeClient.onGeolocationPermissionsShowPrompt](https://developer.android.com/reference/android/webkit/WebChromeClient#onGeolocationPermissionsShowPrompt(java.lang.String,android.webkit.GeolocationPermissions.Callback))；[Request location permissions](https://developer.android.com/develop/sensors-and-location/location/permissions)，2026-11-12 核对。
> - **本地资源的 origin 与回源。** Android [Load in-app content](https://developer.android.com/develop/ui/views/layout/webapps/load-local-content)（WebViewAssetLoader 与未命中回源）；Apple [WKURLSchemeHandler](https://developer.apple.com/documentation/webkit/wkurlschemehandler)、[setURLSchemeHandler](https://developer.apple.com/documentation/webkit/wkwebviewconfiguration/seturlschemehandler%28_%3Aforurlscheme%3A%29)（不能接管 `https`）；WebKit [`SecurityOriginData.cpp`](https://github.com/WebKit/WebKit/blob/e95d3cb282b586c54897b153b498c4fa46310d0a/Source/WebCore/page/SecurityOriginData.cpp#L211-L231) 的 Cocoa 条件分支，2026-11-13 核对。支持“选中的目录，怎样保证就是 WebView 执行的文件？”。
> - **发布签名与文件摘要的分工。** [The Update Framework Specification，Targets role](https://theupdateframework.github.io/specification/latest/#targets) 与 [Targets metadata](https://theupdateframework.github.io/specification/latest/#file-formats-targets)，支持用签名保护清单、用清单中的文件长度与摘要验证字节。本章的包格式和试启记录是合成设计。
> - **页面代码的应用商店分发。** Apple [App Review Guidelines](https://developer.apple.com/app-store/review/guidelines/) §2.5.2（自包含、下载/执行改变功能的代码）、§4.7.2（该类小程序暴露原生 API 的限制）；Google Play [Developer Program Policy](https://support.google.com/googleplay/android-developer/answer/18265346) Device and Network Abuse（解释器代码例外，该版自 2026-10-29 生效），2026-11-12 核对。
> - 试启协议（pending 记录、15/20/8 秒计时、恢复分界）、`bridgeHello` 信封与包名均为本章合成设计，不出自平台文档。
## 9. 页面结构怎样让所有人都能读懂和操作？

用户打开 `/reports/42?sort=recent#summary`，想找到 April 的订单数，并在需要时切换排序。字号、颜色和对齐能帮助人扫视。只用键盘或屏幕阅读器时，还需要 HTML 提供标题、行列关系和可操作的控件，才能完成同一件事。

例子沿用主线一的[报表页](#1.%20%E6%89%93%E5%BC%80%E4%B8%80%E4%B8%AA%20URL%20%E5%90%8E%EF%BC%8C%E9%A1%B5%E9%9D%A2%E6%80%8E%E6%A0%B7%E5%8F%98%E5%BE%97%E5%8F%AF%E8%A7%81%E5%8F%88%E5%8F%AF%E4%BA%A4%E4%BA%92%EF%BC%9F)和英文界面。先搭出页面标题和两个排序按钮，再给 May、April 两条记录补上订单数和对账状态。补入的数值用于演算。

### 文档骨架先告诉浏览器怎样解释页面

骨架里的每一行都回答浏览器的一个问题：

- `<!doctype html>` 让浏览器按标准模式呈现页面，避开为兼容旧页面保留的怪异模式。
- `<html lang="en">`：页面主要语言，必须与内容的实际语言一致。屏幕阅读器据此选发音规则，浏览器也可能据此选字体、拼写检查词典和日期选择器等控件的界面语言。页面里夹着另一种语言的片段时，在那个元素上再写 `lang`，例如一段中文说明写 `<p lang="zh-CN">`。
- `<meta charset="utf-8">`：字节按什么编码解码。文件本身也必须真的以 UTF-8 保存；这条声明修不好已经编错的字节。
- `<meta name="viewport" content="width=device-width, initial-scale=1">` 设置 layout viewport (布局视口)，也就是浏览器用来安排整页布局的区域。`width=device-width` 用设备屏幕按 CSS 像素计的宽度，`initial-scale=1` 设初始缩放比例。视口有了合适的宽度，页面还要用 CSS 适配它，见[页面怎样响应视口、容器和用户设置？](#15.%20%E9%A1%B5%E9%9D%A2%E6%80%8E%E6%A0%B7%E5%93%8D%E5%BA%94%E8%A7%86%E5%8F%A3%E3%80%81%E5%AE%B9%E5%99%A8%E5%92%8C%E7%94%A8%E6%88%B7%E8%AE%BE%E7%BD%AE%EF%BC%9F)。
- `<title>`：命名浏览器标签页。

~~~html
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Report 42</title>
</head>
<body>
  <header><!-- 站点名与账户菜单 --></header>
  <nav aria-label="Reports">…</nav>
  <main>
    <h1 id="summary">Recent reports</h1>
    <div id="sort-controls">
      <button type="button" data-sort="recent" aria-pressed="true">Most recent</button>
      <button type="button" data-sort="oldest" aria-pressed="false">Oldest first</button>
    </div>
    <!-- 结果表格，见下文 -->
  </main>
</body>
</html>
~~~

> [!info]- 其他元数据与内容模型
> `meta name="description"` 可提供搜索摘要，但搜索引擎可能改从正文生成；`link rel="icon"` 提供站点图标，搜索结果是否展示仍由搜索引擎决定。Google Search 不把 `meta name="keywords"` 当作排名信号。
>
> 元素按含义选，`div`、`span` 留给没有更具体含义的容器。段落的 content model (内容模型) 只允许 phrasing content (短语内容)，例如正文、链接和 `em`。即使 CSS 把 `div` 画成行内盒，它仍不能作为 `p` 的子元素写在源码里。

这里的 `button` 已经是可用键盘激活的排序控件，`aria-pressed` 让辅助技术知道哪种排序正在使用。表格放在两者下方，同属页面主内容 `main`。

### 标题和 landmark 让人跳到想去的地方

视觉上可以用版面位置和字号扫出页面结构。读屏用户也能跳过无关内容，例如略过分类导航，直接去报表结果所在的主内容。HTML 提供两条路径，按标题跳和按 landmark (地标区域) 跳。

- **标题层级**表达文档大纲：页面主题用一个 `h1`，下级区块用 `h2`，再往下用 `h3`。层级表达结构，字号交给 CSS；不要因为想要小一点的字就跳级。
- **landmark** 标记页面区域。上面的 `main` 标记主内容，`nav` 标记导航，站点级 `header` 和 `footer` 可标记页头和页脚。`aside`、有名称的 `section` 和 `form` 也能提供对应区域。页面有几个 `nav` 时，可以用 `aria-label` 给每个区域起名，例如骨架里的 `Reports`。

`id` 在一份文档中必须唯一，它既用于把标签关联到控件，也是片段导航的目标：地址里的 `#summary` 让浏览器滚到 `h1#summary`。`class` 则把多个元素归入同一组样式，可以重复。

### 文本元素表达含义，不表达外观

下表是常用文本元素的含义。浏览器默认样式只是这些含义的一种呈现，CSS 改了外观，含义不变。

| 想表达的意思 | 用 | 不要用来 |
| --- | --- | --- |
| 段落 | `p` | 用 `br` 连续换行模拟段距 |
| 有意义的换行（地址、诗行） | `br` | 制造垂直间距 |
| 段落级的主题转换 | `hr` | 画装饰分隔线（用 CSS 边框） |
| 重要、严重或紧急 | `strong` | 仅为加粗 |
| 引起注意但不加重要性 | `b` | 表达“重要” |
| 语气重读，改变句意 | `em` | 仅为斜体 |
| 另一种语调或表达方式，如术语、外语词 | `i` | 表达重读 |
| 删除与插入的修订 | `del`、`ins` | 表达“已不准确” |
| 内容已不再准确 | `s` | 记录修订历史 |
| 非文本注记，如标出错别字 | `u` | 装饰下划线 |
| 无序项目 / 有序步骤 / 术语与解释 | `ul` / `ol` / `dl`、`dt`、`dd` | 用连续空格或 `&nbsp;` 对齐 |

`u` 的例子：在“订单状太”中用 `<u>太</u>` 标出误写的字。连续空格和 `&nbsp;` 都不该用来排版，间距和对齐交给 CSS。

### 有行列关系的数据用真表格

主线一的列表 `ol#reports` 已经能表达 May 和 April 的先后。加上订单数和对账状态后，用户还要知道 `117` 对应哪个月、是哪种数。CSS Grid 能把两行摆齐，行与列的标题关系要由 HTML 表格表达。

~~~html
<table>
  <caption>Report 42: monthly orders</caption>
  <thead>
    <tr>
      <th scope="col">Month</th>
      <th scope="col">Orders</th>
      <th scope="col">Reconciliation</th>
    </tr>
  </thead>
  <tbody>
    <tr data-id="r-104"><th scope="row">May</th><td>128</td><td>Reconciled</td></tr>
    <tr data-id="r-103"><th scope="row">April</th><td>117</td><td class="pending">Pending</td></tr>
  </tbody>
</table>
~~~

May 的 `r-104`、April 的 `r-103` 仍是脚本用来识别记录的 `data-id`。原处理器重排 `ol#reports` 里的 `li`。在这份表格版本里，排序改为重排 `tbody` 里的 `tr`，整行的月份、订单数和对账状态一起移动。

- `caption` 给表格起名。`Report 42: monthly orders` 说明表的主题，排序变化时表名仍然适用，当前排序由按钮报告。
- `th scope="col"` 标出列标题，`th scope="row"` 标出标识这一行的值。月份唯一标识一行，所以 May、April 用 `th` 而不是 `td`。

有了这两种标题，用户停在 `117` 上时，屏幕阅读器能告诉他这是 April 行、`Orders` 列；停在 `Pending` 上时，能报出它属于 April 行的 `Reconciliation` 列。具体导航键和播报措辞随浏览器与辅助技术而异。

#### 跨行单元格占住后面的位置

月份之外还想让读者知道这几行属于同一个季度，可以加一列并让季度标题跨行。`rowspan` 占用后续行的格位，`colspan` 占用同一行的后续列。下面单独看静态分组，May 和 April 同属 `Q2`，所以只写一个季度标题。

~~~html
<thead>
  <tr><th scope="col">Quarter</th><th scope="col">Month</th><th scope="col">Orders</th><th scope="col">Reconciliation</th></tr>
</thead>
<tbody>
  <tr><th scope="rowgroup" rowspan="2">Q2</th><th scope="row">May</th><td>128</td><td>Reconciled</td></tr>
  <tr><th scope="row">April</th><td>117</td><td>Pending</td></tr>
</tbody>
~~~

下图把每个 `tr` 写入的单元格与最终格位对齐，说明 April 行为什么少写一个单元格。

![Q2 占住 May 和 April 两行的第一列，April 行的三个单元格从第二列开始](../../frontend/html-css/resources/table-rowspan-quarter.svg)

若 April 行仍写四个单元格，最后一个会落到第五列。`scope="rowgroup"` 说明 `Q2` 是整个 `tbody` 的标题。

#### 窄屏上让表格自己横向滚动

列多的表在窄屏上放不下时，让表格区域单独横向滚动。这样用户看右侧列时，表外的标题和按钮仍留在屏幕内。给滚动区一个可读的名称，并让键盘用户能聚焦到这个区域后横向滚动。

~~~html
<div class="table-scroll" role="region" aria-label="Monthly orders table scroll area" tabindex="0">
  <table>…</table>
</div>
~~~

~~~css
.table-scroll { overflow-x: auto; }
~~~

`tabindex="0"` 把这个容器加到后面要走的 Tab 路线上。滚动容器会怎样影响周边布局，见[哪些声明会建立 BFC，各带什么副作用](#%E5%93%AA%E4%BA%9B%E5%A3%B0%E6%98%8E%E4%BC%9A%E5%BB%BA%E7%AB%8B%20BFC%EF%BC%8C%E5%90%84%E5%B8%A6%E4%BB%80%E4%B9%88%E5%89%AF%E4%BD%9C%E7%94%A8)。

### 焦点顺序跟随源码

键盘用户按 Tab 在可聚焦元素之间移动，这条路径叫 sequential focus navigation (顺序焦点导航)。屏幕阅读器线性阅读时还会经过标题、段落和单元格等不能用 Tab 到达的内容。对本页的普通 HTML 结构，两条路线默认都以 DOM 中的文档次序为基础。下列规则具体决定哪些节点会进入 Tab 顺序。

具体有三条规则：

1. 带 `href` 的链接、可用的按钮和表单控件通常按文档次序进入 Tab 顺序。
2. `tabindex="0"` 把本来不可聚焦的元素按源码位置加入 Tab 顺序；`tabindex="-1"` 让元素可被脚本 `focus()`，但不进入 Tab 顺序。表单出错后把焦点移到错误摘要，用的就是后者。
3. 正数 `tabindex` 会让这些元素排在所有 `tabindex="0"` 和原生可聚焦元素之前，按数值从小到大访问。它让焦点先跳到页面某处再回到开头，几乎总是破坏顺序，不要用。

#### 视觉重排的代价

报表页的源码把“最近优先”写在前面。若要把“最早优先”放在左边，可以用 Flexbox 的 `order` 把它在屏幕上往前移，文档次序仍保持原样。`flex-direction: row-reverse`、Grid 的放置规则和绝对定位也有这种区别。

~~~css
#sort-controls { display: flex; }
#sort-controls [data-sort="oldest"] { order: -1; }
~~~

视觉上从左到右是“最早优先 | 最近优先”，但按 Tab 时焦点先到右边的“最近优先”，再往左跳到“最早优先”；屏幕阅读器也先读“最近优先”。看着屏幕操作的键盘用户会觉得焦点在乱跳。

修法是直接调换两个按钮在 HTML 里的顺序，让源码顺序就是想要的阅读顺序，再删掉 `order`。视觉移动只适合不改变阅读意义的场合，例如纯装饰元素。

> [!info] 草案：`reading-flow` 与 `reading-order`
> 给这两个按钮调一次源码顺序就够了。如果同一组卡片在不同列数下采用不同的视觉顺序，固定 DOM 顺序就未必能对齐每种布局。CSS Display Level 4 草案提供 `reading-flow`（用于容器）与 `reading-order`（用于项目），由 CSS 指定阅读和顺序焦点导航的次序，DOM 结构仍在原位。Chrome 从 137 起提供支持，采用前要在目标浏览器和读屏环境核对，也要让忽略这两条属性时的源码顺序仍然可用。

#### 焦点要看得见、不被盖住

浏览器默认焦点框清楚时可以直接保留。如果要统一主题，用 `:focus` 能为所有焦点加样式，鼠标点按钮时也会出现。有些互动只需在用户需要位置提示时显示额外轮廓。这时可以用 `:focus-visible` 保留清晰的键盘提示，同时让浏览器决定其他情况下是否需要它：

~~~css
#sort-controls button:focus-visible {
  outline: 3px solid #1a5fb4;
  outline-offset: 2px;
}
~~~

`:focus-visible` 只在浏览器判断用户需要看到焦点时匹配，例如键盘操作；鼠标点击按钮时通常不显示焦点框。获得焦点的元素也不能被吸顶的页头、页脚或浮层完全盖住，否则用户按了 Tab 却找不到焦点。

### 状态不能只靠颜色

报表页有两处状态：哪个排序按钮处于按下状态，哪一行还没对账。只用颜色表达这两种状态，色觉障碍用户、黑白打印和高对比度模式下的用户都会丢失信息；屏幕阅读器更是读不出颜色。

每种状态要同时满足两个条件：

- **程序可读**：按下状态写在 `aria-pressed="true"` 上，辅助技术会读作“已按下”；对账状态写成单元格里的文字 `Pending`。
- **视觉上不只靠色相**：再加一种颜色以外的线索，例如边框、字重、图标或文字。

~~~css
#sort-controls button[aria-pressed="true"] {
  border-bottom: 3px solid currentColor;
  font-weight: 600;
}

td.pending {
  background: #fff3d6; /* 颜色只是辅助，单元格里仍写 Pending */
}
~~~

切换排序时，脚本重排行，并把当前按钮的 `aria-pressed` 设为 `true`，另一个设为 `false`。CSS 直接按同一属性加边框和字重，所以每个按钮的可见样式和读屏状态用的是同一份信息。表单错误也要同时照顾可见文字和程序可读的状态，见[表单控件怎样命名、提交和校验？](#10.%20%E8%A1%A8%E5%8D%95%E6%8E%A7%E4%BB%B6%E6%80%8E%E6%A0%B7%E5%91%BD%E5%90%8D%E3%80%81%E6%8F%90%E4%BA%A4%E5%92%8C%E6%A0%A1%E9%AA%8C%EF%BC%8C%E6%89%8D%E5%AF%B9%E6%89%80%E6%9C%89%E4%BA%BA%E5%8F%AF%E7%94%A8%EF%BC%9F)。

### 用户输入按文字显示

如果模板里要显示 `Orders < 100`，可以在 HTML 正文中写 `Orders &lt; 100`。`&lt;` 是 character reference (字符引用)，浏览器会把它解码成 `<`。同理，`&amp;` 显示 `&`，`&nbsp;` 产生不换行空格。解析 `<script>` 和 `<style>` 内容时，字符引用不会像正文那样解码。

字符引用是写源码的手段，不是安全显示动态字符串的手段。报表标题、负责人姓名这类来自用户的值，要通过 DOM 的文本接口（如 `textContent`）写进页面，浏览器只把它当文字；不要把拼接好的字符串交给 `innerHTML` 当标记解析。几种内容接口的区别见[怎样查询和修改 DOM？](#3.%20%E6%80%8E%E6%A0%B7%E6%9F%A5%E8%AF%A2%E5%92%8C%E4%BF%AE%E6%94%B9%20DOM%EF%BC%8C%E6%89%8D%E6%8B%BF%E5%88%B0%E5%B9%B6%E6%94%B9%E5%88%B0%E9%A2%84%E6%9C%9F%E7%9A%84%E8%8A%82%E7%82%B9%EF%BC%9F)，不可信文本的安全显示见[不可信报表标题怎样安全显示？](../../engineering-foundations/services/sessions-and-browser-boundaries.md#%E4%B8%8D%E5%8F%AF%E4%BF%A1%E6%8A%A5%E8%A1%A8%E6%A0%87%E9%A2%98%E6%80%8E%E6%A0%B7%E5%AE%89%E5%85%A8%E6%98%BE%E7%A4%BA%EF%BC%9F)。

### 结构定好之后，表单和样式从这里接手

到这里，报表页有了能被正确解释的骨架、可跳转的标题和 landmark、带行列标题的真表格，以及与视觉一致的源码顺序；排序按钮和对账状态都不只靠颜色。

下一步给报表页加一张筛选表单。问题变成：控件的名字从哪来，用户的选择怎样变成 URL 查询串，出错时又怎样让所有人都发现？见[表单控件怎样命名、提交和校验，才对所有人可用？](#10.%20%E8%A1%A8%E5%8D%95%E6%8E%A7%E4%BB%B6%E6%80%8E%E6%A0%B7%E5%91%BD%E5%90%8D%E3%80%81%E6%8F%90%E4%BA%A4%E5%92%8C%E6%A0%A1%E9%AA%8C%EF%BC%8C%E6%89%8D%E5%AF%B9%E6%89%80%E6%9C%89%E4%BA%BA%E5%8F%AF%E7%94%A8%EF%BC%9F)。

> [!info]- 来源
> - 文档骨架、语言、元数据、标题与 landmark 元素、内容模型：WHATWG HTML Living Standard §3–4，[The lang attribute](https://html.spec.whatwg.org/multipage/dom.html#the-lang-and-xml:lang-attributes)（§3.2.6.2：用户代理可据语言选字体、发音、词典和日期选择器等控件界面）、[Document semantics and metadata](https://html.spec.whatwg.org/multipage/semantics.html)、[Sections](https://html.spec.whatwg.org/multipage/sections.html)，更新时间 2026-11-11，检查于 2026-11-11。
> - 窄屏视口的宽度、CSS 像素与初始缩放比例见 [MDN — Viewport meta tag](https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Elements/meta/name/viewport)，检查于 2026-12-03。
> - 文本语义速查（段落、换行、主题分隔、强调、修订、列表）：WHATWG HTML Living Standard，[Grouping content](https://html.spec.whatwg.org/multipage/grouping-content.html)、[Text-level semantics](https://html.spec.whatwg.org/multipage/text-level-semantics.html)、[Edits](https://html.spec.whatwg.org/multipage/edits.html)，检查于 2026-11-11。
> - 表格标题、`th scope`、行列标题关系、`rowspan`/`colspan` 格位：WHATWG HTML Living Standard §4.9，[Tables](https://html.spec.whatwg.org/multipage/tables.html)，检查于 2026-11-11。
> - 顺序焦点导航与 `tabindex` 的 0、负数、正数取值：WHATWG HTML Living Standard §6.6.3，[The tabindex attribute](https://html.spec.whatwg.org/multipage/interaction.html#attr-tabindex)，检查于 2026-11-26。为滚动容器提供键盘入口和可访问名称见 [MDN CSS `overflow` 的 Accessibility 节](https://developer.mozilla.org/en-US/docs/Web/CSS/overflow#accessibility)，检查于 2026-12-03。
> - `order` 不影响非视觉媒体与顺序导航，以及 `reading-flow`、`reading-order`：W3C CSS Display Level 4，§3.1、§4，Working Draft（2025-11-06），[CSS Display Level 4](https://www.w3.org/TR/css-display-4/#reading-flow)；Flexbox 重排与可访问性：W3C CSS Flexible Box Layout Level 1 §5.4；Grid 放置：W3C CSS Grid Layout Level 2 §4，检查于 2026-11-11。
> - Chrome 137 支持的 `reading-flow`、`reading-order` 与视觉重排的焦点问题见 [Chrome — Use CSS reading-flow for logical sequential focus navigation](https://developer.chrome.com/blog/reading-flow)，2025-05-01。
> - landmark 区域与多个同类 landmark 用名称区分：W3C HTML Accessibility API Mappings 1.0（元素到 landmark 角色的映射），[HTML AAM](https://www.w3.org/TR/html-aam-1.0/)；WAI-ARIA Authoring Practices Guide，[Landmark Regions](https://www.w3.org/WAI/ARIA/apg/practices/landmark-regions/)，检查于 2026-11-26。
> - `:focus-visible` 由浏览器按启发式判断是否匹配：W3C Selectors Level 4 §9.4，[The Focus-Indicated Pseudo-class](https://www.w3.org/TR/selectors-4/#the-focus-visible-pseudo)，检查于 2026-11-26。
> - 焦点可见、焦点不被完全遮挡、状态不只用颜色：W3C WCAG 2.2，Success Criteria 2.4.7、2.4.11、1.4.1，Recommendation（2024-12-12），[WCAG 2.2](https://www.w3.org/TR/WCAG22/)，检查于 2026-11-11。
> - 字符引用、script data 与 RAWTEXT 解析状态、动态文本：WHATWG HTML Living Standard §13.2.5、§13.5，[Parsing HTML documents](https://html.spec.whatwg.org/multipage/parsing.html)、[Named character references](https://html.spec.whatwg.org/multipage/named-characters.html)；WHATWG DOM Standard，[`Node.textContent`](https://dom.spec.whatwg.org/#dom-node-textcontent)，检查于 2026-11-11。
> - 搜索摘要、站点图标与 meta keywords：Google Search Central，[Snippets](https://developers.google.com/search/docs/appearance/snippet)、[Favicon](https://developers.google.com/search/docs/appearance/favicon-in-search)、[Supported meta tags](https://developers.google.com/search/docs/crawling-indexing/special-tags)，检查于 2026-11-11。
## 10. 表单控件怎样命名、提交和校验，才对所有人可用？

用户在[上一章的报表页](#9.%20%E9%A1%B5%E9%9D%A2%E7%BB%93%E6%9E%84%E6%80%8E%E6%A0%B7%E8%AE%A9%E6%89%80%E6%9C%89%E4%BA%BA%E9%83%BD%E8%83%BD%E8%AF%BB%E6%87%82%E5%92%8C%E6%93%8D%E4%BD%9C%EF%BC%9F)已经能查看每个月的订单数。现在他想只看 4 月以来某些地区和状态的订单，并把筛选结果分享给同事。要办到这件事，控件先要能被识别和操作，选择还要沿表单请求到达服务器。最后用同页的通知邮箱表单看校验失败时，怎样让用户发现问题并确认已改对。

筛选项用 `from` 表示起始月份，`region` 表示地区，`status` 表示订单处理状态（`open` 处理中、`closed` 已完成）。上一章表格里的 `Pending` 是另一件事，指该月的对账状态。控件沿用英文界面，筛选规则是本例的应用约定。

### 每个控件先要有名字

把文字放在输入框旁边，视觉上能看出两者是一组。浏览器还需要明确的关联，才能告诉屏幕阅读器这个输入框叫什么。字段的 accessible name (可访问名称) 通常来自关联的 `label`，按钮通常用自己的文字。

下面的 `label for="from"` 通过 `id="from"` 找到控件，`name="from"` 则告诉浏览器提交时用哪个字段名。开头的隐藏字段 `sort` 带上上一章已经选好的排序，以便提交筛选后仍按同一顺序显示。

~~~html
<form action="/reports/42" method="get">
  <input type="hidden" name="sort" value="recent">

  <label for="from">From month</label>
  <input id="from" name="from" type="month" value="2026-04" required>

  <label for="region">Region</label>
  <select id="region" name="region">
    <option value="" selected>All regions</option>
    <option value="north">North</option>
    <option value="south">South</option>
  </select>

  <fieldset>
    <legend>Order status</legend>
    <label><input type="checkbox" name="status" value="open"> Open</label>
    <label><input type="checkbox" name="status" value="closed"> Closed</label>
  </fieldset>

  <button type="submit">Filter reports</button>
</form>
~~~

- **关联标签的两种写法都有效**：用 `for` 指向控件的 `id`（`From month`、`Region`），或把控件直接包在 `label` 里（两个复选框）。关联后，点击标签文字也会作用到控件，例如点 `Open` 这个词就能勾选复选框，点击区域因此变大。
- **`fieldset` 与 `legend` 给一组控件起组名**：两个复选框回答的是同一个问题 `Order status`。辅助技术可能按平台习惯在每个选项前重复读组名，所以组名要短；各选项自己的标签仍要能单独辨认。
- **按钮用文字命名**：`Filter reports` 既是可见文字，也是可访问名称。

### 原生控件自带键盘操作

可见标签解决的是“这是什么字段”。用户接下来还要知道眼前是下拉框还是复选框、当前选了什么，并能用键盘修改。用原生控件时，角色、状态和键盘操作都由浏览器提供。跟一位只用键盘的用户走一遍筛选表单。

1. 按 Tab，焦点按源码顺序依次经过起始月份、地区、两个复选框和提交按钮。隐藏字段 `sort` 不可见也不可聚焦。焦点为什么跟随源码顺序，见[焦点顺序跟随源码](#%E7%84%A6%E7%82%B9%E9%A1%BA%E5%BA%8F%E8%B7%9F%E9%9A%8F%E6%BA%90%E7%A0%81)。
2. 起始月份保留预设值 `2026-04`。月份控件内部可能有年、月等多个键盘停靠点；用户继续按 Tab 离开它。
3. 到达 `Region` 下拉框，保留当前选项 `All regions`，按 Tab 离开。这个单选下拉框向辅助技术报告的角色是 combobox (组合框)。
4. 到达名为 `Open` 的复选框。它初始未选中，按空格键选中。再按 Tab 到 `Closed`，同样按空格键选中。
5. 按 Tab 到 `Filter reports` 按钮，按空格键或 Enter 激活，提交表单。

最终选择是：2026 年 4 月起、全部地区、处理中和已完成两种状态。各浏览器和屏幕阅读器的播报措辞不一定相同，但名称、角色、状态和键盘操作都由原生控件提供。

### 浏览器怎样把选择变成 GET 查询串

筛选只读取数据，适合用 GET 把结果条件写进可收藏、分享和后退的 URL。查询串会出现在地址栏、浏览历史和服务器日志里，密码、令牌等敏感值应留在查询串之外。

按下 `Filter reports` 后，这份表单先检查 `required` 等约束。校验通过，浏览器按 `name` 收集控件的当前值，得到一份 entry list (表单项列表)。控件缺少 `name`、被禁用或属于未勾选的复选框或单选按钮，都跳过。提交按钮只有具名且确实触发了这次提交，才会产生表单项。

| 控件（文档顺序） | 是否产生项 | 项 |
| --- | --- | --- |
| 隐藏字段 `sort` | 是 | `sort=recent` |
| 起始月份 | 是 | `from=2026-04` |
| 地区（选中 `All regions`，值为空串） | 是，值为空 | `region=` |
| `Open`（已选中） | 是 | `status=open` |
| `Closed`（已选中） | 是 | `status=closed` |
| 提交按钮（无 `name`） | 否 | — |

表单项按文档次序收集。源码中的两个复选框都没写 `checked`，提交时看用户实际勾了哪些。即使先勾 `Closed` 再勾 `Open`，仍是 `status=open` 在前。两个都不勾时两项都省略，选择 `All regions` 则提交一项，值是空串。

接着按 `application/x-www-form-urlencoded` 编码，每项写成 `name=value`，项之间用 `&` 连接。为了让分隔符与值里的字符可区分，值里的空格写成 `+`，原有 `+` 写作 `%2B`，例如 `a&b` 成为 `a%26b`。ASCII 字母、数字和 `*`、`-`、`.`、`_` 保留，其余字符（包括中文和 `=`）按编码后的字节写成 `%XX`，本页使用 UTF-8。

编码结果替换 `action` 地址的整个查询部分，再导航到新地址。哪怕把 `?sort=recent` 写进 `action`，它也会被替换掉，所以把 `sort` 放进隐藏字段才会随新的条件一起发出。

~~~text
/reports/42?sort=recent&from=2026-04&region=&status=open&status=closed
~~~

如果用户先点“最早优先”，切换排序的代码也要把隐藏字段更新为 `oldest`，否则上面的流程仍会收集旧值 `recent`。URL 里每段该放什么，见[地址变了，浏览器什么时候加载新文档？](#7.%20%E5%9C%B0%E5%9D%80%E5%8F%98%E4%BA%86%EF%BC%8C%E6%B5%8F%E8%A7%88%E5%99%A8%E4%BB%80%E4%B9%88%E6%97%B6%E5%80%99%E5%8A%A0%E8%BD%BD%E6%96%B0%E6%96%87%E6%A1%A3%EF%BC%8C%E7%95%8C%E9%9D%A2%E7%8A%B6%E6%80%81%E4%BD%95%E6%97%B6%E8%AF%A5%E5%86%99%E8%BF%9B%20URL%EF%BC%9F)。

#### 月份字段的值长什么样

浏览器支持 `type="month"` 时，非空值是 `2026-04` 这样的年月字符串：至少四位且大于零的年份，一个连字符，再加 `01`–`12` 的两位月份。不支持这一类型的浏览器会把它当普通文本框，用户可以输入任意字符串，也没有月份选择器和格式校验。`required` 只能阻止正常途径下的空值提交；有人直接改 URL 或绕过浏览器发请求时，它不起作用。

### 查询串的含义由应用约定

HTML 和 URL 只规定怎样把选择编码成 `name=value`，不规定 `region=` 是“全部地区”还是“地区为空”，也不规定两个 `status` 是“都要满足”还是“满足其一”。这些含义由应用自己约定，服务器必须按约定校验收到的每个值。

本章的合成报表应用这样约定：

- 省略 `from` 时，按入口地址 `/reports/42?sort=recent#summary` 的用法显示全部已有月份。用户主动提交筛选时，表单要求选择起始月份。服务端收到显式的 `from` 则校验它是有效年月，空值或格式错误时提示重新选择。筛选后只保留不早于这个月的汇总行，没有可列出的月份时显示空结果和说明。
- `region=` 和省略 `region` 都表示全部地区；`north`、`south` 分别表示北区、南区；其他非空值返回错误。
- 省略全部 `status` 表示不限制状态；多个 `status` 组成列表，订单命中其中任一个就计入；未知状态值返回错误。

| 用户选择 | GET 请求 | 服务器按约定怎样筛选 |
| --- | --- | --- |
| 4 月起、全部地区、未选状态 | `/reports/42?sort=recent&from=2026-04&region=` | May、April 两行，统计所有地区和状态的订单 |
| 4 月起、全部地区、处理中与已完成 | `/reports/42?sort=recent&from=2026-04&region=&status=open&status=closed` | 同样两行，只统计这两种状态的订单；就是上面键盘用户发出的请求 |
| 4 月起、北区、只选处理中 | `/reports/42?sort=recent&from=2026-04&region=north&status=open` | 两行，只统计北区处理中的订单 |
| 5 月起、北区、未选状态 | `/reports/42?sort=recent&from=2026-05&region=north` | 只剩 May 一行，统计北区全部状态的订单 |

本例的汇总行按月份保留，地区和订单状态改变的是每行统计的订单数，可以为零。当前只有两种状态，所以全选和不选得到同一份结果。若以后新增“已取消”，不选仍是“不限”，只选旧的两项就会排除新状态。

### 常被误解的控件行为

排查请求时可以顺着刚才的路径查，先看谁触发提交，再看每个控件此刻提供什么值，最后看服务端接受哪些值。

- **`type="password"` 只遮住屏幕显示**，不会加密传输，也不替代服务端的安全存储。
- **文件选择器的 `accept` 只是类型提示**，用户仍可能选到别的文件，服务器必须校验收到的内容。
- **一个字段提交多个值有两种写法**：多个同名复选框，或 `<select multiple>`。同名的单选按钮则构成一组，组内只能选中一个。
- **表单里不写 `type` 的 `<button>` 默认是提交按钮。** 表单里放一个“清空筛选”（`Clear filters`）按钮却忘了写类型，点它就会提交表单。所以每个按钮都写明 `type="submit"`、`type="reset"` 或 `type="button"`。要跳转页面则用带真实 `href` 的链接，见[图片和音视频该怎样写语义、定地址？](#6.%20%E5%9B%BE%E7%89%87%E5%92%8C%E9%9F%B3%E8%A7%86%E9%A2%91%E8%AF%A5%E6%80%8E%E6%A0%B7%E5%86%99%E8%AF%AD%E4%B9%89%E3%80%81%E5%AE%9A%E5%9C%B0%E5%9D%80%E3%80%81%E9%80%89%E6%96%87%E4%BB%B6%E5%92%8C%E5%AE%9A%E5%8A%A0%E8%BD%BD%E6%97%B6%E6%9C%BA%EF%BC%9F)中 `<a>` 与 `<button>` 的区分。
- **级联选项要清掉失效的旧值。** 假设地区下面还有一级门店，用户先选北区的某家门店，再把地区改成南区：应用更新门店选项时，必须同时清除已经不属于南区的旧门店值，否则旧值会被一并提交。选项暂时加载不出来时，要明确告诉用户，而不是留一个空下拉框。

### 自定义校验错误：一份完整配方

换到独立的通知邮箱表单，专看同一个输入框怎样从出错走到修正。靠 `required` 和 `type="email"`，浏览器已经能拦下空值或格式不符的提交。若希望提示留在字段旁，用户修改时也能看到反馈，可以接管浏览器的提示。`invalid` 事件报告哪个控件没通过约束，取消这个事件会关掉浏览器自己的提示，拦截仍然生效。

~~~html
<form action="/notification-settings" method="post">
  <label for="email">Notification email</label>
  <input id="email" name="email" type="email" required
         placeholder="name@example.com" aria-describedby="email-help email-feedback">
  <p id="email-help">We email you when a filtered report is ready.</p>
  <p id="email-feedback" aria-live="polite"></p>
  <button type="submit">Save notification settings</button>
</form>
~~~

`aria-describedby` 把帮助和当前反馈都关联为字段的描述，用户回到字段时可以一起读到。`aria-live="polite"` 把反馈段落标成 live region (实时区域)，可以在不移走焦点的情况下向读屏报告文字更新。段落从一开始就存在，初始内容为空。修正后要替换掉旧错误文字，即使换成 `hidden`，被 `aria-describedby` 直接引用的文字仍可能计入描述。

脚本要在表单节点存在之后运行：放在表单标记之后，或作为外部脚本加 `defer`。脚本调度的细节见[打开一个 URL 后，页面怎样变得可见又可交互？](#1.%20%E6%89%93%E5%BC%80%E4%B8%80%E4%B8%AA%20URL%20%E5%90%8E%EF%BC%8C%E9%A1%B5%E9%9D%A2%E6%80%8E%E6%A0%B7%E5%8F%98%E5%BE%97%E5%8F%AF%E8%A7%81%E5%8F%88%E5%8F%AF%E4%BA%A4%E4%BA%92%EF%BC%9F)。

~~~js
const email = document.querySelector("#email");
const feedback = document.querySelector("#email-feedback");
let showFeedbackOnInput = false;

function updateEmailFeedback() {
  const validity = email.validity;
  let message = email.validationMessage;

  if (validity.valid) {
    message = "Email format looks valid.";
    email.removeAttribute("aria-invalid");
  } else {
    email.setAttribute("aria-invalid", "true");
    if (validity.valueMissing) message = "Enter your notification email.";
    if (validity.typeMismatch) message = "Enter a valid email address.";
  }

  if (feedback.textContent !== message) feedback.textContent = message;
}

email.addEventListener("invalid", (event) => {
  event.preventDefault();
  showFeedbackOnInput = true;
  updateEmailFeedback();
  email.focus();
});

email.addEventListener("input", () => {
  if (showFeedbackOnInput) updateEmailFeedback();
});
~~~

`validity` 提供错因，`aria-invalid` 报告字段是否出错，实时区域提供可读的反馈文字。下图从一次空值提交开始，说明何时开始随输入更新提示，以及焦点何时回到邮箱框。

~~~mermaid
%%{init: {"flowchart": {"rankSpacing": 30, "wrappingWidth": 380}}}%%
flowchart TD
  A["初始值为空，无反馈，无 aria-invalid"]
  A -->|"空值提交触发 invalid<br/>启用随输入更新反馈"| B["valueMissing · 设置 aria-invalid = true<br/>Enter your notification email.<br/>写入反馈后聚焦邮箱框"]
  B -->|"输入 person@"| C["typeMismatch · 保留 aria-invalid = true<br/>Enter a valid email address."]
  C -->|"改成 team@example.com"| D["validity.valid · 移除 aria-invalid<br/>Email format looks valid."]
~~~

若在邮箱框里按 Enter，焦点可能一直在框内，反馈仍会通过实时区域更新。后续输入无需再次移动焦点。多字段表单可以聚焦第一个无效字段，或者聚焦列出全部错误的摘要。

修正后再次提交，字段满足浏览器约束，表单按默认行为 POST 到服务器。`Email format looks valid.` 确认的是输入格式，通知设置要等服务器校验和保存成功后才能确认。

#### placeholder 只是样例，不是名字

在邮箱框没有值时，`placeholder` (占位提示) 会显示 `name@example.com` 这个样例。一输入就会消失，空值提交时也不会代替实际输入。因此 `Notification email` 用持续可见的 `label` 命名，填写目的用字段下方的帮助文字说明。

`::placeholder` 只选中提示文字，`:placeholder-shown` 匹配正在显示提示的整个控件。比如单独把白底上的样例改成灰色，可以写下面这条规则，输入文字的颜色仍由控件的样式决定。

~~~css
#email::placeholder {
  color: #595959;
  opacity: 1;
}
~~~

### 表单可用之后，下一步看样式怎样生效

现在控件的名字、提交值和反馈都有明确来源。同一套标记也会遇到多套样式，例如报表的普通单元格有默认文字颜色，`Pending` 单元格还有状态样式。哪条 `color` 生效，没写 `font-family` 时字体又来自哪里？见[多条 CSS 声明冲突时谁赢？](#11.%20%E5%A4%9A%E6%9D%A1%20CSS%20%E5%A3%B0%E6%98%8E%E5%86%B2%E7%AA%81%E6%97%B6%E8%B0%81%E8%B5%A2%EF%BC%8C%E6%B2%A1%E6%9C%89%E5%A3%B0%E6%98%8E%E6%97%B6%E5%80%BC%E5%8F%88%E4%BB%8E%E5%93%AA%E6%9D%A5%EF%BC%9F)。

> [!info]- 来源
> - 表单标签、分组、输入类型、按钮默认类型、当前控件状态、月份字符串：WHATWG HTML Living Standard §4.10，[Forms](https://html.spec.whatwg.org/multipage/forms.html)、[The input element](https://html.spec.whatwg.org/multipage/input.html)、[Months](https://html.spec.whatwg.org/multipage/common-microsyntaxes.html#months)，更新时间 2026-11-11，检查于 2026-11-11。
> - placeholder 与标签的边界：[WHATWG HTML — placeholder](https://html.spec.whatwg.org/multipage/input.html#the-placeholder-attribute)；`::placeholder` 与 `:placeholder-shown`：[CSS Pseudo-Elements Level 4 — placeholder](https://www.w3.org/TR/css-pseudo-4/#placeholder-pseudo)、[Selectors Level 4 — placeholder-shown](https://www.w3.org/TR/selectors/#placeholder)，检查于 2026-11-13。
> - 单选 `<select>` 映射为 combobox：W3C HTML Accessibility API Mappings 1.0 §3.5.116，Working Draft（2026-10-12），[HTML AAM](https://www.w3.org/TR/2026/WD-html-aam-1.0-20261012/)，检查于 2026-11-11。
> - 复选框空格键、按钮空格键与 Enter：WAI-ARIA Authoring Practices Guide，[Checkbox keyboard interaction](https://www.w3.org/WAI/ARIA/apg/patterns/checkbox/#keyboardinteraction)、[Button keyboard interaction](https://www.w3.org/WAI/ARIA/apg/patterns/button/#keyboardinteraction)，检查于 2026-11-11。
> - 表单项按 tree order 收集、跳过规则（禁用、非提交者按钮、未选中复选框与单选）、重复名称：WHATWG HTML Living Standard §4.10.22.4，[Constructing the entry list](https://html.spec.whatwg.org/multipage/form-control-infrastructure.html#constructing-form-data-set)，检查于 2026-11-26。
> - GET 提交用编码结果替换 action URL 的查询部分（Mutate action URL）：WHATWG HTML Living Standard §4.10.22.3，[Form submission algorithm](https://html.spec.whatwg.org/multipage/form-control-infrastructure.html#form-submission-algorithm)，检查于 2026-11-26。
> - URL 表单编码（空格变 `+`、保留字符百分号编码）：WHATWG URL Standard，[application/x-www-form-urlencoded serializer](https://url.spec.whatwg.org/#concept-urlencoded-serializer)，检查于 2026-11-11。
> - 约束验证、可取消的 `invalid` 事件、`validity`，以及服务器不能依赖客户端校验：WHATWG HTML Living Standard §4.10.21，[Constraints](https://html.spec.whatwg.org/multipage/form-control-infrastructure.html#constraints)（含 §4.10.21.4 Security），检查于 2026-11-26。
> - 标签、分组与提交后的错误处理：W3C WAI Forms Tutorial，[Labeling Controls](https://www.w3.org/WAI/tutorials/forms/labels/)、[Grouping Controls](https://www.w3.org/WAI/tutorials/forms/grouping/)、[User Notification](https://www.w3.org/WAI/tutorials/forms/notifications/#after-submit)，检查于 2026-11-11。保留实时区域并更新 `aria-live="polite"` 的反馈见 [User Notification — During typing](https://www.w3.org/WAI/tutorials/forms/notifications/#during-typing)，检查于 2026-12-03。
> - 被 `aria-describedby` 直接引用的隐藏节点仍计入描述：W3C Accessible Name and Description Computation 1.2 §4.3.2 步骤 2A（Hidden Not Referenced），Working Draft（2026-11-04），[computation steps](https://www.w3.org/TR/accname-1.2/#computation-steps)，检查于 2026-11-26。
## 11. 多条 CSS 声明冲突时谁赢，没有声明时值又从哪来？

April 行的 `td.pending` 显示 `Pending`。假设样式表给所有单元格写了 `td { color: #222; }`，又给待对账的单元格写了 `td.pending { color: #8a3b00; }`，两条都匹配这一个格子的 `color`。它的 `font-family` 可能一条都没有写。浏览器要为每个属性分别回答这两个问题：有多条声明时听谁的，没有声明时用什么值。

先筛出适用的声明，再用 cascade (层叠) 选出 cascaded value (层叠值)。胜出值还可能要求另取来源，例如 CSS-wide keyword (CSS 全局关键字) `inherit` 要求取父元素的值。下图只跟踪一个元素的一个属性，便于区分筛选、选胜者和最终取值。

```mermaid
flowchart TD
    S["一个元素的一个属性"] --> F["过滤不适用的声明"]
    F --> Q{"还有候选声明吗？"}
    Q -- 有 --> W["按层叠优先级选出一个值"]
    Q -- 无 --> D["按属性取继承值或初始值"]
    W --> V["处理全局关键字<br/>替换 var()"]
    D --> C["得到计算值"]
    V --> C
```

图末的 computed value (计算值) 是布局的输入。比如 `width` 的计算值可以是 `auto`。对普通的块盒，要等到知道父级提供了多宽的空间，布局才能求出以像素表示的 used value (使用值)。

### 选择器决定声明落到哪个元素上

例如 `td.pending` 只匹配有 `pending` 类的单元格，其他格子的 `color` 根本不用跟它比。碰到按位置匹配的规则，还需要先弄清浏览器在数哪些元素。

#### 结构伪类怎样计数

普通数据行连续时，`:nth-child(even)` 按行位置交替着色。为了看清“元素位置”和“第几条数据”的差别，另用一个小表，在 A、B、C 三行数据之前插一行组标题。第一条规则仍数所有兄弟元素。第二条用 `of .data-row` 缩小计数范围，先用字重标出它选中的行。

~~~html
<table>
<tbody>
  <tr class="heading"><th>本月订单</th></tr>
  <tr class="data-row"><td>数据 A</td></tr>
  <tr class="data-row"><td>数据 B</td></tr>
  <tr class="data-row"><td>数据 C</td></tr>
</tbody>
</table>
~~~

~~~css
tbody > tr:nth-child(even) { background: #f4f7fb; }
tbody > tr:nth-child(even of .data-row) { font-weight: 600; }
~~~

结构伪类只数元素兄弟，源码里的空白文本节点不占位置，序号从 1 开始。`:nth-child(表达式 of S)` 先用选择器列表 `S` 筛出兄弟，再按筛选后的位置计数：

| 行 | 所有 `tr` 中的序号 | `.data-row` 中的序号 | `:nth-child(even)` | `:nth-child(even of .data-row)` |
| --- | ---: | ---: | --- | --- |
| 组标题 | 1 | — | — | — |
| 数据 A | 2 | 1 | 命中 | — |
| 数据 B | 3 | 2 | — | 命中 |
| 数据 C | 4 | 3 | 命中 | — |

第一条规则给 A、C 加背景，第二条给 B 加粗，两条规则并不争夺同一属性。想按数据行交替着色，就要用 `of .data-row`。写成 `tr.data-row:nth-child(even)` 不行：它只额外要求匹配的行带这个类，`:nth-child()` 仍按全部兄弟计数，结果还是 A、C。

同族的其他写法：

- `:first-child`、`:last-child` 按元素兄弟中的首尾位置匹配；`:nth-last-child()` 从末尾倒数。
- `:nth-child(2n+1)` 中 `n` 依次取 0、1、2……，所以选中第 1、3、5……个。
- `:nth-last-child(-n+2 of .data-row)` 在数据行中从末尾数：C 是 1、B 是 2、A 是 3；`-n+2` 取得 2 和 1，所以选中 B、C。
- `-of-type` 形式（如 `:nth-of-type()`）只在同一父元素下数相同类型的兄弟，即命名空间和标签名都相同的元素。

#### 伪元素生成 DOM 之外的盒子

若只想在待对账文字外加一对装饰括号，可以让 CSS 生成盒子，保留单元格原来的文字。`::before`、`::after` 分别在元素内容前和后生成盒子，条件是 `content` 的计算值有内容、盒子也允许显示。它们属于盒树，脚本无法像查询 DOM 节点一样查询它们。`img` 这一类由外部对象提供内容的 replaced element (替换元素) 不生成这两个伪元素。

~~~html
<td class="pending">Pending</td>
~~~

~~~css
td.pending::before { content: "［"; }
td.pending::after { content: "］"; }
~~~

去掉样式，装饰括号会消失，`Pending` 仍留在文档里。有意义的状态、提示和操作入口应当留在 HTML 中。浏览器和辅助技术可能读出生成文字，WAI 已把早期的失败技术 F87 标为过时。生成内容仍会随样式更换而消失，也未必能像正文一样被选中复制。

旧代码也用 `::after` 生成无文字的辅助盒，例如[用 clearfix 包住浮动徽标](#%E7%88%B6%E7%BA%A7%E4%B8%BA%E4%BB%80%E4%B9%88%E5%8C%85%E4%B8%8D%E4%BD%8F%E6%B5%AE%E5%8A%A8%E7%9A%84%E5%BE%BD%E6%A0%87)。

### 过滤：哪些声明有资格参与比较

一条声明要进入层叠比较，需同时满足：所在样式表适用于当前文档（例如 `media` 条件成立）；外层的 `@media`、`@supports` 等条件规则为真；选择器匹配目标元素；属性名和值在解析阶段语法有效。不满足的直接丢弃，就像从没写过。

例如 `background-color: 20px` 会在解析时被丢弃。写成 `background-color: var(--surface)` 时，浏览器先保留声明，等求计算值才知道变量替换后的内容。两种写法失效时的不同结果见[变量替换失败时取哪个值](#%E5%8F%98%E9%87%8F%E6%9B%BF%E6%8D%A2%E5%A4%B1%E8%B4%A5%E6%97%B6%E5%8F%96%E5%93%AA%E4%B8%AA%E5%80%BC)。下节先看通过过滤的声明怎样比较。

### 层叠按六步比较

每次只比较同一个元素的同一个属性。对开头的 `color`，假设两条规则都来自同一份作者样式表、都未分层，前四步就会持平，第五步才轮到比较 `td` 和 `td.pending` 的权重。遇到多条候选时，每步保留这一项最优的声明。剩下一条就定出胜者，有几条并列才继续比。

1. **来源与重要性。** 声明来自三个来源：user agent (用户代理，即浏览器默认样式)、用户（读者自己配置的样式）、作者（网页开发者）。加上 `!important` 和动画、过渡，优先级从高到低是：

   | 优先级 | 声明 |
   | ---: | --- |
   | 1 | 过渡中的声明 |
   | 2 | 用户代理 `!important` |
   | 3 | 用户 `!important` |
   | 4 | 作者 `!important` |
   | 5 | 动画声明 |
   | 6 | 作者普通声明 |
   | 7 | 用户普通声明 |
   | 8 | 用户代理普通声明 |

   把普通和重要的三组来源分开看：普通组里作者优先，重要组里用户代理、用户优先。例如用户为可读性设置的重要样式优先于网页作者的重要样式。作者自己用 `!important` 临时盖过普通声明后，同来源的普通声明便无法盖回去。HTML `bgcolor` 这类非 CSS 表现提示也会被翻译成 CSS 规则，进入用户代理来源，或进入用户普通声明和作者普通声明之间的专用来源。
2. **封装上下文。** Shadow DOM (影子 DOM) 把组件内部的树和页面外部的树隔开。如果内外声明都适用于同一元素，例如组件的宿主元素，来源和重要性又相同，普通声明优先选外层，重要声明优先选内层。
3. **元素附加样式。** 前两步持平后，元素的 `style` 属性优先于样式表里用选择器匹配的规则。作者样式表里的 `!important` 在第 1 步就胜过普通的 `style` 属性声明。`<style>` 是样式表，见[内联关键 CSS](#%E5%86%85%E8%81%94%E5%85%B3%E9%94%AE%20CSS%20%E6%98%AF%E5%8A%A0%E8%BD%BD%E5%8F%96%E8%88%8D%EF%BC%8C%E4%B8%8D%E6%98%AF%E5%B1%82%E5%8F%A0%E6%8A%80%E5%B7%A7)。
4. **cascade layer (层叠层)。** 同一来源和上下文内，按层的顺序比较，见下文 [@layer](#%E7%94%A8%20@layer%20%E8%AE%A9%E5%B1%82%E5%BA%8F%E4%BB%A3%E6%9B%BF%E6%9D%83%E9%87%8D%E7%AB%9E%E8%B5%9B)。
5. **specificity (选择器权重)。** 见下一节。
6. **声明顺序。** 前面都持平时，后出现的胜出。同一文件中后写的胜；`@import` 引入的样式表按导入语句所在的位置参与排序；多个 `<link>` 样式表按链接顺序视为首尾相接。

CSS Cascading Level 6 在第 5、6 步之间又加了一步：作用域接近度，见下文 [@scope](#@scope%20%E8%AE%A9%E6%9B%B4%E8%BF%91%E7%9A%84%E4%BD%9C%E7%94%A8%E5%9F%9F%E8%83%9C%E5%87%BA)。

### 选择器权重怎样算

选择器权重写成三列 `(ID, 类/属性/伪类, 元素/伪元素)`，从左往右比：前一列分出高下，后一列再多也不能抵消。通配符 `*` 和组合符 `>`、`+`、`~`、空格不增加权重。

开头两条 `color` 规则中，`td` 的权重是 `(0, 0, 1)`，`td.pending` 多一个类，权重是 `(0, 1, 1)`，所以同层时 April 的 `Pending` 显示棕色。再单独比较一个 ID 与多个类，把测试标记写到同一个状态单元格上。

~~~html
<td id="sync-status" class="report status pending">Pending</td>
~~~

~~~css
#sync-status { color: #8a3b00; }
.report.status.pending { color: #b00020; }
~~~

`#sync-status` 是 `(1, 0, 0)`，三个类是 `(0, 3, 0)`。ID 列先比，1 大于 0，所以棕色胜出，即使类规则写在后面。

几种伪类的权重有特别规则：

- `:is()`、`:not()`、`:has()` 自己不计伪类，权重取参数列表中最具体的那个选择器。
- `:where()` 自己和参数的权重都是零，适合写容易被覆盖的默认样式。
- `:nth-child(… of S)`、`:nth-last-child(… of S)` 先计一个伪类，再加 `S` 中最具体选择器的权重。前面的 `tbody > tr:nth-child(even)` 是 `(0, 1, 2)`；`tbody > tr:nth-child(even of .data-row)` 多了 `.data-row` 的一个类，是 `(0, 2, 2)`。
- “最具体”按整个列表算，与实际匹配的是哪个分支无关。`:nth-child(even of .data-row, #not-in-report)` 即使页面里没有这个 ID，也按 ID 分支计权重；目标行本身仍须匹配其中某个分支才会被选中。

权重越高越难被覆盖。用属性选择器（如 `[data-state="warning"]`）表达显式状态、用扁平的单类选择器，比层层叠加的长选择器更容易维护。CSS-in-JS 生成的类名同样进入这套层叠，不会绕过它。

### 用 @layer 让层序代替权重竞赛

自己维护的一组低权重选择器，可以靠声明顺序调好优先级。第三方组件若用 ID 写颜色，后加载一个普通工具类仍盖不住。继续增加选择器权重，下一次覆盖会更难。cascade layer 能先定好重置、组件、工具三类样式谁优先，只有同层才继续比权重。迁移时要检查剩下的未分层声明和 `!important`。

层的比较规则：

- 层按首次声明的顺序排列。普通声明中，**越靠后的层越强**；未放进任何层的声明视为最后一层，比所有显式层都强。
- 重要声明中层序反转：**越靠前的层越强**，显式层的 `!important` 胜过未分层的 `!important`。
- 层只在同一来源、同一封装上下文内排序，不能越过第 1、2 步。

下面四段文字各自只用于测一个结果。先看第一段，比较组件层的 ID 和工具层的 `.text-muted`。后三段复用同一张层序表，留到下节看回滚。

~~~css
@layer reset, components, utilities;

@layer reset {
  .revert-important.has-reset { color: green; }
}

@layer components {
  #layer-status { color: #8a3b00; }
  .revert-normal { color: #8a3b00; }
  .revert-important { color: revert-layer !important; }
}

@layer utilities {
  .text-muted { color: #555; }
  .revert-normal { color: revert-layer; }
  .revert-important { color: #555 !important; }
}
~~~

~~~html
<p id="layer-status" class="text-muted">状态由工具类设为灰色</p>
<p class="revert-normal">普通声明回退到组件层</p>
<p class="revert-important has-reset">重要声明回退到 reset 层</p>
<p class="revert-important">没有更低的作者声明时退回前一来源</p>
~~~

第一段同时匹配 `components` 层的 ID 选择器 `(1, 0, 0)` 和 `utilities` 层的单类选择器 `(0, 1, 0)`。两者都是普通声明，`utilities` 层靠后，第 4 步就选出灰色，第 5 步无须再比较。

#### revert-layer 回滚到哪里

工具层想指定一个新颜色，直接写颜色值即可。若希望某个变体恢复组件当前的颜色，照抄组件色值会在主题更新后变旧。在样式表中，胜出的 `revert-layer` 让浏览器为这个元素重新取值：在优先级表上，把当前层的重要声明位置和普通声明位置都圈进去，连同两者之间的匹配声明一起跳过。

读图时先确认这段文字匹配哪些规则，再从上往下找优先级最高的 `color`。如果它的值是 `revert-layer`，右侧括号就是要跳过的范围。从括号下方继续找仍然匹配的第一条。写着其他类名的颜色是别的段落的候选值。

![层叠优先级梯子：过渡、用户代理与用户的重要声明、作者重要声明的四层、动画、作者普通声明的四层、用户与用户代理普通声明；两个括号分别标出 .revert-normal 与 .revert-important 略去的区间，以及露出的棕色、绿色和浏览器默认颜色](../../frontend/html-css/resources/cascade-layer-ladder-revert-layer.svg)

- **第二段**由 `utilities` 的普通 `revert-layer` 胜出。跳过该层的区间后，下一个匹配的是 `components` 的普通棕色。
- **第三段**由 `components` 的重要 `revert-layer` 胜出，因为重要组内 `components` 排在 `utilities` 前。跳过的区间包含 `utilities` 的重要灰色，留下更低处 `reset` 的普通绿色。
- **第四段**同样从 `components` 回滚，但少了 `.has-reset`，也就少了最后一条作者颜色声明。继续查用户样式和浏览器样式，然后按属性取默认值。图里的默认颜色对应示例没有再从上层元素指定颜色的情况。

### @scope 让更近的作用域胜出

可以用 `#report-42 .status` 把样式限定在报表里。但为报表内层写 `.status-group .status` 时，祖先虽离得近，外层选择器里的 ID 仍有更高权重。要让两条规则的权重都只取决于 `.status`，可以用 `@scope` 单独指定从哪一个祖先开始适用。

`@scope (根选择器) { … }` 以匹配根选择器的元素为范围起点。CSS Cascading Level 6 在权重之后、声明顺序之前比较 scope proximity (作用域接近度)。前面各步持平时，离目标更近的根胜出。在下面这种普通的嵌套结构里，从目标每向上走一层父元素就记一跳，无作用域的规则算无限跳。

`@scope` 括号里的根选择器不计入内部规则的权重。下面三条规则的权重都是 `(0, 1, 0)`：

~~~html
<section id="report-42">
  <div class="status-group"><p class="status">Pending</p></div>
</section>
~~~

~~~css
@scope (#report-42) { .status { color: #8a3b00; } }
@scope (.status-group) { .status { color: #555; } }
.status { color: purple; }
~~~

从 `p.status` 往上数：到 `div.status-group` 一跳，到 `section#report-42` 两跳，无作用域的规则是无限跳。所以 `.status-group` 作用域里的 `#555` 胜出，即使无作用域的紫色写在最后。

### 没有胜出声明时：继承与初始值

给整个报表设字体时，为每一处状态文字都重复写 `font-family` 会让改主题更费力。属性可以定义为默认继承，省掉这些重复。一个属性没有胜出声明时，继承属性取父元素的计算值，非继承属性取规范定义的初始值。根元素没有父元素，继承取初始值。应用在父元素上的选择器权重也留在父元素上，子元素自己的声明优先于继承。

~~~html
<article id="report">
  <span class="status">Pending</span>
</article>
~~~

~~~css
#report { color: #222; font-family: system-ui, sans-serif; margin: 2rem; }
.status { color: #8a3b00; }
~~~

`span` 自己的 `color` 声明胜出，显示棕色；它没有 `font-family` 声明，于是从父级继承 `system-ui, sans-serif`；父级的 `margin` 不继承，`span` 的外边距仍是初始值 0。`color`、`font-family`、`line-height` 默认继承；`width`、`padding`、`margin`、`display`、`position` 默认不继承。具体以每个属性定义表里的“Inherited”一栏为准。

#### 五个全局关键字

任何属性都可以写下面五个关键字，显式选择值从哪来：

| 关键字 | 结果 |
| --- | --- |
| `inherit` | 取父元素的计算值，即使该属性通常不继承 |
| `initial` | 取属性定义的初始值 |
| `unset` | 继承属性等同 `inherit`，非继承属性等同 `initial` |
| `revert` | 在作者样式里使用时，去掉作者来源（含动画）对该属性的全部声明，露出用户样式；没有用户样式就露出浏览器默认样式 |
| `revert-layer` | [回滚当前层的优先级区间](#revert-layer%20%E5%9B%9E%E6%BB%9A%E5%88%B0%E5%93%AA%E9%87%8C)，继续找下面的声明 |

`initial` 与 `revert` 的差别最容易踩坑。浏览器给 `<em>` 的默认样式是斜体，但 `font-style` 的初始值是 `normal`。对 `em` 写 `font-style: initial` 得到正体；写 `font-style: revert` 则去掉作者声明，浏览器默认的斜体重新生效。两种回滚关键字也都不等同于 `unset`。

#### 变量替换失败时取哪个值

`--surface` 是一条 custom property (自定义属性)，`var(--surface)` 把它的值代入普通属性。代入是在选出层叠值之后才做的，所以直接写错颜色和从变量读到错误颜色会有不同结果。

~~~css
.parse-invalid {
  background-color: red;
  background-color: 20px;
}

.var-invalid {
  background-color: red;
  --surface: 20px;
  background-color: var(--surface);
}
~~~

- `.parse-invalid` 的 `20px` 在过滤时就被丢弃，只剩 `red`，背景是红色。
- `.var-invalid` 的两条背景声明来自同一个规则，按声明顺序，后写的 `var(--surface)` 胜出。代入 `20px` 才发现无效。这时 `background-color` 按 `unset` 取值，它不继承，结果是初始值 `transparent`，先前落选的红色不会重新参选。

`var(--surface, white)` 的后备值适用于 `--surface` 未定义或其他取不到有效自定义属性值的情况。这里 `--surface` 已经提供了 `20px`，只是 `background-color` 接受不了这个值。

#### line-height：继承的是数字还是长度

`line-height` 写成数字、长度或百分比，继承下去的东西不同。设父元素字号 `20px`，子元素字号 `12px`：

| 父元素写法 | 父元素计算值 | 子元素继承到 | 子元素行高 |
| --- | --- | --- | --- |
| `line-height: 1.5` | 数字 `1.5` | 数字 `1.5` | `12 × 1.5 = 18px` |
| `line-height: 30px` | 长度 `30px` | 长度 `30px` | `30px` |
| `line-height: 150%` | 长度 `20 × 150% = 30px` | 长度 `30px` | `30px` |

百分比在父元素上就按父字号算成了长度，子元素继承的是这个长度，字号再小也是 `30px`，行距显得过松。数字则让每个元素按自己的字号重新计算，所以正文行高一般写无单位数字。

#### text-decoration 看起来像继承，其实是传播

检查子元素的计算值时，还要把属性取值和它最终画出来的效果分开。`text-decoration` 本身不继承。链接画出的下划线可以沿参与排版的盒子延伸到 `em` 里的文字下方。

~~~html
<a href="/reports/41">Report 41 <em>(archived)</em></a>
~~~

对 `em` 写 `text-decoration: none` 去不掉 `(archived)` 下方的线，因为那条线属于 `a`，`em` 自己本来就没有装饰。要改，就改给 `a` 设置下划线的那条规则，例如让 `a` 不画下划线，再给需要的部分单独加。

### 简写会重置没写出的子属性

标题已有斜体，只想一次改好字号、字重和行高时，`font` 简写看起来省事。shorthand property (简写属性) 会先展开成一组 longhand (长属性) 声明，再分别参与层叠。它覆盖的范围由简写本身决定，其中没填的子属性通常设为初始值。

~~~css
.report-title {
  font-style: italic;
  font-kerning: none;
  font: 600 1.25rem/1.3 system-ui, sans-serif;
}
~~~

后写的 `font` 同时重置 `font-style` 和 `font-kerning`，两条展开的声明分别盖过前面写的值。没写出的斜体回到 `normal`，简写无法填写的字偶间距调整也回到 `auto`。只想改字重或字号时，用 `font-weight`、`font-size` 等长属性。`system-ui, sans-serif` 则是设置给 `font-family` 的字体列表，浏览器按顺序尝试。

`background` 简写同理。下面的规则用一张封面图铺满报表页的头图区，`/assets/report-cover.jpg` 只是示例路径：

~~~css
.report-cover {
  background: center / cover no-repeat url("/assets/report-cover.jpg");
}
~~~

位置和尺寸之间用斜线分隔：`center / cover`。`cover` 等比缩放并盖满整个背景区，可能裁掉图片边缘；`contain` 等比缩放并完整放进背景区，可能留下空白。这条简写同时把没写出的 `background-color` 重置为 `transparent`，图片加载前或透明处就没有底色了。只想改一个方面时用长属性：

~~~css
.report-status {
  color: #704000;
  background-color: #fff3d6;
  background-image: linear-gradient(180deg, rgb(255 255 255 / 35%), transparent);
}
~~~

背景图像（包括 `linear-gradient()` 生成的渐变）画在背景色上方，背景色从图像的透明处透出来，也在图片未加载时提供底色。报表状态仍要作为文字保留，不能只靠背景色或渐变表达。

### 内联关键 CSS 是加载取舍，不是层叠技巧

把首屏需要的关键 CSS 直接写进 HTML 的 `<style>`，有时能省掉等待外部样式表的时间；外部样式表为什么会阻塞首次渲染，见[打开一个 URL 后，页面怎样变得可见又可交互？](#1.%20%E6%89%93%E5%BC%80%E4%B8%80%E4%B8%AA%20URL%20%E5%90%8E%EF%BC%8C%E9%A1%B5%E9%9D%A2%E6%80%8E%E6%A0%B7%E5%8F%98%E5%BE%97%E5%8F%AF%E8%A7%81%E5%8F%88%E5%8F%AF%E4%BA%A4%E4%BA%92%EF%BC%9F)。代价是 HTML 响应变大；外部样式表里若仍有同样的规则，这部分会下载两次；内联部分也无法被单独缓存。

在层叠里，`<style>` 和 `<link>` 的规则都是作者样式表，按文档中的位置参与声明顺序比较，内联本身不提高优先级。是否内联要看缓存命中、加载路径和实测，见[用户觉得慢时，怎样从指标走到证据？](#55.%20%E7%94%A8%E6%88%B7%E8%A7%89%E5%BE%97%E6%85%A2%E6%97%B6%EF%BC%8C%E6%80%8E%E6%A0%B7%E4%BB%8E%E6%8C%87%E6%A0%87%E8%B5%B0%E5%88%B0%E8%AF%81%E6%8D%AE%EF%BC%9F)；它与选择器匹配速度无关。

### 计算值有了，下一步算盒子

到这里，报表页每个元素的每个属性都能追到来源：要么是某条在过滤和层叠中胜出的声明，要么是继承值或初始值，要么是全局关键字指向的结果。这些计算值是布局的输入。

下一章从这些计算值出发：`width`、`padding`、`border` 和 `box-sizing` 怎样变成盒子的实际尺寸，块和浮动怎样在流里排开？见[盒子的尺寸怎样计算，块和浮动怎样在流里排开？](#12.%20%E7%9B%92%E5%AD%90%E7%9A%84%E5%B0%BA%E5%AF%B8%E6%80%8E%E6%A0%B7%E8%AE%A1%E7%AE%97%EF%BC%8C%E5%9D%97%E5%92%8C%E6%B5%AE%E5%8A%A8%E6%80%8E%E6%A0%B7%E5%9C%A8%E6%B5%81%E9%87%8C%E6%8E%92%E5%BC%80%EF%BC%9F)。

> [!info]- 来源
> - 声明过滤、来源与重要性的八级顺序、非 CSS 表现提示的来源（§6.5）、封装上下文、元素附加样式、层排序、声明顺序，以及 `revert` / `revert-layer` 的回滚范围（“current cascade layer—or between its normal and important levels”）：W3C CSS Cascading and Inheritance Level 5，§5–7.3.5，Candidate Recommendation Snapshot（2022-01-13），[CSS Cascade Level 5](https://www.w3.org/TR/css-cascade-5/)，检查于 2026-11-26。
> - `@scope` 接近度位于权重之后、声明顺序之前，跳数含代际与兄弟，无作用域根视为无限跳，根选择器不计入内部规则权重：W3C CSS Cascading and Inheritance Level 6，§2.1、§2.5.1，Working Draft（2024-09-06），[CSS Cascade Level 6](https://www.w3.org/TR/css-cascade-6/)，检查于 2026-11-26。
> - 用长后代选择器约束作用范围时的结构与权重耦合，以及作用域接近度见 [Chrome for Developers — How to use @scope to limit the reach of your selectors](https://developer.chrome.com/docs/css-ui/at-scope)。
> - 结构伪类计数、`of S` 筛选、选择器权重与 `:is()`/`:not()`/`:has()`/`:where()` 的权重规则：W3C Selectors Level 4，§13.3–13.4、§15，Working Draft（2026-01-22），[Selectors Level 4](https://www.w3.org/TR/selectors-4/)，检查于 2026-11-11。
> - `::before`、`::after` 的生成位置与被替换元素限制：W3C CSS Pseudo-Elements Level 4 §4.1，Working Draft（2025-06-27），[CSS Pseudo-Elements](https://www.w3.org/TR/css-pseudo-4/#generated-content)；`content: normal` 在这两个伪元素上计算为 `none`：W3C CSS Generated Content Level 3 §1，Working Draft（2025-12-04），[CSS Generated Content](https://www.w3.org/TR/css-content-3/)；`display: none` 不生成盒子：W3C CSS Display Level 3 §2.5，Candidate Recommendation Draft（2026-06-05），[CSS Display](https://www.w3.org/TR/css-display-3/#box-generation)，检查于 2026-11-12。
> - 生成内容用于装饰的条件，以及旧失败技术 F87 已标为过时：W3C WAI WCAG 2.2 Technique C9（2026-01-12 更新）、[C9](https://www.w3.org/WAI/WCAG22/Techniques/css/C9)、[F87（Obsolete）](https://www.w3.org/WAI/WCAG22/Techniques/failures/F87)，检查于 2026-11-11。
> - `var()` 替换后在计算值阶段无效时按 `unset` 处理，不恢复先前声明；回退参数只在变量为保证无效值（如未定义）时使用：W3C CSS Custom Properties for Cascading Variables Level 1 §3.1，Candidate Recommendation Snapshot（2022-06-16），[CSS Variables](https://www.w3.org/TR/css-variables-1/#invalid-variables)，检查于 2026-11-12。
> - 数字、长度与百分比 `line-height` 的计算与继承：W3C CSS Inline Layout Level 3 §5.1，Working Draft（2024-12-18），[CSS Inline Layout](https://www.w3.org/TR/css-inline-3/)，检查于 2026-11-12。
> - 文本装饰沿盒树传播：W3C CSS Text Decoration Level 3 §2，Candidate Recommendation Draft（2022-05-05），[CSS Text Decoration](https://www.w3.org/TR/css-text-decor-3/#line-decoration)，检查于 2026-11-11。
> - 字体族回退、`font` 简写重置子属性（含 `font-kerning`）：W3C CSS Fonts Level 4 §2.7、§3，Working Draft（2026-11-04），[CSS Fonts](https://www.w3.org/TR/css-fonts-4/)，检查于 2026-11-12。
> - 背景层、背景色与图像的绘制次序、`background` 简写与 `cover`/`contain`：W3C CSS Backgrounds and Borders Level 3 §2.1–2.3、§2.9–2.10，Candidate Recommendation Draft（2024-03-11），[CSS Backgrounds and Borders](https://www.w3.org/TR/css-backgrounds-3/)，检查于 2026-11-12。
> - 状态信息不能只用颜色：W3C WCAG 2.2 Success Criterion 1.4.1，Recommendation（2024-12-12），[Use of Color](https://www.w3.org/TR/WCAG22/#use-of-color)，检查于 2026-11-11。
> - 内联关键 CSS 的适用情况与 HTML 体积、缓存权衡：web.dev，[Optimize resource loading — Inline critical CSS](https://web.dev/learn/performance/optimize-resource-loading/)，2023-11-01 更新，检查于 2026-11-11。
## 12. 盒子的尺寸怎样计算，块和浮动怎样在流里排开？

筛选面板的父级有 `360px` 宽，[层叠之后](#11.%20%E5%A4%9A%E6%9D%A1%20CSS%20%E5%A3%B0%E6%98%8E%E5%86%B2%E7%AA%81%E6%97%B6%E8%B0%81%E8%B5%A2%EF%BC%8C%E6%B2%A1%E6%9C%89%E5%A3%B0%E6%98%8E%E6%97%B6%E5%80%BC%E5%8F%88%E4%BB%8E%E5%93%AA%E6%9D%A5%EF%BC%9F)，面板也拿到了 `width: 360px`。加内边距、边框和外边距后，它为什么反而超出了父级？先算清它实际占多宽，再看不用指定宽度时，normal flow (普通流) 怎样把块、浮动旁的文字和相邻外边距排开。本章从报表页取几个布局片段独立演算，标有 Chromium 的数值是实测。

### width 量的是哪一层盒

一个盒子可以从内往外量四次。content box (内容盒) 只量内容，padding box (内边距盒) 再计入 padding，border box (边框盒) 加上边框，margin box (外边距盒) 还计入透明的外边距。要知道背景和边框画到哪里，量边框盒。要知道在计算间距时要留出多宽，还得看外边距盒。

给 `width` 或 `height` 写固定值时，`box-sizing` 决定这个值量的是哪一层：

- `content-box`（默认）：声明值就是内容盒，padding 和 border 再往外加。
- `border-box`：声明值是边框盒，内容盒等于声明值减去两侧 padding 和 border。

两种取值都不含 margin。`min-width`、`max-width` 和 `flex-basis` 这类尺寸属性的固定值，也按 `box-sizing` 量到同一层。

#### 用筛选面板逐层演算

父级的内容区宽 `360px`。面板左右各有 `16px` padding、`1px` border 和 `12px` margin。以父级内容区左边缘为 `x=0`，从左往右排，先经过左 margin，所以面板的边框盒从 `x=12px` 开始。

三种写法各放一个面板在独立父级里。这里临时用 `inline-block`，让固定宽度和两个 margin 都按给定数值生效。下一节再把面板放回普通的块布局。

~~~css
.track { width: 360px; white-space: nowrap; }
.panel {
  display: inline-block;
  width: 360px;
  margin-inline: 12px;
  padding-inline: 16px;
  border: 1px solid;
}
.panel.border-box { box-sizing: border-box; }
.panel.border-box.fit { width: 336px; }
~~~

图中三行依次对应 `panel`、`panel border-box` 和 `panel border-box fit`。从右侧虚线（父级内容区右缘）分别量到面板边框盒与外边距盒的右缘，就能看出画出来的部分和留出来的空间各超出多少。

![固定宽度子项的content-box、border-box与父级边界尺寸](../../frontend/html-css/resources/box-model-and-bfc-width-comparison.svg)

从里往外加：padding box = 内容 + 两侧 padding，border box 再加两侧 border，margin box 最后加两侧 margin。

| 声明 | 内容盒 | padding box | border box | margin box | 边框盒右缘 |
|---|---:|---:|---:|---:|---:|
| `content-box; width:360px` | `360px` | `392px` | `394px` | `418px` | `406px`，越界 `46px` |
| `border-box; width:360px` | `326px` | `358px` | `360px` | `384px` | `372px`，越界 `12px` |
| `border-box; width:336px` | `302px` | `334px` | `336px` | `360px` | `348px`，在界内 |

第一行：`360 + 16 × 2 = 392`，`392 + 2 = 394`，`394 + 24 = 418`；边框盒右缘在 `12 + 394 = 406px`，margin box 右缘在 `418px`，越界 `58px`。第二行：内容盒 `360 − 32 − 2 = 326px`，边框盒恰好是声明的 `360px`，但它从 `x=12` 开始，右缘仍越界 `12px`，margin box 越界 `24px`。第三行把 margin 也算进去：父级宽度减两侧 margin，`360 − 24 = 336px`，就是能放下的最大 border-box 宽度。

内容盒不会变成负数。border-box 声明宽 `20px`，而两侧 padding 与 border 合计 `34px` 时，内容宽度取下限 `0px`，边框盒仍长到 `34px`；加上两侧 `12px` margin，margin box 是 `58px`。

常见的重置让所有元素和伪元素都用 border-box，使组件声明的宽度就是可见边框的宽度：

~~~css
*, *::before, *::after {
  box-sizing: border-box;
}
~~~

`padding` 和 `margin` 的一至四值简写按上、右、下、左分配：一值设四边；两值为上下、左右；三值为上、左右、下；四值按顺时针。

### 不写 width 时，块盒怎样放满父级

普通流里，上下相邻的块先各自用可用宽度算出尺寸。在本例里，面板的 containing block (包含块) 就是父级的内容区。对这种内容由自身子元素组成的块，浏览器在确定使用值时满足下式。等式里的 `width` 量内容部分，`box-sizing` 决定 CSS 声明该怎样换算到这一项。

```text
margin-left + border-left + padding-left + width
  + padding-right + border-right + margin-right = 包含块宽度
```

`width: auto` 时，浏览器取让等式成立的宽度。把筛选面板改成 `display: block` 并删掉 `width`，内容宽度就是 `360 − 12 × 2 − 1 × 2 − 16 × 2 = 302px`，边框盒 `336px`，margin box 恰好 `360px`，和上表第三行相同，却不需要手算。所以想让块“放满父级”，保持 `width: auto` 就够了。写 `width: 100%` 反而要小心：在 `content-box` 下它把内容盒设成 `360px`，再加 padding 和 border 就越界。

如果 `width` 和两侧 margin 都写死，再加上内边距和边框后等式不成立，就叫 over-constrained (过约束)。包含块从左到右书写时，浏览器重算右 margin 的使用值。面板若按默认 `content-box` 写 `width: 360px`，边框盒仍是 `394px`，右 margin 变成 `360 − 12 − 394 = −46px`。等式平衡了，边框右缘仍在 `406px`。这正是上节用 `inline-block` 隔开的影响。

普通 `span` 属于 non-replaced inline box (非替换行内盒)，它随文字排版，`width` 不生效。`img` 的内容来自外部图像，可以给它指定宽度。给 `span` 设置 `inline-block` 后，它作为一个整体排在行内，外面可以用 `width` 和 `height` 设这个整体的尺寸。

### 用边框画一个小三角

想在排序按钮的文字旁画一个小箭头，可以借用边框占据的空间。把内容宽高和 padding 设为零，四条等宽的实线边框就会向中心收尖。图的左半画出四条边，右半给其余三边设透明，只留下尖端朝右的左边框。

![零尺寸盒子的四条边框收尖到中心，只显示左边框时形成向右三角](../../frontend/html-css/resources/box-model-border-triangle.svg)

~~~css
.caret-right {
  display: inline-block;
  width: 0;
  height: 0;
  padding: 0;
  border: 10px solid transparent;
  border-left-color: currentColor;
  border-radius: 0;
}
~~~

用在空 `span` 上时，`inline-block` 让宽高声明生效，`currentColor` 沿用文字颜色。透明边框仍然占位，横、纵方向各加两条 `10px` 边框，得到 `20 × 20px` 的边框盒。

需要三角随盒子尺寸缩放时，可以用 `clip-path` 裁切背景。下例用 `aspect-ratio: 1` 得到正方形，从其左上角出发、沿 y 轴向下量，取左上、右上和底边中点三个百分比坐标，画出一个朝下的三角。

~~~css
.caret-down {
  display: inline-block;
  width: 1rem;
  aspect-ratio: 1;
  background: currentColor;
  clip-path: polygon(0 0, 100% 0, 50% 100%);
}
~~~

报表页的“最近优先”“最早优先”两个排序按钮如果在文字旁加这样的三角，三角只是装饰，可以对辅助技术隐藏。当前按哪种顺序排，仍由按钮文字和 `aria-pressed` 表达，不能只靠三角朝向。

### 父级为什么包不住浮动的徽标

另一张摘要卡希望文字先贴着“异常”徽标排，超过徽标的底边后可以用回整行宽。左右分成两列会让文字一直留在右列。float (浮动) 可以让文字沿着徽标绕排。徽标脱离普通流，但会挤窄旁边的 line box (行框)，也就是每一行文字实际可用的那条区域。普通块的自动高度按流中的内容算，只有绕排让文字多出几行时，它才会间接变高。

这次用一张 `360px` 宽的卡片演算。`3rem` 按根字号 `16px` 算，徽标宽高各 `48px`，右 margin `8px`，文字行高 `20px`。

~~~html
<div class="summary">
  <span class="badge">异常</span>
  <p>12 条记录等待复核</p>
</div>
~~~

~~~css
html { font-size: 16px; }
.summary { width: 360px; background: #f3f6fa; }
.summary.flow-root { display: flow-root; }
.badge {
  float: left;
  inline-size: 3rem;
  block-size: 3rem;
  margin-right: 8px;
}
.summary p { margin: 0; line-height: 20px; }
~~~

徽标是 `48 × 48px`，加上右 margin 共占 `56px`，所以文字旁的行框宽 `360 − 48 − 8 = 304px`。段落的块盒本身仍是 `360px` 宽，只是行框被浮动挤窄。文字宽度随字体变化，在 macOS 上用 Chromium 158.0.8127.108 的默认字体实测约 `132px`，一行就放得下。普通块卡片的自动高度是这一行的 `20px`，徽标在卡片背景下方露出 `48 − 20 = 28px`。

要把徽标也留在卡片的背景里，可以给卡片加 `display: flow-root`，为里面建立一个 block formatting context (BFC，块格式化上下文)。它是一组一起计算浮动和块布局的盒子，卡片是这组布局的根，自己仍参加外层布局。BFC 根高为 `auto` 时会计入同组浮动的底部外边距边缘。图中行框仍绕排，变的是卡片背景的下边缘，从第 `20px` 延伸到 `48px`。固定高度或最大高度仍会约束它。新边界也会影响下一节的外部浮动和后面的父子 margin 折叠。

![普通块的自动高度不直接计入内部 float 的边缘；flow-root 根按本 BFC 浮动的底部 margin edge 扩展](../../frontend/html-css/resources/bfc-internal-float.svg)

旧代码常用 clearfix。它用伪元素在卡片末尾生成一个流内辅助盒，再让这个盒排在徽标下方。

~~~css
.summary.clearfix::after {
  content: "";
  display: table;
  clear: both;
}
~~~

`clear: both` 把辅助盒放到前面浮动的下方。这次卡片计入的是辅助盒的位置，背景也能延伸到浮动底部。仅维护包住浮动的旧布局时可以保留它。若还需要让卡片形成新的布局边界，用 `flow-root`。

### BFC 根怎样避开旁边的浮动

上节改变的是卡片会不会包住自己的浮动。现在把浮动放到另一张提示卡旁边，观察两者会不会重叠。普通块的背景可以伸到浮动下方，只让行框绕排。提示卡若自己建立 BFC，且与外部浮动同属一个外层 BFC，它的边框盒就要避开浮动的 margin box。放不下时，可以变窄或落到浮动下方。

外层容器宽 `360px`，先放一个 `120 × 80px` 的左浮动，再放一个自身建立 BFC 的提示卡。浮动和提示卡都没有 margin、padding 或 border；有的话，避让比较的仍是浮动的 margin box 和根的 border box。

~~~css
.outer { display: flow-root; inline-size: 360px; }
.external-float { float: left; inline-size: 120px; block-size: 80px; }
.note { display: flow-root; block-size: 32px; } /* 自动宽度 */
.note.fixed { inline-size: 300px; }             /* 固定宽度 */
~~~

图中两幅都从 `360px` 宽的外框出发，蓝色是浮动，绿色是提示卡。改变的是提示卡的宽度设置。

![相同外层 BFC 中的 float 与内层 BFC 根：自动宽度并排，固定宽300px的测量结果移到下方](../../frontend/html-css/resources/bfc-external-float.svg)

> [!example] Chromium 149.0.7827.55 实测
> 自动宽度的提示卡从 `x=120px` 开始，占满剩余的 `360 − 120 = 240px`；固定为 `220px` 时仍能并排，右边余 `20px`；固定为 `300px` 时放不进 `240px`，提示卡移到浮动下方 `y=80px` 处。规范只要求两者不重叠，并没有为所有空间条件规定唯一的处理方式，所以这些落点是该浏览器在这组数值下的结果。

### 相邻 margin 什么时候折叠

两张状态卡上下挨着，分别设了 `24px` 和 `16px` 的外边距，实测间隔却只有 `24px`。在同一个 BFC 中，普通流相接的垂直 margin 可以合成一段，叫 margin collapsing (外边距折叠)。先找出哪两条 margin 真正相接，再计算合成值。

#### 兄弟块之间

前一个块的下 margin 和紧随其后的兄弟块的上 margin 会折叠。两者之间隔着行框、padding、border 或 clearance (`clear` 为避开浮动而插入的间隔) 时不折叠；每个兄弟自己的 padding 和 border 在自己的 margin 以内，隔不开这两条朝外的 margin。

合并规则：

- 两个正值取较大者：状态卡 A 的下 margin `24px` 与卡 B 的上 margin `16px` 合成 `24px`，不是 `40px`。
- 一正一负，用最大正值加上最负值：`24px + (−16px) = 8px`。
- 两个负值取更负者：`−24px` 与 `−16px` 合成 `−24px`。

~~~css
.report-card { block-size: 20px; margin-block-end: 24px; }
.report-card + .report-card { margin-block-start: 16px; }
~~~

图的斜线只标合并后的实际距离。左边是 CSS 片段中的两个正值。右边只把 B 的上 margin 改成 `−16px`，所以斜线区缩短到 `8px`。

![同一 BFC 内兄弟块级盒的24px与16px正 margin 合并，以及24px与负16px合并](../../frontend/html-css/resources/bfc-sibling-margins.svg)

#### 父级和第一个子块之间

父子也可能共用同一段间隔。如果给筛选面板第一行加了上 margin，想让它与面板背景的上边缘留出距离，先看这条 margin 最后留在面板的内侧还是外侧。这里把 `.panel` 单独复位成普通块。它上边没有 border 或 padding，两条 margin 之间没有行框，首个子块 `.first-row` 也没有 clearance。于是父的 `24px` 和子的 `16px` 折叠到父盒外面，子盒紧贴父盒顶部，父级的自动高度就是子盒的 `20px`。

~~~css
.sheet { display: flow-root; inline-size: 200px; }
.panel { margin-block-start: 24px; }
.panel > .first-row {
  inline-size: 150px;
  block-size: 20px;
  margin-block-start: 16px;
}
.panel.flow-root { display: flow-root; }
~~~

把父级改成 `display: flow-root` 后，BFC 边界挡住了跨边界的折叠：父级外侧仍是 `24px`，子块的 `16px` 留在父盒内部，父级自动高度变成 `16 + 20 = 36px`。

![普通块父级的首个子 margin 向外折叠；flow-root 将16px子 margin 留在父盒内](../../frontend/html-css/resources/bfc-parent-child-margins.svg)

BFC 阻止的只是盒内外跨边界的折叠。BFC 根自己的 margin 仍按外层规则与兄弟折叠。

### 哪些声明会建立 BFC，各带什么副作用

前面的例子都用 `flow-root`。不少声明会顺带建立 BFC 或别的独立格式化上下文，选用时要看清附带效果：

- `display: flow-root`：专门用来建立 BFC，不裁切内容，也不创建滚动容器。只想包住浮动或隔开 margin 时选它。
- 浮动、绝对定位、`inline-block`、表格单元格和表格标题：也为内容建立格式化上下文，但它们自身还带着浮动、定位、行内排版或表格布局的行为。
- Flex 和 Grid 容器：建立各自的格式化上下文，不是 BFC。相邻项目的 margin 不折叠，项目上写 `float` 也不会让它按浮动盒排布。
- 块盒的 `overflow` 计算值为 `hidden`、`auto` 或 `scroll` 时，建立独立格式化上下文，也建立 scroll container (滚动容器)。`hidden` 裁切溢出内容，包括被裁切边界挡住的焦点轮廓，脚本仍能滚动。会显示独立滚动条的平台上，`auto` 在实际溢出时出现滚动条，`scroll` 则会一直提供滚动界面。变成滚动容器后，sticky 的参照和项目自动最小尺寸也可能变化，见下方两节链接。
- `overflow: clip`：裁切溢出，但本身不建立格式化上下文，也不成为滚动容器。另一轴设成 `visible`、`clip` 以外的值时，计算值里的 `clip` 可能变成 `hidden`，这时要按计算值判断。

滚动容器对 sticky 的影响见[定位元素参照谁](#sticky%20%E4%B8%BA%E4%BB%80%E4%B9%88%E6%B2%A1%E6%9C%89%E8%B4%B4%E4%BD%8F)，对自动最小尺寸的影响见[Flex 和 Grid 怎样分空间](#%E8%87%AA%E5%8A%A8%E6%9C%80%E5%B0%8F%E5%B0%BA%E5%AF%B8%E8%AE%A9%E9%A1%B9%E7%9B%AE%E6%8B%92%E7%BB%9D%E6%94%B6%E7%BC%A9)。

### 下一步：一行里的空间怎样分给多个项目

到这里，给定一组声明，可以算出每个块的边框盒宽度、它在父级里占多少空间，以及浮动和 margin 让它落在哪里。脚本要读这些结果时，各几何 API 量哪一层见[读几何值为什么会卡住脚本](#5.%20DOM%20%E6%94%B9%E5%8A%A8%E5%90%8E%E6%B5%8F%E8%A7%88%E5%99%A8%E9%87%8D%E5%81%9A%E4%BA%86%E4%BB%80%E4%B9%88%EF%BC%8C%E8%AF%BB%E5%87%A0%E4%BD%95%E5%80%BC%E4%B8%BA%E4%BB%80%E4%B9%88%E4%BC%9A%E5%8D%A1%E4%BD%8F%E8%84%9A%E6%9C%AC%EF%BC%9F)：例如 `offsetWidth` 读的是边框盒宽度（含占布局空间的滚动条），不含 margin，也不计 transform。

筛选面板可以用 `width: auto` 占满一整行。工具栏里的链接、报表名和导出按钮却要共享同一行，摘要卡还要跨行对齐成列。固定间距扣完后，余量该给谁？见下一章[Flex 和 Grid 怎样把空间分给每个项目](#13.%20Flex%20%E5%92%8C%20Grid%20%E6%80%8E%E6%A0%B7%E6%8A%8A%E7%A9%BA%E9%97%B4%E5%88%86%E7%BB%99%E6%AF%8F%E4%B8%AA%E9%A1%B9%E7%9B%AE%EF%BC%9F)。

> [!info]- 来源
> - **四层盒与 margin/padding 简写**（“width 量的是哪一层盒”）：CSS Box Model Module Level 3，W3C Recommendation 2024-04-11，§2.1、§3.2、§4.2，<https://www.w3.org/TR/css-box-3/#boxes-edges>。margin 在 border 外且背景透明；简写按一至四值分配边缘。访问于 2026-11-12。
> - **`box-sizing` 与内容尺寸下限为零**（“width 量的是哪一层盒”）：CSS Box Sizing Module Level 3，W3C Working Draft 2026-09-04，§3.3，<https://www.w3.org/TR/css-sizing-3/#box-sizing>。`border-box` 不含 margin，内容尺寸的负值取零。访问于 2026-11-12。
> - **块盒宽度等式与过约束**（“不写 width 时，块盒怎样放满父级”）：CSS 2.2，W3C First Public Working Draft 2016-04-12，§10.3.3，<https://www.w3.org/TR/CSS22/visudet.html#blockwidth>。该文档是历史草案。
> - **非替换行内盒不认 width、inline-block 的宽度**（同上节）：CSS 2.2，§10.3.1、§10.3.9，<https://www.w3.org/TR/CSS22/visudet.html#inlineblock-width>。访问于 2026-11-12。
> - **边框三角与 `clip-path`**（“用边框画一个小三角”）：边框三角在 Chromium 149 实际渲染；CSS Backgrounds Level 3 §4.4 并未规定角部颜色切换的精确路径，<https://www.w3.org/TR/css-backgrounds-3/#corner-transitions>。透明边框见 CSS 2.2 §8.5，<https://www.w3.org/TR/CSS22/box.html#border-properties>；形状裁切见 CSS Masking Module Level 1，W3C Candidate Recommendation Draft 2021-08-05，§5.1，<https://www.w3.org/TR/css-masking-1/#the-clip-path>。访问于 2026-11-12。
> - **BFC 定义、flow-root、Flex/Grid 各自的格式化上下文**（“父级为什么包不住浮动的徽标”“哪些声明会建立 BFC”）：CSS Display Module Level 3，W3C Candidate Recommendation Draft 2026-06-05，§2.2、附录 A，<https://www.w3.org/TR/css-display-3/>。
> - **浮动、避让与 clearance**（“父级为什么包不住浮动的徽标”“BFC 根怎样避开旁边的浮动”）：CSS 2.2，§9.4.1、§9.5、§9.5.2，<https://www.w3.org/TR/CSS22/visuren.html#block-formatting>、<https://www.w3.org/TR/CSS22/visuren.html#floats>、<https://www.w3.org/TR/CSS22/visuren.html#flow-control>。§9.5 的避让对象限定为同一外层 BFC 中浮动的 margin box；clearance 不检查其他 BFC 中的浮动。外部浮动避让的落点数值是 Chromium 149.0.7827.55 实测。
> - **BFC 根的自动高度**（“父级为什么包不住浮动的徽标”）：CSS 2.2，§10.6.7，<https://www.w3.org/TR/CSS22/visudet.html#root-height>。只计入参与该 BFC 的浮动后代；其他 BFC、绝对定位后代与嵌套在其他浮动里的浮动不计入。
> - **margin 折叠**（“相邻 margin 什么时候折叠”）：CSS 2.2，§8.3.1，<https://www.w3.org/TR/CSS22/box.html#collapsing-margins>。边缘相邻条件、父子折叠条件和正负值合并算法。
> - **overflow、滚动容器与格式化上下文**（“哪些声明会建立 BFC”）：CSS Overflow Module Level 3，W3C Working Draft 2025-10-07，§3.1，<https://www.w3.org/TR/css-overflow-3/#overflow-properties>。可滚动值、`clip` 例外、滚动界面条件与计算值。访问于 2026-11-12。
> - **Flex/Grid 项目的 margin 与 float**（同上节）：CSS Flexbox Level 1 §4.2，<https://www.w3.org/TR/css-flexbox-1/#item-margins>；CSS Grid Level 2 §6.4，<https://www.w3.org/TR/css-grid-2/#item-margins>。
> - **`offsetWidth`**（结尾一节）：CSSOM View Module，W3C Working Draft 2025-09-16，§7，<https://www.w3.org/TR/cssom-view-1/#dom-htmlelement-offsetwidth>。访问于 2026-11-12。
## 13. Flex 和 Grid 怎样把空间分给每个项目？

[上一章](#12.%20%E7%9B%92%E5%AD%90%E7%9A%84%E5%B0%BA%E5%AF%B8%E6%80%8E%E6%A0%B7%E8%AE%A1%E7%AE%97%EF%BC%8C%E5%9D%97%E5%92%8C%E6%B5%AE%E5%8A%A8%E6%80%8E%E6%A0%B7%E5%9C%A8%E6%B5%81%E9%87%8C%E6%8E%92%E5%BC%80%EF%BC%9F)让一个筛选面板占满父级的一行。本章要让几个盒子共享这一行。先学 Flexbox (弹性盒布局) 和 Grid (网格布局) 怎样分配空间，再用它们排报表页的外框、工具栏和摘要卡。外框分给 `<main>` 的空间，会成为后两者计算宽度的起点。例子里的尺寸用于手算，实测值另标浏览器版本。

### 一条轴还是共同的列

只要内容自上往下排，普通流就够了。工具栏若用 `inline-block` 横排，显式宽度容易表达固定区，但剩余空间得另外算给报表名，还要处理源码空白产生的间隙。摘要区若按行各写一个横排，各行又可能得出不同列宽。这两种需求分别需要分配一行内的余量、在多行之间共享列宽。

选型先看项目之间要怎样对齐：

- **Flex** 沿一条 main axis (主轴) 给同一排项目分配空间，适合放链接、报表名和导出按钮的工具栏。换行后每条 flex line (弹性行) 各算各的尺寸，行与行之间没有共用的列宽。
- **Grid** 为整体定义一组行和列，项目按这些行列落进格子。摘要卡要跨行对齐成列，适合 Grid。

外框的“固定侧栏 + 伸缩主栏”两种都能写，可以用同一份输入比较。安排视觉位置前，先把 HTML 按预期的阅读和键盘操作顺序写好，[排序按钮的重排](#%E8%A7%86%E8%A7%89%E9%87%8D%E6%8E%92%E7%9A%84%E4%BB%A3%E4%BB%B7)演示了两种顺序不一致会怎样。

### Flex 怎样在一条主轴上分配空间

`display: flex` 或 `inline-flex` 创建 flex container (弹性容器)。直接子元素只要留在流里，就作为 flex item (弹性项目) 参与分配。直接写在容器里的非空白文本会被包进匿名项目。

分配空间前先找主轴。`flex-direction: row` 沿文字排列的行内轴分配，`column` 沿行与行排列的块轴。cross axis (交叉轴) 和主轴垂直，main size (主尺寸) 与 cross size (交叉尺寸) 分别量两条轴上的大小。图用横向从左往右书写的 `row` 举例，所以主尺寸是宽度，改成 `column` 就改为分配高度。轴的物理方向随书写模式和 `direction` 变化，`row-reverse` / `column-reverse` 可反转主轴起止。

![默认横向书写模式、direction:ltr、flex-direction:row 下 Flexbox 的两轴方向和项目排列；图中标出 main-start、main-end、cross-start、cross-end](../../frontend/html-css/resources/flex-axes.svg)

| 属性 | 负责什么 |
| --- | --- |
| `flex-direction`、`flex-wrap` | 主轴方向；是否允许产生多条弹性行 |
| `flex-basis` | 项目的基础尺寸 |
| `flex-grow` | 有正剩余空间时的增长比例 |
| `flex-shrink` | 空间不足时的收缩权重 |
| `gap` | 项目间距，先从容器可用空间里扣除 |
| `order` | 改变视觉顺序，不改 DOM 顺序 |

对齐属性（`justify-content`、`align-*`）在尺寸确定之后才起作用，放在[对齐与流内居中](#%E5%AF%B9%E9%BD%90%E4%B8%8E%E6%B5%81%E5%86%85%E5%B1%85%E4%B8%AD)一节。

#### 三步算出每个项目的主尺寸

在一条弹性行里，先判断整体要变宽还是变窄，再算每个项目实际拿到多少。两个计算用的起点不同。

1. **取基础尺寸，再应用限制。** 例如用 `content-box` 的项目设 `flex-basis: 200px`，内容的 flex base size (基础尺寸) 就是 `200px`。把基础尺寸限制在项目的最小和最大尺寸之内，这个用于判断全行方向的值叫 hypothetical main size (假设主尺寸)。
2. **决定增长还是收缩。** 把各项目的假设主尺寸、内边距、边框、外边距和项目间的 `gap` 都算进去，与容器的主轴可用尺寸比较（已经包含在项目尺寸里的边框和内边距只算一次）。有余量就增长，装满或超出就走收缩分支。
3. **分差额，再处理限制。** 先固定这一方向上伸缩系数为零或基础尺寸已经超限的项目。其余项目从基础尺寸出发，按 `flex-grow` 比例分余量，或按 `flex-shrink × 项目内容的基础尺寸` 分摊不足。这样收缩系数相同时，大项目承担更多缩减。若分配后超出了最小或最大限制，就按超限情况冻结一部分项目，再把余下的差额分给其余项目。

即使有空间也可以不全用完。例如所有项目的 `flex-grow` 合计只有 `0.5`，又都没有触及尺寸限制，它们合计只分走一半的余量。

用两个空盒单独看一次收缩。容器内宽 `256px`，`gap` 已占 `16px`，所以两项可用 `240px`。基础尺寸分别为 `200px` 和 `100px`，收缩系数都是 1，第一项最窄 `180px`。从图的①读到④，注意每轮的 `16px` 间距都保留，竖虚线标出容器右缘。

![flex 收缩分配四步：基础尺寸 200+16+100 超出 60px；按 2:1 暂定 160 和 80；第一项低于 min 180 被冻结；第二项分得剩余 60px，合计 256px](../../frontend/html-css/resources/flex-shrink-freeze.svg)

两个基础尺寸都满足自己的下限，假设主尺寸相加是 `300px`，比可用宽度多 `60px`。按 `200 : 100 = 2 : 1` 分摊，先试 `200 − 40 = 160px` 和 `100 − 20 = 80px`。第一项需要从 `160px` 调回 `180px`，这轮只有它触及下限。固定它后，第二项从基础尺寸重新参与分配，只能拿到 `240 − 180 = 60px`。Chromium 探针测得的最终宽度也是 `180px` 和 `60px`。

若有的项目低于下限，有的超过上限，同一轮要先将它们调回界内。把每个项目的“修正后尺寸减暂定尺寸”相加，合计为正就冻结被下限拉大的项目，合计为负就冻结被上限压小的项目，合计为零则全部冻结。这样仍有上下限冲突时，可以接着调整尚未冻结的项目。

~~~html
<div class="shrink-demo">
  <div class="first"></div>
  <div class="second"></div>
</div>
~~~

~~~css
.shrink-demo { display: flex; inline-size: 256px; gap: 16px; }
.first { flex: 0 1 200px; min-inline-size: 180px; }
.second { flex: 0 1 100px; min-inline-size: 0; }
~~~

#### flex 简写各代表什么

示例的 `flex: 0 1 200px` 一次写好 `flex-grow flex-shrink flex-basis`，依次表示不增长、按系数 1 收缩、从 `200px` 起算。`flex-basis: auto` 则先看项目是否写了明确的主轴尺寸，未指定时按内容定基础尺寸。

| 写法 | 等价于 | 含义 |
| --- | --- | --- |
| `flex: 1 1 0` | 同左 | 用零作基础尺寸参与空间分配，仍受最小尺寸约束。本章的主栏和报表名都用它 |
| `flex: 1` | 规范中为 `1 1 0` | 单值正数表示零基准；浏览器的计算值可能是 `0%`，见下方实例 |
| `flex: auto` | `1 1 auto` | 按 `auto` 取基础尺寸，允许增长和收缩 |
| `flex: none` | `0 0 auto` | 按基础尺寸排布，不增长也不收缩 |
| `flex: initial` | `0 1 auto` | 有剩余时不增长，空间不足时可收缩到最小尺寸 |

能缩到多小还要看项目的自动最小尺寸，见[自动最小尺寸让项目拒绝收缩](#%E8%87%AA%E5%8A%A8%E6%9C%80%E5%B0%8F%E5%B0%BA%E5%AF%B8%E8%AE%A9%E9%A1%B9%E7%9B%AE%E6%8B%92%E7%BB%9D%E6%94%B6%E7%BC%A9)。

> [!info] 实例：Chromium 157 中 `flex: 1` 与 `flex: 1 1 0` 的差异
> 本机 headless Chrome `157.0.8103.51` 的 `getComputedStyle()` 把 `flex: 1` 的基础尺寸报告为 `0%`，把 `flex: 1 1 0` 报告为 `0px`。在自动高度的列容器里，容器高度要靠子项算，子项的百分比却要先知道容器高度，无法直接求出。此时百分比基础尺寸按内容处理。两个项目的内容高 `40px` 和 `20px`，都设了 `min-height: 0; overflow: hidden`。用 `flex: 1` 时基础尺寸按内容取 `40px` 和 `20px`，容器高 `60px`。用 `flex: 1 1 0px` 时零这个基准已知，两项和容器都是 `0px`。需要确定的零基准时可写三值形式。

### Grid 轨道怎样定尺寸

`display: grid` 或 `inline-grid` 让容器按行和列排布子项，一行或一列叫一条 track (轨道)。Grid 先解决每条轨道有多宽或多高，再把这部分空间交给格子里的项目。用 `grid-template-columns` / `grid-template-rows` 可显式定义轨道，放置项目超出已有网格时也会生成隐式轨道。轨道尺寸可以这样指定。

- 固定长度，如 `14rem`：适合不变的导航。
- `fr`：按比例分配剩余空间，但每条轨道仍要满足自己的最小和最大尺寸。
- 由内容决定。以列宽为例，`min-content` (最小内容尺寸) 是用尽可换行位置后还需要的宽度，比如未允许长词断行时，要容下最长的词。`max-content` (最大内容尺寸) 是不主动换行时所需的宽度。`auto` 和 `fit-content()` 会参考内容尺寸和可用空间，结果还受显式约束影响。
- `minmax(最小, 最大)`：分别给轨道定下限和上限。

关键的一条：单独写的 `1fr` 等价于 `minmax(auto, 1fr)`，下限是 `auto`，不是零。下一节的问题就从这里来。

### 自动最小尺寸让项目拒绝收缩

外框宽 `1120px`，固定侧栏 `224px`、间距 `16px`，看起来主栏能用 `880px`。可是如果主栏里有一段 `920px` 宽又无法断行的内容，`1fr` 主栏可能被撑到 `920px`。分配算法能算出应得的空间，项目的自动最小尺寸还会限制它能不能接受这个结果。

Flex 和 Grid 项目的 `min-width`、`min-height` 默认是 `auto`。在下面的条件成立时，`auto` 会给项目设定与内容有关的下限。

| 项目 | 自动最小尺寸取内容下限的条件 | 否则 |
| --- | --- | --- |
| Flex 项目（主轴方向） | 项目的 `overflow` 计算值不可滚动 | `0` |
| Grid 项目（按轴检查） | 项目的 `overflow` 计算值不可滚动，且至少跨过一条下限为 `auto` 的轨道。跨多条时，它们都不能是弹性轨道 | `0` |

本例的主栏是普通容器，没有指定宽度或宽高比，取内容下限时就是里面这段 `920px` 的不可断内容。排查其他项目时，显式尺寸和宽高比也可能参与计算。

这里看项目自己的 `overflow` 计算值。`hidden`、`auto`、`scroll` 属于可滚动值，表里的内容下限条件就不成立。`clip` 虽然也裁切，计算值还是不可滚动，因此单靠它解除不了下限。各种值怎样创建和裁切滚动区见[哪些声明会建立 BFC](#%E5%93%AA%E4%BA%9B%E5%A3%B0%E6%98%8E%E4%BC%9A%E5%BB%BA%E7%AB%8B%20BFC%EF%BC%8C%E5%90%84%E5%B8%A6%E4%BB%80%E4%B9%88%E5%89%AF%E4%BD%9C%E7%94%A8)。

直接给项目写 `min-inline-size: 0`，Flex 和 Grid 都可以把项目缩窄。对本例只占一列的 Grid 主栏，还可以把那条轨道改为 `minmax(0, 1fr)`，让它失去触发项目内容下限的 `auto`。两种写法都只解决盒子可以变窄，盒内的长内容怎么处理仍要决定。

#### 外框：1fr 主栏被长内容撑开

用同一个外框比较两种写法。侧栏宽 `14rem`，按 `16px` 根字号算就是 `224px`。为稳定地重现长链接撑宽的现象，用一个固定 `920px` 宽的行内块代替文本。`overflow: hidden` 写在链接这一行上，`<main>` 本身于是仍会按上面的表判断自动最小尺寸。

~~~html
<div class="report-layout">
  <nav aria-label="Reports">…</nav>
  <main>
    <h1 id="summary">Recent reports</h1>
    <p class="report-url">
      <span class="synthetic-token">Long report URL</span>
    </p>
  </main>
</div>
~~~

~~~css
.report-layout {
  display: grid;
  inline-size: 1120px;
  grid-template-columns: 14rem minmax(0, 1fr);
  gap: 16px;
}
.report-url {
  display: block;
  overflow: hidden;
  white-space: nowrap;
}
.synthetic-token { display: inline-block; inline-size: 920px; }
~~~

> [!example] 主栏轨道宽度
> 没有内容下限时，主栏应得 `1120 − 224 − 16 = 880px`。
>
> 写成 `14rem 1fr` 时，`1fr` 的下限是 `auto`，主栏 `<main>` 这个 grid item (网格项目) 的自动最小尺寸取内容下限 `920px`，轨道被撑到 `920px`。两轨加间距 `224 + 16 + 920 = 1160px`，超出外框 `40px`。
>
> 写成 `14rem minmax(0, 1fr)` 时，轨道下限为零，主栏回到 `880px`。`920px` 的行内块在 `.report-url` 里被裁掉 `40px`。
>
> headless Chrome `157.0.8103.51` 实测：`1fr` 时主轨道 `920px`，`minmax(0, 1fr)` 时 `880px`。

这里把占位内容裁掉，方便直接比较轨道宽度。真实链接需要完整显示时，可以用 `overflow-wrap: anywhere` 允许长词换行。若撑宽的是表格，用前面已经给表格加过的[局部横向滚动区](#%E7%AA%84%E5%B1%8F%E4%B8%8A%E8%AE%A9%E8%A1%A8%E6%A0%BC%E8%87%AA%E5%B7%B1%E6%A8%AA%E5%90%91%E6%BB%9A%E5%8A%A8)保留列和表头。

同一外框用 Flex 写，沿用 `1120px`、`16px` 间距和 `14rem` 侧栏：

~~~css
.report-layout { display: flex; inline-size: 1120px; gap: 16px; }
.report-layout > nav { flex: 0 0 14rem; }
.report-layout > main { flex: 1 1 0; min-inline-size: 0; }
~~~

主栏有 `min-inline-size: 0` 时，零基础可以直接分到 `880px` 的余量。省略它则会触发 `920px` 的内容下限。留在这一层的 Grid 和 Flex 都能给主栏腾出 `880px`，后面的工具栏和摘要区就以这个宽度为宽屏输入。

#### 工具栏：报表名增长后截断

工具栏希望两个导航链接和导出按钮都留在同一行，只有当前报表名可使用剩余空间。两个链接固定 `64px`，按钮固定 `43px`，间距 `16px`。先在宽 `360px` 的窄版工具栏演算，再放回刚算出的 `880px` 主栏。

~~~html
<nav class="report-toolbar" aria-label="Report actions">
  <a class="fixed-link" href="/reports">Reports</a>
  <a class="fixed-link" href="/reports/monthly">Monthly</a>
  <span class="current-report">Report 42: April–May orders and reconciliation</span>
  <button type="button">Export</button>
</nav>
~~~

~~~css
.report-toolbar {
  display: flex;
  align-items: center;
  gap: 16px;
  inline-size: 360px;
  font-size: 16px;
}
.report-toolbar > * { box-sizing: border-box; }
.fixed-link { flex: 0 0 64px; white-space: nowrap; }
.current-report {
  flex: 1 1 0;
  overflow: hidden;
  white-space: nowrap;
  text-overflow: ellipsis;
}
.report-toolbar > button { flex: 0 0 43px; padding: 0; }
~~~

四个项目之间有三个间距，固定部分共占 `64 + 64 + 43 + 3 × 16 = 219px`。窄版还剩 `360 − 219 = 141px`，报表名从零基础增长到 `141px`，文字在盒内显示省略号。放回 `880px` 主栏时，去掉例子里写死的 `inline-size`，工具栏就用主栏宽度，报表名得到 `880 − 219 = 661px`，足以完整显示这行示例文字。

上面 `overflow: hidden` 就写在直接参与分配的报表名上，它同时让项目的自动最小尺寸为零。有了 `141px` 的盒子，超出的文字才有地方被裁切。

如果要把报表名做成链接，再包进 `.report-name`，参与分配的项目就变成 `.report-name`。下面只保留它和导出按钮来隔离这个变化。内层链接的 `overflow: hidden` 不会解除外层项目的下限，所以外层要设置 `min-inline-size: 0`。

~~~html
<div class="toolbar">
  <div class="report-name">
    <a href="/reports/42">Report 42: April–May orders and reconciliation</a>
  </div>
  <button type="button">Export</button>
</div>
~~~

~~~css
.toolbar { display: flex; inline-size: 360px; gap: 16px; }
.toolbar > .report-name {
  flex: 1 1 0;
  min-inline-size: 0;
}
.toolbar > .report-name > a {
  display: block;
  overflow: hidden;
  white-space: nowrap;
  text-overflow: ellipsis;
}
~~~

省略号只隐藏视觉部分，文本仍在 DOM 中。报表名若要可点击，就用真实链接并保留完整的可访问名称，不要用截断后的字符串替换完整标题；还要确认裁切容器没有裁掉键盘焦点指示。单行省略的三个前提和多行裁切见[文字放不下时](#%E6%96%87%E5%AD%97%E6%94%BE%E4%B8%8D%E4%B8%8B%E6%97%B6%E6%80%8E%E6%A0%B7%E7%9C%81%E7%95%A5%E5%92%8C%E8%A3%81%E5%88%87)。

### auto-fit 与 auto-fill 按宽度决定列数

容器宽度已知、各列位置有明确设计时，可以显式写三列，空间不足时再通过媒体或容器查询改成两列。若同一摘要区随时可能被放进窄面板，继续维护每个列数的断点，就要反复把列宽和间距换算成阈值。Grid 自动重复轨道使用同样的列宽和间距，把这一步计算交给布局算法。确实要保留空列时可继续声明固定轨道，或用下文的 `auto-fill`：

~~~css
.cards {
  display: grid;
  grid-template-columns:
    repeat(auto-fit, minmax(min(100%, 15rem), 1fr));
  gap: 1rem;
}
~~~

~~~html
<section class="cards" aria-label="Monthly report summary">
  <article><h2>Total orders</h2><p>Compare May and April.</p></article>
  <article><h2>On-time delivery</h2><p>View delivery by region.</p></article>
  <article><h2>Needs review</h2><p>See which orders need another check.</p></article>
</section>
~~~

Grid 先按 `min(100%, 15rem)` 给列定下限，再数这样的列和 `gap` 能放几组。容器比 `15rem` 窄时，下限退到容器宽度。卡片是 `.cards` 的直接子项，按顺序放进格子。`auto-fit` 和 `auto-fill` 算出的重复次数相同，剩余空间由仍占位的 `1fr` 轨道平分。

> [!example] 880px 主栏里的列数
> 根字号 `16px`，轨道下限 `15rem = 240px`，间距 `16px`。
>
> 3 列需要 `3 × 240 + 2 × 16 = 752px`，放得下；4 列需要 `4 × 240 + 3 × 16 = 1008px`，第四张卡片要换行。下图对照空轨道是否还占着宽度和间距，以及主栏窄到 `220px` 时怎样排。
>
> ![880px 主栏中，auto-fill 保留空轨道，auto-fit 折叠空轨道及相邻间距；窄容器只放一列](../../frontend/html-css/resources/grid-auto-repeat-track-widths.svg)
>
> headless Chrome `157.0.8103.51` 实测：三张各约 `282.66px`，两张各 `432px`，`220px` 容器中轨道 `220px`。

轨道宽度和卡片自身的尺寸约束是两回事：卡片若写了 `min-inline-size: 300px`，在 `220px` 轨道里仍会撑到 `300px` 并溢出轨道（同一探针实测）。

### 对齐与流内居中

算完项目和轨道的尺寸，接下来才能确定它们在哪里。若工具栏比按钮高，可以选择按钮靠上或居中。若 Grid 的整组轨道比容器还窄，也可以移动整组轨道。先辨认要对齐的是一项、一条行，还是整组轨道，再选属性。

| 属性 | 负责什么 |
| --- | --- |
| `justify-content` | 项目尺寸和自动外边距确定后，沿主轴（Grid 中沿行内轴）分配剩余空间 |
| `align-items`、`align-self` | 项目在所在弹性行或网格区域里沿交叉轴（Grid 中沿块轴）对齐 |
| `align-content` | Flex 中沿交叉轴对齐各条弹性行，只对允许换行的容器生效；Grid 中沿块轴对齐整组行轨道 |
| `justify-items`、`place-items` | Grid 项目在格内沿行内轴对齐；`place-items` 同时设 `align-items` 和 `justify-items` |

> [!example] 允许换行的容器只有一条行也能移动它
> 容器高 `100px`，唯一项目高 `20px`，设 `flex-wrap: wrap`、`align-content: flex-end`、`align-items: flex-start`。这是多行容器，唯一一条弹性行高 `20px`，被推到底部，项目从 `y = 80px` 开始。改成 `flex-wrap: nowrap` 后，它是单行容器，那条行占满 `100px` 高，`align-content` 不生效，项目按 `align-items: flex-start` 从 `y = 0px` 开始。

居中未知尺寸的内容，最简单的办法就是让父容器负责对齐。内容留在普通流里，可以两个方向都居中，也可以只居中一个方向：

~~~css
.center-grid {
  display: grid;
  place-items: center;
}

.center-flex {
  display: flex;
  justify-content: center;
  align-items: center;
}
~~~

Grid 版把项目在格内两个方向对齐；Flex 版分别沿主轴和交叉轴对齐。前提是容器比内容大，否则没有剩余空间可分。需要覆盖整个区域时，让容器从父级布局或轨道取得预期高度，不要给内容写固定尺寸。弹窗这类要脱离普通流的浮层，居中方式不同，见[未知尺寸浮层居中](#%E8%AE%A9%E6%9C%AA%E7%9F%A5%E5%B0%BA%E5%AF%B8%E7%9A%84%E6%B5%AE%E5%B1%82%E5%B1%85%E4%B8%AD)。

### 读懂旧布局手段

维护旧代码时会遇到这些写法，它们各有用途，但不是新布局的首选：

- **float (浮动)：** 本意是让文字绕排。父级怎样包住浮动、margin 怎样折叠，见[盒子和浮动怎样在流里排开](#12.%20%E7%9B%92%E5%AD%90%E7%9A%84%E5%B0%BA%E5%AF%B8%E6%80%8E%E6%A0%B7%E8%AE%A1%E7%AE%97%EF%BC%8C%E5%9D%97%E5%92%8C%E6%B5%AE%E5%8A%A8%E6%80%8E%E6%A0%B7%E5%9C%A8%E6%B5%81%E9%87%8C%E6%8E%92%E5%BC%80%EF%BC%9F)。
- **表格布局：** `display: table-cell` 只借用表格的排版，不产生 HTML 表格的标题、行列语义。
- **inline-block (行内块)：** 源码里的空白会形成项目间隙，基线也会影响对齐。
- **绝对定位：** 适合把按钮锚定到卡片角落，但它脱离普通流，不参与父级尺寸计算，见[定位元素参照谁](#14.%20%E5%AE%9A%E4%BD%8D%E5%85%83%E7%B4%A0%E5%8F%82%E7%85%A7%E8%B0%81%EF%BC%8C%E4%B8%BA%E4%BB%80%E4%B9%88%E5%A4%A7%20z-index%20%E8%BF%98%E4%BC%9A%E8%A2%AB%E7%9B%96%E4%BD%8F%EF%BC%9F)。
- **Bootstrap Grid：** 是框架的类名约定，不等同于 CSS Grid。先确认项目实际用的 Bootstrap 版本，再按对应官方文档选类名和断点。

> [!info]- 归档：Bootstrap 3.4.1 与 4.6 的网格（核对日期 2026-11-12）
> Bootstrap 3.4.1 用十二列系统：`.container` / `.container-fluid`、`.row`、`.col-xs-*` / `.col-sm-*` / `.col-md-*` / `.col-lg-*`，断点为 `<768px`、`≥768px`、`≥992px`、`≥1200px`。它的插件 JavaScript 需要先加载 jQuery，CSS 网格本身不需要。
>
> 归档截图展示的是 Bootstrap 4.6：它有 `.col-` 与 `.col-xl-`，并多了 `576px` 断点，不能用它推断 Bootstrap 3 的类名和断点。[打开归档 Bootstrap 4 网格截图](../../archive/front-end/0-1_Learning_Notes/CSS/grid.png)。
>
> 官方文档把两者都标为结束支持：3.4.1 的维护于 2019-07-24 结束，4.6.2 于 2023-01-01 结束。它们适合维护旧项目，不是新项目的默认选择。

### 下一步：脱离流的盒子参照谁

现在工具栏和摘要卡已经各自分到了空间。要把状态徽标贴在卡片角，或让导出弹窗盖在整个页面上，需要另外选参照来算坐标。工具栏则可以保留原来的占位，滚动时暂时贴顶。下一章区分这些要求，[定位元素参照谁，为什么大 z-index 还会被盖住](#14.%20%E5%AE%9A%E4%BD%8D%E5%85%83%E7%B4%A0%E5%8F%82%E7%85%A7%E8%B0%81%EF%BC%8C%E4%B8%BA%E4%BB%80%E4%B9%88%E5%A4%A7%20z-index%20%E8%BF%98%E4%BC%9A%E8%A2%AB%E7%9B%96%E4%BD%8F%EF%BC%9F)。

> [!info]- 来源
> - **Flex 容器与项目、两轴、三步尺寸算法、冻结、`flex` 简写、自动最小尺寸**（“Flex 怎样在一条主轴上分配空间”“flex 简写各代表什么”“自动最小尺寸让项目拒绝收缩”）：W3C CSS Flexible Box Layout Module Level 1，Candidate Recommendation Draft 2025-10-14，§§4.1、4.5、6、7.1、8.3–8.4、9，<https://www.w3.org/TR/css-flexbox-1/>；并核对 CSSWG 编辑草案 2026-05-08，<https://drafts.csswg.org/css-flexbox/>。
> - **Grid 轨道尺寸、`1fr` 的自动下限、Grid 项目自动最小尺寸、`auto-fit` 折叠空轨道**（“Grid 轨道怎样定尺寸”“自动最小尺寸让项目拒绝收缩”“auto-fit 与 auto-fill 按宽度决定列数”）：W3C CSS Grid Layout Module Level 2，Candidate Recommendation Draft 2025-03-26，§§6.6、7.2.3、12，<https://www.w3.org/TR/css-grid-2/>。
> - **`hidden`/`auto`/`scroll` 是滚动容器、`clip` 不是**（“自动最小尺寸让项目拒绝收缩”）：W3C CSS Overflow Module Level 3，Working Draft 2025-10-07，§3.1，<https://www.w3.org/TR/css-overflow-3/>。核对日期 2026-11-12。
> - **`order` 与重排只改视觉顺序**（“一条轴还是共同的列”）：W3C CSS Display Module Level 3，Candidate Recommendation Draft 2026-06-05，§3.1，<https://www.w3.org/TR/css-display-3/>。
> - **焦点顺序需保留含义与操作关系**（同上）：W3C Understanding Success Criterion 2.4.3: Focus Order，<https://www.w3.org/WAI/WCAG22/Understanding/focus-order.html>。
> - **Bootstrap 网格与结束支持**（“读懂旧布局手段”归档 callout）：Bootstrap 3.4 Grid system，<https://getbootstrap.com/docs/3.4/css/#grid>；Bootstrap 3.4 JavaScript 插件依赖，<https://getbootstrap.com/docs/3.4/javascript/>；Bootstrap 4.6 Grid system，<https://getbootstrap.com/docs/4.6/layout/grid/>；官方结束支持说明，<https://getbootstrap.com/docs/4.6/end-of-life/>。核对日期 2026-11-12。
> - **本地布局探针**（各 `[!example]` 与 Chromium 实例）：headless Chrome `157.0.8103.51`。外框 `1fr` 主轨道 `920px`、合计 `1160px`，`minmax(0, 1fr)` 主轨道 `880px`；`auto-fit` 在 `880px` 容器中排出 3 × `282.66px` 或 2 × `432px`，`220px` 容器轨道 `220px`，`min-inline-size: 300px` 卡片为 `300px` 并溢出；冻结例 `180px`、`60px`；`flex: 1` 计算基础尺寸 `0%`、`flex: 1 1 0` 为 `0px`，列容器两项 `40px`/`20px`、容器 `60px` 对比全为 `0px`。
> - 工具栏的窄版和主栏版分别得到 `141px` 和 `661px`，用 headless Chrome `158.0.8127.89` 核对于 2026-12-03。
## 14. 定位元素参照谁，为什么大 z-index 还会被盖住？

[上一章](#13.%20Flex%20%E5%92%8C%20Grid%20%E6%80%8E%E6%A0%B7%E6%8A%8A%E7%A9%BA%E9%97%B4%E5%88%86%E7%BB%99%E6%AF%8F%E4%B8%AA%E9%A1%B9%E7%9B%AE%EF%BC%9F)已经给报表的工具栏和摘要卡分好了空间。现在要把徽标贴到卡片右上角，把工具栏唤出的导出弹窗放在画面中央，还要让工具栏在滚动时贴顶。普通流能为这些盒子留出位置，要算贴角、贴边或居中的坐标，还要知道参照哪个矩形。两块内容重叠时，再看谁画在上面。

### 先分清四个问题

定位时可以沿着布局结果逐项查。先找到要移动的盒子，再判断它在原位置有没有占位、偏移参照哪个边。只有发生重叠时，才需要检查绘制顺序。

| 属性或概念 | 回答的问题 | 例子 |
| --- | --- | --- |
| `display` | 生成什么盒子，内部怎样排布？ | `block`、`flex`、`grid` 选择盒子类型和内部布局；`none` 不为元素及其后代生成盒子 |
| `position` | 盒子是否保留流中位置，偏移怎样解释？ | `relative` 保留原位置再视觉偏移；`absolute` 脱离普通流 |
| containing block (包含块) | 定位坐标相对哪个矩形计算？ | 卡片为徽标提供偏移的参照 |
| stacking context (层叠上下文) | 哪些盒子作为一组参与前后绘制？ | 组内先排序，再由父级把整个组和别人比较 |

偏移用 inset properties (偏移属性) 表达：物理方向的 `top`、`right`、`bottom`、`left`，或逻辑方向的 `inset-block-start`、`inset-inline-end` 等；`inset` 是四边的简写。padding edge 是 padding box 的外缘。`display: none` 怎样影响布局、焦点和读屏，见[隐藏内容时各受什么影响](#16.%20%E9%9A%90%E8%97%8F%E5%86%85%E5%AE%B9%E6%97%B6%EF%BC%8C%E5%B8%83%E5%B1%80%E3%80%81%E6%8C%87%E9%92%88%E3%80%81%E7%84%A6%E7%82%B9%E5%92%8C%E8%AF%BB%E5%B1%8F%E5%90%84%E5%8F%97%E4%BB%80%E4%B9%88%E5%BD%B1%E5%93%8D%EF%BC%9F)。

### position 的五个值

| `position` | 普通流中的位置 | 偏移参照 | 滚动表现 |
| --- | --- | --- | --- |
| `static` (静态定位) | 正常排布 | 偏移属性不生效 | 随所在内容滚动 |
| `relative` (相对定位) | 保留原位置 | 自己原来的流位置 | 随所在内容滚动 |
| `absolute` (绝对定位) | 脱离流 | 最近的绝对定位包含块，无祖先提供时用初始包含块 | 按所在位置参与滚动 |
| `fixed` (固定定位) | 脱离流 | 最近的固定定位包含块，通常是视口 | 用视口作参照时，页面滚动也留在画面原处 |
| `sticky` (粘性定位) | 保留原位置 | 最近滚动容器的可视区域，并受自身包含块约束 | 某轴至少有一个非 `auto` 偏移才会在该轴贴边 |

例如普通行内 `span` 写宽度不生效。把它设为 `absolute` 或 `fixed` 后，外部 `display` 类型会发生 blockification (块化)，于是徽标这样的 `span` 也可以指定宽高。

### 包含块：绝对定位和固定定位参照谁

如果只给徽标写 `top: 8px; right: 8px`，先得看偏移是从哪个盒子的边上量。`absolute` 从自身沿祖先链往上找，选最近一个建立绝对定位包含块的祖先。找不到时用初始包含块。块级祖先用非 `static` 的定位时，通常以其 padding edge (内边距外缘) 为边界。给卡片加 `position: relative`，卡片仍留在原位，徽标有了所需的参照。

#### 把徽标放到卡片右上角

设卡片 `320 × 180px`，没有 padding 和 border，所以 padding box 与内容盒一样大。徽标是它的子元素，大小 `32 × 24px`，没有额外的边距，离卡片上边和右边各 `8px`。

~~~css
.report-card {
  position: relative;
  width: 320px;
  height: 180px;
}

.report-card__badge {
  position: absolute;
  top: 8px;
  right: 8px;
  width: 32px;
  height: 24px;
}
~~~

以图中卡片左上角为原点，向右为 x、向下为 y。先从右边扣掉 `right: 8px`，再扣徽标本身的 `32px`，就得到左缘 `320 − 8 − 32 = 280px`。上缘直接由 `top` 得到，所以左上角在 `(280, 8)`。徽标脱离流后，卡片标题的排版不会为它留空。

![卡片 padding box 与绝对定位徽标的尺寸、边距和计算坐标](../../frontend/html-css/resources/css-position-badge-containing-block.svg)

Grid 容器建立包含块时，绝对定位子项还可以通过 `grid-area` 等放置属性改用其中一个网格区域。对于接下来要盖住整个视口的 `fixed` 遮罩，沿祖先链查的是**固定定位包含块**。普通的 `position: relative` 只为 `absolute` 提供参照。以下属性可为两者都建立包含块，并且还会创建 stacking context。

- `transform` 或 `perspective` 不为 `none`。
- `filter` 不为 `none`，根元素除外。
- `contain: layout` 或 `contain: paint`。后者还会裁切后代的绘制。

例如给报表的外层加了 `transform` 来做动画，里面的全屏遮罩就可能改为以外层为参照。排查遮罩没铺满时，先看类似的祖先规则。

### 让未知尺寸的浮层居中

导出弹窗只写 `top: 50%; left: 50%`，会把弹窗左上角放在中心。还得往上、往左各移它自己的半高和半宽。内容换行后高度可能变，写固定偏移就会偏心。下面都用 `position: fixed; inset: 0` 铺满视口，区别在于怎样把弹窗放到遮罩中央。假设这次弹窗内容排出的大小为 `320 × 160px`，遮罩是 `1120 × 700px`，所以中心 `(560, 350)` 对应的弹窗左上角应为 `(400, 270)`。

**在遮罩里做 Grid 对齐。** 遮罩固定在视口，弹窗留在遮罩的网格里，复用上章的[流内居中](#%E5%AF%B9%E9%BD%90%E4%B8%8E%E6%B5%81%E5%86%85%E5%B1%85%E4%B8%AD)。

~~~css
.dialog-backdrop {
  position: fixed;
  inset: 0;
  display: grid;
  place-items: center;
}
~~~

**用 `translate()` 平移弹窗。** 遮罩是 `fixed` 盒，也给子元素提供绝对定位包含块。先把弹窗左上角放到包含块中心，再向左上平移自身宽高的一半。

~~~css
.dialog-backdrop {
  position: fixed;
  inset: 0;
  display: block;
}

.dialog {
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
}
~~~

遮罩没有 padding 和 border，尺寸就是 `1120 × 700px`。`top: 50%`、`left: 50%` 相对遮罩的 padding box，把弹窗左上角放到 `(560, 350)`；`translate(-50%, -50%)` 的百分比相对弹窗自身，向左、向上各移 `160px`、`80px`，结果同样是 `(400, 270)`。弹窗尺寸未知时，这一步照样成立，因为平移量由浏览器按弹窗的实际尺寸算。

这两种写法演示居中和绘制位置。遮罩能否铺满视口取决于上一节的固定定位包含块。需要真正的模态交互时，可以用浏览器的[顶层和原生对话框](#z-index%20%E4%B8%BA%E4%BB%80%E4%B9%88%E8%BF%98%E5%9C%A8%E4%B8%8B%E9%9D%A2)。

### sticky 为什么没有贴住

普通流里的工具条随报表滚走。若工具条应常驻整个页面，固定定位就够了。若只应在所属报表区出现，用 fixed 还要另留占位，并在区块滚走时解除。sticky 保留普通流的位置，由 CSS 把贴边限制在所属区块内。

`sticky` 在要粘住的轴上至少需要一个非 `auto` 的偏移，例如 `top: 0`。它相对最近滚动容器的可视区域贴边，但不能移出自身包含块（通常是父元素）的范围。没贴住，通常是下面两个原因之一。

#### 包含块里没有移动空间

在可以继续向下滚的文档顶部放一个 `300px` 高的包裹层，工具栏是其第一个子元素，高 `32px`，设 `top: 0`。本例滚动的是窗口。图中的 `y` 从视口顶向下量。每次滚动后，先算包裹层还剩多少在视口顶下方，再看工具栏能否完整放在这段空间里。

![sticky 工具条在 300px 包裹层中：滚动 100px 和 268px 时贴在 y=0，滚动 290px 时随包裹层底边停在 y=−22；包裹层只有 32px 时滚动 100px 后两者都在 y=−100](../../frontend/html-css/resources/css-sticky-containing-block-range.svg)

文档滚了 `100px` 时，包裹层底边在 `y = 300 − 100 = 200px`，工具栏可以留在 `y = 0`。滚过 `268px` 后，包裹层底边到视口顶的距离不足 `32px`，工具栏就跟着底边上移。例如滚到 `290px` 时，工具栏顶边是 `300 − 290 − 32 = −22px`。最后一格把包裹层也设为 `32px` 高，滚 `100px` 时工具栏只能和包裹层一起到 `y = −100px`。

#### 最近的滚动容器不是你以为的那个

例如工具栏外面多包一层 `overflow: hidden` 来裁掉圆角外的内容，这层也会成为[滚动容器](#%E5%93%AA%E4%BA%9B%E5%A3%B0%E6%98%8E%E4%BC%9A%E5%BB%BA%E7%AB%8B%20BFC%EF%BC%8C%E5%90%84%E5%B8%A6%E4%BB%80%E4%B9%88%E5%89%AF%E4%BD%9C%E7%94%A8)。此时工具栏以这一层的可视区域为准。若只有窗口在滚而这一层内部没有滚动，工具栏仍会随外层一起滚出画面。排查时先沿祖先链找出用来贴边的容器，再量限制移动范围的包含块。

### z-index 为什么还在下面

弹窗的坐标正确，仍可能完全看不见。排查时要找到真正参与层级比较的盒子。下面保留最小结构来复现覆盖，`.shell` 和 `.other` 填满 `.stage`，`.dialog` 在 `.shell` 里面，每边再缩进 `20px`。

~~~html
<div class="stage">
  <div class="shell"><div class="dialog">弹窗</div></div>
  <div class="other">其他内容</div>
</div>
~~~

~~~css
.stage { position: relative; width: 240px; height: 120px; }
.shell, .other { position: absolute; inset: 0; }
.shell  { z-index: 1; }
.shell .dialog {
  position: absolute; inset: 20px; width: auto; height: auto;
  z-index: 9999; background: #ded3f4;
}
.other { z-index: 2; background: #cfe2fa; }
~~~

`z-index` 只在同一个 stacking context 里比较。`.stage` 的 `position: relative` 给子元素提供坐标，`z-index` 仍是 `auto`，所以这一层沿用根上下文。`.shell` 和 `.other` 各自建组，在根上下文里比较 `1` 与 `2`。图左画出所属关系，右侧上下两幅只改变 `.shell` 的 `z-index`，图顶则画出下文要用的 top layer (顶层)。

![.shell 建立层叠上下文，包含 z-index 为 9999 的 .dialog。外层比较 .shell 的 1 和 .other 的 2，蓝色 .other 盖住紫色弹窗。把 .shell 改为 3 后弹窗可见。Top layer 画在整个文档之上](../../frontend/html-css/resources/css-stacking-context-z-index.svg)

把 `.dialog` 再加大仍只影响 `.shell` 组内。若这个局部结构允许整组抬高，就把 `.shell` 改到 `3`，整组会画在 `.other` 的 `2` 上方。也可以调整结构，让浮层和它要盖住的盒子在同一层比较。

> [!info] 哪些条件会创建 stacking context
> 常见条件包括带非 `auto` 层级的定位盒或 Flex/Grid 项目、`fixed` 或 `sticky`（包括 `z-index: auto`）、非 `none` 的 `transform`、`perspective` 或 `filter`、小于 `1` 的 `opacity`、`isolation: isolate`，以及 `contain: layout` 或 `contain: paint`。`will-change` 可提前创建所指属性会建立的包含块或 stacking context。`opacity` 小于 `1` 时只建立 stacking context。

若浮层需要盖过整个页面，可以移到文档根部，由应用协调各浮层的顺序。原生 `<dialog>` 调用 `showModal()` 和显示 popover 则使用浏览器的顶层，绘制时绕开祖先裁切和堆叠限制。导出弹窗要让用户专注于当前操作，可以用模态对话框限制背景交互。背景仍要可操作时，可以用非模态 popover。两者仍要有清楚的名称和关闭入口。

### 排查位置与重叠问题先看哪一层

| 观察到的问题 | 先检查 |
| --- | --- |
| 兄弟节点被推开或覆盖 | 普通流位置；绝对定位的包含块 |
| `fixed` 遮罩没铺满视口 | 祖先上的 `transform`、`perspective`、`filter`、`contain` |
| sticky 不贴边 | 偏移是否非 `auto`；最近滚动容器；包含块剩余空间 |
| 高 `z-index` 元素仍被遮住 | 实际参与比较的祖先 stacking context 及其层级 |
| 浮动没有计入父元素高度 | [BFC 与浮动](#%E7%88%B6%E7%BA%A7%E4%B8%BA%E4%BB%80%E4%B9%88%E5%8C%85%E4%B8%8D%E4%BD%8F%E6%B5%AE%E5%8A%A8%E7%9A%84%E5%BE%BD%E6%A0%87) |

### 下一步：尺寸不再固定时

徽标可以跟卡片的边缘走，弹窗可以跟视口的中心走。现在把之前写死的总宽度拿掉。视口变窄时可能要把整页外框切成单列，同一筛选表单放在窄栏时也可能要换一套排列。两种变化该看哪个尺寸？见下一章[页面怎样响应视口、容器和用户设置](#15.%20%E9%A1%B5%E9%9D%A2%E6%80%8E%E6%A0%B7%E5%93%8D%E5%BA%94%E8%A7%86%E5%8F%A3%E3%80%81%E5%AE%B9%E5%99%A8%E5%92%8C%E7%94%A8%E6%88%B7%E8%AE%BE%E7%BD%AE%EF%BC%9F)。

> [!info]- 来源
> - **`position` 五值、包含块、偏移、sticky 滚动视口与定位盒层叠**（“position 的五个值”“包含块”“sticky 为什么没有贴住”“z-index 为什么还在下面”）：W3C CSS Positioned Layout Level 3，Working Draft 2025-10-07，§§2、2.1、2.2、3.4，<https://www.w3.org/TR/css-position-3/>。
> - **top layer 绘制顺序**（“z-index 为什么还在下面”）：W3C CSS Positioned Layout Level 4，Working Draft 2025-10-07，§§3.1、4，<https://www.w3.org/TR/css-position-4/>。
> - **`display: none`、blockification**（“先分清四个问题”“position 的五个值”）：W3C CSS Display Module Level 3，Candidate Recommendation Draft 2026-06-05，§§2.5、2.7，<https://www.w3.org/TR/css-display-3/>。
> - **Flex/Grid 项目的 `z-index` 与绝对定位、Grid 容器作包含块**（堆叠条件 callout、“包含块”）：W3C CSS Flexible Box Layout Module Level 1，Candidate Recommendation Draft 2025-10-14，§§4.1、4.3，<https://www.w3.org/TR/css-flexbox-1/>；CSS Grid Layout Module Level 1，Candidate Recommendation Draft 2025-03-26，§§6.5、9.1、9.2，<https://www.w3.org/TR/css-grid-1/>。
> - **`transform`、`perspective`、`contain` 建立包含块与 stacking context**（“包含块”与“哪些条件会创建 stacking context”）：W3C CSS Transforms Module Level 1，Candidate Recommendation 2019-02-14，§3，<https://www.w3.org/TR/css-transforms-1/>；CSS Transforms Module Level 2，Working Draft 2021-11-09，§8，<https://www.w3.org/TR/css-transforms-2/>；CSS Containment Module Level 2，Working Draft 2022-09-17，§§3.2、3.4，<https://www.w3.org/TR/css-contain-2/>。
> - **`filter`、`will-change`、`opacity`、`isolation`**（同上）：W3C Filter Effects Module Level 1，Working Draft 2018-12-18，§5，<https://www.w3.org/TR/filter-effects-1/>；CSS Will Change Module Level 1，Candidate Recommendation Draft 2022-05-05，§2，<https://www.w3.org/TR/css-will-change-1/>；CSS Color Module Level 4，Candidate Recommendation Draft 2026-11-03，§3.3，<https://www.w3.org/TR/css-color-4/>；Compositing and Blending Level 1，Candidate Recommendation Draft 2024-03-21，§3.4.2，<https://www.w3.org/TR/compositing-1/>。
> - **`showModal()` 与 popover 进入 top layer**（“z-index 为什么还在下面”“让未知尺寸的浮层居中”）：WHATWG HTML Living Standard，更新于 2026-11-11，§4.11.4，<https://html.spec.whatwg.org/multipage/interactive-elements.html#dom-dialog-showmodal>；The popover attribute，<https://html.spec.whatwg.org/multipage/popover.html#the-popover-attribute>。
> - 对话框的模态交互与 popover 的非模态交互见 [WHATWG HTML — Modal dialogs and inert subtrees](https://html.spec.whatwg.org/multipage/interaction.html#modal-dialogs-and-inert-subtrees) 和 [MDN — Popover API](https://developer.mozilla.org/en-US/docs/Web/API/Popover_API)。
## 15. 页面怎样响应视口、容器和用户设置？

前几章给报表外框填了 `1120px`、给筛选面板填了 `360px`，便于看清空间怎样分配。实际页面拿掉这些固定宽度后，需要应付两种变化。侧栏和主栏能否并排看整个视口。同一个筛选表单能否横排，要看它实际分到多宽。用户调大字号后，这些选择还可能改变。本章先找每种长度的参照，再决定规则该响应谁。

### 长度单位各参照什么

外框曾用 `14rem` 给侧栏分空间。字号从 `16px` 变为 `20px` 后，这个宽度由 `224px` 变为 `280px`。想判断其他尺寸是否也会跟着变，先看每个单位依赖哪个量。

| 单位 | 参照 | 常见用途 | 要记住的边界 |
| --- | --- | --- | --- |
| `px` | CSS reference pixel (CSS 参考像素) | 边框、精确间距 | 不保证画成一个物理设备像素，见文末细线一节 |
| `%` | 该属性定义的参照盒或参照值 | 流动宽度、偏移 | 每个属性的百分比基准不同，不能只看符号 |
| `em` | 使用该值的元素的计算字号；用在 `font-size` 上时取继承来的字号 | 随文字缩放的局部间距 | 嵌套字号会逐层相乘 |
| `rem` | 根元素的计算字号 | 跨组件一致的文字相对尺寸 | 在[查询条件](#%E5%90%8C%E4%B8%80%E4%B8%AA%20em%20%E5%92%8C%20rem%20%E5%9C%A8%E6%9F%A5%E8%AF%A2%E6%9D%A1%E4%BB%B6%E9%87%8C%E5%8F%82%E7%85%A7%E4%B8%8D%E5%90%8C)里要看是哪种查询 |
| `vw` / `vh` | 默认 large viewport (大视口) 宽、高的 1% | 视口区域 | 视口不是内容盒；移动端工具栏展开时，`100vh` 可能大于可见高度 |
| `svh` / `lvh` / `dvh` | small (小)、large (大)、dynamic (动态) 视口高度的 1% | 移动端全高界面 | 要选是否随浏览器工具栏伸缩 |
| `vmin` / `vmax` | 默认大视口短边 / 长边的 1% | 随方向变化的尺寸 | 不表示内容容器宽度 |

几个演算：

- 初始字号与根字号都是 `16px` 时，`1.5rem = 24px`；把根元素计算字号改为 `20px` 后，普通声明里的 `5rem = 100px`。
- `em` 用在 `font-size` 上会逐层相乘：父级 `16px`，子元素 `font-size: 1.25em` 得 `20px`，孙元素再写 `1.25em` 得 `25px`。`rem` 让一组声明共用根字号，没有这种累积。
- `rem` 用在根元素自己的 `font-size` 上时，为避免循环引用，参照初始字号。

页面用 `px` 把根字号写死（如 `html { font-size: 16px; }`），会覆盖用户在浏览器里设置的基础字号偏好。用百分比写根字号，如 `html { font-size: 125%; }`，结果按用户的初始字号缩放，保留了这份偏好。

若用视口单位给导出遮罩定高度，先考虑移动浏览器自己的工具栏。假设工具栏收起时能看到 `760px` 高，展开时能看到 `700px` 高。`100vh` 或 `100lvh` 按 `760px` 算，工具栏展开后底部有 `760 − 700 = 60px` 会落在可见区域外。想让底部按钮始终可见，可以用 `100svh` 按 `700px` 排，工具栏收起后空出 `60px`。用 `100dvh` 则在 `700px` 与 `760px` 之间随可见高度变化，面板也会重新布局。

### 100vw 和 100% 为什么不同

假设报表区用了局部滚动，却给区内的子项写 `width: 100vw`，子项可能被裁掉一截。`100vw` 在下面的例子里按视口宽度算，`width: 100%` 则按滚动容器提供的内容宽度算。滚动条会占用后者的空间。接下来的独立实验只留这两个尺寸参照。

> [!example] headless Chrome 157.0.8103.51 的内部滚动区域
> 视口 `700px`。内部 `<section>` 设 `width: 700px; height: 100px; overflow-x: hidden; overflow-y: auto; scrollbar-gutter: stable`，内容高 `202px`。经典垂直滚动条在容器内预留 `15px`，容器内容宽 `685px`。子项写 `width: 100vw` 得 `700px`，比容器内容宽多出 `15px`（被 `overflow-x: hidden` 裁掉）；写 `width: 100%` 得 `685px`。
>
> 数值取决于本机滚动条样式；overlay scrollbar (覆盖式滚动条) 不占宽度，就没有差异。整页滚动条的情况不同：CSS Overflow 规定根元素的 `scrollbar-gutter` 作用于视口，`vw` 与整页滚动条的关系要在目标浏览器里另行检查，不能套用这个内部容器的结果。

普通块要填满当前内容区，可以沿用[面板的 `width: auto`](#%E4%B8%8D%E5%86%99%20width%20%E6%97%B6%EF%BC%8C%E5%9D%97%E7%9B%92%E6%80%8E%E6%A0%B7%E6%94%BE%E6%BB%A1%E7%88%B6%E7%BA%A7)。若要显式用 `width: 100%`，`box-sizing: border-box` 会把边框和内边距算在这 `100%` 内，外边距仍要另外留空间。

### 同一个 em 和 rem 在查询条件里参照不同

有时宽度变化需要换一条规则，例如 `@media` 根据视口决定整页布局，`@container` 根据祖先容器的尺寸决定里面的控件布局。两种查询都可用相对字号的单位，但参照不同。这里的初始字号指浏览器按用户设置提供的基础值，页面声明可以另外改变根元素的计算字号。

| 使用位置 | `em` 的参照 | `rem` 的参照 |
| --- | --- | --- |
| 普通样式声明 | 使用该值的元素的计算字号，用在 `font-size` 上时取继承字号 | 根元素计算字号 |
| `@media` 条件 | 初始 `font-size` 值 | 初始 `font-size` 值 |
| `@container` 尺寸条件 | 被选中的查询容器的计算字号 | 根元素计算字号 |

### 三种响应机制怎样选

| 需要响应的变化 | 机制 | 报表页里的例子 |
| --- | --- | --- |
| 整个视口的宽度、方向或用户偏好 | `@media` | 窄视口把侧栏 + 主栏改为单列，区域按源码顺序堆叠 |
| 组件自己分到的宽度 | `@container` | 同一筛选表单在宽主栏里横排，在窄面板里竖排 |
| 重复项目随可用宽度换列 | Grid `repeat(auto-fit, ...)` | 摘要卡有空间就放下一列，不写断点 |

选择断点时可以用内容检验，例如侧栏和主栏并排时，主栏是否还容得下筛选按钮和结果。

#### @media：按视口切换外框

沿用上章“侧栏 + 主栏”的 Grid 外框，去掉固定的 `1120px`。用 `48rem` 作本例的视口断点，窄到这条线就把两列改成单列。各区域仍按 HTML 次序排列。

~~~css
.report-layout {
  display: grid;
  grid-template-columns: 14rem minmax(0, 1fr);
  gap: 1rem;
}

@media (max-width: 48rem) {
  .report-layout { grid-template-columns: minmax(0, 1fr); }
}
~~~

过宽的内容仍在主栏内部处理，侧栏之后的主轨道沿用[上一章的 `minmax(0, 1fr)`](#%E8%87%AA%E5%8A%A8%E6%9C%80%E5%B0%8F%E5%B0%BA%E5%AF%B8%E8%AE%A9%E9%A1%B9%E7%9B%AE%E6%8B%92%E7%BB%9D%E6%94%B6%E7%BC%A9)。初始字号为 `16px` 时，`48 × 16 = 768px`。`max-width` 含等号，正好 `768px` 时是单列。仅把页面根字号改成 `20px` 时，`14rem` 侧栏会变成 `280px`，查询条件仍按初始字号算成 `768px`。用户在浏览器里把初始字号改成 `20px` 时，查询才会用 `48 × 20 = 960px`。

#### @container：按组件自身宽度切换

同一视口里，`600px` 宽的主区和 `360px` 宽的面板可能都放了筛选表单。媒体查询会让两份表单一起切，无法根据它们各自的空间选择横排或竖排。可让外面的 `.report-panel` 成为 inline-size query container (行内尺寸查询容器)，里面的字段按面板分到的宽度切换 Grid。横向书写时，条件里的 `inline-size` 量面板内容盒的宽度，纵向书写时量内容盒的高度。

查询某个容器时，可以改它后代的样式。未命名的 `@container` 从被设置样式的后代往外找最近的合格容器，需要锁定特定的外层容器时可用 `container-name` 命名。这里由 `.report-filter-fields` 查外层面板，所以整组字段能随摆放位置切换。

沿用[表单一章](#10.%20%E8%A1%A8%E5%8D%95%E6%8E%A7%E4%BB%B6%E6%80%8E%E6%A0%B7%E5%91%BD%E5%90%8D%E3%80%81%E6%8F%90%E4%BA%A4%E5%92%8C%E6%A0%A1%E9%AA%8C%EF%BC%8C%E6%89%8D%E5%AF%B9%E6%89%80%E6%9C%89%E4%BA%BA%E5%8F%AF%E7%94%A8%EF%BC%9F)的字段和值。把起始月份和地区分别包进 `label`，让控件与标签一起进同一个格子。状态组是第三个项目，提交按钮留在项目组后面。

~~~html
<section class="report-panel">
  <form action="/reports/42" method="get">
    <input type="hidden" name="sort" value="recent">
    <div class="report-filter-fields">
      <label>From month
        <input name="from" type="month" value="2026-04" required>
      </label>
      <label>Region
        <select name="region">
          <option value="" selected>All regions</option>
          <option value="north">North</option>
          <option value="south">South</option>
        </select>
      </label>
      <fieldset>
        <legend>Order status</legend>
        <label><input type="checkbox" name="status" value="open"> Open</label>
        <label><input type="checkbox" name="status" value="closed"> Closed</label>
      </fieldset>
    </div>
    <button type="submit">Filter reports</button>
  </form>
</section>
~~~

~~~css
.report-panel {
  container-type: inline-size;
}
.report-filter-fields {
  display: grid;
  grid-template-columns: 1fr;
  gap: 1rem;
}

@container (inline-size > 30rem) {
  .report-filter-fields {
    grid-template-columns: 1fr 1fr auto;
    align-items: start;
  }
}
~~~

根字号 `16px` 时，`30 × 16 = 480px`。`360px` 面板走基础样式，字段竖排。`600px` 超过断点，三组字段横排。正好 `480px` 仍是单列，因为条件用严格大于号。若只把页面根字号改为 `20px`，`30rem` 就变成 `600px`，同一份 `600px` 面板也会回到单列。想随面板自己的字号设断点，可以在查询条件里改用 `em`。

> [!example] headless Chrome 157.0.8103.51 探针
> 根字号 `20px`、查询容器字号 `10px`：`30rem` 条件在容器宽 `601px` 时匹配（阈值 `600px`）；`30em` 条件在 `301px` 时就匹配（阈值 `300px`）。

条件用的是逻辑特征 `inline-size`，它随书写模式沿行内轴查询。改用物理特征 `width`，横向书写时指向同一宽度；纵向书写时 `width` 与行内轴垂直，未必由 `container-type: inline-size` 提供。

`container-type: inline-size` 还会应用 inline-size containment (行内尺寸包含) 和 style containment (样式包含)，并建立独立格式化上下文。与本例直接相关的是行内尺寸包含，计算面板的内在宽度时会排除子内容。因此要先由外层布局给面板宽度，再让里面的表单据此排版。本例的 `section` 是普通块盒，宽度来自父级。

#### auto-fit：不写断点的换列

筛选表单要在两套明确的布局间切换。摘要卡只要在空间足够时多放一列，直接复用[自动重复轨道](#auto-fit%20%E4%B8%8E%20auto-fill%20%E6%8C%89%E5%AE%BD%E5%BA%A6%E5%86%B3%E5%AE%9A%E5%88%97%E6%95%B0)，由可用宽度、列下限与间距决定列数。

### 用 clamp 让字号连续变化

像图标一样需要按视口等比缩放的尺寸，可以直接用 `vw`，例如 `1000px` 宽时 `20vw` 是 `200px`。标题字体若只用 `vw`，在很窄的屏幕上会继续变小。若希望报表标题在宽屏大一些、窄屏仍可读，可以用 `clamp(最小值, 首选值, 最大值)` 限制缩放范围。

~~~css
.report-title {
  font-size: clamp(1.25rem, calc(2vw + 0.75rem), 2rem);
}
~~~

根字号 `16px` 时，下限 `1.25rem = 20px`，上限 `2rem = 32px`，`0.75rem = 12px`。下图对照首选值和最终字号，标出字号从哪里开始增长、又在哪里停止增长。

![根字号为 16px 时，最终字号在视口宽 400px 以下保持 20px，400px 到 1000px 随视口增长，此后保持 32px](../../frontend/html-css/resources/clamp-font-size-by-viewport.svg)

首选值里的 `2vw` 让字号随视口连续变化，`0.75rem` 让根字号变化也能反映到结果上。根字号变了，上下限和对应的两个视口宽度也会随之变化。

### 文字放不下时怎样省略和裁切

普通正文优先换行。报表工具栏要把链接和导出按钮留在同一行，才需要对报表名单独做 ellipsis (省略号)。让标题的盒子先拿到一个受限的宽度，再考虑是否裁切。显示省略号需要这三个条件。

1. 文本所在的盒子行内宽度受限；
2. 文字不换行（`white-space: nowrap`）；
3. 溢出部分被裁切（`overflow: hidden` 等非 `visible` 值）。

`text-overflow: ellipsis` 只决定用什么提示溢出，不能代替这三个条件：

~~~css
.report-name {
  display: block;
  inline-size: 240px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
~~~

前面工具栏在 `360px` 宽时只给报表名留出 `141px`，此时已经满足第 1 条。省略号没有出现时，先检查是不是外层项目还被内容撑宽，参见[工具栏的内外两层示例](#%E5%B7%A5%E5%85%B7%E6%A0%8F%EF%BC%9A%E6%8A%A5%E8%A1%A8%E5%90%8D%E5%A2%9E%E9%95%BF%E5%90%8E%E6%88%AA%E6%96%AD)。

#### 多行摘要按行数裁切

摘要卡的介绍可以换行，但预览只打算露出头三行。用 `max-height` 加裁切，行高或字号变化后就要重算，截断处也没有省略号。`line-clamp` 按实际行数限制可见内容。CSS Overflow Level 4 定义了无前缀语法。下例用带前缀的写法，因为本机 Chromium 157 的 `CSS.supports("line-clamp", "3")` 返回 `false`，`CSS.supports("-webkit-line-clamp", "3")` 返回 `true`。

~~~css
.report-summary {
  display: -webkit-box;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 3;
  overflow: hidden;
}
~~~

这些样式只裁切渲染结果，原文仍在 HTML 中。选取或朗读剩余文本的行为视工具而定。摘要有重要信息时，可以给读者一个明确的入口查看全文，例如卡片下方的“查看详情”按钮。

### 细线：1px 何时等于一个设备像素

`1px` 是一个 CSS 参考像素，不保证画成一个物理设备像素宽的线。effective device pixel ratio (DPR，有效设备像素比) 约为 2 时，一个 CSS 像素对应两个设备像素，`0.5px` 名义上约等于一个设备像素；实际绘制还受页面缩放、边缘对齐和栅格化影响。所以用小数宽度的边框或阴影画 hairline (细线) 只是视觉技巧，要在目标设备上检查效果：

~~~css
.hairline {
  box-shadow: 0 0 0 0.5px #d9d9d9;
}
~~~

### 布局之后：收起一块内容会影响什么

摘要随可用宽度换列和裁切后，仍可以保留一个“查看详情”按钮来打开全文。关闭详情时，什么时候让焦点回到按钮，什么时候拿掉页面中的面板？下一章[隐藏内容时，布局、指针、焦点和读屏各受什么影响](#16.%20%E9%9A%90%E8%97%8F%E5%86%85%E5%AE%B9%E6%97%B6%EF%BC%8C%E5%B8%83%E5%B1%80%E3%80%81%E6%8C%87%E9%92%88%E3%80%81%E7%84%A6%E7%82%B9%E5%92%8C%E8%AF%BB%E5%B1%8F%E5%90%84%E5%8F%97%E4%BB%80%E4%B9%88%E5%BD%B1%E5%93%8D%EF%BC%9F)沿这个操作往下走。

> [!info]- 来源
> - **绝对、相对与视口单位，`clamp()`**（“长度单位各参照什么”“用 clamp 让字号连续变化”）：W3C CSS Values and Units Module Level 4，Working Draft 2024-03-12，§§6.1–6.2，<https://www.w3.org/TR/css-values-4/>；并核对 CSSWG 编辑草案 2026-08-24，<https://drafts.csswg.org/css-values-4/>。包括 `px`、`em`、`rem`、`vw`/`vh`、`svh`/`lvh`/`dvh`、`vmin`/`vmax`、根元素 `font-size` 上的 `rem`。
> - 移动端工具栏对 `100vh` 的影响、小视口与动态视口单位的取舍见 [web.dev — The large, small, and dynamic viewport units](https://web.dev/blog/viewport-units)。
> - **媒体查询中的相对单位按初始字号求值**（“同一个 em 和 rem 在查询条件里参照不同”“@media”）：W3C Media Queries Level 5，Working Draft 2026-02-19，§1.3，<https://www.w3.org/TR/mediaqueries-5/>。核对日期 2026-11-12。
> - **查询容器、`container-type: inline-size` 的包含效果、容器条件中的 `em`/`rem`**（“同一个 em 和 rem 在查询条件里参照不同”“@container”）：W3C CSS Conditional Rules Level 5，Working Draft 2025-10-30，§§5、6.1，<https://www.w3.org/TR/css-conditional-5/>。核对日期 2026-11-12。
> - **根元素 `scrollbar-gutter` 作用于视口；文本溢出；`line-clamp` 与 `-webkit-line-clamp`**（“100vw 和 100% 为什么不同”“文字放不下时怎样省略和裁切”）：W3C CSS Overflow Level 3，Working Draft 2025-10-07，§§3.1、5.1，<https://www.w3.org/TR/css-overflow-3/>；CSS Overflow Level 4，Working Draft 2023-03-21，§5.1，<https://www.w3.org/TR/css-overflow-4/>；并核对 CSSWG 编辑草案 2026-10-16，§§5.1、5.1.1，<https://drafts.csswg.org/css-overflow-4/>。
> - **Flex/Grid 自动最小尺寸**（“文字放不下时怎样省略和裁切”的链接说明）：W3C CSS Flexible Box Layout Level 1，Candidate Recommendation Draft 2025-10-14，§4.5，<https://www.w3.org/TR/css-flexbox-1/>；CSS Grid Layout Level 2，Candidate Recommendation Draft 2025-03-26，§6.6，<https://www.w3.org/TR/css-grid-2/>。核对日期 2026-11-12。
> - **本地探针**（各 `[!example]` 与 `line-clamp` 支持）：headless Chrome `157.0.8103.51`。根字号 `20px`、查询容器字号 `10px` 时 `30rem` 在 `601px` 匹配、`30em` 在 `301px` 匹配；`CSS.supports()` 对 `line-clamp` 返回 `false`、对 `-webkit-line-clamp` 返回 `true`；`700px` 视口内部滚动区域（内容高 `202px`）中 `100vw`/`100%` 子项为 `700px`/`685px`。不代表根元素视口滚动条的行为，也不能替代目标浏览器矩阵检查。
## 16. 隐藏内容时，布局、指针、焦点和读屏各受什么影响？

上一章的摘要卡提供了“查看详情”来打开全文。现在用户从详情内部关闭面板。画面可以慢慢淡出，按钮却要立刻退出交互，焦点也要回到开详情的地方。先把“还能看见”和“还能操作”分开，才能选对用来隐藏面板的属性。

### 关闭一个面板，要回答哪四个问题

报表页用一个 disclosure (展开/折叠控件) 在按钮下方展开 `#report-details`。用户在里面点“关闭详情”（`Close details`）后，可以从外面的“查看详情”（`Show details`）继续用键盘。面板紧跟触发按钮，其他区域始终可操作。

直接设 `hidden` 可以立即关闭，但画面也会一起消失。若想保留 `180ms` 的淡出，单改 `opacity` 又会留下可以聚焦的控件。选隐藏方式前，分开看四件事。

1. **布局空间**：元素还占不占位置，周围内容会不会移动。
2. **指针命中**：鼠标或触摸还能不能点中它。
3. **键盘焦点**：Tab 还能不能落到它里面的控件上。
4. **accessibility tree (无障碍树)**：浏览器交给辅助技术的那棵树里还有没有它；屏幕阅读器按这棵树朗读和导航。

### 五种隐藏方式各关掉了什么

| 隐藏方式 | 布局空间 | 指针命中 | 键盘焦点 | 无障碍树 |
| --- | --- | --- | --- | --- |
| `display: none`，或未被作者样式覆盖的 HTML `hidden` | 移除 | 不绘制，不命中 | 隐藏期间不能聚焦 | 通常不暴露 |
| `visibility: hidden` | 保留 | 保持 hidden 的后代不命中；显式设为 `visible` 的后代可命中 | hidden 后代通常不能聚焦；设回 `visible` 的可聚焦后代可以 | hidden 后代通常不暴露；`visible` 后代可能暴露 |
| `opacity: 0` | 保留 | 仍可能命中 | 仍可能聚焦 | 通常仍暴露 |
| `inert` | 由样式决定 | 子树退出用户交互 | 子树不可聚焦 | 辅助技术忽略该子树 |
| `aria-hidden="true"` | 由样式决定 | 由样式决定 | 不影响 | 从辅助技术呈现中隐藏子树 |

关闭面板时，先选控制外观与占位的方式，再检查它是否同时处理了输入和辅助技术。表里的近似结果受以下条件影响。

- **HTML `hidden` 的效果来自默认样式。** 普通 `hidden` 靠浏览器默认的 `display: none` 生效；作者 CSS 如果给这个元素写了别的 `display`，它就又显示出来了。判断时要看计算后的 `display`，不能只看属性。
- **`visibility: hidden` 可以被后代推翻。** 它会继承，但后代显式写 `visibility: visible` 后会重新绘制、参与命中，原本可聚焦的控件也能再次获得焦点。所以父级 `visibility: hidden` 不等于把整棵子树禁用。
- **`opacity` 不继承，而是整组透明。** 浏览器把元素连同后代当作一个整体按该不透明度绘制，子元素写 `opacity: 1` 也穿不透父元素的 `opacity: 0`。但它只管“看不看得见”：透明的按钮仍可能被点中、被 Tab 到、被读出来。
- **`pointer-events: none` 只关指针。** 命中测试会跳过该元素，键盘仍可能 Tab 到它，辅助技术也仍能访问。后代可以通过设置 `pointer-events: auto` 恢复自己的命中。
- **`inert` 与 `aria-hidden` 的职责不同。** `inert` 让子树同时退出用户交互、焦点和辅助技术呈现，外观仍由 CSS 决定，也不阻止脚本读取 DOM 或调用函数。`aria-hidden` 只对辅助技术隐藏，不管焦点；把仍可聚焦的区域标成 `aria-hidden`，键盘用户会 Tab 进一块读屏“看不见”的区域，所以不要用它代替焦点管理。

这里比较的是节点是否作为内容被读到。如果可见控件直接引用隐藏节点作为描述，读屏仍可能读到那段描述，参见[邮箱字段的反馈](#%E8%87%AA%E5%AE%9A%E4%B9%89%E6%A0%A1%E9%AA%8C%E9%94%99%E8%AF%AF%EF%BC%9A%E4%B8%80%E4%BB%BD%E5%AE%8C%E6%95%B4%E9%85%8D%E6%96%B9)。

> [!warning] 模态对话框是 inert 的例外
> 上文用的是普通详情面板。[定位章节的 `<dialog>`](#z-index%20%E4%B8%BA%E4%BB%80%E4%B9%88%E8%BF%98%E5%9C%A8%E4%B8%8B%E9%9D%A2) 若通过 `showModal()` 打开，会脱离祖先的 `inert` 状态，除非对话框自身也设置了 `inert`。

### until-found：可以被页内查找揭示的隐藏

普通 `hidden` 适合关闭后不再参与阅读的面板。如果把长文档章节也这样折叠，读者用 Ctrl/Cmd+F 找其中的文字时会跳过它。若总是展开，长文档又难浏览。`hidden="until-found"` 保留折叠外观，允许浏览器在搜索或片段导航命中时主动展开。外层仍可能占布局空间，应用也要跟上浏览器发起的状态变化：

- 元素仍有盒子、边框和间距，只是内容不显示。
- 页内查找或片段导航命中其中内容时，浏览器先在元素上派发 `beforematch` 事件，再移除 `hidden` 属性。页面可以在 `beforematch` 里同步自己的展开状态，例如更新触发按钮的 `aria-expanded`。
- 这项机制需要给隐藏的内容留下能由浏览器揭示的布局边界。作者样式若把元素设成 `display: none`、`contents` 或 `inline`，查找就无法揭示它。

报表页的详情面板关闭后不需要被查找到，所以下面用普通 `hidden`。

### display 怎样参与离散过渡

要画淡入或淡出，得先有盒子可画。`opacity` 可以连续改变，`display` 只有离散的取值。用 `transition-behavior: allow-discrete`（可简写进 `transition`），浏览器就可以把 `block` 与 `none` 的切换安排在动画的一端。

- **打开**时先生成盒子。原来没有为它算好的过渡起始样式，可以用 `@starting-style` 给新显示的盒子提供 `opacity: 0`，就能从透明过渡到不透明。
- **关闭**时让盒子留到淡出结束，`opacity` 从 1 变到 0 后才切成 `display: none`，移除布局占位。

淡出期间由 `inert` 管面板是否还能被操作。CSS Display Level 4 草案也规定，当元素忽略过渡与动画后的 `display` 为 `none` 时，应进入惰性状态。例子显式设置 `inert`，焦点和交互的结果不依赖浏览器是否实现了草案中的这条规则。浏览器若不支持示例里的过渡写法，基础样式仍会按 `hidden` 立即显隐。

> [!info] Chrome 157 中的观察（Chrome 157.0.8103.51，核对于 2026-11-12）
> 关闭当下焦点已移出面板、面板已退出无障碍树，而过渡中的计算值 `display` 仍是 `block`，结束后才变为 `none`。这是对浏览器状态的检查，不能代替用真实屏幕阅读器操作验证。

### 关闭面板：先移焦点，再停交互，最后移除盒子

旧写法可以在 `transitionend` 才设 `hidden`，中途再打开或因减少动态效果跳过动画时，就要处理迟到或没有发生的结束事件。利用上节的离散过渡，可以在关闭操作当下把 `hidden` 设为 `true`，由 `display` 的过渡决定何时移除盒子。`inert` 让保留的盒子在淡出期间立即退出交互。它比逐个修改控件的 Tab 顺序更适合整块面板。

图从面板已展开、焦点在“关闭详情”开始。左侧是操作当下改变的 HTML 属性和焦点，右侧是浏览器当时渲染的 `display`、`opacity`。读第二格时，`hidden=true` 是关闭的目标，`display: block` 说明淡出仍在画，那一格已经不能再 Tab 进面板。

![详情面板的关闭过程：先把焦点移回外部触发按钮并同步关闭交互状态，再用180毫秒淡出，最后移除布局盒](../../frontend/html-css/resources/css-visibility-close-states.svg)

**先移焦点，再让面板退出交互。** 如果焦点原本在面板内，先聚焦能重新打开面板的按钮。先移除还持有焦点的控件会让焦点失去明确的去处。

下面的 HTML、CSS 和 JavaScript 是同一个例子：

~~~html
<button type="button" aria-controls="report-details" aria-expanded="false">
  Show details
</button>
<section id="report-details" hidden inert>
  <h2>Report details</h2>
  <button type="button" data-close>Close details</button>
</section>
~~~

~~~css
#report-details {
  display: none;
  opacity: 0;
  transition: opacity 180ms ease, display 180ms allow-discrete;
}

#report-details:not([hidden]) {
  display: block;
  opacity: 1;
}

@starting-style {
  #report-details:not([hidden]) { opacity: 0; }
}

@media (prefers-reduced-motion: reduce) {
  #report-details { transition-duration: 0s; }
}
~~~

~~~javascript
const trigger = document.querySelector('[aria-controls="report-details"]');
const panel = document.querySelector("#report-details");
const closeButton = panel.querySelector("[data-close]");

function setDetailsOpen(open) {
  if (!open && panel.contains(document.activeElement)) trigger.focus();
  panel.inert = !open;
  panel.hidden = !open;
  trigger.setAttribute("aria-expanded", String(open));
}

trigger.addEventListener("click", () => setDetailsOpen(panel.hidden));
closeButton.addEventListener("click", () => {
  trigger.focus();
  setDetailsOpen(false);
});
~~~

打开时，`aria-controls` 标识按钮控制的面板，`aria-expanded` 报告已展开。焦点留在触发按钮上，用户可以按 Tab 到面板里唯一的控件 `Close details`。这条路径沿用[文档的焦点顺序](#%E7%84%A6%E7%82%B9%E9%A1%BA%E5%BA%8F%E8%B7%9F%E9%9A%8F%E6%BA%90%E7%A0%81)。

同一个触发按钮再次点击可以关闭。`setDetailsOpen(false)` 只在焦点还在面板内时主动移回去，避免打断面板外的键盘操作。`Close details` 是明确的返回入口，它总会把焦点送回触发按钮，因为鼠标点击控件后，浏览器不一定把焦点给这个按钮。

淡出途中再打开，函数立刻恢复面板可用状态，CSS 随目标改变。若用户选择[减少动态效果](#%E8%87%AA%E5%8A%A8%E8%BF%90%E5%8A%A8%E8%A6%81%E8%83%BD%E5%81%9C%E4%B8%8B%E6%9D%A5)，同样按这个顺序更新属性，过渡时长为零。

### 隐藏状态归属性，运动归 CSS

详情已经可以在操作当下关闭，同时留 `180ms` 画淡出。CSS 在这里接到的是两个已经确定的外观。再往前一步，如果希望按钮变色时先快后慢，或者面板途中要经过一个指定的位置，该用哪种机制？见[过渡和关键帧动画怎样选，怎样不伤性能和可访问性？](#17.%20%E8%BF%87%E6%B8%A1%E5%92%8C%E5%85%B3%E9%94%AE%E5%B8%A7%E5%8A%A8%E7%94%BB%E6%80%8E%E6%A0%B7%E9%80%89%EF%BC%8C%E6%80%8E%E6%A0%B7%E4%B8%8D%E4%BC%A4%E6%80%A7%E8%83%BD%E5%92%8C%E5%8F%AF%E8%AE%BF%E9%97%AE%E6%80%A7%EF%BC%9F)。

> [!info]- 来源
> - 五种方式对照表中 `display` 与显示盒生成：W3C CSS Display Level 3，Candidate Recommendation Draft（2026-06-05），[CSS Display](https://www.w3.org/TR/css-display-3/)，核对于 2026-11-12。
> - `visibility` 的继承与后代覆盖：W3C CSS Display Level 3，§4，[visibility](https://www.w3.org/TR/css-display-3/#visibility)，核对于 2026-11-12。
> - `opacity` 不继承、整组透明绘制与命中测试：W3C CSS Color Level 4，Candidate Recommendation Draft（2026-11-03），[CSS Color](https://www.w3.org/TR/css-color-4/)，核对于 2026-11-12。
> - `pointer-events: none`、顺序焦点导航和后代使用 `auto` 恢复命中：W3C CSS Basic User Interface Level 4，Working Draft，[Exclusion from Hit-testing](https://www.w3.org/TR/css-ui-4/#pointer-events-control)，核对于 2026-12-03。
> - `inert` 子树的交互、焦点与辅助技术行为，以及 modal dialog 例外：WHATWG HTML Living Standard（2026-11-11 更新），[Inert subtrees](https://html.spec.whatwg.org/multipage/interaction.html#inert-subtrees)，核对于 2026-11-12。
> - 普通 `hidden` 与 `hidden="until-found"`、`beforematch` 与布局包含要求：WHATWG HTML Living Standard（2026-11-11 更新），[The `hidden` attribute](https://html.spec.whatwg.org/multipage/interaction.html#the-hidden-attribute)，核对于 2026-11-12。
> - 折叠章节的页内查找条件见 [Chrome — Making collapsed content accessible with hidden=until-found](https://developer.chrome.com/docs/css-ui/hidden-until-found)。`@starting-style` 和 `allow-discrete` 的进出场分工见 [Chrome — Four new CSS features for smooth entry and exit animations](https://developer.chrome.com/blog/entry-exit-animations)。
> - `aria-hidden` 与 `aria-expanded` 状态：W3C WAI-ARIA 1.2，Recommendation（2023-06-06），[WAI-ARIA](https://www.w3.org/TR/wai-aria-1.2/)，核对于 2026-11-12。
> - 关闭时先移焦点、键盘操作与焦点管理：W3C WAI [ARIA APG Keyboard Interface](https://www.w3.org/WAI/ARIA/apg/practices/keyboard-interface/)，核对于 2026-11-12。
> - 展开控件的按钮、键盘与 `aria-expanded` / `aria-controls` 约定：W3C WAI [ARIA APG Disclosure Pattern](https://www.w3.org/WAI/ARIA/apg/patterns/disclosure/)，核对于 2026-11-12。
> - 鼠标点击按钮后是否获得焦点由 user agent 决定：WHATWG HTML，[Focus](https://html.spec.whatwg.org/multipage/interaction.html#focus)，click focusable 定义，核对于 2026-11-12。
> - `allow-discrete` 离散过渡：W3C CSS Transitions Level 2，Working Draft（2026-02-04），[transition-behavior](https://www.w3.org/TR/css-transitions-2/#transition-behavior-property)，核对于 2026-11-12。
> - `display` 过渡中生成/移除显示盒的时点，以及 `display: none` 元素的惰性规定：W3C CSS Display Level 4，§2.9，Working Draft（2025-11-06），[Animating and Interpolating display](https://www.w3.org/TR/css-display-4/#display-animation)，核对于 2026-11-12。
> - 减少动态效果偏好：W3C Media Queries Level 5，Working Draft（2026-02-19），[prefers-reduced-motion](https://www.w3.org/TR/mediaqueries-5/#prefers-reduced-motion)，核对于 2026-11-12。
## 17. 过渡和关键帧动画怎样选，怎样不伤性能和可访问性？

上一章的详情面板在点击时已经改变了可用状态，随后才画淡出。这一章沿用这种分工。先看报表的排序按钮怎样从一种颜色变到另一种，再看导出预览怎样在指定时刻到达某个位置。最后用独立的翻牌和图片条带看三维变换、循环和暂停。

### 先按状态模型选机制

已知按钮两种状态的颜色，只要让中间的变化平滑一些，就用 transition (过渡) 在两个值之间插值。只想调整变化的速度，或者让可越界的值略过目标再回来，可以选合适的 easing (缓动函数)。

如果还要让预览在指定时刻同时全亮、到达指定位置，起终点便不够用了。keyframe animation (关键帧动画) 能用 `@keyframes` 分别写出这些时间点，也能安排自动开始、循环、反向和暂停。两种方案都先把目标状态写进样式，让视觉过程随用户设置调整。出现或移除盒子的特别时点，沿用[详情面板的 `display` 离散过渡](#display%20%E6%80%8E%E6%A0%B7%E5%8F%82%E4%B8%8E%E7%A6%BB%E6%95%A3%E8%BF%87%E6%B8%A1)。

### transition：在两个状态之间插值

只靠 `:hover` 和 `:focus-visible` 设置两套颜色，按钮会在状态变化时立刻换色，适合需要即时反馈或减少动效的界面。若希望指针移过时颜色平滑变化，保留同样的状态与终点颜色，只声明浏览器如何在它们之间插值。这里用 180 ms 过渡，按钮动作仍立即响应。

~~~css
button[data-sort] {
  color: white;
  background-color: #17324d;
  transition: background-color 180ms ease-out;
}

button[data-sort]:hover,
button[data-sort]:focus-visible {
  background-color: #24547d;
}
~~~

`transition` 是下列子属性的简写：

| 属性 | 作用 |
| --- | --- |
| `transition-property` | 参与过渡的属性，如 `opacity`、`transform` |
| `transition-duration` | 插值持续时间 |
| `transition-timing-function` | 把时间进度映射为值进度的曲线，如 `ease-out`、`cubic-bezier(...)` |
| `transition-delay` | 开始前等待的时间 |
| `transition-behavior` | `allow-discrete` 允许离散属性参与过渡，见[面板的 display 过渡](#display%20%E6%80%8E%E6%A0%B7%E5%8F%82%E4%B8%8E%E7%A6%BB%E6%95%A3%E8%BF%87%E6%B8%A1) |

接着给一张摘要卡设置两套外观。加上 `is-emphasized` 时，卡片上移 `2px` 并变为完全不透明。对应的过渡参数写成逗号列表，第一项都属于 `transform`，第二项都属于 `opacity`。卡片移动从第 `0ms` 开始，历时 `300ms`。透明度等 `100ms` 才开始，变化 `200ms`，两者在第 `300ms` 一起抵达目标。

~~~css
.report-card {
  transform: translateY(0);
  opacity: 0.85;
  transition-property: transform, opacity;
  transition-duration: 300ms, 200ms;
  transition-timing-function: ease-out, linear;
  transition-delay: 0ms, 100ms;
}

.report-card.is-emphasized {
  transform: translateY(-2px);
  opacity: 1;
}
~~~

**过渡声明写在基础状态上。** 浏览器在值改变时，看的是改变后那份样式里的过渡声明。写在 `button[data-sort]` 上，进入和离开悬停都有过渡；只写在 `:hover` 规则里，离开悬停时基础状态没有过渡声明，颜色会直接跳回。

### 过渡途中改目标：从当前值出发，返回会缩短

状态规则给出目标值，屏幕此刻显示的是从旧值插出来的中间值。用户还没等颜色过渡完就把鼠标移开时，浏览器用当前显示的颜色作为下一段的起点。

第一次改回原色时，路程只剩已经走过的那段。返回时长按缓动函数的输出比例缩短。`ease-out` 一开始快，时间走到一半时，颜色的插值进度已经超过一半。

> [!example] 半程移出时，返回过渡多长
> `ease-out` 用 `cubic-bezier(0, 0, 0.58, 1)`。曲线从 `(0, 0)` 到 `(1, 1)`，横坐标是时间进度，纵坐标是值进度。把曲线的参数 `s` 从 0 增到 1，横坐标为 `3 × 0.58 × (1 − s) × s² + s³`，纵坐标为 `3 × (1 − s) × s² + s³`。
>
> 第 `90ms` 移出，时间进度为 `90 ÷ 180 = 0.5`。先求使横坐标等于 `0.5` 的 `s ≈ 0.626`，再用同一个 `s` 代入纵坐标，得到值进度约 `0.685`。所以返回时长约为 `180 × 0.685 ≈ 123ms`。

transform (变换) 里的 `translate` 移动盒子，`rotate` 改变朝向，`scale` 改变绘制尺寸，周围盒子仍按变换前的位置排版。以位移为例，缓动函数 `cubic-bezier(.34, 1.56, .64, 1)` 的输出能超过 1，所以让 `translateY` 从 `0` 到 `100px` 时会先越过 `100px` 再回落。同样的曲线用在 `opacity` 上时，超出 `[0, 1]` 的透明度会被限制住。

### @keyframes：规定多个时间点

用两端的样式和过冲缓动，已经能让导出预览越过终点再回落。这里再加一个约束，预览要在第 `132ms`（`240ms × 55%`）同时越过目标位置 `2px` 并完全显现。可以用关键帧把两项都写在 `55%`。

~~~css
@keyframes panel-enter {
  0%   { transform: translateY(8px); opacity: 0; }
  55%  { transform: translateY(-2px); opacity: 1; }
  100% { transform: translateY(0); opacity: 1; }
}

.report-preview {
  transform: none;
  opacity: 1;
}

.report-preview.is-entering {
  animation: panel-enter 240ms ease-out both;
}
~~~

预览出现时加上 `.is-entering`。它从目标下方 `8px` 淡入并上移，经过 `55%` 时位于目标上方 `2px`，最后回到原位。`ease-out` 分别用于相邻的关键帧之间，所以这两段都可以各自先快后慢。

`animation` 简写包含这些子属性：

| 属性 | 作用 |
| --- | --- |
| `animation-name` | 选择 `@keyframes` 规则 |
| `animation-duration` | 一轮的时长 |
| `animation-timing-function` | 在相邻的、定义了该属性的关键帧之间映射时间进度；也可以在某个关键帧里为下一段另设缓动 |
| `animation-delay` | 第一轮开始前的等待 |
| `animation-iteration-count` | 轮数或 `infinite` |
| `animation-direction` | 正向、反向或交替播放 |
| `animation-fill-mode` | 动画区间外是否应用边界时刻的值 |
| `animation-play-state` | `running` 或 `paused`；暂停后停在当前位置，恢复后从那里继续 |

### fill-mode 决定动画区间外显示什么

动画的播放区间从延迟结束到最后一轮结束。在这之前和之后，元素可以直接显示基础样式，也可以按 fill mode (填充模式) 继续应用边界值。`backwards` 在延迟期间用播放起点的值，`forwards` 在结束后用播放终点的值，`both` 两者都用。

预览只播一轮、正向、无延迟，所以 `both` 中实际用到的是结束后的填充，保留 `100%` 样式。改变播放方向会改变起点或终点。正向播 `1.5` 轮时，结束样式就是第二轮播到一半时的插值。

填充值只在动画声明仍然作用于元素时有效。移除 `.is-entering` 后，预览使用基础样式 `opacity: 1; transform: none`，外观与播完时一致。稍后按用户偏好跳过动画时，也可以直接显示这个终态。

### 小例子：用两面翻牌理解 3D transform

翻牌也只有两种目标状态。若只旋转一张写了字的卡，转过去后看到的还是原来的字，只是从背面看。要在翻过来时看到另一面，将两张盒子叠在同一位置，把背面的盒子预先旋转 `180deg`，再让内层同时带着两个面转动。外层的 `perspective` 显出近大远小的效果，`preserve-3d` 让内层的两个面保留各自的三维朝向。

这段用 `is-flipped` 切换朝向，只演示绘制。真正的交互卡还需要提供操作控件、焦点行为和内容语义。下面两面的字用于辨认角度，绘制时藏住背面不会改变读屏可读内容，因此这个装饰演示在无障碍树中隐藏。

~~~html
<div class="flip-demo" aria-hidden="true">
  <div class="flip-demo__inner">
    <div class="flip-demo__face flip-demo__front">正面</div>
    <div class="flip-demo__face flip-demo__back">背面</div>
  </div>
</div>
~~~

~~~css
.flip-demo {
  width: 200px;
  height: 120px;
  perspective: 800px;
}

.flip-demo__inner {
  position: relative;
  width: 100%;
  height: 100%;
  transform-style: preserve-3d;
  transition: transform 600ms ease;
}

.flip-demo.is-flipped .flip-demo__inner { transform: rotateY(180deg); }

.flip-demo__face {
  position: absolute;
  inset: 0;
  display: grid;
  place-items: center;
  backface-visibility: hidden;
  color: white;
}

.flip-demo__front { background: #24547d; }
.flip-demo__back { background: #8c3d16; transform: rotateY(180deg); }
~~~

两个面都有 `backface-visibility: hidden`，只有朝向读者时才绘制。初始内层转角为 `0deg`，蓝色正面朝前，橙色背面因自身的 `180deg` 而朝后。加上 `is-flipped` 后，内层给两面再加 `180deg`，于是蓝色朝后，橙色合计转过 `360deg`，回到朝前的方向。切换类改变目标朝向，`transition` 负责画内层旋转的过程。

这些普通 CSS 盒子的 `transform-origin` 默认为中心，内外层都绕同一条轴转，所以本例的角度可以直接相加。一个 `transform` 值里的多个函数按书写顺序组合，交换平移和旋转可能得到不同位置。变换也可能扩大可滚动溢出区域。非 `none` 的 `transform` 会为定位后代建立包含块，同时建立自己的 stacking context (层叠上下文)。[变换怎样改变定位参照和绘制层级](#%E5%8C%85%E5%90%AB%E5%9D%97%EF%BC%9A%E7%BB%9D%E5%AF%B9%E5%AE%9A%E4%BD%8D%E5%92%8C%E5%9B%BA%E5%AE%9A%E5%AE%9A%E4%BD%8D%E5%8F%82%E7%85%A7%E8%B0%81)

### 小例子：无缝循环的图片条带

单次浏览或由用户切图，一组图片就够了。让一组图连续左移，跳回起点时会看见末尾和开头的断点。要让接点前后画面相同，可以再复制一组拼在末尾。当复制组的第一张走到视窗里，就把位移归零。示例是独立的装饰条带，用 `a.jpg`、`b.jpg`、`c.jpg` 代表三张图，视窗 `320px` 宽，每张也显示为 `320px` 宽。

~~~html
<div class="strip-demo">
  <input class="strip-pause" id="pause-strip" type="checkbox">
  <label for="pause-strip">Pause motion</label>
  <div class="strip-window" aria-hidden="true">
    <div class="strip-track">
      <img src="a.jpg" alt="">
      <img src="b.jpg" alt="">
      <img src="c.jpg" alt="">
      <img src="a.jpg" alt="">
      <img src="b.jpg" alt="">
      <img src="c.jpg" alt="">
    </div>
  </div>
</div>
~~~

~~~css
.strip-window {
  width: 320px;
  overflow: hidden;
  writing-mode: horizontal-tb;
  direction: ltr;
}

.strip-track {
  display: flex;
  flex-direction: row;
  align-items: flex-start;
  width: 600%;
  animation: strip-loop 18s linear infinite;
}

.strip-track img {
  flex: 0 0 calc(100% / 6);
  min-inline-size: 0;
  height: auto;
}

.strip-pause:checked ~ .strip-window .strip-track {
  animation-play-state: paused;
}

@keyframes strip-loop {
  to { transform: translateX(-50%); }
}
~~~

> [!example] 循环距离
> 轨道宽 `600% × 320px = 1920px`。每张图从轨道取得六分之一宽，`1920 ÷ 6 = 320px`，原组和复制组各占 `3 × 320 = 960px`。`translateX(-50%)` 用轨道自己的宽度作参照，所以复制组的左端从 `x = 960px` 移到 `960 − 1920 × 0.5 = 0`，回到原组起点。

图里深色边框始终圈住视窗。上面圈的是原组 A，轨道左移后，下面圈的是复制组 A。组间内容、顺序和宽度相同，归零前后视窗里才会是同一画面。

![起点时视窗显示原组 A；整条轨道左移 960px 后，同一视窗显示内容相同、颜色和字母对应的复制组 A。](../../frontend/html-css/resources/css-transitions-and-animations-strip-loop.svg)

视窗变宽时，`600%` 会带着轨道一起变宽。每组张数变了则要同步改轨道宽度比例和 `flex-basis` 的除数，使它们仍分别表示图片总张数与每张占比。

代码里另外三条声明各管一件事：

- `min-inline-size: 0` 让图片可以采用预定的宽度。若自然宽 `640px` 的图因[自动最小尺寸](#%E8%87%AA%E5%8A%A8%E6%9C%80%E5%B0%8F%E5%B0%BA%E5%AF%B8%E8%AE%A9%E9%A1%B9%E7%9B%AE%E6%8B%92%E7%BB%9D%E6%94%B6%E7%BC%A9)仍保持 `640px`，左移 `960px` 后，第四张的左缘仍在 `3 × 640 − 960 = 960px`，视窗看不到复制组的开头。用本例的 `min-inline-size: 0`，Chrome 中每张约 `320px`，第四张的左缘回到 `x ≈ 0`，测得子像素误差不到 `0.05px`。
- **`align-items: flex-start`**：避免 flex 默认的交叉轴拉伸把每张图拉成同一高度。
- **`height: auto`**：按图片比例确定高度。自然尺寸 `640×320`、`640×640`、`640×480` 的三张图缩到 `320px` 宽后，分别高 `160px`、`320px`、`240px`。高度不同不影响横向组宽和移动距离。

### 自动运动要能停下来

`aria-hidden="true"` 只让辅助技术略过装饰条带，屏幕上的运动会继续。自动移动的内容若与其他内容并列显示、持续超过 5 秒，且运动并非活动所必需，WCAG 2.2 成功准则 2.2.2 要求用户能暂停、停止或隐藏它。因此上一节把 `Pause motion` 放在 `aria-hidden` 区域外。用户可以 Tab 到复选框，用空格暂停，再按空格从原处继续。

若图片本身是用户要阅读的内容，还要做成可操作的轮播，提供前后切换。自动播放的轮播还要提供启停按钮，键盘焦点进入时停下，用户明确要求后才重启，悬停时也暂停。

有些用户希望页面从一开始就少动。`prefers-reduced-motion: reduce` 匹配他们的系统偏好。对这些用户，可直接使用各示例的静态外观。

~~~css
@media (prefers-reduced-motion: reduce) {
  .report-preview.is-entering,
  .strip-track { animation: none; }

  .strip-pause,
  .strip-pause + label { display: none; }

  button[data-sort],
  .report-card,
  .flip-demo__inner { transition: none; }
}
~~~

匹配后，预览直接显示基础样式，条带停在第一张图并收起暂停控件。排序按钮和翻牌仍切到目标状态，跳过的是中间的颜色变化和旋转过程。

### 合成与 will-change：属性名保证不了性能

条带每帧的位置在变，图片本身可以保持原样。浏览器若能复用已经画好的内容，就可能只在合成阶段移动它。`transform` 和 `opacity` 常有这个机会，能否跳过逐帧的布局和绘制还取决于元素内容和浏览器实现。要解释一段实际卡顿，先在目标页录下动画，检查每帧主要耗在[布局、绘制还是合成](#5.%20DOM%20%E6%94%B9%E5%8A%A8%E5%90%8E%E6%B5%8F%E8%A7%88%E5%99%A8%E9%87%8D%E5%81%9A%E4%BA%86%E4%BB%80%E4%B9%88%EF%BC%8C%E8%AF%BB%E5%87%A0%E4%BD%95%E5%80%BC%E4%B8%BA%E4%BB%80%E4%B9%88%E4%BC%9A%E5%8D%A1%E4%BD%8F%E8%84%9A%E6%9C%AC%EF%BC%9F)。

默认让引擎自行安排合成。若翻牌的首帧卡在图层准备，可以用 `will-change` 提前提示浏览器哪项属性将变化，再用同样的操作复测。提示可能增加内存占用，也可能提前建立 stacking context 或包含块。确有改善时，只给少量即将变化的元素加提示，动画结束后移除。

> [!info] 在 Chrome DevTools 里检查未合成的动画（核对于 2026-11-12）
> Performance 面板的 Animations 轨道会标出未合成的动画，选中后可以查看未合成的原因。

### 从报表的结构与外观回到脚本

回到报表页，HTML 让用户找到 April 的结果和筛选控件，CSS 用各自的尺寸参照安排外观。用户切换排序或关闭详情时，脚本更新状态，焦点和可用性随操作变化，画面可以随后过渡。主线三从[JavaScript 的值有哪些类型，“相等”又有几种？](#18.%20JavaScript%20%E7%9A%84%E5%80%BC%E6%9C%89%E5%93%AA%E4%BA%9B%E7%B1%BB%E5%9E%8B%EF%BC%8C%E2%80%9C%E7%9B%B8%E7%AD%89%E2%80%9D%E5%8F%88%E6%9C%89%E5%87%A0%E7%A7%8D%EF%BC%9F)开始，继续看脚本怎样处理值、对象、函数和异步结果。

> [!info]- 来源
> - 隐式过渡的触发、过渡声明取自变化后的样式、中断时从当前值出发、返回过渡的缩短因子（按缓动输出计算）：W3C CSS Transitions Level 1，Working Draft（2026-01-08），§§2–4、§3.1，[CSS Transitions](https://www.w3.org/TR/css-transitions-1/)，检查于 2026-11-12。
> - 关键帧、动画子属性、移除动画、暂停与填充模式：W3C CSS Animations Level 1，Working Draft（2023-03-02），§§1–2、3.4–3.9、4，[CSS Animations](https://www.w3.org/TR/css-animations-1/)，检查于 2026-11-12。
> - `ease-out` 的控制点、cubic Bézier 的进度映射（“半程移出”算例的依据）：W3C CSS Easing Functions Level 2，First Public Working Draft（2024-08-29），§2.3，[CSS Easing](https://www.w3.org/TR/css-easing-2/)，检查于 2026-11-12。
> - `opacity` 越界值限制在 `[0,1]`：W3C CSS Color Module Level 4，Candidate Recommendation Draft（2026-11-03），§3.3，[CSS Color](https://www.w3.org/TR/css-color-4/)，检查于 2026-11-12。
> - flex 项目默认交叉轴拉伸与 `align-items: flex-start`：W3C CSS Flexible Box Layout Module Level 1，Candidate Recommendation Draft（2025-10-14），§8.3；自动最小尺寸：§4.5，[CSS Flexbox](https://www.w3.org/TR/css-flexbox-1/#align-items-property)，检查于 2026-11-12。
> - `min-inline-size` 在水平书写模式下对应宽度：W3C CSS Logical Properties and Values Level 1，Working Draft（2025-12-04），§4.1，[CSS Logical Properties](https://www.w3.org/TR/css-logical-1/)，检查于 2026-11-12。
> - 变换函数顺序、变换原点、平移百分比相对 reference box、可滚动溢出、包含块与 stacking context：W3C CSS Transforms Level 1，Candidate Recommendation（2019-02-14），§§3–6、9.1，[CSS Transforms](https://www.w3.org/TR/css-transforms-1/)，检查于 2026-11-12。
> - 三维变换、`preserve-3d`、透视与背面可见性：W3C CSS Transforms Level 2，Working Draft（2021-11-09），§§4.1、7、8、10，[backface-visibility](https://www.w3.org/TR/css-transforms-2/#backface-visibility-property)，检查于 2026-11-12。
> - 轮播控制、焦点进入时停止、悬停停止：W3C WAI [ARIA APG Carousel Pattern](https://www.w3.org/WAI/ARIA/apg/patterns/carousel/)，About This Pattern，检查于 2026-11-12。
> - 自动移动内容超过 5 秒的暂停、停止或隐藏机制：W3C WCAG 2.2 Recommendation（2024-12-12），成功准则 2.2.2，[Pause, Stop, Hide](https://www.w3.org/TR/WCAG22/#pause-stop-hide)，检查于 2026-11-12。
> - `aria-hidden` 只影响无障碍树：W3C WAI-ARIA 1.2 Recommendation（2023-06-06），§7.1，[Excluding Elements from the Accessibility Tree](https://www.w3.org/TR/wai-aria-1.2/#aria-hidden)，检查于 2026-11-12。
> - 减少非必要运动的用户偏好：W3C Media Queries Level 5，Working Draft（2026-02-19），§12.1，[prefers-reduced-motion](https://www.w3.org/TR/mediaqueries-5/#prefers-reduced-motion)，检查于 2026-11-12。
> - `will-change` 的实现差异、资源消耗与副作用：W3C CSS Will Change Level 1，Candidate Recommendation Draft（2022-05-05），§§1.2、2，[CSS Will Change](https://www.w3.org/TR/css-will-change-1/)，检查于 2026-11-12。
> - 检查未合成动画及原因：Chrome DevTools [Performance features reference](https://developer.chrome.com/docs/devtools/performance/reference)，View animations 一节，检查于 2026-11-12。
## 18. JavaScript 的值有哪些类型，“相等”又有几种？

报表页收到同一行的两次响应。页面要保留有效的零金额，把重试结果归到原来那一行，再判断哪些字段变了。这三个决定分别需要区分值的转换、对象的身份和数据的内容。

### 案例：同一行数据到了两次

用户打开报表页 `/reports/42?sort=recent#summary`，请求代码保存了 May 行 `r-104` 的两份结果。第一次的金额是 `0`，重试后的金额是 `120`，负责人都是 Ada（用户 ID `u-17`）。这里摘出判断所需的字段：

~~~javascript
const owner = { id: "u-17", name: "Ada" };
const first = { id: "r-104", amount: 0, owner };
const retry = {
  id: "r-104",
  amount: 120,
  owner: { id: "u-17", name: "Ada" }, // 第二次响应解析出的新对象
};
~~~

先判断 `first.amount` 有没有值。再看 `first.id` 和 `retry.id` 能否把两次响应归到同一行。最后比较两份数据的内容，包括负责人对象里各字段的值。后几章继续使用这组数据。

### 七种原始类型，其余都是对象

JavaScript 有七种 primitive type (原始类型)，其余的值都是 object (对象)，函数也是对象。

| 类型 | 本章用到的行为 |
|---|---|
| `undefined` | 读取不存在的属性或越界索引的常见结果；也可以显式存进属性 |
| `null` | 显式表示“当前没有对象”；历史原因使 `typeof null` 为 `"object"` |
| `Boolean` | `true` 与 `false` |
| `Number` | IEEE 754 `binary64`（64 位二进制浮点）；包含 `NaN`、正负无穷和 `+0`/`-0` |
| `BigInt` | 任意精度整数；不能直接与 `Number` 混合做算术 |
| `String` | 不可变的 UTF-16 code unit (码元)序列 |
| `Symbol` | 每次 `Symbol()` 都产生一个新的唯一值；`Symbol.for(key)` 从全局注册表取回同一个值；可作属性键 |

对象和原始值的关键区别在“身份”。把对象赋给另一个变量，复制的是指向它的引用，两个变量从此指向同一个对象；修改其中一个看到的属性，另一个也看得到。常说的 reference type (引用类型)只是这条语义的简称：值在内存里放在栈上还是堆上，由引擎决定，语言并不规定。

案例里，`first.owner` 和变量 `owner` 是同一个对象；`retry.owner` 是第二次响应解析出来的另一个对象，只是字段内容相同。

### 真值转换和数值转换是两套规则

`if (value)` 先把值转成真假再决定走哪个分支，这叫真值转换。`Boolean(value)` 和 `!!value` 可以直接观察转换结果。常见的假值是 `false`、`0`、`-0`、`0n`、`""`、`null`、`undefined` 和 `NaN`。空数组、空对象和字符串 `"false"` 都为真。

转成数字是另一套规则：空字符串和 `null` 变成 `0`，`undefined` 变成 `NaN`，带尾随字符的字符串整体变成 `NaN`。

全局 `isNaN` 会先把输入转为数字，所以 `isNaN("x")` 得到 `true`。只想判断传入的值是不是 `NaN` 时，用 `Number.isNaN`。处理表单文本时，可以先显式转换，再检查转换结果。

~~~javascript
Boolean("false");  // true
Boolean([]);       // true
Boolean({});       // true

Number("");        // 0
Number(null);      // 0
Number(undefined); // NaN
Number("12px");    // NaN；parseInt("12px", 10) 才会读出 12

Number.isNaN("x"); // false：不做转换，只认真正的 NaN
isNaN("x");        // true：先把 "x" 转成数字 NaN
~~~

对象转布尔值一律为 `true`，唯一例外是浏览器的历史对象 `document.all`：标准附录为兼容旧网页，规定它转布尔值为 `false`、`typeof` 为 `"undefined"`、`document.all == null` 为 `true`。普通对象不受影响，业务代码不该依赖它。

逻辑运算符 `&&`、`||` 返回的是其中一个操作数，不一定是布尔值：`0 && "x"` 的结果是 `0`，`"" || "默认"` 的结果是 `"默认"`。React 里写 `{count && <List />}` 时页面会显示一个 `0`，原因就在这里，见[一份界面状态该由谁持有？](#39.%20%E4%B8%80%E4%BB%BD%E7%95%8C%E9%9D%A2%E7%8A%B6%E6%80%81%E8%AF%A5%E7%94%B1%E8%B0%81%E6%8C%81%E6%9C%89%EF%BC%9F)。

回到案例，`!first.amount` 为 `true`，所以拿它判断缺失会把合法的零金额也挡掉。若接口只用 `undefined` 表示缺少金额，就比较 `first.amount === undefined`。若 `null` 和 `undefined` 都应回退到默认值，可以用 `??`，见[缺失属性怎样选默认值？](#%E7%BC%BA%E5%A4%B1%E5%B1%9E%E6%80%A7%EF%BC%9A%E5%8F%AF%E9%80%89%E9%93%BE%E3%80%81%E7%A9%BA%E5%80%BC%E5%90%88%E5%B9%B6%E4%B8%8E%E8%A7%A3%E6%9E%84%E9%BB%98%E8%AE%A4%E5%80%BC)。

### == 会先转换，=== 不会

strict equality (严格相等，`===`)不做跨类型转换，类型不同直接为 `false`。loose equality (宽松相等，`==`)在类型不同时按一串规则转换后再比，结果常常出人意料：

~~~javascript
5 == "5";          // true：字符串转成数字
"" == 0;           // true
"0" == false;      // true：两边都转成数字 0
[] == false;       // true：[] 先转成 ""，再转成 0
null == undefined; // true：规范里的特例
null == 0;         // false：与 null 宽松相等的另一种原始类型是 undefined
~~~

以 `[] == false` 为例，`false` 先变成数字 `0`。接着空数组要先转成原始值，默认转换得到空字符串，空字符串再转成数字 `0`。如果比较前已经知道字段该是什么类型，用 `===` 可以省掉这条推导。`value == null` 常用来同时匹配 `null` 和 `undefined`，浏览器的 `document.all` 也会命中这条比较。

比较对象时，两个运算符都只看 identity (身份)：

~~~javascript
first.id === retry.id;       // true：业务字段相同
first === retry;             // false：两个对象
first.owner === retry.owner; // false：内容相同，身份不同
first.owner === owner;       // true：同一个对象
~~~

`id` 相同，说明两条记录描述同一个业务实体；但在语言层面它们是两个对象。“按 `id` 认定同一行”是应用定下的规则，语言不会替你推断。

### 三种相等规则：===、Object.is 与 SameValueZero

除了带转换的 `==`，语言里还有三种不做转换的相等规则。它们对对象都只看身份，差别只在 `NaN` 和带符号的零上：

| 规则 | `NaN` 与自身 | `+0` 与 `-0` | 对象 | 谁在用 |
|---|---|---|---|---|
| IsStrictlyEqual (严格相等) | 不等 | 相等 | 按身份 | `===`、`!==`；数组 `indexOf`、`lastIndexOf`；`switch` 的 `case` 匹配 |
| SameValue (同值) | 相等 | 不等 | 按身份 | `Object.is`；React 判断 state 是否变化、依赖是否变化 |
| SameValueZero (同值零) | 相等 | 相等 | 按身份 | `Map` 的键、`Set` 的成员、数组 `includes` |

~~~javascript
NaN === NaN;                      // false
Object.is(NaN, NaN);              // true
Object.is(+0, -0);                // false
+0 === -0;                        // true

[NaN].indexOf(NaN);               // -1：indexOf 用 ===
[NaN].includes(NaN);              // true：includes 用 SameValueZero
new Set([NaN, NaN, -0, +0]).size; // 2：一个 NaN，一个 0
~~~

在这三条规则中，只有 `===` 比较两个 `NaN` 会得到 `false`，只有 `Object.is` 把 `+0` 和 `-0` 当作不同的值。用 `indexOf` 找 `NaN` 会得 `-1`，用 `Set` 则能把两个 `NaN` 合成一个成员。

三种规则也都会把原地修改前后的对象识别为同一个对象。这条规则会用在 [React 的状态比较](#37.%20React%20%E6%80%8E%E6%A0%B7%E6%8A%8A%E4%B8%80%E6%AC%A1%E7%94%A8%E6%88%B7%E6%93%8D%E4%BD%9C%E5%8F%98%E6%88%90%E7%95%8C%E9%9D%A2%E6%9B%B4%E6%96%B0%EF%BC%9F)和 [Map、Set 的键与成员比较](#22.%20%E6%95%B0%E7%BB%84%E3%80%81Map%E3%80%81Set%20%E5%92%8C%E6%99%AE%E9%80%9A%E5%AF%B9%E8%B1%A1%E6%80%8E%E6%A0%B7%E9%80%89%EF%BC%8C%E7%A9%BA%E4%BD%8D%E5%92%8C%E5%8E%BB%E9%87%8D%E6%9C%89%E5%93%AA%E4%BA%9B%E5%9D%91%EF%BC%9F)中。

### 浮点数比较要先定容差

`Number` 是二进制浮点数，`0.1`、`0.2` 这类十进制小数大多不能用有限位二进制精确表示，相加后会带上舍入误差：

~~~javascript
0.1 + 0.2;                           // 0.30000000000000004
0.1 + 0.2 === 0.3;                   // false
Math.abs((0.1 + 0.2) - 0.3);         // 5.551115123125783e-17
Math.abs((0.1 + 0.2) - 0.3) < 1e-12; // true：对这个量级的数成立
~~~

容差要按领域定：数值量级、业务能接受的误差和舍入规则共同决定它，没有对所有场景都成立的固定 epsilon (误差容限)。`Number.EPSILON`（约 `2.22e-16`）只是 `1` 附近相邻两个浮点数的间距，数值变大后间距随之变大，它不是通用容差。

容差适合近似数值。对账金额需要按最小单位精确比较，用容差可能把业务上不同的值判成相同。币种规则允许时，可以让金额从输入起就按整数分记账。`0.10` 元和 `0.20` 元对应 `10` 分和 `20` 分，整数相加恰好是 `30` 分。要保证相邻整数都可区分，数值和中间结果都应在 `Number.MAX_SAFE_INTEGER`（2⁵³ − 1 = 9007199254740991）的安全范围内，超出时用 `BigInt` 或明确舍入规则的十进制库。

### 变量保存引用：赋值顺序与传参

金额这样的原始值可以直接比较。要解释两份行数据为什么有时共享同一个 `owner`，还要看赋值和传参怎样让两个名称指向同一个对象。先用只有一个字段的小对象把这条路径走清楚。

第一个是连续赋值。属性赋值先确定左边要写哪个对象的哪个属性，再求右边的值；右边即使让变量改指别处，已经确定的写入位置也不变：

~~~javascript
let a = { n: 1 };
const b = a;
a.x = a = { n: 2 };

a.x; // undefined
b.x; // { n: 2 }：写入落在先前记下的旧对象上
~~~

设旧对象为 A、新对象为 B。先记下左边的位置 `A.x`。再计算右边的 `a = { n: 2 }`，这次赋值让 `a` 指向 B，赋值表达式的值也就是 B。最后把 B 写进先前记下的 `A.x`。所以 `b.x` 能找到 B，而 `a.x` 是在 B 自身上找 `x`。

![赋值顺序：先记录旧对象的 x 属性位置，再把新对象写入该位置](../../frontend/javascript/resources/javascript-types-assignment-order.svg)

*图：左侧求值时固定写入位置；表达式结束后，`a` 指向新对象 B，`b` 仍指向旧对象 A，且 `A.x` 指向 B。*

第二个是函数传参。JavaScript 一律按值传递：形参拿到实参值的副本。实参是原始值时，修改形参不影响调用方；实参是对象时，副本是同一个引用，所以改属性对调用方可见，但给形参重新赋一个对象，调用方的变量不会改指。

~~~javascript
function update(count, profile) {
  count += 1;
  profile.name = "Grace";            // 改的是调用方也指向的那个对象
  profile = { name: "Replacement" }; // 只让形参改指，调用方不受影响
}

let count = 1;
const profile = { name: "Ada" };
update(count, profile);
count;        // 1
profile.name; // "Grace"
~~~

这也是浅复制会共享嵌套对象的原因：新数组或新记录里装的仍是原来那些对象的引用，见[复制一个对象到底复制了什么？](#23.%20%E5%A4%8D%E5%88%B6%E4%B8%80%E4%B8%AA%E5%AF%B9%E8%B1%A1%E5%88%B0%E5%BA%95%E5%A4%8D%E5%88%B6%E4%BA%86%E4%BB%80%E4%B9%88%EF%BC%9F)。

### 类型检查各回答什么

几种常见检查各自只回答一个窄问题：

- `typeof` 适合区分原始值和函数：`typeof 1n` 为 `"bigint"`，`typeof (() => {})` 为 `"function"`；但 `typeof null` 是 `"object"`，数组也是 `"object"`。
- `value instanceof C` 通常沿对象的继承链找 `C.prototype`，用于确认一段构造关系。可以把原型先理解为对象指向的共享成员表，详见[属性怎样沿原型链读取？](#%E8%AF%BB%E5%8F%96%EF%BC%9A%E5%85%88%E6%9F%A5%E8%87%AA%E6%9C%89%E5%B1%9E%E6%80%A7%EF%BC%8C%E5%86%8D%E6%B2%BF%E5%8E%9F%E5%9E%8B%E9%93%BE)。`Symbol.hasInstance` 可以改写这项检查。
- 只问“这个值是否为数组”时，用 `Array.isArray(value)`。例如 iframe 可以有另一套全局对象和内建构造器，这样的一套环境叫 realm (执行域)。框内数组的继承链经过它自己的 `Array.prototype`，所以在框外用 `instanceof Array` 可能返回 `false`。
- `Object.prototype.toString.call(value)` 给出 `"[object Array]"` 这类内建标签，但 `Symbol.toStringTag` 可以伪造它：

~~~javascript
const misleading = { [Symbol.toStringTag]: "Array" };
Object.prototype.toString.call(misleading); // "[object Array]"，但它不是数组
~~~

这些检查都证明不了“这个值具有程序需要的形状”。处理响应、存储这类外部数据时，应按需要的形状逐项检查，见[TypeScript 能保证什么，外部数据又该怎样验证？](#34.%20TypeScript%20%E8%83%BD%E4%BF%9D%E8%AF%81%E4%BB%80%E4%B9%88%EF%BC%8C%E5%A4%96%E9%83%A8%E6%95%B0%E6%8D%AE%E5%8F%88%E8%AF%A5%E6%80%8E%E6%A0%B7%E9%AA%8C%E8%AF%81%EF%BC%9F)。

### 结构相等：先写契约再比较

两个 `owner` 的身份不同，`id` 和 `name` 却都没变。若两份记录只有几个固定字段，逐个比较就能告诉页面哪些值变了。比较嵌套数据也沿用这个问题：这一层有哪些字段，字段值又是否相同？写通用遍历之前，先约定键的顺序、缺字段和特殊值怎么算。

把两份数据转成 JSON 文本再比较，省去了逐层访问字段，却沿用了 JSON 的取舍。它能区分键写入的顺序，却会把 `{ amount: undefined }` 和 `{}` 都写成 `"{}"`。`-0` 会写成 `0`，`NaN` 会写成 `null`。

~~~javascript
JSON.stringify({ a: 1, b: 2 }) === JSON.stringify({ b: 2, a: 1 }); // false
JSON.stringify({ amount: undefined }) === JSON.stringify({});    // true
JSON.stringify({ amount: -0 }) === JSON.stringify({ amount: 0 }); // true
~~~

若业务关心这些差异，可以递归比较键和值。与逐字段写条件相比，它能统一处理嵌套结构，代价是遍历时要限定输入类型、深度和循环关系。

下面的教学实现把对象看成一层层字段。先用 `Object.keys` 找对象自己保存、允许被列举的字符串键，再比较这些键上的值。像数组 `[,]` 的索引 `0` 上没有字段，这和 `[undefined]` 在索引 `0` 存了值不同。属性也可能通过 getter 执行代码来算值，本例只接受直接保存值的数据属性。对这些术语的完整解释见[对象章的属性查找与描述符](#%E8%AF%BB%E5%8F%96%EF%BC%9A%E5%85%88%E6%9F%A5%E8%87%AA%E6%9C%89%E5%B1%9E%E6%80%A7%EF%BC%8C%E5%86%8D%E6%B2%BF%E5%8E%9F%E5%9E%8B%E9%93%BE)。

教学实现针对接口返回值、筛选条件这类纯数据，比较契约如下。

- **整体形状**：有限、无环的对象图；不同属性可以共享同一个子对象。代码不检测循环，由调用方保证无环。
- **容器**：当前 realm 的普通数组、普通对象或 null 原型对象。只比较自有、可枚举、字符串键的数据属性；对象键的顺序不重要，数组的索引顺序重要；键缺失和“键存在但值为 `undefined`”算不同。数组的 `length` 是不可枚举的自有属性，单独比较。
- **叶子**：`null`、`undefined`、布尔值、字符串或数字，用 `Object.is` 比较。
- **契约之外**：Symbol 键或其他不可枚举属性、访问器、Proxy、函数、BigInt 和 Symbol 值，以及 `Date`、`Map` 等带内部状态的对象。

递归分四步：先区分叶子与容器，叶子直接用 `Object.is`；再确认两边同为数组或同为对象；然后对象比较原型类别、数组比较 `length`；最后比较可枚举自有键的集合，并对每个键的值递归。

> [!example]- 契约内的 deepEqual 教学实现
>
> ~~~javascript
> function isPlainObject(value) {
>   const prototype = Object.getPrototypeOf(value);
>   return prototype === Object.prototype || prototype === null;
> }
>
> function deepEqual(left, right) {
>   const leftIsObject = left !== null && typeof left === "object";
>   const rightIsObject = right !== null && typeof right === "object";
>   if (!leftIsObject || !rightIsObject) {
>     return !leftIsObject && !rightIsObject && Object.is(left, right);
>   }
>
>   const leftIsArray = Array.isArray(left);
>   const rightIsArray = Array.isArray(right);
>   if (leftIsArray !== rightIsArray) return false;
>
>   if (leftIsArray) {
>     if (Object.getPrototypeOf(left) !== Array.prototype ||
>         Object.getPrototypeOf(right) !== Array.prototype) {
>       throw new TypeError("只支持当前 realm 的普通数组");
>     }
>     if (left.length !== right.length) return false;
>   } else {
>     if (!isPlainObject(left) || !isPlainObject(right)) {
>       throw new TypeError("只支持普通对象或 null 原型对象");
>     }
>     if (Object.getPrototypeOf(left) !== Object.getPrototypeOf(right)) {
>       return false;
>     }
>   }
>
>   if (Object.is(left, right)) return true;
>
>   const leftKeys = Object.keys(left);
>   const rightKeys = Object.keys(right);
>   if (leftKeys.length !== rightKeys.length) return false;
>
>   for (const key of leftKeys) {
>     if (!Object.hasOwn(right, key)) return false;
>
>     const leftDescriptor = Object.getOwnPropertyDescriptor(left, key);
>     const rightDescriptor = Object.getOwnPropertyDescriptor(right, key);
>     if (!Object.hasOwn(leftDescriptor, "value") ||
>         !Object.hasOwn(rightDescriptor, "value")) {
>       throw new TypeError("只支持数据属性");
>     }
>     if (!deepEqual(leftDescriptor.value, rightDescriptor.value)) {
>       return false;
>     }
>   }
>   return true;
> }
> ~~~

遍历到某个键时，`Object.getOwnPropertyDescriptor` 先取得属性的定义，`descriptor.value` 再读出定义中直接存的值。这样遇到访问器会在检查处拒绝，无需执行 getter。比较也可能提前结束，例如两边是同一个对象时，类别检查之后便可判定相等，因此代码只比较符合契约的输入。

| 输入 | 差异 | 结果 |
| --- | --- | --- |
| `{ a: 1, b: 2 }` 与 `{ b: 2, a: 1 }` | 只有键的插入顺序不同 | `true` |
| `{ amount: undefined }` 与 `{}` | 一边缺少自有键 | `false` |
| `[]` 与 `[,]` | `length` 分别为 0 和 1 | `false` |
| `[,]` 与 `[undefined]` | 前者索引 0 是空位，后者有自有元素 | `false` |
| `[1, 2]` 与 `[2, 1]` | 索引顺序不同 | `false` |
| `{ value: NaN }` 与 `{ value: NaN }` | `Object.is(NaN, NaN)` | `true` |
| `{ value: -0 }` 与 `{ value: +0 }` | `Object.is(-0, +0)` | `false` |
| `{}` 与 `Object.create(null)` | 自有键相同，原型类别不同 | `false` |
| 左边两个属性共享同一子对象，右边各存一份等值副本 | 只比值，不比共享关系 | `true` |
| 两个不同的 `new Date(0)` | `Date` 在契约之外 | 抛 `TypeError` |

回到案例，先比较两份 `owner` 的 `id` 和 `name`，两个字段都相等。比较整行时走到 `amount`，这里就得到 `false`。

~~~javascript
deepEqual(first.owner, retry.owner); // true：两个对象，内容相同
deepEqual(first, retry);             // false：amount 一个是 0，一个是 120
first.id === retry.id;               // true：按业务规则是同一行
~~~

所以“同一行”和“内容相同”是两个问题：按 `id` 认定同一行，再按契约比较内容，才能知道重试带来了哪些变化。

这份契约依赖调用方提供可信的纯数据，例如刚由 `JSON.parse` 得到的值。原型检查证明不了对象是纯数据：把一个 `Date` 的原型改成 `Object.prototype`，它就能混过检查。递归深度还受调用栈限制，过深的对象图会栈溢出。

### 从值到属性

页面已经能按 `id` 找到要更新的行，也能解释为什么金额从 `0` 变到 `120`，负责人内容却没变。这些判断都从读取 `first.amount`、`first.owner` 开始。下一章用同一批数据继续追踪：读取的值从哪里来，写入又落在哪个对象上？见[对象的属性读写规则](#19.%20%E8%AF%BB%E5%86%99%E4%B8%80%E4%B8%AA%E5%B1%9E%E6%80%A7%E6%97%B6%EF%BC%8CJavaScript%20%E6%B2%BF%E4%BB%80%E4%B9%88%E8%A7%84%E5%88%99%E6%9F%A5%E6%89%BE%E3%80%81%E8%90%BD%E5%9C%A8%E5%93%AA%E9%87%8C%EF%BC%9F)。

> [!info]- 来源
> - 七种原始类型、`Number` 的 binary64 表示、对象与引用语义（“七种原始类型，其余都是对象”“浮点数比较要先定容差”）：[ECMAScript 2026 §6.1 ECMAScript Language Types](https://tc39.es/ecma262/2026/multipage/ecmascript-data-types-and-values.html)；安全整数上限：[§21.1.2.6 Number.MAX_SAFE_INTEGER](https://tc39.es/ecma262/2026/multipage/numbers-and-dates.html#sec-number.max_safe_integer)、[§21.1.2.1 Number.EPSILON](https://tc39.es/ecma262/2026/multipage/numbers-and-dates.html#sec-number.epsilon)。
> - 真值转换与数值转换（“真值转换和数值转换是两套规则”）：[ECMAScript 2026 §7.1.2 ToBoolean、§7.1.4 ToNumber](https://tc39.es/ecma262/2026/multipage/abstract-operations.html)；`Number.isNaN` 与全局 `isNaN`：[§21.1.2.4](https://tc39.es/ecma262/2026/multipage/numbers-and-dates.html#sec-number.isnan)、[§19.2.3 isNaN](https://tc39.es/ecma262/2026/multipage/global-object.html#sec-isnan-number)；`&&`、`||` 返回操作数：[§13.13 Binary Logical Operators](https://tc39.es/ecma262/2026/multipage/ecmascript-language-expressions.html#sec-binary-logical-operators)。
> - `document.all` 的历史例外：[ECMAScript 2026 Annex B IsHTMLDDA internal slot](https://tc39.es/ecma262/2026/multipage/additional-ecmascript-features-for-web-browsers.html#sec-IsHTMLDDA-internal-slot)。
> - 宽松相等、严格相等、SameValue、SameValueZero（“== 会先转换，=== 不会”“三种相等规则”）：[ECMAScript 2026 §7.2.9 SameValue、§7.2.10 SameValueZero、§7.2.13 IsLooselyEqual、§7.2.14 IsStrictlyEqual](https://tc39.es/ecma262/2026/multipage/abstract-operations.html)，访问于 2026-11-12；`indexOf` 与 `includes` 的比较规则：[§23.1.3.17 Array.prototype.indexOf](https://tc39.es/ecma262/2026/multipage/indexed-collections.html#sec-array.prototype.indexof)、[§23.1.3.16 Array.prototype.includes](https://tc39.es/ecma262/2026/multipage/indexed-collections.html#sec-array.prototype.includes)；`switch` 匹配：[CaseClauseIsSelected](https://tc39.es/ecma262/2026/multipage/ecmascript-language-statements-and-declarations.html#sec-runtime-semantics-caseclauseisselected)；`Map`/`Set` 使用 SameValueZero：[§24.1–24.2 Keyed Collections](https://tc39.es/ecma262/2026/multipage/keyed-collections.html)。
> - 空数组转为原始值的步骤见 [ECMAScript 2026 ToPrimitive](https://tc39.es/ecma262/2026/multipage/abstract-operations.html#sec-toprimitive) 和 [Array.prototype.toString](https://tc39.es/ecma262/2026/multipage/indexed-collections.html#sec-array.prototype.tostring)。
> - React 用 `Object.is` 判断新 state 是否与当前 state 相同并跳过重渲染（“三种相等规则”表中“谁在用”一列）：[React 文档 useState — Caveats](https://react.dev/reference/react/useState)；依赖逐项用 `Object.is` 比较：[React 文档 useEffect — Parameters](https://react.dev/reference/react/useEffect)，访问于 2026-11-26；React 条件渲染中 `0` 会被渲染（“真值转换”一节）：[React 文档 Conditional Rendering](https://react.dev/learn/conditional-rendering)，访问于 2026-11-06。
> - 赋值先求左侧引用、再求右侧值并写回（“变量保存引用”）：[ECMAScript 2026 §13.15.2 Assignment Operators — Runtime Semantics](https://tc39.es/ecma262/2026/multipage/ecmascript-language-expressions.html#sec-assignment-operators-runtime-semantics-evaluation)，访问于 2026-11-12。
> - `instanceof` 与 `Object.prototype.toString` 的检查行为（“类型检查各回答什么”）：[ECMAScript 2026 §13.10.2 InstanceofOperator](https://tc39.es/ecma262/2026/multipage/ecmascript-language-expressions.html#sec-instanceofoperator)、[§20.1.3.6 Object.prototype.toString](https://tc39.es/ecma262/2026/multipage/fundamental-objects.html#sec-object.prototype.tostring)；`Array.isArray`：[§23.1.2.3](https://tc39.es/ecma262/2026/multipage/indexed-collections.html#sec-array.isarray)。
> - 教学 `deepEqual` 用到的属性描述符、数组 `length` 与自有性检查（“结构相等”）：[ECMAScript 2026 OrdinaryGetOwnProperty](https://tc39.es/ecma262/2026/multipage/ordinary-and-exotic-objects-behaviours.html#sec-ordinarygetownproperty)、[Array Exotic Objects](https://tc39.es/ecma262/2026/multipage/ordinary-and-exotic-objects-behaviours.html#sec-array-exotic-objects)、[Object.hasOwn](https://tc39.es/ecma262/2026/multipage/fundamental-objects.html#sec-object.hasown)、[数组实例的 length](https://tc39.es/ecma262/2026/multipage/indexed-collections.html#sec-properties-of-array-instances-length)，访问于 2026-11-12。比较契约、不支持的类型和“输入必须无环”由本章示例定义。
> - `JSON.stringify` 对 `undefined` 属性、`-0`、`NaN` 与键顺序的处理（“结构相等”）：[ECMAScript 2026 §25.5.4.2 SerializeJSONProperty、§25.5.4.5 SerializeJSONObject](https://tc39.es/ecma262/2026/multipage/structured-data.html#sec-json.stringify)、[§10.1.11.1 OrdinaryOwnPropertyKeys](https://tc39.es/ecma262/2026/multipage/ordinary-and-exotic-objects-behaviours.html#sec-ordinaryownpropertykeys)，访问于 2026-11-12。
> - 本章示例在 Node.js v26.13.1 / V8 14.6.202.34-node.40 复跑，2026-11-26；原稿在 Node.js v26.13.0 下执行于 2026-11-12，`deepEqual` 边界用例原始复演日期 2026-11-09。
## 19. 读写一个属性时，JavaScript 沿什么规则查找、落在哪里？

读 `first.amount` 能直接拿到金额，读 `service.format` 却能拿到另一个对象上共享的方法。两次读取都要先确定键，再查属性在哪个对象上，最后看该属性是直接存值还是交给函数处理。赋值走同一条查找线索，找到属性之后，还得决定值究竟写到哪里。

### 案例：行数据与报表服务

接着用[上一章](#18.%20JavaScript%20%E7%9A%84%E5%80%BC%E6%9C%89%E5%93%AA%E4%BA%9B%E7%B1%BB%E5%9E%8B%EF%BC%8C%E2%80%9C%E7%9B%B8%E7%AD%89%E2%80%9D%E5%8F%88%E6%9C%89%E5%87%A0%E7%A7%8D%EF%BC%9F)的两份 `r-104` 行数据。为了比较“金额是 `0`”和“这个位置没有行”，本章把它们放进 `rows`，索引 `1` 故意留空。各种数组方法遇到这个位置时怎样处理，留到集合章。

~~~javascript
const owner = { id: "u-17", name: "Ada" };
const first = { id: "r-104", amount: 0, owner };
const retry = { id: "r-104", amount: 120, owner: { id: "u-17", name: "Ada" } };
const rows = [first, , retry];
const report = { profile: null, rows };
~~~

页面还用一个报表服务 `ReportService` 生成行标题。每个服务实例有自己的区域前缀，所有实例共用一个格式化方法。读 `service.prefix` 在实例自身就能找到；读 `service.format` 却要到别的对象上找。本章从键开始，沿着这两次读取走一遍。

### 属性键只有字符串和 Symbol

如果用 `dictionary[first]` 和 `dictionary[retry]` 给两个行对象分别记状态，第二次写入会覆盖第一次。问题发生在查找以前：property key (属性键)只能是字符串或 `Symbol`，这两个普通对象默认都转成 `"[object Object]"`。点号写法 `object.key` 直接用字符串 `"key"`。方括号先求出 `expr`，再由 `ToPropertyKey` 把它变成键。

1. 以 string hint (字符串提示)调用 `ToPrimitive`，把值转成原始值。对象若定义了可调用的 `Symbol.toPrimitive`，就以 `"string"` 为参数调用它，返回对象则抛 `TypeError`；若该属性是 `null`/`undefined` 以外的不可调用值，也抛 `TypeError`。没有定义时依次尝试 `toString`、`valueOf`，取第一个返回的原始值；都不返回原始值则抛 `TypeError`。
2. 得到 `Symbol` 就原样作为键，其他原始值转成字符串。

所以“对象作键时调用 `toString`”只是默认情况，钩子可以改变结果。

| 键表达式 | `ToPrimitive` 的结果 | 最终属性键 |
|---|---|---|
| `123` | 数值 `123` | 字符串 `"123"` |
| `accountKey`（钩子返回 `"account"`） | 字符串 `"account"` | 字符串 `"account"` |
| `symbolKey`（钩子返回一个 Symbol） | `Symbol("account")` | 同一个 Symbol |
| `first`、`retry` | 都是继承来的 `toString` 给出的 `"[object Object]"` | 同一个字符串键，后写覆盖先写 |
| `Object.create(null)` | 没有 `toString`、`valueOf` 可用 | 抛 `TypeError` |

~~~javascript
const dictionary = {};
dictionary[123] = "number key";
dictionary["123"]; // "number key"

const accountKey = {
  [Symbol.toPrimitive](hint) {
    console.log(hint); // "string"
    return "account";
  },
};
dictionary[accountKey] = "Ada";
dictionary.account; // "Ada"

const symbol = Symbol("account");
const symbolKey = {
  [Symbol.toPrimitive](hint) {
    return symbol;
  },
};
dictionary[symbolKey] = "symbol key";
dictionary[symbol]; // "symbol key"：Symbol 被保留为键

dictionary[first] = "first object";
dictionary[retry] = "retry object";
dictionary["[object Object]"]; // "retry object"：两条记录撞在同一个键上
~~~

最后两行是用普通对象按记录建索引时的典型错误。键要保持对象身份、要区分数字 `7` 和字符串 `"7"`，或者需要任意类型的键时，应改用 `Map`，见[数组、Map、Set 和普通对象怎样选，空位和去重有哪些坑？](#22.%20%E6%95%B0%E7%BB%84%E3%80%81Map%E3%80%81Set%20%E5%92%8C%E6%99%AE%E9%80%9A%E5%AF%B9%E8%B1%A1%E6%80%8E%E6%A0%B7%E9%80%89%EF%BC%8C%E7%A9%BA%E4%BD%8D%E5%92%8C%E5%8E%BB%E9%87%8D%E6%9C%89%E5%93%AA%E4%BA%9B%E5%9D%91%EF%BC%9F)。

### 读取：先查自有属性，再沿原型链

普通对象用内部链接 `[[Prototype]]` 指向可继续查找的对象，链接到 `null` 就到末端。这些链接组成 prototype chain (原型链)。查到一个属性时，会拿到它的 property descriptor (属性描述符)，其中记录存的是哪个值，或读写时要调用什么函数。读取 `object.key` 按下面的顺序进行。

1. 先在 `object` 自身找这个键的描述符。
2. 没有找到，就沿 `[[Prototype]]` 到下一个对象继续找，直到命中或到达 `null`。
3. 命中 data descriptor (数据描述符)时返回它的 `value`，值也可以是函数；命中 accessor descriptor (访问器描述符)时，调用它的 getter (读取器)，没有 getter 就得到 `undefined`。
4. 到达 `null` 仍未找到，结果是 `undefined`。

继承不是拷贝：对象只保存自己的属性，继承来的成员每次读取都要重新查找。

拿下面的 `record` 来看，`title` 存在 `record` 自己身上，`kind` 则是沿链找到的。要区分这两种来源，可以问键是否在对象自身，也可以问整条链上是否有这个键。

~~~javascript
const base = { kind: "report" };
const record = Object.create(base); // record.[[Prototype]] 是 base
record.title = "May report";
const marker = Symbol("reviewed");
record[marker] = true;

Object.hasOwn(record, "title");          // true：自有属性
Object.hasOwn(record, "kind");           // false：kind 在 base 上
"kind" in record;                        // true：in 会沿原型链查
record.kind;                             // "report"
record.missing;                          // undefined：查到链末端也没有
Object.hasOwn(record, marker);           // true：Symbol 也是键
Object.getPrototypeOf(record) === base;  // true
~~~

`Object.hasOwn(object, key)` 只查对象自身，`key in object` 还会检查继承属性。即使读取结果是 `undefined`，键仍可能存在。旧环境可用 `Object.prototype.hasOwnProperty.call(object, key)` 做自有性检查，直接调用对象上的同名方法可能拿到另一个字段。读写原型用 `Object.getPrototypeOf` 和 `Object.setPrototypeOf`。`__proto__` 访问器是规范标为遗留的可选特性。

### 访问器以最初的接收者为 this

下面用独立的 `profile` 小例子看查找与执行怎样衔接。若要把 `_name` 公开给调用方，另存一个 `name` 字段会让每次修改都得维护两份值。访问器允许调用方继续读写 `name`，实际的值只存在 `_name`。读 `guestProfile.name` 时会在 `profile` 上找到 getter，但执行它时的 `this` 仍是最初被访问的 `guestProfile`。这个对象称为 receiver (接收者)，setter (设置器)同样收到它。

~~~javascript
const profile = { _name: "John" };
Object.defineProperty(profile, "name", {
  get() { return this._name; },
  set(value) { this._name = value; },
  enumerable: true,
  configurable: true,
});

const guestProfile = Object.create(profile);

guestProfile.name;
// "John"：在 profile 上找到 getter，this 是 guestProfile；
// guestProfile 自身没有 _name，于是沿链读到 profile._name。

guestProfile.name = "Jo";
// 在 profile 上找到 setter，this 仍是 guestProfile；
// setter 里的 this._name = value 在 guestProfile 上新建 _name。

[profile.name, guestProfile.name,
  Object.hasOwn(guestProfile, "name"),
  Object.hasOwn(guestProfile, "_name")];
// ["John", "Jo", false, true]
~~~

setter 里那次 `this._name = value` 为什么新建了属性而没有改 `profile._name`，是下面“赋值的三种结局”里的第二种。访问器是会执行的代码：读取可能有副作用或抛错；只有 getter、没有 setter 的属性不能用普通赋值改变。`this` 怎样由调用形式决定，见[函数里的变量和 this 从哪来？](#24.%20%E5%87%BD%E6%95%B0%E9%87%8C%E7%9A%84%E5%8F%98%E9%87%8F%E5%92%8C%20this%20%E4%BB%8E%E5%93%AA%E6%9D%A5%EF%BC%9F)。

### 实例状态放实例，共享方法放原型

回到报表页，Sales 服务要把 May 行格式化成 `Sales/daily: May report #1`。前缀 `Sales` 和计数要各实例独立，拼出标题的规则可以共享。于是实例保存前缀和自己的 `onReport`，后者用 closure (闭包)记住创建它时的标签和计数。实例通过原型找到共用的 `format`，调用时把自己作为 `this` 传进去。下面只提供格式化需要的行字段 `label`。

~~~javascript
function makeReportHandler(tag) {
  let calls = 0;
  return function onReport(row) {
    "use strict";
    calls += 1;
    return this.format(row, tag, calls);
  };
}

function ReportService(prefix) {
  this.prefix = prefix;                       // 每个实例各自持有
  this.onReport = makeReportHandler("daily"); // 每个实例各自一个闭包
}

ReportService.prototype.format = function (row, tag, sequence) {
  return this.prefix + "/" + tag + ": " + row.label + " #" + sequence;
};

const service = new ReportService("Sales");
service.onReport({ label: "May report" }); // "Sales/daily: May report #1"
service.onReport({ label: "May report" }); // "Sales/daily: May report #2"
Object.hasOwn(service, "format");                           // false
Object.hasOwn(ReportService.prototype, "format");           // true
Object.getPrototypeOf(service) === ReportService.prototype; // true
~~~

调用 `service.onReport(...)` 时，先在实例上找到自己的处理器；处理器读 `this.format`，在 `service` 上没找到，沿 `[[Prototype]]` 在 `ReportService.prototype` 上命中；共享函数再以 `service` 为 `this` 读 `this.prefix`，取到实例自己的 `"Sales"`。

这里同时出现了两种名字相近的“原型”：

- 对象的内部链接 `[[Prototype]]`：属性查找沿它进行。函数本身也是对象，它自己的链通常是 `Function.prototype` → `Object.prototype` → `null`。
- 函数对象上的普通属性 `prototype`：在本例构造时，把 `ReportService.prototype` 指向的对象接到实例的 `[[Prototype]]`。此后 `service` 查找 `format` 会经过这个共享对象。

![实例的属性查找链与构造函数自身的继承链](../../frontend/javascript/resources/objects-functions-and-prototypes-prototype-links.svg)

*上两行比较从实例与从构造函数出发查属性时各走哪条链。下方的虚线把构造时读到的 `ReportService.prototype` 接到实例的 `[[Prototype]]`，两边指向同一个对象。原型无法直接采用时的回退规则见 [new 怎样选原型？](#%E5%8E%9F%E5%9E%8B%E5%8F%96%E8%87%AA%20newTarget.prototype)*

两种关系分开后，修改原型的后果就能推出来：

- **在原型对象上增改方法**：所有能沿链查到它的实例立刻看到变化；实例若有同名自有属性，查找在实例处停下，原型方法被遮蔽。
- **把函数的 `prototype` 换成另一个对象**：已创建的实例仍连着旧原型，之后 `new` 出的实例才采用新对象。下面的新原型是字面量，查找 `constructor` 会越过它，到 `Object.prototype` 上取到 `Object`。

~~~javascript
function Service() {}
const before = new Service();
const oldPrototype = Service.prototype;
Service.prototype = { format() { return "new"; } };
const after = new Service();

Object.getPrototypeOf(before) === oldPrototype;      // true：旧实例不迁移
Object.getPrototypeOf(after) === Service.prototype;  // true
before.constructor === Service;                      // true
after.constructor === Object;                       // true：沿新原型继续查找
~~~

`class` 语法沿用同一套布局：公开实例字段在每个新实例上创建自有属性；公开的非静态方法和访问器放在类的 `prototype` 上；`static` 成员是构造函数自身的属性。

~~~javascript
class User {
  label = "member";
  get displayLabel() { return this.label; }
  greet() { return "Hi"; }
  static category = "account";
}

const user = new User();
Object.hasOwn(user, "label");                               // true：实例字段
Object.hasOwn(user, "greet");                               // false：方法在原型上
Object.hasOwn(Object.getPrototypeOf(user), "displayLabel"); // true
Object.hasOwn(User, "category");                            // true：静态属性
~~~

是否能 `new` 要看函数的构造能力。哪些函数能构造、目标怎样选定，见 [new 一个对象时发生了什么？](#20.%20new%20%E4%B8%80%E4%B8%AA%E5%AF%B9%E8%B1%A1%E6%97%B6%E5%8F%91%E7%94%9F%E4%BA%86%E4%BB%80%E4%B9%88%EF%BC%9F)

### 描述符的字段、默认值与切换

查找只决定找到哪个属性。只要存一个可改的普通字段，字面量或赋值就够了。缓存中的标识符若需要禁止覆盖，普通赋值建出的字段仍可写。用 `Object.defineProperty` 可指定哪些操作被允许，同时要留意新建和修改已有属性时默认标记不同。

| 字段 | 属于 | 作用 |
|---|---|---|
| `value`、`writable` | 数据描述符 | 保存的值；普通赋值能否改它 |
| `get`、`set` | 访问器描述符 | 读取、写入时调用的函数；未提供的相当于 `undefined` |
| `enumerable` | 两类共有 | 是否出现在 `Object.keys`、`for...in` 等枚举里 |
| `configurable` | 两类共有 | 能否删除、切换属性类型或重新配置描述符 |

默认值取决于创建方式：对象字面量和普通赋值创建的数据属性，三个标记（`writable`、`enumerable`、`configurable`）都是 `true`；用 `Object.defineProperty` 新建属性时，没给出的标记都是 `false`。

更新已有属性时，没给出的同类字段保持原值。在数据属性和访问器属性之间切换要求属性可配置；切换时旧类型专有的字段被去掉，新类型专有的字段按默认值补齐，共有的 `enumerable`、`configurable` 没给出就保持原值：

~~~javascript
const demo = {};
Object.defineProperty(demo, "item", {
  value: 1, writable: true, enumerable: true, configurable: true,
});

Object.defineProperty(demo, "item", { value: 2 });
Object.getOwnPropertyDescriptor(demo, "item");
// { value: 2, writable: true, enumerable: true, configurable: true }：只改了 value

Object.defineProperty(demo, "item", { get() { return 3; } });
Object.getOwnPropertyDescriptor(demo, "item");
// { get, set: undefined, enumerable: true, configurable: true }：value、writable 被去掉

Object.defineProperty(demo, "item", { value: 4 });
Object.getOwnPropertyDescriptor(demo, "item");
// { value: 4, writable: false, enumerable: true, configurable: true }：
// 切回数据属性，新补的 writable 取默认值 false

Object.defineProperty(demo, "fresh", { value: 1 });
Object.getOwnPropertyDescriptor(demo, "fresh");
// { value: 1, writable: false, enumerable: false, configurable: false }
~~~

不可配置的数据属性如果仍可写，可以更新值，也可以把 `writable` 从 `true` 改成 `false`。下一节用查到的描述符来决定普通赋值的结果。

### 赋值的三种结局

赋值 `object.key = value` 和读取一样沿原型链找同名属性，但找到之后的处理不同：

1. **找到 setter**：以最初被赋值的对象为 `this` 调用它。setter 自己决定改哪份状态，所以“给属性赋值”不一定等于“写同名字段”。
2. **没找到，或找到的是可写的数据属性**：在被赋值的对象自身新建（或更新）一个数据属性，原型上的同名属性不变。对象不可扩展时，新建会失败。
3. **找到不可写的数据属性，或找到没有 setter 的访问器**：赋值失败。这两种描述符即使来自原型，也会挡住在接收者上新建同名属性的写入。

前面给 `guestProfile.name` 赋值，外层命中结局 1，调用继承来的 setter。setter 中的 `this._name = value` 是一次新的赋值，命中原型上的可写数据属性，按结局 2 在 `guestProfile` 创建自己的 `_name`。

~~~javascript
const defaults = { mode: "shared" };
const localSettings = Object.create(defaults);
localSettings.mode = "local"; // 结局 2

[defaults.mode, localSettings.mode, Object.hasOwn(localSettings, "mode")];
// ["shared", "local", true]

const lockedDefaults = {};
Object.defineProperty(lockedDefaults, "mode", { value: "fixed" }); // 默认不可写
const lockedSettings = Object.create(lockedDefaults);
Reflect.set(lockedSettings, "mode", "changed"); // false：结局 3
lockedSettings.mode;                            // "fixed"
~~~

写入被拒绝时，strict mode (严格模式)中的普通赋值抛 `TypeError`，非严格代码静默失败。`Reflect.set` 以布尔值报告这类写入是否成功。

结局 2 产生的自有属性会遮住原型上的同名属性；删除它后，查找重新落回原型。下面用同一个 `value` 比较三处存放位置。`new` 运行函数体时，`Example.value = ...` 改写函数自身，`this.value = ...` 则在新实例写入。实例的原型链经过 `Example.prototype`，因此删除自有属性后取到的是返回 `3` 的原型方法。

~~~javascript
function Example() {
  Example.value = function () { return 1; };
  this.value = function () { return 2; };
}
Example.prototype.value = function () { return 3; };
Example.value = function () { return 4; };

Example.value();   // 4
const instance = new Example();
instance.value();  // 2：实例自有属性遮住原型方法
delete instance.value;
instance.value();  // 3：遮蔽属性删掉后，查找回到原型
Example.value();   // 1：构造函数体改写了函数对象自己的静态属性
~~~

### 列举与复制属性：keys、entries、assign 与展开

已知要读哪几个键时，逐个读取即可。要遍历一条记录的字段，直接用 `for...in` 还可能读到原型上可枚举的 `kind`，每次都要筛自有键。常用对象 API 把筛选规则放在方法里，可按是否需要值、Symbol 或不可枚举字段来选。

- `Object.keys`、`Object.values`、`Object.entries` 选同一批属性：自有、可枚举、字符串键，不含 Symbol 键。`keys` 只列键；`values`、`entries` 要读值，可能触发 getter。
- `for...in` 还会遍历继承来的可枚举字符串键，不适合遍历对象数据或数组。
- 要 Symbol 键用 `Object.getOwnPropertySymbols`，要全部自有键用 `Reflect.ownKeys`。

普通对象的自有键按三组排列。array index (数组索引，即 0 到 2³² − 2 所对应的规范整数字符串)先按数值升序排列，接着是按创建顺序排列的其他字符串键，最后是按创建顺序排列的 Symbol 键。`Object.keys` 只从前两组取可枚举的键。`Proxy` 和特殊对象的顺序可能不同。

~~~javascript
const record = { name: "Ada", age: 36 };
Object.entries(record); // [["name", "Ada"], ["age", 36]]

const keyOrder = {};
keyOrder.z = "created first";
keyOrder["4294967296"] = "2^32，不是数组索引";
keyOrder["4294967295"] = "2^32 − 1，比最大数组索引大 1";
keyOrder["10"] = "index";
keyOrder["2"] = "index";
Object.keys(keyOrder);
// ["2", "10", "z", "4294967296", "4294967295"]
~~~

`"2"` 和 `"10"` 是数组索引，按数值排在最前；其余三个键按创建顺序排列，`"4294967296"` 和 `"4294967295"` 虽然像数字，却超出了数组索引范围。

如果要把新设置写回现有对象，并让持有该对象的代码看到变化，可以赋值或用 `Object.assign`。需要保留原配置供其他调用方使用时，直接写目标就会改到它们持有的那份。对象展开把同一批键写进新对象，两种写法都只复制一层：

- `Object.assign(target, ...sources)` 把各来源的自有可枚举属性（字符串键和 Symbol 键）赋值到已有的 `target` 上，修改并返回 `target`；后面的来源覆盖前面的。读取来源可能触发 getter，写入 `target` 走普通赋值，可能触发 setter。
- 对象展开 `{ ...source }` 同样会读取来源并触发 getter。它把读到的值直接定义成新对象的数据属性，因此避开了目标上的 setter。

~~~javascript
const target = { a: 1, b: 2 };
Object.assign(target, { b: 3, c: 4 }); // target 变为 { a: 1, b: 3, c: 4 }

const withSetter = { set retries(value) { console.log("setter", value); } };
Object.assign(withSetter, { retries: 4 }); // 打印 "setter 4"
const spread = { ...{ retries: 2 }, ...{ retries: 4 } };
// spread 是新对象，retries 是值为 4 的数据属性
~~~

嵌套对象仍然共享：`{ ...first }.owner === first.owner` 为 `true`。数组的复制方式和对象图的隔离，见[复制一个对象到底复制了什么？](#23.%20%E5%A4%8D%E5%88%B6%E4%B8%80%E4%B8%AA%E5%AF%B9%E8%B1%A1%E5%88%B0%E5%BA%95%E5%A4%8D%E5%88%B6%E4%BA%86%E4%BB%80%E4%B9%88%EF%BC%9F)。

### 缺失属性：可选链、空值合并与解构默认值

回到案例的零金额和空位。直接读 `report.profile.name` 会因 `profile` 是 `null` 而抛错。只有一层缺失、或不同层要显示不同提示时，可以明写 `if`。多层都允许空值且用同一个回退时，每层都要重复检查。optional chaining (可选链)`?.` 把检查放到读取处，左侧为 `null` 或 `undefined` 时返回 `undefined`，其余值照常读取。根变量未声明仍抛 `ReferenceError`，括号截断链后也要重新检查括号外的访问。

~~~javascript
report.profile?.name;   // undefined
// report?.profile.name // TypeError：report 存在，后面的 .name 遇到 null 没有保护
report.rows[0]?.amount; // 0：合法的零值
report.rows[1]?.amount; // undefined：空位

(0)?.toFixed(0);        // "0"：0 不是 null/undefined
const key = "amount";
first?.[key];           // 0
const maybeCall = undefined;
maybeCall?.();          // undefined

const user = null;
user?.profile?.name;    // undefined
// (user?.profile).name // TypeError：括号结束了短路
// undeclaredUser?.name // ReferenceError：根标识符不存在
~~~

先用 `?.` 安全地读值，再决定哪些值该回退。`rows[1]` 读到的是 `undefined`，所以 `?.amount` 短路也得到 `undefined`。nullish coalescing (空值合并) `??` 只在左侧为 `null` 或 `undefined` 时取右侧。以下用 `100` 作为合成默认值，方便看出 `||` 还会替换索引 `0` 上有效的零金额。`??` 与 `||` 或 `&&` 混用时必须加括号。

~~~javascript
report.rows[0].amount ?? 100;  // 0：保留零金额
report.rows[0].amount || 100;  // 100：零被当成缺失
report.rows[1]?.amount ?? 100; // 100：空位读出 undefined
~~~

destructuring (解构)的默认值只在读到 `undefined` 时生效，不会覆盖 `0`、`false`、空字符串或 `null`。对象的剩余项 `...rest` 收集余下的自有可枚举属性，只复制一层。数组解构按迭代器逐个取值，模式里留空的位置也会消耗一个值。

~~~javascript
const { amount: firstAmount = 100, owner: firstOwner, ...rowFields } = first;
firstAmount;                 // 0
firstOwner === first.owner;  // true
rowFields;                   // { id: "r-104" }：浅层新对象

const { profile = { name: "Guest" } } = report;
profile;                     // null：默认值只处理 undefined

const [firstRow, , ...tail] = rows;
firstRow === first;          // true
tail[0] === retry;           // true：rest 收集剩余项，形成新数组
Object.hasOwn(rows, 1);      // false：索引 1 没有自有属性
1 in rows;                   // false：本例原型链上也没有索引 1
~~~

要区分“空位”和“存了 `undefined` 的元素”，不能只看读取结果：`Object.hasOwn` 只看自有索引，`in` 还会查原型链。空位在各数组方法里的表现，见[数组、Map、Set 和普通对象怎样选，空位和去重有哪些坑？](#%E7%A9%BA%E4%BD%8D%EF%BC%9A%E6%B2%A1%E6%9C%89%E5%85%83%E7%B4%A0%E3%80%81%E5%AD%98%E4%BA%86%20undefined%20%E4%B8%8E%E8%AF%BB%E5%87%BA%20undefined)。

> [!info] Lodash 实例：`_.get` 的默认值只对 `undefined` 生效（Lodash 4.18.1，2026-11-26 复跑）
> 路径固定时用可选链即可。表格列配置若把路径写成字符串 `"owner.name"`，就需要逐段查找，`row[path]` 只会找名为 `"owner.name"` 的单个键。已有 Lodash 时可用 `_.get(object, path, defaultValue)`，仍须确认默认值何时生效：只有读到 `undefined` 才回退，明确返回的 `null` 原样保留。
>
> ~~~javascript
> const missingOwner = { owner: {} };
> const emptyOwner = { owner: { name: null } };
>
> _.get(missingOwner, "owner.name", "Unknown"); // "Unknown"
> _.get(emptyOwner, "owner.name", "Unknown");   // null
> emptyOwner.owner?.name ?? "Unknown";          // "Unknown"：null 也触发回退
> ~~~
>
> 当“负责人字段没返回”和“明确没有负责人”要显示不同文案时，这个差异就有意义。路径固定时，原生可选链加显式回退通常更直接；只有业务也把 `null` 当缺失，才用 `??` 统一回退。

### 没有原型的字典与对象形状

键是固定字段时，普通对象即可。若把未知字符串当字典键，直接查 `"toString" in bag` 会在普通空对象上返回真，调用方得每次用自有键检查。`Object.create(null)` 创建无原型的字典，查找只看自己的键。

~~~javascript
const bag = Object.create(null);
bag.toString;        // undefined
"toString" in bag;   // false
~~~

代价是不能直接调用这些常用方法，需要时用 `Object.hasOwn` 这类静态函数。去掉原型不改变键转换规则：`bag[123]` 和 `bag["123"]` 仍是同一个属性。

> [!info] V8 实例：hidden class
> 上面的字典讨论的是程序能看到的属性查找规则。V8 内部还可以为布局相同的行复用位置：快速属性用 hidden class (隐藏类)记录布局，访问点便能用已知位置取 `row.amount`。属性频繁增删时，V8 也可转用适合动态修改的字典。是否值得为布局稳定改代码，要以当前场景的测量为依据。

### 属性值拼进文本：带标签模板不会净化

`format` 最后把 `row.label` 拼成展示文字。普通 template literal (模板字面量)可以直接得到字符串。如果另一段代码要对插入的标题值单独处理，拼完后就找不到它原先的边界。tagged template (带标签模板)把固定文本和插入值分开交给标签函数。下例的 `${untrusted}` 前面是 `"label: "`，后面没有文本，所以第二个固定片段是空字符串。

~~~javascript
function capture(strings, ...values) {
  return { strings: [...strings], values };
}

const untrusted = "<b>user text</b>";
capture`label: ${untrusted}`;
// { strings: ["label: ", ""], values: ["<b>user text</b>"] }
~~~

标签函数可以做格式化或转义，但“用了标签”本身不让插入的用户输入变安全；转义规则要按输出上下文（HTML 文本、属性、URL）选择。报表文本进入 DOM 时的上下文边界见[不可信报表标题怎样安全显示？](../../engineering-foundations/services/sessions-and-browser-boundaries.md#%E4%B8%8D%E5%8F%AF%E4%BF%A1%E6%8A%A5%E8%A1%A8%E6%A0%87%E9%A2%98%E6%80%8E%E6%A0%B7%E5%AE%89%E5%85%A8%E6%98%BE%E7%A4%BA%EF%BC%9F)。

### 属性规则定下后：集合该怎样选

报表服务已经能让实例保存前缀并共用 `format`。紧接着的两条支线先看 [new 怎样把实例接到共享原型](#20.%20new%20%E4%B8%80%E4%B8%AA%E5%AF%B9%E8%B1%A1%E6%97%B6%E5%8F%91%E7%94%9F%E4%BA%86%E4%BB%80%E4%B9%88%EF%BC%9F)，再看 [Proxy 怎样拦截这些读写和构造操作](#21.%20Proxy%20%E8%83%BD%E6%8B%A6%E6%88%AA%E4%BB%80%E4%B9%88%EF%BC%8C%E5%8F%88%E5%9C%A8%E5%93%AA%E9%87%8C%E6%8B%A6%E4%B8%8D%E4%BD%8F%EF%BC%9F)。

回到行数据时，还有两个现象待解决。`dictionary[first]` 和 `dictionary[retry]` 落到同一个键，`rows[1]` 读到的 `undefined` 也区分不了空位和存进去的值。两者都影响 [集合、去重和遍历的选择](#22.%20%E6%95%B0%E7%BB%84%E3%80%81Map%E3%80%81Set%20%E5%92%8C%E6%99%AE%E9%80%9A%E5%AF%B9%E8%B1%A1%E6%80%8E%E6%A0%B7%E9%80%89%EF%BC%8C%E7%A9%BA%E4%BD%8D%E5%92%8C%E5%8E%BB%E9%87%8D%E6%9C%89%E5%93%AA%E4%BA%9B%E5%9D%91%EF%BC%9F)。

> [!info]- 来源
> - 属性键只能是字符串或 Symbol，`ToPropertyKey` 先以 string hint 执行 `ToPrimitive`（含 `OrdinaryToPrimitive`）再保留 Symbol 或转字符串（“属性键只有字符串和 Symbol”）：[ECMAScript 2026 §7.1.1 ToPrimitive、§7.1.1.1 OrdinaryToPrimitive、§7.1.19 ToPropertyKey](https://tc39.es/ecma262/2026/multipage/abstract-operations.html#sec-topropertykey)，访问于 2026-11-12。
> - 读取沿原型链查找并把原接收者传给 getter（“读取”“访问器以最初的接收者为 this”）：[ECMAScript 2026 §10.1.8.1 OrdinaryGet](https://tc39.es/ecma262/2026/multipage/ordinary-and-exotic-objects-behaviours.html#sec-ordinaryget)；Symbol 自有键：[§20.1.2.11 Object.getOwnPropertySymbols](https://tc39.es/ecma262/2026/multipage/fundamental-objects.html#sec-object.getownpropertysymbols)；`__proto__` 为遗留可选特性：[§20.1.3.8 Object.prototype.\_\_proto\_\_](https://tc39.es/ecma262/2026/multipage/fundamental-objects.html#sec-object.prototype.__proto__)。
> - 普通构造器按 `prototype` 属性选择新实例原型、非对象时回退到构造器所在 realm 的内建原型（“实例状态放实例”）：[ECMAScript 2026 §10.1.14 GetPrototypeFromConstructor](https://tc39.es/ecma262/2026/multipage/ordinary-and-exotic-objects-behaviours.html#sec-getprototypefromconstructor)；类字段、方法与静态成员的创建位置：[§15.7 Class Definitions](https://tc39.es/ecma262/2026/multipage/ecmascript-language-functions-and-classes.html#sec-class-definitions)。
> - 描述符字段、`Object.defineProperty` 的默认值与切换规则（“描述符的字段、默认值与切换”）：[ECMAScript 2026 §20.1.2.4 Object.defineProperty](https://tc39.es/ecma262/2026/multipage/fundamental-objects.html#sec-object.defineproperty)、[§10.1.6.3 ValidateAndApplyPropertyDescriptor](https://tc39.es/ecma262/2026/multipage/ordinary-and-exotic-objects-behaviours.html#sec-validateandapplypropertydescriptor)。
> - 赋值沿链判断 setter、可写数据属性或拒绝（“赋值的三种结局”）：[ECMAScript 2026 §10.1.9.1 OrdinarySet](https://tc39.es/ecma262/2026/multipage/ordinary-and-exotic-objects-behaviours.html#sec-ordinaryset)、[§10.1.9.2 OrdinarySetWithOwnDescriptor](https://tc39.es/ecma262/2026/multipage/ordinary-and-exotic-objects-behaviours.html#sec-ordinarysetwithowndescriptor)。
> - `Object.keys`/`values`/`entries`、`Object.assign`、`Object.hasOwn` 的属性范围与普通对象键顺序（“列举与复制属性”）：[ECMAScript 2026 §20.1.2 Properties of the Object Constructor](https://tc39.es/ecma262/2026/multipage/fundamental-objects.html)（含 §20.1.2.14 Object.hasOwn、§20.1.2.19 Object.keys）、[§10.1.11.1 OrdinaryOwnPropertyKeys](https://tc39.es/ecma262/2026/multipage/ordinary-and-exotic-objects-behaviours.html#sec-ordinaryownpropertykeys)。
> - 自有属性检查的旧写法与引入静态函数的动机见 [TC39 Accessible `Object.prototype.hasOwnProperty` 提案](https://github.com/tc39/proposal-accessible-object-hasownproperty#motivation)。
> - 可选链与空值合并的短路条件和优先级（“缺失属性”）：[ECMAScript 2026 §13.3.9 Optional Chains](https://tc39.es/ecma262/2026/multipage/ecmascript-language-expressions.html#sec-optional-chains)、[§13.13 Binary Logical Operators](https://tc39.es/ecma262/2026/multipage/ecmascript-language-expressions.html#sec-binary-logical-operators)；解构默认值、剩余项与迭代读取：[§14.3.3 Destructuring Binding Patterns](https://tc39.es/ecma262/2026/multipage/ecmascript-language-statements-and-declarations.html#sec-destructuring-binding-patterns)、[§23.1.3.38 Array.prototype.values](https://tc39.es/ecma262/2026/multipage/indexed-collections.html#sec-array.prototype.values)，访问于 2026-11-12。
> - Lodash `_.get` 只在结果为 `undefined` 时采用默认值（Lodash 实例 callout）：[Lodash 4.18.1 API 文档 `_.get`](https://github.com/lodash/lodash/blob/4.18.1/doc/README.md)，原稿核验 2026-11-12；本轮用 npm 上的 lodash 4.18.1 复跑，2026-11-26。
> - V8 hidden class 与属性访问优化（V8 实例 callout）：[V8 blog — Fast properties in V8](https://v8.dev/blog/fast-properties)。
> - 带标签模板调用参数的组成（“带标签模板不会净化”）：[ECMAScript 2026 §13.3.11 Tagged Templates](https://tc39.es/ecma262/2026/multipage/ecmascript-language-expressions.html#sec-tagged-templates)。
> - 本章示例在 Node.js v26.13.1 / V8 14.6.202.34-node.40 复跑，2026-11-26；原稿在 Node.js v26.13.0 下核对于 2026-11-12。
## 20. new 一个对象时发生了什么？

固定的报表服务可以直接写成对象。若要为不同区域创建共享格式化方法的服务，工厂可以手动为每个对象接上原型，`new ReportService("Sales")` 则按构造器选定原型，再初始化实例。这个报表服务沿用[实例状态与原型方法的分工](#%E5%AE%9E%E4%BE%8B%E7%8A%B6%E6%80%81%E6%94%BE%E5%AE%9E%E4%BE%8B%EF%BC%8C%E5%85%B1%E4%BA%AB%E6%96%B9%E6%B3%95%E6%94%BE%E5%8E%9F%E5%9E%8B)。本章跟着这次 `new` 看构造目标、原型、`this` 和返回值怎样确定。普通函数的 `this` 规则见[函数里的变量和 this 从哪来？](#24.%20%E5%87%BD%E6%95%B0%E9%87%8C%E7%9A%84%E5%8F%98%E9%87%8F%E5%92%8C%20this%20%E4%BB%8E%E5%93%AA%E6%9D%A5%EF%BC%9F)。

### 一次 new 的全过程

沿用上一章定义的 `ReportService`。`prefix` 和 `onReport` 由构造器写入，`format` 已经放在 `ReportService.prototype` 上。本次 `new` 要交出一个能访问这两处成员的实例 `salesService`。在上一章的定义之后运行这段代码。

~~~javascript
const salesService = new ReportService("Sales");
Object.getPrototypeOf(salesService) === ReportService.prototype; // true
salesService.prefix; // "Sales"
salesService.onReport({ label: "May report" }); // "Sales/daily: May report #1"
~~~

`new C(a, b)` 对普通基类构造器依次做五件事。下面的 `newTarget` 记下此次构造的目标，用来选新对象的原型。直接 `new C(...)` 时它就是 `C`。派生类调用 `super()` 时，用来选原型和实际运行构造逻辑的可以是两个函数。

1. 求值构造器表达式 `C` 和实参 `a`、`b`。
2. 检查 `C` 能否构造，不能就抛 `TypeError`。
3. 读 `newTarget.prototype` 选定原型，创建新对象，即 receiver (接收者)。
4. 以接收者为 `this` 初始化实例字段（若有），再运行构造器函数体。
5. 看函数体的返回值：是对象就用它，否则用接收者。

本例的接收者起初只连着 `ReportService.prototype`，随后函数体才在它身上写 `prefix` 和 `onReport`。函数体没有显式返回值，因此 `salesService` 得到这个接收者。此时它就能按上一章的规则查到共享的 `format`。

任一步抛错，本次构造就中断，不会正常返回。下面几节逐步展开，派生 `class`、`new.target` 和绑定函数各自改变其中某一步。

### 目标必须可构造

能被普通调用不等于能 `new`。语言用 `IsConstructor` 检查目标有没有 `[[Construct]]` internal method (内部构造方法)——这是语言定义的构造操作，不是对象上叫 `Construct` 的属性。

有没有 `prototype` 属性不能证明能否构造。下表检查的是语法刚创建、尚未手动增删属性的函数：

| 函数形式 | 自有 `prototype` | 能否作为构造目标 |
|---|---|---|
| 普通 `function F() {}` | 有 | 能 |
| `class C {}` | 有 | 能；但直接调用 `C()` 报错 |
| 箭头函数 | 无 | 不能 |
| 普通（非生成器、非异步）简洁方法，如 `{ m() {} }` 的 `m` | 无 | 不能 |
| 生成器函数或生成器简洁方法 | 有 | 不能 |
| 异步函数或异步简洁方法 | 无 | 不能 |
| 异步生成器函数或方法 | 有 | 不能 |

class 构造器有构造能力：可以 `new`，可以作 `Reflect.construct` 的目标，可以经派生类的 `super()` 调用，只是不能普通调用。

构造能力检查发生在实参求值**之后**。下面的目标不可构造，但计数已经加一，所以 `new` 抛 `TypeError` 不代表什么都没发生：

~~~javascript
const notAConstructor = () => {};
let argumentCount = 0;
let constructionError;
try {
  new notAConstructor(++argumentCount);
} catch (error) {
  constructionError = error.name;
}
[constructionError, argumentCount]; // ["TypeError", 1]
~~~

### 原型取自 newTarget.prototype

通过检查后，普通基类构造先读 `newTarget.prototype`，再创建接收者。图中右支的 realm (执行域)指一套全局对象和内建对象，例如一个 iframe 有自己的 `Object.prototype`。

~~~mermaid
%%{init: {"flowchart": {"wrappingWidth": 280}}}%%
flowchart TD
  P["读取 newTarget.prototype"] --> T{"读到的值是对象？"}
  T -->|是，函数也算| V["用这个对象作原型"]
  T -->|否，包括 null| R["用 newTarget 所属 realm 的<br/>Object.prototype"]
  V --> I["创建接收者，绑定为 this<br/>初始化实例字段（若有）"]
  R --> I
~~~

两条分支都能直接验证：

~~~javascript
function Parent() {}
function Child() {}
Child.prototype = Parent; // 函数也是对象，可以作原型
Object.getPrototypeOf(new Child()) === Parent; // true

function FallbackDemo() {}
FallbackDemo.prototype = null;
Object.getPrototypeOf(new FallbackDemo()) === Object.prototype; // true（同一 realm）
~~~

右支取的是 `newTarget` 所属 realm 的内建原型。跨 iframe 调用构造器时，先确认这一套内建对象属于谁，再判断能否与当前代码中的 `Object.prototype` 比出相等。

### 构造器的返回值可能替换接收者

接收者建好后，构造器带着实参运行函数体。函数体对 `this` 的修改都留在接收者上，但 `new` 表达式最终得到什么，要看返回值：

~~~mermaid
%%{init: {"flowchart": {"wrappingWidth": 280}}}%%
flowchart TD
  I["接收者作为 this<br/>运行构造器函数体"] --> T{"返回值是对象？"}
  T -->|是，函数也算| O["new 得到构造器返回的对象"]
  T -->|否，包括 null 和 undefined| N["返回新建的接收者"]
~~~

替换只决定 `new` 表达式交出哪个对象，函数体已经执行过的写入仍然有效。没有 `return` 相当于返回原始值 `undefined`，报表案例因此走右支。

~~~javascript
function ReturnsPrimitive() {
  this.created = true;
  return 1;
}
new ReturnsPrimitive().created; // true：数字被忽略

function ReturnsNull() {
  this.created = true;
  return null;
}
new ReturnsNull().created; // true：null 不是对象

function ReturnsObject() {
  this.ignored = true;
  return { replacement: true };
}
new ReturnsObject(); // { replacement: true }

function ReturnsFunction() {
  return function replacement() {};
}
typeof new ReturnsFunction(); // "function"
~~~

### 派生 class 的 this 由 super() 初始化

区域服务需要沿用 `ReportService` 的初始化和 `format`，还要有自己的实例原型。这里 `new RegionalReportService("Sales")` 先进入派生构造器，执行 `super(prefix)` 时才交给基类分配接收者。`super()` 把 `RegionalReportService` 作为 `newTarget` 传下去，所以基类的初始化写进了一个连着 `RegionalReportService.prototype` 的对象。这个对象返回后才成为派生层的 `this`，接下来才能初始化派生层的字段。

~~~javascript
class RegionalReportService extends ReportService {
  constructor(prefix) {
    super(prefix);
    this.createdBy = new.target;
  }
}

const regional = new RegionalReportService("Sales");
Object.getPrototypeOf(regional) === RegionalReportService.prototype; // true
regional.onReport({ label: "May report" }); // "Sales/daily: May report #1"
~~~

旧式函数构造器可以手接原型，再用 `Base.call(this, ...args)` 复用普通初始化逻辑。`class` 构造器需要走构造步骤，派生 `class` 通过 `super()` 复用它。`super()` 之前，派生层还没有可用的 `this`。

派生构造器的返回规则也比基类严格：

| 派生构造器的结局 | 结果 |
|---|---|
| 调用过 `super()`，返回 `undefined`（或没有 `return`） | 采用已初始化的 `this` |
| 返回对象或函数（调用过 `super()` 与否都行） | 用返回值替换 |
| 没调用 `super()`，返回 `undefined` | `ReferenceError`：没有接收者 |
| 返回 `null` 或其他非 `undefined` 原始值 | `TypeError` |

下面的例子沿用上文的 `ReportService`：

~~~javascript
class FactoryReport extends ReportService {
  constructor(prefix) {
    return new ReportService(prefix); // 返回对象，可以不调用 super()
  }
}
const factoryResult = new FactoryReport("North");
factoryResult.prefix;                                          // "North"
Object.getPrototypeOf(factoryResult) === ReportService.prototype; // true
factoryResult instanceof FactoryReport;                        // false：结果是替换对象

class InvalidDerivedReport extends ReportService {
  constructor() {
    return 1;
  }
}
try { new InvalidDerivedReport(); } catch (error) { error.name; } // "TypeError"

class UninitializedReport extends ReportService {
  constructor() {
    return undefined; // 没有 super()，this 从未初始化
  }
}
try { new UninitializedReport(); } catch (error) { error.name; } // "ReferenceError"
~~~

再把继承加深一层。基类照常按 `newTarget.prototype` 创建自己的接收者，随后显式返回另一个普通对象。下图追踪向下传递的 `newTarget`，以及这个返回对象怎样成为两个派生构造器的 `this`。

~~~mermaid
%%{init: {"sequence": {"mirrorActors": false, "actorMargin": 42}}}%%
sequenceDiagram
    participant L as LeafLayer
    participant M as MiddleLayer
    participant B as ReplacementBase
    Note over L: new LeafLayer()
    L->>M: super()<br/>newTarget = LeafLayer
    M->>B: super()<br/>newTarget = LeafLayer
    Note over B: 显式返回另一个对象<br/>seenByBase 记为<br/>LeafLayer
    B-->>M: 返回该对象
    Note over M: 绑定为 this<br/>写入 fromMiddle
    M-->>L: 返回同一个对象
    Note over L: 绑定为 this<br/>写入 seenByLeaf<br/>返回同一个对象
~~~

~~~javascript
class ReplacementBase {
  constructor() {
    return { fromBase: true, seenByBase: new.target };
  }
}
class MiddleLayer extends ReplacementBase {
  constructor() {
    super();
    this.fromMiddle = true;
  }
}
class LeafLayer extends MiddleLayer {
  constructor() {
    super();
    this.seenByLeaf = new.target;
  }
}
const leaf = new LeafLayer();
[
  leaf.fromBase,
  leaf.fromMiddle,
  leaf.seenByBase === LeafLayer,
  leaf.seenByLeaf === LeafLayer,
  leaf instanceof LeafLayer,
];
// [true, true, true, true, false]
~~~

`leaf` 的原型是 `Object.prototype`，因此 `leaf instanceof LeafLayer` 为 `false`。

### new.target 是沿一次构造传递的目标

`new.target` 读的是本次构造的 `newTarget`。普通 `new C()` 中它是 `C`；普通调用时是 `undefined`。派生类每次 `super()` 都把同一个 `newTarget` 传给基类，所以多层继承里每一层看到的都是最初那次 `new` 的目标——上例基类里的 `new.target` 是 `LeafLayer`，不是“当前正在执行的构造器”。

回看正常的区域服务，`regional.createdBy === RegionalReportService` 为 `true`，基类也用的正是这个目标来选原型。

箭头函数没有自己的 `new.target`，沿词法环境读外层那次调用收到的值：

~~~javascript
function TargetReader() {
  return () => new.target;
}

const arrowFromCall = TargetReader();
const arrowFromConstruction = new TargetReader();
[arrowFromCall() === undefined, arrowFromConstruction() === TargetReader];
// [true, true]
~~~

调用方直接建 `C` 的实例时，用 `new C(...args)` 即可。但[构造代理](#%E5%87%BD%E6%95%B0%E4%BB%A3%E7%90%86%E4%BF%9D%E7%95%99%E8%B0%83%E7%94%A8%E4%B8%8E%E6%9E%84%E9%80%A0%E8%83%BD%E5%8A%9B)如果总这样转发，派生类发起的调用也会从 `C.prototype` 选原型，丢掉派生类的方法。`Reflect.construct(C, args, D)` 仍运行 `C` 的构造逻辑，却允许把收到的 `D` 继续作为 `newTarget` 传递。第三个参数省略时，就仍按 `C` 选原型。

~~~javascript
function BaseReader() {
  this.seenTarget = new.target;
}
function AlternateTarget() {}
AlternateTarget.prototype = { source: "alternate" };

const reflected = Reflect.construct(BaseReader, [], AlternateTarget);
[
  reflected.seenTarget === AlternateTarget,
  Object.getPrototypeOf(reflected) === AlternateTarget.prototype,
];
// [true, true]
~~~

> [!info] `Reflect.construct` 的检查顺序
> 它是普通函数调用，先求值三个实参表达式。进入后先检查 `C` 可构造；显式给出 `D` 时再检查 `D` 可构造（所以 `Reflect.construct(function C() {}, [], () => {})` 抛 `TypeError`，不进入 `C` 的函数体）；然后要求 `args` 是对象，按 `length` 和索引读出实参列表；最后启动构造。任一步抛错就不再继续——目标不可构造时，连 `args.length` 都不会读。

### 绑定函数构造时丢弃保存的 this

如果只需为北区设好前缀，可以写 `title => new BuildReport("North", title)`。若调用点还要用 `new`，可以用 `bind` 得到一个构造入口。普通调用中，bound function (绑定函数)保存一个接收者和前置参数。能否构造取决于原目标，用 `new` 调用时，对这两份保存值的处理不同。

- 已保存的 `this` 被忽略，接收者照常新建；
- 保存的前置参数仍放在实参列表前面；
- 若 `newTarget` 就是绑定函数本身（如直接 `new boundFn()`），改用原目标函数作 `newTarget`，所以新对象的原型取自原函数的 `prototype`。绑定函数自己没有 `prototype` 属性。

~~~javascript
function BuildReport(prefix, title) {
  this.prefix = prefix;
  this.title = title;
  this.seenTarget = new.target;
}

const boundBuildReport = BuildReport.bind({ prefix: "ignored" }, "North");
const builtReport = new boundBuildReport("May");
[
  builtReport.prefix,
  builtReport.title,
  builtReport.seenTarget === BuildReport,
  Object.getPrototypeOf(builtReport) === BuildReport.prototype,
];
// ["North", "May", true, true]
~~~

### 把步骤串成一个简化模型

下面把普通构造的三步分别写成可观察的代码。先选原型并用 `Object.create` 得到接收者，再用 `Reflect.apply` 让函数体以它为 `this` 执行，最后从返回值和接收者中选择结果。输入限于当前 realm 中已知可构造的普通基类函数，函数体不能依赖 `new.target`。模型用 `typeof` 判断对象，浏览器历史对象 `document.all` 在这一点上超出范围。

~~~javascript
function emulateNew(fn, ...args) {
  const candidate = fn.prototype;
  const prototype =
    candidate !== null &&
    (typeof candidate === "object" || typeof candidate === "function")
      ? candidate
      : Object.prototype;
  const receiver = Object.create(prototype);
  const result = Reflect.apply(fn, receiver, args);
  const isObject =
    result !== null &&
    (typeof result === "object" || typeof result === "function");
  return isObject ? result : receiver;
}

function SimpleReport(prefix) {
  this.prefix = prefix;
}
SimpleReport.prototype.describe = function () { return this.prefix; };

const simple = emulateNew(SimpleReport, "West");
[Object.getPrototypeOf(simple) === SimpleReport.prototype, simple.describe()];
// [true, "West"]
~~~

用 `Reflect.apply` 而不是 `fn.apply(...)`，是为了不被函数自己的 `apply` 属性遮住内建方法。模型仍替代不了 `[[Construct]]`：

- 没有 `newTarget`，所以没有 `new.target`，也做不了 `Reflect.construct` 式的原型改选；
- 会把不可构造的箭头函数当普通函数调用，遇到 class 构造器则因不能普通调用而抛错；`typeof fn === "function"` 不足以判断能否构造；
- 不实现派生构造器、绑定函数、内置构造器、Proxy 的 `construct` trap 和跨 Realm 回退。

应用代码直接用 `new`、class 语法或 `Reflect.construct`。

### 构造完成后，谁接手这个对象

一次 `new` 交出的是：一个原型取自 `newTarget.prototype` 的接收者（或构造器显式返回的对象），上面带着函数体写入的自有属性。派生类改由 `super()` 提供接收者，`new.target` 沿整次构造传递，绑定函数构造时丢弃保存的 `this`。

之后的属性读写由原型链和属性描述符决定。[读写一个属性时，JavaScript 沿什么规则查找、落在哪里？](#19.%20%E8%AF%BB%E5%86%99%E4%B8%80%E4%B8%AA%E5%B1%9E%E6%80%A7%E6%97%B6%EF%BC%8CJavaScript%20%E6%B2%BF%E4%BB%80%E4%B9%88%E8%A7%84%E5%88%99%E6%9F%A5%E6%89%BE%E3%80%81%E8%90%BD%E5%9C%A8%E5%93%AA%E9%87%8C%EF%BC%9F)

代理构造器时，`construct` trap 要把 `newTarget` 交给 `Reflect.construct`，才能为实例选到预期原型。[构造代理怎样转发 `newTarget`](#%E5%87%BD%E6%95%B0%E4%BB%A3%E7%90%86%E4%BF%9D%E7%95%99%E8%B0%83%E7%94%A8%E4%B8%8E%E6%9E%84%E9%80%A0%E8%83%BD%E5%8A%9B)

> [!info]- 来源
> - `new` 先求值实参、再检查构造能力（“一次 new 的全过程”“目标必须可构造”）：[ECMAScript 2026 EvaluateNew](https://tc39.es/ecma262/2026/multipage/ecmascript-language-expressions.html#sec-evaluatenew)（§13.3.5.1.1）。
> - 普通函数 `[[Construct]]`：接收者创建、实例字段初始化、基类与派生类的返回规则（“构造器的返回值可能替换接收者”“派生 class 的 this 由 super() 初始化”）：[ECMAScript 2026 `[[Construct]]`](https://tc39.es/ecma262/2026/multipage/ordinary-and-exotic-objects-behaviours.html#sec-ecmascript-function-objects-construct-argumentslist-newtarget)（§10.2.2）。
> - 从 `newTarget.prototype` 选原型及非对象回退到所属 Realm（“原型取自 newTarget.prototype”）：[ECMAScript 2026 GetPrototypeFromConstructor](https://tc39.es/ecma262/2026/multipage/ordinary-and-exotic-objects-behaviours.html#sec-getprototypefromconstructor)（§10.1.14）。
> - 派生 class 构造器与 `super()` 沿用同一 `newTarget`、绑定基类结果为 `this`：[ECMAScript 2026 Class Definitions](https://tc39.es/ecma262/2026/multipage/ecmascript-language-functions-and-classes.html#sec-class-definitions)（§15.7）、[SuperCall](https://tc39.es/ecma262/2026/multipage/ecmascript-language-expressions.html#sec-super-keyword)（§13.3.7.1）。
> - `new.target` 取当前函数环境的 `NewTarget`，箭头函数沿词法环境解析（“new.target 是沿一次构造传递的目标”）：[ECMAScript 2026 GetNewTarget](https://tc39.es/ecma262/2026/multipage/executable-code-and-execution-contexts.html#sec-getnewtarget)（§9.4.5）、[Function Environment Records](https://tc39.es/ecma262/2026/multipage/executable-code-and-execution-contexts.html#sec-function-environment-records)（§9.1.1.3）、[Arrow Function Definitions](https://tc39.es/ecma262/2026/multipage/ecmascript-language-functions-and-classes.html#sec-arrow-function-definitions)（§15.3）。
> - `Reflect.construct` 的检查顺序（同节 callout）：[ECMAScript 2026 Reflect.construct](https://tc39.es/ecma262/2026/multipage/reflection.html#sec-reflect.construct)（§28.1.2）。
> - 绑定函数仅在目标可构造时有 `[[Construct]]`，构造时合并前置实参并替换 `newTarget`（“绑定函数构造时丢弃保存的 this”）：[ECMAScript 2026 Bound Function Exotic Objects](https://tc39.es/ecma262/2026/multipage/ordinary-and-exotic-objects-behaviours.html#sec-bound-function-exotic-objects)（§10.4.1）。
> - `document.all` 带 `[[IsHTMLDDA]]`，`typeof` 返回 `"undefined"`（“把步骤串成一个简化模型”）：[WHATWG HTML HTMLAllCollection](https://html.spec.whatwg.org/multipage/common-dom-interfaces.html#the-htmlallcollection-interface)（§2.6.4.1）。
> - 本章各代码块的结果在 Node.js 26.13.1 上复跑核对。
## 21. Proxy 能拦截什么，又在哪里拦不住？

只想校验报表服务的 `label`，用一个 setter 就能接住该字段的赋值。如果筛选条件的键由用户操作动态决定，给已知键安装访问器就会漏掉后来新增的键。`new Proxy(target, handler)` 创建一个 Proxy (代理对象)，在代理上做属性读写时，由 `handler` 决定拦截哪类操作。先用刚构造好的 Sales 服务对照两种转发方式，再看如何覆盖未知键和不同的写入入口。直接操作原对象会绕过代理。

### Proxy 把内部方法交给 trap

JavaScript 的读取、赋值和删除在规范里各有对应的 internal method (内部方法)。例如读 `observed.label` 会发起 `[[Get]]`，代理先看 `handler.get` 怎样处理这次读取。像 `get` 这样由代理调用的方法叫 trap (拦截方法)。不同操作各找自己的 trap。

- 找到可调用的 trap：调用它，由它观察、改写或拒绝这次操作；
- 该属性是 `undefined` 或 `null`：把同一个内部操作原样转发给 target；
- 该属性是 `0` 之类不可调用的其他值：抛 `TypeError`。

规范给 Proxy 定义了 13 个内部方法，一一对应 13 个 trap：

| 常见操作 | trap |
| --- | --- |
| `Object.getPrototypeOf(obj)` / `Object.setPrototypeOf(obj, proto)` | `getPrototypeOf` / `setPrototypeOf` |
| `Object.isExtensible(obj)` / `Object.preventExtensions(obj)` | `isExtensible` / `preventExtensions` |
| `Object.getOwnPropertyDescriptor(obj, key)` / `Object.defineProperty(obj, key, desc)` | `getOwnPropertyDescriptor` / `defineProperty` |
| `key in obj` / `obj[key]` / `obj[key] = value` / `delete obj[key]` | `has` / `get` / `set` / `deleteProperty` |
| `Reflect.ownKeys(obj)` | `ownKeys` |
| `fn()` / `new fn()` | `apply` / `construct` |

日常 API 常组合多个内部方法：`Object.keys()` 先取全部键（`ownKeys`），再逐个查描述符（`getOwnPropertyDescriptor`）；`Object.freeze()` 也组合了多步。所以只在一个 trap 里记录或校验，不能断定整个高层操作都经过了检查。

### Reflect：按内部方法原样转发

记录一次普通读写后，直接用 `target[key]` 可以取到值。但一旦属性是访问器，这会从 target 重新发起读取，丢掉原来操作的 receiver (接收者)。Reflect (反射 API)有 13 个函数，与 13 个 trap 一一对应，例如 `Reflect.get(target, key, receiver)` 能把同一个 receiver 交给 target 的 `[[Get]]`。同理，`Reflect.set`、`Reflect.defineProperty` 会把内部操作拒绝写入的结果作为 `false` 交回，适合直接作为 trap 的返回值。无效参数或内部操作抛出的异常仍会传播。

读写属性的 trap 和 Reflect 函数都带一个 `receiver` 参数，它决定 getter/setter 里的 `this`，以及赋值最终落在哪个对象上。`Reflect.get` / `Reflect.set` 省略它时默认用 target，不会自动猜出原来的代理。下一节的差别全部来自这一点。

### receiver 决定 getter 的 this 和写入落点

沿用对象章的报表服务。实例 `service` 有自己的 `prefix = "Sales"`，这次在原型上加了服务的 `label` 访问器。它读写 `this.prefix`，与行数据里传给 `onReport` 的 `row.label` 是两个属性。我们想同时记录外部读取 `label` 和 getter 内部读取 `prefix`。于是用两个 Proxy 包装同一个实例，两个 `get` trap 都先打印属性名，只改变转发方式。

- `direct` 直接求值 `target[property]`，写入用 `Reflect.set(target, property, value)`，都不传 receiver；
- `observed` 用 `Reflect.get(target, property, receiver)` 和 `Reflect.set(target, property, value, receiver)`。

#### 读取：getter 的 this 跟着 receiver 走

从 `observed.label` 到 getter 经过这几步：

1. 普通属性表达式 `obj[key]` 对 `obj` 调用 `obj.[[Get]](key, obj)`，`obj` 就是这次的 receiver。
2. `obj` 是 Proxy，`observed.[[Get]]("label", observed)` 找到 `handler.get`，传入 target、键和 receiver。没有 trap 时，Proxy 执行 `target.[[Get]]("label", observed)`，同样把 receiver 传下去。
3. trap 调用 `Reflect.get(target, "label", observed)`。target 没有自有 `label`，沿原型找到 getter，并以 receiver `observed` 为 getter 的 `this`。
4. getter 里的 `this.prefix` 是一次新读取。`this` 是 `observed`，所以又经过代理，记录 `get prefix`。

`direct.label` 同样以 `direct` 为 receiver 进入 trap，但 trap 里的 `target[property]` 是一次以 target 为新接收者的读取。getter 里的 `this.prefix` 因此直接读原对象，只记录 `direct get label`。下图从同一个 `"Sales"` 出发，两条路都得到 `"Sales reports"`，右侧多经过一次代理。

![直接读取与 Reflect.get 的 receiver 流程对比](../../frontend/javascript/resources/proxy-receiver-flow.svg)

#### 写入：值落在 receiver 上

赋值有对称的路径：`obj[key] = value` 从 `obj.[[Set]](key, value, obj)` 开始，`set` trap 收到 target、键、值和 receiver。沿原型找到 setter 时，setter 的 `this` 是 receiver；找到可写数据属性时，赋值在 **receiver** 上更新或新建自有属性（前提是 receiver 已有的描述符和可扩展性允许）。所以 trap 收到的 `target` 参数不能说明值最终写到哪个对象。

下面先写代理自己，再分别从继承两个代理的子对象写 `label`。`observedChild` 的原型是 `observed`，`directChild` 的原型是 `direct`。按顺序追踪以下三个输入。

1. `observed.prefix = "Ops"`，让两个代理共享的 `service.prefix` 先变成 `"Ops"`。
2. `observedChild.label = "Branch"`，通过保留 receiver 的代理调用 setter。
3. `directChild.label = "West"`，通过省略 receiver 的代理调用同一个 setter。

读图时沿实线找到 setter，再从虚线看 setter 内的一次新写入 `this.prefix = value`，★ 是 `prefix` 最终改变的地方。

![三次写入中 receiver 决定 setter 的 this 和 prefix 的落点](../../frontend/javascript/resources/proxy-receiver-write.svg)

第 2 步的 setter 以 `observedChild` 为 `this`，在子对象上新建 `prefix = "Branch"`，共享实例仍是 `"Ops"`。之后读取 `observedChild.label` 依然沿链找到 getter，getter 再从子对象读到它自己的 `prefix`。第 3 步省略了 receiver，setter 的 `this` 成了 `service`，所以 `"West"` 写进了共享实例。

#### 方法调用，以及绕过代理的引用

服务实例上的 `onReport` 由工厂函数创建：每次调用先把闭包里的计数加一，再调用 `this.format` 拼出结果。`observed.onReport(...)` 是方法调用：`get` trap 取出处理器后，调用以 `observed` 为 `this`；处理器读 `this.format` 记录 `get format`，`format` 读 `this.prefix` 记录 `get prefix`。即使 trap 改用 `target[property]` 取出方法，调用表达式仍以 `observed` 为 `this`。

三条边界：

- 代码若保留了原始 `service` 引用，经它进行的操作完全绕过代理。代理有独立身份，`observed !== service`。
- 从对象代理取出的是原函数本身；`apply` trap 只在被调用的函数**本身**是 Proxy 时介入（trap 内用 `Reflect.apply(target, thisArg, args)` 转发）。
- Proxy 是运行时特性，TypeScript 的类型系统看不到这些拦截。

> [!example]- 完整代码：对照属性读取、子对象写入和方法日志
> 先复制[对象章的 `makeReportHandler`、`ReportService` 和 `format` 三段定义](#%E5%AE%9E%E4%BE%8B%E7%8A%B6%E6%80%81%E6%94%BE%E5%AE%9E%E4%BE%8B%EF%BC%8C%E5%85%B1%E4%BA%AB%E6%96%B9%E6%B3%95%E6%94%BE%E5%8E%9F%E5%9E%8B)，再运行这段代码。它会新建 `service`。第一次调用报表方法得到 `Sales/daily: May report #1`，执行图中的第 1 步改成 `Ops` 后再调用，得到 `Ops/daily: May report #2`。接着做图中第 2、3 步的子对象写入。
>
> ~~~javascript
> Object.defineProperty(ReportService.prototype, "label", {
>   configurable: true,
>   get() {
>     return this.prefix + " reports";
>   },
>   set(value) {
>     this.prefix = value;
>   },
> });
>
> const service = new ReportService("Sales");
> const direct = new Proxy(service, {
>   get(target, property) {
>     console.log("direct get", String(property));
>     return target[property];
>   },
>   set(target, property, value) {
>     console.log("direct set", String(property));
>     return Reflect.set(target, property, value);
>   },
> });
>
> const observed = new Proxy(service, {
>   get(target, property, receiver) {
>     console.log("get", String(property));
>     return Reflect.get(target, property, receiver);
>   },
>   set(target, property, value, receiver) {
>     console.log("set", String(property));
>     if (property === "prefix" && typeof value !== "string") {
>       throw new TypeError("prefix must be a string");
>     }
>     return Reflect.set(target, property, value, receiver);
>   },
> });
>
> console.log("direct.label =", direct.label);
> // 记录 direct get label；输出 "Sales reports"，getter 的 this 是 target
>
> console.log("observed.label =", observed.label);
> // 记录 get label、get prefix；输出 "Sales reports"，getter 的 this 是 observed
>
> const mayRow = { label: "May report" };
> console.log("report =", observed.onReport(mayRow));
> // 记录 get onReport、get format、get prefix；输出 "Sales/daily: May report #1"
>
> observed.prefix = "Ops"; // 记录 set prefix
> console.log("observed.prefix =", observed.prefix); // 记录 get prefix；输出 "Ops"
> console.log("report =", observed.onReport(mayRow)); // "Ops/daily: May report #2"
> console.log("separate identity =", observed !== service); // true
>
> const observedChild = Object.create(observed);
> observedChild.label = "Branch"; // 记录 set label、set prefix
> console.log("observed child =", observedChild.label,
>   Object.hasOwn(observedChild, "prefix"), service.prefix);
> // 记录 get label；结果为 "Branch reports"、true、"Ops"
>
> const directChild = Object.create(direct);
> directChild.label = "West"; // 记录 direct set label
> console.log("direct child =", directChild.label,
>   Object.hasOwn(directChild, "prefix"), service.prefix);
> // 记录 direct get label；结果为 "West reports"、false、"West"
> console.log("Reflect.get default receiver =", Reflect.get(service, "label"));
> // receiver 省略时用 target，输出 "West reports"
> ~~~

### 内部槽和私有字段拦不住

上面的方法以代理为 `this` 能正常工作，是因为方法内部只做普通属性读取。依赖只有原对象才有的内部状态的方法则会失败。

`Map` 用 `[[MapData]]` internal slot (内部槽)保存条目。可以把它理解为 Map 实例内部的一份状态，普通属性查找看不到它。`Reflect.get` 能从受代理的 Map 取到 `get`，但运行 `proxiedMap.get(...)` 时，该方法会检查这次的 `this`，而代理自身没有保存条目的内部槽，因此抛 `TypeError`。

~~~javascript
const originalMap = new Map([["May", 5]]);
const proxiedMap = new Proxy(originalMap, {
  get(target, property, receiver) {
    return Reflect.get(target, property, receiver);
  },
});

originalMap.get("May"); // 5
try {
  proxiedMap.get("May");
} catch (error) {
  error.name; // "TypeError"：代理没有 [[MapData]]
}
~~~

class private field (私有字段)类似。它不是字符串或 Symbol 键属性，`this.#id` 不触发 `get` trap，而是直接在 `this` 指向的对象上查私有元素；Proxy 没有原实例的私有元素，于是抛 `TypeError`：

~~~javascript
class PrivateReport {
  #id = 7;
  readId() { return this.#id; }
}

const rawReport = new PrivateReport();
const proxyReport = new Proxy(rawReport, {
  get(target, property, receiver) {
    console.log("get", String(property));
    return Reflect.get(target, property, receiver);
  },
});

rawReport.readId(); // 7
try {
  proxyReport.readId();
} catch (error) {
  error.name; // 记录 get readId 后抛 "TypeError"；没有 get #id
}
~~~

把所有方法绑定到 target 不是通用修复：绑定改变了方法的 `this`，方法里的普通读写也因此绕开代理。被代理的内建对象行为是否不变，要按具体 API 的 `this` 语义逐个设计。

### trap 的结果受不变量约束

trap 可以自己决定结果，但规范会检查这个结果。

`set` 的返回值被转成布尔值，`false` 表示赋值失败：非严格模式下静默失败，严格模式下抛 `TypeError`。`true` 只表示 trap **报告**成功，不证明它真的写了：

~~~javascript
const rejected = new Proxy({ prefix: "Sales" }, {
  set() { return false; },
});
Reflect.set(rejected, "prefix", "Ops"); // false
rejected.prefix;                        // "Sales"
(function () {
  "use strict";
  try {
    rejected.prefix = "Ops";
  } catch (error) {
    error.name; // "TypeError"：严格赋值不接受 false
  }
})();

const reportedTarget = { label: "Sales" };
const reportedOnly = new Proxy(reportedTarget, {
  set() { return true; },
});
Reflect.set(reportedOnly, "label", "Ops"); // true
reportedTarget.label;                      // "Sales"：trap 没有写入
~~~

后一种写法报告成功后仍读到 `"Sales"`。这里的 `label` 是普通可写、可配置的属性，规范允许 trap 自己安排写入结果。对已经固定的自有属性，proxy invariant (代理不变量)要求报告与目标的状态一致，违反就抛 `TypeError`。下面列出三种操作中会用到的约束。

| trap | 约束 |
|---|---|
| `get` | 不可配置且不可写的自有数据属性，只能返回它的固定值；不可配置且没有 getter 的访问器，只能返回 `undefined` |
| `set` | 对不可配置且不可写的数据属性报告 `true` 时，写入值必须与固定值满足 `SameValue`；不可配置且没有 setter 的访问器，不能报告成功 |
| `ownKeys` | 键必须是字符串或 Symbol，且不能重复。再查目标的自有键，不可配置的键都要保留，目标不可扩展时还要求键集完全一致 |

表里的 `SameValue` 用 `Object.is` 的规则比较写入值和固定值。下面尝试给固定的 `id` 写 `7` 和写 `8`，只有前一种报告成功时符合这条规则。详见[三种相等规则](#%E4%B8%89%E7%A7%8D%E7%9B%B8%E7%AD%89%E8%A7%84%E5%88%99%EF%BC%9A===%E3%80%81Object.is%20%E4%B8%8E%20SameValueZero)。

~~~javascript
const fixed = Object.freeze({ id: 7 });
const inconsistent = new Proxy(fixed, {
  get(target, property, receiver) {
    if (property === "id") return 8;
    return Reflect.get(target, property, receiver);
  },
});
try { inconsistent.id; } catch (error) { error.name; } // "TypeError"：不能用 8 代替 7

const reportsSet = new Proxy(Object.freeze({ id: 7 }), { set() { return true; } });
Reflect.set(reportsSet, "id", 7); // true：与固定值相同
try { Reflect.set(reportsSet, "id", 8); } catch (error) { error.name; } // "TypeError"

const noSetter = Object.defineProperty({}, "id", {
  get() { return 7; }, configurable: false,
});
const reportsNoSetter = new Proxy(noSetter, { set() { return true; } });
try { Reflect.set(reportsNoSetter, "id", 8); } catch (error) { error.name; } // "TypeError"

const closedTarget = Object.preventExtensions({ id: 7, note: 8 });
const missingKey = new Proxy(closedTarget, { ownKeys() { return ["id"]; } });
try { Reflect.ownKeys(missingKey); } catch (error) { error.name; } // "TypeError"：漏掉 note
~~~

### 一次高层操作可能经过多个 trap

空数组调用 `values.push("new")` 时，先读出 `push` 方法，再用 `length` 的 `0` 确定写入位置。写入索引 `0` 后，`push` 还会把这次算出的新长度 `1` 写回 `length`。

~~~javascript
const events = [];
const values = new Proxy([], {
  get(target, property, receiver) {
    events.push(`get ${String(property)}`);
    return Reflect.get(target, property, receiver);
  },
  set(target, property, value, receiver) {
    events.push(`set ${String(property)}=${value}`);
    return Reflect.set(target, property, value, receiver);
  },
});

values.push("new");
events.join(" | "); // "get push | get length | set 0=new | set length=1"
~~~

要找校验漏掉的写入入口，用只有 `price` 一个字段的对象就够了。普通赋值能把价格从 `10` 改成 `12`，设为负值则在转发前被拒绝。`Object.defineProperty` 走另一种操作 `[[DefineOwnProperty]]`，没有对应 trap 时会直接转发，所以下面的负价格仍能写入。

~~~javascript
const product = new Proxy({ price: 10 }, {
  get(target, property, receiver) {
    console.log("read", String(property));
    return Reflect.get(target, property, receiver);
  },
  set(target, property, value, receiver) {
    console.log("write", String(property));
    if (property === "price" && (!Number.isFinite(value) || value < 0)) {
      throw new RangeError("price must be a non-negative finite number");
    }
    return Reflect.set(target, property, value, receiver);
  },
});

product.price = 12; // 记录 write price
product.price;      // 记录 read price；12
try {
  product.price = -1;
} catch (error) {
  console.log(error.name, product.price); // "RangeError" 12：无效值未写入
}

Object.defineProperty(product, "price", { value: -1 });
product.price; // -1：校验只覆盖了赋值路径
~~~

要完整守住一个属性，`set`、`defineProperty`（必要时还有 `deleteProperty`）都要拦，而且不能把原始 target 引用交给别人。

### 函数代理保留调用与构造能力

给普通函数调用加日志，用[`apply` 包装](#%E5%8C%85%E8%A3%85%E9%80%9A%E5%88%99%EF%BC%9A%E7%94%A8%20apply%20%E8%BD%AC%E5%8F%91%EF%BC%8C%E7%94%A8%20finally%20%E6%94%B6%E5%B0%BE)就够了。构造调用还要保留实际发起 `new` 的类，直接用 `target.apply` 会丢掉 `new.target`。用函数代理时，target 可调用，代理就可调用。target 可构造，代理就可构造。要保持继承时的实例原型，`construct` trap 还要把 `newTarget` 传给 `Reflect.construct`，并返回构造出的对象。`new` 的完整步骤见[new 一个对象时发生了什么？](#20.%20new%20%E4%B8%80%E4%B8%AA%E5%AF%B9%E8%B1%A1%E6%97%B6%E5%8F%91%E7%94%9F%E4%BA%86%E4%BB%80%E4%B9%88%EF%BC%9F)。

~~~javascript
function ReportFactory(prefix) {
  this.prefix = prefix;
}

const tracedFactory = new Proxy(ReportFactory, {
  construct(target, args, newTarget) {
    console.log("construct", args[0]);
    return Reflect.construct(target, args, newTarget);
  },
});

class RegionalReport extends tracedFactory {}
const created = new RegionalReport("Finance"); // 记录 construct Finance
created instanceof RegionalReport; // true
created instanceof ReportFactory;  // true

const arrowProxy = new Proxy(() => {}, {
  construct() { return {}; },
});
try {
  new arrowProxy();
} catch (error) {
  error.name; // "TypeError"：Proxy 不会让箭头函数变成构造器
}
~~~

转发了 `newTarget`，`ReportFactory` 里的 `new.target` 就是 `RegionalReport`，实例从 `RegionalReport.prototype` 创建，所以同时属于两个类。若 trap 写成 `Reflect.construct(target, args)` 漏传 `newTarget`，对象仍是 `ReportFactory` 的实例，却不再是 `RegionalReport` 的实例。Proxy 只保留 target 原有的能力：给箭头函数写 `construct` trap 也不能让它可构造。

### 实例：Vue 2 与 Vue 3 的响应式

> [!info] 版本
> Vue 2 已于 2023 年底停止维护，仍见于旧项目；Vue 3 按官方文档。

Vue 的响应式实现可以用“操作是否经过拦截路径”来理解：

- **Vue 2** 在初始化时为已有属性安装 getter/setter。如果筛选字段事先知道，可以预先声明。之后给嵌套的筛选条件直接加新键，不经过任何 setter，依赖它的界面也就不会随这次赋值刷新。维护旧项目时用 `Vue.set` 给嵌套对象添加响应式属性。
- **Vue 3** 的 `reactive()` 改用 Proxy：读取时经 `get` 等 trap 记录依赖；经代理且值确实变化的写入触发相关依赖，新键赋值也经过 trap。但绕过代理直接改原对象时，数据变了，这次更新却不会被触发——正是上文“原始引用绕过代理”的边界。`ref.value` 仍通过 getter/setter 工作。

### 访问器还是 Proxy

属性集合固定时，可以把校验集中在访问器里。需要拦截动态键或记录整类访问时，再让代理接管这些操作，并核对调用方持有的引用和用到的写入入口。`observed` 本身也有新的对象身份。如果拿它给服务建索引，能否再用原始 `service` 查到？下一章用 [Map 的键和集合的规则](#Map%EF%BC%9A%E9%94%AE%E6%8C%89%20SameValueZero%20%E5%8C%B9%E9%85%8D%EF%BC%8C%E4%BD%8D%E7%BD%AE%E6%8C%89%E9%A6%96%E6%AC%A1%E6%8F%92%E5%85%A5)回答这种查询，也接着处理前面 `first` 和 `retry` 的键冲突。

> [!info]- 来源
> - trap 分发、receiver 转发、13 个内部方法与 `set` / `get` / `ownKeys` 不变量（“Proxy 把内部方法交给 trap”“trap 的结果受不变量约束”）：[ECMAScript 2026 Proxy Object Internal Methods and Internal Slots](https://tc39.es/ecma262/2026/multipage/ordinary-and-exotic-objects-behaviours.html#sec-proxy-object-internal-methods-and-internal-slots)（§10.5）；内部方法的一般约束：[Invariants of the Essential Internal Methods](https://tc39.es/ecma262/2026/multipage/ecmascript-data-types-and-values.html#sec-invariants-of-the-essential-internal-methods)（§6.1.7.3）。
> - 属性读写进入内部方法、receiver 沿原型传递（“receiver 决定 getter 的 this 和写入落点”）：[ECMAScript 2026 GetValue](https://tc39.es/ecma262/2026/multipage/ecmascript-data-types-and-values.html#sec-getvalue)（§6.2.5.5）、[PutValue](https://tc39.es/ecma262/2026/multipage/ecmascript-data-types-and-values.html#sec-putvalue)（§6.2.5.6）、[OrdinaryGet](https://tc39.es/ecma262/2026/multipage/ordinary-and-exotic-objects-behaviours.html#sec-ordinaryget)（§10.1.8.1）、[OrdinarySetWithOwnDescriptor](https://tc39.es/ecma262/2026/multipage/ordinary-and-exotic-objects-behaviours.html#sec-ordinarysetwithowndescriptor)（§10.1.9.2）。
> - Reflect 的 receiver 默认值与构造转发（“Reflect：按内部方法原样转发”“函数代理保留调用与构造能力”）：[ECMAScript 2026 Reflect](https://tc39.es/ecma262/2026/multipage/reflection.html#sec-reflection)（§28.1，含 `Reflect.get`、`Reflect.set`、`Reflect.construct`）。
> - Map 内部槽与私有元素访问（“内部槽和私有字段拦不住”）：[ECMAScript 2026 Map.prototype.get](https://tc39.es/ecma262/2026/multipage/keyed-collections.html#sec-map.prototype.get)（§24.1.3.6）、[PrivateGet](https://tc39.es/ecma262/2026/multipage/abstract-operations.html#sec-privateget)（§7.3.30）。
> - Vue 实例（“实例：Vue 2 与 Vue 3 的响应式”）：Vue 2 新增属性限制 [Change Detection Caveats](https://v2.vuejs.org/v2/guide/reactivity.html#Change-Detection-Caveats)；Vue 3 代理读写与原对象边界 [Reactivity in Depth](https://vuejs.org/guide/extras/reactivity-in-depth.html#how-reactivity-works-in-vue)、[Reactive Proxy vs. Original](https://vuejs.org/guide/essentials/reactivity-fundamentals.html#reactive-proxy-vs-original)。
> - 本章各代码块的日志与结果在 Node.js 26.13.1 上复跑核对。
## 22. 数组、Map、Set 和普通对象怎样选，空位和去重有哪些坑？

报表页要合并同一行的两次响应，也要为具体的行对象记下选中状态。两处都在说“同一行”，前者按业务 `id`，后者按对象身份。先从这两个需求选集合，再检验数组的空位怎样影响查找、删除和排序。

### 案例：重复的行与缺失的位置

取回值和对象两章的行数据。

~~~javascript
const owner = { id: "u-17", name: "Ada" };
const first = { id: "r-104", amount: 0, owner };
const retry = { id: "r-104", amount: 120, owner: { id: "u-17", name: "Ada" } };
const rows = [first, , retry]; // 索引 1 是空位
~~~

`rows` 用同一条 May 行的两次响应测试去重，中间的空位用来观察数组方法。按日期重排行则需要至少两条不同的行。那里会用下面这份 `records`，它保存 May 和 April 的日期与标题。

~~~javascript
const records = [
  { id: "r-104", date: "2026-05-01", label: "May report" },
  { id: "r-103", date: "2026-04-01", label: "April report" },
];
~~~

### 选结构前先问三件事

1. **“相同”指什么？** 按值、按对象身份，还是按某个业务字段（如 `id`）？
2. **键是什么类型？** 只有字符串，还是数字、对象也要作键并保持区分？
3. **要不要按位置或插入顺序访问？** 是否允许重复项？

| 结构 | 适合的数据 | 键、成员与顺序 |
|---|---|---|
| `Array` (数组) | 有位置、允许重复、按索引访问的数据 | 每个位置独立，相同的值可以重复出现 |
| `Map` (映射) | 任意类型键的键值对、以对象身份作键、需要 `size` 或直接遍历 | 键按 SameValueZero 匹配；按首次插入顺序遍历 |
| `Set` (集合) | 唯一成员、频繁的成员查询 | 成员按 SameValueZero 去重；按插入顺序遍历 |
| 普通对象 | 字段固定的记录；键本来就是字符串或 Symbol 的字典 | 其他键先转成字符串；默认继承 `Object.prototype` 的属性 |

SameValueZero 是三种相等规则之一：`NaN` 等于自身，`+0` 与 `-0` 相同，对象只比身份，规则对照见[JavaScript 的值有哪些类型，“相等”又有几种？](#%E4%B8%89%E7%A7%8D%E7%9B%B8%E7%AD%89%E8%A7%84%E5%88%99%EF%BC%9A===%E3%80%81Object.is%20%E4%B8%8E%20SameValueZero)。

页面要按 `id` 每行只留一条，可以用以 `id` 为键的 `Map`。给某个具体行对象记选中状态时，则直接用对象作键。原来的 `rows` 还保留了输入顺序和空位，先看它在遍历时会交出什么。

### 空位：没有元素、存了 undefined 与读出 undefined

比较 `[,]` 和 `[undefined]`。两者直接读索引 `0` 通常都得到 `undefined`，但前者的索引 `0` 没有自有属性，这叫 hole (空位)，后者在该位置存了值。看结构用 `Object.hasOwn`，沿原型链检查有没有这个键用 `in`，直接读取则只得到值。

预测一个方法是否处理空位，先看它访问索引前是否检查键的存在。

- **先检查再访问**：`map`、`filter`、`forEach`、`some`、`every`、`reduce` 等先用 `HasProperty` 检查索引是否存在，不存在就跳过。`HasProperty` 也查原型链，原型上若有同一索引，就会访问那个继承值。
- **直接按索引读或走迭代器**：`find` 系列、`for...of`、数组展开、`Array.from` 逐个读取索引，空位读成 `undefined`（原型链提供该索引时读到继承值）。

下表按没有继承索引属性的普通数组描述：

| 操作 | 遇到空位 | 改原数组？ |
|---|---|---|
| `map` | 跳过回调，结果对应位置仍是空位 | 否 |
| `filter` | 跳过，结果只含通过的现存值 | 否 |
| `forEach`、`some`、`every`、`reduce` | 不调用回调；`reduce` 无初始值且没有现存项时抛 `TypeError` | 否 |
| `find`、`findIndex`、`findLast`、`findLastIndex` | 按方向读取，空位以 `undefined` 传给回调，命中即停 | 否 |
| `indexOf`、`includes` | `indexOf` 跳过空位，`includes` 将空位读成 `undefined` 再比较 | 否 |
| `for...of`、展开、`Array.from` | 迭代时交出 `undefined`，展开和 `Array.from` 将它写进稠密数组 | 否 |
| `flat` | 被展平层级中的空位不写入结果 | 否 |
| `sort`、`reverse`、`splice` | 原地操作，稀疏结构可能改变 | 是 |
| `toSorted`、`toReversed`、`toSpliced`、`with` | 生成副本，空位写成显式 `undefined` | 否 |

下面用 `[, "x"]` 单独观察空位。它只含两个位置，先看空位 `0`，再看各操作交出什么。

~~~javascript
const sparse = [, "x"];

Object.hasOwn(sparse, 0);   // false：索引 0 没有自有属性
0 in sparse;                // false：原型链上也没有
sparse[0];                  // undefined
sparse.map(value => value); // [ <1 empty item>, "x" ]
sparse.filter(() => true);  // ["x"]

const visited = [];
sparse.find((value, index) => {
  visited.push(index);
  return value === undefined;
});
visited;                    // [0]：空位读成 undefined 后命中，find 随即停止

[...sparse];                // [undefined, "x"]
Object.keys(sparse);        // ["1"]
~~~

原型链能“补上”空位。下面第一段让原型提供索引 0；第二段对比 `for...in` 和 `for...of`：`for...in` 枚举可枚举的字符串属性名，会带上自定义属性和继承属性；`for...of` 按位置读值，遍历数组应该用它。

~~~javascript
const inheritedPrototype = Object.create(Array.prototype);
inheritedPrototype[0] = "from prototype";
const holeWithInheritedIndex = new Array(1);
Object.setPrototypeOf(holeWithInheritedIndex, inheritedPrototype);
Object.hasOwn(holeWithInheritedIndex, 0);   // false：仍没有自有索引 0
0 in holeWithInheritedIndex;                // true：原型链提供了它
holeWithInheritedIndex.map(value => value); // ["from prototype"]

const enumerableArray = [10, 20];
enumerableArray.note = "custom property";
const extraProperties = Object.create(Array.prototype);
extraProperties.label = "inherited property";
Object.setPrototypeOf(enumerableArray, extraProperties);

const keys = [];
for (const key in enumerableArray) keys.push(key);
keys;   // ["0", "1", "note", "label"]

const values = [];
for (const value of enumerableArray) values.push(value);
values; // [10, 20]
~~~

`some` 遇到第一个符合条件的元素就返回 `true`，`every` 遇到第一个不符合的元素就返回 `false`。一项都没访问到时，前者找不到匹配，后者也找不到反例。若业务要求“至少实际访问到一项，而且都满足”，可以先用 `some(() => true)` 检查是否有可访问的项。长度大于 `0` 的稀疏数组也可能全是空位。

~~~javascript
[].some(() => true);             // false
[].every(() => false);           // true
new Array(2).every(() => false); // true：两个空位都被跳过
~~~

### 去重先定义“相同”

对原始值，`Set` 按 SameValueZero 去重并保留首次出现的顺序；对象按身份去重：

~~~javascript
[...new Set([1, 1, NaN, NaN, -0, +0])];      // [1, NaN, 0]
[...new Set([{ id: 1 }, { id: 1 }])].length; // 2：两个对象
~~~

常见的 `filter` + `indexOf` 写法不等价：`indexOf` 用 `===`，`indexOf(NaN)` 永远返回 `-1`，所以每个 `NaN` 都被滤掉；`filter` 还会跳过空位。

~~~javascript
const values = [NaN, NaN, 1, 1];
values.filter((value, index) => values.indexOf(value) === index); // [1]
[...new Set(values)];                                             // [NaN, 1]
~~~

回到案例，`Set` 按对象身份会留下 `first` 和 `retry`。要按 `id` 判重，可以让两次写入用同一个键。`forEach` 在索引 `0` 写入 `"r-104" → first`，跳过索引 `1`，在索引 `2` 把这个键的值换成 `retry`，所以最后只取出金额 `120` 的那份响应。

~~~javascript
function uniqueById(items) {
  const byId = new Map();
  items.forEach(item => byId.set(item.id, item)); // forEach 跳过空位
  return [...byId.values()];
}

uniqueById(rows); // [retry]：保留最后一次写入
~~~

“同 `id` 保留最后一条”是本例的业务策略（重试结果更新），不是 `Map` 推断出来的对象相等。若要按版本号或时间决定哪条更新，必须先比较再决定是否 `set`。输入里若可能有显式 `undefined`，`forEach` 不会跳过它，要在边界另行校验。

结果允许改变顺序、重复项能按同一个比较规则排在一起时，还可以先排序副本，再遍历相邻的项。这个例子要保留每组第一项。按 `id` 比较时，两条 `r-104` 得到 `0`，稳定排序会维持它们的先后，所以留下金额 `0` 的 `first`。这里保留哪一项取决于应用的去重策略。

~~~javascript
function uniqueSorted(items, compare, same) {
  const result = [];
  const presentItems = items.filter(() => true); // 跳过空位，得到稠密副本
  for (const item of presentItems.sort(compare)) {
    if (result.length === 0 || !same(result[result.length - 1], item)) {
      result.push(item);
    }
  }
  return result;
}

const compareId = (left, right) =>
  left.id === right.id ? 0 : left.id < right.id ? -1 : 1;
const sameId = (left, right) => left.id === right.id;

uniqueSorted(rows, compareId, sameId).map(item => item.amount); // [0]
uniqueById(rows).map(item => item.amount);                      // [120]
~~~

`compare` 必须把所有算作重复的项排到一起，`same` 必须和 `compare` 认定同一批项相等。`filter` 已生成副本，`sort` 只重排这个副本，`items` 不受影响。函数假设每个现存元素都是记录、没有显式 `undefined`，外部输入不满足时先校验。需要保持原始出现顺序时，用 `Set` 或 `Map`，不要用排序去重。

### 删除匹配项：返回副本还是原地修改

原数组还要给别人用时，用 `filter` 返回新数组。排除值不多时直接 `includes`；排除列表大时先建 `Set`。`includes` 和 `Set.has` 都按 SameValueZero 比较：

~~~javascript
const removeWithFilter = (items, ...excluded) =>
  items.filter(item => !excluded.includes(item));

const removeWithSet = (items, ...excluded) => {
  const removed = new Set(excluded);
  return items.filter(item => !removed.has(item));
};

removeWithFilter([1, 2, 1, 3], 1); // [2, 3]
removeWithSet([NaN, 1, NaN], NaN); // [1]
~~~

长度为 n 的输入、m 个排除值时，第一种至多做 n×m 次比较；第二种建一次 `Set`，再逐项查询。规范只要求 `Set` 的平均访问时间相对集合大小是次线性的，不规定具体常数。按记录的业务 id 删除时，先从记录取出 id 再比较，不要拿一个“字段相同”的新对象去匹配。

调用方明确要求原地修改时，用 `splice`。例如从 `[1, 1, 2, 3]` 删除所有的 `1`，删掉索引 `0` 之后，第二个 `1` 移到了同一个位置。下一轮仍检查索引 `0`，连续命中的项才能都被删掉。

~~~javascript
function removeInPlace(items, ...excluded) {
  let index = 0;
  while (index < items.length) {
    if (excluded.includes(items[index])) items.splice(index, 1);
    else index += 1;
  }
  return items;
}

const mutable = [1, 1, 2, 3];
removeInPlace(mutable, 1); // mutable 变为 [2, 3]
~~~

每次 `splice` 都要移动后面的元素，大量删除时总成本可能接近平方级；批量删除时，先构造结果数组，或用双指针一次线性压缩。

稀疏数组上两种写法结果不同：`filter` 根本不为空位调用回调；按索引的循环把空位读成 `undefined`，排除列表里若有 `undefined`，空位也会被当成命中删掉。

~~~javascript
[, 1].filter(value => value !== 1);  // []：空位被跳过
removeInPlace([, 1], 1).length;      // 1：删掉 1，空位仍在
removeInPlace([, 1], undefined);     // [1]：空位读成 undefined，被删除
~~~

### 回调参数：map(parseInt) 为什么得到 NaN

`map`、`filter` 的回调都收到 `(value, index, array)` 三个参数。把 `parseInt` 直接传给 `map`，索引就被当成第二个参数 `radix` (进制)：`parseInt("1", 0)` 的进制 0 表示按默认规则，得到 `1`；`parseInt("2", 1)` 的进制 1 无效，得到 `NaN`；`parseInt("3", 2)` 里 `"3"` 不是二进制数字，也是 `NaN`。

~~~javascript
["1", "2", "3"].map(parseInt);                   // [1, NaN, NaN]
["1", "2", "3"].map(text => parseInt(text, 10)); // [1, 2, 3]
["1", "2", "3"].map(Number);                     // [1, 2, 3]
~~~

`Number` 只用第一个参数，所以这里不会把索引当成进制。用箭头函数包装 `parseInt` 时，则可以显式选十进制并控制传入哪些实参。这个做法会在[包装函数一章](#25.%20%E6%80%8E%E6%A0%B7%E5%8C%85%E8%A3%85%E4%B8%80%E4%B8%AA%E5%87%BD%E6%95%B0%E8%80%8C%E4%B8%8D%E5%BC%84%E4%B8%A2%E5%8F%82%E6%95%B0%E3%80%81this%20%E5%92%8C%E7%BB%93%E6%9E%9C%EF%BC%9F)用到。

### 从可迭代对象或类数组创建数组

手上已有一份数据、却需要数组方法时，先看能怎样取出它的元素。`Array.from` 优先使用迭代器，也就是逐项取值的接口；数组和 `Set` 都提供它。没有该接口时，`Array.from` 可以按 `length` 和数字索引读取 array-like object (类数组对象)。第二个参数可在取值时做转换。数组展开只走迭代器，所以能展开 `Set`，但不能展开下面只有 `length` 和索引的对象。

~~~javascript
Array.from(rows);                                // [first, undefined, retry]
Array.from(new Set(["paid", "review", "paid"])); // ["paid", "review"]
Array.from({ 0: "r-104", 1: "r-103", length: 2 }); // ["r-104", "r-103"]
Array.from({ length: 3 }, (_, index) => index * 2); // [0, 2, 4]
// [...{ 0: "r-104", length: 1 }];               // TypeError：不可迭代

Array(3);          // 长度为 3、全是空位的数组
Array.of(3);       // [3]：参数本身作为元素
Array.of(1, 2, 3); // [1, 2, 3]
~~~

DOM 查询返回的 `NodeList`、`HTMLCollection` 常用 `Array.from` 转成快照，见[怎样查询和修改 DOM，才拿到并改到预期的节点？](#3.%20%E6%80%8E%E6%A0%B7%E6%9F%A5%E8%AF%A2%E5%92%8C%E4%BF%AE%E6%94%B9%20DOM%EF%BC%8C%E6%89%8D%E6%8B%BF%E5%88%B0%E5%B9%B6%E6%94%B9%E5%88%B0%E9%A2%84%E6%9C%9F%E7%9A%84%E8%8A%82%E7%82%B9%EF%BC%9F)；迭代协议本身见[迭代器和生成器怎样按需产出值，提前退出时怎样清理？](#29.%20%E8%BF%AD%E4%BB%A3%E5%99%A8%E5%92%8C%E7%94%9F%E6%88%90%E5%99%A8%E6%80%8E%E6%A0%B7%E6%8C%89%E9%9C%80%E4%BA%A7%E5%87%BA%E5%80%BC%EF%BC%8C%E6%8F%90%E5%89%8D%E9%80%80%E5%87%BA%E6%97%B6%E6%80%8E%E6%A0%B7%E6%B8%85%E7%90%86%EF%BC%9F)。`Array.from(string)` 按 Unicode 码点拆分字符串，但用户感知的一个字符可能由多个码点组成，见[文本算法应按码元、码点还是字素簇处理？](../../engineering-foundations/computation/text-units-and-unicode.md)。

### 排序：默认按字符串比较

`sort` 原地排序。不传比较函数时，先把元素转成字符串再按 UTF-16 码元比较，所以数字排序必须传比较函数。`undefined` 一律排到最后，空位排在 `undefined` 之后。

~~~javascript
[1, 11, 2].sort();                        // [1, 11, 2]："11" < "2"
[10, 9, 1].sort();                        // [1, 10, 9]
[1, 11, 2].sort((left, right) => left - right); // [1, 2, 11]
[undefined, 3, , 1].sort();               // [1, 3, undefined, <1 empty item>]
~~~

自 ES2019 起规范要求排序稳定：比较结果相等的元素保持原有相对顺序，前面的 `uniqueSorted` 就依赖这一点。数组只归当前调用者持有时，可以直接 `sort`。若排序后还要让其他调用者读原顺序，主线一的写法是先 `[...records]` 再 `sort`。漏掉复制时，其他调用者也会看见 April 被移到前面。ES2023 的 `toSorted` 把这两步合成一个返回新数组的操作，比较规则相同，行对象仍共享。旧运行时可保留显式复制。

~~~javascript
const oldest = records.toSorted((a, b) => a.date.localeCompare(b.date));
oldest.map(record => record.label); // ["April report", "May report"]
records.map(record => record.label); // ["May report", "April report"]：原数组不变
oldest[0] === records[1];            // true：只是新顺序，行对象仍共享
~~~

`date` 用固定宽度的 `YYYY-MM-DD`，年、月、日按从大到小的单位排列，所以上例可直接比较字符串。当前列表是稠密的。如果要给稀疏数组排序并保留空位，可用 `slice()` 复制后 `sort()`，而 `toSorted()` 会把末尾的空位写成 `undefined`。旧运行时是否支持 `toSorted`，见[新 API 的运行时支持检查](#32.%20%E7%94%A8%E4%B8%80%E4%B8%AA%E6%96%B0%20API%20%E4%B9%8B%E5%89%8D%EF%BC%8C%E6%80%8E%E6%A0%B7%E7%A1%AE%E8%AE%A4%E8%BF%90%E8%A1%8C%E6%97%B6%E7%9C%9F%E7%9A%84%E6%94%AF%E6%8C%81%EF%BC%9F)。新排序后的行对象为何仍共享，下一章接着讲。50,000 行的排序耗时怎样测，见[从性能指标走到证据](#55.%20%E7%94%A8%E6%88%B7%E8%A7%89%E5%BE%97%E6%85%A2%E6%97%B6%EF%BC%8C%E6%80%8E%E6%A0%B7%E4%BB%8E%E6%8C%87%E6%A0%87%E8%B5%B0%E5%88%B0%E8%AF%81%E6%8D%AE%EF%BC%9F)。

### 展平：flat 与旧写法的空位差异

只有一层、且输入很小的稠密数组，用 `[].concat(...items)` 就能拼接。`flat(depth)` 返回展平后的新数组，由调用者选层数，默认一层；可展开的元素必须是数组。`flat(Infinity)` 不检测循环，深度仍要受控。

下图把两个空位放在不同的嵌套层，比较展开后拼接、`flat` 和按索引递归会留下哪些元素。

![外层和内层各有一个空位，三种展平写法分别留下 undefined 和空位、只留下 1、留下两个 undefined 和 1](../../frontend/javascript/resources/sparse-array-flattening.svg)

~~~javascript
const sparseNested = [, [, 1]];
[].concat(...sparseNested);     // [undefined, <1 empty item>, 1]
sparseNested.flat(Infinity);    // [1]
[1, [2, [3]], 4].flat();        // [1, 2, [3], 4]
[1, [2, [3]], 4].flat(Infinity); // [1, 2, 3, 4]
~~~

`flat` 只跳过它访问的层中的空位。下面的递归循环会读取每层的所有索引，即使该索引没有元素；嵌套极深时还可能耗尽调用栈。

~~~javascript
function flattenNested(items) {
  const result = [];
  function append(list) {
    for (let index = 0; index < list.length; index += 1) {
      const value = list[index];
      if (Array.isArray(value)) append(value);
      else result.push(value);
    }
  }
  append(items);
  return result;
}

flattenNested([1, [2, [3]], 4]); // [1, 2, 3, 4]
flattenNested([, [, 1]]);        // [undefined, undefined, 1]
~~~

还可以反复执行 `[].concat(...items)`，每轮展平一层，直到没有嵌套数组：

~~~javascript
function flattenByLevels(items) {
  while (items.some(Array.isArray)) items = [].concat(...items);
  return items;
}
~~~

这种写法问题更多：每轮都复制整个数组，展开可能超过实参数量上限（见下一节），空位行为也与 `flat` 不同；输入本来没有嵌套时，它直接返回原数组而不是副本；某个嵌套数组若设了 `Symbol.isConcatSpreadable = false`，`some(Array.isArray)` 仍会发现它，`concat` 却不展开，循环永远不会结束。

展平的层数、空位语义和是否返回新数组都是接口行为，选写法前先定下来。

### 大数组不要展开成实参

`Math.max(...values)` 和 `Math.max.apply(null, values)` 都把每个元素变成一个函数实参。实参数量有引擎上限，数组很大时会抛 `RangeError`。已有的一次 Node.js v26.13.1 实测中，120,000 项的调用通过，150,000 项的调用抛错。用循环累积当前最大值，每次只给 `Math.max` 两个参数；这个版本沿用它的数值转换规则，遇到 `NaN` 会继续传出 `NaN`。

~~~javascript
function maxOfNumbers(values) {
  let max = -Infinity;
  for (const value of values) {
    max = Math.max(max, value);
  }
  return max;
}

maxOfNumbers([]);        // -Infinity
maxOfNumbers([7, NaN]);  // NaN
maxOfNumbers([, 7]);     // NaN：迭代器把空位读成 undefined，转成数字是 NaN
~~~

业务若把空位视为不存在，就改用跳过空位的遍历（`forEach` 或 `reduce`）；空输入返回什么、遇到 `NaN` 怎么办，由调用方决定。`[].concat(...items)`、`push(...items)` 也有同样的上限。

### Map：键按 SameValueZero 匹配，位置按首次插入

`Map` 的键可以是任意值。数字 `7` 和字符串 `"7"` 是两个键；同一个对象作键能查回条目，字段相同但分别创建的对象是两个键。`NaN` 能作键并被查回，`+0` 和 `-0` 是同一个键。更新已有键只替换值，不改变遍历位置；删除后再插入，才移到末尾。

~~~javascript
const byId = new Map();
byId.set(7, { name: "Ada" });
byId.set("7", { name: "Grace" });
byId.get(7);  // { name: "Ada" }
byId.size;    // 2

const firstKey = { id: "r-104" };
const copiedKey = { id: "r-104" };
const byObject = new Map([[firstKey, "selected"], ["next", "another"]]);

byObject.get(copiedKey);          // undefined：字段相同，身份不同
byObject.set(firstKey, "reviewed");
[...byObject.keys()];             // [firstKey, "next"]：更新不移动位置
byObject.delete(firstKey);
byObject.set(firstKey, "reselected");
[...byObject.keys()];             // ["next", firstKey]：删后再插，位于末尾
~~~

常用操作是 `set`、`get`、`has`、`delete`、`clear` 和 `size`。`keys()`、`values()`、`entries()` 分别逐项交出键、值或键值对。`for (const [key, value] of byObject)` 直接取键值对；改用 `forEach` 时，回调顺序是 `(value, key, map)`。

`get(key)` 返回 `undefined` 时，可能是没有这个键，也可能是键存在且存了 `undefined`；要区分就用 `has`：

~~~javascript
const optionalValue = new Map([["cached", undefined]]);
[optionalValue.get("cached"), optionalValue.has("cached")];   // [undefined, true]
[optionalValue.get("missing"), optionalValue.has("missing")]; // [undefined, false]
~~~

上面的去重把 `first.id` 当键。给一个具体的行对象附加状态时，则保留对象本身作键。

~~~javascript
const metadataByRow = new Map([[first, { selected: true }]]);
metadataByRow.get(first).selected; // true
metadataByRow.has(retry);       // false：重试记录是另一个对象
~~~

### Set：成员语义与 ES2025 集合运算

`Set` 保存不重复的成员，按插入顺序遍历；删除后再添加，成员移到末尾。它同样用 SameValueZero 判重：

~~~javascript
const tags = new Set(["js", "runtime", "js"]);
tags.add("language");
[...tags];                                  // ["js", "runtime", "language"]
[...new Set([first.id, retry.id])];         // ["r-104"]：按业务 ID
new Set([first, retry]).size;               // 2：按对象身份
~~~

常用操作是 `add`、`has`、`delete`、`clear` 和 `size`。`keys()` 与 `values()` 产出相同成员；`entries()` 为了和 `Map` 兼容，产出 `[value, value]`；`forEach` 的参数是 `(value, value, set)`。

找出用户启用且当前可用的功能，可以遍历启用集合，用可用集合的 `has` 做过滤。只有一处时，手写过滤也便于固定展示顺序。多处都要做交、差和包含判断时，可以复用 ECMAScript 2025 的集合运算。先看 `intersection` (交)怎样保留两边都有的成员，再看它为什么也接受 `Map`。

运算要写在真正的 `Set` 上。传给它的参数只要能报告规模、判断成员、逐个交出键，就可以作为 set-like object (类 Set 对象)。

- `size`：转成数值后为 `NaN` 抛 `TypeError`，转成整数后为负则抛 `RangeError`；
- `has(value)`：判断成员，不可调用抛 `TypeError`；
- `keys()`：返回带 `next` 方法的迭代器，不可调用抛 `TypeError`。

`Map` 的 `size`、`has` 和 `keys` 正好都以键为单位，所以它可以拿键参与运算。数组缺少 `size` 和 `has`，即使能被 `for...of` 遍历也无法作为这类参数。

~~~javascript
const enabled = new Set(["search", "export"]);
const available = new Set(["search", "export", "admin"]);
[...enabled.intersection(available)]; // ["search", "export"]
enabled.isSubsetOf(available);        // true

const availableByName = new Map([["search", true], ["admin", true]]);
[...enabled.intersection(availableByName)]; // ["search"]：按 Map 的键
~~~

求交还涉及结果顺序。`intersection` 选择较小的一侧来遍历，两侧一样大时遍历接收者。下面让同样的 `"review"` 和 `"export"` 在两侧以相反的顺序出现，分别看两种大小关系下的输出。

~~~javascript
const requestedInOrder = new Set(["review", "export", "search"]);
const supported = new Set(["export", "review"]);
[...requestedInOrder.intersection(supported)]; // ["export", "review"]

const sameSizeRequest = new Set(["review", "export"]);
[...sameSizeRequest.intersection(supported)];  // ["review", "export"]

const arrayAsKeys = {
  size: 2,
  has(value) { return supported.has(value); },
  keys() { return ["export", "review"]; }, // 返回数组，不是迭代器
};
// requestedInOrder.intersection(arrayAsKeys); // TypeError
~~~

`requestedInOrder` 有 3 项，`supported` 有 2 项，算法走参数的 `keys()`，所以 `export` 在前。两个集合都有 2 项时，算法改走接收者的顺序，用参数的 `has` 逐项判断，`review` 在前。`arrayAsKeys` 也报告 `size: 2`，但它的 `keys()` 被调用后交出的是数组，无法直接调用 `next()`，所以抛错。展示顺序若须固定，可以按业务顺序过滤或给结果显式排序。

同一组 API 还包括 `union` (并)、`difference` (差)、`symmetricDifference` (对称差)，以及判断关系的 `isSubsetOf`、`isSupersetOf`、`isDisjointFrom`。

> [!info] 支持情况（MDN，核对于 2026-11-17）
> Set 运算方法自 2024 年 6 月起在主流浏览器当前版本中可用（Chrome 122、Firefox 127、Safari 17）。面向更旧的运行时，先按[用一个新 API 之前，怎样确认运行时真的支持？](#32.%20%E7%94%A8%E4%B8%80%E4%B8%AA%E6%96%B0%20API%20%E4%B9%8B%E5%89%8D%EF%BC%8C%E6%80%8E%E6%A0%B7%E7%A1%AE%E8%AE%A4%E8%BF%90%E8%A1%8C%E6%97%B6%E7%9C%9F%E7%9A%84%E6%94%AF%E6%8C%81%EF%BC%9F)的方法确认。

### 普通对象作字典

`{ id, amount, owner }` 这样的固定字段用普通对象即可。用它做字典时，[属性键转换](#%E5%B1%9E%E6%80%A7%E9%94%AE%E5%8F%AA%E6%9C%89%E5%AD%97%E7%AC%A6%E4%B8%B2%E5%92%8C%20Symbol)会让 `123` 和 `"123"` 撞到同一处；[无原型字典](#%E6%B2%A1%E6%9C%89%E5%8E%9F%E5%9E%8B%E7%9A%84%E5%AD%97%E5%85%B8%E4%B8%8E%E5%AF%B9%E8%B1%A1%E5%BD%A2%E7%8A%B6)能避开继承键，仍沿用同样的键转换。如果键恰好是 `"104"`、`"103"` 这类数字形式的 ID，还要看枚举顺序是否符合业务需求。

~~~javascript
const rowsByNumber = { "104": "May report", "103": "April report" };
Object.keys(rowsByNumber); // ["103", "104"]
~~~

两个键都满足[普通对象的数组索引排序规则](#%E5%88%97%E4%B8%BE%E4%B8%8E%E5%A4%8D%E5%88%B6%E5%B1%9E%E6%80%A7%EF%BC%9Akeys%E3%80%81entries%E3%80%81assign%20%E4%B8%8E%E5%B1%95%E5%BC%80)，所以 `103` 在前。处理结果依赖插入顺序时，可用 `Map` 保留先写 `104`、后写 `103` 的顺序。

### 成本与生命周期也是选择条件

规范要求 `Map`、`Set` 和弱集合的平均访问时间相对集合大小是次线性的，但不规定必须用哈希表或做到常数时间。总成本还取决于外围算法：过滤 n 项时若每一项都重建一张同样的查找表，建表成本就付了 n 次。

`Map` 强引用当前条目的键和值，`Set` 强引用当前成员：只要集合可达，这些对象就不会被回收。替换某个键的值后，旧值不再被集合引用；删除条目也会解除引用。为对象记的元数据若不该延长对象的寿命，用 `WeakMap` (弱映射)；它不提供遍历、`size`，也没有确定的清理时间，见[对象什么时候能被回收，弱引用能帮什么、不能帮什么？](#33.%20%E5%AF%B9%E8%B1%A1%E4%BB%80%E4%B9%88%E6%97%B6%E5%80%99%E8%83%BD%E8%A2%AB%E5%9B%9E%E6%94%B6%EF%BC%8C%E5%BC%B1%E5%BC%95%E7%94%A8%E8%83%BD%E5%B8%AE%E4%BB%80%E4%B9%88%E3%80%81%E4%B8%8D%E8%83%BD%E5%B8%AE%E4%BB%80%E4%B9%88%EF%BC%9F)。

### Lodash 实例：先看返回值和是否修改输入

> [!info] 版本
> 本节以 Lodash 4.18.1（2026-04-01 发布）为准，示例在 npm 安装的 4.18.1 上复跑于 2026-11-26。

只按日期排序，原生 `toSorted` 和一个比较函数就够了。若已有 Lodash，还要在日期相同时按 ID 降序，可以用 `_.orderBy(records, ["date", "id"], ["asc", "desc"])` 表达这两个顺位。下面先沿用只有一个排序条件的 `records`，便于和上文的 `toSorted` 比较输入与结果。

`_.orderBy` 按指定字段和方向返回新数组，不改输入；`_.sortBy` 同样返回新数组，只按升序。和 `toSorted` 一样，新数组只是行引用的新顺序：

~~~javascript
const oldest = _.orderBy(records, ["date"], ["asc"]);
oldest.map(record => record.label);  // ["April report", "May report"]
records.map(record => record.label); // ["May report", "April report"]
oldest[0] === records[1];            // true：仍共享 April 行对象
~~~

报表页的排序方式由 URL 的 `sort` 决定。组件拿到完整数据时才适合本地排序；客户端只拿到分页中的一页时，本地排序只排了这一页，得不到正确的整体顺序。排序状态归谁，见[一份界面状态该由谁持有？](#39.%20%E4%B8%80%E4%BB%BD%E7%95%8C%E9%9D%A2%E7%8A%B6%E6%80%81%E8%AF%A5%E7%94%B1%E8%B0%81%E6%8C%81%E6%9C%89%EF%BC%9F)。

常用方法按上文的几个决策查阅。去重看判等，遍历看空位，变换还要看返回的对象是否与输入共享。

| 方法 | 契约 |
|---|---|
| `_.uniq(array)` | 返回保留首次出现顺序的新数组，按 SameValueZero 判等，`_.uniq([1, 1, NaN, NaN, -0, 0])` 为 `[1, NaN, 0]`；只要原生值去重时，`[...new Set(array)]` 同样清楚 |
| `_.compact(array)` | 返回去掉所有假值的新数组，包括 `0`、`false`、`""`、`NaN`；清理指标数组时会删掉合法的 `0`。行对象本身是真值，不会因字段为 `0` 被删 |
| `_.keys(object)` | 普通对象返回自有可枚举字符串键；稀疏数组会把空位也列为索引，`_.keys([, "April"])` 为 `["0", "1"]`，而 `Object.keys` 只给 `["1"]` |
| `_.concat(array, ...values)` | 返回浅拼接的新数组；传入的数组只展开一层，`_.concat([1], [2, [3]], 4)` 为 `[1, 2, [3], 4]` |
| `_.drop(array, n = 1)` | 返回去掉前 `n` 项的新切片 |
| `_.find(collection, predicate, fromIndex = 0)` | 返回第一条匹配项，不返回全部匹配行 |
| `_.each(collection, iteratee)` | 遍历后返回原集合本身；`_.forEach` 是别名，不能当作变换后的新列表 |
| `_.times(n, iteratee)` | 调用 `iteratee` n 次并返回结果数组 |
| `_.uniqueId(prefix)` | 只用当前 Lodash 模块实例里的递增计数器（`row-1`、`row-2`……）；受先前调用影响，跨进程或多份模块不保证唯一，也不是安全令牌。列表行用服务端稳定的 `id` |

路径明确时，原生的可选链、`flat`、`Set`、`toSorted` 或对象展开通常更易读。按方法导入能帮构建器裁剪依赖，但最终包体还受模块格式和构建配置影响，要用生产产物测量，见[构建器怎样把源码变成可部署的文件？](#50.%20%E6%9E%84%E5%BB%BA%E5%99%A8%E6%80%8E%E6%A0%B7%E6%8A%8A%E6%BA%90%E7%A0%81%E5%8F%98%E6%88%90%E5%8F%AF%E9%83%A8%E7%BD%B2%E7%9A%84%E6%96%87%E4%BB%B6%EF%BC%9F)。Lodash 的 `_.debounce` 见[怎样包装一个函数而不弄丢参数、this 和结果？](#25.%20%E6%80%8E%E6%A0%B7%E5%8C%85%E8%A3%85%E4%B8%80%E4%B8%AA%E5%87%BD%E6%95%B0%E8%80%8C%E4%B8%8D%E5%BC%84%E4%B8%A2%E5%8F%82%E6%95%B0%E3%80%81this%20%E5%92%8C%E7%BB%93%E6%9E%9C%EF%BC%9F)。

### 选好集合之后：副本里到底有什么

`uniqueById(rows)` 留下的是 `retry` 本身，`toSorted` 也只是重新排列了 `records` 中的行引用。这些结果可以拿来显示，但如果编辑抽屉把其中一行的负责人改掉，列表也可能看到变化。下一章沿对象之间的引用追查 [编辑快照需要复制哪些对象](#23.%20%E5%A4%8D%E5%88%B6%E4%B8%80%E4%B8%AA%E5%AF%B9%E8%B1%A1%E5%88%B0%E5%BA%95%E5%A4%8D%E5%88%B6%E4%BA%86%E4%BB%80%E4%B9%88%EF%BC%9F)。

> [!info]- 来源
> - 数组方法对缺失索引的处理（`HasProperty` 检查、`find` 系列直接读取）、回调参数、`concat`、`flat`、`toSorted` 等副本方法（“空位”“回调参数”“展平”）：[ECMAScript 2026 §23.1.3 Properties of the Array Prototype Object](https://tc39.es/ecma262/2026/multipage/indexed-collections.html)，含 [§23.1.3.2 concat](https://tc39.es/ecma262/2026/multipage/indexed-collections.html#sec-array.prototype.concat)、[§23.1.3.13 flat](https://tc39.es/ecma262/2026/multipage/indexed-collections.html#sec-array.prototype.flat)、[§23.1.3.34 toSorted](https://tc39.es/ecma262/2026/multipage/indexed-collections.html#sec-array.prototype.tosorted)。
> - 排序的默认字符串比较、稳定性、`undefined` 与空位的放置（“排序”）：[ECMAScript 2026 §23.1.3.30 Array.prototype.sort 与 §23.1.3.30.1 SortIndexedProperties](https://tc39.es/ecma262/2026/multipage/indexed-collections.html#sec-array.prototype.sort)。
> - `for...in` 与 `for...of` 的枚举与迭代（“空位”）：[ECMAScript 2026 §14.7.5](https://tc39.es/ecma262/2026/multipage/ecmascript-language-statements-and-declarations.html#sec-for-in-and-for-of-statements)；数组迭代器按索引读取：[§23.1.3.38 Array.prototype.values](https://tc39.es/ecma262/2026/multipage/indexed-collections.html#sec-array.prototype.values)；`Object.hasOwn` 只查自有属性：[§20.1.2.14](https://tc39.es/ecma262/2026/multipage/fundamental-objects.html#sec-object.hasown)，访问于 2026-11-12。
> - `Array.from`、`Array.of`（“从可迭代对象或类数组创建数组”）：[ECMAScript 2026 §23.1.2.1、§23.1.2.4](https://tc39.es/ecma262/2026/multipage/indexed-collections.html#sec-array.from)。
> - `Math.max` 的实参处理（“大数组不要展开成实参”）：[ECMAScript 2026 §21.3.2.25](https://tc39.es/ecma262/2026/multipage/numbers-and-dates.html#sec-math.max)；120,000 / 150,000 元素的阈值为本轮在 Node.js v26.13.1 / V8 14.6.202.34-node.40 实测，2026-11-26。
> - `Map`/`Set` 的键与成员比较、遍历顺序、平均次线性访问要求，以及强集合与弱集合的引用边界（“Map”“Set”“成本与生命周期”）：[ECMAScript 2026 §24.1–24.4 Keyed Collections](https://tc39.es/ecma262/2026/multipage/keyed-collections.html)；[§7.2.10 SameValueZero](https://tc39.es/ecma262/2026/multipage/abstract-operations.html#sec-samevaluezero)。
> - Set 运算与 set-like 参数契约、`intersection` 遍历较小一侧（“Set：成员语义与 ES2025 集合运算”）：[ECMAScript 2025 §24.2.1.2 GetSetRecord、§24.2.4.5–24.2.4.16](https://tc39.es/ecma262/2025/multipage/keyed-collections.html#sec-getsetrecord)、[§24.2.4.9 Set.prototype.intersection](https://tc39.es/ecma262/2025/multipage/keyed-collections.html#sec-set.prototype.intersection)。
> - Set 运算的浏览器支持（Chrome 122、Firefox 127、Safari 17，2024 年 6 月起 Baseline Newly available）：[MDN Set.prototype.intersection](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Set/intersection)，核对于 2026-11-17。
> - 普通对象键顺序与键转换（“普通对象作字典”）：[ECMAScript 2026 §10.1.11.1 OrdinaryOwnPropertyKeys](https://tc39.es/ecma262/2026/multipage/ordinary-and-exotic-objects-behaviours.html#sec-ordinaryownpropertykeys)、[§20.1.2.19 Object.keys](https://tc39.es/ecma262/2026/multipage/fundamental-objects.html#sec-object.keys)、[§7.1.19 ToPropertyKey](https://tc39.es/ecma262/2026/multipage/abstract-operations.html#sec-topropertykey)。
> - Lodash 方法契约（“Lodash 实例”）：[Lodash 4.18.1 release](https://github.com/lodash/lodash/releases/latest)（发布于 2026-04-01）、[Lodash 4.18.1 API 文档](https://github.com/lodash/lodash/blob/4.18.1/doc/README.md)、[稀疏数组键枚举实现](https://github.com/lodash/lodash/blob/4.18.1/lodash.js#L2430)，原稿核验 2026-11-12；本轮复跑 2026-11-26。
> - 本章其余示例在 Node.js v26.13.1 / V8 14.6.202.34-node.40 复跑，2026-11-26；原稿核对环境为 Node.js v26.13.0，2026-11-12。
## 23. 复制一个对象到底复制了什么？

上一章排序得到一个新数组，里面仍是原来的行对象。若把它交给编辑抽屉，修改 `owner.name` 可能连原列表一起改掉。要做可撤销的编辑，需要知道哪些对象要独立复制，以及原数据里各处指向同一个对象的关系是否要保留。

### 案例：编辑前先存一份快照

快照例子取编辑前的一份列表：May 行 `r-104` 用第一次响应的金额 `0`，April 行 `r-103` 的金额另设为 `120`。两条不同的行共用负责人 Ada，页面的 `focusedOwner` 也指向她。把对象看成节点，把属性指向的对象看成连线，就得到 object graph (对象图)。示例再加一条 `self` 引用指回报表根对象，用来检验复制遇到循环时会发生什么。

~~~javascript
const sharedOwner = { id: "u-17", name: "Ada" };
const report = {
  rows: [
    { id: "r-104", amount: 0, owner: sharedOwner },
    { id: "r-103", amount: 120, owner: sharedOwner },
  ],
  focusedOwner: sharedOwner,
};
report.self = report;
~~~

这张图有 5 个对象：根 `report`、`rows` 数组、两条行记录和 `sharedOwner`。`sharedOwner` 被三处引用。

“复制”要回答的不止“嵌套对象有没有复制”，而是五个问题：

1. 哪些节点得到新身份，哪些仍与原图共享？
2. 原图里多处指向同一节点的 shared reference (共享引用)，副本里是否仍指向同一个节点？
3. cyclic reference (循环引用)怎样处理？
4. 原型、属性描述符、getter、`Map` 条目这类内部状态保留多少？
5. 二进制缓冲区这类底层资源是复制、共享还是转移？

| 方式 | 新建哪些节点 | 共享引用与循环 | 原型与特殊对象 |
|---|---|---|---|
| 浅复制（展开、`slice`、`Object.assign`） | 只处理最外层，可写入已有目标 | 内层仍与原图共享 | 具体写入行为由各 API 决定 |
| JSON 往返 | 解析出的对象都是新的 | 共享被拆成多份；循环抛错 | 只留 JSON 能表示的值 |
| `structuredClone` | 为支持克隆的对象建立副本 | 保留图内共享与循环 | 标准类型按各自规则处理；部分底层资源还能共享或转移 |
| 手写深拷贝 | 由契约决定 | 用记忆表可以保留 | 由契约决定 |

本例需要隔离原图，同时保留副本内的共享和循环。先看排序时那种浅复制在哪一步失效。

### 浅复制只新建最外层

浅复制新建最外层的数组或对象，里面装的仍是原来的引用。这是上一章那几个结果的共同原因：`toSorted`、`filter` 返回的新数组里，行对象仍和原数组共享。

先拿集合章两次响应组成的 `rows = [first, , retry]` 对比索引 `1`。它有便于观察的空位；本章的编辑列表 `report.rows` 则包含两条不同的行。

| 写法 | 新数组的索引 1 | 现存记录及其 `owner` |
|---|---|---|
| `rows.slice()`、`rows.concat()` | 仍是空位 | 共享 |
| `[...rows]`、`Array.from(rows)` | 显式 `undefined`（走迭代器） | 共享 |
| `structuredClone(rows)` | 仍是空位 | 新对象 |
| `JSON.parse(JSON.stringify(rows))` | `null` | 新对象 |

~~~javascript
const slicedRows = rows.slice();
const spreadRows = [...rows];

Object.hasOwn(slicedRows, 1);          // false：slice 保留空位
Object.hasOwn(spreadRows, 1);          // true：展开写入显式 undefined
slicedRows[0] === rows[0];             // true：同一条记录
spreadRows[0].owner === rows[0].owner; // true：嵌套对象也共享
spreadRows[0].owner.name = "Grace";
rows[0].owner.name;                    // "Grace"：原数组也看到了修改
~~~

`concat` 也返回浅复制的新数组，但它按 `Symbol.isConcatSpreadable` 决定是否展开参数，与数组展开并不总是等价：展开要求输入可迭代；`concat` 能展开设置了这个符号的类数组对象，即使它不可迭代。

~~~javascript
const concatOnly = { 0: "x", length: 1, [Symbol.isConcatSpreadable]: true };
[1].concat(concatOnly); // [1, "x"]
// [...concatOnly];     // TypeError：没有迭代器
~~~

对象展开 `{ ...source }` 和 `Object.assign` 都会浅复制自有可枚举属性。前者在新对象上直接定义属性，后者写入目标对象时可能触发 setter。[对象展开与 `Object.assign` 怎样复制属性](#%E5%88%97%E4%B8%BE%E4%B8%8E%E5%A4%8D%E5%88%B6%E5%B1%9E%E6%80%A7%EF%BC%9Akeys%E3%80%81entries%E3%80%81assign%20%E4%B8%8E%E5%B1%95%E5%BC%80)

浅复制够用的条件很明确：只改最外层，或者内层对象本来就不会被修改。不可变更新（每层改动都新建该层对象，未改的层沿用旧引用）就是有意利用这一点：它只复制改动路径上的节点，其余节点共享。

### JSON 往返：只保留 JSON 能表示的部分

`JSON.parse(JSON.stringify(value))` 先把值写成 JSON 文本，再解析出新值。报表快照有循环，一序列化就会在 `self` 处失败。先用一个只保留两条共享引用的小对象观察另一个问题：文本只会写出两份 Ada 的字段，解析后便会创建两次对象。

~~~javascript
const jsonShared = { id: "u-17", name: "Ada" };
const jsonSource = { first: jsonShared, second: jsonShared };
const jsonCopy = JSON.parse(JSON.stringify(jsonSource));
jsonCopy.first !== jsonCopy.second; // true：共享引用被拆成两个对象

JSON.stringify([, undefined, NaN]);     // "[null,null,null]"
JSON.stringify({ notFinite: Infinity }); // '{"notFinite":null}'
~~~

在没有自定义 `toJSON` 或 `replacer` 时，各类值的去向是：

- **`Date`**：有效日期经 `Date.prototype.toJSON()` 变成 ISO 时间字符串，解析回来仍是字符串。
- **`Map`、`Set`**：条目存在内部槽里，不是自有可枚举属性，所以（没有额外自有可枚举属性时）变成 `{}`。
- **对象属性**：值为 `undefined`、函数或 `Symbol` 的属性被省略；Symbol 键属性不参与。
- **数组元素**：按 `length` 逐个索引读取；值为 `undefined`、函数或 `Symbol` 的元素，以及原型链上也没有值的空位，都变成 `null`。原型链若为空位提供了值，写出的就是那个值。
- **数值**：`NaN`、`Infinity`、`-Infinity` 变成 `null`，`-0` 变成 `0`。
- **`BigInt` 和循环引用**：抛 `TypeError`。

~~~javascript
const inheritedArrayPrototype = Object.create(Array.prototype);
inheritedArrayPrototype[0] = "inherited";
const inheritedHole = [];
Object.setPrototypeOf(inheritedHole, inheritedArrayPrototype);
inheritedHole.length = 1;
JSON.stringify(inheritedHole); // '["inherited"]'：原型链提供了索引 0

function stringifyErrorName(value) {
  try {
    JSON.stringify(value);
    return "serialized";
  } catch (error) {
    return error.name;
  }
}
stringifyErrorName({ amount: 1n }); // "TypeError"
stringifyErrorName(report);         // "TypeError"：report.self 构成循环
~~~

自定义 `toJSON` 或 `replacer` 能改变部分结果，但那是在按 JSON 契约转换数据，不再是对象图复制。所以 JSON 往返只在数据契约本来就是 JSON 值、且共享引用、原型和特殊数值的上述变化都能接受时才合适。案例的 `report` 有循环，不满足这个条件。

### structuredClone：复制对象图，保留图内关系

只需要传输契约内的 JSON 值时，可以沿用上一节的序列化往返。但报表的 `self` 会让它抛错，即使先删掉 `self`，原本共用的负责人也会变成多个独立对象。编辑快照需要新对象，同时保留这三处引用连着同一个人。结构化克隆把图内关系一并复制，代价是按宿主的可克隆类型处理，类的原型方法等需要另行恢复。

structured clone (结构化克隆)靠一张记忆表保留图里的引用关系。序列化一个对象时，先登记它，再处理它指向的对象。追到 `rows[0].owner` 时登记 `sharedOwner`，再看到 `rows[1].owner` 和 `focusedOwner` 时，都复用那一项。读到 `self` 时，根对象已经登记过，因而可以直接引用它的登记项。

`structuredClone(value)` 是宿主提供的入口，在浏览器中按 WHATWG HTML 标准执行，Node.js 也实现了它。中间记录与 realm (执行域)无关，反序列化时才在相应的 realm 中创建新对象。对报表来说，三条负责人引用都落到同一个新节点，`self` 则回到新根。

把案例的 `report` 交给它：

~~~javascript
const snapshot = structuredClone(report);
snapshot !== report;                                // true：根对象是新的
snapshot.self === snapshot;                         // true：循环回到副本根
snapshot.rows[0].owner === snapshot.rows[1].owner;  // true：共享关系保留
snapshot.focusedOwner === snapshot.rows[0].owner;   // true
snapshot.rows[0].owner !== sharedOwner;             // true：与原图分离
~~~

![输入报表对象图与 structuredClone 输出对象图：self 回到副本根，三条 owner 引用仍指向共享的 owner 副本](../../frontend/javascript/resources/copying-object-graph-structured-clone.svg)

*编号用来对照克隆前后的对象，撇号表示新的身份。从下半部分沿 `self` 回到 `#1′`，再沿两条 `owner` 和一条 `focusedOwner` 到 `#5′`。五个节点都已替换为副本，这四条引用的连接关系一致。*

克隆不是绕过代码直接复制对象内部。对普通对象和数组，它只读取自有、可枚举的字符串键：getter 会被执行，读到的值在副本中成为普通数据属性；Symbol 键和不可枚举属性被跳过。

~~~javascript
const metadataKey = Symbol("metadata");
let getterReads = 0;
const propertyInput = {};
Object.defineProperty(propertyInput, "label", {
  enumerable: true,
  get() {
    getterReads += 1;
    return "May report";
  },
});
Object.defineProperty(propertyInput, "internal", {
  enumerable: false,
  value: () => "hidden",
});
propertyInput[metadataKey] = Symbol("not visited");

const propertyCopy = structuredClone(propertyInput);
getterReads;                // 1：克隆时执行了 getter
Object.keys(propertyCopy);  // ["label"]
Object.getOwnPropertyDescriptor(propertyCopy, "label");
// { value: "May report", writable: true, enumerable: true, configurable: true }
propertyCopy[metadataKey];  // undefined
~~~

不可枚举的 `internal` 虽然是函数，却因为被跳过而没有导致报错。其他类型按各自的规则处理：

- **有序列化步骤的标准对象**：`Date`、`RegExp`、`Map`、`Set`、`ArrayBuffer`、typed array (类型化数组)、`Error` 等，内部槽里的数据按类型复制；额外挂在对象上的属性不一定参与，例如 `Map` 的条目会复制，自己加的 `note` 属性不会。平台对象能否克隆，取决于该接口是否定义了序列化步骤。
- **用户自定义类的实例**：自有可枚举字符串键上的值按普通对象处理。类原型上的方法与访问器不会进入结果，自有的可枚举 getter 仍会在读取时执行。
- **拒绝的值**：函数、`WeakMap`、`Symbol` 值、`Proxy` 和普通 DOM `Node` 不能序列化；对象图中任何待复制的位置出现它们，调用就抛 `DataCloneError`。
- **`BigInt`**：与 JSON 不同，可以克隆。

~~~javascript
structuredClone(9007199254740993n); // 9007199254740993n

const mapWithExpando = new Map([["r-104", 120]]);
mapWithExpando.note = "visible only on the input";
const clonedMap = structuredClone(mapWithExpando);
clonedMap.get("r-104"); // 120：条目保留
clonedMap.note;         // undefined：扩展属性没有复制

class ReportRow {
  constructor() { this.id = "r-104"; }
  label() { return this.id; }
}
const classCopy = structuredClone(new ReportRow());
Object.getPrototypeOf(classCopy) === Object.prototype; // true
classCopy.label;                                       // undefined：方法没有复制

function cloneErrorName(value) {
  try {
    structuredClone(value);
    return "cloned";
  } catch (error) {
    return error.name;
  }
}
cloneErrorName(() => {});                    // "DataCloneError"
cloneErrorName(new WeakMap());               // "DataCloneError"
cloneErrorName(Symbol("value"));             // "DataCloneError"
cloneErrorName({ format: () => "r-104" });   // "DataCloneError"：嵌套的函数也算
~~~

所以案例的快照能用 `structuredClone`：`report` 只含普通对象、数组和原始值，循环和共享都会保留。若行对象换成带方法的类实例，副本会丢掉方法；若数据里存了回调函数，克隆直接失败。

### 转移与共享：transfer 和 SharedArrayBuffer

报表行的副本改变的是对象引用。若页面改用二进制数据，把缓冲区交给专用 Worker 时，还要决定新对象看到的是哪份字节。两边各需一份独立数据时复制普通 `ArrayBuffer`。只有 Worker 接着用时，可用 transfer (转移)省下一份复制，原缓冲区进入 detached (已分离)状态。双方要读到彼此持续写入的值，则可用 `SharedArrayBuffer` (共享数组缓冲区)。

下图对照交接后两边各能访问哪些字节。复制和转移各从一个 8 字节的普通缓冲区开始，共享用下文的 1 字节缓冲区演示。

![复制得到两块独立字节，转移使原缓冲区分离，共享让两个包装对象指向同一块字节](../../frontend/javascript/resources/buffer-copy-transfer-share.svg)

~~~javascript
const buffer = new ArrayBuffer(8);
const transferred = structuredClone({ buffer }, { transfer: [buffer] });
transferred.buffer.byteLength; // 8
buffer.byteLength;             // 0：原 buffer 已分离
~~~

在浏览器中结构化克隆 `SharedArrayBuffer` 要求页面处于 cross-origin isolated (跨源隔离)状态，读写双方也要约定何时读写。要为共享数据保留独立快照，仍把字节复制到普通 `ArrayBuffer`。

~~~javascript
const sharedBuffer = new SharedArrayBuffer(1);
const sharedCopy = structuredClone(sharedBuffer);
const sourceByte = new Uint8Array(sharedBuffer);
const copiedByte = new Uint8Array(sharedCopy);

sharedCopy !== sharedBuffer; // true：包装对象不同
sourceByte[0] = 42;
copiedByte[0];               // 42：底层字节仍共享

const independentByte = new Uint8Array(new ArrayBuffer(sharedBuffer.byteLength));
independentByte.set(sourceByte);
sourceByte[0] = 7;
copiedByte[0];               // 7：共享缓冲区继续变化
independentByte[0];          // 42：复制出的快照不随之变化
~~~

`sourceByte` 和 `copiedByte` 是同一份字节的两个视图。`independentByte.set(sourceByte)` 把这些值写进另一块缓冲区。其他线程若在复制期间仍然修改原字节，要由读写双方协调，才能保证多字节快照对应同一时刻。`TypedArray.prototype.set()` 在两端元素类型相同时按字节复制，同为 Number 类或同为 BigInt 类但类型不同时逐元素转换。Number 类与 BigInt 类之间复制会抛 `TypeError`。

### 手写深拷贝：先写类型范围

本章的报表快照可以直接用 `structuredClone`。如果有另一份配置还保存了回调，而且复制后要继续调用同一个函数，就需要另定规则。下面的教学模型新建数据对象，原样保留函数和原始值。容器限于同一 realm 的基础 `Date`、`RegExp`、`Map`、`Set`、数组和普通对象，普通对象可以没有原型。

一次复制共用同一张 `seen` 表。与上面同样，先登记“输入对象 → 副本”，再递归访问它的子项。这样访问 `self` 时能返回已经登记的根对象。代码使用 [WeakMap](#WeakMap%EF%BC%9A%E6%8C%89%E5%AF%B9%E8%B1%A1%E8%BA%AB%E4%BB%BD%E9%99%84%E5%8A%A0%E6%95%B0%E6%8D%AE%EF%BC%8C%E4%BD%86%E4%B8%8D%E6%8B%A5%E6%9C%89%E9%94%AE) 按对象身份记住这些对应关系。

> [!example]- 有限范围的递归复制器
>
> ~~~javascript
> function deepCopy(value, seen = new WeakMap()) {
>   if (value === null || typeof value !== "object") return value;
>   if (seen.has(value)) return seen.get(value);
>
>   let copy;
>   if (value instanceof Date) {
>     copy = new Date(value.getTime());
>   } else if (value instanceof RegExp) {
>     copy = new RegExp(value.source, value.flags);
>     copy.lastIndex = value.lastIndex;
>   } else if (value instanceof Map) {
>     copy = new Map();
>     seen.set(value, copy);
>     for (const [key, item] of value) {
>       copy.set(deepCopy(key, seen), deepCopy(item, seen));
>     }
>     return copy;
>   } else if (value instanceof Set) {
>     copy = new Set();
>     seen.set(value, copy);
>     for (const item of value) copy.add(deepCopy(item, seen));
>     return copy;
>   } else if (Array.isArray(value)) {
>     copy = new Array(value.length);
>   } else {
>     const prototype = Object.getPrototypeOf(value);
>     if (prototype !== Object.prototype && prototype !== null) {
>       throw new TypeError("Unsupported object type");
>     }
>     copy = Object.create(prototype);
>   }
>
>   seen.set(value, copy);
>   if (value instanceof Date || value instanceof RegExp) return copy;
>
>   for (const key of Object.keys(value)) {
>     Object.defineProperty(copy, key, {
>       value: deepCopy(value[key], seen),
>       enumerable: true,
>       writable: true,
>       configurable: true,
>     });
>   }
>   return copy;
> }
> ~~~

对案例的 `report`，结果与 `structuredClone` 相同：`self` 回到副本根，两条行的 `owner` 和 `focusedOwner` 指向同一个 owner 副本，所有新对象都与原图分离。`Map`、`Set` 里的循环也能复制：

~~~javascript
const manualSnapshot = deepCopy(report);
manualSnapshot.self === manualSnapshot;                         // true
manualSnapshot.rows[0].owner === manualSnapshot.rows[1].owner;  // true
manualSnapshot.focusedOwner === manualSnapshot.rows[0].owner;   // true
manualSnapshot.rows[0].owner !== sharedOwner;                   // true

const cyclicMap = new Map();
cyclicMap.set(cyclicMap, cyclicMap);
const cyclicMapCopy = deepCopy(cyclicMap);
cyclicMapCopy.get(cyclicMapCopy) === cyclicMapCopy; // true：键和值都回指副本
~~~

普通对象和数组只复制自有、可枚举的字符串键，读到的 getter 结果成为普通数据属性。数组先按原 `length` 新建，然后只填已有的自有索引，因而保留空位。数组上可枚举的自有扩展属性也会带过去，比如下面的 `note`。

~~~javascript
const trailingHoles = deepCopy([1, , ,]);
[trailingHoles.length, 0 in trailingHoles, 1 in trailingHoles]; // [3, true, false]
Object.keys(deepCopy(new Array(3)));                            // []
deepCopy(Object.assign([, 1], { note: "extra" })).note;          // "extra"

class CustomMap extends Map {}
class CustomArray extends Array {}
deepCopy(new CustomMap([["r-104", 120]])) instanceof CustomMap;  // false：降为 Map
Object.getPrototypeOf(deepCopy(new CustomArray(1, 2))) === Array.prototype; // true
deepCopy(new ReportRow());                                       // TypeError
~~~

下面这些是调用方必须满足的输入契约，代码不会全部检查：

- 不传 `Proxy`、跨 realm 对象、未知宿主对象，或覆写了这段代码会读取的内建方法、属性和迭代器的实例。
- 传入内建类型的子类时，代码按对应基础类型创建副本，上面的 `CustomMap` 和 `CustomArray` 就是如此。即使 `Array.isArray` 能识别跨 realm 的数组，跨 realm 输入也超出这份契约。
- `Date`、`RegExp`、`Map`、`Set` 上的自有扩展属性被忽略；`RegExp` 的 `lastIndex` 原值赋给副本，要求它是普通的数字位置。
- 递归要求对象图深度受控；执行中调用的 getter 或迭代器抛出的错误会向外传播。

输入不能可靠满足这些条件时，应缩窄数据契约，或换用明确支持目标类型的机制，而不是把结果称作完整副本。

### Lodash 实例：_.merge 与 _.set 原地修改

> [!info] 版本
> 本节以 Lodash 4.18.1 为准，示例在 npm 安装的 4.18.1 上复跑于 2026-11-26。

复制快照之外，页面还可能收到局部补丁。下面单独取缓存 `cached.reports` 来演示：给 May 行的 `owner` 加 `reviewed`，同时保留 `team`。只浅合并 `owner` 会用补丁里的整个对象换掉原值，少数已知字段可以显式复制改动路径。要递归合并时，`_.merge` 会修改并返回第一个参数，数组按索引合并，来源的 `undefined` 不覆盖已有值。先观察补丁究竟改到了谁。

~~~javascript
const cached = {
  reports: [
    { id: "r-104", label: "May report", owner: { team: "Ops" } },
    { id: "r-103", label: "April report" },
  ],
};
const patch = { reports: [{ owner: { reviewed: true } }] };

const changed = _.merge(cached, patch);
changed === cached;               // true：返回的就是被改过的目标
cached.reports[0].owner.reviewed; // true
cached.reports.length;            // 2：patch 的第 0 项合进了原第 0 项
~~~

请求缓存、组件和测试若共同持有 `cached`，都会看到这次修改。同一引用交回 React 时，还会遇到[状态的相等判断](#37.%20React%20%E6%80%8E%E6%A0%B7%E6%8A%8A%E4%B8%80%E6%AC%A1%E7%94%A8%E6%88%B7%E6%93%8D%E4%BD%9C%E5%8F%98%E6%88%90%E7%95%8C%E9%9D%A2%E6%9B%B4%E6%96%B0%EF%BC%9F)。要建立独立的新值，可以把空对象作为合并目标。

~~~javascript
const next = _.merge({}, cached, { reports: [{ owner: { reviewed: false } }] });
next !== cached;                                  // true
next.reports !== cached.reports;                  // true：reports 数组重新建立
next.reports[0].owner !== cached.reports[0].owner; // true：嵌套 owner 也重新建立
next.reports[0].id;                               // "r-104"：仍按索引合并
next.reports[0].owner.reviewed;                   // false
cached.reports[0].owner.reviewed;                 // true：原对象没被这次合并改写
~~~

以 `{}` 为目标时，来源里的普通对象和数组会被递归合并进新建的节点，所以 `reports` 和嵌套 `owner` 都是新对象。但合并仍按索引进行，不会按 `id` 匹配。按索引合并还有一个隐患：同一个 `patch.reports[0]` 会随当前排序落到不同的报表上。

| 合并时的顺序 | 第 0 行 | 补丁落到 |
|---|---|---|
| `sort=recent`：May、April | `r-104` | May 的 `owner.reviewed` |
| `sort=oldest`：April、May | `r-103` | April 的 `owner.reviewed` |

补丁实际针对某个 `id` 时，先按 `id` 找到那一行再更新，不要把“第 0 行”当成报表身份。纯列表补项应显式拼接，例如 `[...cached.reports, newReport]`。`_.assign` 同样修改目标，只做浅层赋值。

`_.set` 写入嵌套路径，也原地修改目标；路径中缺失的索引段会建出数组，其他段建出对象：

~~~javascript
const draft = {};
const result = _.set(draft, "owner.team", "Ops");
result === draft;  // true
draft.owner.team;  // "Ops"

_.set(draft, "rows[0].amount", 0);
Array.isArray(draft.rows); // true
~~~

用库方法前，先看它返回哪个对象、是否改变输入。

### 复制之后：从数据转向函数

给编辑抽屉的 `snapshot` 有五个新对象，修改副本的负责人会影响副本内的两条行和焦点状态，原列表仍沿着自己的引用读取。现在把一条行记录交给前面的 `service.onReport`：它能收到行参数，却还会用到工厂留下的计数、标签和调用时的服务实例。接下来看[这些变量和 `this` 分别从哪来](#24.%20%E5%87%BD%E6%95%B0%E9%87%8C%E7%9A%84%E5%8F%98%E9%87%8F%E5%92%8C%20this%20%E4%BB%8E%E5%93%AA%E6%9D%A5%EF%BC%9F)。

> [!info]- 来源
> - 数组浅复制、`concat` 与 `Symbol.isConcatSpreadable`、展开走迭代器（“浅复制只新建最外层”）：[ECMAScript 2026 §23.1.3.2 Array.prototype.concat](https://tc39.es/ecma262/2026/multipage/indexed-collections.html#sec-array.prototype.concat)、[§23.1.3.38 Array.prototype.values](https://tc39.es/ecma262/2026/multipage/indexed-collections.html#sec-array.prototype.values)、[§23.1.2.1 Array.from](https://tc39.es/ecma262/2026/multipage/indexed-collections.html#sec-array.from)；对象展开与 `Object.assign`：[§20.1.2.1 Object.assign](https://tc39.es/ecma262/2026/multipage/fundamental-objects.html#sec-object.assign)。
> - JSON 序列化的属性选择、对象中未表示的值、数组中的 `null` 替代、`BigInt` 与循环结构错误（“JSON 往返”）：[ECMAScript 2026 §25.5.4 JSON.stringify](https://tc39.es/ecma262/2026/multipage/structured-data.html#sec-json.stringify)，尤其 §25.5.4.2 SerializeJSONProperty、§25.5.4.5–§25.5.4.6 对象与数组序列化；日期的 JSON 表示：[§21.4.4.37 Date.prototype.toJSON](https://tc39.es/ecma262/2026/multipage/numbers-and-dates.html#sec-date.prototype.tojson)。
> - 结构化克隆的宿主 API、复制与转移的区别、不可序列化时的错误、反序列化到 `structuredClone` 接收者的 relevant realm（“structuredClone”“转移与共享”）：[WHATWG HTML Living Standard §2.7.11 Structured cloning API](https://html.spec.whatwg.org/multipage/structured-data.html#structured-cloning-api)，更新于 2026-11-11。
> - 记忆表对循环和重复身份的处理，Symbol、函数、`WeakMap`、`Proxy`、`Error` 及其他内部槽对象的克隆规则，普通对象只读自有可枚举键并反序列化为数据属性：[WHATWG HTML §2.7.4 StructuredSerializeInternal](https://html.spec.whatwg.org/multipage/structured-data.html#structuredserializeinternal)、[§2.7.7 StructuredDeserialize](https://html.spec.whatwg.org/multipage/structured-data.html#structureddeserialize)。
> - `ArrayBuffer` 复制字节、`SharedArrayBuffer` 的跨源隔离检查与共享底层数据、转移后分离（“转移与共享”）：[WHATWG HTML §2.7.4、§2.7.8 StructuredSerializeWithTransfer](https://html.spec.whatwg.org/multipage/structured-data.html#structuredserializewithtransfer)；DOM `Node` 未定义序列化步骤：[DOM Standard §4.4 Interface Node](https://dom.spec.whatwg.org/#interface-node)。
> - `TypedArray.prototype.set()` 的同类别要求、按字节或逐元素复制、无跨元素一致快照：[ECMAScript 2026 SetTypedArrayFromTypedArray](https://tc39.es/ecma262/2026/multipage/indexed-collections.html#sec-settypedarrayfromtypedarray)。
> - 手写复制器用到的语言操作（“手写深拷贝”）：[ECMAScript 2026 §20.1.2.2 Object.create、§20.1.2.4 Object.defineProperty、§20.1.2.12 Object.getPrototypeOf、§20.1.2.19 Object.keys](https://tc39.es/ecma262/2026/multipage/fundamental-objects.html#sec-object.create)、[§23.1.2.3 Array.isArray](https://tc39.es/ecma262/2026/multipage/indexed-collections.html#sec-array.isarray)、[§21.4.4.10 Date.prototype.getTime](https://tc39.es/ecma262/2026/multipage/numbers-and-dates.html#sec-date.prototype.gettime)、[RegExp 的 flags、source 与 lastIndex](https://tc39.es/ecma262/2026/multipage/text-processing.html#sec-get-regexp.prototype.flags)、[§24.1–24.3 Map、Set、WeakMap](https://tc39.es/ecma262/2026/multipage/keyed-collections.html)。
> - Node.js 中的 `structuredClone` 入口：[Node.js Global objects — structuredClone](https://nodejs.org/api/globals.html#structuredclonevalue-options)（原稿核对 v26.13.1 文档）。
> - Lodash `_.merge`（修改目标、数组按索引合并、跳过 `undefined` 来源值）、`_.set`（缺失索引段建数组）、`_.assign`（“Lodash 实例”）：[Lodash 4.18.1 API 文档](https://github.com/lodash/lodash/blob/4.18.1/doc/README.md)，原稿核验 2026-11-12；本轮复跑 2026-11-26。React 用 `Object.is` 比较 state：[React 文档 useState — Caveats](https://react.dev/reference/react/useState)。
> - 本章示例在 Node.js v26.13.1 / V8 14.6.202.34-node.40 复跑，2026-11-26；原稿核对环境为 Node.js v26.13.0，2026-11-12。
## 24. 函数里的变量和 this 从哪来？

回到报表页的两个回调。给排序按钮注册日志后，`attachLogger(elementId, label)` 已经返回，点击时回调却还读得到 `label`。格式化 May 行的 `service.onReport(row)` 也能记住计数，但取出函数单独调用时会抛 `TypeError`。先找两个函数里的名字来自哪里，再看调用时谁提供 `this`。

答案分两半。函数体里的变量按函数**定义**处的环境查找，closure (闭包)让这些绑定在外层调用返回后仍可访问；普通函数的 `this` 由每次**调用**的形式提供，闭包不保留它。本章先讲变量，再讲 `this`。

除注明沿用前一段定义的例子外，代码块可以独立运行。涉及页面的代码在浏览器里运行。含非严格函数的示例要作为 classic script (经典脚本)运行，模块代码总是严格模式。

### 名称沿函数定义处的环境链查找

读取一个标识符时，JavaScript 先在当前 lexical environment (词法环境)里找对应的 binding (绑定，即名称与值的关联)；找不到才去外层环境，逐层向外。“外层”指函数**定义**时所在的环境，不是调用它的地方。

下面有三个同名的 `label`，分别在顶层、定义 `inner` 的函数和稍后调用它的函数里。要找 `inner` 最终读到哪个，先区分它从哪里被取出、又在哪里被调用。

~~~javascript
const label = "global";

function outer() {
  const read = inner;
  const label = "outer";
  function inner() {
    const detail = "inner";
    return [label, detail];
  }
  return read;
}

function callFromElsewhere() {
  const label = "caller";
  const read = outer();
  return read();
}

callFromElsewhere(); // ["outer", "inner"]
~~~

调用 `outer()` 时，函数声明 `inner` 在函数体开始前就建立绑定，因此 `const read = inner` 能取到它。创建的函数对象记下本次 `outer` 调用的环境，规范用内部槽 `[[Environment]]` 表示这条引用。执行完 `label = "outer"` 后，`outer` 返回函数，这份环境仍能通过函数找到。稍后执行 `read()` 时才建立 `inner` 的本次调用环境，图里第一步从这里开始。

~~~mermaid
flowchart TB
  Q["inner 读取 label"] -->|先查当前环境| I["inner 的环境<br/>有 detail；没有 label"]
  I -->|沿定义时的外层环境| O["outer 本次调用的环境<br/>label = outer；命中并停止"]
~~~

`callFromElsewhere` 虽然在调用栈上，也有同名的 `label`，但其环境不在图中的查找链上。这次调用若要传入自己的 `label`，可以把它作为参数交给 `inner`。

图里的环境节点是规范描述名称查找用的抽象，引擎不必按这个形状分配对象。规范还用 execution context (执行上下文)描述正在执行的代码及其状态，用 environment record (环境记录)保存绑定。调用栈回答“哪些调用还没返回”，词法链回答“名称按什么顺序解析”：上例调用 `inner` 时，调用栈里有 `callFromElsewhere`，词法链里没有。

### 声明方式决定绑定建在哪里、何时可读

前一节读到的是已经初始化的 `label`。若块里和块外都声明了 `count`，在块内声明行之前读取它，会先命中哪一个绑定？先区分什么时候创建绑定，什么时候才能读出它的值。

| 声明 | 绑定范围 | 初始化时机 | 重复声明与重新赋值 |
| --- | --- | --- | --- |
| `var` | 所在函数；在脚本或模块顶层时属于各自的顶层 | 进入作用域时已可读，通常初始为 `undefined`；`= 值` 要执行到这一行才运行 | 兼容的 `var` 可重复声明；可重新赋值 |
| `let` | 所在代码块，或脚本、模块顶层 | 进入作用域时建立未初始化的绑定，执行到声明才初始化；中间这段是 temporal dead zone (暂时性死区，TDZ) | 同一作用域不能重复声明；可重新赋值 |
| `const` | 同 `let` | 同 `let`；必须写初始化式（`for...in` / `for...of` 头部除外） | 同一作用域不能重复声明；不能重新赋值 |

~~~javascript
function readBeforeAssignment() {
  const before = status; // undefined
  if (true) {
    var status = "ready";
  }
  return [before, status];
}

let count = 0;
let tdzError;
{
  try {
    count;
  } catch (error) {
    tdzError = error.name;
  }
  let count = 1;
}

const options = { theme: "light" };
options.theme = "dark";
let reassignmentError;
try {
  options = {};
} catch (error) {
  reassignmentError = error.name;
}

[readBeforeAssignment(), tdzError, count, options.theme, reassignmentError];
// [[undefined, "ready"], "ReferenceError", 0, "dark", "TypeError"]
~~~

逐项看结果：

- `if` 块不为 `var` 新建绑定，函数开头读到的就是已初始化为 `undefined` 的同一个 `status`。
- 块里的 `let count` 从块开头起就遮蔽了外层 `count`。查找遇到这个尚未初始化的内层绑定就抛 `ReferenceError`，不会跳过它去读外层的 `0`；离开块后外层 `count` 仍是 `0`。
- `const` 只禁止给名称重新赋值，不冻结它指向的对象，所以 `options.theme` 能改成 `"dark"`。

兼容的 `var` 不能与同一作用域里冲突的 `let` / `const` 混用。新代码在绑定不需要重新赋值时用 `const`，需要时用 `let`；只有维护依赖函数作用域的旧代码才需要 `var`。

### 各宿主的“顶层”不同

词法查找可以一路走到脚本或模块的顶层，但“顶层名称”与“全局对象的属性”是两回事。下面以顶层声明和 top-level `this` (顶层 `this`)为例。跨宿主取当前 realm (执行域)的全局入口时可用 `globalThis`，访问页面独有的 DOM 则仍要在窗口环境运行。

| 运行方式 | 顶层声明 | 顶层 `this` | 全局对象入口 |
| --- | --- | --- | --- |
| 浏览器 classic script（`<script>` 不写 `type="module"`） | `var` 通常成为 `window` 的属性；`let` / `const` 是 global lexical binding (全局词法绑定)，不是 `window` 属性 | `window` | `window`、`globalThis` |
| 浏览器 module script（`type="module"`） | `var`、`let`、`const` 都是模块局部绑定 | `undefined` | `globalThis`；窗口页面另有 `window` |
| Node.js CommonJS（CJS） | 都是模块包装函数内的局部绑定 | 包装函数收到的初始 `exports` 对象 | `globalThis` |
| Node.js ECMAScript module（ESM） | 都是模块局部绑定 | `undefined` | `globalThis` |

浏览器窗口中的 `globalThis` 和 `window` 都给出 `WindowProxy` 这个全局入口。Web Worker 有自己的全局环境，用 `self` 或 `globalThis` 访问。

~~~html
<script>
  var scriptValue = "global object property";
  let scriptBinding = "global lexical binding";

  const browserScriptResults = [
    window.scriptValue,
    window.scriptBinding,
    scriptBinding,
    this === globalThis,
  ];
  // ["global object property", undefined, "global lexical binding", true]
</script>
~~~

模块怎样被找到、链接和执行，以及 CJS 包装函数的细节，见[import 写下后，谁负责找到、链接和执行文件？](#31.%20import%20%E5%86%99%E4%B8%8B%E5%90%8E%EF%BC%8C%E8%B0%81%E8%B4%9F%E8%B4%A3%E6%89%BE%E5%88%B0%E3%80%81%E9%93%BE%E6%8E%A5%E5%92%8C%E6%89%A7%E8%A1%8C%E6%96%87%E4%BB%B6%EF%BC%9F)。

### 闭包保留的是绑定，不是快照

报表服务的处理器能在每次调用后增加 `calls`，下一次再接着数。外层工厂早已返回，处理器依然沿定义处的环境找到同一份绑定，并能更新它。先去掉报表格式化，只看这份计数怎样保存。

每次调用 `makeCounter(start)` 都建立一份独立的 `value`。`value++` 先读旧值，把加一后的值写回原绑定，再以旧值作表达式结果。所以第一次调用把 `value` 从 `10` 写成 `11` 并返回 `10`；第二次从 `11` 开始。

~~~javascript
function makeCounter(start) {
  let value = start;
  return () => value++;
}

const countFromTen = makeCounter(10);
const countFromMinusTwo = makeCounter(-2);
[[countFromTen(), countFromTen(), countFromTen()],
  [countFromMinusTwo(), countFromMinusTwo(), countFromMinusTwo()]];
// [[10, 11, 12], [-2, -1, 0]]
~~~

同一次调用也可以返回多个共享状态的函数。`increment`、`decrement`、`reset` 都访问同一份 `current`；`reset` 把它改回初值，不会新建计数器。

~~~javascript
function createCounter(init) {
  let current = init;
  return {
    increment() { return ++current; },
    decrement() { return --current; },
    reset() { return current = init; },
  };
}

const counter = createCounter(5);
[counter.increment(), counter.reset(), counter.decrement()]; // [6, 5, 4]
~~~

### 循环里的回调各读哪份绑定

闭包保留绑定，所以在循环里保存回调、稍后再调用时，关键是这些回调读同一份绑定还是每轮各一份。

循环体当场用索引时，一份反复赋值的 `var` 绑定就够了。但如果登记三个回调，等循环结束才调用，它们都会读到最终的 3。兼容旧环境时，可以每轮调用一个函数，用它的形参保存当时的索引。带 `let` 的 `for` 循环直接为每轮提供新绑定，回调仍按原来的作用域规则读取。

~~~javascript
const fromVar = [];
for (var i = 0; i < 3; i++) fromVar.push(() => i);

const fromLet = [];
for (let j = 0; j < 3; j++) fromLet.push(() => j);

[fromVar.map(fn => fn()), fromLet.map(fn => fn())];
// [[3, 3, 3], [0, 1, 2]]
~~~

下图画出两种循环里各有几份绑定、每个回调指向哪一份。`let` 循环的关键在相邻两轮之间：下一轮的新绑定先复制上一轮的当前值，`j++` 才在新绑定上执行，所以旧回调记住的那份绑定不会再被改写。

![var 循环共用一份绑定，let 循环每轮复制出新绑定](../../frontend/javascript/resources/loop-bindings-var-vs-let.svg)

没有 `let` 的旧代码常用 Immediately Invoked Function Expression (IIFE，立即调用函数表达式)：每轮调用一次函数，借形参为每轮新建一份绑定。

~~~javascript
const callbacks = [];
for (var index = 0; index < 3; index++) {
  (function (capturedIndex) {
    callbacks.push(() => capturedIndex);
  })(index);
}
callbacks.map(fn => fn()); // [0, 1, 2]
~~~

### 工厂函数和延后执行的回调

一次相加直接传两个数即可。后续调用只知道第二个参数，或者需要把固定加 5 的操作交给只传一个参数的回调接口时，可以用工厂函数把已知参数留在闭包里。`add(5)` 返回后，返回的函数仍能读 `x`。这里的 `x` 之后没有被赋值，所以每次都读到 5。

~~~javascript
function add(x) {
  return function (y) {
    return x + y;
  };
}

const addFive = add(5);
addFive(3); // 8
~~~

同一机制回答了开头的问题。`attachLogger` 注册监听器后就返回了；之后点击时，箭头回调读的是那次 `attachLogger` 调用的 `label` 参数绑定。下例在页面 `<body>` 存在后运行，用 `dispatchEvent` 模拟点击：它同步派发事件，监听器在 `dispatchEvent` 返回前运行。

~~~javascript
function attachLogger(elementId, label) {
  document.getElementById(elementId).addEventListener("click", () => {
    console.log("Clicked: " + label);
  });
}

const sortButton = document.createElement("button");
sortButton.id = "sort-toggle";
document.body.append(sortButton);
attachLogger("sort-toggle", "sort");
sortButton.dispatchEvent(new MouseEvent("click"));
// 控制台输出："Clicked: sort"
~~~

点击只调用一次回调。再看报表更新提示条：如果脚本负责逐帧移动，每一帧都要读同一个起点、终点和开始时间。`requestAnimationFrame` 让浏览器在渲染更新中调用 `update`，而 `update` 保留的是这次 `animate` 调用的五个绑定。只需要从一个位置过渡到另一个时，可以交给 [CSS 过渡](#%E5%85%88%E6%8C%89%E7%8A%B6%E6%80%81%E6%A8%A1%E5%9E%8B%E9%80%89%E6%9C%BA%E5%88%B6)。这里保留脚本写法，专门观察同一份绑定怎样被多次读取，`duration` 传入正毫秒数。

~~~javascript
function animate(element, from, to, duration) {
  const start = performance.now();

  function update() {
    const elapsed = performance.now() - start;
    const progress = Math.min(elapsed / duration, 1);
    element.style.left = from + (to - from) * progress + "px";
    if (progress < 1) requestAnimationFrame(update);
  }

  requestAnimationFrame(update);
}

const banner = document.createElement("div");
banner.textContent = "报表已更新";
banner.style.position = "relative"; // 静态定位元素上 left 不起作用
document.body.append(banner);
animate(banner, 0, 100, 1000);
~~~

若某次回调离 `start` 恰好经过 `250 ms`，它会用同一份 `duration = 1000` 算出进度 `0.25`，将 `left` 设为 `25px`。进度达到 `1` 时左偏移停在 `100px`，这一帧之后不再请求下一帧。`position: relative` 让元素偏移之后仍占据正常流中的原位置。回调的调度见[事件循环中的渲染更新](#2.%20%E4%BA%8B%E4%BB%B6%E5%BE%AA%E7%8E%AF%E6%80%8E%E6%A0%B7%E5%AE%89%E6%8E%92%E4%BB%BB%E5%8A%A1%E3%80%81%E5%BE%AE%E4%BB%BB%E5%8A%A1%E5%92%8C%E6%B8%B2%E6%9F%93%EF%BC%9F)。

闭包保留绑定，会不会造成内存泄漏？语言只保证返回的函数仍能读到它用到的绑定；引擎通常只保留闭包实际可能用到的部分。数据能否回收取决于可达性：长期挂着的监听器让它的闭包和闭包引用的数据一直可达，所以控件销毁时要移除监听器。循环引用本身不等于泄漏。可达性与保留路径见[对象什么时候能被回收，弱引用能帮什么、不能帮什么？](#33.%20%E5%AF%B9%E8%B1%A1%E4%BB%80%E4%B9%88%E6%97%B6%E5%80%99%E8%83%BD%E8%A2%AB%E5%9B%9E%E6%94%B6%EF%BC%8C%E5%BC%B1%E5%BC%95%E7%94%A8%E8%83%BD%E5%B8%AE%E4%BB%80%E4%B9%88%E3%80%81%E4%B8%8D%E8%83%BD%E5%B8%AE%E4%BB%80%E4%B9%88%EF%BC%9F)。

### 普通函数的 this 由调用形式提供

现在看开头的第二个问题。报表服务仍由 `makeReportHandler` 产生处理器，`tag` 和 `calls` 仍由闭包保存。这个例子把 `format` 简化成对象自身的方法，只变动 `onReport` 的调用写法，观察同一函数每次收到哪个接收者。

~~~javascript
function makeReportHandler(tag) {
  let calls = 0;
  return function onReport(row) {
    "use strict";
    calls += 1;
    return this.format(row, tag, calls);
  };
}

const service = {
  prefix: "Sales",
  format(row, tag, sequence) {
    return `${this.prefix}/${tag}: ${row.label} #${sequence}`;
  },
  onReport: makeReportHandler("daily"),
};

const mayRow = { label: "May report" };
const firstReport = service.onReport(mayRow);
const detached = service.onReport;
let detachedError;
try {
  detached(mayRow);
} catch (error) {
  detachedError = error.name;
}
const thirdReport = service.onReport(mayRow);
[firstReport, detachedError, thirdReport];
// ["Sales/daily: May report #1", "TypeError", "Sales/daily: May report #3"]
~~~

`service.onReport(...)` 是方法调用：属性访问 `service.onReport` 的基底 `service` 成为这次调用的 `this`；函数体里的 `this.format(...)` 又是方法调用，所以 `format` 里的 `this` 也是 `service`。存进变量 `detached` 再调用时，调用表达式里没有基底，严格函数的 `this` 是 `undefined`，读 `this.format` 抛 `TypeError`。失败发生在 `calls += 1` 之后，所以第三次调用返回 `#3`：`tag`、`calls` 来自定义处的环境，`this` 每次由调用形式重新提供。

普通函数的 `this` 分两步确定：

1. **调用表达式给出初值**，即 receiver (接收者)。`obj.m()` 或 `obj[key]()` 把属性访问的基底作为接收者，基底也可以是原始值，如 `"May".toString()`；变量裸调 `fn()` 给出 `undefined`。唯一的例外是非严格代码的 `with` 块，它可以为裸调提供对象接收者。
2. **被调函数的模式决定怎样用这个初值**，下一节展开。

### 严格模式改变 this 的第二步

旧的非严格代码允许给未声明的名字赋值，拼错名字也可能悄悄留下一个新全局属性。strict mode (严格模式)让这种问题在赋值处抛错，也改变普通函数使用 `this` 初值的方式。ES 模块和 class 自动严格。经典脚本可在开头写 `"use strict"`，也可以只给某个函数启用。迁移时要核对旧回调是否依赖裸调时的全局接收者。

strict function (严格函数)原样使用初值。sloppy function (非严格函数)把 `null` 或 `undefined` 换成函数所属 Realm 的全局 `this`，并把数字、字符串、布尔值、BigInt、Symbol 接收者装箱成对象：

| 被调函数模式 | 裸调 `fn()` | `fn.call(null)` | `fn.call(7)` |
| --- | --- | --- | --- |
| 严格函数 | `undefined` | `null` | 原始数字 `7` |
| 非严格函数 | 所属 Realm 的全局 `this` | 所属 Realm 的全局 `this` | `Number` 包装对象 |

起作用的是**被调函数**的模式，不是调用处的：

~~~javascript
function sloppyTarget() {
  return this;
}

function strictCaller() {
  "use strict";
  return sloppyTarget();
}
strictCaller() === globalThis; // true：被调函数仍按非严格规则替换 undefined

function writeUndeclaredName() {
  "use strict";
  undeclaredName = 1;
}
try {
  writeUndeclaredName();
} catch (error) {
  error.name; // "ReferenceError"：不会悄悄创建全局变量
}
~~~

严格代码还会在给不可写属性赋值时抛 `TypeError`，并禁止 `with`、旧式八进制字面量和重复形参。严格模式不是安全沙箱，也不会让 `eval` 变安全。

### call、apply 与 bind 显式指定接收者

直接写 `service.onReport(row)` 就能保住接收者。已有取出来的 `detached` 时，可用 `detached.call(service, row)` 把接收者补回来，或者用 `detached.bind(service)` 生成一个供别处稍后调用的函数。`call`、`apply` 和 `bind` 的第一个参数都是 `thisArg`，由目标按上一节的模式规则处理；区别在实参怎样传、目标函数什么时候运行。

| 方法 | 目标何时执行 | 实参来源 |
| --- | --- | --- |
| `call` | 立即 | 后续分开的参数 |
| `apply` | 立即 | 省略或传 `null` / `undefined` 时为空列表；否则必须是对象，按它的 `length` 和数字索引读取，不遍历迭代器 |
| `bind` | 调用返回的新函数时 | 保存的前置参数，加上调用时的参数 |

目标若是箭头函数或 bound function (绑定函数)，会忽略传入的 `thisArg`。

~~~javascript
function describe(prefix, row, punctuation) {
  "use strict";
  const message = this.prefix + ": " + prefix + " " + row.label;
  return message + (punctuation === undefined ? "" : punctuation);
}

const salesContext = { prefix: "Sales" };
const mayRow = { label: "May report" };
const boundDescribe = describe.bind(salesContext, "Ready");
const reboundDescribe = boundDescribe.bind({ prefix: "Ignored" }, mayRow, "!");

[
  describe.call(salesContext, "Ready", mayRow),
  describe.apply(salesContext, ["Ready", mayRow]),
  describe.apply(salesContext, { 0: "Ready", 1: mayRow, length: 2 }),
  boundDescribe(mayRow),
  reboundDescribe(),
];
// 前四项都是 "Sales: Ready May report"，最后一项是 "Sales: Ready May report!"
~~~

把 `apply` 的目标换成只数参数的 `countArgs`，就能直接看到不同形式的实参列表各交出了几项。下面接着用上面的 `salesContext`。

~~~javascript
function countArgs() {
  return arguments.length;
}
let primitiveListError;
try {
  countArgs.apply(salesContext, "May");
} catch (error) {
  primitiveListError = error.name;
}
[
  countArgs.apply(salesContext),
  countArgs.apply(salesContext, null),
  countArgs.apply(salesContext, { 0: "one", length: 1 }),
  countArgs.apply(salesContext, new Set(["one"])),
  primitiveListError,
];
// [0, 0, 1, 0, "TypeError"]
~~~

- 对绑定函数再 `bind`，不替换最初保存的接收者，但新的前置参数追加在原有前置参数之后，所以 `reboundDescribe()` 仍用 `Sales`，并多了 `"!"`。
- `Set` 实例没有 `length`，`apply` 又不读迭代器，于是得到空实参列表；原始字符串不是对象，作实参列表会抛 `TypeError`。
- 用 `new` 调用可构造的绑定函数时，已保存的接收者被忽略，前置参数保留，见[new 一个对象时发生了什么？](#%E7%BB%91%E5%AE%9A%E5%87%BD%E6%95%B0%E6%9E%84%E9%80%A0%E6%97%B6%E4%B8%A2%E5%BC%83%E4%BF%9D%E5%AD%98%E7%9A%84%20this)。自己写包装函数模拟 `bind` 得不到这种构造行为，也得不到相同的 `name`、`length`。

### 箭头函数读外层的 this

回调应从调用对象取状态时，用普通方法。若回调要用的其实是外层函数这次收到的 `this`，普通函数得先在外层存一份，移交回调时也能显式用 `bind`。arrow function (箭头函数)可以直接读外层的 lexical `this`（词法 `this`）。它也没有自己的 `arguments`、`super` 和 `new.target`。`call`、`apply`、`bind` 仍能传参或预填参数，但换不掉这个 `this`。箭头函数不能用 `new` 构造，也没有自有的 `prototype` 属性。

~~~javascript
function makePanel(title) {
  return {
    title,
    read() { return this.title; },
    readArrow: label => this.title + ":" + label,
  };
}

const panel = makePanel.call({ title: "Outer" }, "May");
const arrowReader = panel.readArrow;
let arrowConstructError;
try {
  new arrowReader();
} catch (error) {
  arrowConstructError = error.name;
}
[
  panel.read(),
  panel.readArrow("direct"),
  panel.readArrow.call({ title: "Call" }, "call"),
  panel.readArrow.apply({ title: "Apply" }, ["apply"]),
  panel.readArrow.bind({ title: "Bind" }, "bind")(),
  Object.hasOwn(arrowReader, "prototype"),
  arrowConstructError,
];
// ["May", "Outer:direct", "Outer:call", "Outer:apply", "Outer:bind", false, "TypeError"]
~~~

`makePanel` 这次调用经 `call` 收到 `{ title: "Outer" }` 作 `this`。`readArrow` 调用时访问的就是这次调用的 `this`，所以总是 `"Outer"`，后面三种显式指定都无效，但实参照常传入。`panel.read()` 是普通方法，才以 `panel` 为接收者。需要对象作接收者时用普通方法；需要沿用外层 `this` 时才用箭头函数。

宿主 API 调用回调时也会提供接收者。普通函数作 DOM 事件监听器时，`this` 是注册监听器的那个对象（`event.currentTarget`），箭头函数则仍是外层 `this`，详见[一次点击怎样传播到处理器，处理器该怎样注册和清理？](#4.%20%E4%B8%80%E6%AC%A1%E7%82%B9%E5%87%BB%E6%80%8E%E6%A0%B7%E4%BC%A0%E6%92%AD%E5%88%B0%E5%A4%84%E7%90%86%E5%99%A8%EF%BC%8C%E5%A4%84%E7%90%86%E5%99%A8%E8%AF%A5%E6%80%8E%E6%A0%B7%E6%B3%A8%E5%86%8C%E5%92%8C%E6%B8%85%E7%90%86%EF%BC%9F)。

> [!example]- 借方法调用说明 call 与 apply 如何传入接收者
>
> 既然方法调用以基底为 `this`，就能借它模拟 `call`：把函数放到接收者的一个临时 Symbol 键上，以 `receiver[key](...)` 调用，再删掉这个键。唯一的 Symbol 避免与已有字符串键冲突；`finally` 保证目标抛错时也尝试删除。
>
> ~~~javascript
> function callWithObjectReceiver(fn, receiver, ...args) {
>   if (receiver === null ||
>       (typeof receiver !== "object" && typeof receiver !== "function")) {
>     throw new TypeError("This exercise requires an object receiver");
>   }
>   const key = Symbol("temporary call");
>   Object.defineProperty(receiver, key, { value: fn, configurable: true });
>   try {
>     return receiver[key](...args);
>   } finally {
>     delete receiver[key];
>   }
> }
>
> function applyWithObjectReceiver(fn, receiver, args) {
>   const list = args === null || args === undefined
>     ? []
>     : Array.prototype.slice.call(args); // 复制类数组实参
>   return callWithObjectReceiver(fn, receiver, ...list);
> }
>
> const receiver = { base: 10 };
> function addToBase(a, b) { "use strict"; return this.base + a + b; }
> function countArgs() { return arguments.length; }
> function failAfterReceivingThis() {
>   "use strict";
>   if (this !== receiver) throw new TypeError("receiver was lost");
>   throw new Error("target failed");
> }
> let failureName;
> try {
>   callWithObjectReceiver(failAfterReceivingThis, receiver);
> } catch (error) {
>   failureName = error.name;
> }
> [
>   callWithObjectReceiver(addToBase, receiver, 1, 2),
>   applyWithObjectReceiver(countArgs, receiver, null),
>   applyWithObjectReceiver(addToBase, receiver, [3, 4]),
>   failureName,
>   Object.getOwnPropertySymbols(receiver).length,
> ];
> // [13, 0, 17, "Error", 0]
> ~~~
>
> 这个练习只覆盖有限契约：
>
> - 只接受对象或函数接收者。原生 `call` / `apply` 把任何值交给目标，再由目标按自身模式决定是否转换。
> - 箭头函数和绑定函数会忽略这个方法接收者。
> - 不可扩展对象、Proxy 和宿主对象可能让定义、读取或删除属性失败或产生额外行为。目标若把临时键改成不可配置，非严格模式下删除返回 `false`，键会留下；严格模式下删除抛 `TypeError`，并可能覆盖目标原先抛出的异常。
> - 不完全复现原生 `apply` 对非对象实参列表的检查。
>
> 练习常写成 `Function.prototype.myCall`；那会修改共享内置对象，应用代码应直接用内置方法。

### 包装函数要同时保住这两个来源

现在给 `service.onReport` 加一层计时。调用方仍传 May 行，包装器要把调用时的 `this` 和实参交给原函数，闭包可以保存这层附加策略需要的状态。下一章从[包装函数怎样保住原调用](#25.%20%E6%80%8E%E6%A0%B7%E5%8C%85%E8%A3%85%E4%B8%80%E4%B8%AA%E5%87%BD%E6%95%B0%E8%80%8C%E4%B8%8D%E5%BC%84%E4%B8%A2%E5%8F%82%E6%95%B0%E3%80%81this%20%E5%92%8C%E7%BB%93%E6%9E%9C%EF%BC%9F)开始。

> [!info]- 来源
> - 名称查找沿词法环境链（“名称沿函数定义处的环境链查找”）：[ECMAScript 2026 Execution Contexts](https://tc39.es/ecma262/2026/multipage/executable-code-and-execution-contexts.html#sec-execution-contexts)、[Environment Records](https://tc39.es/ecma262/2026/multipage/executable-code-and-execution-contexts.html#sec-environment-records)、[GetIdentifierReference](https://tc39.es/ecma262/2026/multipage/executable-code-and-execution-contexts.html#sec-getidentifierreference)、[NewFunctionEnvironment](https://tc39.es/ecma262/2026/multipage/executable-code-and-execution-contexts.html#sec-newfunctionenvironment)；函数对象的 `[[Environment]]`：[ECMAScript Function Objects](https://tc39.es/ecma262/2026/multipage/ordinary-and-exotic-objects-behaviours.html#sec-ecmascript-function-objects)（§10.2）。
> - `var` / `let` / `const` 的绑定建立、初始化与声明限制（“声明方式决定绑定建在哪里、何时可读”）：[ECMAScript 2026 FunctionDeclarationInstantiation](https://tc39.es/ecma262/2026/multipage/ordinary-and-exotic-objects-behaviours.html#sec-functiondeclarationinstantiation)、[Source Text Module Record InitializeEnvironment](https://tc39.es/ecma262/2026/multipage/ecmascript-language-scripts-and-modules.html#sec-source-text-module-record-initialize-environment)、[Let and Const Declarations](https://tc39.es/ecma262/2026/multipage/ecmascript-language-statements-and-declarations.html#sec-let-and-const-declarations)、[Variable Statement](https://tc39.es/ecma262/2026/multipage/ecmascript-language-statements-and-declarations.html#sec-variable-statement)。
> - 各宿主的顶层与全局（“各宿主的‘顶层’不同”）：[WHATWG HTML The `script` element](https://html.spec.whatwg.org/multipage/scripting.html#the-script-element)、[Workers: The global scope](https://html.spec.whatwg.org/multipage/workers.html#the-global-scope)（Living Standard，核对日期 2026-11-12）；Node.js [CommonJS module wrapper](https://nodejs.org/api/modules.html#the-module-wrapper) 与 [ECMAScript modules](https://nodejs.org/api/esm.html)（官方文档 26.13.1，实际回放 Node.js 26.13.0）。
> - 跨宿主的全局入口见 [ECMAScript 2026 `globalThis`](https://tc39.es/ecma262/2026/multipage/global-object.html#sec-globalthis)；浏览器窗口的代理对象见 [HTML Standard：Window 对象](https://html.spec.whatwg.org/multipage/nav-history-apis.html#the-window-object)。
> - `for (let ...)` 每轮复制绑定再更新（“循环里的回调各读哪份绑定”）：[ECMAScript 2026 ForBodyEvaluation](https://tc39.es/ecma262/2026/multipage/ecmascript-language-statements-and-declarations.html#sec-forbodyevaluation)、[CreatePerIterationEnvironment](https://tc39.es/ecma262/2026/multipage/ecmascript-language-statements-and-declarations.html#sec-createperiterationenvironment)。
> - 延后回调示例的宿主 API（“工厂函数和延后执行的回调”）：[Document.body](https://html.spec.whatwg.org/multipage/dom.html#dom-document-body)、[WHATWG DOM `dispatchEvent`](https://dom.spec.whatwg.org/#dom-eventtarget-dispatchevent)、[`addEventListener`](https://dom.spec.whatwg.org/#dom-eventtarget-addeventlistener)、[WHATWG HTML `requestAnimationFrame`](https://html.spec.whatwg.org/multipage/imagebitmap-and-animations.html#dom-animationframeprovider-requestanimationframe)（Living Standard，核对日期 2026-11-12）；[W3C High Resolution Time `performance.now()`](https://www.w3.org/TR/hr-time-3/#dom-performance-now)（Level 3）；[CSS Positioned Layout Level 3 `position: relative`](https://drafts.csswg.org/css-position-3/#valdef-position-relative)（Editor’s Draft，2026-05-14）。
> - 调用形式提供接收者、严格与非严格函数的 `this` 转换（“普通函数的 this 由调用形式提供”“严格模式改变 this 的第二步”）：[ECMAScript 2026 Function Calls](https://tc39.es/ecma262/2026/multipage/ecmascript-language-expressions.html#sec-function-calls)、[EvaluateCall](https://tc39.es/ecma262/2026/multipage/ecmascript-language-expressions.html#sec-evaluatecall)、[OrdinaryCallBindThis](https://tc39.es/ecma262/2026/multipage/ordinary-and-exotic-objects-behaviours.html#sec-ordinarycallbindthis)（§10.2.1.2）、[Strict Mode Code](https://tc39.es/ecma262/2026/multipage/ecmascript-language-source-code.html#sec-strict-mode-code)。
> - 显式接收者与绑定函数（“call、apply 与 bind 显式指定接收者”）：[ECMAScript 2026 Function.prototype.call](https://tc39.es/ecma262/2026/multipage/fundamental-objects.html#sec-function.prototype.call)、[Function.prototype.apply](https://tc39.es/ecma262/2026/multipage/fundamental-objects.html#sec-function.prototype.apply)、[Function.prototype.bind](https://tc39.es/ecma262/2026/multipage/fundamental-objects.html#sec-function.prototype.bind)。
> - 箭头函数没有自己的 `this` 等绑定（“箭头函数读外层的 this”）：[ECMAScript 2026 Arrow Function Definitions](https://tc39.es/ecma262/2026/multipage/ecmascript-language-functions-and-classes.html#sec-arrow-function-definitions)；普通函数监听器以 `currentTarget` 为 `this`：[WHATWG DOM Event Listener Invocation](https://dom.spec.whatwg.org/#concept-event-listener-invoke)。
## 25. 怎样包装一个函数而不弄丢参数、this 和结果？

给 `service.onReport(row)` 加计时后，Sales 服务仍应收到原来的行参数，调用方也仍应拿到原来的格式化结果。wrapper (包装器)在原调用外加一层策略，既可以原样转发，也可以有意改变何时调用、哪些结果可复用。上一章的 `this` 决定如何保住接收者，闭包则用来保存跨调用的状态。

沿着一次调用看四件事：参数何时凑齐，接收者怎样传，调用方拿到什么，以及这次调用会为下次留下什么状态。先看如何收集参数和接起多步，再把几种策略加在实际调用上。

### rest 参数收集实参

普通函数只想数实参可以读 `arguments.length`。如果要把已声明形参之后的实参当数组处理，`arguments` 还得先转换并截取。箭头函数也没有自己的 `arguments`。rest parameter (剩余参数)直接把前面形参没接住的实参收集成数组。下面的函数只有 `...args`，所以收集全部实参。显式传入的 `undefined` 也算一个。

~~~javascript
function argumentsLength(...args) {
  return args.length;
}

argumentsLength();            // 0
argumentsLength(undefined);   // 1
argumentsLength({}, null, 3); // 3
~~~

是否声明 rest 取决于包装器要不要读取实参。用一个只返回固定文本的函数做对照：`createHelloWorld` 的结果可以被传入多个实参，但从来用不到这些值，也没有要保存的状态。

~~~javascript
function createHelloWorld() {
  return () => "Hello World";
}

createHelloWorld()({}, null, 42); // "Hello World"
~~~

### 柯里化与部分应用：实参分几次给

三个值都已知时，直接调 `sum(a, b, c)` 即可。同一个 `a` 以后会配多组 `b, c` 时，可以写 `(b, c) => sum(a, b, c)`，这种先固定部分实参的做法叫 partial application (部分应用)。参数分多次到达时，currying (柯里化)可以把调用拆成 `curriedSum(a)(b)(c)`，严格的柯里化每一步只收一个参数。

下面的 `curry` 允许每次给一个或多个实参，用 `fn.length` 作为触发调用的门槛。函数的 arity (元数)在这个例子里是 `3`，门槛是否合适还要看目标的参数契约。

~~~javascript
function curry(fn) {
  "use strict";
  return function curried(...args) {
    if (args.length >= fn.length) return Reflect.apply(fn, this, args);
    return function (...next) {
      return Reflect.apply(curried, this, args.concat(next));
    };
  };
}

const sum = (a, b, c) => a + b + c;
const curriedSum = curry(sum);

curriedSum(1)(2)(3); // 6
curriedSum(1, 2)(3); // 6
curriedSum(1, 2, 3); // 6
~~~

以 `curriedSum(1)(2)(3)` 为例，每一步返回的函数都用闭包保存已收集的实参（下称“前缀”）：

| 这次调用 | 已收集的实参 | 调用 `sum` 吗 | 返回值 |
| --- | --- | --- | --- |
| `curriedSum(1)` | `[1]` | 否，`sum.length` 是 `3`，还差两个 | 等待函数 |
| 上一步结果 `(2)` | `[1, 2]` | 否，还差一个 | 新的等待函数 |
| 上一步结果 `(3)` | `[1, 2, 3]` | 是，调用 `sum(1, 2, 3)` | `6` |

每次都用 `concat` 生成新数组，所以从同一前缀分出的多次调用互不影响：`const addOne = curriedSum(1)` 之后，`addOne(2, 3)` 得 `6`，`addOne(4, 5)` 得 `10`，两次都从 `[1]` 开始。这一步既是宽松柯里化，也是固定前缀的部分应用。不借助 `curry` 也能部分应用：`(b, c) => sum(1, b, c)`。

> [!warning] `fn.length` 不是可靠的参数契约
> `fn.length` 只数第一个带默认值的形参或 rest 参数**之前**的形参。`function f(a, b = 10) { return a + b; }` 的 `length` 是 `1`，所以 `curry(f)(2)` 立刻返回 `12`，不会等第二次调用。用 `curry` 之前先约定参数个数；占位符和可变参数函数要另定规则。

这个实现转发的是**凑齐参数那次**调用的 `this`，不保存早先部分调用的 `this`；凑齐时多出的实参也一并传给原函数。这些是该辅助函数自己的约定：

~~~javascript
function describeParts(prefix, period) {
  return this.name + ":" + prefix + "/" + period;
}

const partial = curry(describeParts).call({ name: "first" }, "daily");
partial.call({ name: "final" }, "May"); // "final:daily/May"
~~~

### 组合：上一步的输出接到下一步的输入

柯里化解决的是一个函数等多次输入。若有多个函数要依次处理同一个值，步骤固定时可以直接写 `f(g(h(x)))`。步骤由配置决定时，function composition (函数组合)把“取上一步的输出给下一步”写成可复用的函数。`compose([f, g, h])(x)` 从最右侧的 `h` 开始，列表为空则返回 identity function (恒等函数)，输入原样通过。

~~~javascript
function compose(functions) {
  return function (value) {
    for (let i = functions.length - 1; i >= 0; i--) {
      const step = functions[i];
      value = step(value);
    }
    return value;
  };
}

const transform = compose([
  value => value + 1,
  value => value * value,
  value => 2 + value,
]);

transform(4);    // 37：4 → 6 → 36 → 37
compose([])(42); // 42
~~~

几个容易忽略的点：

- **接收者。** 循环先把步骤取到局部变量 `step` 再调用；若写成 `functions[i](value)`，数组 `functions` 会成为接收者。直接调用传入的 `this` 是 `undefined`，非严格步骤会按自己的规则换成全局对象。
- **异常。** 这是同步组合：某一步抛错立即退出循环，异常原样传给调用者，左侧剩余步骤不运行。
- **Promise。** 某一步返回 Promise 时，它把 Promise 对象原样交给下一步，不等待兑现值。步骤需要异步串接时，要显式选 Promise 链或 async/await 的组合方式。
- **成本。** 组合 `n` 个单参数函数，一次调用让每步各执行一次，额外空间是常数。步骤带副作用或不可交换时，顺序会改变结果。

### 包装通则：用 apply 转发，用 finally 收尾

回到报表服务。只测 `service.onReport(row)` 一处，可以在调用点用 `try/finally` 写计时。多个方法都要计时时，把这段逻辑放进 `withTiming`，包装器再转发收到的接收者和全部参数。下面测的是原函数这次调用从进入到返回或抛错的时间。

~~~javascript
function withTiming(fn) {
  "use strict";
  return function (...args) {
    const started = performance.now();
    try {
      return Reflect.apply(fn, this, args);
    } finally {
      console.log((fn.name || "operation") + ": " +
        (performance.now() - started) + " ms");
    }
  };
}
~~~

沿用上一章尚未处理任何行的 `service`，先设 `service.onReport = withTiming(service.onReport)`，再调用 `service.onReport({ label: "May report" })`。这次的接收者仍是 `service`，计时日志之外仍会得到 `"Sales/daily: May report #1"`。

- **`Reflect.apply(fn, this, args)` 转发接收者和实参。** 包装器用严格模式保留调用传入的 `this`，裸调给出的 `undefined` 也照传。`Reflect.apply` 直接调用目标，目标上即使有一个名为 `apply` 的属性也不会改变这一步。
- **`finally` 覆盖返回和抛错两条路径。** 只要 `finally` 里的代码正常结束，原返回值或异常就继续向外传。`finally` 自己抛错或执行 `return`，会覆盖原结果。
- **只测同步时间。** `fn` 返回 Promise 时，`finally` 在 Promise 对象返回后就运行，不计异步操作完成前的时间；测完成耗时要按 Promise 的生命周期另写包装。

用 TypeScript 给包装器标注时，显式的 `this` 参数只向类型检查器描述接收者，编译后不多出运行时实参，见[泛型和工具类型怎样从已有类型推出新类型？](#35.%20%E6%B3%9B%E5%9E%8B%E5%92%8C%E5%B7%A5%E5%85%B7%E7%B1%BB%E5%9E%8B%E6%80%8E%E6%A0%B7%E4%BB%8E%E5%B7%B2%E6%9C%89%E7%B1%BB%E5%9E%8B%E6%8E%A8%E5%87%BA%E6%96%B0%E7%B1%BB%E5%9E%8B%EF%BC%9F)。这里的“装饰”指用包装器加调用策略的设计模式，和 `@` 装饰器语法不是一回事，后者见[TypeScript 的两种装饰器模式有什么不同？](#36.%20TypeScript%20%E7%9A%84%E4%B8%A4%E7%A7%8D%E8%A3%85%E9%A5%B0%E5%99%A8%E6%A8%A1%E5%BC%8F%E6%9C%89%E4%BB%80%E4%B9%88%E4%B8%8D%E5%90%8C%EF%BC%9F)。

### once：最多执行一次，失败也算一次

只有一个入口时，可以就在入口用布尔值阻止重复初始化。若多个入口会调用同一个初始化函数，各留一个标志依然可能执行两次。`once` 把这一个标志放进共享包装器的闭包，并在调用目标**之前**设为 `true`。第一次的返回值或异常原样传出，之后的调用都返回 `undefined`。

~~~javascript
function once(fn) {
  "use strict";
  let called = false;
  return function (...args) {
    if (called) return undefined;
    called = true;
    return Reflect.apply(fn, this, args);
  };
}

let calls = 0;
const onlyOnce = once(function (a, b, c) {
  calls += 1;
  return a + b + c;
});

onlyOnce(1, 2, 3); // 6
onlyOnce(2, 3, 6); // undefined
calls;             // 1
~~~

标志先写成 `true`，目标即使在执行中再次调用包装器，第二次也会被挡住。所以第一次抛错仍算用掉了机会，返回的 Promise 事后拒绝也不会重置标志。

~~~javascript
let attempts = 0;
const failOnce = once(function () {
  attempts += 1;
  throw new Error("failed");
});

try { failOnce(); } catch (error) { error.message; } // "failed"
failOnce(); // undefined
attempts;   // 1
~~~

“最多尝试一次”和“只允许成功一次”是两种策略。包装可能失败的操作时，先决定要哪一种。

### memoize：先定义缓存键和失败结果

像 `add` 这么便宜的函数，直接算即可。若计算昂贵而同组实参会重复出现，memoization (记忆化)可以用缓存空间和键计算换掉重复求值。下例仍用加法，方便观察 `evaluations`：`add(2, 2)` 第二次出现时跳过原调用。命中用 `cache.has(key)` 判断，缓存的 `0`、`false`、`undefined` 也都是有效结果。

例子只接受 `0` 到 `10^5` 的整数，正负零在这里含义相同，结果也只依赖实参。用 `JSON.stringify(args)` 能区分这组输入的数字与顺序。若目标读取 `this.prefix` 或会变化的外部状态，缓存键或者失效策略也得考虑这些输入。

~~~javascript
function memoizeNumeric(fn) {
  "use strict";
  const cache = new Map();
  return function (...args) {
    const key = JSON.stringify(args);
    if (cache.has(key)) return cache.get(key);
    const result = Reflect.apply(fn, this, args);
    cache.set(key, result);
    return result;
  };
}

let evaluations = 0;
const add = memoizeNumeric(function (a, b) {
  evaluations += 1;
  return a + b;
});

[add(2, 2), add(2, 2), add(1, 2), evaluations];
// [4, 4, 3, 2]
~~~

把这种键推广到任意实参会丢信息。比如 `[NaN]` 和 `[null]` 都生成 `"[null]"`，对象内容相同也可能有不同身份，循环输入甚至会在原函数调用前抛错。细节见 [JSON 往返怎样处理各种值](#JSON%20%E5%BE%80%E8%BF%94%EF%BC%9A%E5%8F%AA%E4%BF%9D%E7%95%99%20JSON%20%E8%83%BD%E8%A1%A8%E7%A4%BA%E7%9A%84%E9%83%A8%E5%88%86)。

`[2, 3]` 和 `[3, 2]` 是不同键，即使结果相同。通用的记忆化必须先定义实参怎样比较、接收者身份算不算、可变输入怎么办、失败结果存不存，再选缓存结构。“相同”有哪几种定义，见[JavaScript 的值有哪些类型，“相等”又有几种？](#18.%20JavaScript%20%E7%9A%84%E5%80%BC%E6%9C%89%E5%93%AA%E4%BA%9B%E7%B1%BB%E5%9E%8B%EF%BC%8C%E2%80%9C%E7%9B%B8%E7%AD%89%E2%80%9D%E5%8F%88%E6%9C%89%E5%87%A0%E7%A7%8D%EF%BC%9F)。

失败语义来自代码顺序：先调用 `fn`，再写缓存。

- `fn` 同步抛错时 `cache.set` 不执行，下次同键调用会重试。
- `fn` 返回 Promise 时，Promise 对象立即入缓存，后续同键调用共享它；它后来拒绝也不会自动清除。用于异步请求时，要另定拒绝结果是否保留、何时过期或重试。
- 只包装 `fib` 的外层调用时，原始 `fib` 内部的递归调用不经过缓存。要缓存每个子问题，递归调用也得走记忆化后的函数或共享缓存。

### debounce 与 throttle：闭包里的计时状态

给报表页加搜索框时，最直接的写法是每次输入都发请求。下面 0、40、110 ms 的三次输入会发三次请求，其中 A、B 的结果可能在用户已经输入 C 后才返回。如果只想查最后一个词，可以等一段静默再查。如果想在连续输入时也更新预览，可以让第一次输入立即查，之后限制频率。排序按钮点击后应立即导航，继续用直接调用。

先比较两种最小实现。尾沿 debounce (防抖)等待输入静默，只执行最后一次。首沿 throttle (节流)让第一次调用立即执行，再按执行间隔筛选后续调用。leading edge (首沿)和 trailing edge (尾沿)指开始时和等待窗口结束时的执行机会，稍后再看它们怎样组合。

#### 尾沿防抖与首沿节流的实现

示例中 `wait` 和 `interval` 都是正整数毫秒数。

~~~javascript
function debounce(fn, wait) {
  "use strict";
  let timer;

  function debounced(...args) {
    const receiver = this;
    clearTimeout(timer);
    timer = setTimeout(() => {
      timer = undefined;
      Reflect.apply(fn, receiver, args);
    }, wait);
  }

  debounced.cancel = function () {
    clearTimeout(timer);
    timer = undefined;
  };

  return debounced;
}

function throttleLeading(fn, interval) {
  "use strict";
  let lastCallAt = null;

  return function (...args) {
    const now = performance.now();
    if (lastCallAt !== null && now - lastCallAt < interval) return;
    lastCallAt = now;
    return Reflect.apply(fn, this, args);
  };
}
~~~

- **防抖存一个 `timer`。** 它属于某一次 `debounce(fn, wait)` 调用，被返回的 `debounced` 在多次调用间共享。每次调用 `debounced` 都新建本次的 `args` 和 `receiver`；旧计时器被清除，新计时器的回调读到的就是本次的接收者和参数，所以静默期结束时只执行最后一组输入。
- **返回时机随策略变化。** 防抖收到输入时只安排计时器，当下返回 `undefined`。首沿节流在放行时返回目标的结果，被略过的调用返回 `undefined`。
- **节流存上次通过的时刻 `lastCallAt`。** 它用 `performance.now()` 这个单调时钟计算间隔，系统校时不影响差值。初值 `null` 表示“还没执行过”，即使时钟读数恰好是 `0`，第一次调用也会通过；差值正好等于 `interval` 时也放行。
- **节流先写 `lastCallAt` 再调用目标。** 目标同步重入时看到的是这次调用的时刻：未过间隔就被挡下；目标同步耗时已达到间隔才重入，则会通过。`interval` 为 `0` 时不限制同步重入，所以本节只讨论正间隔。

#### 同一条时间线上两者怎样不同

下图是合成时间线：防抖等待和节流间隔都是 `100ms`；`debouncedSearch`、`throttledSearch` 分别包装同一个搜索函数，该函数记下接收者（`pageA`、`pageB`、`pageC` 代表不同接收者）和搜索词。相同的三次输入同时交给两个包装器。

![合成时间线：0、40、110ms 三次输入；尾沿防抖两次清掉旧计时，只在 210ms 以 pageC "C" 执行；首沿节流在 0ms 执行 A、40ms 丢弃 B、110ms 执行 C](../../frontend/javascript/resources/debounce-throttle-timeline.svg)

图中蓝条显示还在等待的时间，虚线表示被清除的尾段。A 原定 `100 ms`，B 在 `40 ms` 把时刻改为 `140 ms`，C 在 `110 ms` 再改到 `210 ms`。首沿节流比较的是距上一次放行的时长，B 距 A 只有 `40 ms`，C 距 A 已有 `110 ms`，因此放行 A 和 C。

#### leading、trailing 与 maxWait

两种包装都可以扩展成可配置的首沿、尾沿：

- **只要尾沿**：一串调用结束、静默 `wait` 后执行最后一次输入。搜索框通常这样用。
- **只要首沿**：一串调用的第一次立即执行，之后在窗口内的调用被忽略。按钮防连点通常这样用。
- **首沿和尾沿都要**：第一次立即执行；窗口内若又有调用，窗口结束时再执行最后那次。窗口内只有一次调用时，尾沿不会重复执行它。

只用尾沿防抖时，持续输入会不断重设计时器。加上 maxWait (最大等待时间)后，连续输入再久，也会安排一次用当时最新输入的执行机会。具体时刻还取决于宿主何时运行计时回调。下节用 Lodash 看一种把 `maxWait` 配进节流的实现。

#### cancel 和 flush 只管还没执行的调用

`cancel()` 撤销尚未执行的那次调用；`flush()`（若实现提供）让它立即执行。两者都不触及**已经执行**的调用。如果那次调用已经发出 `fetch`，`cancel` 撤不回它：

- 想让旧响应不写回界面，要给每次请求一个身份（如递增的请求代次），响应回来时核对，见[服务端数据怎样缓存、刷新和乐观更新，迟到的响应又归谁？](#42.%20%E6%9C%8D%E5%8A%A1%E7%AB%AF%E6%95%B0%E6%8D%AE%E6%80%8E%E6%A0%B7%E7%BC%93%E5%AD%98%E3%80%81%E5%88%B7%E6%96%B0%E5%92%8C%E4%B9%90%E8%A7%82%E6%9B%B4%E6%96%B0%EF%BC%8C%E8%BF%9F%E5%88%B0%E7%9A%84%E5%93%8D%E5%BA%94%E5%8F%88%E5%BD%92%E8%B0%81%EF%BC%9F)。
- 想停止浏览器传输，要把 `AbortController` 的 `signal` 交给 `fetch`，在需要时调用 `abort()`；这只结束客户端这一侧，撤不回服务端已开始的工作，见[取消、超时和并发上限各自停得住什么？](#28.%20%E5%8F%96%E6%B6%88%E3%80%81%E8%B6%85%E6%97%B6%E5%92%8C%E5%B9%B6%E5%8F%91%E4%B8%8A%E9%99%90%E5%90%84%E8%87%AA%E5%81%9C%E5%BE%97%E4%BD%8F%E4%BB%80%E4%B9%88%EF%BC%9F)。

控件销毁时，移除事件监听器并调用 `cancel()`。

两个使用前提也由闭包状态决定：

- **同一组件要一直复用同一个包装实例。** 每次渲染都新建 `debounce(...)`，旧实例里的计时器就成了孤儿，每个实例只见过一次调用，防抖失效。
- **不要在每次输入时 `cancel`。** 那会清掉 `maxWait` 的计时起点。只在清空输入、排序成功提交或组件卸载这类“旧输入作废”的时点取消。

`setTimeout` 的延迟只是交给宿主安排计时任务，不保证回调在精确时刻运行；用 Node.js 26.13.0 的高分辨率时钟实测，有时会观察到比传入值略短的等待，而 Node.js 还会把小于 `1ms` 或大于 `2147483647ms` 的延迟当作 `1ms`、截掉小数部分（Node.js 规则，不能套到所有宿主）。计时器在事件循环里的语义见[事件循环怎样安排任务、微任务和渲染？](#2.%20%E4%BA%8B%E4%BB%B6%E5%BE%AA%E7%8E%AF%E6%80%8E%E6%A0%B7%E5%AE%89%E6%8E%92%E4%BB%BB%E5%8A%A1%E3%80%81%E5%BE%AE%E4%BB%BB%E5%8A%A1%E5%92%8C%E6%B8%B2%E6%9F%93%EF%BC%9F)。

### 实例：lodash 的 `_.debounce` 与 `_.throttle`

> [!info] 版本
> 本节按 lodash 4.18.1（2026-04-01 发布；2026-11-12 核对仍为最新稳定版）。下面的时刻用 lodash 4.18.1 源码配合假时钟复算。

一个只等静默的搜索框，可以沿用上面的手写函数。若长时间连续输入也要出结果，手写尾沿版需要另记最长等待的起点。需要立即提交时，还得加上执行并清理待处理调用的逻辑。已有 Lodash 的项目可用它的配置和 `flush()` 接手这些状态，仍要核对默认首尾沿，也仍由调用方管理已经发出的请求。

`_.debounce(func, wait, options)` 默认只在尾沿执行；`options` 有 `leading`、`trailing`、`maxWait`，返回的函数带 `cancel()` 和 `flush()`。`_.throttle(func, wait, options)` 默认 `leading` 和 `trailing` 都为 `true`，实现上就是调用 `_.debounce`，并令 `maxWait` 等于 `wait`。

下图上半部分把上节的 `0/40/110ms` 时间线交给默认的 `_.throttle(search, 100)`；下半部分是搜索框用 `_.debounce(search, 300, { trailing: true, maxWait: 1000 })`、从 `0ms` 起每隔 `120ms` 输入一次（依次是 `Ops 0`、`Ops 1`……）的两种输入长度：

![lodash 4.18.1：默认 _.throttle 在 0ms 首沿执行 A、100ms 尾沿执行 B、210ms 尾沿执行 C；maxWait 1000 时，输入 9 次只在 1000ms 执行 Ops 8，输入 12 次在 1000ms 执行 Ops 8、1620ms 尾沿执行 Ops 11](../../frontend/javascript/resources/lodash-throttle-maxwait-timeline.svg)

上半部分先在 `0 ms` 执行 A，在 `100 ms` 的尾沿执行 B。C 在 `110 ms` 到达时距 B 只过了 `10 ms`，所以留到 `110 + 100 = 210 ms`。只要首沿时，可以关闭 `trailing`。下半部分的 `Ops 8` 在 `8 × 120 = 960 ms` 到达，`1000 ms` 时先被 maxWait 执行。若这就是最后一次输入，它也就没有待执行的尾沿了。输入到第 12 次时，最后的 `Ops 11` 在 `1320 ms` 到达，`1320 + 300 = 1620 ms` 时走尾沿。

首沿、尾沿都开时，第一次立即执行；窗口内再有调用，尾沿才执行。需要立即提交尚待执行的尾部输入时调用 `flush()`：

~~~javascript
const search = _.debounce(fetchReports, 300, { leading: true, trailing: true });
search({ sort: "recent", query: "O" });   // 首沿立即执行
search({ sort: "recent", query: "Ops" }); // 窗口内第二次调用，尾沿待执行
search.flush();                           // 现在就执行 "Ops"
~~~

在 React 组件里，同一个 debounce 实例要跨渲染保存（例如放进 ref，只创建一次）。下面的 Hook 把本章规则放回报表页：排序由路由提交，Hook 只用已提交的 `committedSort`（已提交与待定导航的区别见[路由怎样把 URL 变成已提交的数据和界面？](#40.%20%E8%B7%AF%E7%94%B1%E6%80%8E%E6%A0%B7%E6%8A%8A%20URL%20%E5%8F%98%E6%88%90%E5%B7%B2%E6%8F%90%E4%BA%A4%E7%9A%84%E6%95%B0%E6%8D%AE%E5%92%8C%E7%95%8C%E9%9D%A2%EF%BC%9F)）；每次输入只更新参数和请求代次，不取消实例；清空输入、排序提交或卸载时才取消，并递增代次让旧响应作废。

> [!example]- React Hook：复用计时器、按已提交排序重查、拒绝过时响应
>
> 读代码时跟踪三份数据。`scheduleRef` 管同一个包装器里的计时器，`requestGenerationRef` 标记哪次请求可以写回，`searchResult` 和 `searchFailure` 再按当前排序和输入决定能否显示。只有 loader 成功提交的新排序才会驱动 Effect 重查。
>
> 输入 `Ops` 后，计时器调用 `fetchReports({ sort: "recent", query: "Ops" })`，合成服务返回 `[May Ops, April Ops]`。点击“最早优先”会立即导航；loader 成功提交 `oldest` 后，Effect 清理旧计时器、作废旧的 recent 请求，再排入 `(oldest, Ops)`。等待期间页面显示 loader 给的基础列表 April、May，拿到当前结果后显示 `[April Ops, May Ops]`。Back / Forward 同样以成功提交的 sort 驱动重查。点击当前已提交的排序是空操作，不取消当前搜索。页面用 `searchResults ?? loaderReports` 在搜索结果和基础列表间选择；只有 `(committedSort, query)` 与当前一致的结果和错误才显示。
>
> ~~~javascript
> import { useEffect, useRef, useState } from "react";
> import _ from "lodash";
> import { fetchReports } from "./report-api";
>
> function useReportSearch(committedSort, navigate) {
>   const [query, setQuery] = useState("");
>   const queryRef = useRef("");
>   const [searchResult, setSearchResult] = useState(null);
>   const [searchFailure, setSearchFailure] = useState(null);
>   const [searching, setSearching] = useState(false);
>   const requestGenerationRef = useRef(0);
>   const scheduleRef = useRef(null);
>   if (scheduleRef.current === null) {
>     scheduleRef.current = _.debounce(
>       async (queryAtInput, sortAtInput, generation) => {
>         try {
>           const reports = await fetchReports({ sort: sortAtInput, query: queryAtInput });
>           if (generation === requestGenerationRef.current) {
>             setSearchResult({ sort: sortAtInput, query: queryAtInput, reports });
>           }
>         } catch (error) {
>           if (generation === requestGenerationRef.current) {
>             setSearchFailure({ sort: sortAtInput, query: queryAtInput, error });
>           }
>         } finally {
>           if (generation === requestGenerationRef.current) setSearching(false);
>         }
>       },
>       300,
>       { trailing: true, maxWait: 1000 }
>     );
>   }
>   const scheduleReportSearch = scheduleRef.current;
>
>   useEffect(() => {
>     const generation = ++requestGenerationRef.current;
>     const latestQuery = queryRef.current;
>     setSearchResult(null);
>     setSearchFailure(null);
>     setSearching(Boolean(latestQuery));
>     if (latestQuery) scheduleReportSearch(latestQuery, committedSort, generation);
>     return () => {
>       requestGenerationRef.current += 1;
>       scheduleReportSearch.cancel();
>     };
>   }, [scheduleReportSearch, committedSort]);
>
>   function onSearchInput(nextQuery) {
>     queryRef.current = nextQuery;
>     setQuery(nextQuery);
>     setSearchResult(null);
>     setSearchFailure(null);
>     const generation = ++requestGenerationRef.current;
>     if (!nextQuery) {
>       scheduleReportSearch.cancel();
>       setSearching(false);
>       return;
>     }
>     setSearching(true);
>     scheduleReportSearch(nextQuery, committedSort, generation);
>   }
>
>   function onSortNavigation(nextSort) {
>     if (nextSort === committedSort) return; // 当前排序不再导航，也不取消搜索
>     navigate(`/reports/42?sort=${encodeURIComponent(nextSort)}#summary`); // 立即导航
>   }
>
>   const currentSearchResult =
>     searchResult?.sort === committedSort && searchResult?.query === query ? searchResult.reports : null;
>   const currentSearchError =
>     searchFailure?.sort === committedSort && searchFailure?.query === query ? searchFailure.error : null;
>
>   return {
>     query,
>     searchResults: currentSearchResult,
>     searchError: currentSearchError,
>     searching,
>     onSearchInput,
>     onSortNavigation,
>   };
> }
> ~~~

### 实例：ahooks 的防抖与节流 Hook

> [!info] 版本
> 本节按 ahooks v3.11.0（2026-10-27 发布；2026-11-12 核对仍为最新）。

上面的 React 例子用 `useRef` 跨渲染保存计时器，再挂上清理逻辑。只有一个控件且需要自定义切换排序的规则时，可以保留这个写法。很多控件都需要防抖时，重复创建包装器容易忘记在卸载时取消尚未运行的调用。已有 ahooks 的项目可以把这部分交给 Hook：一类延迟**值**，一类包装**函数**。排序变更后旧请求该何时作废，仍由页面决定。

| Hook | 返回 | 默认时序 |
|---|---|---|
| `useDebounce(value, options)` | 延迟更新后的值 | `wait` 1000 ms，`leading` false，`trailing` true；`maxWait` 可选 |
| `useThrottle(value, options)` | 限频后的值 | `wait` 1000 ms，`leading` 与 `trailing` 都为 true |
| `useDebounceFn(fn, options)` | `{ run, cancel, flush }` | `wait` 1000 ms，`leading` false，`trailing` true |
| `useThrottleFn(fn, options)` | `{ run, cancel, flush }` | `wait` 1000 ms，`leading` 与 `trailing` 都为 true |

若要沿用本例的 `300 ms`，需要显式传 `wait`。选择 `useDebounce` 时，Hook 只交出延迟更新的值，请求由依赖该值的代码发起。选择 `useDebounceFn` 时，通过 `run` 调度原函数，`cancel` 取消尚未运行的调用。请求发出后的刷新与取消见[服务端数据的刷新和请求归属](#42.%20%E6%9C%8D%E5%8A%A1%E7%AB%AF%E6%95%B0%E6%8D%AE%E6%80%8E%E6%A0%B7%E7%BC%93%E5%AD%98%E3%80%81%E5%88%B7%E6%96%B0%E5%92%8C%E4%B9%90%E8%A7%82%E6%9B%B4%E6%96%B0%EF%BC%8C%E8%BF%9F%E5%88%B0%E7%9A%84%E5%93%8D%E5%BA%94%E5%8F%88%E5%BD%92%E8%B0%81%EF%BC%9F)。

`useRequest` 自带的选项在 v3 叫 `debounceWait` / `throttleWait`；维护 v2 项目时会遇到旧名 `debounceInterval` / `throttleInterval`。升级前核对实际依赖版本，不要混用两代选项。

### 包装异步函数时，策略要重新定义

包装一个函数时，返回值或同步异常可以直接交给调用方。紧接着的[事件总线支线](#26.%20%E5%90%8C%E6%AD%A5%E4%BA%8B%E4%BB%B6%E6%80%BB%E7%BA%BF%E5%9C%A8%E5%88%86%E5%8F%91%E9%80%94%E4%B8%AD%E5%A2%9E%E5%88%A0%E7%9B%91%E5%90%AC%E5%99%A8%E4%BC%9A%E6%80%8E%E6%A0%B7%EF%BC%9F)把同样的调用规则用于一组监听器，`once` 还得处理分发中的重入。

若原函数返回 Promise，包装器在调用结束时看到的是 Promise 对象，异步操作可能仍在进行。计时这时只测到了同步部分，`memoize` 存进去的也是一个可能拒绝的 Promise。下一段主线追踪 [Promise 怎样传递随后才到的结果](#27.%20Promise%20%E5%92%8C%20async%20%E5%87%BD%E6%95%B0%E6%80%8E%E6%A0%B7%E4%BC%A0%E9%80%92%E5%80%BC%E5%92%8C%E5%A4%B1%E8%B4%A5%EF%BC%9F)。

> [!info]- 来源
> - rest 参数、函数闭包与 `length` 属性（“rest 参数收集实参”“柯里化与部分应用”）：[ECMAScript 2026 Function Objects](https://tc39.es/ecma262/2026/multipage/ordinary-and-exotic-objects-behaviours.html#sec-ecmascript-function-objects)（§10.2）、[Function instances `length`](https://tc39.es/ecma262/2026/multipage/fundamental-objects.html#sec-function-instances-length)（§20.2.4.1）。
> - 包装器转发接收者与实参（“包装通则”及各实现）：[ECMAScript 2026 Reflect.apply](https://tc39.es/ecma262/2026/multipage/reflection.html#sec-reflect.apply)、[OrdinaryCallBindThis](https://tc39.es/ecma262/2026/multipage/ordinary-and-exotic-objects-behaviours.html#sec-ordinarycallbindthis)。计时 API：[W3C High Resolution Time `performance.now()`](https://www.w3.org/TR/hr-time-3/#dom-performance-now)（Level 3，核对日期 2026-11-12）。TypeScript 显式 `this` 参数：[TypeScript Handbook: Declaring `this` in a Function](https://www.typescriptlang.org/docs/handbook/2/functions.html#declaring-this-in-a-function)。
> - 缓存键的存在检查与序列化（“memoize”）：[ECMAScript 2026 Map.prototype.has](https://tc39.es/ecma262/2026/multipage/keyed-collections.html#sec-map.prototype.has)（§24.1.3.9）、[JSON.stringify](https://tc39.es/ecma262/2026/multipage/structured-data.html#sec-json.stringify)（§25.5.4）。
> - 原始练习的题目契约与作者解法（rest 参数、组合、`once`、记忆化）：存档 [Return Length of Arguments Passed](../../archive/front-end/0-1_Learning_Notes/Typescript/leetcode30days/FunctionTransformations/2703.%20Return%20Length%20of%20Arguments%20Passed.md)、[Function Composition](../../archive/front-end/0-1_Learning_Notes/Typescript/leetcode30days/FunctionTransformations/2629.%20Function%20Composition.md)、[Allow One Function Call](../../archive/front-end/0-1_Learning_Notes/Typescript/leetcode30days/FunctionTransformations/2666.%20Allow%20One%20Function%20Call.md)、[Memoize](../../archive/front-end/0-1_Learning_Notes/Typescript/leetcode30days/FunctionTransformations/2623.%20Memoize.md)。
> - 计时器延迟只是安排任务、Node.js 的延迟钳制（“cancel 和 flush 只管还没执行的调用”末段）：[WHATWG HTML Timers](https://html.spec.whatwg.org/multipage/timers-and-user-prompts.html#timers)（Living Standard，核对日期 2026-11-12）、[Node.js Timers: `setTimeout`](https://nodejs.org/api/timers.html#settimeoutcallback-delay-args)（官方文档 26.13.1；略短等待为 Node.js 26.13.0 实测）。请求取消只停客户端：[WHATWG DOM Aborting ongoing activities](https://dom.spec.whatwg.org/#aborting-ongoing-activities)、[Fetch Standard: Aborting a fetch](https://fetch.spec.whatwg.org/#abort-fetch)、[MDN AbortController.abort()](https://developer.mozilla.org/en-US/docs/Web/API/AbortController/abort)。
> - lodash 实例（“实例：lodash 的 `_.debounce` 与 `_.throttle`”）：[Lodash 4.18.1 release](https://github.com/lodash/lodash/releases/latest)（2026-04-01 发布，2026-11-12 核对）；[`_.debounce` 的 leading/trailing/maxWait、cancel、flush 说明](https://github.com/lodash/lodash/blob/4.18.1/doc/README.md#_debouncefunc-wait0-options)；`_.throttle` 默认值及其委托 `_.debounce`、`maxWait: wait` 的实现：[lodash 4.18.1 `lodash.js`](https://github.com/lodash/lodash/blob/4.18.1/lodash.js)（`throttle` 函数）。maxWait 与 `_.throttle` 两条时间线为 lodash 4.18.1 + 假时钟复算。Hook 例子用到的 React [`useRef`](https://react.dev/reference/react/useRef) 与 [`useEffect`](https://react.dev/reference/react/useEffect)，核对日期 2026-11-12。
> - ahooks 实例（“实例：ahooks 的防抖与节流 Hook”）：[useDebounce](https://ahooks.js.org/hooks/use-debounce/)、[useDebounceFn](https://ahooks.js.org/hooks/use-debounce-fn/)、[useThrottle](https://ahooks.js.org/hooks/use-throttle/)、[useThrottleFn](https://ahooks.js.org/hooks/use-throttle-fn/)；v3 `debounceWait` / `throttleWait`：[v3.11.0 useRequest option types](https://github.com/alibaba/hooks/blob/v3.11.0/packages/hooks/src/useRequest/src/types.ts)；v2 旧选项迁移：[ahooks upgrade guide](https://ahooks.js.org/guide/upgrade/)（2026-11-06）；版本：[ahooks v3.11.0 release](https://github.com/alibaba/hooks/releases/tag/v3.11.0)（2026-10-27 发布，2026-11-12 核对）。
> - ahooks 的 `useDebounceFn` 在卸载时调用 `cancel()`，见 [v3.11.0 源码](https://github.com/alibaba/hooks/blob/v3.11.0/packages/hooks/src/useDebounceFn/index.ts)。
## 26. 同步事件总线在分发途中增删监听器会怎样？

报表 42 更新后，若只需刷新摘要，可以直接调摘要模块。当旧版界面和恢复模块也会随各自的挂载状态加入或退出，更新方就得替它们维护订阅清单。例子改为同步发布 `report:updated`，模块各自订阅，发布方只传事件名和更新信息。调用监听器时，监听器可能尚未返回便再次发布，这叫 reentrancy (重入)。本章追踪嵌套分发时，哪一次发布会看到改过的名单。

这里的 event bus (事件总线)是应用层的 publish–subscribe (发布订阅)实现，与浏览器 DOM 的事件分发无关；DOM 事件的传播与取消见[一次点击怎样传播到处理器，处理器该怎样注册和清理？](#4.%20%E4%B8%80%E6%AC%A1%E7%82%B9%E5%87%BB%E6%80%8E%E6%A0%B7%E4%BC%A0%E6%92%AD%E5%88%B0%E5%A4%84%E7%90%86%E5%99%A8%EF%BC%8C%E5%A4%84%E7%90%86%E5%99%A8%E8%AF%A5%E6%80%8E%E6%A0%B7%E6%B3%A8%E5%86%8C%E5%92%8C%E6%B8%85%E7%90%86%EF%BC%9F)。

### 一个用 Map 和 Set 实现的总线

总线用 Map (映射)按事件名找到一个 Set (集合)，按加入顺序登记各函数。同一个函数对同一个事件重复 `on` 只占一个位置。假设先登记刷新摘要的 `summary`，再登记更新旧版界面的 `legacy`。若直接遍历 Set，`summary` 删掉尚未轮到的 `legacy` 后，本轮会跳过它；这时新加入的 `recovery` 则可能跟进本轮。这适合希望订阅变更当场生效的约定。本例要让一轮发布从固定名单开始，便在 `emit` 开头复制出一个数组，再逐个调用其中的监听器。集合规则见 [Map 和 Set 的迭代](#22.%20%E6%95%B0%E7%BB%84%E3%80%81Map%E3%80%81Set%20%E5%92%8C%E6%99%AE%E9%80%9A%E5%AF%B9%E8%B1%A1%E6%80%8E%E6%A0%B7%E9%80%89%EF%BC%8C%E7%A9%BA%E4%BD%8D%E5%92%8C%E5%8E%BB%E9%87%8D%E6%9C%89%E5%93%AA%E4%BA%9B%E5%9D%91%EF%BC%9F)。

一次性监听器若在用户回调运行之后才注销，回调内的同步 `emit` 可能再次进入它。本例在调用前就标记并注销，用标记挡住仍含该监听器的旧快照。

~~~javascript
class EventBus {
  events = new Map();

  on(type, listener) {
    let listeners = this.events.get(type);
    if (!listeners) this.events.set(type, listeners = new Set());
    listeners.add(listener);
    return () => this.off(type, listener);
  }

  once(type, listener) {
    let fired = false;
    const wrapper = (...args) => {
      if (fired) return;
      fired = true;
      this.off(type, wrapper); // 在用户代码运行前注销
      listener(...args);
    };
    return this.on(type, wrapper);
  }

  off(type, listener) {
    const listeners = this.events.get(type);
    if (!listeners) return;
    listeners.delete(listener);
    if (listeners.size === 0) this.events.delete(type);
  }

  emit(type, ...args) {
    for (const listener of [...(this.events.get(type) ?? [])]) {
      listener(...args);
    }
  }
}
~~~

`once` 每次注册都新建一个包装函数和独立的 `fired` 标记，所以对同一事件调用两次 `once`，Set 里有两个包装器，各自最多调用一次原回调。

### 当前分发只走自己的快照

`emit` 开始时，`[...(this.events.get(type) ?? [])]` 立即复制出数组快照，本次循环只沿这个数组走：

- 从 Set 删除监听器，数组里仍保留原来排好的位置。只要分发走到该位置，就会调用这里保存的函数。
- 新加的监听器不进入已建立的快照；下一次 `emit`（包括同步嵌套的 `emit`）从更新后的 Set 复制新快照。
- 删的若是最后一个监听器，`off` 还会从 Map 删掉这个事件名；已有的数组快照不受影响。

`once` 特别需要区分这两个容器。注销从 Set 去掉包装器，仍握着旧快照的分发则要调用包装器，由它判断用户函数是否已经执行过。

### 跟踪一次三层嵌套分发

初始注册顺序是 `summary`（摘要）、用 `once` 注册的一次性监听器（下称 `once`）、`legacy`（旧版界面）。处理 `v10` 时，`summary` 移除 `legacy`、加入 `recovery`（恢复模块），然后同步发布 `v11`。处理 `v11` 时，`once` 的包装器先注销自己，再运行用户回调，回调又同步发布 `v12`。

`v10`、`v11`、`v12` 只是区分三次本地发布的合成标签，取自载荷里的 `version`，不是服务端的事件序列。总线不会按版本排序或丢弃旧事件；消费者要拒绝过时状态，得自己比较版本。

~~~javascript
const bus = new EventBus();
const trace = [];
const legacy = e => trace.push(`legacy v${e.version}`);
const recovery = e => trace.push(`recovery v${e.version}`);

bus.on("report:updated", e => {
  trace.push(`summary v${e.version}`);
  if (e.version === 10) {
    bus.off("report:updated", legacy);
    bus.on("report:updated", recovery);
    bus.emit("report:updated", { reportId: 42, version: 11 });
  }
});
bus.once("report:updated", e => {
  trace.push(`once v${e.version}`);
  bus.emit("report:updated", { reportId: 42, version: 12 });
});
bus.on("report:updated", legacy);
bus.emit("report:updated", { reportId: 42, version: 10 });
trace.join(" → ");
// "summary v10 → summary v11 → once v11 → summary v12 → recovery v12 → recovery v11 → legacy v10"
~~~

读图时，把左列当作此刻的订阅名单，右边三列各看自己开始时复制的快照。`v10` 在 `summary` 里进入 `v11` 后暂停原来的循环，等 `v11` 返回才从它自己的下一个位置继续。

~~~mermaid
sequenceDiagram
  participant Set as 总线 Set
  participant E10 as emit v10
  participant E11 as emit v11
  participant E12 as emit v12
  Note over Set: {summary, once, legacy}
  activate E10
  Note over E10: 快照 [summary, once, legacy]
  Note over E10: 记录 summary v10
  E10->>Set: summary：off(legacy)，on(recovery)
  Note over Set: {summary, once, recovery}
  E10->>E11: summary 同步调用 emit v11
  activate E11
  Note over E11: 快照 [summary, once, recovery]
  Note over E11: 记录 summary v11
  E11->>Set: once 包装器：fired = true，off(包装器)
  Note over Set: {summary, recovery}
  Note over E11: 记录 once v11（用户回调）
  E11->>E12: 用户回调同步调用 emit v12
  activate E12
  Note over E12: 快照 [summary, recovery]
  Note over E12: 记录 summary v12、recovery v12
  E12-->>E11: v12 分发结束，返回
  deactivate E12
  Note over E11: 记录 recovery v11
  E11-->>E10: v11 分发结束，返回
  deactivate E11
  Note over E10: once 包装器：fired 已为 true，直接返回
  Note over E10: 记录 legacy v10（仍在 v10 的快照里）
  deactivate E10
~~~

> [!example] 按嵌套深度缩进的日志
>
> ```text
> summary v10
>   summary v11
>   once v11
>     summary v12
>     recovery v12
>   recovery v11
> legacy v10
> ```

`legacy` 在 `v10` 中途就被删了，却仍记录了 `legacy v10`，因为删除时它已在 `v10` 的快照里；`recovery` 在 `v10` 中途才加入，只出现在之后建立的快照里。

`once` 靠两道保护才真正只运行一次，各管一处：

- **先注销包装器**，让之后建立的快照（`v12`）不再包含它；
- **`fired` 标记**拦住仍持有包装器的旧快照（`v10`），不让它再次进入用户函数。

设 `fired` 和注销都发生在调用用户代码之前，所以用户回调抛错时，这次 `once` 仍算已消费——和[包装函数一章的 `once`](#once%EF%BC%9A%E6%9C%80%E5%A4%9A%E6%89%A7%E8%A1%8C%E4%B8%80%E6%AC%A1%EF%BC%8C%E5%A4%B1%E8%B4%A5%E4%B9%9F%E7%AE%97%E4%B8%80%E6%AC%A1) 是同一种“最多尝试一次”的策略。

### 这份实现的行为边界

Set 的插入顺序由 ECMAScript 定义。总线何时复制名单、怎么通知和怎么传递异常，则由 API 自己定。上面的实现有以下行为。

- **分发是同步的。** 嵌套 `emit` 先完成，再回到外层监听器。
- **同步异常向外传播。** 某个监听器抛错，异常沿调用栈传给 `emit` 的调用者，本次快照里排在后面的监听器不再执行。
- **不等待 Promise。** 返回 Promise 的监听器不会被等待，它的拒绝也不由 `emit` 收集或处理。
- **增删不影响已建立的快照。** 若实现改为直接遍历实时集合、改用异步队列或隔离监听器异常，调用顺序和错误约定都会不同。

### 事件总线还是观察者模式

另一种常见做法是 Observer pattern (观察者模式)：拥有状态的对象自己保存观察者列表，直接通知它们。事件总线则让发布者和订阅者只通过事件名和中间的总线通信。

| | 观察者模式 | 事件总线 |
| --- | --- | --- |
| 订阅关系在哪 | 在拥有状态的对象上，顺着对象就能找到 | 在总线上，按事件名查 |
| 模块间引用 | 订阅者要拿到被观察对象 | 只共享总线和事件名 |
| 主要代价 | 耦合到具体对象 | 依赖清楚的事件名、载荷约定和调试追踪 |

在同一标签页的内存实现里，两种做法都要决定何时取订阅名单以及怎样处理重入。订阅关系应离状态多近、发布者应知道多少消费者，见[观察者与发布订阅的协作场景](../../engineering-foundations/practice/design-patterns-in-practice.md#%E8%A7%82%E5%AF%9F%E8%80%85%E3%80%81%E5%8F%91%E5%B8%83%E8%AE%A2%E9%98%85%E3%80%81%E5%9B%9E%E8%B0%83%E8%BF%98%E6%98%AF%20EventTarget%EF%BC%9F)。

### 跨出一个标签页之后

跨标签页通知需要浏览器通道传递消息，接收者再回到数据来源核实状态。见[标签页和窗口之间怎样互相通知](#47.%20%E6%B5%8F%E8%A7%88%E5%99%A8%E8%83%BD%E6%8A%8A%E7%8A%B6%E6%80%81%E5%AD%98%E5%9C%A8%E5%93%AA%E9%87%8C%EF%BC%8C%E6%A0%87%E7%AD%BE%E9%A1%B5%E5%92%8C%E7%AA%97%E5%8F%A3%E4%B9%8B%E9%97%B4%E6%80%8E%E6%A0%B7%E4%BA%92%E7%9B%B8%E9%80%9A%E7%9F%A5%EF%BC%9F)。

回到主线，如果监听器返回了 Promise，这份同步总线调用完就会继续走自己的快照。监听器启动的异步工作要由它自己处理失败，或交给另一个约定会观察返回值的调用方。下一章从[怎样接住异步的值和失败](#27.%20Promise%20%E5%92%8C%20async%20%E5%87%BD%E6%95%B0%E6%80%8E%E6%A0%B7%E4%BC%A0%E9%80%92%E5%80%BC%E5%92%8C%E5%A4%B1%E8%B4%A5%EF%BC%9F)开始。

> [!info]- 来源
> - Set 对每个值至多保存一次、`add` 不重复加入、按插入顺序遍历，支持快照的初始顺序（“一个用 Map 和 Set 实现的总线”“这份实现的行为边界”）：[ECMAScript 2026 Set Objects](https://tc39.es/ecma262/2026/multipage/keyed-collections.html#sec-set-objects)（§24.2、§24.2.4.1、§24.2.4.7、§24.2.4.17），核验于 2026-11-12。快照复制、`once` 包装器与异常传播是本章代码的可观察结果，不是规范规定的事件总线语义；三层嵌套日志在 Node.js 26.13.1 上复跑核对。
> - 浏览器 `EventTarget` 的分发、传播路径、监听器移除与取消属平台事件系统，与本章自建总线分开：[WHATWG DOM Living Standard §2.9–2.11 Events](https://dom.spec.whatwg.org/#events)，核验于 2026-11-12。
## 27. Promise 和 async 函数怎样传递值和失败？

打开 `/reports/42?sort=recent` 后，页面要等报表、摘要和权限三份数据。若其中一步失败，页面还得知道原因。上一章的同步总线可以叫完所有监听器就返回，这里的页面却需要接住请求随后才交付的结果。下面沿着 `then` 链和 `await` 看值或失败怎样到达调用方，再把三项独立请求合在一起等待。

### 本章要写的请求：报表、摘要和权限

报表、摘要和权限的三个地址一开始就都知道，可以同时请求。Fetch API 先交回 `Response` (响应对象)，拿到它之后还要检查状态、读取和解析正文、校验字段。三项都符合应用契约后，页面再按权限结果 `canReadRows` 决定是否读取明细。明细请求依赖权限，所以要等这一步。

本章最后写出的 `loadReport(reportId, sort, signal)` 要么履行为三份已校验的数据，要么以失败原因拒绝。传进去的 `AbortSignal` 能停住什么，留给[下一章](#28.%20%E5%8F%96%E6%B6%88%E3%80%81%E8%B6%85%E6%97%B6%E5%92%8C%E5%B9%B6%E5%8F%91%E4%B8%8A%E9%99%90%E5%90%84%E8%87%AA%E5%81%9C%E5%BE%97%E4%BD%8F%E4%BB%80%E4%B9%88%EF%BC%9F)；失败交给哪一层处理，见[错误处理一章](#30.%20%E4%B8%80%E6%AC%A1%E5%A4%B1%E8%B4%A5%E8%AF%A5%E7%94%B1%E5%93%AA%E4%B8%80%E5%B1%82%E5%A4%84%E7%90%86%EF%BC%9F)。

### 回调把后续步骤交给别人调用

callback (回调) 是作为参数交给另一段代码、由那段代码决定何时调用的函数。回调不一定异步：`array.map(fn)` 在当前调用里同步调用 `fn`，Fetch 的完成处理器则稍后才运行。

先只看“查权限，再查明细第一页”这个依赖。假如两个读取函数都用“错误在前、结果在后”的回调接口，第二步只能写在第一步的成功分支里，两步还各有一个要处理的错误出口。

~~~javascript
readPermissions("42", (error, permissions) => {
  if (error) return handle(error);
  if (!permissions.canReadRows) return;
  readFirstPage("42", (error, page) => {
    if (error) return handle(error);
    renderRows(page);
  });
});
~~~

Promise 把“将来才有的值或失败原因”变成一个可以传递的对象。后续步骤挂在这个对象上，不必一层层嵌套，失败也能沿同一条链传下去。

### Promise 的状态与执行器时机

Promise 从 pending (待定) 可以变为 fulfilled (履行) 或 rejected (拒绝)，履行和拒绝合称 settled (已结算)。一旦结算，状态固定。Promise 记录的是结果的交付状态，底层工作何时启动、能否中止由发起它的 API 决定。

`new Promise(executor)` 在构造时就同步调用 executor (执行器)。执行器用 `resolve` 或 `reject` 报告结果，如果在调用两者之前同步抛错，该异常会成为拒绝原因。把普通值交给 `resolve` 会履行 Promise；把另一个待定的 Promise 交给它，会跟随对方的结果，当前状态仍是待定。`.then()` 注册的处理器则会稍后运行。

~~~javascript
const response = new Promise(resolve => {
  console.log("执行器");
  setTimeout(() => resolve("报表响应已到"), 20);
});

console.log("构造完成");
response.then(value => console.log(value));
// 执行器
// 构造完成
// （计时回调得到调度后）报表响应已到
~~~

`20 ms` 是申请的计时延迟，后续要等宿主调度计时回调。调用 `resolve` 后，报表响应的处理器在浏览器里作为 microtask (微任务)排队，等同步调用栈清空后的微任务检查点再运行。这里先记住“先走完当前同步代码，再运行处理器”即可。与计时任务和绘制的完整顺序见[浏览器的事件循环](#2.%20%E4%BA%8B%E4%BB%B6%E5%BE%AA%E7%8E%AF%E6%80%8E%E6%A0%B7%E5%AE%89%E6%8E%92%E4%BB%BB%E5%8A%A1%E3%80%81%E5%BE%AE%E4%BB%BB%E5%8A%A1%E5%92%8C%E6%B8%B2%E6%9F%93%EF%BC%9F)，Node.js 的边界见[Node.js 的事件循环](../../engineering-foundations/runtime/node-event-loop-and-microtasks.md)。

### then 链怎样决定下一个 Promise

每次调用 `.then()` 都返回一个新 Promise，它的结局由处理器决定：

- 处理器返回普通值，新 Promise 以该值履行；
- 处理器抛出异常，新 Promise 以该异常拒绝；
- 处理器返回 Promise，新 Promise 跟随它的最终结局，这一步叫“采用”；
- 处理器返回 thenable (带 `then` 方法的对象)，新 Promise 会调用这个 `then`，看它回调解析函数还是拒绝函数来决定结局。

`.catch(handler)` 等价于 `.then(undefined, handler)`。拒绝会沿链一路传播，直到遇到拒绝处理器：

~~~javascript
function parseReport(response) {
  if (!response.ok) throw new Error("报表响应 HTTP " + response.status);
  return response.json();
}

fetch("/api/reports/42?sort=recent")
  .then(parseReport)
  .then(validateReport)
  .then(renderReport)
  .catch(showRequestFailure);
~~~

沿成功路径，`parseReport` 接到 `Response`，返回 `response.json()` 的 Promise。链等它解析出 JavaScript 值，才把值交给 `validateReport`，最后把校验结果交给 `renderReport`。解析拒绝时，校验和渲染都跳过，错误沿链到达 `showRequestFailure`。如果错误处理器只是显示提示并正常返回，`.catch()` 产生的 Promise 就履行；还需要让调用方收到拒绝时，应重新抛错。

`.finally(cleanup)` 无论履行还是拒绝都会运行，回调不接收原来的值或原因。回调返回的普通值被忽略；返回 Promise 或 thenable 时，链会等它结算。清理成功后，原来的值或拒绝原因原样继续传递。只有清理抛错，或返回最终拒绝的 Promise / thenable，清理错误才会取代原结果。`finally` 可以等待异步清理，但不能用返回值改写业务结果：

~~~javascript
Promise.resolve("报表值")
  .finally(() => Promise.resolve("清理结果"))
  .then(console.log); // 报表值

Promise.resolve("报表值")
  .finally(() => { throw new Error("清理失败"); })
  .catch(error => console.log(error.message)); // 清理失败
~~~

### async 函数在哪里暂停

只想给请求接一个解析步骤时，`.then(parseReport)` 已经很直接。如果后续每一步都要用到前面的多个结果，`then` 链就要逐步传递这些值，或把后续回调嵌进能读到这些值的作用域。`async function` 让这些值留在同一个函数的局部变量里，失败也能用语句级的 `try/catch` 处理。调用它时，函数体立即同步执行，直到遇到第一个 `await` 或函数结束。调用仍返回 Promise，即使在第一个 `await` 前抛错，也以拒绝的 Promise 交付。

`await` 让当前函数暂停，把控制权还给调用者，等被等待的值履行后再继续。即使这个值已经可用，后续代码也要等到之后的某个微任务才继续。被等待的值拒绝时，效果等于在 `await` 处抛错：可以被包围它的 `try/catch` 捕获，否则使函数返回的 Promise 拒绝。

~~~javascript
async function loadFirstPageIfAllowed(reportId) {
  const permissions = await getPermissions(reportId);
  if (!permissions.canReadRows) return null;
  return await getFirstPage(reportId);
}

loadFirstPageIfAllowed("42")
  .then(page => { if (page !== null) renderRows(page); })
  .catch(showRequestFailure);
~~~

这里用 Promise 接口重写前面的权限检查。`await getPermissions` 完成时，要么拿到允许读取明细的权限，才调用 `getFirstPage`；要么返回 `null` 表示跳过明细。接着要写的 `loadReport` 不同，报表、摘要和权限并无这样的启动依赖。`return p` 与 `return await p` 在本层有清理或错误处理时的差别，见[try 覆盖哪段控制流](#try%20%E8%AF%AD%E5%8F%A5%E8%A6%86%E7%9B%96%E5%93%AA%E6%AE%B5%E6%8E%A7%E5%88%B6%E6%B5%81)。

### fetch 履行不等于请求成功

Fetch 把一次 HTTP 请求拆成几步，每一步各有自己的“成功”和“失败”。只看 `fetch()` 的 Promise 是否履行，会把 404 当成成功。

| 步骤 | 这一步交出什么 | 失败怎样出现 | 调用方还要做什么 |
| --- | --- | --- | --- |
| `fetch(url, { signal })` | 响应头到达后的 `Response`；HTTP 404、500 也照样履行 | 网络错误（包括 CORS 检查失败）；`Response` 交出之前被中止，原因为 `signal.reason` | 检查 `response.ok`，或按接口契约检查 `status` |
| `response.ok` | 状态码在 200–299 时为 `true` | 非成功状态读到 `false` | 由应用选择抛错或处理该状态 |
| `response.json()` | 读完正文并按 JSON 解析出的值 | 正文读取失败；读取期间被中止；正文不是有效 JSON | 把解析结果当作未知数据 |
| 运行时校验 | 应用接受的数据 | 由应用代码在数据不符时抛错 | 只交出校验后的值 |

中止的时点决定它落在哪一步。`fetch()` 还没履行时中止，Fetch Promise 拒绝；`fetch()` 已经履行、`json()` 还在读正文时中止，`json()` 拒绝；`json()` 已经履行后再中止，不会撤回已解析的值。

最后一步不能交给类型系统。TypeScript 的 `Promise<Report>` 只在编译期约束代码，编译后被擦除，不会检查服务端返回的 JSON；外部数据应先当作 `unknown`，再用运行时校验收窄，见 [TypeScript 能保证什么，外部数据又该怎样验证？](#34.%20TypeScript%20%E8%83%BD%E4%BF%9D%E8%AF%81%E4%BB%80%E4%B9%88%EF%BC%8C%E5%A4%96%E9%83%A8%E6%95%B0%E6%8D%AE%E5%8F%88%E8%AF%A5%E6%80%8E%E6%A0%B7%E9%AA%8C%E8%AF%81%EF%BC%9F)。

### 三项请求一起等：loadReport

逐个 `await fetch()` 适合地址依赖前一个结果的请求。但报表、摘要和权限的地址在开始时都已知，等报表到达才发送摘要会把原本能重叠的等待串起来。这里一次启动三个 Fetch，再用 `Promise.all` 等齐结果。下图是第一轮等待：三次 `fetch()` 立即发出，`Promise.all` 等三份 `Response` 都到达，代码才检查 HTTP 状态。

![同一组报表参数与 signal 启动三个 Fetch；等待三份 Response，再检查 HTTP 状态](../../frontend/javascript/resources/report-promise-pipeline.svg)

第一张图的绿色出口交出三份状态可接受的 `Response`，它们是第二张图的输入。第二轮分别调用 `json()`，等齐之后才运行同步校验器。绿色的 `{ report, summary, permissions }` 是 `loadReport` 的返回数据，图底部的权限判断发生在调用它的页面代码中。

![三份响应分别读取 JSON，全部解析完成后逐项校验，交付报表摘要和权限，权限决定是否续读行](../../frontend/javascript/resources/report-promise-results.svg)

~~~javascript
async function loadReport(reportId, sort, signal) {
  const base = "/api/reports/" + encodeURIComponent(reportId);
  const paths = [
    base + "?sort=" + encodeURIComponent(sort),
    base + "/summary",
    base + "/permissions",
  ];

  const responses = await Promise.all(
    paths.map(path => fetch(path, { signal }))
  );

  const failed = responses.find(response => !response.ok);
  if (failed) throw new Error("HTTP " + failed.status);

  const [rawReport, rawSummary, rawPermissions] = await Promise.all(
    responses.map(response => response.json())
  );

  // 三个校验器同步返回已校验值；数据不符时同步抛错。
  return {
    report: validateReport(rawReport),
    summary: validateSummary(rawSummary),
    permissions: validatePermissions(rawPermissions),
  };
}
~~~

按时间顺序看这段代码：

1. 第一轮 `Promise.all` 等三个 Fetch Promise 全部履行。任一项拒绝时，它尽早以该原因拒绝，但不会取消另外两项已经发出的请求。
2. 三份 `Response` 都到达后，代码按输入顺序检查状态。本例选择等齐响应头再检查，因此报表的 `404` 即使最先到达，也得等另外两份响应。任一状态不成功，就在开始读取这些正文之前抛错。
3. 状态都成功后，第二轮同时调用三个 `json()`。任一项解析拒绝，后面的校验都不运行。
4. 三个校验器依次同步返回，或同步抛错。如果把校验器改成 `async` 函数，返回对象里的字段会变成 Promise：外层 `async` 函数不会递归等待普通对象的属性。

在浏览器模块中，页面用 `AbortController` (中止控制器)持有同一个 `signal`。下面的 `canReadRows` 是教学用的权限字段，假设 `validatePermissions` 已验证它为布尔值。

~~~javascript
const controller = new AbortController();
window.addEventListener("pagehide", () => controller.abort(), { once: true });

const data = await loadReport("42", "recent", controller.signal);
if (data.permissions.canReadRows) {
  // 继续读取报表行，见迭代器与生成器一章
} else {
  // 只显示报表和摘要
}
~~~

前端分支只决定要不要继续请求；明细 API 仍须在服务端独立验证调用者的读取权限。三项 Fetch 共用同一个 signal，页面离开时调用 `abort()`，Fetch 按自己的中止规则停止；Promise 组合器不会替页面调用 `abort()`。

### 组合器各在什么时候结束

`Promise.all` 适合三份结果缺一不可的报表。若页面装的是彼此独立的小部件，一个失败也应保留其余结果。可以给每项写成功与失败的处理器，再用 `all` 汇总。`allSettled` 直接生成逐项状态，但也要等最后一项结算才交回整组。想让小部件一到就显示，可以继续分别处理。

多个镜像只需一份可用结果时，关心的是首个成功。若 A 在 20 ms 拒绝、B 在 60 ms 履行，`race` 会在 20 ms 就报告失败，`any` 会等到 60 ms 交出 B。只有在“谁先结束就让谁决定结果”时，例如给等待设一个计时器，才用 `race`。这里的成功指传入的 Promise 已履行，所以应先让 HTTP 非成功状态和无效正文转为拒绝，再判断哪个镜像可用。

| 方法 | 组合 Promise 何时结束 | 空输入 | 报表页中的用途 |
| --- | --- | --- | --- |
| `Promise.all` | 全部履行才履行，结果数组按输入顺序；任一拒绝就拒绝 | 履行为 `[]` | 报表、摘要和权限都必需 |
| `Promise.allSettled` | 所有输入都结算后履行，每项给出 `status` 和 `value` 或 `reason` | 履行为 `[]` | 每个独立小部件分别显示成功或失败 |
| `Promise.any` | 首个履行就履行；全部拒绝才以 `AggregateError` 拒绝 | 以 `errors` 为空的 `AggregateError` 拒绝 | 多个镜像端点任一成功即可 |
| `Promise.race` | 首个结算的输入决定结果 | 永远 pending | 观察任务和计时器谁先结束 |

四个方法都从同步 iterable (可迭代对象)取得输入，决定组合 Promise 何时结算。`paths.map(path => fetch(...))` 在调用 `Promise.all` 前就已启动所有请求，因此组合器只能汇总结果。有空槽才发请求的做法见[有界并发池](#%E6%9C%89%E7%95%8C%E5%B9%B6%E5%8F%91%E6%B1%A0%EF%BC%9A%E4%BA%94%E9%A1%B5%E6%98%8E%E7%BB%86%EF%BC%8C%E5%90%8C%E6%97%B6%E6%9C%80%E5%A4%9A%E4%B8%A4%E9%A1%B5)。

> [!example] 完成顺序不改变结果位置
> 第二轮等待中，即使摘要正文最先解析完，它仍会写进输入中摘要所在的位置 `1`。例如摘要、权限、报表分别在 `20 ms`、`30 ms`、`50 ms` 时完成，`Promise.all` 在 `50 ms` 交出 `[rawReport, rawSummary, rawPermissions]`，三个校验器照原顺序取值。

### 组合器怎样保持输入顺序

原生组合器同步遍历输入，对每一项调用 `Promise.resolve`，再注册一个记得自己位置的处理器。第二项先结算，它的处理器也只写入第二个位置，所以结果顺序取决于输入顺序，与完成先后无关。

如果输入本来就是内建 Promise，且 `p.constructor === Promise`，`Promise.resolve(p)` 会直接返回 `p`。普通 thenable 要经过采用。先同步读取它的 `then` 属性，再把调用那个函数的工作排到稍后。下例给这两步各记一条日志。

~~~javascript
const events = [];
const thenable = {
  get then() {
    events.push("读取 then");
    return resolve => {
      events.push("调用 then");
      resolve("摘要已到");
    };
  },
};

Promise.resolve(thenable).then(value => events.push(value));
events.push("当前同步代码结束");
// 立即：["读取 then", "当前同步代码结束"]
// 随后再依次追加 "调用 then"、"摘要已到"
~~~

下面的实现只用来对应这两件事：`current` 记住结果位置，`remaining` 记住还要等几项。它以普通内建 `Promise` 为输入环境，省去规范中的子类和异常迭代处理。

> [!example]- 教学实现：四个 Promise 组合器
>
> ~~~javascript
> function allTeaching(iterable) {
>   return new Promise((resolve, reject) => {
>     const values = [];
>     let remaining = 1; // 哨兵：同步遍历还没结束
>     let index = 0;
>
>     for (const item of iterable) {
>       const current = index++;
>       remaining++;
>       Promise.resolve(item).then(value => {
>         values[current] = value;
>         if (--remaining === 0) resolve(values);
>       }, reject);
>     }
>
>     if (--remaining === 0) resolve(values);
>   });
> }
>
> function allSettledTeaching(iterable) {
>   return new Promise(resolve => {
>     const results = [];
>     let remaining = 1;
>     let index = 0;
>
>     for (const item of iterable) {
>       const current = index++;
>       remaining++;
>       Promise.resolve(item).then(
>         value => {
>           results[current] = { status: "fulfilled", value };
>           if (--remaining === 0) resolve(results);
>         },
>         reason => {
>           results[current] = { status: "rejected", reason };
>           if (--remaining === 0) resolve(results);
>         }
>       );
>     }
>
>     if (--remaining === 0) resolve(results);
>   });
> }
>
> function anyTeaching(iterable) {
>   return new Promise((resolve, reject) => {
>     const errors = [];
>     let remaining = 1;
>     let index = 0;
>
>     for (const item of iterable) {
>       const current = index++;
>       remaining++;
>       Promise.resolve(item).then(resolve, reason => {
>         errors[current] = reason;
>         if (--remaining === 0) {
>           reject(new AggregateError(errors, "没有输入履行"));
>         }
>       });
>     }
>
>     if (--remaining === 0) {
>       reject(new AggregateError(errors, "没有输入履行"));
>     }
>   });
> }
>
> function raceTeaching(iterable) {
>   return new Promise((resolve, reject) => {
>     for (const item of iterable) {
>       Promise.resolve(item).then(resolve, reject);
>     }
>     // 空输入没有能决定胜负的项，结果保持 pending。
>   });
> }
> ~~~
>
> `remaining` 从 `1` 开始，把“同步遍历还在进行”也算作一个未完成项，防止遍历途中就提前履行。两项 `all` 的计数经历 `1 → 2 → 3`，遍历结束减掉哨兵成为 `2`，两个处理器各减一次，归零时履行。空输入是 `1 → 0`，组合 Promise 当场履行 `[]`，但之后附加的 `.then()` 仍要稍后才运行。`any` 用同一个哨兵等待全部拒绝，并按输入位置登记原因。
>
> 规范里的同步遍历还有几条边界。读取普通 thenable 的 `then` 取值器时抛错，该项变成一个拒绝的 Promise，组合器继续读取后续项。已经取出一项、但处理它时同步抛错（例如已有 Promise 的 `constructor` 取值器抛错），组合 Promise 拒绝，并调用尚未耗尽的迭代器的可选 `return()` 关闭它。内建 Promise 走 `Promise.resolve` 捷径后，组合器仍会在同步遍历中读取并调用它的 `then`。如果是 `iterator.next()` 自己抛错，或读取结果的 `done` / `value` 时抛错，规范把迭代记录标为已完成，组合 Promise 拒绝，但不再调用 `return()`。

### 进阶：多条 Promise 链的处理器怎样交错

推导顺序时，要分清“注册处理器”和“把处理器作业放进队列”：

- 对已履行的 Promise 调用 `.then`，处理器作业立即入队；
- 对待定的 Promise 调用 `.then`，只保存一条 reaction (反应记录)，等它结算才入队；
- 一个作业运行后若使下游 Promise 履行，下游已保存的 reaction 排到队尾。

第一组代码里，两个源 Promise 都已履行，同步代码先把处理器 `0` 和 `2` 排进队列。`0` 运行后，它的下游处理器 `1` 才入队，排在 `2` 后面：

~~~javascript
Promise.resolve().then(() => console.log(0)).then(() => console.log(1));
Promise.resolve().then(() => console.log(2)).then(() => console.log(3));
// 0, 2, 1, 3
~~~

在下面这次运行中，处理器返回一个已履行的 Promise。外层要调它的 `then`，再等转发处理器把 `4` 交给外层，所以比直接返回数字多出两个作业。

~~~javascript
Promise.resolve().then(() => {
  console.log(0);
  return Promise.resolve(4);
}).then(value => console.log(value));

Promise.resolve().then(() => console.log(1))
  .then(() => console.log(2))
  .then(() => console.log(3))
  .then(() => console.log(5))
  .then(() => console.log(6));
// 0, 1, 2, 3, 4, 5, 6
~~~

下图从两条链刚注册完的队列开始。每一行画的是左侧动作执行完后的队列，用来追踪输出 `4` 的处理器为何排在 `3` 后面。

![采用和转发各占一轮作业；转发 4 履行第一条链的下游 Promise 时，输出 3 已在队首](../../frontend/javascript/resources/promise-interleaving-job-queue.svg)

下面两段沿用这个读法，逐段独立运行。

~~~javascript
Promise.resolve().then(() => console.log(0))
  .then(() => console.log(1)).then(() => console.log(2));
Promise.resolve().then(() => console.log(3))
  .then(() => console.log(4)).then(() => console.log(5));
Promise.resolve().then(() => console.log(6))
  .then(() => console.log(7)).then(() => console.log(8));
// 0, 3, 6, 1, 4, 7, 2, 5, 8
~~~

~~~javascript
Promise.resolve().then(() => {
  console.log(0);
  return Promise.resolve(1);
}).then(() => console.log(2)).then(() => console.log(3));

Promise.resolve().then(() => {
  console.log(4);
  return Promise.resolve(5);
}).then(() => console.log(6)).then(() => console.log(7));
// 0, 4, 2, 6, 3, 7
~~~

最后一段里，两条链各自的“采用”和“转发”交替进行，于是 `2` 和 `6` 都要等两个额外作业。旧的 Promise reaction 顺序练习原页仍在[归档入口](../../archive/front-end/Deprecated_Interview_Notes/promise-reaction-order-exercises.md)。这些顺序只涉及微任务之间；不要把它推成浏览器计时器、绘制和 Promise 之间的固定先后。

### 拿到结果之后：不再需要的请求怎样停下？

本章交出的 `loadReport` 契约是：三项数据全部成功、解析并通过校验才履行；任一步失败就拒绝，但已经启动的其他请求不会因此停下。Promise 只负责传递结果和失败，限流、超时和取消都要另外实现。下一章[取消、超时和并发上限各自停得住什么？](#28.%20%E5%8F%96%E6%B6%88%E3%80%81%E8%B6%85%E6%97%B6%E5%92%8C%E5%B9%B6%E5%8F%91%E4%B8%8A%E9%99%90%E5%90%84%E8%87%AA%E5%81%9C%E5%BE%97%E4%BD%8F%E4%BB%80%E4%B9%88%EF%BC%9F)从这里接手：`signal` 能让哪些工作停下，`Promise.race` 超时又为什么只是停止等待。`canReadRows` 为真之后怎样逐页读取行，见[迭代器和生成器一章](#29.%20%E8%BF%AD%E4%BB%A3%E5%99%A8%E5%92%8C%E7%94%9F%E6%88%90%E5%99%A8%E6%80%8E%E6%A0%B7%E6%8C%89%E9%9C%80%E4%BA%A7%E5%87%BA%E5%80%BC%EF%BC%8C%E6%8F%90%E5%89%8D%E9%80%80%E5%87%BA%E6%97%B6%E6%80%8E%E6%A0%B7%E6%B8%85%E7%90%86%EF%BC%9F)。

> [!info]- 来源
> - **Promise 状态、执行器、then 链、thenable 采用、`finally`、组合器与 async 函数（全章）。** [ECMAScript 2027 草案（2026-11-08）](https://tc39.es/ecma262/)，核对日期：2026-11-12。异步函数 §15.8，迭代抽象操作 §7.4，Promise §27.5；对应 [Promise 对象](https://tc39.es/ecma262/#sec-promise-objects)、[`Promise.resolve`](https://tc39.es/ecma262/#sec-promise.resolve)、[thenable 采用作业](https://tc39.es/ecma262/#sec-newpromiseresolvethenablejob)、[`Promise.all`](https://tc39.es/ecma262/#sec-promise.all)、[`allSettled`](https://tc39.es/ecma262/#sec-promise.allsettled)、[`any`](https://tc39.es/ecma262/#sec-promise.any)、[`race`](https://tc39.es/ecma262/#sec-promise.race)、[`finally`](https://tc39.es/ecma262/#sec-promise.prototype.finally)、[PerformPromiseThen](https://tc39.es/ecma262/#sec-performpromisethen)、[TriggerPromiseReactions](https://tc39.es/ecma262/#sec-triggerpromisereactions)、[NewPromiseReactionJob](https://tc39.es/ecma262/#sec-newpromisereactionjob)、[IteratorStepValue](https://tc39.es/ecma262/#sec-iteratorstepvalue)、[IteratorClose](https://tc39.es/ecma262/#sec-iteratorclose)、[async function definitions](https://tc39.es/ecma262/#sec-async-function-definitions)。
> - **执行器的 `resolve` 与最终结算的关系。** [ECMAScript 2026 Promise Resolve Functions](https://tc39.es/ecma262/2026/multipage/control-abstraction-objects.html#sec-promise-resolve-functions)。
> - **“Promise 的状态与执行器时机”中的宿主队列。** 浏览器把 Promise 作业放进微任务队列并在检查点运行：[WHATWG HTML §8.1.6.6.4 HostEnqueuePromiseJob](https://html.spec.whatwg.org/multipage/webappapis.html#hostenqueuepromisejob)、[§8.1.7 Event loops](https://html.spec.whatwg.org/multipage/webappapis.html#event-loops)、[Perform a microtask checkpoint](https://html.spec.whatwg.org/multipage/webappapis.html#perform-a-microtask-checkpoint)，Living Standard 更新时间 2026-11-11。计时器最短延迟见 [HTML §8.7 Timers](https://html.spec.whatwg.org/multipage/timers-and-user-prompts.html#timers)。Node.js 的 `process.nextTick()`、`queueMicrotask()` 与 Promise 微任务边界见 [Node.js v26.13.0 Process](https://nodejs.org/download/release/v26.13.0/docs/api/process.html#when-to-use-queuemicrotask-vs-processnexttick)。
> - **“fetch 履行不等于请求成功”表。** [WHATWG Fetch §2.2.6 Responses](https://fetch.spec.whatwg.org/#responses)、[Response.ok](https://fetch.spec.whatwg.org/#dom-response-ok)（200–299）、[§5.3 Body mixin 与 `json()`](https://fetch.spec.whatwg.org/#dom-body-json)、[Main fetch](https://fetch.spec.whatwg.org/#main-fetch)、[§5.5 Abort a fetch](https://fetch.spec.whatwg.org/#abort-fetch)，Living Standard 更新时间 2026-10-19，核对日期 2026-11-12。HTTP 非成功状态仍产生 Response；网络错误与中止使 Fetch Promise 拒绝；中止会使仍在读取的正文出错。
> - **“loadReport”中的页面中止。** [WHATWG DOM §3 Aborting ongoing activities](https://dom.spec.whatwg.org/#aborting-ongoing-activities)，Living Standard 更新时间 2026-11-11：Promise 本身没有内建中止，API 自行选择是否接受 `AbortSignal`。
> - **TypeScript 类型擦除一句。** [TypeScript Handbook：Erased Types](https://www.typescriptlang.org/docs/handbook/2/basic-types.html#erased-types)，访问日期 2026-11-12。
> - **“进阶：多条 Promise 链的处理器怎样交错”输出与本章其他示例输出。** 原稿在 Node.js v26.13.0 运行；本次在 Node.js v26.13.1（ESM 与 CommonJS 顺序一致）重跑四段交错代码、thenable 取值时序、`finally` 结果传递和空输入组合器，结果相同。
## 28. 取消、超时和并发上限各自停得住什么？

上一章的 [`loadReport`](#%E4%B8%89%E9%A1%B9%E8%AF%B7%E6%B1%82%E4%B8%80%E8%B5%B7%E7%AD%89%EF%BC%9AloadReport) 同时发出三项请求。即使调用方已经收到失败，其他请求可能仍在传输。报表页还要在有权限时读取五页明细，没必要一次发出全部页的请求。两个场景可以用三种动作处理：结束等待、请已启动的工作停止，以及让还没启动的工作继续排队。

### 三种“停”分别停住什么

Promise 没有通用的取消操作。拿到一个 Promise，只能决定还等不等它，不能让产生它的工作停下。前端常用的三种手段作用在不同对象上：

| 手段 | 真正停住什么 | 停不住什么 |
| --- | --- | --- |
| 超时竞速（`Promise.race` 与计时器） | 调用方不再等待：先到的拒绝决定结果 | 底层工作仍可能继续，并在之后完成或产生副作用 |
| `AbortSignal` (中止信号) | 接受并监听这个 signal 的 API 按自己的规则停止，例如 Fetch 中止请求和正文读取 | 忽略 signal 的代码、普通 Promise、同步函数；服务端已经收到并执行的写入 |
| 并发上限（任务池的 `limit`） | 还没启动的任务暂时不启动 | 已经启动的任务；任务内部另外发起、却没纳入返回值的工作 |

`AbortSignal` 是 cooperative cancellation (协作式取消)。接收方要检查 `signal.aborted`、监听 `abort`，或把信号传给实际做事的 API。对同一次请求，计时器只用来结束等待时，浏览器可能仍在接收正文；如果计时器触发的是 Fetch 收到的中止信号，浏览器还能停止仍在进行的读取。服务端是否完成了写入，则要[另行查明结果再决定能否重试](../../engineering-foundations/services/deadlines-retries-and-unknown-outcomes.md)。服务端工作自身可以响应的取消边界见[进程、线程和异步 I/O 的取消](../../engineering-foundations/runtime/processes-threads-and-async-io.md#%E5%8F%96%E6%B6%88%E8%83%BD%E8%AF%81%E6%98%8E%E4%BB%80%E4%B9%88%EF%BC%9F)。

### AbortSignal 怎样传到工作里

`AbortController` (中止控制器)由拥有这项工作生命周期的一方持有，例如页面；它的 `controller.signal` 交给工作方。调用 `controller.abort(reason)` 后，`signal.aborted` 变为 `true`，`signal.reason` 记下原因（不传时是名为 `AbortError` 的 `DOMException`），并派发一次 `abort` 事件。

把同一个 `controller.signal` 传给 `loadReport` 的三个 Fetch 后，AbortController 发出一次中止，三项请求各自按当时所处的阶段响应。比如一项还在等响应头、另一项正在读正文，拒绝会分别落在 `fetch()` 和 `json()`。具体时点见[Fetch 的交付步骤](#fetch%20%E5%B1%A5%E8%A1%8C%E4%B8%8D%E7%AD%89%E4%BA%8E%E8%AF%B7%E6%B1%82%E6%88%90%E5%8A%9F)。

应用自己写的异步代码要在边界处主动检查信号：开始一步之前看 `signal.aborted`，一步做完、准备要下一项之前再看一次。[游标分页的消费循环](#%E6%B8%B8%E6%A0%87%E5%88%86%E9%A1%B5%E7%9A%84%E5%BC%82%E6%AD%A5%E7%94%9F%E6%88%90%E5%99%A8)就在每行追加前后各查一次。

### 用计时器等待：sleep

要给等待设预算，先要有一个独立的计时结果。`sleep` 把计时回调变成一个可以 `await` 的 Promise，等待期间当前线程仍能处理别的工作。

~~~javascript
function sleep(millis) {
  return new Promise(resolve => setTimeout(resolve, millis));
}

const start = Date.now();
sleep(100).then(() => console.log(Date.now() - start)); // 以 100 ms 为延迟参数，打印实际间隔
~~~

`sleep` 只等一个宿主计时器，不阻塞当前线程。计时器的延迟到期，只表示回调从此可以被调度：它不会打断正在运行的 JavaScript，负载重时回调还会更晚运行。计时器怎样排进事件循环，见[事件循环怎样安排任务、微任务和渲染？](#2.%20%E4%BA%8B%E4%BB%B6%E5%BE%AA%E7%8E%AF%E6%80%8E%E6%A0%B7%E5%AE%89%E6%8E%92%E4%BB%BB%E5%8A%A1%E3%80%81%E5%BE%AE%E4%BB%BB%E5%8A%A1%E5%92%8C%E6%B8%B2%E6%9F%93%EF%BC%9F)。浏览器的 `setTimeout` / `setInterval` 返回数值 ID，Node.js 返回 `Timeout` 对象；TypeScript 里对应哪种类型，取决于项目选择的宿主类型声明。

### 超时包装只停止等待

直接 `await` 请求，会等它完成或失败，应用没有给这次等待设定上限。可以让原工作与计时器竞速，用先结算的一方决定调用方看到的结果。下面的 `timeLimit` 保留原调用的参数和接收者，给等待加一个时间预算。

~~~javascript
function timeLimit(fn, millis) {
  "use strict";
  return function (...args) {
    let timerId;
    const timeout = new Promise((_, reject) => {
      timerId = setTimeout(
        () => reject(new Error("Time Limit Exceeded")),
        millis
      );
    });

    let work;
    try {
      work = Promise.resolve(Reflect.apply(fn, this, args));
    } catch (error) {
      work = Promise.reject(error);
    }

    return Promise.race([work, timeout])
      .finally(() => clearTimeout(timerId));
  };
}
~~~

阅读代码时先找 `race` 的两个输入。`timeout` 由计时回调拒绝，`work` 由原函数的返回值或同步抛错决定。严格模式下的普通包装函数能[转发原来的接收者和参数](#%E5%8C%85%E8%A3%85%E9%80%9A%E5%88%99%EF%BC%9A%E7%94%A8%20apply%20%E8%BD%AC%E5%8F%91%EF%BC%8C%E7%94%A8%20finally%20%E6%94%B6%E5%B0%BE)。竞速结算后，`finally` 清理计时器。如果计时回调先决定结果，调用方收到拒绝，原工作仍会继续。

> [!example] 50 ms 的等待上限不是 50 ms 后强行中断
> - 请求要 100 ms 才完成，`timeLimit(request, 50)` 在超时回调得到调度后拒绝调用方，底层请求还在继续。
> - 函数等待 120 ms 后返回两参数之和，`timeLimit(fn, 150)(5, 10)` 在正常调度下得到 `15`。
> - 函数同步抛错时，立即构造一个拒绝的 `work`，竞速通过 Promise 处理器传播它并清掉计时器。
> - 函数同步占用 80 ms，再返回一个已履行的 Promise。80 ms 里计时器无法抢占 JavaScript；同步代码让出后，`work` 的处理器是微任务，先于已到期的计时器任务运行，所以这次调用成功。50 ms 不是硬实时截止线。

如果超时后还要停止 Fetch，可以设一个计时器，到期调用 `controller.abort()`，请求先结束则清理计时器。只需要超时信号时，可直接把 `AbortSignal.timeout(50)` 传给 Fetch，超时原因是名为 `TimeoutError` 的 `DOMException`。这里的 50 ms 按活动时间计，例如文档进入 back/forward cache (前进/后退缓存，BFCache) 时会暂停计时。需要主动中止或指定中止原因时，仍应保留自己的控制器。

> [!info] TypeScript 的 this 参数不改变运行时调用
> 显式 `this` 参数描述接收者，传参列表仍由 `Args` 表示。如果 `Result` 是原函数的返回类型，包装后得到 `Promise<Awaited<Result>>`：普通值变成履行值，原函数返回 Promise 时则采用它的结果。`Awaited` 的类型含义见[工具类型一章](#%E5%B8%B8%E7%94%A8%E5%B7%A5%E5%85%B7%E7%B1%BB%E5%9E%8B%E9%80%9F%E6%9F%A5)。
>
> ~~~typescript
> type TimedFunction<This, Args extends unknown[], Result> =
>   (this: This, ...args: Args) => Promise<Awaited<Result>>;
> ~~~

### 取消计时器：哪些调用还会发生

一次性计时器可以把 ID 封进取消函数。下面用合成时钟对照取消先发生和回调先发生，`t` 是传给计时器的毫秒数，也就是代码里的 `millis`，`cancelT` 是调用取消函数的时刻。

~~~javascript
function cancellable(fn, args, millis) {
  const timerId = setTimeout(() => fn(...args), millis);
  return () => clearTimeout(timerId);
}
~~~

| 输入 | 预期调用 | 原因 |
| --- | --- | --- |
| `fn(x)=x*5`，`args=[2]`，`t=20`，`cancelT=50` | 约 20 ms 调用一次，结果 `10` | 回调先运行，之后的取消撤不回它 |
| `fn(x)=x²`，`args=[2]`，`t=100`，`cancelT=50` | 不调用 | 取消时回调仍在等待 |
| `fn(x,y)=x*y`，`args=[2,4]`，`t=30`，`cancelT=100` | 约 30 ms 调用一次，结果 `8` | 回调在取消前已完成 |

`clearTimeout` 只能清掉还没执行的回调，不打断已开始运行的函数，也不把函数结果交给 `cancellable` 的调用者。`fn` 依赖 `this` 时，要显式传接收者或先绑定。

重复计时器版本要求先立即调用一次，再按间隔安排后续调用：

~~~javascript
function cancellableInterval(fn, args, millis) {
  fn(...args); // 第一次同步调用
  const intervalId = setInterval(() => fn(...args), millis);
  return () => clearInterval(intervalId);
}
~~~

| 输入 | 理想化调用时刻 | 每次结果 |
| --- | --- | --- |
| `fn(x)=2*x`，`args=[4]`，`t=35`，`cancelT=190` | `0, 35, 70, 105, 140, 175 ms` | `8` |
| `fn(x,y)=x*y`，`args=[2,5]`，`t=30`，`cancelT=165` | `0, 30, 60, 90, 120, 150 ms` | `10` |
| `fn(x,y,z)=x+y+z`，`args=[5,1,3]`，`t=50`，`cancelT=180` | `0, 50, 100, 150 ms` | `9` |

表里的毫秒是题目输入，不是计时保证。`setInterval` 不等待回调返回的 Promise：`fn` 是异步函数且一次执行比间隔长时，下一次调用照样开始，多次调用会重叠。`clearInterval` 只阻止以后的回调，不取消已经启动的 Promise 工作；重叠和失败策略要由调用方另外规定，例如改用“上一次结束后再 `setTimeout` 下一次”。

### 把任务写成工厂，才能控制何时启动

`fetch(url)` 一调用就发出请求。如果先创建五个 Fetch Promise 再交给 `Promise.all`，五个请求在创建时就已全部发出，组合器只能等结果，无从控制启动时机。

报表 42 在 `canReadRows === true` 之后要读取明细行，共五页，页码事先已知。要控制何时启动，就把每页写成 task factory (任务工厂)：一个被调用时才发起请求的函数。下面的 `map` 只生成五个函数，此时一页也没请求：

~~~javascript
function createPageTasks(reportId, sort) {
  return [1, 2, 3, 4, 5].map(page => async ({ signal }) => {
    const query = new URLSearchParams({ page: String(page), sort });
    const url =
      "/api/reports/" + encodeURIComponent(reportId) + "/rows?" + query;
    const response = await fetch(url, { signal });
    if (!response.ok) throw new Error("页 " + page + " 请求失败");
    return response.json();
  });
}
~~~

任务池把一次工厂调用算作一个槽位，要等它返回的 Promise 结算才补位。上例用 `json()` 的结果演示调度，调用方随后只打印结果。真实页面要在显示行前按[数据边界的做法](#%E5%A4%96%E9%83%A8%E6%95%B0%E6%8D%AE%E8%BF%9B%E5%85%A5%E5%BA%94%E7%94%A8%E7%9A%84%E4%B8%89%E6%AD%A5)校验明细。

这种上限只能管住工厂承诺等待的工作。状态成功时，`return response.json()` 让槽位一直占到读完正文并解析。非 2xx 时，工厂会先抛错，池随即有空槽，旧响应的正文流却可能还开着。工厂内部若额外并发执行几项工作，它们也都算在这个槽位里。

### 有界并发池：五页明细，同时最多两页

本例要求同时等待的任务不超过两个。可以每两项一批，等本批都结束再开下一批。为比较分批和逐个补位，以下时间线只取五页主例的前三页并使用合成延迟。页 1 在 `0 ms` 启动，`30 ms` 得到 `"A"`；页 2 同时启动，在 `10 ms` 以 `Error("B failed")` 拒绝；页 3 启动后要 `20 ms` 才得到 `"C"`。

如果失败后仍要读页 3，分批必须等页 1 完成，三页在 `30 + 20 = 50 ms` 等齐。逐个补位在页 2 失败后立即启动页 3，页 1 和页 3 都在 `30 ms` 结束。若业务要拿本批的结果才能确定下一批输入，分批更直接。

任务池 `runBounded(tasks, limit, options)` 按需从同步 iterable (可迭代对象)取任务工厂。工厂会收到 `{ signal, index }`。`index` 从 `0` 开始，决定结果放在哪个位置，所以页 `2` 对应 `results[1]`。

调度过程如下：

1. `nextIndex` 记录下一个输入位置，`active` 集合保存正在运行的任务，`peakActive` 记录同时运行任务数的峰值。
2. 有空槽时，不断取出下一项并启动。
3. 槽位填满后，用 `Promise.race` 等“某个任务结算”与“池收到停止通知”中先发生的一个。
4. 任务结算腾出槽位，回到第 2 步。每项结果写入 `results[index]`，完成先后不改变结果位置。

逐个补位还要回答：失败腾出来的槽要不要再用？池有两种 failure policy (失败策略)。`stop` 从此停止取项，`collect` 则记下失败并继续。第一张图带着同一组三页输入走到 `10 ms`，这时只完成了页 2，页 1 仍活动，页 3 尚未启动。

![三项合成分页任务输入任务池：页 1 与页 2 在 t=0ms 占满两个活动槽；页 2 在 t=10ms 以 new Error("B failed") 拒绝，页 1 仍在运行，页 3 尚未启动](../../frontend/javascript/resources/bounded-pool-input-failure.svg)

第二张图从这里分叉。左边留空槽并等页 1 收尾，右边把页 2 的失败写到 `results[1]`，用这个槽位启动页 3。

![页 2 的 new Error("B failed") 分成 stop 与 collect 两条路径：stop 停止取项、尝试 return 一次、排空页 1 后拒绝；collect 把拒绝写入索引 1，启动页 3，并按输入位置返回 A、错误记录和 C](../../frontend/javascript/resources/bounded-pool-outcomes.svg)

| 时刻 | 活动状态 | `failure: "stop"` | `failure: "collect"` |
| --- | --- | --- | --- |
| `0 ms` | 页 1、页 2 启动，活动数 `2` | `peakActive = 2` | `peakActive = 2` |
| `10 ms` | 页 2 拒绝，页 1 仍在运行 | 记下首个失败，停止取项，尝试调用一次迭代器的 `return()`；页 3 不启动 | 在 `results[1]` 记下拒绝，腾出的槽位启动页 3 |
| `30 ms` | 页 1 完成；`collect` 下页 3 也在此刻完成（10 + 20） | 排空后以 `new Error("B failed")` 拒绝 | 履行三条按位置排列的记录：A、错误、C；峰值仍是 `2` |

`stop` 是默认策略。它停止取项后，对还没取完的输入迭代器调用一次可选的 `return()`，通知它提前结束（例如让生成器执行 `finally`），然后等已启动的任务全部结算，这一步叫 drain (排空)，最后以首个停止原因拒绝。一次 `return()` 不保证迭代器完成了自己的清理；排空也只表示池不再等任何任务，不回滚已完成的写入，不强行终止忽略 signal 的工作。

`collect` 为每个实际启动的任务保存一条记录：`{ status: "fulfilled", value }` 或 `{ status: "rejected", reason }`。它在失败后继续填充空槽，直到输入取完、活动任务全部结算。没有启动的任务没有记录。

### 页面离开时：abort 停止调度，不终止任务

另跑一次三页示例，这次用户在 `5 ms` 离开页面，早于页 2 原定失败的时刻。池和运行中的工厂都已经收到了页面的 `signal`。`controller.abort()` 让池停止取项、请求关闭输入，Fetch 则按自己的规则停止。忽略信号的任务仍要等到它自行结算。

| 时刻 | 池和输入 | 已启动的任务 |
| --- | --- | --- |
| `0 ms` | 页 1、页 2 启动，活动数 `2` | 两个工厂收到同一个 `pageSignal` |
| `5 ms`，页面调用 `abort()` | 停止取项，尝试 `return()` 一次，不启动页 3，唤醒调度器 | 支持中止的 Fetch 收到信号；忽略它的工作继续运行 |
| 已启动任务全部结算后 | 以首个停止原因拒绝池调用 | 不再启动新任务 |

任务失败和 abort 都走池内部的 `stop(reason)`，停止原因以最先的那次为准：`stop` 策略下页 2 的失败先到，后来的 abort 不会替换它；abort 先到，随后的任务失败也不替换中止原因。`collect` 不因单项失败停止，但外部 abort 仍会停止整池并拒绝。

“页面离开就取消”和“任一任务失败就取消兄弟请求”是两项独立策略。本例只把页面的信号传给任务，任务失败不会调用 `abort()`；需要失败时中止在途请求，要另建控制器并写明策略。

调用方在权限校验通过后创建任务，选用 `collect`，让单页失败不影响其他页：

~~~javascript
const pageSignal = controller.signal;
const pageTasks = createPageTasks("42", "recent");
const { results, peakActive } = await runBounded(pageTasks, 2, {
  failure: "collect",
  signal: pageSignal,
});

for (const [index, result] of results.entries()) {
  if (result.status === "fulfilled") console.log(index, result.value);
  else console.error(index, result.reason);
}
~~~

外部 abort、输入迭代器出错或非法任务项会让整个池拒绝，此时 `await runBounded(...)` 抛出原因，拿不到 `results`。

如果事先不知道页码，每一页要等上一页返回 `nextCursor` 才能确定，就无法提前构造这组任务，只能顺序读取，见[游标分页的异步生成器](#%E6%B8%B8%E6%A0%87%E5%88%86%E9%A1%B5%E7%9A%84%E5%BC%82%E6%AD%A5%E7%94%9F%E6%88%90%E5%99%A8)。

### 教学实现：runBounded

长代码先按三个阶段读。填槽时看 `active.size` 和 `nextIndex`，结算时看 `runTask` 怎样按位置写 `results`，停止时看 `stop` 怎样保留原因、唤醒 `race`、最后等待活动任务结束。

这份实现的契约如下。

- `limit` 必须是大于 0 的安全整数；`failure` 只能是 `"stop"` 或 `"collect"`。
- 输入是同步可迭代对象，逐项产出的值必须是函数；池只在有空槽时以 `{ signal, index }` 调用它。输入中尚未取到的项不检查。
- 池仍在等待的任务数不超过 `limit`。成功时履行 `{ results, peakActive }`；`stop` 时以首个停止原因拒绝；`collect` 时履行已运行项的状态记录。
- 外部 abort、同步输入错误和非法任务项都会拒绝整个池，即使 `failure` 是 `"collect"`。
- 停止或 abort 后不再取项，并尝试对未耗尽的迭代器调用一次可选的 `return()`；清理异常不覆盖首个停止原因。池会等已启动任务的返回值结算。
- 不提供重试、异步迭代输入、持久配额或持久化。

如果输入方在 `iterator.next()` 里同步触发 abort，池正处于取项中。它先用 `returnAfterNext` 记下关闭请求，等 `next()` 返回再决定如何处理。返回 `{ done: true }` 就记为输入已取完。返回 `{ done: false, value: task }` 时，请求关闭并放下刚取到、还没开始的任务。示例约定 `done` 和 `value` 是普通数据属性，读它们时无需再执行输入方的代码。

> [!example]- 完整代码：runBounded
>
> ~~~javascript
> async function runBounded(tasks, limit, { failure = "stop", signal } = {}) {
>   if (!Number.isSafeInteger(limit) || limit < 1) {
>     throw new RangeError("limit 必须是正整数");
>   }
>   if (failure !== "stop" && failure !== "collect") {
>     throw new TypeError('failure 必须是 "stop" 或 "collect"');
>   }
>   if (tasks == null || typeof tasks[Symbol.iterator] !== "function") {
>     throw new TypeError("tasks 必须是同步 iterable");
>   }
>
>   const iterator = tasks[Symbol.iterator]();
>   if (iterator == null || typeof iterator.next !== "function") {
>     throw new TypeError("tasks 必须产生 iterator");
>   }
>
>   const results = [];
>   const active = new Set();
>   let nextIndex = 0;
>   let activeCount = 0;
>   let peakActive = 0;
>   let exhausted = false;
>   let pulling = false;
>   let returnAfterNext = false;
>   let iteratorReturnAttempted = false;
>   let stopped = false;
>   let stopReason;
>   let wakeStop;
>   const stopSignal = new Promise(resolve => {
>     wakeStop = resolve;
>   });
>
>   function attemptIteratorReturn() {
>     if (iteratorReturnAttempted || exhausted) return;
>     iteratorReturnAttempted = true;
>     const returnMethod = iterator.return;
>     if (returnMethod == null) return;
>     if (typeof returnMethod !== "function") {
>       throw new TypeError("iterator.return 必须是函数");
>     }
>     const result = returnMethod.call(iterator);
>     if (result === null ||
>         (typeof result !== "object" && typeof result !== "function")) {
>       throw new TypeError("iterator.return 必须返回对象");
>     }
>   }
>
>   function attemptIteratorReturnSafely() {
>     try {
>       attemptIteratorReturn();
>     } catch {
>       // 清理错误不覆盖原先确定的失败或 abort reason。
>     }
>   }
>
>   function stop(reason) {
>     if (!stopped) {
>       stopped = true;
>       stopReason = reason;
>     }
>     if (pulling) returnAfterNext = true;
>     else attemptIteratorReturnSafely();
>     wakeStop();
>   }
>
>   const onAbort = () => stop(signal.reason);
>   if (signal) {
>     if (signal.aborted) onAbort();
>     else signal.addEventListener("abort", onAbort, { once: true });
>   }
>
>   async function runTask(task, index) {
>     activeCount++;
>     peakActive = Math.max(peakActive, activeCount);
>     try {
>       const value = await task({ signal, index });
>       results[index] = failure === "collect"
>         ? { status: "fulfilled", value }
>         : value;
>     } catch (reason) {
>       if (failure === "collect") {
>         results[index] = { status: "rejected", reason };
>       } else {
>         stop(reason);
>       }
>     } finally {
>       activeCount--;
>     }
>   }
>
>   try {
>     while (!stopped && !exhausted) {
>       while (!stopped && !exhausted && active.size < limit) {
>         if (signal?.aborted) {
>           stop(signal.reason);
>           break;
>         }
>
>         pulling = true;
>         let step;
>         try {
>           step = iterator.next();
>         } finally {
>           pulling = false;
>         }
>
>         if (step === null ||
>             (typeof step !== "object" && typeof step !== "function")) {
>           throw new TypeError("iterator.next 必须返回对象");
>         }
>         if (step.done) {
>           exhausted = true;
>           returnAfterNext = false;
>           break;
>         }
>         if (returnAfterNext) {
>           returnAfterNext = false;
>           attemptIteratorReturnSafely();
>         }
>         if (stopped || signal?.aborted) {
>           if (!stopped) stop(signal.reason);
>           break;
>         }
>
>         const task = step.value;
>         if (stopped || signal?.aborted) {
>           if (!stopped) stop(signal.reason);
>           break;
>         }
>         if (typeof task !== "function") {
>           throw new TypeError("第 " + nextIndex + " 项不是任务函数");
>         }
>
>         const index = nextIndex++;
>         let tracked;
>         tracked = runTask(task, index).finally(() => active.delete(tracked));
>         active.add(tracked);
>       }
>
>       if (!stopped && active.size > 0) {
>         await Promise.race([...active, stopSignal]);
>       }
>     }
>   } catch (error) {
>     stop(error);
>   }
>
>   if (stopped && !exhausted) attemptIteratorReturnSafely();
>   await Promise.all(active);
>   if (signal) signal.removeEventListener("abort", onAbort);
>   if (stopped) throw stopReason;
>   return { results, peakActive };
> }
> ~~~

`runTask` 在每项任务内部捕获抛错和拒绝，所以 `active` 里的 Promise 都不会拒绝，池可以统一等待。`Promise.race([...active, stopSignal])` 只用来在“任一任务结算”和“池已停止”之间唤醒调度器，不取消输掉的 Promise；最后的 `Promise.all(active)` 负责排空。

首个停止原因优先、尝试一次 `return()`、abort 后仍等待活动任务，都是这个教学池的应用层契约。ECMAScript 只规定迭代步骤怎样读取和调用 `return()`，DOM 和 Fetch 只规定哪些活动响应 `AbortSignal`；stop / collect 策略不来自任何标准。

### 小例子：LazyMan 链式任务队列

已经知道要先吃水果、等 10 ms 再吃面包，直接顺序调用，中间写 `await sleep(10)` 即可。下面换一个教学场景：调用者想在同一条表达式里登记三条命令，登记完再执行。LazyMan 因此改用串行队列，保留执行顺序，但每项必须在自己完成时通知队列继续。

下面先定义类，再运行一条链。整条链先在当前同步代码里登记三项函数到 `tasks`，也就是这个实例维护的队列。构造器只通过一个宿主计时器安排稍后启动。`"Ada"` 是实例名，日志展示的是任务的顺序。

~~~javascript
class LazyMan {
  constructor(name) {
    this.name = name;
    this.tasks = [];
    setTimeout(() => this.next(), 0);
  }

  eat(food) {
    this.tasks.push(() => {
      console.log("eat " + food);
      this.next();
    });
    return this;
  }

  sleep(ms) {
    this.tasks.push(() => {
      setTimeout(() => {
        console.log("wake up after " + ms + "ms");
        this.next();
      }, ms);
    });
    return this;
  }

  next() {
    const task = this.tasks.shift();
    if (task) task();
  }
}

new LazyMan("Ada").eat("fruit").sleep(10).eat("bread");
~~~

三处设计各管一件事：

- **构造函数延后第一项。** 如果构造时直接调用 `next()`，`tasks` 还是空的，后面的 `.eat()`、`.sleep()` 都还没执行。改用 `setTimeout` 安排回调，JavaScript 不会在同步代码执行到一半时切去运行它，于是整条链先登记完。
- **登记方法只入队并返回 `this`。** closure (闭包) 记住入队时的 `food` 或 `ms`；箭头函数没有自己的 `this`，回调里的 `this` 仍是这个实例，见[函数里的变量和 this 从哪来？](#24.%20%E5%87%BD%E6%95%B0%E9%87%8C%E7%9A%84%E5%8F%98%E9%87%8F%E5%92%8C%20this%20%E4%BB%8E%E5%93%AA%E6%9D%A5%EF%BC%9F)。
- **`next()` 是类自己的普通方法**，不是任何宿主或 Promise 接口。第一次由构造函数的计时器回调调用，之后由每项任务在自己的工作完成时调用一次：`eat` 打印后立刻推进；`sleep` 轮到自己时才安排计时器并返回，等回调打印醒来消息后再推进。

![构造函数先安排 setTimeout 箭头回调 this.next()，链式方法随后同步登记三项。初始 next 取出 eat fruit；已登记的 sleep 闭包设置 10 ms 定时器后返回；等待回调再推进至 eat bread，最终 next 发现队列为空并返回](../../frontend/javascript/resources/lazyman-queue-timing.svg)

> [!example] Ada 的三条命令
> `sleep` 任务入队时并不等待；轮到它时才启动 10 ms 计时器，回调运行后队列才推进到面包任务。输出：
>
> ~~~text
> eat fruit
> wake up after 10ms
> eat bread
> ~~~
>
> 10 ms 是传给计时器的延迟参数，醒来日志只是复述它，不是实测时间。本例只依赖一个先后关系：等待回调运行后，队列才推进。

外部代码保存实例后再追加任务，结果取决于队列是否还在推进。在 `sleep` 等待期间调用 `.eat("cake")`，新闭包排在 `eat bread` 之后执行。链以 `.sleep(10)` 结尾时，等待闭包出队后 `tasks.length` 暂时为 0，但回调还没运行，此时追加的任务仍会在回调推进后执行。只有最后一项完成、`next()` 看到空队列返回之后，再追加的任务才不会自动运行：登记方法只入队，不会安排新的启动回调。

这个队列靠一条约定运转：调用者只登记任务，每个出队任务在完成时恰好调用一次 `next()`。由此可以列出它的失效方式：

- 漏调 `next()`，队列停住；
- 提前或重复调用，后续任务在当前工作完成前启动；调用者直接调用 `next()` 也会跳过尚未结束的等待；
- 任务抛错没有恢复策略；
- 等待中的计时器没有保存 ID，无法取消；
- 连续的同步任务经 `next()` 层层递归推进，任务很多时可能耗尽调用栈。

所以它只演示链式登记、闭包保存参数和显式推进。任务需要返回值、组合或把失败交给调用者时，应改用 Promise 链或 `async` 函数。

### 停下来之后：失败交给谁处理？

这次池可以预先登记五个页码。紧接着的[迭代器与生成器支线](#29.%20%E8%BF%AD%E4%BB%A3%E5%99%A8%E5%92%8C%E7%94%9F%E6%88%90%E5%99%A8%E6%80%8E%E6%A0%B7%E6%8C%89%E9%9C%80%E4%BA%A7%E5%87%BA%E5%80%BC%EF%BC%8C%E6%8F%90%E5%89%8D%E9%80%80%E5%87%BA%E6%97%B6%E6%80%8E%E6%A0%B7%E6%B8%85%E7%90%86%EF%BC%9F)沿用报表 42，改用必须等上一页才知道下一页地址的接口，追踪早停时该关闭谁。主线随后回到页面：任务仍可能履行或拒绝，取消与其他失败分别[由哪一层接手](#30.%20%E4%B8%80%E6%AC%A1%E5%A4%B1%E8%B4%A5%E8%AF%A5%E7%94%B1%E5%93%AA%E4%B8%80%E5%B1%82%E5%A4%84%E7%90%86%EF%BC%9F)？

> [!info]- 来源
> - **“三种停”与“AbortSignal 怎样传到工作里”：协作式取消、`reason`、`abort` 事件、`AbortSignal.timeout()`。** [WHATWG DOM §3 Aborting ongoing activities](https://dom.spec.whatwg.org/#aborting-ongoing-activities)，Living Standard 更新时间 2026-11-11。Promise 本身没有内建中止；API 可以选择接受、响应或忽略 `AbortSignal`。
> - **Fetch 中止的时点与响应体。** [WHATWG Fetch §5.5 Abort a fetch](https://fetch.spec.whatwg.org/#abort-fetch)、[§2.2.3 Statuses、§5.3 Body mixin](https://fetch.spec.whatwg.org/)，Living Standard 更新时间 2026-10-19。Fetch 可响应 signal 中止请求和正文处理，不能撤销远端已发生的副作用；`ok` 对应 200–299，HTTP 非成功状态仍产生 Response。
> - **“用计时器等待”与“取消计时器”：计时器调度与不精确延迟。** [WHATWG HTML §8.7 Timers](https://html.spec.whatwg.org/multipage/timers-and-user-prompts.html#timers)、[§8.1.7 Event loops](https://html.spec.whatwg.org/multipage/webappapis.html#event-loops)，Living Standard 更新时间 2026-11-11。Node.js 计时器返回 `Timeout` 对象，不保证精确时刻和回调顺序，小于 1 ms 的延迟按 1 ms 处理：[Node.js v26.13.0 Timers](https://nodejs.org/download/release/v26.13.0/docs/api/timers.html)。
> - **“超时包装只停止等待”：`Promise.race` 与 `finally`。** [ECMAScript 2027 草案（2026-11-08）§27.5 `Promise.race`](https://tc39.es/ecma262/#sec-promise.race)、[`Promise.prototype.finally`](https://tc39.es/ecma262/#sec-promise.prototype.finally)，核对日期 2026-11-12。显式 this 参数在编译时擦除：[TypeScript Handbook：Declaring this in a Function](https://www.typescriptlang.org/docs/handbook/2/functions.html#declaring-this-in-a-function)。
> - **超时包装的接收者、返回类型与活动时间。** [ECMAScript 2026 `Reflect.apply`](https://tc39.es/ecma262/2026/multipage/reflection.html#sec-reflect.apply)、[TypeScript `Awaited`](https://www.typescriptlang.org/docs/handbook/utility-types.html#awaitedtype)、[MDN `AbortSignal.timeout()`](https://developer.mozilla.org/en-US/docs/Web/API/AbortSignal/timeout_static)。
> - **“有界并发池”与“教学实现”：同步迭代步骤与关闭。** [ECMAScript 2027 草案 §7.4.4、§7.4.10–7.4.11、§27.8.1.3](https://tc39.es/ecma262/#sec-iteratorclose)，核对日期 2026-11-12。`GetIterator`、`IteratorStepValue`、`IteratorClose` 和生成器 `return()` 支持同步输入与关闭语义；一次生成器 `return()` 可以返回 `done: false`，所以池的单次尝试不保证生成器清理完毕。
> - **LazyMan 中的闭包与箭头函数 this。** [ECMAScript 2027 草案 §10.2 ECMAScript Function Objects、§15.3 Arrow Function Definitions](https://tc39.es/ecma262/)，核对日期 2026-11-12。
> - **运行核对。** 原稿在 Node.js v26.13.0 / V8 14.6.202.34-node.40 实测 `stop` / `collect`、abort、iterator `return()` 与本地 loopback 响应体场景。本次在 Node.js v26.13.1 重跑 `runBounded` 的三项合成输入（stop 约 30 ms 以 `B failed` 拒绝；collect 履行 A、错误、C，`peakActive = 2`；5 ms abort 后等忽略信号的任务到约 30 ms 才拒绝；生成器输入在 stop 与 abort 时都进入 `finally`）以及 `timeLimit` 的 150 ms / 50 ms / 同步 80 ms 三例，结果与正文一致。图表中的 10/20/30 ms 是合成延迟。
## 29. 迭代器和生成器怎样按需产出值，提前退出时怎样清理？

报表页先从 [`loadReport`](#%E4%B8%89%E9%A1%B9%E8%AF%B7%E6%B1%82%E4%B8%80%E8%B5%B7%E7%AD%89%EF%BC%9AloadReport) 拿到 `canReadRows === true`，再请求报表 42 的明细。上一章的分页接口一开始就知道五个页码；这一支线把接口换成游标分页，要等一页返回后才能知道下一页的地址。页面要边读边追加，找到目标行或用户取消时，就停止继续取行。

### 报表行要按游标逐页读取

行接口每页返回若干行和下一页的 cursor (游标)。如果报表不大、导出又要用完整结果，可以写循环取完各页，合成一个数组。搜索 April 行时，如果它已在第一页，先取完整报表就会白等下一页 `c2`，也会暂存额外的行。页面可以在分页循环里边取边追加到 `ol#reports`，找到 April 就退出。多个消费者复用同一个取数逻辑时，改用异步生成器把游标和页内进度留在生产者手里，消费者自行决定何时停。

这里有两层“按需”。Fetch 和 `response.json()` 先取得并解析**一整页**；异步生成器再把这一页的行逐个交给消费者。消费循环追加完当前行才要下一项，当前页交付完毕生成器才请求下一页。所以它是按行、按页按需，不是逐字节读取响应体。因为下一页 URL 依赖上一页的游标，页与页只能顺序请求；如果接口事先给出独立页码，才可以改用[有界并发池](#%E6%9C%89%E7%95%8C%E5%B9%B6%E5%8F%91%E6%B1%A0%EF%BC%9A%E4%BA%94%E9%A1%B5%E6%98%8E%E7%BB%86%EF%BC%8C%E5%90%8C%E6%97%B6%E6%9C%80%E5%A4%9A%E4%B8%A4%E9%A1%B5)。

提前停下时有两个对象要区分。消费循环可以请求迭代器关闭，网络读取要由 Fetch 收到的中止信号停止。先看循环怎样向迭代器取一个值，再看提前结束时它发出的关闭请求。

### 迭代协议：iterable 给出 iterator，iterator 逐项交出

集合章中的数组展开和并发池中的 `iterator.next()` 都依靠同一对接口。iterable (可迭代对象)提供取得 iterator (迭代器)的方法。迭代器记住读到哪里，每次 `next()` 再交付一项。这里的 `next()` 交出数据和结束标记，与上一章 LazyMan 自己写的队列推进方法用途不同。

- 同步可迭代对象通过 `Symbol.iterator` 方法给出同步迭代器，它的 `next()` 当场返回结果对象 `{ value, done }`；
- 异步可迭代对象通过 `Symbol.asyncIterator` 给出异步迭代器，它的 `next()` 返回 Promise，履行值才是结果对象。

消费者把 `done` 当布尔值判断：为真表示结束，为假则消费 `value` 再要下一项。缺少 `done` 等同于假；表示结束的结果可以省略 `value`。

~~~javascript
const values = [10, 20];
const iterator = values[Symbol.iterator]();

iterator.next(); // { value: 10, done: false }
iterator.next(); // { value: 20, done: false }
iterator.next(); // { value: undefined, done: true }
~~~

下图对应上面第三次 `iterator.next()`。前两次 `done` 为假，循环各得到一个数；第三次为真，消费到此结束。

~~~mermaid
flowchart TD
  A["同步 iterable<br/>Symbol.iterator()"] --> B["iterator.next() 返回 result"]
  B --> C{"Boolean(result.done)"}
  C -- "false" --> D["消费 result.value"]
  D --> B
  C -- "true" --> E["结束"]
~~~

数组、字符串、`Map`、`Set`、类型化数组和 `arguments` 对象都可迭代；普通对象只有 `length` 或数字键，不会因此可迭代。DOM 的 `NodeList` 也可迭代，但它是宿主接口，实时变化还是静态快照由具体接口决定，见[怎样查询和修改 DOM，才拿到并改到预期的节点？](#3.%20%E6%80%8E%E6%A0%B7%E6%9F%A5%E8%AF%A2%E5%92%8C%E4%BF%AE%E6%94%B9%20DOM%EF%BC%8C%E6%89%8D%E6%8B%BF%E5%88%B0%E5%B9%B6%E6%94%B9%E5%88%B0%E9%A2%84%E6%9C%9F%E7%9A%84%E8%8A%82%E7%82%B9%EF%BC%9F)。

协议不保证能重复遍历：可迭代对象每次可以给出新迭代器，也可以总返回自身。下面的 `range` 和数组一样每次给出新迭代器；生成器对象（下一节）的迭代器就是它自己，只能遍历一次：

~~~javascript
const range = {
  start: 1,
  end: 3,
  [Symbol.iterator]() {
    let current = this.start;
    const end = this.end;
    return {
      next() {
        if (current <= end) return { value: current++, done: false };
        return { value: undefined, done: true };
      }
    };
  }
};

[...range]; // [1, 2, 3]
[...range]; // [1, 2, 3]，每次创建新的迭代器

const oneShot = (function* values() { yield 1; })();
oneShot[Symbol.iterator]() === oneShot; // true
[...oneShot]; // [1]
[...oneShot]; // []
~~~

展开语法、`for...of`、数组解构等消费者各自按规则使用这个协议。协议只规定“怎样取得下一项”，不保证生产者内部没有预取、缓存或副作用。

### 生成器把进度保存在暂停的函数体里

像 `range` 这样只要记一个 `current`，手写 `next()` 就够了。如果每项输出后还要接收不同的输入，手写实现还得记住该走哪一个分支。生成器照样通过 `next()` 逐项交付，改由暂停的函数体保存当前位置和局部变量。得到的是一次性迭代器，需要重读时就创建新的实例。

`function*` 声明 generator function (生成器函数)。调用它拿到生成器对象，第一次 `next()` 才运行函数体。用下面的对话区分 `yield` 的两个方向：第一次到 `yield` 把问题向外交出，下一次 `next("Ada")` 才把回答送回来，赋给 `name`。第一次 `next(value)` 是启动，尚无暂停点可以接收实参。

~~~javascript
function* conversation() {
  const name = yield "你叫什么名字？";
  const hobby = yield "你好，" + name + "！你喜欢做什么？";
  return name + "喜欢" + hobby;
}

const chat = conversation();
chat.next("这个参数无人接收"); // { value: "你叫什么名字？", done: false }
chat.next("Ada");              // { value: "你好，Ada！你喜欢做什么？", done: false }
chat.next("编程");             // { value: "Ada喜欢编程", done: true }
~~~

`return` 的值放在最后结果的 `value` 里，但 `done: true` 表示序列已结束，它不算一项产出，`for...of` 和展开语法都会忽略它。

再用一条日志区分参数初始化和函数体启动。调用生成器时默认参数已经求值，第一次 `next()` 前函数体还没进入 `try`。此时直接 `return()`，也就不会走进尚未建立的清理路径。

~~~javascript
const events = [];
function* sample(label = (events.push("参数初始化"), "报表")) {
  events.push("函数体开始：" + label);
  try {
    yield "第一行";
  } finally {
    events.push("清理");
  }
}

const rows = sample();
events; // ["参数初始化"]
rows.return("未启动"); // { value: "未启动", done: true }
events; // ["参数初始化"]；函数体没进入过 try/finally
~~~

### yield* 委托与无限序列

只想把子序列里的值再产出一遍，写 `for...of` 再逐项 `yield` 即可。若还要把消费者传入的值传给子迭代器，或取得子生成器的返回值，就得另外实现转发。`yield*` 把一段迭代委托给另一个可迭代对象。委托期间，外部的 `next()` 转交给子迭代器的 `next()`。`throw()` 和 `return()` 能否转交，取决于子迭代器有没有实现这两个可选方法。子迭代器自然结束时，它最后结果里的 `value` 成为 `yield*` 表达式的值，外层从这里继续：

~~~javascript
function* flatten(items) {
  for (const item of items) {
    if (Array.isArray(item)) yield* flatten(item);
    else yield item;
  }
}

[...flatten([1, [2, [3, 4]], 5])]; // [1, 2, 3, 4, 5]

function* child() {
  yield "item";
  return 42;
}
function* parent() {
  return yield* child();
}
const delegated = parent();
delegated.next(); // { value: "item", done: false }
delegated.next(); // { value: 42, done: true }
~~~

上例的 `42` 是子迭代器自然结束时的返回值。若外层还在等待子迭代器交出下一项，消费者却先调用了 `return()` 或 `throw()`，外层要先把请求交给仍在运行这段序列的子迭代器。

- 对外层调用 `return(v)`：子迭代器没有 `return` 方法，外层直接在 `yield*` 处执行这次返回；子 `return()` 给出 `done: false`，外层原样交出这个结果并继续暂停；给出 `done: true`，外层以其 `value` 执行返回，但外层自己的 `finally` 仍可能改写结果。
- 对外层调用 `throw(e)`，而子迭代器没有 `throw` 方法：委托先尝试调用子迭代器的 `return` 关闭它，然后抛出 `TypeError` 表示协议不匹配；关闭过程本身抛错时，传播关闭错误。
- 不涉及委托时，对暂停的生成器调用 `throw(e)`，会在暂停处抛出 `e`，可被生成器内的 `catch` 捕获，或经过 `finally` 后向外传播。

同样的暂停与恢复可以按需产出无限序列。无限生成器不会自己结束，消费者拿够数据后必须主动停止：

~~~javascript
function* fibonacci() {
  let a = 0, b = 1;
  while (true) {
    yield a;
    [a, b] = [b, a + b];
  }
}

const fib = fibonacci();
fib.next().value; // 0
fib.next().value; // 1
fib.next().value; // 1
fib.next().value; // 2
~~~

序号也可以按需生成，不必预先分配大数组。下面的 ID 只在同一个生成器实例内、计数不超过安全整数范围时唯一；不同实例用同一前缀会产生重复 ID：

~~~javascript
function* ids(prefix = "id") {
  let next = 0;
  while (true) yield prefix + "_" + next++;
}

const userIds = ids("user");
userIds.next().value; // "user_0"
userIds.next().value; // "user_1"
~~~

### 提前退出怎样通知迭代器清理

拿到想要的那一项后，循环可以 `break`。此时生产者刚交出一个 `done: false` 的结果，它还停在序列中间。`for...of` 在循环体 `break`、`return` 或抛错时，会调用迭代器可选的 `return()`，让它有机会清理。手写迭代器可以直接实现这个方法，生成器则在暂停处执行一次返回，并进入已建立的 `finally`。

~~~javascript
const source = {
  [Symbol.iterator]() {
    let value = 0;
    return {
      next() {
        return { value: value++, done: false };
      },
      return() {
        console.log("关闭迭代器");
        return { done: true };
      }
    };
  }
};

for (const value of source) {
  if (value === 2) break; // 退出时调用 return()
}
~~~

错误来自哪里，决定会不会关闭：

- 同步迭代器的 `next()` 自己抛错，或原生异步迭代器的 `next()` 返回的 Promise 拒绝：循环直接传播该错误，不调用 `return()`。
- 循环体抛错：循环请求关闭；`return()` 也抛错时，传播的仍是循环体的原错误。
- 正常 `break` 时 `return()` 抛错：传播 `return()` 的错误。

#### 清理路径上不要再 yield

`return()` 请求关闭，生成器却可以在清理途中再次 `yield`。下面先手动关闭一次，看 `return("finished")` 当场拿到什么，再用 `for...of` 的 `break` 看循环会不会继续推进。

~~~javascript
const cleanup = [];
function* withCleanupYield() {
  try {
    yield "row";
  } finally {
    cleanup.push("开始清理");
    yield "cleanup step";
    cleanup.push("完成清理");
  }
}

const manual = withCleanupYield();
manual.next();             // { value: "row", done: false }
manual.return("finished"); // { value: "cleanup step", done: false }
cleanup;                   // ["开始清理"]
manual.next();             // { value: "finished", done: true }
~~~

`return()` 得到 `{ done: false }` 后不会自动继续推进。`for...of` 的 `break` 只调用一次 `return()`，确认返回值是对象就退出，不会因为 `done: false` 再调用 `next()`；`for await...of` 等待这一次异步 `return()` 完成，同样不重复关闭。于是 `yield` 之后的清理代码会一直挂着：

~~~javascript
cleanup.length = 0;
const rowsToStop = withCleanupYield();
for (const row of rowsToStop) break;
cleanup; // ["开始清理"]；循环只调用一次 return()
rowsToStop.next();
cleanup; // ["开始清理", "完成清理"]；必须显式再恢复才完成
~~~

希望一次关闭就完成清理，清理路径上就不要再 `yield`。

> [!warning] 关闭请求不等于强制取消
> `return()` 只执行迭代器自己定义的关闭步骤。`next()` 正在等待网络、文件或流时，迭代器协议无法打断宿主 API。异步生成器的 `next()`、`return()` 和 `throw()` 都返回 Promise，并按调用顺序排队：一个 `next()` 还停在函数体内的 `await` 上时，随后调用的 `return()` 不会插队，要等前一个请求完成才执行关闭路径。这保证生成器代码不会被并发重入，但不会取消它正在等的 Fetch。所以还要同时使用宿主资源自己的取消接口，例如把 `AbortSignal` 交给 Fetch。

### for await...of 怎样取值

逐项读取异步来源时，手写循环要等待 `next()`，检查 `done`，还要在提前结束时关闭迭代器。`for await...of` 接过这几个步骤。先分清两处可能的等待：一处等 `next()` 的结果对象，另一处等 `result.value` 本身。第二处是否发生，要看值来自哪里。

| 来源 | 谁等待 `value` 里的 Promise |
| --- | --- |
| 直接实现 `Symbol.asyncIterator` 的对象 | 循环只等 `next()` 的结果对象，原样交出里面的 `value` |
| 只有 `Symbol.iterator` 的同步来源 | 循环使用的异步包装器等待 `value` |
| `async function*` 创建的异步生成器 | 生成器在 `yield` 时先等待该值 |

下面把同一个会履行成 `"x"` 的 Promise 交给三种来源。纯同步的值仍可以用 `for...of`。

~~~javascript
async function compareForAwaitValues() {
  const promiseValue = Promise.resolve("x");
  const nativeAsyncIterator = {
    [Symbol.asyncIterator]() { return this; },
    next() {
      return Promise.resolve({ value: promiseValue, done: false });
    }
  };
  const observed = [];

  for await (const value of nativeAsyncIterator) {
    observed.push(value === promiseValue); // true：原生异步迭代器的 value 不解包
    break;
  }
  for await (const value of [promiseValue]) observed.push(value); // "x"：同步包装器等待 value
  for await (const value of (async function* () { yield promiseValue; })()) {
    observed.push(value); // "x"：异步生成器等待 yield 的值
  }
  return observed;
}

compareForAwaitValues().then(console.log); // [true, "x", "x"]
~~~

同步包装器还有一条关闭规则：它等待的某个 `value` 拒绝时，会先关闭底层的同步迭代器，再传播拒绝。这与上一节“`next()` 自身出错不关闭”不同；在 Node.js 中用同步生成器验证，确实会进入它的 `finally`。

### 游标分页的异步生成器

报表行接口每次返回一页 `items`（行数组）和 `nextCursor`（没有下一页时为 `null`）。分页生成器先等响应、检查 HTTP 状态、读取 JSON 并校验整页结构，再逐行 `yield`；当前页的行全部被消费后，才用游标请求下一页。Fetch 各步的履行和拒绝条件见 [fetch 履行不等于请求成功](#fetch%20%E5%B1%A5%E8%A1%8C%E4%B8%8D%E7%AD%89%E4%BA%8E%E8%AF%B7%E6%B1%82%E6%88%90%E5%8A%9F)。

下面用一组合成数据走一遍：页 1 按 `sort=recent` 返回主线一的 May 行和 April 行，`items: [r-104, r-103]`，以及 `nextCursor: "c2"`；页 2 返回更早的 `items: [r-102]` 和 `nextCursor: null`。消费者的目标行是 April 行 `r-103`。

读下图时先跟着两次 `next()` 走到 `r-103`。`alt` 的两支从同一个暂停点出发：已经追加目标行就 `break`，继续读才会让生成器获得机会使用 `"c2"`。

~~~mermaid
sequenceDiagram
  participant C as 消费者 for await
  participant G as 生成器 reportRows
  participant A as 行接口
  C->>G: next()
  G->>A: GET rows?sort=recent
  A-->>G: 页 1：items [r-104, r-103]，nextCursor "c2"
  Note over G: validateReportPage：结构错误在此拒绝，早于本页第一次 yield
  G-->>C: yield r-104
  Note over G: 暂停在页内循环，页 1 留在内存
  Note over C: await appendRow(r-104)
  C->>G: next()
  G-->>C: yield r-103（游标仍未更新）
  Note over C: await appendRow(r-103)，r-103 是目标
  alt 到达目标：break
    C->>G: return()
    Note over G: 进入 finally，记录“报表行迭代已关闭”
    G-->>C: 完成（循环等待 return() 结束）
    Note over A: 不请求 c2
  else 若不停止
    C->>G: next()
    Note over G: 本页行已交付完：查重复游标，cursor = "c2"
    G->>A: GET rows?sort=recent&cursor=c2
    A-->>G: 页 2：items [r-102]，nextCursor null
    G-->>C: yield r-102
    C->>G: next()
    Note over G: nextCursor 为 null：return，进入 finally
    G-->>C: done: true
  end
~~~

`break` 关闭的仍是停在 `yield r-103` 处的生成器，所以不会使用 `"c2"`。结构错误会在本页第一行交付前拒绝。重复游标只影响要不要继续取下一页，因此在本页交付完、准备使用游标时才检查。

> [!example]- 分页生成器与逐行消费者的完整实现
> 这段校验检查 `items`、`nextCursor` 和判断目标行所需的 `id`。显示代码若还使用标题等字段，要按它的契约继续校验。`appendRow` 返回“当前行追加完成”的 Promise，写入本次筛选自己的列表。`currentSort`、`selectedRowId`、取消按钮和错误展示函数由页面提供。
>
> ~~~javascript
> function validateReportRow(value) {
>   if (!value || typeof value !== "object" || Array.isArray(value) ||
>       typeof value.id !== "string") {
>     throw new Error("报表行缺少字符串 id");
>   }
>   return value;
> }
>
> function validateReportPage(value) {
>   if (!value || typeof value !== "object" || !Array.isArray(value.items)) {
>     throw new Error("报表分页响应缺少 items 数组");
>   }
>   if (value.nextCursor !== null &&
>       (typeof value.nextCursor !== "string" || value.nextCursor.length === 0)) {
>     throw new Error("nextCursor 必须是非空字符串或 null");
>   }
>   return {
>     items: value.items.map(validateReportRow),
>     nextCursor: value.nextCursor
>   };
> }
>
> async function* reportRows(reportId, sort, signal) {
>   let cursor = null;
>   const seenCursors = new Set();
>
>   try {
>     while (true) {
>       const query = new URLSearchParams({ sort });
>       if (cursor !== null) query.set("cursor", cursor);
>       const response = await fetch(
>         "/api/reports/" + encodeURIComponent(reportId) + "/rows?" + query,
>         { signal }
>       );
>       if (!response.ok) throw new Error("HTTP " + response.status);
>
>       const page = validateReportPage(await response.json());
>       for (const row of page.items) yield row;
>
>       if (page.nextCursor === null) return;
>       if (seenCursors.has(page.nextCursor)) {
>         throw new Error("报表接口重复返回分页游标");
>       }
>       seenCursors.add(page.nextCursor);
>       cursor = page.nextCursor;
>     }
>   } finally {
>     console.log("报表行迭代已关闭");
>   }
> }
>
> async function appendReportRows(reportId, sort, stopAfterId, signal, appendRow) {
>   try {
>     if (signal.aborted) throw signal.reason;
>     for await (const row of reportRows(reportId, sort, signal)) {
>       if (signal.aborted) throw signal.reason;
>       await appendRow(row);
>       if (signal.aborted) throw signal.reason;
>       if (row.id === stopAfterId) break;
>     }
>   } catch (error) {
>     if (signal.aborted && Object.is(error, signal.reason)) return;
>     throw error;
>   }
> }
>
> const controller = new AbortController();
> cancelButton.addEventListener("click", () => controller.abort(), { once: true });
> appendReportRows("42", currentSort, selectedRowId, controller.signal, appendRow)
>   .catch(showReportError);
> ~~~

**内存。** 生成器逐项交付，只需保留当前页的 `items` 和 `seenCursors`。已经追加的内容由页面自己持有。消费者处理完一行才继续拉取，这形成了 backpressure (背压)，也就是消费速度约束了沿这条拉取路径继续产生数据的速度。生产者在后台另行预取时，这条约束就管不到预取。`seenCursors` 的空间与已读的不同游标数成正比。

**取消。** 循环开始前先检查，避免已取消还进入分页。拉取中止靠传给 Fetch 的 signal，`finally` 则记录迭代已结束。若中止发生在 `await appendRow(row)` 期间，已经开始的追加仍可能完成；追加后检查信号，能阻止下一次 `next()`。追加前也查一次，防止刚取到的行继续写入。只有信号已中止且 `Object.is(error, signal.reason)` 时本层才将取消处理为正常返回。

若需要并发处理行，要另行规定顺序、背压和失败策略；本例的 `appendRow` 完成后才拉取下一行。

### 已启动的 Promise 数组不适合用 for await 收集

`for await...of` 也能消费包含 Promise 的同步可迭代对象，比如 Promise 数组。同步包装器按数组顺序逐个等待；这些 Promise 可能在循环开始前就已启动，完成先后与交付顺序不一定相同：

~~~javascript
let resolveFirst;
let resolveSecond;
const first = new Promise(resolve => { resolveFirst = resolve; });
const second = new Promise(resolve => { resolveSecond = resolve; });

async function collectInInputOrder() {
  const values = [];
  for await (const value of [first, second]) values.push(value);
  return values;
}

const collected = collectInInputOrder();
resolveSecond("second"); // 第二项先履行
resolveFirst("first");
collected.then(values => console.log(JSON.stringify(values)));
// ["first","second"]：交付仍按数组顺序
~~~

假设第二项先拒绝，此时循环仍在等第一项，可能还没有给第二项注册处理器。如果第一项一直不结束，第二项的拒绝可能一直无人接住。`Promise.all` 和 `Promise.allSettled` 都会在遍历输入时给各项登记处理器，仍能按位置交回结果，适合汇总这类已经启动的工作。宿主怎样发现未处理拒绝，见[错误处理一章的全局诊断](#%E5%85%A8%E5%B1%80%20error%20%E5%92%8C%20unhandledrejection%20%E5%8F%AA%E6%98%AF%E8%AF%8A%E6%96%AD%E4%BF%A1%E5%8F%B7)。

### 历史：co 用生成器写异步流程

在 async/await 标准化之前，可以用 `then` 串接请求，但多个步骤共享中间结果时，常要在回调之间传值。`co` 让中间值留在生成器函数体中，由额外的 runner (执行器)处理等待：它读到 `yield promise` 后等待，成功时用 `next(value)` 把结果送回生成器，失败时用 `throw(error)` 在暂停处抛出。维护旧代码时仍会见到这层运行库。支持原生 `async function` 的项目可直接用语言里的等待语义。

### appendReportRows 交给页面的契约

页面先等 `loadReport` 校验权限，再决定是否调用 `appendReportRows`。找到目标行、读到最后一页或收到当前信号的取消，都可能让它正常返回，调用方若关心是否取消，可以查看 signal。HTTP 失败、结构错误、重复游标和其他追加错误仍以拒绝交给页面。下一章让[同一个刷新处理器](#%E5%AE%8C%E6%95%B4%E4%BE%8B%E5%AD%90%EF%BC%9A%E5%88%B7%E6%96%B0%E6%8A%A5%E8%A1%A8%E7%9A%84%E9%A1%B5%E9%9D%A2%E5%A4%84%E7%90%86%E5%99%A8)接住这些结果，也决定迟到的行能写进哪个列表。

> [!info]- 来源
> - **迭代协议、生成器、委托、关闭与异步适配（全章）。** [ECMAScript 2026](https://tc39.es/ecma262/2026/)，正式版。§7.4.11、§7.4.14 同步/异步 IteratorClose；§14.7.5.7 `for...of` / `for await...of` 的遍历与关闭；§15.5.5 生成器函数与委托；§27.1.5.4 同步迭代器 Promise 值的异步适配与拒绝时关闭；§27.5、§27.6 生成器状态与异步生成器请求排队。
> - **“已启动的 Promise 数组”中组合器按输入位置收集。** [ECMAScript 2026 §27.2.4](https://tc39.es/ecma262/2026/#sec-properties-of-the-promise-constructor)，§27.2.4.1 `Promise.all`、§27.2.4.2 `Promise.allSettled`。
> - **“游标分页的异步生成器”中的 HTTP 响应、正文读取与取消。** [Fetch Standard：Response](https://fetch.spec.whatwg.org/#response-class)、[Body mixin](https://fetch.spec.whatwg.org/#body-mixin)、[Main fetch](https://fetch.spec.whatwg.org/#main-fetch)、[Abort fetch](https://fetch.spec.whatwg.org/#abort-fetch)，Living Standard（最近更新 2026-10-19），核对日期 2026-11-12。HTTP 非成功状态仍是 Response；取消 Fetch 不撤回服务端已执行的副作用。
> - **取消原因比对。** [DOM Standard `AbortSignal.reason`](https://dom.spec.whatwg.org/#dom-abortsignal-reason)、[ECMAScript 2026 `Object.is`](https://tc39.es/ecma262/2026/multipage/fundamental-objects.html#sec-object.is)。
> - **未处理拒绝的宿主报告。** [WHATWG HTML 8.1.4.7 Unhandled promise rejections](https://html.spec.whatwg.org/multipage/webappapis.html#unhandled-promise-rejections)，Living Standard（最近更新 2026-11-11），核对日期 2026-11-12。Node.js 等宿主有各自的报告机制。
> - **异步控制流的历史用法。** [co v4 文档](https://github.com/tj/co#co-v4)。
> - **运行核对。** 原稿在 Node.js v26.13.0 检查生成器启动/关闭、`yield*` 缺方法分支、异步关闭等待、异步生成器排队、原生异步迭代器与同步包装器的 Promise 值差异、拒绝处理和同步包装器关闭，并用 loopback 服务覆盖两页固定游标、坏结构、重复游标、目标行提前停止、Fetch 等待期中止和正文读取期中止（不代表真实网络时延）。本次在 Node.js v26.13.1 重跑 `conversation`、`sample`、`withCleanupYield`、`rowsWithCleanupYield`、`parent/child`、`yield*` 缺 `throw` 时先调用子 `return` 再抛 `TypeError`、`compareForAwaitValues`、`collectInInputOrder`、同步包装器拒绝时进入 `finally`、循环体错误优先于 `return()` 错误，结果与正文一致。
## 30. 一次失败该由哪一层处理？

本章讲一个失败从产生到被处理要经过哪些层，每层该恢复、继续传播还是只记录。读者手上有三份契约：[`loadReport`](#%E4%B8%89%E9%A1%B9%E8%AF%B7%E6%B1%82%E4%B8%80%E8%B5%B7%E7%AD%89%EF%BC%9AloadReport) 要么交出三份已校验数据、要么拒绝；[`AbortSignal`](#28.%20%E5%8F%96%E6%B6%88%E3%80%81%E8%B6%85%E6%97%B6%E5%92%8C%E5%B9%B6%E5%8F%91%E4%B8%8A%E9%99%90%E5%90%84%E8%87%AA%E5%81%9C%E5%BE%97%E4%BD%8F%E4%BB%80%E4%B9%88%EF%BC%9F) 只请求协作式取消；[`appendReportRows`](#appendReportRows%20%E4%BA%A4%E7%BB%99%E9%A1%B5%E9%9D%A2%E7%9A%84%E5%A5%91%E7%BA%A6) 在当前 signal 取消时正常返回，其他错误时拒绝。本章沿用主线一的报表页，最后把它们装进一个刷新报表的页面处理器。

### 每个失败先回答三个问题

用报表返回 `404` 来看三次判断。请求层知道是取报表失败，页面层知道用户正在看哪次刷新，以及是否还应显示已经加载的摘要。最终哪一层能给出可用结果，就由它选择恢复；仍需上层做决定时，当前层把失败传出去。

在报表页里，服务层的 `loadReport` 知道哪个接口、哪一步失败，但不知道该显示什么；页面处理器知道当前排序、中止信号和界面状态，最适合决定显示什么提示、保留哪些旧数据、要不要重试。两种做法会弄错层次：

- 低层记一条日志就正常返回，上层会以为操作成功；
- 页面显示了错误提示，却在处理器里又抛出同一个值；按钮监听器若没有观察处理器返回的 Promise，宿主仍可能报告未处理拒绝。

页面之外还有两个入口，但职责不同。React 的 error boundary (错误边界) 处理组件树渲染时的失败；浏览器的全局错误事件只给出诊断信号。下文先看失败从哪里来，再看语言怎样传递它，最后看各层入口。

### 报表链路上的失败点

先找到拒绝从哪一次调用出来，再决定用哪个 `await` 接住它。

| 出错处 | 下面的调用方看到什么 | 这一层能提供的上下文 |
| --- | --- | --- |
| 请求、HTTP 状态、正文解析、字段校验 | `await loadReport(...)` 抛出拒绝原因 | 失败的请求或数据步骤 |
| 分页生成器 | `await appendReportRows(...)` 抛出拒绝原因 | 本页响应出错，或下一页游标不可用 |
| 准备节点或追加到 DOM | `appendRow` 拒绝，经 `appendReportRows` 传出 | 当前准备或写入的是哪一行 |

请求层知道响应出错的环节，页面还要把错误归到具体的一轮刷新。尤其是 `loadReport` 已因一项错误拒绝时，其余请求可能仍在运行。下文由页面处理器选择中止同组请求。HTTP 状态与请求拒绝各从哪里产生，见[Fetch 的四个交付步骤](#fetch%20%E5%B1%A5%E8%A1%8C%E4%B8%8D%E7%AD%89%E4%BA%8E%E8%AF%B7%E6%B1%82%E6%88%90%E5%8A%9F)。

### try 语句覆盖哪段控制流

`try/catch` 能接住执行 `try` 块时同步抛出的值，也能接住块内 `await` 的拒绝，因为该拒绝会在恢复执行时从 `await` 处抛出。接住后可以恢复并正常返回，也可以继续抛出原值，或附上当前层的上下文再抛。JavaScript 允许抛出任意值，记录器因此要能接收字符串、`null` 和 `Error` 等不同输入。

~~~javascript
try {
  const data = await loadReport("42", currentSort, controller.signal);
  renderReport(data);
} catch (error) {
  showError(toUserMessage(error));
  throw error; // 本层只更新了提示；契约仍要求拒绝时继续传播
} finally {
  setLoading(false);
}
~~~

同一个 `try` 里，直接抛错、安排计时器、调用异步函数，对应三个不同的时点。安排计时器时，`try` 只覆盖注册回调的调用，回调在另一段调用栈上执行。调用 `async` 函数则会得到 Promise，即使它在第一个 `await` 之前抛错，也要等待这个 Promise 或注册拒绝处理器才能接到。

~~~javascript
try {
  setTimeout(() => {
    throw new Error("未来计时器回调中的抛错");
  }, 0);
} catch (error) {
  // 捕获不到计时器回调里的抛错
}
~~~

~~~javascript
try {
  await loadReport("42", currentSort, controller.signal);
} catch (error) {
  // 能捕获 loadReport 返回的 Promise 的拒绝
}
~~~

#### finally 会替换结果

语句级 `finally` 在 `try` 正常结束、抛错或 `return` 时都会运行。只要清理正常走完，之前的返回值或异常就继续交给上层。清理代码自己 `return` 或抛错时，才会换掉刚才的结果。

~~~javascript
async function languageFinally() {
  try {
    return "报表值";
  } finally {
    return "被 finally 替换的值";
  }
}

languageFinally().then(console.log); // 被 finally 替换的值
~~~

如果用的是 [`Promise.prototype.finally()`](#then%20%E9%93%BE%E6%80%8E%E6%A0%B7%E5%86%B3%E5%AE%9A%E4%B8%8B%E4%B8%80%E4%B8%AA%20Promise)，回调返回普通值时仍会交付原结果，清理失败才会替换它。

#### return p 与 return await p

在 `async` 函数里返回一个尚未结算的 Promise，写不写 `await` 决定本层的 `catch` 能不能看到它的拒绝：

~~~javascript
async function returnWithoutAwait(pendingPromise) {
  try {
    return pendingPromise;
  } catch (error) {
    console.log("此 catch 看不到返回 Promise 的拒绝");
    throw error;
  } finally {
    console.log("return Promise 后先运行 finally");
  }
}

async function catchAfterAwait(pendingPromise) {
  try {
    return await pendingPromise;
  } catch (error) {
    console.log("本层捕获：", error.message);
    throw error;
  } finally {
    console.log("await 结束后 finally 才运行");
  }
}

let rejectReport;
const pendingReport = new Promise((_, reject) => { rejectReport = reject; });
const returned = returnWithoutAwait(pendingReport).catch(() => {});
const awaited = catchAfterAwait(pendingReport).catch(() => {});
rejectReport(new Error("HTTP 404"));
await Promise.all([returned, awaited]);
// return Promise 后先运行 finally
// 本层捕获： HTTP 404
// await 结束后 finally 才运行
~~~

`return pendingPromise` 立即离开 `try` 并运行 `finally`，函数返回的 Promise 之后才跟随它的结局；它后来拒绝，也不会回到已经离开的 `catch`。`return await pendingPromise` 在 `await` 处等待，拒绝先进入本层 `catch`，然后才运行 `finally`。需要本层处理或记录时，写 `return await`。

#### 拒绝处理器决定链恢复还是继续拒绝

同一个 `HTTP 404` 经过两层可能得到不同处理。下面的诊断层只记录，继续抛出；页面层能显示提示，因此把这次错误处理成一次履行 `undefined` 的操作。最外层仍为处理器自身意外失败保留一个日志出口。

~~~javascript
function loadReportWithDiagnostic(sort, signal) {
  return loadReport("42", sort, signal)
    .catch(error => {
      logReportError(error, { operation: "load report" });
      throw error; // 这个 catch 返回的新 Promise 仍然拒绝
    });
}

async function refreshAndRecover(sort, signal) {
  try {
    return await loadReportWithDiagnostic(sort, signal);
  } catch (error) {
    setError(toUserMessage(error));
    return undefined; // 页面已恢复，调用方收到履行
  }
}

void refreshAndRecover(currentSort, controller.signal)
  .catch(error => logReportError(error, { operation: "refresh handler" }));
~~~

### 错误值怎样补上下文又不丢根因

本层如果无需解释错误，直接重新抛出原值，就能保留诊断信息。但解码器只抛“金额字段类型不符”时，上层还需要知道失败的是哪个操作。直接换成一条“报表数据无法读取”的错误，又会让调试者失去原错误及其调用栈。ES2022 起，`Error` 构造器的 `cause` 选项可以在加上本层说明的同时保留原值。诊断端可以沿 `cause` 读到原值，应用也可另设稳定的 `code` 供调用方分支。

~~~javascript
class ReportDecodeError extends Error {
  constructor(message, cause) {
    super(message, { cause });
    this.name = "ReportDecodeError";
    this.code = "REPORT_DECODE_FAILED";
  }
}

function decodeReport(raw) {
  try {
    return validateReport(raw);
  } catch (cause) {
    throw new ReportDecodeError("报表数据无法读取", cause);
  }
}
~~~

给用户看的文字另外映射。服务端返回的消息可能含内部细节、用户数据或随实现变化的措辞，不应直接展示。页面的 `toUserMessage` 按已知的错误类型或 `code` 映射到安全文案，遇到未知值——包括 `null`、字符串这类非 `Error` 的抛出值——给出通用兜底消息。

当错误来自另一份库实例或另一个 iframe 时，`instanceof ReportDecodeError` 要匹配的构造器原型可能来自不同的 realm (执行域)，此时用约定的 `code` 或序列化格式更合适。原型比较见[运行时类型检查各回答什么](#%E7%B1%BB%E5%9E%8B%E6%A3%80%E6%9F%A5%E5%90%84%E5%9B%9E%E7%AD%94%E4%BB%80%E4%B9%88)。维护转译到 ES5 等旧目标的代码时，如果内建 `Error` 的继承链无法正常建立，才考虑检查并修复实例原型。

### 记录器自己不能再抛

诊断记录器处在错误路径上，它自己出错会造成两种伤害：替换掉原来的错误，或者制造一条新的未处理拒绝。所以记录器要满足三条：

- 接受任意抛出值，直接把原值交给诊断通道，不先读取 `error.message`：抛出值是 `null` 时，读 `message` 本身就会产生新的 `TypeError`；
- 隔离诊断出口的同步抛错；
- 隔离诊断出口返回的拒绝。

~~~javascript
function logReportError(error, context) {
  try {
    Promise.resolve(diagnostics?.capture?.({ error, context })).catch(() => {});
  } catch {
    // 诊断出口自己的失败不替换原错误，也不再产生未处理拒绝。
  }
}
~~~

`diagnostics` 是应用提供的绑定，`capture` 可以同步或异步上报。代码在调用上报函数之外用 `try`，又给结果 Promise 加拒绝处理器，两个位置分别隔离两种上报失败。若上报失败本身也必须记录，应交给另一个独立出口。

### 全局 error 和 unhandledrejection 只是诊断信号

当错误越过局部处理器，浏览器还有三种可观察的诊断信号，先看错误是由脚本抛出、Promise 拒绝，还是资源加载失败产生的。比如上一章已启动的 Promise 数组中，第二项提前拒绝而循环还在等第一项，就可能被浏览器发现。

- **`window.onerror` 和全局 `error` 事件**观察宿主报告的脚本异常。HTML 的 muted errors (静音错误) 规则会隐藏某些跨源 classic script (经典脚本) 的错误细节，页面只看到通用的 `Script error.`；静音脚本里的 Promise 拒绝还可能根本不被追踪。要拿到这类脚本的错误详情，`<script>` 要加 `crossorigin` 属性启用 CORS 检查，并由服务器允许该来源。两种失败处在不同阶段：CORS 检查失败时脚本根本不加载；静音是脚本已经运行，只是错误细节被隐藏。
- **`unhandledrejection`** 只在宿主准备报告时该拒绝仍无人处理才触发。宿主报告前就补上拒绝处理器，事件不派发；报告之后才补上，页面还会收到 `rejectionhandled`。事件发生时，拒绝产生时的调用栈早已结束。
- **资源加载失败**（图片、脚本等）的 `error` 事件以元素本身为目标，而且不冒泡；要在祖先节点或 `window` 上集中记录，必须注册捕获阶段的监听器，捕获与冒泡见[一次点击怎样传播到处理器？](#4.%20%E4%B8%80%E6%AC%A1%E7%82%B9%E5%87%BB%E6%80%8E%E6%A0%B7%E4%BC%A0%E6%92%AD%E5%88%B0%E5%A4%84%E7%90%86%E5%99%A8%EF%BC%8C%E5%A4%84%E7%90%86%E5%99%A8%E8%AF%A5%E6%80%8E%E6%A0%B7%E6%B3%A8%E5%86%8C%E5%92%8C%E6%B8%85%E7%90%86%EF%BC%9F)。

`window.onerror` 处理器返回 `true` 会抑制该运行时错误的默认报告；下面改用 `addEventListener`，只记录不抑制，同时用捕获阶段接住资源错误：

~~~javascript
window.addEventListener("unhandledrejection", event => {
  logReportError(event.reason, { source: "unhandledrejection" });
  // 只有明确要取消默认报告时才调用 event.preventDefault()
});

window.addEventListener("error", event => {
  if (event.target === window) {
    logReportError(event.error, { source: "window error" });
  } else {
    logReportError(undefined, { source: "resource error", target: event.target });
  }
}, true); // 捕获阶段：同时记录全局脚本错误与资源 error
~~~

可预期的失败应尽早回到掌握上下文的那一层处理；全局监听器只用来发现漏网的错误，不应把本可恢复的请求错误静默吞掉。

### 报表按钮的请求失败归谁处理？

子组件渲染抛错时，React 错误边界能展示局部备用界面。这里的报表请求由按钮监听器发起，它的拒绝会交回监听器启动的异步处理器，因此要在 `onRefreshClick` 中等待并处理。React 各类错误入口与重置规则见[错误发生在哪里，决定了谁能接住它？](#46.%20%E9%94%99%E8%AF%AF%E5%8F%91%E7%94%9F%E5%9C%A8%E5%93%AA%E9%87%8C%EF%BC%8C%E5%86%B3%E5%AE%9A%E4%BA%86%E8%B0%81%E8%83%BD%E6%8E%A5%E4%BD%8F%E5%AE%83%EF%BC%9F)。

### 完整例子：刷新报表的页面处理器

只有一次刷新时，等待结果再写入当前列表即可。若用户先点 recent、又改成 oldest，旧请求的响应或行节点可能在新列表出现后才准备好，直接写共享列表就会把旧行混进当前结果。这里仍由同一个页面处理器管理加载与错误提示，但每次刷新有自己的身份、取消信号和列表：

- **请求序号 `requestId`**：只有最新请求才能提交报表、摘要、权限、错误提示和 loading。它是一种按身份归属的守卫，共同原理见[异步结果按身份归属](#42.%20%E6%9C%8D%E5%8A%A1%E7%AB%AF%E6%95%B0%E6%8D%AE%E6%80%8E%E6%A0%B7%E7%BC%93%E5%AD%98%E3%80%81%E5%88%B7%E6%96%B0%E5%92%8C%E4%B9%90%E8%A7%82%E6%9B%B4%E6%96%B0%EF%BC%8C%E8%BF%9F%E5%88%B0%E7%9A%84%E5%93%8D%E5%BA%94%E5%8F%88%E5%BD%92%E8%B0%81%EF%BC%9F)。
- **每次请求自己的 `AbortController`**：尽力停止支持取消的网络工作。
- **每次筛选一个新的 `ol#reports`**：没能取消、又在之后完成的旧行追加，最多写进已经脱离文档的旧列表。

这份页面在刷新开始时就换上新的空 `ol#reports`，至于报表、摘要和权限，要等三项都校验通过才提交。`prepareReportRow` 只创建 `li`，`appendRow` 把它写到本轮闭包保存的列表，即使旧工作来不及取消，也写不进下一轮的列表。示例的按钮、列表和状态更新函数都由页面预先提供。

~~~javascript
let latestReportRequest = 0;
let activeController = null;

async function onRefreshClick(sort) {
  const requestId = ++latestReportRequest;
  activeController?.abort();

  const controller = new AbortController();
  activeController = controller;
  setLoading(true);

  const rowTarget = document.createElement("ol");
  document.getElementById("reports").replaceWith(rowTarget); // 换下旧列表
  rowTarget.id = "reports";

  const appendRow = async row => {
    const element = await prepareReportRow(row);
    rowTarget.append(element);
  };

  try {
    const { report, summary, permissions } =
      await loadReport("42", sort, controller.signal);
    if (requestId !== latestReportRequest || controller.signal.aborted) return;

    setReport(report);
    setSummary(summary);
    setPermissions(permissions);
    clearError();

    // 权限字段已由服务层校验为布尔值；无权时不发起行请求。
    if (permissions.canReadRows === true) {
      await appendReportRows("42", sort, null, controller.signal, appendRow);
    }
  } catch (error) {
    // 只静默本请求自己的取消原因；其他错误都留下诊断记录。
    if (controller.signal.aborted &&
        Object.is(error, controller.signal.reason)) return;

    if (!controller.signal.aborted) controller.abort();
    logReportError(error, { requestId, sort });
    if (requestId !== latestReportRequest) return;
    setError(toUserMessage(error));
  } finally {
    if (requestId === latestReportRequest) {
      setLoading(false);
      activeController = null;
    }
  }
}

cancelButton.addEventListener("click", () => activeController?.abort());
refreshButton.addEventListener("click", () => {
  void onRefreshClick(sortSelect.value)
    .catch(error => logReportError(error, { source: "refresh handler" }));
});
~~~

序号区分两轮刷新，同一轮的取消则看自己的信号。三项请求即使已给出结果，提交前也会检查 signal。如果请求以同一个中止原因拒绝，页面在 `catch` 中直接返回；分页阶段的中止已由 `appendReportRows` 转成正常完成。其他错误统一记录，当前请求才可以设置提示。按钮上的 `.catch` 观察处理器自身意外抛出的错误。

下面用三种情况检验这段代码。

> [!example] HTTP 404 怎样走到界面提示
> 报表 Fetch 得到 404，摘要和权限 Fetch 也都履行为 `Response`。第一轮 `Promise.all` 履行后，`loadReport` 检查 `response.ok` 并抛错；状态检查先于 `json()`，三份正文都不读，也不提交新的报表、摘要和权限。`catch` 记录原始错误，中止当前控制器，显示错误提示；`finally` 关闭 loading。上一次已提交的报表、摘要和权限仍然保留，但刷新开始时已换上空列表，旧行不会保留。错误处理完成后，`onRefreshClick` 的 Promise 履行 `undefined`。若摘要或权限的 Fetch 先拒绝，第一轮 `Promise.all` 以它的原因拒绝，404 检查不会运行。

第二种情况是两次筛选交错：用户先按 `recent` 发起调用 1，随后改为 `oldest` 发起调用 2。下图画出调用 2 开始后，调用 1 停在不同位置时各自怎样收场：

~~~mermaid
%%{init: {"sequence": {"actorMargin": 70}}}%%
sequenceDiagram
  participant R1 as 调用 1（recent）
  participant R2 as 调用 2（oldest）
  participant P as 页面状态
  participant L1 as 列表 L1
  participant L2 as 列表 L2
  R1->>P: latestReportRequest = 1<br/>activeController = c1，loading 开
  R1->>L1: 用新的 L1 换下旧列表
  Note over R1: 等基础三项<br/>或已提交并在追加行
  R2->>P: latestReportRequest = 2，中止 c1<br/>activeController = c2，loading 开
  R2->>L2: 用新的 L2 换下 L1，L1 脱离文档
  alt 调用 1 还在等基础三项，请求被取消
    Note over R1: 以 c1.signal.reason 拒绝<br/>catch 静默返回
  else 没能停下，迟到成功
    Note over R1: requestId 1 ≠ 2<br/>不提交，直接返回
  else 迟到失败（不是取消原因）
    R1->>P: 只 logReportError，1 ≠ 2：不 setError
  else 调用 1 已在追加行
    R1->>L1: 已开始的行追加完成，只写进脱离文档的 L1
    Note over R1: 追加后复查信号<br/>appendReportRows 正常返回，不再拉取
  end
  Note over R1: finally：1 ≠ 2<br/>不关 loading，不动 activeController
  R2->>P: 2 是最新：提交报表、摘要、权限，清除错误
  R2->>L2: appendReportRows 追加 oldest 的行
  R2->>P: finally：关闭 loading，activeController = null
~~~

四条分支的共同结果是：调用 2 开始之后，调用 1 不再提交任何状态、不覆盖当前提示，也不关闭调用 2 的 loading，只有非取消错误仍被记录。

> [!example] 追加 r-104 时点了取消
> 分页第一页是 `r-104`、`r-103`。用户在 `prepareReportRow(r-104)` 等待时点“取消”，已经开始的追加撤不回来；当前列表仍在页面上，这一行完成后照样出现。`appendReportRows` 随即复查信号、关闭迭代器并正常返回，不再交付内存里的 `r-103`，也不请求下一页。页面的 `await appendReportRows(...)` 正常履行，跳过 `catch`，由 `finally` 关闭 loading。

分工归结为一句：信号只请求停止；已经开始、又不支持取消的工作照样会完成，它对界面的影响由请求序号和每次筛选独立的列表隔离。

### 页面接住失败之后

本章交出的是一套分工：服务层只把失败变成带上下文的拒绝；页面处理器用序号、信号和独立列表决定提交什么、显示什么，并把自己的取消与真正的错误分开；记录器接受任意值且自身不抛；全局事件只做诊断。请求序号背后“异步结果按身份落到对的界面上”的一般原理，以及它在 Effect、Redux 和查询缓存里的对应物，由[服务端状态与乐观更新一章](#42.%20%E6%9C%8D%E5%8A%A1%E7%AB%AF%E6%95%B0%E6%8D%AE%E6%80%8E%E6%A0%B7%E7%BC%93%E5%AD%98%E3%80%81%E5%88%B7%E6%96%B0%E5%92%8C%E4%B9%90%E8%A7%82%E6%9B%B4%E6%96%B0%EF%BC%8C%E8%BF%9F%E5%88%B0%E7%9A%84%E5%93%8D%E5%BA%94%E5%8F%88%E5%BD%92%E8%B0%81%EF%BC%9F)接手；渲染期的失败交给[错误边界一章](#46.%20%E9%94%99%E8%AF%AF%E5%8F%91%E7%94%9F%E5%9C%A8%E5%93%AA%E9%87%8C%EF%BC%8C%E5%86%B3%E5%AE%9A%E4%BA%86%E8%B0%81%E8%83%BD%E6%8E%A5%E4%BD%8F%E5%AE%83%EF%BC%9F)。

页面处理器已经可以调用独立的取数、校验和渲染函数。把这些职责拆进文件后，调用方还要把依赖接起来。下一章从 `import { loadReport }` 出发，看[谁找到文件、连上导出并执行模块](#31.%20import%20%E5%86%99%E4%B8%8B%E5%90%8E%EF%BC%8C%E8%B0%81%E8%B4%9F%E8%B4%A3%E6%89%BE%E5%88%B0%E3%80%81%E9%93%BE%E6%8E%A5%E5%92%8C%E6%89%A7%E8%A1%8C%E6%96%87%E4%BB%B6%EF%BC%9F)。

> [!info]- 来源
> - **“try 语句覆盖哪段控制流”：try/catch/finally 完成值优先级、async/await、`return` 与 `await`、Promise `catch` / `finally` 的结果传递、`Promise.all` 首个拒绝。** [ECMAScript 2026](https://tc39.es/ecma262/2026/)，正式版，§14.15、§15.8、§27.2.4.1、§27.2.5.1、§27.2.5.3。
> - **“报表链路上的失败点”：Fetch 响应、正文与取消。** [Response](https://fetch.spec.whatwg.org/#response-class)、[Body mixin](https://fetch.spec.whatwg.org/#body-mixin)、[Main fetch](https://fetch.spec.whatwg.org/#main-fetch)、[Abort fetch](https://fetch.spec.whatwg.org/#abort-fetch) 与 DOM [AbortSignal](https://dom.spec.whatwg.org/#interface-AbortSignal)，Living Standards，核对日期 2026-11-12（Fetch 最近更新 2026-10-19，DOM 最近更新 2026-11-12）。HTTP 状态响应与网络错误、取消是不同结果；客户端取消不撤销服务端已发生的副作用。
> - **“错误值怎样补上下文又不丢根因”：`cause` 与 `instanceof`。** [ECMAScript 2026](https://tc39.es/ecma262/2026/)，§20.5.1.1（`Error` 的 `cause` 选项）与 §7.3.21（`instanceof` 按右侧构造函数的 `prototype` 身份沿原型链检查）。
> - 分层包装错误时保留原始错误的动机见 [TC39 Error Cause 提案](https://github.com/tc39/proposal-error-cause#motivation)。
> - **“全局 error 和 unhandledrejection 只是诊断信号”。** [HTML runtime script errors](https://html.spec.whatwg.org/multipage/webappapis.html#runtime-script-errors)、[unhandled promise rejections](https://html.spec.whatwg.org/multipage/webappapis.html#unhandled-promise-rejections)、[HostPromiseRejectionTracker](https://html.spec.whatwg.org/multipage/webappapis.html#host-promise-rejection-tracker)，WHATWG HTML Living Standard（最近更新 2026-11-11），核对日期 2026-11-12：后补的拒绝处理器触发 `rejectionhandled`，静音经典脚本可跳过拒绝追踪。资源错误事件在元素上触发且不冒泡：[HTML 4.8.4.3.5 Updating the image data](https://html.spec.whatwg.org/multipage/images.html#updating-the-image-data)、[DOM event dispatch](https://dom.spec.whatwg.org/#concept-event-dispatch)。
> - **“报表按钮的请求失败归谁处理”。** [React Component reference：`componentDidCatch`](https://react.dev/reference/react/Component#componentdidcatch) 与 [Catching rendering errors with an Error Boundary](https://react.dev/reference/react/Component#catching-rendering-errors-with-an-error-boundary)，官方文档 v19.3，核对日期 2026-11-12。
> - **提交前读取中止状态、比较当前中止原因。** [DOM Standard `AbortSignal`](https://dom.spec.whatwg.org/#interface-abortsignal)、[ECMAScript 2026 `Object.is`](https://tc39.es/ecma262/2026/multipage/fundamental-objects.html#sec-object.is)。
> - **运行核对。** 原稿在 Node.js v26.13.0 检查 `return promise` / `return await promise`、Promise `finally` 与拒绝链、任意抛出值、跨 realm Error、`Promise.all` 同组失败、计时器回调抛错与后补拒绝处理器的宿主事件；本次在 Node.js v26.13.1 重跑 `languageFinally`、两种 `return` 写法与 Promise `finally`，结果一致。Node 观测不外推为浏览器保证。
## 31. import 写下后，谁负责找到、链接和执行文件？

把上一章的报表取数函数搬进 `report-api.js` 后，页面用 `import { loadReport } from "./report-api.js"` 接回这条依赖。宿主要先确定在哪取文件、按什么格式加载，JavaScript 的模块规则再把本地名字连到目标的导出。构建器也可能在发布前先改写依赖路径。本章在浏览器里走完取回、链接和求值，再比较 Node.js 的两种模块格式。

模块的顶层有自己的绑定，像函数的词法环境一样管理局部名字。它何时执行，还要看宿主何时拿到这个模块及其依赖。

### 语言、宿主和构建器各管哪一层？

一页只有一个小脚本时，经典 `<script>` 就够了。若把取数、格式化和页面逻辑拆成多个经典脚本，并通过全局名字协作，HTML 得先按正确顺序加载它们，增加一个入口还得重配顺序。ECMAScript module (ECMAScript 模块，ESM)把依赖移到调用方的 `import`，由提供方显式 `export`。用法仍是调用普通函数，代价是宿主要能加载模块，单个导入名对不上也会让图无法链接。ES2015 规定的是依赖和名字，文件地址归宿主解释。

| 层 | 决定什么 | 报表页里的例子 |
| --- | --- | --- |
| ESM 语法 | 导入、导出哪些名字；依赖是静态声明还是运行时请求 | `import { loadReport } from "./report-api.js"` |
| 宿主（浏览器、Node.js） | 文件格式、说明符怎样解析成地址、怎样取回、在什么环境执行 | 浏览器用 URL 和 import map；Node.js 看扩展名和 `package.json` |
| bundler (打包器) | 构建时怎样解析、转换、拆分和优化 | 可能保留 ESM，也可能输出 CommonJS 或普通浏览器脚本 |

同一行 `import` 能否成立，要先问它运行在哪个宿主、经过了哪个构建器。下面按这三层依次展开。

### 浏览器怎样从入口模块走到页面结果？

为了观察模块加载，把页面缩成只显示报表 42 总额的 `output`。这里仍把取数函数命名为 `loadReport`，它只读一个合成接口，检查 `total` 的工作放在入口模块。HTML 加载入口 `report-page.js`，入口依赖 `report-api.js` 和 `report-format.js`。另外，页面里的经典脚本独立调用 `import()` 加载 `lazy-tip.js`。这个调用立即发起，用来演示经典脚本也能使用动态导入。

- 用本地 HTTP 服务器提供页面，假设入口文档是 `http://localhost:8000/index.html`。JavaScript 文件以 `text/javascript` 返回，便于浏览器按模块脚本的 MIME 类型要求加载。
- 服务器让 `/api/reports/42` 返回 JSON `{ "total": 1200 }`。这是本章为演示设定的合成响应。
- 页面加载后，`output` 从“读取中”变成 `1,200`；控制台另外打印一条按需模块的提示。

读下图时先从 `index.html` 走实线，找到入口的两项依赖，再沿下方的三阶段走到页面更新。虚线是经典脚本直接调用 `import()` 的另一条加载路径，点线则是入口开始求值后发出的数据请求。

![报表页模块图：三种地址基准与取回、链接、求值三阶段](../../frontend/javascript/resources/module-graph-browser-loading.svg)

同目录里的取数模块直接用相对路径。若许多不同层级的页面都要访问报表模块，逐个拼 `../` 会把导入写法绑在目录深度上。这里用 import map (导入映射)在文档里为 `@reports/` 指定一次实际目录。相对路径已经清楚，或者构建器会在发布前改写路径时，可以省掉这份浏览器映射。示例也演示从经典脚本动态加载提示模块、在入口等待数据，这两个选择的适用条件见[动态导入和顶层 await](#%E5%8A%A8%E6%80%81%E5%AF%BC%E5%85%A5%E5%92%8C%E9%A1%B6%E5%B1%82%20await%20%E6%94%B9%E5%8F%98%E4%BA%86%E4%BB%80%E4%B9%88%EF%BC%9F)。

`index.html`：

```html
<!doctype html>
<meta charset="utf-8">
<title>报表 42</title>
<p>总额：<output id="total">读取中</output></p>
<script type="importmap">
{
  "imports": {
    "@reports/": "./reports/"
  }
}
</script>
<script type="module" src="./reports/report-page.js"></script>
<script>
  // 经典脚本不能写静态 import，但可以调用 import()。
  import("./lazy-tip.js").then(({ message }) => console.log(message()));
</script>
```

`reports/report-page.js`：

```javascript
import { loadReport } from "./report-api.js";
import formatTotal from "@reports/report-format.js";

const result = await loadReport("42");
if (!result || !Number.isFinite(result.total)) {
  throw new TypeError("报表响应必须包含数值 total");
}
document.querySelector("#total").textContent = formatTotal(result.total);
```

`reports/report-api.js`：

```javascript
export async function loadReport(reportId) {
  // 页面没有跨源 <base>，根相对地址仍指向本站。
  const response = await fetch(`/api/reports/${encodeURIComponent(reportId)}`);
  if (!response.ok) throw new Error(`报表请求失败：${response.status}`);
  return response.json();
}
```

`reports/report-format.js`：

```javascript
export default function formatTotal(total) {
  return new Intl.NumberFormat("zh-CN").format(total);
}
```

`lazy-tip.js`：

```javascript
export function message() {
  return "按需模块已加载";
}
```

浏览器先取回入口，从静态 `import` 发现两个依赖，才能继续取回它们。依赖逐层发现，未缓存的深层模块就可能增加网络往返。跨源模块还必须通过 Cross-Origin Resource Sharing (跨源资源共享，CORS) 检查。文件都准备好以后，链接先确认 `report-api.js` 确实导出 `loadReport`、`report-format.js` 有默认导出。若其中一个名字找不到，这张静态图在链接时就失败；经典脚本上的虚线属于另一张图。

链接只是把名字连起来，不等于变量已经有值。如果导出方的 `let` 或 `const` 还没执行到初始化语句，提前读取仍抛 `ReferenceError`。这条边界和[作用域里的暂时性死区](#24.%20%E5%87%BD%E6%95%B0%E9%87%8C%E7%9A%84%E5%8F%98%E9%87%8F%E5%92%8C%20this%20%E4%BB%8E%E5%93%AA%E6%9D%A5%EF%BC%9F)相同，通常在循环依赖里才会碰到；本例没有循环，依赖总是先求值完毕。

入口检查了 `total` 是有限数值才去格式化。`response.json()` 得到的是运行时数据，变量名和 TypeScript 类型都不会替服务端检查结构；怎样系统地验证外部数据，见[TypeScript 能保证什么，外部数据又该怎样验证？](#34.%20TypeScript%20%E8%83%BD%E4%BF%9D%E8%AF%81%E4%BB%80%E4%B9%88%EF%BC%8C%E5%A4%96%E9%83%A8%E6%95%B0%E6%8D%AE%E5%8F%88%E8%AF%A5%E6%80%8E%E6%A0%B7%E9%AA%8C%E8%AF%81%EF%BC%9F)。

### 三种地址各按什么基准解析？

`@reports/report-format.js` 不以 `/`、`./`、`../` 开头，也不是完整 URL，属于 bare module specifier (裸模块说明符)。浏览器不会像 Node.js 那样去包目录里找它；没有 import map 提供映射，这条导入直接失败。

沿图把几个字符串换成路径。入口 `src` 和内联脚本的 `import()` 相对文档的 base URL (基准 URL)，分别得到 `/reports/report-page.js` 和 `/lazy-tip.js`。`./report-api.js` 则相对发起导入的 `/reports/report-page.js`，得到 `/reports/report-api.js`。import map 的 `./reports/` 相对文档解析，因此 `@reports/report-format.js` 指向 `/reports/report-format.js`。

橙色边的 `fetch("/api/reports/42")` 走数据请求的解析规则。这个窗口的 API base URL 取文档的基准 URL，路径用 `/` 开头，所以本例向 `localhost:8000` 发出请求。文档若用 `<base href>` 把基准改到另一个源，根相对的 Fetch 也会指向那个源并受 CORS 约束。

Node.js 的 `fetch()` 没有文档可作基准，直接传 `"/api/reports/42"` 会因缺少绝对 URL 而失败；要传完整地址，或用 `new URL("/api/reports/42", base)` 拼出来。

### 导入拿到的是绑定还是值？

浏览器例子导入两个函数，执行后能显示总额。若页面导入的却是会改变的筛选月份，就要区分“读到的字符串”和“导入这个名字”。ESM 导入建立到导出变量的 live binding (实时绑定)，更新由导出方完成，导入方再读名字就能取到新值。下面换用月份，只为了让前后两次读取的差异可见。

`month-state.js`：

```javascript
export let selectedMonth = "2026-04";

export function selectNextMonth() {
  selectedMonth = "2026-05";
}
```

`read-month.js`：

```javascript
import { selectedMonth, selectNextMonth } from "./month-state.js";

const before = selectedMonth;
selectNextMonth();
console.log(JSON.stringify([before, selectedMonth])); // ["2026-04","2026-05"]
// selectedMonth = "2026-06"; // TypeError：导入绑定不能由导入方写入
```

`before` 是普通变量，保存了第一次读到的字符串；第二次读 `selectedMonth` 时，读的是导出方的同一个绑定，所以拿到新值。

导出有两种写法。named export (命名导出)要求导入方写对名字，可以用 `as` 换成本地名；default export (默认导出)每个模块最多一个，导入方自己起名。两者可以并存：

```javascript
// report-format.js
export default function formatTotal(total) {
  return new Intl.NumberFormat("zh-CN").format(total);
}
export function formatMonth(month) {
  return month.replace("-", "年") + "月";
}

// use-format.js
import formatTotal, { formatMonth as monthLabel } from "./report-format.js";
console.log(JSON.stringify([monthLabel("2026-05"), formatTotal(1200)]));
// ["2026年05月","1,200"]
```

`export { name } from "./other.js"` 转发的也是绑定，不会复制值。用一个目录入口集中重导出（barrel）不改变加载方式，也不保证产物变小；barrel 的写法、`export *` 同名歧义和它与 tree shaking 的关系，见[构建器怎样把源码变成可部署的文件？](#50.%20%E6%9E%84%E5%BB%BA%E5%99%A8%E6%80%8E%E6%A0%B7%E6%8A%8A%E6%BA%90%E7%A0%81%E5%8F%98%E6%88%90%E5%8F%AF%E9%83%A8%E7%BD%B2%E7%9A%84%E6%96%87%E4%BB%B6%EF%BC%9F)。

### 动态导入和顶层 await 改变了什么？

首屏一定会用到的模块适合静态 `import`，浏览器可以沿入口图加载它。可选图表如果也静态导入，即使没有人打开，浏览器仍要加载并在求值时处理它的依赖。dynamic import (动态导入)`import()` 把加载放进条件分支，调用后仍用同一套模块导出，只是要等待返回的 Promise。第一次打开可能等下载和求值，失败也要由这个入口处理。

```javascript
export async function loadOptionalChart(shouldOpen) {
  if (!shouldOpen) return null;
  const { renderChart } = await import("./optional-chart.js");
  return renderChart();
}
```

同一环境里重复导入同一个已加载的模块，会复用模块记录。前面 `index.html` 的经典脚本一运行就调用了 `import()`；改用这里的条件分支，才把请求推迟到用户打开图表。Node.js 的 CommonJS 和 ESM 也能调用 `import()`。打包时是否生成独立 chunk (代码块)由构建配置决定。

`import()` 让调用方决定何时加载图表。top-level await (顶层 await)则让被导入的模块在求值过程中等待数据。若每个导入方都必须先等同一个 `init()`，可以用 ES2022 起支持的顶层 `await` 把这项等待放进模块本身。比如另一个模块依赖上面的 `report-page.js`，在这张无环图中，它要等报表请求和入口剩余代码运行完，才能执行自己的模块体。无关分支可以继续求值。

### ESM 和 CommonJS 在语言层面差在哪里？

CommonJS（简称 CJS）是 Node.js 早期采用的模块格式，靠包装函数和 `require()` / `module.exports` 实现，不属于 ECMAScript 规范。ESM 的语法在浏览器和 Node.js 中相同，但文件怎样定位、取回仍由宿主决定。

| 关注点 | ESM | CJS（Node.js） |
| --- | --- | --- |
| 导入与导出 | 静态 `import` / `export`；也可调用 `import()` | 运行时调用 `require()`，用 `module.exports` 导出；也可调用 `import()` |
| 静态依赖何时建立 | `import` 声明在模块体运行前即可识别 | `require()` 是普通调用，执行到它才同步加载 |
| 顶层 `this` | `undefined` | 包装函数收到的初始 `exports` 对象 |
| strict mode (严格模式) | 自动启用 | 默认不启用，可写 `"use strict"` |
| 顶层 `await` | 支持 | 不能直接用；可以用 `import()` 加载含顶层 `await` 的 ESM |
| 谁来解析 | 浏览器或 Node.js | Node.js 或构建工具 |

在 CJS 文件里调用 `import()` 是运行时的异步加载，不会让这个文件变成 ESM。

浏览器的 classic script (经典脚本)和 module script (模块脚本)也有不同的语法入口。前面的 `index.html` 可以从经典脚本调用 `import()`，而 `report-page.js` 要写静态 `import` 和顶层 `await`，所以必须按模块加载。

两种脚本何时取回、何时执行（`async`、`defer`、模块脚本默认延迟到解析完成后求值），见[打开一个 URL 后，页面怎样变得可见又可交互？](#1.%20%E6%89%93%E5%BC%80%E4%B8%80%E4%B8%AA%20URL%20%E5%90%8E%EF%BC%8C%E9%A1%B5%E9%9D%A2%E6%80%8E%E6%A0%B7%E5%8F%98%E5%BE%97%E5%8F%AF%E8%A7%81%E5%8F%88%E5%8F%AF%E4%BA%A4%E4%BA%92%EF%BC%9F)；各宿主顶层 `this` 和顶层声明落在哪里的完整对照，见[函数里的变量和 this 从哪来？](#24.%20%E5%87%BD%E6%95%B0%E9%87%8C%E7%9A%84%E5%8F%98%E9%87%8F%E5%92%8C%20this%20%E4%BB%8E%E5%93%AA%E6%9D%A5%EF%BC%9F)。

### Node.js 怎样判定文件格式并解析说明符？

Node.js 同时支持两种格式，先要判定一个文件按哪种执行。有明确扩展名或包声明时，可以直接判定。只有一份未标格式的独立 `.js` 文件时，旧的 CommonJS 默认规则会让其中的静态 `import` 无法解析。现在的语法探测能按模块语法识别这类文件，代价是歧义时要扫描源码。下表按 Node.js 26.13 文档整理，换主版本时要复核。

| 文件标记 | 按什么格式处理 |
| --- | --- |
| `.mjs` | 总是 ESM |
| `.cjs` | 总是 CJS |
| `.js`，最近的 `package.json` 写 `"type": "module"` | ESM |
| `.js`，最近的 `package.json` 写 `"type": "commonjs"` | CJS |
| `.js`，没有任何显式标记 | 语法探测：含有 CJS 包装器里不成立的语法就按 ESM，否则按 CJS |

syntax detection (语法探测)从 Node.js 22.7.0 和 20.19.0 起默认开启，26.13.1 文档仍标为 Release candidate，扫描歧义文件有额外开销。它找的是 CJS 里不能成立的语法：静态 `import` / `export`、`import.meta`、顶层 `await`，以及在顶层用 `const` / `let` 重新声明包装器参数（例如 `const require = 1`）。`import()` 在 CJS 里本来就合法，所以只出现 `import()` 的文件不会被判为 ESM。新项目应在 `package.json` 写明 `"type"`，或直接用 `.mjs` / `.cjs`，不让宿主和构建工具去猜：

```json
{
  "type": "module"
}
```

上表针对当前文件按什么格式解释。定位下一份文件时，则要看当前文件用了哪种加载入口。`require()` 走 CJS 的同步路径，静态 `import` 和 `import()` 走 ESM 路径。两者解析相对路径时都以发起加载的文件为起点，接着按各自规则寻找目标。

- CJS 会自动补扩展名，会查找目录下的 `index.js` 或包入口。
- Node 的 ESM 要求写出完整扩展名，也不会替你补目录的 `index.js`。
- 裸包名按 Node 的包查找规则解析，可能受 `package.json` 的 `exports` 字段限制。浏览器只认 URL 和 import map，不做这种查找。

### CJS 的包装函数怎样决定 exports 和 this？

Node.js 把每个 CJS 文件的内容包进一个函数执行，`exports`、`require`、`module`、`__filename`、`__dirname` 是这个函数的参数，所以在文件里像局部变量一样可用。顶层声明也只是这个函数的局部变量，不会变成全局变量。

`exports` 起初和 `module.exports` 指向同一个对象。往 `exports` 上加属性能公开函数；给 `exports` 本身重新赋值只改了局部变量。要替换整个导出，必须赋给 `module.exports`。

`math.cjs` 与 `read-math.cjs`：

```javascript
// math.cjs
const taxRate = 0.08; // 只在包装函数内可见
exports.totalWithTax = function totalWithTax(net) {
  return net * (1 + taxRate);
};

// read-math.cjs
const math = require("./math.cjs");
console.log(math.totalWithTax(100)); // 108
```

下面把包装函数刚收到的导出对象记作 A，再分别让局部参数 `exports` 指向 B、让 `module.exports` 指向 C。看哪个改动会影响 `require()` 的返回，以及顶层 `this` 仍指向谁。

```javascript
// replace-exports.cjs
const initialExports = this;
exports = { ignored: true };
const shortcutDidNotReplace = module.exports === initialExports;
module.exports = { replaced: true };
console.log(JSON.stringify([
  shortcutDidNotReplace,
  this === initialExports,
  this === module.exports,
])); // [true,true,false]
```

令 A 为初始导出对象，B 为 `{ ignored: true }`，C 为 `{ replaced: true }`，三个引用随时间这样变化：

| 时刻 | 局部 `exports` | `module.exports` | 顶层 `this` |
| --- | --- | --- | --- |
| 包装函数刚开始执行 | A | A | A |
| 执行 `exports = B` 后 | B | A | A |
| 执行 `module.exports = C` 后 | B | C | A |

`require()` 交给调用者的是最终的 `module.exports`，即 C。顶层 `this` 在包装函数开始时就固定为 A，之后哪种赋值都改不了它。

### require 第二次调用返回什么？

`require()` 是普通的同步函数调用，可以放在条件分支或函数里。第一次加载无循环的 CJS 模块时，Node 解析路径、执行包装函数，再交出 `module.exports`。之后命中同一个模块记录时，不重复执行模块体，直接读取缓存记录里当前的 `module.exports`。所以要比较两次拿到的是不是同一个对象，要看两次读取时这个属性分别指向谁。

下面故意在第一次加载后替换导出：

```javascript
// load-once.cjs
console.log("module evaluated");
const april = { month: "April" };
module.exports = april;
april.replace = () => {
  module.exports = { month: "May" };
};

// use-cache.cjs
console.log("before first require");
const first = require("./load-once.cjs");
console.log("after first require");
first.replace();
const second = require("./load-once.cjs");
console.log(JSON.stringify([first === second, first.month, second.month]));
```

运行 `use-cache.cjs`，依次输出 `before first require`、`module evaluated`、`after first require` 和 `[false,"April","May"]`。第二次调用没有再打印 `module evaluated`：变量 `first` 仍引用旧对象，缓存里的模块记录已经指向新对象。如果清掉了缓存，或路径解析到另一个文件，就不会命中这条缓存。

### 实例：Node.js 26 里 CJS 与 ESM 怎样互相导入？

> [!info] 版本范围
> 本节按 Node.js v26.13.1 文档整理，示例在 Node.js v26.13.1 上运行，结果与原稿在 v26.13.0 的实测一致（核对于 2026-11）。跨格式互操作的细节随版本变化；要在多个 Node 主版本或打包器之间表现一致，应显式声明文件格式，并在目标运行时上验证。

旧 CJS 调用方接入 ESM 模块时，可以改用 `import()`。但一个原本同步返回格式化结果的函数若改为等待模块，也会让调用者处理 Promise。当前 Node 支持用 `require()` 读取同步的 ESM 图，保留同步入口，调用方仍得按 ESM 的导出结构取值。一旦模块或它的依赖用了顶层 `await`，仍用 `import()`。

| 方向 | 结果 |
| --- | --- |
| ESM 导入 CJS | `module.exports` 的值作为默认导出，它可以是对象，也可以是数字、函数。Node 还会静态分析 CJS 源码，猜出可能的命名导出；这是启发式的兼容功能，不是 ECMAScript 的保证 |
| CJS 用 `import()` 导入 ESM | 异步加载，得到 Promise；含顶层 `await` 的 ESM 也可以 |
| CJS 用 `require()` 导入 ESM | 默认可以同步加载不含顶层 `await` 的 ESM 依赖图，通常返回模块命名空间对象，默认导出在 `.default`；图里有顶层 `await` 时抛 `ERR_REQUIRE_ASYNC_MODULE`，要改用 `import()`。该功能自 v25.4.0 起不再是实验性 |

**CJS 读取 ESM。** `modern-report.mjs` 没有顶层 `await`，可以同步 `require()`；`async-report.mjs` 有，只能用 `import()`：

```javascript
// modern-report.mjs
export const reportName = "April";
export default function formatTotal(total) {
  return new Intl.NumberFormat("en-US").format(total);
}

// async-report.mjs
await Promise.resolve();
export const ready = "ready";

// legacy-report.cjs
module.exports = { source: "legacy CJS" };

// use-modules.cjs
const modern = require("./modern-report.mjs");
const legacy = require("./legacy-report.cjs");
console.log(JSON.stringify([modern.reportName, modern.default(1200), legacy.source]));
// ["April","1,200","legacy CJS"]

try {
  require("./async-report.mjs");
} catch (error) {
  console.log(error.code); // ERR_REQUIRE_ASYNC_MODULE
}

import("./async-report.mjs").then(({ ready }) => console.log(ready)); // ready
```

ESM 也可以写 `export { value as "module.exports" }`，让 CJS 的 `require()` 直接拿到 `value`，而不是命名空间对象。这时其他命名导出不会并入 `value`。

**ESM 读取 CJS 的默认值。** 默认导入拿到的就是 `module.exports`，不一定是对象：

```javascript
// number.cjs
module.exports = 42;

// use-number.mjs
import value from "./number.cjs";
import legacy from "./legacy-report.cjs";
console.log(typeof value, value); // number 42
console.log(legacy.source);       // legacy CJS
```

**ESM 读取 CJS 的命名导出。** 回到月份例子，两份 ESM 之间读的是同一个绑定。这里的导出方换成 CJS，Node 为推断出来的命名导出取一次 `module.exports` 的属性值。运行 `use-months.cjs`，先把属性从 `April` 改为 `May`，再等待 ESM 导入完成，最后写入 `June`。比较默认导出对象和命名导出各看到什么。

```javascript
// mutable-month.cjs
exports.month = "April";
exports.setMonth = (month) => { exports.month = month; };

// read-month.mjs
import legacy, { month } from "./mutable-month.cjs";
export { month };
export default legacy;

// use-months.cjs
const legacy = require("./mutable-month.cjs");
legacy.setMonth("May");
import("./read-month.mjs").then((namespace) => {
  const importedDefault = namespace.default;
  legacy.setMonth("June");
  console.log(JSON.stringify([importedDefault.month, namespace.month]));
});
```

输出 `["June","May"]`。默认导入引用的是 `module.exports` 对象本身，所以读到后来的 `June`；命名导入 `month` 是初始化时取到的 `May`，此后不再变化。这一点和 ESM 之间的 live binding 不同。

### 模块加载完之后

到这里，`import` 一行背后的三层已经分开：语法声明依赖和绑定；浏览器按 URL 和 import map、Node 按扩展名和包配置找到文件并执行；CJS 另有包装函数、`module.exports` 和 `require` 缓存。构建器怎样在发布前改写这张图，由[构建器怎样把源码变成可部署的文件？](#50.%20%E6%9E%84%E5%BB%BA%E5%99%A8%E6%80%8E%E6%A0%B7%E6%8A%8A%E6%BA%90%E7%A0%81%E5%8F%98%E6%88%90%E5%8F%AF%E9%83%A8%E7%BD%B2%E7%9A%84%E6%96%87%E4%BB%B6%EF%BC%9F)接着讲。

这些模块加载后用到的 API 也必须由目标环境提供。紧接着的支线用 `Object.groupBy` 练习[怎样验证发布产物能在目标运行时执行](#32.%20%E7%94%A8%E4%B8%80%E4%B8%AA%E6%96%B0%20API%20%E4%B9%8B%E5%89%8D%EF%BC%8C%E6%80%8E%E6%A0%B7%E7%A1%AE%E8%AE%A4%E8%BF%90%E8%A1%8C%E6%97%B6%E7%9C%9F%E7%9A%84%E6%94%AF%E6%8C%81%EF%BC%9F)。`require` 缓存还留下了另一个问题：它现在指向 May 对象，持有 `first` 的调用方仍指向 April 对象，两条引用分别断开后对象才有机会被回收。见[对象的可达性和弱引用](#33.%20%E5%AF%B9%E8%B1%A1%E4%BB%80%E4%B9%88%E6%97%B6%E5%80%99%E8%83%BD%E8%A2%AB%E5%9B%9E%E6%94%B6%EF%BC%8C%E5%BC%B1%E5%BC%95%E7%94%A8%E8%83%BD%E5%B8%AE%E4%BB%80%E4%B9%88%E3%80%81%E4%B8%8D%E8%83%BD%E5%B8%AE%E4%BB%80%E4%B9%88%EF%BC%9F)。

> [!info]- 来源
> - **ESM 语法、加载、链接、求值**（“语言、宿主和构建器各管哪一层”“浏览器怎样从入口模块走到页面结果”“导入拿到的是绑定还是值”“动态导入和顶层 await”）：ECMAScript 2026 §16 [Scripts and Modules](https://tc39.es/ecma262/2026/multipage/ecmascript-language-scripts-and-modules.html)，其中 §16.2.1.6 循环模块记录与异步求值，§16.2.1.7 源码模块记录、导出解析与环境初始化；导入绑定间接读取目标绑定、模块顶层 `this` 为 `undefined`：§9.1.1.5 [Module Environment Records](https://tc39.es/ecma262/2026/multipage/executable-code-and-execution-contexts.html#sec-module-environment-records)；ESM 自动严格模式：[Strict Mode Code](https://tc39.es/ecma262/2026/multipage/ecmascript-language-source-code.html#sec-strict-mode-code)。顶层 `await` 自 ES2022 进入标准。
> - **经典脚本与模块脚本**（“ESM 和 CommonJS 在语言层面差在哪里”）：WHATWG HTML Living Standard §4.12.1 [The script element](https://html.spec.whatwg.org/multipage/scripting.html#the-script-element)：两类脚本的语法、取回和执行时机、模块跨源 CORS 要求。核对日期 2026-11-12。
> - **三种地址的解析基准**：WHATWG HTML [Module specifier resolution](https://html.spec.whatwg.org/multipage/webappapis.html#resolve-a-module-specifier)、[Import maps](https://html.spec.whatwg.org/multipage/webappapis.html#import-maps)；Window 环境的 API base URL 取文档当前 base URL：[Window script settings](https://html.spec.whatwg.org/multipage/nav-history-apis.html#script-settings-for-window-objects)；`<base href>` 改变文档 base URL：[Document base URLs](https://html.spec.whatwg.org/multipage/urls-and-fetching.html#document-base-urls)；`Request` 的字符串输入按 API base URL 解析：[Fetch Standard §5.4](https://fetch.spec.whatwg.org/#dom-request)。核对日期 2026-11-12。
> - **Node.js 格式判定与说明符**（“Node.js 怎样判定文件格式并解析说明符”）：Node.js v26.13.1 [Determining module system](https://nodejs.org/docs/v26.13.1/api/packages.html#determining-module-system)（扩展名、最近的 `package.json` `type`、语法探测自 v22.7.0 / v20.19.0 默认开启、Stability 1.2 Release candidate、显式声明建议）；[Import specifiers](https://nodejs.org/docs/v26.13.1/api/esm.html#import-specifiers)（ESM 相对说明符要求扩展名）。
> - **CJS 包装函数、exports 与缓存**（“CJS 的包装函数怎样决定 exports 和 this”“require 第二次调用返回什么”）：Node.js v26.13.1 [The module wrapper](https://nodejs.org/docs/v26.13.1/api/modules.html#the-module-wrapper)、[The exports shortcut](https://nodejs.org/docs/v26.13.1/api/modules.html#exports-shortcut)、[Caching](https://nodejs.org/docs/v26.13.1/api/modules.html#caching)。
> - **CJS↔ESM 互操作**（实例节）：Node.js v26.13.1 [CommonJS namespaces](https://nodejs.org/docs/v26.13.1/api/esm.html#commonjs-namespaces)（默认导出为 `module.exports`、启发式命名导出）；[Loading ECMAScript modules using require()](https://nodejs.org/docs/v26.13.1/api/modules.html#loading-ecmascript-modules-using-require)（同步图限制、`ERR_REQUIRE_ASYNC_MODULE`、`"module.exports"` 导出名、v25.4.0 起非实验性）。本章 CJS 与互操作示例在 Node.js v26.13.1 上重新运行，输出与正文一致。
> - **barrel 与 tree shaking**（一句链接所依据的事实）：Webpack 官方指南 [Tree shaking](https://webpack.js.org/guides/tree-shaking)；详细讨论在构建章。
>
> 来源核对日期：2026-11-12。
## 32. 用一个新 API 之前，怎样确认运行时真的支持？

报表模块拿到行数据后，要按状态分组。开发机上直接用 `Object.groupBy` 能得到正确结果，发布后某个 WebView 却可能在调用处报错。排查这类差异，要分开核对方法的契约、目标运行时的实现、构建产物里的语法和补丁，再运行实际产物验证分组结果。

这次用已经备好的三条行记录，专门验证 `Object.groupBy` 的可用性。网络数据怎样检查字段，留到[外部数据的三步验证](#34.%20TypeScript%20%E8%83%BD%E4%BF%9D%E8%AF%81%E4%BB%80%E4%B9%88%EF%BC%8C%E5%A4%96%E9%83%A8%E6%95%B0%E6%8D%AE%E5%8F%88%E8%AF%A5%E6%80%8E%E6%A0%B7%E9%AA%8C%E8%AF%81%EF%BC%9F)。

### 规范版次能说明运行时支持吗？

不能。ECMAScript 的每一版（edition）规定语言和内建对象的标准行为，但它不是浏览器、Node.js 或 WebView 的发布计划。

`Object.groupBy` 被纳入 ECMAScript 2024。各浏览器却按自己的节奏实现：Chrome 117（2023-09）、Firefox 119（2023-10）和 Safari 17.4（2024-03）的发布说明分别记录了它，三者都**早于** ECMA-262 2024 在 2024-06-26 获批。所以“规范年份”和“运行时从哪个版本起可用”要分开核对，不能从版次推出引擎的最低版本。

| 运行环境 | 怎样核对 | 能得出的结论 |
| --- | --- | --- |
| Chrome | Chrome 117 发布说明列出该方法 | Chrome 117 起已实现；不能据此推断嵌入式 WebView 跟随同版 Chrome，或所有设备都能升级到该版 |
| Firefox | Firefox 119 发布说明 | Firefox 119 起已实现；项目仍要对照自己支持的版本 |
| Safari / WebKit | Safari 17.4 发布说明 | Safari 17.4 起已实现；不能从 Chrome 版本推断 Safari |
| Node.js | 在目标进程运行 `node -p 'process.version + " " + typeof Object.groupBy'` | 原稿实测 Node 20.15.1 返回 `undefined`，22.22.3 与 26.13.0 返回 `function`；这几个点不构成所有发行版的最低支持承诺 |

下表可用于查同一路线上其他方法的规范版次。实际部署仍要对照每个运行时的发布记录或做探测。

| 版次 | 代表 API 与要点 |
| --- | --- |
| ES5 | `Object.keys` |
| ES2015 | `Object.assign`、`Object.is`、`Array.from`、`Array.of`、`Promise.all`、`Promise.race` |
| ES2017 | `Object.values`、`Object.entries` |
| ES2020 | `Promise.allSettled`、`globalThis` |
| ES2021 | `Promise.any` |
| ES2022 | `Array.prototype.at`、`Object.hasOwn` |
| ES2024 | `Object.groupBy`、`Map.groupBy`；`Promise.withResolvers` 一次取得 `promise`、`resolve` 和 `reject` |
| ES2025 | `Set` 集合运算；`RegExp.escape` 转义要拼进正则的字面文本 |

方法的使用细节见[相等规则](#18.%20JavaScript%20%E7%9A%84%E5%80%BC%E6%9C%89%E5%93%AA%E4%BA%9B%E7%B1%BB%E5%9E%8B%EF%BC%8C%E2%80%9C%E7%9B%B8%E7%AD%89%E2%80%9D%E5%8F%88%E6%9C%89%E5%87%A0%E7%A7%8D%EF%BC%9F)、[属性枚举](#19.%20%E8%AF%BB%E5%86%99%E4%B8%80%E4%B8%AA%E5%B1%9E%E6%80%A7%E6%97%B6%EF%BC%8CJavaScript%20%E6%B2%BF%E4%BB%80%E4%B9%88%E8%A7%84%E5%88%99%E6%9F%A5%E6%89%BE%E3%80%81%E8%90%BD%E5%9C%A8%E5%93%AA%E9%87%8C%EF%BC%9F)、[全局入口](#%E5%90%84%E5%AE%BF%E4%B8%BB%E7%9A%84%E2%80%9C%E9%A1%B6%E5%B1%82%E2%80%9D%E4%B8%8D%E5%90%8C)、[Set 运算](#Set%EF%BC%9A%E6%88%90%E5%91%98%E8%AF%AD%E4%B9%89%E4%B8%8E%20ES2025%20%E9%9B%86%E5%90%88%E8%BF%90%E7%AE%97)和 [Promise 组合器](#%E7%BB%84%E5%90%88%E5%99%A8%E5%90%84%E5%9C%A8%E4%BB%80%E4%B9%88%E6%97%B6%E5%80%99%E7%BB%93%E6%9D%9F)。

表里没有 `structuredClone`，因为它是浏览器、Node.js 等宿主提供的 API，不属于任何 ECMAScript 版次，要按宿主自身的版本核对；它复制什么、拒绝什么，见[复制一个对象到底复制了什么？](#23.%20%E5%A4%8D%E5%88%B6%E4%B8%80%E4%B8%AA%E5%AF%B9%E8%B1%A1%E5%88%B0%E5%BA%95%E5%A4%8D%E5%88%B6%E4%BA%86%E4%BB%80%E4%B9%88%EF%BC%9F)。

### 先弄清 Object.groupBy 做什么

按状态分组时，可以用循环建组，再把各行追加进去。若用普通对象作字典，状态名 `"toString"` 可能撞到继承属性，见[无原型字典](#%E6%B2%A1%E6%9C%89%E5%8E%9F%E5%9E%8B%E7%9A%84%E5%AD%97%E5%85%B8%E4%B8%8E%E5%AF%B9%E8%B1%A1%E5%BD%A2%E7%8A%B6)。`Object.groupBy` 负责遍历并建组，调用方只提供分组规则。旧运行时仍可保留手写版本。

取分页例子里的三条记录，按 May、April、March 的顺序分别给出 `open`、`published`、`open`。先预期两个组，`open` 中是 May 和 March，`published` 中是 April。下例还记录回调收到的序号，并在分组后修改 May 的标题，以检查组内放的是哪一份行对象。

```typescript
type ReportRow = {
  id: string;
  month: string;
  status: "open" | "published";
  title: string;
};

const mayRow: ReportRow = { id: "r-104", month: "2026-05", status: "open", title: "May" };
const rows: ReportRow[] = [
  mayRow,
  { id: "r-103", month: "2026-04", status: "published", title: "April" },
  { id: "r-102", month: "2026-03", status: "open", title: "March" },
];

const callbackVisits: Array<[string, number]> = [];
const groups = Object.groupBy(rows, (row, index) => {
  callbackVisits.push([row.id, index]);
  return row.status;
});
mayRow.title = "May corrected";

console.log(JSON.stringify({
  openIds: (groups.open ?? []).map(row => row.id),
  publishedIds: (groups.published ?? []).map(row => row.id),
  callbackVisits,
  hasOpenGroup: Object.hasOwn(groups, "open"),
  sameRowReference: groups.open?.[0] === mayRow,
  titleThroughGroup: groups.open?.[0]?.title,
  nullPrototype: Object.getPrototypeOf(groups) === null,
}, null, 2));
```

输出：

```json
{
  "openIds": ["r-104", "r-102"],
  "publishedIds": ["r-103"],
  "callbackVisits": [["r-104", 0], ["r-103", 1], ["r-102", 2]],
  "hasOpenGroup": true,
  "sameRowReference": true,
  "titleThroughGroup": "May corrected",
  "nullPrototype": true
}
```

从输出读出五条行为：

- **同步逐项调用。** 方法同步遍历可迭代对象，对每一项调用回调，第二个参数是从 0 开始的序号。本例依次访问 `open`、`published`、`open`。
- **组名是属性键。** 回调的返回值被转换成属性键。
- **不复制行对象。** 方法新建了分组对象和各组数组，数组里放的是原始行的引用。改掉 `mayRow.title` 后，从 `groups.open[0]` 读到的也是新值。
- **结果没有原型。** 分组对象不继承 `Object.prototype`，不能调用 `groups.hasOwnProperty(...)`，要用 `Object.hasOwn(groups, "open")`。注意 `Object.hasOwn` 本身来自 ES2022，同样需要核对目标运行时。
- **某组可能不存在。** 若本次没有 `open` 行，就没有对应的键。TypeScript 的 `Partial<Record<K, T[]>>` 表示每个候选组的值应为行数组，但键可以缺省，所以读取时用 `?? []` 提供空数组。`callbackVisits` 的元组类型则限定每次记录的第一项是行 ID，第二项是访问序号。

如果组名本身是对象、需要按对象身份区分，用 `Map.groupBy`：它返回 `Map`，组名不经过属性键转换，用 `map.get(key)` 取组。两种方法都同步遍历，都放原始引用。

#### 异步输入和异步回调

两个方法都是同步的，遇到异步来源要先处理：

- 上游给的是 `Promise<ReportRow[]>` 时，先 `await` 得到数组，再分组。直接把 Promise 传进去会抛 `TypeError`，因为 Promise 不可迭代。
- 只支持异步迭代的来源（例如异步生成器）没有同步迭代接口，同样抛 `TypeError`。应先用 `for await...of` 收集，或边取边分组；异步迭代见[迭代器和生成器怎样按需产出值，提前退出时怎样清理？](#29.%20%E8%BF%AD%E4%BB%A3%E5%99%A8%E5%92%8C%E7%94%9F%E6%88%90%E5%99%A8%E6%80%8E%E6%A0%B7%E6%8C%89%E9%9C%80%E4%BA%A7%E5%87%BA%E5%80%BC%EF%BC%8C%E6%8F%90%E5%89%8D%E9%80%80%E5%87%BA%E6%97%B6%E6%80%8E%E6%A0%B7%E6%B8%85%E7%90%86%EF%BC%9F)。
- 如果把回调写成 `async row => row.status`，TypeScript 会拦下这个返回 Promise 的回调。在纯 JavaScript 里运行同样的写法，`Object.groupBy` 会照常转属性键。这里的普通 Promise 都转成 `"[object Promise]"`，本来属于两组的三行就进了同一组。

### 转译、polyfill 和运行时探测各补什么？

知道目标运行时可能缺少 `Object.groupBy` 后，要分清三种手段各补哪一块：

| 手段 | 补什么 | 补不了什么 |
| --- | --- | --- |
| transpiler (转译器) | 旧引擎读不懂的**语法**，例如把箭头函数改写成普通函数 | 通常不会往运行时里补上缺失的内建 API |
| polyfill (兼容补丁) | 缺失的**内建 API**，在运行时把实现装上 | 新语法；解析失败时补丁代码根本执行不到 |
| 运行时探测，如 `typeof Object.groupBy === "function"` | 在代码成功解析后，为缺失的 API 走另一条分支 | 同上，文件里有旧引擎解析不了的语法时，整个文件在解析阶段就失败 |

所以顺序是：先用转译保证每个文件在目标引擎上能解析，再用 polyfill 或探测处理缺失的 API。

下面的 fallback (回退)只处理本例的行数组和字符串状态。试验时复用前文的 `ReportRow`、`mayRow` 和 `rows`，从这里的函数开始分组。它先探测原生方法，缺失时手动建立无原型分组对象，继续存入原始行的引用。

```typescript
function groupRowsByStatus(rows: ReportRow[]) {
  if (typeof Object.groupBy === "function") {
    return Object.groupBy(rows, row => row.status);
  }

  const groups: Partial<Record<ReportRow["status"], ReportRow[]>> =
    Object.create(null);
  for (const row of rows) {
    let bucket = groups[row.status];
    if (bucket === undefined) {
      bucket = [];
      groups[row.status] = bucket;
    }
    bucket.push(row);
  }
  return groups;
}

const fallbackGroups = groupRowsByStatus(rows);
console.log(JSON.stringify({
  open: (fallbackGroups.open ?? []).map(row => row.id),
  published: (fallbackGroups.published ?? []).map(row => row.id),
}));
// {"open":["r-104","r-102"],"published":["r-103"]}
```

两条分支都应交出 `open: ["r-104", "r-102"]` 和 `published: ["r-103"]`。验证时应检查这两组的内容和原始行引用，函数能调用只是第一步。

这段回退不是完整的规范 polyfill：原生方法还接受其他同步可迭代值，回调键也可以是 `Symbol`。应用依赖这些行为时，应选用经过测试、实现完整契约的补丁，而不是把小回退扩展后就当它等价。

### tsconfig 的 target 和 lib 管什么？

TypeScript 配置里有两个选项和“目标环境”有关，它们都只作用于编译期：

- `target` 决定 `tsc` 输出 JavaScript 时把哪些**语法**降级。
- `lib` 决定类型检查器认为哪些标准库 **API 存在**。

下面保留 ES2022 的语法目标，用 ES2024 的标准库声明让类型检查器认识 `Object.groupBy`。`noEmit: true` 让这次 `tsc` 只检查代码，实际产物由后面的构建步骤生成。

```json
{
  "compilerOptions": {
    "target": "ES2022",
    "lib": ["ES2024", "DOM", "DOM.Iterable"],
    "strict": true,
    "noEmit": true
  }
}
```

用这份配置运行 `tsc --noEmit`，类型检查能通过，但旧浏览器里仍然没有这个方法。同样，往 `lib` 里加 `"DOM"` 或更高的 ES 版本，也不会让 Node.js 凭空拥有浏览器对象或新 API。`lib` 是对运行时的**声明**，不是**保证**。

可用的 `target` / `lib` 名称取决于安装的 TypeScript 版本。`ESNext` 的含义随 TypeScript 版本变化，需要固定部署目标时不应使用。

> [!info] 版本说明：es2026
> 截至 2026-11-17，`es2026` 这个 target / lib 名称由 2026-10-20 发布的 TypeScript 7.1 Beta 加入，Beta 仍是预发布版。

### 实例：Vite 的构建目标与 legacy 插件

> [!info] 版本范围
> 本节按 Vite 8.3 与 `@vitejs/plugin-legacy` 8.2.4 的文档整理，核对日期 2026-11-13。开发服务器和生产构建的整体差异、构建五阶段见[构建器怎样把源码变成可部署的文件？](#50.%20%E6%9E%84%E5%BB%BA%E5%99%A8%E6%80%8E%E6%A0%B7%E6%8A%8A%E6%BA%90%E7%A0%81%E5%8F%98%E6%88%90%E5%8F%AF%E9%83%A8%E7%BD%B2%E7%9A%84%E6%96%87%E4%BB%B6%EF%BC%9F)，这里只看与 API 可用性有关的部分。

Vite 8 的开发服务器用 Oxc 转译源文件，`oxc.target` 默认为 `esnext`。`vite build` 则按生产目标打包。排查用户端的 `Object.groupBy` 时，先确定用户拿到的是哪份产物，再看这份产物里有没有补丁。

Vite 8 生产默认语法目标是 `baseline-widely-available`，按 2026-01-01 这一日期对应 Chrome / Edge 111、Firefox 114、Safari / iOS 16.4。以 Chrome 为例，111 已满足该语法目标，`Object.groupBy` 却从 117 才实现。语法版本达标以后，还要单独判断 API。

加上 legacy 插件后，浏览器先通过一组能力探测选择现代或旧版分块。插件 8.2.4 检测 ESM、动态导入、async generator 和 `import.meta.resolve` 等能力。`Object.groupBy` 还要单独补齐，否则支持这些语法、因而进入现代路径的浏览器仍可能报错。下面的选项表分别说明两条路径由谁生成、在哪里补 API。

| 选项 | 处理哪条路径 | 决定什么 |
| --- | --- | --- |
| Vite `build.target` | 未启用 legacy 插件时的主生产 bundle | 语法转换目标；不补齐缺少的内建 API。构建时优先于 `oxc.target`，也不读 `tsconfig.json` 的 `target` |
| 插件的 `targets` | 插件生成的 legacy 分块 | 这些旧语法分块的转换目标；不会给现代分块加入同一组 API 补丁 |
| 插件的 `modernPolyfills` | 现代 JavaScript 路径 | 另生成现代补丁分块；默认 `false`，显式写数组可选择需要的补丁 |
| 插件的 `modernTargets` | 现代分块的语法目标，以及自动收集现代补丁时的检测目标 | 插件 8.2.4 会在客户端构建中覆盖 `build.target`，未设置时用插件自己的现代默认值；`modernPolyfills: true` 才按目标自动探测，显式列表直接选模块 |

`modernPolyfills` 默认为 `false`。本例要在现代路径上补齐 `Object.groupBy`，因此显式选择对应的 core-js 模块。

```javascript
import legacy from "@vitejs/plugin-legacy";

export default {
  plugins: [
    legacy({
      modernPolyfills: ["es.object.group-by"],
    }),
  ],
};
```

DOM 和其他宿主 API 需要另选对应的补丁。

> [!example] 故障注入：哪份产物能在缺少 API 的浏览器里跑通
> 原稿在 Chrome 157 中加载真实的 Vite 8.3.8 生产产物，在模块执行前删除 `Object.groupBy`，人为制造“支持 ESM、但缺少该 API”的浏览器：
>
> | 生产产物 | 删除 API 后执行的路径 | 结果 |
> | --- | --- | --- |
> | 普通 `vite build` | 主现代模块分块 | 报 `Object.groupBy is not a function` |
> | 加 legacy 插件 8.2.4，`modernPolyfills` 保持 `false` | 仍是主现代模块分块 | 同样报错；旧语法分块没有修复这条路径 |
> | 再设 `modernPolyfills: ["es.object.group-by"]` | 先加载现代补丁分块，再加载应用分块 | 得到 `open` 与 `published` 两组 |
>
> 这项实验只模拟了“支持 ESM、缺少该内建 API”这一个条件，没有在 Chrome 111、Safari 16.4 或任何厂商的 WebView 上运行，不能替代目标设备上的验收。

所以浏览器端有两种选择：提高最低支持版本；或继续支持旧环境，提供与业务需求相符的局部回退或兼容补丁。两种做法都要在实际运行时检查分组结果。

### Node.js 端怎样确认？

服务端按服务实际启动的 Node 版本核对，浏览器的 `build.target` 与服务器内建 API 无关。

`package.json` 的 `engines.node` 可以声明兼容范围，但 npm 默认只把它当提示（除非启用 `engine-strict`）；它不会替部署平台选择 Node 版本，也不能证明进程里有某个 API。CI 应该用部署所选的 Node 版本实际启动代码，并运行同一个探针。

### 把检查串成一条链

对一个新 API，按这个顺序确认：

1. 查规范，确认要用的行为（同步还是异步、是否复制、结果有没有原型）。
2. 查每个目标运行时的发行记录，或在目标进程里运行探针；不从规范年份推断。
3. 分别确认语法输出、类型声明与 API 补丁。Vite 的 TypeScript 转译会去掉类型，类型诊断可另跑 `tsc --noEmit`。
4. 缺失的 API 用局部回退或完整 polyfill 补上，并确认补丁真的进了会执行的那份产物。
5. 用声明支持的浏览器 / WebView 运行前端发布产物，用部署所选的 Node.js 版本启动服务入口，检查实际结果。

分组成功之后，`groups.open` 仍持有 `r-104` 的原始对象。如果模块把这个分组留在长期缓存里，页面关掉后它还可能留在内存中。下一章接着查[哪些引用让对象继续存活](#33.%20%E5%AF%B9%E8%B1%A1%E4%BB%80%E4%B9%88%E6%97%B6%E5%80%99%E8%83%BD%E8%A2%AB%E5%9B%9E%E6%94%B6%EF%BC%8C%E5%BC%B1%E5%BC%95%E7%94%A8%E8%83%BD%E5%B8%AE%E4%BB%80%E4%B9%88%E3%80%81%E4%B8%8D%E8%83%BD%E5%B8%AE%E4%BB%80%E4%B9%88%EF%BC%9F)。产物生成和发布验证的完整过程见[构建器一章](#50.%20%E6%9E%84%E5%BB%BA%E5%99%A8%E6%80%8E%E6%A0%B7%E6%8A%8A%E6%BA%90%E7%A0%81%E5%8F%98%E6%88%90%E5%8F%AF%E9%83%A8%E7%BD%B2%E7%9A%84%E6%96%87%E4%BB%B6%EF%BC%9F)。

> [!info]- 来源
> - 用内建方法表达按键分组的动机与两种键的选择见 [TC39 Array Grouping Proposal](https://github.com/tc39/proposal-array-grouping#motivation)。
> - **规范版次与 `groupBy` 行为**（“规范版次能说明运行时支持吗”“先弄清 Object.groupBy 做什么”）：[ECMA-262 2024 §20.1.2.13 `Object.groupBy`](https://tc39.es/ecma262/2024/multipage/fundamental-objects.html#sec-object.groupby)（逐项调用回调、迭代索引、属性键转换、无原型结果）；[§24.1.2.1 `Map.groupBy`](https://tc39.es/ecma262/2024/multipage/keyed-collections.html#sec-map.groupby)（结果为 Map，回调值作 Map 键）。ECMA-262 2024 于 2024-06-26 获批：[Ecma International 公告](https://ecma-international.org/news/ecma-international-approves-new-standards-9/)；[ECMA-262 2026](https://tc39.es/ecma262/2026/) 于 2026-06-30 获批，为最新版次。
> - **`globalThis`**（版次表 ES2020 行）：[ECMA-262 2026 §19.1.1](https://tc39.es/ecma262/2026/multipage/global-object.html#sec-globalthis)；HTML Standard [Window 对象](https://html.spec.whatwg.org/multipage/nav-history-apis.html#the-window-object)（指向 `WindowProxy`）；Node.js [`globalThis`](https://nodejs.org/api/globals.html#global)。
> - **浏览器发行版**（运行环境表）：[New in Chrome 117](https://developer.chrome.com/blog/new-in-chrome-117)；[Firefox 119 for developers](https://developer.mozilla.org/en-US/docs/Mozilla/Firefox/Releases/119)；[WebKit Features in Safari 17.4](https://webkit.org/blog/15063/webkit-features-in-safari-17-4/)（`Object.groupBy` 与 `Map.groupBy`）。
> - **TypeScript `target` / `lib`**（“tsconfig 的 target 和 lib 管什么”、`Partial<Record<K, T[]>>` 与回调键约束）：TSConfig [target](https://www.typescriptlang.org/tsconfig/target.html)、[lib](https://www.typescriptlang.org/tsconfig/lib.html)；[`lib.es2024.object.d.ts`（v5.7.2）](https://github.com/microsoft/TypeScript/blob/v5.7.2/src/lib/es2024.object.d.ts)；[Announcing TypeScript 7.1 Beta](https://devblogs.microsoft.com/typescript/announcing-typescript-7-1-beta/)（2026-10-20，加入 `es2026`）。
> - **Vite 8.3 与 legacy 插件 8.2.4**（实例节与故障注入）：[Vite TypeScript 转译](https://vite.dev/guide/features.html#typescript)、[生产浏览器兼容目标](https://vite.dev/guide/build.html#browser-compatibility)、[`build.target`](https://vite.dev/config/build-options#build-target)；[plugin-legacy 8.2.4 README](https://www.npmjs.com/package/@vitejs/plugin-legacy/v/8.2.4)（`targets`、`modernTargets`、`modernPolyfills`）、[polyfill specifiers](https://github.com/vitejs/vite/blob/main/packages/plugin-legacy/README.md#polyfill-specifiers)。故障注入为原稿以 Vite 8.3.8 / 插件 8.2.4 构建、Chrome 157 实跑。
> - **`engines` 字段**（“Node.js 端怎样确认”）：npm 11 [package.json `engines`](https://docs.npmjs.com/cli/v11/configuring-npm/package-json/#engines)。
> - **`structuredClone` 属于宿主**：[HTML Standard: structured cloning](https://html.spec.whatwg.org/multipage/structured-data.html#structured-cloning)；[Node.js structuredClone](https://nodejs.org/api/globals.html#structuredclonevalue-options)。
>
> 浏览器发行说明、ECMAScript 版次、TypeScript 类型、Vite 与插件选项按 2026-11-13 核验。Node 20.15.1、22.22.3 与 26.13.0 的探针是原稿实跑记录。本章改用 r-104 / r-103 / r-102 数据后，`groupBy` 输出、异步输入与异步回调的三条行为在 Node.js v26.13.1 上重新运行确认。
## 33. 对象什么时候能被回收，弱引用能帮什么、不能帮什么？

关闭报表只是停止显示。一个模块缓存、分组数组或事件监听器还持有行对象时，程序依然能读到它。本章先沿引用找到保留者，再用堆快照验证，最后区分哪些场景需要显式释放，哪些附加数据可以跟随对象的寿命。

沿用第一次响应中金额为 `0` 的 `first`，只保留 `r-104` 这一行来观察监听器和清理函数。闭包继续引用它以后会用到的绑定，注册的监听器则由事件目标保存。把这些引用接起来，就能追到行对象为什么还在。

### 回收看的是从根能否到达

ECMAScript 不规定垃圾回收算法，也不承诺一个不可达对象何时被回收。理解保留问题，用 tracing GC (追踪式垃圾回收)作模型就够了：从 GC root (垃圾回收根)出发，例如全局对象和正在执行的函数里的变量，沿强引用标记能到达的对象；标记不到的对象才具备回收条件。

这个模型有两个直接推论：

- 复制一章里 `report.self` 只在报表对象内部绕了一圈。切断从外面指向报表的全部路径后，回收器就能处理这一整组对象。
- 只要还有一条从根出发的强引用路径，例如从长期存活的模块缓存到行对象，程序就仍能访问它。

排查时要找的就是这条从根到对象的保留路径。引擎怎样安排回收时间是另一个层次的问题；例如 V8 的 Orinoco 用并行、增量和并发工作减少主线程上的长停顿，仍按可达性处理对象。

### 报表关闭后，谁还保留着 r-104？

报表打开时，`rows` 数组保存 `first`；`onResize` 闭包读取 `rows`；`window` 的事件监听器列表保存 `onResize`。`openReport` 返回的清理函数也捕获了同一个 `onResize`，调用方把它存在 `releaseReport` 里，这就形成了第二条路径。

```javascript
function openReport(target) {
  const owner = { id: "u-17", name: "Ada" };
  const first = { id: "r-104", amount: 0, owner };
  const rows = [first];

  function render(currentRows) {
    console.log(currentRows.map(row => `${row.id}:${row.owner.name}`).join(", "));
  }

  function onResize() {
    render(rows);
  }

  target.addEventListener("resize", onResize);
  return () => target.removeEventListener("resize", onResize);
}

let releaseReport = openReport(window);
// 关闭报表：先移除监听器，再放弃保存清理函数的绑定。
releaseReport();
releaseReport = null;
```

![报表关闭时 resize 监听器和清理句柄两条路径的变化](../../frontend/javascript/resources/gc-retained-report-path.svg)

图中三个阶段分别对应打开、调用清理函数和清空句柄。实线沿根出发去找 `first`，灰色虚线表示对象间的引用还在，但列出的根已经没有入口。

1. **报表打开时。** `window` 的监听器列表和调用方的 `releaseReport` 各有一条路径到达 `onResize` 闭包，闭包再保留 `rows`、`first` 和嵌套的 `owner`。
2. **调用 `releaseReport()` 后。** 监听器列表里的回调被移除，第一条路径断开。但清理函数仍在 `releaseReport` 里，它捕获的 `onResize` 仍然可达，`rows` 和 `first` 也就仍然可达。
3. **再令 `releaseReport = null` 后。** 第二条路径也断开。图中这几个对象之间的引用还在，但从列出的根已经到不了它们。

第三步之后，要确认是否还有缓存等其他所有者。若没有其他根路径，这组对象便具备回收条件，程序仍不能据此确定回收时刻。

### 常见的保留路径和该由谁断开

除了上面的事件监听器，常见的保留路径还有：

- `setTimeout`、`setInterval`、订阅或没有结束的任务仍持有回调，回调闭包保留旧报表。
- 应用级 `Map` 缓存没有删除条目，强持有键和值。`Map` 的键语义见[数组、Map、Set 和普通对象怎样选，空位和去重有哪些坑？](#22.%20%E6%95%B0%E7%BB%84%E3%80%81Map%E3%80%81Set%20%E5%92%8C%E6%99%AE%E9%80%9A%E5%AF%B9%E8%B1%A1%E6%80%8E%E6%A0%B7%E9%80%89%EF%BC%8C%E7%A9%BA%E4%BD%8D%E5%92%8C%E5%8E%BB%E9%87%8D%E6%9C%89%E5%93%AA%E4%BA%9B%E5%9D%91%EF%BC%9F)。
- 已经从文档上移除、但仍能从根到达的 DOM 节点。只有节点和它自己的监听器之间相互引用，不足以证明泄漏。
- 调试器控制台、断点或堆分析工具本身暂时保留对象。

这些只是排查线索。必须沿实际对象的保留链确认，不能凭“用了闭包”或“数组很大”就断定泄漏。

找到路径后，由**拥有这份资源的生命周期**负责断开：注册监听器的报表在关闭时调用 `removeEventListener`（注销的写法见[一次点击怎样传播到处理器，处理器该怎样注册和清理？](#4.%20%E4%B8%80%E6%AC%A1%E7%82%B9%E5%87%BB%E6%80%8E%E6%A0%B7%E4%BC%A0%E6%92%AD%E5%88%B0%E5%A4%84%E7%90%86%E5%99%A8%EF%BC%8C%E5%A4%84%E7%90%86%E5%99%A8%E8%AF%A5%E6%80%8E%E6%A0%B7%E6%B3%A8%E5%86%8C%E5%92%8C%E6%B8%85%E7%90%86%EF%BC%9F)）；缓存的所有者删除条目；创建计时器的生命周期调用 `clearInterval` 或 `clearTimeout`。清理点要和真实的所有权一致，不要把后文的 `FinalizationRegistry` 当成释放按钮。

### 怎样用堆快照找到保留者？

怀疑“打开再关闭报表会留下对象”时，可以先看内存曲线，确认多轮后关闭状态的占用是否一直攀升。但曲线讲不出多出来的对象是哪些、谁还持有 r-104。用两份 heap snapshot (堆快照)比较同一业务状态，再沿对象引用找所有者。采集本身也有时间和内存开销。

1. 打开报表，切到固定的筛选条件，正常关闭。等页面回到关闭且稳定的状态，取第一份快照作基线。
2. 按完全相同的顺序重复“打开、切筛选、关闭”数次，再回到同样的关闭状态，取第二份快照。
3. 在第二份里找新增对象，再看谁能到达它们。每次打开都可能创建一份新的 `r-104`，所以 `id` 相同只用于定位候选，还要依据对象身份和保留路径判断。

> [!info] 实例：Chrome DevTools 与 Node.js 的快照工具
> Chrome DevTools 的 Memory 面板在取快照前会先执行一次 GC。在 Comparison (比较)视图里展开新增的对象，看属性 `id` 是否为 `"r-104"`，也可以从名字有辨识度的 `onResize` 回调查起。选中对象后看 Retainers (保留者)面板和到根的路径：本例应沿监听器列表、闭包捕获的 `rows`，或调用方仍持有的清理函数找到所有者。控制台输出和断点会暂时保留对象，取快照前要清空控制台、停用断点。
>
> Node.js 服务可以用 `v8.writeHeapSnapshot()` 生成 V8 堆快照。它会同步阻塞事件循环，采集时大约需要堆大小两倍的内存，在线上实例使用前要评估余量。这些工具属于运行时，不是 ECMAScript 语义。

### WeakMap：按对象身份附加数据，但不拥有键

报表界面要给某一行附加“已选中”这样的状态。用 `Map` 能按对象身份保存它，也能在关闭报表时集中删除。若元数据由另一个模块管理、收不到行退出的通知，漏删一个键就会继续保留那行及其负责人。`WeakMap` (弱映射)保留按身份查找的方式，但这条关联本身不会让键继续存活。

取回[值章](#18.%20JavaScript%20%E7%9A%84%E5%80%BC%E6%9C%89%E5%93%AA%E4%BA%9B%E7%B1%BB%E5%9E%8B%EF%BC%8C%E2%80%9C%E7%9B%B8%E7%AD%89%E2%80%9D%E5%8F%88%E6%9C%89%E5%87%A0%E7%A7%8D%EF%BC%9F)的两份响应对照。`retry` 也是 `r-104`，金额已变为 `120`，拥有独立的对象身份。下面把 `first` 和 `retry` 保留在变量里，先验证身份查询；随后再推断变量离开作用域时还剩哪条路径。

```javascript
const first = { id: "r-104", amount: 0, owner: { id: "u-17", name: "Ada" } };
const retry = { id: "r-104", amount: 120, owner: { id: "u-17", name: "Ada" } };

const rowMetadata = new WeakMap();
rowMetadata.set(first, { selected: true, row: first });

console.log(rowMetadata.get(first).selected);     // true
console.log(rowMetadata.get(first).row === first); // true
console.log(rowMetadata.has(retry));              // false：业务 id 相同，对象身份不同
```

`rowMetadata` 仍可达时，只要别处还持有键，就能从映射读到值。下图假设外部已不直接持有 `first`，对照取出的元数据被保留与否会怎样改变它的强引用路径。

![仅靠 WeakMap 中的关联，键和值都可回收；长期存活的 metadata 变量可经 row 强引用保住 first](../../frontend/javascript/resources/weak-map-value-back-reference.svg)

上一节忘记移除的监听器也可能保住 `first`；判断时要查所有从根出发的强引用路径。

`WeakMap` 没有 `size`、键枚举和 `forEach`。回收时机不确定，如果允许枚举，程序就能观察到键何时被回收，而这正是语言刻意不暴露的。

所以它适合给别的代码拥有的对象（DOM 节点、类实例、行对象）附加私有元数据，对象的生命周期由外部所有者决定。如果需要列出、计数或集中清理缓存项，就用普通 `Map`，由它的所有者强持有对象并显式删除条目。

### 哪些值能作弱键？

如果键由应用定义，用普通对象表示一次操作的身份就能存进 `WeakMap`。但如果接口已经把非注册的 `Symbol` (符号)当作令牌，旧版要改传能匹配身份的对象，或者用会强持有令牌的 `Map` 并负责删除。从 ECMAScript 2023 起可以直接用非注册的 `Symbol` 作弱键，用 `Symbol.for` 得到的注册 `Symbol` 仍不行。

区别在于身份能否被重新取得。每次调用 `Symbol("row metadata")` 都创建一个新符号，描述相同也是不同的身份；而 `Symbol.for("shared")` 总是从全局注册表取回同一个符号，它永远可以被重新拿到，弱持有它没有意义。

```javascript
const localSymbol = Symbol("row metadata");
rowMetadata.set(localSymbol, { source: "non-registered symbol" }); // 可以

const sharedSymbol = Symbol.for("shared");
console.log(rowMetadata.has(sharedSymbol)); // false
try {
  rowMetadata.set(sharedSymbol, {});
} catch (error) {
  console.log(error.name); // TypeError：注册 Symbol 不能作弱键
}
```

这条资格规则对 `WeakSet`、`WeakRef` 的目标和 `FinalizationRegistry` 的目标都适用。

### WeakSet：只标记成员身份

若要统计、列出处理过的行，普通 `Set` 合适，但只要集合和条目还在，它就会一直持有记录。只检查“别处拥有的这个对象是否处理过”时，`WeakSet` (弱集合)保留按身份判定，对象或非注册 `Symbol` 不再被其他代码持有时可以被回收。它提供 `add`、`has` 和 `delete`，省去了遍历和 `size`。

```javascript
const processedRows = new WeakSet();

function processOnce(row) {
  if (processedRows.has(row)) return;
  processedRows.add(row);
  // 对这个对象身份执行一次处理
}

processOnce(first);
console.log(processedRows.has(first)); // true
console.log(processedRows.has(retry)); // false：仍按对象身份区分
```

`processedRows` 给 `first` 这份对象做了标记，读到同一业务行的新对象 `retry` 时还能再处理一次。若要按业务 `id` 只处理一次，应以 `"r-104"` 这样的值为键，自己管理 `Set` 的寿命。

### WeakRef.deref 拿到的目标能活多久？

`WeakMap` 和 `WeakSet` 只能拿已有的键去查。只有业务 `id` 时，可以用 `Map` 从 ID 找到行，但值里的行对象会一直被强持有。如果缓存不命中时本来就能重建行，可以把 `Map` 的值换成 `WeakRef` (弱引用)。ID 条目仍在，目标对象却可以被回收，`deref()` 可能交出 `undefined`。下一节处理的正是这些剩下的条目。

返回目标后，至少可以在当前同步执行中继续使用它。构造 `WeakRef` 和成功 `deref()` 都会把目标放入 kept objects (临时保活列表)。浏览器在微任务检查点结束后清空列表，遇到 `await` 并不会立即清空它。需要跨过计时器等任意等待时，直接保存 `deref()` 给出的对象，后续仍使用这份强引用。

这个窗口带来两条用法：

- 先 `deref()`，检查结果不是 `undefined`，再在同一段同步代码里使用它。
- 如果跨 `await` 之后还要用目标，就把 `deref()` 的结果存进普通局部变量，让这条强引用跨过等待。

```javascript
const weakRow = new WeakRef(first);
const row = weakRow.deref();
if (row !== undefined) {
  rowMetadata.set(row, { selected: true });
  console.log(row.id); // r-104
}

function makePendingRowRef() {
  const pendingRow = { id: "r-105" };
  return new WeakRef(pendingRow);
}

async function readAfterRefresh(ref) {
  const row = ref.deref();
  if (row === undefined) return undefined;
  await new Promise(resolve => setTimeout(resolve, 0));
  return row.id; // row 是局部强引用，跨过了等待
}

readAfterRefresh(makePendingRowRef()).then(id => {
  console.log("after await =", id); // r-105
});
```

`makePendingRowRef()` 返回后，局部变量 `pendingRow` 已经离开作用域，但 `readAfterRefresh` 的首次 `deref()` 和 `new WeakRef(pendingRow)` 处在同一段同步执行里，目标仍在保活列表中，一定能拿到。如果传进来的是早已跨过任务边界的引用，首次读取就可能得到 `undefined`。函数把目标存进 `row` 后再等待计时器，所以等待之后仍能读到 `r-105`；如果只保留 `ref`、等待后再 `deref()`，结果可能是 `undefined`。

### FinalizationRegistry 能承诺什么？

能在关闭报表时找到并删除缓存条目，就直接清理。如果用 `WeakRef` 做可重建的缓存，可以在发现 `deref()` 为 `undefined` 时删除失效条目。但之后从未再访问的标识仍可能留在索引里。`FinalizationRegistry` (最终化注册表)让程序在目标被回收之后**可能**收到一次回调，可用来补做这类清理。正常的删除路径仍要保留。`register(target, heldValue, token)` 的三个参数受到不同的对待：

| 参数 | 注册表怎样持有 | 作用 |
| --- | --- | --- |
| `target` | 弱持有 | 被观察的对象或非注册 `Symbol` |
| `heldValue` (暂存值) | 注册有效期间强持有 | 回调运行时收到的唯一参数 |
| `token`（可选取消令牌） | 弱持有，须为对象或非注册 `Symbol` | 传给 `unregister(token)` 以提前取消 |

从注册表出发，`heldValue` 是一条强引用。如果再从它走回 `target`，目标就失去了可回收条件。这个问题分两种情况。

- `heldValue` 不能和 `target` 是同一个值，否则抛 `TypeError`。
- 如果 `heldValue` 的某个属性引用了 `target`，注册合法，但这条强引用会让目标一直存活，回调永远不会因为目标不可达而运行。

令牌由调用方保存以便主动取消，注册表里的令牌边是弱的。下面的例子只观察一次合法注册、一次参数错误和一次主动取消。

```javascript
const registry = new FinalizationRegistry(heldValue => {
  console.log("eventual cleanup hint:", heldValue);
});

let temporaryRow = { id: "temporary" };
const unregisterToken = {};
registry.register(temporaryRow, "temporary row", unregisterToken);

try {
  registry.register(temporaryRow, temporaryRow);
} catch (error) {
  console.log(error.name); // TypeError：heldValue 不能与 target 相同
}
// registry.register(temporaryRow, { row: temporaryRow }); // 合法，但会保住目标

temporaryRow = null;
console.log(registry.unregister(unregisterToken)); // true：取消了这条注册
```

即使全部写对，对象何时回收、回调何时运行都没有保证：回调可能很久以后才运行，程序退出前也可能根本不运行。

### 什么时候不该用弱引用？

弱引用 API 只适合“没有它也不影响正确性”的工作：缓存提示、附加元数据、顺手的清理。

它们不适合关闭文件或网络连接、释放锁、写计费记录、更新 UI 状态，以及任何必须及时发生的动作。需要确定的结束时机时，由明确的所有者调用 `dispose`、`removeEventListener`、`clearInterval` 或对应的清理函数。回到报表的例子：`WeakMap` 能让“已选中”元数据不保住 r-104，但让 r-104 真正可回收的，是报表关闭时移除监听器、放弃清理句柄这两步。

### 从对象的生命周期到对象的形状

到这里，代码知道了 `first` 为什么留在内存里，也知道在哪个所有者手里断开引用。若同一行来自网络或浏览器存储，什么时候能安全读它的 `amount` 和负责人字段，则取决于收到的值能否通过运行时检查。下一章沿着[外部数据怎样进入程序](#34.%20TypeScript%20%E8%83%BD%E4%BF%9D%E8%AF%81%E4%BB%80%E4%B9%88%EF%BC%8C%E5%A4%96%E9%83%A8%E6%95%B0%E6%8D%AE%E5%8F%88%E8%AF%A5%E6%80%8E%E6%A0%B7%E9%AA%8C%E8%AF%81%EF%BC%9F)继续。

> [!info]- 来源
> - **追踪式 GC 与 V8 实现例子**（“回收看的是从根能否到达”）：V8 博客 “Trash talk: the Orinoco garbage collector”，2019-01-03，[Marking](https://v8.dev/blog/trash-talk#marking)（沿 root set 标记可达对象）、[Generational layout](https://v8.dev/blog/trash-talk#generational-layout) 与 [Orinoco](https://v8.dev/blog/trash-talk#orinoco)；后两节是 V8 的实现，不代表 ECMAScript 规定的算法。
> - **ECMAScript 不保证回收与最终化时机**（“回收看的是从根能否到达”“FinalizationRegistry 能承诺什么”）：ECMAScript 2026 §9.9 [Processing Model of WeakRef and FinalizationRegistry Targets](https://tc39.es/ecma262/2026/multipage/executable-code-and-execution-contexts.html#sec-weakref-processing-model)（含 §9.9.1 Objectives）。
> - **监听器列表与移除**（“报表关闭后，谁还保留着 r-104”）：WHATWG DOM Living Standard §2.7 [EventTarget](https://dom.spec.whatwg.org/#interface-eventtarget)：回调加入 event listener list，`removeEventListener` 按 type / callback / capture 移除。核验于 2026-11-12。
> - **堆快照方法**（“怎样用堆快照找到保留者”）：Chrome DevTools [Record heap snapshots](https://developer.chrome.com/docs/devtools/memory-problems/heap-snapshots) 的 Take a snapshot（取快照前执行 GC）、Comparison view、Retainers；[Memory terminology](https://developer.chrome.com/docs/devtools/memory-problems/get-started)（控制台与断点会保留对象，建议清空后再取快照）。访问于 2026-11-12。Node.js v26.13.1 [`v8.writeHeapSnapshot()`](https://nodejs.org/api/v8.html#v8writeheapsnapshotfilenameoptions)：同步阻塞、约两倍堆内存开销，读取于 2026-11-12。
> - **WeakMap / WeakSet 的弱键关系、无枚举、弱键资格**（“WeakMap”“哪些值能作弱键”“WeakSet”）：ECMAScript 2026 §24.3–24.4 [Keyed Collections](https://tc39.es/ecma262/2026/multipage/keyed-collections.html)、[`CanBeHeldWeakly`](https://tc39.es/ecma262/2026/multipage/executable-code-and-execution-contexts.html#sec-canbeheldweakly)；非注册 Symbol 的资格在 [ECMAScript 2023 §9.14](https://tc39.es/ecma262/2023/multipage/executable-code-and-execution-contexts.html#sec-canbeheldweakly) 已纳入。`Symbol()` 每次构造新身份、`Symbol.for` 查共享注册表：ECMAScript 2026 §20.4.1.1、§20.4.2.2 [Symbol](https://tc39.es/ecma262/2026/multipage/fundamental-objects.html#sec-symbol.for)。
> - 保持 `Symbol` 作为身份令牌的用法，同时允许其参与弱引用关系，见 [TC39 Symbols as WeakMap keys 提案](https://github.com/tc39/proposal-symbols-as-weakmap-keys)。
> - **WeakRef 与临时保活列表**（“WeakRef.deref 拿到的目标能活多久”）：ECMAScript 2026 §26.1.1.1 [WeakRef target](https://tc39.es/ecma262/2026/multipage/managing-memory.html#sec-weak-ref-target)、§26.1.3.2 [`deref`](https://tc39.es/ecma262/2026/multipage/managing-memory.html#sec-weak-ref.prototype.deref)、§9.10 [`ClearKeptObjects`](https://tc39.es/ecma262/2026/multipage/executable-code-and-execution-contexts.html#sec-clearkeptobjects)、§9.11 [`AddToKeptObjects`](https://tc39.es/ecma262/2026/multipage/executable-code-and-execution-contexts.html#sec-addtokeptobjects)；浏览器在微任务检查点末清空 kept objects：WHATWG HTML §8.1.7.3 [perform a microtask checkpoint](https://html.spec.whatwg.org/multipage/webappapis.html#perform-a-microtask-checkpoint)，核验于 2026-11-12。
> - **FinalizationRegistry 的参数与取消**（“FinalizationRegistry 能承诺什么”）：ECMAScript 2026 §26.2.3.2–3 [register / unregister](https://tc39.es/ecma262/2026/multipage/managing-memory.html#sec-finalization-registry.prototype.register)、§9.12 [`CleanupFinalizationRegistry`](https://tc39.es/ecma262/2026/multipage/executable-code-and-execution-contexts.html#sec-cleanup-finalization-registry)。
> - **本地重放**：原稿在 Node.js v26.13.0 / V8 14.6.202.34-node.40（2026-11-12）运行弱键资格、同值 `heldValue` 异常和跨 `await` 局部强引用示例；本章示例在 Node.js v26.13.1 上重新运行，输出一致。这些运行不触发 GC，也不推断最终化时序。
## 34. TypeScript 能保证什么，外部数据又该怎样验证？

报表页开始渲染前，要知道拿到的金额是数字。前面 `loadReport` 把解码后的数据交给运行时校验器，因为 TypeScript 能检查页面代码怎样使用已知类型，实际响应却必须到运行时才有。下面沿用这个入口，把查看者信息和已获准读取的行作为一份合成数据，分别处理读取到的文本、解码后的值和交给业务代码的对象。

报表 42 的示例响应包括 `viewer` 和 `rows`。`r-104` 取重试后的金额 `120`，这里用接口字段 `title: "May"` 和 `month: "2026-05"` 表示此前行标题和日期所用的信息，另带状态 `open`。负责人 Ada 在这份表示中以 `ownerEmail` 给出，示例里的 `viewer.id` 也填了她的 ID `u-17`。同一份 JSON 可以来自响应正文，也可以从浏览器存储读取。

### 编译后，类型还剩下什么？

TypeScript 的类型注解、接口和类型别名在输出 JavaScript 时会被擦除，实际检查要由留下的 JavaScript 代码完成。拿 `amount: 120` 和 `amount: "120"` 比较，两份 JSON 都能从网络传过来，下面这些静态写法不会让第二份自动变成数字。

- **声明类型不会检查数据。** `const data: ReportData = await response.json()` 能通过编译，但运行时 `data` 就是服务器发来的任何东西。标准库把 `response.json()` 和 `JSON.parse` 的返回类型声明为 `any`，赋给什么类型都不报错。
- **`as` 是断言，不是转换。** `value as ReportRow` 只是告诉编译器“相信我”，运行时没有任何检查，值原样保留。
- **类型谓词是函数对编译器的承诺。** 返回类型写成 `value is X` 的函数，编译器在它返回 `true` 后把值当作 `X`，但不会验证函数体真的检查到位。
- **类型不检查授权。** 即使结构完全正确，也证明不了 `viewer.id` 是当前登录用户，或该用户有权看这份报表。这些判断只能由可信的服务端完成。

所以外部数据的可信度不能靠类型声明获得，只能靠运行时代码建立。

### 外部数据进入应用的三步

外部输入先按它的表示格式解码，再验证内容。存储里拿到 JSON 文本时从 `JSON.parse` 开始，`response.json()` 已把正文变成 JavaScript 值，就从检查开始。`postMessage` 已交付的值或 URL 参数也按各自的格式处理。

1. **解析。** 按数据格式把文本变成 JavaScript 值，例如 `JSON.parse`。语法错误在这一步失败。
2. **检查。** 在运行时逐项检查结构和取值：类型对不对、枚举值在不在允许范围、格式规则是否满足。结构错误在这一步失败。
3. **重建。** 把已检查的字段交给应用。本例构造新的对象，顺便让 `note` 之类的额外字段留在输入一侧。

```mermaid
flowchart TB
  A["接口或存储<br/>中的文本"] --> B{"第 1 步 解析<br/>JSON.parse"}
  B -- 语法错误 --> E[返回 syntax]
  B -- 成功 --> C["JavaScript 值<br/>在代码中标为 unknown"]
  A2["response.json()<br/>已交付的值"] --> C
  C --> D{"第 2 步 检查<br/>逐项判断字段和值"}
  D -- 不符 --> F[返回 shape]
  D -- 通过 --> G["第 3 步 重建<br/>只取已检查字段"]
  G --> H["业务代码使用<br/>ReportData"]
```

图里的 `syntax` 表示文本读不成 JSON，`shape` 表示它是合法 JSON，但字段不合约定。浏览器存储的 `getItem` 如果返回 `null`，表示当前没有这条记录，在进入流程之前就返回 `missing`。

三步都是运行时代码。第 1 步之后把值标成 `unknown`，只改变编译器看到的类型，不对应任何运行时转换；到第 3 步构造出新对象，静态类型才有了运行时依据。

### unknown 和类型谓词怎样配合检查？

`unknown` (未知类型)可以接收任何值，但在缩窄到更具体的类型之前，编译器不允许读取它的属性。这正好逼着我们在第 2 步先检查再读取。

把检查封装成函数时，用 type predicate (类型谓词)把运行时的检查结果告诉编译器：

```typescript
function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}
```

`typeof`、`!== null`、`Array.isArray` 在运行时执行。`value is Record<string, unknown>` 告诉编译器，可以按字符串键尝试取字段，取得的值仍是 `unknown`。例如通过这一步之后可以读 `input.viewer`，还要再检查它是否为对象。下面的手写实现以 JSON 解码出的数据为输入，谓词这一关只负责排除 `null`、数组和其他非对象。

还有一个陷阱：标准库里 `Array.isArray` 的谓词会把值缩窄成 `any[]`。如果直接遍历，每个元素都是 `any`，检查就形同虚设。下面的解析器因此先把数组赋给 `unknown[]`，让每个元素仍要先检查再读取。

### 手写解析器怎样实现三步？

报表 42 的成功结果需要包含一个 `viewer` 和一组已校验的行。discriminated union (可辨识联合) `ParseResult` 用 `ok` 标记两条路径，调用方先读 `ok`，然后才读成功的 `value` 或失败的 `reason`。

```typescript
type Role = "admin" | "reader";
type ReportStatus = "open" | "published" | "archived";

type ReportRow = {
  id: string;
  title: string;
  month: string;
  status: ReportStatus;
  amount: number;
  ownerEmail: string;
};

type ReportData = {
  viewer: { id: string; role: Role };
  rows: ReportRow[];
};

type ParseResult<T> =
  | { ok: true; value: T }
  | { ok: false; reason: "syntax" | "shape" | "missing" };
```

按图走代码：`parseReportData` 把文本解码成 `unknown`，`validateReportData` 检查外层的 `viewer` 和 `rows`，再把每个元素交给 `parseRow`。一行检查通过就构造成新对象，全部通过才交出新的 `ReportData`。若上一层已经用 `response.json()` 解码，可以直接用同一份 `validateReportData`，由请求层根据 `ok` 决定返回数据还是抛出错误。

```typescript
const MONTH = /^\d{4}-(0[1-9]|1[0-2])$/;

function parseRow(candidate: unknown): ReportRow | undefined {
  if (
    !isRecord(candidate) ||
    typeof candidate.id !== "string" ||
    typeof candidate.title !== "string" ||
    typeof candidate.month !== "string" ||
    !MONTH.test(candidate.month) ||
    (candidate.status !== "open" &&
      candidate.status !== "published" &&
      candidate.status !== "archived") ||
    typeof candidate.amount !== "number" ||
    !Number.isFinite(candidate.amount) ||
    typeof candidate.ownerEmail !== "string"
  ) {
    return undefined;
  }
  // 重建：只取已检查的字段
  return {
    id: candidate.id,
    title: candidate.title,
    month: candidate.month,
    status: candidate.status,
    amount: candidate.amount,
    ownerEmail: candidate.ownerEmail,
  };
}

function validateReportData(input: unknown): ParseResult<ReportData> {
  if ( // 2. 检查外层
    !isRecord(input) ||
    !isRecord(input.viewer) ||
    typeof input.viewer.id !== "string" ||
    (input.viewer.role !== "admin" && input.viewer.role !== "reader") ||
    !Array.isArray(input.rows)
  ) {
    return { ok: false, reason: "shape" };
  }

  const rows: unknown[] = input.rows; // 避开 Array.isArray 的 any[]
  const checkedRows: ReportRow[] = [];
  for (const candidate of rows) {
    const row = parseRow(candidate);
    if (row === undefined) return { ok: false, reason: "shape" };
    checkedRows.push(row);
  }

  return { // 3. 重建
    ok: true,
    value: {
      viewer: { id: input.viewer.id, role: input.viewer.role },
      rows: checkedRows,
    },
  };
}

function parseReportData(text: string): ParseResult<ReportData> {
  let input: unknown;
  try {
    input = JSON.parse(text); // 1. 解析
  } catch {
    return { ok: false, reason: "syntax" };
  }
  return validateReportData(input);
}

function readStoredReport(storage: Storage): ParseResult<ReportData> {
  const text = storage.getItem("report-42");
  if (text === null) return { ok: false, reason: "missing" };
  return parseReportData(text);
}
```

用 r-104 这一行走一遍。输入里故意多带一个未声明的字段 `note`：

```typescript
const reportText = `{
  "viewer": { "id": "u-17", "role": "reader" },
  "rows": [
    {
      "id": "r-104", "title": "May", "month": "2026-05",
      "status": "open", "amount": 120,
      "ownerEmail": "ada@example.com", "note": "extra"
    }
  ]
}`;

const manualResult = parseReportData(reportText);
// { ok: true, value: { viewer: {...}, rows: [ { id: "r-104", ..., amount: 120, ... } ] } }
// 结果里没有 note。

parseReportData(reportText.replace("120", '"120"')); // { ok: false, reason: "shape" }
parseReportData("{");                                  // { ok: false, reason: "syntax" }
```

沿 `r-104` 走一遍，`viewer` 和 `rows` 的检查先通过，月份、状态和金额等字段再逐项过关。`parseRow` 把 `120` 和邮箱写到新的行对象，`note` 留在原始 JSON 里。把 `amount` 换成 `"120"` 后，JSON 仍能解码，但 `parseRow` 会在数字检查处停止，调用方收到 `shape`。

### 手写解析器保证到哪里？

这个解析器的保证范围要说清楚：

- **格式规则只在运行时生效。** 它检查了月份符合 `YYYY-MM`、`amount` 是有限数值，但返回类型里两者仍是普通的 `string` 和 `number`。业务若还要求金额非负、状态来自配置清单，应把规则加进运行时检查，只改 TypeScript 类型没有用。
- **未声明的字段被丢弃。** 重建时只取已检查的字段，上例的 `note` 不会出现在结果里。
- **它不做授权判断。** 解析成功不能证明 `viewer.id` 是当前用户。
- **它不处理存储故障。** `readStoredReport` 只把缺失项变成 `missing`，不捕获访问存储时的异常：读取 `localStorage` 属性本身就可能因来源或浏览器策略抛出 `SecurityError`，`getItem` 的其他异常也会向上抛。调用方应按自己的降级策略处理，不要把存储故障误报成 JSON 语法错误。浏览器存储怎样选、读出的值怎样按本章的三步校验，见[浏览器能把状态存在哪里，标签页和窗口之间怎样互相通知？](#47.%20%E6%B5%8F%E8%A7%88%E5%99%A8%E8%83%BD%E6%8A%8A%E7%8A%B6%E6%80%81%E5%AD%98%E5%9C%A8%E5%93%AA%E9%87%8C%EF%BC%8C%E6%A0%87%E7%AD%BE%E9%A1%B5%E5%92%8C%E7%AA%97%E5%8F%A3%E4%B9%8B%E9%97%B4%E6%80%8E%E6%A0%B7%E4%BA%92%E7%9B%B8%E9%80%9A%E7%9F%A5%EF%BC%9F)。

### 实例：用 Zod 一次声明检查和类型

少数固定字段可以手写检查。字段多起来时，手写解析器和类型声明要同步改，例如更新 `amount` 的声明后也得找到解析器里的检查。下面用 Zod 4.6.7 定义一份 schema (结构模式)，运行时用 `safeParse` 检查，编译期用 `z.infer` 推出结果类型。为了比较可选的接口政策，这次明确拒绝 `note` 等额外字段，邮箱也要符合格式要求。因此刚才手写版接受的 `reportText` 会先因 `note` 被拒绝。

```typescript
import * as z from "zod"; // zod@4.6.7

const ReportRowSchema = z.strictObject({
  id: z.string(),
  title: z.string(),
  month: z.string().regex(/^\d{4}-(0[1-9]|1[0-2])$/),
  status: z.enum(["open", "published", "archived"]),
  amount: z.number(), // Zod 4 的 number 只接受有限数值
  ownerEmail: z.email(),
});

const ReportDataSchema = z.strictObject({
  viewer: z.strictObject({
    id: z.string(),
    role: z.enum(["admin", "reader"]),
  }),
  rows: z.array(ReportRowSchema),
});

type ReportDataFromSchema = z.infer<typeof ReportDataSchema>;

function parseReportDataWithZod(text: string): ParseResult<ReportDataFromSchema> {
  let input: unknown;
  try {
    input = JSON.parse(text);
  } catch {
    return { ok: false, reason: "syntax" };
  }

  const parsed = ReportDataSchema.safeParse(input);
  if (!parsed.success) {
    const firstIssue = parsed.error.issues[0];
    console.log(firstIssue?.path, firstIssue?.message);
    return { ok: false, reason: "shape" };
  }
  return { ok: true, value: parsed.data };
}
```

三步仍然一样：`JSON.parse` 负责语法；`safeParse` 在运行时检查字段和值；成功分支的 `parsed.data` 是 Zod 按 schema 构造的结果，类型是推导出的 `ReportDataFromSchema`。

失败时，`ZodError.issues` 是结构化的问题列表，每个问题的 `path` 用字段名和数组下标定位，而不是 JSON 文本的行列号。用前面的输入实际运行：

| 输入（在 r-104 一行上改动） | 第一个问题 | 结果 |
| --- | --- | --- |
| 去掉 `note`，其余不变 | 无 | `ok: true` |
| 去掉 `note`，`amount` 改成 `"120"` | path `["rows", 0, "amount"]`，期望 number、收到 string | `shape` |
| 保留 `note` | path `["rows", 0]`，未声明的键 `"note"` | `shape` |
| 去掉 `note`，`ownerEmail` 改成 `"ada"` | path `["rows", 0, "ownerEmail"]`，邮箱格式无效 | `shape` |

未声明键的问题只指到包含它的对象，具体键名写在消息里。包装函数只打印第一个问题，返回给调用方的只有 `reason: "shape"`。

两种实现接受的输入并不完全相同：

| 情况 | 手写解析器 | `z.strictObject` | `z.object`（默认） |
| --- | --- | --- | --- |
| 有未声明的键 | 重建时丢弃，通过 | 拒绝 | 去掉未知键，通过 |
| `ownerEmail` 不是邮箱格式 | 只要是字符串就通过 | 拒绝（因为用了 `z.email()`） | 同左 |
| 解码后 `amount` 为 `NaN` 或无穷 | 拒绝（`Number.isFinite`） | 拒绝（Zod 4 的 `z.number()` 本身就拒绝） | 同左 |

最后一行描述的是运行时的数值检查。JSON 里直接写 `NaN` 或 `Infinity` 会在文本解析阶段失败；例如合法的数值文本 `1e309` 解析成 `Infinity` 后，才会被归为 `shape`。

拒不拒绝额外键、邮箱校验多严格，应按接口契约决定，而不是按库的默认值决定。

同样的思路也用于服务端：Python 服务可以用 Pydantic 模型检查请求，FastAPI 还能根据路由和模型生成 OpenAPI 契约，但实际响应是否符合契约仍要另外核验，见[OpenAPI 描述与运行时是否一致](../../engineering-foundations/services/api-contracts-errors-and-evolution.md#OpenAPI%20%E6%8F%8F%E8%BF%B0%E4%B8%8E%E8%BF%90%E8%A1%8C%E6%97%B6%E6%98%AF%E5%90%A6%E4%B8%80%E8%87%B4)。

### as 和 z.infer 为什么都不算验证？

`safeParse` 的成功分支实际检查过输入，拿到的是 `parsed.data`。`z.infer<typeof ReportDataSchema>` 供编译器描述这份结果。若把这个类型直接断言给 `JSON.parse` 的值，两种写法都会跳过真正的检查。

```typescript
const a = JSON.parse(reportText) as ReportData;
const b = JSON.parse(reportText) as z.infer<typeof ReportDataSchema>;
```

只有走过 `safeParse`（或手写检查）的成功分支，值才真正符合类型。

### 数据进入应用后，怎样让新增分支不被漏掉？

通过检查的数据进入应用后，角色仍可能随接口升级而增加。如果 `default` 一律显示“只读用户”，新版 editor 会悄悄显示错标签。业务确实允许未知角色统一显示时，保留明确的默认行为即可。要求每个已知角色都有专门标签时，在 `default` 分支把值赋给 `never` (不可能出现的类型)，让漏处理的已知值在编译时暴露。这叫 exhaustiveness checking (穷尽性检查)：

```typescript
function roleLabel(role: Role): string {
  switch (role) {
    case "admin":
      return "管理员";
    case "reader":
      return "只读用户";
    default: {
      const unhandled: never = role;
      throw new Error(`未处理的角色：${unhandled}`);
    }
  }
}

if (manualResult.ok) {
  console.log(roleLabel(manualResult.value.viewer.role)); // 只读用户
}
```

前两个分支处理完后，`role` 在 `default` 里被缩窄成 `never`，赋值合法。以后若把 `"editor"` 加进 `Role` 却忘了补分支，`role` 在这里就是 `"editor"`，赋给 `never` 会编译报错。这里的标签只用于显示，不是授权判断。

这道检查和运行时解析器守的是不同边界。只扩充 `Role` 和显示分支并不够：外部数据真的会出现 `editor` 时，还必须同步修改解析器（手写版的角色判断、Zod 版的 `z.enum`），否则 `editor` 会在第 2 步被拒绝。

### 已验证的数据交给界面之后

拿到已验证的 `ReportData` 后，界面可以为列表选一组预览字段、为编辑动作定义补丁类型。紧接着的支线看[怎样从 `ReportRow` 推出这些类型](#35.%20%E6%B3%9B%E5%9E%8B%E5%92%8C%E5%B7%A5%E5%85%B7%E7%B1%BB%E5%9E%8B%E6%80%8E%E6%A0%B7%E4%BB%8E%E5%B7%B2%E6%9C%89%E7%B1%BB%E5%9E%8B%E6%8E%A8%E5%87%BA%E6%96%B0%E7%B1%BB%E5%9E%8B%EF%BC%9F)，再用同样的泛型关系给[报表方法加装饰器](#36.%20TypeScript%20%E7%9A%84%E4%B8%A4%E7%A7%8D%E8%A3%85%E9%A5%B0%E5%99%A8%E6%A8%A1%E5%BC%8F%E6%9C%89%E4%BB%80%E4%B9%88%E4%B8%8D%E5%90%8C%EF%BC%9F)。回到主线，数据和用户动作交给组件后，接下来是[React 怎样把一次操作变成界面更新](#37.%20React%20%E6%80%8E%E6%A0%B7%E6%8A%8A%E4%B8%80%E6%AC%A1%E7%94%A8%E6%88%B7%E6%93%8D%E4%BD%9C%E5%8F%98%E6%88%90%E7%95%8C%E9%9D%A2%E6%9B%B4%E6%96%B0%EF%BC%9F)。

> [!info]- 来源
> - **类型擦除**（“编译后，类型还剩下什么”）：TypeScript Handbook [Erased Types](https://www.typescriptlang.org/docs/handbook/2/basic-types.html#erased-types)；`as` 断言与类型兼容：[Type Assertions](https://www.typescriptlang.org/docs/handbook/2/everyday-types.html#type-assertions)、[A Note on Soundness](https://www.typescriptlang.org/docs/handbook/type-compatibility.html#a-note-on-soundness)。
> - **unknown、缩窄与类型谓词**（“unknown 和类型谓词怎样配合检查”）：TypeScript Handbook [Narrowing](https://www.typescriptlang.org/docs/handbook/2/narrowing.html)。
> - **解析输入与数值范围**（手写解析器、Zod 对照表）：[Fetch Standard `json()`](https://fetch.spec.whatwg.org/#dom-body-json)、[ECMAScript 2026 `JSON.parse`](https://tc39.es/ecma262/2026/multipage/structured-data.html#sec-json.parse)、[RFC 8259 §6 Numbers](https://www.rfc-editor.org/rfc/rfc8259#section-6)（数值语法与 `1E400` 这类超范围数值）。
> - **穷尽性检查**（“数据进入应用后，怎样让新增分支不被漏掉”）：TypeScript Handbook [Exhaustiveness checking](https://www.typescriptlang.org/docs/handbook/2/narrowing.html#exhaustiveness-checking)。
> - **存储访问异常**（“手写解析器保证到哪里”）：HTML Standard [localStorage](https://html.spec.whatwg.org/multipage/webstorage.html#dom-localstorage)（属性访问可能抛 `SecurityError`）。核对日期 2026-11-12。
> - **Zod 4.6.7**（实例节、接受面对照）：[v4.6.7 发布记录](https://github.com/colinhacks/zod/releases/tag/v4.6.7)、[4.6.7 文档与源码](https://github.com/colinhacks/zod/tree/v4.6.7/packages/docs/content)、[对象 schema 与 strict keys](https://zod.dev/api?id=objects)、[`safeParse` 与 `z.infer`](https://zod.dev/basics)、[issue 路径](https://zod.dev/packages/core#issues)、[Zod 4 的格式 API 与 number 变化](https://zod.dev/v4)。原稿在隔离目录安装此版本、TypeScript 编译后于 Node v26.13.0 运行核对（2026-11-12）；本章改用 r-104 数据后，以 zod 4.6.7、TypeScript 5.7.2（`strict`、`noUncheckedIndexedAccess`）、Node v26.13.1 重新运行，对照表四行均为实测输出。
## 35. 泛型和工具类型怎样从已有类型推出新类型？

上一章校验后的 `ReportRow` 可以交给列表和编辑界面。取 `amount` 时希望得到 `number`，选预览字段时希望跟随原字段的类型改动。为每个字段单写一份函数要重复代码，改用 `any` (任意类型)又丢掉了输入和输出的关系。generic (泛型)保留这份关系，utility type (工具类型)则用已有类型推导预览、补丁等形状。

本章是[TypeScript 能保证什么，外部数据又该怎样验证？](#34.%20TypeScript%20%E8%83%BD%E4%BF%9D%E8%AF%81%E4%BB%80%E4%B9%88%EF%BC%8C%E5%A4%96%E9%83%A8%E6%95%B0%E6%8D%AE%E5%8F%88%E8%AF%A5%E6%80%8E%E6%A0%B7%E9%AA%8C%E8%AF%81%EF%BC%9F)的支线，沿用那里报表页的行类型 `ReportRow` 和行数据 r-104。这里讲的一切都只作用于编译期：不会在运行时筛选字段、验证数据，也不会替方法绑定 `this`。

```typescript
type ReportStatus = "open" | "published" | "archived";

interface ReportRow {
  id: string;
  title: string;
  month: string;
  status: ReportStatus;
  amount: number;
  ownerEmail: string;
}

const row: ReportRow = {
  id: "r-104",
  title: "May",
  month: "2026-05",
  status: "open",
  amount: 120,
  ownerEmail: "ada@example.com",
};
```

### 取一个字段时，怎样保留它的类型？

取 `row.amount` 能直接得到 `number`。如果抽成 `(row: T, key: keyof T): T[keyof T]`，`key` 可以传任一字段，返回类型也只能写成所有字段值的联合。对 `ReportRow` 来说，即使传 `"amount"`，调用方仍得处理 `string | number`。我们要把这次传进去的具体键保留下来。

type parameter (类型参数)相当于类型层面的变量。`getProperty` 用 `T` 记住整行类型，另用 `K` 记住具体的键。`keyof T` 列出允许的键，`K extends keyof T` 给 `K` 加上 constraint (约束)，只允许它取这些键。indexed access type (索引访问类型) `T[K]` 再读出对应字段的类型。

```typescript
function getProperty<T, K extends keyof T>(row: T, key: K): T[K] {
  return row[key];
}

const reportId = getProperty(row, "id");       // string
const reportAmount = getProperty(row, "amount"); // number

const statusOrAmountKey: "status" | "amount" =
  Math.random() < 0.5 ? "status" : "amount";
const statusOrAmount = getProperty(row, statusOrAmountKey); // ReportStatus | number

// getProperty(row, "owner"); // 编译错误："owner" 不是 ReportRow 的键
```

编译器对每次调用做三件事：从 `row` 推断 `T`，从传入的键推断 `K` 并检查它在 `keyof T` 内，再计算 `T[K]`：

| 调用 | 推断 | 返回类型 |
| --- | --- | --- |
| `getProperty(row, "id")` | `T = ReportRow`，`K = "id"` | `ReportRow["id"]`，即 `string` |
| `getProperty(row, "amount")` | `T = ReportRow`，`K = "amount"` | `ReportRow["amount"]`，即 `number` |
| `getProperty(row, statusOrAmountKey)` | `T = ReportRow`，`K = "status" \| "amount"` | `ReportStatus \| number` |

例如最后一行还没确定传 `"status"` 还是 `"amount"`，返回类型就要保留这两种值的可能性。其他字段同样属于 `keyof T`，但没参与这次调用的 `K`，所以不进入结果类型。

约束只保证编译器看到的键有效。运行时并不校验键，也不校验行数据本身。

### 怎样让分页和仓储接口复用于不同数据？

回到游标分页，页里有 `items` 和 `nextCursor`。如果每个接口都给相同的分页结构、不同的条目，页的类型只需保留一个参数 `T` 表示条目类型。仓储接口的例子接着用一个 `T` 约定同一组读取和保存操作。

```typescript
type ReportPage<T> = {
  items: T[];
  nextCursor: string | null;
};

interface Repository<T> {
  getById(id: string): T | undefined;
  getAll(): T[];
  save(item: T): void;
}

function firstRow<T>(page: ReportPage<T>): T | undefined {
  return page.items[0];
}

const reports: ReportPage<ReportRow> = { items: [row], nextCursor: null };
const emptyPage: ReportPage<ReportRow> = { items: [], nextCursor: null };

const first = firstRow(reports);
if (first) first.amount.toFixed(2); // first.amount 仍是 number
console.log(firstRow(emptyPage));  // undefined：空页没有第一行
```

传入 `reports` 时，编译器从参数形状推断 `T = ReportRow`，所以 `first` 的类型是 `ReportRow | undefined`。`Repository<ReportRow>` 把同一个 `T` 代入每个操作：`getById` 返回 `ReportRow | undefined`，`getAll` 返回 `ReportRow[]`，`save` 接收 `ReportRow`。

泛型保留的是编译器掌握的关系。服务器是否真的返回 `ReportRow`，仍要在数据边界按三步检查。

### Pick、Partial、Record 改变了什么？

列表预览只读 `id`、`title`、`month` 和 `amount`，用 `Pick` 选出这四个字段就能沿用原类型。编辑补丁只允许改标题和月份，而且可以只传其中一项，所以在 `Pick` 之后用 `Partial`。状态标签需要为每个状态提供文案，交给 `Record` 检查键是否齐全。

```typescript
type ReportPreview = Pick<ReportRow, "id" | "title" | "month" | "amount">;
type ReportPatch = Partial<Pick<ReportRow, "title" | "month">>;
type StatusLabels = Record<ReportStatus, string>;

const labels: StatusLabels = {
  open: "待审核",
  published: "已发布",
  archived: "已归档",
};
```

嵌套的工具类型由内向外读：`Pick` 先取出 `title` 和 `month`，`Partial` 再把它们变成可选，结果是 `{ title?: string; month?: string }`。

`StatusLabels` 要求 `ReportStatus` 的每个成员都有标签。以后给 `ReportStatus` 加上 `"scheduled"`，`labels` 会因缺少这个键而报错，提醒界面补上新状态的文字。状态标签和行类型共用同一个联合，两处定义就不会各改各的。

这些工具只改变类型，不碰对象：

```typescript
const input = { month: "2026-06", ownerEmail: "eve@example.com" };
const patch: ReportPatch = input;
console.log(Object.keys(patch)); // ["month", "ownerEmail"]：仍是同一个运行时对象
```

把已有的 `input` 变量赋给 `patch` 时，编译器能确认 `month` 的类型符合要求，运行时只是把同一个对象交给新变量。另两种写法会在赋值时就被拦下。

- 变量里只有 `ownerEmail`，和全由可选属性组成的目标类型没有共同属性。TypeScript 把这种目标称为 weak type (弱类型)，这里的赋值会报错。
- 直接把含 `ownerEmail` 的**新对象字面量**赋给 `ReportPatch`，会触发多余属性检查。

可见 `Pick` 只在类型上筛字段。列表展示如果真的只想带这几个字段，要在运行时构造新对象。

### 省略、null、undefined 有什么不同？

局部更新里，“没传这个字段”“传了 `null`”“传了 `undefined`”是三种状态，接口要先约定它们各自的含义。

- **省略。** `ReportPatch` 的字段可选，不写就是“不修改”。
- **`null`。** 开启 `strictNullChecks`（`strict` 已包含）后，`{ title: null }` 不能赋给 `ReportPatch`。只有接口约定 `null` 表示“清空该字段”这类业务操作时，才在属性类型里加 `| null`，并让运行时解析按这层含义处理。
- **`undefined`。** 开启 `exactOptionalPropertyTypes`（它要求同时开启 `strictNullChecks`）后，可选字段可以省略，但除非类型里写了 `undefined`，否则不能显式赋值为 `undefined`；不开启时编译器允许这样赋值。

无论这个开关怎样设置，读取 `patch.title` 都可能得到 `undefined`，因为属性本身可以不存在。

这是 JavaScript 对象里可能出现的三种写法。补丁经 JSON 发送时，值为 `undefined` 的对象属性会被省略，所以接口只能按收到的字段区分省略、`null` 和具体值。网络输入仍须做运行时检查。序列化时的字段选择见[JSON 往返](#JSON%20%E5%BE%80%E8%BF%94%EF%BC%9A%E5%8F%AA%E4%BF%9D%E7%95%99%20JSON%20%E8%83%BD%E8%A1%A8%E7%A4%BA%E7%9A%84%E9%83%A8%E5%88%86)。

### 常用工具类型速查

| 需要 | 工具类型 | 结果与边界 |
| --- | --- | --- |
| 只声明所需字段 | `Pick<T, K>` / `Omit<T, K>` | 选取或排除键；不复制、不投影对象 |
| 部分更新，或补齐默认值后的完整配置 | `Partial<T>` / `Required<T>` | 属性变为可选或必需；运行时仍需合并、检查 |
| 只读视图 | `Readonly<T>` | 浅层禁止通过该类型给属性重新赋值；不冻结对象 |
| 一组键到值的映射 | `Record<K, V>` | 约束键和值的类型；动态输入仍须验证 |
| 从联合中筛选成员 | `Exclude<U, X>` / `Extract<U, X>` | 移除或保留可赋给 `X` 的成员 |
| 去掉 `null` 和 `undefined` | `NonNullable<T>` | 只改静态类型，不替值做空值检查 |
| 读取函数签名 | `Parameters<F>` / `ReturnType<F>` | 参数元组或返回类型；重载函数取最后一个签名 |
| 读取构造签名 | `ConstructorParameters<C>` / `InstanceType<C>` | 构造参数元组或实例类型 |
| 解开 Promise | `Awaited<T>` | 递归解包 Promise 及符合其 `then` 约定的类型；不等待运行时值 |

例如 `Partial` 用 mapped type (映射类型)逐个处理键，把各字段改成可选。`Awaited` 则只计算 `await` 后的类型，可以用来表示[超时包装器的结果](#%E8%B6%85%E6%97%B6%E5%8C%85%E8%A3%85%E5%8F%AA%E5%81%9C%E6%AD%A2%E7%AD%89%E5%BE%85)。`Exclude`、`Extract` 用 conditional type (条件类型)筛选联合成员，下一节沿每个成员计算一次。

### 条件类型遇到联合，为什么会逐项筛选？

界面只显示 `"open"` 和 `"published"` 时，直接写字面量白名单就够了。若规则其实是“显示所有未归档状态”，手写联合容易漏掉以后新增的 `"scheduled"`。用条件类型从完整联合逐个筛选，新增状态会按同一规则处理。如果规则是判断整个联合，则要显式保留整体关系。

条件类型 `T extends X ? A : B` 根据 `T` 能否赋给 `X` 选择结果。要得到 `"open" | "published"`，可以逐项判断 `T` 是否为 `"archived"`，是就交出表示空集合的 `never`，否则保留 `T`。这里 `extends` 左边直接写类型参数，传入联合值时会逐个代入成员再合并结果，这叫 distributive conditional type (分配式条件类型)。

```typescript
type WithoutArchived<T> = T extends "archived" ? never : T;
type VisibleStatus = WithoutArchived<ReportStatus>;
// "open" | "published" | never  →  "open" | "published"

type IsArchived<T> = T extends "archived" ? true : false;
type DistributedCheck = IsArchived<ReportStatus>;
// false | false | true  →  boolean

type IsWholeUnionArchived<T> = [T] extends ["archived"] ? true : false;
type WholeStatusCheck = IsWholeUnionArchived<ReportStatus>;
// 不分配，整个联合与 "archived" 比较  →  false
```

逐个看：

- `WithoutArchived` 对三个成员分别得到 `"open"`、`"published"`、`never`。`never` 没有任何值，在联合中被吸收，结果只剩前两个。内置的 `Exclude<ReportStatus, "archived">` 就是这样实现的，结果相同。
- `IsArchived` 和 `IsWholeUnionArchived` 的分支完全一样，区别只在 `T` 是否“裸”。裸 `T` 会分配，三个成员得到 `false`、`false`、`true`，合起来是 `boolean`。
- 把 `T` 包进元组 `[T]` 就不再分配，比较的是整个联合是否可赋给 `"archived"`，答案是 `false`。

需要“对整个联合作判断”时，用元组包一层；需要“逐个成员筛选”时，保持裸参数。

### 对象字面量方法里的 this 怎样获得类型？

数据和方法直接写在一个对象里时，TypeScript 可以从那个对象推断方法里的 `this`。若把两者分别放进 `data` 和 `methods`，等工厂合并后再调用，`methods` 里的方法就需要知道合并出来的形状。只处理一种形状时，可以给方法显式写接收者类型。通用工厂需要随输入推导，就用上下文类型同时提供两份成员。运行时的接收者仍由[调用形式](#%E6%99%AE%E9%80%9A%E5%87%BD%E6%95%B0%E7%9A%84%20this%20%E7%94%B1%E8%B0%83%E7%94%A8%E5%BD%A2%E5%BC%8F%E6%8F%90%E4%BE%9B)决定。

**`ThisType<T>`。** `makeObject` 最终会把 `data` 和 `methods` 的成员放进同一个对象，方法体就应该能读到两边的属性。`Data & Methods` 是 intersection type (交叉类型)，要求同时有两边的成员。`ThisType<Data & Methods>` 用这个形状为对象字面量里的方法提供 `this` 类型，需要开启 `noImplicitThis`（`strict` 已包含）。

```typescript
type ObjectDescriptor<Data, Methods> = {
  data: Data;
  methods: Methods & ThisType<Data & Methods>;
};

function makeObject<Data, Methods>(
  descriptor: ObjectDescriptor<Data, Methods>
): Data & Methods {
  return { ...descriptor.data, ...descriptor.methods };
}

const rowCounter = makeObject({
  data: { loadedRows: 0 },
  methods: {
    addLoadedRow() {
      this.loadedRows += 1; // this 有 loadedRows: number
    },
  },
});

rowCounter.addLoadedRow();
console.log(rowCounter.loadedRows); // 1
```

编译器从 `data` 推断 `Data = { loadedRows: number }`，从 `methods` 推断含 `addLoadedRow` 的 `Methods`，`ThisType<Data & Methods>` 再把两边的成员提供给方法体里的 `this`。运行时，`makeObject` 用对象展开合并两个对象，`rowCounter.addLoadedRow()` 这次成员调用提供了接收者，计数变为 1。

这个小例子只适用于数据和方法都是普通对象、所需成员都是可枚举自有属性的情况，因为对象展开不复制原型上的方法。`Data & Methods` 也不禁止两边有重名键：重名时后展开的 `methods` 覆盖 `data`，交叉类型却可能描述了冲突的字段。本例让两边键名不重叠。

**显式的 `this` 参数。** 上面的上下文类型能检查方法体里的读取，却拦不住调用方把方法取出来裸调。若需要编译器也检查这个调用方式，可以在函数签名里声明接收者的类型。

```typescript
interface ReportViewer {
  name: string;
  describe(this: ReportViewer): string;
}

const viewer: ReportViewer = {
  name: "Ada",
  describe() {
    return `报表查看者：${this.name}`;
  },
};

console.log(viewer.describe()); // 报表查看者：Ada
```

`this: ReportViewer` 是编译期对**调用方式**的要求。两种办法的差别在方法被单独取出时显现：

- `const d = viewer.describe; d();` 编译报错，因为调用时缺少所需的 `this`。在严格模式（含 ES 模块）下运行，`this` 是 `undefined`，读 `this.name` 确实会抛 `TypeError`。
- `const add = rowCounter.addLoadedRow; add();` 能通过静态检查，因为 `ThisType` 只给方法体内部提供类型，不约束调用方；运行时 `this` 已经不对。

### 推出来的类型交回哪里

`getProperty` 用一次调用里推断出的两个类型参数保住字段类型，下一支线用同样的思路保存一个方法的接收者、参数元组和返回值。这样装饰器加上日志以后，调用方仍可按原来的签名使用方法。见[TypeScript 的两种装饰器模式](#36.%20TypeScript%20%E7%9A%84%E4%B8%A4%E7%A7%8D%E8%A3%85%E9%A5%B0%E5%99%A8%E6%A8%A1%E5%BC%8F%E6%9C%89%E4%BB%80%E4%B9%88%E4%B8%8D%E5%90%8C%EF%BC%9F)。

> [!info]- 来源
> - **类型参数、推断与约束**（“取一个字段时，怎样保留它的类型”“怎样让分页和仓储接口复用于不同数据”）：TypeScript Handbook [Generics](https://www.typescriptlang.org/docs/handbook/2/generics.html)；[Keyof Type Operator](https://www.typescriptlang.org/docs/handbook/2/keyof-types.html)；[Indexed Access Types](https://www.typescriptlang.org/docs/handbook/2/indexed-access-types.html)。
> - **工具类型与速查表**（“Pick、Partial、Record 改变了什么”“常用工具类型速查”）：[Utility Types](https://www.typescriptlang.org/docs/handbook/utility-types.html)；[Mapped Types](https://www.typescriptlang.org/docs/handbook/2/mapped-types.html)。
> - **省略、null、undefined**：[TSConfig `exactOptionalPropertyTypes`](https://www.typescriptlang.org/tsconfig/exactOptionalPropertyTypes.html)。
> - **分配式条件类型**：[Conditional Types](https://www.typescriptlang.org/docs/handbook/2/conditional-types.html)（Distributive Conditional Types 一节）。
> - **ThisType 与上下文类型**（“对象字面量方法里的 this 怎样获得类型”）：[Utility Types: ThisType](https://www.typescriptlang.org/docs/handbook/utility-types.html)、[Contextual Typing](https://www.typescriptlang.org/docs/handbook/type-inference.html#contextual-typing)。
>
> 来源核对日期：2026-11-12。原稿示例以 TypeScript 5.7.2 在 `strict`、`noUncheckedIndexedAccess` 下检查；本章改用 r-104 数据后以同一版本重新编译并运行，编译期错误用 `@ts-expect-error` 逐条确认，`exactOptionalPropertyTypes` 的开关差异单独验证。
## 36. TypeScript 的两种装饰器模式有什么不同？

只给一个报表方法加日志，可以直接在方法开头写，或用[普通函数包装](#25.%20%E6%80%8E%E6%A0%B7%E5%8C%85%E8%A3%85%E4%B8%80%E4%B8%AA%E5%87%BD%E6%95%B0%E8%80%8C%E4%B8%8D%E5%BC%84%E4%B8%A2%E5%8F%82%E6%95%B0%E3%80%81this%20%E5%92%8C%E7%BB%93%E6%9E%9C%EF%BC%9F)保留参数与返回值。多个类的方法都要记日志时，前一种写法会到处重复，后一种还要逐个把包装后的函数接回方法。decorator (装饰器)把接线放到类定义里：在成员上写 `@名称`，类定义时调用装饰器，由返回值决定是否替换原方法。调用方的用法不变，开发时要核对编译器采用哪种装饰器模式、产物能否在目标环境加载。本章只比较两种模式的方法装饰器。

两种模式都给报表服务的 `loadRows("42")` 加一条调用日志。为了只比较装饰器，这个方法从接收者读取区域前缀 `Sales`，用合成的 `r-104` 结果代替网络读取，再返回 `Promise<string[]>`。上一章的泛型和显式 `this` 参数用来保住这个调用约定。

### 两种模式由什么区分？

| 模式 | 何时生效 | 方法装饰器收到什么 | 能力边界 |
| --- | --- | --- | --- |
| 新版（TypeScript 5.0 起的默认） | 有效配置**没有**启用 `experimentalDecorators` | 原方法函数和一个上下文对象；可以返回替代方法 | 不能装饰参数，不能用 `emitDecoratorMetadata`；各类成员的调用约定不同，例如字段装饰器的第一个参数是 `undefined` |
| 旧版（legacy） | 有效配置设置 `experimentalDecorators: true` | 原型（静态方法则是构造函数）、属性键和属性描述符 | 可以用参数装饰器；框架要读 TypeScript 生成的设计期类型元数据时，按框架要求启用 `emitDecoratorMetadata` 并加载 `reflect-metadata` |

表里辨认两种模式的线索是类定义时提供给装饰器的参数。TypeScript 的新版按 TC39 提案的调用约定实现，这份提案在 2026-11-17 核对时为 Stage 2.7。编译器选择了新版模式以后，仍需检查输出的 JavaScript 能否被目标运行时解析。

### 新版方法装饰器怎样保留原方法的签名？

先在新版模式下接入日志。类定义时，装饰器拿到原函数和方法名，返回包装函数。之后每次调用方法，才由包装函数记录日志，并把这次调用的接收者、实参和返回值接回原方法。

```typescript
function loggedMethod<This, Args extends unknown[], Return>(
  original: (this: This, ...args: Args) => Return,
  context: ClassMethodDecoratorContext<
    This,
    (this: This, ...args: Args) => Return
  >
) {
  const name = String(context.name);

  return function (this: This, ...args: Args): Return {
    console.log("报表方法调用：", name);
    return Reflect.apply(original, this, args);
  };
}

class ReportService {
  prefix = "Sales";

  @loggedMethod
  async loadRows(reportId: string): Promise<string[]> {
    return [`${this.prefix}: 报表 ${reportId}：r-104`];
  }
}

const service = new ReportService();
void service.loadRows("42").then(rows => console.log(rows));
// 先输出“报表方法调用： loadRows”
// Promise 履行后输出 ["Sales: 报表 42：r-104"]
```

按时间顺序看发生了什么：

1. **执行 `class ReportService` 定义时**，`@loggedMethod` 被调用，收到当前的 `loadRows` 函数和方法上下文。它返回的包装函数被安装为 `ReportService.prototype.loadRows`。
2. **`new ReportService()` 时**什么都不打印，装饰器已经在第 1 步跑完了。
3. **调用 `service.loadRows("42")` 时**进入包装函数：先记日志，再用同一个 `this` 和参数调用原方法，把原方法的返回值（这里是 Promise）原样交回。

对这次装饰，`This` 是 `ReportService`，`Args` 是 `[reportId: string]`，`Return` 是 `Promise<string[]>`。包装函数用同一组类型，所以既能以实例为 `this` 读出 `Sales`，也能把原方法返回的 Promise 交给调用方。

### 旧版方法装饰器为什么不能沿用同一签名？

开启 `experimentalDecorators` 后，仍用相同的 `loadRows` 输入与返回契约。装饰器拿到的是原型 `target`、键 `loadRows` 和它的属性描述符。原方法在 `descriptor.value`，把包装后的函数写回这一格即可。以下代码用旧版配置单独编译。

```typescript
function legacyLog(
  target: object,
  key: string | symbol,
  descriptor: PropertyDescriptor
) {
  const original = descriptor.value;
  descriptor.value = function (this: unknown, ...args: unknown[]) {
    console.log("旧版报表方法调用：", key);
    return Reflect.apply(original, this, args);
  };
}

class LegacyReportService {
  prefix = "Sales";

  @legacyLog
  async loadRows(reportId: string): Promise<string[]> {
    return [`${this.prefix}: 报表 ${reportId}：r-104`];
  }
}

void new LegacyReportService().loadRows("42").then(rows => console.log(rows));
// 先输出“旧版报表方法调用： loadRows”
// Promise 履行后输出 ["Sales: 报表 42：r-104"]
```

装饰器原地修改描述符，TypeScript 生成的旧版辅助代码会用它重新定义原型上的方法。调用时仍然先记一条日志，再调用原方法，得到和新版示例相同的结果。

两种签名的参数个数和含义完全不同：把 `loggedMethod` 放进旧版项目，它会把原型当成原方法；反过来，`legacyLog` 在新版项目里收不到描述符。许多已有框架依赖旧版约定，还可能用到参数装饰器或 `emitDecoratorMetadata`，迁移前要先确认框架支持哪种模式。

### 怎样判断项目用的是哪种模式？

看**实际编译这个文件的项目配置**，而不是随手打开的某个 `tsconfig.json`：

- 用 `tsc` 时，运行 `tsc -p path/to/tsconfig.json --showConfig`，查看合并 `extends` 之后的有效值。TypeScript 5.0 起，有效配置里 `experimentalDecorators: true` 表示旧版，否则是新版。
- 多配置仓库要选实际参与构建的那份配置。
- 如果另一个构建器（而不是 `tsc`）负责转换装饰器，还要检查它的配置。

最终要以构建产物为准。源码里的 `@` 不一定原样出现在输出的 JavaScript 里：编译器可能把它改写成运行时辅助代码，也可能保留语法。保留时，目标运行时必须支持装饰器语法及其语义。

> [!example] 实测：TypeScript 5.7.2 的输出与 Node.js v26.13.1
> 用 TypeScript 5.7.2 按新版模式编译上面的 `ReportService`：
> - `target: ES2022` 的输出没有 `@`，改写成 `__esDecorate` 等辅助代码，在 Node.js v26.13.1 上按正文顺序输出。
> - `target: ESNext` 的输出原样保留 `@loggedMethod`，Node.js v26.13.1 加载时报 `SyntaxError: Invalid or unexpected token`。
>
> 同一份源码能否运行，取决于输出目标和运行时，而不是源码本身。

> [!info] 版本说明
> 示例以 TypeScript 5.7.2 分别在无 `experimentalDecorators` 的新版模式和 `experimentalDecorators: true` 的旧版模式下严格编译。截至 2026-11-17，npm 上 TypeScript 的最新版本是 7.0.2（Go 原生实现的编译器）；本章示例未在 7.x 上运行，升级时应重新核对装饰器配置和输出产物。

### 装饰器之外还要核对什么

日志由包装后的方法在运行时写出，`This`、`Args` 和 `Return` 只在编译时维护签名。真实的 `loadRows` 仍要交付经过[运行时检查的报表数据](#34.%20TypeScript%20%E8%83%BD%E4%BF%9D%E8%AF%81%E4%BB%80%E4%B9%88%EF%BC%8C%E5%A4%96%E9%83%A8%E6%95%B0%E6%8D%AE%E5%8F%88%E8%AF%A5%E6%80%8E%E6%A0%B7%E9%AA%8C%E8%AF%81%EF%BC%9F)。若同一产物还要给不同环境加载，沿用前面的[语法与运行时支持检查](#32.%20%E7%94%A8%E4%B8%80%E4%B8%AA%E6%96%B0%20API%20%E4%B9%8B%E5%89%8D%EF%BC%8C%E6%80%8E%E6%A0%B7%E7%A1%AE%E8%AE%A4%E8%BF%90%E8%A1%8C%E6%97%B6%E7%9C%9F%E7%9A%84%E6%94%AF%E6%8C%81%EF%BC%9F)。至此可以把数据交回界面，接着看[一次用户操作怎样变成 React 更新](#37.%20React%20%E6%80%8E%E6%A0%B7%E6%8A%8A%E4%B8%80%E6%AC%A1%E7%94%A8%E6%88%B7%E6%93%8D%E4%BD%9C%E5%8F%98%E6%88%90%E7%95%8C%E9%9D%A2%E6%9B%B4%E6%96%B0%EF%BC%9F)。

> [!info]- 来源
> - **两种模式的差异、默认与配置**（“两种模式由什么区分”“新版方法装饰器”“旧版方法装饰器”）：[TypeScript 5.0 发布说明：Decorators](https://www.typescriptlang.org/docs/handbook/release-notes/typescript-5-0.html#decorators)（新版装饰器、与 `experimentalDecorators` 的差异、不支持参数装饰器与 `emitDecoratorMetadata`）；TSConfig [`experimentalDecorators`](https://www.typescriptlang.org/tsconfig/experimentalDecorators.html)、[`emitDecoratorMetadata`](https://www.typescriptlang.org/tsconfig/emitDecoratorMetadata.html)。
> - **提案阶段**（“两种模式由什么区分”）：[TC39 装饰器提案](https://github.com/tc39/proposal-decorators)、[TC39 提案阶段列表](https://github.com/tc39/proposals)，按 2026-11-17 核对为 Stage 2.7。
> - **编译与运行核对**（“怎样判断项目用的是哪种模式”的实测 callout）：原稿以 TypeScript 5.7.2 严格编译两种模式，`target: ES2022` 产物在 Node v26.13.0 运行；本章改用 `loadRows` 示例后以 TypeScript 5.7.2、Node v26.13.1 重新运行，并实测 `target: ESNext` 保留 `@` 且在该 Node 版本上报语法错误。TypeScript 最新版本 7.0.2 按 2026-11-17 的 npm 记录。
## 37. React 怎样把一次用户操作变成界面更新？

用户点了排序按钮，选中态、报表行和请求提示都要跟着变。逐个手改 DOM 时，点击和请求回调都得知道该改哪些节点。React 让组件用当前数据描述整块界面，再把需要的改动写进 DOM。本章从点击走到服务端回执，看看 React 在哪一步读状态、哪一步改 DOM，以及怎样认出迟到的回执。

**案例。** 打开 `/reports/42?sort=recent#summary` 后，页面已经拿到 May、April 两行。“最近优先”与“最早优先”用 `aria-pressed` 标出当前选中项。点“最早优先”，页面先把手头两行排成 April、May，再向服务端确认。这里假定两个排序包含同样的行。若用户在请求结束前点回“最近优先”，界面还要分清哪一次请求得到了确认。

这是一个页内排序原型。`sort` 暂存在组件里，地址只提供首屏输入，后面的路由章会让每次切换都进入 URL 和历史栈。数据和接口为合成示例，行为按 React 19.3 与 React DOM 19.3 核对。

### 一次点击走过哪几步

先只点一次“最早优先”（`oldest`）。处理器排入新排序和这次点击的请求编号 `1`。React 先 render (渲染计算) 得出界面，再 commit (提交) 改 DOM，浏览器随后找机会 paint (绘制)。用 Effect (副作用) 把已提交的选择同步给服务端。图里第一轮提交已经完成换序，第二轮提交才更新确认或失败提示。

~~~mermaid
%%{init: {"sequence": {"mirrorActors": false, "actorMargin": 30, "width": 130}}}%%
sequenceDiagram
  participant H as 事件处理器
  participant R as React render
  participant C as React commit
  participant B as 浏览器
  participant E as Effect
  Note over H: 用户点“最早优先”
  H->>R: 同一批排入<br/>sort = "oldest"<br/>requestId = 1
  Note over H: 处理器里的 sort<br/>仍是 "recent"
  Note over R: 调用组件<br/>派生 April、May<br/>提示“等待请求 #35;1”<br/>不发请求、不碰 DOM
  R->>C: DOM 需要改哪些地方
  Note over C: 写 aria-pressed<br/>调整已有行的顺序<br/>改提示文字
  par 浏览器绘制
    C-)B: DOM 已是新顺序
    Note over B: 之后的渲染机会<br/>样式、布局、绘制
  and Effect：与 paint 的先后不保证
    C->>E: commit 后运行 setup
    Note over E: fetchReports<br/>("oldest")<br/>等响应或失败
  end
  E->>R: 响应回调排入编号 1 的<br/>成功或失败结果
  Note over R,C: 再走一轮 render 和 commit<br/>显示“已确认”或报错
~~~

处理器、Effect 和响应回调都是应用提供的函数。图中处理器已排入 `"oldest"`，此时读到的 `sort` 为何仍是 `"recent"`？

### 处理器读到的是这一轮的状态快照

React 每次调用组件，组件都从那一轮的 state (状态) 读取值，并用这些值创建处理器。闭包让处理器稍后执行时仍能读到创建它的那一轮的值。调用 setter (状态更新函数) 会向 React 排入更新，供随后一次 render 使用。所以 `chooseSort` 调用 `setSort("oldest")` 后，这次调用栈里读到的 `sort` 仍是 `"recent"`。

同一个处理器连续调用两次 `setCount(count + 1)`，两次都基于快照里的 `0` 排入 `1`，结果是 `1`。要让每一步基于队列里上一步的结果，就传 updater (更新函数)：

~~~tsx
const [count, setCount] = useState(0);

function addFromSnapshot() {
  setCount(count + 1); // 排入 0 + 1
  setCount(count + 1); // 仍排入 0 + 1，结果是 1
}

function addFromQueue() {
  setCount(n => n + 1); // 0 → 1
  setCount(n => n + 1); // 1 → 2，结果是 2
}
~~~

本例的 `setRequestId(id => id + 1)` 用 updater，让编号从队列里的待处理值继续递增。

React 用 `Object.is` 比较新旧状态。传给 setter 的值与当前状态是同一个引用时，React 可以跳过这个组件及其子树的重新渲染。原地修改对象再把它传回 setter 就会撞上这一点：例如 lodash 的 `_.merge(cached, patch)` 返回的就是被改过的 `cached` 本身，`setReports(_.merge(cached, patch))` 交给 React 的引用没变，界面可能不更新，而共享这个对象的缓存和其他组件却已经看到了改动。更新状态时要建立新对象；哪些方法原地修改、怎样复制，见[复制一个对象到底复制了什么？](#23.%20%E5%A4%8D%E5%88%B6%E4%B8%80%E4%B8%AA%E5%AF%B9%E8%B1%A1%E5%88%B0%E5%BA%95%E5%A4%8D%E5%88%B6%E4%BA%86%E4%BB%80%E4%B9%88%EF%BC%9F)。`Object.is` 本身的规则见[JavaScript 的值有哪些类型，“相等”又有几种？](#18.%20JavaScript%20%E7%9A%84%E5%80%BC%E6%9C%89%E5%93%AA%E4%BA%9B%E7%B1%BB%E5%9E%8B%EF%BC%8C%E2%80%9C%E7%9B%B8%E7%AD%89%E2%80%9D%E5%8F%88%E6%9C%89%E5%87%A0%E7%A7%8D%EF%BC%9F)。

### render、commit 和 paint 是三件事

**是否调用组件、是否改 DOM、浏览器是否重新绘制，是三个独立的问题。** React 负责前两段，浏览器负责第三段。

**render** 是计算。React 调用组件，组件用父层传来的 props (属性) 和本轮 state 返回 JSX 元素描述。例如用 `sort` 算出按钮的 `aria-pressed`，再决定两行的顺序。一次还未提交的 render 可能被暂停、重来或放弃，所以这一段只做纯计算，发请求和写 DOM 要放到其他阶段。

> [!info]- JSX 怎样变成描述
> 构建工具把 JSX 编译成 `react/jsx-runtime` 的调用，经典转换使用 `React.createElement`。两种写法都会产生 React 可用来协调的元素描述。

render 时 React 还要做 reconciliation (协调)：把新描述和上一次的描述逐个对应起来，算出哪些宿主节点要新建、移动、更新或删除。对应规则由树中位置、元素类型和 `key` 决定，见下一节。

**commit** 是写入。React 把协调出的必要改动应用到宿主树（浏览器里就是 DOM）。一个 setter 不等于一次 DOM 修改：新旧描述相同，React 就不改 DOM。

**paint** 是浏览器的事。commit 结束时 DOM 已经是新顺序，用户看到它却要等之后的渲染机会。React 的 setter、render 次数和浏览器帧之间没有一一对应。浏览器怎样安排渲染机会，见[事件循环怎样安排任务、微任务和渲染？](#2.%20%E4%BA%8B%E4%BB%B6%E5%BE%AA%E7%8E%AF%E6%80%8E%E6%A0%B7%E5%AE%89%E6%8E%92%E4%BB%BB%E5%8A%A1%E3%80%81%E5%BE%AE%E4%BB%BB%E5%8A%A1%E5%92%8C%E6%B8%B2%E6%9F%93%EF%BC%9F)；DOM 改动后浏览器重做了哪些工作，见[DOM 改动后浏览器重做了什么？](#5.%20DOM%20%E6%94%B9%E5%8A%A8%E5%90%8E%E6%B5%8F%E8%A7%88%E5%99%A8%E9%87%8D%E5%81%9A%E4%BA%86%E4%BB%80%E4%B9%88%EF%BC%8C%E8%AF%BB%E5%87%A0%E4%BD%95%E5%80%BC%E4%B8%BA%E4%BB%80%E4%B9%88%E4%BC%9A%E5%8D%A1%E4%BD%8F%E8%84%9A%E6%9C%AC%EF%BC%9F)。

#### 批处理：同一批更新一起提交

React 把多个状态更新合起来处理，这叫 batching (批处理)。本例的点击处理器同时排入 `sort` 和 `requestId`，两项会一起进入同一次提交，界面无需经过“排序变了、编号还没变”的中间状态。处理器仍读原快照。即使计算被重做，或浏览器把多次改动合到一帧，这个例子里的两项更新也会一起生效。

> [!info] 版本差异：批处理的范围
> 用 `ReactDOM.render` 挂载的旧应用会合并 React 点击处理器里的更新，但 Promise 回调里先改列表、再改提示，可能分两轮提交。React 18 起，`createRoot` 创建的根也会批处理同一 Promise 回调、定时器或原生事件处理器里的更新。若第三方集成必须在同一回调里立即读到更新后的 DOM，可用 `flushSync`。React 19 已移除 `ReactDOM.render`。

### key 决定状态属于谁

协调时，React 要确定哪一项新描述可以继续使用原来的组件状态。默认按它在父节点下的位置和组件类型对应。列表里的兄弟项会换位，可以给出 `key`，让同一父节点下类型和 key 都相同的项继续使用原状态。组件类型改变或组件从树里移除时，那份状态随之销毁。组件保留之后，React 再按它的新旧输出决定哪些 DOM 节点可以复用。

完全静态的列表上，位置可以作为身份。报表会重排和插入，原位置可能显示另一条记录。设想每行有一个保存局部输入的 `ReportRow` 组件。下图在列表顶部插入草稿，比较 `key={index}` 和 `key={report.id}` 时，每份输入会跟着哪个组件走。

![头插草稿时，下标 key 让两份输入留在原来的位置，报表 ID key 让输入随 May 和 April 移动](../../frontend/ui-state/resources/react-list-key-state-on-insert.svg)

把 `key` 写在 `map()` 直接返回的项上。有行组件时写 `<ReportRow key={report.id} … />`，本章的代码直接返回 `<li key={report.id}>`。key 只需在同一列表的兄弟之间唯一且稳定。下标作 key 时，焦点与未受控值也可能关联到另一行。草稿可在创建它的处理器里生成一次 ID（例如 `draft:${crypto.randomUUID()}`），每次 render 都生成则会使该行重新挂载。

**换 key 就是有意重置。** 同一位置上的组件换了 `key`，React 会销毁旧组件、挂载新组件，所有 state 从头初始化。这是丢弃一整块状态的标准做法：切换账户时写 `<ReportsPage key={accountId} … />`，旧账户的成功数据、等待状态和失败记录就不会留到新账户下。反过来，组件一旦被卸载（例如路由离开了整个列表），key 也保不住其中的状态，需要由更高层的所有者保存，见[一份界面状态该由谁持有？](#39.%20%E4%B8%80%E4%BB%BD%E7%95%8C%E9%9D%A2%E7%8A%B6%E6%80%81%E8%AF%A5%E7%94%B1%E8%B0%81%E6%8C%81%E6%9C%89%EF%BC%9F)。

> [!info]- 实例：ahooks `useDynamicList` 在开发 StrictMode 下的 key 漂移（ahooks v3.11.0，React 19.3.1 本地实测）
> 直接用业务 ID 管身份时，应用还要自己实现插入、删除和移动。若多处编辑列表共用这些操作，可以把数组更新交给一个 Hook，并另外保留每条数据的业务标识。
>
> `useDynamicList` 管理可增删的列表，文档把它的 `getKey(index)` 描述为可保持列表项身份的 key。但在 React 19.3.1 开发 StrictMode 下，初始化和 `insert(0, draft)` 都会让其内部 key ref 重复递增：插入前是 `[May:2, April:3]`，插入后是 `[Draft:5, May:4, April:2]`，May 和 April 的 key 都变了。这是该版本组合下的实测结果，不是 React 的 key 契约。维护依赖 `getKey` 的代码时，应在实际版本和 StrictMode 配置下测试插入、移动和重置；新代码直接用业务 ID 和一次生成的草稿 ID 更稳。同一 Hook 的 `merge(index, items)` 是在指定位置插入多项，不是 lodash 式的对象深合并；`sortList` 只剔除 `null` 和 `undefined`，保留 `0`、`false` 和空字符串。

### 事件、render、Effect 各放什么

三类工作各有位置：

- **由用户这次动作直接触发的一次性工作，放在事件处理器里。** 本例记录新的排序选择和请求编号。
- **能从 props 和 state 算出来的值，在 render 里算。** 本例从 `lastSuccess.reports` 和当前 `sort` 派生可见行。把派生结果再存进一份 state、用 Effect 去同步，会多一轮不必要的更新，还可能短暂显示不一致的中间态。
- **需要跟着已提交界面去同步外部系统的工作，放进 Effect。** 本例按已提交的排序向服务端读取数据。订阅、连接、计时器也属于这一类。

组件把选择 `sort`、本轮请求编号 `requestId`、上次成功结果 `lastSuccess` 和上次失败记录 `lastFailure` 分开保存。编号 `0` 代表路由已交付的首屏结果，随后每换一次排序，编号加一。下方依次接起处理器、Effect、派生值和 JSX。类型、排序函数和首屏输入在折叠块里。

> [!info]- 类型、排序函数与首屏数据
>
> ~~~tsx
> import { useEffect, useState } from "react";
>
> type SortOrder = "recent" | "oldest";
> type Report = { id: string; period: string; periodStart: string; title: string };
> type FetchReports = (sort: SortOrder) => Promise<Report[]>;
> type SuccessfulRequest = { requestId: number; sort: SortOrder; reports: Report[] };
> type FailedRequest = { requestId: number; sort: SortOrder };
>
> const initialReports: Report[] = [
>   { id: "r-104", period: "May", periodStart: "2026-05-01", title: "May report" },
>   { id: "r-103", period: "April", periodStart: "2026-04-01", title: "April report" }
> ];
>
> // periodStart 固定为 YYYY-MM-DD，可按字符串比较；period 只作显示标签。
> // 复制后排序，不改写上游数组。
> function sortReports(reports: Report[], sort: SortOrder): Report[] {
>   return [...reports].sort((a, b) => {
>     const order = a.periodStart.localeCompare(b.periodStart);
>     return sort === "recent" ? -order : order;
>   });
> }
> ~~~

~~~tsx
function ReportsPage({
  initialSort,
  initialReports,
  fetchReports
}: {
  initialSort: SortOrder;
  initialReports: Report[];
  fetchReports: FetchReports;
}) {
  const [sort, setSort] = useState(initialSort);
  const [requestId, setRequestId] = useState(0);
  const [lastSuccess, setLastSuccess] = useState<SuccessfulRequest>({
    requestId: 0,
    sort: initialSort,
    reports: initialReports
  });
  const [lastFailure, setLastFailure] = useState<FailedRequest | null>(null);

  function chooseSort(nextSort: SortOrder) {
    if (nextSort === sort) return;
    setSort(nextSort);
    setRequestId(id => id + 1);
  }
  // 下接 Effect、派生值和 JSX
~~~

处理器只排入新选择和新编号，既没有发请求，也没有直接挪动列表节点。路由以 `<ReportsPage initialSort="recent" initialReports={initialReports} fetchReports={fetchReports} />` 传入首屏输入；`useState` 只在首次挂载时读取这两个初始值，之后再改这两个 prop 不会重置状态，原因和处理办法见[一份界面状态该由谁持有？](#39.%20%E4%B8%80%E4%BB%BD%E7%95%8C%E9%9D%A2%E7%8A%B6%E6%80%81%E8%AF%A5%E7%94%B1%E8%B0%81%E6%8C%81%E6%9C%89%EF%BC%9F)。

### Effect 怎样跟随已提交的选择，又怎样拒绝过期结果

#### Effect 的生命周期

即便排序来自父层或导航而非点击，组件也需要为当前已提交的选择取数。React 在 commit 后调用 Effect 的 setup (建立函数)。如果依赖变了，先调用上次 setup 返回的 cleanup (清理函数)，再用新值建立下一次 Effect。卸载时也会调用最后一次 cleanup。依赖数组列出 setup 读取的响应式值，例如 props、state 和组件体内声明的变量或函数，React 用 `Object.is` 逐个比较。

本例依赖 `sort`、`requestId` 和 `fetchReports`。`fetchReports` 在依赖里，所以路由要传入一个稳定的函数；若父组件每轮 render 都新建这个函数，Effect 会把它当作依赖变化而重新请求。`fetchReports` 内部若读取原始 JSON，应先在数据边界校验形状，而不是只靠 TypeScript 类型断言，见[TypeScript 能保证什么，外部数据又该怎样验证？](#34.%20TypeScript%20%E8%83%BD%E4%BF%9D%E8%AF%81%E4%BB%80%E4%B9%88%EF%BC%8C%E5%A4%96%E9%83%A8%E6%95%B0%E6%8D%AE%E5%8F%88%E8%AF%A5%E6%80%8E%E6%A0%B7%E9%AA%8C%E8%AF%81%EF%BC%9F)。

React 不保证 Effect 总在浏览器绘制之后运行：由点击等交互引起的 Effect 可能在 paint 之前运行，其他更新通常让浏览器先绘制。需要在绘制前测量或调整 DOM 时，用 `useLayoutEffect`；本例只是发请求，不依赖精确的帧时机。

#### 用请求编号和清理标记守住结果

用户可能从 recent 切到 oldest，再切回 recent。仅凭排序值，会把首屏的 recent 和第二次选择的 recent 当成同一轮确认。每轮 setup 捕获当轮的 `requestId` 和 `sort`，用这两个值标记结果。局部变量 `ignore` 由该次 setup 的回调和 cleanup 共享，记录这一轮是否已被清理。首屏编号为 `0`，已有路由数据，直接跳过。

~~~tsx
  useEffect(() => {
    if (requestId === 0) return;

    let ignore = false;
    const currentRequestId = requestId;

    fetchReports(sort).then(
      reports => {
        if (!ignore) setLastSuccess({ requestId: currentRequestId, sort, reports });
      },
      () => {
        if (!ignore) setLastFailure({ requestId: currentRequestId, sort });
      }
    );

    return () => {
      ignore = true;
    };
  }, [sort, requestId, fetchReports]);
~~~

`ignore` 决定回调能否写入状态，结果上的编号指明它属于哪一次选择。

请求 `1`（oldest）发出后，用户又点“最近优先”。在本例的 `createRoot` 中，点击处理器直接排入状态更新。从写入 DOM 到发出请求 `2` 的三步在同一个调用栈内执行，图中用浅蓝色框出这一段。请求 `1` 的回调可以在这段之前或之后运行。

~~~mermaid
%%{init: {"sequence": {"mirrorActors": false, "actorMargin": 44, "width": 112, "noteMargin": 14}}}%%
sequenceDiagram
  participant E1 as Effect 1
  participant R as React
  participant E2 as Effect 2
  Note over E1: 请求 1（oldest）<br/>已发出
  Note over E1,E2: 第二次点击排入 recent（编号 2）
  alt
    E1->>R: 旧回调执行，ignore 为 false<br/>排入编号 1 的成功结果
    rect rgba(76, 120, 168, 0.12)
      Note over R: 提交 recent（编号 2）<br/>May、April，等待请求 2
      R->>E1: cleanup，ignore = true
      R->>E2: setup，发请求 2
    end
  else
    rect rgba(76, 120, 168, 0.12)
      Note over R: 提交 recent（编号 2）<br/>May、April，等待请求 2
      R->>E1: cleanup，ignore = true
      R->>E2: setup，发请求 2
    end
    Note over E1: 旧回调执行<br/>ignore 为 true，丢弃结果
  end
~~~

> [!info] React 19.3.1 实测
> 用 `useLayoutEffect` 在第二次点击写入 DOM 后履行请求 `1` 的 Promise。履行会把回调排入微任务队列。开发版和生产版都在当前调用栈里执行 `cleanup 1`、`setup 2`，随后旧回调才运行。把第二次的两个 setter 移进 `setTimeout` 后，实测旧回调可以落在 DOM 写入与 cleanup 之间。

清理前排入的成功结果可以填充列表，行仍按当前选择排序。清理前排入的失败只更新 `lastFailure`。这两种结果都带编号 `1`，所以界面继续等待编号 `2`。

`ignore` 只约束回调，网络传输仍可继续。要停止正在传输的请求，可以把 `AbortSignal` 传给 `fetch` 并在 cleanup 中中止。服务端已经执行的操作仍然有效。[取消、超时和并发上限各自停得住什么？](#28.%20%E5%8F%96%E6%B6%88%E3%80%81%E8%B6%85%E6%97%B6%E5%92%8C%E5%B9%B6%E5%8F%91%E4%B8%8A%E9%99%90%E5%90%84%E8%87%AA%E5%81%9C%E5%BE%97%E4%BD%8F%E4%BB%80%E4%B9%88%EF%BC%9F)

编号只区分同一批数据的读取轮次。换账户时，如果只增编号，`lastSuccess.reports` 仍可能显示上个账户的行。此时让组件用 `key={accountId}` 重挂，从新的首屏数据开始。查询缓存和编辑会话也会核对身份，但各自认领的是缓存格或一次提交。[异步结果按身份归属](#%E5%BC%82%E6%AD%A5%E7%BB%93%E6%9E%9C%E6%8C%89%E8%BA%AB%E4%BB%BD%E5%BD%92%E5%B1%9E)

### 成功和失败分开存，界面才说得清

本例把最近一次成功的数据和最近一次失败分开存。这样当前请求失败时，列表仍有可显示的数据，提示又能说明这份数据还没被本次请求确认。每轮 render 从状态算出三个值：

~~~tsx
  const requestConfirmed =
    lastSuccess.requestId === requestId && lastSuccess.sort === sort;
  const requestFailed =
    lastFailure !== null &&
    lastFailure.requestId === requestId &&
    lastFailure.sort === sort;
  const visibleReports = sortReports(lastSuccess.reports, sort);
~~~

| 当前状态 | 提示 | 列表数据 |
| --- | --- | --- |
| 有与当前编号和排序匹配的失败 | `role="alert"`：当前请求失败 | 最近成功的数据，按当前选择排序 |
| 否则，成功结果与当前编号和排序匹配 | `role="status"`：已加载首屏报表，或服务端已确认本次请求 | 本轮确认的数据 |
| 其余情况 | `role="status"`：等待当前请求 | 最近成功的数据，按当前选择排序 |

这里的判断顺序是先看当前请求是否失败，再看成功编号是否匹配，最后才显示等待。首屏 `requestId=0` 时，`lastSuccess` 来自路由，直接命中成功一行。

> [!example]- 组件的 JSX 部分（接在上面的派生值之后）
>
> ~~~tsx
>   return (
>     <section>
>       <div role="group" aria-label="报表排序">
>         <button type="button" aria-pressed={sort === "recent"} onClick={() => chooseSort("recent")}>
>           最近优先
>         </button>
>         <button type="button" aria-pressed={sort === "oldest"} onClick={() => chooseSort("oldest")}>
>           最早优先
>         </button>
>       </div>
>
>       {requestFailed ? (
>         <p role="alert">
>           {`当前选择：${sort}；请求 #${requestId} 失败。仍显示上次成功（${lastSuccess.sort}）的数据，并按当前选择排序。`}
>         </p>
>       ) : requestConfirmed ? (
>         <p role="status">
>           {requestId === 0 ? "已加载首屏报表。" : `服务端已确认当前选择：${sort}（请求 #${requestId}）。`}
>         </p>
>       ) : (
>         <p role="status">
>           {`当前选择：${sort}；等待请求 #${requestId}。下方是上次成功（${lastSuccess.sort}）的数据，已按当前选择排序。`}
>         </p>
>       )}
>
>       <ol>
>         {visibleReports.map(report => (
>           <li key={report.id}>{report.period} — {report.title}</li>
>         ))}
>       </ol>
>     </section>
>   );
> }
> ~~~

### StrictMode 在开发环境里故意多调用一次

只挂载一次只能看到订阅建立。组件若在重建后收到两次通知，可能是上次的订阅没清掉。可以测试卸载再挂载，也可以让 React 在开发环境重跑一次建立和清理。

根组件包在 `StrictMode` (严格模式)里时，React 在开发环境做两类额外调用，用来暴露不纯的代码：

- **组件函数、`useState` 初始化函数和 updater 各多调用一次**，结果丢弃其中一次。render 若有副作用（例如改了外部对象），重复调用会让问题显形。
- **每个 Effect 在首次挂载时多走一遍 setup → cleanup**，再正式 setup。cleanup 若没能撤销 setup 的工作（例如没退订、没清计时器），这一步会暴露出来。

生产环境不做这些额外调用。本例初次挂载时 `requestId=0` 直接返回，既不发请求也没有 cleanup；之后每次排序都会建立带 cleanup 的 Effect。首次加载时不可逆的动作（例如写入一条不该重复的记录）不应放在挂载 Effect 里，ahooks 的 `useMount` 这类封装也只是 Effect 的建立与清理，同样会被 StrictMode 多跑一遍。

### 长期回调怎样读到最新值

排序请求需要记住发起时的值，长连接里的通知却可能要用收到消息时的主题。普通闭包会一直读建立连接时的主题，把主题加进依赖又会在换主题时重连。报表 ID 仍应决定何时重连，通知用的主题则可以在调用时读。常见做法是用 ref 保存一个跨 render 存在的可变容器，给回调从 `ref.current` 读取。值在哪个阶段写进去，决定回调读到的是计算中的值还是已提交的值。

> [!info] 实例：ahooks `useLatest` 与 `useMemoizedFn`（ahooks v3.11.0）
> `useLatest(value)` 返回一个 ref，实现是在每次 render 期间直接执行 `ref.current = value`。`useMemoizedFn(fn)` 返回一个身份稳定的包装函数，同样在 render 期间把新的 `fn` 写进内部 ref；它解决的是函数身份变化的问题，`useLatest` 解决的是读值的问题。

React 要求不要在 render 中读写 ref，原因就在 render 和 commit 的分离：并发渲染下，一次 render 可能被中断并最终放弃，而 render 期间写进 ref 的值已经留下了。回调随后读到的可能是一个从未提交到屏幕上的值。所以 `useLatest` 给的是“最近一次 render 的值”，不是“最近一次已提交的值”；`useMemoizedFn` 调用的也可能是被放弃那轮 render 的函数体。这个结论是从实现代码和 React 的渲染规则推出来的。

如果这段逻辑只在 Effect 里调用，React 19.2 起可以用 `useEffectEvent`：它返回的函数在调用时读取最新已提交的 props 和 state，又不必列进 Effect 依赖，不会让连接、订阅等 Effect 因此重建。它的边界很窄：只能在定义它的组件或自定义 Hook 里、由本地 Effect 或另一个 Effect Event 调用；不能当普通点击回调，不能传给子组件，也不能用来隐藏本该声明的依赖。它的函数身份每轮 render 都会变，不要放进依赖数组。事件处理器本来就在每轮 render 里重新创建，直接读当轮的快照即可，不需要这类工具。

### 类组件的生命周期对照

维护旧代码时会遇到 class component (类组件)。它的 `render()` 同样必须是纯计算。`componentDidMount` 和 `componentDidUpdate` 在 DOM 提交后运行，可用来同步外部系统；`componentWillUnmount` 负责清理；需要在 DOM 更新前读取布局快照（例如滚动位置）时用 `getSnapshotBeforeUpdate`，它的返回值作为第三个参数交给 `componentDidUpdate`。这些方法帮助判断代码处在哪个阶段，但不与函数组件的 Effect 一一对应：一个 Effect 把建立和清理写在一起，按依赖变化成对运行，而类组件要把同一件事拆到挂载、更新、卸载三个方法里自己对齐。React 仍支持类组件，新组件通常写成函数组件。错误边界目前仍只能用类组件实现，见[错误发生在哪里，决定了谁能接住它？](#46.%20%E9%94%99%E8%AF%AF%E5%8F%91%E7%94%9F%E5%9C%A8%E5%93%AA%E9%87%8C%EF%BC%8C%E5%86%B3%E5%AE%9A%E4%BA%86%E8%B0%81%E8%83%BD%E6%8E%A5%E4%BD%8F%E5%AE%83%EF%BC%9F)。

### sort 之外的状态该放在哪？

这次排序有两个可分开看的结果：列表在 DOM 里换位时，May 和 April 仍各有自己的身份；网络响应到达时，请求编号决定它能否确认当前选择。先看[三种框架怎样实现同一次换序](#38.%20%E8%99%9A%E6%8B%9F%20DOM%20%E5%88%B0%E5%BA%95%E5%A3%B0%E6%98%8E%E4%BA%86%E4%BB%80%E4%B9%88%EF%BC%8C%E6%A1%86%E6%9E%B6%E8%AF%A5%E6%80%8E%E6%A0%B7%E9%80%89%EF%BC%9F)，再决定完整报表页里的排序、行数据、勾选和草稿该放在哪里。[一份界面状态该由谁持有？](#39.%20%E4%B8%80%E4%BB%BD%E7%95%8C%E9%9D%A2%E7%8A%B6%E6%80%81%E8%AF%A5%E7%94%B1%E8%B0%81%E6%8C%81%E6%9C%89%EF%BC%9F)

> [!info]- 来源
>
> - 状态快照、setter 请求下一轮 render、updater 按队列计算、`Object.is` 相同时跳过渲染（“处理器读到的是这一轮的状态快照”）：[State as a Snapshot](https://react.dev/learn/state-as-a-snapshot)、[Queueing a Series of State Updates](https://react.dev/learn/queueing-a-series-of-state-updates)、[`useState`](https://react.dev/reference/react/useState)，React 19.3 文档，核对 2026-11-12。
> - `_.merge` 原地修改并返回目标对象（同上节 lodash 例）：[Lodash 4.18.1 API 文档](https://github.com/lodash/lodash/blob/4.18.1/doc/README.md)，核对 2026-11-12。
> - render/commit 分工、render 纯净、组件调用不必对应 DOM 改动、浏览器绘制是之后的一步（“render、commit 和 paint 是三件事”）：[Render and Commit](https://react.dev/learn/render-and-commit)、[Keeping Components Pure](https://react.dev/learn/keeping-components-pure)，React 19.3 文档。
> - 并发 render 可中断、恢复、放弃并整树提交；自动批处理；`createRoot` 与旧 `ReactDOM.render` 的边界（“批处理”）：[React v18 — What Is Concurrent React?](https://react.dev/blog/2022/03/29/react-v18#what-is-concurrent-react)、[React v18 — Automatic Batching](https://react.dev/blog/2022/03/29/react-v18#new-feature-automatic-batching)、[How to Upgrade to React 18 — Client Rendering APIs](https://react.dev/blog/2022/03/08/react-18-upgrade-guide#updates-to-client-rendering-apis)，React 团队。
> - 确实要在同一个回调里立即读到真实 DOM 时的同步提交及其代价见 [React — flushSync](https://react.dev/reference/react-dom/flushSync)。
> - JSX 自动与经典转换：[Introducing the New JSX Transform](https://react.dev/blog/2020/09/22/introducing-the-new-jsx-transform)，React 团队，2020-09-22。
> - 位置、类型与 key 决定状态保留，换 key 重置状态（“key 决定状态属于谁”）：[Preserving and Resetting State](https://react.dev/learn/preserving-and-resetting-state)（含 Option 2: Resetting state with a key）、[Rendering Lists — Keeping list items in order with key](https://react.dev/learn/rendering-lists#keeping-list-items-in-order-with-key)，React 19.3 文档。
> - `useDynamicList` 的 key 契约、操作与 `sortList`（`useDynamicList` 实例）：[useDynamicList](https://ahooks.js.org/hooks/use-dynamic-list/)、[v3.11.0 源码](https://github.com/alibaba/hooks/blob/v3.11.0/packages/hooks/src/useDynamicList/index.ts)、[v3.11.0 release](https://github.com/alibaba/hooks/releases/tag/v3.11.0)；开发 StrictMode 下的 key 漂移是 2026-11-12 以 React 19.3.1、ahooks 3.11.0、jsdom 26.1.0 的本地重放结果，不作为通用 API 语义。
> - Effect 与事件的触发来源、依赖比较、cleanup 再 setup、Effect 相对 paint 的时序、忽略过期 fetch 结果的模式（“Effect 怎样跟随已提交的选择”）：[Synchronizing with Effects](https://react.dev/learn/synchronizing-with-effects)、[You Might Not Need an Effect](https://react.dev/learn/you-might-not-need-an-effect)、[`useEffect`](https://react.dev/reference/react/useEffect)、[`useLayoutEffect`](https://react.dev/reference/react/useLayoutEffect)，React 19.3 文档。
> - 反选时序图中的直接点击与定时器对照于 2026-12-03 在无头 Chrome 158 中用 React、React DOM 19.3.1 实测。React 工作组也说明了离散事件的 Effect 时机。[Timing of useEffect caused by discrete inputs](https://github.com/reactwg/react-18/discussions/128)
> - StrictMode 的开发期额外 render 与 Effect setup/cleanup（“StrictMode”）：[StrictMode](https://react.dev/reference/react/StrictMode)，React 19.3 文档；`useMount`/`useUnmount` 的用途：[useMount](https://ahooks.js.org/hooks/use-mount/)、[useUnmount](https://ahooks.js.org/hooks/use-unmount/)，核对 2026-11-06。
> - `useLatest`、`useMemoizedFn` 在 render 期写 ref（“长期回调怎样读到最新值”）：[v3.11.0 useLatest](https://github.com/alibaba/hooks/blob/v3.11.0/packages/hooks/src/useLatest/index.ts)、[v3.11.0 useMemoizedFn](https://github.com/alibaba/hooks/blob/v3.11.0/packages/hooks/src/useMemoizedFn/index.ts)；不在 render 中读写 ref：[`useRef` caveats](https://react.dev/reference/react/useRef#caveats)；Effect Event 读最新已提交值与调用边界：[`useEffectEvent`](https://react.dev/reference/react/useEffectEvent)、[React 19.2](https://react.dev/blog/2025/10/01/react-19-2)，核对 2026-11-12。
> - 类组件 `render`、mount/update/unmount 生命周期与 `getSnapshotBeforeUpdate`（“类组件的生命周期对照”）：[Component](https://react.dev/reference/react/Component)，React 19.3 文档。
> - 当前 React 文档版本：[Versions](https://react.dev/versions)，React 19.3，核对 2026-11-12。
## 38. 虚拟 DOM 到底声明了什么，框架该怎样选？

上章用 React 把 May 和 April 对应到换序后的列表。本章让三种框架处理同一份新数组，看看它们各自何时计算 DOM 改动，以及 May 的草稿怎样留在原来的行上。再用这次换序划定测量范围，判断换框架能改变报表页的哪一段工作。

**案例。** 初始的 `/reports/42?sort=recent#summary` 显示 May、April。上章在组件里自行排序，这次固定输入，让框架都从路由已经交付的 `[April, May]` 开始。接下来比较的耗时起点是数组到达列表组件的时刻。React 按 19.3、Vue 按 Vue 3 官方指南、Svelte 按 Svelte 5 文档核对（2026-11-13）。

### 界面描述不是 DOM 的副本

只有两条静态记录时，直接按 ID 找节点、按新顺序移动它们就够了，见[移动已有节点](#%E7%A7%BB%E5%8A%A8%E5%B7%B2%E6%9C%89%E8%8A%82%E7%82%B9%EF%BC%9A%E6%8A%8A%E6%8A%A5%E8%A1%A8%E9%87%8D%E6%8E%92%E6%88%90%20April%E3%80%81May)。当排序同时改变按钮状态、提示和列表，手写代码要在每条更新路径里分别保持这些 DOM 状态一致。框架让组件从当前状态描述这些结果，节点创建、复用和移动由框架负责。组件和渲染器自身也要运行。

virtual DOM (虚拟 DOM) 是在应用状态和真实节点之间保留一份元素描述的做法。应用声明界面的结果，渲染器比较前后的描述，再写入必要的 DOM 改动。不同框架把计算放在不同阶段：

- **React** 的组件 render 产生 element (元素)，是描述“这里应该有什么”的普通对象。
- **Vue** 的模板被编译成渲染函数，运行时产生 VNode (virtual node，虚拟节点)，同样是交给渲染器的描述。
- **Svelte** 没有这类运行时描述。编译器把组件转换成 JavaScript 模块，模块里的更新代码在状态变化时直接操作 DOM。

例如元素描述只需写“这里有一行 May”，渲染器根据上次结果决定是否复用现有节点。组件再次计算但结果相同时，DOM 写入这一步可以省下。实际耗时要分别看计算、写入和后续的浏览器绘制。[render、commit 和 paint 是三件事](#render%E3%80%81commit%20%E5%92%8C%20paint%20%E6%98%AF%E4%B8%89%E4%BB%B6%E4%BA%8B)

### 同一次换序：三种框架怎样保住 May 的草稿

列表排序把两件事放在一起考验：数据顺序变了，条目身份没变。May 从第一位移到第二位，它的 `id` 仍是 `r-104`。三种框架都要求给列表项一个身份键，让它按身份而不是按位置对应前后两次输出。

为了单独观察换序，从同一个初态出发。列表保持挂载，May 行的输入框内已有 `May draft`，焦点也在其中。用脚本替换数组，避免鼠标点击先让焦点离开输入框。检查换序后的两件事：草稿是否仍属于 May，焦点是否仍在它原来的输入框。前者检验行身份，后者还要在浏览器里实测。

#### React：元素 key 把 May 对应到新位置

React 用新数组重新计算一组 element。`key={report.id}` 让协调器在同一个父列表下，把旧的 May 对应到第二位的 May。行组件和其输出结构都保持时，React 可以移动原来的 `<li>`，其中的输入框随行复用。下面的浏览器验证会单独检查焦点。

~~~jsx
reports.map(report => <ReportRow key={report.id} report={report} />)
~~~

把 `key` 换成数组下标，第一位上原属 May 的输入框会被 April 复用，草稿和焦点留在第一个位置。[列表的 `key` 怎样保住行身份](#key%20%E5%86%B3%E5%AE%9A%E7%8A%B6%E6%80%81%E5%B1%9E%E4%BA%8E%E8%B0%81)

路由是否把导航标为可延后的更新，影响 React 何时计算这组元素。优先级与行身份可以分开看。[昂贵更新时，怎样让输入保持即时？](#45.%20%E6%98%82%E8%B4%B5%E6%9B%B4%E6%96%B0%E6%97%B6%EF%BC%8C%E6%80%8E%E6%A0%B7%E8%AE%A9%E8%BE%93%E5%85%A5%E4%BF%9D%E6%8C%81%E5%8D%B3%E6%97%B6%EF%BC%9F)

#### Vue：依赖变化触发重新渲染，再按 key 移动旧行

每次从头计算运行时描述，渲染器可能还要检查没有变化的节点。模板编译时已经能看出固定标题不会随列表变化，却还不知道下一批行的顺序。Vue 保留 VNode 供运行时协调，只对可静态分析的部分提前标记。需要由 JavaScript 动态决定结构时，也可直接写 render 函数。

组件上次渲染时读过响应式的 `reports`，Vue 据此记住它依赖这批数据。数组被替换后，模板生成新的 VNode 列表。编译器事先给动态绑定加上 patch flags (更新标记)，渲染器就能跳过已经知道固定的部分。行顺序仍要等运行时才知道。`v-for` 上的 `:key="report.id"` 让渲染器找到 May 的旧行，把它移到第二位。

~~~vue
<li v-for="report in reports" :key="report.id">
  <ReportRow :report="report" />
</li>
~~~

省略 key 时，Vue 默认按位置原地更新，第一位的输入状态会跟着被复用的位置。多次状态变化可以在 Vue 的下一次 DOM 更新中一起应用。

#### Svelte：编译出更新点，运行时按键重排

前两种方案在更新时都生成运行时描述。Svelte 把能在构建时确定的绑定编成更新语句。数组里这次实际有哪些行、它们排在哪，仍要到运行时才知道。

收到新数组时，受影响的模板块执行更新。对应关系写在 `#each` 块的括号里，也就是每行的 `report.id`。

~~~svelte
{#each reports as report (report.id)}
  <ReportRow {report} />
{/each}
~~~

带键的 `#each` 块在运行时按 `report.id` 对应各行，把 May 块从第一位移到第二位，而不是在第一位上改写内容。Svelte 不经过 VNode 描述和协调，但结果相同：DOM 顺序变为 April、May，草稿仍属于 May。

若还要让 Svelte 组件自行排序，可用 `$derived` 得到排序数组。它跟踪计算期间读取的状态，等依赖变化后在下次读取时重新计算。这里三种框架都直接接收排好的数组。

#### 探针证明了什么

一个独立的 React 浏览器探针确认了稳定 ID 作 key 和下标作 key 的差异：前者让 May 的输入值、同一个 DOM 节点和焦点都跟着 May，后者把它们留在第一个位置。Vue 和 Svelte 的文档说明带 key 的列表会按身份复用和移动条目，但没有在这两个框架里实测焦点。产品验收应在选定版本的真实浏览器里检查重排后 May 的输入值、DOM 节点和 `document.activeElement` (当前活动元素)。

三种模型的结论是同一个：**列表身份由你提供的键决定，与有没有虚拟 DOM 无关。** 键也只在列表子树持续挂载时起作用；路由若卸载了整个列表，草稿要由更高层的所有者保存。

### 写进 DOM 之后，框架管不到什么

三种框架都只负责把变化写进 DOM。写入之后，浏览器仍要计算样式、布局、绘制和合成。小列表换序若伴随复杂样式，瓶颈可能在浏览器；巨大列表即使框架本身计算很少，也可能因为真的创建了成千上万个节点而变慢。框架的更新次数、组件函数调用次数、DOM 写入次数和用户看到新画面的时刻是四个不同的量，不能用其中一个推断整个页面的体验。

所以先在目标设备上测出时间花在哪，再看换框架能不能改变那一段：

| 时间主要花在 | 换渲染器能否改善 |
| --- | --- |
| 数据到达（请求、服务端查询、重复读取） | 不能；改渲染器不会缩短网络往返。 |
| 主线程计算（排序、筛选、格式化） | 通常应先优化算法、复用计算结果，或移到 Web Worker (网页工作线程)。 |
| 组件 render 工作 | 可能。可以先试把状态放到实际使用的子树，或在输入相同时跳过计算。 |
| 节点很多、布局或滚动慢 | 先减少实际挂载的节点，例如分页或只渲染可见区域，并测量焦点和滚动变化。 |
| 首屏或交互时序 | 看框架怎样先交付 HTML，再通过 hydration (水合) 让客户端代码接管已有页面的交互。 |

从症状找到证据的完整方法见[用户觉得慢时，怎样从指标走到证据？](#55.%20%E7%94%A8%E6%88%B7%E8%A7%89%E5%BE%97%E6%85%A2%E6%97%B6%EF%BC%8C%E6%80%8E%E6%A0%B7%E4%BB%8E%E6%8C%87%E6%A0%87%E8%B5%B0%E5%88%B0%E8%AF%81%E6%8D%AE%EF%BC%9F)；React 侧的测量见[React 渲染慢时，先改什么？](#57.%20React%20%E6%B8%B2%E6%9F%93%E6%85%A2%E6%97%B6%EF%BC%8C%E5%85%88%E6%94%B9%E4%BB%80%E4%B9%88%EF%BC%9F)；节点数量问题见[长列表的成本在哪里，分页和虚拟化各省掉什么？](#58.%20%E9%95%BF%E5%88%97%E8%A1%A8%E7%9A%84%E6%88%90%E6%9C%AC%E5%9C%A8%E5%93%AA%E9%87%8C%EF%BC%8C%E5%88%86%E9%A1%B5%E5%92%8C%E8%99%9A%E6%8B%9F%E5%8C%96%E5%90%84%E7%9C%81%E6%8E%89%E4%BB%80%E4%B9%88%EF%BC%9F)。

数组到达之前，切换中显示什么要由路由决定。客户端按 Back 时也可能先变地址，等数据到达才换行，这段等待应在产品路径里单独验证。[路由怎样把 URL 变成已提交的数据和界面？](#40.%20%E8%B7%AF%E7%94%B1%E6%80%8E%E6%A0%B7%E6%8A%8A%20URL%20%E5%8F%98%E6%88%90%E5%B7%B2%E6%8F%90%E4%BA%A4%E7%9A%84%E6%95%B0%E6%8D%AE%E5%92%8C%E7%95%8C%E9%9D%A2%EF%BC%9F)

### 选型：写下可验证的约束

把“虚拟 DOM 更快”“编译器没有运行时”换成可以逐条核对的约束：

| 约束 | 要核对的问题 |
| --- | --- |
| 首屏与服务端 | 报表是否必须在客户端脚本执行前就出现在 HTML 里？hydration 后要恢复哪些交互？ |
| 导航与数据 | `sort`、`#summary`、刷新、错误和 Back 是否恢复同一条状态链？请求和渲染由谁负责？ |
| 交互与无障碍 | 原生语义、键盘、焦点和列表状态在重排后是否仍然正确？ |
| 工程与团队 | 构建、测试、调试、升级、监控和部署能否在团队现有条件下长期维护？ |
| 已测瓶颈 | 耗时在网络、JavaScript 计算、DOM 数量还是浏览器布局绘制？候选方案能改变哪一段？ |

这些能力由框架、路由器、服务端适配器和应用代码共同提供，不能从“有没有虚拟 DOM”一个标签推出来。验证时把候选放进一条真实的产品切片（一条完整的用户操作路径）：从 `/reports/42?sort=recent#summary` 首次打开，点“最早优先”，等待数据，按 Back；同时检查键盘操作、焦点、加载和失败状态、直接刷新、深链接、部署产物和自动化测试。每个时点记录浏览器地址、待定的导航目标、已提交的排序和屏幕上的行：已提交排序必须与屏幕上的行一致，待定目标要明确提示，导航完成后三者重新对齐。Next.js App Router 对服务端组件、导航和数据另有约定，见[Next.js App Router 怎样把服务端渲染、缓存和客户端交互分开？](#41.%20Next.js%20App%20Router%20%E6%80%8E%E6%A0%B7%E6%8A%8A%E6%9C%8D%E5%8A%A1%E7%AB%AF%E6%B8%B2%E6%9F%93%E3%80%81%E7%BC%93%E5%AD%98%E5%92%8C%E5%AE%A2%E6%88%B7%E7%AB%AF%E4%BA%A4%E4%BA%92%E5%88%86%E5%BC%80%EF%BC%9F)。

#### 用同一组门槛淘汰和保留候选

> [!example] 一次合成评审
> 以下候选和核验结果是为演示决策过程设定的输入，不是跑过的跨框架测试。产品额外要求：两条报表在 JavaScript 执行前可见；刷新直达、键盘排序、Back 和 May 草稿全部通过。
>
> - **候选 A：只做客户端渲染的配置。** 响应 HTML 只有挂载容器，没有报表行。“脚本运行前必须看见报表”不能放宽，所以淘汰这种**交付配置**，而不是淘汰 React、Vue 或 Svelte 这个框架。
> - **候选 B 使用 React 的 Server-Side Rendering (服务端渲染，SSR)、hydration 和客户端导航。** 假定两行在脚本执行前已经可见，刷新直达、键盘排序、Back 与 May 草稿检查也都通过。保留这个交付候选。
> - **候选 C：Vue 或 Svelte 的 SSR 配置。** 还没用团队实际的适配器和浏览器跑这组门槛，状态是“待验证”，不是“性能差”或“失败”。跑完同样的验收后，再比较维护成本或已测瓶颈。
>
> 在这组假设下选 B 交付、淘汰 A。这个结论不证明 React 比 Vue 或 Svelte 快。

之后若录制显示耗时主要在服务端请求，换渲染器也不会缩短等待；若在 DOM 布局，就针对节点数和样式优化。只有实测暴露了当前方案无法满足的约束，才构成迁移理由。老系统还要考虑已有组件、插件和服务端集成的迁移成本；新系统则应把路由、服务端数据、渲染模型和交付链路放在一起验证。某个候选只在微基准测试里胜出、却没改善这条真实路径时，它的性能优势还不成立。

### 选型看路径与瓶颈，不看标签

同一份数组可以用三种方式变成换序后的 DOM。选型时用真实路径检验首屏、Back 和草稿是否达到产品要求，再用实测定位性能成本。三种实现都从“有人交付了新数组”开始。完整报表页还要决定谁持有排序、远端行和本地草稿。[一份界面状态该由谁持有？](#39.%20%E4%B8%80%E4%BB%BD%E7%95%8C%E9%9D%A2%E7%8A%B6%E6%80%81%E8%AF%A5%E7%94%B1%E8%B0%81%E6%8C%81%E6%9C%89%EF%BC%9F)

> [!info]- 来源
>
> - React element 不是 DOM 节点；render、commit 与浏览器绘制是不同阶段（“界面描述不是 DOM 的副本”）：[createElement](https://react.dev/reference/react/createElement)、[Render and Commit](https://react.dev/learn/render-and-commit)；React 当前主版本 19.3，版本页列出 19.3.0（2026-09-09）：[Versions](https://react.dev/versions)，核对 2026-11-13。
> - React key 以稳定身份匹配可移动条目、位置/类型/key 决定状态保留、显式 Transition 更新可中断（“React：元素 key”）：[Rendering Lists](https://react.dev/learn/rendering-lists)、[Preserving and Resetting State](https://react.dev/learn/preserving-and-resetting-state)、[startTransition](https://react.dev/reference/react/startTransition)，核对 2026-11-13。
> - Vue 模板编译为渲染函数、静态提升与 patch flags（“Vue”）：[Rendering Mechanism](https://vuejs.org/guide/extras/rendering-mechanism.html)；运行时依赖追踪：[Reactivity in Depth](https://vuejs.org/guide/extras/reactivity-in-depth.html)；DOM 更新缓冲到下一个 tick：[Reactivity Fundamentals — DOM Update Timing](https://vuejs.org/guide/essentials/reactivity-fundamentals.html)；缺 key 按位置 patch、有 key 复用并移动：[List Rendering — Maintaining State with key](https://vuejs.org/guide/essentials/list#maintaining-state-with-key)；大对象深层响应式的成本：[Performance — Reduce Reactivity Overhead for Large Immutable Structures](https://vuejs.org/guide/best-practices/performance.html)，Vue 当前官方指南，核对 2026-11-13。
> - Svelte 组件编译为 JavaScript 模块（“Svelte”）：[Overview](https://svelte.dev/docs/svelte/overview)、[svelte/compiler](https://svelte.dev/docs/svelte/svelte-compiler)；`$state`：[$state](https://svelte.dev/docs/svelte/%24state)；`$derived` 运行时追踪依赖、下次读取时重算：[$derived — Understanding dependencies](https://svelte.dev/docs/svelte/%24derived#understanding-dependencies)；`$effect` 的时序：[$effect](https://svelte.dev/docs/svelte/%24effect)；带键 each 块按身份插入、移动、删除：[keyed each blocks](https://svelte.dev/docs/svelte/each#keyed-each-blocks)，Svelte 5 文档，核对 2026-11-13。
> - React 稳定 ID key 与下标 key 的输入值、DOM 节点和焦点差异（“探针证明了什么”）：原章节独立 React 浏览器探针；Vue 与 Svelte 的焦点未实测。
> - URL 片段不随请求发给服务端（案例）：[RFC 3986 §3.5](https://www.rfc-editor.org/rfc/rfc3986#section-3.5)，核对 2026-11-13。
## 39. 一份界面状态该由谁持有？

重排时，May 的草稿能跟着行移动。若用户离开后再回来，或者两处修改同一份选择，组件 key 还能解决多少？本章从完整报表页的行为反推每份状态的所有者，再看 React 怎样把同一份值交给多个组件。

**案例。** 报表 42 已有排序控件和 May、April 两行。现在管理员可以勾选多行、打开编辑抽屉，并在舒适与紧凑两种行距间切换。用一组 ID 表示选择，用 editing session (编辑会话) 表示从打开抽屉到保存或放弃的这次尝试，后文用 `density` 表示行距。代码按 React 19.3 核对，数据为合成示例。

### 所有权表：每份状态只有一个所有者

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
2. **它定义了链接所指向的视图吗？** 排序、筛选和页码进 URL，刷新、分享和 Back 才能恢复条件。只想让同一浏览器记住行距时，可以单独持久化这项偏好。[浏览器能把状态存在哪里？](#47.%20%E6%B5%8F%E8%A7%88%E5%99%A8%E8%83%BD%E6%8A%8A%E7%8A%B6%E6%80%81%E5%AD%98%E5%9C%A8%E5%93%AA%E9%87%8C%EF%BC%8C%E6%A0%87%E7%AD%BE%E9%A1%B5%E5%92%8C%E7%AA%97%E5%8F%A3%E4%B9%8B%E9%97%B4%E6%80%8E%E6%A0%B7%E4%BA%92%E7%9B%B8%E9%80%9A%E7%9F%A5%EF%BC%9F)
3. **它是不是一次编辑尝试的一部分？** 是，放进编辑会话。草稿和服务端已确认的数据是两份状态：表格后台刷新可以换掉列表行，但不能改写用户正在输入的字段。
4. **剩下的纯客户端状态有几个使用者？** 一个组件用就留在组件里；相邻几个组件共用就提升到最近的共同父组件；页面上多处相距较远的部分都要读写，或需要统一、可追踪的更新，再考虑全局 store。

同一种客户端副本也只需一个写入入口。若查询缓存管理报表行，表格和详情就都需要按各自的查询键读，避免再复制进 store 或 Context。[查询键怎样标识结果](#%E6%9F%A5%E8%AF%A2%E9%94%AE%E5%B0%B1%E6%98%AF%E7%BB%93%E6%9E%9C%E7%9A%84%E8%BA%AB%E4%BB%BD)

两个容易混淆的边界：

- **已选 ID 要记住它属于哪个范围。** 本例允许跨页、跨排序操作同一批 ID，约定切换账户或筛选时清除。改筛选的入口也包括 Back，因而要根据已提交的范围检查。[选择怎样跨页保留，又在何时作废](#%E9%80%89%E6%8B%A9%E6%80%8E%E6%A0%B7%E8%B7%A8%E9%A1%B5%E4%BF%9D%E7%95%99%EF%BC%8C%E5%8F%88%E5%9C%A8%E4%BD%95%E6%97%B6%E4%BD%9C%E5%BA%9F)
- **客户端持有的任何状态都不授予权限。** 勾选、URL 和缓存里的 ID 只表示用户的意图，服务端每次读写仍按当前身份授权。

本章剩下的部分讲表中最后一行：状态留在 React 组件里时，怎样放在合适的层、怎样交给需要它的组件。

### 状态提升：放在共同使用者之上的最近一层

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

### 初始值 prop 不会重置 state

`useState(initialSort)` 只在组件首次挂载时读取 `initialSort`。之后父组件把同一实例的 `initialSort` 从 `"recent"` 改成 `"oldest"`，按钮和列表仍停在“最近优先”、May 在前；只有调用 `setSort("oldest")` 才会排入更新。

完整报表页的要求是 Back 恢复排序。这时把 `sort` 交给 URL，路由向组件传入已提交的值，工具栏的 `onSortChange` 改为请求导航。工具栏由外层给定选中值、通过回调表达意图，这就是 controlled component (受控组件)。保留 `useState(initialSort)` 再用 Effect 抄一遍 prop，会先按旧 state render 一轮。

若 prop 只是本地草稿的起点，草稿仍由组件持有。用户明确要求撤销编辑时，可以用 setter 恢复初始值。若切换到账户或记录、整个编辑器都需要一份新状态，就用 key 重建子树。[key 决定状态属于谁](#key%20%E5%86%B3%E5%AE%9A%E7%8A%B6%E6%80%81%E5%B1%9E%E4%BA%8E%E8%B0%81)

### Context：远距离读取同一份值

`sort` 只跨一层父子关系，用 props 传很自然。行距按钮和列表则都嵌在布局里，逐层传 props 会让布局组件接收它用不到的值。可以让 `ReportViewProvider` 持有行距 `density`，子树用 Context (上下文) 读取。

![Provider 持有行距状态，布局组件只转交 children，两个消费者读取同一个 Context](../../frontend/ui-state/resources/report-context-ownership.svg)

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

### 自定义 Hook 复用行为，不共享状态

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

首次 render 返回 0×0，因为 `window` 尺寸要等 Effect 在 commit 后读取。服务端和浏览器接管 HTML 的首轮 render 都使用同一个占位值，后续再更新实际尺寸。[客户端首轮怎样和服务端 HTML 一致](#hydration%EF%BC%9A%E5%AE%A2%E6%88%B7%E7%AB%AF%E9%A6%96%E8%BD%AE%E5%BF%85%E9%A1%BB%E5%92%8C%E6%9C%8D%E5%8A%A1%E7%AB%AF%20HTML%20%E4%B8%80%E8%87%B4)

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

### Hook 的调用规则

大多数 Hook 必须在组件或自定义 Hook 的顶层、以固定顺序调用：不能放进条件、循环或嵌套函数。React 按调用顺序把每个 Hook 和它保存的状态对应起来，顺序一变，状态就会错配。

前面几个 Hook 的调用次数在每轮 render 里都固定。读资源或提供长期 Effect 回调时，再看以下两种调用方式。

- **`use`**。每一轮都要读同一个 Context，顶层的 `useContext` 就足够。只有某个分支才读时，通常要先无条件读，或拆成独立子组件。React 19 的 `use` 允许在条件和循环里读 Context 或 Promise。调用位置仍须在组件或 Hook 里，并且不能放进 `try/catch`。读 Promise 时的等待与复用要求见[昂贵更新时，怎样让输入保持即时？](#45.%20%E6%98%82%E8%B4%B5%E6%9B%B4%E6%96%B0%E6%97%B6%EF%BC%8C%E6%80%8E%E6%A0%B7%E8%AE%A9%E8%BE%93%E5%85%A5%E4%BF%9D%E6%8C%81%E5%8D%B3%E6%97%B6%EF%BC%9F)。
- **`useEffectEvent`** 仍在顶层创建。自定义 Hook 可以接收一个普通回调，用 `useEffectEvent(callback)` 包装后交给自己内部的 Effect 调用，这样能读取最新值，同时保持订阅继续运行。[长期回调怎样读到最新值](#%E9%95%BF%E6%9C%9F%E5%9B%9E%E8%B0%83%E6%80%8E%E6%A0%B7%E8%AF%BB%E5%88%B0%E6%9C%80%E6%96%B0%E5%80%BC)

> [!info] 版本：`use` 与 `useEffectEvent`
> `use` 自 React 19 提供；`useEffectEvent` 自 React 19.2 起为稳定 API。本章使用 React 19 要求的自动 JSX 转换。

### ref 与窄命令式接口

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

### children、render prop 与 HOC

组件可以接收调用方传入的内容，也能接收生成内容的规则。旧代码里还常见让外层组件提供数据或行为的包装：

- **children**：调用方提供内容，接收组件决定放在哪。前面的 `ReportPanel` 就是这样把按钮和列表放进 `<section>`。
- **render prop (渲染属性)** 由调用方传一个返回 JSX 的函数。例如 `ReportList` 收到 `renderRow={report => <strong>{report.title}</strong>}`，对每条报表调用一次，把结果放进对应行。
- **Higher-Order Component (高阶组件，HOC)** 是一个接收组件并返回包装组件的函数，由包装层注入数据或行为。

复用带状态的逻辑，现在通常写自定义 Hook。但旧库里的 render prop 或 HOC 若接口稳定清楚，不必只为“改成 Hook”而重写。

### 条件渲染：`{n && <X/>}` 会渲染出 0

二选一用三元表达式，条件为真才渲染用逻辑与 `&&`，能提前返回时用 `if`。`&&` 有一个常见陷阱：

~~~tsx
{/* rows 为空时渲染出 "0" */}{rows.length && <ReportList reports={rows} />}
{/* rows 为空时这个表达式得到 false */}{rows.length > 0 && <ReportList reports={rows} />}
~~~

`rows.length` 为 `0` 时，`0 && …` 的结果是数字 `0`，而 React 会把数字当文本渲染；`false`、`null`、`undefined` 才什么都不渲染。左侧写成明确的布尔表达式即可。

### 排序交给 URL 之后，路由要回答什么？

把工具栏接回完整报表页后，点击“最早优先”会提出一个新的 URL，按钮和列表则读取路由已经提交的结果。新 URL 需要的数据尚未到达时，哪一份排序控制按钮、列表和地址栏？[路由怎样把 URL 变成已提交的数据和界面？](#40.%20%E8%B7%AF%E7%94%B1%E6%80%8E%E6%A0%B7%E6%8A%8A%20URL%20%E5%8F%98%E6%88%90%E5%B7%B2%E6%8F%90%E4%BA%A4%E7%9A%84%E6%95%B0%E6%8D%AE%E5%92%8C%E7%95%8C%E9%9D%A2%EF%BC%9F)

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
## 40. 路由怎样把 URL 变成已提交的数据和界面？

上一章把排序交给了 URL。点“最早优先”后，目标 URL 已经确定，数据却可能仍在路上。路由器用目标地址匹配页面、发起读取，再把能渲染的地址和结果交给组件。这里说的**提交导航**是指路由器把这对值设为当前结果，随后 React 才据此更新 DOM。按 Back 时浏览器可以先改地址栏，这正是要把地址栏、目标和已提交结果分开看的原因。

### 案例：报表页的排序切换

打开 `/reports/42?sort=recent#summary`，报表 42 显示 May、April 两行。点“最早优先”会从浏览器请求同源接口 `GET /api/reports/42/rows?sort=oldest`。成功后显示 April、May 并新增一条历史项。按 Back 回到原有历史项，再按 recent 读取。

URL 的三段在这里分工明确：

- path (路径) `/reports/42` 选中报表页路由，并把 `reportId="42"` 交给数据读取。
- query (查询串) `sort=recent` 决定服务端返回的行序。
- fragment (片段) `#summary` 留在浏览器里，定位到 `id="summary"` 的标题。HTTP 读取行数据只用前两部分提供的条件。

排序只存在 URL 里。读取函数从本次导航的 URL 取 `sort`，组件用读取结果渲染。如果再用 React state 另存一份排序，刷新、直接打开链接和 Back 都可能让两份值分叉。URL 状态该怎样校验、设默认值和规范化，见[浏览器导航与 URL 状态](#7.%20%E5%9C%B0%E5%9D%80%E5%8F%98%E4%BA%86%EF%BC%8C%E6%B5%8F%E8%A7%88%E5%99%A8%E4%BB%80%E4%B9%88%E6%97%B6%E5%80%99%E5%8A%A0%E8%BD%BD%E6%96%B0%E6%96%87%E6%A1%A3%EF%BC%8C%E7%95%8C%E9%9D%A2%E7%8A%B6%E6%80%81%E4%BD%95%E6%97%B6%E8%AF%A5%E5%86%99%E8%BF%9B%20URL%EF%BC%9F)；一份状态该归谁，见[界面状态的所有权](#39.%20%E4%B8%80%E4%BB%BD%E7%95%8C%E9%9D%A2%E7%8A%B6%E6%80%81%E8%AF%A5%E7%94%B1%E8%B0%81%E6%8C%81%E6%9C%89%EF%BC%9F)。

### 路由器怎样匹配、加载和提交

主线一在数据已经到手时，调用 `pushState()` 就能改地址，再重排列表。应用服务器若能直接按任一地址输出整页，也可以沿用普通链接。这里若先把地址改成 oldest，再让页面的 Effect 取数，等响应时地址与旧的 recent 行会暂时对不上。很快再切一次，还得手写请求取舍。数据路由把取数接到导航里，让一次请求和目标地址一起进入提交。页面仍要定义参数、接口与等待提示。

下面跟踪一次由应用发起的客户端导航，浏览器继续使用现有文档。路由器从目标地址走到可渲染的页面或错误：

1. **匹配**：路由器拿目标 URL 的 pathname 对照路由表，`/reports/42` 命中 `/reports/:reportId`，得到参数 `{ reportId: "42" }`。
2. **加载**：路由器调用该路由的 loader (数据加载函数)，传入一个代表本次导航的 `Request`：`request.url` 是目标的完整 URL（含 origin、path 和 query，不含 fragment），`request.signal` 是一个会在导航被放弃时中止的 `AbortSignal`。
3. **提交**：loader 成功后，路由器把目标位置、loader 的返回值和匹配结果一起写成“已提交状态”，组件据此重新渲染；loader 抛错时，提交的是目标位置和这份错误。

报表页的 loader 只做四件事：

1. 从 `request.url` 解析 `sort`。缺省为 `recent`，值为 `recent` 或 `oldest` 就照用。例如 `sort=other` 会在这一层报 400。
2. 用 `params.reportId` 和 `sort` 构造 `/api/reports/42/rows?sort=…`，把 `request.signal` 传给 `fetch`。
3. 检查 HTTP 状态（`fetch` 履行不代表成功，见 [Promise 与 async 函数](#27.%20Promise%20%E5%92%8C%20async%20%E5%87%BD%E6%95%B0%E6%80%8E%E6%A0%B7%E4%BC%A0%E9%80%92%E5%80%BC%E5%92%8C%E5%A4%B1%E8%B4%A5%EF%BC%9F)），再在运行时校验返回的行（见 [TypeScript 能保证什么](#34.%20TypeScript%20%E8%83%BD%E4%BF%9D%E8%AF%81%E4%BB%80%E4%B9%88%EF%BC%8C%E5%A4%96%E9%83%A8%E6%95%B0%E6%8D%AE%E5%8F%88%E8%AF%A5%E6%80%8E%E6%A0%B7%E9%AA%8C%E8%AF%81%EF%BC%9F)）。接口 404 时抛出“报表不存在”，不要让它显示成“加载失败”。
4. 返回 `{ sort, rows }`。组件只从已提交的 loader 数据读取这两项。

这里的结构校验只证明 JSON 符合页面需要的字段，不是身份、授权或数据完整性的边界；那些仍由服务端负责。

> [!info] 实例：React Router v8.5.1 的三种模式（核对于 2026-11-13）
> React Router 是同一产品的三层接口。**Declarative Mode (声明式模式)** 只做路径匹配、`Link` 和程序化导航；**Data Mode (数据模式)** 在此之上提供 `loader`、`action`、导航等待状态和路由错误边界，用 `createBrowserRouter` 建路由器、`<RouterProvider>` 挂载；**Framework Mode (框架模式)** 再加 Route Module API、类型生成、代码拆分，以及 SPA、SSR 和静态预渲染策略，其路由模块可以有在服务端运行的 loader。本章示例是独立的 Data Mode，loader 在浏览器里运行。Next.js App Router 有自己的文件路由和服务端组件约定（见 [Next.js App Router](#41.%20Next.js%20App%20Router%20%E6%80%8E%E6%A0%B7%E6%8A%8A%E6%9C%8D%E5%8A%A1%E7%AB%AF%E6%B8%B2%E6%9F%93%E3%80%81%E7%BC%93%E5%AD%98%E5%92%8C%E5%AE%A2%E6%88%B7%E7%AB%AF%E4%BA%A4%E4%BA%92%E5%88%86%E5%BC%80%EF%BC%9F)），两者的 loader、执行位置和导航 API 不能互换。v8.5.1 要求 `react` 与 `react-dom` 不低于 19.2.7。

### 已提交的导航与待定的导航

点“最早优先”之后、loader 返回之前，页面上同时存在两个位置：用户要去的 oldest，和屏幕上仍在显示的 recent。路由器把它们放在两个不同的读取口：

- `useLoaderData()`（以及 `useLocation()`）读的是**已提交**状态：当前屏幕上那份数据和它对应的位置。
- `useNavigation()` 读的是**待定**导航：`state` 为 `"loading"` 或 `"submitting"` 时，`navigation.location` 是正在前往的目标；空闲时 `state` 为 `"idle"`，`location` 为 `undefined`。

列表和按钮用已提交的 `{ sort, rows }`，等待提示用待定目标。若让按钮提前从 `navigation.location` 读取 oldest，它和仍按 recent 展示的列表就会说法不一。下图只看一次要新增历史项的 PUSH，从启动 loader 到提交新行或目标路由的错误界面 `ErrorBoundary`。

![React Router v8.5.1 Data Mode 中，sort 从目标 URL 进入报表 loader，等待结果后提交页面或路由错误。](../../frontend/ui-state/resources/react-router-data-navigation.svg)

地址栏何时变取决于谁发起导航。本例的 PUSH 由路由器发起，等 loader 成功或失败后才用 `history.pushState` 新增历史项。POP 指 Back/Forward 在已有历史项间移动。浏览器先改地址栏，再发 `popstate` 通知，路由器随后运行 loader。[浏览器怎样管理会话历史](#7.%20%E5%9C%B0%E5%9D%80%E5%8F%98%E4%BA%86%EF%BC%8C%E6%B5%8F%E8%A7%88%E5%99%A8%E4%BB%80%E4%B9%88%E6%97%B6%E5%80%99%E5%8A%A0%E8%BD%BD%E6%96%B0%E6%96%87%E6%A1%A3%EF%BC%8C%E7%95%8C%E9%9D%A2%E7%8A%B6%E6%80%81%E4%BD%95%E6%97%B6%E8%AF%A5%E5%86%99%E8%BF%9B%20URL%EF%BC%9F)

沿下图三列依次读地址栏、已提交结果和待定目标。首次加载尚无旧结果，先显示路由自己的初始占位 `HydrateFallback`。比较第 ③、⑤ 步可以看到，PUSH 等待时三列分别是 recent、recent、oldest，POP 等待时则是 recent、oldest、recent。

![React Router 排序导航中，地址栏、已提交数据和待定导航随 PUSH、POP 先后变化；oldest loader 失败时地址仍提交并显示 ErrorBoundary](../../frontend/ui-state/resources/react-router-commit-timeline.svg)

第 ⑥ 步按旧 URL **重新读取**，得到的是服务端此刻的数据，不保证与首次访问时那份相同。URL 记住的是读取条件，不是数据快照。

#### 页面里另起的请求也要跟已提交值走

这里换一种接线来单独看请求输入。loader 只交付已校验的 `sort`，由组件里的请求 Hook 读取列表。这样筛选词可以留在组件里。排序必须取自 `useLoaderData()` 的已提交结果，才能与当前界面的排序一致。待定的目标仍只用来画等待提示。

本例只改 query 时，路由匹配、页面组件类型和 key 都不变，所以搜索框的 state 可以保留。用户在空框输入 `Ops`，紧接着点“最早优先”。搜索词经过 debounce (防抖)，也就是最后一次输入后 300 ms 才生效。每次读取合并**当时已提交的排序**与**当时已生效的搜索词**：

| 时序 | 初始读取 | 第一次变化 | 第二次变化 |
|---|---|---|---|
| oldest 先提交 | `(recent, "")` | 排序改变，读 `(oldest, "")` | 搜索词生效，读 `(oldest, "Ops")` |
| 300 ms 先到期 | `(recent, "")` | 搜索词生效，读 `(recent, "Ops")` | 排序提交，读 `(oldest, "Ops")` |

等两次变化完成后按 Back，POP 提交 recent 时请求 `(recent, "Ops")`。地址记录了排序，搜索词仍由未卸载的组件持有。在这个方案里，loader 交付参数，请求 Hook 独自管理行副本。防抖只决定何时更新第二个输入。[debounce 与 throttle：闭包里的计时状态](#debounce%20%E4%B8%8E%20throttle%EF%BC%9A%E9%97%AD%E5%8C%85%E9%87%8C%E7%9A%84%E8%AE%A1%E6%97%B6%E7%8A%B6%E6%80%81)

### 首次加载：HydrateFallback

直接打开 `/reports/42?sort=recent#summary` 时，还没有已提交的 loader 数据，正式组件内的等待提示也还没有机会运行。可以在路由外放一个全站等待页，尤其是各页都显示同一份外壳时。若希望一开始就能定位到报表标题，通用等待页离实际路由太远。Data Mode 用该路由上的 `HydrateFallback` 提供初始外壳：要维护与正式页面一致的标题锚点，其他内容仍等 loader。之后的导航已有旧界面，可以继续用 `useNavigation()` 提示。

### 片段导航与滚动恢复

fragment 只负责页内定位。应用导航时，路由器仍需决定是否 revalidation (重验证)，也就是重新运行 loader。以 v8.5.1 的默认行为为例，pathname 和 query 不变、未显式要求重读时，新增片段或从 `#summary` 换到 `#rows` 可以直接提交新位置。移除已有片段会走默认重验证，本例因而再读一次同一排序。改 query 默认也会让相关 loader 重验证。

默认重读在数据依赖 URL 时最稳妥。如果已确认某个上层 loader 只读报表标题，切换行排序时重取标题就是多余请求。可以通过 `Link` 或 `navigate` 的 `defaultShouldRevalidate` 传入不同的默认值，路由若定义了 `shouldRevalidate`，收到默认值后作最终决定。每个匹配路由各有自己的判定，跳过重读前要确认这些 loader 的真实依赖。

浏览器能在历史遍历时恢复原文档上的位置。客户端导航复用一个文档，如果列表内容还在等就照旧坐标滚动，后来内容到齐时可能停错位置。可以在数据就绪后由路由器按历史项恢复窗口位置。

根组件挂载 `<ScrollRestoration />` 后，它管理普通 GET 导航的窗口滚动：有保存位置就恢复；没有就尝试滚到目标 fragment 指向的元素；再没有就回到顶部。位置按每次 location 的 `key` 存在 `sessionStorage` 里，所以按 Back 能恢复之前在 recent 页面的滚动位置；若尚无保存位置，`#summary` 提供定位目标。它只管理窗口滚动，自定义滚动容器由应用自己负责。`preventScrollReset` 只阻止“无法恢复时回到顶部”，不关闭 Back/Forward 的位置恢复。

### 导航被打断：取消与过期结果

若 oldest 的 loader 还没返回，用户又发起了另一次导航，路由器放弃前一次，转而处理新目标。被放弃的导航有两层后果：

- 传给 `fetch` 的 `request.signal` 发出 abort，浏览器停止这次客户端请求；
- 即使那份结果仍然返回，路由器也会丢弃它，不让过期导航覆盖较新的界面。

第二层是“按身份认领结果”的一个实例：结果属于发起它的那次导航，导航已不是当前导航，结果就作废。这种模式在前端各层的共同原理见[异步结果按身份归属](#%E5%BC%82%E6%AD%A5%E7%BB%93%E6%9E%9C%E6%8C%89%E8%BA%AB%E4%BB%BD%E5%BD%92%E5%B1%9E)。第一层只停得住客户端：请求若已抵达服务器，服务器可能继续处理，取消客户端读取也不能代替服务端写操作的幂等、权限或事务约束，见[取消与超时停得住什么](#28.%20%E5%8F%96%E6%B6%88%E3%80%81%E8%B6%85%E6%97%B6%E5%92%8C%E5%B9%B6%E5%8F%91%E4%B8%8A%E9%99%90%E5%90%84%E8%87%AA%E5%81%9C%E5%BE%97%E4%BD%8F%E4%BB%80%E4%B9%88%EF%BC%9F)。

### loader 失败：路由错误边界与重验证

组件内的请求可以就地捕获错误，用旧行和提示继续显示。loader 可能在页面组件挂载前就失败，此时组件里的提示用不上。将错误界面挂到路由段，路由提交失败状态时能保留上层页面，并在该段显示合适的说明。

loader 抛出的状态数据或异常，交给最近匹配路由的 `ErrorBoundary`。它也接住该路由组件树里的渲染错误；按钮事件处理器或计时器里随后产生的 Promise 拒绝不归它管，要在触发处处理。各类错误该由哪一层接住，见 [React 错误边界](#46.%20%E9%94%99%E8%AF%AF%E5%8F%91%E7%94%9F%E5%9C%A8%E5%93%AA%E9%87%8C%EF%BC%8C%E5%86%B3%E5%AE%9A%E4%BA%86%E8%B0%81%E8%83%BD%E6%8E%A5%E4%BD%8F%E5%AE%83%EF%BC%9F)。

本例的边界区分三种失败：

| 失败 | 来源 | 显示 | 是否给“重新加载” |
|---|---|---|---|
| `sort=other` | loader 自己抛出带 `unsupported-sort` 标记的 400 | “不支持这个排序方式。” | 否：重读结果不会变 |
| 报表 42 不存在 | 接口 404，loader 转成 `not-found` | “报表不存在。” | 否 |
| 接口 5xx、网络失败、行结构错误 | 非成功状态或非路由异常 | “报表暂时无法显示。” | 是 |

“重新加载”借用了 `useRevalidator()`。它本来用于页面之外的原因触发重读，例如窗口重新聚焦或轮询；这里用它实现一个明确的重试按钮。正常的写入不需要手动刷新：通过路由 `action`、`<Form>`、`useFetcher` 或 `useSubmit` 提交成功后，路由器会自动重验证页面数据。

### 客户端导航、整页导航与渲染策略

应用内的 `Link` 用客户端路由切换页面，同时保留 `<a href>` 的链接语义（可复制、可在新标签打开）。外部 URL、下载，或明确要浏览器请求另一份完整文档时，用普通 `<a>`，或给路由链接加 `reloadDocument`。链接默认新增历史项，`replace` 改为替换当前项。`useNavigate()` 适合事件后的程序化跳转，例如本例的排序按钮或保存成功后的跳转。不要在路由器之外自己调用 `history.pushState()`，否则路由器和应用会争夺历史状态。

客户端导航保留当前文档，服务器不会重新发送整份 HTML。因此部署时，直接打开或刷新 `/reports/42` 必须由站点入口返回应用文档，而 `/api/reports/42/rows` 仍要交给 API，不能被同一个 HTML 回退规则吞掉。

SPA (单页应用)与 MPA (多页应用)说的是页面之间怎样导航；SSR (服务端渲染)与静态预渲染说的是初始文档怎样产生。这是两个维度，可以组合。若爬虫或不执行 JavaScript 的读者需要直接看到内容，先要让初始 HTML 包含它；后续点击仍可以走客户端导航。需要共享布局、在导航间保留上下文时，客户端导航更容易做到。

部署环境不能提供路径回退时，可以改用 Data Mode 的 `createHashRouter`，loader 和错误边界照旧；代价是应用路径进入 fragment，地址形式改变，`#summary` 也不能再单独作页面锚点。测试或非浏览器环境可用 `createMemoryRouter`，它以内存历史运行并保留数据路由能力。`HashRouter` 和 `MemoryRouter` 属于 Declarative Mode，直接替换会失去 loader。

### 识别旧版路由代码

维护旧项目时，先看它实际安装的主版本，再按对应文档处理，不要把旧 API 混进当前的 route object。

`react-router-dom@6.3.0` 的声明式写法用 `BrowserRouter` 提供历史上下文，`Routes` 选择匹配分支，`Route` 的 `element` 指定元素：

~~~jsx
import { BrowserRouter, Routes, Route } from "react-router-dom";

<BrowserRouter>
  <Routes>
    <Route path="reports" element={<ReportsLayout />}>
      <Route path=":reportId" element={<ReportPage />} />
    </Route>
  </Routes>
</BrowserRouter>
~~~

访问 `/reports/42` 时，父布局 `ReportsLayout` 要在内容区渲染 `<Outlet />`，匹配到的 `ReportPage` 才会出现在那里。`useParams()` 读到字符串 `reportId="42"`。这套声明式写法由应用自行读取数据。

更早的 v5 代码里，`component={Post}`、`withRouter` 和 `match.params` 属于旧的路由上下文；旧版 `StaticRouter` 的固定 location 服务端匹配，也不能当作当前 Framework Mode 的服务端入口。

### 完整实现

运行时需挂载一次 `App`，同源 `GET /api/reports/:reportId/rows?sort=…` 返回 `{ id, period, title }` 数组。

> [!example]- React Router v8.5.1 Data Mode：loader、待定提示、错误边界与滚动恢复
>
> ~~~tsx
> import {
>   createBrowserRouter,
>   data,
>   isRouteErrorResponse,
>   Outlet,
>   ScrollRestoration,
>   useLoaderData,
>   useNavigate,
>   useNavigation,
>   useParams,
>   useRevalidator,
>   useRouteError,
>   type LoaderFunctionArgs
> } from "react-router";
> import { RouterProvider } from "react-router/dom";
>
> type SortOrder = "recent" | "oldest";
> type Row = { id: string; period: string; title: string };
>
> function isRow(value: unknown): value is Row {
>   if (typeof value !== "object" || value === null) return false;
>   const row = value as Record<string, unknown>;
>   return typeof row.id === "string" &&
>     typeof row.period === "string" &&
>     typeof row.title === "string";
> }
>
> function parseRows(value: unknown): Row[] {
>   if (!Array.isArray(value)) {
>     throw data("行数据服务返回的不是列表", { status: 502 });
>   }
>   return (value as unknown[]).map(row => {
>     if (!isRow(row)) throw data("行数据服务返回了无效行", { status: 502 });
>     return row;
>   });
> }
>
> async function reportLoader({ request, params }: LoaderFunctionArgs) {
>   const pageUrl = new URL(request.url);
>   const rawSort = pageUrl.searchParams.get("sort") ?? "recent";
>   if (rawSort !== "recent" && rawSort !== "oldest") {
>     throw data({ kind: "unsupported-sort" }, { status: 400 });
>   }
>   const sort: SortOrder = rawSort;
>   const reportId = params.reportId ?? "";
>
>   const apiUrl = new URL(
>     `/api/reports/${encodeURIComponent(reportId)}/rows`,
>     pageUrl.origin
>   );
>   apiUrl.searchParams.set("sort", sort);
>   const response = await fetch(apiUrl, { signal: request.signal });
>   if (response.status === 404) {
>     throw data({ kind: "not-found" }, { status: 404 });
>   }
>   if (!response.ok) {
>     throw data("行数据读取失败", { status: response.status });
>   }
>   const payload: unknown = await response.json();
>   return { sort, rows: parseRows(payload) };
> }
>
> function Root() {
>   return (
>     <>
>       <Outlet />
>       <ScrollRestoration />
>     </>
>   );
> }
>
> function ReportPage() {
>   const { sort, rows } = useLoaderData<typeof reportLoader>();
>   const { reportId = "" } = useParams();
>   const navigation = useNavigation();
>   const navigate = useNavigate();
>   const loading = navigation.state !== "idle";
>   const pendingSort = navigation.location
>     ? new URLSearchParams(navigation.location.search).get("sort")
>     : null;
>   const go = (next: SortOrder) =>
>     navigate(`/reports/${encodeURIComponent(reportId)}?sort=${next}#summary`);
>
>   return (
>     <main>
>       <h1 id="summary">报表 {reportId}</h1>
>       <div role="group" aria-label="行排序">
>         <button type="button" aria-pressed={sort === "recent"}
>           onClick={() => go("recent")}>最近优先</button>
>         <button type="button" aria-pressed={sort === "oldest"}
>           onClick={() => go("oldest")}>最早优先</button>
>       </div>
>       {loading && (
>         <p role="status">
>           {pendingSort === "oldest" ? "正在切换到最早顺序…" : "正在加载所选排序…"}
>         </p>
>       )}
>       <ol aria-label="报表行" aria-busy={loading}>
>         {rows.map(row => (
>           <li key={row.id}>{row.period} — {row.title}</li>
>         ))}
>       </ol>
>     </main>
>   );
> }
>
> function ReportHydrateFallback() {
>   return (
>     <main>
>       <h1 id="summary">报表</h1>
>       <p role="status">正在首次读取报表…</p>
>     </main>
>   );
> }
>
> function errorKind(error: unknown) {
>   if (!isRouteErrorResponse(error)) return "unexpected";
>   const body = error.data as { kind?: unknown } | null;
>   if (error.status === 400 && body?.kind === "unsupported-sort") return "unsupported-sort";
>   if (error.status === 404 && body?.kind === "not-found") return "not-found";
>   return error.status >= 500 ? "retryable" : "client";
> }
>
> function ReportErrorBoundary() {
>   const error = useRouteError();
>   const revalidator = useRevalidator();
>   const kind = errorKind(error);
>   const message =
>     kind === "unsupported-sort" ? "不支持这个排序方式。" :
>     kind === "not-found" ? "报表不存在。" :
>     "报表暂时无法显示。";
>
>   return (
>     <section>
>       <p role="alert">{message}</p>
>       {(kind === "retryable" || kind === "unexpected") && (
>         <button
>           type="button"
>           onClick={() => { void revalidator.revalidate(); }}
>           disabled={revalidator.state !== "idle"}
>         >
>           重新加载
>         </button>
>       )}
>     </section>
>   );
> }
>
> const router = createBrowserRouter([
>   {
>     path: "/",
>     Component: Root,
>     children: [
>       {
>         path: "reports/:reportId",
>         loader: reportLoader,
>         Component: ReportPage,
>         HydrateFallback: ReportHydrateFallback,
>         ErrorBoundary: ReportErrorBoundary
>       },
>       { path: "*", Component: () => <h1>页面不存在</h1> }
>     ]
>   }
> ]);
>
> export function App() {
>   return <RouterProvider router={router} />;
> }
> ~~~

### 路由在哪里读取数据？

本例在浏览器里的 loader 取报表行。支线从同一 URL 出发，把读取放到 Next.js 服务端，看摘要和行怎样分开到达。[Next.js App Router 怎样把服务端渲染、缓存和客户端交互分开？](#41.%20Next.js%20App%20Router%20%E6%80%8E%E6%A0%B7%E6%8A%8A%E6%9C%8D%E5%8A%A1%E7%AB%AF%E6%B8%B2%E6%9F%93%E3%80%81%E7%BC%93%E5%AD%98%E5%92%8C%E5%AE%A2%E6%88%B7%E7%AB%AF%E4%BA%A4%E4%BA%92%E5%88%86%E5%BC%80%EF%BC%9F)

主线接着用已提交的 `sort` 给查询缓存选键。这样从 oldest 按 Back 回到 recent 时，页面可以找到 recent 对应的缓存，再判断要不要重取。[服务端数据怎样缓存、刷新和乐观更新，迟到的响应又归谁？](#42.%20%E6%9C%8D%E5%8A%A1%E7%AB%AF%E6%95%B0%E6%8D%AE%E6%80%8E%E6%A0%B7%E7%BC%93%E5%AD%98%E3%80%81%E5%88%B7%E6%96%B0%E5%92%8C%E4%B9%90%E8%A7%82%E6%9B%B4%E6%96%B0%EF%BC%8C%E8%BF%9F%E5%88%B0%E7%9A%84%E5%93%8D%E5%BA%94%E5%8F%88%E5%BD%92%E8%B0%81%EF%BC%9F)

> [!info]- 来源
> 版本与日期：React Router v8.5.1（Changelog 标为 2026-10-27 发布），核对于 2026-11-12 至 2026-11-13。
> - 三种模式及能力范围（实例 callout）：[Picking a Mode](https://raw.githubusercontent.com/remix-run/react-router/refs/tags/react-router@8.5.1/docs/start/modes.md)；Framework Mode 服务端 loader 与 clientLoader：[Framework Data Loading](https://raw.githubusercontent.com/remix-run/react-router/refs/tags/react-router@8.5.1/docs/start/framework/data-loading.md)；版本与发布日期：[React Router Changelog](https://reactrouter.com/changelog)。
> - 路由对象、loader、query 变化时的默认重验证（“路由器怎样匹配、加载和提交”“片段导航与滚动恢复”）：[Route Object](https://raw.githubusercontent.com/remix-run/react-router/refs/tags/react-router@8.5.1/docs/start/data/route-object.md)、[Data Loading](https://raw.githubusercontent.com/remix-run/react-router/refs/tags/react-router@8.5.1/docs/start/data/data-loading.md)。
> - 已提交与待定状态的读取口（“已提交的导航与待定的导航”）：[createBrowserRouter](https://raw.githubusercontent.com/remix-run/react-router/refs/tags/react-router@8.5.1/docs/api/data-routers/createBrowserRouter.md)、[useLoaderData](https://raw.githubusercontent.com/remix-run/react-router/refs/tags/react-router@8.5.1/docs/api/hooks/useLoaderData.md)、[useNavigation](https://raw.githubusercontent.com/remix-run/react-router/refs/tags/react-router@8.5.1/docs/api/hooks/useNavigation.md)、[Pending UI](https://reactrouter.com/start/data/pending-ui)。
> - PUSH 在导航完成后才写入历史项：[v8.5.1 `completeNavigation`](https://github.com/remix-run/react-router/blob/react-router%408.5.1/packages/react-router/lib/router/router.ts#L1613-L1619)；POP 时浏览器先更新地址：[HTML Standard 历史条目应用算法](https://html.spec.whatwg.org/multipage/browsing-the-web.html#update-document-for-history-step-application)，核对于 2026-11-12。
> - 页面内请求跟随已提交 `sort`、搜索词保留与请求序列（“页面里另起的请求也要跟已提交值走”）：以等价的合成报表列表在 Node 26.13.0、React 19.3.1、React Router 8.5.1、ahooks 3.11.0、jsdom 26.1.0 下隔离重放 PUSH/Back 时序，2026-11-12；服务为模拟 Promise。
> - `HydrateFallback` 与路由属性：[createBrowserRouter](https://reactrouter.com/api/data-routers/createBrowserRouter)、[Route](https://reactrouter.com/api/components/Route)。
> - 片段变化的 loader 快速路径与默认重验证判定：[v8.5.1 路由器实现](https://github.com/remix-run/react-router/blob/react-router%408.5.1/packages/react-router/lib/router/router.ts#L7126)；覆盖方式：[Revalidation Optimization](https://raw.githubusercontent.com/remix-run/react-router/refs/tags/react-router@8.5.1/docs/how-to/optimize-revalidation.md)。
> - 滚动恢复与 fragment 定位：[Link](https://raw.githubusercontent.com/remix-run/react-router/refs/tags/react-router@8.5.1/docs/api/components/Link.md)、[ScrollRestoration](https://raw.githubusercontent.com/remix-run/react-router/refs/tags/react-router@8.5.1/docs/api/components/ScrollRestoration.md)；hash 定位、位置保存与恢复流程另核对了[同版本实现](https://github.com/remix-run/react-router/blob/react-router%408.5.1/packages/react-router/lib/dom/lib.tsx)。
> - 导航取消、过期结果丢弃与服务端可能继续处理（“导航被打断”）：[Race Conditions](https://raw.githubusercontent.com/remix-run/react-router/refs/tags/react-router@8.5.1/docs/explanation/race-conditions.md)。
> - 路由错误边界：[Error Boundaries](https://raw.githubusercontent.com/remix-run/react-router/refs/tags/react-router@8.5.1/docs/how-to/error-boundary.md)；显式重读与 action 后自动重验证：[useRevalidator](https://raw.githubusercontent.com/remix-run/react-router/refs/tags/react-router@8.5.1/docs/api/hooks/useRevalidator.md)、[Actions](https://raw.githubusercontent.com/remix-run/react-router/refs/tags/react-router@8.5.1/docs/start/data/actions.md)。
> - 保留数据路由能力的 hash 与内存路由器：[createHashRouter](https://reactrouter.com/api/data-routers/createHashRouter)、[createMemoryRouter](https://reactrouter.com/api/data-routers/createMemoryRouter)。
> - 旧版声明式路由（“识别旧版路由代码”）：[React Router v6.3.0 API](https://raw.githubusercontent.com/remix-run/react-router/v6.3.0/docs/api.md)。
## 41. Next.js App Router 怎样把服务端渲染、缓存和客户端交互分开？

上一章的报表由浏览器里的 loader 读取。若希望用户打开地址就看到服务端生成的 HTML，可以先在服务端取数、再返回页面。Next.js Pages Router 的 `getServerSideProps` 适合把数据一次交齐，但如果它等摘要和列表都完成再返回，慢列表也会拖住已经就绪的摘要。

App Router 的做法是让服务器先交付就绪的部分，摘要和列表各自完成，搜索框再由浏览器接上交互。本章沿同一个报表地址追踪三件事：哪些工作在哪一侧运行，等待期间画面显示什么，以及按 Back 时究竟复用了哪份结果。

主例采用 Next.js 16.4.6 App Router，按官方建议同时开启 Cache Components (组件缓存)与 Partial Prefetching (部分预取)，核对于 2026-11-12。

### 案例：服务端读取报表 42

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

### 文件约定把路径落到页面与布局

两套路由都用文件确定 URL，动态段都写在方括号里。在 Pages Router 里，报表列表和详情可以通过 `_app` 和各页的 `getLayout` 共用导航栏，每加一页都要接入这套布局。App Router 把这层共享关系放进目录结构。

App Router 用 `app/` 下的特殊文件组成路由：

- `app/reports/[reportId]/page.tsx` 对应 `/reports/:reportId`；方括号是动态段，`42` 通过 `params` 交给页面。
- `layout.tsx` 给一组子路由提供共享外壳，共享段在客户端导航时可以保留。从零搭建至少需要根 `app/layout.tsx`。
- `app/api/reports/route.ts` 这样的 Route Handler (路由处理器)是独立的 HTTP 端点：按方法导出 `GET`、`POST` 等函数，返回 Web `Response`，不生成页面。
- 同一段下的 `loading.tsx` 和 `error.tsx` 分别是该段的等待边界和错误边界，不是端点（见后文）。

Cache Components 要求 Node.js runtime，不支持 Edge，也不支持路由段里的 `runtime` 导出。托管平台可以把 Node.js 服务打包成 serverless function (无服务器函数)；运行时与托管形态是两个独立的选择。

### params 与 searchParams 都是 Promise

标题“报表摘要”可以先生成，排序要等这次 URL 的查询值。旧版 App Router 把 `params`、`searchParams` 当作同步值交给页面。Next.js 15 起把这类接口改为异步，使组件可以先返回上层内容，把等参数的工作留在子树。

Next.js 16 中，页面收到的 `params` 和 `searchParams` 都是 Promise，要 `await` 或用 React `use` 解包。`searchParams` 解包后是普通对象，不是 `URLSearchParams`：`?sort=recent` 得到字符串，重复的 `?sort=recent&sort=oldest` 得到字符串数组。

`searchParams` 代表这次请求的查询串，读它的组件要等请求。可能跨查询复用的共享 layout 无法提供这种按请求更新的值。本例让服务端子组件读取参数，外面套 `Suspense`，子树尚未就绪时先显示指定的占位。也可以用客户端的 `useSearchParams` 读取查询，放到静态渲染的页面时同样要有外层 Suspense。

两章的合成接口用同样的两个合法排序值，处理非法 URL 的政策不同。本例只有读到单个字符串 `oldest` 才用最早顺序，其余情况（包括重复参数得到的数组）都回退到 `recent`。前面的 React Router 示例遇到 `sort=other` 会返回 400。[路由怎样校验排序](#%E8%B7%AF%E7%94%B1%E5%99%A8%E6%80%8E%E6%A0%B7%E5%8C%B9%E9%85%8D%E3%80%81%E5%8A%A0%E8%BD%BD%E5%92%8C%E6%8F%90%E4%BA%A4)

URL 三段在这里跨越不同边界：path `/reports/42` 决定匹配的页面和 `reportId`，query `sort=recent` 决定服务端排序，fragment `#summary` 留在浏览器，用来定位 `id="summary"` 的标题，不随 HTTP 请求发出。

### 服务端组件与客户端组件的分界线

layout 和 page 默认是 Server Component (服务端组件)：可以在服务端读数据库、非公开环境变量或后端 API，这些模块不会因此进入浏览器的 JavaScript。组件需要本地 state、事件处理器、Effect 或浏览器 API 时，才在**最小的交互子树**的文件顶部写 `"use client"`，它就成为 Client Component (客户端组件)。

这条指令划分的是 module graph (模块图)，也就是从这个文件沿 import 能找到的运行时代码。该文件及它导入的运行时模块进入客户端模块图。服务端父层可以先渲染 Server Component，再把它的结果作为 `children` 交给 Client Component。在这条路径里，浏览器拿到的是服务端结果，交互组件只需要知道要把这份内容放在哪里。

服务端传给客户端组件的 props 必须满足 React 的可序列化规则，而且会原样进入发往浏览器的载荷。可序列化不等于保密：只传标题、期间、ID 这类展示字段，不传凭证或内部记录；普通回调和数据库连接也不能作为 props。以 `NEXT_PUBLIC_` 开头的环境变量会编进客户端 bundle，服务端密钥不能用这个前缀命名。

本例的分界：读取上游、校验响应、决定排序都在服务端；只有搜索框和本地过滤是客户端组件 `ReportSearch`。

### 首屏：RSC payload → HTML → hydration

搜索框属于客户端组件，但用户在 JavaScript 就绪前也可能看到它的 HTML。组件边界决定要把哪些代码交给浏览器，首屏 HTML 则决定用户先看到什么。首次打开文档时，这块区域经历三步。

1. **RSC payload (React Server Component Payload，服务端组件载荷)。** Server Component 先渲染成一份载荷，里面有服务端组件的渲染结果、Client Component 的位置占位与 JavaScript 文件引用，以及传给客户端组件的 props。
2. **初始 HTML。** Next.js 用这份载荷加上 Client Component 生成 HTML。这一步是 SSR (服务端渲染)，给首次文档可显示的标记，不会因此把 Server Component 的代码发给浏览器。
3. **hydration (水合)。** 浏览器可以先显示 HTML，再用载荷对齐现有内容和组件树，由客户端 JavaScript 接上搜索框的事件处理器和状态。

流式页面可以逐区完成，数据交付和水合交错进行；下图画的是一个交互区域从“看得见”到“能操作”的条件。

![首次文档用 HTML 先显示页面，再由载荷和客户端 JavaScript 接上交互；后续导航用新的 RSC 载荷更新组件树](../../frontend/ui-state/resources/next-rsc-and-hydration.svg)

右栏从左栏最后一格继续。先输入 `April`，此时两行中只显示 April。点“最早优先”后，客户端用新的 RSC payload 更新现有组件树。`ReportSearch` 的位置、类型和 key 若保持，输入仍是 `April`，所以屏幕看起来没变。清空搜索框就能看见新的完整顺序 April、May。卸载子组件或重载文档时，这份本地搜索词会随组件消失。

服务器生成的 HTML 要与客户端首轮渲染一致，否则会出现 hydration mismatch (水合不匹配)，常见原因和处理见[水合时怎样保持首轮输出一致](#hydration%EF%BC%9A%E5%AE%A2%E6%88%B7%E7%AB%AF%E9%A6%96%E8%BD%AE%E5%BF%85%E9%A1%BB%E5%92%8C%E6%9C%8D%E5%8A%A1%E7%AB%AF%20HTML%20%E4%B8%80%E8%87%B4)。

### 用 Suspense 分块等待

摘要和列表都拿到参数后才发请求。用 `Promise.all` 可以并行发出两次读取再一起展示，适合必须同时解读的结果。若列表人为延迟 700 ms，一起展示就会让快摘要也至少等这 700 ms。本例保留并行读取，只把两块区域的等待拆开。

1. 外层 `ReportPage` 立即返回标题 `<h1 id="summary">`，并把**尚未解包**的 `params`、`searchParams` Promise 交给 Suspense 里的 `ReportContent`；参数没到时显示“正在读取排序…”。
2. `ReportContent` 解包参数，然后开始两次读取。`getRows("42", sort)` 需要排序，`getSummary("42")` 只用报表 ID。示例将两者集中发起、各把 Promise 交给一个局部 Suspense。
3. 摘要先完成就先显示“行数：2”，不必等列表；列表完成后，把 May、April 的展示字段作为 props 交给 `ReportSearch`。

![报表参数在外层等待边界内解包，然后并行请求摘要与列表，每份结果接回自己的区域](../../frontend/ui-state/resources/next-reports-suspense.svg)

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

示例在服务边界把 `response.json()` 当作 `unknown`，逐行检查并投影成只含展示字段的 DTO (Data Transfer Object，数据传输对象)，避免把上游行里可能存在的内部字段带进 RSC payload；摘要的 `rowCount` 也必须是非负安全整数（见 [TypeScript 能保证什么](#34.%20TypeScript%20%E8%83%BD%E4%BF%9D%E8%AF%81%E4%BB%80%E4%B9%88%EF%BC%8C%E5%A4%96%E9%83%A8%E6%95%B0%E6%8D%AE%E5%8F%88%E8%AF%A5%E6%80%8E%E6%A0%B7%E9%AA%8C%E8%AF%81%EF%BC%9F)）。本例没有身份提供者，省略了鉴权接线；真实读取要先验证会话，再确认用户有权看报表 42。数据量大、需要分页，或过滤受权限影响时，把条件写进 URL，由服务端按条件查询，而不是把全部行发给浏览器再本地过滤。

### 缓存存在哪一层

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

### 等待与失败各有自己的边界

摘要和列表分别等待。若摘要失败，产品可以只替换摘要区域，也可以让整个报表段显示统一的错误界面。下面用段级文件说明两种边界分别包住哪些组件，本例选择把读取异常交给整个报表段。

`app/reports/[reportId]/loading.tsx` 会自动在该段的 Page 及其后代外建立一个 Suspense 边界，子树没准备好时显示整段的等待壳。它不包住同目录的 `layout.tsx`，也不捕获读取失败；layout 自己若要等未缓存的数据，需要在对应位置另设等待边界。本例 Page 能立即返回标题，并把等待放进更小的边界，所以段级 loading 是否真的可见取决于导航和完成时序。

`app/reports/[reportId]/error.tsx` 必须是 Client Component，它捕获本段 Page 和子段的错误，但不捕获同段 `layout.tsx` 抛出的错误，那会交给更上一级的边界；根 `layout.tsx` 失败时由 `app/global-error.tsx` 接手，它要自己包含 `html` 与 `body`。本例故意让请求失败和不合约的响应抛出异常，以演示段级边界：摘要请求一失败，整个报表页段都换成 fallback，而不只是摘要那一小块。产品若把上游 503 视作可预期状态，也可以在数据组件里捕获它，呈现局部失败，不把整段判为异常。哪类错误该由哪个边界接住，见 [React 错误边界](#46.%20%E9%94%99%E8%AF%AF%E5%8F%91%E7%94%9F%E5%9C%A8%E5%93%AA%E9%87%8C%EF%BC%8C%E5%86%B3%E5%AE%9A%E4%BA%86%E8%B0%81%E8%83%BD%E6%8E%A5%E4%BD%8F%E5%AE%83%EF%BC%9F)。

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

### Server Action 不是私有接口

加“标记已读”时，可以用表单或 `fetch` 提交到 Route Handler，再由页面处理等待、错误和刷新。端点要供移动端或外部系统使用时，这种显式 HTTP 契约很合适。只有本页表单会调用时，可以把表单提交与界面更新接到同一个 Server Action。

Server Action (服务端动作)是用于变更的 Server Function (服务端函数)，用 `"use server"` 标记，客户端通过 POST 调用。它依赖 React 和 Next.js 的调用约定，在网络上仍是可以直接请求的端点。每次调用都要重新认证调用者、授权这次操作、校验输入。

### 排序、Back 与取消

报表若同时放出 recent 和 oldest 两个链接，按链接预取可能各发一次请求。本例启用部分预取后，两者可以共用一个报表外壳，默认在导航时才解析目标 URL 的参数。预取仍会提前用掉网络流量，少有人点的链接可用 `prefetch={false}` 关闭。

点“最早优先”后，浏览器用目标 `oldest` 的载荷更新组件树，列表的服务端输入变为 April、May。等候期间看到旧内容还是占位，取决于预取是否已经拿到这部分、动态内容何时完成。观察这个案例时按 Next 的导航结果记录地址和画面，前章 React Router 的三列时序适用于它自己的 Data Mode。

Back 把地址恢复成 `sort=recent`，但可能复用客户端已有的路由结果，也可能重新请求载荷；不能断言一定发生了上游读取，也不保证恢复某个旧数据快照。数据没变时顺序仍是 May、April；URL 固定的只是排序条件。

服务端组件没有 React Router loader 那样的 `request.signal`。切换路由不等于 Next 已经取消了服务器端的 fetch 或数据库操作。只有客户端自己创建的 fetch，才能用客户端 `AbortController` 在组件清理时取消等待；服务端的工作要靠请求超时、幂等性和一致性约束兜底（见[取消与超时停得住什么](#28.%20%E5%8F%96%E6%B6%88%E3%80%81%E8%B6%85%E6%97%B6%E5%92%8C%E5%B9%B6%E5%8F%91%E4%B8%8A%E9%99%90%E5%90%84%E8%87%AA%E5%81%9C%E5%BE%97%E4%BD%8F%E4%BB%80%E4%B9%88%EF%BC%9F)）。

这份主例的等价版本（路径为 `/reports`、不含动态段）在隔离的生产运行中检查过：Next.js 16.4.6、React 19.3.1、Node 26.13.0、Chrome 157，本地合成上游。排序、Back 和输入保留都符合上文；列表延迟 700 ms 时摘要先出现、列表仍显示等待；摘要第一次失败后，重试仍按当前的 `oldest` 读取。真实的身份授权和不同托管链路仍由应用接线决定。

### 识别旧版 Pages Router 代码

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

### 从服务端载荷回到查询缓存

这里由 Next 交付排好序的行，浏览器保留搜索词。若同一页还有不经过导航的刷新或行内操作，可以让客户端查询缓存持有行副本。下一章沿用报表 42 和路由已提交的 `sort`，看缓存怎样在两个排序之间选择正确结果。[服务端数据怎样缓存、刷新和乐观更新，迟到的响应又归谁？](#42.%20%E6%9C%8D%E5%8A%A1%E7%AB%AF%E6%95%B0%E6%8D%AE%E6%80%8E%E6%A0%B7%E7%BC%93%E5%AD%98%E3%80%81%E5%88%B7%E6%96%B0%E5%92%8C%E4%B9%90%E8%A7%82%E6%9B%B4%E6%96%B0%EF%BC%8C%E8%BF%9F%E5%88%B0%E7%9A%84%E5%93%8D%E5%BA%94%E5%8F%88%E5%BD%92%E8%B0%81%EF%BC%9F)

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
## 42. 服务端数据怎样缓存、刷新和乐观更新，迟到的响应又归谁？

从 oldest 按 Back 回到 recent 时，路由能恢复读取条件。如果 recent 的行刚读过，页面能否立即用上它们？当 oldest 的响应这时才到，又该写到哪里？本章让路由继续交付已提交的 `sort`，把浏览器里的报表行副本交给查询缓存。读路径走通后，再看怎样在服务端确认之前显示一次行内修改。[路由与 loader](#40.%20%E8%B7%AF%E7%94%B1%E6%80%8E%E6%A0%B7%E6%8A%8A%20URL%20%E5%8F%98%E6%88%90%E5%B7%B2%E6%8F%90%E4%BA%A4%E7%9A%84%E6%95%B0%E6%8D%AE%E5%92%8C%E7%95%8C%E9%9D%A2%EF%BC%9F)

### 案例：同一份报表、两个排序、两个账户

打开账户 `acct-a` 下的 `/reports/42?sort=recent#summary`。首屏附带 May（`r-104`）、April（`r-103`）两行和它们所属的账户、报表、排序。查询缓存接过这份结果，负责后续读取和刷新。每行多了一个“标为已审阅”按钮，用来把 `reviewed` 从 `false` 改为 `true`。

用户依次做这些事：先看 recent（May、April），切到 oldest（April、May），在 oldest 下把 April 标为已审阅，最后切换到账户 `acct-b`。我们要保证三件事：每个排序显示自己那份服务端结果；April 的已审阅状态在保存期间立即可见、失败后撤去、成功后与服务器一致；`acct-a` 的行永远不会出现在 `acct-b` 下。

只在导航时取数，用[路由 loader](#40.%20%E8%B7%AF%E7%94%B1%E6%80%8E%E6%A0%B7%E6%8A%8A%20URL%20%E5%8F%98%E6%88%90%E5%B7%B2%E6%8F%90%E4%BA%A4%E7%9A%84%E6%95%B0%E6%8D%AE%E5%92%8C%E7%95%8C%E9%9D%A2%EF%BC%9F)就够了。留在页面时也要刷新，可以用 [Effect 读取并守住结果归属](#37.%20React%20%E6%80%8E%E6%A0%B7%E6%8A%8A%E4%B8%80%E6%AC%A1%E7%94%A8%E6%88%B7%E6%93%8D%E4%BD%9C%E5%8F%98%E6%88%90%E7%95%8C%E9%9D%A2%E6%9B%B4%E6%96%B0%EF%BC%9F)。若列表和详情都要读同一份行，两处各自读取会重复请求。从 oldest 切回 recent 时，也要另存 recent 才能复用。

查询缓存按键存储结果，让组件订阅当前这份数据。路由仍管理排序，取数函数仍负责访问服务和校验响应。应用要定义键的输入、失效时机，以及换账户时怎样清理。

示例用 TanStack Query v5（官方 v5 Latest 文档，核对于 2026-11-12；相关章节的本地复现版本为 5.107.1）。机制本身不依赖这个库，本章末尾另给 ahooks 的对应实例。

### 查询键就是结果的身份

若缓存只用报表号 `42` 作键，oldest 的行会覆盖 recent，两个账户也会共用一格。把决定结果的参数都列进 query key (查询键)，每种读取条件就有自己的格。查询函数 `queryFn` 用这一组参数去取数。本例的键是：

~~~ts
["reports", "acct-a", "42", "rows", "recent"]
~~~

图中从左到右沿账户、报表、数据类型、排序走到具体结果。完整键读写一格。对单张报表标记数据失效时，选到 `"rows"` 为止的前缀，可以覆盖其全部排序。退出账户时用更短的账户前缀移除整组缓存。图展示的是 A 的两个排序都已有结果后、B 尚未读取的时刻。

![报表行查询键按账户、报表、rows、排序分层；报表前缀用于失效全部排序，账户前缀用于整体移除，acct-b 下没有缓存](../../frontend/ui-state/resources/react-query-key-tree.svg)

若再加筛选、搜索词或页码，将它们放进键的各段或同一个参数对象。默认的 `#summary` 只负责浏览器定位。如果应用主动把某个片段转换为读取条件，才把转换后的值放进键。

| 阶段 | 当前键 | 列表与提示 |
|---|---|---|
| 初始路由 | `…/rows/recent` | 路由随页面交付的 May、April 作为这个键的初始数据，直接显示 |
| 点“最早优先” | 路由提交 `sort=oldest`，键变为 `…/rows/oldest` | 该键无缓存时，将同账户、同报表的完整首屏行排成 April、May，标明尚待确认，禁用行内操作 |
| oldest 响应到达 | 只写 `…/rows/oldest` | 列表显示这份结果。若 recent 原先还在后台刷新，其响应只能写 recent 键 |
| 切换到 `acct-b` | `["reports", "acct-b", "42", "rows", sort]` | 没有 B 的缓存或路由行时，显示等待或空状态；绝不把 A 的行当成 B 的结果 |

第二行的本地重排只适用于同一账户下同一报表、成员完全相同的一组行。换报表或改变筛选、搜索、页码时，旧集合即使重新排序也无法补出缺少的行，页面要等当前键的结果。

### 异步结果按身份归属

先发 recent，再发 oldest。如果回调都只负责“把响应设为当前列表”，先返回的 oldest 会被后返回的 recent 覆盖。解决办法是在发起时保留请求所属的账户、筛选等输入，收到结果时用那组值选择落点。身份可以保存在闭包、查询键、提交参数或 Redux action 的 `meta`（元数据）里。

- **存哪一份结果。** 有多个缓存格时，仍可采用的响应写进自己的格，当前视图只订阅当前键。只有一个预览或表单槽时，响应要匹配那里当前等待的身份才可写入。
- **同一份结果的哪一轮。** 从 recent 切到 oldest 又回 recent，查询键可以相同，两次读取却是不同的尝试。若自己的实现允许它们同时在途，需用请求编号判断当前等哪一轮。服务端数据能否替换已知结果，还要看读写契约或服务端提供的版本。请求先后本身说明的是客户端在等什么。
- **写入成功后的两个去向。** 回执即使已不属于当前表单，仍要用提交时的身份处理原资源的缓存，例如核对并更新仍可用的副本，或让它下次读取时重新验证。是否更新当前表单，要另查编辑会话和提交身份。

取消负责尽早停止工作。采用结果前照样要做归属判断，服务端已经发生的写入则由服务端协议处理。[取消与超时停得住什么？](#28.%20%E5%8F%96%E6%B6%88%E3%80%81%E8%B6%85%E6%97%B6%E5%92%8C%E5%B9%B6%E5%8F%91%E4%B8%8A%E9%99%90%E5%90%84%E8%87%AA%E5%81%9C%E5%BE%97%E4%BD%8F%E4%BB%80%E4%B9%88%EF%BC%9F)

下图让两份读取都完成。在第 ④ 步，查询缓存仍可保留 recent 的结果，单槽界面则只认 oldest。这与下文使用 `signal`、可能提前取消 recent 的代码是同一原则下的两个时序。

![同一组发起与到达次序下，查询缓存把迟到的 recent 结果写进自己的格但不显示，单槽状态把它与当前所有者比较后丢弃](../../frontend/ui-state/resources/async-result-landing.svg)

下表是本书各处的实例。它们的身份长得不一样，机制相同：

| 场景 | 发起时记住什么 | 返回时在哪里核对 | 过期或不匹配时 | 详见 |
|---|---|---|---|---|
| Effect 里手写请求 | 发起时捕获的请求编号和排序 | cleanup 检查本轮回调是否有效，render 检查结果能否确认当前选择 | 清理后丢弃。清理前写入的旧结果也无法确认新选择 | [React 更新模型](#37.%20React%20%E6%80%8E%E6%A0%B7%E6%8A%8A%E4%B8%80%E6%AC%A1%E7%94%A8%E6%88%B7%E6%93%8D%E4%BD%9C%E5%8F%98%E6%88%90%E7%95%8C%E9%9D%A2%E6%9B%B4%E6%96%B0%EF%BC%9F) |
| 页面处理器里的请求 | 递增的请求序号，配合中止 | 组件持有的最新序号 | 丢弃，并中止旧请求 | [失败该由哪一层处理](#30.%20%E4%B8%80%E6%AC%A1%E5%A4%B1%E8%B4%A5%E8%AF%A5%E7%94%B1%E5%93%AA%E4%B8%80%E5%B1%82%E5%A4%84%E7%90%86%EF%BC%9F) |
| 防抖搜索、请求 Hook | 请求代次（generation），每次输入或参数变化加 1 | ref 里的最新代次 | 丢弃 | [包装函数](#25.%20%E6%80%8E%E6%A0%B7%E5%8C%85%E8%A3%85%E4%B8%80%E4%B8%AA%E5%87%BD%E6%95%B0%E8%80%8C%E4%B8%8D%E5%BC%84%E4%B8%A2%E5%8F%82%E6%95%B0%E3%80%81this%20%E5%92%8C%E7%BB%93%E6%9E%9C%EF%BC%9F)；ahooks 实例见本章末 |
| 路由导航 | 每次导航本身 | 路由器的当前导航 | 丢弃，并 abort `request.signal` | [路由与 loader](#40.%20%E8%B7%AF%E7%94%B1%E6%80%8E%E6%A0%B7%E6%8A%8A%20URL%20%E5%8F%98%E6%88%90%E5%B7%B2%E6%8F%90%E4%BA%A4%E7%9A%84%E6%95%B0%E6%8D%AE%E5%92%8C%E7%95%8C%E9%9D%A2%EF%BC%9F) |
| 查询缓存 | query key：输入本身就是身份 | 每个键一格 | 写进自己的格，不显示 | 本章 |
| mutation 回执 | 提交时的 variables（账户、报表、排序、行 ID） | 提交时指向的键和行 | 更新原键里仍存在的副本，按报表前缀标记失效 | 本章 |
| Redux 异步请求 | `createAsyncThunk` 的 `meta.requestId` | state 里的 `currentRequestId` | 丢弃 | [Redux 与异步工作流](#43.%20Redux%20%E6%80%8E%E6%A0%B7%E7%AE%A1%E7%90%86%E8%B7%A8%E7%BB%84%E4%BB%B6%E7%9A%84%E5%AE%A2%E6%88%B7%E7%AB%AF%E7%8A%B6%E6%80%81%E5%92%8C%E5%BC%82%E6%AD%A5%E8%AF%B7%E6%B1%82%EF%BC%9F) |
| 编辑抽屉的打开 | open intent：`sessionId + accountId + reportId` | 当前打开意图 | 只写自己的详情缓存，不初始化抽屉 | [编辑会话与条件写入](#44.%20%E7%BC%96%E8%BE%91%E8%A1%A8%E5%8D%95%E6%80%8E%E6%A0%B7%E5%9C%A8%E5%88%AB%E4%BA%BA%E5%90%8C%E6%97%B6%E4%BF%AE%E6%94%B9%E6%97%B6%E5%AE%89%E5%85%A8%E4%BF%9D%E5%AD%98%EF%BC%9F) |
| 字段异步校验 | validation ticket：`sessionId + clientId + generation + snapshot` | 每个字段的最新 ticket | 返回 stale，不改字段错误 | 同上 |
| 保存尝试 | `sessionId + submitId` | 当前会话的 attempt owner | 只更新缓存，不改当前表单 | 同上 |

用响应到达时的 props 推断它属于谁，可能把 `oldest` 的行写到刚切回的 `recent`。同理，数组下标在换序后可能指向另一行。即使两份结果内容相等，还是要按发起时的键和请求身份判断归属。

### 首屏数据、占位与新鲜度

若必须拿到最新数据才能展示，可以等本次读取完成。这里路由刚交付了 recent，挂载时再发同一请求并不总有必要。可以先展示这份已知归属的数据，再按新鲜期决定是否刷新。

**`initialData` (初始数据)** 可以把首屏随路由交付的行写进空缓存。账户、报表和排序都要与当前键相符。若路由知道这批数据的时间，给 `initialDataUpdatedAt` 传毫秒时间戳。否则缓存会从客户端初始化时刻起算新鲜期，可能把较早的数据多留一会儿。

**`placeholderData` (占位数据)** 不写入缓存，查询结果带 `isPlaceholderData` 标记。它常用来在切换键时暂留上一个键的行。用之前先确认上一个键的账户就是当前账户，在界面上标明这些行尚未得到新条件的确认，并禁止在占位行上操作；绝不能拿其他账户的数据作占位。本例主线不用它，而是在成员完全相同的同账户行上做本地重排。

**`staleTime` (新鲜期)** 决定客户端把数据当作新鲜的时长。本例设 30 秒。在默认策略下，挂载、标签页重新可见或网络恢复时，只有过期了才会自动重取。手动失效可以提前让数据过期。用户切到 oldest 再按 Back 时，路由把 `sort` 恢复成 recent，组件先用该键的缓存，再按新鲜度决定是否后台重取。

### 用 status 和 data 一起决定显示

先看 `data` 是否有可显示的结果。空数组表示读到了零行，`undefined` 表示还无数据。`status` 区分等待首次结果、成功和失败，`fetchStatus` 区分正在读取、暂停待网和空闲。后台刷新失败时，同一个键可能同时有 `status: "error"` 和上次成功的 `data`，可以保留行并说明刷新失败。

本例用普通 `useQuery` 从返回值画错误提示。若要把无数据时的失败交给区域错误边界，可以接上 `throwOnError` 或使用 `useSuspenseQuery`。已有数据时，是否保留旧画面要看查询的错误策略。[查询错误怎样交给边界](#%E6%9F%A5%E8%AF%A2%E9%94%99%E8%AF%AF%E6%80%8E%E6%A0%B7%E4%BA%A4%E7%BB%99%E8%BE%B9%E7%95%8C%EF%BC%88TanStack%20Query%20v5%20%E5%AE%9E%E4%BE%8B%EF%BC%89)

| 查询状态 | 判断 | 显示 |
|---|---|---|
| 新键尚无缓存 | `status: pending`，通常 `fetching`；断网时 `paused` | 能用同账户、同报表的完整路由行时先排好并提示未确认。等待或断网暂停时禁用行操作 |
| 已有缓存，后台刷新中 | `success` + `fetching` | 保留行，加轻量的“正在更新”提示 |
| 成功但没有行 | `success`，`data` 为 `[]` | “此报表没有匹配的行”；这是空结果，不是错误 |
| 首次读取失败 | `error`，`data` 为 `undefined` | 有可用的路由行时保留并说明“确认失败”。提供重新读取的入口 |
| 后台刷新失败 | `error`，`data` 仍在 | 保留上次成功的行，说明“刷新失败” |
| 旧键的请求在切换后完成 | 结果属于旧键 | 旧结果留在自己的格里，不显示在当前键下 |

### 乐观更新：在界面层叠加待处理的值

等服务器确认后再显示“已审阅”，适合必须先知道服务端裁决的操作。这里想让 April 的标记立即变化，可以先改查询缓存并在失败时恢复快照。但如果保存期间读到了 May 的新标题，整表回滚也会抹掉这个新结果。

假设 `acct-a` 的报表 42 已经显示 oldest 的结果，用户点 April 的“标为已审阅”。这次 mutation (服务端变更) 的提交参数是 `{ accountId: "acct-a", reportId: "42", sort: "oldest", id: "r-103", reviewed: true }`。保存期间，组件把这份待处理的 variables (提交变量) 与当前账户、报表、排序和行 ID 对上，只在显示时把 April 的 `reviewed` 改成 `true`。查询缓存仍保存已确认的行。

![保存期间查询缓存与待处理 mutation 变量合成界面的状态图](../../frontend/ui-state/resources/react-server-state-overlay.svg)

这层待处理的显示称为 overlay (界面覆盖层)。图里的两份输入都属于报表 42，对应的读取已因标签页重新可见而更新。缓存中的 April 仍是 `false`，May 已经有了新标题。叠上 April 的待处理变量，两个变化就能一起显示。接下来假设保存失败，保存结算回调 `onSettled` 发起的校准重取也失败。

| 时点 | `acct-a/oldest` 的缓存；匹配的待处理变量 | 界面 |
|---|---|---|
| 标签页重新可见后取到结果，保存仍在等待 | April `reviewed=false`，May 是新标题；变量为 April `reviewed=true` | April 显示 `true`；May 显示新标题 |
| 保存失败，`onSettled` 重取中 | 缓存不变；mutation 仍算 pending | 同上 |
| `onSettled` 重取结束（也失败） | 缓存保留上次重取结果，提交变量退出 pending | overlay 消失，April 回到 `false`，May 新标题仍在 |

成功分支更简单：`onSuccess` 用这次提交的 variables（而不是可能已切换的组件 props）找到原来的键，把服务器返回的 April 行写进去；`onSettled` 让该报表的整个行前缀失效。联网且查询活跃时，匹配的活跃查询立即重取；非活跃的排序只标为失效，等下次使用时再读。`onSettled` 返回的 Promise 完成前，mutation 仍处于 pending，所以 overlay 会一直盖到校准读取结束，不会在“保存成功、校准未到”的间隙闪回旧值。

### 整表快照回滚为什么会丢数据

另一种常见做法是在 `onMutate` 里直接改缓存，并保存整表快照：

~~~tsx
onMutate: async (change, context) => {
  const key = rowKeys.list(change.accountId, change.reportId, change.sort);
  await context.client.cancelQueries({ queryKey: key, exact: true });
  const previous = context.client.getQueryData<Row[]>(key);
  context.client.setQueryData<Row[]>(key, rows =>
    rows?.map(row => row.id === change.id ? { ...row, reviewed: change.reviewed } : row));
  return { key, previous };
},
onError: (_error, _change, snapshot, context) => {
  if (snapshot?.previous !== undefined) {
    context.client.setQueryData(snapshot.key, snapshot.previous);
  }
},
~~~

整表回滚要求保存期间没有其他写入碰这个键。`cancelQueries` 只取消调用那一刻在途的读取。图中从写入乐观缓存后推进 31 秒，已超过 30 秒新鲜期，标签页重新可见又触发一次读取。这个新请求能写入缓存，所以随后回滚会把 May 的新标题擦掉。

~~~mermaid
%%{init: {"sequence": {"mirrorActors": false, "actorMargin": 40, "width": 130}}}%%
sequenceDiagram
    participant UI as 界面
    participant C as 查询缓存<br/>acct-a/oldest
    participant M as mutation
    participant S as 服务端
    UI->>M: 点 April“标为已审阅”
    M->>C: onMutate：cancelQueries<br/>只取消此刻在途的读取
    Note over M: 存快照 previous<br/>April false，May 旧标题
    M->>C: 写入 April reviewed=true<br/>（乐观值）
    M->>S: 发出保存请求
    Note over UI,S: 时钟推进 31 秒，超过 30 秒的 staleTime；标签页重新可见
    C->>S: 标签页重新可见触发重取
    S-->>C: April false，May 新标题
    Note over C: 乐观的 true 被盖掉
    S-->>M: 保存失败
    M->>C: onError：写回快照 previous
    Note over C: April false，May 旧标题<br/>✕ May 的新标题丢失
~~~

快照代表的是“某一刻的整张表”，回滚时它已不是权威值。

选择 overlay 时，需要在每个想提前显示的地方按身份合成待处理值。只读查询缓存的组件仍显示权威副本。直接改缓存可让多个读者一起看到乐观值。使用整表快照回滚时，要保证同一个键在保存期间没有并行写入。

### 同时只允许一次保存

单个按钮可以靠自身的 pending 状态防止重复点击，但这里还会从其他报表行或快捷键触发保存。新的组件实例也未必知道上一笔尚未结束。为简化本例的成功与校准顺序，共享门闩让所有入口看到同一笔正在运行的保存。代价是不同报表行也要串行等待。

本例在同一个 QueryClient 内共享 mutation key。`useIsMutating({ mutationKey })` 控制所有行按钮的可用状态。`submit` 启动前再读 `client.isMutating({ mutationKey })`，这样快捷键也要经过相同检查。调用方统一用 `submit` 进入写入。

若允许多行并发提交，`useMutationState` 会返回多份 pending variables。先按账户、报表、排序和行 ID 过滤。同一行有多份时，还要定一条冲突规则，例如按 `submittedAt` 显示最近提交的待处理值。

### 保存成功之后，读取仍可能更旧

上面的成功路径假设：保存之后发起的校准读取能看到刚才的写入。这叫 read-your-writes (读己之写)，它是服务端读取契约的一部分，客户端无法自行保证；它能保证什么、版本门槛怎样设，见[版本号和 read-your-writes 能保证什么？](../../engineering-foundations/data/caching-and-staleness.md#%E7%89%88%E6%9C%AC%E5%8F%B7%E5%92%8C%20read-your-writes%20%E8%83%BD%E4%BF%9D%E8%AF%81%E4%BB%80%E4%B9%88%EF%BC%9F)。若这次读取落到落后的副本上，它会把刚确认的新行换回旧值，而且客户端看到的只是“一次正常的成功读取”。

要么让校准读取到达能看到刚才写入的来源，要么由服务端提供可比较大小的修订号，客户端据此拒绝旧副本。编辑章使用的 ETag 只能判断两个表示是否具有相同标签。遇到另一个标签时，编辑器会重新核实当前表示。[成功回执后先核对缓存](#%E6%88%90%E5%8A%9F%E5%9B%9E%E6%89%A7%E5%90%8E%E5%85%88%E6%A0%B8%E5%AF%B9%E7%BC%93%E5%AD%98)

### 取消停在哪一层

取消分三层，每层只停得住自己那一段：

1. **查询状态。** `queryFn` 读取了 TanStack Query 提供的 `signal` 时，最后一个观察者离开可能触发取消，查询状态回退。若没有读取 `signal`，切键后在途读取通常会完成，并写回旧键。这里讨论的是在途请求的生命周期。
2. **传输。** 网络适配器要把 `signal` 继续传给 `fetch`，浏览器才会中止底层请求。适配器忽略它时，请求仍会完成，但已取消的查询不会接收结果。
3. **服务端。** 无论前两层做了什么，请求一旦到达服务器，服务器都可能继续执行。客户端取消读取只是节省工作，不是授权或写入回滚。

这三层的通用语义见[取消与超时停得住什么](#28.%20%E5%8F%96%E6%B6%88%E3%80%81%E8%B6%85%E6%97%B6%E5%92%8C%E5%B9%B6%E5%8F%91%E4%B8%8A%E9%99%90%E5%90%84%E8%87%AA%E5%81%9C%E5%BE%97%E4%BD%8F%E4%BB%80%E4%B9%88%EF%BC%9F)。

下方代码把 `signal` 传给网络层。切走 recent 时如果已无人观察它，查询可以被取消。归属图画的是原读取仍能完成的情形，例如请求没有使用 `signal`，并非每次切键都一定回填旧缓存。

### 缓存生命周期与账户隔离

查询缓存和页面上任何“已确认”的数据，都只是服务端状态的副本，不是授权来源：每次读写仍由服务端按当前主体逐次授权，见[服务怎样逐次确认这个主体能对这份资源做这个动作？](../../engineering-foundations/services/per-request-authorization.md)。客户端这一侧的账户隔离要分三处做：

- **键。** 账户进键，组件读到的缓存自然按账户隔开。
- **组件身份。** 示例以账户和报表共同作为 React key。切换其中任一项时重建列表组件，清除旧视图的本地状态。
- **生命周期。** 退出登录或权限范围变化时，若旧账户的数据不该留在客户端，要按账户前缀显式移除缓存（`removeQueries`），而不只是失效。

同一份行若另有详情键，也要按账户更新或失效，不能只修当前列表。任何账户对不上的备用显示，都不应临时展示旧账户的行。

### 实例：TanStack Query v5 的报表行组件

下面的组件从路由接收已提交的 `accountId`、`reportId`、`sort` 和排序回调。首屏行另带它实际所属的账户、报表、排序和时间。三个条件都相符才写入初始缓存，仅排序不同时才可在这组完整行上本地重排。`QueryClient` 由祖先的 `<QueryClientProvider>` 提供。

`fetchRows` 和 `saveReviewed` 代表应用的网络函数。它们按参数请求指定报表，由服务端逐次授权，再检查 HTTP 状态和 JSON 结构。保存回执还需验证 `saved.id` 与提交 ID 相同，才交给 `onSuccess` 更新行。[TypeScript 能保证什么，外部数据又该怎样验证？](#34.%20TypeScript%20%E8%83%BD%E4%BF%9D%E8%AF%81%E4%BB%80%E4%B9%88%EF%BC%8C%E5%A4%96%E9%83%A8%E6%95%B0%E6%8D%AE%E5%8F%88%E8%AF%A5%E6%80%8E%E6%A0%B7%E9%AA%8C%E8%AF%81%EF%BC%9F)

> [!example]- 报表行查询与 overlay 乐观更新（TanStack Query v5）
>
> ~~~tsx
> import {
>   useIsMutating, useMutation, useMutationState, useQuery, useQueryClient
> } from "@tanstack/react-query";
>
> type SortOrder = "recent" | "oldest";
> type Row = {
>   id: string;
>   period: string;
>   periodStart: string; // 规范化的 YYYY-MM-DD，可按字典序排序
>   title: string;
>   reviewed: boolean;
> };
>
> const rowKeys = {
>   account: (accountId: string) => ["reports", accountId] as const,
>   lists: (accountId: string, reportId: string) =>
>     [...rowKeys.account(accountId), reportId, "rows"] as const,
>   list: (accountId: string, reportId: string, sort: SortOrder) =>
>     [...rowKeys.lists(accountId, reportId), sort] as const,
>   markReviewed: () => ["reports", "mark-reviewed"] as const
> };
>
> type MarkReviewed = {
>   accountId: string; reportId: string; sort: SortOrder; id: string; reviewed: boolean;
> };
>
> declare function fetchRows(
>   accountId: string, reportId: string, sort: SortOrder, signal: AbortSignal
> ): Promise<Row[]>;
> declare function saveReviewed(
>   accountId: string, reportId: string, id: string, reviewed: boolean
> ): Promise<Row>;
>
> function sortRows(rows: Row[], sort: SortOrder) {
>   return [...rows].sort((a, b) => {
>     const order = a.periodStart.localeCompare(b.periodStart);
>     return sort === "recent" ? -order : order;
>   });
> }
>
> type ReportRowsProps = {
>   accountId: string;            // 当前已登录/选中的账户
>   reportId: string;             // 路由参数
>   sort: SortOrder;              // 已提交的排序
>   onSortChange: (sort: SortOrder) => void;
>   initialAccountId: string;     // 初始行所属的账户、报表与排序
>   initialReportId: string;
>   initialSort: SortOrder;
>   initialRows: Row[];
>   initialRowsUpdatedAt: number | undefined;
> };
>
> function useRows(p: ReportRowsProps, hasMatchingInitialRows: boolean) {
>   const routeRowsMatchKey = hasMatchingInitialRows && p.sort === p.initialSort;
>   return useQuery({
>     queryKey: rowKeys.list(p.accountId, p.reportId, p.sort),
>     queryFn: ({ signal }) => fetchRows(p.accountId, p.reportId, p.sort, signal),
>     initialData: routeRowsMatchKey ? p.initialRows : undefined,
>     initialDataUpdatedAt: routeRowsMatchKey ? p.initialRowsUpdatedAt : undefined,
>     staleTime: 30_000
>   });
> }
>
> function useMarkReviewed() {
>   const client = useQueryClient();
>   const mutation = useMutation({
>     mutationKey: rowKeys.markReviewed(),
>     mutationFn: (c: MarkReviewed) => saveReviewed(c.accountId, c.reportId, c.id, c.reviewed),
>     // 用提交时的 variables 定位键，不读组件当前 props。
>     onSuccess: (saved, c, _onMutateResult, context) => {
>       context.client.setQueryData<Row[]>(
>         rowKeys.list(c.accountId, c.reportId, c.sort),
>         rows => rows?.map(row => (row.id === saved.id ? saved : row))
>       );
>     },
>     // 返回 Promise：校准重取结束前 mutation 仍为 pending，overlay 不会闪回。
>     onSettled: (_data, _error, c, _onMutateResult, context) =>
>       context.client.invalidateQueries({ queryKey: rowKeys.lists(c.accountId, c.reportId) })
>   });
>
>   function submit(change: MarkReviewed) {
>     // 提交级门闩：其他入口也必须经过这里。
>     if (client.isMutating({ mutationKey: rowKeys.markReviewed() }) > 0) return;
>     mutation.mutate(change);
>   }
>   return { isError: mutation.isError, isPending: mutation.isPending, submit };
> }
>
> export function ReportRowsRoute(props: ReportRowsProps) {
>   const scopeKey = JSON.stringify([props.accountId, props.reportId]);
>   return <ReportRows key={scopeKey} {...props} />;
> }
>
> function ReportRows(props: ReportRowsProps) {
>   const { accountId, reportId, sort, onSortChange, initialAccountId, initialReportId, initialRows } = props;
>   const hasMatchingInitialRows = accountId === initialAccountId && reportId === initialReportId;
>   const query = useRows(props, hasMatchingInitialRows);
>   const update = useMarkReviewed();
>   const saving = useIsMutating({ mutationKey: rowKeys.markReviewed() }) > 0;
>   const baseRows = query.data ?? (hasMatchingInitialRows ? sortRows(initialRows, sort) : []);
>   const pending = useMutationState<MarkReviewed>({
>     filters: { mutationKey: rowKeys.markReviewed(), status: "pending" },
>     select: m => m.state.variables as MarkReviewed
>   });
>   const visibleRows = baseRows.map(row => {
>     const change = pending.find(c =>
>       c.accountId === accountId && c.reportId === reportId &&
>       c.sort === sort && c.id === row.id);
>     return change ? { ...row, reviewed: change.reviewed } : row;
>   });
>
>   return (
>     <section>
>       <div role="group" aria-label="行排序">
>         <button type="button" aria-pressed={sort === "recent"}
>           onClick={() => onSortChange("recent")}>最近优先</button>
>         <button type="button" aria-pressed={sort === "oldest"}
>           onClick={() => onSortChange("oldest")}>最早优先</button>
>       </div>
>       {query.isPending && (
>         <p role="status">
>           {query.fetchStatus === "paused" ? "等待网络连接…"
>             : hasMatchingInitialRows ? "正在等待服务端确认当前排序…"
>             : "正在读取当前报表…"}
>         </p>
>       )}
>       {query.isFetching && !query.isPending && <p role="status">正在更新…</p>}
>       {query.isError && (
>         <div>
>           <p role="alert">
>             {query.data === undefined
>               ? hasMatchingInitialRows
>                 ? "确认失败，仍显示这张报表的首屏行。"
>                 : "当前报表读取失败。"
>               : "刷新失败；仍显示上次成功的结果。"}
>           </p>
>           <button type="button" onClick={() => query.refetch()}>重试读取</button>
>         </div>
>       )}
>       {update.isError && <p role="alert">保存失败；已撤去待处理显示，可再次提交。</p>}
>       {update.isPending && <p role="status">正在保存…</p>}
>       {query.data?.length === 0 && <p>此报表没有匹配的行。</p>}
>       <ol aria-busy={query.isFetching}>
>         {visibleRows.map(row => (
>           <li key={row.id}>
>             {row.period} — {row.title}
>             <span>{row.reviewed ? "已审阅" : "未审阅"}</span>
>             <button
>               type="button"
>               disabled={!query.data || query.isPlaceholderData || row.reviewed || saving}
>               onClick={() => update.submit({ accountId, reportId, sort, id: row.id, reviewed: true })}
>             >
>               标为已审阅
>             </button>
>           </li>
>         ))}
>       </ol>
>     </section>
>   );
> }
> ~~~

### 实例：ahooks v3.11 的请求 Hook

一个组件只读一次数据时，可以用 [Effect 的清理函数守住结果归属](#37.%20React%20%E6%80%8E%E6%A0%B7%E6%8A%8A%E4%B8%80%E6%AC%A1%E7%94%A8%E6%88%B7%E6%93%8D%E4%BD%9C%E5%8F%98%E6%88%90%E7%95%8C%E9%9D%A2%E6%9B%B4%E6%96%B0%EF%BC%9F)。若还需要刷新、重试和防抖，ahooks（阿里巴巴开源的 React Hooks 库，按 v3.11.0 核对）把这些请求状态封装进 Hook，应用仍负责取数和传输取消。下例只用组件本地状态，省略了可选的 `cacheKey` 共享缓存。

#### useRequest：代次判断过期，cancel 只是忽略

`useRequest(service, options)` 默认在首次渲染后自动请求；`refreshDeps` 里的值变化时，用最新的服务函数再请求一次；等新结果期间，`data` 保留上次成功的值。报表页把已提交的 `sort` 和防抖后的搜索词放进 `refreshDeps`，请求序列就是[路由章给出的那一串](#%E9%A1%B5%E9%9D%A2%E9%87%8C%E5%8F%A6%E8%B5%B7%E7%9A%84%E8%AF%B7%E6%B1%82%E4%B9%9F%E8%A6%81%E8%B7%9F%E5%B7%B2%E6%8F%90%E4%BA%A4%E5%80%BC%E8%B5%B0)。`data` 在新结果到达前仍是旧条件的结果，不代表它已经符合新条件。

它判断过期的方式正是“按身份归属”的单槽版本：每次发起请求，Hook 递增内部的请求代次（count）。v3.11.0 的 `Fetch.runAsync` 在服务 Promise 结算**之后**才比较代次；已过期的请求以 `CancelledError` 拒绝，`run` 会在内部吞掉这个错误。

| 返回值 | 契约 |
|---|---|
| `data / error / loading / params` | 保留的数据、最近记录的错误、当前等待状态、最近一次传给 `run` 的参数；这几项可能来自不同请求 |
| `run` | 启动服务，返回 `void`；失败走 `onError` 等回调 |
| `runAsync` | 启动服务并返回 Promise；调用方要处理失败，被取消的调用也会拒绝 |
| `refresh / refreshAsync` | 用最近一次参数重新请求 |
| `mutate` | 只改 Hook 当前展示的数据；不写服务端，也不同步其他数据所有者 |
| `cancel` | 立即忽略当前请求的结果并结束 `loading`；不是 `AbortController` |

`cancel()` 有两个容易误解的边界。`runAsync` 返回的 Promise 仍要等原服务 Promise 结算后才拒绝，服务 Promise 若永不结算，它也一直 pending；`cancel()` 也不撤销已经发出的网络请求。要停止传输，服务函数本身得接收 `AbortSignal` 并交给 `fetch`。

其他契约：`ready: false` 会阻止请求，手动调用 `run` 也绕不过去；`manual: true` 时要调用 `run` 或 `runAsync` 才请求。服务通过闭包读取 `sort` 时，自动请求不会把它作为参数传给 `run`，所以 `params` 里没有它。v3.11.0 还有 `defaultParams`、`onBefore` / `onSuccess` / `onError` / `onFinally`，以及适合可安全重放读取的 `retryCount` / `retryInterval`。

> [!info] 从 ahooks v2 迁移时的名称变化
> v2 的 `debounceInterval` / `throttleInterval` 在 v3 改名为 `debounceWait` / `throttleWait`；v2 的 `pagination`、`loadMore` 请求选项由 `usePagination`、`useInfiniteScroll` 取代；原来的 `formatResult` 转换要移到服务层。升级前先核对实际依赖版本，不要混用两代选项。

#### usePagination：current 来自最近一次调用

为说明分页，单独把报表 42 的合成行数扩为 45，每页 20。用普通 `useRequest` 时，应用要自己记录页码和总数。从 recent 的第 3 页换到 oldest，若保留页码，就只能看到新排序末尾的 5 行。`usePagination` 可以在排序依赖变化时重新从第 1 页读。

`usePagination` 的服务函数接收 `{ current, pageSize }`，返回解析为 `{ total, list }` 的 Promise。前两页各返回 20 行，第 3 页剩 `45 - 2 × 20 = 5` 行。下表里页码由 Hook 控制。

| 操作 | 服务收到的参数 | 返回行数 | `current` 与总数 |
|---|---|---:|---|
| 打开 recent | `(recent, 1, 20)` | 20 | 1，共 45 |
| 下一页 | `(recent, 2, 20)` | 20 | 2，共 45 |
| 再下一页 | `(recent, 3, 20)` | 5 | 3，已到末页（3 × 20 ≥ 45） |
| 排序切到 oldest | `(oldest, 1, 20)` | 20 | 重置为 1，共 45 |

`pagination.current` 按最近一次**调用**的参数计算，不是按最近一次**成功**。所以第 2 页失败时，`data` 仍可能是第 1 页的行，而 `current` 已是 2；界面要把两者分开说：“第 2 页读取失败；下方仍是最近一次成功结果”，并用 `refresh()` 重试当前页。首次请求失败时没有任何行。若 URL 是页码的来源，分页控件也要从 URL 读、通过导航写；只把 URL 页码传进服务函数，不会让 Hook 自己的 `current` 跟着路由走。

~~~tsx
const { data, loading, error, refresh, pagination } = usePagination(
  ({ current, pageSize }) => fetchRowPage({ reportId, sort, current, pageSize }),
  { defaultPageSize: 20, refreshDeps: [reportId, sort] }
);
const lastPage = !data || pagination.current * pagination.pageSize >= data.total;
// “下一页”在 loading、error 或 lastPage 时禁用；错误时用 refresh() 重试当前页。
~~~

#### useInfiniteScroll：游标属于排序

按页号跳转时继续用分页控件。若读者要顺着列表往下看，就要累积已经拿到的行，并记住下一段从哪里读。`useInfiniteScroll` 把已累计的数据交给服务函数，由它用 cursor (游标，下一段的读取起点)取下一段，再由 Hook 追加新行。游标属于生成它的查询条件，把 recent 的游标交给 oldest 可能被服务端拒绝。

本例固定在同一账户，用报表 ID 和已提交的 `sort` 给子组件定身份。切排序或报表时，新的 Hook 从空列表和空游标开始，旧行会暂时消失。若产品要保留旧行，就要记下它们来自哪个条件，等新首页成功后再允许继续加载。

~~~tsx
type RowPage = { list: Row[]; nextCursor: string | null };

function SortedRowFeed({ reportId, sort }: { reportId: string; sort: SortOrder }) {
  return <RowFeed key={JSON.stringify([reportId, sort])} reportId={reportId} sort={sort} />;
}

function RowFeed({ reportId, sort }: { reportId: string; sort: SortOrder }) {
  const { data, loading, loadingMore, error, noMore, loadMore, reload } = useInfiniteScroll(
    (current?: RowPage) =>
      fetchNextRowPage({ reportId, sort, cursor: current?.nextCursor ?? null }),
    { isNoMore: current => current != null && current.nextCursor === null }
  );
  // 有 data 时失败按钮调用 loadMore（重试同一游标），没有 data 时调用 reload（重试首页）。
  // ...
}
~~~

续页示例回到 May、April 两行，每次只返回一行，便于看出两种排序的游标如何不同。这里分开走一次首页失败和一次续页失败。

| 操作 | 服务输入 → 返回 | 累计 `data.list` | 界面与下一步 |
|---|---|---|---|
| 首次读取 recent | `(recent, null) → [May], recent:page-2` | `[May]` | 可加载下一页 |
| 加载 recent 下一页 | `(recent, recent:page-2) → [April], null` | `[May, April]` | `noMore` 为真 |
| 提交 oldest；key 更换后首页失败 | `(oldest, null) → error` | 空 | 只有“重试首页”；旧 recent 游标已随旧组件丢弃 |
| 重试 oldest 首页 | `reload() → (oldest, null) → [April], oldest:page-2` | `[April]` | 可加载下一页 |
| oldest 续页失败 | `(oldest, oldest:page-2) → error` | `[April]` | 保留首页；“重试这一页”再用同一游标 |
| 续页重试成功 | `(oldest, oldest:page-2) → [May], null` | `[April, May]` | `noMore` 为真 |

改成滚动自动续页时，可另传滚动容器 `target` 与 `threshold`；首屏太短、没填满容器时，Hook 可能自动继续取下一页。若自动滚动和按钮同时存在，两者可能撞上同一个在途游标，应在服务边界合并相同的 `(sort, cursor)` 请求。v3.11.0 修复了空页导致连续自动请求的问题，但仍要处理空列表、错误和没有下一页这三种状态。

### 单个预览槽和有草稿的写入

报表行继续由查询缓存按键管理。先看一条支线：如果用户勾选的多行只需一份当前预览，Redux 怎样在勾选变化时让旧预览作废？[Redux 怎样管理跨组件的客户端状态和异步请求？](#43.%20Redux%20%E6%80%8E%E6%A0%B7%E7%AE%A1%E7%90%86%E8%B7%A8%E7%BB%84%E4%BB%B6%E7%9A%84%E5%AE%A2%E6%88%B7%E7%AB%AF%E7%8A%B6%E6%80%81%E5%92%8C%E5%BC%82%E6%AD%A5%E8%AF%B7%E6%B1%82%EF%BC%9F)

标为已审阅只改一个字段。用户在抽屉里修改多个字段时，还要保留自己的草稿，并防止覆盖另一位管理员先提交的版本。[编辑表单怎样在别人同时修改时安全保存？](#44.%20%E7%BC%96%E8%BE%91%E8%A1%A8%E5%8D%95%E6%80%8E%E6%A0%B7%E5%9C%A8%E5%88%AB%E4%BA%BA%E5%90%8C%E6%97%B6%E4%BF%AE%E6%94%B9%E6%97%B6%E5%AE%89%E5%85%A8%E4%BF%9D%E5%AD%98%EF%BC%9F)

> [!info]- 来源
> TanStack Query 按官方 v5 Latest 文档核对于 2026-11-12；React 按 19.3 文档；ahooks 按 v3.11.0 源码与文档核对于 2026-11-12。
> - 组件内读取的重复请求、竞态和复用成本（本章案例）见 [React — Fetching data](https://react.dev/learn/synchronizing-with-effects#fetching-data) 与 [TanStack Query v5 — Motivation](https://tanstack.com/query/latest/docs/framework/react/overview#motivation)。ahooks 的共享缓存由 [Cache and SWR（v3.11.0）](https://github.com/alibaba/hooks/blob/v3.11.0/packages/hooks/src/useRequest/doc/cache/cache.en-US.md) 中的 `cacheKey` 开启。
> - v5 默认用 `visibilitychange` 触发浏览器中的焦点重取，见 [Migrating to v5 — Window focus refetching](https://tanstack.com/query/latest/docs/framework/react/guides/migrating-to-v5#window-focus-refetching-no-longer-listens-to-the-focus-event)。
> - 查询键应包含会改变 `queryFn` 结果的变量（“查询键就是结果的身份”）：[Query Keys](https://tanstack.com/query/latest/docs/framework/react/guides/query-keys)。fragment 不作为请求目标发送：[RFC 3986 §3.5](https://www.rfc-editor.org/rfc/rfc3986#section-3.5)。
> - “异步结果按身份归属”汇总的各实例：Effect cleanup 防止过期读取写回：[Synchronizing with Effects](https://react.dev/learn/synchronizing-with-effects)；`createAsyncThunk` 的 `meta.requestId`：[createAsyncThunk](https://redux-toolkit.js.org/api/createAsyncThunk)；ahooks 请求代次：[v3.11.0 Fetch.ts](https://github.com/alibaba/hooks/blob/v3.11.0/packages/hooks/src/useRequest/src/Fetch.ts) L61–65、L90–114、L142–154；路由导航取消见 [React Router Race Conditions（v8.5.1）](https://raw.githubusercontent.com/remix-run/react-router/refs/tags/react-router@8.5.1/docs/explanation/race-conditions.md)。原理归纳是本书的综合。
> - `initialData` 写入缓存、`initialDataUpdatedAt`；`placeholderData` 不进缓存并带 `isPlaceholderData`：[Initial Query Data](https://tanstack.com/query/latest/docs/framework/react/guides/initial-query-data)、[Placeholder Query Data](https://tanstack.com/query/latest/docs/framework/react/guides/placeholder-query-data)。
> - `staleTime` 与过期查询的自动重取入口、按前缀失效：[Important Defaults](https://tanstack.com/query/latest/docs/framework/react/guides/important-defaults)、[Query Invalidation](https://tanstack.com/query/latest/docs/framework/react/guides/query-invalidation)；`invalidateQueries` 默认立即重取活跃查询、非活跃查询等下次使用：[QueryClient.invalidateQueries](https://tanstack.com/query/latest/docs/framework/react/reference/classes/QueryClient#invalidatequeries)。
> - `status` 与 `fetchStatus` 分离、`throwOnError`（“用 status 和 data 一起决定显示”）：[Queries](https://tanstack.com/query/latest/docs/framework/react/guides/queries)、[useQuery](https://tanstack.com/query/latest/docs/framework/react/reference/functions/useQuery)。
> - overlay 与缓存乐观更新两条受支持路径、多笔 pending variables 与 `submittedAt`；mutation 回调收到 variables，`onSettled` 返回的 Promise 会被等待（“乐观更新”“整表快照回滚”“同时只允许一次保存”）：[Optimistic Updates](https://tanstack.com/query/latest/docs/framework/react/guides/optimistic-updates)、[useMutation](https://tanstack.com/query/latest/docs/framework/react/reference/functions/useMutation)。31 秒焦点重取覆盖乐观值、快照回滚丢失新标题的时序，是对等价合成列表的本地回放结果。
> - `queryFn` 的 `AbortSignal`、取消回退查询状态、服务器不一定停止（“取消停在哪一层”）：[Query Functions](https://tanstack.com/query/latest/docs/framework/react/guides/query-functions)、[Query Cancellation](https://tanstack.com/query/latest/docs/framework/react/guides/query-cancellation)。
> - `QueryClientProvider` 与按前缀移除缓存（“缓存生命周期与账户隔离”）：[QueryClientProvider](https://tanstack.com/query/latest/docs/framework/react/reference/functions/QueryClientProvider)、[QueryClient](https://tanstack.com/query/latest/docs/framework/react/reference/classes/QueryClient)。
> - ahooks `useRequest` 自动执行、手动控制与状态：[useRequest](https://ahooks.js.org/hooks/use-request/)；`ready` 阻止调用：[v3.11.0 useAutoRunPlugin](https://github.com/alibaba/hooks/blob/v3.11.0/packages/hooks/src/useRequest/src/plugins/useAutoRunPlugin.ts) L34–41；选项类型：[v3.11.0 types.ts](https://github.com/alibaba/hooks/blob/v3.11.0/packages/hooks/src/useRequest/src/types.ts)；v2→v3 迁移：[upgrade guide](https://ahooks.js.org/guide/upgrade/)（2026-11-06）；版本：[v3.11.0 release](https://github.com/alibaba/hooks/releases/tag/v3.11.0)（2026-10-27 发布，含空页连续请求修复）。
> - `usePagination` 响应形状、页码与 `refreshDeps`：[usePagination](https://ahooks.js.org/hooks/use-pagination/)、[v3.11.0 实现](https://github.com/alibaba/hooks/blob/v3.11.0/packages/hooks/src/usePagination/index.ts) L32–45、L57–67；`useInfiniteScroll` 累积、游标、`loadMore` 与 `reload()`：[useInfiniteScroll](https://ahooks.js.org/hooks/use-infinite-scroll/)、[v3.11.0 实现](https://github.com/alibaba/hooks/blob/v3.11.0/packages/hooks/src/useInfiniteScroll/index.tsx) L29–30、L46–70、L94–100、L115–118。分页重置、续页同游标重试、短首屏自动加载与按钮并用可重复请求同一游标：2026-11-06 / 2026-11-12 以等价合成列表在 React 19.3.1、ahooks 3.11.0 下隔离重放，服务为模拟 Promise，不涵盖真实 HTTP 或滚动。
> - 以 key 重置子组件状态：[Preserving and Resetting State](https://react.dev/learn/preserving-and-resetting-state#option-2-resetting-state-with-a-key)。
## 43. Redux 怎样管理跨组件的客户端状态和异步请求？

报表行已经能按查询键从缓存里读取。现在用户勾了 May，要让工具栏和导出预览一起跟上。改勾选后，旧预览怎样立即作废，后台迟到的响应又怎样判断它还属于当前勾选？本章用 Redux 的 store (状态容器) 走一遍当场更新、发请求和接回执。

示例按 Redux Toolkit 2.14.0 与 React-Redux 9.3.1 核对（2026-11-12 时两者均为 npm latest）。

### 案例：勾选报表行，预览导出范围

沿用主线一的报表页 `/reports/42?sort=recent#summary`。排序归 URL，May、April 两行归服务器、由查询缓存保存副本（见[路由与 loader](#40.%20%E8%B7%AF%E7%94%B1%E6%80%8E%E6%A0%B7%E6%8A%8A%20URL%20%E5%8F%98%E6%88%90%E5%B7%B2%E6%8F%90%E4%BA%A4%E7%9A%84%E6%95%B0%E6%8D%AE%E5%92%8C%E7%95%8C%E9%9D%A2%EF%BC%9F) 和上一章）。本章新增的是一份纯客户端状态：用户勾选了哪些行，以及针对这组勾选的导出预览。两行的行 ID 沿用主线一：May 是 `r-104`，April 是 `r-103`。

每行的勾选框修改选择，上方工具栏读取选择并发起预览，另一侧的预览区读取结果。本例固定在报表 42，只切排序。合成接口 `POST /api/reports/42/export-preview` 接收行 ID，返回行数和预计字节数。真正创建导出作业是另一项操作。

### 哪些状态进 Redux

先按所有权把这页的状态分开：

- **排序** 由 URL 恢复，本例 Back 只改变排序，勾选仍指向同一批行。
- **报表行** 继续读上一章按查询键保存的副本。Redux 应用也可用 Redux Toolkit 的 RTK Query 管远端数据。[一份界面状态该由谁持有？](#39.%20%E4%B8%80%E4%BB%BD%E7%95%8C%E9%9D%A2%E7%8A%B6%E6%80%81%E8%AF%A5%E7%94%B1%E8%B0%81%E6%8C%81%E6%9C%89%EF%BC%9F)
- **已选行 ID** 进 Redux：行、工具栏都读同一组稳定 ID，排序或列表位置变了也仍指向同一行。
- **预览状态与结果** 进同一个 slice (状态切片)：工具栏和预览区共用，而且勾选一变，预览就要在同一次更新里作废。
- **弹层开关** 这类只影响一个组件的值，留在组件本地。

选中项从一行变成两行时，预览的“1 行”要随这次更新一起清除。使用者都在附近时，把规则放到共同父层就能做到。这个案例将规则交给 Redux，让相距较远的组件直接订阅自己需要的值，也能追踪勾选和请求的先后。代价是多了 store、更新约定和订阅。预览只保留当前选择的一份结果，因此用一个预览槽。

store 默认只在本次运行期间保存勾选；本例没有把勾选写进 URL，也没有持久化，刷新后就清空。

### action 怎样经过 store 变成新状态

勾选框通过 `dispatch` 把这次操作交给 store。action (动作) 是描述操作的普通对象，`payload` (载荷) 携带变动的行 ID。reducer (归约函数) 用旧状态和这份 action 同步算出新状态，store 保存结果并通知订阅者。

从 `selectedIds=[]` 开始，勾选 May 时用下文创建的 `store` 派发这条 action。

~~~js
store.dispatch({ type: "rowSelection/rowToggled", payload: "r-104" });
~~~

reducer 算出 `selectedIds=["r-104"]`，同时把预览清空。store 通知组件后，selector (选择器) 从新状态取各自需要的值：May 行读到 `true`，工具栏读到新数组。表格若换序，两处仍按同一个业务 ID 识别 May。

手写 reducer 时，可以复制 `selectedIds`、建立新预览对象，再返回新 state。结构变深后，漏拷贝一层就会改到订阅者正在读的旧对象。`createSlice` 把初始状态和更新规则放在一处，并生成构造 action 的函数，例如 `rowToggled("r-104")`。它借助 Immer 让 reducer 可以在 draft (草稿副本) 上写 `push` 和 `splice`，再返回更新后的状态。reducer 仍只同步计算。

### 异步工作插在 dispatch 的路径上

reducer 只负责同步计算。预览要发送网络请求，可以把这段工作放在事件处理器里，手工派发开始和结束。若想让多个入口共用同一段异步逻辑，就让 middleware (中间件) 扩展 `dispatch` 的输入。执行 `dispatch(…)` 时，输入先经过这条中间件链，普通 action 最终才由根 reducer 处理。

thunk middleware 遇到函数时，就在 reducer 之外调用它。这个函数叫 thunk，可以用 `getState` 读状态，等待请求，再通过 `dispatch` 送回普通 action。每条普通 action 仍由 reducer 同步处理。`configureStore` 默认配置了 thunk、开发期检查和 Redux DevTools，追加中间件时可用 `getDefaultMiddleware().concat(...)` 保留默认项。

DevTools 能看到所有派发过的 action 和 state，所以不要把凭证放进去，也不要把 `AbortController`、Promise 这类运行时对象存进 Redux state。

单个简单请求可以用手写 thunk，显式派发开始、成功和失败。多处都要处理生命周期和乱序时，每个 thunk 再分别生成请求 ID、带上各态信息，容易漏掉某条路径。`createAsyncThunk` 生成这些 action，正常启动先派发 `pending`，再调用 payload creator (载荷函数)执行请求，完成后派发 `fulfilled` 或 `rejected`。slice 仍要用 `extraReducers` 决定怎样更新和认领结果。自动生成的请求 ID 只给应用用来比较。若工作要响应**后续**的 action 或状态变化，再评估 listener middleware。

### 用 requestId 守住唯一的预览槽

用户先勾 May、点预览。把这次请求叫 `req-1`，发起时的 `rowIds` 是 `["r-104"]`。接着勾 April，reducer 清除旧预览。再点预览发 `req-2`，带 `["r-104","r-103"]`。两个请求分别保留自己发起时的 ID，可能先收到双行结果，再收到单行结果。

预览只留一份结果，所以 Redux 只需记住这个槽在等哪一次。`createAsyncThunk` 为每次调用生成 `requestId`，通过开始、成功和失败 action 的 `meta`（元数据）交给 reducer。HTTP 请求只带要计算的行 ID。

~~~mermaid
%%{init: {"flowchart": {"wrappingWidth": 400}}}%%
flowchart TD
    CLICK["工具栏派发预览 thunk"] --> PENDING["createAsyncThunk 先派发 pending"]
    PENDING --> SAVE["reducer 记录<br/>preview.currentRequestId = meta.requestId"]
    SAVE --> POST["payload creator 再发 POST<br/>body 只有 rowIds 快照"]
    POST --> DONE["fulfilled / rejected<br/>meta.requestId 随 action 回来"]
    DONE --> CHECK{"与 currentRequestId<br/>相等？"}
    CHECK -->|是| APPLY["fulfilled → ready<br/>rejected → error 或 idle"]
    CHECK -->|否| IGNORE["忽略过期结果"]
~~~

`pending` 把新 ID 写进 `currentRequestId`。图中没画中途改勾选：那个 action 会把预览连同 `currentRequestId` 一起清为 `null`。因此 `req-1` 无论在 `req-2` 发起前、等待中或完成后返回，都无法再写进这个槽。

> [!example] 两份预览按请求身份接收，不按返回先后接收
> `req-1`、`req-2` 是便于跟踪的标签，实际 ID 由 thunk 生成；`4096`、`1024` 字节是合成值。
>
> | 操作或返回 | `selectedIds` | 预览状态 |
> |---|---|---|
> | 初始 | `[]` | `idle`；`currentRequestId = null` |
> | 勾 May，启动 `req-1` | `["r-104"]` | `pending`；当前 ID `req-1`；请求体 `{"rowIds":["r-104"]}` |
> | 勾 April | `["r-104","r-103"]` | `idle`；旧预览与当前 ID 清为 `null` |
> | 启动 `req-2` | `["r-104","r-103"]` | `pending`；当前 ID `req-2`；请求体 `{"rowIds":["r-104","r-103"]}` |
> | `req-2` 先返回 `{rowCount: 2, estimatedBytes: 4096}` | `["r-104","r-103"]` | ID 匹配，转为 `ready`；当前 ID 清为 `null` |
> | `req-1` 后返回 `{rowCount: 1, estimatedBytes: 1024}` | `["r-104","r-103"]` | `req-1` ≠ `null`，忽略；预览仍是 `req-2` 的结果 |
>
> 按 Back 只恢复 `sort` 和对应的行查询；勾选不在 URL 里，`["r-104","r-103"]` 不随 Back 改变。

本例只有一个预览槽。若要同时保留多个并发预览或导出作业，就按请求 ID 或服务端作业 ID 分格存储，而不是共用一个槽。

服务器仍须按当前调用者和租户范围逐个授权这些行 ID，客户端勾选不能代替服务端资源权限检查，见[服务怎样逐次确认这个主体能对这份资源做这个动作？](../../engineering-foundations/services/per-request-authorization.md)。响应 JSON 先当作 `unknown`，在运行时校验 `rowCount`、`estimatedBytes` 是非负安全整数（见 [TypeScript 能保证什么](#34.%20TypeScript%20%E8%83%BD%E4%BF%9D%E8%AF%81%E4%BB%80%E4%B9%88%EF%BC%8C%E5%A4%96%E9%83%A8%E6%95%B0%E6%8D%AE%E5%8F%88%E8%AF%A5%E6%80%8E%E6%A0%B7%E9%AA%8C%E8%AF%81%EF%BC%9F)）。

### 取消与错误

**取消。** requestId 判断结果归属，取消尽量停止客户端的工作，两者不是一回事。`dispatch(thunk)` 返回的 Promise 带一个 `.abort()` 方法，调用它会触发 payload creator 收到的 `signal`；本例把 `signal` 传给了 `fetch`。当前请求被取消时，reducer 把预览恢复成 `idle`、保留勾选；若它早已被新选择或新请求取代，取消产生的旧 `rejected` 同样因 ID 不匹配而被忽略。本例的工具栏没有保存这个 Promise，要接入取消就得保存它并在合适时机调用 `.abort()`。客户端中止读取不保证服务器已停止处理，见[取消与超时停得住什么](#28.%20%E5%8F%96%E6%B6%88%E3%80%81%E8%B6%85%E6%97%B6%E5%92%8C%E5%B9%B6%E5%8F%91%E4%B8%8A%E9%99%90%E5%90%84%E8%87%AA%E5%81%9C%E5%BE%97%E4%BD%8F%E4%BB%80%E4%B9%88%EF%BC%9F)。

**错误。** HTTP 错误状态、无效 JSON 和结构不符的响应都变成 `rejected`。payload creator 把它们统一转成固定文案“无法计算导出预览，请稍后重试”，不把解析器的原始 `SyntaxError` 或响应片段放进 action、state、界面或 DevTools；只有 `signal.aborted` 时原样抛出，让取消仍可识别（`meta.aborted`）。若服务器定义了结构化错误载荷，先按运行时 schema 校验，再用 `rejectWithValue` 只保存允许展示的字段。

`dispatch(thunk)` 返回的 Promise 总以 `fulfilled` 或 `rejected` action 结束，不会自己抛错。调用方需要在失败时进入 `catch`，就调用 `.unwrap()`。本例的预览区直接由 Redux state 驱动，工具栏不必等待这个 Promise。

**没有乐观更新，也不需要补偿。** 勾选 action 记录的是已经发生的本地操作，预览出错不会把 ID 回滚。预览接口没有远端写入，所以可以用同一组勾选直接重试。若按钮改成“创建导出作业”，情况就变了：网络超时不能证明服务器没有创建作业，那是有外部效果的命令，需要接口提供幂等键、作业 ID 或核对流程（见[写请求超时后，怎样查清结果并安全重试？](../../engineering-foundations/services/deadlines-retries-and-unknown-outcomes.md)），不能照搬只读预览的重试结论。

### 接进 React：类型化 Hook 与 selector 引用

把 reducer 映射传给 `configureStore`，它组合出根 reducer。根状态类型和 dispatch 类型再从 store 推导。可手写一对带类型的 Hook，避免每个 selector 单独标 `RootState`，或让默认 dispatch 的类型漏掉 thunk。React-Redux 自 9.1.0 起提供 `.withTypes()`，把这层类型绑定写在 Hook 上。运行时仍由 `<Provider store={store}>` 提供 store。旧版的手写类型化 Hook 也可继续使用。`hooks.ts` 只导入 store 的类型，避免运行时反向依赖：

~~~ts
// app/store.ts
import { configureStore } from "@reduxjs/toolkit";
import { rowSelectionReducer } from "../features/row-selection/rowSelectionSlice";

export const store = configureStore({ reducer: { rowSelection: rowSelectionReducer } });
export type RootState = ReturnType<typeof store.getState>;
export type AppDispatch = typeof store.dispatch;

// app/hooks.ts
import { useDispatch, useSelector } from "react-redux";
import type { AppDispatch, RootState } from "./store";

export const useAppDispatch = useDispatch.withTypes<AppDispatch>();
export const useAppSelector = useSelector.withTypes<RootState>();
~~~

组件接上同一个 store 后，还要选择订阅的粒度。若每一行都订阅整个 `selectedIds` 数组，勾 May 时 April 也会收到不同的数组引用。改为在 selector 里计算 `selectedIds.includes(row.id)`，April 得到的仍是 `false`。`useSelector` 在根 state 快照变化后重新检查结果，默认用 `===` 比较。April 这一行便可跳过这次由 store 触发的重渲染。

不要在 selector 里每次临时拼一个对象，例如 `state => ({ selected: …, status: … })`。字段值即使没变，新对象的引用每次都不同，任何一次 Redux 更新都会被判为“结果变了”。要合并多个值，可以分别调用 Hook、用记忆化 selector，或确认浅比较合适后传入 `shallowEqual`。selector 应是纯函数。以上只描述 store 通知引发的检查：组件仍可能因父组件更新而渲染，selector 也可能在渲染时或开发期检查中运行。是否值得继续优化，用测量决定，见 [React 渲染优化](#57.%20React%20%E6%B8%B2%E6%9F%93%E6%85%A2%E6%97%B6%EF%BC%8C%E5%85%88%E6%94%B9%E4%BB%80%E4%B9%88%EF%BC%9F)。

### 完整实现

> [!example]- Slice、异步预览请求与组件接线
>
> ~~~ts
> // features/row-selection/rowSelectionSlice.ts
> import { createAsyncThunk, createSlice, type PayloadAction } from "@reduxjs/toolkit";
>
> type Preview = { rowCount: number; estimatedBytes: number };
> type PreviewState = {
>   status: "idle" | "pending" | "ready" | "error";
>   currentRequestId: string | null;
>   result: Preview | null;
>   error: string | null;
> };
> type RowSelectionState = { selectedIds: string[]; preview: PreviewState };
>
> const isRecord = (v: unknown): v is Record<string, unknown> =>
>   typeof v === "object" && v !== null && !Array.isArray(v);
> const isCount = (v: unknown): v is number =>
>   typeof v === "number" && Number.isSafeInteger(v) && v >= 0;
>
> function parsePreview(value: unknown): Preview {
>   if (!isRecord(value) || !isCount(value.rowCount) || !isCount(value.estimatedBytes)) {
>     throw new Error("报表服务返回了无效的导出预览");
>   }
>   return { rowCount: value.rowCount, estimatedBytes: value.estimatedBytes };
> }
>
> const previewFailedMessage = "无法计算导出预览，请稍后重试";
>
> export const loadExportPreview = createAsyncThunk<
>   Preview,
>   { reportId: string; rowIds: string[] },
>   { rejectValue: string }
> >("rowSelection/loadExportPreview", async ({ reportId, rowIds }, { signal, rejectWithValue }) => {
>   try {
>     const response = await fetch(`/api/reports/${encodeURIComponent(reportId)}/export-preview`, {
>       method: "POST",
>       headers: { "Content-Type": "application/json" },
>       body: JSON.stringify({ rowIds }),
>       signal,
>     });
>     if (!response.ok) return rejectWithValue(previewFailedMessage);
>     const payload: unknown = await response.json();
>     return parsePreview(payload);
>   } catch (error) {
>     if (signal.aborted) throw error;          // 保留可识别的取消
>     return rejectWithValue(previewFailedMessage); // 其他错误统一成固定文案
>   }
> });
>
> const emptyPreview = (): PreviewState =>
>   ({ status: "idle", currentRequestId: null, result: null, error: null });
>
> const rowSelectionSlice = createSlice({
>   name: "rowSelection",
>   initialState: { selectedIds: [], preview: emptyPreview() } as RowSelectionState,
>   reducers: {
>     rowToggled(state, action: PayloadAction<string>) {
>       const index = state.selectedIds.indexOf(action.payload);
>       if (index === -1) state.selectedIds.push(action.payload);
>       else state.selectedIds.splice(index, 1);
>       state.preview = emptyPreview();       // 旧结果不再代表当前集合
>     },
>     selectionCleared(state) {
>       state.selectedIds = [];
>       state.preview = emptyPreview();
>     },
>   },
>   extraReducers: builder => {
>     builder
>       .addCase(loadExportPreview.pending, (state, action) => {
>         state.preview = {
>           status: "pending", currentRequestId: action.meta.requestId, result: null, error: null,
>         };
>       })
>       .addCase(loadExportPreview.fulfilled, (state, action) => {
>         if (state.preview.currentRequestId !== action.meta.requestId) return;
>         state.preview = { status: "ready", currentRequestId: null, result: action.payload, error: null };
>       })
>       .addCase(loadExportPreview.rejected, (state, action) => {
>         if (state.preview.currentRequestId !== action.meta.requestId) return;
>         const aborted = action.meta.aborted;
>         state.preview = {
>           status: aborted ? "idle" : "error",
>           currentRequestId: null,
>           result: null,
>           error: aborted ? null : action.payload ?? previewFailedMessage,
>         };
>       });
>   },
> });
>
> export const { rowToggled, selectionCleared } = rowSelectionSlice.actions;
> export const rowSelectionReducer = rowSelectionSlice.reducer;
> ~~~
>
> ~~~tsx
> // features/row-selection/components.tsx
> import { useAppDispatch, useAppSelector } from "../../app/hooks";
> import { loadExportPreview, rowToggled } from "./rowSelectionSlice";
>
> type Row = { id: string; period: string; title: string };
>
> export function ReportRow({ row }: { row: Row }) {
>   const selected = useAppSelector(s => s.rowSelection.selectedIds.includes(row.id));
>   const dispatch = useAppDispatch();
>   return (
>     <li>
>       <label>
>         <input type="checkbox" checked={selected} onChange={() => dispatch(rowToggled(row.id))} />
>         {row.period} — {row.title}
>       </label>
>     </li>
>   );
> }
>
> export function ExportPreviewToolbar({ reportId }: { reportId: string }) {
>   const selectedIds = useAppSelector(s => s.rowSelection.selectedIds);
>   const status = useAppSelector(s => s.rowSelection.preview.status);
>   const dispatch = useAppDispatch();
>   return (
>     <button
>       type="button"
>       disabled={selectedIds.length === 0 || status === "pending"}
>       onClick={() => void dispatch(loadExportPreview({ reportId, rowIds: [...selectedIds] }))}
>     >
>       预览导出范围
>     </button>
>   );
> }
>
> export function ExportPreviewPanel() {
>   const preview = useAppSelector(s => s.rowSelection.preview);
>   if (preview.status === "pending") return <p role="status">正在计算导出范围…</p>;
>   if (preview.status === "error") return <p role="alert">{preview.error}</p>;
>   if (preview.status === "ready" && preview.result) {
>     return <p role="status">{preview.result.rowCount} 行，约 {preview.result.estimatedBytes} 字节</p>;
>   }
>   return <p>尚无当前选择的预览</p>;
> }
> ~~~

### 从报表内选行到报表列表选记录

这里选择的是报表 42 内的明细行 `r-104`、`r-103`。下一章把同一套“按 ID 保存选择”的机制用到报表列表，勾选的是整个报表 `42`。翻到下一页后，工具栏仍能按这个 ID 打开抽屉。届时要先确认哪些已选 ID 仍可操作，再为这次打开建立新的编辑会话。[编辑表单怎样在别人同时修改时安全保存？](#44.%20%E7%BC%96%E8%BE%91%E8%A1%A8%E5%8D%95%E6%80%8E%E6%A0%B7%E5%9C%A8%E5%88%AB%E4%BA%BA%E5%90%8C%E6%97%B6%E4%BF%AE%E6%94%B9%E6%97%B6%E5%AE%89%E5%85%A8%E4%BF%9D%E5%AD%98%EF%BC%9F)

> [!info]- 来源
> 版本按 npm 包登记与官方文档核对，2026-11-12。
> - store 默认项与 reducer 合并（“异步工作插在 dispatch 的路径上”）：[Redux Toolkit `configureStore` — Purpose and Behavior](https://redux-toolkit.js.org/api/configureStore#purpose-and-behavior)；[npm Redux Toolkit 版本列表](https://www.npmjs.com/package/@reduxjs/toolkit?activeTab=versions) 将 2.14.0 标为 latest。
> - slice 与 Immer 不可变更新（“action 怎样经过 store 变成新状态”）：[`createSlice`](https://redux-toolkit.js.org/api/createSlice)、[Writing Reducers with Immer](https://redux-toolkit.js.org/usage/immer-reducers)。
> - 生命周期 action、`requestId`、`signal`、`.abort()`、`meta.aborted`、`rejectWithValue`、`.unwrap()`（“用 requestId 守住唯一的预览槽”“取消与错误”）：[`createAsyncThunk`](https://redux-toolkit.js.org/api/createAsyncThunk)。“只接收仍匹配当前请求 ID 的结果”是应用层的归属选择。
> - thunk、RTK Query、listener middleware 的选用（“哪些状态进 Redux”“异步工作插在 dispatch 的路径上”）：[Asynchronous Logic and Data Fetching](https://redux-toolkit.js.org/usage/usage-guide#asynchronous-logic-and-data-fetching)。
> - 中间件处在调用 `dispatch` 和 action 到达 reducer 之间：[Redux Middleware](https://redux.js.org/understanding/history-and-design/middleware)。
> - 类型化 Hook（“接进 React”）：[Usage with TypeScript](https://redux-toolkit.js.org/usage/usage-with-typescript#getting-the-dispatch-type)、[React-Redux TypeScript 使用说明](https://react-redux.js.org/using-react-redux/usage-with-typescript)；[npm React-Redux 版本列表](https://www.npmjs.com/package/react-redux?activeTab=versions) 将 9.3.1 标为 latest。
> - selector 默认 `===` 比较、新对象触发更新及三种处理方式：[React-Redux Hooks — Equality Comparisons and Updates](https://react-redux.js.org/api/hooks#equality-comparisons-and-updates)；同快照复用的 `Object.is` 检查：[React 19.3.1 `useSyncExternalStoreWithSelector`](https://github.com/react/react/blob/v19.3.1/packages/use-sync-external-store/src/useSyncExternalStoreWithSelector.js)、[React-Redux 9.3.1 `useSelector`](https://github.com/reduxjs/react-redux/blob/v9.3.1/src/hooks/useSelector.ts)。
## 44. 编辑表单怎样在别人同时修改时安全保存？

前面按 ID 勾选并读取了报表数据。现在用户要把读到的内容改好再写回去。列表能随时刷新，草稿却必须保留。另一位管理员可能在用户编辑期间先保存一版，所以提交时还要告诉服务器“我改的是哪一版”。本章从打开抽屉一路走到保存、冲突合并和结果不明后的核对。

### 案例：从报表列表打开报表 42 的编辑抽屉

管理员打开账户 `acct-a` 的报表目录 `/reports?sort=recent&status=published&page=1#summary`。目录每行代表一份报表，其中 `42` 是前几章的 `Monthly summary`，包含 May 和 April 两条明细。已发布报表每页两条，第 1 页是 `17`、`42`，第 2 页只有 `61`。管理员选中 `42`，翻到第 2 页，再从工具栏的“已选 1 项”打开抽屉。数据和响应均为合成示例。

抽屉持有报表 42 的详情作为 baseline (基线)，用另一个副本接用户输入。服务端在同一响应返回 strong ETag (强实体标签) `"acct-a-report-42-v7"`。保存时随 `If-Match` 发回这个标签，服务端在标签仍匹配时才写入。

~~~json
{"id":42,"title":"Monthly summary","delivery":{"channel":"email","recipients":["reader@example.test"]},"note":"Draft"}
~~~

第 1 步编辑通知方式和收件人，第 2 步编辑备注并确认。标题只读，后面用它观察另一位管理员的改动是否保留下来。保存使用 JSON Merge Patch (JSON 合并补丁)，读写的授权由服务端逐次执行。工程基础章换用 `acct-17` 的 `Service health`，说明[`If-Match` 怎样用强 ETag 防止覆盖](../../engineering-foundations/services/conditional-updates-and-etags.md#%E5%BC%BA%20ETag%20%E6%80%8E%E6%A0%B7%E6%A0%87%E8%AE%B0%E4%B8%80%E4%B8%AA%E7%89%88%E6%9C%AC)。

示例的本地验证组合是 React 19.3.1、React Router 8.5.1 Declarative Mode（组件用 `useSearchParams` 读查询、`useNavigate` 写地址，不用 loader）、TanStack Query 5.107.1。

### 从点选到保存，要等哪三次结果？

从第 2 页点开 `42`，先等详情 GET 拿到可编辑的基线；更改收件人后，等针对这次输入的校验；最后才发带版本条件的 PATCH。三个返回点都要核对归属。打开时核对抽屉，校验时核对字段的那次输入，保存后分别核对资源缓存和当前表单。[异步结果按身份归属](#%E5%BC%82%E6%AD%A5%E7%BB%93%E6%9E%9C%E6%8C%89%E8%BA%AB%E4%BB%BD%E5%BD%92%E5%B1%9E)

### 每份状态归谁

各类状态的通用归属规则见[界面状态的所有权](#39.%20%E4%B8%80%E4%BB%BD%E7%95%8C%E9%9D%A2%E7%8A%B6%E6%80%81%E8%AF%A5%E7%94%B1%E8%B0%81%E6%8C%81%E6%9C%89%EF%BC%9F)。在这个案例里，它们落成五份互不覆盖的状态：

- **`sort`、`status`、`page`** 在 URL 里，可复制、刷新、由历史恢复。改筛选时页码重置为 1；解析后校验允许值，无效值回退到默认或替换成规范地址。
- **当前页的行** 归服务器，查询缓存按键 `["reports", accountId, "list", { sort, status, page }]` 保存副本。列表摘要不是编辑基线。
- **已选报表 ID** 在 Redux 的 `reportSelection.selectedIds` 里（slice 写法同 [Redux 与异步工作流](#43.%20Redux%20%E6%80%8E%E6%A0%B7%E7%AE%A1%E7%90%86%E8%B7%A8%E7%BB%84%E4%BB%B6%E7%9A%84%E5%AE%A2%E6%88%B7%E7%AB%AF%E7%8A%B6%E6%80%81%E5%92%8C%E5%BC%82%E6%AD%A5%E8%AF%B7%E6%B1%82%EF%BC%9F)），表格路由另记它的选择范围。
- **编辑过程** 由抽屉里的编辑会话持有，列表响应可以更新表格，但草稿仍留在抽屉里。
- **详情的权威表示和版本** 在服务器，查询缓存按 `["reports", accountId, "detail", reportId]` 保存已确认的副本。

分开存，表格排序或后台刷新才能改行而不动输入，编辑器也不会把未提交的草稿伪装成服务器已确认的数据。

### 选择怎样跨页保留，又在何时作废

列表用账户和 URL 参数选查询键，接口响应只供这一页画行。第一张图读到最下方，得到的是第 1 页的报表 17、42。选择另存为一组报表 ID，所以第 1 页卸载后，工具栏仍能读到选中的 42。

![地址与账户共同确定列表查询键；该键的响应供表格按 report.id 渲染](../../frontend/ui-state/resources/management-query-selection.svg)

用户点选 `42` 时，行把数字转成稳定字符串，派发 `reportToggled("42")`。应用记下选择范围 `{ accountId, status }`。下一图的虚线框就是这个范围。第 2 页有自己的查询键和渲染行，底部的选择仍指向同一个 ID。React 的行 key 管挂载中的组件身份，跨页后仍记得选择靠的是 store。

![同一账户与筛选下从第 1 页翻至第 2 页，列表换为 61，选择仍是 42](../../frontend/ui-state/resources/management-selection-across-pages.svg)

| 用户操作 | 地址与列表键 | 已选 ID |
|---|---|---|
| 首次打开已发布报表 | `…status=published&page=1`；键含 `acct-a / recent / published / 1` | `[]` |
| 点选第 1 页的 42 | 不变 | `["42"]` |
| 翻到第 2 页 | `page=2`；该页结果 `[61]` | `["42"]`，工具栏仍显示已选 1 项 |
| 切换排序 | `sort` 改变、页码回到 1 | `["42"]`，仍指同一报表 |
| 筛选改为 `open` | `status=open&page=1` | `[]`，并提示已清除 |
| 在 `open` 下选 81，再按 Back 回 `published` | URL 与键回到历史项所指的筛选页 | 范围守卫立即隐藏并清空 `["81"]`；Forward 回 `open` 也仍是 `[]` |

“改筛选就清空选择”是本例的产品政策：旧筛选里看不见的 ID 不应悄悄跟着新筛选执行批量操作。清空不能只挂在筛选按钮的事件上，因为 Back/Forward 和切换账户也会改变范围，而它们不经过按钮。所以表格在每次渲染时比较“已提交地址的范围”和“选择记录的范围”：不一致时，这次渲染就把可操作 ID 当作空集，再在 layout effect 里清空 Redux 并记下新范围。这样旧 ID 连在 effect 执行前的那一帧也不可用。首次挂载同样先建立范围，清掉无法证明归属的旧 ID。

URL 不编码选择，所以 Back/Forward 恢复的是地址和查询键，不恢复选择。若产品要求跨筛选保留，就要把它定义成独立的“已选对象集合”，批量操作前再次展示范围并重新验证。

### 打开意图守住抽屉

先打开报表 42，趁加载时关闭，又打开报表 61。如果上一笔 GET 更晚回来，直接把它交给当前抽屉，会把 42 的详情装进 61 的表单。即使重新打开的还是 42，这也是一次新的编辑。

工具栏只从当前范围内的已选集合取 ID。切换前先让用户处理未保存的草稿。发 GET **之前**分配新的 `sessionId`，连同账户和报表 ID 记录成 open intent (打开意图)，抽屉马上显示加载中。详情验过后沿用这一个 `sessionId` 建立编辑会话。

只有仍匹配当前意图的响应能把抽屉从 loading 变为可编辑。关闭、切账户或改开另一条记录都会同步作废旧意图。旧响应最多写进自己账户和报表 ID 对应的详情缓存。

抽屉从加载中进入可编辑或错误状态。GET 失败、JSON 无效、返回 ID 错误或 ETag 不是强标签时，抽屉显示“详情无法读取或验证”，给出重试和关闭入口。重试沿用当前打开意图、重新验证响应。用户若关掉或改开了另一条，这次重试同样要核对意图。

这次 GET 要为下一次写入建立基线，取数时有两层可能复用旧结果：

- **查询缓存。** 先取消同一详情键的旧读取，等查询库完成取消，再发新请求。即使设置 `staleTime: 0`，未被取消、仍在途的请求也可能被同键读取复用。
- **要求 HTTP 缓存重新验证。** 请求用 Fetch 的 `cache: "no-cache"`：HTTP 缓存里有对应响应就发条件请求，没有就发普通请求，然后更新缓存。它不同于完全跳过缓存的 `no-store`（HTTP 缓存的 `no-cache` 与 `no-store` 语义见[一份 HTTP 响应什么时候可以直接复用，什么时候必须回源确认？](../../engineering-foundations/services/http-caching-and-conditional-requests.md#%E5%B8%B8%E7%94%A8%E6%8C%87%E4%BB%A4%E5%90%84%E5%85%81%E8%AE%B8%E4%BB%80%E4%B9%88)）。本例假定 Service Worker 不会把它替换成旧的本地响应。

还有一种等待发生在 GET 之前。若同一详情键的旧 PATCH 正在结算，成功回调可能还要取消这个键上的读取。此时新抽屉先显示加载中，等旧 PATCH 及其缓存回调结束，再检查这次打开仍有效，才开始 GET。记录这笔旧写入的一层要比抽屉活得久，作用范围是账户和报表构成的详情键。

### 一次编辑会话由五件东西组成

详情校验通过后，编辑器新建会话：

1. **基线**：GET 返回的规范表示，保存一份用于比较。
2. **ETag** 与基线在同一响应里返回，例如 `"acct-a-report-42-v7"`。提交时服务器用它核对基线对应的版本。
3. **草稿**：从基线复制出来的用户输入。键入只改草稿，列表查询的更新不会覆盖它。
4. **字段状态**：同步错误、异步校验票据与结果、dirty 标记、服务器返回的字段错误。
5. **会话身份**：沿用发 GET 前生成的 `sessionId`。表单子树用它作 React `key`，重新打开同一记录也会有一份新草稿。[key 决定状态属于谁](#key%20%E5%86%B3%E5%AE%9A%E7%8A%B6%E6%80%81%E5%B1%9E%E4%BA%8E%E8%B0%81)

两步共用这一份会话、基线和草稿，切换步骤不重置。第 2 步的“返回”回到第 1 步，草稿和基线不变；“保存”从任何一步都对整份草稿做最终校验，收件人有错就回第 1 步，备注等字段有错就回第 2 步。草稿有改动时，离开前让用户保存、继续编辑或明确丢弃。

### 联动字段与动态行

`delivery.channel` 为 `email` 时显示收件人，且至少要有一个有效地址；为 `download` 时隐藏收件人。未保存的会话可以暂存隐藏的输入，但序列化器只提交当前模式允许的字段。本例 API 还约定：服务器规范化 `download` 表示时删除 `recipients`。成功后从服务端的规范表示重建草稿，已被服务端移除的字段就不会因为本地暂存而复活。

收件人在 API 里是字符串数组，表单里每一行另有一个只存在于客户端的 `clientId`。它在添加时生成一次，行移动、删除或显示错误时继续用作 React `key` 和焦点关联；它不是邮箱，也不是服务器 ID，不进请求。

### 异步校验用票据认领结果

校验分两层。同步检查看字段是否适合当前模式，例如 email 至少一条地址；异步检查调用可用性接口。客户端的检查只为及时反馈，服务端校验才是最终裁决。

能等到提交才检查的字段，可以只把服务端错误映射回控件。若希望输入时就反馈，旧地址的校验可能晚于新地址返回。只比较当前文本也挡不住切换组织、删掉再加一行或重新打开会话。把这一轮检查的条件一起记录下来，返回时才能确定错误属于哪个字段和哪次输入。

每次异步请求生成一个 validation ticket (校验票据)。用 `sessionId` 和 `clientId` 找到哪次打开里的哪一行，用 generation (代次) 计数区分该行的历次校验。快照记下去掉首尾空格的地址，以及检查收件人可用性时使用的组织 `organizationId`。地址或组织变化后，若仍需校验，就在同一事件里递增代次并用新票据替换旧票据。只需作废时，例如切到 download、删行或关抽屉，则递增代次并删除旧票据。返回的结果只有和当前票据对得上，才能改字段错误。

下图让两次邮箱校验乱序返回，再切换通知方式并重开抽屉，追踪每份结果返回时还能否写入字段错误。

~~~mermaid
%%{init: {"sequence": {"mirrorActors": false, "actorMargin": 54}}}%%
sequenceDiagram
    participant E as 编辑器
    participant V as 可用性接口
    Note over E,V: 会话 edit-A，收件人 recipient-1，组织 org-a
    E->>V: gen 1，old@example.test
    E->>V: 改地址：gen 2，reader@example.test
    V-->>E: gen 2 先返回
    Note over E: 票据匹配<br/>更新字段错误
    V-->>E: gen 1 后返回
    Note over E: 票据已过期<br/>忽略结果
    Note over E,V: 切到 download，隐藏字段<br/>代次增至 3，删除票据
    E->>V: 切回 email：按当前草稿发 gen 4
    Note over E,V: 关闭抽屉，作废 edit-A 票据<br/>重开为 edit-B，仍用 recipient-1
    V-->>E: edit-A 的 gen 4 返回
    Note over E: 旧会话票据已作废<br/>忽略结果
~~~

每行返回 `valid`、`invalid`、`unavailable` 或 `stale`。步骤协调器知道这次检查的是哪一行，遇到 `invalid` 就能回到对应步骤并聚焦字段。网络失败返回 `unavailable`，保留草稿、允许重试。票据已过期返回 `stale`，当前错误提示保持原状。`ok: false` 且没有可读消息时，用“该地址未通过校验”兜底。

### 一次只能有一个尝试所有者

“继续”要校验第 1 步，“保存”要校验整份草稿，两者都会为同一个收件人发票据。若两个按钮先后触发，保存校验会使步骤校验的票据作废，还可能在步骤推进前就发 PATCH。让点击处理器同步占用同一个闩锁，先到的尝试才能继续。闩锁记住的是**这一次尝试对象**，同一会话下的两次保存也各有自己的身份。下图追踪结果发布与闩锁释放的先后。

~~~mermaid
%%{init: {"flowchart": {"wrappingWidth": 320}}}%%
flowchart TD
    EDIT["编辑中<br/>闩锁空闲"]
    EDIT -->|"继续，取得闩锁"| STEP["校验第 1 步<br/>通过则进入第 2 步"]
    EDIT -->|"保存，取得闩锁"| VALIDATE["校验同一份草稿快照"]
    VALIDATE -->|"通过且身份匹配"| SAVE["发条件 PATCH<br/>等待回执与缓存处理"]
    STEP --> PUBLISH["发布步骤、字段错误<br/>或保存结果"]
    VALIDATE -->|"失败或暂不可用"| PUBLISH
    SAVE --> PUBLISH
    PUBLISH --> RELEASE["释放闩锁"]
    VALIDATE -->|"取消本次保存"| CANCEL["作废票据并释放"]
~~~

除校验阶段明确提供的取消入口外，图中从取得到释放是同一次尝试。强制离开抽屉的处理见下段。

- 所有者在点击处理器里**同步**取得，后来者立即得到 busy，不运行校验也不发请求。同步取得是为了在 React 重渲染之前挡住双击。
- 持有期间，界面禁用两步内的输入、继续/返回、保存、校验重试、切换记录和关闭；同时，这些入口的事件处理器自己也要检查闩锁，不能只依赖按钮的 `disabled`。
- 尝试一直持有闩锁，直到步骤或错误已发布给表单状态，保存成功时还要等缓存核对结束。这里的“发布”指向表单提交状态更新，浏览器实际绘制可以在之后。`await` 后再次核对尝试身份和会话，只有仍归属的结果能推进步骤或显示错误。
- 步骤校验出错时，把错误关联到字段并聚焦第一个错误控件（错误提示的写法见[可访问的表单](#10.%20%E8%A1%A8%E5%8D%95%E6%8E%A7%E4%BB%B6%E6%80%8E%E6%A0%B7%E5%91%BD%E5%90%8D%E3%80%81%E6%8F%90%E4%BA%A4%E5%92%8C%E6%A0%A1%E9%AA%8C%EF%BC%8C%E6%89%8D%E5%AF%B9%E6%89%80%E6%9C%89%E4%BA%BA%E5%8F%AF%E7%94%A8%EF%BC%9F)）。

若浏览器历史变化、换账户或父组件卸载强制关闭抽屉，步骤校验可以作废，处于 validating 的保存也可以取消。随后作废打开意图和当前 `sessionId`。若已经发送 PATCH，旧会话只失去修改表单的资格，同键写入仍由协调层跟踪到结算。

### 从校验到写入：validating → saving

同步校验通过后可以直接提交。异步检查若验的是旧地址，等结果返回却重读表单，就可能提交未经校验的新地址。下面从同一份草稿和版本快照校验并生成补丁。

保存分两个阶段，共用同一个所有者：

1. **validating。** 保存入口为这次尝试生成 `submitId`。取得闩锁后，复制一份后续只读的快照，包含会话、提交 ID、账户、报表、基线、ETag、组织和草稿。表单自己的阶段状态负责提示和锁定，因为 mutation 还没启动。校验只读这份快照。网络暂不可用时保留输入，供用户重试。点“取消本次保存”会作废票据并释放闩锁，迟到的校验无法触发 PATCH。
2. **saving。** 全部校验通过后，再核对尝试对象和 `sessionId`。仍归当前尝试时，从**同一份快照、同一份基线**生成补丁，以同一个 ETag 发 PATCH。mutation 的 pending 状态驱动“正在保存…”，随后用快照里的 `submitId` 匹配回执。

#### 补丁只写改过的字段

带版本条件的整份替换也能防止覆盖别人已经写入的版本，但编辑器只改收件人和备注，完整替换还得读回并保留其他可写字段。本例沿用 [`If-Match` 版本条件](../../engineering-foundations/services/conditional-updates-and-etags.md)，只从基线和草稿计算需要提交的改动。

以下三种输入分别演示省略、删除和数组替换。空字符串仍是有值的备注，删除用 `null` 表达。[补丁正文怎样解释](../../engineering-foundations/services/conditional-updates-and-etags.md#%E8%A1%A5%E4%B8%81%E6%AD%A3%E6%96%87%E6%80%8E%E6%A0%B7%E8%A7%A3%E9%87%8A)

- 切到下载模式发 `{"delivery":{"channel":"download"}}`，不触及 `recipients`，由服务端规则移除它；
- 显式删除备注发 `{"note":null}`；
- 邮件模式下改了收件人，发送完整的新数组。

本例用户新增了 `analyst@example.test`，把备注改为 “Send after review”。基线是 v7：

~~~http
PATCH /api/accounts/acct-a/reports/42 HTTP/1.1
Content-Type: application/merge-patch+json
If-Match: "acct-a-report-42-v7"

{"delivery":{"recipients":["reader@example.test","analyst@example.test"]},"note":"Send after review"}
~~~

PATCH 的目标由快照里的账户和报表 ID 构造。下面是从 v7 出发、服务器接受了条件写入的分支。另一位管理员先保存时，同一个请求会走后面的 412 分支。

~~~http
HTTP/1.1 200 OK
Content-Type: application/json
ETag: "acct-a-report-42-v8"

{"id":42,"title":"Monthly summary","delivery":{"channel":"email","recipients":["reader@example.test","analyst@example.test"]},"note":"Send after review"}
~~~

这个 mutation 关闭自动重试（`retry: false`），以免把结果不明的写入悄悄重放。`sessionId` 和 `submitId` 只在客户端标识这次提交，用于判断迟到回执是否仍属于当前界面；它们不进 HTTP 正文，也不替代 ETag、授权或服务端幂等键。编辑器不对 PATCH 做乐观替换：它展示本地草稿和明确的 pending 状态，直到服务器确认。

| 返回 | 会话与界面 | 下一步 |
|---|---|---|
| `200`，正文和新强 ETag 可验证 | 按下一节核对缓存 | 失效该账户的列表查询；仍是当前尝试且当前表示与回执一致，才重建草稿 |
| `422` + 可识别的 Problem Details (HTTP 问题详情) | 保留基线和草稿，把合成 API 约定的字段错误放回相应控件 | 修正后重新校验、提交 |
| `412 Precondition Failed` | 保留原基线和完整草稿，表单进入待合并状态 | mutation 结算后重读当前表示，进入三方比较 |
| 网络中断、`5xx`、成功响应正文无法验证 | 保留草稿和原基线，说明“写入结果未确认” | 见[结果不明的写入](#%E7%BB%93%E6%9E%9C%E4%B8%8D%E6%98%8E%E7%9A%84%E5%86%99%E5%85%A5) |

该请求总是随基线带 `If-Match`。若调试时看到服务端要求前置条件的 `428`，先检查发送端是否漏带了标签。[412 和 428 各说明什么](../../engineering-foundations/services/conditional-updates-and-etags.md#412%20%E5%92%8C%20428%20%E5%90%84%E8%AF%B4%E6%98%8E%E4%BB%80%E4%B9%88)

### 成功回执后先核对缓存

拿到 v8 回执时，详情缓存里可能已经不是 v7 了：别的读取可能已把 v8 写进来，也可能已经读到了别人更新的 v9。若无条件用回执覆盖缓存，晚到的 v8 就会盖掉已知的 v9。所以成功回调先取消并等待该详情键的在途读取，再按缓存里的 ETag 分三种情况：

1. **缓存仍等于本次 `If-Match` 的基线（v7）**：用回执 v8 更新缓存。
2. **缓存已等于回执的 ETag（v8）**：同一版本已确认，复用缓存，不必重读。
3. **缓存是别的 ETag（如 v9）或为空**：保留已知值，不让回执覆盖，发一次重新验证的读取确定当前表示。

ETag 是不透明的标签，只比较相等，不按字符串推断新旧；图中的 v7、v8、v9 只是帮助追踪案例的后缀。

![v7 条件请求收到 v8 回执后，先核对详情缓存，再按版本与会话归属决定是否重建草稿](../../frontend/ui-state/resources/management-success-cache-check.svg)

核对之后才决定当前表单怎么办。只有回执仍属于当前会话和提交尝试（`sessionId`、`submitId` 都匹配），且确认的当前表示的 ETag 等于回执的 ETag，才从规范表示重建草稿。当前表示是别的版本时，保留草稿进入复核；没有已知表示且重读失败时，提示“写入已确认，当前版本无法重读”；已知不同版本但重读失败时，保留旧草稿，并说明这份已知版本是最后观测值、尚未重新确认，不把编辑器静默重置到较旧的 v8。旧尝试的回执只更新它捕获的账户/报表的缓存，不动当前表单。

成功回调用 mutation variables 里的账户、报表和提交身份，而不是组件当前的 props。列表前缀失效后，活跃列表查询按配置重取；若服务端把报表从 published 改成了 open，校准后的列表会按服务端集合移走这一行。

上述“取消同键旧读取再重读”的做法，前提是编辑器是这个详情键唯一的读取者。若应用另有焦点重取、轮询或组件级详情查询，就要让它们共用同一个协调器，或者用独立的核对请求并显式决定是否写缓存。

### 412：三份值比较后由用户确认

回到同一个 v7 起点，换一条结果分支。原收件人 R（`reader@example.test`）之外，本地新增了 A（`analyst@example.test`），备注改成 “Send after review”。另一位管理员先把标题写成 “Monthly summary — May”、备注写成 “Reviewed”。这份 v8 表示带自己的强标签 `"acct-a-report-42-v8-review"`。原 PATCH 带着 v7 标签，收到 412 后，本地改动仍只在草稿中。图中从这次拒绝接到重新读取和下一次提交。

~~~mermaid
%%{init: {"sequence": {"mirrorActors": false}}}%%
sequenceDiagram
    participant E as 我的编辑器
    participant S as 服务器
    participant O as 另一位管理员
    E->>S: GET 报表 42
    S-->>E: 基线 v7<br/>ETag "acct-a-report-42-v7"
    O->>S: 改 title 与 note
    Note over S: 当前版本 v8
    E->>S: PATCH（新增收件人 A、改 note）<br/>If-Match "acct-a-report-42-v7"
    S-->>E: 412，补丁未应用
    Note over E: 等 mutation 结算，取消同键旧 GET
    E->>S: GET，cache: "no-cache"
    S-->>E: v8 表示<br/>ETag "acct-a-report-42-v8-review"
    Note over E: 三方比较，用户逐组确认，以 v8 为新基线
    E->>S: PATCH（只有 recipients）<br/>If-Match "acct-a-report-42-v8-review"
    S-->>E: 200，ETag "acct-a-report-42-v9"
    Note over E: 按成功回执的三种情况核对缓存
~~~

遇到 412，可以保留草稿，让用户打开最新版手工重做。本例若只换成 v8 的 ETag 就重发，会覆盖另一位管理员写的 `Reviewed`。等旧 GET 结算后重新验证，将新读到的 v8 与原基线、本地草稿并排，供用户确认双方都改过的字段。确认后仍用 v8 的 ETag 条件写入。

![按字段比较 v7 基线、本地草稿与 v8 当前值，用户确认后以 v8 为新基线，新补丁只含收件人数组](../../frontend/ui-state/resources/conflict-three-way-rebase.svg)

`delivery.channel` 和 `recipients` 是联动字段组，不能无条件逐字段拼接。若 v8 已改成 download 并移除了 recipients，而本地新增了 A，逐字段套用会把地址隐藏或丢掉。这时把整个 delivery 组标为冲突，同时展示服务端的下载模式和本地的邮件草稿，让用户明确选择：保留 download 并丢弃收件人，或切回 email 并保留收件人。确认后按最终模式重新跑同步和异步校验，再生成条件补丁。

逐列和 v7 比，就知道该保留什么。标题只在服务端改过，采用 v8 的标题。这个分支的通知组只在本地改过，保留新增收件人。备注双方都改过，用户在图中选择 v8 的 “Reviewed”。于是拿 v8 当新基线再算一次，只有收件人数组仍有差异。

~~~http
PATCH /api/accounts/acct-a/reports/42 HTTP/1.1
Content-Type: application/merge-patch+json
If-Match: "acct-a-report-42-v8-review"

{"delivery":{"recipients":["reader@example.test","analyst@example.test"]}}
~~~

v8 期间没有再变化时，服务器返回 v9：

~~~http
HTTP/1.1 200 OK
Content-Type: application/json
ETag: "acct-a-report-42-v9"

{"id":42,"title":"Monthly summary — May","delivery":{"channel":"email","recipients":["reader@example.test","analyst@example.test"]},"note":"Reviewed"}
~~~

这次成功仍按上一节的三种情况核对缓存。若读取或用户确认之后资源又变了，新的 412 重新走一遍比较和确认；客户端从不静默换 ETag 重发。`If-Match` 用强比较，条件不满足时服务器不执行该方法。

### 结果不明的写入

网络中断、`5xx`，或者 `200` 的正文无法通过校验，都意味着客户端**不知道**写入有没有发生。已发出的 PATCH 即使在客户端中止，服务器也可能已经完成了它，所以不能把 Abort 当作回滚，也不能断定“写入没发生”然后盲目重发。

客户端能做的是：保留草稿和原基线，告诉用户“写入结果未确认”；等客户端请求结算后，发一次重新验证的 GET 核对当前资源。核对也有边界：若服务端仍可能处理那条断开的写请求，GET 的结果和那次写入孰先孰后，要由 API 的回执或一致性契约确定；即使读到的值和草稿一样，也不能证明是这次写入造成的。同理，若更早一次尝试的回执丢失，后来的 412 也不能证明那次写入一定没发生。

“结果不明”之后怎样查清、何时允许用同一个幂等键重放，是通用的未知结果机制，见[写请求超时后，怎样查清结果并安全重试？](../../engineering-foundations/services/deadlines-retries-and-unknown-outcomes.md#%E8%B6%85%E6%97%B6%E4%B9%8B%E5%90%8E%EF%BC%8C%E8%B0%83%E7%94%A8%E6%96%B9%E5%A4%84%E4%BA%8E%E4%BB%80%E4%B9%88%E7%8A%B6%E6%80%81%EF%BC%9F)；`PATCH` 不保证幂等、响应丢失后重放得到 `412` 无法区分“自己已写入”与“别人先写”，见条件写章的[412 之后客户端怎么办](../../engineering-foundations/services/conditional-updates-and-etags.md#412%20%E4%B9%8B%E5%90%8E%E5%AE%A2%E6%88%B7%E7%AB%AF%E6%80%8E%E4%B9%88%E5%8A%9E)。AI 工程里的退款状态机是同一机制的一个领域实例，见[退款请求超时后，怎样查清结果而不重复退款？](../../ai-engineering/runs/external-writes-and-reconciliation.md)。

### 代码：意图、票据、闩锁与补丁

下面依次摘出选择、打开、成功回执核对、字段校验和提交协调的关键接线。`waitForPendingWrite` 等待同一详情键上旧写入及其缓存回调。`mutate` 是调用 PATCH 的适配函数，它将响应或网络异常转成表中对应结果，成功时等 `onPatchSuccess` 完成再返回 `saved`。其余结果由协调器交给表单的 `commit`。像 `getReport`、`rebaseEditor` 这样的函数由应用提供。

> [!example]- 打开意图、成功回执核对、校验票据、尝试闩锁与补丁生成
>
> ~~~ts
> // ---- 选择范围守卫（表格渲染时）----
> const selectionIsCurrent =
>   selectionScope?.accountId === accountId && selectionScope?.status === status;
> const activeIds = selectionIsCurrent ? selectedIds : [];   // 本次渲染就不可用
> useLayoutEffect(() => {
>   if (!selectionIsCurrent) {
>     dispatch(selectionCleared());
>     setSelectionScope({ accountId, status });
>   }
> }, [accountId, status, selectionIsCurrent, dispatch]);
>
> // ---- 读取当前详情：先清同键旧读取，再要求 HTTP 重新验证 ----
> const detailKey = (v: { accountId: string; reportId: string }) =>
>   ["reports", v.accountId, "detail", v.reportId] as const;
>
> async function readCurrentDetail(v: { accountId: string; reportId: string }) {
>   const key = detailKey(v);
>   await queryClient.cancelQueries({ queryKey: key, exact: true });
>   return queryClient.fetchQuery({
>     queryKey: key,
>     queryFn: async ({ signal }) => validateDetailAndStrongETag(
>       await getReport(v.reportId, { accountId: v.accountId, signal, cache: "no-cache" }),
>       v.reportId),
>     staleTime: 0,
>   });
> }
>
> // ---- 打开意图 ----
> type OpenIntent = { sessionId: string; accountId: string; reportId: string };
>
> async function loadOpenIntent(intent: OpenIntent) {
>   if (!sameIntent(activeOpen.current, intent)) return;
>   setDrawer({ kind: "loading", intent });
>   try {
>     await waitForPendingWrite(detailKey(intent));
>     if (!sameIntent(activeOpen.current, intent)) return;
>     const saved = await readCurrentDetail(intent);
>     if (!sameIntent(activeOpen.current, intent)) return;      // 旧意图：只留在缓存
>     setDrawer({ kind: "editing", session: makeSession(intent, saved) });
>   } catch {
>     if (sameIntent(activeOpen.current, intent)) {
>       setDrawer({ kind: "error", intent, message: "详情无法读取或验证；可重试或关闭" });
>     }
>   }
> }
>
> // 历史变化、切账户、卸载也要作废这些身份。
> function invalidateDrawer() {
>   saveCoordinator.cancelValidation();
>   if (activeSessionId.current) {
>     formAttemptGate.cancelStep(activeSessionId.current);
>     invalidateSessionTickets(activeSessionId.current);
>   }
>   activeSessionId.current = null;
>   activeOpen.current = null;
> }
>
> function closeDrawer() {
>   invalidateDrawer();
>   setDrawer({ kind: "closed" });
> }
>
> // ---- 成功回执：按缓存 ETag 三分 ----
> type PatchVars = {
>   sessionId: string; submitId: string; accountId: string;
>   reportId: string; etag: string; patch: Patch;
> };
>
> async function onPatchSuccess(saved: Detail, vars: PatchVars) {
>   const key = detailKey(vars);
>   await queryClient.cancelQueries({ queryKey: key, exact: true });
>   const cached = queryClient.getQueryData<Detail>(key);
>   let latest = cached;
>   let revalidationFailed = false;
>   if (cached?.etag === vars.etag) {                 // 1. 仍是基线：写入回执
>     queryClient.setQueryData(key, saved);
>     latest = saved;
>   } else if (cached?.etag !== saved.etag) {         // 3. 别的版本或空：重读
>     try { latest = await readCurrentDetail(vars); } catch { revalidationFailed = true; }
>   }                                                 // 2. 已等于回执：复用
>   void queryClient.invalidateQueries({ queryKey: ["reports", vars.accountId, "list"] });
>   if (!isCurrentAttempt(vars)) return;              // 旧尝试：不动当前表单
>   if (latest && latest.etag !== saved.etag) showSavedButChangedReview(saved, latest, { revalidationFailed });
>   else if (latest) rebaseEditor(saved);
>   else showSavedButCurrentUnconfirmed(saved);
> }
>
> // ---- 校验票据 ----
> type Recipient = { clientId: string; value: string };
> type Ticket = { sessionId: string; clientId: string; generation: number; snapshot: string };
> type Outcome =
>   | { kind: "valid" } | { kind: "invalid"; message: string }
>   | { kind: "unavailable"; message: string } | { kind: "stale" };
>
> const latestTicket = new Map<string, Ticket>();
> const generation = new Map<string, number>();
> const keyOf = (sessionId: string, clientId: string) => `${sessionId}:${clientId}`;
>
> async function validateRecipient(
>   sessionId: string, row: Recipient, organizationId: string,
>   check: (i: { value: string; organizationId: string }) => Promise<{ ok: boolean; message?: string }>,
>   showIssue: (message: string | undefined) => void,
> ): Promise<Outcome> {
>   const key = keyOf(sessionId, row.clientId);
>   const value = row.value.trim();
>   const snapshot = JSON.stringify({ value, organizationId });
>   const ticket = { sessionId, clientId: row.clientId, generation: (generation.get(key) ?? 0) + 1, snapshot };
>   generation.set(key, ticket.generation);
>   latestTicket.set(key, ticket);
>   const stillCurrent = () => {
>     const t = latestTicket.get(key);
>     return t?.generation === ticket.generation && t.snapshot === snapshot;
>   };
>   try {
>     const result = await check({ value, organizationId });
>     if (!stillCurrent()) return { kind: "stale" };
>     if (result.ok) { showIssue(undefined); return { kind: "valid" }; }
>     const message = result.message?.trim() || "该地址未通过校验";
>     showIssue(message);
>     return { kind: "invalid", message };
>   } catch {
>     if (!stillCurrent()) return { kind: "stale" };
>     const message = "暂时无法验证；保留当前草稿";
>     showIssue(message);
>     return { kind: "unavailable", message };
>   }
> }
>
> function invalidate(sessionId: string, clientId: string, showIssue: (m: string | undefined) => void) {
>   const key = keyOf(sessionId, clientId);
>   generation.set(key, (generation.get(key) ?? 0) + 1);
>   latestTicket.delete(key);
>   showIssue(undefined);
> }
>
> // ---- 会话级尝试闩锁：Continue、Save、Retry 共用 ----
> type FormAttempt = { sessionId: string; kind: "step" | "save" };
>
> function createFormAttemptGate() {
>   let active: FormAttempt | null = null;
>   return {
>     begin(a: FormAttempt) { if (active) return false; active = a; return true; },
>     owns(a: FormAttempt) { return active === a; },
>     release(a: FormAttempt) { if (active === a) active = null; },
>     cancelStep(sessionId: string) {
>       if (active?.kind === "step" && active.sessionId === sessionId) active = null;
>     },
>     busy() { return active !== null; },
>   };
> }
>
> async function runStepAttempt(gate, sessionId, snapshot, isCurrent, validate, commit) {
>   const attempt: FormAttempt = { sessionId, kind: "step" };
>   if (!gate.begin(attempt)) return { kind: "busy" };        // 同步取得
>   try {
>     const copy = structuredClone(snapshot);
>     const outcome = await validate(copy);
>     if (!gate.owns(attempt) || !isCurrent(sessionId, copy) || outcome.kind === "stale") {
>       return { kind: "stale" };
>     }
>     commit(outcome);                                     // 先更新表单状态，再释放
>     return { kind: "checked", outcome };
>   } finally {
>     gate.release(attempt);
>   }
> }
>
> type SaveInput = Omit<PatchVars, "patch"> & {
>   organizationId: string;
>   baseline: Report;
>   draft: Draft;
> };
> type SaveAttempt = { phase: "validating" | "saving"; owner: FormAttempt; snapshot: SaveInput };
>
> function createSaveCoordinator(gate, currentSessionId, validateSnapshot, mutate, commit, invalidateSnapshot) {
>   let active: SaveAttempt | null = null;
>   return {
>     async submit(input: SaveInput) {
>       const owner: FormAttempt = { sessionId: input.sessionId, kind: "save" };
>       if (!gate.begin(owner)) return { kind: "busy" };
>       try {
>         const snapshot = structuredClone(input);
>         const attempt: SaveAttempt = { phase: "validating", owner, snapshot };
>         active = attempt;
>         const stillMine = () =>
>           active === attempt && gate.owns(owner) && currentSessionId() === snapshot.sessionId;
>         const validation = await validateSnapshot(snapshot);
>         if (!stillMine() || validation.kind === "stale") return { kind: "stale" };
>         if (validation.kind !== "valid") {
>           commit(validation);
>           return validation;
>         }
>         attempt.phase = "saving";
>         const { sessionId, submitId, accountId, reportId, etag, baseline, draft } = snapshot;
>         const outcome = await mutate({
>           sessionId, submitId, accountId, reportId, etag, patch: makePatch(baseline, draft),
>         });
>         if (!stillMine()) return { kind: "stale" };
>         if (outcome.kind !== "saved") commit(outcome);
>         return outcome;
>       } finally {
>         if (active?.owner === owner) active = null;
>         gate.release(owner);
>       }
>     },
>     cancelValidation() {                                   // 只在 validating 阶段有效
>       if (active?.phase !== "validating") return false;
>       const { snapshot, owner } = active;
>       active = null;
>       gate.release(owner);
>       invalidateSnapshot(snapshot);
>       return true;
>     },
>   };
> }
>
> // ---- 补丁与重建 ----
> type Report = {
>   id: number; title: string;
>   delivery: { channel: "email" | "download"; recipients?: string[] }; note?: string;
> };
> type Draft = { channel: "email" | "download"; recipients: Recipient[]; note?: string };
> type Patch = {
>   delivery?: { channel?: "email" | "download"; recipients?: string[] }; note?: string | null;
> };
>
> function makePatch(baseline: Report, draft: Draft): Patch {
>   const patch: Patch = {};
>   const delivery: NonNullable<Patch["delivery"]> = {};
>   if (draft.channel !== baseline.delivery.channel) delivery.channel = draft.channel;
>   if (draft.channel === "email") {                        // 隐藏的收件人不序列化
>     const recipients = draft.recipients.map(row => row.value.trim());
>     if (JSON.stringify(recipients) !== JSON.stringify(baseline.delivery.recipients ?? [])) {
>       delivery.recipients = recipients;                    // 数组整体替换
>     }
>   }
>   if (Object.keys(delivery).length) patch.delivery = delivery;
>   if (draft.note !== baseline.note) patch.note = draft.note ?? null;   // null = 删除
>   return patch;
> }
>
> function draftFromServer(saved: Report, newClientId: () => string): Draft {
>   return {
>     channel: saved.delivery.channel,
>     recipients: (saved.delivery.recipients ?? []).map(value => ({ clientId: newClientId(), value })),
>     ...(saved.note === undefined ? {} : { note: saved.note }),
>   };
> }
> ~~~

同一套生命周期也适用于独立的详情路由：它不依赖表格入口，只要新建会话、读取当前详情与 ETag，再沿用同样的草稿、校验和条件提交规则。换用表单库时，库里的 dirty、error、reset 状态同样要按会话和结果归属来处理。

### 保存结果正确之后，界面能及时跟上吗？

保存后的表格可以重读，编辑器也已经知道怎样把迟到回执落到正确的位置。接下来回到报表明细：即使数据归属正确，搜索词每变一次就重算全表，输入也可能卡顿。下一章沿用 May、April 说明怎样先显示用户输入，再让结果赶上。[昂贵更新时，怎样让输入保持即时？](#45.%20%E6%98%82%E8%B4%B5%E6%9B%B4%E6%96%B0%E6%97%B6%EF%BC%8C%E6%80%8E%E6%A0%B7%E8%AE%A9%E8%BE%93%E5%85%A5%E4%BF%9D%E6%8C%81%E5%8D%B3%E6%97%B6%EF%BC%9F)

> [!info]- 来源
> - 路由模式、查询参数与导航（“案例”“选择怎样跨页保留”）：[React Router: Picking a Mode](https://reactrouter.com/start/modes)、[`useSearchParams`](https://reactrouter.com/api/hooks/useSearchParams)、[`useNavigate`](https://reactrouter.com/api/hooks/useNavigate)；截至 2026-11-13 官方文档为 v8.5.1，示例用 Declarative Mode。
> - 查询键、pending/error/fetching、取消、mutation 缓存更新与失效（“打开意图”“成功回执后先核对缓存”）：[Query Keys](https://tanstack.com/query/latest/docs/framework/react/guides/query-keys)、[Queries](https://tanstack.com/query/latest/docs/framework/react/guides/queries)、[Query Cancellation](https://tanstack.com/query/latest/docs/framework/react/guides/query-cancellation)、[`useMutation`](https://tanstack.com/query/latest/docs/framework/react/reference/functions/useMutation)、[Updates from Mutation Responses](https://tanstack.com/query/latest/docs/framework/react/guides/updates-from-mutation-responses)、[Query Invalidation](https://tanstack.com/query/latest/docs/framework/react/guides/query-invalidation)；截至 2026-11-13 为 v5 Latest，本地复现版本 `@tanstack/react-query` 5.107.1。
> - Fetch 的 `no-cache` 模式（有缓存响应时发条件请求、否则普通请求，并更新缓存）：[Fetch Standard §2.2.5 Requests](https://fetch.spec.whatwg.org/#concept-request-cache-mode)，Living Standard 截至 2026-10-19。
> - 会话状态与 key 重置（“一次编辑会话由五件东西组成”）：[Preserving and Resetting State](https://react.dev/learn/preserving-and-resetting-state)。
> - 强 `If-Match` 比较与 `412`（“412：三份值比较”）：[RFC 9110 §13.1.1](https://www.rfc-editor.org/rfc/rfc9110.html#section-13.1.1)；Merge Patch 的 `null` 删除与数组整体替换（“补丁只写改过的字段”）：[RFC 7396](https://www.rfc-editor.org/rfc/rfc7396.html)。字段形状、下载模式规范化和错误映射是本合成 API 的约定。
> - Problem Details 允许接口契约扩展错误成员（保存结果表中的 `422`）：[RFC 9457 §3.2 与 §4.1](https://www.rfc-editor.org/rfc/rfc9457.html#section-3.2)。字段对应关系由本合成 API 约定。
> - 选择 slice 的 Redux 版本：Redux Toolkit 2.14.0、React Redux 9.3.1，见 [Redux 与异步工作流](#43.%20Redux%20%E6%80%8E%E6%A0%B7%E7%AE%A1%E7%90%86%E8%B7%A8%E7%BB%84%E4%BB%B6%E7%9A%84%E5%AE%A2%E6%88%B7%E7%AB%AF%E7%8A%B6%E6%80%81%E5%92%8C%E5%BC%82%E6%AD%A5%E8%AF%B7%E6%B1%82%EF%BC%9F)。
## 45. 昂贵更新时，怎样让输入保持即时？

前面的请求和保存已经能把结果交给正确的界面。即使结果都在本地，输入一变就重算整张列表也可能让输入框卡住。本章先用搜索说明怎样让输入与昂贵的列表各自更新，再用查看摘要说明等待代码或数据时怎样保留可用的界面。

**案例。** 回到报表 42 的明细页，浏览器已经拿到 May 和 April。本章用这两行展示状态的先后。只有数据更多、列表渲染实测占用主线程时，才有必要做这项优化。行为按 React 19.3 与 React DOM 19.3 核对。

### 紧急更新与可延后的更新

最直接的写法是让输入框和列表都从 `query` 取值，输入一个字符就一起更新。只有 May、April 两行时，这样写简单，结果也能同步跟上。如果大量行组件的 render 占住主线程，新字符要等列表一起算完才能显示，下一次输入也可能排队。输入框要及时显示新字符，这是 urgent update (紧急更新)。列表短暂显示上一轮结果，用户通常还能继续打字。

React 可以先提交紧急的部分，再尝试可延后的 render。期间收到更新的输入，可以放弃尚未提交的计算，先显示输入、随后按最新值重来。代价是部分计算可能白做，列表暂时对应的旧搜索词也需要在画面上有提示。

这里的后台 render 仍在主线程上。React 可以在处理组件之间让出主线程，一个组件内部的 `reports.filter(...)` 一旦开始，仍要运行到结束。

### useDeferredValue：输入先提交，结果后跟上

如果输入会发请求，可以用 [debounce (防抖)](#debounce%20%E4%B8%8E%20throttle%EF%BC%9A%E9%97%AD%E5%8C%85%E9%87%8C%E7%9A%84%E8%AE%A1%E6%97%B6%E7%8A%B6%E6%80%81) 合并连打的输入。这里的行已在本地，若设成停止输入 300 ms 后再算，主线程有空也得等满 300 ms。

输入框读 `query`，由 `onChange` 立即排入新值。结果列表 `ReportResults` 读 `useDeferredValue(query)` 返回的 `deferredQuery`。更新时 React 先让输入用新值提交，列表仍收到上一次的延后值，再尝试把新查询词交给列表。两值不同时，`isStale` 为真，页面提示列表正在追赶。

假设初始搜索词为空，列表显示 May、April。用户一次把搜索框填成 `apr`（例如粘贴），React 分两轮处理这次输入：

![useDeferredValue 先提交输入框和陈旧提示。后台计算完成时提交 April，期间若被新输入打断则放弃本轮。](../../frontend/ui-state/resources/react-deferred-value-lanes.svg)

第 ② 步的列表仍收到同一个搜索词和数组引用，才能靠下节的 `memo` 跳过 render。如果浏览器在两轮提交后才绘制，用户只会看到最终列表。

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

- **输入状态保持紧急。** 若把 `setQuery` 本身标为 Transition (过渡更新)，`useDeferredValue` 在这次更新中直接返回新值。输入与列表无法按图那样分两轮提交。
- **结果组件必须能在紧急那一轮被跳过**，下一节解释。

### memo 边界决定能否跳过旧列表

图中第 ② 步能跳过 `ReportResults`，靠的是 `memo` (记忆化组件)：它按浅比较检查 props，`reports` 和 `query` 都没变就跳过这次 render。没有这道边界，紧急 render 会用旧的 `deferredQuery` 把整个列表重算一遍，输入照样变慢。

默认用 `Object.is` 逐项比较 props，搜索词按字符串值比，数组按引用比。只改输入时应保留 `reports` 的引用，真正换数据时再传新数组。若父组件每次创建新数组，紧急轮仍会重算列表。React Compiler (React 编译器)也可能自动建立这种复用，本例直接用 `memo` 标出依赖。[React 渲染慢时，先改什么？](#57.%20React%20%E6%B8%B2%E6%9F%93%E6%85%A2%E6%97%B6%EF%BC%8C%E5%85%88%E6%94%B9%E4%BB%80%E4%B9%88%EF%BC%9F)

### deferred 不是 debounce

`useDeferredValue` 和 debounce (防抖)解决不同的问题：

- **后台 render 不设固定时长。** 紧急更新处理完，React 就可以开始后台 render。
- **请求频率要另行控制。** 远端搜索仍可能在后台 render 时按搜索词发新请求，可以用防抖或查询层策略合并。
- **同步计算要单独优化。** 若全量过滤本身已经是长任务，应缩小数据、改进算法、分块让出主线程，或把工作放进 Web Worker (网页工作线程)。怎样识别这种瓶颈，见[用户觉得慢时，怎样从指标走到证据？](#55.%20%E7%94%A8%E6%88%B7%E8%A7%89%E5%BE%97%E6%85%A2%E6%97%B6%EF%BC%8C%E6%80%8E%E6%A0%B7%E4%BB%8E%E6%8C%87%E6%A0%87%E8%B5%B0%E5%88%B0%E8%AF%81%E6%8D%AE%EF%BC%9F)。

### useTransition：把一次界面切换标为非紧急

现在换一个独立场景，先清空搜索。按“最早优先”显示完整的 April、May，再点“查看摘要”，切换到按需加载的 `ReportSummary`。这次要安排的是整个视图的切换。

摘要已经就绪、渲染很轻时，直接 `setView("summary")` 就够了。若代码还在下载，视图所在的 Suspense 边界可以用 fallback (等待占位) 暂时代替它，但用户会失去原来还能看的列表。给切换加上 Transition 后，React 可以保留这块边界已显示的列表，等到摘要就绪再切换。

`useTransition` 返回 `[isPending, startTransition]`。`startTransition(fn)` 立即调用 `fn`，给它同步排入的状态更新标记优先级。`isPending` 在切换完成前可用来显示“正在准备摘要”。既然 Transition 可被更紧急的更新打断，受控文本输入仍需要直接更新自己的值。

~~~tsx
const ReportSummary = lazy(() => import("./ReportSummary.js"));

function openSummary() {
  startTransition(() => {
    setView("summary");
  });
}
~~~

### Suspense 在等什么，等待时显示什么

摘要可以通过[动态导入](#%E5%8A%A8%E6%80%81%20import%28%29%20%E4%B8%BA%E4%BB%80%E4%B9%88%E5%9C%A8%E6%9E%84%E5%BB%BA%E6%9C%9F%E5%B0%B1%E6%98%AF%E4%B8%80%E6%9D%A1%E5%BC%82%E6%AD%A5%E8%BE%B9%EF%BC%9F)移出首包。只有一个按需模块时，在点击后自行维护加载和失败状态就能切换。若同一区域还要等数据，父组件就得协调各个读取的完成状态。

`<Suspense fallback={…}>` 包住一块子树。子树里的组件在 render 时发现所需资源还没就绪，就 suspend (挂起)，由最近的 Suspense 边界决定等待期间显示什么。能让边界进入等待的资源有：

- `lazy` 加载的组件代码；
- 通过 `use(promise)` 读取的 Promise；
- 集成了 Suspense 的框架或数据读取库（例如下面的 TanStack `useSuspenseQuery`）；
- 带 `precedence` 属性的样式表。

边界处理的是 render 当下发现的等待。资源就绪后，React 重试这块子树的 render。写在普通 Effect 或事件处理器里的 `fetch` 要自行维护请求状态，因为 render 并没有读到那份在途的 Promise。

“资源还没就绪”不等于“把已有页面换成加载提示”。同一个边界在等摘要模块时，显示什么取决于它是否已经有内容，以及这次更新是不是 Transition：

| 开始等待时 | 等待期间显示 | 模块就绪后 |
| --- | --- | --- |
| 已显示列表，点击用 Transition 更新 `view` | 保留 April、May；`isPending` 为真，可提示“正在准备摘要” | 重试 render，提交摘要“当前共有 2 条报表” |
| 对照：同一次点击用普通（紧急）更新 `view` | fallback 替换掉列表 | 重试 render，提交摘要 |
| 首次挂载就直接渲染摘要 | fallback，因为没有旧内容可保留 | 首次提交摘要 |

模块很快加载完时，用户可能根本看不到任何等待提示。

模块加载失败时，由最近的错误边界显示错误，见[错误发生在哪里，决定了谁能接住它？](#46.%20%E9%94%99%E8%AF%AF%E5%8F%91%E7%94%9F%E5%9C%A8%E5%93%AA%E9%87%8C%EF%BC%8C%E5%86%B3%E5%AE%9A%E4%BA%86%E8%B0%81%E8%83%BD%E6%8E%A5%E4%BD%8F%E5%AE%83%EF%BC%9F)。注意 `lazy` 会缓存它的 loader Promise：同一个 `lazy` 声明失败后，仅仅重置错误边界不会再次调用 loader。可以提供刷新页面的恢复入口，让新页面重新请求模块；前提是发布资源或网络已经恢复。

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

### use(promise) 必须复用同一个 Promise

单个客户端请求可以在 [Effect 中读取并管理结果](#37.%20React%20%E6%80%8E%E6%A0%B7%E6%8A%8A%E4%B8%80%E6%AC%A1%E7%94%A8%E6%88%B7%E6%93%8D%E4%BD%9C%E5%8F%98%E6%88%90%E7%95%8C%E9%9D%A2%E6%9B%B4%E6%96%B0%EF%BC%9F)。如果框架已在服务端启动读取，等客户端提交后再从 Effect 发请求会白等一段时间。把框架提供的 Promise 交给组件，就能在渲染时读取同一次请求的结果。

React 19 的 `use(promise)` 在 render 中读取 Promise。第一次读到 pending 时挂起，最近的 Suspense 接手等待。等同一个 Promise 履行，重试 render 读到已有结果，才能提交界面。若它被拒绝，错误交给最近的错误边界。

**同一次读取的 render 与重试要复用同一个 Promise。** 若写成 `use(fetchSummary())`，每次 React 重试渲染都会再次发起读取，React 也会对未缓存的 Promise 发出警告。让服务端组件创建 Promise 后传下来，或由支持 Suspense 的数据框架按键缓存。

### 异步 Action：等待期间保持 isPending

摘要显示后，用户可能要刷新摘要数据。只做一个普通请求时，在事件处理器里设 `loading=true`，再在 `finally` 清掉就够了。这里还想保留已经显示的摘要，等新结果提交后再收起反馈。手写标志若在请求完成时清掉，新摘要可能仍在等待 render。

React 19 中，`useTransition` 返回的 `startTransition` 可以接收 async 函数，称为 Action (动作)。`isPending` 一直为 `true`，直到 Action 及其关联的界面更新完成。读取、失败处理和请求归属依然由应用决定。

> [!warning] await 之后的更新要再包一次
> React 目前不会自动把 `await` 之后排入的状态更新算进同一个 Transition。成功或失败后写状态时，要再用一次 `startTransition` 包住，否则这些更新按普通优先级处理。

把查看摘要示例中的“当前共有 2 条报表”作为 `initialSummary` 传入。点刷新后先保留这行并显示“正在刷新”。成功后在新的 `startTransition` 中更新摘要、清除错误。失败时保留这行、显示错误。

下面的示例只有一个刷新入口，pending 时禁用按钮即可。如果允许同时刷新两次，先发的读取可能晚到，需要按[请求身份](#%E5%BC%82%E6%AD%A5%E7%BB%93%E6%9E%9C%E6%8C%89%E8%BA%AB%E4%BB%BD%E5%BD%92%E5%B1%9E)决定界面用哪份结果。若同一表单的变更必须依次执行，`useActionState` 会让提交排队，每次把上一笔的返回值交给下一笔。

> [!example]- 完整示例：异步刷新、等待与失败
>
> ~~~tsx
> import { useState, useTransition } from "react";
>
> export function SummaryRefresh({ initialSummary, fetchSummary }: {
>   initialSummary: string;
>   fetchSummary: () => Promise<string>;
> }) {
>   const [summary, setSummary] = useState(initialSummary);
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

### 实例：TanStack Query 的 Suspense 读取（v5）

普通 [`useQuery` 由组件根据状态和数据决定显示什么](#%E7%94%A8%20status%20%E5%92%8C%20data%20%E4%B8%80%E8%B5%B7%E5%86%B3%E5%AE%9A%E6%98%BE%E7%A4%BA)。若摘要和列表要共用首屏占位，就需要协调两份初次读取。

TanStack Query v5 提供 `useSuspenseQuery`，沿用查询键和缓存，把首次等待交给边界。假设摘要和列表都没有缓存，若在同一个组件里连续调用两个 `useSuspenseQuery`，遇到第一个等待就会离开这轮 render，第二个还没执行。两份数据互不依赖时，可用 `useSuspenseQueries` 一次发起。v5 用这些专门的 Hook 替代 v4 的 `useQuery({ suspense: true })`。

首次读取失败和后台刷新失败的处理不同，见[查询错误怎样交给边界](#%E6%9F%A5%E8%AF%A2%E9%94%99%E8%AF%AF%E6%80%8E%E6%A0%B7%E4%BA%A4%E7%BB%99%E8%BE%B9%E7%95%8C%EF%BC%88TanStack%20Query%20v5%20%E5%AE%9E%E4%BE%8B%EF%BC%89)。

### hydration：客户端首轮必须和服务端 HTML 一致

前面的例子都从能输入、能点击的页面开始。若报表像 Next.js 支线那样先交付 HTML，React 第一次在客户端 render 时还要认出已有节点。`createRoot` 用于从头渲染，首次 render 会清掉挂载点的旧内容。`hydrateRoot` 则复用已有节点来接上交互，前提是服务端输出与客户端首轮一致。

不一致时：

- **文本内容或 DOM 结构不匹配**，hydration 失败，React 改为在客户端重新渲染。不匹配发生在某个 Suspense 边界内时，从最近的边界开始重建；没有边界时重建整个根。
- **属性值不匹配**，React 不保证修补，页面可能保留服务端给出的错误属性。

例如行距偏好只存在浏览器，服务端先输出舒适行距，客户端首轮也使用舒适行距。挂载后再在 Effect 读到“紧凑”并更新。窗口尺寸等外部值也可以用 `useSyncExternalStore` 的服务端快照参数提供一致的起点。[自定义 Hook 怎样读取外部状态](#%E8%87%AA%E5%AE%9A%E4%B9%89%20Hook%20%E5%A4%8D%E7%94%A8%E8%A1%8C%E4%B8%BA%EF%BC%8C%E4%B8%8D%E5%85%B1%E4%BA%AB%E7%8A%B6%E6%80%81)

> [!info] 版本差异：根入口与并发特性
> `useDeferredValue` 和 `useTransition` 自 React 18 提供，React 19 加入异步 Action。React 18 中 `ReactDOM.render` 仍可用但已弃用，它按 React 17 的旧模式运行，不启用并发特性；React 19 已移除这个 API，客户端入口是 `createRoot`（新渲染）或 `hydrateRoot`（接管服务端 HTML）。

### 何时选哪个

| 你要的效果 | 用什么 | 不能指望它 |
| --- | --- | --- |
| 输入即时，依赖它的昂贵子树稍后跟上 | `useDeferredValue` + 子树的 `memo` 边界 | 减少请求次数、缩短同步计算 |
| 一次按钮切换不要阻塞其他交互，等待时保留旧界面 | `useTransition` | 控制受控文本输入；保证异步请求顺序 |
| 等代码或数据时，为一块区域指定等待界面 | `<Suspense>` + `lazy` / `use(promise)` / Suspense 数据 Hook | 发现 Effect 里的普通 `fetch` |
| 一次异步操作期间持续显示 pending | async Action（React 19） | 自动把 `await` 后的更新算进 Transition |
| 限制远端搜索请求频率 | debounce 或查询层策略 | 让输入框更即时 |
| 同步计算本身就是长任务 | 分块让出主线程、Web Worker | 由 React 优先级 API 解决 |

### 等待之外，失败交给谁？

本章把一次昂贵更新拆成两部分：紧急的输入和按钮反馈先提交，延后的列表和视图在后台计算；Suspense 决定等待代码和数据时是保留旧界面还是显示 fallback。等待之外的另一种结局是失败：模块加载失败、`use` 读到被拒绝的 Promise、render 抛错。哪些失败会交给错误边界，边界放在哪、重试按钮到底重试了什么，是[错误发生在哪里，决定了谁能接住它？](#46.%20%E9%94%99%E8%AF%AF%E5%8F%91%E7%94%9F%E5%9C%A8%E5%93%AA%E9%87%8C%EF%BC%8C%E5%86%B3%E5%AE%9A%E4%BA%86%E8%B0%81%E8%83%BD%E6%8E%A5%E4%BD%8F%E5%AE%83%EF%BC%9F)要回答的问题。若问题来自同时挂载过多结果行，见[长列表的成本在哪里，分页和虚拟化各省掉什么？](#58.%20%E9%95%BF%E5%88%97%E8%A1%A8%E7%9A%84%E6%88%90%E6%9C%AC%E5%9C%A8%E5%93%AA%E9%87%8C%EF%BC%8C%E5%88%86%E9%A1%B5%E5%92%8C%E8%99%9A%E6%8B%9F%E5%8C%96%E5%90%84%E7%9C%81%E6%8E%89%E4%BB%80%E4%B9%88%EF%BC%9F)。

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
## 46. 错误发生在哪里，决定了谁能接住它？

上一章用 Suspense 等待摘要和列表就绪。若等来的代码或数据在使用时出错，页面还要知道哪一块能换成错误提示、用户从哪里恢复。本章用报表列表失败的一次 render，区分 React 能接住的错误和应用要自行处理的失败。

[一次失败该由哪一层处理？](#30.%20%E4%B8%80%E6%AC%A1%E5%A4%B1%E8%B4%A5%E8%AF%A5%E7%94%B1%E5%93%AA%E4%B8%80%E5%B1%82%E5%A4%84%E7%90%86%EF%BC%9F)给出了三个问题：哪个操作失败、哪一层还有足够的上下文、这一层选择恢复还是继续传播。错误边界是其中 UI 层的一个答案：它知道“这块界面坏了，换成什么给用户看”，但不知道请求为什么失败、数据该怎样修。

**案例。** 沿用主线一的报表页。用户已选“最早优先”，父组件把排好序的 April、May 交给列表组件 `ReportsList`。列表显示失败时，用户还需要操作排序工具栏。行为按 React 19.3 核对。

### 错误边界是什么

读取接口失败时，可以在拿结果的地方显示重试，仍保留列表。另一种情况是 `ReportsList` 已经拿到了输入，却在计算 JSX 时抛错。React 需要知道哪一棵子树可以换成备用界面。本例用 `ReportBoundary` 包住列表，出错时卸载失败的子树，工具栏继续可用。恢复列表时也要重新建立这块子树的局部状态。

Error Boundary (错误边界)是一个包住子树的组件：子树出错时，它改为显示 fallback (备用界面)。React 内置的边界只能写成类组件，靠两个方法：

- `static getDerivedStateFromError(error)` 根据错误返回新状态，让下一次 render 显示 fallback；
- `componentDidCatch(error, info)` 在 commit 阶段运行，用来记录错误和 `info.componentStack` (组件栈)。

排查时注意：React 开发构建会把已被边界接住的错误继续报告到 `window`，全局 `error` 监听器因此也能看到它；这不代表边界没有接手。生产构建里，被边界接住的错误不会冒泡到 `window`。全局错误事件本身只是诊断信号，见[一次失败该由哪一层处理？](#30.%20%E4%B8%80%E6%AC%A1%E5%A4%B1%E8%B4%A5%E8%AF%A5%E7%94%B1%E5%93%AA%E4%B8%80%E5%B1%82%E5%A4%84%E7%90%86%EF%BC%9F)。

页面其他部分用函数组件写时，在子树外包一个类边界即可，也可以用现成的边界库。

### 哪些失败会交给边界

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

#### 为什么 try/catch 包住 JSX 接不住

父组件执行 `try { return <ReportsList reports={reports} /> } catch { … }` 时，只创建了元素描述。等 `ReportsList` 真的读取 `report.id`，已经是 React 在渲染这棵树，父组件的 `try` 已退出。把边界放在树上，才能覆盖 React 随后对这个子组件的调用。

### 边界放在用户能理解、能恢复的位置

![报表列表位于错误边界内，排序区在边界外](../../frontend/ui-state/resources/react-error-boundaries-scope.svg)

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

#### 用 key 让边界随数据域重置

`<ReportBoundary key={accountId}>` 让切换账户时重新创建边界和列表子树，新账户从初始状态开始。[更换 `key` 怎样重置子树状态](#key%20%E5%86%B3%E5%AE%9A%E7%8A%B6%E6%80%81%E5%B1%9E%E4%BA%8E%E8%B0%81) 多个账户共用查询缓存时，还要用查询键里的账户隔离缓存，并校验收到的数据。[服务端数据怎样缓存、刷新和乐观更新，迟到的响应又归谁？](#42.%20%E6%9C%8D%E5%8A%A1%E7%AB%AF%E6%95%B0%E6%8D%AE%E6%80%8E%E6%A0%B7%E7%BC%93%E5%AD%98%E3%80%81%E5%88%B7%E6%96%B0%E5%92%8C%E4%B9%90%E8%A7%82%E6%9B%B4%E6%96%B0%EF%BC%8C%E8%BF%9F%E5%88%B0%E7%9A%84%E5%93%8D%E5%BA%94%E5%8F%88%E5%BD%92%E8%B0%81%EF%BC%9F)

### “重试”按钮到底重试了什么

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

本例的坏输入会稳定复现错误，重试前要让数据拥有者修正或重新读取。暂时性渲染错误则可能只需重置边界。真实的 API 响应先在数据入口校验，失败时直接提供读取错误和重试入口。[TypeScript 能保证什么，外部数据又该怎样验证？](#34.%20TypeScript%20%E8%83%BD%E4%BF%9D%E8%AF%81%E4%BB%80%E4%B9%88%EF%BC%8C%E5%A4%96%E9%83%A8%E6%95%B0%E6%8D%AE%E5%8F%88%E8%AF%A5%E6%80%8E%E6%A0%B7%E9%AA%8C%E8%AF%81%EF%BC%9F)

### 查询错误怎样交给边界（TanStack Query v5 实例）

v5 的普通 `useQuery` 把失败作为结果状态交给组件。需要在旧行旁边提示“刷新失败”时，读 `isError`、`error`、`data` 就能决定提示和重试。如果连首次数据都没拿到，且同一区域的多个组件应当一起切换到一份错误界面，逐个处理就得重复维护谁还可显示。此时把查询错误交给区域边界，查询键和缓存归属照旧，应用需协调边界与查询的重试。

可以配置 `throwOnError`、改用 `useSuspenseQuery`，或在 render 里自己抛出查询错误。`useSuspenseQuery` 没有缓存数据时会把错误交给边界。已有缓存而后台刷新失败时，默认继续显示缓存。

重试涉及两个状态。React 边界要重新挂载查询子树，查询层也要允许这次挂载重新尝试读取。把 TanStack 的 `QueryErrorResetBoundary`（或 `useQueryErrorResetBoundary`）提供的 `reset` 接到 React 边界的重置处理里。只清除 `hasError` 时，子树还可能立即读到并抛出原来的查询错误。

### Suspense fallback 不是错误 fallback

同一块摘要可以从“正在加载”变成“摘要无法显示”。用 `use(promise)` 读取时，pending 会让这块区域交给 Suspense，拒绝则抛错，把区域交给错误边界。把错误边界包在 Suspense 外面，两种结局就能覆盖同一片区域。等待时能否保留已经显示的内容，由更新方式与等待边界决定。[Suspense 在等什么，等待时显示什么](#Suspense%20%E5%9C%A8%E7%AD%89%E4%BB%80%E4%B9%88%EF%BC%8C%E7%AD%89%E5%BE%85%E6%97%B6%E6%98%BE%E7%A4%BA%E4%BB%80%E4%B9%88)

### 内存之外，状态还能存在哪？

列表恢复时，可以从父层重新得到报表行。若行距或列宽偏好只留在组件里，重载后就回到了默认值，另一个标签页也读不到它。接下来用一个“紧凑列”偏好看浏览器怎样存值，再用报表状态看标签页怎样告诉对方有了新版本。[浏览器能把状态存在哪里，标签页和窗口之间怎样互相通知？](#47.%20%E6%B5%8F%E8%A7%88%E5%99%A8%E8%83%BD%E6%8A%8A%E7%8A%B6%E6%80%81%E5%AD%98%E5%9C%A8%E5%93%AA%E9%87%8C%EF%BC%8C%E6%A0%87%E7%AD%BE%E9%A1%B5%E5%92%8C%E7%AA%97%E5%8F%A3%E4%B9%8B%E9%97%B4%E6%80%8E%E6%A0%B7%E4%BA%92%E7%9B%B8%E9%80%9A%E7%9F%A5%EF%BC%9F)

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
## 47. 浏览器能把状态存在哪里，标签页和窗口之间怎样互相通知？

同一个用户开了两个报表标签页。改“紧凑列”时，希望另一个标签页也采用这个偏好。另一种变化发生在服务器：B 重新生成报表后，A 也要更新进度。这两件事都涉及通知，写入和回读的位置却不同。偏好可以存在浏览器，报表还是要读服务端。

**案例。** 沿用主线一的报表页 `/reports/42?sort=recent#summary`。本章新增三样东西，都是教学用合成数据：

- **本地偏好** `localStorage` 条目 `reports:compact-columns` 保存字符串 `"true"` 或 `"false"`。
- **服务端状态** 同一账户下的 A、B 初始显示报表 42 的版本 9（`running`）。B 重新生成后拿到已提交的版本 11（`ready`）。A 必须从服务端查到新状态才能更新画面。版本号在本例中可以按数值比较。

### 浏览器提供了哪些存储与通信原语？

先问要保存一份值，还是给已经打开的页面送信。浏览器用 storage key (存储键) 区分作用域，同一存储键的文档才可能共用存储区。它决定去哪片存储里找值，像 `reports:compact-columns` 这样的条目名决定在这片存储里找哪一项。各份值的所有权仍由应用决定。[一份界面状态该由谁持有？](#39.%20%E4%B8%80%E4%BB%BD%E7%95%8C%E9%9D%A2%E7%8A%B6%E6%80%81%E8%AF%A5%E7%94%B1%E8%B0%81%E6%8C%81%E6%9C%89%EF%BC%9F)

| 原语 | 谁能看见 | 形态 | 主要边界 |
|---|---|---|---|
| `localStorage` | 有权限访问同一存储区的页面，通常跨标签页和重载保留 | 同步字符串键值 | 无事务、无锁、无过期；浏览器可清除或限制 |
| `sessionStorage` | 同一来源、同一顶层浏览上下文（通常是一个标签页） | 同步字符串键值 | 另一个标签页有自己的一份 |
| IndexedDB (索引数据库) | 同一存储键 | 异步请求，结构化记录 | `readwrite` 事务内的改动原子提交 |
| `HttpOnly` Cookie | 浏览器按 Cookie 规则随请求发送，脚本读不到 | 由服务端设置 | 需要服务端防 CSRF |
| `storage` 事件 | 共享同一存储区的其他文档 | 写入后的变化通知 | 写入者自己收不到；不重放历史 |
| `BroadcastChannel` | 同一存储键、同一频道名中符合接收条件的上下文 | 结构化克隆的广播消息 | 无历史，发送消息的频道对象不接收自己的消息 |
| `SharedWorker` | 满足复用条件的页面，经各自的 `MessagePort` 连接 | worker 内存中的协调者 | 内存不是持久状态；没有通用的对端关闭事件 |
| `window.postMessage()` | 指定的另一个窗口或 iframe，可以跨源 | 定向消息 | 发送方限定目标来源，接收方校验来源、窗口和数据 |
| Server-Sent Events (服务器发送事件，SSE)、Fetch 流、WebSocket | 浏览器页面与服务端 | 服务端推送或双向消息 | 补发、去重和恢复要靠应用协议 |

前四行是存储，后五行是通信。下面先讲存储，再讲通信；两部分在“[收到通知后，向权威核实](#%E6%94%B6%E5%88%B0%E9%80%9A%E7%9F%A5%E5%90%8E%EF%BC%8C%E5%90%91%E6%9D%83%E5%A8%81%E6%A0%B8%E5%AE%9E)”一节汇合。

### Web Storage：同步的字符串键值表

只在当前页面有效的选择可以留在内存。用户希望重载后仍显示“紧凑列”时，就要把偏好存下来。只在本标签页保留可用 `sessionStorage`，需要跨标签页复用时可用 `localStorage`。

Web Storage (网页存储) 指 `localStorage` 和 `sessionStorage`。两者接口相同：`getItem`、`setItem`、`removeItem`、`clear`。它们有三个共同特点，决定了适用范围：

- **同步。** 每次读写都在当前 JavaScript 执行中完成，会阻塞主线程。
- **只存字符串。** `setItem(key, true)` 存进去的是 `"true"`，存一个对象会变成 `"[object Object]"`；结构化数据要自己 `JSON.stringify`。
- **没有条目过期，也没有多键事务。** 第一个键写成功、第二个键因为配额写失败时，第一个写入仍会保留。

小型、可重建的偏好适合这里；结构化的大记录，或多个键必须一起提交的数据，改用 IndexedDB。

#### localStorage 和 sessionStorage 的作用域

`localStorage` 不按 URL 路径区分页面：同一来源下 `/reports/42` 和 `/settings` 通常读写同一个存储区。但“同源就共享”并不总成立。存储按 storage key 划分，它目前以来源为主，浏览器可能再按顶层站点分区：同一来源的页面嵌在不同网站里时，可能拿到不同的存储区，也可能被禁止访问。

`sessionStorage` 再按顶层浏览上下文隔离。同一标签页里导航到另一个来源，新来源读写自己的存储区；回到原来源或重载后，原来的值还在。另一个标签页则有自己独立的一份。关闭标签页通常结束这份会话存储；浏览器恢复已关闭的标签页时是否连同值一起恢复，取决于用户代理，所以它不能保存需要跨会话保留的数据。用带 `opener` 的方式打开同源新窗口时，新窗口一开始可能拿到一份 `sessionStorage` 副本，之后两边各改各的，这只是初始复制，不是持续共享。

规范建议每个存储端点（`localStorage`、`sessionStorage` 各算一个）配额 5 MiB；这只是建议值，浏览器策略仍可能让读取不可用或写入失败。`navigator.storage.estimate()` 返回的是整个 local storage shelf (本地存储架)的近似用量和配额，不是 `localStorage` 还剩多少空间。

#### 读写会失败

Web Storage 有两个真实的异常分支：

- 取 `window.localStorage` 或 `window.sessionStorage` 这个对象本身就可能抛 `SecurityError`，例如策略禁止访问或文档是不透明来源。
- `setItem()` 存不下新值时抛 `QuotaExceededError`，存储区保持原值。

失败时不能假定值已写入。合理的做法是在当前页面的内存里保留用户的选择，让界面照常生效，同时告诉用户“这项偏好没有保存”。

#### setItem 不是跨标签页的锁

紧凑列只需覆盖一个值。为观察并发问题，换用一个计数器：A、B 都读到 `4`，各自加一后先后写回 `5`。串行执行两次本该得到 `6`，现在丢了一次更新。下一节的 `storage` 事件要等写入才通知，来不及保护这段读、算、写。需要把三步当成一个操作时，可以用覆盖这些记录的 IndexedDB `readwrite` 事务，或让一个明确的协调者负责所有写入。

### storage 事件只说明“存储发生过变化”

B 把“紧凑列”从 `"false"` 写成 `"true"` 时，先更新存储区，再为共享该区的其他文档排入 `storage` 任务。图末左框是 B 的 `setItem()` 返回，右框是 A 在自己的事件循环中处理通知。B 要直接更新自己的界面。

![获取 localStorage、setItem 的同值与配额分支，以及成功写入时先更新存储区并在返回前排队、稍后派发给其他文档的 storage 事件](../../frontend/ui-state/resources/browser-storage-write-notification.svg)

图里还有两个不发事件的分支：新字符串与旧值相同时，`setItem()` 直接返回，既不更新也不通知；配额不够时抛异常，同样没有通知。`removeItem()` 和 `clear()` 只在真的删掉数据时才通知，`clear()` 的事件 `key` 为 `null`。事件的 `storageArea` 是接收文档自己的 `Storage` 对象，指向刚才变化的存储区；A 应拿它和自己的 `window.localStorage` 比较，A、B 并不共享同一个 JavaScript 对象。

这条通知有两个限制，决定了接收方的写法：

1. **不重放历史。** A 刚打开或刚重载时，之前发生过的写入不会再通知一次，所以 A 必须主动读一次当前值。顺序是先注册监听器、再读取，这样两步之间发生的写入也不会漏掉。
2. **`newValue` 只描述触发这次事件的那一次写入。** 同一个键之后可能又被改过，处理器重新 `getItem()` 才能拿到当前值。

> [!example] 两个标签页怎样保存并同步“紧凑列”
> 两个标签页都能访问同一个存储区。下方拆开 A 的监听和 B 的写入，方便跟踪一次更新。若两个标签页都允许修改，两边可以各装同一个监听器，并在自己的点击里立即应用选择。
>
> 标签页 A：
>
> ~~~javascript
> const compactKey = "reports:compact-columns";
>
> window.addEventListener("storage", event => {
>   try {
>     if (event.storageArea !== window.localStorage) return;
>     if (event.key !== compactKey && event.key !== null) return;
>     applyCompactColumns(window.localStorage.getItem(compactKey) === "true");
>   } catch {
>     showPreferenceStorageUnavailable();
>   }
> });
>
> try {
>   applyCompactColumns(window.localStorage.getItem(compactKey) === "true");
> } catch {
>   showPreferenceStorageUnavailable();
> }
> ~~~
>
> 标签页 B：
>
> ~~~javascript
> const compactKey = "reports:compact-columns";
>
> try {
>   applyCompactColumns(localStorage.getItem(compactKey) === "true");
> } catch {
>   showPreferenceStorageUnavailable();
> }
>
> function chooseCompactColumns(enabled) {
>   applyCompactColumns(enabled);
>   try {
>     localStorage.setItem(compactKey, String(enabled));
>     showPreferenceSaved();
>   } catch {
>     showPreferenceNotSaved();
>   }
> }
>
> chooseCompactColumns(true);
> ~~~
>
> B 把值从 `"false"` 改成 `"true"` 后，A 在后续任务里收到事件，重读得到 `"true"`，应用紧凑列。若 B 再次写 `"true"`，值没变，A 不会收到任何事件。

### 读回来的值是不可信输入

`getItem()` 只保证返回字符串或 `null`。值可能来自旧版本代码、用户手动修改、浏览器扩展，或同源下另一段脚本。TypeScript 里写 `JSON.parse(raw) as Prefs` 只改变编译期类型，运行时什么也不检查；为什么类型声明管不到运行时，见[TypeScript 保证什么，运行时还要校验什么](#34.%20TypeScript%20%E8%83%BD%E4%BF%9D%E8%AF%81%E4%BB%80%E4%B9%88%EF%BC%8C%E5%A4%96%E9%83%A8%E6%95%B0%E6%8D%AE%E5%8F%88%E8%AF%A5%E6%80%8E%E6%A0%B7%E9%AA%8C%E8%AF%81%EF%BC%9F)。

> [!example] 实例：带格式版本的偏好读写
> 偏好变多时，可以另设 `reports:prefs` 存一个 JSON 对象。`v` 表示对象采用哪一版存储格式，和服务端报表的版本各管一件事。读到无效保存值时回到默认偏好。
>
> ~~~javascript
> const prefsKey = "reports:prefs";
> const defaultPrefs = { compact: false };
>
> function readPrefs() {
>   const raw = localStorage.getItem(prefsKey); // 可能抛 SecurityError，按上一节处理
>   if (raw === null) return defaultPrefs;
>   let data;
>   try {
>     data = JSON.parse(raw);
>   } catch {
>     return defaultPrefs; // 不是 JSON：旧格式或被改坏
>   }
>   if (data === null || typeof data !== "object" ||
>       data.v !== 1 || typeof data.compact !== "boolean") {
>     return defaultPrefs;
>   }
>   return { compact: data.compact };
> }
>
> function writePrefs(prefs) {
>   localStorage.setItem(prefsKey, JSON.stringify({ v: 1, compact: prefs.compact }));
> }
> ~~~
>
> 若存储中是 `{"v":1,"compact":"yes"}`，解析后字段类型校验失败，得到默认值 `{ compact: false }`。若直接把对象交给 `setItem`，得到的字符串内容是 `[object Object]`，在 `JSON.parse` 就会失败。

### 登录会话为什么不放 Web Storage？

Web Storage 里的内容，当前页面上任何脚本都能读。页面一旦出现 cross-site scripting (跨站脚本攻击，XSS)，存在那里的 bearer token (持有者令牌) 也可能被读走。服务端设置的 `HttpOnly` Cookie 不向页面脚本开放，这是会话标识通常放在 Cookie 里的原因。代价是浏览器会按规则自动附带它，于是服务端必须防护 Cross-Site Request Forgery (跨站请求伪造，CSRF)。

浏览器是否附带 Cookie，由 host-only 或 `Domain`、`Path`、`Secure`、`SameSite` 决定（Cookie 不按端口隔离），`HttpOnly` 让脚本读不到它；会话 Cookie 该怎样设这些属性、怎样换 ID 和超时，以[服务端会话 Cookie 怎样设计](../../engineering-foundations/services/sessions-and-browser-boundaries.md#%E6%9C%8D%E5%8A%A1%E7%AB%AF%E4%BC%9A%E8%AF%9D%20Cookie%20%E6%80%8E%E6%A0%B7%E8%AE%BE%E8%AE%A1)为准，CSRF 与 SameSite 的局限见同章[Cookie 自动发送时，怎样防止伪造变更？](../../engineering-foundations/services/sessions-and-browser-boundaries.md#Cookie%20%E8%87%AA%E5%8A%A8%E5%8F%91%E9%80%81%E6%97%B6%EF%BC%8C%E6%80%8E%E6%A0%B7%E9%98%B2%E6%AD%A2%E4%BC%AA%E9%80%A0%E5%8F%98%E6%9B%B4%EF%BC%9F)。

换一个存储位置本身不完成认证或授权：每次读写仍要由服务端逐次授权，见[服务怎样逐次确认这个主体能对这份资源做这个动作？](../../engineering-foundations/services/per-request-authorization.md)。

### 收到通知后，向权威核实

A 收到 `storage` 事件时，只需要确认存储区和条目名，然后重新 `getItem()`。报表提示则带报表 ID 和可能的新版本。A 要先校验消息类型、资源和版本，再请求服务端快照，才能核实报表是否真的已经更新。若同时收到几个版本的提示，可以只记最高的目标。显示内容仍以验证通过的快照为准。

这类通知通道没有历史供新开的页面重读。初始化或恢复时，先装监听器再主动读一次；收到消息就用同一个读取入口核实。若多个读取同时在途，再用报表版本判断能否推进画面。[异步结果按身份归属](#%E5%BC%82%E6%AD%A5%E7%BB%93%E6%9E%9C%E6%8C%89%E8%BA%AB%E4%BB%BD%E5%BD%92%E5%B1%9E)

### BroadcastChannel：同一浏览器里的临时广播

若只要求重新打开时拿到新状态，各页初始化读一次快照即可。若 B 更新到 v11 时 A 还开着，A 可能一直停在 v9。轮询要定期发请求，借用 `storage` 事件则要维护一个本地键。`BroadcastChannel` 可以直接通知同一存储分区中仍活跃的页面。报表仍向服务器读取，错过的消息靠下次主动核实补上。

`new BroadcastChannel("reports")` 按频道名和存储键找到可以接收的活动上下文。几条语义决定了它只能当通知用：

- **发送用的频道对象不接收自己的消息。** 同一页面另开的匹配频道对象仍可能接收。
- **存储键可能包含顶层站点。** 同一来源的页面嵌在不同网站下时会被分区隔开，同源不保证能互通。
- **对象按 structured clone (结构化克隆) 序列化**，每个接收方得到自己的副本。
- **不保存历史。** 刚打开、已关闭或当时不符合条件的页面，收不到之前的消息。
- **发送不等待处理。** `postMessage()` 序列化消息，为每个接收方排一个 message task (消息任务) 后就返回；接收方的处理器在各自的事件循环里运行。

#### 两个版本：当前显示与待确认

若收到 v11 提示就把“当前版本”设为 11，接下来读到的 v10 会被当成回退丢弃，尽管屏幕上其实还是 v9。分别记录当前显示版和待确认版，才能先显示 v10，并继续等到 v11 或更高才收起提示。

图从两个标签页已显示 v9 开始。沿 B 的提交回执、广播、A 的 GET 这三段读，可以看到 v11 先是 B 上的已确认值，再是 A 上待核实的目标，最后才可能成为 A 正在显示的值。

![A 带着已显示的 v9 初次对账，B 提交成功后发出 v11 提示，A 按实际读到的快照决定是否追平](../../frontend/ui-state/resources/report-tab-notification-snapshot.svg)

逐步看：

1. A、B 已有首屏 v9。初始化时先装监听器，再 GET 核对当前版本，这次仍读到 v9，画面不变。
2. B 的重新生成请求成功，响应里是版本 11、状态 `ready`。B 先更新自己的画面，再广播 `{ type: "report:changed", reportId: 42, version: 11 }`。消息里只有 ID 和版本，没有报表内容。
3. A 收到提示，校验通过，11 高于当前的 9，于是把**待确认版本**提高到 11，并调用与初始化相同的快照函数。
4. 快照 GET 返回什么，决定 A 的下一步：
   - 返回有效的 v11：渲染 v11，待确认版本已达到，清除“待刷新”提示。
   - 返回有效的 v10（例如读到了一个稍旧的副本）：v10 比 v9 新，照样渲染；但待确认版本仍是 11，继续等待。
   - 网络错误、非 2xx、缺字段：保留 v9 画面，提示“v11 暂时取不到”。

A 因此要分开记两个数。`currentVersion` 是已显示版本，`pendingVersion` 是已收到提示的最高目标。获取不低于目标的有效快照后才算追平。若读取失败，下一次提示、历史缓存恢复、重载或用户手动重试都可以触发重读。普通标签页切换在本例中没有额外的读取入口。

#### 序列化失败与并发的快照请求

消息无法结构化克隆时，发送方的 `postMessage()` 同步抛 `DataCloneError`；接收方无法反序列化时会收到 `messageerror` 事件。本例收到 `messageerror` 就提示协议异常，并强制重读一次快照。

一个页面可能先后发出几个快照请求，它们的完成顺序不确定。代码用两条规则防止迟到的结果搞乱界面：

- **每个有效响应只能把版本向前推。** 晚到的 v10 不会覆盖已显示的 v11。
- **失败提示由最近一次请求决定。** `refreshRequestId` 标识该请求，失败时重新比较已显示版本与目标。只要画面仍低于 v11，即使已经从 v9 更新到 v10，最新请求失败仍会提示“v11 暂不可用”。若另一请求已成功应用 v11，迟到的失败无需替代它的画面。能达到目标的有效响应可以清除对应的等待提示。

#### 提交结果不明时不广播

B 只在服务端确认提交后才广播。按本例的合成 API 契约，收到非 2xx 表示服务端未提交，B 显示错误。请求断线或成功响应体解析失败时，B 显示“结果待确认”，并用 GET 核对报表当前状态。要核实原操作的结果或安全重放，需沿用原操作的身份。[超时之后怎样用幂等键找回原操作并查询状态](../../engineering-foundations/services/deadlines-retries-and-unknown-outcomes.md#%E8%B6%85%E6%97%B6%E4%B9%8B%E5%90%8E%EF%BC%8C%E8%B0%83%E7%94%A8%E6%96%B9%E5%A4%84%E4%BA%8E%E4%BB%80%E4%B9%88%E7%8A%B6%E6%80%81%EF%BC%9F) · [编辑表单怎样保留草稿并核对当前资源](#%E7%BB%93%E6%9E%9C%E4%B8%8D%E6%98%8E%E7%9A%84%E5%86%99%E5%85%A5)

反过来，即使 B 的广播失败，服务端已提交的 v11 依然有效，A 会在下一次对账时取回它。

> [!example]- 可选实现：广播提示触发可恢复的重读
> 片段用于已经显示版本 9 的 A 和 B，两页运行同一段代码；只有 B 在重新生成请求成功后调用 `announceCommittedSnapshot`。`renderReport`、`showRefreshUnavailable` 等界面函数由页面提供，测试时可用记录调用的替身代替。`showRefreshUnavailable(version)` 表示该版本目标尚未核实；不带参数表示初次或恢复读取失败、当前没有可确认的新目标。
>
> ~~~javascript
> const reportId = 42;
> let currentVersion = 9;
> let pendingVersion = currentVersion;
> let channel = null;
> let refreshRequestId = 0;
>
> function isReportSnapshot(value, id) {
>   return value !== null &&
>     typeof value === "object" &&
>     value.id === id &&
>     Number.isSafeInteger(value.version) &&
>     value.version >= 0 &&
>     typeof value.status === "string";
> }
>
> function receiveReportHint(message) {
>   if (!message ||
>       message.type !== "report:changed" ||
>       message.reportId !== reportId ||
>       !Number.isSafeInteger(message.version) ||
>       message.version < 0) return;
>   if (message.version <= currentVersion) return;
>
>   pendingVersion = Math.max(pendingVersion, message.version);
>   void reloadReportFromServer(reportId, pendingVersion);
> }
>
> async function reloadReportFromServer(
>   id,
>   minimumVersion = currentVersion,
>   { requireFreshRead = false } = {}
> ) {
>   const requestId = ++refreshRequestId;
>   const versionAtStart = currentVersion;
>   pendingVersion = Math.max(pendingVersion, minimumVersion);
>   try {
>     const response = await fetch("/api/reports/" + id, { cache: "no-store" });
>     if (!response.ok) throw new Error("Snapshot request failed");
>     const snapshot = await response.json();
>     if (!isReportSnapshot(snapshot, id)) throw new Error("Invalid snapshot");
>
>     const hadPendingVersion = pendingVersion > currentVersion;
>     if (snapshot.version > currentVersion) {
>       currentVersion = snapshot.version;
>       renderReport(snapshot);
>     }
>     if (currentVersion >= pendingVersion) {
>       pendingVersion = currentVersion;
>       if (hadPendingVersion || requestId === refreshRequestId) clearRefreshMessage();
>     } else if (requestId === refreshRequestId) {
>       showRefreshPending(pendingVersion);
>     }
>   } catch {
>     if (requestId !== refreshRequestId) return;
>     if (currentVersion >= pendingVersion) {
>       pendingVersion = currentVersion;
>       clearRefreshMessage();
>       if (requireFreshRead && currentVersion === versionAtStart) {
>         showRefreshUnavailable();
>       }
>     } else {
>       showRefreshUnavailable(pendingVersion);
>     }
>   }
> }
>
> function connectReportChannel() {
>   channel?.close();
>   try {
>     channel = new BroadcastChannel("reports");
>     channel.addEventListener("message", event => receiveReportHint(event.data));
>     channel.addEventListener("messageerror", () => {
>       showMessageDecodeError();
>       void reloadReportFromServer(reportId, currentVersion, { requireFreshRead: true });
>     });
>   } catch {
>     channel = null;
>     showCrossTabSyncUnavailable();
>   }
>   void reloadReportFromServer(reportId, currentVersion, { requireFreshRead: true });
> }
>
> function closeReportChannel() {
>   channel?.close();
>   channel = null;
> }
>
> function announceCommittedSnapshot(committed) {
>   if (!isReportSnapshot(committed, reportId)) {
>     showRegenerationOutcomeUnknown();
>     void reloadReportFromServer(reportId, currentVersion, { requireFreshRead: true });
>     return;
>   }
>   if (committed.version > currentVersion) {
>     currentVersion = committed.version;
>     renderReport(committed);
>   }
>   pendingVersion = Math.max(pendingVersion, currentVersion);
>   if (currentVersion >= pendingVersion) {
>     pendingVersion = currentVersion;
>     clearRefreshMessage();
>   }
>   try {
>     if (!channel) throw new Error("Channel is unavailable");
>     channel.postMessage({
>       type: "report:changed",
>       reportId,
>       version: committed.version
>     });
>   } catch {
>     showOtherTabsMayBeStale();
>   }
> }
>
> async function regenerateReport() {
>   let response;
>   try {
>     response = await fetch("/api/reports/42/regenerate", { method: "POST" });
>   } catch {
>     showRegenerationOutcomeUnknown();
>     void reloadReportFromServer(reportId, currentVersion, { requireFreshRead: true });
>     return;
>   }
>   if (!response.ok) {
>     showRegenerationError();
>     return;
>   }
>   try {
>     announceCommittedSnapshot(await response.json());
>   } catch {
>     showRegenerationOutcomeUnknown();
>     void reloadReportFromServer(reportId, currentVersion, { requireFreshRead: true });
>   }
> }
>
> connectReportChannel();
> window.addEventListener("pagehide", closeReportChannel);
> window.addEventListener("pageshow", event => {
>   if (event.persisted) connectReportChannel();
> });
> ~~~
>
> 初次连接、`pageshow.persisted` 为真时的重连和结果未知后的对账都带 `requireFreshRead`。即使没有更高的目标版本，读取失败也显示通用的不可用提示。

### 页面离开和返回时，关闭通道并重新对账

页面离开时，`pagehide` 关闭频道。浏览器从 back/forward cache (前进/后退缓存，BFCache) 恢复旧文档时，`pageshow.persisted` 为真。离开期间可能错过广播，恢复时要重新接频道，再主动 GET 核对。这个恢复入口由浏览器历史遍历触发。[浏览器后退时怎样恢复旧页面](#%E8%AE%A9%E6%8E%92%E5%BA%8F%E8%B7%9F%E9%9A%8F%E5%9C%B0%E5%9D%80%E6%A0%8F%E4%B8%8E%E5%89%8D%E8%BF%9B%E5%90%8E%E9%80%80)

`pagehide` 只是尽力而为的清理时机，不能证明页面已经退出。浏览器可能冻结或直接丢弃后台页面，丢弃时脚本没有机会运行清理代码；重新加载时会走初始化路径，同样会主动读取。具体的冻结与丢弃策略由用户代理决定。

### SharedWorker：多个页面需要一个协调者时

只广播变更时，`BroadcastChannel` 就够了。若 A、B 都需要同一个连接或同一个协调者，可以用 `SharedWorker` (共享工作线程)。下面只演示它如何登记两个页面并转发同样的报表提示，浏览器与服务器的长连接留到下一章。

浏览器按调用者的存储键、脚本 URL、名字和相关选项决定能否复用已有的 worker。每页通过自己的 `MessagePort` (消息端口) 收发。B 送来 `report:changed` 后，worker 把提示转给 A，A 沿用上一节的版本检查和快照读取。

使用时有三个要点：

- **启动时序要握手。** worker 处理 `connect` 是一个异步任务，页面拿到端口时，worker 可能还没把它加入转发集合。下面的实现让 worker 先登记端口、装监听、启动端口，再发 `worker:ready`；页面收到 ready 后才做初始对账。握手前发生的提交，页面只暂存该报表最新的一条提示，ready 后再转发。
- **没有通用的对端关闭事件。** 端口接口只定义了 `message` 和 `messageerror`。正常 `pagehide` 时页面发注销消息并关闭端口；崩溃或资源回收可能跳过这一步。必须及时清除失联端口时，可以按业务需要加心跳或租约。
- **内存不是持久状态。** worker 的端口集合和页面端口只活在各自的生命周期里。BFCache 恢复时重连；重载自然重新初始化。

换成 worker 后，`receiveReportHint` 和快照函数可照用。只替换发送方式、初始化和生命周期监听。构造失败、worker 报错或页面的端口无法解码时，示例会主动 GET。握手只有等到 ready 或收到显式错误才会触发读取，示例没有为静默的 worker 设置超时。

> [!example]- 可选实现：SharedWorker 内存中继
> worker 独立运行，所以在 worker 里也要校验报表 ID 和版本字段；生产代码还应按报表权限过滤哪些端口能收到哪些记录。页面侧复用上一节的 `isReportSnapshot`、`receiveReportHint` 与 `reloadReportFromServer`。
>
> worker（`/report-worker.js`）：
>
> ~~~javascript
> const ports = new Set();
>
> function validReportHint(data) {
>   return data !== null &&
>     typeof data === "object" &&
>     data.type === "report:changed" &&
>     data.reportId === 42 &&
>     Number.isSafeInteger(data.version) &&
>     data.version >= 0;
> }
>
> function dropPort(port) {
>   ports.delete(port);
>   port.close();
> }
>
> self.addEventListener("connect", event => {
>   const port = event.ports[0];
>   ports.add(port);
>   port.addEventListener("message", ({ data }) => {
>     if (data?.type === "report:disconnect" && data.reportId === 42) {
>       dropPort(port);
>       return;
>     }
>     if (!validReportHint(data)) return;
>     for (const peer of ports) {
>       if (peer !== port) peer.postMessage(data);
>     }
>   });
>   port.addEventListener("messageerror", () => dropPort(port));
>   port.start();
>   port.postMessage({ type: "worker:ready" });
> });
> ~~~
>
> 页面：
>
> ~~~javascript
> let reportPort = null;
> let reportWorkerReady = false;
> let queuedWorkerHint = null;
>
> function connectReportWorker() {
>   if (typeof SharedWorker === "undefined") {
>     showWorkerUnavailable();
>     void reloadReportFromServer(reportId, currentVersion, { requireFreshRead: true });
>     return;
>   }
>   let worker;
>   try {
>     worker = new SharedWorker("/report-worker.js", { name: "reports" });
>   } catch {
>     showWorkerUnavailable();
>     void reloadReportFromServer(reportId, currentVersion, { requireFreshRead: true });
>     return;
>   }
>   reportWorkerReady = false;
>   worker.onerror = () => {
>     showWorkerUnavailable();
>     void reloadReportFromServer(reportId, currentVersion, { requireFreshRead: true });
>   };
>   const port = worker.port;
>   reportPort = port;
>   port.addEventListener("message", event => {
>     if (reportPort !== port) return;
>     const message = event.data;
>     if (message?.type === "worker:ready") {
>       reportWorkerReady = true;
>       if (queuedWorkerHint) {
>         try {
>           port.postMessage(queuedWorkerHint);
>           queuedWorkerHint = null;
>         } catch {
>           showOtherTabsMayBeStale();
>         }
>       }
>       void reloadReportFromServer(reportId, currentVersion, { requireFreshRead: true });
>       return;
>     }
>     if (reportWorkerReady) receiveReportHint(message);
>   });
>   port.addEventListener("messageerror", () => {
>     showMessageDecodeError();
>     void reloadReportFromServer(reportId, currentVersion, { requireFreshRead: true });
>   });
>   port.start();
> }
>
> function disconnectReportWorker() {
>   const port = reportPort;
>   reportPort = null;
>   reportWorkerReady = false;
>   if (!port) return;
>   port.postMessage({ type: "report:disconnect", reportId: 42 });
>   port.close();
> }
>
> function announceThroughWorker(snapshot) {
>   if (!isReportSnapshot(snapshot, reportId)) return;
>   if (snapshot.version > currentVersion) {
>     currentVersion = snapshot.version;
>     renderReport(snapshot);
>   }
>   pendingVersion = Math.max(pendingVersion, currentVersion);
>   if (currentVersion >= pendingVersion) {
>     pendingVersion = currentVersion;
>     clearRefreshMessage();
>   }
>   const hint = {
>     type: "report:changed",
>     reportId,
>     version: snapshot.version
>   };
>   if (!reportPort) {
>     showOtherTabsMayBeStale();
>     return;
>   }
>   if (!reportWorkerReady) {
>     if (!queuedWorkerHint || hint.version > queuedWorkerHint.version) {
>       queuedWorkerHint = hint;
>     }
>     return;
>   }
>   try {
>     reportPort.postMessage(hint);
>   } catch {
>     showOtherTabsMayBeStale();
>   }
> }
>
> connectReportWorker();
> window.addEventListener("pagehide", disconnectReportWorker);
> window.addEventListener("pageshow", event => {
>   if (event.persisted) connectReportWorker();
> });
> ~~~
>
> B 的 POST 仍按上一节处理 HTTP 失败、断线和解析错误；收到成功响应体后先用 `isReportSnapshot` 验证，有效才交给 `announceThroughWorker`，无效则显示结果待确认并 GET 对账。

### 跨源窗口：postMessage 的三道校验与握手

前面的机制都只在同一个存储分区内有效。如果报表以 iframe 嵌在另一个来源的页面里，同源策略限制两边直接读对方的页面对象；互相合作的父页和 iframe 可以用 `window.postMessage(data, targetOrigin)` 交换有限的消息。

发送者用精确的 `targetOrigin` 限定接收方。浏览器只按协议、主机名和端口比较来源，路径会被忽略。若目标窗口已导航到别的来源，消息会被丢弃。接收者把 `event.origin` 和约定的精确来源比较，用 `event.source` 核对消息来自预期窗口，再检查消息类型和字段。可信来源也可能有 XSS，本例只允许消息触发读取指定报表，服务端仍用子页自己的会话检查访问权限。

父页的命令可能早于子页的监听器到达。下图追踪父子窗口如何用 `ready` 确认双方已就绪，再读取报表 42。

~~~mermaid
%%{init: {"sequence": {"mirrorActors": false, "actorMargin": 36}}}%%
sequenceDiagram
    participant P as 父页
    participant I as 报表 iframe
    participant S as 报表服务端
    Note over P: 先装 message 监听器
    P->>I: 设置 src 并挂载 iframe
    Note over I: 先装 message 监听器
    I->>P: ready，reportId = 42<br/>targetOrigin 设为父页来源
    Note over P: 核对来源、窗口和数据
    P->>I: refresh，reportId = 42<br/>targetOrigin 设为子页来源
    Note over I: 核对来源、窗口和数据
    I->>S: 用子页会话读取报表 42
    S-->>I: 授权通过后返回快照
~~~

> [!example] 父页与报表 iframe 握手
> `https://app.example` 与 `https://reports.example` 是合成来源，部署时换成实际允许的精确来源。父页的容器 `#report-slot` 已存在。
>
> ~~~javascript
> // 父页：https://app.example
> const childOrigin = "https://reports.example";
> const frame = document.createElement("iframe");
>
> window.addEventListener("message", event => {
>   if (event.origin !== childOrigin || event.source !== frame.contentWindow) return;
>   if (!event.data ||
>       event.data.type !== "ready" ||
>       event.data.reportId !== 42) return;
>   frame.contentWindow.postMessage(
>     { type: "refresh", reportId: 42 },
>     childOrigin
>   );
> });
>
> frame.src = childOrigin + "/embed/reports/42";
> document.querySelector("#report-slot").append(frame);
> ~~~
>
> ~~~javascript
> // 子页：https://reports.example
> const parentOrigin = "https://app.example";
>
> window.addEventListener("message", event => {
>   if (event.origin !== parentOrigin || event.source !== window.parent) return;
>   if (!event.data ||
>       event.data.type !== "refresh" ||
>       event.data.reportId !== 42) return;
>   refreshEmbeddedReport();
> });
>
> window.parent.postMessage(
>   { type: "ready", reportId: 42 },
>   parentOrigin
> );
> ~~~
>
> 响应是否更新画面由服务端快照决定。数据无法结构化克隆时，发送方会得到 `DataCloneError`。

### 更新来自服务端时，换用推送通道

标签页间的广播要有一个页面先知道变化。若服务端自己生成了报表，或另一个设备已经触发更新，正在查看的页面就要从服务端收消息。本例只需报告进度，可以用 SSE。需要自定义请求形状时可以读 Fetch 响应流，双方都要主动发消息时再看 WebSocket。[按方向、请求形状和恢复责任选通道](../../engineering-foundations/services/real-time-channels-and-resume.md#%E6%8C%89%E6%96%B9%E5%90%91%E3%80%81%E8%AF%B7%E6%B1%82%E5%BD%A2%E7%8A%B6%E5%92%8C%E6%81%A2%E5%A4%8D%E8%B4%A3%E4%BB%BB%E9%80%89%E9%80%9A%E9%81%93)

### 下一步：推送事件怎样接上快照

A 的 GET 能取得整份快照，v9 是起点、v11 是已经确认的新版本。若想看到中间的进度，下一章回到 v9，在同一份快照里加上 `event_cursor: "103"`，用它续读服务端日志。版本号仍决定画面是否更新，游标决定从哪条事件之后读。[服务端持续推送时，界面怎样合并更新并从断线恢复？](#48.%20%E6%9C%8D%E5%8A%A1%E7%AB%AF%E6%8C%81%E7%BB%AD%E6%8E%A8%E9%80%81%E6%97%B6%EF%BC%8C%E7%95%8C%E9%9D%A2%E6%80%8E%E6%A0%B7%E5%90%88%E5%B9%B6%E6%9B%B4%E6%96%B0%E5%B9%B6%E4%BB%8E%E6%96%AD%E7%BA%BF%E6%81%A2%E5%A4%8D%EF%BC%9F)

> [!info]- 来源
> - Web Storage 接口、`localStorage`/`sessionStorage` 的来源与顶层浏览上下文作用域、`opener` 初始复制、同值写入不发事件、`SecurityError`/`QuotaExceededError`、`storage` 事件任务与 `storageArea`、读—改—写不加锁（“Web Storage：同步的字符串键值表”“storage 事件只说明‘存储发生过变化’”）：[WHATWG HTML Standard，Web Storage §§12.1–12.2.4](https://html.spec.whatwg.org/multipage/webstorage.html)，Living Standard 更新于 2026-11-11；2026-11-12 核对。
> - 两种 Web Storage 端点各自建议 5 MiB；存储键当前按来源定义、第三方存储分区模型仍在演进；`navigator.storage.estimate()` 返回 local storage shelf 的近似用量与配额（“localStorage 和 sessionStorage 的作用域”）：[WHATWG Storage Standard §§4.1–4.2、6、8](https://storage.spec.whatwg.org/)，Living Standard 更新于 2026-10-19；2026-11-12 核对。
> - 用户代理可限制第三方文档访问 `localStorage`；Chrome 115+ 按顶层站点分区第三方存储，WebKit 按第一方网站分区第三方 `localStorage` 与 IndexedDB（同上节）：[WHATWG HTML Standard §12.3.1](https://html.spec.whatwg.org/multipage/webstorage.html#user-tracking)、[Chrome Storage Partitioning](https://privacysandbox.google.com/cookies/storage-partitioning)、[WebKit Tracking Prevention](https://webkit.org/tracking-prevention/#partitioned-third-party-storage)，2026-11-12 核对。
> - IndexedDB `readwrite` 事务的作用域、原子提交与失败回滚（“setItem 不是跨标签页的锁”）：[Indexed Database API 3.0 §2.7.1](https://www.w3.org/TR/2026/WD-IndexedDB-3-20261030/)，W3C Working Draft 2026-10-30；2026-11-12 核对。
> - Cookie 的 host-only/`Domain`、`Path`、`Secure`、`HttpOnly` 与发送规则，§8.5 说明 Cookie 不按端口隔离（“登录会话为什么不放 Web Storage？”）：[RFC 6265 §§4.1.2.3–4.1.2.6、5.1.3–5.1.4、5.3–5.4、8.5](https://www.rfc-editor.org/rfc/rfc6265.html)，2011-04。
> - `BroadcastChannel` 的接收条件及排除发信对象（“BroadcastChannel”）：[WHATWG HTML Standard — postMessage broadcasting steps](https://html.spec.whatwg.org/multipage/web-messaging.html#dom-broadcastchannel-postmessage)。跨窗口消息的来源校验、消息任务、序列化错误及 `MessagePort` 事件（“跨源窗口”“SharedWorker”）：[WHATWG HTML Standard，Web Messaging §§9.3、9.4.4、9.5](https://html.spec.whatwg.org/multipage/web-messaging.html)。
> - 结构化克隆副本与 `DataCloneError`（“序列化失败与并发的快照请求”）：[WHATWG HTML Standard，Structured data §2.7](https://html.spec.whatwg.org/multipage/structured-data.html)，2026-11-12 核对。
> - SharedWorker 连接、复用条件与 worker 生命周期（“SharedWorker”）：[WHATWG HTML Standard，Web Workers §§10.1.3.3、10.2.3、10.2.6.4](https://html.spec.whatwg.org/multipage/workers.html)，Living Standard 更新于 2026-11-12；2026-11-12 核对。
> - `pageshow`/`pagehide` 的 `persisted` 与历史缓存复用（“页面离开和返回时”）：[WHATWG HTML Standard §7.2.7.6](https://html.spec.whatwg.org/multipage/nav-history-apis.html#the-pagetransitionevent-interface)，2026-11-12 核对；后台页面可能被冻结或丢弃、丢弃时不运行脚本：[Chrome Page Lifecycle API](https://developer.chrome.com/docs/web-platform/page-lifecycle-api)，最后更新 2026-10-16；2026-11-12 核对。
> - Fetch 响应体流与 `websocket` 请求模式（“更新来自服务端时”）：[WHATWG Fetch Standard §§2.2.5、5.3、5.6](https://fetch.spec.whatwg.org/)，Living Standard 更新于 2026-10-19；SSE 重连与 `Last-Event-ID`：[WHATWG HTML Standard §§9.2.2–9.2.5](https://html.spec.whatwg.org/multipage/server-sent-events.html)；WebSocket 握手与 Fetch 集成：[WHATWG WebSockets Standard §§2.1–2.2](https://websockets.spec.whatwg.org/)；浏览器来源检查与非浏览器客户端可伪造 `Origin`：[RFC 6455 §§4.2.1、10.1–10.2](https://www.rfc-editor.org/rfc/rfc6455.html)。均于 2026-11-12 核对。服务端保留历史并按 ID 重放是应用协议的条件。
## 48. 服务端持续推送时，界面怎样合并更新并从断线恢复？

上一章的标签页只广播“报表 42 可能已经是 v11”，收到提示还要向服务端核实。这一章订阅服务端自己的事件，校验通过的事件就可以更新画面。首次快照给出完整状态，随附的 cursor (游标) 告诉页面从日志哪里接着读。本章跟踪一次正常续读和一次续读失败，看看界面怎样保留已有进度、何时需要重读快照。

**案例。** 报表 42 还在生成。只需要最终结果、且容忍几秒延迟时，定时 GET 最新快照就够了。假设每 5 秒发一次请求，状态刚好在一次读取后变化，光是等到下次发起 GET 就可能要近 5 秒。没有变化时也照常请求。这里需要持续显示进度，所以保留首次 GET，再用 Server-Sent Events (服务器发送事件，SSE) 让服务端沿一条连接推送变化。连接会断，服务器要提供续读，页面也要决定何时回到快照。

从上一章的 v9 重新出发，这次多了生成进度和日志位置。ID、响应和进度都是合成数据。章末换成一个摘要作业，观察应用怎样从 Fetch 的响应流组装记录。

### 三种编号各回答什么问题？

页面处理一条更新前，要知道它属于哪份报表，是否比当前画面新。断线恢复又要知道接下来从哪里取。三列分别给这三个问题找值。

| 编号 | 本例取值 | 回答的问题 | 由谁推进 |
|---|---|---|---|
| 资源 ID | 快照的 `id=42`、事件里的 `report_id=42` | 这是哪张报表？ | 不变 |
| 版本 | `version=9`，之后 10、11 | 页面手上是报表的哪一版？只增不减 | 服务端每次改报表时 |
| 游标 | 快照的 `event_cursor="103"`，SSE 事件的 `lastEventId` 为 `"104"`、`"105"` | 从事件日志的哪里接着读？ | 服务端追加日志时分配位置，客户端从已知的位置续读 |

版本描述状态修订，游标描述日志位置。两者各自递增，本例里数字恰好接近，并没有换算关系。上一章 B 广播的“版本 11”属于版本这一列，不能拿来当续读位置。事件号 104 也与主线一报表行 `r-104` 无关。

### 页面怎样用快照建立初始画面？

页面收到报表 42 的 v9 快照后，显示 `running` 和 0% 的进度，并用同一快照里的 `event_cursor="103"` 订阅后续事件。[快照和订阅怎样衔接在同一日志位置](../../engineering-foundations/services/real-time-channels-and-resume.md#%E5%BF%AB%E7%85%A7%E5%92%8C%E8%AE%A2%E9%98%85%E6%80%8E%E6%A0%B7%E8%A1%94%E6%8E%A5%E5%9C%A8%E5%90%8C%E4%B8%80%E6%97%A5%E5%BF%97%E4%BD%8D%E7%BD%AE)

页面请求快照时用 `fetch(url, { cache: "no-store" })`，服务端也以 `Cache-Control: no-store` 返回，避免 HTTP 缓存交回带陈旧游标的快照。

### 连接状态和报表状态分开显示

连接掉线时，报表可能仍在生成。页面分别维护报表最后一次确认的状态和当前连接情况：

- **报表状态**只来自服务端快照或已校验的事件：`running`、`ready`、`failed`、`canceled`。
- **连接状态**来自浏览器 SSE 接收器的 `EventSource.readyState` 和页面自己的恢复动作。`CONNECTING` 表示尚未连上或正在重连，`OPEN` 表示连接已开，`CLOSED` 表示连接关闭且浏览器已停止重连。

网络断开时，页面还有最后一份有效快照，可以标出“可能过时”，但不能把报表改成 `failed`。两种状态组合起来，页面这样显示：

| 报表状态 | 连接状态 | 页面显示 |
|---|---|---|
| `running` | `OPEN` | “已连接”和最近已校验的进度；`OPEN` 不说明回放已经追平 |
| `running` | `CONNECTING` | 首次显示“正在连接”；断线后显示“正在重连，已有进度可能过时” |
| `ready` | `OPEN`，或页面主动关闭后的 `CLOSED` | 服务端终态；本例随后关闭订阅 |
| `failed` 或 `canceled` | 任意 | 显示服务端报告的终态 |
| `running` | 意外 `CLOSED` | 浏览器不再自动重连；应用按有限策略重取快照，或提示恢复失败 |
| `running` | 旧连接已关闭、快照 GET 进行中 | 保留最后有效进度，连接显示关闭，另显示“正在恢复快照” |

收到 `EventSource` 的 `error` 事件后，页面用 `readyState` 选择上表的提示和恢复动作。[EventSource 能做什么、做不了什么](../../engineering-foundations/services/real-time-channels-and-resume.md#EventSource%20%E8%83%BD%E5%81%9A%E4%BB%80%E4%B9%88%E3%80%81%E5%81%9A%E4%B8%8D%E4%BA%86%E4%BB%80%E4%B9%88)

### 界面怎样接住事件 104 和 105？

页面监听 `report.updated`，解析 `event.data`，校验 `report_id` 是否为 42、`version` 是否为有效整数、状态是否在允许的集合里、进度是否在 0% 到 100% 之间。通过校验后才比较版本。[TypeScript 能保证什么，外部数据又该怎样验证？](#34.%20TypeScript%20%E8%83%BD%E4%BF%9D%E8%AF%81%E4%BB%80%E4%B9%88%EF%BC%8C%E5%A4%96%E9%83%A8%E6%95%B0%E6%8D%AE%E5%8F%88%E8%AF%A5%E6%80%8E%E6%A0%B7%E9%AA%8C%E8%AF%81%EF%BC%9F)

1. 收到事件 104 时，v10 比手上的 v9 新，页面应用完整视图，显示 `running` 和 80%。
2. 连接断开后，页面继续显示 v10，并提示“正在重连，已有进度可能过时”。浏览器在原 `EventSource` 上用 `Last-Event-ID` 续读，本例从 104 之后接上。[EventSource 怎样自动续读](../../engineering-foundations/services/real-time-channels-and-resume.md#EventSource%20%E8%83%BD%E5%81%9A%E4%BB%80%E4%B9%88%E3%80%81%E5%81%9A%E4%B8%8D%E4%BA%86%E4%BB%80%E4%B9%88)
3. 重连收到事件 105 后，同样校验并应用 v11。页面显示 `ready` 和 100%，然后关闭订阅。

#### Last-Event-ID 只是解析位置，不是确认

报表页只需显示最新状态，漏渲染的更新可由后续完整视图或新快照补齐。若每条事件都要落实副作用，则从持久的应用层 acknowledgment (确认，ACK) 位置续读，并按事件 ID 去重。[怎样保存确认并避免重放时重复执行副作用](../../engineering-foundations/services/real-time-channels-and-resume.md#Last-Event-ID%20%E5%8F%AA%E6%98%AF%E8%A7%A3%E6%9E%90%E4%BD%8D%E7%BD%AE%EF%BC%8C%E4%B8%8D%E6%98%AF%E4%B8%9A%E5%8A%A1%E7%A1%AE%E8%AE%A4)

### 合并更新：完整视图按版本覆盖，patch 必须连续

页面按 `version` 合并报表视图，不按 SSE `id`。规则取决于事件携带什么：

- **完整视图**（本例）：每条 `report.updated` 都带页面需要的全部字段。收到更高版本就整体替换；版本相同或更低的是重复或乱序，直接忽略，画面不回退。
- **依赖前一版本的 patch (补丁)**。以每版一条补丁的协议为例，先忽略版本相同或更低的事件，再检查下一版是否恰好是 `report.version + 1`。手上是 v10 时，可以合并以 v10 为基线的 v11 补丁。v12 的补丁需要 v11，遇到这种缺口就补读或按协议重取快照。

### 续读接不上时：reset 事件与有界恢复

#### 页面怎样接住 reset 事件

收到 `reset` 后，页面关闭旧连接，另发一次 GET 取得新快照和它附带的游标。若新快照已经是 v11、`ready`，页面显示终态并停止。若仍在 `running`，就用新的游标订阅。`reset` 是本例给游标过期约定的事件。[游标过期：重置状态，还是标记缺口去对账](../../engineering-foundations/services/real-time-channels-and-resume.md#%E6%B8%B8%E6%A0%87%E8%BF%87%E6%9C%9F%EF%BC%9A%E9%87%8D%E7%BD%AE%E7%8A%B6%E6%80%81%EF%BC%8C%E8%BF%98%E6%98%AF%E6%A0%87%E8%AE%B0%E7%BC%BA%E5%8F%A3%E5%8E%BB%E5%AF%B9%E8%B4%A6)

#### 三类信号通向不同分支

![浏览器重连、应用检测到坏数据以及意外 CLOSED 分别通向正确的恢复分支](../../frontend/ui-state/resources/streaming-ux-recovery.svg)

图里三列对应三类信号：

1. **`error` 且仍是 `CONNECTING`：** 浏览器在续连原对象。页面保留最后有效画面，显示“正在重连”，不新建对象，也不消耗恢复预算。
2. **内容接不上：** 收到 `reset`、坏 JSON、无效字段，或 patch 出现版本缺口。页面关闭旧流，进入应用恢复。
3. **`error` 且已是 `CLOSED`：** 例如服务端返回了 204，浏览器不再重连。页面同样进入应用恢复。

例如 v10 的流收到 reset，页面花掉一次自动恢复预算去 GET。如果快照仍是 v10、有效且给出新游标，可以重新订阅。新连接若马上再收到坏事件就显示“恢复不可用”，等待用户重试。要等到应用一条更新的有效事件后，自动预算才回到可用。GET 失败、快照无效或版本比 v10 还旧时，保留 v10 并显示恢复不可用。恢复提示随该次 GET 结束，接下来的连接用自己的状态提示。

> [!example]- 代码：从首次快照到有界恢复的 EventSource 接收器
> 先读 `readSnapshot()` 将扁平 JSON 拆成报表和游标，再看 `subscribe()` 怎样只接纳当前连接的有效事件，最后看恢复预算。事件携带完整视图，`progress` 是 0 至 100 的百分比。若改为 patch，需要额外检查版本连续，把变更字段合入已有视图，再验证结果并提交。
>
> ~~~javascript
> const statuses = new Set(["running", "ready", "failed", "canceled"]);
> const terminal = new Set(["ready", "failed", "canceled"]);
> let report;
> let source;
> let connectionState = "closed";
> let recoveryBusy = false;
> let recoveryAttempts = 0;
> let recoveryUnavailable = false;
>
> function setConnectionState(next) {
>   if (connectionState === next) return;
>   connectionState = next;
>   showConnectionState(next);
> }
>
> function validView(value, expectedId = 42) {
>   return value && value.id === expectedId &&
>     Number.isSafeInteger(value.version) && value.version >= 0 &&
>     statuses.has(value.status) && Number.isFinite(value.progress) &&
>     value.progress >= 0 && value.progress <= 100;
> }
>
> async function readSnapshot() {
>   const response = await fetch("/api/reports/42", { cache: "no-store" });
>   if (!response.ok) throw new Error("Snapshot HTTP " + response.status);
>   const body = await response.json();
>   if (!validView(body) || typeof body.event_cursor !== "string") {
>     throw new Error("Invalid snapshot or cursor");
>   }
>   return { report: body, event_cursor: body.event_cursor }; // 扁平响应来自同一一致性点
> }
>
> function closeCurrent(current) {
>   if (source !== current) return;
>   source = undefined;
>   current.close();
>   setConnectionState("closed");
> }
>
> function applyView(next) {
>   if (!validView(next) || (report && next.id !== report.id) ||
>       (report && next.version < report.version)) {
>     throw new Error("Invalid or older report view");
>   }
>   report = { id: next.id, version: next.version, status: next.status, progress: next.progress };
>   renderReport(report);
> }
>
> function subscribe(eventCursor) {
>   setConnectionState("connecting");
>   const current = new EventSource(
>     "/api/reports/42/events?after=" + encodeURIComponent(eventCursor),
>   );
>   source = current;
>   current.addEventListener("open", () => {
>     if (source === current) setConnectionState("connected");
>   });
>   current.addEventListener("report.updated", event => {
>     if (source !== current) return; // 忽略旧 EventSource 留下的任务
>     let update;
>     try {
>       update = JSON.parse(event.data);
>     } catch {
>       recoverFrom(current, "invalid JSON");
>       return;
>     }
>     if (!update || update.report_id !== report.id ||
>         !Number.isSafeInteger(update.version) || update.version < 0 || !statuses.has(update.status) ||
>         !Number.isFinite(update.progress) || update.progress < 0 || update.progress > 100) {
>       recoverFrom(current, "invalid event fields");
>       return;
>     }
>     if (update.version <= report.version) return; // 旧版本或重复视图不回退状态
>     try {
>       applyView({ id: report.id, version: update.version, status: update.status, progress: update.progress });
>     } catch {
>       recoverFrom(current, "invalid or older view");
>       return;
>     }
>     recoveryAttempts = 0; // 只在确实应用了较新、有效视图后重置预算
>     recoveryUnavailable = false;
>     if (terminal.has(report.status)) closeCurrent(current);
>   });
>   current.addEventListener("reset", () => recoverFrom(current, "server reset"));
>   current.addEventListener("error", () => {
>     if (source !== current || terminal.has(report.status)) return;
>     if (current.readyState === EventSource.CONNECTING) {
>       setConnectionState("reconnecting");
>     } else if (current.readyState === EventSource.CLOSED) {
>       recoverFrom(current, "event source closed");
>     }
>   });
> }
>
> function recoverFrom(current, reason) {
>   if (source !== current || recoveryBusy || terminal.has(report.status)) return;
>   closeCurrent(current);
>   void refreshSnapshotAndResume(reason);
> }
>
> async function refreshSnapshotAndResume(reason) {
>   if (recoveryBusy) return;
>   if (recoveryAttempts >= 1) {
>     recoveryUnavailable = true;
>     setConnectionState("closed");
>     showRefreshUnavailable(reason);
>     return;
>   }
>   recoveryAttempts += 1;
>   recoveryBusy = true;
>   showRefreshProgress(reason); // 通过预算检查后、真正发出快照 GET 前才显示
>   let nextCursor;
>   try {
>     const body = await readSnapshot();
>     if (report && body.report.version < report.version) {
>       throw new Error("Snapshot is older than the displayed view");
>     }
>     applyView(body.report);
>     recoveryUnavailable = false;
>     if (terminal.has(report.status)) {
>       setConnectionState("closed");
>     } else {
>       nextCursor = body.event_cursor;
>     }
>   } catch {
>     recoveryUnavailable = true;
>     setConnectionState("closed");
>     showRefreshUnavailable(reason); // 保留最后一份有效 report
>   } finally {
>     recoveryBusy = false;
>     clearRefreshProgress(); // GET 已成功或失败；恢复后的新流有自己的连接状态
>   }
>   if (nextCursor !== undefined) subscribe(nextCursor);
> }
>
> async function start() {
>   try {
>     const body = await readSnapshot();
>     applyView(body.report);
>     if (!terminal.has(report.status)) subscribe(body.event_cursor);
>   } catch {
>     showInitialUnavailable();
>   }
> }
>
> function retryAfterUserAction() {
>   if (!recoveryUnavailable || source || recoveryBusy || !report || terminal.has(report.status)) return;
>   recoveryUnavailable = false;
>   recoveryAttempts = 0;
>   void refreshSnapshotAndResume("user retry");
> }
>
> void start();
> ~~~
>
> `renderReport`、`showConnectionState` 和几个提示函数由应用提供。恢复提示共用一个区域：`showRefreshProgress` 用进度替换不可用提示，`showRefreshUnavailable` 用错误替换进度，`clearRefreshProgress` 只清除仍在显示的进度、不擦掉错误。所以手动重试成功会清掉旧错误，失败则显示新的不可用提示。`retryAfterUserAction()` 只在“恢复不可用”时生效，并要求没有活动流、没有进行中的恢复、报表未到终态，因此重复点击不会另建一个无人跟踪的 `EventSource`。每个监听器先检查 `source === current`，旧对象关闭后残留的任务不会改动新状态，这是[异步结果按身份归属](#42.%20%E6%9C%8D%E5%8A%A1%E7%AB%AF%E6%95%B0%E6%8D%AE%E6%80%8E%E6%A0%B7%E7%BC%93%E5%AD%98%E3%80%81%E5%88%B7%E6%96%B0%E5%92%8C%E4%B9%90%E8%A7%82%E6%9B%B4%E6%96%B0%EF%BC%8C%E8%BF%9F%E5%88%B0%E7%9A%84%E5%93%8D%E5%BA%94%E5%8F%88%E5%BD%92%E8%B0%81%EF%BC%9F)在连接对象上的一个实例。

### Fetch 流和 SSE 有什么不同？

报表流的组帧和自动重连由 `EventSource` 完成。下面的摘要作业用 Fetch 读取每行一条 JSON 的响应，由应用识别行尾与终帧，并按作业 ID 和序号续读。[怎样按请求形状和恢复责任选通道](../../engineering-foundations/services/real-time-channels-and-resume.md#%E6%8C%89%E6%96%B9%E5%90%91%E3%80%81%E8%AF%B7%E6%B1%82%E5%BD%A2%E7%8A%B6%E5%92%8C%E6%81%A2%E5%A4%8D%E8%B4%A3%E4%BB%BB%E9%80%89%E9%80%9A%E9%81%93)

### 自己读字节流：NDJSON 解析器的边界

只显示作业最终结果，可以等整个 JSON 响应完成，再调用 `response.json()`。生成过程很长时，屏幕在响应结束前一直没有新文本。改成每行一条独立 JSON 记录，页面可以先应用已完成的行，仍按应用的作业和事件身份识别结果。代价是要按字节流解码、找出行边界，并处理提前断开和半条记录。

换成一个合成的摘要作业，观察应用如何读取 newline-delimited JSON (按行分隔的 JSON，NDJSON)。先用幂等键提交，拿到作业 ID `run-7`，再对这个 ID 打开响应流。这个流里的 `seq` 是该作业的日志序号，`delta` 给现有文本追加一段，`complete` 表示本次流完成。作业本身的状态以状态查询接口为准。

```text
POST /api/runs
Idempotency-Key: submit-7f2a
{"prompt":"Summarize the public release notes"}

202 Accepted
{"runId":"run-7","status":"queued"}

GET /api/runs/run-7/events?after=0

200 OK
Content-Type: application/x-ndjson

{"type":"delta","seq":1,"text":"The release adds "}
{"type":"delta","seq":2,"text":"a search filter."}
{"type":"complete","seq":3,"runId":"run-7"}
```

若应用第 1 条后断开，页面保留 `"The release adds "`（含末尾空格，共 17 个 UTF-16 编码单元）和序号 `1`。用同一 `runId` 请求 `after=1` 后，重放的第 1 条不再追加，第 2 条追加 `"a search filter."`（16 个编码单元），合成 33 个编码单元的完整句子。若第 2 条缺了而先读到第 3 条，先处理续读缺口，文本和序号仍停在第 1 条。

#### 从字节到记录要过三道关

图和下方测试用同一协议的两条记录演示组帧。第 1 条追加“你好”，第 2 条宣告完成。`reader.read()` 可以在任意字节处切开，页面要依次完成解码、组帧和应用。

1. **字节 → 字符。** 增量 `TextDecoder` 保留跨块的解码状态，本例设置 `fatal: true`，遇到无效 UTF-8 就终止读取。[字节块怎样解码成连续的 UTF-8 文本？](../../engineering-foundations/services/real-time-channels-and-resume.md#%E5%AD%97%E8%8A%82%E5%9D%97%E6%80%8E%E6%A0%B7%E8%A7%A3%E7%A0%81%E6%88%90%E8%BF%9E%E7%BB%AD%E7%9A%84%20UTF-8%20%E6%96%87%E6%9C%AC%EF%BC%9F)
2. **字符 → 完整行。** 解出“好”时，缓冲里仍可能只有半截 JSON。等 `\n` 到达才切出完整行。它前面的 `\r` 若落在上一次读取里，两者仍组成 CRLF 行尾。
3. **行 → 已应用事件。** 解析 JSON 并校验字段和序号，忽略重复帧，拒绝缺号的帧。第 1 条应用成功后，游标从 0 推进到 1。

![NDJSON 文本等到行尾才能组成完整记录，应用成功后推进游标](../../frontend/ui-state/resources/streaming-ux-framing.svg)

若应用第 1 条后就断流，页面保留“你好”并报告本次读取失败，作业状态仍需向服务端查询。

#### 解析器还要守住的边界

- **结束要有终帧。** `complete` 终止本地读取并标为完成，`error` 终止并记录协议错误码。流结束（EOF）时如果两者都没收到，保留已显示的部分并标记本次读取失败。
- **限制的是解码后的文字。** 本例按 JavaScript 字符串的 `.length` 计算 UTF-16 编码单元。每行 JSON（去掉行尾）最多 `8 × 1,024 = 8,192`，累计展示文本最多 `64 × 1,024 = 65,536`。
- **媒体类型精确匹配。** 只接受 `application/x-ndjson`（可带参数），`application/x-ndjsonx` 这类后缀变体在接受任何帧之前就被拒绝。
- **终帧要处于已读内容的末尾。** 解析器先检查同次读取内是否还有残余，再结束解码，令 `TextDecoder` 为未完成的 UTF-8 字节报错。通过检查后就取消 reader，未来的网络块留给服务端遵守终帧后关流的约定。
- **回调返回才推进游标。** `onText` 成功返回，表示整帧文本已经应用，此后才推进 `sequence` 和输出长度。回调若先应用一部分再失败，就无法确定安全的续读点。解析器不能强行打断一个任意的 Promise，所以回调必须有界，并自己响应传入的取消信号。

> [!example]- 代码：NDJSON 作业解析器
> 运行环境是 Node 的 Web Streams 与 `Response` API，这是合成协议模型，不是浏览器端到端测试。续读时把 `afterSequence` 和 `currentOutputChars` 传入，即可从已应用的位置接上。
>
> ~~~javascript
> const MAX_FRAME_CHARS = 8 * 1024;
> const MAX_OUTPUT_CHARS = 64 * 1024;
> const DECODE_SLICE_BYTES = 4 * 1024;
>
> function readWithSignal(reader, signal) {
>   if (!signal) return reader.read();
>   const abortReason = () => signal.reason ?? new DOMException("Aborted", "AbortError");
>   if (signal.aborted) return Promise.reject(abortReason());
>
>   return new Promise((resolve, reject) => {
>     const onAbort = () => reject(abortReason());
>     signal.addEventListener("abort", onAbort, { once: true });
>     reader.read().then(resolve, reject).finally(() => {
>       signal.removeEventListener("abort", onAbort);
>     });
>   });
> }
>
> async function consumeRun(response, {
>   runId,
>   signal,
>   afterSequence = 0,
>   currentOutputChars = 0,
>   onState = () => {},
>   onText = async () => {},
> } = {}) {
>   let state = "idle";
>   let sequence = afterSequence;
>   let outputChars = currentOutputChars;
>   let carry = "";
>   let terminal = false;
>   let errorCode;
>   let detail;
>   let reader;
>   const decoder = new TextDecoder("utf-8", { fatal: true });
>
>   const transition = next => {
>     const allowed = {
>       idle: ["connecting", "canceled"],
>       connecting: ["streaming", "completed", "failed", "canceled"],
>       streaming: ["connecting", "completed", "failed", "canceled"],
>     };
>     if (state === next) return;
>     if (!allowed[state]?.includes(next)) {
>       throw new Error("Invalid view-state transition: " + state + " -> " + next);
>     }
>     state = next;
>     onState(state);
>   };
>
>   const result = () => ({ state, sequence, outputChars, errorCode, detail });
>
>   async function acceptLine(line, hasBufferedDataAfterFrame = false) {
>     signal?.throwIfAborted();
>     if (terminal) throw new Error("Frame received after a terminal frame");
>     if (!line) throw new Error("Empty frame");
>     if (line.length > MAX_FRAME_CHARS) throw new Error("Frame exceeds the size limit");
>
>     let event;
>     try {
>       event = JSON.parse(line);
>     } catch {
>       throw new Error("Malformed JSON frame");
>     }
>
>     if (!event || Array.isArray(event) || typeof event !== "object") {
>       throw new Error("Frame must be a JSON object");
>     }
>     if (!Number.isSafeInteger(event.seq) || event.seq < 1) {
>       throw new Error("Frame has an invalid sequence number");
>     }
>     if (event.seq <= sequence) return; // replayed event already applied
>     if (event.seq !== sequence + 1) throw new Error("Event sequence gap");
>     if (typeof event.type !== "string") throw new Error("Frame has no event type");
>
>     if (event.type === "delta") {
>       if (typeof event.text !== "string") throw new Error("Delta text must be a string");
>       if (outputChars + event.text.length > MAX_OUTPUT_CHARS) {
>         throw new Error("Output exceeds the display limit");
>       }
>       if (state === "connecting") transition("streaming");
>       await onText(event.text, signal);
>       // onText 成功返回表示这一整帧已经应用；这才是可续读的位置。
>       sequence = event.seq;
>       outputChars += event.text.length;
>       signal?.throwIfAborted();
>       return;
>     }
>
>     if (event.type === "complete") {
>       if (event.runId !== runId) throw new Error("Terminal frame has the wrong runId");
>       if (hasBufferedDataAfterFrame) throw new Error("Frame buffered after terminal frame");
>       decoder.decode(); // flush fatal UTF-8 state so an incomplete byte in this read cannot hide after the terminal line
>       sequence = event.seq;
>       terminal = true;
>       transition("completed");
>       return;
>     }
>
>     if (event.type === "error") {
>       if (typeof event.code !== "string" || !event.code) {
>         throw new Error("Error frame has no error code");
>       }
>       if (hasBufferedDataAfterFrame) throw new Error("Frame buffered after terminal frame");
>       decoder.decode(); // 检查当前已读字节中的未完成 UTF-8 序列；后续网络块仍由终态协议结束
>       sequence = event.seq;
>       errorCode = event.code;
>       terminal = true;
>       transition("failed");
>       return;
>     }
>
>     throw new Error("Unknown event type");
>   }
>
>   async function feedText(text, moreBytesInRead = false) {
>     carry += text;
>     let newline;
>     while ((newline = carry.indexOf("\n")) !== -1) {
>       let line = carry.slice(0, newline);
>       carry = carry.slice(newline + 1);
>       if (line.endsWith("\r")) line = line.slice(0, -1);
>       const hasBufferedDataAfterFrame = carry.length > 0 || moreBytesInRead;
>       await acceptLine(line, hasBufferedDataAfterFrame);
>       if (terminal) return;
>     }
>     // A trailing CR may be the first half of a CRLF split across reads; measure it after the next byte decides the delimiter.
>     const pendingLineChars = carry.length - Number(carry.endsWith("\r"));
>     if (pendingLineChars > MAX_FRAME_CHARS) throw new Error("Frame exceeds the size limit");
>   }
>
>   transition("connecting");
>   try {
>     if (!response.body) throw new Error("Response has no body");
>     reader = response.body.getReader();
>     if (!response.ok) throw new Error("HTTP " + response.status);
>     const contentType = response.headers.get("content-type");
>     const mediaType = contentType?.split(";", 1)[0].trim().toLowerCase();
>     if (mediaType !== "application/x-ndjson") {
>       throw new Error("Unexpected response content type");
>     }
>
>     while (true) {
>       const { done, value } = await readWithSignal(reader, signal);
>       if (done) {
>         await feedText(decoder.decode());
>         if (terminal) return result();
>         if (carry.length) throw new Error("EOF inside an unterminated frame");
>         throw new Error("EOF before a terminal frame");
>       }
>
>       for (let offset = 0; offset < value.byteLength; offset += DECODE_SLICE_BYTES) {
>         const end = Math.min(offset + DECODE_SLICE_BYTES, value.byteLength);
>         const part = value.subarray(offset, end);
>         await feedText(decoder.decode(part, { stream: true }), end < value.byteLength);
>         if (terminal) return result();
>       }
>     }
>   } catch (error) {
>     detail = error instanceof Error ? error.message : String(error);
>     if (signal?.aborted && signal.reason?.name === "TimeoutError") {
>       transition("failed");
>     } else if (signal?.aborted) {
>       transition("canceled");
>     } else {
>       transition("failed");
>     }
>     return result();
>   } finally {
>     if (reader) {
>       try {
>         await reader.cancel();
>       } catch {
>         // Preserve the parse, read, timeout, or abort result.
>       }
>       reader.releaseLock();
>     }
>   }
> }
> ~~~

> [!example]- 测试：16 组分块与失败场景
> 把这段接在上面的解析器后面，存成一个 `.mjs` 文件运行。2026-11-26 在 Node 26.13.1 上重跑，16 组全部通过（原稿 2026-11-16 在 Node 22 上同样通过）。覆盖：UTF-8 与帧跨块、合并帧、服务端错误帧、坏 JSON、提前 EOF、突然断线、超时、本地中止、回调与中止竞争、终帧后的缓冲帧、重放与跳号、最大帧长加跨块 CRLF、媒体类型精确匹配、流未关闭时收到终帧，以及终帧后未完成的 UTF-8 字节。
>
> ~~~javascript
> import assert from "node:assert/strict";
>
> const encoder = new TextEncoder();
> const asBytes = text => encoder.encode(text);
>
> function responseFrom(chunks, {
>   open = false,
>   status = 200,
>   contentType = "application/x-ndjson; charset=utf-8",
> } = {}) {
>   const body = new ReadableStream({
>     start(controller) {
>       for (const chunk of chunks) controller.enqueue(chunk);
>       if (!open) controller.close();
>     },
>   });
>   return new Response(body, {
>     status,
>     headers: { "content-type": contentType },
>   });
> }
>
> function responseDisconnectAfter(chunk) {
>   let sent = false;
>   const body = new ReadableStream({
>     pull(controller) {
>       if (!sent) {
>         sent = true;
>         controller.enqueue(chunk);
>       } else {
>         controller.error(new Error("Connection dropped"));
>       }
>     },
>   }, { highWaterMark: 0 });
>   return new Response(body, {
>     headers: { "content-type": "application/x-ndjson; charset=utf-8" },
>   });
> }
>
> async function check(name, response, expectedState, expectedText = "", options = {}) {
>   const states = [];
>   let text = "";
>   const result = await consumeRun(response, {
>     runId: "run-7",
>     ...options,
>     onState: state => states.push(state),
>     onText: chunk => { text += chunk; },
>   });
>   assert.equal(result.state, expectedState, name);
>   assert.equal(text, expectedText, name + " partial text");
>   return { result, states };
> }
>
> // Split one multibyte character and one record across reads; the final read
> // also contains a coalesced complete record.
> const multibyte = asBytes("好");
> const normal = await check(
>   "split UTF-8 and coalesced frames",
>   responseFrom([
>     asBytes('{"type":"delta","seq":1,"text":"你'),
>     multibyte.slice(0, 1),
>     multibyte.slice(1),
>     asBytes('"}\n{"type":"complete","seq":2,"runId":"run-7"}\n'),
>   ]),
>   "completed",
>   "你好",
> );
> assert.deepEqual(normal.states, ["connecting", "streaming", "completed"]);
> console.log("PASS normal, multibyte split, frame split, and coalesced frames");
>
> const serverError = await check(
>   "server error frame",
>   responseFrom([asBytes('{"type":"error","seq":1,"code":"MODEL_UNAVAILABLE"}\n')]),
>   "failed",
> );
> assert.equal(serverError.result.errorCode, "MODEL_UNAVAILABLE");
> console.log("PASS terminal server-error frame");
>
> const malformed = await check(
>   "malformed JSON",
>   responseFrom([asBytes("{not-"), asBytes("json}\n")]),
>   "failed",
> );
> assert.match(malformed.result.detail, /Malformed JSON/);
> console.log("PASS malformed frame split across reads");
>
> const prematureEof = await check(
>   "premature EOF",
>   responseFrom([asBytes('{"type":"delta","seq":1,"text":"partial"}\n')]),
>   "failed",
>   "partial",
> );
> assert.match(prematureEof.result.detail, /EOF before a terminal frame/);
> console.log("PASS EOF preserves partial text but does not complete");
>
> const disconnected = await check(
>   "abrupt disconnect",
>   responseDisconnectAfter(asBytes('{"type":"delta","seq":1,"text":"partial"}\n')),
>   "failed",
>   "partial",
> );
> assert.match(disconnected.result.detail, /Connection dropped/);
> console.log("PASS abrupt disconnect preserves partial text but does not complete");
>
> const timeoutController = new AbortController();
> const timeoutTimer = setTimeout(() => {
>   timeoutController.abort(new DOMException("Deadline exceeded", "TimeoutError"));
> }, 5);
> const timeout = await check(
>   "timeout",
>   responseFrom([], { open: true }),
>   "failed",
>   "",
>   { signal: timeoutController.signal },
> );
> clearTimeout(timeoutTimer);
> assert.match(timeout.result.detail, /Deadline exceeded/);
> console.log("PASS timeout remains a failure, not completion");
>
> const stopController = new AbortController();
> const stopTimer = setTimeout(() => {
>   stopController.abort(new DOMException("Stopped by user", "AbortError"));
> }, 5);
> const stopped = await check(
>   "explicit abort after partial text",
>   responseFrom([asBytes('{"type":"delta","seq":1,"text":"partial"}\n')], { open: true }),
>   "canceled",
>   "partial",
>   { signal: stopController.signal },
> );
> clearTimeout(stopTimer);
> assert.match(stopped.result.detail, /Stopped by user/);
> console.log("PASS explicit abort keeps partial text and marks only the local view canceled");
>
> const bufferedRaceController = new AbortController();
> const bufferedRaceStates = [];
> let bufferedRaceText = "";
> const bufferedRace = await consumeRun(responseFrom([
>   asBytes('{"type":"delta","seq":1,"text":"partial"}\n{"type":"complete","seq":2,"runId":"run-7"}\n'),
> ]), {
>   runId: "run-7",
>   signal: bufferedRaceController.signal,
>   onState: state => bufferedRaceStates.push(state),
>   onText: async chunk => {
>     bufferedRaceText += chunk;
>     await Promise.resolve();
>     bufferedRaceController.abort(new DOMException("Stopped while rendering", "AbortError"));
>   },
> });
> assert.equal(bufferedRace.state, "canceled");
> assert.equal(bufferedRace.sequence, 1);
> assert.equal(bufferedRace.outputChars, "partial".length);
> assert.equal(bufferedRaceText, "partial");
> assert.deepEqual(bufferedRaceStates, ["connecting", "streaming", "canceled"]);
> assert.match(bufferedRace.detail, /Stopped while rendering/);
> console.log("PASS abort after text callback returns prevents a buffered terminal frame");
>
> const trailingTerminal = await check(
>   "frame buffered after terminal",
>   responseFrom([asBytes(
>     '{"type":"complete","seq":1,"runId":"run-7"}\n{"type":"delta","seq":2,"text":"late"}\n',
>   )]),
>   "failed",
> );
> assert.match(trailingTerminal.result.detail, /Frame buffered after terminal/);
> console.log("PASS reject a frame already buffered after a terminal record");
>
> const replayedSequence = await check(
>   "duplicate sequence ignored",
>   responseFrom([asBytes(
>     '{"type":"delta","seq":1,"text":"once"}\n' +
>     '{"type":"delta","seq":1,"text":"duplicate"}\n' +
>     '{"type":"complete","seq":2,"runId":"run-7"}\n',
>   )]),
>   "completed",
>   "once",
> );
> assert.equal(replayedSequence.result.sequence, 2);
> console.log("PASS duplicate sequence is not applied twice");
>
> const sequenceGap = await check(
>   "sequence gap",
>   responseFrom([asBytes(
>     '{"type":"delta","seq":1,"text":"partial"}\n' +
>     '{"type":"complete","seq":3,"runId":"run-7"}\n',
>   )]),
>   "failed",
>   "partial",
> );
> assert.equal(sequenceGap.result.sequence, 1);
> assert.match(sequenceGap.result.detail, /Event sequence gap/);
> console.log("PASS sequence gap fails the local consumer without advancing its cursor");
>
> const terminalPrefix = '{"type":"complete","seq":1,"runId":"run-7","padding":"';
> const terminalSuffix = '"}';
> const maxLengthTerminal = terminalPrefix + "x".repeat(
>   MAX_FRAME_CHARS - terminalPrefix.length - terminalSuffix.length,
> ) + terminalSuffix;
> assert.equal(maxLengthTerminal.length, MAX_FRAME_CHARS);
> const splitCrlfLimit = await check(
>   "maximum-size frame with CRLF split across reads",
>   responseFrom([asBytes(maxLengthTerminal + "\r"), asBytes("\n")]),
>   "completed",
> );
> assert.equal(splitCrlfLimit.result.sequence, 1);
> console.log("PASS an 8192-code-unit JSON line followed by split CRLF stays within the frame limit");
>
> const sameChunkCrlfLimit = await check(
>   "maximum-size frame with CRLF in one read",
>   responseFrom([asBytes(maxLengthTerminal + "\r\n")]),
>   "completed",
> );
> assert.equal(sameChunkCrlfLimit.result.sequence, 1);
> console.log("PASS the same 8192-code-unit line also accepts CRLF in one read");
>
> const invalidMediaType = await check(
>   "NDJSON media type with a suffix is rejected",
>   responseFrom([asBytes('{"type":"complete","seq":1,"runId":"run-7"}\n')], {
>     contentType: "application/x-ndjsonx",
>   }),
>   "failed",
> );
> assert.match(invalidMediaType.result.detail, /content type/);
> assert.equal(invalidMediaType.result.sequence, 0);
> console.log("PASS application/x-ndjsonx is rejected before any frame is accepted");
>
> const terminalLineBytes = asBytes('{"type":"complete","seq":1,"runId":"run-7"}\n');
> const openTerminal = await check(
>   "terminal frame completes before an open stream reaches EOF",
>   responseFrom([terminalLineBytes], { open: true }),
>   "completed",
> );
> assert.equal(openTerminal.result.sequence, 1);
> console.log("PASS a terminal frame with a real LF completes while the stream remains open");
>
> const terminalWithPendingUtf8 = new Uint8Array(terminalLineBytes.length + 1);
> terminalWithPendingUtf8.set(terminalLineBytes);
> terminalWithPendingUtf8[terminalLineBytes.length] = 0xf0; // first byte of a four-byte UTF-8 sequence
> const pendingUtf8AfterTerminal = await check(
>   "incomplete UTF-8 byte after terminal in the same read",
>   responseFrom([terminalWithPendingUtf8], { open: true }),
>   "failed",
> );
> assert.equal(pendingUtf8AfterTerminal.result.sequence, 0);
> assert.match(pendingUtf8AfterTerminal.result.detail, /encoded data|encoding/i);
> console.log("PASS a pending UTF-8 lead byte in the same read prevents terminal success");
> ~~~

`consumeRun()` 返回的 `state` 是这次页面消费的本地结果，不是后台作业的权威状态。本地超时、断线或解析失败会得到 `failed`，但服务端上的作业可能仍在运行，甚至已经完成，要查询状态接口才能确认。收到协议里的 `error` 终帧会记下 `errorCode` 并停止消费，但其他本地 `failed` 都不能当成服务端终态。

#### 本地停止只结束本地通道

`AbortController.abort()`、取消 reader、关闭 `EventSource`，都只结束当前页面对这条响应的读取，不证明服务端工作已经停止。取消信号能停住什么、停不住什么，见[取消、超时和并发上限各自停得住什么](#28.%20%E5%8F%96%E6%B6%88%E3%80%81%E8%B6%85%E6%97%B6%E5%92%8C%E5%B9%B6%E5%8F%91%E4%B8%8A%E9%99%90%E5%90%84%E8%87%AA%E5%81%9C%E5%BE%97%E4%BD%8F%E4%BB%80%E4%B9%88%EF%BC%9F)。产品若允许取消作业，就要另发取消请求，并查询权威状态，直到服务端报告终态。

### 背压、按帧更新与状态播报

解析器每条记录都 `await onText(…)`，回调完成才继续处理。下游的处理速度限制向流拉取的速度，这叫 backpressure (背压)。若回调只把文本放入另一个队列并立即返回，解析器看不到那里的积压，应用还要在队列过长时暂停读取。这里限制的是客户端取数和积压，后台生成由服务端自己管理。

渲染也要有界：

- **按帧合并。** 同一帧里到达的文本增量先合并，用 `requestAnimationFrame` 每帧更新一次 DOM，而不是每个 token 都刷新。rAF 只负责合并可见更新，不提供任何恢复保证。
- **限制长输出。** 输出很长时限制缓冲，或只渲染可见窗口。
- **路由卸载时释放资源。** 释放 reader 和事件源；有用但不完整的文本保留下来，并标为部分结果。
- **注意分发顺序。** 收到的状态若先交给本地 reducer 或事件总线，再分发到多个视图，监听器重入可能改变处理顺序，见[同步事件总线在分发途中增删监听器会怎样](#26.%20%E5%90%8C%E6%AD%A5%E4%BA%8B%E4%BB%B6%E6%80%BB%E7%BA%BF%E5%9C%A8%E5%88%86%E5%8F%91%E9%80%94%E4%B8%AD%E5%A2%9E%E5%88%A0%E7%9B%91%E5%90%AC%E5%99%A8%E4%BC%9A%E6%80%8E%E6%A0%B7%EF%BC%9F)。

状态区域可以用 `role="status"` 播报连接、完成或失败。它隐含 polite live region (礼貌的实时区域) 语义，屏幕阅读器会在不打断用户的时机朗读；不要把逐字增长的正文放进去逐 token 播报。

### 从完整视图到聊天增量

报表能用更新的完整视图覆盖旧画面。聊天里的文本分片和工具结果要接在已有内容后面，所以必须同时保留已应用的界面和序号。支线从这个差别出发，跟踪一轮带审批的聊天怎样续读、显示和恢复。[AI 聊天界面怎样应用重放事件、安全渲染 Markdown，并处理停止与重试？](#49.%20AI%20%E8%81%8A%E5%A4%A9%E7%95%8C%E9%9D%A2%E6%80%8E%E6%A0%B7%E5%BA%94%E7%94%A8%E9%87%8D%E6%94%BE%E4%BA%8B%E4%BB%B6%E3%80%81%E5%AE%89%E5%85%A8%E6%B8%B2%E6%9F%93%20Markdown%EF%BC%8C%E5%B9%B6%E5%A4%84%E7%90%86%E5%81%9C%E6%AD%A2%E4%B8%8E%E9%87%8D%E8%AF%95%EF%BC%9F)

从交付侧继续，可看这些客户端代码怎样打包、测试和发布。[构建器怎样把源码变成可部署的文件？](#50.%20%E6%9E%84%E5%BB%BA%E5%99%A8%E6%80%8E%E6%A0%B7%E6%8A%8A%E6%BA%90%E7%A0%81%E5%8F%98%E6%88%90%E5%8F%AF%E9%83%A8%E7%BD%B2%E7%9A%84%E6%96%87%E4%BB%B6%EF%BC%9F)

> [!info]- 来源
> - SSE 命名事件、`readyState` 三值、`204` 停止重连与 `Last-Event-ID`（“连接状态和报表状态分开显示”“界面怎样接住事件 104 和 105？”“续读接不上时”）：[WHATWG HTML Living Standard，Server-sent events §§9.2.2–9.2.6](https://html.spec.whatwg.org/multipage/server-sent-events.html)，2026-11-12 更新并核对。报表 42 的快照、`after` 参数和 `reset` 事件沿用[实时通道章](../../engineering-foundations/services/real-time-channels-and-resume.md)的应用协议案例。
> - 轮询的请求周期与事件可见延迟取舍见 [RFC 6202 §1–2.2](https://www.rfc-editor.org/rfc/rfc6202.html#section-1)，2011-04。`response.json()` 完整读取正文后解析的行为见 [WHATWG Fetch — Body mixin](https://fetch.spec.whatwg.org/#body-mixin)。
> - Fetch 请求缓存模式 `cache: "no-store"` 绕开 HTTP 缓存（“页面怎样用快照建立初始画面？”）：[WHATWG Fetch Standard §5.4 Request](https://fetch.spec.whatwg.org/#request-class)，2026-10-19 版本，2026-11-12 核对。
> - Fetch 响应状态与 `Response.body` 流（“Fetch 流和 SSE 有什么不同？”）：[WHATWG Fetch Standard §5.3 Response](https://fetch.spec.whatwg.org/#response-class)；`getReader()`、读取、取消与释放 reader、内部队列与背压（“NDJSON 解析器的边界”“背压”）：[WHATWG Streams Standard §§4.2、4.3.3、4.4、4.9.3](https://streams.spec.whatwg.org/)，2026-11-12 核对。
> - NDJSON 的 UTF-8、LF/CRLF 分隔与建议媒体类型（“从字节到记录要过三道关”）：[NDJSON Specification 1.0.0 §§3.1–3.3](https://github.com/ndjson/ndjson-spec)，2014-10-19。8,192 帧上限、64 Ki 输出上限、`seq`、`runId` 与终帧是本例教学协议扩展，不由 NDJSON 定义。
> - 增量 UTF-8 解码与 `TextDecoder` 的 `stream`、`fatal` 及结束解码（“从字节到记录要过三道关”“解析器还要守住的边界”）：[WHATWG Encoding Standard §7.2](https://encoding.spec.whatwg.org/#interface-textdecoder)，2026-10-19 版本，2026-11-12 核对。
> - `AbortController` 与 `AbortSignal` 的语义（“本地停止只结束本地通道”）：[WHATWG DOM Standard §3 Aborting ongoing activities](https://dom.spec.whatwg.org/#aborting-ongoing-activities)，2026-11-12 核对。
> - `role="status"` 的 polite live region 语义（“背压、按帧更新与状态播报”）：[W3C WAI-ARIA 1.2，status role](https://www.w3.org/TR/wai-aria-1.2/#status)，2026-11-12 核对。
> - NDJSON 解析器与 16 组测试为本笔记自带代码：原稿 2026-11-16 在 Node 22 运行通过；2026-11-26 在 Node 26.13.1 重跑，16 组 PASS。
## 49. AI 聊天界面怎样应用重放事件、安全渲染 Markdown，并处理停止与重试？

报表的每条更新都可以包含完整视图。聊天里的文本分片和工具结果通常只更新界面的一部分。重复应用会多出一截文字或一张工具卡，漏掉一条也可能让后续结果找不到对应的卡。本章沿一次可断线恢复的 AI 运行，说明怎样应用增量、呈现 Markdown，以及收发事件与“停止”“继续”“重试”各改变什么。[服务端持续推送时，界面怎样合并更新并从断线恢复？](#48.%20%E6%9C%8D%E5%8A%A1%E7%AB%AF%E6%8C%81%E7%BB%AD%E6%8E%A8%E9%80%81%E6%97%B6%EF%BC%8C%E7%95%8C%E9%9D%A2%E6%80%8E%E6%A0%B7%E5%90%88%E5%B9%B6%E6%9B%B4%E6%96%B0%E5%B9%B6%E4%BB%8E%E6%96%AD%E7%BA%BF%E6%81%A2%E5%A4%8D%EF%BC%9F)

### 案例：先审核再建单的一轮聊天

这里换成一个独立的构建排查案例。开发者要求解释 build 42 的失败并准备缺陷单，提交前由自己审核。服务端创建持久运行 `run-r42-7`，浏览器可以断开后再回到这一轮。流程先读取日志，等草稿获批后才提交工单，若写入结果未知则等服务端核对。标识和结果均为合成数据。

客户端用服务端事件更新同一份界面记录，它叫 projection (投影)，里面有现在显示的文字、工具卡和运行状态。下表从一份空投影出发。先看 `c1` 如何从读取中变成已完成，再看审核、建单两阶段何时更新 `c2`。

| 序号与事件 | 客户端投影 | 此时不能误报什么 |
|---|---|---|
| `seq=1`：`run.status` → `running` | 本轮显示“正在检查” | 不能称为已完成 |
| `seq=2`：`assistant.delta` | 助手气泡出现“正在读取 build 42 日志” | 证据还没到，不能先写根因 |
| `seq=3`：`tool.started(c1)` | 为只读工具 `read_build_log` 建立进行中的卡片 | 重放不能再建一张卡 |
| `seq=4`：`tool.completed(c1)` | 原卡显示 `unit-tests` 的 `reject_empty_name` 预期 HTTP 400、实际 200，进程退出码 1 | 只读结果已经拿到，建单还未开始 |
| `seq=5`：`assistant.delta` | 同一气泡解释观测结果，说明正在准备草稿 | 草稿仍在生成 |
| `seq=6`：`run.status` → `awaiting_approval` | 显示已保存的仓库、标题、正文、证据摘要和审核入口 | 工单尚未创建 |
| `seq=7`：`run.status` → `running` | 审核人批准后，同一轮恢复 | `runId` 不变，序号接续 |
| `seq=8`：`tool.started(c2)` | 为写工具 `create_issue` 建立“创建缺陷单”卡片 | 卡片只表示操作开始，仍未确认建单结果 |
| `seq=9–10`：`tool.effect_unknown(c2)`、`run.status` → `effect_unknown` | 卡片与运行都显示“提交结果待对账” | 超时不等于失败，也不等于未创建 |
| `seq=11`：`tool.completed(c2)` | 同一张 `c2` 卡显示经对账确认的 `ISSUE-842` | 不新建运行或第二张卡 |
| `seq=12–13`：`assistant.delta`、`run.status` → `completed` | 同一气泡告知工单已存在，本轮结束 | 只有运行服务确认后才显示完成 |

### 四类标识各管什么？

这些事件字段是本例应用自己约定的格式，不是 Server-Sent Events (服务器发送事件，SSE)、Fetch 或 Model Context Protocol (模型上下文协议，MCP) 自带的。四类标识各管一件事：

| 标识 | 本例取值 | 管什么 | 不能拿来做什么 |
|---|---|---|---|
| `runId` | `run-r42-7` | 一次持久运行；断线、审批、对账前后不变 | 不是凭证，不授权任何操作 |
| `seq` | 1 至 13 | 该运行中客户端可见事件的顺序，用于续读和去重 | 只在同一 `runId` 内有意义 |
| `toolCallId` | `c1`、`c2` | 把模型发出的工具请求与结果配对，也是工具卡的身份 | 不是远端写操作的去重键 |
| 幂等键 | `run-r42-7:create-issue:v1` | 让远端系统识别“同一次建单” | 由运行服务使用，客户端不拼装 |

SSE 的 `id` 标记浏览器解析到的位置。JSON-RPC (基于 JSON 的远程过程调用) 请求的 `id` 配对一次请求与回复。应用仍用自己的 `(runId, seq)` 记录已经应用了哪些事件。[Last-Event-ID 只是解析位置，不是确认](#Last-Event-ID%20%E5%8F%AA%E6%98%AF%E8%A7%A3%E6%9E%90%E4%BD%8D%E7%BD%AE%EF%BC%8C%E4%B8%8D%E6%98%AF%E7%A1%AE%E8%AE%A4)

> [!info] 实例：Codex App Server 的事件怎样落到界面（CLI 0.167.0）
> 只显示最终答案时，等 item 完成后展示一次即可。若还要显示执行中的日志，工具卡已经因增量而存在，再把最终 item 当成新卡追加，就会出现两张卡。
>
> 适配器用 `threadId` 和 `turnId` 定位会话与轮次。`item/started` 带一个 item，例如一条助手消息或一次命令执行。用其中的 `item.id` 建立对应气泡或工具卡。之后按通知里的 `itemId` 把 `item/agentMessage/delta` 追加到气泡，把 `item/commandExecution/outputDelta` 追加到工具卡。收到 `item/completed` 时，用最终 item 的字段更新原来的元素，避免把全文再追加一次。
>
> 命令审批请求可按 `itemId` 关联工具卡。提交批准或拒绝时，用那次 JSON-RPC 请求的 `id` 配对答复。若应用需要支持断线重放，应把要续读的更新按自己的 `(runId, seq)` 持久化，再按[下文的重放规则](#%E6%80%8E%E6%A0%B7%E5%BA%94%E7%94%A8%E9%87%8D%E6%94%BE%E4%BA%8B%E4%BB%B6%E8%80%8C%E4%B8%8D%E9%87%8D%E5%A4%8D%E6%B6%88%E6%81%AF%E6%88%96%E5%B7%A5%E5%85%B7%E5%8D%A1%EF%BC%9F)提供续读和快照。

### 怎样应用重放事件而不重复消息或工具卡？

连续到达的事件可以逐条应用。但在已读到第 10 条时重放第 8 至 11 条，如果再执行第 8 条，界面就会多一张 c2 卡。若直接跳过缺少的第 8 条又会遇到第 11 条找不到卡。因此要把已应用序号和它对应的气泡、卡片一起保存，再决定下一条事件是否能用。

对同一个运行，`lastSeq=10` 约定为第 1 至 10 条都已应用。收到有效且属于这个运行的事件后，比较它与这个位置：

- **`seq === lastSeq + 1`：** 正好是下一条，应用它并推进 `lastSeq`。
- **`seq <= lastSeq`：** 重放的旧事件，忽略，投影不变。
- **`seq > lastSeq + 1`：** 跳号。先向同一个 `runId` 补读缺失的事件；服务端已不保留这段历史时，取一份内容与游标一致的新快照。补齐前，已有文本和卡片保持不变。

下图把视角拉回第 3 条，观察一次工具更新。先在顶部把当前投影和第 4 条对上，更新 c1，再以新的 `lastSeq=4` 判断后续事件。

![同一运行的快照与事件怎样更新既有投影，重复序号和序号缺口分别怎样处理](../../frontend/ui-state/resources/streaming-ai-chat-projection.svg)

#### 三种恢复起点

**界面还在，续读。** 浏览器断线前已处理到 `seq=10`，`c2` 卡显示“提交结果待对账”。只要服务端还保留后续事件，重连时就用原运行 ID 请求 `events?after=10`。第 11 条把 `ISSUE-842` 填进原来的 `c2` 卡，第 12 条补上答复，第 13 条把本轮标为完成。若重连先收到服务端重发的 `seq=8` 至 `seq=11`，忽略 8 至 10，再正常应用 11。

**界面丢了或游标过期，取一致快照。** 换了新窗口，或服务端返回 `reset`、提示事件保留期已过时，取一份完整的界面快照：当前文本、工具卡、运行状态和对应的 `lastSeq`；仍在等待审批时，还要带上待审草稿的完整预览与版本摘要。内容和序号必须来自同一次一致读取，客户端才能整体替换旧投影，再从这个序号往后读。服务端也可以在同一响应里返回当前用户有权查看的运行记录，用来呈现审批、取消和建单结果。

在图里的 `lastSeq=3`，快照须含第 2 条写的文本和第 3 条建立的 `c1` 卡。即使一个缺卡的快照通过了字段类型校验，第 4 条也找不到它要更新的卡。这时保留原投影和游标，重新核实快照与事件能否接在一起。

**缺少可恢复的投影，按可用证据显示。** 如果没有本地投影或完整快照，但服务端还保留整段历史，可以从 `seq=1` 重建。若历史也不完整，只显示能核实的运行状态。仅知道最新序号并不能找回缺的文本和工具卡。

#### 逐字段校验事件

先校验事件的通用字段和各事件类型要求的数据，再核对运行 ID 和序号，最后更新投影。若第 4 条引用的卡不存在，下面的函数会在交付新投影前抛错，调用方仍持有原游标。折叠块里的 `snapshotAt3` 是从已校验的快照构造的客户端对象，网络 JSON 还要经过快照自己的结构校验。实际接入时，也要按应用协议限定文本长度和允许的状态转换。[TypeScript 能保证什么，外部数据又该怎样验证？](#34.%20TypeScript%20%E8%83%BD%E4%BF%9D%E8%AF%81%E4%BB%80%E4%B9%88%EF%BC%8C%E5%A4%96%E9%83%A8%E6%95%B0%E6%8D%AE%E5%8F%88%E8%AF%A5%E6%80%8E%E6%A0%B7%E9%AA%8C%E8%AF%81%EF%BC%9F)

> [!example]- 代码：校验事件并按运行游标投影
> ~~~javascript
> const RUN_STATUSES = new Set([
>   "running", "awaiting_approval", "effect_unknown", "completed",
>   "failed", "rejected", "cancel_requested", "canceled"
> ]);
> const TOOL_NAMES = new Set(["read_build_log", "create_issue"]);
>
> function isRecord(value) {
>   return value !== null && typeof value === "object" && !Array.isArray(value);
> }
>
> function validateRunEvent(raw) {
>   if (!isRecord(raw) || typeof raw.runId !== "string" || !raw.runId ||
>       !Number.isSafeInteger(raw.seq) || raw.seq < 1) {
>     throw new Error("Invalid event identity");
>   }
>   switch (raw.type) {
>     case "assistant.delta":
>       if (typeof raw.text !== "string") throw new Error("Invalid text delta");
>       break;
>     case "tool.started":
>       if (typeof raw.toolCallId !== "string" || !raw.toolCallId ||
>           !TOOL_NAMES.has(raw.toolName)) throw new Error("Invalid tool start");
>       break;
>     case "tool.effect_unknown":
>       if (typeof raw.toolCallId !== "string" || !raw.toolCallId) {
>         throw new Error("Invalid unknown effect");
>       }
>       break;
>     case "tool.completed":
>       if (typeof raw.toolCallId !== "string" || !raw.toolCallId ||
>           typeof raw.summary !== "string") throw new Error("Invalid tool result");
>       break;
>     case "run.status":
>       if (!RUN_STATUSES.has(raw.status)) throw new Error("Invalid run status");
>       if (raw.status === "awaiting_approval" &&
>           (!isRecord(raw.approvalDraft) ||
>            typeof raw.approvalDraft.repositoryId !== "string" ||
>            typeof raw.approvalDraft.title !== "string" ||
>            typeof raw.approvalDraft.body !== "string" ||
>            typeof raw.approvalDraft.evidenceSummary !== "string" ||
>            typeof raw.approvalDraft.payloadHash !== "string")) {
>         throw new Error("Missing persisted approval draft");
>       }
>       break;
>     default:
>       throw new Error("Unknown event type");
>   }
>   return raw;
> }
>
> function applyRunEvent(view, raw) {
>   const event = validateRunEvent(raw);
>   if (event.runId !== view.runId) throw new Error("Wrong run");
>   if (event.seq <= view.lastSeq) return { kind: "ignore", view };
>   if (event.seq !== view.lastSeq + 1) return { kind: "catch-up", view };
>
>   const next = { ...view, lastSeq: event.seq, tools: new Map(view.tools) };
>   switch (event.type) {
>     case "assistant.delta":
>       next.assistantText += event.text;
>       break;
>     case "tool.started": {
>       const prior = next.tools.get(event.toolCallId);
>       if (prior && prior.name !== event.toolName) throw new Error("Tool ID reused");
>       if (!prior) next.tools.set(event.toolCallId, {
>         name: event.toolName, status: "running"
>       });
>       break;
>     }
>     case "tool.effect_unknown": {
>       const prior = next.tools.get(event.toolCallId);
>       if (!prior || prior.status === "completed") throw new Error("Unknown tool card");
>       next.tools.set(event.toolCallId, { ...prior, status: "effect_unknown" });
>       break;
>     }
>     case "tool.completed": {
>       const prior = next.tools.get(event.toolCallId);
>       if (!prior || prior.status === "completed") throw new Error("No pending tool card");
>       next.tools.set(event.toolCallId, {
>         ...prior, status: "completed", summary: event.summary
>       });
>       break;
>     }
>     case "run.status":
>       next.runStatus = event.status;
>       if (event.status === "awaiting_approval") {
>         next.approvalDraft = event.approvalDraft;
>       }
>       break;
>   }
>   return { kind: "applied", view: next };
> }
>
> const snapshotAt3 = {
>   runId: "run-r42-7",
>   lastSeq: 3,
>   assistantText: "正在读取 build 42 日志",
>   tools: new Map([["c1", { name: "read_build_log", status: "running" }]]),
>   runStatus: "running"
> };
> const seq4 = {
>   runId: "run-r42-7", seq: 4, type: "tool.completed", toolCallId: "c1",
>   summary: "reject_empty_name: expected HTTP 400, actual HTTP 200, exit 1"
> };
> const after4 = applyRunEvent(snapshotAt3, seq4);
> const duplicate4 = applyRunEvent(after4.view, seq4);
> const seq5 = {
>   runId: "run-r42-7", seq: 5, type: "assistant.delta",
>   text: "；reject_empty_name 预期 HTTP 400，实际返回 HTTP 200，导致 unit-tests 失败（退出码 1）。正在准备缺陷单草稿。"
> };
> const seq6 = {
>   runId: "run-r42-7", seq: 6, type: "run.status",
>   status: "awaiting_approval",
>   approvalDraft: {
>     repositoryId: "build-service",
>     title: "Build 42: reject_empty_name returned HTTP 200",
>     body: "The unit-tests check for reject_empty_name expected HTTP 400 but returned HTTP 200 (process exit 1).",
>     evidenceSummary: "Build 42 / unit-tests / reject_empty_name: expected HTTP 400; actual HTTP 200; exit 1.",
>     payloadHash: "synthetic-build-42-draft-v1"
>   }
> };
> const gap6 = applyRunEvent(after4.view, seq6);
> const after5 = applyRunEvent(gap6.view, seq5);
> const after6 = applyRunEvent(after5.view, seq6);
> const seq7 = { runId: "run-r42-7", seq: 7, type: "run.status", status: "running" };
> const after7 = applyRunEvent(after6.view, seq7);
> globalThis.projectionDemo = { snapshotAt3, after4, duplicate4, seq5, seq6, seq7, gap6, after5, after6, after7 };
> ~~~

代码末尾的演示从 `lastSeq=3` 的快照出发，依次走过各个分支（2026-11-26 在 Node 26.13.1 重跑，结果如下）：

- `after4`：`seq=4` 更新已有的 `c1` 卡，状态变为 `completed` 并附上摘要，`lastSeq` 变为 4。
- `duplicate4`：同一个 `seq=4` 再到一次，返回 `ignore`，不重复追加，`lastSeq` 仍是 4。
- `gap6`：在 `lastSeq=4` 时先收到 `seq=6`，返回 `catch-up`，投影不变。
- `after5`、`after6`：补上 `seq=5` 后文本追加、`lastSeq` 为 5；再应用同一条 `seq=6`，投影进入 `awaiting_approval` 并保存草稿。
- `after7`：`seq=7` 让运行回到 `running`。草稿作为历史仍在投影里，界面按 `runStatus` 隐藏审批入口。

#### 气泡和工具卡的 key

投影里按工具调用 ID 更新 c1 的内容。交给 React 显示时，还要用稳定 key 让这次更新落到同一个卡片组件，保留诸如展开状态之类的局部值。[key 决定状态属于谁](#key%20%E5%86%B3%E5%AE%9A%E7%8A%B6%E6%80%81%E5%B1%9E%E4%BA%8E%E8%B0%81)

- 每个运行只有一个助手气泡时，气泡 key 用 `runId`；一个运行可能产生多条消息时，事件和快照里要有稳定的 `messageId`，key 改为 `(runId, messageId)`。
- 工具卡的 key 始终用 `(runId, toolCallId)`。不要用数组下标或随机值：下标会在插入时错位，随机值会让每次渲染都重建卡片。

### 不完整的 Markdown 怎样安全显示？

如果只需要字面文字，直接把累计文本写入 `textContent` 就能逐段显示。要显示代码块、列表和链接时，语法可能跨过事件边界。下面把聊天里的真实文本换成独立的三段测试输入，观察同一条消息从代码围栏未闭合，到围栏闭合、链接还缺后半截，再到出现完整链接的过程。

~~~javascript
const chunks = [
  "日志显示为：\n\n```text\n<not executed>\n",
  "```\n\n[打开链接](java",
  "script:alert(1))"
];
let accumulated = "";
const frames = [];
for (const chunk of chunks) {
  accumulated += chunk;
  frames.push(accumulated);
}
~~~

第二次显示时，`[打开链接](java` 仍以普通文字出现。第三段追加后，整条消息再解析就会产生链接。要在每次显示时从累计 Markdown 重新解析，并在交给 HTML sink (接收 HTML 字符串的接口，例如 `innerHTML`) 之前净化。否则前两次按片解析的结果拼不到同一个语法结构中。

![完整文本如何经过解析、受限 HTML 消毒与链接策略，再进入呈现边界](../../frontend/ui-state/resources/streaming-ai-chat-rendering.svg)

图里从同一份累计 Markdown 往下读。上半张图是要呈现格式的路径，下半张图是工具摘要和无法净化时的纯文本路径。

1. **拼出完整消息。**
2. **Markdown 解析器把它转成 HTML。** 解析器只管语法，输出未经净化。
3. **HTML 净化器按允许列表保留元素和属性。** 本例允许段落、标题、强调、列表、引用、代码块和普通链接；不允许图片、表单控件、样式、脚本和新窗口属性。
4. **链接策略检查每个链接最终解析到的 URL。** 不允许的只去掉 `href`，保留链接文字。
5. **结果交给 HTML sink。**

每次重解析会随已累计的文字增加工作量。长回复可按帧合并更新，并保留纯文本作为降级。工具摘要和净化器不可用时的原始 Markdown 都走同一条纯文本路径。

#### 链接策略：按最终 URL 判断，而不是看字符串前缀

链接在净化后的 DOM 里读取，再用浏览器的 `URL` 解析器算出最终目标，按写法分别检查：

- 包含用户名或密码的 URL 一律拒绝；
- `/docs/guide` 这样的站内根路径，必须解析回当前 origin；
- `//other.example/path`（协议相对地址）不在允许的写法内；
- 片段 `#...` 只能指向当前文档；
- 绝对链接只允许 HTTP(S)。

这比用字符串前缀判断“看起来像站内路径”可靠。不允许的 URL 只移除 `<a>` 的 `href`：上面拼出的“打开链接”仍然可读，但不能点击。这套允许范围是本例组件的选择，不代表所有产品都该开放相同的标签或协议。

#### 实例：Marked 18.2.0 与 DOMPurify 3.4.17

下例用 Marked 解析 Markdown，再用 DOMPurify 净化。`safeMarkdown` 返回可写入 HTML 的字符串，或用 `null` 表示应退回纯文本。调用方通过 `renderAssistantMarkdown` 接好这个分支。

> [!example]- 代码：最小显示策略
> ~~~javascript
> const chatPolicy = {
>   ALLOWED_TAGS: [
>     "a", "p", "br", "em", "strong", "del", "code", "pre",
>     "blockquote", "ul", "ol", "li", "h1", "h2", "h3", "h4",
>     "h5", "h6", "hr"
>   ],
>   ALLOWED_ATTR: ["href"],
>   ALLOW_DATA_ATTR: false,
>   ALLOW_ARIA_ATTR: false
> };
>
> function allowedHref(raw) {
>   if (typeof raw !== "string" || raw.trim() !== raw || raw === "") return null;
>   try {
>     const resolved = new URL(raw, window.location.href);
>     if (resolved.username || resolved.password) return null;
>     if (raw.startsWith("/") && !raw.startsWith("//") &&
>         resolved.origin === window.location.origin) return resolved.href;
>     if (raw.startsWith("#") && resolved.origin === window.location.origin &&
>         resolved.pathname === window.location.pathname &&
>         resolved.search === window.location.search) return resolved.href;
>     if (/^https?:\/\//i.test(raw) &&
>         (resolved.protocol === "http:" || resolved.protocol === "https:")) return resolved.href;
>   } catch {
>     return null;
>   }
>   return null;
> }
>
> function safeMarkdown(source) {
>   if (typeof DOMPurify === "undefined" || !DOMPurify.isSupported) return null;
>   const generated = marked.parse(source, { async: false });
>   if (typeof generated !== "string") throw new Error("Expected synchronous HTML");
>   const sanitized = DOMPurify.sanitize(generated, chatPolicy);
>   const template = document.createElement("template");
>   template.innerHTML = sanitized;
>   template.content.querySelectorAll("a[href]").forEach((link) => {
>     const href = allowedHref(link.getAttribute("href"));
>     if (href) link.setAttribute("href", href);
>     else link.removeAttribute("href");
>   });
>   return template.innerHTML;
> }
>
> function renderAssistantMarkdown(element, source) {
>   const html = safeMarkdown(source);
>   if (html === null) {
>     element.textContent = source;
>     return;
>   }
>   element.innerHTML = html;
> }
>
> window.safeMarkdown = safeMarkdown;
> ~~~

两个库的分工：Marked 只解析 Markdown，README 明确警告它不净化输出；DOMPurify 负责净化，并允许用 `ALLOWED_TAGS`、`ALLOWED_ATTR` 替换默认的允许列表。本例列出的范围比 DOMPurify 自带的宽泛 HTML 配置更窄。

有三个使用条件会改变结论：

- DOMPurify 在不支持的旧浏览器上可能原样返回输入。示例在解析前检查 `isSupported`，否则转纯文本。
- React 若用 `dangerouslySetInnerHTML`，同样先分支处理 `null`，把原文作为普通文本子节点。HTML 路径只接净化和链接检查都完成的字符串。
- 示例在净化后对链接只执行前节允许的移除或规范化。若语法高亮器或插件会再生成标记，应让最终输出重新经过净化与链接检查。

> [!info] 复核结果（2026-11-26）
> 用 Node 26.13.1、jsdom 31.0.1、Marked 18.2.0、DOMPurify 3.4.17 重跑上面的三帧输入：第三帧 Marked 的原始输出是 `<a href="javascript:alert(1)">打开链接</a>`，经 `safeMarkdown` 后变成没有 `href` 的 `<a>打开链接</a>`；代码块内的 `<not executed>` 保持为转义文本，`class="language-text"` 因不在允许属性内被去掉。在这个环境里，`javascript:` 地址已被 DOMPurify 的默认 URI 检查移除，链接策略是第二层，额外挡住了 `//other.example/path` 和带用户名密码的地址；`/docs/guide` 和 `#sec` 被解析为当前 origin 下的绝对地址。Markdown 图片 `![img](...)` 和原始 HTML `<img src=x onerror=...>` 都没有进入输出。原稿另在 Chromium 131.0.6778.33 中拦截渲染请求，确认这些图片元素不会发出远程请求。以上只覆盖这组输入和版本，不是跨浏览器保证。

### 工具结果和卡片状态为什么不能照单全收？

上面的 `seq=4` 事件收到的是一条 `summary` 字符串。验证类型后用 `element.textContent = tool.summary` 作为字面文字显示。如果界面要把测试步骤、预期值、实际值和退出码分别排版，也应分别把字段作为文本写入。工具内容能否影响后续模型动作由服务端的权限检查决定。[为什么提示注入防不住“模型听话”，应用该在哪里拦？](../../ai-engineering/actions/prompt-injection-as-permission-confusion.md)

卡片显示什么状态，只看运行事件（`tool.started`、`tool.effect_unknown`、`tool.completed`），而不看工具返回正文里的 HTML 或 “success” 字样。渲染本身不执行任何工具请求；校验并执行工具调用是运行服务的责任，见[模型“调用工具”时实际发生了什么，工具契约该怎样设计](../../ai-engineering/actions/tool-calls-are-requests.md)。同样，界面上的成功图标不等于服务端已确认操作：`c2` 只有在收到经对账的 `seq=11` 后才显示 `ISSUE-842`。

### 停止、继续和重试分别改变什么？

收到事件只是更新界面。点按钮则可能改变服务端的一次运行。判断按钮可用、请求发送后显示什么时，要分别看连接、运行和外部操作：

- **连接状态：** 事件通道是否打开。传输层重连只恢复事件投递。
- **运行状态：** `running`、`awaiting_approval`、`effect_unknown`、`completed` 等，只来自运行服务。
- **审批与副作用状态：** 草稿是否获批、建单是否确认。

`EventSource` 连着，不代表后台运行还在进行；连接断了，也不代表运行停了。每个操作都要向运行服务发经过鉴权的请求，再按服务端状态更新界面。服务端那一侧怎样处理断线、取消和外部写入，AI 工程领域用一个退款案例讲同一套状态机：[用户断线、取消或要回答一个问题时，同一次运行怎样继续](../../ai-engineering/runs/disconnect-cancel-and-user-input.md)，以及[退款请求超时后，怎样查清结果而不重复退款](../../ai-engineering/runs/external-writes-and-reconciliation.md)。

#### 继续：批准一个确切的草稿版本

`seq=6` 带来服务端保存的待审草稿。审核人看目标仓库、标题、正文和证据摘要，客户端保存该版本的摘要 `payloadHash`。这样即使批准送达前草稿已修改，服务端也能识别批准指的是上一版。代码里的 `"synthetic-build-42-draft-v1"` 为教学占位。审核内容由预览完整展示，摘要只用来比对版本。[运行记录怎样区分请求与操作身份](../../ai-engineering/runs/run-identity-and-authoritative-state.md)

![审核精确草稿后，同一持久运行怎样开始写入](../../frontend/ui-state/resources/streaming-ai-chat-approval-effect.svg)

客户端这一侧的流程：

1. **提交 `runId` 和 `payloadHash`，不在点击时重新拼装写入内容。** `payloadHash` 只标识版本，不是身份或授权凭据。
2. **界面上的审批入口只是显示。** 客户端按投影状态、草稿版本和已知权限决定是否显示按钮，但这些字段不授予批准权。服务端受理时按权威记录核对：运行仍在 `awaiting_approval`，哈希与当前草稿一致，审批人此刻仍有权限；并用条件事务保证一个决定只被消费一次，重复、过期或针对旧版本的决定都不会再次入队。
3. **`seq=7` 要等后台真正接手。** 批准事务写入决定、`queued` 状态和唤醒记录；worker 领取运行后，客户端才收到 `seq=7` 的 `running`。事件表只列客户端可见的进度，省略了排队和领取，见[worker 怎样领取运行并取得状态推进权？](../../ai-engineering/runs/accepting-queuing-and-claiming-runs.md#worker%20%E6%80%8E%E6%A0%B7%E9%A2%86%E5%8F%96%E8%BF%90%E8%A1%8C%E5%B9%B6%E5%8F%96%E5%BE%97%E7%8A%B6%E6%80%81%E6%8E%A8%E8%BF%9B%E6%9D%83%EF%BC%9F)。
4. **恢复的仍是 `run-r42-7`，序号接续。** 真正发出建单请求前，运行服务还会再核对一次版本、租约、写权限和取消状态，并用稳定键 `run-r42-7:create-issue:v1` 调用远端。批准过一次，不代表以后任何时候都能直接发送。

`seq=7` 之后草稿仍作为历史留在投影里。草稿若被改动，就是一个新版本，必须重新审核。

#### 重试：结果未知时先对账，不重发

建单请求超时，远端可能已经建好了工单，只是回执没回来。这时保留原来的 `c2` 卡和运行的 `effect_unknown` 状态，等运行服务按原操作身份只读对账：查到 `ISSUE-842` 后，用 `seq=11` 更新原卡片，再由 `seq=12–13` 显示最终结果。

![写入结果未知时，按原操作身份只读对账并更新原卡片](../../frontend/ui-state/resources/streaming-ai-chat-effect-reconciliation.svg)

暂时查不到记录，不能证明旧请求以后不会到达。结果仍未知时，界面不提供“再提交一次”，也不另建一个做同样事情的运行。只有远端接口的约定能确认旧写入没有发生、已发出的请求也不可能迟到，并且用户仍想再试时，才为新尝试创建新的 `runId`；旧运行和旧卡片留作审计。

#### 停止：取消请求，不是关闭连接

`AbortController.abort()` 按 Fetch 的 abort 算法结束这次 fetch 调用或响应体读取；关闭 `EventSource` 或 Fetch 的 reader，结束的也只是当前的事件通道。这些客户端操作不会替应用写入持久的取消状态，也证明不了服务端任务已停止或副作用已回滚，见[取消、超时和并发上限各自停得住什么](#28.%20%E5%8F%96%E6%B6%88%E3%80%81%E8%B6%85%E6%97%B6%E5%92%8C%E5%B9%B6%E5%8F%91%E4%B8%8A%E9%99%90%E5%90%84%E8%87%AA%E5%81%9C%E5%BE%97%E4%BD%8F%E4%BB%80%E4%B9%88%EF%BC%9F)。

所以“停止”按钮调用运行服务的取消操作，再查询权威状态。发出取消请求后仍可能收到事件，界面保留已应用的内容，继续按服务端状态更新。取消确认前显示“正在取消”。如果用户点停止时，运行已经为建单登记了发送意图，服务端会进入 `cancel_requested` 并继续对账；在外部结果确认之前，界面不能显示“取消成功”。

| 用户操作 | 客户端做什么 | 运行身份与显示 |
|---|---|---|
| 重连 | 用最后已应用的 `seq` 续读；重放忽略，缺口补齐或重取一致快照 | 仍是 `run-r42-7`；保留已有文本和卡片 |
| 停止 | 调用运行服务的取消操作，查询权威状态 | 仍是 `run-r42-7`；确认前显示“正在取消”；已有发送意图时等对账结果 |
| 继续 | 批准未变化的持久草稿版本，恢复暂停的运行 | `runId` 与序号延续；草稿变了必须重新审核 |
| 重试 | 仅在旧操作确定未发生且不能迟到后，按用户意图创建新运行 | 新请求用新 `runId`；旧运行和旧卡片留作审计 |

普通问答同样用快照、序号、key 和 Markdown 规则。表里的审批和建单结果未知后的重试门槛，来自这个案例会修改外部系统的条件。

### 离开聊天后怎样接回来？

关掉浏览器后再回来，可以用原来的 `runId` 向运行服务读投影和游标。已确认的 `ISSUE-842` 会填回原卡片，仍在核对则恢复“提交结果待对账”。这要求后台在浏览器离线时保留运行身份、审批决定和写入结果。[一次 AI 运行断线或崩溃后，凭什么恢复？](../../ai-engineering/runs/run-identity-and-authoritative-state.md)

> [!info]- 来源
> - 快照与事件游标的一致性、续读与重连规则（“怎样应用重放事件而不重复消息或工具卡？”）：沿用[服务端持续推送时，界面怎样合并更新并从断线恢复](#48.%20%E6%9C%8D%E5%8A%A1%E7%AB%AF%E6%8C%81%E7%BB%AD%E6%8E%A8%E9%80%81%E6%97%B6%EF%BC%8C%E7%95%8C%E9%9D%A2%E6%80%8E%E6%A0%B7%E5%90%88%E5%B9%B6%E6%9B%B4%E6%96%B0%E5%B9%B6%E4%BB%8E%E6%96%AD%E7%BA%BF%E6%81%A2%E5%A4%8D%EF%BC%9F)的应用层约定；本章换用独立的 AI 运行 ID 与事件序号。
> - 传输重连与请求 ID（“四类标识各管什么？”）。WHATWG，[Server-sent events](https://html.spec.whatwg.org/multipage/server-sent-events.html#the-last-event-id-header) 的 `Last-Event-ID` 说明，[MCP 2026-07-28 规范](https://modelcontextprotocol.io/specification/2026-07-28) 的 Overview/Base Protocol，[JSON-RPC 2.0 §4 Request Object](https://www.jsonrpc.org/specification#request_object) 的 `id` 定义。运行和投影的标识由本例应用定义。
> - Codex 的气泡、工具卡和审批怎样关联（“四类标识各管什么？”的 App Server 实例）。OpenAI，[Codex App Server](https://developers.openai.com/codex/app-server)，2026-12-01 核对，Items、Item deltas 和 Command execution approvals。CLI 0.167.0、commit `086ccc8` 的[协议 schema](https://github.com/openai/codex/blob/086ccc833bc9cf01024ad2dd6af7dbd421b6bf9a/codex-rs/app-server-protocol/schema/json/codex_app_server_protocol.v2.schemas.json)中 `ItemStartedNotification`、`ItemCompletedNotification`、`AgentMessageDeltaNotification` 和 `CommandExecutionOutputDeltaNotification`。
> - 权威运行记录、审批消费、发送意图、`effect_unknown` 对账与取消的状态转移（“停止、继续和重试分别改变什么？”）：[用户断线、取消或要回答一个问题时，同一次运行怎样继续](../../ai-engineering/runs/disconnect-cancel-and-user-input.md)、[退款请求超时后，怎样查清结果而不重复退款](../../ai-engineering/runs/external-writes-and-reconciliation.md)、[一次 AI 运行断线或崩溃后，凭什么恢复](../../ai-engineering/runs/run-identity-and-authoritative-state.md)（`plan_digest` 与 `request_digest` 的区分见其标识符表）。本章的 `run-r42-7`、`c1/c2`、`run-r42-7:create-issue:v1`、`ISSUE-842` 与原 AI 应用架构章的建单案例一致。
> - Marked 输出未净化（“实例：Marked 18.2.0 与 DOMPurify 3.4.17”）：[Marked 18.2.0 npm README](https://www.npmjs.com/package/marked/v/18.2.0) 的 “Warning” 与 Browser/Node 使用段，2026-11-12 核对。
> - DOMPurify 的 `sanitize`、可配置 `ALLOWED_TAGS`/`ALLOWED_ATTR`、旧浏览器不支持时原样返回（同上节）：[DOMPurify 3.4.17 README](https://github.com/cure53/DOMPurify/blob/3.4.17/README.md) 的 Basic Usage、HTML profile、configuration 与 legacy browser 各段；[3.4.17 release](https://github.com/cure53/DOMPurify/releases/tag/3.4.17)，2026-11-12 核对。
> - `dangerouslySetInnerHTML` 把字符串交给 `innerHTML`，不可信数据进入 raw HTML sink 有 XSS 风险（同上节）：[React DOM 常见组件文档，Dangerously setting the inner HTML](https://react.dev/reference/react-dom/components/common#dangerously-setting-the-inner-html)，2026-11-12 核对。
> - 工具摘要用 `textContent` 显示字面文本（“工具结果和卡片状态为什么不能照单全收？”）：[WHATWG DOM Standard，`textContent`](https://dom.spec.whatwg.org/#dom-node-textcontent)；校验与赋值逻辑是本章示例。
> - 传输取消与运行取消的区别（“停止：取消请求，不是关闭连接”）：[WHATWG DOM Standard §3 Aborting ongoing activities](https://dom.spec.whatwg.org/#aborting-ongoing-activities) 说明 signal 的取消语义由接受它的 API 定义；[Fetch Standard，abort fetch call](https://fetch.spec.whatwg.org/#abort-fetch) 处理 fetch 调用和请求/响应体。2026-11-12 核对。
> - 实测：原稿用 Node.js 26.13.0、Marked 18.2.0、DOMPurify 3.4.17 与 Chromium 131.0.6778.33 运行了完整投影序列、重复/缺口分支和浏览器渲染请求拦截；2026-11-26 用 Node 26.13.1（投影演示）与 jsdom 31.0.1 + Marked 18.2.0 + DOMPurify 3.4.17（三帧 Markdown 与链接样例）复核。测试使用模拟事件，不代表生产服务或跨浏览器保证。
## 50. 构建器怎样把源码变成可部署的文件？

直接把 `index.html` 和 JavaScript 模块放到服务器上，浏览器就能沿 URL 加载它们。报表页的入口却引用了 TypeScript 源码，源码里还可能用包名导入依赖。浏览器无法执行其中的类型语法，也不会去 `node_modules` 里找包。构建器接过这一步，从页面入口找出依赖，把源码转换、分组，最后写出一套能在目标地址加载的文件。

下文用 ECMAScript Modules (ESM，ECMAScript 模块)的两种导入来追踪依赖。静态 `import` 声明模块需要别的模块，动态 `import()` 在代码执行到那一处时才发起加载，并返回 Promise。语法和宿主的分工见[import 写下后，谁负责找到、链接和执行文件？](#31.%20import%20%E5%86%99%E4%B8%8B%E5%90%8E%EF%BC%8C%E8%B0%81%E8%B4%9F%E8%B4%A3%E6%89%BE%E5%88%B0%E3%80%81%E9%93%BE%E6%8E%A5%E5%92%8C%E6%89%A7%E8%A1%8C%E6%96%87%E4%BB%B6%EF%BC%9F)。

### 报表页的源码要经过哪五个阶段？

沿用主线一的报表页。目标是在 `/reports/` 打开能显示列表的页面，并在用户需要时打开编辑抽屉。下面在 Node.js 26.13.0 下，用 Vite 8.3.5、Webpack 5.109.0 分别构建并实测同一份合成源码。Vite 的那份构建记为 v41，发布章会用上它。

- `index.html` 用 `<script type="module" src="./src/main.ts">` 引入入口脚本。
- `main.ts` 从 `rows.ts` 导入 `formatRow`，并静态导入 `report.css`。
- `report.css` 用 `url('./report.svg')` 引用一个图标；本例关闭小资源内联，图标会输出为独立文件。
- 用户点“编辑”打开编辑抽屉时，点击处理器才调用 `import("./editor.ts")`。

图中每条箭头都表示构建器要追踪的依赖。通往 `editor.ts` 的虚线标出运行时按需执行的导入，构建时也会沿这条边找到源文件。

![合成报表项目的模块依赖关系](../../frontend/delivery/resources/build-tools-module-dependencies.svg)

`package.json` 里的脚本启动构建工具。Vite 默认从项目根目录的 HTML 找入口，本例给 Webpack 显式设置 `entry: "./index.html"`。resolver (模块解析器)根据导入方和导入语句定位文件，例如从 `main.ts` 所在目录找 `./rows.ts`。转换时擦除仅用于类型标注的 `Column`，而列表用到的 `formatRow` 会进入 JavaScript 产物。

下图接着这张源码依赖图，追踪构建器怎样把依赖交付成文件，以及浏览器何时请求这些文件。

~~~mermaid
%%{init: {"flowchart": {"rankSpacing": 30, "nodeSpacing": 42, "wrappingWidth": 360}}}%%
flowchart TD
  I["1 · 从 index.html 找入口 main.ts"]
  I --> D["2 · 解析和转换文件<br/>追踪 import 和 CSS url()，递归处理新依赖"]
  D --> C["3 · 摇树优化并分块<br/>列表进初始 chunk，编辑器进异步 chunk"]
  C --> O["4 · 写出 HTML、JS、CSS 和图标<br/>将引用改为产物 URL"]
  O --> P["5 · 把产物部署到 /reports/"]
  P -->|"打开生成的 HTML"| L["加载初始 JS 和 CSS"]
  L -->|"CSS 中的 url()"| G["请求图标"]
  L -->|"点编辑时运行 import()"| E["按需加载编辑器 chunk"]
~~~

tree shaking (摇树优化)尝试移除无用代码。code splitting (代码分割)将要一起交付的模块分成 chunk (代码分块)，实际分组还受 Webpack `optimization.splitChunks` 等规则影响。部署时，产物要放在页面实际请求的 public path (公开路径)下；manifest (构建清单)可额外记录每个源码入口对应的产物，供集成工具读取。哈希文件名怎样支撑缓存见[发布新版本时，怎样让缓存和还开着的旧页面都不出错？](#51.%20%E5%8F%91%E5%B8%83%E6%96%B0%E7%89%88%E6%9C%AC%E6%97%B6%EF%BC%8C%E6%80%8E%E6%A0%B7%E8%AE%A9%E7%BC%93%E5%AD%98%E5%92%8C%E8%BF%98%E5%BC%80%E7%9D%80%E7%9A%84%E6%97%A7%E9%A1%B5%E9%9D%A2%E9%83%BD%E4%B8%8D%E5%87%BA%E9%94%99%EF%BC%9F)。

### 动态 import() 为什么在构建期就是一条异步边？

静态导入编辑器，浏览器在启动阶段就会取得它。这适合大多数用户马上要编辑的页面，但只查看报表的用户也要下载编辑器及其依赖。按需导入保留同一份编辑器实现，把下载和执行移到首次打开时。代价是那次点击要等文件，加载失败也要由页面处理。

`import("./editor.ts")` 写在点击处理器里，但构建器读源码时就看见了这个语法。它会提前找到并转换 `editor.ts`，把它放进单独的异步 chunk，再把这处调用改写成对生成文件的请求。点击处理器只决定运行时何时调用它。

没有预加载或可用副本时，第一次调用才会发出网络请求。模块加载成功后，同一页面再次调用会复用它。两种工具都在构建时确定目标，运行时拿到这个 URL 的方式各有不同。

- Vite 产物保留 ESM 的 `import()`，把参数改成编辑器生成文件的路径，相对入口脚本自己的 URL 解析。
- Webpack 产物在调用处保留 chunk ID (分块编号)。运行时按编号找到文件名，再用 `output.publicPath` 拼出 URL。

入口脚本在整个标签页会话里都使用构建时确定的目标。旧页面还能否打开编辑抽屉，取决于这个旧 URL 到那时是否仍能加载。

### tree shaking 能删掉什么，barrel 和 sideEffects 怎样影响它？

列表只调用 `rows.ts` 的 `formatRow`。如果把这份文件原样转译成一个模块供浏览器加载，同一文件里的 `unusedChart` 也会一起下载。生产构建可以沿依赖图找出哪些导出真的有人用，让浏览器少下载无用代码。

tree shaking 是 bundler (打包器)删除未使用导出或整个模块的优化，不是 ESM 在运行时提供的保证。静态 `import`、`export` 让工具能分析依赖关系和被引用的名字；但一个模块即使导出没人用，执行它也可能有 side effect (副作用)，例如注册事件监听器、修改全局对象、注入 CSS。工具必须证明删掉它不会改变行为，才能删。

本例在 `rows.ts` 里另放了一个从未被导入的导出 `unusedChart`，里面特意留下一段好搜索的字符串。构建完成后可以检查这段标记有没有进入产物，本例的生产输出中找不到它。

Webpack 文档把这件事拆成两种优化：

- **按导出删（`usedExports`）。** 标记哪些导出没被使用，再由代码压缩器删除对应语句。压缩器要逐条语句判断有没有副作用，这很难做准；而且按规范，模块里的副作用必须求值，所以这一层跳不过整个模块及其依赖。
- **按模块跳过（`sideEffects`）。** 包在 `package.json` 里声明哪些文件没有副作用。当一个无副作用的模块没有导出被用到时，可以跳过整个模块，连带跳过只经它引入的依赖。

barrel (聚合导出模块)是只用 `export ... from` 转发其他模块接口的文件，用来把一个目录要公开的名字集中到一个入口：

~~~javascript
// reports/index.mjs（barrel）
export { ReportTable } from "./ReportTable.mjs";
export { ReportToolbar } from "./ReportToolbar.mjs";

// reports/ReportTable.mjs
export class ReportTable {}

// reports/ReportToolbar.mjs
export class ReportToolbar {}

// ReportsPage.mjs 只使用表格
import { ReportTable } from "./reports/index.mjs";
console.log(ReportTable.name);
~~~

barrel 只转发名字，不改变模块的加载方式。静态重导出让 barrel 依赖它转发的所有模块：页面只用 `ReportTable` 时，`ReportToolbar.mjs` 仍在待分析的图里。它能不能被删，取决于打包器能否确认那个模块没有副作用；包里有正确的 `sideEffects` 声明时，未被使用的转发目标可以整体跳过，否则它可能留在产物里。所以 barrel 本身不保证减包。另外三点要注意：

- 导出列表要有意挑选，避免把内部模块意外公开。
- 目录内的模块若又经 barrel 互相导入，依赖图可能成环；同目录实现通常直接导入具体文件。
- 多个 `export *` 导出同名、但指向不同绑定时，这个名字有歧义；指向同一绑定则没有歧义。显式重导出或改名能让接口意图更清楚。

`sideEffects` 的声明参与判断哪些文件可以跳过，写错会删掉必要行为。本例的 `import "./report.css"` 本来就是为了让样式生效，没有使用任何导出。若项目声明 `"sideEffects": false`，生产构建可能删掉样式，或跳过执行时注册快捷键的模块。Webpack 指南给出的写法是列出有副作用的文件，其中不含 `/` 的 `*.css` 按 `**/*.css` 匹配。

~~~json
{
  "name": "reports-app",
  "sideEffects": ["./src/register-shortcuts.js", "*.css"]
}
~~~

这里的 `register-shortcuts.js` 是为说明而假设的文件。这些分析规则来自 Webpack，其他打包器按各自的规则分析导出和副作用。打包输出可能是 ESM、浏览器经典脚本或 CommonJS (CJS)，最终由对应宿主加载。

### 哪些输入决定一次构建能否复现？

若同一份源码在本地能打开，持续集成 (CI) 生成的页面却在 `/reports/` 找不到脚本，光核对源码提交还不够。先核对两边用了同一版 Node.js、包管理器和构建器，也按同一份锁文件解析了依赖，再核对构建配置和环境输入。例如只改报表的公开路径，就能让产物写出不同的资源 URL。`packageManager` 记录包管理器及版本，Node.js 仍需由版本文件、CI 镜像或运行环境固定。锁文件管依赖解析，构建器读取的操作系统、环境变量和系统工具还要分别考虑。

Node.js 25 起，发行包不再附带 Corepack。如果项目靠 Corepack 按 `packageManager` 字段代理 `pnpm`、`yarn` 等命令，需要按当前 Corepack 文档单独安装它，或按所选包管理器的官方方式固定版本。例如 `build` 脚本写成 `vite build`，本地和 CI 都用同一版本的 pnpm 执行 `pnpm build`。相同的工具和锁文件减少依赖解析差异，但仍要检查实际生成的路径和部署结果。

### 生成文件的 URL 怎样解析，为什么 HTML 不能随便挪位置？

产物出现在磁盘上之后，还要确认浏览器沿引用能走到它。HTML 的相对 `src`、`href` 默认从文档 URL 解析，设了 `<base href>` 就用指定的基准。CSS 的相对 `url()` 从样式表 URL 解析，ESM 的相对 `import()` 从模块脚本 URL 解析。本例以 `/reports/` 开头的路径从当前站点根目录解析。还有些 URL 要等脚本运行才拼出来，例如 Webpack 用 `output.publicPath` 加文件名。先看用的是哪种引用，再查服务器是否在算出的地址提供文件。

> [!example] Webpack 5.109 fixture：HTML 位置决定请求落点
> 同一份源码换用 Webpack 的这组输出配置，HTML 也进了 `assets/`，从 `/reports/assets/index-5248e5cf.html` 打开。以脚本引用 `../assets/__html_68cecd12_0-7cc84df8.js` 为例，浏览器从 `/reports/assets/` 出发，遇到 `..` 回到 `/reports/`，接上 `assets/…`，最后请求 `/reports/assets/__html_68cecd12_0-7cc84df8.js`。样式 `../assets/__html_68cecd12_0-efdbfebc.css` 同样落在 `/reports/assets/` 下，随后引用 `/reports/assets/report-b1d5801f.svg`。
>
> 把同一份 HTML 原样放到 `/reports/index.html`，所在目录变成 `/reports/`，`..` 回到 `/`，两个引用解析成 `/assets/…`，本例请求返回 404。
>
> 编辑器 chunk 走另一条路：运行时使用 `output.publicPath: "/reports/"`，点击后才请求 `/reports/assets/354-b92eb80e.js`。构建统计（stats）还列出一个 `assets/main-fa829d06.js`，但生成的 HTML 没有引用它，浏览器也没有请求它。检查页面加载时，要沿 HTML、CSS 和脚本里的实际引用追踪，不要把构建输出的每个文件都当成一定会被请求。

后文换回 Vite 的 v41 产物，观察同一份源码怎样用 `base: "/reports/"` 给 HTML 中的静态资源引用加上公开路径。

### Webpack 的 loader 怎样逐个转换模块？

定位了一个文件后，Webpack 还要拿到能继续分析的内容。例如 CSS 处理器能识别 `url()`，用 Sass 写的样式要先编译成 CSS。Webpack 的 loader (加载器)就在此时接收单个文件并返回转换结果。最小的转换可以是替换报表标题占位符。下面的函数按字符串替换，若要识别并改写 JavaScript 的语法结构，就要用 abstract syntax tree (AST，抽象语法树)。

~~~javascript
export default function replaceReportTitle(source) {
  return source.replaceAll("__REPORT_TITLE__", "Monthly Reports");
}
~~~

需要连做几种转换时，normal (常规)阶段从右向左串联 `use`，每步的输出交给左边的 loader。所以下面的规则先由 `sass-loader` 把 Sass 编成 CSS，再交给 `postcss-loader`。

~~~javascript
module: {
  rules: [
    {
      test: /\.s[ac]ss$/i,
      type: "css/auto",
      use: ["postcss-loader", "sass-loader"]
    }
  ]
}
~~~

`type: "css/auto"` 再把编译出的 CSS 交给 Webpack 的原生处理器，继续找 `@import`、`url()` 等引用。普通 CSS 可直接交给原生处理器，Sass、Less、Stylus 和 PostCSS 的转换仍交给各自的 loader。图片、字体、媒体与文本可以交给 Asset Modules (资源模块)，取代旧的 `file-loader`、`url-loader` 和 `raw-loader`。例如图标能发成独立文件，也能按配置嵌成 data URL (数据 URL)。

> [!info]- Webpack loader 的 pitch 阶段
> Webpack 还允许 loader 在常规转换之前提供 `pitch` 钩子。以 `use: [a, b, c]` 为例，先从左往右调用 `a.pitch → b.pitch → c.pitch`，再反向执行 `c → b → a`。如果 `b.pitch` 已经给出返回值，就从那里掉头，把结果直接交给 `a`，不再执行 `c.pitch` 或 `b`、`c` 的常规转换。

让 TypeScript 源码变成能运行的 JavaScript，与检查类型是否正确，是两步工作。Webpack 的原生处理擦除类型，`ts-loader` 在 `transpileOnly: true` 下做转译，Vite 用 Oxc 转译；这三种做法都需要另设 `tsc --noEmit` 之类的类型检查。`ts-loader@9.6.2` 默认会在处理时检查类型。

> [!info]- 实例：Webpack 5.109 原生 CSS、HTML 与 TypeScript 的 `auto`
> 旧配置通常用 `css-loader` 解析 `@import`、`url()`，用 `HtmlWebpackPlugin` 把构建产物的引用写进 HTML。只用这些基础能力时，可以交给 Webpack 的原生处理，少维护几项依赖。若用了 Sass 或模板插件的专用钩子，迁移时仍要保留相应的处理步骤。
>
> Webpack 5.109.0 中，原生 CSS 和原生 HTML 的开关默认都是 `auto`。`auto` 不是逐个文件在原生处理和旧 loader 之间自由切换：配置里只要有接管这类文件的旧规则，原生处理可能在整个编译中关闭。迁移时要同时构建一个应由原生能力处理的文件和一个应走旧规则的文件，确认两者的实际行为。没有冲突配置时，原生 CSS 能处理常见 CSS、`@import`、`url()` 和 CSS Modules；原生 HTML 能按入口和模块图生成页面引用，依赖模板功能的旧页面要逐项迁移。
>
> 原生 TypeScript 类型擦除在 5.107.0 加入，5.109.0 默认 `experiments.typescript: "auto"`。它只删除类型标注，不处理 TSX、enum 这类需要额外代码转换的语法。它依赖 Node 的 `module.stripTypeScriptTypes` API：22 系列从 22.13.0 起提供，23 系列从 23.2.0 起提供；Node 22.6.0 加入的只是命令行选项 `--experimental-strip-types`，没有这个 API。`auto` 会检测这个 API 是否存在，以及配置里是否已有处理 TypeScript 的 loader 规则。

> [!info]- Webpack 5.109 `auto` 的判定细节
> CSS 和 HTML 的 `auto` 在配置层先用 `/file.css`、`/file.module.css`、`/file.html` 等合成路径探测。`test`、`resource` 或 `include` 任一条件都可能计入；`exclude` 不参与这项宽松探测。正则中明确引用扩展名的模式也会计入：例如 `/source\.css$/` 即使不匹配 `/file.css`，仍可关闭这一编译的原生 CSS。只有显式 `type` 或未设 `enforce` 的普通 `loader`/`use` 才算接管；`pre`、`post` loader 不触发关闭。若 `auto` 保持启用，真实模块只有在默认原生类型仍被选中、已应用 loader、且没有 `matchResource` 显式重定类型时，才沿旧路径退让给 loader 产物。
>
> 使用默认 `resolve.extensions` 时，显式 `experiments.html: true` 会把 `.html` 排在 JavaScript 扩展名前，目录入口可优先解析为 `index.html`；`auto` 则把 `.html` 放在 JavaScript 后。自定义扩展名顺序时按实际配置判断。

### plugin 怎样处理整次构建，DefinePlugin 为什么不能放密钥？

想核对构建最终生成了哪些文件，要等所有模块处理完再汇总。plugin (插件)可以订阅编译器在指定时点触发的 hook (钩子)，拿到整次构建的结果。下面的插件在 `done` 钩子中把统计写到命令的当前目录，这份 JSON 供排查使用，未进入 Webpack 管理的产物。若要新增一个随 `dist/` 部署的 asset (产物)，才在 `compilation.hooks.processAssets` 中选合适的阶段。

~~~javascript
import { writeFileSync } from "node:fs";

class BuildStatsPlugin {
  apply(compiler) {
    compiler.hooks.done.tap("BuildStatsPlugin", stats => {
      const json = stats.toJson({ assets: true, modules: false });
      writeFileSync("build-stats.json", JSON.stringify(json, null, 2));
    });
  }
}
~~~

`DefinePlugin` 在构建时把代码里的指定名字替换成配置中的表达式。替换结果写进客户端 bundle (打包文件)，拿到脚本的人就能读到。密钥应留在服务端。若把某个环境的 API 地址编进产物，那份文件就带着该环境的配置。需要把同一产物原样晋级时，可以把公开配置改为运行时读取。见[配置与密钥随版本记录](../../engineering-foundations/practice/build-once-promote-by-digest.md#%E9%85%8D%E7%BD%AE%E4%B8%8E%E5%AF%86%E9%92%A5%E9%9A%8F%E7%89%88%E6%9C%AC%E8%AE%B0%E5%BD%95)。

> [!info]- 实例：Webpack 5.109 的 processAssets、emit 与旧插件迁移
> `processAssets` 的 stage 决定生成或读取资源的时点。`ADDITIONAL` 位于代码压缩、source map 和传输压缩之前，适合新增自有文件。到 `SUMMARIZE` 才新增文件时，`OPTIMIZE_SIZE` 已经过去，Webpack 不会重跑整个阶段；但订阅了 `additionalAssets` 的处理器仍可单独处理后续新增资源。5.109 的默认 JavaScript minimizer 就使用这种订阅，所以不能只凭新增阶段断言文件不会被压缩，还要看处理器的匹配条件。
>
> 全部 `processAssets` 阶段完成并封存资源后，Webpack 才调用 `emit`，随后写入配置的 output filesystem。后注册的 emit tap 能看到较早 tap 的改动，但它新增的文件已错过先前的 stage；`afterEmit` 已在输出之后，修改不会回写刚才的文件。5.109 默认 `backCompat: true`，此时写封存的 `Compilation.assets` 会警告；关闭兼容模式后该对象被冻结。
>
> `HtmlWebpackPlugin` 当前 README 标记为弃用；原生 HTML 可覆盖常见页面产物，模板插件的定制行为要逐项核对。CSS、HTML 的内置压缩从 5.110.0 开始。`CompressionWebpackPlugin` 已弃用，压缩 generator 迁入 `minimizer-webpack-plugin`，迁移选项从 `minimizer-webpack-plugin@5.11.0` 起提供；生成 `.gz`、`.br` 文件不代表服务器已按内容协商返回相应的 `Content-Encoding`。5.109 默认 JavaScript 压缩仍用 Terser，`terser-webpack-plugin` 从自身 5.6.0 起更名为 `minimizer-webpack-plugin`。覆盖 `optimization.minimizer` 时，要保留默认项就写上 `"..."`。更多历史选项见[归档的 Webpack 插件对照表](../../archive/front-end/Deprecated_Interview_Notes/webpack-plugin-history.md)。

### Vite 的开发服务器为什么不能代替生产构建检查？

若开发服务器启动时先打包整张依赖图，打开报表也得等未访问的路由编译完成。按需开发服务器先让浏览器打开页面，有模块被请求了才转换它。这个过程能验证当前页面的代码，也绕过了生产构建里最要紧的检查：HTML 中的生成引用能否在部署路径下命中相应文件。

Vite 8.3.5 的开发服务器默认用原生 ESM 提供按需转换的应用模块，由 Rolldown 预打包第三方依赖，避免单个依赖拆成许多小请求。应用的模块图很大时，逐个请求模块也有成本，已有的增量打包可能足够快。

开发时，改一点样式就整页刷新会丢掉报表里的临时输入。HMR (Hot Module Replacement，热模块替换)让浏览器取回变更的模块，由接收更新的模块或框架处理替换。更新无法被接收时，Vite 会退回到整页刷新。

Vite 7 默认用 esbuild 预打包依赖，生产构建用 Rollup，两边的转换和解析可能有差异。Vite 8 统一用 Rolldown，但 `vite build` 仍预先生成静态 HTML、JS、CSS 和资源文件。分块、浏览器目标和公开路径要检查实际产物。下面的报表实测核对文件和请求关系，没有比较构建耗时。

本例把页面挂在 `/reports/`，并打开 manifest、关闭小 SVG 内联：

~~~javascript
import { defineConfig } from "vite";

export default defineConfig({
  base: "/reports/",
  build: { manifest: true, assetsInlineLimit: 0 }
});
~~~

`base` 让生成的 HTML 和 CSS 中的静态资源引用指向 `/reports/`。先看浏览器从 HTML 取得初始脚本和样式的地址，再看 CSS 给出的 SVG 地址。

~~~html
<script type="module" src="/reports/assets/index-gRN8M4PG.js"></script>
<link rel="stylesheet" href="/reports/assets/index-QsJV6IX7.css">
~~~

~~~css
background: url(/reports/assets/report-D2wE4vR2.svg);
~~~

入口脚本里的动态导入改写成 `await import("./editor-x2UHusWa.js")`。脚本自身从 `/reports/assets/` 加载，所以点击时要取的是 `/reports/assets/editor-x2UHusWa.js`。用无界面 Chromium 验证时，首次打开页面没有请求编辑器，点击后该 URL 返回 200。

Vite 默认不生成 manifest。本例打开它来核对映射：`"index.html"` 一项记录了 `dynamicImports: ["src/editor.ts"]`，`"src/editor.ts"` 一项的 `file` 是 `"assets/editor-x2UHusWa.js"`。`file` 值相对输出目录，不带 `/reports/` 前缀。浏览器只按 HTML、CSS 和 JS 里的引用请求文件，不读 manifest；需要它的是服务端渲染或后端集成工具。

另外几点也不能靠“构建成功”证明：

- 恢复默认内联阈值后，本例的小 SVG 会变成 CSS 里的 data URL，不再单独请求。
- `base` 必须与静态站点的挂载路径一致。`vite preview` 只用于本地预览生产构建，不是生产服务器；上线前要在实际部署 URL 下检查 HTML、初始脚本和样式、异步 chunk、图像、缓存头、压缩和路由回退。
- Vite 8.3.5 的 `build.target` 默认面向固定日期（2026-01-01）的 Baseline Widely Available 浏览器范围：Chrome/Edge 111、Firefox 114、Safari 16.4。它只决定语法转换到什么程度，不补运行时 API，`tsconfig.json` 的 `target` 也不能代替它。支持更早的浏览器要另配 polyfill (兼容补丁)并在目标环境验证，见[用一个新 API 之前，怎样确认运行时真的支持？](#32.%20%E7%94%A8%E4%B8%80%E4%B8%AA%E6%96%B0%20API%20%E4%B9%8B%E5%89%8D%EF%BC%8C%E6%80%8E%E6%A0%B7%E7%A1%AE%E8%AE%A4%E8%BF%90%E8%A1%8C%E6%97%B6%E7%9C%9F%E7%9A%84%E6%94%AF%E6%8C%81%EF%BC%9F)。

### source map 怎样把报错映回源码，又会暴露什么？

假设 v41 的线上报错只给出压缩后入口脚本的一处行列号。按这个位置只能找到生成代码，要定位 `main.ts` 的对应语句，需要拿同一份构建的 source map (源映射)查表。调试器会用生成位置查到源文件及其位置，若映射还附带 `sourcesContent`，它也能显示源码文本。选配置时分别看三件事：需要行级还是列级定位，要不要穿过 loader 的转换映射回最初的源码，映射和所附源码应该放在哪里。

| Webpack `devtool` 例子 | 主要含义 | 适用边界 |
|---|---|---|
| `eval-source-map` | 逐模块用 `eval` 关联完整映射 | 开发定位精度高；官方把初次构建速度列为 slowest |
| `cheap-source-map` | 行级映射，忽略 loader 提供的映射 | 不支持列级断点；可能停在转换后的行 |
| `cheap-module-source-map` | 使用 loader 映射后简化到行级 | 能映回更早的源码，但没有列位置 |
| `source-map` | 外置完整映射，bundle 写引用 | 可恢复行列；要检查 `.map` 是否可公开请求 |
| `hidden-source-map` | 外置映射，bundle 不写 `sourceMappingURL` | 可把 `.map` 单独上传到私有错误工具；隐藏引用不等于访问控制 |
| `nosources-source-map` | 不内嵌 `sourcesContent` | 仍可能泄露文件名和映射关系 |

`cheap-` 只保留行级位置。`module-` 只在 cheap 组合里表示使用 loader 映射；完整的 `source-map` 本身就会使用可用的 loader 映射。Webpack 5.105 起 `devtool` 也可以写成数组，每项用 `type` 指定作用对象：`"javascript"`、`"css"` 或 `"all"`；`all` 只指 JavaScript 与 CSS，不含图像、字体等资源。当前完整语法还有 `-debugids`，5.112.0 加入 `-scopes`；组合顺序与可用性按锁定版本核对。旧预设的详细映射见[Webpack source map 预设对照](../../archive/front-end/Deprecated_Interview_Notes/webpack-source-map-presets.md)。

source map 不是权限边界。`.map` URL 只要仍由服务器公开提供，去掉 bundle 里的引用也挡不住知道路径的人；`nosources` 只去掉源码文本，目录和文件名仍可能暴露。发布时要分别检查输出文件、服务器静态资源规则和错误收集工具的访问权限。

### 这套文件上线后，旧页面还会请求什么？

把 v41 产物交给发布流程时，入口 HTML、初始 JS 和 CSS、图标和编辑器 chunk 已经按 URL 连在一起。还开着的 v41 标签页一直持有 `index-gRN8M4PG.js` 指定的编辑器路径。下一章只改编辑器的一行字来构建 v42，再看切换入口之后，这个旧标签页怎样仍然取得 `editor-x2UHusWa.js`。见[发布新版本时，怎样让缓存和还开着的旧页面都不出错？](#51.%20%E5%8F%91%E5%B8%83%E6%96%B0%E7%89%88%E6%9C%AC%E6%97%B6%EF%BC%8C%E6%80%8E%E6%A0%B7%E8%AE%A9%E7%BC%93%E5%AD%98%E5%92%8C%E8%BF%98%E5%BC%80%E7%9D%80%E7%9A%84%E6%97%A7%E9%A1%B5%E9%9D%A2%E9%83%BD%E4%B8%8D%E5%87%BA%E9%94%99%EF%BC%9F)。

> [!info]- 来源
> - **五个阶段、依赖发现与异步边（Webpack）：** [NormalModule.js](https://github.com/webpack/webpack/blob/v5.109.0/lib/NormalModule.js#L1576-L1650)、[Compilation.js](https://github.com/webpack/webpack/blob/v5.109.0/lib/Compilation.js#L1766-L1810)、[ImportParserPlugin.js](https://github.com/webpack/webpack/blob/v5.109.0/lib/dependencies/ImportParserPlugin.js#L580-L620)：转换后解析依赖、`import()` 形成异步边；[JsonpChunkLoadingRuntimeModule.js](https://github.com/webpack/webpack/blob/v5.109.0/lib/web/JsonpChunkLoadingRuntimeModule.js#L135-L196)：运行时组合 public path 与文件名。均为 Webpack v5.109.0 源码。
> - **tree shaking、`usedExports` 与 `sideEffects`、barrel 跳过子树、`*.css` 模式与 CSS 误删：** [Webpack Guides: Tree Shaking](https://webpack.js.org/guides/tree-shaking)，“Mark the file as side-effect-free”与“Clarifying tree shaking and sideEffects”节，核对于 2026-11-26。barrel 的转发语义与 `export *` 歧义：[ECMAScript 2026 §16 Scripts and Modules](https://tc39.es/ecma262/2026/multipage/ecmascript-language-scripts-and-modules.html)，§16.2.1.7 导出解析。
> - **可复现构建：** [Node.js 25.0.0 发布说明](https://nodejs.org/en/blog/release/v25.0.0) 与 [Corepack 文档](https://nodejs.org/download/release/v25.8.0/docs/api/corepack.html)：Corepack 从 Node 25 起不随发行包提供；[Corepack `packageManager` 字段](https://github.com/nodejs/corepack#when-authoring-packages)。核对于 2026-11-12。
> - **HTML 相对引用与发布路径：** [WHATWG HTML，Document base URLs](https://html.spec.whatwg.org/multipage/urls-and-fetching.html#document-base-urls)；Webpack [原生 HTML](https://webpack.js.org/guides/native-html/)、[输出管理](https://webpack.js.org/guides/output-management/)。例中的 HTML 路径与 chunk 文件名为 Node.js 26.13.0 + Webpack 5.109.0 实测。
> - **loader 顺序与 pitch、Asset Modules、ts-loader：** [Loaders](https://webpack.js.org/concepts/loaders/)（pitch/normal 次序）；[Asset Modules](https://webpack.js.org/guides/asset-modules/)；[ts-loader `transpileOnly`](https://github.com/TypeStrong/ts-loader#transpileonly)。
> - **Webpack 5.109 原生 CSS/HTML/TypeScript 的 `auto`：** [defaults.js](https://github.com/webpack/webpack/blob/v5.109.0/lib/config/defaults.js#L649-L686)（合成路径探测与 TypeScript 默认）；[RuleSetCompiler.js](https://github.com/webpack/webpack/blob/v5.109.0/lib/rules/RuleSetCompiler.js#L473-L578)（宽松规则探测与扩展名正则）；[implicitTypeLoaderFallback.js](https://github.com/webpack/webpack/blob/v5.109.0/lib/util/implicitTypeLoaderFallback.js#L13-L51)（逐模块退让条件）；[TypeScriptPlugin.js](https://github.com/webpack/webpack/blob/v5.109.0/lib/typescript/TypeScriptPlugin.js#L119-L134)（Node API 探测）；[experiments.typescript](https://webpack.js.org/configuration/experiments/#experimentstypescript)、[HTML 作为默认入口](https://webpack.js.org/configuration/experiments/#html-as-the-default-entry)（扩展名顺序）。Node API 版本边界：[Node.js 22.6.0 发布说明](https://nodejs.org/en/blog/release/v22.6.0)、[`module.stripTypeScriptTypes()`](https://nodejs.org/download/release/v22.13.0/docs/api/module.html#modulestriptypescripttypescode-options)、[22.13.0](https://nodejs.org/en/blog/release/v22.13.0)、[23.2.0](https://nodejs.org/en/blog/release/v23.2.0) 发布说明。
> - **plugin、processAssets、emit 与压缩插件迁移：** [processAssets 与 additionalAssets](https://webpack.js.org/api/compilation-hooks/#processassets)；[minimizer-webpack-plugin v5.6.1 源码](https://github.com/webpack/minimizer-webpack-plugin/blob/v5.6.1/src/index.js)（`OPTIMIZE_SIZE` 订阅 `additionalAssets: true`）；[Compiler.js](https://github.com/webpack/webpack/blob/v5.109.0/lib/Compiler.js#L1081-L1106)、[Compilation.js](https://github.com/webpack/webpack/blob/v5.109.0/lib/Compilation.js#L3806-L3834)、[defaults.js backCompat](https://github.com/webpack/webpack/blob/v5.109.0/lib/config/defaults.js#L622-L623)（emit、资源封存与兼容模式）；[HtmlWebpackPlugin README](https://github.com/jantimon/html-webpack-plugin#readme)、[CompressionWebpackPlugin README 与迁移](https://github.com/webpack/compression-webpack-plugin#migrating)（弃用标记、`minimizer-webpack-plugin@5.11.0`）；[Terser minimizer 5.6.0 发布](https://github.com/webpack/minimizer-webpack-plugin/releases/tag/v5.6.0)（包名变更）。
> - **构建时替换表达式：** [Webpack DefinePlugin](https://webpack.js.org/plugins/define-plugin/)。
> - **Vite 开发与构建、base、manifest、内联、target：** Vite 8.3.5 固定版本文档 [build](https://github.com/vitejs/vite/blob/v8.3.5/docs/guide/build.md)、[assets](https://github.com/vitejs/vite/blob/v8.3.5/docs/guide/assets.md)、[features](https://github.com/vitejs/vite/blob/v8.3.5/docs/guide/features.md)（Oxc 只转译）、[HMR API](https://github.com/vitejs/vite/blob/v8.3.5/docs/guide/api-hmr.md)、[build options](https://github.com/vitejs/vite/blob/v8.3.5/docs/config/build-options.md)、[backend integration（manifest）](https://github.com/vitejs/vite/blob/v8.3.5/docs/guide/backend-integration.md)、[生产动态导入辅助逻辑](https://github.com/vitejs/vite/blob/v8.3.5/packages/vite/src/node/plugins/importAnalysisBuild.ts#L314-L344)。v41 文件名与请求为 Node.js 26.13.0 + Vite 8.3.5 fixture 实测。
> - 整图打包与按需开发服务的取舍，以及 Vite 8 更换打包器的范围见 [Why Vite](https://vite.dev/guide/why)、[Vite 8.0 发布说明](https://vite.dev/blog/announcing-vite8)（2026-03-12）、[Migrating from v7](https://vite.dev/guide/migration)。原生 Webpack 处理器与旧工具的迁移范围见 [Native CSS](https://webpack.js.org/guides/native-css/) 和 [Native HTML](https://webpack.js.org/guides/native-html/)。
> - **source map：** [ECMA-426: Source Map Format](https://tc39.es/ecma426/)，生成位置、原始位置与 `sourcesContent` 字段；[Webpack devtool](https://webpack.js.org/configuration/devtool/)（预设表）；[Webpack 5.105 数组配置](https://webpack.js.org/blog/2026-02-03-webpack-5-105/)；[Webpack 5.112 `-scopes`](https://webpack.js.org/blog/2026-10-13-webpack-5-112/)。
## 51. 发布新版本时，怎样让缓存和还开着的旧页面都不出错？

[上一章的 v41 产物](#50.%20%E6%9E%84%E5%BB%BA%E5%99%A8%E6%80%8E%E6%A0%B7%E6%8A%8A%E6%BA%90%E7%A0%81%E5%8F%98%E6%88%90%E5%8F%AF%E9%83%A8%E7%BD%B2%E7%9A%84%E6%96%87%E4%BB%B6%EF%BC%9F)已经部署。一个标签页打开了列表，入口脚本 `index-gRN8M4PG.js` 已加载，用户还没打开编辑抽屉。现在要上线 v42。新开的页面应当能取得 v42，已经打开的页面也应当能沿旧脚本的引用找到 v41 的编辑器。要同时做到这两件事，得分开决定每个 URL 怎样缓存，以及服务器何时可以删除旧文件。

### 发布 v42 时，谁还在用 v41？

沿用上一章 `/reports/` 下的合成报表项目。v41 和 v42 都用 Node.js 26.13.0 和 Vite 8.3.5 构建，源码只改了编辑器里的文字。

入口切换以后，浏览器仍可能通过三条路径拿到 v41 的引用。

- **已打开的 v41 标签页。** 它的入口脚本早已加载，里面写死了 v41 编辑器 chunk 的文件名；用户第一次打开编辑抽屉时，才会去请求这个文件。
- **仍在分发旧 HTML 的 CDN 边缘节点。** CDN (内容分发网络)会在源站之外缓存响应。边缘节点若仍返回 v41 的 HTML，新打开的页面也会从 v41 启动。
- **仍在控制页面的 Service Worker。** 它是能替页面处理请求的浏览器脚本，可以按自己的规则从缓存响应，仍可能给出 v41 的文件。

所以发布要同时解决两件事：每个 URL 的缓存规则，以及新旧文件在服务器上共存多久。先看缓存规则。

### 静态资源怎样借用 HTTP 缓存？

如果两个版本都叫 `editor.js`，把它覆盖为 v42 后，浏览器可能继续复用新鲜的 v41 缓存，已打开的 v41 页面也可能在缓存未命中时取到 v42 的代码。要求复用前验证可以让访问者拿到服务器当前提供的版本，却无法让同一个 URL 同时代表两份文件。

报表页有两类 URL。入口地址要让新访问找到当前版本，同一个地址的 HTML 可以更换，用 `no-cache` 让缓存复用前确认，有 `ETag` 时未变就可复用原正文。编辑器则按内容命名，`/reports/assets/editor-x2UHusWa.js` 一直对应 v41 那份文件。只要发布时遵守同一 URL 内容不变的规则，就可以给它长新鲜期并标上 `immutable`，包括普通刷新在内都能在新鲜期内复用。`no-cache`、`immutable` 和条件请求的具体行为见[一份 HTTP 响应什么时候可以直接复用，什么时候必须回源确认？](../../engineering-foundations/services/http-caching-and-conditional-requests.md)。

报表 API 这类按用户变化的响应要用 `private` 或 `no-store` 挡住共享缓存，新鲜期还决定撤权最晚多久生效，见缓存章的[用户范围的响应怎样写缓存字段](../../engineering-foundations/services/http-caching-and-conditional-requests.md#%E7%94%A8%E6%88%B7%E8%8C%83%E5%9B%B4%E7%9A%84%E5%93%8D%E5%BA%94%E6%80%8E%E6%A0%B7%E5%86%99%E7%BC%93%E5%AD%98%E5%AD%97%E6%AE%B5)。本章只处理公开的静态资源。

### 编辑器改了一行字，为什么入口脚本的文件名也变了？

先看新构建中的引用怎样跟着变。编辑器内容变了，生成了新的哈希文件名。入口脚本里的 `import()` 换成这个新名字，即使 `main.ts` 没动，生成的入口 JS 也得换名。最后 HTML 在原入口 URL 上换成引用新 JS 的正文。这个从被引用文件一路往入口传的变化叫哈希级联。CSS 和 SVG 内容没变，也不引用那两个文件，所以保留原名。

| 浏览器请求（`base` 为 `/reports/`） | v41 | v42 |
|---|---|---|
| 新页面从 HTML 取得的入口 JS | `/reports/assets/index-gRN8M4PG.js` | `/reports/assets/index-ClYpL0PO.js` |
| 首次打开编辑抽屉时的编辑器 chunk | `/reports/assets/editor-x2UHusWa.js` | `/reports/assets/editor-BLsXx8VX.js` |
| 初始 CSS | `/reports/assets/index-QsJV6IX7.css` | 相同 |
| CSS 图标 | `/reports/assets/report-D2wE4vR2.svg` | 相同 |

哈希还受图中引用关系和其他构建输入影响，不能只凭某个源文件或最终 JS 的字节自行推算。取得 v42 HTML 的页面会请求新的入口 JS，首次打开抽屉时才需要新的编辑器。如果 CSS 和图标仍有新鲜的缓存，就可以复用。两个版本现在有了不同的编辑器 URL，服务器可以同时提供它们。

### 发布时先上传什么、后切换什么，旧文件留多久？

先更新 HTML，新页面可能请求还没上传的 v42 chunk。先清空旧目录，已经打开的 v41 页面会在第一次打开编辑抽屉时找不到自己的 chunk。即使在磁盘上保留了旧版本，浏览器也必须能沿原来的 URL 访问那份文件。

先上传 v42 引用的全部文件，按浏览器实际使用的公开 URL 核对能否读取。再一次性切换源站的 HTML，或更新决定当前入口属于哪个版本的 release 指针。入口切换只改变随后从源站拿到的版本，不能同步替换 CDN 缓存、还开着的标签页或控制页面的 Service Worker。因此同一哈希 URL 保持内容不变，旧文件要保留到这些引用失效之后。

下图的两列分别从旧标签页和取得新 HTML 的标签页出发，沿入口里的导入追踪到各自的编辑器 URL。左列比较了保留与提前删除旧文件的两种发布结果。

![v41 旧标签与 v42 新标签分别请求对应编辑器 chunk](../../frontend/delivery/resources/build-tools-release-v41-v42.svg)

图中的 200 和 404 来自实际浏览器测试。要复现这个差别，v41 标签页要在切换之后才第一次打开抽屉，并且事先没有可用的编辑器副本。已经加载过编辑器的页面会复用模块，浏览器或 Service Worker 缓存里有副本时也可能避开网络。因此已经打开过抽屉的标签页通过测试，不能证明还能从服务器取到旧文件。

### 缺失的 chunk 为什么会“返回 200 却加载失败”？

单页应用常让服务器在直接打开 `/reports/42` 时交出入口 HTML，再由页面识别报表路由。若服务器对 `/reports/assets/` 下找不到的脚本也返回这份 HTML，动态导入得到的就是状态码 200 的文档。它需要的是 JavaScript，仍会失败。先在网络面板核对失败请求的 URL、响应类型和正文。让页面路径可以回退到入口，让资源路径上缺少的文件直接返回 404，才能区分这两类请求。

动态 chunk 加载失败时，应用要先判断是不是可恢复的新旧版本错配，再决定怎样处理：

- 例如轨迹里有 v41 的编辑器 URL，服务器已经切到 v42，又确认缺失的是 v41 文件，这些证据才指向版本错配。若文件能正常下载，还要区分模块执行错误等其他原因。
- 确认切换到新入口有望恢复时，先保留用户未保存的草稿，再提示用户选择刷新。草稿怎样保存见[编辑表单怎样在别人同时修改时安全保存？](#44.%20%E7%BC%96%E8%BE%91%E8%A1%A8%E5%8D%95%E6%80%8E%E6%A0%B7%E5%9C%A8%E5%88%AB%E4%BA%BA%E5%90%8C%E6%97%B6%E4%BF%AE%E6%94%B9%E6%97%B6%E5%AE%89%E5%85%A8%E4%BF%9D%E5%AD%98%EF%BC%9F)。
- 如果刷新仍拿到旧 HTML，重载会重复走到旧 URL。检查入口缓存和文件是否可读，再继续处理。

> [!info] 实例：Vite 的 `vite:preloadError`（核对 Vite 8.3 文档，2026-11-26）
> 只有一个按需入口时，可以在调用 `import()` 的地方处理失败。报表编辑器和多个路由都按需加载时，可以通过 Vite 的事件共用上面的版本判断和提示逻辑。
>
> Vite 在动态导入加载失败时派发 `vite:preloadError`，`event.payload` 是原始导入错误。监听器若用 `event.preventDefault()` 阻止默认抛错，就要自行提示失败。需要刷新时，入口 HTML 的 `Cache-Control: no-cache` 让浏览器先验证再复用，避免直接拿到新鲜期内的旧入口。暂时的网络或 HTTP 错误能否重试同一个导入，取决于浏览器是否在模块映射中保留失败记录。

### 每类文件该设什么缓存，Service Worker 为什么要另算？

先为入口和带哈希的文件设 HTTP 缓存规则，再看请求是否会被 Service Worker 从 Cache Storage (缓存存储)直接响应。它可以交出自行保存的副本，那次请求就不会走入口 HTML 的 HTTP 验证。

| 资源 | 缓存边界 |
|---|---|
| 可变 HTML 或通过 HTTP 读取的当前 release 指针 | `Cache-Control: no-cache` 配合 `ETag`，或接受短时间复用旧版时使用较短的 `max-age` |
| 公开且内容固定的哈希脚本、CSS 与图片 | 例如 `Cache-Control: public, max-age=31536000, immutable`，新鲜期为 365 天 |
| 构建清单 | 供服务端或集成工具读。按版本保存，或随入口一同验证，使入口和清单指向同一组文件 |
| Service Worker Cache Storage | 独立于 HTTP 缓存，不读 `Cache-Control`；按版本保留旧页面仍需要的文件 |

### 回滚为什么也要成套进行？

回滚是把指针指回 v41，同样要成套：入口 HTML 和服务端会读取的 manifest 一起指回去。已经打开的 v42 页面仍可能需要 v42 的文件，所以回滚后也不能立即删除 v42。

清理文件时，要同时考虑旧 HTML 还会被提供多久、旧标签页会继续运行多久，以及 Service Worker 何时不再使用那一版。即便确认 CDN 已经不提供 v41 HTML，原来打开的标签页仍可能在次日请求 v41 编辑器。仅凭入口缓存过期的时间，无法定出旧资源的删除时间。后端 API 能否兼容这段时间里的新旧页面也要单独验证。更多发布条件见[已验证的产物怎样原样晋级到生产？](../../engineering-foundations/practice/build-once-promote-by-digest.md)和[新版本怎样逐步放量，出问题时能撤回什么？](../../engineering-foundations/practice/canary-rollout-and-rollback.md)。

### 例子：图集和独立图标，缓存粒度差在哪里？

哈希 URL 让缓存以“文件”为单位失效，所以把几个资源合进一个文件，就把它们的失效绑在了一起。CSS sprite (雪碧图)是现成的例子：多个小图标排进一张图集，用 `background-position` 露出其中一格。图集怎样裁切、图标形式怎样选，见[图标该用行内 SVG、外部图片、雪碧图还是图标字体？](#52.%20%E5%9B%BE%E6%A0%87%E8%AF%A5%E7%94%A8%E8%A1%8C%E5%86%85%20SVG%E3%80%81%E5%A4%96%E9%83%A8%E5%9B%BE%E7%89%87%E3%80%81%E9%9B%AA%E7%A2%A7%E5%9B%BE%E8%BF%98%E6%98%AF%E5%9B%BE%E6%A0%87%E5%AD%97%E4%BD%93%EF%BC%9F)；这里只看缓存。

v41 的构建例子只有一个 SVG，比较不了合并粒度。这里换用一组 8 个合成状态图标。报表详情页 `/reports/42` 用整组，报表列表页只用第 1 个，模拟发布只改第 7 个图标。

- **图集按内容摘要命名。** 改一格就得到新的整张图集 URL，即使先打开只露出一格的列表页，也要下载完整图集。同一浏览器缓存上下文中，之后打开详情页可以复用这份新鲜响应。
- **每个图标是独立的哈希文件。** 列表页继续用原来的第 1 个 URL。详情页只需取改名的第 7 个，其余 7 个只要还在缓存且新鲜，都可以继续复用。

是否命中还取决于缓存分区、响应新鲜度和缓存是否仍保留该对象。图集减少的是“多个图标一起用”时的请求数；它不能把一张图拆成可单独缓存的格子。

上面推演的是更新后的 URL。接下来的本地实验固定图标内容，测两种页面在空缓存和已有缓存时分别请求多少文件、传输大小如何变化。使用 Chromium 157.0.8103.51、本机 Node HTTP/1.1 服务和 `Cache-Control: public, max-age=86400, immutable`。冷缓存每次新建浏览器上下文，有缓存时在原上下文重新加载。

| 页面及加载的图标资源 | 冷缓存请求数 | `encodedBodySize` 合计（字节） | `transferSize` 合计（字节） | 同一上下文再次加载 |
|---|---:|---:|---:|---|
| 详情页，8 个独立 `16 × 16` SVG | 8 | 1,780 | 4,180 | 0 个新请求，`transferSize` 为 0 |
| 详情页，含 8 个图形的单张 SVG 图集 | 1 | 1,383 | 1,683 | 0 个新请求，`transferSize` 为 0 |
| 列表页，只取 1 个独立 SVG | 1 | 210 | 510 | 0 个新请求，`transferSize` 为 0 |
| 列表页，只用图集中的 1 格 | 1 | 1,383 | 1,683 | 0 个新请求，`transferSize` 为 0 |

字节来自 PerformanceResourceTiming (资源计时 API)。`encodedBodySize` 是按内容编码后的响应正文大小。对网络响应，`transferSize` 把实际响应头大小替换为固定的 300 字节，因此 8 个独立文件是 `1,780 + 8 × 300 = 4,180`，图集是 `1,383 + 300 = 1,683`。本地命中缓存且无需网络验证时为 0，经网络验证后复用则记 300。表只统计图标这一层的资源计时数据。

空缓存时，详情页用图集少 7 个请求；只用一格的列表页用独立 SVG，`transferSize` 比使用图集少 `1,683 − 510 = 1,173` 字节。

### HTTP/2 与 HTTP/3 下，“少一个请求”还值多少？

实验测得详情页少了 7 个请求。把站点换到 HTTP/2 或 HTTP/3，多个请求可以在同一条连接内并行推进，要用目标部署的协议和实际请求时序判断减少这些请求能省多少等待。连接复用与丢包时各请求怎样受影响，见[三个 HTTP 版本怎样承载同一请求](../../engineering-foundations/services/http-semantics-and-transport.md#%E4%B8%89%E4%B8%AA%20HTTP%20%E7%89%88%E6%9C%AC%E6%80%8E%E6%A0%B7%E6%89%BF%E8%BD%BD%E5%90%8C%E4%B8%80%E8%AF%B7%E6%B1%82)。

所以不能只凭“文件更少”断言合并更快。独立资源仍有各自的请求处理和响应头；合并则把未用部分的字节、变更频率和缓存失效绑在一起。若一组资源在多数页面一起出现、且一起更新，可以测合并；若路由只取其中少数、或它们经常独立更新，独立资源只请求当前需要的 URL，未变部分继续命中缓存。

### 发布之前，怎样证明这些文件真的能用？

发布方案留下了一个现场可复现的检查：在 v41 页面打开列表但先别打开抽屉，切到 v42 后，再用原标签页打开抽屉。要测这条检查，以及新入口上的排序流程，见[前端测试该在哪一层证明什么？](#53.%20%E5%89%8D%E7%AB%AF%E6%B5%8B%E8%AF%95%E8%AF%A5%E5%9C%A8%E5%93%AA%E4%B8%80%E5%B1%82%E8%AF%81%E6%98%8E%E4%BB%80%E4%B9%88%EF%BC%9F)。接着读的[图标支线](#52.%20%E5%9B%BE%E6%A0%87%E8%AF%A5%E7%94%A8%E8%A1%8C%E5%86%85%20SVG%E3%80%81%E5%A4%96%E9%83%A8%E5%9B%BE%E7%89%87%E3%80%81%E9%9B%AA%E7%A2%A7%E5%9B%BE%E8%BF%98%E6%98%AF%E5%9B%BE%E6%A0%87%E5%AD%97%E4%BD%93%EF%BC%9F)先把资源粒度的取舍用到报表控件上，说明什么时候值得把图标合为一个文件。

> [!info]- 来源
> - **缓存三问、`no-cache` 与 `immutable` 的回顾：** 权威推导与来源（RFC 9111、RFC 8246）在[工程基础的 HTTP 缓存章](../../engineering-foundations/services/http-caching-and-conditional-requests.md)；本章不重复。
> - **哈希 URL 更新策略：** [MDN HTTP Caching，Cache busting](https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Caching#cache_busting)，访问于 2026-11-12。
> - **Service Worker Cache Storage 独立于 HTTP 缓存：** [W3C Service Workers](https://www.w3.org/TR/service-workers/)，Cache 对象节。
> - **哈希级联、v41/v42 文件名、200/404 与缺失 chunk 回退 HTML：** Node.js 26.13.0 + Vite 8.3.5 合成 fixture 的本地静态服务与无界面 Chromium 实测；文件名是版本与配置结果，不是稳定 API。生产动态导入改写：[Vite 8.3.5 importAnalysisBuild.ts](https://github.com/vitejs/vite/blob/v8.3.5/packages/vite/src/node/plugins/importAnalysisBuild.ts#L314-L344)。
> - **`vite:preloadError`、HTML 需 `no-cache`、可重试模块加载与旧浏览器缓存失败：** [Vite Building for Production，Load Error Handling](https://vite.dev/guide/build#load-error-handling)，文档版本 v8.3.7，核对于 2026-11-26。
> - **图集与独立图的缓存粒度对照：** Chromium 157.0.8103.51 本地实测，条件见正文。`transferSize`、`encodedBodySize`、300 字节估值与无网络缓存命中为 0：[W3C Resource Timing，2026-11-02 CRD，§3.3](https://www.w3.org/TR/2026/CRD-resource-timing-20261102/#dom-performanceresourcetiming-transfersize)。
> - **HTTP/2 多路复用与 TCP 队头阻塞：** [IETF RFC 9113](https://www.rfc-editor.org/rfc/rfc9113.html)，§§1.2、5，2022-06；**HTTP/3 的 QUIC 流与连接级拥塞控制：** [IETF RFC 9114](https://www.rfc-editor.org/rfc/rfc9114.html)，§§1.2、2，2022-06；**QUIC 流级与连接级流量控制：** [IETF RFC 9000](https://www.rfc-editor.org/rfc/rfc9000.html)，§4，2021-05。核对于 2026-11-12。
## 52. 图标该用行内 SVG、外部图片、雪碧图还是图标字体？

上一章用报表状态图标比较了缓存粒度。写页面时，还得确定图标要给用户传达什么、是否需要变色，再决定把它写进页面还是作为文件请求。下文在 `/reports/42` 上分别试用 inline SVG (行内 SVG)、外部 SVG 图片、CSS sprite (雪碧图)和 icon font (图标字体)。示例的图标路径都挂在 `/reports/` 下。

- 工具栏“添加筛选条件”按钮的加号图标，要随主题和按钮状态换色；
- “编辑报表”按钮的铅笔图标，外形和颜色固定，多个页面复用；
- 一组 8 个小型状态图标（例如“等待处理”），多个报表页共用，不同页面取用的数量不同。

### 图标在控件里承担名称吗？

把“编辑报表”从文字按钮换成只有铅笔的按钮，用户仍需要知道这个按钮会做什么。accessible name (可访问名称)就是辅助技术用来识别按钮的名称。按钮内的文字、图片的替代文本或显式提供的名称都可能成为它的来源。写在按钮旁边的文字不会自动成为按钮的名称，需要显式关联。

- **按钮里已有可见文字。** 图标只是装饰，应从辅助技术的呈现中隐藏：SVG 和字体字形写 `aria-hidden="true"`，`<img>` 写 `alt=""`。
- **没有文字的图标按钮。** 名称要放在按钮上，例如 `<button aria-label="编辑报表">`，不能让图案本身成为唯一的说明。
- **图标自己承载信息。** 如果状态只用图形表示，可以用 `<img alt="失败">` 传达含义，或补上可见的“失败”文字，再把图形当装饰。

`alt` 按用途写的完整规则见[图片和音视频该怎样写语义、定地址、选文件和定加载时机？](#6.%20%E5%9B%BE%E7%89%87%E5%92%8C%E9%9F%B3%E8%A7%86%E9%A2%91%E8%AF%A5%E6%80%8E%E6%A0%B7%E5%86%99%E8%AF%AD%E4%B9%89%E3%80%81%E5%AE%9A%E5%9C%B0%E5%9D%80%E3%80%81%E9%80%89%E6%96%87%E4%BB%B6%E5%92%8C%E5%AE%9A%E5%8A%A0%E8%BD%BD%E6%97%B6%E6%9C%BA%EF%BC%9F)。

### 要跟随按钮状态变色：行内 SVG

固定形状和颜色的小图直接用 `<img>`，容易跨页面缓存。“添加筛选条件”的加号还要随按钮在禁用时一起变灰，独立图片的路径继承不到按钮的颜色。为每种状态单独准备文件会重复维护同一个图形。行内 SVG 保留同一条路径，把它放进宿主文档，令 `fill` 使用 `currentColor` (当前文字颜色)：

~~~html
<button type="button" class="report-action">
  <svg class="report-action__icon" viewBox="0 0 16 16" aria-hidden="true">
    <path d="M7 2h2v5h5v2H9v5H7V9H2V7h5z" fill="currentColor" />
  </svg>
  <span>添加筛选条件</span>
</button>
~~~

~~~css
.report-action { color: #24547d; }
.report-action:disabled { color: #8a8a8a; }
.report-action__icon { width: 1em; height: 1em; }
~~~

按钮禁用时 `color` 变灰，路径的 `fill` 随之变灰。`viewBox` 给路径一个 16 × 16 的内部坐标系，`1em` 则用当前字号决定图标在页面上占多大。给路径描边时，也可以用 `stroke="currentColor"` 跟随文字颜色。按钮的名称仍由“添加筛选条件”提供。

像上例这样直接写在 HTML 中，图形标记会随 HTML 一起下载。多个页面分别内嵌时，各自都要带一份标记。

### 外形固定、多页复用：外部 SVG 图片

“编辑报表”的铅笔外形固定，多个页面重复使用。把它存成独立 SVG，用 `<img>` 引用同一个 URL，浏览器就能按 URL 缓存、跨页面复用：

~~~html
<button type="button">
  <img src="/reports/assets/edit-report.svg" width="16" height="16" alt="">
  <span>编辑报表</span>
</button>
~~~

按钮已有可见文字，所以 `alt=""`。

作为图片载入的 SVG 是一份独立文档。页面 CSS 可以给 `<img>` 定尺寸，不能选中里面的路径，SVG 内部的 `currentColor` 也不会继承按钮颜色。若需要直接控制路径的填充色，可以用上节的行内写法。

### 一组小图总是一起出现：CSS Sprite

回到上一章的 8 个状态图标。列表页只用第 1 个，详情页要用齐 8 个。若图标是独立图片，空缓存时两个页面分别要取 1 个和 8 个文件。也可以把它们排进一张 sprite sheet (精灵图集)，让每个图标的盒子只露出自己要用的一格，详情页就只取一张图。下面先算盒子怎样露出“等待处理”所在的第 7 格。

本章的合成图集是 `64 × 32px`，每格 `16 × 16px`，4 列 2 行，共 8 格。坐标 `x`、`y` 是每格左上角的位置，以图集左上角为原点，单位 CSS px。右侧的小盒子大小固定，移动的是它背后的整张背景图：

![将图集向左移动32、向上移动16后，第七格进入固定的16乘16视窗](../../frontend/delivery/resources/css-sprite-crop.svg)

> [!example] 第 7 格的偏移
> 第 7 格是第二行第三列。列从 0 起数，第三列的左边是 `2 × 16 = 32`；第二行的上边是 `1 × 16 = 16`，所以左上角在 `(32, 16)`。
>
> 盒子左上角是 `(0, 0)`。让图集向左移 `32px`、向上移 `16px`，第 7 格左上角就到 `(32 − 32, 16 − 16) = (0, 0)`，正好占满盒子。`background-position` 的两个长度依次是水平和垂直偏移，所以写 `-32px -16px`。

~~~css
.report-status__pending-icon {
  display: inline-block;
  width: 16px;
  height: 16px;
  background-image: url("/reports/assets/report-icons.4f2a.svg");
  background-repeat: no-repeat;
  background-position: -32px -16px;
}
~~~

~~~html
<span class="report-status__pending-icon" aria-hidden="true"></span>
<span>等待处理</span>
~~~

“等待处理”由可见文字表达。背景图只负责在文字旁显示图形，用户即使看不到背景图，也能读到同样的状态。

雪碧图带来两种耦合：

- **坐标耦合。** 每个引用都写死了偏移。图集布局一变，所有引用这些坐标的页面都可能要改。图标多时，应在构建阶段从源图和布局配置同时生成图集与坐标，不要手写偏移。
- **缓存耦合。** 浏览器按图集文件复用缓存，即使页面只露出一格，也要先取得整张图。改一格后两个页面分别怎样更新，见[图集和独立图标的缓存对照](#%E4%BE%8B%E5%AD%90%EF%BC%9A%E5%9B%BE%E9%9B%86%E5%92%8C%E7%8B%AC%E7%AB%8B%E5%9B%BE%E6%A0%87%EF%BC%8C%E7%BC%93%E5%AD%98%E7%B2%92%E5%BA%A6%E5%B7%AE%E5%9C%A8%E5%93%AA%E9%87%8C%EF%BC%9F)。那一节先推演换 URL 的结果，再实测内容不变时的冷、热缓存请求。

### 已有一套图标字体：保住名称和后备

如果报表页已经加载一套图标字体，可以用其中的铅笔字形，并用 CSS 调整颜色和尺寸。图标通常放在 Unicode 私用区码点上，例如下面 `&#xe900;` 对应的 `U+E900`。浏览器要用 `report-icons` 字体才能把它画成铅笔。字体加载失败时，字形可能缺失或变成替代符号，旁边的“编辑报表”仍可见，也仍是按钮的名称。

~~~css
@font-face {
  font-family: "report-icons";
  src: url("/reports/assets/report-icons.woff2") format("woff2");
}

.icon {
  font-family: "report-icons";
  font-size: 1.25rem;
  line-height: 1;
}
~~~

~~~html
<button type="button">
  <span class="icon" aria-hidden="true">&#xe900;</span>
  <span>编辑报表</span>
</button>
~~~

`aria-hidden="true"` 把私用区字符从辅助技术的呈现中隐藏，否则读屏可能读出无意义的字符。按钮文字仍提供名称。用字体并不会自动解决无文字按钮的名称问题，那种按钮照样需要 `aria-label`。

新系统若只为几个小图标引入一整套字体，就多了一个字体资源和一份字形映射要维护，字体文件还可能带入当前页面用不到的字形。已有字体是否继续用，取决于它是否已被页面加载、是否跨页面共享，以及能否按实际用到的字形子集构建。

### 怎样选？

| 需求 | 优先选择 | 代价 | 选错的信号 |
|---|---|---|---|
| 颜色或描边随控件状态、主题变化 | 行内 SVG + `currentColor` | 每个页面都内嵌一份标记，没有独立 URL 可缓存 | 同一图标在很多页面重复内嵌，HTML 明显变大 |
| 外形固定，多页面复用，各图标独立更新 | 外部 SVG `<img>` | 空缓存时逐文件请求，页面 CSS 无法选中路径 | 为了换填充色复制出多份几乎相同的文件 |
| 一组图标总在大多数页面一起出现，更新节奏相同 | CSS Sprite（先测再用） | 坐标与缓存都按整张图集耦合 | 多数页面只用一两格，或经常只改一格 |
| 已有并已加载的图标字体 | 继续用，字形 `aria-hidden`，名称给文字 | 字体加载失败时字形缺失；字体可能含未用字形 | 只为几个图标新引入整套字体 |

同一个按钮换载体之后，仍需要保住用户能找到它的名称。

### 下一步接手什么？

选好载体之后，测试可以沿用用户找到控件的方式。比如铅笔图片改成行内 SVG，测试仍可按按钮角色和“编辑报表”这个名称定位。接下来的[前端测试章](#53.%20%E5%89%8D%E7%AB%AF%E6%B5%8B%E8%AF%95%E8%AF%A5%E5%9C%A8%E5%93%AA%E4%B8%80%E5%B1%82%E8%AF%81%E6%98%8E%E4%BB%80%E4%B9%88%EF%BC%9F)把同样的办法用在报表的排序按钮上，并在真实浏览器里检查地址与 Back。

> [!info]- 来源
> - 外部 SVG 作为图片是独立文档，不继承宿主属性：W3C [SVG 2，Embedded content](https://www.w3.org/TR/SVG/embedded.html)；`<img>` 替代文本：[WHATWG HTML Living Standard，Images](https://html.spec.whatwg.org/multipage/images.html#the-img-element)，核对于 2026-11-12。支持“外形固定、多页复用：外部 SVG 图片”。
> - `currentColor` 的计算与使用：[W3C CSS Color Module Level 4，2026-10-07 CRD，§4.4](https://www.w3.org/TR/2026/CRD-css-color-4-20261007/#valdef-color-currentcolor)；SVG 的 `color` 为 `fill` 提供 `currentColor`、行内 SVG 接受 HTML 文档的继承值：[W3C SVG 2，§§13.2–13.3](https://www.w3.org/TR/SVG/single-page.html#ColorProperty)；`viewBox` 将内部坐标映射到视区：[W3C SVG 2，§8.6](https://www.w3.org/TR/SVG/coords.html#ViewBoxAttribute)。
> - `background-position` 的定位语法：[W3C CSS Backgrounds and Borders Module Level 3](https://www.w3.org/TR/css-backgrounds-3/#the-background-position)，核对于 2026-11-12。图集为 4 列 × 2 行、每格 16px 的合成数据，偏移按该几何直接计算。
> - 隐藏装饰内容与控件名称：[W3C WAI-ARIA 1.2，`aria-hidden`](https://www.w3.org/TR/wai-aria-1.2/#aria-hidden)、[Accessible Name and Description Computation 1.2](https://www.w3.org/TR/accname-1.2/)；背景图与功能图片的文本：[WAI Images Tutorial](https://www.w3.org/WAI/tutorials/images/)。
## 53. 前端测试该在哪一层证明什么？

发布时要确认旧报表页还能打开编辑抽屉。在新页面上，也要确认用户点“最早优先”能看到正确的顺序，按 Back 又能恢复。这些检查所需的条件不同。用一次浏览器测试覆盖所有情况，难以稳定复现请求失败；只测函数或组件，又看不到真实的历史记录和产物 URL。本章沿排序流程选择测试边界，最后把关键操作放回将要发布的产物上检查。

### 要证明的结论

沿用[主线一的报表页](#1.%20%E6%89%93%E5%BC%80%E4%B8%80%E4%B8%AA%20URL%20%E5%90%8E%EF%BC%8C%E9%A1%B5%E9%9D%A2%E6%80%8E%E6%A0%B7%E5%8F%98%E5%BE%97%E5%8F%AF%E8%A7%81%E5%8F%88%E5%8F%AF%E4%BA%A4%E4%BA%92%EF%BC%9F)。本章要证明的是排序这条流程：

1. 用户打开 `/reports/42?sort=recent#summary`，`ol#reports` 里是 May、April 两行（业务 ID `r-104`、`r-103`），“最近优先”（`Most recent`）按钮处于按下状态（`aria-pressed="true"`）。
2. 点击“最早优先”（`Oldest first`）后，地址变成 `/reports/42?sort=oldest#summary` 并新增一条历史记录，列表变为 April、May，“最早优先”变为按下状态。
3. 按 Back，地址回到 `sort=recent`，列表恢复 May、April。

本例由服务端决定行序。页面把 URL 中的 `sort` 传给同源的 `GET /api/reports/42?sort=…`，按响应给出的顺序显示各行的文字。`r-104` 这一行的数据形如 `{ id: "r-104", label: "May report" }`。

“点击事件触发了”或“组件内部 state 等于 `oldest`”都不足以证明这条流程可用。测试要验证的是用户看到的结果、真实的地址与历史，以及请求边界上发生了什么。

### 按风险选测试边界

| 测试边界 | 适合证明 | 报表排序中的例子 |
|---|---|---|
| 单元测试 | 不涉及 DOM 的纯转换与解析 | 非法的 `sort` 值被拒绝；接口字段正确映射成行数据 |
| 组件集成测试 | 组件、Hook、可访问控件和请求边界一起工作 | 点“最早优先”后显示等待状态并保留旧行；成功后行序变为 April、May；失败时出现错误提示 |
| 浏览器端到端测试 | 浏览器历史、真实 URL、路由、资源加载和服务组合 | 从 recent 点“最早优先”，确认 URL 和行序，再按 Back 恢复 recent |

先找能直接观察失败的边界。检查 `sort` 解析只需调用函数；检查等待或报错需要渲染组件，并用 mock (替身)控制依赖何时返回；检查 Back 和深链需要让真实浏览器执行历史导航。到交付时仍用浏览器，再把被测页面换成实际要发布的构建，覆盖真实的资源路径和服务器行为。

把风险对应到可证明边界的通用方法见[一次改动该在哪一层测试，怎样证明测试能区分对错？](../../engineering-foundations/practice/testing-by-failure-boundary.md)；本章只讲前端特有的边界。

### 组件测试：按用户能找到的角色和名称查询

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
- **等待可见结果，不固定睡眠。** 异步数据出现时等可见的行或状态提示；等待和重试的细节、`act` 边界和假时钟见下一章[异步代码和外部依赖怎样测才可信？](#54.%20%E5%BC%82%E6%AD%A5%E4%BB%A3%E7%A0%81%E5%92%8C%E5%A4%96%E9%83%A8%E4%BE%9D%E8%B5%96%E6%80%8E%E6%A0%B7%E6%B5%8B%E6%89%8D%E5%8F%AF%E4%BF%A1%EF%BC%9F)。
- **Hook 契约用 `renderHook`。** 作为复用接口发布的 Hook 可以单独测；只被一个组件使用的 Hook，直接测那个组件更能表达用户行为。
- **快照只记录稳定的小结构。** 大快照说不清用户需要看到什么，排序和错误行为应写有含义的断言。

### 浏览器测试：走一遍真实的 URL 与 Back

组件测试里可以看到新行。要检查排序是否正确改变了浏览器历史，还得真的按一次 Back。下面用 Playwright 驱动浏览器，保留页面的路由和渲染逻辑，在 API 边界为两种 `sort` 配好可重复的响应。`baseURL` 给出站点 origin (源)，比如 `http://localhost:4173`，测试再拼接完整的报表路径。两份返回的行文字各有一个前缀，下一节说明它能查出哪种错误。

| 用户步骤 | 地址中的排序 | “最早优先”按下 | 应看到的列表 |
| --- | --- | --- | --- |
| 打开报表 | `sort=recent` | 否 | May、April，行文字带 `Recent API:` |
| 点击“最早优先” | `sort=oldest` | 是 | April、May，行文字带 `Oldest API:` |
| 按 Back | `sort=recent` | 否 | 恢复 May、April 及 `Recent API:` 前缀 |

三个地址都保留 `#summary`。

### 怎样证明页面真的用了拦截返回的数据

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

### page.route 拦得到什么

接测试服务可以验证实际 API 契约。上例的目标是精确指定两份响应，再检查页面怎样读取、解析和渲染，所以把报表 API 的响应交给 `page.route` 控制。选择这个边界后，还要知道有哪些请求绕过它，以及它会改变哪些浏览器行为。

`page.route` 只能拦截**这个浏览器页面**发出的请求，几条边界决定了 Mock 测试能证明的范围：

- **Service Worker 接管的请求拦不到。** 应用若注册了 Service Worker，请求可能由它处理而不经过 `page.route`。本例要求在 Playwright 配置里设置 `serviceWorkers: "block"`。
- **服务端发出的请求拦不到。** 例如 Next.js Server Component 在服务器进程里发出的上游 `fetch` 不经过浏览器，要为它配置测试用的上游服务。
- **启用路由会禁用 HTTP 缓存。** 所以这类测试不能证明浏览器缓存行为；缓存语义见[发布新版本时，怎样让缓存和还开着的旧页面都不出错？](#51.%20%E5%8F%91%E5%B8%83%E6%96%B0%E7%89%88%E6%9C%AC%E6%97%B6%EF%BC%8C%E6%80%8E%E6%A0%B7%E8%AE%A9%E7%BC%93%E5%AD%98%E5%92%8C%E8%BF%98%E5%BC%80%E7%9D%80%E7%9A%84%E6%97%A7%E9%A1%B5%E9%9D%A2%E9%83%BD%E4%B8%8D%E5%87%BA%E9%94%99%EF%BC%9F)。
- **替换层决定证据范围。** 可以把 `page.route` 换成测试服务或 Mock Service Worker。保留页面的路由实现，才测得到排序和 Back 怎样改变历史；接实际 API，才能检查真实服务是否遵循约定。

### URL 和 DOM 断言证明不了什么

每种断言只证明它观察到的那一层：

- **地址与滚动位置。** `#summary` 指向 `h1#summary`，浏览器保留这个片段，它不会随 HTTP 请求发送。本例给 API 的排序值来自 `sort` 查询参数。若还要求页面滚到摘要标题，要单独检查标题相对视口的位置。参见 [URL 各部分怎样影响导航](#7.%20%E5%9C%B0%E5%9D%80%E5%8F%98%E4%BA%86%EF%BC%8C%E6%B5%8F%E8%A7%88%E5%99%A8%E4%BB%80%E4%B9%88%E6%97%B6%E5%80%99%E5%8A%A0%E8%BD%BD%E6%96%B0%E6%96%87%E6%A1%A3%EF%BC%8C%E7%95%8C%E9%9D%A2%E7%8A%B6%E6%80%81%E4%BD%95%E6%97%B6%E8%AF%A5%E5%86%99%E8%BF%9B%20URL%EF%BC%9F)。
- **控件语义与实际读屏。** `getByRole` 根据页面中的角色与可访问名称匹配按钮。要确认某款读屏软件实际怎样播报，还要用它验证。
- **页面与服务。** 拦截过的 API 证明的是给定响应时页面的表现。真实服务要由服务端测试或接实际 API 的测试来验证。

### 交付检查：测将要发布的那份产物

在开发服务器走通的排序流程，换成构建产物后也可能因为公开路径、chunk 加载或路由回退而失败。交付时先构建，再按计划部署的路径提供这组文件，用浏览器复跑关键操作。

~~~text
typecheck -> unit/component tests -> production build
  -> serve that build -> critical browser journey
  -> promote the same artifact
~~~

几个要点：

- **从深链开始。** 用接近生产的服务器，在全新的浏览器上下文里直接打开 `/reports/42?sort=recent#summary`，再跑排序和 Back。保留 API 替身时，只能确认这套部署路径下的前端行为。要验证生产缓存时，用没有 `page.route` 拦截的用例。
- **部署配置不同就另测。** 目标环境若使用另一个 base 路径、不同的单页应用（SPA）回退规则、真实 API 代理或 Service Worker，要在相应的 base 路径和服务器配置下再冷开深链和刷新，并按发布风险决定是否接真实 API。
- **跨版本检查旧页面。** 按[发布章的 v41/v42 案例](#%E5%8F%91%E5%B8%83%E6%97%B6%E5%85%88%E4%B8%8A%E4%BC%A0%E4%BB%80%E4%B9%88%E3%80%81%E5%90%8E%E5%88%87%E6%8D%A2%E4%BB%80%E4%B9%88%EF%BC%8C%E6%97%A7%E6%96%87%E4%BB%B6%E7%95%99%E5%A4%9A%E4%B9%85%EF%BC%9F)在没有旧编辑器副本的浏览器上下文里打开 v41 标签页，部署 v42 后才第一次点编辑。检查旧的 JavaScript URL 返回 200 且抽屉实际打开，另测资源目录中缺失的文件返回 404。
- **晋级同一份产物。** 发布时晋级通过检查的那一份构建产物，而不是重新构建；重新构建可能部署出另一份代码。
- **把 source map 和产物版本配对。** 核对错误收集工具可以映回这份代码，并按[构建章的 source map 检查](#source%20map%20%E6%80%8E%E6%A0%B7%E6%8A%8A%E6%8A%A5%E9%94%99%E6%98%A0%E5%9B%9E%E6%BA%90%E7%A0%81%EF%BC%8C%E5%8F%88%E4%BC%9A%E6%9A%B4%E9%9C%B2%E4%BB%80%E4%B9%88%EF%BC%9F)控制映射文件的访问范围。

> [!info] Vite 的本地预览（Vite 8.3.8，核对于 2026-11-12）
> `vite preview` 可以在本地预览刚构建的 `dist`，适合做上面的冷开检查，但官方不把它定位为生产服务器。

产物晋级、运行时配置和发布门禁的通用做法见[已验证的产物怎样原样晋级到生产？](../../engineering-foundations/practice/build-once-promote-by-digest.md)。

### 分好层之后，组件层的异步断言怎样写

浏览器用例已经给出了排序成功后的观察点。为了单独验证等待和失败，下一章从同一页面抽出列表组件，把报表读取函数作为可控依赖。在请求未返回时先断言旧行与等待提示，再分别让它成功或失败。见[异步代码和外部依赖怎样测才可信？](#54.%20%E5%BC%82%E6%AD%A5%E4%BB%A3%E7%A0%81%E5%92%8C%E5%A4%96%E9%83%A8%E4%BE%9D%E8%B5%96%E6%80%8E%E6%A0%B7%E6%B5%8B%E6%89%8D%E5%8F%AF%E4%BF%A1%EF%BC%9F)。

> [!info]- 来源
> - 测试边界与按角色查询（“组件测试”一节）：React Testing Library 16.3.3（[npm](https://www.npmjs.com/package/@testing-library/react)）；查询变体的契约与 `pressed` 等状态选项：[ByRole](https://testing-library.com/docs/queries/byrole/)、[About Queries](https://testing-library.com/docs/queries/about/)；`findBy` 重试到唯一元素出现或超时：[Async Methods](https://testing-library.com/docs/dom-testing-library/api-async/)及 [DOM Testing Library `makeFindQuery`](https://github.com/testing-library/dom-testing-library/blob/main/src/query-helpers.ts)。`renderHook` 与 `act`：[API](https://testing-library.com/docs/react-testing-library/api/)。
> - `user-event` 的用户交互模型：user-event 14.6.10（[npm](https://www.npmjs.com/package/@testing-library/user-event)），[Introduction](https://testing-library.com/docs/user-event/intro/)，核对于 2026-11-12。
> - Playwright 断言、URL 谓词路由、`route.fulfill`、路由禁用 HTTP 缓存、Service Worker 边界与 `serviceWorkers` 配置（“浏览器测试”“page.route 拦得到什么”两节）：Playwright 1.65.0（[npm](https://www.npmjs.com/package/@playwright/test)），[Assertions](https://playwright.dev/docs/test-assertions)、[Page route](https://playwright.dev/docs/api/class-page#page-route)、[Network](https://playwright.dev/docs/network)、[Configuration (use)](https://playwright.dev/docs/test-use-options)，核对于 2026-11-12。
> - 用测试服务器启动构建产物：[Playwright webServer](https://playwright.dev/docs/test-webserver)，核对于 2026-11-12。
> - `vite preview` 用于本地预览、不是生产服务器：Vite 8.3.8（[npm](https://www.npmjs.com/package/vite)），[Vite CLI](https://vite.dev/guide/cli.html#vite-preview)、[Static deployment](https://vite.dev/guide/static-deploy.html)，核对于 2026-11-12。
## 54. 异步代码和外部依赖怎样测才可信？

上一章在浏览器里观察了排序成功后的结果。要单独验证请求等待和失败，需要让测试控制返回时机。测试先让读取函数保持未完成，看到等待提示以后再决定成功还是失败，最后等 React 把结果提交到 DOM 再断言。下文以 Jest 30.5 与 React Testing Library (RTL) 16.3 跟踪这个过程。

### 要证明的三个结果

把报表页的排序按钮和列表抽成 `ReportPanel`。初始数据显示 `r-104`（May report）和 `r-103`（April report）。点击“最早优先”（`Oldest first`）时，组件调用通过 prop (属性)传入的 `loadReports("oldest")`，等它返回新行。真实页面的读取函数会调用 API，组件测试可以用替身决定这个 Promise 怎样结算。

1. **等待中**：出现 `role="status"` 的等待提示，May、April 旧行仍在。
2. **成功**：行序变为 April、May，等待提示消失，`Oldest first` 变为按下状态（`aria-pressed="true"`）。
3. **失败**：出现 `role="alert"` 的错误提示，旧行保留，等待提示消失。

`loadReports` 的调用记录只说明组件向依赖要了什么。等待提示、行文字和按钮状态要从 DOM 上观察。地址与 Back 由[前一章的浏览器测试](#%E6%B5%8F%E8%A7%88%E5%99%A8%E6%B5%8B%E8%AF%95%EF%BC%9A%E8%B5%B0%E4%B8%80%E9%81%8D%E7%9C%9F%E5%AE%9E%E7%9A%84%20URL%20%E4%B8%8E%20Back)检查。

### Mock 停在真实依赖边界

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
> 原生 ESM 中静态 `import` 总是先于模块体执行（ESM 的加载与链接见[import 写下后，谁负责找到、链接和执行文件？](#31.%20import%20%E5%86%99%E4%B8%8B%E5%90%8E%EF%BC%8C%E8%B0%81%E8%B4%9F%E8%B4%A3%E6%89%BE%E5%88%B0%E3%80%81%E9%93%BE%E6%8E%A5%E5%92%8C%E6%89%A7%E8%A1%8C%E6%96%87%E4%BB%B6%EF%BC%9F)），无法提升。做法是先用 `unstable_mockModule` 登记工厂函数，再用动态 `import()` 加载被测模块：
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

### 假时钟：由测试决定请求何时返回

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
- **推进时用异步版本。** 计时器回调兑现 Promise 后，后续的 `then` 回调和 `await` 续跑在微任务里执行（时机见[事件循环怎样安排任务、微任务和渲染？](#2.%20%E4%BA%8B%E4%BB%B6%E5%BE%AA%E7%8E%AF%E6%80%8E%E6%A0%B7%E5%AE%89%E6%8E%92%E4%BB%BB%E5%8A%A1%E3%80%81%E5%BE%AE%E4%BB%BB%E5%8A%A1%E5%92%8C%E6%B8%B2%E6%9F%93%EF%BC%9F)）。`jest.advanceTimersByTimeAsync` 会让已排入的 Promise 回调有机会在推进过程中执行；同步的 `advanceTimersByTime` 不会等它们。异步计时器 API 只在现代假时钟下可用，旧式（legacy）假时钟不支持。

若用例只需立即成功，用 `mockResolvedValue` 就能提供数据；防抖或加载延迟之类的行为才需要为等待指定时间。

### act：等 React 把更新提交到 DOM

计时器兑现 Promise 后，`setRows`、`setSort` 和 `setLoading(false)` 会排入更新。把推进时钟放进 `await act(async () => …)`，是为了等 React 提交这些更新后再同步查询 DOM。render 与 commit 的分工见[React 怎样把一次用户操作变成界面更新？](#37.%20React%20%E6%80%8E%E6%A0%B7%E6%8A%8A%E4%B8%80%E6%AC%A1%E7%94%A8%E6%88%B7%E6%93%8D%E4%BD%9C%E5%8F%98%E6%88%90%E7%95%8C%E9%9D%A2%E6%9B%B4%E6%96%B0%EF%BC%9F)。

本例直接 `await user.click(…)`，RTL 会为普通的渲染和交互处理 `act` 边界。测试主动推进计时器，或直接调用会改状态的回调时，要为这次更新显式使用 `act`。

**等待异步出现的元素用 `findBy`，等待整条断言成立用 `waitFor`。** 失败用例里错误提示要等 Promise 拒绝后才出现，所以用 `await screen.findByRole("alert")`。如果需要反复重试的是一整条断言，用 `waitFor`，它有两条约束：

- 回调在条件未满足时必须**抛出**断言错误；返回 `false` 不会触发重试。
- 不要把点击等副作用放进回调，因为回调会被重复执行。

**本例只定义了一次一个请求。** 按钮在 `loading` 时禁用，所以不会出现两个请求同时在途。产品若允许连续切换或重试，还要另测请求乱序返回时，迟到的旧响应不会覆盖新结果；按身份丢弃过期结果的机制见[服务端数据怎样缓存、刷新和乐观更新，迟到的响应又归谁？](#42.%20%E6%9C%8D%E5%8A%A1%E7%AB%AF%E6%95%B0%E6%8D%AE%E6%80%8E%E6%A0%B7%E7%BC%93%E5%AD%98%E3%80%81%E5%88%B7%E6%96%B0%E5%92%8C%E4%B9%90%E8%A7%82%E6%9B%B4%E6%96%B0%EF%BC%8C%E8%BF%9F%E5%88%B0%E7%9A%84%E5%93%8D%E5%BA%94%E5%8F%88%E5%BD%92%E8%B0%81%EF%BC%9F)。

### 测试必须等到断言执行完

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

### 测试文件要先被发现

测试运行器先按配置找到测试文件，再载入并执行其中注册的用例。若新增文件漏在收集范围之外，其他用例依然可能全绿，新增的 `test()` 根本没有执行机会。

> [!info] Jest 30.5 的发现规则
> 默认配置下，`ReportPanel.test.tsx`、`ReportPanel.spec.tsx` 或 `__tests__/ReportPanel.tsx` 都会被收集；放在别处的普通组件文件 `ReportPanel.tsx`，不会因为里面写了 `test()` 就成为测试文件。
>
> 项目可以用 `testMatch`（glob 模式）或 `testRegex`（正则）改变规则，两者不能同时设置；根目录、忽略规则和命令行筛选也会影响实际运行集合。找不到测试时，先用 `jest --listTests` 看实际收集到的列表。

测试出现在收集列表里之后，若仍无法运行，接着查失败发生在转换 TSX 时，还是在渲染组件时。

### 运行环境：DOM 和 JSX 不是默认就有的

测试在 Node 里运行。`Unexpected token` 指向 JSX 时，先查转换器；`document is not defined` 则先查是否启用了模拟浏览器 DOM 的测试环境。示例还依赖 RTL 在每个用例后卸载上一个组件。

> [!info] 本章实例的环境前提（Jest 30.5.2、jest-environment-jsdom 30.5.2）
> - **DOM**：Jest 默认的 `node` 环境没有 DOM。要单独安装 `jest-environment-jsdom`，并设置 `testEnvironment: "jsdom"`。
> - **TSX**：要配置 TypeScript/JSX 转换器。本例用 Babel 的 `@babel/preset-react` 自动 JSX 运行时（automatic runtime），所以组件文件不需要导入 `React`；若用传统运行时（classic runtime），生成 `React.createElement` 的模块必须导入 `React`。
> - **自动清理**：RTL 会在检测到全局 `afterEach` 时自动注册 `cleanup`，卸载上一个测试渲染的组件。这依赖 Jest 默认的 `injectGlobals: true`；测试代码里的 `expect`、`jest`、`test` 等则从 `@jest/globals` 显式导入。关掉全局注入时，要自己在 `afterEach` 里调用 `cleanup`。

### 断言按数据结构和观察方式选

| 断言 | 适合检查 |
|---|---|
| `toBe(value)` | 原始值或同一引用，按 `Object.is` 比较（三种相等规则见[JavaScript 的值有哪些类型，“相等”又有几种？](#18.%20JavaScript%20%E7%9A%84%E5%80%BC%E6%9C%89%E5%93%AA%E4%BA%9B%E7%B1%BB%E5%9E%8B%EF%BC%8C%E2%80%9C%E7%9B%B8%E7%AD%89%E2%80%9D%E5%8F%88%E6%9C%89%E5%87%A0%E7%A7%8D%EF%BC%9F)） |
| `toEqual(value)` | 数组和对象的递归值相等 |
| `toStrictEqual(value)` | 在 `toEqual` 之上，还区分缺失属性与值为 `undefined` 的属性等结构差异 |
| `toHaveBeenCalledWith(...args)` | Mock 在调用边界实际收到的参数 |
| `toThrow(error)` | 同步抛错；要传入函数本身，而不是已经执行的结果 |

`rowsText()` 每次都创建数组。用 `toEqual` 比较其中每项的文字和顺序，用 `toHaveBeenCalledWith("oldest")` 单独检查组件传给依赖的参数。

### 三种 Mock 清理不等价

Jest 提供三个全局清理方法，名字相近，清掉的东西不同：

| 方法 | 调用记录 | Mock 实现 | 被 `spyOn` / `replaceProperty` 改过的对象属性 |
|---|---|---|---|
| `jest.clearAllMocks()` | 清空（`calls`、`instances`、`contexts`、`results`） | 保留，包括一次性返回值设置 | 不恢复 |
| `jest.resetAllMocks()` | 清空 | 换成返回 `undefined` 的空函数 | 不恢复，属性仍指向 Mock |
| `jest.restoreAllMocks()` | 见下 | 见下 | 恢复为原方法或原值 |

`restoreAllMocks` 只对 `jest.spyOn` 和 `jest.replaceProperty` 生效。独立的 `jest.fn()` 和手动赋值上去的 Mock 不会自动还原，要自己恢复。另外，之前保存在变量里的 spy 仍是 Mock 引用；对象属性恢复成原方法后，不要再通过这个变量的调用记录推断原方法是否被调用。

清理范围要和建立范围配对。`beforeAll` / `afterAll` 管整组共享的资源，`beforeEach` / `afterEach` 管每个用例的假时钟、spy (调用监视)和 DOM。上例每次新建 `jest.fn`，所以不用清除共用 Mock 的记录；在 `afterEach` 中先运行待执行的假计时器，再恢复真实时钟，RTL 则负责卸载组件。

### 覆盖率只说明代码执行过

Jest 的 `--coverage` 报告哪些行和分支执行过。执行过不等于被验证过：一个点击“最早优先”并推进时间、却不写任何断言的测试，同样能让成功分支全部算作“已覆盖”。May、April 的顺序、失败后旧行保留、Back 恢复地址，这些结论只能由对应的断言证明。覆盖率适合找出完全没有测试经过的分支，不适合当作正确性的证据。

### 测试证明了对，下一步证明够快

这组测试验证了等待和结果的内容。真实用户还会关心多久能看到反馈、多久能看到新行。下一章先分开这两个时间点，再把同一个排序动作放进 50,000 条合成记录的本地实验，隔离主线程上的计算和呈现成本。见[用户觉得慢时，怎样从指标走到证据？](#55.%20%E7%94%A8%E6%88%B7%E8%A7%89%E5%BE%97%E6%85%A2%E6%97%B6%EF%BC%8C%E6%80%8E%E6%A0%B7%E4%BB%8E%E6%8C%87%E6%A0%87%E8%B5%B0%E5%88%B0%E8%AF%81%E6%8D%AE%EF%BC%9F)。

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
## 55. 用户觉得慢时，怎样从指标走到证据？

测试已经能检查报表排序后的行序，用户仍可能抱怨页面开得慢，或者点了按钮很久才有反馈。前者要沿页面加载查，后者要录下那次操作。先用真实访问的数据挑出要查的路径，再在能重复输入和动作的环境里找出最占时间的阶段，用同一条件复测改动。

### 报表页上的两句抱怨，各指向哪条路径？

沿用报表页 `/reports/42?sort=recent#summary`。从打开地址到看见报表，是加载路径。点“最早优先”之后，可以继续观察两个时点：第一次有可见反馈，例如出现“正在排序”，以及最终看到 April、May 的新行序。网络请求未完成时，页面也可以先给反馈。

测试章由服务端返回排好序的两行。为了把网络等待和浏览器计算分开，本章的排序实验沿用同一个点击动作，把 **50,000 条合成记录**先放到浏览器里，再在客户端排序。这个规模用于放大重复的日期解析。下文的仪表板数字也只用来说明怎样选择复现路径。

### 三项核心指标各量用户的哪种感受？

Core Web Vitals (核心网页指标)分别量主要内容何时出现、操作后多久有机会看到下一帧，以及内容在屏幕上意外移动的程度。先把反馈对应到一个指标，再用阈值判断这组访问是否值得进一步调查。

| 指标 | 量什么 | 良好 | 需改进 | 差 |
|---|---|---:|---:|---:|
| Largest Contentful Paint (LCP，最大内容绘制) | 从导航到视口里最大的合格内容绘制，近似主要内容何时可见 | ≤ 2.5 秒 | > 2.5 秒且 ≤ 4 秒 | > 4 秒 |
| Interaction to Next Paint (INP，交互到下一次绘制) | 一次访问中代表性的慢交互，从输入到下一帧的延迟 | ≤ 200 毫秒 | > 200 毫秒且 ≤ 500 毫秒 | > 500 毫秒 |
| Cumulative Layout Shift (CLS，累积布局偏移) | 页面内容意外移动有多严重，按视口受影响范围与移动距离计分 | ≤ 0.1 | > 0.1 且 ≤ 0.25 | > 0.25 |

INP 的截止点是下一帧。若第一帧已经显示等待提示，最终结果仍可能在网络响应之后才出现。反过来，如果点击回调刚改完提示文字，就继续在主线程同步排序，浏览器要等回调交还主线程才有机会绘制。要让反馈先出现，就要给提示一次渲染机会。事件回调和渲染时机见[事件循环怎样安排任务、微任务和渲染？](#2.%20%E4%BA%8B%E4%BB%B6%E5%BE%AA%E7%8E%AF%E6%80%8E%E6%A0%B7%E5%AE%89%E6%8E%92%E4%BB%BB%E5%8A%A1%E3%80%81%E5%BE%AE%E4%BB%BB%E5%8A%A1%E5%92%8C%E6%B8%B2%E6%9F%93%EF%BC%9F)。

### 阈值按什么口径统计？

先为每次访问算一个指标值，再把访问按设备分组。两次取值的对象不同，读 INP 和 CLS 时尤其要分清。

- **单次访问的 INP。** 从点击、触屏点按和按键中找代表性的慢交互。每满 50 次，就从慢到快略去一个值，再取余下最慢的。例如 1 至 49 次直接取最慢，50 至 99 次就取第二慢。纯阅读或只滚动的访问可能没有 INP，汇总时把它视作缺失。
- **单次访问的 CLS。** 把接连发生的布局偏移放进 session window (会话窗口)，相邻两次偏移间隔小于 1 秒，窗口最长 5 秒。取累计分数最大的窗口。点击、触屏点按或按键后 500 毫秒以内的偏移按近期输入排除；连续滚动不适用这条规则，较晚才出现的异步位移仍可能计入。
- **一组访问的 p75。** 移动端和桌面端分别取现场样本的第 75 百分位，再对照阈值。若移动端 INP 的 p75 达标，表示该组有 INP 样本的访问中，至少四分之三不高于目标。

### 现场数据和实验室数据各回答什么？

field data (现场数据)来自真实访问，包含用户设备、网络、缓存和操作路径的差异，回答“多少用户、在哪里遇到问题”。lab data (实验室数据)在指定环境里运行，适合重复动作、检查主线程和比较改动，回答“这项改动在这个环境里有没有效”。一次实验室录制的数字不是用户分布。

要知道报表具体哪个动作慢，选择能保留操作类型的数据源。

- **Real User Monitoring (RUM，真实用户监测)。** 自己采集，可以保留页面路径、查询参数、版本、设备组、操作类型，并把 INP 归因到具体按钮。它还能按版本分组，在同一时间比较灰度版和对照版。
- **Chrome User Experience Report (CrUX，Chrome 用户体验报告)。** 适合看公开页面或整个来源的总体分布，但维度少：它去掉查询参数和片段，`/reports/42?sort=recent#summary` 归到 `/reports/42`；CrUX API 可按页面或来源、设备类型查询，日常结果是 28 天滚动汇总，没有应用部署版本这一维度。相邻窗口互相重叠，不能当作精确的发布前后对照。

> [!example] 合成仪表板：从分布选出要复现的动作
> 假设一个纯教学用的 RUM 仪表板显示：`/reports/42?sort=recent` 的移动端 INP p75 为 430 毫秒，桌面端为 170 毫秒；LCP 和 CLS 的 p75 都在良好范围内。430 毫秒落在“需改进”区间（高于 200、至多 500），170 毫秒良好。它只说明移动端的交互响应值得调查，不能证明排序就是根因。若 RUM 已把慢 INP 归因到“最早优先”这次点击，复现路径就选定了：移动端设备组、这个页面、这个按钮。

比较版本效果时，优先用同一时间的灰度/对照分组；只能前后比较时，至少选时长和星期分布相近的窗口，并检查设备、操作和加载状态的组成有没有变。

实验室里，Chrome DevTools (Chrome 开发者工具)的 Performance 面板可以单独录制导航或一次运行时点击：Interactions 轨道标出这次交互的三段延迟，Main 轨道显示对应的 JavaScript 调用、框架工作和浏览器任务。只跑一次 Lighthouse 页面加载、没有执行点击，就没有观察到这次排序交互。

Lighthouse 报告的 Total Blocking Time (TBT，总阻塞时间)只提供主线程忙碌的线索。它把 First Contentful Paint (FCP，首次内容绘制)之后一段窗口内、每个超过 50 毫秒的主线程长任务中超出 50 毫秒的部分相加。默认页面加载窗口通常到 Time to Interactive (TTI，可交互时间)为止。例如窗口内有 120 毫秒和 70 毫秒两个长任务，TBT 是 `70 + 20 = 90` 毫秒。它提示“用户此时点击可能要等”，真实点击何时发生还要看现场数据。

### 一次慢交互怎样拆成三段？

INP 不是某个事件处理器的耗时。一次触屏点击会产生 `pointerdown`、`pointerup`、`click` 等多个 Event Timing (事件计时)条目，浏览器用同一个 `interactionId` 把它们关联起来，交互延迟取这些条目里最长的 `duration`。

例如手指在 0 ms 按下，`pointerdown` 条目持续 80 ms；到 288 ms 抬起时，`pointerup` 和 `click` 条目各持续 40 ms。交互延迟取最长的 80 ms。若从第一次按下算到最后一个条目结束，会得到 `288 + 40 = 328 ms`，其中还包含手指在屏幕上按住的时间。

先用一个事件条目理解三段的起止点。这样看到主线程上的一块工作，就能先按时间位置归类，再追具体调用。

| 阶段 | 起止点 | 排查方向 |
|---|---|---|
| input delay (输入延迟) | 输入发生，到事件处理开始 | 此前的长任务、脚本执行或其他主线程占用 |
| processing duration (处理时长) | 事件处理开始，到处理结束 | 排序、筛选、组件计算、同步布局读取或监听器工作 |
| presentation delay (呈现延迟) | 处理结束，到下一帧可呈现 | 后续主线程任务、样式计算、布局、绘制和帧提交 |

> [!example] 合成时间线：同步布局算在哪一段
> 另取一次只有一个回调的合成点击，说明同样是布局工作，为什么可能出现在不同阶段。图左标了四个时点：0 ms 输入、90 ms 开始处理、195 ms 回调返回、230 ms 下一帧可呈现。相减得到三段 `90 / 105 / 35 ms`。图中 105 到 190 ms 的同步布局被包在回调内，所以这 85 ms 算在第二段。若布局发生在这次回调返回之后、下一帧之前，就算在第三段。
>
> ![从 0 ms 输入开始到 230 ms 下一帧可呈现；回调内的 85 ms 同步布局属于处理时长](../../frontend/delivery/resources/interaction-latency-phase-example.svg)

回调、微任务和下一次渲染机会的先后，见[事件循环怎样安排任务、微任务和渲染？](#2.%20%E4%BA%8B%E4%BB%B6%E5%BE%AA%E7%8E%AF%E6%80%8E%E6%A0%B7%E5%AE%89%E6%8E%92%E4%BB%BB%E5%8A%A1%E3%80%81%E5%BE%AE%E4%BB%BB%E5%8A%A1%E5%92%8C%E6%B8%B2%E6%9F%93%EF%BC%9F)。处理器里读几何值为什么会触发同步布局、怎样把读写分批，见[DOM 改动后浏览器重做了什么，读几何值为什么会卡住脚本？](#5.%20DOM%20%E6%94%B9%E5%8A%A8%E5%90%8E%E6%B5%8F%E8%A7%88%E5%99%A8%E9%87%8D%E5%81%9A%E4%BA%86%E4%BB%80%E4%B9%88%EF%BC%8C%E8%AF%BB%E5%87%A0%E4%BD%95%E5%80%BC%E4%B8%BA%E4%BB%80%E4%B9%88%E4%BC%9A%E5%8D%A1%E4%BD%8F%E8%84%9A%E6%9C%AC%EF%BC%9F)。

> [!info]- 实例：web-vitals 库怎样把三段对到同一帧（读取主分支实现，核对于 2026-11-13）
> 单一事件可以直接按该条目分三段。若同一次点击的 `pointerup` 和 `click` 在一帧内先后处理，只看 `pointerup`，就可能把随后运行的 `click` 处理器算进呈现延迟。
>
> 多个条目可能落在不同的帧。web-vitals 按估算呈现时点 `startTime + duration` 分组，相差不超过 8 毫秒的条目视为同一帧的候选；输入延迟和处理时长取这个帧组的处理边界，再按最长条目的起点和时长夹取。最长时长并列且起点相同时，库会保留这些并列条目参与归因，但不会把不同帧之间的等待并入处理时间。事件时长按约 8 毫秒的粒度量化，所以三段是定位主导阶段的估计值，不要按小数位理解成精确帧时间。

### 从症状到证据，先看哪一段？

| 用户反馈 | 先看哪段证据 | 证据支持时，再检查什么 |
|---|---|---|
| 主要内容迟迟不出现 | 本次实际的 LCP 元素；首字节、资源发现、下载、绘制四段 | LCP 图片是否发现太晚或被延迟加载；服务器响应或关键资源是否迟到（见下一节） |
| 点击后很久才开始处理 | 输入延迟，以及点击之前的 Main 轨道 | 阻塞任务来自应用脚本、第三方脚本还是先前的交互；若是路由脚本的解析和执行，检查[构建分块](#50.%20%E6%9E%84%E5%BB%BA%E5%99%A8%E6%80%8E%E6%A0%B7%E6%8A%8A%E6%BA%90%E7%A0%81%E5%8F%98%E6%88%90%E5%8F%AF%E9%83%A8%E7%BD%B2%E7%9A%84%E6%96%87%E4%BB%B6%EF%BC%9F) |
| 回调内耗时很长 | 处理时长和事件调用栈 | 排序、筛选、重复解析或框架计算是否占主导。沿轨迹确认是 React render 时，再打开 React Profiler |
| 回调已结束，下一帧仍迟 | 呈现延迟，以及其后的样式、布局、绘制轨迹 | 是否有实际可避免的 DOM、样式或同步布局工作 |
| 等待提示很快出现，新行却很久才到 | 点击后请求的时序，以及响应到更新列表的时间 | 响应是否太慢，还是收到数据后才被计算或渲染拖住 |
| 图片或异步内容出现时页面跳动 | Layout shifts 轨道和偏移发生的时刻 | 内容空间是否预留；偏移是否由用户操作触发、是否真属意外 |
| 按钮已看见但点不动 | 主线程是否阻塞、按钮处理器何时注册 | 可见时点与脚本就绪是否错开，见[打开一个 URL 后，页面怎样变得可见又可交互？](#1.%20%E6%89%93%E5%BC%80%E4%B8%80%E4%B8%AA%20URL%20%E5%90%8E%EF%BC%8C%E9%A1%B5%E9%9D%A2%E6%80%8E%E6%A0%B7%E5%8F%98%E5%BE%97%E5%8F%AF%E8%A7%81%E5%8F%88%E5%8F%AF%E4%BA%A4%E4%BA%92%EF%BC%9F) |

用这张表时有三条纪律：

- **录对动作。** 对“开得慢”录制导航，看 LCP 候选和资源瀑布；对“点击没反应”在相同页面状态下真的去点按钮。不要用导航总耗时推断点击成本，也不要因为按钮已绘制就假定处理器已可用。
- **看到 Layout 或 Paint 不等于找到缺陷。** 沿调用关系找出真正占时的那段工作。
- **一次轨迹只解释当前条件。** 它对应当前浏览器、设备模拟、缓存和数据；要说明多少用户受影响，回到相同设备组的现场分布。

报表行数变多时，网络传输、客户端筛选和排序、同时挂载的行与 DOM 布局是三类成本，要分开测；它们各由什么手段处理，见[长列表的成本在哪里，分页和虚拟化各省掉什么？](#58.%20%E9%95%BF%E5%88%97%E8%A1%A8%E7%9A%84%E6%88%90%E6%9C%AC%E5%9C%A8%E5%93%AA%E9%87%8C%EF%BC%8C%E5%88%86%E9%A1%B5%E5%92%8C%E8%99%9A%E6%8B%9F%E5%8C%96%E5%90%84%E7%9C%81%E6%8E%89%E4%BB%80%E4%B9%88%EF%BC%9F)。

### 主要内容迟到时，怎样沿 LCP 分段处理？

先确认 DevTools 标出的 LCP 元素。若报表摘要的图是候选，就在网络瀑布中找它对应的请求。沿时间轴依次看导航开始到收到 HTML 首字节、首字节到图片开始加载、图片下载，以及图片加载完到实际绘制。若候选是用系统字体绘制的文字，没有单独要加载的 LCP 资源，中间两段为零，仍可查首字节和绘制等待。

按占时的那段处置：

- **首字节晚。** 先看导航的网络时序，区分重定向、连接和服务器响应。缓存可能影响这段，也可能影响图片的下载。
- **图片请求发起晚。** 查 LCP 图片是否被设为延迟加载，或是否要先下载 CSS 才能发现它。前者要调整加载时机；后者可以评估内联依赖的少量首屏样式，代价是增加 HTML 大小和失去那部分样式的独立缓存。见[图片加载时机与优先级](#6.%20%E5%9B%BE%E7%89%87%E5%92%8C%E9%9F%B3%E8%A7%86%E9%A2%91%E8%AF%A5%E6%80%8E%E6%A0%B7%E5%86%99%E8%AF%AD%E4%B9%89%E3%80%81%E5%AE%9A%E5%9C%B0%E5%9D%80%E3%80%81%E9%80%89%E6%96%87%E4%BB%B6%E5%92%8C%E5%AE%9A%E5%8A%A0%E8%BD%BD%E6%97%B6%E6%9C%BA%EF%BC%9F)。
- **下载本身耗时。** 查实际资源大小，以及是否有非关键资源抢占了同一时间的加载。图片宽高主要用于预留布局空间，能解决的是位移问题。
- **下载完还没画。** 沿 Main 轨道查是否在等样式或脚本。若内容要等客户端生成，服务端渲染或静态输出能让它早些进入 HTML，仍需复测实际绘制时点。

首字节和资源下载两段受缓存影响，静态资源的缓存规则见[发布新版本时，怎样让缓存和还开着的旧页面都不出错？](#51.%20%E5%8F%91%E5%B8%83%E6%96%B0%E7%89%88%E6%9C%AC%E6%97%B6%EF%BC%8C%E6%80%8E%E6%A0%B7%E8%AE%A9%E7%BC%93%E5%AD%98%E5%92%8C%E8%BF%98%E5%BC%80%E7%9D%80%E7%9A%84%E6%97%A7%E9%A1%B5%E9%9D%A2%E9%83%BD%E4%B8%8D%E5%87%BA%E9%94%99%EF%BC%9F)。

### 加载过程中的里程碑各自不能证明什么？

这些时间点可以补充导航诊断，但没有一个单独代表“页面已可用”：

| 时间点 | 可用于观察 | 不能单独证明 |
|---|---|---|
| Time to First Byte (TTFB，首字节时间) | 导航开始到收到第一个响应字节，含重定向、连接、服务器处理 | HTML 已接收完、应用已执行或内容已绘制 |
| FCP | 第一次有文本、图片等内容绘制 | 主要内容已出现，或按钮已能响应 |
| `DOMContentLoaded`（DCL） | HTML 解析结束、defer 脚本执行完 | 图片等资源已加载，或应用的异步初始化、请求已完成 |
| `load` | 会延迟该事件的文档资源已加载完 | 用户何时看到有用内容，或交互何时有反馈 |

DCL 和 `load` 各自等待什么、模块脚本的顶层 `await` 和后续请求为什么可以在 DCL 之后继续，见[打开一个 URL 后，页面怎样变得可见又可交互？](#1.%20%E6%89%93%E5%BC%80%E4%B8%80%E4%B8%AA%20URL%20%E5%90%8E%EF%BC%8C%E9%A1%B5%E9%9D%A2%E6%80%8E%E6%A0%B7%E5%8F%98%E5%BE%97%E5%8F%AF%E8%A7%81%E5%8F%88%E5%8F%AF%E4%BA%A4%E4%BA%92%EF%BC%9F)。FCP、TTFB、TBT 可在各自范围内补充导航诊断。用这些里程碑定位导航阶段，再回到真实 LCP 元素和资源时序。

### 50,000 行排序实验：慢在哪里，怎样修？

回到交互路径。受控复现从同一组 50,000 条合成记录开始，每条的 `createdAt` 是带 `Z` 的 UTC ISO 8601 字符串。首屏显示按日期从新到旧的 50 行；点“最早优先”后，处理器复制数组、按日期升序排序，再生成前 50 行的 HTML 字符串并用 `innerHTML` 同步写入。只写 50 行，是为了不把大量 DOM 的成本混进排序计算。

主线程轨迹把时间集中在排序处理器里。旧比较器每比较两行，就对两边的日期各调用一次 `Date.parse`。同一行可能与很多行比较，解析也就反复执行。这一次点击的计数是 1,293,094 次解析，对应 646,547 次比较。

修法是把解析移出比较器：数据准备时把每条记录复制一份并加上毫秒字段，只解析一次；点击时只比较数值。

~~~javascript
const normalized = source.map(report => ({
  ...report,
  createdAtMs: Date.parse(report.createdAt)
}));

const oldestFirst = normalized
  .slice()
  .sort((a, b) => a.createdAtMs - b.createdAtMs);
~~~

`Date.parse` 对这些 UTC 时间返回自 Unix 纪元起的毫秒数，2026 年 4 月 1 日的值小于 5 月 1 日，升序比较器 `a.createdAtMs - b.createdAtMs` 因此返回负数，把 4 月排在前面。`slice()` 让排序作用在副本上，避免 `sort()` 改写原数组。预处理不是免费的：它多存一个数值字段，并把解析成本移到初始化阶段。若日期本来就是数值、只排序一次，或初始化变成了新瓶颈，它未必划算；按真实访问顺序决定由哪个阶段承担成本。

在这个浏览器和节流条件下（条件见下一节），结果如下：

| 同一排序交互 | 优化前 | 优化后 |
|---|---:|---:|
| 交互延迟 p75（同一 `interactionId` 最长 `duration`） | 832 毫秒 | 128 毫秒 |
| 监听器入口到结果记录的同步工作 p75 | 766.2 毫秒 | 70.6 毫秒 |
| 其中：数组复制与排序 p75 | 764.8 毫秒 | 69.2 毫秒 |
| 其中：生成 50 行标记并同步写入 DOM p75 | 1.7 毫秒 | 1.4 毫秒 |
| 点击内的 `Date.parse` 次数 | 1,293,094 次 | 0 次 |
| 数据准备（复制记录并解析日期）p75 | 无此阶段 | 34.9 毫秒 |

九次测量按耗时从小到大排，最近秩法用 `⌈0.75 × 9⌉ = 7` 取第七个值。表格各行分别取各自的 p75，可能来自不同次点击，因此不能把它们当成同一条时间线相加。“生成 50 行”截至 `innerHTML` 赋值返回；这次轨迹里随后的 Layout、PrePaint、Paint 都在回调之后，计入呈现延迟。

下图对照每版交互延迟排第七的那次实际点击，看看缩短的时间主要来自哪一段。

![同一横轴上，优化前的三段为 1、762.3、68.7 ms，优化后为 1.5、76、50.5 ms，处理时长降幅最大](../../frontend/delivery/resources/report-sort-click-phases.svg)

总时长少了 704 ms，其中处理时长少了 686.3 ms，与主线程轨迹和解析次数吻合。也可用优化前的 1 ms 理解历史指标 First Input Delay (FID，首次输入延迟)为什么被 INP 取代。即使把这次点击当成首次输入，FID 也只会计入开始处理前的等待。

修复还要证明顺序没变。独立复算比较了修复前后全部 50,000 个 ID 的排序位置，结果完全一致，排序后前三个 ID 是 `18771, 37492, 6263`。这只覆盖这组固定输入；其他日期格式、无效值和同一时刻的并列，生产代码要按产品规则另行处理。

### 怎样复测，才能分别回答“修好了吗”和“用户受益了吗”？

受控比较固定了浏览器、视口、4 倍 CPU 节流、50,000 条输入和同一点击动作；每个版本先预热 2 次，再交替测量 9 次。Event Timing 原始条目全部保留，可以从每次记录重算最长条目和帧组三段；计时器分别记录数组复制与排序、标记生成与 DOM 写入、数据准备。这样的结果回答：“在这个 Chromium 和节流条件下，这项修复是否缩短了这个动作？”4 倍节流不是任何一种真实手机的性能画像，这组实验也没有测网络、导航、完整报表渲染、LCP 或 CLS。

实验重复的是一次点击。要确认上线后多少用户受益，需要按前面的版本对照规则，比较相同页面和设备组的现场 INP，同时复查排序结果和回退路径。若排序处理时长已经降下来、现场 INP 仍高，重新找出当前最慢的动作，再按轨迹查主导阶段。

### 算法已合理、计算仍占主线程时，还能做什么？

若输入规模和算法都已合理，纯计算仍是主线程上的长任务，有两类手段：

- **分块并让出主线程。** 计算仍然要做完，但每次只做一小段，留给输入和渲染在段间运行的机会。让出的方式与时机见[事件循环怎样安排任务、微任务和渲染？](#2.%20%E4%BA%8B%E4%BB%B6%E5%BE%AA%E7%8E%AF%E6%80%8E%E6%A0%B7%E5%AE%89%E6%8E%92%E4%BB%BB%E5%8A%A1%E3%80%81%E5%BE%AE%E4%BB%BB%E5%8A%A1%E5%92%8C%E6%B8%B2%E6%9F%93%EF%BC%9F)。
- **移到 Web Worker (网页工作线程)。** 把不依赖 DOM 的计算放到另一个线程，主线程空出来处理界面。Worker 不减少计算量；`postMessage()` 传对象通常要结构化复制，消息传递和结果提交的时间也要计入。结构化复制复制什么、`ArrayBuffer` 怎样转移，见[复制一个对象到底复制了什么？](#23.%20%E5%A4%8D%E5%88%B6%E4%B8%80%E4%B8%AA%E5%AF%B9%E8%B1%A1%E5%88%B0%E5%BA%95%E5%A4%8D%E5%88%B6%E4%BA%86%E4%BB%80%E4%B9%88%EF%BC%9F)。

排序例子已经用预处理消除了重复解析，应先复测这个更简单的改动，再决定是否值得引入额外线程。

### 处理时长降下来之后，下一步查哪里？

本次实验沿事件调用栈找到了重复的日期解析。另一条轨迹可能显示时间主要花在 React 计算组件上，这时继续[用 Profiler 找原因](#57.%20React%20%E6%B8%B2%E6%9F%93%E6%85%A2%E6%97%B6%EF%BC%8C%E5%85%88%E6%94%B9%E4%BB%80%E4%B9%88%EF%BC%9F)；若成本随同时挂载的行数增长，再看[长列表的成本在哪里，分页和虚拟化各省掉什么？](#58.%20%E9%95%BF%E5%88%97%E8%A1%A8%E7%9A%84%E6%88%90%E6%9C%AC%E5%9C%A8%E5%93%AA%E9%87%8C%EF%BC%8C%E5%88%86%E9%A1%B5%E5%92%8C%E8%99%9A%E6%8B%9F%E5%8C%96%E5%90%84%E7%9C%81%E6%8E%89%E4%BB%80%E4%B9%88%EF%BC%9F)。

现场统计还依赖浏览器能把样本送到收集端。接着读的[离页分析事件支线](#56.%20%E9%A1%B5%E9%9D%A2%E7%A6%BB%E5%BC%80%E6%97%B6%EF%BC%8C%E5%88%86%E6%9E%90%E4%BA%8B%E4%BB%B6%E6%80%8E%E6%A0%B7%E5%B0%BD%E5%8A%9B%E9%80%81%E5%87%BA%EF%BC%8C%E5%8F%88%E8%83%BD%E7%A1%AE%E8%AE%A4%E4%BB%80%E4%B9%88%EF%BC%9F)用报表的打开与排序事件，解释为什么客户端调用成功后，服务端仍可能看不到相应记录。

> [!info]- 来源（核对于 2026-11-13）
> - **三项核心指标、阈值、移动/桌面分组 p75：** [web.dev: Web Vitals](https://web.dev/articles/vitals)，2024-10-31 更新；阈值方法：[Defining the Core Web Vitals metrics thresholds](https://web.dev/articles/defining-core-web-vitals-thresholds)。
> - **LCP 候选与 2.5 秒目标：** [web.dev: LCP](https://web.dev/articles/lcp)，2025-09-04 更新；**CLS 偏移分数、会话窗口和近期输入排除：** [web.dev: CLS](https://web.dev/articles/cls)，“Layout shift score”与“What is CLS?”。
> - INP 与 FID 的口径差异、每 50 次交互忽略最慢一次以及交互的三个阶段见 [web.dev: INP](https://web.dev/articles/inp)，2025-09-02 更新，参见 “How is INP different from First Input Delay (FID)?” 与 “What's in an interaction?”。实验室应跟随现场数据选动作，见 [web.dev: Optimize INP](https://web.dev/articles/optimize-inp)，2025-09-02 更新。正文的 FID 对照用同一条排序轨迹推算。
> - **现场与实验室数据差异、TBT 观察不到用户何时交互：** [web.dev: Why lab and field data can be different](https://web.dev/articles/lab-and-field-data-differences)，INP 与 TBT 节；**TBT 计算：** [web.dev: TBT](https://web.dev/articles/tbt)，2025-10-15 更新。
> - **CrUX 去掉查询参数和片段：** [CrUX methodology](https://developer.chrome.com/docs/crux/methodology#page)；**CrUX API 的页面/来源、设备类型与 28 天滚动采集期：** [CrUX API](https://developer.chrome.com/docs/crux/api#collection-period)。
> - **DevTools 的 Main、Interactions、Layout shifts 轨道：** [Performance features reference](https://developer.chrome.com/docs/devtools/performance/reference)。
> - **`interactionId` 与 Event Timing 条目：** [W3C Event Timing API](https://www.w3.org/TR/2026/WD-event-timing-20261013/)，Working Draft，2026-10-13（工作草案，不是 Recommendation）。
> - **最长条目、8 毫秒帧组与并列处理（web-vitals 实例）：** [InteractionManager.ts](https://github.com/GoogleChrome/web-vitals/blob/main/src/lib/InteractionManager.ts)、[attribution/onINP.ts](https://github.com/GoogleChrome/web-vitals/blob/main/src/attribution/onINP.ts)，主分支。本章的实验脚本只复现“最长条目 + 同帧分组”这段测量，不是该库的完整 INP 实现。
> - **LCP 四段拆分、图片不延迟加载、尺寸与优先级：** [web.dev: Optimize LCP](https://web.dev/articles/optimize-lcp)，2025-03-31 更新，LCP breakdown 与图片优先级节。
> - **FCP、TTFB 与导航时间戳：** [web.dev: FCP](https://web.dev/articles/fcp)；[web.dev: TTFB](https://web.dev/articles/ttfb)，2025-11-18 更新；[W3C Navigation Timing Level 2](https://www.w3.org/TR/navigation-timing-2/)，Working Draft，2026-11-02。**DCL 与 `load`：** [WHATWG HTML，The end](https://html.spec.whatwg.org/multipage/parsing.html#the-end)，2026-11-12。**FID 由 INP 接替：** [web.dev: FID](https://web.dev/articles/fid)。
> - **让出主线程与 Web Worker：** [web.dev: Use web workers to run JavaScript off the browser's main thread](https://web.dev/articles/off-main-thread)。
> - **50,000 行排序实验：** 本地 Chromium、4 倍 CPU 节流、合成数据实测，协议见正文；合成仪表板数字为教学假设。
## 56. 页面离开时，分析事件怎样尽力送出，又能确认什么？

上一章用现场数据判断哪些操作慢。这样的数据先要从浏览器送到收集端。本章用两条更简单的 analytics event (分析事件)演示投递，分别记录打开报表和改变排序。这类统计可以容忍少量丢失。逐条立即发送会增加请求，等定时器批量发送又可能遇到用户先离开。下面跟着最后一批事件，从内存排队走到服务端，看看每一步留有什么证据。

案例仍从 `/reports/42?sort=recent#summary` 开始。用户点“最早优先”，地址变为 `?sort=oldest#summary`，随后在 10 秒定时器触发前点普通链接 `<a href="/help">帮助</a>`，进入新文档。报表页把 `report_opened` 和 `sort_changed` 两条事件留在内存，页面代号都是 `report_detail`。队列大小、批量和间隔是合成设计，文中实测使用 Chromium `157.0.8103.51` 和本地 Node HTTP 服务。

### 先限定采集什么、积压多少

收集端只需要知道哪种页面上发生了哪种操作。入队时先约束事件字段及其取值，再决定一批可以积压多久。

- **事件名与页面代号**只接受登记过的值：`report_opened`、`sort_changed`；`report_list`、`report_detail`。
- **每条事件只有四个字段**：事件 ID、名称、页面代号、时间戳。搜索框原文、完整 URL、用户令牌和身份字段都不进入载荷。
- **事件 ID 在入队时生成**，用 `crypto.randomUUID()` 得到 v4 UUID (通用唯一标识符)，原样放进载荷，供服务端识别同一事件的重复提交。该 API 需要安全上下文，例如 HTTPS 或本机 loopback。
- **用户退出可选采集时**，停止新入队，并清空内存里尚未发送的事件。已经交给浏览器的请求无法由这个开关撤回。

再给积压量设上界：

| 规则 | 值 | 作用 |
|---|---|---|
| 队列上限 | 200 条 | 满了丢最旧的一条，内存有界 |
| 分批门槛 | 50 条 | 积累到这个数就安排一次分批发送 |
| 定时发送 | 每 10 秒 | 不满 50 条也定期送出一批 |
| 每批请求体上限 | 8 KiB（UTF-8 编码后） | 只限条数限不住字节数，单独限制 |

每条事件字段固定、长度有界，所以任何一条单独成批都远小于 8 KiB。以后若加入自由文本字段，要重新检查字节上限，并决定超大的单条怎样处理。

案例里的队列这样变化：

| 时点 | 页面内存队列 | 接下来 |
|---|---|---|
| 打开 `/reports/42?sort=recent#summary` | `report_opened` | 尚未离开页面 |
| 点“最早优先” | `report_opened`、`sort_changed` | 第二条同样只有 ID、事件名、页面代号和时间戳，两条都还在内存 |
| 10 秒定时器前点“帮助” | 同上 | 文档变为 `hidden`，取出一批尝试发送 |

### 离页时，哪个事件还靠得住？

这两条事件原本要等下一次定时发送。若只在 `unload` 时补发，手机切到后台后可能直接结束进程，回调来不及运行。页面用 `visibilitychange` 观察可见性，变为 `hidden` 就把当时排队的一批先交出去。

- **`hidden` 不等于离开。** 它只表示页面变得不可见；切换标签页、应用进入后台时也会出现。在移动端，它往往是最后一个能可靠观察到的生命周期状态，进程之后可能被系统直接结束。
- **单页应用的路由切换通常不触发它。** 同一文档内改路由，文档仍然可见。产品若要在路由边界提交队列，应由路由层显式调用队列模块的分批函数，不能指望生命周期事件代劳。
- **`pagehide` 在浏览器隐藏当前文档以切走页面时触发。** 它的 `persisted` 为 `true` 时，页面可能进入 back/forward cache (前进/后退缓存，BFCache)，以后还有机会恢复。移动端切到后台后直接结束应用，有时也观察不到这个事件。[页面离开和返回时怎样处理通道](#%E9%A1%B5%E9%9D%A2%E7%A6%BB%E5%BC%80%E5%92%8C%E8%BF%94%E5%9B%9E%E6%97%B6%EF%BC%8C%E5%85%B3%E9%97%AD%E9%80%9A%E9%81%93%E5%B9%B6%E9%87%8D%E6%96%B0%E5%AF%B9%E8%B4%A6)

本例点“帮助”会切换文档，收到 `hidden` 后只尝试发送一批。如果积压超过一批，后续定时任务可能来不及运行。因此平时也按条数和时间阈值送出已积压的事件。

### 用哪条通道发出去？

普通 `fetch()` 可以在页面还运行时发送数据并读回响应。页面销毁后，尚未完成的普通请求可能被取消。离页发送要把这批数据交给能在发起它的页面销毁后继续尝试的通道。

**Beacon API (信标接口)的 `navigator.sendBeacon()`** 会安排一次 POST，并马上返回浏览器是否接受了排队。它自动使用 `keepalive`，页面不能给它自定义请求头或注册响应回调。规范要求文档变为 `hidden` 时安排立即传输已排队的信标；浏览器进程能否继续运行、请求能否到达仍是两回事。

**Fetch API 加 `keepalive: true`** 也可以让请求在发起页面销毁后继续处理。页面仍能运行时，调用者可以通过 Promise 读响应；离页的流程不能依赖这段页面代码还能运行，也要区分服务返回响应和事件真正写入。

本例统一使用同一套发送函数，平时批量和离页都先试 Beacon，接口不存在或拒绝排队时再试 keepalive Fetch。必须自定义请求头或方法时可直接用 Fetch。

#### 两条通道共享 64 KiB 在途额度

Beacon 与 keepalive Fetch 会把在途的请求体字节计入同一个 fetch group (Fetch 组)。本页发起的两种请求共用这个组。对正文长度已知的请求，Fetch 标准会把新请求的字节数加到尚未结束的 keepalive 请求上，合计超过 64 KiB（65,536 字节）时拒绝请求。

> [!example] 8 KiB 为什么只是余量
> 如果一批恰好达到代码设置的 8 KiB 上限，它有 8,192 字节，占整个额度的 `8,192 ÷ 65,536 = 1/8`。其他在途请求若已占 60,000 字节，加上这批就是 `8,192 + 60,000 = 68,192 > 65,536`，仍会被拒绝。
>
> 此时从 Beacon 回退到 Fetch 也没用：两者共享同一份额度。

#### 取消了的请求，服务端可能已经读到正文

本地测试让服务端延迟响应，分开看读取正文和返回响应两个时点。导航后，服务端在普通 Fetch 的连接关闭前已经读到了正文；keepalive Fetch 则等到了延迟返回的 `204`。只看到浏览器侧取消请求时，是否已经收到正文，要去服务端查相应的记录。

### 把规则写成代码

发送函数先调用 `takeBatchBody()`，按入队顺序取最多 50 条，编码后的正文最多 8 KiB。取出的事件在调用发送 API 前就会移出队列。这批如果发送失败，本例接受它丢失。下面最后三行模拟用户已允许采集、打开页面、改变排序三步；实际页面在对应的操作发生时调用它们。

> [!example]- 实现：同一事件 ID、大小限制与尽力发送
> 运行条件：安全上下文，`/analytics` 与页面同源。复现离页分支时，在 10 秒定时器触发前点击会加载新文档的普通链接；只在单页应用内改路由不会触发这里的 `hidden` 处理器。
>
> ~~~javascript
> const MAX_PENDING = 200;
> const BATCH_SIZE = 50;
> const MAX_BATCH_BYTES = 8 * 1024;
> const allowedNames = new Set([
>   "report_opened",
>   "sort_changed",
> ]);
> const allowedScreens = new Set([
>   "report_list",
>   "report_detail",
> ]);
> const queue = [];
> const encoder = new TextEncoder();
> let collectionEnabled = false;
> let flushScheduled = false;
>
> function setCollectionEnabled(enabled) {
>   collectionEnabled = enabled;
>   if (!enabled) queue.length = 0;
> }
>
> function takeBatchBody() {
>   const batch = [];
>   let body = "[]";
>   while (queue.length && batch.length < BATCH_SIZE) {
>     const candidate = [...batch, queue[0]];
>     const candidateBody = JSON.stringify(candidate);
>     if (encoder.encode(candidateBody).byteLength > MAX_BATCH_BYTES) break;
>     batch.push(queue.shift());
>     body = candidateBody;
>   }
>   return batch.length ? body : null;
> }
>
> function flushOneBatch() {
>   const body = takeBatchBody();
>   if (body === null) return;
>   const payload = new Blob([body], { type: "application/json" });
>   // 同源端点。true 只表示浏览器接受了排队，不是服务器确认。
>   if (navigator.sendBeacon?.("/analytics", payload)) return;
>   // Beacon 不可用或拒绝时尝试 Fetch；两者共用 keepalive 在途字节额度。
>   void fetch("/analytics", {
>     method: "POST",
>     body: payload,
>     keepalive: true,
>     credentials: "same-origin",
>   }).catch(() => {});
> }
>
> function scheduleFlush() {
>   if (flushScheduled) return;
>   flushScheduled = true;
>   setTimeout(() => {
>     flushScheduled = false;
>     flushOneBatch();
>     if (queue.length >= BATCH_SIZE) scheduleFlush();
>   }, 0);
> }
>
> function trackEvent(name, screen) {
>   if (
>     !collectionEnabled ||
>     !allowedNames.has(name) ||
>     !allowedScreens.has(screen)
>   ) return;
>   if (queue.length === MAX_PENDING) queue.shift();
>   queue.push({
>     id: crypto.randomUUID(),
>     name,
>     screen,
>     ts: Date.now(),
>   });
>   if (queue.length >= BATCH_SIZE) scheduleFlush();
> }
>
> setInterval(flushOneBatch, 10_000);
> document.addEventListener("visibilitychange", () => {
>   if (document.visibilityState === "hidden") flushOneBatch();
> });
>
> setCollectionEnabled(true);
> trackEvent("report_opened", "report_detail");
> trackEvent("sort_changed", "report_detail");
> ~~~

点“帮助”后，这两条事件都装进了同一批。此时本地队列已经为空，`sendBeacon()` 返回 `true`，页面只知道浏览器接收了这批。后面的证据要在网络或服务端观察。

### 请求里还带了哪些载荷之外的信息？

这批 JSON 只有四种字段。浏览器还会按请求规则附加 Cookie 和 `Referer`，收集端实际看到的信息要把这些也算上。

**凭证。** 本例发往同源 `/analytics`，两条发送路径都可能带上当前站点的 Cookie。

- Beacon 规范的凭证模式是 `include`，同源请求会带上适用的 Cookie。实测的同源请求携带了合成 Cookie `report_session=synthetic`。
- Fetch 样例显式写 `credentials: "same-origin"`，这也是 Fetch 的默认值。
- 不要把身份令牌放进事件正文。

> [!info]- 把端点改成跨源时
> JSON Blob 的 `Content-Type: application/json` 会触发 CORS (跨源资源共享)检查。预检缓存没有匹配项时，浏览器先发不带凭证的 `OPTIONS`，通过后才发 Beacon POST。Beacon 的凭证模式固定为 `include`，服务端要按规范回应允许的来源、凭证与请求头。Fetch 跨源要带凭证，需显式设 `credentials: "include"`，并满足 CORS 与 Cookie 策略。

**`Referer`。** 浏览器可能自动带上来源页地址。没有设置 `Referrer-Policy` 时，同源请求的 `Referer` 可以含完整路径和查询串，本例点“帮助”时文档地址已是 `sort=oldest`，`Referer` 就是 `https://reports.example/reports/42?sort=oldest` 这类值（片段不发送）；实测的同源合成请求确实带上了来源页的路径与查询参数。若路径或查询串可能含敏感值：

- 在文档响应头设置 `Referrer-Policy: strict-origin`，只发 origin (源)，或使用 `no-referrer` 省去来源地址。
- `sendBeacon()` 不能单独改请求头，只能靠文档或站点策略控制；
- Fetch 可以逐次设置 `referrerPolicy`，但两条发送路径应遵守同一策略。

### 每个阶段能证明什么？

下图左列沿着这批数据的路径走，从内存队列到浏览器排队，再到服务端入口和写入。右列给出各步可观察的信号。关键是看证据停在哪一步：页面能直接观察 Beacon 接收排队，服务端日志能说明请求抵达入口，写入还要看存储结果。

![离页分析事件从内存队列经 hidden、takeBatchBody、Beacon 或 keepalive Fetch 到服务端入口和去重提交，每步能证明与不能证明的内容及可能丢失的位置](../../frontend/delivery/resources/analytics-exit-delivery-chain.svg)

两次对照分别检查了链路的不同断点。一轮实验在浏览器接受排队后拦截并中止请求，服务端没有这条记录。另一轮主动调用两次 Beacon，发送的是同一个事件 ID；服务端收到两条原始记录，按 ID 去重后才只剩 1 条。报表案例正常打开、排序产生的是两个不同事件，这轮重复实验专门将同一个事件提交两次。

### 什么时候这套尽力发送不够用？

使用这类遥测做现场统计时，要知道服务端只能汇总实际收到的事件。若产品要求消息可以在页面关闭后恢复、确认是否写入，就要保存待发送记录，配合服务器确认和重试。重试沿用事件 ID，才能让服务端识别同一次提交。可靠投递与幂等写入见[写请求超时后，怎样查清结果并安全重试？](../../engineering-foundations/services/deadlines-retries-and-unknown-outcomes.md)，服务端持续推送的恢复见[怎样合并更新并从断线恢复](#48.%20%E6%9C%8D%E5%8A%A1%E7%AB%AF%E6%8C%81%E7%BB%AD%E6%8E%A8%E9%80%81%E6%97%B6%EF%BC%8C%E7%95%8C%E9%9D%A2%E6%80%8E%E6%A0%B7%E5%90%88%E5%B9%B6%E6%9B%B4%E6%96%B0%E5%B9%B6%E4%BB%8E%E6%96%AD%E7%BA%BF%E6%81%A2%E5%A4%8D%EF%BC%9F)。

回到[性能诊断的主线](#%E4%BB%8E%E7%97%87%E7%8A%B6%E5%88%B0%E8%AF%81%E6%8D%AE%EF%BC%8C%E5%85%88%E7%9C%8B%E5%93%AA%E4%B8%80%E6%AE%B5%EF%BC%9F)，现场样本帮我们挑中要录的动作。若轨迹把耗时指向组件渲染，接下来查[React 渲染慢时，先改什么？](#57.%20React%20%E6%B8%B2%E6%9F%93%E6%85%A2%E6%97%B6%EF%BC%8C%E5%85%88%E6%94%B9%E4%BB%80%E4%B9%88%EF%BC%9F)。

> [!info]- 来源
> - `sendBeacon()` 返回值只表示成功排队、无响应回调、自动 `keepalive`，并在 `visibilityState` 变为 `hidden` 时安排传输：[W3C Beacon API](https://www.w3.org/TR/beacon/)，§3.1、§3.2，2026-11-12 核对。支持“用哪条通道发出去？”。
> - Beacon 凭证模式 `include`、`Blob` 的 `Content-Type` 与 CORS 模式选择：[W3C Beacon API](https://www.w3.org/TR/beacon/)，§3.2；跨源预检 `OPTIONS` 与预检缓存：[WHATWG Fetch Standard](https://fetch.spec.whatwg.org/)，§§3.3.2、4.8–4.10，2026-11-12 核对。支持“请求里还带了哪些载荷之外的信息？”。
> - keepalive 在途字节累计规则与 64 KiB 上限：[WHATWG Fetch Standard](https://fetch.spec.whatwg.org/)，“HTTP-network-or-cache fetch”中对 `inflightKeepaliveBytes` 的检查，2026-11-12 核对。
> - 文档 Fetch 组销毁时终止未完成且未设 `keepalive` 的请求，keepalive 请求可在环境销毁后继续：[WHATWG Fetch Standard](https://fetch.spec.whatwg.org/)，§2.2.5、§2.4；文档销毁步骤：[WHATWG HTML Standard](https://html.spec.whatwg.org/multipage/document-lifecycle.html)，§7.5.10，2026-11-12 核对。
> - `visibilityState` 与页面可见性：[WHATWG HTML Standard，Page visibility](https://html.spec.whatwg.org/multipage/interaction.html#page-visibility)；`pagehide` 与文档生命周期顺序：[WHATWG HTML Standard，Document lifecycle](https://html.spec.whatwg.org/multipage/document-lifecycle.html)，2026-11-12 核对。
> - `hidden` 往往是移动端最后可靠观察到的状态、`pagehide` 可能伴随进入 BFCache、`unload` 不可靠：[Chrome for Developers，Page Lifecycle API](https://developer.chrome.com/docs/web-platform/page-lifecycle-api)，Developer recommendations for each state 与 Events，2026-11-12 核对。支持“离页时，哪个事件还靠得住？”。
> - `crypto.randomUUID()` 生成 v4 UUID 且仅在安全上下文可用：[MDN，Crypto.randomUUID()](https://developer.mozilla.org/en-US/docs/Web/API/Crypto/randomUUID)，2026-11-12 核对。
> - Fetch credentials 默认值与跨源凭证的 CORS 要求：[MDN，Using the Fetch API](https://developer.mozilla.org/en-US/docs/Web/API/Fetch_API/Using_Fetch)，“Including credentials”，2026-11-12 核对。
> - 同源请求的 `Referer` 可含路径与查询串，`strict-origin` 只发 origin，`no-referrer` 不发：[W3C Referrer Policy](https://www.w3.org/TR/referrer-policy/)，§§3.4–3.5、8.3，2026-11-12 核对。
> - 实测（代码分支、导航期间生命周期顺序、Beacon 回退、在途额度、主动重复提交、网络拦截、普通与 keepalive Fetch 的延迟响应、凭证与 `Referer` 在默认策略和 `strict-origin` 下的请求头）：Chromium `157.0.8103.51`，本地 HTTP 页面与 Node 服务器，合成两事件在离页时成批 POST（实测时第二个事件名为 `filter_applied`，本章为对齐案例改称 `sort_changed`，字段形状不变）。观察仅限该本地环境。
## 57. React 渲染慢时，先改什么？

[性能诊断章](#55.%20%E7%94%A8%E6%88%B7%E8%A7%89%E5%BE%97%E6%85%A2%E6%97%B6%EF%BC%8C%E6%80%8E%E6%A0%B7%E4%BB%8E%E6%8C%87%E6%A0%87%E8%B5%B0%E5%88%B0%E8%AF%81%E6%8D%AE%EF%BC%9F)沿着一次慢点击找到了报表排序里重复的日期解析。这里换成另一个动作：在同一报表页打开说明面板。如果浏览器轨迹显示主要在重复计算列表组件，就要查为什么一次局部更新会带上整张列表，以及能不能缩小更新范围。

### 打开说明面板时，React 做了哪些工作？

报表页保留 May、April 两行，新增“显示说明”按钮和每行的“标为已读”按钮。假设开关 `helpOpen` 由 `ReportBoard` 持有，`ReportBoard` 同时生成说明面板和报表行，也还没有给行设置缓存。点“显示说明”会更新父组件，列表虽没换数据，父组件仍会再次生成各行，React 也会调用行组件。

React 在 render (渲染计算) 阶段调用组件函数，算出下一份界面描述，在 commit (提交) 阶段把必要的变化写进 DOM，随后由浏览器计算样式、布局和绘制。这里报表行可以重新计算，实际提交只改变说明面板和按钮文字。这两行用来推演更新范围，是否值得优化，要用目标数据录制各阶段耗时。[render、commit 和 paint 的分工](#render%E3%80%81commit%20%E5%92%8C%20paint%20%E6%98%AF%E4%B8%89%E4%BB%B6%E4%BA%8B)

### 先用浏览器 Performance 定位，什么时候再开 React Profiler？

先在 Chrome DevTools 的 Performance 面板录一次“显示说明”。在 Interactions 轨道找到点击的起点和下一帧，再沿 Main 轨道看这段时间主要花在哪里。下图按这个结果分流。热点在子树的 render 上时，沿左边查具体组件；否则沿右边继续查事件处理、提交或浏览器工作。两条路最后都回到同一次点击复测。

![React 工作与浏览器呈现的诊断路径](../../frontend/delivery/resources/react-rendering-triage.svg)

React Developer Tools (React 开发者工具)的 Profiler (性能分析器)可以显示某次提交里哪些组件参与了 render。用 `<Profiler>` 在代码里给同一子树计时时，`phase` 区分首次挂载和后续更新，`actualDuration` 是这一次的实际 render 耗时，`baseDuration` 是根据各组件最近一次 render 估算的全子树成本。两者的差距能提示有多少计算被跳过，再看实际参与的组件来找原因。

开发构建和 profiling 构建适合用 Profiler 定位，都有额外开销。普通生产构建默认不记录 `<Profiler>` 计时。最终用目标构建的浏览器轨迹复测点击到呈现的时间。

### render 不占主导时，时间去了哪里？

如果组件计算很短，留在浏览器轨迹里继续找这次点击到下一帧之间的任务。有些工作发生在组件计算之前，有些随提交执行，有些才是浏览器呈现。

- **点击处理器本身。** 处理器里的同步计算可能比 render 更重。
- **commit 与 layout Effect。** Effect 是 React 更新后运行的副作用代码。`useLayoutEffect` 及其中触发的状态更新在重绘前处理，其中测量 DOM 的操作可能让浏览器立即做布局。
- **其余 Effect。** 普通 `useEffect` 通常在绘制后运行；但由点击这类交互引起时，React 也可能在绘制前运行它。
- **浏览器的样式、布局和绘制。** 阶段边界见[用户觉得慢时，怎样从指标走到证据？](#55.%20%E7%94%A8%E6%88%B7%E8%A7%89%E5%BE%97%E6%85%A2%E6%97%B6%EF%BC%8C%E6%80%8E%E6%A0%B7%E4%BB%8E%E6%8C%87%E6%A0%87%E8%B5%B0%E5%88%B0%E8%AF%81%E6%8D%AE%EF%BC%9F)，读写几何值引起的同步布局见[DOM 改动后浏览器重做了什么，读几何值为什么会卡住脚本？](#5.%20DOM%20%E6%94%B9%E5%8A%A8%E5%90%8E%E6%B5%8F%E8%A7%88%E5%99%A8%E9%87%8D%E5%81%9A%E4%BA%86%E4%BB%80%E4%B9%88%EF%BC%8C%E8%AF%BB%E5%87%A0%E4%BD%95%E5%80%BC%E4%B8%BA%E4%BB%80%E4%B9%88%E4%BC%9A%E5%8D%A1%E4%BD%8F%E8%84%9A%E6%9C%AC%EF%BC%9F)。

React Profiler 能找到慢组件。要判断同一次点击中，commit 后的时间究竟花在浏览器布局还是 Effect 上，可以用 React Performance tracks (React 性能轨道)，把 render、commit 和 Effect 与浏览器工作放在同一条时间线上。这些轨道只在开发或启用性能分析的构建中出现，也有额外开销。要测生产构建的实际交互延迟，用浏览器轨迹即可。

### 第一选择：把状态移进用它的组件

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

只有这个开关变化时，列表这棵兄弟子树无需重新计算。一份状态什么时候该上提、什么时候能下移，见[一份界面状态该由谁持有？](#39.%20%E4%B8%80%E4%BB%BD%E7%95%8C%E9%9D%A2%E7%8A%B6%E6%80%81%E8%AF%A5%E7%94%B1%E8%B0%81%E6%8C%81%E6%9C%89%EF%BC%9F)。

### useMemo、useCallback 和 memo 各管哪一段？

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
- **`key` 不是跳过 render 的工具。** 稳定的 `key` 让 React 在排序、插入、删除中认出同一行，保留它的状态；排序后 props 不变的 memo 行可以跳过函数，但 React 仍要协调并移动 DOM 节点。key 与状态身份见[React 怎样把一次用户操作变成界面更新？](#37.%20React%20%E6%80%8E%E6%A0%B7%E6%8A%8A%E4%B8%80%E6%AC%A1%E7%94%A8%E6%88%B7%E6%93%8D%E4%BD%9C%E5%8F%98%E6%88%90%E7%95%8C%E9%9D%A2%E6%9B%B4%E6%96%B0%EF%BC%9F)。

### 为什么这些比较都依赖不可变更新？

当比较对象或数组时，`Object.is` 只检查是不是同一个引用。点 May 的“标为已读”，`replaceReviewed` 返回新数组，使 `useMemo` 重跑筛选；新数组中的 May 是新对象，使 `memo` 看见这一行的 prop 变化，April 沿用原对象，仍可跳过。只复制数组、原地改 May 的 `reviewed`，行组件收到的仍是旧对象引用；把两行都复制，又会使未变的 April 一起重跑。浅复制会保留哪些引用，见[复制一个对象到底复制了什么？](#23.%20%E5%A4%8D%E5%88%B6%E4%B8%80%E4%B8%AA%E5%AF%B9%E8%B1%A1%E5%88%B0%E5%BA%95%E5%A4%8D%E5%88%B6%E4%BA%86%E4%BB%80%E4%B9%88%EF%BC%9F)。

`reviewed` 在这里只是本地状态。真实写入服务端还要处理请求身份、确认和失败，见[服务端数据怎样缓存、刷新和乐观更新，迟到的响应又归谁？](#42.%20%E6%9C%8D%E5%8A%A1%E7%AB%AF%E6%95%B0%E6%8D%AE%E6%80%8E%E6%A0%B7%E7%BC%93%E5%AD%98%E3%80%81%E5%88%B7%E6%96%B0%E5%92%8C%E4%B9%90%E8%A7%82%E6%9B%B4%E6%96%B0%EF%BC%8C%E8%BF%9F%E5%88%B0%E7%9A%84%E5%93%8D%E5%BA%94%E5%8F%88%E5%BD%92%E8%B0%81%EF%BC%9F)。

> [!info]- 面板的生命周期和额外 DOM
> CSS 隐藏会把面板组件留在 React 树中，保留 state 和 Effect。条件移除会卸载组件并执行 cleanup (清理)，再次显示时创建新实例，适合需要重置内部状态的情形。仅为返回多个元素而需要包一层时，Fragment (片段)可省掉纯包装的 DOM 节点，收益仍以测量为准。

### 实例：React Compiler 怎样改变手工 memo 的默认做法？

按上例推演，手工使用 `useMemo`、`useCallback` 和 `memo`，打开说明时能跳过一次筛选和两次行函数调用。若改在循环里为每行临时创建 `onToggle`，回调每轮都是新引用，两行又都会渲染。类似边界越多，需要维护的依赖和 props 就越多。

React Compiler (React 编译器) v1.0 可以在构建时分析组件与 Hook，为可复用的子树和计算加入缓存，减少手写这些依赖的地方。组件仍要遵守 React 的纯度与 Hook 规则。上面的手工版本给出了可比较的更新范围，接入 Compiler 后要在实际编译了这个组件的产物上复测。

它有几条边界：

- **装了不等于生效。** 先确认项目已接入、构建覆盖了这个文件，再用 Profiler 看结果；只看到插件或版本号不够。
- **只优化组件和 Hook。** 它不会把任意工具函数变成跨组件共享的缓存。同一个昂贵纯函数在多个独立组件里分别调用，不会自然共用一次结果；需要共享缓存时，按实际调用和数据所有权另行设计。
- **手工 API 留给剩下的情况。** 未启用 Compiler、某模块未被覆盖，或 Profiler 显示一个稳定边界仍反复做昂贵工作时，才手写。确有意图的手工 memo 可以保留，但不要只为“更安全”再叠一层。

> [!warning] 依赖缓存的代码仍要行为正确
> React 在特定情况下会丢弃 `useMemo`、`useCallback` 的缓存，例如初次挂载期间发生 Suspense。需要在组件实例中保存的值用 state 或 ref。自定义 `memo` 比较若忽略变化的函数 prop，子组件可能继续使用旧回调，读到回调创建时捕获的旧值。默认比较适合上面的报表行。

### 优化留不留，由什么决定？

按同一交互复测，从点击到界面呈现，并沿 Performance 轨迹比较原先占时的阶段：

- 拆分状态或加入 `memo` 后，确认可见界面仍正确，且目标 render 成本或点击到呈现的时间稳定、可重复地改善。
- 启用 Compiler 后，比较编译前后的同一操作。Compiler 是否覆盖只解释优化从哪来，不单独决定缓存去留。
- 没有可重复的收益，或维护成本超过收益，就移除手工缓存再复测。已有的手工缓存可能影响 Compiler 的编译结果，移除后要重新验证界面行为和性能，不能仅凭启用了 Compiler 就批量删除。

### 成本随挂载行数增长时，下一步是什么？

缩小状态范围后，“显示说明”已经可以绕开列表。如果真正要更新列表时，React 创建行或者浏览器布局仍随同时挂载的行数变慢，就要改变一次呈现多少行。下一章承接这个测量结果，比较少取一些数据与只挂载视口附近的行分别能省什么。见[长列表的成本在哪里，分页和虚拟化各省掉什么？](#58.%20%E9%95%BF%E5%88%97%E8%A1%A8%E7%9A%84%E6%88%90%E6%9C%AC%E5%9C%A8%E5%93%AA%E9%87%8C%EF%BC%8C%E5%88%86%E9%A1%B5%E5%92%8C%E8%99%9A%E6%8B%9F%E5%8C%96%E5%90%84%E7%9C%81%E6%8E%89%E4%BB%80%E4%B9%88%EF%BC%9F)。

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
## 58. 长列表的成本在哪里，分页和虚拟化各省掉什么？

上章处理了说明面板变化时，列表为什么被一起重新计算。如果用户确实要浏览大量报表，列表本身的网络、计算和挂载成本还在。先用轨迹分清这次等待由什么工作造成，再决定是分批取数据、减少计算，还是只把视口附近的行放进 DOM。

### 50,000 行都要能浏览时，成本落在哪里？

沿用[排序实验](#50,000%20%E8%A1%8C%E6%8E%92%E5%BA%8F%E5%AE%9E%E9%AA%8C%EF%BC%9A%E6%85%A2%E5%9C%A8%E5%93%AA%E9%87%8C%EF%BC%8C%E6%80%8E%E6%A0%B7%E4%BF%AE%EF%BC%9F)的 50,000 条合成记录。那次排序处理全部记录，随后只生成前 50 行的 HTML 并写入 DOM，轨迹显示主要耗时在排序。现在用户要能翻看全部报表，测量时也要看同时挂载多少行。是否需要虚拟化，由设备上的实际成本决定。

把全部记录交给页面，至少带来三类成本：

1. **传输。** 从服务端拿来多少字节。
2. **客户端计算与内存。** 为筛选、排序和转换跑多少 JavaScript，保留多少数据对象。客户端筛选 50,000 条就要检查 50,000 条：每条的判定成本近似固定时，一次扫描随记录数 `n` 线性增长，记作 `O(n)`。
3. **挂载。** React 和浏览器同时要处理多少组件、DOM 节点、样式和布局。

只看总数或月度趋势时，服务端聚合可以直接返回结果。若要查找或逐页浏览，服务端可以筛选、排序后返回当前页。若要连续滚动，仍可以按需加载后续页，再用 virtualization (虚拟化)限制已加载记录中同时进入 DOM 的行数。加载窗口决定手上有多少数据，挂载窗口决定正在呈现多少行。

同一次交互，分别看传输了多少、计算了多少和挂载了多少行。

| 同一任务录制确认的主要成本 | 优先处理方向 | 要计入的代价或边界 |
|---|---|---|
| 传输了用户尚不需要的记录 | 服务端过滤、排序、分页或按需请求；只需统计时返回聚合 | 加载、错误、重试、结束状态和排序一致性 |
| 客户端全量变换或查询占主线程 | 改算法、缩小输入；若计算仍阻塞主线程，再评估分块或 Web Worker | [让出主线程与 Worker](#%E7%AE%97%E6%B3%95%E5%B7%B2%E5%90%88%E7%90%86%E3%80%81%E8%AE%A1%E7%AE%97%E4%BB%8D%E5%8D%A0%E4%B8%BB%E7%BA%BF%E7%A8%8B%E6%97%B6%EF%BC%8C%E8%BF%98%E8%83%BD%E5%81%9A%E4%BB%80%E4%B9%88%EF%BC%9F)处理的是主线程占用，仍要计入计算和消息传递时间 |
| React 组件函数反复执行 | 先按[React 渲染慢时，先改什么？](#57.%20React%20%E6%B8%B2%E6%9F%93%E6%85%A2%E6%97%B6%EF%BC%8C%E5%85%88%E6%94%B9%E4%BB%80%E4%B9%88%EF%BC%9F)检查状态位置和 `memo` 边界；成本主要随挂载行数增长时，再评估虚拟化 | 缓存跳过重复计算，虚拟化减少参与工作的行，两者作用不同 |
| 大量已挂载节点让样式、布局或呈现变慢 | 虚拟化当前可视窗口 | 测量、滚动、焦点、键盘、读屏、打印和页内查找都更复杂 |

如果筛选发生在选出挂载窗口之前，浏览器仍要遍历输入数组里的 50,000 条记录。未挂载的行不占这一批 DOM 节点，已经加载且仍放在数组中的数据则继续占用 JavaScript 内存。

### 跨请求分页怎样保证不重不漏？

前端在第一页收到若干报表和一个续读游标，滚到底时把游标交还服务端。这个游标能代表“从哪条报表接着读”，取决于后端的排序契约。本例 `sort=recent` 按 `createdAt` 降序，同一时刻的报表按唯一的 `report.id` 升序。若只用 `OFFSET` 跳过前面若干行，新报表插到列表头就会挤动行号，刚看过的末行可能在下一页再出现。keyset pagination (键集分页)用上一页的末行排序键 `(createdAt, id)` 标记续读边界。原理和排序键的条件见[集合的键集分页与快照](../../engineering-foundations/data/keyset-pagination-and-snapshots.md)。

前端续读时用原筛选、原排序，原样传回服务端给的游标。点“最早优先”后要从第一页开始，已有游标仍指向 `recent` 的续读边界。持续匹配筛选且排序键稳定的行可以沿游标读一遍。若要求所有页都对应同一时刻的集合，需要服务端额外提供快照或版本边界。前端怎样判定可以继续请求，见[集合 API 的分页契约](../../engineering-foundations/data/keyset-pagination-and-snapshots.md#%E9%9B%86%E5%90%88%20API%20%E7%9A%84%E5%88%86%E9%A1%B5%E5%A5%91%E7%BA%A6)。

### 固定行高时，怎样从滚动位置算出挂载窗口？

单页行数少时，逐行渲染在原生表格里，页内查找和焦点都照常工作。要在同一个列表连续浏览 50,000 条记录，即使视口只看得见十几条，全量渲染也要创建 50,000 行。

如果只把可见的十几行填进普通列表，滚动条的高度也只剩十几行，就无法滚到后面的记录。虚拟化保留一块完整高度的占位区，再把当前一小段实际的行摆到它们在整条列表里的位置。行下标从 0 开始，`[start, end)` 包含 `start`，到 `end` 就停止。本例每行步长 40px（含行间距），视口高 480px，另在上下各留 4 行 overscan (预渲染缓冲)，让临近的行在刚开始滚动时就有内容可显示。

`scrollTop` 表示视口顶端距列表开头多远。令 `scrollTop = 4000px`，先求视口覆盖的区间，再向两侧扩一小段作为挂载区间。

- 第一个可见行是 `4000 / 40 = 100`。视口底部在 `4000 + 480 = 4480px`，恰好碰到第 112 行的起点，所以可见区间是 `[100, 112)`，共 12 行。
- 加上前后各 4 行缓冲，挂载区间 `[96, 116)`，共 20 行。
- 第 96 行应放在列表坐标 `offsetY = 96 × 40 = 3840px`。它比视口顶端高 `4000 − 3840 = 160px`，属于上方的缓冲区。
- 整条列表的占位高度 `50,000 × 40 = 2,000,000px`，让滚动条仍代表完整列表。

![固定行高时完整占位区与局部挂载窗口的关系](../../frontend/delivery/resources/rendering-window-ranges.svg)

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

### 行被卸载后，它的状态和身份怎样保住？

上表里第 96 行滚出窗口就被卸载，它的组件局部 state 随之结束。这带来三条要求：

- **key 用业务 ID。** 从 `[96, 116)` 滚到 `[97, 117)` 后，窗口第一个位置就换了报表。若按窗口内的位置设 key，React 可能把原来第 96 行的状态交给第 97 行。用固定的 `report.id` 可以让留在树里的行保住身份。见[React 怎样把一次用户操作变成界面更新？](#37.%20React%20%E6%80%8E%E6%A0%B7%E6%8A%8A%E4%B8%80%E6%AC%A1%E7%94%A8%E6%88%B7%E6%93%8D%E4%BD%9C%E5%8F%98%E6%88%90%E7%95%8C%E9%9D%A2%E6%9B%B4%E6%96%B0%EF%BC%9F)。
- **跨窗口保留的状态放在行组件之外。** `key` 能对应仍挂载的实例，卸载的第 96 行却已经没有局部状态了。要保住选中状态或编辑草稿，把它按报表 ID 存在不随窗口卸载的位置，重新挂载行时再取回。
- **用 ID 恢复阅读位置。** 保存第一条可见报表的 ID 和滚到该行内部多少像素。回来时只要它还在当前结果里，就可以找到这行的新位置，再加上行内偏移。

### 行高不固定时，窗口怎样跟上实际尺寸？

定高时，第 `i` 行的起点是 `i × 40px`。如果标题换行造成有些行更高，就得加总第 `i` 行之前的行高。没挂载的行先用估计值，挂载后再用实测值替换。一次修正会改变后续行的起点，也会改变占位区总高度。

沿用 `scrollTop = 4000px` 的算例。只修正视口上方缓冲区里的第 96 行，并选第 100 行的行顶作锚点。行顶的视口坐标等于它在内容里的坐标减去 `scrollTop`。下图比较测量后保持原滚动位置和采用 scroll anchoring (滚动锚定)时，锚点各落在视口的哪里。

![第 96 行增高 12px，使第 100 行的内容坐标变为 4012px；把 scrollTop 也补偿到 4012px 可让第 100 行留在视口顶端](../../frontend/delivery/resources/virtual-list-variable-row-anchor.svg)

所以动态尺寸的虚拟器要有三样东西：初始估计、实际测量和滚动锚定策略。要在目标浏览器里检查展开行、异步内容和视口尺寸变化。

> [!info]- 实例：TanStack Virtual v3（核对官方 latest 文档，2026-11-12）
> `estimateSize` 提供初始估计，`measureElement` 取得挂载行的实际尺寸，`getTotalSize` 给出占位总高度，`overscan` 设缓冲行数，`getItemKey` 指定行身份。视口上方的行实测尺寸与估计不同时，实例属性 `shouldAdjustScrollPositionOnItemSizeChange` 控制是否校正滚动位置；默认只在没有反向滚动时校正。文档地址是 `/latest`，具体行为按项目安装的版本核对。

> [!info]- 实例：ahooks `useVirtualList`（v3.11.0）
> v3.11.0 返回 `[visibleRows, scrollTo]`，每项带 `data` 和源数组里的 `index`；用 `containerTarget`、`wrapperTarget` 指定滚动容器和内层包装。`itemHeight` 可以是固定数值，也可以由调用方按行计算，给出的值须与实际布局相符。源数组每次 render 都换引用时，可见范围的 Effect 会重跑并写入新 state，带来额外 render；数据没变时可以沿用它的引用。
>
> 归档的 ahooks v2.6 返回对象 `{ list, containerProps, wrapperProps, scrollTo }`；它的 `itemHeight` 函数按源索引给出高度，没有单独的 `estimateSize` 参数。不要混用两个版本的写法。

### 虚拟化让键盘和读屏用户付出什么代价？

第 96 行卸载时，它的节点也从 DOM 消失。如果该行里有正在操作的按钮，就要处理焦点；如果读屏用户在浏览，还要让当前位置能对应到完整列表。

**焦点会丢。** 键盘焦点落在某行的按钮上，下一次滚动把该行卸载，焦点就没了。交互列表要按报表 ID 跟踪活动项，保证它一直挂载，或在卸载前按控件模式转移、稍后恢复焦点。对用方向键导航的虚拟 `grid` (网格)，目标单元格在窗口外时，先算出目标行的 ID 或索引、滚动到包含它的窗口，等目标行挂载后再把焦点移过去。

**角色不能随手加。** 数据看起来像列表，不等于该用 `role="listbox"`。listbox 是用来选择选项的复合控件，不适合在每个选项里放按钮、复选框这类独立控件；listbox、grid 这些复合控件还各自要求一套方向键和焦点行为。

**先考虑不虚拟化。** 只需展示和浏览报表时，带正确表头的原生 `<table>` 加服务端分页通常更容易用；表格结构见[页面结构怎样让所有人都能读懂和操作？](#9.%20%E9%A1%B5%E9%9D%A2%E7%BB%93%E6%9E%84%E6%80%8E%E6%A0%B7%E8%AE%A9%E6%89%80%E6%9C%89%E4%BA%BA%E9%83%BD%E8%83%BD%E8%AF%BB%E6%87%82%E5%92%8C%E6%93%8D%E4%BD%9C%EF%BC%9F)。单页表格只呈现当前页，要搜索或打印全量结果，还需要应用级的搜索或导出。只有当测量确认挂载行数带来主要成本、且用户需求能接受只挂载部分节点时，才承担虚拟表格的复杂度。

**用 ARIA 报告完整位置。** 只渲染集合的一部分时，WAI-ARIA 让当前挂载的每一项声明自己在完整集合里的位置：

- `table`、`grid`、`treegrid` 用 `aria-rowcount` 和 `aria-rowindex`。行位置相对完整表格从 1 开始，`aria-rowcount` 包含表头行；总行数未知时写 `aria-rowcount="-1"`。
- 适用的 `listitem`、`treeitem` 用 `aria-setsize` 和 `aria-posinset`，位置也从 1 开始；总数未知时 `aria-setsize="-1"`。

> [!example] 50,000 行表格的 ARIA 位置
> 假设把同一窗口用在有一行表头的表格上，窗口区间只数数据行。50,000 条数据加一行表头，完整表格写 `aria-rowcount="50001"`。表头是 `aria-rowindex="1"`，下标为 `i` 的数据行填 `i + 2`。所以 `[96, 116)` 挂载的数据，第一条（下标 96）写 `aria-rowindex="98"`，最后一条（下标 115）写 `aria-rowindex="117"`。每一条当前挂载的行都需要报告自己在完整表格里的位置。

这些属性只描述位置和总数，不会把未挂载的行放回 DOM，也补不上错误的角色、缺失的表头或不完整的键盘模型。最终要在目标浏览器和屏幕阅读器里验证读序、焦点、滚动、加载、空结果和总数未知时的表达。

### 决定虚拟化之后，怎样证明它值得？

用同一设备、数据、加载状态和滚动动作比较两版，分别记录当前挂载的行数、React 计算和浏览器呈现的时间。原先若主要慢在几千行同时挂载，应该看见参与工作的行减少，并且滚动更及时。若仍慢在选窗口之前的全量筛选，就回到轨迹处理那段计算。测量之外还要走一遍滚动、键盘导航和读屏，确认用户仍能继续浏览。复测的口径见[性能诊断章](#%E6%80%8E%E6%A0%B7%E5%A4%8D%E6%B5%8B%EF%BC%8C%E6%89%8D%E8%83%BD%E5%88%86%E5%88%AB%E5%9B%9E%E7%AD%94%E2%80%9C%E4%BF%AE%E5%A5%BD%E4%BA%86%E5%90%97%E2%80%9D%E5%92%8C%E2%80%9C%E7%94%A8%E6%88%B7%E5%8F%97%E7%9B%8A%E4%BA%86%E5%90%97%E2%80%9D%EF%BC%9F)。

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
