# 分区怎样改变快速排序的时间和空间代价？

有序查找从一份排好的数组开始。如果还得自己排序，先看省下的扫描能否抵消这笔开销。以 quicksort (快速排序) 为例，每次选一个 pivot (基准值)，把输入按和它的大小关系分组，之后只需分别排好基准两侧。这个 partition (分区) 会缩小下一轮要排的输入。每轮缩小多少，决定了总共扫描几项以及同时保留多少中间结果。顺序怎样被复用见[有序查找章](ordered-search-and-two-pointers.md)。

例子换成一组独立的小数组 `[5, 2, 4, 1, 3]`：事件页的复合键会让每一步都多出字段比较，看不清分区本身。

## 三路分区：小于、等于、大于各进一个桶

应用代码要把整批数据排好时，先用库的排序接口即可。理解 quicksort 时，可以从一种简单的两路分区开始：选定一个 pivot，把其余项按“小于等于”和“大于”送进两侧，再分别排序。若三项都是 4，去掉 pivot 后另外两项仍全被送到同一侧，相同的值要再分一次。

三路分区把等值项单独收好，两侧各自排完就能按“小、等、大”拼出结果。为看清中间状态，下面每层创建 `lower`、`equal`、`higher` 三个数组。代码接收无空位的数字数组，要求每项都能和 pivot 比出大小或相等。pivot 取当前数组中间下标处的值，大小仍由输入决定。

~~~javascript
function quickSort(values) {
  if (values.length <= 1) return values;
  const pivot = values[Math.floor(values.length / 2)];
  const lower = [];
  const equal = [];
  const higher = [];
  for (const value of values) {
    if (value < pivot) lower.push(value);
    else if (value > pivot) higher.push(value);
    else equal.push(value);
  }
  return [...quickSort(lower), ...equal, ...quickSort(higher)];
}
~~~

长度为 0 或 1 时直接返回原数组；更长时不修改输入，返回拼接出的新数组。

下图从 `[5, 2, 4, 1, 3]` 的中间下标 2 取到 pivot `4`。沿箭头读每轮分出的三个桶，再从基例往上看各层怎样拼出返回值。

~~~mermaid
---
config:
  theme: neutral
  themeVariables:
    fontSize: 16px
  flowchart:
    nodeSpacing: 20
    rankSpacing: 23
    padding: 10
    wrappingWidth: 245
---
flowchart TD
    accTitle: 三路快速排序的分区与拼接
    accDescr: 第一轮以 4 为基准，递归处理 [2, 1, 3] 和 [5]。等值桶直接参与拼接。左侧递归以 1 为基准，再处理 [2, 3]。各层按 lower、equal、higher 拼接。
    A["输入 [5, 2, 4, 1, 3]<br/>pivot = 4<br/>返回时拼接 [1, 2, 3] + [4] + [5]"]
    B["输入 [2, 1, 3]<br/>pivot = 1<br/>返回时拼接 [] + [1] + [2, 3]"]
    C["输入 [2, 3]<br/>pivot = 3<br/>返回时拼接 [2] + [3] + []"]
    A -->|lower| B
    A -->|equal| E4["[4]<br/>直接保留"]:::equal
    A -->|higher| H5["[5]<br/>基例"]:::base
    B -->|lower| L0["[]<br/>基例"]:::base
    B -->|equal| E1["[1]<br/>直接保留"]:::equal
    B -->|higher| C
    C -->|lower| L2["[2]<br/>基例"]:::base
    C -->|equal| E3["[3]<br/>直接保留"]:::equal
    C -->|higher| H0["[]<br/>基例"]:::base
    classDef equal fill:HoneyDew,stroke:SeaGreen
    classDef base fill:WhiteSmoke,stroke:SlateGray
~~~

每个桶按输入的扫描顺序收项。`equal` 至少有 pivot 自己，两侧的输入因此严格变短，最终会到达长度 0 或 1 的基例。代码先递归排完 `lower`，再递归排 `higher`，`equal` 直接参与拼接，最终返回 `[1, 2, 3, 4, 5]`。

