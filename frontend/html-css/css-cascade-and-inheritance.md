# 多条 CSS 声明冲突时谁赢，没有声明时值又从哪来？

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

## 选择器决定声明落到哪个元素上

例如 `td.pending` 只匹配有 `pending` 类的单元格，其他格子的 `color` 根本不用跟它比。碰到按位置匹配的规则，还需要先弄清浏览器在数哪些元素。

### 结构伪类怎样计数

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

### 伪元素生成 DOM 之外的盒子

若只想在待对账文字外加一对装饰括号，可以让 CSS 生成盒子，保留单元格原来的文字。`::before`、`::after` 分别在元素内容前和后生成盒子，条件是 `content` 的计算值有内容、盒子也允许显示。它们属于盒树，脚本无法像查询 DOM 节点一样查询它们。`img` 这一类由外部对象提供内容的 replaced element (替换元素) 不生成这两个伪元素。

~~~html
<td class="pending">Pending</td>
~~~

~~~css
td.pending::before { content: "［"; }
td.pending::after { content: "］"; }
~~~

去掉样式，装饰括号会消失，`Pending` 仍留在文档里。有意义的状态、提示和操作入口应当留在 HTML 中。浏览器和辅助技术可能读出生成文字，WAI 已把早期的失败技术 F87 标为过时。生成内容仍会随样式更换而消失，也未必能像正文一样被选中复制。

