# 函数里的变量和 this 从哪来？

回到报表页的两个回调。给排序按钮注册日志后，`attachLogger(elementId, label)` 已经返回，点击时回调却还读得到 `label`。格式化 May 行的 `service.onReport(row)` 也能记住计数，但取出函数单独调用时会抛 `TypeError`。先找两个函数里的名字来自哪里，再看调用时谁提供 `this`。

答案分两半。函数体里的变量按函数**定义**处的环境查找，closure (闭包)让这些绑定在外层调用返回后仍可访问；普通函数的 `this` 由每次**调用**的形式提供，闭包不保留它。本章先讲变量，再讲 `this`。

除注明沿用前一段定义的例子外，代码块可以独立运行。涉及页面的代码在浏览器里运行。含非严格函数的示例要作为 classic script (经典脚本)运行，模块代码总是严格模式。

## 名称沿函数定义处的环境链查找

读取一个标识符时，JavaScript 先在当前 lexical environment (词法环境)里找对应的 binding (绑定，即名称与值的关联)；找不到才去外层环境，逐层向外。“外层”指函数**定义**时所在的环境，不是调用它的地方。

下面有三个同名的 `label`，分别在顶层、定义 `inner` 的函数和稍后调用它的函数里。要找 `inner` 最终读到哪个，先区分它从哪里被取出、又在哪里被调用。

~~~javascript
const label = "global";

function outer() {
  const read = inner;
  const label = "outer";
  function inner() {
    const detail = "inner";
    return [label, detail];
  }
  return read;
}

function callFromElsewhere() {
  const label = "caller";
  const read = outer();
  return read();
}

callFromElsewhere(); // ["outer", "inner"]
~~~

调用 `outer()` 时，函数声明 `inner` 在函数体开始前就建立绑定，因此 `const read = inner` 能取到它。创建的函数对象记下本次 `outer` 调用的环境，规范用内部槽 `[[Environment]]` 表示这条引用。执行完 `label = "outer"` 后，`outer` 返回函数，这份环境仍能通过函数找到。稍后执行 `read()` 时才建立 `inner` 的本次调用环境，图里第一步从这里开始。

~~~mermaid
flowchart TB
  Q["inner 读取 label"] -->|先查当前环境| I["inner 的环境<br/>有 detail；没有 label"]
  I -->|沿定义时的外层环境| O["outer 本次调用的环境<br/>label = outer；命中并停止"]
~~~

`callFromElsewhere` 虽然在调用栈上，也有同名的 `label`，但其环境不在图中的查找链上。这次调用若要传入自己的 `label`，可以把它作为参数交给 `inner`。

图里的环境节点是规范描述名称查找用的抽象，引擎不必按这个形状分配对象。规范还用 execution context (执行上下文)描述正在执行的代码及其状态，用 environment record (环境记录)保存绑定。调用栈回答“哪些调用还没返回”，词法链回答“名称按什么顺序解析”：上例调用 `inner` 时，调用栈里有 `callFromElsewhere`，词法链里没有。

## 声明方式决定绑定建在哪里、何时可读

前一节读到的是已经初始化的 `label`。若块里和块外都声明了 `count`，在块内声明行之前读取它，会先命中哪一个绑定？先区分什么时候创建绑定，什么时候才能读出它的值。

| 声明 | 绑定范围 | 初始化时机 | 重复声明与重新赋值 |
| --- | --- | --- | --- |
| `var` | 所在函数；在脚本或模块顶层时属于各自的顶层 | 进入作用域时已可读，通常初始为 `undefined`；`= 值` 要执行到这一行才运行 | 兼容的 `var` 可重复声明；可重新赋值 |
| `let` | 所在代码块，或脚本、模块顶层 | 进入作用域时建立未初始化的绑定，执行到声明才初始化；中间这段是 temporal dead zone (暂时性死区，TDZ) | 同一作用域不能重复声明；可重新赋值 |
| `const` | 同 `let` | 同 `let`；必须写初始化式（`for...in` / `for...of` 头部除外） | 同一作用域不能重复声明；不能重新赋值 |

