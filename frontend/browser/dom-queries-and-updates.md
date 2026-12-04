# 怎样查询和修改 DOM，才拿到并改到预期的节点？

事件循环选中点击任务后，处理器拿到排序值 `oldest`，就可以改动内存中的 Document Object Model (DOM，文档对象模型)。报表页的最小脚本会为 April、May 新建两行。本章要做到同样的排序和按钮状态更新，同时保留原来的行节点。为此先要找到正确的节点，再决定各类数据该写到哪里。

## 本章用到的报表页片段

从按钮启用、第一次点击之前的状态开始。下面只保留排序相关的 HTML。两行沿用 [初始报表](./from-url-to-interactive-page.md)的 `data-id` 和 `data-date`，新增的 `class="sort-label"` 便于下一章单独监听按钮里面的文字元素。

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

## DOM 树里有哪些节点？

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

## 用选择器查询：拿到一个、拿到全部，或者拿到 null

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

## 集合有两个维度：含什么节点、会不会跟着变

现在拿到了两行。如果紧接着把 May 移出文档，刚才得到的集合会不会少一个成员？选集合 API 时要看两个条件，查询覆盖哪些节点，以及改树后名单是否跟着变。

| 来源 | 返回类型 | 包含什么 | 查询后 DOM 改变时 |
|---|---|---|---|
| `element.children` | `HTMLCollection` | 直接子元素 | 实时反映当前树 |
| `getElementsByClassName()`、`getElementsByTagName()` | `HTMLCollection` | 匹配的后代元素，含更深层 | 实时反映当前树 |
| `element.childNodes` | `NodeList` | 元素、文本、注释等直接子节点 | 实时反映当前树 |
| `element.querySelectorAll()` | `NodeList` | 匹配的元素 | 保持查询时的成员 |

只看类型判断不了是否实时：`childNodes` 和 `querySelectorAll()` 的结果都是 `NodeList`，前者实时，后者静态。两种集合都不是数组，没有 `map()`、`sort()`；`Array.from()` 把当前成员的引用复制进一个新数组。

“静态”只固定成员名单，不冻结节点本身：名单里的节点被移出文档后，引用还在，但它的 `isConnected` 变成 `false`。“实时”也只描述每次读取看到的成员，不规定浏览器内部多久重算一次。

## 边遍历边删除，为什么会漏掉一行？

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
> ![正向删除实时集合的三步索引变化，以及静态查询仍保留三个节点引用](resources/dom-collections-live-static.svg)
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

## 写文字还是写标记：textContent、innerText、innerHTML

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

`textContent` 把 `<b>` 原样当文字，所以没有生成子元素。第二步改用 `innerText` 赋值，换行就在标记中变成了 `<br>`。报表名称这类纯文本输入用 `textContent`。需要把字符串作为标记解析时，先确认[不可信报表标题怎样安全显示](../../engineering-foundations/services/sessions-and-browser-boundaries.md#不可信报表标题怎样安全显示？)。

## attribute 和 property 什么时候会分开？

首章写了 `button.disabled = false`，DOM 上的 `disabled` 属性也随之消失。标记里的 content attribute (内容属性)在解析后保存在元素上。脚本也可以读写元素对象自己的 DOM property (DOM 对象属性)。property 可以 reflect (反射)对应的 attribute，例如 `button.id` 读写的就是元素上的 `id`。接下来用筛选输入框区分默认值和当前值，再看控件自身的属性怎样影响实际禁用状态。

### 输入框的 value：默认值与当前值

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

### 布尔属性只看存不存在

`disabled` 和 `checked` 是 boolean attribute (布尔属性)。只要 attribute 存在，它就表示真，所以 `setAttribute("disabled", "false")` 仍会禁用按钮。要解除按钮自身的禁用，写 `button.disabled = false` 或 `removeAttribute("disabled")`。

### 禁用状态还会从 fieldset 继承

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

## 改外观和附带数据：class、style 与 dataset

排序同时涉及几种信息。行的日期给代码读，按钮的按下状态给界面和辅助技术读，外观则交给 CSS。选对入口，就能只改需要的那一项。

- **class。** `className = "selected"` 整体替换 class 字符串；`classList.add()`、`remove()`、`toggle()` 只改一个类，不会误删别处加上的类。
- **style。** `element.style.backgroundColor` 只读写行内声明，CSS property 名用小驼峰。样式表层叠出来的结果要用 `getComputedStyle(element)` 读；它为什么可能触发同步计算，见[DOM 改动后浏览器重做了什么，读几何值为什么会卡住脚本？](./rendering-pipeline-and-forced-layout.md)。
- **dataset。** `data-*` 属性通过 `dataset` 读写，名称去掉 `data-` 并转成小驼峰：`data-report-id` 对应 `dataset.reportId`。读到的值总是字符串，不存在的键读到 `undefined`。May 行的 `dataset.id` 是 `"r-104"`，`dataset.date` 是 `"2026-05-01"`。

报表页用 `aria-pressed` 表达按钮是否按下。写法和上面的 `disabled` 不同，要把 `"true"` 或 `"false"` 作为属性值写进去，例如 `setAttribute("aria-pressed", "true")`。

## 创建、移动和克隆节点

### 从数据生成节点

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

### 移动已有节点：把报表重排成 April、May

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

### 克隆节点不会带上监听器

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

## 改完 DOM，谁来调用这些函数？

`applySort()` 已能把 `oldest` 变成新行序和按钮状态。用户实际点到的是按钮里的文字或箭头，下一章接过这个命中位置，追踪[点击怎样找到按钮并把排序值交给处理器](./dom-events.md)。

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