旧代码也用 `::after` 生成无文字的辅助盒，例如[用 clearfix 包住浮动徽标](./box-model-and-normal-flow.md#父级为什么包不住浮动的徽标)。

## 过滤：哪些声明有资格参与比较

一条声明要进入层叠比较，需同时满足：所在样式表适用于当前文档（例如 `media` 条件成立）；外层的 `@media`、`@supports` 等条件规则为真；选择器匹配目标元素；属性名和值在解析阶段语法有效。不满足的直接丢弃，就像从没写过。

例如 `background-color: 20px` 会在解析时被丢弃。写成 `background-color: var(--surface)` 时，浏览器先保留声明，等求计算值才知道变量替换后的内容。两种写法失效时的不同结果见[变量替换失败时取哪个值](#变量替换失败时取哪个值)。下节先看通过过滤的声明怎样比较。

## 层叠按六步比较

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
3. **元素附加样式。** 前两步持平后，元素的 `style` 属性优先于样式表里用选择器匹配的规则。作者样式表里的 `!important` 在第 1 步就胜过普通的 `style` 属性声明。`<style>` 是样式表，见[内联关键 CSS](#内联关键%20CSS%20是加载取舍，不是层叠技巧)。
4. **cascade layer (层叠层)。** 同一来源和上下文内，按层的顺序比较，见下文 [@layer](#用%20@layer%20让层序代替权重竞赛)。
5. **specificity (选择器权重)。** 见下一节。
6. **声明顺序。** 前面都持平时，后出现的胜出。同一文件中后写的胜；`@import` 引入的样式表按导入语句所在的位置参与排序；多个 `<link>` 样式表按链接顺序视为首尾相接。

CSS Cascading Level 6 在第 5、6 步之间又加了一步：作用域接近度，见下文 [@scope](#@scope%20让更近的作用域胜出)。

## 选择器权重怎样算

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

## 用 @layer 让层序代替权重竞赛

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

### revert-layer 回滚到哪里

工具层想指定一个新颜色，直接写颜色值即可。若希望某个变体恢复组件当前的颜色，照抄组件色值会在主题更新后变旧。在样式表中，胜出的 `revert-layer` 让浏览器为这个元素重新取值：在优先级表上，把当前层的重要声明位置和普通声明位置都圈进去，连同两者之间的匹配声明一起跳过。

读图时先确认这段文字匹配哪些规则，再从上往下找优先级最高的 `color`。如果它的值是 `revert-layer`，右侧括号就是要跳过的范围。从括号下方继续找仍然匹配的第一条。写着其他类名的颜色是别的段落的候选值。

![层叠优先级梯子：过渡、用户代理与用户的重要声明、作者重要声明的四层、动画、作者普通声明的四层、用户与用户代理普通声明；两个括号分别标出 .revert-normal 与 .revert-important 略去的区间，以及露出的棕色、绿色和浏览器默认颜色](resources/cascade-layer-ladder-revert-layer.svg)

- **第二段**由 `utilities` 的普通 `revert-layer` 胜出。跳过该层的区间后，下一个匹配的是 `components` 的普通棕色。
- **第三段**由 `components` 的重要 `revert-layer` 胜出，因为重要组内 `components` 排在 `utilities` 前。跳过的区间包含 `utilities` 的重要灰色，留下更低处 `reset` 的普通绿色。
- **第四段**同样从 `components` 回滚，但少了 `.has-reset`，也就少了最后一条作者颜色声明。继续查用户样式和浏览器样式，然后按属性取默认值。图里的默认颜色对应示例没有再从上层元素指定颜色的情况。

## @scope 让更近的作用域胜出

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

## 没有胜出声明时：继承与初始值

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

### 五个全局关键字

任何属性都可以写下面五个关键字，显式选择值从哪来：

| 关键字 | 结果 |
| --- | --- |
| `inherit` | 取父元素的计算值，即使该属性通常不继承 |
| `initial` | 取属性定义的初始值 |
| `unset` | 继承属性等同 `inherit`，非继承属性等同 `initial` |
| `revert` | 在作者样式里使用时，去掉作者来源（含动画）对该属性的全部声明，露出用户样式；没有用户样式就露出浏览器默认样式 |
| `revert-layer` | [回滚当前层的优先级区间](#revert-layer%20回滚到哪里)，继续找下面的声明 |

`initial` 与 `revert` 的差别最容易踩坑。浏览器给 `<em>` 的默认样式是斜体，但 `font-style` 的初始值是 `normal`。对 `em` 写 `font-style: initial` 得到正体；写 `font-style: revert` 则去掉作者声明，浏览器默认的斜体重新生效。两种回滚关键字也都不等同于 `unset`。

### 变量替换失败时取哪个值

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

### line-height：继承的是数字还是长度

`line-height` 写成数字、长度或百分比，继承下去的东西不同。设父元素字号 `20px`，子元素字号 `12px`：

| 父元素写法 | 父元素计算值 | 子元素继承到 | 子元素行高 |
| --- | --- | --- | --- |
| `line-height: 1.5` | 数字 `1.5` | 数字 `1.5` | `12 × 1.5 = 18px` |
| `line-height: 30px` | 长度 `30px` | 长度 `30px` | `30px` |
| `line-height: 150%` | 长度 `20 × 150% = 30px` | 长度 `30px` | `30px` |

百分比在父元素上就按父字号算成了长度，子元素继承的是这个长度，字号再小也是 `30px`，行距显得过松。数字则让每个元素按自己的字号重新计算，所以正文行高一般写无单位数字。

### text-decoration 看起来像继承，其实是传播

检查子元素的计算值时，还要把属性取值和它最终画出来的效果分开。`text-decoration` 本身不继承。链接画出的下划线可以沿参与排版的盒子延伸到 `em` 里的文字下方。

~~~html
<a href="/reports/41">Report 41 <em>(archived)</em></a>
~~~

对 `em` 写 `text-decoration: none` 去不掉 `(archived)` 下方的线，因为那条线属于 `a`，`em` 自己本来就没有装饰。要改，就改给 `a` 设置下划线的那条规则，例如让 `a` 不画下划线，再给需要的部分单独加。

## 简写会重置没写出的子属性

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

## 内联关键 CSS 是加载取舍，不是层叠技巧

把首屏需要的关键 CSS 直接写进 HTML 的 `<style>`，有时能省掉等待外部样式表的时间；外部样式表为什么会阻塞首次渲染，见[打开一个 URL 后，页面怎样变得可见又可交互？](../browser/from-url-to-interactive-page.md)。代价是 HTML 响应变大；外部样式表里若仍有同样的规则，这部分会下载两次；内联部分也无法被单独缓存。

在层叠里，`<style>` 和 `<link>` 的规则都是作者样式表，按文档中的位置参与声明顺序比较，内联本身不提高优先级。是否内联要看缓存命中、加载路径和实测，见[用户觉得慢时，怎样从指标走到证据？](../delivery/performance-metrics-and-diagnosis.md)；它与选择器匹配速度无关。

## 计算值有了，下一步算盒子

到这里，报表页每个元素的每个属性都能追到来源：要么是某条在过滤和层叠中胜出的声明，要么是继承值或初始值，要么是全局关键字指向的结果。这些计算值是布局的输入。

下一章从这些计算值出发：`width`、`padding`、`border` 和 `box-sizing` 怎样变成盒子的实际尺寸，块和浮动怎样在流里排开？见[盒子的尺寸怎样计算，块和浮动怎样在流里排开？](./box-model-and-normal-flow.md)。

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
