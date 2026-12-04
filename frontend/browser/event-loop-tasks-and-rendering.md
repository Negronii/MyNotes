# 事件循环怎样安排任务、微任务和渲染？

上一章的报表页已经显示 May → April，`/reports.js` 也已在工具栏 `#sort-controls` 上注册点击处理器并启用按钮。点“最早优先”会把两行改成 April → May，同时切换按钮的 `aria-pressed`。这一步沿用[前一章的实现](from-url-to-interactive-page.md)，地址仍是 `/reports/42?sort=recent#summary`。

按钮已经启用，点击仍可能等一段时间才生效。同步处理器开始前要等调度，改好 DOM 后还要等画面更新。HTML 定义的 event loop (事件循环)协调窗口中的任务与渲染，本章沿着一次点击看这两段等待分别发生在哪里。

## 一次点击要跨过哪些调度边界

一次点击经过三处交接。

1. **从输入到开始处理。** 用户点击后，浏览器把分发点击安排成一个 task (任务)。当前工作结束、点击任务被选中后，处理器才开始。
2. **从修改 DOM 到结束分发。** 处理器同步改好两行。若它还安排了 microtask (微任务)，例如已兑现 Promise 的后续回调，浏览器会在检查点处理这些延续。检查点可能出现在同一任务的两次监听器调用之间，也会出现在任务结束时。
3. **从新 DOM 到新画面。** 浏览器要在后续的更新渲染任务中把 DOM 变化画出来。`requestAnimationFrame` 可以把动画写入安排在这轮的样式和布局之前。

## task 与 task source：下一项工作从哪里选

如果所有工作共用一条先进先出队列，用户点击就得排在此前到达的一长串计时器后面。HTML 给浏览器留了按类别分开调度的空间。task source (任务源)给任务标明类别，例如用户交互、计时器和更新渲染。一次点击的分发和一次到期的计时器回调各是一项任务。

每个任务源对应一个 task queue (任务队列)，同一个队列也可以接收多个来源的任务。事件循环先选一个有可运行任务的队列，再取其中最早的可运行任务。浏览器可以优先选用户交互所在的队列，跨队列的选择由实现决定。即使点击被优先选中，也得等正在执行的任务做完。

例如，点击到达时主线程正跑一段长脚本，浏览器可以先安排点击任务，处理器仍要等那段脚本返回、相关微任务处理完、点击任务被选中。

## 渲染机会：画面更新也要排队

渲染也有两个时刻。浏览器根据屏幕刷新、页面可见性和性能等条件判断有没有 rendering opportunity (渲染机会)，有机会时可以安排更新渲染任务。规范允许这一步与事件循环主步骤并行发生。因此长脚本运行期间仍可能出现渲染机会，已排入的更新任务要等循环选中才能真正运行。

更新渲染任务和其他任务一样要参与队列选择。若计时器任务和渲染任务都已可运行、又在同一个队列里，先取较早入队的那个；若在不同队列，选哪个由用户代理决定。因此规范不保证每次点击之后立刻更新画面。

已选中的渲染任务也可以跳过某份文档。例如该文档在这一轮没有渲染机会，或者没有待执行的 `requestAnimationFrame` 回调，且浏览器判断更新对画面没有影响。

## 微任务检查点

一项点击任务可以依次调用多个监听器。要知道第一个监听器安排的 Promise 回调会在第二个监听器之前还是之后执行，先要弄清微任务队列怎样排空，再看浏览器在哪里停下来检查这个队列。

### 微任务按什么顺序运行

例如，对已兑现的 Promise 调用 `.then()` 会安排一个 reaction (处理函数)。ECMAScript 把执行它这件事定义为 Promise job (Promise 作业)，浏览器把这个作业接进微任务队列。`queueMicrotask()` 则直接往同一个队列放回调。两者都得等当前同步代码让出调用栈。

下面的例子里，一个微任务在运行时又排入另一个微任务：

```javascript
console.log("start");
setTimeout(() => console.log("timer task"), 0);
Promise.resolve().then(() => {
  console.log("Promise reaction");
  queueMicrotask(() => console.log("queued by reaction"));
});
queueMicrotask(() => console.log("queued microtask"));
console.log("end");
```

