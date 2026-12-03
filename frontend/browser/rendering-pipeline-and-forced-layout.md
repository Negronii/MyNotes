# DOM 改动后浏览器重做了什么，读几何值为什么会卡住脚本？

[点击处理器](./dom-events.md)已把报表的两个原有节点改成 April → May。屏幕还显示 May 在上方。要画出下一帧，浏览器得先知道哪些已有结果还能用、哪一行现在放在哪。如果处理器还想立即测量 April 的新位置，部分计算就可能在脚本返回前完成。本章把这条依赖关系从样式、布局讲到像素，再用它解释几何读数和强制布局。

## 从 DOM 到像素要更新哪几层？

新 DOM 给出了行序。要让 April 真的画到上面，还需要每一层把下一层要用的数据算出来。

1. **style (样式)**：CSS 规则匹配当前 DOM，为每个元素算出 computed style (计算样式)。
2. **layout (布局)**：为盒子求出尺寸与位置。
3. **paint (绘制)**：把几何、颜色、文字和图片变成有顺序的绘制操作。
4. **raster (栅格化)与 composite (合成)**：需要新像素时把绘制操作转成像素，再把各绘制表面组合成一帧交给显示。

图从处理器写入 DOM 开始。往下看，样式、布局和绘制怎样把这次写入带进画面，取决于原有结果还有哪些能复用。

![点击后的 DOM 状态怎样经过按需的样式、布局与绘制更新进入画面](resources/rendering-update.svg)

## DOM 节点和 CSS 规则怎样变成布局用的盒？

### 计算样式不是最终几何

`/reports.css` 到达后，CSS 解析器把文本变成样式表和规则，脚本可以用 CSS Object Model (CSSOM，CSS 对象模型)里的 `CSSStyleSheet`、`CSSRule` 访问它们。浏览器先把规则的选择器匹配到 DOM，再为每个元素算出属性的 computed value (计算值)。例如下一节的教学样式把标题字号设为 24px，行高设为 30px。如果两条规则都设置同一属性，裁决规则见[多条 CSS 声明冲突时谁赢，没有声明时值又从哪来？](../html-css/css-cascade-and-inheritance.md)。

标题即使知道了字号和行高，也要等布局给它分配可用宽度才能确定在哪里换行。`width: auto` 这样的计算值也要经过布局，结合所在容器等约束，才能得到 used value (使用值)。

### DOM 和盒不是一一对应

`display` 等属性决定一个元素生成什么盒，但 DOM 节点和盒不是一一对应的：

- `display: none` 的元素不生成盒（各种隐藏方式的差异见[隐藏内容时，布局、指针、焦点和读屏各受什么影响？](../html-css/hiding-content-and-focus.md)）。
- `display: contents` 的元素自己不生成盒，子元素照常生成。
- 一个文本节点换行后，会对应多个行内片段。

布局再按父容器约束和前面内容的尺寸，确定各个盒或片段的宽高、坐标和顺序。Blink 的 fragment tree (片段树)和 Gecko 的 frame tree (帧树)都是这类布局数据的具体表示。一个 DOM 节点可以不参与布局，也可以产生多个布局片段。

图里两路输入在计算样式处汇合。注意同一个 `#sort-controls` 怎样从 DOM 节点变成一个 flex 容器，其中的两个按钮由布局横向排开。图中的数值来自下一节的教学样式。

![DOM 节点和 CSS 规则经过匹配、计算样式、盒生成和布局约束，形成片段结构](resources/browser-basics-rules-to-layout.svg)

## 报表页的纵向布局可以手算

要算 April 换到哪里，先算出点击前两个行位的位置。沿用同一棵 `<main>` 子树，给它配一份尺寸固定的教学 CSS。规则清掉默认的标题上外边距和列表缩进，把摘要图变成独立的块，再把 `width`、`height` 统一解释为含内边距和边框的 `border-box` 尺寸。完整规则见[盒子的尺寸怎样计算，块和浮动怎样在流里排开？](../html-css/box-model-and-normal-flow.md)。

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
> ![720 CSS 像素视口中报表标题、图片、按钮行与两条列表项的纵向位置](resources/browser-basics-layout-geometry.svg)

