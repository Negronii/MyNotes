# Flex 和 Grid 怎样把空间分给每个项目？

[上一章](./box-model-and-normal-flow.md)让一个筛选面板占满父级的一行。本章要让几个盒子共享这一行。先学 Flexbox (弹性盒布局) 和 Grid (网格布局) 怎样分配空间，再用它们排报表页的外框、工具栏和摘要卡。外框分给 `<main>` 的空间，会成为后两者计算宽度的起点。例子里的尺寸用于手算，实测值另标浏览器版本。

## 一条轴还是共同的列

只要内容自上往下排，普通流就够了。工具栏若用 `inline-block` 横排，显式宽度容易表达固定区，但剩余空间得另外算给报表名，还要处理源码空白产生的间隙。摘要区若按行各写一个横排，各行又可能得出不同列宽。这两种需求分别需要分配一行内的余量、在多行之间共享列宽。

选型先看项目之间要怎样对齐：

- **Flex** 沿一条 main axis (主轴) 给同一排项目分配空间，适合放链接、报表名和导出按钮的工具栏。换行后每条 flex line (弹性行) 各算各的尺寸，行与行之间没有共用的列宽。
- **Grid** 为整体定义一组行和列，项目按这些行列落进格子。摘要卡要跨行对齐成列，适合 Grid。