~~~javascript
function readBeforeAssignment() {
  const before = status; // undefined
  if (true) {
    var status = "ready";
  }
  return [before, status];
}

let count = 0;
let tdzError;
{
  try {
    count;
  } catch (error) {
    tdzError = error.name;
  }
  let count = 1;
}

const options = { theme: "light" };
options.theme = "dark";
let reassignmentError;
try {
  options = {};
} catch (error) {
  reassignmentError = error.name;
}

[readBeforeAssignment(), tdzError, count, options.theme, reassignmentError];
// [[undefined, "ready"], "ReferenceError", 0, "dark", "TypeError"]
~~~

逐项看结果：

- `if` 块不为 `var` 新建绑定，函数开头读到的就是已初始化为 `undefined` 的同一个 `status`。
- 块里的 `let count` 从块开头起就遮蔽了外层 `count`。查找遇到这个尚未初始化的内层绑定就抛 `ReferenceError`，不会跳过它去读外层的 `0`；离开块后外层 `count` 仍是 `0`。
- `const` 只禁止给名称重新赋值，不冻结它指向的对象，所以 `options.theme` 能改成 `"dark"`。

兼容的 `var` 不能与同一作用域里冲突的 `let` / `const` 混用。新代码在绑定不需要重新赋值时用 `const`，需要时用 `let`；只有维护依赖函数作用域的旧代码才需要 `var`。

## 各宿主的“顶层”不同

词法查找可以一路走到脚本或模块的顶层，但“顶层名称”与“全局对象的属性”是两回事。下面以顶层声明和 top-level `this` (顶层 `this`)为例。跨宿主取当前 realm (执行域)的全局入口时可用 `globalThis`，访问页面独有的 DOM 则仍要在窗口环境运行。

| 运行方式 | 顶层声明 | 顶层 `this` | 全局对象入口 |
| --- | --- | --- | --- |
| 浏览器 classic script（`<script>` 不写 `type="module"`） | `var` 通常成为 `window` 的属性；`let` / `const` 是 global lexical binding (全局词法绑定)，不是 `window` 属性 | `window` | `window`、`globalThis` |
| 浏览器 module script（`type="module"`） | `var`、`let`、`const` 都是模块局部绑定 | `undefined` | `globalThis`；窗口页面另有 `window` |
| Node.js CommonJS（CJS） | 都是模块包装函数内的局部绑定 | 包装函数收到的初始 `exports` 对象 | `globalThis` |
| Node.js ECMAScript module（ESM） | 都是模块局部绑定 | `undefined` | `globalThis` |

浏览器窗口中的 `globalThis` 和 `window` 都给出 `WindowProxy` 这个全局入口。Web Worker 有自己的全局环境，用 `self` 或 `globalThis` 访问。

~~~html
<script>
  var scriptValue = "global object property";
  let scriptBinding = "global lexical binding";

  const browserScriptResults = [
    window.scriptValue,
    window.scriptBinding,
    scriptBinding,
    this === globalThis,
  ];
  // ["global object property", undefined, "global lexical binding", true]
</script>
~~~

模块怎样被找到、链接和执行，以及 CJS 包装函数的细节，见[import 写下后，谁负责找到、链接和执行文件？](./modules-and-host-boundaries.md)。

## 闭包保留的是绑定，不是快照

报表服务的处理器能在每次调用后增加 `calls`，下一次再接着数。外层工厂早已返回，处理器依然沿定义处的环境找到同一份绑定，并能更新它。先去掉报表格式化，只看这份计数怎样保存。

每次调用 `makeCounter(start)` 都建立一份独立的 `value`。`value++` 先读旧值，把加一后的值写回原绑定，再以旧值作表达式结果。所以第一次调用把 `value` 从 `10` 写成 `11` 并返回 `10`；第二次从 `11` 开始。

~~~javascript
function makeCounter(start) {
  let value = start;
  return () => value++;
}

