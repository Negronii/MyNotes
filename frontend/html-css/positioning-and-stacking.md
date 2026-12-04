# 定位元素参照谁，为什么大 z-index 还会被盖住？

[上一章](./flex-and-grid-layout.md)已经给报表的工具栏和摘要卡分好了空间。现在要把徽标贴到卡片右上角，把工具栏唤出的导出弹窗放在画面中央，还要让工具栏在滚动时贴顶。普通流能为这些盒子留出位置，要算贴角、贴边或居中的坐标，还要知道参照哪个矩形。两块内容重叠时，再看谁画在上面。

## 先分清四个问题

定位时可以沿着布局结果逐项查。先找到要移动的盒子，再判断它在原位置有没有占位、偏移参照哪个边。只有发生重叠时，才需要检查绘制顺序。

| 属性或概念 | 回答的问题 | 例子 |
| --- | --- | --- |
| `display` | 生成什么盒子，内部怎样排布？ | `block`、`flex`、`grid` 选择盒子类型和内部布局；`none` 不为元素及其后代生成盒子 |
| `position` | 盒子是否保留流中位置，偏移怎样解释？ | `relative` 保留原位置再视觉偏移；`absolute` 脱离普通流 |
| containing block (包含块) | 定位坐标相对哪个矩形计算？ | 卡片为徽标提供偏移的参照 |
| stacking context (层叠上下文) | 哪些盒子作为一组参与前后绘制？ | 组内先排序，再由父级把整个组和别人比较 |

偏移用 inset properties (偏移属性) 表达：物理方向的 `top`、`right`、`bottom`、`left`，或逻辑方向的 `inset-block-start`、`inset-inline-end` 等；`inset` 是四边的简写。padding edge 是 padding box 的外缘。`display: none` 怎样影响布局、焦点和读屏，见[隐藏内容时各受什么影响](./hiding-content-and-focus.md)。

## position 的五个值

| `position` | 普通流中的位置 | 偏移参照 | 滚动表现 |
| --- | --- | --- | --- |
| `static` (静态定位) | 正常排布 | 偏移属性不生效 | 随所在内容滚动 |
| `relative` (相对定位) | 保留原位置 | 自己原来的流位置 | 随所在内容滚动 |
| `absolute` (绝对定位) | 脱离流 | 最近的绝对定位包含块，无祖先提供时用初始包含块 | 按所在位置参与滚动 |
| `fixed` (固定定位) | 脱离流 | 最近的固定定位包含块，通常是视口 | 用视口作参照时，页面滚动也留在画面原处 |
| `sticky` (粘性定位) | 保留原位置 | 最近滚动容器的可视区域，并受自身包含块约束 | 某轴至少有一个非 `auto` 偏移才会在该轴贴边 |

例如普通行内 `span` 写宽度不生效。把它设为 `absolute` 或 `fixed` 后，外部 `display` 类型会发生 blockification (块化)，于是徽标这样的 `span` 也可以指定宽高。

## 包含块：绝对定位和固定定位参照谁

如果只给徽标写 `top: 8px; right: 8px`，先得看偏移是从哪个盒子的边上量。`absolute` 从自身沿祖先链往上找，选最近一个建立绝对定位包含块的祖先。找不到时用初始包含块。块级祖先用非 `static` 的定位时，通常以其 padding edge (内边距外缘) 为边界。给卡片加 `position: relative`，卡片仍留在原位，徽标有了所需的参照。

### 把徽标放到卡片右上角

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

![卡片 padding box 与绝对定位徽标的尺寸、边距和计算坐标](resources/css-position-badge-containing-block.svg)

Grid 容器建立包含块时，绝对定位子项还可以通过 `grid-area` 等放置属性改用其中一个网格区域。对于接下来要盖住整个视口的 `fixed` 遮罩，沿祖先链查的是**固定定位包含块**。普通的 `position: relative` 只为 `absolute` 提供参照。以下属性可为两者都建立包含块，并且还会创建 stacking context。

- `transform` 或 `perspective` 不为 `none`。
- `filter` 不为 `none`，根元素除外。
- `contain: layout` 或 `contain: paint`。后者还会裁切后代的绘制。

例如给报表的外层加了 `transform` 来做动画，里面的全屏遮罩就可能改为以外层为参照。排查遮罩没铺满时，先看类似的祖先规则。

## 让未知尺寸的浮层居中

