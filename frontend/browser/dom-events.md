# 一次点击怎样传播到处理器，处理器该怎样注册和清理？

点中“最早优先”里的文字或箭头时，浏览器命中的可以是按钮里的子元素。排序需要的却是按钮上的 `data-sort`。上一章已经给出了[报表 HTML 和 `applySort(reports, controls, sort)`](./dom-queries-and-updates.md)，本章用这次点击连起命中的节点、监听器的位置和排序值。再用拖动和尺寸变化看同一类选择：应该监听哪个对象，要保留什么状态，页面区域移除时怎样清理。

## 注册和移除监听器

假设工具栏除了排序还要记录点击。用 `element.onclick = handler` 只有一个槽位，记录函数会覆盖原有的排序函数。用 `addEventListener(type, listener, options)` 可以各自注册，也可以只移除记录功能。事件名写 `"click"` 或 `"keydown"`，省去 `on` 前缀。

监听器的寿命跟着用途走。只关闭日志、只响应一次、撤掉整块区域，可以分别这样处理。

- **`removeEventListener()`。** 在同一目标上用同一事件名、同一个函数引用和相同的 `capture` 设置移除。这里的 `capture` 决定是否在事件向目标传播的路上接收，下节会跟踪这段路径。重写一个箭头函数或重新调用一次 `bind()` 都会得到另一份函数引用。
- **`{ once: true }`。** 监听器第一次运行前就被移除，适合只响应一次的事件。
- **`{ signal }`。** 一个区域可以同时监听自己的点击和窗口尺寸变化。两个监听器共享一个 `AbortSignal` (中止信号)，移除区域时用一次 `abort()` 把它们一起清掉。窗口仍在，即使区域已移除也要清理它上面的监听器。信号的完整语义见[取消、超时和并发上限各自停得住什么？](../javascript/cancellation-timeouts-and-concurrency.md)。

~~~javascript
const region = new AbortController();
const controls = document.querySelector("#sort-controls");

function logEvent(event) { console.log(event.type); }
controls.addEventListener("click", logEvent);
controls.removeEventListener("click", logEvent); // 同一引用，移除成功

controls.addEventListener("click", logEvent, { signal: region.signal });
window.addEventListener("resize", logEvent, { signal: region.signal });
region.abort(); // 两个监听器一起移除
~~~

## 一次点击沿哪条路径传播？

浏览器先根据命中的节点确定 event path (传播路径)。在报表页的普通 DOM 树里，这条路径从 `Window` 经 `Document` 和各级祖先到达目标。不同监听器按阶段接手同一次点击。

1. **capture phase (捕获阶段)**：从 `Window` 向内，运行用 `{ capture: true }` 注册的监听器。
2. **target phase (目标阶段)**：在目标节点上，先运行捕获监听器，再运行普通监听器。
3. **bubble phase (冒泡阶段)**：从目标的父节点向外，运行普通监听器。只有 `bubbles` 为 true 的事件才有这一段，`click` 会冒泡。

被点中的节点取决于命中位置。点文字，目标是 `.sort-label` 这个 `span`。点 SVG 箭头的可见描边，目标是 `path`。点图标留白，目标可能是 `svg`，取决于 SVG 的可见填充、描边和 `pointer-events` 规则。后两条路径都不经过文字所在的 `span`。

### target 与 currentTarget

`event.target` 在这次普通 DOM 派发中一直指最初命中的节点。`event.currentTarget` 随监听器变化，指当前监听器挂在哪个对象上。事件派发结束后，`currentTarget` 会重置为 `null`。异步使用时，先在监听器里存下节点或所需字段。

给文字和它的几个祖先各装一个日志，观察同一次点击怎样走过不同节点。点“Oldest first”时，五次回调中的 `target` 都是 `span`，`currentTarget` 则依次是 `body`、`span`、按钮、工具栏、`body`。

~~~javascript
const controls = document.querySelector("#sort-controls");
const button = controls.querySelector('button[data-sort="oldest"]');
const label = button.querySelector(".sort-label");

