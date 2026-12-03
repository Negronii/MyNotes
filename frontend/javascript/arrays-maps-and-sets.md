# 数组、Map、Set 和普通对象怎样选，空位和去重有哪些坑？

报表页要合并同一行的两次响应，也要为具体的行对象记下选中状态。两处都在说“同一行”，前者按业务 `id`，后者按对象身份。先从这两个需求选集合，再检验数组的空位怎样影响查找、删除和排序。

## 案例：重复的行与缺失的位置

取回值和对象两章的行数据。

~~~javascript
const owner = { id: "u-17", name: "Ada" };
const first = { id: "r-104", amount: 0, owner };
const retry = { id: "r-104", amount: 120, owner: { id: "u-17", name: "Ada" } };
const rows = [first, , retry]; // 索引 1 是空位
~~~

`rows` 用同一条 May 行的两次响应测试去重，中间的空位用来观察数组方法。按日期重排行则需要至少两条不同的行。那里会用下面这份 `records`，它保存 May 和 April 的日期与标题。

~~~javascript
const records = [
  { id: "r-104", date: "2026-05-01", label: "May report" },
  { id: "r-103", date: "2026-04-01", label: "April report" },
];
~~~

## 选结构前先问三件事

1. **“相同”指什么？** 按值、按对象身份，还是按某个业务字段（如 `id`）？
2. **键是什么类型？** 只有字符串，还是数字、对象也要作键并保持区分？
3. **要不要按位置或插入顺序访问？** 是否允许重复项？

| 结构 | 适合的数据 | 键、成员与顺序 |
|---|---|---|
| `Array` (数组) | 有位置、允许重复、按索引访问的数据 | 每个位置独立，相同的值可以重复出现 |
| `Map` (映射) | 任意类型键的键值对、以对象身份作键、需要 `size` 或直接遍历 | 键按 SameValueZero 匹配；按首次插入顺序遍历 |
| `Set` (集合) | 唯一成员、频繁的成员查询 | 成员按 SameValueZero 去重；按插入顺序遍历 |
| 普通对象 | 字段固定的记录；键本来就是字符串或 Symbol 的字典 | 其他键先转成字符串；默认继承 `Object.prototype` 的属性 |