导出弹窗只写 `top: 50%; left: 50%`，会把弹窗左上角放在中心。还得往上、往左各移它自己的半高和半宽。内容换行后高度可能变，写固定偏移就会偏心。下面都用 `position: fixed; inset: 0` 铺满视口，区别在于怎样把弹窗放到遮罩中央。假设这次弹窗内容排出的大小为 `320 × 160px`，遮罩是 `1120 × 700px`，所以中心 `(560, 350)` 对应的弹窗左上角应为 `(400, 270)`。

**在遮罩里做 Grid 对齐。** 遮罩固定在视口，弹窗留在遮罩的网格里，复用上章的[流内居中](./flex-and-grid-layout.md#对齐与流内居中)。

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

这两种写法演示居中和绘制位置。遮罩能否铺满视口取决于上一节的固定定位包含块。需要真正的模态交互时，可以用浏览器的[顶层和原生对话框](#z-index%20为什么还在下面)。

## sticky 为什么没有贴住

普通流里的工具条随报表滚走。若工具条应常驻整个页面，固定定位就够了。若只应在所属报表区出现，用 fixed 还要另留占位，并在区块滚走时解除。sticky 保留普通流的位置，由 CSS 把贴边限制在所属区块内。

`sticky` 在要粘住的轴上至少需要一个非 `auto` 的偏移，例如 `top: 0`。它相对最近滚动容器的可视区域贴边，但不能移出自身包含块（通常是父元素）的范围。没贴住，通常是下面两个原因之一。

### 包含块里没有移动空间

在可以继续向下滚的文档顶部放一个 `300px` 高的包裹层，工具栏是其第一个子元素，高 `32px`，设 `top: 0`。本例滚动的是窗口。图中的 `y` 从视口顶向下量。每次滚动后，先算包裹层还剩多少在视口顶下方，再看工具栏能否完整放在这段空间里。

![sticky 工具条在 300px 包裹层中：滚动 100px 和 268px 时贴在 y=0，滚动 290px 时随包裹层底边停在 y=−22；包裹层只有 32px 时滚动 100px 后两者都在 y=−100](resources/css-sticky-containing-block-range.svg)

文档滚了 `100px` 时，包裹层底边在 `y = 300 − 100 = 200px`，工具栏可以留在 `y = 0`。滚过 `268px` 后，包裹层底边到视口顶的距离不足 `32px`，工具栏就跟着底边上移。例如滚到 `290px` 时，工具栏顶边是 `300 − 290 − 32 = −22px`。最后一格把包裹层也设为 `32px` 高，滚 `100px` 时工具栏只能和包裹层一起到 `y = −100px`。

### 最近的滚动容器不是你以为的那个

例如工具栏外面多包一层 `overflow: hidden` 来裁掉圆角外的内容，这层也会成为[滚动容器](./box-model-and-normal-flow.md#哪些声明会建立%20BFC，各带什么副作用)。此时工具栏以这一层的可视区域为准。若只有窗口在滚而这一层内部没有滚动，工具栏仍会随外层一起滚出画面。排查时先沿祖先链找出用来贴边的容器，再量限制移动范围的包含块。

## z-index 为什么还在下面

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

![.shell 建立层叠上下文，包含 z-index 为 9999 的 .dialog。外层比较 .shell 的 1 和 .other 的 2，蓝色 .other 盖住紫色弹窗。把 .shell 改为 3 后弹窗可见。Top layer 画在整个文档之上](resources/css-stacking-context-z-index.svg)

把 `.dialog` 再加大仍只影响 `.shell` 组内。若这个局部结构允许整组抬高，就把 `.shell` 改到 `3`，整组会画在 `.other` 的 `2` 上方。也可以调整结构，让浮层和它要盖住的盒子在同一层比较。

> [!info] 哪些条件会创建 stacking context
> 常见条件包括带非 `auto` 层级的定位盒或 Flex/Grid 项目、`fixed` 或 `sticky`（包括 `z-index: auto`）、非 `none` 的 `transform`、`perspective` 或 `filter`、小于 `1` 的 `opacity`、`isolation: isolate`，以及 `contain: layout` 或 `contain: paint`。`will-change` 可提前创建所指属性会建立的包含块或 stacking context。`opacity` 小于 `1` 时只建立 stacking context。

若浮层需要盖过整个页面，可以移到文档根部，由应用协调各浮层的顺序。原生 `<dialog>` 调用 `showModal()` 和显示 popover 则使用浏览器的顶层，绘制时绕开祖先裁切和堆叠限制。导出弹窗要让用户专注于当前操作，可以用模态对话框限制背景交互。背景仍要可操作时，可以用非模态 popover。两者仍要有清楚的名称和关闭入口。

## 排查位置与重叠问题先看哪一层

| 观察到的问题 | 先检查 |
| --- | --- |
| 兄弟节点被推开或覆盖 | 普通流位置；绝对定位的包含块 |
| `fixed` 遮罩没铺满视口 | 祖先上的 `transform`、`perspective`、`filter`、`contain` |
| sticky 不贴边 | 偏移是否非 `auto`；最近滚动容器；包含块剩余空间 |
| 高 `z-index` 元素仍被遮住 | 实际参与比较的祖先 stacking context 及其层级 |
| 浮动没有计入父元素高度 | [BFC 与浮动](./box-model-and-normal-flow.md#父级为什么包不住浮动的徽标) |

## 下一步：尺寸不再固定时

徽标可以跟卡片的边缘走，弹窗可以跟视口的中心走。现在把之前写死的总宽度拿掉。视口变窄时可能要把整页外框切成单列，同一筛选表单放在窄栏时也可能要换一套排列。两种变化该看哪个尺寸？见下一章[页面怎样响应视口、容器和用户设置](./responsive-units-and-layout.md)。

> [!info]- 来源
> - **`position` 五值、包含块、偏移、sticky 滚动视口与定位盒层叠**（“position 的五个值”“包含块”“sticky 为什么没有贴住”“z-index 为什么还在下面”）：W3C CSS Positioned Layout Level 3，Working Draft 2025-10-07，§§2、2.1、2.2、3.4，<https://www.w3.org/TR/css-position-3/>。
> - **top layer 绘制顺序**（“z-index 为什么还在下面”）：W3C CSS Positioned Layout Level 4，Working Draft 2025-10-07，§§3.1、4，<https://www.w3.org/TR/css-position-4/>。
> - **`display: none`、blockification**（“先分清四个问题”“position 的五个值”）：W3C CSS Display Module Level 3，Candidate Recommendation Draft 2026-06-05，§§2.5、2.7，<https://www.w3.org/TR/css-display-3/>。
> - **Flex/Grid 项目的 `z-index` 与绝对定位、Grid 容器作包含块**（堆叠条件 callout、“包含块”）：W3C CSS Flexible Box Layout Module Level 1，Candidate Recommendation Draft 2025-10-14，§§4.1、4.3，<https://www.w3.org/TR/css-flexbox-1/>；CSS Grid Layout Module Level 1，Candidate Recommendation Draft 2025-03-26，§§6.5、9.1、9.2，<https://www.w3.org/TR/css-grid-1/>。
> - **`transform`、`perspective`、`contain` 建立包含块与 stacking context**（“包含块”与“哪些条件会创建 stacking context”）：W3C CSS Transforms Module Level 1，Candidate Recommendation 2019-02-14，§3，<https://www.w3.org/TR/css-transforms-1/>；CSS Transforms Module Level 2，Working Draft 2021-11-09，§8，<https://www.w3.org/TR/css-transforms-2/>；CSS Containment Module Level 2，Working Draft 2022-09-17，§§3.2、3.4，<https://www.w3.org/TR/css-contain-2/>。
> - **`filter`、`will-change`、`opacity`、`isolation`**（同上）：W3C Filter Effects Module Level 1，Working Draft 2018-12-18，§5，<https://www.w3.org/TR/filter-effects-1/>；CSS Will Change Module Level 1，Candidate Recommendation Draft 2022-05-05，§2，<https://www.w3.org/TR/css-will-change-1/>；CSS Color Module Level 4，Candidate Recommendation Draft 2026-11-03，§3.3，<https://www.w3.org/TR/css-color-4/>；Compositing and Blending Level 1，Candidate Recommendation Draft 2024-03-21，§3.4.2，<https://www.w3.org/TR/compositing-1/>。
> - **`showModal()` 与 popover 进入 top layer**（“z-index 为什么还在下面”“让未知尺寸的浮层居中”）：WHATWG HTML Living Standard，更新于 2026-11-11，§4.11.4，<https://html.spec.whatwg.org/multipage/interactive-elements.html#dom-dialog-showmodal>；The popover attribute，<https://html.spec.whatwg.org/multipage/popover.html#the-popover-attribute>。
> - 对话框的模态交互与 popover 的非模态交互见 [WHATWG HTML — Modal dialogs and inert subtrees](https://html.spec.whatwg.org/multipage/interaction.html#modal-dialogs-and-inert-subtrees) 和 [MDN — Popover API](https://developer.mozilla.org/en-US/docs/Web/API/Popover_API)。
