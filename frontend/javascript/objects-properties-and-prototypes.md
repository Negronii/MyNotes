# 读写一个属性时，JavaScript 沿什么规则查找、落在哪里？

读 `first.amount` 能直接拿到金额，读 `service.format` 却能拿到另一个对象上共享的方法。两次读取都要先确定键，再查属性在哪个对象上，最后看该属性是直接存值还是交给函数处理。赋值走同一条查找线索，找到属性之后，还得决定值究竟写到哪里。

## 案例：行数据与报表服务

接着用[上一章](values-types-and-equality.md)的两份 `r-104` 行数据。为了比较“金额是 `0`”和“这个位置没有行”，本章把它们放进 `rows`，索引 `1` 故意留空。各种数组方法遇到这个位置时怎样处理，留到集合章。

~~~javascript
const owner = { id: "u-17", name: "Ada" };
const first = { id: "r-104", amount: 0, owner };
const retry = { id: "r-104", amount: 120, owner: { id: "u-17", name: "Ada" } };
const rows = [first, , retry];
const report = { profile: null, rows };
~~~

页面还用一个报表服务 `ReportService` 生成行标题。每个服务实例有自己的区域前缀，所有实例共用一个格式化方法。读 `service.prefix` 在实例自身就能找到；读 `service.format` 却要到别的对象上找。本章从键开始，沿着这两次读取走一遍。

## 属性键只有字符串和 Symbol

如果用 `dictionary[first]` 和 `dictionary[retry]` 给两个行对象分别记状态，第二次写入会覆盖第一次。问题发生在查找以前：property key (属性键)只能是字符串或 `Symbol`，这两个普通对象默认都转成 `"[object Object]"`。点号写法 `object.key` 直接用字符串 `"key"`。方括号先求出 `expr`，再由 `ToPropertyKey` 把它变成键。

1. 以 string hint (字符串提示)调用 `ToPrimitive`，把值转成原始值。对象若定义了可调用的 `Symbol.toPrimitive`，就以 `"string"` 为参数调用它，返回对象则抛 `TypeError`；若该属性是 `null`/`undefined` 以外的不可调用值，也抛 `TypeError`。没有定义时依次尝试 `toString`、`valueOf`，取第一个返回的原始值；都不返回原始值则抛 `TypeError`。
2. 得到 `Symbol` 就原样作为键，其他原始值转成字符串。

所以“对象作键时调用 `toString`”只是默认情况，钩子可以改变结果。

| 键表达式 | `ToPrimitive` 的结果 | 最终属性键 |
|---|---|---|
| `123` | 数值 `123` | 字符串 `"123"` |
| `accountKey`（钩子返回 `"account"`） | 字符串 `"account"` | 字符串 `"account"` |
| `symbolKey`（钩子返回一个 Symbol） | `Symbol("account")` | 同一个 Symbol |
| `first`、`retry` | 都是继承来的 `toString` 给出的 `"[object Object]"` | 同一个字符串键，后写覆盖先写 |
| `Object.create(null)` | 没有 `toString`、`valueOf` 可用 | 抛 `TypeError` |

~~~javascript
const dictionary = {};
dictionary[123] = "number key";
dictionary["123"]; // "number key"

const accountKey = {
  [Symbol.toPrimitive](hint) {
    console.log(hint); // "string"
    return "account";
  },
};
dictionary[accountKey] = "Ada";
dictionary.account; // "Ada"

const symbol = Symbol("account");
const symbolKey = {
  [Symbol.toPrimitive](hint) {
    return symbol;
  },
};
dictionary[symbolKey] = "symbol key";
dictionary[symbol]; // "symbol key"：Symbol 被保留为键

dictionary[first] = "first object";
dictionary[retry] = "retry object";
dictionary["[object Object]"]; // "retry object"：两条记录撞在同一个键上
~~~

最后两行是用普通对象按记录建索引时的典型错误。键要保持对象身份、要区分数字 `7` 和字符串 `"7"`，或者需要任意类型的键时，应改用 `Map`，见[数组、Map、Set 和普通对象怎样选，空位和去重有哪些坑？](arrays-maps-and-sets.md)。