SameValueZero 是三种相等规则之一：`NaN` 等于自身，`+0` 与 `-0` 相同，对象只比身份，规则对照见[JavaScript 的值有哪些类型，“相等”又有几种？](values-types-and-equality.md#三种相等规则：===、Object.is%20与%20SameValueZero)。

页面要按 `id` 每行只留一条，可以用以 `id` 为键的 `Map`。给某个具体行对象记选中状态时，则直接用对象作键。原来的 `rows` 还保留了输入顺序和空位，先看它在遍历时会交出什么。

## 空位：没有元素、存了 undefined 与读出 undefined

比较 `[,]` 和 `[undefined]`。两者直接读索引 `0` 通常都得到 `undefined`，但前者的索引 `0` 没有自有属性，这叫 hole (空位)，后者在该位置存了值。看结构用 `Object.hasOwn`，沿原型链检查有没有这个键用 `in`，直接读取则只得到值。

预测一个方法是否处理空位，先看它访问索引前是否检查键的存在。

- **先检查再访问**：`map`、`filter`、`forEach`、`some`、`every`、`reduce` 等先用 `HasProperty` 检查索引是否存在，不存在就跳过。`HasProperty` 也查原型链，原型上若有同一索引，就会访问那个继承值。
- **直接按索引读或走迭代器**：`find` 系列、`for...of`、数组展开、`Array.from` 逐个读取索引，空位读成 `undefined`（原型链提供该索引时读到继承值）。

下表按没有继承索引属性的普通数组描述：

| 操作 | 遇到空位 | 改原数组？ |
|---|---|---|
| `map` | 跳过回调，结果对应位置仍是空位 | 否 |
| `filter` | 跳过，结果只含通过的现存值 | 否 |
| `forEach`、`some`、`every`、`reduce` | 不调用回调；`reduce` 无初始值且没有现存项时抛 `TypeError` | 否 |
| `find`、`findIndex`、`findLast`、`findLastIndex` | 按方向读取，空位以 `undefined` 传给回调，命中即停 | 否 |
| `indexOf`、`includes` | `indexOf` 跳过空位，`includes` 将空位读成 `undefined` 再比较 | 否 |
| `for...of`、展开、`Array.from` | 迭代时交出 `undefined`，展开和 `Array.from` 将它写进稠密数组 | 否 |
| `flat` | 被展平层级中的空位不写入结果 | 否 |
| `sort`、`reverse`、`splice` | 原地操作，稀疏结构可能改变 | 是 |
| `toSorted`、`toReversed`、`toSpliced`、`with` | 生成副本，空位写成显式 `undefined` | 否 |

下面用 `[, "x"]` 单独观察空位。它只含两个位置，先看空位 `0`，再看各操作交出什么。

~~~javascript
const sparse = [, "x"];

Object.hasOwn(sparse, 0);   // false：索引 0 没有自有属性
0 in sparse;                // false：原型链上也没有
sparse[0];                  // undefined
sparse.map(value => value); // [ <1 empty item>, "x" ]
sparse.filter(() => true);  // ["x"]

const visited = [];
sparse.find((value, index) => {
  visited.push(index);
  return value === undefined;
});
visited;                    // [0]：空位读成 undefined 后命中，find 随即停止

[...sparse];                // [undefined, "x"]
Object.keys(sparse);        // ["1"]
~~~

原型链能“补上”空位。下面第一段让原型提供索引 0；第二段对比 `for...in` 和 `for...of`：`for...in` 枚举可枚举的字符串属性名，会带上自定义属性和继承属性；`for...of` 按位置读值，遍历数组应该用它。

~~~javascript
const inheritedPrototype = Object.create(Array.prototype);
inheritedPrototype[0] = "from prototype";
const holeWithInheritedIndex = new Array(1);
Object.setPrototypeOf(holeWithInheritedIndex, inheritedPrototype);
Object.hasOwn(holeWithInheritedIndex, 0);   // false：仍没有自有索引 0
0 in holeWithInheritedIndex;                // true：原型链提供了它
holeWithInheritedIndex.map(value => value); // ["from prototype"]

const enumerableArray = [10, 20];
enumerableArray.note = "custom property";
const extraProperties = Object.create(Array.prototype);
extraProperties.label = "inherited property";
Object.setPrototypeOf(enumerableArray, extraProperties);

const keys = [];
for (const key in enumerableArray) keys.push(key);
keys;   // ["0", "1", "note", "label"]

const values = [];
for (const value of enumerableArray) values.push(value);
values; // [10, 20]
~~~

`some` 遇到第一个符合条件的元素就返回 `true`，`every` 遇到第一个不符合的元素就返回 `false`。一项都没访问到时，前者找不到匹配，后者也找不到反例。若业务要求“至少实际访问到一项，而且都满足”，可以先用 `some(() => true)` 检查是否有可访问的项。长度大于 `0` 的稀疏数组也可能全是空位。

~~~javascript
[].some(() => true);             // false
[].every(() => false);           // true
new Array(2).every(() => false); // true：两个空位都被跳过
~~~

## 去重先定义“相同”

对原始值，`Set` 按 SameValueZero 去重并保留首次出现的顺序；对象按身份去重：

~~~javascript
[...new Set([1, 1, NaN, NaN, -0, +0])];      // [1, NaN, 0]
[...new Set([{ id: 1 }, { id: 1 }])].length; // 2：两个对象
~~~

常见的 `filter` + `indexOf` 写法不等价：`indexOf` 用 `===`，`indexOf(NaN)` 永远返回 `-1`，所以每个 `NaN` 都被滤掉；`filter` 还会跳过空位。

~~~javascript
const values = [NaN, NaN, 1, 1];
values.filter((value, index) => values.indexOf(value) === index); // [1]
[...new Set(values)];                                             // [NaN, 1]
~~~

回到案例，`Set` 按对象身份会留下 `first` 和 `retry`。要按 `id` 判重，可以让两次写入用同一个键。`forEach` 在索引 `0` 写入 `"r-104" → first`，跳过索引 `1`，在索引 `2` 把这个键的值换成 `retry`，所以最后只取出金额 `120` 的那份响应。

~~~javascript
function uniqueById(items) {
  const byId = new Map();
  items.forEach(item => byId.set(item.id, item)); // forEach 跳过空位
  return [...byId.values()];
}

uniqueById(rows); // [retry]：保留最后一次写入
~~~

“同 `id` 保留最后一条”是本例的业务策略（重试结果更新），不是 `Map` 推断出来的对象相等。若要按版本号或时间决定哪条更新，必须先比较再决定是否 `set`。输入里若可能有显式 `undefined`，`forEach` 不会跳过它，要在边界另行校验。

结果允许改变顺序、重复项能按同一个比较规则排在一起时，还可以先排序副本，再遍历相邻的项。这个例子要保留每组第一项。按 `id` 比较时，两条 `r-104` 得到 `0`，稳定排序会维持它们的先后，所以留下金额 `0` 的 `first`。这里保留哪一项取决于应用的去重策略。

~~~javascript
function uniqueSorted(items, compare, same) {
  const result = [];
  const presentItems = items.filter(() => true); // 跳过空位，得到稠密副本
  for (const item of presentItems.sort(compare)) {
    if (result.length === 0 || !same(result[result.length - 1], item)) {
      result.push(item);
    }
  }
  return result;
}

const compareId = (left, right) =>
  left.id === right.id ? 0 : left.id < right.id ? -1 : 1;
const sameId = (left, right) => left.id === right.id;

uniqueSorted(rows, compareId, sameId).map(item => item.amount); // [0]
uniqueById(rows).map(item => item.amount);                      // [120]
~~~

`compare` 必须把所有算作重复的项排到一起，`same` 必须和 `compare` 认定同一批项相等。`filter` 已生成副本，`sort` 只重排这个副本，`items` 不受影响。函数假设每个现存元素都是记录、没有显式 `undefined`，外部输入不满足时先校验。需要保持原始出现顺序时，用 `Set` 或 `Map`，不要用排序去重。

## 删除匹配项：返回副本还是原地修改

原数组还要给别人用时，用 `filter` 返回新数组。排除值不多时直接 `includes`；排除列表大时先建 `Set`。`includes` 和 `Set.has` 都按 SameValueZero 比较：

~~~javascript
const removeWithFilter = (items, ...excluded) =>
  items.filter(item => !excluded.includes(item));

const removeWithSet = (items, ...excluded) => {
  const removed = new Set(excluded);
  return items.filter(item => !removed.has(item));
};

removeWithFilter([1, 2, 1, 3], 1); // [2, 3]
removeWithSet([NaN, 1, NaN], NaN); // [1]
~~~

长度为 n 的输入、m 个排除值时，第一种至多做 n×m 次比较；第二种建一次 `Set`，再逐项查询。规范只要求 `Set` 的平均访问时间相对集合大小是次线性的，不规定具体常数。按记录的业务 id 删除时，先从记录取出 id 再比较，不要拿一个“字段相同”的新对象去匹配。

调用方明确要求原地修改时，用 `splice`。例如从 `[1, 1, 2, 3]` 删除所有的 `1`，删掉索引 `0` 之后，第二个 `1` 移到了同一个位置。下一轮仍检查索引 `0`，连续命中的项才能都被删掉。

~~~javascript
function removeInPlace(items, ...excluded) {
  let index = 0;
  while (index < items.length) {
    if (excluded.includes(items[index])) items.splice(index, 1);
    else index += 1;
  }
  return items;
}

const mutable = [1, 1, 2, 3];
removeInPlace(mutable, 1); // mutable 变为 [2, 3]
~~~

每次 `splice` 都要移动后面的元素，大量删除时总成本可能接近平方级；批量删除时，先构造结果数组，或用双指针一次线性压缩。

稀疏数组上两种写法结果不同：`filter` 根本不为空位调用回调；按索引的循环把空位读成 `undefined`，排除列表里若有 `undefined`，空位也会被当成命中删掉。

~~~javascript
[, 1].filter(value => value !== 1);  // []：空位被跳过
removeInPlace([, 1], 1).length;      // 1：删掉 1，空位仍在
removeInPlace([, 1], undefined);     // [1]：空位读成 undefined，被删除
~~~

## 回调参数：map(parseInt) 为什么得到 NaN

`map`、`filter` 的回调都收到 `(value, index, array)` 三个参数。把 `parseInt` 直接传给 `map`，索引就被当成第二个参数 `radix` (进制)：`parseInt("1", 0)` 的进制 0 表示按默认规则，得到 `1`；`parseInt("2", 1)` 的进制 1 无效，得到 `NaN`；`parseInt("3", 2)` 里 `"3"` 不是二进制数字，也是 `NaN`。

~~~javascript
["1", "2", "3"].map(parseInt);                   // [1, NaN, NaN]
["1", "2", "3"].map(text => parseInt(text, 10)); // [1, 2, 3]
["1", "2", "3"].map(Number);                     // [1, 2, 3]
~~~

`Number` 只用第一个参数，所以这里不会把索引当成进制。用箭头函数包装 `parseInt` 时，则可以显式选十进制并控制传入哪些实参。这个做法会在[包装函数一章](wrapping-functions.md)用到。

## 从可迭代对象或类数组创建数组

手上已有一份数据、却需要数组方法时，先看能怎样取出它的元素。`Array.from` 优先使用迭代器，也就是逐项取值的接口；数组和 `Set` 都提供它。没有该接口时，`Array.from` 可以按 `length` 和数字索引读取 array-like object (类数组对象)。第二个参数可在取值时做转换。数组展开只走迭代器，所以能展开 `Set`，但不能展开下面只有 `length` 和索引的对象。

~~~javascript
Array.from(rows);                                // [first, undefined, retry]
Array.from(new Set(["paid", "review", "paid"])); // ["paid", "review"]
Array.from({ 0: "r-104", 1: "r-103", length: 2 }); // ["r-104", "r-103"]
Array.from({ length: 3 }, (_, index) => index * 2); // [0, 2, 4]
// [...{ 0: "r-104", length: 1 }];               // TypeError：不可迭代

Array(3);          // 长度为 3、全是空位的数组
Array.of(3);       // [3]：参数本身作为元素
Array.of(1, 2, 3); // [1, 2, 3]
~~~

DOM 查询返回的 `NodeList`、`HTMLCollection` 常用 `Array.from` 转成快照，见[怎样查询和修改 DOM，才拿到并改到预期的节点？](../browser/dom-queries-and-updates.md)；迭代协议本身见[迭代器和生成器怎样按需产出值，提前退出时怎样清理？](iterators-and-generators.md)。`Array.from(string)` 按 Unicode 码点拆分字符串，但用户感知的一个字符可能由多个码点组成，见[文本算法应按码元、码点还是字素簇处理？](../../engineering-foundations/computation/text-units-and-unicode.md)。

## 排序：默认按字符串比较

`sort` 原地排序。不传比较函数时，先把元素转成字符串再按 UTF-16 码元比较，所以数字排序必须传比较函数。`undefined` 一律排到最后，空位排在 `undefined` 之后。

~~~javascript
[1, 11, 2].sort();                        // [1, 11, 2]："11" < "2"
[10, 9, 1].sort();                        // [1, 10, 9]
[1, 11, 2].sort((left, right) => left - right); // [1, 2, 11]
[undefined, 3, , 1].sort();               // [1, 3, undefined, <1 empty item>]
~~~

自 ES2019 起规范要求排序稳定：比较结果相等的元素保持原有相对顺序，前面的 `uniqueSorted` 就依赖这一点。数组只归当前调用者持有时，可以直接 `sort`。若排序后还要让其他调用者读原顺序，主线一的写法是先 `[...records]` 再 `sort`。漏掉复制时，其他调用者也会看见 April 被移到前面。ES2023 的 `toSorted` 把这两步合成一个返回新数组的操作，比较规则相同，行对象仍共享。旧运行时可保留显式复制。

~~~javascript
const oldest = records.toSorted((a, b) => a.date.localeCompare(b.date));
oldest.map(record => record.label); // ["April report", "May report"]
records.map(record => record.label); // ["May report", "April report"]：原数组不变
oldest[0] === records[1];            // true：只是新顺序，行对象仍共享
~~~

`date` 用固定宽度的 `YYYY-MM-DD`，年、月、日按从大到小的单位排列，所以上例可直接比较字符串。当前列表是稠密的。如果要给稀疏数组排序并保留空位，可用 `slice()` 复制后 `sort()`，而 `toSorted()` 会把末尾的空位写成 `undefined`。旧运行时是否支持 `toSorted`，见[新 API 的运行时支持检查](feature-availability.md)。新排序后的行对象为何仍共享，下一章接着讲。50,000 行的排序耗时怎样测，见[从性能指标走到证据](../delivery/performance-metrics-and-diagnosis.md)。

## 展平：flat 与旧写法的空位差异

只有一层、且输入很小的稠密数组，用 `[].concat(...items)` 就能拼接。输入像下例那样有空位或多层时，外层展开会把空位变成 `undefined`，`concat` 又会保留里面的空位，而且一次只展一层。`flat(depth)` 返回展平后的新数组，由调用者选层数，默认一层。它跳过被访问层级中的空位。它只展平数组，不处理 `Set`。`flat(Infinity)` 不检测循环，深度仍要受控。

~~~javascript
const sparseNested = [, [, 1]];
[].concat(...sparseNested);     // [undefined, <1 empty item>, 1]
sparseNested.flat(Infinity);    // [1]
[1, [2, [3]], 4].flat();        // [1, 2, [3], 4]
[1, [2, [3]], 4].flat(Infinity); // [1, 2, 3, 4]
~~~

第一行结果可以拆成两步。`...sparseNested` 先交出两个实参 `undefined` 和 `[, 1]`，然后 `concat` 追加第一个值、拼接第二个数组，保留其中索引 `0` 的空位。`flat(Infinity)` 则在两层都跳过空位，只交出 `1`。

另一种旧写法是递归循环。两层都按索引读取时，两个空位都会变成 `undefined`。嵌套极深时，递归还可能耗尽调用栈。

~~~javascript
function flattenNested(items) {
  const result = [];
  function append(list) {
    for (let index = 0; index < list.length; index += 1) {
      const value = list[index];
      if (Array.isArray(value)) append(value);
      else result.push(value);
    }
  }
  append(items);
  return result;
}

flattenNested([1, [2, [3]], 4]); // [1, 2, 3, 4]
flattenNested([, [, 1]]);        // [undefined, undefined, 1]
~~~

还可以反复执行 `[].concat(...items)`，每轮展平一层，直到没有嵌套数组：

~~~javascript
function flattenByLevels(items) {
  while (items.some(Array.isArray)) items = [].concat(...items);
  return items;
}
~~~

这种写法问题更多：每轮都复制整个数组，展开可能超过实参数量上限（见下一节），空位行为也与 `flat` 不同；输入本来没有嵌套时，它直接返回原数组而不是副本；某个嵌套数组若设了 `Symbol.isConcatSpreadable = false`，`some(Array.isArray)` 仍会发现它，`concat` 却不展开，循环永远不会结束。

展平的层数、空位语义和是否返回新数组都是接口行为，选写法前先定下来。

## 大数组不要展开成实参

`Math.max(...values)` 和 `Math.max.apply(null, values)` 都把每个元素变成一个函数实参。实参数量有引擎上限，数组很大时会抛 `RangeError`。已有的一次 Node.js v26.13.1 实测中，120,000 项的调用通过，150,000 项的调用抛错。用循环累积当前最大值，每次只给 `Math.max` 两个参数；这个版本沿用它的数值转换规则，遇到 `NaN` 会继续传出 `NaN`。

~~~javascript
function maxOfNumbers(values) {
  let max = -Infinity;
  for (const value of values) {
    max = Math.max(max, value);
  }
  return max;
}

maxOfNumbers([]);        // -Infinity
maxOfNumbers([7, NaN]);  // NaN
maxOfNumbers([, 7]);     // NaN：迭代器把空位读成 undefined，转成数字是 NaN
~~~

业务若把空位视为不存在，就改用跳过空位的遍历（`forEach` 或 `reduce`）；空输入返回什么、遇到 `NaN` 怎么办，由调用方决定。`[].concat(...items)`、`push(...items)` 也有同样的上限。

## Map：键按 SameValueZero 匹配，位置按首次插入

`Map` 的键可以是任意值。数字 `7` 和字符串 `"7"` 是两个键；同一个对象作键能查回条目，字段相同但分别创建的对象是两个键。`NaN` 能作键并被查回，`+0` 和 `-0` 是同一个键。更新已有键只替换值，不改变遍历位置；删除后再插入，才移到末尾。

~~~javascript
const byId = new Map();
byId.set(7, { name: "Ada" });
byId.set("7", { name: "Grace" });
byId.get(7);  // { name: "Ada" }
byId.size;    // 2

const firstKey = { id: "r-104" };
const copiedKey = { id: "r-104" };
const byObject = new Map([[firstKey, "selected"], ["next", "another"]]);

byObject.get(copiedKey);          // undefined：字段相同，身份不同
byObject.set(firstKey, "reviewed");
[...byObject.keys()];             // [firstKey, "next"]：更新不移动位置
byObject.delete(firstKey);
byObject.set(firstKey, "reselected");
[...byObject.keys()];             // ["next", firstKey]：删后再插，位于末尾
~~~

常用操作是 `set`、`get`、`has`、`delete`、`clear` 和 `size`。`keys()`、`values()`、`entries()` 分别逐项交出键、值或键值对。`for (const [key, value] of byObject)` 直接取键值对；改用 `forEach` 时，回调顺序是 `(value, key, map)`。

`get(key)` 返回 `undefined` 时，可能是没有这个键，也可能是键存在且存了 `undefined`；要区分就用 `has`：

~~~javascript
const optionalValue = new Map([["cached", undefined]]);
[optionalValue.get("cached"), optionalValue.has("cached")];   // [undefined, true]
[optionalValue.get("missing"), optionalValue.has("missing")]; // [undefined, false]
~~~

上面的去重把 `first.id` 当键。给一个具体的行对象附加状态时，则保留对象本身作键。

~~~javascript
const metadataByRow = new Map([[first, { selected: true }]]);
metadataByRow.get(first).selected; // true
metadataByRow.has(retry);       // false：重试记录是另一个对象
~~~

## Set：成员语义与 ES2025 集合运算

`Set` 保存不重复的成员，按插入顺序遍历；删除后再添加，成员移到末尾。它同样用 SameValueZero 判重：

~~~javascript
const tags = new Set(["js", "runtime", "js"]);
tags.add("language");
[...tags];                                  // ["js", "runtime", "language"]
[...new Set([first.id, retry.id])];         // ["r-104"]：按业务 ID
new Set([first, retry]).size;               // 2：按对象身份
~~~

常用操作是 `add`、`has`、`delete`、`clear` 和 `size`。`keys()` 与 `values()` 产出相同成员；`entries()` 为了和 `Map` 兼容，产出 `[value, value]`；`forEach` 的参数是 `(value, value, set)`。

找出用户启用且当前可用的功能，可以遍历启用集合，用可用集合的 `has` 做过滤。只有一处时，手写过滤也便于固定展示顺序。多处都要做交、差和包含判断时，可以复用 ECMAScript 2025 的集合运算。先看 `intersection` (交)怎样保留两边都有的成员，再看它为什么也接受 `Map`。

运算要写在真正的 `Set` 上。传给它的参数只要能报告规模、判断成员、逐个交出键，就可以作为 set-like object (类 Set 对象)。

- `size`：转成数值后为 `NaN` 抛 `TypeError`，转成整数后为负则抛 `RangeError`；
- `has(value)`：判断成员，不可调用抛 `TypeError`；
- `keys()`：返回带 `next` 方法的迭代器，不可调用抛 `TypeError`。

`Map` 的 `size`、`has` 和 `keys` 正好都以键为单位，所以它可以拿键参与运算。数组缺少 `size` 和 `has`，即使能被 `for...of` 遍历也无法作为这类参数。

~~~javascript
const enabled = new Set(["search", "export"]);
const available = new Set(["search", "export", "admin"]);
[...enabled.intersection(available)]; // ["search", "export"]
enabled.isSubsetOf(available);        // true

const availableByName = new Map([["search", true], ["admin", true]]);
[...enabled.intersection(availableByName)]; // ["search"]：按 Map 的键
~~~

求交还涉及结果顺序。`intersection` 选择较小的一侧来遍历，两侧一样大时遍历接收者。下面让同样的 `"review"` 和 `"export"` 在两侧以相反的顺序出现，分别看两种大小关系下的输出。

~~~javascript
const requestedInOrder = new Set(["review", "export", "search"]);
const supported = new Set(["export", "review"]);
[...requestedInOrder.intersection(supported)]; // ["export", "review"]

const sameSizeRequest = new Set(["review", "export"]);
[...sameSizeRequest.intersection(supported)];  // ["review", "export"]

const arrayAsKeys = {
  size: 2,
  has(value) { return supported.has(value); },
  keys() { return ["export", "review"]; }, // 返回数组，不是迭代器
};
// requestedInOrder.intersection(arrayAsKeys); // TypeError
~~~

`requestedInOrder` 有 3 项，`supported` 有 2 项，算法走参数的 `keys()`，所以 `export` 在前。两个集合都有 2 项时，算法改走接收者的顺序，用参数的 `has` 逐项判断，`review` 在前。`arrayAsKeys` 也报告 `size: 2`，但它的 `keys()` 被调用后交出的是数组，无法直接调用 `next()`，所以抛错。展示顺序若须固定，可以按业务顺序过滤或给结果显式排序。

同一组 API 还包括 `union` (并)、`difference` (差)、`symmetricDifference` (对称差)，以及判断关系的 `isSubsetOf`、`isSupersetOf`、`isDisjointFrom`。

> [!info] 支持情况（MDN，核对于 2026-11-17）
> Set 运算方法自 2024 年 6 月起在主流浏览器当前版本中可用（Chrome 122、Firefox 127、Safari 17）。面向更旧的运行时，先按[用一个新 API 之前，怎样确认运行时真的支持？](feature-availability.md)的方法确认。

## 普通对象作字典

`{ id, amount, owner }` 这样的固定字段用普通对象即可。用它做字典时，[属性键转换](objects-properties-and-prototypes.md#属性键只有字符串和%20Symbol)会让 `123` 和 `"123"` 撞到同一处；[无原型字典](objects-properties-and-prototypes.md#没有原型的字典与对象形状)能避开继承键，仍沿用同样的键转换。如果键恰好是 `"104"`、`"103"` 这类数字形式的 ID，还要看枚举顺序是否符合业务需求。

~~~javascript
const rowsByNumber = { "104": "May report", "103": "April report" };
Object.keys(rowsByNumber); // ["103", "104"]
~~~

两个键都满足[普通对象的数组索引排序规则](objects-properties-and-prototypes.md#列举与复制属性：keys、entries、assign%20与展开)，所以 `103` 在前。处理结果依赖插入顺序时，可用 `Map` 保留先写 `104`、后写 `103` 的顺序。

## 成本与生命周期也是选择条件

规范要求 `Map`、`Set` 和弱集合的平均访问时间相对集合大小是次线性的，但不规定必须用哈希表或做到常数时间。总成本还取决于外围算法：过滤 n 项时若每一项都重建一张同样的查找表，建表成本就付了 n 次。

`Map` 强引用当前条目的键和值，`Set` 强引用当前成员：只要集合可达，这些对象就不会被回收。替换某个键的值后，旧值不再被集合引用；删除条目也会解除引用。为对象记的元数据若不该延长对象的寿命，用 `WeakMap` (弱映射)；它不提供遍历、`size`，也没有确定的清理时间，见[对象什么时候能被回收，弱引用能帮什么、不能帮什么？](memory-reachability-and-weak-references.md)。

## Lodash 实例：先看返回值和是否修改输入

> [!info] 版本
> 本节以 Lodash 4.18.1（2026-04-01 发布）为准，示例在 npm 安装的 4.18.1 上复跑于 2026-11-26。

只按日期排序，原生 `toSorted` 和一个比较函数就够了。若已有 Lodash，还要在日期相同时按 ID 降序，可以用 `_.orderBy(records, ["date", "id"], ["asc", "desc"])` 表达这两个顺位。下面先沿用只有一个排序条件的 `records`，便于和上文的 `toSorted` 比较输入与结果。

`_.orderBy` 按指定字段和方向返回新数组，不改输入；`_.sortBy` 同样返回新数组，只按升序。和 `toSorted` 一样，新数组只是行引用的新顺序：

~~~javascript
const oldest = _.orderBy(records, ["date"], ["asc"]);
oldest.map(record => record.label);  // ["April report", "May report"]
records.map(record => record.label); // ["May report", "April report"]
oldest[0] === records[1];            // true：仍共享 April 行对象
~~~

报表页的排序方式由 URL 的 `sort` 决定。组件拿到完整数据时才适合本地排序；客户端只拿到分页中的一页时，本地排序只排了这一页，得不到正确的整体顺序。排序状态归谁，见[一份界面状态该由谁持有？](../ui-state/state-ownership-and-composition.md)。

常用方法按上文的几个决策查阅。去重看判等，遍历看空位，变换还要看返回的对象是否与输入共享。

| 方法 | 契约 |
|---|---|
| `_.uniq(array)` | 返回保留首次出现顺序的新数组，按 SameValueZero 判等，`_.uniq([1, 1, NaN, NaN, -0, 0])` 为 `[1, NaN, 0]`；只要原生值去重时，`[...new Set(array)]` 同样清楚 |
| `_.compact(array)` | 返回去掉所有假值的新数组，包括 `0`、`false`、`""`、`NaN`；清理指标数组时会删掉合法的 `0`。行对象本身是真值，不会因字段为 `0` 被删 |
| `_.keys(object)` | 普通对象返回自有可枚举字符串键；稀疏数组会把空位也列为索引，`_.keys([, "April"])` 为 `["0", "1"]`，而 `Object.keys` 只给 `["1"]` |
| `_.concat(array, ...values)` | 返回浅拼接的新数组；传入的数组只展开一层，`_.concat([1], [2, [3]], 4)` 为 `[1, 2, [3], 4]` |
| `_.drop(array, n = 1)` | 返回去掉前 `n` 项的新切片 |
| `_.find(collection, predicate, fromIndex = 0)` | 返回第一条匹配项，不返回全部匹配行 |
| `_.each(collection, iteratee)` | 遍历后返回原集合本身；`_.forEach` 是别名，不能当作变换后的新列表 |
| `_.times(n, iteratee)` | 调用 `iteratee` n 次并返回结果数组 |
| `_.uniqueId(prefix)` | 只用当前 Lodash 模块实例里的递增计数器（`row-1`、`row-2`……）；受先前调用影响，跨进程或多份模块不保证唯一，也不是安全令牌。列表行用服务端稳定的 `id` |

路径明确时，原生的可选链、`flat`、`Set`、`toSorted` 或对象展开通常更易读。按方法导入能帮构建器裁剪依赖，但最终包体还受模块格式和构建配置影响，要用生产产物测量，见[构建器怎样把源码变成可部署的文件？](../delivery/build-pipeline-and-bundling.md)。Lodash 的 `_.debounce` 见[怎样包装一个函数而不弄丢参数、this 和结果？](wrapping-functions.md)。

## 选好集合之后：副本里到底有什么

`uniqueById(rows)` 留下的是 `retry` 本身，`toSorted` 也只是重新排列了 `records` 中的行引用。这些结果可以拿来显示，但如果编辑抽屉把其中一行的负责人改掉，列表也可能看到变化。下一章沿对象之间的引用追查 [编辑快照需要复制哪些对象](copying-and-object-graphs.md)。

> [!info]- 来源
> - 数组方法对缺失索引的处理（`HasProperty` 检查、`find` 系列直接读取）、回调参数、`concat`、`flat`、`toSorted` 等副本方法（“空位”“回调参数”“展平”）：[ECMAScript 2026 §23.1.3 Properties of the Array Prototype Object](https://tc39.es/ecma262/2026/multipage/indexed-collections.html)，含 [§23.1.3.2 concat](https://tc39.es/ecma262/2026/multipage/indexed-collections.html#sec-array.prototype.concat)、[§23.1.3.13 flat](https://tc39.es/ecma262/2026/multipage/indexed-collections.html#sec-array.prototype.flat)、[§23.1.3.34 toSorted](https://tc39.es/ecma262/2026/multipage/indexed-collections.html#sec-array.prototype.tosorted)。
> - 排序的默认字符串比较、稳定性、`undefined` 与空位的放置（“排序”）：[ECMAScript 2026 §23.1.3.30 Array.prototype.sort 与 §23.1.3.30.1 SortIndexedProperties](https://tc39.es/ecma262/2026/multipage/indexed-collections.html#sec-array.prototype.sort)。
> - `for...in` 与 `for...of` 的枚举与迭代（“空位”）：[ECMAScript 2026 §14.7.5](https://tc39.es/ecma262/2026/multipage/ecmascript-language-statements-and-declarations.html#sec-for-in-and-for-of-statements)；数组迭代器按索引读取：[§23.1.3.38 Array.prototype.values](https://tc39.es/ecma262/2026/multipage/indexed-collections.html#sec-array.prototype.values)；`Object.hasOwn` 只查自有属性：[§20.1.2.14](https://tc39.es/ecma262/2026/multipage/fundamental-objects.html#sec-object.hasown)，访问于 2026-11-12。
> - `Array.from`、`Array.of`（“从可迭代对象或类数组创建数组”）：[ECMAScript 2026 §23.1.2.1、§23.1.2.4](https://tc39.es/ecma262/2026/multipage/indexed-collections.html#sec-array.from)。
> - `Math.max` 的实参处理（“大数组不要展开成实参”）：[ECMAScript 2026 §21.3.2.25](https://tc39.es/ecma262/2026/multipage/numbers-and-dates.html#sec-math.max)；120,000 / 150,000 元素的阈值为本轮在 Node.js v26.13.1 / V8 14.6.202.34-node.40 实测，2026-11-26。
> - `Map`/`Set` 的键与成员比较、遍历顺序、平均次线性访问要求，以及强集合与弱集合的引用边界（“Map”“Set”“成本与生命周期”）：[ECMAScript 2026 §24.1–24.4 Keyed Collections](https://tc39.es/ecma262/2026/multipage/keyed-collections.html)；[§7.2.10 SameValueZero](https://tc39.es/ecma262/2026/multipage/abstract-operations.html#sec-samevaluezero)。
> - Set 运算与 set-like 参数契约、`intersection` 遍历较小一侧（“Set：成员语义与 ES2025 集合运算”）：[ECMAScript 2025 §24.2.1.2 GetSetRecord、§24.2.4.5–24.2.4.16](https://tc39.es/ecma262/2025/multipage/keyed-collections.html#sec-getsetrecord)、[§24.2.4.9 Set.prototype.intersection](https://tc39.es/ecma262/2025/multipage/keyed-collections.html#sec-set.prototype.intersection)。
> - Set 运算的浏览器支持（Chrome 122、Firefox 127、Safari 17，2024 年 6 月起 Baseline Newly available）：[MDN Set.prototype.intersection](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Set/intersection)，核对于 2026-11-17。
> - 普通对象键顺序与键转换（“普通对象作字典”）：[ECMAScript 2026 §10.1.11.1 OrdinaryOwnPropertyKeys](https://tc39.es/ecma262/2026/multipage/ordinary-and-exotic-objects-behaviours.html#sec-ordinaryownpropertykeys)、[§20.1.2.19 Object.keys](https://tc39.es/ecma262/2026/multipage/fundamental-objects.html#sec-object.keys)、[§7.1.19 ToPropertyKey](https://tc39.es/ecma262/2026/multipage/abstract-operations.html#sec-topropertykey)。
> - Lodash 方法契约（“Lodash 实例”）：[Lodash 4.18.1 release](https://github.com/lodash/lodash/releases/latest)（发布于 2026-04-01）、[Lodash 4.18.1 API 文档](https://github.com/lodash/lodash/blob/4.18.1/doc/README.md)、[稀疏数组键枚举实现](https://github.com/lodash/lodash/blob/4.18.1/lodash.js#L2430)，原稿核验 2026-11-12；本轮复跑 2026-11-26。
> - 本章其余示例在 Node.js v26.13.1 / V8 14.6.202.34-node.40 复跑，2026-11-26；原稿核对环境为 Node.js v26.13.0，2026-11-12。
