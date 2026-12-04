# 过渡和关键帧动画怎样选，怎样不伤性能和可访问性？

上一章的详情面板在点击时已经改变了可用状态，随后才画淡出。这一章沿用这种分工。先看报表的排序按钮怎样从一种颜色变到另一种，再看导出预览怎样在指定时刻到达某个位置。最后用独立的翻牌和图片条带看三维变换、循环和暂停。

## 先按状态模型选机制

已知按钮两种状态的颜色，只要让中间的变化平滑一些，就用 transition (过渡) 在两个值之间插值。只想调整变化的速度，或者让可越界的值略过目标再回来，可以选合适的 easing (缓动函数)。

如果还要让预览在指定时刻同时全亮、到达指定位置，起终点便不够用了。keyframe animation (关键帧动画) 能用 `@keyframes` 分别写出这些时间点，也能安排自动开始、循环、反向和暂停。两种方案都先把目标状态写进样式，让视觉过程随用户设置调整。出现或移除盒子的特别时点，沿用[详情面板的 `display` 离散过渡](hiding-content-and-focus.md#display%20怎样参与离散过渡)。

## transition：在两个状态之间插值

只靠 `:hover` 和 `:focus-visible` 设置两套颜色，按钮会在状态变化时立刻换色，适合需要即时反馈或减少动效的界面。若希望指针移过时颜色平滑变化，保留同样的状态与终点颜色，只声明浏览器如何在它们之间插值。这里用 180 ms 过渡，按钮动作仍立即响应。

~~~css
button[data-sort] {
  color: white;
  background-color: #17324d;
  transition: background-color 180ms ease-out;
}

button[data-sort]:hover,
button[data-sort]:focus-visible {
  background-color: #24547d;
}
~~~

`transition` 是下列子属性的简写：

| 属性 | 作用 |
| --- | --- |
| `transition-property` | 参与过渡的属性，如 `opacity`、`transform` |
| `transition-duration` | 插值持续时间 |
| `transition-timing-function` | 把时间进度映射为值进度的曲线，如 `ease-out`、`cubic-bezier(...)` |
| `transition-delay` | 开始前等待的时间 |
| `transition-behavior` | `allow-discrete` 允许离散属性参与过渡，见[面板的 display 过渡](hiding-content-and-focus.md#display%20怎样参与离散过渡) |

接着给一张摘要卡设置两套外观。加上 `is-emphasized` 时，卡片上移 `2px` 并变为完全不透明。对应的过渡参数写成逗号列表，第一项都属于 `transform`，第二项都属于 `opacity`。卡片移动从第 `0ms` 开始，历时 `300ms`。透明度等 `100ms` 才开始，变化 `200ms`，两者在第 `300ms` 一起抵达目标。

~~~css
.report-card {
  transform: translateY(0);
  opacity: 0.85;
  transition-property: transform, opacity;
  transition-duration: 300ms, 200ms;
  transition-timing-function: ease-out, linear;
  transition-delay: 0ms, 100ms;
}

.report-card.is-emphasized {
  transform: translateY(-2px);
  opacity: 1;
}
~~~

**过渡声明写在基础状态上。** 浏览器在值改变时，看的是改变后那份样式里的过渡声明。写在 `button[data-sort]` 上，进入和离开悬停都有过渡；只写在 `:hover` 规则里，离开悬停时基础状态没有过渡声明，颜色会直接跳回。

## 过渡途中改目标：从当前值出发，返回会缩短

状态规则给出目标值，屏幕此刻显示的是从旧值插出来的中间值。用户还没等颜色过渡完就把鼠标移开时，浏览器用当前显示的颜色作为下一段的起点。

第一次改回原色时，路程只剩已经走过的那段。返回时长按缓动函数的输出比例缩短。`ease-out` 一开始快，时间走到一半时，颜色的插值进度已经超过一半。

> [!example] 半程移出时，返回过渡多长
> `ease-out` 用 `cubic-bezier(0, 0, 0.58, 1)`。曲线从 `(0, 0)` 到 `(1, 1)`，横坐标是时间进度，纵坐标是值进度。把曲线的参数 `s` 从 0 增到 1，横坐标为 `3 × 0.58 × (1 − s) × s² + s³`，纵坐标为 `3 × (1 − s) × s² + s³`。
>
> 第 `90ms` 移出，时间进度为 `90 ÷ 180 = 0.5`。先求使横坐标等于 `0.5` 的 `s ≈ 0.626`，再用同一个 `s` 代入纵坐标，得到值进度约 `0.685`。所以返回时长约为 `180 × 0.685 ≈ 123ms`。

transform (变换) 里的 `translate` 移动盒子，`rotate` 改变朝向，`scale` 改变绘制尺寸，周围盒子仍按变换前的位置排版。以位移为例，缓动函数 `cubic-bezier(.34, 1.56, .64, 1)` 的输出能超过 1，所以让 `translateY` 从 `0` 到 `100px` 时会先越过 `100px` 再回落。同样的曲线用在 `opacity` 上时，超出 `[0, 1]` 的透明度会被限制住。

## @keyframes：规定多个时间点

用两端的样式和过冲缓动，已经能让导出预览越过终点再回落。这里再加一个约束，预览要在第 `132ms`（`240ms × 55%`）同时越过目标位置 `2px` 并完全显现。可以用关键帧把两项都写在 `55%`。

~~~css
@keyframes panel-enter {
  0%   { transform: translateY(8px); opacity: 0; }
  55%  { transform: translateY(-2px); opacity: 1; }
  100% { transform: translateY(0); opacity: 1; }
}

.report-preview {
  transform: none;
  opacity: 1;
}

.report-preview.is-entering {
  animation: panel-enter 240ms ease-out both;
}
~~~

预览出现时加上 `.is-entering`。它从目标下方 `8px` 淡入并上移，经过 `55%` 时位于目标上方 `2px`，最后回到原位。`ease-out` 分别用于相邻的关键帧之间，所以这两段都可以各自先快后慢。

`animation` 简写包含这些子属性：

| 属性 | 作用 |
| --- | --- |
| `animation-name` | 选择 `@keyframes` 规则 |
| `animation-duration` | 一轮的时长 |
| `animation-timing-function` | 在相邻的、定义了该属性的关键帧之间映射时间进度；也可以在某个关键帧里为下一段另设缓动 |
| `animation-delay` | 第一轮开始前的等待 |
| `animation-iteration-count` | 轮数或 `infinite` |
| `animation-direction` | 正向、反向或交替播放 |
| `animation-fill-mode` | 动画区间外是否应用边界时刻的值 |
| `animation-play-state` | `running` 或 `paused`；暂停后停在当前位置，恢复后从那里继续 |

## fill-mode 决定动画区间外显示什么

动画的播放区间从延迟结束到最后一轮结束。在这之前和之后，元素可以直接显示基础样式，也可以按 fill mode (填充模式) 继续应用边界值。`backwards` 在延迟期间用播放起点的值，`forwards` 在结束后用播放终点的值，`both` 两者都用。

预览只播一轮、正向、无延迟，所以 `both` 中实际用到的是结束后的填充，保留 `100%` 样式。改变播放方向会改变起点或终点。正向播 `1.5` 轮时，结束样式就是第二轮播到一半时的插值。

填充值只在动画声明仍然作用于元素时有效。移除 `.is-entering` 后，预览使用基础样式 `opacity: 1; transform: none`，外观与播完时一致。稍后按用户偏好跳过动画时，也可以直接显示这个终态。

## 小例子：用两面翻牌理解 3D transform

翻牌也只有两种目标状态。若只旋转一张写了字的卡，转过去后看到的还是原来的字，只是从背面看。要在翻过来时看到另一面，将两张盒子叠在同一位置，把背面的盒子预先旋转 `180deg`，再让内层同时带着两个面转动。外层的 `perspective` 显出近大远小的效果，`preserve-3d` 让内层的两个面保留各自的三维朝向。

这段用 `is-flipped` 切换朝向，只演示绘制。真正的交互卡还需要提供操作控件、焦点行为和内容语义。下面两面的字用于辨认角度，绘制时藏住背面不会改变读屏可读内容，因此这个装饰演示在无障碍树中隐藏。

~~~html
<div class="flip-demo" aria-hidden="true">
  <div class="flip-demo__inner">
    <div class="flip-demo__face flip-demo__front">正面</div>
    <div class="flip-demo__face flip-demo__back">背面</div>
  </div>
</div>
~~~

~~~css
.flip-demo {
  width: 200px;
  height: 120px;
  perspective: 800px;
}

.flip-demo__inner {
  position: relative;
  width: 100%;
  height: 100%;
  transform-style: preserve-3d;
  transition: transform 600ms ease;
}

.flip-demo.is-flipped .flip-demo__inner { transform: rotateY(180deg); }

.flip-demo__face {
  position: absolute;
  inset: 0;
  display: grid;
  place-items: center;
  backface-visibility: hidden;
  color: white;
}

.flip-demo__front { background: #24547d; }
.flip-demo__back { background: #8c3d16; transform: rotateY(180deg); }
~~~

两个面都有 `backface-visibility: hidden`，只有朝向读者时才绘制。初始内层转角为 `0deg`，蓝色正面朝前，橙色背面因自身的 `180deg` 而朝后。加上 `is-flipped` 后，内层给两面再加 `180deg`，于是蓝色朝后，橙色合计转过 `360deg`，回到朝前的方向。切换类改变目标朝向，`transition` 负责画内层旋转的过程。

这些普通 CSS 盒子的 `transform-origin` 默认为中心，内外层都绕同一条轴转，所以本例的角度可以直接相加。一个 `transform` 值里的多个函数按书写顺序组合，交换平移和旋转可能得到不同位置。变换也可能扩大可滚动溢出区域。非 `none` 的 `transform` 会为定位后代建立包含块，同时建立自己的 stacking context (层叠上下文)。[变换怎样改变定位参照和绘制层级](positioning-and-stacking.md#包含块：绝对定位和固定定位参照谁)

## 小例子：无缝循环的图片条带

单次浏览或由用户切图，一组图片就够了。让一组图连续左移，跳回起点时会看见末尾和开头的断点。要让接点前后画面相同，可以再复制一组拼在末尾。当复制组的第一张走到视窗里，就把位移归零。示例是独立的装饰条带，用 `a.jpg`、`b.jpg`、`c.jpg` 代表三张图，视窗 `320px` 宽，每张也显示为 `320px` 宽。

~~~html
<div class="strip-demo">
  <input class="strip-pause" id="pause-strip" type="checkbox">
  <label for="pause-strip">Pause motion</label>
  <div class="strip-window" aria-hidden="true">
    <div class="strip-track">
      <img src="a.jpg" alt="">
      <img src="b.jpg" alt="">
      <img src="c.jpg" alt="">
      <img src="a.jpg" alt="">
      <img src="b.jpg" alt="">
      <img src="c.jpg" alt="">
    </div>
  </div>
</div>
~~~

~~~css
.strip-window {
  width: 320px;
  overflow: hidden;
  writing-mode: horizontal-tb;
  direction: ltr;
}

.strip-track {
  display: flex;
  flex-direction: row;
  align-items: flex-start;
  width: 600%;
  animation: strip-loop 18s linear infinite;
}

.strip-track img {
  flex: 0 0 calc(100% / 6);
  min-inline-size: 0;
  height: auto;
}

.strip-pause:checked ~ .strip-window .strip-track {
  animation-play-state: paused;
}

@keyframes strip-loop {
  to { transform: translateX(-50%); }
}
~~~

> [!example] 循环距离
> 轨道宽 `600% × 320px = 1920px`。每张图从轨道取得六分之一宽，`1920 ÷ 6 = 320px`，原组和复制组各占 `3 × 320 = 960px`。`translateX(-50%)` 用轨道自己的宽度作参照，所以复制组的左端从 `x = 960px` 移到 `960 − 1920 × 0.5 = 0`，回到原组起点。

图里深色边框始终圈住视窗。上面圈的是原组 A，轨道左移后，下面圈的是复制组 A。组间内容、顺序和宽度相同，归零前后视窗里才会是同一画面。

![起点时视窗显示原组 A；整条轨道左移 960px 后，同一视窗显示内容相同、颜色和字母对应的复制组 A。](resources/css-transitions-and-animations-strip-loop.svg)

视窗变宽时，`600%` 会带着轨道一起变宽。每组张数变了则要同步改轨道宽度比例和 `flex-basis` 的除数，使它们仍分别表示图片总张数与每张占比。

代码里另外三条声明各管一件事：

- `min-inline-size: 0` 让图片可以采用预定的宽度。若自然宽 `640px` 的图因[自动最小尺寸](flex-and-grid-layout.md#自动最小尺寸让项目拒绝收缩)仍保持 `640px`，左移 `960px` 后，第四张的左缘仍在 `3 × 640 − 960 = 960px`，视窗看不到复制组的开头。用本例的 `min-inline-size: 0`，Chrome 中每张约 `320px`，第四张的左缘回到 `x ≈ 0`，测得子像素误差不到 `0.05px`。
- **`align-items: flex-start`**：避免 flex 默认的交叉轴拉伸把每张图拉成同一高度。
- **`height: auto`**：按图片比例确定高度。自然尺寸 `640×320`、`640×640`、`640×480` 的三张图缩到 `320px` 宽后，分别高 `160px`、`320px`、`240px`。高度不同不影响横向组宽和移动距离。

## 自动运动要能停下来

`aria-hidden="true"` 只让辅助技术略过装饰条带，屏幕上的运动会继续。自动移动的内容若与其他内容并列显示、持续超过 5 秒，且运动并非活动所必需，WCAG 2.2 成功准则 2.2.2 要求用户能暂停、停止或隐藏它。因此上一节把 `Pause motion` 放在 `aria-hidden` 区域外。用户可以 Tab 到复选框，用空格暂停，再按空格从原处继续。

若图片本身是用户要阅读的内容，还要做成可操作的轮播，提供前后切换。自动播放的轮播还要提供启停按钮，键盘焦点进入时停下，用户明确要求后才重启，悬停时也暂停。

有些用户希望页面从一开始就少动。`prefers-reduced-motion: reduce` 匹配他们的系统偏好。对这些用户，可直接使用各示例的静态外观。

~~~css
@media (prefers-reduced-motion: reduce) {
  .report-preview.is-entering,
  .strip-track { animation: none; }

  .strip-pause,
  .strip-pause + label { display: none; }

  button[data-sort],
  .report-card,
  .flip-demo__inner { transition: none; }
}
~~~

匹配后，预览直接显示基础样式，条带停在第一张图并收起暂停控件。排序按钮和翻牌仍切到目标状态，跳过的是中间的颜色变化和旋转过程。

## 合成与 will-change：属性名保证不了性能

条带每帧的位置在变，图片本身可以保持原样。浏览器若能复用已经画好的内容，就可能只在合成阶段移动它。`transform` 和 `opacity` 常有这个机会，能否跳过逐帧的布局和绘制还取决于元素内容和浏览器实现。要解释一段实际卡顿，先在目标页录下动画，检查每帧主要耗在[布局、绘制还是合成](../browser/rendering-pipeline-and-forced-layout.md)。

默认让引擎自行安排合成。若翻牌的首帧卡在图层准备，可以用 `will-change` 提前提示浏览器哪项属性将变化，再用同样的操作复测。提示可能增加内存占用，也可能提前建立 stacking context 或包含块。确有改善时，只给少量即将变化的元素加提示，动画结束后移除。

> [!info] 在 Chrome DevTools 里检查未合成的动画（核对于 2026-11-12）
> Performance 面板的 Animations 轨道会标出未合成的动画，选中后可以查看未合成的原因。

## 从报表的结构与外观回到脚本

回到报表页，HTML 让用户找到 April 的结果和筛选控件，CSS 用各自的尺寸参照安排外观。用户切换排序或关闭详情时，脚本更新状态，焦点和可用性随操作变化，画面可以随后过渡。主线三从[JavaScript 的值有哪些类型，“相等”又有几种？](../javascript/values-types-and-equality.md)开始，继续看脚本怎样处理值、对象、函数和异步结果。

> [!info]- 来源
> - 隐式过渡的触发、过渡声明取自变化后的样式、中断时从当前值出发、返回过渡的缩短因子（按缓动输出计算）：W3C CSS Transitions Level 1，Working Draft（2026-01-08），§§2–4、§3.1，[CSS Transitions](https://www.w3.org/TR/css-transitions-1/)，检查于 2026-11-12。
> - 关键帧、动画子属性、移除动画、暂停与填充模式：W3C CSS Animations Level 1，Working Draft（2023-03-02），§§1–2、3.4–3.9、4，[CSS Animations](https://www.w3.org/TR/css-animations-1/)，检查于 2026-11-12。
> - `ease-out` 的控制点、cubic Bézier 的进度映射（“半程移出”算例的依据）：W3C CSS Easing Functions Level 2，First Public Working Draft（2024-08-29），§2.3，[CSS Easing](https://www.w3.org/TR/css-easing-2/)，检查于 2026-11-12。
> - `opacity` 越界值限制在 `[0,1]`：W3C CSS Color Module Level 4，Candidate Recommendation Draft（2026-11-03），§3.3，[CSS Color](https://www.w3.org/TR/css-color-4/)，检查于 2026-11-12。
> - flex 项目默认交叉轴拉伸与 `align-items: flex-start`：W3C CSS Flexible Box Layout Module Level 1，Candidate Recommendation Draft（2025-10-14），§8.3；自动最小尺寸：§4.5，[CSS Flexbox](https://www.w3.org/TR/css-flexbox-1/#align-items-property)，检查于 2026-11-12。
> - `min-inline-size` 在水平书写模式下对应宽度：W3C CSS Logical Properties and Values Level 1，Working Draft（2025-12-04），§4.1，[CSS Logical Properties](https://www.w3.org/TR/css-logical-1/)，检查于 2026-11-12。
> - 变换函数顺序、变换原点、平移百分比相对 reference box、可滚动溢出、包含块与 stacking context：W3C CSS Transforms Level 1，Candidate Recommendation（2019-02-14），§§3–6、9.1，[CSS Transforms](https://www.w3.org/TR/css-transforms-1/)，检查于 2026-11-12。
> - 三维变换、`preserve-3d`、透视与背面可见性：W3C CSS Transforms Level 2，Working Draft（2021-11-09），§§4.1、7、8、10，[backface-visibility](https://www.w3.org/TR/css-transforms-2/#backface-visibility-property)，检查于 2026-11-12。
> - 轮播控制、焦点进入时停止、悬停停止：W3C WAI [ARIA APG Carousel Pattern](https://www.w3.org/WAI/ARIA/apg/patterns/carousel/)，About This Pattern，检查于 2026-11-12。
> - 自动移动内容超过 5 秒的暂停、停止或隐藏机制：W3C WCAG 2.2 Recommendation（2024-12-12），成功准则 2.2.2，[Pause, Stop, Hide](https://www.w3.org/TR/WCAG22/#pause-stop-hide)，检查于 2026-11-12。
> - `aria-hidden` 只影响无障碍树：W3C WAI-ARIA 1.2 Recommendation（2023-06-06），§7.1，[Excluding Elements from the Accessibility Tree](https://www.w3.org/TR/wai-aria-1.2/#aria-hidden)，检查于 2026-11-12。
> - 减少非必要运动的用户偏好：W3C Media Queries Level 5，Working Draft（2026-02-19），§12.1，[prefers-reduced-motion](https://www.w3.org/TR/mediaqueries-5/#prefers-reduced-motion)，检查于 2026-11-12。
> - `will-change` 的实现差异、资源消耗与副作用：W3C CSS Will Change Level 1，Candidate Recommendation Draft（2022-05-05），§§1.2、2，[CSS Will Change](https://www.w3.org/TR/css-will-change-1/)，检查于 2026-11-12。
> - 检查未合成动画及原因：Chrome DevTools [Performance features reference](https://developer.chrome.com/docs/devtools/performance/reference)，View animations 一节，检查于 2026-11-12。
