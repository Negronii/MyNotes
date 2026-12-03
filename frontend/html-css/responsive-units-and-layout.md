# 页面怎样响应视口、容器和用户设置？

前几章给报表外框填了 `1120px`、给筛选面板填了 `360px`，便于看清空间怎样分配。实际页面拿掉这些固定宽度后，需要应付两种变化。侧栏和主栏能否并排看整个视口。同一个筛选表单能否横排，要看它实际分到多宽。用户调大字号后，这些选择还可能改变。本章先找每种长度的参照，再决定规则该响应谁。

## 长度单位各参照什么

外框曾用 `14rem` 给侧栏分空间。字号从 `16px` 变为 `20px` 后，这个宽度由 `224px` 变为 `280px`。想判断其他尺寸是否也会跟着变，先看每个单位依赖哪个量。

| 单位 | 参照 | 常见用途 | 要记住的边界 |
| --- | --- | --- | --- |
| `px` | CSS reference pixel (CSS 参考像素) | 边框、精确间距 | 不保证画成一个物理设备像素，见文末细线一节 |
| `%` | 该属性定义的参照盒或参照值 | 流动宽度、偏移 | 每个属性的百分比基准不同，不能只看符号 |
| `em` | 使用该值的元素的计算字号；用在 `font-size` 上时取继承来的字号 | 随文字缩放的局部间距 | 嵌套字号会逐层相乘 |
| `rem` | 根元素的计算字号 | 跨组件一致的文字相对尺寸 | 在[查询条件](#同一个%20em%20和%20rem%20在查询条件里参照不同)里要看是哪种查询 |
| `vw` / `vh` | 默认 large viewport (大视口) 宽、高的 1% | 视口区域 | 视口不是内容盒；移动端工具栏展开时，`100vh` 可能大于可见高度 |
| `svh` / `lvh` / `dvh` | small (小)、large (大)、dynamic (动态) 视口高度的 1% | 移动端全高界面 | 要选是否随浏览器工具栏伸缩 |
| `vmin` / `vmax` | 默认大视口短边 / 长边的 1% | 随方向变化的尺寸 | 不表示内容容器宽度 |

几个演算：

- 初始字号与根字号都是 `16px` 时，`1.5rem = 24px`；把根元素计算字号改为 `20px` 后，普通声明里的 `5rem = 100px`。
- `em` 用在 `font-size` 上会逐层相乘：父级 `16px`，子元素 `font-size: 1.25em` 得 `20px`，孙元素再写 `1.25em` 得 `25px`。`rem` 让一组声明共用根字号，没有这种累积。
- `rem` 用在根元素自己的 `font-size` 上时，为避免循环引用，参照初始字号。

页面用 `px` 把根字号写死（如 `html { font-size: 16px; }`），会覆盖用户在浏览器里设置的基础字号偏好。用百分比写根字号，如 `html { font-size: 125%; }`，结果按用户的初始字号缩放，保留了这份偏好。

若用视口单位给导出遮罩定高度，先考虑移动浏览器自己的工具栏。假设工具栏收起时能看到 `760px` 高，展开时能看到 `700px` 高。`100vh` 或 `100lvh` 按 `760px` 算，工具栏展开后底部有 `760 − 700 = 60px` 会落在可见区域外。想让底部按钮始终可见，可以用 `100svh` 按 `700px` 排，工具栏收起后空出 `60px`。用 `100dvh` 则在 `700px` 与 `760px` 之间随可见高度变化，面板也会重新布局。

## 100vw 和 100% 为什么不同

假设报表区用了局部滚动，却给区内的子项写 `width: 100vw`，子项可能被裁掉一截。`100vw` 在下面的例子里按视口宽度算，`width: 100%` 则按滚动容器提供的内容宽度算。滚动条会占用后者的空间。接下来的独立实验只留这两个尺寸参照。

> [!example] headless Chrome 157.0.8103.51 的内部滚动区域
> 视口 `700px`。内部 `<section>` 设 `width: 700px; height: 100px; overflow-x: hidden; overflow-y: auto; scrollbar-gutter: stable`，内容高 `202px`。经典垂直滚动条在容器内预留 `15px`，容器内容宽 `685px`。子项写 `width: 100vw` 得 `700px`，比容器内容宽多出 `15px`（被 `overflow-x: hidden` 裁掉）；写 `width: 100%` 得 `685px`。
>
> 数值取决于本机滚动条样式；overlay scrollbar (覆盖式滚动条) 不占宽度，就没有差异。整页滚动条的情况不同：CSS Overflow 规定根元素的 `scrollbar-gutter` 作用于视口，`vw` 与整页滚动条的关系要在目标浏览器里另行检查，不能套用这个内部容器的结果。

普通块要填满当前内容区，可以沿用[面板的 `width: auto`](./box-model-and-normal-flow.md#不写%20width%20时，块盒怎样放满父级)。若要显式用 `width: 100%`，`box-sizing: border-box` 会把边框和内边距算在这 `100%` 内，外边距仍要另外留空间。

## 同一个 em 和 rem 在查询条件里参照不同

有时宽度变化需要换一条规则，例如 `@media` 根据视口决定整页布局，`@container` 根据祖先容器的尺寸决定里面的控件布局。两种查询都可用相对字号的单位，但参照不同。这里的初始字号指浏览器按用户设置提供的基础值，页面声明可以另外改变根元素的计算字号。

| 使用位置 | `em` 的参照 | `rem` 的参照 |
| --- | --- | --- |
| 普通样式声明 | 使用该值的元素的计算字号，用在 `font-size` 上时取继承字号 | 根元素计算字号 |
| `@media` 条件 | 初始 `font-size` 值 | 初始 `font-size` 值 |
| `@container` 尺寸条件 | 被选中的查询容器的计算字号 | 根元素计算字号 |

## 三种响应机制怎样选

| 需要响应的变化 | 机制 | 报表页里的例子 |
| --- | --- | --- |
| 整个视口的宽度、方向或用户偏好 | `@media` | 窄视口把侧栏 + 主栏改为单列，区域按源码顺序堆叠 |
| 组件自己分到的宽度 | `@container` | 同一筛选表单在宽主栏里横排，在窄面板里竖排 |
| 重复项目随可用宽度换列 | Grid `repeat(auto-fit, ...)` | 摘要卡有空间就放下一列，不写断点 |

选择断点时可以用内容检验，例如侧栏和主栏并排时，主栏是否还容得下筛选按钮和结果。

### @media：按视口切换外框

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

过宽的内容仍在主栏内部处理，侧栏之后的主轨道沿用[上一章的 `minmax(0, 1fr)`](./flex-and-grid-layout.md#自动最小尺寸让项目拒绝收缩)。初始字号为 `16px` 时，`48 × 16 = 768px`。`max-width` 含等号，正好 `768px` 时是单列。仅把页面根字号改成 `20px` 时，`14rem` 侧栏会变成 `280px`，查询条件仍按初始字号算成 `768px`。用户在浏览器里把初始字号改成 `20px` 时，查询才会用 `48 × 20 = 960px`。

### @container：按组件自身宽度切换

同一视口里，`600px` 宽的主区和 `360px` 宽的面板可能都放了筛选表单。媒体查询会让两份表单一起切，无法根据它们各自的空间选择横排或竖排。可让外面的 `.report-panel` 成为 inline-size query container (行内尺寸查询容器)，里面的字段按面板分到的宽度切换 Grid。横向书写时，条件里的 `inline-size` 量面板内容盒的宽度，纵向书写时量内容盒的高度。

查询某个容器时，可以改它后代的样式。未命名的 `@container` 从被设置样式的后代往外找最近的合格容器，需要锁定特定的外层容器时可用 `container-name` 命名。这里由 `.report-filter-fields` 查外层面板，所以整组字段能随摆放位置切换。

沿用[表单一章](./accessible-forms-and-submission.md)的字段和值。把起始月份和地区分别包进 `label`，让控件与标签一起进同一个格子。状态组是第三个项目，提交按钮留在项目组后面。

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

### auto-fit：不写断点的换列

筛选表单要在两套明确的布局间切换。摘要卡只要在空间足够时多放一列，直接复用[自动重复轨道](./flex-and-grid-layout.md#auto-fit%20与%20auto-fill%20按宽度决定列数)，由可用宽度、列下限与间距决定列数。

## 用 clamp 让字号连续变化

像图标一样需要按视口等比缩放的尺寸，可以直接用 `vw`，例如 `1000px` 宽时 `20vw` 是 `200px`。标题字体若只用 `vw`，在很窄的屏幕上会继续变小。若希望报表标题在宽屏大一些、窄屏仍可读，可以用 `clamp(最小值, 首选值, 最大值)` 限制缩放范围。

~~~css
.report-title {
  font-size: clamp(1.25rem, calc(2vw + 0.75rem), 2rem);
}
~~~

根字号 `16px` 时，下限 `1.25rem = 20px`，上限 `2rem = 32px`，`0.75rem = 12px`：

| 视口宽度 | `2vw + 0.75rem` | 最终字号 |
| --- | --- | --- |
| `300px` | `6 + 12 = 18px` | `20px`，下限生效 |
| `600px` | `12 + 12 = 24px` | `24px`，随视口变化 |
| `1000px` | `20 + 12 = 32px` | `32px`，正好到上限 |
| `1200px` | `24 + 12 = 36px` | `32px`，上限生效 |

首选值里的 `2vw` 让字号随视口连续变化，`0.75rem` 让根字号变化也能反映到结果上。表里的 `20px` 和 `32px` 只对应根字号 `16px`，根字号变化后两条边界也会跟着变。

## 文字放不下时怎样省略和裁切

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

前面工具栏在 `360px` 宽时只给报表名留出 `141px`，此时已经满足第 1 条。省略号没有出现时，先检查是不是外层项目还被内容撑宽，参见[工具栏的内外两层示例](./flex-and-grid-layout.md#工具栏：报表名增长后截断)。

### 多行摘要按行数裁切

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

## 细线：1px 何时等于一个设备像素

`1px` 是一个 CSS 参考像素，不保证画成一个物理设备像素宽的线。effective device pixel ratio (DPR，有效设备像素比) 约为 2 时，一个 CSS 像素对应两个设备像素，`0.5px` 名义上约等于一个设备像素；实际绘制还受页面缩放、边缘对齐和栅格化影响。所以用小数宽度的边框或阴影画 hairline (细线) 只是视觉技巧，要在目标设备上检查效果：

~~~css
.hairline {
  box-shadow: 0 0 0 0.5px #d9d9d9;
}
~~~

## 布局之后：收起一块内容会影响什么

摘要随可用宽度换列和裁切后，仍可以保留一个“查看详情”按钮来打开全文。关闭详情时，什么时候让焦点回到按钮，什么时候拿掉页面中的面板？下一章[隐藏内容时，布局、指针、焦点和读屏各受什么影响](./hiding-content-and-focus.md)沿这个操作往下走。

> [!info]- 来源
> - **绝对、相对与视口单位，`clamp()`**（“长度单位各参照什么”“用 clamp 让字号连续变化”）：W3C CSS Values and Units Module Level 4，Working Draft 2024-03-12，§§6.1–6.2，<https://www.w3.org/TR/css-values-4/>；并核对 CSSWG 编辑草案 2026-08-24，<https://drafts.csswg.org/css-values-4/>。包括 `px`、`em`、`rem`、`vw`/`vh`、`svh`/`lvh`/`dvh`、`vmin`/`vmax`、根元素 `font-size` 上的 `rem`。
> - 移动端工具栏对 `100vh` 的影响、小视口与动态视口单位的取舍见 [web.dev — The large, small, and dynamic viewport units](https://web.dev/blog/viewport-units)。
> - **媒体查询中的相对单位按初始字号求值**（“同一个 em 和 rem 在查询条件里参照不同”“@media”）：W3C Media Queries Level 5，Working Draft 2026-02-19，§1.3，<https://www.w3.org/TR/mediaqueries-5/>。核对日期 2026-11-12。
> - **查询容器、`container-type: inline-size` 的包含效果、容器条件中的 `em`/`rem`**（“同一个 em 和 rem 在查询条件里参照不同”“@container”）：W3C CSS Conditional Rules Level 5，Working Draft 2025-10-30，§§5、6.1，<https://www.w3.org/TR/css-conditional-5/>。核对日期 2026-11-12。
> - **根元素 `scrollbar-gutter` 作用于视口；文本溢出；`line-clamp` 与 `-webkit-line-clamp`**（“100vw 和 100% 为什么不同”“文字放不下时怎样省略和裁切”）：W3C CSS Overflow Level 3，Working Draft 2025-10-07，§§3.1、5.1，<https://www.w3.org/TR/css-overflow-3/>；CSS Overflow Level 4，Working Draft 2023-03-21，§5.1，<https://www.w3.org/TR/css-overflow-4/>；并核对 CSSWG 编辑草案 2026-10-16，§§5.1、5.1.1，<https://drafts.csswg.org/css-overflow-4/>。
> - **Flex/Grid 自动最小尺寸**（“文字放不下时怎样省略和裁切”的链接说明）：W3C CSS Flexible Box Layout Level 1，Candidate Recommendation Draft 2025-10-14，§4.5，<https://www.w3.org/TR/css-flexbox-1/>；CSS Grid Layout Level 2，Candidate Recommendation Draft 2025-03-26，§6.6，<https://www.w3.org/TR/css-grid-2/>。核对日期 2026-11-12。
> - **本地探针**（各 `[!example]` 与 `line-clamp` 支持）：headless Chrome `157.0.8103.51`。根字号 `20px`、查询容器字号 `10px` 时 `30rem` 在 `601px` 匹配、`30em` 在 `301px` 匹配；`CSS.supports()` 对 `line-clamp` 返回 `false`、对 `-webkit-line-clamp` 返回 `true`；`700px` 视口内部滚动区域（内容高 `202px`）中 `100vw`/`100%` 子项为 `700px`/`685px`。不代表根元素视口滚动条的行为，也不能替代目标浏览器矩阵检查。