document.body.addEventListener("click", () => console.log("body capture"), { capture: true });
label.addEventListener("click", () => console.log("span target"));
button.addEventListener("click", () => console.log("button bubble"));
controls.addEventListener("click", () => console.log("controls bubble"));
document.body.addEventListener("click", () => console.log("body bubble"));
// 点“Oldest first”文字：
// body capture → span target → button bubble → controls bubble → body bubble
~~~

图用上面同一条路径。工具栏那一格展示应用实际要装的委托监听器，代替同位置的 `controls bubble` 日志。顺着箭头看 `target` 怎样保持为 `span`，以及应用在哪一格取出 `oldest`。

![普通 DOM 树中 click 的监听器顺序，以及 target 与 currentTarget 的变化](resources/dom-manipulation-and-events-event-path.svg)

### 监听器里的 this 指向谁

DOM 调用普通函数监听器时，把 `currentTarget` 作为 `this`。如果工具栏用普通函数监听点击，`this` 就是工具栏。箭头函数的 `this` 来自定义处的外层，直接用 `event.currentTarget` 就能用两种写法得到同一个工具栏。

~~~javascript
const controls = document.querySelector("#sort-controls");
const button = controls.querySelector('button[data-sort="oldest"]');
const results = [];

controls.addEventListener("click", function (event) {
  results.push(this === controls && this === event.currentTarget && event.target === button);
});
controls.addEventListener("click", (event) => {
  results.push(event.currentTarget === controls && event.target === button);
});
button.click(); // 脚本点的是 button，不经过对文字或图标的命中检测
results; // [true, true]
~~~

若用 `obj.handle.bind(obj)` 绑定监听器里的 `this`，先存下返回的函数，之后才能用同一引用移除。完整规则见[函数里的变量和 this 从哪来？](../javascript/scope-closures-and-this.md)。

## 哪些事件不冒泡，影子边界又改变什么？

工具栏用普通监听器接住后代的 `click`，靠的是事件会冒泡。决定把监听器挂在祖先时，先看这种事件会不会走到冒泡阶段。

- **焦点。** 输入框获得、失去焦点时派发的 `focus` 和 `blur` 不冒泡；父级要统一处理焦点变化，监听会冒泡的 `focusin` 和 `focusout`。
- **元素滚动。** 元素滚动时派发的 `scroll` 不冒泡，要监听在实际滚动的那个容器上（见后文）。

组件把按钮放进 Shadow DOM (影子 DOM) 时，还要问这次事件能否穿过影子边界。以影子树内的原生点击为例，外部监听器能收到事件，但 `target` 会被 retarget (重定向)为组件的宿主元素，外部的 `closest()` 无法从这个宿主找回内部按钮。`composed` 决定能否穿过这个边界，`bubbles` 决定是否沿路径冒泡。下面的报表工具栏仍在普通文档树里。

## 事件委托：在父级处理一组子控件

只有两个固定按钮时，可以逐个注册，从 `currentTarget` 读各自的排序值。若工具栏会动态增加按钮，就要在每次插入时注册。点击事件可以冒泡到工具栏，因此可以统一在工具栏监听。

event delegation (事件委托)把一组子控件的监听放到共同的父级。事件要能冒泡到父级，父级要负责这些控件，且能从命中的元素认出具体控件。这样插入新按钮时可以沿用同一个监听器，代价是每次收到点击都需要判断命中的是谁。

报表页的工具栏正好满足这些条件。处理器从命中的节点出发，向上找到带 `data-sort` 的按钮，再交给上一章的 `applySort()`：

~~~javascript
const controls = document.querySelector("#sort-controls");
const reports = document.querySelector("#reports");

controls.addEventListener("click", (event) => {
  const target = event.target instanceof Element ? event.target : null;
  const button = target?.closest("button[data-sort]");
  if (!button || !controls.contains(button)) return;

  const sort = button.dataset.sort; // 点“最早优先”时得到 "oldest"
  applySort(reports, controls, sort);
});
~~~

首章的 `/reports.js` 已使用这段委托。这里接上上一章的新排序函数，以命中文字为例。

1. 事件冒泡到工具栏，`event.target` 仍是 `span`，`currentTarget` 是工具栏。`instanceof Element` 先确认目标能调用元素查询方法。
2. `closest("button[data-sort]")` 从目标自身开始向上找，找到“最早优先”按钮。
3. `closest()` 可能一路找到工具栏之外的祖先，`controls.contains(button)` 确认按钮属于这个工具栏。
4. 读出 `button.dataset.sort` 得到 `"oldest"`，`applySort()` 把行移成 April、May，并把两个按钮的 `aria-pressed` 改为 `"false"`、`"true"`。