## 分区要求输入构成一致的全序

代码把“`<` 和 `>` 都不成立”解释成与 pivot 等值。这个推断要求比较关系一致，每一对数都能判定小于、等于或大于。下面三种输入可以用来检查这个前提。

- **`NaN`**：它与任何值做 `<`、`>` 都得 false，于是被放进 `equal`，混在 pivot 旁边输出；若 pivot 本身恰好是 `NaN`，所有值都进 `equal`，这一层原样输出、不再排序。
- **稀疏数组的空位**：`for...of` 把空位读成 `undefined`，比较时转成 `NaN`，结果同上。
- **混合类型**：数字与字符串等混在一起时会触发隐式转换，各桶不再对应一致的数值顺序。

`±Infinity` 能正常比较；`-0` 和 `+0` 互不小于也互不大于，会进同一个 `equal` 桶。所以这段代码要求输入是没有空位的普通数组，每项都是 `number` 且不是 `NaN`。

## 相等项多时，equal 桶省掉什么

把上述五个不同的值换成 `[4, 4, 4]`，就能单独看到等值桶省下的递归。一趟扫描后 `equal` 装下全部三项，左右两侧都是空输入，拼接即可返回。若值互不相同，`equal` 每轮只装下 pivot，剩余项仍要在两侧继续排。

## 时间：看递推式，不只看递归深度

长度为 n ≥ 2 的一次调用扫描 n 项，每项至多比较两次，分区写进各桶共 n 项，拼接时再把 n 项写进结果。因此，除递归外，这一轮做 Θ(n) 的工作。这个计数把一次数值比较视为常数，也把数组的扩容分摊到追加上。见[首章的成本模型](invariants-and-cost-models.md)。

令 `L`、`E`、`R` 分别为三个桶的长度，`L + E + R = n`。只有 `L` 和 `R` 继续递归，于是

`T(n) = T(L) + T(R) + Θ(n)`

三种情形给出不同结论：

| 分区情形 | 每层合计扫描 | 递归深度 | 总扫描量 |
|---|---|---|---|
| 值互不相同（`E = 1`），两侧大致平分 | 前面有 Θ(log n) 层各扫描 Θ(n) 项 | Θ(log n) | Θ(n log n) |
| 每层至少有固定比例的项进 `equal` | 剩余项按几何级数递减 | O(log n) | Θ(n) |
| 持续偏斜：每层只少一个值 | n, n−1, n−2, … | Θ(n) | Θ(n²) |

第一种情形前几层几乎一直在扫描同一批元素。每个子问题只剔除一个 pivot，直到子问题小到能直接返回，所以总扫描量要乘上层数。第二种情形若每层至少有一半进 `equal`，把有限层的扫描量 n、n/2、n/4、… 加起来，也不会超过 2n。第一层已经要扫 n 项，合起来就是 Θ(n)。全相等时只需这一层。

中间下标并不能防止第三行。合成输入 `[7, 5, 3, 1, 2, 4, 6]` 会让这段实现每次都恰好选中当前最小值：

| 当前输入 | 中点 pivot | 下一轮 higher |
|---|---:|---|
| [7,5,3,1,2,4,6] | 1 | [7,5,3,2,4,6] |
| [7,5,3,2,4,6] | 2 | [7,5,3,4,6] |
| [7,5,3,4,6] | 3 | [7,5,4,6] |
| [7,5,4,6] | 4 | [7,5,6] |
| [7,5,6] | 5 | [7,6] |
| [7,6] | 6 | [7] |

结果依然正确，是 `[1,2,3,4,5,6,7]`；但递推变成 `T(n) = T(n−1) + Θ(n)`，总扫描量 `n + (n−1) + … + 2 = Θ(n²)`，递归深度 Θ(n)。输入很大时，这样的深度还可能超出引擎的调用栈上限。

## 空间：写入总量、峰值和栈深分开算