## 读取：先查自有属性，再沿原型链

普通对象用内部链接 `[[Prototype]]` 指向可继续查找的对象，链接到 `null` 就到末端。这些链接组成 prototype chain (原型链)。查到一个属性时，会拿到它的 property descriptor (属性描述符)，其中记录存的是哪个值，或读写时要调用什么函数。读取 `object.key` 按下面的顺序进行。

1. 先在 `object` 自身找这个键的描述符。
2. 没有找到，就沿 `[[Prototype]]` 到下一个对象继续找，直到命中或到达 `null`。
3. 命中 data descriptor (数据描述符)时返回它的 `value`，值也可以是函数；命中 accessor descriptor (访问器描述符)时，调用它的 getter (读取器)，没有 getter 就得到 `undefined`。
4. 到达 `null` 仍未找到，结果是 `undefined`。

继承不是拷贝：对象只保存自己的属性，继承来的成员每次读取都要重新查找。

拿下面的 `record` 来看，`title` 存在 `record` 自己身上，`kind` 则是沿链找到的。要区分这两种来源，可以问键是否在对象自身，也可以问整条链上是否有这个键。

~~~javascript
const base = { kind: "report" };
const record = Object.create(base); // record.[[Prototype]] 是 base
record.title = "May report";
const marker = Symbol("reviewed");
record[marker] = true;

Object.hasOwn(record, "title");          // true：自有属性
Object.hasOwn(record, "kind");           // false：kind 在 base 上
"kind" in record;                        // true：in 会沿原型链查
record.kind;                             // "report"
record.missing;                          // undefined：查到链末端也没有
Object.hasOwn(record, marker);           // true：Symbol 也是键
Object.getPrototypeOf(record) === base;  // true
~~~

`Object.hasOwn(object, key)` 只查对象自身，`key in object` 还会检查继承属性。即使读取结果是 `undefined`，键仍可能存在。旧环境可用 `Object.prototype.hasOwnProperty.call(object, key)` 做自有性检查，直接调用对象上的同名方法可能拿到另一个字段。读写原型用 `Object.getPrototypeOf` 和 `Object.setPrototypeOf`。`__proto__` 访问器是规范标为遗留的可选特性。

## 访问器以最初的接收者为 this

下面用独立的 `profile` 小例子看查找与执行怎样衔接。若要把 `_name` 公开给调用方，另存一个 `name` 字段会让每次修改都得维护两份值。访问器允许调用方继续读写 `name`，实际的值只存在 `_name`。读 `guestProfile.name` 时会在 `profile` 上找到 getter，但执行它时的 `this` 仍是最初被访问的 `guestProfile`。这个对象称为 receiver (接收者)，setter (设置器)同样收到它。

~~~javascript
const profile = { _name: "John" };
Object.defineProperty(profile, "name", {
  get() { return this._name; },
  set(value) { this._name = value; },
  enumerable: true,
  configurable: true,
});

const guestProfile = Object.create(profile);

guestProfile.name;
// "John"：在 profile 上找到 getter，this 是 guestProfile；
// guestProfile 自身没有 _name，于是沿链读到 profile._name。

guestProfile.name = "Jo";
// 在 profile 上找到 setter，this 仍是 guestProfile；
// setter 里的 this._name = value 在 guestProfile 上新建 _name。

[profile.name, guestProfile.name,
  Object.hasOwn(guestProfile, "name"),
  Object.hasOwn(guestProfile, "_name")];
// ["John", "Jo", false, true]
~~~

setter 里那次 `this._name = value` 为什么新建了属性而没有改 `profile._name`，是下面“赋值的三种结局”里的第二种。访问器是会执行的代码：读取可能有副作用或抛错；只有 getter、没有 setter 的属性不能用普通赋值改变。`this` 怎样由调用形式决定，见[函数里的变量和 this 从哪来？](scope-closures-and-this.md)。

## 实例状态放实例，共享方法放原型

回到报表页，Sales 服务要把 May 行格式化成 `Sales/daily: May report #1`。前缀 `Sales` 和计数要各实例独立，拼出标题的规则可以共享。于是实例保存前缀和自己的 `onReport`，后者用 closure (闭包)记住创建它时的标签和计数。实例通过原型找到共用的 `format`，调用时把自己作为 `this` 传进去。下面只提供格式化需要的行字段 `label`。