输出顺序是 `start`、`end`、`Promise reaction`、`queued microtask`、`queued by reaction`，之后才是 `timer task`。推演如下：

1. 同步代码依次输出 `start`、`end`，期间登记了一个计时器、入队了 Promise reaction，又入队了 `queued microtask`。此时微任务队列是 `[reaction, queued microtask]`。
2. 脚本结束、调用栈变空，进入微任务检查点。先运行 reaction，它输出后把 `queued by reaction` 排到队尾，队列变成 `[queued microtask, queued by reaction]`。
3. 检查点不会因为某个微任务返回就结束，而是一直取到队列为空，所以接着运行剩下两项。
4. 计时器回调是一个独立的任务，要等延迟到期、并被事件循环选中后才运行。

### 两个入口：任务结束时，以及调用栈变空时

浏览器自己派发事件时，可以调用一个监听器、收回控制权，再调用下一个。监听器返回后往外看，如果还有一层 JavaScript 在运行，比如调用这次派发的外层脚本，JavaScript 调用栈就还没空。

- **任务结束时。** 整项工作做完，浏览器排空微任务，再选下一项任务。
- **回调返回且调用栈变空时。** 浏览器从 JavaScript 回调收回控制权，弹出这次执行的上下文。如果栈空，就先排空微任务，再回到当前任务的下一步，例如继续分发事件。

两处用的是同一个排空算法。图中左边的实线回到“选任务”，右边的虚线回到“当前任务”。右边的清理是规范对一次回调退出的两个步骤，触发检查的是脚本清理后栈是否已空。排空过程中若再次碰到检查点，防重入标志让原来的排空过程继续处理队列。

![用户输入、计时器与渲染机会怎样成为候选任务，两个微任务检查点分别回到任务选择和当前任务](resources/event-loop-task-selection.svg)

### 报表点击中的检查点

仍用用户实际点击“最早优先”这一次操作。为了看清检查点，在排序监听器 A 里加上刚才的微任务和计时器，再加一个只记日志的监听器 B，排在 A 之后。

A 返回时，DOM 已按 April → May 排好，两个按钮的 `aria-pressed` 也已互换，画面还要等渲染。下图对照两种点击在 A 返回时的调用栈，说明为什么 B 会排在微任务前面或后面。

~~~mermaid
%%{init: {"flowchart": {"rankSpacing": 32, "nodeSpacing": 34, "wrappingWidth": 300}}}%%
flowchart TD
  A["监听器 A 更新 DOM、排入微任务后返回"] --> S{"调用栈<br/>为空吗？"}
  S -->|"浏览器派发，栈已空"| M1["在同一次点击任务内<br/>排空微任务"]
  M1 --> B1["恢复事件分发，运行 B"]
  S -->|"脚本调用 .click()，栈未空"| B2["继续事件分发，运行 B"]
  B2 --> C[".click() 返回<br/>外层脚本继续运行"]
  C --> M2["外层脚本结束，栈变空<br/>排空微任务"]
  B1 --> T["当前任务结束<br/>再次检查微任务队列"]
  M2 --> T
~~~

两条路径都按前例的入队顺序运行 A 安排的微任务。实际点击时，B 返回后也经过检查点。本例 B 只记日志，此时微任务队列已空。当前任务结束后，渲染任务和计时器任务谁先执行仍取决于队列选择。

### 脚本调用 `.click()` 时为什么不同

`element.click()` 在调用它的脚本内同步分发事件，因此分发过程中这个调用者始终在栈上。测试里用 `.click()` 模拟点击、又依赖微任务时序的代码，可能观察到与真实点击不同的顺序。

## 计时器：`setTimeout(0)` 与已兑现的 Promise 各等什么

**延迟是下限，不是准点。** `setTimeout(fn, ms)` 登记一个计时器，延迟到期后才把回调作为任务排入计时器任务源。到期之后，任务还要等当前任务结束、等事件循环选中它。所以 `ms` 是最早可运行的时间，实际运行只会更晚。规范还在两处允许更晚：

- 嵌套层级超过 5 层的计时器（计时器回调里再登记计时器，层层嵌套），延迟小于 4 ms 时按 4 ms 处理。
- 用户代理可以再额外等待一段由实现决定的时间。浏览器借此对后台标签页、省电模式下的计时器节流。

