# 图标该用行内 SVG、外部图片、雪碧图还是图标字体？

上一章用报表状态图标比较了缓存粒度。写页面时，还得确定图标要给用户传达什么、是否需要变色，再决定把它写进页面还是作为文件请求。下文在 `/reports/42` 上分别试用 inline SVG (行内 SVG)、外部 SVG 图片、CSS sprite (雪碧图)和 icon font (图标字体)。示例的图标路径都挂在 `/reports/` 下。

- 工具栏“添加筛选条件”按钮的加号图标，要随主题和按钮状态换色；
- “编辑报表”按钮的铅笔图标，外形和颜色固定，多个页面复用；
- 一组 8 个小型状态图标（例如“等待处理”），多个报表页共用，不同页面取用的数量不同。

## 图标在控件里承担名称吗？

把“编辑报表”从文字按钮换成只有铅笔的按钮，用户仍需要知道这个按钮会做什么。accessible name (可访问名称)就是辅助技术用来识别按钮的名称。按钮内的文字、图片的替代文本或显式提供的名称都可能成为它的来源。写在按钮旁边的文字不会自动成为按钮的名称，需要显式关联。

- **按钮里已有可见文字。** 图标只是装饰，应从辅助技术的呈现中隐藏：SVG 和字体字形写 `aria-hidden="true"`，`<img>` 写 `alt=""`。
- **没有文字的图标按钮。** 名称要放在按钮上，例如 `<button aria-label="编辑报表">`，不能让图案本身成为唯一的说明。
- **图标自己承载信息。** 如果状态只用图形表示，可以用 `<img alt="失败">` 传达含义，或补上可见的“失败”文字，再把图形当装饰。

`alt` 按用途写的完整规则见[图片和音视频该怎样写语义、定地址、选文件和定加载时机？](../browser/images-and-media-loading.md)。

## 要跟随按钮状态变色：行内 SVG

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

## 外形固定、多页复用：外部 SVG 图片

“编辑报表”的铅笔外形固定，多个页面重复使用。把它存成独立 SVG，用 `<img>` 引用同一个 URL，浏览器就能按 URL 缓存、跨页面复用：

~~~html
<button type="button">
  <img src="/reports/assets/edit-report.svg" width="16" height="16" alt="">
  <span>编辑报表</span>
</button>
~~~

按钮已有可见文字，所以 `alt=""`。

作为图片载入的 SVG 是一份独立文档。页面 CSS 可以给 `<img>` 定尺寸，不能选中里面的路径，SVG 内部的 `currentColor` 也不会继承按钮颜色。若需要直接控制路径的填充色，可以用上节的行内写法。

## 一组小图总是一起出现：CSS Sprite

回到上一章的 8 个状态图标。列表页只用第 1 个，详情页要用齐 8 个。若图标是独立图片，空缓存时两个页面分别要取 1 个和 8 个文件。也可以把它们排进一张 sprite sheet (精灵图集)，让每个图标的盒子只露出自己要用的一格，详情页就只取一张图。下面先算盒子怎样露出“等待处理”所在的第 7 格。

本章的合成图集是 `64 × 32px`，每格 `16 × 16px`，4 列 2 行，共 8 格。坐标 `x`、`y` 是每格左上角的位置，以图集左上角为原点，单位 CSS px。右侧的小盒子大小固定，移动的是它背后的整张背景图：

![将图集向左移动32、向上移动16后，第七格进入固定的16乘16视窗](resources/css-sprite-crop.svg)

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
- **缓存耦合。** 浏览器按图集文件复用缓存，即使页面只露出一格，也要先取得整张图。改一格后两个页面分别怎样更新，见[图集和独立图标的缓存对照](hashed-release-and-caching.md#例子：图集和独立图标，缓存粒度差在哪里？)。那一节先推演换 URL 的结果，再实测内容不变时的冷、热缓存请求。

## 已有一套图标字体：保住名称和后备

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

## 怎样选？

| 需求 | 优先选择 | 代价 | 选错的信号 |
|---|---|---|---|
| 颜色或描边随控件状态、主题变化 | 行内 SVG + `currentColor` | 每个页面都内嵌一份标记，没有独立 URL 可缓存 | 同一图标在很多页面重复内嵌，HTML 明显变大 |
| 外形固定，多页面复用，各图标独立更新 | 外部 SVG `<img>` | 空缓存时逐文件请求，页面 CSS 无法选中路径 | 为了换填充色复制出多份几乎相同的文件 |
| 一组图标总在大多数页面一起出现，更新节奏相同 | CSS Sprite（先测再用） | 坐标与缓存都按整张图集耦合 | 多数页面只用一两格，或经常只改一格 |
| 已有并已加载的图标字体 | 继续用，字形 `aria-hidden`，名称给文字 | 字体加载失败时字形缺失；字体可能含未用字形 | 只为几个图标新引入整套字体 |

同一个按钮换载体之后，仍需要保住用户能找到它的名称。

## 下一步接手什么？

选好载体之后，测试可以沿用用户找到控件的方式。比如铅笔图片改成行内 SVG，测试仍可按按钮角色和“编辑报表”这个名称定位。接下来的[前端测试章](frontend-testing-strategy.md)把同样的办法用在报表的排序按钮上，并在真实浏览器里检查地址与 Back。

> [!info]- 来源
> - 外部 SVG 作为图片是独立文档，不继承宿主属性：W3C [SVG 2，Embedded content](https://www.w3.org/TR/SVG/embedded.html)；`<img>` 替代文本：[WHATWG HTML Living Standard，Images](https://html.spec.whatwg.org/multipage/images.html#the-img-element)，核对于 2026-11-12。支持“外形固定、多页复用：外部 SVG 图片”。
> - `currentColor` 的计算与使用：[W3C CSS Color Module Level 4，2026-10-07 CRD，§4.4](https://www.w3.org/TR/2026/CRD-css-color-4-20261007/#valdef-color-currentcolor)；SVG 的 `color` 为 `fill` 提供 `currentColor`、行内 SVG 接受 HTML 文档的继承值：[W3C SVG 2，§§13.2–13.3](https://www.w3.org/TR/SVG/single-page.html#ColorProperty)；`viewBox` 将内部坐标映射到视区：[W3C SVG 2，§8.6](https://www.w3.org/TR/SVG/coords.html#ViewBoxAttribute)。
> - `background-position` 的定位语法：[W3C CSS Backgrounds and Borders Module Level 3](https://www.w3.org/TR/css-backgrounds-3/#the-background-position)，核对于 2026-11-12。图集为 4 列 × 2 行、每格 16px 的合成数据，偏移按该几何直接计算。
> - 隐藏装饰内容与控件名称：[W3C WAI-ARIA 1.2，`aria-hidden`](https://www.w3.org/TR/wai-aria-1.2/#aria-hidden)、[Accessible Name and Description Computation 1.2](https://www.w3.org/TR/accname-1.2/)；背景图与功能图片的文本：[WAI Images Tutorial](https://www.w3.org/WAI/tutorials/images/)。
