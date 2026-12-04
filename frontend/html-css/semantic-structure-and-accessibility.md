# 页面结构怎样让所有人都能读懂和操作？

用户打开 `/reports/42?sort=recent#summary`，想找到 April 的订单数，并在需要时切换排序。字号、颜色和对齐能帮助人扫视。只用键盘或屏幕阅读器时，还需要 HTML 提供标题、行列关系和可操作的控件，才能完成同一件事。

例子沿用主线一的[报表页](../browser/from-url-to-interactive-page.md)和英文界面。先搭出页面标题和两个排序按钮，再给 May、April 两条记录补上订单数和对账状态。补入的数值用于演算。

## 文档骨架先告诉浏览器怎样解释页面

骨架里的每一行都回答浏览器的一个问题：

- `<!doctype html>` 让浏览器按标准模式呈现页面，避开为兼容旧页面保留的怪异模式。
- `<html lang="en">`：页面主要语言，必须与内容的实际语言一致。屏幕阅读器据此选发音规则，浏览器也可能据此选字体、拼写检查词典和日期选择器等控件的界面语言。页面里夹着另一种语言的片段时，在那个元素上再写 `lang`，例如一段中文说明写 `<p lang="zh-CN">`。
- `<meta charset="utf-8">`：字节按什么编码解码。文件本身也必须真的以 UTF-8 保存；这条声明修不好已经编错的字节。
- `<meta name="viewport" content="width=device-width, initial-scale=1">` 设置 layout viewport (布局视口)，也就是浏览器用来安排整页布局的区域。`width=device-width` 用设备屏幕按 CSS 像素计的宽度，`initial-scale=1` 设初始缩放比例。视口有了合适的宽度，页面还要用 CSS 适配它，见[页面怎样响应视口、容器和用户设置？](./responsive-units-and-layout.md)。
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

## 标题和 landmark 让人跳到想去的地方

视觉上可以用版面位置和字号扫出页面结构。读屏用户也能跳过无关内容，例如略过分类导航，直接去报表结果所在的主内容。HTML 提供两条路径，按标题跳和按 landmark (地标区域) 跳。

- **标题层级**表达文档大纲：页面主题用一个 `h1`，下级区块用 `h2`，再往下用 `h3`。层级表达结构，字号交给 CSS；不要因为想要小一点的字就跳级。
- **landmark** 标记页面区域。上面的 `main` 标记主内容，`nav` 标记导航，站点级 `header` 和 `footer` 可标记页头和页脚。`aside`、有名称的 `section` 和 `form` 也能提供对应区域。页面有几个 `nav` 时，可以用 `aria-label` 给每个区域起名，例如骨架里的 `Reports`。

`id` 在一份文档中必须唯一，它既用于把标签关联到控件，也是片段导航的目标：地址里的 `#summary` 让浏览器滚到 `h1#summary`。`class` 则把多个元素归入同一组样式，可以重复。

## 文本元素表达含义，不表达外观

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

## 有行列关系的数据用真表格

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

### 跨行单元格占住后面的位置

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

![Q2 占住 May 和 April 两行的第一列，April 行的三个单元格从第二列开始](resources/table-rowspan-quarter.svg)

若 April 行仍写四个单元格，最后一个会落到第五列。`scope="rowgroup"` 说明 `Q2` 是整个 `tbody` 的标题。

### 窄屏上让表格自己横向滚动

列多的表在窄屏上放不下时，让表格区域单独横向滚动。这样用户看右侧列时，表外的标题和按钮仍留在屏幕内。给滚动区一个可读的名称，并让键盘用户能聚焦到这个区域后横向滚动。

~~~html
<div class="table-scroll" role="region" aria-label="Monthly orders table scroll area" tabindex="0">
  <table>…</table>
</div>
~~~

~~~css
.table-scroll { overflow-x: auto; }
~~~