**`setTimeout(fn, 0)` 只是安排一个之后的任务。** 它不会在当前同步代码中途切走，也不保证排在下一次渲染更新之前或之后。

**已兑现 Promise 的延续留在微任务里。** 如果在一段长计算的每一批末尾写 `await Promise.resolve()`，下一批就会排进微任务队列。检查点会把后续再追加的批次也一并跑完，输入和渲染仍在等下一次任务选择。若等待的是一个尚未完成的请求 Promise，延续要等它兑现或拒绝才入队。

**真正的让出。** 一段有界计算要给输入和渲染让路，可以拆成多个后续任务（例如每批处理一部分后用 `setTimeout` 安排下一批），交给 Web Worker，或使用框架提供、目标环境支持的调度机制。React 等框架的调度器也建立在这些宿主机制之上，不是 HTML 规范的任务源。50,000 行排序这类计算怎样分块或移进 Worker，见[用户觉得慢时，怎样从指标走到证据？](../delivery/performance-metrics-and-diagnosis.md)。

**按回调次数计时会漂移。** `setInterval(fn, 1000)` 的回调可能晚到。比如主线程忙了两秒，倒数只执行了一次回调，如果只减一秒，显示就会落后。下面用 `performance.now()` 的毫秒数记下 5 秒后的截止时刻，每 250 ms 尝试刷新一次显示。一次回调若在 2.2 秒时运行，剩余 2.8 秒，向上取整就显示 3。

```javascript
const deadline = performance.now() + 5000;
const timer = setInterval(() => {
  const remaining = Math.max(0, Math.ceil((deadline - performance.now()) / 1000));
  render(remaining); // render 是应用自己的显示函数
  if (remaining === 0) clearInterval(timer);
}, 250);
```

`clearTimeout()`/`clearInterval()` 只能阻止尚未开始运行的回调；回调一旦开始，清除计时器撤销不了它已经做的事。异步回调用 `setInterval` 轮询时，上一次请求还没结束下一次就可能开始，这类重叠和取消问题见[取消、超时和并发上限各自停得住什么？](../javascript/cancellation-timeouts-and-concurrency.md)。

## `requestAnimationFrame`：把写入对齐到渲染更新

用 `setInterval(fn, 16)` 逐次移动元素，计时器每到期就争取运行，即使这时没有新帧可画。刷新节奏不一样或主线程忙时，有的写入会挤在同一帧前。动画需要的是每当浏览器准备更新画面时，按已过去的时间写一次位置。普通轮询仍按时间触发，需要用计时器。

`requestAnimationFrame(callback)`（rAF）把回调登记到文档的动画帧回调列表。它既不是独立任务，也不是微任务：用户代理选中更新渲染任务后，HTML 在这一轮常规样式和布局更新**之前**依次运行这些回调。页面有渲染机会、用户代理又没有跳过更新时，动画相关的写入就和这次更新对齐。普通 DOM 修改不需要 rAF，也会在后续更新渲染中反映出来。

rAF 回调同样经过回调清理和脚本清理：回调返回、栈变空时，在同一个渲染任务里排空微任务，然后回到更新渲染算法，继续运行下一个 rAF 回调，最后才做样式和布局。所以 rAF 回调里排入的 Promise reaction 会在本轮样式与布局之前执行，但不会多得一次输入处理或绘制机会。

rAF 的调用频率跟随渲染机会，不是固定的 60 Hz 计时器；页面隐藏或被节流时，回调可能推迟。回调收到的时间戳适合计算动画经过的时间。回调里的大量计算仍会拖慢本轮渲染；在里面读几何值还可能触发同步布局，把读写放进 rAF 并不保证只做合成。为什么读几何值会强制布局，见[DOM 改动后浏览器重做了什么，读几何值为什么会卡住脚本？](rendering-pipeline-and-forced-layout.md)。

