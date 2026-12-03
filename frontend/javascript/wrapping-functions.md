# 怎样包装一个函数而不弄丢参数、this 和结果？

给 `service.onReport(row)` 加计时后，Sales 服务仍应收到原来的行参数，调用方也仍应拿到原来的格式化结果。wrapper (包装器)在原调用外加一层策略，既可以原样转发，也可以有意改变何时调用、哪些结果可复用。上一章的 `this` 决定如何保住接收者，闭包则用来保存跨调用的状态。

沿着一次调用看四件事：参数何时凑齐，接收者怎样传，调用方拿到什么，以及这次调用会为下次留下什么状态。先看如何收集参数和接起多步，再把几种策略加在实际调用上。

## rest 参数收集实参

普通函数只想数实参可以读 `arguments.length`。如果要把已声明形参之后的实参当数组处理，`arguments` 还得先转换并截取。箭头函数也没有自己的 `arguments`。rest parameter (剩余参数)直接把前面形参没接住的实参收集成数组。下面的函数只有 `...args`，所以收集全部实参。显式传入的 `undefined` 也算一个。

~~~javascript
function argumentsLength(...args) {
  return args.length;
}

argumentsLength();            // 0
argumentsLength(undefined);   // 1
argumentsLength({}, null, 3); // 3
~~~

是否声明 rest 取决于包装器要不要读取实参。用一个只返回固定文本的函数做对照：`createHelloWorld` 的结果可以被传入多个实参，但从来用不到这些值，也没有要保存的状态。

~~~javascript
function createHelloWorld() {
  return () => "Hello World";
}

createHelloWorld()({}, null, 42); // "Hello World"
~~~

## 柯里化与部分应用：实参分几次给

三个值都已知时，直接调 `sum(a, b, c)` 即可。同一个 `a` 以后会配多组 `b, c` 时，可以写 `(b, c) => sum(a, b, c)`，这种先固定部分实参的做法叫 partial application (部分应用)。参数分多次到达时，currying (柯里化)可以把调用拆成 `curriedSum(a)(b)(c)`，严格的柯里化每一步只收一个参数。

下面的 `curry` 允许每次给一个或多个实参，用 `fn.length` 作为触发调用的门槛。函数的 arity (元数)在这个例子里是 `3`，门槛是否合适还要看目标的参数契约。

~~~javascript
function curry(fn) {
  "use strict";
  return function curried(...args) {
    if (args.length >= fn.length) return Reflect.apply(fn, this, args);
    return function (...next) {
      return Reflect.apply(curried, this, args.concat(next));
    };
  };
}

const sum = (a, b, c) => a + b + c;
const curriedSum = curry(sum);

curriedSum(1)(2)(3); // 6
curriedSum(1, 2)(3); // 6
curriedSum(1, 2, 3); // 6
~~~

以 `curriedSum(1)(2)(3)` 为例，每一步返回的函数都用闭包保存已收集的实参（下称“前缀”）：

| 这次调用 | 已收集的实参 | 调用 `sum` 吗 | 返回值 |
| --- | --- | --- | --- |
| `curriedSum(1)` | `[1]` | 否，`sum.length` 是 `3`，还差两个 | 等待函数 |
| 上一步结果 `(2)` | `[1, 2]` | 否，还差一个 | 新的等待函数 |
| 上一步结果 `(3)` | `[1, 2, 3]` | 是，调用 `sum(1, 2, 3)` | `6` |

每次都用 `concat` 生成新数组，所以从同一前缀分出的多次调用互不影响：`const addOne = curriedSum(1)` 之后，`addOne(2, 3)` 得 `6`，`addOne(4, 5)` 得 `10`，两次都从 `[1]` 开始。这一步既是宽松柯里化，也是固定前缀的部分应用。不借助 `curry` 也能部分应用：`(b, c) => sum(1, b, c)`。

> [!warning] `fn.length` 不是可靠的参数契约
> `fn.length` 只数第一个带默认值的形参或 rest 参数**之前**的形参。`function f(a, b = 10) { return a + b; }` 的 `length` 是 `1`，所以 `curry(f)(2)` 立刻返回 `12`，不会等第二次调用。用 `curry` 之前先约定参数个数；占位符和可变参数函数要另定规则。

