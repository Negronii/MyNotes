# 盒子的尺寸怎样计算，块和浮动怎样在流里排开？

筛选面板的父级有 `360px` 宽，[层叠之后](./css-cascade-and-inheritance.md)，面板也拿到了 `width: 360px`。加内边距、边框和外边距后，它为什么反而超出了父级？先算清它实际占多宽，再看不用指定宽度时，normal flow (普通流) 怎样把块、浮动旁的文字和相邻外边距排开。本章从报表页取几个布局片段独立演算，标有 Chromium 的数值是实测。

## width 量的是哪一层盒

一个盒子可以从内往外量四次。content box (内容盒) 只量内容，padding box (内边距盒) 再计入 padding，border box (边框盒) 加上边框，margin box (外边距盒) 还计入透明的外边距。要知道背景和边框画到哪里，量边框盒。要知道在计算间距时要留出多宽，还得看外边距盒。

给 `width` 或 `height` 写固定值时，`box-sizing` 决定这个值量的是哪一层：

- `content-box`（默认）：声明值就是内容盒，padding 和 border 再往外加。
- `border-box`：声明值是边框盒，内容盒等于声明值减去两侧 padding 和 border。

两种取值都不含 margin。`min-width`、`max-width` 和 `flex-basis` 这类尺寸属性的固定值，也按 `box-sizing` 量到同一层。

### 用筛选面板逐层演算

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

![固定宽度子项的content-box、border-box与父级边界尺寸](resources/box-model-and-bfc-width-comparison.svg)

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

## 不写 width 时，块盒怎样放满父级

普通流里，上下相邻的块先各自用可用宽度算出尺寸。在本例里，面板的 containing block (包含块) 就是父级的内容区。对这种内容由自身子元素组成的块，浏览器在确定使用值时满足下式。等式里的 `width` 量内容部分，`box-sizing` 决定 CSS 声明该怎样换算到这一项。

```text
margin-left + border-left + padding-left + width
  + padding-right + border-right + margin-right = 包含块宽度
```

`width: auto` 时，浏览器取让等式成立的宽度。把筛选面板改成 `display: block` 并删掉 `width`，内容宽度就是 `360 − 12 × 2 − 1 × 2 − 16 × 2 = 302px`，边框盒 `336px`，margin box 恰好 `360px`，和上表第三行相同，却不需要手算。所以想让块“放满父级”，保持 `width: auto` 就够了。写 `width: 100%` 反而要小心：在 `content-box` 下它把内容盒设成 `360px`，再加 padding 和 border 就越界。

如果 `width` 和两侧 margin 都写死，再加上内边距和边框后等式不成立，就叫 over-constrained (过约束)。包含块从左到右书写时，浏览器重算右 margin 的使用值。面板若按默认 `content-box` 写 `width: 360px`，边框盒仍是 `394px`，右 margin 变成 `360 − 12 − 394 = −46px`。等式平衡了，边框右缘仍在 `406px`。这正是上节用 `inline-block` 隔开的影响。

普通 `span` 属于 non-replaced inline box (非替换行内盒)，它随文字排版，`width` 不生效。`img` 的内容来自外部图像，可以给它指定宽度。给 `span` 设置 `inline-block` 后，它作为一个整体排在行内，外面可以用 `width` 和 `height` 设这个整体的尺寸。

## 用边框画一个小三角

想在排序按钮的文字旁画一个小箭头，可以借用边框占据的空间。把内容宽高和 padding 设为零，四条等宽的实线边框就会向中心收尖。图的左半画出四条边，右半给其余三边设透明，只留下尖端朝右的左边框。

![零尺寸盒子的四条边框收尖到中心，只显示左边框时形成向右三角](resources/box-model-border-triangle.svg)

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

## 父级为什么包不住浮动的徽标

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

![普通块的自动高度不直接计入内部 float 的边缘；flow-root 根按本 BFC 浮动的底部 margin edge 扩展](resources/bfc-internal-float.svg)

旧代码常用 clearfix。它用伪元素在卡片末尾生成一个流内辅助盒，再让这个盒排在徽标下方。

~~~css
.summary.clearfix::after {
  content: "";
  display: table;
  clear: both;
}
~~~

`clear: both` 把辅助盒放到前面浮动的下方。这次卡片计入的是辅助盒的位置，背景也能延伸到浮动底部。仅维护包住浮动的旧布局时可以保留它。若还需要让卡片形成新的布局边界，用 `flow-root`。

## BFC 根怎样避开旁边的浮动

上节改变的是卡片会不会包住自己的浮动。现在把浮动放到另一张提示卡旁边，观察两者会不会重叠。普通块的背景可以伸到浮动下方，只让行框绕排。提示卡若自己建立 BFC，且与外部浮动同属一个外层 BFC，它的边框盒就要避开浮动的 margin box。放不下时，可以变窄或落到浮动下方。