外框的“固定侧栏 + 伸缩主栏”两种都能写，可以用同一份输入比较。安排视觉位置前，先把 HTML 按预期的阅读和键盘操作顺序写好，[排序按钮的重排](./semantic-structure-and-accessibility.md#视觉重排的代价)演示了两种顺序不一致会怎样。

## Flex 怎样在一条主轴上分配空间

`display: flex` 或 `inline-flex` 创建 flex container (弹性容器)。直接子元素只要留在流里，就作为 flex item (弹性项目) 参与分配。直接写在容器里的非空白文本会被包进匿名项目。

分配空间前先找主轴。`flex-direction: row` 沿文字排列的行内轴分配，`column` 沿行与行排列的块轴。cross axis (交叉轴) 和主轴垂直，main size (主尺寸) 与 cross size (交叉尺寸) 分别量两条轴上的大小。图用横向从左往右书写的 `row` 举例，所以主尺寸是宽度，改成 `column` 就改为分配高度。轴的物理方向随书写模式和 `direction` 变化，`row-reverse` / `column-reverse` 可反转主轴起止。

![默认横向书写模式、direction:ltr、flex-direction:row 下 Flexbox 的两轴方向和项目排列；图中标出 main-start、main-end、cross-start、cross-end](resources/flex-axes.svg)

| 属性 | 负责什么 |
| --- | --- |
| `flex-direction`、`flex-wrap` | 主轴方向；是否允许产生多条弹性行 |
| `flex-basis` | 项目的基础尺寸 |
| `flex-grow` | 有正剩余空间时的增长比例 |
| `flex-shrink` | 空间不足时的收缩权重 |
| `gap` | 项目间距，先从容器可用空间里扣除 |
| `order` | 改变视觉顺序，不改 DOM 顺序 |

对齐属性（`justify-content`、`align-*`）在尺寸确定之后才起作用，放在[对齐与流内居中](#对齐与流内居中)一节。

### 三步算出每个项目的主尺寸

在一条弹性行里，先判断整体要变宽还是变窄，再算每个项目实际拿到多少。两个计算用的起点不同。

1. **取基础尺寸，再应用限制。** 例如用 `content-box` 的项目设 `flex-basis: 200px`，内容的 flex base size (基础尺寸) 就是 `200px`。把基础尺寸限制在项目的最小和最大尺寸之内，这个用于判断全行方向的值叫 hypothetical main size (假设主尺寸)。
2. **决定增长还是收缩。** 把各项目的假设主尺寸、内边距、边框、外边距和项目间的 `gap` 都算进去，与容器的主轴可用尺寸比较（已经包含在项目尺寸里的边框和内边距只算一次）。有余量就增长，装满或超出就走收缩分支。
3. **分差额，再处理限制。** 先固定这一方向上伸缩系数为零或基础尺寸已经超限的项目。其余项目从基础尺寸出发，按 `flex-grow` 比例分余量，或按 `flex-shrink × 项目内容的基础尺寸` 分摊不足。这样收缩系数相同时，大项目承担更多缩减。若分配后超出了最小或最大限制，就按超限情况冻结一部分项目，再把余下的差额分给其余项目。

即使有空间也可以不全用完。例如所有项目的 `flex-grow` 合计只有 `0.5`，又都没有触及尺寸限制，它们合计只分走一半的余量。

用两个空盒单独看一次收缩。容器内宽 `256px`，`gap` 已占 `16px`，所以两项可用 `240px`。基础尺寸分别为 `200px` 和 `100px`，收缩系数都是 1，第一项最窄 `180px`。从图的①读到④，注意每轮的 `16px` 间距都保留，竖虚线标出容器右缘。

![flex 收缩分配四步：基础尺寸 200+16+100 超出 60px；按 2:1 暂定 160 和 80；第一项低于 min 180 被冻结；第二项分得剩余 60px，合计 256px](resources/flex-shrink-freeze.svg)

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

### flex 简写各代表什么

示例的 `flex: 0 1 200px` 一次写好 `flex-grow flex-shrink flex-basis`，依次表示不增长、按系数 1 收缩、从 `200px` 起算。`flex-basis: auto` 则先看项目是否写了明确的主轴尺寸，未指定时按内容定基础尺寸。

| 写法 | 等价于 | 含义 |
| --- | --- | --- |
| `flex: 1 1 0` | 同左 | 用零作基础尺寸参与空间分配，仍受最小尺寸约束。本章的主栏和报表名都用它 |
| `flex: 1` | 规范中为 `1 1 0` | 单值正数表示零基准；浏览器的计算值可能是 `0%`，见下方实例 |
| `flex: auto` | `1 1 auto` | 按 `auto` 取基础尺寸，允许增长和收缩 |
| `flex: none` | `0 0 auto` | 按基础尺寸排布，不增长也不收缩 |
| `flex: initial` | `0 1 auto` | 有剩余时不增长，空间不足时可收缩到最小尺寸 |

能缩到多小还要看项目的自动最小尺寸，见[自动最小尺寸让项目拒绝收缩](#自动最小尺寸让项目拒绝收缩)。

> [!info] 实例：Chromium 157 中 `flex: 1` 与 `flex: 1 1 0` 的差异
> 本机 headless Chrome `157.0.8103.51` 的 `getComputedStyle()` 把 `flex: 1` 的基础尺寸报告为 `0%`，把 `flex: 1 1 0` 报告为 `0px`。在自动高度的列容器里，容器高度要靠子项算，子项的百分比却要先知道容器高度，无法直接求出。此时百分比基础尺寸按内容处理。两个项目的内容高 `40px` 和 `20px`，都设了 `min-height: 0; overflow: hidden`。用 `flex: 1` 时基础尺寸按内容取 `40px` 和 `20px`，容器高 `60px`。用 `flex: 1 1 0px` 时零这个基准已知，两项和容器都是 `0px`。需要确定的零基准时可写三值形式。

## Grid 轨道怎样定尺寸

`display: grid` 或 `inline-grid` 让容器按行和列排布子项，一行或一列叫一条 track (轨道)。Grid 先解决每条轨道有多宽或多高，再把这部分空间交给格子里的项目。用 `grid-template-columns` / `grid-template-rows` 可显式定义轨道，放置项目超出已有网格时也会生成隐式轨道。轨道尺寸可以这样指定。

- 固定长度，如 `14rem`：适合不变的导航。
- `fr`：按比例分配剩余空间，但每条轨道仍要满足自己的最小和最大尺寸。
- 由内容决定。以列宽为例，`min-content` (最小内容尺寸) 是用尽可换行位置后还需要的宽度，比如未允许长词断行时，要容下最长的词。`max-content` (最大内容尺寸) 是不主动换行时所需的宽度。`auto` 和 `fit-content()` 会参考内容尺寸和可用空间，结果还受显式约束影响。
- `minmax(最小, 最大)`：分别给轨道定下限和上限。

关键的一条：单独写的 `1fr` 等价于 `minmax(auto, 1fr)`，下限是 `auto`，不是零。下一节的问题就从这里来。

## 自动最小尺寸让项目拒绝收缩

外框宽 `1120px`，固定侧栏 `224px`、间距 `16px`，看起来主栏能用 `880px`。可是如果主栏里有一段 `920px` 宽又无法断行的内容，`1fr` 主栏可能被撑到 `920px`。分配算法能算出应得的空间，项目的自动最小尺寸还会限制它能不能接受这个结果。

Flex 和 Grid 项目的 `min-width`、`min-height` 默认是 `auto`。在下面的条件成立时，`auto` 会给项目设定与内容有关的下限。

| 项目 | 自动最小尺寸取内容下限的条件 | 否则 |
| --- | --- | --- |
| Flex 项目（主轴方向） | 项目的 `overflow` 计算值不可滚动 | `0` |
| Grid 项目（按轴检查） | 项目的 `overflow` 计算值不可滚动，且至少跨过一条下限为 `auto` 的轨道。跨多条时，它们都不能是弹性轨道 | `0` |

本例的主栏是普通容器，没有指定宽度或宽高比，取内容下限时就是里面这段 `920px` 的不可断内容。排查其他项目时，显式尺寸和宽高比也可能参与计算。

这里看项目自己的 `overflow` 计算值。`hidden`、`auto`、`scroll` 属于可滚动值，表里的内容下限条件就不成立。`clip` 虽然也裁切，计算值还是不可滚动，因此单靠它解除不了下限。各种值怎样创建和裁切滚动区见[哪些声明会建立 BFC](./box-model-and-normal-flow.md#哪些声明会建立%20BFC，各带什么副作用)。

直接给项目写 `min-inline-size: 0`，Flex 和 Grid 都可以把项目缩窄。对本例只占一列的 Grid 主栏，还可以把那条轨道改为 `minmax(0, 1fr)`，让它失去触发项目内容下限的 `auto`。两种写法都只解决盒子可以变窄，盒内的长内容怎么处理仍要决定。

### 外框：1fr 主栏被长内容撑开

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

这里把占位内容裁掉，方便直接比较轨道宽度。真实链接需要完整显示时，可以用 `overflow-wrap: anywhere` 允许长词换行。若撑宽的是表格，用前面已经给表格加过的[局部横向滚动区](./semantic-structure-and-accessibility.md#窄屏上让表格自己横向滚动)保留列和表头。

同一外框用 Flex 写，沿用 `1120px`、`16px` 间距和 `14rem` 侧栏：

~~~css
.report-layout { display: flex; inline-size: 1120px; gap: 16px; }
.report-layout > nav { flex: 0 0 14rem; }
.report-layout > main { flex: 1 1 0; min-inline-size: 0; }
~~~

主栏有 `min-inline-size: 0` 时，零基础可以直接分到 `880px` 的余量。省略它则会触发 `920px` 的内容下限。留在这一层的 Grid 和 Flex 都能给主栏腾出 `880px`，后面的工具栏和摘要区就以这个宽度为宽屏输入。

### 工具栏：报表名增长后截断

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

省略号只隐藏视觉部分，文本仍在 DOM 中。报表名若要可点击，就用真实链接并保留完整的可访问名称，不要用截断后的字符串替换完整标题；还要确认裁切容器没有裁掉键盘焦点指示。单行省略的三个前提和多行裁切见[文字放不下时](./responsive-units-and-layout.md#文字放不下时怎样省略和裁切)。

## auto-fit 与 auto-fill 按宽度决定列数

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

Grid 先按 `min(100%, 15rem)` 给列定下限，再数这样的列和 `gap` 能放几组。主栏至少有 `15rem` 宽时，下限就是 `15rem`。容器比一列还窄时，下限退到容器宽度。卡片是 `.cards` 的直接子项，按顺序放进格子。`auto-fit` 折叠未用的列，余下的列再用 `1fr` 平分空间。

> [!example] 880px 主栏里的列数
> 根字号 `16px`，轨道下限 `15rem = 240px`，间距 `16px`。
>
> - 3 列需要 `3 × 240 + 2 × 16 = 752px`，放得下；4 列需要 `4 × 240 + 3 × 16 = 1008px`，放不下。所以最多 3 列。
> - 三张卡片：每列 `(880 − 2 × 16) ÷ 3 ≈ 282.67px`。第四张会进入下一行。
> - 两张卡片：仍能容纳 3 条重复轨道，但 `auto-fit` 折叠没有项目的第三条轨道及其相邻间距，两列各 `(880 − 16) ÷ 2 = 432px`。
> - 主栏缩到 `220px`：`min(100%, 15rem)` 取 `220px`，单列轨道宽 `220px`。
>
> headless Chrome `157.0.8103.51` 实测：三张各约 `282.66px`，两张各 `432px`，`220px` 容器中轨道 `220px`。

轨道宽度和卡片自身的尺寸约束是两回事：卡片若写了 `min-inline-size: 300px`，在 `220px` 轨道里仍会撑到 `300px` 并溢出轨道（同一探针实测）。

`auto-fill` 和 `auto-fit` 算出的重复次数相同，区别只在空轨道：`auto-fill` 保留空轨道的位置，两张卡片后留出一个空槽，卡片不被拉宽；`auto-fit` 折叠空轨道，让现有卡片伸展。

## 对齐与流内居中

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

Grid 版把项目在格内两个方向对齐；Flex 版分别沿主轴和交叉轴对齐。前提是容器比内容大，否则没有剩余空间可分。需要覆盖整个区域时，让容器从父级布局或轨道取得预期高度，不要给内容写固定尺寸。弹窗这类要脱离普通流的浮层，居中方式不同，见[未知尺寸浮层居中](./positioning-and-stacking.md#让未知尺寸的浮层居中)。

## 读懂旧布局手段

维护旧代码时会遇到这些写法，它们各有用途，但不是新布局的首选：

- **float (浮动)：** 本意是让文字绕排。父级怎样包住浮动、margin 怎样折叠，见[盒子和浮动怎样在流里排开](./box-model-and-normal-flow.md)。
- **表格布局：** `display: table-cell` 只借用表格的排版，不产生 HTML 表格的标题、行列语义。
- **inline-block (行内块)：** 源码里的空白会形成项目间隙，基线也会影响对齐。
- **绝对定位：** 适合把按钮锚定到卡片角落，但它脱离普通流，不参与父级尺寸计算，见[定位元素参照谁](./positioning-and-stacking.md)。
- **Bootstrap Grid：** 是框架的类名约定，不等同于 CSS Grid。先确认项目实际用的 Bootstrap 版本，再按对应官方文档选类名和断点。

> [!info]- 归档：Bootstrap 3.4.1 与 4.6 的网格（核对日期 2026-11-12）
> Bootstrap 3.4.1 用十二列系统：`.container` / `.container-fluid`、`.row`、`.col-xs-*` / `.col-sm-*` / `.col-md-*` / `.col-lg-*`，断点为 `<768px`、`≥768px`、`≥992px`、`≥1200px`。它的插件 JavaScript 需要先加载 jQuery，CSS 网格本身不需要。
>
> 归档截图展示的是 Bootstrap 4.6：它有 `.col-` 与 `.col-xl-`，并多了 `576px` 断点，不能用它推断 Bootstrap 3 的类名和断点。[打开归档 Bootstrap 4 网格截图](../../archive/front-end/0-1_Learning_Notes/CSS/grid.png)。
>
> 官方文档把两者都标为结束支持：3.4.1 的维护于 2019-07-24 结束，4.6.2 于 2023-01-01 结束。它们适合维护旧项目，不是新项目的默认选择。

## 下一步：脱离流的盒子参照谁

现在工具栏和摘要卡已经各自分到了空间。要把状态徽标贴在卡片角，或让导出弹窗盖在整个页面上，需要另外选参照来算坐标。工具栏则可以保留原来的占位，滚动时暂时贴顶。下一章区分这些要求，[定位元素参照谁，为什么大 z-index 还会被盖住](./positioning-and-stacking.md)。

> [!info]- 来源
> - **Flex 容器与项目、两轴、三步尺寸算法、冻结、`flex` 简写、自动最小尺寸**（“Flex 怎样在一条主轴上分配空间”“flex 简写各代表什么”“自动最小尺寸让项目拒绝收缩”）：W3C CSS Flexible Box Layout Module Level 1，Candidate Recommendation Draft 2025-10-14，§§4.1、4.5、6、7.1、8.3–8.4、9，<https://www.w3.org/TR/css-flexbox-1/>；并核对 CSSWG 编辑草案 2026-05-08，<https://drafts.csswg.org/css-flexbox/>。
> - **Grid 轨道尺寸、`1fr` 的自动下限、Grid 项目自动最小尺寸、`auto-fit` 折叠空轨道**（“Grid 轨道怎样定尺寸”“自动最小尺寸让项目拒绝收缩”“auto-fit 与 auto-fill 按宽度决定列数”）：W3C CSS Grid Layout Module Level 2，Candidate Recommendation Draft 2025-03-26，§§6.6、7.2.3、12，<https://www.w3.org/TR/css-grid-2/>。
> - **`hidden`/`auto`/`scroll` 是滚动容器、`clip` 不是**（“自动最小尺寸让项目拒绝收缩”）：W3C CSS Overflow Module Level 3，Working Draft 2025-10-07，§3.1，<https://www.w3.org/TR/css-overflow-3/>。核对日期 2026-11-12。
> - **`order` 与重排只改视觉顺序**（“一条轴还是共同的列”）：W3C CSS Display Module Level 3，Candidate Recommendation Draft 2026-06-05，§3.1，<https://www.w3.org/TR/css-display-3/>。
> - **焦点顺序需保留含义与操作关系**（同上）：W3C Understanding Success Criterion 2.4.3: Focus Order，<https://www.w3.org/WAI/WCAG22/Understanding/focus-order.html>。
> - **Bootstrap 网格与结束支持**（“读懂旧布局手段”归档 callout）：Bootstrap 3.4 Grid system，<https://getbootstrap.com/docs/3.4/css/#grid>；Bootstrap 3.4 JavaScript 插件依赖，<https://getbootstrap.com/docs/3.4/javascript/>；Bootstrap 4.6 Grid system，<https://getbootstrap.com/docs/4.6/layout/grid/>；官方结束支持说明，<https://getbootstrap.com/docs/4.6/end-of-life/>。核对日期 2026-11-12。
> - **本地布局探针**（各 `[!example]` 与 Chromium 实例）：headless Chrome `157.0.8103.51`。外框 `1fr` 主轨道 `920px`、合计 `1160px`，`minmax(0, 1fr)` 主轨道 `880px`；`auto-fit` 在 `880px` 容器中排出 3 × `282.66px` 或 2 × `432px`，`220px` 容器轨道 `220px`，`min-inline-size: 300px` 卡片为 `300px` 并溢出；冻结例 `180px`、`60px`；`flex: 1` 计算基础尺寸 `0%`、`flex: 1 1 0` 为 `0px`，列容器两项 `40px`/`20px`、容器 `60px` 对比全为 `0px`。
> - 工具栏的窄版和主栏版分别得到 `141px` 和 `661px`，用 headless Chrome `158.0.8127.89` 核对于 2026-12-03。
