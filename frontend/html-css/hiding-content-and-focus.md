# 隐藏内容时，布局、指针、焦点和读屏各受什么影响？

上一章的摘要卡提供了“查看详情”来打开全文。现在用户从详情内部关闭面板。画面可以慢慢淡出，按钮却要立刻退出交互，焦点也要回到开详情的地方。先把“还能看见”和“还能操作”分开，才能选对用来隐藏面板的属性。

## 关闭一个面板，要回答哪四个问题

报表页用一个 disclosure (展开/折叠控件) 在按钮下方展开 `#report-details`。用户在里面点“关闭详情”（`Close details`）后，可以从外面的“查看详情”（`Show details`）继续用键盘。面板紧跟触发按钮，其他区域始终可操作。

直接设 `hidden` 可以立即关闭，但画面也会一起消失。若想保留 `180ms` 的淡出，单改 `opacity` 又会留下可以聚焦的控件。选隐藏方式前，分开看四件事。

1. **布局空间**：元素还占不占位置，周围内容会不会移动。
2. **指针命中**：鼠标或触摸还能不能点中它。
3. **键盘焦点**：Tab 还能不能落到它里面的控件上。
4. **accessibility tree (无障碍树)**：浏览器交给辅助技术的那棵树里还有没有它；屏幕阅读器按这棵树朗读和导航。

## 五种隐藏方式各关掉了什么

| 隐藏方式 | 布局空间 | 指针命中 | 键盘焦点 | 无障碍树 |
| --- | --- | --- | --- | --- |
| `display: none`，或未被作者样式覆盖的 HTML `hidden` | 移除 | 不绘制，不命中 | 隐藏期间不能聚焦 | 通常不暴露 |
| `visibility: hidden` | 保留 | 保持 hidden 的后代不命中；显式设为 `visible` 的后代可命中 | hidden 后代通常不能聚焦；设回 `visible` 的可聚焦后代可以 | hidden 后代通常不暴露；`visible` 后代可能暴露 |
| `opacity: 0` | 保留 | 仍可能命中 | 仍可能聚焦 | 通常仍暴露 |
| `inert` | 由样式决定 | 子树退出用户交互 | 子树不可聚焦 | 辅助技术忽略该子树 |
| `aria-hidden="true"` | 由样式决定 | 由样式决定 | 不影响 | 从辅助技术呈现中隐藏子树 |

关闭面板时，先选控制外观与占位的方式，再检查它是否同时处理了输入和辅助技术。表里的近似结果受以下条件影响。

- **HTML `hidden` 的效果来自默认样式。** 普通 `hidden` 靠浏览器默认的 `display: none` 生效；作者 CSS 如果给这个元素写了别的 `display`，它就又显示出来了。判断时要看计算后的 `display`，不能只看属性。
- **`visibility: hidden` 可以被后代推翻。** 它会继承，但后代显式写 `visibility: visible` 后会重新绘制、参与命中，原本可聚焦的控件也能再次获得焦点。所以父级 `visibility: hidden` 不等于把整棵子树禁用。
- **`opacity` 不继承，而是整组透明。** 浏览器把元素连同后代当作一个整体按该不透明度绘制，子元素写 `opacity: 1` 也穿不透父元素的 `opacity: 0`。但它只管“看不看得见”：透明的按钮仍可能被点中、被 Tab 到、被读出来。
- **`pointer-events: none` 只关指针。** 命中测试会跳过该元素，键盘仍可能 Tab 到它，辅助技术也仍能访问。后代可以通过设置 `pointer-events: auto` 恢复自己的命中。
- **`inert` 与 `aria-hidden` 的职责不同。** `inert` 让子树同时退出用户交互、焦点和辅助技术呈现，外观仍由 CSS 决定，也不阻止脚本读取 DOM 或调用函数。`aria-hidden` 只对辅助技术隐藏，不管焦点；把仍可聚焦的区域标成 `aria-hidden`，键盘用户会 Tab 进一块读屏“看不见”的区域，所以不要用它代替焦点管理。