~~~javascript
function makeReportHandler(tag) {
  let calls = 0;
  return function onReport(row) {
    "use strict";
    calls += 1;
    return this.format(row, tag, calls);
  };
}

function ReportService(prefix) {
  this.prefix = prefix;                       // 每个实例各自持有
  this.onReport = makeReportHandler("daily"); // 每个实例各自一个闭包
}

ReportService.prototype.format = function (row, tag, sequence) {
  return this.prefix + "/" + tag + ": " + row.label + " #" + sequence;
};

const service = new ReportService("Sales");
service.onReport({ label: "May report" }); // "Sales/daily: May report #1"
service.onReport({ label: "May report" }); // "Sales/daily: May report #2"
Object.hasOwn(service, "format");                           // false
Object.hasOwn(ReportService.prototype, "format");           // true
Object.getPrototypeOf(service) === ReportService.prototype; // true
~~~

调用 `service.onReport(...)` 时，先在实例上找到自己的处理器；处理器读 `this.format`，在 `service` 上没找到，沿 `[[Prototype]]` 在 `ReportService.prototype` 上命中；共享函数再以 `service` 为 `this` 读 `this.prefix`，取到实例自己的 `"Sales"`。

这里同时出现了两种名字相近的“原型”：

- 对象的内部链接 `[[Prototype]]`：属性查找沿它进行。函数本身也是对象，它自己的链通常是 `Function.prototype` → `Object.prototype` → `null`。
- 函数对象上的普通属性 `prototype`：在本例构造时，把 `ReportService.prototype` 指向的对象接到实例的 `[[Prototype]]`。此后 `service` 查找 `format` 会经过这个共享对象。

![实例的属性查找链与构造函数自身的继承链](resources/objects-functions-and-prototypes-prototype-links.svg)

