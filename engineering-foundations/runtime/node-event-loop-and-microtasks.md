# Node.js 的事件循环怎样安排计时器、I/O 回调和微任务？

导出进程刚发出 `job-demo-731` 的读页请求，主线程就可以继续处理别的回调。假如此时数据返回，计时器也到期了，哪个回调会先运行？判断时先看当前代码何时交还控制权，再看待运行的工作进了哪个队列。本章用 Node.js v26.13.1 重放这些顺序。浏览器的调度和渲染规则见[浏览器事件循环](../../frontend/browser/event-loop-tasks-and-rendering.md)。

## 一条线程怎样同时照看许多 I/O？

主线程提交读取后，可以在底层等数据的这段时间处理其他工作。结果就绪后，主线程运行相应的回调。它一次只执行一个 JavaScript 调用栈，当前回调运行到返回，Node 才能调度计时器或另一条 I/O 回调。处理回调的事件循环由 libuv（Node 使用的跨平台 I/O 库）提供。

## 事件循环分哪几个阶段？

事件循环把不同来源的回调安排到不同阶段。追一页数据的回调，先认出处理 I/O 的 poll (轮询) 阶段，再看紧跟其后的 check (检查) 阶段，它运行用 `setImmediate` 登记的回调。计时器达到最低等待时长后，才有资格在 timers (计时器) 的检查中被选中。这三个位置足以分析本章的读页实验。

| 阶段 | 职责 |
| --- | --- |
| timers | 运行到期的 `setTimeout` / `setInterval` 回调 |
| pending callbacks (待处理回调) | 运行少数被推迟到下一轮的系统回调 |
| idle、prepare | libuv 内部阶段，不运行一般应用代码 |
| poll | 处理大多数 I/O 回调，暂时没有可运行的回调时可能等新事件 |
| check | 运行 `setImmediate` 排入的回调 |
| close callbacks (关闭回调) | 处理部分资源句柄的关闭事件 |

Node 将 `setTimeout(fn, 0)` 的门槛按 1 ms 处理。到点只是使回调可以被调度，当前调用栈仍会运行完。

> [!info]- 版本差异：到期计时器在哪里检查
> 旧 libuv 在 poll 前检查计时器，`UV_RUN_ONCE` 模式在这一轮末尾还可能再检查一次。自 libuv 1.45.0（Node.js v20.3.0 引入）起，循环中的检查移到 poll 之后。默认运行模式保留进入循环前的一次预检查，主模块顶层的实验会受这次检查影响。

## nextTick 和微任务在什么时候运行？

仅靠阶段还解释不了为什么在同一个 check 阶段的两个回调之间，也能执行新排入的代码。`process.nextTick()` 把回调放进 Node 的 nextTick 队列，Promise 的 `then` 处理函数和 `queueMicrotask()` 共用 JavaScript 的 microtask (微任务) 队列。Node 从它派发的普通 JavaScript 回调拿回控制权时，会先处理 nextTick，再处理微任务，即便下一个回调仍在原来的阶段。这就是本章说的调度检查点。普通函数返回给同一栈上的调用者时，仍是这一段 JavaScript 在运行。

同一个 check 阶段里排了两个 `setImmediate`：

~~~javascript
setImmediate(() => {
  console.log('immediate 1');
  process.nextTick(() => console.log('nextTick'));
  queueMicrotask(() => console.log('microtask'));
});
setImmediate(() => console.log('immediate 2'));
~~~

输出是 `immediate 1 → nextTick → microtask → immediate 2`：第一个回调返回后，Node 先清空两个队列，才运行第二个 immediate。

## setImmediate 和 0 ms 计时器谁先？

用 `fs.readFile` 读取脚本自身，离线模拟“一页数据就绪后的回调”。保存为 CommonJS (CJS) 的 `.cjs` 文件后用 Node 直接运行。脚本把同一对 `setImmediate` 和 0 ms `setTimeout` 分别放在文件顶层和 I/O 回调里，比较的是**同一组**里的先后顺序。

~~~javascript
// 保存为 io-demo.cjs；node io-demo.cjs
const fs = require('node:fs');
console.log('main module starts');
process.nextTick(() => console.log('nextTick (top level)'));
Promise.resolve().then(() => console.log('Promise reaction (top level)'));
setTimeout(() => console.log('timeout (top level)'), 0);
setImmediate(() => console.log('immediate (top level)'));