处理器同步返回时，DOM 已经是新顺序；画面要等后续的渲染机会才更新。地址栏里仍是 `sort=recent`，让 URL 和前进/后退跟上这次状态变化，见[地址变了，浏览器什么时候加载新文档，界面状态何时该写进 URL？](./navigation-history-and-url-state.md)。

不适合委托的情况也来自这三个条件：`focus`、元素 `scroll` 这类不冒泡的事件；子控件归另一个组件管理，父级不该替它决定行为；或者目标无法用选择器可靠识别。

## 默认动作和传播控制是两回事

假设把工具栏放进筛选表单。按钮若没声明 `type="button"`，点击除了运行排序监听器，还可能触发表单提交。表单提交是浏览器的 default action (默认动作)。要保留点击传播、只去掉提交，优先给排序按钮写明类型。需要在监听器里处理时，则看要取消的是默认动作还是后续传播。表单按钮的规则见[表单控件怎样命名、提交和校验](../html-css/accessible-forms-and-submission.md)。

| 方法 | 作用 | 不做什么 |
|---|---|---|
| `preventDefault()` | 取消默认动作；前提是事件 `cancelable` 为 true，且监听器不是 passive | 不停止传播 |
| `stopPropagation()` | 当前这一组监听器运行完后停止继续传播 | 不取消默认动作 |
| `stopImmediatePropagation()` | 在上一行基础上，跳过当前节点本轮其余监听器 | 不取消默认动作 |

“本轮”指同为捕获或同为普通监听器的一组。目标节点上有一个特例：浏览器先跑目标上的捕获监听器，再跑普通监听器（两轮里 `eventPhase` 都是 `AT_TARGET`）；若捕获监听器调用了 `stopPropagation()`，目标上的普通监听器也会被跳过。

### passive 监听器

如果监听滚轮或触摸只是为了观察，就把监听器声明为 passive (被动)，即 `{ passive: true }`。浏览器因此可以继续滚动，无须等待回调决定是否取消。注册在 `Window`、`Document`、`documentElement` 或 `body` 上的 `touchstart`、`touchmove`、`wheel`、`mousewheel` 监听器，默认就是 passive。确实需要拦截时，显式写 `{ passive: false }`，并在调用 `preventDefault()` 前检查 `event.cancelable`。

## 移动端的点击延迟与触摸手势

触摸时，浏览器还要区分轻触、滚动和缩放。在部分移动浏览器上，第一次轻触后要等一会儿判断是否还有第二下，以便识别双击缩放。Chrome 的诊断文档把初始视口未适配移动端的这段等待写为最多 300 毫秒。遇到的若是这段等待，解决点在视口和手势设置。

处理顺序是：

1. 先设置与设备宽度一致的视口（viewport 元标签的含义见[页面结构怎样让所有人都能读懂和操作？](../html-css/semantic-structure-and-accessibility.md)），不要为绕开延迟而禁止用户缩放：

   ~~~html
   <meta name="viewport" content="width=device-width, initial-scale=1">
   ~~~

2. 某个控件不需要双击缩放、但仍应允许平移和双指缩放时，对它使用 `touch-action: manipulation`：

   ~~~css
   #sort-controls button[data-sort] { touch-action: manipulation; }
   ~~~

3. 不要用 `touch-action: none` 全局禁止触摸操作；除非在目标设备上实测仍有问题，也不要同时在 `touchend` 和 `click` 上触发同一动作，否则触摸后浏览器派发的 `click` 会让动作执行两次。

使用原生 `<button>` 还有一个好处。聚焦后按 Enter 或空格也会触发激活，排序仍可走同一个 `click` 监听器。像方向键移动卡片这样的额外操作，才需要单独解释按下的是哪个键。

## 键盘事件：按键含义、物理位置与自动重复

键盘事件有三种常用信息。`key` 是当前布局和修饰键下的按键含义，`code` 是物理按键位置，`repeat` 标出按住后的自动重复。`keydown` 表示按下，`keyup` 表示释放。下表用美式键盘上的同一物理键说明这三个值可以怎样变化。

