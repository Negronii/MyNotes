# 迭代器和生成器怎样按需产出值，提前退出时怎样清理？

报表页先从 [`loadReport`](./promises-and-async-functions.md#三项请求一起等：loadReport) 拿到 `canReadRows === true`，再请求报表 42 的明细。上一章的分页接口一开始就知道五个页码；这一支线把接口换成游标分页，要等一页返回后才能知道下一页的地址。页面要边读边追加，找到目标行或用户取消时，就停止继续取行。

## 报表行要按游标逐页读取

行接口每页返回若干行和下一页的 cursor (游标)。如果报表不大、导出又要用完整结果，可以写循环取完各页，合成一个数组。搜索 April 行时，如果它已在第一页，先取完整报表就会白等下一页 `c2`，也会暂存额外的行。页面可以在分页循环里边取边追加到 `ol#reports`，找到 April 就退出。多个消费者复用同一个取数逻辑时，改用异步生成器把游标和页内进度留在生产者手里，消费者自行决定何时停。

这里有两层“按需”。Fetch 和 `response.json()` 先取得并解析**一整页**；异步生成器再把这一页的行逐个交给消费者。消费循环追加完当前行才要下一项，当前页交付完毕生成器才请求下一页。所以它是按行、按页按需，不是逐字节读取响应体。因为下一页 URL 依赖上一页的游标，页与页只能顺序请求；如果接口事先给出独立页码，才可以改用[有界并发池](./cancellation-timeouts-and-concurrency.md#有界并发池：五页明细，同时最多两页)。

提前停下时有两个对象要区分。消费循环可以请求迭代器关闭，网络读取要由 Fetch 收到的中止信号停止。先看循环怎样向迭代器取一个值，再看提前结束时它发出的关闭请求。

## 迭代协议：iterable 给出 iterator，iterator 逐项交出

集合章中的数组展开和并发池中的 `iterator.next()` 都依靠同一对接口。iterable (可迭代对象)提供取得 iterator (迭代器)的方法。迭代器记住读到哪里，每次 `next()` 再交付一项。这里的 `next()` 交出数据和结束标记，与上一章 LazyMan 自己写的队列推进方法用途不同。

- 同步可迭代对象通过 `Symbol.iterator` 方法给出同步迭代器，它的 `next()` 当场返回结果对象 `{ value, done }`；
- 异步可迭代对象通过 `Symbol.asyncIterator` 给出异步迭代器，它的 `next()` 返回 Promise，履行值才是结果对象。

消费者把 `done` 当布尔值判断：为真表示结束，为假则消费 `value` 再要下一项。缺少 `done` 等同于假；表示结束的结果可以省略 `value`。

~~~javascript
const values = [10, 20];
const iterator = values[Symbol.iterator]();

iterator.next(); // { value: 10, done: false }
iterator.next(); // { value: 20, done: false }
iterator.next(); // { value: undefined, done: true }
~~~

下图对应上面第三次 `iterator.next()`。前两次 `done` 为假，循环各得到一个数；第三次为真，消费到此结束。

~~~mermaid
flowchart TD
  A["同步 iterable<br/>Symbol.iterator()"] --> B["iterator.next() 返回 result"]
  B --> C{"Boolean(result.done)"}
  C -- "false" --> D["消费 result.value"]
  D --> B
  C -- "true" --> E["结束"]
~~~

数组、字符串、`Map`、`Set`、类型化数组和 `arguments` 对象都可迭代；普通对象只有 `length` 或数字键，不会因此可迭代。DOM 的 `NodeList` 也可迭代，但它是宿主接口，实时变化还是静态快照由具体接口决定，见[怎样查询和修改 DOM，才拿到并改到预期的节点？](../browser/dom-queries-and-updates.md)。

协议不保证能重复遍历：可迭代对象每次可以给出新迭代器，也可以总返回自身。下面的 `range` 和数组一样每次给出新迭代器；生成器对象（下一节）的迭代器就是它自己，只能遍历一次：

~~~javascript
const range = {
  start: 1,
  end: 3,
  [Symbol.iterator]() {
    let current = this.start;
    const end = this.end;
    return {
      next() {
        if (current <= end) return { value: current++, done: false };
        return { value: undefined, done: true };
      }
    };
  }
};

[...range]; // [1, 2, 3]
[...range]; // [1, 2, 3]，每次创建新的迭代器

const oneShot = (function* values() { yield 1; })();
oneShot[Symbol.iterator]() === oneShot; // true
[...oneShot]; // [1]
[...oneShot]; // []
~~~

展开语法、`for...of`、数组解构等消费者各自按规则使用这个协议。协议只规定“怎样取得下一项”，不保证生产者内部没有预取、缓存或副作用。

## 生成器把进度保存在暂停的函数体里

像 `range` 这样只要记一个 `current`，手写 `next()` 就够了。如果每项输出后还要接收不同的输入，手写实现还得记住该走哪一个分支。生成器照样通过 `next()` 逐项交付，改由暂停的函数体保存当前位置和局部变量。得到的是一次性迭代器，需要重读时就创建新的实例。

`function*` 声明 generator function (生成器函数)。调用它拿到生成器对象，第一次 `next()` 才运行函数体。用下面的对话区分 `yield` 的两个方向：第一次到 `yield` 把问题向外交出，下一次 `next("Ada")` 才把回答送回来，赋给 `name`。第一次 `next(value)` 是启动，尚无暂停点可以接收实参。

~~~javascript
function* conversation() {
  const name = yield "你叫什么名字？";
  const hobby = yield "你好，" + name + "！你喜欢做什么？";
  return name + "喜欢" + hobby;
}

const chat = conversation();
chat.next("这个参数无人接收"); // { value: "你叫什么名字？", done: false }
chat.next("Ada");              // { value: "你好，Ada！你喜欢做什么？", done: false }
chat.next("编程");             // { value: "Ada喜欢编程", done: true }
~~~

`return` 的值放在最后结果的 `value` 里，但 `done: true` 表示序列已结束，它不算一项产出，`for...of` 和展开语法都会忽略它。

再用一条日志区分参数初始化和函数体启动。调用生成器时默认参数已经求值，第一次 `next()` 前函数体还没进入 `try`。此时直接 `return()`，也就不会走进尚未建立的清理路径。

~~~javascript
const events = [];
function* sample(label = (events.push("参数初始化"), "报表")) {
  events.push("函数体开始：" + label);
  try {
    yield "第一行";
  } finally {
    events.push("清理");
  }
}

const rows = sample();
events; // ["参数初始化"]
rows.return("未启动"); // { value: "未启动", done: true }
events; // ["参数初始化"]；函数体没进入过 try/finally
~~~

## yield* 委托与无限序列

只想把子序列里的值再产出一遍，写 `for...of` 再逐项 `yield` 即可。若还要把消费者传入的值传给子迭代器，或取得子生成器的返回值，就得另外实现转发。`yield*` 把一段迭代委托给另一个可迭代对象。委托期间，外部的 `next()` 转交给子迭代器的 `next()`。`throw()` 和 `return()` 能否转交，取决于子迭代器有没有实现这两个可选方法。子迭代器自然结束时，它最后结果里的 `value` 成为 `yield*` 表达式的值，外层从这里继续：

~~~javascript
function* flatten(items) {
  for (const item of items) {
    if (Array.isArray(item)) yield* flatten(item);
    else yield item;
  }
}

[...flatten([1, [2, [3, 4]], 5])]; // [1, 2, 3, 4, 5]

function* child() {
  yield "item";
  return 42;
}
function* parent() {
  return yield* child();
}
const delegated = parent();
delegated.next(); // { value: "item", done: false }
delegated.next(); // { value: 42, done: true }
~~~

上例的 `42` 是子迭代器自然结束时的返回值。若外层还在等待子迭代器交出下一项，消费者却先调用了 `return()` 或 `throw()`，外层要先把请求交给仍在运行这段序列的子迭代器。

- 对外层调用 `return(v)`：子迭代器没有 `return` 方法，外层直接在 `yield*` 处执行这次返回；子 `return()` 给出 `done: false`，外层原样交出这个结果并继续暂停；给出 `done: true`，外层以其 `value` 执行返回，但外层自己的 `finally` 仍可能改写结果。
- 对外层调用 `throw(e)`，而子迭代器没有 `throw` 方法：委托先尝试调用子迭代器的 `return` 关闭它，然后抛出 `TypeError` 表示协议不匹配；关闭过程本身抛错时，传播关闭错误。
- 不涉及委托时，对暂停的生成器调用 `throw(e)`，会在暂停处抛出 `e`，可被生成器内的 `catch` 捕获，或经过 `finally` 后向外传播。

同样的暂停与恢复可以按需产出无限序列。无限生成器不会自己结束，消费者拿够数据后必须主动停止：

~~~javascript
function* fibonacci() {
  let a = 0, b = 1;
  while (true) {
    yield a;
    [a, b] = [b, a + b];
  }
}

const fib = fibonacci();
fib.next().value; // 0
fib.next().value; // 1
fib.next().value; // 1
fib.next().value; // 2
~~~

序号也可以按需生成，不必预先分配大数组。下面的 ID 只在同一个生成器实例内、计数不超过安全整数范围时唯一；不同实例用同一前缀会产生重复 ID：

~~~javascript
function* ids(prefix = "id") {
  let next = 0;
  while (true) yield prefix + "_" + next++;
}

const userIds = ids("user");
userIds.next().value; // "user_0"
userIds.next().value; // "user_1"
~~~

## 提前退出怎样通知迭代器清理

拿到想要的那一项后，循环可以 `break`。此时生产者刚交出一个 `done: false` 的结果，它还停在序列中间。`for...of` 在循环体 `break`、`return` 或抛错时，会调用迭代器可选的 `return()`，让它有机会清理。手写迭代器可以直接实现这个方法，生成器则在暂停处执行一次返回，并进入已建立的 `finally`。

~~~javascript
const source = {
  [Symbol.iterator]() {
    let value = 0;
    return {
      next() {
        return { value: value++, done: false };
      },
      return() {
        console.log("关闭迭代器");
        return { done: true };
      }
    };
  }
};

for (const value of source) {
  if (value === 2) break; // 退出时调用 return()
}
~~~

错误来自哪里，决定会不会关闭：

- 同步迭代器的 `next()` 自己抛错，或原生异步迭代器的 `next()` 返回的 Promise 拒绝：循环直接传播该错误，不调用 `return()`。
- 循环体抛错：循环请求关闭；`return()` 也抛错时，传播的仍是循环体的原错误。
- 正常 `break` 时 `return()` 抛错：传播 `return()` 的错误。

### 清理路径上不要再 yield

`return()` 请求关闭，生成器却可以在清理途中再次 `yield`。下面先手动关闭一次，看 `return("finished")` 当场拿到什么，再用 `for...of` 的 `break` 看循环会不会继续推进。

~~~javascript
const cleanup = [];
function* withCleanupYield() {
  try {
    yield "row";
  } finally {
    cleanup.push("开始清理");
    yield "cleanup step";
    cleanup.push("完成清理");
  }
}

const manual = withCleanupYield();
manual.next();             // { value: "row", done: false }
manual.return("finished"); // { value: "cleanup step", done: false }
cleanup;                   // ["开始清理"]
manual.next();             // { value: "finished", done: true }
~~~

`return()` 得到 `{ done: false }` 后不会自动继续推进。`for...of` 的 `break` 只调用一次 `return()`，确认返回值是对象就退出，不会因为 `done: false` 再调用 `next()`；`for await...of` 等待这一次异步 `return()` 完成，同样不重复关闭。于是 `yield` 之后的清理代码会一直挂着：

~~~javascript
cleanup.length = 0;
const rowsToStop = withCleanupYield();
for (const row of rowsToStop) break;
cleanup; // ["开始清理"]；循环只调用一次 return()
rowsToStop.next();
cleanup; // ["开始清理", "完成清理"]；必须显式再恢复才完成
~~~

希望一次关闭就完成清理，清理路径上就不要再 `yield`。

> [!warning] 关闭请求不等于强制取消
> `return()` 只执行迭代器自己定义的关闭步骤。`next()` 正在等待网络、文件或流时，迭代器协议无法打断宿主 API。异步生成器的 `next()`、`return()` 和 `throw()` 都返回 Promise，并按调用顺序排队：一个 `next()` 还停在函数体内的 `await` 上时，随后调用的 `return()` 不会插队，要等前一个请求完成才执行关闭路径。这保证生成器代码不会被并发重入，但不会取消它正在等的 Fetch。所以还要同时使用宿主资源自己的取消接口，例如把 `AbortSignal` 交给 Fetch。

## for await...of 怎样取值

逐项读取异步来源时，手写循环要等待 `next()`，检查 `done`，还要在提前结束时关闭迭代器。`for await...of` 接过这几个步骤。先分清两处可能的等待：一处等 `next()` 的结果对象，另一处等 `result.value` 本身。第二处是否发生，要看值来自哪里。

| 来源 | 谁等待 `value` 里的 Promise |
| --- | --- |
| 直接实现 `Symbol.asyncIterator` 的对象 | 循环只等 `next()` 的结果对象，原样交出里面的 `value` |
| 只有 `Symbol.iterator` 的同步来源 | 循环使用的异步包装器等待 `value` |
| `async function*` 创建的异步生成器 | 生成器在 `yield` 时先等待该值 |

下面把同一个会履行成 `"x"` 的 Promise 交给三种来源。纯同步的值仍可以用 `for...of`。

~~~javascript
async function compareForAwaitValues() {
  const promiseValue = Promise.resolve("x");
  const nativeAsyncIterator = {
    [Symbol.asyncIterator]() { return this; },
    next() {
      return Promise.resolve({ value: promiseValue, done: false });
    }
  };
  const observed = [];

  for await (const value of nativeAsyncIterator) {
    observed.push(value === promiseValue); // true：原生异步迭代器的 value 不解包
    break;
  }
  for await (const value of [promiseValue]) observed.push(value); // "x"：同步包装器等待 value
  for await (const value of (async function* () { yield promiseValue; })()) {
    observed.push(value); // "x"：异步生成器等待 yield 的值
  }
  return observed;
}

compareForAwaitValues().then(console.log); // [true, "x", "x"]
~~~

同步包装器还有一条关闭规则：它等待的某个 `value` 拒绝时，会先关闭底层的同步迭代器，再传播拒绝。这与上一节“`next()` 自身出错不关闭”不同；在 Node.js 中用同步生成器验证，确实会进入它的 `finally`。

## 游标分页的异步生成器

报表行接口每次返回一页 `items`（行数组）和 `nextCursor`（没有下一页时为 `null`）。分页生成器先等响应、检查 HTTP 状态、读取 JSON 并校验整页结构，再逐行 `yield`；当前页的行全部被消费后，才用游标请求下一页。Fetch 各步的履行和拒绝条件见 [fetch 履行不等于请求成功](./promises-and-async-functions.md#fetch%20履行不等于请求成功)。

下面用一组合成数据走一遍：页 1 按 `sort=recent` 返回主线一的 May 行和 April 行，`items: [r-104, r-103]`，以及 `nextCursor: "c2"`；页 2 返回更早的 `items: [r-102]` 和 `nextCursor: null`。消费者的目标行是 April 行 `r-103`。

读下图时先跟着两次 `next()` 走到 `r-103`。`alt` 的两支从同一个暂停点出发：已经追加目标行就 `break`，继续读才会让生成器获得机会使用 `"c2"`。

~~~mermaid
sequenceDiagram
  participant C as 消费者 for await
  participant G as 生成器 reportRows
  participant A as 行接口
  C->>G: next()
  G->>A: GET rows?sort=recent
  A-->>G: 页 1：items [r-104, r-103]，nextCursor "c2"
  Note over G: validateReportPage：结构错误在此拒绝，早于本页第一次 yield
  G-->>C: yield r-104
  Note over G: 暂停在页内循环，页 1 留在内存
  Note over C: await appendRow(r-104)
  C->>G: next()
  G-->>C: yield r-103（游标仍未更新）
  Note over C: await appendRow(r-103)，r-103 是目标
  alt 到达目标：break
    C->>G: return()
    Note over G: 进入 finally，记录“报表行迭代已关闭”
    G-->>C: 完成（循环等待 return() 结束）
    Note over A: 不请求 c2
  else 若不停止
    C->>G: next()
    Note over G: 本页行已交付完：查重复游标，cursor = "c2"
    G->>A: GET rows?sort=recent&cursor=c2
    A-->>G: 页 2：items [r-102]，nextCursor null
    G-->>C: yield r-102
    C->>G: next()
    Note over G: nextCursor 为 null：return，进入 finally
    G-->>C: done: true
  end
~~~

`break` 关闭的仍是停在 `yield r-103` 处的生成器，所以不会使用 `"c2"`。结构错误会在本页第一行交付前拒绝。重复游标只影响要不要继续取下一页，因此在本页交付完、准备使用游标时才检查。

> [!example]- 分页生成器与逐行消费者的完整实现
> 这段校验检查 `items`、`nextCursor` 和判断目标行所需的 `id`。显示代码若还使用标题等字段，要按它的契约继续校验。`appendRow` 返回“当前行追加完成”的 Promise，写入本次筛选自己的列表。`currentSort`、`selectedRowId`、取消按钮和错误展示函数由页面提供。
>
> ~~~javascript
> function validateReportRow(value) {
>   if (!value || typeof value !== "object" || Array.isArray(value) ||
>       typeof value.id !== "string") {
>     throw new Error("报表行缺少字符串 id");
>   }
>   return value;
> }
>
> function validateReportPage(value) {
>   if (!value || typeof value !== "object" || !Array.isArray(value.items)) {
>     throw new Error("报表分页响应缺少 items 数组");
>   }
>   if (value.nextCursor !== null &&
>       (typeof value.nextCursor !== "string" || value.nextCursor.length === 0)) {
>     throw new Error("nextCursor 必须是非空字符串或 null");
>   }
>   return {
>     items: value.items.map(validateReportRow),
>     nextCursor: value.nextCursor
>   };
> }
>
> async function* reportRows(reportId, sort, signal) {
>   let cursor = null;
>   const seenCursors = new Set();
>
>   try {
>     while (true) {
>       const query = new URLSearchParams({ sort });
>       if (cursor !== null) query.set("cursor", cursor);
>       const response = await fetch(
>         "/api/reports/" + encodeURIComponent(reportId) + "/rows?" + query,
>         { signal }
>       );
>       if (!response.ok) throw new Error("HTTP " + response.status);
>
>       const page = validateReportPage(await response.json());
>       for (const row of page.items) yield row;
>
>       if (page.nextCursor === null) return;
>       if (seenCursors.has(page.nextCursor)) {
>         throw new Error("报表接口重复返回分页游标");
>       }
>       seenCursors.add(page.nextCursor);
>       cursor = page.nextCursor;
>     }
>   } finally {
>     console.log("报表行迭代已关闭");
>   }
> }
>
> async function appendReportRows(reportId, sort, stopAfterId, signal, appendRow) {
>   try {
>     if (signal.aborted) throw signal.reason;
>     for await (const row of reportRows(reportId, sort, signal)) {
>       if (signal.aborted) throw signal.reason;
>       await appendRow(row);
>       if (signal.aborted) throw signal.reason;
>       if (row.id === stopAfterId) break;
>     }
>   } catch (error) {
>     if (signal.aborted && Object.is(error, signal.reason)) return;
>     throw error;
>   }
> }
>
> const controller = new AbortController();
> cancelButton.addEventListener("click", () => controller.abort(), { once: true });
> appendReportRows("42", currentSort, selectedRowId, controller.signal, appendRow)
>   .catch(showReportError);
> ~~~

**内存。** 生成器逐项交付，只需保留当前页的 `items` 和 `seenCursors`。已经追加的内容由页面自己持有。消费者处理完一行才继续拉取，这形成了 backpressure (背压)，也就是消费速度约束了沿这条拉取路径继续产生数据的速度。生产者在后台另行预取时，这条约束就管不到预取。`seenCursors` 的空间与已读的不同游标数成正比。

**取消。** 循环开始前先检查，避免已取消还进入分页。拉取中止靠传给 Fetch 的 signal，`finally` 则记录迭代已结束。若中止发生在 `await appendRow(row)` 期间，已经开始的追加仍可能完成；追加后检查信号，能阻止下一次 `next()`。追加前也查一次，防止刚取到的行继续写入。只有信号已中止且 `Object.is(error, signal.reason)` 时本层才将取消处理为正常返回。

若需要并发处理行，要另行规定顺序、背压和失败策略；本例的 `appendRow` 完成后才拉取下一行。

## 已启动的 Promise 数组不适合用 for await 收集

`for await...of` 也能消费包含 Promise 的同步可迭代对象，比如 Promise 数组。同步包装器按数组顺序逐个等待；这些 Promise 可能在循环开始前就已启动，完成先后与交付顺序不一定相同：

~~~javascript
let resolveFirst;
let resolveSecond;
const first = new Promise(resolve => { resolveFirst = resolve; });
const second = new Promise(resolve => { resolveSecond = resolve; });

async function collectInInputOrder() {
  const values = [];
  for await (const value of [first, second]) values.push(value);
  return values;
}

const collected = collectInInputOrder();
resolveSecond("second"); // 第二项先履行
resolveFirst("first");
collected.then(values => console.log(JSON.stringify(values)));
// ["first","second"]：交付仍按数组顺序
~~~

假设第二项先拒绝，此时循环仍在等第一项，可能还没有给第二项注册处理器。如果第一项一直不结束，第二项的拒绝可能一直无人接住。`Promise.all` 和 `Promise.allSettled` 都会在遍历输入时给各项登记处理器，仍能按位置交回结果，适合汇总这类已经启动的工作。宿主怎样发现未处理拒绝，见[错误处理一章的全局诊断](./error-handling-across-layers.md#全局%20error%20和%20unhandledrejection%20只是诊断信号)。

## 历史：co 用生成器写异步流程

在 async/await 标准化之前，可以用 `then` 串接请求，但多个步骤共享中间结果时，常要在回调之间传值。`co` 让中间值留在生成器函数体中，由额外的 runner (执行器)处理等待：它读到 `yield promise` 后等待，成功时用 `next(value)` 把结果送回生成器，失败时用 `throw(error)` 在暂停处抛出。维护旧代码时仍会见到这层运行库。支持原生 `async function` 的项目可直接用语言里的等待语义。

## appendReportRows 交给页面的契约

页面先等 `loadReport` 校验权限，再决定是否调用 `appendReportRows`。找到目标行、读到最后一页或收到当前信号的取消，都可能让它正常返回，调用方若关心是否取消，可以查看 signal。HTTP 失败、结构错误、重复游标和其他追加错误仍以拒绝交给页面。下一章让[同一个刷新处理器](./error-handling-across-layers.md#完整例子：刷新报表的页面处理器)接住这些结果，也决定迟到的行能写进哪个列表。

> [!info]- 来源
> - **迭代协议、生成器、委托、关闭与异步适配（全章）。** [ECMAScript 2026](https://tc39.es/ecma262/2026/)，正式版。§7.4.11、§7.4.14 同步/异步 IteratorClose；§14.7.5.7 `for...of` / `for await...of` 的遍历与关闭；§15.5.5 生成器函数与委托；§27.1.5.4 同步迭代器 Promise 值的异步适配与拒绝时关闭；§27.5、§27.6 生成器状态与异步生成器请求排队。
> - **“已启动的 Promise 数组”中组合器按输入位置收集。** [ECMAScript 2026 §27.2.4](https://tc39.es/ecma262/2026/#sec-properties-of-the-promise-constructor)，§27.2.4.1 `Promise.all`、§27.2.4.2 `Promise.allSettled`。
> - **“游标分页的异步生成器”中的 HTTP 响应、正文读取与取消。** [Fetch Standard：Response](https://fetch.spec.whatwg.org/#response-class)、[Body mixin](https://fetch.spec.whatwg.org/#body-mixin)、[Main fetch](https://fetch.spec.whatwg.org/#main-fetch)、[Abort fetch](https://fetch.spec.whatwg.org/#abort-fetch)，Living Standard（最近更新 2026-10-19），核对日期 2026-11-12。HTTP 非成功状态仍是 Response；取消 Fetch 不撤回服务端已执行的副作用。
> - **取消原因比对。** [DOM Standard `AbortSignal.reason`](https://dom.spec.whatwg.org/#dom-abortsignal-reason)、[ECMAScript 2026 `Object.is`](https://tc39.es/ecma262/2026/multipage/fundamental-objects.html#sec-object.is)。
> - **未处理拒绝的宿主报告。** [WHATWG HTML 8.1.4.7 Unhandled promise rejections](https://html.spec.whatwg.org/multipage/webappapis.html#unhandled-promise-rejections)，Living Standard（最近更新 2026-11-11），核对日期 2026-11-12。Node.js 等宿主有各自的报告机制。
> - **异步控制流的历史用法。** [co v4 文档](https://github.com/tj/co#co-v4)。
> - **运行核对。** 原稿在 Node.js v26.13.0 检查生成器启动/关闭、`yield*` 缺方法分支、异步关闭等待、异步生成器排队、原生异步迭代器与同步包装器的 Promise 值差异、拒绝处理和同步包装器关闭，并用 loopback 服务覆盖两页固定游标、坏结构、重复游标、目标行提前停止、Fetch 等待期中止和正文读取期中止（不代表真实网络时延）。本次在 Node.js v26.13.1 重跑 `conversation`、`sample`、`withCleanupYield`、`rowsWithCleanupYield`、`parent/child`、`yield*` 缺 `throw` 时先调用子 `return` 再抛 `TypeError`、`compareForAwaitValues`、`collectInInputOrder`、同步包装器拒绝时进入 `finally`、循环体错误优先于 `return()` 错误，结果与正文一致。