构造版会在多层调用里反复分配数组。整个运行写过的槽位要逐层相加，峰值则看同一时刻保留了哪些数组。递归先处理完左侧才进入右侧，某一刻只有一条调用路径还在执行。路径上每个未返回的调用仍可能留着桶、拼接所需的结果和输入引用，每层至多占与该轮输入规模同阶的槽。下表按这个模型估算。

| 计数口径 | 分区近似平衡 | 持续偏斜 |
|---|---|---|
| 累计槽位写入 | 每层子数组合计 O(n)，共 O(log n) 层：O(n log n) | n + (n−1) + …：Θ(n²) |
| 峰值同时可达槽位 | 活动路径上的数组约为 n、n/2、n/4…，几何和 O(n) | 约为 n、n−1、n−2…，算术和可达 O(n²) |
| 递归帧数 | O(log n) | Θ(n) |

“峰值”是按调用帧仍引用数组估算的槽位数，不是引擎里实测的字节数；变量何时不再被引用、何时回收、数组容量怎样增长，都由运行时决定。

允许改写输入时，可以沿用[读写指针标记分界](ordered-search-and-two-pointers.md#读写指针：不靠排序的原地压缩)，在当前数组里用交换形成小于、等于、大于的三段。两侧递归接收各自的下标范围，额外空间主要用来记住这些范围和返回位置。

> [!info] 实例：Sedgewick 与 Wayne 的 `Quick3way`
> 先随机打乱输入，降低固定输入顺序反复造成偏斜分区的机会，再用三个下标维护已分好与尚待扫描的区域。保留原输入时需先复制。若业务需要相等项维持原先后顺序，则使用有 stable sort (稳定排序) 保证的接口。

## 实际代码用内置排序

调用 JavaScript 排序接口时，先选好比较器，再决定是否保留原数组。原地排序和返回副本的接口区别见[前端章节的排序说明](../../frontend/javascript/arrays-maps-and-sets.md#排序：默认按字符串比较)。如果还要承诺时空上界，按[首章的规范与实现口径](invariants-and-cost-models.md#规范保证与实现模型)确认使用了哪种排序模型。

## 排序成本回到选型

回到有序查找，若只做一次精确查找，从无序输入直接扫描就能得到答案。要反复查完整键的边界时，可先建立顺序，再看之后省下的比较能否抵消排序开销。下一篇支线把键换成用户输入的文本，先决定[文本算法按什么单位处理](text-units-and-unicode.md)。

> [!info]- 来源
> - 三路快速排序把小于、等于、大于基准的项分开，不再递归处理相等项；`Quick3way` 先打乱输入再原地分区：[Robert Sedgewick 与 Kevin Wayne, *Algorithms*, 4th ed., §2.3 “Quicksort”](https://algs4.cs.princeton.edu/23quicksort/index.php)。本页保留数组构造版和中点下标 pivot，用它说明额外数组与偏斜输入的代价。分区图、偏斜表与三种情形的递推按本页代码复算。
> - 空位与非数值比较的行为：[ECMAScript 2026 `%ArrayIteratorPrototype%.next`](https://tc39.es/ecma262/2026/multipage/indexed-collections.html#sec-%arrayiteratorprototype%.next)（按索引读取，空位读为 `undefined`）；[关系运算符](https://tc39.es/ecma262/2026/multipage/ecmascript-language-expressions.html#sec-relational-operators-runtime-semantics-evaluation)（`undefined` 转为 `NaN` 后比较为 false）；[`Number::lessThan`](https://tc39.es/ecma262/2026/multipage/ecmascript-data-types-and-values.html#sec-numeric-types-number-lessthan)（`NaN` 不形成小于关系）。
> - `Array.prototype.sort` 的比较器约定、稳定次序与由实现决定的比较调用序列，规范不规定时间界：[ECMAScript 2026 §23.1.3.30](https://tc39.es/ecma262/2026/multipage/indexed-collections.html#sec-array.prototype.sort)；稳定性自 [ECMAScript 2019 §22.1.3.27](https://tc39.es/ecma262/2019/#sec-array.prototype.sort) 起要求。
