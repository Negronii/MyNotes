# new 一个对象时发生了什么？

固定的报表服务可以直接写成对象。若要为不同区域创建共享格式化方法的服务，工厂可以手动为每个对象接上原型，`new ReportService("Sales")` 则按构造器选定原型，再初始化实例。这个报表服务沿用[实例状态与原型方法的分工](./objects-properties-and-prototypes.md#实例状态放实例，共享方法放原型)。本章跟着这次 `new` 看构造目标、原型、`this` 和返回值怎样确定。普通函数的 `this` 规则见[函数里的变量和 this 从哪来？](./scope-closures-and-this.md)。

## 一次 new 的全过程

沿用上一章定义的 `ReportService`。`prefix` 和 `onReport` 由构造器写入，`format` 已经放在 `ReportService.prototype` 上。本次 `new` 要交出一个能访问这两处成员的实例 `salesService`。在上一章的定义之后运行这段代码。

~~~javascript
const salesService = new ReportService("Sales");
Object.getPrototypeOf(salesService) === ReportService.prototype; // true
salesService.prefix; // "Sales"
salesService.onReport({ label: "May report" }); // "Sales/daily: May report #1"
~~~

`new C(a, b)` 对普通基类构造器依次做五件事。下面的 `newTarget` 记下此次构造的目标，用来选新对象的原型。直接 `new C(...)` 时它就是 `C`。派生类调用 `super()` 时，用来选原型和实际运行构造逻辑的可以是两个函数。

1. 求值构造器表达式 `C` 和实参 `a`、`b`。
2. 检查 `C` 能否构造，不能就抛 `TypeError`。
3. 读 `newTarget.prototype` 选定原型，创建新对象，即 receiver (接收者)。
4. 以接收者为 `this` 初始化实例字段（若有），再运行构造器函数体。
5. 看函数体的返回值：是对象就用它，否则用接收者。

本例的接收者起初只连着 `ReportService.prototype`，随后函数体才在它身上写 `prefix` 和 `onReport`。函数体没有显式返回值，因此 `salesService` 得到这个接收者。此时它就能按上一章的规则查到共享的 `format`。

任一步抛错，本次构造就中断，不会正常返回。下面几节逐步展开，派生 `class`、`new.target` 和绑定函数各自改变其中某一步。

## 目标必须可构造

能被普通调用不等于能 `new`。语言用 `IsConstructor` 检查目标有没有 `[[Construct]]` internal method (内部构造方法)——这是语言定义的构造操作，不是对象上叫 `Construct` 的属性。

有没有 `prototype` 属性不能证明能否构造。下表检查的是语法刚创建、尚未手动增删属性的函数：

| 函数形式 | 自有 `prototype` | 能否作为构造目标 |
|---|---|---|
| 普通 `function F() {}` | 有 | 能 |
| `class C {}` | 有 | 能；但直接调用 `C()` 报错 |
| 箭头函数 | 无 | 不能 |
| 普通（非生成器、非异步）简洁方法，如 `{ m() {} }` 的 `m` | 无 | 不能 |
| 生成器函数或生成器简洁方法 | 有 | 不能 |
| 异步函数或异步简洁方法 | 无 | 不能 |
| 异步生成器函数或方法 | 有 | 不能 |

class 构造器有构造能力：可以 `new`，可以作 `Reflect.construct` 的目标，可以经派生类的 `super()` 调用，只是不能普通调用。

构造能力检查发生在实参求值**之后**。下面的目标不可构造，但计数已经加一，所以 `new` 抛 `TypeError` 不代表什么都没发生：

~~~javascript
const notAConstructor = () => {};
let argumentCount = 0;
let constructionError;
try {
  new notAConstructor(++argumentCount);
} catch (error) {
  constructionError = error.name;
}
[constructionError, argumentCount]; // ["TypeError", 1]
~~~

## 原型取自 newTarget.prototype

通过检查后，普通基类构造先读 `newTarget.prototype`，再创建接收者。图中右支的 realm (执行域)指一套全局对象和内建对象，例如一个 iframe 有自己的 `Object.prototype`。

~~~mermaid
%%{init: {"flowchart": {"wrappingWidth": 280}}}%%
flowchart TD
  P["读取 newTarget.prototype"] --> T{"读到的值是对象？"}
  T -->|是，函数也算| V["用这个对象作原型"]
  T -->|否，包括 null| R["用 newTarget 所属 realm 的<br/>Object.prototype"]
  V --> I["创建接收者，绑定为 this<br/>初始化实例字段（若有）"]
  R --> I
~~~

两条分支都能直接验证：

~~~javascript
function Parent() {}
function Child() {}
Child.prototype = Parent; // 函数也是对象，可以作原型
Object.getPrototypeOf(new Child()) === Parent; // true

function FallbackDemo() {}
FallbackDemo.prototype = null;
Object.getPrototypeOf(new FallbackDemo()) === Object.prototype; // true（同一 realm）
~~~

右支取的是 `newTarget` 所属 realm 的内建原型。跨 iframe 调用构造器时，先确认这一套内建对象属于谁，再判断能否与当前代码中的 `Object.prototype` 比出相等。

## 构造器的返回值可能替换接收者

接收者建好后，构造器带着实参运行函数体。函数体对 `this` 的修改都留在接收者上，但 `new` 表达式最终得到什么，要看返回值：

~~~mermaid
%%{init: {"flowchart": {"wrappingWidth": 280}}}%%
flowchart TD
  I["接收者作为 this<br/>运行构造器函数体"] --> T{"返回值是对象？"}
  T -->|是，函数也算| O["new 得到构造器返回的对象"]
  T -->|否，包括 null 和 undefined| N["返回新建的接收者"]
~~~

替换只决定 `new` 表达式交出哪个对象，函数体已经执行过的写入仍然有效。没有 `return` 相当于返回原始值 `undefined`，报表案例因此走右支。

~~~javascript
function ReturnsPrimitive() {
  this.created = true;
  return 1;
}
new ReturnsPrimitive().created; // true：数字被忽略

function ReturnsNull() {
  this.created = true;
  return null;
}
new ReturnsNull().created; // true：null 不是对象

function ReturnsObject() {
  this.ignored = true;
  return { replacement: true };
}
new ReturnsObject(); // { replacement: true }

function ReturnsFunction() {
  return function replacement() {};
}
typeof new ReturnsFunction(); // "function"
~~~

## 派生 class 的 this 由 super() 初始化

区域服务需要沿用 `ReportService` 的初始化和 `format`，还要有自己的实例原型。这里 `new RegionalReportService("Sales")` 先进入派生构造器，执行 `super(prefix)` 时才交给基类分配接收者。`super()` 把 `RegionalReportService` 作为 `newTarget` 传下去，所以基类的初始化写进了一个连着 `RegionalReportService.prototype` 的对象。这个对象返回后才成为派生层的 `this`，接下来才能初始化派生层的字段。

~~~javascript
class RegionalReportService extends ReportService {
  constructor(prefix) {
    super(prefix);
    this.createdBy = new.target;
  }
}

const regional = new RegionalReportService("Sales");
Object.getPrototypeOf(regional) === RegionalReportService.prototype; // true
regional.onReport({ label: "May report" }); // "Sales/daily: May report #1"
~~~

旧式函数构造器可以手接原型，再用 `Base.call(this, ...args)` 复用普通初始化逻辑。`class` 构造器需要走构造步骤，派生 `class` 通过 `super()` 复用它。`super()` 之前，派生层还没有可用的 `this`。

派生构造器的返回规则也比基类严格：

| 派生构造器的结局 | 结果 |
|---|---|
| 调用过 `super()`，返回 `undefined`（或没有 `return`） | 采用已初始化的 `this` |
| 返回对象或函数（调用过 `super()` 与否都行） | 用返回值替换 |
| 没调用 `super()`，返回 `undefined` | `ReferenceError`：没有接收者 |
| 返回 `null` 或其他非 `undefined` 原始值 | `TypeError` |

下面的例子沿用上文的 `ReportService`：

~~~javascript
class FactoryReport extends ReportService {
  constructor(prefix) {
    return new ReportService(prefix); // 返回对象，可以不调用 super()
  }
}
const factoryResult = new FactoryReport("North");
factoryResult.prefix;                                          // "North"
Object.getPrototypeOf(factoryResult) === ReportService.prototype; // true
factoryResult instanceof FactoryReport;                        // false：结果是替换对象

class InvalidDerivedReport extends ReportService {
  constructor() {
    return 1;
  }
}
try { new InvalidDerivedReport(); } catch (error) { error.name; } // "TypeError"

class UninitializedReport extends ReportService {
  constructor() {
    return undefined; // 没有 super()，this 从未初始化
  }
}
try { new UninitializedReport(); } catch (error) { error.name; } // "ReferenceError"
~~~

再把继承加深一层。基类照常按 `newTarget.prototype` 创建自己的接收者，随后显式返回另一个普通对象。下图追踪向下传递的 `newTarget`，以及这个返回对象怎样成为两个派生构造器的 `this`。

~~~mermaid
%%{init: {"sequence": {"mirrorActors": false, "actorMargin": 42}}}%%
sequenceDiagram
    participant L as LeafLayer
    participant M as MiddleLayer
    participant B as ReplacementBase
    Note over L: new LeafLayer()
    L->>M: super()<br/>newTarget = LeafLayer
    M->>B: super()<br/>newTarget = LeafLayer
    Note over B: 显式返回另一个对象<br/>seenByBase 记为<br/>LeafLayer
    B-->>M: 返回该对象
    Note over M: 绑定为 this<br/>写入 fromMiddle
    M-->>L: 返回同一个对象
    Note over L: 绑定为 this<br/>写入 seenByLeaf<br/>返回同一个对象
~~~

~~~javascript
class ReplacementBase {
  constructor() {
    return { fromBase: true, seenByBase: new.target };
  }
}
class MiddleLayer extends ReplacementBase {
  constructor() {
    super();
    this.fromMiddle = true;
  }
}
class LeafLayer extends MiddleLayer {
  constructor() {
    super();
    this.seenByLeaf = new.target;
  }
}
const leaf = new LeafLayer();
[
  leaf.fromBase,
  leaf.fromMiddle,
  leaf.seenByBase === LeafLayer,
  leaf.seenByLeaf === LeafLayer,
  leaf instanceof LeafLayer,
];
// [true, true, true, true, false]
~~~

`leaf` 的原型是 `Object.prototype`，因此 `leaf instanceof LeafLayer` 为 `false`。

## new.target 是沿一次构造传递的目标

`new.target` 读的是本次构造的 `newTarget`。普通 `new C()` 中它是 `C`；普通调用时是 `undefined`。派生类每次 `super()` 都把同一个 `newTarget` 传给基类，所以多层继承里每一层看到的都是最初那次 `new` 的目标——上例基类里的 `new.target` 是 `LeafLayer`，不是“当前正在执行的构造器”。

回看正常的区域服务，`regional.createdBy === RegionalReportService` 为 `true`，基类也用的正是这个目标来选原型。

箭头函数没有自己的 `new.target`，沿词法环境读外层那次调用收到的值：

~~~javascript
function TargetReader() {
  return () => new.target;
}

const arrowFromCall = TargetReader();
const arrowFromConstruction = new TargetReader();
[arrowFromCall() === undefined, arrowFromConstruction() === TargetReader];
// [true, true]
~~~

调用方直接建 `C` 的实例时，用 `new C(...args)` 即可。但[构造代理](./proxy-and-reflect.md#函数代理保留调用与构造能力)如果总这样转发，派生类发起的调用也会从 `C.prototype` 选原型，丢掉派生类的方法。`Reflect.construct(C, args, D)` 仍运行 `C` 的构造逻辑，却允许把收到的 `D` 继续作为 `newTarget` 传递。第三个参数省略时，就仍按 `C` 选原型。

~~~javascript
function BaseReader() {
  this.seenTarget = new.target;
}
function AlternateTarget() {}
AlternateTarget.prototype = { source: "alternate" };

const reflected = Reflect.construct(BaseReader, [], AlternateTarget);
[
  reflected.seenTarget === AlternateTarget,
  Object.getPrototypeOf(reflected) === AlternateTarget.prototype,
];
// [true, true]
~~~

> [!info] `Reflect.construct` 的检查顺序
> 它是普通函数调用，先求值三个实参表达式。进入后先检查 `C` 可构造；显式给出 `D` 时再检查 `D` 可构造（所以 `Reflect.construct(function C() {}, [], () => {})` 抛 `TypeError`，不进入 `C` 的函数体）；然后要求 `args` 是对象，按 `length` 和索引读出实参列表；最后启动构造。任一步抛错就不再继续——目标不可构造时，连 `args.length` 都不会读。

## 绑定函数构造时丢弃保存的 this

如果只需为北区设好前缀，可以写 `title => new BuildReport("North", title)`。若调用点还要用 `new`，可以用 `bind` 得到一个构造入口。普通调用中，bound function (绑定函数)保存一个接收者和前置参数。能否构造取决于原目标，用 `new` 调用时，对这两份保存值的处理不同。

- 已保存的 `this` 被忽略，接收者照常新建；
- 保存的前置参数仍放在实参列表前面；
- 若 `newTarget` 就是绑定函数本身（如直接 `new boundFn()`），改用原目标函数作 `newTarget`，所以新对象的原型取自原函数的 `prototype`。绑定函数自己没有 `prototype` 属性。

~~~javascript
function BuildReport(prefix, title) {
  this.prefix = prefix;
  this.title = title;
  this.seenTarget = new.target;
}

const boundBuildReport = BuildReport.bind({ prefix: "ignored" }, "North");
const builtReport = new boundBuildReport("May");
[
  builtReport.prefix,
  builtReport.title,
  builtReport.seenTarget === BuildReport,
  Object.getPrototypeOf(builtReport) === BuildReport.prototype,
];
// ["North", "May", true, true]
~~~

## 把步骤串成一个简化模型

下面把普通构造的三步分别写成可观察的代码。先选原型并用 `Object.create` 得到接收者，再用 `Reflect.apply` 让函数体以它为 `this` 执行，最后从返回值和接收者中选择结果。输入限于当前 realm 中已知可构造的普通基类函数，函数体不能依赖 `new.target`。模型用 `typeof` 判断对象，浏览器历史对象 `document.all` 在这一点上超出范围。

~~~javascript
function emulateNew(fn, ...args) {
  const candidate = fn.prototype;
  const prototype =
    candidate !== null &&
    (typeof candidate === "object" || typeof candidate === "function")
      ? candidate
      : Object.prototype;
  const receiver = Object.create(prototype);
  const result = Reflect.apply(fn, receiver, args);
  const isObject =
    result !== null &&
    (typeof result === "object" || typeof result === "function");
  return isObject ? result : receiver;
}

function SimpleReport(prefix) {
  this.prefix = prefix;
}
SimpleReport.prototype.describe = function () { return this.prefix; };

const simple = emulateNew(SimpleReport, "West");
[Object.getPrototypeOf(simple) === SimpleReport.prototype, simple.describe()];
// [true, "West"]
~~~

用 `Reflect.apply` 而不是 `fn.apply(...)`，是为了不被函数自己的 `apply` 属性遮住内建方法。模型仍替代不了 `[[Construct]]`：

- 没有 `newTarget`，所以没有 `new.target`，也做不了 `Reflect.construct` 式的原型改选；
- 会把不可构造的箭头函数当普通函数调用，遇到 class 构造器则因不能普通调用而抛错；`typeof fn === "function"` 不足以判断能否构造；
- 不实现派生构造器、绑定函数、内置构造器、Proxy 的 `construct` trap 和跨 Realm 回退。

应用代码直接用 `new`、class 语法或 `Reflect.construct`。

## 构造完成后，谁接手这个对象

一次 `new` 交出的是：一个原型取自 `newTarget.prototype` 的接收者（或构造器显式返回的对象），上面带着函数体写入的自有属性。派生类改由 `super()` 提供接收者，`new.target` 沿整次构造传递，绑定函数构造时丢弃保存的 `this`。

之后的属性读写由原型链和属性描述符决定。[读写一个属性时，JavaScript 沿什么规则查找、落在哪里？](./objects-properties-and-prototypes.md)

代理构造器时，`construct` trap 要把 `newTarget` 交给 `Reflect.construct`，才能为实例选到预期原型。[构造代理怎样转发 `newTarget`](./proxy-and-reflect.md#函数代理保留调用与构造能力)

> [!info]- 来源
> - `new` 先求值实参、再检查构造能力（“一次 new 的全过程”“目标必须可构造”）：[ECMAScript 2026 EvaluateNew](https://tc39.es/ecma262/2026/multipage/ecmascript-language-expressions.html#sec-evaluatenew)（§13.3.5.1.1）。
> - 普通函数 `[[Construct]]`：接收者创建、实例字段初始化、基类与派生类的返回规则（“构造器的返回值可能替换接收者”“派生 class 的 this 由 super() 初始化”）：[ECMAScript 2026 `[[Construct]]`](https://tc39.es/ecma262/2026/multipage/ordinary-and-exotic-objects-behaviours.html#sec-ecmascript-function-objects-construct-argumentslist-newtarget)（§10.2.2）。
> - 从 `newTarget.prototype` 选原型及非对象回退到所属 Realm（“原型取自 newTarget.prototype”）：[ECMAScript 2026 GetPrototypeFromConstructor](https://tc39.es/ecma262/2026/multipage/ordinary-and-exotic-objects-behaviours.html#sec-getprototypefromconstructor)（§10.1.14）。
> - 派生 class 构造器与 `super()` 沿用同一 `newTarget`、绑定基类结果为 `this`：[ECMAScript 2026 Class Definitions](https://tc39.es/ecma262/2026/multipage/ecmascript-language-functions-and-classes.html#sec-class-definitions)（§15.7）、[SuperCall](https://tc39.es/ecma262/2026/multipage/ecmascript-language-expressions.html#sec-super-keyword)（§13.3.7.1）。
> - `new.target` 取当前函数环境的 `NewTarget`，箭头函数沿词法环境解析（“new.target 是沿一次构造传递的目标”）：[ECMAScript 2026 GetNewTarget](https://tc39.es/ecma262/2026/multipage/executable-code-and-execution-contexts.html#sec-getnewtarget)（§9.4.5）、[Function Environment Records](https://tc39.es/ecma262/2026/multipage/executable-code-and-execution-contexts.html#sec-function-environment-records)（§9.1.1.3）、[Arrow Function Definitions](https://tc39.es/ecma262/2026/multipage/ecmascript-language-functions-and-classes.html#sec-arrow-function-definitions)（§15.3）。
> - `Reflect.construct` 的检查顺序（同节 callout）：[ECMAScript 2026 Reflect.construct](https://tc39.es/ecma262/2026/multipage/reflection.html#sec-reflect.construct)（§28.1.2）。
> - 绑定函数仅在目标可构造时有 `[[Construct]]`，构造时合并前置实参并替换 `newTarget`（“绑定函数构造时丢弃保存的 this”）：[ECMAScript 2026 Bound Function Exotic Objects](https://tc39.es/ecma262/2026/multipage/ordinary-and-exotic-objects-behaviours.html#sec-bound-function-exotic-objects)（§10.4.1）。
> - `document.all` 带 `[[IsHTMLDDA]]`，`typeof` 返回 `"undefined"`（“把步骤串成一个简化模型”）：[WHATWG HTML HTMLAllCollection](https://html.spec.whatwg.org/multipage/common-dom-interfaces.html#the-htmlallcollection-interface)（§2.6.4.1）。
> - 本章各代码块的结果在 Node.js 26.13.1 上复跑核对。