> [!example] 实例：两次本机 trace（headless Chrome 157.0.8103.50，CDP）
> 测试页给点击监听器 A 加上微任务、两个动画帧回调和一个计时器。第一个动画帧回调 rAF A 再登记一项微任务。点击监听器 B 只记日志。
>
> - 用 CDP `Input.dispatchMouseEvent` 模拟鼠标输入：`click A → promise microtask → queueMicrotask → microtask queued by promise → click B → rAF A → microtask from rAF A → rAF B → timer task`。
> - 在同步脚本里调用 `button.click()`：`click A → click B → outer end → promise microtask → queueMicrotask → microtask queued by promise → timer task → rAF A → microtask from rAF A → rAF B`。
>
> 对照时先找 `click B`。一次是在点击 A 的微任务之后，另一次是在外层脚本结束前。两次运行里，rAF A 的微任务都在 rAF B 前。渲染与计时器的相对顺序是各次运行的调度结果。

## `requestIdleCallback`：只放可推迟的小块工作

例如报表已经可用，页面还想在后台预先整理搜索索引。用 `setTimeout` 分片可以在批次之间让出，但回调到期时仍可能赶上用户点击前的忙碌时段。空闲回调把“什么时候合适”交给浏览器，应用仍负责控制每块大小。索引可以晚点完成时才这样做。有明确业务时限的操作要自己保证进度。

`requestIdleCallback(callback, { timeout })` 让用户代理在它认为空闲时运行低优先级工作。浏览器窗口的事件循环只在没有可运行任务时才开始空闲期；空闲期何时开始、有多长都由用户代理决定，页面忙或隐藏时，回调可能很久都不运行。

- `deadline.timeRemaining()` 估计此时还剩多少毫秒。回调一旦开始，执行超过这个时长也会继续占用主线程，所以每次只做可控的一小块。
- 传了正数 `timeout` 后，一直等不到空闲期的回调可以改由超时任务执行。到期后还要等入队并被选中。回调通过 `deadline.didTimeout` 知道自己是因超时运行的。

```javascript
function runIdleSlice(deadline) {
  if (!workQueue.length) return;
  if (deadline.didTimeout || deadline.timeRemaining() > 0) {
    processNext(workQueue.shift()); // processNext 只处理一个有界项目
  }
  if (workQueue.length) requestIdleCallback(runIdleSlice, { timeout: 2000 });
}

requestIdleCallback(runIdleSlice, { timeout: 2000 });
```

`workQueue` 存的是待整理的索引项，`processNext` 每次只处理一项。有空闲时间或等到了超时任务，就做一项，队列还有内容时再安排下一批。每次登记的 2 秒只管该次回调的等待。使用前先检测能力，环境不支持时可以退回普通任务分片。

## 在 Node.js 里该查哪套调度规则

在 Node.js 中跑脚本时，计时器、I/O 和 `setImmediate()` 要看 libuv 的调度阶段，另有 `process.nextTick()` 队列。CommonJS 和 ES 模块顶层运行时，`nextTick` 与 Promise 微任务的相对顺序也可能不同。若要复现本章的 DOM 点击和渲染时机，测试应在浏览器窗口运行。服务端的调度见[Node.js 的事件循环怎样安排计时器、I/O 回调和微任务？](../../engineering-foundations/runtime/node-event-loop-and-microtasks.md)。

## 处理器返回之后，下一步是什么

浏览器选中点击任务后，才轮到应用写入 DOM。已入队的微任务在相应的检查点运行。画面还要等更新渲染任务把 April → May 画出来。下一章回到处理器正在运行的那一刻，接过 `oldest` 这个值，先看[怎样找到工具栏和报表行、把它们改成想要的状态](dom-queries-and-updates.md)。

Promise 本身怎样传递值和失败，见[Promise 和 async 函数怎样传递值和失败？](../javascript/promises-and-async-functions.md)。