const countFromTen = makeCounter(10);
const countFromMinusTwo = makeCounter(-2);
[[countFromTen(), countFromTen(), countFromTen()],
  [countFromMinusTwo(), countFromMinusTwo(), countFromMinusTwo()]];
// [[10, 11, 12], [-2, -1, 0]]
~~~

同一次调用也可以返回多个共享状态的函数。`increment`、`decrement`、`reset` 都访问同一份 `current`；`reset` 把它改回初值，不会新建计数器。

~~~javascript
function createCounter(init) {
  let current = init;
  return {
    increment() { return ++current; },
    decrement() { return --current; },
    reset() { return current = init; },
  };
}

const counter = createCounter(5);
[counter.increment(), counter.reset(), counter.decrement()]; // [6, 5, 4]
~~~

## 循环里的回调各读哪份绑定

闭包保留绑定，所以在循环里保存回调、稍后再调用时，关键是这些回调读同一份绑定还是每轮各一份。

循环体当场用索引时，一份反复赋值的 `var` 绑定就够了。但如果登记三个回调，等循环结束才调用，它们都会读到最终的 3。兼容旧环境时，可以每轮调用一个函数，用它的形参保存当时的索引。带 `let` 的 `for` 循环直接为每轮提供新绑定，回调仍按原来的作用域规则读取。

~~~javascript
const fromVar = [];
for (var i = 0; i < 3; i++) fromVar.push(() => i);

const fromLet = [];
for (let j = 0; j < 3; j++) fromLet.push(() => j);

[fromVar.map(fn => fn()), fromLet.map(fn => fn())];
// [[3, 3, 3], [0, 1, 2]]
~~~

下图画出两种循环里各有几份绑定、每个回调指向哪一份。`let` 循环的关键在相邻两轮之间：下一轮的新绑定先复制上一轮的当前值，`j++` 才在新绑定上执行，所以旧回调记住的那份绑定不会再被改写。

![var 循环共用一份绑定，let 循环每轮复制出新绑定](./resources/loop-bindings-var-vs-let.svg)

没有 `let` 的旧代码常用 Immediately Invoked Function Expression (IIFE，立即调用函数表达式)：每轮调用一次函数，借形参为每轮新建一份绑定。

~~~javascript
const callbacks = [];
for (var index = 0; index < 3; index++) {
  (function (capturedIndex) {
    callbacks.push(() => capturedIndex);
  })(index);
}
callbacks.map(fn => fn()); // [0, 1, 2]
~~~

## 工厂函数和延后执行的回调

一次相加直接传两个数即可。后续调用只知道第二个参数，或者需要把固定加 5 的操作交给只传一个参数的回调接口时，可以用工厂函数把已知参数留在闭包里。`add(5)` 返回后，返回的函数仍能读 `x`。这里的 `x` 之后没有被赋值，所以每次都读到 5。

~~~javascript
function add(x) {
  return function (y) {
    return x + y;
  };
}

const addFive = add(5);
addFive(3); // 8
~~~

同一机制回答了开头的问题。`attachLogger` 注册监听器后就返回了；之后点击时，箭头回调读的是那次 `attachLogger` 调用的 `label` 参数绑定。下例在页面 `<body>` 存在后运行，用 `dispatchEvent` 模拟点击：它同步派发事件，监听器在 `dispatchEvent` 返回前运行。

~~~javascript
function attachLogger(elementId, label) {
  document.getElementById(elementId).addEventListener("click", () => {
    console.log("Clicked: " + label);
  });
}

const sortButton = document.createElement("button");
sortButton.id = "sort-toggle";
document.body.append(sortButton);
attachLogger("sort-toggle", "sort");
sortButton.dispatchEvent(new MouseEvent("click"));
// 控制台输出："Clicked: sort"
~~~