这个例子里，点击只交换两个等高行的位置。April 移到 `306–340`，May 移到 `340–374`，前面各块的坐标照旧。如果改的是前面盒子的高度，后面的盒也要跟着移。摘要图能提前留出 `320×180`，在这里是因为 CSS 已给了明确的宽高。只有 HTML 宽高、还要让图片随容器缩放时，怎样留位见[图片的宽高属性](./images-and-media-loading.md#宽高属性怎样防止布局跳动？)。

## 布局结果怎样变成屏幕上的像素？

布局交出盒子和文字片段的几何。绘制还要决定每个位置画什么、按什么顺序画，例如先画一行的背景、再画文字。摘要图的盒子可以已经占位，真正的图像像素则要等图片可用。把这些绘制内容转成像素，再把各部分组装到一起，才能显示一帧。

之后的步骤因引擎而异，下面以一个公开实现为例。

### Chromium RenderingNG 实例

如果每次滚动都从头生成整个视口的像素，简单静止页尚可承受。报表滚动一小段时，这会反复栅格化大部分没变的内容。Chromium 的这条管线把绘制项和影响它们的变换、裁剪、滚动等属性交给合成器，再按图块生成和复用像素。每个图块要维护失效与资源占用。下图用于说明这种复用的粒度，章节中的测量只核对几何和布局次数。

按 Chromium RenderingNG 架构文档（核对于 2026-11-11）：

1. **Pre-paint** 计算 transform、clip、effect、scroll 四类 property trees (属性树)，并标记失效的显示项或图块。
2. **Paint** 按绘制顺序生成 display items (显示项)，把共享同一属性状态的显示项分组为 paint chunks (绘制块)。
3. **Commit** 把显示列表和属性树交给合成器；**layerize** 按可独立合成的视觉关系把绘制块组织成一层或多层。
4. **Raster** 把可见空间切成相邻的 tile (图块)，每个栅格任务处理覆盖到某个矩形图块的绘制项；互不依赖的图块可以并行。一个绘制项可以跨多个图块，各图块只得到自己那部分像素。长页面可以复用已栅格的图块，滚动时补画新进入视口的区域。
5. **Activate** 产生描述图块摆放和视觉效果的 compositor frame (合成帧)；**Viz** 汇总各可见表面的合成帧，由 GPU 执行 Draw 画出屏幕像素。

![同一报表从已提交的绘制数据与图层进入相邻 tile 栅格区域，再由合成帧描述标题、图片、按钮和两条列表项](resources/browser-basics-tiles-to-frame.svg)

图沿用点击前的报表布局。先在上半部分看一张摘要图从 `(24, 66)` 到 `(344, 246)`，跨了 2 列、3 行。每个相交的 tile 只生成自己范围内的图片像素，组成帧后看不到 tile 的边线。为便于手算，图用 `3×4` 的教学网格，宽 `3×240 = 720`，高 `3×100 + 98 = 398`，正好覆盖 `main`。视口比它高 `433 − 398 = 35px`。真实引擎按图层属性、视口、失效范围和设备条件安排图块。

Firefox 的公开说明也从 DOM/CSS 得到布局 frame，再生成 WebRender 显示列表、场景和帧，具体表示和进程安排不同。所以这些阶段名只描述 Chromium，不是网页标准规定的固定流水线。

## 一次改动会让哪些结果失效？

点击结束，April 和 May 在 DOM 中已交换。对刚才那份固定尺寸的布局，标题和图片还在原位，两行的几何对应关系需要更新。若 CSS 还按行号配色，行序变化也可能使一些旧样式失效。下表用几种改动对照会受影响的结果。

| 对报表页做什么 | 可能要更新什么 | 仅凭操作名称推不出什么 |
|---|---|---|
| 把两行从 May、April 调成 April、May | 受影响的样式、几何和绘制结果 | 失效范围取决于选择器依赖、布局关系与引擎优化 |
| 只把按钮文字颜色改成强调色 | 重算适用样式，更新相应绘制 | 尺寸和换行不变时，几何通常可复用 |
| 改宽度、字体或会占空间的内容 | 受影响盒子的尺寸和后续位置，再更新绘制 | 重新布局的范围不一定只限于被改的节点 |
| 改 `transform` 或 `opacity` | 某些实现路径可跳过布局，甚至复用绘制结果 | 不能凭属性名保证只走合成或使用 GPU |
| DOM 或样式写入后读取几何 | 若所需样式或布局已失效，读取前同步更新 | 同一个几何 API 并非每次调用都触发布局 |

reflow (重排)和 repaint (重绘)是常见的工程说法，指“重新布局”和“重新绘制”，不是可以跨浏览器比较的指标。一个节点尺寸变化后，排在后面的内容可能都要移动；属性变了但几何没失效时，也可能不必重做布局。`transform` 和 `opacity` 常被选作动画属性，是因为它们在某些渲染路径中能绕过布局或复用绘制内容；目标页面是否真走这条路，要看目标浏览器的性能录制（动画层面的取舍见[过渡和关键帧动画怎样选，怎样不伤性能和可访问性？](../html-css/transitions-and-animations.md)）。

处理器返回时 DOM 已是新顺序，但浏览器不保证每个任务结束就画一帧，读取几何也不会让屏幕立即多画一帧。上表最后一行是脚本能直接撞上的成本，下面先看几何 API 各量什么，再看读取为什么会卡住。

## 哪个几何 API 回答哪个测量问题？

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

### 用一组固定数字对照 offsetWidth 与 clientWidth

用两个独立的盒子看清同一个 `width` 为什么能读出不同的数。两个盒子都声明宽 320px，左右 padding 各 16px、border 各 1px，`box-sizing` 决定 320px 写在图中哪条边上。假设横排书写、滚动条不占布局空间。

~~~css
.content-box { box-sizing: content-box; width: 320px; padding-inline: 16px; border: 1px solid; }
.border-box  { box-sizing: border-box;  width: 320px; padding-inline: 16px; border: 1px solid; }
~~~

| `box-sizing` | content 宽度 | `clientWidth` | `offsetWidth` | 计算 |
|---|---:|---:|---:|---|
| `content-box` | 320px | 352px | 354px | content `320` + padding `16×2` = 352；再 + border `1×2` = 354 |
| `border-box` | 286px | 318px | 320px | 总宽 `320` − border `1×2` = 318；再 − padding `16×2` = 286 |

![content、padding、border、margin 的层次，以及两种 box-sizing 下 offsetWidth 与 clientWidth 的计算](resources/dom-box-metrics.svg)

margin 不在这两个值里，所以它们都不能直接当作元素与相邻元素的间距。

### 滚动区域与 scrollTop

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

### offsetLeft 相对谁：offsetParent 的三种情况

拖动示例用 `offsetLeft` / `offsetTop` 记卡片在容器里的起点。要把读数加上指针位移，需要先知道这两个值从哪里开始量。

1. **元素是 `body`，或没有布局盒**：返回 0。
2. **其他元素的 `offsetParent` 为 `null`**：返回第一个盒片段的边框边缘相对初始包含块原点的位置。例如没有祖先为固定定位建立包含块时，`position: fixed; left: 55px; top: 30px` 的元素得到 `offsetParent === null`，`(offsetLeft, offsetTop) = (55, 30)`；此时初始包含块原点与布局视口左上角重合。
3. **`offsetParent` 存在**：从元素第一个盒片段的边框外缘，减去 `offsetParent` 第一个盒片段的 padding edge，即内边距靠边框的一侧。

`offsetParent` 的选取由定位方式、表格结构、包含块等条件决定，见[定位元素参照谁](../html-css/positioning-and-stacking.md)。拖动卡片时匹配的是第三种。容器设了 `position: relative`，卡片绝对定位，容器就是它的 `offsetParent`。卡片没有外边距，`left: 0; top: 0` 对齐容器边框内侧，起点便是 `(0, 0)`。

### getBoundingClientRect 与 transform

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

![transform 使边框盒从布局尺寸变为视口矩形；rect.left 是从视口原点到左边缘的距离](resources/dom-viewport-rect.svg)

> [!info]- 零宽或零高片段：规范算法与实现不一致
> CSSOM View 草案规定：若每个片段都至少有一边为 0，返回第一个片段；否则对宽或高至少一项非 0 的片段求包围范围，零宽非零高的片段也算在内。Chrome 157.0.8103.51 的合成页里，三个零宽非零高的片段实际返回了最后一个片段；混有普通片段和零宽尾片时，也没有把尾片纳入。依赖这类退化片段时，要按目标浏览器验证。本章的数值例子都用普通非退化盒子。

### 判断元素是否与视口重叠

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

只想异步知道元素何时与视口或某个根相交时，`IntersectionObserver` 通常比反复读矩形更合适，用法见[图片和音视频该怎样写语义、定地址、选文件和定加载时机？](./images-and-media-loading.md)。

## 为什么读几何值会让脚本停下来？

### 读取必须返回当前值

假设一次点击里先把 April 移到第一行，紧接着读它的 `getBoundingClientRect().top`。正常情况下，浏览器可以先把布局标为待更新，等脚本结束后再处理。此刻读取却要求给出新位置，浏览器得先把必要的样式和布局算完，才能让 JavaScript 继续。如果早先的改动没影响这次读数，浏览器就可以复用已有结果。图中的分岔取决于读取需要的数据是否已更新。

![几何读取遇到失效布局时，浏览器先同步更新再把当前值交回脚本](resources/geometry-read-flow.svg)

这种同步布局，Chrome 文档称为 forced reflow (强制重排)，也常叫强制布局。脚本要等它算完才继续，等待多久取决于此前哪些数据失效、影响范围多大、实现能复用多少，不是 API 本身的固定成本。同样的契约也适用于 `getComputedStyle()`：它要返回当前样式，所以在样式已失效时也可能先同步重算样式。

### 把读和写分批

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

排查时的顺序是：先在性能录制里确认出现了同步布局，再找出让数据失效的写入和紧跟其后的读取，把读集中到写之前。性能录制怎样区分处理时长、布局与绘制成本，见[用户觉得慢时，怎样从指标走到证据？](../delivery/performance-metrics-and-diagnosis.md)。

## 跨浏览器的结论停在哪一层？

用 Web 标准解释点击后的 DOM 状态、应该得到的几何及 API 读数。要判断浏览器为此做了多少工作，再看目标引擎的性能录制。上面的 pre-paint、tile 和 Viz 是读 Chromium 录制时可能用到的名称。

报表增长到成千上万行时，要先分清网络传输、服务端查询、客户端计算和已挂载节点的样式与布局成本。虚拟滚动主要减少同时挂载的 DOM 节点，不会减少已下载的数据，也不消除对全量数据的计算，见[长列表的成本在哪里，分页和虚拟化各省掉什么？](../delivery/long-lists-pagination-and-virtualization.md)。

## 画面跟上了，地址还没有

画面里 April 已在 May 上方。与此同时，摘要图的盒子能先布好局，再等图片到达。顺读可先沿这个问题看[图片和音视频支线](./images-and-media-loading.md)，弄清资源何时请求、怎样留位。

主线接下来处理点击留下的另一个问题。地址仍是 `/reports/42?sort=recent#summary`，刷新或分享得到的还是最近优先。见[怎样让前进、后退和分享都恢复应有的排序](./navigation-history-and-url-state.md)。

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