这里比较的是节点是否作为内容被读到。如果可见控件直接引用隐藏节点作为描述，读屏仍可能读到那段描述，参见[邮箱字段的反馈](accessible-forms-and-submission.md#自定义校验错误：一份完整配方)。

> [!warning] 模态对话框是 inert 的例外
> 上文用的是普通详情面板。[定位章节的 `<dialog>`](positioning-and-stacking.md#z-index%20为什么还在下面) 若通过 `showModal()` 打开，会脱离祖先的 `inert` 状态，除非对话框自身也设置了 `inert`。

## until-found：可以被页内查找揭示的隐藏

普通 `hidden` 适合关闭后不再参与阅读的面板。如果把长文档章节也这样折叠，读者用 Ctrl/Cmd+F 找其中的文字时会跳过它。若总是展开，长文档又难浏览。`hidden="until-found"` 保留折叠外观，允许浏览器在搜索或片段导航命中时主动展开。外层仍可能占布局空间，应用也要跟上浏览器发起的状态变化：

- 元素仍有盒子、边框和间距，只是内容不显示。
- 页内查找或片段导航命中其中内容时，浏览器先在元素上派发 `beforematch` 事件，再移除 `hidden` 属性。页面可以在 `beforematch` 里同步自己的展开状态，例如更新触发按钮的 `aria-expanded`。
- 这项机制需要给隐藏的内容留下能由浏览器揭示的布局边界。作者样式若把元素设成 `display: none`、`contents` 或 `inline`，查找就无法揭示它。

报表页的详情面板关闭后不需要被查找到，所以下面用普通 `hidden`。

## display 怎样参与离散过渡

要画淡入或淡出，得先有盒子可画。`opacity` 可以连续改变，`display` 只有离散的取值。用 `transition-behavior: allow-discrete`（可简写进 `transition`），浏览器就可以把 `block` 与 `none` 的切换安排在动画的一端。

- **打开**时先生成盒子。原来没有为它算好的过渡起始样式，可以用 `@starting-style` 给新显示的盒子提供 `opacity: 0`，就能从透明过渡到不透明。
- **关闭**时让盒子留到淡出结束，`opacity` 从 1 变到 0 后才切成 `display: none`，移除布局占位。

淡出期间由 `inert` 管面板是否还能被操作。CSS Display Level 4 草案也规定，当元素忽略过渡与动画后的 `display` 为 `none` 时，应进入惰性状态。例子显式设置 `inert`，焦点和交互的结果不依赖浏览器是否实现了草案中的这条规则。浏览器若不支持示例里的过渡写法，基础样式仍会按 `hidden` 立即显隐。

> [!info] Chrome 157 中的观察（Chrome 157.0.8103.51，核对于 2026-11-12）
> 关闭当下焦点已移出面板、面板已退出无障碍树，而过渡中的计算值 `display` 仍是 `block`，结束后才变为 `none`。这是对浏览器状态的检查，不能代替用真实屏幕阅读器操作验证。

## 关闭面板：先移焦点，再停交互，最后移除盒子

旧写法可以在 `transitionend` 才设 `hidden`，中途再打开或因减少动态效果跳过动画时，就要处理迟到或没有发生的结束事件。利用上节的离散过渡，可以在关闭操作当下把 `hidden` 设为 `true`，由 `display` 的过渡决定何时移除盒子。`inert` 让保留的盒子在淡出期间立即退出交互。它比逐个修改控件的 Tab 顺序更适合整块面板。

图从面板已展开、焦点在“关闭详情”开始。左侧是操作当下改变的 HTML 属性和焦点，右侧是浏览器当时渲染的 `display`、`opacity`。读第二格时，`hidden=true` 是关闭的目标，`display: block` 说明淡出仍在画，那一格已经不能再 Tab 进面板。

![详情面板的关闭过程：先把焦点移回外部触发按钮并同步关闭交互状态，再用180毫秒淡出，最后移除布局盒](resources/css-visibility-close-states.svg)

**先移焦点，再让面板退出交互。** 如果焦点原本在面板内，先聚焦能重新打开面板的按钮。先移除还持有焦点的控件会让焦点失去明确的去处。

下面的 HTML、CSS 和 JavaScript 是同一个例子：

~~~html
<button type="button" aria-controls="report-details" aria-expanded="false">
  Show details
</button>
<section id="report-details" hidden inert>
  <h2>Report details</h2>
  <button type="button" data-close>Close details</button>
</section>
~~~

~~~css
#report-details {
  display: none;
  opacity: 0;
  transition: opacity 180ms ease, display 180ms allow-discrete;
}

#report-details:not([hidden]) {
  display: block;
  opacity: 1;
}

@starting-style {
  #report-details:not([hidden]) { opacity: 0; }
}

@media (prefers-reduced-motion: reduce) {
  #report-details { transition-duration: 0s; }
}
~~~

~~~javascript
const trigger = document.querySelector('[aria-controls="report-details"]');
const panel = document.querySelector("#report-details");
const closeButton = panel.querySelector("[data-close]");

function setDetailsOpen(open) {
  if (!open && panel.contains(document.activeElement)) trigger.focus();
  panel.inert = !open;
  panel.hidden = !open;
  trigger.setAttribute("aria-expanded", String(open));
}

trigger.addEventListener("click", () => setDetailsOpen(panel.hidden));
closeButton.addEventListener("click", () => {
  trigger.focus();
  setDetailsOpen(false);
});
~~~