点击只调用一次回调。再看报表更新提示条：如果脚本负责逐帧移动，每一帧都要读同一个起点、终点和开始时间。`requestAnimationFrame` 让浏览器在渲染更新中调用 `update`，而 `update` 保留的是这次 `animate` 调用的五个绑定。只需要从一个位置过渡到另一个时，可以交给 [CSS 过渡](../html-css/transitions-and-animations.md#先按状态模型选机制)。这里保留脚本写法，专门观察同一份绑定怎样被多次读取，`duration` 传入正毫秒数。

~~~javascript
function animate(element, from, to, duration) {
  const start = performance.now();

  function update() {
    const elapsed = performance.now() - start;
    const progress = Math.min(elapsed / duration, 1);
    element.style.left = from + (to - from) * progress + "px";
    if (progress < 1) requestAnimationFrame(update);
  }

  requestAnimationFrame(update);
}

const banner = document.createElement("div");
banner.textContent = "报表已更新";
banner.style.position = "relative"; // 静态定位元素上 left 不起作用
document.body.append(banner);
animate(banner, 0, 100, 1000);
~~~

若某次回调离 `start` 恰好经过 `250 ms`，它会用同一份 `duration = 1000` 算出进度 `0.25`，将 `left` 设为 `25px`。进度达到 `1` 时左偏移停在 `100px`，这一帧之后不再请求下一帧。`position: relative` 让元素偏移之后仍占据正常流中的原位置。回调的调度见[事件循环中的渲染更新](../browser/event-loop-tasks-and-rendering.md)。

闭包保留绑定，会不会造成内存泄漏？语言只保证返回的函数仍能读到它用到的绑定；引擎通常只保留闭包实际可能用到的部分。数据能否回收取决于可达性：长期挂着的监听器让它的闭包和闭包引用的数据一直可达，所以控件销毁时要移除监听器。循环引用本身不等于泄漏。可达性与保留路径见[对象什么时候能被回收，弱引用能帮什么、不能帮什么？](./memory-reachability-and-weak-references.md)。

## 普通函数的 this 由调用形式提供

现在看开头的第二个问题。报表服务仍由 `makeReportHandler` 产生处理器，`tag` 和 `calls` 仍由闭包保存。这个例子把 `format` 简化成对象自身的方法，只变动 `onReport` 的调用写法，观察同一函数每次收到哪个接收者。

~~~javascript
function makeReportHandler(tag) {
  let calls = 0;
  return function onReport(row) {
    "use strict";
    calls += 1;
    return this.format(row, tag, calls);
  };
}

const service = {
  prefix: "Sales",
  format(row, tag, sequence) {
    return `${this.prefix}/${tag}: ${row.label} #${sequence}`;
  },
  onReport: makeReportHandler("daily"),
};

const mayRow = { label: "May report" };
const firstReport = service.onReport(mayRow);
const detached = service.onReport;
let detachedError;
try {
  detached(mayRow);
} catch (error) {
  detachedError = error.name;
}
const thirdReport = service.onReport(mayRow);
[firstReport, detachedError, thirdReport];
// ["Sales/daily: May report #1", "TypeError", "Sales/daily: May report #3"]
~~~

`service.onReport(...)` 是方法调用：属性访问 `service.onReport` 的基底 `service` 成为这次调用的 `this`；函数体里的 `this.format(...)` 又是方法调用，所以 `format` 里的 `this` 也是 `service`。存进变量 `detached` 再调用时，调用表达式里没有基底，严格函数的 `this` 是 `undefined`，读 `this.format` 抛 `TypeError`。失败发生在 `calls += 1` 之后，所以第三次调用返回 `#3`：`tag`、`calls` 来自定义处的环境，`this` 每次由调用形式重新提供。

普通函数的 `this` 分两步确定：

1. **调用表达式给出初值**，即 receiver (接收者)。`obj.m()` 或 `obj[key]()` 把属性访问的基底作为接收者，基底也可以是原始值，如 `"May".toString()`；变量裸调 `fn()` 给出 `undefined`。唯一的例外是非严格代码的 `with` 块，它可以为裸调提供对象接收者。
2. **被调函数的模式决定怎样用这个初值**，下一节展开。

## 严格模式改变 this 的第二步

旧的非严格代码允许给未声明的名字赋值，拼错名字也可能悄悄留下一个新全局属性。strict mode (严格模式)让这种问题在赋值处抛错，也改变普通函数使用 `this` 初值的方式。ES 模块和 class 自动严格。经典脚本可在开头写 `"use strict"`，也可以只给某个函数启用。迁移时要核对旧回调是否依赖裸调时的全局接收者。

strict function (严格函数)原样使用初值。sloppy function (非严格函数)把 `null` 或 `undefined` 换成函数所属 Realm 的全局 `this`，并把数字、字符串、布尔值、BigInt、Symbol 接收者装箱成对象：

| 被调函数模式 | 裸调 `fn()` | `fn.call(null)` | `fn.call(7)` |
| --- | --- | --- | --- |
| 严格函数 | `undefined` | `null` | 原始数字 `7` |
| 非严格函数 | 所属 Realm 的全局 `this` | 所属 Realm 的全局 `this` | `Number` 包装对象 |

起作用的是**被调函数**的模式，不是调用处的：

~~~javascript
function sloppyTarget() {
  return this;
}

function strictCaller() {
  "use strict";
  return sloppyTarget();
}
strictCaller() === globalThis; // true：被调函数仍按非严格规则替换 undefined

function writeUndeclaredName() {
  "use strict";
  undeclaredName = 1;
}
try {
  writeUndeclaredName();
} catch (error) {
  error.name; // "ReferenceError"：不会悄悄创建全局变量
}
~~~

严格代码还会在给不可写属性赋值时抛 `TypeError`，并禁止 `with`、旧式八进制字面量和重复形参。严格模式不是安全沙箱，也不会让 `eval` 变安全。

## call、apply 与 bind 显式指定接收者

直接写 `service.onReport(row)` 就能保住接收者。已有取出来的 `detached` 时，可用 `detached.call(service, row)` 把接收者补回来，或者用 `detached.bind(service)` 生成一个供别处稍后调用的函数。`call`、`apply` 和 `bind` 的第一个参数都是 `thisArg`，由目标按上一节的模式规则处理；区别在实参怎样传、目标函数什么时候运行。

| 方法 | 目标何时执行 | 实参来源 |
| --- | --- | --- |
| `call` | 立即 | 后续分开的参数 |
| `apply` | 立即 | 省略或传 `null` / `undefined` 时为空列表；否则必须是对象，按它的 `length` 和数字索引读取，不遍历迭代器 |
| `bind` | 调用返回的新函数时 | 保存的前置参数，加上调用时的参数 |

目标若是箭头函数或 bound function (绑定函数)，会忽略传入的 `thisArg`。

~~~javascript
function describe(prefix, row, punctuation) {
  "use strict";
  const message = this.prefix + ": " + prefix + " " + row.label;
  return message + (punctuation === undefined ? "" : punctuation);
}

const salesContext = { prefix: "Sales" };
const mayRow = { label: "May report" };
const boundDescribe = describe.bind(salesContext, "Ready");
const reboundDescribe = boundDescribe.bind({ prefix: "Ignored" }, mayRow, "!");

[
  describe.call(salesContext, "Ready", mayRow),
  describe.apply(salesContext, ["Ready", mayRow]),
  describe.apply(salesContext, { 0: "Ready", 1: mayRow, length: 2 }),
  boundDescribe(mayRow),
  reboundDescribe(),
];
// 前四项都是 "Sales: Ready May report"，最后一项是 "Sales: Ready May report!"
~~~

把 `apply` 的目标换成只数参数的 `countArgs`，就能直接看到不同形式的实参列表各交出了几项。下面接着用上面的 `salesContext`。

~~~javascript
function countArgs() {
  return arguments.length;
}
let primitiveListError;
try {
  countArgs.apply(salesContext, "May");
} catch (error) {
  primitiveListError = error.name;
}
[
  countArgs.apply(salesContext),
  countArgs.apply(salesContext, null),
  countArgs.apply(salesContext, { 0: "one", length: 1 }),
  countArgs.apply(salesContext, new Set(["one"])),
  primitiveListError,
];
// [0, 0, 1, 0, "TypeError"]
~~~

- 对绑定函数再 `bind`，不替换最初保存的接收者，但新的前置参数追加在原有前置参数之后，所以 `reboundDescribe()` 仍用 `Sales`，并多了 `"!"`。
- `Set` 实例没有 `length`，`apply` 又不读迭代器，于是得到空实参列表；原始字符串不是对象，作实参列表会抛 `TypeError`。
- 用 `new` 调用可构造的绑定函数时，已保存的接收者被忽略，前置参数保留，见[new 一个对象时发生了什么？](./construction-and-new.md#绑定函数构造时丢弃保存的%20this)。自己写包装函数模拟 `bind` 得不到这种构造行为，也得不到相同的 `name`、`length`。

## 箭头函数读外层的 this

回调应从调用对象取状态时，用普通方法。若回调要用的其实是外层函数这次收到的 `this`，普通函数得先在外层存一份，移交回调时也能显式用 `bind`。arrow function (箭头函数)可以直接读外层的 lexical `this`（词法 `this`）。它也没有自己的 `arguments`、`super` 和 `new.target`。`call`、`apply`、`bind` 仍能传参或预填参数，但换不掉这个 `this`。箭头函数不能用 `new` 构造，也没有自有的 `prototype` 属性。

~~~javascript
function makePanel(title) {
  return {
    title,
    read() { return this.title; },
    readArrow: label => this.title + ":" + label,
  };
}

const panel = makePanel.call({ title: "Outer" }, "May");
const arrowReader = panel.readArrow;
let arrowConstructError;
try {
  new arrowReader();
} catch (error) {
  arrowConstructError = error.name;
}
[
  panel.read(),
  panel.readArrow("direct"),
  panel.readArrow.call({ title: "Call" }, "call"),
  panel.readArrow.apply({ title: "Apply" }, ["apply"]),
  panel.readArrow.bind({ title: "Bind" }, "bind")(),
  Object.hasOwn(arrowReader, "prototype"),
  arrowConstructError,
];
// ["May", "Outer:direct", "Outer:call", "Outer:apply", "Outer:bind", false, "TypeError"]
~~~

`makePanel` 这次调用经 `call` 收到 `{ title: "Outer" }` 作 `this`。`readArrow` 调用时访问的就是这次调用的 `this`，所以总是 `"Outer"`，后面三种显式指定都无效，但实参照常传入。`panel.read()` 是普通方法，才以 `panel` 为接收者。需要对象作接收者时用普通方法；需要沿用外层 `this` 时才用箭头函数。

宿主 API 调用回调时也会提供接收者。普通函数作 DOM 事件监听器时，`this` 是注册监听器的那个对象（`event.currentTarget`），箭头函数则仍是外层 `this`，详见[一次点击怎样传播到处理器，处理器该怎样注册和清理？](../browser/dom-events.md)。

> [!example]- 借方法调用说明 call 与 apply 如何传入接收者
>
> 既然方法调用以基底为 `this`，就能借它模拟 `call`：把函数放到接收者的一个临时 Symbol 键上，以 `receiver[key](...)` 调用，再删掉这个键。唯一的 Symbol 避免与已有字符串键冲突；`finally` 保证目标抛错时也尝试删除。
>
> ~~~javascript
> function callWithObjectReceiver(fn, receiver, ...args) {
>   if (receiver === null ||
>       (typeof receiver !== "object" && typeof receiver !== "function")) {
>     throw new TypeError("This exercise requires an object receiver");
>   }
>   const key = Symbol("temporary call");
>   Object.defineProperty(receiver, key, { value: fn, configurable: true });
>   try {
>     return receiver[key](...args);
>   } finally {
>     delete receiver[key];
>   }
> }
>
> function applyWithObjectReceiver(fn, receiver, args) {
>   const list = args === null || args === undefined
>     ? []
>     : Array.prototype.slice.call(args); // 复制类数组实参
>   return callWithObjectReceiver(fn, receiver, ...list);
> }
>
> const receiver = { base: 10 };
> function addToBase(a, b) { "use strict"; return this.base + a + b; }
> function countArgs() { return arguments.length; }
> function failAfterReceivingThis() {
>   "use strict";
>   if (this !== receiver) throw new TypeError("receiver was lost");
>   throw new Error("target failed");
> }
> let failureName;
> try {
>   callWithObjectReceiver(failAfterReceivingThis, receiver);
> } catch (error) {
>   failureName = error.name;
> }
> [
>   callWithObjectReceiver(addToBase, receiver, 1, 2),
>   applyWithObjectReceiver(countArgs, receiver, null),
>   applyWithObjectReceiver(addToBase, receiver, [3, 4]),
>   failureName,
>   Object.getOwnPropertySymbols(receiver).length,
> ];
> // [13, 0, 17, "Error", 0]
> ~~~
>
> 这个练习只覆盖有限契约：
>
> - 只接受对象或函数接收者。原生 `call` / `apply` 把任何值交给目标，再由目标按自身模式决定是否转换。
> - 箭头函数和绑定函数会忽略这个方法接收者。
> - 不可扩展对象、Proxy 和宿主对象可能让定义、读取或删除属性失败或产生额外行为。目标若把临时键改成不可配置，非严格模式下删除返回 `false`，键会留下；严格模式下删除抛 `TypeError`，并可能覆盖目标原先抛出的异常。
> - 不完全复现原生 `apply` 对非对象实参列表的检查。
>
> 练习常写成 `Function.prototype.myCall`；那会修改共享内置对象，应用代码应直接用内置方法。

## 包装函数要同时保住这两个来源

现在给 `service.onReport` 加一层计时。调用方仍传 May 行，包装器要把调用时的 `this` 和实参交给原函数，闭包可以保存这层附加策略需要的状态。下一章从[包装函数怎样保住原调用](./wrapping-functions.md)开始。

> [!info]- 来源
> - 名称查找沿词法环境链（“名称沿函数定义处的环境链查找”）：[ECMAScript 2026 Execution Contexts](https://tc39.es/ecma262/2026/multipage/executable-code-and-execution-contexts.html#sec-execution-contexts)、[Environment Records](https://tc39.es/ecma262/2026/multipage/executable-code-and-execution-contexts.html#sec-environment-records)、[GetIdentifierReference](https://tc39.es/ecma262/2026/multipage/executable-code-and-execution-contexts.html#sec-getidentifierreference)、[NewFunctionEnvironment](https://tc39.es/ecma262/2026/multipage/executable-code-and-execution-contexts.html#sec-newfunctionenvironment)；函数对象的 `[[Environment]]`：[ECMAScript Function Objects](https://tc39.es/ecma262/2026/multipage/ordinary-and-exotic-objects-behaviours.html#sec-ecmascript-function-objects)（§10.2）。
> - `var` / `let` / `const` 的绑定建立、初始化与声明限制（“声明方式决定绑定建在哪里、何时可读”）：[ECMAScript 2026 FunctionDeclarationInstantiation](https://tc39.es/ecma262/2026/multipage/ordinary-and-exotic-objects-behaviours.html#sec-functiondeclarationinstantiation)、[Source Text Module Record InitializeEnvironment](https://tc39.es/ecma262/2026/multipage/ecmascript-language-scripts-and-modules.html#sec-source-text-module-record-initialize-environment)、[Let and Const Declarations](https://tc39.es/ecma262/2026/multipage/ecmascript-language-statements-and-declarations.html#sec-let-and-const-declarations)、[Variable Statement](https://tc39.es/ecma262/2026/multipage/ecmascript-language-statements-and-declarations.html#sec-variable-statement)。
> - 各宿主的顶层与全局（“各宿主的‘顶层’不同”）：[WHATWG HTML The `script` element](https://html.spec.whatwg.org/multipage/scripting.html#the-script-element)、[Workers: The global scope](https://html.spec.whatwg.org/multipage/workers.html#the-global-scope)（Living Standard，核对日期 2026-11-12）；Node.js [CommonJS module wrapper](https://nodejs.org/api/modules.html#the-module-wrapper) 与 [ECMAScript modules](https://nodejs.org/api/esm.html)（官方文档 26.13.1，实际回放 Node.js 26.13.0）。
> - 跨宿主的全局入口见 [ECMAScript 2026 `globalThis`](https://tc39.es/ecma262/2026/multipage/global-object.html#sec-globalthis)；浏览器窗口的代理对象见 [HTML Standard：Window 对象](https://html.spec.whatwg.org/multipage/nav-history-apis.html#the-window-object)。
> - `for (let ...)` 每轮复制绑定再更新（“循环里的回调各读哪份绑定”）：[ECMAScript 2026 ForBodyEvaluation](https://tc39.es/ecma262/2026/multipage/ecmascript-language-statements-and-declarations.html#sec-forbodyevaluation)、[CreatePerIterationEnvironment](https://tc39.es/ecma262/2026/multipage/ecmascript-language-statements-and-declarations.html#sec-createperiterationenvironment)。
> - 延后回调示例的宿主 API（“工厂函数和延后执行的回调”）：[Document.body](https://html.spec.whatwg.org/multipage/dom.html#dom-document-body)、[WHATWG DOM `dispatchEvent`](https://dom.spec.whatwg.org/#dom-eventtarget-dispatchevent)、[`addEventListener`](https://dom.spec.whatwg.org/#dom-eventtarget-addeventlistener)、[WHATWG HTML `requestAnimationFrame`](https://html.spec.whatwg.org/multipage/imagebitmap-and-animations.html#dom-animationframeprovider-requestanimationframe)（Living Standard，核对日期 2026-11-12）；[W3C High Resolution Time `performance.now()`](https://www.w3.org/TR/hr-time-3/#dom-performance-now)（Level 3）；[CSS Positioned Layout Level 3 `position: relative`](https://drafts.csswg.org/css-position-3/#valdef-position-relative)（Editor’s Draft，2026-05-14）。
> - 调用形式提供接收者、严格与非严格函数的 `this` 转换（“普通函数的 this 由调用形式提供”“严格模式改变 this 的第二步”）：[ECMAScript 2026 Function Calls](https://tc39.es/ecma262/2026/multipage/ecmascript-language-expressions.html#sec-function-calls)、[EvaluateCall](https://tc39.es/ecma262/2026/multipage/ecmascript-language-expressions.html#sec-evaluatecall)、[OrdinaryCallBindThis](https://tc39.es/ecma262/2026/multipage/ordinary-and-exotic-objects-behaviours.html#sec-ordinarycallbindthis)（§10.2.1.2）、[Strict Mode Code](https://tc39.es/ecma262/2026/multipage/ecmascript-language-source-code.html#sec-strict-mode-code)。
> - 显式接收者与绑定函数（“call、apply 与 bind 显式指定接收者”）：[ECMAScript 2026 Function.prototype.call](https://tc39.es/ecma262/2026/multipage/fundamental-objects.html#sec-function.prototype.call)、[Function.prototype.apply](https://tc39.es/ecma262/2026/multipage/fundamental-objects.html#sec-function.prototype.apply)、[Function.prototype.bind](https://tc39.es/ecma262/2026/multipage/fundamental-objects.html#sec-function.prototype.bind)。
> - 箭头函数没有自己的 `this` 等绑定（“箭头函数读外层的 this”）：[ECMAScript 2026 Arrow Function Definitions](https://tc39.es/ecma262/2026/multipage/ecmascript-language-functions-and-classes.html#sec-arrow-function-definitions)；普通函数监听器以 `currentTarget` 为 `this`：[WHATWG DOM Event Listener Invocation](https://dom.spec.whatwg.org/#concept-event-listener-invoke)。