这个实现转发的是**凑齐参数那次**调用的 `this`，不保存早先部分调用的 `this`；凑齐时多出的实参也一并传给原函数。这些是该辅助函数自己的约定：

~~~javascript
function describeParts(prefix, period) {
  return this.name + ":" + prefix + "/" + period;
}

const partial = curry(describeParts).call({ name: "first" }, "daily");
partial.call({ name: "final" }, "May"); // "final:daily/May"
~~~

## 组合：上一步的输出接到下一步的输入

柯里化解决的是一个函数等多次输入。若有多个函数要依次处理同一个值，步骤固定时可以直接写 `f(g(h(x)))`。步骤由配置决定时，function composition (函数组合)把“取上一步的输出给下一步”写成可复用的函数。`compose([f, g, h])(x)` 从最右侧的 `h` 开始，列表为空则返回 identity function (恒等函数)，输入原样通过。

~~~javascript
function compose(functions) {
  return function (value) {
    for (let i = functions.length - 1; i >= 0; i--) {
      const step = functions[i];
      value = step(value);
    }
    return value;
  };
}

const transform = compose([
  value => value + 1,
  value => value * value,
  value => 2 + value,
]);

transform(4);    // 37：4 → 6 → 36 → 37
compose([])(42); // 42
~~~

几个容易忽略的点：

- **接收者。** 循环先把步骤取到局部变量 `step` 再调用；若写成 `functions[i](value)`，数组 `functions` 会成为接收者。直接调用传入的 `this` 是 `undefined`，非严格步骤会按自己的规则换成全局对象。
- **异常。** 这是同步组合：某一步抛错立即退出循环，异常原样传给调用者，左侧剩余步骤不运行。
- **Promise。** 某一步返回 Promise 时，它把 Promise 对象原样交给下一步，不等待兑现值。步骤需要异步串接时，要显式选 Promise 链或 async/await 的组合方式。
- **成本。** 组合 `n` 个单参数函数，一次调用让每步各执行一次，额外空间是常数。步骤带副作用或不可交换时，顺序会改变结果。

## 包装通则：用 apply 转发，用 finally 收尾

回到报表服务。只测 `service.onReport(row)` 一处，可以在调用点用 `try/finally` 写计时。多个方法都要计时时，把这段逻辑放进 `withTiming`，包装器再转发收到的接收者和全部参数。下面测的是原函数这次调用从进入到返回或抛错的时间。

~~~javascript
function withTiming(fn) {
  "use strict";
  return function (...args) {
    const started = performance.now();
    try {
      return Reflect.apply(fn, this, args);
    } finally {
      console.log((fn.name || "operation") + ": " +
        (performance.now() - started) + " ms");
    }
  };
}
~~~

沿用上一章尚未处理任何行的 `service`，先设 `service.onReport = withTiming(service.onReport)`，再调用 `service.onReport({ label: "May report" })`。这次的接收者仍是 `service`，计时日志之外仍会得到 `"Sales/daily: May report #1"`。

- **`Reflect.apply(fn, this, args)` 转发接收者和实参。** 包装器用严格模式保留调用传入的 `this`，裸调给出的 `undefined` 也照传。`Reflect.apply` 直接调用目标，目标上即使有一个名为 `apply` 的属性也不会改变这一步。
- **`finally` 覆盖返回和抛错两条路径。** 只要 `finally` 里的代码正常结束，原返回值或异常就继续向外传。`finally` 自己抛错或执行 `return`，会覆盖原结果。
- **只测同步时间。** `fn` 返回 Promise 时，`finally` 在 Promise 对象返回后就运行，不计异步操作完成前的时间；测完成耗时要按 Promise 的生命周期另写包装。

用 TypeScript 给包装器标注时，显式的 `this` 参数只向类型检查器描述接收者，编译后不多出运行时实参，见[泛型和工具类型怎样从已有类型推出新类型？](./typescript-generics-and-utility-types.md)。这里的“装饰”指用包装器加调用策略的设计模式，和 `@` 装饰器语法不是一回事，后者见[TypeScript 的两种装饰器模式有什么不同？](./typescript-decorators.md)。

## once：最多执行一次，失败也算一次