fs.readFile(__filename, error => {
  if (error) return console.log('read failed');
  console.log('I/O callback: page ready');
  process.nextTick(() => console.log('nextTick from I/O'));
  Promise.resolve().then(() => console.log('Promise from I/O'));
  queueMicrotask(() => console.log('queueMicrotask from I/O'));
  setTimeout(() => console.log('timer from I/O'), 0);
  setImmediate(() => console.log('immediate from I/O'));
});
~~~

![从 page ready 开始，跟踪同一个 I/O 回调登记的工作](resources/node-event-loop-io-phases.svg)

读图从 `I/O callback: page ready` 开始。回调在 poll 阶段运行，返回时先到检查点，所以接着输出 `nextTick from I/O`、`Promise from I/O`、`queueMicrotask from I/O`。这一轮还会经过 check，`immediate from I/O` 就能运行。`timer from I/O` 既要过 1 ms 的门槛，也要等计时器检查，所以排在这个 immediate 之后。

再看顶层的那一组。CJS 同步代码交还控制权后，先输出 `nextTick (top level)`，再输出 `Promise reaction (top level)`。顶层登记的 immediate 和 timeout 谁先，取决于进循环前的初次检查时是否已到 1 ms。若此时已到期，timeout 可以先运行，否则可能先到 check。需要依赖两者的固定先后时，只有同一个 I/O 回调里安排的这对具备上述顺序。

## 长同步回调对计时器做了什么？

回到导出进程，假如压缩留在主线程上，给导出设的计时器能不能及时执行？用一段 120 ms 的忙循环代替压缩。演示在**同一次同步回调**中先登记 100 ms 的计时器，紧接着开始计算，让我们只观察当前调用栈怎样挡住计时器。

~~~javascript
setImmediate(() => {
  const t0 = performance.now();
  const elapsed = () => Math.round(performance.now() - t0);
  setTimeout(() => console.log('100 ms timer ran at', elapsed(), 'ms'), 100);
  const end = performance.now() + 120;
  while (performance.now() < end) {}
  console.log('sync callback finished at', elapsed(), 'ms');
});
~~~

