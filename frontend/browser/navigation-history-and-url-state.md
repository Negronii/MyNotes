# 地址变了，浏览器什么时候加载新文档，界面状态何时该写进 URL？

报表 42 打开时是 May → April。点“最早优先”后，[处理器已把两行移成 April → May](dom-events.md)，地址栏却还保留着 `sort=recent`。此时复制链接给同事，对方看到的会是原来的顺序。本章要让初次打开、点排序和按后退都显示地址所表达的排序。

直接打开带新查询参数的链接也能做到，但那会重新加载文档。报表的数据已经在当前页面里，所以先分清导航、页内定位和历史项更新，再决定用哪一种。

## URL 由哪些分量组成，各交给谁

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

所以本例把排序放进 query：它是同一份报表的视图参数，分享链接时要带上，服务器也可以据此输出首屏。“定位到摘要”放进 fragment：它只关系到浏览器滚到哪里。全部界面状态（URL、查询缓存、全局 store、组件、服务端）怎样分配所有者，见[一份界面状态该由谁持有？](../ui-state/state-ownership-and-composition.md)。

## 在脚本里读写 URL：location、URL 与 URLSearchParams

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
- 给 `new URL()` 指定基准，就能解析相对地址。例如 `new URL("?sort=oldest#summary", location.href)` 在本例得到同一个目标。资源路径中斜杠怎样影响基准，见[资源地址相对哪个基准解析](images-and-media-loading.md#资源地址相对哪个基准解析？)。

## 五种写地址的方式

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

## 让排序跟随地址栏与前进后退

这里用 `pushState()` 保留文档，复用 [DOM 章的 `applySort(reports, controls, sort)`](dom-queries-and-updates.md#移动已有节点：把报表重排成%20April、May)，把已有行移动成新顺序。首次打开和前进、后退时，从当前 URL 取一个排序值交给它。用户点另一种排序时要多一步，先把新地址推入历史，再更新 DOM。

新版 `/reports.js` 由 DOM 章的 `applySort()`、下方的两个函数和[首章末尾的 `readyState` 检查](from-url-to-interactive-page.md#晚到的脚本怎样不错过%20DOMContentLoaded)组成。就绪检查负责调用 `initializeReportControls()`。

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

用户继续后退到另一个文档时，浏览器可能从 back/forward cache (前进/后退缓存，BFCache) 恢复整个旧页面，包括当时的 DOM 和 JavaScript 状态。重新加载时，HTTP 缓存可以提供旧响应，再由浏览器建立文档。[页面恢复时怎样重连和对账](../ui-state/browser-storage-and-cross-context-messaging.md#页面离开和返回时，关闭通道并重新对账)

## 只改片段时发生什么

从历史项 2 出发，用户若只想跳到列表，应用可以设 `location.hash = "#reports"`。目标除了 fragment 都相同，且明确带有片段，浏览器就沿用该文档。这个例子会新增历史项 3，`?sort=oldest#reports`。

进入第 3 项时，浏览器先更新地址并同步派发 `popstate`。监听器读到的仍是 `oldest`，因此排序结果保持 April → May。浏览器会定位到 `ol#reports`，另排一项任务来派发 `hashchange`。本机 Chrome 157 记录的事件顺序也是先 `popstate`、后 `hashchange`。

要区分两个看起来相近的操作。

- 在第 1 项执行 `location.assign("?sort=oldest#summary")`，虽然仍定位 `#summary`，但 query 变了，要加载新文档。新 HTML 也可能从缓存获得。
- 在第 2 项用 `pushState()` 写入 `#reports`，只更新地址和历史，页面不会滚动到列表。之后前进或后退到这一项时，仍按历史遍历处理。第 1、2 项之间遍历时，fragment 未变，只会收到 `popstate`。

客户端路由器也建立在这些历史项之上，但改地址和更新视图始终是两件事。路由器怎样在地址变化后加载数据、区分已提交和待定的导航，见[路由怎样把 URL 变成已提交的数据和界面？](../ui-state/routing-and-loaders.md)。

## 什么样的界面状态该写进 URL

写进 URL 的状态能被复制、分享、收藏和后退恢复，代价是它变成了公开的、来自外部的输入。设计时按四条处理：

1. **读出来的值必须校验。** 查询参数来自地址栏或外部链接，可以是任何字符串。本例只接受 `recent` 和 `oldest`；服务器同样要校验，不能因为前端只会写这两个值就信任它。
2. **缺失和未知值要有默认解释。** `sortFromUrl()` 把缺失、未知的值（例如 `sort=other`）都当作 `recent` 显示，但不立即改写地址；点已选中的“最近优先”会提前返回，只有选另一种排序才写回。另一种做法是加载后用 `replaceState()` 把地址规范化成合法值，代价是用户看到的地址和他打开的不同。
3. **写回会重新序列化。** 用 `URLSearchParams` 改一个参数，会按它的规则重写整个查询串（见上文 `%20` 变 `+` 的例子）。依赖查询串原样不变的代码（例如拿完整查询串做签名）要单独处理。
4. **只把可公开的值放进地址。** 人可以复制 URL，浏览器也会保存到历史。带在 path 或 query 里的值还可能进入服务器和代理日志，或由 `Referer` 发送给请求目标。默认的 `strict-origin-when-cross-origin` 会限制跨源请求带出的信息，具体仍看页面策略。会话标识的存放位置见[浏览器能把状态存在哪里？](../ui-state/browser-storage-and-cross-context-messaging.md)。

适合写进 URL 的，是“别人打开这个链接时也应该看到”的状态：资源标识、排序、筛选、页码、选中的标签页。只属于这次操作过程的状态（输入框里尚未提交的草稿、弹窗开合、悬停）不写进 URL。

## 可取消的倒计时跳转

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

倒计时按截止时刻重算。例如首次运行到期回调已经是 5.2 秒之后，剩余秒数就直接取到 0，立即开始导航。`250` 毫秒只决定检查频率。提示文字按秒数变化更新，避免频繁改动读屏使用的状态区域。计时器为何可能晚到，见[事件循环一章](event-loop-tasks-and-rendering.md)。

若取消监听器先运行，`clearInterval()` 会阻止归零回调执行。若归零回调先被选中，它就会禁用取消按钮、发起导航。能否取消取决于哪个处理器先运行。

## 地址与界面的交接

现在报表的两种排序可以从地址恢复，复制链接和使用浏览器后退都能得到对应的顺序。如果把同一个报表装进原生应用，页面还可能需要打开宿主提供的原生详情。紧接着的支线会用到这里的 origin 概念，说明[宿主怎样判断该由哪份文档来请求原生能力](webview-javascript-bridge.md)。

主线二从同一份报表 HTML 出发，看[这份结构怎样让键盘和读屏用户也能找到并操作按钮](../html-css/semantic-structure-and-accessibility.md)。

> [!info]- 来源
> - **URL 分量、origin 与序列化（“URL 由哪些分量组成”）。** [WHATWG URL Standard，URL representation](https://url.spec.whatwg.org/#url-representation) 与 [origin](https://url.spec.whatwg.org/#origin)，Living Standard（2026-10-19 更新）；片段标识次级内容：[RFC 3986 §3.5](https://www.rfc-editor.org/rfc/rfc3986.html#section-3.5)。核对日期：2026-11-12。
> - **查询参数的读取、多值与重新序列化（“在脚本里读写 URL”）。** [WHATWG URL Standard，URLSearchParams](https://url.spec.whatwg.org/#urlsearchparams-class)，Living Standard（2026-10-19 更新）：`get()`、`getAll()`、`set()`、`append()` 与 form-urlencoded 序列化。`%20` → `+` 与相对地址解析的结果在 Node.js v26.13.1 的 WHATWG `URL` 实现中复核。核对日期：2026-11-12。
> - **`location` 分量与 `assign()`/`replace()`/`reload()`（“在脚本里读写 URL”“五种写地址的方式”）。** [WHATWG HTML，Location interface](https://html.spec.whatwg.org/multipage/nav-history-apis.html#the-location-interface)，Living Standard（2026-11-11 更新）。核对日期：2026-11-12。
> - **History API 可改写 URL 的条件、state 与历史遍历（“五种写地址的方式”“让排序跟随地址栏”）。** [WHATWG HTML，History interface](https://html.spec.whatwg.org/multipage/nav-history-apis.html#the-history-interface)，Living Standard（2026-11-11 更新）：同文档 URL 改写规则、`pushState()`/`replaceState()`、`go(delta)`。核对日期：2026-11-12。
> - **普通导航、片段导航与历史步骤（“五种写地址的方式”“只改片段时发生什么”）。** [WHATWG HTML，Navigation and session history](https://html.spec.whatwg.org/multipage/browsing-the-web.html#navigate)：[fragment navigations](https://html.spec.whatwg.org/multipage/browsing-the-web.html#navigate-fragid)、[URL and history update steps](https://html.spec.whatwg.org/multipage/browsing-the-web.html#url-and-history-update-steps)、[updating the document for a history step](https://html.spec.whatwg.org/multipage/browsing-the-web.html#update-document-for-history-step-application)（同文档时先派发 popstate，fragment 变化再排队派发 hashchange）、[reloading](https://html.spec.whatwg.org/multipage/browsing-the-web.html#apply-the-reload-history-step)。Living Standard（2026-11-11 更新），核对日期：2026-11-12。
> - **`popstate`/`hashchange` 事件（“只改片段时发生什么”）。** [WHATWG HTML，Event interfaces](https://html.spec.whatwg.org/multipage/nav-history-apis.html#event-interfaces)，Living Standard（2026-11-11 更新）；事件先后另以本机 Chrome 157 回放核对。核对日期：2026-11-12。
> - **query 是缓存键的一部分、敏感值不进 URL（“URL 由哪些分量组成”“什么样的界面状态该写进 URL”）。** 缓存键至少由请求方法和目标 URI 组成：[RFC 9111 §2](https://www.rfc-editor.org/rfc/rfc9111.html#section-2)；默认 Referrer Policy 为 `strict-origin-when-cross-origin`：[W3C Referrer Policy §3](https://w3c.github.io/webappsec-referrer-policy/#referrer-policies) 与 [WHATWG Fetch，default referrer policy](https://fetch.spec.whatwg.org/#concept-request-referrer-policy)，Editor’s Draft。本轮改写时对照原文核对。
> - **倒计时的文本更新与计时器（“可取消的倒计时跳转”）。** [WHATWG DOM，Node.textContent](https://dom.spec.whatwg.org/#dom-node-textcontent)，[WHATWG HTML，Timers](https://html.spec.whatwg.org/multipage/timers-and-user-prompts.html#timers)，[WAI-ARIA 1.2，status](https://www.w3.org/TR/wai-aria-1.2/#status)。