只有一个入口时，可以就在入口用布尔值阻止重复初始化。若多个入口会调用同一个初始化函数，各留一个标志依然可能执行两次。`once` 把这一个标志放进共享包装器的闭包，并在调用目标**之前**设为 `true`。第一次的返回值或异常原样传出，之后的调用都返回 `undefined`。

~~~javascript
function once(fn) {
  "use strict";
  let called = false;
  return function (...args) {
    if (called) return undefined;
    called = true;
    return Reflect.apply(fn, this, args);
  };
}

let calls = 0;
const onlyOnce = once(function (a, b, c) {
  calls += 1;
  return a + b + c;
});

onlyOnce(1, 2, 3); // 6
onlyOnce(2, 3, 6); // undefined
calls;             // 1
~~~

标志先写成 `true`，目标即使在执行中再次调用包装器，第二次也会被挡住。所以第一次抛错仍算用掉了机会，返回的 Promise 事后拒绝也不会重置标志。

~~~javascript
let attempts = 0;
const failOnce = once(function () {
  attempts += 1;
  throw new Error("failed");
});

try { failOnce(); } catch (error) { error.message; } // "failed"
failOnce(); // undefined
attempts;   // 1
~~~

“最多尝试一次”和“只允许成功一次”是两种策略。包装可能失败的操作时，先决定要哪一种。

## memoize：先定义缓存键和失败结果

像 `add` 这么便宜的函数，直接算即可。若计算昂贵而同组实参会重复出现，memoization (记忆化)可以用缓存空间和键计算换掉重复求值。下例仍用加法，方便观察 `evaluations`：`add(2, 2)` 第二次出现时跳过原调用。命中用 `cache.has(key)` 判断，缓存的 `0`、`false`、`undefined` 也都是有效结果。

例子只接受 `0` 到 `10^5` 的整数，正负零在这里含义相同，结果也只依赖实参。用 `JSON.stringify(args)` 能区分这组输入的数字与顺序。若目标读取 `this.prefix` 或会变化的外部状态，缓存键或者失效策略也得考虑这些输入。

~~~javascript
function memoizeNumeric(fn) {
  "use strict";
  const cache = new Map();
  return function (...args) {
    const key = JSON.stringify(args);
    if (cache.has(key)) return cache.get(key);
    const result = Reflect.apply(fn, this, args);
    cache.set(key, result);
    return result;
  };
}

let evaluations = 0;
const add = memoizeNumeric(function (a, b) {
  evaluations += 1;
  return a + b;
});

[add(2, 2), add(2, 2), add(1, 2), evaluations];
// [4, 4, 3, 2]
~~~