两行依次是 `sync callback finished` 和 `100 ms timer ran`。计时器至少还要多等完同步计算的最后约 20 ms。判断请求有没有超过 deadline (截止时间) 要看实际时间。如果还要停止数据库查询，让迟到的回调去调用驱动支持的取消机制。何时才可以释放资源，见[主线首章的取消规则](processes-threads-and-async-io.md#取消能证明什么？)。

## nextTick 与 Promise 微任务谁先？

前面的回调是在把控制权交回 Node 时才开始处理两条队列。如果一段代码本身就在微任务里运行，新的任务会排在哪里？先用直接运行的 CJS 主模块建立对照。

~~~javascript
// queues.cjs
const { nextTick } = require('node:process');
Promise.resolve().then(() => console.log('promise'));
queueMicrotask(() => console.log('microtask'));
nextTick(() => console.log('nextTick'));
~~~

输出 `nextTick → promise → microtask`：同步入口返回后的检查点先清空 nextTick，再清空微任务；Promise 与 `queueMicrotask` 在同一个先进先出的队列里，按登记顺序运行。

接下来单独运行这段 CJS 代码。等微任务 A 开始，它再排入 nextTick X、Promise B 和微任务 C。

~~~javascript
Promise.resolve().then(() => {
  console.log('microtask A');
  process.nextTick(() => console.log('nextTick X'));
  Promise.resolve().then(() => console.log('microtask B'));
  queueMicrotask(() => console.log('queueMicrotask C'));
});
~~~

输出 `microtask A → microtask B → queueMicrotask C → nextTick X`：当前微任务队列要先清空，Node 才回头处理新排入的 nextTick。

### 进阶：ESM 入口与 `require(esm)`

把 `queues.cjs` 的调度调用保留下来，只换成 ES module (ESM) 的入口。

~~~javascript
// queues.mjs
import { nextTick } from 'node:process';
Promise.resolve().then(() => console.log('promise'));
queueMicrotask(() => console.log('microtask'));
nextTick(() => console.log('nextTick'));
~~~

直接运行 `node queues.mjs` 输出 `promise → microtask → nextTick`。此时 ESM 入口模块的顶层代码正在微任务处理过程中求值。它和上面的 A 一样，要等微任务队列处理完才轮到 nextTick。下图上半部比较两种**直接运行**的入口，下半部用 A 画出已在微任务中时的入队顺序。

![直接运行 CJS、ESM 的队列对比，以及微任务 A 排入的工作](resources/node-event-loop-queue-contexts.svg)

旧 CJS 入口可以用动态 `import()` 加载 ESM，但调用者要等 Promise 才能取得导出。若现有调用链必须当场拿到导出，而整个模块依赖图也能同步求值，可以用 `require(esm)`，保留同步调用形式。依赖图中有顶层 `await` 时，继续用动态导入。在 CJS 主模块里同步加载同一个文件：

~~~javascript
// require-esm-context.cjs，与 queues.mjs 放在同一目录
require('./queues.mjs');
console.log('CJS require returned');
~~~

输出 `CJS require returned → nextTick → promise → microtask`。同一个 `queues.mjs` 这次在 CJS 的同步调用栈里求值，外层栈退出后才到 Node 的检查点。判断依据是它从哪里进入执行。

## 还该用 process.nextTick 吗？

如果工厂函数在返回 `EventEmitter` (事件发射器) 前就同步发送 `ready`，调用者拿到对象后才注册的监听器会错过它。旧库常用 `process.nextTick()` 把发送推到当前栈退出之后，同样可以延后交付同步发现的参数错误。

~~~javascript
const { EventEmitter } = require('node:events');

function createEmitter() {
  const emitter = new EventEmitter();
  process.nextTick(() => emitter.emit('ready'));
  return emitter;
}

createEmitter().on('ready', () => console.log('ready'));
~~~

Node.js v22.7.0（20.x 分支的 v20.18.0）将 `process.nextTick()` 标为 Legacy (历史遗留)，通常推荐标准的 `queueMicrotask()`。旧库如果依赖 nextTick 的顺序或额外参数，换用共享的微任务队列前要核对调用契约。

要给 I/O 留执行机会，则要让出到事件循环。递归排入 nextTick 或微任务，会让检查点一直有工作可做。计算能拆短时，可以在一个片段结束后用 `setImmediate()` 安排后续片段，让事件循环先有机会处理 I/O。

## 下一步：哪些工作不在这条线程上

现在能沿着一次读页找到 JavaScript 回调的运行位置。即使文件写入和 gzip 的完成回调都回到同一条线程，它们等待与计算时占用的资源仍可能不同。[下一章](node-threads-processes-and-workers.md)会跟着这份报表，把回调归属和底层执行位置对上。

> [!info]- 来源
> - 阶段职责、poll 对 I/O 与计时器的调度、CLI 主模块与 I/O 回调中 timer/immediate 的顺序、nextTick 检查点：[Node.js Learn, The Node.js Event Loop](https://nodejs.org/learn/asynchronous-work/event-loop-timers-and-nexttick)，2026-11-12 核对。
> - libuv 1.45.0 改变计时器检查位置：[libuv PR #3927, change execution order of timers](https://github.com/libuv/libuv/pull/3927)；引入的 Node 版本见 [Node.js v20.3.0 release notes](https://nodejs.org/en/blog/release/v20.3.0)。
> - libuv 循环阶段，网络 I/O 回调在循环线程上运行：[libuv Design overview, The I/O loop](https://docs.libuv.org/en/v1.x/design.html#the-i-o-loop)，2026-11-12 核对。
> - `setTimeout` 小于 1 的 delay 按 1 处理，计时器不保证准点：[Node.js v26.13.0, Timers, `setTimeout()`](https://nodejs.org/download/release/v26.13.0/docs/api/timers.html#settimeoutcallback-delay-args)，2026-11-12 核对。
> - `process.nextTick()` 的 Legacy 状态、额外参数与递归饿死 I/O；CJS 与 ESM 的队列顺序：[Node.js v26.13.0, Process, `process.nextTick()`](https://nodejs.org/download/release/v26.13.0/docs/api/process.html#processnexttickcallback-args)、[When to use queueMicrotask vs process.nextTick](https://nodejs.org/download/release/v26.13.0/docs/api/process.html#when-to-use-queuemicrotask-vs-processnexttick)，2026-11-12 核对。
> - 同步 `require()` 加载 ESM 的条件（无顶层 `await`）：[Node.js v26.13.0, Modules, Loading ECMAScript modules using require()](https://nodejs.org/download/release/v26.13.0/docs/api/modules.html#loading-ecmascript-modules-using-require)，2026-11-12 核对。
> - `EventEmitter.emit()` 同步调用已注册的监听器：[Node.js v26.13.1, Events, Asynchronous vs. synchronous](https://nodejs.org/download/release/v26.13.1/docs/api/events.html#asynchronous-vs-synchronous)，2026-12-03 核对。
> - 本章代码于 Node.js v26.13.1 重放，核对 CJS、ESM、同步 `require()`、I/O 回调和长同步回调的局部顺序。