> [!info]- 来源
> - **任务源、任务队列、任务选择与渲染机会（“task 与 task source”“渲染机会”）。** [WHATWG HTML §8.1.7 Event loops](https://html.spec.whatwg.org/multipage/webappapis.html#event-loops)，Living Standard，核对日期：2026-11-11；对照 §8.1.7.1 Definitions（任务源怎样映射到任务队列、不同来源可合并）、§8.1.7.2 Queuing tasks 与 [§8.1.7.3 Processing model](https://html.spec.whatwg.org/multipage/webappapis.html#event-loop-processing-model)（从所选队列取最早的可运行任务、任务结束后的微任务检查点、渲染机会在并行步骤中排入 rendering task source、跳过更新的条件）。用户交互优先的例子只是实现自由度示意。
> - **监听器调用、回调清理与空栈检查点（“两个入口”“报表点击中的检查点”“.click()”）。** [WHATWG DOM inner invoke](https://dom.spec.whatwg.org/#concept-event-listener-inner-invoke) 用 Web IDL [§3.11 call a user object's operation](https://webidl.spec.whatwg.org/#call-a-user-objects-operation) 调用事件监听器；rAF 回调走 [§3.12 invoke a callback function](https://webidl.spec.whatwg.org/#invoke-a-callback-function)。两条返回路径依次运行 `clean up after running a callback` 与 [WHATWG HTML §8.1.4.4 clean up after running script](https://html.spec.whatwg.org/multipage/webappapis.html#clean-up-after-running-script)，后者在执行上下文栈为空时调用 [§8.1.7.3 perform a microtask checkpoint](https://html.spec.whatwg.org/multipage/webappapis.html#perform-a-microtask-checkpoint)（含防重入标志）。Living Standard，核对日期：2026-11-11。
> - **Promise reaction 与微任务队列（“微任务按什么顺序运行”）。** [ECMAScript 2026 §27.2.1.8 TriggerPromiseReactions](https://tc39.es/ecma262/2026/#sec-triggerpromisereactions) 与 [§9.5.5 HostEnqueuePromiseJob](https://tc39.es/ecma262/2026/#sec-hostenqueuepromisejob)：按调用顺序运行 Promise job；[WHATWG HTML §8.1.6.6.4 HostEnqueuePromiseJob](https://html.spec.whatwg.org/multipage/webappapis.html#hostenqueuepromisejob) 接入宿主队列；[§8.8 Microtask queuing](https://html.spec.whatwg.org/multipage/timers-and-user-prompts.html#microtask-queuing)：`queueMicrotask()` 使用同一微任务队列。Living Standard，核对日期：2026-11-11。
> - **计时器语义（“计时器”）。** [WHATWG HTML §8.6 Timers，timer initialization steps](https://html.spec.whatwg.org/multipage/timers-and-user-prompts.html#timers)，Living Standard：超时表示最早可运行时间，嵌套层级大于 5 且超时小于 4 ms 时取 4 ms，用户代理可额外等待实现定义的时间；回调作为 timer task source 上的任务排入。核对日期：2026-11-12。
> - **rAF 与更新渲染（“requestAnimationFrame”）。** [WHATWG HTML §8.12 run the animation frame callbacks](https://html.spec.whatwg.org/multipage/imagebitmap-and-animations.html#run-the-animation-frame-callbacks) 与 [§8.1.7 update the rendering](https://html.spec.whatwg.org/multipage/webappapis.html#update-the-rendering)：动画帧回调在样式与布局更新之前运行。Living Standard，核对日期：2026-11-11。
> - **空闲回调（“requestIdleCallback”）。** [W3C requestIdleCallback() Working Draft，2025-05-21，§§2、4.1、4.3、5](https://www.w3.org/TR/requestidlecallback/)：用户代理决定的空闲期、deadline 与超时回调；[WHATWG HTML §8.1.7.3 Processing model](https://html.spec.whatwg.org/multipage/webappapis.html#event-loop-processing-model)：窗口事件循环在没有可运行任务时才启动空闲期。核对日期：2026-11-11。
> - **Node 的宿主调度。** [Node.js v26.13.0 Event Loop](https://nodejs.org/learn/asynchronous-work/event-loop-timers-and-nexttick) 的 libuv 阶段，[process.nextTick() 与 queueMicrotask()](https://nodejs.org/api/process.html#when-to-use-queuemicrotask-vs-processnexttick) 的 nextTick 队列和 CommonJS/ES 模块排序差异。
> - **本机 trace（实例 callout）。** headless Chrome 157.0.8103.50，经 CDP `Input.dispatchMouseEvent` 模拟一次鼠标输入，另一次在同步脚本中调用 `button.click()`，记录见 callout；控制台例子以同一语句块重放（只给 `console.log` 包了一层记录器）。改写时另在 Node.js v26.13.1 复跑控制台例子，顺序一致。