*上两行比较从实例与从构造函数出发查属性时各走哪条链。下方的虚线把构造时读到的 `ReportService.prototype` 接到实例的 `[[Prototype]]`，两边指向同一个对象。原型无法直接采用时的回退规则见 [new 怎样选原型？](construction-and-new.md#原型取自%20newTarget.prototype)*

两种关系分开后，修改原型的后果就能推出来：

- **在原型对象上增改方法**：所有能沿链查到它的实例立刻看到变化；实例若有同名自有属性，查找在实例处停下，原型方法被遮蔽。
- **把函数的 `prototype` 换成另一个对象**：已创建的实例仍连着旧原型，之后 `new` 出的实例才采用新对象。下面的新原型是字面量，查找 `constructor` 会越过它，到 `Object.prototype` 上取到 `Object`。

~~~javascript
function Service() {}
const before = new Service();
const oldPrototype = Service.prototype;
Service.prototype = { format() { return "new"; } };
const after = new Service();

Object.getPrototypeOf(before) === oldPrototype;      // true：旧实例不迁移
Object.getPrototypeOf(after) === Service.prototype;  // true
before.constructor === Service;                      // true
after.constructor === Object;                       // true：沿新原型继续查找
~~~

`class` 语法沿用同一套布局：公开实例字段在每个新实例上创建自有属性；公开的非静态方法和访问器放在类的 `prototype` 上；`static` 成员是构造函数自身的属性。

~~~javascript
class User {
  label = "member";
  get displayLabel() { return this.label; }
  greet() { return "Hi"; }
  static category = "account";
}

const user = new User();
Object.hasOwn(user, "label");                               // true：实例字段
Object.hasOwn(user, "greet");                               // false：方法在原型上
Object.hasOwn(Object.getPrototypeOf(user), "displayLabel"); // true
Object.hasOwn(User, "category");                            // true：静态属性
~~~

是否能 `new` 要看函数的构造能力。哪些函数能构造、目标怎样选定，见 [new 一个对象时发生了什么？](construction-and-new.md)

## 描述符的字段、默认值与切换

查找只决定找到哪个属性。只要存一个可改的普通字段，字面量或赋值就够了。缓存中的标识符若需要禁止覆盖，普通赋值建出的字段仍可写。用 `Object.defineProperty` 可指定哪些操作被允许，同时要留意新建和修改已有属性时默认标记不同。

| 字段 | 属于 | 作用 |
|---|---|---|
| `value`、`writable` | 数据描述符 | 保存的值；普通赋值能否改它 |
| `get`、`set` | 访问器描述符 | 读取、写入时调用的函数；未提供的相当于 `undefined` |
| `enumerable` | 两类共有 | 是否出现在 `Object.keys`、`for...in` 等枚举里 |
| `configurable` | 两类共有 | 能否删除、切换属性类型或重新配置描述符 |

默认值取决于创建方式：对象字面量和普通赋值创建的数据属性，三个标记（`writable`、`enumerable`、`configurable`）都是 `true`；用 `Object.defineProperty` 新建属性时，没给出的标记都是 `false`。

更新已有属性时，没给出的同类字段保持原值。在数据属性和访问器属性之间切换要求属性可配置；切换时旧类型专有的字段被去掉，新类型专有的字段按默认值补齐，共有的 `enumerable`、`configurable` 没给出就保持原值：

~~~javascript
const demo = {};
Object.defineProperty(demo, "item", {
  value: 1, writable: true, enumerable: true, configurable: true,
});

Object.defineProperty(demo, "item", { value: 2 });
Object.getOwnPropertyDescriptor(demo, "item");
// { value: 2, writable: true, enumerable: true, configurable: true }：只改了 value

Object.defineProperty(demo, "item", { get() { return 3; } });
Object.getOwnPropertyDescriptor(demo, "item");
// { get, set: undefined, enumerable: true, configurable: true }：value、writable 被去掉

Object.defineProperty(demo, "item", { value: 4 });
Object.getOwnPropertyDescriptor(demo, "item");
// { value: 4, writable: false, enumerable: true, configurable: true }：
// 切回数据属性，新补的 writable 取默认值 false

Object.defineProperty(demo, "fresh", { value: 1 });
Object.getOwnPropertyDescriptor(demo, "fresh");
// { value: 1, writable: false, enumerable: false, configurable: false }
~~~

不可配置的数据属性如果仍可写，可以更新值，也可以把 `writable` 从 `true` 改成 `false`。下一节用查到的描述符来决定普通赋值的结果。

## 赋值的三种结局

赋值 `object.key = value` 和读取一样沿原型链找同名属性，但找到之后的处理不同：

1. **找到 setter**：以最初被赋值的对象为 `this` 调用它。setter 自己决定改哪份状态，所以“给属性赋值”不一定等于“写同名字段”。
2. **没找到，或找到的是可写的数据属性**：在被赋值的对象自身新建（或更新）一个数据属性，原型上的同名属性不变。对象不可扩展时，新建会失败。
3. **找到不可写的数据属性，或找到没有 setter 的访问器**：赋值失败。这两种描述符即使来自原型，也会挡住在接收者上新建同名属性的写入。

前面给 `guestProfile.name` 赋值，外层命中结局 1，调用继承来的 setter。setter 中的 `this._name = value` 是一次新的赋值，命中原型上的可写数据属性，按结局 2 在 `guestProfile` 创建自己的 `_name`。

~~~javascript
const defaults = { mode: "shared" };
const localSettings = Object.create(defaults);
localSettings.mode = "local"; // 结局 2

[defaults.mode, localSettings.mode, Object.hasOwn(localSettings, "mode")];
// ["shared", "local", true]

const lockedDefaults = {};
Object.defineProperty(lockedDefaults, "mode", { value: "fixed" }); // 默认不可写
const lockedSettings = Object.create(lockedDefaults);
Reflect.set(lockedSettings, "mode", "changed"); // false：结局 3
lockedSettings.mode;                            // "fixed"
~~~

写入被拒绝时，strict mode (严格模式)中的普通赋值抛 `TypeError`，非严格代码静默失败。`Reflect.set` 以布尔值报告这类写入是否成功。

结局 2 产生的自有属性会遮住原型上的同名属性；删除它后，查找重新落回原型。下面用同一个 `value` 比较三处存放位置。`new` 运行函数体时，`Example.value = ...` 改写函数自身，`this.value = ...` 则在新实例写入。实例的原型链经过 `Example.prototype`，因此删除自有属性后取到的是返回 `3` 的原型方法。

~~~javascript
function Example() {
  Example.value = function () { return 1; };
  this.value = function () { return 2; };
}
Example.prototype.value = function () { return 3; };
Example.value = function () { return 4; };

Example.value();   // 4
const instance = new Example();
instance.value();  // 2：实例自有属性遮住原型方法
delete instance.value;
instance.value();  // 3：遮蔽属性删掉后，查找回到原型
Example.value();   // 1：构造函数体改写了函数对象自己的静态属性
~~~

## 列举与复制属性：keys、entries、assign 与展开

已知要读哪几个键时，逐个读取即可。要遍历一条记录的字段，直接用 `for...in` 还可能读到原型上可枚举的 `kind`，每次都要筛自有键。常用对象 API 把筛选规则放在方法里，可按是否需要值、Symbol 或不可枚举字段来选。

- `Object.keys`、`Object.values`、`Object.entries` 选同一批属性：自有、可枚举、字符串键，不含 Symbol 键。`keys` 只列键；`values`、`entries` 要读值，可能触发 getter。
- `for...in` 还会遍历继承来的可枚举字符串键，不适合遍历对象数据或数组。
- 要 Symbol 键用 `Object.getOwnPropertySymbols`，要全部自有键用 `Reflect.ownKeys`。

普通对象的自有键按三组排列。array index (数组索引，即 0 到 2³² − 2 所对应的规范整数字符串)先按数值升序排列，接着是按创建顺序排列的其他字符串键，最后是按创建顺序排列的 Symbol 键。`Object.keys` 只从前两组取可枚举的键。`Proxy` 和特殊对象的顺序可能不同。

~~~javascript
const record = { name: "Ada", age: 36 };
Object.entries(record); // [["name", "Ada"], ["age", 36]]

const keyOrder = {};
keyOrder.z = "created first";
keyOrder["4294967296"] = "2^32，不是数组索引";
keyOrder["4294967295"] = "2^32 − 1，比最大数组索引大 1";
keyOrder["10"] = "index";
keyOrder["2"] = "index";
Object.keys(keyOrder);
// ["2", "10", "z", "4294967296", "4294967295"]
~~~

`"2"` 和 `"10"` 是数组索引，按数值排在最前；其余三个键按创建顺序排列，`"4294967296"` 和 `"4294967295"` 虽然像数字，却超出了数组索引范围。

如果要把新设置写回现有对象，并让持有该对象的代码看到变化，可以赋值或用 `Object.assign`。需要保留原配置供其他调用方使用时，直接写目标就会改到它们持有的那份。对象展开把同一批键写进新对象，两种写法都只复制一层：

- `Object.assign(target, ...sources)` 把各来源的自有可枚举属性（字符串键和 Symbol 键）赋值到已有的 `target` 上，修改并返回 `target`；后面的来源覆盖前面的。读取来源可能触发 getter，写入 `target` 走普通赋值，可能触发 setter。
- 对象展开 `{ ...source }` 同样会读取来源并触发 getter。它把读到的值直接定义成新对象的数据属性，因此避开了目标上的 setter。

~~~javascript
const target = { a: 1, b: 2 };
Object.assign(target, { b: 3, c: 4 }); // target 变为 { a: 1, b: 3, c: 4 }

const withSetter = { set retries(value) { console.log("setter", value); } };
Object.assign(withSetter, { retries: 4 }); // 打印 "setter 4"
const spread = { ...{ retries: 2 }, ...{ retries: 4 } };
// spread 是新对象，retries 是值为 4 的数据属性
~~~

嵌套对象仍然共享：`{ ...first }.owner === first.owner` 为 `true`。数组的复制方式和对象图的隔离，见[复制一个对象到底复制了什么？](copying-and-object-graphs.md)。

## 缺失属性：可选链、空值合并与解构默认值

回到案例的零金额和空位。直接读 `report.profile.name` 会因 `profile` 是 `null` 而抛错。只有一层缺失、或不同层要显示不同提示时，可以明写 `if`。多层都允许空值且用同一个回退时，每层都要重复检查。optional chaining (可选链)`?.` 把检查放到读取处，左侧为 `null` 或 `undefined` 时返回 `undefined`，其余值照常读取。根变量未声明仍抛 `ReferenceError`，括号截断链后也要重新检查括号外的访问。

~~~javascript
report.profile?.name;   // undefined
// report?.profile.name // TypeError：report 存在，后面的 .name 遇到 null 没有保护
report.rows[0]?.amount; // 0：合法的零值
report.rows[1]?.amount; // undefined：空位

(0)?.toFixed(0);        // "0"：0 不是 null/undefined
const key = "amount";
first?.[key];           // 0
const maybeCall = undefined;
maybeCall?.();          // undefined

const user = null;
user?.profile?.name;    // undefined
// (user?.profile).name // TypeError：括号结束了短路
// undeclaredUser?.name // ReferenceError：根标识符不存在
~~~

先用 `?.` 安全地读值，再决定哪些值该回退。`rows[1]` 读到的是 `undefined`，所以 `?.amount` 短路也得到 `undefined`。nullish coalescing (空值合并) `??` 只在左侧为 `null` 或 `undefined` 时取右侧。以下用 `100` 作为合成默认值，方便看出 `||` 还会替换索引 `0` 上有效的零金额。`??` 与 `||` 或 `&&` 混用时必须加括号。

~~~javascript
report.rows[0].amount ?? 100;  // 0：保留零金额
report.rows[0].amount || 100;  // 100：零被当成缺失
report.rows[1]?.amount ?? 100; // 100：空位读出 undefined
~~~

destructuring (解构)的默认值只在读到 `undefined` 时生效，不会覆盖 `0`、`false`、空字符串或 `null`。对象的剩余项 `...rest` 收集余下的自有可枚举属性，只复制一层。数组解构按迭代器逐个取值，模式里留空的位置也会消耗一个值。

~~~javascript
const { amount: firstAmount = 100, owner: firstOwner, ...rowFields } = first;
firstAmount;                 // 0
firstOwner === first.owner;  // true
rowFields;                   // { id: "r-104" }：浅层新对象

const { profile = { name: "Guest" } } = report;
profile;                     // null：默认值只处理 undefined

const [firstRow, , ...tail] = rows;
firstRow === first;          // true
tail[0] === retry;           // true：rest 收集剩余项，形成新数组
Object.hasOwn(rows, 1);      // false：索引 1 没有自有属性
1 in rows;                   // false：本例原型链上也没有索引 1
~~~

要区分“空位”和“存了 `undefined` 的元素”，不能只看读取结果：`Object.hasOwn` 只看自有索引，`in` 还会查原型链。空位在各数组方法里的表现，见[数组、Map、Set 和普通对象怎样选，空位和去重有哪些坑？](arrays-maps-and-sets.md#空位：没有元素、存了%20undefined%20与读出%20undefined)。

> [!info] Lodash 实例：`_.get` 的默认值只对 `undefined` 生效（Lodash 4.18.1，2026-11-26 复跑）
> 路径固定时用可选链即可。表格列配置若把路径写成字符串 `"owner.name"`，就需要逐段查找，`row[path]` 只会找名为 `"owner.name"` 的单个键。已有 Lodash 时可用 `_.get(object, path, defaultValue)`，仍须确认默认值何时生效：只有读到 `undefined` 才回退，明确返回的 `null` 原样保留。
>
> ~~~javascript
> const missingOwner = { owner: {} };
> const emptyOwner = { owner: { name: null } };
>
> _.get(missingOwner, "owner.name", "Unknown"); // "Unknown"
> _.get(emptyOwner, "owner.name", "Unknown");   // null
> emptyOwner.owner?.name ?? "Unknown";          // "Unknown"：null 也触发回退
> ~~~
>
> 当“负责人字段没返回”和“明确没有负责人”要显示不同文案时，这个差异就有意义。路径固定时，原生可选链加显式回退通常更直接；只有业务也把 `null` 当缺失，才用 `??` 统一回退。

## 没有原型的字典与对象形状

键是固定字段时，普通对象即可。若把未知字符串当字典键，直接查 `"toString" in bag` 会在普通空对象上返回真，调用方得每次用自有键检查。`Object.create(null)` 创建无原型的字典，查找只看自己的键。

~~~javascript
const bag = Object.create(null);
bag.toString;        // undefined
"toString" in bag;   // false
~~~

代价是不能直接调用这些常用方法，需要时用 `Object.hasOwn` 这类静态函数。去掉原型不改变键转换规则：`bag[123]` 和 `bag["123"]` 仍是同一个属性。

> [!info] V8 实例：hidden class
> 上面的字典讨论的是程序能看到的属性查找规则。V8 内部还可以为布局相同的行复用位置：快速属性用 hidden class (隐藏类)记录布局，访问点便能用已知位置取 `row.amount`。属性频繁增删时，V8 也可转用适合动态修改的字典。是否值得为布局稳定改代码，要以当前场景的测量为依据。

## 属性值拼进文本：带标签模板不会净化

`format` 最后把 `row.label` 拼成展示文字。普通 template literal (模板字面量)可以直接得到字符串。如果另一段代码要对插入的标题值单独处理，拼完后就找不到它原先的边界。tagged template (带标签模板)把固定文本和插入值分开交给标签函数。下例的 `${untrusted}` 前面是 `"label: "`，后面没有文本，所以第二个固定片段是空字符串。

~~~javascript
function capture(strings, ...values) {
  return { strings: [...strings], values };
}

const untrusted = "<b>user text</b>";
capture`label: ${untrusted}`;
// { strings: ["label: ", ""], values: ["<b>user text</b>"] }
~~~

标签函数可以做格式化或转义，但“用了标签”本身不让插入的用户输入变安全；转义规则要按输出上下文（HTML 文本、属性、URL）选择。报表文本进入 DOM 时的上下文边界见[不可信报表标题怎样安全显示？](../../engineering-foundations/services/sessions-and-browser-boundaries.md#不可信报表标题怎样安全显示？)。

## 属性规则定下后：集合该怎样选

报表服务已经能让实例保存前缀并共用 `format`。紧接着的两条支线先看 [new 怎样把实例接到共享原型](construction-and-new.md)，再看 [Proxy 怎样拦截这些读写和构造操作](proxy-and-reflect.md)。

回到行数据时，还有两个现象待解决。`dictionary[first]` 和 `dictionary[retry]` 落到同一个键，`rows[1]` 读到的 `undefined` 也区分不了空位和存进去的值。两者都影响 [集合、去重和遍历的选择](arrays-maps-and-sets.md)。

> [!info]- 来源
> - 属性键只能是字符串或 Symbol，`ToPropertyKey` 先以 string hint 执行 `ToPrimitive`（含 `OrdinaryToPrimitive`）再保留 Symbol 或转字符串（“属性键只有字符串和 Symbol”）：[ECMAScript 2026 §7.1.1 ToPrimitive、§7.1.1.1 OrdinaryToPrimitive、§7.1.19 ToPropertyKey](https://tc39.es/ecma262/2026/multipage/abstract-operations.html#sec-topropertykey)，访问于 2026-11-12。
> - 读取沿原型链查找并把原接收者传给 getter（“读取”“访问器以最初的接收者为 this”）：[ECMAScript 2026 §10.1.8.1 OrdinaryGet](https://tc39.es/ecma262/2026/multipage/ordinary-and-exotic-objects-behaviours.html#sec-ordinaryget)；Symbol 自有键：[§20.1.2.11 Object.getOwnPropertySymbols](https://tc39.es/ecma262/2026/multipage/fundamental-objects.html#sec-object.getownpropertysymbols)；`__proto__` 为遗留可选特性：[§20.1.3.8 Object.prototype.\_\_proto\_\_](https://tc39.es/ecma262/2026/multipage/fundamental-objects.html#sec-object.prototype.__proto__)。
> - 普通构造器按 `prototype` 属性选择新实例原型、非对象时回退到构造器所在 realm 的内建原型（“实例状态放实例”）：[ECMAScript 2026 §10.1.14 GetPrototypeFromConstructor](https://tc39.es/ecma262/2026/multipage/ordinary-and-exotic-objects-behaviours.html#sec-getprototypefromconstructor)；类字段、方法与静态成员的创建位置：[§15.7 Class Definitions](https://tc39.es/ecma262/2026/multipage/ecmascript-language-functions-and-classes.html#sec-class-definitions)。
> - 描述符字段、`Object.defineProperty` 的默认值与切换规则（“描述符的字段、默认值与切换”）：[ECMAScript 2026 §20.1.2.4 Object.defineProperty](https://tc39.es/ecma262/2026/multipage/fundamental-objects.html#sec-object.defineproperty)、[§10.1.6.3 ValidateAndApplyPropertyDescriptor](https://tc39.es/ecma262/2026/multipage/ordinary-and-exotic-objects-behaviours.html#sec-validateandapplypropertydescriptor)。
> - 赋值沿链判断 setter、可写数据属性或拒绝（“赋值的三种结局”）：[ECMAScript 2026 §10.1.9.1 OrdinarySet](https://tc39.es/ecma262/2026/multipage/ordinary-and-exotic-objects-behaviours.html#sec-ordinaryset)、[§10.1.9.2 OrdinarySetWithOwnDescriptor](https://tc39.es/ecma262/2026/multipage/ordinary-and-exotic-objects-behaviours.html#sec-ordinarysetwithowndescriptor)。
> - `Object.keys`/`values`/`entries`、`Object.assign`、`Object.hasOwn` 的属性范围与普通对象键顺序（“列举与复制属性”）：[ECMAScript 2026 §20.1.2 Properties of the Object Constructor](https://tc39.es/ecma262/2026/multipage/fundamental-objects.html)（含 §20.1.2.14 Object.hasOwn、§20.1.2.19 Object.keys）、[§10.1.11.1 OrdinaryOwnPropertyKeys](https://tc39.es/ecma262/2026/multipage/ordinary-and-exotic-objects-behaviours.html#sec-ordinaryownpropertykeys)。
> - 自有属性检查的旧写法与引入静态函数的动机见 [TC39 Accessible `Object.prototype.hasOwnProperty` 提案](https://github.com/tc39/proposal-accessible-object-hasownproperty#motivation)。
> - 可选链与空值合并的短路条件和优先级（“缺失属性”）：[ECMAScript 2026 §13.3.9 Optional Chains](https://tc39.es/ecma262/2026/multipage/ecmascript-language-expressions.html#sec-optional-chains)、[§13.13 Binary Logical Operators](https://tc39.es/ecma262/2026/multipage/ecmascript-language-expressions.html#sec-binary-logical-operators)；解构默认值、剩余项与迭代读取：[§14.3.3 Destructuring Binding Patterns](https://tc39.es/ecma262/2026/multipage/ecmascript-language-statements-and-declarations.html#sec-destructuring-binding-patterns)、[§23.1.3.38 Array.prototype.values](https://tc39.es/ecma262/2026/multipage/indexed-collections.html#sec-array.prototype.values)，访问于 2026-11-12。
> - Lodash `_.get` 只在结果为 `undefined` 时采用默认值（Lodash 实例 callout）：[Lodash 4.18.1 API 文档 `_.get`](https://github.com/lodash/lodash/blob/4.18.1/doc/README.md)，原稿核验 2026-11-12；本轮用 npm 上的 lodash 4.18.1 复跑，2026-11-26。
> - V8 hidden class 与属性访问优化（V8 实例 callout）：[V8 blog — Fast properties in V8](https://v8.dev/blog/fast-properties)。
> - 带标签模板调用参数的组成（“带标签模板不会净化”）：[ECMAScript 2026 §13.3.11 Tagged Templates](https://tc39.es/ecma262/2026/multipage/ecmascript-language-expressions.html#sec-tagged-templates)。
> - 本章示例在 Node.js v26.13.1 / V8 14.6.202.34-node.40 复跑，2026-11-26；原稿在 Node.js v26.13.0 下核对于 2026-11-12。