外层容器宽 `360px`，先放一个 `120 × 80px` 的左浮动，再放一个自身建立 BFC 的提示卡。浮动和提示卡都没有 margin、padding 或 border；有的话，避让比较的仍是浮动的 margin box 和根的 border box。

~~~css
.outer { display: flow-root; inline-size: 360px; }
.external-float { float: left; inline-size: 120px; block-size: 80px; }
.note { display: flow-root; block-size: 32px; } /* 自动宽度 */
.note.fixed { inline-size: 300px; }             /* 固定宽度 */
~~~

图中两幅都从 `360px` 宽的外框出发，蓝色是浮动，绿色是提示卡。改变的是提示卡的宽度设置。

![相同外层 BFC 中的 float 与内层 BFC 根：自动宽度并排，固定宽300px的测量结果移到下方](resources/bfc-external-float.svg)

> [!example] Chromium 149.0.7827.55 实测
> 自动宽度的提示卡从 `x=120px` 开始，占满剩余的 `360 − 120 = 240px`；固定为 `220px` 时仍能并排，右边余 `20px`；固定为 `300px` 时放不进 `240px`，提示卡移到浮动下方 `y=80px` 处。规范只要求两者不重叠，并没有为所有空间条件规定唯一的处理方式，所以这些落点是该浏览器在这组数值下的结果。

## 相邻 margin 什么时候折叠

两张状态卡上下挨着，分别设了 `24px` 和 `16px` 的外边距，实测间隔却只有 `24px`。在同一个 BFC 中，普通流相接的垂直 margin 可以合成一段，叫 margin collapsing (外边距折叠)。先找出哪两条 margin 真正相接，再计算合成值。

### 兄弟块之间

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

![同一 BFC 内兄弟块级盒的24px与16px正 margin 合并，以及24px与负16px合并](resources/bfc-sibling-margins.svg)

### 父级和第一个子块之间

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

![普通块父级的首个子 margin 向外折叠；flow-root 将16px子 margin 留在父盒内](resources/bfc-parent-child-margins.svg)

BFC 阻止的只是盒内外跨边界的折叠。BFC 根自己的 margin 仍按外层规则与兄弟折叠。

## 哪些声明会建立 BFC，各带什么副作用

前面的例子都用 `flow-root`。不少声明会顺带建立 BFC 或别的独立格式化上下文，选用时要看清附带效果：

- `display: flow-root`：专门用来建立 BFC，不裁切内容，也不创建滚动容器。只想包住浮动或隔开 margin 时选它。
- 浮动、绝对定位、`inline-block`、表格单元格和表格标题：也为内容建立格式化上下文，但它们自身还带着浮动、定位、行内排版或表格布局的行为。
- Flex 和 Grid 容器：建立各自的格式化上下文，不是 BFC。相邻项目的 margin 不折叠，项目上写 `float` 也不会让它按浮动盒排布。
- 块盒的 `overflow` 计算值为 `hidden`、`auto` 或 `scroll` 时，建立独立格式化上下文，也建立 scroll container (滚动容器)。`hidden` 裁切溢出内容，包括被裁切边界挡住的焦点轮廓，脚本仍能滚动。会显示独立滚动条的平台上，`auto` 在实际溢出时出现滚动条，`scroll` 则会一直提供滚动界面。变成滚动容器后，sticky 的参照和项目自动最小尺寸也可能变化，见下方两节链接。
- `overflow: clip`：裁切溢出，但本身不建立格式化上下文，也不成为滚动容器。另一轴设成 `visible`、`clip` 以外的值时，计算值里的 `clip` 可能变成 `hidden`，这时要按计算值判断。

滚动容器对 sticky 的影响见[定位元素参照谁](./positioning-and-stacking.md#sticky%20为什么没有贴住)，对自动最小尺寸的影响见[Flex 和 Grid 怎样分空间](./flex-and-grid-layout.md#自动最小尺寸让项目拒绝收缩)。

## 下一步：一行里的空间怎样分给多个项目

到这里，给定一组声明，可以算出每个块的边框盒宽度、它在父级里占多少空间，以及浮动和 margin 让它落在哪里。脚本要读这些结果时，各几何 API 量哪一层见[读几何值为什么会卡住脚本](../browser/rendering-pipeline-and-forced-layout.md)：例如 `offsetWidth` 读的是边框盒宽度（含占布局空间的滚动条），不含 margin，也不计 transform。

筛选面板可以用 `width: auto` 占满一整行。工具栏里的链接、报表名和导出按钮却要共享同一行，摘要卡还要跨行对齐成列。固定间距扣完后，余量该给谁？见下一章[Flex 和 Grid 怎样把空间分给每个项目](./flex-and-grid-layout.md)。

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