| 收到的 `keydown` | `key` | `code` | `repeat` |
|---|---|---|---|
| 初次按下数字 2 | `"2"` | `"Digit2"` | `false` |
| 按住 Shift 后初次按下同一键 | `"@"` | `"Digit2"` | `false` |
| 不按 Shift，长按 2 的后续自动重复 | `"2"` | `"Digit2"` | `true` |

判断“向左移动”这类语义时读 `key === "ArrowLeft"`；只有游戏控制这类要固定物理位置的场景才考虑 `code`，并要处理不同键盘布局的差异。某个动作若要求每次按下只执行一次，可以忽略 `repeat` 为 true 的事件；但这替代不了限流或服务端去重。旧的 `keypress` 和数字式 `keyCode` / `which` 是兼容接口，新代码不要用它们判断字符。

键盘事件也不等于文本变化：粘贴、语音输入和 Input Method Editor (IME，输入法编辑器)都会改变文本，却不一定一次 `keydown` 对应一个字符。观察编辑结果用 `input` 事件；需要在变化发生前处理编辑意图时，用 `beforeinput`，并结合 composition (组合输入)事件判断输入法是否还在组字。

## 指针拖动：坐标、捕获与三种结束

下面单独做一张可移动的 May 报表卡片，关注用户用鼠标、手指或笔按住并拖出卡片的情况。若只在卡片上监听鼠标移动和松开，出界后就可能收不到事件。用统一的指针事件，再让卡片捕获发起拖动的那根指针，拖出卡片后也能继续更新位置。

Pointer Events (指针事件)把鼠标、触摸和笔统一成 `pointer*` 事件。`setPointerCapture(pointerId)` 让这根指针的后续事件继续发给卡片。移动和结束都要匹配当前的 `pointerId`，避免另一根指针干扰拖动。指针坐标有三个参照系：

| 属性 | 参照系 | 回答的问题 |
|---|---|---|
| `clientX / clientY` | viewport (视口) | 指针在当前可视区域的哪里 |
| `pageX / pageY` | 文档 | 指针在页面内容坐标中的哪里 |
| `screenX / screenY` | 屏幕 | 指针相对设备显示区域的位置 |