把这种键推广到任意实参会丢信息。比如 `[NaN]` 和 `[null]` 都生成 `"[null]"`，对象内容相同也可能有不同身份，循环输入甚至会在原函数调用前抛错。细节见 [JSON 往返怎样处理各种值](copying-and-object-graphs.md#JSON%20往返：只保留%20JSON%20能表示的部分)。

`[2, 3]` 和 `[3, 2]` 是不同键，即使结果相同。通用的记忆化必须先定义实参怎样比较、接收者身份算不算、可变输入怎么办、失败结果存不存，再选缓存结构。“相同”有哪几种定义，见[JavaScript 的值有哪些类型，“相等”又有几种？](./values-types-and-equality.md)。

失败语义来自代码顺序：先调用 `fn`，再写缓存。

- `fn` 同步抛错时 `cache.set` 不执行，下次同键调用会重试。
- `fn` 返回 Promise 时，Promise 对象立即入缓存，后续同键调用共享它；它后来拒绝也不会自动清除。用于异步请求时，要另定拒绝结果是否保留、何时过期或重试。
- 只包装 `fib` 的外层调用时，原始 `fib` 内部的递归调用不经过缓存。要缓存每个子问题，递归调用也得走记忆化后的函数或共享缓存。

## debounce 与 throttle：闭包里的计时状态

给报表页加搜索框时，最直接的写法是每次输入都发请求。下面 0、40、110 ms 的三次输入会发三次请求，其中 A、B 的结果可能在用户已经输入 C 后才返回。如果只想查最后一个词，可以等一段静默再查。如果想在连续输入时也更新预览，可以让第一次输入立即查，之后限制频率。排序按钮点击后应立即导航，继续用直接调用。

先比较两种最小实现。尾沿 debounce (防抖)等待输入静默，只执行最后一次。首沿 throttle (节流)让第一次调用立即执行，再按执行间隔筛选后续调用。leading edge (首沿)和 trailing edge (尾沿)指开始时和等待窗口结束时的执行机会，稍后再看它们怎样组合。

### 尾沿防抖与首沿节流的实现

示例中 `wait` 和 `interval` 都是正整数毫秒数。

~~~javascript
function debounce(fn, wait) {
  "use strict";
  let timer;

  function debounced(...args) {
    const receiver = this;
    clearTimeout(timer);
    timer = setTimeout(() => {
      timer = undefined;
      Reflect.apply(fn, receiver, args);
    }, wait);
  }

  debounced.cancel = function () {
    clearTimeout(timer);
    timer = undefined;
  };

  return debounced;
}

function throttleLeading(fn, interval) {
  "use strict";
  let lastCallAt = null;

  return function (...args) {
    const now = performance.now();
    if (lastCallAt !== null && now - lastCallAt < interval) return;
    lastCallAt = now;
    return Reflect.apply(fn, this, args);
  };
}
~~~

- **防抖存一个 `timer`。** 它属于某一次 `debounce(fn, wait)` 调用，被返回的 `debounced` 在多次调用间共享。每次调用 `debounced` 都新建本次的 `args` 和 `receiver`；旧计时器被清除，新计时器的回调读到的就是本次的接收者和参数，所以静默期结束时只执行最后一组输入。
- **返回时机随策略变化。** 防抖收到输入时只安排计时器，当下返回 `undefined`。首沿节流在放行时返回目标的结果，被略过的调用返回 `undefined`。
- **节流存上次通过的时刻 `lastCallAt`。** 它用 `performance.now()` 这个单调时钟计算间隔，系统校时不影响差值。初值 `null` 表示“还没执行过”，即使时钟读数恰好是 `0`，第一次调用也会通过；差值正好等于 `interval` 时也放行。
- **节流先写 `lastCallAt` 再调用目标。** 目标同步重入时看到的是这次调用的时刻：未过间隔就被挡下；目标同步耗时已达到间隔才重入，则会通过。`interval` 为 `0` 时不限制同步重入，所以本节只讨论正间隔。

### 同一条时间线上两者怎样不同

下图是合成时间线：防抖等待和节流间隔都是 `100ms`；`debouncedSearch`、`throttledSearch` 分别包装同一个搜索函数，该函数记下接收者（`pageA`、`pageB`、`pageC` 代表不同接收者）和搜索词。相同的三次输入同时交给两个包装器。

![合成时间线：0、40、110ms 三次输入；尾沿防抖两次清掉旧计时，只在 210ms 以 pageC "C" 执行；首沿节流在 0ms 执行 A、40ms 丢弃 B、110ms 执行 C](resources/debounce-throttle-timeline.svg)

图中蓝条显示还在等待的时间，虚线表示被清除的尾段。A 原定 `100 ms`，B 在 `40 ms` 把时刻改为 `140 ms`，C 在 `110 ms` 再改到 `210 ms`。首沿节流比较的是距上一次放行的时长，B 距 A 只有 `40 ms`，C 距 A 已有 `110 ms`，因此放行 A 和 C。

### leading、trailing 与 maxWait

两种包装都可以扩展成可配置的首沿、尾沿：

- **只要尾沿**：一串调用结束、静默 `wait` 后执行最后一次输入。搜索框通常这样用。
- **只要首沿**：一串调用的第一次立即执行，之后在窗口内的调用被忽略。按钮防连点通常这样用。
- **首沿和尾沿都要**：第一次立即执行；窗口内若又有调用，窗口结束时再执行最后那次。窗口内只有一次调用时，尾沿不会重复执行它。

只用尾沿防抖时，持续输入会不断重设计时器。加上 maxWait (最大等待时间)后，连续输入再久，也会安排一次用当时最新输入的执行机会。具体时刻还取决于宿主何时运行计时回调。下节用 Lodash 看一种把 `maxWait` 配进节流的实现。

### cancel 和 flush 只管还没执行的调用

`cancel()` 撤销尚未执行的那次调用；`flush()`（若实现提供）让它立即执行。两者都不触及**已经执行**的调用。如果那次调用已经发出 `fetch`，`cancel` 撤不回它：

- 想让旧响应不写回界面，要给每次请求一个身份（如递增的请求代次），响应回来时核对，见[服务端数据怎样缓存、刷新和乐观更新，迟到的响应又归谁？](../ui-state/server-state-and-optimistic-updates.md)。
- 想停止浏览器传输，要把 `AbortController` 的 `signal` 交给 `fetch`，在需要时调用 `abort()`；这只结束客户端这一侧，撤不回服务端已开始的工作，见[取消、超时和并发上限各自停得住什么？](./cancellation-timeouts-and-concurrency.md)。

控件销毁时，移除事件监听器并调用 `cancel()`。

两个使用前提也由闭包状态决定：

- **同一组件要一直复用同一个包装实例。** 每次渲染都新建 `debounce(...)`，旧实例里的计时器就成了孤儿，每个实例只见过一次调用，防抖失效。
- **不要在每次输入时 `cancel`。** 那会清掉 `maxWait` 的计时起点。只在清空输入、排序成功提交或组件卸载这类“旧输入作废”的时点取消。

`setTimeout` 的延迟只是交给宿主安排计时任务，不保证回调在精确时刻运行；用 Node.js 26.13.0 的高分辨率时钟实测，有时会观察到比传入值略短的等待，而 Node.js 还会把小于 `1ms` 或大于 `2147483647ms` 的延迟当作 `1ms`、截掉小数部分（Node.js 规则，不能套到所有宿主）。计时器在事件循环里的语义见[事件循环怎样安排任务、微任务和渲染？](../browser/event-loop-tasks-and-rendering.md)。

## 实例：lodash 的 `_.debounce` 与 `_.throttle`

> [!info] 版本
> 本节按 lodash 4.18.1（2026-04-01 发布；2026-11-12 核对仍为最新稳定版）。下面的时刻用 lodash 4.18.1 源码配合假时钟复算。

一个只等静默的搜索框，可以沿用上面的手写函数。若长时间连续输入也要出结果，手写尾沿版需要另记最长等待的起点。需要立即提交时，还得加上执行并清理待处理调用的逻辑。已有 Lodash 的项目可用它的配置和 `flush()` 接手这些状态，仍要核对默认首尾沿，也仍由调用方管理已经发出的请求。

`_.debounce(func, wait, options)` 默认只在尾沿执行；`options` 有 `leading`、`trailing`、`maxWait`，返回的函数带 `cancel()` 和 `flush()`。`_.throttle(func, wait, options)` 默认 `leading` 和 `trailing` 都为 `true`，实现上就是调用 `_.debounce`，并令 `maxWait` 等于 `wait`。

下图上半部分把上节的 `0/40/110ms` 时间线交给默认的 `_.throttle(search, 100)`；下半部分是搜索框用 `_.debounce(search, 300, { trailing: true, maxWait: 1000 })`、从 `0ms` 起每隔 `120ms` 输入一次（依次是 `Ops 0`、`Ops 1`……）的两种输入长度：

![lodash 4.18.1：默认 _.throttle 在 0ms 首沿执行 A、100ms 尾沿执行 B、210ms 尾沿执行 C；maxWait 1000 时，输入 9 次只在 1000ms 执行 Ops 8，输入 12 次在 1000ms 执行 Ops 8、1620ms 尾沿执行 Ops 11](resources/lodash-throttle-maxwait-timeline.svg)

上半部分先在 `0 ms` 执行 A，在 `100 ms` 的尾沿执行 B。C 在 `110 ms` 到达时距 B 只过了 `10 ms`，所以留到 `110 + 100 = 210 ms`。只要首沿时，可以关闭 `trailing`。下半部分的 `Ops 8` 在 `8 × 120 = 960 ms` 到达，`1000 ms` 时先被 maxWait 执行。若这就是最后一次输入，它也就没有待执行的尾沿了。输入到第 12 次时，最后的 `Ops 11` 在 `1320 ms` 到达，`1320 + 300 = 1620 ms` 时走尾沿。

首沿、尾沿都开时，第一次立即执行；窗口内再有调用，尾沿才执行。需要立即提交尚待执行的尾部输入时调用 `flush()`：

~~~javascript
const search = _.debounce(fetchReports, 300, { leading: true, trailing: true });
search({ sort: "recent", query: "O" });   // 首沿立即执行
search({ sort: "recent", query: "Ops" }); // 窗口内第二次调用，尾沿待执行
search.flush();                           // 现在就执行 "Ops"
~~~

在 React 组件里，同一个 debounce 实例要跨渲染保存（例如放进 ref，只创建一次）。下面的 Hook 把本章规则放回报表页：排序由路由提交，Hook 只用已提交的 `committedSort`（已提交与待定导航的区别见[路由怎样把 URL 变成已提交的数据和界面？](../ui-state/routing-and-loaders.md)）；每次输入只更新参数和请求代次，不取消实例；清空输入、排序提交或卸载时才取消，并递增代次让旧响应作废。

> [!example]- React Hook：复用计时器、按已提交排序重查、拒绝过时响应
>
> 读代码时跟踪三份数据。`scheduleRef` 管同一个包装器里的计时器，`requestGenerationRef` 标记哪次请求可以写回，`searchResult` 和 `searchFailure` 再按当前排序和输入决定能否显示。只有 loader 成功提交的新排序才会驱动 Effect 重查。
>
> 输入 `Ops` 后，计时器调用 `fetchReports({ sort: "recent", query: "Ops" })`，合成服务返回 `[May Ops, April Ops]`。点击“最早优先”会立即导航；loader 成功提交 `oldest` 后，Effect 清理旧计时器、作废旧的 recent 请求，再排入 `(oldest, Ops)`。等待期间页面显示 loader 给的基础列表 April、May，拿到当前结果后显示 `[April Ops, May Ops]`。Back / Forward 同样以成功提交的 sort 驱动重查。点击当前已提交的排序是空操作，不取消当前搜索。页面用 `searchResults ?? loaderReports` 在搜索结果和基础列表间选择；只有 `(committedSort, query)` 与当前一致的结果和错误才显示。
>
> ~~~javascript
> import { useEffect, useRef, useState } from "react";
> import _ from "lodash";
> import { fetchReports } from "./report-api";
>
> function useReportSearch(committedSort, navigate) {
>   const [query, setQuery] = useState("");
>   const queryRef = useRef("");
>   const [searchResult, setSearchResult] = useState(null);
>   const [searchFailure, setSearchFailure] = useState(null);
>   const [searching, setSearching] = useState(false);
>   const requestGenerationRef = useRef(0);
>   const scheduleRef = useRef(null);
>   if (scheduleRef.current === null) {
>     scheduleRef.current = _.debounce(
>       async (queryAtInput, sortAtInput, generation) => {
>         try {
>           const reports = await fetchReports({ sort: sortAtInput, query: queryAtInput });
>           if (generation === requestGenerationRef.current) {
>             setSearchResult({ sort: sortAtInput, query: queryAtInput, reports });
>           }
>         } catch (error) {
>           if (generation === requestGenerationRef.current) {
>             setSearchFailure({ sort: sortAtInput, query: queryAtInput, error });
>           }
>         } finally {
>           if (generation === requestGenerationRef.current) setSearching(false);
>         }
>       },
>       300,
>       { trailing: true, maxWait: 1000 }
>     );
>   }
>   const scheduleReportSearch = scheduleRef.current;
>
>   useEffect(() => {
>     const generation = ++requestGenerationRef.current;
>     const latestQuery = queryRef.current;
>     setSearchResult(null);
>     setSearchFailure(null);
>     setSearching(Boolean(latestQuery));
>     if (latestQuery) scheduleReportSearch(latestQuery, committedSort, generation);
>     return () => {
>       requestGenerationRef.current += 1;
>       scheduleReportSearch.cancel();
>     };
>   }, [scheduleReportSearch, committedSort]);
>
>   function onSearchInput(nextQuery) {
>     queryRef.current = nextQuery;
>     setQuery(nextQuery);
>     setSearchResult(null);
>     setSearchFailure(null);
>     const generation = ++requestGenerationRef.current;
>     if (!nextQuery) {
>       scheduleReportSearch.cancel();
>       setSearching(false);
>       return;
>     }
>     setSearching(true);
>     scheduleReportSearch(nextQuery, committedSort, generation);
>   }
>
>   function onSortNavigation(nextSort) {
>     if (nextSort === committedSort) return; // 当前排序不再导航，也不取消搜索
>     navigate(`/reports/42?sort=${encodeURIComponent(nextSort)}#summary`); // 立即导航
>   }
>
>   const currentSearchResult =
>     searchResult?.sort === committedSort && searchResult?.query === query ? searchResult.reports : null;
>   const currentSearchError =
>     searchFailure?.sort === committedSort && searchFailure?.query === query ? searchFailure.error : null;
>
>   return {
>     query,
>     searchResults: currentSearchResult,
>     searchError: currentSearchError,
>     searching,
>     onSearchInput,
>     onSortNavigation,
>   };
> }
> ~~~

## 实例：ahooks 的防抖与节流 Hook

> [!info] 版本
> 本节按 ahooks v3.11.0（2026-10-27 发布；2026-11-12 核对仍为最新）。

上面的 React 例子用 `useRef` 跨渲染保存计时器，再挂上清理逻辑。只有一个控件且需要自定义切换排序的规则时，可以保留这个写法。很多控件都需要防抖时，重复创建包装器容易忘记在卸载时取消尚未运行的调用。已有 ahooks 的项目可以把这部分交给 Hook：一类延迟**值**，一类包装**函数**。排序变更后旧请求该何时作废，仍由页面决定。

| Hook | 返回 | 默认时序 |
|---|---|---|
| `useDebounce(value, options)` | 延迟更新后的值 | `wait` 1000 ms，`leading` false，`trailing` true；`maxWait` 可选 |
| `useThrottle(value, options)` | 限频后的值 | `wait` 1000 ms，`leading` 与 `trailing` 都为 true |
| `useDebounceFn(fn, options)` | `{ run, cancel, flush }` | `wait` 1000 ms，`leading` false，`trailing` true |
| `useThrottleFn(fn, options)` | `{ run, cancel, flush }` | `wait` 1000 ms，`leading` 与 `trailing` 都为 true |

若要沿用本例的 `300 ms`，需要显式传 `wait`。选择 `useDebounce` 时，Hook 只交出延迟更新的值，请求由依赖该值的代码发起。选择 `useDebounceFn` 时，通过 `run` 调度原函数，`cancel` 取消尚未运行的调用。请求发出后的刷新与取消见[服务端数据的刷新和请求归属](../ui-state/server-state-and-optimistic-updates.md)。

`useRequest` 自带的选项在 v3 叫 `debounceWait` / `throttleWait`；维护 v2 项目时会遇到旧名 `debounceInterval` / `throttleInterval`。升级前核对实际依赖版本，不要混用两代选项。

## 包装异步函数时，策略要重新定义

包装一个函数时，返回值或同步异常可以直接交给调用方。紧接着的[事件总线支线](./event-bus-and-observer-patterns.md)把同样的调用规则用于一组监听器，`once` 还得处理分发中的重入。

若原函数返回 Promise，包装器在调用结束时看到的是 Promise 对象，异步操作可能仍在进行。计时这时只测到了同步部分，`memoize` 存进去的也是一个可能拒绝的 Promise。下一段主线追踪 [Promise 怎样传递随后才到的结果](./promises-and-async-functions.md)。

> [!info]- 来源
> - rest 参数、函数闭包与 `length` 属性（“rest 参数收集实参”“柯里化与部分应用”）：[ECMAScript 2026 Function Objects](https://tc39.es/ecma262/2026/multipage/ordinary-and-exotic-objects-behaviours.html#sec-ecmascript-function-objects)（§10.2）、[Function instances `length`](https://tc39.es/ecma262/2026/multipage/fundamental-objects.html#sec-function-instances-length)（§20.2.4.1）。
> - 包装器转发接收者与实参（“包装通则”及各实现）：[ECMAScript 2026 Reflect.apply](https://tc39.es/ecma262/2026/multipage/reflection.html#sec-reflect.apply)、[OrdinaryCallBindThis](https://tc39.es/ecma262/2026/multipage/ordinary-and-exotic-objects-behaviours.html#sec-ordinarycallbindthis)。计时 API：[W3C High Resolution Time `performance.now()`](https://www.w3.org/TR/hr-time-3/#dom-performance-now)（Level 3，核对日期 2026-11-12）。TypeScript 显式 `this` 参数：[TypeScript Handbook: Declaring `this` in a Function](https://www.typescriptlang.org/docs/handbook/2/functions.html#declaring-this-in-a-function)。
> - 缓存键的存在检查与序列化（“memoize”）：[ECMAScript 2026 Map.prototype.has](https://tc39.es/ecma262/2026/multipage/keyed-collections.html#sec-map.prototype.has)（§24.1.3.9）、[JSON.stringify](https://tc39.es/ecma262/2026/multipage/structured-data.html#sec-json.stringify)（§25.5.4）。
> - 原始练习的题目契约与作者解法（rest 参数、组合、`once`、记忆化）：存档 [Return Length of Arguments Passed](../../archive/front-end/0-1_Learning_Notes/Typescript/leetcode30days/FunctionTransformations/2703.%20Return%20Length%20of%20Arguments%20Passed.md)、[Function Composition](../../archive/front-end/0-1_Learning_Notes/Typescript/leetcode30days/FunctionTransformations/2629.%20Function%20Composition.md)、[Allow One Function Call](../../archive/front-end/0-1_Learning_Notes/Typescript/leetcode30days/FunctionTransformations/2666.%20Allow%20One%20Function%20Call.md)、[Memoize](../../archive/front-end/0-1_Learning_Notes/Typescript/leetcode30days/FunctionTransformations/2623.%20Memoize.md)。
> - 计时器延迟只是安排任务、Node.js 的延迟钳制（“cancel 和 flush 只管还没执行的调用”末段）：[WHATWG HTML Timers](https://html.spec.whatwg.org/multipage/timers-and-user-prompts.html#timers)（Living Standard，核对日期 2026-11-12）、[Node.js Timers: `setTimeout`](https://nodejs.org/api/timers.html#settimeoutcallback-delay-args)（官方文档 26.13.1；略短等待为 Node.js 26.13.0 实测）。请求取消只停客户端：[WHATWG DOM Aborting ongoing activities](https://dom.spec.whatwg.org/#aborting-ongoing-activities)、[Fetch Standard: Aborting a fetch](https://fetch.spec.whatwg.org/#abort-fetch)、[MDN AbortController.abort()](https://developer.mozilla.org/en-US/docs/Web/API/AbortController/abort)。
> - lodash 实例（“实例：lodash 的 `_.debounce` 与 `_.throttle`”）：[Lodash 4.18.1 release](https://github.com/lodash/lodash/releases/latest)（2026-04-01 发布，2026-11-12 核对）；[`_.debounce` 的 leading/trailing/maxWait、cancel、flush 说明](https://github.com/lodash/lodash/blob/4.18.1/doc/README.md#_debouncefunc-wait0-options)；`_.throttle` 默认值及其委托 `_.debounce`、`maxWait: wait` 的实现：[lodash 4.18.1 `lodash.js`](https://github.com/lodash/lodash/blob/4.18.1/lodash.js)（`throttle` 函数）。maxWait 与 `_.throttle` 两条时间线为 lodash 4.18.1 + 假时钟复算。Hook 例子用到的 React [`useRef`](https://react.dev/reference/react/useRef) 与 [`useEffect`](https://react.dev/reference/react/useEffect)，核对日期 2026-11-12。
> - ahooks 实例（“实例：ahooks 的防抖与节流 Hook”）：[useDebounce](https://ahooks.js.org/hooks/use-debounce/)、[useDebounceFn](https://ahooks.js.org/hooks/use-debounce-fn/)、[useThrottle](https://ahooks.js.org/hooks/use-throttle/)、[useThrottleFn](https://ahooks.js.org/hooks/use-throttle-fn/)；v3 `debounceWait` / `throttleWait`：[v3.11.0 useRequest option types](https://github.com/alibaba/hooks/blob/v3.11.0/packages/hooks/src/useRequest/src/types.ts)；v2 旧选项迁移：[ahooks upgrade guide](https://ahooks.js.org/guide/upgrade/)（2026-11-06）；版本：[ahooks v3.11.0 release](https://github.com/alibaba/hooks/releases/tag/v3.11.0)（2026-10-27 发布，2026-11-12 核对）。
> - ahooks 的 `useDebounceFn` 在卸载时调用 `cancel()`，见 [v3.11.0 源码](https://github.com/alibaba/hooks/blob/v3.11.0/packages/hooks/src/useDebounceFn/index.ts)。