`tabindex="0"` 把这个容器加到后面要走的 Tab 路线上。滚动容器会怎样影响周边布局，见[哪些声明会建立 BFC，各带什么副作用](./box-model-and-normal-flow.md#哪些声明会建立%20BFC，各带什么副作用)。

## 焦点顺序跟随源码

键盘用户按 Tab 在可聚焦元素之间移动，这条路径叫 sequential focus navigation (顺序焦点导航)。屏幕阅读器线性阅读时还会经过标题、段落和单元格等不能用 Tab 到达的内容。对本页的普通 HTML 结构，两条路线默认都以 DOM 中的文档次序为基础。下列规则具体决定哪些节点会进入 Tab 顺序。

具体有三条规则：

1. 带 `href` 的链接、可用的按钮和表单控件通常按文档次序进入 Tab 顺序。
2. `tabindex="0"` 把本来不可聚焦的元素按源码位置加入 Tab 顺序；`tabindex="-1"` 让元素可被脚本 `focus()`，但不进入 Tab 顺序。表单出错后把焦点移到错误摘要，用的就是后者。
3. 正数 `tabindex` 会让这些元素排在所有 `tabindex="0"` 和原生可聚焦元素之前，按数值从小到大访问。它让焦点先跳到页面某处再回到开头，几乎总是破坏顺序，不要用。

### 视觉重排的代价

报表页的源码把“最近优先”写在前面。若要把“最早优先”放在左边，可以用 Flexbox 的 `order` 把它在屏幕上往前移，文档次序仍保持原样。`flex-direction: row-reverse`、Grid 的放置规则和绝对定位也有这种区别。

~~~css
#sort-controls { display: flex; }
#sort-controls [data-sort="oldest"] { order: -1; }
~~~

视觉上从左到右是“最早优先 | 最近优先”，但按 Tab 时焦点先到右边的“最近优先”，再往左跳到“最早优先”；屏幕阅读器也先读“最近优先”。看着屏幕操作的键盘用户会觉得焦点在乱跳。

修法是直接调换两个按钮在 HTML 里的顺序，让源码顺序就是想要的阅读顺序，再删掉 `order`。视觉移动只适合不改变阅读意义的场合，例如纯装饰元素。

> [!info] 草案：`reading-flow` 与 `reading-order`
> 给这两个按钮调一次源码顺序就够了。如果同一组卡片在不同列数下采用不同的视觉顺序，固定 DOM 顺序就未必能对齐每种布局。CSS Display Level 4 草案提供 `reading-flow`（用于容器）与 `reading-order`（用于项目），由 CSS 指定阅读和顺序焦点导航的次序，DOM 结构仍在原位。Chrome 从 137 起提供支持，采用前要在目标浏览器和读屏环境核对，也要让忽略这两条属性时的源码顺序仍然可用。

### 焦点要看得见、不被盖住

浏览器默认焦点框清楚时可以直接保留。如果要统一主题，用 `:focus` 能为所有焦点加样式，鼠标点按钮时也会出现。有些互动只需在用户需要位置提示时显示额外轮廓。这时可以用 `:focus-visible` 保留清晰的键盘提示，同时让浏览器决定其他情况下是否需要它：

~~~css
#sort-controls button:focus-visible {
  outline: 3px solid #1a5fb4;
  outline-offset: 2px;
}
~~~

`:focus-visible` 只在浏览器判断用户需要看到焦点时匹配，例如键盘操作；鼠标点击按钮时通常不显示焦点框。获得焦点的元素也不能被吸顶的页头、页脚或浮层完全盖住，否则用户按了 Tab 却找不到焦点。

## 状态不能只靠颜色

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

切换排序时，脚本重排行，并把当前按钮的 `aria-pressed` 设为 `true`，另一个设为 `false`。CSS 直接按同一属性加边框和字重，所以每个按钮的可见样式和读屏状态用的是同一份信息。表单错误也要同时照顾可见文字和程序可读的状态，见[表单控件怎样命名、提交和校验？](./accessible-forms-and-submission.md)。

## 用户输入按文字显示

如果模板里要显示 `Orders < 100`，可以在 HTML 正文中写 `Orders &lt; 100`。`&lt;` 是 character reference (字符引用)，浏览器会把它解码成 `<`。同理，`&amp;` 显示 `&`，`&nbsp;` 产生不换行空格。解析 `<script>` 和 `<style>` 内容时，字符引用不会像正文那样解码。

字符引用是写源码的手段，不是安全显示动态字符串的手段。报表标题、负责人姓名这类来自用户的值，要通过 DOM 的文本接口（如 `textContent`）写进页面，浏览器只把它当文字；不要把拼接好的字符串交给 `innerHTML` 当标记解析。几种内容接口的区别见[怎样查询和修改 DOM？](../browser/dom-queries-and-updates.md)，不可信文本的安全显示见[不可信报表标题怎样安全显示？](../../engineering-foundations/services/sessions-and-browser-boundaries.md#不可信报表标题怎样安全显示？)。

## 结构定好之后，表单和样式从这里接手

到这里，报表页有了能被正确解释的骨架、可跳转的标题和 landmark、带行列标题的真表格，以及与视觉一致的源码顺序；排序按钮和对账状态都不只靠颜色。

下一步给报表页加一张筛选表单。问题变成：控件的名字从哪来，用户的选择怎样变成 URL 查询串，出错时又怎样让所有人都发现？见[表单控件怎样命名、提交和校验，才对所有人可用？](./accessible-forms-and-submission.md)。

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