卡片放在定位容器里。当容器不滚动、未缩放和旋转时，指针在视口里的位移就是卡片在容器里要加上的位移。按下时保存两份起点，指针的 `clientX` / `clientY`，以及卡片的 `offsetLeft` / `offsetTop`。有变换或滚动时，要先统一坐标参照。卡片起点怎样测，见[几何 API 一章](./rendering-pipeline-and-forced-layout.md#offsetLeft%20相对谁：offsetParent%20的三种情况)。

正常松手会触发 `pointerup`，系统接管手势时可能触发 `pointercancel`。若拖动中先收到 `lostpointercapture`，说明捕获已提前释放。下图对照指针从 `(100, 60)` 移到 `(128, 76)` 后，这三种结束怎样改变卡片的位置。

~~~mermaid
%%{init: {"flowchart": {"rankSpacing": 30, "nodeSpacing": 32, "wrappingWidth": 290}}}%%
flowchart TD
  A["卡片在 (0, 0)，drag = null"]
  A -->|"有效的 pointerdown"| B["记录指针起点 (100, 60) 和卡片起点<br/>调用 setPointerCapture(pointerId)"]
  B -->|"pointermove，指针移到 (128, 76)"| C["卡片移到 (28, 16)"]
  C -->|"pointerup"| D["清空 drag<br/>保留 (28, 16)"]
  C -->|"pointercancel 或先收到<br/>lostpointercapture"| E["清空 drag<br/>恢复 (0, 0)"]
~~~

浏览器处理完 `pointerup` 或 `pointercancel` 会自动释放捕获。若随后收到 `lostpointercapture`，此时 `drag` 已清空，处理器直接返回。

~~~html
<div id="report-canvas">
  <button id="movable-report" type="button" aria-describedby="move-report-help">
    May report
  </button>
</div>
<p id="move-report-help">鼠标或触摸拖动卡片；聚焦后也可用方向键移动。</p>
~~~

~~~css
#report-canvas { position: relative; width: 24rem; height: 12rem; border: 1px solid; }
#movable-report { position: absolute; left: 0; top: 0; touch-action: none; }
~~~

~~~javascript
const card = document.querySelector("#movable-report");
let drag = null;

card.addEventListener("pointerdown", (event) => {
  const secondaryMouse = event.pointerType === "mouse" && event.button !== 0;
  if (drag || !event.isPrimary || secondaryMouse) return;
  drag = {
    pointerId: event.pointerId,
    x: event.clientX, y: event.clientY,
    left: card.offsetLeft, top: card.offsetTop,
  };
  card.setPointerCapture(event.pointerId);
});

card.addEventListener("pointermove", (event) => {
  if (!drag || drag.pointerId !== event.pointerId) return;
  card.style.left = `${drag.left + event.clientX - drag.x}px`;
  card.style.top = `${drag.top + event.clientY - drag.y}px`;
});

function finishDrag(event, canceled = false) {
  if (!drag || drag.pointerId !== event.pointerId) return;
  const start = drag;
  drag = null;
  if (canceled) {
    card.style.left = `${start.left}px`;
    card.style.top = `${start.top}px`;
  }
}

card.addEventListener("pointerup", (event) => finishDrag(event));
card.addEventListener("pointercancel", (event) => finishDrag(event, true));
card.addEventListener("lostpointercapture", (event) => finishDrag(event, true));

card.addEventListener("keydown", (event) => {
  const step = event.shiftKey ? 24 : 8;
  const moves = { ArrowLeft: [-step, 0], ArrowRight: [step, 0],
                  ArrowUp: [0, -step], ArrowDown: [0, step] };
  const move = moves[event.key];
  if (!move) return;
  event.preventDefault();
  card.style.left = `${card.offsetLeft + move[0]}px`;
  card.style.top = `${card.offsetTop + move[1]}px`;
});
~~~

方向键走单独的路径，每次 `keydown` 移 8 个 CSS 像素，按住 Shift 时移 24 个。`preventDefault()` 阻止这些方向键再滚动页面。

`touch-action: none` 禁止从卡片上开始的平移和缩放，否则触摸拖动会被浏览器当作滚动并触发 `pointercancel`。它只放在确实需要拖动的小控件上，页面其余区域照常滚动。同理，`contextmenu`、`selectstart` 的默认动作可以在特定的自定义交互上取消，但全页禁用右键菜单或文字选择会拿走浏览器本身的操作，也起不到任何安全作用。

卸载这张卡片时要注意：捕获中的元素被移出文档后，规范建议（SHOULD）把 `lostpointercapture` 改发给 `document`，卡片自己的监听器不一定收得到。所以先清空状态、释放捕获，再移除节点：

~~~javascript
function disposeCard() {
  const activeDrag = drag;
  drag = null;
  if (activeDrag && card.hasPointerCapture(activeDrag.pointerId)) {
    card.releasePointerCapture(activeDrag.pointerId);
  }
  card.remove();
}
~~~

## 窗口尺寸、元素尺寸与滚动该监听在哪里？

布局若只随视口宽度变化，监听 `window.resize` 就够了。展开说明面板却能在视口不变时挤窄列表。只改样式可用 [CSS 容器查询](../html-css/responsive-units-and-layout.md)。若代码要按列表的实际宽度重画图表，就用 `ResizeObserver` 观察元素尺寸。

| 想知道 | 监听什么 | 注意 |
|---|---|---|
| 窗口（视口）尺寸变了 | `window` 的 `resize` | 父容器单独变大小时不会触发 |
| 某个元素自身尺寸变了 | `ResizeObserver` (尺寸变化观察器) | 用 `disconnect()` 停止观察 |
| 页面或容器滚动了 | 页面用 `window`，元素用实际滚动的那个容器 | 元素的 `scroll` 不冒泡 |

这些事件都可能高频触发，处理器只做界面确实需要的更新；需要限频时，debounce 和 throttle 的语义见[怎样包装一个函数而不弄丢参数、this 和结果？](../javascript/wrapping-functions.md)。

下例记录宽度用来诊断图表在哪种尺寸下显示异常。能观察容器时记录其内容盒宽度。否则只记录视口宽度，放在另一个字段，图表仍需要测容器才能按实际宽度重画。用 `typeof ResizeObserver === "function"` 直接检测所需能力。

~~~javascript
const reportList = document.querySelector("#reports");
const lifetime = new AbortController();
let sizeObserver = null;

function recordViewportWidth() {
  reportList.dataset.viewportWidth = String(window.innerWidth);
}

if (reportList && typeof ResizeObserver === "function") {
  sizeObserver = new ResizeObserver(([entry]) => {
    if (entry) reportList.dataset.containerWidth = String(Math.round(entry.contentRect.width));
  });
  sizeObserver.observe(reportList);
} else if (reportList) {
  window.addEventListener("resize", recordViewportWidth, { signal: lifetime.signal });
  recordViewportWidth();
}

function stopObservingReport() {
  lifetime.abort();
  sizeObserver?.disconnect();
}
~~~

支持 `ResizeObserver` 时记录的是报表容器的实际宽度；退回 `resize` 时只能知道视口变化。移除这块页面区域的代码负责调用 `stopObservingReport()`，监听器和观察器一起清理。

`navigator.language` 报告首选语言，`navigator.platform` 和 `navigator.userAgent` 是平台和浏览器标识。这里关心的是接口能否调用，和这些字符串无关。更多例子见[用一个新 API 之前，怎样确认运行时真的支持？](../javascript/feature-availability.md)。

## 交给 React 时交出的是意图

如果报表页改由 React 管理，浏览器照常派发 `click`。应用仍从按钮读出 `oldest`，接下来交给 React 的是一次 state (状态)更新，由 React 计算并提交新行序。直接移动 React 管理的节点，下次提交可能覆盖这次移动。React 接手后的步骤见[React 怎样把一次用户操作变成界面更新？](../ui-state/react-update-model.md)。

> [!info] React 19 实例：事件对象与 currentTarget（核对 React DOM v19.2.0，2026-11-12）
> React 16 及更早的 Web 事件会复用事件对象，处理器结束后异步读字段前需要保存值或调用 `persist()`。React 团队说明，现代浏览器下这份复用带来的性能收益有限，而且容易让异步代码读到空值。React 17 起移除 Web 事件池，事件仍按树传播。每次监听器的 `currentTarget` 仍只在调用期间有效。
>
> - JSX 事件处理器收到的是 SyntheticEvent (合成事件)。`onClick` 在冒泡阶段运行，`onClickCapture` 对应捕获阶段；`currentTarget` 指向写了该事件属性的元素。
> - `persist()` 在 React DOM 中已无作用。在 `await` 之前先把这次处理器所需的 `currentTarget` 字段读成普通字符串：
>
>   ~~~jsx
>   // <button data-sort="oldest" onClick={handleSort}>Oldest first</button>
>   async function handleSort(event) {
>     const intent = event.currentTarget.dataset.sort;
>     await savePreference(intent);
>     setSort(intent); // 用已保存的字符串，不再读 event.currentTarget
>   }
>   ~~~
>
>   若把处理器绑在工具栏上，`currentTarget` 就是工具栏，读不到按钮的 `data-sort`。
> - React 16 及更早把内部监听器委托到 `document`。两棵树嵌套、都在 `document` 接收点击时，内层调用 `stopPropagation()` 仍挡不住同一节点上的外层监听器。React 17 把委托移到各自的根容器，两棵新版树嵌套时，内层可以在事件到达外层根之前截停它。
> - 原生 `focus` / `blur` 不冒泡，React 的 `onFocus` / `onBlur` 却沿 React 树冒泡。React Native 的事件系统另有规则。

## 处理器返回之后

回到原生报表页。工具栏接到点击后得到 `oldest`，`applySort()` 已把两个原有节点移成 April → May，并更新 `aria-pressed`。下一章从这个新 DOM 和屏幕上的旧画面出发，看[哪些结果要重算，以及在处理器里测尺寸为什么可能把布局提前](./rendering-pipeline-and-forced-layout.md)。

如果应用自己实现发布与订阅，可以对照[同步事件总线在分发途中增删监听器会怎样？](../javascript/event-bus-and-observer-patterns.md)。

> [!info]- 来源
> - 监听器注册、移除匹配（回调与 capture）、`once`、`signal`、passive 默认值与 `preventDefault()` 条件：[WHATWG DOM Standard, addEventListener](https://dom.spec.whatwg.org/#dom-eventtarget-addeventlistener)，Living Standard，核对于 2026-11-12。
> - 传播路径、三阶段、目标上先捕获后普通监听器、`target` / `currentTarget`、派发结束清空 `currentTarget`、`stopPropagation` / `stopImmediatePropagation`、影子树重定向与 `composed`：[WHATWG DOM Standard, dispatching events、inner invoke](https://dom.spec.whatwg.org/#concept-event-dispatch)，Living Standard，核对于 2026-11-12。
> - 普通函数监听器以 `currentTarget` 为 `this`：[WHATWG DOM Standard, event listener invoke](https://dom.spec.whatwg.org/#concept-event-listener-invoke)；箭头函数不绑定 `this`、`bind` 返回新函数：[ECMAScript 2026 Arrow Function Definitions](https://tc39.es/ecma262/2026/multipage/ecmascript-language-functions-and-classes.html#sec-arrow-function-definitions)、[Function.prototype.bind](https://tc39.es/ecma262/2026/multipage/fundamental-objects.html#sec-function.prototype.bind)、[OrdinaryCallBindThis](https://tc39.es/ecma262/2026/multipage/ordinary-and-exotic-objects-behaviours.html#sec-ordinarycallbindthis)（§10.2.1.2）。
> - SVG 命中按可见 fill/stroke 和 `pointer-events` 判断：[SVG 2, Pointer Events property](https://www.w3.org/TR/SVG2/interact.html#PointerEventsProperty)，W3C Candidate Recommendation Snapshot（2026-10-06），核对于 2026-11-12。
> - 窗口尺寸、页面与元素滚动的事件目标（元素 `scroll` 不冒泡）：[CSSOM View](https://drafts.csswg.org/cssom-view/)，CSS Working Group Editor’s Draft，核对于 2026-11-12。
> - 初始视口未适配移动设备时，点击可能延迟至多 300 毫秒：[Chrome Performance Insights: Optimize viewport for mobile](https://developer.chrome.com/docs/performance/insights/viewport)，发布于 2025-10-08，核对于 2026-11-12。
> - `key`、`code`、修饰键与自动重复，旧 `keypress` 与文本编辑事件的边界：[UI Events](https://www.w3.org/TR/uievents/)，KeyboardEvent 与 Legacy KeyboardEvent；物理键名：[UI Events code Values](https://www.w3.org/TR/uievents-code/)，核对于 2026-11-13。键盘表按规范中的美式布局说明。
> - 指针捕获、`pointercancel`、`lostpointercapture` 与断开连接后改发 document、`touch-action`：[Pointer Events Level 3](https://www.w3.org/TR/pointerevents3/)，W3C Recommendation，2026-06-30，§§4.1、5.1、7；元素尺寸观察与 `disconnect()`：[Resize Observer](https://drafts.csswg.org/resize-observer/)，CSS Working Group Editor’s Draft。核对于 2026-11-12。
> - Navigator 的语言、平台、userAgent 与隐私要求：[WHATWG HTML, The Navigator object](https://html.spec.whatwg.org/multipage/system-state.html#the-navigator-object)，Living Standard，核对于 2026-11-12。
> - React 事件对象、`currentTarget`、React DOM 不使用 `persist()`：[React event object](https://react.dev/reference/react-dom/components/common#react-event-object)；React 17 移除事件池、委托根移入 root container、`onFocus` / `onBlur` 传播：[React 17 release notes](https://legacy.reactjs.org/blog/2020/10/20/react-v17.html)；处理器返回后清空 `currentTarget`：[React DOM v19.2.0 DOMPluginEventSystem.js L240–L252](https://github.com/facebook/react/blob/v19.2.0/packages/react-dom-bindings/src/events/DOMPluginEventSystem.js#L240-L252)。核对于 2026-11-12。
> - React 团队移除 Web 事件池的性能与易用性理由见 [React v17 RC — No Event Pooling](https://legacy.reactjs.org/blog/2020/08/10/react-v17-rc.html#no-event-pooling)。