打开时，`aria-controls` 标识按钮控制的面板，`aria-expanded` 报告已展开。焦点留在触发按钮上，用户可以按 Tab 到面板里唯一的控件 `Close details`。这条路径沿用[文档的焦点顺序](semantic-structure-and-accessibility.md#焦点顺序跟随源码)。

同一个触发按钮再次点击可以关闭。`setDetailsOpen(false)` 只在焦点还在面板内时主动移回去，避免打断面板外的键盘操作。`Close details` 是明确的返回入口，它总会把焦点送回触发按钮，因为鼠标点击控件后，浏览器不一定把焦点给这个按钮。

淡出途中再打开，函数立刻恢复面板可用状态，CSS 随目标改变。若用户选择[减少动态效果](transitions-and-animations.md#自动运动要能停下来)，同样按这个顺序更新属性，过渡时长为零。

## 隐藏状态归属性，运动归 CSS

详情已经可以在操作当下关闭，同时留 `180ms` 画淡出。CSS 在这里接到的是两个已经确定的外观。再往前一步，如果希望按钮变色时先快后慢，或者面板途中要经过一个指定的位置，该用哪种机制？见[过渡和关键帧动画怎样选，怎样不伤性能和可访问性？](transitions-and-animations.md)。

> [!info]- 来源
> - 五种方式对照表中 `display` 与显示盒生成：W3C CSS Display Level 3，Candidate Recommendation Draft（2026-06-05），[CSS Display](https://www.w3.org/TR/css-display-3/)，核对于 2026-11-12。
> - `visibility` 的继承与后代覆盖：W3C CSS Display Level 3，§4，[visibility](https://www.w3.org/TR/css-display-3/#visibility)，核对于 2026-11-12。
> - `opacity` 不继承、整组透明绘制与命中测试：W3C CSS Color Level 4，Candidate Recommendation Draft（2026-11-03），[CSS Color](https://www.w3.org/TR/css-color-4/)，核对于 2026-11-12。
> - `pointer-events: none`、顺序焦点导航和后代使用 `auto` 恢复命中：W3C CSS Basic User Interface Level 4，Working Draft，[Exclusion from Hit-testing](https://www.w3.org/TR/css-ui-4/#pointer-events-control)，核对于 2026-12-03。
> - `inert` 子树的交互、焦点与辅助技术行为，以及 modal dialog 例外：WHATWG HTML Living Standard（2026-11-11 更新），[Inert subtrees](https://html.spec.whatwg.org/multipage/interaction.html#inert-subtrees)，核对于 2026-11-12。
> - 普通 `hidden` 与 `hidden="until-found"`、`beforematch` 与布局包含要求：WHATWG HTML Living Standard（2026-11-11 更新），[The `hidden` attribute](https://html.spec.whatwg.org/multipage/interaction.html#the-hidden-attribute)，核对于 2026-11-12。
> - 折叠章节的页内查找条件见 [Chrome — Making collapsed content accessible with hidden=until-found](https://developer.chrome.com/docs/css-ui/hidden-until-found)。`@starting-style` 和 `allow-discrete` 的进出场分工见 [Chrome — Four new CSS features for smooth entry and exit animations](https://developer.chrome.com/blog/entry-exit-animations)。
> - `aria-hidden` 与 `aria-expanded` 状态：W3C WAI-ARIA 1.2，Recommendation（2023-06-06），[WAI-ARIA](https://www.w3.org/TR/wai-aria-1.2/)，核对于 2026-11-12。
> - 关闭时先移焦点、键盘操作与焦点管理：W3C WAI [ARIA APG Keyboard Interface](https://www.w3.org/WAI/ARIA/apg/practices/keyboard-interface/)，核对于 2026-11-12。
> - 展开控件的按钮、键盘与 `aria-expanded` / `aria-controls` 约定：W3C WAI [ARIA APG Disclosure Pattern](https://www.w3.org/WAI/ARIA/apg/patterns/disclosure/)，核对于 2026-11-12。
> - 鼠标点击按钮后是否获得焦点由 user agent 决定：WHATWG HTML，[Focus](https://html.spec.whatwg.org/multipage/interaction.html#focus)，click focusable 定义，核对于 2026-11-12。
> - `allow-discrete` 离散过渡：W3C CSS Transitions Level 2，Working Draft（2026-02-04），[transition-behavior](https://www.w3.org/TR/css-transitions-2/#transition-behavior-property)，核对于 2026-11-12。
> - `display` 过渡中生成/移除显示盒的时点，以及 `display: none` 元素的惰性规定：W3C CSS Display Level 4，§2.9，Working Draft（2025-11-06），[Animating and Interpolating display](https://www.w3.org/TR/css-display-4/#display-animation)，核对于 2026-11-12。
> - 减少动态效果偏好：W3C Media Queries Level 5，Working Draft（2026-02-19），[prefers-reduced-motion](https://www.w3.org/TR/mediaqueries-5/#prefers-reduced-motion)，核对于 2026-11-12。
