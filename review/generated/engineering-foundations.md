# Engineering Foundations

> 本卷由[领域地图](../../engineering-foundations/index.md)及其中的 Markdown 正文生成。卷内链接按 Obsidian 标题跳转。修订内容请到对应的章节原文。

可从各分部首章开始阅读。

- [数据怎样表示，算法怎样利用顺序和状态，成本落在哪里？](#1.%20%E9%80%89%E7%AE%97%E6%B3%95%E6%97%B6%EF%BC%8C%E5%A4%8D%E6%9D%82%E5%BA%A6%E7%BB%93%E8%AE%BA%E5%9C%A8%E4%BB%80%E4%B9%88%E6%9D%A1%E4%BB%B6%E4%B8%8B%E6%89%8D%E6%88%90%E7%AB%8B%EF%BC%9F)
- [程序在一台机器上怎样并发、等待和释放资源？](#14.%20%E4%B8%80%E4%BB%BD%E5%B7%A5%E4%BD%9C%E8%AF%A5%E4%BA%A4%E7%BB%99%E8%BF%9B%E7%A8%8B%E3%80%81%E7%BA%BF%E7%A8%8B%E8%BF%98%E6%98%AF%E5%BC%82%E6%AD%A5%20I/O%EF%BC%9F)
- [数据怎样存得对、读得快？](#22.%20%E4%B8%A4%E4%B8%AA%E8%AF%B7%E6%B1%82%E4%BA%89%E5%A4%BA%E6%9C%80%E5%90%8E%E4%B8%80%E4%BB%B6%E5%BA%93%E5%AD%98%E6%97%B6%EF%BC%8C%E6%80%8E%E6%A0%B7%E4%BF%9D%E8%AF%81%E5%8F%AA%E9%A2%84%E7%95%99%E4%B8%80%E6%AC%A1%EF%BC%9F)
- [服务之间怎样交换请求，并在失败和过载下保持正确？](#33.%20%E4%B8%80%E6%AC%A1%20HTTP%20%E8%AF%B7%E6%B1%82%E6%80%8E%E6%A0%B7%E4%BB%8E%E6%B5%8F%E8%A7%88%E5%99%A8%E5%88%B0%E8%BE%BE%E6%9C%8D%E5%8A%A1%EF%BC%8C%E5%8F%88%E5%B8%A6%E5%9B%9E%E4%BB%80%E4%B9%88%EF%BC%9F)
- [一次改动怎样从设计走到生产，并用证据说明它是对的？](#49.%20%E6%80%8E%E6%A0%B7%E5%88%A4%E6%96%AD%E4%B8%80%E4%B8%AA%E6%8A%BD%E8%B1%A1%E5%80%BC%E4%B8%8D%E5%80%BC%E5%BE%97%E5%BC%95%E5%85%A5%EF%BC%9F)

## 1. 选算法时，复杂度结论在什么条件下才成立？

报表服务要在一页事件里找一个新事件应插入的位置。逐条比当然能找出来，已经排好序的数组还能少比很多次。选哪种做法，要先确认搜索依赖的顺序，再说清代价按什么计。下文用这次查找区分输入保证、算法在每轮维持的条件，以及最坏、期望和均摊三种成本口径。

### 案例：报表 42 的事件页

主线一的各章以一家 SaaS 的账户报表服务为背景。账户 `acct-17` 的用户 `user-17` 打开报表 42（标题 `Service health`），服务已从数据库取回这份报表的一页事件，共 1,024 条，放在内存数组里，按复合键 `(occurred_at, event_id)` 升序排列：先比发生时间，时间相同再比事件 ID。时间是同精度的 UTC ISO 8601 字符串（如 `2026-11-12T09:02:00.000Z`），事件 ID 定宽（如 `e03`）。

接口收到一个待定位的键 `(09:02, e08)`。为了手算，先用同样的排序规则构造一个四项演示页。表中的下标属于这四项，时间只写时分。后面计算探测上限时再用整页的 1,024 项规模。

| 下标 | `occurred_at` | `event_id` |
|---:|---|---|
| 0 | 09:00 | `e07` |
| 1 | 09:02 | `e03` |
| 2 | 09:02 | `e11` |
| 3 | 09:05 | `e18` |

从头逐条比较，遇到第一个不小于目标的键就停。四项演示里，目标排在同一时刻的 `e03` 之后、`e11` 之前，插入位置是下标 2。小页查一次可以直接扫描，目标靠近页尾时却要检查几乎整页。有序数组能按下标直接读中间项，于是可以用二分求同一个边界 `lower_bound`。逐轮更新见[边界查找](#%E8%BE%B9%E7%95%8C%E6%9F%A5%E6%89%BE%EF%BC%9Alower_bound%20%E4%B8%8E%20upper_bound)。

### 选型从输入保证开始，而不是从题型开始

选一个算法，按下面的顺序回答五个问题：

1. **输入有什么保证、规模多大？** 整页有 1,024 条，按 `(occurred_at, event_id)` 升序，完整键唯一。
2. **要执行什么操作？** 即使目标键不存在，也要返回它在当前顺序里的插入位置。
3. **哪个方法能利用这项保证？** 比较中间项后，二分查找能根据顺序排除一侧。
4. **代价是多少？** 时间、额外空间、分配和复制，按写明的成本模型计（见下文“成本口径”）。
5. **用边界输入复算。** 空页、目标比所有键都小或都大、目标恰好等于某个键、时间相同的多条记录。

“数组已按复合键排序”是算法开始前的输入保证。二分每轮都维持一个 invariant (不变量)，真正的插入边界始终留在当前候选范围内。比如中间项比目标小，排在它之前的键也都小，所以下一轮可以从它右边开始。只问一个 ID 是否出现，可以扫描。要在一份无序数据上求有序的插入位置，就要先建立相同的键序，并把排序成本算进去。

比较规则也属于保证的一部分。同一 UTC 写法、同一小数位数的时间串可以直接按字典序比。定宽数字 ID 也可以这样比，去掉补零后 `"e11" < "e3"` 的字典序就和编号顺序相反。复合键漏比字段怎样改变答案，见[查找用的比较器](#%E6%8E%92%E9%99%A4%E5%80%99%E9%80%89%E8%A6%81%E9%9D%A0%E4%B8%89%E4%BB%B6%E4%BA%8B%E4%B8%80%E8%87%B4)。

### Big-O 数的是什么

Big-O notation (大 O 记号) 描述输入规模增大时，某个成本单位的操作次数或额外空间的渐近上界，省略常数因子和低阶项。它本身不说明数的是哪种操作，所以每个结论都要先选定成本单位和参数：

- **成本单位。** 一次探测指读取一个数组元素并比较完整键。比较完整键会检查一到两个字段。这里一次字段比较指判定一个字段的相对顺序，在代码里可能用到两次关系运算。
- **规模参数。** `n` 是元素个数。默认一次键比较、一次整数加法是常数时间；若字符串长度、任意精度整数的位数或记录字段数随输入增长，就要把它们另列为参数（如字符串长度 `m`、位数 `b`）。本例的时间戳和 ID 都定长，所以一次比较可视为常数。
- **数值和编码长度分别计。** 以容量 `W` 为循环上限时，`W` 每翻一倍，循环步数也会翻倍，二进制编码只多一位。这个区别会决定[背包计算](#O%28nW%29%20%E4%B8%BA%E4%BB%80%E4%B9%88%E5%8F%AB%E4%BC%AA%E5%A4%9A%E9%A1%B9%E5%BC%8F)能否放进时间预算。

常见增长量各有成立条件：

| 增长量 | 典型例子 | 成立条件 |
|---|---|---|
| O(1) | 数组下标访问 | 下标已知且合法；按值查找不是常数时间 |
| 期望 O(1) | 哈希表查找 | 负载因子受控、哈希值分布良好；是期望界，不是最坏界 |
| O(log n) | 有序数组二分、平衡搜索树 | 数据按同一比较规则有序，或树高受不变量约束 |
| O(n) | 顺序扫描 | 每个元素检查常数次 |
| O(n log n) | 归并排序、堆排序；划分大致均衡的快速排序 | 快速排序划分偏斜时最坏 O(n²) |
| O(n²) | 两层全量扫描、插入排序 | 两层循环都随 n 线性增长 |
| O(2ⁿ) | 枚举全部子集、朴素递归 Fibonacci 的上界 | 按候选或搜索树节点计，每个节点常数工作 |
| O(n!) | 枚举全部排列 | 同上 |

最后两行只计搜索本身。如果还要把每个候选复制出来输出，输出成本另算：n 个元素的全部子集共含 n·2ⁿ⁻¹ 个元素（每个元素出现在一半子集里），全部排列共含 n·n! 个元素。

> [!example] 1,024 条事件：线性扫描 1,024 次，lower_bound 11 次
> 这次按整页规模算上限。线性扫描找插入位置，最坏要把 1,024 条全部比较一遍。`lower_bound` 每次探测后，待查元素至多剩下一半（向下取整），最坏路径是 1,024 → 512 → 256 → 128 → 64 → 32 → 16 → 8 → 4 → 2 → 1 → 0，共 11 次探测。例如目标小于所有键时，依次探测下标 512、256、128、64、32、16、8、4、2、1、0。空页探测 0 次。n ≥ 1 时最多探测 ⌊log₂ n⌋ + 1 次。
>
> 时间不等时只比时间，时间相等才比 ID，所以 11 次探测至多比较 22 个字段。四项演示的目标只需探测两次，整页的上限适用于目标在任意位置的情形。

### 成本口径：最坏、期望、均摊，规范保证与实现模型

主线一各章的复杂度都按本节的口径计，后续章节不再逐处声明。

#### 三种界各承诺什么

| 界 | 承诺 | 例子 | 什么时候不够 |
|---|---|---|---|
| worst case (最坏情况) | 任何输入、任何一次操作都不超过 | 平衡树的查找 O(log n) | — |
| expected (期望) | 按给定的输入分布或算法的随机选择对成本取平均 | 哈希表查找期望 O(1)；随机选择基准的快速排序期望 O(n log n) | 一次查找或一次排序仍可能很慢 |
| amortized (均摊) | 一串操作的总成本不超过上界，平均摊到每次 | 动态数组追加均摊 O(1) | 单次延迟有上限要求时，个别操作可达 O(n) |

若数组满了就重新分配一块只多一格的空间，连续追加 n 项要复制 0 + 1 + … + (n − 1) 项，累计 Θ(n²)。geometric growth (几何扩容) 仍然在满时复制，却一次留出多格备用空间。容量每次翻倍时，复制量为 1 + 2 + 4 + … 直到不足 n 的最大 2 的幂，总和小于 2n，所以每次追加均摊 O(1)。代价是未使用的槽位，以及扩容当次的 O(n) 复制。如果事先知道容量上限且预留得起，可以直接分配到位。哈希表扩容重分桶、环形缓冲区按倍数扩容也是同一种账。

#### 规范保证与实现模型

语言规范或 API 文档承诺的界，和“常见实现大约是这样”的分析模型是两回事。分析时可以用后者，但要写明用的是哪一个：

- **JavaScript `Map`/`Set`。** ECMAScript 要求平均访问时间随元素数次线性增长。主线一按常见哈希模型分析，负载受控、分布良好时查找是期望 O(1)，插入或删除触发的扩容成本再沿操作序列均摊。键的哈希或比较成本随长度增长时另计。
- **`Array.prototype.sort`。** 自 ECMAScript 2019 起，规范要求排序稳定，并规定了比较器必须给出一致的顺序；但它不规定排序算法、比较调用序列，也不承诺 O(n log n)。主线一各章写 “排序 O(n log n)” 时，按最坏 O(n log n) 的比较排序（如归并排序、堆排序）模型计，不是这个 API 的保证。
- **有序容器与哈希表的库契约。** Java `TreeMap` 在文档里写明基于红黑树并保证 O(log n)；C++ `std::map` 只规定操作复杂度，不规定树形；Java `HashMap` 的公共契约与 OpenJDK 的树化阈值也要分开看。这些实例在[数组、链表、树和哈希表各靠什么找到目标、维护顺序？](#2.%20%E6%95%B0%E7%BB%84%E3%80%81%E9%93%BE%E8%A1%A8%E3%80%81%E6%A0%91%E5%92%8C%E5%93%88%E5%B8%8C%E8%A1%A8%E5%90%84%E9%9D%A0%E4%BB%80%E4%B9%88%E6%89%BE%E5%88%B0%E7%9B%AE%E6%A0%87%E3%80%81%E7%BB%B4%E6%8A%A4%E9%A1%BA%E5%BA%8F%EF%BC%9F)。

#### 递归深度也是空间

递归每深入一层，尚未返回的调用就多一帧。若每帧大小固定，最深到 d 层时需要 Θ(d) 调用栈空间。运行时会限制调用栈的大小，退化成链的树或极深的括号嵌套即使能放进内存，也可能在递归时栈溢出。深度随输入增长时，可以把待处理的工作放进堆上的数组，见[显式栈怎样代替递归](#%E6%98%BE%E5%BC%8F%E6%A0%88%E6%80%8E%E6%A0%B7%E4%BB%A3%E6%9B%BF%E9%80%92%E5%BD%92%EF%BC%9F)。

额外空间还包括复制和分配：是否允许原地修改输入、是否复制了数组或对象、输出本身占多少，都要分开写。例如返回一份排序副本需要 O(n) 输出空间，这与排序算法本身的辅助空间是两笔账。

#### 数值表示：安全整数与位数成本

“一次加法 O(1)”假设数值是固定宽度的。在 JavaScript 里这条假设有具体后果：

- **Number 的安全整数。** 双精度浮点数可以精确表示绝对值不超过 2⁵³ − 1 的每个整数。对整数加法，操作数和精确的和都在这个范围时，结果也精确。以每项等于前两项之和的 Fibonacci 数列为例，F(78) = 8,944,394,323,791,464 可精确表示，F(79) = 14,472,334,024,676,221 会舍入。这个值仍有限，两个有限的 `Number.MAX_VALUE` 相加得到 `Infinity` 才是这里的浮点溢出例子。代码可以用 `Number.isSafeInteger` 拒绝越过安全范围的输入和中间和。
- **BigInt 的位数成本。** 在逐位计算的模型里，两个最长 b 位的整数相加或比较至多用 O(b) 次位操作。F(i) 约占 0.69i 位。迭代到 F(n) 要做 n − 1 次加法，逐次相加的位数之和是 Θ(n²)。长期递增的 BigInt 序号也要计位数，做了 m 次操作后，序号需要 O(log(m + 1)) 位。

### 大 O 不替代测量

大 O 只比较同一成本模型里的操作数，许多决定实际耗时的因素不在其中：

- 同样 O(n) 的遍历，连续数组的扫描往往比沿指针跳转的链表快，原因在缓存行和预取，见[同样是 O(n)，为什么连续扫描往往比链表遍历快？](#13.%20%E5%90%8C%E6%A0%B7%E6%98%AF%20O%28n%29%EF%BC%8C%E4%B8%BA%E4%BB%80%E4%B9%88%E8%BF%9E%E7%BB%AD%E6%89%AB%E6%8F%8F%E5%BE%80%E5%BE%80%E6%AF%94%E9%93%BE%E8%A1%A8%E9%81%8D%E5%8E%86%E5%BF%AB%EF%BC%9F)。
- 均摊 O(1) 的插入，个别一次会因扩容而明显变慢。
- 数据在磁盘或 SSD 上时，主要成本变成读取了多少个存储页。数据库索引因此按页设计，见[外存索引为什么按页计成本](#%E6%95%B0%E6%8D%AE%E5%9C%A8%E7%A3%81%E7%9B%98%E4%B8%8A%E6%97%B6%EF%BC%8C%E4%B8%BA%E4%BB%80%E4%B9%88%E6%8C%89%E9%A1%B5%E8%AE%A1%E6%88%90%E6%9C%AC%EF%BC%9F)。

所以复杂度用来排除明显不合适的方案、预测规模增长的趋势；在两个渐近相同的方案之间做选择，要靠测量。

### 怎样写出一份可复核的选型

把前面的问题落成一段文字，别人就能复核它在什么条件下失效。报表 42 事件页的选型可以这样写：

- **输入保证。** 1,024 条事件已按 `(occurred_at, event_id)` 升序排列，可按下标直接访问。时间同格式、同精度且为 UTC，ID 定宽。
- **操作。** 求新键的有序插入位置。空页返回 0，目标大于全部键时返回 n。四项演示页中 `(09:02, e08)` 返回 2。
- **方法与成本。** 整页用 `lower_bound`，最坏 11 次探测、至多 22 次字段比较，额外空间 O(1)。
- **复核条件。** 数据顺序、字段类型或比较规则改变时，重新检查当前顺序是否仍支持二分。

写选型时，还要逐项检查这几类假设：

- 目标是定位、存在性判断还是排序？顺序由谁建立、用的是不是同一条比较规则？
- 有没有可复用的子问题？状态是否包含转移需要的全部信息？
- 是否允许原地修改？复制、分配、扩容和递归栈是否计入了内存预算？
- 空输入、重复键、相同排序值、零容量、超出安全整数的数和非 ASCII 文本会不会改变结果？

这次选型用到了两个具体条件：数组已有复合键顺序，而且能按下标直接读。如果改成按 ID 查，或频繁插入新事件，哪种数据表示能提供更合适的操作？下一章用同一组演示记录来比较。见[数组、链表、树和哈希表各靠什么找到目标、维护顺序？](#2.%20%E6%95%B0%E7%BB%84%E3%80%81%E9%93%BE%E8%A1%A8%E3%80%81%E6%A0%91%E5%92%8C%E5%93%88%E5%B8%8C%E8%A1%A8%E5%90%84%E9%9D%A0%E4%BB%80%E4%B9%88%E6%89%BE%E5%88%B0%E7%9B%AE%E6%A0%87%E3%80%81%E7%BB%B4%E6%8A%A4%E9%A1%BA%E5%BA%8F%EF%BC%9F)。

> [!info]- 来源
> - 二分查找只在输入已按同一键顺序排列时才能每次排除一半候选（“选型从输入保证开始”“1,024 条事件”）：[NIST Dictionary of Algorithms and Data Structures, binary search](https://xlinux.nist.gov/dads/HTML/binarySearch.html)。11 次探测、22 次字段比较、子集与排列的输出元素数由本页按区间更新和各候选长度求和复算。
> - 成本模型、最坏情况保证、随机化算法的期望保证、均摊分析，以及“resizing array 上任意 N 次操作总时间与 N 成正比”（“Big-O 数的是什么”“三种界各承诺什么”）：[Sedgewick & Wayne, *Algorithms*, 4th ed., §1.4 Analysis of Algorithms](https://algs4.cs.princeton.edu/14analysis/)，“Mathematical models”“Coping with dependence on inputs”两节；规模模型另见 [MIT 6.006 Spring 2020, Lecture 3: Sorting](https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-spring-2020/6d1ae5278d02bbecb5c4428928b24194_MIT6_006S20_lec3.pdf)。
> - `Map`/`Set` 只要求平均访问时间次线性，不规定数据结构或 O(1) 上界（“规范保证与实现模型”）：[ECMAScript 2026, §24.1 Map Objects、§24.2 Set Objects](https://tc39.es/ecma262/2026/multipage/keyed-collections.html)。
> - `Array.prototype.sort` 要求稳定、规定比较器一致性，比较调用序列由实现决定，不规定时间界（“规范保证与实现模型”）：[ECMAScript 2026, §23.1.3.30](https://tc39.es/ecma262/2026/multipage/indexed-collections.html#sec-array.prototype.sort)；稳定性要求自 [ECMAScript 2019, §22.1.3.27](https://tc39.es/ecma262/2019/#sec-array.prototype.sort) 起。
> - `Number.MAX_SAFE_INTEGER` = 2⁵³ − 1（“数值表示”）。[ECMAScript 2026, §21.1.2.6](https://tc39.es/ecma262/2026/multipage/numbers-and-dates.html#sec-number.max_safe_integer)
> - F(78)、F(79) 与 `Number.MAX_VALUE + Number.MAX_VALUE === Infinity` 用 Node.js v26.13.1 复算。Fibonacci 数列的增长率可从通项公式的主项 φⁿ/√5 推出，取 log₂ 后的系数 log₂ φ 约为 0.69。[Wolfram MathWorld, “Binet’s Formula”, Equation (1)](https://mathworld.wolfram.com/BinetsFormula.html)
## 2. 数组、链表、树和哈希表各靠什么找到目标、维护顺序？

首章的事件页可以二分，因为数组既保留了复合键顺序，又能按下标直接访问。如果界面手上只有事件 ID，或者页面频繁插入新事件，同一份数组的代价就变了。本章用这组记录对比各结构怎样定位、维护顺序和更新数据，沿用[首章的成本口径](#%E6%88%90%E6%9C%AC%E5%8F%A3%E5%BE%84%EF%BC%9A%E6%9C%80%E5%9D%8F%E3%80%81%E6%9C%9F%E6%9C%9B%E3%80%81%E5%9D%87%E6%91%8A%EF%BC%8C%E8%A7%84%E8%8C%83%E4%BF%9D%E8%AF%81%E4%B8%8E%E5%AE%9E%E7%8E%B0%E6%A8%A1%E5%9E%8B)。

### 选结构先问三件事

报表 42 的四条演示记录按 `(occurred_at, event_id)` 排序，依次是 `e07`（09:00）、`e03`（09:02）、`e11`（09:02）、`e18`（09:05）。页面既要按位置或 ID 取记录，也要按时间遍历，偶尔还会插入新事件。看一种结构是否合适，可以依次问三件事。

1. **靠什么定位目标？** 下标、沿链接逐个走、按键比较选一侧，还是用哈希值算出位置？
2. **改动时更新什么？** 搬移后续元素、改几个相邻链接，还是重新平衡、重分桶？
3. **是否保持顺序？** 遍历时能不能直接得到键的顺序？

![同一批事件在数组、单链表和平衡搜索树中的布局，以及各自走到 e18 的路径](../../engineering-foundations/computation/resources/core-data-structures-representation-choice.svg)

图里找的是同一条 `e18`，每种布局能用的线索各有不同。数组拿到下标 3 就能直接读。单链表从头节点 `head` 沿 `next` 走三步。搜索树拿到完整键 `(09:05, e18)`，与根 `e11` 的键比较后走到右孩子。若手上只有 `e18` 这个 ID，就得重新看哪种结构能用这个键定位。

| 结构 | 定位 | 插入、删除 | 顺序与前提 |
|---|---|---|---|
| 数组 | 已知下标 O(1)，按值扫描 O(n)，按该键排序后二分 O(log n) | 中间位置 O(n)，后续元素要搬移。末尾追加均摊 O(1) | 按下标顺序遍历。连续布局有利于扫描 |
| 单链表 | 按值或位置 O(n) | 已持有前驱时 O(1)，否则先找前驱 | 沿链接顺序遍历；尾插时保持到达顺序 |
| 双向链表 | 裸链表按值 O(n)，通常配外部索引 | 已持有节点时 O(1) | 每节点多存前后两个引用 |
| 平衡搜索树 | O(log n) | O(log n) | 中序遍历即键序；靠不变量限制树高 |
| 非平衡搜索树 | 最坏 O(n) | 最坏 O(n) | 递增插入会退化成链 |
| 哈希表 | 期望 O(1) | 期望均摊 O(1) | 按键精确查找；依赖负载和哈希分布 |
| trie (前缀树) | 沿长度为 m 的键走 m 条边 | 沿路径增删 | 共享前缀；每步成本取决于怎样存子边 |

### 复合键有序的数组，对子字段并不有序

事件数组和图里的搜索树都按完整复合键定位。按时间查一段可以利用首字段的顺序；只给 `event_id` 时，同 ID 的记录可能分散在不同时间，靠比较 ID 无法排除数组或树的一侧。若经常按 ID 查，可以保留有序数组做遍历，再建一个按 ID 定位的索引。具体比较规则见[有序数据怎样让二分查找和双指针安全排除候选？](#7.%20%E6%9C%89%E5%BA%8F%E6%95%B0%E6%8D%AE%E6%80%8E%E6%A0%B7%E8%AE%A9%E4%BA%8C%E5%88%86%E6%9F%A5%E6%89%BE%E5%92%8C%E5%8F%8C%E6%8C%87%E9%92%88%E5%AE%89%E5%85%A8%E6%8E%92%E9%99%A4%E5%80%99%E9%80%89%EF%BC%9F)。

数据库的复合索引也要看查询约束的是哪些列。按 `(a, b)` 排列的索引里，给定 `a` 能圈定连续的范围，单给 `b` 一般圈不出同样的连续范围。查询如何利用列序见[约束与索引一章](#23.%20%E7%BA%A6%E6%9D%9F%E5%AE%88%E4%BD%8F%E5%93%AA%E4%BA%9B%E8%A7%84%E5%88%99%EF%BC%8C%E7%B4%A2%E5%BC%95%E5%8F%88%E6%80%8E%E6%A0%B7%E6%9C%8D%E5%8A%A1%E8%AF%BB%E5%8F%96%EF%BC%9F)。

### 链表的 O(1) 只在已经拿到节点时成立

“链表插入删除 O(1)”有一个隐藏前提：手上已经有目标节点（双向链表）或它的前驱（单链表）。如果要先按值找到它，整个操作就是 O(n) 的扫描加 O(1) 的改链。所以链表很少单独用来按键查找；需要“按键找到节点、再 O(1) 移动它”时，要配一个从键到节点的哈希索引，这正是 LRU 缓存的结构，见[怎样同时按键查找并维护最近使用顺序？](#4.%20%E6%80%8E%E6%A0%B7%E5%90%8C%E6%97%B6%E6%8C%89%E9%94%AE%E6%9F%A5%E6%89%BE%E5%B9%B6%E7%BB%B4%E6%8A%A4%E6%9C%80%E8%BF%91%E4%BD%BF%E7%94%A8%E9%A1%BA%E5%BA%8F%EF%BC%9F)。

链表还有一项渐近分析看不到的成本：节点分散在内存里，遍历时每一步都要等上一个节点的地址读出来才能访问下一个。连续数组的扫描因此往往更快，原因见[同样是 O(n)，为什么连续扫描往往比链表遍历快？](#13.%20%E5%90%8C%E6%A0%B7%E6%98%AF%20O%28n%29%EF%BC%8C%E4%B8%BA%E4%BB%80%E4%B9%88%E8%BF%9E%E7%BB%AD%E6%89%AB%E6%8F%8F%E5%BE%80%E5%BE%80%E6%AF%94%E9%93%BE%E8%A1%A8%E9%81%8D%E5%8E%86%E5%BF%AB%EF%BC%9F)。

### 搜索树的成本按树高计

binary search tree (BST，二叉搜索树) 的每个节点把键分成两侧，左子树的键不大于它，右子树的键不小于它。按图中的复合键找到 `e18` 时，每次比较只需走一侧。查找、插入、删除的成本都是 O(h)，这里 h 是树高。若按 `e07`、`e03`、`e11`、`e18` 的复合键顺序插入，每次只能把新节点挂到最右端。树就会长成四个节点的一条链，查找最坏要逐个比较。

balanced search tree (平衡搜索树) 用一条不变量限制树高。red-black tree (红黑树) 是常见的一种，规则是：

- 每个节点是红色或黑色，根和叶哨兵（空孩子）视为黑色；
- 红节点的孩子必须是黑色；
- 从任一节点到其后代叶哨兵的每条路径上，黑节点数相同。

设每条从根到空孩子的路径上有 b 个黑色实节点。若某个黑节点的下方还要经过黑节点，它的左右分支都至少通向一个黑节点。从根开始按遇到的第几个黑节点来数，至少有 1、2、4、… 个，合计至少 2ᵇ − 1 个。因此 n 个节点时 b ≤ log₂(n + 1)。相邻的红节点又被禁止，一条路径至多经过 2b 个实节点，树高就是 O(log n)。

插入或删除破坏规则时，重新着色和旋转会在 O(log n) 内恢复平衡。旋转改变局部父子关系，保留原来的中序键序。于是搜索、插入、删除最坏都是 O(log n)。键比较的成本随字符串或字段长度增长时，还要乘上单次比较成本。

红黑树保留了 BST 的按键查找和中序遍历，多维护颜色和更新后的平衡。当数据很少改动，只需要按键找位置时，排好序的数组也能二分，还能直接顺序扫描，省下节点和旋转的开销。

怎样按前序、中序、后序遍历一棵树，怎样用显式栈取中序第 k 小，又怎样把扁平的 `parentId` 记录安全地还原成树，见支线[怎样遍历一棵树，又怎样把扁平记录安全地还原成树？](#3.%20%E6%80%8E%E6%A0%B7%E9%81%8D%E5%8E%86%E4%B8%80%E6%A3%B5%E6%A0%91%EF%BC%8C%E5%8F%88%E6%80%8E%E6%A0%B7%E6%8A%8A%E6%89%81%E5%B9%B3%E8%AE%B0%E5%BD%95%E5%AE%89%E5%85%A8%E5%9C%B0%E8%BF%98%E5%8E%9F%E6%88%90%E6%A0%91%EF%BC%9F)。

> [!info] 实例：标准库有序容器的承诺不能互推（Java SE 25、C++ 标准草案）
> - **Java `TreeMap`**：API 文档写明基于红黑树，并保证 `containsKey`、`get`、`put`、`remove` 为 O(log n)。键按自然顺序或构造时给定的 `Comparator` 排序；`Comparator` 若与 `equals` 不一致，`TreeMap` 仍能工作，但违反 `Map` 接口的通用约定。
> - **C++ `std::map`**：`Compare` 按 strict weak ordering (严格弱序) 确定键序，两个键互不排在对方前面时视为同一个键。标准给出接口的操作界，`find` 和不带位置提示的单元素 `insert` 是 O(log n)，已知迭代器时 `erase(iterator)` 均摊 O(1)，删除指定范围为 O(log n + k)，k 是删除的元素数。

### 数据在磁盘上时，为什么按页计成本？

如果索引有一部分在外存，访问一个尚未缓存的索引页比在内存比较几个键昂贵。此时先数为了定位要读取几页。指针式二叉树的每个节点只用一个键判断往左还是往右，节点又可能散在不同页上，每多走一层就可能多读一页。

- **B-tree (B 树)** 让一个节点容纳许多分隔键，一个节点对应一页。一页里的键先把目标圈进某个范围，接下来只读负责这个范围的子页。相同层数能覆盖更大的键集，因而可以用更少的层定位。B 树的内部节点也可以保存记录或记录引用。
- **B+ tree (B+ 树)** 面对的是范围读取也很频繁的情形。若记录分散在普通 B 树的不同层，读一段连续键还要在各层间遍历。B+ 树把记录或记录引用集中到叶页，定位起点后沿叶链就能按键顺序继续读。若叶页存的是引用，取完整记录还要通过引用访问数据页。B+ 树需要维护叶链，精确查找也走到叶层。数据能放进内存且很少更新时，有序数组就能支持二分和范围扫描。

具体数据库的页大小和索引布局以产品文档为准。索引列顺序怎样决定能否用上一份索引，见[约束与索引一章](#23.%20%E7%BA%A6%E6%9D%9F%E5%AE%88%E4%BD%8F%E5%93%AA%E4%BA%9B%E8%A7%84%E5%88%99%EF%BC%8C%E7%B4%A2%E5%BC%95%E5%8F%88%E6%80%8E%E6%A0%B7%E6%9C%8D%E5%8A%A1%E8%AF%BB%E5%8F%96%EF%BC%9F)；InnoDB 聚簇索引与二级索引的布局见 [InnoDB 支线](#26.%20InnoDB%20%E6%80%8E%E6%A0%B7%E7%94%A8%E7%B4%A2%E5%BC%95%E8%AE%B0%E5%BD%95%E3%80%81%E6%97%A7%E7%89%88%E6%9C%AC%E5%92%8C%E6%97%A5%E5%BF%97%E5%A4%84%E7%90%86%E5%90%8C%E4%B8%80%E7%AC%94%E5%BA%93%E5%AD%98%E4%BA%8B%E5%8A%A1%EF%BC%9F)。

### 哈希表：不保序，换来期望常数时间的精确查找

如果只知道 `event_id`，小页查一次时逐条比较就够了。重复查找时，可以另外建 hash table (哈希表)，用键的哈希值选出一个 bucket (桶)，再在桶里比键。不同的键落入同一个桶叫 collision (碰撞)。四条演示记录的 ID 各不相同，一个 ID 就能映射到一条记录。业务若允许同 ID 的多条记录，可以把值改成一组记录。还要按 ID 查范围时，可以让按 ID 排序的索引同时承担定位和边界查询。

- **期望 O(1) 的前提。** load factor (负载因子) 是条目数除以桶数，也就是平均每桶条目数。负载受控、哈希值分布良好时，查找和无需扩容的插入是期望 O(1)。分布很差时，单次操作可能检查挤进同一桶的大量键。若键的哈希或相等比较随内容长度增长，也要计入。
- **扩容是均摊的。** 条目数超过“当前桶数 × 设定的负载因子上限”时，表扩容并按新容量重新分桶。这次要处理全部条目，是 Θ(n)。按倍数扩容时，可以把这笔成本摊到一串插入上。哈希值相同的键仍会落在一起。
- **负载因子是空间与碰撞的取舍。** 负载因子高，桶少、平均每桶的键多。采用逐桶迭代的实现时，预留过多空桶也会增加遍历成本。
- **相等契约。** 相等的键必须有相同的哈希值，否则同一个键可能被放进两个桶。键放入表之后，若又修改了参与哈希或相等判断的字段，它就留在旧哈希值对应的桶里，之后按新值查找会找不到它。
- **不保序。** 哈希表适合按键精确查找，不提供按键顺序的遍历，也不支持“找第一个不小于目标的键”这类边界查询。

#### 实例：Java `HashMap` 的契约与 OpenJDK 的实现

Java SE 25 的 `HashMap` 允许一个 `null` 键和多个 `null` 值。迭代顺序和线程同步由调用方按需处理。哈希分布合理时 `get`/`put` 为常数时间，遍历时间与“当前容量 + 条目数”成正比。默认初始容量为 16，默认负载因子上限为 0.75，按当前容量算出的扩容阈值起初为 12。键的 `equals` 和 `hashCode` 必须遵守上面的相等契约。Java SE 17 在这些方面相同。

下面是 OpenJDK 源码的实现细节，不是 `Map` 接口的保证（OpenJDK 25u 与 17u 维护分支于 2026-11-11 对照，两者一致）：

- 链表桶够短时，逐项比较简单，节点也较小。分布很差时，单次查找可能扫过一整条长链。树化改的是桶内的组织方式，外部 API 和按哈希选桶的规则照旧。源码注释指出，树节点约是普通节点的两倍大，因此短桶仍用链表。
- 容量是 2 的幂，用“容量 − 1”作掩码就能取出决定桶号的低位。实现先用 `h ^ (h >>> 16)` 让高位也参与这些低位。以扩散后的 1 和 17 为例，容量 16 时掩码是 15，两者的低四位相同，都进桶 1。扩到 32 后掩码多保留一位，两者分别进桶 1 和桶 17。
- 一个桶的链表过长时可能转成红黑树（树化），阈值 `TREEIFY_THRESHOLD = 8`；但表容量小于 `MIN_TREEIFY_CAPACITY = 64` 时，先扩容而不树化。

普通 `putVal` 在桶里已有 8 个节点时追加第 9 个，就会尝试树化。若容量已经达到 64，这次调用可以直接树化。若从容量 16 开始，表中只有这些扩散后哈希值完全相同的键，过程如下。

| 追加的节点 | 调用前容量 | 结果 |
|---:|---:|---|
| 9 | 16 | 先扩到 32，同哈希值的键仍在同一桶 |
| 10 | 32 | 先扩到 64，桶仍为链表 |
| 11 | 64 | 这个桶转成红黑树 |

哈希值不同的键扩容后可能分桶，应重新数桶中的节点。表格对应的是 `putVal` 的追加路径，`compute` 和 `merge` 有各自的触发路径。树化后，哈希值相同的键如果还能用 `Comparable` 区分，就能按比较结果走一侧。若比较无法区分这些键，查找可能要检查两侧。

### 按前缀查找：Trie

哈希索引按完整键查找，要列出所有以 `rep` 开头的标签，仍得检查键表。Trie 让 `report` 和 `reporter` 共用以 r、e、p 开头的路径，查询先走到 p，再沿它下面的分支枚举。设前缀长 m 个文本单位，若每层都能以期望常数时间选出子边，定位需期望 O(m)，枚举另计。子边用数组可以按符号直接取下标，每个节点要为整个字母表留槽；用哈希表则可以只记存在的边。实际的文本匹配单位和有序数组的取舍见[前缀查询的三种表示](#%E5%89%8D%E7%BC%80%E6%9F%A5%E8%AF%A2%EF%BC%9A%E5%93%88%E5%B8%8C%E8%A1%A8%E3%80%81%E6%9C%89%E5%BA%8F%E6%95%B0%E7%BB%84%E8%BF%98%E6%98%AF%20Trie)。

### 本章产出与下一步

事件页以顺序遍历为主，可以保留有序数组，频繁按 ID 读时再加哈希索引。若改为频繁按完整键插入又要读范围，平衡树则把每次移动数组后半段的工作换成改动一条树路径。

接下来的两条支线分别追问如何安排树节点的访问顺序、如何把按键定位和按使用顺序更新放在同一结构里。回到主线时，待处理的工作已经按到达顺序排好，只需选择从哪一端取，以及怎样在取出时省掉搬移。见[待处理的工作该用队列还是栈，各怎样实现？](#5.%20%E5%BE%85%E5%A4%84%E7%90%86%E7%9A%84%E5%B7%A5%E4%BD%9C%E8%AF%A5%E7%94%A8%E9%98%9F%E5%88%97%E8%BF%98%E6%98%AF%E6%A0%88%EF%BC%8C%E5%90%84%E6%80%8E%E6%A0%B7%E5%AE%9E%E7%8E%B0%EF%BC%9F)。

> [!info]- 来源
> - 有序容器契约（“实例：标准库有序容器”）：[Java SE 25 TreeMap API](https://docs.oracle.com/en/java/javase/25/docs/api/java.base/java/util/TreeMap.html) 的 red-black tree、键序、`Comparator` 与 `equals` 一致性及 `containsKey`/`get`/`put`/`remove` 成本；[C++ draft, associative container requirements §23.2.7](https://eel.is/c++draft/associative.reqmts) 的 `find`/`insert`、`erase(iterator)` 与 `erase(first, last)` 复杂度。
> - 红黑树规则与树高 O(log n)、BST 退化（“搜索树的成本按树高计”）：[Sedgewick & Wayne, *Algorithms*, 4th ed., §3.2 Binary Search Trees](https://algs4.cs.princeton.edu/32bst/)（按序插入使树退化）、[§3.3 Balanced Search Trees](https://algs4.cs.princeton.edu/33balanced/)（红黑树高度不超过约 2 lg n）。
> - B+ 树结构（“数据在磁盘上时”）：[Silberschatz, Korth & Sudarshan, *Database System Concepts*, 7th ed., Chapter 14 slides](https://db-book.com/slides-dir/PDF-dir/ch14.pdf)，14.20–14.22：内部节点作导航，叶节点保存记录指针并按键顺序链接。
> - `HashMap` 公共契约、默认容量与负载因子、扩容、迭代成本（“实例：Java HashMap”）：[Java SE 25 HashMap API](https://docs.oracle.com/en/java/javase/25/docs/api/java.base/java/util/HashMap.html)；[Java SE 17 HashMap API](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/util/HashMap.html)（2026-11-13 核对）。
> - 哈希扩散、扩容掩码和第 9～11 个碰撞项的计数见 `putVal`/`treeifyBin`。`TreeNode.find` 在无法按哈希或键的比较结果选一侧时会尝试两个子树。两维护分支于 2026-11-11 对照。[OpenJDK 25u HashMap 源码](https://github.com/openjdk/jdk25u/blob/master/src/java.base/share/classes/java/util/HashMap.java)、[OpenJDK 17u HashMap 源码](https://github.com/openjdk/jdk17u/blob/master/src/java.base/share/classes/java/util/HashMap.java)
## 3. 怎样遍历一棵树，又怎样把扁平记录安全地还原成树？

上一章用二叉搜索树按键定位，只需沿着一条路径走。本章要处理整棵树，比如按层展示分类，或先处理叶子再汇总到父节点。访问顺序取决于什么时候处理当前节点、把哪些孩子留待处理。后半章反过来，从一张父子记录表构造分类树，并检查有没有行接不到根。按键定位的前提见[数据结构章的搜索树](#%E6%90%9C%E7%B4%A2%E6%A0%91%E7%9A%84%E6%88%90%E6%9C%AC%E6%8C%89%E6%A0%91%E9%AB%98%E8%AE%A1)。

为演示层级关系，例子从事件页换成四个分类。根 `1` 下有 `2`（收入）和 `3`（支出），收入下还有 `4`（工资）。编号只用来标识分类。后文用 `Map`/`Set` 定位节点，按[首章的哈希模型](#%E8%A7%84%E8%8C%83%E4%BF%9D%E8%AF%81%E4%B8%8E%E5%AE%9E%E7%8E%B0%E6%A8%A1%E5%9E%8B)计成本。

### 深度优先的三种访问时机

depth-first search (DFS，深度优先搜索) 沿一个分支走到底再回头。走到一个节点后，可以立即输出它，也可以等子树处理完再输出。对二叉树，常用的三种顺序由输出发生在左、右子树之前、之间还是之后来区分。

| 顺序 | 访问次序 | 典型用途 |
|---|---|---|
| preorder (前序) | 节点、左、右 | 先输出父再输出子。配合空子树标记可以序列化一棵树 |
| inorder (中序) | 左、节点、右 | 对 binary search tree (BST，二叉搜索树) 按键的非降序输出 |
| postorder (后序) | 左、右、节点 | 先处理完子树再汇总大小，或先释放子节点 |

一般树的孩子数目可变，通常用前序和后序表达父与所有孩子的先后。分类树的前序是 1、2、4、3，先列出收入再列出工资；后序是 4、2、3、1，可以先拿到工资这一支的结果，再汇总到收入。

中序非降序是 BST 次序的必要条件，但不能证明实现自己的重复键约定成立。例如约定“相等的键只放右侧”时，根 2、左子 2、右子 3 的中序是 2、2、3，确实非降序，却把相等的键放在了左侧。要校验这种约定，得在递归时传下每个子树允许的键范围（含开闭），而不是只看中序结果。

### 用显式栈取 BST 中第 k 小

BST 的中序就是从小到大。需要完整列表时，可以收集每个节点再取第 k 项。只取一个靠前的名次时，可以边遍历边计数。沿左链走时，把还没输出的祖先压栈。走到空孩子时，栈顶节点左边的部分已经处理完，栈顶就是下一个该输出的节点。每弹出一个节点，k 减一。k 归零就返回，否则转到刚弹出的节点的右子树继续。

```javascript
function kthSmallest(root, k) {
  if (!Number.isInteger(k) || k <= 0) return null;
  const stack = [];
  let node = root;
  while (node || stack.length) {
    while (node) {            // 压入整条左链
      stack.push(node);
      node = node.left;
    }
    node = stack.pop();       // 中序的下一个节点
    if (--k === 0) return node.val;
    node = node.right;
  }
  return null;                // 节点不足 k 个
}
```

前提：节点值是有限数字、比较规则一致，树满足 BST 次序。重复值按节点分别计数；若实现把同值合并成一个节点并记录次数，选第 k 项时要把次数算进去。

> [!example] 栈怎样找出中序第 3 项
> 这里换成一棵合成的数值树，便于看序号：根 3，左子 1（1 的右子为 2），右子 4；取 k = 3。
>
> | 步骤 | 动作 | 栈（底 → 顶） | 还需弹出 k 项 |
> |---|---|---|---|
> | 1 | 压入左链 3、1 | 3, 1 | 3 |
> | 2 | 弹出 1，转到右子 2 | 3 | 2 |
> | 3 | 压入 2 后弹出，右子为空 | 3 | 1 |
> | 4 | 弹出 3，k 归零，返回 3 | — | 0 |
>
> 中序是 1、2、3、4，第三项确实是 3；k = 5 时遍历完全部节点仍未归零，返回 `null`。

成本：至多弹出 k 个节点；结束时栈里最多还有 h 个祖先（h 为树高），所以 push 至多 k + h 次，总时间 O(h + k)，最坏 O(n)；栈空间 O(h)。平衡树 h = O(log n)，退化成链时 h = O(n)。

### 遍历一般树：递归、显式栈与 head 下标 BFS

一般树的节点可以有任意多个孩子。以分类树为例，输出 1 后，2 和 3 都等待处理。若要先走完整个收入分支，挑最近放进待处理列表的节点，访问顺序是 1、2、4、3。显式栈里先放 3 再放 2，弹出 2 后再把 4 放到栈顶。若要先显示同一层的分类，就按先入先出的队列取节点。处理 2 时把 4 放到 3 的后面，得到 1、2、3、4，这就是 breadth-first search (BFS，广度优先搜索)。栈和队列的实现见[待处理的工作该用队列还是栈，各怎样实现？](#5.%20%E5%BE%85%E5%A4%84%E7%90%86%E7%9A%84%E5%B7%A5%E4%BD%9C%E8%AF%A5%E7%94%A8%E9%98%9F%E5%88%97%E8%BF%98%E6%98%AF%E6%A0%88%EF%BC%8C%E5%90%84%E6%80%8E%E6%A0%B7%E5%AE%9E%E7%8E%B0%EF%BC%9F)。

三个函数都先调用 `visit(node)`，再用 `childrenOf(node)` 取一份孩子列表。列表快照固定这批孩子的引用及顺序。比如访问 1 后已经取到 [2, 3]，访问 2 时即使从 1 的孩子列表删掉 3，3 仍在本轮待处理的列表里。分类树可传 `n => [...n.children]`。

在 Document Object Model (DOM，文档对象模型) 中，`childNodes` 会随文档更新。若直接遍历它，删掉当前访问的子节点时，下一项会移到当前下标，继续往前一步就可能跳过它。需要固定这批孩子时，传 `n => Array.from(n.childNodes)`。只读遍历时可以直接返回原列表。

```javascript
function dfs(root, visit, childrenOf) {
  if (!root) return;
  visit(root);
  for (const child of childrenOf(root)) dfs(child, visit, childrenOf);
}

function dfsIterative(root, visit, childrenOf) {
  if (!root) return;
  const stack = [root];
  while (stack.length) {
    const node = stack.pop();
    visit(node);
    const children = childrenOf(node);
    for (let i = children.length - 1; i >= 0; i--) stack.push(children[i]); // 逆序压栈，保持前序
  }
}

function bfs(root, visit, childrenOf) {
  if (!root) return;
  const queue = [root];
  for (let head = 0; head < queue.length; head++) { // head 下标出队，不用 shift
    const node = queue[head];
    visit(node);
    for (const child of childrenOf(node)) queue.push(child);
  }
}
```

BFS 的 `head` 指向下一项。上面的例子处理完 2 后，数组是 [1, 2, 3, 4]，`head` 下一步读下标 2 的节点 3。移动下标就能取下一项，代价见[队列与栈一章](#5.%20%E5%BE%85%E5%A4%84%E7%90%86%E7%9A%84%E5%B7%A5%E4%BD%9C%E8%AF%A5%E7%94%A8%E9%98%9F%E5%88%97%E8%BF%98%E6%98%AF%E6%A0%88%EF%BC%8C%E5%90%84%E6%80%8E%E6%A0%B7%E5%AE%9E%E7%8E%B0%EF%BC%9F)。树上每个节点从根出发只有一条路径，在会合的图上还要决定何时标记已访问，见[图搜索的 BFS](#BFS%EF%BC%9A%E9%A6%96%E6%AC%A1%E5%85%A5%E9%98%9F%E6%97%B6%E5%85%A8%E5%B1%80%E6%A0%87%E8%AE%B0)。

**成本。** 对遍历时不变的非空树，每个节点调用一次 `visit`，所有孩子列表合起来包含 n − 1 个引用。若 `visit` 的成本为常数，取快照和遍历合起来是 O(n)。空间取决于一次保留多少待处理的工作。

- 递归 DFS 的调用栈深度是 O(h)，但每个尚未返回的帧还持有一份孩子数组，合计最坏 O(n)，例如根有 n − 1 个孩子时。
- 显式栈 DFS 的栈、BFS 的队列最坏也是 O(n)：前者在宽节点处一次压入全部孩子，后者的数组保留全部已入队节点。
- 递归深度可能先碰到运行时的调用栈限制。树的深度由外部输入决定时，可以用显式栈。

回调会改树时，按实际访问的节点数和回调成本另算。

### 扁平 parentId 记录：两趟还原成树

后端返回的分类通常是扁平的行，每行用 `parentId` 指向父分类，根的 `parentId` 是约定的标记值 0。行的顺序没有保证，子行可能先于父行出现。

本例的输入契约：每行是普通数据记录；`id` 是互不重复的正安全整数（0 留作根标记）；恰好一行 `parentId = 0`；其余行的父 ID 都必须存在。

若保证父行先到，一趟就可以边建索引边挂接。这里收入行先于根出现，当场挂接会找不到父节点。每接一个孩子就回原表扫描找父节点，可以支持乱序，但 n 行可能扫出 O(n²) 的总成本。下面保留输入的父 ID 和同父兄弟顺序，额外存一张索引，把转换分成两趟：

1. **建索引。** 为每行建一个浅拷贝节点，带空的 `children`，按 `id` 放进 `Map`；遇到重复 ID 就报错。
2. **接父子。** 再按行序读一遍。`parentId = 0` 的是根，其余用 `Map.get(parentId)` 找到父节点，把节点引用追加到父的 `children`。找不到父节点或找不到唯一的根都会报错。

![四行分类记录先按 id 建 Map，再按 parentId 把节点接到父节点下，得到以 1 为根的树](../../engineering-foundations/computation/resources/core-data-structures-array-to-tree.svg)

图中的输入故意打乱：`收入` 在根之前，`工资` 在 `支出` 之前。第二趟读到 ①时，根还没轮到，但它的节点已在 `Map` 里，所以 2 照样接到 1 下。

**顺序保留到哪一步。** 每个父节点的 `children` 按输入行序追加，所以同一父节点下的子项保持输入中的相对顺序：1 的孩子是 [2, 3]。不同父节点的行原先怎样交错，转换后不再记录。

**最后还要从根遍历一次。** 每行只有一个 `parentId` 字段，“单父”由表示本身保证；但父指针可能绕成环，例如 6 的父是 7、7 的父是 6。这两行各自的父都存在，前两趟查不出来。从根做一次 DFS 并比较到达的节点数即可：在单父、父都存在、根唯一的前提下，一个节点到不了根，当且仅当它在环上或挂在环下面。原因是沿父指针从任一节点往上走，要么到达根，要么永远走不出某个环；若环上某节点能从根到达，进入环的那一步会给它第二个父节点，与单父矛盾。

```javascript
function arrayToTree(rows) {
  if (!Array.isArray(rows)) throw new TypeError('rows must be an array');
  const nodes = new Map();
  for (const row of rows) {
    if (!row || !Number.isSafeInteger(row.id) || row.id <= 0) {
      throw new RangeError('id must be a positive safe integer');
    }
    if (nodes.has(row.id)) throw new RangeError(`duplicate id ${row.id}`);
    nodes.set(row.id, { ...row, id: row.id, parentId: row.parentId, children: [] });
  }

  let root = null;
  for (const row of rows) {
    const node = nodes.get(row.id);
    if (row.parentId === 0) {
      if (root) throw new RangeError(`second root ${row.id}`);
      root = node;
    } else {
      const parent = nodes.get(row.parentId);
      if (!parent) throw new RangeError(`parent ${row.parentId} of ${row.id} does not exist`);
      parent.children.push(node);
    }
  }
  if (!root) throw new RangeError('no root');

  const seen = new Set();
  const stack = [root];
  while (stack.length) {
    const node = stack.pop();
    seen.add(node.id);
    for (const child of node.children) stack.push(child);
  }
  for (const id of nodes.keys()) {
    if (!seen.has(id)) throw new RangeError(`node ${id} is on or under a cycle`);
  }
  return root;
}
```

对图中的四行，`arrayToTree` 返回以 1 为根的树，`seen` 与 `Map` 都是 4 项。追加 `{id:6,parentId:7}`、`{id:7,parentId:6}` 后，前两趟都通过，可达性检查报告 `node 6 is on or under a cycle`。

> [!info]- 浅拷贝保留哪些字段
> 对象展开 `{ ...row }` 逐个检查记录的自有属性，复制其中可枚举的属性。属性值若是对象，只复制引用。代码另外写入 `id` 和 `parentId`，保证索引和接边所需字段都在新节点上。

**成本。** 设 Q 为所有行的自有键总数，P 为其中可枚举的键数。三段处理各用 O(n) 次 `Map`/`Set` 操作，浅拷贝另检查 Q 个键并复制 P 个属性。总时间期望 O(n + Q)，输出空间 O(n + P)，索引及可达性检查另占 O(n)。

**反向转换按前序输出。** 把树写回扁平行时，用显式栈按前序输出，先父后子：

```javascript
function treeToArray(root) {
  if (!root) return [];
  const rows = [];
  const stack = [{ node: root, parentId: 0 }];
  while (stack.length) {
    const { node, parentId } = stack.pop();
    rows.push({ id: node.id, parentId, name: node.name });
    for (let i = node.children.length - 1; i >= 0; i--) {
      stack.push({ node: node.children[i], parentId: node.id });
    }
  }
  return rows;
}
```

对分类树输出 1、2、4、3 四行，而原始输入的行序是 2、1、4、3：父子关系和同父兄弟的次序都恢复了，原始的跨父交错顺序恢复不了。示例只输出 `id`、`parentId`、`name`，其他字段要显式复制；协议的根标记若不是 0，换成协议规定的值。

### 森林不变量：子节点列表表示要多查什么

用 `parentId` 行能还原归属。要把支出移到收入前面，还得调整行序或另存顺序字段。编辑器可以直接把孩子的次序写在父节点上，重排时只改这一组。`rootIds` 记录根及其顺序，`nodes` 按 ID 索引，每个节点的 `children` 存孩子的 ID。这里用 JSON 数据来表示同一棵分类树，节点索引和引用统一用字符串 ID，所以根 `1` 写成 `'1'`。这种布局怎样服务编辑见[页面编辑器的数据模型](#51.%20%E9%A1%B5%E9%9D%A2%E7%BC%96%E8%BE%91%E5%99%A8%E6%80%8E%E6%A0%B7%E5%BB%BA%E6%A8%A1%E6%96%87%E6%A1%A3%E3%80%81%E7%BC%96%E8%BE%91%E4%BC%9A%E8%AF%9D%E5%92%8C%E5%8F%91%E5%B8%83%E5%BF%AB%E7%85%A7%EF%BC%9F)。

```javascript
const doc = {
  rootIds: ['1'],
  nodes: {
    '1': { id: '1', name: '根',   children: ['2', '3'] },
    '2': { id: '2', name: '收入', children: ['4'] },
    '3': { id: '3', name: '支出', children: [] },
    '4': { id: '4', name: '工资', children: [] },
  },
};
```

它的好处是重排兄弟只改一个数组，按 ID 能直接定位节点；代价是“单父”不再由表示保证：任何节点的 `children` 都可以列出任何 ID。一份合法的 forest (森林)，即若干棵互不相交的树，要同时满足：

1. **引用有效。** 节点的键与它的 `id` 一致；`rootIds` 和 `children` 里只有字符串 ID，且都指向 `nodes` 的自有键。
2. **根不重复，且不作别人的孩子。**
3. **每条父子边只出现一次，每个非根节点恰有一个父节点。**
4. **全部节点都能从某个根到达。**
5. **没有环。**

只查“ID 唯一、引用存在、无环”不够：`3` 也列出 `4` 时，图里没有环，但 `4` 有两个父节点，编辑或渲染时会被处理两次；多出一个谁也不引用的 `5`，它也不在环上，却是从根到不了的孤儿。

#### 三步检查

在 ID、引用和边的基本检查之后，父计数和根可达性足以判断结构是否合法。三色 DFS 把诊断做细，直接指出环上的节点。

- **父计数。** 先收集有效边，每遇到一个新父子关系就给孩子的父计数加一，同一父节点重复列出的边单独报告。最后，根应当有 0 个父节点，其余节点各有 1 个。
- **三色 DFS 判环。** 白色表示还没进入，灰色表示正在当前调用路径上，黑色表示所有孩子已经检查完。若让 4 的孩子指回 2，走到 4 时 2 还在栈上，是灰色，回边闭合了一个环。若只是 3 和 2 都列出 4，检查 3 时遇到的是先前处理完的黑色 4，错误由父计数报告。两种标记的分工也见[图搜索的标记规则](#%E6%A0%87%E8%AE%B0%E4%BB%80%E4%B9%88%E3%80%81%E4%BD%95%E6%97%B6%E6%A0%87%E8%AE%B0%EF%BC%9A%E5%9B%9B%E7%B1%BB%E6%90%9C%E7%B4%A2%E5%AF%B9%E7%85%A7)。
- **从根可达。** 从全部根出发遍历，再逐个报告到不了的节点。三色 DFS 会从每个未检查的节点开始，因此即使环与所有根断开，也能指出环上的一个节点。

父计数和可达性足以拒绝环。环若经过某个根，就给这个根多出一个父节点。环若与根相连，进入环的第一条边会给环上节点多出一个父节点。剩下的情况是整个环从根到不了。下面的代码尽量报告能定位的 ID，例如无效的孩子引用定位到持有这份列表的父节点。

```javascript
const GRAY = 1, BLACK = 2;

function validateForest(doc) {
  const errors = [];
  const report = (code, nodeId) => errors.push({ code, nodeId });
  const nodes = doc?.nodes;
  if (!Array.isArray(doc?.rootIds) || !nodes || typeof nodes !== 'object' || Array.isArray(nodes)) {
    return [{ code: 'bad-shape', nodeId: null }];
  }
  const ids = Object.keys(nodes);
  const isNode = id => typeof id === 'string' && Object.hasOwn(nodes, id); // 挡住非字符串和 'constructor' 等原型键

  const roots = new Set();
  for (const id of doc.rootIds) {
    if (!isNode(id)) { report('unknown-root', typeof id === 'string' ? id : null); continue; }
    if (roots.has(id)) report('duplicate-root', id);
    roots.add(id);
  }

  const parentCount = new Map(ids.map(id => [id, 0]));
  const childrenOf = new Map();
  for (const id of ids) {
    const node = nodes[id];
    if (!node || node.id !== id || !Array.isArray(node.children)) {
      report('bad-node', id);
      childrenOf.set(id, []);
      continue;
    }
    const listed = new Set();
    for (const child of node.children) {
      if (!isNode(child)) { report('unknown-child', id); continue; }
      if (listed.has(child)) { report('duplicate-edge', id); continue; }
      listed.add(child);
      parentCount.set(child, parentCount.get(child) + 1);
    }
    childrenOf.set(id, [...listed]);
  }

  for (const id of ids) {                       // 父计数
    const count = parentCount.get(id);
    if (count > 1) report('multiple-parents', id);
    if (roots.has(id) && count > 0) report('root-is-child', id);
    if (!roots.has(id) && count === 0) report('neither-root-nor-child', id);
  }

  const color = new Map();                      // 三色 DFS，显式栈：栈帧记住下一个要看的孩子
  for (const start of ids) {
    if (color.has(start)) continue;
    color.set(start, GRAY);
    const stack = [{ id: start, next: 0 }];
    while (stack.length) {
      const frame = stack[stack.length - 1];
      const kids = childrenOf.get(frame.id);
      if (frame.next < kids.length) {
        const child = kids[frame.next++];
        if (color.get(child) === GRAY) report('cycle', child);
        else if (!color.has(child)) { color.set(child, GRAY); stack.push({ id: child, next: 0 }); }
      } else {
        color.set(frame.id, BLACK);
        stack.pop();
      }
    }
  }

  const reached = new Set(roots);               // 从根可达
  const pending = [...roots];
  while (pending.length) {
    for (const child of childrenOf.get(pending.pop())) {
      if (!reached.has(child)) { reached.add(child); pending.push(child); }
    }
  }
  for (const id of ids) if (!reached.has(id)) report('unreachable', id);
  return errors;
}
```

两处 DFS 都用显式栈，以便处理深度由输入决定的文档。三色 DFS 的栈项还记下一个要看的孩子下标。刚检查完一个孩子回到父节点时，可以从这个下标继续，直到孩子全处理完才把父节点染黑。设 n 为节点数、e 为输入中列出的孩子引用总数、r 为 `rootIds` 的长度，时间期望 O(n + e + r)。除错误列表外，额外空间 O(n + e)。

> [!example] 对分类树逐一改坏，各得到什么错误
> 每行都从上面合法的 `doc` 出发，只做一处改动（本页用 Node.js v26.13.1 运行上面的代码得到）：
>
> | 改动 | 返回的错误 |
> |---|---|
> | 不改 | `[]` |
> | `3.children` 加 `'4'`（共享孩子） | `multiple-parents 4` |
> | 新增 `5`，无人引用（孤儿） | `neither-root-nor-child 5`、`unreachable 5` |
> | `4.children` 加 `'2'`（回边） | `multiple-parents 2`、`cycle 2` |
> | `4.children` 加 `'1'`（环经过根） | `root-is-child 1`、`cycle 1` |
> | 新增 `6 → 7 → 6`（与根断开的环） | `cycle 6`、`unreachable 6`、`unreachable 7` |
> | `rootIds` 再加 `'1'` | `duplicate-root 1` |
> | `1.children` 再加 `'3'` | `duplicate-edge 1` |
> | `1.children` 加 `'9'`、`'constructor'` 或对象 | `unknown-child 1` |
>
> 每个带环的改动都同时触发了多父、根也是孩子或不可达中的一种，印证了上面“三色 DFS 用于诊断”的论证。

两种表示的分工可以对照着看：

| 不变量 | parentId 行 | 子节点列表 |
|---|---|---|
| 单父 | 表示保证（每行一个字段） | 要父计数 |
| 根不作孩子 | 表示保证（根的字段就是 0） | 要父计数 |
| 重复边 | 不可能出现 | 要查 |
| 引用存在 | 查父 ID | 查每个孩子 ID 与每个根 ID |
| 无环、全部可达 | 一次根遍历同时查出 | 父计数 + 根遍历拒绝，三色 DFS 诊断 |
| 兄弟顺序 | 只能取输入行序，或另存排序字段 | 由 `children` 数组显式记录 |

JSON Schema 可以检查 `rootIds` 和 `children` 是否为字符串数组。任意 ID 是否在节点表里、从根能否到达，则要遍历实际记录。页面编辑器提交命令和发布时要检查的是后面这类整图约束。

> [!info] 实例：React Fiber 为什么把树节点链接起来（2026-11-11 核对）
> 三色 DFS 的栈帧在离开父节点时要记住下一个孩子，才能回来接着检查。界面更新中也可能需要保存遍历进度。若一次同步递归太长，点击或输入会等它返回。以 React 19.2.0 为例，reconciler (协调器) 把渲染拆成工作单元，Fiber 节点用 `child` 指向第一个孩子、`sibling` 指向下一个兄弟、`return` 指向父节点。显式保存下一个工作单元后，协调器可以让出执行，在之后继续，也可以放弃一部分工作再重做。
>
> 能暂停的只有 render 阶段，而且自 React 18 起只在使用 transition 等并发特性时才会让位给更紧急的更新；DOM 变更在 render 完成后的 commit 阶段一次性应用。Fiber 的字段布局是 React 的内部实现，应用代码应依赖公共 API。一次更新怎样走过 render 与 commit，见[React 怎样把一次用户操作变成界面更新？](../../frontend/ui-state/react-update-model.md)。

### 本章产出与回到主线

扁平记录接成树后，遍历既能发现到不了的节点，也能生成按层展示或按前序输出的结果。这里用 ID 索引定位节点，用链接保存顺序。下一篇支线沿用这两样东西，每次命中缓存键后就把找到的节点移动到最近端。见[怎样同时按键查找并维护最近使用顺序？](#4.%20%E6%80%8E%E6%A0%B7%E5%90%8C%E6%97%B6%E6%8C%89%E9%94%AE%E6%9F%A5%E6%89%BE%E5%B9%B6%E7%BB%B4%E6%8A%A4%E6%9C%80%E8%BF%91%E4%BD%BF%E7%94%A8%E9%A1%BA%E5%BA%8F%EF%BC%9F)。

> [!info]- 来源
> - DOM 子节点快照（“遍历一般树”）：[WHATWG DOM Standard, Interface NodeList](https://dom.spec.whatwg.org/#old-style-collections-nodelist)，`childNodes` 返回 live `NodeList`；[ECMAScript 2026, §23.1.2.1 `Array.from`](https://tc39.es/ecma262/2026/multipage/indexed-collections.html#sec-array.from) 把调用时的迭代结果放进新数组。
> - 对象展开的复制范围（“扁平 parentId 记录”）：[ECMAScript 2026, §7.3.25 CopyDataProperties](https://tc39.es/ecma262/2026/multipage/abstract-operations.html#sec-copydataproperties)，先取全部自有键并检查描述符，只复制可枚举属性，不递归复制值。
> - `Map`/`Set` 只要求平均次线性访问（各节成本）：[ECMAScript 2026, §24.1、§24.2](https://tc39.es/ecma262/2026/multipage/keyed-collections.html)；本章按首章的期望 O(1) 模型计。
> - 防原型键（“三步检查”）：[ECMAScript 2026, `Object.hasOwn`](https://tc39.es/ecma262/2026/multipage/fundamental-objects.html#sec-object.hasown) 只判断自有属性。
> - JSON Schema 的关键字作用于单个实例的结构（“两种表示的分工”）：[JSON Schema Draft 2020-12 Validation, §6](https://json-schema.org/draft/2020-12/json-schema-validation)，2026-11-12 核对。
> - React 阶段与并发（“实例：React Fiber”）：[Render and Commit](https://react.dev/learn/render-and-commit)；[React v18.0](https://react.dev/blog/2022/03/29/react-v18)，见 “What is Concurrent React?”；React 19.2.0 的 Fiber 字段与可让出的工作循环见 [ReactInternalTypes.js](https://github.com/facebook/react/blob/v19.2.0/packages/react-reconciler/src/ReactInternalTypes.js)、[ReactFiberWorkLoop.js](https://github.com/facebook/react/blob/v19.2.0/packages/react-reconciler/src/ReactFiberWorkLoop.js)。
> - 中序取第 3 项、分类树的三种遍历次序、回调删除兄弟节点时的快照、四行还原与反向输出、断开环和森林改坏表均用本页代码在 Node.js v26.13.1 上复算。
## 4. 怎样同时按键查找并维护最近使用顺序？

页面缓存满了，还要放进一页。淘汰最早放进来的那页，可能刚好赶走用户刚回看过的内容。Least Recently Used (LRU，最近最少使用) 策略按上次使用时间决定淘汰对象，命中时也要更新顺序。本章比较两种实现。可以借用 JavaScript `Map` 的插入顺序，也可以单独维护双向链表，让每次移动节点和取最旧项的成本都能从代码上看出来。链表的前提是持有节点，怎样按键取到节点见[数据结构章](#%E9%93%BE%E8%A1%A8%E7%9A%84%20O%281%29%20%E5%8F%AA%E5%9C%A8%E5%B7%B2%E7%BB%8F%E6%8B%BF%E5%88%B0%E8%8A%82%E7%82%B9%E6%97%B6%E6%88%90%E7%AB%8B)。

### 案例：容量为 2 的页面缓存

一个报表界面在前端缓存用户最近看过的页面。为便于手算，容量设为 2，涉及三个页面：

| 键 | 页面 |
|---|---|
| A | 账户 `acct-17` 报表 42 的某一游标页 |
| B | 同一账户报表 41 的页面 |
| C | 该账户首页 |

先用 `put(A, 页面42)`、`put(B, 页面41)` 放满缓存。用户回到 A（`get(A)`），界面检查 B 是否还在（`has(B)`），最后打开 C（`put(C, 首页)`）。代码里的 `get` 接受页面键，`put` 还要接收要缓存的页面值。

按插入先后淘汰时，最早进来的 A 会在刚被访问后出局，适合很少回看的页面。这里希望保留刚使用的 A。LRU 沿用按键读写，让命中的读取也更新顺序，于是淘汰 B，保留 A 和 C。

动手之前先约定哪些操作算一次“使用”，因为它决定了淘汰谁：

- 命中的 `get` 算使用，把该项移到最近端；
- `put` 算使用：新键插到最近端，已有键更新值并移到最近端；
- 未命中的 `get` 不改变任何顺序；
- `has` 只检查存在，不算使用。若把 `has(B)` 也算使用，B 就成了最近项，`put(C)` 会淘汰 A。

容量须为非负整数。容量为 0 时，`put` 直接返回。

### 最短的实现：`Map` 的插入顺序

`Map` 按插入顺序迭代，可以直接当作一条“最旧 → 最新”的队列：

- **刷新**：命中时先 `delete` 再 `set`，键就移到最新一端。只对已有键调用 `set` 会原位更新值，**不**改变位置，所以必须先删。
- **淘汰**：满容量插入新键时，`keys().next()` 给出最旧的键，删掉它。

```javascript
class LRUCache {
  constructor(capacity) {
    if (!Number.isInteger(capacity) || capacity < 0) {
      throw new RangeError('capacity must be a non-negative integer');
    }
    this.capacity = capacity;
    this.cache = new Map();
  }
  has(key) { return this.cache.has(key); }
  get(key) {
    if (!this.cache.has(key)) return undefined;
    const value = this.cache.get(key);
    this.cache.delete(key);
    this.cache.set(key, value);
    return value;
  }
  put(key, value) {
    if (this.capacity === 0) return;
    if (this.cache.has(key)) this.cache.delete(key);
    else if (this.cache.size === this.capacity) {
      this.cache.delete(this.cache.keys().next().value);
    }
    this.cache.set(key, value);
  }
}
```

> [!example] 容量为 2 的淘汰过程
> | 操作 | 最新 → 最旧 | 返回或淘汰 |
> |---|---|---|
> | `put(A, 页面42)` | A | — |
> | `put(B, 页面41)` | B, A | — |
> | `get(A)` | A, B | 页面 42 |
> | `has(B)` | A, B | `true`，顺序不变 |
> | `put(C, 首页)` | C, A | 淘汰 B |
>
> 表按使用时间从新到旧列，`Map` 实际从最旧键开始迭代。

**键与“未命中”。** 键的相等沿用 `Map` 的 SameValueZero，`NaN` 与自身匹配，`+0` 与 `-0` 是同一个键。对象按引用比较，若每次都会新建描述同一页的对象，就要把报表号、游标等字段按同一约定编码成页面键。`get` 未命中和存入 `undefined` 时都返回 `undefined`，需要区分时先查 `has`。也可以采用[队列与栈一章介绍的空状态接口](#%E2%80%9C%E7%A9%BA%E2%80%9D%E6%80%8E%E6%A0%B7%E8%A1%A8%E7%A4%BA%EF%BC%8C%E6%89%8D%E4%B8%8D%E4%BC%9A%E5%92%8C%E5%AD%98%E5%85%A5%E7%9A%84%E5%80%BC%E6%B7%B7%E6%B7%86)。

### 为什么 `Map` 版的 O(1) 证明不了

假设按键查找、插入、删除已经采用[首章的哈希模型](#%E8%A7%84%E8%8C%83%E4%BF%9D%E8%AF%81%E4%B8%8E%E5%AE%9E%E7%8E%B0%E6%A8%A1%E5%9E%8B)，满容量时还要回答两个问题。一个是读 `.size` 要做多少工作。规范描述的是统计未删除的条目，引擎可以另维护计数。另一个是 `keys().next()` 多快能取到最旧的键。规范按插入顺序迭代并跳过删除项，若实现保留了被删除的槽，反复刷新后可能跳过多个槽。实际代价取决于引擎怎样维护这些信息。

小容量或实测延迟已满足要求时，可以保留只用 `Map` 的实现。需要直接给判满和取最旧项的操作计数时，可以自己维护条目数和最近使用顺序。

### 哈希表 + 双向链表：各管一件事

用 `Map` 从键找到节点，双向链表用 `prev` 和 `next` 把节点排成最近到最久，`count` 保存当前条目数。命中时，`Map` 给出要移动的节点，链表上的 `prev` 直接给出前驱。淘汰时，从链表末端拿到最旧节点，再用它携带的 `key` 删掉 `Map` 里的条目。

**不变量。** 每次操作结束后：

- `head` 与 `tail` 是不进 `Map` 的 sentinel (哨兵) 节点。非空时 `head.next` 是最近使用的节点，`tail.prev` 是最久未使用的节点；空时 `head.next === tail` 且 `tail.prev === head`。
- 每个真实节点在链上恰好出现一次，`Map` 里每个键恰好指向它的节点，`count` 等于两处的条目数。更新已有键和满时换一项都保持 `count`，还有空位时插入新键才把它加一。

哨兵让“在头部插入”和“摘除任一节点”都只有一种写法：真实节点的前后总有一个节点（可能是哨兵），不必为空表、首节点、尾节点分别写分支。

图和上表都从最近项读到最久项。第一行是刚放满时的 B、A。第二行的 `get(A)` 先把 A 的邻居 B 和 `tail` 接起来，再把 A 插到 `head` 后。此后 `tail.prev` 给出的就是 B。最后一行用 C 换掉 B，计数仍为 2，索引里是 A 和 C。

![容量为 2 的 LRU 双向链表在 put(A)、put(B) 之后，经 get(A) 和 put(C) 的三种状态](../../engineering-foundations/computation/resources/practical-data-structure-implementations-lru-linked-order.svg)

```javascript
class ListNode {
  constructor(key, value) { this.key = key; this.value = value; this.prev = null; this.next = null; }
}

class LinkedLRUCache {
  constructor(capacity) {
    if (!Number.isInteger(capacity) || capacity < 0) {
      throw new RangeError('capacity must be a non-negative integer');
    }
    this.capacity = capacity;
    this.nodes = new Map();
    this.count = 0;
    this.head = new ListNode(null, null);
    this.tail = new ListNode(null, null);
    this.head.next = this.tail;
    this.tail.prev = this.head;
  }
  has(key) { return this.nodes.has(key); }
  get(key) {
    const node = this.nodes.get(key);
    if (!node) return undefined;
    this.#unlink(node);
    this.#insertAfterHead(node);
    return node.value;
  }
  put(key, value) {
    if (this.capacity === 0) return;
    const existing = this.nodes.get(key);
    if (existing) {
      existing.value = value;
      this.#unlink(existing);
      this.#insertAfterHead(existing);
      return;
    }
    if (this.count === this.capacity) {
      const oldest = this.tail.prev;
      this.#unlink(oldest);
      this.nodes.delete(oldest.key);
    } else {
      this.count++;
    }
    const node = new ListNode(key, value);
    this.nodes.set(key, node);
    this.#insertAfterHead(node);
  }
  #insertAfterHead(node) {
    node.prev = this.head;
    node.next = this.head.next;
    this.head.next.prev = node;
    this.head.next = node;
  }
  #unlink(node) {
    node.prev.next = node.next;
    node.next.prev = node.prev;
  }
}
```

**成本。** 摘除改两条链接，插到表头改四条链接。取最旧项和用 `count` 判满各读一个字段，这些步骤都是 O(1)。`get` 还要按键做一次查找，`put` 还可能插入和删除索引条目。因此在可扩容哈希表模型下，`get` 是期望 O(1)，`put` 是期望均摊 O(1)。缓存 c 项时用 O(c + 1) 空间，每项有一个节点和两条链接。这个计数只涵盖容器操作，分配和垃圾回收要另测。

| | 只用 `Map` | `Map` + 双向链表 |
|---|---|---|
| 刷新命中项 | 删除再重设，顺序由 `Map` 内部维护 | `Map` 定位节点，再改固定几个指针 |
| 满容量淘汰 | 从 `.size` 读项数，建迭代器取最旧键 | 用 `count` 判满，`tail.prev` 直接给出最旧节点 |
| 完整操作成本 | 另依赖引擎的计数和迭代实现 | 哈希模型下，`get` 期望 O(1)，`put` 期望均摊 O(1) |
| 代价 | 代码短、状态少 | 多一组指针和每项一次节点分配 |

**链表在这里为什么不慢。** 链表遍历慢，是因为每一步都要等上一个节点的 `next` 读出来，见[同样是 O(n)，为什么连续扫描往往比链表遍历快？](#13.%20%E5%90%8C%E6%A0%B7%E6%98%AF%20O%28n%29%EF%BC%8C%E4%B8%BA%E4%BB%80%E4%B9%88%E8%BF%9E%E7%BB%AD%E6%89%AB%E6%8F%8F%E5%BE%80%E5%BE%80%E6%AF%94%E9%93%BE%E8%A1%A8%E9%81%8D%E5%8E%86%E5%BF%AB%EF%BC%9F)。LRU 从不遍历链表：`Map` 直接给出节点，每次操作只碰这个节点和它的两个邻居。若去掉 `Map` 改为沿链表找键，查找就回到 O(n)，指针追逐也回来了。

### 练习写法里的常见隐患

算法练习里常见一种只用数字键、不用 `Map` 的写法，有几处会改变结果的边界：

- **用 −1 表示未命中，却允许存 −1。** `get` 返回 −1 时分不清是“存的就是 −1”还是“没有这个键”。要么拒绝存哨兵值，要么返回带状态的结果，理由同[队列与栈一章](#5.%20%E5%BE%85%E5%A4%84%E7%90%86%E7%9A%84%E5%B7%A5%E4%BD%9C%E8%AF%A5%E7%94%A8%E9%98%9F%E5%88%97%E8%BF%98%E6%98%AF%E6%A0%88%EF%BC%8C%E5%90%84%E6%80%8E%E6%A0%B7%E5%AE%9E%E7%8E%B0%EF%BC%9F)对“空”的讨论。
- **用普通对象当索引。** 数字键经 ToPropertyKey 转成字符串，所以数字 `1` 和字符串 `"1"` 会指向同一个属性。`+0`/`-0`、多个 `NaN` 也各自归入同一个属性。直接在普通对象上读 `"constructor"` 还可能读到继承来的值，用 `Object.create(null)` 可建立无原型的索引。
- **把文本 ID 转成 Number。** 超出安全整数后不同的 ID 会舍入成同一个值：`Number("9007199254740993")` 得到 `9007199254740992`，与 `9007199254740992` 撞键。ID 应保持字符串。
- **不用哨兵。** 空表时 `head`、`tail` 都是 `null`，只有一个节点时二者指向同一节点；摘除和插入都要为这两种情况写分支，漏一处就会断链。

### 放进真实缓存前：键要包含授权范围

报表、账户或授权范围、过滤器和游标都可能改变返回内容，页面键要按实际会影响结果的字段编码。例如 A 是 `acct-17` 的报表 42，若只存成 `report-42`，同一浏览器切换账户后就可能命中上一账户的页面。本次请求的授权仍要单独检查。页面键与写后失效的设计见[加了缓存之后，读到的数据最多会旧多久？](#30.%20%E5%8A%A0%E4%BA%86%E7%BC%93%E5%AD%98%E4%B9%8B%E5%90%8E%EF%BC%8C%E8%AF%BB%E5%88%B0%E7%9A%84%E6%95%B0%E6%8D%AE%E6%9C%80%E5%A4%9A%E4%BC%9A%E6%97%A7%E5%A4%9A%E4%B9%85%EF%BC%9F)。

### 本章产出与回到主线

被淘汰的页面下次读取时会未命中，再回源获取。LRU 在命中时可能移动中间项。若只关心最早或最晚放进来的工作，取出时只要访问指定的一端。见[待处理的工作该用队列还是栈，各怎样实现？](#5.%20%E5%BE%85%E5%A4%84%E7%90%86%E7%9A%84%E5%B7%A5%E4%BD%9C%E8%AF%A5%E7%94%A8%E9%98%9F%E5%88%97%E8%BF%98%E6%98%AF%E6%A0%88%EF%BC%8C%E5%90%84%E6%80%8E%E6%A0%B7%E5%AE%9E%E7%8E%B0%EF%BC%9F)。

> [!info]- 来源
> - `Map` 的 SameValueZero 键相等、按插入顺序迭代、已有键 `set` 原位更新而删除后重设会追加到末尾、平均次线性访问要求、`.size` 按列表统计、逐项列表只是可观察语义模型（“最短的实现”“为什么 `Map` 版的 O(1) 证明不了”）：[ECMAScript 2026, §24.1、§24.1.3.3、§24.1.3.11–24.1.3.12、§24.1.5.1](https://tc39.es/ecma262/2026/multipage/keyed-collections.html)。
> - 对象属性名经 ToPropertyKey 转换、安全整数上界（“练习写法里的常见隐患”）：[ECMAScript 2026, §7.1.19 ToPropertyKey](https://tc39.es/ecma262/2026/multipage/abstract-operations.html#sec-topropertykey)、[§21.1.2.6 `Number.MAX_SAFE_INTEGER`](https://tc39.es/ecma262/2026/multipage/numbers-and-dates.html#sec-number.max_safe_integer)。
> - 容量 2 的状态表、两种实现的淘汰结果、`has` 不刷新、`Number("9007199254740993")` 的舍入：本页代码在 Node.js v26.13.1 上运行复算。
## 5. 待处理的工作该用队列还是栈，各怎样实现？

遍历分类树时，先处理同一层要用队列，沿收入分支一路走到工资则可以用栈。这两种结构都从一端取出下一项，差别是下一项应当是最早放进来的，还是最近放进来的。选定顺序后，实现还要回答两件事：怎样取出元素而省掉搬移，怎样区分空容器和存进去的 `null`、`undefined`。遍历如何选顺序见[树的遍历](#%E9%81%8D%E5%8E%86%E4%B8%80%E8%88%AC%E6%A0%91%EF%BC%9A%E9%80%92%E5%BD%92%E3%80%81%E6%98%BE%E5%BC%8F%E6%A0%88%E4%B8%8E%20head%20%E4%B8%8B%E6%A0%87%20BFS)。

### 顺序要求决定用队列还是栈

本章用两个小例子，它们对顺序的要求正好相反：

- **通知消费者**按到达顺序处理报表事件。`e07` 的通知先到，就先处理，再处理 `e03`。这里沿用事件 ID，排队依据是通知实际到达的先后。这是 first-in, first-out (FIFO，先进先出) 的 queue (队列)，从尾部加入，从头部取出。
- **表达式解析**处理 `f(a, g(b))` 时，每遇到左括号就记下它，遇到右括号就与最近一个尚未配对的左括号配对。这是 last-in, first-out (LIFO，后进先出) 的 stack (栈)：在同一端加入和取出。

两者的接口都很小（加入、取出、查看下一个、判空），难点在表示：队列要在两端操作，栈只用一端。

### 队列：怎样维护头、尾和空状态？

#### 链表队列

通知很少时，可以用数组尾部追加、头部取出。积压很长时，逐次移走数组首项会反复搬动剩下的通知，下节会算这笔成本。链表队列保持同样的取出顺序，用每项一个节点换取头尾更新时无需搬移其他项。`head` 指向最早入队的节点，`tail` 指向最新的节点，`length` 记项数。每次操作都要让这三个字段保持一致。

- 空队列时 `head` 与 `tail` 都是 `null`，`length` 为 0；
- 非空时 `tail.next` 是 `null`；
- 取出最后一项时，`head` 变成 `null`，`tail` 也必须同时清空，否则下一次入队会把新节点接到一个已经出队的节点后面。

![两个通知入队后依次出队；删除最后一项时 head 和 tail 都清空](../../engineering-foundations/computation/resources/queue-and-stack-representations-linked-queue.svg)

图的第 3、4 步可以一起看。每次出队都把 `head` 更新为原队首的 `next`。取出 `e07` 后还有 `e03`，`tail` 留在原位。取出 `e03` 后，`head` 和 `tail` 都清为 `null`，下一条通知入队时就会成为新队首。

```javascript
class LinkedQueue {
  constructor() {
    this.head = null;
    this.tail = null;
    this.length = 0;
  }
  get isEmpty() { return this.length === 0; }
  enqueue(value) {
    const node = { value, next: null };
    if (this.tail) this.tail.next = node;
    else this.head = node;
    this.tail = node;
    this.length++;
  }
  dequeue() {
    if (this.isEmpty) throw new RangeError('queue is empty');
    const value = this.head.value;
    this.head = this.head.next;
    if (!this.head) this.tail = null;
    this.length--;
    return value;
  }
  peek() {
    if (this.isEmpty) throw new RangeError('queue is empty');
    return this.head.value;
  }
}
```

`enqueue`、`dequeue`、`peek` 都只读写固定几个字段，单次 O(1)；这个界不计节点分配和垃圾回收的耗时。每项要多占一个节点和一个 `next` 引用。空队列上取值直接抛错，判空看 `length` 而不看值，所以 `null` 和 `undefined` 都能作为正常的队列值存入。

#### 用数组做队列：反复 `shift` 的代价与 head 下标

JavaScript 里最省事的队列是普通数组，`push` 入队、`shift` 出队。问题在 `shift`：按 ECMAScript 规定的步骤，它要把下标 1 到末尾的每个元素逐个前移一格。对起初有 n 项、之后只出队的普通密集数组，出空整个队列的搬移次数是

(n − 1) + (n − 2) + … + 1 = n(n − 1)/2 = Θ(n²)。

这是规范步骤的抽象计数，引擎不一定真的做这么多次物理复制，但规范也没有承诺更好的界。

可以让 `head` 指向下一项，每次出队只移动它。有效项从 `head` 开始，到数组末端为止，数量是 `items.length - head`。`head` 到达 `items.length` 时队列为空。

- **出队**：先读 `items[head]`，再把这个槽设为 `undefined` 以释放它对对象的引用，最后 `head++`。一次读、一次写、一次加法，O(1)。
- **判空看下标，不看槽值。** 把槽设为 `undefined` 不会删除这个下标，只说明它已在有效区间之外；存进去的 `undefined` 仍在区间之内，照样能出队。

长期使用时，已消费的槽仍占着数组下标，尽管里面对业务对象的引用已释放。下面的实现达到两个条件才压缩。已消费槽至少占一半，保证剩下要复制的项数不多于本轮已出队的项数。已消费槽还要达到 `COMPACT_MIN = 1024` 个，小队列可以积攒一些再复制。压缩后 `head` 归零，从头累计下次的出队次数。每次复制都能由这一轮的出队分摊，出队总成本均摊 O(1)。

![head 从 index 0 推到 1、再推到长度 2；第二个存储值即使是 undefined 仍可出队](../../engineering-foundations/computation/resources/queue-and-stack-representations-head-index-queue.svg)

图换用 `[null, undefined]` 来检查判空。第一次出队后，两个槽里的值都是 `undefined`，只有下标 1 仍在有效范围内。第二次出队后 `head` 到 2，等于数组长度。这里只有两项，未达到压缩阈值。

```javascript
const COMPACT_MIN = 1024;

class ArrayQueue {
  constructor() {
    this.items = [];
    this.head = 0;
  }
  get size() { return this.items.length - this.head; }
  enqueue(value) { this.items.push(value); }
  dequeue() {
    if (this.head === this.items.length) throw new RangeError('queue is empty');
    const value = this.items[this.head];
    this.items[this.head] = undefined;
    this.head++;
    if (this.head >= COMPACT_MIN && this.head * 2 >= this.items.length) {
      this.items = this.items.slice(this.head);
      this.head = 0;
    }
    return value;
  }
}
```

一次性的遍历（例如对一棵树或一张图做 BFS，队列用完即弃）只需要 `head` 下标，不必清槽和压缩：用 `for (let head = 0; head < queue.length; head++)` 读队首，循环里继续 `push` 新项即可。

#### 有界队列：环形缓冲区

如果队列最多积压 `capacity` 项，可以预留一个固定数组。出队后留下的槽等下次绕回来再用，省掉链表每项的节点分配，也省掉数组压缩。这种 ring buffer (环形缓冲区) 按逻辑顺序从队首读，读到物理数组末端就回到下标 0。除了固定数组，只需记两个数。

- `head` 指向下次出队时读的槽，取值为 `[0, capacity)`。
- `size`：有效项数，取值 `[0, capacity]`。

队首后第 j 步的物理下标是 `(head + j) % capacity`，取余把走过末端的位置绕回数组内。j 从 0 数到 `size - 1` 是有效项，再往后一步就是下一个写入位置 `tail = (head + size) % capacity`。出队清空队首并前移 `head`，同时把 `size` 减一。入队写到 `tail` 并把 `size` 加一。两者都只改一个槽和固定几个字段，成本为 O(1)。

关键在空与满的区分：队空和队满时，`tail` 都与 `head` 重合，所以不能用 `head === tail` 判断，只能看 `size`。用通知事件走一遍，状态写作 `(head, size, tail)`，`capacity = 4`（`e21` 是为演示绕回而加的合成事件）：

| 步骤 | 槽 0..3 | `(head, size, tail)` |
|---|---|---|
| `e07`、`e03`、`e11` 已在队 | `e07` `e03` `e11` 空 | (0, 3, 3) |
| 出队 `e07` | 空 `e03` `e11` 空 | (1, 2, 3) |
| 入队 `e18`，写入槽 3 | 空 `e03` `e11` `e18` | (1, 3, 0) |
| 入队 `e21`，绕回槽 0，队满 | `e21` `e03` `e11` `e18` | (1, 4, 1) |
| 依次读出 `e03`、`e11`、`e18`、`e21` | 全空 | (1, 0, 1) |

最后两行 `head` 与 `tail` 都等于 1。`size` 为 4 时四槽全满，`size` 为 0 时全空。图画到满队这一步，可以沿下标 1、2、3、0 核对下一轮取出的四项。

![容量为 4 的环形队列先出队 e07，再将 e18、e21 写入槽 3 和绕回后的槽 0；队满时 head 与 tail 都指向槽 1](../../engineering-foundations/computation/resources/queue-and-stack-representations-ring-buffer.svg)

队满时有两种策略：拒绝新项（下面的实现返回 `false`，让调用方决定等待、丢弃还是报错），或扩容。扩容按几何倍增时，触发的那一次要把全部项按逻辑顺序复制到新数组，O(capacity)，连续入队均摊 O(1)。服务里的等待队列通常选拒绝：队列有界，满了就把“慢下来”的信号还给生产者，而不是让内存无限增长；这条原则在服务层怎样落成 `429`/`503`，见[容量与准入一章](#47.%20%E4%B8%80%E6%9D%A1%E5%BC%82%E6%AD%A5%E7%AE%A1%E7%BA%BF%E8%83%BD%E6%8E%A5%E5%A4%9A%E5%B0%91%E5%B7%A5%E4%BD%9C%EF%BC%8C%E8%B6%85%E5%87%BA%E6%97%B6%E5%9C%A8%E5%93%AA%E9%87%8C%E6%8B%92%E7%BB%9D%EF%BC%9F)。

> [!example]- 可运行：固定容量的环形队列
> ```javascript
> class RingQueue {
>   constructor(capacity) {
>     if (!Number.isSafeInteger(capacity) || capacity <= 0) {
>       throw new RangeError('capacity must be a positive integer');
>     }
>     this.items = new Array(capacity);
>     this.head = 0;
>     this.size = 0;
>   }
>   get capacity() { return this.items.length; }
>   get tail() { return (this.head + this.size) % this.capacity; }
>   enqueue(value) {
>     if (this.size === this.capacity) return false;
>     this.items[this.tail] = value;
>     this.size++;
>     return true;
>   }
>   dequeue() {
>     if (this.size === 0) throw new RangeError('queue is empty');
>     const value = this.items[this.head];
>     this.items[this.head] = undefined;
>     this.head = (this.head + 1) % this.capacity;
>     this.size--;
>     return value;
>   }
> }
>
> const ring = new RingQueue(4);
> const state = () => `(${ring.head},${ring.size},${ring.tail})`;
> for (const id of ['e07', 'e03', 'e11']) ring.enqueue(id);
> console.log(state());                       // (0,3,3)
> ring.dequeue();         console.log(state()); // (1,2,3)
> ring.enqueue('e18');    console.log(state()); // (1,3,0)
> ring.enqueue('e21');    console.log(state()); // (1,4,1)
> console.log(ring.enqueue('e30'));           // false：队满
> while (ring.size) ring.dequeue();
> console.log(state());                       // (1,0,1)
> ```

#### “空”怎样表示，才不会和存入的值混淆

上面三种队列都在空时抛错，并且判空看计数或下标，而不看取出的值。这是接口设计的一部分：取值操作必须让调用方分清“取到了一个值”和“容器是空的”。常见做法有三种：

| 做法 | 例子 | 能否存 `null`/`undefined` | 调用方要做什么 |
|---|---|---|---|
| 空时抛错 | `dequeue()` 抛 `RangeError` | 能 | 先查 `isEmpty`/`size`，或捕获异常 |
| 返回哨兵值 | 空时 `poll()` 返回 `null` | 可以存 `undefined`。若也存 `null`，返回值有歧义 | 允许存哨兵值时，取之前先查 `size` |
| 返回带状态的结果 | `{ ok: true, value }` / `{ ok: false }`；或把值包进记录对象 | 能 | 只看返回值即可判断 |

若调用方只看 `poll()` 的返回值，哨兵值就要排除在允许存入的值之外。下面的 TypeScript 例子把 `null` 留给空队列。仅写 `offer(val: number)` 时，要启用 `strictNullChecks` 才会在编译期拒绝 `offer(null)`。另一种做法是把所有值包进记录，调用者看有没有拿到记录即可判断。后面的[优先队列](#%E5%AE%9E%E7%8E%B0%EF%BC%9A%E4%B8%80%E4%BB%BD%E4%BA%8C%E5%8F%89%E5%A0%86%EF%BC%8C%E4%B8%89%E7%A7%8D%E7%94%A8%E6%B3%95)就允许任务记录中的 `value` 为 `null`。

> [!example]- 对照：空时返回 `null` 哨兵的数字队列（TypeScript）
> ```typescript
> interface QueueNode { val: number; next: QueueNode | null; }
>
> class NullableNumberQueue {
>   private head: QueueNode | null = null;
>   private tail: QueueNode | null = null;
>   private length = 0;
>   offer(val: number): void {
>     const node: QueueNode = { val, next: null };
>     if (this.tail) this.tail.next = node;
>     else this.head = node;
>     this.tail = node;
>     this.length++;
>   }
>   poll(): number | null {           // 空时返回 null：调用方要先查 size
>     if (!this.head) return null;
>     const value = this.head.val;
>     this.head = this.head.next;
>     if (!this.head) this.tail = null;
>     this.length--;
>     return value;
>   }
>   get size(): number { return this.length; }
> }
> ```
> 开启 `strictNullChecks` 时，`offer(null)` 在编译期被拒绝；关闭时它能通过编译，`poll()` 的 `null` 就有了两种含义。

### 栈：怎样保留最近未完成的工作？

栈只在一端操作，用数组末端的 `push`/`pop` 即可。在几何扩容的动态数组模型下，`push` 偶尔因扩容复制而变慢，均摊 O(1)；末尾 `pop` 不移动其他元素，O(1)。和队列一样，下面的 `Stack` 在空时抛错，所以存进去的 `undefined` 不会被误当成空栈。

#### 括号匹配：栈顶就是最近一个未闭合的左括号

只检查一种括号有没有配平，可以用一个计数器，确保任何前缀都没有多出的右括号，最后计数回到零。多种括号混用时，即使分别计数，`([)]` 也会被放行。要检查嵌套顺序并返回配对位置，就得记住尚未闭合的括号，新增的空间随嵌套深度增长。

扫描文本时，左括号入栈；遇到右括号就看栈顶：栈顶正是最近一个尚未闭合的左括号，类型相符就弹出并记下这一对，否则不匹配。两种失败各有位置：遇到右括号时栈已空或类型不符，错在这个右括号；扫描结束栈里还有项，错在栈顶那个未闭合的左括号。

对 `f(a, g(b))`，各字符下标是 `f`0、`(`1、`a`2、`,`3、空格 4、`g`5、`(`6、`b`7、`)`8、`)`9：

![在 f(a, g(b)) 中，两个左括号依次 push，两个右括号按最近未完成项依次 pop](../../engineering-foundations/computation/resources/queue-and-stack-representations-nested-expression-stack.svg)

图中栈项按它开启的调用标成 `f(`、`g(`；代码里每项记录括号字符和下标。下标 1 的 `(` 入栈，下标 6 的 `(` 入栈；下标 8 的 `)` 弹出 6，得到一对 `[6, 8]`；下标 9 的 `)` 弹出 1，得到 `[1, 9]`，栈变空，匹配成功。

```javascript
class Stack {
  constructor() { this.items = []; }
  get isEmpty() { return this.items.length === 0; }
  push(value) { this.items.push(value); }
  pop() {
    if (this.isEmpty) throw new RangeError('stack is empty');
    return this.items.pop();
  }
  peek() {
    if (this.isEmpty) throw new RangeError('stack is empty');
    return this.items[this.items.length - 1];
  }
}

const OPEN_FOR = new Map([[')', '('], [']', '['], ['}', '{']]);

function matchBrackets(text) {
  const open = new Stack();
  const pairs = [];
  for (let i = 0; i < text.length; i++) {
    const ch = text[i];
    if (ch === '(' || ch === '[' || ch === '{') {
      open.push({ ch, index: i });
    } else if (OPEN_FOR.has(ch)) {
      if (open.isEmpty || open.peek().ch !== OPEN_FOR.get(ch)) {
        return { ok: false, index: i };
      }
      pairs.push([open.pop().index, i]);
    }
  }
  if (!open.isEmpty) return { ok: false, index: open.peek().index };
  return { ok: true, pairs };
}

console.log(matchBrackets('f(a, g(b))')); // { ok: true, pairs: [ [ 6, 8 ], [ 1, 9 ] ] }
console.log(matchBrackets('f(a, g(b)'));  // { ok: false, index: 1 }：下标 1 的 ( 未闭合
console.log(matchBrackets('f(a])'));      // { ok: false, index: 3 }：] 与栈顶 ( 不符
```

扫描 n 个 UTF-16 码元，总时间 O(n)。每个左括号最多入栈、出栈各一次，栈空间随嵌套深度增长。成功时还要为每对括号存一条输出。代码返回的是字符串原有的码元下标，ASCII 括号各占一个码元。如果界面要报告用户眼中的第几个字符，需要转换位置单位，见[文本算法应按码元、码点还是字素簇处理？](#9.%20%E6%96%87%E6%9C%AC%E7%AE%97%E6%B3%95%E5%BA%94%E6%8C%89%E7%A0%81%E5%85%83%E3%80%81%E7%A0%81%E7%82%B9%E8%BF%98%E6%98%AF%E5%AD%97%E7%B4%A0%E7%B0%87%E5%A4%84%E7%90%86%EF%BC%9F)。

#### 显式栈怎样代替递归？

括号匹配也可以写成递归下降：每遇到一个左括号就递归调用一次，处理完内层再返回。这样每层嵌套占一帧调用栈，而调用栈的大小由运行时限制，与可用内存无关。在 Node.js v26.13.1 的默认设置下，本页用一个每层递归一次的函数处理 20 万层嵌套的 `((…))`，抛出 `RangeError: Maximum call stack size exceeded`；上面的 `matchBrackets` 处理同一输入正常返回 20 万对。

深度可控且递归能直接表达处理顺序时，继续用递归就够了。处理深度由输入决定的数据时，可以把待恢复的工作存在数组里。比如 `g(b)` 闭合后，弹出内层的左括号，下面仍留着外层 `f(` 的位置，这就相当于从内层调用返回到外层，知道接下来要配哪一个括号。

- **栈项存“回来之后要继续做什么”。** 括号匹配只需记住左括号的类型和位置；树的遍历要记住节点，必要时还要记住下一个该处理的孩子或“子树是否已展开”。
- **压栈顺序决定访问顺序。** 栈后进先出，要按从左到右的顺序访问孩子，就把孩子从右到左压栈。
- **按留存的待处理项计空间。** 括号示例保留每层一个待配对位置，空间随深度增长。若一次把树节点的全部孩子压栈，待处理项还取决于宽度。显式栈占用堆内存，能绕开运行时对调用栈帧数的限制。

递归 DFS 与显式栈 DFS 的对照代码、用显式栈取二叉搜索树的中序第 k 小，见[怎样遍历一棵树，又怎样把扁平记录安全地还原成树？](#3.%20%E6%80%8E%E6%A0%B7%E9%81%8D%E5%8E%86%E4%B8%80%E6%A3%B5%E6%A0%91%EF%BC%8C%E5%8F%88%E6%80%8E%E6%A0%B7%E6%8A%8A%E6%89%81%E5%B9%B3%E8%AE%B0%E5%BD%95%E5%AE%89%E5%85%A8%E5%9C%B0%E8%BF%98%E5%8E%9F%E6%88%90%E6%A0%91%EF%BC%9F)；图搜索中的回溯也沿用这里的规则，见[搜索状态图时，何时永久标记节点，何时必须回退？](#11.%20%E6%90%9C%E7%B4%A2%E7%8A%B6%E6%80%81%E5%9B%BE%E6%97%B6%EF%BC%8C%E4%BD%95%E6%97%B6%E6%B0%B8%E4%B9%85%E6%A0%87%E8%AE%B0%E8%8A%82%E7%82%B9%EF%BC%8C%E4%BD%95%E6%97%B6%E5%BF%85%E9%A1%BB%E5%9B%9E%E9%80%80%EF%BC%9F)。

### 本章产出与下一步

FIFO 一旦知道队首就能取到下一条。若后来的任务更紧急，下一条可能在待处理列表的任何位置。下一章把“当前最紧急”保持在一个已知位置，同优先级才沿用先到先出的次序。见[不断加入任务时，怎样持续取出最高优先级？](#6.%20%E4%B8%8D%E6%96%AD%E5%8A%A0%E5%85%A5%E4%BB%BB%E5%8A%A1%E6%97%B6%EF%BC%8C%E6%80%8E%E6%A0%B7%E6%8C%81%E7%BB%AD%E5%8F%96%E5%87%BA%E6%9C%80%E9%AB%98%E4%BC%98%E5%85%88%E7%BA%A7%EF%BC%9F)。

> [!info]- 来源
> - `Array.prototype.pop`/`push`/`shift` 的规范步骤（“用数组做队列”“栈”）：[ECMAScript 2026, §23.1.3.22–23、§23.1.3.27](https://tc39.es/ecma262/2026/multipage/indexed-collections.html)；`shift` 对普通密集数组逐个前移后续下标。标准描述的是可观察步骤，不规定引擎做同样多次物理搬移。
> - 链表实现的栈与队列每次操作最坏常数时间、resizing array 实现任意 N 次操作总时间与 N 成正比（“链表队列”“有界队列”“栈”）：[Sedgewick & Wayne, *Algorithms*, 4th ed., §1.3 Bags, Queues, and Stacks](https://algs4.cs.princeton.edu/13stacks/)、[§1.4 Analysis of Algorithms](https://algs4.cs.princeton.edu/14analysis/)。
> - `strictNullChecks` 关闭时忽略 `null`/`undefined`、开启后作为独立类型检查（“‘空’怎样表示”）：[TypeScript TSConfig Reference: strictNullChecks](https://www.typescriptlang.org/tsconfig/strictNullChecks.html)。
> - 环形缓冲区状态表、`f(a, g(b))` 配对结果、20 万层嵌套的递归与显式栈对比：本页代码在 Node.js v26.13.1 上运行复算。
## 6. 不断加入任务时，怎样持续取出最高优先级？

普通队列让最早到的任务先执行。现在新增的任务可能更紧急，调度器每次有空位都要取当前优先级最高的一项。这是 priority queue (优先队列) 提供的操作。binary heap (二叉堆) 把极值放在已知的位置，插入和取出后只需沿一条路径修复顺序。本章用同一批任务说明怎样修复、怎样安排同级先后，再用一个小堆筛出前 K 名。这份堆实现稍后也用来[选择最短距离的顶点](#Dijkstra%EF%BC%9A%E5%87%BA%E5%A0%86%E6%89%8D%E5%AE%9A%E5%9E%8B%EF%BC%8C%E8%BF%87%E6%9C%9F%E9%A1%B9%E8%B7%B3%E8%BF%87)。

### 何时用优先队列，而不是排序

一个后台调度器不断收到任务，每当有执行资源空出来，就取当前最紧急的一项。可以把任务放在无序数组里，每次扫描找最大值，积压 n 项就要检查 n 项。也可以让数组始终有序，取最大值只需访问末项，但插入时可能搬动近 n 项。二叉堆保留数组存储，只维护足以找出极值的父子顺序，插入和取出都要修复局部顺序。这样省下完整的排序，代价是不能直接按下标读第几优先的任务。积压始终很少时，扫描更容易实现。

判断用哪一种：

- **元素持续到达，每次只要当前极值。** 用堆实现优先队列，插入和取出各做 O(log n) 次比较。
- **元素一开始全部已知，最终要完整排序**：直接排序一次更简单。
- **n 很大，只要前 K 名**：用容量为 K 的堆，只保留 K 个候选，见下文 Top K。

### 堆序：数组上的完全二叉树

本节用 max heap (最大堆)，优先级数值越大，任务越紧急。堆的形状是一棵 complete binary tree (完全二叉树)，前几层填满，最后一层靠左填。把节点一层一层、每层从左到右写进数组，后续节点就紧挨在已写节点后面。下标从 0 起算，父子位置由下标决定。

- 下标 `i` 的两个孩子是 `2i + 1` 和 `2i + 2`；
- `i > 0` 的父节点是 `floor((i − 1) / 2)`。

完全二叉树没有空洞，所以不需要指针，下标算术就能找到父子。

heap order (堆序) 只要求一件事：每个父项的优先级不低于它的孩子。比较关系可以传递，沿任何一条路径往上都不会变低，所以根就是全体的最高项。除此之外没有别的顺序：兄弟之间、不同子树之间都没有约定，数组整体也不是排好序的。

调度器依次收到 A(5)、B(5)、C(8)、D(2)。同级时照上一章的 FIFO，先到的任务先出。图中 `seq` 就是从 0 开始的到达序号，只在优先级相同时参与比较。先看前三个任务入堆后的布局。

![插入 C 后最大堆的树节点、数组下标和层序数组对应](../../engineering-foundations/computation/resources/heaps-and-priority-queues-array-tree.svg)

图中箭头连接父子，下面三格把这棵树按层写成数组。C(8) 在根，B(5) 在下标 1，A(5) 在下标 2。同级的 A、B 此时各自在一侧，下面从两个孩子中选更优项时，才用序号选出先到的 A。

### 插入上浮，取出下沉

插入和取出都先保持完全二叉树的形状，再修复受影响的父子关系。交换发生在一条向上或向下的路径上，其余子树仍保持堆序。

- **插入（上浮）**：新项放在数组末尾，与父项比较；比父项高就交换，继续向上，直到父项不低于它或到达根。
- **取出（下沉）**。记下要返回的根，把末项移到根填空缺。子树内部原有的顺序仍在，只需检查这个新父项。若有孩子更优，交换时挑更优的那个，让新父项同时胜过两侧。若挑较差的孩子，另一侧仍可能比新父项更优。然后沿被换下去的位置继续。

完整走一遍。同优先级时到达较早者优先（规则见下一节）：

| 操作 | 堆数组（层序） | 发生的修复 |
|---|---|---|
| 插入 A(5) | [A(5)] | 只有根，无需调整 |
| 插入 B(5) | [A(5), B(5)] | B 与父项 A 同为 5，A 先到，不交换 |
| 插入 C(8) | [C(8), B(5), A(5)] | C 放在下标 2，高于父项 A，上浮到根 |
| 插入 D(2) | [C(8), B(5), A(5), D(2)] | D 放在下标 3，低于父项 B，留在原处 |
| 取出 | [A(5), B(5), D(2)] | 返回 C；末项 D 移到根，孩子 B、A 都高于 D，二者同为 5 而 A 先到，D 与右孩子 A 交换 |

n ≥ 1 时，完全二叉树第 H 层开始出现要有至少 2ᴴ 个节点，所以树高是 `H = floor(log₂ n)`。上浮和下沉最多走 H 层，比较和交换次数都是 O(log n)。`peek` 只读根，堆用 n 个槽。若把动态数组扩容也计入，`push` 的总成本是均摊 O(log n)，触发扩容的单次追加还可能复制 O(n) 项。参见[首章的均摊口径](#%E4%B8%89%E7%A7%8D%E7%95%8C%E5%90%84%E6%89%BF%E8%AF%BA%E4%BB%80%E4%B9%88)。

### 一次建堆为什么是 O(n)

如果元素一开始就全部已知，逐个 `push` 最坏累计 O(n log n)。也可以直接把数组当成一棵形状正确的树，再自底向上做 heapify (建堆)。节点 i 有孩子的条件是 `2i + 1 < n`，最后一个这样的下标是 `floor(n/2) − 1`。从这里向前逐个下沉。处理到某个父节点时，两个孩子的子树都已成为堆，下沉只需修复这个父节点，于是整棵子树也成为堆。

总成本按每个节点**能够下沉几层**算。每走一层只需常数次比较或交换。能下沉至少一层的节点最多 n/2 个，能下沉至少两层的最多 n/4 个。一般地，沿节点 i 的左孩子连续走 h 层，到达这一层最左的后代，下标是 `2^h(i + 1) − 1`。完全二叉树从左填充，只要这一层还有后代，这个下标就必须小于 n。因此能下沉至少 h 层的节点至多有 `floor(n / 2^h)` 个。

一个能下沉三层的节点在前三项各计一次。把有限层的上界 n/2、n/4、n/8、… 相加，和小于 n。加上逐个检查父节点，建堆总时间是 O(n)。这要求一开始就拿到整批元素。如果任务陆续到来且随时需要取出，就继续逐项 `push`。

### 同优先级谁先出：次级键与严格弱序

要看为什么需要序号，可以单独设三个同为 5 的任务 P、Q、R。若平级时从不交换，依次入堆后 P 在根。取出 P 时，末项 R 会搬到根；它和 Q 同级，留在原位，结果按 P、R、Q 取出。要让同级也按 FIFO，就给每项存一个递增的 `sequence`。优先级决定主顺序，同级时用序号小的项优先。

堆用局部父子关系推出根是最高项，依赖比较结果一路传递。比较函数 `higher(a, b)` 表示 a 应排在 b 前，必须构成 strict weak ordering (严格弱序)。

- 没有元素比自身优先；
- 优先关系可传递：a 先于 b、b 先于 c，则 a 先于 c；
- 两项互不优先时视为同档，同档关系也可传递。

此外，元素留在堆中期间，它参与比较的字段不能改变。改了某个任务的优先级而不调整堆，堆序就可能在那一处被破坏，根不再一定是最高项；要么把它删掉重新插入，要么重建整个堆。

`sequence` 在实现里用 BigInt，使长期递增的序号仍能精确比较。上述堆复杂度数的是比较次数。每次比较大整数的位数成本可按[首章的数值口径](#%E6%95%B0%E5%80%BC%E8%A1%A8%E7%A4%BA%EF%BC%9A%E5%AE%89%E5%85%A8%E6%95%B4%E6%95%B0%E4%B8%8E%E4%BD%8D%E6%95%B0%E6%88%90%E6%9C%AC)另计。

### Top K：根是淘汰线

调度时要取当前最优，筛选时要持续保留前 K 名。如果一百万项陆续到来而只要前十，可以全部保留，结束后排序。也可以只留最有希望的十项。用 min heap (最小堆) 把保留集合里最差的一项放在根，即分数最低且同分时到得最晚。新候选只需与这条淘汰线比较，越过它才挤掉根。

- 堆未满 K 项时，直接插入候选；
- 堆满后，只有候选分数严格高于根时，才取出根、插入候选；与根同分的新候选直接丢弃，因为根比它先到。

这里换成独立的评分样例，便于同时检查同分和跨过淘汰线的情形。依次读入 A(8)、B(5)、C(5)、D(7)、E(1)，取 K = 3。

| 读入 | 保留集合 | 根（淘汰线） | 动作 |
|---|---|---|---|
| A(8) | A | A(8) | 未满，插入 |
| B(5) | A、B | B(5) | 未满，插入 |
| C(5) | A、B、C | C(5) | 插入后已满；B、C 同分，较晚的 C 是淘汰线 |
| D(7) | A、D、B | B(5) | 7 高于根 5，取出 C、插入 D |
| E(1) | 不变 | B(5) | 1 不高于根，丢弃 |

最后把保留的三项按分数降序、同分按先后排序，得到 A、D、B。

当 K > 0 且 n > 0 时，实际最多保留 `k' = min(K, n)` 项。每项候选至多触发一次取出和一次插入，共 O(n log(k' + 1)) 次比较。加 1 让单项堆也按常数工作计。若结果还要有序，再对 k' 项排序，按比较排序模型需 O(k' log(k' + 1))。额外空间是 O(k')，输入数组另计。K = 0 时直接得到空结果，下面的批处理示例仍先校验输入。如果 K 接近 n 且最终要全部排序，可以直接走[排序](#8.%20%E5%88%86%E5%8C%BA%E6%80%8E%E6%A0%B7%E6%94%B9%E5%8F%98%E5%BF%AB%E9%80%9F%E6%8E%92%E5%BA%8F%E7%9A%84%E6%97%B6%E9%97%B4%E5%92%8C%E7%A9%BA%E9%97%B4%E4%BB%A3%E4%BB%B7%EF%BC%9F)。

### 实现：一份二叉堆，三种用法

实现分两层，各自的接口边界如下：

- **`BinaryHeap(higher)` 只管结构。** 比较规则由调用者注入，`higher` 不是函数时抛 `TypeError`。最大堆、最小堆、带次级键的稳定堆，都只是换一个 `higher`。
- **空堆返回 `null`。** 直接使用 `BinaryHeap` 时，把 `null` 留给空结果。`StableMaxPriorityQueue` 存冻结的记录 `{ priority, sequence, value }`，可以把 `null` 作为记录里的任务值。冻结也使拿到记录的调用方无法修改比较字段。接口设计见[队列怎样表示空](#%E2%80%9C%E7%A9%BA%E2%80%9D%E6%80%8E%E6%A0%B7%E8%A1%A8%E7%A4%BA%EF%BC%8C%E6%89%8D%E4%B8%8D%E4%BC%9A%E5%92%8C%E5%AD%98%E5%85%A5%E7%9A%84%E5%80%BC%E6%B7%B7%E6%B7%86)。
- **`toArray()` 返回堆布局的浅拷贝，不是排序结果。** `topK` 拿到它之后还要再排序一次。
- **输入校验。** 优先级和分数必须是有限的 Number，`K` 必须是非负安全整数；`topK` 先校验整批输入再开始筛选，返回原对象的引用，不改写输入数组。`topK` 的序号是数组下标，不会越过安全整数，所以用普通 Number。

> [!example]- 可运行：二叉堆、稳定最大优先队列与 Top K
> ```javascript
> class BinaryHeap {
>   constructor(higher) {
>     if (typeof higher !== 'function') throw new TypeError('higher must be a function');
>     this.higher = higher;
>     this.items = [];
>   }
>   get size() { return this.items.length; }
>   peek() { return this.items.length === 0 ? null : this.items[0]; }
>   push(value) {
>     const items = this.items;
>     items.push(value);
>     let i = items.length - 1;
>     while (i > 0) {
>       const parent = Math.floor((i - 1) / 2);
>       if (!this.higher(items[i], items[parent])) break;
>       [items[i], items[parent]] = [items[parent], items[i]];
>       i = parent;
>     }
>   }
>   pop() {
>     const items = this.items;
>     if (items.length === 0) return null;
>     const root = items[0];
>     const last = items.pop();
>     if (items.length > 0) {
>       items[0] = last;
>       let i = 0;
>       while (true) {
>         const left = 2 * i + 1;
>         const right = left + 1;
>         let best = i;
>         if (left < items.length && this.higher(items[left], items[best])) best = left;
>         if (right < items.length && this.higher(items[right], items[best])) best = right;
>         if (best === i) break;
>         [items[i], items[best]] = [items[best], items[i]];
>         i = best;
>       }
>     }
>     return root;
>   }
>   toArray() { return this.items.slice(); }
> }
>
> class StableMaxPriorityQueue {
>   constructor() {
>     this.sequence = 0n;
>     this.heap = new BinaryHeap((a, b) =>
>       a.priority > b.priority ||
>       (a.priority === b.priority && a.sequence < b.sequence)
>     );
>   }
>   get size() { return this.heap.size; }
>   peek() { return this.heap.peek(); }
>   push(priority, value) {
>     if (!Number.isFinite(priority)) throw new TypeError('priority must be finite');
>     this.heap.push(Object.freeze({ priority, sequence: this.sequence, value }));
>     this.sequence += 1n;
>   }
>   pop() { return this.heap.pop(); }
> }
>
> function topK(values, k) {
>   if (!Array.isArray(values)) throw new TypeError('values must be an array');
>   if (!Number.isSafeInteger(k) || k < 0) throw new RangeError('k must be a non-negative safe integer');
>   for (const item of values) {
>     if (!item || !Number.isFinite(item.score)) {
>       throw new TypeError('values must contain items with finite scores');
>     }
>   }
>   if (k === 0 || values.length === 0) return [];
>   const worstFirst = (a, b) =>
>     a.score < b.score || (a.score === b.score && a.sequence > b.sequence);
>   const heap = new BinaryHeap(worstFirst);
>   for (let i = 0; i < values.length; i++) {
>     const candidate = { score: values[i].score, sequence: i, value: values[i] };
>     if (heap.size < k) {
>       heap.push(candidate);
>     } else if (candidate.score > heap.peek().score) {
>       heap.pop();
>       heap.push(candidate);
>     }
>   }
>   return heap.toArray()
>     .sort((a, b) => b.score - a.score || a.sequence - b.sequence)
>     .map(item => item.value);
> }
>
> const tasks = new StableMaxPriorityQueue();
> tasks.push(5, 'A');
> tasks.push(5, 'B');
> tasks.push(8, 'C');
> tasks.push(2, 'D');
> console.log(tasks.pop().value); // C
> console.log(tasks.pop().value); // A
> console.log(tasks.pop().value); // B
> console.log(tasks.pop().value); // D
> console.log(tasks.pop());       // null
>
> const scored = [
>   { id: 'A', score: 8 }, { id: 'B', score: 5 }, { id: 'C', score: 5 },
>   { id: 'D', score: 7 }, { id: 'E', score: 1 },
> ];
> console.log(topK(scored, 3).map(t => t.id)); // [ 'A', 'D', 'B' ]
> console.log(topK(scored, 0));                // []
> ```

### 本章产出与下一步

堆能迅速交出当前极值。若已知的是整页数据的顺序，还能回答某个键该插入哪里，因为一次比较能排除相邻的一整批位置。下一章回到报表 42 的事件页，沿这个区别看[二分查找和双指针](#7.%20%E6%9C%89%E5%BA%8F%E6%95%B0%E6%8D%AE%E6%80%8E%E6%A0%B7%E8%AE%A9%E4%BA%8C%E5%88%86%E6%9F%A5%E6%89%BE%E5%92%8C%E5%8F%8C%E6%8C%87%E9%92%88%E5%AE%89%E5%85%A8%E6%8E%92%E9%99%A4%E5%80%99%E9%80%89%EF%BC%9F)。

> [!info]- 来源
> - 完全二叉树用数组表示，上浮和下沉修复堆序，自底向上 heapify 的比较次数为线性。书中用 1 起始下标，本页用 0 起始下标，按能下沉至少 h 层的节点数求和。[Sedgewick & Wayne, *Algorithms*, 4th ed., §2.4 Priority Queues](https://algs4.cs.princeton.edu/24pq/)
> - 用到达序号作次级键实现稳定优先队列（“同优先级谁先出”）：[*Algorithms*, 4th ed., §2.5 的 StableMinPQ.java](https://algs4.cs.princeton.edu/25applications/StableMinPQ.java.html)。
> - `Array.prototype.sort` 的比较器一致性与稳定性（“Top K”最终排序）：[ECMAScript 2026, §23.1.3.30](https://tc39.es/ecma262/2026/multipage/indexed-collections.html#sec-array.prototype.sort)；复杂度按比较排序模型计，口径见首章。
> - 操作表、Top K 表与代码输出由本页在 Node.js v26.13.1 上运行复算。
## 7. 有序数据怎样让二分查找和双指针安全排除候选？

堆把当前极值放在根上，报表 42 的事件页有完整的顺序，可以回答“新键应该插在哪两条记录之间”。整页 1,024 条，按 `(occurred_at, event_id)` 升序，二分最坏只需探测 11 条。本章展开每次比较后可以排除什么，再看这个理由怎样用在翻页和两数配对上。探测上限见[首章](#Big-O%20%E6%95%B0%E7%9A%84%E6%98%AF%E4%BB%80%E4%B9%88)。

逐轮演算沿用首章的四项演示页。下文的 `events` 指表中的四条记录，代码比较完整的 UTC 时间串，写 `(09:02, e08)` 时只缩写显示时分。

| 下标 | `occurred_at` | `event_id` |
|---:|---|---|
| 0 | `2026-11-12T09:00:00.000Z` | `e07` |
| 1 | `2026-11-12T09:02:00.000Z` | `e03` |
| 2 | `2026-11-12T09:02:00.000Z` | `e11` |
| 3 | `2026-11-12T09:05:00.000Z` | `e18` |

### 排除候选要靠三件事一致

二分查找每看一个中点，都要判断哪一侧可以丢弃。先确定要找的是元素还是边界，再用数据顺序和比较规则证明这个判断。

1. **数据顺序**：数组已按某个比较器升序排好。
2. **比较器**：查找用的比较器与排序时的是同一个。它对同一对值总给出相同的正负号，结果可传递，能定义一致的顺序。
3. **目标与返回约定**：查找相等项可以在相等时停止。求第一个相等项或求下一条的起点遇到相等还要继续，两种边界推进的方向也不同。

事件页的比较器先比时间，时间相同再比 ID：

~~~javascript
function compareEvent(a, b) {
  if (a.occurred_at < b.occurred_at) return -1;
  if (a.occurred_at > b.occurred_at) return 1;
  if (a.event_id < b.event_id) return -1;
  if (a.event_id > b.event_id) return 1;
  return 0;
}
~~~

这里直接比较字符串，是因为时间都是 UTC、写法和小数位数相同，字典序就等于时间顺序；ID 都是定宽的 `eNN`，字典序也等于编号顺序。换成时区写法不一、小数位数不同的时间串，字典序就不再可靠。

复合键有序不等于每个字段单独有序。`e03` 的 ID 比 `e07` 小，但它发生得更晚，所以排在 `e07` 后面；按 `event_id` 单独看，这个数组并不升序，不能只拿 `event_id` 在上面二分。

> [!warning] 内存比较器必须与数据库排序一致
> 页面若由数据库按 `ORDER BY occurred_at, event_id` 返回，内存比较要得到相同的键序。检查字段类型、空值的位置和 collation (排序规则)。比如数据库把两个 ID 视为同序，内存却把它们分出大小，这段数据在内存比较器下就可能失去原本的升序保证。

### 精确查找：目标若存在，必在当前闭区间里

为了同时看清命中和查无此项，先用一个独立的数字数组。精确查找保留闭区间 `[left, right]`，两个端点都可能是答案。中点比目标小时，它和它之前的值都太小，左端可以移到中点右边一格。中点更大时，右端移到中点左边一格。若还能找到目标，下标一定留在这个区间内，直到命中或区间变空。

~~~javascript
function binarySearch(values, target, compare) {
  let left = 0;
  let right = values.length - 1;
  while (left <= right) {
    const middle = left + Math.floor((right - left) / 2);
    const order = compare(values[middle], target);
    if (order === 0) return middle;
    if (order < 0) left = middle + 1;
    else right = middle - 1;
  }
  return -1;
}
~~~

在 `[3, 7, 11, 15, 19, 23, 27]` 中查找 19，比较器取 `(a, b) => a - b`：

| 轮次 | 闭区间 | 中点下标 → 值 | 动作 |
|---|---|---|---|
| 1 | `[0,6]` | `3 → 15` | `15 < 19`，下标 0–3 都更小，`left = 4` |
| 2 | `[4,6]` | `5 → 23` | `23 > 19`，下标 5–6 都更大，`right = 4` |
| 3 | `[4,4]` | `4 → 19` | 命中，返回 4 |

查找 20 时前两轮相同；第三轮 `19 < 20`，`left = 5`，区间 `[5,4]` 为空，返回 -1。

每次比较后，候选数至多剩一半，所以最多 O(log n) 次比较，额外空间 O(1)。有重复项时，返回遇到的第一个相等中点。要找键序里最靠左的相等项，可以用下一节的 `lower_bound`。用“左端 + 距离的一半”算中点，在定宽整数语言中也能避免两个大下标直接相加溢出。

同一个函数配上 `compareEvent` 就能在事件页上精确查找：`binarySearch(events, events[1], compareEvent)` 返回 1。

### 边界查找：lower_bound 与 upper_bound

回到事件页，目标 `(09:02, e08)` 查不到，精确查找返回 `-1`。要插入它，还需要知道哪个元素将紧跟在它后面。四个元素有五个可插入的位置，数组末尾那个位置用 n 表示。边界查找找的就是下列两种位置。

- `lower_bound(target)`：第一个键 `>= target` 的下标；所有键都小于目标时返回 `n`。
- `upper_bound(target)`：第一个键 `> target` 的下标；没有更大的键时返回 `n`。

> [!info] 半开区间约定
> `[start, end)` 包含满足 `start <= i < end` 的下标：长度是 `end - start`，`start = end` 时为空，相邻的 `[a, b)` 与 `[b, c)` 没有公共元素，位置 `b` 只属于后一个区间。边界查找、滑动窗口、扫描线和分页都按这个约定写，就不用再为“端点算不算”逐处加 ±1。

可以把插入位置想成画在元素前面的线。例如位置 2 是下标 2 前的线。待探测的元素下标是半开区间 `[lo, hi)`，插入线还可以落在右端 `hi`。于是答案的候选范围是 `[lo, hi]`。从 `lo = 0, hi = n` 开始，`lower_bound` 每一轮都保住两条已知事实。

- `[0, lo)` 里的键都 `< target`；
- `[hi, n)` 里的键都 `>= target`。

中间项比目标小时，直到 `mid` 的所有元素都太小，第一条可能的插入线移到 `mid + 1`。中间项不小于目标时，它是目前已知能接在目标之后的位置。令 `hi = mid` 后，下一轮只检查更靠左的元素，`mid` 前的插入线仍是候选。`lo = hi` 时只剩一条插入线。`upper_bound` 把相等的键也归到左侧，维持 `[0, lo)` 都 `<= target`、`[hi, n)` 都 `> target`。例如在 `[2, 2]` 中查 2，两条边界分别是 0 和 2。

~~~javascript
function bound(values, target, compare, afterEquals = false) {
  let lo = 0;
  let hi = values.length;
  while (lo < hi) {
    const mid = lo + Math.floor((hi - lo) / 2);
    const order = compare(values[mid], target);
    if (order < 0 || (afterEquals && order === 0)) lo = mid + 1;
    else hi = mid;
  }
  return lo;
}
~~~

`afterEquals` 选择是否把相等项划到左侧。图和表都以四项演示页查 `(09:02, e08)` 为例，图中 A 就是 `events`。先看第一次比较后，为什么元素 2 已经不用再探测，插入位置 2 还保留着。

![四条按复合键排序的记录经过两次比较，lower_bound 返回插入位置 2](../../engineering-foundations/computation/resources/algorithms-and-complexity-search.svg)

| 状态 | 探测范围 | 候选边界 | 中点 | 比较与更新 |
|---|---|---|---|---|
| 第 1 轮 | `[0,4)` | `[0,4]` | 2：`(09:02, e11)` | 大于目标，`hi = 2`；下标 2 不再探测，但边界 2 仍保留 |
| 第 2 轮 | `[0,2)` | `[0,2]` | 1：`(09:02, e03)` | 小于目标，`lo = 2` |
| 结束 | `[2,2)` | `[2,2]` | — | 探测范围为空，返回 2 |

返回 2 表示目标应插在 `e11` 前面。若比较器漏比 ID，第二轮的 `e03` 就会被视为等于目标，`hi` 变成 1。第三轮检查下标 0，`e07` 的时间更早，因此 `lo` 前进到 1。最后返回 1，把目标放到了 `e03` 前面。

两个边界版本都从 `[0, n)` 开始，每轮待探测项至多剩一半，所以最多 O(log n) 次键比较、O(1) 额外空间。本例的键是定长字段，一次比较按 O(1) 计；键长随输入增长时，要另计每次比较的成本。

`lower_bound` 本身不表示“找到了”。要找第一条与目标相等的记录，先求 `pos`，再检查 `pos < n && compare(values[pos], target) === 0`；否则 `pos` 指向第一个更大的项，或者等于 `n`。

### 下一页从哪里开始：游标就是 upper_bound

翻页后继续读事件时，cursor (游标) 保存上一页最后一条记录的完整排序键。新一页要越过读过的键，所以起点用 `upper_bound`。假设上一页只读到 `e03`，在四项数组里对照两种调用。

| 调用 | 结果 | 含义 |
|---|---:|---|
| `bound(events, events[1], compareEvent)` | 1 | `lower_bound`：游标自己 |
| `bound(events, events[1], compareEvent, true)` | 2 | `upper_bound`：游标之后的第一条 |

实际传给下一页的是保存下来的键 `(09:02, e03)`。如果已删掉 `e03`，仍拿这个键比较就能定位到 `e11`，只是它在新数组里的下标变成了 1。此时重新读取 `events[1]` 会拿到 `e11`，用它当游标就会跳过这条记录。

完整排序键要能唯一确定每条记录。若两条记录在完整键上仍相等，而游标停在两者之间，严格 `>` 会跳过后一条。用 tie-breaker (平局裁决键) 区分同一时间的记录，本例约定同一时间的 `event_id` 各不相同，排序和游标条件都要用上它。

这里求的只是已加载页内的边界。向数据库取下一页时，查询要用同样的过滤条件、同样的排序和同样严格的游标条件 `(occurred_at, event_id) > (游标时间, 游标 ID)`，否则内存里和数据库里对“下一条”的理解不同。数据库侧怎样用行值比较和索引实现这种翻页、集合在翻页期间变化时怎么办，见[怎样无重复、无遗漏地分页读取一个还在变化的集合？](#29.%20%E6%80%8E%E6%A0%B7%E6%97%A0%E9%87%8D%E5%A4%8D%E3%80%81%E6%97%A0%E9%81%97%E6%BC%8F%E5%9C%B0%E5%88%86%E9%A1%B5%E8%AF%BB%E5%8F%96%E4%B8%80%E4%B8%AA%E8%BF%98%E5%9C%A8%E5%8F%98%E5%8C%96%E7%9A%84%E9%9B%86%E5%90%88%EF%BC%9F)。

无序数组谈不上 lower 或 upper bound。只问某条记录在不在，可以线性扫描；要找有序边界，就得先按同一比较器排序，或改用能维持顺序的数据结构，并把建立有序表示的成本算进去。排序本身的代价见支线[分区怎样改变快速排序的时间和空间代价？](#8.%20%E5%88%86%E5%8C%BA%E6%80%8E%E6%A0%B7%E6%94%B9%E5%8F%98%E5%BF%AB%E9%80%9F%E6%8E%92%E5%BA%8F%E7%9A%84%E6%97%B6%E9%97%B4%E5%92%8C%E7%A9%BA%E9%97%B4%E4%BB%A3%E4%BB%B7%EF%BC%9F)。

### 双指针：每次移动都要证明跳过的不是答案

二分用一个中点排除一侧。two pointers (双指针) 可以让两个下标单向移动，用当前边界缩小后续工作。下面先用有序数组的两个端点排除配对，再用两个都向前的指针划出已处理的区域。两种写法移动指针的理由各有不同。

#### 有序数组两数之和

在升序数组中，要找两个不同下标，使对应值之和等于 `target`。直接枚举配对，五项最多要试十对。也可以固定每个左端，再二分找它右边的补数，要做至多 n 次二分。双指针保留同样的求和判断，用两端的和一次排除某一项的所有配对。只处理少量输入时，枚举仍方便核对结果。本例假设值和两端之和都在 JavaScript 安全整数范围内（数值口径见[首章](#1.%20%E9%80%89%E7%AE%97%E6%B3%95%E6%97%B6%EF%BC%8C%E5%A4%8D%E6%9D%82%E5%BA%A6%E7%BB%93%E8%AE%BA%E5%9C%A8%E4%BB%80%E4%B9%88%E6%9D%A1%E4%BB%B6%E4%B8%8B%E6%89%8D%E6%88%90%E7%AB%8B%EF%BC%9F)）。

移动理由来自有序：

- 两端和小于 `target`：左端已经和剩余候选中最大的值相加仍然不够，它和其他任何右端配对只会更小，左端可以排除。
- 两端和大于 `target`：右端已经和剩余最小的值相加仍然太大，右端可以排除。

~~~javascript
function twoSumSorted(values, target) {
  let left = 0;
  let right = values.length - 1;
  while (left < right) {
    const sum = values[left] + values[right];
    if (sum === target) return [left, right];
    if (sum < target) left++;
    else right--;
  }
  return null;
}
~~~

输入 `[1, 2, 4, 7, 11]`，`target = 9`：

| 步骤 | `left`：值 | `right`：值 | 和 | 排除理由或结果 |
|---|---|---|---:|---|
| 1 | `0:1` | `4:11` | 12 | 过大；11 配任何剩余左值都过大，`right = 3` |
| 2 | `0:1` | `3:7` | 8 | 不足；1 配任何剩余右值都不足，`left = 1` |
| 3 | `1:2` | `3:7` | 9 | 命中，返回 `[1, 3]` |

不变量是“仍可能成解的两个下标都在 `[left, right]` 内”。每轮至少移动一端，两指针相遇时只剩一个下标，已无法组成一对，所以 O(n) 时间、O(1) 额外空间。值相同的不同下标可以成解，例如 `[2, 2]` 求 4。

数组无序时，极值论证不成立。未排序的 `[3, 1, 2]` 求 3，下标 `[1, 2]` 是解，但这段代码第一轮 3+2=5 过大、第二轮 3+1=4 仍过大，右指针左移两次后与左指针相遇，返回 `null`。先排序再用双指针也可以，但得到的是排序后数组的下标；需要原下标，就要在排序前记下原位置，并把排序成本算进去。

#### 读写指针：不靠排序的原地压缩

把零移到末尾，同时保留非零项的原有顺序。可以先把非零项收集到新数组，再补齐零。若允许改写输入，读写指针能边读边把同样的结果写回原数组，省掉新数组。这里的依据是已扫描部分分成了哪些段，和输入的大小顺序无关。

读指针 `i` 从左到右扫描，写指针 `next` 指向下一个非零值该写入的位置。处理下标 `i` 之前，数组分成三段：`[0, next)` 是已扫描的非零值，顺序与输入相同；`[next, i)` 全是零；`[i, n)` 还没扫描。

- 当前值是零：`next` 不动，这个零并入中间段。
- 当前值非零：与 `next` 处交换后 `next++`。若 `next < i`，非零值写到 `next`，原来那里的零换到 `i`；若 `next === i`，自己和自己交换，数组不变。

~~~javascript
function moveZeros(values) {
  let next = 0;
  for (let i = 0; i < values.length; i++) {
    if (values[i] !== 0) {
      [values[next], values[i]] = [values[i], values[next]];
      next++;
    }
  }
  return values;
}
~~~

以 `[0, 1, 0, 3, 12]` 为例：

| 处理下标 `i` | 处理前 `next` | 操作 | 处理后 | 新 `next` |
|---:|---:|---|---|---:|
| 0 | 0 | 值为 0，跳过 | `[0,1,0,3,12]` | 0 |
| 1 | 0 | 交换下标 0 与 1 | `[1,0,0,3,12]` | 1 |
| 2 | 1 | 值为 0，跳过 | `[1,0,0,3,12]` | 1 |
| 3 | 1 | 交换下标 1 与 3 | `[1,3,0,0,12]` | 2 |
| 4 | 2 | 交换下标 2 与 4 | `[1,3,12,0,0]` | 3 |

时间 O(n)，额外空间 O(1)。判定条件是严格不等于 0（`-0` 也算零）；若 `null`、空字符串也该当作“零”，要改写判定。数组若有空位，读到的 `undefined` 会被当成非零值移动，用之前要先定义这种情况的语义。把“非零”换成“小于基准”，这种读写指针就是排序分区的雏形。

### 有序之后：边界开始向前推进

使用二分前要问两件事。数据尚未有序时，建立顺序是否划算，见[快速排序的分区成本](#8.%20%E5%88%86%E5%8C%BA%E6%80%8E%E6%A0%B7%E6%94%B9%E5%8F%98%E5%BF%AB%E9%80%9F%E6%8E%92%E5%BA%8F%E7%9A%84%E6%97%B6%E9%97%B4%E5%92%8C%E7%A9%BA%E9%97%B4%E4%BB%A3%E4%BB%B7%EF%BC%9F)。数据换成用户输入的文本时，比较的单位和等价规则怎样定，见[文本算法应按码元、码点还是字素簇处理？](#9.%20%E6%96%87%E6%9C%AC%E7%AE%97%E6%B3%95%E5%BA%94%E6%8C%89%E7%A0%81%E5%85%83%E3%80%81%E7%A0%81%E7%82%B9%E8%BF%98%E6%98%AF%E5%AD%97%E7%B4%A0%E7%B0%87%E5%A4%84%E7%90%86%EF%BC%9F)。

主线再往后，双指针仍划出一段连续范围。问题变成这个范围每移动一步时，怎样接着使用上一步的统计值，见[滑动窗口与扫描线](#10.%20%E8%BE%B9%E7%95%8C%E5%90%91%E5%89%8D%E6%8E%A8%E8%BF%9B%E6%97%B6%EF%BC%8C%E6%80%8E%E6%A0%B7%E7%BB%B4%E6%8A%A4%E4%B8%80%E4%B8%AA%E6%9C%89%E6%95%88%E7%AA%97%E5%8F%A3%E6%88%96%E6%B4%BB%E5%8A%A8%E5%8C%BA%E9%97%B4%EF%BC%9F)。

> [!info]- 来源
> - 二分查找在有序数组中比较中点并缩小区间（精确查找与边界查找）：[NIST Dictionary of Algorithms and Data Structures, “binary search”](https://xlinux.nist.gov/dads/HTML/binarySearch.html)。闭区间精确查找、半开边界查找的不变量、四条记录的两轮探测和数字数组的三轮表均按本页代码手算复核。
> - 双指针只在端点单向移动且每步排除成立时为线性扫描：[Antti Laaksonen, *Competitive Programmer’s Handbook*, “Two pointers method”](https://cses.fi/book/book.pdf)。两数之和的排除论证、无序反例与零值压缩状态表按本页代码复算。
> - 时间字符串字典序与时间顺序一致的条件（时区、`Z`/偏移写法和小数位数相同）：[RFC 3339 §5.1 “Ordering”](https://www.rfc-editor.org/rfc/rfc3339.html#section-5.1)。
## 8. 分区怎样改变快速排序的时间和空间代价？

有序查找从一份排好的数组开始。如果还得自己排序，先看省下的扫描能否抵消这笔开销。以 quicksort (快速排序) 为例，每次选一个 pivot (基准值)，把输入按和它的大小关系分组，之后只需分别排好基准两侧。这个 partition (分区) 会缩小下一轮要排的输入。每轮缩小多少，决定了总共扫描几项以及同时保留多少中间结果。顺序怎样被复用见[有序查找章](#7.%20%E6%9C%89%E5%BA%8F%E6%95%B0%E6%8D%AE%E6%80%8E%E6%A0%B7%E8%AE%A9%E4%BA%8C%E5%88%86%E6%9F%A5%E6%89%BE%E5%92%8C%E5%8F%8C%E6%8C%87%E9%92%88%E5%AE%89%E5%85%A8%E6%8E%92%E9%99%A4%E5%80%99%E9%80%89%EF%BC%9F)。

例子换成一组独立的小数组 `[5, 2, 4, 1, 3]`：事件页的复合键会让每一步都多出字段比较，看不清分区本身。

### 三路分区：小于、等于、大于各进一个桶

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

### 分区要求输入构成一致的全序

代码把“`<` 和 `>` 都不成立”解释成与 pivot 等值。这个推断要求比较关系一致，每一对数都能判定小于、等于或大于。下面三种输入可以用来检查这个前提。

- **`NaN`**：它与任何值做 `<`、`>` 都得 false，于是被放进 `equal`，混在 pivot 旁边输出；若 pivot 本身恰好是 `NaN`，所有值都进 `equal`，这一层原样输出、不再排序。
- **稀疏数组的空位**：`for...of` 把空位读成 `undefined`，比较时转成 `NaN`，结果同上。
- **混合类型**：数字与字符串等混在一起时会触发隐式转换，各桶不再对应一致的数值顺序。

`±Infinity` 能正常比较；`-0` 和 `+0` 互不小于也互不大于，会进同一个 `equal` 桶。所以这段代码要求输入是没有空位的普通数组，每项都是 `number` 且不是 `NaN`。

### 相等项多时，equal 桶省掉什么

把上述五个不同的值换成 `[4, 4, 4]`，就能单独看到等值桶省下的递归。一趟扫描后 `equal` 装下全部三项，左右两侧都是空输入，拼接即可返回。若值互不相同，`equal` 每轮只装下 pivot，剩余项仍要在两侧继续排。

### 时间：看递推式，不只看递归深度

长度为 n ≥ 2 的一次调用扫描 n 项，每项至多比较两次，分区写进各桶共 n 项，拼接时再把 n 项写进结果。因此，除递归外，这一轮做 Θ(n) 的工作。这个计数把一次数值比较视为常数，也把数组的扩容分摊到追加上。见[首章的成本模型](#1.%20%E9%80%89%E7%AE%97%E6%B3%95%E6%97%B6%EF%BC%8C%E5%A4%8D%E6%9D%82%E5%BA%A6%E7%BB%93%E8%AE%BA%E5%9C%A8%E4%BB%80%E4%B9%88%E6%9D%A1%E4%BB%B6%E4%B8%8B%E6%89%8D%E6%88%90%E7%AB%8B%EF%BC%9F)。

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

### 空间：写入总量、峰值和栈深分开算

构造版会在多层调用里反复分配数组。整个运行写过的槽位要逐层相加，峰值则看同一时刻保留了哪些数组。递归先处理完左侧才进入右侧，某一刻只有一条调用路径还在执行。路径上每个未返回的调用仍可能留着桶、拼接所需的结果和输入引用，每层至多占与该轮输入规模同阶的槽。下表按这个模型估算。

| 计数口径 | 分区近似平衡 | 持续偏斜 |
|---|---|---|
| 累计槽位写入 | 每层子数组合计 O(n)，共 O(log n) 层：O(n log n) | n + (n−1) + …：Θ(n²) |
| 峰值同时可达槽位 | 活动路径上的数组约为 n、n/2、n/4…，几何和 O(n) | 约为 n、n−1、n−2…，算术和可达 O(n²) |
| 递归帧数 | O(log n) | Θ(n) |

“峰值”是按调用帧仍引用数组估算的槽位数，不是引擎里实测的字节数；变量何时不再被引用、何时回收、数组容量怎样增长，都由运行时决定。

允许改写输入时，可以沿用[读写指针标记分界](#%E8%AF%BB%E5%86%99%E6%8C%87%E9%92%88%EF%BC%9A%E4%B8%8D%E9%9D%A0%E6%8E%92%E5%BA%8F%E7%9A%84%E5%8E%9F%E5%9C%B0%E5%8E%8B%E7%BC%A9)，在当前数组里用交换形成小于、等于、大于的三段。两侧递归接收各自的下标范围，额外空间主要用来记住这些范围和返回位置。

> [!info] 实例：Sedgewick 与 Wayne 的 `Quick3way`
> 先随机打乱输入，降低固定输入顺序反复造成偏斜分区的机会，再用三个下标维护已分好与尚待扫描的区域。保留原输入时需先复制。若业务需要相等项维持原先后顺序，则使用有 stable sort (稳定排序) 保证的接口。

### 实际代码用内置排序

调用 JavaScript 排序接口时，先选好比较器，再决定是否保留原数组。原地排序和返回副本的接口区别见[前端章节的排序说明](../../frontend/javascript/arrays-maps-and-sets.md#%E6%8E%92%E5%BA%8F%EF%BC%9A%E9%BB%98%E8%AE%A4%E6%8C%89%E5%AD%97%E7%AC%A6%E4%B8%B2%E6%AF%94%E8%BE%83)。如果还要承诺时空上界，按[首章的规范与实现口径](#%E8%A7%84%E8%8C%83%E4%BF%9D%E8%AF%81%E4%B8%8E%E5%AE%9E%E7%8E%B0%E6%A8%A1%E5%9E%8B)确认使用了哪种排序模型。

### 排序成本回到选型

回到有序查找，若只做一次精确查找，从无序输入直接扫描就能得到答案。要反复查完整键的边界时，可先建立顺序，再看之后省下的比较能否抵消排序开销。下一篇支线把键换成用户输入的文本，先决定[文本算法按什么单位处理](#9.%20%E6%96%87%E6%9C%AC%E7%AE%97%E6%B3%95%E5%BA%94%E6%8C%89%E7%A0%81%E5%85%83%E3%80%81%E7%A0%81%E7%82%B9%E8%BF%98%E6%98%AF%E5%AD%97%E7%B4%A0%E7%B0%87%E5%A4%84%E7%90%86%EF%BC%9F)。

> [!info]- 来源
> - 三路快速排序把小于、等于、大于基准的项分开，不再递归处理相等项；`Quick3way` 先打乱输入再原地分区：[Robert Sedgewick 与 Kevin Wayne, *Algorithms*, 4th ed., §2.3 “Quicksort”](https://algs4.cs.princeton.edu/23quicksort/index.php)。本页保留数组构造版和中点下标 pivot，用它说明额外数组与偏斜输入的代价。分区图、偏斜表与三种情形的递推按本页代码复算。
> - 空位与非数值比较的行为：[ECMAScript 2026 `%ArrayIteratorPrototype%.next`](https://tc39.es/ecma262/2026/multipage/indexed-collections.html#sec-%arrayiteratorprototype%.next)（按索引读取，空位读为 `undefined`）；[关系运算符](https://tc39.es/ecma262/2026/multipage/ecmascript-language-expressions.html#sec-relational-operators-runtime-semantics-evaluation)（`undefined` 转为 `NaN` 后比较为 false）；[`Number::lessThan`](https://tc39.es/ecma262/2026/multipage/ecmascript-data-types-and-values.html#sec-numeric-types-number-lessthan)（`NaN` 不形成小于关系）。
> - `Array.prototype.sort` 的比较器约定、稳定次序与由实现决定的比较调用序列，规范不规定时间界：[ECMAScript 2026 §23.1.3.30](https://tc39.es/ecma262/2026/multipage/indexed-collections.html#sec-array.prototype.sort)；稳定性自 [ECMAScript 2019 §22.1.3.27](https://tc39.es/ecma262/2019/#sec-array.prototype.sort) 起要求。
## 9. 文本算法应按码元、码点还是字素簇处理？

事件 ID 固定写作 `e03` 这样的 ASCII 字符串。现在换成一个输入框，最多允许三个用户可见字符。用户输入 A、😀、é，却可能因 `.length` 得到 5 而被拒绝。本章用 `'A😀e\u0301'` 看这个 5 是怎么来的，再追踪计数的单位如何影响截取、比较和前缀匹配。末尾的 `\u0301` 是写在 e 后面的组合重音。

### 一个“字符”有三种数法

- **UTF-16 code unit (UTF-16 码元)** 是 16 位值。JavaScript 字符串的下标以它为单位。😀 用高低两个 surrogate (代理码元) 表示，因此占两个下标。
- **Unicode code point (Unicode 码点)** 是 Unicode 编号空间里的一个位置，例如 😀 是 U+1F600。它虽然用了两个码元表示，仍只对应一个码点。组合重音 U+0301 有自己的编号。
- **extended grapheme cluster (扩展字素簇)** 用分段规则近似用户感知的字符。e 与紧跟的组合重音在本例合成一段，占两个码点。

下图把 `'A😀e\u0301'` 按三种单位划分。方框的横向边界对齐 UTF-16 位置，不代表屏幕显示宽度；`◌́` 里的虚线圆只是为了让组合重音看得清。

![A、emoji 与组合重音在码元、码点、字素簇三种粒度下的分组](../../engineering-foundations/computation/resources/text-string-units.svg)

| 部分 | 码元 | 码点 | 字素簇 |
|---|---:|---:|---:|
| `A` | 1 | 1 | 1 |
| `😀`（U+1F600，代理对 `D83D DE00`） | 2 | 1 | 1 |
| `e` + U+0301 | 2 | 2 | 1 |
| 合计 | 5 | 4 | 3 |

三种计数都不等于存储大小。限制请求或字段的字节数，要按明确的编码（如 UTF-8）另算字节。

图里从上往下合并方框，正好对应三种计数。JavaScript 的 `.length` 数顶行的五个码元。按码点迭代会合并 😀 的两个码元，得到四项。按字素簇分段再把 e 和组合重音合起来，输入框得到所需的三项。

~~~javascript
const sample = 'A😀e\u0301';
sample.length;                                   // 5：UTF-16 码元数
Array.from(sample).length;                       // 4：按码点迭代
const segmenter = new Intl.Segmenter('en', { granularity: 'grapheme' });
Array.from(segmenter.segment(sample), p => p.segment); // ['A', '😀', 'e\u0301']
~~~

`Array.from` 使用字符串迭代器，把有效的代理对合成一个元素，孤立的代理码元则独占一项。`Intl.Segmenter` 的 `grapheme` 模式负责字素分段。Unicode Standard Annex #29（UAX #29）定义了默认边界，也允许按语言或应用定制。需要稳定复现具体边界时，要记下 locale (语言环境) 和运行时的数据版本。

> [!info] 实例版本
> 本章示例输出在 Node.js v26.13.1（ICU 79.1、Unicode 18.0、CLDR 49.0）上复算；其他运行时的国际化数据版本可能不同。

### 位置也按单位计：跨单位用下标会切坏文本

若想高亮最后一段 é，要拿到它在原字符串里的起点。它在字素簇数组中的下标是 2，开头的 e 在码点数组中的下标也是 2。沿图中的竖线回到顶行，e 在原字符串里的码元下标是 3。下面对照各 API 返回的位置。

| 表达式 | 返回值 | 位置单位 |
|---|---:|---|
| `sample.indexOf('e\u0301')` | 3 | 原字符串的码元偏移 |
| `Array.from(sample).indexOf('e')` | 2 | 码点数组下标 |
| Segmenter 分段记录的 `.index`（最后一段） | 3 | 原字符串的码元偏移 |
| 字素簇数组里 `'e\u0301'` 的下标 | 2 | 字素簇数组下标 |

`slice`、`substring` 按码元解释参数，所以码点数组或字素簇数组的下标不能直接传给它们。本例 `sample.slice(2)` 从 😀 的低代理 U+DE00 开始截取，切坏了 emoji；`slice(3)` 才从 `e\u0301` 开始。要在原文里高亮或替换某个元素，应保留原字符串偏移（例如 Segmenter 的 `.index`），或显式建立“数组下标 → 原偏移”的映射。

### 先决定是否规范化，并在明确的边界做

分段能告诉我们 é 占几段，接下来还要决定两个段怎样算相等。比如标签存的是预组字符 é（U+00E9），用户输入的是 e 加组合重音，分段都得到一项，但 `'é' === 'e\u0301'` 仍为 false。Unicode 把这两个表示称为 canonical equivalence (规范等价)。需要按这层关系匹配时，可以对两侧都做 Normalization Form C (NFC，规范组合)，再比较得到的字符串。

这是独立于单位的一项决定，按下面几条执行：

1. **决定比较是否按规范等价**。需要时，在明确的处理边界（例如写入键之前、比较之前）调用 `normalize('NFC')`，存入的键和查询走同一条处理链。
2. **不要无意改写原始输入**。要保留用户原文时，规范化的是副本。
3. **偏移只属于产生它的那份字符串**。`'e\u0301'.length` 是 2，`'é'.length` 是 1；规范化副本上的偏移不能直接套回原文。
4. **选对形式**。NFC/NFD 只处理规范等价；NFKC/NFKD 还合并兼容形式（如全角与半角字母），是否适用取决于任务，不能当作显示文本的通用清理。

> [!info] 大小写：转换、语言规则和折叠是三件事
> - ASCII 大小写互换只适用于 A–Z、a–z，不是跨语言的大小写转换。
> - `toLowerCase()` 用 Unicode 默认小写映射，`toLocaleLowerCase(locale)` 按语言规则映射，两者都可能改变长度：`'İ'.toLowerCase()` 得到 `i` + U+0307 两个码点；`'I'.toLocaleLowerCase('tr')` 得到土耳其语无点 `ı`。
> - case folding (大小写折叠) 专为不区分大小写的比较设计，与转小写不同：`'ß'.toLowerCase()` 仍是 `ß`，Unicode 18 完整默认折叠却把它映射为 `ss`；`ﬃ` 折叠为 `ffi`，`ſ` 折叠为 `s`。ECMAScript 没有通用的 `caseFold()`。
> - 不区分大小写的匹配要先定用默认折叠还是特定语言规则，存储键与查询走同一条链，并规定折叠与规范化的先后和 Unicode 版本。折叠不保证保持规范化形式，契约要求 NFC 时折叠后还要再规范化一次。NFC 本身既不折叠大小写，也不去重音。

### 同一算法换单位，结论会反过来

回文判断从两端向内，每次比较一对对称元素。换成独立输入 `'e\u0301x\u0301e'`，让码点恰好左右对称，但组合重音仍分别依附在前面的 e 和 x 上。以下函数共享同一个双指针循环，把不同的分段结果交给它。

~~~javascript
function isPalindrome(units) {
  for (let left = 0, right = units.length - 1; left < right; left++, right--) {
    if (units[left] !== units[right]) return false;
  }
  return true;
}

const byCodePoint = text => isPalindrome(Array.from(text));
const byGrapheme = (text, locale = 'en') => isPalindrome(
  Array.from(new Intl.Segmenter(locale, { granularity: 'grapheme' }).segment(text), p => p.segment)
);

const text = 'e\u0301x\u0301e';
byCodePoint(text); // true：码点序列 e, U+0301, x, U+0301, e 首尾对称
byGrapheme(text);  // false：字素簇 'e\u0301', 'x\u0301', 'e' 首尾不同
~~~

要单独验证规范化的影响，可以固定用字素簇，换成 `'éxe\u0301'`。首尾各占一段，但首段是 U+00E9，尾段是 `e\u0301`。直接传入得到 false，先 NFC 得到 `'éxé'` 再传入就得到 true。

设 m 为码点数、g 为字素簇数、u 为码元数。码点版生成 m 项数组，至多比较 ⌊m/2⌋ 次，时间和空间 O(m)。字素簇版先由 `Intl.Segmenter` 分段，耗时取决于实现。分段后收集 g 项，逐码元比较时每段最多参与一次，所以这部分共 O(u + g)。

### 连续重复：按码点遍历，用结束哨兵结算最后一段

求连续出现最多次的同一码点，需要记住当前段的长度，并在遇到段尾时更新最好结果。例如 `'😀😀A'` 的最长一段是 😀、长度 2。若直接逐个读取 UTF-16 下标，会看到两个交替出现的代理码元，最长一段就只剩 1。

只在碰到不同字符时结算，最后一段就没有触发者，例如 `ABBB` 中的 B 段会被漏掉。可以在循环后单独结算，流式读取时也可以在输入结束时调用同一个结算函数。下面已把码点收集到数组里，为了复用循环内的分支，多跑一轮到 `i === characters.length` 作为结束哨兵。比较用严格大于，长度并列时保留先出现的那段：

~~~javascript
function longestConsecutive(value) {
  const characters = Array.from(value);
  if (characters.length === 0) return { char: '', len: 0 };
  let bestChar = characters[0];
  let bestLength = 1;
  let currentLength = 1;
  for (let i = 1; i <= characters.length; i++) {
    if (i < characters.length && characters[i] === characters[i - 1]) currentLength++;
    else {
      if (currentLength > bestLength) {
        bestLength = currentLength;
        bestChar = characters[i - 1];
      }
      currentLength = 1;
    }
  }
  return { char: bestChar, len: bestLength };
}
~~~

再用 `'AABB'` 检查最后一段结算时遇到并列的情况。这里 i = 4 只是让代码再走一次结算分支，字符串里没有第五项。

| i | 当前项 | 动作 | 当前段 | 最佳段 |
|---:|---|---|---|---|
| 初始 | A | 初始化 | A/1 | A/1 |
| 1 | A | 与前项相同，延长 | A/2 | A/1 |
| 2 | B | 结算 A，从 B 重新开始 | B/1 | A/2 |
| 3 | B | 延长 | B/2 | A/2 |
| 4 | 结束哨兵 | 结算 B；长度相同不覆盖 | — | A/2 |

时间与辅助空间都是 O(m)。

### Trie：按码点共享前缀，匹配契约决定结果

做自动补全时，少量标签可以逐个匹配。查询频繁时，可沿共用前缀定位一棵子树，再只看里面的标签。这里要决定每条边表示什么、键和查询做什么转换、何时算找到了完整键。共享路径的机制见[数据结构章的 trie (前缀树)](#%E6%8C%89%E5%89%8D%E7%BC%80%E6%9F%A5%E6%89%BE%EF%BC%9ATrie)。

每条边用一个码点，😀 只走一条边。本例把存入的键和查询前缀分别做 NFC，再比较码点序列。于是 `café` 与 `cafe\u0301` 会写入同一个键，枚举给出规范化后的形式。这项规则也会改变前缀命中。查询 `cafe` 做 NFC 后仍以 e 结尾，存入的 `cafe\u0301` 变成以 U+00E9 结尾的 `café`，所以匹配结果是空列表。本例还区分大小写与重音。要改变匹配规则，应在插入和查找两侧一起改。

每个节点有一张“码点 → 子节点”的 Map 和一个 terminal (键结束) 标记。下图按 `re`、`report`、`reporter`、`review` 的顺序插入四个键，展示哪些边可以共用，以及 `keysWithPrefix('re', 3)` 会在哪儿停下。

![四个键共享 r 和 e 的边；从 re 节点先访问完整键 re，再沿 p 分支输出 report、reporter，达到上限后跳过 v 分支](../../engineering-foundations/computation/resources/trie-shared-prefix.svg)

完整键必须落在带 terminal 标记的节点上，所以路径存在的 `rep` 只是前缀。图外的 `café` 和 `cafe\u0301` 经 NFC 后走同一条 `c → a → f → é`，后一次写入覆盖前一次的值。`😀report` 从根走一条标为 😀 的边，再沿后续码点前进。

枚举从前缀节点做前序 DFS。先检查当前节点的 terminal 标记，再按 `Map` 的插入顺序遍历子边，因此输出顺序取决于子边的插入顺序。每帧保存下一个待处理的子边，`path` 只记前缀之后走过的码点，前进时追加，回到上一节点时移除。栈帧怎样恢复遍历见[显式栈](#%E6%98%BE%E5%BC%8F%E6%A0%88%E6%80%8E%E6%A0%B7%E4%BB%A3%E6%9B%BF%E9%80%92%E5%BD%92%EF%BC%9F)。

> [!example]- 可运行：码点 Trie
> ~~~javascript
> class TrieNode {
>   constructor() {
>     this.children = new Map();
>     this.terminal = false;
>     this.value = undefined;
>   }
> }
>
> class CodePointTrie {
>   constructor() { this.root = new TrieNode(); }
>
>   normalizeKey(key) {
>     if (typeof key !== 'string') throw new TypeError('key must be a string');
>     return key.normalize('NFC');
>   }
>
>   nodeFor(normalized) {
>     let node = this.root;
>     for (const codePoint of Array.from(normalized)) {
>       node = node.children.get(codePoint);
>       if (!node) return null;
>     }
>     return node;
>   }
>
>   insert(key, value) {
>     let node = this.root;
>     for (const codePoint of Array.from(this.normalizeKey(key))) {
>       if (!node.children.has(codePoint)) node.children.set(codePoint, new TrieNode());
>       node = node.children.get(codePoint);
>     }
>     node.terminal = true;
>     node.value = value;
>   }
>
>   lookup(key) {
>     const node = this.nodeFor(this.normalizeKey(key));
>     return node !== null && node.terminal ? { found: true, value: node.value } : { found: false };
>   }
>
>   keysWithPrefix(prefix, limit = 20) {
>     if (!Number.isSafeInteger(limit) || limit < 0) throw new RangeError('limit must be a non-negative safe integer');
>     const normalizedPrefix = this.normalizeKey(prefix);
>     const start = this.nodeFor(normalizedPrefix);
>     if (start === null || limit === 0) return [];
>
>     const results = [];
>     const path = [];
>     const stack = [{ node: start, entered: false, children: null }];
>     while (stack.length > 0 && results.length < limit) {
>       const frame = stack[stack.length - 1];
>       if (!frame.entered) {
>         frame.entered = true;
>         if (frame.node.terminal) {
>           results.push(normalizedPrefix + path.join(''));
>           if (results.length === limit) break;
>         }
>         frame.children = frame.node.children.entries();
>       }
>       const next = frame.children.next();
>       if (next.done) {
>         stack.pop();
>         if (stack.length > 0) path.pop();
>       } else {
>         const [codePoint, child] = next.value;
>         path.push(codePoint);
>         stack.push({ node: child, entered: false, children: null });
>       }
>     }
>     return results;
>   }
> }
>
> const trie = new CodePointTrie();
> trie.insert('re', 'prefix is also a complete key');
> trie.insert('report', 'report label');
> trie.insert('reporter', 'reporter label');
> trie.insert('review', 'review label');
> trie.insert('café', 'precomposed spelling');
> trie.insert('cafe\u0301', 'decomposed spelling replaces the same normalized key');
> trie.insert('😀report', 'emoji-prefixed key');
>
> console.log(trie.lookup('café'));             // { found: true, value: 'decomposed spelling replaces the same normalized key' }
> console.log('cafe\u0301'.startsWith('cafe')); // true：原始字符串前缀
> console.log(trie.keysWithPrefix('cafe'));     // []：NFC 后的码点前缀不匹配
> console.log(trie.keysWithPrefix('re', 3));    // ['re', 'report', 'reporter']
> console.log(trie.keysWithPrefix('rep', 10));  // ['report', 'reporter']
> console.log(trie.keysWithPrefix('', 2));      // ['re', 'report']：遍历顺序，不是字典序
> ~~~

### Trie 的成本：规范化单列，limit 不限制访问量

设 NFC 后的键有 m 个码点。插入和精确查找沿 m 条边各做一次 Map 操作，按哈希表期望 O(1) 的模型是期望 O(m)（Map 的规范保证与这个模型的差别见[首章](#1.%20%E9%80%89%E7%AE%97%E6%B3%95%E6%97%B6%EF%BC%8C%E5%A4%8D%E6%9D%82%E5%BA%A6%E7%BB%93%E8%AE%BA%E5%9C%A8%E4%BB%80%E4%B9%88%E6%9D%A1%E4%BB%B6%E4%B8%8B%E6%89%8D%E6%88%90%E7%AB%8B%EF%BC%9F)）；插入最多新建 m 个节点。

规范化成本单列为 `T_NFC`，不默认算进 O(m)：ECMAScript 只规定 `normalize` 的结果，不保证线性时间。

设前缀有 p 个码点，DFS 实际访问 S 个节点，返回键共 U 个码元。p 对应定位前缀，S 对应走过的节点，U 对应拼接出的字符串。不计规范化，期望时间 O(p + S + U)。`limit` 约束的是输出件数。即使只取一个键，DFS 也可能要先走完一条很长的路径才能遇到 terminal 标记。

### 前缀查询：哈希表、有序数组还是 Trie

| 方案 | 能做什么 | 代价 |
|---|---|---|
| 哈希表 | 完整键的精确查找 | 无法直接定位一组前缀候选 |
| 按规范化后码点序列的字典序排列的数组 | 同前缀的键连续，用 `lower_bound(前缀)` 找起点，顺序输出到不再匹配为止 | 插入要维持有序，比较与前缀检查要用同一份规范化序列 |
| Trie | 沿前缀直接定位，共享前缀只存一次 | 每个节点和子边 Map 都占内存；只有前缀查询足够频繁才值得 |

例如只看图中以 `re` 开头的四个键，`lower_bound('rep')` 落在 `report`，读完 `reporter` 后遇到 `review` 就停。这个连续区间依赖逐码点字典序。界面若需要按语言习惯排列，可以在取出匹配项后再按所选 collation (排序规则) 排。如何找区间起点见[边界查找](#%E8%BE%B9%E7%95%8C%E6%9F%A5%E6%89%BE%EF%BC%9Alower_bound%20%E4%B8%8E%20upper_bound)。

> [!info]- 数字显示：从精确数值生成界面文本
> 这里的任务是把数值转换成给人看的字符串。用 `Intl.NumberFormat` 指定 locale，`1234.5` 在 `en-US` 显示为 `1,234.5`，在 `de-DE` 显示为 `1.234,5`。机器交换数值应另用约定的格式。
>
> `9007199254740993` 已超出安全整数范围。直接传数字字符串或 BigInt 会显示 `9,007,199,254,740,993`；先转成 Number，再格式化就只能显示舍入后的 `…992`。精度取决于输入格式化器之前保存的值。
>
> 手写千分位正则 `/\B(?=(\d{3})+(?!\d))/g` 只适用于 ASCII 整数字符串。按逐位置重试的执行方式，前瞻可能反复读同一个后缀。需要按线性步骤处理时，可以从右向左每三位分组再拼接。

### 单位定下来之后

文本也可以交给双指针。比如要在一段连续文本中维持计数，先确定窗口中的一项是码元、码点还是字素簇。需要回到原字符串标位置时，还要保留原偏移。下一章用事件和预约说明怎样复用前一个范围的统计。见[滑动窗口与扫描线](#10.%20%E8%BE%B9%E7%95%8C%E5%90%91%E5%89%8D%E6%8E%A8%E8%BF%9B%E6%97%B6%EF%BC%8C%E6%80%8E%E6%A0%B7%E7%BB%B4%E6%8A%A4%E4%B8%80%E4%B8%AA%E6%9C%89%E6%95%88%E7%AA%97%E5%8F%A3%E6%88%96%E6%B4%BB%E5%8A%A8%E5%8C%BA%E9%97%B4%EF%BC%9F)。

> [!info]- 来源
> - String 的 `length` 是 UTF-16 码元数，字符串迭代按码点，`indexOf`/`slice` 使用码元偏移：[ECMAScript 2026, §22.1.3.9、§22.1.3.22、§22.1.3.36、§22.1.4.1](https://tc39.es/ecma262/2026/multipage/text-processing.html)。
> - Segmenter 的位置是原字符串码元下标，分段记录 `.index` 返回 `startIndex`：[ECMA-402 2026, §§19.6–19.7](https://tc39.es/ecma402/2026/#segmenter-objects)，特别是 §19.7.1 `CreateSegmentDataObject`。字素簇默认边界与可定制性：[UAX #29, Unicode 18.0.0, Revision 49](https://www.unicode.org/reports/tr29/tr29-49.html)，2026-09-01。
> - NFC 规范化 API：[ECMAScript 2026, §22.1.3.15 `String.prototype.normalize`](https://tc39.es/ecma262/2026/multipage/text-processing.html#sec-string.prototype.normalize)；规范等价、NFC/NFD 与 NFKC/NFKD：[UAX #15, Unicode 18.0.0, Revision 58, §§1.1–1.2](https://www.unicode.org/reports/tr15/tr15-58.html)，2026-08-12。
> - 大小写：`toLowerCase` 的默认映射与码点数可能变化：[ECMAScript 2026, §22.1.3.28](https://tc39.es/ecma262/2026/multipage/text-processing.html#sec-string.prototype.tolowercase)；`toLocaleLowerCase` 依语言环境：[ECMA-402 2026, §20.1.2](https://tc39.es/ecma402/2026/#sec-string.prototype.tolocalelowercase)；完整默认折叠（C+F 映射，U+00DF→`ss`、U+FB03→`ffi`、U+017F→`s`），以及折叠不保留规范化形式：[CaseFolding-18.0.0.txt](https://www.unicode.org/Public/18.0.0/ucd/CaseFolding.txt)、[UAX #44, Unicode 18.0.0, Revision 38](https://www.unicode.org/reports/tr44/tr44-38.html)。
> - 数字格式化：[ECMA-402 2026 §16 NumberFormat Objects](https://tc39.es/ecma402/2026/#numberformat-objects)，§16.5.16 `ToIntlMathematicalValue` 说明数值字符串与 BigInt 不先转成 Number；安全整数上限：[ECMAScript 2026 `Number.MAX_SAFE_INTEGER`](https://tc39.es/ecma262/2026/multipage/numbers-and-dates.html#sec-number.max_safe_integer)。
> - 运行复算环境：Node.js v26.13.1，ICU 79.1，Unicode 18.0，CLDR 49.0；只代表该运行时的输出。
> - Trie 的前缀路径、完整键标记和前缀枚举：[Sedgewick 与 Wayne, *Algorithms*, 4th ed., §5.2 “Tries”](https://algs4.cs.princeton.edu/52trie/)；作者的 `TrieST.java` 用 256 路扩展 ASCII，本页改用 Map 子边与码点。Map 迭代按插入顺序、访问只要求平均次线性：[ECMAScript 2026, §24.1 Map Objects](https://tc39.es/ecma262/2026/multipage/keyed-collections.html#sec-map-objects)。
## 10. 边界向前推进时，怎样维护一个有效窗口或活动区间？

前面的双指针让边界移动一步，就能缩小后续要检查的范围。现在要连续回答一系列相邻范围的问题，相邻两次的输入只差几项，可以把上次的和或计数留下来继续用。下文用三组独立数据，分别演示要更新哪一部分。

1. 连续 k 条事件的净变化最大是多少？（固定宽度的 sliding window (滑动窗口)）
2. 处理耗时累计达到阈值的连续事件段，最短是哪一段？（可变宽度的滑动窗口）
3. 一批预约区间里，同一时刻最多有几个任务占用资源？（sweep line (扫描线)）

沿用半开区间 `[start, end)`，起点计入，终点留给下一段。详见[有序查找章的区间约定](#%E8%BE%B9%E7%95%8C%E6%9F%A5%E6%89%BE%EF%BC%9Alower_bound%20%E4%B8%8E%20upper_bound)。

### 三种方法各依赖什么输入保证

选窗口时，先确定“连续”是指原始到达顺序。固定长度只需更新移入和移出的一项。允许缩短时，还要知道移除一项会让和往哪个方向变。预约问的是时间上的共同占用，可以先按发生时刻重排端点。

| 方法 | 能否重排输入 | 正确性来自 | 输入前提 |
|---|---|---|---|
| 固定窗口 | 不能，“连续”指到达顺序 | 每步一进一出，窗口宽度不变 | 任意整数，可正可负 |
| 变长窗口 | 不能 | 移除一项时，窗口和只能持平或减小 | 值必须非负 |
| 扫描线 | 先排序端点 | 同一时刻的端点按规则整组处理 | 每个区间 `start < end`，同一业务时刻用相同的数值表示 |

示例均在已有数组上计算，可以读回离开窗口的旧值。数值采用 JavaScript 安全整数，窗口的和及中间加减结果也要在安全范围内。业务数据若已有确定的精度，可以统一成整数单位，例如用整数毫秒表示耗时。参见[首章的数值口径](#%E6%95%B0%E5%80%BC%E8%A1%A8%E7%A4%BA%EF%BC%9A%E5%AE%89%E5%85%A8%E6%95%B4%E6%95%B0%E4%B8%8E%E4%BD%8D%E6%95%B0%E6%88%90%E6%9C%AC)。

### 固定宽度窗口：移出一项，再加入一项

每条事件记录待处理任务数的净变化，任务完成可能使它为负。在 `[4, -2, 3, 5]` 里求连续 3 条的最大净变化，可以分别给两段求和，但 `-2` 和 `3` 会被读两遍。n ≥ k 时共有 n − k + 1 个完整窗口，逐段重算会读 k(n − k + 1) 项。只查一段时直接求和就够了，要比较全部窗口时，可以留下重叠部分的和。

| 窗口 | 下标:值 | 本轮计算 | 和 |
|---|---|---|---:|
| `[0, 3)` | 0:4、1:-2、2:3 | 4 − 2 + 3 | 5 |
| `[1, 4)` | 1:-2、2:3、3:5 | 上一段和 5 − 移出的 4 + 新进的 5 | 6 |

~~~javascript
function maxFixedWindowSum(values, k) {
  if (!Number.isSafeInteger(k) || k <= 0) throw new RangeError('k must be a positive integer');
  if (values.length < k) return null; // 没有完整窗口
  let sum = 0;
  for (let i = 0; i < k; i++) sum += values[i];
  let best = sum;
  for (let right = k; right < values.length; right++) {
    sum += values[right] - values[right - k]; // 加入 right，移出 right-k
    if (sum > best) best = sum;
  }
  return best;
}

maxFixedWindowSum([4, -2, 3, 5], 3); // 6
maxFixedWindowSum([], 1);            // null
~~~

`right` 是本轮新加入项的下标。更新后 `sum` 等于 `[right − k + 1, right + 1)` 的和。`best` 从第一个完整窗口的和开始，即使每个窗口的和都为负，也会返回一个真实的最大值。每项只读常数次，时间 O(n)，额外空间 O(1)。

### 变长窗口：两种移动都要能证明不漏解

最大净变化的窗口有固定宽度。现在换成一组非负耗时，要找总耗时至少为 5 ms 的最短连续区间，起点和终点都由结果决定。可以从每个起点向右累加，最多考察 n(n + 1)/2 段，小输入上容易核对。用双指针省掉这些检查，需要为两种移动各给出一个理由。

- **为什么第一次不达标就停止收缩。** 固定右端后，每移出左侧一项，窗口更短，和也只会保持或变小，因为移出的是非负值。当前都不达标，更短的后缀也不会达标。
- **为什么换右端时左端不用回退。** 一个起点被移出前，已经用当时的右端记录过一个达标窗口。再用同一个起点配更晚的右端，窗口只会更长。

每轮加入 `values[right]` 后，当前窗口是 `[left, right + 1)`。下图用 `[2, 1, 3, 2]` 和阈值 5 ms 展示加入最后一项后，左端移到哪里才找到最短的达标窗口。

![窗口按数组下标对齐。加入下标 3 后先得到和为 6 ms 的三项窗口，缩到只剩下标 2、3 时仍有 5 ms，继续收缩则不达标](../../engineering-foundations/computation/resources/variable-window-shrink.svg)

阈值取正数后，窗口收缩为空时和为 0，一定会停止。代码只比较非空的达标窗口。

~~~javascript
function shortestWindowAtLeast(values, target) {
  if (!(target > 0)) throw new RangeError('target must be positive'); // 否则空窗口也“达标”
  for (const value of values) {
    if (value < 0) throw new RangeError('values must be non-negative'); // 正确性前提
  }
  let left = 0;
  let sum = 0;
  let best = null;
  for (let right = 0; right < values.length; right++) {
    sum += values[right];
    while (sum >= target) {
      const length = right + 1 - left;
      if (best === null || length < best.length) best = { start: left, end: right + 1, length };
      sum -= values[left];
      left++;
    }
  }
  return best;
}

shortestWindowAtLeast([2, 1, 3, 2], 5); // { start: 2, end: 4, length: 2 }
shortestWindowAtLeast([1, 2], 5);       // null
~~~

每项至多进入窗口一次、离开一次，时间 O(n)，额外空间 O(1)。长度相同的候选保留先找到的。

绕过非负检查，用 `[1, -1, 5]` 和阈值 5 重走一次。整段和为 5，先记录长度 3。移出 1 后和降到 4，算法停下来。如果再移出 −1，和会回到 5，只剩下 `[2, 3)`，长度才是最短的 1。负数破坏的是“收缩后和只会更小”这条理由。

### 扫描线：先排序端点，同一时刻整组处理

第三个问题的输入不是有序的事件流，而是一批不按开始时间排列的预约。三个合成任务：A = `[1, 4)`、B = `[2, 4)`、C = `[4, 6)`，传给函数时故意打乱成 C、A、B。区间半开：任务在开始时刻已占用资源，在结束时刻已释放，所以另一个任务可以恰好在这一刻开始，两者不算重叠。

可以在每个端点重新数覆盖它的预约。三条预约总共只有四个端点时刻，直接核对很方便，大输入上却可能做 O(n²) 次覆盖检查。扫描线沿这些端点前进，依次用开始和结束的数量更新之前的计数。把同一时刻 t 的端点合成一组，`active` 减去结束数、加上开始数，得到从 t 到下一个端点之前的活动数，这时才更新峰值。

图里的实心点表示从该时刻起占用，空心点表示到该时刻已经释放。看时刻 4 左右，前一段同时有 A、B，后一段只剩 C。

![A、B、C 三个半开预约区间在时间轴上的位置，以及各端点间的活动任务数](../../engineering-foundations/computation/resources/range-scans-and-active-sets-timeline.svg)

| 时刻 | 结束 | 开始 | 处理后活动数 | 峰值 |
|---:|---|---|---:|---:|
| 1 | — | A | 1 | 1 |
| 2 | — | B | 2 | 2 |
| 4 | A、B | C | 1 | 2 |
| 6 | C | — | 0 | 2 |

时刻 4 整组处理后是 2 − 2 + 1 = 1，峰值保持 2。组内的收集顺序可以任意，因为只用合计数更新。如果每处理一个端点都更新峰值，先遇到 C 的开始就会暂时记成 3，把已经释放资源的 A、B 也算进这个时刻。

~~~javascript
function maxConcurrentHalfOpen(intervals) {
  const events = [];
  for (const { start, end } of intervals) {
    if (!(start < end)) throw new RangeError('each interval must satisfy start < end');
    events.push({ time: start, kind: 1 }, { time: end, kind: -1 });
  }
  events.sort((a, b) => a.time - b.time);

  let active = 0;
  let peak = 0;
  for (let i = 0; i < events.length;) {
    const time = events[i].time;
    let starts = 0;
    let ends = 0;
    for (; i < events.length && events[i].time === time; i++) {
      if (events[i].kind === -1) ends++;
      else starts++;
    }
    active -= ends;   // [start, time) 到此结束
    active += starts; // [time, end) 从此开始
    peak = Math.max(peak, active);
  }
  return peak;
}

maxConcurrentHalfOpen([
  { name: 'C', start: 4, end: 6 },
  { name: 'A', start: 1, end: 4 },
  { name: 'B', start: 2, end: 4 }
]); // 2
~~~

分组依赖 `events[i].time === time` 精确相等。同一业务时刻必须用完全相同的数值表示；若时刻来自不同的浮点运算，先统一换算到同一刻度（如整数毫秒）再扫描。问题只问峰值，所以 `active` 只存数量；要列出此刻是哪些任务，才需要保存任务身份。

### 成本，以及三者和双指针的关系

| 方法 | 时间 | 额外空间 | 主导项 |
|---|---|---|---|
| 固定窗口 | O(n) | O(1) | 一次扫描 |
| 变长窗口 | O(n) | O(1) | 每项进出各一次 |
| 扫描线 | O(n log n) | 端点数组 O(n)，排序辅助空间另计 | 2n 个端点的排序 |

扫描线生成端点和分组扫描各是 O(n)，总时间由排序决定。表中的额外空间包括存 2n 个端点，排序按常用比较排序模型计，使用库实现时按[首章的口径](#%E8%A7%84%E8%8C%83%E4%BF%9D%E8%AF%81%E4%B8%8E%E5%AE%9E%E7%8E%B0%E6%A8%A1%E5%9E%8B)核对它的额外空间。

固定窗口会比较每一个位置，移一步只更新一进一出。变长窗口还会跳过候选，需要证明某个起点已经无须再试。扫描线按时间处理全部端点组，复用的是上一个时段的活动数。

### 从一条序列到一张图

两个窗口和排好端点后的扫描线，都能用下一个下标决定余下工作。如果一个站点可以分叉去多个站点，几条路线还会汇合，就要维护一组待访问的状态，并判断同一站再次出现时是否还要处理。下一章沿一张路网看看[不同搜索怎样标记状态](#11.%20%E6%90%9C%E7%B4%A2%E7%8A%B6%E6%80%81%E5%9B%BE%E6%97%B6%EF%BC%8C%E4%BD%95%E6%97%B6%E6%B0%B8%E4%B9%85%E6%A0%87%E8%AE%B0%E8%8A%82%E7%82%B9%EF%BC%8C%E4%BD%95%E6%97%B6%E5%BF%85%E9%A1%BB%E5%9B%9E%E9%80%80%EF%BC%9F)。

> [!info]- 来源
> - 固定与变长窗口的双指针推进、每个元素有限次进入和离开：[Antti Laaksonen, *Competitive Programmer’s Handbook*, 2018 draft, §8.1 “Two pointers method”、§8.3 “Sliding window minimum”](https://cses.fi/book/book.pdf)。本页的求和窗口按各自前提推导，负值失效例和各中间状态按本页代码复算。
> - 端点排序后维护活动集合的扫描线：[Sedgewick 与 Wayne, *Algorithms*, 4th ed. 配套网站, “Geometric Intersections”](https://algs4.cs.princeton.edu/93intersection/)，作者实现 [IntervalIntersection.java](https://algs4.cs.princeton.edu/93intersection/IntervalIntersection.java.html)。本页据此按半开预约区间分组端点，只统计活动数量。
> - `Array.prototype.sort` 的比较器约定与实现定义的比较序列，规范未规定 O(n log n)：[ECMAScript 2026, §23.1.3.30](https://tc39.es/ecma262/2026/multipage/indexed-collections.html#sec-array.prototype.sort)。
## 11. 搜索状态图时，何时永久标记节点，何时必须回退？

扫描一条序列，每一步的下一个位置已知。在路网上，一站可以通向几个方向，沿不同方向还可能到同一个站。再次到达时，是直接跳过，还是要把这条新路线也算进去？本章在同一张小路网上比较最少跳数、枚举路线、依赖顺序和最低代价，看每个问题允许留下什么标记。

### 案例：一张有环、有会合点的路网

站点 S 要把包裹送到 Z。图中的箭头表示可以走的方向。沿 S→A 或 S→B 出发，都会到 T，此时会遇到“是否再处理一次 T”的问题。虚线的 T→S 是同样可走的边，单独标出来是因为它会让路线回到已经过的站。

~~~mermaid
flowchart LR
    S((S)) --> A((A))
    S --> B((B))
    A --> T((T))
    B --> T
    T -.->|回边| S
    T --> Z((Z))
~~~

先拿这张路网找路线，再把边改作依赖或加上耗时，依次回答四个问题。

1. 跳数最少的路线是哪条？（BFS）
2. 不重复经过站点的路线有哪些？（回溯枚举简单路径）
3. 把边读作依赖时，能否排出执行顺序？（拓扑排序）
4. 给路段加上非负耗时后，代价最低的路线是哪条？（Dijkstra）

代码的顶点 ID 用短字符串。邻接表以 `Map` 为索引，每个顶点都有一项，值是按给定顺序扫描的邻居数组，出边为空时用空数组。每个邻居也得在表中。下文 V 是顶点数，E 是有向边数，成本从邻接表已经建好开始计。`Map`/`Set` 操作沿用[首章的哈希模型](#%E8%A7%84%E8%8C%83%E4%BF%9D%E8%AF%81%E4%B8%8E%E5%AE%9E%E7%8E%B0%E6%A8%A1%E5%9E%8B)。

### 先定状态键

搜索前先定 state key (状态键)，也就是用哪些信息判断“到过的是同一个状态”。若想把两次到达合起来，至少要确认下一步能做什么、会新增多少代价，都能由这个键确定。

- 在本例的 BFS 和 Dijkstra 里，站点 ID 就够了：从某站点出发能走哪些边、每条边多少代价，只取决于当前站点，与之前怎么走来无关。
- 假设 T→Z 必须持钥匙，先空手到 T 和后来拿着钥匙到 T 能走的边不同。只按站点去重就可能错过第二次到达。此时用 `(站点, 钥匙集合)` 才能区分状态。
- 枚举路线时，还要保留到达的先后顺序。两条路线即使到同一个 T 也要分别输出，所以本章让每条分支各自记录路线，并用 `onPath` 检查当前路线里的重复站点。

[动态规划章](#12.%20%E5%8A%A8%E6%80%81%E8%A7%84%E5%88%92%E6%80%8E%E6%A0%B7%E5%AE%9A%E4%B9%89%E7%8A%B6%E6%80%81%E5%B9%B6%E5%AE%89%E6%8E%92%E6%9B%B4%E6%96%B0%E9%A1%BA%E5%BA%8F%EF%BC%9F)的“状态”是同一个概念：状态只记后续转移需要的信息。

### 标记什么、何时标记：四类搜索对照

四个问题都沿着边扩展候选状态，区别如下。后文每一节展开一行。

| 要回答的问题 | 当前保留什么 | 何时更新 |
|---|---|---|
| BFS 求最少跳数 | 已发现的站点及其第一个前驱 | 首次**入队**时确定，全局有效 |
| 回溯枚举简单路径 | 正在尝试的路线中已有的站点 | 进入时标记，**返回时撤销** |
| Kahn 拓扑排序 | 每项任务还欠几个前驱 | 前驱出队时减一，归零入队 |
| Dijkstra 求非负权最短路 | 已找到的最短候选距离和已定型的顶点 | 发现更短路线时改候选，有效的最小项**出堆**时定型 |

### BFS：首次入队时全局标记

只要找一条能到 Z 的路线，沿一条分支深入、走不通再回头的 DFS 就够了。假如路网多一条 B→Z，先走 A 的 DFS 仍可能先返回三跳的 S→A→T→Z，错过两跳的 S→B→Z。要求最少跳数时，要把按分支深入改为按距离分层，代价是要保存一批等待扩展的顶点。

breadth-first search (BFS，广度优先搜索) 用先进先出的队列按跳数分层。处理队首的 d 层顶点时，新发现的邻居要再走一条边，排在所有已入队的 d 层顶点之后。若到这个邻居还有更短的路线，它的倒数第二站会在更早一层被处理，这个邻居也会更早入队。因此第一次发现就能记下最少跳数，后续再到这一站可直接跳过。

用 `parent` 同时记录“已发现”和首个父节点，并在入队时就写入。如果等出队时才标记，同一个顶点可能被不同前驱重复排进队列。

| 处理的顶点 | 新发现的邻居 | 队列（队首→队尾） | `parent` 新增 |
|---|---|---|---|
| S | A、B | A、B | A←S，B←S |
| A | T | B、T | T←A |
| B | T 已发现 | T | — |
| T | S 已发现，Z | Z | Z←T |
| Z | 到达目标 | — | — |

从 Z 沿父节点回溯得到 S→A→T→Z，共 3 条边。若邻接表把 B 放在 A 前，会返回 S→B→T→Z；两条都是最少边数路径，返回哪条由邻接顺序决定。

~~~javascript
const routes = new Map([
  ['S', ['A', 'B']],
  ['A', ['T']],
  ['B', ['T']],
  ['T', ['S', 'Z']],
  ['Z', []]
]);

function shortestUnweightedPath(graph, start, target) {
  if (!graph.has(start) || !graph.has(target)) return null;
  const parent = new Map([[start, null]]); // 同时是全局 visited；所以 null 不能作顶点 ID
  const queue = [start];
  for (let head = 0; head < queue.length; head++) {
    const vertex = queue[head];
    if (vertex === target) break;
    for (const next of graph.get(vertex)) {
      if (parent.has(next)) continue;
      parent.set(next, vertex); // 入队时标记
      queue.push(next);
    }
  }
  if (!parent.has(target)) return null;
  const path = [];
  for (let v = target; v !== null; v = parent.get(v)) path.push(v);
  return path.reverse();
}

shortestUnweightedPath(routes, 'S', 'Z'); // ['S', 'A', 'T', 'Z']
~~~

起点或目标不存在、目标不可达时返回 `null`；起点等于目标时返回 `[start]`。每个顶点入队一次，每条边检查一次，时间 O(V + E)，额外空间 O(V)。出队用递增的 `head` 下标而不是 `shift`，队首前进时不搬移剩余元素，原因见[队列和栈章](#5.%20%E5%BE%85%E5%A4%84%E7%90%86%E7%9A%84%E5%B7%A5%E4%BD%9C%E8%AF%A5%E7%94%A8%E9%98%9F%E5%88%97%E8%BF%98%E6%98%AF%E6%A0%88%EF%BC%8C%E5%90%84%E6%80%8E%E6%A0%B7%E5%AE%9E%E7%8E%B0%EF%BC%9F)。

全局 visited 在这里成立，是因为每个顶点只需保留一条最短路线的父节点。这不意味着一个顶点只能出现在一条合法路线上，下一节就是反例。

### 回溯：标记只属于当前路径，返回时撤销

要列出所有不重复经过站点的路线（simple path (简单路径)），S→A→T→Z 和 S→B→T→Z 都应输出。BFS 的 `parent` 只记住了 T 的第一个父节点 A；如果把全局 visited 用于路径枚举，T 经 A 标记后，经 B 到达 T 的分支会被错误剪掉。

backtracking (回溯) 沿候选边选择下一站，把它加到 `path` 和 `onPath`，再递归扩展。到 Z 时把路径复制一份，后续弹栈才能只改工作中的 `path`。回到上一层时撤销刚加入的站点和对应标记。

图的两部分都走到 T。上半部分沿 A 到 T，S 已在 `onPath` 里，跳过 T→S，沿 T→Z 输出第一条路线。回到 S 时 `path` 只剩 [S]，`onPath` 也只剩 S。下半部分改选 B，此时可再次进入 T。

![两个分支中的 path 与 onPath 状态，以及返回时如何撤销标记](../../engineering-foundations/computation/resources/graph-search-and-backtracking-backtrack.svg)

~~~javascript
function allSimplePaths(graph, start, target) {
  const results = [];
  if (!graph.has(start) || !graph.has(target)) return results;
  const path = [start];
  const onPath = new Set([start]);

  function visit(vertex) {
    if (vertex === target) {
      results.push(path.slice());
      return;
    }
    for (const next of graph.get(vertex)) {
      if (onPath.has(next)) continue; // 只有本路径内重复才构成环
      onPath.add(next);
      path.push(next);
      visit(next);
      path.pop();
      onPath.delete(next); // 撤销，让别的分支复用 next
    }
  }

  visit(start);
  return results;
}

allSimplePaths(routes, 'S', 'Z'); // [['S', 'A', 'T', 'Z'], ['S', 'B', 'T', 'Z']]
~~~

结果用顶点序列区分路线，所以邻接数组里不能有重复邻居，否则同一路线会输出两次；若平行边本身代表不同路线，结果里还要记下走的是哪条边。

在完全有向图里，只算刚好用上全部 V−2 个中间顶点的路线，每种排列都能走通，就有 (V−2)! 条。令 C 为检查过的候选边数，L 为复制出的路径总长度，时间是 O(1 + C + L)。即使输出很少，C 也可能很大，因为一些路线前缀最后到不了目标。递归栈、`path` 与 `onPath` 占 O(V)，输出另计。改用[显式栈](#%E6%98%BE%E5%BC%8F%E6%A0%88%E6%80%8E%E6%A0%B7%E4%BB%A3%E6%9B%BF%E9%80%92%E5%BD%92%EF%BC%9F)处理深图时，弹出一层仍要撤销对应的 `onPath` 标记。

### 拓扑排序：入度归零才可执行

现在把同样的站点当作任务，边 u→v 表示“完成 u 才能开始 v”。topological sort (拓扑排序) 要找一个满足所有依赖的顺序。若 T→S 也是依赖，S 等 T、T 又等先经过 S 的任务，环里无法有第一个任务。下表演示可执行的情况，特意删掉 T→S，剩下的是 directed acyclic graph (DAG，有向无环图)。

可以反复扫描还未输出的任务，找前驱都已完成的一项。长链中每次只有一项新就绪，反复扫描最坏要检查 O(V²) 项。Kahn 算法为每项任务存一个 in-degree (入度) 计数，此处表示还剩几个前驱。取出一个就绪任务时，只沿它的出边给后继减一。T 起初需要等 A、B 两个任务，计数第二次减到 0 时才加入 `ready` 队列。

| 操作 | ready 队列 | 输出 | 入度变化 |
|---|---|---|---|
| 初始化 | S | — | S=0，A=1，B=1，T=2，Z=1 |
| 取出 S | A、B | S | A、B：1→0 |
| 取出 A | B | S、A | T：2→1 |
| 取出 B | T | S、A、B | T：1→0 |
| 取出 T | Z | S、A、B、T | Z：1→0 |
| 取出 Z | — | S、A、B、T、Z | — |

~~~javascript
function topologicalOrder(graph) {
  const indegree = new Map(Array.from(graph.keys(), v => [v, 0]));
  for (const neighbors of graph.values()) {
    for (const next of neighbors) indegree.set(next, indegree.get(next) + 1);
  }
  const ready = Array.from(graph.keys()).filter(v => indegree.get(v) === 0);
  const order = [];
  for (let head = 0; head < ready.length; head++) {
    const vertex = ready[head];
    order.push(vertex);
    for (const next of graph.get(vertex)) {
      indegree.set(next, indegree.get(next) - 1);
      if (indegree.get(next) === 0) ready.push(next);
    }
  }
  return order.length === graph.size ? order : null; // null：不存在完整顺序
}

const dependencies = new Map([
  ['S', ['A', 'B']], ['A', ['T']], ['B', ['T']], ['T', ['Z']], ['Z', []]
]);
topologicalOrder(dependencies); // ['S', 'A', 'B', 'T', 'Z']
topologicalOrder(routes);       // null：T→S 使依赖成环
~~~

如果队列耗尽时还有未输出的任务，它们各有至少一个未输出的前驱。沿这些前驱一直走，有限图中必然重复某个顶点，所以存在依赖环。保留 T→S 时，S、A、B、T、Z 的初始入度是 1、1、1、2、1，队列起初就为空。此时返回 `null` 只说明无法排出完整顺序，Z 也会被阻塞，尽管它没有出边。

每个顶点和每条边各处理常数次，时间 O(V + E)，额外空间 O(V)。本实现按键和邻居的遍历顺序挑选就绪任务，A、B 对调也能得到合法顺序。如需固定谁先出队，可以给 `ready` 加优先级。只求静态拓扑序时，带判环的 DFS 也能用逆后序得到结果。若把就绪队列用于实际执行，出队只代表开始，后继的计数应在执行完成时扣减。

### Dijkstra：出堆才定型，过期项跳过

回到原路网，T→S 仍可走。现在每条边有一段非负耗时。BFS 得到的 S→A→T→Z 共三跳，耗时 8。S→B→T→Z 同样是三跳，耗时只有 6。要选更快的路线，就得把每条边的耗时加进去。

Dijkstra 算法每次处理暂定距离最小、尚未定型的顶点。可以每轮遍历距离表取最小值，O(V² + E) 的扫描版适合小图，边接近 V² 时也值得考虑。稀疏图上，找下一个顶点的扫描可能比检查边更贵，所以下面把取最小值交给堆，距离更新规则照旧。

距离表先记各站目前已知的最短距离，只有起点是 0。初始的 `Infinity` 表示暂时没找到路。沿一条边尝试改善后继的距离叫 relaxation (松弛)。若 `distances[v] + weight < distances[w]`，就把 w 的暂定距离和前驱换成新路线。

堆放的是“某站、某次找到的距离”这对记录。下面用惰性写法，找到更短的距离就新增一个堆项，旧项留到弹出时与距离表核对。只有有效的最小项才能进入 `settled`，从此确定最优距离，并检查它的出边。这里的堆只负责挑最小项，沿用[二叉堆实现](#%E5%AE%9E%E7%8E%B0%EF%BC%9A%E4%B8%80%E4%BB%BD%E4%BA%8C%E5%8F%89%E5%A0%86%EF%BC%8C%E4%B8%89%E7%A7%8D%E7%94%A8%E6%B3%95)。

下图把带权路网和每次弹出后的候选摆在一起，展示同一个 T 为什么在堆里同时有两个距离，以及哪一项最后会被跳过。

![从 S 扩展后，先经 A 得到 T:7，再经 B 得到 T:5。T:5 和 Z:6 依次定型，最后弹出过期的 T:7 并跳过](../../engineering-foundations/computation/resources/dijkstra-lazy-heap.svg)

剩余堆项按弹出优先级排在图上。T 定型后尝试沿回边时，S 已定型，可以跳过。沿定型结果的前驱回溯，最短路线是 S→B→T→Z。

**为什么出堆即可定型？** 起点距离为 0，非负边无法把它变得更短。之后，假设堆取出的有效项 v 还有更短的路线。沿那条路线找到第一个未定型的顶点 x，记它的前驱为 u。u 已经定型，且当时沿 u→x 检查过候选距离，所以 x 的有效堆项至多是这条路线到 x 的长度。剩余边都是非负的，这个前缀就已经比 v 的暂定距离短了。这样堆本应先取 x，和刚才取出 v 矛盾。

负权边可以让较长的前缀后来变短。假设临时给路网加一条 B→A、权重 −5 的边。A 会先以 1 定型，处理 B:4 时才发现经 B 到 A 只要 4 − 5 = −1，此时已经来不及改 A。本例先扫一遍边来检查非负权。含负权时可用支持负边的算法，例如 Bellman–Ford 也能检测从源点可达的负权环。

> [!example]- 可运行：惰性 Dijkstra
> 依赖[堆章](#6.%20%E4%B8%8D%E6%96%AD%E5%8A%A0%E5%85%A5%E4%BB%BB%E5%8A%A1%E6%97%B6%EF%BC%8C%E6%80%8E%E6%A0%B7%E6%8C%81%E7%BB%AD%E5%8F%96%E5%87%BA%E6%9C%80%E9%AB%98%E4%BC%98%E5%85%88%E7%BA%A7%EF%BC%9F)的二叉堆 `BinaryHeap(higher)`：构造时传入“谁优先”的比较函数，提供 `size`、`push(item)` 和 `pop()`（返回最优先项）。这里传 `(a, b) => a.distance < b.distance`，即最小堆。
> 边权和计算出的候选路径长度均按 JavaScript 安全整数处理。候选距离超出安全范围时抛错，避免两个实际不同的距离因舍入变成同一个值。
>
> ~~~javascript
> function dijkstra(graph, source) {
>   for (const edges of graph.values()) {
>     for (const { to, weight } of edges) {
>       if (!Number.isSafeInteger(weight) || weight < 0) throw new RangeError('weights must be non-negative integers');
>       if (!graph.has(to)) throw new RangeError('every destination must be a graph vertex');
>     }
>   }
>   const distances = new Map(Array.from(graph.keys(), v => [v, Infinity]));
>   const previous = new Map();
>   const settled = new Set();
>   const heap = new BinaryHeap((a, b) => a.distance < b.distance);
>   if (!graph.has(source)) return { source, distances, previous };
>   distances.set(source, 0);
>   heap.push({ vertex: source, distance: 0 });
>
>   while (heap.size > 0) {
>     const { vertex, distance } = heap.pop();
>     if (distance !== distances.get(vertex) || settled.has(vertex)) continue; // 过期项
>     settled.add(vertex); // 出堆才定型
>     for (const { to, weight } of graph.get(vertex)) {
>       if (settled.has(to)) continue;
>       const candidate = distance + weight;
>       if (!Number.isSafeInteger(candidate)) throw new RangeError('path cost exceeds the safe integer range');
>       if (candidate < distances.get(to)) {
>         distances.set(to, candidate);
>         previous.set(to, vertex);
>         heap.push({ vertex: to, distance: candidate });
>       }
>     }
>   }
>   return { source, distances, previous };
> }
>
> function weightedPath({ source, distances, previous }, target) {
>   if (!(distances.get(target) < Infinity)) return null;
>   const path = [target];
>   while (path[path.length - 1] !== source) path.push(previous.get(path[path.length - 1]));
>   return path.reverse();
> }
>
> const weightedRoutes = new Map([
>   ['S', [{ to: 'A', weight: 1 }, { to: 'B', weight: 4 }]],
>   ['A', [{ to: 'T', weight: 6 }]],
>   ['B', [{ to: 'T', weight: 1 }]],
>   ['T', [{ to: 'S', weight: 2 }, { to: 'Z', weight: 1 }]],
>   ['Z', []]
> ]);
> const result = dijkstra(weightedRoutes, 'S');
> console.log(result.distances.get('Z'));         // 6
> console.log(weightedPath(result, 'Z'));          // ['S', 'B', 'T', 'Z']
> ~~~
>
> `dijkstra` 把源点和距离、前驱表一起返回，`weightedPath` 由 Z 往回走到这次的源点。若目标顶点不存在或距离仍为 `Infinity`，返回 `null`。

每个顶点最多定型一次并扫描一次出边，所以成功松弛至多 E 次。连起点在内，惰性堆一共插入至多 E + 1 项，每项最多弹出一次。时间为 O(V + E log(E + 1))，空间 O(V + E)。支持 decrease-key (原地降低键值) 的索引优先队列可以直接改原堆项，让每个顶点只占一项，时间为 O((V + E) log V)，堆空间为 O(V)。

### 状态和顺序都定下来之后

拓扑排序里，任务 T 等 A、B 都完成后才处理。如果把任务换成求一个子问题，“完成 A、B”就是先算出下游会读的两个值。多个状态都需要同一个结果时，可以只算一次，后面重复读取。下一章从这个关系出发说明[动态规划怎样定义状态并安排更新顺序](#12.%20%E5%8A%A8%E6%80%81%E8%A7%84%E5%88%92%E6%80%8E%E6%A0%B7%E5%AE%9A%E4%B9%89%E7%8A%B6%E6%80%81%E5%B9%B6%E5%AE%89%E6%8E%92%E6%9B%B4%E6%96%B0%E9%A1%BA%E5%BA%8F%EF%BC%9F)。

> [!info]- 来源
> - 邻接表遍历、BFS 按边数找最短路并在首次发现时记录父边：[Sedgewick 与 Wayne, *Algorithms*, 4th ed., §4.1 “Undirected Graphs”](https://algs4.cs.princeton.edu/41graph/)，作者实现 [BreadthFirstPaths.java](https://algs4.cs.princeton.edu/code/edu/princeton/cs/algs4/BreadthFirstPaths.java.html)；原理同样适用于本页的有向邻接表。
> - DAG 才有拓扑序，DFS 逆后序也能产生拓扑序：[*Algorithms*, 4th ed., §4.2 “Directed Graphs”](https://algs4.cs.princeton.edu/42digraph/)。本页采用 Kahn 入度实现，对照作者的 [TopologicalX.java](https://algs4.cs.princeton.edu/code/edu/princeton/cs/algs4/TopologicalX.java.html)。
> - Dijkstra 的非负权前提、松弛、索引优先队列复杂度和 Bellman–Ford 的负权环检测。惰性实现通过重复入堆保留更新过的候选距离。[*Algorithms*, 4th ed., §4.4 “Shortest Paths”](https://algs4.cs.princeton.edu/44sp/)、[DijkstraSP.java](https://algs4.cs.princeton.edu/code/edu/princeton/cs/algs4/DijkstraSP.java.html)、[LazyDijkstraSP.java](https://algs4.cs.princeton.edu/44sp/LazyDijkstraSP.java.html)
> - 用线性扫描取最小距离、稠密图与稀疏图上的不同成本：[MIT 6.006, Spring 2020, Lecture 13 “Dijkstra’s Algorithm”](https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-spring-2020/d819e7f4568aced8d5b59e03db6c7b67_MIT6_006S20_lec13.pdf)，第 4 页，优先队列实现对照。
> - 四个问题的中间状态、负权反例与输出均按本页代码复算。
## 12. 动态规划怎样定义状态并安排更新顺序？

路网的依赖例里，T 要等 A 和 B 都完成。把任务换成计算，T 就要读取已经算出的 A、B。如果下一个任务也读 A，可以直接复用那个值。dynamic programming (动态规划，DP) 先给每个子问题一个状态键，再写出用哪些旧结果计算这个状态、从哪些初值开始。本章的依赖边从所需状态指向读它的状态，计算顺序可以沿用[图搜索章的拓扑顺序](#%E6%8B%93%E6%89%91%E6%8E%92%E5%BA%8F%EF%BC%9A%E5%85%A5%E5%BA%A6%E5%BD%92%E9%9B%B6%E6%89%8D%E5%8F%AF%E6%89%A7%E8%A1%8C)。

本章用三个独立的小例子递进：Fibonacci 数列说明状态怎样消除重复计算；爬楼梯计数说明循环顺序怎样决定“算的是什么”；0/1 背包说明一维数组为什么要倒序更新，以及初值怎样切换问题的语义。

### 重叠子问题：记忆化或自底向上

Fibonacci 数列从 F(0) = 0、F(1) = 1 开始，从 F(2) 起每项等于前两项之和，F(n) = F(n−1) + F(n−2)。照公式递归求 F(5)，要分别展开 F(4) 和 F(3)。F(4) 会直接请求一次 F(2)，也会经 F(3) 再请求一次。F(5) 的另一支 F(3) 还会再请求一次，一共三次。每个递归调用最多展开两个更小的调用，时间上界 O(2ⁿ)，调用栈深度 O(n)。

三次请求的状态键都是 2，可以共用 F(2) 的值。memoization (记忆化) 保留按需递归，在表中记下第一次算出的结果。bottom-up (自底向上) 则从已知的 F(0)、F(1) 出发，先算 F(2) 再算更大的状态。这里每个新状态只读前两个值，调用方也只要最终结果，所以数组可以缩到两个变量。

~~~javascript
function fib(n) {
  if (!Number.isInteger(n) || n < 0 || n > 78) {
    throw new RangeError('n must be an integer between 0 and 78');
  }
  if (n <= 1) return n;
  let previous = 0; // F(i-2)
  let current = 1;  // F(i-1)
  for (let i = 2; i <= n; i++) {
    [previous, current] = [current, previous + current];
  }
  return current;
}
~~~

进入第 i 轮前，`previous = F(i−2)`、`current = F(i−1)`；这一轮把二者同时推进为 F(i−1)、F(i)。解构赋值先用旧值算出右侧两项，再一起赋给左侧，所以不会读到半更新的值：

| i | 进入时 `(previous, current)` | 本轮之后 | 新的 `current` |
|---:|---|---|---:|
| 2 | (0, 1) | (1, 1) | F(2) = 1 |
| 3 | (1, 1) | (1, 2) | F(3) = 2 |
| 4 | (1, 2) | (2, 3) | F(4) = 3 |
| 5 | (2, 3) | (3, 5) | F(5) = 5 |

这里的 O(n) 数的是加法次数。按固定宽度数值模型，时间 O(n)，额外空间 O(1)。这个 Number 示例只接受 0 到 78，F(79) 已越过安全整数上限。用 BigInt 可以算更大的精确值，同时要计逐渐增长的位数成本。数值和计算方法见[首章的数值口径](#%E6%95%B0%E5%80%BC%E8%A1%A8%E7%A4%BA%EF%BC%9A%E5%AE%89%E5%85%A8%E6%95%B4%E6%95%B0%E4%B8%8E%E4%BD%8D%E6%95%B0%E6%88%90%E6%9C%AC)。

### 计数：循环嵌套决定计的是什么

爬楼梯每次从 `steps` 选一个正整数步长，问恰好走到第 n 级有多少种走法。若要输出路线，可以用上一章的回溯。只求数量时，`1+2` 与 `2+1` 同样到达第 3 级，若还要往上走，两种前缀都能接相同的步长。可以把这两条前缀都计入第 3 级的总数，后面的状态只读取这个总数。

定义 `ways[total]` 为总和恰为 total 的有序序列数。`ways[0] = 1` 代表一步不走的空序列，这样在它后面接一步就能计入只走一步的方案。每个非空序列恰好有一个最后步长。删掉最后一步 `step`，剩下的步长和为 `total − step`，在这个总和的每条序列后面接一次 `step`，便得到这一类的全部贡献。步长为正，所以从小到大计算 total 时，读到的旧值都已经算完。

~~~javascript
function climbStairs(n, steps) {
  if (!Number.isSafeInteger(n) || n < 0) throw new RangeError('n must be a non-negative integer');
  if (new Set(steps).size !== steps.length) throw new RangeError('steps must be distinct');
  for (const step of steps) {
    if (!Number.isSafeInteger(step) || step <= 0) throw new RangeError('steps must be positive integers');
  }
  const ways = new Array(n + 1).fill(0);
  ways[0] = 1;
  for (let total = 1; total <= n; total++) {   // 外层：目标总和
    for (const step of steps) {                // 内层：最后一步的步长
      if (total >= step) ways[total] += ways[total - step];
    }
    if (!Number.isSafeInteger(ways[total])) throw new RangeError('count exceeds the safe integer range');
  }
  return ways[n];
}
~~~

`steps = [1, 2]`、`n = 3` 时：

| total | 读到的状态 | 各步长贡献 | `ways[total]` |
|---:|---|---|---:|
| 0 | — | 空序列 | 1 |
| 1 | `ways[0] = 1` | step 1：1 | 1 |
| 2 | `ways[1] = 1, ways[0] = 1` | step 1：1；step 2：1 | 2 |
| 3 | `ways[2] = 2, ways[1] = 1` | step 1：2；step 2：1 | 3 |

3 种走法是 1+1+1、1+2、2+1；外层是总和，所以每条有序序列恰好在它的最后一步被加进一次，1+2 与 2+1 算两种。

对调循环后，外层先处理步长 1，只能用 1 拼出各级，`ways` 是 [1, 1, 1, 1]。再处理步长 2，走到第 3 级时，原有的 `1+1+1` 之外，只能从第 1 级接一个 2，得到 `1+2`。此时添加 1 的那一轮已经结束，不会另把 `2+1` 算一次。每个组合都按步长在 `steps` 中的次序加入，因此结果是两个不计顺序的组合。

空步长数组时，`n = 0` 返回 1（空序列），`n > 0` 返回 0。设步长有 k 个，n 个状态各检查 k 个步长，表占 n + 1 个槽，检查不同步长的集合占 O(k)。时间为 O((n + 1)(k + 1))，空间为 O(n + k + 1)。代码把步长当成互异选项，并拒绝越过安全整数范围的计数。

### 0/1 背包：一维数组为什么要倒序

爬楼梯可以反复用同一个步长。0/1 knapsack (0/1 背包) 给每件物品一个重量和价值，要求总重量不超过容量 W，并求最大总价值。每件物品只能取零次或一次。压缩状态表后，要靠读取值的轮次保住这个限制。

先用带物品轮次的二维表定义状态：`dp[i][c]` 为只考虑前 i 件物品、总重量不超过 c 时的最大价值，`dp[0][c] = 0`。第 i 件物品重量 w、价值 v：

`dp[i][c] = max(dp[i−1][c], dp[i−1][c−w] + v)`（`c >= w` 时；否则只取前一项）

选当前物品后，剩余容量 `c−w` 的子问题只能用之前的物品，这就是“每件最多一次”。

保留完整二维表方便核对每轮和回溯所选物品，要用 (n + 1)(W + 1) 个槽。只求价值时，当前行只读取上一行，空间可以压到 W + 1 个槽。让同一个数组 `best` 同时装着还没更新的上一行和已经更新的当前行。写 `best[c]` 时，两个来源 `best[c]`、`best[c−w]` 都必须还是上一行的值。

- **容量从大到小。** w > 0 时，来源 `c−w` 比 c 小，本轮还没轮到它，所以读到加入当前物品之前的值。w = 0 时，两个来源都是 `best[c]`，写入前先读一次旧值，同样只尝试加入一次。
- **容量从小到大。** w > 0 且 `c−w >= w` 时，来源槽本轮已经更新，可能已经选了当前物品。按这个方向做完一轮，就允许正重量物品被反复选。

~~~javascript
function knapsack(capacity, weights, values) {
  if (!Number.isSafeInteger(capacity) || capacity < 0) {
    throw new RangeError('capacity must be a non-negative integer');
  }
  if (weights.length !== values.length) throw new RangeError('each weight needs one value');
  const best = new Array(capacity + 1).fill(0);
  for (let i = 0; i < weights.length; i++) {
    const weight = weights[i];
    const value = values[i];
    if (!Number.isSafeInteger(weight) || weight < 0 || !Number.isSafeInteger(value)) {
      throw new RangeError('weights must be non-negative integers and values must be safe integers');
    }
    for (let c = capacity; c >= weight; c--) {
      const withItem = best[c - weight] + value;
      if (!Number.isSafeInteger(withItem)) throw new RangeError('value exceeds the safe integer range');
      best[c] = Math.max(best[c], withItem);
    }
  }
  return best[capacity];
}
~~~

例中容量 W = 4，允许留空。依次处理重量 2、价值 3 和重量 3、价值 4 的两件物品。下图对照更新第一件时两种扫描方向各从哪个轮次读取 `best[2]`，再沿倒序算到第二件。

![处理第一件时，倒序在 c=4 读到上一轮的 best[2]=0，升序却读到本轮写入的 3；倒序处理两件后 best[4]=4](../../engineering-foundations/computation/resources/knapsack-update-order.svg)

升序算出的 6 来自重复计入第一件。两件各取一次会重 5，只取第二件达到最优值 4。

### O(nW) 为什么叫伪多项式

n 件物品、整数容量 W 时，时间上界为 O((n + 1)(W + 1))，一维数组占 W + 1 个槽。W 是容量的数值，若用 b 位二进制表示，最大可达 2ᵇ − 1，表格的最坏大小随编码位数指数增长。这类对数值有多项式界的复杂度叫 pseudo-polynomial (伪多项式)。比如只有 10 件物品，容量却达到十亿，可以枚举 2¹⁰ = 1,024 个子集并核对各自的重量和价值，省掉按容量分配的数组。

### 初值和顺序决定问题的语义

背包变体仍要比较选或不选当前物品的收益。要看清每种变体，还要确定格子记录的是容量上限还是恰好达到的重量、初值有哪些合法方案，以及转移会读到哪一轮。

| 变体 | 怎样改 | 理由 |
|---|---|---|
| 允许不装满（本例） | 全部初始化为 0 | “什么都不选”价值 0 是合法方案 |
| 必须恰好装满 | 将状态改为“总重量恰为 c”，除 `best[0] = 0` 外初始化为“不可达”，转移跳过不可达来源 | 用上面两件物品时，重量恰为 4 的格子始终不可达 |
| 正重量物品可无限次选 | 容量从小到大更新 | 来源槽可以已含当前物品，比如上例可以两次取重量 2 的物品 |

还有几条边界：

- 允许留空位时，价值为负的物品可以直接跳过，提高价值且维持重量约束。恰好装满时则要看能否凑出所需重量。
- W = 0 时零重量物品仍会各处理一次，正价值的零重量物品各取一次。
- 可无限次选时，若有零重量、正价值的物品，最优值没有有限上界。
- 价值改用 BigInt 后，比较与加法的成本还取决于价值的位数。

### 转移次数之外的成本

背包把这一轮要写的格子排成确定的顺序，复杂度数的是转移次数。若表是连续存储的，倒序扫描时还能预先知道下一次要访问的地址；换成沿节点指针走，访问次数可以相同，搬数据的代价却会变。下一章用一次具体的求和比较[连续扫描与链表遍历](#13.%20%E5%90%8C%E6%A0%B7%E6%98%AF%20O%28n%29%EF%BC%8C%E4%B8%BA%E4%BB%80%E4%B9%88%E8%BF%9E%E7%BB%AD%E6%89%AB%E6%8F%8F%E5%BE%80%E5%BE%80%E6%AF%94%E9%93%BE%E8%A1%A8%E9%81%8D%E5%8E%86%E5%BF%AB%EF%BC%9F)。

> [!info]- 来源
> - 计数递推、有限容量背包的表格转移与状态定义。[Antti Laaksonen, *Competitive Programmer’s Handbook*, ch. 7 “Dynamic programming”, §7.1 “Coin problem”、§7.4 “Knapsack problems”](https://cses.fi/book/book.pdf)
> - Fibonacci 的递归分支、楼梯循环互换的结果、背包装满、零重量与升序更新的例子，以及计数和价值越过安全整数时的结果，按 Node.js v26.13.1 复算。
> - 背包时间随容量 W 的数值增长、按输入位数不是多项式：同上 §7.4 的 O(nW) 分析；伪多项式的定义按 W 的编码长度推出。
> - F(78) 与 F(79) 相对 `Number.MAX_SAFE_INTEGER` = 2⁵³−1 = 9,007,199,254,740,991 的位置：[ECMAScript 2026 `Number.MAX_SAFE_INTEGER`](https://tc39.es/ecma262/2026/multipage/numbers-and-dates.html#sec-number.max_safe_integer)，数值由 BigInt 复算。
## 13. 同样是 O(n)，为什么连续扫描往往比链表遍历快？

上一章倒着扫背包表，每次访问的下标一开始就能算出来。若把同样多的值存进链表，也能逐项访问，只是要先读出当前节点的链接，才知道下一项在哪。本章用同一次求和区分要搬多少数据、能不能提前发出读取，并据此判断顺序扫描和频繁改链各适合什么布局。

这里另选四个时长 `[4, 7, 1, 3]` 求和，方便逐个标出地址。两种布局都得到 15。处理器从下一级取数据时会成块填入 cache (缓存)，一个这样的块叫 cache line (缓存行)。教学模型里一行 64 B，时长和指针各 8 B，链表节点无填充、共 16 B。地址和传输量用于推算，具体耗时要在目标机器上测量。

### 复杂度数的是步数，不是搬运

两种写法都做 n 次访问和累加。要看每次访问需要什么数据，先在图里数这些数据各落在哪一行，再沿链接找下一次读取的地址。

![数组的四个时长共享一条 64 B 缓存行；链表的四个节点各在不同缓存行，前一节点的 next 给出后一节点地址](../../engineering-foundations/computation/resources/memory-hierarchy-and-data-locality-access-layout.svg)

- **数组。** 从 `0x1000` 开始，每项偏移 i × 8 B，四项都在 `[0x1000, 0x1040)` 这条缓存行里。读完这一行，四个时长都已随行取得。
- **链表。** 节点 A 在 `0x2000`，读到 A 的 `next` 才知道 B 在 `0x5080`，取到 B 又才能知道 C 的地址。图里的箭头表示这个读取依赖。

> [!example] 同一缓存层的填充次数
> 假设图中涉及的缓存行起初都不在所观察的缓存层，也没有预取抢先填充：
> - 数组填充 1 次，传输 64 B，其中四个时长共占 32 B。
> - 链表的四个节点在不同的行，填充 4 次，传输 4 × 64 = 256 B，其中遍历要读的时长和链接共占 4 × 16 = 64 B。
>
> 若多个节点碰巧落在同一行，可以复用一次填充。数组跨越更多行时，也要再填充相应的行。两种布局下一次读取能否提前发出，还要看地址怎样得到。

### 延迟与带宽是两种约束

一次读取的 latency (延迟) 是从发出请求到数据可用的时间。bandwidth (带宽) 是单位时间能传送的数据量。所需的行如果已经在这一层缓存里，就能命中，否则要再去较远的缓存层或主存取。图里链表要等 A 的数据，才能发出 B 的请求，这首先是延迟问题。顺序扫描很大的数组时，即使多次读取能重叠，传输带宽也可能成为瓶颈。

两种约束对应两种瓶颈：

- **等得久**：一条依赖链上的每次读取都要等上一次的结果，延迟直接累加。
- **搬不动**：彼此独立的读取可以同时在途、重叠等待，但共享同一份带宽。流式循环若平均每项实际传输 s 字节、可用带宽 B 字节/秒，且已受带宽限制，吞吐上限约为 B/s 项/秒。这个估算不含计算时间，也预测不了一次依赖读取要等多久。

数组中读到第一个时长时就顺带取得邻近的值，之后读它们有机会命中，这叫 spatial locality (空间局部性)。短时间再次使用同一值，它可能还留在缓存里，这叫 temporal locality (时间局部性)。具体能留多久取决于缓存容量和这期间发生的其他访问。

> [!info] 历史：memory wall
> Wulf 与 McKee 在 1995 年指出，处理器速度与内存供数能力的差距在不断扩大，称之为 memory wall (内存墙)。程序在关键路径上等数据或已达带宽上限时，再提高算术吞吐也未必能加速；工作集已在缓存里、或计算量占主导时，内存供数就不一定是瓶颈。

### 数组：下一个地址可以提前算出

~~~c
#include <stddef.h>
#include <stdint.h>

uint64_t sum_array(void) {
    uint64_t durations[] = {4, 7, 1, 3};
    size_t count = sizeof durations / sizeof durations[0];
    uint64_t total = 0;
    for (size_t i = 0; i < count; i++) {
        total += durations[i];
    }
    return total;
}
~~~

`&durations[i]` 的字节地址是基址加 i 乘元素大小，比如 i = 2 时是 `0x1000 + 16 = 0x1010`。在 C 代码里用 `durations + i` 即可，指针加法已经按元素大小前进。

本例四项只占一条行，体现的是同一次填充内的空间复用。数组跨越多条行时，处理器不必等当前行返回就能算出后续地址：许多 hardware prefetcher (硬件预取器) 能识别这种规律并提前取数，处理器也可能让多个独立读取同时在途，这种能力常称为 memory-level parallelism (内存级并行，MLP)。

读取地址独立，累加本身仍有先后。`total` 的下一次更新要等上一次相加完成。编译器若展开循环并用多个累加器，可能把部分加法也重叠起来。实际能并行多少次读取或加法，取决于编译结果和目标处理器。

### 链表：先拿到 next 才知道下一站

~~~c
#include <stddef.h>
#include <stdint.h>

struct event_node {
    uint64_t duration;
    struct event_node *next;
};

uint64_t sum_events(struct event_node *head) {   /* 假设无环、尾节点 next 为 NULL */
    uint64_t total = 0;
    for (struct event_node *node = head; node != NULL; node = node->next) {
        total += node->duration;
    }
    return total;
}
~~~

每轮从当前节点读 `next`；只有这个值可用后，程序才知道下一个节点的地址。这种 pointer chasing (指针追逐) 让整条链形成地址依赖：节点分散且各行都未命中时，demand load (按需读取) 只能一个接一个地发出，每个依赖都可能暴露一次完整的等待。

等待 B 的行返回时，乱序执行的处理器还可以做链外的独立工作，另一条独立的链也可能同时发读取请求。只有这一条链可做时，无法重叠的等待才落到总耗时上。预取最容易利用规律地址；节点任意散布时，常见的顺序流预取器很难预知下一站。对受控的节点布局或 software prefetch (软件预取)，收益要在目标负载上测量。

### 选数组还是链表：看操作、布局和分配

| 操作 | 布局如何改变实际工作 |
|---|---|
| 逐项扫描 | 连续数组可以复用行内字节、提前读取后续地址。分散的节点布局要沿链接逐个取得地址 |
| 中间增删 | 数组要移动连续的一段，有机会用批量复制。已持有节点的链表只改附近链接，先按值找节点则仍要遍历 |
| 分配 | 连续数组扩容时要整块搬移。链表可以逐个分配节点，也可以从对象池取节点；实际遍历顺序由链接决定 |

所以，主要工作是按顺序扫描时，连续数组常是更好的起点；系统频繁改动已知节点、要求节点地址稳定，或同一对象要参加多个关系时，链表才可能更合适。节点大小、未命中次数、锁竞争和访问顺序都会改变实际成本，结论要用代表性的数据规模和访问模式测量。Linux 内核文档也提醒，能满足需求的简单数组通常有更好的数据局部性。

LRU 就属于频繁改动已知节点的场景。按键拿到节点后，只改动它和邻近节点的链接，工作量与链表长度无关，每次访存的代价仍取决于节点布局。详见[LRU 怎样维护最近使用的顺序](#4.%20%E6%80%8E%E6%A0%B7%E5%90%8C%E6%97%B6%E6%8C%89%E9%94%AE%E6%9F%A5%E6%89%BE%E5%B9%B6%E7%BB%B4%E6%8A%A4%E6%9C%80%E8%BF%91%E4%BD%BF%E7%94%A8%E9%A1%BA%E5%BA%8F%EF%BC%9F)及[各数据结构的操作界](#2.%20%E6%95%B0%E7%BB%84%E3%80%81%E9%93%BE%E8%A1%A8%E3%80%81%E6%A0%91%E5%92%8C%E5%93%88%E5%B8%8C%E8%A1%A8%E5%90%84%E9%9D%A0%E4%BB%80%E4%B9%88%E6%89%BE%E5%88%B0%E7%9B%AE%E6%A0%87%E3%80%81%E7%BB%B4%E6%8A%A4%E9%A1%BA%E5%BA%8F%EF%BC%9F)。

### 实例：各语言的“数组”保证什么布局

地址算式 `base + i × 8 B` 用的是 C 数组的布局。同样写 `values[i]`，此前 JavaScript 示例的复杂度只按下标访问次数计。要再用这一章的缓存行模型，先查实际类型的布局保证。下表据各语言标准或实现文档整理（2026-11-11）。

| 语言或类型 | 布局保证 |
|---|---|
| C 数组 | 元素连续；多维数组按行优先排列 |
| C++ `std::vector<T>`（`T` 非 `bool`） | 连续存储 |
| C++ `std::vector<bool>` | 专门化，不属于上面的连续保证 |
| C++ `std::list<T>` | 标准只规定操作、迭代器与复杂度，不规定节点布局 |
| JavaScript `Array` | 规范只定义索引属性、长度和操作行为，不承诺连续存储；V8 用 packed、holey 等元素种类优化常见数组，这是实现状态，不是语言承诺 |
| JavaScript `TypedArray` | 以固定数值类型查看 `ArrayBuffer` 的一段字节；程序仍无法据此推断物理地址或缓存行 |

### 访问模式还影响哪些选择

同一视角能解释许多看似无关的选择。它们是定位瓶颈的线索，不是脱离负载的通用结论：

| 选择 | 访问模式上的差别 |
|---|---|
| 行遍历与列遍历 | C 二维数组按行连续。大矩阵按列扫描要跨行跳，若回到某行时它的缓存行已经被替换，同一行会被反复载入 |
| false sharing (伪共享) | 两个核心访问不同字段，但字段落在同一缓存行，只要一方写就可能引起 cache coherence (缓存一致性) 流量，因为硬件按行协调各核心的副本。Linux 的 `perf c2c` 可定位被争用的行 |
| 外存索引 | 外存索引把一页里的多个分隔键一起读入，减少沿索引走过的页数。PostgreSQL 18 的 B-tree 还能沿叶页链接读键范围。见[外存的按页成本](#%E6%95%B0%E6%8D%AE%E5%9C%A8%E7%A3%81%E7%9B%98%E4%B8%8A%E6%97%B6%EF%BC%8C%E4%B8%BA%E4%BB%80%E4%B9%88%E6%8C%89%E9%A1%B5%E8%AE%A1%E6%88%90%E6%9C%AC%EF%BC%9F) |
| 扁平与节点式哈希表 | 节点式表把值放在独立节点，访问元素时要多读一次指针。当查找是瓶颈且调用方无需稳定的元素地址时，Abseil 的扁平 Swiss Table 将元素存入槽位，并用密集元数据成组筛选候选。节点式 Swiss Table 也能成组筛选，仍用间接访问保留地址稳定性。扩容时扁平表的元素地址会变 |
| 无分支代码与可预测分支 | 去掉分支可能增加无效工作或数据依赖；分支预测稳定时，保留分支也可能更快 |

### 侵入式链表：把节点嵌进对象之后，生命周期由谁管？

前面的链表用独立节点串起值。若同一个工作项既要在待处理队列里排队，又要保留在审计队列里，可以为每个队列各分配一个指回工作项的包装节点。经常入链、摘链时，包装节点也反复分配和回收。intrusive list (侵入式链表) 把两组前后链接直接嵌进工作项，两条链各走自己的链接。这样省下单独分配包装节点的工作，代价是对象要一直为两个链接字段预留空间，并在挂链期间保持地址有效。

Linux 用 `struct list_head` 表示一组 `next`、`prev`，嵌入对象后也称为钩子。每条链的表头同样是一个 `list_head`，充当环形双向链表的哨兵。空表时两个指针都指向表头自己。下面的工作项为两个关系各留一个钩子。

~~~c
struct work_item {
    u64 id;
    struct list_head ready_link;  /* 待处理队列的钩子 */
    struct list_head audit_link;  /* 审计队列的钩子 */
};
~~~

链表代码拿到的是钩子的地址。若要读工作项的 `id`，就要从成员的地址还原外层对象的起点。下图右侧用工作项 A 算这两个偏移。模型中 `u64` 和指针均为 8 B，无填充，所以 8 B 的 ID 后面是两个各占 16 B 的钩子。

![64 位无填充教学模型中 work_item A 的字段地址、成员偏移与 container_of 地址还原](../../engineering-foundations/computation/resources/intrusive-lists-in-linux-object-layout.svg)

**从钩子回到对象。** `offsetof(type, member)` 给出该成员离对象起点多少字节。Linux 的 `container_of(ptr, type, member)` 用成员地址减这个偏移，从 `ready_link` 得到 `0x1008 − 8 = 0x1000`，从 `audit_link` 得到 `0x1018 − 24 = 0x1000`。调用者要传对成员名，例如拿到的是 `audit_link`，就必须减 24。内核的 `list_entry()` 和 `list_for_each_entry()` 用这个计算拿到外层对象。需要保留 `const` 时可用 `container_of_const()`。

**一条链上的操作只改它自己的钩子。** 下图接着看工作项 A、B。先把两项尾插 ready 队列，同时把 A 放进 audit。看第二行摘下 A 的 ready 钩子，注意哪个环发生变化，哪个环仍留着 A。

![A 与 B 入队后 ready 和 audit 两个双向环，以及依次摘除 A.ready、B.ready 后的中间与最终状态](../../engineering-foundations/computation/resources/intrusive-lists-in-linux-ring-transitions.svg)

`list_add_tail` 和 `list_del_init` 在已知钩子时都只更新固定几条链接，查找节点和取锁另计。图中 `list_del_init` 把 `A.ready_link` 摘下，再把它的两个指针都设为自己。此时 audit 还持有 `A.audit_link`，所以 A 必须继续存活。两个 ready 钩子都摘下后，ready 表头也回到自指的空表状态。

**调用方负责对象的地址和存活时间。** 释放 A 前，要先从 ready 和 audit 等所有仍所属的链上摘下相关钩子，还要保证持有 A 的调用者和读者都已结束。锁负责保护链接的读写。传给操作的工作项在等待锁时仍要由调用方的所有权或引用计数保活。

对象挂链时，邻居保存的是这个对象内成员的地址，所以它必须留在原处。以图的第一行为例，浅拷贝 A 会把指向 B 钩子 `0x2008` 和表头 `0x8000` 的链接抄到副本。原链依旧指向 A 的钩子。要让副本独立入链，先用 `INIT_LIST_HEAD` 初始化它的每个钩子。

**同步要覆盖改变链接的地方。** `list_empty(&item->ready_link)` 在钩子已初始化、摘除使用 `list_del_init` 的约定下，可以检查钩子是否自指。存在并发时，检查和插入要在保护该链的同一把锁下完成。普通遍历和修改也需要相应同步。名字带 `safe` 的 `list_for_each_entry_safe` 提前记好下一项，解决的是循环体删除当前项后还能继续遍历的问题。若另一个执行者可以同时释放下一项，仍要有同步与生命周期保证。锁还须适合调用上下文，例如可睡眠的 mutex 应用在允许睡眠的上下文。

**让已经在遍历的读者走完。** 读写都持同一把锁最直接，长遍历也可能让其他操作等锁。若业务允许在途读者短暂看到刚删除的项，可用 read-copy-update (RCU，读-复制-更新)。读者在 `rcu_read_lock()` 与 `rcu_read_unlock()` 之间用 `list_for_each_entry_rcu()` 遍历，写者之间仍保持串行。

假设一个读者已读到 `A.ready_link`，这时写者用 `list_del_rcu()` 把 A 从 ready 摘下。读者还靠 A 的 `next` 找 B，所以摘除要保留 `next`，内核只把 `prev` 标记为不可用。等旧读者走完，即等宽限期结束（`synchronize_rcu()` 返回或 `call_rcu()` 回调执行），才可以重新初始化或重新插入这个钩子。需要尾插时用 `list_add_tail_rcu()`，`list_add_rcu()` 插在表头后。要释放 A，还须先解除 audit 等其他关系，并满足各自的读者和所有权约束。

侵入式链表适合对象地址稳定、频繁进出多个关系的场景。它省的是包装节点的分配。若相邻工作项照旧分散在内存中，遍历仍需要逐个读 `next` 来找下一项。主要操作是顺序扫描时，连续数组可以更直接地复用缓存行。

另外，非侵入式链表也不一定“每个元素分配两次”：C++ 标准只规定 `std::list` 的语义与复杂度，以 GCC 15.2 的 libstdc++ 为例，元素直接存放在节点自带的对齐存储里。这是一个实现样本，不是所有实现的保证。

### 主线一的产出：一份带成本模型的选型

回到事件页，先由访问方式决定用有序数组、哈希索引还是搜索树，再由成本模型说明总共要做几次操作，最后看布局会搬多少行或存储页。数据库的复合索引直接复用键序和按页访问这两个判断，见[约束与索引](#23.%20%E7%BA%A6%E6%9D%9F%E5%AE%88%E4%BD%8F%E5%93%AA%E4%BA%9B%E8%A7%84%E5%88%99%EF%BC%8C%E7%B4%A2%E5%BC%95%E5%8F%88%E6%80%8E%E6%A0%B7%E6%9C%8D%E5%8A%A1%E8%AF%BB%E5%8F%96%EF%BC%9F)。

判断完单次工作的计算和访存成本，还要决定一台机器上几份工作怎样同时执行、等待时如何交出执行机会。见[一份工作该交给进程、线程还是异步 I/O？](#14.%20%E4%B8%80%E4%BB%BD%E5%B7%A5%E4%BD%9C%E8%AF%A5%E4%BA%A4%E7%BB%99%E8%BF%9B%E7%A8%8B%E3%80%81%E7%BA%BF%E7%A8%8B%E8%BF%98%E6%98%AF%E5%BC%82%E6%AD%A5%20I/O%EF%BC%9F)。

> [!info]- 来源
> - 内存墙：[Wulf 与 McKee, “Hitting the Memory Wall: Implications of the Obvious” (1995)](https://doi.org/10.1145/216585.216588)。
> - C 数组连续存储、下标语义与指针加减按元素前进：[WG14 N3220, ISO/IEC 9899:2024 工作草案](https://www.open-std.org/jtc1/sc22/wg14/www/docs/n3220.pdf)，§6.2.5、§6.5.3.2、§6.5.7。
> - 缓存层级、规则访问预取、指针追逐与独立读取重叠（含固定步幅指针追逐示例）：[Intel 64 and IA-32 Architectures Optimization Reference Manual, 248966-050US](https://cdrdv2-public.intel.com/821612/248966-Optimization-Reference-Manual-V1-050.pdf)，§9.5.2–9.5.4；属于该微架构的说明，不是所有 CPU 的固定行为。
> - 简单数组与链表的数据局部性权衡、内嵌 `list_head`、`container_of()`、尾插、遍历、摘除与并发注意事项：[Linux 内核 “Linked Lists in Linux”](https://docs.kernel.org/core-api/list.html)，2026-11-11 核对。
> - `list_head` 结构、自指初始化、`list_add_tail`、`list_del_init`、`list_for_each_entry_safe`：[Linux mainline `include/linux/types.h`](https://github.com/torvalds/linux/blob/master/include/linux/types.h)、[`include/linux/list.h`](https://github.com/torvalds/linux/blob/master/include/linux/list.h)；`container_of()` 与 `container_of_const()`：[`include/linux/container_of.h`](https://github.com/torvalds/linux/blob/master/include/linux/container_of.h)；均为 2026-11-11 的 mainline。
> - mutex 可睡眠、不能用于中断上下文：[Linux 内核 “Generic Mutex Subsystem”](https://docs.kernel.org/locking/mutex-design.html)，2026-11-11 核对。
> - RCU 读者可能看到并发增删的项、写者串行化、宽限期后回收：[Linux 内核 “Using RCU to Protect Read-Mostly Linked Lists”](https://docs.kernel.org/RCU/listRCU.html)，Examples 1、2、4；`list_add_rcu`/`list_add_tail_rcu` 插入位置、`list_del_rcu` 保留 `next` 并标记 `prev`：[Linux mainline `include/linux/rculist.h`](https://github.com/torvalds/linux/blob/master/include/linux/rculist.h)；2026-11-11 核对。
> - 伪共享的并发读写条件与 `perf c2c` 的用途：[Linux 内核 “False Sharing”](https://docs.kernel.org/kernel-hacking/false-sharing.html)，2026-11-11 核对。
> - `std::vector`（非 `bool`）连续保证与 `std::list` 操作契约：[C++ 工作草案 vector.overview](https://eel.is/c++draft/vector.overview)、[list.overview](https://eel.is/c++draft/list.overview)，2026-11-11 核对；GCC 15.2.0 的 list 节点用对齐存储保存 T：[libstdc++ `stl_list.h`](https://github.com/gcc-mirror/gcc/blob/releases/gcc-15.2.0/libstdc%2B%2B-v3/include/bits/stl_list.h)。
> - JavaScript `Array` 的语言级索引语义与 `TypedArray` 对 `ArrayBuffer` 的视图：[ECMAScript 2026 Indexed Collections §23.1–23.2](https://tc39.es/ecma262/2026/multipage/indexed-collections.html)、[Structured Data §25.1](https://tc39.es/ecma262/2026/multipage/structured-data.html)；V8 元素种类：[V8 “Elements kinds”](https://v8.dev/blog/elements-kinds)，2025-02-28 更新。
> - PostgreSQL 18 B-tree 的索引页、叶页与有序范围扫描：[B-Tree Indexes §65.1.4.1](https://www.postgresql.org/docs/18/btree.html)、[nbtree README（REL_18_STABLE）](https://github.com/postgres/postgres/blob/REL_18_STABLE/src/backend/access/nbtree/README)；只适用于 PostgreSQL。
> - 扁平与节点式哈希表的元数据、分组匹配、元素位置与地址稳定性：[Abseil Swiss Tables Design Notes](https://abseil.io/about/design/swisstables)、[Abseil Container Guide, Hash Tables](https://abseil.io/docs/cpp/guides/container#hash-tables)。
## 14. 一份工作该交给进程、线程还是异步 I/O？

一个报表导出正在等数据库，还没读到的数据做不了压缩，但同一服务还有别的工作要推进。把导出从头到尾写成同步脚本很简单。放进长时间运行的服务后，就得看每一步是在等数据还是在用 CPU，以及它占住的执行资源是否还要服务别的工作。选好位置之后，还要知道取消时等到哪个信号才能收回资源。

### 案例：一次导出要等什么、算什么

账户报表服务的 worker process (工作进程) 已经领到导出作业 `job-demo-731` 的 attempt (执行尝试) 1，要把账户 `acct-17` 的报表 42 导出成压缩 CSV。以下用“导出进程”指运行整个作业的进程，用“工作线程”指进程里可分担计算的执行者。任务先由 API [持久受理](#202%20%E4%B9%8B%E5%89%8D%E5%BF%85%E9%A1%BB%E6%8F%90%E4%BA%A4%E4%BB%80%E4%B9%88%EF%BC%9F)，再由 worker [条件领取](#%E6%9D%A1%E4%BB%B6%E9%A2%86%E5%8F%96%EF%BC%9A%E5%85%88%E5%8D%A0%E6%89%A7%E8%A1%8C%E6%A7%BD%EF%BC%8C%E5%86%8D%E6%94%B9%E7%8A%B6%E6%80%81)。这里从领取成功后的执行开始。

| 阶段 | 做什么 | 主要开销 |
| --- | --- | --- |
| 读取 | 用数据库游标记住读到哪里，每次取一页，每页最多 100 行，最多读 12 页 | 等数据库经网络返回 |
| 格式化 | 把一行转成一条 CSV 文本 | 很短的 CPU 工作 |
| 压缩 | 默认用 Node 内置的 zlib gzip，对照方案用自建的同步增量压缩器 | CPU |
| 写出 | 把压缩字节写到本 attempt 专属目录里的临时文件 | 文件 I/O |
| 产物就位 | 关闭临时文件，再 `rename` 到同一文件系统上按 job 和 attempt 区分的路径 | 文件系统元数据操作 |

这些是教学参数。改名后的文件仍属于这次 attempt，服务完成[发布裁决](#%E4%B8%AD%E9%80%94%E5%A4%B1%E8%B4%A5%E7%95%99%E4%B8%8B%E4%BB%80%E4%B9%88%EF%BC%9A%E9%83%A8%E5%88%86%E8%BE%93%E5%87%BA%E4%B8%8E%E5%8F%91%E5%B8%83%E8%A3%81%E5%86%B3)后才将结果交给用户。同一服务的 API 进程也可以在当前 HTTP 请求里直接流出 CSV，[FastAPI](#18.%20%E5%BC%82%E6%AD%A5%20FastAPI%20%E6%8E%A5%E5%8F%A3%E4%B8%BA%E4%BB%80%E4%B9%88%E4%BB%8D%E4%BC%9A%E9%98%BB%E5%A1%9E%EF%BC%8C%E5%8F%96%E6%B6%88%E5%92%8C%E8%B5%84%E6%BA%90%E5%8F%88%E6%80%8E%E6%A0%B7%E6%94%B6%E5%B0%BE%EF%BC%9F) 和[停机](#21.%20%E6%9C%8D%E5%8A%A1%E8%BF%9B%E7%A8%8B%E6%94%B6%E5%88%B0%E5%81%9C%E6%AD%A2%E4%BF%A1%E5%8F%B7%E5%90%8E%EF%BC%8C%E6%80%8E%E6%A0%B7%E6%8E%92%E7%A9%BA%E5%B7%A5%E4%BD%9C%E5%B9%B6%E5%AE%89%E5%85%A8%E9%80%80%E5%87%BA%EF%BC%9F)两章会追踪这种响应在请求结束时怎样收尾。

### 进程和线程各划出什么边界？

把压缩搬出当前执行路径前，先问要隔开的是什么。常见操作系统中，process (进程) 拥有自己的虚拟地址空间，是资源与保护边界。thread (线程) 是进程内的一条执行路径。同一进程的线程可以访问同一片进程内存和打开的文件等资源，各自保有寄存器状态和栈。

进程之间通常通过管道、套接字或消息交接数据，也可以显式共享内存，例如用 Linux 的 `mmap(MAP_SHARED)` 让两个进程看到同一片字节。把压缩放到独立进程，报表数据就需要经过这样的交接。

如果还要隔离权限，需要单独配置访问策略。以 Linux 为例，`fork()` 创建的子进程会继承用户身份和打开的文件描述符。运行不可信代码时，可以用 Landlock 等操作系统策略缩减它能访问的文件和网络。

### 并发和并行有什么区别？

concurrency (并发) 指多个任务在重叠的时间段内都有进展。只有一个处理单元时，调度器也可以让不同任务交替运行。parallelism (并行) 指多个处理单元在同一时刻各自执行指令。

在单线程 event loop (事件循环) 上，导出可以发出一次数据库读取，把等待留到以后，线程先处理别的回调。这是并发。一段同步压缩一旦开始运行，同一条线程上的其他回调就得等它返回。要让压缩和回调在多个核心上同时运行，还要看运行时能否并行执行这类代码，拆分和交接数据的成本值不值得付。

### 阻塞、非阻塞和异步 I/O 各指什么？

依次读完一份小文件的脚本，可以直接阻塞等待。服务里若在负责调度回调的线程上同步读报表下一页，等数据库的这段时间也占住了线程。要看线程何时能去做别的事，先区分调用方看到的三种契约。

- blocking I/O (阻塞 I/O) 会占住调用线程，直到操作完成或可以继续，例如对阻塞式套接字调用 `read()`。
- non-blocking I/O (非阻塞 I/O) 在操作暂时不能继续时立即返回。例如读到 `EAGAIN`，调用方可以通过 `poll()` 等待套接字就绪，再试读一次。
- asynchronous I/O (异步 I/O) 把操作的结果留到以后交付。以读取为例，收到的是实际读到的数据或错误。运行时可以用底层的就绪通知加试读，向上提供完成通知。

调用方能继续工作之后，还要问谁在等待或执行。网络可以由操作系统的就绪通知驱动，多个连接由同一条线程处理通知。Node.js 的异步文件 API 则可能由池里的线程代为做文件操作，调用方先去处理别的工作。具体路径见 [Node 的执行位置一章](#%E5%90%84%E7%B1%BB%20API%20%E5%AE%9E%E9%99%85%E5%9C%A8%E5%93%AA%E9%87%8C%E6%89%A7%E8%A1%8C%EF%BC%9F)。

以 JavaScript 为例，`await` 前的调用先在当前线程执行。等待未完成的 Promise 时，`async` 函数暂停，把控制权交还事件循环。Promise 成功或失败后，原线程再运行后续代码。底层操作去哪里，由被调用的 API 决定。

只有同步 API 时，可以用有界的阻塞线程池，把等待转给池里的一条线程。下图从报表的读页、写文件这类 I/O 阶段出发，最后要找出两条路径都得限制的资源。

~~~mermaid
flowchart TD
    IOWait[I/O 阶段] --> HasAsync{运行时有合适的<br/>异步 API？}
    HasAsync -->|有| AsyncAPI[用异步 API<br/>等待期间事件循环<br/>处理其他工作]
    HasAsync -->|没有| BlockingPool[放进有界线程池<br/>每个等待<br/>占一个池线程]
    AsyncAPI --> Limit[限制在途操作<br/>连接、缓冲和队列]
    BlockingPool --> Limit
~~~

对数据库读页来说，主线程让出来以后，查询仍占着连接和缓冲区。若同步操作放进池里，还要给那一边的线程和队列设上限。

### 三种执行资源各要你负责什么？

把工作交出去时，先记下谁拥有它的状态、用掉哪些额度。异步 I/O 要记在途操作、连接和缓冲区。线程池还要限制执行槽和队列，并为共享的可变状态定规则。独立进程要计入启动、额外内存和消息序列化，并为子进程管理退出。带着这些成本，再决定 CPU 计算是否值得搬走。

### CPU 工作该放在哪里？

报表的单行格式化很短，可以随读页回调一起做。压缩若让同一线程上的其他回调等太久，就要确定希望改变哪项结果。一个方案可能同时需要满足表中的多项目标。

| 目标 | 可选路径 | 必须验证的条件 |
| --- | --- | --- |
| 独立的故障或地址空间边界 | 独立进程 | 进程边界能否隔开所需的故障或内存；不可信代码的权限要另外限制；跨进程交接数据的成本 |
| 让其他回调及时运行 | 能拆短就分片并在片段间让出。单片仍太长时把计算交给另一条线程或进程 | 分片的最长耗时或移交后的响应延迟，在目标负载下能否满足预算 |
| 必须跨核并行 | 能真正并行执行这类工作的线程；否则用多进程 | 运行时是否真的并行执行；机器有没有可用的处理单元和 CPU 配额；数据交接成本；若同时有响应预算，两项都要满足 |

工作线程有自己的调度机会。即使两条线程只能交替运行，事件循环也有机会处理就绪回调。要知道能否满足延迟预算，仍要用目标负载验证。

回到 `job-demo-731`，事件循环发起异步读页，并在页返回后推进导出。压缩有两条可选路径。

- 默认调用 Node 内置的异步 zlib gzip，计算已由 libuv 线程池承担。调用者要关注同一池里还排了哪些工作。
- 对照方案用自建的同步增量压缩器。同一份报表的前后页要共用压缩状态。假设即使拆成最短可用的片段也超出主线程响应预算，就把各页按顺序交给同一条 `worker_threads` 工作线程，让主线程还能处理其他回调。

这个对照方案的完整协议（每页确认、收尾、归还 worker 槽）在 [Node 的执行位置一章](#17.%20Node.js%20%E7%9A%84%E5%B7%A5%E4%BD%9C%E5%AE%9E%E9%99%85%E5%9C%A8%E5%93%AA%E4%B8%AA%E7%BA%BF%E7%A8%8B%E6%88%96%E8%BF%9B%E7%A8%8B%E4%B8%8A%E6%89%A7%E8%A1%8C%EF%BC%9F)；默认方案的流水线与背压在[流一章](#20.%20%E6%B5%81%E6%80%8E%E6%A0%B7%E6%8A%8A%E2%80%9C%E6%85%A2%E4%B8%8B%E6%9D%A5%E2%80%9D%E9%80%90%E6%AE%B5%E4%BC%A0%E5%9B%9E%E6%BA%90%E5%A4%B4%EF%BC%8C%E4%B8%AD%E9%80%94%E5%A4%B1%E8%B4%A5%E5%8F%88%E7%95%99%E4%B8%8B%E4%BB%80%E4%B9%88%EF%BC%9F)。

### 取消能证明什么？

用户取消作业、等待超时或进程要停机时，**请求停止**、**执行者停止使用资源**和**确认已提交的写入结果**各有信号。执行者观察到取消后，停止提交新工作，再按各 API 的约定等在途工作结束或确认取消。最后由资源的所有者在 `finally` 或等价的清理路径里释放资源。

POSIX 线程把“请求”和“结束”分得很清楚，可以作为参照：

- 新线程默认启用 deferred cancellation (延迟取消)，取消请求只在取消点处理；线程可以改成异步取消（可能在任意时刻处理），也可以暂时禁用取消。
- `pthread_cancel()` 返回成功，只说明取消请求已经排入，不说明线程已经终止。
- 线程处于 joinable 状态时，另一个线程可以调用 `pthread_join()` 等它结束。返回 `0` 表示等待成功，退出值为 `PTHREAD_CANCELED` 才表明它因取消而结束。

应用层更常遇到的是等待方先退出，底层操作继续运行。计时器到期只让取消代码获得调度资格，真实操作要通过支持取消的 API 才能提早结束。Node 的工作线程和 Python 的协程、线程分别怎样响应，见 [Node 的停止消息](#worker%20%E4%B8%BA%E4%BB%80%E4%B9%88%E6%94%B6%E4%B8%8D%E5%88%B0%E5%8F%96%E6%B6%88%E6%B6%88%E6%81%AF%EF%BC%9F)和 [Python 的线程取消](#%E5%8F%96%E6%B6%88%E7%AD%89%E5%BE%85%20to_thread%20%E7%9A%84%20Task%EF%BC%8C%E7%BA%BF%E7%A8%8B%E4%BC%9A%E6%80%8E%E6%A0%B7%EF%BC%9F)。浏览器端的对应契约见[取消、超时与并发](../../frontend/javascript/cancellation-timeouts-and-concurrency.md)。

在 `job-demo-731` 中，导出进程先停止发出下一页的读取，等本次查询返回或驱动确认取消后才能释放游标。临时文件要等写入停止、文件关闭后才能删除。已经交给文件系统的字节可能留下，[流一章](#%E4%B8%AD%E9%80%94%E5%A4%B1%E8%B4%A5%E7%95%99%E4%B8%8B%E4%BB%80%E4%B9%88%EF%BC%9A%E9%83%A8%E5%88%86%E8%BE%93%E5%87%BA%E4%B8%8E%E5%8F%91%E5%B8%83%E8%A3%81%E5%86%B3)会用它们解释为什么要有临时路径。一次业务写入是否生效，要查权威的持久状态，见[持久作业的取消和清理](#46.%20%E4%BB%BB%E5%8A%A1%E5%A4%B1%E8%B4%A5%E3%80%81%E8%A2%AB%E5%8F%96%E6%B6%88%E6%88%96%20worker%20%E5%A4%B1%E8%81%94%E5%90%8E%EF%BC%8C%E6%80%8E%E6%A0%B7%E6%94%B6%E5%B0%BE%E8%80%8C%E4%B8%8D%E9%87%8D%E5%A4%8D%E4%B9%9F%E4%B8%8D%E7%95%99%E5%AD%A4%E5%84%BF%EF%BC%9F)。

### 下一步：多个执行者共享状态时

现在可以把取消和压缩、写入的完成看成分别到达的事件。假如文件刚关好，取消也恰好来了，谁能决定提交改名还是只清理临时文件？把这个问题交给[共享状态一章](#15.%20%E5%A4%9A%E4%B8%AA%E6%89%A7%E8%A1%8C%E8%80%85%E5%85%B1%E4%BA%AB%E7%8A%B6%E6%80%81%E6%97%B6%EF%BC%8C%E6%80%8E%E6%A0%B7%E4%B8%8D%E4%B8%A2%E6%9B%B4%E6%96%B0%E3%80%81%E4%B8%8D%E4%BA%92%E7%9B%B8%E5%8D%A1%E6%AD%BB%EF%BC%9F)，先从一次更新怎样被覆盖讲起。

> [!info]- 来源
> - 进程与线程的边界：`fork()` 后父子进程内存空间分离，`mmap()` 的 `MAP_SHARED` 建立显式共享映射：[Linux man-pages 6.19, fork(2)](https://man7.org/linux/man-pages/man2/fork.2.html)，Description；[mmap(2)](https://man7.org/linux/man-pages/man2/mmap.2.html)，`MAP_SHARED` / `MAP_PRIVATE`；2026-11-11 核对。
> - 同一进程的 POSIX 线程共享全局数据与堆、各有栈与线程状态：[Linux man-pages 6.19, pthreads(7)](https://man7.org/linux/man-pages/man7/pthreads.7.html)，2026-11-11 核对。
> - 子进程继承凭据和打开的文件描述符；用 OS 策略限制文件与网络访问：[fork(2)](https://man7.org/linux/man-pages/man2/fork.2.html)，Description；[Linux kernel, Landlock](https://docs.kernel.org/userspace-api/landlock.html)，2026-11-11 核对。
> - 阻塞 `read`、非阻塞时返回 `EAGAIN`、`poll` 等待就绪、提交后收到完成通知：[read(2)](https://man7.org/linux/man-pages/man2/read.2.html)、[poll(2)](https://man7.org/linux/man-pages/man2/poll.2.html)、[aio(7)](https://man7.org/linux/man-pages/man7/aio.7.html)，2026-11-11 核对。
> - Node 回调式与 Promise 式文件 API（`fs.FSWatcher` 除外）使用 libuv 线程池：[Node.js v26.13.0, File system, Threadpool usage](https://nodejs.org/download/release/v26.13.0/docs/api/fs.html#threadpool-usage)，2026-11-11 核对。
> - Node 异步 zlib API 在内部线程池执行，同步 API 除外：[Node.js v26.13.0, Zlib, Threadpool usage](https://nodejs.org/download/release/v26.13.0/docs/api/zlib.html#threadpool-usage-and-performance-considerations)，2026-11-12 核对。
> - `worker_threads` 面向 CPU 密集型 JavaScript，I/O 优先使用内置异步 API：[Node.js v26.13.0, Worker threads](https://nodejs.org/download/release/v26.13.0/docs/api/worker_threads.html)，2026-11-12 核对。
> - 延迟与异步线程取消、取消请求不等于终止：[Linux man-pages 6.19, pthread_cancel(3)](https://man7.org/linux/man-pages/man3/pthread_cancel.3.html)，2026-11-11 核对。
> - joinable 线程的终止状态与 `PTHREAD_CANCELED`：[Linux man-pages 6.19, pthread_join(3)](https://man7.org/linux/man-pages/man3/pthread_join.3.html)，2026-11-11 核对。
## 15. 多个执行者共享状态时，怎样不丢更新、不互相卡死？

上一章把 `job-demo-731` 的计算和 I/O 放到了各自的执行位置。等文件写完时，完成回调想把 attempt 推向发布，取消回调可能也在等着把它转入清理。要避免两边都根据旧状态行动，先看一次更新是怎样被覆盖的。本章把问题缩小为两个线程同时加一个计数器。解决共同修改的问题后，再看怎样避免为保护状态而互相卡住。

### 读-改-写为什么会丢更新？

race condition (竞态) 指程序的正确性依赖并发操作恰好按某个顺序发生。单个线程反复执行 `count += 1`，读旧值、加一、写回就够了。换成两个线程，A 读出 10 后还没写回，B 也能读到 10。它们各自算出 11，再分别写回同一个位置，留下的是 11。顺序做两次应该是 12，这就是 lost update (丢失更新)。要保住两次增量，读、加、写这整步都要受保护。

下面用 Node.js 的两条工作线程复现。普通 JavaScript 对象各在线程自己的堆里，所以用 `SharedArrayBuffer` 专门共享一个 32 位整数的位置。各线程用自己的 `Int32Array` 视图访问同一格 `counter[0]`。每条线程加 100,000 次，主线程等两条线程都退出才读最终值，预期是 200,000。

~~~javascript
// 保存为 counter.cjs；node counter.cjs plain 或 node counter.cjs atomic
const { Worker, isMainThread, workerData } = require('node:worker_threads');

if (isMainThread) {
  const shared = new SharedArrayBuffer(Int32Array.BYTES_PER_ELEMENT);
  const mode = process.argv[2] ?? 'atomic';
  const workers = Array.from({ length: 2 }, () =>
    new Worker(__filename, { workerData: { shared, mode } }));
  Promise.all(workers.map(worker => new Promise((resolve, reject) => {
    worker.once('error', reject);
    worker.once('exit', code => code === 0 ? resolve() : reject(new Error(`exit ${code}`)));
  }))).then(() => console.log(Atomics.load(new Int32Array(shared), 0)));
} else {
  const counter = new Int32Array(workerData.shared);
  for (let i = 0; i < 100_000; i++) {
    if (workerData.mode === 'plain') counter[0]++;    // 读、加一、写回三步
    else Atomics.add(counter, 0, 1);                 // 一次不可分割的读-改-写
  }
}
~~~

`plain` 模式可能得到小于 200,000 的数，也可能碰巧正确。把 `counter[0]++` 换成 `Atomics.add` 后，两次读-改-写之间不能互相插入，`atomic` 模式每次都能得到 200,000。这里比较的是两种写法是否保住了所有增量。

### 共享不变量要选哪种所有权规则？

计数器要保住每次加一，导出协调者要保证同一次 attempt 只从“继续跑”转向发布或清理的一边。这种在并发修改下仍须成立的条件叫 invariant (不变量)。先找出哪些执行者能修改它，再为这些修改约定一种串行化规则。

| 所有权规则 | 怎样保住每次更新 | 适用范围与限制 |
| --- | --- | --- |
| mutex (互斥锁) | 同一时刻只有持锁者执行 critical section (临界区)，例如完整的读、改、写 | 修改者都得遵守同一套锁规则，持锁时间也计入其他执行者的等待 |
| atomic operation (原子操作) | 硬件或运行时保证一次读-改-写不可分割 | 适合能用单个原子操作表达的状态变化，例如加计数、设置标志位 |
| single writer (单写者) | 由一个协调者修改状态，其他执行者发消息请求它修改 | 修改都在协调者这里排队，它必须完整处理一次状态转移再处理下一次 |
| 数据库约束与条件写 | 数据库把检查条件和修改放在同一次操作里 | 适合跨进程、跨副本的持久状态，由数据库返回受影响的行数供调用者判断 |

以 Node 的协调者为例，同一个同步回调可以检查 attempt 还在运行并立即标记“正在发布”。如果先读状态、`await` 一次查询、回来再根据旧值决定，等待期间取消回调可能已经把状态改成“正在清理”。把检查和状态转移放在同一次同步处理里，或者异步返回后先重新检查，才能让回调逐个执行这件事保护住不变量。

这个协调者能裁决的是**本进程**要不要提交改名。多个进程能改同一个 job 时，要把检查移到它们共同访问的数据库里。`UPDATE ... WHERE` 返回 0 行，说明没有行满足条件，调用者再读持久状态确认原因。条件写的机制见[两个请求怎样只预留一次库存](#22.%20%E4%B8%A4%E4%B8%AA%E8%AF%B7%E6%B1%82%E4%BA%89%E5%A4%BA%E6%9C%80%E5%90%8E%E4%B8%80%E4%BB%B6%E5%BA%93%E5%AD%98%E6%97%B6%EF%BC%8C%E6%80%8E%E6%A0%B7%E4%BF%9D%E8%AF%81%E5%8F%AA%E9%A2%84%E7%95%99%E4%B8%80%E6%AC%A1%EF%BC%9F)。即使旧进程还在运行，数据库也能按 attempt 编号挡住已被接管的执行者，见[领取与栅栏](#43.%20%E6%80%8E%E6%A0%B7%E9%A2%86%E5%8F%96%E4%BB%BB%E5%8A%A1%EF%BC%8C%E5%B9%B6%E9%98%B2%E6%AD%A2%E6%97%A7%20worker%20%E6%94%B9%E5%86%99%E6%8C%81%E4%B9%85%E7%8A%B6%E6%80%81%EF%BC%9F)。

### 等待环何时才构成死锁？

给更新加锁以后，执行者可能一边持锁，一边等待另一个执行者释放资源。发现两个线程都停住时，先画出谁持有什么、各自要拿什么，再判断有没有哪个持有者可以先完成。

**每类资源只有一个实例时，看 wait-for graph (等待图)。** 节点是线程，边 A→B 表示 A 在等 B 持有的资源。下面 A 持有 R1、等 R2，B 持有 R2、等 R1，形成环 A→B→A：

~~~mermaid
flowchart LR
    A[线程 A<br/>持有 R1] -->|等待 R2| B[线程 B<br/>持有 R2]
    B -->|等待 R1| A
~~~

如果等待不会超时、不会被取消，线程也不会在等待中放弃已持有的资源，而且每类资源只有一个互斥实例，那么等待图中出现环就**证明**发生了 deadlock (死锁)。

**资源有多个可互换实例时，看 resource-allocation graph (资源分配图)。** 保留 A 持有 R1 的设定，把 R2 改成两个都能满足 A 的实例 R2a、R2b。A 请求的是资源类型 R2。从 R2 指向线程的边记录每个实例分给了谁。

~~~mermaid
flowchart LR
    A[线程 A] -->|请求任一 R2| R2[(R2：R2a、R2b)]
    R2 -->|R2a 分配给| B[线程 B]
    R2 -->|R2b 分配给| C[线程 C<br/>不等待任何资源]
    B -->|请求| R1[(R1)]
    R1 -->|分配给| A
~~~

请求边和分配边连成环 `A → R2 → B → R1 → A`。再看 R2 到 C 的分配边。C 能独立完成并归还 R2b，A 拿到任一个 R2 实例就能继续，做完释放 R1 后 B 也能继续。因此可以按 `C → A → B` 的顺序解开这个环。

经典资源模型（Coffman 等，1971）列出死锁的四个必要条件：

1. mutual exclusion (互斥)：资源一次只能由一个执行者持有。
2. hold and wait (持有并等待)：执行者持有资源的同时等待别的资源。
3. no preemption (不可抢占)：资源不会被系统强行收回，只能由持有者主动释放。这里说的是资源，不是“操作系统调度器不能抢占线程”。
4. circular wait (循环等待)：存在一个等待环。

破坏其中任意一个条件，就能预防这类死锁；但在多实例资源下，四个条件同时出现仍不保证已经死锁，上面的 R2 例子就是如此。

### 等待 Promise 为什么不是资源环，怎样预防死锁？

看到一个 Promise 一直未完成，先问什么才能让它完成。一个 `fetch` 可以等网络返回，同一事件循环还能运行别的回调。如果 A、B 都要等对方的结果才能交出自己的结果，就要查任务依赖环。若请求各持有一条数据库连接、又要求借第二条，可以像上图那样把现有连接和排队请求都画出来。池已经借满且没有持有者能先归还时，请求只能等其中一个放弃或超时。怎样找到持有者，见[池超时之后，怎样找到占着连接的人？](#%E6%B1%A0%E8%B6%85%E6%97%B6%E4%B9%8B%E5%90%8E%EF%BC%8C%E6%80%8E%E6%A0%B7%E6%89%BE%E5%88%B0%E5%8D%A0%E7%9D%80%E8%BF%9E%E6%8E%A5%E7%9A%84%E4%BA%BA%EF%BC%9F)。

共享状态很小时，可以用一把锁保护所有修改，代价是互不相干的修改也要排队。需要多把锁时，先消除等待环，再优化等待时长。

- 约定同时需要 R1、R2 时都先取 R1。这样 B 即使在等 A 的 R1，也还没持有 R2，A 可以做完并释放，两者就围不成环。
- 缩短临界区可以减少等待时长。把耗时不确定的网络调用移出去时，回来要重新检查准备修改的状态，避免拿等待前的旧值覆盖别人。

### 下一步：单写者循环怎样排队

导出进程选定了唯一的本地协调者。文件关闭回调和取消回调来到同一条事件循环时，它们分别什么时候能运行？[下一章](#16.%20Node.js%20%E7%9A%84%E4%BA%8B%E4%BB%B6%E5%BE%AA%E7%8E%AF%E6%80%8E%E6%A0%B7%E5%AE%89%E6%8E%92%E8%AE%A1%E6%97%B6%E5%99%A8%E3%80%81I/O%20%E5%9B%9E%E8%B0%83%E5%92%8C%E5%BE%AE%E4%BB%BB%E5%8A%A1%EF%BC%9F)先从数据库一页数据就绪时的回调讲起。

> [!info]- 来源
> - `SharedArrayBuffer` 共享内存、`Atomics` 原子操作与 worker 间结构化克隆：[Node.js v26.13.0, Worker threads](https://nodejs.org/download/release/v26.13.0/docs/api/worker_threads.html)，2026-11-12 核对；计数程序 `atomic` 模式于 v26.13.0 与 v26.13.1 输出 200000，`plain` 模式于 Node.js v26.13.1 多次运行，多数小于 200000。
> - 共享字节区须用原子操作或明确交接访问权：[ECMAScript Shared Memory Guidelines](https://tc39.es/ecma262/multipage/memory-model.html#sec-shared-memory-guidelines)，2026-11-12 核对。
> - 死锁的互斥、持有并等待、不可抢占、循环等待四条件，单实例与多实例资源图中环的含义：[Coffman, Elphick, and Shoshani (1971), “System Deadlocks,” pp. 70–73](https://uobdv.github.io/Design-Verification/Supplementary/System_Deadlocks-Four_necessary_and_sufficient_conditions_for_deadlock.pdf)，2026-11-11 核对。
## 16. Node.js 的事件循环怎样安排计时器、I/O 回调和微任务？

导出进程刚发出 `job-demo-731` 的读页请求，主线程就可以继续处理别的回调。假如此时数据返回，计时器也到期了，哪个回调会先运行？判断时先看当前代码何时交还控制权，再看待运行的工作进了哪个队列。本章用 Node.js v26.13.1 重放这些顺序。浏览器的调度和渲染规则见[浏览器事件循环](../../frontend/browser/event-loop-tasks-and-rendering.md)。

### 一条线程怎样同时照看许多 I/O？

主线程提交读取后，可以在底层等数据的这段时间处理其他工作。结果就绪后，主线程运行相应的回调。它一次只执行一个 JavaScript 调用栈，当前回调运行到返回，Node 才能调度计时器或另一条 I/O 回调。处理回调的事件循环由 libuv（Node 使用的跨平台 I/O 库）提供。

### 事件循环分哪几个阶段？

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

### nextTick 和微任务在什么时候运行？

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

### setImmediate 和 0 ms 计时器谁先？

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

![从 page ready 开始，跟踪同一个 I/O 回调登记的工作](../../engineering-foundations/runtime/resources/node-event-loop-io-phases.svg)

读图从 `I/O callback: page ready` 开始。回调在 poll 阶段运行，返回时先到检查点，所以接着输出 `nextTick from I/O`、`Promise from I/O`、`queueMicrotask from I/O`。这一轮还会经过 check，`immediate from I/O` 就能运行。`timer from I/O` 既要过 1 ms 的门槛，也要等计时器检查，所以排在这个 immediate 之后。

再看顶层的那一组。CJS 同步代码交还控制权后，先输出 `nextTick (top level)`，再输出 `Promise reaction (top level)`。顶层登记的 immediate 和 timeout 谁先，取决于进循环前的初次检查时是否已到 1 ms。若此时已到期，timeout 可以先运行，否则可能先到 check。需要依赖两者的固定先后时，只有同一个 I/O 回调里安排的这对具备上述顺序。

### 长同步回调对计时器做了什么？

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

两行依次是 `sync callback finished` 和 `100 ms timer ran`。计时器至少还要多等完同步计算的最后约 20 ms。判断请求有没有超过 deadline (截止时间) 要看实际时间。如果还要停止数据库查询，让迟到的回调去调用驱动支持的取消机制。何时才可以释放资源，见[主线首章的取消规则](#%E5%8F%96%E6%B6%88%E8%83%BD%E8%AF%81%E6%98%8E%E4%BB%80%E4%B9%88%EF%BC%9F)。

### nextTick 与 Promise 微任务谁先？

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

#### 进阶：ESM 入口与 `require(esm)`

把 `queues.cjs` 的调度调用保留下来，只换成 ES module (ESM) 的入口。

~~~javascript
// queues.mjs
import { nextTick } from 'node:process';
Promise.resolve().then(() => console.log('promise'));
queueMicrotask(() => console.log('microtask'));
nextTick(() => console.log('nextTick'));
~~~

直接运行 `node queues.mjs` 输出 `promise → microtask → nextTick`。此时 ESM 入口模块的顶层代码正在微任务处理过程中求值。它和上面的 A 一样，要等微任务队列处理完才轮到 nextTick。下图上半部比较两种**直接运行**的入口，下半部用 A 画出已在微任务中时的入队顺序。

![直接运行 CJS、ESM 的队列对比，以及微任务 A 排入的工作](../../engineering-foundations/runtime/resources/node-event-loop-queue-contexts.svg)

旧 CJS 入口可以用动态 `import()` 加载 ESM，但调用者要等 Promise 才能取得导出。若现有调用链必须当场拿到导出，而整个模块依赖图也能同步求值，可以用 `require(esm)`，保留同步调用形式。依赖图中有顶层 `await` 时，继续用动态导入。在 CJS 主模块里同步加载同一个文件：

~~~javascript
// require-esm-context.cjs，与 queues.mjs 放在同一目录
require('./queues.mjs');
console.log('CJS require returned');
~~~

输出 `CJS require returned → nextTick → promise → microtask`。同一个 `queues.mjs` 这次在 CJS 的同步调用栈里求值，外层栈退出后才到 Node 的检查点。判断依据是它从哪里进入执行。

### 还该用 process.nextTick 吗？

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

### 下一步：哪些工作不在这条线程上

现在能沿着一次读页找到 JavaScript 回调的运行位置。即使文件写入和 gzip 的完成回调都回到同一条线程，它们等待与计算时占用的资源仍可能不同。[下一章](#17.%20Node.js%20%E7%9A%84%E5%B7%A5%E4%BD%9C%E5%AE%9E%E9%99%85%E5%9C%A8%E5%93%AA%E4%B8%AA%E7%BA%BF%E7%A8%8B%E6%88%96%E8%BF%9B%E7%A8%8B%E4%B8%8A%E6%89%A7%E8%A1%8C%EF%BC%9F)会跟着这份报表，把回调归属和底层执行位置对上。

> [!info]- 来源
> - 阶段职责、poll 对 I/O 与计时器的调度、CLI 主模块与 I/O 回调中 timer/immediate 的顺序、nextTick 检查点：[Node.js Learn, The Node.js Event Loop](https://nodejs.org/learn/asynchronous-work/event-loop-timers-and-nexttick)，2026-11-12 核对。
> - libuv 1.45.0 改变计时器检查位置：[libuv PR #3927, change execution order of timers](https://github.com/libuv/libuv/pull/3927)；引入的 Node 版本见 [Node.js v20.3.0 release notes](https://nodejs.org/en/blog/release/v20.3.0)。
> - libuv 循环阶段，网络 I/O 回调在循环线程上运行：[libuv Design overview, The I/O loop](https://docs.libuv.org/en/v1.x/design.html#the-i-o-loop)，2026-11-12 核对。
> - `setTimeout` 小于 1 的 delay 按 1 处理，计时器不保证准点：[Node.js v26.13.0, Timers, `setTimeout()`](https://nodejs.org/download/release/v26.13.0/docs/api/timers.html#settimeoutcallback-delay-args)，2026-11-12 核对。
> - `process.nextTick()` 的 Legacy 状态、额外参数与递归饿死 I/O；CJS 与 ESM 的队列顺序：[Node.js v26.13.0, Process, `process.nextTick()`](https://nodejs.org/download/release/v26.13.0/docs/api/process.html#processnexttickcallback-args)、[When to use queueMicrotask vs process.nextTick](https://nodejs.org/download/release/v26.13.0/docs/api/process.html#when-to-use-queuemicrotask-vs-processnexttick)，2026-11-12 核对。
> - 同步 `require()` 加载 ESM 的条件（无顶层 `await`）：[Node.js v26.13.0, Modules, Loading ECMAScript modules using require()](https://nodejs.org/download/release/v26.13.0/docs/api/modules.html#loading-ecmascript-modules-using-require)，2026-11-12 核对。
> - `EventEmitter.emit()` 同步调用已注册的监听器：[Node.js v26.13.1, Events, Asynchronous vs. synchronous](https://nodejs.org/download/release/v26.13.1/docs/api/events.html#asynchronous-vs-synchronous)，2026-12-03 核对。
> - 本章代码于 Node.js v26.13.1 重放，核对 CJS、ESM、同步 `require()`、I/O 回调和长同步回调的局部顺序。
## 17. Node.js 的工作实际在哪个线程或进程上执行？

[上一章](#16.%20Node.js%20%E7%9A%84%E4%BA%8B%E4%BB%B6%E5%BE%AA%E7%8E%AF%E6%80%8E%E6%A0%B7%E5%AE%89%E6%8E%92%E8%AE%A1%E6%97%B6%E5%99%A8%E3%80%81I/O%20%E5%9B%9E%E8%B0%83%E5%92%8C%E5%BE%AE%E4%BB%BB%E5%8A%A1%EF%BC%9F)追到读页完成后的 JavaScript 回调。`job-demo-731` 的下一步要压缩、写文件，这些工作会占用哪条线程？先看默认方案里的 Node.js 异步 gzip 和文件 API，再看自建的同步压缩器放进工作线程后，由谁保管压缩状态、什么时候能接下一页。

### await 之后的代码在哪里继续？

主线程和 `node:worker_threads` 创建的每条工作线程都各自拥有一个 JavaScript isolate (隔离环境)，运行自己的 JavaScript 代码和事件循环。报表协调者在主线程上调用 `await cursor.next()`，读到这一页后就在主线程恢复。如果驱动的 Promise 失败，也在那里抛出异常，应用可以按驱动契约决定是否重试和怎样释放连接。这是[首章的异步调用规则](#%E9%98%BB%E5%A1%9E%E3%80%81%E9%9D%9E%E9%98%BB%E5%A1%9E%E5%92%8C%E5%BC%82%E6%AD%A5%20I/O%20%E5%90%84%E6%8C%87%E4%BB%80%E4%B9%88%EF%BC%9F)在 Node 的具体路径。要知道等待期间谁在工作，还得看调用的 API。

### 各类 API 实际在哪里执行？

同样是异步调用，网络等字节和 gzip 算压缩结果用的资源不同。以下是 Node.js v26.13.0 的常见路径。把“等待或计算”和“JavaScript 下一步继续”分开看，就能判断两个 API 会不会争用同一份资源。

| 工作或 API | 等待或计算发生在哪里 | 回调在哪里继续 | 占用什么、要注意什么 |
| --- | --- | --- | --- |
| 网络 socket (套接字)、本例的异步数据库驱动 | 操作系统的 socket 机制，按平台报告就绪或完成 | 发起操作的事件循环 | 多连接共用事件循环处理通知，每个在途请求仍占连接和缓冲区 |
| `node:fs` 回调式与 Promise 式 API（`fs.FSWatcher` 除外）、`dns.lookup()`、`crypto.pbkdf2()` / `scrypt()` / 回调式 `randomBytes()` 等、异步 `node:zlib` | libuv thread pool (线程池) | 提交任务的事件循环 | 从开始执行到结束占着一个池线程，包含阻塞在系统调用里的时间。池满后新任务排队 |
| 普通同步 JavaScript | 当前 isolate 的线程 | 当前调用栈继续运行 | 长计算直接推迟同一线程的其他回调和计时器 |
| `node:worker_threads` | 应用创建的工作线程，运行 JavaScript，可与主线程并行 | 结果作为消息，在接收方的事件循环里处理 | 每个 worker 有自己的 isolate 和堆。线程数、排队任务和输入字节都要有上限 |
| `child_process.fork()` | 新的 Node.js 进程 | 父进程收到进程间消息 | 启动、独立内存和序列化成本 |
| `node:cluster` | 多个 Node.js 进程共同对外提供服务 | 各进程的事件循环 | 每个进程有自己的堆、缓存和连接池，共用入口按连接分配 |

Node.js v26.13.0 自带 libuv 1.52.1，其线程池由同一进程内的所有事件循环共享，接收特定 Node API 和原生扩展提交的工作。假如一批慢 `dns.lookup()` 占满这个池，gzip 或写文件也得排队，哪怕主线程空闲。`lookup()` 适合需要沿用系统名字解析规则的场合，例如需要读取 `/etc/hosts`。只需查询 DNS 记录时，可以选用发出异步 DNS 网络请求的 `dns.resolve()`，省下这部分池容量。

沿默认方案走一页。操作系统报告 socket 就绪，主线程运行驱动代码，把收到的字节解析成报表行。应用在主线程把行格式化成 CSV，交给内置 gzip，压缩和随后写临时文件的工作由 libuv 池承担，完成回调回到主线程。

### 该把计算放在哪种执行资源上？

按[首章的 CPU 选择条件](#CPU%20%E5%B7%A5%E4%BD%9C%E8%AF%A5%E6%94%BE%E5%9C%A8%E5%93%AA%E9%87%8C%EF%BC%9F)核对响应预算。对照方案的同步压缩器在主线程直接跑会让其他回调等太久，又没有内置异步 gzip 那样的执行入口。将它放进 `worker_threads` 后，应用能在另一条 JavaScript 线程上运行自己的压缩代码。下面说的 worker 就是这条工作线程。

偶尔运行一次计算时，按需新建 worker 容易管理。多个导出同时到达时，逐个新建会反复付线程和 isolate 的启动成本，也无法靠这套做法限制执行槽数。固定大小的 worker pool (工作线程池) 让线程轮流接任务。应用负责清理每次压缩的状态，给等待队列设上限，满了就拒绝或让上游减速。适合的[队列实现](#5.%20%E5%BE%85%E5%A4%84%E7%90%86%E7%9A%84%E5%B7%A5%E4%BD%9C%E8%AF%A5%E7%94%A8%E9%98%9F%E5%88%97%E8%BF%98%E6%98%AF%E6%A0%88%EF%BC%8C%E5%90%84%E6%80%8E%E6%A0%B7%E5%AE%9E%E7%8E%B0%EF%BC%9F)也可以避免取走队首时搬动整个队列。

### 主线程和 worker 之间怎样传数据？

工作线程可以访问同一进程的资源，普通 JavaScript 对象则各在自己的堆里。协调者读到一页报表行，工作线程需要从这些行得到压缩输入，所以先决定过边界后还有谁要读写这份数据。

- `postMessage()` 默认用 structured clone (结构化克隆) 复制普通可克隆值，发送方和接收方各拿一份。发送 `Buffer` 时，接收方拿到 `Uint8Array`，需要 Buffer API 时在接收侧再转换。
- 数据是大块字节、发送方也用完了，可以把独立分配的 `ArrayBuffer` 放进 transfer list (转移列表)。接收方取得这块内存，发送方的原视图随即失效。Node 从内部池里切出来的小 `Buffer` 往往用的是不可转移的内存，克隆时还可能复制整个池。要移交所有权时，选用如 `new ArrayBuffer(n)` 这样单独分配的内存。
- 两边要反复看同一块字节时，可以用 `SharedArrayBuffer` 显式共享，再用 `Atomics` 同步或约定访问权交接，沿用[共享状态一章的规则](#%E5%85%B1%E4%BA%AB%E4%B8%8D%E5%8F%98%E9%87%8F%E8%A6%81%E9%80%89%E5%93%AA%E7%A7%8D%E6%89%80%E6%9C%89%E6%9D%83%E8%A7%84%E5%88%99%EF%BC%9F)。

![顺着主线程和工作线程之间的箭头，看复制、转移和共享后哪边还能访问原数据](../../engineering-foundations/runtime/resources/node-js-fundamentals-thread-ownership.svg)

`job-demo-731` 的对照方案选择复制一页报表行。每页最多 100 行只限制了条数。安排内存预算时还要限制每页实际字节数，以及压缩产出和等待写入的块所占的空间。

### 有状态的压缩怎样逐页交给 worker？

如果主线程读到一页就立即发出下一页，慢压缩或慢写入都会让未处理的数据越积越多。对照方案只让一页输入在途，并把同一个 job 固定到一个 worker，保住前后页共享的压缩状态。协调者要确认这一页**已经没有新块要返回**，已有的块也**都写完了**，才能推进。

1. **占槽。** 从有界队列取出 job，分给一个空闲的 worker 槽。该槽从这里起归这次作业，即使工作线程此刻在等下一页或等写盘，也保留压缩状态。
2. **处理一页。** 协调者读到一页后发给 worker，由它按顺序格式化并压缩。worker 通过同一条消息通道先发零个或多个压缩块，再发 `batchDone`，告诉协调者本页已无后续块。
3. **确认后再读。** 协调者按序写收到的块。收到 `batchDone` 且本页的文件写入都完成后，才请求下一页。若本页没有产出，收到 `batchDone` 就能继续。这个协议等的是写入完成，默认方案的[流式背压](#write%28%29%20%E8%BF%94%E5%9B%9E%20false%20%E6%84%8F%E5%91%B3%E7%9D%80%E4%BB%80%E4%B9%88%EF%BC%9F)则按队列是否有余量决定还能不能提交。
4. **读尽后分别收尾。** 游标报告读尽（图中标为 EOF）后，请同一个 worker flush (冲刷) 压缩器，产出剩余字节。它发完尾块、清除压缩状态后发 `streamFinished`，协调者可以归还工作线程槽。文件一侧仍要确认收到的尾块全部写完，然后关闭临时文件。

下图沿一页的正常路径画出一次可能的交错。看第 4 步如何把到达的字节变成报表行，再并排看第 6 步的处理确认和第 9 步的写入完成。主线程在等待任一侧时仍可以处理别的回调。关闭后的文件由[流一章的发布裁决](#%E4%B8%AD%E9%80%94%E5%A4%B1%E8%B4%A5%E7%95%99%E4%B8%8B%E4%BB%80%E4%B9%88%EF%BC%9A%E9%83%A8%E5%88%86%E8%BE%93%E5%87%BA%E4%B8%8E%E5%8F%91%E5%B8%83%E8%A3%81%E5%86%B3)接手。

![对照方案中，协调者等本页处理和写入都结束才开始下一页](../../engineering-foundations/runtime/resources/node-js-fundamentals-acct17-runtime-sequence.svg)

### worker 为什么收不到取消消息？

协调者想停止压缩时，可以向 worker 发一条 `stop`。问题是工作线程也有自己的事件循环。若它在一个同步回调里连做许多片段，消息会一直排着。它即使每做完一片都检查由消息回调设置的变量，也只能读到旧值。

让取消生效有两种办法：

- 在片段之间把控制权交还事件循环，例如 `await setImmediate()`（来自 `node:timers/promises`），让消息回调有机会运行。
- 协调者对一块 `SharedArrayBuffer` 执行 `Atomics.store()` 设置停止标志，worker 在片段之间用 `Atomics.load()` 检查。这种方式不需要让出事件循环。

> [!example]- 可运行的对照：三种 worker 停止方式
> 用约 20 ms 的忙循环代替一次压缩，最多做 20 段。主线程收到“已开始”通知后启动 50 ms 计时器，到点发出 `stop` 并设置共享标志。三种模式比较的是在同步循环做完前有没有机会观察到它。
>
> ~~~javascript
> // 保存为 worker-stop.cjs，分别运行下面三条命令。
> // node worker-stop.cjs none
> // node worker-stop.cjs yield
> // node worker-stop.cjs atomics
> const { Worker, isMainThread, parentPort, workerData } = require('node:worker_threads');
> const { setImmediate: yieldToLoop } = require('node:timers/promises');
>
> function compressSegment() {
>   const end = Date.now() + 20;
>   while (Date.now() < end) {}
> }
>
> if (isMainThread) {
>   const stop = new Int32Array(new SharedArrayBuffer(Int32Array.BYTES_PER_ELEMENT));
>   const worker = new Worker(__filename, { workerData: { mode: process.argv[2], stop } });
>   let timer;
>   worker.on('message', message => {
>     if (message === 'started') {
>       timer = setTimeout(() => {
>         worker.postMessage('stop');
>         Atomics.store(stop, 0, 1);
>       }, 50);
>       return;
>     }
>     clearTimeout(timer);
>     console.log(message);
>   });
> } else {
>   const { mode, stop } = workerData;
>   let stopRequested = false;
>   parentPort.on('message', message => { if (message === 'stop') stopRequested = true; });
>   async function runSegments() {
>     for (let segment = 1; segment <= 20; segment++) {
>       compressSegment();
>       if (mode === 'atomics' && Atomics.load(stop, 0) === 1) {
>         return `stopped after segment ${segment} (Atomics)`;
>       }
>       if (mode === 'yield') await yieldToLoop();
>       if (stopRequested) return `stopped after segment ${segment} (message)`;
>     }
>     return 'finished all 20 segments';
>   }
>   parentPort.postMessage('started');
>   runSegments().then(outcome => {
>     parentPort.postMessage(outcome);
>     parentPort.close();
>   });
> }
> ~~~
>
> 在 Node.js v26.13.1 上，`none` 跑完全部 20 段。另两种模式在片段边界停下，具体段数取决于主线程计时器和工作线程的调度。

回到报表协议，worker 在片段结束后才检查停止，并在清除压缩状态后发出停止确认。协调者凭确认归还仍占用的工作线程槽，文件一侧另等已提交的写入收尾。

如果 worker 抛出未捕获的 JavaScript 异常，协调者用 `Worker` 的 `error` 识别失败，等 `exit` 确认线程已结束后再补空出的工作线程槽，并让文件走失败清理。退出时尚未收到本次处理的必要确认，也按失败处理。原生压缩库若拖垮整个进程，同进程的工作线程都在故障范围内。

### 子进程给了哪些隔离？

希望原生库崩溃后父进程仍能处理别的工作时，可以把压缩放进子进程。`child_process.fork()` 启动一个全新的 Node.js 实例，并建立 inter-process communication (进程间通信，IPC) 通道。`send()` 消息默认用 JSON 序列化，较大的数据批次要付出编码和复制成本。也可以显式传递受支持的 socket 等 handle (句柄)。

子进程有独立的地址空间。访问权限要按[首章的进程边界](#%E8%BF%9B%E7%A8%8B%E5%92%8C%E7%BA%BF%E7%A8%8B%E5%90%84%E5%88%92%E5%87%BA%E4%BB%80%E4%B9%88%E8%BE%B9%E7%95%8C%EF%BC%9F)单独配置，磁盘、网络、CPU 配额和数据库连接也仍需核算。

> [!example]- 可运行的最小示例：父子进程交换一条计算请求
> 用很小的斐波那契数计算代替压缩，方便只看请求参数和计算结果怎样过进程边界。父进程拿到结果后断开 IPC。
>
> ~~~javascript
> // 保存为 report-child.cjs；node report-child.cjs
> const { fork } = require('node:child_process');
>
> function fib(n) {
>   let a = 0;
>   let b = 1;
>   for (let i = 0; i < n; i++) [a, b] = [b, a + b];
>   return a;
> }
>
> if (process.argv[2] === 'worker') {
>   process.on('message', ({ n }) => process.send({ result: fib(n) }));
> } else {
>   const child = fork(__filename, ['worker']);
>   child.once('error', error => { console.error(error); process.exitCode = 1; });
>   child.once('message', ({ result }) => { console.log(result); child.disconnect(); });
>   child.send({ n: 10 });
> }
> ~~~
>
> 父进程发送 `{ n: 10 }`，子进程回传 `{ result: 55 }`，父进程打印 `55`。

### cluster 怎样分配连接，容量怎样按进程相乘？

把一项压缩交给子进程，和让多个进程共同处理 API 连接，是两个问题。一个 Node 进程已经能照看许多等待中的连接。如果大量 JavaScript 解析和响应组装占满了主线程，可以让多个进程分别运行完整的请求处理路径。cluster 保留同一个监听入口，将连接分给子进程。部署平台已经能按副本分流时，也可以由外部路由把连接送给不同容器的 Node 进程。

除 Windows 外，cluster 默认采用 round-robin (轮询)：primary (主进程) 在监听端口上接收新的 TCP 连接，再依次交给一个 worker；Windows 默认由各 worker 自行接受连接。分配单位是连接，不是 HTTP 请求：同一条持久连接上的多个请求都落到同一个进程。登录会话和缓存不会在 worker 之间共享，需要共享时用进程外存储或明确的通信协议。

图的上半部传递的是一次计算的请求和结果，下半部传递的是到达监听端口的新 TCP 连接。下半部的 RR 指轮询。选中一个进程后，该连接上的后续请求也由同一进程处理。

![子进程间的计算消息，与 cluster 分配新连接的对照](../../engineering-foundations/runtime/resources/node-js-fundamentals-process-cluster.svg)

~~~javascript
// 保存为 cluster-report.cjs；node cluster-report.cjs
const cluster = require('node:cluster');
const http = require('node:http');
const { availableParallelism } = require('node:os');

const configuredLimit = 2;    // 教学配置
const workerCount = Math.min(availableParallelism(), configuredLimit);

if (cluster.isPrimary) {
  for (let i = 0; i < workerCount; i++) cluster.fork();
  cluster.on('exit', (worker, code, signal) => {
    console.error('worker exited', worker.id, code, signal);
  });
} else {
  http.createServer((request, response) => {
    response.end(`report API served by process ${process.pid}`);
  }).listen(8000);
}
~~~

示例中 worker 退出时只记日志：Node 不会自动补起退出的进程，也不替你决定重启退避策略。Node 文档建议用 `os.availableParallelism()` 而不是 `os.cpus().length` 估算可用并行度；实际进程数还要按容器 CPU 配额、请求时延和每个进程的连接池等总资源决定。每个进程有独立的 JavaScript 堆、缓存和池，进程越多内存需求通常越高，不过操作系统可能让进程共享只读内存页，所以不一定严格成倍增长。

假设 `availableParallelism()` 至少为 2，示例会启动 2 个 cluster worker 进程。如果还给每进程配置 2 个 CPU 工作线程槽和最多 5 个数据库连接，则服务上限为 2 × 2 = 4 个计算槽，2 × 5 = 10 个数据库连接。实际能同时运行多少计算，要看共享的 CPU 配额。数据库连接也要按[整套部署的连接预算](#%E6%95%B4%E5%A5%97%E9%83%A8%E7%BD%B2%E6%9C%80%E5%A4%9A%E4%BC%9A%E5%BC%80%E5%A4%9A%E5%B0%91%E6%95%B0%E6%8D%AE%E5%BA%93%E8%BF%9E%E6%8E%A5%EF%BC%9F)核对。进程管理器发出的停止信号见[平台怎样启动、探测和停止服务](#58.%20%E6%9C%8D%E5%8A%A1%E8%AF%A5%E8%B7%91%E5%9C%A8%E5%93%AA%E7%A7%8D%E8%BF%90%E8%A1%8C%E6%97%B6%E4%B8%8A%EF%BC%8C%E5%B9%B3%E5%8F%B0%E6%80%8E%E6%A0%B7%E5%90%AF%E5%8A%A8%E3%80%81%E6%8E%A2%E6%B5%8B%E5%92%8C%E5%81%9C%E6%AD%A2%E5%AE%83%EF%BC%9F)。

### 下一步：同样的问题在 Python 里

在 Node 的导出进程里，一个 API 返回得快，仍要追踪真正占用的线程和连接，直到收到对应的收尾确认。[下一章](#18.%20%E5%BC%82%E6%AD%A5%20FastAPI%20%E6%8E%A5%E5%8F%A3%E4%B8%BA%E4%BB%80%E4%B9%88%E4%BB%8D%E4%BC%9A%E9%98%BB%E5%A1%9E%EF%BC%8C%E5%8F%96%E6%B6%88%E5%92%8C%E8%B5%84%E6%BA%90%E5%8F%88%E6%80%8E%E6%A0%B7%E6%94%B6%E5%B0%BE%EF%BC%9F)用同一服务的 Python API 对照。路由在当前请求里读数据时，什么时候能让别的请求运行？取消后又该由谁释放会话？

> [!info]- 来源
> - `worker_threads` 的 CPU 用途、`postMessage` 的结构化克隆、转移列表与 `SharedArrayBuffer`：[Node.js v26.13.0, Worker threads](https://nodejs.org/download/release/v26.13.0/docs/api/worker_threads.html)、[`worker.postMessage()`](https://nodejs.org/download/release/v26.13.0/docs/api/worker_threads.html#workerpostmessagevalue-transferlist)，2026-11-12 核对。
> - 转移后发送方视图失效、池化 Buffer 不能直接转移、Buffer 接收为 Uint8Array：[Node.js v26.13.0, Worker threads, Considerations when transferring TypedArrays and Buffers](https://nodejs.org/download/release/v26.13.0/docs/api/worker_threads.html#considerations-when-transferring-typedarrays-and-buffers)，2026-11-12 核对。
> - 多线程共享字节区的同步：[ECMAScript Shared Memory Guidelines](https://tc39.es/ecma262/multipage/memory-model.html#sec-shared-memory-guidelines)，2026-11-12 核对。
> - 异步文件 API、`dns.lookup()` 与 `dns.resolve()` 的不同实现、`crypto.pbkdf2()` / `scrypt()` 等与异步 zlib 使用 libuv 线程池：[Node.js v26.13.0, File system](https://nodejs.org/download/release/v26.13.0/docs/api/fs.html#threadpool-usage)、[DNS, Implementation considerations](https://nodejs.org/download/release/v26.13.0/docs/api/dns.html#implementation-considerations)、[Crypto](https://nodejs.org/download/release/v26.13.0/docs/api/crypto.html)、[Zlib](https://nodejs.org/download/release/v26.13.0/docs/api/zlib.html#threadpool-usage-and-performance-considerations)，2026-11-12 核对。
> - libuv 线程池由进程内所有事件循环共享，完成回调回到事件循环：[libuv 1.x, Thread pool work scheduling](https://docs.libuv.org/en/v1.x/threadpool.html)；Node.js v26.13.0 自带 libuv 1.52.1：[`deps/uv/include/uv/version.h`](https://github.com/nodejs/node/blob/v26.13.0/deps/uv/include/uv/version.h)、[Node.js 发布索引](https://nodejs.org/dist/index.json)，2026-11-16 核对。
> - `Writable.write()` 的 `true` / `false` 与 `drain`：[Node.js v26.13.0, Stream, `writable.write()`](https://nodejs.org/download/release/v26.13.0/docs/api/stream.html#writablewritechunk-encoding-callback)，2026-11-12 核对。
> - 让出事件循环的 Promise 版 `setImmediate()`：[Node.js v26.13.0, Timers](https://nodejs.org/download/release/v26.13.0/docs/api/timers.html#timerspromisessetimmediatevalue-options)，2026-11-12 核对。停止脚本用到的消息端口关闭、未捕获异常与退出事件：[Node.js v26.13.1, Worker threads](https://nodejs.org/download/release/v26.13.1/docs/api/worker_threads.html#class-worker)，2026-12-03 核对，脚本在该版本重放。
> - `child_process.fork()` 启动新 Node 实例、IPC 序列化与默认 JSON：[Node.js v26.13.0, Child processes, `fork()`](https://nodejs.org/download/release/v26.13.0/docs/api/child_process.html#child_processforkmodulepath-args-options)，示例于该版本重放输出 `55`。
> - cluster 共享端口、连接调度方式与进程内状态不共享：[Node.js v26.13.0, Cluster, How it works](https://nodejs.org/download/release/v26.13.0/docs/api/cluster.html#how-it-works)，2026-11-12 核对。
> - `availableParallelism()` 与 `os.cpus().length` 的区别：[Node.js v26.13.0, OS](https://nodejs.org/download/release/v26.13.0/docs/api/os.html#osavailableparallelism)，2026-11-12 核对。
## 18. 异步 FastAPI 接口为什么仍会阻塞，取消和资源又怎样收尾？

同一报表服务还有一个 Python API，为 `acct-17` 在**当前请求内**读三页数据并返回 JSON，后半章再看流式响应。前几章的 `job-demo-731` 由独立的导出进程处理，产物供稍后下载。

先看正在读报表时，另一条 `/health` 请求能不能运行。旧的同步读取函数调用后会等数据库返回，放在 `async def` 路由里也会占住事件循环。下面分别用每页 40 ms 的异步等待和每页 60 ms 的同步阻塞代替读库，比较调用位置和何时让出。示例使用 CPython 3.11.13、FastAPI 0.128.0、Starlette 0.47.2 和 AnyIO 4.12.1。

### 协程什么时候让出事件循环？

调用 `async def` 函数先得到一个 coroutine (协程) 对象，记录待执行的函数。处理请求的 Task (任务) 由 event loop (事件循环) 调度，在这条线程上推进协程。以 asyncio 的异步读取为例，遇到未完成的 Future (异步结果对象) 时，Task 暂停，循环就可以处理已经就绪的 `/health`，随后等读页完成再恢复 Task。若等待的结果已经就绪，`await` 可以直接继续。

对照图的两条路径，先看第 1 页在等什么。异步版本的任务把事件循环让出来，`/health` 有机会在第 1 页到达前返回。同步版本在同一条线程内用 `time.sleep()` 模拟阻塞驱动，三次调用之间也没有让出点。若 `/health` 在这期间就绪，它得等三页都返回。长时间的同步计算也会这样占住事件循环。

![同一个事件循环上，读页在等待时能否推进健康检查](../../engineering-foundations/runtime/resources/python-async-await-scheduling.svg)

### FastAPI 里各种写法在哪里执行？

| 写法 | 执行位置 | 要注意什么 |
| --- | --- | --- |
| 在 `async def` 里 `await` 原生异步数据库或 HTTP API | 调用和恢复都在事件循环线程，等待未完成 I/O 时 Task 可挂起 | 这是报表分页的主路径 |
| 在 `async def` 里直接调用同步辅助函数 | 事件循环线程 | FastAPI 不会拦截你自己调用的普通函数，整个循环被占住 |
| 把由框架调用的路由或依赖声明为 `def` | FastAPI/Starlette 通过 AnyIO 的工作线程执行 | 线程容量有限，超出的调用排队等待 |
| 在异步路由里用 `asyncio.to_thread()` 运行短时阻塞 I/O | asyncio 默认 executor (执行器) 的线程 | 容量与 AnyIO 的限额分开配置 |
| 把纯 Python 的 CPU 密集工作交给有界进程池或独立 worker 进程 | 其他进程 | 能多核并行；要承担进程调度、序列化和内存成本 |

示例中，`/reports/acct-17` 的三页顺序读取共有 3 × 40 = 120 ms 的合成等待，分三次让出。`/blocking/acct-17` 直接调用同步函数，约 3 × 60 = 180 ms 连续占住事件循环。保留同一个同步函数时，`/offloaded/acct-17` 会把它交给 asyncio 默认 executor，`/sync-route/acct-17` 则由框架交给 AnyIO。判断同步函数走哪边，先看是谁调用。比如 `/reports/acct-17` 中的 `load_settings` 交给 `Depends`，所以由框架在线程里调用。

> [!example]- 可运行示例：四种写法
> 在同一个服务器进程里发起两条请求，先请求报表，再在它读取期间请求 `/health`，就能比较何时有机会处理健康检查。
>
> ~~~python
> import asyncio
> import time
>
> from fastapi import Depends, FastAPI
>
> app = FastAPI()
>
> async def fetch_page(account: str, page: int) -> dict[str, object]:
>     await asyncio.sleep(0.04)  # 合成的异步 I/O 等待
>     return {"account": account, "page": page}
>
> def fetch_page_sync(account: str, page: int) -> dict[str, object]:
>     time.sleep(0.06)  # 合成的同步阻塞
>     return {"account": account, "page": page}
>
> async def read_pages_async(account: str) -> list[dict[str, object]]:
>     rows = []
>     for page in range(1, 4):
>         rows.append(await fetch_page(account, page))
>     return rows
>
> def read_pages_sync(account: str) -> list[dict[str, object]]:
>     return [fetch_page_sync(account, page) for page in range(1, 4)]
>
> def load_settings() -> dict[str, str]:
>     return {"region": "demo"}
>
> @app.get("/reports/{account}")
> async def report(account: str, settings: dict[str, str] = Depends(load_settings)):
>     return {"region": settings["region"], "rows": await read_pages_async(account)}
>
> @app.get("/blocking/{account}")
> async def blocking_report(account: str):
>     return {"rows": read_pages_sync(account)}
>
> @app.get("/offloaded/{account}")
> async def offloaded_report(account: str):
>     return {"rows": await asyncio.to_thread(read_pages_sync, account)}
>
> @app.get("/sync-route/{account}")
> def sync_route(account: str):
>     return {"rows": read_pages_sync(account)}
>
> @app.get("/health")
> async def health():
>     return {"status": "ok"}
> ~~~

### 交给线程的同步代码，容量有多大？

把阻塞移出事件循环后，等待仍要占工作线程和下游连接。Starlette 的同步路由、同步依赖和部分内部操作共用 AnyIO 的 capacity limiter (容量限制器)。在示例版本的默认配置中，一次调用先借一个 token (令牌)，完成时归还，40 个令牌都借出时，下一次调用要等。调高它意味着允许更多同步调用同时使用线程和下游资源。

若同时使用 `asyncio.to_thread()`，还要另算默认 executor 的线程容量。线程数只回答有几个调用能执行，等待它们的请求仍要由入口约束。怎样分配执行与排队预算，见[异步管线的准入与背压](#47.%20%E4%B8%80%E6%9D%A1%E5%BC%82%E6%AD%A5%E7%AE%A1%E7%BA%BF%E8%83%BD%E6%8E%A5%E5%A4%9A%E5%B0%91%E5%B7%A5%E4%BD%9C%EF%BC%8C%E8%B6%85%E5%87%BA%E6%97%B6%E5%9C%A8%E5%93%AA%E9%87%8C%E6%8B%92%E7%BB%9D%EF%BC%9F)。

### 线程能让 CPU 工作并行吗？

同步读页在线程里大部分时间在等 I/O。若改成计算报表，线程能让调用不直接占住事件循环，但默认 CPython 的 Global Interpreter Lock (全局解释器锁，GIL) 使同一进程中的普通线程通常只能轮流执行 Python 字节码。需要让纯 Python 计算用上多个核心时，可以划分任务送进有界进程池，同时把数据序列化和传输计入预算。

> [!info] 版本说明：free-threaded 构建
> CPython 3.13 起提供可选的 free-threaded (自由线程) 构建，3.14 起进入正式支持阶段（PEP 779）。它允许同一进程中的线程同时执行 Python 代码。某些扩展可能重新启用 GIL，使用前要核对依赖、共享可变状态，并用目标负载验证。本章用的是默认构建的 CPython 3.11。

### 怎样显式并发，会话怎样隔离？

健康检查可以和读页交替运行，报表请求自身仍按页等待。若下一页必须拿到上一页的游标，就保留这个顺序。若报表可以拆成互不依赖的范围，且连接预算留有余量，才值得同时发出多个查询。

把独立查询交给 `create_task()` 或 `asyncio.gather()`，事件循环才有多项查询可推进。若其中任一范围失败就无法组装报表，需要安排其他查询也收尾。默认 `gather()` 会立即传播第一处异常，其他查询此时仍可能在使用连接。Python 3.11 的 TaskGroup (任务组) 在子任务抛出非取消异常时会请求取消其余任务，并等组内任务全部退出。若各范围的成败可以分别交付，则可用 `gather(return_exceptions=True)` 等各项结算后分别处理。

在 SQLAlchemy 2.0 中，`AsyncSession` 维护一次事务的可变状态，所以上面的并发查询各用自己的会话。谁打开会话、谁结束使用，可以在各个 Task 的作用域内决定。一个完整的请求或后台 attempt 则各自借用自己的会话。连接占用如何计入容量，见[ORM 会话和连接池](#28.%20ORM%20%E4%BC%9A%E8%AF%9D%E6%80%8E%E6%A0%B7%E5%80%9F%E7%94%A8%E8%BF%9E%E6%8E%A5%EF%BC%8C%E8%BF%9E%E6%8E%A5%E6%B1%A0%E4%B8%BA%E4%BB%80%E4%B9%88%E4%BC%9A%E8%80%97%E5%B0%BD%EF%BC%9F)。

### 吞掉 CancelledError 会怎样？

超时或停机可以调用 `Task.cancel()`。事件循环在协程接下来有机会运行时向它抛入 `CancelledError`。Task 可以在 `finally` 里清理自己已用完的资源，再让异常传播。文件或连接若还有在线程里继续使用的人，那一侧有自己的收尾条件。

`asyncio.timeout()` 要等它发起的取消以 `CancelledError` 传出作用域，才会向外报告 `TimeoutError`。如果协程捕获后正常返回，等待方看到的就是一个正常结果。在 TaskGroup 中，吞掉取消并返回的子任务也会按正常完成处理。

~~~python
import asyncio

async def swallow():
    try:
        await asyncio.sleep(1)
    except asyncio.CancelledError:
        return "cleanup done, cancellation swallowed"

async def propagate():
    try:
        await asyncio.sleep(1)
    finally:
        print("cleanup done")

async def main():
    async with asyncio.timeout(0.01):
        print(await swallow())
    print("timeout scope exited normally")

    try:
        async with asyncio.timeout(0.01):
            await propagate()
    except TimeoutError:
        print("TimeoutError")

asyncio.run(main())
~~~

CPython 3.11.13 输出 `cleanup done, cancellation swallowed`、`timeout scope exited normally`、`cleanup done`、`TimeoutError`：吞掉取消的版本让超时“消失”了；在 `finally` 里清理后让取消传播的版本，超时照常报告。

### asyncio.timeout 为什么打不断同步阻塞？

`asyncio.timeout(0.01)` 把取消回调的触发时间设在约 10 ms 后。如果作用域内直接调用 `time.sleep(0.05)`，这一条线程先被占住约 50 ms。回调到期后仍要等事件循环恢复调度。

重放时，在前一个脚本中加上 `import time`，把第二个超时块里的 `await propagate()` 换成 `time.sleep(0.05)`。阻塞结束后，直接退出 `async with` 块，或在块内执行图中的 `await` 再退出。下图对照 CPython 3.11.13 默认事件循环中 Task 与超时回调的执行顺序。

~~~mermaid
---
config:
  theme: neutral
  sequence:
    width: 132
    actorMargin: 58
    actorFontSize: 16
    messageFontSize: 16
    noteFontSize: 16
    mirrorActors: false
---
sequenceDiagram
    accTitle: 同步阻塞结束后的超时回调顺序
    accDescr: 在 CPython 3.11.13 默认事件循环中，同步阻塞结束后直接退出或执行 sleep(0)，都能先离开超时块。执行 sleep(0.001) 时，已到期的回调先运行，取消传出后抛出 TimeoutError。
    participant T as 当前 Task
    participant L as 事件循环
    Note over T,L: 约 10 ms 时超时回调到期<br/>Task 同步阻塞约 50 ms，循环还未执行回调
    alt 直接离开作用域
        T->>L: 退出时取消已到期的超时回调
        Note over T: 正常退出
    else await asyncio.sleep(0)
        T->>L: 把 Task 的恢复回调加入就绪队列
        L->>L: 到期的超时回调排到它后面
        L-->>T: 先恢复 Task
        T->>L: 退出时取消后面的超时回调
        Note over T: 正常退出
    else await asyncio.sleep(0.001)
        T->>L: 登记新计时器后挂起
        L->>L: 先执行已到期的超时回调
        L-->>T: 请求取消，恢复后抛入 CancelledError
        Note over T: 作用域外收到 TimeoutError
    end
~~~

这个对照区分了让出线程和让超时回调先运行。阻塞调用要靠它自己的截止时间或取消机制约束，和 [Node 的同步回调挡住计时器](#%E9%95%BF%E5%90%8C%E6%AD%A5%E5%9B%9E%E8%B0%83%E5%AF%B9%E8%AE%A1%E6%97%B6%E5%99%A8%E5%81%9A%E4%BA%86%E4%BB%80%E4%B9%88%EF%BC%9F)是同一个问题。

### 取消等待 to_thread 的 Task，线程会怎样？

取消一个正在等待 `asyncio.to_thread(blocking_call)` 的 Task，只是异步调用方不再等待。函数若已在线程里运行，Python 不会强行杀掉这个线程；只有还在 executor 队列里、尚未开始的工作，才可能在执行前被取消。

如果异步调用方可以先返回，就把线程使用的文件或连接交给线程内的函数打开和清理，关闭共享池的一方仍要等待线程工作收尾。需要协作停止时，可以给 `to_thread()` 的函数传一个 `threading.Event`，让它在有限的工作步骤之间检查。在 AnyIO 工作线程中也可用 `from_thread.check_cancelled()` 检查取消。

本地 Task 被取消时，远端请求也要按自己的协议确认结果。一次写入可能还没到服务端，也可能已经提交、只是响应丢失。怎样用同一幂等键重新取得权威结果，见[写请求超时后怎样查清结果](#40.%20%E5%86%99%E8%AF%B7%E6%B1%82%E8%B6%85%E6%97%B6%E5%90%8E%EF%BC%8C%E6%80%8E%E6%A0%B7%E6%9F%A5%E6%B8%85%E7%BB%93%E6%9E%9C%E5%B9%B6%E5%AE%89%E5%85%A8%E9%87%8D%E8%AF%95%EF%BC%9F)。

### yield 依赖应该何时释放资源？

直接返回 JSON 时，可以在路由函数里读完数据，关掉会话再返回。换成流式 CSV，路由返回一个 `StreamingResponse` 对象，真正读下一行的是之后运行的正文生成器。沿用原先的清理位置，会让生成器拿到已经关闭的资源。

FastAPI 把带 `yield` 的依赖用作上下文管理器。执行到 `yield` 时把打开的资源交给路由，退出依赖作用域时恢复它以执行清理。选择哪种作用域，取决于资源最后一次被使用的时刻。

- function scope (函数作用域) 通过 `Depends(scope="function")` 选择，在路由返回后、发送响应前清理。JSON 路由已经读完并组装好数据时，可以在这里归还资源。FastAPI 自 0.121.0 支持这项选择。
- 默认 request scope (请求作用域) 覆盖响应生成和发送，适合发正文时仍要读游标的流。正常完成时，应用先发最后一个 ASGI (异步服务器网关接口) `http.response.body` 事件（`more_body=False`），随后退出依赖。断开连接被框架检测并结束流时，或流抛出异常时，也沿退出路径清理。这个时点描述的是应用向服务器交付正文的进度，客户端是否收齐由网络和客户端确认。FastAPI 自 0.118.0 恢复这一默认行为。

用合成对象 `Store` 代替游标，`close()` 后读它会抛 `RuntimeError`。读图时，在每一行找出 `Store` 的最后一次读取。JSON 在路由内读完，流响应在路由返回之后仍要读取。

![找出 JSON 和流响应最后一次读 Store 的时刻，再看各作用域在哪里清理](../../engineering-foundations/runtime/resources/python-fastapi-yield-lifetimes.svg)

~~~python
import asyncio
from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends, FastAPI
from fastapi.responses import StreamingResponse

app = FastAPI()

class Store:
    def __init__(self) -> None:
        self.closed = False

    async def read_row(self) -> bytes:
        await asyncio.sleep(0)
        if self.closed:
            raise RuntimeError("Store is closed")
        return b"acct-17,42\n"

    async def close(self) -> None:
        self.closed = True

async def get_store() -> AsyncIterator[Store]:
    store = Store()
    try:
        yield store
    finally:
        await store.close()

@app.get("/row")
async def read_row(store: Annotated[Store, Depends(get_store, scope="function")]):
    row = await store.read_row()
    return {"row": row.decode().strip()}

@app.get("/stream")
async def stream_rows(store: Annotated[Store, Depends(get_store)]):
    async def body():
        yield b"account,report_id\n"
        yield await store.read_row()

    return StreamingResponse(body(), media_type="text/csv")
~~~

用合成 `Store` 记录 ASGI 事件，`/row` 是 `open → read → close → 发送 JSON`，`/stream` 是 `open → 发送 CSV 表头 → 读取 Store → 发送正文结束 → close`。把 `/stream` 改成 function scope，`close` 会移动到 `response.start(200)` 之前。生成器先交出无需读 `Store` 的表头，直到获取数据行才读到已关闭的资源并报错。此时应用已发出状态与部分正文，最后一帧还没发。

### 下一步：需要可查询的结果时

刚才的响应把游标借到本次正文生成结束。若要让用户日后查询并下载报表，可以把结果交给持久作业生成，每次 attempt 单独借用会话和连接。怎样跨过请求生命周期，见[持久受理](#41.%20%E8%80%97%E6%97%B6%E4%BB%BB%E5%8A%A1%E6%80%8E%E6%A0%B7%E6%8C%81%E4%B9%85%E5%8F%97%E7%90%86%EF%BC%8C%E5%94%A4%E9%86%92%E6%B6%88%E6%81%AF%E6%80%8E%E6%A0%B7%E8%A1%A5%E6%8A%95%EF%BC%9F)。

接下来的 [Python 支线](#19.%20Python%20%E7%9A%84%E5%90%8D%E5%AD%97%E3%80%81%E5%AF%B9%E8%B1%A1%E5%92%8C%E5%B1%9E%E6%80%A7%E6%8C%89%E4%BB%80%E4%B9%88%E8%A7%84%E5%88%99%E5%B7%A5%E4%BD%9C%EF%BC%9F)用一个小 CSV 说明 `yield` 如何暂停、`with` 如何退出，再讨论对象属性。之后主线回到 Node 的 `job-demo-731`，看下游写得慢时怎样[把等待传回读页的源头](#20.%20%E6%B5%81%E6%80%8E%E6%A0%B7%E6%8A%8A%E2%80%9C%E6%85%A2%E4%B8%8B%E6%9D%A5%E2%80%9D%E9%80%90%E6%AE%B5%E4%BC%A0%E5%9B%9E%E6%BA%90%E5%A4%B4%EF%BC%8C%E4%B8%AD%E9%80%94%E5%A4%B1%E8%B4%A5%E5%8F%88%E7%95%99%E4%B8%8B%E4%BB%80%E4%B9%88%EF%BC%9F)。

> [!info]- 来源
> - `async def` 返回协程、Task 等待 Future 时挂起、事件循环一次运行一个 Task：[Python 3.11, Coroutines and Tasks](https://docs.python.org/3.11/library/asyncio-task.html#coroutines)，§Coroutines、§Task Object。对照 [Task Groups](https://docs.python.org/3.11/library/asyncio-task.html#task-groups) 与 [Running Tasks Concurrently](https://docs.python.org/3.11/library/asyncio-task.html#running-tasks-concurrently) 的失败和取消规则。原调度示例于 CPython 3.11.13 重放。
> - `asyncio.timeout()` 通过取消当前 Task 实现，`asyncio.to_thread()` 在线程中运行：[Python 3.11, Coroutines and Tasks, §Timeouts、§Running in Threads](https://docs.python.org/3.11/library/asyncio-task.html#timeouts)；已开始运行的 Future 不能被 `cancel()` 终止：[concurrent.futures, `Future.cancel()`](https://docs.python.org/3.11/library/concurrent.futures.html#concurrent.futures.Future.cancel)，2026-11-12 核对。
> - 阻塞后 `sleep(0)` 的恢复与到期回调的排队顺序：[CPython v3.11.13, `tasks.py` (`Task.__step`、`__sleep0`、`sleep`)](https://github.com/python/cpython/blob/v3.11.13/Lib/asyncio/tasks.py)、[`base_events.py` (`_run_once`)](https://github.com/python/cpython/blob/v3.11.13/Lib/asyncio/base_events.py)、[`timeouts.py` (`Timeout.__aexit__`、`_on_timeout`)](https://github.com/python/cpython/blob/v3.11.13/Lib/asyncio/timeouts.py)，2026-12-03 核对并在 CPython 3.11.13 重放。
> - `to_thread()` 使用默认线程执行器，CPU 工作可用进程池：[Python 3.11, Event Loop, Executing code in thread or process pools](https://docs.python.org/3.11/library/asyncio-eventloop.html#executing-code-in-thread-or-process-pools)，2026-11-12 核对。
> - 不能强杀已运行线程，`threading.Event` 作停止信号：[Python 3.11, threading, Event objects](https://docs.python.org/3.11/library/threading.html#event-objects)；AnyIO 工作线程的 `from_thread.check_cancelled()`：[AnyIO, Working with threads, Reacting to cancellation in worker threads](https://anyio.readthedocs.io/en/stable/threads.html)，2026-11-12 核对。
> - FastAPI 的同步路由和同步依赖在线程池执行，直接调用的普通函数不受影响。四条路由在 FastAPI 0.128.0、Starlette 0.47.2、AnyIO 4.12.1 上用 ASGI 客户端重放，2026-12-03 核对。[FastAPI, Concurrency and async / await, Very Technical Details](https://fastapi.tiangolo.com/async/)
> - Starlette 用 AnyIO 运行同步端点、依赖与内部同步操作，默认 40 tokens：[Starlette, Thread Pool, Concurrency Limitations](https://starlette.dev/threadpool/#concurrency-limitations)；AnyIO 限额不影响 asyncio 默认 executor：[AnyIO, Working with threads, Adjusting the default maximum worker thread count](https://anyio.readthedocs.io/en/stable/threads.html)，2026-11-12 核对。
> - 默认 CPython 的 GIL、free-threaded 构建与扩展模块重新启用 GIL：[Python support for free threading](https://docs.python.org/3/howto/free-threading-python.html)，§Installation、§The global interpreter lock in free-threaded Python；3.14 正式支持：[PEP 779](https://peps.python.org/pep-0779/)，§Abstract，2026-11-12 核对。
> - SQLAlchemy 2.0 的 `AsyncSession` 不可在并发 Task 间共享：[Using AsyncSession with Concurrent Tasks](https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html#using-asyncsession-with-concurrent-tasks)，2026-11-12 核对。
> - `yield` 依赖默认 request scope，function scope 在路由返回后、响应发送前退出：[FastAPI, Dependencies with yield, Early exit and scope](https://fastapi.tiangolo.com/tutorial/dependencies/dependencies-with-yield/)；scope 参数自 [FastAPI 0.121.0](https://fastapi.tiangolo.com/release-notes/#01210) 加入；上下文管理器和两处作用域边界见 [FastAPI 0.128.0, `dependencies/utils.py`](https://github.com/fastapi/fastapi/blob/0.128.0/fastapi/dependencies/utils.py#L541-L551)、[`routing.py`](https://github.com/fastapi/fastapi/blob/0.128.0/fastapi/routing.py#L97-L102)，2026-12-03 核对。
> - Starlette 0.47.2 的 `StreamingResponse` 逐块发送正文，断连或发送错误会结束流生成任务：[pinned responses.py](https://github.com/Kludex/starlette/blob/0.47.2/starlette/responses.py#L220-L278)，2026-11-12 核对；trace 不是 TCP 断线测试。
> - ASGI 最后一个 `http.response.body` 以 `more_body=False` 表示应用已发完正文：[ASGI HTTP, Response Body](https://asgi.readthedocs.io/en/stable/specs/www.html#response-body-send-event)，2026-11-12 核对。
## 19. Python 的名字、对象和属性按什么规则工作？

[上一章](#18.%20%E5%BC%82%E6%AD%A5%20FastAPI%20%E6%8E%A5%E5%8F%A3%E4%B8%BA%E4%BB%80%E4%B9%88%E4%BB%8D%E4%BC%9A%E9%98%BB%E5%A1%9E%EF%BC%8C%E5%8F%96%E6%B6%88%E5%92%8C%E8%B5%84%E6%BA%90%E5%8F%88%E6%80%8E%E6%A0%B7%E6%94%B6%E5%B0%BE%EF%BC%9F)把一个打开的资源经 `yield` 交给路由，又在退出时清理。这里缩小到一个同步 Python 脚本，先看传出去的是哪个对象、代码何时从 `yield` 继续，以及资源关闭后已经读出的数据还在不在。然后用同一份报表解释点号读写怎样找到实际的属性。

脚本从一个合成 CSV 收集状态为 `ready`、数量为正的事件，为 `Report("November", rows)` 准备行列表。先挑第一条事件说明列表引用，接着按原顺序读文件。讲属性查找时，再用筛出的两条事件构造一个新报表，为 `title` 加上去空格和非空验证。各段在 CPython 3.11.13 上运行。

### 名字、对象与资源

#### 名字绑定到什么，修改会被谁看到？

调用方把 `source_rows` 交给 `Report` 以后，再给列表里的事件加标签，报表会看到吗？Python 赋值会把名字或属性绑定到对象本身。多个入口指向同一个对象，就形成 aliasing (别名)。下面用 `is` 检查 object identity (对象身份)，先确定哪些入口真的指向同一个列表，再看哪些修改会跟着共享。

~~~python
class Report:
    def __init__(self, title, rows):
        self.title = title
        self.rows = rows

source_rows = []
report = Report("November", source_rows)
rows_alias = report.rows
print(report.rows is source_rows, rows_alias is source_rows)   # True True

report.rows.append({"id": "evt-1", "tags": ["new", "priority"]})
rows_alias[0]["tags"].append("reviewed")
copied_rows = report.rows.copy()
copied_rows[0]["tags"].append("shared")
print(report.rows[0]["tags"])   # ['new', 'priority', 'reviewed', 'shared']

rows_alias = []
print(len(report.rows))         # 1
~~~

`self.rows = rows` 把参数所指的列表存进实例的 `__dict__`（普通实例属性的字典）。图停在 `rows_alias = []` 之前。从 `report.rows` 和 `copied_rows` 出发，能看到两个不同的外层列表如何指向同一个事件字典，再一起到达 `tags`。shallow copy (浅拷贝) 就是新建外层容器，保留成员所指向的对象。只想独立修改标签时，要复制或重建到标签这一层。需要隔离整棵对象图时，可以用 `deepcopy`。最后的 `rows_alias = []` 只改了这一处名字的绑定，原报表仍含 1 行。

![比较两条通往同一个标签列表的引用，快照取在 rows_alias 改绑之前](../../engineering-foundations/runtime/resources/python-object-aliases.svg)

函数调用会在自己的 namespace (命名空间) 里建立局部参数。原地改传入的列表，调用方能看到。给参数改绑新列表，调用方的绑定保持原样。若希望两份报表分别收集记录，默认参数写成 `[]` 会让未传列表的调用都用同一个对象，因为这个表达式在执行 `def` 时只求值一次。

~~~python
def unsafe_add(item, items=[]):
    items.append(item)
    return items

print(unsafe_add("first"), unsafe_add("second"))   # ['first', 'second'] ['first', 'second']

def add(item, items=None):
    if items is None:
        items = []
    items.append(item)
    return items

print(add("first"), add("second"))                 # ['first'] ['second']
~~~

两次 `unsafe_add` 返回同一个默认列表。等 `print` 开始执行时，第二次调用已把 `"second"` 加进去了，因此两边都打印两项。`add` 则在每次缺省调用时新建列表。如果 `None` 也是有效输入，可以用独立的 sentinel (哨兵值) 表示“未提供”。

> [!info]- 对象的身份、类型与值
> `is` 比较身份，`==` 按对象所属类型的规则比较值。`id(obj)` 在对象存续时恒定，对象销毁后可能被复用，长期业务标识要另选。不可变性也只沿当前对象判断，例如元组的元素引用固定，元素指向的列表仍可修改。
>
> CPython 3.11.13 中，两个普通空类 `A` 和 `B` 的实例内存布局兼容。对 `obj = A()` 执行 `obj.__class__ = B` 后，`type(obj) is B`，`id(obj)` 则保持原值。若布局（包括 `__slots__`）不兼容，赋值会失败。

#### 生成器怎样按需交出记录？

数据很小时，可以把 CSV 读完、筛成列表再交给报表代码，列表还能反复遍历。文件变大后，第一条有效事件也要等整批读取结束，内存同时保留所有筛出的行。生成器保留同样的解析和筛选，在每次消费时推进到下一条结果。它只能沿迭代位置继续，读到后半段才发现错误也可能已经交出部分结果。

iterable (可迭代对象) 能提供 iterator (迭代器)；迭代器每次返回一个值，没有下一个值时抛出 `StopIteration`，`for` 循环自动处理这个结束信号。含有 `yield` 的函数是生成器函数：调用它只返回一个生成器对象，函数体要等 `for` 或 `next()` 要下一个值时才执行，执行到下一个 `yield` 就暂停。`list(generator)` 则一口气取完所有产出，也就失去了逐条处理的内存优势。

下面的 `ready_rows` 借用调用方打开的文件，按表头逐条解析。它用集合 `{"ready", "queued"}` 检查状态是否合法，再用字段字典组装结果。外层 `for` 每取一个结果，生成器要读到下一条满足 `status == "ready"` 且 `count > 0` 的事件才会暂停，所以可能消耗多条原始记录。例子仍把入选记录追加到列表，以便观察遇到坏数据前已经拿到了什么。

~~~python
import csv
from collections.abc import Iterator
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import TextIO

def ready_rows(source: TextIO) -> Iterator[dict[str, object]]:
    reader = csv.reader(source)
    try:
        headers = next(reader)
    except StopIteration:
        return
    if headers != ["id", "status", "count", "tags", "note"]:
        raise ValueError("unexpected CSV header")
    for values in reader:
        line = reader.line_num
        if len(values) != len(headers):
            raise ValueError(f"CSV physical line {line}: wrong column count")
        fields = dict(zip(headers, values))
        status = fields["status"]
        if status not in {"ready", "queued"}:
            raise ValueError(f"CSV physical line {line}: unknown status {status!r}")
        try:
            count = int(fields["count"])
        except ValueError as error:
            raise ValueError(f"CSV physical line {line}: count must be an integer") from error
        if status == "ready" and count > 0:
            yield {**fields, "count": count, "tags": fields["tags"].split("|")}

CSV_TEXT = (
    "id,status,count,tags,note\n"
    'evt-1,ready,3,new|priority,"account\n'
    'export"\n'
    "evt-2,queued,1,backlog,skip\n"
    "evt-3,ready,2,review,year-end\n"
    "evt-4,unknown,1,bad,invalid\n"
)

rows = []
source = path = None
try:
    with TemporaryDirectory() as directory:
        path = Path(directory) / "events.csv"
        path.write_text(CSV_TEXT, encoding="utf-8")
        with path.open(encoding="utf-8", newline="") as source:
            for row in ready_rows(source):
                rows.append(row)
except ValueError as error:
    print(f"Rejected input: {error}")

print(source.closed, path.exists())
print([row["id"] for row in rows])
print(repr(rows[0]["note"]))
~~~

最后三次打印依次给出文件与路径的状态、已收集的事件 ID、第一条事件 `note` 的实际字符串。解析错误中的物理行号包括表头和字段内部的换行。

~~~text
Rejected input: CSV physical line 6: unknown status 'unknown'
True False
['evt-1', 'evt-3']
'account\nexport'
~~~

图上方是每次请求共有的路径，下方才展开这个文件的三次请求。看第二次请求为什么读了两条、只交出一条，再看第三次报错时前两次交出的值去了哪里。

![三次 next() 驱动同一个 CSV 生成器，最后一次出错时分开看资源和已交出的事件](../../engineering-foundations/runtime/resources/python-report-pipeline.svg)

1. 第一次请求：读表头，再取到占物理行 2–3 的 `evt-1`（`note` 字段含换行）。它满足条件，生成器 `yield`，循环把它追加到 `rows`。
2. 第二次请求：取到合法但状态为 `queued` 的 `evt-2`，不满足条件，生成器继续取下一条，`yield` 满足条件的 `evt-3`。
3. 第三次请求：读到物理行 6 的 `evt-4`，状态不合法，抛出 `ValueError`，不再产出。

> [!info]- CSV 中用到的读取和容器规则
> `csv.reader.line_num` 统计已读的源文件物理行数，和记录编号分开计算。打开文件时传 `newline=""`，让 `csv` 模块处理字段内的换行。状态集合 `set` 保存不重复的元素，可用于成员检查。字段字典 `dict` 把键映射到值，自 Python 3.7 起按插入顺序迭代属于语言保证（CPython 3.6 已有这个实现行为）。

#### with 清理了资源，没有撤销什么？

单个资源可以用 `try/finally` 确保关闭。文件还放在临时目录里时，要先关文件、再删目录，发生解析异常也得按这个顺序。`with` 把进入和退出交给 context manager (上下文管理器)，两个 `with` 嵌套时按由内到外的顺序退出。生成器在 `yield` 暂停，资源关闭发生在拥有它的块退出时。

上例的 `True False` 分别对应 `source.closed` 和 `path.exists()`。异常离开 `for` 后，内层关闭文件，外层的 `TemporaryDirectory` 删除临时目录，最后异常才到外层 `except`。`source` 仍指向已关闭的文件对象，`path` 也仍是一个 `Path` 值。它们现在报告的是资源退出后的状态。

`rows` 仍有之前追加的 `evt-1`、`evt-3`，因为文件和目录的退出方法只清理各自的资源。要保证结果全有或全无，可以先验证并暂存，再在合适的事务边界一次提交。

还要注意，自定义上下文管理器的 `__exit__` 可以返回真值来吞掉块内异常，也可能在清理失败时抛出新异常；错误能否到达外层 `except`，要看退出方法怎么写。本例的两个管理器都在清理成功后让原异常继续传播。资源也不应等垃圾回收再关闭，`with` 把关闭放在确定的控制流边界上。

> [!info]- 运行这些脚本时，类型提示和虚拟环境的作用
> type hint (类型提示) 帮助读者、IDE 和静态类型检查器理解预期的数据形状；Python 运行时默认不会因为实际对象不符合注解就拒绝它。上例真正拦下坏数据的是表头检查、状态判断和 `int()` 转换。
>
> 不同项目若往同一个 Python 环境装依赖，在一个项目中升级 HTTP 客户端，可能让另一个项目的旧代码不能运行。virtual environment (虚拟环境) 为每个项目保留自己的第三方包，仍由创建它时选定的 Python 版本运行。代价是每个环境单独安装依赖；只用标准库的独立脚本可以直接用已有解释器。要试下面这组 POSIX 命令，先把上面的 CSV 脚本保存为 `app.py`，再在该文件所在目录运行。
>
> ~~~sh
> python3.11 -m venv .venv
> .venv/bin/python -m pip install httpx
> .venv/bin/python app.py
> ~~~

### 属性查找与 MRO

现在把两个已入选的事件 ID 放进新定义的 `Report`，专门追普通实例的点号读写。例如读 `report.title`，要先沿 method resolution order (方法解析顺序，MRO) 找到第一个定义 `title` 的类，再判断这个定义能否接管对实例字典的访问。先用标题看这两步，随后对照普通属性、方法和查找失败。文中的代码片段使用节末完整脚本定义的对象。

#### 描述符怎样接管 title 的读写？

只在 `__init__` 初始化时去空格，后续的 `report.title = "   "` 仍会写进空白标题。只有这一处时，用 `property` 给属性加 setter (设置方法) 就够了。若几个字段都要复用校验，可以把规则封装成类上的一个对象，让它处理每次点号读写。

descriptor (描述符) 是类型实现了 `__get__`、`__set__` 或 `__delete__` 的对象。点号访问从类或基类字典里找到这样的定义时，可调用它的相应方法。若把同一个对象直接存进实例字典，它就和其他值一样被取出。

`Report` 在类体内声明 `title = NonEmptyText()`。创建类时，`__set_name__` 拿到公开名 `title`，从它生成存储键 `_title`。每个实例的实际值写入各自的字典。先看拦下赋值、校验、落到存储键这三步，校验方法在类之间怎样协作留到后面。

~~~python
class NonEmptyText:
    def __set_name__(self, owner, name):        # 类创建时得知自己的属性名
        self.public_name = name
        self.storage_name = "_" + name

    def __get__(self, instance, owner=None):
        if instance is None:                     # 经类访问时返回描述符本身
            return self
        try:
            return instance.__dict__[self.storage_name]
        except KeyError:
            raise AttributeError(self.public_name) from None

    def __set__(self, instance, value):
        if not isinstance(value, str):
            raise TypeError("title must be text")
        instance.__dict__[self.storage_name] = instance.validate_title(value)
~~~

`NonEmptyText` 提供 `__set__`，因此属于 data descriptor (数据描述符)。初始化时，`self.title = title` 和之后的普通赋值都进入这个 `__set__`。它拿到 `"  November  "`，调用实例的 `validate_title` 得到 `"November"`，再写入 `report.__dict__["_title"]`。读 `report.title` 会触发 `__get__`，从同一个键取值。若从类读 `Report.title`，这里的 `__get__(None, Report)` 返回描述符自身，与直接查看 `vars(Report)["title"]` 得到的是同一个对象。

如果直接给实例字典加一个同名的 `title` 键，再通过点号读取，两个值会用到哪个？接着用普通赋值试一次空白标题，看看校验失败后旧值是否还在。

~~~python
report.__dict__["title"] = "forged"
print(report.title, report.__dict__["title"])   # November forged
try:
    report.title = "   "
except ValueError as error:
    print(error)                                # title must contain non-whitespace text
print(report.title)                             # November
~~~

直接写字典加进去的是 `title`，而点号读取优先走描述符，仍从 `_title` 得到 `November`。赋值时只有校验成功才会写入 `_title`，所以空白标题引发异常后，原值仍在。直接改存储键 `_title` 则可以绕过这项校验。

#### 实例属性按什么优先级读取？

默认读取 `obj.x` 时，Python 先沿 `type(obj).__mro__` 找到第一个定义了 `x` 的类属性（下表称“类候选”）。找到候选后，才判断它有什么描述符方法，以及实例字典有没有同名键。上面的 `title` 候选在 `Report` 类里，有 `__get__` 和 `__set__`，所以走表的第一行。

| 类 MRO 找到的候选 | 实例字典有同名键 | `obj.x` 的结果 |
| --- | --- | --- |
| 有 `__get__`，且有 `__set__` 或 `__delete__`（可读的数据描述符） | 有或没有 | 调用描述符的 `__get__` |
| 有 `__get__`，没有 `__set__` / `__delete__`，属于 non-data descriptor (非数据描述符) | 有 | 返回实例字典的值 |
| 同上的非数据描述符 | 没有 | 调用描述符的 `__get__` |
| 没有 `__get__` 的类候选，包括只定义 `__set__` / `__delete__` 的描述符 | 有 | 返回实例字典的值 |
| 没有 `__get__` 的类候选 | 没有 | 返回类候选本身 |
| 没有类候选 | 有 | 返回实例字典的值 |
| 没有类候选 | 没有 | 默认查找抛 `AttributeError`，之后才尝试 `__getattr__` |

实例没有 `__dict__` 时（例如类用 `__slots__` 省去了实例字典），跳过字典这一步。用下图追 `report.title`，会在第一个判断处向右进入 getter (读取方法)。追普通的 `report.category` 则要先看实例字典里有没有覆盖类的默认值。若连类候选和实例键都没有，例如 `row_count`，就走到底部的回退入口。

![读取普通实例属性时从类 MRO、描述符和实例字典得到结果的分支](../../engineering-foundations/runtime/resources/python-attribute-lookup.svg)

#### 赋值为什么另有一套分派？

赋值仍从同一个类候选出发，关心的是它能否接管修改。有 `__set__` 就调用它，拒绝时把异常交还调用者。只定义了 `__delete__` 的数据描述符也会拦下默认赋值，此时因为缺少 `__set__` 而抛出 `AttributeError`。类候选没有拦截时，默认赋值才写进实例字典。没有实例字典时，类可以限制实例新增哪些属性。

~~~python
class DeleteOnly:
    def __delete__(self, instance):
        pass

class Holder:
    value = DeleteOnly()

holder = Holder()
holder.__dict__["value"] = "kept"
try:
    holder.value = "new"
except AttributeError as error:
    print(type(error).__name__, error)  # AttributeError __set__
print(holder.value)                    # kept
~~~

赋值被拦截并报错，旧值不变；而读取时 `DeleteOnly` 没有 `__get__`，按读取表第四行返回实例字典里的 `kept`。

#### 方法为什么会自动绑定 self？

类里定义的普通函数是非数据描述符。读取 `report.publish` 时调用函数的 `__get__`，得到一个 bound method (绑定方法)：它的 `__self__` 是 `report`，`__func__` 是类字典里的那个函数。只有放在类上、经实例读取的函数才会绑定；把函数直接存进实例字典，读出来的仍是原函数，不会自动补上 `self`。

按上面的优先级，实例字典里的同名键可先于类上的函数被读到。对单个实例做 monkey patch (运行时替换) 就利用了这一点。下面先用 `category` 看普通类默认值，再用 `publish` 对照方法被遮住前后。

~~~python
report.category = "draft"
print(report.category, Report.category)    # draft monthly

bound = report.publish
print(bound.__self__ is report, bound.__func__ is vars(Report)["publish"])   # True True
print(bound())                              # Published November (2 events)
report.__dict__["publish"] = "temporary label"
print(report.publish)                       # temporary label
del report.__dict__["publish"]
print(report.publish())                     # Published November (2 events)
~~~

#### __getattribute__ 与 __getattr__ 怎样分工？

默认查找可以取出存好的标题或方法。若 `row_count` 想随 `rows` 动态计算，可以在默认查找失败时才接手。显式读取先调用 `__getattribute__`，它的默认实现就是前面的优先级表。点号访问和 `getattr(obj, "x")` 还在这个调用外包了一层，收到 `AttributeError` 后才尝试类上定义的 `__getattr__(self, name)`。

- 这个 `AttributeError` 可以来自默认查找，也可以来自重写后的 `__getattribute__`，或来自描述符的 `__get__`。
- 类没有定义 `__getattr__`，或回退方法也抛 `AttributeError`，错误传给调用方。
- 直接调用 `object.__getattribute__` 只做默认查找，不会自行调用回退。
- 重写 `__getattribute__` 会接管整条默认路径。要保留默认行为，在实现里委托给 `object.__getattribute__(self, name)`，并避免在里面用 `self.other` 读取内部状态，否则会无限递归。

~~~python
events.clear()
print(report.row_count, getattr(report, "row_count"))   # 2 2
try:
    object.__getattribute__(report, "row_count")
except AttributeError:
    print("direct object.__getattribute__: AttributeError")
print(events)        # ['__getattr__(row_count)', '__getattr__(row_count)']
~~~

普通类调用先由 `__new__` 取得实例，随后由 `__init__` 写入初始属性。为了看出 getter 已被选中却读不到值时会发生什么，下面只执行 `__new__`，实例因此缺少 `_title`。再在字典里放入一个同名的 `title` 键。

~~~python
events.clear()
incomplete = Report.__new__(Report)
incomplete.__dict__["title"] = "forged"
try:
    print(incomplete.title)
except AttributeError:
    print(events)    # ['__getattr__(title)']
~~~

getter 抛出 `AttributeError` 后，点号访问转入 `__getattr__("title")`；回退也抛错，最终仍是 `AttributeError`，字典里的伪造值没有被读出。这只用来显露查找分支，正常对象仍通过 `Report(...)` 初始化。

#### MRO 怎样从多继承中算出来？

`Report` 的标题验证有两层可复用的步骤，`AuditMixin` 记日志，`NormalizeMixin` 去掉空格，最后由 `FieldBase` 拒绝空字符串。这种给类提供一部分行为的基类称为 mixin (混入类)。`Report(AuditMixin, NormalizeMixin)` 声明审计在前，两边又都继承 `FieldBase`，构成菱形。若沿审计的父链一路找，会提前进入 `FieldBase`，把只有空格的字符串当成非空。Python 用 C3 linearization (C3 线性化) 保住基类的顺序约束，把共同的基类安排一次。

记 `L(C)` 为类 `C` 的 MRO。`merge` 的前两个输入来自两个基类各自的 MRO，最后一组是 `Report` 声明的直接基类顺序。

~~~text
L(AuditMixin)     = [AuditMixin, FieldBase, object]
L(NormalizeMixin) = [NormalizeMixin, FieldBase, object]
L(Report) = [Report] + merge(
    [AuditMixin, FieldBase, object],
    [NormalizeMixin, FieldBase, object],
    [AuditMixin, NormalizeMixin],
)
~~~

每一轮依次查看这些列表的首项。若某个首项还出现在另一张表的尾部（首项之后），说明至少有一个前置类还没选到，暂时不能取它。选出第一个满足条件的类后，把它加入结果，并从所有以它开头的列表移除。

1. 选 `AuditMixin`。剩余 `[FieldBase, object]`、`[NormalizeMixin, FieldBase, object]`、`[NormalizeMixin]`。
2. `FieldBase` 是第一张表的首项，但出现在第二张表的尾部，暂时不能选；选 `NormalizeMixin`。剩余 `[FieldBase, object]`、`[FieldBase, object]` 和空表。
3. 依次选出 `FieldBase`、`object`。

把 `Report` 放在合并结果前面，得到 `Report → AuditMixin → NormalizeMixin → FieldBase → object`，可以通过 `Report.__mro__` 查看。若某轮还有剩余项却无合法候选，就抛 `TypeError`。例如 `class Bad(FieldBase, AuditMixin)` 要求先 `FieldBase`，`AuditMixin` 自己的 MRO 又要求先 `AuditMixin`，两边都找不到能先出的类。

#### super() 为什么会到达另一个 mixin？

不带参数的 `super()` 从“实例实际类型的 MRO”里找到“当前方法所在的类”，再从它**后面一个类**开始查找；它不会固定跳到当前类定义时写的直接父类。

跟着 `"  November  "` 走一次。描述符调用 `Report.validate_title`，它把值传给下一站 `AuditMixin`。审计记下 `AuditMixin.before`，再沿 MRO 找到 `NormalizeMixin`。后者用 `value.strip()` 得出 `"November"`，再交给 `FieldBase` 做非空检查。检查返回后先记 `NormalizeMixin.after`，再记 `AuditMixin.after`，最后描述符把返回值写进 `_title`。图左是类声明的继承边，右边才是这次调用查找所用的顺序。

![Report 的菱形继承结构、C3 线性化结果和 super 调用顺序](../../engineering-foundations/runtime/resources/python-super-mro.svg)

改变直接基类的顺序，就改变了 MRO，也改变了同一套 `super()` 的执行顺序：

~~~python
class NormalizeFirst(NormalizeMixin, AuditMixin):
    pass

print([cls.__name__ for cls in NormalizeFirst.__mro__])
# ['NormalizeFirst', 'NormalizeMixin', 'AuditMixin', 'FieldBase', 'object']
events.clear()
print(NormalizeFirst().validate_title("  November  "), events)
# November ['NormalizeMixin.before', 'AuditMixin.before', 'FieldBase', 'AuditMixin.after', 'NormalizeMixin.after']
~~~

`NormalizeFirst` 只继承两个 mixin，没有 `Report.validate_title` 这一层，所以轨迹里也没有它。两个 mixin 的相对顺序随基类声明顺序改变，`super()` 的规则本身不变。

这种协作要求每层 mixin 遵守共同约定：参数形式相互兼容，并在需要链条继续时调用 `super()`；任何一层漏掉这次调用，后面的步骤都会被跳过。如果调用顺序很难讲清楚，改用显式组合对象，或直接按名字调用各个步骤，代码会更易读。

> [!example]- 本节完整可运行脚本
> ~~~python
> events = []
>
> class NonEmptyText:
>     def __set_name__(self, owner, name):
>         self.public_name = name
>         self.storage_name = "_" + name
>
>     def __get__(self, instance, owner=None):
>         if instance is None:
>             return self
>         try:
>             return instance.__dict__[self.storage_name]
>         except KeyError:
>             raise AttributeError(self.public_name) from None
>
>     def __set__(self, instance, value):
>         if not isinstance(value, str):
>             raise TypeError("title must be text")
>         instance.__dict__[self.storage_name] = instance.validate_title(value)
>
> class FieldBase:
>     def validate_title(self, value):
>         events.append("FieldBase")
>         if not value:
>             raise ValueError("title must contain non-whitespace text")
>         return value
>
> class NormalizeMixin(FieldBase):
>     def validate_title(self, value):
>         events.append("NormalizeMixin.before")
>         result = super().validate_title(value.strip())
>         events.append("NormalizeMixin.after")
>         return result
>
> class AuditMixin(FieldBase):
>     def validate_title(self, value):
>         events.append("AuditMixin.before")
>         result = super().validate_title(value)
>         events.append("AuditMixin.after")
>         return result
>
> class Report(AuditMixin, NormalizeMixin):
>     title = NonEmptyText()
>     category = "monthly"
>
>     def __init__(self, title, rows):
>         self.title = title
>         self.rows = rows
>
>     def validate_title(self, value):
>         events.append("Report.validate_title")
>         return super().validate_title(value)
>
>     def __getattr__(self, name):
>         events.append(f"__getattr__({name})")
>         if name == "row_count":
>             return len(self.rows)
>         raise AttributeError(name)
>
>     def publish(self):
>         return f"Published {self.title} ({len(self.rows)} events)"
>
> report = Report("  November  ", [{"id": "evt-1"}, {"id": "evt-3"}])
> print(Report.title is vars(Report)["title"], vars(Report)["title"].storage_name)
> print(report.title, report.__dict__["_title"])
> print(events)
>
> report.__dict__["title"] = "forged"
> print(report.title, report.__dict__["title"])
> try:
>     report.title = "   "
> except ValueError as error:
>     print(type(error).__name__, error, "|", report.title)
>
> report.category = "draft"
> print(report.category, Report.category)
> bound = report.publish
> print(bound.__self__ is report, bound.__func__ is vars(Report)["publish"], bound())
> report.__dict__["publish"] = "temporary label"
> print(report.publish)
> del report.__dict__["publish"]
> print(report.publish())
>
> events.clear()
> print(report.row_count, getattr(report, "row_count"))
> try:
>     object.__getattribute__(report, "row_count")
> except AttributeError:
>     print("direct object.__getattribute__: AttributeError")
> print(events)
>
> events.clear()
> incomplete = Report.__new__(Report)
> incomplete.__dict__["title"] = "forged"
> try:
>     incomplete.title
> except AttributeError as error:
>     print(type(error).__name__, events)
>
> class DeleteOnly:
>     def __delete__(self, instance):
>         pass
>
> class Holder:
>     value = DeleteOnly()
>
> holder = Holder()
> holder.__dict__["value"] = "kept"
> try:
>     holder.value = "new"
> except AttributeError as error:
>     print(type(error).__name__, error, holder.__dict__["value"])
> print(holder.value)
>
> print([cls.__name__ for cls in Report.__mro__])
>
> class NormalizeFirst(NormalizeMixin, AuditMixin):
>     pass
>
> print([cls.__name__ for cls in NormalizeFirst.__mro__])
> events.clear()
> print(NormalizeFirst().validate_title("  November  "), events)
>
> try:
>     class Bad(FieldBase, AuditMixin):
>         pass
> except TypeError as error:
>     print(error)
> ~~~

### 回到主线

刚才由外层 `for` 决定何时向源头取下一条，读到坏记录时已经交出去的行仍在。回到 Node 的导出流水线，这两个问题分别变成[文件写得慢时怎样暂缓读页，以及流中止后怎样处置已写出的字节](#20.%20%E6%B5%81%E6%80%8E%E6%A0%B7%E6%8A%8A%E2%80%9C%E6%85%A2%E4%B8%8B%E6%9D%A5%E2%80%9D%E9%80%90%E6%AE%B5%E4%BC%A0%E5%9B%9E%E6%BA%90%E5%A4%B4%EF%BC%8C%E4%B8%AD%E9%80%94%E5%A4%B1%E8%B4%A5%E5%8F%88%E7%95%99%E4%B8%8B%E4%BB%80%E4%B9%88%EF%BC%9F)。

> [!info]- 来源
> - 对象的身份、类型与值，可变性，不可变容器中的可变成员，不要依赖对象立即终结：[Python 3.15.2 Language Reference, Data model §3.1](https://docs.python.org/3.15/reference/datamodel.html#objects-values-and-types)，2026-11-12 核对。
> - `id()` 在对象生命周期内唯一且恒定，生命周期不重叠的对象可能复用：[Built-in Functions, `id`](https://docs.python.org/3.15/library/functions.html#id)；受限 `__class__` 赋值须布局兼容：[Data model, `__slots__`](https://docs.python.org/3.15/reference/datamodel.html#object.__slots__)，并于 CPython 3.11.13 验证（实现：[Objects/typeobject.c `compatible_for_assignment` / `object_set_class`](https://github.com/python/cpython/blob/v3.11.13/Objects/typeobject.c#L4715-L4869)）。
> - 类调用经 `__new__` 取得实例、`__init__` 初始化；名字与别名：[Data model, Basic customization](https://docs.python.org/3.15/reference/datamodel.html#classes)、[Tutorial §9.1](https://docs.python.org/3.15/tutorial/classes.html#a-word-about-names-and-objects)，2026-11-12 核对。
> - 默认参数在定义时求值：[Tutorial, Default Argument Values](https://docs.python.org/3.15/tutorial/controlflow.html#default-argument-values)；字典插入顺序自 3.7 起是语言保证：[Built-in Types, dict](https://docs.python.org/3.15/library/stdtypes.html#dict)，2026-11-12 核对。
> - 生成器函数与 `yield`：[Language Reference, Yield expressions](https://docs.python.org/3.15/reference/expressions.html#yield-expressions)；`reader.line_num` 的物理行计数与 `newline=""`：[`csv` library](https://docs.python.org/3.15/library/csv.html#csv.csvreader.line_num)，2026-11-12 核对；CSV 示例于 CPython 3.11.13 重放。
> - `with` 的进入、退出与异常传播：[Language Reference, The with statement](https://docs.python.org/3.15/reference/compound_stmts.html#the-with-statement)；文件在块退出时关闭：[`io.IOBase`](https://docs.python.org/3.15/library/io.html#io.IOBase)；临时目录退出时清理：[`tempfile.TemporaryDirectory`](https://docs.python.org/3.15/library/tempfile.html#tempfile.TemporaryDirectory)，2026-11-12 核对。
> - 运行时默认不强制注解：[`typing`](https://docs.python.org/3.15/library/typing.html)；虚拟环境隔离包并由创建命令选定解释器：[`venv`](https://docs.python.org/3.15/library/venv.html)，2026-11-12 核对。
> - 描述符的定义、须作为类属性才自动触发、`__set_name__`、实例读取优先级、函数绑定：[Python 3.15.2 Descriptor Guide](https://docs.python.org/3.15/howto/descriptor.html)，Descriptor Protocol、Invocation from an Instance、Automatic Name Notification、Functions and Methods，2026-11-12 核对。
> - `__getattribute__` 抛 `AttributeError` 时才回退到 `__getattr__`，描述符 getter 的错误也可进入回退：[Data model, Customizing Attribute Access](https://docs.python.org/3.15/reference/datamodel.html#customizing-attribute-access)；类候选与默认实例属性查找：[Data model, Custom classes](https://docs.python.org/3.15/reference/datamodel.html#custom-classes)，2026-11-12 核对。
> - CPython 3.11.13 的读取与赋值顺序（含只实现 `__delete__` 时赋值报 `__set__` 缺失）：[Objects/object.c `_PyObject_GenericGetAttrWithDict` / `_PyObject_GenericSetAttrWithDict`](https://github.com/python/cpython/blob/v3.11.13/Objects/object.c#L1242-L1438)、[Objects/typeobject.c `slot_tp_descr_set`](https://github.com/python/cpython/blob/v3.11.13/Objects/typeobject.c#L7822-L7839)。
> - C3 线性化：[Python 3.15.2 MRO HOWTO](https://docs.python.org/3.15/howto/mro.html#the-c3-method-resolution-order)；零参数 `super()` 沿实例类型 MRO 从当前类之后查找：[Built-in Functions, `super`](https://docs.python.org/3.15/library/functions.html#super)，2026-11-12 核对。
> - 第二节完整脚本（含 `Bad` 冲突例与 `holder.value` 读取）于 CPython 3.11.13 运行，输出与正文一致。
## 20. 流怎样把“慢下来”逐段传回源头，中途失败又留下什么？

回到 Node.js 的导出进程。`job-demo-731` 用默认的内置 gzip 路径，把 `acct-17` 的报表 42 压缩写到文件。小报表可以先读完所有行再压缩。改成分页后，如果读取一直快于写入，未写的数据仍会占满内存。流让写入端在积压时逐段阻住上游，代价是每段都要处理自己的缓冲和收尾。

~~~text
异步生成器（读一页，把报表行转成 CSV）
  → Readable.from() → createGzip() → createWriteStream(临时文件)
~~~

先沿这条管线看一次写入怎样减慢读取。管线结束后，协调者接手已关闭的临时文件，决定改名就位还是清理。

### write() 返回 false 意味着什么？

从正在忙的写入端看起。每次给 Writable (可写流) 交一块数据时，生产者要知道**当前块是否交出去了**，以及**下一块能不能继续交**。在正常可写的状态下，`write(chunk)` 会接收当前块，并用返回值告诉上游何时该减速。这就是 backpressure (背压) 的一处交接。

- 返回 `true`，队列还有余量，可以继续提交下一块。
- 返回 `false`，当前块已接收，排队的大小达到或超过 `highWaterMark` (缓冲阈值)。从下一块开始暂停，等 `drain` 事件再继续。
- `drain` 表示又可以提交。单块写入的完成由它自己的回调报告，整条流和文件的完成见下文。

如果流已经结束、被销毁或出错，就转入 `error`、`close` 或管线的失败处理。上面的接收和恢复规则适用于正常写入。

把报表的可写端缩成一个合成接收器，容量阈值设为 64 字节，每块用 10 ms 消化。先预测每块 22 字节时哪次提交会达到阈值，以及恢复后应该从哪一行接着写。

~~~javascript
// 保存为 write-drain.cjs；node write-drain.cjs
const { Writable } = require('node:stream');

const sink = new Writable({
  highWaterMark: 64,
  write(chunk, encoding, callback) { setTimeout(callback, 10); },
});
const rows = Array.from({ length: 6 }, (_, i) =>
  `r${String(i + 1).padStart(2, '0')},acct-17,report-42\n`);   // 每行 22 字节

let i = 0;
function writeMore() {
  while (i < rows.length) {
    const ok = sink.write(rows[i]);
    console.log(`write ${rows[i].trim()} -> ${ok}, buffered=${sink.writableLength}`);
    i++;
    if (!ok) {
      sink.once('drain', () => { console.log('drain'); writeMore(); });
      return;
    }
  }
  sink.end(() => console.log('finish'));
}
writeMore();
~~~

在 Node.js v26.13.1 上，前两行返回 `true`（缓冲 22、44 字节）。第三行照样被接收，22 × 3 = 66 字节，超过阈值才返回 `false`。等到 `drain` 后从第四行继续，正好再走一轮 22、44、66 字节。6 行共触发两次 `false` 和两次 `drain`，最后调用 `end()`，等到 `finish`。

### highWaterMark 管哪一段、按什么计量？

`highWaterMark` 是**每个队列各自**的阈值。Readable (可读流) 用它决定何时又需要向源头取块，Writable 用它决定何时要上游暂停。gzip 是 Transform (转换流)，即一类 Duplex (双工流)，有接收原始 CSV 的写侧和交出压缩块的读侧。两边各有缓冲，因为收到的一块输入可能稍后才产生输出，输出的块数也可能不同。

计量单位取决于队列里存的是什么：

- 存 Buffer 时按字节计。Writable 默认会把字符串转成 Buffer。
- 存 JavaScript 字符串时按 UTF-16 code unit (码元) 计，例如 Readable 调用了 `setEncoding()`，或 Writable 设置了 `decodeStrings: false`。
- object mode (对象模式) 下按对象个数计。`Readable.from()` 默认使用对象模式；本章明确设置 `objectMode: false`，让每行 CSV 文本按字节流处理。

刚才 66 字节已经超过 64 的阈值。做总内存预算时，还要给单个大块、驱动预取和管线之外的队列留空间。如果生产者已经在另一处把整份 CSV 装进数组，流即使暂停拉取，那份数组仍留在内存里。

### 背压怎样逐段传回源头？

用 `pipe()` 或 `pipeline()` 连起相邻的流后，数据从源头向文件走。沿下图编号从文件写侧往回看，才能判断暂停什么时候传到读页的生成器。

![从右侧文件开始，追三次背压交接，直到源头暂停取数](../../engineering-foundations/runtime/resources/node-stream-backpressure-and-cleanup-buffer-flow.svg)

1. 文件 Writable 的 `write(chunk)` 返回 `false`，Node 暂停它的直接上游，也就是 gzip 的读侧向文件交块。
2. gzip 继续产生的输出留在自己的读缓冲里。读缓冲积压到阈值后，gzip 延后处理新的输入，写侧的消化随之变慢。
3. gzip 的写侧还能吸收在途数据。它也达到阈值后，`Transform.write()` 返回 `false`，更上游的 Readable 也暂停向 gzip 交数据。Readable 自己的缓冲填够后，就暂停再向生成器要行。

`drain` 也逐段恢复。文件先允许 gzip 继续交块，gzip 两边逐步腾出余量，源头就能继续生产。

只向一个可写流送几块数据，可以像前面的示例那样手写 `write()` / `drain`。接上 gzip 和文件后，任一段出错都要通知其他段退出，手工接线容易漏掉异常和收尾。`pipeline()` 沿用各段自己的背压，把错误和结束一并接好。它也会销毁失败路径中的流，调用者仍要管理管线之外的队列、预取和远端操作。

### 源头怎样按需生产？

把上一章从 `next()` 到 `yield` 的按需迭代换成异步生成器。Readable 向生成器要一行来填自己的缓冲，缓冲有余量时可以提前取。生成器保留当前页，逐行转成 CSV，交完本页后才读取下一页。查询在演示里叫 `fetchPage()`，对应前面协调者的一次读页。生成器持有游标，退出时由它在 `finally` 里关闭。

脚本的游标返回 100、100、50 三页，生成器交完最后 50 行后按短页结束。Readable 若因下游积压在一页中途暂停拉取，生成器要等当前页交完才会发起下一次查询。耗尽页预算仍未看到短页时，示例按[后台批量读取的页预算规则](#%E5%90%8E%E5%8F%B0%E6%89%B9%E9%87%8F%E8%AF%BB%E5%8F%96%EF%BC%9A%E9%A1%B5%E9%A2%84%E7%AE%97%E4%B8%8E%E2%80%9C%E5%AE%81%E5%8F%AF%E5%A4%B1%E8%B4%A5%E4%B8%8D%E6%88%AA%E6%96%AD%E2%80%9D)报告范围超限。

为单独观察缓冲填充，演示先去掉数据库和 gzip。源头生成 200 行，接收端每行模拟处理 1 ms。`maxGap` 记录生成器已产出的行数减去已经进入 Writable 写回调的行数，也就是有多少行已经产出、还没开始处理。

~~~javascript
// 保存为 pull-on-demand.cjs，分别运行下面两条命令。
// node pull-on-demand.cjs
// node pull-on-demand.cjs default
const { Readable, Writable } = require('node:stream');
const { pipeline } = require('node:stream/promises');

const small = process.argv[2] !== 'default';
let produced = 0;
let started = 0;
let maxGap = 0;

async function* csvRows() {
  for (let n = 1; n <= 200; n++) {
    produced++;
    maxGap = Math.max(maxGap, produced - started);
    yield `row-${n},acct-17,42\n`;
  }
}

const sink = new Writable({
  ...(small ? { highWaterMark: 64 } : {}),
  write(chunk, encoding, callback) { started++; setTimeout(callback, 1); },
});

pipeline(
  Readable.from(csvRows(), { objectMode: false, ...(small ? { highWaterMark: 64 } : {}) }),
  sink,
).then(() => console.log({ produced, started, maxGap }));
~~~

在 Node.js v26.13.1 上，两侧都设 64 字节时，测得 `maxGap = 7`。带参数 `default` 时，Writable 用本机默认的 64 KiB 阈值。按行号的一位数、两位数、三位数分组，总大小为 9 × 17 + 90 × 18 + 101 × 19 = 3,692 字节，能全部装入这一侧的队列。测得 `maxGap = 199`，即第一行已经开始处理，其余 199 行也已产出。调小阈值让上游更早暂停，实际领先量还取决于块大小和调度。

背压还有一个容易忽略的代价。如果生成器在整个导出期间一直持有同一个数据库游标，**下游背压会让持有游标的事务和连接一起变长**：文件写得慢，游标就停在那里，连接一直借着不还。这段时间必须计入连接池和 worker 槽的预算。另一种做法（也是主线三分页一章采用的默认）是每页用一个短事务，读完一页就归还连接，代价是各页不再来自同一个数据库快照。两种做法怎样取舍、分页游标怎样设计，见[怎样无重复、无遗漏地分页读取一个还在变化的集合？](#29.%20%E6%80%8E%E6%A0%B7%E6%97%A0%E9%87%8D%E5%A4%8D%E3%80%81%E6%97%A0%E9%81%97%E6%BC%8F%E5%9C%B0%E5%88%86%E9%A1%B5%E8%AF%BB%E5%8F%96%E4%B8%80%E4%B8%AA%E8%BF%98%E5%9C%A8%E5%8F%98%E5%8C%96%E7%9A%84%E9%9B%86%E5%90%88%EF%BC%9F)。

### 各完成信号分别证明什么？

在正常路径上，最后一页的行交完，生成器关闭游标，Readable 发出 `end`。gzip 此时还要把压缩收尾的字节交给文件流。等文件流收到 `end()` 且写入交给底层系统，才发出 `finish`。随后文件流关闭文件描述符，发出 `close`。对于本例的文件流，等 `pipeline()` 成功返回就可以把临时文件交给协调者决定是否改名。

下图上半部追踪输入结束怎样变成临时文件关闭，下半部从这个文件继续走到本地就位和业务结果提交。失败时也可能收到 `close`，所以正常路径还要等到管线成功结算。

![临时文件写完、在指定路径就位、数据库接受引用，是三个不同的交接点](../../engineering-foundations/runtime/resources/node-stream-completion-signals.svg)

示例的文件流默认自动关闭。若要求断电后仍可恢复，需要另行安排持久化。以 Linux 为例，文件内容可以在关闭前用 `sync()` 同步。改名后目录项的持久化还需要按文件系统契约同步相关目录。输出目标若是 HTTP 或对象存储，则要查相应协议或 SDK 的确认边界。

### 取消一条流会停下什么？

在正常关闭之前请求取消，`pipeline(..., { signal })` 会销毁参与的流，按取消路径以 `AbortError` 拒绝。已经交给文件系统的字节可能仍在文件里，生成器等待的查询也受驱动自己的契约约束。驱动若不支持取消，就等查询返回，丢弃迟到的行，再在 `finally` 关闭游标。由连接所有者依据驱动报告的清理结果决定何时可以归还连接。

章末脚本的 `--abort-replay` 从第一次查页开始计时，约 20 ms 时请求取消，模拟查询约 100 ms 时才返回。这个 `Readable.from()` 包装的生成器仍卡在那次读取，直到它恢复后才进入 `finally`。因此日志依次是查询开始、请求取消、查询返回、游标关闭、管线以 `AbortError` 结束。这段等待描述的是演示所用的生成器与游标，不同驱动的取消确认要按驱动契约判断。

### 中途失败留下什么：部分输出与发布裁决

若直接写入交付路径，其他进程可能打开一份只写了一半的报表。即使用 `AbortSignal` 取消 `fsPromises.writeFile()`，一部分字节也可能已经落到文件中。这里用 `mkdtemp()` 为 attempt 1 建立独占的临时目录，等文件完整关闭再移到 attempt 路径。代价是失败时要回收这个目录。只供本进程使用、允许丢掉的结果，直接写到临时文件就够了。

本地改名的目标是 `jobs/job-demo-731/attempt-1/report-42.csv.gz`，按 job 和 attempt 区分。Linux 在同一文件系统内原子地执行 `rename`，因此其他进程走目标路径会看到完整就位的文件。目标已存在时会被原子替换，所以把不同 attempt 的路径分开。

文件关闭后，协调者可能还在等目标目录建好，期间也可能收到取消。导出进程用[单写者规则](#%E5%85%B1%E4%BA%AB%E4%B8%8D%E5%8F%98%E9%87%8F%E8%A6%81%E9%80%89%E5%93%AA%E7%A7%8D%E6%89%80%E6%9C%89%E6%9D%83%E8%A7%84%E5%88%99%EF%BC%9F)在取消和提交改名之间做选择。图中的状态属于**本地 attempt**，从 `running` 出发只接受其中一条转移。

~~~mermaid
stateDiagram-v2
    [*] --> running
    running --> publishing: 文件已关闭且目录就绪，提交 rename
    running --> cancelling: 取消先被接受
    publishing --> file_ready: rename 成功，文件就位
    publishing --> publish_failed: rename 失败
    cancelling --> stopped: 在途工作结束并完成清理
~~~

- **先接受取消。** 转到 `cancelling` 后停止取新页并开始清理。查询、压缩和文件写入按各自的方式结束。对照方案还要按[工作线程的停止确认](#worker%20%E4%B8%BA%E4%BB%80%E4%B9%88%E6%94%B6%E4%B8%8D%E5%88%B0%E5%8F%96%E6%B6%88%E6%B6%88%E6%81%AF%EF%BC%9F)处理槽。等文件关闭才能删除临时目录，清理完成才到 `stopped`。
- **先提交改名。** 目标目录准备好后，协调者检查状态、标记 `publishing` 并发出 `rename`。这几个动作在同一段同步代码里完成。随后即使收到取消，本地文件是否就位仍取决于这次 `rename` 的结果。失败时也要清理临时目录。

文件就位后，数据库还要接受这次 attempt 的条件提交，把结果引用附到持久 job 上，用户才有可查的结果。若这次执行已被接管，或者持久作业已经收到取消请求，数据库可以拒绝提交，文件仍需按持久状态处置。条件写见[领取与栅栏一章](#43.%20%E6%80%8E%E6%A0%B7%E9%A2%86%E5%8F%96%E4%BB%BB%E5%8A%A1%EF%BC%8C%E5%B9%B6%E9%98%B2%E6%AD%A2%E6%97%A7%20worker%20%E6%94%B9%E5%86%99%E6%8C%81%E4%B9%85%E7%8A%B6%E6%80%81%EF%BC%9F)。

**崩溃留下的残余。** 取消和普通错误路径上的本地清理，覆盖不了进程崩溃或被强杀：临时目录或已上传的私有对象可能遗留下来。它们要由独立的回收方在持久状态确认安全后删除，删除条件见[任务失败、被取消或 worker 失联后，怎样收尾而不重复也不留孤儿？](#46.%20%E4%BB%BB%E5%8A%A1%E5%A4%B1%E8%B4%A5%E3%80%81%E8%A2%AB%E5%8F%96%E6%B6%88%E6%88%96%20worker%20%E5%A4%B1%E8%81%94%E5%90%8E%EF%BC%8C%E6%80%8E%E6%A0%B7%E6%94%B6%E5%B0%BE%E8%80%8C%E4%B8%8D%E9%87%8D%E5%A4%8D%E4%B9%9F%E4%B8%8D%E7%95%99%E5%AD%A4%E5%84%BF%EF%BC%9F)。如果一次远端写入结果未知，不能因为本地 Promise 被取消就假设远端没有生效，要用专属对象键、幂等标识或服务端状态查询来确认。

> [!example]- 可运行的导出脚本：分页源、gzip、临时目录与发布
> 这个脚本重放 `acct-17` 的报表 42 从读页到本地文件就位的过程，以及查询挂起时的取消清理。合成游标返回 250 行（100、100、50），前面的背压实验另用小阈值观察 `false` / `drain`。产物和本次 attempt 的临时目录都建在同一个临时导出根目录下。持久 job 的条件提交由上文的数据库流程接手。
>
> ~~~javascript
> // 保存为 export-job.cjs，分别运行下面两条命令。
> // node export-job.cjs
> // node export-job.cjs --abort-replay
> const { createWriteStream } = require('node:fs');
> const { mkdtemp, mkdir, rename, rm } = require('node:fs/promises');
> const { Readable } = require('node:stream');
> const { pipeline } = require('node:stream/promises');
> const { createGzip } = require('node:zlib');
> const { tmpdir } = require('node:os');
> const { join } = require('node:path');
>
> const PAGE_SIZE = 100;
> const MAX_PAGES = 12;
>
> function openCursor() {
>   let next = 1;
>   return {
>     async fetchPage() {
>       const rows = [];
>       while (rows.length < PAGE_SIZE && next <= 250) {
>         rows.push({ id: `r${next++}`, account: 'acct-17', value: 1 });
>       }
>       return rows;
>     },
>     async close() { console.error('cursor closed'); },
>   };
> }
>
> function openPendingCursor(controller) {
>   return {
>     fetchPage() {
>       console.error('1 fetchPage started; query pending');
>       setTimeout(() => { console.error('2 abort requested'); controller.abort(); }, 20);
>       return new Promise(resolve =>
>         setTimeout(() => { console.error('3 query returned'); resolve([]); }, 100));
>     },
>     async close() { console.error('4 cursor closed'); },
>   };
> }
>
> function csvCell(value) {
>   const text = String(value);
>   return /[",\r\n]/.test(text) ? '"' + text.replace(/"/g, '""') + '"' : text;
> }
>
> async function* csvLines(makeCursor, signal) {
>   signal.throwIfAborted();
>   const cursor = makeCursor();
>   try {
>     yield 'id,account,value\n';
>     for (let page = 1; page <= MAX_PAGES; page++) {
>       signal.throwIfAborted();
>       const rows = await cursor.fetchPage();
>       signal.throwIfAborted();
>       const isLastPage = rows.length < PAGE_SIZE;
>       if (page === MAX_PAGES && !isLastPage) {
>         throw new Error('page budget exhausted before end of report');
>       }
>       for (const row of rows) yield [row.id, row.account, row.value].map(csvCell).join(',') + '\n';
>       if (isLastPage) return;
>     }
>   } finally {
>     await cursor.close();
>   }
> }
>
> async function runAttempt({ exportRoot, signal, makeCursor }) {
>   const tempDir = await mkdtemp(join(exportRoot, '.tmp-job-demo-731-attempt-1-'));
>   const tempPath = join(tempDir, 'report-42.csv.gz.part');
>   try {
>     await pipeline(
>       Readable.from(csvLines(makeCursor, signal), { objectMode: false }),
>       createGzip(),
>       createWriteStream(tempPath),
>       { signal },
>     );
>     const finalDir = join(exportRoot, 'jobs', 'job-demo-731', 'attempt-1');
>     await mkdir(finalDir, { recursive: true });
>     const finalPath = join(finalDir, 'report-42.csv.gz');
>     // 检查取消和发出改名在同一段同步代码中。
>     signal.throwIfAborted();
>     await rename(tempPath, finalPath);
>     return finalPath;
>   } finally {
>     await rm(tempDir, { recursive: true, force: true });
>   }
> }
>
> async function main() {
>   const abortReplay = process.argv.includes('--abort-replay');
>   const controller = new AbortController();
>   const exportRoot = await mkdtemp(join(tmpdir(), 'exports-'));
>   const makeCursor = abortReplay ? () => openPendingCursor(controller) : openCursor;
>   try {
>     console.log(await runAttempt({ exportRoot, signal: controller.signal, makeCursor }));
>   } catch (error) {
>     console.error('attempt stopped:', error.name);
>     if (!(abortReplay && error.name === 'AbortError')) process.exitCode = 1;
>   }
> }
>
> main();
> ~~~
>
> 正常运行会打印最终路径，`gzip -dc` 读取该路径可得到表头加 250 行数据。`--abort-replay` 会在 stderr 依次记录编号 1–4 的日志和 `attempt stopped: AbortError`，退出码为 0。这个分支清理了 attempt 的临时目录，导出根目录为空。

### 下一步：进程本身要停下时

现在已经能判断一条导出管线还有谁在用游标、压缩器和文件。[下一章](#21.%20%E6%9C%8D%E5%8A%A1%E8%BF%9B%E7%A8%8B%E6%94%B6%E5%88%B0%E5%81%9C%E6%AD%A2%E4%BF%A1%E5%8F%B7%E5%90%8E%EF%BC%8C%E6%80%8E%E6%A0%B7%E6%8E%92%E7%A9%BA%E5%B7%A5%E4%BD%9C%E5%B9%B6%E5%AE%89%E5%85%A8%E9%80%80%E5%87%BA%EF%BC%9F)把问题扩大到整个进程。平台发来 `SIGTERM` 时，导出进程要收尾这次 attempt，API 进程则要排空正在写给客户端的响应，两者都得先挡住各自的新工作。

> [!info]- 来源
> - 持续生产与慢下游导致缓冲增加、管线如何将等待传回生产者：[Node.js Learn, Backpressuring in Streams](https://nodejs.org/learn/modules/backpressuring-in-streams)，The Problem with Data Handling、Lifecycle of .pipe()。章内缓冲阈值对照采用下列版本与合成数据。
> - `write()` 返回 `false` 后停止写入直到 `drain`；`highWaterMark` 是阈值；字节、字符串、对象模式的计量单位：[Node.js v26.13.1, Stream, Buffering](https://nodejs.org/download/release/v26.13.1/docs/api/stream.html#buffering)、[`writable.write()`](https://nodejs.org/download/release/v26.13.1/docs/api/stream.html#writablewritechunk-encoding-callback)、[`'drain'`](https://nodejs.org/download/release/v26.13.1/docs/api/stream.html#event-drain)，2026-11-12 核对。
> - `pipeline()` 的 Promise、`AbortSignal` 销毁流、流 API 不涵盖外部数据库请求：[Node.js v26.13.1, Stream, Promises API](https://nodejs.org/download/release/v26.13.1/docs/api/stream.html#streams-promises-api)，2026-11-12 核对。
> - `Readable.from()` 与对象模式、`'end'`、Transform 输出块数与 `_flush()` 尾块、Writable `'finish'` 与 `'close'`：[Node.js v26.13.1, Stream, `Readable.from()`](https://nodejs.org/download/release/v26.13.1/docs/api/stream.html#streamreadablefromiterable-options)、[`'end'`](https://nodejs.org/download/release/v26.13.1/docs/api/stream.html#event-end)、[`'finish'`](https://nodejs.org/download/release/v26.13.1/docs/api/stream.html#event-finish)、[`'close'`](https://nodejs.org/download/release/v26.13.1/docs/api/stream.html#event-close)、[`_flush()`](https://nodejs.org/download/release/v26.13.1/docs/api/stream.html#transform_flushcallback)，2026-11-12 核对。
> - gzip 是 Transform，异步 zlib 使用内部线程池，结束压缩流才完成 gzip 成员：[Node.js v26.13.1, Zlib](https://nodejs.org/download/release/v26.13.1/docs/api/zlib.html#zlib)、[Threadpool usage](https://nodejs.org/download/release/v26.13.1/docs/api/zlib.html#threadpool-usage-and-performance-considerations)、[Flushing](https://nodejs.org/download/release/v26.13.1/docs/api/zlib.html#flushing)，2026-11-12 核对。
> - `mkdtemp()` 建唯一临时目录；文件写流默认自动关闭；`fs.rm()` 与 `filehandle.sync()`：[Node.js v26.13.1, File system, `fsPromises.mkdtemp()`](https://nodejs.org/download/release/v26.13.1/docs/api/fs.html#fspromisesmkdtempprefix-options)、[`fs.createWriteStream()`](https://nodejs.org/download/release/v26.13.1/docs/api/fs.html#fscreatewritestreampath-options)、[`fs.rm()`](https://nodejs.org/download/release/v26.13.1/docs/api/fs.html#fsrmpath-options-callback)、[`filehandle.sync()`](https://nodejs.org/download/release/v26.13.1/docs/api/fs.html#filehandlesync)，2026-11-12 核对。
> - `fsPromises.writeFile()` 的 `AbortSignal` 只尽力取消内部缓冲，部分数据可能已写入：[Node.js v26.13.0, File system, `fsPromises.writeFile()`](https://nodejs.org/download/release/v26.13.0/docs/api/fs.html#fspromiseswritefilefile-data-options)，2026-11-12 核对，并于 Node.js v26.13.0 单独复现。
> - `fsPromises.rename()` 在 Promise 成功时完成改名；Linux 要求同一文件系统，目标已存在时原子替换：[Node.js v26.13.0, `fsPromises.rename()`](https://nodejs.org/download/release/v26.13.0/docs/api/fs.html#fspromisesrenameoldpath-newpath)、[Linux man-pages, rename(2)](https://man7.org/linux/man-pages/man2/rename.2.html)，2026-11-12 核对。
> - 2026-12-03 核对文件和目录项的持久化要求。[Linux man-pages, fsync(2), Description](https://man7.org/linux/man-pages/man2/fsync.2.html)
> - `Readable.from()` 销毁流时按迭代器结束约定等待生成器。`write-drain.cjs`、`pull-on-demand.cjs`、`export-job.cjs` 于 Node.js v26.13.1 重放。[Node.js v26.13.1, `lib/internal/streams/from.js`](https://github.com/nodejs/node/blob/v26.13.1/lib/internal/streams/from.js#L70-L102)
## 21. 服务进程收到停止信号后，怎样排空工作并安全退出？

[上一章](#20.%20%E6%B5%81%E6%80%8E%E6%A0%B7%E6%8A%8A%E2%80%9C%E6%85%A2%E4%B8%8B%E6%9D%A5%E2%80%9D%E9%80%90%E6%AE%B5%E4%BC%A0%E5%9B%9E%E6%BA%90%E5%A4%B4%EF%BC%8C%E4%B8%AD%E9%80%94%E5%A4%B1%E8%B4%A5%E5%8F%88%E7%95%99%E4%B8%8B%E4%BB%80%E4%B9%88%EF%BC%9F)把一次导出拆成等待查询、压缩、写入和发布几个能观察的阶段。现在部署平台要求整个进程退出，除了等这些阶段收尾，还得先停掉新工作的入口，才有机会把手上的工作减到零。

### 收到 SIGTERM 时，手上有哪两类工作？

报表服务滚动发布时，API 进程和导出进程分别收到 `SIGTERM`，也就是请求终止的信号。两边要收尾的工作不同。

- **API 进程**正给一个 HTTP 客户端发送 `acct-17` 的三行 CSV。它可以继续发完，也可以在请求断开或用尽关停预算时中止生成器。客户端可能只收到一部分。
- **导出进程**持有 `job-demo-731` 的 attempt 1。发起这项作业的 HTTP 请求早已结束，后续由持久 job 记录和队列接手。若时间只够停下这次本地执行，持久作业仍需要有人恢复。

先看 API 进程怎样让现有响应继续、拒绝后来者，再把同一顺序用到导出进程的任务领取和归还。

### 为什么先拒绝新工作，再关连接？

如果进程直接退出，已经写出表头的响应就会被截断。如果只通知负载均衡器摘流量，路由更新前依旧有请求能进来。graceful shutdown (优雅关停) 先停止接受新工作，再排空，也就是给已开始的工作留一段时间完成，超时后转为取消和清理。

1. **先在进程内停止接单。** 在信号回调里同步设置 `draining = true`，请求入口在开始新报表或产生副作用之前检查它。即使新请求走已经建立的 keep-alive (持久连接)，入口也返回 `503` 和 `Connection: close`。
2. **收起外部入口。** 把 readiness (就绪状态) 设为 false，让平台开始摘流量，同时调用 `server.close()` 停止接受新的 TCP 连接。Node.js v19 起也会清理调用时已空闲的连接，正在写的响应仍可继续。
3. **补关新近空闲的连接。** 等在途请求处理函数（handler）都退出后，本例调用 `server.closeIdleConnections()`。第一次扫连接时，有的 keep-alive 连接还在发正文，发完才空闲，补扫可以更早关闭它们。

### HTTP 关闭完成为什么不等于工作结束？

假设客户端主动断开，连接已经没了，handler 却可能还在等刚发出去的数据库查询。因此发起 `server.close()` 后，进程同时等 HTTP 服务器的关闭回调和在途 handler 的完整 Promise。等到 handler 结算，可以知道它已经退出，再按各资源的清理结果决定是否能关闭共享依赖。

进程内的截止时间到了，可以先通知在途任务协作取消，再用 `server.closeAllConnections()` 强关普通 HTTP(S) 连接。这一步放在 `server.close()` 之后，保证已停止接受新连接。WebSocket 或 HTTP/2 由相应的 server 或 session 管理方关闭并确认。平台上的 supervisor (进程监管者) 另行计时，进程内的取消和后续清理都得在它允许的时间内完成。

### 关停代码怎样组织？

回放用可取消的计时器代替每行的数据库等待。表头先发，之后默认每 100 ms 发一行，`--slow` 则每 600 ms 发一行。收到信号后给自然完成留 1 s，正好能比较同一份响应在预算内写完和到期被截断两种结果。

看图时，先顺着最上方的 API 路径走到并行等待。两边都能自然结束时，直接走清理。到期则先发取消，再继续等两边收尾。左侧红线是从进程外部开始的独立计时。

![API 进程同步关闸后分别等连接和应用工作，内部到期只改变收尾方式](../../engineering-foundations/runtime/resources/node-service-shutdown-lifecycle.svg)

代码在关闸后取 `inFlight` 的快照，其中是已接收 handler 的完整 Promise，覆盖流和 `finally`。响应提前关闭时，请求自己的控制器发出取消。若该信号已触发，`AbortError` 或过早关闭可以按预期的中止处理。其他错误由请求失败路径记录。两个关停等待都明确走完后，示例才记录依赖清理。重复的停止信号复用同一个 `shutdownPromise`。

> [!example]- 可运行的关停回放
> ~~~javascript
> // 保存为 shutdown-demo.cjs，分别运行下面两条命令。
> // node shutdown-demo.cjs
> // node shutdown-demo.cjs --slow
> const http = require('node:http');
> const { Readable } = require('node:stream');
> const { pipeline } = require('node:stream/promises');
> const { setTimeout: sleep } = require('node:timers/promises');
>
> const rowDelayMs = process.argv.includes('--slow') ? 600 : 100;
> const rows = ['event-1,acct-17,12', 'event-2,acct-17,8', 'event-3,acct-17,-2'];
> const inFlight = new Set();
> const requestControllers = new Set();
> let draining = false;
> let shutdownPromise;
>
> function track(promise) {
>   inFlight.add(promise);
>   promise.then(() => inFlight.delete(promise), () => inFlight.delete(promise));
>   return promise;
> }
>
> async function* acct17Csv(signal) {
>   try {
>     yield 'id,accountId,amount\n';
>     for (const row of rows) {
>       await sleep(rowDelayMs, undefined, { signal });
>       signal.throwIfAborted();
>       yield row + '\n';
>     }
>   } finally {
>     console.log('report source cleanup complete');
>   }
> }
>
> async function handleRequest(request, response) {
>   if (request.method !== 'GET' || request.url !== '/reports/acct-17.csv') {
>     response.writeHead(404, { Connection: 'close' });
>     response.end('not found');
>     return;
>   }
>
>   const controller = new AbortController();
>   requestControllers.add(controller);
>   const abortOnPrematureClose = () => {
>     if (!response.writableFinished) controller.abort(new Error('client disconnected'));
>   };
>   response.once('close', abortOnPrematureClose);
>
>   try {
>     response.writeHead(200, { 'Content-Type': 'text/csv; charset=utf-8' });
>     await pipeline(
>       Readable.from(acct17Csv(controller.signal), { objectMode: false }),
>       response,
>       { signal: controller.signal },
>     );
>   } catch (error) {
>     const expectedStop = controller.signal.aborted &&
>       (error.name === 'AbortError' || error.code === 'ERR_STREAM_PREMATURE_CLOSE');
>     if (!expectedStop) throw error;
>     console.log('report response stopped:', error.message);
>   } finally {
>     response.off('close', abortOnPrematureClose);
>     requestControllers.delete(controller);
>   }
> }
>
> const server = http.createServer((request, response) => {
>   if (draining) {
>     response.writeHead(503, { Connection: 'close' });
>     response.end('service draining');
>     return;
>   }
>   track(handleRequest(request, response)).catch(error => {
>     console.error('request failed:', error);
>     process.exitCode = 1;
>     if (!response.destroyed) response.destroy(error);
>   });
> });
>
> function markReadiness(ready) {
>   console.log('ready:', ready);
> }
>
> async function closeOwnedResources() {
>   // 本回放没有外部资源；生产在这里逐个等待资源所有者确认释放。
>   console.log('resource cleanup complete');
> }
>
> const listening = new Promise((resolve, reject) => {
>   const onListening = () => { server.off('error', onError); resolve(); };
>   const onError = error => { server.off('listening', onListening); reject(error); };
>   server.once('listening', onListening);
>   server.once('error', onError);
> });
> listening.catch(error => {
>   console.error('server startup failed:', error);
>   process.exitCode = 1;
> });
> server.listen(0, '127.0.0.1', () => {
>   if (!draining) markReadiness(true);
>   console.log('listening:', server.address().port);
> });
>
> function shutdown(signal) {
>   if (shutdownPromise) return shutdownPromise;
>   draining = true;
>   markReadiness(false);
>   console.log('received:', signal);
>
>   const serverClosed = listening.then(() => new Promise((resolve, reject) => {
>     server.close(error => (error ? reject(error) : resolve()));
>   }));
>   const workFinished = Promise.allSettled([...inFlight])
>     .then(() => server.closeIdleConnections());
>
>   const deadline = setTimeout(() => {
>     console.log('deadline: abort in-flight request streams and close HTTP connections');
>     for (const controller of requestControllers) controller.abort(new Error('shutdown deadline'));
>     // 启动时收到信号，也先由 serverClosed 那一路发起 server.close()。
>     listening.then(() => server.closeAllConnections(), () => {});
>   }, 1_000);
>
>   shutdownPromise = (async () => {
>     try {
>       const waits = await Promise.allSettled([serverClosed, workFinished]);
>       const failures = waits.filter(result => result.status === 'rejected');
>       if (failures.length > 0) {
>         for (const failure of failures) console.error('shutdown wait failed:', failure.reason);
>         process.exitCode = 1;
>         return;                       // 无法确认 HTTP 或应用工作已结束：保留依赖
>       }
>       clearTimeout(deadline);
>       try {
>         await closeOwnedResources();
>       } catch (error) {
>         console.error('resource cleanup failed:', error);
>         process.exitCode = 1;
>       }
>     } finally {
>       clearTimeout(deadline);
>     }
>   })();
>   return shutdownPromise;
> }
>
> function onShutdown(signal) {
>   shutdown(signal).catch(error => {
>     console.error('shutdown failed:', error);
>     process.exitCode = 1;
>   });
> }
>
> process.on('SIGTERM', onShutdown);
> process.on('SIGINT', onShutdown);
> ~~~

在 Node.js v26.13.1 上，客户端从日志里的端口请求 `/reports/acct-17.csv`。它在收到第一个响应块（表头）的 `data` 事件时向服务进程发 `SIGTERM`。下面的行发送时间从开始送正文算起，发信号后的等待预算是 1 s。

- **默认模式**每 100 ms 发一行。三行约 300 ms 发完，客户端收到完整的 CSV。生成器清理、HTTP 关闭和资源清理都在 1 s 截止时间前完成，进程以 0 退出。
- **`--slow` 模式**每 600 ms 发一行。第一行约 600 ms 发出，第二行要到约 1,200 ms。客户端收到表头和 `event-1` 后连接中断。服务到期发出取消并关闭连接，生成器执行 `finally`，handler 随后结束，进程以 0 退出。
- **重复信号**时，慢模式下间隔 150 ms 连发两次 `SIGTERM`。两次拿到的是同一个 `shutdownPromise`，流程只走一遍，退出码为 0。

保留客户端 keep-alive，单独去掉回复结束后的补扫做对照。正文仍完整送达，HTTP 持久连接却继续闲置，直到 1 s 的强关分支才关闭。这解释了为什么客户端收到末行和 HTTP 服务器报告关闭可能相差一段时间。

### 各类资源等到什么状态才能关闭？

例子中，应用侧的 `Promise.allSettled([...inFlight])` 是为了等所有 handler 都退出，其中可以有失败的响应。示例只有合成计时器。若 handler 等的是数据库、工作线程或文件，退出前应把收尾结果交给关停协调者。这样，协调者知道何时可以关掉共享依赖。

| 资源或副作用 | 等到什么状态 | 可以做的下一步 |
| --- | --- | --- |
| 监听入口和普通 HTTP(S) 连接 | `server.close()` 的回调报告成功 | 记录 HTTP 已结束，继续等应用工作 |
| 请求内的 CSV 流 | 管线结算，生成器已完成自己的清理（本例为 `finally` 的日志） | 将这个 handler 从在途工作中移除 |
| 数据库游标与连接 | 查询返回或驱动确认取消，游标关闭已完成 | 归还连接，各使用者都确认后再关池 |
| 对照方案的工作线程 | 收到[压缩结束或停止确认](#worker%20%E4%B8%BA%E4%BB%80%E4%B9%88%E6%94%B6%E4%B8%8D%E5%88%B0%E5%8F%96%E6%B6%88%E6%B6%88%E6%81%AF%EF%BC%9F)，或已观察到线程退出并按失败处理 | 按工作线程协议归还或补充一个槽 |
| 写入和本地发布 | 在途写入收尾且文件关闭。若已提交改名，还需取得改名结果 | 按[管线和发布的完成信号](#%E4%B8%AD%E9%80%94%E5%A4%B1%E8%B4%A5%E7%95%99%E4%B8%8B%E4%BB%80%E4%B9%88%EF%BC%9A%E9%83%A8%E5%88%86%E8%BE%93%E5%87%BA%E4%B8%8E%E5%8F%91%E5%B8%83%E8%A3%81%E5%86%B3)处理路径和清理 |

若 HTTP 关闭失败，或仍有资源的使用状态未知，按失败路径保留仍可能被占用的依赖并记录原因。已完成的响应是否成功和进程能否安全释放资源需要分别判断。

### 持久作业在关停中怎样处理？

导出进程也先关入口，让队列消费者停止领取新 job。broker (消息代理) 已送来但还没开始处理的投递，可以按队列契约退回，或随消费者连接关闭交还给 broker。接下来只处理手上的 attempt 1。

- **能在预算内做完，就做完。** 读完剩余页、压缩、写出、发布，由协调者按 attempt 条件提交结果，再确认这条消息。
- **做不完，就交给恢复流程。** 协调者停止取新页，让默认 gzip 管线、在途查询和写入各自收尾。若用了对照方案，再等工作线程的停止或收尾确认。本地资源清理后，保留未确认的投递，让恢复流程接手这次 attempt。

成功路径要等数据库提交结果后才发 acknowledgement (确认，ACK)。做不完时，队列按未确认投递的规则处理消息，作业能否接管仍由持久状态和租约决定。领取和接管见[租约与栅栏](#43.%20%E6%80%8E%E6%A0%B7%E9%A2%86%E5%8F%96%E4%BB%BB%E5%8A%A1%EF%BC%8C%E5%B9%B6%E9%98%B2%E6%AD%A2%E6%97%A7%20worker%20%E6%94%B9%E5%86%99%E6%8C%81%E4%B9%85%E7%8A%B6%E6%80%81%EF%BC%9F)，何时允许确认见[消费者确认与业务完成](#44.%20%E5%8F%91%E5%B8%83%E7%A1%AE%E8%AE%A4%E3%80%81%E6%B6%88%E8%B4%B9%E8%80%85%E7%A1%AE%E8%AE%A4%E5%92%8C%E4%B8%9A%E5%8A%A1%E5%AE%8C%E6%88%90%E5%90%84%E8%AF%81%E6%98%8E%E4%BB%80%E4%B9%88%EF%BC%9F)。

若此时临时文件已经关闭，沿[流一章的发布裁决](#%E4%B8%AD%E9%80%94%E5%A4%B1%E8%B4%A5%E7%95%99%E4%B8%8B%E4%BB%80%E4%B9%88%EF%BC%9A%E9%83%A8%E5%88%86%E8%BE%93%E5%87%BA%E4%B8%8E%E5%8F%91%E5%B8%83%E8%A3%81%E5%86%B3)处理取消和改名。假如监管者在 `rename` 提交后、协调者得到结果前强杀进程，恢复时要把该 attempt 的专属路径和持久状态对照，查明需要接着提交还是清理。

### 内部截止时间与外部硬截止怎样分工？

回放中的 1 s 是从自然排空转向协作取消的时间。外部硬截止限制整个退出过程。

- 根据实测清理时长，把内部截止设在外部硬截止之前。两者之间留给查询结束、工作线程停下、文件关闭和资源池释放。
- 内部计时器依赖事件循环；同步代码长时间阻塞时，它也不能准时触发（见[事件循环一章](#%E9%95%BF%E5%90%8C%E6%AD%A5%E5%9B%9E%E8%B0%83%E5%AF%B9%E8%AE%A1%E6%97%B6%E5%99%A8%E5%81%9A%E4%BA%86%E4%BB%80%E4%B9%88%EF%BC%9F)）。
- supervisor 到硬截止后可以用 `SIGKILL` 等方式强停进程。若仍有未查明的写入结果，由持久作业的恢复流程接手。

在支持这些信号的 POSIX 系统上，注册 `SIGTERM` 或 `SIGINT` 监听器会移除 Node 对相应信号的默认退出行为，应用要自己走完关停流程。几条实现规则：

- 不要在清理之前直接调用 `process.exit()`；用 `process.exitCode` 记录失败，让已关闭的 handle 自然结束进程。
- 截止时间计时器保持引用（不调用 `unref()`），避免事件循环空闲时进程在它触发之前就退出。
- 不响应取消的请求仍持有数据库连接时，等待会继续；不能为了按时退出而提前关闭仍在使用的依赖，宁可交给外部硬截止。

PM2、Kubernetes、ECS 各自发什么信号、默认等多久，以及平台怎样先摘流量再停进程，见[服务该跑在哪种运行时上，平台怎样启动、探测和停止它？](#58.%20%E6%9C%8D%E5%8A%A1%E8%AF%A5%E8%B7%91%E5%9C%A8%E5%93%AA%E7%A7%8D%E8%BF%90%E8%A1%8C%E6%97%B6%E4%B8%8A%EF%BC%8C%E5%B9%B3%E5%8F%B0%E6%80%8E%E6%A0%B7%E5%90%AF%E5%8A%A8%E3%80%81%E6%8E%A2%E6%B5%8B%E5%92%8C%E5%81%9C%E6%AD%A2%E5%AE%83%EF%BC%9F)。

### 本主线的产出：一个能被安全停止的进程

沿着 `job-demo-731`，已经能在一台机器上判断谁执行、谁在等、资源何时可以归还。当服务跑成多个副本，每个进程都要算上自己的连接和计算槽，进程内的协调者也各自只管自己的状态。主线三从多个进程共同修改的一份数据接手。比如两个请求争同一件库存，数据库怎样在写入时直接裁决，见[两个请求怎样只预留一次库存](#22.%20%E4%B8%A4%E4%B8%AA%E8%AF%B7%E6%B1%82%E4%BA%89%E5%A4%BA%E6%9C%80%E5%90%8E%E4%B8%80%E4%BB%B6%E5%BA%93%E5%AD%98%E6%97%B6%EF%BC%8C%E6%80%8E%E6%A0%B7%E4%BF%9D%E8%AF%81%E5%8F%AA%E9%A2%84%E7%95%99%E4%B8%80%E6%AC%A1%EF%BC%9F)。

> [!info]- 来源
> - `server.close()` 停止接受新连接，并自 Node.js v19 起关闭调用时的空闲连接；`server.closeIdleConnections()`：[Node.js v26.13.1, HTTP, `server.close()`](https://nodejs.org/download/release/v26.13.1/docs/api/http.html#serverclosecallback)、[`server.closeIdleConnections()`](https://nodejs.org/download/release/v26.13.1/docs/api/http.html#servercloseidleconnections)，2026-11-12 核对。
> - `server.closeAllConnections()` 关闭现有 HTTP(S) 连接，应在 `server.close()` 之后调用；不负责 WebSocket 等其他协议，HTTP/2 由自己的 session 收尾：[Node.js v26.13.1, HTTP, `server.closeAllConnections()`](https://nodejs.org/download/release/v26.13.1/docs/api/http.html#servercloseallconnections)，2026-11-12 核对。
> - 注册 `SIGTERM` / `SIGINT` 监听器会移除默认处理：[Node.js v26.13.1, Process, Signal events](https://nodejs.org/download/release/v26.13.1/docs/api/process.html#signal-events)，2026-11-12 核对。
> - 活动的 `Timeout` 默认保持事件循环运行，`unref()` 后进程可能先退出：[Node.js v26.13.1, Timers, `timeout.unref()`](https://nodejs.org/download/release/v26.13.1/docs/api/timers.html#timeoutunref)，2026-11-12 核对。
> - 带 `AbortSignal` 的 `pipeline()` 销毁管线流并以 `AbortError` 结束，只有接收该 signal 的操作才会协作取消：[Node.js v26.13.1, Stream, Promises API](https://nodejs.org/download/release/v26.13.1/docs/api/stream.html#streams-promises-api)，2026-11-12 核对。
> - 2026-12-03 核对初次关闭空闲连接与响应完成后进入 keep-alive 的两条路径，并于 Node.js v26.13.1 重放默认、`--slow`、重复信号和去掉补扫的对照。[Node.js v26.13.1, `lib/_http_server.js` (`httpServerPreClose`、`resOnFinish`)](https://github.com/nodejs/node/blob/v26.13.1/lib/_http_server.js)
## 22. 两个请求争夺最后一件库存时，怎样保证只预留一次？

进程内的锁只能约束一个服务进程。两个服务副本同时处理预留请求，共用的数据库才有机会裁决谁拿到最后一件库存。还有一个问题：如果这两个请求只是同一操作的两次尝试，后到的请求应该读回同一条预留记录。下面先让两个独立操作争库存，再把请求 B 换成 A 的重试，分别验证这两条规则。

### 案例：最后一件 SKU-7

写入路径沿用一个合成的库存案例。调用方每次要预留一件，API 要决定该扣库存、返回已有的预留，还是拒绝这次请求。

| 标识 | 含义 |
|---|---|
| `acct-17`、`user-17` | 预留所属的账户，以及发起请求的 principal (主体，即已认证的调用者) |
| `SKU-7`，`available = 1` | 要预留的商品，只剩一件；后文有一个变体把初值改成 2 |
| `reserve-demo-208` | 客户端为这次预留生成的 idempotency key (幂等键)，重试时保持不变 |
| 请求 A、B | A 是首次尝试；B 可能是同一请求的并发重放，也可能是别的操作 |

数据库要同时守住两条规则：

1. 一件可用库存只能兑现一次预留。即使最后的库存数合法，多发一份成功回执也算超卖。
2. 同一账户、同一主体、同一幂等键（合起来称作用域键）最多提交一条预留记录。

本章的库存事务用 **PostgreSQL 18、Read Committed (读已提交)**。普通查询按查询开始时的 snapshot (快照) 读取别人已提交的修改，同时也能读自己的修改。换库时需要核对的行为见 [InnoDB 支线](#26.%20InnoDB%20%E6%80%8E%E6%A0%B7%E7%94%A8%E7%B4%A2%E5%BC%95%E8%AE%B0%E5%BD%95%E3%80%81%E6%97%A7%E7%89%88%E6%9C%AC%E5%92%8C%E6%97%A5%E5%BF%97%E5%A4%84%E7%90%86%E5%90%8C%E4%B8%80%E7%AC%94%E5%BA%93%E5%AD%98%E4%BA%8B%E5%8A%A1%EF%BC%9F)。

### 先读后写为什么会超卖？

设想 A、B 是幂等键不同的两个操作。它们各自先执行 `SELECT available`，都读到 1，于是在应用里算出 `1 - 1 = 0`，再分别执行 `SET available = 0`，插入自己的预留记录并提交。两份预留都成功了，库存列却仍是合法的 0。

第二个请求写入时，早先读到的库存已经过时。可以先用 `SELECT ... FOR UPDATE` 锁住库存行，再在同一事务里判断并写入，适合还要用库存值做其他决策的流程。本例只须判断能否扣减，所以把检查直接放进 `UPDATE ... WHERE available > 0`。并发请求仍在同一行上排队，应用少发一次查询。

### 两张表各守住什么？

~~~sql
CREATE TABLE inventory (
    sku TEXT PRIMARY KEY,
    available INTEGER NOT NULL CHECK (available >= 0)
);

CREATE TABLE reservations (
    account_id TEXT NOT NULL,
    principal_id TEXT NOT NULL,
    idempotency_key TEXT NOT NULL,
    request_fingerprint TEXT NOT NULL,
    sku TEXT NOT NULL REFERENCES inventory(sku),
    status TEXT NOT NULL CHECK (status IN ('reserved', 'cancelled')),
    PRIMARY KEY (account_id, principal_id, idempotency_key)
);

INSERT INTO inventory VALUES ('SKU-7', 1);
~~~

- `inventory.sku` 是主键，每个 SKU 只有一行，所以下文的条件 `UPDATE` 最多命中一行。
- `available` 必须同时有值且非负，分别交给 [`NOT NULL` 和 `CHECK`](#%E6%AF%8F%E7%B1%BB%E7%BA%A6%E6%9D%9F%E5%AE%88%E4%BD%8F%E4%BB%80%E4%B9%88%EF%BC%8C%E5%AE%88%E4%B8%8D%E4%BD%8F%E4%BB%80%E4%B9%88%EF%BC%9F)。
- `reservations` 的复合主键就是作用域键，同一作用域键最多一行。
- 外键让预留只能指向存在的 SKU。

这些约束对所有写入方生效，不依赖每段应用代码都记得检查。每类约束的盲区、检查时机和它们自动建立的索引，见[约束守住哪些规则，索引又怎样服务读取？](#23.%20%E7%BA%A6%E6%9D%9F%E5%AE%88%E4%BD%8F%E5%93%AA%E4%BA%9B%E8%A7%84%E5%88%99%EF%BC%8C%E7%B4%A2%E5%BC%95%E5%8F%88%E6%80%8E%E6%A0%B7%E6%9C%8D%E5%8A%A1%E8%AF%BB%E5%8F%96%EF%BC%9F)。

### 同一操作怎样被认出来？

仅凭账户、SKU 和数量去查旧记录，服务分不出“上一单没收到响应”和“用户想再预留一件”。有两件库存时，把前者当新操作会扣两件，把后者当重试则会吞掉合法预留。若业务天然有“一笔订单只预留一次”这样的稳定 ID，可直接用它识别操作。这里允许多次独立预留，由客户端为每次意图分配幂等键。服务保存 request fingerprint (请求指纹)，即规范化后业务参数的稳定摘要。

预留、导出、webhook 和 AI 运行都用稳定的操作身份与指纹裁决重复提交。本地效果与去重证据原子提交，同一请求的重放沿用已登记的操作。键的作用域、指纹的字段和重放回执由各端点约定，见[导出任务的幂等键契约](#%E6%96%B9%E6%B3%95%E5%B9%82%E7%AD%89%E5%92%8C%E5%B9%82%E7%AD%89%E9%94%AE%E6%9C%89%E4%BB%80%E4%B9%88%E4%B8%8D%E5%90%8C%EF%BC%9F)、[webhook 的持久去重](#%E4%B8%BA%E4%BB%80%E4%B9%88%E9%AA%8C%E7%AD%BE%E4%B9%8B%E5%90%8E%EF%BC%8C%E8%BF%98%E8%A6%81%E6%8C%81%E4%B9%85%E5%8E%BB%E9%87%8D%E5%86%8D%E5%BA%94%E7%AD%94%EF%BC%9F)和 [AI 运行的受理契约](../../ai-engineering/runs/accepting-queuing-and-claiming-runs.md#%E5%AE%A2%E6%88%B7%E7%9A%84%E6%8F%90%E4%BA%A4%E6%80%8E%E6%A0%B7%E5%8F%98%E6%88%90%E5%94%AF%E4%B8%80%E7%9A%84%20%60runId%60%EF%BC%9F)。

1. **库存预留端点的作用域键是 `(账户, 主体, 幂等键)`。** 键只在这个范围内唯一。别的主体即使猜到同一个键字符串，也落在另一个作用域里，读不到这里的结果。
2. **指纹由预留参数计算。** 用 `fingerprint-A` 表示“预留一件 `SKU-7`”这组参数的指纹。重试发送相同参数会算出同一指纹。
3. **只有成功提交才占用键。** 预留记录与库存扣减一起提交；库存不足时整笔回滚，不留下记录，也就不占键。
4. **同键同指纹返回该记录的当前状态。** 记录之后被取消，重放就返回 `cancelled`，不会重新扣库存，也不会把它“复活”。取消不释放这个作用域键。
5. **读到同键异指纹的记录就返回冲突。** 这条记录已经占用了键，重放必须沿用当时的参数。

重放承诺的是同一条业务记录及其效果。返回的状态码、时间戳和响应内容可以随着记录的状态变化。库存不足的尝试没有留下记录，因此补货后同一个 POST 可以成功；并发时也可能暂时查不到另一笔尝试的记录，见[同一个键换了 SKU，为什么没有冲突？](#%E5%90%8C%E4%B8%80%E4%B8%AA%E9%94%AE%E6%8D%A2%E4%BA%86%20SKU%EF%BC%8C%E4%B8%BA%E4%BB%80%E4%B9%88%E6%B2%A1%E6%9C%89%E5%86%B2%E7%AA%81%EF%BC%9F)。

重放需要服务在承诺的窗口内保留记录。窗口过后怎样处理旧键，见[写请求超时后，怎样查清结果并安全重试？](#40.%20%E5%86%99%E8%AF%B7%E6%B1%82%E8%B6%85%E6%97%B6%E5%90%8E%EF%BC%8C%E6%80%8E%E6%A0%B7%E6%9F%A5%E6%B8%85%E7%BB%93%E6%9E%9C%E5%B9%B6%E5%AE%89%E5%85%A8%E9%87%8D%E8%AF%95%EF%BC%9F)。这里在 API 内用操作键给 POST 去重。哪些 HTTP 方法自身有幂等语义，见[一次 HTTP 请求怎样从浏览器到达服务，又带回什么？](#33.%20%E4%B8%80%E6%AC%A1%20HTTP%20%E8%AF%B7%E6%B1%82%E6%80%8E%E6%A0%B7%E4%BB%8E%E6%B5%8F%E8%A7%88%E5%99%A8%E5%88%B0%E8%BE%BE%E6%9C%8D%E5%8A%A1%EF%BC%8C%E5%8F%88%E5%B8%A6%E5%9B%9E%E4%BB%80%E4%B9%88%EF%BC%9F)。

### 一次预留怎样执行？

先看两张表各回答什么。`inventory` 的条件扣减回答“这次写还能不能拿到库存”，`reservations` 的唯一键和指纹回答“这个操作有没有做过”。下图从预查走到这两个判断。预查未命中才尝试写，两步都成功才提交；扣减零行或撞上作用域键时，先撤销这次尝试，再查有没有已提交的操作记录。

~~~mermaid
%%{init: {"flowchart": {"wrappingWidth": 360}}}%%
flowchart TD
    A["重新授权：user-17 能为 acct-17 预留<br/>规范化参数，计算请求指纹"] --> P
    P{{"预查作用域键（快路径）"}}
    P -- 同指纹 --> RS["返回记录当前状态<br/>reserved 或 cancelled"]
    P -- 异指纹 --> CF["幂等键冲突"]
    P -- "未命中：只说明快照里<br/>没有已提交记录" --> U
    U{{"BEGIN READ COMMITTED<br/>条件 UPDATE 库存，返回几行？"}}
    U -- 多于 1 行 --> BUG["整笔回滚并报告缺陷<br/>每个 SKU 应只有一行"]
    U -- 恰好 1 行 --> I{{"INSERT 预留记录"}}
    I -- 成功 --> C["COMMIT 成功<br/>扣减与记录一起生效"]
    U -- "0 行：SKU 不存在或已售罄" --> RB
    I -- 撞上复合主键 --> RB
    RB["整笔 ROLLBACK"] --> Q{{"新事务按作用域键回查"}}
    Q -- 同指纹 --> RS
    Q -- 异指纹 --> CF
    Q -- "没有已提交记录，且扣减零行" --> F["本次扣减失败（不存在或售罄）"]
~~~

API 先确认当前主体 `user-17` 有权为 `acct-17` 预留，再规范化参数、计算指纹，然后查一次已有记录。

~~~sql
SELECT request_fingerprint, sku, status
FROM reservations
WHERE account_id = $1 AND principal_id = $2 AND idempotency_key = $3;
-- $1 = acct-17，$2 = user-17，$3 = reserve-demo-208
~~~

`$1`、`$2` 是 PostgreSQL 的位置参数，由驱动**按每条语句分别绑定**，编号不跨语句共享；下文每条 SQL 的注释只写它自己的绑定。

预查命中就能核对指纹并返回。没命中只说明这条语句的快照里没有记录。此时另一次尝试可能正在写入，真正的裁决还要靠条件扣减和唯一约束。

预查未命中时，服务按下面的顺序发语句。应用看 `UPDATE` 的返回行数决定是否发 `INSERT`，并且只在插入成功后发 `COMMIT`。

~~~sql
BEGIN ISOLATION LEVEL READ COMMITTED;

UPDATE inventory
SET available = available - 1
WHERE sku = $1 AND available > 0
RETURNING available;
-- $1 = SKU-7。恰好返回一行才继续；返回零行则 ROLLBACK，不执行 INSERT。

INSERT INTO reservations
    (account_id, principal_id, idempotency_key, request_fingerprint, sku, status)
VALUES ($1, $2, $3, $4, $5, 'reserved');
-- $1 = acct-17，$2 = user-17，$3 = reserve-demo-208，$4 = fingerprint-A，$5 = SKU-7

COMMIT;
~~~

`RETURNING` 只返回实际被更新的行，值是更新后的新值。库存从 1 扣到 0 时，它返回**一行，值为 0**；“返回零行”才表示没有可扣的库存。

### 条件 UPDATE 怎样让并发请求排队？

条件 `UPDATE` 的返回行数就是业务判断。恰好 1 行表示本事务已扣减，接着写预留记录；0 行表示 SKU 不存在或库存已为 0，去回查操作记录；多于 1 行违反“每个 SKU 一行”的前提，整笔回滚并报告缺陷。

现在让 B 成为 A 的并发重试。它们带同一作用域键和 `fingerprint-A`，B 预查时 A 还没提交。看图中 A 先拿到 `SKU-7` 的 row lock (行锁) 后，B 要等到什么时候才能判断库存。

![SKU-7 的已提交库存、A 的事务内版本、B 的行锁等待与重检](../../engineering-foundations/data/resources/database-fundamentals-inventory-row-lock.svg)

*A 未提交的 0 和预留记录对别人不可见；B 在行锁上等待，A 结束后按结果重检条件。*

1. A 的 `UPDATE` 把库存改成 0，并持有这一行的锁。这个 0 只在 A 的事务内可见，A 插入的预留记录也一样。
2. B 的 `UPDATE` 找到同一行，发现它正被 A 修改，于是等待。
3. A 提交，库存 0 与 `reserve-demo-208` 记录同时对外可见。
4. B 醒来后，PostgreSQL 在 Read Committed 下对**最新提交的行版本**重新求值 `WHERE available > 0`。条件为假，B 的 `UPDATE` 返回零行，B 不执行 `INSERT`。

如果 A 不是提交而是回滚，它的扣减和记录一起撤销。B 重检的是原值 1，条件成立，B 扣减、写记录并成为唯一的提交者。所以行锁释放本身不说明前一个请求成功了，结果取决于它最终提交还是回滚。

等锁后重检让扣减以当时可扣的库存为准。B 拿到零行后还没有 API 层的结论：它可能是在重试已经做过的操作。若改用 [Repeatable Read (可重复读)](#%E5%BF%AB%E7%85%A7%E4%BB%8E%E4%BB%80%E4%B9%88%E6%97%B6%E5%80%99%E5%BC%80%E5%A7%8B%EF%BC%9F)，B 在旧快照上尝试修改同一行会收到序列化失败，需要整笔重试。

### 零行或唯一冲突之后怎样下结论？

零行只说明这次没扣成，也可能是当前操作早已扣过最后一件。插入撞上 `reservations_pkey` 则说明作用域键已有记录。这两条路径都需要先清理本次事务，再读已提交的结果。

1. **整笔回滚。** 若先扣成、后撞键，回滚必须撤销之前的扣减。在 PostgreSQL 中，发生唯一冲突后原事务也不能继续执行普通查询，见[约束失败后的事务状态](#%E7%BA%A6%E6%9D%9F%E4%BD%95%E6%97%B6%E6%A3%80%E6%9F%A5%EF%BC%8C%E5%A4%B1%E8%B4%A5%E5%90%8E%E4%BA%8B%E5%8A%A1%E9%87%8C%E8%BF%98%E5%89%A9%E4%BB%80%E4%B9%88%EF%BC%9F)。
2. **开新事务按作用域键回查。** 这次查询能读到它开始前已提交的记录。

~~~sql
ROLLBACK;

BEGIN ISOLATION LEVEL READ COMMITTED;
SELECT request_fingerprint, sku, status
FROM reservations
WHERE account_id = $1 AND principal_id = $2 AND idempotency_key = $3;
-- $1 = acct-17，$2 = user-17，$3 = reserve-demo-208
COMMIT;
~~~

找到记录后，同指纹就返回其当前状态，异指纹就返回冲突。上一节的 B 能读到 A 的 `reserved` 记录。如果 B 原本是另一个键，回查可能为空，就按自己的扣减零行报告库存不足。此时仍可能有另一笔事务稍后提交同键记录。如果回查是因唯一冲突触发的，在约定的重放窗口内应该能查到那条胜出的记录。

> [!warning] `ON CONFLICT DO NOTHING` 插入零行，也要用新快照去读胜者
> 有些写法用 `INSERT ... ON CONFLICT DO NOTHING RETURNING ...` 代替捕获唯一冲突异常。PostgreSQL 文档明确指出：Read Committed 下，这条语句可能因为另一个事务的结果而放弃插入，而那个结果对本语句的快照并不可见。所以“插入了零行”不等于“本语句已经看见了胜者”，胜者要用后续语句的新快照去读。在本例里，`INSERT` 之前已经扣过库存，插入零行时仍要整笔回滚，再按上面的步骤回查。

### 库存还有余量时，谁挡住重复的同一操作？

上面的时序里，B 在库存这一关就失败了，唯一约束没有出场。为了单独观察唯一约束，把 `SKU-7` 的初始库存**只改成 2**，A、B 仍是完全相同的请求：同账户、主体、SKU、幂等键和 `fingerprint-A`。

![初始库存为 2 时，同一请求的 B 临时扣减后撞上唯一键并整笔回滚](../../engineering-foundations/data/resources/database-fundamentals-idempotency-unique-conflict.svg)

*B 在事务内把库存扣到 0，插入时撞上复合主键；整笔回滚后库存回到 1，A 的记录不变。*

1. A 把库存从 2 扣到 1，写入预留记录并提交。
2. B 等到行锁后在新值 1 上重检，条件仍成立，于是在自己的事务里把库存从 1 扣到 0。
3. B 插入同一作用域键，复合主键拒绝第二条记录。
4. B 整笔回滚：库存恢复为已提交的 1，A 的记录还在。新事务回查读到同键同指纹的 A 记录，API 返回它的当前状态。

**不能只撤销 `INSERT`。** 例如用 savepoint 只回滚插入、再照常 `COMMIT`，B 的临时扣减就会留在库里：一次重放凭空多扣了一件库存。

这个单 SKU 时序里，两个 `UPDATE` 先在库存行锁上串行化；B 走到 `INSERT` 时 A 已经提交，所以唯一冲突立刻判定。换一种写法，比如先插记录再扣库存，B 的唯一性检查可能遇到 A 尚未提交的同键行；这时 B 会等 A 结束，A 提交则报冲突，A 回滚则 B 插入成功。两种顺序下，安全性都来自原子事务、复合主键和整笔回滚，而不是“预查时没有记录”。

### 同一个键换了 SKU，为什么没有冲突？

这次 B 保留 `reserve-demo-208`，把请求参数改成无货的 `SKU-8`，因此指纹与 A 不同。A 仍在预留有货的 `SKU-7`，尚未提交。两次扣减针对不同库存行，B 能走多远就看它会不会触发下一道作用域键的约束。

| 时点 | A：`SKU-7` | B：`SKU-8`，复用同一键 | 结果 |
|---|---|---|---|
| A 尚未提交 | 事务内 1 → 0，记录未提交 | 预查看不到任何记录 | 预查无法判断 A 的状态 |
| B 扣减 | 仍持有 `SKU-7` 行锁 | `SKU-8` 库存为 0，`UPDATE` 返回零行 | B 没碰 `SKU-7`，也没执行 `INSERT` |
| B 回查 | 记录仍未提交 | 新事务仍看不到记录 | B 返回“无库存”；A 随后照常提交 |

B 没有走到 `INSERT`，从未占用这个键，所以既不会等 A，也不会被判为参数冲突。之后 B 若用同一个键再提交一次 `SKU-8` 的请求，预查就会看到 A 的 `SKU-7` 记录，因指纹不同返回冲突。反过来，如果 `SKU-8` 有货，B 会走到 `INSERT`，在唯一性检查处等待 A：A 提交则 B 撞键，A 回滚则 B 成功。

复合主键只在写入 `reservations` 时裁决。若产品允许用原键在补货后再试，只保存成功记录就够了。若要求在检查库存前就认定该键对应的请求，连缺货结果也要重放，可以先提交一条带指纹的“处理中”记录，再按同一个键记录终态。多出的一次提交也留下了一个故障窗口，占键后崩溃时需要恢复处理中记录。

### 响应丢失时，记录怎样认出原操作？

一次 POST 超时只说明客户端没收到响应。它分不清请求没到、事务回滚、事务仍在执行，还是已经提交但响应丢在了路上。设想最后一种：数据库已同时保存 `SKU-7.available = 0` 和作用域键为 `(acct-17, user-17, reserve-demo-208)`、指纹为 `fingerprint-A` 的预留记录，客户端却处在 unknown outcome (未知结果)。

![浏览器、API 与 PostgreSQL 之间的提交、响应丢失与原 POST 重放](../../engineering-foundations/data/resources/database-fundamentals-response-loss-replay.svg)

*提交后响应丢失；客户端用同一键、同一参数重放原 POST，API 读出已有记录而不再扣减。*

客户端重放原 POST，带同一个键和原参数。API 重新授权，按作用域键读记录并核对指纹，返回这条预留的当前状态。能做到这一点有一个前提：**库存扣减和预留记录在同一个事务里提交。** 如果扣减先提交、记录随后另写，进程可能恰好在两步之间崩溃。这时重试找不到记录，库存却已被扣走：没补货时会误报“无库存”，补了货还会再扣一次。

客户端何时重放、查不到记录时为什么不能判定失败、只读查询为什么不能悄悄启动原操作、重放窗口怎样定，属于请求协议，权威在[写请求超时后，怎样查清结果并安全重试？](#40.%20%E5%86%99%E8%AF%B7%E6%B1%82%E8%B6%85%E6%97%B6%E5%90%8E%EF%BC%8C%E6%80%8E%E6%A0%B7%E6%9F%A5%E6%B8%85%E7%BB%93%E6%9E%9C%E5%B9%B6%E5%AE%89%E5%85%A8%E9%87%8D%E8%AF%95%EF%BC%9F)。

扣减和预留能一起提交，是因为两者都在同一数据库。发消息这样的外部效果要另行交接，见[事务管不到哪些副作用？](#%E4%BA%8B%E5%8A%A1%E7%AE%A1%E4%B8%8D%E5%88%B0%E5%93%AA%E4%BA%9B%E5%89%AF%E4%BD%9C%E7%94%A8%EF%BC%9F)。

### 换到抽奖：两条唯一约束怎样分别裁决？

抽奖也可用条件写扣减奖品，参与记录则回答“这个人是否已经参加过”。即使换一个幂等键，每人也只能参加一次。再加上参与记录自身的 ID，写入会遇到两条不同的唯一约束。本例只展开两种冲突怎样判别。

公开只读的 `GET /draws/{campaignId}` 返回活动规则、时间和状态；已认证的参与者用 `POST /draws/{campaignId}/entries` 报名。参与表这样建：

~~~sql
CREATE TABLE draw_entries (
    entry_id TEXT PRIMARY KEY,
    campaign_id TEXT NOT NULL,
    principal_id TEXT NOT NULL,
    idempotency_key TEXT NOT NULL,
    request_fingerprint TEXT NOT NULL,
    outcome TEXT NOT NULL CHECK (outcome IN ('won', 'no-prize')),
    CONSTRAINT draw_entries_one_per_principal UNIQUE (campaign_id, principal_id)
);
~~~

`UNIQUE (campaign_id, principal_id)` 让同一个人换了键并发报名，也只能留下一条参与记录。按活动和主体可以查出唯一的一行，在这一行上对比幂等键和指纹，才能区分原操作重放与换键报名。

处理顺序：

1. 先验证当前主体的权限，再按活动和主体查已有参与记录。读到记录就核对幂等键和指纹：同键同指纹返回已保存的抽取结果和领奖状态，即使活动已关闭；同键异指纹返回键冲突；换键则返回“已经参与”。
2. 查不到时，才检查活动是否开放（关闭则返回明确的 `campaign-closed`）和参与资格，再在事务里写参与记录。
3. 插入遇到唯一冲突时，先整笔回滚。

两种冲突在 PostgreSQL 里都返回错误码 SQLSTATE `23505`。应用要用错误诊断中的约束名判断是哪条约束拒绝了写入。

| 冲突的约束 | 含义 | 处理 |
|---|---|---|
| `draw_entries_one_per_principal` | 这个人已有参与记录 | 新事务按活动和主体回查，复用预查时对键和指纹的判断 |
| `draw_entries_pkey`（`entry_id`） | 生成的参与 ID 撞了，例如 ID 生成器出错 | 与重放无关，不走回查；按内部错误处理或换新 ID 重试 |

这样换键重试不会被当成同一次抽奖，并发的同键重放又能取回已提交的结果。库存例里 `reservations` 只有一条唯一约束（主键即作用域键），同样应确认冲突来自 `reservations_pkey` 再进入回查。

抽奖还要事先定义“报名已接受但奖品已发完”算什么。本例把它定义为已完成的未中奖结果：同一事务保存参与记录和权威的 `no-prize`，之后同键重放仍取回它，不会重抽。若活动改为“奖品不足就拒绝报名”，那次尝试就不保存结果、不占键，两种语义只能选一种。有限奖品的扣减、参与记录、中奖结果和待领取状态必须同事务提交；随机性与审计要符合活动承诺；统计事件不能决定资格或中奖结果。操作记录同样要在重放窗口内保留。

结果读取与领奖是独立的受权接口：`GET /draws/{campaignId}/entries/{entryId}` 只向结果所有者返回本人结果与领取状态；`POST /prizes/{prizeId}/claims` 再验证中奖记录的所有者，只收集履约需要的资料。活动管理接口的权限要比公开读取和本人参与更严。

> [!info] SQL 方言边界（核对于 2026-11-11）
> - 参数语法：PostgreSQL 用 `$1`、`$2`；SQLite 另有 `?`、`?NNN` 和命名参数，需按方言转换。
> - 失败后的事务范围：PostgreSQL 报错使整个事务进入失败状态；SQLite 默认的 ABORT 策略和 InnoDB 的重复键错误都只撤销失败语句，之前的扣减仍在事务里，所以“整笔回滚”必须由应用显式执行，见[约束何时检查](#%E7%BA%A6%E6%9D%9F%E4%BD%95%E6%97%B6%E6%A3%80%E6%9F%A5%EF%BC%8C%E5%A4%B1%E8%B4%A5%E5%90%8E%E4%BA%8B%E5%8A%A1%E9%87%8C%E8%BF%98%E5%89%A9%E4%BB%80%E4%B9%88%EF%BC%9F)。
> - SQLite 对照表：外键默认关闭，每条连接都要启用；普通表的类型声明不等同 PostgreSQL 的强类型，可用 SQLite 3.37 起的 `STRICT` 表或额外检查。

### 条件写与唯一裁决之后，还缺什么？

现在已经能根据条件写的行数判断库存，并根据作用域键找回原操作。下一章继续用这两张表，解释[数据库为何能拒绝坏数据，以及同一组列怎样让回查更快](#23.%20%E7%BA%A6%E6%9D%9F%E5%AE%88%E4%BD%8F%E5%93%AA%E4%BA%9B%E8%A7%84%E5%88%99%EF%BC%8C%E7%B4%A2%E5%BC%95%E5%8F%88%E6%80%8E%E6%A0%B7%E6%9C%8D%E5%8A%A1%E8%AF%BB%E5%8F%96%EF%BC%9F)。

> [!info]- 来源
> - **Read Committed 的语句快照；并发 `UPDATE` 等待前一个更新者，提交后在新行版本上重检 `WHERE`，回滚则基于原行继续；`ON CONFLICT DO NOTHING` 在 Read Committed 下可能因快照不可见的结果而不插入**（“条件 UPDATE 怎样让并发请求排队？”“零行或唯一冲突之后怎样下结论？”）：[PostgreSQL 18, Transaction Isolation](https://www.postgresql.org/docs/18/transaction-iso.html)，§13.2.1，核对于 2026-11-11。
> - **显式锁定读取的持锁范围**（“先读后写为什么会超卖？”）：[PostgreSQL 18, Explicit Locking](https://www.postgresql.org/docs/18/explicit-locking.html#LOCKING-ROWS)，§13.3.2。
> - **`UPDATE ... RETURNING` 只返回实际更新的行；位置参数在各自的语句内绑定**（“一次预留怎样执行？”）：[PostgreSQL 18, UPDATE](https://www.postgresql.org/docs/18/sql-update.html)；[PREPARE](https://www.postgresql.org/docs/18/sql-prepare.html)，核对于 2026-11-11。
> - **主键、唯一、外键、CHECK 与 NOT NULL 的行为，CHECK 对 NULL 放行**（“两张表各守住什么？”）：[PostgreSQL 18, Constraints](https://www.postgresql.org/docs/18/ddl-constraints.html)，§5.5.1–5.5.5，核对于 2026-11-11。
> - **事务全有或全无、提交时一同可见；报错后须回滚或回到 savepoint**（“零行或唯一冲突之后怎样下结论？”“库存还有余量时……”）：[PostgreSQL 18, Transactions](https://www.postgresql.org/docs/18/tutorial-transactions.html)，§3.4；[ROLLBACK](https://www.postgresql.org/docs/18/sql-rollback.html)，核对于 2026-11-11。
> - **竞争插入同一唯一键时等待对方提交或回滚再裁决**（“库存还有余量时……”“同一个键换了 SKU……”）：[PostgreSQL 18, INSERT](https://www.postgresql.org/docs/18/sql-insert.html)；[Index Uniqueness Checks](https://www.postgresql.org/docs/18/index-unique-checks.html)，§63.5，核对于 2026-11-11。本章单 SKU 时序是“行锁先串行化、插入时胜者已提交”这一具体路径。
> - **主键与唯一冲突同为 SQLSTATE `23505`，错误诊断带约束名**（“换到抽奖……”）：[PostgreSQL 18, Error Codes](https://www.postgresql.org/docs/18/errcodes-appendix.html)，Appendix A；约束名字段见 [libpq, PQresultErrorField](https://www.postgresql.org/docs/18/libpq-exec.html) 的 `PG_DIAG_CONSTRAINT_NAME`，核对于 2026-11-11。
> - **幂等方法的定义：重复请求的预期效果等同于一次**（“同一操作怎样被认出来？”）：[RFC 9110, §9.2.2](https://www.rfc-editor.org/rfc/rfc9110.html#section-9.2.2)，核对于 2026-11-11。RFC 不规定本例的记录、指纹或取消后的当前状态，这些是本章声明的 API 契约。
> - **SQLite 外键默认关闭、`STRICT` 表、参数语法、ABORT 冲突策略的语句级回滚**（“SQL 方言边界”）：[Foreign Key Support](https://www.sqlite.org/foreignkeys.html)，§1–2；[STRICT Tables](https://www.sqlite.org/stricttables.html)；[SQL Language Expressions](https://www.sqlite.org/lang_expr.html)，§Parameters；[The ON CONFLICT Clause](https://www.sqlite.org/lang_conflict.html)，核对于 2026-11-11。
## 23. 约束守住哪些规则，索引又怎样服务读取？

上一章用复合主键裁决“这个预留键能不能再写一条”，也用同一组列查回已有记录。这里有两件事：constraint (约束) 规定哪些数据可以写入，index (索引) 提供访问这些数据的路径。先用库存表看数据库拒绝哪些错误，再用同一账户的任务列表看查询如何利用索引。

### 教学 schema 里有哪些表？

这是独立的 PostgreSQL 18 教学 schema (模式)，可在空库里建表。沿用 `inventory` 和 `reservations`，新增 `accounts`，让预留也能检查引用的账户是否存在。索引部分换用同一账户的 `report_jobs` 任务表。任务也要按幂等键回查，还要支持“最近创建的任务”这个新顺序。

~~~sql
CREATE TABLE accounts (
    account_id TEXT PRIMARY KEY
);

CREATE TABLE inventory (
    sku TEXT PRIMARY KEY,
    available INTEGER NOT NULL CHECK (available >= 0)
);

CREATE TABLE reservations (
    account_id TEXT NOT NULL REFERENCES accounts(account_id),
    principal_id TEXT NOT NULL,
    idempotency_key TEXT NOT NULL,
    request_fingerprint TEXT NOT NULL,
    sku TEXT NOT NULL REFERENCES inventory(sku),
    status TEXT NOT NULL CHECK (status IN ('reserved', 'cancelled')),
    PRIMARY KEY (account_id, principal_id, idempotency_key)
);

CREATE TABLE report_jobs (
    job_id TEXT PRIMARY KEY,
    account_id TEXT NOT NULL REFERENCES accounts(account_id),
    principal_id TEXT NOT NULL,
    idempotency_key TEXT NOT NULL,
    request_fingerprint TEXT NOT NULL,
    status TEXT NOT NULL CHECK (
        status IN ('queued', 'running', 'succeeded', 'failed', 'cancelled')
    ),
    created_at TIMESTAMPTZ NOT NULL,
    CONSTRAINT report_jobs_idempotency_scope_key
        UNIQUE (account_id, principal_id, idempotency_key)
);
~~~

![四张表的键与约束：账户和库存是父表，预留与任务通过外键引用它们](../../engineering-foundations/data/resources/database-constraints-and-indexes-schema.svg)

*两张子表中的作用域键都由账户、主体和幂等键三列一起组成。图中三列重复标出的 PK 或 UNIQUE 合在一起才是一个复合约束。`report_jobs` 还有自己的主键 `job_id`。*

`principal_id` 只是存下来的作用域值，没有主体表外键。认证和授权不会因为这一列或某个外键而自动完成。

### 每类约束守住什么，守不住什么？

应用可以先查输入是否合法，给用户即时反馈。可像上一章那样，两次预查都可能看不到同键记录。把必须守住的规则声明成约束，由数据库裁决写入，应用再把拒绝的原因告诉调用方。

| 要保护的事实 | 约束 | 能保证 | 守不住 |
|---|---|---|---|
| 每个账户、SKU、任务只对应一行 | `PRIMARY KEY` | 唯一且非空的行标识；即使没写 `NOT NULL`，PostgreSQL 主键列也拒绝 NULL | — |
| 库存是已知的非负数 | `NOT NULL` + `CHECK (available >= 0)` | 两者并用才拒绝负数和未知值 | 单独的 `CHECK` 放行 NULL |
| 子记录引用存在的父行 | `REFERENCES` | 本例的引用列都非空，所指的账户或 SKU 必须存在。删除仍被引用的父行会失败，级联删除要另外声明 | — |
| 一个作用域键最多一条记录 | 复合主键或 `UNIQUE` | 第二条同键记录被拒绝 | 不规定重放该返回什么，那是上一章的契约 |
| 状态取自允许的集合 | `CHECK (status IN (...))` | 当前值合法 | 不验证 `queued → running → succeeded` 这类转移顺序 |

另外三条规则需要看输入和约束的范围。

- **CHECK 对 NULL 放行。** `NULL` 表示这里没有已知的数值，`NULL >= 0` 的比较结果也是未知。CHECK 只拒绝结果明确为假的行，所以要同时拒绝未知库存，需要加上 `NOT NULL`。
- **CHECK 只检查这一行。** “同一班次至少一人值班”要查看多行，需用[能协调这些写入的事务规则](#%E4%B8%BA%E4%BB%80%E4%B9%88%E7%A8%B3%E5%AE%9A%E5%BF%AB%E7%85%A7%E4%BB%8D%E4%BC%9A%E7%A0%B4%E5%9D%8F%E8%B7%A8%E8%A1%8C%E8%A7%84%E5%88%99%EF%BC%9F)。
- **UNIQUE 默认允许多行在相同位置上为 NULL。** 例如，在有可空列的另一个复合键中，两行 `(acct-17, NULL)` 不算重复。若 NULL 在业务上代表“这个账户的默认项”，可以用 `UNIQUE NULLS NOT DISTINCT` 把这两条默认项判成重复。本例的作用域键每列都是 `NOT NULL`。

### 键约束会自动建哪些索引？

- **主键和唯一约束自动建立唯一 B-tree (B 树) 索引。** 要按三列回查预留，可以直接用主键建出的索引。只给 `account_id` 时也能定位，因为索引先按账户排列，同一账户的键挨在一起。
- **外键的两端要分开看。** 写入预留时，数据库可以用父表的主键索引找到 SKU。删除 SKU 时要反过来检查哪些预留引用它。外键没有自动给子表的 `reservations.sku` 建索引，预留很多且常按 SKU 查询或删改库存键时，可以评估单独建 `reservations(sku)`。删除账户时，检查预留则可以用以 `account_id` 开头的主键索引。

### 约束何时检查，失败后事务里还剩什么？

本例的约束都没有声明 `DEFERRABLE`，所以每条写入语句完成时就要满足约束。能先插账户、再插预留时，立即检查更容易找到出错的语句。若两张表的非空外键互相引用，先插哪一边都可能失败。将有关外键声明为可延迟，并在事务中把检查设为延后，就能先插入两行，再在提交时一并检查。PostgreSQL 的 `CHECK` 和 `NOT NULL` 总是立即检查。

回到库存为 2 的例子。B 先把已提交的 1 临时扣到 0，随后插入预留时撞键。应用要知道这次扣减是否还能被提交，才能正确处理这笔事务。

| 数据库 | 一条语句违反约束后 | 应用要做什么 |
|---|---|---|
| PostgreSQL | 事务进入失败状态 | `ROLLBACK`，或回到报错前建立的 savepoint (保存点) |
| SQLite（默认 ABORT 策略） | 只撤销失败语句的更改，之前语句的更改还在事务里 | 需要全有或全无时，显式回滚整笔 |
| MySQL InnoDB（重复键） | 通常只回滚失败语句 | 同上，见 [InnoDB 支线](#%E9%87%8D%E5%A4%8D%E9%94%AE%E9%94%99%E8%AF%AF%E5%90%8E%EF%BC%8C%E4%BA%8B%E5%8A%A1%E9%87%8C%E8%BF%98%E5%89%A9%E4%BB%80%E4%B9%88%EF%BC%9F) |

上一章要求“零行或唯一冲突后整笔回滚”，原因就在这里：在后两种数据库里，失败语句之前的库存扣减仍在事务中，不显式回滚就可能被提交。唯一冲突怎样按约束名翻译成“重放、冲突或内部错误”，见[换到抽奖：两条唯一约束怎样分别裁决？](#%E6%8D%A2%E5%88%B0%E6%8A%BD%E5%A5%96%EF%BC%9A%E4%B8%A4%E6%9D%A1%E5%94%AF%E4%B8%80%E7%BA%A6%E6%9D%9F%E6%80%8E%E6%A0%B7%E5%88%86%E5%88%AB%E8%A3%81%E5%86%B3%EF%BC%9F)。

### 复合索引的列序怎样定？

调用方已获准查看 `acct-17` 的任务，现在要读最近的 20 个。幂等键索引可以找到这个账户的一段记录，但前 20 项按主体和幂等键排列，未必就是最近的 20 项。新建的读索引把同一账户的任务按时间排列，时间相同再按任务 ID 排列，代价是写入时多维护一个索引。

~~~sql
CREATE INDEX report_jobs_by_account_recent
    ON report_jobs (account_id, created_at DESC, job_id DESC);

SELECT job_id, status, created_at
FROM report_jobs
WHERE account_id = $1          -- $1 = acct-17
ORDER BY created_at DESC, job_id DESC
LIMIT 20;
~~~

B-tree 按复合键的字典序排列，先比 `account_id`，相同才比较后两列。query planner (查询计划器) 选用这个索引时，执行器先找 `acct-17` 的区间，再从该区间最新的一端取结果。

| 索引列 | 在查询里的作用 | 边界 |
|---|---|---|
| `account_id` | 等值条件直接定位这个账户的一段连续键区间 | 前导列等值条件最直接 |
| `created_at DESC` | 在账户区间内按时间从新到旧读出 | 匹配的索引可以省掉排序，但计划器仍会和“顺序扫描加排序”比成本 |
| `job_id DESC` | 同一时刻的任务有确定顺序 | 账户固定后，B-tree 反向扫描会把后两列的方向一起反转。所以全升序索引也能直接产生两列都降序的结果。要直接产生时间降序、ID 升序，就需要匹配的混合方向 |
| `status` | 输出里还需要任务状态 | 索引里没有这一列，执行器要用索引项找到表里的对应行。这一步叫回表 |

如果索引提供了查询所需的全部列，就称它为这个查询的 covering index (覆盖索引)。

> [!info] PostgreSQL 18 实例：B-tree skip scan
> 在 `(x, y)` 索引中，`y = 7700` 的记录按 `x` 分散在各处。若 `x` 只有少数取值，skip scan (跳跃扫描) 可以分别按 `(x, 7700)` 定位，跳过中间无关的索引页。每多一个 `x` 就可能多一次定位。若几乎所有索引页都要访问，计划器通常会选顺序扫描。常按 `y` 单独查询时，也可以为它建索引，代价是写入时要维护该索引。

本例把 `created_at` 存成 `TIMESTAMPTZ`，带时区的输入会统一换算成时间点，输出再按会话时区显示。这样排序比的是时间点。若直接存混合格式的本地时间字符串，字符串的先后未必对应真实时间。

同一套“完整排序键必须唯一”的要求，后面会用在键集分页的游标上，见[怎样无重复、无遗漏地分页读取一个还在变化的集合？](#29.%20%E6%80%8E%E6%A0%B7%E6%97%A0%E9%87%8D%E5%A4%8D%E3%80%81%E6%97%A0%E9%81%97%E6%BC%8F%E5%9C%B0%E5%88%86%E9%A1%B5%E8%AF%BB%E5%8F%96%E4%B8%80%E4%B8%AA%E8%BF%98%E5%9C%A8%E5%8F%98%E5%8C%96%E7%9A%84%E9%9B%86%E5%90%88%EF%BC%9F)。B-tree 为什么适合按页读取，见[数组、链表、树和哈希表各靠什么找到目标、维护顺序？](#2.%20%E6%95%B0%E7%BB%84%E3%80%81%E9%93%BE%E8%A1%A8%E3%80%81%E6%A0%91%E5%92%8C%E5%93%88%E5%B8%8C%E8%A1%A8%E5%90%84%E9%9D%A0%E4%BB%80%E4%B9%88%E6%89%BE%E5%88%B0%E7%9B%AE%E6%A0%87%E3%80%81%E7%BB%B4%E6%8A%A4%E9%A1%BA%E5%BA%8F%EF%BC%9F)。

### 索引什么时候值得？

- **`LIMIT` 让匹配的索引可以提前停。** 计划器选了上面的索引时，执行器收集到 20 条当前查询可见的结果就可以停止。索引里的某些项可能指向当前查询看不见的行版本，因此实际检查项数可能超过 20。行版本的可见性由[下一章的事务快照](#%E5%BF%AB%E7%85%A7%E4%BB%8E%E4%BB%80%E4%B9%88%E6%97%B6%E5%80%99%E5%BC%80%E5%A7%8B%EF%BC%9F)解释。
- **读取比例大时，顺序扫描可能更便宜。** 如果查询要读整表的很大一部分，顺序读表再排序常比沿索引逐条跳回表便宜。
- **每个索引都有持续成本。** 它占磁盘和缓存，插入任务或改动索引键时还要维护它。多加字段只有在能节省实际查询工作时才有收益。
- **用真实数据验证。** 在目标数据库上，用真实数据量和统计信息看 `EXPLAIN`。`EXPLAIN ANALYZE` 会真的执行语句，评估带写入的语句时它真会改数据。

### 计划器为什么有时不用已建的索引？

计划器按估算成本在路径间选方案。第一例只有两行，扫完再排的成本低。第二例要从 1,000 行里找属于一个客户的 10 行，用来观察索引带来的变化。两例保留了当时的本地计划输出和版本，结果用于比较访问路径。

> [!example]- 实例：两行表上已有匹配索引，仍选顺序扫描（本地 PostgreSQL 14.24）
> 在上面的 `report_jobs` 中只插入两行，并收集统计：
>
> ~~~sql
> INSERT INTO accounts VALUES ('acct-17');
> INSERT INTO report_jobs VALUES
>     ('job-a1', 'acct-17', 'user-17', 'key-1',
>      'fingerprint-1', 'queued', '2026-11-10 12:00:00+00'),
>     ('job-a2', 'acct-17', 'user-17', 'key-2',
>      'fingerprint-2', 'running', '2026-11-11 12:00:00+00');
> ANALYZE report_jobs;
>
> EXPLAIN (COSTS OFF)
> SELECT job_id, status, created_at
> FROM report_jobs
> WHERE account_id = 'acct-17'
> ORDER BY created_at DESC, job_id DESC
> LIMIT 20;
> ~~~
>
> 实际计划：
>
> ~~~text
> Limit
>   ->  Sort
>         Sort Key: created_at DESC, job_id DESC
>         ->  Seq Scan on report_jobs
>               Filter: (account_id = 'acct-17'::text)
> ~~~
>
> 匹配过滤和排序的索引已经存在，计划器估算后仍选了 `Seq Scan → Sort`。

> [!example]- 实例：1,000 个合成订单上建索引前后的计划（本地 SQLite 3.51.0）
> 这是一张独立的教学表，与 [SQL 空值章](#27.%20%E7%A9%BA%E5%80%BC%E3%80%81%E5%A4%96%E8%BF%9E%E6%8E%A5%E5%92%8C%E5%88%86%E7%BB%84%E4%BC%9A%E6%80%8E%E6%A0%B7%E6%94%B9%E5%8F%98%E4%B8%80%E5%BC%A0%E6%B1%87%E6%80%BB%E8%A1%A8%E7%9A%84%E7%BB%93%E6%9E%9C%EF%BC%9F)里的同名表结构不同。`customer_id = n % 100`，所以 `customer_id = 17` 恰好对应 10 行（`order_id` 为 17、117、……、917）。
>
> ~~~sql
> PRAGMA automatic_index = OFF;
> CREATE TABLE orders (
>     order_id INTEGER PRIMARY KEY,
>     customer_id INTEGER NOT NULL,
>     amount_cents INTEGER NOT NULL,
>     placed_at INTEGER NOT NULL
> );
> WITH RECURSIVE seq(n) AS (
>     VALUES(1)
>     UNION ALL
>     SELECT n + 1 FROM seq WHERE n < 1000
> )
> INSERT INTO orders SELECT n, n % 100, n * 25, n FROM seq;
>
> EXPLAIN QUERY PLAN
> SELECT order_id, amount_cents, placed_at
> FROM orders WHERE customer_id = 17 ORDER BY placed_at DESC;
> -- SCAN orders；USE TEMP B-TREE FOR ORDER BY
>
> CREATE INDEX orders_by_customer_and_time ON orders(customer_id, placed_at);
>
> EXPLAIN QUERY PLAN
> SELECT order_id, amount_cents, placed_at
> FROM orders WHERE customer_id = 17 ORDER BY placed_at DESC;
> -- SEARCH orders USING INDEX orders_by_customer_and_time (customer_id=?)
> ~~~
>
> 无索引时全表 `SCAN`，再用临时 B-tree 排序；建了 `(customer_id, placed_at)` 后，改为在 `customer_id = 17` 的区间里按索引 `SEARCH`，并反向读取以满足 `placed_at DESC`，临时排序消失。查询要取 `amount_cents`，索引不含该列，所以仍不是覆盖索引。`EXPLAIN QUERY PLAN` 的输出面向调试，格式可能随版本变化。

### 约束和索引之后，下一个问题

主键可以拒绝第二条同键记录，索引可以帮回查找到第一条。至于 B 的回查在某一刻能不能看见 A 的记录，还要知道 A 是否提交，以及 B 这次查询用的是哪份快照。[下一章](#24.%20%E4%BA%8B%E5%8A%A1%E8%83%BD%E4%BF%9D%E8%AF%81%E4%BB%80%E4%B9%88%EF%BC%8C%E5%B9%B6%E5%8F%91%E4%BA%8B%E5%8A%A1%E5%90%84%E8%83%BD%E7%9C%8B%E8%A7%81%E4%BB%80%E4%B9%88%EF%BC%9F)从这里接着讲事务。

> [!info]- 来源
> - **主键、唯一、外键与删除动作、CHECK 对 NULL 放行、CHECK 只看当前行、`NULLS NOT DISTINCT`、外键列不自动建索引**（“每类约束守住什么……”“键约束会自动建哪些索引？”）：[PostgreSQL 18, Constraints](https://www.postgresql.org/docs/18/ddl-constraints.html)，§5.5，核对于 2026-11-11。
> - **`TIMESTAMPTZ` 的输入换算、UTC 存储与按会话时区显示**（“复合索引的列序怎样定？”）：[PostgreSQL 18, Date/Time Types](https://www.postgresql.org/docs/18/datatype-datetime.html)，§8.5，核对于 2026-11-11。
> - **可延迟约束与立即检查**（“约束何时检查……”）：[PostgreSQL 18, SET CONSTRAINTS](https://www.postgresql.org/docs/18/sql-set-constraints.html)；**报错后的失败事务与 `ROLLBACK`/savepoint**：[Transactions](https://www.postgresql.org/docs/18/tutorial-transactions.html)，§3.4；[ROLLBACK](https://www.postgresql.org/docs/18/sql-rollback.html)，核对于 2026-11-11。
> - **SQLite 默认 ABORT 只撤销失败语句**（“约束何时检查……”）：[SQLite, The ON CONFLICT Clause](https://www.sqlite.org/lang_conflict.html)，核对于 2026-11-11。
> - **多列 B-tree 的前导列、非前导列条件与 skip scan**（“复合索引的列序怎样定？”）：[PostgreSQL 18, Multicolumn Indexes](https://www.postgresql.org/docs/18/indexes-multicolumn.html)，§11.3；**索引顺序、反向扫描与 `ORDER BY`/`LIMIT`**：[Indexes and ORDER BY](https://www.postgresql.org/docs/18/indexes-ordering.html)，§11.4，核对于 2026-11-11。
> - **覆盖索引包含对应查询所需的列，实际扫描仍要检查可见性**（“复合索引的列序怎样定？”“索引什么时候值得？”）：[PostgreSQL 18, Index-Only Scans and Covering Indexes](https://www.postgresql.org/docs/18/indexes-index-only-scans.html)，§11.9。
> - **索引维护成本、计划器取舍、`EXPLAIN` 与 `EXPLAIN ANALYZE` 会实际执行**（“索引什么时候值得？”）：[PostgreSQL 18, Indexes Introduction](https://www.postgresql.org/docs/18/indexes-intro.html)，§11.1；[EXPLAIN](https://www.postgresql.org/docs/18/sql-explain.html)，核对于 2026-11-11。
> - **SQLite 的 `SCAN`/`SEARCH` 输出与格式边界、多列索引同时筛选与排序**（SQLite 实例）：[EXPLAIN QUERY PLAN](https://www.sqlite.org/eqp.html)；[Query Planning](https://www.sqlite.org/queryplanner.html)，§§2.2、3.1，核对于 2026-11-11。
## 24. 事务能保证什么，并发事务各能看见什么？

在[库存案例](#22.%20%E4%B8%A4%E4%B8%AA%E8%AF%B7%E6%B1%82%E4%BA%89%E5%A4%BA%E6%9C%80%E5%90%8E%E4%B8%80%E4%BB%B6%E5%BA%93%E5%AD%98%E6%97%B6%EF%BC%8C%E6%80%8E%E6%A0%B7%E4%BF%9D%E8%AF%81%E5%8F%AA%E9%A2%84%E7%95%99%E4%B8%80%E6%AC%A1%EF%BC%9F)里，A 提交后，B 能在新的查询里读到 A 的预留。为什么必须等提交，为什么同一事务两次读也可能不同？本章以 PostgreSQL 18 为例，从库存扣减和预留记录怎样一起生效讲起，再看并发事务读到的数据能否支撑它的写入决策。

### ACID 各描述什么边界？

若两条 SQL 各自自动提交，库存扣减后、预留记录写入前出了错，就会少一件库存，也查不到对应的预留。

transaction (事务) 把多条语句放进同一次提交或回滚。ACID 的四个字母分别对应以下四种保证。

- **atomicity (原子性)**：同一事务里的写入一起提交，或一起被回滚撤销。库存扣减和预留记录要么都在，要么都不在。
- **consistency (一致性)**：事务应把一个合法状态变成另一个合法状态。库存非负由 `CHECK` 检查，扣减要与预留一起提交则由应用划定事务范围。
- **isolation (隔离性)**：并发事务按隔离级别观察或等待彼此的写入。级别不同，看到的东西不同，下文逐级说明。
- **durability (持久性)**：成功提交能扛住配置与存储所承诺范围内的故障。异步提交或不兑现刷盘的存储会缩小这个范围，见[下一章](#25.%20%E6%95%B0%E6%8D%AE%E5%BA%93%E7%A1%AE%E8%AE%A4%E6%8F%90%E4%BA%A4%E5%90%8E%E5%B4%A9%E6%BA%83%EF%BC%8C%E9%9D%A0%E4%BB%80%E4%B9%88%E6%81%A2%E5%A4%8D%EF%BC%9F)。

### 一笔事务失败后，该回滚、重试还是回查？

如果数据库给出明确错误，先判断这笔写入是否需要重新做决策。如果只等不到 `COMMIT` 的答复，第一件事是查清原操作的去向。

| 观察到的情况 | 典型信号 | 处置 |
|---|---|---|
| 约束检查失败 | 唯一冲突、外键违规、CHECK 失败 | 本例整笔 `ROLLBACK`，再按约束错误解释结果 |
| serialization failure (序列化失败) | 数据库返回 SQLSTATE `40001` | 从事务**开头**重试，重新读取并作决策 |
| 提交结果未知 | 发出 `COMMIT` 后连接断开或响应丢失 | 保留**原幂等键和原指纹**回查，或以原键沿条件更新与唯一约束路径重试 |

库存里撞作用域键后，要[撤销本次扣减，再查胜出的记录](#%E9%9B%B6%E8%A1%8C%E6%88%96%E5%94%AF%E4%B8%80%E5%86%B2%E7%AA%81%E4%B9%8B%E5%90%8E%E6%80%8E%E6%A0%B7%E4%B8%8B%E7%BB%93%E8%AE%BA%EF%BC%9F)。外键错误则要查写入所引用的行。SQLSTATE 是驱动可读取的数据库错误代码。

收到 `40001` 时，原本用来决策的读取已经不能支撑这次提交。整笔重试才会重新执行这些读取，只重发最后一条写入还沿用旧决策。下文会看到库存和排班里的两种触发路径。

提交没有答复时，同键同指纹的记录能确认成功。回查为空还可能是原事务没结束，保留原键才能让后续重试受到同一条唯一约束裁决。请求何时重放、何时继续回查，见[写请求超时后，怎样查清结果并安全重试？](#40.%20%E5%86%99%E8%AF%B7%E6%B1%82%E8%B6%85%E6%97%B6%E5%90%8E%EF%BC%8C%E6%80%8E%E6%A0%B7%E6%9F%A5%E6%B8%85%E7%BB%93%E6%9E%9C%E5%B9%B6%E5%AE%89%E5%85%A8%E9%87%8D%E8%AF%95%EF%BC%9F)。

### 各隔离级别挡住哪些并发现象？

用 B 的读取来理解这四种现象。前三种问 B 会看到什么，最后一种问一组成功提交的事务合起来做了什么。

- dirty read (脏读)：A 还没提交，B 就读到了 A 刚写的库存 0。
- non-repeatable read (不可重复读)：B 在同一事务里读同一件商品，先读到 1，等 A 提交后再读时看到 0。
- phantom read (幻读)：B 用同一条件重查预留列表，A 在两次查询之间提交，第二次列表多出一条。
- serialization anomaly (序列化异常)：一组都成功提交的事务，其结果无法用任何一种逐个串行执行的顺序解释。

SQL 标准规定每个级别**至少**要防住什么，实现可以更强。PostgreSQL 18 的对照如下：

| 级别 | 脏读 | 不可重复读 | 幻读 | 序列化异常 |
|---|---|---|---|---|
| Read Uncommitted (读未提交) | 不发生（行为同 Read Committed） | 可能 | 可能 | 可能 |
| Read Committed (读已提交)，默认 | 不发生 | 可能 | 可能 | 可能 |
| Repeatable Read (可重复读) | 不发生 | 不发生 | 不发生（标准允许） | 可能 |
| Serializable (可串行化) | 不发生 | 不发生 | 不发生 | 不发生 |

### 快照从什么时候开始？

报表查询需要在读到一半时仍能解释自己看到的数据。若用共享读锁一直守住这些行，更新也要一直等。PostgreSQL 用 multi-version concurrency control (多版本并发控制，MVCC) 保留同一行的多个版本：旧快照仍可读原来的版本，普通 `SELECT` 和更新可以各自推进。同一事务也始终能看到自己的先前修改。下面两档区别在于普通查询什么时候重新选一份快照。

- **Read Committed：每条语句一个新快照。** 普通 `SELECT` 可以看到这条语句开始前其他事务已提交的数据。条件写还有一个特殊行为：[等到同行上的更新者完成后，会在新行版本上重检条件](#%E6%9D%A1%E4%BB%B6%20UPDATE%20%E6%80%8E%E6%A0%B7%E8%AE%A9%E5%B9%B6%E5%8F%91%E8%AF%B7%E6%B1%82%E6%8E%92%E9%98%9F%EF%BC%9F)。因此库存案例里的 B 返回零行。
- **Repeatable Read：整笔事务一个快照。** 快照始于事务的第一条非事务控制语句，例如第一个 `SELECT`，`BEGIN` 本身不取得快照。若 B 要更新的行在这份快照取得后已经被 A 修改并提交，B 会收到 `40001`。Serializable 在同样的快照机制上进一步检查事务之间的读写关系，后面用排班例子说明。

把库存时序换成 Repeatable Read，并让 B 在 A 提交之前取得快照。B 的 `UPDATE` 等到 A 提交后报 `40001`。B 按原键从头重试，此时预查就能读到 A 的记录。若直接走扣减路径，新的事务看到库存为 0，仍可在扣减零行后回查到它。

隔离级别的名字不说明实现。MySQL InnoDB 也有 Repeatable Read，但它的普通读用首次一致性读的快照，`UPDATE` 却读最新版本，同一时序里 B 得到的是“影响 0 行”而不是 `40001`，见 [InnoDB 支线](#26.%20InnoDB%20%E6%80%8E%E6%A0%B7%E7%94%A8%E7%B4%A2%E5%BC%95%E8%AE%B0%E5%BD%95%E3%80%81%E6%97%A7%E7%89%88%E6%9C%AC%E5%92%8C%E6%97%A5%E5%BF%97%E5%A4%84%E7%90%86%E5%90%8C%E4%B8%80%E7%AC%94%E5%BA%93%E5%AD%98%E4%BA%8B%E5%8A%A1%EF%BC%9F)。

> [!info] MVCC 不等于“读写都不用等”
> B 更新 A 正在改的库存行时照样要等。若要让多步决策期间的当前库存值保持不变，可显式锁住该行。保留旧版本会占用空间，长时间持有快照也会推迟 `VACUUM` 清理这些版本。

### 为什么稳定快照仍会破坏跨行规则？

要判断还能否再扣一件 `SKU-7`，查一行就够了。判断另一项业务规则时，可能要根据多行状态来决定是否允许写入。即使每笔事务都读到稳定的快照，这种决定也可能相互冲突，造成 write skew (写偏差)。

排班表里医生甲、乙各一行，最初都在岗。甲、乙分别申请退出同一班次，只有退出后还有同事值班，系统才应批准。串行处理时，第一笔读到 2 人，可以让一人退出。第二笔只能读到 1 人，应该拒绝。并发时，两笔事务却可以各自对着同一份旧状态作决定。

~~~mermaid
sequenceDiagram
    participant T1
    participant DB as 排班表（甲、乙各一行）
    participant T2
    Note over T1,T2: 两笔都是 Repeatable Read，快照里甲、乙都在岗
    T1->>DB: 查在岗人数
    DB-->>T1: 2 人
    T2->>DB: 查在岗人数
    DB-->>T2: 2 人（同样的快照内容）
    T1->>DB: 2 人，允许甲退出（只改甲行）
    T2->>DB: 2 人，允许乙退出（只改乙行）
    T1->>DB: COMMIT
    DB-->>T1: 成功
    T2->>DB: COMMIT
    DB-->>T2: 成功：两笔改的是不同行，没有写写冲突
    Note over DB: 结果：没人值班
~~~

甲、乙改的是不同行，各自看到的 2 在自己的快照里也一直成立，所以两笔都能提交。`CHECK` 只能检查单行。要守住“至少一人”这条跨行规则，可以让两笔退出争同一行，或让数据库在发现这组决定无法串行解释时中止一笔。

**修法一：把规则物化成一行，再用条件写守住。** 给这个班次加一行值班人数，初值为 2。每次退出先申请扣减，只有医生行也确实从在岗变成离岗，才和计数一起提交。这样重复退出或改医生行失败时，临时扣减也要撤销。

~~~sql
UPDATE shift_coverage
SET on_call = on_call - 1
WHERE shift_id = $1 AND on_call > 1;
-- $1 = 已初始化的班次 ID。恰好一行才继续更新医生行。
~~~

跨行规则由此变成单行上的条件，两个并发事务在这一行上排队：

~~~mermaid
sequenceDiagram
    participant T1
    participant DB as shift_coverage 计数行
    participant T2
    Note over T1,T2: 修法一，Read Committed：先条件扣减计数行
    T1->>DB: UPDATE ... SET on_call = on_call - 1 WHERE on_call > 1
    DB-->>T1: 1 行（2 → 1），T1 持有行锁
    T2->>DB: 同一条 UPDATE
    Note over DB: T2 在计数行上等待
    T1->>DB: 甲退出（更新甲行），COMMIT
    DB-->>T2: 在新版本 on_call = 1 上重检条件：0 行
    Note over T2: 拒绝乙退出
~~~

**修法二：Read Committed 下所有写方先锁同一控制行，再用下一条语句检查。** 若希望直接数在岗的医生，可以把已有的班次行当作排队入口。两笔事务先争这把锁，拿到以后才发**下一条** `SELECT` 数人数。

~~~mermaid
sequenceDiagram
    participant T1
    participant DB as 班次控制行与排班表
    participant T2
    Note over T1,T2: 修法二，Read Committed：所有写方先锁同一控制行
    T1->>DB: SELECT 班次行 FOR UPDATE
    DB-->>T1: 取得锁
    T2->>DB: SELECT 班次行 FOR UPDATE
    Note over DB: T2 在锁上等待
    T1->>DB: 查在岗人数（2），甲退出，COMMIT
    DB-->>T2: 取得锁
    T2->>DB: 下一条 SELECT 取新快照，查在岗人数
    DB-->>T2: 只剩乙 1 人
    Note over T2: 拒绝乙退出
~~~

拿到锁后才查人数，保证 T2 的查询用到 T1 提交后的新快照。若先查再等锁，刚读到的 2 人可能已经过时。Repeatable Read 下，等完再查仍沿用旧快照。每条可能改变在岗人数的写入路径都要先锁同一行。

前两种做法都让同一班次的写方在一行上排队。班次天然有控制行时，这个约定容易核对。若规则涉及多个重叠的查询范围，就难以为每条写入选出该锁哪一行，用一把更大的锁又会挡住互不冲突的修改。

**修法三：所有维护这条规则的事务都用 Serializable。** PostgreSQL 的 serializable snapshot isolation (可串行化快照隔离，SSI) 沿用 Repeatable Read 的快照，并追踪事务读取的结果随后被谁修改。甲依赖乙还在岗才决定退出，乙也依赖甲还在岗。任一事务放到第二个串行执行，都只会读到一人在岗，所以数据库会让其中一笔以 `40001` 失败。追踪和重试都有成本，保守判定也可能中止原本可以串行解释的事务。下图选取 T2 在提交时失败的一种时序。

~~~mermaid
sequenceDiagram
    participant T1
    participant DB as 排班表
    participant T2
    Note over T1,T2: 修法三：所有维护这条规则的事务都用 Serializable
    T1->>DB: 查在岗人数（2），更新甲为离岗
    T2->>DB: 查在岗人数（2），更新乙为离岗
    T1->>DB: COMMIT
    DB-->>T1: 成功
    T2->>DB: COMMIT
    DB-->>T2: 40001：这组事务无法串行解释
    Note over T2: 从头重试整笔事务
    T2->>DB: 新事务：查在岗人数
    DB-->>T2: 只剩乙 1 人
    Note over T2: 拒绝乙退出
~~~

保护只在参与的事务都运行 Serializable 时成立；只重试最后一条 `UPDATE` 会沿用旧决策，仍然错。

| 修法 | 适用 | 代价 |
|---|---|---|
| 物化为单行计数 + 条件写 | 规则能归结为一个数 | 多维护一行，所有写方都要同时更新它 |
| 先锁控制行（Read Committed） | 规则复杂但有自然的“控制行” | 写入在控制行上串行化；每条写路径都要遵守 |
| 全部 Serializable + 整笔重试 | 规则难以物化，写方都可控 | 要处理 `40001` 重试，冲突多时吞吐下降 |

### 事务管不到哪些副作用？

同库事务能一起提交库存和预留。若还要通知其他服务，就要另外处理两者之间的故障窗口。

- **执行无法撤销的远端操作**，例如调用支付。回滚撤不回远端的扣款，提交结果未知时也不知道远端做了没有。
- **直接发布消息。** 先发后提交，消息可能指向一笔后来回滚的记录；先提交后发，进程可能在两步之间崩溃，消息永远没发。

可以用 [transactional outbox (事务发件箱)](#41.%20%E8%80%97%E6%97%B6%E4%BB%BB%E5%8A%A1%E6%80%8E%E6%A0%B7%E6%8C%81%E4%B9%85%E5%8F%97%E7%90%86%EF%BC%8C%E5%94%A4%E9%86%92%E6%B6%88%E6%81%AF%E6%80%8E%E6%A0%B7%E8%A1%A5%E6%8A%95%EF%BC%9F) 让待发消息与业务修改一起提交，再交给后台投递。远端操作怎样去重和对账，见[写请求超时后，怎样查清结果并安全重试？](#40.%20%E5%86%99%E8%AF%B7%E6%B1%82%E8%B6%85%E6%97%B6%E5%90%8E%EF%BC%8C%E6%80%8E%E6%A0%B7%E6%9F%A5%E6%B8%85%E7%BB%93%E6%9E%9C%E5%B9%B6%E5%AE%89%E5%85%A8%E9%87%8D%E8%AF%95%EF%BC%9F)。

事务里也不要等长时间的网络调用。事务持有的行锁和连接会在这段时间里一直被占着，其他请求排队，连接池也会被耗尽，见[ORM 会话怎样借用连接，连接池为什么会耗尽？](#28.%20ORM%20%E4%BC%9A%E8%AF%9D%E6%80%8E%E6%A0%B7%E5%80%9F%E7%94%A8%E8%BF%9E%E6%8E%A5%EF%BC%8C%E8%BF%9E%E6%8E%A5%E6%B1%A0%E4%B8%BA%E4%BB%80%E4%B9%88%E4%BC%9A%E8%80%97%E5%B0%BD%EF%BC%9F)。

### 提交确认之后还剩什么问题？

A 提交后，B 可以在新查询里看到库存扣减和预留记录。对应的数据页却可能还没写回。若数据库刚确认 `COMMIT` 就崩溃，[下一章](#25.%20%E6%95%B0%E6%8D%AE%E5%BA%93%E7%A1%AE%E8%AE%A4%E6%8F%90%E4%BA%A4%E5%90%8E%E5%B4%A9%E6%BA%83%EF%BC%8C%E9%9D%A0%E4%BB%80%E4%B9%88%E6%81%A2%E5%A4%8D%EF%BC%9F)解释怎样找回这两项修改。

> [!info]- 来源
> - **隔离现象的定义、标准与 PostgreSQL 18 级别对照（Read Uncommitted 等同 Read Committed、Repeatable Read 不发生幻读）、Read Committed 每语句快照与等锁后重检、Repeatable Read 快照起点与 `40001`、Serializable 检测与整笔重试**（“各隔离级别……”“快照从什么时候开始？”“为什么稳定快照……”）：[PostgreSQL 18, Transaction Isolation](https://www.postgresql.org/docs/18/transaction-iso.html)，§13.2、Table 13.1，核对于 2026-11-12。
> - **`COMMIT` 使改动对其他会话可见并按持久策略保留**（“ACID 各描述什么边界？”）：[PostgreSQL 18, COMMIT](https://www.postgresql.org/docs/18/sql-commit.html)；**报错后事务失败、须回滚**：[Transactions](https://www.postgresql.org/docs/18/tutorial-transactions.html)，§3.4，核对于 2026-11-12。
> - **MVCC 快照可见性与 VACUUM 清理旧版本**（MVCC 说明）：[PostgreSQL 18, Introduction to MVCC](https://www.postgresql.org/docs/18/mvcc-intro.html)，§13.1；[Routine Vacuuming](https://www.postgresql.org/docs/18/routine-vacuuming.html)，§24.1.2，核对于 2026-11-12。
> - **持锁读的等待、SSI 保留快照并追踪读写依赖、保守中止**（MVCC 与写偏差）：[PostgreSQL 18, Explicit Locking](https://www.postgresql.org/docs/18/explicit-locking.html#LOCKING-ROWS) §13.3.2；[Ports 与 Grittner, Serializable Snapshot Isolation in PostgreSQL](https://drkp.net/papers/ssi-vldb12.pdf)，PVLDB 2012，§2–§4。排班时序用于说明正确性，吞吐取决于争用和重试。
> - **InnoDB 同名级别的快照读与锁定读**（“快照从什么时候开始？”的对照）：[MySQL 8.4, Transaction Isolation Levels](https://dev.mysql.com/doc/refman/8.4/en/innodb-transaction-isolation-levels.html)，§17.7.2.1，核对于 2026-11-12。
## 25. 数据库确认提交后崩溃，靠什么恢复？

数据库已经确认 `COMMIT`，这时断电，刚才的库存扣减和预留记录还在吗？本章以 PostgreSQL 18 单节点为例。先看数据库凭什么能在数据页尚未写回时确认提交，再看重启后如何补齐页面修改，以及怎样判断哪些版本应该对查询可见。

### 提交为什么不必等数据页写回？

数据页是数据库从存储读写的一块数据。库存行和预留行属于不同的表，更新时会先改内存中的页。若每次提交都要等改过的所有页写回持久存储，一次预留就可能等多次分散的写入。write-ahead logging (预写日志，WAL) 把这些修改记入同一条追加式日志，提交时可以先保证日志落盘。写回数据页时仍要遵守一条顺序约束。

> **先把修改记入日志并持久化，才允许对应的数据页写回持久存储。**

下图左侧跟踪同步提交，右侧单独画数据页写回。本例开启 `synchronous_commit` 和 `fsync`，并假定文件系统和设备如实兑现刷盘。这里的“刷盘”是让数据进入断电后仍可读取的持久存储。

1. 事务修改库存行和预留行，在内存里生成相应的 WAL 记录。
2. `COMMIT` 时追加一条提交记录。
3. WAL 刷到提交记录为止，服务端随即可以确认提交。

![同步提交先持久化所需 WAL，数据页可在提交前后独立写回](../../engineering-foundations/data/resources/d4-postgresql-wal-commit.svg)

*库存页和预留页各自在对应日志持久后写回，可以早于提交确认，也可以晚于确认。*

WAL 顺序追加。如果三笔并发事务的提交记录已经进入同一段日志，一次刷盘就能覆盖这三笔。group commit (组提交) 共享这次等待，每笔仍在自己的提交记录持久后才收到确认。

> [!info]- 实例：PostgreSQL 18 的组提交等待
> 默认的 `commit_delay = 0` 不主动为凑批增加等待。前一次刷盘期间也可能已经积累了下一批提交。启用 `fsync` 并且其他会话的活动事务数达到 `commit_siblings` 门槛时，正的 `commit_delay` 可以让发起刷盘的进程再等一会儿，给其他事务加入的机会。

保留 `fsync`、把 `synchronous_commit` 设为 `off` 时，确认可以早于 WAL 刷盘。提交延迟可能下降，崩溃后也可能丢掉最近已确认的事务，恢复到较早的一致状态。若下游已经按成功响应执行了外部动作，也要能处理这些事务消失的情况。

图里还有一个容易忽略的点：确认本身也可能在返回途中丢失。客户端收不到确认，不等于没提交，这属于上一章的“提交结果未知”，要按原键回查，见[一笔事务失败后，该回滚、重试还是回查？](#%E4%B8%80%E7%AC%94%E4%BA%8B%E5%8A%A1%E5%A4%B1%E8%B4%A5%E5%90%8E%EF%BC%8C%E8%AF%A5%E5%9B%9E%E6%BB%9A%E3%80%81%E9%87%8D%E8%AF%95%E8%BF%98%E6%98%AF%E5%9B%9E%E6%9F%A5%EF%BC%9F)。

### 崩溃后，恢复怎样决定哪些修改可见？

从 `SKU-7.available = 1` 且没有 `reserve-demo-208` 的记录开始。A 和同键重试 B 是仅有的两次写入尝试，至多一笔能扣成。崩溃后，先问页面上的修改能不能找回来，再问恢复出的行版本能不能被查询看到。

![PostgreSQL 崩溃恢复：重放 WAL 后按提交状态决定可见结果](../../engineering-foundations/data/resources/d4-postgresql-wal-crash.svg)

*重放页面修改不等于事务已提交；可见结果取决于有没有持久的提交记录。*

启动时，数据库读取最新的 checkpoint (检查点) 记录，从它指明的 WAL 重做位置开始。这个位置之前的页面修改已经持久，后面的修改可能还在日志里，要靠重放补齐。恢复出页面修改之后，仍要使用提交状态判断[行版本是否可见](#%E5%BF%AB%E7%85%A7%E4%BB%8E%E4%BB%80%E4%B9%88%E6%97%B6%E5%80%99%E5%BC%80%E5%A7%8B%EF%BC%9F)。

- **有一笔的提交记录已经持久。** 恢复补齐缺失的扣减和预留。重启后查到 `available = 0` 和一条 `reserved` 记录。
- **两笔都没有持久的提交记录。** 页面上可能已有写过的库存版本 0 或预留行。PostgreSQL 根据事务状态让这些版本保持不可见，查询读到原来的库存 1，也查不到预留记录。

以上是原存储仍可读取、数据库已完成重启恢复后的结果。整块盘损坏、机房故障等情况，要靠跨故障域的复制或备份。

> [!info] 实例：其他引擎各有自己的日志
> SQLite 默认的回滚日志保存修改前的页面，写方更新数据库文件时要等读方让出读锁。SQLite 的 WAL 模式追加新内容，让已有的读事务继续读取自己的快照，也需要管理日志的检查点，且参与进程必须在同一台主机上。MySQL 启用 binlog 时怎样恢复同一笔预留，见 [InnoDB 支线](#26.%20InnoDB%20%E6%80%8E%E6%A0%B7%E7%94%A8%E7%B4%A2%E5%BC%95%E8%AE%B0%E5%BD%95%E3%80%81%E6%97%A7%E7%89%88%E6%9C%AC%E5%92%8C%E6%97%A5%E5%BF%97%E5%A4%84%E7%90%86%E5%90%8C%E4%B8%80%E7%AC%94%E5%BA%93%E5%AD%98%E4%BA%8B%E5%8A%A1%EF%BC%9F)。

> [!info]- 课程背景：ARIES 怎样确定重做和撤销的范围
> 若只在提交时同步写页，并保证未提交的脏页不被其他操作写回，恢复时要处理的未落盘修改更少，运行时却要等分散的页面写回，并为未提交修改腾出内存。ARIES 允许未提交的脏页提前写回，也允许提交后再写页，因此恢复时既要补回已提交却未写盘的修改，也要撤销未完成的事务。它用 WAL 和检查点来界定范围，分三个阶段：
> - **analysis (分析)**：建立 dirty page table (脏页表)，记录哪些修改过的页可能还未写回。`recLSN` 记录每页最早可能需要重做的日志位置。其中最小的位置交给下一阶段，作为重做起点。
> - **redo (重做)**：从该位置重演崩溃前的历史，按需补做页面修改，包括未提交事务的修改。
> - **undo (撤销)**：撤销崩溃时未完成的事务。
>
> 这是通用的课程算法。PostgreSQL 和 InnoDB 都使用预写日志，但都不按原版 ARIES 执行恢复；上文 PostgreSQL 不撤销页面、而靠提交状态判断可见性，就是一处差别。逐步推演的例题见[WAL 与 ARIES 的逐步恢复例题](../../archive/uni-subjects/COMP90050ADBS/condensed-note-w4-wal-and-aries-recovery.md)。

### 恢复到过去某个时点还需要什么？

误删也是一次合法提交，原地重启会把它一起恢复。如果每天零点备份，下午两点误删，只靠这份备份会停在零点。point-in-time recovery (时间点恢复，PITR) 要保留一份 base backup (基础备份)，再从这份备份的起点用连续的 WAL 归档往前重放，到误删事务提交前停住。

中间缺了一段 WAL，之后的日志不足以补齐这段页面变更。若缺口之后另有一份适用的基础备份，才能从那里重新开始。只要求恢复到备份时刻时，定期备份便少了持续归档和回放的负担。

### 存得对之后，怎样读得对？

库存写入已经走完并发裁决、提交和恢复。[InnoDB 支线](#26.%20InnoDB%20%E6%80%8E%E6%A0%B7%E7%94%A8%E7%B4%A2%E5%BC%95%E8%AE%B0%E5%BD%95%E3%80%81%E6%97%A7%E7%89%88%E6%9C%AC%E5%92%8C%E6%97%A5%E5%BF%97%E5%A4%84%E7%90%86%E5%90%8C%E4%B8%80%E7%AC%94%E5%BA%93%E5%AD%98%E4%BA%8B%E5%8A%A1%EF%BC%9F)用同一笔预留对照另一个引擎，尤其是怎么读到旧版本、在哪里加锁、崩溃后凭什么认定提交。主线接下来换成[一张客户订单汇总表](#27.%20%E7%A9%BA%E5%80%BC%E3%80%81%E5%A4%96%E8%BF%9E%E6%8E%A5%E5%92%8C%E5%88%86%E7%BB%84%E4%BC%9A%E6%80%8E%E6%A0%B7%E6%94%B9%E5%8F%98%E4%B8%80%E5%BC%A0%E6%B1%87%E6%80%BB%E8%A1%A8%E7%9A%84%E7%BB%93%E6%9E%9C%EF%BC%9F)。即使每行都存得正确，把它们连起来统计时也可能漏客户或多算订单。

> [!info]- 来源
> - **WAL 先于相关数据页持久、提交只需刷 WAL、崩溃后重放、基础备份加连续日志的时间点恢复**（“提交为什么不必等数据页写回？”“崩溃后……”）：[PostgreSQL 18, WAL Introduction](https://www.postgresql.org/docs/18/wal-intro.html)，§28.3，核对于 2026-11-12。
> - **同步与异步提交的确认差异**（“提交为什么不必等数据页写回？”）：[PostgreSQL 18, Asynchronous Commit](https://www.postgresql.org/docs/18/wal-async-commit.html)，§28.4。**检查点记录如何指明重做起点、刷页与组提交相关配置**：[WAL Configuration](https://www.postgresql.org/docs/18/wal-configuration.html)，§28.5。
> - **PITR 需要基础备份与连续 WAL 归档**（“恢复到过去某个时点……”）：[PostgreSQL 18, Continuous Archiving and Point-in-Time Recovery](https://www.postgresql.org/docs/18/continuous-archiving.html)，§25.3，核对于 2026-11-12。
> - **行版本可见性取决于事务提交状态**（“崩溃后……”）：[PostgreSQL 18, Introduction to MVCC](https://www.postgresql.org/docs/18/mvcc-intro.html)，§13.1，核对于 2026-11-12。
> - **SQLite 的独立事务与 WAL 机制**（实例）：[SQLite Transactions](https://www.sqlite.org/lang_transaction.html)；[Write-Ahead Logging](https://www.sqlite.org/wal.html)，核对于 2026-11-12。
> - **ARIES 的分析、重做、撤销与 recLSN**（课程背景）：[Mohan et al., ARIES: A Transaction Recovery Method Supporting Fine-Granularity Locking and Partial Rollbacks Using Write-Ahead Logging](https://research.ibm.com/publications/aries-a-transaction-recovery-method-supporting-fine-granularity-locking-and-partial-rollbacks-using-write-ahead-logging)，ACM TODS 1992。
> - **提交刷页与禁止提前写回的代价**（ARIES 的缓冲策略背景）：[UC Berkeley CS186, Recovery](https://cs186berkeley.net/notes/note14/)，Force/No Force 与 Steal/No-Steal。
## 26. InnoDB 怎样用索引记录、旧版本和日志处理同一笔库存事务？

本支线把同一笔库存事务搬到 MySQL 8.4 LTS 的 InnoDB。先跟 B 找到库存行，看为什么普通查询仍返回 1、条件扣减却看到 0。再用找到这行的索引路径解释锁会挡住哪些写入。最后回到 A 的提交，观察开启 binlog 后多了哪一项恢复判断。

> [!info] 示例配置
> MySQL 8.4 默认用 Repeatable Read (可重复读)，下文仍显式设定。单条独立语句以 `autocommit=1` 执行，需要跨语句持锁时显式开启事务。

### 案例：同一笔预留搬到 InnoDB

沿用主线三的案例。`SKU-7` 只剩一件，`reserve-demo-208` 的预留还没写入。请求 A 为 `acct-17` 和 `user-17` 发起首次尝试，B 带同一个键和 `fingerprint-A` 并发重放。两笔尝试扣的是同一行库存。

为了把两个版本都读出来，让 B 在 A 扣减前先开事务，用普通 `SELECT` 读库存，得到 1。这一步固定了 B 的读快照。A 接着提交扣减，B 再查库存并尝试更新。这个顺序能直接观察同一事务的读和写各用哪个值。

> [!example]- 示例表结构和初始数据
> ~~~sql
> CREATE TABLE inventory (
>     sku_id INT NOT NULL PRIMARY KEY,
>     warehouse_id VARCHAR(16) NOT NULL,
>     available INT NOT NULL CHECK (available >= 0),
>     note VARCHAR(64) NOT NULL
> ) ENGINE = InnoDB;
>
> CREATE INDEX inventory_by_warehouse_stock
>     ON inventory (warehouse_id, available);
>
> CREATE TABLE reservations (
>     account_id VARCHAR(32) NOT NULL,
>     principal_id VARCHAR(32) NOT NULL,
>     idempotency_key VARCHAR(64) NOT NULL,
>     request_fingerprint CHAR(64) NOT NULL,
>     sku_id INT NOT NULL,
>     status VARCHAR(16) NOT NULL,
>     PRIMARY KEY (account_id, principal_id, idempotency_key),
>     FOREIGN KEY (sku_id) REFERENCES inventory(sku_id)
> ) ENGINE = InnoDB;
>
> INSERT INTO inventory VALUES
>     (5,  'W-2', 2, 'point-query neighbor'),
>     (7,  'W-1', 1, 'last unit'),
>     (9,  'W-2', 2, 'point-query neighbor'),
>     (10, 'W-1', 5, 'range example'),
>     (11, 'W-1', 4, 'range example'),
>     (13, 'W-2', 2, 'range example'),
>     (20, 'W-2', 1, 'range example');
> ~~~
>
> `fingerprint-A` 只是符号标签；实际指纹应是规范化业务参数的稳定摘要。

### 一次读取先走哪棵索引？

在 PostgreSQL 版库存表里，主键 `sku = 'SKU-7'` 的索引能定位库存行。要读索引里没有的 `available`，还得回表。这里用整数 `sku_id = 7` 表示同一件商品。InnoDB 把整行组织在主键索引里，查主键就能拿到整行。

- InnoDB 的主键组织为 clustered index (聚簇索引)：叶记录保存整行。
- 每个 secondary index (二级索引) 的叶项保存二级键列和该行的主键。查询若还要非索引列，就拿叶项里的主键回聚簇索引取行。

主键越长，携带这个主键的二级索引越占空间。本例用短整数键。下图上方按主键找一行，下方按仓库和库存量找一组候选项。

![InnoDB 主键点查与二级索引的候选访问路径](../../engineering-foundations/data/resources/d4-innodb-index-path.svg)

*二级索引只有在字段齐全、且不必回聚簇索引检查版本可见性时，才能直接给出结果。*

`WHERE sku_id = 7` 是完整主键点查，直接找到聚簇索引里的整行。按仓库筛库存时，`WHERE warehouse_id = 'W-1' AND available >= 1` 可能走 `(warehouse_id, available)` 二级索引；若只取 `sku_id, available`，这些列都在二级项里，字段层面可以覆盖。

如果结果还要 `note`，二级索引项里没有这个字段，要回到聚簇索引取。图里另一条需要回去的路径是检查这行的版本。下一节会用 B 的旧快照走一遍。排查时可以用 `EXPLAIN` 确认查询实际走的是哪条索引。

### 普通读为什么还能看见已被扣走的库存？

InnoDB 的 consistent read (一致性读) 用 read view (读视图) 决定能看见哪些版本：

- `REPEATABLE READ` 下，同一事务的普通 `SELECT` 使用**第一次一致性读**建立的快照。Read Committed (读已提交) 下每次一致性读都取新快照。
- 别的事务之后改了行，undo log (回滚日志) 保留着重建旧版本所需的信息，普通读据此仍返回旧值。普通读也看得见本事务自己之前的修改。
- 普通 `SELECT` 不锁被读的行，别的事务照样可以更新。

决定还能不能扣库存时，必须面对行现在的值。本例的 `SELECT ... FOR UPDATE` 是 current read (当前读)，取得当前版本并持有排他锁。`UPDATE` 也在当前版本上判定是否还能扣。下面的 SQL 按两条连接的执行顺序排列。`FOR UPDATE` 用来单独观察当前值，直接执行条件 `UPDATE` 也会用当前版本判定条件。

~~~sql
-- 会话 B（同一请求的重放）：先建立一致性读视图
SET SESSION TRANSACTION ISOLATION LEVEL REPEATABLE READ;
START TRANSACTION;
SELECT available FROM inventory WHERE sku_id = 7;
-- 1；这是 B 之后所有普通 SELECT 的快照时点

-- 会话 A（首次尝试）：条件扣减并保存操作记录
SET SESSION TRANSACTION ISOLATION LEVEL REPEATABLE READ;
START TRANSACTION;
UPDATE inventory SET available = available - 1
WHERE sku_id = 7 AND available > 0;
-- 影响 1 行，应用才继续 INSERT；影响 0 行则 ROLLBACK
INSERT INTO reservations
    (account_id, principal_id, idempotency_key, request_fingerprint, sku_id, status)
VALUES ('acct-17', 'user-17', 'reserve-demo-208', 'fingerprint-A', 7, 'reserved');
COMMIT;

-- 会话 B 继续原事务
SELECT available FROM inventory WHERE sku_id = 7;
-- 普通一致性读：沿旧读视图，仍是 1
SELECT available FROM inventory WHERE sku_id = 7 FOR UPDATE;
-- 当前读：最新值是 0，并锁住这条索引记录
UPDATE inventory SET available = available - 1
WHERE sku_id = 7 AND available > 0;
-- 影响 0 行：不能按快照里的 1 再扣一次，也不插入记录
ROLLBACK;

-- B 回滚后，用新事务按作用域键回查
START TRANSACTION;
SELECT request_fingerprint, sku_id, status
FROM reservations
WHERE account_id = 'acct-17' AND principal_id = 'user-17'
  AND idempotency_key = 'reserve-demo-208';
COMMIT;
-- 读到 A 的同指纹记录，返回它的当前状态
~~~

![B 的旧快照读、当前锁定读和条件更新分别看到的值](../../engineering-foundations/data/resources/d4-innodb-snapshot-current-read.svg)

*普通读沿旧快照返回 1；`FOR UPDATE` 和 `UPDATE` 检查 A 提交后的当前值 0。*

B 的 `UPDATE` 影响 0 行后，先回滚再查是为了换掉旧快照。新查询能看到 A 已提交的预留，按[原操作的幂等契约](#%E9%9B%B6%E8%A1%8C%E6%88%96%E5%94%AF%E4%B8%80%E5%86%B2%E7%AA%81%E4%B9%8B%E5%90%8E%E6%80%8E%E6%A0%B7%E4%B8%8B%E7%BB%93%E8%AE%BA%EF%BC%9F)返回 A 的结果。

若 B 用仓库二级索引查同一份旧快照，也可能需要 undo。A 把 `SKU-7` 从 1 改成 0 时，旧索引项 `(W-1, 1, 7)` 被标记删除。要知道这次删除对 B 是否可见，InnoDB 按主键回到聚簇记录，再用 undo 找回 B 可见的库存 1。只要有快照仍需要这个旧值，相关的 update undo 就不能清理。

若 A 尚未提交时 B 就执行 `FOR UPDATE`，B 会等 A 结束：在本例没有其他写入的前提下，A 提交则 B 看到 0，A 回滚则看到 1。

与 PostgreSQL 对照：同样叫 Repeatable Read，PostgreSQL 里 B 的 `UPDATE` 会因为这行在它的快照之后被并发修改而以 `40001` 失败，要整笔重试；InnoDB 的 `UPDATE` 直接读当前版本，结果是影响 0 行。两条路径最后都走到回查，但应用要处理的信号不同，见[快照从什么时候开始？](#%E5%BF%AB%E7%85%A7%E4%BB%8E%E4%BB%80%E4%B9%88%E6%97%B6%E5%80%99%E5%BC%80%E5%A7%8B%EF%BC%9F)。另外，通常不要在 `REPEATABLE READ` 的同一事务里随意混用快照读和锁定读；这里混用只是为了展示两条读取路径为什么得出不同的值。

### 重复键错误后，事务里还剩什么？

回到[初始库存为 2 的变体](#%E5%BA%93%E5%AD%98%E8%BF%98%E6%9C%89%E4%BD%99%E9%87%8F%E6%97%B6%EF%BC%8C%E8%B0%81%E6%8C%A1%E4%BD%8F%E9%87%8D%E5%A4%8D%E7%9A%84%E5%90%8C%E4%B8%80%E6%93%8D%E4%BD%9C%EF%BC%9F)。A 先提交，库存剩 1。B 临时扣到 0，随后向同一作用域键插入时撞键。按[约束报错后的事务规则](#%E7%BA%A6%E6%9D%9F%E4%BD%95%E6%97%B6%E6%A3%80%E6%9F%A5%EF%BC%8C%E5%A4%B1%E8%B4%A5%E5%90%8E%E4%BA%8B%E5%8A%A1%E9%87%8C%E8%BF%98%E5%89%A9%E4%BB%80%E4%B9%88%EF%BC%9F)，InnoDB 的这次重复键错误只撤销失败的插入，之前的扣减仍留在未结束的事务里。

应用显式 `ROLLBACK` 才会撤销 B 的临时扣减，保住已提交的库存 1，随后才能用新事务回查 A 的结果。

### 唯一命中和范围扫描为什么锁的范围不同？

上面的 `FOR UPDATE` 和 `UPDATE` 都要加锁。InnoDB 的行锁实际落在**索引记录**上，所以锁住多大范围，取决于语句走哪棵索引、是点查还是范围扫描：

- 完整唯一索引的等值条件只命中一条已存在的记录时，通常只锁这条索引记录，不锁它前面的间隙。
- 排他搜索经由二级索引完成时，InnoDB 还会锁对应的聚簇索引记录。
- 复合唯一索引只给了部分键列，就不是完整唯一命中，可能要扫描并锁住一段索引范围。

如果事务要根据 `BETWEEN 10 AND 20` 里的现有行作决定，只锁 10、11、13、20 四行，另一个事务仍能插入 15。锁全表能挡住它，但也会阻塞无关的写入。InnoDB 的 Repeatable Read 锁定读可用 next-key lock (临键锁)。它由记录锁及记录之前的 gap lock (间隙锁) 组成，在扫描的索引范围内挡住新插入。

下面用同一批 SKU 另起两个实验。先单独锁记录 7，观察它两侧的间隙。再由 A 锁住 10 到 20 的范围，由 B 尝试插入 15。

~~~sql
-- 示例一：完整主键点查，只锁 sku_id = 7 这条记录
SET SESSION TRANSACTION ISOLATION LEVEL REPEATABLE READ;
START TRANSACTION;
SELECT available FROM inventory WHERE sku_id = 7 FOR UPDATE;
ROLLBACK;

-- 示例二：主键范围扫描
-- 会话 A
SET SESSION TRANSACTION ISOLATION LEVEL REPEATABLE READ;
START TRANSACTION;
SELECT sku_id FROM inventory FORCE INDEX (PRIMARY)
WHERE sku_id BETWEEN 10 AND 20
FOR UPDATE;
-- 命中 10、11、13、20；A 暂不结束事务

-- 会话 B（autocommit=1 的单条 INSERT）
INSERT INTO inventory VALUES (15, 'W-1', 2, 'insert in protected gap');
-- 等待：15 落在被锁住的间隙里

-- 会话 A
COMMIT;
-- A 释放范围锁后，B 的 INSERT 才继续并提交
~~~

![完整唯一点查的记录锁与范围扫描的 next-key 锁](../../engineering-foundations/data/resources/d4-innodb-lock-interval.svg)

*点查只锁记录 7，6 和 8 仍可插入；范围扫描在记录 20 上的 next-key 锁覆盖 (13, 20]，插入 15 要等待。*

在第二个实验中，20 的前一条索引记录是 13。记录 20 上的 next-key lock 覆盖 `(13, 20]`，包含端点 20 和两条记录之间的空位。15 正好落在这个间隙，B 要等 A 结束才能插入。

`READ COMMITTED` 下的搜索和扫描通常不用间隙锁，但外键检查和重复键检查仍可能用。具体锁范围取决于实际扫描的索引、谓词和计划；遇到锁等待，先用 `EXPLAIN` 确认访问路径，再看 InnoDB 的锁信息。

### 崩溃时 redo 和 undo 各做什么？

假设 A 已改了库存和预留，数据库在提交途中崩溃。和 [WAL 一章](#%E5%B4%A9%E6%BA%83%E5%90%8E%EF%BC%8C%E6%81%A2%E5%A4%8D%E6%80%8E%E6%A0%B7%E5%86%B3%E5%AE%9A%E5%93%AA%E4%BA%9B%E4%BF%AE%E6%94%B9%E5%8F%AF%E8%A7%81%EF%BC%9F)一样，先要恢复页面变化，再决定事务是提交还是撤销。InnoDB 在这两步分别用到两种日志。

- **redo log (重做日志)** 记录页面修改，用于把尚未写回表空间的变更前滚。它也可能记录了后来被判为未提交的事务的修改。
- **undo log** 一方面供一致性读重建旧版本，另一方面用于撤销未完成的事务。

因此，“redo 重放过页面变化”不等于“这笔业务事务已经提交”。这与[主线 WAL 章](#25.%20%E6%95%B0%E6%8D%AE%E5%BA%93%E7%A1%AE%E8%AE%A4%E6%8F%90%E4%BA%A4%E5%90%8E%E5%B4%A9%E6%BA%83%EF%BC%8C%E9%9D%A0%E4%BB%80%E4%B9%88%E6%81%A2%E5%A4%8D%EF%BC%9F)的结论相同；不同的是，PostgreSQL 靠提交状态让未提交版本不可见，InnoDB 则用 undo 把未完成事务撤回去。

### binlog 与 InnoDB 怎样对同一笔提交达成一致？

关闭 binary log (二进制日志，binlog) 时，引擎自己的日志就能决定本地提交的去留。可是复制和时间点恢复需要 binlog 也记下同一笔事务。若先完成 InnoDB 提交再单独写 binlog，中途崩溃后，主库保留了 A 的预留，从库却没有这笔写入。反过来，先让 binlog 记录一笔已完成事务，万一引擎随后回滚，从库就会重放一笔主库没有的预留。

MySQL 用内部 XA two-phase commit (两阶段提交) 协调这两个结果。引擎先把事务做到可以接着提交、也可以撤销的 prepared (已准备) 状态。此后，binlog 里留存的完整事务及其 transaction identifier (事务标识，XID) 提供决定依据。XID 供 MySQL 恢复时核对事务，API 仍用 `reserve-demo-208` 查业务结果。

图中 binlog 已启用，两套日志都按[下面的配置](#%E6%81%A2%E5%A4%8D%E7%BB%93%E8%AE%BA%E5%9C%A8%E4%BB%80%E4%B9%88%E9%85%8D%E7%BD%AE%E4%B8%8B%E5%8F%AF%E4%BF%A1%EF%BC%9F)可靠刷盘。顺着箭头看 A 在崩溃前可能留下哪一步证据。

![库存更新、prepare、redo 持久化、binlog 同步与 InnoDB 提交的五步顺序](../../engineering-foundations/data/resources/d4-mysql-binlog-crash-recovery.svg)

*prepare 只进日志缓冲；组提交先持久化 redo，再写并同步 binlog 与 XID，最后引擎提交。*

1. 更新库存、插入预留记录，产生相应的 redo 与 undo。
2. InnoDB `PREPARE`：准备记录追加到 redo 日志缓冲。这一步本身还不表示已持久化。
3. 组提交的刷新阶段先持久化 prepare 记录及此前的 redo。
4. 把完整的事务和 XID 写入 binlog 并同步到磁盘。到这里，完整有效的提交证据已经持久。
5. InnoDB 完成提交。

图中只追踪 A。同组的多笔事务可以共用一次日志刷盘。第 3 步结束后若立刻崩溃，引擎可以找回已准备的事务，但还缺持久的 binlog 决定。第 4 步结束后即使来不及完成第 5 步，恢复也已经有了把它提交的依据。

恢复时，redo 先恢复页面和可恢复的事务状态，再以 binlog 里是否有完整、有效、持久的 XID 作决定。从独立初态 `available = 1`、无 `reserve-demo-208` 记录出发，并假定只有 A 修改这件库存：

![崩溃后按是否存在完整有效的持久 XID 完成提交或回滚](../../engineering-foundations/data/resources/d4-mysql-crash-decision.svg)

*有完整有效的持久 XID 就完成提交；没有就用 undo 回滚，库存与预留记录始终一起保留或一起消失。*

| 崩溃时可恢复的提交证据 | 恢复路径 | 恢复后的业务状态 |
|---|---|---|
| binlog 里已有完整、持久、可恢复的事务和 XID（客户端可能没收到响应） | redo 恢复页面修改；事务仍处于 prepared 时，MySQL 通知 InnoDB 完成提交；已完成的提交保持不变 | `available = 0`，预留记录存在；重放查询可确认结果 |
| 没有完整有效的持久 XID，包括第 4 步途中崩溃、未留下有效 XID 的情形 | redo 可先重放页面修改；未提交事务用 undo 回滚；不在有效 XID 集合中的 prepared 事务也回滚 | `available = 1`，没有该预留记录 |

### 恢复结论在什么配置下可信？

要用上表判断掉电后能恢复到哪一步，必须知道两个日志各在什么时刻可靠刷盘。

- `innodb_flush_log_at_trx_commit = 1` 让提交路径持久化 redo。
- `sync_binlog = 1` 让每个提交组在完成提交前把 binlog 同步到磁盘。
- 文件系统、控制器和设备都要如实兑现刷盘。

恢复后的几个运行细节：

- MySQL 可以在 redo 应用完后就接受新连接，未完成事务的回滚可能在后台继续，期间新事务仍可能在这些行上遇到锁等待。
- 时间点恢复仍需要一份合适的备份和其后连续的 binlog；redo 和 undo 不能代替备份。
- 这套 XID 协调是 MySQL 的具体实现，不能因为同样使用预写日志，就把它当成 PostgreSQL 或课程里 ARIES 的同一算法。

### 哪些结论在 InnoDB 上变了，哪些没变？

同一笔预留在两个引擎里都要守住条件扣减、记录唯一和一起提交。排查时，要用各自的索引路径、事务错误和提交日志解释观察到的结果。主线接下来转向应用中的读取，先看[一张客户订单汇总表是怎样算出来的](#27.%20%E7%A9%BA%E5%80%BC%E3%80%81%E5%A4%96%E8%BF%9E%E6%8E%A5%E5%92%8C%E5%88%86%E7%BB%84%E4%BC%9A%E6%80%8E%E6%A0%B7%E6%94%B9%E5%8F%98%E4%B8%80%E5%BC%A0%E6%B1%87%E6%80%BB%E8%A1%A8%E7%9A%84%E7%BB%93%E6%9E%9C%EF%BC%9F)。

> [!info]- 来源
> - **版本基线**（版本说明）：MySQL 8.4 LTS 手册与 9.7 手册交叉核对；[Changes in MySQL 9.7.0 (2026-04-21)](https://dev.mysql.com/doc/relnotes/mysql/9.7/en/news-9-7-0.html)；[MySQL 26.10.0 Release Notes](https://dev.mysql.com/doc/relnotes/mysql/26.10/en/news-26-10-0.html)，版本状态核对于 2026-11-16。
> - **聚簇索引存整行、二级索引叶项含二级键与主键**（“一次读取先走哪棵索引？”）：[MySQL 8.4, Clustered and Secondary Indexes](https://dev.mysql.com/doc/refman/8.4/en/innodb-index-types.html)，§17.6.2.1；**二级项删除标记或页内较新更新时回聚簇核对可见性，覆盖索引只说明字段齐全**：[InnoDB Multi-Versioning](https://dev.mysql.com/doc/refman/8.4/en/innodb-multi-versioning.html)，§17.3，核对于 2026-11-12。
> - **堆表与单独索引、InnoDB 主键长度与幻行**（“一次读取先走哪棵索引？”“唯一命中和范围扫描……”）：[PostgreSQL 18, Index-Only Scans](https://www.postgresql.org/docs/18/indexes-index-only-scans.html)，§11.9；[MySQL 8.4, Clustered and Secondary Indexes](https://docs.oracle.com/cd/E17952_01/mysql-8.4-en/innodb-index-types.html)，§17.6.2.1；[Phantom Rows](https://docs.oracle.com/cd/E17952_01/mysql-8.4-en/innodb-next-key-locking.html)，§17.7.4。
> - **`CHECK (available >= 0)` 的约束语义**（示例表）：[MySQL 8.4, CHECK Constraints](https://dev.mysql.com/doc/refman/8.4/en/create-table-check-constraints.html)，§15.1.20.6。
> - **REPEATABLE READ 用首次一致性读的快照、READ COMMITTED 每次新快照、普通读与 DML/锁定读看到不同状态**（“普通读为什么还能看见……”）：[MySQL 8.4, Consistent Nonlocking Reads](https://dev.mysql.com/doc/refman/8.4/en/innodb-consistent-read.html)，§17.7.2.3；[Transaction Isolation Levels](https://dev.mysql.com/doc/refman/8.4/en/innodb-transaction-isolation-levels.html)，§17.7.2.1（9.7 同节交叉核对）；**`FOR UPDATE` 读最新可用记录并持锁到事务结束**：[Locking Reads](https://dev.mysql.com/doc/refman/8.4/en/innodb-locking-reads.html)，§17.7.2.4；**undo 支持旧版本重建**：[Undo Logs](https://dev.mysql.com/doc/refman/8.4/en/innodb-undo-logs.html)，§17.6.6，核对于 2026-11-12。
> - **PostgreSQL 同名级别的不同行为**（对照）：[PostgreSQL 18, Transaction Isolation](https://www.postgresql.org/docs/18/transaction-iso.html)，§13.2.2。
> - **重复键错误通常只回滚失败语句**（“重复键错误后……”）：[MySQL 8.4, InnoDB Error Handling](https://dev.mysql.com/doc/refman/8.4/en/innodb-error-handling.html)，§17.20.5，核对于 2026-11-12。
> - **记录锁、间隙锁、next-key 锁，完整唯一命中与范围扫描，READ COMMITTED 的例外**（“唯一命中和范围扫描……”）：[MySQL 8.4, InnoDB Locking](https://dev.mysql.com/doc/refman/8.4/en/innodb-locking.html)，§17.7.1；**各语句的锁范围、经二级索引的排他搜索锁对应聚簇记录**：[Locks Set by Different SQL Statements](https://dev.mysql.com/doc/refman/8.4/en/innodb-locks-set.html)，§17.7.3，核对于 2026-11-12。
> - **redo 前滚、不完整事务后台回滚、恢复后提前接受连接**（“崩溃时 redo 和 undo……”“恢复结论……”）：[MySQL 8.4, InnoDB Recovery](https://dev.mysql.com/doc/refman/8.4/en/innodb-recovery.html)，§17.18.2；[Redo Log](https://dev.mysql.com/doc/refman/8.4/en/innodb-redo-log.html)，§17.6.5；**用完整备份后的 binlog 做时间点恢复**：[Point-in-Time Recovery Using Binary Log](https://dev.mysql.com/doc/refman/8.4/en/point-in-time-recovery-binlog.html)，§9.5.1。
> - **binlog 与 InnoDB 的内部 XA 两阶段提交、恢复时扫描完整 XID 并完成 prepared 事务**（“binlog 与 InnoDB 怎样……”）：[MySQL 8.4, The Binary Log](https://dev.mysql.com/doc/refman/8.4/en/binary-log.html)，§7.4.4（9.7 同节交叉核对）。`prepare()` 先写日志缓冲、组提交刷新阶段先刷引擎日志，依据 MySQL 8.4.13 源码 [sql/binlog.cc](https://github.com/mysql/mysql-server/blob/mysql-8.4.13/sql/binlog.cc) 与 [storage/innobase/handler/ha_innodb.cc](https://github.com/mysql/mysql-server/blob/mysql-8.4.13/storage/innobase/handler/ha_innodb.cc)。**两个刷盘参数与设备假设**：[InnoDB System Variables](https://dev.mysql.com/doc/refman/8.4/en/innodb-parameters.html) 的 `innodb_flush_log_at_trx_commit`；**同组事务共用 binlog 同步**：[Binary Logging Options and Variables](https://dev.mysql.com/doc/refman/8.4/en/replication-options-binary-log.html) 的 `binlog_group_commit_sync_delay` 与 `sync_binlog`，核对于 2026-11-12。
## 27. 空值、外连接和分组会怎样改变一张汇总表的结果？

前几章保证数据库能正确保存一条预留记录。从这章开始看读取。一张订单汇总表即使面对正确存储的行，也可能漏掉没有订单的客户，或把同一笔订单算两次。下面用四位客户、四笔订单追踪查询的中间结果，看每一步怎样改变行数和合计。

### 案例：四位客户、四笔订单

用一组独立的小数据观察一对多的连接和分组。结果要让每位客户占一行，计入已付和待付的所有订单，并能区分“没有订单”和“有订单但不知道金额”。表与数据是合成输入，省略账户列和授权过滤，SQL 按 PostgreSQL 18 的语义解释。

~~~sql
CREATE TABLE customers (
    customer_id INTEGER PRIMARY KEY,
    name        TEXT NOT NULL,
    region      TEXT
);

CREATE TABLE orders (
    order_id     INTEGER PRIMARY KEY,
    customer_id  INTEGER NOT NULL REFERENCES customers(customer_id),
    amount_cents INTEGER,
    status       TEXT NOT NULL
);

INSERT INTO customers VALUES
    (1, 'Ava', 'North'),
    (2, 'Ben', NULL),
    (3, 'Cy',  'South'),
    (4, 'Dia', 'North');

INSERT INTO orders VALUES
    (101, 1, 1200, 'paid'),
    (102, 1,  800, 'pending'),
    (103, 2, NULL, 'paid'),
    (104, 3,  500, 'paid');
~~~

Ava 有两笔订单，一笔已付、一笔待付。Ben 的地区未知，他唯一一笔订单的金额也未知。Cy 有一笔已付订单。Dia 没有订单，汇总表仍要保留她。

### 一条查询按什么顺序产生结果？

要找出是哪一步丢了客户或多计了金额，可以按 logical processing order (逻辑处理顺序) 追踪每一步接收什么行、产生什么行。

1. `FROM` / `JOIN` 产生行；
2. `WHERE` 逐行筛选；
3. `GROUP BY` 把剩下的行合成组；
4. 聚合函数为每组算出一个值；
5. `HAVING` 逐组筛选；
6. 计算 `SELECT` 列表，再按 `ORDER BY` 排序、按 `LIMIT` 截取。

计划器可以调整实际执行顺序，查询结果仍要符合这套语义。接下来先看筛行条件怎么处理未知，再跟踪外连接补上的行会被哪个阶段留下。

### NULL 参与比较时为什么既不真也不假？

SQL 用 three-valued logic (三值逻辑)。Ben 的 `region` 为 NULL，缺少一个确定的地区值，既无法证实他在 North，也无法证实他不在。普通比较得到 UNKNOWN，`NULL = NULL` 也一样。`WHERE` 只保留条件为 TRUE 的行。此前[约束章的 CHECK](#%E6%AF%8F%E7%B1%BB%E7%BA%A6%E6%9D%9F%E5%AE%88%E4%BD%8F%E4%BB%80%E4%B9%88%EF%BC%8C%E5%AE%88%E4%B8%8D%E4%BD%8F%E4%BB%80%E4%B9%88%EF%BC%9F)用的是另一条规则，条件明确为 FALSE 时才拒绝写入。

~~~sql
SELECT name FROM customers WHERE region = NULL;
-- 空结果：每一行的比较都是 UNKNOWN

SELECT name FROM customers WHERE region IS NULL;
-- Ben

SELECT name FROM customers WHERE region <> 'North';
-- Cy；Ben 的比较是 UNKNOWN，被丢弃
~~~

判断是否为空要写 `IS NULL`。空字符串 `''` 是已知的空文本，`'' IS NULL` 为 FALSE，不能拿它代替 NULL。

### 先决定“未知”算不算进去

NULL 出现在条件或数值里时，查询本身无法替你决定它的业务含义。写谓词或聚合之前，先回答两个问题。

**筛选时，未知值要不要纳入？** 问题若是“不是 North，或地区未知”，就要把 UNKNOWN 显式变成 TRUE：

| region | `<> 'North'` | `IS NULL` | 二者 `OR` | `WHERE` 保留？ |
| --- | --- | --- | --- | --- |
| North | FALSE | FALSE | FALSE | 否 |
| South | TRUE | FALSE | TRUE | 是 |
| NULL（Ben） | UNKNOWN | TRUE | TRUE | 是 |

~~~sql
SELECT name FROM customers
WHERE region <> 'North' OR region IS NULL;
-- Ben, Cy

SELECT name FROM customers
WHERE region IS DISTINCT FROM 'North';
-- Ben, Cy
~~~

`IS DISTINCT FROM` 把 NULL 当作一个可比较的状态：NULL 与 `'North'` 不同，结果为 TRUE；两个 NULL 互不“distinct”。问题若是“地区已知且不是 North”，就只用 `<>`，结果只有 Cy。

**计算时，缺失的数值能不能当成 0？** Ben 有一笔已付但金额未知的订单，Dia 则没有订单。先保留这个区别，等看清[订单数和合计分别从哪些行算出](#COUNT%20%E5%92%8C%20SUM%20%E5%90%84%E5%9C%A8%E6%95%B0%E4%BB%80%E4%B9%88%EF%BC%9F)，再决定报表要把哪一种情况显示为 0。

### 外连接的条件放在 ON 还是 WHERE？

`LEFT JOIN` (左外连接) 先用 `ON` 判断客户与订单是否匹配。某位客户没有一笔匹配的订单时，仍生成一条该客户的连接结果，订单侧的列补成 NULL。

先拿同一批数据回答一个更小的问题：“列出每位客户及其已付订单，即使没有已付订单也要列出客户。”付款条件属于“怎样算匹配”，所以放进 `ON`。

~~~sql
SELECT c.name, o.order_id
FROM customers AS c
LEFT JOIN orders AS o
  ON o.customer_id = c.customer_id AND o.status = 'paid'
ORDER BY c.customer_id;
~~~

若先按客户号连接全部订单，再在 `WHERE` 里筛 `o.status = 'paid'`，筛选就发生在补 NULL 之后：

~~~sql
SELECT c.name, o.order_id
FROM customers AS c
LEFT JOIN orders AS o ON o.customer_id = c.customer_id
WHERE o.status = 'paid'
ORDER BY c.customer_id;
~~~

| 条件位置 | 结果行 | 原因 |
| --- | --- | --- |
| `ON` | Ava–101、Ben–103、Cy–104、Dia–NULL（4 行） | Ava 的 102 是 pending，不匹配；Dia 没有已付订单，保留为补 NULL 的一行 |
| `WHERE` | Ava–101、Ben–103、Cy–104（3 行） | Dia 补出的 `o.status` 是 NULL，与 `'paid'` 比较为 UNKNOWN，被 `WHERE` 丢弃 |

条件移到 `WHERE` 后，外连接实际退化成“只保留有已付订单的客户”。对内连接，两种写法结果相同；差别只出现在外连接，因为只有外连接会在 `ON` 与 `WHERE` 之间补出 NULL 行。两条查询的结果都是“连接行”，不是客户去重列表：某位客户出现几次，取决于有几笔订单符合条件。

现在回到本章的汇总表，已付和待付订单都参与统计。去掉付款条件后，外连接给分组提供下面 5 行输入。

~~~sql
SELECT c.customer_id, c.name, o.order_id, o.amount_cents, o.status
FROM customers AS c
LEFT JOIN orders AS o ON o.customer_id = c.customer_id
ORDER BY c.customer_id, o.order_id;
~~~

| customer_id | name | order_id | amount_cents | status |
| ---: | --- | ---: | ---: | --- |
| 1 | Ava | 101 | 1200 | paid |
| 1 | Ava | 102 | 800 | pending |
| 2 | Ben | 103 | NULL | paid |
| 3 | Cy | 104 | 500 | paid |
| 4 | Dia | NULL | NULL | NULL |

Ava 两行，对应两笔真实订单。Dia 那一行是外连接补出来的，不是订单。下一节的计数都要从这 5 行出发。

### COUNT 和 SUM 各在数什么？

聚合函数的统计对象不同：

- `COUNT(*)` 数行，不看任何列是否为空；
- `COUNT(expr)` 只数 `expr` 非空的行；
- `SUM(expr)` 只加非空输入；一个组里没有任何非空输入时，结果是 NULL，不是 0。

先看原始 `orders` 表：

~~~sql
SELECT COUNT(*)            AS order_rows,
       COUNT(amount_cents) AS priced_orders,
       SUM(amount_cents)   AS total_cents
FROM orders;
-- 4 | 3 | 2500
~~~

四行订单中三笔有金额，已知金额合计 `1200 + 800 + 500 = 2500`。Ben 的 NULL 金额既不计入 `priced_orders`，也不加进总和。

再在上一节的 5 行上按客户分组。用 `customer_id` 区分客户，`name` 用于显示。同名客户依然有各自的组。

~~~sql
SELECT c.name,
       COUNT(*)              AS joined_rows,
       COUNT(o.order_id)     AS orders,
       COUNT(o.amount_cents) AS priced_orders,
       SUM(o.amount_cents)   AS total_cents
FROM customers AS c
LEFT JOIN orders AS o ON o.customer_id = c.customer_id
GROUP BY c.customer_id, c.name
ORDER BY c.customer_id;
~~~

| 客户 | 连接行 | 订单数 | 有金额订单 | 合计（分） |
| --- | ---: | ---: | ---: | ---: |
| Ava | 2 | 2 | 2 | 2000 |
| Ben | 1 | 1 | 0 | NULL |
| Cy | 1 | 1 | 1 | 500 |
| Dia | 1 | 0 | 0 | NULL |

Dia 的 `COUNT(*)` 数到了外连接补出的那一行。真实订单有非空的 `o.order_id`，所以 `COUNT(o.order_id)` 能给出 Dia 的订单数 0 和 Ben 的订单数 1。两人的合计都是 NULL，要看订单数才知道 Dia 没有订单、Ben 有订单但金额未知。

若报表只想把“没有订单”显示成 0，可用 `CASE WHEN COUNT(o.order_id) = 0 THEN 0 ELSE SUM(o.amount_cents) END`，Ben 仍显示 NULL。用 `COALESCE(SUM(o.amount_cents), 0)` 则会把两人的合计都显示成 0。若一组只有部分订单已知金额，`SUM` 给出的是这些已知金额的合计。

还要区分“组里没有非空值”和“根本没有组”。下表的输入都已经过 `WHERE`：

| `WHERE` 之后的输入 | 分组与输出 | `COUNT(*)` / `COUNT(amount_cents)` | `SUM(amount_cents)` |
| --- | --- | ---: | ---: |
| 没有行 | 无 `GROUP BY`：全局聚合仍输出一行 | 0 / 0 | NULL |
| 没有行 | 按 `customer_id` 分组：没有组，没有输出行 | — | — |
| 一笔订单，金额 NULL | 一组 | 1 / 0 | NULL |
| 一笔订单，金额 0 | 一组 | 1 / 1 | 0 |

例如直接查 `orders WHERE customer_id = 4` 时没有输入行；汇总表里 Dia 之所以有组，是 `LEFT JOIN` 先为她造出了一行。

并非所有聚合都忽略 NULL。PostgreSQL 的 `array_agg` 会把 NULL 收进数组；用到其他聚合时，先查它对 NULL 的规则。

### 多连一张子表，金额为什么变大？

本例客户到订单只有一层，每笔订单只进入所属客户的组一次。再连一张“每笔订单可有多行”的子表，同一笔订单就会被复制成多行，这叫 fan-out (扇出)。

单独演示：只取 Ava 的两笔订单，配三条合成的标签关联（它们不属于上面的表）。

~~~sql
WITH ava_orders(order_id, amount_cents) AS (
    VALUES (101, 1200), (102, 800)
), order_tags(order_id, tag) AS (
    VALUES (101, 'priority'), (101, 'gift'), (102, 'gift')
)
SELECT COUNT(o.order_id)          AS joined_order_rows,
       COUNT(DISTINCT o.order_id) AS orders,
       SUM(o.amount_cents)        AS naive_total_cents
FROM ava_orders AS o
JOIN order_tags AS t USING (order_id);
-- 3 | 2 | 3200
~~~

下图对照连接后再求和与分别汇总，展示订单 101 的金额是在哪一步被重复计入的。

![订单 101 在标签连接中展开成两行，直接聚合得 3,200 分；订单金额和标签关联数各按客户汇总后再连接，Ava 得 2,000 分和 3 条关联](../../engineering-foundations/data/resources/sql-order-tag-fan-out.svg)

`COUNT(DISTINCT order_id)` 可以按订单 ID 数回两笔。两笔订单即使金额相同也要各算一次，所以金额直接从 `orders` 按 `customer_id` 求和。标签关联先按 `order_id` 连到 `orders` 找出所属客户，再按 `customer_id` 计数。两份汇总各自保证每位客户最多一行，从 `customers` 出发分别做 `LEFT JOIN`，也会保留两份汇总里都没有的 Dia。

### WHERE 筛行，HAVING 筛组

如果门槛是 2,000 分，按 `WHERE o.amount_cents >= 2000` 会先丢掉 Ava 的两笔订单，虽然它们加起来刚好达标。要按合计筛客户，应先让订单参与合计，再用 `HAVING` 筛组。下面把门槛设为 500 分，观察刚好达标的 Cy 和合计未知的两组。

~~~sql
SELECT c.name,
       COUNT(o.order_id)   AS orders,
       SUM(o.amount_cents) AS total_cents
FROM customers AS c
LEFT JOIN orders AS o ON o.customer_id = c.customer_id
GROUP BY c.customer_id, c.name
HAVING SUM(o.amount_cents) >= 500
ORDER BY c.customer_id;
~~~

| 客户 | orders | total_cents | 保留原因 |
| --- | ---: | ---: | --- |
| Ava | 2 | 2000 | 2000 ≥ 500 |
| Cy | 1 | 500 | 边界值满足 `>=` |

Ben 和 Dia 的合计是 NULL，`NULL >= 500` 为 UNKNOWN，`HAVING` 同样只留 TRUE，两组都被排除。

写一张汇总表时，按这个顺序定条件：先确定统计粒度（每行是客户还是订单），再确定缺失值的业务含义，再确定哪些状态参与；然后把“怎样算匹配”放进 `ON`，把“哪些行参与”放进 `WHERE`，把“哪些组输出”放进 `HAVING`。

> [!info] 实例：方言与兼容开关（PostgreSQL 18、SQLite 3.51，核对于 2026-11-12）
> - PostgreSQL 的 `transform_null_equals` 默认关闭，上文 `region = NULL` 返回空结果就是按默认值说的。打开后，它只把字面量写法 `expr = NULL` 或 `NULL = expr` 改写成 `expr IS NULL`，不影响其他比较；显式写 `IS NULL` 不依赖这个开关。
> - 本章的四客户查询曾在 SQLite 3.51.0 上复现。SQLite 从 3.39.0 起支持 `IS DISTINCT FROM`；更早的版本用 `region <> 'North' OR region IS NULL` 表达同一含义。

### 查询写对之后，它怎样在应用里执行？

汇总查询已经能按客户给出正确的结果。在线服务还要把 SQL 发到数据库、取回行，再发送 HTTP 响应。[下一章](#28.%20ORM%20%E4%BC%9A%E8%AF%9D%E6%80%8E%E6%A0%B7%E5%80%9F%E7%94%A8%E8%BF%9E%E6%8E%A5%EF%BC%8C%E8%BF%9E%E6%8E%A5%E6%B1%A0%E4%B8%BA%E4%BB%80%E4%B9%88%E4%BC%9A%E8%80%97%E5%B0%BD%EF%BC%9F)换用读一张报表的请求，跟踪应用在哪一步借连接、什么时候可以归还。

> [!info]- 来源
> - 逻辑处理阶段（FROM、WHERE、GROUP BY、HAVING 的表转换）与外连接的匹配、补 NULL、`ON` 与 `WHERE` 的差别（含“对内连接无关、对外连接影响很大”）：[PostgreSQL 18, Table Expressions](https://www.postgresql.org/docs/18/queries-table-expressions.html)，§7.2.1–7.2.3；`SELECT` 列表之后再排序：[Sorting Rows](https://www.postgresql.org/docs/18/queries-order.html)，§7.5；物理计划可与逻辑顺序不同：[Planner/Optimizer](https://www.postgresql.org/docs/18/planner-optimizer.html)，§51.5；SQLite 对应语义：[SELECT](https://www.sqlite.org/lang_select.html)，§2。核对于 2026-11-12。
> - NULL 比较得 UNKNOWN、`IS NULL`、`IS DISTINCT FROM`：[PostgreSQL 18, Comparison Functions and Operators](https://www.postgresql.org/docs/18/functions-comparison.html)，§9.2；SQLite 3.39.0 加入 `IS DISTINCT FROM`：[SQLite Release 3.39.0](https://www.sqlite.org/releaselog/3_39_0.html)。核对于 2026-11-12。
> - `transform_null_equals` 默认关闭、只改写与字面量 NULL 的 `=` 比较：[PostgreSQL 18, Version and Platform Compatibility](https://www.postgresql.org/docs/18/runtime-config-compatible.html#GUC-TRANSFORM-NULL-EQUALS)，§19.13.2，核对于 2026-11-12。
> - `COUNT(*)`、`COUNT(expr)`、`SUM` 只处理非空输入、无非空输入时返回 NULL、`array_agg` 收入 NULL：[PostgreSQL 18, Aggregate Functions](https://www.postgresql.org/docs/18/functions-aggregate.html)，§9.21；SQLite [Built-in Aggregate Functions](https://www.sqlite.org/lang_aggfunc.html)。核对于 2026-11-12。
> - 只在无订单时显示 0 的 `CASE` 与直接回退 NULL 的 `COALESCE`：[PostgreSQL 18, Conditional Expressions](https://www.postgresql.org/docs/18/functions-conditional.html)，§9.18.1–9.18.2。
> - 四客户数据、扇出标签与各结果表为本章合成输入，结果已手算并在 SQLite 3.51.0 复现。
## 28. ORM 会话怎样借用连接，连接池为什么会耗尽？

上一章追踪的是 SQL 里的行怎样变成汇总结果。现在顺着一条应用请求追踪另一条时间线：从申请连接、执行 SQL，到还回连接、发送响应。即使 SQL 只需 10 ms，请求也可能在借到连接前就超时。要解释这种故障，得先知道连接究竟在谁手里、从何时开始被占用。

本章用 SQLAlchemy 2.0 的 object-relational mapping (对象关系映射，ORM) 和 PostgreSQL 18 举例。以下借还时点以这里的一会话、一数据库的写法为准。

### 案例：一次报表读取与一个分页导出 worker

用同一个报表服务的两条路径观察占用时长。同属账户 `acct-17`，一个请求取完一行即可返回，一个任务要反复取页。

- **请求读取** `load_report`：查出报表 42，取 ID、状态和版本放进响应。
- **分页导出**：后台 worker 按页读取该账户一个季度的活动记录，每页 100 行、最多 12 页。怎样翻页不重不漏留给下一章，本章只看它怎样借还连接。

池配置是教学设定：每个服务进程一个池，`pool_size=8`、`max_overflow=2`、`pool_timeout=2`（秒）。

### 会话、事务、连接与连接池各管什么？

每次请求都新建连接、执行 SQL 后关闭，是低频脚本里容易管理的做法。对持续处理短查询的服务，同一进程若反复建连，每次都要为数据库握手与认证付费，突发请求还可能同时打开很多连接。连接池让串行请求可以复用空闲连接，并限制并发借出的数量；它也会保留闲置连接，在满载时让新请求排队。SQL 和事务边界照旧。

先看同一次访问中的四个角色。在本例里，应用给 ORM 会话划出事务范围，会话在需要时向长期存活的池借连接，由连接把 SQL 发到数据库。

| 边界 | 保存什么 | 生命周期 |
| --- | --- | --- |
| ORM 会话（SQLAlchemy `Session`） | 这次工作加载的对象和还没发给数据库的修改 | 本例每个请求或每页工作各建一个 |
| 事务 | 一组 SQL 的原子边界：一起提交或一起回滚 | 从开始到 COMMIT 或 ROLLBACK |
| 连接 | 与数据库服务器的一条通信通道，承载事务 | 由池借出给一个事务，事务结束后归还 |
| 连接池（SQLAlchemy `Engine` 内的池） | 可复用的空闲连接，以及同时借出数量的上限 | 每个进程一个，长期存在 |

Session 用 identity map (身份映射) 管理已经加载的对象。同一会话里两次查询得到同一实体时，会复用同一个 Python 对象。按条件重新查询仍可能发送 SQL。

ORM 会话是可变的事务状态，不能被并发的执行者共用：并发线程各用自己的 `Session`，并发的 asyncio Task 各用自己的 `AsyncSession`。不要把某个线程里的会话留给之后的请求。

### 连接在什么时候借出，什么时候归还？

本例每个进程长期持有一个 `Engine` 和它的连接池。进入 `session.begin()` 只是为这次工作划出事务范围。直到执行第一条 `SELECT` 等需要和数据库通信的操作，Session 才借出连接。显式调用 `Session.connection()` 也会提前借出。图中借出的连接在事务结束时先归还，随后再关闭这个局部 Session。

```mermaid
%%{init: {"flowchart": {"wrappingWidth": 320}}}%%
flowchart TD
    Start[创建局部 Session，进入事务范围] --> Need[第一次需要与数据库通信]
    Need --> Pool{"向连接池申请连接"}
    Pool -->|"借到连接"| Q[执行 SQL，在事务内取完结果]
    Pool -->|"等满 pool_timeout"| Timeout[业务 SQL 未发出<br/>没有连接可归还]
    Q -->|正常结束| C[COMMIT]
    Q -->|查询出错| R[ROLLBACK]
    C --> Back[连接归还池]
    R --> Back
    Back --> Close[关闭局部 Session]
    Timeout --> Close
```

几个时点容易混淆：

- **flush (写出待处理变更) 仍在事务内。** `flush()` 把待写的对象变更发成 SQL。数据库在 `INSERT` 时生成的主键，此时可能已能在对象上读到，若事务随后回滚，对应的行仍会撤销。
- **flush 出错后，会话要先清理。** 异常从 `session.begin()` 上下文传播出去时，事务自动回滚。若代码捕获异常后还想复用同一个会话，必须先显式回滚，或关闭并丢弃它。
- **close 不是关库。** `Session.close()` 结束未完成的事务并归还连接，数据库服务器不受影响。
- **一个会话可以先后跑多笔事务，**但每笔都有自己的结束点，连接在每笔结束时归还。

### 一次请求怎样有界地读数据库？

下面是 `load_report` 的同步写法。`Report` 已映射；`require_account_permission` 是示意的授权函数，不是 SQLAlchemy API。

~~~python
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import QueuePool

engine = create_engine(
    database_url,
    poolclass=QueuePool,
    pool_size=8,
    max_overflow=2,
    pool_timeout=2,
)

def load_report(principal_id: str, requested_account_id: str, report_id: int):
    account_id = require_account_permission(
        principal_id, requested_account_id, action="report:read"
    )
    with Session(engine) as session, session.begin():
        report = session.scalar(
            select(Report).where(
                Report.account_id == account_id,
                Report.id == report_id,
            )
        )
        if report is None:
            return None
        return {"id": report.id, "status": report.status, "version": report.version}
~~~

这段代码有四个有意的选择：

1. **先授权，再按可信的账户范围和报表 ID 一起查。** 只按报表 ID 取数会越过账户边界；为什么每次请求都要重新授权，见[服务怎样逐次确认这个主体能对这份资源做这个动作？](#36.%20%E6%9C%8D%E5%8A%A1%E6%80%8E%E6%A0%B7%E9%80%90%E6%AC%A1%E7%A1%AE%E8%AE%A4%E8%BF%99%E4%B8%AA%E4%B8%BB%E4%BD%93%E8%83%BD%E5%AF%B9%E8%BF%99%E4%BB%BD%E8%B5%84%E6%BA%90%E5%81%9A%E8%BF%99%E4%B8%AA%E5%8A%A8%E4%BD%9C%EF%BC%9F)。
2. **`session.begin()` 给事务一个明确的结束点。** 执行 `return` 时先算出要返回的值，随后退出两个上下文：内层正常提交、归还连接，外层再关闭会话。调用方拿到返回值时，连接已经可供下一次访问使用。
3. **在提交前复制出响应字段。** SQLAlchemy 默认在提交时让已加载对象的属性过期（`expire_on_commit`）。提交后会话仍打开时读 `report.status`，会再发一次查询、再借一次连接；会话关闭后再读，则可能抛 `DetachedInstanceError`。返回普通字典，就不会把懒加载带出事务边界。
4. **检查 ORM 实际发出的 SQL。** ORM 适合表达实体关系和变更跟踪；批量操作或数据库特有的查询可以直接用参数化 SQL。无论哪种写法，查询计划、唯一约束和隔离语义都由数据库针对实际语句决定。

分页导出 worker 也先把这一页需要的字段取完，在同一页的短事务结束后归还连接，再格式化、压缩和写出。事务结束到下一页开始之间，连接可供别的请求使用。下一章会用这个间隔解释两页为何可能看到不同数据。

### 长时间持有连接怎样让池耗尽？

池有空闲连接就直接借，没有空闲但还没到上限就按需建连。先看已到上限的情形：调用者排队等别人归还，等满 `pool_timeout` 仍未借到就失败。此时业务 SQL 还没发出去。

借出之后，到事务结束归还之前，这条连接一直被占着。占用它的不只是 SQL：事务内等待远端 HTTP、边持有事务边发送长响应、排队等别的资源、做与数据库无关的 CPU 工作，都算。

> [!example] 一条连接怎样让 10 ms 的查询在发出之前超时
> 合成配置：`pool_size=1`、`max_overflow=0`、`pool_timeout=2` 秒。
>
> - `t=0`：请求 A 借到唯一的连接，查完报表后仍在事务里等远端服务。从借到还合计占用 3 秒。
> - `t=0.1`：请求 B 到达并申请连接。它的 SQL 只需 10 ms，但连接被 A 占着，B 开始排队。
> - `t=2.1`：B 等满 2 秒，池等待超时。B 的 SQL 一次也没执行。
> - `t=3`：A 结束事务并归还连接，B 已经失败。
>
> 如果读完报表即可结束事务，就先还连接，再发远端请求。调大 `pool_timeout` 可能让这次 B 等到连接，但 A 仍会占用这条连接 3 秒。

### 池超时之后，怎样找到占着连接的人？

上例中，B 的日志只能给出等待区间 0.1–2.1 秒。要找占用者，需要拿这段时间去查同一个池的借还记录。A 在 0 秒就已借出，虽然它的借出事件不在 B 的等待区间里，借用仍覆盖了整个区间。

**事先要记录的数据：**

- 每次申请连接：请求或任务执行的 ID、进程标识、池标识、申请时刻。计时从可能借出连接的那个调用之前开始。
- 每次成功借出（checkout）与归还（checkin）：连接标识、时刻、持有者的请求 ID 或任务尝试 ID。若要和数据库侧对照，再记下这条连接的 PostgreSQL 服务端进程号（backend PID）。
- 三种失败分开计数：物理建连失败、池等待超时、SQL 执行超时。

**事后定位的步骤：**

1. 在 B 所在的**同一进程、同一个池**里，找出 B 等待期间处于借出状态、尚未归还的所有连接，包括 B 开始等待之前就已借出的连接。
2. 按持有者的 ID 查应用 trace (追踪)，看它持有连接期间是在执行 SQL、等待远端，还是做其他工作。
3. 用 backend PID 对照故障当时采集的 `pg_stat_activity`。这张视图显示当前活动，故障结束后再查无法重建当时的等待。

| 观察 | 判断 | 下一步 |
| --- | --- | --- |
| 申请到超时很久、借出数达到上限、B 没有任何 SQL 事件 | B 排在池里，没有发出 SQL | 按上面的步骤找持有者 |
| 持有者借出到归还很久；`pg_stat_activity` 显示 `idle in transaction`、`wait_event_type = 'Client'`，且 `xact_start` 很早 | 事务开着，数据库在等客户端发下一条命令；应用可能在事务里等远端或在发送响应 | 对照同一 trace 的远端等待区间，收窄事务 |
| SQL 已开始，执行期间 `wait_event_type = 'Lock'` | SQL 在等数据库锁 | 先找阻塞事务和被锁的资源，不要先扩大池 |
| 等待普遍偏高，但多数连接的借出时长很短，且同时借出已到上限 | 每次占用都短，只是同时到达的请求超过了池的并发 | 限制 API 或 worker 的并发，或在数据库总连接预算内调整池 |

查询慢、查完一批对象后逐个补查（N+1 查询）、锁等待或遗漏结束事务，都会拉长借出到归还的时间。应用还要保留池超时这个信号。

- **重试会再申请连接。** 池已饱和时不设截止时间地重试只会加长队列；应按请求或 job 的总预算拒绝、延后或失败。
- **池超时不是空结果。** 它是一次失败，不能改写成“没有数据”返回给调用方。

> [!info] 实例：SQLAlchemy 2.0 的池事件
> `PoolEvents.checkout` 只在成功借出时触发。B 超时没有 checkout 事件，要用它的等待区间找当时的持有者。`PoolEvents.checkin` 标记归还，`PoolEvents.connect` 标记物理连接建成。若要知道建连耗时，应在驱动的 connect 调用前后各记一次时间。

### 整套部署最多会开多少数据库连接？

上线时需要把同时借满的情形也算进去。配置相同的各服务进程，各自持有一个 `Engine` 和池时，上限是下面三个数的乘积。

**连接预算 = 副本数 × 每副本进程数 × (pool_size + max_overflow)**

本例 4 个副本，每副本 3 个进程，共 12 个池。每个池同时最多借出 `8 + 2 = 10` 条，合计上限 `12 × 10 = 120`。实例启动时按需建连，实际已打开的连接数可以更少。API 和 worker 若各有一组池，就各算一份上限，同其他进程（例如迁移任务）的预算相加，再给管理和恢复留余量。

两个参数的含义要准确：

- `pool_size` 是池最多能保留的空闲连接数。`max_overflow` 是超过它之后还允许同时多借出的连接数。两者之和限制同时借出的峰值。
- 连接没有永久的“基数”或“overflow”身份。归还时若空闲队列还有位置，这条连接就被保留，不论它当初是不是额外借出的；队列满了，这次归还的连接才被关闭。

不要跨 `fork` 共享父进程已经打开的连接，两个进程会在同一条套接字上交错收发。做法二选一：在每个子进程里创建 `Engine`；或在子进程初始化时对继承来的 `Engine` 调用 `engine.dispose(close=False)`，丢弃继承的池而不关闭父进程的连接，让子进程建自己的池。

### 连接预算交给容量规划，翻页交给下一章

连接预算决定[一条异步管线有多少工作能同时进入数据库](#47.%20%E4%B8%80%E6%9D%A1%E5%BC%82%E6%AD%A5%E7%AE%A1%E7%BA%BF%E8%83%BD%E6%8E%A5%E5%A4%9A%E5%B0%91%E5%B7%A5%E4%BD%9C%EF%BC%8C%E8%B6%85%E5%87%BA%E6%97%B6%E5%9C%A8%E5%93%AA%E9%87%8C%E6%8B%92%E7%BB%9D%EF%BC%9F)。对当前的导出 worker，每页还连接是为了缩短占用。下一章从这个选择接着问：[两页之间若发生插入或删除，下一页究竟从哪里读起？](#29.%20%E6%80%8E%E6%A0%B7%E6%97%A0%E9%87%8D%E5%A4%8D%E3%80%81%E6%97%A0%E9%81%97%E6%BC%8F%E5%9C%B0%E5%88%86%E9%A1%B5%E8%AF%BB%E5%8F%96%E4%B8%80%E4%B8%AA%E8%BF%98%E5%9C%A8%E5%8F%98%E5%8C%96%E7%9A%84%E9%9B%86%E5%90%88%EF%BC%9F)

> [!info]- 来源
> - 会话的身份映射、工作单元、flush/commit/rollback、close 归还连接，`Session` 不是查询缓存，`Session`/`AsyncSession` 不能被并发线程或 Task 共享：[SQLAlchemy 2.0, Session Basics](https://docs.sqlalchemy.org/en/20/orm/session_basics.html)，`What does the Session do?`、`Flushing`、`Closing`、`Is the Session a cache?`、`Is the Session thread-safe?`，核对于 2026-11-12。
> - 提交时属性过期与事务边界：[Transactions and Connection Management](https://docs.sqlalchemy.org/en/20/orm/session_transaction.html#managing-transactions)；`Session.connection()` 借出连接的时点：[Session API](https://docs.sqlalchemy.org/en/20/orm/session_api.html#sqlalchemy.orm.Session.connection)。核对于 2026-11-12。
> - `QueuePool` 参数、按需建连、`pool_size + max_overflow` 并发上限、fork 后不共享连接与 `dispose(close=False)`：[SQLAlchemy 2.0, Connection Pooling](https://docs.sqlalchemy.org/en/20/core/pooling.html)，`Connection Pool Configuration`、`QueuePool`、`Using Connection Pools with Multiprocessing or os.fork()`，核对于 2026-11-12。归还时按空闲队列容量决定保留或关闭，对照 [SQLAlchemy 2.0.44 QueuePool 实现](https://github.com/sqlalchemy/sqlalchemy/blob/rel_2_0_44/lib/sqlalchemy/pool/impl.py#L129-L166)。异步 Engine 使用兼容 asyncio 的池实现，本章代码是同步路径。
> - 池事件：[PoolEvents.checkout](https://docs.sqlalchemy.org/en/20/core/events.html#sqlalchemy.events.PoolEvents.checkout)、[PoolEvents.checkin](https://docs.sqlalchemy.org/en/20/core/events.html#sqlalchemy.events.PoolEvents.checkin)、[PoolEvents.connect](https://docs.sqlalchemy.org/en/20/core/events.html#sqlalchemy.events.PoolEvents.connect)；池达到上限后的等待超时：[SQLAlchemy 2.0 Error Messages, QueuePool limit … reached](https://docs.sqlalchemy.org/en/20/errors.html#queuepool-limit-of-size-x-overflow-y-reached-connection-timed-out-timeout-z)。核对于 2026-11-12。
> - `pg_stat_activity` 的 `state`、`xact_start`、`wait_event_type` 字段与 `idle in transaction`、`Client`、`Lock` 等取值：[PostgreSQL 18, The Cumulative Statistics System](https://www.postgresql.org/docs/18/monitoring-stats.html#MONITORING-PG-STAT-ACTIVITY-VIEW)，§27.2.3，核对于 2026-11-12。
> - 池配置、副本与进程数、一槽连接时间线为本章合成设定，数值为手算。
## 29. 怎样无重复、无遗漏地分页读取一个还在变化的集合？

上一章的导出 worker 每页读完就还连接。集合 API 也常把列表分几次读，两次之间都可能有人增删数据。要先分清两种承诺：按顺序继续列出整个扫描期间都符合条件的行，或完整重现某一时刻的集合。前者要记住翻到了哪儿，后者还要固定每一页看见的数据版本。

### 按偏移翻页为什么会漏项和重复？

`acct-17` 原有报表 40、41、42，按 ID 升序每页取 2 行，第一页读到 40、41。`LIMIT 2 OFFSET 2` 取下一页时，先跳过排序后的前 2 行。下图把删除 40 和插入 39 分成两个场景，对照固定跳过两行与从键 41 续读的结果。

![第一页读取 40、41 后，删除 40 时 OFFSET 2 漏过 42，插入 39 时 OFFSET 2 重复返回 41；两种变化下 id > 41 都只返回 42](../../engineering-foundations/data/resources/keyset-vs-offset-shift.svg)

数据库仍要算出被跳过的行，大偏移量因此会增加查询成本。把上页最后一行的排序键当成边界，下一页就能从同一个键后继续。

### 键集分页：用最后一行的完整排序键续读

keyset pagination (键集分页) 保留原来的筛选和排序，把上一页最后一行的完整排序键存成 cursor (游标)。升序查询从比游标**严格更大**的键开始，对应[有序查找的 upper_bound](#%E8%BE%B9%E7%95%8C%E6%9F%A5%E6%89%BE%EF%BC%9Alower_bound%20%E4%B8%8E%20upper_bound)。图中新插入的 39 落在游标之前，因此不会补读。若列表稳定且需要按页码直跳，偏移分页更直接。

转到导出 worker。不同事件可能在同一时刻发生，所以 `account_events` 要用 `(occurred_at, event_id)` 一起排序。只保存时间，翻页恰好停在同一时刻的一批事件中间时，就不知道这一批读到了哪一条。

~~~sql
SELECT event_id, occurred_at
FROM account_events
WHERE account_id = :account_id
  AND occurred_at >= :start_at AND occurred_at < :end_at
  AND (occurred_at, event_id) > (:after_time, :after_id)   -- 第一页省略这一行
ORDER BY occurred_at, event_id
LIMIT :limit;
~~~

`(occurred_at, event_id) > (:after_time, :after_id)` 是 row value comparison (行值比较)，先比时间，相等时再比事件 ID，与这里两列都升序的 `ORDER BY` 一致。例子取第二季度 `[2026-04-01T00:00:00Z, 2026-07-01T00:00:00Z)`，包括起点，排除结束点。`:name` 表示由应用绑定的参数。

这个构造要成立，排序键必须满足三个条件：

1. **完整排序键唯一。** `occurred_at` 可能重复，所以要接上唯一的 `event_id`。没有唯一的末位键，同一时刻的几行在页边界上没有确定的先后，游标无法区分“读过的”和“没读过的”。
2. **排序键非空。** 行值比较若要靠含 NULL 的列区分先后，结果就是 UNKNOWN，续读时可能漏行。
3. **排序键写入后不改。** 某行的键在扫描期间改变，它可能被读两次或一次也读不到。

游标取**本页最后一行按排序键顺序排列的字段**。上面的 SQL 返回列顺序是 `event_id, occurred_at`，构造游标时要按排序键重排成 `(occurred_at, event_id)`，不能把整行原样当游标。

> [!example] 页大小 2 时的游标
> 为了逐行检查，把页大小从 100 缩到 2。三条都是 `acct-17` 在 2026-04-01 的事件，以下时间为 UTC：`(event_id=100, 10:00)`、`(101, 10:00)`、`(102, 10:01)`。
>
> - 第一页返回 100、101，游标是最后一行的 `(10:00, 101)`。
> - 第二页条件 `(occurred_at, event_id) > (10:00, 101)`，排除同一时刻且 ID 不超过 101 的两条，只返回 102。返回 1 行意味着这次查询所见的候选已取完。
> - 若游标错取成 `(10:00, 100)`，第二页会返回 101、102，101 被重复读出。

如果排序改为 `occurred_at DESC, event_id ASC`，时间更早的排在后面，同一时间则是 ID 更大的排在后面。续页条件要把两个方向展开成 `(occurred_at < :t OR (occurred_at = :t AND event_id > :id))`。对上面的升序查询，可以用 `(account_id, occurred_at, event_id)` 先找账户区间，再按顺序续读，见[从过滤和排序推导索引列序](#%E5%A4%8D%E5%90%88%E7%B4%A2%E5%BC%95%E7%9A%84%E5%88%97%E5%BA%8F%E6%80%8E%E6%A0%B7%E5%AE%9A%EF%BC%9F)。

一次完整扫到结束时，**全程存在、始终符合筛选条件且排序键没变的行恰好返回一次**。还没读到就被删除的行可能消失，在游标之前新插入的行也不会补读。如果要保证读到某时刻的每一行，还得让[所有页来自同一快照](#%E6%AF%8F%E9%A1%B5%E7%9F%AD%E4%BA%8B%E5%8A%A1%EF%BC%8C%E8%BF%98%E6%98%AF%E6%89%80%E6%9C%89%E9%A1%B5%E5%90%8C%E4%B8%80%E4%B8%AA%E5%BF%AB%E7%85%A7%EF%BC%9F)。

### 集合 API 的分页契约

worker 直接执行 `LIMIT n`，看到短页就知道这条查询所见的结果已取完。API 客户端只看得见响应，服务也可能为控制耗时而少返回几条。因此 API 要明说客户端怎么续页、收到什么才算结束。

- **页大小。** 默认值和上限，例如默认 20、最大 100；下面的演示显式传 `limit=2`。
- **确定性排序。** 完整排序键唯一，同一批结果行的相对顺序由该键决定。
- **显式结束信号。** 例如 `next_cursor` 是必返回字段，最后一页返回 JSON `null`。客户端只在看到结束信号时停止。
- **短页不等于结束。** 服务端可能因资源上限少返回几项，但仍给出游标；客户端只凭“这一页不满”就停，会漏项。
- **不透明游标。** 客户端原样传回，不解析也不拼接。续页可以在允许范围内改 `limit`；筛选条件或排序变了，就要从第一页重新开始。
- **游标绑定上下文。** 游标里（或服务端按游标查到的记录里）绑定筛选条件、授权范围、过期时间和最后一行的完整排序键。未知或过期的游标返回错误（例如 `400`），提示调用方从头开始。
- **每页重新授权。** 游标不是授权凭据；权限可能在两页之间被撤销。

下面是报表列表的两页（报表 40、41 及其标题是合成数据）：

~~~http
GET /v1/accounts/acct-17/reports?limit=2 HTTP/1.1
Accept: application/json
~~~

~~~json
{"items":[{"id":40,"title":"Weekly digest"},{"id":41,"title":"Monthly overview"}],"next_cursor":"opaque-token-A"}
~~~

~~~http
GET /v1/accounts/acct-17/reports?limit=2&cursor=opaque-token-A HTTP/1.1
Accept: application/json
~~~

~~~json
{"items":[{"id":42,"title":"Service health"}],"next_cursor":null}
~~~

第一页读到 41，服务将排序键 `41` 和筛选上下文绑定到 `opaque-token-A`。客户端把它原样传回来，服务据此继续查 `id > 41`。第二页返回 42，客户端看到 `next_cursor: null` 才停止。如果游标内部只存偏移量 2，即使客户端用法完全相同，删除 40 后也还是会漏掉 42。

结束信号的写法因规范而异。Google AIP-158 规定最后一页的 `next_page_token` 为空字符串，并要求续页时除页大小外的参数与首页一致。选哪种写法都行，关键是写进契约、写进 schema（`next_cursor` 必填且允许 `null`），并作为兼容约束对待：改变结束标志会破坏已有调用方。错误怎样表示、契约怎样演进，见[怎样让调用方可靠地判断 API 的成功、失败和变化？](#37.%20%E6%80%8E%E6%A0%B7%E8%AE%A9%E8%B0%83%E7%94%A8%E6%96%B9%E5%8F%AF%E9%9D%A0%E5%9C%B0%E5%88%A4%E6%96%AD%20API%20%E7%9A%84%E6%88%90%E5%8A%9F%E3%80%81%E5%A4%B1%E8%B4%A5%E5%92%8C%E5%8F%98%E5%8C%96%EF%BC%9F)。前端长列表怎样使用这类游标，是[长列表的成本在哪里，分页和虚拟化各省掉什么？](../../frontend/delivery/long-lists-pagination-and-virtualization.md)的应用。

### 后台批量读取：页预算与“宁可失败不截断”

API 可以把游标交给下一次请求，后台导出却要在一次任务预算内读完。继续读到短页很简单，但范围过大时会长时间占用 worker。这里从已授权、已持久化的任务记录读取范围和页预算，以每页 100 行、最多 12 次查询为例。达到上限仍未证明读完就报告失败。

~~~python
PAGE_SIZE = 100
MAX_PAGE_BUDGET = 12

def iter_job_pages(job_id):
    job = load_authorized_export_job(job_id)   # 从数据库读任务并复查权限
    if not 1 <= job.max_pages <= MAX_PAGE_BUDGET:
        raise InvalidJobBudget(job_id)
    after = None
    for page_number in range(1, job.max_pages + 1):
        rows = load_account_page(               # 每页一个新会话与短事务
            job.account_id, job.start_at, job.end_at,
            after=after, limit=PAGE_SIZE,
        )
        if len(rows) < PAGE_SIZE:
            yield rows
            return                              # 短页：这个范围读完了
        if page_number == job.max_pages:
            raise RangeExceeded(job_id)         # 页预算用完且这一页仍满
        yield rows
        last = rows[-1]
        after = (last.occurred_at, last.event_id)
~~~

假设扫描期间集合稳定。若有 1,199 行，前 11 页各 100 行，第 12 页 99 行，可以确认读完。恰好 1,200 行时，第 12 页满页，和还有第 1,201 行的情况无法区分。代码在交出最后一页之前抛出“范围超限”。如果契约必须接受恰好 1,200 行，可以在最后一次查询中多取一行作探测。

迭代失败时，调用方丢弃未发布的部分输出。若已在对象存储留下私有产物，按[孤儿对象的删除条件](#%E5%AD%A4%E5%84%BF%E5%AF%B9%E8%B1%A1%E4%BB%80%E4%B9%88%E6%97%B6%E5%80%99%E6%89%8D%E8%83%BD%E5%88%A0%EF%BC%9F)清理。正常读完且产物写好后，worker 要[在同一事务中条件提交成功状态、结果引用和完成通知](#%E6%88%90%E5%8A%9F%E6%8F%90%E4%BA%A4%EF%BC%9A%E5%8F%AA%E6%9C%89%E4%B8%80%E8%A1%8C%E5%8A%A0%E4%B8%80%E6%AC%A1%E7%A1%AE%E8%AE%A4%E7%9A%84%E6%8F%90%E4%BA%A4%E6%89%8D%E7%AE%97%E6%95%B0)。成功路径上，这笔事务确认提交后才[向 broker 发出消费者 ACK](#consumer%20ACK%20%E7%9A%84%E8%A7%84%E5%88%99)。

### 每页短事务，还是所有页同一个快照？

如果报表要求重现开始时的集合，那么已经在集合中、却在后面一页读到之前被删除的行也必须交付。PostgreSQL 的 [Read Committed (读已提交)](#%E5%BF%AB%E7%85%A7%E4%BB%8E%E4%BB%80%E4%B9%88%E6%97%B6%E5%80%99%E5%BC%80%E5%A7%8B%EF%BC%9F) 为每条查询取新快照。即使 12 次查询都放进同一笔 Read Committed 事务，也可能看到 12 个时间点。要保留开始时的集合，需要固定快照或读取保存下来的历史版本。

| 选择 | 得到什么 | 代价 |
| --- | --- | --- |
| 每页短事务（本例默认） | 读完一页先还连接，再格式化、压缩、写出 | 各页可以来自不同快照，续读保证只适用于全程符合条件且键值稳定的行 |
| 一笔有界的 Repeatable Read (可重复读) 事务覆盖所有页 | 所有页复用事务中首次查询取得的快照 | 一条连接从第一页一直占到最后一页结束，包括页与页之间的处理时间。长事务还会推迟旧行版本的清理 |
| 版本化快照（按快照版本或截至时间读取） | 每页仍可短事务，结果对应一个固定版本 | 数据模型要保存版本，读取要带版本条件 |

改成流式读取时尤其要算清第二种代价。若 worker 一直持有数据库游标，边读边把行推给压缩和写出，下游一慢，背压就沿管线传回读取端：读取暂停，但事务和连接还开着。于是“下游慢”直接变成“连接被占更久”，要计入连接池与 worker 执行槽的预算。背压怎样逐段传回源头，见[流怎样把“慢下来”逐段传回源头，中途失败又留下什么？](#20.%20%E6%B5%81%E6%80%8E%E6%A0%B7%E6%8A%8A%E2%80%9C%E6%85%A2%E4%B8%8B%E6%9D%A5%E2%80%9D%E9%80%90%E6%AE%B5%E4%BC%A0%E5%9B%9E%E6%BA%90%E5%A4%B4%EF%BC%8C%E4%B8%AD%E9%80%94%E5%A4%B1%E8%B4%A5%E5%8F%88%E7%95%99%E4%B8%8B%E4%BB%80%E4%B9%88%EF%BC%9F)。确需同一快照时，明确选择有界长事务或版本化快照并核算代价，不要悄悄把短事务分页换成长游标。

跨 HTTP 请求若也承诺固定快照，服务续页时得能重新定位所需的数据版本。以报表 42 为例，如果它在第一、二页之间被删了，只查当前表并加 `updated_at <= 截至时间` 仍找不到 42。游标可以记录快照版本或截至时间，前提是数据源能按它读回历史状态。

### 读对之后，重复读取交给缓存

分页使长列表可以分批读。若访问主要集中在报表 42 的同一份展示内容上，仍会有很多相同的查询。下一章考虑复用已经读过的表示，回答[加了缓存之后，读到的数据最多会旧多久？](#30.%20%E5%8A%A0%E4%BA%86%E7%BC%93%E5%AD%98%E4%B9%8B%E5%90%8E%EF%BC%8C%E8%AF%BB%E5%88%B0%E7%9A%84%E6%95%B0%E6%8D%AE%E6%9C%80%E5%A4%9A%E4%BC%9A%E6%97%A7%E5%A4%9A%E4%B9%85%EF%BC%9F)

> [!info]- 来源
> - `LIMIT`/`OFFSET` 需要唯一稳定排序，`OFFSET` 跳过的行仍要计算：[PostgreSQL 18, LIMIT and OFFSET](https://www.postgresql.org/docs/18/queries-limit.html)，§7.6；行值比较从左到右逐列比较：[Row Constructor Comparison](https://www.postgresql.org/docs/18/functions-comparisons.html#ROW-WISE-COMPARISON)，§9.25.5。核对于 2026-11-12。
> - 长事务持有的旧快照会阻止清理仍可能对它可见的旧行版本：[PostgreSQL 18, Routine Vacuuming](https://www.postgresql.org/docs/18/routine-vacuuming.html)，§24.1.2 Recovering Disk Space，核对于 2026-11-26。
> - Read Committed 每条语句取快照、Repeatable Read 在事务内保持同一快照：[PostgreSQL 18, SET TRANSACTION](https://www.postgresql.org/docs/18/sql-set-transaction.html)，`ISOLATION LEVEL`，核对于 2026-11-12。
> - 不透明 page token、除页大小外续页参数须一致、最后一页 `next_page_token` 为空、短页不代表结束：[Google AIP-158, Pagination](https://google.aip.dev/158)，2019-02-18，Guidance，核对于 2026-11-12。
> - 偏移游标在删除后漏项、`[40, 41] → [42] + null` 两页回放、页大小 2 的游标例、12 页 × 100 行预算均为本章合成设定，结果为手算。
## 30. 加了缓存之后，读到的数据最多会旧多久？

上一章的列表读到了报表 42。接下来很多人反复打开同一份报表，可以把展示内容暂存在 Redis，省掉重复的数据库查询。如果有人刚更新报表，从提交到读者再也读不到旧版，最长要等多久？先跟一位读者经历未命中、回源、回填，再看更新会在哪两步之间插进来。

### cache-aside：应用怎样读写缓存

读取量小或必须读到当前状态时，直接查数据库更省事。如果有几百次请求读取同一份报表表示，每次回源都会重复查询。cache-aside (旁路缓存) 让应用在未命中时查询并回填，供后续请求复用。应用也要管理缓存键、失效和陈旧窗口。

- **读：** 先 `GET` 缓存，命中就用缓存值。未命中就读数据库，再用 `SET key value EX 秒数` 回填。这里的 time to live (生存时间，TTL) 限定 Redis 键从写入到到期的时长。
- **写：** 在数据库事务里更新并提交，然后 `DEL` 受影响的缓存键，让下一次读取回源。

数据库始终是权威来源，缓存只是一份可能落后的副本。这决定了哪些读取能走缓存：允许短暂陈旧的展示读取可以；后台任务的状态和结果引用、授权决定、余额这类必须反映当前事实的读取，直接读权威库。

错误也不能混进“未命中”或“不存在”：数据库报错、缓存报错都不能伪装成 `not-found` 返回；缓存回填失败时，已经从数据库读到的结果照常返回，只记录这次回填失败。

### 案例：报表 42 的语言变体

报表 42 属于账户 `acct-17`，展示内容按语言生成，同一种语言的表示可以由多个获准的主体共享。中文表示的缓存键是：

~~~text
report:v1:acct-17:42:zh-CN
~~~

`v1` 是缓存**格式**版本，之后依次是账户、报表和语言。数据库提交更新时，报表**内容**从 v3 变成 v4，`zh-CN` 的键名仍是上面这一条。下文的 TTL 取 30 秒，版本和时刻均为教学设定。

### 缓存键要覆盖哪些维度？

**规则：缓存键必须覆盖所有会改变这份表示的输入。** 本例的表示随账户、报表、语言和格式版本变化，所以四者都进键。漏掉任一维度，一份表示就会被交给不该拿到它的请求，例如把 `en-US` 的内容返回给要 `zh-CN` 的读者，或把 `acct-17` 的内容返回给别的账户。

缓存键不是授权凭据。每次请求都先验证当前主体能否读取 `acct-17` 的报表 42，再查缓存；命中只省掉数据库读取，不省掉授权检查。为什么每次都要重新授权，见[服务怎样逐次确认这个主体能对这份资源做这个动作？](#36.%20%E6%9C%8D%E5%8A%A1%E6%80%8E%E6%A0%B7%E9%80%90%E6%AC%A1%E7%A1%AE%E8%AE%A4%E8%BF%99%E4%B8%AA%E4%B8%BB%E4%BD%93%E8%83%BD%E5%AF%B9%E8%BF%99%E4%BB%BD%E8%B5%84%E6%BA%90%E5%81%9A%E8%BF%99%E4%B8%AA%E5%8A%A8%E4%BD%9C%EF%BC%9F)。

共享表示与按主体过滤的表示要区别对待：

- **缓存共享表示（本例）：** 缓存值不含主体专属字段。若不同角色能看到的字段不同，命中或回源后都按同一条权限规则筛选字段。
- **缓存已按主体过滤的最终响应：** 键还必须包含主体和权限版本；权限变化时，旧表示要随之失效。

### 能不能缓存“不存在”？

只缓存查到的报表时，一个反复被请求的已删除报表仍会次次回源。数据库明确确认报表不存在后，可以短时缓存一个 `not-found`，这叫 negative caching (负缓存)。查询出错、超时仍要按失败处理。不存在的 ID 很少被重查、或新建对象必须立刻可见时，继续回源可省下这份状态和失效逻辑。

创建报表时，也要清除可能留下的负缓存。一个在创建前查到“不存在”的请求却可能到创建后才完成回填，让新对象暂时不可见。下面沿用已有报表从 v3 更新到 v4 的例子，看看同一种迟到回填怎样发生。

### 写入后先提交还是先删缓存？

**规则：先提交数据库事务，再删除该资源的所有表示键。**

若先删键、后提交，读者可能正好在两步之间未命中。它回源只能看到已提交的 v3，便把 v3 写回缓存。随后数据库提交 v4，缓存里的 v3 仍然可以被命中。

先提交再删避免了这个顺序，但还要做到两点：

- **删全所有变体。** 删除该账户、该报表的所有语言表示和负缓存键，而不只是当前请求的 `zh-CN`。语言集合有界时可以逐一生成键；存在按主体过滤的表示时，还要覆盖它们。
- **补上两系统之间的缺口。** 数据库提交后，进程可能在 Redis `DEL` 成功前崩溃。若靠到期已能满足下文的陈旧上界，直接删键就够了。若要让失效在重启后仍可重试，就让失效意图随业务更新一同提交，由中继执行删除。删除成功前仍可能命中旧值。见[事务发件箱怎样补上双写缺口](#%E6%95%B0%E6%8D%AE%E5%BA%93%E5%92%8C%E6%B6%88%E6%81%AF%E4%BB%A3%E7%90%86%E4%B9%8B%E9%97%B4%E7%9A%84%E7%BC%BA%E5%8F%A3%E6%80%8E%E6%A0%B7%E8%A1%A5%E4%B8%8A%EF%BC%9F)。

先提交再删仍挡不住一种情况：删除之前就已读到旧值、删除之后才回填的读取。下一节专门看它。

### TTL 为什么不是一致性保证？

`SET ... EX 30` 给缓存条目 30 秒的寿命，计时从 Redis 接受回填时开始。要知道它在数据库更新后还能被命中多久，还得算上旧值从数据库提交到回填成功之间的间隔。

一条具体的时序（相对秒数）：

1. `t=0`：读者 R 缓存未命中，从数据库读到 v3，还没来得及回填。
2. `t=1`：写者 W 提交 v4，随后 `DEL` 缓存键。键此时为空，但 R 内存里的 v3 收不回来。
3. `t=3`：R 把 v3 写进空键，`EX 30` 从此刻开始计时。
4. 若没有其他写入，键约在 `t=33` 到期，距 v4 提交约 `(3 + 30) − 1 = 32` 秒。

![在途读取在写入失效后回填旧版本 v3，并从回填时刻重新开始 30 秒 TTL](../../engineering-foundations/data/resources/caching-and-redis-stale-refill-timeline.svg)

图中右栏跟踪 Redis 里的键。提交后的头两秒键是空的，迟到回填后才又能命中 v3。缩短 TTL 可以提前第 4 步的到期时刻，迟到回填仍可能发生。

### 陈旧上界 D + T 在什么条件下成立？

以一次数据库提交为起点，已经在缓存里的旧条目可能继续存活，之后也可能回填比这次提交更旧的版本。要界定旧值最后一次能被命中的时刻，就要分别限制迟到回填和条目的寿命。

**D：提交之后，旧表示仍可能被成功写入缓存的最长时间。** D 必须覆盖所有可能读到旧值并回填的路径：

- 读到旧值的来源，例如提交前开始的事务快照、尚未同步的只读副本；
- 应用里的排队、重试，以及 Redis 接受写入前的延迟；
- 已经发出、在截止时间之后才抵达的写入：调用方停止等待后，这笔写仍可能成功。要保证 D，回填路径必须能丢弃或拒绝超出期限的旧值。

**T：所有可能含旧值的键的期限上限。** 需要同时满足：

- 每次成功写入都设置不超过 T 的 TTL；
- 提交时已经存在的旧条目，剩余 TTL 也不超过 T；
- 命中不续期，不用滑动过期，也不用保留旧期限的写法把某个条目的期限延长到超过 T。

提交时已经存在的旧条目最迟在 T 后到期。提交后写入的旧条目最迟在 D 时回填，再存活至多 T。两种情况取较晚者，**最后一次旧值命中不晚于提交后 D + T**。这里量的是缓存检查条目时的时间，假定时钟正常推进，并按缓存的过期检查粒度计算。

如果每条回填路径都能保证 `zh-CN` 的旧版最多在提交后 2 秒写入，且 TTL 至多 30 秒，那么 D = 2 秒、T = 30 秒，陈旧上界才是 32 秒。上图的 32 秒只记录了一次回填的结果。要给全部表示承诺上界，必须把每一种语言或权限变体的回填路径都算进去。

反过来，**若无法证明 D 有上限，TTL 不提供任何全程的陈旧上界。** 例如回填可能被无限重试，或者回填来源是延迟没有上限的副本。

### 版本号和 read-your-writes 能保证什么？

上面的上界允许读到旧版，只限制最迟何时还能读到。另一种目标是避免已经写入缓存的 v4 被迟到的 v3 覆盖。把比较版本和写入作为同一步，看到已有 v4 时就拒绝 v3。不过比较只发生在写缓存时，而且需要有版本可比。

- v4 已提交、失效尚未执行时，缓存里仍是 v3，读者直接命中 v3，版本比较根本没有发生；
- `DEL` 之后键为空，没有 v4 可供比较，迟到的 v3 回填照样成功；
- 版本标记若也放在可淘汰的缓存里，它可能和值一起被淘汰。

刚保存 v4 的写入者如果马上又看到 v3，会以为保存没成功。read-your-writes (读己之写) 给这个写入者一个最低版本 v4。可以直接查询能看到该提交的权威库，也可以让客户端或会话携带这个最低版本，缓存命中 v4 或更新版本时才复用。

如果每个请求都必须看到读取前已完成的提交，可以走权威读。若仍想复用本例的数据缓存，就要在读取时取得与数据库提交一致的持久版本门槛，并据此筛选缓存命中。门槛若随缓存一起被淘汰，或者在数据库提交后才异步更新，仍可能把 v3 交给读者。前端保存成功后遇到的旧响应，见[服务端数据怎样缓存、刷新和乐观更新，迟到的响应又归谁？](../../frontend/ui-state/server-state-and-optimistic-updates.md)。

### 怎样测量缓存实际有多旧？

缓存条目的写入时刻（fill time）只能量出条目已驻留多久，不是数据年龄：上面的 v3 在 `t=3` 才写入，但它从 `t=1` 起就已过时。Redis 的 `TTL` 命令报告的是剩余寿命，同样不是数据年龄。

要观察实际陈旧窗口，就抽样比较同一份表示的缓存版本与权威库版本，记录何时发现差异、何时恢复一致。抽样给出观测结果，承诺上界仍要核对所有迟到回填和 TTL 条件。再按语言等变体检查失效结果，就能分辨是 `DEL` 失败，还是删除之后有旧值重新回填。

### 热门键过期时，怎样避免回源放大？

一个热门键过期时，100 个并发请求可能都在首个回填完成前查到未命中。本来一笔查询的结果可以共用，却发出了 100 笔相同的查询。要看的容量指标是同一时刻有多少次回源。

- **TTL 加随机抖动**能把许多不同键的到期时间错开，但拆不散同一个热门键在同一刻到期的请求。
- **single-flight (单飞请求合并)**：同一进程内的同键请求只让一个调用者回源，其他调用者共享结果，也会一起等待该查询。回源流量小、数据库有余量时，各请求独立读库可省下合并状态。
- **跨进程的租约锁**：如果有 10 个进程同时在等同一个键，进程内合并仍可能产生 10 次回源。超出数据库预算时，把回源资格放进共享的 Redis，由各进程竞争同一把租约锁。回源查询仍走数据库，等待者则多了查锁和复查缓存的往返。步骤如下：
  1. `GET` 未命中后，用 `SET lock-key unique-token NX PX lease-ms` 领锁。`NX` 表示只在锁键不存在时写入，`PX` 以毫秒设期限；`unique-token` 每次领取都重新生成。
  2. 领到锁后**再 `GET` 一次缓存**：前一位持有者可能刚回填完并释放了锁。复查命中就直接用（照样按当前权限生成响应），释放自己的锁，不再查库。只有复查仍未命中才回源并回填。
  3. 没领到锁的调用者在请求截止时间内重查缓存；拿不到值就按回源预算等待、失败或回退。
  4. 释放锁必须**原子地**比较 token 并只删除自己的锁。不能先 `GET` 比对、再单独 `DEL`：两步之间租约可能到期、被别人领走，旧持有者会删掉新锁。

这把锁只减少重复工作，不保证正确性：一次加载若超过租约期限，第二个加载者就会开始。需要保证“同一时刻只有一个执行者生效”时，要靠在提交处检查单调递增代次的 fencing (栅栏)，见[栅栏怎样挡住醒来的旧 worker](#%E6%A0%85%E6%A0%8F%EF%BC%9A%E6%80%8E%E6%A0%B7%E6%8C%A1%E4%BD%8F%E9%86%92%E6%9D%A5%E7%9A%84%E6%97%A7%20worker%EF%BC%9F)。

### 内存满或 Redis 不可达时怎么办？

**淘汰只是未命中。** Redis 达到内存上限后，按所选 eviction (淘汰) 策略在 TTL 到期前移除键，读者照常未命中、回源。淘汰策略背后的数据结构见[怎样同时按键查找并维护最近使用顺序？](#4.%20%E6%80%8E%E6%A0%B7%E5%90%8C%E6%97%B6%E6%8C%89%E9%94%AE%E6%9F%A5%E6%89%BE%E5%B9%B6%E7%BB%B4%E6%8A%A4%E6%9C%80%E8%BF%91%E4%BD%BF%E7%94%A8%E9%A1%BA%E5%BA%8F%EF%BC%9F)。若配置为 `noeviction`，新写入可能直接报错；这时已从数据库读到的结果照常返回，只记录回填失败。

**不可达不是未命中。** Redis 连接失败时，`GET` 报的是错误。可以回源，但要有上限：在请求截止时间、回源并发上限和数据库连接预算之内；超出就返回暂时不可用。所有进程同时回源会迅速吃满连接池，回源流量要按[ORM 会话怎样借用连接，连接池为什么会耗尽？](#28.%20ORM%20%E4%BC%9A%E8%AF%9D%E6%80%8E%E6%A0%B7%E5%80%9F%E7%94%A8%E8%BF%9E%E6%8E%A5%EF%BC%8C%E8%BF%9E%E6%8E%A5%E6%B1%A0%E4%B8%BA%E4%BB%80%E4%B9%88%E4%BC%9A%E8%80%97%E5%B0%BD%EF%BC%9F)里的连接预算核算。只有确实另存了本地快照、端点允许返回陈旧数据、并且能核对快照年龄时，才考虑在 Redis 故障期间返回快照。

要分辨“缓存缺失”和“数据库变慢”，分开观测命中、未命中、Redis 命令失败、淘汰次数、回源量和连接池等待时间。

> [!info] 实例：本章用到的 Redis 命令（Redis 8.4，核对于 2026-11-12）
> - `SET key value EX 秒数` / `PX 毫秒数` 设期限；成功的 `SET` 默认丢弃旧 TTL。Redis 6.0 起的 `KEEPTTL` 选项保留旧期限——这正是 T 的条件要防的“保留超过 T 的旧期限”。
> - `NX` 只在键不存在时写入；`TTL` 返回剩余寿命。
> - 比较 token 后删除原可用服务端 Lua 原子完成。Redis 8.4 的 `DELEX lock-key IFEQ unique-token` 保留同样的条件删除，省掉自维护脚本。需兼容旧版本时继续用 Lua。
> - Redis 8.4 源码在 `now > when` 时才判定键过期，所以恰好在到期毫秒仍可能读到值；上文因此写“约 `t=33` 到期”。

### 缓存挡不住写入与数据总量

缓存可以省掉对报表 42 的重复查询。报表更新、任务状态写入和历史数据仍由数据库承载。下一章从这里接手，判断[是单库总容量已经不足，还是少数账户把负载挤在一个库上](#31.%20%E5%8D%95%E5%BA%93%E6%8E%A5%E8%BF%91%E4%B8%8A%E9%99%90%E6%97%B6%EF%BC%8C%E6%80%8E%E6%A0%B7%E9%80%89%E5%88%86%E7%89%87%E9%94%AE%E5%B9%B6%E5%8C%BA%E5%88%86%E6%80%BB%E5%AE%B9%E9%87%8F%E4%B8%8D%E8%B6%B3%E4%B8%8E%E7%83%AD%E7%82%B9%EF%BC%9F)。

> [!info]- 来源
> - cache-aside 的未命中回源、回填、写后失效、TTL 与热门键并发回源：[Redis, Cache-aside](https://redis.io/docs/latest/develop/use-cases/cache-aside/)，`Why the problem is hard`、`How Redis supports the solution`，核对于 2026-11-12。在途旧值回填竞态与 D + T 推导是本章按明确事件顺序推出的应用条件，不是 Redis 的承诺。
> - 负缓存为不存在的结果单设保留期的产品实例：[Google Cloud CDN, Use negative caching](https://docs.cloud.google.com/cdn/docs/using-negative-caching)，`Status codes and default TTLs`。本章在应用层只缓存权威查询确认的不存在结果。
> - `SET` 的 `EX`、`PX`、`NX`、`KEEPTTL`（6.0 起）与默认丢弃旧 TTL：[Redis, SET](https://redis.io/docs/latest/commands/set/)；删除与剩余寿命：[DEL](https://redis.io/docs/latest/commands/del/)、[TTL](https://redis.io/docs/latest/commands/ttl/)。核对于 2026-11-12。
> - 内存上限、淘汰策略、`noeviction` 下拒绝写入、用 `INFO` 查看淘汰与拒绝计数：[Redis, Key eviction](https://redis.io/docs/latest/develop/reference/eviction/)，`Using maxmemory`、`Eviction policies`、`Using the INFO command`，核对于 2026-11-12。
> - 单实例 `SET ... NX PX` 锁、唯一 token、比较 token 后释放与 Lua 做法：[Redis, Distributed Locks](https://redis.io/docs/latest/develop/clients/patterns/distributed-locks/)，`Correct Implementation with a Single Instance`。Redis 8.4 起的条件删除见 [DELEX](https://redis.io/docs/latest/commands/delex/) 的 `IFEQ` 参数。领锁后复查缓存是本章的应用步骤。
> - 进程内同键调用共用一次执行及其结果：[Go x/sync, singleflight.Group.Do](https://pkg.go.dev/golang.org/x/sync/singleflight#Group.Do)。“10 个进程各一次”为该执行约定下的合成上限。
> - 过期判定 `now > when`：[Redis 8.4.0 `keyIsExpired`](https://github.com/redis/redis/blob/8.4.0/src/db.c#L2475-L2483)。
> - D 要覆盖的旧值来源：旧事务快照在 Repeatable Read 下继续看见事务开始前的版本，[PostgreSQL 18, Transaction Isolation](https://www.postgresql.org/docs/18/transaction-iso.html)，§13.2；副本未同步时回源可能填入旧值，[Microsoft, Caching guidance](https://learn.microsoft.com/en-us/azure/architecture/best-practices/caching#caching-and-eventual-consistency)，`Caching and eventual consistency`。核对于 2026-11-12。
> - 在途旧回填覆盖新值、版本记录随键淘汰而丢失：[Meta, Cache made consistent](https://engineering.fb.com/2022/06/08/core-infra/cache-made-consistent/)，开头的失效竞态与 version field 反例，2022-06-08。它支持“版本比较不等于最新读取”，不提供本例的强一致协议。
> - 缓存失效与数据库更新的双写缺口、outbox 把两者写进同一事务并处理重复：[AWS, Transactional outbox pattern](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/transactional-outbox.html)，`Intent`、`Motivation`、`Issues and considerations`，核对于 2026-11-12。
> - 缓存键、TTL 30 秒、v3/v4 与时间线数值为本章合成设定，32 秒为手算，未连接 Redis 实测。
## 31. 单库接近上限时，怎样选分片键并区分总容量不足与热点？

缓存减少了重复读，写入和数据总量仍可能压到单库的上限。若优化查询、升级实例或分流可接受稍旧结果的读取之后，主库仍扛不住写入，或数据已无法在维护窗口内处理完，就考虑把不同的数据放到不同库。先找出哪些数据必须一起查询或提交，再判断扩容要搬哪些键。

### 案例：一个按账户分库的报表服务

报表服务按账户保存报表、作业状态和幂等结果。`acct-17` 当前在节点 B，B 超过写入安全目标，团队考虑加节点 D。下文用这一个账户说明放置算法怎样算出目标，再看把它搬走是否能缓解 B 的超载。节点、哈希值和负载均为合成输入。

### 分片键决定哪些操作仍是本地事务

shard key (分片键) 是把数据划到各个分片的输入。选择它时，要从前几章已经明确的访问路径和事务边界倒推。

- **路由：** 带着分片键的请求能直接找到目标库。
- **事务边界：** 只有同一个库里的写入能由一笔本地事务原子提交。
- **唯一性范围：** 唯一约束只在一个库内裁决。

本例选 `account_id`。按账户列出报表、查询幂等结果、改作业状态都能直接定位；报表 42、相关作业和该账户的操作记录在同一个库里，账户内的一组更新仍由一笔本地事务提交。主线前几章的条件写和唯一裁决因此在账户内照常成立。

还要重新确认作业编号的作用域。如果它只需在账户内唯一，用 `UNIQUE (account_id, job_id)` 表达这条规则。若必须在全系统唯一，要有全局的命名或分配规则。发生在 B、D 两个库里的独立插入各自只查本库的 `UNIQUE (job_id)`，因此即使 ID 相同，两边也可能都成功。

### 逻辑分片、物理节点与复制各解决什么？

三个概念经常被混用：

| 概念 | 是什么 | 改变它意味着什么 |
| --- | --- | --- |
| logical shard (逻辑分片) | 按分片键划出的一组数据 | 改分片边界可能使某些账户换分片 |
| physical node (物理节点) | 承载数据的机器或数据库服务端点 | 一个节点可以承载多个分片，也可以把同一组数据搬到另一节点 |
| replication (复制) | 为同一份数据保留冗余副本 | 在单写者架构中支持故障切换或分摊读流量 |

给 B 加只读副本，可以分担可接受副本结果的查询。同一账户的写入依然落到原写主。把不同账户放到不同节点，才能让这些账户的主数据和写入分别占用不同节点的容量。

### 分片之后，哪些请求变贵，哪些保证消失？

**不带分片键的请求。** 请求只带报表 ID 时，先通过资源目录查出它属于哪个账户，或从 ID 得到可验证的路由信息。若两者都没有，就得 scatter-gather (散播后汇总)，向可能持有数据的分片发请求。若必须等齐所有分片，最慢的一个就决定整次请求何时能完成。

**路由不是授权。** 路由只回答“数据在哪”，不回答“这个主体能不能碰它”。服务仍要根据认证主体和资源关系验证对 `acct-17` 报表 42 的权限；路由目录不是授权名单，路由缓存命中也不能跳过授权。

**跨分片写需要额外协调。** 例如，把报表从一个账户转交给另一个账户。若两个账户分属不同库，先在源库删除并提交，目标库写入失败时，报表就会暂时从两边消失。尽量用分片键把必须一起改的数据放在同一个库。一项业务若必须跨库，还要决定能否让中间状态暂时存在。

- 必须一起提交时，two-phase commit (两阶段提交，2PC) 让两库先进入 prepared 状态，承诺能按最后决定完成提交或撤销。协调者得到两边的承诺后才能决定提交。等待决定时，参与者仍持有锁，协调者故障可能延长这段等待。
- 业务容许中间状态时，可以把转交做成可恢复的分步流程，用 [outbox](#41.%20%E8%80%97%E6%97%B6%E4%BB%BB%E5%8A%A1%E6%80%8E%E6%A0%B7%E6%8C%81%E4%B9%85%E5%8F%97%E7%90%86%EF%BC%8C%E5%94%A4%E9%86%92%E6%B6%88%E6%81%AF%E6%80%8E%E6%A0%B7%E8%A1%A5%E6%8A%95%EF%BC%9F) 持久记录后续动作，失败后再推进。

> [!info]- 网络分区时还能读到什么
> 如果两组节点失去通信，一边可能刚接受了写入，另一边却无法获知。CAP 定理说明，在这种网络分区下，系统无法同时保证 linearizability (线性一致性，即读写符合实时先后) 和 availability (可用性，即每个非故障节点收到的请求都能完成有效响应)。这是跨节点读写在故障时的边界。上面的 2PC 处理的是一笔跨库事务如何达成共同决定。

### 加节点时要搬多少数据？

路由算法决定加节点后哪些账户需要迁移。用同一组账户比较两种算法，教学映射取 `h(acct-n) = n`。本例实际按哈希环放置账户，下面先算取模的结果作对照。

**固定取模。** 三个分片时余数 0/1/2 对应 A/B/C；加入 D 后按 4 取模，余数 0/1/2/3 对应 A/B/C/D。

| 账户 | `h` | `% 3` | `% 4` |
| --- | ---: | --- | --- |
| `acct-17` | 17 | 2 → C | 1 → B |
| `acct-20` | 20 | 2 → C | 0 → A |
| `acct-21` | 21 | 0 → A | 1 → B |
| `acct-35` | 35 | 2 → C | 3 → D |
| `acct-49` | 49 | 1 → B | 1 → B |
| `acct-52` | 52 | 1 → B | 0 → A |
| `acct-65` | 65 | 2 → C | 1 → B |
| `acct-70` | 70 | 1 → B | 2 → C |
| `acct-82` | 82 | 1 → B | 2 → C |

九个键里八个换了目标，只有 `acct-49` 的余数不变。取模容易计算，适合分片数长期稳定、或能整体重建数据的系统；代价是分片数一变，大批键重新映射。

**一致性哈希。** consistent hashing (一致性哈希) 把节点和键都放到一个环形哈希空间上。节点在环上的位置叫 token，键归从自己的位置顺时针遇到的第一个 token 所属的节点。每个 token 因此负责 `(前一个 token, 自己的 token]`。下图用 0–99 的环（A=0、B=33、C=66）演示加入 D=20 后，哪些键会换节点。

![0–99 环上加入 D=20 后，D 只接管 (0, 20]，键 17 与 20 从 B 改归 D，其余键归属不变；取模从 %3 改为 %4 时九个键中八个换目标](resources/sharding-hash-ring-add-node.svg)

加入 D 前，从 17 或 20 顺时针走都会先遇到 B=33。加入 D=20 后，D 接管 `(0, 20]`，这两个键的目标变成 D。九个键当中，环改变 2 个目标，取模改变 8 个。路由端要多维护一份有序的 token 到节点的对应关系。实际搬运量还要按各键占用的字节数计算。

一个节点只占一个 token 时，区间可能长短不一。加入 D 后，A 管 67–99 加位置 0，共 34 个位置，B 管 21–33，共 13 个。virtual node (虚拟节点) 沿用顺时针找 token 的规则，让一个物理节点占据多处位置。例如给 B 加一个 token 78，原来归 A 的 67–78 共 12 个位置就移给 B，A 剩 22 个，B 增到 25 个。多个 token 能调整节点承担的区间，但也让路由表更大，迁移可能涉及更多区间。每个账户仍只归其中一个区间。

环先算出迁移目标。迁移期间，权威目录仍把未切换的账户发给旧库。下面的负载算例只移动 `acct-17`，其余账户暂时留在原处。

### 哈希分片还是范围分区？

| 方式 | 擅长 | 代价 |
| --- | --- | --- |
| 哈希分片 | 按离散键点查；把许多键均匀摊开 | 打散键的范围局部性，范围扫描要访问多个分片 |
| range partitioning (范围分区) | 范围扫描、局部排序、按范围归档 | 递增的时间戳或编号会集中写到当前边界所在的分区 |

报表服务常按账户访问，希望一个账户的报表和任务能留在同一事务里，因此先按 `account_id` 分布。若主要需求变成按发生时间扫描和归档，就要重新权衡范围分区能省下的扫描成本，以及最新时段会集中到一个分区的代价。

### 该重平衡、加节点，还是拆开热键？

扩容前分开看三个量：**所有分片的总负载、每个分片的负载、每个分片里最重的单个键的负载。** 平均值会掩盖偏斜；数据行数也不等于资源消耗，生成报表的写入、状态轮询和索引维护代价各不相同。

下面只用写工作量做一笔合成算例。`1 work` 表示一个等成本的标准化写请求。假设压测后为每个物理节点定下 `1,200 work/s` 的安全目标。

下图展示总量还有余量时 B 为什么仍会过载，以及把 `acct-17` 整体移到新节点 D 后，各节点的负载怎样变化。

![每节点安全目标为 1,200 work/s。搬迁前 B 有 1,600，其中 1,000 来自 acct-17；搬给 D 后 B 剩 600，D 为 1,000，A 和 C 仍各为 700，总负载仍为 3,000](../../engineering-foundations/data/resources/shard-load-before-after.svg)

原来三台的安全目标合计 3,600 work/s，A、C 却各只剩 500 work/s 的余量，接不下整个 `acct-17`。也可以评估把 B 上其他较小账户移到现有节点。若新节点 D 的安全目标只有 900 work/s，搬过去仍会超限。

按观测到的形态判断：

| 形态 | 更可能的瓶颈 | 下一步 |
| --- | --- | --- |
| 多数分片都接近 CPU、I/O、连接或存储的安全上限 | 总容量不足，或单请求成本太高 | 先降请求和索引成本，再加节点或分片；只读副本只帮助允许读副本的流量 |
| 只有一两个分片超限，过热分散在很多键上 | 分配不均，或分区边界不合适 | 移动部分逻辑分片或范围；搬前确认目标在同一资源口径下有余量 |
| 一个账户、设备或时间键独占大部分工作量 | 单热键：加节点、虚拟节点都只是把整个键送给另一个所有者 | 能否在实体内部再按报表或事件切分；不能就限流、缓存、排队或给它独立容量 |
| 存储占满但请求量不高，体积集中在少数账户或范围 | 数据放置或保留策略 | 按字节数、索引体积和增长率估算；必要时归档或调整分区，不用 QPS 代替容量依据 |

单热键有一个拆不掉的上限：一个账户只有一个写所有者。给热账户单独一个分片只能隔离它对邻居的影响，不能让它的写入超过单个所有者的能力。要拆账户内部的键，就得重新决定账户级汇总、幂等唯一性、外键和跨子键事务由谁协调。

生产中的判断依据要按时间窗收集：每个物理节点和逻辑分片的 CPU、I/O、连接数、事务延迟、读写量、数据体积，以及 p95/p99 延迟、限流和锁等待；再用目标负载和安全余量压测，而不是把某一次峰值直接当成容量常数。

### 搬走 acct-17，再进入服务之间的请求

算例为 `acct-17` 找到了有足够余量的目标 D。B 上还有账户正在写，D 也会在搬迁期间出现一份数据。要执行这项迁移，支线接着回答[怎样让 D 追齐提交，并保证写权限只交给一个库](#32.%20%E6%8A%8A%E4%B8%80%E4%B8%AA%E8%B4%A6%E6%88%B7%E6%90%AC%E5%88%B0%E6%96%B0%E5%88%86%E7%89%87%E6%97%B6%EF%BC%8C%E6%80%8E%E6%A0%B7%E4%BF%9D%E8%AF%81%E4%BB%BB%E4%B8%80%E6%97%B6%E5%88%BB%E5%8F%AA%E6%9C%89%E4%B8%80%E4%B8%AA%E5%86%99%E5%85%A5%E8%80%85%EF%BC%9F)。

主线三到此结束。它交给主线四的是条件更新、唯一裁决和事务边界：服务之间交换请求时，幂等、任务领取和栅栏都建立在它们之上。主线四从[一次 HTTP 请求怎样从浏览器到达服务，又带回什么？](#33.%20%E4%B8%80%E6%AC%A1%20HTTP%20%E8%AF%B7%E6%B1%82%E6%80%8E%E6%A0%B7%E4%BB%8E%E6%B5%8F%E8%A7%88%E5%99%A8%E5%88%B0%E8%BE%BE%E6%9C%8D%E5%8A%A1%EF%BC%8C%E5%8F%88%E5%B8%A6%E5%9B%9E%E4%BB%80%E4%B9%88%EF%BC%9F)开始。

> [!info]- 来源
> - 一致性哈希的环分配与虚拟节点改善负载偏斜：[DeCandia 等, Dynamo: Amazon’s Highly Available Key-value Store, SOSP 2007](https://cdn.amazon.science/ac/1d/eb50c4064c538c8ac440ce6a1d91/dynamo-amazons-highly-available-key-value-store.pdf)，§4.2，pp. 199–200。本章玩具环的区间 `(前一 token, 当前 token]` 是为手算选择的边界约定；Dynamo 以“位置大于键的第一个节点”定义归属，正好落在 token 上的键可能归属不同。九个键点为合成输入。
> - 逻辑分片与物理数据库服务器、分片与复制是不同维度：[Vitess 24.0, Sharding](https://vitess.io/docs/24.0/reference/features/sharding/)，核对于 2026-11-13。
> - 2PC 中 prepared 事务持续持锁，需由外部协调器最终发出 `COMMIT PREPARED` 或 `ROLLBACK PREPARED`：[PostgreSQL 18, PREPARE TRANSACTION](https://www.postgresql.org/docs/18/sql-prepare-transaction.html)，Description 与 Caution，核对于 2026-11-12。CAP 的形式化与证明：[Gilbert and Lynch, Brewer’s conjecture and the feasibility of consistent, available, partition-tolerant web services](https://www.cs.princeton.edu/courses/archive/spring24/cos418/papers/cap.pdf)。
> - 访问集中于少数分区键会形成热点，热点容量不能由总吞吐推断：[Amazon DynamoDB, Designing partition keys to distribute your workload](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/bp-partition-key-uniform-load.html)，核对于 2026-11-13。只佐证分区键偏斜的通用现象，不套用 DynamoDB 的具体容量限制。
> - 取模与环的映射、work/s 负载图均为本章合成演算。
## 32. 把一个账户搬到新分片时，怎样保证任一时刻只有一个写入者？

上一章给 `acct-17` 选了新节点 D。搬迁期间 B、D 都有这个账户的数据，但任一时刻至多允许一个库提交业务写入。否则同一个幂等键可能在两个库里各生效一次。我们跟着一次对报表 42 的更新 `op-9`，看它究竟在哪个库提交，超时后的重试又从哪里找回结果。

能接受维护窗口时，可以先停掉账户的写入并排空在途事务，完整复制并核验后让 D 接手。这样只需复制一份静止的数据。若单次复制就可能用掉整个停写预算，可以在 B 仍接受写入时先复制，最后只为排空、追平末尾变更和切换留出停写窗口；代价是维护一条变更流，并证明切换时 D 已包含 B 的全部提交。

连到 B 的旧请求不会随路由切换一同消失。两个库都要在本地事务里检查写权限，检查结果保持有效直到提交。这个用递增代次挡住旧请求的办法称为 fencing (栅栏)，同样用于[挡住已经失去任务的旧 worker](#%E6%A0%85%E6%A0%8F%EF%BC%9A%E6%80%8E%E6%A0%B7%E6%8C%A1%E4%BD%8F%E9%86%92%E6%9D%A5%E7%9A%84%E6%97%A7%20worker%EF%BC%9F)。

### 搬迁的四步与两个要分开的问题

这个教学协议需要在开放 D 前拿到两项证据。其一，D 已经复制到 B 最后一笔可提交的写入。其二，B 的写入口已经冻结，目录也已经批准 D 接手。以下四步依次产生这些证据。

1. B 仍可对外写。先在 D 准备一条候选记录，给本次复制一个固定身份。取得一致快照 S，把 `acct-17` 的数据复制到 D 作为基线。
2. B 继续服务。捕获 S 之后的提交，等基线写完再顺序重放，直到 D 接近追平。
3. 冻结 B 的写权限，并在同一个事务里留下日志屏障。该事务的提交位置 L 标出了 B 停写前要复制到哪里。
4. D 连续应用到 L 后结束复制，终验数据。目录选定新写者后，D 才接受业务写。

D 在复制期间只接收源端的既有变更。两库能否接收新的业务写，由各自事务里检查的所有权行决定。

### 所有权记录：owner、epoch 与本地状态

**路由目录**为每个账户记录权威的 owner (写所有者) 和单调递增的 epoch (路由代次)。`B/7` 表示当前归 B、代次为 7。请求按目录或缓存带上目标和代次，实际写入时还要核对分片里的状态。目录的条件更新和用于确认它的读取都以同一处权威记录为准。

**每个分片**还有一张可在事务里加锁的本地所有权表：

~~~text
account_ownership(account_id, owner_shard, epoch, candidate_id, state, copy_open, decision_id)
~~~

以下标识贯穿这次迁移。目标是 `D/8`，先准备复制用的候选 `C8`，等数据核验通过才竞争写权限。

- **prepare (准备候选)** 把 D 的所有权行置为 `D/8/closed`，绑定不可变的 `candidate_id = C8`。从迁移一开始，回填和变更流就携带 `C8`，只在该候选的 `copy_open` 为真时写入。
- **compare-and-swap (比较并交换，CAS)** 是目录上的条件更新。每个候选都要提交预期的旧目录值。只有当它仍是 `B/7` 时，才能原子地发布一个新写者。
- **`decision_id`** 标识目录实际选中的决策。若 `C8` 胜出，目录同时写入 `K8`，D 凭这条与自身候选匹配的决定开放写入。

D 准备好复制时是 `closed`，持有效决策开放后成为 `open`。旧写者 B 要从 `open` 进入 `frozen`。下图跟踪的是**一条本地所有权行**接受业务写的状态。D 开始和结束复制都保持 `closed`，仅由 `copy_open` 决定复制事务能否写入。

```mermaid
stateDiagram-v2
    direction TB
    state "进入本代之前" as Before {
        state "此分片无该账户的行" as None
        state "较低代次 frozen" as LowFrozen
    }
    state "closed：已准备的候选<br/>(owner, epoch, candidate_id)" as Closed
    state "open：接受业务写" as Open
    state "frozen：本代终态" as Frozen

    None --> Open: 首次初始化<br/>权威目录唯一指定初始 owner
    None --> Closed: prepare<br/>由当前权威代次授权
    LowFrozen --> Closed: prepare<br/>新 epoch 高于持久下限
    Closed --> Closed: 相同 prepare 重试<br/>读回同一候选
    Closed --> Open: 开门<br/>匹配目录 CAS 写入的 decision_id
    Closed --> Frozen: 同行条件更新<br/>中止复制、败选或回退
    Open --> Frozen: 同行条件更新<br/>等持锁业务事务结束
    note right of Frozen
        本代保持 frozen
        下一次 prepare 要用更高 epoch
        从上方“较低代次 frozen”进入新代
    end note
```

图上的边还有几条容易漏掉的条件：

- 首次初始化只适用于此分片从未有过该账户的行；后续迁移不能伪装成首次初始化。
- 开门命令必须同时匹配账户、owner、epoch、`candidate_id` 和目录里的 `decision_id`。只看到 owner/epoch 相同不构成授权。
- 冻结与业务写作用在同一行上，所以原为 `open` 时，冻结要等已持锁的业务事务结束才完成（见下一节）。

除了“同代 `frozen` 不回退”，还有两条不变量让旧代次无法复活：

- **保留行或等价的代次下限。** `frozen` 是同一代的终态。删除这一证据会让旧指令有机会把分片当成从未初始化。提升副本为写主时，要保留这个下限或在对外开放前重新从权威端核对。
- **待定候选需要有明确去向。** 还在复制的候选可以用同一行上的 `closed` 且 `copy_open` 条件冻结。这个更新与关闭复制、准备终验争同一行，成功就能阻止旧候选再申请切换。若尚未发布的候选已经封住复制并申请切换，先从权威目录证实旧 CAS 已经落败，再冻结它、准备更高代次。目录离开已经发布的 owner/epoch 之前，该 owner 必须先在本地持久化冻结状态。

#### 每笔业务写怎样检查所有权

假设 `op-9` 经授权后带着 `B/7` 到达 B，要把 `acct-17` 的报表 42 从 `queued` 改成 `ready`。只在事务外看见一次 `open` 不够，冻结可能在检查和写入之间插入。应用先用共享锁锁住本地所有权行，检查状态，再在**同一事务**里完成业务写。以下是 PostgreSQL 18 的应用伪码。

```text
BEGIN ISOLATION LEVEL READ COMMITTED
row = SELECT owner_shard, epoch, state
      FROM account_ownership
      WHERE account_id = :account_id
      FOR SHARE
if row_count != 1 or row != (request_owner, request_epoch, open):
    ROLLBACK
    reject, or refresh the authoritative route
else:
    result = apply the update and save or reuse its idempotent result for :operation_key
    if result created a new business effect:
        INSERT local_business_commits(account_id, owner, epoch, operation_key)
        VALUES (:account_id, :request_owner, :request_epoch, :operation_key)
    COMMIT
```

`FOR SHARE` 让多笔业务事务可以同时持锁，而冻结用的 `UPDATE` 要等它们全部结束。在 Read Committed 下，等到并发更新提交后，加锁语句返回的是更新后的行版本，所以应用必须在拿到锁之后再检查状态。若改用互斥锁，账户内所有写入都会被串行化，本协议不需要付这个代价。

`op-9` 首次生效时，把 `ready`、按[原操作键保存的结果](#%E5%90%8C%E4%B8%80%E6%93%8D%E4%BD%9C%E6%80%8E%E6%A0%B7%E8%A2%AB%E8%AE%A4%E5%87%BA%E6%9D%A5%EF%BC%9F)和 `local_business_commits` 中的一行一起提交。目标 D 要复制报表和幂等结果，这样重试才能读到它。**本地提交账本**只记录本节点本代新产生的业务效果，因此从 B 复制的结果和只读回原结果的重试都不计入 D 的账本。回退时会用它判断 D 有没有新增效果。

![写请求先解析账户并授权，再按 owner/epoch 路由，由分片内所有权行决定接受、刷新或暂停](../../engineering-foundations/data/resources/i7-sharding-request-route.svg)

*图中授权后的请求先带着目录里的 B/7 到 B，最终由分片本地的事务检查决定能否写入。*

### 快照 S 与变更流：怎样无缝追平

consistent snapshot (一致快照) S 提供 `acct-17` 的基线。假设报表 42 在 S 中还是 `queued`，而 `op-9` 在取得 S 后才提交。仅复制快照，D 会停留在 `queued`，也没有 `op-9` 的幂等结果。要补上这两项，需要把基线之后的源端提交一起保存，并在基线写完后重放。

![快照 S 提供回填基线，S 之后的变更在基线完成后按源端顺序重放到 D](../../engineering-foundations/data/resources/i7-snapshot-cdc.svg)

要做到无缝，需要满足三条：

1. **没有复制缺口。** 快照 S 和 change data capture (变更数据捕获，CDC) 的起点必须属于同一份复制约定。源端在快照期间继续服务时，S 之后的变更要可靠保留到目标追上；复制槽、日志保留空间或 CDC 缓冲一旦丢了必要的区间，“后来重新连上”不等于没有缺口，必须重建快照或重新建立起点。还要监控消费积压和源端剩余空间：复制槽会阻止尚需的日志被清理，长期不推进会占满磁盘。
2. **先写基线，再应用变更。** 按源端事务顺序应用 `op-9` 后，D 应保持 `ready`。若并行回填，一次迟到的快照写入就可能把这行盖回 `queued`。并行方案需要用行版本或日志位置判定先后。
3. **复制完整的业务效果。** CDC 要包含该账户的插入、更新和删除，保留稳定主键和事务顺序，每条变更都带有能定位到账户的键列。同一候选内按源位置或等价的变更标识去重。D 的本地所有权行在回填前单独准备，复制流只应用业务数据。

追平的日志位置里可能夹着别的账户的事件，但这次只应用 `acct-17` 的数据。这要求应用的事务以账户为边界：若一笔源事务原子地改了多个账户，协议把它拆开应用后，那笔事务的原子性就丢了，需要重新设计事务边界或改用能保留原子性的协调方案。

> [!info] 实例：PostgreSQL 18 的逻辑解码（核对于 2026-11-13）
> 若先导出快照、再独立启动捕获，两步之间的提交可能两边都没记录。除了停写后取得一致起点，也可以用 PostgreSQL 18 的 logical decoding (逻辑解码)，通过流复制接口创建逻辑复制槽时导出配套快照。变更位置用 LSN (log sequence number，日志序列号) 表示。复制槽要保留仍需的预写日志，崩溃重启后也可能重发。UPDATE 和 DELETE 带出哪些旧行列，取决于 replica identity (复制标识)。

### 冻结源端：同一行上的兼容锁与冲突锁

D 接近追平时，先让 B 的入口停止接收**新的**业务事务，免得队列继续变长。但入口关闭并不会让已经准入、正在执行或正在等所有权行锁的事务消失；它们必须由数据库来排序。

冻结事务更新同一行所有权记录：

```text
BEGIN
changed = UPDATE account_ownership
          SET state = 'frozen'
          WHERE account_id = $1
            AND owner_shard = 'B' AND epoch = 7 AND state = 'open'
          RETURNING account_id
if changed != exactly one account_id:
    ROLLBACK
    reread the authoritative state; do not claim B/7 was frozen
else:
    emit the barrier message (next section) in this same transaction
    COMMIT
```

若 `op-9` 先拿到 `FOR SHARE` 锁，冻结 `UPDATE` 就要等它提交或回滚。若冻结先拿到锁并提交，`op-9` 拿到锁时读到 `frozen`，便停止。下面的图顺着同一条所有权行画出两条路径，并展示两者如何汇到同一个日志屏障。

![停止准入后，业务事务 op-9 与冻结事务在同一所有权行上排序](../../engineering-foundations/data/resources/i7-freeze-barrier.svg)

### 屏障位置 L：怎样证明目标已包含所有已提交写

冻结事务和所有获准的 B/7 写入已经在同一行上排好顺序。为了让 D 在流里认出这个分界，冻结事务同时写一条**事务性逻辑消息**。消息所在源事务的**提交位置**定义为 L，排在全部获准的 B/7 提交之后。PostgreSQL 可用 `pg_logical_emit_message(true, …)` 写这条消息，使用 `pgoutput` 捕获时要启用 `messages` 选项。

收到 L 这条消息时，之前收到的变更可能还在排队。D 要等从 S 到 L 的提交都已按序处理，才能把**连续应用位置**推进到 L。流里别的账户的事务可以跳过其数据效果，但仍要确认该位置已经处理。复制延迟低或服务器已收到更大的 LSN，都无法证明这段没有漏应用。

D 应用每笔源事务时，把业务效果、复制来的幂等结果和“已连续应用到哪里”的检查点放在**同一个目标事务**里提交。检查点只有随事务提交后，才代表这些效果已持久可见。

> [!example] op-9 与冻结的两种先后
> 从快照 S 中状态为 `queued` 的报表 42 出发。
>
> - **op-9 先拿到共享锁并提交：** 冻结要等它结束，L 在它之后。D 追到 L 时，已在同一目标事务里应用了 `ready`、复制了幂等结果并推进了检查点。D/8 开放后，`op-9` 的超时重试读到已复制的幂等结果，不会再生成一份业务效果。
> - **冻结先拿到锁：** `op-9` 读到 `frozen` 并回滚，B 上没有 `ready` 更新，也没有幂等结果；它的重试最终到 D 上正常执行。

L 给出了复制该停在哪儿。数据是否正确还要核对：迁移范围的主键覆盖完整，报表 42、作业和幂等记录可查，账户内唯一约束成立。可按风险核对行数、按稳定主键范围的摘要或校验和、关键聚合值。只比总行数会让缺一行和多一行互相抵消。初验发现差异时先修数据，最终校验在封住复制写入之后做。

### 切换目录并开放目标

D 作为 `D/8/closed/C8` 已经连续应用到 L 并通过初验。现在要固定这份数据，再把接受业务写的权力交给 D。

1. **封住复制写入并终验。** 每笔复制事务在 `C8` 的所有权行上持共享锁，只在 `closed` 且 `copy_open` 为真时写。用同一行上的条件更新关掉 `copy_open`，这样会等已持锁的复制结束，也会拒绝之后到达的旧复制。此时业务写仍关着，可以校验静止的数据。
2. **目录 CAS。** 以已冻结的 B/7 对应的完整目录记录为预期值，原子写入 `D/8 + C8 + decision_id=K8`。CAS 未命中或应答未知时，重读权威目录确认谁赢。确认 `C8` 已不可逆地落败，才能在 D 上冻结候选，再准备更高代次。
3. **开放目标。** 拿到目录选定 `D/8 + C8 + K8` 的证据后，D 才执行 `D/8/closed/C8 → D/8/open/C8`，并在同一次更新里记录 K8。授权须匹配账户、owner、epoch、候选和目录决策，本地行还要处于 `closed` 且复制写入已关闭。

从 B/7 冻结到 D/8 开放之间，可能暂时没有写者。即使目录已指向 D/8，只要本地还在 `closed`，D 就继续拒绝业务写。

切换后，请求可能拿着旧路由到达 B：

- B 本地已是 `frozen`，拒绝写入。
- 入口能查到权威目录、确认 owner/epoch 已变时，返回 stale-route (路由过期)，客户端刷新路由后重试。
- B 只知道自己被冻结、查不到目录时，返回可重试的暂时不可用；目标与代次匹配但本地仍为 `closed` 时也一样。这两种情况都不能报 stale-route。
- 超时的写入要保留原操作键，并在新的写者上查询结果或安全重试。刷新路由只解决这一轮该发往哪里，每次重试仍要授权。原请求的结果为什么可能已经提交，见[写请求超时后，怎样查清结果并安全重试？](#40.%20%E5%86%99%E8%AF%B7%E6%B1%82%E8%B6%85%E6%97%B6%E5%90%8E%EF%BC%8C%E6%80%8E%E6%A0%B7%E6%9F%A5%E6%B8%85%E7%BB%93%E6%9E%9C%E5%B9%B6%E5%AE%89%E5%85%A8%E9%87%8D%E8%AF%95%EF%BC%9F)。

这套栅栏只管写。按旧缓存仍读 B 的请求不会被拦截，也没有新鲜度保证；副本读的延迟、旧路由读的处理、read-your-writes 要由单独的读取契约规定。一次陈旧读的结果也不能用来证明旧库没有提交。

### 出错时能不能退回旧库？

先看目录是否已经选了 D。若还在 B/7，回 B 与继续迁 D 仍可争同一个目录条件。若已选 D/8，先冻结 D/8，再判断 D 有无新的业务提交。只在冻结后确证账本为零，才知道 B 可以直接接回写入。

| 失败时的状态 | 能否回 B | 做法 |
| --- | --- | --- |
| B/7 冻结之前（快照、捕获或回填失败） | B 本来就是唯一写者 | CDC 区间完整时，可从已提交的检查点续跑。若有缺口，冻结还在复制的候选。用更高代次准备 D，清理旧候选的残留，再用新快照和配套的流重建 |
| B/7 已冻结，目录仍是 `B/7` | 可以，但只认 CAS 的赢家 | B 有冻结时的完整数据，可在本地准备 `B/8/closed`。它和 `D/8/closed` 的 CAS 都要求目录仍为 B/7，只有胜出者能开放。输家先确认落败，再冻结自己的候选行 |
| 目录已是 `D/8`，冻结后确认 D/8 账本为零 | 可以 | 在 D 上将 `closed` 或 `open` 冻结并排空写入后，从权威写主以新快照读 epoch 8 的本地账本。若确认为零，先处理 B 上可能遗留的落败候选，再准备 `B/9/closed`，经目录 CAS 获胜后开放 B/9 |
| 目录已是 `D/8`，账本有提交或无法确认 | 不能直接回 B | 保持 D 为权威。能证明 D 数据完整后，可以经目录开放新代次 `D/9`。若需要退回 B，先把 D 的效果反向追平到 B，核验后再切 |

暂停接流量后仍要等冻结提交再查账本。否则账本刚查到零时，之前已经取得写资格的事务还可能提交。一旦 D/8 成为 `frozen`，迟到的 K8 开门命令匹配不到 `closed`。若 K8 先开门，冻结要等已获准进入的事务结束。账本缺失或无法确认写主保留了全部提交时，无法用空账本证明零提交。

![目录切换与目标开门分开提交；安全回退取决于目标是否已有业务提交](../../engineering-foundations/data/resources/i7-owner-cutover-rollback.svg)

*图从 C8 追到 L 开始。先封住复制并终验，再争目录 CAS。若 C8 胜出，开放与回退仍要在 D 的同一行上排队。*

> [!info] 实例：Vitess 24.0 的重分片流程（核对于 2026-11-13）
> 手工重分片要自行跟踪复制、核对数据并修改路由。Vitess 24.0 把这些步骤放进工作流，提供 VDiff 核对数据。旧流程要分别切读和写，`SwitchTraffic` 可以按 tablet（数据库实例）的角色切换，也可以一次切换全部流量。操作者仍要确认复制进度和回退条件。本章的所有权行、CAS 条件和零提交回退规则属于教学协议。

### 单写者搬迁是栅栏原理的一个实例

即使 `op-9` 已路由到旧库，B/7 一旦冻结就无法再提交它。如果它赶在冻结前提交，结果随变更流到了 D/8，后续重试可凭原键查回。条件写、原操作键和事务边界接下来会用在服务主线中，入口是[一次 HTTP 请求怎样从浏览器到达服务，又带回什么？](#33.%20%E4%B8%80%E6%AC%A1%20HTTP%20%E8%AF%B7%E6%B1%82%E6%80%8E%E6%A0%B7%E4%BB%8E%E6%B5%8F%E8%A7%88%E5%99%A8%E5%88%B0%E8%BE%BE%E6%9C%8D%E5%8A%A1%EF%BC%8C%E5%8F%88%E5%B8%A6%E5%9B%9E%E4%BB%80%E4%B9%88%EF%BC%9F)

> [!info]- 来源
> - 快照与逻辑复制流衔接、复制槽保留 WAL 并可能在崩溃后重发、消费者去重：[PostgreSQL 18, Logical Decoding Concepts](https://www.postgresql.org/docs/18/logicaldecoding-explanation.html)，§47.2；UPDATE/DELETE 旧行列取决于 replica identity：[Logical Decoding](https://www.postgresql.org/docs/18/logicaldecoding.html)，§47 开篇；LSN 与 WAL 位置：[WAL Internals](https://www.postgresql.org/docs/18/wal-internals.html)，§28.6；复制进度跟踪：[Replication Progress Tracking](https://www.postgresql.org/docs/18/replication-origins.html)，§48。核对于 2026-11-13。
> - 事务性逻辑消息 `pg_logical_emit_message(true, …)`：[System Administration Functions](https://www.postgresql.org/docs/18/functions-admin.html#FUNCTIONS-REPLICATION)，§9.28.6；`pgoutput` 需启用 `messages` 选项才输出这类消息：[Logical Streaming Replication Protocol](https://www.postgresql.org/docs/18/protocol-logical-replication.html)，§54.5。核对于 2026-11-13。
> - 行级锁阻塞冲突的更新直到持锁事务结束、`FOR SHARE` 与更新冲突：[PostgreSQL 18, Explicit Locking](https://www.postgresql.org/docs/18/explicit-locking.html)，§13.3.2；Read Committed 下等待后返回并重检更新后的行版本：[Transaction Isolation](https://www.postgresql.org/docs/18/transaction-iso.html)，§13.2.1。核对于 2026-11-13。
> - Vitess 重分片、VDiff、替换 `SwitchReads` / `SwitchWrites` 的 `SwitchTraffic` 及反向切流：[Vitess 24.0, Reshard](https://vitess.io/docs/24.0/reference/vreplication/reshard/)，“Workflow options”下的操作说明。
> - 所有权表、状态转换、本地提交账本、目录 CAS 与回退规则是本章定义的教学协议，不是 PostgreSQL 或 Vitess 的功能；B/7、D/8、C8、K8、L、op-9 为本章合成标识。
## 33. 一次 HTTP 请求怎样从浏览器到达服务，又带回什么？

用户点开一份报表，页面要告诉他是读到了数据、访问被拒，还是连接出了问题。我们跟着这次 `GET` 走一遍，先看请求和响应约定了什么，再看请求怎样抵达服务，最后回到页面，判断收到的结果能不能用。

### 案例：账户报表服务里的一次读取

`user-17` 登录了账户报表服务，想打开标题为 `Service health` 的报表 42。服务把每家客户的数据放在各自的账户里，这里的账户也叫租户。`user-17` 是发起请求的 principal (主体)，是账户 `acct-17` 的成员，可以读取和导出报表，权限分别记为 `report:read`、`report:export`。本主线的主机、账户、权限和报文都是合成的教学数据。

| 主机 | 角色 |
| --- | --- |
| `https://reports.example.test` | 报表页面，以及专门服务这个页面的 Backend for Frontend (BFF)。浏览器先到这里，BFF 再把 `/v1/` 请求转发到 API 的同名路径 |
| `https://api.reports.example.test` | 报表 API，按账户保存报表并做最终授权 |

页面发出 `GET /v1/accounts/acct-17/reports/42`，目标和页面同源，也就是协议、主机和端口一致。浏览器自动附上会话 Cookie。BFF 用它找到这次登录保存在服务端的会话，再带着该会话关联的 API 访问令牌转发请求。API 确认 `user-17` 仍有权读取后，沿原路返回报表。

后续各章在这次读取上加条件：[缓存章](#34.%20%E4%B8%80%E4%BB%BD%20HTTP%20%E5%93%8D%E5%BA%94%E4%BB%80%E4%B9%88%E6%97%B6%E5%80%99%E5%8F%AF%E4%BB%A5%E7%9B%B4%E6%8E%A5%E5%A4%8D%E7%94%A8%EF%BC%8C%E4%BB%80%E4%B9%88%E6%97%B6%E5%80%99%E5%BF%85%E9%A1%BB%E5%9B%9E%E6%BA%90%E7%A1%AE%E8%AE%A4%EF%BC%9F)让浏览器带着已存版本回源验证；[会话章](#35.%20%E8%AF%B7%E6%B1%82%E6%80%8E%E6%A0%B7%E5%B8%A6%E4%B8%8A%E5%8F%AF%E4%BF%A1%E7%9A%84%E8%BA%AB%E4%BB%BD%EF%BC%8C%E6%B5%8F%E8%A7%88%E5%99%A8%E5%8F%88%E6%9B%BF%E6%9C%8D%E5%8A%A1%E5%AE%88%E4%BD%8F%E5%93%AA%E4%BA%9B%E8%BE%B9%E7%95%8C%EF%BC%9F)说明 Cookie 和令牌怎样变成可信主体；[授权章](#36.%20%E6%9C%8D%E5%8A%A1%E6%80%8E%E6%A0%B7%E9%80%90%E6%AC%A1%E7%A1%AE%E8%AE%A4%E8%BF%99%E4%B8%AA%E4%B8%BB%E4%BD%93%E8%83%BD%E5%AF%B9%E8%BF%99%E4%BB%BD%E8%B5%84%E6%BA%90%E5%81%9A%E8%BF%99%E4%B8%AA%E5%8A%A8%E4%BD%9C%EF%BC%9F)引入另一个账户的主体，看服务端怎样拒绝；[条件写章](#38.%20%E4%B8%A4%E4%B8%AA%E5%AE%A2%E6%88%B7%E7%AB%AF%E5%90%8C%E6%97%B6%E4%BF%AE%E6%94%B9%E5%90%8C%E4%B8%80%E8%B5%84%E6%BA%90%E6%97%B6%EF%BC%8CAPI%20%E6%80%8E%E6%A0%B7%E9%98%B2%E6%AD%A2%E4%BA%92%E7%9B%B8%E8%A6%86%E7%9B%96%EF%BC%9F)让两位编辑者同时修改报表 42。导出报表那条异步路线从[未知结果章](#40.%20%E5%86%99%E8%AF%B7%E6%B1%82%E8%B6%85%E6%97%B6%E5%90%8E%EF%BC%8C%E6%80%8E%E6%A0%B7%E6%9F%A5%E6%B8%85%E7%BB%93%E6%9E%9C%E5%B9%B6%E5%AE%89%E5%85%A8%E9%87%8D%E8%AF%95%EF%BC%9F)开始。

### HTTP 的含义和线上格式是两层

HTTP 先是一套语义：方法表达调用方想对目标资源做什么，目标 URI 标识资源，字段携带元数据，状态码说明这次处理的结果类别，正文承载资源的一种表示。这些含义由 RFC 9110 统一规定。HTTP/1.1、HTTP/2、HTTP/3 是三种线上格式，各自决定字段和正文怎样编码、一条连接上怎样并发多个请求。

同一个 `GET → 200 + JSON` 可以由三个版本中的任何一个承载，应用看到的方法、状态码和表示都一样。所以讨论“这个请求能否重试”“这个响应能否缓存”时，看的是语义层；讨论“丢一个包谁要等”时，才看版本和传输层。本章先讲语义，再讲连接，最后回到页面怎样判定结果。

### 请求怎样说明“想要什么”

下面用 HTTP/1.1 的文本格式展示这次请求。HTTP/2 和 HTTP/3 传输同样的语义，只是线上没有这段逐行文本：

~~~http
GET /v1/accounts/acct-17/reports/42 HTTP/1.1
Host: reports.example.test
Accept: application/json
Accept-Language: zh-CN, en;q=0.8
Cookie: __Host-session=<opaque-session-id>
~~~

页面只写了方法、路径和偏好；`Cookie` 由浏览器按 Cookie 规则附上，网页脚本不能自己设置这个字段。响应节选如下（省略 `Date` 等与本节无关的字段，缓存相关字段下一章再讲）：

~~~http
HTTP/1.1 200 OK
Content-Type: application/json
Content-Language: zh-CN
Content-Length: 134
Vary: Accept-Language

{"id":42,"title":"Service health","status":"ready","delivery":{"channel":"email","recipients":["reader@example.test"]},"note":"Draft"}
~~~

服务端返回按本次请求选定的一份 representation (表示)。例如浏览器要 JSON，服务端把报表组织成页面能用的 JSON，数据库里可能分开存着标题和交付设置。请求字段表达偏好，响应字段告诉客户端实际拿到了什么。上例的 `zh-CN` 表示这份表示面向中文读者，标题仍可以保留英文原文。

| 请求字段：调用方想要 | 响应字段：实际给了 | 说明 |
| --- | --- | --- |
| `Accept` | `Content-Type` | 媒体类型。请求若带正文，请求里的 `Content-Type` 描述的是请求正文 |
| `Accept-Encoding` | `Content-Encoding` | `gzip`、`br` 等内容编码；解码后仍是同一媒体类型 |
| `Accept-Language` | `Content-Language` | 自然语言；服务器不一定有首选语言的版本 |

`Vary: Accept-Language` 把语言偏好纳入缓存的匹配条件，下一章会用它判断能否复用这份响应。`Content-Length: 134` 是上面 JSON 的 UTF-8 字节数。本次 HTTP/1.1 响应在正文开始后数满 134 个字节就结束，接收方可以继续用同一条连接。

### 方法的两个性质：安全与幂等

浏览器可能提前读一份报表，客户端也可能在连接中断后再发一次请求。能不能这么做，要分别判断请求是否预期会改状态，以及重复执行会不会多产生一次业务效果。

- **safe method (安全方法)**：调用方预期它只读取，不改变目标资源的状态。服务端仍可以记访问日志一类的附带效果，但调用方不为它们负责。
- **idempotent method (幂等方法)**：同一请求重复执行多次，预期的服务器效果与执行一次相同。它不要求每次响应相同：第一次 `DELETE` 回 `204`，第二次回 `404`，资源最终都不存在。

| 方法 | 安全 | 幂等 | 备注 |
| --- | --- | --- | --- |
| `GET`、`HEAD` | 是 | 是 | 可被缓存、预取 |
| `PUT` | 否 | 是 | 正文描述成功后目标资源应呈现的状态；未提交的字段是否清空由资源契约决定 |
| `DELETE` | 否 | 是 | 重复删除不改变最终结果 |
| `PATCH` | 否 | 由补丁格式和 API 契约决定 | 见[条件写章](#412%20%E4%B9%8B%E5%90%8E%E5%AE%A2%E6%88%B7%E7%AB%AF%E6%80%8E%E4%B9%88%E5%8A%9E) |
| `POST` | 否 | 默认不保证 | 需要重放时，可由端点用 idempotency key (幂等键) 识别同一次操作 |

浏览器和爬虫可以预取安全方法。连接在读到响应前断开时，方法的幂等性可以作为自动重试的依据。对于 `POST` 这类默认不保证幂等的方法，客户端需要额外依据，例如该端点保证同一个幂等键在约定窗口内只受理一次。两次请求之间资源仍可能被其他操作修改。要查清上一次写入有没有提交，需要按原操作的标识回查。见[写请求超时后，怎样查清结果并安全重试？](#40.%20%E5%86%99%E8%AF%B7%E6%B1%82%E8%B6%85%E6%97%B6%E5%90%8E%EF%BC%8C%E6%80%8E%E6%A0%B7%E6%9F%A5%E6%B8%85%E7%BB%93%E6%9E%9C%E5%B9%B6%E5%AE%89%E5%85%A8%E9%87%8D%E8%AF%95%EF%BC%9F)。

> [!info] HTTP 方法与 REST 不是一回事
> 如果每个服务都自定义方法和响应的含义，缓存和代理就得逐个适配。Fielding 提出的 Representational State Transfer (REST) 用一组架构约束支持各方独立演进，包括客户端与服务端分离、分层系统、可缓存、统一接口、可选的按需代码，以及无状态交互。这里的无状态指每次请求都带齐服务端解释它所需的交互上下文，服务端仍然保存报表等资源状态。本例面向浏览器的 BFF 采用服务端会话来保存登录上下文。
>
> 统一接口要求请求标识资源，通过表示操作资源，让消息足以说明自己的含义。客户端还可以从表示里的链接发现后续操作。比如界面从报表详情里找到导出入口，API 就能在约定的关系名不变时迁移地址。见 [API 契约章](#%E8%BF%94%E5%9B%9E%E7%9A%84%E9%93%BE%E6%8E%A5%E8%83%BD%E6%9B%BF%E5%AE%A2%E6%88%B7%E7%AB%AF%E5%81%9A%E4%BB%80%E4%B9%88)。调用双方总是一起发布且只需要少量专用操作时，也可以采用简洁的 Remote Procedure Call (远程过程调用，RPC) 接口。

### 字段只描述意图：认证、授权和 CORS 各管一段

请求字段说的是“想要什么”，“能不能拿”要另外判断，而且分三处判断：

- `Cookie` 或 `Authorization` 只携带认证信息。服务端据此确认请求代表谁，见[会话章](#35.%20%E8%AF%B7%E6%B1%82%E6%80%8E%E6%A0%B7%E5%B8%A6%E4%B8%8A%E5%8F%AF%E4%BF%A1%E7%9A%84%E8%BA%AB%E4%BB%BD%EF%BC%8C%E6%B5%8F%E8%A7%88%E5%99%A8%E5%8F%88%E6%9B%BF%E6%9C%8D%E5%8A%A1%E5%AE%88%E4%BD%8F%E5%93%AA%E4%BA%9B%E8%BE%B9%E7%95%8C%EF%BC%9F)。
- 认出主体以后，API 还要按当前主体、账户和资源逐次检查这个动作是否允许，见[授权章](#36.%20%E6%9C%8D%E5%8A%A1%E6%80%8E%E6%A0%B7%E9%80%90%E6%AC%A1%E7%A1%AE%E8%AE%A4%E8%BF%99%E4%B8%AA%E4%B8%BB%E4%BD%93%E8%83%BD%E5%AF%B9%E8%BF%99%E4%BB%BD%E8%B5%84%E6%BA%90%E5%81%9A%E8%BF%99%E4%B8%AA%E5%8A%A8%E4%BD%9C%EF%BC%9F)。路径里的 `acct-17` 和 `42` 是调用方选的值，不是权限证明。
- 页面脚本跨源读取响应时，浏览器按 Cross-Origin Resource Sharing (跨源资源共享，CORS) 规则检查目标服务是否允许把响应交给这个页面。报表权限仍由 API 判断。见[会话章的跨源读取一节](#%E8%B7%A8%E6%BA%90%E8%AF%BB%E5%8F%96%EF%BC%9A%E8%AF%B7%E6%B1%82%E5%88%B0%E8%BE%BE%E5%92%8C%E5%93%8D%E5%BA%94%E5%8F%AF%E8%AF%BB%E6%98%AF%E4%B8%A4%E4%BB%B6%E4%BA%8B)。

本例的请求与页面同源，发往 BFF，所以不涉及 CORS；认证和授权两步一步都不能少。

### 发到网络之前：四层快路径

页面调用 `fetch()` 后，浏览器先看本地能提供什么。Service Worker (服务工作线程) 或 HTTP 缓存可能直接交出响应。需要联网时，浏览器先找可用的旧连接，只有要建新连接时才需要目标地址。下图标出了各个判断点，也画出了本地交不出响应、新建连接时，经 BFF 到达 API 的两段 HTTPS 路径。

![页面 fetch() 依次经过 Service Worker、HTTP 缓存、连接池和 DNS，再建立连接，经 BFF 与第二段 TLS 到达 API；右侧标出各层命中时的短路和 TLS 证明与不知道的内容](../../engineering-foundations/services/resources/http-request-outbound-path.svg)

命中其中一层，不代表其他几层也命中。几点图上放不下：

- Service Worker 是页面注册的脚本，可以拦截、合成或继续转发请求；本例假设它原样转发。
- HTTP 缓存怎样决定复用、回源验证或走网络，见[下一章](#34.%20%E4%B8%80%E4%BB%BD%20HTTP%20%E5%93%8D%E5%BA%94%E4%BB%80%E4%B9%88%E6%97%B6%E5%80%99%E5%8F%AF%E4%BB%A5%E7%9B%B4%E6%8E%A5%E5%A4%8D%E7%94%A8%EF%BC%8C%E4%BB%80%E4%B9%88%E6%97%B6%E5%80%99%E5%BF%85%E9%A1%BB%E5%9B%9E%E6%BA%90%E7%A1%AE%E8%AE%A4%EF%BC%9F)。
- 本地没有仍有效的 DNS 缓存结果时，浏览器才会往上查。递归解析器可以用缓存回答，也可以沿 DNS 委派逐级查询。肯定和否定结果都有各自的缓存时限。查到地址时，按 DNS 记录的 time to live (生存时间，TTL) 限制缓存可复用这条记录多久。

连接和地址记录的生命周期互不约束：连接关闭后地址可能仍在缓存里；DNS 记录过期也不要求关闭现有连接。

> [!info] 资源提示提前准备的是哪一层
> 浏览器通常发现资源后才调度它。关键字体若要等 CSS 下载并解析才被发现，会晚一轮进入请求队列。HTML 的资源提示让页面提前做上面某一层的工作。`preload` 尽早取得当前页面确定要用的关键资源；`prefetch` 以低优先级准备后续导航可能用到的资源；`preconnect` 提前解析域名并建立连接；`dns-prefetch` 只提前查域名。浏览器按自身策略处理提示。提前请求占用带宽，提前建连也占用连接；资源本来就会很早被发现，或用户很少走到那一步时，按需调度更合适。
>
> ~~~html
> <link rel="preload" href="/fonts/main.woff2" as="font" crossorigin>
> <link rel="prefetch" href="/next-page.js">
> <link rel="preconnect" href="https://assets.example.test">
> <link rel="dns-prefetch" href="//assets.example.test">
> ~~~
>
> 后两条假设页面确实会直连一个静态资源主机。报表 API 由 BFF 调用，浏览器预连 API 主机用不到那条连接。

### 建立连接：TCP、QUIC 与版本协商

没有可复用的连接时，浏览器要新建一条。HTTP/1.1 和 HTTP/2 跑在 TCP 上，HTTP/3 跑在 QUIC 上。

**TCP 给应用一条有序、可靠的字节流。** 建连时客户端发 SYN 同步初始序号，服务端回 SYN-ACK 确认并给出自己的初始序号，客户端再回 ACK。这条字节流不保留消息边界：一次 `write()` 不对应对端的一次 `read()`。所谓“粘包”，其实是把字节流误当成了消息队列；应用协议必须自己用长度、分隔符等规则划分消息。关闭时两个方向可以分别结束，一方关闭发送后另一方仍能继续发数据，所以常见的“四次挥手”图不代表每次都恰好有四个独立报文。

一条连接可以承载报表和图片两组独立的请求与响应，每组都有自己的 stream (流)。HTTP/2 把不同流的数据一起放进 TCP 的同一条有序字节流，所以一个 TCP 数据段丢失时，别的流也可能等重传。QUIC 在 UDP 上建连，分别整理每个流内的字节顺序，并把 TLS 1.3 密钥协商并入建连。下文会对照同一次丢包在两种承载方式下的结果。

**版本靠协商确定。** HTTPS 上的 HTTP/2 通过 TLS 的 ALPN（Application-Layer Protocol Negotiation）选出 `h2`。HTTP/3 端点通常由 `Alt-Svc` 等方式告知，浏览器随后尝试 QUIC；若网络阻断 UDP，客户端应退回 TCP 上的版本。复用连接时，这些步骤都已在早先完成。

传输层只负责把字节可靠地送到对端。它不验证用户身份，不做授权，也不能确认一个超时的业务操作是否已经提交。

### TLS 证明什么

HTTP 直接走明文 TCP 时，网络上的中间节点可能读到或篡改请求。对报表读取而言，请求里的会话 Cookie 和响应里的账户数据都需要保护。HTTPS 保留 HTTP 的请求与响应语义，把这段流量交给 TLS。建立连接时要协商密钥并验证证书，也要维护服务身份。只用合成数据的本地协议示例仍可用明文走通。

- **证明了什么。** 浏览器验证服务器证书中的身份与访问的主机名相符，并且握手成功之后，TLS 保护这条连接上后续应用数据的机密性和完整性。证书身份匹配说明客户端连到了预期的服务端。
- **依赖什么。** 证书撤销状态取决于客户端采用的机制及其数据新鲜度，例如浏览器自己分发的撤销列表；不能假设浏览器在每个请求上都实时查询撤销状态。
- **不知道什么。** TLS 不知道这次请求代表 `user-17`，也不判断报表 42 属于哪个账户。HTTPS 完全正常时，BFF 仍须验证会话，API 仍须逐次授权；本例两段 TLS 各自只证明自己那一跳，API 靠 BFF 附上的访问令牌知道请求代表谁（见上文去程图）。
- **失败长什么样。** 证书错误、主机名不匹配或握手失败时，根本没有 HTTP 响应：浏览器终止连接或显示证书错误，页面得到的是网络错误，不是 API 返回的 `500`。

#### 0-RTT 早期数据可以被重放

用 TLS 1.3 的会话恢复来建立新连接时，客户端通常先等服务端的握手消息，再发报表请求。双方支持时，可以把请求作为 0-RTT（zero round-trip time）early data (早期数据) 随首批握手消息发送。若早期数据被接受，就少等一次网络往返，代价是请求可能被重放。在缺少服务端额外信息时，HTTP 客户端只能提前发安全方法的请求。服务端可推迟处理、部署防重放措施，或回 `425 Too Early`，让客户端在握手完成后重发。有不可重复的副作用时，先等正常握手。业务重试仍要按[未知结果的约定](#40.%20%E5%86%99%E8%AF%B7%E6%B1%82%E8%B6%85%E6%97%B6%E5%90%8E%EF%BC%8C%E6%80%8E%E6%A0%B7%E6%9F%A5%E6%B8%85%E7%BB%93%E6%9E%9C%E5%B9%B6%E5%AE%89%E5%85%A8%E9%87%8D%E8%AF%95%EF%BC%9F)去重和回查。

### 三个 HTTP 版本怎样承载同一请求

连接就绪后，请求按协商出的版本编码发出。三个版本都能表达本例的 `GET`、目标 URI、协商字段和响应状态；区别在帧格式、一条连接上怎样并发，以及丢包时谁要等。

![同一 HTTP 语义在 HTTP/1.1、HTTP/2、HTTP/3 中的帧与传输承载](../../engineering-foundations/services/resources/http-version-layers.svg)

- **HTTP/1.1** 用文本起始行和字段，正文本身可以是二进制。消息有没有正文、正文在哪里结束，由方法、状态码、`Content-Length`、分块传输编码或关闭连接等规则确定。持久连接可以复用，但没有流多路复用：流水线可以连发多个请求，服务器仍须按请求顺序返回响应，前一个响应慢，后一个就得等。客户端也可以开多条连接并发。持久连接只复用请求—响应通道，不意味着服务端能在没有请求时主动推送响应。
- **HTTP/2** 把字段块和正文装进二进制 `HEADERS`、`DATA` 等帧，用流 ID 区分并发的请求—响应，用 HPACK 压缩字段块。不同流的帧在同一条 TCP 连接上交错，应用不必等前一个响应结束。它有逐流和整条连接两级流量控制，额度耗尽时相应的发送等待补额。但 TCP 要求按字节序交付：较早的段丢失时，后面已到的字节也要等重传补齐，这条连接上的多个 HTTP/2 流可能一起停住。
- **HTTP/3** 保持同一语义，把帧放到 QUIC 流上，用 QPACK 压缩字段块。QUIC 对每条流单独做可靠交付和流量控制，连接总量也有额度；拥塞控制则由整条连接共享。

![同一连接丢失一段数据时，HTTP/2 与 HTTP/3 中哪些流要等待](../../engineering-foundations/services/resources/http-head-of-line.svg)

图中 HTTP/2 一侧，携带图片数据的 TCP 片段 2 丢失。即使 TCP 已收到片段 3 里的报表字节，也要等片段 2 补齐才会交给 HTTP/2。换成 HTTP/3，图片流留着缺口，报表流的数据和结束标志 FIN 已经到齐。图还假设解码报表字段所需的 QPACK 表项已经收到，也就是接收端读得懂字段块里引用的压缩表项。在这些条件下，报表可以先交付。若报表自身缺数据或压缩表项，它仍需等缺失部分。两个流也仍共享同一条连接的发送能力。

这里有两种不同层次的 head-of-line blocking (队头阻塞，HOL)：HTTP/1.1 流水线的等待来自应用协议要求按序响应；HTTP/2 的跨流等待来自共享 TCP 的按序交付。

HTTP/3 需要客户端、服务端和网络路径都支持 QUIC。单个请求走一条已建好的连接时，本例的跨流等待原本就不存在。实际延迟还取决于流数、丢包和连接能否复用。

### 消息在哪里结束：分帧、内容编码与应用消息

报表详情只有一段 JSON，读完整个正文就可以解析。若同一个响应持续传输多条报表进度，客户端则要在响应结束以前逐条解析。下表沿着接收顺序，区分怎样读完 HTTP 消息、怎样解开压缩、怎样从解码后的内容分出一条事件。

| 层次 | 例子 | 回答的问题 |
| --- | --- | --- |
| HTTP 消息分帧 | HTTP/1.1 的 `Content-Length` 或 `Transfer-Encoding: chunked`；HTTP/2 最后一个 `HEADERS` 或 `DATA` 帧上的 `END_STREAM`；HTTP/3 中 QUIC 流发送方向的 FIN | 这条 HTTP 消息到哪里结束 |
| 表示的内容编码 | `Content-Encoding: gzip`、`br` | 正文是否压缩过；解码前后媒体类型相同 |
| 应用消息边界 | SSE 的空行、WebSocket 的消息、自定义长度前缀 | 应用自己的一条事件或记录到哪里结束 |

HTTP/2 和 HTTP/3 不使用 HTTP/1.1 的 transfer-coding；它们的 `DATA` 帧也不一定代表响应结束。TCP 的字节流边界、QUIC 的流边界都不是 SSE 或 WebSocket 消息的边界，应用协议要自己解释帧、分隔符或事件。持续推送的消息怎样切分，见[实时通道支线](#39.%20%E6%9C%8D%E5%8A%A1%E7%AB%AF%E8%A6%81%E6%8C%81%E7%BB%AD%E6%8E%A8%E9%80%81%E6%9B%B4%E6%96%B0%E6%97%B6%EF%BC%8C%E6%80%8E%E6%A0%B7%E9%80%89%E9%80%9A%E9%81%93%EF%BC%8C%E6%96%AD%E7%BA%BF%E5%90%8E%E5%8F%88%E6%80%8E%E6%A0%B7%E6%8E%A5%E4%B8%8A%EF%BC%9F)。

### 状态码只描述这一次请求

服务端（本例是 API，经 BFF 转回）完成认证和授权，读取资源，再选择状态码和表示。状态码只给出这次 HTTP 请求的结果类别，不描述整个业务生命周期，也不代表正文已经完整到达。

| 类别与常见含义 | 需要留意 |
| --- | --- |
| **`1xx`** 中间信息，如 `100 Continue` | 不是最终结果 |
| **`2xx`** `200` 返回当前表示；`201` 已创建资源；`202` 已受理、尚未完成 | `202` 不说明作业会成功，受理语义见[耗时任务怎样被持久受理？](#41.%20%E8%80%97%E6%97%B6%E4%BB%BB%E5%8A%A1%E6%80%8E%E6%A0%B7%E6%8C%81%E4%B9%85%E5%8F%97%E7%90%86%EF%BC%8C%E5%94%A4%E9%86%92%E6%B6%88%E6%81%AF%E6%80%8E%E6%A0%B7%E8%A1%A5%E6%8A%95%EF%BC%9F) |
| **`3xx`** 如 `304` 表示条件请求可复用已存表示 | `304` 没有正文，只用于条件 `GET`/`HEAD` |
| **`4xx`** `400` 请求无效；`401` 缺少或无效凭据；`403` 拒绝；`404` 不存在或按策略隐藏；`409` 冲突；`429` 请求过多 | `401` 必须带适用的 `WWW-Authenticate` 质询；`403` 与隐藏式 `404` 的选择见[授权章](#36.%20%E6%9C%8D%E5%8A%A1%E6%80%8E%E6%A0%B7%E9%80%90%E6%AC%A1%E7%A1%AE%E8%AE%A4%E8%BF%99%E4%B8%AA%E4%B8%BB%E4%BD%93%E8%83%BD%E5%AF%B9%E8%BF%99%E4%BB%BD%E8%B5%84%E6%BA%90%E5%81%9A%E8%BF%99%E4%B8%AA%E5%8A%A8%E4%BD%9C%EF%BC%9F) |
| **`5xx`** `500` 未预期的服务端错误；`502` 上游响应无效；`503` 暂时不能处理；`504` 网关等上游超时 | 它们来自服务端或网关；客户端自己等到超时，没有任何状态码 |

本例中，`user-17` 仍有权限时，API 回 `200` 和上面的表示；请求没有带有效凭据时回 `401` 加 `WWW-Authenticate`。各错误怎样写成可判定的正文、多个错误同时成立时先报哪个，见 [API 契约章](#37.%20%E6%80%8E%E6%A0%B7%E8%AE%A9%E8%B0%83%E7%94%A8%E6%96%B9%E5%8F%AF%E9%9D%A0%E5%9C%B0%E5%88%A4%E6%96%AD%20API%20%E7%9A%84%E6%88%90%E5%8A%9F%E3%80%81%E5%A4%B1%E8%B4%A5%E5%92%8C%E5%8F%98%E5%8C%96%EF%BC%9F)。

### 页面什么时候才算拿到结果

页面收到 `fetch()` 交出的 `Response` 时，已经能读状态和响应头。`404`、`500` 也会交出 `Response`，所以代码先查 `response.ok` 或 `status`，再读正文。报表即使回了 `200`，读正文时断线或拿到不合法的 JSON，页面也还没有可显示的数据。TLS 握手失败或浏览器不允许脚本读取响应时，`fetch()` 会直接拒绝。完整规则见 [fetch 履行不等于请求成功](../../frontend/javascript/promises-and-async-functions.md#fetch%20%E5%B1%A5%E8%A1%8C%E4%B8%8D%E7%AD%89%E4%BA%8E%E8%AF%B7%E6%B1%82%E6%88%90%E5%8A%9F)。其他客户端各有判定点。Axios 默认按 `validateStatus` 决定哪些状态进入错误分支。使用 XMLHttpRequest 时，即使触发了 `load`，也要再检查状态码。

### 下一步：这份 200 能不能被缓存复用？

页面现在拿到了报表 42 的 `200` 和完整 JSON。用户第二次打开同一份报表时，浏览器也许还存着这份响应。接下来要判断能否直接用旧副本，以及服务端什么时候需要重新确认版本和访问权。见[一份 HTTP 响应什么时候可以直接复用，什么时候必须回源确认？](#34.%20%E4%B8%80%E4%BB%BD%20HTTP%20%E5%93%8D%E5%BA%94%E4%BB%80%E4%B9%88%E6%97%B6%E5%80%99%E5%8F%AF%E4%BB%A5%E7%9B%B4%E6%8E%A5%E5%A4%8D%E7%94%A8%EF%BC%8C%E4%BB%80%E4%B9%88%E6%97%B6%E5%80%99%E5%BF%85%E9%A1%BB%E5%9B%9E%E6%BA%90%E7%A1%AE%E8%AE%A4%EF%BC%9F)。

> [!info]- 来源
> - HTTP 语义、表示与内容协商、方法的安全与幂等性及自动重试、状态码、`401` 质询（“HTTP 的含义和线上格式是两层”“请求怎样说明‘想要什么’”“方法的两个性质”“状态码只描述这一次请求”）：[IETF RFC 9110, HTTP Semantics](https://www.rfc-editor.org/rfc/rfc9110.html)，2022-06，§3、§6–§9（§9.2.1–§9.2.2）、§11.6.1、§12、§15；核对于 2026-11-12。
> - HTTP/1.1 消息语法、正文定界、持久连接与流水线：[IETF RFC 9112](https://www.rfc-editor.org/rfc/rfc9112.html)，2022-06，§2、§6、§9；HTTP/2 流、帧、流量控制与 TCP 队头阻塞：[IETF RFC 9113](https://www.rfc-editor.org/rfc/rfc9113.html)，2022-06，§1、§3–§6；HTTP/3 与 QUIC 流的映射：[IETF RFC 9114](https://www.rfc-editor.org/rfc/rfc9114.html)，2022-06，§1–§4。均核对于 2026-11-12。
> - HPACK：[IETF RFC 7541](https://www.rfc-editor.org/rfc/rfc7541.html)，2015-05，§1–§2；QPACK 与动态表阻塞：[IETF RFC 9204](https://www.rfc-editor.org/rfc/rfc9204.html)，2022-06，§1–§2.1.2。
> - TCP 建连、字节流与半关闭（“建立连接”）：[IETF RFC 9293](https://www.rfc-editor.org/rfc/rfc9293.html)，2022-08，§3、§3.5–§3.6.1；QUIC 流与流量控制：[IETF RFC 9000](https://www.rfc-editor.org/rfc/rfc9000.html)，2021-05，§2–§4；连接级拥塞控制：[IETF RFC 9002](https://www.rfc-editor.org/rfc/rfc9002.html)，2021-05，§7；QUIC 中的 TLS：[IETF RFC 9001](https://www.rfc-editor.org/rfc/rfc9001.html)，2021-05，§4–§5。均核对于 2026-11-12。
> - TLS 1.3 的握手认证、数据机密性与完整性、早期数据重放（“TLS 证明什么”“0-RTT”）：[IETF RFC 9846, TLS 1.3](https://www.rfc-editor.org/info/rfc9846/)，2026-07，§1.2、§2、§4.5、§5.2、§8；该版本已取代 RFC 8446。服务身份与访问名称匹配：[IETF RFC 9525](https://www.rfc-editor.org/rfc/rfc9525.html)，2023-11，§1.1、§6；证书撤销没有通用的完整高效检查方案：[IETF RFC 9325](https://www.rfc-editor.org/rfc/rfc9325.html)，2022-11，§7.5；浏览器端撤销数据的一个实例：[Chromium CRLSets](https://www.chromium.org/Home/chromium-security/crlsets/)。HTTP 早期数据与 `425 Too Early`：[IETF RFC 8470](https://www.rfc-editor.org/rfc/rfc8470.html)，2018-09，§2–§5。均核对于 2026-11-12。
> - DNS 委派与解析器缓存（“发到网络之前”）：[IETF RFC 1034](https://www.rfc-editor.org/rfc/rfc1034.html)，1987-11，§4–§5；DNS 负缓存：[IETF RFC 2308](https://www.rfc-editor.org/rfc/rfc2308.html)，1998-03，§3–§5。
> - Fetch 的 Service Worker、HTTP 缓存与连接获取分层，脚本不能设置 `Cookie`：[WHATWG Fetch Standard](https://fetch.spec.whatwg.org/)，Living Standard，2026-10-19 版，核对于 2026-11-12。XMLHttpRequest 事件：[WHATWG XMLHttpRequest Standard](https://xhr.spec.whatwg.org/)，Living Standard，2026-11-11 版；Axios 非 2xx 与 `validateStatus`：[Axios Handling Errors](https://axios-http.com/docs/handling_errors)，核对于 2026-11-12。
> - `429 Too Many Requests`：[IETF RFC 6585](https://www.rfc-editor.org/rfc/rfc6585.html)，2012-04，§4。资源提示：[WHATWG HTML Living Standard, Link types](https://html.spec.whatwg.org/multipage/links.html#linkTypes)，§4.6.8.5、§4.6.8.18–§4.6.8.20，核对于 2026-11-12。
> - REST 约束（callout）：[Roy T. Fielding, Architectural Styles and the Design of Network-based Software Architectures](https://www.ics.uci.edu/~fielding/pubs/dissertation/rest_arch_style.htm)，2000，第 5 章。
## 34. 一份 HTTP 响应什么时候可以直接复用，什么时候必须回源确认？

上一章的读取拿到了报表 42 的 `200`。用户再次打开它时，如果每次都传完整正文，内容没变也要重新下载。如果一律交出已存正文，报表已经更新、甚至用户已经被撤权时，页面仍可能显示旧副本。本章跟着这次重复读取，看缓存什么时候能够直接回答，什么时候必须向服务端确认。服务端用 Redis 一类组件保存数据是另一条路径。见[加了缓存之后，读到的数据最多会旧多久？](#30.%20%E5%8A%A0%E4%BA%86%E7%BC%93%E5%AD%98%E4%B9%8B%E5%90%8E%EF%BC%8C%E8%AF%BB%E5%88%B0%E7%9A%84%E6%95%B0%E6%8D%AE%E6%9C%80%E5%A4%9A%E4%BC%9A%E6%97%A7%E5%A4%9A%E4%B9%85%EF%BC%9F)。

### 沿用的案例：浏览器私有缓存里存着 v7

报表 42 的 `200` 还有两个与复用有关的响应字段。API 用 `ETag` (entity tag，实体标签) 为选中的 JSON 表示标记版本，用 `Cache-Control` 告诉缓存能怎样保存和复用它。下面补上这两个字段。

~~~http
HTTP/1.1 200 OK
Content-Type: application/json
Content-Language: zh-CN
ETag: "report-42-v7"
Cache-Control: private, no-cache
Vary: Accept-Language

{"id":42,"title":"Service health","status":"ready","delivery":{"channel":"email","recipients":["reader@example.test"]},"note":"Draft"}
~~~

浏览器把这份响应存进自己的 private cache (私有缓存)。下次仍请求同一表示时，浏览器手上有原来的正文，也有能让服务器判断这份正文是否仍匹配的标签 `"report-42-v7"`。服务端比较标签是否相等，示例写成 `v7` 是为了方便读者追踪版本。

### 缓存复用前要回答的三个问题

同一 URL 可能按语言返回不同正文，允许存下来也可能只允许短时复用。浏览器、CDN 或代理作为 HTTP 缓存时，要依次回答三个问题。

1. **能不能存。** 响应带 `no-store` 就不存；共享缓存还要遵守 `private` 等限制。其余响应按状态码和指令判断。
2. **缓存键是否匹配。** 缓存通常按请求方法和目标 URI 区分响应；响应里的 `Vary` 再列出影响表示的请求字段。本例的 `Vary: Accept-Language` 意味着英文偏好的请求不能拿走中文表示。
3. **是否仍新鲜。** `max-age=60` 表示响应的 age (年龄，自源站生成或成功验证以来经过的估计时间) 小于 60 秒时新鲜。恰好 60 秒时已经不新鲜。

三个问题都答“是”，且没有指令要求先验证，缓存可以直接交出存储的响应。找到匹配的旧响应和它的 ETag，却发现已过期或必须验证时，缓存可发 conditional request (条件请求)，把 ETag 放进 `If-None-Match` 请服务器核对。手上没有匹配的旧响应时，照常向源站请求。在特定情况下，缓存指令也可以允许直接使用过期的响应。

验证器和新鲜期管不同的事：ETag 只在需要验证时才用；仍新鲜的响应不会因为带了 ETag 就提前回源。缓存键和验证器必须覆盖 API 实际协商的所有维度，但它们都不是对象权限检查。

### 常用指令各允许什么

| 指令 | 含义 | 常见误解 |
| --- | --- | --- |
| `max-age=N` | age 小于 N 秒时新鲜，可不问源站直接复用 | 以为过期就绝不能用；有些指令或配置允许使用特定的过期响应 |
| `no-cache` | 可以存，但每次复用前都必须先向源站验证 | 以为是“不要缓存” |
| `no-store` | 不要存储这次请求和响应 | 以为能单独保证隐私；它只约束合规缓存的存储行为 |
| `private` | 只允许浏览器这类私有缓存存，共享缓存不得存 | 以为它做了用户间授权隔离或内容保密 |
| `public` | 允许共享缓存存储，即使响应按默认规则不可存，例如请求带了 `Authorization` | 以为“public”管的是谁能访问；它只放宽存储许可 |
| `immutable` | 新鲜期内表示不会变化，浏览器无需验证，用户普通刷新时也不必发条件请求 | 以为内容从此永不过期；它只在新鲜期内生效 |

`private` 对本例很关键。浏览器到 BFF 的请求靠 `Cookie` 认证，不带 `Authorization`；若 BFF 前面有 CDN 或共享代理，而响应没有声明 `private` 或 `no-store`，一个用户的可缓存响应就可能被共享缓存存下，再交给另一个用户。

本例选 `private, no-cache`：允许浏览器存，但每次复用前都回源，于是每次复用都会经过一次服务端授权。

### 回源验证：If-None-Match 与 304 的完整路径

用 `no-store` 时，缓存不会保存这次响应。用户再读未改动的 v7，仍要传一次完整正文。条件读取保留网络往返和授权检查，让缓存用存下的 ETag 向源站核对，匹配时复用正文。若正文很小、重复读取很少，或内容不应留在设备上，直接返回完整响应更合适。

页面用默认缓存模式再次 `fetch()` 报表 42。页面只发普通 `GET`，HTTP 缓存发现存储的响应要求验证，便在网络请求上自动加 `If-None-Match: "report-42-v7"`。

![报表读取经缓存验证到达服务，再按授权与版本得到 304、200 或拒绝，并交回页面](../../engineering-foundations/services/resources/http-request-route.svg)

图上排是请求：Service Worker 原样转发，浏览器按 Cookie 规则附上会话凭据，缓存加上验证字段，连接层复用或新建连接。服务端按固定顺序处理：

1. **先确认主体和权限。** BFF 验证会话，API 确认 `user-17` 当前仍能读 `acct-17` 的报表 42。若他已被移出账户，本例回隐藏式 `404`，缓存也不会交出旧正文。图中同时列出可以公开资源存在时的 `403`。见[授权章](#%E9%9A%90%E8%97%8F%E5%BC%8F%20404%20%E8%BF%98%E6%98%AF%20403)。
2. **再比较版本。** 权限通过后，服务端看被选中的表示是否仍匹配 `"report-42-v7"`。`If-None-Match` 用 weak comparison (弱比较)。即使标签带 `W/` 前缀，比较的仍是引号内的标识。修改报表时会要求更严格的版本比较。见[强 ETag 怎样标记一个版本](#%E5%BC%BA%20ETag%20%E6%80%8E%E6%A0%B7%E6%A0%87%E8%AE%B0%E4%B8%80%E4%B8%AA%E7%89%88%E6%9C%AC)。
3. **按结果回复。**
   - 表示未变：回无正文的 `304 Not Modified`，并带上 `200` 时本会发送的 `ETag`、`Cache-Control`、`Vary` 等字段，供缓存更新存储的元数据。
   - 表示已变：回新的 `200`、新正文和新 ETag，例如报表被编辑后的 `"report-42-v8"`。

~~~http
HTTP/1.1 304 Not Modified
ETag: "report-42-v7"
Cache-Control: private, no-cache
Vary: Accept-Language
~~~

图下排是结果怎样交回页面。网络上是 `304` 时，缓存先用它更新存储的响应，再把存储的 `200` 和原正文交给页面，所以页面看到的是 `200` 加 v7 正文，而不是 `304`。网络上是 `200` 时，缓存保存新表示，页面得到新正文。被拒绝时，页面进入错误分支，不会拿旧正文冒充成功。

#### 脚本手动加 If-None-Match 会改变缓存模式

页面脚本若在默认缓存模式的请求里自己写 `If-None-Match`，Fetch 会把这次请求的缓存模式改成 `no-store`，走的就不是上面的自动验证路径。此时网络上的 `304` 会原样成为页面看到的 `304`：`response.ok` 为 `false`，也没有旧正文自动拼回来。通常应让浏览器缓存管理验证；只有应用明确要自己保存表示、自己处理 `304` 时，才手动设置验证字段。

### 新鲜期内撤权，缓存仍可能交出旧正文

把策略换成 `private, max-age=60`，情况就变了：在这 60 秒内，浏览器可以不问服务器直接复用正文。若 `user-17` 在第 10 秒被移出 `acct-17`，他在接下来的 50 秒里仍可能看到 v7，因为这期间根本没有请求到达服务端，也就没有授权检查。

若缓存到期后不会再交出过期响应，这里的 50 秒就是撤权后还能从缓存取得 v7 的上界。产品允许短时延迟并希望省掉往返时，`max-age` 有用。每次复用都要重新确认访问权时，用 `no-cache`。已经显示或被用户另存的副本无法靠缓存策略收回。

### 用户范围的响应怎样写缓存字段

按用户或账户变化的响应，要显式声明缓存策略，不能依赖默认行为：

- **成功表示。** 至少 `private`，挡住共享缓存。本例报表 42 的 `200` 用 `private, no-cache`。
- **隐藏式 `404` 和其他授权结果。** RFC 9110 允许缓存对 `404` 做启发式缓存，状态码本身挡不住存储。本例对隐藏式 `404`、`401`、`403` 这类按主体变化的结果设 `Cache-Control: private, no-store`，避免旧的拒绝结果在权限变化后继续被复用。
- **`Vary: Origin`。** API 若按请求来源动态选择 CORS 的 `Access-Control-Allow-Origin`，要加 `Vary: Origin`，让缓存区分不同来源的表示。它只区分来源，不区分同一来源下的不同用户，不保护私有数据（CORS 见[会话章的跨源读取一节](#%E8%B7%A8%E6%BA%90%E8%AF%BB%E5%8F%96%EF%BC%9A%E8%AF%B7%E6%B1%82%E5%88%B0%E8%BE%BE%E5%92%8C%E5%93%8D%E5%BA%94%E5%8F%AF%E8%AF%BB%E6%98%AF%E4%B8%A4%E4%BB%B6%E4%BA%8B)）。
- **ETag 与 `Vary` 一致。** `Vary` 先选出匹配的旧响应，ETag 再用于验证这份表示。若中文 JSON 和英文 JSON 的字节不同，两份表示需要各自的强标签。见[强 ETag 怎样标记一个版本](#%E5%BC%BA%20ETag%20%E6%80%8E%E6%A0%B7%E6%A0%87%E8%AE%B0%E4%B8%80%E4%B8%AA%E7%89%88%E6%9C%AC)。

公开的静态资源走另一种策略：把内容摘要放进文件名，同一 URL 永远对应同一内容，于是可以设很长的 `max-age` 并加 `immutable`；入口 HTML 则每次验证。这套发布做法见[发布新版本时，怎样让缓存和还开着的旧页面都不出错？](../../frontend/delivery/hashed-release-and-caching.md)。

### 下一步：服务端凭什么认定请求来自 user-17？

本例的 `private, no-cache` 让复用请求每次都到服务端。即使 v7 一直没变，服务端也要先确认当前用户是否有权读取，才会让缓存拿出旧正文。下一章从这次回源请求携带的 Cookie 开始，看 BFF 和 API 怎样分别认出同一个 `user-17`。见[请求怎样带上可信的身份，浏览器又替服务守住哪些边界？](#35.%20%E8%AF%B7%E6%B1%82%E6%80%8E%E6%A0%B7%E5%B8%A6%E4%B8%8A%E5%8F%AF%E4%BF%A1%E7%9A%84%E8%BA%AB%E4%BB%BD%EF%BC%8C%E6%B5%8F%E8%A7%88%E5%99%A8%E5%8F%88%E6%9B%BF%E6%9C%8D%E5%8A%A1%E5%AE%88%E4%BD%8F%E5%93%AA%E4%BA%9B%E8%BE%B9%E7%95%8C%EF%BC%9F)。

> [!info]- 来源
> - 缓存三问、缓存键与 `Vary`、新鲜度与 age、验证、`max-age`、`no-cache`、`no-store`、`private`、`public`，以及带 `Authorization` 请求的共享缓存存储限制（“缓存复用前要回答的三个问题”“常用指令各允许什么”）：[IETF RFC 9111, HTTP Caching](https://www.rfc-editor.org/rfc/rfc9111.html)，2022-06，§2、§3（含 §3.5）、§4.2–§4.3、§5.2.2；`private` 与 `no-store` 的隐私限制见 §5.2.2.5、§5.2.2.7、§7.3；核对于 2026-11-12。
> - `immutable`：[IETF RFC 8246, HTTP Immutable Responses](https://www.rfc-editor.org/rfc/rfc8246.html)，2017-09，§2–§3。
> - ETag、`If-None-Match` 的弱比较、`304` 必须携带的字段、`404` 可启发式缓存（“回源验证”“用户范围的响应”）：[IETF RFC 9110, HTTP Semantics](https://www.rfc-editor.org/rfc/rfc9110.html)，2022-06，§8.8.3、§13.1.2、§15.1、§15.4.5、§15.5.5；核对于 2026-11-12。
> - 默认缓存模式下自动验证、`304` 经缓存更新后交出存储响应、请求带条件字段时缓存模式改为 `no-store`（“脚本手动加 If-None-Match”）：[WHATWG Fetch Standard](https://fetch.spec.whatwg.org/)，Living Standard，2026-10-19 版，HTTP-network-or-cache fetch；核对于 2026-11-12。
## 35. 请求怎样带上可信的身份，浏览器又替服务守住哪些边界？

上一章里，报表 42 回源验证时，浏览器带回了 Cookie。要用它认出 `user-17`，BFF 必须能查到当时怎样建立会话、会话里登记了谁。我们先回到登录的那一刻，再顺着 Cookie 找到 BFF、顺着访问令牌到 API。后半章沿同一条路径看浏览器的安全边界，为下一章的资源授权留下可信的请求主体。

### 会话与令牌：谁在请求

#### 登录涉及的四种凭据

独立的报表站点可以验证本地密码后建会话。几个应用共用登录时，可以把认证交给同一个 Identity Provider (身份提供方，IdP)。本例的 IdP 是 `https://idp.identity.test`，BFF 以 `reports-bff-client` 的 client ID 注册。用户先去 IdP 登录，BFF 取回结果并建站内会话。日常调用时，浏览器只需带 Cookie，BFF 自己向 API 出示凭据。应用要维护外部身份与本地用户的绑定，登录也依赖 IdP 可用。

用户通过 OAuth 2.0 委托 BFF 访问报表 API。BFF 用代表这份 OAuth grant (授权委托) 的授权码换取 Access Token (访问令牌)，实际授予的 scope (授权范围) 限定令牌可用于哪些访问。OpenID Connect (OIDC) 在这一流程上再交给 BFF 一份 ID Token (身份令牌)，让它核实 IdP 的认证结果。按登录、读报表和续期的顺序看，四种凭据各有接收方。

| 凭据 | 谁持有、发给谁 | 这一步能继续做什么 |
| --- | --- | --- |
| ID Token | 登录时由 IdP 交给 BFF | BFF 核实用户身份，绑定本地用户并建立会话 |
| 会话 Cookie | 浏览器随请求发给 `reports.example.test` | BFF 找回该用户仍有效的服务端会话 |
| Access Token | BFF 用 `Authorization: Bearer …` 发给 API | API 验证令牌，得到请求主体和令牌允许的范围，然后检查这份报表的权限 |
| Refresh Token (刷新令牌) | 由 BFF 保管，用于 IdP 的令牌和撤销端点 | Access Token 到期时，用它换取新令牌 |

#### 服务端会话 Cookie 怎样设计

登录成功后，BFF 生成一个新的随机会话 ID，在服务端保存会话记录，再让浏览器以后带回这个 ID：

~~~http
Set-Cookie: __Host-session=<random-opaque-id>; Path=/; Secure; HttpOnly; SameSite=Lax
~~~

会话 Cookie 的设计规则在全领域以这里为准：

| 规则 | 做法 | 理由 |
| --- | --- | --- |
| ID 只是查找键 | 用密码学安全随机数生成器生成，至少 128 位熵；不含 `user-17`、角色或账户 | 身份和权限存在服务端，不能从 ID 解码或伪造 |
| `__Host-` 前缀 | 要求同时带 `Secure`、`Path=/`，且不带 `Domain` | Cookie 只属于设置它的主机，子域不能扩大或覆盖它的作用域 |
| `Secure` | 只经 HTTPS 发送 | 不在明文链路上暴露 |
| `HttpOnly` | 脚本不能通过 `document.cookie` 读取 | 挡住 XSS 直接读值；挡不住脚本借浏览器发请求 |
| `SameSite` | 本例用 `Lax` | 限制部分跨站请求携带 Cookie。站点的含义和本例的防伪校验见[Cookie 自动发送时，怎样防止伪造变更？](#Cookie%20%E8%87%AA%E5%8A%A8%E5%8F%91%E9%80%81%E6%97%B6%EF%BC%8C%E6%80%8E%E6%A0%B7%E9%98%B2%E6%AD%A2%E4%BC%AA%E9%80%A0%E5%8F%98%E6%9B%B4%EF%BC%9F) |
| 有 Cookie 不等于已认证 | 每次请求都查服务端记录的过期时间、撤销状态和账户状态 | Cookie 只是 HTTP 字段，也可以装偏好一类的非身份数据 |
| 权限变化时换 ID | 登录成功、密码重置、权限等级变化时销毁旧 ID、签发新 ID | 防会话固定：攻击者预先塞给浏览器的匿名 ID 不能在登录后继续有效 |
| 超时由服务端执行 | 空闲超时和绝对超时都记在服务端 | 浏览器端的过期时间可被篡改或复制 |
| 退出先撤服务端 | 先撤销服务端会话记录，再让浏览器删 Cookie | 删 Cookie 只停止以后的自动发送，已被复制的旧 ID 要靠服务端拒绝 |

这个 Cookie 由 `reports.example.test` 设置并只限该主机，浏览器不会把它发给 `api.reports.example.test`。它只认证到 BFF；BFF 从服务端会话取出 API 访问令牌，再由自己调用 API。

#### Bearer 令牌：不透明令牌与 JWT

bearer token (持有者令牌) 可以被持有人拿来向 API 发请求，是否准许仍由 API 校验。用不透明令牌时，要靠状态查询确认它是否仍有效。若频繁查询的往返和对 IdP 的依赖难以接受，且允许撤销延迟，可以改用 API 能本地验证的签名令牌。

- **不透明令牌**：API 调 introspection（令牌状态查询）询问 IdP。API 往往缓存查询结果；缓存越久，撤销后令牌仍被接受的窗口越长。
- **JWT（JSON Web Token）**：API 离线验证签名和声明，不必每次回 IdP。验证项包括受信密钥、允许的算法、`iss`、`aud`、令牌用途、有效期和 scope。代价是已撤销的 JWT 通常会一直被接受到过期，除非 API 另做撤销查询或拒绝列表。

JWT 是一种声明格式，不是“已验证身份”的同义词。签名只证明声明没被篡改、由受信签发者签出；载荷通常可被任何人读取，签名不提供保密性。只做 Base64URL 解码不是验签。ID Token 和 Access Token 即使都是 JWT，也要各自检查自己的受众和用途，不能互换使用。

#### BFF 还是浏览器内客户端

页面脚本可以直接拿令牌调用报表 API。它是 public client (公开客户端)，在用户设备上无法保守静态密钥，须采用[授权码与 PKCE 校验](#%E6%8E%88%E6%9D%83%E7%A0%81%E7%99%BB%E5%BD%95%EF%BC%9A%E6%AF%8F%E4%B8%80%E6%AD%A5%E9%98%B2%E4%BB%80%E4%B9%88)。同源恶意脚本可从 `localStorage` 读走 bearer 令牌，并带出浏览器使用。改存内存能减少持久暴露，但恶意脚本仍可能借应用发起请求。若 IdP 签发 Refresh Token，须把它绑定到客户端实例持有的密钥，或每次使用时轮换。

本例让 BFF 保存 Access Token 和 Refresh Token。浏览器带会话 Cookie，BFF 查会话后才把 Access Token 附到固定的 API 请求上。API 沿用原来的验证和授权规则。这样页面脚本拿不到令牌，每个 API 请求则多经一次转发。BFF 还要维护会话、刷新令牌，并限制可代理的主机、路径和方法。恶意同源脚本仍可借会话发请求，基于 Cookie 的会话也需要 CSRF 防护。若只能托管静态页面，且 API 支持浏览器直连，也可以采用公开客户端，但要评估令牌暴露的风险。

#### 授权码登录：每一步防什么

早期浏览器应用用 implicit grant (隐式授权) 从授权回调直接取得 Access Token，省去向 Token Endpoint 兑换的往返。令牌若从浏览器泄露，在有效期内就可能被重放。授权码流程保留浏览器跳转，回调返回短期、一次性的授权码（code），令牌在兑换时才交付。公开客户端没有静态密钥，授权码若泄露，也必须能验证兑换来自本次发起者。Proof Key for Code Exchange (授权码交换证明密钥，PKCE) 让客户端在发起时提交随机值的摘要，兑换时再出示原值。应用因此要维护这份短期登录状态。公开客户端须采用 PKCE，本例的 BFF 是 confidential client (机密客户端)，在客户端认证之外也用 PKCE 将授权码绑定到这次事务。

先看浏览器和 BFF 各带回了什么。浏览器负责把用户带到 IdP，再把一次性的 code 带回 BFF。BFF 从服务端向 IdP 的 Token Endpoint 兑换令牌，浏览器最后只收到本站的会话 Cookie。图中的三个随机值分别核对三个交接点。`state` 连起发起登录的浏览器事务和回调，`code_verifier` 是兑换时要出示的原值，`nonce` 让 BFF 能确认 ID Token 对应这次认证。图中编号与下文逐步对应。

```mermaid
%%{init: {"sequence": {"width": 170, "actorMargin": 30, "mirrorActors": false}}}%%
sequenceDiagram
    participant B as 浏览器
    participant F as BFF
    participant A as IdP 授权端点
    participant T as IdP Token Endpoint
    B->>F: 访问登录入口
    Note over F: ① 建事务记录：<br/>state、nonce、<br/>code_verifier、预期 iss、<br/>精确回调地址、未使用标记
    F-->>B: ② 302 到 IdP<br/>Set-Cookie: __Host-oidc-tx<br/>参数：code_challenge（S256）、<br/>state、nonce、redirect_uri
    B->>A: 授权请求
    Note over B,A: 用户在 IdP 完成认证
    A-->>B: 302 到回调：code、state、iss
    B->>F: ③ GET /oidc/callback<br/>（code、state、iss）<br/>带 __Host-oidc-tx
    Note over F: iss 精确等于预期；<br/>凭 Cookie 找到事务；<br/>原子条件更新：state 匹配、<br/>未过期、未消费 → 已消费
    F->>T: ④ code、code_verifier、<br/>相同 redirect_uri、<br/>客户端认证
    Note over T: code 未用过，<br/>绑定本 client 与回调，<br/>PKCE 匹配
    T-->>F: ID Token、Access Token<br/>（可能还有 Refresh Token）
    Note over F: ⑤ 验证 ID Token（含 nonce），<br/>按 (iss, sub) 绑定 user-17
    F-->>B: ⑥ Set-Cookie: __Host-session<br/>（全新 ID）<br/>销毁匿名上下文<br/>与登录前的会话 ID
```

图上没写出的条件，以及每一步防的是什么：

1. **开始事务。** 签发者、各端点、client ID 和回调 `https://reports.example.test/oidc/callback` 都来自受信配置。BFF 给浏览器一个短期的 `__Host-oidc-tx` Cookie，属性为 `Path=/; Secure; HttpOnly; SameSite=Lax`。它是查询本次事务的键。IdP 会用跨站的顶层 `GET` 把浏览器带回这个地址，`Lax` 允许 Cookie 随回调带回。
2. **发起授权。** 对 32 个新随机字节做无填充 Base64URL 编码，得到 43 字符的 `code_verifier`。BFF 保留它，并送出摘要 `code_challenge = BASE64URL(SHA-256(ASCII(code_verifier)))` 和 `code_challenge_method=S256`。省略该方法时，RFC 7636 默认使用 `plain`。请求还带 `response_type=code`、`client_id` 和 `scope=openid reports.read`，其中 `reports.read` 申请读取报表 API 的 scope，账户成员关系仍由 API 核实。
3. **回调校验。** 从 `__Host-oidc-tx` 找到未过期的事务。把回调的 `iss` 与事务里预先记录的签发者比对，以免将一个授权服务器的 code 送给另一个服务器兑换。本例的 IdP 声明支持 RFC 9207，错误响应也须带 `iss`。核对 `state` 后用条件更新把事务由未使用标记为已消费，阻止两个并发回调同时进入兑换。校验失败就在这里结束。
4. **兑换 code。** 经已验证的 TLS 连接调用 Token Endpoint，发送 `grant_type=authorization_code`。截获 code 的人没有 verifier，兑换不了。
5. **验证身份并绑定账户。** 逐项规则见下一小节；防的是 ID Token 被替换或重放。
6. **建立新会话。** 服务端保存身份、会话 ID、有效期与 API grant 的关联；全新的会话 ID 防会话固定。

当客户端接入多个授权服务器时，发起授权就要把预期签发者与该浏览器事务绑定，以防 mix-up (授权服务器混淆)。回调到达后，先核对授权响应里的签发者标识是否与预期一致，例如上面的 RFC 9207 `iss`。无法用这类机制时，可为每个签发者登记不同的回调地址，再核对实际收到回调的地址是否与预期签发者的地址一致。校验失败就结束流程。校验通过后，到与预期签发者绑定的令牌端点兑换授权码。

RFC 9700 允许在确认授权服务器支持 PKCE 时，用 PKCE 防护回调的 Cross-Site Request Forgery (跨站请求伪造，CSRF)。本例仍显式检查 Cookie、`state` 和 `nonce`。报表业务请求进入变更处理器之前，还有[独立的 CSRF 校验](#Cookie%20%E8%87%AA%E5%8A%A8%E5%8F%91%E9%80%81%E6%97%B6%EF%BC%8C%E6%80%8E%E6%A0%B7%E9%98%B2%E6%AD%A2%E4%BC%AA%E9%80%A0%E5%8F%98%E6%9B%B4%EF%BC%9F)。

回调端点要尽量小。授权响应里的 code 可能留在浏览器历史、代理日志或 Referer 里，所以回调页不加载第三方脚本、图片和链接，设置 `Referrer-Policy: no-referrer`，日志不记录 code、`state`、令牌或 Cookie，成功后立即转到不含敏感参数的固定页面。若要回到用户原来的路径，只接受服务端允许的站内路径，不能形成开放重定向。固定回调、一次性 code、PKCE 和事务过期缩短了泄漏后的可用时间，但“浏览器绝不会留下回调 URL”不是可依赖的保证。

#### 验证 ID Token 并绑定本地账户

第 5 步在使用 ID Token 中的身份之前，按 OIDC 规则逐项验证：

- 签名和受信算法；
- `iss` 精确等于 `https://idp.identity.test`；
- `aud` 只含 `reports-bff-client`（另一部署若允许额外受众，必须逐个列入信任配置，其他值一律拒绝）；
- 有效期，以及与事务记录相同的 `nonce`；
- 若请求带了 `max_age`，还要检查 `auth_time`。

通过后，用签发者 `iss` 和该签发者为用户分配的主体标识 `sub` 一起查绑定。本例查到 `(https://idp.identity.test, idp-user-4821) → user-17`，因此 BFF 把 `user-17` 写入本站会话。归属哪个租户要到 API 的成员表再查。已有用户若要绑定一个 IdP 身份，要先核实该用户近期已在本站认证，再请用户明确确认并建立唯一绑定。email 可能改变或尚未验证，自动合并账号要避开这一字段。

ID Token 只用来让 BFF 确认身份。IdP 没有给报表 API 签发受众和 scope 都匹配的 Access Token 时，BFF 不得把 ID Token 或其他受众的令牌送给 API。

> [!info] 单点登录不会替每个应用建立本地会话
> IdP 的 SSO（Single Sign-On，单点登录）会话能让同一浏览器访问其他已登记应用时免于重新输入密码，但 IdP 的策略、同意要求或认证时效仍可能要求再次交互。每个应用都要独立校验自己的回调、验证 ID Token、绑定本地身份、创建自己的会话。一个应用退出本地会话，不会结束 IdP 的 SSO 会话，也不会让其他应用一并退出。

> [!info] Token Endpoint 的窄例外
> OIDC Core 允许一个例外：授权码流程中，客户端经已验证的 TLS 连接直接从 Token Endpoint 收到的 ID Token，可以用 TLS 的服务器认证代替签名校验。从浏览器、其他 API 或任何不可信渠道拿到的 ID Token 不适用这条例外。

#### 调用、刷新与三种撤销

**调用 API。** 浏览器向 BFF 发只读 `GET`，自动带上 `__Host-session`；安全方法不改状态，所以不需要 CSRF token。BFF 查到有效会话后，按 Token Endpoint 返回的 `expires_in`（或经验证的令牌到期声明）维护本地到期时间；未到期才把 bearer 发给 API，已到期则先刷新，此时 API 请求还没发出。API 仍是最终验证者：它验证 Access Token，把令牌代表的主体映射为 `user-17`，再按当前成员关系、报表归属和动作授权。

**刷新令牌。** Access Token 到期时可以让用户重新授权。若用户还在看报表，BFF 可以用 Refresh Token 换取新访问令牌，沿用原会话。假设两个浏览器请求同时撞上过期。第一笔刷新可能已经换了 Refresh Token，第二笔再带旧值去换就会失败。因此，下面先合并对同一 grant 的刷新，再在写回时确认会话仍然有效。后一个检查防止刷新中的用户退出后，迟到的响应把会话恢复成有效。

1. BFF 以 grant 为单位取得刷新锁，或把并发请求合并到同一次进行中的刷新；其他进程上的请求等刷新结束后重读会话，避免同一个旧 Refresh Token 被并发提交。
2. 持锁者经可信 TLS 连接、以机密客户端认证向 Token Endpoint 发送 Refresh Token。
3. 成功时，在释放锁之前以“会话仍有效，且 grant 版本与发起刷新时相同”为条件，原子写回新的 Access Token；IdP 若轮换了 Refresh Token，也在同一次更新里替换。条件不成立就丢弃结果、停止本次调用，迟到的刷新响应不能复活已退出或已撤销的会话。
4. 只有条件写回成功后，才用新令牌第一次发送原来的 API 请求。

刷新失败要按原因处理。没有 Refresh Token，或 IdP 明确返回 `invalid_grant`（grant 已失效、过期或撤销），本例停止 API 调用并要求重新授权；本例的 grant 与会话绑定，失效 grant 也结束这条令牌会话。网络超时、`5xx` 或其他不表示 grant 失效的结果，只让本次调用失败：不能据此推断 grant 失效，也不要盲目重发旧 Refresh Token。

![Access Token 到期时 BFF 在服务端加锁刷新，按 invalid_grant、成功与超时分支处理](../../engineering-foundations/services/resources/web-sessions-and-oidc-refresh.svg)

图中的 AT 和 RT 分别是 Access Token 与 Refresh Token。图按两次网络往返编号。第一次去 IdP 换令牌，写回成功才发第二次，也就是原来等着发出的报表请求。

**三种撤销是三件事。** “退出”可能指三种不同的操作，撤销的对象和可见性各不相同：

| 操作 | 撤销什么 | 什么仍可能有效 |
| --- | --- | --- |
| 撤销本地会话 | BFF 的服务端会话记录；随后清除 Cookie | 已签发给 BFF 的令牌在 IdP 侧仍有效，除非另行撤销 |
| 撤销 Refresh Token | 向 IdP 撤销端点提交 RFC 7009 撤销请求 | 同一 grant 已签发的 Access Token：IdP 是否一并撤销由 IdP 决定；离线验证 JWT 的 API 通常接受到令牌过期 |
| 结束 IdP 的 SSO 会话 | 顶层导航到 IdP 的 `end_session_endpoint` | 其他应用的本地会话，除非另配前通道或后通道退出联动 |

RFC 7009 的撤销响应语义在全领域以这里为准：`200` 只表示请求被处理，不说明令牌在撤销前一定有效，也不说明它刚刚才失效；`503` 表示客户端应假定令牌仍然有效，可以稍后重试。撤销 Refresh Token 不等于撤销已经签发的 JWT Access Token。API 若每次查询令牌状态，可在 IdP 撤销生效后拒绝；introspection 结果被缓存时会有观察延迟。API 对 `acct-17` 报表的授权仍由 API 按自己的数据作出，不会因为浏览器删了 Cookie 而失效。

本例先撤销本站会话。用户若同时选择退出 IdP，BFF 要在删除会话前留下跳转所需的信息，然后由浏览器去 IdP。向撤销端点提交 Refresh Token 是另一条服务端路径，可以独立完成。

1. 页面用 `fetch` 向 BFF 发 `POST /logout`，带会话 Cookie、自定义 CSRF 头和精确的 `Origin`；BFF 先完成这些校验。
2. 若本次要请求 IdP 退出，BFF 从活动会话取出已验证的 ID Token 作为 `id_token_hint`，为一次性退出 `state` 建短期事务；若要撤销上游令牌，先保存要提交的 Refresh Token。
3. 撤销服务端本地会话。此后即使旧 Cookie 被复制，服务端也拒绝它。
4. 响应 `200` JSON：清除 `__Host-session`，设置 host-only 的 `__Host-oidc-logout-tx`（`Secure; HttpOnly; Path=/; SameSite=Lax`），并返回用受信 IdP 元数据中 HTTPS `end_session_endpoint` 拼好的退出地址，含 `id_token_hint`、精确登记的 `post_logout_redirect_uri` 和 `state`。不请求 IdP 退出时，只清 Cookie 并返回已退出状态。
5. 若响应带有 `logoutUrl`，页面用 `window.location.assign(logoutUrl)` 导航到 IdP。这样当前页面才会离开本站，`fetch()` 的重定向只改变取响应的地址。
6. IdP 回跳到登记的地址（顶层 `GET`，`Lax` 的事务 Cookie 随之带回），BFF 用 Cookie 找到事务，精确比对并原子消费 `state`。
7. 独立地，BFF 可经 HTTPS 以机密客户端凭据向 IdP 撤销端点提交 Refresh Token。远端不可用不影响本地会话已撤销，但不能宣称上游令牌已即时撤销。

`id_token_hint` 只发给固定的 IdP 退出端点，不发给 API，也不是 API 凭据；页面和回调使用 `Referrer-Policy: no-referrer`。单个应用退出不构成全局退出。

![本地退出、可选的 IdP SSO 退出与单独的令牌撤销各自产生的结果](../../engineering-foundations/services/resources/web-sessions-and-oidc-logout.svg)

#### 本地密码：慢哈希与在线限速

开头提到单站点可以自己验证密码。两条登录路径都能建立本站会话，本地密码路径需要自己承担验证凭据的责任。数据库保存带随机 salt (盐) 的专用密码哈希及其算法和成本参数。数据库一旦泄漏，Argon2id 让每次离线猜测消耗更多内存和计算，在线登录入口则另靠限速。OWASP 给出的 Argon2id 基线示例是 19 MiB 内存、2 次迭代、并行度 1，部署时再按硬件和并发调优。可选的 pepper 存在数据库之外，需要单独保护、轮换和恢复。

密码验证成功后，同样要销毁匿名会话 ID、签发新的随机 ID、建立有服务端超时的本地会话。它只代表本地认证，不会凭空产生 ID Token、OAuth grant 或 API Access Token。

### 浏览器边界：各守什么、都不授予什么

登录后的浏览器能代表 `user-17` 调用 BFF。此时还要判断页面是在显示不可信内容、收到其他页面发起的请求，还是允许对方读取响应或嵌入页面。下表沿这几个交互点说明，应当在哪一步阻止什么。

| 边界 | 控制与成立条件 | 失败时会怎样 | 它不负责什么 |
| --- | --- | --- | --- |
| 网络链路 | HTTPS 证书身份匹配 + TLS 保护（见 [TLS 证明什么](#TLS%20%E8%AF%81%E6%98%8E%E4%BB%80%E4%B9%88)） | 连接终止或显示证书错误；退回明文则链路保护消失 | 识别应用用户，判断能否读报表 |
| 页面解释数据 | 按目标上下文使用安全的 DOM 接口或编码；富文本另行消毒 | 不可信标记被 HTML 解析，生成元素、事件处理器或脚本 | 限制已经在运行的同源脚本 |
| Cookie 自动发送 | 状态变更前，服务端校验 CSRF token 或精确来源 | Cookie 仍随请求到达；防护漏掉时伪造操作进入业务逻辑 | 认证本身、对象授权、脚本注入 |
| 跨源读取 | 预检允许本次方法与请求头；实际响应的来源与凭据字段匹配 | 预检失败则不发实际请求；实际响应检查失败则脚本读不到 | 拦住所有请求、管住非浏览器客户端、授权报表 |
| 页面嵌入 | 响应的 CSP `frame-ancestors` 允许每一层祖先来源 | 浏览器拒绝在该框架中呈现页面 | API、附件和后台任务的服务端权限 |

#### 不可信报表标题怎样安全显示？

XSS（Cross-Site Scripting，跨站脚本）发生在不可信数据变成可执行内容的时候。假设报表 42 的标题被改成了 `<img src=x onerror=alert(1)>`。`textContent` 把整串当普通字符放进标题元素；`innerHTML` 则把它交给 HTML 片段解析器，生成一个 `img` 元素和 `onerror` 处理器。图片加载失败、又没有有效策略拦住内联处理器时，`alert(1)` 就会运行。

![同一标题经 textContent 成为文本，经 innerHTML 被解析为带事件处理器的图像元素](../../engineering-foundations/services/resources/web-browser-security-boundaries-xss.svg)

安全显示的规则按入口分：

- **普通文本**：用框架默认的文本插值或普通元素的 `textContent`。
- **HTML 属性**：固定元素名和属性名，用该属性上下文对应的编码。属性编码不检查 URL 的语义，`javascript:` 这类地址要另行校验。
- **不要拼进去的地方**：脚本、事件处理器、CSS 规则、标签名、属性名。
- **富文本**：只有产品确实支持用户撰写富文本时，才用维护中的 HTML 消毒器过滤允许的元素和属性；清理之后再改写内容可能重新引入风险。
- **执行入口**：框架的 raw HTML 入口同样需要上述检查；不要把不可信字符串交给 `document.write`、`eval` 或 `new Function`，文本插值的安全性不会传递到这些入口。

CSP（Content Security Policy）的脚本指令可以限制内联脚本和脚本来源，降低某些注入的可利用性。它是纵深防御，不能让 `innerHTML` 变成安全的文本接口。恶意脚本一旦在 `reports.example.test` 上运行，就能以页面的身份调用 BFF；`HttpOnly` 只让它读不到 Cookie 值，挡不住它调用 `fetch` 让浏览器代发 Cookie。所以注入点必须修复，服务端也必须逐次授权。

#### origin 与 site：同站子域不可信

origin (源) 由协议、主机和端口组成。site (站点) 按 schemeful site 判定，只比较协议和可注册域。本节引入一个由不可信方控制的旧子域 `https://legacy.example.test`。它和 `https://reports.example.test` 的主机不同，因此跨源。两者都是 HTTPS、可注册域都是 `example.test`，因此同站。稍后的 `api.reports.example.test` 也属于这个站点。

子域可以由不同团队、其他客户或旧系统控制，“同站”不能当作同源或可信身份。`__Host-` 前缀保证旧子域不能把会话 Cookie 的作用域扩大或覆盖到 `reports.example.test`；但用户登录后，浏览器只要主机、路径、`Secure` 和 SameSite 等条件匹配，就会把 Cookie 自动附到发往 `reports.example.test` 的请求上。控制旧子域的人不必读到 Cookie，就可能借用户的现有会话发请求。

#### Cookie 自动发送时，怎样防止伪造变更？

CSRF（Cross-Site Request Forgery，跨站请求伪造）利用浏览器自动携带的登录凭据，让别的页面发起用户并不想要的变更。为展示状态变化，设 BFF 有一个书签端点：`user-17` 可以把报表 42 置顶到自己的书签，初始 `pinned=false`，端点接受表单编码 `pinned=true`。用户直接打开了旧子域的页面，它提交了一个普通表单：

~~~html
<form action="https://reports.example.test/v1/accounts/acct-17/reports/42/bookmark" method="post">
  <input name="pinned" value="true">
</form>
<script>document.forms[0].submit();</script>
~~~

两个页面都是 HTTPS 且同站，所以即使会话 Cookie 是 `SameSite=Lax`，这个同站表单 POST 照样带着 Cookie。表单编码属于浏览器可以直接提交的格式，不需要 CORS 预检。攻击页面不需要读回响应，副作用就可能已经发生。

![同站旧子域的表单 POST 带着会话 Cookie 到达 BFF；来源校验拦下变更，漏检则书签被置顶](../../engineering-foundations/services/resources/web-browser-security-boundaries-csrf.svg)

BFF 从会话 Cookie 认出 `user-17`，校验他操作书签的权限。还需要在写入 `pinned` 前验证请求是否从允许的页面发起，两项凭证分别在下面核对。

- **会话绑定的 CSRF token**：服务端为每个已登录会话生成随机值，放在页面启动数据里；页面在非安全方法的自定义请求头中回传，BFF 与服务端会话里的值比较。攻击页面跨源读不到这个值。传统表单若用 token 作主要校验，必须把有效 token 放进表单。
- **精确来源校验**：只接受精确的 `https://reports.example.test`，拒绝缺失、`null` 或不匹配的 `Origin`。

对 BFF 的会话 Cookie，RFC 10017 建议用 `Strict`。本例为了让用户从外部链接点进来时仍处于登录态，选择 `Lax`，同时对所有状态变更（含退出）校验 token 和 `Origin`。图中的旧子域请求带了 Cookie，却没有会话里的 token，`Origin` 也不匹配。写入因而没有发生，`pinned` 仍为 `false`。登录回调用的是短期事务里的 `state`，书签操作用的是已登录会话绑定的 token。

SameSite 的局限要记清：

- `Lax` 通常会限制真正跨站的不安全方法请求，但允许符合规则的跨站顶层安全方法导航带 Cookie。所以 `GET` 等安全方法绝不能改状态。
- `Lax` 和 `Strict` 都不拦同站子域发起的请求，上面的表单就是例子。
- 确需在跨站嵌入时发送 Cookie，`SameSite=None` 要配 `Secure`，同时保留 CSRF 防护。浏览器的第三方 Cookie 策略仍可能阻止发送。
- 同源 XSS 已经执行时，恶意脚本能读出页面里的 token、调用正常接口。CSRF token 不是 XSS 的修复。

#### 跨源读取：请求到达和响应可读是两件事

same-origin policy (同源策略，SOP) 默认限制页面脚本读取其他 origin 的响应。上一节的表单 POST 已经跨源到达服务器，仍然读不回响应。当两个来源确实要协作时，Cross-Origin Resource Sharing (跨源资源共享，CORS) 让目标服务在响应上声明哪些页面可以读取，浏览器负责执行这个约定。

本例的页面经同源 BFF 访问 API，不需要 CORS。为说明 CORS，看一个变体部署：页面脚本从 `https://reports.example.test` 直接跨源调用 `https://api.reports.example.test`，API 自己设置了一个 host-only 会话 Cookie `__Host-api-session`。

~~~javascript
const response = await fetch('https://api.reports.example.test/v1/accounts/acct-17/reports/42', {
  credentials: 'include',
  headers: { 'X-Report-View': 'compact' },
});
~~~

跨源 Fetch 默认不带目标源的 Cookie，这里显式用了 `credentials: "include"`。`X-Report-View` 不在 CORS 的安全请求头列表里，于是这次请求要过两道检查。

**第一道是 preflight (预检)。** 预检缓存保存的是协商结果。没有可用结果时，浏览器先发一个不带用户 Cookie 的 `OPTIONS`，问 API 是否允许这个来源带上指定请求头和凭据模式发 `GET`。以下报文只展示这次协商相关的字段。

~~~http
OPTIONS /v1/accounts/acct-17/reports/42 HTTP/1.1
Origin: https://reports.example.test
Access-Control-Request-Method: GET
Access-Control-Request-Headers: x-report-view

HTTP/1.1 204 No Content
Access-Control-Allow-Origin: https://reports.example.test
Access-Control-Allow-Methods: GET
Access-Control-Allow-Headers: X-Report-View
Access-Control-Allow-Credentials: true
Vary: Origin
~~~

![带自定义头的跨源 Fetch 先发不带 Cookie 的 OPTIONS；预检通过才发实际 GET，否则 Fetch 拒绝](../../engineering-foundations/services/resources/web-browser-security-boundaries-cors.svg)

预检不通过，浏览器就不发这个带自定义头的实际请求，`fetch` 以 `TypeError` 拒绝。

**第二道：实际响应。** 预检通过后，浏览器发实际 `GET`。两个 HTTPS 子域同站，Cookie 其余条件也满足，所以请求带上 `__Host-api-session`。API 照常认证 Cookie，确认 `user-17` 当前属于 `acct-17` 且有 `report:read`，再按账户和 ID 读报表 42。只有在允许分享结果时，实际响应才带上匹配的 CORS 字段：

~~~http
HTTP/1.1 200 OK
Content-Type: application/json
Access-Control-Allow-Origin: https://reports.example.test
Access-Control-Allow-Credentials: true
Vary: Origin
~~~

![实际 GET 已到达 API 并经过身份与资源授权；响应的 CORS 字段再决定脚本能否读到状态和正文](../../engineering-foundations/services/resources/web-browser-security-boundaries-cors-response.svg)

带凭据的请求，响应必须给出精确的允许来源和小写字面值 `true`，不能用 `Access-Control-Allow-Origin: *`。实际响应缺少或不匹配这两个字段时，即使服务器已经返回 `200`、请求也已完成读取，`fetch` 仍以 `TypeError` 拒绝，脚本看不到状态和正文。反过来，隐藏式 `404` 若要让页面识别，也得带上可读的 CORS 字段；这时 `fetch` 正常返回 `Response`，`status === 404`、`ok === false`，不是 CORS 造成的网络错误。

两道检查的失败都不能代替 API 的认证和授权：预检失败的请求没发出，但没有预检的简单请求（如上一节的表单）会先到服务器。CORS 是浏览器把跨源响应分享给脚本的协议，不是网络防火墙，管不住 `curl` 这类客户端，也不替服务端授权。`Vary: Origin` 与私有数据的缓存字段见[缓存章](#%E7%94%A8%E6%88%B7%E8%8C%83%E5%9B%B4%E7%9A%84%E5%93%8D%E5%BA%94%E6%80%8E%E6%A0%B7%E5%86%99%E7%BC%93%E5%AD%98%E5%AD%97%E6%AE%B5)。像本例主线那样把 API 反向代理到页面同源的路径下，可以省去这次协商；会话必须建立在页面主机上，因为 API 主机的 host-only Cookie 不会发给页面主机。

> [!info] Fetch 对 Cookie 字段的边界
> `Cookie` 请求字段由浏览器按目标 URL 和 Cookie 规则管理，网页脚本不能用 Fetch 或 XHR 手动设置。`Set-Cookie` 是禁止暴露给脚本的响应字段，加 `Access-Control-Expose-Headers` 也读不到，与 Cookie 是否 `HttpOnly` 无关。

#### 页面能被谁嵌入？

clickjacking (点击劫持) 把真实页面放进攻击者控制的框架里，诱导用户点错位置。旧的 `X-Frame-Options: SAMEORIGIN` 能表达只允同源嵌入；如果要允许一个明确的外部合作来源，旧头的 `ALLOW-FROM` 支持不一致，也不适合检查多层祖先。CSP 的 `frame-ancestors` 用来源列表表达嵌入政策，并逐层检查。此处仍只允同源：

~~~http
Content-Security-Policy: frame-ancestors 'self'
~~~

这里只允许同源祖先；任何一层祖先来源不匹配，浏览器就拒绝在该框架里呈现报表。`frame-ancestors` 必须用响应头发送，写在 `meta` 元素里不生效。需要兼容旧客户端时，可另行评估 `X-Frame-Options`，并在目标浏览器上验证。嵌入控制只防报表界面被伪装成按钮，不阻止攻击者直接请求 API，也不替 API 检查报表 42 的权限。WebSocket 握手的来源校验见[实时通道支线](#WebSocket%20%E6%80%8E%E6%A0%B7%E5%BB%BA%E7%AB%8B%E8%BF%9E%E6%8E%A5%E5%B9%B6%E6%8C%81%E7%BB%AD%E6%8E%88%E6%9D%83)。

#### 同一页面加载的远程脚本共享宿主权限

前端按团队拆成独立部署的部分（例如微前端）时，信任边界取决于运行位置，而不是脚本从哪里下载。在同一页面加载的远程脚本，与宿主共享同一文档的全部权限；从另一个 origin 下载脚本不构成隔离。只有跨源 iframe 或另一 origin 的独立文档才建立 origin 边界，那时要单独设计跨源消息、身份和 API 访问。同页的子应用之间，只传资源 ID、非敏感显示数据和受限的数据访问接口，不把会话凭据放进路由、DOM 或共享状态广播。客户端“能显示某个路由”不代替服务端授权；服务端的拒绝要按拒绝呈现，不要误判成代码加载失败、再静默切到另一个版本。

### 下一步：可信主体交给逐次授权

`GET` 回到报表 API 时，它已经能从 Access Token 认出 `user-17`。接下来它要把这个可信主体与请求方选的 `acct-17`、报表 42 和读取动作放在一起，查当前权限。下一章用同一条路径换一个已登录的用户，看这个判定怎样改变响应。见[服务怎样逐次确认这个主体能对这份资源做这个动作？](#36.%20%E6%9C%8D%E5%8A%A1%E6%80%8E%E6%A0%B7%E9%80%90%E6%AC%A1%E7%A1%AE%E8%AE%A4%E8%BF%99%E4%B8%AA%E4%B8%BB%E4%BD%93%E8%83%BD%E5%AF%B9%E8%BF%99%E4%BB%BD%E8%B5%84%E6%BA%90%E5%81%9A%E8%BF%99%E4%B8%AA%E5%8A%A8%E4%BD%9C%EF%BC%9F)。

> [!info]- 来源
> - 会话 Cookie 属性、`__Host-` 前缀与 SameSite 发送条件（“服务端会话 Cookie 怎样设计”“origin 与 site”“CSRF”）：[IETF RFC 6265](https://www.rfc-editor.org/rfc/rfc6265.html)，§4–§5；[draft-ietf-httpbis-rfc6265bis-22](https://datatracker.ietf.org/doc/html/draft-ietf-httpbis-rfc6265bis-22)，2025-12，§4.1.2.5–§4.1.3.2、§5.6.7、§8.8。核对于 2026-11-13：后者仍是 Internet-Draft，尚未作为 RFC 发布。
> - BFF 与浏览器内 OAuth 客户端的令牌边界、代理开销、Cookie 建议（含 `Strict`）、刷新与 CSRF，以及从 implicit grant 转向授权码（“BFF 还是浏览器内客户端”“授权码登录”）：[IETF RFC 10017, OAuth 2.0 for Browser-Based Applications](https://www.rfc-editor.org/rfc/rfc10017.html)，2026-08，§4、§6.1、§6.3、§7.2。
> - 会话 ID 熵、权限变化后轮换、服务端失效与超时：[OWASP Session Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html)，Session ID Entropy、Renew the Session ID After Any Privilege Level Change、Session Expiration；核对于 2026-11-12。
> - 不透明令牌 introspection：[IETF RFC 7662](https://www.rfc-editor.org/rfc/rfc7662.html)，§2.2；JWT 验证算法与用途隔离：[IETF RFC 8725](https://www.rfc-editor.org/rfc/rfc8725.html)，§3；Bearer 请求头：[IETF RFC 6750](https://www.rfc-editor.org/rfc/rfc6750.html)，§2.1。
> - 授权委托、scope 与授权码兑换（“登录涉及的四种凭据”“授权码登录”）：[IETF RFC 6749](https://www.rfc-editor.org/rfc/rfc6749.html)，§1.3、§3.3、§4.1.1–§4.1.4；PKCE 与 `S256`、默认 `plain`、verifier 长度：[IETF RFC 7636](https://www.rfc-editor.org/rfc/rfc7636.html)，§4.1–§4.3、Appendix B；`iss` 参数防 mix-up：[IETF RFC 9207](https://www.rfc-editor.org/rfc/rfc9207.html)，§2；资源指示：[IETF RFC 8707](https://www.rfc-editor.org/rfc/rfc8707.html)，§2；回调校验、多签发者防 mix-up、state/PKCE、code 与 Referer 泄漏、开放重定向、受众限制、公开客户端的 Refresh Token 保护：[IETF RFC 9700](https://www.rfc-editor.org/rfc/rfc9700.html)，2025-01，§2.1–§2.3、§4.1–§4.5（多签发者见 §4.4.2）、§4.11、§4.14。
> - ID Token 验证、可依赖的 claim、Token Endpoint 的 TLS 例外（“验证 ID Token 并绑定本地账户”）：[OpenID Connect Core 1.0 incorporating errata set 2](https://openid.net/specs/openid-connect-core-1_0.html)，2023-12-15，§3.1.2.1、§3.1.3.7、§5.7；联邦账户不按 email 自动合并、链接前要求本地认证：[OWASP Authentication Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html)，Secure Federated Account Linking；核对于 2026-11-12。
> - RP 发起的退出、`id_token_hint` 与 `post_logout_redirect_uri`（“三种撤销”）：[OpenID Connect RP-Initiated Logout 1.0](https://openid.net/specs/openid-connect-rpinitiated-1_0-final.html)，§2–§3；令牌撤销与 `200`/`503` 语义：[IETF RFC 7009](https://www.rfc-editor.org/rfc/rfc7009.html)，§2。
> - Argon2id 参数、盐与 pepper（“本地密码”）：[OWASP Password Storage Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html)，Argon2id、Peppering；核对于 2026-11-12。
> - origin 与 schemeful site（“origin 与 site”）：[WHATWG HTML Standard, Origins](https://html.spec.whatwg.org/multipage/browsers.html#origins)，Living Standard，§7.1.1，核对于 2026-11-12。
> - 安全 DOM 接口、上下文编码、危险上下文、富文本消毒、CSP 纵深防御（“不可信报表标题怎样安全显示？”）：[OWASP Cross Site Scripting Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.html)，Safe Sinks、Output Encoding、Dangerous Contexts、HTML Sanitization、Other Controls；核对于 2026-11-12。
> - Synchronizer token、请求头回传、精确 Origin 校验与 SameSite 的局限（“CSRF”）：[OWASP Cross-Site Request Forgery Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html)，Synchronizer Token Pattern、Using Standard Headers to Verify Origin、Limitations of SameSite；核对于 2026-11-12。
> - 预检、CORS 凭据与实际响应检查、`Cookie`/`Set-Cookie` 字段限制（“跨源读取”）：[WHATWG Fetch Standard](https://fetch.spec.whatwg.org/#cors-protocol)，Living Standard，2026-10-19 版，§2.2.2、§3.1、§3.3.1–§3.3.5、§4.8–§4.10。
> - 旧嵌入控制的来源和祖先检查局限：[IETF RFC 7034, X-Frame-Options](https://www.rfc-editor.org/rfc/rfc7034.html)，2013-10，§2.1–§2.3；`frame-ancestors` 的祖先匹配与 `meta` 不生效（“页面能被谁嵌入？”）：[W3C Content Security Policy Level 3](https://www.w3.org/TR/CSP3/#directive-frame-ancestors)，Working Draft，2026-10-27，§6.4.2。
> - 远程脚本共享宿主权限、跨源 iframe 才建立 origin 边界、服务端逐次授权（“同一页面加载的远程脚本”）：[OWASP Micro Frontend Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Micro_Frontend_Security_Cheat_Sheet.html)，Choose and Enforce Runtime Boundaries、Authorize Every Request on the Server；核对于 2026-11-12。
## 36. 服务怎样逐次确认这个主体能对这份资源做这个动作？

上一章的 API 已经从 Access Token 认出了 `user-17`。如果另一家客户的已登录用户发来一模一样的 URL，服务该查什么才能拒绝他？authentication (认证) 已经回答了请求代表谁，authorization (授权) 要把这个主体和当前的账户、资源及动作放在一起判定。下面沿一次读取走完检查，再把同样的限制带到缓存和后台任务里。

### 案例：同一条路径，不同的主体

沿用[主线四的报表读取案例](#%E6%A1%88%E4%BE%8B%EF%BC%9A%E8%B4%A6%E6%88%B7%E6%8A%A5%E8%A1%A8%E6%9C%8D%E5%8A%A1%E9%87%8C%E7%9A%84%E4%B8%80%E6%AC%A1%E8%AF%BB%E5%8F%96)，本章引入另一个账户的主体 `user-29`：他属于账户 `acct-29`，已经正常登录，与 `acct-17` 没有任何成员关系；`acct-29` 有自己的报表 73（`Usage summary`）。账户 `acct-17` 里没有报表 43，它用来对照“不存在”。两个账户的角色如下：

| 角色 | 允许的动作 | 本例谁持有 |
| --- | --- | --- |
| `viewer` | `report:read` | `user-29` 在 `acct-29` |
| `analyst` | `report:read`、`report:export` | `user-17` 在 `acct-17` |

几次请求和本例的结果：

| 请求 | 当前数据 | 结果 |
| --- | --- | --- |
| `user-17` 读 `GET /v1/accounts/acct-17/reports/42` | 是 `acct-17` 的 `analyst`，报表 42 属于 `acct-17` | `200`，返回 `Service health` |
| `user-17` 读 `acct-17` 的报表 43 | 成员关系有效，但 `acct-17` 没有 43 | `404` |
| `user-29` 读 `acct-17` 的报表 42 | 没有 `acct-17` 的成员关系 | 与报表 43 完全相同的 `404` |
| `user-29` 读 `acct-29` 的报表 42 | 是 `acct-29` 的成员，但 42 不属于 `acct-29` | `404`，不会去读 `acct-17` 的 42 |
| `user-29` 导出自己能读的报表 73 | 报表可见，但 `viewer` 缺少 `report:export` | `403` |
| 没有有效凭据的请求 | — | `401` 加 `WWW-Authenticate` |
| `user-17` 被移出 `acct-17` 后重读，或他提交的导出任务开始执行 | 成员关系已撤销 | API 回 `404`；任务以 `authorization_revoked` 失败 |

### 认证之后，请求里的一切仍是输入

两个用户发来一样的 `GET /v1/accounts/acct-17/reports/42`，认证却交出不同的主体。路径里的 `acct-17` 和 `42` 分别是调用方选的账户和对象。把三者都传给授权判断，才能用服务端的当前数据核实权限。请求正文、缓存键和队列消息里的账户或角色也只是引用，使用时要以可信来源的记录为准。

### 逐次授权的五步

每个请求都按下面五步检查，全领域以这里的骨架为准，本章后续各节逐步展开：

1. **从凭据得到可信主体。** 认证层把会话或访问令牌映射为主体（见[上一章](#%E4%BC%9A%E8%AF%9D%E4%B8%8E%E4%BB%A4%E7%89%8C%EF%BC%9A%E8%B0%81%E5%9C%A8%E8%AF%B7%E6%B1%82)）。不要把请求头或正文里的 `user_id` 当作登录结果。
2. **查主体在所选账户里的当前成员关系。** 路径里的 `acct-17` 只是用户选的范围；一个人可以在不同账户有不同角色，客户端报来的账户和角色都不能代替服务端当前状态。
3. **按角色检查动作，默认拒绝。** `analyst` 只有显式授予的 `report:read` 和 `report:export`。需要返回拒绝结果时，也要判断调用方能否知道对象存在。
4. **在账户内定位对象并完成授权。** 按 `(account_id, report_id)` 查对象，再用对象的分享关系等规则补完检查。只有对象可见且动作允许时，才返回数据或执行操作。本例的角色和账户过滤已足以裁决，下节会说明什么时候需要对象自己的授权规则。
5. **旁路走同一条件。** 应用缓存、附件、导出结果、后台任务，每一条旁路都要确认同样的条件确实生效。worker 的服务账号按最小权限配置，只限制 worker 自己能调用什么服务，不能代替对最终用户的资源授权。

![已验证主体与调用方路径各自进入检查：查当前成员与动作，通过后才按账户取数](../../engineering-foundations/services/resources/web-security-and-authentication-request.svg)

### 角色能给什么，资源检查还要补什么

若逐人配置权限，新来一位分析员就要重填允许的动作。Role-Based Access Control (基于角色的访问控制，RBAC) 把共用的动作归入 `viewer`、`analyst` 等角色，对应第 3 步。角色仍要结合当前成员关系和对象所属账户。进一步，如果同账户的两位 `viewer` 只有一位获准读一份单独分享的报表，服务要在第 4 步加对象级判断。可以按用户和资源的属性使用 Attribute-Based Access Control (基于属性的访问控制，ABAC)，或按分享关系使用 Relationship-Based Access Control (基于关系的访问控制，ReBAC)。需要维护的授权数据也随之增多。权限仅由账户角色决定时，RBAC 加账户范围已经够用。

### 隐藏式 404 还是 403

请求被拒时返回哪个状态码，是一项策略选择，全领域以这里的规则为准：

- **先认证。** 没有有效凭据就回 `401`，并带适用的 `WWW-Authenticate` 质询，例如 `Bearer realm="reports"`。认证先于一切，所以未认证的请求即使带了非数字的报表 ID，也回 `401`，而不是参数错误。
- **对象不可见时隐藏存在性。** 主体没有所选账户的成员关系、没有读权限，或者报表在该账户内不存在，统一回 `404`。响应里的错误类型 `type` 和说明 `detail` 也要相同。本例 `user-29` 读 `acct-17` 的报表 42 得到的响应与报表 43 不存在时相同，从状态码和正文中看不出两者的区别。
- **存在性已无需隐藏时用 `403`。** 主体已经能看到这个对象，只是缺少某个动作的权限，例如 `viewer` 请求导出自己能读的报表 73，回 `403` 说明“已识别身份，但拒绝这个动作”。允许披露资源存在的端点也可以一律用 `403`。

~~~http
HTTP/1.1 404 Not Found
Content-Type: application/problem+json
Cache-Control: private, no-store

{"type":"https://api.reports.example.test/problems/not-found","title":"Report not found","status":404,"detail":"No report is visible under this identifier."}
~~~

隐藏式 `404` 是用户范围的结果，要显式禁止存储，理由见[缓存章](#%E7%94%A8%E6%88%B7%E8%8C%83%E5%9B%B4%E7%9A%84%E5%93%8D%E5%BA%94%E6%80%8E%E6%A0%B7%E5%86%99%E7%BC%93%E5%AD%98%E5%AD%97%E6%AE%B5)。隐藏规则还决定了多个错误同时成立时的顺序：一个隐藏对象即使带着过时的版本标签，也先回 `404`，不能用 `412` 暗示它存在，完整的优先级见[API 契约章](#%E5%A4%9A%E4%B8%AA%E9%94%99%E8%AF%AF%E5%90%8C%E6%97%B6%E6%88%90%E7%AB%8B%E6%97%B6%E5%85%88%E6%8A%A5%E5%93%AA%E4%B8%AA)。

### 按账户过滤读取：参数绑定和主键都不是授权

`user-29` 在 `acct-29` 有读权限，也可以把报表编号写成 42。要保证查询找不到 `acct-17` 的 42，第 4 步必须同时传入已核实的账户和要查的编号。下例的 `?` 是 SQLite 的参数占位符。

~~~sql
SELECT id, title, body
FROM reports
WHERE account_id = ? AND id = ?;
~~~

参数绑定和授权解决两个不同的问题。参数绑定防止输入改写 SQL 语法；授权决定当前主体能否读取绑定后的那一行。绑定了参数、却只按 `id = 42` 读，照样越权；做了授权、却拼接 SQL，照样会被注入。动态排序字段这类标识符通常不能作为普通参数绑定，要从固定的允许列表里选。

只按全局主键取对象是常见漏洞：ORM 的“按主键获取”一类接口只看 ID，不会替你加账户条件。主线五的调试章就以这样一次回归建案，见[怎样把一份缺陷报告变成可证伪的反例？](#52.%20%E6%80%8E%E6%A0%B7%E6%8A%8A%E4%B8%80%E4%BB%BD%E7%BC%BA%E9%99%B7%E6%8A%A5%E5%91%8A%E5%8F%98%E6%88%90%E5%8F%AF%E8%AF%81%E4%BC%AA%E7%9A%84%E5%8F%8D%E4%BE%8B%EF%BC%8C%E5%B9%B6%E7%94%A8%E8%AF%81%E6%8D%AE%E5%AE%A1%E6%9F%A5%E4%BF%AE%E5%A4%8D%EF%BC%9F)。若把主键改成复合键 `(account_id, id)`，让编号按账户分区，它也只约束数据形状，不判断当前用户能否读这一行；查询仍要保留两个谓词，队列里的任务引用也按同一组身份解析。

### 旁路一：应用缓存先授权，再查缓存

为了少查几次报表正文，API 可以在服务端保存数据副本。每次请求仍先查当前成员关系和 `report:read`，有单独分享规则的报表还要检查当前的对象权限。通过后才用 `(acct-17, user-17, 42)` 查本例的缓存。未命中时，按账户和 ID 查到所属行再填充副本。这样即使撤权后旧正文还在，API 也会在取它之前回 `404`。浏览器何时能连这次 API 请求都省下，见[缓存章](#%E6%96%B0%E9%B2%9C%E6%9C%9F%E5%86%85%E6%92%A4%E6%9D%83%EF%BC%8C%E7%BC%93%E5%AD%98%E4%BB%8D%E5%8F%AF%E8%83%BD%E4%BA%A4%E5%87%BA%E6%97%A7%E6%AD%A3%E6%96%87)。

缓存命中还依赖对象身份不变。系统若允许删除、迁移报表或复用编号，命中前必须核验仍是同一个对象及其当前访问规则，或在变更时可靠地让相关副本失效。缓存键要包含哪些维度、写后多久失效，见[加了缓存之后，读到的数据最多会旧多久？](#30.%20%E5%8A%A0%E4%BA%86%E7%BC%93%E5%AD%98%E4%B9%8B%E5%90%8E%EF%BC%8C%E8%AF%BB%E5%88%B0%E7%9A%84%E6%95%B0%E6%8D%AE%E6%9C%80%E5%A4%9A%E4%BC%9A%E6%97%A7%E5%A4%9A%E4%B9%85%EF%BC%9F)。

### 旁路二：导出任务在受理和执行时各授权一次

`user-17` 提交 `POST /v1/accounts/acct-17/reports`，在正文里指定导出报表 42。此时 API 能核对 `report:export`，实际读页的 worker 可能过一段时间才启动，其间用户可能被移出账户。本例要求读数据时权限仍然有效，所以检查要做两次。

1. **受理前授权。** 按五步检查 `user-17` 能否在 `acct-17` 导出报表 42，再检查时间范围、格式、页数等上限，把影响执行的参数规范化。从参数已能判定超限的，在受理前就拒绝。
2. **服务端保存可信任务记录。** 记录请求人、账户、动作和报表编号。队列消息只携带任务 ID；worker 按 ID 取回记录，不把消息正文当作这些字段的权威来源。任务 ID 只是定位值，不是权限凭据。
3. **执行时重查当前权限。** 本例选择“执行时仍须有权限”：worker 用自己的服务身份读数据之前，按记录的主体和账户重查当前成员关系与 `report:export`。权限已撤销时不读数据，直接提交一个明确的失败结果 `authorization_revoked`。

![导出任务受理前授权并保存记录；队列只传任务 ID；worker 执行前重查权限，撤权则拒绝](../../engineering-foundations/services/resources/web-security-and-authentication-worker.svg)

“当前”指 worker 检查时读到的成员状态。若生产环境的读副本或授权缓存会滞后，撤权最晚多久生效要明确写出；已通过检查的执行是否中途停止，也要按产品定义。另一种产品选择是“已受理的任务继续执行”，那就必须持久保存一份可审计的受理授权决定，并写明后续读取、导出这些副作用还受哪些控制。

任务受理之后还有几个端点，每个都单独授权：查询状态、请求取消、下载结果，都要检查调用者对这个任务和结果的当前访问权，路径里的账户号和任务 ID 不是凭据。下载若改用预签名 URL，它就成了持有者凭据：谁拿到链接，谁就能在有效期内下载，服务端不再逐次检查身份，见[服务该跑在哪种运行时上，平台怎样启动、探测和停止它？](#58.%20%E6%9C%8D%E5%8A%A1%E8%AF%A5%E8%B7%91%E5%9C%A8%E5%93%AA%E7%A7%8D%E8%BF%90%E8%A1%8C%E6%97%B6%E4%B8%8A%EF%BC%8C%E5%B9%B3%E5%8F%B0%E6%80%8E%E6%A0%B7%E5%90%AF%E5%8A%A8%E3%80%81%E6%8E%A2%E6%B5%8B%E5%92%8C%E5%81%9C%E6%AD%A2%E5%AE%83%EF%BC%9F)。任务怎样被持久受理、唤醒和执行，从[未知结果章](#40.%20%E5%86%99%E8%AF%B7%E6%B1%82%E8%B6%85%E6%97%B6%E5%90%8E%EF%BC%8C%E6%80%8E%E6%A0%B7%E6%9F%A5%E6%B8%85%E7%BB%93%E6%9E%9C%E5%B9%B6%E5%AE%89%E5%85%A8%E9%87%8D%E8%AF%95%EF%BC%9F)开始讲。

### 实例：用 SQLite 复现五步与撤权

下面用 Python 3.11 标准库 `sqlite3` 把开头的结果变成断言。函数的 `verified_subject` 模拟认证层的输出，账户值仍由调用方提供。先分别调用读取和受理函数，核对两种 `404`、`403` 与 `401`，再删掉 `user-17` 的成员关系，直接调用 worker 函数检查那份已受理的任务还能不能读取报表。

> [!example]- SQLite 授权、隐藏式 404、403 与撤权复现
>
> ~~~python
> import sqlite3
>
> db = sqlite3.connect(":memory:")
> db.executescript("""
> CREATE TABLE memberships (
>     account_id TEXT NOT NULL, subject TEXT NOT NULL, role TEXT NOT NULL,
>     PRIMARY KEY (account_id, subject)
> );
> CREATE TABLE reports (
>     id INTEGER PRIMARY KEY, account_id TEXT NOT NULL,
>     title TEXT NOT NULL, body TEXT NOT NULL
> );
> CREATE TABLE jobs (
>     id INTEGER PRIMARY KEY, account_id TEXT NOT NULL, requester TEXT NOT NULL,
>     action TEXT NOT NULL, report_id INTEGER NOT NULL
> );
> INSERT INTO memberships VALUES ('acct-17', 'user-17', 'analyst');
> INSERT INTO memberships VALUES ('acct-29', 'user-29', 'viewer');
> INSERT INTO reports VALUES (42, 'acct-17', 'Service health', 'Synthetic data A');
> INSERT INTO reports VALUES (73, 'acct-29', 'Usage summary', 'Synthetic data B');
> """)
>
> ROLE_ACTIONS = {
>     "viewer": {"report:read"},
>     "analyst": {"report:read", "report:export"},
> }
>
> def principal_for(account_id, verified_subject):
>     # verified_subject 来自认证中间件，绝不来自请求正文；account_id 来自路径，仍是输入。
>     if verified_subject is None:
>         return None
>     row = db.execute(
>         "SELECT role FROM memberships WHERE account_id=? AND subject=?",
>         (account_id, verified_subject),
>     ).fetchone()
>     return None if row is None else {"account_id": account_id, "subject": verified_subject, "role": row[0]}
>
> def permits(principal, action):
>     return principal is not None and action in ROLE_ACTIONS.get(principal["role"], set())
>
> def load_report(principal, report_id):
>     row = db.execute(
>         "SELECT title, body FROM reports WHERE account_id=? AND id=?",
>         (principal["account_id"], report_id),
>     ).fetchone()
>     return None if row is None else {"title": row[0], "body": row[1]}
>
> def read_api(account_id, verified_subject, report_id):
>     if verified_subject is None:
>         return (401, None)
>     principal = principal_for(account_id, verified_subject)
>     if not permits(principal, "report:read"):
>         return (404, None)          # 隐藏式 404：与不存在的报表相同
>     report = load_report(principal, report_id)
>     return (404, None) if report is None else (200, report)
>
> def submit_export(account_id, verified_subject, report_id):
>     if verified_subject is None:
>         return (401, None)
>     principal = principal_for(account_id, verified_subject)
>     if not permits(principal, "report:read") or load_report(principal, report_id) is None:
>         return (404, None)          # 看不到的报表：隐藏存在性
>     if not permits(principal, "report:export"):
>         return (403, None)          # 已能读到报表，存在性无需隐藏
>     cur = db.execute(
>         "INSERT INTO jobs (account_id, requester, action, report_id) VALUES (?, ?, ?, ?)",
>         (account_id, verified_subject, "report:export", report_id),
>     )
>     db.commit()
>     return (202, cur.lastrowid)     # 队列消息只带这个 job ID
>
> def run_export(job_id):
>     job = db.execute(
>         "SELECT account_id, requester, action, report_id FROM jobs WHERE id=?", (job_id,)
>     ).fetchone()
>     if job is None:
>         return "failed:unknown_job"
>     account_id, requester, action, report_id = job
>     principal = principal_for(account_id, requester)   # 执行时按记录重查当前权限
>     if not permits(principal, action):
>         return "failed:authorization_revoked"
>     report = load_report(principal, report_id)
>     return "failed:target_missing" if report is None else "succeeded"
>
> assert read_api("acct-17", "user-17", 42) == (200, {"title": "Service health", "body": "Synthetic data A"})
> assert read_api("acct-17", "user-17", 43) == (404, None)
> assert read_api("acct-17", "user-29", 42) == read_api("acct-17", "user-17", 43)
> assert read_api("acct-29", "user-29", 42) == (404, None)    # 不会去读 acct-17 的 42
> assert read_api("acct-29", "user-29", 73)[0] == 200
> assert read_api("acct-17", None, 42) == (401, None)
> assert submit_export("acct-17", None, 42) == (401, None)
> assert submit_export("acct-29", "user-29", 73) == (403, None)  # viewer 能读不能导出
> assert submit_export("acct-17", "user-29", 42) == (404, None)  # 别的账户：隐藏
>
> status, done_job = submit_export("acct-17", "user-17", 42)
> assert status == 202 and run_export(done_job) == "succeeded"
> status, pending_job = submit_export("acct-17", "user-17", 42)
> assert status == 202
>
> db.execute("DELETE FROM memberships WHERE account_id='acct-17' AND subject='user-17'")
> db.commit()
> assert read_api("acct-17", "user-17", 42) == (404, None)
> assert run_export(pending_job) == "failed:authorization_revoked"
> print("acct-17/42: user-17 -> 200; 43 and user-29 -> same 404; no session -> 401")
> print("viewer export -> 403; cross-account export -> 404; pending export after revocation -> failed:authorization_revoked")
> ~~~
>
> 运行输出：
>
> ~~~text
> acct-17/42: user-17 -> 200; 43 and user-29 -> same 404; no session -> 401
> viewer export -> 403; cross-account export -> 404; pending export after revocation -> failed:authorization_revoked
> ~~~

### 下一步：把这些结果写成调用方能依赖的契约

调用方现在能遇到几种不同的结果。以刚才的例子来说，`401` 要重新出示凭据，隐藏式 `404` 只说明指定对象对自己不可见。下一章把这些结果写进契约，也说明一个请求同时无权查看报表、又带了错误参数时，客户端会先看到哪个响应。见[怎样让调用方可靠地判断 API 的成功、失败和变化？](#37.%20%E6%80%8E%E6%A0%B7%E8%AE%A9%E8%B0%83%E7%94%A8%E6%96%B9%E5%8F%AF%E9%9D%A0%E5%9C%B0%E5%88%A4%E6%96%AD%20API%20%E7%9A%84%E6%88%90%E5%8A%9F%E3%80%81%E5%A4%B1%E8%B4%A5%E5%92%8C%E5%8F%98%E5%8C%96%EF%BC%9F)。

> [!info]- 来源
> - 默认拒绝、最小权限、每次请求校验、对象级授权、ABAC/ReBAC 相对 RBAC 的优势、ID 被猜中也不能访问（“逐次授权的五步”“角色能给什么”）：[OWASP Authorization Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html)，Deny by Default、Validate the Permissions on Every Request、Prefer Attribute and Relationship Based Access Control over RBAC、Ensure Lookup IDs Are Not Accessible Even When Guessed or Cannot Be Tampered With；核对于 2026-11-12。
> - 多租户隔离与租户上下文：[AWS Well-Architected SaaS Lens, Preventing cross-tenant access](https://docs.aws.amazon.com/wellarchitected/latest/saas-lens/preventing-cross-tenant-access.html)，核对于 2026-11-12；这是云厂商的架构指导，不是通用标准。
> - `401` 必须带 `WWW-Authenticate`、`403` 语义、可用 `404` 隐藏禁止访问的资源、`404` 可启发式缓存（“隐藏式 404 还是 403”）：[IETF RFC 9110](https://www.rfc-editor.org/rfc/rfc9110.html)，2022-06，§11.6.1、§15.5.2、§15.5.4–§15.5.5；`private` 与 `no-store`：[IETF RFC 9111](https://www.rfc-editor.org/rfc/rfc9111.html)，§5.2.2.5、§5.2.2.7；核对于 2026-11-12。
> - SQL 参数绑定与动态标识符允许列表（“按账户过滤读取”）：[OWASP SQL Injection Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html)，Primary Defenses；Python 3.11 `sqlite3` 的 `?` 占位符：[Python 3.11 sqlite3 documentation](https://docs.python.org/3.11/library/sqlite3.html#how-to-use-placeholders-to-bind-values-in-sql-queries)；SQLite 复合主键：[SQLite CREATE TABLE](https://www.sqlite.org/lang_createtable.html#the_primary_key)，§3.5；均核对于 2026-11-12。
> - 后台任务“执行时仍须有权限”、导出需单独授权、各端点分别授权，是本例选定的策略；队列协议不替应用决定以受理时还是执行时的权限为准。复现代码在本机 Python 3.11.13 运行通过。
## 37. 怎样让调用方可靠地判断 API 的成功、失败和变化？

读取报表 42 时，调用方可以从状态码看出请求通过或被拒。要写出可靠的客户端，还得知道成功时有哪些字段、失败时该重新登录还是改参数，以及这些约定改版后是否仍成立。本章用读取报表和创建命名视图两次操作，把这些判断变成能核对的契约。

### 契约约定什么

HTTP 提供通用的方法和状态语义（见[第一章](#33.%20%E4%B8%80%E6%AC%A1%20HTTP%20%E8%AF%B7%E6%B1%82%E6%80%8E%E6%A0%B7%E4%BB%8E%E6%B5%8F%E8%A7%88%E5%99%A8%E5%88%B0%E8%BE%BE%E6%9C%8D%E5%8A%A1%EF%BC%8C%E5%8F%88%E5%B8%A6%E5%9B%9E%E4%BB%80%E4%B9%88%EF%BC%9F)）；API 契约在其上约定领域输入、表示结构、错误类别、分页规则和兼容政策。契约有几层载体：说明文档、代码里的类型、OpenAPI 描述和运行中的实现。它们彼此独立，写出 schema（结构模式）不证明部署的行为符合它，后文专门讲怎样核对。

沿用[主线四的报表读取案例](#%E6%A1%88%E4%BE%8B%EF%BC%9A%E8%B4%A6%E6%88%B7%E6%8A%A5%E8%A1%A8%E6%9C%8D%E5%8A%A1%E9%87%8C%E7%9A%84%E4%B8%80%E6%AC%A1%E8%AF%BB%E5%8F%96)。API 为报表定义了两种明确的 JSON 形状：

- **详情表示**：`GET /v1/accounts/acct-17/reports/42` 返回，带强 ETag `"report-42-v7"`，必有 `id`、`title`、`status`、`delivery`；可选的 `note` 没有值时省略，不输出 JSON `null`。

  ~~~json
  {"id":42,"title":"Service health","status":"ready","delivery":{"channel":"email","recipients":["reader@example.test"]},"note":"Draft"}
  ~~~

- **摘要表示**：集合列表里的每一项，只有 `id`、`title`、`status`。列表怎样分页、怎样给出结束信号，见[键集分页章](#29.%20%E6%80%8E%E6%A0%B7%E6%97%A0%E9%87%8D%E5%A4%8D%E3%80%81%E6%97%A0%E9%81%97%E6%BC%8F%E5%9C%B0%E5%88%86%E9%A1%B5%E8%AF%BB%E5%8F%96%E4%B8%80%E4%B8%AA%E8%BF%98%E5%9C%A8%E5%8F%98%E5%8C%96%E7%9A%84%E9%9B%86%E5%90%88%EF%BC%9F)。

要观察只读接口上看不到的写入冲突，再给报表加一个命名视图。`POST /v1/accounts/acct-17/views` 接收 `{"name":"Weekly","reportId":42}`，把名字 `Weekly` 和目标报表 42 保存成可单独访问的资源。名称原样最多 60 个字符，去掉首尾空白后须有内容，同一账户按不区分大小写的规则保持唯一。成功时回 `201 Created`，`Location` 给出新视图的地址。受理一个还没做完的作业会回另一种状态。见[201 和 202 承诺的是不同的事](#201%20%E5%92%8C%20202%20%E6%89%BF%E8%AF%BA%E7%9A%84%E6%98%AF%E4%B8%8D%E5%90%8C%E7%9A%84%E4%BA%8B)。

### 错误正文：Problem Details

只用 HTTP 状态码，客户端知道这一类请求失败了。例如 `409` 能表示视图名重复，也能表示别种状态冲突，无法据此决定该提示改名还是重读资源。返回自由文本能告诉人原因，程序解析文案却会受改写或翻译影响。本 API 保留状态码，再用 RFC 9457 的 Problem Details 统一错误结构，媒体类型为 `application/problem+json`。服务要维护稳定类型和扩展字段。已有稳定错误码、且调用双方受同一套契约约束时，可以继续用原结构。

~~~http
HTTP/1.1 409 Conflict
Content-Type: application/problem+json

{"type":"https://api.reports.example.test/problems/duplicate-name","title":"View name already exists","status":409,"detail":"Choose another name."}
~~~

- **程序依赖 `type`。** 调用方按稳定的 `type` URI 或约定的扩展错误码分支，不解析给人看的 `title` 和 `detail`。改 `type` 等于改契约。
- **服务生成的 `status` 与它发出的 HTTP 状态一致。** 上例两处都是 `409`。客户端收到响应后，仍用 HTTP 状态行判定通用结果，再用 `type` 判定具体原因。
- **扩展字段放机器需要的细节。** 例如校验失败时用 `errors` 列出字段路径和稳定错误代码。
- **不泄漏内部信息。** 不回显秘密、异常栈或 SQL 文本。

### 多个错误同时成立时先报哪个

设 `user-29` 向 `acct-17` 提交 `POST /views`，用 `text/plain` 发送不完整的正文 `{`。下图展示请求会在哪一关停下，以及保持正文不变、先换成 `user-17` 再改用 `application/json` 时，各会暴露哪个错误。

~~~mermaid
---
config:
  theme: neutral
  themeVariables:
    fontSize: 16px
  flowchart:
    nodeSpacing: 42
    rankSpacing: 20
    padding: 8
    wrappingWidth: 250
---
flowchart TD
    accTitle: POST /views 的检查顺序
    accDescr: 依次检查认证、账户、媒体类型、JSON 和字段。正文通过校验后才按 reportId 检查目标报表，保存视图时按账户裁决名称是否重复。
    Auth["验证凭据"]
    Auth -->|有效| Account["查路径中账户的成员关系"]
    Auth --> E401["401 · 无有效凭据"]
    Account -->|通过| Media["检查 Content-Type"]
    Account --> E404a["404 · 账户不可见"]
    Media -->|application/json| Parse["解析 JSON 并校验字段"]
    Media --> E415["415 · 媒体类型不受支持"]
    Parse -->|字段合规| Report["按该账户和 reportId 查报表"]
    Parse --> E400["400 · JSON 语法无效<br/>422 · 字段不合规"]
    Report -->|可见| Name["保存视图，按账户裁决重名"]
    Report --> E404b["404 · 报表不可见"]
    Name -->|保存成功| Created["201 + Location"]
    Name --> E409["409 · 名称重复"]
    E401 ~~~ E404a ~~~ E415 ~~~ E400 ~~~ E404b ~~~ E409
    classDef rejected fill:MistyRose,stroke:IndianRed
    classDef created fill:HoneyDew,stroke:SeaGreen
    class E401,E404a,E415,E400,E404b,E409 rejected
    class Created created
~~~

原请求在账户检查处得到隐藏式 `404`。换成 `user-17` 后，媒体类型检查返回 `415`。改用 `application/json` 后才会解析同一份正文，回 `400`。

如果对象 ID 已在路径上且合法，就能和账户一起核对可见性及动作权限。无权查看报表 42 时，过时的 `If-Match` 也不能改变隐藏式 `404`。对已可见对象缺少动作权限，见[授权章](#%E9%9A%90%E8%97%8F%E5%BC%8F%20404%20%E8%BF%98%E6%98%AF%20403)的 `403` 政策。字段级校验与版本条件若都依赖正文，先后顺序由端点约定。

会受理异步作业的端点还有准入拒绝（`429` 速率令牌不足、`503` 等待槽已满，见[容量章](#%E5%87%86%E5%85%A5%E3%80%81%E8%83%8C%E5%8E%8B%E4%B8%8E%E6%8B%92%E7%BB%9D%E6%80%8E%E6%A0%B7%E5%AF%B9%E5%BA%94%E5%88%B0%E5%93%8D%E5%BA%94%EF%BC%9F)）。请求先通过这个端点的认证、授权和输入检查，再做幂等裁决。只有新意图才竞争额度，所以同键同指纹的重放即使赶上额度耗尽，也照常返回原 job 的当前状态。令牌和等待槽同时不足时先报 `429`。

RFC 9110 对条件请求规定了一条判断方法。先设想去掉 `If-Match` 等条件，如果服务能在处理正文前就确定会返回 `2xx`、`412` 以外的状态，例如 `404` 或 `415`，就按这个原本的结果回应。真正写入时，仍要由同一次原子操作裁决版本和并发更新。

### 常见失败映射到哪个状态码

下表是本 API 的映射政策。它不是所有服务都必须采用的唯一一张表，但一旦公开，就是调用方可以依赖的契约：

| 条件 | 结果 | 约定与链接 |
| --- | --- | --- |
| 报表存在，身份与资源权限都通过 | `200` + 详情表示 | — |
| 缺少有效凭据，即使 ID 不是整数 | `401` | 带 `WWW-Authenticate`，例如 `Bearer realm="reports"` |
| 对象不存在，或主体无权看到；即使带陈旧 `If-Match` | `404` | 两种情况 `type` 与详情相同；与 `403` 的取舍见[授权章](#%E9%9A%90%E8%97%8F%E5%BC%8F%20404%20%E8%BF%98%E6%98%AF%20403) |
| 对象可见，但缺少某个动作的权限 | `403` | 同上 |
| JSON 语法无效，例如正文 `{` | `400` | 说明内容无法解析 |
| `Content-Type` 不受端点支持 | `415` | 补丁类端点用 `Accept-Patch` 公布接受的格式；创建视图只收 `application/json` |
| 能解析，但字段值、路径 ID 或范围不合契约 | `422` | 指出字段路径和错误代码；本 API 把非整数路径 ID 也归为 `422` |
| 与当前状态冲突，例如视图重名 | `409` | 告诉调用方怎样刷新或解决冲突 |
| `If-Match` 不匹配或是弱标签 | `412` | 见[条件写章](#412%20%E5%92%8C%20428%20%E5%90%84%E8%AF%B4%E6%98%8E%E4%BB%80%E4%B9%88) |
| `If-Match` 语法错误，或端点不接受的 `*` 与标签列表 | `400` | 同上 |
| 缺少端点要求的 `If-Match` | `428` | 同上；`428` 响应不得被缓存 |
| 超过调用额度 | `429` | 可附 `Retry-After`；不得被缓存；准入与额度见[容量章](#47.%20%E4%B8%80%E6%9D%A1%E5%BC%82%E6%AD%A5%E7%AE%A1%E7%BA%BF%E8%83%BD%E6%8E%A5%E5%A4%9A%E5%B0%91%E5%B7%A5%E4%BD%9C%EF%BC%8C%E8%B6%85%E5%87%BA%E6%97%B6%E5%9C%A8%E5%93%AA%E9%87%8C%E6%8B%92%E7%BB%9D%EF%BC%9F) |
| 暂时不能处理 | `503` | 同上 |
| 未预期的服务端错误 | `500` | 只给稳定的机器类别；写入结果未知时按幂等契约查询，见[未知结果章](#40.%20%E5%86%99%E8%AF%B7%E6%B1%82%E8%B6%85%E6%97%B6%E5%90%8E%EF%BC%8C%E6%80%8E%E6%A0%B7%E6%9F%A5%E6%B8%85%E7%BB%93%E6%9E%9C%E5%B9%B6%E5%AE%89%E5%85%A8%E9%87%8D%E8%AF%95%EF%BC%9F) |

`422 Unprocessable Content` 的含义是“内容语法能理解，但其中的指令无法处理”。本 API 据此把畸形 JSON 归为 `400`，把能解析但字段不合规的正文归为 `422`；把非整数路径 ID 也映射为 `422`，是本 API 额外的约定。

### OpenAPI 描述与运行时是否一致

人读的端点文档可以先写几个代表性报文。客户端生成和契约核验却要知道完整形状，例如 `note` 可以省略还是必须出现，创建响应是否带 `Location`。OpenAPI 把这些约定连同路径、参数、媒体类型和错误响应写成机器可读的描述。框架可从模型生成一部分结构，维护者仍要补异常处理器产生的响应，并核对描述与部署行为。单个内部脚本只需读少量稳定端点时，样例可能已足够。

核对时从同一请求出发，比对描述与实际 HTTP 响应。比如请求创建 `Weekly`，除了 `201`，还要能从响应里读到文档承诺的 `Location`。描述也要区分可省略的 `note` 与必返回但允许为 `null` 的分页结束游标。字段形状和约束看 schema，实际是否按媒体类型、认证与授权拒绝请求，则要给部署的处理器发请求核对。

例如契约要求视图名至少有一个非空白字符。生成的 schema 用 `pattern: '\S'`，客户端可以用 ECMAScript 正则执行这条规则。下面的 FastAPI 示例在运行时先用 Python 的 `str.strip()` 判空，再做模型校验。这两条路径对部分字符的判定相反。

| 输入字符 | ECMAScript 正则 `\S` | Python `str.strip()` 后 | 结果 |
| --- | --- | --- | --- |
| `U+0085`（NEL） | 匹配，schema 通过 | 被去掉，变成空串，运行时拒绝 | 不一致 |
| `U+FEFF`（BOM） | 不匹配，schema 拒绝 | 不被去掉，运行时通过 | 相反方向不一致 |

只测普通空格和长度边界时会漏掉这两种输入。若客户端要在请求发出前执行同一个规则，双方就要明确使用哪套空白字符定义，并用这些反例核对。

### 实例：用 FastAPI 复现契约

下面的复现用与正文相同的数据：账户 `acct-17` 的报表 42（`Service health`，ETag `"report-42-v7"`），`acct-29` 的 `user-29`，以及不存在的报表 43。它演示三件事：

- **检查顺序。** 最外层的 `APIRoute.get_route_handler()` 会在解析参数和正文前检查凭据、路径上的账户和媒体类型。视图正文通过校验后，`create_view` 才能拿到 `reportId`、查报表并判定是否重名。
- **错误映射。** `RequestValidationError` 中类型为 `json_invalid` 的映射为 `400`，其余映射为 `422` 并列出字段路径；视图名的前置校验器先检查原始长度，再去首尾空白。
- **文档核对。** 用 `TestClient` 断言状态码与正文，再断言 `app.openapi()` 为每个操作声明了对应的错误响应、`Location` 头和请求媒体类型。

示例用固定 token 表模拟认证结果，用账户成员表和账户内的报表字典模拟可见性。运行时断言和 OpenAPI 断言放在同一个 `check()` 中，方便拿同一操作的两份结果对照。

> [!example]- FastAPI 契约复现（FastAPI 0.128.0、Pydantic 2.11.7、Starlette 0.47.2、httpx 0.28.1，生成 OpenAPI 3.1.0）
>
> ~~~python
> from typing import Any, Literal
>
> from fastapi import APIRouter, FastAPI, Request, Response
> from fastapi.exceptions import RequestValidationError
> from fastapi.responses import JSONResponse
> from fastapi.routing import APIRoute
> from fastapi.testclient import TestClient
> from pydantic import BaseModel, Field, field_validator
>
> PROBLEM_BASE = "https://api.reports.example.test/problems/"
> TOKENS = {"token-user-17": "user-17", "token-user-29": "user-29"}   # 代替真实令牌验证
> MEMBERS = {("acct-17", "user-17"), ("acct-29", "user-29")}
>
>
> class Delivery(BaseModel):
>     channel: Literal["email", "download"]
>     recipients: list[str] | None = None
>
>
> class ReportDetail(BaseModel):
>     id: int
>     title: str
>     status: str
>     delivery: Delivery
>     note: str | None = None          # 无值时省略，不输出 null
>
>
> class CreateView(BaseModel):
>     name: str = Field(min_length=1, max_length=60, pattern=r"\S")
>     reportId: int
>
>     @field_validator("name", mode="before")
>     @classmethod
>     def normalize_name(cls, value: Any) -> Any:
>         if isinstance(value, str):
>             if len(value) > 60:      # 先查原始长度，再去首尾空白
>                 raise ValueError("name must be at most 60 characters before trimming")
>             if not value.strip():
>                 raise ValueError("name must contain a non-whitespace character")
>             return value.strip()
>         return value
>
>
> class View(BaseModel):
>     id: int
>     name: str
>     reportId: int
>
>
> class Problem(BaseModel):
>     type: str
>     title: str
>     status: int
>     detail: str
>     errors: list[dict[str, str]] | None = None
>
>
> class ApiProblem(Exception):
>     def __init__(self, status, kind, title, detail, headers=None):
>         self.status, self.kind, self.title, self.detail = status, kind, title, detail
>         self.headers = headers
>
>
> def problem(status, kind, title, detail, headers=None, **extensions):
>     response_headers = dict(headers or {})
>     if status in (401, 403, 404):
>         response_headers["Cache-Control"] = "private, no-store"
>     return JSONResponse(
>         status_code=status, media_type="application/problem+json", headers=response_headers,
>         content={"type": PROBLEM_BASE + kind, "title": title, "status": status,
>                  "detail": detail, **extensions},
>     )
>
>
> NOT_VISIBLE = ("not-found", "Report not found", "No report is visible under this identifier.")
>
>
> class ContractRoute(APIRoute):
>     """在 FastAPI 解析参数和正文之前，按契约顺序做认证、可见性与媒体类型检查。"""
>
>     def get_route_handler(self):
>         handler = super().get_route_handler()
>
>         async def ordered_checks(request: Request):
>             auth = request.headers.get("authorization", "")
>             subject = TOKENS.get(auth.removeprefix("Bearer ")) if auth.startswith("Bearer ") else None
>             if subject is None:
>                 raise ApiProblem(401, "unauthenticated", "Authentication required",
>                                  "Send a valid bearer token.",
>                                  headers={"WWW-Authenticate": 'Bearer realm="reports"'})
>             if (request.path_params.get("account_id"), subject) not in MEMBERS:
>                 raise ApiProblem(404, *NOT_VISIBLE)
>             if request.method == "POST":
>                 media = request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
>                 if media != "application/json":
>                     raise ApiProblem(415, "unsupported-media-type", "Unsupported media type",
>                                      "Send this resource using application/json.")
>             return await handler(request)
>
>         return ordered_checks
>
>
> def doc(description):
>     return {"description": description,
>             "content": {"application/problem+json": {"schema": Problem.model_json_schema()}}}
>
>
> reports = {("acct-17", 42): ReportDetail(
>     id=42, title="Service health", status="ready",
>     delivery=Delivery(channel="email", recipients=["reader@example.test"]), note="Draft")}
> views: dict[tuple[str, int], View] = {}
> next_view_id = 1
>
> app = FastAPI()
> router = APIRouter(prefix="/v1/accounts/{account_id}", route_class=ContractRoute)
>
>
> @app.exception_handler(ApiProblem)
> async def on_api_problem(request: Request, exc: ApiProblem):
>     return problem(exc.status, exc.kind, exc.title, exc.detail, headers=exc.headers)
>
>
> @app.exception_handler(RequestValidationError)
> async def on_validation(request: Request, exc: RequestValidationError):
>     errors = exc.errors()
>     if any(e.get("type") == "json_invalid" for e in errors):
>         return problem(400, "malformed-json", "Malformed JSON", "Send a syntactically valid JSON body.")
>     fields = [{"field": ".".join(str(p) for p in e["loc"]), "code": "invalid_value"} for e in errors]
>     return problem(422, "validation", "Request validation failed",
>                    "Correct the fields listed in errors and resubmit.", errors=fields)
>
>
> @router.get("/reports/{report_id}", response_model=ReportDetail, response_model_exclude_none=True,
>             responses={401: doc("Missing or invalid credentials"), 404: doc("Report not visible"),
>                        422: doc("Report ID is not an integer")})
> async def get_report(account_id: str, report_id: int, response: Response):
>     report = reports.get((account_id, report_id))
>     if report is None:
>         raise ApiProblem(404, *NOT_VISIBLE)
>     response.headers["ETag"] = f'"report-{report_id}-v7"'
>     return report
>
>
> @router.post("/views", status_code=201, response_model=View,
>              responses={201: {"description": "View created",
>                               "headers": {"Location": {"schema": {"type": "string"}}}},
>                         400: doc("Malformed JSON body"), 401: doc("Missing or invalid credentials"),
>                         404: doc("Account or report not visible"), 409: doc("View name already exists"),
>                         415: doc("Content-Type must be application/json"),
>                         422: doc("Invalid view fields")})
> async def create_view(account_id: str, payload: CreateView, response: Response):
>     global next_view_id
>     if (account_id, payload.reportId) not in reports:
>         raise ApiProblem(404, *NOT_VISIBLE)
>     if any(a == account_id and v.name.casefold() == payload.name.casefold() for (a, _), v in views.items()):
>         raise ApiProblem(409, "duplicate-name", "View name already exists", "Choose another name.")
>     view = View(id=next_view_id, name=payload.name, reportId=payload.reportId)
>     views[(account_id, view.id)] = view
>     response.headers["Location"] = f"/v1/accounts/{account_id}/views/{view.id}"
>     next_view_id += 1
>     return view
>
>
> app.include_router(router)
>
>
> def check():
>     c = TestClient(app)
>     u17 = {"Authorization": "Bearer token-user-17"}
>     u29 = {"Authorization": "Bearer token-user-29"}
>     base = "/v1/accounts/acct-17"
>
>     ok = c.get(f"{base}/reports/42", headers=u17)
>     assert ok.status_code == 200 and ok.headers["etag"] == '"report-42-v7"'
>     assert ok.json()["title"] == "Service health" and ok.json()["note"] == "Draft"
>
>     missing = c.get(f"{base}/reports/43", headers=u17)
>     hidden = c.get(f"{base}/reports/42", headers=u29)
>     assert missing.status_code == hidden.status_code == 404
>     assert missing.json() == hidden.json()                     # 不存在与跨账户不可区分
>     assert missing.headers["content-type"].startswith("application/problem+json")
>     assert missing.headers["cache-control"] == hidden.headers["cache-control"] == "private, no-store"
>
>     anon = c.get(f"{base}/reports/not-an-integer")
>     assert anon.status_code == 401 and anon.headers["www-authenticate"] == 'Bearer realm="reports"'
>     assert c.get(f"{base}/reports/not-an-integer", headers=u29).status_code == 404
>     assert c.get(f"{base}/reports/not-an-integer", headers=u17).status_code == 422
>
>     post = lambda body, media="application/json", h=u17: c.post(
>         f"{base}/views", content=body, headers={**h, "Content-Type": media})
>     assert post("{", "text/plain").status_code == 415          # 415 先于 400
>     assert post("{", "text/plain", u29).status_code == 404      # 可见性先于 415
>     assert post("{").status_code == 400
>     assert post('{"name":"   ","reportId":42}').status_code == 422
>     assert post('{"name":"' + " " * 61 + 'x","reportId":42}').status_code == 422
>     created = post('{"name":" Weekly ","reportId":42}', "Application/JSON; charset=UTF-8")
>     assert created.status_code == 201 and created.json() == {"id": 1, "name": "Weekly", "reportId": 42}
>     assert created.headers["location"] == "/v1/accounts/acct-17/views/1"
>     duplicate = post('{"name":"weekly","reportId":42}')
>     assert duplicate.status_code == 409 and duplicate.json()["type"] == PROBLEM_BASE + "duplicate-name"
>     assert post('{"name":"Other","reportId":43}').status_code == 404
>
>     spec = app.openapi()
>     get_op = spec["paths"]["/v1/accounts/{account_id}/reports/{report_id}"]["get"]
>     post_op = spec["paths"]["/v1/accounts/{account_id}/views"]["post"]
>     assert {"401", "404", "422"} <= set(get_op["responses"]) and "409" not in get_op["responses"]
>     assert {"400", "401", "404", "409", "415", "422"} <= set(post_op["responses"])
>     assert "Location" in post_op["responses"]["201"]["headers"]
>     assert set(post_op["requestBody"]["content"]) == {"application/json"}
>     name = spec["components"]["schemas"]["CreateView"]["properties"]["name"]
>     assert (name["minLength"], name["maxLength"], name["pattern"]) == (1, 60, r"\S")
>     print("GET 42 -> 200 + ETag; 43 and cross-account -> identical 404; no token -> 401 before 422")
>     print("POST views: 404 > 415 > 400 > 422; 201 + Location; duplicate -> 409")
>     print("OpenAPI", spec["openapi"], "declares per-operation errors, Location and media type")
>
>
> check()
> ~~~
>
> 运行输出：
>
> ~~~text
> GET 42 -> 200 + ETag; 43 and cross-account -> identical 404; no token -> 401 before 422
> POST views: 404 > 415 > 400 > 422; 201 + Location; duplicate -> 409
> OpenAPI 3.1.0 declares per-operation errors, Location and media type
> ~~~

### 返回的链接能替客户端做什么

客户端可以按文档把报表 ID 拼进固定的 URL。调用端和 API 一起发布时，这种做法直接。如果详情路径独立更改，旧客户端就得更新。Hypermedia as the Engine of Application State (超媒体作为应用状态引擎，HATEOAS) 让客户端从表示里发现可用的后续操作。下面给详情表示加一个 `links` 扩展示例。双方约定 `self` 表示详情地址、`export` 表示导出入口，服务端就可以在保持关系语义的前提下换地址。

~~~json
{
  "id": 42,
  "links": [
    { "rel": "self", "href": "/v1/accounts/acct-17/reports/42" },
    { "rel": "export", "href": "/v1/accounts/acct-17/reports" }
  ]
}
~~~

这个 `links` 数组是本 API 自定的结构，不是通用的 HTTP 链接编码。链接能否被程序使用，取决于几个前提：

- **关系名要有定义。** 只有媒体类型或 API 契约规定了 `self`、`export` 的含义，客户端才能据此操作；给任意 JSON 加一个 `href` 字段，不会自动带来这些语义。
- **只有安全导航适合直接跟随。** `self` 可以渲染成普通链接。`export` 只给了 `href`，没说用什么方法、带什么正文；有副作用的操作要按契约声明的 affordance（操作描述）发送，不能伪装成 `<a>`。
- **异源链接不盲目跟随。** 只有契约允许时才跟随异源地址，也不能把当前站点的认证信息附到异源请求上。
- **链接不配置前端路由。** 单页应用可以用路由接管内部导航，但路由按自己的加载和历史规则工作，服务端返回链接不会自动配置它。

~~~tsx
type ApiLink = { rel: string; href: string };
type Report = { id: number; links: ApiLink[] };

function ReportDetailsLink({ report }: { report: Report }) {
  const self = report.links.find(link => link.rel === "self");
  return self ? <a href={self.href}>查看报表详情</a> : null;
}
~~~

### 兼容演进需要显式政策

把上节的 `links` 发布为可选字段时，忽略未知字段的旧客户端仍能使用原来的详情字段，严格解码器却可能直接拒绝新表示。兼容政策要写明调用方可以依赖哪些变化规则。

- **通常兼容**：新增可选的响应字段，对忽略未知字段的客户端无害；但严格解码器或生成的客户端代码可能拒绝它。
- **可能破坏调用方**：删除字段，改变字段类型或含义，把可选请求字段改为必填，改变 Problem `type`，调整分页结束信号。

做法是公开兼容政策，检查重要调用方，为不兼容的变更安排版本切换或迁移窗口。没有唯一强制的版本化方案。数据库结构变更与新旧版本并存时的 expand/contract 做法，见[新版本怎样逐步放量，出问题时能撤回什么？](#60.%20%E6%96%B0%E7%89%88%E6%9C%AC%E6%80%8E%E6%A0%B7%E9%80%90%E6%AD%A5%E6%94%BE%E9%87%8F%EF%BC%8C%E5%87%BA%E9%97%AE%E9%A2%98%E6%97%B6%E8%83%BD%E6%92%A4%E5%9B%9E%E4%BB%80%E4%B9%88%EF%BC%9F)。

### 下一步：两个人同时改报表 42 会怎样？

读取详情时，调用方还会拿到 v7 的 ETag。接下来两位编辑者都从这份详情开始修改。下一章说明服务怎样在写入时使用这个标签，以及客户端收到 `412` 或 `428` 时能做什么。见[两个客户端同时修改同一资源时，API 怎样防止互相覆盖？](#38.%20%E4%B8%A4%E4%B8%AA%E5%AE%A2%E6%88%B7%E7%AB%AF%E5%90%8C%E6%97%B6%E4%BF%AE%E6%94%B9%E5%90%8C%E4%B8%80%E8%B5%84%E6%BA%90%E6%97%B6%EF%BC%8CAPI%20%E6%80%8E%E6%A0%B7%E9%98%B2%E6%AD%A2%E4%BA%92%E7%9B%B8%E8%A6%86%E7%9B%96%EF%BC%9F)。

> [!info]- 来源
> - Problem Details 的 `type`、`title`、`status`、`detail` 与扩展字段（“错误正文”）：[IETF RFC 9457, Problem Details for HTTP APIs](https://www.rfc-editor.org/rfc/rfc9457.html)，2023-07，§3–§4。正文 `status` 与生成方发出的 HTTP 状态一致，见 §3.1.2。
> - `400`、`401` 质询、`403`、`404`、`409`、`415`、`422` 的语义，条件请求的评估优先级（“多个错误同时成立时先报哪个”“常见失败映射到哪个状态码”）：[IETF RFC 9110, HTTP Semantics](https://www.rfc-editor.org/rfc/rfc9110.html)，2022-06，§11.6.1、§13.2.1–§13.2.2、§15.5；`428` 与 `429` 及二者不得缓存：[IETF RFC 6585](https://www.rfc-editor.org/rfc/rfc6585.html)，2012-04，§3–§4；核对于 2026-11-12。
> - 操作、参数、媒体类型、响应与 schema 的接口描述（“OpenAPI 描述与运行时是否一致”）：[OpenAPI Specification v3.2.1](https://spec.openapis.org/oas/v3.2.1.html)，2026-09-10，§4–§5；核对于 2026-11-12。复现环境生成的是 OpenAPI 3.1.0，以 `app.openapi()['openapi']` 为准。
> - ECMAScript 与 Python 空白集合的差异：本机 Node v26.13.1 与 Python 3.11.13 实测 `U+0085`、`U+FEFF` 两个字符，核对于 2026-11-26。
> - FastAPI 请求模型、响应模型、自定义错误处理与 `APIRoute.get_route_handler()`（“实例”）：[Request Body](https://fastapi.tiangolo.com/tutorial/body/)、[Response Model](https://fastapi.tiangolo.com/tutorial/response-model/)、[Handling Errors](https://fastapi.tiangolo.com/tutorial/handling-errors/)、[Custom Request and APIRoute](https://fastapi.tiangolo.com/how-to/custom-request-and-route/)；Pydantic 2.11 的前置校验器与 JSON Schema：[Validators](https://docs.pydantic.dev/2.11/concepts/validators/)、[JSON Schema](https://docs.pydantic.dev/2.11/concepts/json_schema/)；官方文档核对于 2026-11-12。复现代码在 FastAPI 0.128.0、Pydantic 2.11.7、Starlette 0.47.2、httpx 0.28.1 上运行通过。
> - 超媒体约束（“返回的链接能替客户端做什么”）：[Roy T. Fielding, Architectural Styles and the Design of Network-based Software Architectures](https://ics.uci.edu/~fielding/pubs/dissertation/rest_arch_style.htm)，2000，§5.1.5。
## 38. 两个客户端同时修改同一资源时，API 怎样防止互相覆盖？

缓存章用 ETag 判断已存正文还能不能复用。这次两位编辑者都打开 v7。甲把备注删了，乙还在修改自己手上的旧备注。若服务无条件接受乙的提交，甲刚删掉的字段又会出现，这叫 lost update (丢失更新)。本章沿着两次提交，看服务怎样用 `If-Match` 核对编辑基线，以及拒绝旧版本后怎样让乙继续编辑。数据库怎样把检查和写入绑成一次操作，见[两个请求争夺最后一件库存时，怎样保证只预留一次？](#22.%20%E4%B8%A4%E4%B8%AA%E8%AF%B7%E6%B1%82%E4%BA%89%E5%A4%BA%E6%9C%80%E5%90%8E%E4%B8%80%E4%BB%B6%E5%BA%93%E5%AD%98%E6%97%B6%EF%BC%8C%E6%80%8E%E6%A0%B7%E4%BF%9D%E8%AF%81%E5%8F%AA%E9%A2%84%E7%95%99%E4%B8%80%E6%AC%A1%EF%BC%9F)。

### 案例：两位编辑者都读到 v7

`acct-17` 里有两位有权读取和编辑的成员甲和乙。两人都打开报表 42（`Service health`），用与缓存章相同的语言偏好读到这份详情表示，并保存返回的强 ETag。

~~~http
HTTP/1.1 200 OK
Content-Type: application/json
ETag: "report-42-v7"

{"id":42,"title":"Service health","status":"ready","delivery":{"channel":"email","recipients":["reader@example.test"]},"note":"Draft"}
~~~

甲想切换到下载并去掉备注，乙想把备注从 `Draft` 改成 `Send after review`。两人都在 `If-Match` 中带上读到的标签，要求当前表示仍匹配时才应用补丁。下图展示两份补丁先后到达时，服务端在哪一步挡下过时的写入。

~~~mermaid
---
config:
  theme: neutral
  sequence:
    width: 100
    actorMargin: 42
    actorFontSize: 16
    messageFontSize: 16
    noteFontSize: 16
    mirrorActors: false
---
sequenceDiagram
    accTitle: 两份基于 v7 的报表补丁
    accDescr: 两人都读到 v7。甲先提交，报表现在是 v8。乙仍带 v7，条件更新零行，授权重查通过后收到 412。
    participant A as 编辑者甲
    participant S as API
    participant D as 数据库
    participant B as 编辑者乙
    Note over A,B: 两人读到报表 42 的 v7，各自保留强 ETag
    A->>S: PATCH，If-Match 带 v7 的 ETag
    S->>D: 按账户、报表与 v7 条件更新
    D-->>S: 更新 1 行，确认提交 v8
    S-->>A: 200 和 v8 的 ETag
    B->>S: PATCH，If-Match 仍带 v7
    S->>D: 按同一版本条件更新
    D-->>S: 更新 0 行
    Note over S,D: 重查后仍可见、可编辑<br/>当前版本已是 v8
    S-->>B: 412
    Note over B: 保留草稿<br/>重读 v8
~~~

### 强 ETag 怎样标记一个版本

只用报表 ID，服务只能找到编辑对象。它还需要区分乙读过的字节与目前的表示，所以校验客户端带来的 strong ETag (强实体标签)。

- **强 ETag 随所标记的表示一起变化。** 本例用 `"report-42-v7"` 标记两位编辑者读到的这份 JSON。版本号随可见字段变化推进，还要保证同一个强标签对应的表示字节保持一致。
- **不同字节的表示要有不同的强标签。** 若内容协商或内容编码产生了字节不同的表示，例如压缩与未压缩、中文与英文，每一种都要有可区分的强标签，不能共用；每个标签都要能映射回写入检查所用的资源版本。
- **`If-Match` 用强比较。** 只有两个标签都是强标签且逐字符相同才算匹配。单个弱标签（如 `W/"report-42-v7"`）语法合法，但永远通不过强比较，结果与陈旧的强标签一样是 `412`。
- **标签只证明“匹配”，不证明“读过”。** 服务端能验证提交的标签是否与当前表示强匹配，却不能证明调用方确实读过那份表示。

ETag 是不透明的：只比较相等，不能按字符串推断新旧；这里的 v7、v8 后缀只为方便追踪案例。

### 带着标签提交补丁

甲只改交付方式和备注。用 `PUT` 整体替换时，客户端要交出完整的新表示。这里用 JSON Merge Patch，只提交要改动的成员。服务在基线仍匹配时合并、规范化并校验，之后把改动一起提交。甲带上刚读到的强 ETag。

~~~http
PATCH /v1/accounts/acct-17/reports/42 HTTP/1.1
Content-Type: application/merge-patch+json
Accept-Language: zh-CN, en;q=0.8
If-Match: "report-42-v7"

{"delivery":{"channel":"download"},"note":null}
~~~

#### 补丁正文怎样解释

对本例的对象补丁，JSON Merge Patch 按成员名处理。成员本身是对象时，再按它内部的成员名处理。

- 补丁里没出现的成员保持不变；
- 值为 `null` 的成员被删除；
- 数组整体替换，没有元素级的增删。

合并刚完成时，`note` 已删除，`delivery` 是 `{"channel":"download","recipients":["reader@example.test"]}`。补丁没提到 `recipients`，所以合并保留了旧值。下一步才执行本 API 的业务规则。下载模式清掉收件人，邮件模式则校验至少有一个合法收件人。甲的最终表示通过校验并提交，服务回 `200` 和新的强 ETag。

~~~http
HTTP/1.1 200 OK
Content-Type: application/json
ETag: "report-42-v8"

{"id":42,"title":"Service health","status":"ready","delivery":{"channel":"download"}}
~~~

以后切回邮件模式时，客户端要提供新的完整数组，例如 `["editor@example.test","audit@example.test"]`。若客户端本来就持有完整的新表示，也可以由端点用带版本条件的 `PUT` 提供整体替换。

Merge Patch 的 `null` 一律表示删除，无法表达“字段存在且值为 `null`”。资源必须保留显式 `null` 时，要为该字段另定表示，或换一种补丁格式。

若只要改收件人数组中的一项，Merge Patch 也得重发整个数组。JSON Patch（`application/json-patch+json`）可以按路径改一个元素，并用 `replace` 把字段设成显式 `null`。正文是由 `add`、`remove`、`replace`、`move`、`copy`、`test` 组成的操作数组，客户端须知道路径和操作顺序，服务端也要验证它们。像本例这样以简单的对象成员合并为主，Merge Patch 更短。服务端应公布接受的格式，例如在 `OPTIONS` 响应里用 `Accept-Patch`，并对不支持的格式回 `415`。

无论哪种格式，整份补丁都必须原子地生效：要么所有修改一起可见，要么一项也不应用。

### 写入时怎样检查版本

把 `version = 7` 和账户谓词放进同一条 `UPDATE` 的条件里，影响 0 行只说明这次没有写入，不说明为什么。先在事务外读到 v7、再无条件写入是错的：两个并发请求可能都检查到 v7，然后依次覆盖对方。条件写入、返回行数的含义、等锁后的重新检查，见[数据库条件写入一章](#22.%20%E4%B8%A4%E4%B8%AA%E8%AF%B7%E6%B1%82%E4%BA%89%E5%A4%BA%E6%9C%80%E5%90%8E%E4%B8%80%E4%BB%B6%E5%BA%93%E5%AD%98%E6%97%B6%EF%BC%8C%E6%80%8E%E6%A0%B7%E4%BF%9D%E8%AF%81%E5%8F%AA%E9%A2%84%E7%95%99%E4%B8%80%E6%AC%A1%EF%BC%9F)。

条件写入影响 0 行时，API 要给出调用方还能采取的下一步。它按当前权限重新检查，结果有三类。

1. 对象已删除或主体已看不到它，回隐藏式 `404`。
2. 主体仍能看到对象，但已经没有编辑权限，回 `403`。两种拒绝沿用[逐次授权的可见性规则](#%E9%9A%90%E8%97%8F%E5%BC%8F%20404%20%E8%BF%98%E6%98%AF%20403)。
3. 主体仍有权编辑，但版本已经不匹配，回 `412`。乙遇到的是这种情况。

这次重读发生在写入被拒之后，只用来选择回应。要在并发撤权时保证权限仍有效，写入事务本身也要核对授权，并与撤权操作有共同的裁决点。例如在 PostgreSQL 中，编辑事务锁住并检查成员记录直到提交，撤权事务修改同一行。谁先持锁推进事务，另一方就按更新后的状态继续检查。补丁若涉及多行，也要在同一个事务内完成改动和最终校验。

### 412 和 428 各说明什么

| 情况 | 结果 | 含义 |
| --- | --- | --- |
| `If-Match` 的强标签与当前表示不匹配，或给的是单个弱标签 | `412 Precondition Failed` | 前置条件为假，方法没有执行；客户端要重读当前表示 |
| 端点要求 `If-Match`，请求却没带 | `428 Precondition Required` | 本 API 的端点政策：拒绝无条件写入。`428` 响应不得被缓存 |
| `If-Match` 语法错误；或 `*`、标签列表这类 HTTP 合法、但本端点规定只接受单个标签的写法 | `400` | 单个弱标签语法合法，不属于这一行，而是 `412` |

乙收到的 `412`：

~~~http
HTTP/1.1 412 Precondition Failed
Content-Type: application/problem+json

{"type":"https://api.reports.example.test/problems/version-mismatch","title":"The report changed","status":412}
~~~

这些结果排在认证、对象可见性和 `415` 之后：隐藏对象带陈旧标签仍回 `404`，媒体类型不受支持时先回 `415`。完整顺序见[多个错误同时成立时先报哪个](#%E5%A4%9A%E4%B8%AA%E9%94%99%E8%AF%AF%E5%90%8C%E6%97%B6%E6%88%90%E7%AB%8B%E6%97%B6%E5%85%88%E6%8A%A5%E5%93%AA%E4%B8%AA)。

### 412 之后客户端怎么办

收到 `412` 后，乙的客户端保留 v7 和草稿，并重读 v8。备注在 v7 是 `Draft`，乙改成了 `Send after review`，甲提交的 v8 则删除了这一字段。两边都改了备注，需要乙决定是否恢复它。若乙确认要恢复，客户端以 v8 为新基线，只把确认过的备注放进补丁，带上 `"report-42-v8"`。如果提交前版本再次改变，就重新比较。前端章节换用 `acct-a` 的报表 42（`Monthly summary`），展示[界面收到 412 后怎样比较三份值并由用户确认](../../frontend/ui-state/editing-sessions-and-conditional-writes.md#412%EF%BC%9A%E4%B8%89%E4%BB%BD%E5%80%BC%E6%AF%94%E8%BE%83%E5%90%8E%E7%94%B1%E7%94%A8%E6%88%B7%E7%A1%AE%E8%AE%A4)。

`PATCH` 方法本身不承诺幂等，`If-Match` 也只解决“基于旧版本的写入不能生效”。它留下一个盲区：甲的提交若已成功、响应却在途中丢失，甲用原标签重发，得到的也是 `412`。仅凭这个 `412`，甲分不清是自己的第一次写入已生效，还是别人改了报表。一般的处理是重读并比较；需要精确确认首次副作用是否发生的端点，还要为操作保存幂等记录，用稳定的操作键回查，见[写请求超时后，怎样查清结果并安全重试？](#40.%20%E5%86%99%E8%AF%B7%E6%B1%82%E8%B6%85%E6%97%B6%E5%90%8E%EF%BC%8C%E6%80%8E%E6%A0%B7%E6%9F%A5%E6%B8%85%E7%BB%93%E6%9E%9C%E5%B9%B6%E5%AE%89%E5%85%A8%E9%87%8D%E8%AF%95%EF%BC%9F)。`412` 也不能替代授权结果：授权始终在版本比较之前。

### 下一步：请求组到此结束

目前报表仍是甲提交的 v8。有两个后续问题。页面若要一直显示报表生成的进度，可以沿 v8 进入[实时通道支线](#39.%20%E6%9C%8D%E5%8A%A1%E7%AB%AF%E8%A6%81%E6%8C%81%E7%BB%AD%E6%8E%A8%E9%80%81%E6%9B%B4%E6%96%B0%E6%97%B6%EF%BC%8C%E6%80%8E%E6%A0%B7%E9%80%89%E9%80%9A%E9%81%93%EF%BC%8C%E6%96%AD%E7%BA%BF%E5%90%8E%E5%8F%88%E6%80%8E%E6%A0%B7%E6%8E%A5%E4%B8%8A%EF%BC%9F)。若调用方连第一次写入的回复都没收到，则要先找出是哪次操作、现在是什么状态，这是后半条主线的起点。见[写请求超时后，怎样查清结果并安全重试？](#40.%20%E5%86%99%E8%AF%B7%E6%B1%82%E8%B6%85%E6%97%B6%E5%90%8E%EF%BC%8C%E6%80%8E%E6%A0%B7%E6%9F%A5%E6%B8%85%E7%BB%93%E6%9E%9C%E5%B9%B6%E5%AE%89%E5%85%A8%E9%87%8D%E8%AF%95%EF%BC%9F)。

> [!info]- 来源
> - 强弱 ETag、不同内容编码须用不同强标签、`If-Match` 强比较与评估、`412`（“强 ETag 怎样标记一个版本”“412 和 428 各说明什么”）：[IETF RFC 9110, HTTP Semantics](https://www.rfc-editor.org/rfc/rfc9110.html)，2022-06，§8.8.1、§8.8.3.2–§8.8.3.3、§13.1.1、§13.2、§15.5.13；核对于 2026-11-12。
> - `428 Precondition Required` 及其不得缓存：[IETF RFC 6585](https://www.rfc-editor.org/rfc/rfc6585.html)，2012-04，§3；核对于 2026-11-12。
> - `PATCH` 的方法语义、整份补丁原子应用、`Accept-Patch`、不承诺幂等（“补丁正文怎样解释”“412 之后客户端怎么办”）：[IETF RFC 5789, PATCH Method for HTTP](https://www.rfc-editor.org/rfc/rfc5789.html)，2010-03，§2、§3.1；核对于 2026-11-12。
> - JSON Merge Patch 的成员省略、`null` 删除与数组整体替换：[IETF RFC 7396](https://www.rfc-editor.org/rfc/rfc7396.html)，2014-10，§2；JSON Patch 的媒体类型与操作数组：[IETF RFC 6902](https://www.rfc-editor.org/rfc/rfc6902.html)，2013-04，§3–§4；核对于 2026-11-12。
> - 0 行后按当前授权映射为 `404` 或 `412`、授权须在写入的一致性边界内重核、`If-Match` 单标签政策：本例 API 选定的契约，依据上述 RFC 的语义推出。
> - 编辑与撤权使用同一行作为裁决点，依赖行锁持有到事务结束的语义。[PostgreSQL 18, Explicit Locking §13.3.2](https://www.postgresql.org/docs/18/explicit-locking.html#LOCKING-ROWS)。
## 39. 服务端要持续推送更新时，怎样选通道，断线后又怎样接上？

甲提交 v8 后，用户请求重新生成报表 42，页面需要一直显示进度。继续用普通 `GET` 重读也能看到最新状态，但为了更快显示进度，页面就得在什么都没变的时候也频繁查询。本支线从这个取舍出发，先确定断线之后要恢复什么，再选轮询、单向响应流或双向通道。

先读一次报表。响应中的进度字段给出 `version=9`、`status=running`，事件日志游标是 `103`，意思是快照已经反映到第 103 条事件。页面接下来要补到事件 104，它会把显示更新为版本 10、进度 80%。这里只讨论报表生成时的状态更新。下一章会用同一份报表发起一笔独立的 CSV 导出。

### 先定恢复目标：只要最新状态，还是每条事件都不能丢

假设断线时漏掉了 80% 的进度，重连时任务已经完成。显示最新进度的页面读到 100% 就够了。若每条事件都要驱动一次业务处理，则必须知道哪条尚未处理，即使页面已经显示 100%。这两种目标决定了续读起点。

| 恢复目标 | 断线后怎么做 | 需要的条件 |
| --- | --- | --- |
| **只要最新状态** | 重读带单调 `version` 的权威快照，再从快照的游标继续 | 完整更新可以直接替换较旧版本。如果只收到局部改动，发现缺口时先重读快照 |
| **每条事件都不能丢** | 从客户端持久保存的确认位置开始重放 | 服务端保留可重放的事件日志；客户端有持久的应用确认位置；协议定义重复、顺序和缺口怎样处理 |

重新连上只恢复传输。页面要确认报表此刻的状态，可以重读状态接口。要补回业务处理，则要从持久的应用确认位置向后重放。下面的通道可以承载这些规则。

### 按方向、请求形状和恢复责任选通道

~~~mermaid
%%{init: {"flowchart": {"nodeSpacing": 26, "rankSpacing": 25, "padding": 8}}}%%
flowchart TD
    Need{"同一通道上<br/>要持续双向发送？"}
    Need -->|是| WS[WebSocket]
    Need -->|否| Repeat{"定时读取能满足<br/>延迟和流量预算？"}
    Repeat -->|能| Short[短轮询]
    Repeat -->|否| Push{"一个响应要送<br/>多条事件？"}
    Push -->|有变化就回复，再等下一次请求| Long[长轮询]
    Push -->|需要持续送| Shape{"GET 和原生解析<br/>够用吗？"}
    Shape -->|够用| SSE[SSE 与 EventSource]
    Shape -->|需要自定义请求或解析| Fetch[Fetch 响应流]
~~~

图只回答怎样运输更新。无论选哪条路径，都要沿用上节的恢复目标，约定从哪个游标续读、怎样处理重复和缺口。

| 方式 | 请求与消息方向 | 恢复由谁负责 | 合适的条件与成本 |
| --- | --- | --- | --- |
| short polling (短轮询) | 客户端按间隔发普通请求，取当前状态或自上次游标以来的变化 | 客户端控制间隔、退避、抖动和停止；接口定义版本或游标 | 更新不密、简单性重要时。间隔越短发现越快，空响应和请求数也越多；可带条件字段少传正文（见[缓存章](#34.%20%E4%B8%80%E4%BB%BD%20HTTP%20%E5%93%8D%E5%BA%94%E4%BB%80%E4%B9%88%E6%97%B6%E5%80%99%E5%8F%AF%E4%BB%A5%E7%9B%B4%E6%8E%A5%E5%A4%8D%E7%94%A8%EF%BC%8C%E4%BB%80%E4%B9%88%E6%97%B6%E5%80%99%E5%BF%85%E9%A1%BB%E5%9B%9E%E6%BA%90%E7%A1%AE%E8%AE%A4%EF%BC%9F)），但请求照样要发 |
| long polling (长轮询) | 服务端暂留一次请求，有变化或到期限才返回；客户端随后带新游标再问 | 客户端重新请求；服务端限制等待时长；双方处理代理超时和断线 | 要普通请求形状、又想减少空轮询时。每个挂起请求仍占服务端状态和连接资源 |
| SSE（Server-Sent Events）+ `EventSource` | 浏览器用 `GET` 打开一个 `text/event-stream` 响应，从服务端单向收事件 | 原生接口自动重连并带 `Last-Event-ID`；服务端保存事件并按有效游标重放 | 服务端单向推送、原生格式和重连够用时。构造器不能设请求方法、自定义字段或正文 |
| 流式 Fetch | 一次请求可用任意方法、字段和正文，响应体逐块读取 | 应用自己实现解析、游标、重试、退避、取消和授权 | 需要 `Authorization` 字段、`POST` 查询或自定义线格式时。读到的字节块不是事件边界 |
| WebSocket | 握手后双方都能主动发消息 | 应用定义重连、身份更新、确认、序号和重放 | 需要在一条长连接上持续双向低延迟交互时。浏览器原生 API 不恢复消息，也没有接收侧背压 |

长轮询和推送都能在更新不密时及时报告变化。长轮询每次有事件或到期就结束这次请求，客户端再带游标发一个请求。已有连接可以复用，挂起的请求仍占资源。SSE 或流式 Fetch 保持同一份响应打开，省去这些往返，需要另核对代理缓冲、空闲超时和长连接容量。

### 长轮询：游标只在收到事件后前进

假如普通短轮询来不及发现进度，客户端可以让这次 HTTP 请求在服务端等一会儿。`after=103` 让服务端检查快照覆盖位置之后的事件。

~~~http
GET /v1/accounts/acct-17/reports/42/updates?after=103&wait=25 HTTP/1.1
~~~

服务端最多等 25 秒。事件 104 先出现，就立即返回它，客户端下一次改带 `after=104`：

~~~http
HTTP/1.1 200 OK
Content-Type: application/json

{"cursor":"104","type":"report.updated","version":10,"status":"running","progress":80}
~~~

若先到期且没有事件，接口可以回空的 `204 No Content`，客户端仍以 `after=103` 再问。这里的 `204` 只是本接口的约定；后文 `EventSource` 收到 `204` 则是另一项标准行为，会停止自动重连。

两种恢复目标在这里的差别是：只要最新状态时，`after` 可以取“已收到”的位置；每条事件都要触发不可丢的副作用时，`after` 必须取持久保存的 application-level acknowledgement (应用层确认，ACK)，否则会越过尚未处理完的事件。

对照短轮询的开销。若一万个客户端各每 0.5 秒发一次请求，入口约收到 `10,000 ÷ 0.5 = 20,000` 次/秒，哪怕报表一直没变。这个数只计请求，实际数据库查询量取决于服务是否缓存状态。随机抖动能摊平同一时刻到达的请求。更新少时延长间隔，报错时退避，任务结束或页面无需更新时停下。见[一条异步管线能接多少工作，超出时在哪里拒绝？](#47.%20%E4%B8%80%E6%9D%A1%E5%BC%82%E6%AD%A5%E7%AE%A1%E7%BA%BF%E8%83%BD%E6%8E%A5%E5%A4%9A%E5%B0%91%E5%B7%A5%E4%BD%9C%EF%BC%8C%E8%B6%85%E5%87%BA%E6%97%B6%E5%9C%A8%E5%93%AA%E9%87%8C%E6%8B%92%E7%BB%9D%EF%BC%9F)。

### 快照和订阅怎样衔接在同一日志位置

假设页面刚读到版本 9，服务就写入了事件 104。如果第二步订阅只收建连后的新事件，页面会跳过 104。为此，读取进度时要同时给出快照和它已经反映到的日志位置。下例只展示同一份详情响应里与进度和续读有关的字段。

快照里同时给出版本和游标：

~~~http
GET /v1/accounts/acct-17/reports/42 HTTP/1.1
Accept: application/json
~~~

~~~json
{"id":42,"version":9,"status":"running","progress":0,"event_cursor":"103"}
~~~

`version` 描述状态修订到第几版，`event_cursor` 描述从日志的哪里接着读。二者必须来自同一个一致性位置：快照涵盖到 103，订阅就从 103 之后开始。若先读快照、再订阅“当前最新”而不带位置，两步之间的变化就可能丢失。

订阅时，服务端先回放 103 之后的历史，再切到实时读取日志尾部（尾读）。切换也必须沿同一条连续日志前进：

1. 服务端授权这次订阅后，记下本轮的 high watermark (高水位) `W=105`，即此刻日志的最新位置。
2. 回放 103 之后、截至 105 的事件，也就是 104 和 105。用区间写作 `(103, 105]`。
3. 从 `W` 之后继续读同一条追加日志。回放期间追加的 106 位于 105 之后，尾读自然会读到它。

![从一致快照的游标开始订阅，回放到高水位后沿同一日志继续尾读](../../engineering-foundations/services/resources/sse-snapshot-to-events.svg)

如果查询历史日志与监听实时通知是两套机制，先登记通知，再记下 `W`。回放到 105 后，从 105 后面补读到日志尾部。之后有新通知时，用最后读到的游标继续读，通知只负责叫醒读取器。这样 106 即使在回放 104、105 的过程中入库，也能沿同一条日志找到。采用同一个日志读取器时，也可以原子地确定水位和尾读起点。

示例用数字游标便于阅读。真实游标可以是不透明字符串，只在服务端定义的报表或订阅范围内有序，不同报表或分区之间没有全局顺序。服务端先认证并授权报表 42 的订阅，再验证游标属于该范围、仍在可重放窗口内。客户端提供的游标不是凭据，不能授权读取事件。

### SSE：线格式与事件边界

Server-Sent Events (服务器发送事件，SSE) 把一份持续打开的响应分成多条事件。一次报表进度要能在连接还开着时派发给脚本，所以接收端按下面的 UTF-8 文本规则识别事件边界。

- CRLF、单独的 CR 或 LF 都能结束一行；空行结束一条事件。
- `event` 是事件类型，`data` 是负载，`id` 是重连位置，`retry` 是重连等待时间的建议。
- 多条 `data` 行用换行符拼成一份数据；没有 `event` 时类型为 `message`。
- 以冒号开头的行是注释，不派发事件，可用来保活。
- `retry` 全由 ASCII 数字组成时，原生接口把它解释为毫秒数。

网络分块、HTTP 帧或一次 Fetch `read()` 都可能切在字符或字段行中间，不能当作事件边界。报表 42 的事件流如下：

~~~text
id: 104
event: report.updated
data: {"report_id":42,"version":10,"status":"running","progress":80}

id: 105
event: report.updated
data: {"report_id":42,"version":11,"status":"ready","progress":100}

~~~

`104`、`105` 是日志位置，`version=10`、`version=11` 是状态修订，两套编号各管一件事。

#### 代理缓冲与空闲超时

格式规则确定了事件边界，却不保证服务端每次少量写出都立即到达浏览器。代理或压缩层可能先缓冲、合并数据，例如 NGINX 反向代理默认缓冲上游响应；长响应也可能被代理或负载均衡器的空闲超时关闭。上线前要检查整条链路的缓冲和超时设置，否则应用及时写出的事件，用户可能迟迟收不到，或不得不续连。

普通有限响应可以保留代理缓冲，让代理尽快从上游读完，再按客户端速度发送。若报表进度必须逐条及时到达，就为事件流关闭响应缓冲。这样慢客户端的读取更可能拖住上游连接，需要把这部分并发和占用时长算进容量。

### EventSource 能做什么、做不了什么

先跑只关心最新状态的一条路径。界面已显示快照版本 9，首次订阅从 `after=103` 开始。收到完整的较新进度才更新界面，续读位置过期就重新取快照。

~~~javascript
const url = '/v1/accounts/acct-17/reports/42/events?after=103';
const source = new EventSource(url);
let displayedVersion = 9;

source.addEventListener('report.updated', (event) => {
  const update = JSON.parse(event.data);
  if (update.report_id !== 42 || update.version <= displayedVersion) return;
  showStatus(update.status, update.version, update.progress);
  displayedVersion = update.version;
});
source.addEventListener('reset', () => {           // 本例的状态订阅协议
  source.close();
  void refreshSnapshotAndSubscribeAgain();
});
source.addEventListener('error', () => showConnectionState(source.readyState));
~~~

`reset` 告诉页面拿新快照，含义见后文“游标过期”。`EventSource` 替页面完成了下面这些传输工作。

- **请求形状固定。** 构造器只接受 URL 和 `withCredentials` 选项，不能设方法、字段或正文；首次续读位置只能放在 URL 里，页面不能设定初始的 `Last-Event-ID`。
- **重连自动带位置。** 断线后浏览器用同一 URL 重连，并在有非空的已解析 ID 时带上 `Last-Event-ID`。在上面的状态订阅里，服务端可优先采用这个字段：若已解析 104，便补发 105。逐事件处理的续读规则见下一节。`retry` 可给出重连等待值，实际接回时刻还受浏览器退避策略和网络影响。
- **停止与终止。** 对新的 SSE 请求返回 `204 No Content`，告诉 `EventSource` 停止自动重连；这不是把已开始的 `200` 流改成 `204`。非 `200` 响应或错误的媒体类型会让连接进入终止状态。原生 `error` 事件不暴露状态码或错误正文，页面只能按 `readyState` 判断。
- **每次连接都授权。** 初连和每次重连，服务端都重新验证身份并授权报表。授权过期时，页面无法从 `error` 事件读出 `401` 再改请求字段。
- **跨源凭据。** 跨源 `EventSource` 默认不带凭据；需要 Cookie 时设 `{ withCredentials: true }`，服务端必须按 CORS 凭据规则返回与页面来源精确匹配的 `Access-Control-Allow-Origin` 和 `Access-Control-Allow-Credentials: true`。需要自定义授权字段或刷新凭据时，改用流式 Fetch，或关闭旧对象、完成认证更新后新建一个。

页面怎样保留已应用的版本 10、续读 105 后更新到版本 11，见[服务端持续推送时，界面怎样合并更新并从断线恢复？](../../frontend/ui-state/streaming-updates-and-resume.md)。

### Last-Event-ID 只是解析位置，不是业务确认

“每条事件都不能丢”时，有一条规则在全领域以这里为准：传输层记录的位置不能当作业务确认。

`Last-Event-ID` 是浏览器的解析位置，在事件交给 JavaScript 处理器之前就已更新。假设 104 已被完整解析，处理器却在持久化副作用前失败；自动重连会从 104 之后开始，应用无法靠这个字段发现 104 的处理缺失。反过来，客户端若在处理完成后才把确认写进数据库，处理已提交、确认却没写成，104 又会被重复收到。

![解析游标与持久确认是两条位置：ACK=103 时重放 104，ACK=104 时续读 105](../../engineering-foundations/services/resources/sse-parse-vs-ack.svg)

所以逐事件路径要维护一个独立的持久确认游标：

- **按消费者和订阅范围保存。** 每个消费者对每个订阅有自己的确认位置。
- **只推进连续完成的前缀。** 104 未完成，就不能因 105 已完成而确认到 105。
- **失败显式处理。** 处理失败要显式重试该事件，或停止并从持久确认位置重新订阅，不能等连接偶然断开。
- **恢复以它为准。** 即使 `Last-Event-ID` 更靠后，也不能用解析进度覆盖尚未确认的事件：确认位置是 103 时重连要重放 104；104 处理成功并持久确认后，下次才从 105 继续。

在逐事件模式，服务端按这个消费者持久确认的游标续读，即使浏览器带来的 `Last-Event-ID` 更靠后。若由接收服务统一保存确认，客户端处理完 104 后，可以另发一个已授权的请求来推进它。

~~~http
POST /v1/accounts/acct-17/reports/42/ack HTTP/1.1
Content-Type: application/json

{"cursor":"104"}
~~~

假如业务处理和确认记录由同一个数据库管理，可以让它们在同一事务里提交。采用上面分开确认的请求时，应用已经处理 104、确认请求却没成功，服务端重连仍会重放 104。因此接收应用要用事件 ID 去重，让再次处理 104 不会重复产生副作用。局部补丁也需要连续应用，本节开头的完整快照才可以直接替换较旧状态。

### 游标过期：重置状态，还是标记缺口去对账

重放窗口不够时，不能悄悄跳过缺口。两种恢复目标的处理不同，下面的 `reset` 和 `cursor.expired` 都是本例自定义的协议，不是 SSE 标准行为：

- **只要最新状态。** 服务端发 `reset` 事件并结束当前响应。它必须带 `data` 字段并以空行结束，才会派发给前面代码里的处理器。客户端关闭旧连接，读取新快照，用新快照的游标重新订阅。

  ~~~text
  event: reset
  data: {}

  ~~~

- **每条事件都不能丢。** 游标早于日志保留期，就是业务缺口，不能把游标推进到新快照的位置假装补齐。服务端在结束流之前明确告知：

  ~~~text
  event: cursor.expired
  data: {"after":"103","earliest_available":"200"}

  ~~~

  客户端关闭订阅、停止自动重连并标记缺口，从保留更久的审计日志对账或走有记录的恢复流程，之后才从新的确认位置继续。新快照只能重建当前状态，不能替代漏掉的逐事件副作用。

### 流式 Fetch：从任意字节块组装一次有限结果

若请求需要自定义字段或正文，可用 Fetch 自己读响应。本节换成一次有结束点的查询，用 `POST` 提交 `stage=rendering`，把报表 42 的匹配记录逐条送回。在服务端允许浏览器用访问令牌调用这个接口的部署里，可以同时携带 `Authorization`。这次读取的目标是拿到整次查询的结果，所以收到某条事件后，还要知道后面有没有漏掉的记录。

请求若跨源，浏览器仍执行 CORS 检查。带 `Authorization` 和 `application/json` 的请求通常还会触发预检。接收端检查响应头，再把字节块解码成文本，按空行组装 SSE 事件。

#### 字节块怎样解码成连续的 UTF-8 文本？

一次网络读取可能停在 UTF-8 字符中间。例如 `报` 需要三个字节 `E6 8A A5`，前两个字节和最后一个字节可能分在相邻的两块。

~~~text
第 1 块末尾：... 64 61 74 61 3A 20 E6 8A
第 2 块开头：A5 E8 A1 A8 0A 0A ...
两块解码出的文本接起来：data: 报表\n\n
~~~

对每一块都在同一个 `TextDecoder` 上调用 `decode(chunk, { stream: true })`。第一块末尾的 `E6 8A` 会留在解码器里，等第二块的 `A5` 补齐了才输出“报”。读到 end of file (流结束，EOF) 时再调用无参数的 `decode()`，处理结尾可能残留的字节。

默认解码器跳过流开头的一个 byte order mark (字节顺序标记，BOM)，并把无效或到流末尾仍未补齐的序列解成替换字符 `U+FFFD`。协议若要求拒绝这类输入，创建解码器时设置 `fatal: true`，错误会在读块或结束解码时抛出。接下来的 SSE 解析器直接使用解码后的文本。

#### 有限 SSE 响应怎样判定完整？

解析器读到 `data: 报表\n\n` 的最后一个空行，才派发数据为“报表”的事件。本接口用 `result.complete` 表示整次查询完成，它同样需要 `event` 行、`data` 行和结束空行。已收到的记录只能标为部分结果，直到完整的终止事件和正常 EOF 都到达。标准 `EventSource` 会丢弃 EOF 前还没闭合的尾部事件。本接口遇到未闭合的尾部事件或缺失的终止事件时，报告截断。

- **有界缓冲。** 解析器限制单行和单个事件的大小。
- **读取失败。** 状态码或媒体类型不符时，取消尚未读取的响应体再报错。开始读取后出错，则取消 reader 并释放锁。
- **主动停止。** 其他接口若约定收到终止事件即可交付结果，调用 `reader.cancel()` 释放未读正文，记录为主动停止。
- **背压。** `Response.body` 是 ReadableStream (可读流)，暂停读取会对本地流施加背压。上游会不会因此停下生成，要看代理、网络和应用本身是否把这个信号逐段传回去。见[背压怎样逐段传回源头？](#%E8%83%8C%E5%8E%8B%E6%80%8E%E6%A0%B7%E9%80%90%E6%AE%B5%E4%BC%A0%E5%9B%9E%E6%BA%90%E5%A4%B4%EF%BC%9F)。

界面怎样表示部分结果、重连、取消和终态，见[前端怎样处理从字节流读到的记录](../../frontend/ui-state/streaming-updates-and-resume.md#%E8%87%AA%E5%B7%B1%E8%AF%BB%E5%AD%97%E8%8A%82%E6%B5%81%EF%BC%9ANDJSON%20%E8%A7%A3%E6%9E%90%E5%99%A8%E7%9A%84%E8%BE%B9%E7%95%8C)。

下面的解析器按 CRLF、CR 或 LF 切行，忽略注释，拼合多条 `data`，识别 `event` 和 `id`。单个 `data:` 字段会派发空字符串，没有 `data` 字段时则无事件。消费循环另记 `sawTerminal`，收到以下结束事件并抵达 EOF 时，才结束这次查询。

~~~text
event: result.complete
data: {}

~~~

> [!example]- 有限 SSE 响应的解析与消费实现
>
> ~~~javascript
> class StrictSSEParser {
>   constructor(onEvent, maxLineUnits = 16_384, maxEventUnits = 65_536) {
>     this.onEvent = onEvent;
>     this.maxLineUnits = maxLineUnits;
>     this.maxEventUnits = maxEventUnits;
>     this.line = '';
>     this.data = [];
>     this.type = '';
>     this.id = '';
>     this.eventUnits = 0;
>     this.skipLF = false;
>     this.pendingBlock = false;
>   }
>
>   feed(text) {
>     for (const char of text) {
>       if (this.skipLF) {
>         this.skipLF = false;
>         if (char === '\n') continue;
>       }
>       if (char === '\r') {
>         this.#line();
>         this.skipLF = true;
>       } else if (char === '\n') {
>         this.#line();
>       } else {
>         this.line += char;
>         if (this.line.length > this.maxLineUnits) throw new Error('SSE line too large');
>       }
>     }
>   }
>
>   #line() {
>     const line = this.line;
>     this.line = '';
>     this.eventUnits += line.length + 1;
>     if (this.eventUnits > this.maxEventUnits) throw new Error('SSE event too large');
>
>     if (line === '') {
>       this.#dispatch();
>       this.eventUnits = 0;
>       this.pendingBlock = false;
>       return;
>     }
>     this.pendingBlock = true;
>     if (line.startsWith(':')) return;
>
>     const colon = line.indexOf(':');
>     const field = colon < 0 ? line : line.slice(0, colon);
>     let value = colon < 0 ? '' : line.slice(colon + 1);
>     if (value.startsWith(' ')) value = value.slice(1);
>     if (field === 'data') this.data.push(value);
>     else if (field === 'event') this.type = value;
>     else if (field === 'id' && !value.includes('\0')) this.id = value;
>     // This finite Fetch reader leaves retry timing to its caller.
>   }
>
>   #dispatch() {
>     const data = this.data.join('\n');
>     if (this.data.length > 0) this.onEvent({ type: this.type || 'message', data, id: this.id });
>     this.data = [];
>     this.type = '';
>   }
>
>   finish() {
>     if (this.line !== '' || this.pendingBlock || this.data.length !== 0 || this.type !== '') {
>       throw new Error('EOF before SSE blank-line delimiter');
>     }
>   }
> }
>
> const controller = new AbortController();
> const response = await fetch('/v1/accounts/acct-17/reports/42/events/search', {
>   method: 'POST',
>   headers: {
>     Authorization: 'Bearer token-supplied-by-the-application',
>     Accept: 'text/event-stream',
>     'Content-Type': 'application/json',
>   },
>   body: JSON.stringify({ stage: 'rendering' }),
>   signal: controller.signal,
> });
> async function rejectUnreadResponse(error) {
>   if (response.body) {
>     try { await response.body.cancel(error); } catch { /* 保留原响应错误 */ }
>   }
>   throw error;
> }
> if (response.status !== 200) await rejectUnreadResponse(new Error(`HTTP ${response.status}`));
> if (!response.body) throw new Error('Missing response body');
> const mediaType = response.headers.get('content-type')?.split(';', 1)[0].trim().toLowerCase();
> if (mediaType !== 'text/event-stream') await rejectUnreadResponse(new Error('Unexpected stream media type'));
>
> let sawTerminal = false;
> const matches = [];
> const parser = new StrictSSEParser((event) => {
>   if (sawTerminal) throw new Error('Event after result.complete');
>   if (event.type === 'result.complete') {
>     sawTerminal = true;
>   } else if (event.type === 'report.updated') {
>     matches.push(JSON.parse(event.data));
>   }
> });
> const reader = response.body.getReader();
> const decoder = new TextDecoder();
> try {
>   while (true) {
>     const { done, value } = await reader.read();
>     if (done) {
>       parser.feed(decoder.decode()); // 结束 UTF-8 解码，处理可能残留的字节
>       parser.finish();               // 不把 EOF 当作事件分隔符
>       if (!sawTerminal) throw new Error('Truncated event stream');
>       break;
>     }
>     parser.feed(decoder.decode(value, { stream: true }));
>   }
> } catch (error) {
>   try { await reader.cancel(error); } catch { /* 保留原读取或解析错误 */ }
>   throw error;
> } finally {
>   reader.releaseLock();
> }
> ~~~
>
> 解析器给单行和单个事件设上限，按 UTF-16 码元计数。`matches` 是本次有限查询收到的记录。循环正常结束后才将其作为完整结果交给页面。

### WebSocket 怎样建立连接并持续授权

服务端推送报表进度，客户端偶尔发一次取消或确认，SSE 配普通 HTTP 请求就够了。若双方要高频发送消息，而且需要在同一连接内安排双向交互，反复为客户端消息开 HTTP 请求会增加请求与响应的开销。WebSocket 在握手后复用一条双向消息通道，客户端主动发送更直接，代价是自己管理消息协议、恢复、授权和慢消费者。

- **握手。** 在 HTTP/1.1 上，WebSocket 通过 `Upgrade` 握手和 `101 Switching Protocols` 建立，之后这条连接承载双方主动发送的消息。HTTP/2、HTTP/3 各自通过协商启用的 Extended CONNECT 扩展承载 WebSocket，要求两端和中间代理都支持，不能因为底层是 H2/H3 就假定可用。HTTP/1.1 的持久连接能复用请求—响应，但服务端仍要等客户端请求，不能借此主动推送。
- **子协议。** 浏览器的 `WebSocket` 构造器只接受 URL 和可选的子协议列表，不能设任意请求字段；请求了子协议时，服务器必须选中其中一个，握手才成功，本例是 `reports.v1`。
- **来源校验。** 浏览器在握手中发送 `Origin`，服务端应按允许列表校验。`Origin` 不是用户身份，非浏览器客户端可以伪造或省略它，所以它不能代替认证。WebSocket 握手不走 CORS 的响应许可，浏览器不会替服务端拦下跨站页面发起的握手；Cookie 是否随握手发送，取决于 `SameSite`、第三方 Cookie 等浏览器策略。服务端必须自己校验来源并认证连接，防止恶意站点借用户的 Cookie 建连。
- **持续授权。** 连接建立不等于对所有动作有权。每条订阅、每个读取或变更消息都要按资源和动作授权（见[授权章](#36.%20%E6%9C%8D%E5%8A%A1%E6%80%8E%E6%A0%B7%E9%80%90%E6%AC%A1%E7%A1%AE%E8%AE%A4%E8%BF%99%E4%B8%AA%E4%B8%BB%E4%BD%93%E8%83%BD%E5%AF%B9%E8%BF%99%E4%BB%BD%E8%B5%84%E6%BA%90%E5%81%9A%E8%BF%99%E4%B8%AA%E5%8A%A8%E4%BD%9C%EF%BC%9F)）；连接存活期间权限可能变化，不能只在握手时检查一次。

页面转入后台、网络切换、代理空闲超时都可能中断连接，恢复仍要走下一节的游标路径。

### WebSocket 消息怎样恢复，慢客户端怎样限流

**恢复有两个位置。** 本例客户端要逐条处理事件，从持久确认的 `103` 订阅。服务端授权后按前面的[回放与尾读规则](#%E5%BF%AB%E7%85%A7%E5%92%8C%E8%AE%A2%E9%98%85%E6%80%8E%E6%A0%B7%E8%A1%94%E6%8E%A5%E5%9C%A8%E5%90%8C%E4%B8%80%E6%97%A5%E5%BF%97%E4%BD%8D%E7%BD%AE)记录 `W=105`，用 `subscribed` 告知这一轮补到哪里。下面先补发 104、105，再发回放期间追加的 106。事件 106 更新了报表版本，所展示的状态和进度仍是 `ready`、100%。

~~~json
{"type":"subscribed","replayThrough":"105"}
{"type":"report.updated","cursor":"104","version":10,"status":"running","progress":80}
{"type":"report.updated","cursor":"105","version":11,"status":"ready","progress":100}
{"type":"report.updated","cursor":"106","version":12,"status":"ready","progress":100}
~~~

`after` 来自客户端的持久应用确认，回答“从哪里补”；`replayThrough=105` 是服务端捕获的回放水位，回答“本轮回放到哪里接上实时”，不是客户端已处理的位置。二者都是本应用协议的约定，WebSocket 本身不提供恢复。若处理并确认 104 后断线，客户端重连时带 `after=104`，服务端续读 105；断线时尚未确认的事件会重放。服务端回 `cursor.expired` 时，客户端停止自动重连、进入审计对账。

WebSocket 在线上可把一条消息拆成多个帧，协议按发送顺序重组，浏览器的 `message` 事件交付完整消息。单个连接内保序；重新建连后没有跨连接的顺序或历史，应用必须携带游标并重放。关闭或网络错误只说明通道断了，不说明最后一条业务消息是否已提交；要靠应用确认或重读权威快照。

**背压靠 ACK 补回发送额度。** 经典浏览器 `WebSocket` API 的 `message` 处理器即使在 `await`，浏览器仍会继续派发后续消息。要逐条保留事件，发送端需要在协议里给每个订阅设一个信用窗口。例如窗口已有未确认的 16 条时，收到确认最早两条的累计 ACK，才多出两个发送位置。能施加接收背压的 `WebSocketStream` 是另外的浏览器 API，此处使用通用的 `WebSocket`。

- 服务端对每个订阅最多发 16 条尚未得到连续 ACK 的事件，收到累计 ACK 后才释放额度；每条文本事件不超过 64 KiB。服务端发送前必须执行同一大小限制。
- 客户端把进入串行业务队列的待处理数也限为 16，超额或超长就关闭连接，从持久 ACK 恢复。应用队列里的事件负载因此最多约 16 × 64 KiB = 1 MiB，不含对象和运行时开销。超长检查发生在浏览器已交付完整消息之后，只能挡住它进入应用队列。
- 关闭时先停止入队；已开始的副作用可以完成并持久推进 ACK，队列里其余任务在执行副作用前检查停止标记并跳过；队列排空后只重连一次。ACK 先持久化再尝试发送，断线或发送失败时，新连接从持久位置恢复。
- `bufferedAmount` 只统计本地 `send()` 已排队、尚未交给网络的字节，不表示对端收到或处理了。示例在 ACK 发送侧设 64 KiB 预警水位，超过就关闭恢复。
- 只关心最新值的通道，可以合并状态更新或丢弃可丢的进度。Ping/Pong 或应用心跳只说明连接可达，不证明业务副作用成功。

下面的消费代码先在消息入口限量，再串行应用事件并保存 ACK，连接关闭后等正在运行的处理结束，从存下的 ACK 恢复。它假设已认证的服务端按订阅连续、按序送达，`advanceContiguousAck` 校验的是确认位置。若要由客户端发现事件缺口，要在执行副作用前验证预期前驱。用不透明游标时，这个关系须由订阅协议提供。

> [!example]- 持久确认、串行消费与断线恢复实现
>
> ~~~javascript
> async function connectReports42() {
>   const after = await loadDurableAck(42) ?? '103';
>   const socket = new WebSocket('wss://reports.example.test/realtime', ['reports.v1']);
>   const MAX_IN_FLIGHT = 16;      // 服务端同一订阅最多发 16 条尚未确认的事件
>   const MAX_EVENT_BYTES = 64 * 1024;
>   const MAX_ACK_BUFFERED_BYTES = 64 * 1024;
>
>   let delivery = Promise.resolve(); // 串行处理；最多 16 条待完成
>   let pending = 0;
>   let stopped = false;
>   let retryAfterClose = true;
>   let recoveryScheduled = false;
>
>   function stop(reason, retry = true) {
>     if (stopped) return;
>     stopped = true;
>     retryAfterClose = retry;
>     if (socket.readyState === WebSocket.OPEN || socket.readyState === WebSocket.CONNECTING) {
>       socket.close(4000, reason);
>     }
>   }
>
>   function recoverAfterDrain() {
>     if (recoveryScheduled) return;
>     recoveryScheduled = true;
>     void delivery.then(() => {
>       if (retryAfterClose) scheduleReconnectWithJitter(connectReports42);
>       else void showDeliveryGapAndReconcile();
>     });
>   }
>
>   socket.addEventListener('open', () => {
>     if (stopped) return;
>     try { socket.send(JSON.stringify({ type: 'subscribe', accountId: 'acct-17', reportId: 42, after })); }
>     catch { stop('subscribe send failed'); }
>   });
>
>   socket.addEventListener('message', ({ data }) => {
>     if (stopped) return;
>     let message;
>     try {
>       if (typeof data !== 'string' || new TextEncoder().encode(data).byteLength > MAX_EVENT_BYTES) {
>         throw new Error('invalid or oversized message');
>       }
>       message = JSON.parse(data);
>       if (message === null || typeof message !== 'object' || Array.isArray(message)) {
>         throw new Error('message must be a JSON object');
>       }
>       if (message.type === 'subscribed') {
>         if (typeof message.replayThrough !== 'string') throw new Error('invalid subscribed message');
>       } else if (message.type === 'cursor.expired') {
>         if (typeof message.after !== 'string') throw new Error('invalid cursor.expired message');
>       } else if (message.type === 'report.updated') {
>         if (typeof message.cursor !== 'string' || !Number.isSafeInteger(message.version) ||
>             typeof message.status !== 'string' || !Number.isFinite(message.progress)) {
>           throw new Error('invalid report.updated message');
>         }
>       } else {
>         throw new Error('unknown message type');
>       }
>     } catch {
>       stop('invalid event');
>       return;
>     }
>
>     if (message.type === 'subscribed') {
>       showReplayBoundary(message.replayThrough); // 本例收到 "105"
>       return;
>     }
>     if (message.type === 'cursor.expired') {
>       stop('cursor expired', false); // 不要带过期游标自动循环重连
>       return;
>     }
>     if (pending >= MAX_IN_FLIGHT) {
>       stop('server exceeded credit window');
>       return;
>     }
>
>     pending++;
>     delivery = delivery.then(async () => {
>       try {
>         if (stopped) return; // 关闭后跳过已排队项；不启动它们的副作用
>         await applyEventIdempotently(message);
>         const cursor = await advanceContiguousAck(42, message.cursor);
>         // 先持久化，再尝试在线发送；若连接已关，重连会从持久值恢复。
>         if (!stopped && socket.readyState === WebSocket.OPEN) {
>           if (socket.bufferedAmount > MAX_ACK_BUFFERED_BYTES) {
>             stop('ack send backlog');
>             return;
>           }
>           socket.send(JSON.stringify({ type: 'ack', reportId: 42, cursor }));
>         }
>       } catch {
>         stop('event processing failed');
>       } finally {
>         pending--;
>       }
>     });
>   });
>
>   socket.addEventListener('error', () => stop('socket error'));
>   socket.addEventListener('close', () => {
>     stopped = true;             // 立即阻止新任务
>     recoverAfterDrain();        // 在途任务落定后只重连一次
>   });
> }
> void connectReports42();
> ~~~

服务端同样要限制慢客户端。Node.js `ws` 库的 `pause()`/`resume()` 能暂停或恢复接收事件，但已缓冲的事件仍可能继续派发，所以仍需有界队列。`bufferedAmount` 是库报告的已排队发送量，计入帧开销；发送前检查水位，检查之后追加的一条消息仍可能越过它，所以水位不是硬上限，应用要为每个客户端限制待发送字节和消息大小。接收方向要设 `maxPayload`：`message` 事件收到的已是完整组装的消息，事后检查长度限制不了接收缓冲。下面的片段只演示广播循环和慢客户端处理，假设广播的是可公开的教学内容；真实的报表事件只能发给已认证、且有权读取该报表的订阅者，不能把一个全局客户端集合当作授权范围。

> [!example]- Node.js `ws` 广播与慢客户端
> ~~~javascript
> const { WebSocketServer, WebSocket } = require('ws');
> const MAX_SINGLE_MESSAGE_BYTES = 64 * 1024;
> const server = new WebSocketServer({ port: 3000, maxPayload: MAX_SINGLE_MESSAGE_BYTES });
> const clients = new Set();
> const QUEUE_WATERMARK_BYTES = 256 * 1024;
>
> server.on('connection', (socket) => {
>   clients.add(socket);
>   socket.on('message', (data, isBinary) => {
>     // maxPayload 在完整 message 交付前限制单条接收消息的字节数。
>     for (const client of clients) {
>       if (client === socket || client.readyState !== WebSocket.OPEN) continue;
>       if (client.bufferedAmount > QUEUE_WATERMARK_BYTES) {
>         client.terminate();
>         continue;
>       }
>       client.send(data, { binary: isBinary }, (error) => {
>         if (error) client.terminate();
>       });
>     }
>   });
>   socket.on('close', () => clients.delete(socket));
>   socket.on('error', () => socket.terminate());
> });
> ~~~

### 回到权威状态：通道断了以后以谁为准

本章交出的是一套通道之外的恢复规则：先定恢复目标；快照与订阅衔接在同一日志位置；传输层的位置（`Last-Event-ID`、帧、连接）不等于业务确认，逐事件路径以持久、连续的应用 ACK 为准；游标过期时，只要状态就重置，逐事件就标记缺口去对账。

如果断掉的是一笔写请求的响应，客户端的问题会更早一步出现。它连服务有没有受理都还不知道，手上也可能没有可查状态的地址。下一章继续用报表 42，发起一笔 CSV 导出，看看怎样用原操作的身份找回这项工作。见[写请求超时后，怎样查清结果并安全重试？](#40.%20%E5%86%99%E8%AF%B7%E6%B1%82%E8%B6%85%E6%97%B6%E5%90%8E%EF%BC%8C%E6%80%8E%E6%A0%B7%E6%9F%A5%E6%B8%85%E7%BB%93%E6%9E%9C%E5%B9%B6%E5%AE%89%E5%85%A8%E9%87%8D%E8%AF%95%EF%BC%9F)。AI 运行按 `runId` 续读是另一处应用。见[重连后怎样回到同一个运行](../../ai-engineering/runs/disconnect-cancel-and-user-input.md)。

> [!info]- 来源
> - SSE 字段语法、多行与空负载 `data`、单个前置 BOM、空行派发、EOF 丢弃未完成事件、`EventSource` 的凭据选项、`Last-Event-ID`、`retry`、`204` 停止重连、非 `200` 与错误媒体类型（“SSE：线格式”“EventSource 能做什么”）：[WHATWG HTML Living Standard, Server-sent events](https://html.spec.whatwg.org/multipage/server-sent-events.html)，§9.2，2026-11-11 版，核对于 2026-11-12。
> - Fetch 请求与响应体、CORS（“流式 Fetch”）：[WHATWG Fetch Standard](https://fetch.spec.whatwg.org/)，Living Standard，2026-10-19 版；增量解码与 BOM：[WHATWG Encoding Standard](https://encoding.spec.whatwg.org/)，2026-10-19 版，§7.1–§7.2；可读流的取消、队列与背压：[WHATWG Streams Standard](https://streams.spec.whatwg.org/)，2026-10-25 版，§4.2.4；均核对于 2026-11-12。
> - 轮询、长轮询、挂起请求与流式传输经过中间代理时的超时与缓冲（“选通道”“长轮询”）：[IETF RFC 6202](https://www.rfc-editor.org/rfc/rfc6202.html)，2011-04，Informational，§2.1–§2.2、§3.2、§5.5；核对于 2026-11-12。
> - 反向代理缓冲及默认值（“代理缓冲与空闲超时”）：[NGINX `proxy_buffering`](https://nginx.org/en/docs/http/ngx_http_proxy_module.html#proxy_buffering)；gzip 压缩缓冲：[NGINX `gzip_buffers`](https://nginx.org/en/docs/http/ngx_http_gzip_module.html#gzip_buffers)；官方文档核对于 2026-11-12。
> - 浏览器 `WebSocket` 构造器、消息与发送队列：[WHATWG WebSockets Standard](https://websockets.spec.whatwg.org/)，2026-10-19 版；接收侧无背压：[MDN WebSocket API](https://developer.mozilla.org/en-US/docs/Web/API/WebSockets_API)；`WebSocketStream` 的背压与仅 Chromium 实现：[Chrome for Developers, WebSocketStream](https://developer.chrome.com/docs/capabilities/web-apis/websocketstream)，核对于 2026-11-16。
> - WebSocket 握手、帧与消息顺序、`Origin` 安全（“WebSocket 怎样建立连接并持续授权”）：[IETF RFC 6455](https://www.rfc-editor.org/rfc/rfc6455.html)，2011-12，§1.6、§4–§5、§10.1–§10.2；HTTP/2 Extended CONNECT：[IETF RFC 8441](https://www.rfc-editor.org/rfc/rfc8441.html)，2018-09，§3–§4；HTTP/3 Extended CONNECT：[IETF RFC 9220](https://www.rfc-editor.org/rfc/rfc9220.html)，2022-06，§3；来源允许列表、连接认证与消息级授权：[OWASP WebSocket Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/WebSocket_Security_Cheat_Sheet.html)，Authentication and Authorization；均核对于 2026-11-12。
> - Node.js `ws` 的广播、`bufferedAmount`、`pause()`/`resume()`、`maxPayload` 与 `send` 回调：[ws API 文档](https://github.com/websockets/ws/blob/master/doc/ws.md)，核对于 2026-11-12；它是库文档，不是协议规范。
> - 高水位衔接回放与尾读、按订阅持久保存连续 ACK、`reset` 与 `cursor.expired`、信用窗口：本例定义的应用协议；SSE 与 WebSocket 标准不提供这些业务交付保证。SSE 解析器在本机 Node v26.13.1 上用跨块 UTF-8 输入和截断输入验证过。
## 40. 写请求超时后，怎样查清结果并安全重试？

条件写一章留下了一个疑问。服务可能已经提交，调用方却没收到响应，再发一次会发生什么？这次 `user-17` 请求导出报表 42，生成文件需要几十秒。服务先登记任务，浏览器可以稍后查看进展。我们从第一份受理响应丢失开始，看客户端怎样找回这项工作，以及还能不能在剩余时间内重试。

### 案例：导出请求在响应途中丢失

`acct-17` 的成员 `user-17` 有 `report:export` 权限，要把报表 42 的 2026 年第二季度数据导出成 CSV。客户端在发请求之前先生成 idempotency key (幂等键) `export-demo-415`，以后重试这次导出都用它。服务接受之后才分配 job (任务) ID `job-demo-731`。拿到 `/v1/jobs/job-demo-731`，客户端就能查状态或对同一地址发 `DELETE` 请求取消。结果就绪后，从 `/v1/jobs/job-demo-731/result` 下载。

同一份报表可以导出多次，报表编号 42 只能指出要读什么。幂等键让 API 认出客户发起的这一次导出，job ID 让它定位对应的任务。下面是 BFF 转发给 API 的请求，省略会话章讲过的访问令牌。

~~~http
POST /v1/accounts/acct-17/reports HTTP/1.1
Host: api.reports.example.test
Idempotency-Key: export-demo-415
Content-Type: application/json

{"reportId":42,"period":"2026-Q2","format":"csv"}
~~~

服务把 job 写进数据库并提交，然后返回 `202 Accepted` 和 `Location: /v1/jobs/job-demo-731`。这个 202 在网络里丢了，浏览器只看到超时：

~~~mermaid
%%{init: {"sequence": {"mirrorActors": false}}}%%
sequenceDiagram
    participant C as 浏览器
    participant A as API（经 BFF）
    participant D as 数据库
    C->>A: POST 导出，键 export-demo-415
    A->>D: 写 job-demo-731，登记原幂等键
    D-->>A: 同一事务提交
    A--xC: 202 在途中丢失
    Note over C,D: job 已存在；浏览器只知道“超时”
    C->>A: 重放原 POST，同键同正文
    A->>D: 重新授权后按作用域键读记录
    D-->>A: 已有 job-demo-731，仍在排队
    A-->>C: 202 + Location:<br/>/v1/jobs/job-demo-731
    C->>A: GET /v1/jobs/job-demo-731
    A-->>C: 返回任务的当前状态
~~~

图中重放时任务仍在排队，所以客户端拿回了受理地址。之后是否还要重试，先看这次请求消耗了多少等待预算。

### timeout 和 deadline 各限定什么？

timeout (超时) 限定一次等待或一次操作最多持续多久。deadline (截止时间) 是整次调用最晚完成的时刻。假如 API 要依次查会话、查权限、写任务，给每次调用各 2 秒，三次总共可能需要 6 秒。若浏览器给整次操作的预算只有 2 秒，第一步就可能用完它。下游如果还照自己的 timeout 运行，浏览器早已不等结果了。

因此每一层都应该把**剩余时间**（或绝对截止时刻）传给下游，并从中扣出自己清理资源和回包所需的时间。连接建立、TLS 握手、读取响应正文是否都算在某个库的 timeout 里，各客户端 API 的定义不同，要逐个核对。

deadline 到了，调用方停止等待，但这只是**调用方**不再等。下游的工作可能还在运行，也可能已经提交。这就是下一节的问题。

### 超时之后，调用方处于什么状态？

一次写请求超时，调用方从自己的连接上分不清四种情况：请求没到服务器；服务器处理失败并回滚；事务还在进行；事务已提交但响应丢失。最后一种情况就是本例：`job-demo-731` 已经存在，浏览器却一无所知。这种状态叫 unknown outcome (未知结果)。

未知结果只能靠**原操作的身份**去消除，规则有四条：

1. **同键同参重放，取回同一操作的当前状态。** 浏览器用同一个 `export-demo-415` 和同样的正文重放原 POST。服务重新认证、重新授权，按作用域键找到已有记录，核对参数一致后返回 `job-demo-731`，不再创建第二个 job。返回的是该操作**现在**的状态：如果这期间 job 已经成功，就返回成功；如果已被合法取消，就返回 `cancelled`，不会把它重新激活。重放恢复的是同一个业务操作，不要求逐字节重现首次响应。
2. **查不到不等于失败。** 服务按键查不到记录，只说明这条查询没看到已提交的记录；原事务可能还没提交。重放必须继续经过数据库的唯一裁决，不能“先查一下，没有就当新请求放行”。
3. **只读查询保持只读。** 状态查询接口查不到记录时，不能顺手启动原操作。启动操作只能走带幂等键的原写请求。
4. **连接断开不等于取消。** 已经受理的 job 不会因为浏览器断线而停下；要取消，就向已知地址发 `DELETE`。

本例的服务没有“按幂等键查询”的 GET 接口，所以 202 丢失后的唯一入口是重放原 POST。拿到 `Location` 之后，客户端改用 `GET /v1/jobs/job-demo-731` 轮询。202 本身承诺了什么、服务在返回 202 之前必须持久化哪些东西，见下一章[耗时任务怎样被持久受理](#41.%20%E8%80%97%E6%97%B6%E4%BB%BB%E5%8A%A1%E6%80%8E%E6%A0%B7%E6%8C%81%E4%B9%85%E5%8F%97%E7%90%86%EF%BC%8C%E5%94%A4%E9%86%92%E6%B6%88%E6%81%AF%E6%80%8E%E6%A0%B7%E8%A1%A5%E6%8A%95%EF%BC%9F)。

这里的未知结果发生在 HTTP 响应的交付路径上。数据库自己也可能让 `COMMIT` 结果未知（提交请求发出后连接断开）；那时的处置同样是“保留原键回查，不换新键”，见[事务能保证什么](#24.%20%E4%BA%8B%E5%8A%A1%E8%83%BD%E4%BF%9D%E8%AF%81%E4%BB%80%E4%B9%88%EF%BC%8C%E5%B9%B6%E5%8F%91%E4%BA%8B%E5%8A%A1%E5%90%84%E8%83%BD%E7%9C%8B%E8%A7%81%E4%BB%80%E4%B9%88%EF%BC%9F)。

### 方法幂等和幂等键有什么不同？

同一个 `DELETE` 重发几次，预期仍是同样的最终效果。这是[HTTP 的方法语义](#%E6%96%B9%E6%B3%95%E7%9A%84%E4%B8%A4%E4%B8%AA%E6%80%A7%E8%B4%A8%EF%BC%9A%E5%AE%89%E5%85%A8%E4%B8%8E%E5%B9%82%E7%AD%89)。导出 `POST` 会创建任务，要找到原来的任务，服务必须能识别两次请求在表达同一个意图。这个承诺来自应用保存的幂等键及其裁决规则。

一个可用的幂等键合同要写清下面这些要素：

| 要素 | 本例的选择 | 为什么需要 |
| --- | --- | --- |
| 作用域 | `(account_id, principal_id, key)` | 防止另一个主体猜到键就读到别人的私有结果 |
| 请求指纹 | 规范化后的 `reportId`、`period`、`format` 的摘要 | 同键再次提交 `2026-Q2` 的 CSV 可以找回原操作。若改成 `2026-Q3`，服务判为参数冲突 |
| 裁决方式 | 数据库唯一约束 | 两个同键请求同时到达时只有一个能提交 |
| 重放规则 | 返回同一操作的当前状态 | 见上一节 |
| 保留期与窗口外语义 | job 与幂等映射在终态后保留 14 天 | 见下一节 |

前三项的数据库实现（唯一约束怎样裁决、冲突方为什么要整笔回滚再用新事务回查、为什么效果和幂等记录必须在同一事务提交）在[两个请求争夺最后一件库存时怎样只预留一次](#22.%20%E4%B8%A4%E4%B8%AA%E8%AF%B7%E6%B1%82%E4%BA%89%E5%A4%BA%E6%9C%80%E5%90%8E%E4%B8%80%E4%BB%B6%E5%BA%93%E5%AD%98%E6%97%B6%EF%BC%8C%E6%80%8E%E6%A0%B7%E4%BF%9D%E8%AF%81%E5%8F%AA%E9%A2%84%E7%95%99%E4%B8%80%E6%AC%A1%EF%BC%9F)讲完整。本章只用它的结论：**作用域键加指纹由唯一约束裁决，败方回滚后新开事务读胜者，同指纹返回胜者的记录，异指纹报冲突。**

### 去重要覆盖多长时间？

幂等记录不能永远保留，但保留得太短会让重复“漏网”。判断标准只有一条：**去重保护必须覆盖这个操作的所有副本可能到达并提交的时间**，包括原请求本身、每一次重放、仍在服务器里执行的请求，以及还可能晚到的请求。

假设服务在请求到达时抢占缓存键，键的 time to live (生存时间，TTL) 为 60 秒。原请求与重放可以由不同进程处理，提交时只依据入口的抢占结果。下图展示原请求还在进行时键已到期，为什么两份请求都能提交。

~~~mermaid
---
config:
  theme: neutral
  sequence:
    width: 112
    actorMargin: 32
    actorFontSize: 16
    messageFontSize: 16
    noteFontSize: 16
    mirrorActors: false
---
sequenceDiagram
    accTitle: 缓存去重到期时原请求仍在途
    accDescr: A 在 0 秒取得有 60 秒有效期的缓存键。客户端超时后重放 B。B 在键过期后获准执行，75 秒提交；A 恢复后在 90 秒再次提交。
    participant C as 客户端
    participant A as 原请求 A
    participant K as 去重缓存
    participant B as 重放 B
    C->>A: 0 s 请求到达
    A->>K: 抢占键，TTL 60 s
    K-->>A: 取得占位，开始执行
    Note over C,A: 5 s 客户端超时<br/>处理 A 的进程停顿
    Note over K: 60 s 键到期
    C->>B: 70 s 用原键重放
    B->>K: 用同一个键竞争占位
    K-->>B: 原占位已过期，取得新占位
    Note over B: 75 s 提交<br/>第一份效果
    Note over A: 90 s 恢复并提交<br/>第二份效果
~~~

等锁或 GC 都可能让 A 晚于键的期限恢复。要堵住这个空档，必须把唯一裁决和效果提交放在同一个边界内，并把去重证据留够久。

- 导出端点在同一个数据库事务里提交任务和幂等记录。并发写入由唯一约束裁决，只有胜者提交效果，败方回查胜者。
- 要清除去重证据，必须先知道原请求及其重放最晚何时还能完成裁决。若用固定时限，就要覆盖最后允许开始的时刻、服务端强制的处理上限、时钟偏差及余量。见[webhook 去重墓碑保留期](#%E5%8E%BB%E9%87%8D%E5%A2%93%E7%A2%91%E8%A6%81%E6%AF%94%E6%9C%80%E5%90%8E%E4%B8%80%E4%BB%BD%E5%90%88%E6%B3%95%E8%AF%B7%E6%B1%82%E6%B4%BB%E5%A4%9A%E4%B9%85%EF%BC%9F)。

覆盖了在途请求，还要声明**重放窗口**：服务保证在多长时间内认得同一个键。窗口之后若把记录全部删掉，服务就无法仅凭一个键字符串分辨“这是旧操作的重放”还是“这是一个新意图”。本例的键不带可验证的有效期，因此：

- 窗口内，保留足以识别该键的记录（作用域键、指纹、指向的 job）；
- 窗口外若仍要拒绝旧键，就必须继续保留一条 tombstone (墓碑)：只留键与指纹，不留结果；
- 合同要写明窗口外的重放会得到什么，调用方不能把过期的旧操作当新请求重做。

本例的具体数字（结果 7 天、job 与幂等映射 14 天）和 `result_expired` 的处理见[状态、取消、结果与保留期契约](#%E7%8A%B6%E6%80%81%E3%80%81%E5%8F%96%E6%B6%88%E3%80%81%E7%BB%93%E6%9E%9C%E4%B8%8E%E4%BF%9D%E7%95%99%E6%9C%9F%E6%80%8E%E6%A0%B7%E7%BA%A6%E5%AE%9A%EF%BC%9F)。

### 远端副作用超时后，什么时候可以重发？

本地数据库事务只管本库。若操作还要调用外部系统，例如付款、发通知或写另一家的 API，远端效果不在事务里：本地回滚撤不回远端，超时也不会自动撤销远端已经发生的效果。

transactional outbox (事务发件箱，下文 outbox) 能做的是让“本地结果”和“将来必须发出的指令”一起提交，并让 relay (中继) 在崩溃后重发（见[下一章](#41.%20%E8%80%97%E6%97%B6%E4%BB%BB%E5%8A%A1%E6%80%8E%E6%A0%B7%E6%8C%81%E4%B9%85%E5%8F%97%E7%90%86%EF%BC%8C%E5%94%A4%E9%86%92%E6%B6%88%E6%81%AF%E6%80%8E%E6%A0%B7%E8%A1%A5%E6%8A%95%EF%BC%9F)）。它保证指令不丢，但会重复，不会替远端去重。避免重复付款，仍要靠远端按稳定的操作键去重；对账能发现重复，却不能阻止重复。

**远端操作键怎样构造。** 如果导出完成后还要通知另一个服务，通知就需要自己的稳定身份。用全局唯一的 job ID 加操作类型和版本，得到 `job-demo-731:report-ready:v1`。客户端给的 `export-demo-415` 只在 `(acct-17, user-17)` 内唯一。通知重发时沿用原操作键和原请求内容，远端按键和内容摘要判重。远端的查询能力与去重期限决定下面能采取哪些动作。

远端调用超时后，重放要看每个副本实际到达并由远端裁决时是否仍受保护。

| 查证结果 | 处理 |
| --- | --- |
| 按原操作键查询，远端确认已完成 | 在本地持久记录完成，停止重发 |
| 结果仍未知（包括暂时无法查询），且能证实原请求、本次重放和其他仍可能提交的副本各自都受远端的同键同摘要去重保护，或会在保护窗口外被远端拒绝 | 沿用原键、原请求内容重放，并继续对账 |
| 结果仍未知，且上述重放条件有一项不成立或无法证实 | 保持“未知”，沿原操作只读对账，必要时转人工 |

本地的重试窗口不会延长远端的去重期限。即使发送时键仍有效，也要算上在途请求和远端仍在执行的副本。

> [!info] 应用实例：AI 运行里的退款
> 等待支付方回执超时后，运行进入 `effect_unknown`，沿原退款操作只读对账。只有当前仍获准发送、且远端满足上表的去重条件时才重放，见[退款同键重放的前提和 Stripe 实例](../../ai-engineering/runs/external-writes-and-reconciliation.md#%E5%90%8C%E9%94%AE%E9%87%8D%E6%94%BE%E8%A6%81%E6%BB%A1%E8%B6%B3%E5%93%AA%E4%BA%9B%E5%89%8D%E6%8F%90%EF%BC%9F)。

### 重试要等多久、最多试几次？

在约定的去重窗口里，原键和原参数可以安全地找回同一项导出。每次请求仍要消耗 API 和下游容量。重试前先回答两件事。

1. **失败可能自己恢复吗？** 参数校验失败、同键异参冲突、无权访问，原样再发一百次也不会成功，应该修正请求或停止。超时、连接中断、`503`、`429` 才可能随时间恢复。
2. **这次重放安全吗？** 只有带原幂等键、原参数的写请求，或本身幂等的方法，才可以重放。

若失败后一律等 100 ms，同一批超时的调用方仍会在同一时刻重来。仅用 exponential backoff (指数退避) 拉长等待，会拉开各轮突发，轮内仍可能扎堆。这里给退避设上限，再加 full jitter (全抖动)，让客户端在区间内各自抽取等待时长。一次尝试的时刻因此不再固定，调用方仍要检查总预算。只有一个受控调用方、且失败和重试不会与其他流量同步时，固定间隔可能已够用。

~~~text
cap(n)  = min(max_delay, base_delay × 2^n)      n 从 0 开始，第一次失败后 n = 0
wait(n) = 在 [0, cap(n)] 上均匀随机取值
~~~

设 `base_delay = 100 ms`、`max_delay = 800 ms`，前三次退避的区间依次是 0–100 ms、0–200 ms、0–400 ms，之后封顶在 0–800 ms。这些数是服务策略，不是通用常数。

次数和时间还要受两条约束：

- **剩余 deadline。** 只有剩余时间装得下“这次等待 + 下一次调用 + 处理和回包”，才发起重试；否则停下，把结果保留为未知。“最多 3 次尝试”包括首次调用，所以最多只有两次退避。
- **`Retry-After`。** 服务明确要求等待时（`503` 或 `429` 响应携带 `Retry-After`），按接口契约尊重这个等待，不能用自己算出的更短退避绕过它；等待若超出剩余 deadline，就直接停下。

> [!example] 2 秒截止时间下的重试复盘
> 客户端总截止时间 2 s，最多 3 次尝试。第一次调用用了 1.2 s 后超时，剩余 0.8 s。
>
> - 这是第一次失败，`n = 0`，等待上限 `min(800, 100 × 2⁰) = 100 ms`。
> - 本例为下一次调用预留至少 700 ms，处理与回包再留 50 ms，所以能用于等待的时间最多是 `800 − 700 − 50 = 50 ms`。
> - 全抖动抽到 80 ms（落在 0–100 ms 内，本身合法），总需求 `80 + 700 + 50 = 830 ms`，比剩余预算多 30 ms。
>
> 这轮预算用完，客户端暂时保留“结果未知”。日后如果有一轮新的查询预算，有状态地址就查 job。仍没有地址时，且还在去重窗口内，就用原 `export-demo-415` 重放。700 ms 是本例选定的最小调用预算，实际值要按时延目标和观测数据设定。

![剩余预算 800 毫秒，计划等待 80 毫秒、调用 700 毫秒、处理返回 50 毫秒，共 830 毫秒，超出 30 毫秒](../../engineering-foundations/services/resources/api-retry-deadline-budget.svg)

客户端停止等待之后，尚未查证的写入仍是未知结果，不能自动改记为“失败且未生效”。

### 为什么只能让一层重试？

重试会在调用链上逐层相乘。设一条串行调用链上有 5 层调用者，每层对下一层都“最多尝试 3 次，全部失败才向上报错”。最上层发出一次请求，它下面一层最多收到 3 次，再下一层最多 `3² = 9` 次，依此类推，5 层调用者之下最深的那个服务最多收到 `3⁵ = 243` 次。这是最深层单独承受的次数，不是整条链所有调用的总和。下游刚开始变慢时，这种放大正好把它彻底压垮。

所以通常只让一层负责重试：选**最了解端到端 deadline 和幂等性**的那一层（往往是最外层的客户端或网关），其余各层把失败明确地交上去，不再自行重试。

### 取消在这里意味着什么？

deadline 用完时，调用方停止等待。支持协作式 cancellation (取消) 的调用链还会把停止请求传给下游，由下游在安全检查点释放资源。若要知道写入是否已经发生，仍要查持久状态。线程和异步调用怎样传递取消，见[一份工作该交给进程、线程还是异步 I/O](#14.%20%E4%B8%80%E4%BB%BD%E5%B7%A5%E4%BD%9C%E8%AF%A5%E4%BA%A4%E7%BB%99%E8%BF%9B%E7%A8%8B%E3%80%81%E7%BA%BF%E7%A8%8B%E8%BF%98%E6%98%AF%E5%BC%82%E6%AD%A5%20I/O%EF%BC%9F)。

对已经受理的导出 job，浏览器断线只结束这一次连接。要停止 `job-demo-731`，客户端必须对已知地址发 `DELETE`，而服务端怎样处理“取消和 worker 领取同时发生”，见[任务失败、被取消或 worker 失联后怎样收尾](#46.%20%E4%BB%BB%E5%8A%A1%E5%A4%B1%E8%B4%A5%E3%80%81%E8%A2%AB%E5%8F%96%E6%B6%88%E6%88%96%20worker%20%E5%A4%B1%E8%81%94%E5%90%8E%EF%BC%8C%E6%80%8E%E6%A0%B7%E6%94%B6%E5%B0%BE%E8%80%8C%E4%B8%8D%E9%87%8D%E5%A4%8D%E4%B9%9F%E4%B8%8D%E7%95%99%E5%AD%A4%E5%84%BF%EF%BC%9F)。尚未受理的请求内工作（例如直接流式返回的小 CSV）则可以在断线后结束。

### 本章产出与下一步

调用方现在能用 `export-demo-415` 找回 `job-demo-731`。如果 API 刚回完 `202` 就重启，服务也得能认出这个任务，还得记得派人处理。下一章从发出受理响应之前的一笔数据库事务讲起。见[耗时任务怎样持久受理，唤醒消息怎样补投？](#41.%20%E8%80%97%E6%97%B6%E4%BB%BB%E5%8A%A1%E6%80%8E%E6%A0%B7%E6%8C%81%E4%B9%85%E5%8F%97%E7%90%86%EF%BC%8C%E5%94%A4%E9%86%92%E6%B6%88%E6%81%AF%E6%80%8E%E6%A0%B7%E8%A1%A5%E6%8A%95%EF%BC%9F)。

> [!info]- 来源
> - 幂等方法的定义（重复请求的预期服务端效果与一次相同）、`202 Accepted` 的语义、`Retry-After`：[IETF RFC 9110](https://www.rfc-editor.org/rfc/rfc9110.html)，§9.2.2、§15.3.3、§10.2.3，2022-06，核对于 2026-11-11。幂等键的作用域、指纹、当前状态重放与保留期是本例的应用合同，不是 RFC 规定。
> - 副作用、超时、重试安全与客户端请求令牌：[AWS Builders’ Library, Making retries safe with idempotent APIs](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/)，核对于 2026-11-11。
> - timeout、带上限的退避与多层重试的放大：[AWS Builder Center, Timeouts, retries, and backoff with jitter](https://builder.aws.com/content/3EumjoZascWd1oZiEgL8ORlv3qE/timeouts-retries-and-backoff-with-jitter)，原文 2019-12-05，核对于 2026-11-11；[Google SRE Book, Addressing Cascading Failures — Retries](https://sre.google/sre-book/addressing-cascading-failures/#retries)，2016。
> - 无抖动退避产生集中重试、full jitter 的均匀等待区间及对照：[AWS Architecture Blog, Exponential Backoff and Jitter](https://aws.amazon.com/blogs/architecture/exponential-backoff-and-jitter/)，2015-03-04（2023 年补充 SDK 说明），Adding Backoff、Adding Jitter。对照来自竞争同一条记录的 OCC 模拟，线上收益取决于真实负载和故障。
> - deadline 向下游传播与协作式取消：[gRPC Deadlines](https://grpc.io/docs/guides/deadlines/)，核对于 2026-11-11；具体行为取决于各 API。
> - 远端副作用的操作键与“查询确认 / 同键重试 / 人工对账”决策：属于工程推论（outbox 不替远端去重，远端须按同键同摘要去重）；远端是否提供按键查询和去重期限，以各提供方的契约为准。
## 41. 耗时任务怎样持久受理，唤醒消息怎样补投？

上一章从调用方一侧看导出请求：202 丢了，用 `export-demo-415` 重放就能取回 `job-demo-731`。本章换到服务一侧，回答什么工作值得做成后台 job，返回 `202 Accepted` 前要持久化什么，以及进程重启后怎样继续通知 worker (工作进程)。

### 这份工作需要做成后台 job 吗？

先问同步能不能做完。如果一次有界读取能稳定地在调用方 deadline (截止时间) 和尾延迟目标内完成，同步接口只需校验、读取、返回 CSV，不需要状态表、队列、重试和结果清理。只有出现下面任一情况，持久 job 才值得它带来的复杂度：

- 工作可能超出单个请求的时间预算；
- 浏览器断线后工作仍须继续，之后还要能查进度、拿结果；
- 工作需要和 API 进程的执行资源隔离，不能占着处理 HTTP 请求的线程和连接。

还有一条中间路线：在请求里直接流式返回 CSV。它和持久 job 是两种生命周期：

| | 请求内流式响应 | 持久 job |
| --- | --- | --- |
| 资源占用 | 正文发完之前一直占着连接、游标和处理资源 | API 只占受理事务那一小段；执行资源归 worker |
| 断线之后 | 已做的读取作废，不留下可查询的结果 | job 继续，之后可查状态、下载结果 |
| 谁让上游慢下来 | 请求自己的 deadline 和流背压 | 受理前的准入检查（见[容量章](#47.%20%E4%B8%80%E6%9D%A1%E5%BC%82%E6%AD%A5%E7%AE%A1%E7%BA%BF%E8%83%BD%E6%8E%A5%E5%A4%9A%E5%B0%91%E5%B7%A5%E4%BD%9C%EF%BC%8C%E8%B6%85%E5%87%BA%E6%97%B6%E5%9C%A8%E5%93%AA%E9%87%8C%E6%8B%92%E7%BB%9D%EF%BC%9F)） |
| 适合 | 小而快、可以整份重来的结果 | 慢、大、必须可恢复的结果 |

流式响应的资源何时释放（例如 FastAPI 的 `yield` 依赖要覆盖整个正文发送），见[异步 FastAPI 接口为什么仍会阻塞](#18.%20%E5%BC%82%E6%AD%A5%20FastAPI%20%E6%8E%A5%E5%8F%A3%E4%B8%BA%E4%BB%80%E4%B9%88%E4%BB%8D%E4%BC%9A%E9%98%BB%E5%A1%9E%EF%BC%8C%E5%8F%96%E6%B6%88%E5%92%8C%E8%B5%84%E6%BA%90%E5%8F%88%E6%80%8E%E6%A0%B7%E6%94%B6%E5%B0%BE%EF%BC%9F)；背压怎样逐段传回源头，见[流怎样把“慢下来”传回源头](#20.%20%E6%B5%81%E6%80%8E%E6%A0%B7%E6%8A%8A%E2%80%9C%E6%85%A2%E4%B8%8B%E6%9D%A5%E2%80%9D%E9%80%90%E6%AE%B5%E4%BC%A0%E5%9B%9E%E6%BA%90%E5%A4%B4%EF%BC%8C%E4%B8%AD%E9%80%94%E5%A4%B1%E8%B4%A5%E5%8F%88%E7%95%99%E4%B8%8B%E4%BB%80%E4%B9%88%EF%BC%9F)。

任务的进度、输入和结果保存在数据库里，重连的用户可以按 job ID 查询。队列只送唤醒消息，生成能力仍取决于 worker 和下游资源。

### 201 和 202 承诺的是不同的事

创建命名视图 `Weekly` 时，`201 Created` 的 `Location` 指向已经保存好的新视图。资源已创建和所有后续工作完成是两个时间点。即使新资源有字段 `status: "queued"`，`201` 说的也仍是这个资源已经创建。见[API 契约的视图示例](#%E5%A5%91%E7%BA%A6%E7%BA%A6%E5%AE%9A%E4%BB%80%E4%B9%88)。

本例的 `POST /v1/accounts/acct-17/reports` 受理的是一次导出请求。`202 Accepted` 表示服务接受了待处理的工作，最终可能失败。响应里的 `Location` 指向 job 的状态地址。用户稍后沿这个地址查状态，成功之后才有 CSV 下载地址可用。

### 受理之前要检查什么？

API 先确认自己的输入够不够建立一条可执行的任务。`acct-17` 来自路径，报表 42 和时间范围来自正文，需要分阶段核对。任何一项不通过，就在创建 job 之前拒绝。请求错误的检查顺序见[API 契约章](#%E5%A4%9A%E4%B8%AA%E9%94%99%E8%AF%AF%E5%90%8C%E6%97%B6%E6%88%90%E7%AB%8B%E6%97%B6%E5%85%88%E6%8A%A5%E5%93%AA%E4%B8%AA)。

1. **认证与授权。** 认出当前主体并查他在 `acct-17` 的成员关系。解析到 `reportId` 后，再核对该主体对报表 42 的 `report:export`。授权的完整步骤见[服务怎样逐次确认主体能做这个动作](#36.%20%E6%9C%8D%E5%8A%A1%E6%80%8E%E6%A0%B7%E9%80%90%E6%AC%A1%E7%A1%AE%E8%AE%A4%E8%BF%99%E4%B8%AA%E4%B8%BB%E4%BD%93%E8%83%BD%E5%AF%B9%E8%BF%99%E4%BB%BD%E8%B5%84%E6%BA%90%E5%81%9A%E8%BF%99%E4%B8%AA%E5%8A%A8%E4%BD%9C%EF%BC%9F)。
2. **范围与上限。** 时间范围、格式、预计页数。本例每个 job 最多读 12 页；如果从参数就能判断会超过 12 页，在受理前拒绝。
3. **参数规范化。** 把影响执行的参数整理成规范形式（例如统一期间写法、去掉无关字段），再据此计算请求指纹。指纹只用于比较“是不是同一个意图”，worker 执行所需的参数另存在 job 行里。

执行期还有两条边界在这里一并约定：读到第 12 页仍未读完，worker 提交一个明确的失败，而不是无限分页；页数上限管不住单次 I/O 的无限等待，所以每页读取和对象上传各自要有强制执行的 deadline。

### 202 之前必须提交什么？

把后台函数放进 API 进程的内存队列也能很快返回 `202`，但进程一重启，用户拿着状态地址也查不到任务。只把任务存进数据库仍有缺口，API 可能刚提交就崩溃，来不及通知 worker。因此这笔事务既要存 job，也要在 transactional outbox (事务发件箱) 留一条可恢复的唤醒记录。同时要为新工作占一个等待槽，限制已经受理、尚未领取的任务轮次。三项一起落定，API 才能回应 `202`。

受理事务按顺序做四件事：

~~~text
BEGIN
  1. 插入 job 身份：(account_id, principal_id, idempotency_key) 唯一，附请求指纹
     → 唯一约束说这不是新意图：回滚，新事务读胜者（同指纹返回原 job，异指纹报冲突）
  2. 只有新意图才继续：锁定全管线共享的额度行，扣 1 枚速率令牌、占 1 个等待槽
     → 令牌或等待槽不足：回滚，在 202 之前拒绝（429 / 503）
  3. 补齐 job：规范化参数、status = 'queued'、attempt = 0、available_at = 数据库当前时间
  4. 插入 outbox 意图：新的 intent_id、job_id、state = 'pending'
COMMIT  → 只有收到提交成功，才返回 202 + Location: /v1/jobs/job-demo-731
~~~

三处细节分别由别的章节负责：

- 第 1 步的唯一裁决和“败方整笔回滚、新事务回查”，是主线三的结论，见[两个请求争夺最后一件库存时怎样只预留一次](#22.%20%E4%B8%A4%E4%B8%AA%E8%AF%B7%E6%B1%82%E4%BA%89%E5%A4%BA%E6%9C%80%E5%90%8E%E4%B8%80%E4%BB%B6%E5%BA%93%E5%AD%98%E6%97%B6%EF%BC%8C%E6%80%8E%E6%A0%B7%E4%BF%9D%E8%AF%81%E5%8F%AA%E9%A2%84%E7%95%99%E4%B8%80%E6%AC%A1%EF%BC%9F)。同键重放不创建第二个 job，也不再扣令牌、不再占槽。
- 第 2 步为什么必须是一条共享的额度行，以及 429 与 503 怎样区分，见[一条异步管线能接多少工作](#47.%20%E4%B8%80%E6%9D%A1%E5%BC%82%E6%AD%A5%E7%AE%A1%E7%BA%BF%E8%83%BD%E6%8E%A5%E5%A4%9A%E5%B0%91%E5%B7%A5%E4%BD%9C%EF%BC%8C%E8%B6%85%E5%87%BA%E6%97%B6%E5%9C%A8%E5%93%AA%E9%87%8C%E6%8B%92%E7%BB%9D%EF%BC%9F)。
- 如果 `COMMIT` 发出后没收到结果，API 不能假定成功，也不能宣称失败；客户端用原幂等键重放即可，唯一键会把重放和可能已提交的记录对应起来（见[上一章](#40.%20%E5%86%99%E8%AF%B7%E6%B1%82%E8%B6%85%E6%97%B6%E5%90%8E%EF%BC%8C%E6%80%8E%E6%A0%B7%E6%9F%A5%E6%B8%85%E7%BB%93%E6%9E%9C%E5%B9%B6%E5%AE%89%E5%85%A8%E9%87%8D%E8%AF%95%EF%BC%9F)）。

![新请求经过认证、授权和范围限制后，在 job、outbox 与等待槽同事务提交后才返回 202](../../engineering-foundations/services/resources/system-design-admission.svg)

图里只画了首次受理成功的路径。受理成功后的响应：

~~~http
HTTP/1.1 202 Accepted
Location: /v1/jobs/job-demo-731
Content-Type: application/json

{"jobId":"job-demo-731","status":"queued","cancelRequested":false,"statusUrl":"/v1/jobs/job-demo-731"}
~~~

### 数据库和消息代理之间的缺口怎样补上？

若只有本服务的 worker、数据库也承受得住轮询，可以[直接从 job 表领取](#%E5%8F%98%E4%BD%93%EF%BC%9A%E7%9B%B4%E6%8E%A5%E6%8A%8A%20SQL%20%E8%A1%A8%E5%BD%93%E9%98%9F%E5%88%97)。本例另用 message broker (消息代理，下文 broker) 分发唤醒消息，让 worker 不必靠频繁查表发现工作。加了 broker 后，数据库提交与发布成为两次独立操作。只在 API 里依次做这两件事，就会留下 dual write (双写) 缺口。

| 顺序 | 中途崩溃的后果 |
| --- | --- |
| 先提交 job，再直接发消息 | 进程在两步之间崩溃，数据库留下 job，却没有可重试的通知记录 |
| 先发消息，再提交 job | 事务回滚后，消息指向一个不存在的 job |

outbox 沿用数据库受理和 broker 投递，在受理事务的第 4 步多存一条待发意图。独立的 relay (中继) 要扫描这些记录，发布后再回写状态。

有了持久意图，中继重启后可以继续投递。最终发出仍要靠中继持续重试和 broker 恢复接收。若中继在 broker 已接收、自己还没回写状态时崩溃，也可能把同一意图再发一次。所以：

- **消息会重复。** worker 必须依据数据库里的 job 状态做条件领取来去重，不能假设每条消息只投递一次（见[下一章](#43.%20%E6%80%8E%E6%A0%B7%E9%A2%86%E5%8F%96%E4%BB%BB%E5%8A%A1%EF%BC%8C%E5%B9%B6%E9%98%B2%E6%AD%A2%E6%97%A7%20worker%20%E6%94%B9%E5%86%99%E6%8C%81%E4%B9%85%E7%8A%B6%E6%80%81%EF%BC%9F)）。
- **发布成功不代表已处理。** relay 只有按所选 broker 的契约核实发布结果、路由和持久性之后，才把意图标为已发布；即使如此，这也只说明 broker 收下了消息，不说明 worker 收到、处理或完成。三种确认各证明什么，见[发布确认、消费者确认和业务完成各证明什么](#44.%20%E5%8F%91%E5%B8%83%E7%A1%AE%E8%AE%A4%E3%80%81%E6%B6%88%E8%B4%B9%E8%80%85%E7%A1%AE%E8%AE%A4%E5%92%8C%E4%B8%9A%E5%8A%A1%E5%AE%8C%E6%88%90%E5%90%84%E8%AF%81%E6%98%8E%E4%BB%80%E4%B9%88%EF%BC%9F)。
- **消息只带稳定的 job ID。** 不把原始请求正文或敏感筛选条件塞进消息；worker 需要的规范化参数在 job 行里，worker 拿到 ID 后去数据库读。

outbox 只保证本地意图不丢。它不替远端系统去重：如果 worker 之后还要调用外部服务，重复与未知结果的处理见[远端副作用的决策表](#%E8%BF%9C%E7%AB%AF%E5%89%AF%E4%BD%9C%E7%94%A8%E8%B6%85%E6%97%B6%E5%90%8E%EF%BC%8C%E4%BB%80%E4%B9%88%E6%97%B6%E5%80%99%E5%8F%AF%E4%BB%A5%E9%87%8D%E5%8F%91%EF%BC%9F)。

### job 状态机与 outbox 各有自己的生命周期

刚受理时，`job-demo-731` 是 `queued`，还没有启动任何 attempt (执行尝试)。worker 领取后编号从 0 变为 1，任务进入 `running`。下面的图沿 job 行追踪领取、重排和三个终态。箭头上写着同一次事务完成的配套修改。比如从 `queued` 到 `running`，数据库里的等待槽就在领取时归还。

~~~mermaid
stateDiagram-v2
    [*] --> queued : API 受理事务提交<br/>占等待槽，插入 pending 意图
    queued --> running : worker 条件领取<br/>attempt + 1，写租约，归还等待槽
    running --> queued : worker 重试或恢复器重排<br/>预留等待槽，新 available_at，新 outbox 意图
    queued --> cancelled : API 取消<br/>归还等待槽（只还一次）
    running --> cancelled : 已有 cancel_requested<br/>由当前 attempt 或恢复器提交
    running --> failed : 不可重试错误、attempt 用尽或重排无槽<br/>authorization_revoked / attempts_exhausted / capacity_exhausted
    running --> succeeded : 当前 attempt 条件提交<br/>结果引用 + report.ready 意图同事务
    note right of running
        cancel_requested 是 running 上的标志，不是状态
    end note
~~~

每条边都是一次条件写入：条件里带着写入者看到的状态，离开 `running` 的边还带 attempt，后到者更新零行。领取的条件与栅栏见[下一章](#43.%20%E6%80%8E%E6%A0%B7%E9%A2%86%E5%8F%96%E4%BB%BB%E5%8A%A1%EF%BC%8C%E5%B9%B6%E9%98%B2%E6%AD%A2%E6%97%A7%20worker%20%E6%94%B9%E5%86%99%E6%8C%81%E4%B9%85%E7%8A%B6%E6%80%81%EF%BC%9F)，重排、取消与恢复器的判断顺序见[收尾一章](#46.%20%E4%BB%BB%E5%8A%A1%E5%A4%B1%E8%B4%A5%E3%80%81%E8%A2%AB%E5%8F%96%E6%B6%88%E6%88%96%20worker%20%E5%A4%B1%E8%81%94%E5%90%8E%EF%BC%8C%E6%80%8E%E6%A0%B7%E6%94%B6%E5%B0%BE%E8%80%8C%E4%B8%8D%E9%87%8D%E5%A4%8D%E4%B9%9F%E4%B8%8D%E7%95%99%E5%AD%A4%E5%84%BF%EF%BC%9F)。各状态在行上留下的事实：

| 状态 | 持久字段与对外表现 |
| --- | --- |
| `queued` | 持有一个等待槽；`available_at` 到了才能领取。唤醒消息此刻可能还在 outbox 里，也可能已进入 broker |
| `running` | 等待槽已归还；当前 attempt (执行尝试) 编号和 lease (租约) 到期时间已写入 |
| `succeeded` | 当前 attempt 的私有结果对象引用 |
| `failed` | 有限错误码，如 `authorization_revoked`、`attempts_exhausted`、`capacity_exhausted` |
| `cancelled` | 不暴露结果对象 |

另外几条不变的规则：

- 每个 job 最多 3 次 attempt，包含首次领取，即最多两次重试。这个上限在受理时写进 job 行（`max_attempts = 3`），之后改部署配置不能悄悄改变已有 job 的上限。
- job 行至少保存：job ID、账户与原请求主体、`report_id`、规范化参数、请求指纹与幂等键、创建时间、`max_attempts`、当前 attempt、租约到期时间、`available_at`、是否持有等待槽、`cancel_requested`、终态与成功时间、结果到期时间、私有结果引用、有限错误码。
- 所有时间判断用数据库时钟。首次受理时 `available_at` 取数据库当前时间；延迟重试时保存退避到期的时刻。relay 和 worker 用同一个时间基准，不各自看本地时钟。

上一张图跟踪 job。下面只跟踪每一轮排队产生的唤醒意图。假如 `job-demo-731` 的第一次唤醒已经发布，relay 等回执时它被 worker 领走并重排。若重排只是把同一行改回 `pending`，上一轮迟到的回执就可能把这轮也标成已发。所以新排队轮次沿用同一个 job ID，另插一个带新 `intent_id` 的意图。成功时的 `report.ready` 是另一条意图，供通知方对外告知结果就绪。

~~~mermaid
stateDiagram-v2
    direction LR
    [*] --> pending : 首次受理或每次重排<br/>插入新的 intent_id
    pending --> published : relay 核实发布结果后<br/>以 intent_id 和 pending 为条件回写
    published --> [*] : 过了审计与排障保留期<br/>按策略删除
~~~

relay 的回写语句：

~~~sql
UPDATE report_outbox
SET state = 'published', published_at = clock_timestamp()
WHERE intent_id = :intent_id AND state = 'pending';
~~~

这样，上一轮意图迟到的发布回执只会改它自己那一行，不会把新一轮的意图误标为已发布。[栅栏挡住旧 worker](#%E6%A0%85%E6%A0%8F%EF%BC%9A%E6%80%8E%E6%A0%B7%E6%8C%A1%E4%BD%8F%E9%86%92%E6%9D%A5%E7%9A%84%E6%97%A7%20worker%EF%BC%9F)时，也靠数据库的提交条件识别迟到的写入。

清理也按各自的生命周期：未发布的意图必须保留，不能和结果对象用同一个删除条件。

### 状态、取消、结果与保留期怎样约定？

调用方之后通过三个端点和 job 打交道，每个端点都按当前调用者重新授权：

- `GET /v1/jobs/job-demo-731`：返回持久状态和有限错误码。
- `DELETE /v1/jobs/job-demo-731`：表达“请求停止”，不代表计算已经停止。运行中的 job 可以继续显示 `running`，同时带 `cancelRequested: true`。取消和领取、和成功提交怎样竞争，见[任务失败、被取消或 worker 失联后怎样收尾](#46.%20%E4%BB%BB%E5%8A%A1%E5%A4%B1%E8%B4%A5%E3%80%81%E8%A2%AB%E5%8F%96%E6%B6%88%E6%88%96%20worker%20%E5%A4%B1%E8%81%94%E5%90%8E%EF%BC%8C%E6%80%8E%E6%A0%B7%E6%94%B6%E5%B0%BE%E8%80%8C%E4%B8%8D%E9%87%8D%E5%A4%8D%E4%B9%9F%E4%B8%8D%E7%95%99%E5%AD%A4%E5%84%BF%EF%BC%9F)。
- `GET /v1/jobs/job-demo-731/result`：只有 `succeeded` 且结果仍在保留期内才允许下载。

保留期分两层，解决不同问题：

| 记录 | 本例保留期 | 计时起点 | 到期之后 |
| --- | --- | --- | --- |
| 结果对象 | 7 天 | 成功事务用数据库时钟写入 `succeeded_at`，同次写入 `result_expires_at = succeeded_at + 7 天`，提交后一同生效 | job 仍是 `succeeded`，下载端点返回 `result_expired`，同一幂等键仍指向原 job |
| job 行与最小幂等映射 | 14 天 | 每种终态都写 `terminal_at`，从这里起算 | 不再提供重放保证；若仍要拒绝这个旧键，只能保留一条墓碑 |

例如成功后第 8 天，客户端用原键重放仍能找到 `job-demo-731`。状态是 `succeeded`，下载端点会回 `result_expired`。留出这段时间是为了让调用方在文件删除后仍能辨认原操作。到 14 天的保留期结束后，按重放窗口外的约定处理。见[去重要覆盖多长时间](#%E5%8E%BB%E9%87%8D%E8%A6%81%E8%A6%86%E7%9B%96%E5%A4%9A%E9%95%BF%E6%97%B6%E9%97%B4%EF%BC%9F)。

最后一条容易漏掉：job 的 `status` 和 `attempt` 只描述执行过程。如果产品要告诉用户“这份报表是截至哪个时点的数据”，就要另存数据水位或快照语义作为结果元数据；给查询加一个时间过滤，并不能保证 12 页分页读取都来自同一个快照（见[怎样无重复、无遗漏地分页读取一个还在变化的集合](#29.%20%E6%80%8E%E6%A0%B7%E6%97%A0%E9%87%8D%E5%A4%8D%E3%80%81%E6%97%A0%E9%81%97%E6%BC%8F%E5%9C%B0%E5%88%86%E9%A1%B5%E8%AF%BB%E5%8F%96%E4%B8%80%E4%B8%AA%E8%BF%98%E5%9C%A8%E5%8F%98%E5%8C%96%E7%9A%84%E9%9B%86%E5%90%88%EF%BC%9F)）。

### 本章产出与下一步

受理提交后，`job-demo-731` 带着一个等待槽和一条待发唤醒意图。relay 可以把只带 job ID 的消息发给 broker。多个 worker 收到它时，由谁把 `queued` 推成 `running`，见[怎样领取任务，并防止旧 worker 改写持久状态？](#43.%20%E6%80%8E%E6%A0%B7%E9%A2%86%E5%8F%96%E4%BB%BB%E5%8A%A1%EF%BC%8C%E5%B9%B6%E9%98%B2%E6%AD%A2%E6%97%A7%20worker%20%E6%94%B9%E5%86%99%E6%8C%81%E4%B9%85%E7%8A%B6%E6%80%81%EF%BC%9F)。

目录里的下一篇先看下游服务收到 `report.ready` 通知的一次交接。它从 job 成功之后开始，处理的是 HTTP 回调的受理。见[webhook 支线](#42.%20%E6%94%B6%E5%88%B0%20webhook%20%E6%97%B6%EF%BC%8C%E6%80%8E%E6%A0%B7%E9%AA%8C%E8%AF%81%E6%9D%A5%E6%BA%90%E3%80%81%E8%AF%86%E5%88%AB%E9%87%8D%E5%A4%8D%E6%8A%95%E9%80%92%E5%B9%B6%E5%8F%AF%E9%9D%A0%E5%8F%97%E7%90%86%EF%BC%9F)。

> [!info]- 来源
> - `202 Accepted` 表示已接受处理但未完成、不承诺最终成功；`201 Created` 表示资源已创建并可用 `Location` 指向它：[IETF RFC 9110](https://www.rfc-editor.org/rfc/rfc9110.html)，§15.3.3、§15.3.2，2022-06，核对于 2026-11-12。“job、outbox 与等待槽同事务提交后才回 202”是本例比 HTTP 通用语义更强的应用合同。
> - 数据库提交与消息发布的双写缺口、重复消息与消费者幂等：[AWS Prescriptive Guidance, Transactional outbox pattern](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/transactional-outbox.html)，核对于 2026-11-12。
> - 唯一约束、并发插入与 `ON CONFLICT` 的行为：[PostgreSQL 18, Index Uniqueness Checks](https://www.postgresql.org/docs/18/index-unique-checks.html)、[INSERT](https://www.postgresql.org/docs/18/sql-insert.html)，核对于 2026-11-12；数据库侧的完整论证在主线三。
> - 请求内流式响应与持久 job 的生命周期对照，依据 FastAPI 对 `StreamingResponse` 与 request scope 依赖的实测（FastAPI 0.128.0、Starlette 0.47.2，2026-11-12）；细节在 runtime 主线。
## 42. 收到 webhook 时，怎样验证来源、识别重复投递并可靠受理？

如果一方只偶尔需要查看报表是否完成，定时查询状态接口更省事，也不用开放自己的接收端点。若多个系统都希望及时收到完成通知，缩短轮询间隔会让它们反复查询仍未变化的状态。webhook 保留原来的状态接口供查询和对账，把有变化时的通知改由发送方发起。双方要约定来源验证、重试和去重。

`job-demo-731` 成功时，报表服务会登记 `report.ready` 的待发意图，表示报表 42 的本次导出结果已就绪。本支线跟着报表服务用 webhook 把通知送给另一个系统。假设接收方已经记下事件，但 `202` 响应丢了。发送方会重发，接收方既要能确认来源，也要认出已经收过的同一个事件。合法重放可以得到受理回执，业务处理只登记一次。

下图沿接收方的 `POST /hooks/reports` 画出检查顺序和两种成功出口。`inbox` (收件箱) 是已受理事件的持久记录，和用于唤醒接收方 worker 的 outbox (事务发件箱) 一起提交。拒绝条件和各类故障回执在下文展开。

```mermaid
%%{init: {"flowchart": {"nodeSpacing": 26, "rankSpacing": 24, "padding": 8}}}%%
flowchart TD
    R["① 格式检查<br/>保留原始正文"]
    R --> G2["② 认证来源<br/>验签和签名时间"]
    G2 --> G3["③ 解析及授权<br/>确认可通知报表 42"]
    G3 --> G4["④ 核对投递期限"]
    G4 --> G5{"⑤ 插入收件记录<br/>本次是首次？"}
    G5 -->|已有记录| Old["读取已提交记录<br/>核对正文摘要"]
    G5 -->|本次首次| New["⑥ 写处理意图<br/>同事务提交两行"]
    Old -->|摘要一致| Repeat["202 重复受理"]
    New -->|确认提交| Accept["202 首次受理"]
```

> [!info] 本例约定与通用原则
> 本章定义一个只供教学的合成 HMAC 协议，不兼容 Stripe、GitHub 或任何 webhook 提供方。下面这些都是**本例约定**：请求头名称与签名输入格式、±300 秒的签名新鲜度窗口、`createdAt + 30 天`的投递期限、各验证结果对应的状态码、发送方最多 12 次自动发送和 15 分钟退避上限。所有域名、密钥和业务数据都是合成的。通用的原则是：验签与去重分开、先认证再查收件记录、持久提交后才确认受理、去重记录要比最后一份合法请求活得久、密钥轮换先兼容后切换。

### 验签和去重回答的是不同问题

- **签名验证**回答：请求是否来自持有共享密钥的一方，签名覆盖的字节有没有被改过。
- **持久去重**回答：这个逻辑事件是否已经受理过。

签名仍然新鲜时，抄回同一份有效请求也可以通过验签。要知道它是否已被受理，得到可信来源后还须查持久记录。从这一点就能看出，验签用的是请求字节和密钥，去重用的是来源和事件身份。

整条路径分三段，每段都需要稳定的标识、持久状态和处理重复的规则：

- **发送**：发送方在业务事务里写一条待投递事件（发送端 outbox），由 relay (中继) 发出请求；
- **受理**：接收方完整验证后，在同一个数据库事务里写入 `inbox` (收件箱) 行和处理用的 outbox 行，确认提交成功才返回 202；
- **处理。** 接收方提交后，自己的 worker 就可以领取工作。HTTP 响应走另一条路径，发送方有可能还没收到 `202`。领取和确认的机制见[领取与栅栏](#43.%20%E6%80%8E%E6%A0%B7%E9%A2%86%E5%8F%96%E4%BB%BB%E5%8A%A1%EF%BC%8C%E5%B9%B6%E9%98%B2%E6%AD%A2%E6%97%A7%20worker%20%E6%94%B9%E5%86%99%E6%8C%81%E4%B9%85%E7%8A%B6%E6%80%81%EF%BC%9F)和[队列确认](#44.%20%E5%8F%91%E5%B8%83%E7%A1%AE%E8%AE%A4%E3%80%81%E6%B6%88%E8%B4%B9%E8%80%85%E7%A1%AE%E8%AE%A4%E5%92%8C%E4%B8%9A%E5%8A%A1%E5%AE%8C%E6%88%90%E5%90%84%E8%AF%81%E6%98%8E%E4%BB%80%E4%B9%88%EF%BC%9F)。

### 一次通知怎样从发送端出发？

成功提交里的 `report.ready` 意图由 job ID 关联。在本支线的 webhook 部署中，发送端 outbox 还保存对外使用的 `eventId` 和已定稿的 UTF-8 正文字节。relay 读到提交后的正文，才为本次投递加上时间、尝试编号和签名。原来的 job ID 留在报表服务里用于追查对应的任务。

两种 ID 的分工：

- `eventId` 表示一次**逻辑事件**，所有重试保持不变；
- 每次新的**应用层**投递生成新的 `attemptId`、新的签名时间和新的签名；网络层重传同一个 HTTP 请求时，这组请求头原样保留。

正文是一行 JSON（代码块围栏不属于正文，结尾没有换行），恰好 108 个字节：

~~~json
{"eventId":"evt-report-42-ready-001","type":"report.ready","reportId":42,"createdAt":"2026-11-09T04:00:00Z"}
~~~

第一次应用层发送（签名时间 1794196800 即 `2026-11-09T04:00:00Z`）：

~~~http
POST /hooks/reports HTTP/1.1
Host: receiver.example.test
Content-Type: application/json
X-Webhook-Key-Id: demo-k2026-02
X-Webhook-Timestamp: 1794196800
X-Webhook-Event-Id: evt-report-42-ready-001
X-Webhook-Attempt-Id: att-001
X-Webhook-Signature: v1=00ddffad798719283b3f470bfdae27dafb1e4a9b3710cdc118e75a1657c29b6f
Content-Length: 108

{"eventId":"evt-report-42-ready-001","type":"report.ready","reportId":42,"createdAt":"2026-11-09T04:00:00Z"}
~~~

假设接收方已经提交了 `inbox` 和处理 outbox，但 202 响应丢了。发送方 10 分 1 秒后重新投递。`eventId` 和 108 个正文字节完全不变；这是一次新的应用层尝试，所以签名时间、`attemptId` 和签名都变了：

~~~http
POST /hooks/reports HTTP/1.1
Host: receiver.example.test
Content-Type: application/json
X-Webhook-Key-Id: demo-k2026-02
X-Webhook-Timestamp: 1794197401
X-Webhook-Event-Id: evt-report-42-ready-001
X-Webhook-Attempt-Id: att-002
X-Webhook-Signature: v1=f03542e0a28e53585db5107e10147457ae5cd8a71596dffd5dda16d06ccc650c
Content-Length: 108

{"eventId":"evt-report-42-ready-001","type":"report.ready","reportId":42,"createdAt":"2026-11-09T04:00:00Z"}
~~~

到 `2026-11-09T04:10:01Z`，`1794197401 − 1794196800 = 601` 秒，原请求的签名已超过接收方允许的 300 秒。新尝试 `att-002` 重新签名，此时签名时间与接收方的差为 0。正文的 `createdAt` 仍是发出第一笔通知时记录的时间，用来限制整个事件能投递多久。对接收方来说，同一来源发来的 `att-002` 若匹配已提交的事件和正文摘要，就回重复受理的 `202`。如果第一次未提交，则这次可以成为首次受理。

### 签名覆盖哪些字节，密钥管到哪里？

普通 HTTPS 已能保护这次传输，也能让发送方验证接收端。接收方仍要确认 POST 来自登记的发送来源，并能核对发件人签下的正文。两端约定共享密钥，用 HMAC 将一次尝试与正文绑定，代价是分发、保管和轮换这把密钥。若只是接收同一受信系统的通知，也可以沿用部署已有的双向身份认证和授权，再按业务需要做事件去重。

接收方用同一把密钥和收到的字节重算 Hash-based Message Authentication Code (基于哈希的消息认证码，HMAC)。公式里的 `LF` 是换行字节，`||` 表示把原始正文接在这些签名字段之后。双方须对字段的顺序、编码和分隔符完全一致。

~~~text
signingInput = UTF8("v1" + LF + keyId + LF + decimalTimestamp + LF + eventId + LF + attemptId + LF) || rawBody
signature    = lowercase_hex(HMAC-SHA-256(secret[keyId], signingInput))
~~~

所有文本字段都是 ASCII，字段之间是单个 LF 字节（0x0A），末尾一个 LF 后直接接原始正文。ID 只接受 1–128 个 `[A-Za-z0-9._-]` 字符；时间戳只接受没有前导零的十进制 Unix 秒。上面两个示例签名用演示密钥 `synthetic-demo-secret-never-use-outside-example` 算出，它不能用作真实凭据。

![签名输入由本次尝试的字段和原始正文组成；Content-Length 不参与 HMAC](../../engineering-foundations/services/resources/webhook-signature-input.svg)

HMAC (基于哈希的消息认证码) 用共享密钥证明完整性和“持钥者”身份。它不加密正文，也不提供不可否认性：任何一方持有密钥，都能算出有效签名。

**密钥的作用域。** 签名输入不含 HTTP 方法、Host 或路径，所以本例的密钥只能用于固定的 `POST /hooks/reports` 端点。下文用 `endpointId` 表示接收方由路由确定的端点，用 `sourceId` 表示注册表中登记的发送来源。一把密钥的授权作用域是 `(endpointId, sourceId)`：不同端点、不同来源或不同账户授权域，必须使用不同的密钥值。也可以在版本化的签名输入里加入受保护的目标字段，把签名额外绑定到请求目标，但这代替不了按来源和账户隔离密钥与业务权限。HTTPS 保护的是传输通道，同样代替不了事件级的验签、去重和业务授权。

### 先保留原始字节，确定请求格式

先在入口限制请求头和正文的大小，再保留实际收到的正文字节供验签。签名输入从 HTTP 定界完成后的正文开始取字节。如果 JSON 解析器先把对象读进去再序列化，空白和成员顺序都可能变化，导致签名对不上。由此有几条格式规则。

- **拒绝任何 `Content-Encoding`，而且要在代理或框架自动解压之前拒绝。** 不能改成“在压缩后的字节上验签”来接受编码请求。
- **网关和应用都不得规范化或重新序列化正文。**
- 本端点要求 `Content-Type: application/json`。
- **每个 `X-Webhook-*` 头在入口只能出现一次。** HTTP 允许接收方把同名字段行用逗号合并成一个值，所以应用看到“一个值”并不能证明原请求只有一行。入口要在合并之前拒绝重复，或可靠地拒绝合并后的值；重复、空值、语法错误或不支持的签名版本一律 400，避免不同代理和应用对同一请求解析出不同结果。
- 签名值必须是 64 个小写十六进制字符，解码成 32 字节后，用 constant-time comparison (常数时间比较) 与计算结果比较，避免比较耗时泄露前缀信息。

### 先认证来源，再查收件记录

接收方先由固定路由确定 `endpointId`。这时来源还没有经过验证，所以密钥注册表必须**只凭 `(endpointId, keyId)` 就唯一查到一条记录**（例如唯一约束 `UNIQUE(endpoint_id, key_id)`），不能指望验签之后再用来源去区分。请求里的 `keyId` 尚不可信，只用作查找键。

只有当前可用的密钥才参与计算；未知、未生效、已撤销的键统一返回 401。接收方用收到的受保护字段和原始正文重算 HMAC，常数时间比较，并检查签名时间落在自己时钟的 ±300 秒内。**这些全部通过之后**，才信任所选注册记录里的 `sourceId`；不能从未经验证的请求头或正文里直接取来源。轮换时新旧 `keyId` 都映射到同一个稳定的 `sourceId`。撤销以接收方当前生效的注册表为准：签名时间即使早于撤销时间，撤销之后也不再接受。

认证失败必须在查询 `inbox` **之前**就拒绝。否则攻击者可以拿猜来的 `eventId` 探测某个事件是否存在。

### 再做业务授权，检查载荷与投递期限

认证通过后才解析 JSON 并做业务授权。本例只接受指定 `sourceId` 发来的 `report.ready`，且只允许通知 `reportId` 42；请求头和正文里的 `eventId` 必须相同；字段类型、必需字段、UTC 格式的 `createdAt` 都要通过。来源身份有效、但类型或资源未获授权的事件返回 403，不写 `inbox`。

**严格 JSON。** 解析器要拒绝重复的成员名并返回 400。HMAC 保证收到的字节没被改动，却不保证不同的 JSON 解析器对两个 `reportId` 取同一个值。接收端和之后的处理 worker 必须共享同一条严格解析规则，worker 不能用更宽松的解析器从原始正文得出不同的授权对象。签名格式版本 `v1` 也不是载荷的结构版本。

**固定投递期限。** ±300 秒只限制单次尝试的新鲜度，挡不住发送方无限期地用新签名重试同一个事件。所以本例再给每个事件一个固定期限：`createdAt` 在发送端 outbox 首次提交时写定，此后整份正文不变；任何新尝试的签名时间都必须**严格早于** `createdAt + 30 天`。示例的 `createdAt` 是 `2026-11-09T04:00:00Z`，记固定截止点为 D = `2026-12-09T04:00:00Z`，签名时间恰好等于 D 也算过期。认证、新鲜度、载荷和业务授权都通过后，若签名时间达到或超过 D，返回 410，不写 `inbox`。截止前一秒签发的请求，同样要在 ±300 秒内到达。

### 每种验证结果怎样回应？

开头的图追踪通过检查后怎样得到 `202`。遇到失败时，要区分请求在哪一步被挡下，以及受理事务是否已知提交。

- 格式或 JSON 校验失败回 `400`。没有可接受的 `Content-Type` 回 `415`。验签或签名时间失败回统一的 `401`。来源有效但无权通知时回 `403`，超过事件投递期限回 `410`。这五种结果都在写 `inbox` 之前返回。
- **两种 202** 都以已提交的行为准：重复受理只对照已有行，不新增处理意图；首次受理时 `inbox` 与处理意图都已持久化，worker 可能早于响应就开始。
- **409** 写受限的冲突审计或隔离记录，并告警。
- **`503` 有三种落点。** 冲突后查不到墓碑时停首次受理并告警。数据库明确确认未提交时，这次尝试没写入两行。`COMMIT` 结果未知时，要等原事件重试或回查才能确认是否已提交。

401 要带适用于目标资源的 `WWW-Authenticate` challenge。这里的 `Webhook-HMAC` 是本例私有的认证方案：HTTP 只提供 challenge/response 的框架，并没有定义它；凭据放在自定义的 `X-Webhook-*` 头里，challenge 也不会让它们变成标准的 HTTP 认证凭据。公开互操作的实现要发布完整的方案规范，并按 RFC 9110 的认证方案注册程序处理。因为 HTTP 的缓存规则认不出这些自定义凭据头，本端点对所有响应都设 `Cache-Control: no-store`。认证失败的正文统一，不透露 `keyId` 是否存在或比较细节：

~~~http
HTTP/1.1 401 Unauthorized
WWW-Authenticate: Webhook-HMAC realm="report-webhooks"
Cache-Control: no-store
Content-Type: application/problem+json

{"type":"https://receiver.example.test/problems/invalid-webhook-authentication","title":"Webhook authentication failed","status":401}
~~~

错误正文使用 Problem Details 格式（`application/problem+json`）：`type` 用稳定、不含敏感数据的 URI，堆栈、密钥查找细节、用户数据和可被枚举的攻击线索都不进入响应。这种机器可判定的错误契约的完整讲解见[怎样让调用方可靠地判断 API 的成功、失败和变化](#37.%20%E6%80%8E%E6%A0%B7%E8%AE%A9%E8%B0%83%E7%94%A8%E6%96%B9%E5%8F%AF%E9%9D%A0%E5%9C%B0%E5%88%A4%E6%96%AD%20API%20%E7%9A%84%E6%88%90%E5%8A%9F%E3%80%81%E5%A4%B1%E8%B4%A5%E5%92%8C%E5%8F%98%E5%8C%96%EF%BC%9F)。

### 为什么验签之后，还要持久去重再应答？

验签通过后的 `att-002` 可能是重发。进程内记见过的事件可以减少本进程的重复工作，但首个实例重启、或重试被另一个实例收到时，旧记忆就用不上。要让这个事件只登记一次，接收方将事件身份和处理意图一同持久化。代价是多保存两类记录，并为去重证据单独安排保留期。

- `inbox` 以 `(sourceId, eventId)` 为唯一键，保存正文 SHA-256、原始正文、接收时间和处理状态；
- 处理用的 outbox 行通过外键引用 `inbox` 行，并用同一个 `(sourceId, eventId)` 唯一约束限制每个事件最多一条处理意图。

首次受理必须在**同一个数据库事务**里插入这两行；只有应用收到提交成功的结果，才返回首次受理的 202。提交后的处理意图可以独立于 HTTP 响应被 worker 领取。这里的 202 只表示接收方接受了待处理的工作，不表示 worker 已运行或远端副作用已完成，和[持久受理一章](#41.%20%E8%80%97%E6%97%B6%E4%BB%BB%E5%8A%A1%E6%80%8E%E6%A0%B7%E6%8C%81%E4%B9%85%E5%8F%97%E7%90%86%EF%BC%8C%E5%94%A4%E9%86%92%E6%B6%88%E6%81%AF%E6%80%8E%E6%A0%B7%E8%A1%A5%E6%8A%95%EF%BC%9F)的 202 是同一种承诺。

![接收方完整验证并授权后，由唯一键决定首次提交或重复分支；inbox 与处理 outbox 提交后 worker 可以领取；应用观察到提交成功后才返回首次 202](../../engineering-foundations/services/resources/webhook-acceptance-boundary.svg)

正文若不直接存在数据库里，而是存不可变对象存储的引用，就必须先确认对象已完整写成、可以读到，再提交引用；否则 worker 无法恢复输入，不能返回 202。对象先写、数据库后提交可能留下孤儿对象，按不再被引用且过了宽限期再清理（规则同[孤儿对象的清理条件](#46.%20%E4%BB%BB%E5%8A%A1%E5%A4%B1%E8%B4%A5%E3%80%81%E8%A2%AB%E5%8F%96%E6%B6%88%E6%88%96%20worker%20%E5%A4%B1%E8%81%94%E5%90%8E%EF%BC%8C%E6%80%8E%E6%A0%B7%E6%94%B6%E5%B0%BE%E8%80%8C%E4%B8%8D%E9%87%8D%E5%A4%8D%E4%B9%9F%E4%B8%8D%E7%95%99%E5%AD%A4%E5%84%BF%EF%BC%9F)）。数据库不可写或对象不可读时返回 503。

处理结束后，可以按数据保留政策删掉正文，但去重墓碑及其 `dedupe_until` 必须保留到下一节算出的时刻。正文可能含个人或业务数据，要限制访问和保留期，日志不写正文。

### 去重墓碑要比最后一份合法请求活多久？

墓碑保存的是“这个事件已经受理过”的证据。它必须活到**最后一份仍可能通过验签的请求完成数据库裁决之后**；否则一份迟到的重复请求会因为旧行已删而被当成新事件。这是[去重要覆盖所有在途和晚到请求](#%E5%8E%BB%E9%87%8D%E8%A6%81%E8%A6%86%E7%9B%96%E5%A4%9A%E9%95%BF%E6%97%B6%E9%97%B4%EF%BC%9F)这条原则在 webhook 上的具体推导。

沿下图从最后一份合法尝试往后推。D 限制的是签名时刻，一份在 D 前一刻刚签好的请求，到 D 之后仍可能靠 300 秒的新鲜度窗口通过验签。在验签实例的时钟上，最晚要算到 `D + 300 s`。墓碑由数据库按自己的时钟清理，还需要给下面三段留时间。

- **B**：从最后一次通过 ±300 秒检查，到数据库完成提交或确认中止的最长耗时，包括解析、授权、排队、连接池、锁等待和全部事务语句；
- **S**：清理所用的数据库时钟最多比验签实例快多少。数据库时钟若快 5 秒，直接用验签实例算出的时刻会早删 5 秒，所以要把这个差值加进期限；
- **G**：清理调度与存储的安全余量。

![从 createdAt 起 30 天到 D，再依次加 300 s、B、S、G 得到 dedupe_until；本例 B = 20 s、S = G = 5 s，墓碑最早在 2026-12-09T04:05:30Z 才允许清理](../../engineering-foundations/services/resources/webhook-tombstone-retention.svg)

本例中 D 是 `04:00:00Z`。先加 300 秒到 `04:05:00Z`，再加 `B = 20 s`、`S = 5 s` 和 `G = 5 s`，最早到 `04:05:30Z` 才能清除。把这个下界随墓碑持久保存。

~~~text
dedupe_until ≥ D + 300 s + B + S + G
~~~

清理进程用数据库时钟，只删已到期且处理 outbox 已终结的记录。图中的 B、S、G 用来演算，部署时要给出自己能强制执行的上界和余量。

几条让这个公式成立的前提：

- **B 不是 HTTP 响应超时。** 应用返回或断开之后，已发出的数据库命令仍可能执行并提交。要用一个从新鲜度检查开始计时的预算覆盖所有在途阶段，并让数据库端也能强制结束超时的事务。
- **上调 B 之前，先延长所有尚未清理的墓碑。**
- **S 不能在旧墓碑删除之后放宽。** 一个更落后的验签实例可能重新接受已被其他实例判为过期的旧签名。持续监控各实例相对数据库时钟的偏差与时间回退；偏差超出 S，或回退可能重新打开已过期的窗口时，暂停该实例的受理，直到时钟回到界内并稳定。无法监测并强制 S 或 B，就不能按这个期限删除墓碑。
- **发送方必须遵守事件不可变的约定。** 重试和人工重放保持原正文与 `eventId`，不能靠改写 `createdAt` 重置期限。墓碑一旦删除，接收方无法单凭 HMAC 复原旧正文。
- 较旧但仍合法的签名也可能**首次**到达。是否重复，只看有效保留期内的已提交唯一行，不能凭时间戳或尝试日志就返回 202。

> [!info] 实例：PostgreSQL 的服务端超时（核对于 2026-11-12）
> `statement_timeout` 限制单条语句，`lock_timeout` 对每次锁等待分别计时；`transaction_timeout` 从 PostgreSQL 17 起提供，限制普通事务的时长（不覆盖 prepared transaction）。16 及更早的版本没有这个参数，要另配等效的服务端事务上限，才能强制 B。

### 两个首次投递同时到达，怎样裁决？

两个实例可能同时判定“这是个合法事件”，也可能都先查不到记录。必须把首次受理交给数据库的唯一约束，并把计算好的 `dedupe_until` 随首次插入一起保存。下面用 PostgreSQL 的 Read Committed (读已提交) 事务，让 `ON CONFLICT … DO NOTHING` 把同键竞争交回给应用判断。

~~~sql
BEGIN ISOLATION LEVEL READ COMMITTED;

INSERT INTO webhook_inbox
  (source_id, event_id, body_sha256, raw_body, status, received_at, dedupe_until)
VALUES
  (:source_id, :event_id, :body_sha256, :raw_body, 'accepted', clock_timestamp(), :dedupe_until)
ON CONFLICT (source_id, event_id) DO NOTHING
RETURNING source_id, event_id;
~~~

按 `RETURNING` 是否返回一行分支：

- **返回一行**：本事务插入了 `inbox`。同一事务再插入处理 outbox，然后提交；只有 `COMMIT` 成功才回 202。outbox 插入失败就回滚整笔受理，返回 503，让发送方用同一 `eventId` 和同一正文重试。
- **没有返回行**：唯一键已被另一个事务占用。用**下一条语句**读胜者并核对摘要：

~~~sql
SELECT body_sha256
FROM webhook_inbox
WHERE source_id = :source_id
  AND event_id = :event_id;
~~~

Read Committed 下每条语句取新快照；如果先前的插入等过并发事务，这条 SELECT 能看到已提交的胜者。摘要相同，返回重复受理的 202，不创建第二条处理意图；摘要不同，把冲突写进受限的隔离记录、提交审计后返回 409。

不要用普通 `INSERT` 撞唯一约束、捕获异常后在同一事务里继续 SELECT：PostgreSQL 报错后当前事务已失败，后续查询要等回滚（数据库侧的规则见[两个请求争夺最后一件库存时怎样只预留一次](#22.%20%E4%B8%A4%E4%B8%AA%E8%AF%B7%E6%B1%82%E4%BA%89%E5%A4%BA%E6%9C%80%E5%90%8E%E4%B8%80%E4%BB%B6%E5%BA%93%E5%AD%98%E6%97%B6%EF%BC%8C%E6%80%8E%E6%A0%B7%E4%BF%9D%E8%AF%81%E5%8F%AA%E9%A2%84%E7%95%99%E4%B8%80%E6%AC%A1%EF%BC%9F)）。

**冲突后却查不到墓碑。** 已经发生唯一键冲突，下一条 SELECT 又看不到胜者，说明约定的保留边界失效了。此时再跑 INSERT 可能会把已受理过的事件当成新的。回滚并返回 `503`，触发告警，通过所有接收实例共享的开关暂停该端点或来源的首次受理，恢复墓碑或完成核对后再开启。若无法确认所有实例都已执行这个决定，就暂停整个端点的受理。

在 Repeatable Read 或 Serializable 下遇到明确的序列化失败，是另一条分支：回滚并重试整个事务，不要和“冲突后读不到墓碑”混为一谈。

这个模式让并发的首次请求只有一个事务能创建处理意图：先行者提交，后行者读到摘要；先行者回滚，等待中的请求就可以成为首次写入者。时间窗口本身不是去重，签名也说明不了 `inbox` 是否已提交。

### 提交结果未知时怎样回应？

只有收到数据库“提交成功”的结果，才能返回首次受理的 202。两种 503 要分清：

- 数据库明确确认本次受理事务没提交，例如正文存储失败后回滚。此时 `503` 说明这次尝试没有写下两行。并发尝试仍由唯一键裁决。
- `COMMIT` 已经发出，但连接断了或提交回复没到：持久状态**未知**，不能写成“一定没提交”。不发 202；连接还能应答时可回 503 表示结果未知，否则发送方看到的也是未知。数据库可能已提交两行、worker 可能已开始，也可能两行都不存在。发送方保留同一个 `eventId` 和原始正文重试，由唯一键判定状态，而不是生成新事件。

数据库客户端把“命令已发送”和“取回命令结果”分成两步，客户端没读到结果，不能证明服务端没执行提交。事务层面的处置规则见[事务能保证什么](#24.%20%E4%BA%8B%E5%8A%A1%E8%83%BD%E4%BF%9D%E8%AF%81%E4%BB%80%E4%B9%88%EF%BC%8C%E5%B9%B6%E5%8F%91%E4%BA%8B%E5%8A%A1%E5%90%84%E8%83%BD%E7%9C%8B%E8%A7%81%E4%BB%80%E4%B9%88%EF%BC%9F)。

| 崩溃或不确定的时点 | 持久事实 | 接收方之后的行为 |
| --- | --- | --- |
| 首次受理事务在提交前中止 | 这笔事务的两行均未持久化 | 合法重试重新走验签、授权和去重裁决 |
| 提交之后、202 送达之前 | 正文、摘要和处理意图都已提交；worker 可以独立开始 | 重试仍先完整验证；同事件同摘要只回 202，不再排队 |
| 已发 `COMMIT`，但没看到结果 | 两行可能都在，也可能都不在 | 不宣称回滚、不回首次 202；发送方按原 `eventId` 与正文重试，由唯一键查明 |
| 202 已送达，worker 还没完成 | 收件内容和处理意图都可恢复 | worker 从持久输入继续；发送方不必等业务终态才停止重试 |
| 外部效果可能已完成，本地完成记录未提交 | 结果未知 | 按原操作键查询或对账，不换新键猜测重试（见下一节） |

### 顺序与外部副作用

**本协议不保证事件顺序。** 如果业务要求按账户或资源有序，载荷还要定义受保护的资源序号；接收方按序号做条件更新或串行处理，不能把 HTTP 到达的先后当成业务顺序。

`inbox` 只裁决本服务对事件的受理。如果接收方 worker 还要调用外部系统，要用那个操作自己的稳定键，按远端的可查状态和去重承诺决定能不能重发。见[远端副作用的决策表](#%E8%BF%9C%E7%AB%AF%E5%89%AF%E4%BD%9C%E7%94%A8%E8%B6%85%E6%97%B6%E5%90%8E%EF%BC%8C%E4%BB%80%E4%B9%88%E6%97%B6%E5%80%99%E5%8F%AF%E4%BB%A5%E9%87%8D%E5%8F%91%EF%BC%9F)。

这里有两个互相独立的期限：webhook 的 30 天投递期限不会延长远端操作键的去重期；远端的保证先过期，即使 webhook 仍在 30 天内，也不能再盲目重试副作用。反过来，接收方的 `inbox` 墓碑也不能保证远端的业务效果不重复。

### 发送端怎样重试、停止和人工重放？

发送方必须把业务变更和待发送事件放在同一个事务里，否则业务已提交、进程却在写 outbox 前崩溃时，通知就永久丢了。relay 只读已提交的 outbox 再发请求；收到 2xx 才把逻辑事件标为已受理。连接超时、断开、响应丢失都是结果未知，不代表接收方没提交：继续用原 `eventId` 和原正文重试，由接收方的唯一键区分首次与重复。

每次新的应用层尝试，先持久记下 `attemptId`、`keyId`、签名时间、事件 ID 和待发状态，再发请求。进程在发送前后崩溃时，恢复只把已持久确认的 2xx 视为已受理；不能证明请求没发出的，就视为未知，用同一逻辑事件安全重试或对账。保存 `keyId` 和尝试记录，也让撤销某把密钥之后能找到受影响的未确认事件。

本例的发送策略（合成，不是 HTTP 或 webhook 的统一标准）：

| 响应或结果 | 策略 |
| --- | --- |
| 任意 2xx | 视为已受理，结束这个逻辑事件的发送；本例接收方返回 202 |
| 408、429、5xx，或连接结果未知 | 在期限前有限重试；429/503 若带 `Retry-After`，按提示等待，但仍检查期限 |
| 其他 4xx | 停止自动重试，保留原因，进入待处理状态 |
| 3xx 或未定义的响应 | 不自动跟随、不猜含义；进入待处理状态，先修复目标或契约 |

退避从约 1 秒开始指数增长，封顶 15 分钟，加随机抖动（公式与道理见[重试要等多久、最多试几次](#%E9%87%8D%E8%AF%95%E8%A6%81%E7%AD%89%E5%A4%9A%E4%B9%85%E3%80%81%E6%9C%80%E5%A4%9A%E8%AF%95%E5%87%A0%E6%AC%A1%EF%BC%9F)）。最多**自动发送** 12 次，含首次，不是 12 次额外重试。每次发送前检查当前时间：新签名时间必须严格早于 `createdAt + 30 天`；到期或达到次数上限就停下告警。`Retry-After` 指向的时刻若在截止点或之后，不能越过期限继续投递。

达到上限后，持久保存原事件、每次尝试和最终原因，等待人工处理。操作员只能在**同一个绝对期限前**重放：正文和 `eventId` 不变，`attemptId` 变，用当前有效的密钥重新签名。若旧尝试其实已受理而响应丢了，接收方返回重复 202，不会新建处理意图；若从未提交过 `inbox`，这次可以成为首次受理。新的业务动作要生成新的 `eventId`，并用 `causationId` (因果事件 ID) 关联原事件，而不是改写旧 ID 绕过去重。

### 密钥怎样轮换，泄漏时怎样撤销？

注册表里每条密钥记录包含：稳定的 `sourceId`、密钥值、可用状态、生效和撤销时间。`keyId` 在同一端点内是唯一的查找键（因为查找发生在来源被验证之前），它本身也被签名覆盖。轮换时，新旧 `keyId` 映射到同一个 `(endpointId, sourceId)`，这样 `(sourceId, eventId)` 的去重在密钥换代之后仍然连续。密钥值只放在受控的 secrets manager 或等价的安全存储里，不进代码仓库、明文配置或日志。

#### 正常轮换：接收方先兼容，发送方再切换，接收方最后移除

可以暂停投递，等所有实例都更新后再一起开放。若任务要求轮换期间仍可送达，滚动部署时让双方各自用单一新键会暂时不匹配。正常轮换让接收方短期保留两个验证键，避免拒绝仍合法的旧签名。代价是多一段双键管理期，怀疑旧键泄漏时就改用后面的暂停方案。

1. **接收方先兼容。** 生成新的 `keyId` 和密钥，把接收方的验证映射更新为同时含旧、新两项，部署到**所有**可能接收请求的实例。若密钥是在进程启动时注入的，改密钥库不会改变正在运行的进程，必须替换接收方进程，并确认旧进程已退出（平台侧的做法见[服务该跑在哪种运行时上](#58.%20%E6%9C%8D%E5%8A%A1%E8%AF%A5%E8%B7%91%E5%9C%A8%E5%93%AA%E7%A7%8D%E8%BF%90%E8%A1%8C%E6%97%B6%E4%B8%8A%EF%BC%8C%E5%B9%B3%E5%8F%B0%E6%80%8E%E6%A0%B7%E5%90%AF%E5%8A%A8%E3%80%81%E6%8E%A2%E6%B5%8B%E5%92%8C%E5%81%9C%E6%AD%A2%E5%AE%83%EF%BC%9F)）。
2. **发送方切换。** 所有发送实例改用新键，同样替换进程；新的尝试用新密钥对相同 `eventId` 和原始正文重新签名。等所有旧发送进程都退出之后，从持久的尝试记录里取出所有旧键签名时间的最大值 `Tmax`。
3. **等旧签名在每个接收实例上都过期。** 假设 `att-002` 是最后一笔用旧键签名的尝试，`Tmax` 就是 `04:10:01Z`。每个接收实例自己的时钟都要严格晚于 `04:15:01Z`，并且已通过新鲜度检查的在途验证都要结束。若改用一个可信协调器的时钟统一判断，协调器还要等过接收方时钟相对它的最大落后量。
4. **接收方移除旧键。** 把映射改为只含新键，替换接收方进程；确认旧进程全部退出后，旧密钥才不再驻留在内存里。旧密钥的存档版本按保留策略清理。

本例的发送端 outbox 保存的是**未签名**的正文，每次尝试才签名，所以积压的事件可以直接用新键签名，不需要为了它们延长旧键。如果实现里预先排队的是**已签名**的请求，就要在旧签名失效前重新签名，或者等这些旧签名全部失效、在途排空之后再移除旧键。

#### 紧急撤销：怀疑密钥泄漏

不保留新旧双接受的窗口，也不等正常排空：

1. 预先生成新键；暂停这个来源的事件投递，并阻断旧接收进程的入口或直接停掉它们。
2. 部署只含新键的接收方；再原子地把发送方切到新键（`keyId` 和密钥必须同时更新），替换旧发送进程，确认旧进程已退出，再恢复投递。撤销真正生效的边界是**所有**可能接收请求的实例都已拒绝旧 `keyId`；在此之前仍可能有实例接受它。
3. 还没有可用的新键时，先撤销旧键并保持暂停；不能为了可用性继续信任泄漏的密钥。
4. 按被撤销的 `keyId` 找出所有未确认的事件，只在原 `createdAt + 30 天`之前，用原 `eventId`、原正文和新的 `attemptId` 重新签名投递。换键不重置绝对期限。此前若已受理、只是响应丢了，持久的 `inbox` 会识别为重复；已确认 2xx 的事件不需重放。

撤销不会删除 `inbox` 或 outbox，不延长期限，也撤不回已经发生的外部副作用。删除密钥库里的值，也清除不了进程里已经注入的副本，仍然必须替换进程。

> [!info] 实例：ECS 注入 Secrets Manager 密钥时的两个细节（核对于 2026-11-12）
> ECS 在 task 启动时把 Secret 注入环境变量；移动 `AWSCURRENT` 标签不会更新正在运行的 task，必须强制新部署；若 task definition 固定了 VersionId，先发布引用新版本的 revision 再替换 task。`keyId` 和密钥应放在**同一个** JSON Secret 值里（例如发送端的 `{"keyId":"…","key":"…"}`，接收端的整张 keyId→密钥映射），由应用从同一份值解析：若分成两个值分别注入，两次读取之间 `AWSCURRENT` 可能恰好移动，得到新密钥配旧 `keyId`。task execution role、task role 与注入审计的分工见[服务该跑在哪种运行时上](#58.%20%E6%9C%8D%E5%8A%A1%E8%AF%A5%E8%B7%91%E5%9C%A8%E5%93%AA%E7%A7%8D%E8%BF%90%E8%A1%8C%E6%97%B6%E4%B8%8A%EF%BC%8C%E5%B9%B3%E5%8F%B0%E6%80%8E%E6%A0%B7%E5%90%AF%E5%8A%A8%E3%80%81%E6%8E%A2%E6%B5%8B%E5%92%8C%E5%81%9C%E6%AD%A2%E5%AE%83%EF%BC%9F)。

### 怎样观察交接有没有卡住？

**记录什么。** 发送端把 `eventId` 与每个 `attemptId`、`keyId`、端点、发送时间、状态码或传输结果、下次尝试时间和事件年龄关联起来。接收端记录 `eventId`、`attemptId`、`keyId`、签名时间偏移、验签失败类别、业务授权类别、首次受理还是重复命中、正文摘要冲突，以及从 `inbox` 到业务终态的时延。

**不记录什么。** 日志不写密钥、完整签名头、`Authorization` 或其他凭据头、原始正文。正文摘要也可能成为敏感数据的稳定指纹，要同样控制访问，不能拿它代替公开日志里的事件 ID。

**按边界读信号：**

- 认证失败或签名时间偏移升高：请求还没进入受理。
- 认证通过后的 503：区分“数据库明确未提交”的持久化或对象故障，和“`COMMIT` 结果未知”；后者不能据此判断数据没写入。
- 冲突后找不到墓碑：保留完整性告警，暂停自动首次受理。
- 已受理但尚未处理完的记录数或最老年龄持续增长，问题在受理之后的异步处理。
- 外部结果长期停在未知：需要业务对账。
- 发送端的事件年龄、自动尝试次数、待处理量和即将到期量：帮助在 30 天期限前处理积压。

一个事件应能从稳定的 `eventId` 追到每次尝试、接收方受理和最终业务状态。不要把“发出过请求”“收到 202”“副作用已完成”合成一个成功指标。

### 本支线产出

`att-002` 可以凭已提交的记录拿到重复 `202`，接收方 worker 仍只有一份待处理的工作。回到导出主线时，我们从更早的阶段继续。`job-demo-731` 刚受理并在队列中等待，接下来要决定谁能领取、谁有权提交导出结果。见[怎样领取任务，并防止旧 worker 改写持久状态？](#43.%20%E6%80%8E%E6%A0%B7%E9%A2%86%E5%8F%96%E4%BB%BB%E5%8A%A1%EF%BC%8C%E5%B9%B6%E9%98%B2%E6%AD%A2%E6%97%A7%20worker%20%E6%94%B9%E5%86%99%E6%8C%81%E4%B9%85%E7%8A%B6%E6%80%81%EF%BC%9F)。

> [!info]- 来源
> - HMAC 的定义、共享密钥模型与安全说明：[IETF RFC 2104](https://www.rfc-editor.org/rfc/rfc2104.html)，§1–§3，1997-02；`HMAC-SHA-256` 与测试向量：[IETF RFC 4231](https://www.rfc-editor.org/rfc/rfc4231.html)，§2–§4，2005-12。两个示例签名已按文中字节定义用 Python 标准库 `hmac`/`hashlib` 复算，正文长度复核为 108 字节。
> - JSON 对象成员名应唯一：[IETF RFC 8259](https://www.rfc-editor.org/rfc/rfc8259.html)，§4，2017-12；“拒绝重复成员名”是本例合同的进一步选择。
> - HTTP 字段重复与合并、内容编码、401 challenge、状态码、`Retry-After` 与认证方案注册：[IETF RFC 9110](https://www.rfc-editor.org/rfc/rfc9110.html)，§5.2–§5.3、§8.4、§11.1–§11.6、§15.3.3、§15.5、§15.6.4、§16.4.1，2022-06。私有 HMAC 协议不由 RFC 定义。
> - `no-store`：[IETF RFC 9111](https://www.rfc-editor.org/rfc/rfc9111.html#section-5.2.2.5)，§5.2.2.5；429 与 `Retry-After`：[IETF RFC 6585](https://www.rfc-editor.org/rfc/rfc6585.html)，§4；问题详情类型与错误信息的安全边界：[IETF RFC 9457](https://www.rfc-editor.org/rfc/rfc9457.html)，§3、§5，2023-07。
> - 并发 `inbox` 冲突与新快照查询：[PostgreSQL 18, INSERT](https://www.postgresql.org/docs/18/sql-insert.html)（`ON CONFLICT ... DO NOTHING ... RETURNING`）、[Transaction Isolation §13.2.1](https://www.postgresql.org/docs/18/transaction-iso.html)；服务端超时参数：[PostgreSQL 18 Client Connection Defaults](https://www.postgresql.org/docs/18/runtime-config-client.html)，并对照 [17](https://www.postgresql.org/docs/17/runtime-config-client.html) 已有、[16](https://www.postgresql.org/docs/16/runtime-config-client.html) 尚无 `transaction_timeout`；核对于 2026-11-12，冲突模式另在 PostgreSQL 14 本地复放。
> - 命令发送与取回结果是两个客户端步骤：[PostgreSQL 18, libpq Asynchronous Command Processing §32.4](https://www.postgresql.org/docs/18/libpq-async.html)。
> - ECS 的 Secret 注入、版本引用与强制新部署：[Secrets Manager environment injection](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/secrets-envvar-secrets-manager.html)、[task execution role](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/task_execution_IAM_role.html)，核对于 2026-11-12。
> - 轮换的等待条件（以每个接收方自己的时钟判断 `Tmax + 300 s`，或协调器时钟另加最大落后量）、墓碑保留推导、发送策略中的 12 次与 15 分钟、30 天期限，都是本合成协议的合同与推导，不是任何提供方的默认值。
## 43. 怎样领取任务，并防止旧 worker 改写持久状态？

回到[持久受理](#41.%20%E8%80%97%E6%97%B6%E4%BB%BB%E5%8A%A1%E6%80%8E%E6%A0%B7%E6%8C%81%E4%B9%85%E5%8F%97%E7%90%86%EF%BC%8C%E5%94%A4%E9%86%92%E6%B6%88%E6%81%AF%E6%80%8E%E6%A0%B7%E8%A1%A5%E6%8A%95%EF%BC%9F)结束时。`job-demo-731` 还在 `queued`，relay (中继) 已向 broker (消息代理) 发出唤醒。若两个 worker 各收到一份，API 最终仍要给用户一份权威结果。下面先判断谁能领取，再看失联后谁有权提交。接管时新旧进程可以短暂同时工作，此处要守住的是只有当前执行者能推进任务的持久状态。

### 消息只是唤醒线索

消息载荷只有稳定的 job ID，不带 attempt (执行尝试) 编号。收到消息的 worker 得到的只是一个提示：“去数据库看看 `job-demo-731`”。消息本身不能创建一次执行，也不能证明谁有权执行。

例如 relay 发出去没收到回执，可能再发一份。即使旧消息迟到，worker 也只拿它的 job ID 去竞争数据库里当前这一轮 `queued`。是否能领取和哪一次执行可以提交，取决于 job 行里持久的状态和 attempt。

### 条件领取：先占执行槽，再改状态

若两个 worker 都先读到 `queued`，再各自无条件改成 `running`，它们就可能为同一份导出各占一条连接、各上传一份文件。用[库存扣减的条件写](#%E6%9D%A1%E4%BB%B6%20UPDATE%20%E6%80%8E%E6%A0%B7%E8%AE%A9%E5%B9%B6%E5%8F%91%E8%AF%B7%E6%B1%82%E6%8E%92%E9%98%9F%EF%BC%9F)在状态更新时一并裁决，再把执行槽放在领取之前，避免给已经忙满的进程分配新任务。

领取会在两个地方移动额度。数据库里的等待槽记已受理、尚待领取的工作。worker 进程里的 execution slot (执行槽) 则预留给真正消耗连接、游标和上传句柄的执行。`job-demo-731` 此时占一个等待槽，worker 先取得执行位置，再去竞争领取。

1. **先在本进程取得一个物理执行槽。** 本例每个 worker 进程有 8 个槽。若它们都在使用，job 留在 `queued`，投递的保留或归还按[预取规则](#prefetch%20%E9%99%90%E5%88%B6%E7%9A%84%E6%98%AF%E4%BB%80%E4%B9%88%EF%BC%9F)处理。
2. **再用一条条件更新领取。** 只有 job 仍是 `queued`、`available_at` 已经到了、没有取消请求时，才把它改成 `running`，attempt 加一，写入租约到期时间，并在同一事务里归还它占着的等待槽：

~~~sql
BEGIN;
WITH claimed AS (
  UPDATE report_jobs
  SET status = 'running',
      attempt = attempt + 1,
      lease_expires_at = clock_timestamp() + :lease_duration,
      holds_waiting_slot = false
  WHERE job_id = :job_id
    AND status = 'queued'
    AND available_at <= clock_timestamp()
    AND cancel_requested = false
  RETURNING attempt
), released AS (
  UPDATE admission_budget
  SET waiting_count = waiting_count - 1
  WHERE pipeline = 'report-export'
    AND EXISTS (SELECT 1 FROM claimed)
)
SELECT attempt FROM claimed;
COMMIT;
~~~

3. **看返回行数和提交结果。** 返回一行并确认提交后，worker 才以返回的代次开始执行。本例第一次领取拿到 attempt 1。零行时归还物理槽，再按数据库当前状态决定怎样处理投递。若 `COMMIT` 已发出但未确认，本例归还执行槽、保留投递。任务如果已进入 `running`，后续由租约恢复路径接手。

两个 worker 同时执行这条 UPDATE，若第一个领取成功并提交，第二个会按[条件 UPDATE 的重检规则](#%E6%9D%A1%E4%BB%B6%20UPDATE%20%E6%80%8E%E6%A0%B7%E8%AE%A9%E5%B9%B6%E5%8F%91%E8%AF%B7%E6%B1%82%E6%8E%92%E9%98%9F%EF%BC%9F)在新行版本上读到 `running`，更新零行。

![已提交的 job 经 outbox 与 broker 唤醒，worker 先取物理执行槽，再条件领取当前排队轮次](../../engineering-foundations/services/resources/system-design-execution.svg)

图中的两个槽在领取时一占一还。数据库归还等待槽，赢家持有本进程的执行槽，直到该 attempt 真正停止并释放资源。等待槽在重排和取消时怎样变化，见[容量章](#%E7%AD%89%E5%BE%85%E6%A7%BD%E4%BB%80%E4%B9%88%E6%97%B6%E5%80%99%E5%8D%A0%E3%80%81%E4%BB%80%E4%B9%88%E6%97%B6%E5%80%99%E8%BF%98%EF%BC%9F)。

领取成功后，worker 在读取任何报表数据之前，先确认原请求主体此刻仍有 `report:export`。若权限已被撤销，就不读数据，以当前 attempt 为条件提交 `failed` 和 `authorization_revoked`。为什么后台任务要在执行时重验权限，见[服务怎样逐次确认主体能做这个动作](#36.%20%E6%9C%8D%E5%8A%A1%E6%80%8E%E6%A0%B7%E9%80%90%E6%AC%A1%E7%A1%AE%E8%AE%A4%E8%BF%99%E4%B8%AA%E4%B8%BB%E4%BD%93%E8%83%BD%E5%AF%B9%E8%BF%99%E4%BB%BD%E8%B5%84%E6%BA%90%E5%81%9A%E8%BF%99%E4%B8%AA%E5%8A%A8%E4%BD%9C%EF%BC%9F)。

### 栅栏：怎样挡住醒来的旧 worker？

若领取时只写 `running`，崩溃的 worker 会把任务留在这个状态。确认旧进程已经停止时，可以手工重排。自动恢复则靠 lease (租约)，续期超时后允许恢复器竞争接管。进程暂停和网络分区也会让续期超时，旧 worker 之后仍可能回来。

**租约到期不会让旧 worker 停下，也不会自动撤销它的写权。** 时钟走过 `lease_expires_at` 的那一刻，数据库里什么都没变：行仍然是 `running / attempt = 1`，旧 worker A 仍可能醒来并提交。到期只给了恢复器一个资格：它可以去**竞争**接管。

真正把 A 挡在外面的，是 fencing (栅栏)。它由两部分组成，缺一不可：

1. **单调递增的代次。** 每次领取都让 attempt 加一。代次只增不减，新执行者的编号一定大于旧的。
2. **在提交处检查。** 每一次写入（成功、失败、取消、续租）都把“我是第几代”写进条件里：`WHERE status = 'running' AND attempt = :my_attempt`。不匹配，就更新零行。

下图选恢复器先提交重排的分支。重排刚提交时，任务是 `queued / attempt = 1`，A 的状态条件已失效。B 领取后变为 `running / attempt = 2`，状态又是 `running`，这时 A 会被不同的代次挡下。

~~~mermaid
sequenceDiagram
    participant A as worker A
    participant DB as job-demo-731 行
    participant R as 恢复器
    participant B as worker B
    A->>DB: 条件领取
    DB-->>A: running / attempt = 1，写入租约
    Note over A: 停顿
    Note over DB: 租约到期：行仍是 running / attempt = 1<br/>A 若此刻醒来提交成功，仍然有效
    R->>DB: 接管：锁行，仍是 running / attempt = 1 且租约已过期
    DB-->>R: 提交 queued + 等待槽 + 新 outbox 意图
    Note over DB: 栅栏从这一刻生效
    B->>DB: 条件领取新一轮
    DB-->>B: running / attempt = 2
    A->>DB: 醒来提交成功，条件<br/>status = 'running' AND attempt = 1
    DB-->>A: 更新零行，A 的结果不生效
~~~

反过来，如果 A 的成功事务先于恢复器提交，job 就是 `succeeded`；恢复器随后看到终态，不会重排。两种顺序都只有一个赢家，赢家由行锁和提交顺序决定。恢复器在接管时怎样在取消、失败和重排之间选择，见[收尾一章的决策图](#%E9%87%8D%E8%AF%95%E4%B8%8E%E6%81%A2%E5%A4%8D%E6%8C%89%E4%BB%80%E4%B9%88%E9%A1%BA%E5%BA%8F%E5%86%B3%E5%AE%9A%EF%BC%9F)。

若租约只用来减少重复计算，且重复执行无害，可以省掉写入栅栏。本例要发布一份对用户可见的结果，需要在目标数据库校验代次。A 失去写权后仍可能读数据、上传对象、占着物理执行槽。对象键因此按 attempt 区分，物理槽要等 A 释放资源后才归还。这两件事在收尾一章展开。

同一个原理在全领域反复出现，各处只是换了“代次”的名字：

- 分片搬迁时，账户的 owner 与 epoch 以及目录上的比较并交换（见[把一个账户搬到新分片时怎样保证只有一个写入者](#32.%20%E6%8A%8A%E4%B8%80%E4%B8%AA%E8%B4%A6%E6%88%B7%E6%90%AC%E5%88%B0%E6%96%B0%E5%88%86%E7%89%87%E6%97%B6%EF%BC%8C%E6%80%8E%E6%A0%B7%E4%BF%9D%E8%AF%81%E4%BB%BB%E4%B8%80%E6%97%B6%E5%88%BB%E5%8F%AA%E6%9C%89%E4%B8%80%E4%B8%AA%E5%86%99%E5%85%A5%E8%80%85%EF%BC%9F)）；
- Kafka 消费者组的 generation 只栅栏 offset 提交，写外部数据库还要一条所有权行（见[Kafka 分区与偏移](#45.%20%E6%80%8E%E6%A0%B7%E7%94%A8%20Kafka%20%E5%88%86%E5%8C%BA%E4%BF%9D%E5%BA%8F%E3%80%81%E6%8E%A8%E8%BF%9B%E5%81%8F%E7%A7%BB%EF%BC%8C%E5%B9%B6%E5%9C%A8%E5%86%8D%E5%9D%87%E8%A1%A1%E5%90%8E%E5%AE%89%E5%85%A8%E6%8E%A5%E6%89%8B%EF%BC%9F)）；
- outbox 回写以 `intent_id` 为条件，旧一轮的回执改不了新一轮（见[上一章](#41.%20%E8%80%97%E6%97%B6%E4%BB%BB%E5%8A%A1%E6%80%8E%E6%A0%B7%E6%8C%81%E4%B9%85%E5%8F%97%E7%90%86%EF%BC%8C%E5%94%A4%E9%86%92%E6%B6%88%E6%81%AF%E6%80%8E%E6%A0%B7%E8%A1%A5%E6%8A%95%EF%BC%9F)）。

对象存储的条件写（例如“同名对象不存在才写入”）只能防止覆盖某个对象名，不知道谁是当前 attempt，替代不了数据库里的栅栏。

### 租约要用数据库的时钟判断

租约是否过期，必须用**同一个时钟**判断，这个时钟就是数据库的时钟。worker 不能看自己机器的时间觉得“我的租约应该还有效”，更不能凭本地时钟认定租约已过期、自己给 attempt 加一。

PostgreSQL 里还有一个细节：`now()`（以及 `CURRENT_TIMESTAMP`、`transaction_timestamp()`）返回的是**事务开始的时刻**，在整个事务里不变；`clock_timestamp()` 返回的才是**调用这一刻**的时间。一个事务如果先等了几秒行锁，再用 `lease_expires_at > now()` 判断，比较的是几秒前的时间，可能把已经过期的租约当成有效。所以租约判断和续租都用 `clock_timestamp()`。

续租要在锁住 job 行之后再读时钟，核对状态、attempt 和租约是否还有效。假设 A 申请续租时尚未到期，等到行锁后已过期，这条续租语句就会影响零行。此时 A 还能否提交结果，仍按上节的规则看恢复器有没有先完成接管。

~~~sql
BEGIN;
SELECT 1 FROM report_jobs WHERE job_id = :job_id FOR UPDATE;
UPDATE report_jobs
SET lease_expires_at = clock_timestamp() + :lease_duration
WHERE job_id = :job_id
  AND status = 'running'
  AND attempt = :my_attempt
  AND lease_expires_at > clock_timestamp();
COMMIT;
~~~

### 成功提交：只有一行加一次确认的提交才算数

用户只能下载成功任务指向的文件。如果先把 job 改成 `succeeded`，上传失败时会留下一个打不开的结果地址。对象存储独立于数据库，本例先上传，再用数据库提交决定哪个对象对用户可见。

**第一步，写 attempt 私有的对象。** 结果先上传到只属于这次 attempt 的键，例如 `reports/job-demo-731/attempt-2.csv`。此时对象只是存在，用户还看不到它：没有任何已提交的 job 指向它。

**第二步，一个事务里条件提交三件事。** 以 job ID、`status = 'running'`、当前 attempt 和 `cancel_requested = false` 为条件，把 job 改成 `succeeded`，写入对象键、成功时间和结果到期时间；同一个事务里，只有这条更新真的命中时，才插入 `report.ready` outbox。用 CTE 把两者串起来：

~~~sql
BEGIN;
WITH completed AS (
  UPDATE report_jobs AS j
  SET status = 'succeeded',
      result_object_key = :attempt_object_key,
      lease_expires_at = NULL,
      succeeded_at = t.ts,
      terminal_at = t.ts,
      result_expires_at = t.ts + interval '7 days'
  FROM (SELECT clock_timestamp() AS ts) AS t
  WHERE j.job_id = :job_id
    AND j.status = 'running'
    AND j.attempt = :my_attempt
    AND j.cancel_requested = false
  RETURNING j.job_id, j.attempt
)
INSERT INTO report_outbox(operation_key, job_id, attempt, payload)
SELECT 'job-demo-731:report-ready:v1', job_id, attempt,
       '{"jobId":"job-demo-731","reportId":42,"type":"report.ready"}'
FROM completed
RETURNING operation_key, attempt;
COMMIT;
~~~

`report_outbox.operation_key` 上的唯一约束把 `job-demo-731:report-ready:v1` 限定为一次已就绪意图。SQL 展示的是内部意图，只在成功确立结果引用时才插入。接入 webhook 时，一并保存发送端所需的稳定事件 ID、创建时间和正文字节，relay 会基于同一份正文签名重试。见[webhook 发送示例](#%E4%B8%80%E6%AC%A1%E9%80%9A%E7%9F%A5%E6%80%8E%E6%A0%B7%E4%BB%8E%E5%8F%91%E9%80%81%E7%AB%AF%E5%87%BA%E5%8F%91%EF%BC%9F)。

沿这条 SQL 的正常成功路径，worker 要同时看到 `INSERT ... RETURNING` 返回一行，以及 `COMMIT` 确认。第一项说明本次命中了 job 并写下意图，第二项证明两项变化都已提交。这样才能用本次执行的成功结果作为后续消息确认的依据。

- **返回零行。** `completed` 没有更新任何行，INSERT 也就没写 ready 意图，但整个事务照样能提交成功，所以 `COMMIT` 成功本身不是许可。零行说明当前 attempt 已经不是赢家：可能 job 已终结、已被恢复器重排、已被更高的 attempt 领取，或者有了取消请求。worker 要在新连接上重读 job 和 outbox，按本章末的清单决定后续。若零行是因为 `cancel_requested = true` 而 worker 仍持有同一个 `running` attempt，它转去提交取消（见收尾一章）。
- **`COMMIT` 结果未知。** 提交请求发出后连接断了，持久结果就是未知：可能已提交，也可能没有。既不能当成功确认，也不能宣称已回滚。在新连接上查 job 和 ready 意图；读到一次 `running` 也不能证明原事务回滚了，因为可能读得太早。在结局查清之前，这个 attempt 的对象不能当孤儿删掉。

![当前 attempt 复验权限、读取与上传后，只有更新一行且提交确认才走成功分支；零行或提交未知另行查证](../../engineering-foundations/services/resources/system-design-result-commit.svg)

图中的 ACK 是下一章的内容，这里只需记住它的前提：数据库已经给出了一个持久的结论。

### 什么时候允许确认手上的消息？

确认消息后，broker 就可以结束这次投递。先用数据库状态回答“如果这条唤醒消失，还需要靠谁继续”。例如 B 的 `succeeded` 已提交，旧投递就没有待做的工作。恢复器已提交下一轮的等待槽和唤醒意图，旧投递也可以交还。A 只知道自己租约到期或提交结果不明时，仍要等到查明终态，或确认已经有可恢复的接手路径。逐种状态怎样操作，见[每种 job 状态下，这条投递怎样处理？](#%E6%AF%8F%E7%A7%8D%20job%20%E7%8A%B6%E6%80%81%E4%B8%8B%EF%BC%8C%E8%BF%99%E6%9D%A1%E6%8A%95%E9%80%92%E6%80%8E%E6%A0%B7%E5%A4%84%E7%90%86%EF%BC%9F)。

### 变体：直接把 SQL 表当队列

既然业务状态本来就以数据库为准，也可以让 worker 定期查 job 表，由数据库承担唤醒和领取。普通 `FOR UPDATE` 能锁住队首；若 A 正锁着第一条，B 也挑中它，就可能在后面等，哪怕第二条可以领取。PostgreSQL 的 `FOR UPDATE SKIP LOCKED` 同样用行锁裁决，但允许 B 跳到第二条。代价是暂时跳过队首、失去严格领取顺序；单消费者或必须严格按序时可以继续等待，用于普通一致性查询时也应保留完整的结果集。

做法是：领取事务选中一行，提交 `running`、attempt 加一和新租约后立即释放行锁；耗时的工作在事务之外做，事务越短，锁等待越少。代价是轮询、候选扫描和行锁的压力都落在数据库上。要观察空轮询次数、领取延迟和锁等待，负载上来后再决定是否引入独立的 broker。

本主线采用**宽松约定**，租约到期只给恢复器竞争资格，旧 worker 在接管提交之前仍可能先完成。若要拒绝尚未被接管的过期 worker 发起的新写入，可以采用**严格租期**。拿到行锁后，在 attempt 检查之外再比较 `lease_expires_at > clock_timestamp()`。通过检查的事务仍可能在到期之后才提交。这个做法会丢弃因短暂停顿而错过续期的结果，允许接管前提交结果时，原约定更合适。SQL 表队列可以选任一约定，同一种 job 的写入规则要一致。

下面用一个与 `job-demo-731` 无关的独立任务 `pg-job-demo-42` 展示严格租期变体（30 秒租约是演示值）。和上一张栅栏图对照，区别在于 A 在租约到期、B 还没接管时就已被拒绝：

~~~mermaid
sequenceDiagram
    participant A as worker A
    participant DB as pg-job-demo-42 行
    participant B as worker B
    A->>DB: SKIP LOCKED 领取
    DB-->>A: running / attempt = 1，租约 30 秒
    Note over DB: A 的租约到期，B 尚未接管
    A->>DB: 醒来尝试完成，条件含<br/>lease_expires_at > clock_timestamp()
    DB-->>A: 更新零行（严格租期拒绝）
    B->>DB: SKIP LOCKED 接管过期行
    DB-->>B: running / attempt = 2，新租约
    B->>DB: 同一事务：succeeded、<br/>reports/42/attempt-2、report.ready 意图
    DB-->>B: 1 行，提交
    A->>DB: 迟到完成 attempt = 1
    DB-->>A: 状态与 attempt 都不匹配，更新零行，不覆盖 B
~~~

折叠代码还演示了 B 在领取之后、完成之前的一次 `report.processing` 通知。B 先锁住 job 行，再让同一条语句核对写权、插入或核对已有意图。下表先由 `authorized` 决定是否继续，再看有无新增、能否找到旧意图。`same_request` 只有读到旧意图的摘要时才有真或假的值。

| 情况 | `authorized, inserted, existing_intent, same_request` | 处理 |
| --- | --- | --- |
| B 首次登记 | `true, true, false, NULL` | 提交新意图，交给 relay 发布 |
| B 同键同摘要重放 | `true, false, true, true` | 原意图已存在，不再插入 |
| B 同键异摘要 | `true, false, true, false` | 报告冲突，不覆盖、不重发 |
| B 租约已过期，或已请求取消 | `false, false, false, NULL` | 无写权，结果里不透露摘要 |
| B 领取后，A 用 attempt 1 登记 | `false, false, false, NULL` | 无写权，看不到 B 的摘要 |

有写权、没插入、却又查不到已有行，说明唯一键或保留期的假设被破坏，应回滚并告警，不能把 `NULL` 当成功。另外，如果不用 `ON CONFLICT` 而直接插入、撞上唯一约束，PostgreSQL 的当前事务就已经失败，要先回滚，再在新事务里核查。

> [!example]- 完整 SQL：严格租期下的领取、意图去重与完成（PostgreSQL 14.25 单会话实跑）
> 在一个 `psql` 会话里从头运行即可：`psql` 默认每条语句自动提交，显式 `BEGIN/COMMIT` 标出事务边界，临时表只在本会话有效。默认 Read Committed 下每条语句取新快照，所以在已锁住 job 行的事务里，`record_processing` 按当时已提交的状态判断写权。所有能为同一 job 写意图的执行者都要先锁 job 行。若改用 Repeatable Read 或 Serializable，要处理序列化失败并重试整个事务。表结构只保留 attempt、租约和意图，没有建模账户授权、共享等待槽或 broker。
>
> ~~~sql
> CREATE TEMP TABLE report_jobs (
>   job_id text PRIMARY KEY,
>   status text NOT NULL,
>   attempt integer NOT NULL DEFAULT 0,
>   available_at timestamptz NOT NULL,
>   lease_expires_at timestamptz,
>   cancel_requested boolean NOT NULL DEFAULT false,
>   result_key text
> );
> INSERT INTO report_jobs(job_id, status, attempt, available_at)
> VALUES ('pg-job-demo-42', 'queued', 0, clock_timestamp() - interval '1 second');
>
> CREATE TEMP TABLE job_effect_outbox (
>   operation_key text PRIMARY KEY,
>   job_id text NOT NULL REFERENCES report_jobs(job_id),
>   attempt integer NOT NULL,
>   request_sha256 text NOT NULL,
>   payload text NOT NULL
> );
>
> -- Worker A：取得执行槽后领取并提交；返回 attempt=1 和新租约。
> WITH candidate AS (
>   SELECT job_id
>   FROM report_jobs
>   WHERE cancel_requested = false
>     AND ((status = 'queued' AND available_at <= clock_timestamp())
>       OR (status = 'running' AND lease_expires_at <= clock_timestamp()))
>   ORDER BY available_at, job_id
>   LIMIT 1
>   FOR UPDATE SKIP LOCKED
> )
> UPDATE report_jobs AS j
> SET status = 'running',
>     attempt = j.attempt + 1,
>     lease_expires_at = clock_timestamp() + interval '30 seconds'
> FROM candidate AS c
> WHERE j.job_id = c.job_id
>   AND j.cancel_requested = false
> RETURNING j.job_id, j.status, j.attempt, j.lease_expires_at;
>
> -- 为了不等 30 秒，把 A 的租约手动置为已过期。
> UPDATE report_jobs
> SET lease_expires_at = clock_timestamp() - interval '1 second'
> WHERE job_id = 'pg-job-demo-42' AND attempt = 1;
>
> -- A 到期后、B 接管前尝试完成：返回 0 行。
> BEGIN;
> SELECT job_id FROM report_jobs WHERE job_id = 'pg-job-demo-42' FOR UPDATE;
> UPDATE report_jobs
> SET status = 'succeeded', result_key = 'reports/42/attempt-1', lease_expires_at = NULL
> WHERE job_id = 'pg-job-demo-42'
>   AND status = 'running'
>   AND attempt = 1
>   AND cancel_requested = false
>   AND lease_expires_at > clock_timestamp()
> RETURNING job_id, status, attempt;
> COMMIT;
>
> -- B 接管过期任务，提交 attempt=2 与新租约。
> WITH candidate AS (
>   SELECT job_id
>   FROM report_jobs
>   WHERE cancel_requested = false
>     AND ((status = 'queued' AND available_at <= clock_timestamp())
>       OR (status = 'running' AND lease_expires_at <= clock_timestamp()))
>   ORDER BY available_at, job_id
>   LIMIT 1
>   FOR UPDATE SKIP LOCKED
> )
> UPDATE report_jobs AS j
> SET status = 'running',
>     attempt = j.attempt + 1,
>     lease_expires_at = clock_timestamp() + interval '30 seconds'
> FROM candidate AS c
> WHERE j.job_id = c.job_id
>   AND j.cancel_requested = false
> RETURNING j.job_id, j.status, j.attempt, j.lease_expires_at;
>
> -- 只有当前 attempt 有写权时才插入或比对意图；无写权时不返回摘要。
> PREPARE record_processing(text, integer, text, text, text) AS
> WITH eligible AS MATERIALIZED (
>   SELECT job_id, attempt
>   FROM report_jobs
>   WHERE job_id = $1
>     AND status = 'running'
>     AND attempt = $2
>     AND cancel_requested = false
>     AND lease_expires_at > clock_timestamp()
> ),
> inserted AS (
>   INSERT INTO job_effect_outbox(operation_key, job_id, attempt, request_sha256, payload)
>   SELECT $3, e.job_id, e.attempt, $4, $5
>   FROM eligible AS e
>   ON CONFLICT (operation_key) DO NOTHING
>   RETURNING operation_key, attempt
> ),
> existing AS MATERIALIZED (
>   SELECT o.request_sha256
>   FROM eligible AS e
>   JOIN job_effect_outbox AS o
>     ON o.job_id = e.job_id
>    AND o.operation_key = $3
>   WHERE NOT EXISTS (SELECT 1 FROM inserted)
> )
> SELECT EXISTS (SELECT 1 FROM eligible) AS authorized,
>        EXISTS (SELECT 1 FROM inserted) AS inserted,
>        EXISTS (SELECT 1 FROM existing) AS existing_intent,
>        (SELECT request_sha256 = $4 FROM existing) AS same_request;
>
> -- B 首次登记 report.processing；摘要是下面 JSON 字节的 SHA-256。
> BEGIN;
> SELECT job_id FROM report_jobs WHERE job_id = 'pg-job-demo-42' FOR UPDATE;
> EXECUTE record_processing(
>   'pg-job-demo-42', 2, 'pg-job-demo-42:report-progress:v1',
>   '55799e91985ab0123fa1b56b65fb4112ad1bd06e50945da075bfe1705f365817',
>   '{"jobId":"pg-job-demo-42","type":"report.processing"}'
> );
> COMMIT;
>
> -- B 同键同摘要重放：识别既有意图，不再插入。
> BEGIN;
> SELECT job_id FROM report_jobs WHERE job_id = 'pg-job-demo-42' FOR UPDATE;
> EXECUTE record_processing(
>   'pg-job-demo-42', 2, 'pg-job-demo-42:report-progress:v1',
>   '55799e91985ab0123fa1b56b65fb4112ad1bd06e50945da075bfe1705f365817',
>   '{"jobId":"pg-job-demo-42","type":"report.processing"}'
> );
> COMMIT;
>
> -- B 同键异正文：报告冲突，不覆盖。
> BEGIN;
> SELECT job_id FROM report_jobs WHERE job_id = 'pg-job-demo-42' FOR UPDATE;
> EXECUTE record_processing(
>   'pg-job-demo-42', 2, 'pg-job-demo-42:report-progress:v1',
>   '7d5a6ce6ab778ec8937d1dd76a25e4a3d1b5f9e4cb5c3d7fb43196f3ea8a77f3',
>   '{"jobId":"pg-job-demo-42","type":"report.processing","phase":"other"}'
> );
> COMMIT;
>
> -- B 租约过期：即使同键同摘要意图存在，也不返回摘要。
> UPDATE report_jobs
> SET lease_expires_at = clock_timestamp() - interval '1 second'
> WHERE job_id = 'pg-job-demo-42' AND attempt = 2;
> BEGIN;
> SELECT job_id FROM report_jobs WHERE job_id = 'pg-job-demo-42' FOR UPDATE;
> EXECUTE record_processing(
>   'pg-job-demo-42', 2, 'pg-job-demo-42:report-progress:v1',
>   '55799e91985ab0123fa1b56b65fb4112ad1bd06e50945da075bfe1705f365817',
>   '{"jobId":"pg-job-demo-42","type":"report.processing"}'
> );
> COMMIT;
>
> -- 恢复租期但请求取消：仍无写权。
> UPDATE report_jobs
> SET lease_expires_at = clock_timestamp() + interval '30 seconds',
>     cancel_requested = true
> WHERE job_id = 'pg-job-demo-42' AND attempt = 2;
> BEGIN;
> SELECT job_id FROM report_jobs WHERE job_id = 'pg-job-demo-42' FOR UPDATE;
> EXECUTE record_processing(
>   'pg-job-demo-42', 2, 'pg-job-demo-42:report-progress:v1',
>   '55799e91985ab0123fa1b56b65fb4112ad1bd06e50945da075bfe1705f365817',
>   '{"jobId":"pg-job-demo-42","type":"report.processing"}'
> );
> COMMIT;
>
> -- B 恢复正常；A 用 attempt=1 登记：无写权，看不到 B 的摘要。
> UPDATE report_jobs
> SET cancel_requested = false,
>     lease_expires_at = clock_timestamp() + interval '30 seconds'
> WHERE job_id = 'pg-job-demo-42' AND attempt = 2;
> BEGIN;
> SELECT job_id FROM report_jobs WHERE job_id = 'pg-job-demo-42' FOR UPDATE;
> EXECUTE record_processing(
>   'pg-job-demo-42', 1, 'pg-job-demo-42:report-progress:v1',
>   '55799e91985ab0123fa1b56b65fb4112ad1bd06e50945da075bfe1705f365817',
>   '{"jobId":"pg-job-demo-42","type":"report.processing"}'
> );
> COMMIT;
> DEALLOCATE record_processing;
>
> -- 只有当前 attempt=2 的成功更新命中时，才在同一事务创建 report.ready 意图。
> BEGIN;
> SELECT job_id FROM report_jobs WHERE job_id = 'pg-job-demo-42' FOR UPDATE;
> WITH completed AS (
>   UPDATE report_jobs
>   SET status = 'succeeded',
>       result_key = 'reports/42/attempt-2',
>       lease_expires_at = NULL
>   WHERE job_id = 'pg-job-demo-42'
>     AND status = 'running'
>     AND attempt = 2
>     AND cancel_requested = false
>     AND lease_expires_at > clock_timestamp()
>   RETURNING job_id, attempt
> )
> INSERT INTO job_effect_outbox(operation_key, job_id, attempt, request_sha256, payload)
> SELECT 'pg-job-demo-42:report-ready:v1',
>        job_id,
>        attempt,
>        'c4dd0f89af3442f1d58ade3561dc85ed51e5e458c7bc58873c2069d0fc97a27c',
>        '{"jobId":"pg-job-demo-42","reportId":42,"type":"report.ready"}'
> FROM completed
> RETURNING operation_key, attempt;
> COMMIT;
>
> -- A 在 B 成功后迟到完成：仍返回 0 行。
> BEGIN;
> SELECT job_id FROM report_jobs WHERE job_id = 'pg-job-demo-42' FOR UPDATE;
> UPDATE report_jobs
> SET status = 'succeeded', result_key = 'reports/42/attempt-1', lease_expires_at = NULL
> WHERE job_id = 'pg-job-demo-42'
>   AND status = 'running'
>   AND attempt = 1
>   AND cancel_requested = false
>   AND lease_expires_at > clock_timestamp()
> RETURNING job_id, status, attempt;
> COMMIT;
>
> -- 核实成功状态、对象引用与 ready 意图来自同一次提交。
> SELECT j.status, j.attempt, j.result_key, o.operation_key, o.attempt AS intent_attempt
> FROM report_jobs AS j
> JOIN job_effect_outbox AS o USING (job_id)
> WHERE j.job_id = 'pg-job-demo-42'
>   AND o.operation_key = 'pg-job-demo-42:report-ready:v1';
> ~~~

### 实例：BullMQ 的锁续期失效为什么会重复执行？

> [!info] BullMQ 6.7.5（2026-11-11 发布，核对于 2026-11-12）
> 自建 SQL 队列需要自己实现定时扫描、续租和错误重排。如果已经部署 Redis，又需要队列提供延迟执行和停滞恢复，可以用 BullMQ 接手队列这一层；业务提交仍要由目标系统确认，并多了一套 Redis 的持久化和可用性要求。低量任务若已靠数据库轮询满足延迟和负载要求，继续用 SQL 可以少维护一套系统。
>
> BullMQ 把 job 状态存在 Redis 里。worker 领取 job 时取得一把有时限的 Redis lock，处理期间要不断续期。进程异常退出、Redis 连接故障，或 CPU 密集工作把 Node.js 事件循环占满，都可能让续期没按时完成；随后 stalled checker 把 job 放回 waiting，让 worker 重新执行。停滞次数超过 `maxStalledCount`（该版本默认 1）后转入 failed。处理器抛出普通异常走 attempts/backoff 重试，锁丢失走 stalled 恢复，两者分开计数。
>
> 所以要监控 stalled 事件，并让 CPU 密集工作定期把控制权交还事件循环（见[Node.js 的工作实际在哪个线程上执行](#17.%20Node.js%20%E7%9A%84%E5%B7%A5%E4%BD%9C%E5%AE%9E%E9%99%85%E5%9C%A8%E5%93%AA%E4%B8%AA%E7%BA%BF%E7%A8%8B%E6%88%96%E8%BF%9B%E7%A8%8B%E4%B8%8A%E6%89%A7%E8%A1%8C%EF%BC%9F)）。调大 lock duration 只会推迟发现真正的崩溃，挡不住业务副作用重复。
>
> 如果业务状态仍以 PostgreSQL 的 job 行为准，Redis lock 就只影响 BullMQ 何时重投，既不授予也不撤销写权；写权仍由本章的状态与 attempt 栅栏决定。几个落地细节：每条 outbox 意图有稳定 UUID，加上 `outbox-` 前缀作为 BullMQ 自定义 job ID。官方文档要求自定义 ID 不能只由数字组成、不能含冒号；该版本源码会拒绝 `42` 和 `a:b`，但带前导零的 `0042` 能通过，不要依赖这种边缘行为。自定义 ID 只在所属 queue 内、且 job 仍被保留时去重；job 被移除后同一 ID 可以再次添加。Redis 的持久化要在部署时显式配置；若允许已确认的 job 丢失，就要能发现数据库里长期停在 `queued` 的 job 并重建唤醒。

### 本章产出与下一步

在成功分支里，`job-demo-731` 现在指向 B 上传的文件，`report.ready` 也已经提交。还有一件事留在数据库之外。broker 可能仍在等 worker 确认投递，relay 也可能还没收到自己的发布回执。下一章会沿这两条交接路径检验各自的证据。见[发布确认、消费者确认和业务完成各证明什么？](#44.%20%E5%8F%91%E5%B8%83%E7%A1%AE%E8%AE%A4%E3%80%81%E6%B6%88%E8%B4%B9%E8%80%85%E7%A1%AE%E8%AE%A4%E5%92%8C%E4%B8%9A%E5%8A%A1%E5%AE%8C%E6%88%90%E5%90%84%E8%AF%81%E6%98%8E%E4%BB%80%E4%B9%88%EF%BC%9F)。

> [!info]- 来源
> - `FOR UPDATE SKIP LOCKED` 跳过不能立即加锁的行、刻意提供不一致视图、适合类队列的多消费者领取：[PostgreSQL 18, SELECT — The Locking Clause](https://www.postgresql.org/docs/18/sql-select.html)，核对于 2026-11-12；行锁的持有到事务结束：[Explicit Locking](https://www.postgresql.org/docs/18/explicit-locking.html)。
> - **锁用于减少重复工作、在写入目标校验单调代次**（“栅栏：怎样挡住醒来的旧 worker？”）：[Martin Kleppmann, How to do distributed locking](https://martin.kleppmann.com/2016/02/08/how-to-do-distributed-locking.html)，2016-02-08，`Making the lock safe with fencing`。本例的接管生效点由应用事务定义。
> - `now()`/`transaction_timestamp()` 返回事务开始时间、`clock_timestamp()` 返回调用时刻：[PostgreSQL 18, Date/Time Functions §9.9.5 Current Date/Time](https://www.postgresql.org/docs/18/functions-datetime.html)，核对于 2026-11-12；另在 PostgreSQL 14.25 本地以“事务内 `pg_sleep(1)` 后比较两者”复核。
> - Read Committed 下并发 `UPDATE` 等锁后在新版本上重检条件；Repeatable Read 与 Serializable 需处理序列化失败：[PostgreSQL 18, Transaction Isolation §13.2](https://www.postgresql.org/docs/18/transaction-iso.html)。
> - 数据修改 CTE 把 `UPDATE ... RETURNING` 的实际行交给后续 `INSERT`；`ON CONFLICT` 与 `RETURNING` 只报告实际插入的行：[Data-Modifying Statements in WITH](https://www.postgresql.org/docs/18/queries-with.html)、[INSERT](https://www.postgresql.org/docs/18/sql-insert.html)。本章的领取 SQL、成功提交 SQL 与折叠块中的严格租期 SQL 均在 PostgreSQL 14.25 本地实跑。attempt、租约、栅栏与确认清单是应用合同，不由 PostgreSQL 定义。
> - BullMQ 6.7.5：[Important Notes](https://github.com/taskforcesh/bullmq/blob/v6.7.5/docs/gitbook/bull/important-notes.md)、[Stalled Jobs](https://github.com/taskforcesh/bullmq/blob/v6.7.5/docs/gitbook/guide/workers/stalled-jobs.md)（至少一次运行、锁续期、事件循环阻塞、达到上限后失败）；[WorkerOptions](https://github.com/taskforcesh/bullmq/blob/v6.7.5/src/interfaces/worker-options.ts)（`maxStalledCount` 默认 1）；[Retrying failing jobs](https://github.com/taskforcesh/bullmq/blob/v6.7.5/docs/gitbook/guide/retrying-failing-jobs.md)；[Job IDs](https://github.com/taskforcesh/bullmq/blob/v6.7.5/docs/gitbook/guide/jobs/job-ids.md) 与版本源码 [job.ts](https://github.com/taskforcesh/bullmq/blob/v6.7.5/src/classes/job.ts#L1278-L1289)（自定义 ID 的约束与去重范围）；[Going to production](https://docs.bullmq.io/guide/going-to-production)（Redis 持久化需显式配置）；[v6.7.5 release](https://github.com/taskforcesh/bullmq/releases/tag/v6.7.5)。核对于 2026-11-12。
> - Amazon S3 条件写（`If-None-Match: *` 防覆盖同名对象）：[Conditional writes](https://docs.aws.amazon.com/AmazonS3/latest/userguide/conditional-writes.html)，核对于 2026-11-12；本章的栅栏不依赖它。
## 44. 发布确认、消费者确认和业务完成各证明什么？

上一章里，B 提交了 `job-demo-731` 的结果。假如这时连接断了、broker 没看到 worker 的确认，它可能把同一条消息再投一次。要解释为什么再投也不会再做一份报表，需要分清 relay 向 broker 发布、worker 提交结果、worker 确认投递这三件事。先沿通用交接路径看证据，再用 RabbitMQ 4.4 说明具体做法。

### 三个事实，由三个不同的组件观察

下图追踪一次导出从受理到确认投递的交接。第 1、2、5 格分别标出持久受理、发布回执和业务提交的证据。第 4 格说明 worker 确认领取事务已提交后才开始执行，第 6 格是发给 broker 的消费者确认。右栏列出各段的观测信号，①–④ 对应后文的故障位置。

![交接链从 API 受理、relay 发布、broker 队列、worker 领取、成功提交到 ACK；每段标出证据与观测信号，四个红圈标出崩溃点](../../engineering-foundations/services/resources/queue-handoff-chain.svg)

publisher confirm (发布确认) 表示 broker 已按自己的契约处理这次发布。业务完成要看 job 行成功提交。consumer acknowledgement (消费者确认，ACK) 则让 broker 结束这一次投递。应用可以在成功、失败、取消或持久安排下一轮之后发 ACK，具体要看这条投递还有没有工作需要推动。

数据库和 broker 之间也没有共享的原子事务。outbox (事务发件箱) 消除的只是“数据库已提交、进程却在发布前崩溃”这一个缺口（见[耗时任务怎样被持久受理](#41.%20%E8%80%97%E6%97%B6%E4%BB%BB%E5%8A%A1%E6%80%8E%E6%A0%B7%E6%8C%81%E4%B9%85%E5%8F%97%E7%90%86%EF%BC%8C%E5%94%A4%E9%86%92%E6%B6%88%E6%81%AF%E6%80%8E%E6%A0%B7%E8%A1%A5%E6%8A%95%EF%BC%9F)），relay 和 worker 仍然必须容忍重复。因此本领域不把“最终业务效果只发生一次”简称为 exactly-once (恰好一次)：它靠的是数据库里的状态条件、幂等键、远端的去重约定和恢复路径，而不是哪一层的某一次确认。

同一个 `job-demo-731` 可以有多次发布和多次投递。消息正文一直用 job ID 指向任务，relay 用 `intent_id` 回写它负责的那轮唤醒意图，broker 的发布回执和消费者确认则各有这次交接自己的编号。

### publisher confirm 只回答“broker 收下了没有”

只等客户端的发送调用返回，relay 至多知道消息已交给客户端库或套接字，无法判断 broker 是否已接收。若据此把 outbox 标为已发，断连可能让消息彻底丢失。需要可恢复投递时，要继续关联本次发布和 broker 的确认。可以丢失的诊断消息可以省掉这段等待。

publisher confirm 覆盖的只是 relay 到 broker 这一段。它有两个固有的局限：

- **回执可能丢失。** broker 已经收下消息，confirm 却在网络里丢了，relay 分不清“没收到”和“收到了但回复丢了”。为了不丢消息只能重发，于是同一个 job 可能出现多条消息。
- **“收下”不等于“送到了该去的地方”。** broker 接收后要按路由规则把消息放进队列；消息可能进了零个队列，也可能进了一个兜底队列。confirm 是否涵盖路由结果，取决于 broker 和发布选项。

所以 relay 只有在本次 confirm 已核实、路由符合预期、持久性条件满足时，才把对应的 outbox 意图标为 `published`。`published` 只是 relay 自己的记录，不是 worker 开始执行的前提：broker 完全可能先把消息投递给 worker，relay 之后才收到 confirm 去回写 outbox。

> [!info] 实例：RabbitMQ 4.4 的发布确认（核对于 2026-11-12）
> - 要在发布用的 channel 上显式开启 confirm（AMQP 0-9-1 的 `confirm.select` 或客户端库的对应 API）。`mandatory` 标志不会开启 confirm，它只决定消息无法路由时是否退回。
> - exchange 按 binding 把消息路由到零个或多个 queue，confirm 本身不保证路由成功。带 `mandatory` 的不可路由消息会**先**收到 `basic.return`，**再**收到 confirm ACK，所以同一次发布的 return 和 confirm 必须合起来判断。
> - 收到 confirm ACK 且没有 return，也只说明消息至少进了一个 queue：alternate exchange (备用交换器) 可能把它送去了别处，所以要事先核验 exchange、binding 和目标 queue。
> - 持久性：classic durable queue 中的 persistent 消息在写入磁盘后才确认；quorum queue 在多数副本接受后才确认。放进 durable queue 的 transient 消息即使写过盘，节点重启时也会丢；要在重启后保留，队列和消息都必须是持久的。

### relay 怎样判定一次发布已完成？

RabbitMQ 的 channel 是同一连接内用于发送和接收协议消息的逻辑通道。发布确认带本通道的发布序号，退回通知 `basic.return` 却不带该序号。如果同一通道同时发多条，relay 还要靠其他身份将退回与本次发布对应。低量的报表队列先让每条 channel 一次只等一条的回执。它用逐条等待的代价换取简单的对应关系。

本例的做法是：

1. relay 读取一条 `pending` 的 outbox 意图，用开启 confirm 的 channel 和 `mandatory=true` 发布 job ID。用哪条 channel、confirm 序号是多少，保存在内存中以匹配回执。数据库回写仍以 `intent_id` 为条件。
2. 每条 publisher channel 同一时刻只保留一次在途发布。confirm 的 ACK/NACK 带 channel 上的发布序号，还可能用 `multiple=true` 一次确认之前的多个序号；`basic.return` 则不带序号。只有一次在途时，return 只可能属于当前这次发送，relay 仍要核对 channel 和序号。
3. 只有本次 confirm ACK 已按 channel 和序号核实、没有本次的 `basic.return`、目标拓扑已核验、持久性条件满足，才把这条意图标为 `published`。
4. 遇到 NACK、return、channel 异常或关闭、confirm 迟迟不来，都保留这条意图为 `pending`。结果不明时，先关闭并弃用旧 channel，再用新 channel 重发。

这样仍消除不了“broker 已接受、数据库还没回写”造成的重复：broker 不会按业务 job ID 替应用去重。worker 一侧依靠上一章的条件领取处理重复。

![交接链第 2 段的展开：outbox 意图经 relay 发布到 RabbitMQ；每条 channel 只保留一条在途发布，以本次 return 与 confirm 决定意图能否标为 published](../../engineering-foundations/services/resources/queue-publish-confirm.svg)

### consumer ACK 的规则

broker 把消息发给 worker 后，可以在尚未确认期间保留它。在 worker 中途断开时，这次 delivery (投递) 还有机会回来。worker 要判断何时可以让 broker 结束这次投递。

1. **ACK 之前，数据库里必须已有终态或可恢复的后续路径。** 这就是上一章清单的总结。成功分支是：条件领取 → 写 attempt (执行尝试) 私有对象 → 条件提交 `succeeded`、对象键和 `report.ready` 意图 → 确认提交成功 → ACK。
2. **用这次投递自己的标识确认。** ACK 针对的是投递，不是业务对象，不能拿 job ID 代替。并行处理多条消息时，逐条确认，不要一次确认“这之前的全部”，否则会把还没完成的工作一并确认掉。
3. **ACK 可能丢。** 确认通常是 worker 发给 broker 的单向消息，broker 不逐条回执。发出后连接断开，ACK 是否到达就是未知的；消息若被重投，下一位 worker 照样按 job 状态判断。

自动确认省掉逐条发送 ACK，适合允许丢弃的通知。broker 在发出消息时就视为已交付，worker 若在持久化结果之前崩溃，broker 不会重投。报表必须可恢复，所以等结果或接管路径已经持久化之后再确认。手动确认还要处理未确认的投递和重放。

![交接链第 4–6 段的展开，成功分支：worker 条件领取，写私有对象，同一事务提交成功状态、对象键与 ready 意图，最后单条 ACK](../../engineering-foundations/services/resources/queue-consumer-ack.svg)

> [!info] 实例：RabbitMQ 4.4 的消费者确认（核对于 2026-11-12）
> - 用接收该消息的 channel 上的 delivery tag 确认；并行处理时 `multiple=false`。`multiple=true` 会连带确认该 channel 上更早的所有未确认投递。
> - `basic.ack` 是单向消息，broker 不回执。
> - 手动确认模式下，未确认的投递在 channel 或 connection 关闭后重新入队；这是 RabbitMQ 的行为，不能推广到所有 broker。

### 每种 job 状态下，这条投递怎样处理？

收到消息时，worker 用 job ID 查询数据库。有些行描述刚收到投递时看到的状态，有些描述 worker 拿着原投递、完成一次写入后看到的结果。遇到提交结果不明，先查持久状态，再按表回到已核实的落点。

| 读到的 job 状态 | worker 的动作 | 何时 ACK 这条投递 |
| --- | --- | --- |
| `queued` 且已到 `available_at`，待领取 | 有空物理执行槽才条件领取，拿不到槽则保留或归还投递 | 领取成功后继续处理，领取失败则重读状态 |
| `queued` 但未到 `available_at`（早到的重复） | 不能越过退避提前运行 | 到期唤醒已持久安排好时才 ACK；否则延后或保留未确认 |
| `running`、租约有效、属于别人 | 不另起并行 attempt | 确认有独立、持久的租约恢复器时才 ACK；否则保留或延后 |
| `running`、租约已过期、恢复器未提交接管 | 不自己给 attempt 加一 | 不 ACK；等恢复器提交取消、失败或重排 |
| 手上是上一轮投递，已确认重排写下 `queued`、等待槽和新 outbox | 由新的唤醒意图接力 | 可 ACK 原投递 |
| 手上是旧 attempt 的投递，查到后继 attempt 已领取且租约有效 | 后继执行者接力 | 有可靠的独立租约恢复路径时可 ACK |
| `succeeded`、`failed`、`cancelled` | 不再计算，不覆盖结果 | 终态和必要的清理或保留决定已持久后 ACK |
| 自己的成功提交返回一行且 `COMMIT` 确认 | — | 立即 ACK |
| 自己的成功提交零行，或 `COMMIT` 结果未知 | 在新连接上重读 job 与 outbox | 按重读结果回到上面各行；查清之前不 ACK |
| 消息格式错误，或对应不到有效 job | 不能无限重排 | 隔离到 dead-letter queue (死信队列，DLQ) 或走会告警的拒绝路径 |

可重试的失败、取消和恢复器接管各自怎样把 job 推到上表的某一行，见[任务失败、被取消或 worker 失联后怎样收尾](#46.%20%E4%BB%BB%E5%8A%A1%E5%A4%B1%E8%B4%A5%E3%80%81%E8%A2%AB%E5%8F%96%E6%B6%88%E6%88%96%20worker%20%E5%A4%B1%E8%81%94%E5%90%8E%EF%BC%8C%E6%80%8E%E6%A0%B7%E6%94%B6%E5%B0%BE%E8%80%8C%E4%B8%8D%E9%87%8D%E5%A4%8D%E4%B9%9F%E4%B8%8D%E7%95%99%E5%AD%A4%E5%84%BF%EF%BC%9F)。

### 在不同时刻崩溃，系统会落在哪里？

沿开头图的编号走一遍。每次先看哪一项已持久化，再看谁还能继续。

1. **① 发布回执丢失。** broker 已收消息，relay 看到的意图仍是 `pending`。relay 再发一次，出现两条携带同一 job ID 的消息，领取仍由数据库裁决。
2. **② 结果提交前 worker 崩溃。** RabbitMQ 可以重投未确认的消息。新 worker 先读 job，若仍是 `running` 就按租约处理，等已有执行落定或恢复器提交接管。
3. **③ 成功已提交，ACK 是否送达未知。** 即使 RabbitMQ 再投，后来的 worker 也会看到 `succeeded` 和结果引用，可以结束这次投递。
4. **④ 提前 ACK。** 如果 worker 在成功提交前已经让 broker 删除消息，再崩溃时就不能靠重投唤醒。只剩独立的租约扫描能发现停住的 `running`。

### prefetch 限制的是什么？

prefetch (预取上限) 限制消费者手上未确认的投递总数，其中既有正在处理的，也有已收到但还没开始的。本例每进程有 8 个物理执行槽。若已经占满，再把投递压进进程也只能等待，能做多少仍由执行槽和下游资源决定。

预取设得过大，只是把等待从 broker 挪进 worker 的内存；worker 停机时，还会有更多已投递、未确认的工作需要回收。

**已预取但尚未开始的投递，必须有归还的路径。** worker 没有空闲执行槽、或正在关停时，它手上可能压着几条还没开始的投递。这些投递要么在连接关闭时由 broker 自动重新入队，要么由 worker 显式退回。这里的“退回”只是把一条**还没开始处理**的投递还给 broker；它和“处理失败后靠重新入队来重试”是两回事，后者为什么不可取，见收尾一章。关停时的完整顺序见[服务进程收到停止信号后怎样排空工作](#21.%20%E6%9C%8D%E5%8A%A1%E8%BF%9B%E7%A8%8B%E6%94%B6%E5%88%B0%E5%81%9C%E6%AD%A2%E4%BF%A1%E5%8F%B7%E5%90%8E%EF%BC%8C%E6%80%8E%E6%A0%B7%E6%8E%92%E7%A9%BA%E5%B7%A5%E4%BD%9C%E5%B9%B6%E5%AE%89%E5%85%A8%E9%80%80%E5%87%BA%EF%BC%9F)。

> [!info] 实例：RabbitMQ 4.4 的预取与归还（核对于 2026-11-12）
> - AMQP 0-9-1 的 `basic.qos(count)` 在 RabbitMQ 中按每个 consumer 分别生效。同一 channel 上三个 consumer 各设 4，合计可有 `3 × 4 = 12` 条未确认投递。`0` 表示不限；consumer 没有显式设置时，broker 可能套用管理员配置的默认值。按整个 channel 计算的 global QoS 从 4.3 起弃用并默认禁用。
> - `basic.cancel` 只阻止后续分发，不会丢弃或重排已经发出、尚未确认的投递。关闭 channel 会把其中未确认的投递自动重新入队；保留 channel 时，也可以用 `basic.reject` 或 `basic.nack` 并设 `requeue=true` 显式退回。

### 先进先出不等于先完成

FIFO (先进先出) 约束的是排队或投递顺序。先领取的报表如果更大，可能晚于后一份结果提交。若业务要求同一个报表的状态依序生效，要规定顺序键和提交顺序，再按键串行处理，或用持久业务序号约束写入。Kafka 的分区也只提供读取顺序，要另给业务提交加约束。见[Kafka 分区与偏移](#45.%20%E6%80%8E%E6%A0%B7%E7%94%A8%20Kafka%20%E5%88%86%E5%8C%BA%E4%BF%9D%E5%BA%8F%E3%80%81%E6%8E%A8%E8%BF%9B%E5%81%8F%E7%A7%BB%EF%BC%8C%E5%B9%B6%E5%9C%A8%E5%86%8D%E5%9D%87%E8%A1%A1%E5%90%8E%E5%AE%89%E5%85%A8%E6%8E%A5%E6%89%8B%EF%BC%9F)。

### 怎样分段观测这条链路？

先把信号放回图的右栏。例如 broker 队列很浅，`pending` 意图的最老年龄却在增长，先查 relay 到 broker 的发布路径。若意图已发布、未确认数偏高，再看执行槽、连接池等待，以及是否有被栅栏但仍占资源的 attempt。

读这些信号的几条要点：

- 即使队列还在接收消息，**最老消息年龄**持续上升，就说明结果在变慢。
- broker 积压很低，不能说明系统空闲：outbox 里尚未发布的意图、数据库里的 `queued` job 都可能在堆积。
- broker 还在接收，不代表 worker 有处理能力。
- worker 发出 ACK，只说明应用到达了自己选定的处理边界，不等于用户后来下载到了报表。

用户结果怎样定义成 SLI、发布后的故障怎样从这些信号走到根因，见[怎样用用户结果衡量一个服务](#59.%20%E6%80%8E%E6%A0%B7%E7%94%A8%E7%94%A8%E6%88%B7%E7%BB%93%E6%9E%9C%E8%A1%A1%E9%87%8F%E4%B8%80%E4%B8%AA%E6%9C%8D%E5%8A%A1%EF%BC%8C%E5%B9%B6%E5%86%B3%E5%AE%9A%E8%BF%98%E8%83%BD%E4%B8%8D%E8%83%BD%E6%94%BE%E9%87%8F%EF%BC%9F)和[发布后用户结果变坏，怎样定位并确认恢复](#62.%20%E5%8F%91%E5%B8%83%E5%90%8E%E7%94%A8%E6%88%B7%E7%BB%93%E6%9E%9C%E5%8F%98%E5%9D%8F%EF%BC%8C%E6%80%8E%E6%A0%B7%E4%BB%8E%E4%BF%A1%E5%8F%B7%E8%B5%B0%E5%88%B0%E6%A0%B9%E5%9B%A0%E5%B9%B6%E7%A1%AE%E8%AE%A4%E6%81%A2%E5%A4%8D%EF%BC%9F)。

### 本章产出与下一步

收到旧投递时，worker 可以找已经提交的终态或下一轮安排。接下来先看一条支线。需要保留每次状态变化供另一个消费者回放时，Kafka 用分区日志和组进度来接力。见[Kafka 分区与偏移](#45.%20%E6%80%8E%E6%A0%B7%E7%94%A8%20Kafka%20%E5%88%86%E5%8C%BA%E4%BF%9D%E5%BA%8F%E3%80%81%E6%8E%A8%E8%BF%9B%E5%81%8F%E7%A7%BB%EF%BC%8C%E5%B9%B6%E5%9C%A8%E5%86%8D%E5%9D%87%E8%A1%A1%E5%90%8E%E5%AE%89%E5%85%A8%E6%8E%A5%E6%89%8B%EF%BC%9F)。主线随后回到 `job-demo-731`，说明失败、取消和失联时，谁能提交终态或下一轮。见[任务失败、被取消或 worker 失联后怎样收尾](#46.%20%E4%BB%BB%E5%8A%A1%E5%A4%B1%E8%B4%A5%E3%80%81%E8%A2%AB%E5%8F%96%E6%B6%88%E6%88%96%20worker%20%E5%A4%B1%E8%81%94%E5%90%8E%EF%BC%8C%E6%80%8E%E6%A0%B7%E6%94%B6%E5%B0%BE%E8%80%8C%E4%B8%8D%E9%87%8D%E5%A4%8D%E4%B9%9F%E4%B8%8D%E7%95%99%E5%AD%A4%E5%84%BF%EF%BC%9F)。

> [!info]- 来源
> - RabbitMQ 4.4（官方 Release Information 标为 2026-10-20 发布，核对于 2026-11-12）：[Consumer Acknowledgements and Publisher Confirms](https://www.rabbitmq.com/docs/confirms)，confirm 与 ACK 的方向、delivery tag 的 channel 范围、发布序号与 `multiple`、持久消息与 quorum queue 的确认时机、不可路由消息先 `basic.return` 后 confirm ACK、手动与自动确认、关闭 channel/connection 后未确认消息重新入队，以及 [Negative Acknowledgement and Requeuing](https://www.rabbitmq.com/docs/confirms#consumer-nacks-requeue)；[AMQP 0-9-1 extended specification](https://github.com/rabbitmq/amqp-0.9.1-spec/blob/main/xml/amqp0-9-1.extended.xml)，`basic.return` 不含 confirm 序号；[Java client unroutable handling](https://www.rabbitmq.com/client-libraries/java-api-guide#unroutable)；[Reliability Guide](https://www.rabbitmq.com/docs/reliability)，故障中途状态与重发；[Consumer Prefetch](https://www.rabbitmq.com/docs/consumer-prefetch)，per-consumer QoS、`0` 不限、可配置默认值、4.3 起 global QoS 弃用并默认关闭；[Consumers: Cancelling a consumer](https://www.rabbitmq.com/docs/consumers#cancelling-a-consumer-unsubscribing)，`basic.cancel` 不重排已发出的未确认投递；[Release Information](https://www.rabbitmq.com/release-information)。队列副本、持久性、exchange/binding/alternate exchange 与客户端 API 仍须按实际部署核实。
> - RabbitMQ 的 channel 在连接之上提供独立的逻辑通道。[RabbitMQ Channels](https://www.rabbitmq.com/docs/channels#basics)。
> - 三个事实的划分、job 状态与 ACK 的对照表、分段观测清单是本主线的应用契约与工程推论。见[持久 job 状态机](#job%20%E7%8A%B6%E6%80%81%E6%9C%BA%E4%B8%8E%20outbox%20%E5%90%84%E6%9C%89%E8%87%AA%E5%B7%B1%E7%9A%84%E7%94%9F%E5%91%BD%E5%91%A8%E6%9C%9F)。
> - 逐条等待、批量等待与异步处理 publisher confirms 的取舍：[RabbitMQ, Reliable Publishing with Publisher Confirms](https://www.rabbitmq.com/tutorials/tutorial-seven-java)，Strategy #1–#3。此处只借用等待与关联方式。
## 45. 怎样用 Kafka 分区保序、推进偏移，并在再均衡后安全接手？

只靠消息唤醒导出 worker 时，[工作队列](#44.%20%E5%8F%91%E5%B8%83%E7%A1%AE%E8%AE%A4%E3%80%81%E6%B6%88%E8%B4%B9%E8%80%85%E7%A1%AE%E8%AE%A4%E5%92%8C%E4%B8%9A%E5%8A%A1%E5%AE%8C%E6%88%90%E5%90%84%E8%AF%81%E6%98%8E%E4%BB%80%E4%B9%88%EF%BC%9F)可以在收到 ACK 后删除该条投递对应的消息。要用历次状态变化重建报表视图，便得另存历史。Kafka 按保留策略把记录留在分区日志里，各消费者组分别保存读取位置，让在线和重建流程复用一份历史。代价是要管理日志保留、分区内顺序与读取进度。版本相关行为见标注 Kafka 4.4 的说明。

### 案例：报表 42 的状态事件流

前面的队列只送 job ID，worker 要去数据库查最新状态。现在换一个目标，保留报表 42 的显示历史，以便在线读状态，也能事后从记录重建查询表。报表服务依次发布 `queued`、`rendered`、`ready` 三条展示状态，用 `seq=1、2、3` 表达业务顺序，每条各带稳定的 `event_id`，用来识别重发的同一事件。展示表独立于导出 job 的状态机。

消费方有两个：

- 在线消费者把记录写进数据库里的 projection (投影)，也就是供查询的报表状态表；
- 值班时，另一个消费者把同一份投影重建到一张新表。

两者属于两个 consumer group (消费者组)：`G-live`（在线组）和 `G-rebuild`（重建组），各自维护自己的读取位置。文中的 offset (偏移量) 都是讲解用的位置，不是线上测量值。

下图先看同一份日志交给谁。在线组落后或向前读时，重建组仍能从自己的位置继续。接下来再看同一报表的三条记录怎样进到这份日志，以及两组各自用什么证据保存进度。

![同一分区由在线组与重建组各自读取，两组的位置互不影响](../../engineering-foundations/services/resources/partition-groups.svg)

### 分区保证哪种顺序？

如果所有事件都要共享一个可重放的顺序，可以用单分区。但报表 42 和报表 17 的处理互不依赖，传统消费者组用单分区也只能分配给一位成员。要让独立报表并行，可以按报表键把一个 topic (主题) 的记录分发到多条 partition (分区) 日志。每条日志保留追加顺序，由分区 leader (主副本) 决定追加位置，offset 只标识该分区内的位置。代价是要分别管理分区和进度，并接受跨分区没有全局次序。

本例固定 3 个分区，一个生产者按业务序号串行发送：

| 分区与 offset | key | 业务序号 | 记录 |
| --- | --- | ---: | --- |
| `report-events / P0 / 40` | `report-42` | 1 | `queued` |
| `report-events / P0 / 41` | `report-42` | 2 | `rendered` |
| `report-events / P0 / 42` | `report-42` | 3 | `ready` |
| `report-events / P2 / 18` | `report-17` | 1 | `queued` |
| `report-events / P2 / 19` | `report-17` | 2 | `ready` |

看表中的 `report-42`。第一条在 P0 的 offset 40，业务序号却是 1。offset 由 Kafka 分配，描述这条记录写进哪一个位置。`seq` 由业务方分配，描述这次状态更新应该排在哪里。本例的生产者按 `seq` 串行发送，两种顺序刚好一致。若多个生产者并发发同一个 key，Kafka 仍会按收到并追加的次序交付，消费者要靠业务序号检查缺口和旧更新。表末的报表 17 只用来对照不同 key 的分区选择。

### key 怎样决定分区，扩分区为什么会打乱顺序？

默认分区器按 key 序列化后的字节选分区：分区数、序列化方式和分区策略都不变时，同一个 key 总落进同一个分区。

> [!info] Kafka 4.4 Java 生产者的默认路由（核对于 2026-11-13）
> 默认的 `BuiltInPartitioner` 对 key 的字节计算 `toPositive(murmur2(keyBytes)) % partitionCount`。前提：key 按 UTF-8 序列化，没有覆盖 `partitioner.class`，发送时没有显式指定分区，`partitioner.ignore.keys=false`（默认）。按 Kafka 4.4.0 的 `Utils.murmur2` 复算：`report-42` 的正值 hash 为 `1051128390`，模 3 得 0，进 P0；`report-17` 为 `417961679`，模 3 得 2，进 P2。换用自定义分区器、改变字节编码或忽略 key，都可能改变映射。

**扩分区可能改变映射。** 其他条件不变，把分区数从 3 改成 4。`1051128390 % 4 = 2`，`report-42` 之后的记录会进 P2。`417961679 % 4 = 3`，`report-17` 则转到 P3。P0 里原有的 40、41、42 留在 P0。若 P2 的新记录先被处理，两个分区各自的 offset 给不出报表 42 的业务先后，应用就要用 `seq` 跨过切换边界。

如果变更分区数时必须保序，就要安排一个可验证的迁移边界：先暂停这个 key 的新发送，等旧分区里已发布的记录处理到约定的序号，再切换路由；消费者仍校验 `seq`，发现缺口就等待或修复。换一个自定义分区器，并不能让两个分区的日志获得全局顺序。

### 消费者组怎样分工？

在同一个传统消费者组里，每个分区在任一时刻只分配给组内一位成员。所以 3 个分区最多带来 3 路分区级并行；组里再加第四个消费者，它只会闲着，不会多出第四个分区。

不同的组各自从自己的位置读同一份日志：`G-rebuild` 读到哪里，不会移动 `G-live` 的 offset。

> [!info] Kafka 4.4 的 share group
> 若同一分区里还有独立任务积压，上面闲着的第 4 位成员仍分不到工作。Kafka 4.4 的 share group (共享组) 沿用分区日志，改用限时领取锁与逐条确认，让同一分区的记录可以分给多个成员。应用要处理超时后重投，也要能容忍同分区的记录乱序完成。报表状态必须保序时，可以继续让传统消费者组按分区串行处理。共享组能增加可调度的成员，吞吐仍取决于负载与每项工作的成本。

### 生产者的确认与重试各证明什么？

生产者发出 `ready` 后，若只把写到本地客户端当作成功，服务可能在记录进入 Kafka 前就停了。`acks` 规定发送方要等哪一级的 broker 回执。消费者是否已把 `ready` 写成查询结果，随后还要看数据库。

| 配置 | 成功的含义 | 仍要考虑的情况 |
| --- | --- | --- |
| `acks=0` | 不等 broker 响应 | 连 broker 收没收到都不知道，也就无从判断要不要重试 |
| `acks=1` | 分区 leader 已写入自己的日志 | leader 在复制给 follower (从副本) 之前故障，记录可能丢失 |
| `acks=all` | 当前 in-sync replicas (同步副本集，ISR) 全部确认 | 只等当前 ISR，不等 `replication.factor` 规定的全部副本；若持有已确认数据的副本全部永久丢失，确认本身救不回数据 |

副本故障后谁能接任 leader，还取决于集群配置：`replication.factor`、`min.insync.replicas`、是否启用 eligible leader replicas (合格主副本，ELR)，以及持有已提交记录的副本是否存活。不能只凭 `acks=all` 推断副本丢失后的结果。

> [!info] Kafka 4.4 的 ELR（核对于 2026-11-13）
> 若 ISR 里已无可用副本，只从 ISR 选主就得等副本恢复。直接找一个落后的副本接任又可能丢失已确认的记录。ELR 允许从 ISR 之外挑仍有资格安全接任的副本。启用后，ISR 数量低于 `min.insync.replicas` 时，高水位（已提交记录的可读边界）暂停推进，协调器另记一份有资格接任的副本名单。所有安全候选都不可用时，分区仍要等待。Kafka 4.4 新集群默认启用。

**生产者幂等只管协议层的重试。** 生产者超时时，它不知道请求是在追加之前还是之后失去响应。producer idempotence (生产者幂等) 用生产者 ID 和每个分区上的批次序号，去掉**同一次发送**在客户端重试时产生的重复。若关闭幂等、又启用重试并允许同一连接上有多个未确认请求，较早的批次重试时，后发的批次可能先写入，顺序就乱了。即使幂等工作正常，它也分辨不了应用两次调用 `send` 是不是同一个业务事件：应用拿到不确定的结果后重新发布，仍要靠业务 `event_id` 去重，或先查是否已发布。

> [!info] Kafka 4.4 的生产者幂等默认值
> 没有冲突配置时默认开启幂等，它要求 `acks=all`、启用重试，且 `max.in.flight.requests.per.connection <= 5`。

### 数据库写入和偏移提交之间崩溃，会怎样？

设 `G-live` 从已保存的位置 40 读取 P0 的 `queued`。处理完这一条后，需要写下两件事。PostgreSQL 保存投影里的新状态，Kafka 保存下次从 41 继续的位置。这两项各自提交，进程可能在中间停下。

| 崩溃时点 | 数据库里的状态 | 恢复起点 | 结果 |
| --- | --- | --- | --- |
| 数据库事务已提交，Kafka offset 尚未提交 | 事件 40 的效果已持久 | 仍从 40 开始 | 40 被重放；数据库要在同一本地事务里按 `event_id` 去重（inbox 或唯一键），或让下文的快照条件更新成为空操作 |
| Kafka 已提交 41，数据库事务还没提交 | 事件 40 的效果不存在 | 从 41 开始 | 40 不会再被交付，投影漏掉这次更新 |

所以写外部数据库的消费者通常**先提交数据库事务，再提交 offset**，接受“至少一次”处理和可能的重放，并关闭自动提交（`enable.auto.commit=false`），否则后台自动提交可能抢在数据库事务之前。数据库提交成功但响应丢了，就重新查 inbox 或投影，再安全地重放；Kafka offset 提交成功，也证明不了数据库已提交。无论两步谁先谁后，中间的崩溃窗口都消除不了，做不到“两边恰好各成功一次”。

### 提交的 offset 为什么是“下一个要读的位置”？

假设一次 `poll()` 把 40、41、42 一起交给 Java 消费者。应用手里有了三条待处理记录，可以再向 Kafka 取下一批，但重启后从哪条补做，需要另一个持久位置。

- `position` (当前位置)：这个消费者下一次要取的位置，每次 `poll()` 交付记录后就前进；
- committed offset (已提交偏移)：持久保存的位置，进程重启或分区重新分配后从这里恢复。

`poll()` 把记录交给应用，不代表数据库处理已完成；本地 `position` 也不能直接当成可以安全提交的进度。提交的值是**下一条要处理的记录的 offset**：处理完 40，提交 41，表示下次从 41 继续。

假如 40、41、42 都已交付，`position` 可能已经是 43；但只要异步 worker 还没处理完 40，安全的持久进度就仍是 40，即最早未完成的那条。提交得更靠后，崩溃恢复时就会跳过它。

![当前位置可以领先于最早未完成的记录；提交位置只越过连续完成的前缀](../../engineering-foundations/services/resources/offset-prefix.svg)

同一分区的记录若交给多个 worker 并行处理，就要按**交付顺序**维护“连续完成前缀”：从最早交付的记录数起，中间没有未完成记录的那一段。

- 41、42 已完成，40 仍在运行：可提交位置保持 40；等 40 完成，才推进到 43。
- 40、42 已完成，41 仍在运行：安全位置是 41。

worker 把处理结果交回消费者线程，由该线程负责 `poll()`、分区分配、合并连续前缀和提交。Java 的 `KafkaConsumer` 要从同一个消费者线程使用。下面只处理完了 40，41 尚未完成，消费者也仍拥有 P0，因此显式提交 41。

```java
consumer.commitSync(Map.of(
    new TopicPartition("report-events", 0),
    new OffsetAndMetadata(41L)
));
```

不要用无参的 `commitSync()`：它提交的是最近一次 poll 之后的位置，可能是 43，而 40 还没写进数据库。分区一旦被收回，旧分配下迟到的完成通知也不能计入新分配的前缀。

### offset 有空洞时怎样推进？

offset 整数不一定连续：日志压缩会删掉同一 key 的旧记录；`read_committed` 隔离级别会隐藏已中止事务的记录；事务控制标记也占用 offset。假设应用实际只收到 40 和 42，41 不可见：完成 40 后，下一条要处理的可见记录就是 42，不必等不存在的 41；此时提交 41 只是给出一个稍早的扫描起点，读取时会自动越过空洞。

这里的连续前缀沿的是 Kafka 交付给应用的顺序。若看到的是业务 `seq` 缺口，则要按业务定义决定是否等缺失事件或重建状态。比如只收到 42 的完整 `ready` 快照时能否使用它，要看投影允许覆盖旧状态，还是每一步都要执行。

另外，`read_committed` 只读到 last stable offset (最后稳定偏移) 为止，也就是第一个尚未结束的事务之前，所以消费者可能暂时看不到日志末尾的记录。

### 并行写库时，顺序怎样守住？

连续完成前缀只约束**恢复位置**，不会让数据库写入自动按业务序号发生。并行 worker 若先写 `seq=2 rendered`、再写 `seq=1 queued`，投影就会倒退。按 `event_id` 去重只防同一事件重复生效，纠正不了不同事件之间的乱序。

如果投影保存的是**可以被更新的完整快照直接替换**的状态，可以用业务序号拒绝旧快照。本例先建好一行 `report_id = 42, last_seq = 0`（`last_seq` 不为空），每条记录都携带完整状态：

```sql
UPDATE report_projection
SET status = :status, last_seq = :seq
WHERE report_id = :report_id AND last_seq < :seq;
```

先应用 `seq=2 rendered`、再应用 `seq=3 ready` 之后，迟到的 `seq=1 queued` 只会更新零行，投影保持 `ready / 3`。这条旧快照已被更新的快照取代，所以这里的零行是一次**成功的空操作**；它完成后，offset 40 才算处理完，连续前缀才能前进。

这种写法**只适用于可以跳过中间状态的完整快照**。如果 `queued → rendered → ready` 每一步都有不可省略的副作用，就要按 `reportId` 顺序处理，或者要求 `seq = last_seq + 1`、把缺口留着等补齐，不能用 `last_seq < seq` 假装每步都执行过了。

### 再均衡怎样拒绝旧成员的提交？

机器退出或新成员加入时，组需要重新安排分区；两次 `poll()` 的间隔超过上限也可能失去分配，这个过程叫 rebalance (再均衡)。下面用 classic 组协议和 eager (整体撤销式) 分配器。原成员 C1 持有 P0，已提交位置是 40。C2 加入后，组协调器把 generation (代次) 从 5 推进到 6，分配 P0 给 C2。两种断点决定 C2 要不要重做 40。

| C1 的提交时机 | 提交结果 | C2 的起点 |
| --- | --- | --- |
| C1 停止派发，等 offset 40 的数据库事务确认成功，在代次 5 仍有效时提交 41 | 持久位置变为 41 | 从 41 开始 |
| 带旧代次 5 的提交请求在代次 6 生效后才到 | coordinator 拒绝：成员仍被识别时报 `ILLEGAL_GENERATION`，已被移出时先报 `UNKNOWN_MEMBER_ID`；持久位置仍是 40 | 从 40 重放 |

拒绝的依据是 C1 携带的成员 ID 或代次已过期，而不是“P0 已经归 C2”。所以应用仍应只提交**当前分配内**已完成的前缀。

**有序交接与异常交接。** 有序交接时会调用 `onPartitionsRevoked`：消费者线程停止派发，在有限时间内等待正在执行的数据库事务确认成功，再趁旧成员资格仍有效时提交已完成的连续前缀。异常情况下可能直接调用 `onPartitionsLost`：这时分区可能已归别人，C1 不再提交旧进度，只停止派发、丢弃旧分配的完成通知；C2 从最后一次成功保存的位置恢复，已写数据库但未提交 offset 的记录会被重放。交接时等待的时间也受成员存活和 poll 时限约束：等数据库等得太久，旧成员可能先失去分区，提交随之失败，留下需要重放的记录。

> [!info] Kafka 4.4 的组协议（核对于 2026-11-13）
> Java 消费者默认仍是 `group.protocol=classic`，协调器按成员身份和组代次校验提交。即使用 cooperative (协作式) 分配器减少撤销，再均衡仍要全组同步。例如只有 P0 要换成员，继续负责 P2 的成员也得参加这一轮同步。
>
> Kafka 4.0 起正式支持 KIP-848 的新协议。它保留分区级分工，把分配交给 broker 的协调器，逐步交接要换手的分区，并按 member epoch (成员代次) 校验提交。分配没变的成员可以继续工作。启用需设置 `group.protocol=consumer`，并核对客户端支持、服务端分配器、超时和回调。仍依赖客户端自定义分配器时，可以保留 classic。实际停顿多久取决于组规模和处理负载。

### 组的栅栏为什么挡不住外部写入？

上面的代次校验是 Kafka 的 group fencing (组成员栅栏)，它是[栅栏原理](#%E6%A0%85%E6%A0%8F%EF%BC%9A%E6%80%8E%E6%A0%B7%E6%8C%A1%E4%BD%8F%E9%86%92%E6%9D%A5%E7%9A%84%E6%97%A7%20worker%EF%BC%9F)的一个实例：单调递增的代次，在提交处检查。但它只在 **offset 提交**这一处检查。C1 已经交给后台线程的工作，在分区被撤销时不会自动停止；它已经提交的数据库事务也不会被撤回；捕获 `CommitFailedException` 只说明 offset 提交失败，撤不回已提交的 SQL。

如果 C1 的线程在交接后还可能迟到，目标数据库也要验证当前所有者。本例给在线投影的每个分区保存一条 owner row (所有权行)，由应用独立分配写入用的 token。下图用 PostgreSQL 的 Read Committed (读已提交) 展示 C2 先提交所有权时，Kafka 的代次校验和数据库的 token 校验各在哪里拦住 C1。

~~~mermaid
---
config:
  theme: neutral
  sequence:
    width: 110
    actorMargin: 38
    actorFontSize: 16
    messageFontSize: 16
    noteFontSize: 16
    mirrorActors: false
---
sequenceDiagram
    accTitle: Kafka P0 交接的两道栅栏
    accDescr: Kafka 代次从 5 变为 6 后拒绝 C1 提交偏移。C2 在数据库提交 token 22 后，C1 的旧线程取得行锁却读到 22，回滚并跳过投影写入。
    participant A as 旧成员 C1
    participant K as Kafka 协调器
    participant B as 新成员 C2
    participant D as 投影数据库
    Note over A,D: P0 原归 C1，Kafka 代次 5，库内 token 为 21
    K-->>B: 代次 6，分配 P0
    A->>K: 仍带代次 5 提交 offset
    K-->>A: 拒绝旧代次或旧成员
    B->>D: 取得接管权后，条件切换 21 → 22
    D-->>B: 确认提交，22 生效
    A->>D: 旧线程用 FOR UPDATE 锁定并读取所有权行
    D-->>A: 读到 22，与旧 token 21 不符
    A->>D: ROLLBACK，跳过投影更新
~~~

C1 的每次写入要先锁住同一行并核对 token，锁持有到投影写入提交。下面只展开已确认谁可接管后的数据库操作。

```sql
-- C2：先把数据库所有权从 21 切到 22
BEGIN;
UPDATE partition_owners
SET owner_token = 22
WHERE topic = 'report-events' AND partition_id = 0 AND owner_token = 21
RETURNING owner_token;
-- 返回一行才提交并开始写入，零行则回滚并重查所有权
COMMIT;

-- C1：所有权检查和投影写入在同一事务；FOR UPDATE 的锁保持到 COMMIT
BEGIN;
SELECT owner_token
FROM partition_owners
WHERE topic = 'report-events' AND partition_id = 0
FOR UPDATE;
-- 只有读到 owner_token = 21 才继续；否则 ROLLBACK 并丢弃旧任务
UPDATE report_projection
SET status = :status, last_seq = :seq
WHERE report_id = 42 AND last_seq < :seq;
COMMIT;
```

如果 C1 先持锁并通过检查，C2 会等它写完投影并提交。普通 `SELECT` 无法在读后保留这道裁决，C2 可能在 C1 检查和写入之间接手。业务 `seq` 仍用于拒绝旧快照，所有权行负责检查现在谁可以提交。两项检查可以在同一次数据库事务内完成。

这张 owner 表只服务 `G-live` 的在线投影。同时运行的 `G-rebuild` 要用独立的 owner 表，或者把 `projection_id` 加进唯一键和每个所有权条件，否则两个合法的消费者组会互相夺走所有权。

### 回放能把投影重建到哪里？

能容忍暂停服务时，可以停下旧投影的消费，重建后再开放读取。若重建要回放很长一段日志，这个窗口会让用户长期读不到新状态。保留在线投影，同时用另一个组重建，可以把停顿缩到最后对齐和切换；代价是临时运行两份投影，并用每个分区的进度证明它们已经对齐。

重建从一份数据库快照开始，并保存快照对应的每分区位置 `S[p]`，其中 `p` 是分区。`S[P0]=40` 表示快照包含 P0 中 40 之前的可见记录效果，重建组从 40 开始。要得到这种起点，可以按分区顺序提交投影，把业务效果与该分区的读取位置一起写进数据库，再从同一个一致性快照取出两者。若业务效果允许并行提交到前缀之后，先在约定边界停派发、等在途写入落定，再建立快照。分别读取数据库表和 Kafka 的已提交 offset，无法证明取到了同一个切面。

之后选一个两边都还没有越过的每分区位置 `T[p]` 作为切换点。到 `T` 时，两边都只应用了这个位置之前的记录。重建组从 `S` 补到 `T`，校验后接管在线查询。

以 P0 为例：快照已包含 offset `< 40` 的效果、不含 `>= 40` 的，所以 `S[P0] = 40`。在线表和新表都处理仍可见的 40、41、42；选定 `T[P0] = 43` 后，两边都暂停应用 `>= 43` 的事件，确认各自写进数据库的连续前缀和已提交的 offset 都停在 43。此时两张表都应恰好等于“快照 + `[40, 43)` 中可见记录的效果”。核对一致后切到新表，由 `G-rebuild` 从 43 继续。`[40, 43)` 是单个分区内的半开 offset 区间；多分区时每个分区各有自己的 `S[p]` 和 `T[p]`，不能合成一个全局时间。对齐只要求所有可见记录都已应用，不要求 offset 整数连续。

几个前提：

- 两张表若都用 inbox 去重，去重键至少要包含 `(projection_id, event_id)`，或者给每张投影单独建 inbox。只按 `event_id` 全局唯一的话，在线组处理过的事件会让重建组误以为新表也处理过，从而跳过它。
- 每个分区的 `[S[p], T[p])` 必须仍完整可读，切换期间还要保留 `>= T[p]` 的事件。
- retention (保留) 和 compaction (压缩) 会删掉记录。要读的 offset 若已早于当前最早可读位置，`auto.offset.reset=earliest` 只会从**现在仍保留的最早记录**开始，找不回已删的记录；日志压缩只保留每个 key 的较新值，不保证留下全部历史转换。所需记录已被删掉时，停止切换，改从与快照匹配的历史来源恢复。要能从空白重建完整历史，主题就得按重建耗时和最慢的消费速度留足未压缩的记录，或者提供带匹配 offset 向量的快照。

### Kafka 事务能覆盖到哪里？

再换一条输出路径。消费者处理 offset 42 的 `ready` 后，把结果写进另一个 Kafka topic。若输出已发、位置 43 尚未提交时崩溃，重启会再读 42，可能重发一次 `ready`。可以让下游按事件 ID 去重，也可以把输出记录和输入位置 43 放进同一笔 Kafka transaction (事务)。后一种做法让读已提交数据的下游只看到提交成功的输出，组也从对应的已提交位置接着消费。

- 每个并发的生产者实例使用唯一、且重启后沿用的 `transactional.id`。新实例启动时调用 `initTransactions()`：旧实例遗留的进行中事务会被中止；若旧事务已开始提交或中止，就等它结束；新的 producer epoch 会拒绝旧实例继续写入。这又是一处“单调代次 + 在提交处检查”。
- 输入 topic 含事务记录、且只应处理已提交的记录时，消费者设置 `isolation.level=read_committed`，以免把已中止的记录当成输入。
- 关闭自动提交，改由生产者调用 `sendOffsetsToTransaction(offsets, consumer.groupMetadata())`，把下一读取位置和当前组元数据加进同一个事务，不再另行手动提交这些 offset。

配置正确时，输出记录和输入消费位置会一起提交或一起中止；但这不保证“一次 poll 的所有分区输出同时可见”。事务中止后，组的已提交位置仍是旧值，输入可以重新处理；消费者内存里的 `position` 却不会自动倒回，应用要回到已提交的位置，例如调用 `seek`、重启消费者，或等组内重新分配。

事务增加了协调开销。对 `read_committed` 的下游来说，未结束的事务还可能让最后稳定偏移暂停推进。

**Kafka 事务管不到 PostgreSQL 的 `UPDATE`、对象存储写入或 HTTP 调用。** 若 `ready` 已写进 PostgreSQL，随后 Kafka 事务中止，数据库里的变更不会跟着回滚。从 Kafka 写往外部系统，仍要外部系统配合，二选一：

- 在数据库的同一个事务里写业务结果、inbox 和**数据库自己保存的**消费位置，恢复时从这个位置 `seek`；
- 先提交数据库效果、再提交 Kafka offset，并让业务写入在重放时保持幂等。

数据库 outbox 负责把已提交的数据库变更可靠地发布出去（见[耗时任务怎样被持久受理](#41.%20%E8%80%97%E6%97%B6%E4%BB%BB%E5%8A%A1%E6%80%8E%E6%A0%B7%E6%8C%81%E4%B9%85%E5%8F%97%E7%90%86%EF%BC%8C%E5%94%A4%E9%86%92%E6%B6%88%E6%81%AF%E6%80%8E%E6%A0%B7%E8%A1%A5%E6%8A%95%EF%BC%9F)），但它不推进 Kafka 消费者的读取位置。远端 API 则必须按稳定的操作键对重复请求做到业务幂等（见[远端副作用的决策表](#%E8%BF%9C%E7%AB%AF%E5%89%AF%E4%BD%9C%E7%94%A8%E8%B6%85%E6%97%B6%E5%90%8E%EF%BC%8C%E4%BB%80%E4%B9%88%E6%97%B6%E5%80%99%E5%8F%AF%E4%BB%A5%E9%87%8D%E5%8F%91%EF%BC%9F)）。

### 本支线产出

在线组和重建组用一份日志读到了 `ready`，各自的进度和查询结果都能单独查证。回到导出主线，`job-demo-731` 的 broker 消息只用于唤醒，业务恢复仍以 job 行为准。下一章继续看失败、取消或原 worker 失联时，怎样在这行上决定下一步。见[任务失败、被取消或 worker 失联后怎样收尾](#46.%20%E4%BB%BB%E5%8A%A1%E5%A4%B1%E8%B4%A5%E3%80%81%E8%A2%AB%E5%8F%96%E6%B6%88%E6%88%96%20worker%20%E5%A4%B1%E8%81%94%E5%90%8E%EF%BC%8C%E6%80%8E%E6%A0%B7%E6%94%B6%E5%B0%BE%E8%80%8C%E4%B8%8D%E9%87%8D%E5%A4%8D%E4%B9%9F%E4%B8%8D%E7%95%99%E5%AD%A4%E5%84%BF%EF%BC%9F)。

> [!info]- 来源
> 核对日期 2026-11-13。Apache Kafka 官方 Downloads 将 4.4.0 列为受支持版本，发布公告日期为 2026-10-22。案例中的事件、offset、分区数、崩溃点和完成顺序均为合成推演。
>
> - [Apache Kafka Downloads](https://kafka.apache.org/downloads/) 与 [4.4.0 发布公告](https://kafka.apache.org/blog/2026/10/22/apache-kafka-4.4.0-release-announcement/)：受支持版本与发布日。
> - [Kafka 4.4 Design](https://kafka.apache.org/44/design/design/) 与 [Eligible Leader Replicas](https://kafka.apache.org/44/operations/eligible-leader-replicas/)：key 路由、分区内全序、传统消费者组的成员与位置、生产者可靠性、Kafka 事务与外部系统的边界、share group 与传统组的区别、复制与 ELR/min ISR。
> - [Producer Configs](https://kafka.apache.org/44/configuration/producer-configs/) 与 [KafkaProducer Javadoc](https://kafka.apache.org/44/javadoc/org/apache/kafka/clients/producer/KafkaProducer.html)：`acks`、默认幂等、重试与顺序、`transactional.id`、`sendOffsetsToTransaction`。
> - [KafkaConsumer Javadoc](https://kafka.apache.org/44/javadoc/org/apache/kafka/clients/consumer/KafkaConsumer.html)：position 与 committed position、offset 空洞、提交 next offset、失权时提交失败、非线程安全、撤销与丢失回调。
> - [Consumer Configs](https://kafka.apache.org/44/configuration/consumer-configs/) 与 [Consumer Rebalance Protocol](https://kafka.apache.org/44/operations/consumer-rebalance-protocol/)：`enable.auto.commit`、`read_committed`、`auto.offset.reset`、`max.poll.interval.ms`，`classic`/`consumer` 协议；4.4 Java 消费者默认 `classic`，新协议 4.0 起 GA、需显式选择。
> - [KIP-848, The Next Generation of the Consumer Rebalance Protocol](https://cwiki.apache.org/confluence/display/KAFKA/KIP-848%3A+The+Next+Generation+of+the+Consumer+Rebalance+Protocol)，Motivation、Design Goals：classic 与 cooperative 的全组屏障、增量交接与服务端协调。P0/P2 为合成时序。
> - [Kafka 4.4 Protocol](https://kafka.apache.org/44/design/protocol/) 与 [Topic Configs](https://kafka.apache.org/44/configuration/topic-configs/)：offset 提交的 generation/member epoch 字段，保留与压缩配置。扩分区引起的跨分区排序缺口是 key 哈希路由与多分区独立日志的推论；保序迁移步骤是应用侧合同。
> - [Kafka 4.4.0 BuiltInPartitioner](https://github.com/apache/kafka/blob/4.4.0/clients/src/main/java/org/apache/kafka/clients/producer/internals/BuiltInPartitioner.java)、[Utils.murmur2](https://github.com/apache/kafka/blob/4.4.0/clients/src/main/java/org/apache/kafka/common/utils/Utils.java)：hash 与分区计算；`report-42`、`report-17` 的 hash 与模 3、模 4 结果已按该算法重新复算。
> - [Kafka 4.4.0 ClassicGroup.validateOffsetCommit](https://github.com/apache/kafka/blob/4.4.0/group-coordinator/src/main/java/org/apache/kafka/coordinator/group/classic/ClassicGroup.java#L798-L874)：classic 提交只检查组状态、成员与代次。
> - [PostgreSQL 18, Transaction Isolation](https://www.postgresql.org/docs/18/transaction-iso.html#XACT-READ-COMMITTED) 与 [Explicit Locking](https://www.postgresql.org/docs/18/explicit-locking.html)：语句级快照、等锁后返回更新后的行，以及 Repeatable Read 事务中的一致读取。数据库所有权 token 与投影进度在数据库内保存，属于本例的应用契约。
## 46. 任务失败、被取消或 worker 失联后，怎样收尾而不重复也不留孤儿？

回到使用 broker 唤醒的 `job-demo-731`。它已经被领取，当前是 `running / attempt = 1`。如果本次生成失败、用户请求停止，或 worker 失联，系统都要决定该让谁继续，以及已经写出的文件还能不能发布。本章沿用[持久受理](#job%20%E7%8A%B6%E6%80%81%E6%9C%BA%E4%B8%8E%20outbox%20%E5%90%84%E6%9C%89%E8%87%AA%E5%B7%B1%E7%9A%84%E7%94%9F%E5%91%BD%E5%91%A8%E6%9C%9F)里的状态机，按同一条 job 记录追踪决定和清理。

### 谁来决定 job 的下一步？

有三个角色可能改变一个已受理 job 的命运：

- **持有当前 attempt 的 worker**：遇到错误或看到取消请求时；
- **租约恢复器**：一个独立的进程，扫描租约已过期的 `running` job，取得竞争接管的资格；
- **API**：处理用户的取消请求。

三方都在同一行上作决定。worker 和恢复器针对看到的那一次 `running`，因此还要核对 attempt。API 响应的是针对整个 job 的取消请求，要按此刻查到的状态处理。任何一方发现之前的条件已经变了，都要重读记录。见[栅栏怎样挡住醒来的旧 worker](#%E6%A0%85%E6%A0%8F%EF%BC%9A%E6%80%8E%E6%A0%B7%E6%8C%A1%E4%BD%8F%E9%86%92%E6%9D%A5%E7%9A%84%E6%97%A7%20worker%EF%BC%9F)。

恢复器也需要最小权限：它只读扫描和竞争所需的 job 标识、状态、attempt、租约到期时间和取消标志，能做条件接管、预留等待槽、写恢复用的 outbox (事务发件箱) 意图或终态；它不读报表内容，也不直接向 broker (消息代理) 发布。网络、身份与数据权限的分层见[服务该跑在哪种运行时上](#58.%20%E6%9C%8D%E5%8A%A1%E8%AF%A5%E8%B7%91%E5%9C%A8%E5%93%AA%E7%A7%8D%E8%BF%90%E8%A1%8C%E6%97%B6%E4%B8%8A%EF%BC%8C%E5%B9%B3%E5%8F%B0%E6%80%8E%E6%A0%B7%E5%90%AF%E5%8A%A8%E3%80%81%E6%8E%A2%E6%B5%8B%E5%92%8C%E5%81%9C%E6%AD%A2%E5%AE%83%EF%BC%9F)。

### 重试与恢复按什么顺序决定？

worker 确认本次执行出错并停止工作后，可以为当前 attempt 选择下一步。恢复器则先找到租约过期的任务，再锁行核对它还是同一代 `running`，且按数据库时钟仍然过期。等待锁期间，旧 worker 可能已续租或提交，所以扫描时看到的到期只够用来选择候选。入口仍成立时，两者才按图中的同一顺序决定，取消优先。

~~~mermaid
%%{init: {"flowchart": {"nodeSpacing": 26, "rankSpacing": 25, "padding": 8}}}%%
flowchart TD
    W["worker 遇到错误<br/>并已停下当前工作"] --> L
    R["恢复器扫描<br/>找到已过期租约"] --> L
    L{"锁行后核对<br/>状态与代次<br/>恢复器重查过期"}
    L -- 未通过 --> N["结束这次判断<br/>以当前状态为准"]
    L -- 通过 --> C{"已请求取消？"}
    C -- 是 --> CX["① cancelled<br/>提交结果清理决定"]
    C -- 否 --> P{"永久错误<br/>或次数用尽？"}
    P -- 是 --> F1["② failed<br/>记录失败原因"]
    P -- 否 --> S{"还有空等待槽？"}
    S -- 否 --> F2["③ failed<br/>capacity_exhausted"]
    S -- 是 --> Q["④ queued<br/>占槽，写退避时刻和新唤醒意图"]
~~~

前三个落点写入终态和所需的清理或保留决定。只有④需要占一个等待槽，再登记一次唤醒。持有原投递的 worker 要等决定已提交，才据此 ACK。若是恢复器提交，它无需持有原投递。之后的消费者看到新状态，再按[投递处理表](#%E6%AF%8F%E7%A7%8D%20job%20%E7%8A%B6%E6%80%81%E4%B8%8B%EF%BC%8C%E8%BF%99%E6%9D%A1%E6%8A%95%E9%80%92%E6%80%8E%E6%A0%B7%E5%A4%84%E7%90%86%EF%BC%9F)确认。

下例展开④。事务已用 `SELECT ... FOR UPDATE` 锁住 job 行并完成上面的检查。先执行第一条 `UPDATE`，确实拿到一个等待槽才能继续写 `queued` 和 outbox。影响零行就走③。

~~~sql
-- 占一个等待槽；返回零行说明 240 个槽已满，改走 capacity_exhausted
UPDATE admission_budget
SET waiting_count = waiting_count + 1
WHERE pipeline = 'report-export' AND waiting_count < 240
RETURNING waiting_count;

UPDATE report_jobs
SET status = 'queued',
    available_at = clock_timestamp() + :backoff,
    lease_expires_at = NULL,
    holds_waiting_slot = true
WHERE job_id = :job_id AND status = 'running' AND attempt = :observed_attempt;

INSERT INTO report_outbox(job_id, state) VALUES (:job_id, 'pending');
COMMIT;
~~~

`:backoff` 用带上限的指数退避加全抖动计算，公式和参数含义见[重试要等多久、最多试几次](#%E9%87%8D%E8%AF%95%E8%A6%81%E7%AD%89%E5%A4%9A%E4%B9%85%E3%80%81%E6%9C%80%E5%A4%9A%E8%AF%95%E5%87%A0%E6%AC%A1%EF%BC%9F)。重排只占等待槽，不消耗新 job 的速率令牌：令牌限制的是新逻辑 job 的到达速度，重排不是新 job。等待槽怎样计数见[容量章](#47.%20%E4%B8%80%E6%9D%A1%E5%BC%82%E6%AD%A5%E7%AE%A1%E7%BA%BF%E8%83%BD%E6%8E%A5%E5%A4%9A%E5%B0%91%E5%B7%A5%E4%BD%9C%EF%BC%8C%E8%B6%85%E5%87%BA%E6%97%B6%E5%9C%A8%E5%93%AA%E9%87%8C%E6%8B%92%E7%BB%9D%EF%BC%9F)。

④ 提交之后旧投递可以 ACK，因为新的可执行时间、槽位和唤醒意图都已持久，新一轮有了自己的唤醒。relay (中继) 按 `available_at` 到期再发布新意图；如果旧消息或别的重复消息提前到达，领取条件 `available_at <= clock_timestamp()` 会拦住它。只有到期唤醒已持久安排好，早到的重复消息才可以被确认。

例如 `job-demo-731` 的 attempt 1 遇到暂时错误。走④后，job 回到 `queued`，编号仍是 1，却已经有了下一次可领取时刻。时刻到了，另一个 worker 领取才会把编号增到 2。如果 1、2、3 都失败或失联，第三次走②，错误码为 `attempts_exhausted`。如果第一次失联时 240 个等待槽已满，则当时就走③，客户端可以查到 `capacity_exhausted`。

“最多 3 次”限制的是**启动**次数，不保证旧 attempt 立刻停下。被栅栏的 attempt 仍可能占着资源运行一段时间；限制这种重叠持续多久的，是每页读取和上传的 deadline 以及可观察的停止路径。

这套顺序还有一个活性前提：relay、broker、worker、数据库在故障之后最终会恢复并取得进展，租约扫描持续在跑。任何一个组件长期不可用，job 都无法推进；已排队的 job 继续占着等待槽，槽满之后 API 在受理前拒绝新 job。

### 为什么重试不能靠把消息退回队列？

最直接的“重试”做法，是处理失败时把当前投递退回 broker（例如 RabbitMQ 的 `nack(requeue=true)`），指望它再来一次就变成下一次 attempt。这行不通：

- job 仍是 `running`，下一次投递到来时，条件领取要求 `status = 'queued'`，会拒绝它；
- 快速退回、快速重投，会形成热循环，把 broker 和 worker 一起拖慢；
- 它绕过了上一节的全部判断：不检查取消，不累计 attempt，不占等待槽，没有退避。

正确的做法就是上一节的持久重排：先在数据库里决定并提交下一步，再 ACK 旧投递。其他几种错误的处置：

- **不可重试的业务错误**：以 job 仍是自己这一代的 `running` 且未请求取消为条件，提交 `failed` 和有限错误码，然后 ACK。如果条件不成立（取消已被请求，或别的转移先提交了），重读 job，走对应的分支。
- **格式错误、或对应不到有效 job 的消息**：不能无限重排，隔离到配置好的 dead-letter queue (死信队列)，或走会触发告警的拒绝路径。

退回投递只适合一种情况：worker 手上有一条**还没开始处理**的预取投递，要把它还给 broker（见[prefetch 一节](#prefetch%20%E9%99%90%E5%88%B6%E7%9A%84%E6%98%AF%E4%BB%80%E4%B9%88%EF%BC%9F)）。

### 恢复器先提交时会走哪条分支？

假设恢复器扫到了 A 的过期租约。A 可能在到期前就已锁行并通过续租检查，只是扫描时续租事务尚未提交。恢复器等到锁后会读到新的到期时间，原执行继续。如果 A 先提交成功，恢复器读到 `succeeded`，同样退出。如果锁行重查时租约仍过期且状态与 attempt 都匹配，恢复器才能提交图里的①–④之一。

走 ④ 之后，新的 worker B 领取 attempt 2；A 若再醒来提交 attempt 1 的结果，会因状态或 attempt 不匹配而更新零行（时序见领取与栅栏一章）。恢复器不需要“杀死” A，也做不到：它只改变 A 能写进数据库的东西。

### 取消和领取同时发生，谁赢？

如果 API 只给当前 worker 发停止消息，还在队列里的 job 没有接收者，发信号后进程崩溃也可能丢失取消意图。只在一个进程内执行的临时任务可直接请求停止；已持久受理的任务要把取消也写进持久状态。这样接手者能继续处理，代价是已开始的工作要在安全点停止。

用户的 `DELETE /v1/jobs/job-demo-731` 表达的是“请求停止”。服务怎样处理，取决于 job 此刻处于哪个状态，以及取消和领取谁先提交。规则如下：

- **job 还是 `queued`。** API 用一个条件事务把它改成 `cancelled`，提交对象的清理或保留决定（之前的 attempt 可能已上传过对象），并**只归还一次**它占着的等待槽。此后无论有多少条唤醒消息到达，worker 只会读到终态，不会领取、也不会增加 attempt。
- **领取先提交了。** 等待槽已在领取时归还，API 不能再还一次。它只能对 `running` 的 job 写 `cancel_requested = true`，返回的表示里状态仍是 `running`，带 `cancelRequested: true`。
- **取消先提交了。** worker 的领取条件 `status = 'queued'` 不再成立，更新零行。

两种写入落在同一行上，由行锁和提交顺序裁决。下面展开 API 事务里的状态与等待槽更新。落终态时一并提交必要的清理决定。

~~~sql
-- 1. queued 分支：取消并归还等待槽（同一语句，两处修改要么都生效要么都不生效）
WITH cancelled AS (
  UPDATE report_jobs
  SET status = 'cancelled', terminal_at = clock_timestamp(), holds_waiting_slot = false
  WHERE job_id = :job_id AND status = 'queued'
  RETURNING job_id
), released AS (
  UPDATE admission_budget
  SET waiting_count = waiting_count - 1
  WHERE pipeline = 'report-export' AND EXISTS (SELECT 1 FROM cancelled)
)
SELECT count(*) AS cancelled_count FROM cancelled;

-- 2. cancelled_count = 0 时才执行，尝试给已领取的 job 登记取消请求
UPDATE report_jobs
SET cancel_requested = true
WHERE job_id = :job_id AND status = 'running';
~~~

第一条语句始终返回一行，`cancelled_count` 为 `1` 表示已取消并归还等待槽，为 `0` 时才执行第二条。第二条更新零行时，重读 job。已到终态就返回当前状态，若已重排回 `queued` 就再走第 1 条。

**运行中的取消由谁落终态？** 持有当前 attempt 的 worker 在每个有限的工作步骤之间、以及成功提交之前检查取消标志。看到 `cancel_requested = true`，就以 job ID、`status = 'running'`、自己的 attempt 和取消标志为条件提交 `cancelled` 及清理或保留决定。它不归还等待槽（领取时已经还过），只在停止执行后释放自己的物理执行槽。

**worker 在提交取消之前失联了。** 取消请求留在数据库里，租约到期后由恢复器代写 `cancelled` 和同样的清理决定（决策图的 ①）。恢复器不会为了取消去抢等待槽。在这个决定持久化之前，旧投递不能 ACK：`cancel_requested` 只是请求，不是终态，也不是确认许可。

**取消和成功同时发生。** 仍由提交顺序决定唯一终态。取消标志先写入，成功提交的条件 `cancel_requested = false` 不成立，更新零行，worker 转去提交取消；成功先提交，取消端读到 `succeeded`，返回现有的成功状态，不改写终态。

### 什么能证明旧 attempt 已经停下？

下面这些事件**都不**证明旧 attempt 已经停止：

- 用户请求了取消；
- 进程收到了停止信号；
- 租约到期；
- 数据库已经栅栏了旧 attempt。

例如恢复器已重排，B 已领取 attempt 2，A 仍可能持有一次读取或上传的句柄。数据库只能拒绝 A 之后的结果提交。等 A 的执行真正停止、连接和句柄都释放，A 所在进程才能把这个执行槽给其他工作。进程关停时怎样取到可以释放的证据，见[服务进程收到停止信号后怎样排空工作](#21.%20%E6%9C%8D%E5%8A%A1%E8%BF%9B%E7%A8%8B%E6%94%B6%E5%88%B0%E5%81%9C%E6%AD%A2%E4%BF%A1%E5%8F%B7%E5%90%8E%EF%BC%8C%E6%80%8E%E6%A0%B7%E6%8E%92%E7%A9%BA%E5%B7%A5%E4%BD%9C%E5%B9%B6%E5%AE%89%E5%85%A8%E9%80%80%E5%87%BA%EF%BC%9F)。

### 孤儿对象什么时候才能删？

假设 A 和 B 都上传完了，数据库最后只指向 B 的对象。A 的对象就是待回收的孤儿。清理任务要核对两件事：这个具体的键现在有没有引用，将来还能不能被合法发布。因为 B 上传完但尚未提交时，它的键也暂时查不到引用，直接按照“没引用”删除会把有效结果删掉。

- **对象键按 attempt 区分，且不可覆盖。** 例如 `reports/job-demo-731/attempt-1.csv` 与 `attempt-2.csv`。A 迟到的上传只会写到自己的键上，不会替换 B 的结果，也不会被用户下载。
- **逐个键检查引用，而不是看 job 有没有结果。** B 的键已经成为 job 的结果，A 的键仍是需要清理的孤儿；“job 已有结果”不能推出“这个 job 的所有对象都在用”。

从持久状态得到该 attempt 已失去发布资格的时刻，例如恢复器提交重排或 job 进入终态。租约刚到期时，A 仍有机会先提交。资格确定失效之后，再看对象存储那边最后一次写入可能在什么时候完成。

| 运行环境能保证什么 | 清理方式 |
| --- | --- |
| 旧 attempt 在栅栏之后不会再发起新的上传，且栅栏生效时已在进行的上传有最长耗时上限 | 等过这个上限、对象存储的传播余量和安全宽限，再做一次清扫 |
| 停顿的旧进程仍可能在栅栏之后才开始上传 | 单次扫描不够。先撤销旧进程的写入权限或等它过期，再从它最后可能开始上传的时刻起，等过最长上传时间和宽限，做最终清扫 |
| 写入权限没有失效时间 | 持续重扫候选键 |

无论哪种情况，**每次删除之前都要重新确认**这个键没有被任何已提交的结果引用。还有一个例外：成功提交的 `COMMIT` 结果未知时，对象的结局未决，不能当孤儿删。

当前 attempt 确认停止、和异步回收孤儿是两项独立的责任。回收由独立的清理任务做，不需要为它继续占着 worker 的执行槽。

> [!info] 实例：S3 的条件写
> 若先查对象是否存在、再上传，两个针对同一 attempt 的重试都可能查到空，之后互相覆盖。Amazon S3 的 `If-None-Match: *` 把检查附到上传操作，避免覆盖已存在的同名对象。调用方须处理前置条件失败，并核实已有对象能否复用。若对象键每次上传都新分配且不复用，可以省去同名检查，但要额外记录最终采用哪个键。数据库的 attempt 栅栏仍负责裁决哪个结果可见。（核对于 2026-11-12）

### 本章产出与下一步

现在每条不顺利的分支都有确定的落点：可重试的失败按“attempt → 取消 → 永久错误或上限 → 等待槽”的顺序持久重排或终结；取消和领取由同一行上的条件写选出唯一胜者，等待槽只还一次；栅栏和租约都不证明旧 attempt 已停，物理槽跟着实际停止归还；孤儿对象按引用和写入时限分情况回收。

重排能不能发生，最后还要看数据库有没有空的等待槽。新任务也在竞争这个位置，旧 attempt 没停时还会继续占用运行资源。下一章用 240 个等待槽和实际部署的执行槽单独算账，解释为什么两道上限都要有。见[一条异步管线能接多少工作，超出时在哪里拒绝？](#47.%20%E4%B8%80%E6%9D%A1%E5%BC%82%E6%AD%A5%E7%AE%A1%E7%BA%BF%E8%83%BD%E6%8E%A5%E5%A4%9A%E5%B0%91%E5%B7%A5%E4%BD%9C%EF%BC%8C%E8%B6%85%E5%87%BA%E6%97%B6%E5%9C%A8%E5%93%AA%E9%87%8C%E6%8B%92%E7%BB%9D%EF%BC%9F)。

> [!info]- 来源
> - 手动确认下未确认投递在 channel/connection 关闭后重新入队、自动确认在发出时视为已交付、`basic.nack`/`basic.reject` 的 `requeue`：[RabbitMQ 4.4, Consumer Acknowledgements and Publisher Confirms](https://www.rabbitmq.com/docs/confirms)，核对于 2026-11-12；这些是 RabbitMQ 的行为，其他 broker 须按自身契约核实。
> - Read Committed 下行锁与并发条件更新的重检：[PostgreSQL 18, Transaction Isolation §13.2.1](https://www.postgresql.org/docs/18/transaction-iso.html)、[Explicit Locking](https://www.postgresql.org/docs/18/explicit-locking.html)，核对于 2026-11-12。本章的重排与取消 SQL 在 PostgreSQL 14.25 本地实跑。
> - S3 条件写：[Amazon S3, Conditional writes](https://docs.aws.amazon.com/AmazonS3/latest/userguide/conditional-writes.html)，核对于 2026-11-12。
> - 重试决策顺序、取消竞争规则、孤儿清理条件是本主线的应用合同；3 次上限、240 个等待槽为本例取值，不是框架默认。
## 47. 一条异步管线能接多少工作，超出时在哪里拒绝？

`job-demo-731` 如果重排时拿不到等待槽，会以 `capacity_exhausted` 结束。新的导出请求也在抢这个位置。继续接收工作只能把更多任务放进队列，已经用满的 worker 并不会因此跑得更快。本章要算清这条管线每秒接多少新任务、最多能承诺多少待执行工作，以及各层容量不够时怎样让用户得到可预期的结果。

### 容量是几道门槛，不是一个队列长度

先用同一个导出区分三个问题。API 受理时要数每秒新 job 和已经排队的 job，worker 要数现在运行的 attempt (执行尝试)，这两段都可能借用数据库连接。下图按一次导出的路径标出了这些检查点。图里的数值会在后文分别算出来或说明取值依据。

![导出管线在 202 之前检查令牌和 240 个等待槽。全管线共有 64 个物理执行槽，每个 worker 进程 8 个。受理和执行共用数据库连接预算，成功结果写入对象存储。](../../engineering-foundations/services/resources/capacity-admission-gates.svg)

加长队列只能改变工作**在哪里**等，不能让下游处理得更快。下面先讲拒绝发生在哪里，再逐道算数。

本章使用的合成输入如下。它们是为演算设定的教学值，不是生产测量，也不是推荐值：

| 输入 | 取值 |
| --- | ---: |
| 新 job 的平均 / 十分钟峰值到达率 | 5 / 20 个每秒 |
| 请求正文 | 8 KiB |
| 每个 attempt 的平均耗时（含生成与上传） | 6 s |
| worker 部署 | 4 副本 × 2 进程 × 8 个执行槽 |
| 每份报表的顺序读取 | 12 次，每次借连接 20 ms |
| 受理事务借用连接 | 10 ms |
| 平均结果对象 / 每个 job 的元数据 | 128 KiB / 2 KiB |
| 结果保留 / 终态后 job 与幂等元数据保留 | 7 天 / 14 天 |
| 准入：速率 / 突发 / 等待槽 | 7 个每秒 / 30 / 240（速率推算与槽位演算见下文） |

### 准入、背压与拒绝怎样对应到响应？

admission control (准入控制) 决定新的逻辑 job 能不能进入系统。backpressure (背压) 把下游容量不足的信号传回上游，让它延后或减少工作。流式读取可以暂停读取来传递信号。本例的导出 API 选择在受理前快速回应容量拒绝，调用方可以按 `Retry-After` 延后重试。发出 `202` 时，服务已经承诺持久保留任务，所以拒绝要发生在这个承诺之前。

本例的映射：

| 情况 | 响应 | 是否留下 job |
| --- | --- | --- |
| 速率令牌不足 | `429 Too Many Requests`，可带 `Retry-After` | 不留 |
| 等待槽已满 | `503 Service Unavailable`，可带 `Retry-After` | 不留 |
| 同键同指纹的重放 | 返回原 job 的当前状态 | 不新增；不耗令牌、不占槽 |

容量拒绝会回滚这次受理事务，调用方没有新 job 可查。已受理的 job 重排时抢不到等待槽，才会留下 `failed / capacity_exhausted`。若只是 worker 的物理槽满，已排队的 job 继续等待。认证、可见性、正文校验和幂等裁决都先于准入，令牌和等待槽同时不足时先回 `429`。见[多个错误同时成立时先报哪个](#%E5%A4%9A%E4%B8%AA%E9%94%99%E8%AF%AF%E5%90%8C%E6%97%B6%E6%88%90%E7%AB%8B%E6%97%B6%E5%85%88%E6%8A%A5%E5%93%AA%E4%B8%AA)。

调用方按自己的 deadline (截止时间) 和 `Retry-After` 决定是否用原幂等键重试。只要库里没有已受理的操作，比如此前唯一一次尝试被明确拒绝，它还得竞争新的额度。如果之前其实已经受理，同键同指纹会返回原 job 的状态，省去重复扣减。两者都要消耗 HTTP 入口的认证、网络和解析资源。见[写请求超时后怎样安全重试](#40.%20%E5%86%99%E8%AF%B7%E6%B1%82%E8%B6%85%E6%97%B6%E5%90%8E%EF%BC%8C%E6%80%8E%E6%A0%B7%E6%9F%A5%E6%B8%85%E7%BB%93%E6%9E%9C%E5%B9%B6%E5%AE%89%E5%85%A8%E9%87%8D%E8%AF%95%EF%BC%9F)。

请求内流式响应不走这套规则：它能持续发送多久，由请求自己的 deadline、连接和流背压决定，不应把等待槽的算式套过去。

### 受理事务怎样在多个副本之间仲裁？

受理事务（见[持久受理一章](#41.%20%E8%80%97%E6%97%B6%E4%BB%BB%E5%8A%A1%E6%80%8E%E6%A0%B7%E6%8C%81%E4%B9%85%E5%8F%97%E7%90%86%EF%BC%8C%E5%94%A4%E9%86%92%E6%B6%88%E6%81%AF%E6%80%8E%E6%A0%B7%E8%A1%A5%E6%8A%95%EF%BC%9F)）分两步仲裁，分别挡住两种并发：

**第一步：这是不是一个新意图？** 插入带唯一约束的 job 身份。同键并发时，失败方回滚后读胜者：同指纹返回原 job，异指纹报冲突。这一步只解决“同一个键来了两次”。

**第二步检查额度。** 两个不同键都可能通过第一步，又恰好同时抢最后一个等待槽。如果各自先读再写，两边都可能以为还有位置。本例让所有 API 副本和账户在同一条额度行上原子检查、扣令牌和占槽。公式用数据库时钟算两次补充之间经过的秒数。

~~~sql
-- 先锁行；拿到锁之后再取时间，避免用等锁之前的时间补令牌
SELECT tokens, refilled_at, waiting_count
FROM admission_budget
WHERE pipeline = 'report-export'
FOR UPDATE;

SELECT clock_timestamp() AS checked_at;
-- 应用计算：available = min(30, tokens + 7 × (checked_at − refilled_at))
-- available < 1 → 回滚，429；waiting_count >= 240 → 回滚，503

UPDATE admission_budget
SET tokens = :available - 1,
    refilled_at = :checked_at,
    waiting_count = waiting_count + 1
WHERE pipeline = 'report-export';
-- 随后在同一事务里补齐 job 参数、写 outbox，一起提交
~~~

两个键争最后一个槽时，先提交者占槽，后者拿到锁后看到 `waiting_count = 240`。若令牌仍够，这次因槽满回 `503`。令牌、计数、job 和 outbox 一起提交或一起回滚。

**为什么不能让每个进程各自限流？** 本地限流器的总放行量会按进程数放大。用一个独立的小例子说明（这里换成按账户计的读取额度，因为导出案例的数字太大，不便手算）：某账户的额度是突发 8 点、每秒补 4 点。如果三个 API 进程各自维护一份这样的本地桶，一秒内三份桶合计可以放行 `3 × (8 + 4 × 1) = 36` 点，而策略本意是一秒最多 `8 + 4 = 12` 点。20 个单点请求同一时刻按 7、7、6 分到三个进程，每份本地桶都放得下这一批，于是整个服务瞬间放行 20 个，而一份共享桶此刻只会放行 8 个。要守住全局上限，就需要共享计数，或者把总额度切成总和不超过上限的分片预算。共享计数会带来网络延迟和对计数服务可用性的依赖，选择前要说清可以接受多大误差。

两条补充：

- 每账户、每主体的限流可以叠加在全局额度之上，用来保证公平，但不能代替全局额度：后者保护的是数据库和 worker 的总容量。
- 如果额度放在数据库之外的限流服务里，数据库事务回滚时不会替它退回令牌。那就要另设可以幂等确认或补偿的预留协议，不能假设回滚会自动还额度。

### 等待槽什么时候占、什么时候还？

等待槽记的是“已受理、尚未被领取的逻辑排队轮次”，全管线共 240 个：

- **受理时占一个**，与 job 和 outbox 同一事务。
- **消息从 outbox (事务发件箱) 进入 broker (消息代理)，不变。** 同一轮排队不管此刻在 outbox 里还是在 broker 里，都只占一个槽；同一 job 的重复消息不额外占槽。
- **领取提交时归还**，与改成 `running` 同一事务。
- **`queued` 状态被取消时归还一次**，与写终态同一事务。
- **重试或恢复重排时重新占一个**；拿不到就 `failed / capacity_exhausted`。

所以 broker 队列很浅，不能说明系统空闲：outbox 里还没发布的 `queued` job 同样占着槽。

![共享等待槽在领取提交时归还；物理执行槽要等 attempt 停止并释放资源才归还，worker 进程可以复用](../../engineering-foundations/services/resources/capacity-slot-ownership.svg)

沿图跟踪 `job-demo-731` 的计数。A 领取时归还数据库里的等待槽，使用 A 所在进程的物理槽。恢复器重排后要重新占一个等待槽，即使 A 还在上传也一样。B 来领取时归还这个等待槽，并占自己的物理槽，此时 A 和 B 可能短时间各占一个执行槽。见[条件领取的执行槽规则](#%E6%9D%A1%E4%BB%B6%E9%A2%86%E5%8F%96%EF%BC%9A%E5%85%88%E5%8D%A0%E6%89%A7%E8%A1%8C%E6%A7%BD%EF%BC%8C%E5%86%8D%E6%94%B9%E7%8A%B6%E6%80%81)。

### Little 定律能算什么、不能算什么？

要由每秒到达的工作数推算同时要多少执行槽，可以用 Little’s law (Little 定律)。先拿 worker 的执行阶段对齐单位。一个 attempt 占住一个槽，平均执行 `W` 秒，从这一阶段实际通过的平均速率为 `λ` 个每秒，因此平均占用量 `L` 的单位是 attempt 个数。

~~~text
L = λ × W
平均系统内工作数 = 平均有效到达率 × 平均在系统内停留时间
~~~

三个量必须属于**同一个边界、同一种工作**：

- 边界只包括 worker 的执行，`W` 就是平均 attempt 时长；边界包括排队，`W` 也要包括等待时间。
- `λ` 是这个边界**实际接纳**的平均速率，不是包含被拒请求的原始 HTTP 请求速率。
- 它是长期稳态下有限均值之间的关系。到达率持续超过服务能力、队列一直增长时，系统没有稳态，不能用它推出一个有限的等待量。

例如一个稳定的服务平均接纳 40 个请求每秒，每个请求平均停留 0.2 s，服务内平均有 `40 × 0.2 = 8` 个在途请求。

它**不能**预测突发峰值，不能给出等待时间的 p95、p99，也不能单独证明某个容量上限是安全的。到达的成批性、服务时间的长尾、重试、拒绝策略和下游瓶颈，都要另外分析。观察排队边界时，queue depth (队列深度) 说明有多少工作在等，queue age (队列年龄，即最老工作等了多久) 说明等了多久，两者揭示的是不同的故障。

### 要多少执行槽，准入速率该定多少？

用 Little 定律把到达率换成并发需求。先假设每个新 job 只运行一次 6 秒的 attempt，重试、租约重叠和下载另计：

- **平均负载：** `5 × 6 = 30` 个 attempt 同时在执行。
- **峰值负载：** 要稳定跟上 20 个每秒，需要 `20 × 6 = 120` 个并发 attempt。这是规划需求，不是当前系统做得到的量。
- **当前容量：** `4 × 2 × 8 = 64` 个物理执行槽。即使 64 个槽一刻不停，按 6 秒平均服务时间算，理想服务率也只有 `64 ÷ 6 ≈ 10.67` 个 attempt 每秒。这是忽略调度空隙和一切额外工作的上界，不是压测吞吐。所以这套部署撑不住持续 20 个每秒：要么等待无限增长，要么新 job 被拒绝。队列只能暂存超出能力的工作，不能消除持续过载。

**先定新 job 速率。** 规划把平均利用率控制在 70%，即每秒可用 `64 × 0.70 = 44.8` 槽秒。以一次 attempt 6 秒算，`44.8 ÷ 6 ≈ 7.47` 个 attempt 每秒，先把新 job 速率设为 7 个每秒。

**再算剩余的重试预算。** 若每个新 job 先跑一次，平均用 `7 × 6 = 42` 个槽，占 64 个的约 65.6%。剩余 `44.8 − 42 = 2.8` 槽秒每秒。若额外 attempt 也平均占 6 秒，每秒的 7 个新 job 平均每个可用 `44.8 ÷ (7 × 6) ≈ 1.067` 次 attempt，相当于约 15 个 job 分摊一次额外的执行。重试长短、租约重叠和其他工作都要用压测校准。

### 令牌桶允许多少，四种限额各管什么？

固定每秒限 7 个请求，容易计数，但在相邻两秒交界可以紧挨着放行 7 + 7 个，在长时间空闲后又只能在当前秒接纳 7 个。如果下游能安全吸收一批 30 个的突发，但长期只能每秒接纳 7 个，需要分别约束这两个量。只关心单个计费周期的累计量、允许窗口交界放行时，固定窗口计数更简单。

token bucket (令牌桶) 是常用的限速算法：桶里最多存 `b` 枚令牌（burst，突发），以速率 `r` 匀速补充；每个请求按成本取走令牌，不够就拒绝或等待。`b` 决定能吸收多大的瞬时突发，`r` 决定长期平均速率。桶满时，长度为 `T` 的任意窗口内最多供给：

~~~text
r × T + b
~~~

本例每接纳一个新逻辑 job 仍计一次，只把定时归零的计数改为按经过时间补充的余额：`r = 7` 个每秒，`b = 30`。实现要维护上次补充时刻和余额，多副本还要协商同一份额度。请求成本也可以不相等，例如一次长范围汇总扣 4 点、一次短读取扣 1 点，同样 8 点的突发只能放行 2 个长汇总。这个上界只限制**放行**多少，不保证下游能及时**完成**同样多的工作。

**峰值时会拒绝多少？** 设十分钟内所有账户合计以每秒 20 个新幂等键提交，共 `20 × 600 = 12,000` 个新意图。桶开始时满（30 枚），此后每秒补 7 枚，十分钟最多放行 `7 × 600 + 30 = 4,230` 个。即使等待槽从不先满，也至少有 `12,000 − 4,230 = 7,770` 个在受理前被拒。实际上，worker 故障或重排会让 240 个槽更早占满。

**用 30 秒停领演算 240 个等待槽。** 设开始时没有积压、桶是满的、worker 连续 30 秒没有领取，也没有重排。如果入站需求足以用完供给，这段时间最多放进 `30 + 7 × 30 = 240` 个新 job，正好填满队列。若 30 秒后仍没人领取，即便桶又有令牌也只能拒绝。30 秒是这组假设下填满队列的演算窗口。任务能等多久，还要看实际领取和恢复速度，因此容量要和排队时延目标一起校准。

下面对照限速、配额、并发上限和有界队列四种控制。限速用补充速率与突发容量两个量分别限制长期和短期放行。

| 控制 | 管住什么 | 管不住什么 |
| --- | --- | --- |
| rate limit (速率限制)：令牌补充速率 | 新工作的长期平均到达速度 | 下游能否及时完成 |
| 突发容量：桶深 | 短时成批提交 | 不提供无限的等待区 |
| quota (配额)，本例未设 | 较长周期（如每天、每月）的总量 | 某一时刻的并发 |
| concurrency limit (并发上限)：物理执行槽 | 同时运行的 attempt 与实时资源 | 排队和 outbox 积压 |
| 有界队列：等待槽 | 已受理、尚未开始的工作量 | 正在执行的 attempt 占用的资源 |

这些门槛同时生效。流量远超容量或遭到攻击时，每一层还能挡住什么，见支线[流量远超容量或遭到攻击时，每一层能挡住什么](#48.%20%E6%B5%81%E9%87%8F%E8%BF%9C%E8%B6%85%E5%AE%B9%E9%87%8F%E6%88%96%E9%81%AD%E5%88%B0%E6%94%BB%E5%87%BB%E6%97%B6%EF%BC%8C%E6%AF%8F%E4%B8%80%E5%B1%82%E8%83%BD%E6%8C%A1%E4%BD%8F%E4%BB%80%E4%B9%88%EF%BC%9F)。

### 数据库连接预算够不够？

执行槽算出了 worker 能同时跑多少任务。扩容时，API 和 worker 的进程还会一起推高数据库连接上限。本例先算所有客户端同时开满池的配置上限，再算在给定负载下平均有多少连接被借用。API 和 worker 各有 4 副本，每副本 2 个进程，每进程最多开 `8 + 2 = 10` 条连接。连接池公式见[连接池章](#28.%20ORM%20%E4%BC%9A%E8%AF%9D%E6%80%8E%E6%A0%B7%E5%80%9F%E7%94%A8%E8%BF%9E%E6%8E%A5%EF%BC%8C%E8%BF%9E%E6%8E%A5%E6%B1%A0%E4%B8%BA%E4%BB%80%E4%B9%88%E4%BC%9A%E8%80%97%E5%B0%BD%EF%BC%9F)。

| 连接使用者 | 计算 | 上限 |
| --- | ---: | ---: |
| API | `4 × 2 × 10` | 80 |
| worker | `4 × 2 × 10` | 80 |
| 其他共用这个库的服务（本例预留） | — | 40 |
| 应用配置上限合计 | `80 + 80 + 40` | 200 |
| 数据库连接预算（本例假设） | — | 240 |
| 余量 | `240 − 200` | 40 |

这是池**可以同时借出**的上限，不代表数据库此刻有 200 条活跃查询。relay (中继)、租约恢复器、迁移工具和运维连接若不在那 40 个预留里，要从剩下的 40 里单独列出。扩容 worker 副本会同时增加执行槽和连接上限；平台的自动扩缩容也不会替数据库增加连接容量。

下面只估受理事务和分页读取这两段的平均借用量。每页借用 20 ms，读取后释放，结果生成和上传时间不算进这笔借用。把各段实际速率乘上每项工作占用的连接秒数再相加。

~~~text
平均借用连接数 = 0.24 × λ_attempt + 0.010 × λ_受理
                 （每个 attempt 读 12 次 × 20 ms = 0.24 连接秒；每次受理 0.010 连接秒）
~~~

- 稳定处理 5 个每秒、每个一次 attempt：`5 × 0.24 + 5 × 0.010 = 1.25` 条。
- 达到规划的 7 个每秒：`7 × 0.24 + 7 × 0.010 = 1.75` 条。
- 若扩容到能稳定处理 20 个每秒：读取约 `4.8` 条、受理约 `0.2` 条，共 5 条。当前 64 个槽达不到这个速率，所以这是扩容后的需求，不是现在的实际借用量。

这些估算都不含长事务、慢查询、池等待，以及上传期间误持连接这类问题。平均借用量很低，并不说明单个进程的池不会排队：并发尖峰时，每进程 10 条的上限仍可能先到顶。

### 请求字节和结果存储会涨到多少？

**入口正文按收到的 HTTP 请求算。** 先假设每个新意图只发一次 8 KiB 的请求，并且入口收到了完整正文。平均为 `5 × 8 KiB = 40 KiB/s`，峰值为 `20 × 8 KiB = 160 KiB/s`，十分钟共 `20 × 600 × 8 KiB = 96,000 KiB = 93.75 MiB`。读完正文才拒绝的请求也在这个口径内。若有重放、同键冲突或断线，要用各次请求实际收到的字节修正总量。本例只计算正文，省略了 HTTP 头、TLS、网络重传和响应流量。

**结果对象。** 长期每秒 5 个 job 成功、每份 128 KiB、保留 7 天（604,800 s）：

~~~text
128 KiB × 5 个/s × 604,800 s ÷ 1,048,576 KiB/GiB = 369.140625 GiB ≈ 369 GiB
~~~

**job 与幂等元数据。** 按每秒 5 个 job 进入终态（成功、失败或取消都算）、每个 2 KiB、终态后保留 14 天（1,209,600 s）：

~~~text
2 KiB × 5 个/s × 1,209,600 s ÷ 1,048,576 KiB/GiB ≈ 11.54 GiB
~~~

2 KiB 已经包括每个 job 的一条记录（状态原地更新为终态）和它的幂等元数据，失败的 job 已在“每秒 5 个终态”里，不要再重复加一次。这两项都不含副本、索引、版本、压缩差异和删除延迟；若另存 attempt 历史或诊断事件，还要加上它们和清理滞后。

**写入速率。** 每秒 7 份都成功，结果写入约 `7 × 128 KiB = 896 KiB/s = 0.875 MiB/s`；30 个突发全部成功写入 `30 × 128 KiB = 3.75 MiB`；64 槽的理想完成率 10.67 个每秒对应约 `10.67 × 128 KiB ≈ 1.33 MiB/s`。这些是理想完成量，不是观测值。下载是另一份读取负载，要单独估算，不能和生成带宽混算。

### 怎样确认最先到顶的是哪一道？

估算只告诉你哪项预算可能先紧，最先到顶的瓶颈要靠分阶段加压找出来。用有代表性的请求大小、12 页读取和结果体量逐步加压，再分别跑这些场景：20 个每秒持续十分钟、30 个突发、240 槽占满、慢查询、对象上传变慢、重试、worker 丢失、租约重叠。每个场景按阶段记录受理、排队、执行、下载的时延 p50/p95/p99（6 秒只是假设的平均 attempt 时长，不是 p95 目标），并对照上文的门槛图和下表读信号：

| 门槛 | 到顶时最先看到的信号 | 常见误读 |
| --- | --- | --- |
| 准入速率 / 突发 | 429 增多；令牌放行率贴近 7 个每秒 | 把 429 当成服务故障，而它正是设计好的拒绝 |
| 等待槽 | 503 增多；槽占用贴近 240；最老 `queued` job 与最老 `pending` outbox 年龄上升 | broker 深度低就以为没有积压 |
| 物理执行槽 | 活跃槽贴近 64；被栅栏但仍存活的 attempt；领取延迟上升 | 调大 prefetch 能提高并行度 |
| 数据库连接 | 池 checkout 等待上升；SQL 时长上升 | 平均借用量低就以为池不会耗尽 |
| 数据库本身 | 处理器、I/O、锁等待上升 | 只看连接数 |
| 对象存储 | 上传时延与错误；对象体量增长 | 上传慢被当成 worker 慢 |
| 重试 | attempt 数 / 新 job 数明显大于 1.067 | 只看新 job 速率，忽略重试吃掉的槽秒 |

例如 broker 深度在下降，数据库中最老的 `queued` job 却等得越来越久。先用数据库查看它的 `available_at`，再看已到期的唤醒意图有没有发布、发布后有没有人领取。这样才能区分正常退避、relay 堵塞和 worker 容量不足。调整时以用户能接受的等待和完成时延为准。

### 本章产出与下一步

导出管线现在有一套写明了口径的上限：准入 7 个每秒、突发 30、等待槽 240、执行槽 64、应用连接上限 200；超出时在 202 之前以 429 或 503 拒绝，不留 job；已受理 job 的重排拿不到槽才落成可查询的容量失败。流量远超这些上限、甚至是攻击时，各层还能做什么，见本章支线[流量远超容量或遭到攻击时，每一层能挡住什么](#48.%20%E6%B5%81%E9%87%8F%E8%BF%9C%E8%B6%85%E5%AE%B9%E9%87%8F%E6%88%96%E9%81%AD%E5%88%B0%E6%94%BB%E5%87%BB%E6%97%B6%EF%BC%8C%E6%AF%8F%E4%B8%80%E5%B1%82%E8%83%BD%E6%8C%A1%E4%BD%8F%E4%BB%80%E4%B9%88%EF%BC%9F)。

主线五用这里的交接边界衡量用户结果。HTTP 受理看一次次请求，导出完成看已受理的 job，attempt 数则用来查内部重试和容量。用户没拿到报表时，这几项指标分别告诉我们问题可能卡在哪一步。见[怎样用用户结果衡量一个服务](#59.%20%E6%80%8E%E6%A0%B7%E7%94%A8%E7%94%A8%E6%88%B7%E7%BB%93%E6%9E%9C%E8%A1%A1%E9%87%8F%E4%B8%80%E4%B8%AA%E6%9C%8D%E5%8A%A1%EF%BC%8C%E5%B9%B6%E5%86%B3%E5%AE%9A%E8%BF%98%E8%83%BD%E4%B8%8D%E8%83%BD%E6%94%BE%E9%87%8F%EF%BC%9F)。

> [!info]- 来源
> - Little 定律及其有限均值、稳态条件：[Little, “A Proof for the Queuing Formula: L = λW,” Operations Research 9(3), 1961](https://pubsonline.informs.org/doi/abs/10.1287/opre.9.3.383)，DOI `10.1287/opre.9.3.383`，核对于 2026-11-12。本章只把它用于单位一致的均值演算。
> - 令牌桶在窗口 `T` 内的供给上界 `rT + b`：[IETF RFC 2216 §2](https://datatracker.ietf.org/doc/html/rfc2216#section-2)；[IETF RFC 1363](https://www.rfc-editor.org/rfc/rfc1363.html)，Token Bucket Rate / Size，1992-09。RFC 描述的是数据流量上界，本章改作“每个新逻辑 job 一枚令牌”的准入模型。
> - `429 Too Many Requests` 与 `Retry-After`：[IETF RFC 6585 §4](https://datatracker.ietf.org/doc/html/rfc6585#section-4)；`503 Service Unavailable`：[IETF RFC 9110 §15.6.4](https://datatracker.ietf.org/doc/html/rfc9110#section-15.6.4)；`202 Accepted`：[RFC 9110 §15.3.3](https://datatracker.ietf.org/doc/html/rfc9110#section-15.3.3)。令牌不足映射为 429、等待槽满映射为 503 是本例 API 的状态映射。
> - 持续过载时队列会增加等待并占用资源：[Google SRE Book, Addressing Cascading Failures — Queue Management](https://sre.google/sre-book/addressing-cascading-failures/#queue-management)；按配额拒绝多余工作：[Handling Overload](https://sre.google/sre-book/handling-overload/)，2016，核对于 2026-11-12。240 这个数不来自这些来源。
> - 服务目标与用户可见可靠性：[Google SRE Workbook, Implementing SLOs](https://sre.google/workbook/implementing-slos/)，核对于 2026-11-12；70% 利用率与分阶段压测方案是本例的工程假设。
> - 共享额度行的并发语义：[PostgreSQL 18, Read Committed](https://www.postgresql.org/docs/18/transaction-iso.html#XACT-READ-COMMITTED)，并发更新等待已锁行后在新版本上重检；同键新意图的唯一裁决：[Index Uniqueness Checks](https://www.postgresql.org/docs/18/index-unique-checks.html)。不能提供等效唯一裁决与行锁的数据库不能照搬这个额度行设计。
> - `QueuePool` 每进程最多 `pool_size + max_overflow`：[SQLAlchemy 2.1, Connection Pooling](https://docs.sqlalchemy.org/en/21/core/pooling.html)，核对于 2026-11-12；公式的权威讲解在 data 主线。
> - 本地桶按进程数放大的 `3 × (8 + 4) = 36` 是合成小例；所有负载、预算、保留期与对象大小均为教学设定，百分比与容量运算已按这些假设复算。
## 48. 流量远超容量或遭到攻击时，每一层能挡住什么？

上一章的导出 API 可以在工作太多时回 `429` 或 `503`。如果外部探针连 API 都到不了，同一套规则就无从生效。本支线回到报表读取，跟着一次过载从接入链路查到数据库，判断在哪一段减压，以及什么时候可以撤掉临时措施。denial of service (拒绝服务，DoS) 会耗尽服务所需的流量、连接或执行资源，distributed denial-of-service (分布式拒绝服务，DDoS) 则由多来源同时施压。入口确实能收到请求时，限额怎么计算仍用[容量章](#47.%20%E4%B8%80%E6%9D%A1%E5%BC%82%E6%AD%A5%E7%AE%A1%E7%BA%BF%E8%83%BD%E6%8E%A5%E5%A4%9A%E5%B0%91%E5%B7%A5%E4%BD%9C%EF%BC%8C%E8%B6%85%E5%87%BA%E6%97%B6%E5%9C%A8%E5%93%AA%E9%87%8C%E6%8B%92%E7%BB%9D%EF%BC%9F)的口径。

### 案例：报表读取接口遭到洪泛

这次 `user-17` 直接查询有权读取的报表 42，结果随当前 HTTP 请求返回。长范围需要更多数据库工作，所以示例按查询范围划分成本。“工作点”是合成的相对成本单位，用来比较两种读取的资源开销。

- `GET /v1/accounts/acct-17/reports/42?days=7`：短范围读取，1 点；
- `GET /v1/accounts/acct-17/reports/42?days=365`：长范围汇总，4 点。

图沿 Internet Service Provider (互联网服务提供商，ISP)、接入链路、边缘代理、报表 API 和数据库逐层观察。边缘可以组合 Content Delivery Network (内容分发网络，CDN) 和 Web Application Firewall (Web 应用防火墙，WAF)。这里只画容量相关的路径，同源 BFF 和会话检查仍照前章的部署。应急时，上游可以先改路到 scrubbing (清洗) 服务，过滤流量后才转入接入链路。本例按下面的合成输入演算。

| 取值 | 数值 |
| --- | ---: |
| 接入链路容量 | 1 Gbit/s |
| API 全局工作预算：突发 / 持续 | 80 点 / 40 点每秒 |
| 长范围汇总：最多同时运行 / 最多等待 | 12 个 / 6 个 |

![请求经过的层次、各层可观察的信号和可执行的减压位置](../../engineering-foundations/services/resources/web-availability-and-ddos-protection-boundaries.svg)

### 过载发生在哪一层，就在哪一层减压

平时先留好各层基线。探针失败时，把同一时间段的链路、边缘、API 和数据库信号摆在一起，沿请求路径看哪一层先达上限。下表是一次从链路饱和到能重新访问边缘、再发现长查询积压的排查。

| 阶段与同时观察到的信号 | 解释与处理 |
| --- | --- |
| **平常。** 链路约 300 Mbit/s（30%）；边缘约 200 个请求每秒，其中进入报表 API 的短读取约 20 个每秒，即约 20 点每秒；API 与数据库等待平稳 | 这是本例的基线。200 个每秒是边缘总量，不是报表 API 的工作量；20 点每秒低于 40 点每秒的全局预算。按链路、边缘、路由和数据库资源分层保存时间序列 |
| **网络洪泛。** 清洗尚未启用，ISP 在其入口测到约 1.4 Gbit/s；接入接口遥测显示占用 100%、丢包上升；外部探针失败；API 请求数和数据库负载**没有**相应上升 | 1.4 Gbit/s 是清洗前在 ISP 侧观测的值，不是接入接口的实际吞吐，接口饱和要由接口遥测另行证实。按预案通知 ISP 或托管商启用清洗并改路；应用限额和扩容碰不到没到达应用的流量 |
| **应用洪泛。** 清洗与改路生效后，接入接口约 620 Mbit/s（62%），丢包回落，独立探针能到达边缘。此时边缘每秒转发 250 个通过认证和报表授权的长范围汇总，数据库连接等待上升 | 当前首先要保护 API 和数据库。每个汇总 4 点，入站约 `250 × 4 = 1,000` 点每秒，是 40 点每秒预算的 25 倍。在昂贵查询之前扣减工作预算，并分别限制运行数与等待数 |
| **降载之后。** 链路和 API 错误下降；数据库等待、并发占用和队列年龄逐步回落；合法探针恢复 | 不因为一次成功响应就撤掉规则，按本章最后一节的证据分步撤销 |

这些观测是合成输入，不是抓包、日志或压测结果。实际要和服务自身的基线、区域、路由和资源上限对照；合法突发也可能产生很高的请求数，攻击源还可能分散或伪装。把各层指标和**外部用户探针**一起看，才能区分三种情况：流量没到 API；请求到了但成本太高；依赖已经在排队。

### 各层的控制能力与盲区

每种防护只能作用于它**实际收到**的流量：

| 层 | 能看到、能做什么 | 做不到什么 |
| --- | --- | --- |
| ISP、托管商、上游网络 | 链路比特率、包率、丢包和路由状态；预先约定的清洗、按协议封禁、改路 | 上游没提供清洗或改路时，源站救不回已被塞满的接入链路；清洗也要避免把合法用户一起丢掉 |
| 边缘代理、CDN、WAF | 连接数、加密握手、请求大小、解析耗时、HTTP 路由；限制头部和正文大小与超时，挡已识别的模式，缓存适合共享的公开表示 | 单来源额度有误差，边缘也缺少业务授权和查询成本。入口控制只在实际经过边缘的流量上生效 |
| API 与业务逻辑 | 已认证主体、账户、路由、输入范围、估算成本、响应时延；按作用域限额，先授权再估成本，在昂贵查询前限制并发 | 只按请求数计费，会把一次廉价读取和一次长汇总算成同样的工作；范围选错或额度过低会误伤正常用户 |
| 数据库、缓存、worker、队列 | 活跃连接与池等待、处理器使用率、队列长度与最老任务年龄；限制查询、并发、等待队列、执行时长和返回量 | 无界地加长队列只会把过载推迟，最后耗尽内存、连接或存储，并拉长恢复时间；应用降级也撤不回已被占满的上游网络 |

关于边缘层，有三点要单独说明：

- WAF 适合在它能看到请求的地方挡掉已知的恶意模式或异常频率。它不是账户授权器，也未必认得出“格式合法、却会触发昂贵查询”的请求。各家边缘服务能检查的请求部分和超限时的行为不同，要明确配置超限时的规则，不能假设它检查了完整请求。
- CDN 能吸收部分请求，在边缘返回重复的**公开**内容。账户私有的报表不能作为未隔离的共享缓存对象返回（缓存规则见[一份 HTTP 响应什么时候可以直接复用](#34.%20%E4%B8%80%E4%BB%BD%20HTTP%20%E5%93%8D%E5%BA%94%E4%BB%80%E4%B9%88%E6%97%B6%E5%80%99%E5%8F%AF%E4%BB%A5%E7%9B%B4%E6%8E%A5%E5%A4%8D%E7%94%A8%EF%BC%8C%E4%BB%80%E4%B9%88%E6%97%B6%E5%80%99%E5%BF%85%E9%A1%BB%E5%9B%9E%E6%BA%90%E7%A1%AE%E8%AE%A4%EF%BC%9F)）。
- 如果架构依赖 CDN 作为唯一入口，源站就要只接受可信边缘转发的请求，否则攻击者可以绕过 CDN 直达源站。

> [!info] 实例：AWS WAF 的超限请求组件（核对于 2026-11-13）
> AWS WAF 可以按请求组件的大小匹配并阻止超限内容，但正文能检查多少字节取决于前置的 AWS 服务；批量检查全部头部另有字节数和头部数量的上限，单个头部的检查不受这组批量上限限制。允许超限内容通过时，WAF 未必检查了完整组件。这是 AWS 的配置行为，不是所有边缘服务的统一规则。

### 来源地址能信多少？

应用在代理后面看到的 `Forwarded` 或 `X-Forwarded-For` 字段，不能直接当成可信的客户端身份。转发链上的任何节点，包括客户端自己，都可能修改这些字段。只有确认直连来源是可信代理，并由代理重写或正确维护这些字段之后，才可以据此使用来源地址。

Network Address Translation (网络地址转换，NAT) 会让多个正常用户共享一个公网地址，分布式流量又有很多来源。可信的来源地址适合用在身份未知的早期阶段，深入到已认证的请求后，可以用更精确的主体与账户维度限制工作。

### 检查顺序和限额键随请求阶段变化

一个请求越往里走，服务知道的信息越多，能用的限额键也越精确；越靠后的检查也越贵。所以按这个顺序做：

1. **先检查 HTTP 入口。** 限制连接数和包络大小，检查能否按 HTTP 解析。此时主体未知，只能依赖连接、可信来源或入口路由。
2. **再查业务权限。** 确认主体和它是否有权读 `acct-17` 的报表 42，错误顺序沿用[API 契约章](#%E5%A4%9A%E4%B8%AA%E9%94%99%E8%AF%AF%E5%90%8C%E6%97%B6%E6%88%90%E7%AB%8B%E6%97%B6%E5%85%88%E6%8A%A5%E5%93%AA%E4%B8%AA)。
3. **为已授权请求估算开销。** 从核实的查询范围推算 `days=365` 要扣 4 点。已认证的主体、账户和路由确定扣哪份额度，工作点确定扣多少。
4. **在昂贵查询之前申请预算和执行位置。**

几条不能做的事：不要信任客户端自报的账户、权重或任意转发头；不要把登录失败锁定做成攻击者可以远程触发的封禁（攻击者故意输错密码就能锁住别人的账户）；也不要指望图形人机验证（CAPTCHA）：它能给某些易被滥用的功能增加一点摩擦，却挡不住塞满链路的流量，也代替不了大小、连接、速率和工作量上限。

**一起裁决预算和位置。** 长汇总还在当前 HTTP 请求里等结果。它通过授权之后，要同时获准使用调用方额度和全局工作预算，并预留一个位置。12 个运行位有空，就立即运行。运行位满了而 6 个等待位还有余量，就排队。只有预算不足或两类位置都占满了才拒绝。这条等待队列服务的是仍在等待结果的读取请求，导出 job 的持久受理和等待槽仍按上一章处理。

这样位置可能比令牌先成为约束。所有位置都空、各主体额度充足时，80 点的突发预算理论上能支付 `80 ÷ 4 = 20` 个长汇总，但 12 个运行位加 6 个等待位最多只收 18 个，共扣 `18 × 4 = 72` 点。持有 18 个也不代表它们都能及时完成。

**全局预算决定稳态上限。** 每主体的额度保证公平，全服务的工作预算保护数据库的总容量，两者叠加使用。回到应用洪泛阶段：即使 40 点每秒的全局补充全部分给长汇总，稳态下也最多接受 `40 ÷ 4 = 10` 个每秒，而到达的是 250 个每秒。其他业务还要分预算，实际上限更低；突发额度只能让拒绝晚一点发生。

### 拒绝时怎样回应，客户端怎样配合？

在这条读取路径上，单个调用方超过额度，可以收到带 `Retry-After` 的 `429`。如果服务的运行位和等待位都满了，可以收到 `503`，同样可以附等待提示。客户端用这个结果决定本次查询是否还值得重试，已运行和等待的查询各自继续由服务管理。

过载很严重时，连生成拒绝响应也要消耗资源。入口可以关闭连接，客户端此时只会看到这次连接失败，没有供它读取的 HTTP 状态码。

客户端要尊重等待提示和自己的 deadline (截止时间)，用有上限、带抖动的指数退避，避免许多客户端在同一秒重试形成第二波流量，并且只让一层重试（理由和公式见[写请求超时后怎样安全重试](#40.%20%E5%86%99%E8%AF%B7%E6%B1%82%E8%B6%85%E6%97%B6%E5%90%8E%EF%BC%8C%E6%80%8E%E6%A0%B7%E6%9F%A5%E6%B8%85%E7%BB%93%E6%9E%9C%E5%B9%B6%E5%AE%89%E5%85%A8%E9%87%8D%E8%AF%95%EF%BC%9F)）。会启动异步导出的写请求，容量不足时在 202 之前拒绝，规则同上一章。

**负载削减。** load shedding (负载削减) 是停止接纳暂时无法处理的新工作，先保住仍能可靠提供的路径。本例可以暂停 365 天汇总，把容量留给短范围读取；产品允许的话，也可以从**按账户隔离、经过授权**的缓存提供带时效说明的旧快照。不能为了“快速响应”从共享 CDN 返回别的账户的报表：读缓存仍要走正确的身份和授权边界。单靠 WAF 规则、验证码或 CDN，无法保证 API 和数据库会恢复。

### 什么时候可以撤掉缓解措施？

先用各层证据确认应急措施已经恢复合法流量，再分步撤掉临时规则。清洗仍开着时看到 620 Mbit/s 只说明清洗后的接入链路有余量。要撤清洗，需要上游的清洗前信号。要恢复长汇总，则需要单独验证长查询和数据库还有多少余量。

1. **上游。** ISP 或托管商确认清洗路由已生效；清洗后的接入接口低于 1 Gbit/s，丢包回落，来自独立网络的探针能稳定到达边缘。仅凭清洗后的 620 Mbit/s 判断不了原始洪泛是否已结束：停用清洗或改回原路由之前，还要看 ISP 侧清洗前的流量和提供商对安全回切的判断，切换过程中继续观察丢包。
2. **边缘。** 边缘请求数和回源率回落；“源站拒绝非可信代理直连”的检查通过；公开静态资源的缓存命中上升时，没有把私有报表放进共享缓存。
3. **API 与依赖。** 长汇总并发不超过 12、等待不超过 6，且等待年龄在下降；数据库池等待和查询时延回到基线附近。缓解期间限额拒绝可能先上升，所以要同时看合法用户成功率、被拒工作和依赖负载，不能只看 API 错误数下降。
4. **授权与限额探针。** 用 `user-17` 读 `acct-17` 的短范围报表，核对内容正确；用与 `acct-17` 无成员关系的 `user-29` 重复探测，仍按 API 合同得到与不存在的报表相同的 404（见[服务怎样逐次确认主体能做这个动作](#36.%20%E6%9C%8D%E5%8A%A1%E6%80%8E%E6%A0%B7%E9%80%90%E6%AC%A1%E7%A1%AE%E8%AE%A4%E8%BF%99%E4%B8%AA%E4%B8%BB%E4%BD%93%E8%83%BD%E5%AF%B9%E8%BF%99%E4%BB%BD%E8%B5%84%E6%BA%90%E5%81%9A%E8%BF%99%E4%B8%AA%E5%8A%A8%E4%BD%9C%EF%BC%9F)）；耗尽单个主体的令牌后，应得到限额响应，而不是继续启动重查询。
5. **长查询。** 若曾暂停 365 天汇总，先给 `user-17` 放开一次合法的长汇总，核验结果、查询耗时、数据库等待、并发和队列；稳定后再逐步恢复正常准入。短读取正常不能证明长查询已恢复。
6. **客户端。** 收到 `Retry-After` 的客户端确实等待了；临时限制分步放宽时，重复同一组短读、长汇总和无权探针，观察合法成功率、拒绝率、链路和数据库信号。任何一项回退，就恢复刚放宽的策略并重新定位瓶颈。常驻的工作预算和并发、等待上限按实测容量保留。

应急结束后，记录开始和结束时刻、受影响的路由、各层信号、提供商和边缘动作、拒绝与误伤情况、恢复探针的结果，再据此调整常驻额度和预案。事后复盘的通用流程见[发布后用户结果变坏，怎样定位并确认恢复](#62.%20%E5%8F%91%E5%B8%83%E5%90%8E%E7%94%A8%E6%88%B7%E7%BB%93%E6%9E%9C%E5%8F%98%E5%9D%8F%EF%BC%8C%E6%80%8E%E6%A0%B7%E4%BB%8E%E4%BF%A1%E5%8F%B7%E8%B5%B0%E5%88%B0%E6%A0%B9%E5%9B%A0%E5%B9%B6%E7%A1%AE%E8%AE%A4%E6%81%A2%E5%A4%8D%EF%BC%9F)。

### 本支线产出

回切后，从用户所在网络重复短读、长汇总和无权访问的探针，把结果与本章开头的基线对照。这些可观察的用户结果，也是下一条主线验收改动的依据。主线五从[怎样判断一个抽象值不值得引入？](#49.%20%E6%80%8E%E6%A0%B7%E5%88%A4%E6%96%AD%E4%B8%80%E4%B8%AA%E6%8A%BD%E8%B1%A1%E5%80%BC%E4%B8%8D%E5%80%BC%E5%BE%97%E5%BC%95%E5%85%A5%EF%BC%9F)开始，后面会用[服务指标](#59.%20%E6%80%8E%E6%A0%B7%E7%94%A8%E7%94%A8%E6%88%B7%E7%BB%93%E6%9E%9C%E8%A1%A1%E9%87%8F%E4%B8%80%E4%B8%AA%E6%9C%8D%E5%8A%A1%EF%BC%8C%E5%B9%B6%E5%86%B3%E5%AE%9A%E8%BF%98%E8%83%BD%E4%B8%8D%E8%83%BD%E6%94%BE%E9%87%8F%EF%BC%9F)和[事故复验](#62.%20%E5%8F%91%E5%B8%83%E5%90%8E%E7%94%A8%E6%88%B7%E7%BB%93%E6%9E%9C%E5%8F%98%E5%9D%8F%EF%BC%8C%E6%80%8E%E6%A0%B7%E4%BB%8E%E4%BF%A1%E5%8F%B7%E8%B5%B0%E5%88%B0%E6%A0%B9%E5%9B%A0%E5%B9%B6%E7%A1%AE%E8%AE%A4%E6%81%A2%E5%A4%8D%EF%BC%9F)分别检验正常变化和故障恢复。

> [!info]- 来源
> - DoS/DDoS 的多层攻击面、资源密集型输入、限速、ISP 与过滤服务的边界、CAPTCHA 不能防 DoS：[OWASP Denial of Service Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Denial_of_Service_Cheat_Sheet.html)，Fundamentals、Analyzing DoS attack surfaces、Application attacks、Input validation、Rate limiting、ISP-Level remediations、Global-Level remediations，核对于 2026-11-13。
> - 流量基线、攻击指标、联系 ISP/托管商、上游过滤与 CDN、事后分析：[CISA、FBI、MS-ISAC, Understanding and Responding to Distributed Denial-of-Service Attacks](https://www.cisa.gov/sites/default/files/2024-03/understanding-and-responding-to-distributed-denial-of-service-attacks_508c.pdf)，2024-03，What Steps Before、How to Know、How to Respond、After an Attack，核对于 2026-11-13。
> - `429` 与攻击期间不必对每个请求都生成 `429`：[IETF RFC 6585](https://www.rfc-editor.org/rfc/rfc6585.html)，§4、§7.2，2012-04；`503` 与 `Retry-After`：[IETF RFC 9110](https://www.rfc-editor.org/rfc/rfc9110.html)，§10.2.3、§15.6.4，2022-06。
> - 过载时拒绝多余工作、按关键程度保护路径、连接负载：[Google SRE Book, Handling Overload](https://sre.google/sre-book/handling-overload/)，Customer Quotas and Throttling、Criticality、Load from Connections，O’Reilly 2016；随机指数退避与避免多层重试放大：[Addressing Cascading Failures — Retries](https://sre.google/sre-book/addressing-cascading-failures/#retries)。
> - CDN 只应是实际请求路径的入口，源站要防绕过：[AWS Best Practices for DDoS Resiliency, Protecting your origin (BP1, BP5)](https://docs.aws.amazon.com/whitepapers/latest/aws-best-practices-ddos-resiliency/protecting-your-origin-bp1-bp5.html)，核对于 2026-11-13；所列 CloudFront 与 VPC origin 配置是 AWS 的实现例。
> - 超限请求组件的检查范围：[AWS WAF, Oversize web request components](https://docs.aws.amazon.com/waf/latest/developerguide/waf-oversize-request-components.html)，核对于 2026-11-13。
> - 私有响应不得在共享缓存间复用：[IETF RFC 9111](https://www.rfc-editor.org/rfc/rfc9111.html)，§5.2.2.7，2022-06。
> - 转发地址字段可被链上节点或客户端修改：[IETF RFC 7239](https://www.rfc-editor.org/rfc/rfc7239.html)，§8.1，2014-06；可信代理配置示例：[nginx ngx_http_realip_module](https://nginx.org/en/docs/http/ngx_http_realip_module.html)，`set_real_ip_from` 与 `real_ip_header`，核对于 2026-11-13。
> - 令牌桶 `burst + rate × T` 的供给上界：[IETF RFC 1363](https://www.rfc-editor.org/rfc/rfc1363.html)，1992-09；权威讲解在容量章。
## 49. 怎样判断一个抽象值不值得引入？

本章回答：面对一条新需求，怎样判断该加一个接口、注册表或分层，还是直接改几行分支。答案是先看这次变化会传播到哪些代码，只有当一个抽象能缩小这种传播、而且收益大于维护新边界的成本时才引入它。SOLID、DRY、YAGNI 这些原则都是预测传播的工具，本章按“变化来了先看哪里”的顺序使用它们，而不是逐条背诵。

**案例。** 本章和两条支线先用一个合成的页面编辑器，看同一种变化反复出现时应该把代码改在哪里。页面当前公开的是 revision (修订) r16，分组 `section-1` 下依次是按钮 `button-1` 和标题 `heading-1`。一次确认的文档编辑会产生一个新修订，编辑者可以预览并保存它。访客则始终读最近一次成功发布的修订，所以编辑者和访客可能同时看到不同版本。

新需求是增加图片节点（`image`），并规定**发布时**每张图片的 alt text (替代文本) 必须非空。编辑者还没填写时，`alt` 存为空字符串，草稿照样可以预览和保存。预期结果是：

- 插入 `image-1`、`alt` 为空，得到草稿 r17：可预览、可保存，发布 r17 被拒绝，访客仍看到 r16。
- 补上 `alt: '页面结构图'`，得到 r18：发布通过，访客看到 r18。

“所有图片都要非空 alt”是本例的产品约定。真实产品要区分用途：装饰图或与邻近文字重复的图片应使用空 `alt`。另假设现有存储格式已能保存任意 `type` 与 `props`，不必改存储契约。

### 一次需求会改到哪些地方？

最直接的做法是在用到节点类型的地方各加一个 `switch (node.type)` 分支。如果工具栏和粘贴各自填写默认属性，草稿检查、画布渲染和发布门禁也各按类型分支，新增 `image` 就需要改这五处。保存时遍历文档的逻辑可以通用，因为存储接受任意 `type` 和 `props`。这个清单让我们能具体比较，引入抽象后哪几处入口可以复用同一套分发逻辑。

判断要不要引入抽象，先回答三个问题：

1. 这条需求实际要改哪些代码？
2. 这次改动会不会迫使不相关的调用者、规则或发布单元跟着改？
3. 新边界能不能缩小这种传播？缩小的部分是否大于维护这个边界的成本？

后面几节是这三个问题在不同位置的回答：职责按谁提出变化来划分，扩展点留给反复出现的变化，接口按调用者需要来切，重复要看是不是同一份知识。

### 按变化来源划分职责：草稿合法与可发布是两道检查

**Single Responsibility Principle (单一职责原则，SRP)** 并不要求一个类只有一个方法。Robert C. Martin 的表述是“一个模块只应有一个变化的理由”，而“理由”对应提出需求的那一方。编辑器里至少有三个来源：

- 编辑器本身定义草稿结构：`alt` 必须是字符串。
- 产品或合规方定义发布规则：发布时 `alt` 非空。
- 设计系统定义视觉呈现：图片的圆角和阴影。

如果把它们绑在一起，一方的变化就会打断另一方的工作。画布渲染函数若也检查发布用的非空 `alt`，未填完的草稿就无法预览；保存入口若复用发布门禁，草稿就无法保存。把“草稿结构检查与预览”和“发布前的完整性检查”分开，视觉样式改动也不会影响草稿能否编辑。分开之后，案例里的两个修订走出不同结果：

| 修订 | 草稿检查 | 预览与保存 | 发布该修订 |
| --- | --- | --- | --- |
| r17：`image-1` 的 `alt: ''` | 通过，字段类型完整 | 画布生成 `<img alt="">` 描述符；文档所有者保存 r17 | 发布门禁拒绝；公开版仍是 r16 |
| r18：`alt: '页面结构图'` | 通过 | 预览新属性；保存 r18 | 发布门禁接受；公开版切到 r18 |

发布失败只拒绝了这一次发布请求，不撤销已保存的 r17。浏览器里的即时提示只帮编辑者早发现问题；服务端收到发布请求时，仍要按服务端保存的那个修订重新检查，因为客户端检查可以被绕过。

反过来，也不能因为类里出现两个名词就机械拆分。若只有一个简单的预览函数，校验和生成视图总是因同一条规则一起变化，把它拆成几个接口和文件只会拉长追踪路径。拆分的依据是证据：这次变更由谁提出，哪条保证要同步修改，哪些调用者只依赖其中一部分。

### 变化点反复出现时，用注册表收拢分支

**Open/Closed Principle (开闭原则，OCP)** 的目标是：一个相对稳定的模块可以沿已知变化点扩展，而不必改动核心。它不要求代码永不修改，也不能让没预料到的需求自动适配。

如果“新增一种节点类型”已经反复发生，可以把每种类型的行为登记到同一份注册表。入口按 `type` 查找当前阶段要执行的行为。`validateDraft` 和 `validatePublish` 返回错误列表，空列表表示通过。`render` 读取通过草稿检查的节点，返回画布要显示的内容。下面节选标题和图片的登记项，实际文档中的分组和按钮也各有登记。创建节点时共用的默认值在[工厂一节](#%E5%B7%A5%E5%8E%82%EF%BC%9A%E5%A4%9A%E4%B8%AA%E5%85%A5%E5%8F%A3%E5%85%B1%E4%BA%AB%E5%90%8C%E4%B8%80%E5%A5%97%E5%88%9B%E5%BB%BA%E8%A7%84%E5%88%99)处理。

~~~javascript
const nodeTypes = new Map([
  ['heading', {
    validateDraft: n =>
      typeof n.props.text === 'string' &&
      Number.isInteger(n.props.level) && n.props.level >= 1 && n.props.level <= 6
        ? [] : ['标题需要字符串文本和 1–6 级层级'],
    render: n => ({ tag: `h${n.props.level}`, text: n.props.text }),
    validatePublish: () => [],
  }],
  ['image', {
    validateDraft: n => typeof n.props.src === 'string' && typeof n.props.alt === 'string'
      ? [] : ['图片需要字符串 src 和 alt'],
    render: n => ({ tag: 'img', src: n.props.src, alt: n.props.alt }),
    validatePublish: n => (n.props.alt.trim() ? [] : [`${n.id}: alt must not be empty`]),
  }],
]);

function definitionFor(node) {
  const definition = nodeTypes.get(node.type);
  if (!definition) throw new RangeError(`unsupported type: ${node.type}`);
  const errors = definition.validateDraft(node);
  if (errors.length) throw new TypeError(`invalid draft node ${node.id}: ${errors.join(', ')}`);
  return definition;
}

const renderNode = node => definitionFor(node).render(node);             // 画布预览
const publishErrors = nodes =>                                           // 发布门禁
  nodes.flatMap(node => definitionFor(node).validatePublish(node));
~~~

用图片节点走一遍。r17 的 `image-1` 带有 `src: '/media/diagram.png'` 和 `alt: ''`，两个属性都是字符串，所以草稿检查通过。`renderNode` 返回 `{"tag":"img","src":"/media/diagram.png","alt":""}`，保存时的节点检查也在 `definitionFor` 返回后结束。发布还要调用 `validatePublish`，此时返回 `["image-1: alt must not be empty"]`。到 r18 补上替代文本，这个节点的发布检查才返回 `[]`。

新增图片只需登记一项定义，画布、保存和发布都从同一个注册表读取，不必再各加一个 `image` 分支。登记本身仍是代码变更；OCP 的收益在于不必改动所有已有调用路径。

注册表也有成本：类型、校验器和渲染器必须保持一致，错误处理和注册时机要约定。如果只有一两个稳定的类型，`switch` 更直观。

### 替换实现时，子类型不能改变调用者依赖的行为

**Liskov Substitution Principle (里氏替换原则，LSP)** 讨论的是行为契约，不只是继承关系或相同的方法名。注册表里的 `render` 就是一份契约：画布依赖“只要节点通过草稿检查，`render(node)` 就同步返回预览描述符”。

假设有人为图片写了一个 `ImagePreviewRenderer` 替换默认实现，它要求调用者先下载图片，否则对同一个合法节点抛出“暂不支持”。这个实现加强了前置条件，画布无法安全地用它替换原实现。可行的做法有两种：

- 仍然同步返回 `<img>` 描述符，让浏览器自己加载资源。
- 如果产品确实要等加载结果，就把 `render` 契约整体改成异步，并让所有现有调用者处理加载状态。

不能只在一个子类型里悄悄改变行为。判断能否替换时，列清前置条件、后置保证、错误结果和状态不变量：子类型不能要求调用者额外准备条件，也不能撤回基类已经承诺的结果。Liskov 与 Wing 的形式化定义把这些可观察行为与类型不变量一起纳入。

### 接口按调用角色切分，依赖指向策略一侧

**Interface Segregation Principle (接口隔离原则，ISP)** 针对的问题是：调用者被迫依赖自己用不到的能力。画布只需要把节点渲染成视图；发布流程需要校验文档并持久化。如果两者都依赖一个同时包含编辑、渲染、校验、存储和发布的大接口，任何一方的变化都可能拉着另一方重新编译、测试或部署。

按稳定的调用角色拆分：画布依赖 `NodeRenderer`，发布流程依赖 `DocumentValidator` 和 `DocumentWriter`。这不等于给每个类、每个调用点都新建专属接口；Martin 也提醒接口切得过细，数量和关系会变得难以维护。

若发布流程直接从数据库取草稿，测试 r17 因空 `alt` 无法发布时，也得先连库、准备草稿。更换存储还要改发布模块。Dependency Inversion Principle (依赖倒置原则，DIP) 让发布模块定义自己需要的读取和写入契约，由存储侧实现。下例用 `loadRevision` 取草稿，按 ID 存放的节点经 `Object.values` 送给发布检查，通过后才交给 `DocumentWriter` 写快照。代价是多了接口和启动时的装配。

~~~javascript
// 发布模块：契约由使用方定义，只要求 write(snapshot)
async function publish(revision, { loadRevision, writer }) {
  const document = await loadRevision(revision);
  const errors = publishErrors(Object.values(document.nodes));
  if (errors.length) return { ok: false, errors };
  await writer.write({ revision, document });
  return { ok: true, revision };
}

// 组合入口：把具体的数据库适配器交给发布流程
// publish(18, { loadRevision: drafts.load, writer: postgresSnapshotWriter });
~~~

测试可以给 `loadRevision` 一份 r17 的已保存文档，断言返回图片的发布错误且 `writer.write` 调用次数为零。换成 r18，检查通过后会把这个修订交给 `writer.write`。这两个依赖都由发布模块定义用途，数据库适配器按契约提供实现。**dependency injection (依赖注入)** 负责把实现传进来。如果文档只写进一个简单的内存对象，直接调用就能达到同样的效果。

### DRY 消除的是重复知识，不是相似代码

DRY (Don't Repeat Yourself) 出自 Hunt 与 Thomas：每份知识在系统中只有一个清楚、权威的表示。判断标准是：一次需求变更是否必须在多个位置、以不同形式同步修改。

- **相似但不是同一知识。** 标题文本和按钮标签恰好都是字符串，含义却不同。把它们合成一个含糊的 `text` 字段，调用者反而更难判断含义。
- **同一知识被分头维护。** “哪些节点可以发布”若在编辑预览和发布流程里各写一份列表，两份迟早不一致。应找到这条政策的所有者，例如让两处都读注册表里的 `validatePublish`。
- **同一知识在两处执行。** 浏览器的即时提示和服务端的权威校验处在不同信任边界，必须分别执行。只要两处读取同一份规则定义，执行两次并不违反 DRY。

### 什么时候引入扩展点，什么时候拆掉它？

KISS (Keep It Simple) 要求方案与当前变化规模相称。YAGNI (You Aren't Gonna Need It) 提醒不要凭假想的插件需求预建多层接口：Martin Fowler 指出，未被使用的扩展点也会增加当下的复杂度。

在本例里，可以这样判断：

- **第一次新增类型、只有一处调用。** 直接加一个分支更简单。
- **多种类型接连要求修改同一批入口。** 用工厂共用创建规则，用按类型登记的行为收拢检查和渲染分支。
- **引入之后继续观察。** 每次新增是否真的只需登记一项定义？一致性问题是否只是从分支转移到了注册表和类型声明之间？扩展机制本身开始变复杂时，就重新评估这个边界。

### 组件和分层各解决什么问题？

前面讨论的是规则怎样组织，代码在界面和模块上怎样拆分是另外两个问题。

一块小预览用同一个函数渲染即可。画布怎样绘制和检查器怎样编辑开始独立变化时，一段共用的界面代码容易让改样式也碰到属性编辑。component-based architecture (基于组件的架构) 按这两类交互拆分界面，`Canvas` 呈现文档树，`Inspector` 编辑选中节点，`NodeView` 呈现一种节点类型。每个组件都多一条数据和回调的接口，文档仍由同一个所有者提交。

分层按职责把交互状态、文档命令、持久化和视图分开。这个编辑器只需要少数几层：

- 会话控制器持有当前选择 `selectedId` 和拖动预览 `dragPreview`。
- 文档所有者接受命令，校验编辑期的文档规则，产生新修订。
- 存储适配器保存一个指定修订。
- 视图读取会话和文档的投影。

只有某一层确实承载独立的规则或依赖边界，才值得拆成独立的包或服务。给每个组件都配一套“控制器—服务—仓库”，会增加跨层跳转，却未必缩小变化范围。

### 本章产出与下一步

本章给出一套判断顺序：先列出一条需求会改到的代码，再按变化来源划分职责，只在变化反复出现时引入扩展点，并持续检查扩展点是否真的缩小了修改范围。页面编辑器的边界因此确定为：注册表负责按类型分发，草稿检查与发布门禁分开，文档所有者是唯一能产生修订的模块。

两条支线沿用同一个编辑器：[工厂、策略、观察者和单例各解决什么协作问题](#50.%20%E5%B7%A5%E5%8E%82%E3%80%81%E7%AD%96%E7%95%A5%E3%80%81%E8%A7%82%E5%AF%9F%E8%80%85%E5%92%8C%E5%8D%95%E4%BE%8B%E5%90%84%E8%A7%A3%E5%86%B3%E4%BB%80%E4%B9%88%E5%8D%8F%E4%BD%9C%E9%97%AE%E9%A2%98%EF%BC%8C%E4%BD%95%E6%97%B6%E5%A4%9A%E4%BD%99%EF%BC%9F)把“创建—校验—提交—通知”落实成对象协作；[页面编辑器怎样建模文档、编辑会话和发布快照？](#51.%20%E9%A1%B5%E9%9D%A2%E7%BC%96%E8%BE%91%E5%99%A8%E6%80%8E%E6%A0%B7%E5%BB%BA%E6%A8%A1%E6%96%87%E6%A1%A3%E3%80%81%E7%BC%96%E8%BE%91%E4%BC%9A%E8%AF%9D%E5%92%8C%E5%8F%91%E5%B8%83%E5%BF%AB%E7%85%A7%EF%BC%9F)说明这三份数据怎样分开保存，r17 为什么不会混进公开页面。

主线接下来回到报表服务。设计决定了代码怎样分块，但缺陷仍会出现：下一章[怎样把一份缺陷报告变成可证伪的反例，并用证据审查修复？](#52.%20%E6%80%8E%E6%A0%B7%E6%8A%8A%E4%B8%80%E4%BB%BD%E7%BC%BA%E9%99%B7%E6%8A%A5%E5%91%8A%E5%8F%98%E6%88%90%E5%8F%AF%E8%AF%81%E4%BC%AA%E7%9A%84%E5%8F%8D%E4%BE%8B%EF%BC%8C%E5%B9%B6%E7%94%A8%E8%AF%81%E6%8D%AE%E5%AE%A1%E6%9F%A5%E4%BF%AE%E5%A4%8D%EF%BC%9F)从一份越权报告出发，讲怎样把症状写成可证伪的反例，沿调用路径找到丢失的条件。

> [!info]- 来源
> - **SRP 的“变化理由”对应提出需求的一方**（“按变化来源划分职责”）：Robert C. Martin, “The Single Responsibility Principle,” 2014-05-08，“What defines a reason to change?” 至结尾：[原文](https://blog.cleancoder.com/uncle-bob/2014/05/08/SingleReponsibilityPrinciple.html)。
> - **OCP、LSP、DIP 与 ISP，以及接口切得过细的代价**（“注册表”“子类型”“接口”三节）：Robert C. Martin, “Design Principles and Design Patterns,” 2000，OCP pp. 4–8、LSP pp. 8–12、DIP pp. 12–14、ISP pp. 14–16：[PDF](https://objectmentor.com/resources/articles/Principles_and_Patterns.pdf)。把原则用到编辑器注册表、存储边界和调用者契约，是本章的合成案例。
> - **行为子类型：前后置条件与不变量**（“子类型不能改变调用者依赖的行为”）：Barbara H. Liskov, Jeannette M. Wing, “A Behavioral Notion of Subtyping,” *ACM TOPLAS* 16(6), 1994, pp. 1811–1841，§5.2：[PDF](https://www.cs.cmu.edu/~wing/publications/LiskovWing94.pdf)。
> - **DRY 是知识的单一权威表示**（“DRY 消除的是重复知识”）：Andy Hunt, Dave Thomas, *The Pragmatic Programmer*, 20th Anniversary Edition, Topic 9 “DRY—The Evils of Duplication”：[节选 PDF](https://media.pragprog.com/titles/tpp20/dry.pdf)。
> - **客户端检查只作即时反馈，服务端仍须权威校验**（“草稿合法与可发布是两道检查”“DRY”）：OWASP *Input Validation Cheat Sheet*，“Client-only checks”：[原文](https://cheatsheetseries.owasp.org/cheatsheets/Input_Validation_Cheat_Sheet.html)。
> - **装饰图可用空 alt**（案例中的产品约定）：W3C WAI, “An alt Decision Tree”：[原文](https://www.w3.org/WAI/tutorials/images/decision-tree/)。
> - **YAGNI 与未使用扩展点的当下成本**（“什么时候引入扩展点”）：Martin Fowler, “Yagni”：[原文](https://martinfowler.com/bliki/Yagni.html)。
## 50. 工厂、策略、观察者和单例各解决什么协作问题，何时多余？

本章回答：页面编辑器里的四种常见模式（工厂、策略、观察者、单例）各解决哪个对象协作问题，什么时候它们只是多出来的间接层。读者已经有[上一章](#49.%20%E6%80%8E%E6%A0%B7%E5%88%A4%E6%96%AD%E4%B8%80%E4%B8%AA%E6%8A%BD%E8%B1%A1%E5%80%BC%E4%B8%8D%E5%80%BC%E5%BE%97%E5%BC%95%E5%85%A5%EF%BC%9F)的判断顺序：先看变化会传播到哪里，再决定抽象。模式是这些判断的常见落点，本章把它们放回同一次编辑里检查。

**案例。** 页面编辑器从已发布的 r16 开始继续编辑，`section-1` 下有 `button-1` 和 `heading-1`。编辑者插入一张图片 `image-1`，依次经过创建节点、草稿检查、提交修订、通知视图。这里的提交指文档所有者在编辑器里接受一次改动。成功后画布与检查器要读到同一份 r17，访客仍读已发布的 r16。

### 模式给协作起名，不替系统决定所有权

**design pattern (设计模式)** 给反复出现的对象协作方式起了名字。GoF（Gamma、Helm、Johnson、Vlissides 四位作者）的《设计模式》介绍每个模式时，都写明适用情境、参与者、结果和取舍，并恰好用一个文档编辑器作贯穿案例。模式不是可以机械套用的类图。

模式也不替系统回答所有权问题：谁拥有文档，哪些规则只在发布时检查，订阅何时结束。这些仍要由设计决定。判断是否需要某个模式，先看哪种变化在反复出现。如果一次普通函数调用或一个稳定的分支已经让修改范围很清楚，再加对象、注册步骤和清理责任，只会让读代码的人多跳几次。

工厂代码可以单独运行。要看图片通过检查后怎样通知两个视图，把后面的草稿策略和折叠的提交示例按顺序放在一起运行。

### 工厂：多个入口共享同一套创建规则

工具栏、粘贴和快捷键都能创建节点。如果每个入口各自填默认属性、各自分配 ID，节点形状会逐渐不一致。**factory (工厂)** 把这些创建规则集中到一处，最初通常只是一个函数：

~~~javascript
const defaults = new Map([
  ['heading', { text: '', level: 2 }],
  ['button', { label: '按钮' }],
  ['image', { src: '', alt: '' }],
]);

function nextId(type, existingIds) {
  let serial = 1;
  while (existingIds.has(`${type}-${serial}`)) serial += 1;
  return `${type}-${serial}`;
}

function createNode(type, existingIds, overrides = {}) {
  const initialProps = defaults.get(type);
  if (!initialProps) throw new RangeError(`unknown component type: ${type}`);
  return { id: nextId(type, existingIds), type, props: { ...initialProps, ...overrides }, children: [] };
}

const existingIds = new Set(['section-1', 'button-1', 'heading-1']);
console.log(JSON.stringify(createNode('image', existingIds, { src: '/media/diagram.png' })));
// {"id":"image-1","type":"image","props":{"src":"/media/diagram.png","alt":""},"children":[]}
console.log(createNode('heading', existingIds).id); // heading-2
createNode('constructor', existingIds);              // 抛出 RangeError
~~~

几处值得注意：

- **空 `alt` 只是编辑期默认值。** “发布时 alt 非空”属于发布门禁，不应塞进节点创建。
- **用 `Map` 登记类型。** `Map` 只认显式登记的键；普通对象会顺着原型链把 `constructor` 这类名字当成已有属性。
- **ID 的范围是单个文档、单个写入者。** `nextId` 跳过文档里已有的 ID，所以新标题得到 `heading-2`。下次创建要以当前已经提交的文档为准。多窗口协作或并发写入可以由服务端分配 ID，或使用 UUID。
- **什么时候多余。** 如果整个页面只有一处创建这种固定对象，直接写对象字面量更清楚。

这个函数也不是 GoF 的 **Factory Method (工厂方法)** 或 **Abstract Factory (抽象工厂)**：前者让子类决定实例化哪个类，后者创建一族相关对象。本例没有这两类变化需求。

### 策略：同一契约下可互换的校验算法

工厂填好了默认字段，调用者仍可能传来类型错误的属性。把各类节点的检查写在一个长分支里，每次扩展都要改同一个函数。**strategy (策略)** 让所有者按类型找到检查函数，并始终用同一个契约读取结果。下面把[上一章注册表](#%E5%8F%98%E5%8C%96%E7%82%B9%E5%8F%8D%E5%A4%8D%E5%87%BA%E7%8E%B0%E6%97%B6%EF%BC%8C%E7%94%A8%E6%B3%A8%E5%86%8C%E8%A1%A8%E6%94%B6%E6%8B%A2%E5%88%86%E6%94%AF)中的 `validateDraft` 单独拿出来，检查和工厂输出相同的 `image-1`。空列表表示节点通过了这一步检查，列出的错误则交回发起者。

~~~javascript
const draftValidators = new Map([
  ['heading', node =>
    typeof node.props.text === 'string' &&
    Number.isInteger(node.props.level) && node.props.level >= 1 && node.props.level <= 6
      ? [] : ['标题需要字符串文本和 1–6 级层级']],
  ['image', node =>
    typeof node.props.src === 'string' && typeof node.props.alt === 'string'
      ? [] : ['图片需要字符串 src 和 alt']],
]);

function validateDraftNode(node) {
  const validate = draftValidators.get(node.type);
  return validate ? validate(node) : [`未知组件类型：${node.type}`];
}

const image = { id: 'image-1', type: 'image', props: { src: '/media/diagram.png', alt: '' }, children: [] };
console.log(validateDraftNode(image));                                   // []
console.log(validateDraftNode({ ...image, props: { src: image.props.src } })); // ['图片需要字符串 src 和 alt']
console.log(validateDraftNode({ ...image, type: 'video' }));             // ['未知组件类型：video']
~~~

`alt` 为空字符串的图片通过草稿检查；缺少 `alt` 字段的节点不通过。策略的职责边界很窄：

- 它只校验已解析节点的类型特有字段。来自服务器或文件的数据，要先经过通用的结构解析。
- 它不负责授权，也不检查发布规则。“编辑时合法”和“可以发布”由不同流程负责。

如果类型和规则数量少且稳定，`switch` 更直接；只有变化确实分散到多处时，策略注册才值得额外维护。

### 状态所有者先提交，观察者再通知

只有一个视图要刷新时，提交完成后直接调用它就够了。画布和检查器都要看到 r17，若每个提交入口都写一遍两条刷新调用，新增一个视图又要改所有入口。让所有者只在提交后发一次通知，再由订阅列表决定更新谁。视图因此要负责订阅和退订，文档仍只有一个写入者。

- **状态所有者**持有当前文档，是唯一能提交修订的模块。它自己调用策略，不相信调用者传来的错误列表。有错误就拒绝，修订保持 r16，不通知任何视图；没有错误才创建 r17、冻结、提交。
- **通知器**只持有订阅列表，不持有文档。提交完成后，所有者把已提交的 r17 交给它，由它分发给每个订阅者。

**observer (观察者)** 管的是提交之后的分发。下图读的是草稿校验结果的两条去路。缺少 `alt` 字段就在 r16 停下。字段存在但值为空时可以提交 r17，两个视图接到同一份只读修订。

![插入图片先经工厂和草稿策略；校验通过才提交 r17，失败时修订仍为 r16 且不通知视图](../../engineering-foundations/practice/resources/design-patterns-in-practice-node-insertion.svg)

> [!example]- 状态所有者与通知器的可运行实现
> 接着运行草稿策略那段。这段代码用数组保留两个已有叶节点和新图片，省去分组与保存流程，以便只观察提交和通知。完整的树结构与草稿存储见[页面编辑器的数据模型](#51.%20%E9%A1%B5%E9%9D%A2%E7%BC%96%E8%BE%91%E5%99%A8%E6%80%8E%E6%A0%B7%E5%BB%BA%E6%A8%A1%E6%96%87%E6%A1%A3%E3%80%81%E7%BC%96%E8%BE%91%E4%BC%9A%E8%AF%9D%E5%92%8C%E5%8F%91%E5%B8%83%E5%BF%AB%E7%85%A7%EF%BC%9F)。
>
> ~~~javascript
> class DocumentNotifier {
>   #listeners = new Set();
>
>   subscribe(listener) {
>     this.#listeners.add(listener);
>     return () => this.#listeners.delete(listener);
>   }
>
>   notify(document) {
>     for (const listener of [...this.#listeners]) listener(document); // 先复制，再遍历
>   }
> }
>
> function freezeDocument(document) {
>   return Object.freeze({
>     ...document,
>     nodes: Object.freeze(document.nodes.map(node => Object.freeze({
>       ...node,
>       props: Object.freeze({ ...node.props }),
>       children: Object.freeze([...node.children]),
>     }))),
>   });
> }
>
> class DocumentOwner {
>   #current;
>   #notifying = false;
>   #notifier = new DocumentNotifier();
>
>   constructor(document) { this.#current = freezeDocument(document); }
>   get current() { return this.#current; }
>   subscribe(listener) { return this.#notifier.subscribe(listener); }
>
>   insert(node) {
>     if (this.#notifying) return { ok: false, errors: ['通知期间不能同步提交'] };
>     const errors = validateDraftNode(node);            // 所有者自己调用策略
>     if (errors.length) return { ok: false, errors, revision: this.#current.revision };
>
>     this.#current = freezeDocument({
>       ...this.#current,
>       revision: this.#current.revision + 1,
>       nodes: [...this.#current.nodes, node],
>     });                                                // 先提交
>     this.#notifying = true;
>     try {
>       this.#notifier.notify(this.#current);            // 再通知
>     } finally {
>       this.#notifying = false;
>     }
>     return { ok: true, revision: this.#current.revision };
>   }
> }
>
> const owner = new DocumentOwner({
>   revision: 16,
>   nodes: [
>     { id: 'button-1', type: 'button', props: { label: '报名' }, children: [] },
>     { id: 'heading-1', type: 'heading', props: { text: '欢迎', level: 1 }, children: [] },
>   ],
> });
> const received = [];
> const stopCanvas = owner.subscribe(doc => received.push(`canvas r${doc.revision}`));
> const stopInspector = owner.subscribe(doc => received.push(`inspector r${doc.revision}`));
>
> console.log(owner.insert({ ...image, props: { src: image.props.src } }));
> // { ok: false, errors: ['图片需要字符串 src 和 alt'], revision: 16 }，received 仍为空
> console.log(owner.insert(image), received.join(', '));
> // { ok: true, revision: 17 } canvas r17, inspector r17
> stopCanvas();     // 视图卸载时取消订阅
> stopInspector();
> ~~~

### 通知期间会发生什么：快照、重入、异常与退订

通知 r17 时，先回调画布，再回调检查器。如果画布在自己的回调里修改订阅、继续编辑或抛错，检查器还能看到同一份 r17 吗？图先画出正常的分发和退订路径，下面逐条检查这些中断会怎样影响结果。

![通知器把同一个不可变的 r17 送给画布和检查器；视图挂载时注册，卸载时调用取消函数](../../engineering-foundations/practice/resources/design-patterns-in-practice-observer-lifecycle.svg)

**1. 遍历前复制接收者列表。** JavaScript 的 `Set` 迭代是“实时”的：遍历中删除一个尚未访问的成员，它会被跳过；遍历中新加入的成员，本轮也会被访问。`notify()` 先复制一份 `[...this.#listeners]` 再遍历，本轮的接收者集合就固定了：本轮中有人退订，对方仍会收到本轮通知；新订阅者从下一轮开始接收。`Set` 实时迭代的细节和事件总线里的实例，见[同步事件总线在分发途中增删监听器会怎样？](../../frontend/javascript/event-bus-and-observer-patterns.md)。

**2. 文档内容靠不可变更新保护。** 复制列表只固定了接收者，不保护文档。每次提交都复制并冻结文档、节点、属性和子节点数组，画布和检查器只能读。`Object.freeze` 是浅冻结：示例的属性值只有字符串和数字，所以冻结到 `props` 为止；属性里若有嵌套对象，要逐层冻结或采用其他不可变约定。

**3. 通知期间拒绝同步重入提交。** 下图假设允许同步重入，画布只在收到 r17 时再提交一次。检查器每次都按收到的修订刷新，因此会先显示 r18，再退回 r17。

~~~mermaid
---
config:
  theme: neutral
  sequence:
    width: 112
    actorMargin: 55
    actorFontSize: 16
    messageFontSize: 16
    noteFontSize: 16
    mirrorActors: false
---
sequenceDiagram
    accTitle: 放开同步重入时的修订倒退
    accDescr: 外层通知给画布发 r17 后暂停。画布请求嵌套提交 r18，检查器先收到 r18。内层返回后，原来的通知继续，把 r17 发给检查器。
    participant O as 文档所有者
    participant C as 画布
    participant I as 检查器
    Note over O: 已提交 r17
    O->>C: 通知 r17
    C->>O: r17 的回调内同步提交
    Note over O: 已提交 r18<br/>r17 的分发等待回调返回
    O->>C: 内层通知 r18
    O->>I: 内层通知 r18
    O-->>C: 内层提交返回
    C-->>O: r17 的画布回调返回
    O->>I: 外层继续通知 r17
    Note over I: 显示从 r18 退回 r17
~~~

示例用 `#notifying` 拒绝这类同步提交，并在 `finally` 里恢复接收命令。

**4. 监听器抛错会中断本轮。** 如果画布抛错，调用者收到异常，检查器尚未收到通知，此时 `owner.current` 已经是 r17。调用者需要辨认故障出在提交之后的通知阶段，重试时才能避免再插一次。若要求视图彼此不受影响，可以逐个捕获监听器异常，并约定怎样报告或重试。

**退订随视图生命周期结束。** `subscribe()` 返回取消函数，视图卸载时调用它。忘记退订的视图会继续收到通知，并让通知器一直引用它。

### 观察者、发布订阅、回调还是 EventTarget？

“有多个接收者”不等于需要全局事件总线。几种机制的差别在于谁知道谁：

| 机制 | 发送方知道什么 | 适合 | 代价 |
| --- | --- | --- | --- |
| 普通回调 | 唯一的接收函数 | 父子组件之间只有一个接收者 | 接收者多了就要自己管理列表 |
| 观察者 | 自己的订阅列表 | 画布和检查器天然属于这份文档，直接订阅文档通知器 | 订阅清理、只读约定和错误传播要明确 |
| publish-subscribe (发布订阅) | 只知道主题，由中介路由 | 多个互不相识的插件监听 `document:saved` | 主题字符串和跨模块调用让消息来源更难追踪 |
| `EventTarget` | 浏览器内置的监听列表 | DOM 节点和需要捕获、冒泡、取消语义的场景 | 带着事件传播的额外语义 |

发布订阅的中介可以持有 `Map<topic, Set<listener>>`，订阅者用返回的取消函数从同一主题的集合里移除自己。`EventTarget` 让对象直接管理自己的监听器，可看作内置的观察者式 API；页面级事件分发见[一次点击怎样传播到处理器？](../../frontend/browser/dom-events.md)。

### 单例：先说清“唯一”指什么范围

工厂和策略都依赖一份“组件类型 → 默认值或校验函数”的注册表。如果要求所有面板用同一份注册表，先要说清“同一份”的范围。**singleton (单例)** 把“只有一个实例”和“全局访问点”绑在一起，但它不能自动保证浏览器多个标签页、worker、多个进程或被重复打包的模块副本共享同一个对象。

多数编辑器只需要在组合入口创建一个 `EditorRuntime`，再把注册表显式传给画布、检查器和命令处理器。这样在一个应用内确实共享同一实例，测试也能各自创建独立的运行时。全局单例则有几个问题：

- 依赖被隐藏，读代码时看不出谁用了它。
- 一个页面上的两个编辑器实例，或不同测试之间，会相互污染。
- JavaScript 模块级变量只在该模块实例内共享，不保证不同模块副本共用。
- 类的构造器若仍公开，`getInstance()` 也挡不住调用方 `new` 出额外的对象。

只有全局访问点本身能解决一个明确问题时，才值得承担这种耦合。

### 用设计原则复核这些模式

插入 `image-1` 时，工厂交出带默认值的节点，草稿策略交出检查结果，所有者交出 r17，通知器把它分发给两个视图。接下来，编辑者可以保存 r17，但要补齐 `alt` 才能把新内容公开。

模式不会自动带来开闭原则。新增一种节点类型时，开发者可能仍要改类型定义、渲染器和发布规则；只有新变化能在局部扩展、而调用契约保持稳定时，修改范围才真正缩小。上层流程依赖“提交后通知”的契约、通知器实现这个契约，是依赖倒置的一种接法。

本章产出的是一条已确认的协作链：创建 → 草稿检查 → 提交 → 通知。所有者提交的修订怎样组织成文档树、撤销怎样与修订号共存、r17 为什么进不了公开页面，见[页面编辑器怎样建模文档、编辑会话和发布快照？](#51.%20%E9%A1%B5%E9%9D%A2%E7%BC%96%E8%BE%91%E5%99%A8%E6%80%8E%E6%A0%B7%E5%BB%BA%E6%A8%A1%E6%96%87%E6%A1%A3%E3%80%81%E7%BC%96%E8%BE%91%E4%BC%9A%E8%AF%9D%E5%92%8C%E5%8F%91%E5%B8%83%E5%BF%AB%E7%85%A7%EF%BC%9F)。

> [!info]- 来源
> - **模式的适用情境、结果与取舍，以文档编辑器为贯穿案例**（“模式给协作起名”）：Gamma, Helm, Johnson, Vlissides, *Design Patterns: Elements of Reusable Object-Oriented Software*, Addison-Wesley, 1994：[出版页](https://www.oreilly.com/library/view/design-patterns-elements/0201633612/)。
> - **`Set` 的删除、迭代入口与实时迭代行为**（“通知期间会发生什么”第 1 条）：ECMAScript 2026, Keyed Collections, §§24.2.4.4、24.2.4.17–18、24.2.6.1：[规范](https://tc39.es/ecma262/2026/multipage/keyed-collections.html#sec-set-iterator-objects)，2026-11-12 核对。
> - **`EventTarget` 的监听列表、注册、移除与事件分发**（“观察者、发布订阅、回调还是 EventTarget”）：WHATWG DOM Standard, §§2.7、2.9：[规范](https://dom.spec.whatwg.org/#interface-eventtarget)，2026-11-12 核对。
> - **设计原则与模式的关系**（“用设计原则复核这些模式”）：Robert C. Martin, “Design Principles and Design Patterns,” 2000, p. 4：[PDF](https://objectmentor.com/resources/articles/Principles_and_Patterns.pdf)。
## 51. 页面编辑器怎样建模文档、编辑会话和发布快照？

本章回答：页面编辑器里哪些数据进入可保存的文档，哪些只属于这次编辑会话，一个已保存的修订又怎样成为访客看到的公开页面。读者已经有设计章的结论：文档所有者是唯一能产生修订的模块，草稿检查与发布门禁分开。本章给出它们背后的数据模型，并说明 r17 为什么进不了公开页面。

**案例。** 前两篇从公开版 r16 开始。本篇回到 r12，看它怎样编辑成 r16，再接上插入图片的 r17 和 r18。此时，`page-home` 的编辑文档和公开版都来自 r12，分组 `section-1` 下先是标题 `heading-1`（“首页”），再是报名按钮 `button-1`。改标题和确认重排要进入文档历史，选中节点和拖动预览只影响当前编辑器。访客只看到发布服务选中的快照。

### 三种数据，三种生命周期

先问三件事。编辑器关掉后要留下什么？当前操作中随时可以丢弃什么？访客现在读什么？点击标题只是改变选择，如果把选择直接写进文档，撤销一次改字之前可能得先撤销好几次点击。

| 数据 | 记录什么 | 案例初值 | 生命周期 | 所有者 |
| --- | --- | --- | --- | --- |
| 页面文档 | 稳定 ID、类型、属性、子节点及其顺序 | r12，`section-1.children = ['heading-1','button-1']` | 编辑器提交修订并维护撤销历史，保存时把指定修订写入草稿存储 | 文档所有者与草稿存储 |
| 编辑会话 | 当前选择、打开的面板、拖动中的候选位置 | `selectedId=null`、`openPanel='inspector'`、`dragPreview=null` | 当前编辑器打开期间 | 会话控制器 |
| 公开快照 | 某个修订加上固定的渲染依赖 | 活动指针指向 r12 的快照 | 新草稿不断产生时保持不变，直到下一次发布成功 | 发布服务与快照存储 |

焦点、光标和未确认的输入还可以由输入组件自己持有，确认输入时才发出文档命令。`style` 归谁则取决于用途。用户要保存的布局写进文档，拖动中的临时样式随 `dragPreview` 留在会话里。其他前端状态的所有权见[一份界面状态该由谁持有？](../../frontend/ui-state/state-ownership-and-composition.md)。

### 用扁平 ID 表表示一片森林

嵌套对象直接对应页面树，遍历和渲染都直观。若检查器只拿到 `heading-1` 的 ID，未另建索引时就要沿树查找；节点移到别的分组后，旧路径也失效。这里保留树的父子与顺序关系，把节点本身按 ID 单独存放。

文档用 `rootIds` 记录顶层节点及其顺序，用按 ID 索引的 `nodes` 保存节点；`children` 只存子节点的 ID：

~~~javascript
const documentState = {
  schemaVersion: 1,
  revision: 12,
  rootIds: ['section-1'],
  nodes: {
    'section-1': { id: 'section-1', type: 'section', props: { label: '首页内容' },
                   children: ['heading-1', 'button-1'] },
    'heading-1': { id: 'heading-1', type: 'heading', props: { text: '首页', level: 1 }, children: [],
                   style: { position: 'absolute', top: 100, left: 200 } },
    'button-1':  { id: 'button-1', type: 'button',
                   props: { label: '报名', action: { kind: 'navigate', pageId: 'form' } }, children: [] },
  },
};

const editorSession = { selectedId: null, openPanel: 'inspector', dragPreview: null };
~~~

按 ID 索引让检查器能直接定位 `heading-1` 并局部更新；重排兄弟节点只改 `section-1.children`，不必挪动节点对象。

代价是结构约束不再由嵌套自动保证。已提交的文档必须是一片合法的 forest (森林)，即若干棵互不相交的树：

- 根和子节点的 ID 都要能在 `nodes` 中找到。根 ID 不重复，根节点不能同时是别人的子节点。
- 每条父子边只出现一次，每个非根节点恰好有一个父节点。
- 所有节点都能从某个根到达，且没有环。

只检查“ID 唯一、引用存在、无环”还不够：两个分组可能同时引用同一个子节点，文档里也可能留下无法从根到达的孤儿节点。这些条件可以用一次父节点计数加一次从根出发的遍历检查，算法和错误定位见[怎样遍历一棵树，又怎样把扁平记录安全地还原成树？](#3.%20%E6%80%8E%E6%A0%B7%E9%81%8D%E5%8E%86%E4%B8%80%E6%A3%B5%E6%A0%91%EF%BC%8C%E5%8F%88%E6%80%8E%E6%A0%B7%E6%8A%8A%E6%89%81%E5%B9%B3%E8%AE%B0%E5%BD%95%E5%AE%89%E5%85%A8%E5%9C%B0%E8%BF%98%E5%8E%9F%E6%88%90%E6%A0%91%EF%BC%9F)。产品若允许尚未挂进树的新节点草稿，可以先暂存在会话里，提交时再要求整棵树满足约束。

较小的编辑器也可以直接用嵌套对象表示树，不必过早拆成扁平表；但“每个节点只有一个父节点、都属于某个根”的规则不变。

### 视图只发命令，文档所有者产生修订

单块界面可以在点击处理器里直接更新本地状态。画布和检查器若各持一份可写文档，检查器改完标题，画布还可能显示旧值。如果各自直接写，也容易漏记撤销。两个视图共用一个提交入口，由它统一校验并记录历史，代价是要定义编辑命令。

数组下标会随插入和排序变化，不能作节点的长期身份；稳定 ID 让检查器、历史记录和协作消息都能指向同一个节点。在此之上，编辑遵循 unidirectional data flow (单向数据流)：所有者把当前文档交给视图，视图只能用 **command (命令)** 请求变化，例如“把 `heading-1` 的 `text` 改成‘欢迎’”或“把 `heading-1` 移到 `button-1` 之后”。命令是可校验的意图，调用方不能直接改所有者持有的对象。

所有者在副本上应用命令，先算出候选修订号，再检查节点关系和各类型的草稿规则。当前修订号只在候选通过并提交后推进。

~~~javascript
function commit(candidate, { recordHistory = true } = {}) {
  const next = structuredClone(candidate);
  next.revision = current.revision + 1;                 // 修订号只增不减
  const errors = validateDocument(next);                 // 森林约束 + 各类型的草稿检查
  if (errors.length) return { ok: false, errors, revision: current.revision };

  if (recordHistory) { past.push(current); future.length = 0; }
  current = deepFreeze(next);
  return { ok: true, revision: current.revision };
}
~~~

命令被拒绝时，错误返回给发起方，文档和撤销栈都不变。React 文档里“把需要协调的状态提升到最近的共同父组件”是同一种所有权思路，但这不意味着所有状态都要搬进一个全局对象，只要选中项、输入草稿和已提交文档各自由谁持有是清楚的。

如果浏览器端只是草稿缓存，服务端保存时还要检查客户端基于哪个版本，防止较旧的客户端覆盖较新的提交。HTTP 层用 ETag 与 `If-Match` 做这件事，见[两个客户端同时修改同一资源时，API 怎样防止互相覆盖？](#38.%20%E4%B8%A4%E4%B8%AA%E5%AE%A2%E6%88%B7%E7%AB%AF%E5%90%8C%E6%97%B6%E4%BF%AE%E6%94%B9%E5%90%8C%E4%B8%80%E8%B5%84%E6%BA%90%E6%97%B6%EF%BC%8CAPI%20%E6%80%8E%E6%A0%B7%E9%98%B2%E6%AD%A2%E4%BA%92%E7%9B%B8%E8%A6%86%E7%9B%96%EF%BC%9F)；表单怎样处理这类冲突见[编辑表单怎样在别人同时修改时安全保存？](../../frontend/ui-state/editing-sessions-and-conditional-writes.md)。

### 拖动只改临时投影

拖动过程中，鼠标每移动一次，候选顺序就变一次。如果每次都提交命令，撤销历史和保存任务会记下几十个无意义的中间状态。所以拖动只改会话：

- 拖动开始时，会话的 `dragPreview` 记录父节点和候选顺序，例如 `{ parentId: 'section-1', children: ['button-1', 'heading-1'] }`。
- 画布显示的是**临时投影**：已提交文档加上 `dragPreview` 合成的结果，不写回文档。不读会话的普通预览（例如预览页）仍只按文档顺序显示。
- 取消拖动就清空候选，画布回到文档顺序，修订和撤销栈都不变。
- 松手确认后才发出移动命令，由所有者生成新修订；成功后清空候选。命令被拒绝时，候选留在会话里，由界面决定提示或清除。

### 撤销与重做也产生新修订

只在本地预览、没有外部引用时，可以把历史指针直接退到旧快照。若服务端用修订号判断操作顺序，恢复旧内容却把当前号改回 r13，其他读者可能以为刚收到的是一份迟到的旧数据。这里取旧内容，再给这次操作分配新的修订号。同样的文档内容因此可能有多个修订号。

标题从“首页”改为“欢迎”后是 r13。确认把标题移到按钮后面，得到 r14，此时 `past` 栈顶是 r13。撤销时把 r14 放进 `future`，取 r13 的内容提交为 r15。重做时从 `future` 取回 r14 的内容，把当前的 r15 放进 `past`，提交为 r16。撤销和重做用 `recordHistory: false` 跳过普通命令的历史处理，目标内容通过检查后才转移栈顶记录。

历史怎样存是一个取舍：

- **整份快照。** `past` 和 `future` 各存完整文档，实现直观，但占用随历史长度和文档大小增长。
- **逆命令或操作日志。** 只存改动，省空间；但必须为移动、删除以及之后发生的变更正确定义反向操作。协作写入时，还要说明每个操作基于哪个版本。

撤销历史只存在于当前编辑会话里，保存的草稿和公开快照各有独立的生命周期。要在应用重启后仍能撤销，需要另外持久化历史或命令日志。

### 从 r12 到 r18：每一步改了哪份状态

沿图从上往下看同一份页面内容何时到达访客。图把文档拆成两列，左边是编辑器已提交、可以撤销的修订，右边是明确保存到草稿存储的修订。另外两列是会话和访客使用的公开指针。追一行就能看见一次操作写了哪一列。跨越多行的块或竖条表示这段期间继续沿用同一状态。

![四条泳道随用户动作推进：选中后 selectedId 一直是 heading-1，拖动候选只在会话里出现并在取消后清空；文档从 r12 依次到 r18，选择、拖动和取消期间仍是 r13；草稿存储依次保存 r16、r17、r18；公开指针在 r16 校验通过前一直是 r12，发布 r17 因 alt 为空被拒仍停在 r16，r18 通过后切到 r18。](../../engineering-foundations/practice/resources/page-editor-r12-to-r18.svg)

图里的发布每次都由发布服务重新校验那个已保存的确切修订，r17 能通过草稿检查却过不了发布门禁；两类规则的分工见下文“schema 管形状”与“发布”两节。

### 所有者交出的是不可变副本

视图拿到的文档不能被它改写，否则一次误改就会绕过命令和校验。示例用 `structuredClone` 复制、`deepFreeze` 逐层冻结来表达这条边界：所有者从不把可变的内部对象直接交给视图。

~~~javascript
function deepFreeze(value) {
  if (value && typeof value === 'object' && !Object.isFrozen(value)) {
    for (const child of Object.values(value)) deepFreeze(child);
    Object.freeze(value);
  }
  return value;
}
~~~

示例的值都限于 JSON 能表示的形状。实际框架可以用不可变数据结构、序列化边界或受控更新实现同样的隔离。还要注意示例能证明什么：它只模拟单个编辑会话，不能据此推断并发保存是安全的；下文发布代码里对活动指针的一次同步赋值，只是标出切换的边界。

### schema 管形状，业务规则管含义

载入或提交草稿时，先检查单个节点，再看整份文档。JSON Schema 2020-12 的 `type`、`required` 和数值约束能限定 `alt` 是字符串、标题层级是 1 到 6 的整数。节点能否从根到达、是否只有一个父节点，则要由应用结合多条 ID 引用检查。错误应能定位到有问题的节点。

发布时，服务端对指定修订重做草稿检查，再确认当前用户的权限、外部资源能否使用，以及本例规定的图片 `alt` 非空。同一个空字符串于是有两个能复现的结果：保存时通过字段类型检查，发布时因为内容未完成而被拒绝。

浏览器里的即时校验能更早提示，但不能替代可信边界上的校验。渲染器也不应把无效节点静默渲染成空白，否则读者分不清“内容本来为空”和“数据已损坏”。

### 发布：绑定确切修订，固定渲染依赖，原子切换指针

若每次合格的保存都应该立即公开，可以在保存时一并发布。这里 r17 能存为草稿，但空 `alt` 还达不到公开要求。如果访客总读最新草稿，r17 就会替换已发布的 r16。服务端因此把草稿和通过检查的公开快照分开，用活动指针记录访客读哪一版。这样要维护两份状态及各自的保留期。只有编辑者明确请求发布，才执行下面的流程。

1. **锁定一个确切的已保存修订**，而不是“当前最新”。否则校验期间又有新编辑提交，公开出去的可能是一份没校验过的内容。
2. **重新校验**这个修订的结构、组件属性、引用目标、当前用户权限和外部资源。
3. **生成不可变快照**，记录 `documentId`、`revision`、`schemaVersion`、组件注册表版本和渲染器版本。
4. **原子切换活动指针**，访客从此读新快照。

下面聚焦如何读取指定草稿及切换活动快照。示例以权限已核对、使用固定的渲染依赖为前提。

~~~javascript
function publishRevision(revision) {
  const document = savedDrafts.get(revision);           // 只接受已保存的确切修订
  if (!document) return { ok: false, error: 'publish requires a saved revision' };

  const draftErrors = validateDocument(document);
  const errors = draftErrors.length ? draftErrors : publishRuleErrors(document);
  if (errors.length) return { ok: false, errors, activeRevision: activeSnapshot.revision };

  activeSnapshot = deepFreeze({                          // 多进程服务里是一次原子的指针更新
    documentId: 'page-home',
    revision,
    schemaVersion: document.schemaVersion,
    componentRegistryVersion: 'components-v1',
    rendererVersion: 'renderer-v1',
    document: structuredClone(document),
  });
  return { ok: true, activeRevision: revision };
}
~~~

在案例里，`publishRevision(17)` 因“`image-1` 的 alt 为空”返回错误，活动指针仍是 r16；`publishRevision(18)` 通过，指针切到 r18。示例中的同步赋值只标出切换点；多进程服务需要用数据库事务或等效的原子更新来切换持久化的指针。

**为什么要固定渲染依赖。** 只固定文档修订不足以复现画面。组件渲染代码更新后，旧修订可能渲染出不同的结果；`image-1` 引用的 `/media/diagram.png` 若被原地替换，旧快照显示的图片也会跟着变。系统可以固定这些依赖的版本，也可以保存确切的构建产物并固定外部资源引用。

**草稿与公开版并存。** r17 被拒期间，编辑者可以继续编辑，访客仍读 r16。失败的发布不删除草稿，也不改写当前页面。

**回滚不是撤销。** 回滚是把活动指针重新指向一个仍然可用的既有快照，作用在公开版；撤销作用在编辑历史，产生新的草稿修订。二者解决不同问题。

产品也可以设计“保存即发布”，但要说清哪些校验在编辑期、保存期和发布期执行，不能让同一条规则在一个入口允许、在另一个入口意外阻断。

### 文档顺序不等于绘制顺序

`section-1.children` 的顺序决定组件在图层面板里的逻辑顺序，但浏览器的绘制顺序还受 CSS 定位、`z-index` 和 **stacking context (层叠上下文)** 影响。重排两个兄弟节点只改变树顺序；如果某个组件创建了独立的层叠上下文，把它在数组里移到另一个节点后面，不保证它在视觉上盖住另一个上下文里的元素。

所以编辑器若提供“置顶”或“置底”，要说明它改的是树的兄弟顺序、同一层叠上下文内的层级，还是另一个独立的渲染模型。层叠上下文怎样形成见[定位元素参照谁，为什么大 z-index 还会被盖住？](../../frontend/html-css/positioning-and-stacking.md)。

### 多人协作：传输、排序和冲突解决分开设计

设两个人都从 r13 开始移动 `heading-1`。把命令送到服务器只解决了传输。服务端还要决定两个命令谁先执行，接着才能决定后一条是否仍有意义。

- **怎样传输。** WebSocket 这类通道只把编辑事件送到对方，不决定两人同时移动 `heading-1` 时以谁为准。推送通道的选型与断线续读见[服务端要持续推送更新时，怎样选通道，断线后又怎样接上？](#39.%20%E6%9C%8D%E5%8A%A1%E7%AB%AF%E8%A6%81%E6%8C%81%E7%BB%AD%E6%8E%A8%E9%80%81%E6%9B%B4%E6%96%B0%E6%97%B6%EF%BC%8C%E6%80%8E%E6%A0%B7%E9%80%89%E9%80%9A%E9%81%93%EF%BC%8C%E6%96%AD%E7%BA%BF%E5%90%8E%E5%8F%88%E6%80%8E%E6%A0%B7%E6%8E%A5%E4%B8%8A%EF%BC%9F)。
- **怎样排序。** 单写者模型由服务端按顺序处理命令；版本条件或锁可以拒绝并发写入，代价是更多冲突提示或等待。
- **怎样解决冲突。** 若两个人离线时从同一修订编辑不同的节点，单靠版本条件也只能拒绝后到的一份整文档保存，让编辑者手工合并。需要并行编辑并自动合并时，operational transformation (操作转换，OT) 按已发生的并发操作改写后到操作。conflict-free replicated data type (无冲突复制数据类型，CRDT) 为特定数据定义可收敛的状态合并或操作，前提仍包括所用算法的交付条件。两者都要付出操作建模和兼容维护的成本。自动收敛也要检查移动后是否仍是一片合法的森林。编辑冲突少、人工合并能接受时，版本条件更直接。

按离线需求、实时合并要求、服务端排序能力和审计要求选择机制。即使采用 OT 或 CRDT，节点类型校验、树的父子约束和发布规则仍然要执行。

### 本章产出

编辑命令产生了可保存的 r17，发布服务读取这一修订并发现 `alt` 为空，所以访客继续读 r16。保存的 r18 通过检查，活动指针才切向它的快照。

发布时先固定输入、验证，再切换指针，这个思路还会用在[按摘要晋级镜像](#57.%20%E5%B7%B2%E9%AA%8C%E8%AF%81%E7%9A%84%E4%BA%A7%E7%89%A9%E6%80%8E%E6%A0%B7%E5%8E%9F%E6%A0%B7%E6%99%8B%E7%BA%A7%E5%88%B0%E7%94%9F%E4%BA%A7%EF%BC%9F)。接下来回到主线的报表服务。页面例子用 r17 的空 `alt` 检验草稿与发布的边界，[下一章](#52.%20%E6%80%8E%E6%A0%B7%E6%8A%8A%E4%B8%80%E4%BB%BD%E7%BC%BA%E9%99%B7%E6%8A%A5%E5%91%8A%E5%8F%98%E6%88%90%E5%8F%AF%E8%AF%81%E4%BC%AA%E7%9A%84%E5%8F%8D%E4%BE%8B%EF%BC%8C%E5%B9%B6%E7%94%A8%E8%AF%81%E6%8D%AE%E5%AE%A1%E6%9F%A5%E4%BF%AE%E5%A4%8D%EF%BC%9F)会用一次跨账户读取检验报表取数的边界。

> [!info]- 来源
> - **JSON Schema 能表达的结构约束**（“schema 管形状，业务规则管含义”）：JSON Schema Draft 2020-12, Validation §6 的 `type`、`required`、数组与数值关键字：[规范](https://json-schema.org/draft/2020-12/json-schema-validation)，2026-11-12 核对。
> - **绘制顺序与层叠上下文**（“文档顺序不等于绘制顺序”）：W3C CSS 2.2, Appendix E “Elaborate description of Stacking Contexts”：[规范](https://www.w3.org/TR/CSS22/zindex.html)，2026-11-12 核对。
> - **共享状态的所有权与状态提升**（“视图只发命令”）：React, “Sharing State Between Components”：[原文](https://react.dev/learn/sharing-state-between-components)，2026-11-12 核对。
> - **客户端校验只作即时反馈，可信边界仍要校验**（“schema 管形状”“发布”）：OWASP *Input Validation Cheat Sheet*, “Common Pitfalls · Client-only checks”：[原文](https://cheatsheetseries.owasp.org/cheatsheets/Input_Validation_Cheat_Sheet.html#common-pitfalls)，2026-11-12 核对。
> - **发布时按请求重新校验权限**（“发布”第 2 步）：OWASP *Authorization Cheat Sheet*, “Validate the Permissions on Every Request”：[原文](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html#validate-the-permissions-on-every-request)，2026-11-12 核对。
> - **CRDT 的收敛条件**（“多人协作”）：Shapiro 等, *Conflict-free Replicated Data Types*, SSS 2011, §§2–3：[论文](https://perso.lip6.fr/Marc.Shapiro/papers/2011/CRDTs_SSS-2011.pdf)。
> - **OT 的一致性性质**（“多人协作”）：Sun 等, *Achieving Convergence, Causality Preservation, and Intention Preservation in Real-Time Cooperative Editing Systems*, 1998：[论文](https://www.cs.cityu.edu.hk/~jia/research/reduce98.pdf)。
## 52. 怎样把一份缺陷报告变成可证伪的反例，并用证据审查修复？

本章回答：收到一份“别的账户能读到我们的报表”的缺陷报告后，怎样把它写成可观察的输入和输出，用一个最小反例去推翻或确认根因假设，沿调用路径找到丢失的条件，并用别人能复核的证据审查修复。读者手上有一份症状描述、出问题的代码和一组仍然全绿的测试。

**案例。** 主线五跟随账户报表服务的一次修复发布，从缺陷一直走到生产。服务里，账户 `acct-17` 的报表 42（标题 `Service health`）只应由该账户成员读取：成员 `user-17` 读到 `200`；另一个账户 `acct-29` 的已认证成员 `user-29` 猜中编号 42 时，应得到与读取不存在的报表 43 完全相同的通用 `404`。一次重构把读取改成了 SQLAlchemy 的 `Session.get(Report, 42)`，之后有人报告 `user-29` 读到了 acct-17 的报表；现有测试只让 `user-17` 读自己的报表，仍然全绿。

这次重构已经随生产稳定版上线。本主线把带缺陷的稳定版镜像记作 `d-old`，修复版记作 `d-new`。确认越权后，线上先[隔离受影响的读取路径](#%E5%B0%B1%E7%BB%AA%E4%B9%8B%E5%90%8E%E3%80%81%E5%BC%80%E6%B5%81%E4%B9%8B%E5%89%8D%EF%BC%9A%E7%94%9F%E4%BA%A7%E5%86%92%E7%83%9F%E6%A3%80%E6%9F%A5)。本章从缺陷定位和审查入手，后续各章把同一份修复从测试送到生产。数据为合成示例，代码按 SQLAlchemy 2.0 核对。

### 先把症状写成可证伪的契约

先把“别的账户能读到报表”改写成可核对的预期。读取经过三道判断：从凭据确认是谁，检查这个人是否属于 URL 里的账户，再查这个账户下有没有指定的报表。前两道通过后还需要第三道，因为 `report_id` 是全局主键。表中只有一行 `(42, acct-17, Service health)`，其中 `acct-17` 是报表记录的归属。

| 主体 | 请求 | 预期结果 |
| --- | --- | --- |
| `user-17`（acct-17 成员） | `GET /v1/accounts/acct-17/reports/42` | `200`，返回 `Service health` |
| `user-29`（acct-29 成员） | `GET /v1/accounts/acct-29/reports/42` | `404`，状态码和正文与请求 `/v1/accounts/acct-29/reports/43` 完全相同 |
| `user-29` | `GET /v1/accounts/acct-17/reports/42` | `404`，同样的通用正文（成员检查已拒绝） |
| 无有效凭据 | `GET /v1/accounts/acct-17/reports/42` | `401`，带 `WWW-Authenticate` 质询 |

隐藏式 `404` 是这个服务的策略：对无权访问的主体，不透露报表是否存在。为什么这样选、它与 `403` 怎样取舍，见[服务怎样逐次确认这个主体能对这份资源做这个动作？](#36.%20%E6%9C%8D%E5%8A%A1%E6%80%8E%E6%A0%B7%E9%80%90%E6%AC%A1%E7%A1%AE%E8%AE%A4%E8%BF%99%E4%B8%AA%E4%B8%BB%E4%BD%93%E8%83%BD%E5%AF%B9%E8%BF%99%E4%BB%BD%E8%B5%84%E6%BA%90%E5%81%9A%E8%BF%99%E4%B8%AA%E5%8A%A8%E4%BD%9C%EF%BC%9F)。

两条 `user-29` 请求排除的是不同错误。经 `acct-17` 的请求在成员检查就会被拒，适合检验路由是否核对成员身份。经自己账户 `acct-29` 读 42 才会到达被改动的取数层，此时路由允许访问的账户是 `acct-29`，表里 42 的归属却是 `acct-17`。这就是检验取数范围所需的最小反例。

要验证“不透露存在性”，还要把这次请求与确实不存在的报表 43 比较：两者的状态码和正文必须完全相同。只看到 `404` 状态码，不能证明正文没有带出 acct-17 的数据。

现有测试为什么没发现问题？它只让 `user-17` 读自己的报表，证明了所有者能读，却从没检验过授权边界。重构前后它都会通过。

### 一次观察能说明什么

重放后，先确认实际响应有没有违反契约，再决定往哪一层追。在本例里观察到的是第一行的 `200`。

| `user-29` 读 `/v1/accounts/acct-29/reports/42` 的结果 | 能说明什么 | 接下来核对什么 |
| --- | --- | --- |
| `200` | 契约被违反，保护条件可能丢失；但还不知道丢在哪一层 | 当前主体、实际入口、取数调用及结果归属、缓存命中、响应映射 |
| `404` | 状态码符合预期，但还没证明没泄露 | 测试是否走到同一入口、确实使用 `user-29`、装入了 acct-17 的 42；响应正文是否与 43 相同 |

即使状态码是 `404`，正文若透露报表归属，同样违反隐藏策略。如果 SQL 正确限定了账户、查不到可见的行，响应里却仍有 acct-17 的数据，就继续追旁路缓存、备用读取或序列化分支。反例证明出了问题，它本身不是根因证据。

### 主键读取不是所有权检查

重构前，读取同时按账户和编号过滤；重构后变成：

~~~python
report = session.get(Report, report_id)
~~~

`Session.get()` 按主键取对象，有两条路径：

- 对象已在当前 Session 的 identity map (身份映射表) 里、且没有完全过期时，直接返回这个对象，**不发 SELECT**。
- 对象不在 identity map 里或已完全过期时，按主键查询数据库；传 `populate_existing=True` 也会强制查询。

无论走哪条路径，它都不会加上当前主体的账户条件。本例的 `report_id` 是全局主键，所以 `session.get(Report, 42)` 是一次合法的主键读取，却不是所有权检查。表若使用复合主键，要把相应的键元组交给 `get`，仍需另行确认主体有权访问。Session 怎样借用连接、对象怎样进出 identity map，见[ORM 会话怎样借用连接，连接池为什么会耗尽？](#28.%20ORM%20%E4%BC%9A%E8%AF%9D%E6%80%8E%E6%A0%B7%E5%80%9F%E7%94%A8%E8%BF%9E%E6%8E%A5%EF%BC%8C%E8%BF%9E%E6%8E%A5%E6%B1%A0%E4%B8%BA%E4%BB%80%E4%B9%88%E4%BC%9A%E8%80%97%E5%B0%BD%EF%BC%9F)。

这也决定了排查方法：不能预设“数据库一定发了查询”。若发出了 SQL，就核对最终的 WHERE 条件和绑定值；若直接从 identity map 返回，就核对调用时用的主键和返回对象的归属。

### 沿调用路径找到丢失的条件

已知 `user-29` 的响应里出现了别的账户的数据。沿同一个请求找 `acct-29` 在哪一步失去约束力，才能决定改路由、查找规则还是响应路径。

1. **入口。** 请求到达哪条公开路由，是否经过认证依赖。
2. **主体。** 认证依赖返回的主体来自已验证的会话或令牌，而不是请求里任意填写的字段。
3. **参数传递。** 路由是否把 `report_id` 和已通过成员检查的 `account_id` 都传给了数据层。
4. **实际取数。** 取数用了什么方式和参数；若执行了查询，最终 SQL 或 ORM 条件里有没有两个绑定值；返回的对象属于哪个账户；缓存是否绕过了同一授权范围。
5. **响应。** 错误映射和序列化有没有把“查不到当前主体可见的行”改成成功响应。

下图固定同一个通过成员检查的请求，对照第 4 步交给数据库的条件，以及它怎样改变第 5 步的响应。两列都是确实发出 `SELECT` 的情况。

![已认证的 user-29 经 acct-29 请求报表 42；两列都实际发出 SELECT 时，Session.get 只按全局编号命中 acct-17 的行并返回 200，显式查询绑定 acct-29 与 42 后无匹配，返回与报表 43 相同的通用 404](../../engineering-foundations/practice/resources/reading-debugging-report-scope.svg)

路由前三步留下了 `account_id='acct-29'`，问题出在第 4 步。`Session.get` 使用 `report_id=42` 就返回了唯一一条记录，从 identity map 命中时也一样。第 5 步拿到非空对象，按成功结果返回了报表。

修复是把报表编号和账户一起作为查询条件，`account_id` 只取已经通过成员与动作检查的那个值：

~~~python
report = session.scalar(
    select(Report).where(
        Report.account_id == account_id,
        Report.report_id == report_id,
    )
)
~~~

改完还要核对 ORM 生成的查询，确认两个绑定值都进入了最终 SQL，而不是只留在调用方的局部变量里。显式查询每次都按账户条件执行，不再从 identity map 直接返回对象。

**同一条路径上的旁路：缓存。** 如果成功响应被缓存在只含 `report_id` 的键下（例如 `report:42`），即使数据库查询修好了，`user-29` 的请求仍可能命中 acct-17 留下的缓存条目。缓存键必须包含账户等授权维度，而且授权检查要在查缓存之前完成；缓存键限制副本的范围，本身不是授权凭据。缓存键该包含哪些维度，见[加了缓存之后，读到的数据最多会旧多久？](#30.%20%E5%8A%A0%E4%BA%86%E7%BC%93%E5%AD%98%E4%B9%8B%E5%90%8E%EF%BC%8C%E8%AF%BB%E5%88%B0%E7%9A%84%E6%95%B0%E6%8D%AE%E6%9C%80%E5%A4%9A%E4%BC%9A%E6%97%A7%E5%A4%9A%E4%B9%85%EF%BC%9F)。

修完后，用同一入口和同样的输入重放契约表的四行：`user-17` 仍得到 `200`；`user-29` 读 acct-29 下的 42 和 43 得到相同的通用 `404`；读 acct-17 下的 42 也是同样的 `404`；匿名请求得到 `401` 和质询头。再检查相邻的参数校验、错误映射和缓存路径，确认修复没有改变无关响应，也没有留下另一条绕行路径。

这次复验只覆盖所测的路由和缓存状态。后台导出、其他查询入口各有独立的访问路径，要按各自的数据边界核对。

### 一条审查意见要带什么证据

审查者需要复核两件事。差异说明原来在哪一步漏用了账户，响应和测试说明这个遗漏实际改变了什么。把两种证据连到同一份候选提交上，才能复核一条 finding (审查发现)，包括人工、扫描器或代码审查 Agent 提出的发现。

**报告层面**要固定：

- 检查的基准提交与候选提交；
- 覆盖了哪些范围、跳过了哪些；
- 每个 finding 的位置。

**每条结论**要给出：

- 所依据的调用路径、授权条件和成立前提；
- 可观察的影响；
- 能重新打开的引用，例如准确的差异行、测试名和运行记录、授权检查或响应证据；
- 严重度和置信度各自的依据；
- 若问题依赖未改动的上下文，说明它怎样与这次差异共同改变行为。

拿本例对照：报告“`user-29` 可读取 acct-17 的报表 42”，证据应能沿可信主体 `user-29`、实际读取或缓存范围、对象归属和 HTTP 响应逐项回查，并指向一个通过认证入口运行的回归测试。只写“缺少账户过滤”，不能证明数据进入了 `user-29` 的响应；只列一个 `404` 测试，也不能证明它走过了这条路径。

### 核实误报，给结论分类，分清谁能批准

**核实误报。** 假如一条 finding 只因 `session.get` 没有账户条件就断定泄露，审查者要沿同一个 `user-29` 请求继续检查路由、数据层、identity map、缓存和序列化：下游是否有可靠的对象归属检查，而且它在响应或缓存返回之前执行？再用 acct-29 下的 42 与 43 验证实际入口的状态码和正文。只有路径证据与测试结果共同表明 acct-17 的对象不会进入 `user-29` 的响应，才能判为误报。否则标为“已确认”或“证据不足”，不要从函数名、单条 `404` 或测试标签推断结论。

**结论分类。** 复核后的结论分为四类，并附依据：

| 结论 | 含义 | 后续 |
| --- | --- | --- |
| 已确认 | 路径证据与测试都表明问题成立 | 进入回归测试集 |
| 误报 | 路径证据与测试共同表明问题不成立 | 回头检查检测规则或报告门槛 |
| 重复 | 与已有 finding 是同一问题 | 合并到原条目 |
| 证据不足 | 无法重现或证据链断开 | 指明要补的上下文或证据 |

**独立验收。** 本例涉及跨账户数据，可以请熟悉这条授权边界、没参与写补丁的工程师独立验收。验收人拿到基准与候选提交、finding 的引用和固定的测试夹具后，独立确认主体来源、实际读取路径和测试入口，并重放契约表。保留验收人、候选版本、测试运行记录和未覆盖的路径。

**权限分工。** 自动审查的结果只是供审查者核验的证据。修复提交、仓库写入权限和合并审批仍按仓库策略授权；对访问控制变更，团队可以指定专人审批，并要求附上同一反例在修复前后的结果。Agent 工具本身的逐次授权见[为什么提示注入防不住“模型听话”，应用该在哪里拦？](../../ai-engineering/actions/prompt-injection-as-permission-confusion.md)。

> [!info] 实例：自动审查产品怎样分工（核对于 2026-11-25）
> 小改动可以直接审 PR 差异、读调用路径并重放反例。若修改共用的数据读取函数，只看改动行就可能漏掉仍调用它的旧入口。自动审查可沿依赖收集这类证据。团队要提供审查范围、复核发现，并维护审批策略。
>
> - **Claude Ship**（Anthropic，2026 年 11 月发布）：Code Review 提出并复核问题；PR Steward 可处理失败的检查并修改 PR；Claude Approvals 按默认分支上的团队策略决定能否批准。合并仍受仓库的必需检查和分支保护约束。发布时 Code Review 已正式推出，PR Steward 与 Claude Approvals 为 beta。
> - **Codex Security**（OpenAI）：可用仓库提供的安全上下文（例如服务入口和信任边界）辅助审查，报告列出发现、已检查的范围和遗漏的范围。
>
> 两份发布资料说明了各自的工作流，未提供在同一批 PR 上与常规人工审查对照的遗漏率、误报率或审查工时。

### 本章产出与下一步

本章产出三样东西：一张可证伪的读取契约表，一个能通过所有前置检查、直达取数层的最小反例，以及按 `(account_id, report_id)` 显式查询的修复。审查结论已经按证据分了类。

还剩一个问题：修复后测试变绿，能说明这组测试真的检查了账户条件吗？同一个人或同一个模型写出的实现和测试，可能共享同一个遗漏的假设。下一章[一次改动该在哪一层测试，怎样证明测试能区分对错？](#53.%20%E4%B8%80%E6%AC%A1%E6%94%B9%E5%8A%A8%E8%AF%A5%E5%9C%A8%E5%93%AA%E4%B8%80%E5%B1%82%E6%B5%8B%E8%AF%95%EF%BC%8C%E6%80%8E%E6%A0%B7%E8%AF%81%E6%98%8E%E6%B5%8B%E8%AF%95%E8%83%BD%E5%8C%BA%E5%88%86%E5%AF%B9%E9%94%99%EF%BC%9F)把契约表写成经过真实路由的测试，并证明换回 `Session.get` 时它一定会失败。

> [!info]- 来源
> - **`Session.get` 的 identity map 路径、过期刷新、`populate_existing` 与复合主键**（“主键读取不是所有权检查”）：SQLAlchemy 2.0, [Session API — `Session.get`](https://docs.sqlalchemy.org/en/20/orm/session_api.html#sqlalchemy.orm.Session.get)，核对于 2026-11-12，包版本 2.0.44。
> - **401 必须带适用的 `WWW-Authenticate`；可用 404 隐藏禁止访问的资源**（“先把症状写成可证伪的契约”）：IETF [RFC 9110](https://www.rfc-editor.org/rfc/rfc9110.html) §§15.5.2、15.5.4–15.5.5，核对于 2026-11-12。正文是否披露归属仍要由响应与测试保证。
> - **在 PR 中阅读差异、对具体改动评论和提交审查**（“一条审查意见要带什么证据”）：GitHub Docs, [Reviewing proposed changes in a pull request](https://docs.github.com/en/pull-requests/how-tos/review-pull-requests/reviewing-proposed-changes-in-a-pull-request)、[About pull request reviews](https://docs.github.com/en/pull-requests/concepts/giving-reviews)，核对于 2026-11-12。
> - **自动安全审查的范围与发现报告**（“一条审查意见要带什么证据”与实例 callout）：OpenAI, [Building Security Review into Your SDLC with Codex Security](https://developers.openai.com/blog/building-security-review-into-your-sdlc-with-codex-security)，2026-11-23，“Review at the right level”“Security context gives reviewers something to reason from”“An automated review loop returns reports”；[Review code changes for security](https://developers.openai.com/codex/security/plugin/code-changes)，在线文档，核对于 2026-11-25。
> - **审查、修改与批准的权限分工**（“核实误报……分清谁能批准”与实例 callout）：Anthropic, [Introducing Claude Ship](https://claude.com/resources/articles/introducing-claude-ship)，2026-11-23。
## 53. 一次改动该在哪一层测试，怎样证明测试能区分对错？

本章回答：一次改动该用哪种测试去验证，测试通过之后能声称什么、不能声称什么，以及怎样证明一组测试真能把正确实现和错误实现分开。读者手上有上一章的读取契约表、最小反例和修复后的代码。

**案例。** [上一章](#52.%20%E6%80%8E%E6%A0%B7%E6%8A%8A%E4%B8%80%E4%BB%BD%E7%BC%BA%E9%99%B7%E6%8A%A5%E5%91%8A%E5%8F%98%E6%88%90%E5%8F%AF%E8%AF%81%E4%BC%AA%E7%9A%84%E5%8F%8D%E4%BE%8B%EF%BC%8C%E5%B9%B6%E7%94%A8%E8%AF%81%E6%8D%AE%E5%AE%A1%E6%9F%A5%E4%BF%AE%E5%A4%8D%EF%BC%9F)修复的是报表读取。用这次修复看为什么测试必须穿过路由，再用同一服务的导出流程作对照，看什么失败需要测到数据库或消息代理。

- **读取范围。** `user-17` 读 acct-17 的报表 42 得到 `200`；`user-29` 经自己的账户 acct-29 读 42，得到与读不存在的 43 完全相同的通用 `404`。
- **重复处理。** 用幂等键 `export-demo-415` 重试导出请求，仍应得到任务 `job-demo-731`。代理把同一任务投递两次时，数据库只允许一次从 `queued` 到 `running` 的转换。下文会分别检验受理和领取。

下面的示例用 SQLite 和进程内的 `TestClient` 演示路由与 SQL 层的本地证据；这些证据不能推广到 PostgreSQL、消息代理或生产身份系统，后文按测试边界逐一说明。

### 测试边界由要排除的失败决定

测试边界指一次测试实际纳入的真实组件范围。选边界的方法是：先写清要守住的业务条件和可观察结果，再选一个**刚好包含可能出错组件**的最小环境。只有较小的边界证明不了目标性质时，才加大环境。下表是互相补充的检查位置，不是每次改动都要依次跑完的固定层级：

| 要排除的失败 | 测试边界 | 能看到的证据 | 不能据此声称 |
| --- | --- | --- | --- |
| 访问规则本身写反（成员与非成员判断颠倒） | 单元测试 | 给定可信主体和资源归属，规则返回允许或拒绝 | 实际路由调用了这条规则 |
| 路由丢了账户条件、状态码或响应字段错误 | API 集成 | 真实路由、测试身份接缝、参数校验、数据库查询、序列化和错误映射一起工作 | 真实网络、生产身份提供方或生产数据库方言正常 |
| 唯一约束、回滚或条件更新的实际数据库行为错误 | 数据库集成 | 选定数据库执行真实表结构和 SQL | 另一种数据库有相同的类型、锁或并发行为 |
| 新响应不兼容已发布的客户端 | 契约测试 | 当前响应与已发布 schema 或代表性旧客户端的期望比较 | 只看本次生成的 OpenAPI 就证明兼容 |
| 消息发布、重复投递或 ACK 路径丢失或重复执行 | 消息代理集成 | 选定代理在其路由、持久性和确认设置下的实际交接 | 本地把 worker 函数调用两次就等于代理完成了重投 |
| 只有各服务装配起来才出现的故障 | 近生产端到端 | 受控身份、API、数据库、队列和 worker 组成的完整旅程 | 一个健康探针就证明用户旅程正确 |

本章会实际走一遍 API 集成和数据库集成。单元测试适合单独确认给定归属时规则怎样判定，账户条件能否从路由传到查询要看 API 集成。实际发布还会问下面三个问题。

**契约测试。** 已发布的客户端依赖响应里的哪些字段，要用标明必需字段的已发布 schema，或旧客户端依赖的固定响应样例来比较。本服务生成的 OpenAPI 只描述“现在”的声明，不记得过去答应过什么（见后文 OpenAPI 一节）。字段该怎样演进、什么算破坏性变更，见[怎样让调用方可靠地判断 API 的成功、失败和变化？](#37.%20%E6%80%8E%E6%A0%B7%E8%AE%A9%E8%B0%83%E7%94%A8%E6%96%B9%E5%8F%AF%E9%9D%A0%E5%9C%B0%E5%88%A4%E6%96%AD%20API%20%E7%9A%84%E6%88%90%E5%8A%9F%E3%80%81%E5%A4%B1%E8%B4%A5%E5%92%8C%E5%8F%98%E5%8C%96%EF%BC%9F)。

**消息代理集成。** 要同时验证代理会重投、数据库已领取的任务不会再被同一条件领取，测试要打在两个交接之间。让第一次领取先提交，再在发出 ACK (消费者确认) 前终止消费者。分别查代理是否重新投递，以及随后在同一任务状态下尝试领取时更新了几行。直接执行两次数据库更新只能看到后一条证据。代理的确认语义见[发布确认、消费者确认和业务完成各证明什么？](#44.%20%E5%8F%91%E5%B8%83%E7%A1%AE%E8%AE%A4%E3%80%81%E6%B6%88%E8%B4%B9%E8%80%85%E7%A1%AE%E8%AE%A4%E5%92%8C%E4%B8%9A%E5%8A%A1%E5%AE%8C%E6%88%90%E5%90%84%E8%AF%81%E6%98%8E%E4%BB%80%E4%B9%88%EF%BC%9F)。

**近生产端到端。** 部署装配上的错误（配置、凭据、网络、服务之间的版本组合）只有装起整条链路才会出现。旅程要用受控的身份走完“读取—导出—下载”，而不是看一个健康探针是否返回 `200`。发布后的生产冒烟用 `user-17`、`user-29` 两个受控身份钉到新版本上，属于同一类检查，见[新版本怎样逐步放量，出问题时能撤回什么？](#60.%20%E6%96%B0%E7%89%88%E6%9C%AC%E6%80%8E%E6%A0%B7%E9%80%90%E6%AD%A5%E6%94%BE%E9%87%8F%EF%BC%8C%E5%87%BA%E9%97%AE%E9%A2%98%E6%97%B6%E8%83%BD%E6%92%A4%E5%9B%9E%E4%BB%80%E4%B9%88%EF%BC%9F)。

浏览器侧的测试边界见[前端测试该在哪一层证明什么？](../../frontend/delivery/frontend-testing-strategy.md)。

### 测试必须能区分对错

一组测试有没有用，不看它是否通过，而看它能不能把正确实现和错误实现分开。原有测试只让 `user-17` 读自己的报表：查询退化成只按全局主键读取后，它照样通过。这样的测试对这类回归没有任何区分力。

**判据：删掉条件，测试必须失败。** 证明区分力的方法很直接：把要守的条件从实现里拿掉（或换回已知错误的写法），至少一条测试必须变红。思路与 mutation testing (变异测试) 相同：人为制造一个已知错误的版本，看测试能否把它“杀死”。本例中，把查询换回 `session.get(Report, report_id)` 后，所有者那条检查仍然通过，只有 `user-29` 经 acct-29 读 42 的那条失败。正是这条跨账户反例承担了全部区分力。

**断言要覆盖正文。** 规格要求 `user-29` 读 42 和读不存在的 43 都返回同一个通用 `404`。同时检查状态码和通用正文，才能发现状态码正确、正文却带出 acct-17 数据的错误。

**独立阅读实现与测试。** 同一个人或同一个 AI 模型同时写出的实现和测试，可能共享同一个遗漏的假设，测试全绿不说明漏掉的条件已经被检查。审查时，从需求列出“哪些请求必须被拒绝”，再分别读实现和测试：

- **实现侧**：改动后的公开路由、调用方、认证依赖、实际读取（SQL 查询还是 identity map 返回）、事务、缓存和响应分支。
- **测试侧**：是否用了归属不同的可信主体；是否经过被修改的入口；fixture (测试夹具) 接的是不是预期的数据库；断言有没有检查“不该发生的成功响应”。

**每种替身只覆盖自己那一层。** 模拟的会话、本地的重复调用、健康探针，各自只证明它所在那一层的事实。结论若涉及数据库约束、消息代理重投或部署装配，先确认测试真的用了目标数据库、真实代理或部署路径。

#### 差分比较需要独立判据

手写夹具和期望值适合验证少量已明确的契约。兼容迁移有成百上千种旧输入时，可以用 differential testing (差分测试) 让两版处理相同的输入和初始状态，按保留的契约比较输出与状态变化。旧版结果配上比较规则，是判断兼容性的 test oracle (测试预言机)。调用方若读取解析后的 JSON，比较键和值即可。若它对原文验签，就比较字节。预先获准改变的行为按新规格另验。

两套实现可能共有一个缺陷。比如两版都向 `user-29` 返回报表 42 和 `200`，差分会判一致。规格给了独立判据。同一可信主体无权读取一份报表时，这次请求和读取不存在的报表都应返回 `404` 和规定的通用正文。固定的 42、43 反例要保留。若还想检查多种账户、主体与资源归属的组合，可以用 property-based testing (基于属性的测试) 生成输入并复用同一个断言。它额外要求定义可信身份和不相等的账户等输入条件，才能产生真正经过所测边界的反例。

移植测试时，用同一个错误版本检验新旧断言。例如让越权读 42 的 `404` 正文带上报表标题。原断言会发现正文错误，只检查状态码的断言却会放行。怎样把这两类检查接到线上观察，见[大规模兼容迁移](#%E7%BA%BF%E4%B8%8A%E5%B7%AE%E5%BC%82%E6%80%8E%E6%A0%B7%E5%8F%98%E6%88%90%E4%B8%80%E6%9D%A1%E8%83%BD%E9%87%8D%E8%B7%91%E7%9A%84%E8%AF%81%E6%8D%AE%EF%BC%9F)。

### API 集成测试：保留真实路由，只替换身份

读取契约要用 API 集成测试验证。本例启动一个 FastAPI 测试应用，让路由、成员检查、查询、序列化和错误映射一起运行，当前主体由测试专用依赖从 `X-Test-Principal` 提供。这样的替换点叫测试接缝。已有的 FastAPI 应用也可以用 `app.dependency_overrides` 在测试时替换认证依赖。生产环境仍从已验证的会话或令牌取得主体。

示例把契约表中有身份的请求和报表 43 对照交给 `contract_violations`，由它检查实际响应并返回违反的条目。未认证和参数校验放在独立测试中。用相同夹具和断言跑过两种读取实现会得到下表的结果。

| 实现 | `contract_violations` 的结果 | 说明 |
| --- | --- | --- |
| 显式查询 `(account_id, report_id)` | `[]` | 读取结果和报表 43 的对照均符合契约 |
| `session.get(Report, report_id)` | `["user-29 经 acct-29 读 42"]` | `user-29` 得到 `200` 和 `Service health`；所有者检查和经 acct-17 的那条仍通过 |

第二行就是区分力的证据。示例的 `test_contract_detects_regressed_read` 预期它会报告这一个违反项，所以整套测试输出 `4 passed` 时，也包含了反例确实被抓住的证据。实际审查可以临时切换读取实现，确认原契约断言会失败。

另外两条状态码断言也走这条路由。最后一项是这组测试所用的调用方式。

- **认证。** 不带主体的请求得到 `401`，并断言 `WWW-Authenticate: Bearer realm="reports"` 质询头（本例假设生产用 Bearer 令牌；真实令牌校验由认证层自己的测试负责）。
- **参数校验。** `GET /v1/accounts/acct-17/reports/not-a-number` 因整数路径参数校验失败得到 `422`。
- **进程内调用的边界。** `TestClient` 在进程内调用应用，不建立真实的 HTTP socket；但 SQLAlchemy 会把查询交给 SQLite 真正执行，所以查询条件是真的被检验了。

本例为简化，错误正文用 FastAPI 默认的 `{"detail": "report not found"}`；生产 API 的错误格式见 API 契约章。认证之后的逐次授权规则（成员、动作、缓存与后台任务）见[服务怎样逐次确认这个主体能对这份资源做这个动作？](#36.%20%E6%9C%8D%E5%8A%A1%E6%80%8E%E6%A0%B7%E9%80%90%E6%AC%A1%E7%A1%AE%E8%AE%A4%E8%BF%99%E4%B8%AA%E4%B8%BB%E4%BD%93%E8%83%BD%E5%AF%B9%E8%BF%99%E4%BB%BD%E8%B5%84%E6%BA%90%E5%81%9A%E8%BF%99%E4%B8%AA%E5%8A%A8%E4%BD%9C%EF%BC%9F)。

> [!example]- 完整 FastAPI + SQLAlchemy + SQLite 测试（`test_report_scope.py`）
> 每个测试由 function scope (函数作用域) 的 fixture 建立独立的内存数据库和应用。`StaticPool` 让串行访问复用同一个 SQLite 连接，使路由读到已准备的数据；它不支持并发事务，这组设置不能用于并发测试。运行：`python -m pytest -q test_report_scope.py`，预期 `4 passed`。
>
> ~~~python
> from typing import Annotated, Callable
>
> import pytest
> from fastapi import Depends, FastAPI, Header, HTTPException
> from fastapi.testclient import TestClient
> from sqlalchemy import create_engine, select
> from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column
> from sqlalchemy.pool import StaticPool
>
>
> class Base(DeclarativeBase):
>     pass
>
>
> class Report(Base):
>     __tablename__ = "reports"
>     report_id: Mapped[int] = mapped_column(primary_key=True)  # 本例：全局主键
>     account_id: Mapped[str]
>     title: Mapped[str]
>
>
> class Membership(Base):
>     __tablename__ = "memberships"
>     account_id: Mapped[str] = mapped_column(primary_key=True)
>     principal_id: Mapped[str] = mapped_column(primary_key=True)
>
>
> def scoped_read(session: Session, account_id: str, report_id: int):
>     return session.scalar(
>         select(Report).where(
>             Report.account_id == account_id,
>             Report.report_id == report_id,
>         )
>     )
>
>
> def regressed_read(session: Session, account_id: str, report_id: int):
>     return session.get(Report, report_id)  # 回归：只按全局主键
>
>
> def create_app(read_row: Callable) -> FastAPI:
>     engine = create_engine(
>         "sqlite+pysqlite://",
>         connect_args={"check_same_thread": False},
>         poolclass=StaticPool,
>     )
>     Base.metadata.create_all(engine)
>     with Session(engine) as session, session.begin():
>         session.add_all([
>             Membership(account_id="acct-17", principal_id="user-17"),
>             Membership(account_id="acct-29", principal_id="user-29"),
>             Report(report_id=42, account_id="acct-17", title="Service health"),
>         ])
>
>     app = FastAPI()
>     app.state.engine = engine
>
>     def principal_from_test_header(
>         x_test_principal: Annotated[str | None, Header()] = None,
>     ) -> str:
>         # 测试接缝：生产环境的主体来自已验证的会话或令牌，不来自请求头
>         if not x_test_principal:
>             raise HTTPException(
>                 status_code=401,
>                 detail="authentication required",
>                 headers={"WWW-Authenticate": 'Bearer realm="reports"'},
>             )
>         return x_test_principal
>
>     @app.get(
>         "/v1/accounts/{account_id}/reports/{report_id}",
>         responses={401: {"description": "Unauthenticated"}, 404: {"description": "Not found"}},
>     )
>     def read_report(
>         account_id: str,
>         report_id: int,
>         principal: Annotated[str, Depends(principal_from_test_header)],
>     ):
>         with Session(engine) as session:
>             member = session.scalar(
>                 select(Membership).where(
>                     Membership.account_id == account_id,
>                     Membership.principal_id == principal,
>                 )
>             )
>             report = read_row(session, account_id, report_id) if member else None
>             if report is None:
>                 raise HTTPException(status_code=404, detail="report not found")
>             return {"report_id": report.report_id, "title": report.title}
>
>     return app
>
>
> def contract_violations(client: TestClient) -> list[str]:
>     """按读取契约逐条重放，返回违反的条目；空列表表示全部满足。"""
>     def get(principal: str, path: str):
>         return client.get(path, headers={"X-Test-Principal": principal})
>
>     def is_generic_not_found(response):
>         return response.status_code == 404 and response.json() == {"detail": "report not found"}
>
>     checks = {
>         "user-17 读自己账户的 42":
>             lambda r: r.status_code == 200
>             and r.json() == {"report_id": 42, "title": "Service health"},
>         "user-29 经 acct-29 读 42": is_generic_not_found,
>         "user-29 经 acct-17 读 42": is_generic_not_found,
>         "user-29 经 acct-29 读 43": is_generic_not_found,
>     }
>     responses = {
>         "user-17 读自己账户的 42": get("user-17", "/v1/accounts/acct-17/reports/42"),
>         "user-29 经 acct-29 读 42": get("user-29", "/v1/accounts/acct-29/reports/42"),
>         "user-29 经 acct-17 读 42": get("user-29", "/v1/accounts/acct-17/reports/42"),
>         "user-29 经 acct-29 读 43": get("user-29", "/v1/accounts/acct-29/reports/43"),
>     }
>     return [name for name, ok in checks.items() if not ok(responses[name])]
>
>
> @pytest.fixture
> def client():
>     app = create_app(scoped_read)
>     with TestClient(app) as test_client:
>         yield test_client
>     app.state.engine.dispose()
>
>
> def test_scoped_read_meets_contract(client):
>     assert contract_violations(client) == []
>
>
> def test_contract_detects_regressed_read():
>     app = create_app(regressed_read)
>     with TestClient(app) as regressed:
>         assert contract_violations(regressed) == ["user-29 经 acct-29 读 42"]
>     app.state.engine.dispose()
>
>
> def test_authentication_and_validation(client):
>     anonymous = client.get("/v1/accounts/acct-17/reports/42")
>     malformed = client.get(
>         "/v1/accounts/acct-17/reports/not-a-number",
>         headers={"X-Test-Principal": "user-17"},
>     )
>     assert anonymous.status_code == 401
>     assert anonymous.headers["www-authenticate"] == 'Bearer realm="reports"'
>     assert malformed.status_code == 422
>
>
> def test_openapi_declares_error_responses(client):
>     operation = client.get("/openapi.json").json()["paths"][
>         "/v1/accounts/{account_id}/reports/{report_id}"
>     ]["get"]
>     assert {"200", "401", "404", "422"} <= set(operation["responses"])
> ~~~

### 自动生成的 OpenAPI 不证明兼容

示例里的 `test_openapi_declares_error_responses` 检查本应用声明了 `200/401/404/422` 四种响应。它只说明“当前声明了什么”。本例路由没有设置 `response_model`，生成的 200 响应 schema 是 `{}`，没有把 `title` 标为必需字段；即使有人删掉 `title`，这条 OpenAPI 检查照样通过。

在本例里，能发现字段被删的是契约函数中那条精确的 JSON 断言。要验证已发布客户端的兼容性，仍要拿标明必需字段的已发布 schema，或旧客户端依赖的固定响应来比较。

### 重复处理：用约束和条件更新守住，并精确断言

现在换到导出任务。受理 API 遇到的是同一个请求又来一次，worker 遇到的是同一个已受理任务又被交付一次。前者靠唯一键守住已有映射，后者靠状态条件守住同一次领取。只观察 HTTP 状态码看不到这两次写入的结果，所以这里直接检查数据库。

- **重复提交。** 幂等记录以 `(account_id, principal_id, idempotency_key)` 为主键。同一个 `(acct-17, user-17, export-demo-415)` 再次插入时必须撞上主键，原映射 `job-demo-731` 保持不变。应用层随后怎样回查并返回原任务，见[两个请求争夺最后一件库存时，怎样保证只预留一次？](#22.%20%E4%B8%A4%E4%B8%AA%E8%AF%B7%E6%B1%82%E4%BA%89%E5%A4%BA%E6%9C%80%E5%90%8E%E4%B8%80%E4%BB%B6%E5%BA%93%E5%AD%98%E6%97%B6%EF%BC%8C%E6%80%8E%E6%A0%B7%E4%BF%9D%E8%AF%81%E5%8F%AA%E9%A2%84%E7%95%99%E4%B8%80%E6%AC%A1%EF%BC%9F)。
- **重复投递。** worker 用条件更新领取任务：只有 `status = 'queued'` 的行才能改成 `running` 并把 `attempt` 加一。第一次影响 1 行，第二次影响 0 行。

| 操作 | 数据库返回的信号 | 之后保留的状态 |
| --- | --- | --- |
| 首次受理：插入幂等记录指向 `job-demo-731`，再插入任务 `queued`、`attempt=0` | 两次插入各写一行，示例记下映射的行数 | 两行都已提交 |
| 同键重放，尝试把映射写到候选任务 `job-duplicate` | `SQLITE_CONSTRAINT_PRIMARYKEY`，在写映射处失败并回滚 | 原映射仍指向 `job-demo-731` |
| 第一次投递：`queued → running` | 影响 1 行 | `running`、`attempt=1` |
| 第二次投递，同样的条件 | 影响 0 行 | 仍是 `running`、`attempt=1` |

**断言要精确，否则会假阳性。** 冲突测试要断言具体的错误码和完整的原行：

- 只数“仍是一行”：如果实现用了 `INSERT OR REPLACE`，原行被删掉、换成指向 `job-duplicate` 的新行，行数仍是 1，测试照样通过。
- 只捕获任意 `IntegrityError`：非空约束失败（`SQLITE_CONSTRAINT_NOTNULL`）也是 `IntegrityError`，会被误当成主键冲突。

这个 `1 → 0` 的结果来自顺序执行的两次更新。若要判断两个 worker 并发竞争或代理重投，分别在目标数据库和目标代理上加入对应场景。真实的领取还要先占执行槽、检查 `available_at`、设置租约，完整条件见[条件领取：先占执行槽，再改状态](#%E6%9D%A1%E4%BB%B6%E9%A2%86%E5%8F%96%EF%BC%9A%E5%85%88%E5%8D%A0%E6%89%A7%E8%A1%8C%E6%A7%BD%EF%BC%8C%E5%86%8D%E6%94%B9%E7%8A%B6%E6%80%81)。

> [!example]- 用标准库 SQLite 重放唯一键与条件领取
> 这段独立示例用串行操作验证本地数据库约束。用 Python 3.11 或更新版本运行 `python dedupe.py`，预期输出 `SQLITE_CONSTRAINT_PRIMARYKEY 1 0 ('job-demo-731', 'running', 1)`。示例用到的 `sqlite_errorname` 从 Python 3.11 起提供。
>
> ~~~python
> import sqlite3
>
> db = sqlite3.connect(":memory:")
> db.executescript("""
> CREATE TABLE idempotency_records (
>     account_id      TEXT NOT NULL,
>     principal_id    TEXT NOT NULL,
>     idempotency_key TEXT NOT NULL,
>     job_id          TEXT NOT NULL,
>     PRIMARY KEY (account_id, principal_id, idempotency_key)
> );
> CREATE TABLE jobs (
>     job_id  TEXT PRIMARY KEY,
>     status  TEXT NOT NULL CHECK (status IN ('queued', 'running', 'succeeded', 'failed', 'cancelled')),
>     attempt INTEGER NOT NULL
> );
> """)
> record = ("acct-17", "user-17", "export-demo-415")
>
> # 首次受理：幂等记录与 job 同一事务提交
> with db:
>     first_insert = db.execute(
>         "INSERT INTO idempotency_records VALUES (?, ?, ?, ?)", (*record, "job-demo-731")
>     ).rowcount
>     db.execute("INSERT INTO jobs VALUES ('job-demo-731', 'queued', 0)")
>
> # 同键重放却带着新的候选 job：必须撞上主键，而不是替换原映射
> try:
>     with db:
>         db.execute(
>             "INSERT INTO idempotency_records VALUES (?, ?, ?, ?)", (*record, "job-duplicate")
>         )
> except sqlite3.IntegrityError as error:
>     conflict = error.sqlite_errorname
> else:
>     raise AssertionError("duplicate key was accepted")
>
> assert conflict == "SQLITE_CONSTRAINT_PRIMARYKEY", conflict
> assert db.execute("SELECT * FROM idempotency_records").fetchall() == [(*record, "job-demo-731")]
>
> # 同一 job 被投递两次：只有一次 queued -> running 能成功
> claim = (
>     "UPDATE jobs SET status = 'running', attempt = attempt + 1 "
>     "WHERE job_id = 'job-demo-731' AND status = 'queued'"
> )
> with db:
>     first_claim = db.execute(claim).rowcount
> with db:
>     second_claim = db.execute(claim).rowcount
>
> assert (first_insert, first_claim, second_claim) == (1, 1, 0)
> assert db.execute("SELECT * FROM jobs").fetchall() == [("job-demo-731", "running", 1)]
> print(conflict, first_claim, second_claim, db.execute("SELECT * FROM jobs").fetchone())
> ~~~

### 本地测试管不到的两件事

**远端副作用。** 如果重复处理的任务还会付款、发邮件或通知其他服务，本地条件更新撤回不了已经发生的远端动作。transactional outbox (事务发件箱，之后 outbox) 让业务行与待发消息在同一事务里提交，但 relay (中继) 故障恢复后仍可能再发一次；所以外部动作还要带上对端认可的幂等键，或事后对照权威记录对账修复。单靠 outbox 挡不住远端的重复付款。远端操作键怎样构造、结果不明时怎样决策，见[写请求超时后，怎样查清结果并安全重试？](#40.%20%E5%86%99%E8%AF%B7%E6%B1%82%E8%B6%85%E6%97%B6%E5%90%8E%EF%BC%8C%E6%80%8E%E6%A0%B7%E6%9F%A5%E6%B8%85%E7%BB%93%E6%9E%9C%E5%B9%B6%E5%AE%89%E5%85%A8%E9%87%8D%E8%AF%95%EF%BC%9F)。outbox 怎样补投见[数据库和消息代理之间的缺口怎样补上？](#%E6%95%B0%E6%8D%AE%E5%BA%93%E5%92%8C%E6%B6%88%E6%81%AF%E4%BB%A3%E7%90%86%E4%B9%8B%E9%97%B4%E7%9A%84%E7%BC%BA%E5%8F%A3%E6%80%8E%E6%A0%B7%E8%A1%A5%E4%B8%8A%EF%BC%9F)。

**测试证据要追溯到产物。** 测试通过之后，改动还要经过提交、构建和发布。测试结果应能追溯到对应的提交、测试输入和实际产物：CI 固定一个源码提交，用该快照构建镜像，发布流程晋级的是同一份通过检查的镜像。不能把“源码上的测试通过”说成另一次重新构建的镜像也验证过了，见[已验证的产物怎样原样晋级到生产？](#57.%20%E5%B7%B2%E9%AA%8C%E8%AF%81%E7%9A%84%E4%BA%A7%E7%89%A9%E6%80%8E%E6%A0%B7%E5%8E%9F%E6%A0%B7%E6%99%8B%E7%BA%A7%E5%88%B0%E7%94%9F%E4%BA%A7%EF%BC%9F)。

### 本章产出与下一步

本章产出一组有区分力的测试：契约函数在修复后的实现上返回 `[]`，在 `Session.get` 回归上只报告跨账户那一条；重复提交与重复投递由主键和条件更新守住，断言精确到错误码和原行。测试边界表说明了它们各自证明到哪一层为止。

这组测试读的是工作区里的文件。下一章[Git 怎样记录一次改动，出错时又怎样按层撤回？](#54.%20Git%20%E6%80%8E%E6%A0%B7%E8%AE%B0%E5%BD%95%E4%B8%80%E6%AC%A1%E6%94%B9%E5%8A%A8%EF%BC%8C%E5%87%BA%E9%94%99%E6%97%B6%E5%8F%88%E6%80%8E%E6%A0%B7%E6%8C%89%E5%B1%82%E6%92%A4%E5%9B%9E%EF%BC%9F)回答：怎样保证被测的那份内容，正是要提交、要交给 CI 构建的那份快照。

> [!info]- 来源
> - **用输入策略生成样本并检查性质**（同节的属性断言）。Hypothesis *Quickstart*，latest 文档，2026-12-01 核对，§Write your first test。[Hypothesis](https://hypothesis.readthedocs.io/en/latest/quickstart.html#write-your-first-test)
> - **TestClient 在进程内调用应用、不建立真实 socket**（“API 集成测试”）：FastAPI, [Testing](https://fastapi.tiangolo.com/tutorial/testing/)、[TestClient 参考](https://fastapi.tiangolo.com/reference/testclient/)，核对于 2026-11-12。
> - **用 `dependency_overrides` 替换认证依赖、保留真实路由**（“API 集成测试”）：FastAPI, [Testing Dependencies with Overrides](https://fastapi.tiangolo.com/advanced/testing-dependencies/)，核对于 2026-11-12。
> - **响应模型决定 OpenAPI schema；未设 `response_model` 时 200 schema 为 `{}`**（“自动生成的 OpenAPI 不证明兼容”）：FastAPI, [Response Model](https://fastapi.tiangolo.com/tutorial/response-model/)，核对于 2026-11-12；`{}` 为本地运行结果。
> - **fixture 注入与默认 function scope**（完整测试折叠块）：pytest, [How to use fixtures](https://docs.pytest.org/en/stable/how-to/fixtures.html)，核对于 2026-11-12。
> - **SQLite 内存库与 `StaticPool` 只适合串行访问**（完整测试折叠块）：SQLAlchemy 2.0, [SQLite dialect — Using a Memory Database in Multiple Threads](https://docs.sqlalchemy.org/en/20/dialects/sqlite.html#using-a-memory-database-in-multiple-threads-or-coroutines)，核对于 2026-11-12。
> - **主键与唯一约束；`REPLACE` 会删除冲突的原行；扩展错误码区分主键与非空约束**（“重复处理”）：SQLite, [CREATE TABLE](https://www.sqlite.org/lang_createtable.html)、[ON CONFLICT](https://sqlite.org/lang_conflict.html)、[Result and Error Codes](https://www.sqlite.org/rescode.html)，核对于 2026-11-12。
> - **`sqlite_errorname` 从 Python 3.11 起提供**（SQLite 示例）。[Python 3.11 `sqlite3` 标准库文档](https://docs.python.org/3.11/library/sqlite3.html#sqlite3.Error.sqlite_errorname)。
> - **Bearer 质询的认证参数**（“API 集成测试”的 401 断言）：IETF [RFC 6750 §3](https://www.rfc-editor.org/rfc/rfc6750.html#section-3)；401 必须带适用的 `WWW-Authenticate`：[RFC 9110 §15.5.2](https://www.rfc-editor.org/rfc/rfc9110.html#section-15.5.2)，核对于 2026-11-12。
> - **outbox 的本地原子写入不消除重复消息**（“本地测试管不到的两件事”）：AWS Prescriptive Guidance, [Transactional outbox pattern](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/transactional-outbox.html)，核对于 2026-11-12。
> - **发布确认与消费者 ACK 是不同的交接边界**（“测试边界”表的消息代理一行）：RabbitMQ 4.4, [Consumer Acknowledgements and Publisher Confirms](https://www.rabbitmq.com/docs/confirms)，核对于 2026-11-12。**消费者未 ACK 就终止（通道或连接关闭）时，消息重新入队并再投递**（“消息代理集成”）：RabbitMQ, [Tutorial 2: Work Queues — Message acknowledgment](https://www.rabbitmq.com/tutorials/tutorial-two-python)，核对于 2026-11-25。本章示例没有执行 RabbitMQ。
> - **本地运行环境**：Python 3.11.13、FastAPI 0.128.0、Starlette 0.47.2、HTTPX 0.28.1、SQLAlchemy 2.0.44、pytest 9.0.2、SQLite 3.51.0。版本只描述本次复现环境。
## 54. Git 怎样记录一次改动，出错时又怎样按层撤回？

本章回答：Git 把一次改动依次存在哪几层，怎样保证提交里的内容正是测试过的那份快照，整合别人的提交时怎样守住语义，以及出错时怎样按改动所在的层选恢复命令。读者手上有上一章通过的测试和修复后的代码，它们此刻还只是磁盘上的文件。

**案例。** 沿用主线五的报表服务修复。修复只涉及两个文件：`src/reports.py` 把读取改成按 `(account_id, report_id)` 显式查询，`tests/test_report_scope.py` 加入跨账户反例。开发者在分支 `fix/report-account-scope` 上工作，要把这份已审查的源码快照变成一个可追溯的提交，交给 CI 构建。文中的提交 ID 是示意值：rebase 前的修复提交记作 `6ab06f8`，rebase 后成为 `c4f2a91`，后续构建章都从 `c4f2a91` 接手。

### 一次改动停在哪一层

磁盘上刚写的修复、准备提交的内容、已经提交的快照，以及同事能从远端取到的快照，可能是四个不同状态。下图左边跟随一次改动经过哪些层，右边用两个 `diff` 回答“刚写的改动有多少已放进下一次提交”。

![改动自上而下经过工作区、暂存区、提交与分支、远端：git add 复制执行那一刻的内容，git commit 写成提交并移动分支，git push 共享引用；git diff 比较工作区与暂存区，git diff --cached 比较暂存区与 HEAD。](../../engineering-foundations/practice/resources/git-change-layers.svg)

本章只讨论在分支上工作的常见情况：`HEAD` 指向当前分支，分支指向当前提交，提交成功后分支移动到新提交。分清改动停在哪一层，后面才能选对比较命令和恢复命令。

### 被测快照必须等于提交快照

`git add` 复制的是**执行那一刻**的文件内容。下面假设开发者原本只打算提交账户条件，暂存之后又试写了一段错误处理。`v0` 是原内容，`v1` 加上账户条件，`v2` 再加这段试写的改动。表中每格是 `src/reports.py` 在该层的内容。

| 执行到哪一步 | 工作区 | 暂存区 | HEAD 提交 |
| --- | --- | --- | --- |
| 编辑为 `v1` | `v1` | `v0` | `v0` |
| `git add src/reports.py` | `v1` | `v1` | `v0` |
| 再编辑为 `v2`，没有再次 add | `v2` | `v1` | `v0` |
| `git commit` | `v2` | `v1` | `v1` |

最后一步只提交了账户条件，错误处理仍是未暂存的改动：此刻 `git diff` 显示 `v1` 到 `v2` 的错误处理，`git diff --cached` 为空。

测试通常读取工作区里的文件。`v2` 通过后仍要确认 `v1` 能通过，因为那段额外的错误处理可能影响断言。简单改动可以先把工作区整理到与暂存区相同，再运行测试。若工作区还含别的任务，可先把要验收的暂存内容提交到本地，再用 `git worktree` 检出这个提交的干净副本。worktree 从提交取文件，自然得到 `v1`，代价是多一个目录并要准备其中的测试依赖。

### 只把这次修复放进提交

两个常见误解会让提交混进无关内容：

- **创建分支不保存改动。** `git switch -c <name>` 只新建一个指向当前提交的引用，未提交的改动会跟着留在工作区和暂存区。切换任务前要保护它们，应先提交，或用 `git stash` 搁置。
- **按路径暂存不是“只暂存这次修复”。** `git add <path>` 不会移除暂存区里原有的其他改动，而且会暂存所选文件的**全部**修改，包括与本次修复无关的部分。

所以先用 `status` 看所有状态，再暂存要提交的内容。最后的 `diff --cached` 要看完整范围，才能发现原来已暂存的其他文件。

~~~bash
git status --short
git diff -- src/reports.py tests/test_report_scope.py

git add src/reports.py tests/test_report_scope.py
git diff --cached           # 只应出现本次修复的文件和代码块
git diff --cached --check   # 检查空白错误和遗留的冲突标记
~~~

### 把提交和验收证据绑在同一个 ID 上

对准备提交的同一份内容跑完测试，再创建提交：

~~~bash
git commit -m "fix(reports): scope report reads by account"
git show --stat --oneline HEAD
~~~

提交 ID 是后续一切证据的锚点：CI 在哪个提交上运行、镜像由哪个提交构建、发布了哪个镜像，都要能追溯到它。若验收依赖提交后的 CI，就核对实际通过检查的是哪一个提交 ID，再晋级产物。任何会改变提交 ID 的操作（rebase、cherry-pick、squash）之后，旧 ID 上的检查结果不再自动适用于新提交。

commit message (提交说明) 描述改了什么、改的对象是谁。`fix(reports): ...` 是 Conventional Commits (约定式提交) 格式，属于团队约定，不是 Git 的要求；仓库若规定 squash、merge commit 或签名提交，按仓库策略执行。标题写得好不代表测试通过，审查要看实际的差异和测试覆盖。

### 整合前先看清两边：fetch 与三点比较

提交只在本地分支上。推送或发起合并前，先看远端 `main` 在此期间是否有了新提交：

- `git fetch`（获取）把远端的新对象取到本地，并更新 `origin/main` 这类 remote-tracking ref (远程跟踪引用)。它记录上一次获取时看到的远端分支位置，当前分支继续指向自己的提交。
- `git pull`（拉取）先获取，再按配置快进、合并或变基。

更稳妥的做法是先获取，看清两边差异，再决定怎样整合：

~~~bash
git fetch origin
git log --left-right --oneline --graph HEAD...origin/main
~~~

三点写法 `HEAD...origin/main` 配合 `--left-right`，列出两边各自独有的提交。图中的 `<` 对应左参数 `HEAD`，是本地的账户修复。`>` 对应右参数 `origin/main`，是同事为减少读取量加入的正文延迟加载。先确认双方改的是什么，才能在重放冲突中保住两条要求。

![共同祖先之后分成两支：origin/main 上是 perf(reports): defer report body，标为 >；本地分支 fix/report-account-scope 上是修复提交 6ab06f8，标为 <。](../../engineering-foundations/practice/resources/git-before-rebase.svg)

两点写法 `HEAD..origin/main` 只列远端独有的提交，即图中 `>` 那一支，看不出本地是否还有没推送的提交。

### merge 还是 rebase

| 当前状态 | 常见做法 | 原因 |
| --- | --- | --- |
| 本地分支还没推送，只有自己用过 | 按仓库策略 rebase (变基) 或 merge (合并) | rebase 把本地提交重放到新基点上，生成新的提交 ID；merge 保留两侧历史，必要时生成合并提交 |
| 别人已基于这个分支继续提交 | 先协调，通常不改写共享提交 | 改写后提交 ID 不同，别人的分支仍基于旧提交，要重新整合两条历史 |
| 仓库要求保留合并节点 | `git merge --no-ff` | 普通 merge 在可快进时只移动分支；`--no-ff` 为这次合并创建节点 |

两个容易误解的边界：如果当前提交是远端提交的祖先（本地没有新提交），`git merge` 会 fast-forward (快进)，直接移动分支，不新增合并提交；如果远端没有本地缺少的提交，就没有需要整合的东西，也不会凭空生成合并节点。具体用哪种，以仓库现行策略为准，不要套用某个通用分支模型。

本案例的分支还没推送，团队约定用 `git rebase origin/main`。Git 先以同事的提交为新基点，再尝试应用 `6ab06f8` 的改动。下图先展示期望的结果，下一节再看中途停住时怎样得到 `c4f2a91`。

![rebase 把 6ab06f8 重放到 perf 之后，得到新提交 c4f2a91，分支移到它上面，旧提交不再被分支指向；重放冲突时 ours 即 HEAD 是上游 perf 一侧，theirs 是本地修复；CI 要在新 ID 上重跑。](../../engineering-foundations/practice/resources/git-after-rebase.svg)

### 冲突按语义不变量解决

rebase 在 `src/reports.py` 上停了下来，因为两边改了同一行：

~~~text
<<<<<<< HEAD
    report = session.get(Report, report_id, options=[defer(Report.body)])
=======
    report = session.scalar(
        select(Report).where(
            Report.account_id == account_id,
            Report.report_id == report_id,
        )
    )
>>>>>>> 6ab06f8 (fix(reports): scope report reads by account)
~~~

完整服务的 `Report` 还带有正文列 `body`，上一章的最小夹具只展示了读取契约用到的字段。这个响应只返回报表 ID 和标题，所以上游推迟加载正文。修复则要求查找同时限定账户和编号。把这两个要求都写入合并后的查询，才能保住各自的行为。

~~~python
    report = session.scalar(
        select(Report)
        .options(defer(Report.body))
        .where(
            Report.account_id == account_id,
            Report.report_id == report_id,
        )
    )
~~~

**重放时先认出两侧。** 普通 merge 的 ours 从当前分支出发。rebase 已经站在上游的新基点上，所以这次冲突的 `HEAD`（ours）是同事那行带 `defer` 的查询，theirs 是正在重放的账户修复。只留前一块会恢复原来的取数缺陷，只留后一块会丢掉延迟加载。上面的解法把两条行为要求落进同一条查询。

解决后的检查顺序：

1. 用 `git diff --cc` 和源文件确认冲突标记都已清除。
2. 运行测试；跨账户反例会拦住误选上游一侧的结果。
3. 暂存并继续：`git add src/reports.py`，然后 `git rebase --continue`（如果进行的是 merge，用 `git merge --continue`；先看 `git status` 确认当前操作）。

rebase 完成后得到上一节图中的 `c4f2a91`。CI 必须在新 ID 上重新验证，“证据绑定提交 ID”的规则在这里生效。

**想放弃整合时：**

- `git rebase --abort` 回到变基前的状态。
- `git merge --abort` 回到合并前的状态。但如果开始合并时已有未提交的改动，Git 在某些情况下无法完整还原它们，所以整合前最好让工作区保持干净。

### 临时搁置与跨分支带修复：stash 与 cherry-pick

这是两种不同的需求。

**临时切走：`git stash`。** 修复做到一半要去处理别的任务时：

- `git stash push -m "report scope in progress"` 保存已跟踪文件在工作区和暂存区的改动；默认不含未跟踪文件，需要时加 `-u`。
- `git stash apply` 默认只恢复改动内容，不恢复“哪些改动原先已暂存”；要同时恢复暂存划分，用 `git stash apply --index`。
- `apply` 保留这条 stash 记录；`pop` 在应用成功后删除它。
- 应用后检查状态和冲突。stash 不是备份，重要工作仍应保存在提交里。

**把修复带到另一个分支：`git cherry-pick`。** 若维护分支只需要这次账户修复，整分支合并也会带入尚未计划发布的其他改动。`git cherry-pick <commit>` 只把指定提交的改动应用到当前分支，并创建新提交。要核对被选提交是否依赖先前的改动，并在维护分支重跑检查。目标分支需要整批改动时，正常合并可保留原来的历史关系。

### 按变化所在层恢复

出错时，先判断要撤销的改动停在哪一层，再选命令。下图沿用上面的四层：右侧箭头是 restore 从哪一层把内容复制回哪一层，左侧竖条是 `git reset` 各选项改动的层，共享边界以下只用 revert：

![restore --staged 把暂存区恢复为 HEAD 的版本，restore 把工作区恢复为暂存区的版本；reset --soft 只移动分支，--mixed 还重置暂存区，--hard 再改工作区，只用于未共享的本地提交；已共享的提交用 revert 新增反向提交；reflog 找回误移前的提交。](../../engineering-foundations/practice/resources/git-recovery-by-layer.svg)

回到提交前的 `v2 / v1 / v0`。如果只想丢掉工作区里试写的错误处理，`git restore src/reports.py` 从暂存区复制 `v1` 到工作区。如果想取消暂存、保留正在编辑的 `v2`，`git restore --staged src/reports.py` 会把 HEAD 的 `v0` 复制到暂存区。先问清要改哪一层、想从哪一层取内容，再查下表的适用条件。

| 命令 | 什么时候用，风险是什么 |
| --- | --- |
| `git restore <path>` | 丢弃未暂存的编辑；被覆盖的编辑**无法找回** |
| `git reset --soft` 或 `--mixed <target>`（`--mixed` 是默认） | 重新划分未共享的本地提交，如把两个合成一个；改动留在暂存区或工作区 |
| `git reset --hard <target>` | 连同改动一起丢弃：受跟踪文件的改动被丢弃，可能覆盖同名的未跟踪文件，目标中没有的受跟踪文件被删除；先确认工作区内容可以丢弃 |
| `git revert -m 1 <merge-commit>` | 撤销已共享的合并提交；`-m` 指定以哪个父提交为主线；先检查反向差异，以及它对之后再次合并同一分支的影响 |
| `git reflog`，再 `git branch recovery/report-scope <commit-id>` | 分支被误移时找回原提交；reflog 只是本地记录，会过期，不同步到远端 |

撤销共享历史用 revert，不要把远端分支强制指回旧位置：别人可能已经基于那些提交工作了。

找回误移的提交后，先 `git show --stat recovery/report-scope` 检查这份快照，再决定是否推送。三个命令的分工可以这样记：reset 移动当前分支（并可重置暂存区和工作区），restore 恢复文件内容，revert 新增反向提交。

### 提交之后：交给构建，Git 管不到的部分

修复提交为构建系统提供了固定输入，但它还不是部署产物。之后要由 CI 用这个提交构建镜像，记录镜像摘要，验证并晋级那一份镜像。若仓库要求通过 PR 和状态检查后再发布，这些检查就是晋级条件。

Git 命令也只改变工作区、暂存区、提交和引用。`git revert` 撤回的是源码，不会撤销已执行的数据库迁移、已发布的镜像或其他生产副作用；这些要靠发布侧的回退和兼容设计处理。

下一章[源码怎样变成可运行、可追溯的容器镜像？](#55.%20%E6%BA%90%E7%A0%81%E6%80%8E%E6%A0%B7%E5%8F%98%E6%88%90%E5%8F%AF%E8%BF%90%E8%A1%8C%E3%80%81%E5%8F%AF%E8%BF%BD%E6%BA%AF%E7%9A%84%E5%AE%B9%E5%99%A8%E9%95%9C%E5%83%8F%EF%BC%9F)讲怎样从这个提交构建出可追溯的镜像；本主线把修复版本的镜像摘要记作 `d-new`。镜像怎样按摘要晋级见[已验证的产物怎样原样晋级到生产？](#57.%20%E5%B7%B2%E9%AA%8C%E8%AF%81%E7%9A%84%E4%BA%A7%E7%89%A9%E6%80%8E%E6%A0%B7%E5%8E%9F%E6%A0%B7%E6%99%8B%E7%BA%A7%E5%88%B0%E7%94%9F%E4%BA%A7%EF%BC%9F)，发布后能撤回什么见[新版本怎样逐步放量，出问题时能撤回什么？](#60.%20%E6%96%B0%E7%89%88%E6%9C%AC%E6%80%8E%E6%A0%B7%E9%80%90%E6%AD%A5%E6%94%BE%E9%87%8F%EF%BC%8C%E5%87%BA%E9%97%AE%E9%A2%98%E6%97%B6%E8%83%BD%E6%92%A4%E5%9B%9E%E4%BB%80%E4%B9%88%EF%BC%9F)。

> [!info]- 来源
> - **工作区、暂存区与提交的差异；`--check` 检查空白错误与冲突标记**（“一次改动停在哪一层”“被测快照必须等于提交快照”“只把这次修复放进提交”）：Git 手册 [git-status](https://git-scm.com/docs/git-status)、[git-diff](https://git-scm.com/docs/git-diff)、[git-add](https://git-scm.com/docs/git-add)、[git-commit](https://git-scm.com/docs/git-commit)、[git-worktree](https://git-scm.com/docs/git-worktree)，核对于 2026-11-06。
> - **fetch 与 pull、三点与两点区间、merge 快进与 `--no-ff`、`merge --abort` 的限制**（“整合前先看清两边”“merge 还是 rebase”“冲突按语义不变量解决”）：Git 手册 [git-fetch](https://git-scm.com/docs/git-fetch)、[git-pull](https://git-scm.com/docs/git-pull)、[git-log](https://git-scm.com/docs/git-log)、[git-merge](https://git-scm.com/docs/git-merge)，核对于 2026-11-06。
> - **rebase 重放提交、冲突时 ours/theirs 对调**（“冲突按语义不变量解决”）：Git 手册 [git-rebase](https://git-scm.com/docs/git-rebase)，“the side reported as ours is the so-far rebased series … and theirs is the working branch”；冲突标记的形式与 rebase 后提交 ID 改变为本地 Git 2.56.1 演示结果（文中 ID 为示意值），2026-11-25。
> - **stash 的范围与 `--index`、cherry-pick 创建新提交**（“临时搁置与跨分支带修复”）：Git 手册 [git-stash](https://git-scm.com/docs/git-stash)、[git-cherry-pick](https://git-scm.com/docs/git-cherry-pick)，核对于 2026-11-06。
> - **restore、reset 三种模式、revert 与 `-m`、reflog**（“按变化所在层恢复”）：Git 手册 [git-restore](https://git-scm.com/docs/git-restore)、[git-reset](https://git-scm.com/docs/git-reset)、[git-revert](https://git-scm.com/docs/git-revert)、[git-reflog](https://git-scm.com/docs/git-reflog)，核对于 2026-11-06，`--hard` 的措辞按本地 Git 2.56.1 手册；`restore`/`switch` 需要 Git 2.23 及以上。
## 55. 源码怎样变成可运行、可追溯的容器镜像？

[Git 章](#54.%20Git%20%E6%80%8E%E6%A0%B7%E8%AE%B0%E5%BD%95%E4%B8%80%E6%AC%A1%E6%94%B9%E5%8A%A8%EF%BC%8C%E5%87%BA%E9%94%99%E6%97%B6%E5%8F%88%E6%80%8E%E6%A0%B7%E6%8C%89%E5%B1%82%E6%92%A4%E5%9B%9E%EF%BC%9F)交来要由 CI 验证和构建的提交 `c4f2a91`。修复在 `src/reports.py`，测试在 `tests/test_report_scope.py`。现在要把运行所需的代码和依赖打包，再核验 registry (镜像仓库) 实际收到了哪份包。

交给后续环境的是完整引用 `registry.example.com/team/report-api@sha256:…` 和构建记录。下文用 `d-new` 简写新镜像的摘要，用 `d-old` 指仍带着跨账户缺陷的稳定版摘要。记住这两个名字，后面会用它们把测试、部署和用户请求归到对应版本。

### 镜像、容器和摘要各是什么

报表服务的 API 和异步 worker 从同一份源码构建，运行时却是两个不同的进程。要说清它们共享什么、各自拥有什么，先区分几个对象：

- **container image (容器镜像)** 把程序和依赖打包在只读文件层里。默认启动命令、工作目录、运行用户写在镜像配置里，某个环境的数据库密码则由运行环境提供。
- **container (容器)**：运行时在镜像之上叠加这个容器独有的可写层，再加上进程命令和运行配置。删除容器，可写层里的改动随之丢失；要跨容器保留的数据（例如数据库文件）写进 volume (数据卷)。
- **image digest (镜像摘要)**，如 `sha256:…`，标识具体内容。清单摘要固定一个平台的镜像，索引摘要固定索引及其引用的各平台清单。
- **tag (标签)**，如 `report-api:c4f2a91`，是可重新指向其他内容的名字。

下图以多平台报表镜像为例，展示固定索引摘要后，运行环境怎样选中目标平台的清单。图中展开 `linux/amd64` 的清单，追踪它如何通过摘要找到镜像配置和有序的文件层。

![可变 tag 指向镜像索引；固定索引摘要后按平台选择清单，清单以摘要引用配置和有序的镜像层](../../engineering-foundations/practice/resources/oci-image-digest-references.svg)

所以 API 与 worker 可以用同一个摘要启动，只换启动命令；它们共享镜像内容，各自有自己的可写层、进程和身份。

### 构建上下文和层缓存决定构建读到什么

一次 build (构建) 从 build context (构建上下文) 开始。`docker buildx build .` 让 builder (构建器) 从当前目录的上下文读取本地文件，`COPY` 用的就是这些输入。要把修复带进镜像，先从 `c4f2a91` 干净检出，再确认 `src/reports.py` 在构建上下文里。开发环境中覆盖过的同名文件会随上下文交给构建器，哪怕命令仍使用 `c4f2a91` 作为 tag。

发送之前，`.dockerignore` 按相对构建根目录的路径模式排除文件。它和 Git 的忽略规则互不替代，也不能把上下文之外的文件加进来。只写 `*.log` 只匹配根目录；`**` 可以匹配任意层目录（包括零层），所以 `**/*.log` 覆盖整个上下文。至少要排除版本库、虚拟环境、缓存、本机日志、真实 `.env` 和密钥文件：

~~~text
**/.git
**/.venv
**/__pycache__
**/*.py[cod]
**/*.log
**/.env
**/.env.*
**/secrets
~~~

把全部源码一次复制进镜像，再安装依赖，写法很直接。但只改 `src/reports.py` 也会换掉 `COPY` 的输入，通常会让后面的依赖安装重新执行。BuildKit 按指令和输入复用 build cache (构建缓存)。先复制 `requirements.lock` 并安装依赖，再复制源码，就可以在基础镜像和依赖输入保持一致时接着使用已有的依赖层。若安装本就依赖整棵源码，直接复制更合适。

缓存命中不说明依赖仍是最新的，也不让构建自动可复现。基础镜像 tag、依赖索引或下载内容、目标平台和构建工具都可能变化，同一份源码分别重建，仍可能得到内容不同的镜像。这一点决定了下一章的做法：各环境晋级同一次构建的摘要，而不是各自重建。

### 一份可审计的 Python 多阶段 Dockerfile

只安装可直接运行的 wheel 时，一个构建阶段也能完成打包。若安装要编译原生扩展，沿用单阶段做法会把编译器、头文件乃至构建缓存带进运行镜像。若它们已经写入前一层，后面再删文件也不会把字节从旧层移除。multi-stage build (多阶段构建) 让安装在独立阶段完成，运行镜像只复制需要的产物。构建者要明确复制哪些文件以及运行时还依赖哪些共享库。

下面的 Dockerfile 把 `deps` 阶段装到 `/install` 的依赖复制到运行阶段的 `/usr/local`。示例约定 `app.main` 从 `src.reports` 使用读取逻辑，所以运行阶段还要复制 `app/` 和 `src/` 两个目录。示例用 tag 便于阅读，生产构建应在每个 `FROM` 使用审核过的基础镜像摘要。

~~~dockerfile
# syntax=docker/dockerfile:1
FROM python:3.15-slim AS deps
WORKDIR /build
COPY requirements.lock .
RUN --mount=type=cache,target=/root/.cache/pip \
    python -m pip install --prefix=/install --require-hashes -r requirements.lock

FROM python:3.15-slim AS runtime
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
COPY --from=deps /install /usr/local
COPY --chown=10001:10001 app ./app
COPY --chown=10001:10001 src ./src
USER 10001:10001
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8080"]
~~~

逐项看它为什么这样写：

- **基础镜像固定到摘要。** 单平台构建固定该平台的 manifest digest (清单摘要)；多平台构建可以固定已核验的 index digest (索引摘要)，由每个 stage (构建阶段) 按目标架构从中选出对应平台的清单。
- **依赖逐项校验。** `requirements.lock` 列出直接和传递依赖的精确版本与 SHA-256，`pip --require-hashes` 逐项校验下载内容。但锁文件只管运行时依赖：若某个包没有适用的 wheel (预构建安装包)、要从源码编译，pip 会为它另建一个隔离的构建环境，其中的 build backend (构建后端) 和 build-time dependencies (构建依赖) 不受这份锁文件约束，要另外审核和控制；编译器和头文件也只该出现在构建阶段。
- **多阶段与权限。** `COPY --from=deps` 只把安装好的依赖带进运行阶段，运行阶段只保留需要的共享库；非 root 的 `USER` 降低应用进程的权限。应用若要写文件，输出目录应放在受控的挂载点，而不是指望容器可写层在替换容器后还在。
- **监听地址。** Uvicorn 在容器内监听 `0.0.0.0:8080`，容器的网络接口才能收到映射进来的流量。若应用只绑定容器内的 `127.0.0.1`，宿主机的端口映射替它改不了监听地址，外部流量进不来。宿主机一侧发布到哪个地址是另一回事，见 [Compose 支线](#56.%20%E7%94%A8%20Compose%20%E5%9C%A8%E6%9C%AC%E5%9C%B0%E8%B5%B7%E4%B8%80%E5%A5%97%E6%9C%8D%E5%8A%A1%E6%97%B6%EF%BC%8C%E7%BD%91%E7%BB%9C%E3%80%81%E5%81%A5%E5%BA%B7%E6%A3%80%E6%9F%A5%E3%80%81%E5%AF%86%E9%92%A5%E5%92%8C%E6%95%B0%E6%8D%AE%E5%90%84%E6%80%8E%E6%A0%B7%E9%85%8D%EF%BC%9F)。

> [!info] 版本说明
> 示例用官方 `python:3.15-slim`（Python 3.15.2，核对于 2026-11-12）。前面的 SQLite 测试是在本地 Python 3.11 下验证契约，交付时还要在选用的运行环境里检查框架、依赖和原生扩展。

#### 启动命令由谁决定

`RUN` 在构建时执行，结果留在层里供后续构建步骤使用。容器启动时，`ENTRYPOINT` 与 `CMD` 决定实际运行的命令。本例在没有 `ENTRYPOINT` 的镜像里把 Uvicorn 写成 exec form (JSON 数组形式) 的 `CMD`，所以不经 shell 包装，Uvicorn 直接是容器的 PID 1 (首个进程)。平台怎样对它发停止信号，见[生产运行时章](#%E5%81%9C%E6%AD%A2%E6%97%B6%E5%90%84%E8%A7%92%E8%89%B2%E6%80%8E%E6%A0%B7%E5%85%B3%E9%97%A8)。

worker 复用同一镜像时只替换启动命令。Docker Compose 的覆盖规则是：

- `command` 替换镜像的 `CMD`。若镜像定义了 exec form 的 `ENTRYPOINT`，`command` 作为参数追加给它，不改写 `ENTRYPOINT`。
- Compose 的 `entrypoint` 有非 `null` 的值时，会覆盖镜像入口并忽略镜像默认的 `CMD`。空列表或空字符串也属于覆盖，表示清空入口。

本例镜像没有 `ENTRYPOINT`，所以 worker 写 `command: ["python", "-m", "app.worker"]` 就完整替换了默认的 Uvicorn 命令。

### 构建期凭据只在一条 RUN 里出现

公开依赖可以直接下载。若私有依赖需要认证，沿用普通构建参数或把配置文件复制进上下文，可能把凭据留进构建记录或镜像。BuildKit secret mount (构建密钥挂载) 保留原来的安装命令，只在指定的 `RUN` 提供凭据文件。流水线要多管理一个临时输入，并核对安装命令不会把它留在别处。

~~~dockerfile
RUN --mount=type=secret,id=pip_config,target=/etc/pip.conf \
    python -m pip install --prefix=/install --require-hashes -r requirements.lock
~~~

调用构建时传 `--secret id=pip_config,src=/安全路径/pip.conf`。挂载本身不会把凭据写进镜像层。但 `RUN` 里的命令仍可能把它复制进产物、打印到日志或发到网络，所以 builder 和依赖源也必须可信，verbose 日志不能打印认证配置。不要把 token 放进 `ARG`、`ENV`、被 `COPY` 的文件或命令行参数：这些都会留在层、镜像配置或构建记录里。

### 本地 --load 与 CI --push 是两次输出

开发者可以先用 `--load` 把构建结果载入本机 image store (镜像存储)，方便启动容器检查。交付从 CI 干净检出后用 `--push` 的那次构建开始。图中两条路径都读各自的构建摘要，右侧再用完整的仓库名和摘要读回 registry 清单，确认仓库实际收到了这份内容。

![同一受控提交分别进入本地 --load 检查和 CI --push 发布；两条路径各自产生摘要，只有 registry 路径经 imagetools inspect 核验后才交给运行环境。](../../engineering-foundations/practice/resources/docker-build-and-image.svg)

两段脚本结构相同，假设运行环境有 Bash、Docker Buildx 和 `jq`，当前目录是已确认干净的 `c4f2a91` 源码根：

- `mktemp` 为本次构建新建一个 metadata file (元数据文件)，避免构建失败后误读上一次的摘要；`set -euo pipefail` 让 buildx 一失败整串命令就停止。
- `jq -e` 要求本次文件里有格式正确的 `containerimage.digest`，缺字段或格式不对就失败。
- 本地路径接着用 `docker image inspect` 和 `history` 看本机镜像的配置与层；CI 路径则用 `imagetools inspect` 按摘要从 registry 读回实际清单，确认远端确实有这份内容。

> [!example]- 本地构建：读取本次 metadata，再 inspect 与 history
>
> ~~~bash
> set -euo pipefail
> metadata_file="$(mktemp "${TMPDIR:-/tmp}/report-api-build.XXXXXX")"
> trap 'rm -f "$metadata_file"' EXIT
>
> docker buildx build \
>   --load \
>   --metadata-file "$metadata_file" \
>   --tag report-api:c4f2a91 \
>   .
> digest="$(
>   jq -er '
>     ."containerimage.digest"
>     | select(type == "string" and test("^sha256:[0-9a-f]{64}$"))
>   ' "$metadata_file"
> )"
> printf 'Local build digest: %s\n' "$digest"
> docker image inspect report-api:c4f2a91
> docker image history report-api:c4f2a91
> ~~~

> [!example]- CI 发布：核验 registry 摘要后交给运行环境
>
> ~~~bash
> set -euo pipefail
> metadata_file="$(mktemp "${TMPDIR:-/tmp}/report-api-push.XXXXXX")"
> trap 'rm -f "$metadata_file"' EXIT
>
> docker buildx build \
>   --push \
>   --metadata-file "$metadata_file" \
>   --tag registry.example.com/team/report-api:c4f2a91 \
>   .
> digest="$(
>   jq -er '
>     ."containerimage.digest"
>     | select(type == "string" and test("^sha256:[0-9a-f]{64}$"))
>   ' "$metadata_file"
> )"
> registry_ref="registry.example.com/team/report-api@$digest"
> docker buildx imagetools inspect "$registry_ref"
> printf 'REPORT_IMAGE=%s\n' "$registry_ref"
> ~~~
>
> 这段命令会真实地向 registry 发布镜像；registry 地址、tag 和提交都是示意值。

CI 从本次构建的元数据读取 `d-new`。通过 `imagetools inspect` 核验后，把仓库地址与摘要拼成完整引用，以 `REPORT_IMAGE` 交给运行环境。本地 tag `report-api:c4f2a91` 方便人查找镜像，实际检出的源码由构建记录确认。

> [!info]- 实例：本机能否载入多平台镜像（Docker Buildx，核对于 2026-11-12）
> `--load` 是 `--output=type=docker` 的 CLI 简写。只验收本机的一个平台时，直接载入该平台镜像就够了。classic image store (经典镜像存储) 可以保存单平台镜像，但不能存 image index 或 manifest list (清单列表)。要在本机保留多个平台的完整索引，可用 containerd image store。切换存储后，原存储里的镜像和容器要切回才能看到。Docker Engine 29.0 起新安装默认用 containerd image store，Docker Desktop 也默认用它。当前 Buildx 探测到目标 Engine 支持 OCI importer 时会改走能导入多平台镜像的路径，否则多平台的 docker 导出会报错。

### 摘要标识内容，不证明来源

registry 摘要固定了镜像清单（或多平台 index）的内容：谁拿着 `d-new` 去拉取，得到的都是同一份内容。它回答不了“这份内容由哪个源码提交、用什么依赖构建”。CI 若检出错了提交、用了被篡改的依赖，产物照样有一个合法的摘要。

同一条受控流程内，可以按摘要查构建记录，找到确切提交 `c4f2a91`、锁文件、基础镜像摘要、构建器、平台、参数和检查结果。若验收方拿到镜像却查不到内部记录，发布方可附上 provenance attestation (构建来源证明)，把来源声明绑定到产物摘要。验收方仍要核对摘要，以及证明是否来自受信的构建方。单独生成一份未验证来源的证明，无法建立这层信任。

多平台构建还多一层：index digest 只证明它包含哪些平台子清单，不证明每个平台的子镜像都运行过；index 里还可能挂着 provenance 等不能运行的附件，不能把任意子项当成可启动的平台镜像。哪个子摘要算验收过，在[下一章](#57.%20%E5%B7%B2%E9%AA%8C%E8%AF%81%E7%9A%84%E4%BA%A7%E7%89%A9%E6%80%8E%E6%A0%B7%E5%8E%9F%E6%A0%B7%E6%99%8B%E7%BA%A7%E5%88%B0%E7%94%9F%E4%BA%A7%EF%BC%9F)处理。

### 观察命令各能证明什么

排查时先分清看的是本机镜像、本机容器，还是 registry：

| 命令 | 看的对象 | 能回答 | 不能单独证明 |
|---|---|---|---|
| `docker image ls` | 本机镜像与 tag | 镜像是否已载入、本机有哪些名字 | 有容器在运行，或 registry 有同一内容 |
| `docker image inspect report-api:c4f2a91` | 本机镜像配置 | 平台、启动命令、环境、image ID（配置对象的标识）与已知的 RepoDigests | registry 当前的发布状态，或来源可信 |
| `docker image history report-api:c4f2a91` | 本机镜像的层记录 | 哪些构建步骤留下了层 | 完整的文件审计，或密钥从未进入层 |
| `docker ps -a` | 本机容器（含已停止的） | 容器在运行、已退出还是已停止 | 应用业务健康 |
| `docker buildx imagetools inspect <ref>@sha256:…` | registry 中的清单 | 远端确有这份内容，index 含哪些子项 | 内容来自哪个提交 |

`docker run -d` 的 detached mode (分离运行模式) 只让命令在后台返回，它不是进程监督器，也不替你配置健康检查、重启策略和告警。

容器的生命周期命令可以按对象理解。下面换一个与报表服务无关的 Redis 缓存容器，因为它最能单独展示每条命令动了什么：

- `docker pull redis:7` 把可变 tag 拉到本机；要固定版本，就用 registry 摘要。
- `docker run --name cache -d redis:7` 从镜像创建并启动一个新容器。
- `docker stop cache` 向容器主进程发送配置的停止信号，宽限期过后再强制终止；`docker start cache` 重新启动同一个容器和它原来的可写层，不会从新版镜像重建。
- `docker rm cache` 移除已停止的容器。`docker rm -f cache` 直接对运行中容器的主进程发 `SIGKILL` 再移除，没有 `stop` 的宽限期：在途工作可能被打断，可写层也随之丢失。卷是否还在，取决于卷的类型和删除方式。
- `docker image rm redis:7` 移除这个本地镜像引用；其他标签或仍在用它的容器可能让这些层继续保留。

手动发布时，`docker login registry.example.com` 登录并在本机存储凭据，`docker tag` 给本地内容加上仓库名和标签，`docker push` 才写入 registry。生产发布应由受控的 CI 身份完成，记录 registry 返回的摘要并按摘要部署，不把可变 tag 当作验收结果。

### 交给下一步的是什么

本章结束时手上有两样东西：经 registry 核验的 `d-new` 引用，以及一份把它和 `c4f2a91`、依赖、构建器、平台连起来的构建记录。想在本机用 Compose 把 API、worker 和数据库一起跑起来，看[本地服务栈支线](#56.%20%E7%94%A8%20Compose%20%E5%9C%A8%E6%9C%AC%E5%9C%B0%E8%B5%B7%E4%B8%80%E5%A5%97%E6%9C%8D%E5%8A%A1%E6%97%B6%EF%BC%8C%E7%BD%91%E7%BB%9C%E3%80%81%E5%81%A5%E5%BA%B7%E6%A3%80%E6%9F%A5%E3%80%81%E5%AF%86%E9%92%A5%E5%92%8C%E6%95%B0%E6%8D%AE%E5%90%84%E6%80%8E%E6%A0%B7%E9%85%8D%EF%BC%9F)。要让这同一个摘要原样经过预发布、获批进入生产，问题就变成：哪些状态要分别通过，谁对哪一步负责？这是[一次构建、按摘要晋级](#57.%20%E5%B7%B2%E9%AA%8C%E8%AF%81%E7%9A%84%E4%BA%A7%E7%89%A9%E6%80%8E%E6%A0%B7%E5%8E%9F%E6%A0%B7%E6%99%8B%E7%BA%A7%E5%88%B0%E7%94%9F%E4%BA%A7%EF%BC%9F)的内容。

> [!info]- 来源
> - **镜像、容器、可写层与 Dockerfile 指令**（“镜像、容器和摘要各是什么”“启动命令由谁决定”）：Docker Docs，[What is an image?](https://docs.docker.com/get-started/docker-concepts/the-basics/what-is-an-image/)、[What is a container?](https://docs.docker.com/get-started/docker-concepts/the-basics/what-is-a-container/)、[Dockerfile reference](https://docs.docker.com/reference/dockerfile/)（`RUN`/`CMD`/`ENTRYPOINT`、exec 与 shell form、`USER`）、[Multi-stage builds](https://docs.docker.com/get-started/docker-concepts/building-images/multi-stage-builds/)，核对于 2026-11-12。
> - **构建上下文、`.dockerignore` 与缓存**（“构建上下文和层缓存决定构建读到什么”）：Docker Docs，[Build context](https://docs.docker.com/build/concepts/context/)（§.dockerignore files：`**` 匹配任意层目录，包括零层）、[Building best practices](https://docs.docker.com/build/building/best-practices/)、[Optimize cache usage](https://docs.docker.com/build/cache/optimize/)，核对于 2026-11-12。
> - **构建期密钥**（“构建期凭据只在一条 RUN 里出现”）：Docker Docs，[Build secrets](https://docs.docker.com/build/building/secrets/)，核对于 2026-11-12；secret mount 不进镜像层，不应把密钥放进 `ARG`/`ENV`。
> - **Python 依赖校验与源码包构建环境**（Dockerfile 一节）：pip，[Secure installs](https://pip.pypa.io/en/stable/topics/secure-installs/)、[`pip install --require-hashes`](https://pip.pypa.io/en/stable/cli/pip_install/#cmdoption-require-hashes)、[Build system interface](https://pip.pypa.io/en/stable/reference/build-system/)，核对于 2026-11-12；哈希模式要求锁定直接与传递依赖，源码包的隔离构建环境另有构建依赖。
> - **Python 版本**（版本说明 callout）：[Python 3.15.2 release](https://www.python.org/downloads/release/python-3152/)、Docker Hub [python `slim` 镜像](https://hub.docker.com/layers/library/python/slim/)，核对于 2026-11-12。
> - **Compose `command`/`entrypoint` 覆盖**（“启动命令由谁决定”）。Compose Specification，[command](https://github.com/compose-spec/compose-spec/blob/main/spec.md#command) 与 [entrypoint](https://github.com/compose-spec/compose-spec/blob/main/spec.md#entrypoint)，包括 `null` 与空值的区别。
> - **`--load`/`--push`、metadata、registry 核验与 image store**（“本地 --load 与 CI --push 是两次输出”及多平台 callout）：Docker Docs，[`docker buildx build`](https://docs.docker.com/reference/cli/docker/buildx/build/)、[`imagetools inspect`](https://docs.docker.com/reference/cli/docker/buildx/imagetools/inspect/)、[Docker Engine containerd image store](https://docs.docker.com/engine/storage/containerd)、[Docker Desktop containerd image store](https://docs.docker.com/desktop/features/containerd/)、[Multi-platform builds](https://docs.docker.com/build/building/multi-platform/)（Engine 29.0+ 默认 image store），核对于 2026-11-12；OCI importer 分支见 [Buildx v0.39.0 `build/opt.go`](https://github.com/docker/buildx/blob/v0.39.0/build/opt.go#L494-L538)。
> - **清单引用配置与层，索引引用平台清单**（“镜像、容器和摘要各是什么”）。OCI Image Specification 1.1.1，[Image Manifest](https://github.com/opencontainers/image-spec/blob/v1.1.1/manifest.md#image-manifest-property-descriptions)、[Image Index](https://github.com/opencontainers/image-spec/blob/v1.1.1/image-index.md#image-index-property-descriptions)。
> - **摘要、索引附件与来源证明**（“摘要标识内容，不证明来源”）：Docker Docs，[Image digests](https://docs.docker.com/dhi/explore/security-concepts/digests/)、[Build attestations](https://docs.docker.com/build/metadata/attestations/)、[SLSA provenance attestations](https://docs.docker.com/build/metadata/attestations/slsa-provenance/)，核对于 2026-11-12；摘要标识内容，提交与产物的联系需要额外的来源证据。
> - **观察与生命周期命令**（“观察命令各能证明什么”）：Docker CLI reference，[docker run](https://docs.docker.com/reference/cli/docker/container/run/)、[docker stop](https://docs.docker.com/reference/cli/docker/container/stop/)、[`docker rm --force`](https://docs.docker.com/reference/cli/docker/container/rm/#force)、[docker image rm](https://docs.docker.com/reference/cli/docker/image/rm/)、[docker image history](https://docs.docker.com/reference/cli/docker/image/history/)、[docker login](https://docs.docker.com/reference/cli/docker/login/)、[docker tag](https://docs.docker.com/reference/cli/docker/image/tag/)、[docker push](https://docs.docker.com/reference/cli/docker/image/push/)，核对于 2026-11-12；强制移除运行中容器发送 `SIGKILL`，没有 `stop` 的宽限期。
## 56. 用 Compose 在本地起一套服务时，网络、健康检查、密钥和数据各怎样配？

[镜像章](#55.%20%E6%BA%90%E7%A0%81%E6%80%8E%E6%A0%B7%E5%8F%98%E6%88%90%E5%8F%AF%E8%BF%90%E8%A1%8C%E3%80%81%E5%8F%AF%E8%BF%BD%E6%BA%AF%E7%9A%84%E5%AE%B9%E5%99%A8%E9%95%9C%E5%83%8F%EF%BC%9F)交来经 registry 核验的完整镜像引用 `REPORT_IMAGE`，其中的摘要是 `d-new`。本支线用 Docker Compose 在开发机上装配 API、worker 和 PostgreSQL。目标是从浏览器找到 API，从两个应用进程找到数据库，并让应用以自己的账号连接到已完成初始化的数据库。替换数据库容器后，还要能找回原有数据。

这里演示的是服务之间的网络和数据库装配。要运行完整的导出旅程，还需接入消息代理和结果存储。生产入口和运行身份由[生产运行时章](#58.%20%E6%9C%8D%E5%8A%A1%E8%AF%A5%E8%B7%91%E5%9C%A8%E5%93%AA%E7%A7%8D%E8%BF%90%E8%A1%8C%E6%97%B6%E4%B8%8A%EF%BC%8C%E5%B9%B3%E5%8F%B0%E6%80%8E%E6%A0%B7%E5%90%AF%E5%8A%A8%E3%80%81%E6%8E%A2%E6%B5%8B%E5%92%8C%E5%81%9C%E6%AD%A2%E5%AE%83%EF%BC%9F)处理。

### 一份 Compose 配置

只有一个容器时，用一条 `docker run` 指定端口和命令就够了。API、worker 和数据库一起运行时，分别启动容易少挂一个卷、漏配一个网络，或者让 worker 在数据库就绪前启动。Compose 把这些选择放进一份可重复运行的配置，仍复用普通镜像和 Docker 网络。团队要维护这份配置及引导步骤。

下面的 Compose Specification (Compose 规范) 片段让 API 与 worker 共用同一个镜像引用，只替换 worker 的启动命令（覆盖规则见镜像章的[启动命令由谁决定](#%E5%90%AF%E5%8A%A8%E5%91%BD%E4%BB%A4%E7%94%B1%E8%B0%81%E5%86%B3%E5%AE%9A)）。`REPORT_IMAGE` 由外部传入，应是 CI `--push` 后核验过的完整 `registry.example.com/team/report-api@sha256:…`，而不是本地 `--load` 的摘要。`${REPORT_IMAGE:?…}` 只拒绝空值，不检查它是不是摘要引用。

只做本机开发时，也可以把 `image` 设成本地已载入的 `report-api:c4f2a91` 并加 `pull_policy: never`，或改用 `build: .` 从当前目录重建。这两种配置都不能当作 registry 发布的证据。

读配置时，先看 `api` 怎样把端口交给本机浏览器，再看 `api` 和 `worker` 怎样通过 `db` 连到同一数据库。密码、初始化和保留数据的配置都围绕这条连接展开。

> [!example]- Compose 配置：共享镜像、区分管理与应用凭据、挂载命名卷
>
> ~~~yaml
> services:
>   api:
>     image: "${REPORT_IMAGE:?set REPORT_IMAGE to an immutable image digest}"
>     ports:
>       - "127.0.0.1:8080:8080"
>     environment:
>       DATABASE_HOST: db
>       DATABASE_NAME: reports
>       DATABASE_USER: report_app
>       DATABASE_PASSWORD_FILE: /run/secrets/app_db_password
>     secrets:
>       - app_db_password
>     depends_on:
>       db:
>         condition: service_healthy
>
>   worker:
>     image: "${REPORT_IMAGE:?set REPORT_IMAGE to an immutable image digest}"
>     command: ["python", "-m", "app.worker"]
>     environment:
>       DATABASE_HOST: db
>       DATABASE_NAME: reports
>       DATABASE_USER: report_app
>       DATABASE_PASSWORD_FILE: /run/secrets/app_db_password
>     secrets:
>       - app_db_password
>     depends_on:
>       db:
>         condition: service_healthy
>
>   db:
>     image: postgres:18
>     environment:
>       POSTGRES_DB: reports
>       POSTGRES_PASSWORD_FILE: /run/secrets/db_admin_password
>     secrets:
>       - db_admin_password
>     volumes:
>       - report-data:/var/lib/postgresql
>     healthcheck:
>       test:
>         - CMD-SHELL
>         - >-
>           pg_isready -h 127.0.0.1 -p 5432
>           -U "$${POSTGRES_USER:-postgres}"
>           -d "$${POSTGRES_DB:-postgres}"
>       interval: 5s
>       timeout: 3s
>       retries: 5
>
> secrets:
>   app_db_password:
>     file: ./secrets/app_db_password.txt
>   db_admin_password:
>     file: ./secrets/db_admin_password.txt
>
> volumes:
>   report-data:
> ~~~

### 服务网络、端口发布与监听地址

沿图从浏览器到 API 时会经过宿主机端口。API 和 worker 各自连数据库时，整段连接都在项目网络内。

![本地 Compose 默认 bridge/NAT 拓扑：浏览器经宿主机 127.0.0.1:8080 进入 API；API 与 worker 运行同一摘要，经 db:5432 连接 PostgreSQL，数据库文件在命名卷里。](../../engineering-foundations/practice/resources/docker-compose-runtime-topology.svg)

Compose 为项目自动创建一个 default bridge network (默认桥接网络)，服务之间用 service name (服务名) 互相发现。API 和 worker 都连 `db:5432`，那是数据库容器内的端口，不需要映射到宿主机。不要保存容器 IP：Compose 重建服务时会分配新 IP，服务名不变；已有连接会断开，客户端要重新解析并连接。

只有需要从宿主机进入的 API 映射了宿主机端口。这里有两个独立的地址：

- **容器内监听地址**：API 进程监听 `0.0.0.0:8080`，映射进来的流量才能到达它（见镜像章的 Dockerfile 一节）。
- **宿主机发布地址**：`127.0.0.1:8080:8080` 只把宿主机回环地址映射到容器端口。省略宿主机 IP 时默认绑定宿主机所有接口，应视作对其他可路由主机开放。

端口映射只建立转发关系，不证明 API 健康；服务名可达也不代表数据库身份验证通过，更不代替应用认证和账户授权。

> [!info] 实例：localhost 发布的边界与 Engine 版本有关（核对于 2026-11-12）
> 从 Docker Engine 28.0.0 起，在默认 bridge/NAT 路径上发布到 localhost 的端口，预期只能从 Docker 主机本身访问；更早的版本存在例外，同一二层网络中的其他主机可能访问到这些端口。特殊 network mode (网络模式)、direct routing (直接路由) 以及宿主机路由和防火墙仍可能改变这个边界，要按实际 Engine 版本和网络设置核实。

### 健康检查、启动依赖与引导迁移

数据库容器已启动、数据库接受连接、应用账户能读到所需表，是三个先后达到的状态。仅用 `depends_on` 的短写法，Compose 在第一步就会继续启动应用。若应用自己会有界重试建连，可以保留这种简单配置。本例用 `condition: service_healthy` 等到第二步，第三步由后面的引导任务负责。

这个等待发生在 Compose 启动依赖方时，运行期间的断线和重连由应用自己处理。`pg_isready` 中的 `-U` 和 `-d` 是发起连接时提供的信息，探测结果只表明服务器接受连接。应用账户和表是否可用，要在引导后用应用自己的连接验证。

健康检查显式用 `-h 127.0.0.1 -p 5432` 探测正式的 TCP 端口。省略 `-h` 时，Unix socket 探测可能先命中官方镜像初始化期间为本地脚本启动的临时服务器。配置里的 `$$` 把变量展开留给容器内的 shell，这样 `POSTGRES_DB` 取的是容器中配置的 `reports`。

所以一个新建空卷的本地栈要分三步启动：

1. 确认 `REPORT_IMAGE` 是本次 push 后核验过的引用，然后 `docker compose up -d db` 单独启动数据库。`POSTGRES_DB: reports` 让官方镜像在初始化空数据目录时创建 `reports` 库；默认管理用户是高权限的 `postgres`，不要把 `POSTGRES_USER` 改成应用账号 `report_app`。
2. 等 TCP 健康检查通过，再执行项目单独提供的 bootstrap/migration (引导与迁移) 任务。任务获得授权后读取两份凭据，创建 `report_app`，授予应用所需的权限并完成 schema migration (结构迁移)。
3. 引导成功后，再 `docker compose up -d api worker`。此时两个进程才有可以登录的 `report_app` 和能访问的表。

已有的卷不会因为环境变量改了就自动补建数据库或修改凭据，启动服务前要核对它的实际状态。

### 本地 secret 与数据库初始化凭据

Compose 的 `secrets` 把凭据文件显式挂给获准的服务，容器内出现在 `/run/secrets/<名字>`。本例的两份 secret 用途不同：

- 在上述 Compose 配置中，`db_admin_password` 挂到数据库容器，供官方镜像初始化管理员。单独运行的引导任务通过自己的授权读取它。
- `app_db_password` 是独立的最小权限应用账号密码，交给 API 和 worker；应用代码要自己读取 `DATABASE_PASSWORD_FILE` 指向的文件。

本地 `file:` secret 通过 bind mount (绑定挂载) 提供（本例以 Linux 容器为前提），`uid`、`gid`、`mode` 覆盖会被忽略；要靠宿主机文件权限保证容器里的 `USER 10001` 能读到它。

`POSTGRES_PASSWORD_FILE` 只在空数据目录首次初始化时设置管理员密码。之后改宿主机上的 secret 文件，不会修改数据库里已有的密码。轮换要先在数据库里更新账号，再让应用切换到匹配的 secret。本地 secret 方便开发，但不等于加密的生产 secret store (密钥存储服务)；`secrets/` 目录不要进版本控制。

### 卷类型决定数据能活多久

容器可写层随容器删除而丢失。这里在 PostgreSQL 容器的 `/var/lib/postgresql` 挂上 `report-data`，使 PostgreSQL 18 写到其子目录的数据也进这个卷。替换容器后重新挂载同一个命名卷，数据库便能看到原有文件。其他挂载方式的寿命如下。

| 挂载方式 | 容器替换后 | 适合 |
|---|---|---|
| named volume (命名数据卷) | 由 Docker 管理，新容器可以重新挂上同一个卷 | 本地数据库文件 |
| anonymous volume (匿名数据卷) | 没有稳定的项目名称，新容器通常不会自动挂上同一个卷 | 临时数据 |
| bind mount (绑定挂载) | 直接映射宿主机路径 | 开发时共享源码；不适合当生产数据库的备份方案 |

卷只解决“容器换了文件还在”。它不提供异机备份、时间点恢复、加密、访问控制，也不保证数据正确；这些要靠独立的备份与恢复演练。`docker compose down` 移除容器和网络、保留命名卷；`docker compose down -v` 会删除 Compose 文件声明的项目命名卷及附着的匿名卷，连同其中的数据。

> [!info] 实例：PostgreSQL 18 官方镜像改了数据路径（核对于 2026-11-12）
> 17 及更早版本的官方镜像默认把数据放在 `/var/lib/postgresql/data`，应直接挂载这个目录。使用 `pg_upgrade --link` 升级主版本时，新旧目录须位于同一文件系统以创建硬链接。从 18 起，可以把卷挂在父目录 `/var/lib/postgresql`，各主版本使用各自的子目录。18 的默认 `PGDATA` 是 `/var/lib/postgresql/18/docker`。迁移旧卷时要核对原目录布局。
>
> 升级主版本不能靠改 image tag 自动迁移数据：18 的目录布局变化要求先检查并调整旧卷结构，主版本升级本身要先备份，再走官方支持的升级流程。`postgres:18` 这样的主版本 tag 仍会随 18.x 补丁移动；生产环境要记录并固定实际摘要，同时及时更新补丁。

### 观察与收尾命令各能证明什么

| 命令 | 看的对象 | 能回答 | 不能单独证明 |
|---|---|---|---|
| `docker compose ps` / `docker compose ps -a` | Compose 服务的容器 | 默认只列运行中的服务；`-a` 也列已停止的容器 | 没配 healthcheck 时的就绪，或用户结果 |
| `docker compose logs api worker` | 两个服务的标准输出与错误 | 启动错误和应用日志 | 端到端追踪、账户授权和完整指标 |
| `docker compose exec api /bin/sh` | 正在运行的 API 容器 | 在容器内检查进程或连接 | 容器里一定有 shell（distroless 或精简镜像可能没有） |

`docker compose up -d` 只是让命令在后台返回，不是进程监督器，也不自动配置健康检查、重启策略和告警。容器 `running`、Docker 健康状态 `healthy` 和应用业务正确是三种不同的判断：只有定义了 healthcheck 才有 `healthy`，而它也证明不了 `user-29` 读不到 acct-17 的报表 42。

### 本地栈之后

在本地完成引导后，可以验收两个进程是否加载了同一个摘要、能否以 `report_app` 连接 `db:5432`，以及重建容器后能否读取卷里的数据。回到主线，同一个 registry 摘要还要通过真实身份和消息路径的预发布验收，才能进入生产，见[一次构建、按摘要晋级](#57.%20%E5%B7%B2%E9%AA%8C%E8%AF%81%E7%9A%84%E4%BA%A7%E7%89%A9%E6%80%8E%E6%A0%B7%E5%8E%9F%E6%A0%B7%E6%99%8B%E7%BA%A7%E5%88%B0%E7%94%9F%E4%BA%A7%EF%BC%9F)。

> [!info]- 来源
> - **Compose 文件与服务配置**（“一份 Compose 配置”）：Docker Docs，[Compose Specification](https://docs.docker.com/reference/compose-file/)、[Services reference](https://docs.docker.com/reference/compose-file/services/)、[Variable interpolation](https://docs.docker.com/reference/compose-file/interpolation/)、[Compose history](https://docs.docker.com/compose/intro/history/)，核对于 2026-11-12；旧的顶层 `version` 字段已过时，当日文档支持的 Compose CLI 均采用 Compose Specification。
> - **服务网络与端口发布**（“服务网络、端口发布与监听地址”及 Engine 28 callout）：Docker Docs，[Networking in Compose](https://docs.docker.com/compose/how-tos/networking/)、[Port publishing and mapping](https://docs.docker.com/engine/network/port-publishing/)，核对于 2026-11-12。
> - **启动顺序与健康检查**（“健康检查、启动依赖与引导迁移”）：Docker Docs，[Control startup order](https://docs.docker.com/compose/how-tos/startup-order/)；PostgreSQL 18，[`pg_isready`](https://www.postgresql.org/docs/18/app-pg-isready.html)（检查服务器是否接受连接，不验证认证）；官方 Postgres 镜像 [Initialization scripts](https://github.com/docker-library/docs/blob/master/postgres/README.md#initialization-scripts) 与 [docker-entrypoint.sh](https://github.com/docker-library/postgres/blob/master/docker-entrypoint.sh)（初始化期间的临时本地服务器），核对于 2026-11-12。
> - **本地 secret 与初始化凭据**（“本地 secret 与数据库初始化凭据”）：Docker Docs，[Use secrets in Compose](https://docs.docker.com/compose/how-tos/use-secrets/)；官方 Postgres 镜像 [Environment variables](https://hub.docker.com/_/postgres#environment-variables)，核对于 2026-11-12；初始化变量不修改非空数据目录中已有的账号。
> - **卷与数据路径**（“卷类型决定数据能活多久”及 PostgreSQL 18 实例）。Docker Docs，[Volumes](https://docs.docker.com/engine/storage/volumes/)、[Bind mounts](https://docs.docker.com/engine/storage/bind-mounts/)、[`docker compose down`](https://docs.docker.com/reference/cli/docker/compose/down/)。镜像默认路径和链接升级见[官方 Postgres 镜像的 PGDATA](https://github.com/docker-library/docs/blob/master/postgres/README.md#pgdata)及 [PostgreSQL 18 的 pg_upgrade](https://www.postgresql.org/docs/18/pgupgrade.html)。
> - **观察命令**（“观察与收尾命令各能证明什么”）：Docker CLI reference，[docker compose ps](https://docs.docker.com/reference/cli/docker/compose/ps/)、[docker compose logs](https://docs.docker.com/reference/cli/docker/compose/logs/)、[docker compose exec](https://docs.docker.com/reference/cli/docker/compose/exec/)，核对于 2026-11-12。
## 57. 已验证的产物怎样原样晋级到生产？

沿用主线五的案例。[镜像章](#55.%20%E6%BA%90%E7%A0%81%E6%80%8E%E6%A0%B7%E5%8F%98%E6%88%90%E5%8F%AF%E8%BF%90%E8%A1%8C%E3%80%81%E5%8F%AF%E8%BF%BD%E6%BA%AF%E7%9A%84%E5%AE%B9%E5%99%A8%E9%95%9C%E5%83%8F%EF%BC%9F)交来经 registry 核验的报表服务镜像 `d-new`，以及把它和修复提交 `c4f2a91` 连起来的构建记录；生产当前跑的仍是带着跨账户缺陷的稳定版 `d-old`。本章回答：发布流程里“通过了”分别指哪一步；为什么预发布和生产必须运行同一个摘要，而不是各自重建；多平台镜像验收的是哪个平台；谁能放行部署，流水线和配置又怎样固定下来。

本章把预发布的验收记录交给审批者，经批准在生产启动同一个镜像。接下来由[运行时章](#58.%20%E6%9C%8D%E5%8A%A1%E8%AF%A5%E8%B7%91%E5%9C%A8%E5%93%AA%E7%A7%8D%E8%BF%90%E8%A1%8C%E6%97%B6%E4%B8%8A%EF%BC%8C%E5%B9%B3%E5%8F%B0%E6%80%8E%E6%A0%B7%E5%90%AF%E5%8A%A8%E3%80%81%E6%8E%A2%E6%B5%8B%E5%92%8C%E5%81%9C%E6%AD%A2%E5%AE%83%EF%BC%9F)判断它何时就绪，再由[金丝雀章](#60.%20%E6%96%B0%E7%89%88%E6%9C%AC%E6%80%8E%E6%A0%B7%E9%80%90%E6%AD%A5%E6%94%BE%E9%87%8F%EF%BC%8C%E5%87%BA%E9%97%AE%E9%A2%98%E6%97%B6%E8%83%BD%E6%92%A4%E5%9B%9E%E4%BB%80%E4%B9%88%EF%BC%9F)验证业务路径并决定是否开始放量。

### “通过了”指的是哪一步

先分开两个常被混用的词。continuous delivery (持续交付) 指代码通过检查后随时**可以**发布；continuous deployment (持续部署) 指门禁满足后**自动**发布。两者都不意味着“CI 绿了，用户就用上了”。

看到流水线的绿色状态时，先问它验的是哪一步、交出了什么。这个例子从提交直到用户流量经过以下几道交接。

| 状态 | 负责方 | 成立时说明什么 |
|---|---|---|
| 构建并登记产物 | CI | 从确切提交构建，得到在 registry 核验过的摘要和来源记录 |
| 预发布验收通过 | 预发布检查负责人 | 同一摘要在预发布通过了约定的业务路径与平台检查 |
| 批准 | 环境审批者 | 部署可以继续，流量还没动 |
| 启动 | 部署系统 | 用获批的摘要和生产配置启动候选实例 |
| 就绪 | 平台探针 | 候选能够成为入口的可选目标 |
| 生产冒烟通过 | 发布负责人 | 受控请求到达候选，核实关键路径的实际响应 |
| 切流 | 流量入口；发布负责人或预先配置的控制器 | 真实用户请求开始到达新版本 |

图中跟随同一个 `d-new` 看审批依据：先有预发布验收，通过审批才启动生产候选。本章到图中的“启动获批摘要”。后面的就绪、定向测试和真实流量各有自己的判据。

![CI 固定提交并只构建一次；预发布用同一摘要验收，生产获批后启动同一摘要，就绪后经定向冒烟检查才开放首轮小流量；任一步失败都不切流。](../../engineering-foundations/practice/resources/application-deployment-flow.svg)

### 为什么只构建一次、按摘要晋级

各环境可以从同一个提交各自构建，适合彼此独立的开发环境。到了发布，若两次构建之间基础镜像的 tag 指向了新内容，预发布的验收就覆盖不了生产实际运行的产物，原因见[构建上下文和层缓存](#%E6%9E%84%E5%BB%BA%E4%B8%8A%E4%B8%8B%E6%96%87%E5%92%8C%E5%B1%82%E7%BC%93%E5%AD%98%E5%86%B3%E5%AE%9A%E6%9E%84%E5%BB%BA%E8%AF%BB%E5%88%B0%E4%BB%80%E4%B9%88)。本流程让 CI **构建一次，预发布和生产都按这次构建的摘要拉取和启动**。环境仍各自提供运行配置和验收，镜像仓库需保留已验证的产物并允许目标环境读取。若必须在目标环境重建，至少核对内容摘要是否相同，或对新产物重新验收。

本例在 CI 检出确切的 `c4f2a91`，用干净的、经过检查的源码树构建。若合并或改写提交改变了源码树，就在最终提交上重跑必要门禁，见[被测快照必须等于提交快照](#%E8%A2%AB%E6%B5%8B%E5%BF%AB%E7%85%A7%E5%BF%85%E9%A1%BB%E7%AD%89%E4%BA%8E%E6%8F%90%E4%BA%A4%E5%BF%AB%E7%85%A7)。验收记录同时保存提交 ID、产物摘要和[构建来源记录](#%E6%91%98%E8%A6%81%E6%A0%87%E8%AF%86%E5%86%85%E5%AE%B9%EF%BC%8C%E4%B8%8D%E8%AF%81%E6%98%8E%E6%9D%A5%E6%BA%90)。

检查随风险而定。提交级检查覆盖静态规则、单元和集成路径（测试该放在哪一层，见[测试章](#53.%20%E4%B8%80%E6%AC%A1%E6%94%B9%E5%8A%A8%E8%AF%A5%E5%9C%A8%E5%93%AA%E4%B8%80%E5%B1%82%E6%B5%8B%E8%AF%95%EF%BC%8C%E6%80%8E%E6%A0%B7%E8%AF%81%E6%98%8E%E6%B5%8B%E8%AF%95%E8%83%BD%E5%8C%BA%E5%88%86%E5%AF%B9%E9%94%99%EF%BC%9F)）。这次修复涉及账户授权，预发布要用同一个 `d-new` 启动 API 与 worker，然后：

- 用两个经真实认证流程建立的身份读取报表 42：`user-17` 经 acct-17 读到 `200` 和预期内容；`user-29` 经自己的 acct-29 请求 `GET /v1/accounts/acct-29/reports/42`，得到与不存在的报表 43 相同的通用 `404`。不能用客户端自填的账户头代替身份。
- 用同一镜像的 worker 经真实代理执行导出测试，检查投递、领取、持久提交和 ACK。读取修复也会随共享镜像交付给 worker，所以要复验任务路径，证据边界见[测试章的消息代理集成](#%E6%B5%8B%E8%AF%95%E8%BE%B9%E7%95%8C%E7%94%B1%E8%A6%81%E6%8E%92%E9%99%A4%E7%9A%84%E5%A4%B1%E8%B4%A5%E5%86%B3%E5%AE%9A)。

通过后，预发布记录的是“`d-new` 通过了这些检查”，交给生产的也正是 `d-new`。

### 多平台镜像验收的是哪个平台

多平台镜像的 index digest (索引摘要) 会指向各平台的 manifest digest (清单摘要)。[镜像章](#%E9%95%9C%E5%83%8F%E3%80%81%E5%AE%B9%E5%99%A8%E5%92%8C%E6%91%98%E8%A6%81%E5%90%84%E6%98%AF%E4%BB%80%E4%B9%88)讲过这层映射。预发布验收要进一步记录实际启动的是哪个平台、哪一个子摘要，才能供生产核对。

例如，审批记录里的 `d-new` 是索引摘要，预发布只登记了 `linux/amd64` 的验收结果。若生产要启动 `linux/arm64` 子镜像，先补这个平台和对应子摘要的验收，或把这次部署限制在已验过的 amd64。上线后把实例实际选中的子摘要和同平台的验收记录逐个对照。

### 谁能放行部署，流水线自己也要固定

若 CI 在测试通过后直接取得生产权限，产物虽有固定摘要，团队仍缺少控制部署时机的关口。环境门禁把批准放在生产部署步骤前。审批依赖流水线按审查过的方式执行，所以也要固定它使用的外部代码。

> [!info] 实例：GitHub Actions 的环境门禁与依赖固定（核对于 2026-11-12）
> `environment` 可以配置必需审查者、部署分支限制、等待规则和环境 secrets；引用该 environment 的 job 只有通过已生效的保护规则，才会执行受保护的部署步骤或拿到相应 secret。哪些规则可用取决于 GitHub 计划和仓库配置。审批通过只表示这个 job 可以继续。
>
> 流水线引用的外部代码也要固定，否则同一份 workflow 可能在不同时刻执行不同的代码：
>
> - 远端 Action 少且依赖已固定时，可直接把每个 `ref` 写成已核验的完整 commit SHA。若只固定外层 Action，它仍可能按可移动的 tag 调用另一层。workflow dependency lockfile (工作流依赖锁文件) 保留原来的引用，把远端步骤级 Action 及其传递依赖锁到提交 SHA。维护者要逐条启用 workflow 锁定，并在升级时审查锁文件差异。GitHub 于 2026-10-28 宣布该功能正式可用。
> - 本地步骤级 Action `uses: ./path` 来自调用方的工作区，默认不被锁文件锁定。
> - 同仓 reusable workflow (可复用工作流) `uses: ./.github/workflows/deploy.yml` 的版本由调用方的同一个提交决定。跨仓引用 `owner/repo/.github/workflows/deploy.yml@ref` 要固定完整 SHA；它内部的 Action 依赖只能由定义它的仓库把它纳入自己的锁文件来锁定，调用方的锁文件替代不了。
> - Action 锁文件不锁定 job 级可复用 workflow 调用、构建参数、secret 或 runner (工作流执行器) 镜像。

### 配置与密钥随版本记录

镜像之外，运行配置也要随部署版本一起记录，但密钥值始终留在 secret store：

- 数据库地址、启用的功能开关和配置版本可以放进受控配置，部署记录写明用的是哪个配置版本。
- 部署记录只保存 secret 的名称或版本引用及其适用范围，不保存值。
- 静态前端可以把环境地址编译进 bundle (打包文件)。若预发布和生产的地址不同，这样会产生两份字节不同的产物。要晋级同一个 bundle，就在运行时加载各环境自己的公开配置，并记录 bundle ID、配置版本和校验和，代价是新增配置加载及其失败处理。只有一种环境配置时，编译期配置更直接。浏览器能取到的值都应视为公开，密钥只由服务端或密钥服务提供。前端构建侧的做法见[前端构建产物](../../frontend/delivery/build-pipeline-and-bundling.md)。

这份记录到回退时会再用到：回退目标是“摘要 + 配置版本 + secret 引用”的组合，不只是一个旧摘要。

### 进入生产前核对什么

审批者先用预发布记录核对候选摘要和适用的平台，再检查生产的 identity and access management (身份和访问管理，IAM) 权限、网络路由、密钥来源和数据库状态。审批通过后，部署系统带着记录中的配置版本和 secret 引用，用同一个 `d-new` 启动生产候选。

API 候选启动后，先留在可定向检查的入口，常规读请求仍走已隔离的稳定路径。worker 要单独控制，待批准接手真实任务后再接入共享消费路径。两种工作如何分别开始和停止，见[生产运行时章](#58.%20%E6%9C%8D%E5%8A%A1%E8%AF%A5%E8%B7%91%E5%9C%A8%E5%93%AA%E7%A7%8D%E8%BF%90%E8%A1%8C%E6%97%B6%E4%B8%8A%EF%BC%8C%E5%B9%B3%E5%8F%B0%E6%80%8E%E6%A0%B7%E5%90%AF%E5%8A%A8%E3%80%81%E6%8E%A2%E6%B5%8B%E5%92%8C%E5%81%9C%E6%AD%A2%E5%AE%83%EF%BC%9F)及[发布 worker 的控制](#HTTP%20%E5%85%A5%E5%8F%A3%E6%94%BE%E9%87%8F%E7%AE%A1%E4%B8%8D%E5%88%B0%20worker)。

### 交给下一步的是什么

本章结束时：`d-new` 在预发布通过了验收，生产已获批并以同一个摘要启动，部署记录写明了摘要、平台子摘要、配置版本和 secret 引用。下一个问题是平台层面的：这个服务该跑在哪种运行时上，平台怎样探测它是否就绪、怎样停止它，每个运行角色拿着什么身份？见[生产运行时章](#58.%20%E6%9C%8D%E5%8A%A1%E8%AF%A5%E8%B7%91%E5%9C%A8%E5%93%AA%E7%A7%8D%E8%BF%90%E8%A1%8C%E6%97%B6%E4%B8%8A%EF%BC%8C%E5%B9%B3%E5%8F%B0%E6%80%8E%E6%A0%B7%E5%90%AF%E5%8A%A8%E3%80%81%E6%8E%A2%E6%B5%8B%E5%92%8C%E5%81%9C%E6%AD%A2%E5%AE%83%EF%BC%9F)。

> [!info]- 来源
> - **持续交付与持续部署**（“‘通过了’指的是哪一步”）：DORA，[Continuous delivery](https://dora.dev/capabilities/continuous-delivery/)，核对于 2026-11-12；区分随时可发布与门禁满足后自动发布。
> - **构建输入、缓存与来源记录**（“为什么只构建一次、按摘要晋级”）：Docker Docs，[Building best practices](https://docs.docker.com/build/building/best-practices/)、[Optimize cache usage](https://docs.docker.com/build/cache/optimize/)、[Build provenance attestations](https://docs.docker.com/build/metadata/attestations/slsa-provenance/)，核对于 2026-11-12。
> - **多平台索引与子清单**（“多平台镜像验收的是哪个平台”）：Docker Docs，[Multi-platform builds](https://docs.docker.com/build/building/multi-platform/)、[Image digests](https://docs.docker.com/dhi/explore/security-concepts/digests/)（tag、索引与子清单）、[`imagetools inspect`](https://docs.docker.com/reference/cli/docker/buildx/imagetools/inspect/)，核对于 2026-11-12。
> - **GitHub 环境门禁与 workflow 依赖**（GitHub Actions 实例 callout）：GitHub Docs，[Deployments and environments](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments)、[Secure use reference](https://docs.github.com/en/actions/reference/security/secure-use)、[Lock workflow dependencies](https://docs.github.com/en/actions/how-tos/secure-your-work/lock-workflow-dependencies)、[Reuse workflows](https://docs.github.com/en/actions/how-tos/reuse-automations/reuse-workflows)；GitHub Changelog，[Workflow lockfiles are generally available](https://github.blog/changelog/2026-10-28-github-actions-workflow-lockfiles-are-generally-available/)（2026-10-28），核对于 2026-11-12。锁文件默认不锁本地路径 Action；跨仓可复用 workflow 的依赖只能由定义仓库锁定。
> - **配置与密钥分离**（“配置与密钥随版本记录”）：Docker Docs，[Build secrets](https://docs.docker.com/build/building/secrets/)，核对于 2026-11-12；构建期不把密钥放入 `ARG`/`ENV`。部署记录只存 secret 引用、前端 bundle 运行时读配置是本章基于这一边界的工程安排。
## 58. 服务该跑在哪种运行时上，平台怎样启动、探测和停止它？

沿用主线五的案例。[上一章](#57.%20%E5%B7%B2%E9%AA%8C%E8%AF%81%E7%9A%84%E4%BA%A7%E7%89%A9%E6%80%8E%E6%A0%B7%E5%8E%9F%E6%A0%B7%E6%99%8B%E7%BA%A7%E5%88%B0%E7%94%9F%E4%BA%A7%EF%BC%9F)让 `d-new` 获批并在生产启动，候选先留给定向检查。要决定运行时怎么配置，先看报表服务里的工作从哪里进来，中途由谁接手。

- **API** 接收 HTTP 读取和导出请求。受理导出时把 job (任务) 与待发记录一起写进数据库。
- **outbox relay (发件箱中继)** 找到已经提交的待发记录，把消息交给 broker (消息代理)。
- **worker** 收到消息后尝试领取任务。领取成功才开始一次 attempt (执行尝试)，结果写入私有对象存储。
- **lease recoverer (租约恢复器)** 处理领取超时的情况。worker 领取时会登记一个租约截止时间，过期后恢复器才能按条件竞争接管或收尾。

一次导出沿这条链路交接，每个进程开始与停止时都要守住自己的边界。本章从这些边界选运行时、定探针、安排排空，再配置各角色可以操作的资源。任务协议见[持久受理与 outbox](#41.%20%E8%80%97%E6%97%B6%E4%BB%BB%E5%8A%A1%E6%80%8E%E6%A0%B7%E6%8C%81%E4%B9%85%E5%8F%97%E7%90%86%EF%BC%8C%E5%94%A4%E9%86%92%E6%B6%88%E6%81%AF%E6%80%8E%E6%A0%B7%E8%A1%A5%E6%8A%95%EF%BC%9F)和[条件领取与栅栏](#43.%20%E6%80%8E%E6%A0%B7%E9%A2%86%E5%8F%96%E4%BB%BB%E5%8A%A1%EF%BC%8C%E5%B9%B6%E9%98%B2%E6%AD%A2%E6%97%A7%20worker%20%E6%94%B9%E5%86%99%E6%8C%81%E4%B9%85%E7%8A%B6%E6%80%81%EF%BC%9F)。

API 与 worker 用同一个 `d-new` 摘要、不同的启动命令运行，不重新构建。relay 只有在镜像里确实包含它的执行入口时才复用这个摘要，否则要交接它自己核验过的摘要。

### 按时长、并发和停止行为选运行时

选运行时不看“云上”或“无服务器”这样的标签，而看几个问题：工作何时开始，最长会运行多久，并发怎样到达，能否安全重试，需要哪些连接和状态，平台停止进程时能否完成当前交接。

| 运行形态 | 适合的约束 | 必须核对的边界 |
|---|---|---|
| function service (函数托管服务) | 事件触发、每次工作有明确上限，供应商的重试、并发和执行上下文与业务匹配 | 单次时长上限、冷启动、并发与配额、网络与连接池、触发及重试语义；要持久进度时用平台支持的状态编排，不把内存当跨调用状态 |
| managed container service (托管容器服务) | HTTP 服务或队列消费者需要长期进程、明确的并发上限、连接生命周期和停止钩子 | 健康检查怎样影响流量、扩容是否够快、停止宽限期能否覆盖排空、多个副本怎样共享外部数据库与队列而不共享进程内状态 |
| virtual machine (虚拟机，VM) | 依赖主机级配置、守护进程、内核能力或遗留运行环境 | 主机补丁、容量与故障替换由团队负责；托管 VM 产品要按其服务合同重新划定责任 |

扩容前先核对新副本启动的时间和下游容量。对同一种角色，如果所有副本都达到池上限，它最多会占“副本数 × 每副本进程数 × 每进程池上限”个数据库连接。多一个副本，就多一组进程的连接上限。worker 副本还会增加执行槽，两项预算要一起算。见[容量与准入章](#47.%20%E4%B8%80%E6%9D%A1%E5%BC%82%E6%AD%A5%E7%AE%A1%E7%BA%BF%E8%83%BD%E6%8E%A5%E5%A4%9A%E5%B0%91%E5%B7%A5%E4%BD%9C%EF%BC%8C%E8%B6%85%E5%87%BA%E6%97%B6%E5%9C%A8%E5%93%AA%E9%87%8C%E6%8B%92%E7%BB%9D%EF%BC%9F)和[连接池章](#28.%20ORM%20%E4%BC%9A%E8%AF%9D%E6%80%8E%E6%A0%B7%E5%80%9F%E7%94%A8%E8%BF%9E%E6%8E%A5%EF%BC%8C%E8%BF%9E%E6%8E%A5%E6%B1%A0%E4%B8%BA%E4%BB%80%E4%B9%88%E4%BC%9A%E8%80%97%E5%B0%BD%EF%BC%9F)。

本例让常驻的 API、relay 和 worker 分别跑在托管容器服务里，各自配置并发、容量、网络和身份。这样可以单独控制 relay 是否继续发送、worker 是否继续领取。租约恢复器作为独立任务定期扫描数据库。若导出计算能拆成有明确时限的事件步骤，再评估函数服务的触发、重试、时长和连接条件。

> [!info]- 实例：AWS Lambda 的单次调用与持久执行时限（核对于 2026-12-02）
> 连续运行 20 分钟的导出，在原来 15 分钟的上限下要拆成多次调用，或换运行时。AWS 于 2026 年 11 月 19 日把按需 Lambda Event Functions 的单次上限提高到 30 分钟。同步、异步和受支持的事件源映射可一次跑完这样的任务，仍要配置函数超时，并确认入口和调用方的等待期限。Amazon MQ、DocumentDB 和此前创建且未用预置模式的 Kafka 事件源映射仍限 14 分钟。
>
> Lambda Managed Instances 的同步调用也可到 30 分钟，异步和受支持的事件源映射可到 90 分钟。若工作中间要等很久，延长调用仍会占着执行环境，重启也可能丢进度。durable functions (持久函数) 用检查点跨多次调用推进，异步执行总时长可达一年，各次调用仍受原有上限约束。应用要定义可恢复步骤和幂等副作用。普通函数即使复用了全局对象和 `/tmp`，跨调用的进度也应写入持久状态。

### 托管平台管什么，应用仍负责什么

托管减少的是平台运维，不会替工作负载选择安全配置：

| 层 | 平台通常负责 | 应用团队仍负责 |
|---|---|---|
| 计算 | 按服务方案提供主机维护、调度和运行环境 | 镜像、启动与退出、资源上限、扩缩容策略、健康规则 |
| 数据库 | 所选配置包含的基础设施、补丁、备份或故障切换 | schema 与迁移、查询与连接行为、权限授予、保留期、恢复演练 |
| 对象存储 | 服务可用性与文档承诺的持久性机制 | 私有命名、保留与生命周期、上传上限、谁能拿到签名 URL 及其过期与撤权 |
| 队列 | 在服务合同和配置限制内存储并投递消息 | 幂等处理、重试退避、毒消息处理、队列年龄、dead-letter queue (死信队列) 恢复 |

托管数据库不会修复缺索引的查询或连接风暴；托管队列也不会让一个非幂等的 worker 在重试时变得安全。

### 平台怎样判断进程可以接流量

新 API 进程存在时，端口可能还没开始监听。若用同一条 HTTP 检查控制重启和摘流，慢启动和短暂的数据库抖动都可能触发重启。平台可以分别观察启动、存活和当前接流能力，应用为三种动作提供不同的信号。

- **启动完成了吗？** startup probe (启动探针)。慢启动的进程在它成功之前不该被当成“卡死”。
- **还活着吗？** liveness probe (存活探针)。进程卡死、无法自愈时，重启它。
- **现在能接新请求吗？** readiness probe (就绪探针)。暂时不能接时，先别给它发流量，但不重启。

启动很快的简单服务可以省去额外的 startup probe。生产候选的 readiness 通过后有资格接到入口分配的请求，但常规流量是否分给它仍由发布入口控制。

Kubernetes 中，Pod 是承载一个或多个容器的调度单元，三种探针的行为如下：

- 配置了 startup probe 时，kubelet (节点上的容器管理代理) 在它成功之前不执行另两种探针。
- startup 或 liveness 失败达到 `failureThreshold` 后，kubelet 终止容器，再按 Pod 的重启策略重启。Deployment 的 Pod 模板只允许 `restartPolicy: Always`。
- readiness 失败不会重启容器。它把 Pod 标成未就绪：默认 EndpointSlice (端点切片) 仍保留这个地址，但把 `ready` 置为 `false`，匹配的 Service 不再把它当作就绪端点发送常规新流量。Service 设置了 `publishNotReadyAddresses: true` 时，这个条件被忽略。

liveness 不要依赖每个短暂的下游故障。数据库抖动一下，所有副本的 liveness 一起失败、一起重启，只会放大故障；下游暂时不可用更适合反映在 readiness 或请求错误上。

不论哪种探针，就绪只说明平台可以把新流量发给这个实例，不说明 `user-29` 读不到 acct-17 的报表 42，也不说明导出 job 能完成。业务路径要在开放流量前另做生产冒烟检查，见[金丝雀章](#60.%20%E6%96%B0%E7%89%88%E6%9C%AC%E6%80%8E%E6%A0%B7%E9%80%90%E6%AD%A5%E6%94%BE%E9%87%8F%EF%BC%8C%E5%87%BA%E9%97%AE%E9%A2%98%E6%97%B6%E8%83%BD%E6%92%A4%E5%9B%9E%E4%BB%80%E4%B9%88%EF%BC%9F)。

> [!info] 版本说明
> 以上是 Kubernetes v1.37 的行为（核对于 2026-11-12）。其他平台要查各自的语义；Docker 与 Compose 的 healthcheck 见 [Compose 支线](#56.%20%E7%94%A8%20Compose%20%E5%9C%A8%E6%9C%AC%E5%9C%B0%E8%B5%B7%E4%B8%80%E5%A5%97%E6%9C%8D%E5%8A%A1%E6%97%B6%EF%BC%8C%E7%BD%91%E7%BB%9C%E3%80%81%E5%81%A5%E5%BA%B7%E6%A3%80%E6%9F%A5%E3%80%81%E5%AF%86%E9%92%A5%E5%92%8C%E6%95%B0%E6%8D%AE%E5%90%84%E6%80%8E%E6%A0%B7%E9%85%8D%EF%BC%9F)。

### 停止时各角色怎样关门

扩缩容、部署和故障替换都会停止进程。假设旧 API 正处理一条读请求，此刻收到了停止信号，入口的路由更新还在传播。这段时间，进程必须让已经开始的请求有机会结束，同时在本机拒绝新的业务操作。[优雅关停章](#21.%20%E6%9C%8D%E5%8A%A1%E8%BF%9B%E7%A8%8B%E6%94%B6%E5%88%B0%E5%81%9C%E6%AD%A2%E4%BF%A1%E5%8F%B7%E5%90%8E%EF%BC%8C%E6%80%8E%E6%A0%B7%E6%8E%92%E7%A9%BA%E5%B7%A5%E4%BD%9C%E5%B9%B6%E5%AE%89%E5%85%A8%E9%80%80%E5%87%BA%EF%BC%9F)讲进程内部的排空，这里把本机关门、平台摘流与队列交还放在一起看。

#### 各角色在自己的控制面立即关门

进程收到停止信号后，每个服务立即在自己的控制面开始关闭，不等入口路由更新传播完，也不等其他服务先结束：

- **API**：收到通知就关闭本地业务门闩，拒绝开始新的业务操作，开始排空在途请求；同时让 readiness 返回未就绪，让平台异步更新路由目标。路由摘除传播期间仍可能有请求到达，所以本地门闩不能依赖探针传播。已开始的请求在宽限期内完成或按应用契约安全中止，然后关闭连接池、线程、临时文件和 telemetry exporter (遥测导出器)。
- **worker** 自己停止领取新的 delivery (消息投递)。对在截止前完成的 attempt，先提交业务结果，再发送 ACK (消费者确认)。本例用 RabbitMQ 的 `basic.cancel` 停止后续派发，已经派下来但尚未开始的 prefetch (预取) 消息留待归还。等可完成的 attempt 交接后再关闭 channel (信道)，RabbitMQ 会重新入队这个信道上尚未确认的消息。曾经领取的任务仍由租约规则决定何时可接手。详见[队列确认章的 prefetch 一节](#prefetch%20%E9%99%90%E5%88%B6%E7%9A%84%E6%98%AF%E4%BB%80%E4%B9%88%EF%BC%9F)。
- **outbox relay** 停止认领新的待发意图，等待已发出的消息得到结果。broker 的确认、路由和持久性条件都满足后，提交数据库里的 `published` 更新，才算完成交接。缺确认或更新未提交时，释放认领或等其过期，由新的 relay 重试同一个 job ID。worker 用条件领取处理重复发布。

图的上半部分看 API 本地拒绝新工作与平台摘流怎样各自推进。下半部分看 worker 收到停止通知时，怎样按是否已经开始执行来处理手上的投递。

![API 收到通知即关本地门闩、不等路由传播；worker 独立停止领取，归还未启动的预取投递，运行中的 attempt 完成后先持久提交再 ACK，否则不 ACK，由重投与租约恢复器接手。](../../engineering-foundations/practice/resources/runtime-api-and-worker-shutdown.svg)

#### 平台的摘流顺序不能当成一条通用时间线

不同平台摘流和发停止信号的先后不同，不能合并成一条通用时间线，也不能假设只把 readiness 置为 false 就完成了摘流。

> [!info] 实例：Kubernetes 与 Amazon ECS 的停止顺序（核对于 2026-11-12）
> **Kubernetes v1.37。** 删除 Pod 时，控制面更新 EndpointSlice 与 kubelet 在节点上开始容器的优雅停止**同时**进行。终止中的 endpoint 可以暂时留在 EndpointSlice 里，但标为 `ready: false`，不是物理删除。默认的 Service 代理通常忽略 terminating (正在终止) 的 endpoint；若所有可用端点都在终止，可能路由到同时处于 `serving` 和 `terminating` 的端点；设置了 `publishNotReadyAddresses` 的 Service 会把 `ready` 置为 true。集群代理、入口控制器和 Service 配置都会影响实际路由。
>
> **Amazon ECS。** 只有 service task 配置了负载均衡目标组时，任务才会**先**在 `DEACTIVATING` 注销目标，**再**进入 `STOPPING`，通知 Linux 容器停止。正常停止信号默认是 `SIGTERM`；超过容器定义字段 `stopTimeout` 后发 `SIGKILL`。Fargate 未设置时默认 30 秒、最大 120 秒；ECS on EC2 未设置时用 agent 的 `ECS_CONTAINER_STOP_TIMEOUT`，都没配置则默认 30 秒。

#### 宽限期要覆盖整条关停路径

从收到停止信号开始算，停止领取、排空、提交或归还以及清理都要赶在强杀前完成。主线二的关停回放把内部 deadline 设在第 1 秒。如果沿用这个值，Fargate 默认 30 秒的宽限期在 deadline 后还剩 29 秒，下面 PM2 的默认 1.6 秒只剩 0.6 秒。要用实测确认提交、归还与清理能在对应余量内完成。被强杀后，由持久任务协议恢复尚未完成的工作。

> [!info] 实例：PM2 的停止信号与截止时间（核对于 2026-11-12）
> 在终端直接运行 `node app.js` 便于本地调试。主机上若要维护多个实例和逐个重载，手工停止和拉起容易中断服务。PM2 可以指定实例数（如 `pm2 start app.js --name api -i 2`），用 `pm2 list` 或 `pm2 monit` 查看，用 `pm2 reload api` 发起集群重载。reload 超时后会退回普通 restart。PM2 多了一层进程管理，应用要接住实际的停止信号。在支持 POSIX 信号的平台上，PM2 默认先发 `SIGINT`（可用 `PM2_KILL_SIGNAL` 修改），`kill_timeout` 默认 1600 ms，到期发 `SIGKILL`。排空 deadline 加清理余量要小于该值。

### 网络可达、工作负载身份、用户授权三层不可互替

每个角色上线前都要回答“它能连到哪、能对哪些资源做什么、替谁做”。这是三层不同的控制，任何一层都替代不了另外两层：

1. **网络可达**：路由、防火墙或安全组决定“谁能连到哪个地址”。
2. **工作负载身份**：服务主体及资源策略决定“这个进程能对哪个资源做什么”。
3. **用户业务授权**：API 和 worker 的业务逻辑决定“当前用户能否读取 acct-17 的报表 42、能否导出它”，规则在[逐次授权章](#36.%20%E6%9C%8D%E5%8A%A1%E6%80%8E%E6%A0%B7%E9%80%90%E6%AC%A1%E7%A1%AE%E8%AE%A4%E8%BF%99%E4%B8%AA%E4%B8%BB%E4%BD%93%E8%83%BD%E5%AF%B9%E8%BF%99%E4%BB%BD%E8%B5%84%E6%BA%90%E5%81%9A%E8%BF%99%E4%B8%AA%E5%8A%A8%E4%BD%9C%EF%BC%9F)。

拿报表 42 看这三层。浏览器可以经 HTTPS 到入口，API 的数据库角色也能执行查询，但 API 仍需判断 `user-29` 是否有权读这份报表。下面的角色表回答前两层谁能连到哪、拿什么身份操作资源，并标出业务授权在哪些角色里执行。

| 角色 | 网络上要到达 | 身份与数据权限边界 |
|---|---|---|
| API | 数据库；签名下载 URL 可用本地凭据生成，不必代理对象文件 | 从真实会话或令牌取得当前主体，逐请求检查账户与报表权限；按账户范围读报表、成员关系、授权与 job 状态；只写受理事务需要的 job、outbox 与等待槽；签名身份只获准读对应的结果对象 |
| outbox relay | 数据库 + broker | 只认领待发意图并更新同一条意图；只向获准的队列发布；不承载用户授权 |
| worker | 数据库 + broker + 私有对象存储 | 按 job 的账户范围读取报表输入和当前授权；只更新被条件领取的 job/attempt；对象写入限制在报表前缀；先持久业务结果，再 ACK |
| 租约恢复器 | 用独立私有网络身份直连数据库；重排意图由 relay 另行发布 | 独立数据库主体（如 `runtime_recovery`），只读扫描与竞争所需的 job 标识、状态、attempt、租约截止时间和取消标志；用条件事务接管、重排（同时预留等待槽并插入待发意图）或写终态；不读报表内容，没有 broker 发布权，不替用户授权 |
| 浏览器下载 | 持 URL 直达浏览器可达的对象存储 HTTPS 端点，不经 API | URL 只授予被签名的那个对象操作、有效期有限；对象存储的资源策略仍须允许这条来源路径；浏览器拿不到 worker 的云角色 |

worker 的一条规则值得单独说：队列消息只带 job ID，worker 读输入前要以服务身份复核发起主体当前仍有 `report:export`；已被撤销就持久写入 `failed` 和有界错误码 `authorization_revoked`，不读报表。消息 ID、worker 的云角色或“当初提交时有权限”都不能代替这次复核。

### 每个运行角色拿着哪种凭据

上表的 worker 用自己的工作负载凭据向对象存储写文件。接收 webhook 或代表用户访问外部服务时，应用还可能使用另外两种凭据。先确认每种凭据代表谁，撤销时才知道要改哪一层。

| 凭据 | 代表谁、用来做什么 | 谁能读取或验证 | 怎样撤销 |
|---|---|---|---|
| 工作负载临时凭据（如 ECS task role） | 一个运行中的任务调用云 API，例如 worker 向报表前缀写对象 | 该任务里的应用容器 | 角色、目标资源策略或任务凭据失效；不能替用户授予报表访问权 |
| HMAC 共享密钥（如 webhook 签名密钥） | 发送端签名、接收端验证同一来源的消息 | 两端都持有同一个密钥值 | 接收端停用 keyId，部署移除旧值，并停掉持有旧值的进程 |
| OAuth grant (授权委托) | 用户委托应用访问指定的下游资源，实际授予的 scope (授权范围) 限定可执行的访问 | 应用按绑定的用户与账户取用令牌，接收方核对 audience 和 scope | 用户撤权、grant 到期或 provider 撤销，仅影响对应的 grant |

三条要点：

- **工作负载凭据不是用户授权。** 它说明“这个进程能写这个前缀”，不说明“这个用户能导出这份报表”。支持的 SDK 标准凭据提供程序会自动取得并更新临时凭据；应用不要把它复制成长期静态密钥。
- **HMAC 是对称的。** 持有密钥的任何一方都能算出有效签名。把发送端和接收端拆成不同进程、不同角色，能缩小其他 Secret 和业务动作的暴露面，却不能在密码学上保证接收端“只能验、不能签”；真要分离签名权与验证权，就用非对称签名。
- **用户 grant 按用户隔离。** Refresh Token 不进所有 worker 共享的环境、日志、模型上下文或恢复快照，只为已绑定的那个用户 grant 取用。会话与令牌的身份边界见[会话与浏览器边界章](#35.%20%E8%AF%B7%E6%B1%82%E6%80%8E%E6%A0%B7%E5%B8%A6%E4%B8%8A%E5%8F%AF%E4%BF%A1%E7%9A%84%E8%BA%AB%E4%BB%BD%EF%BC%8C%E6%B5%8F%E8%A7%88%E5%99%A8%E5%8F%88%E6%9B%BF%E6%9C%8D%E5%8A%A1%E5%AE%88%E4%BD%8F%E5%93%AA%E4%BA%9B%E8%BE%B9%E7%95%8C%EF%BC%9F)。

> [!info] 实例：ECS 的两种角色与任务隔离（核对于 2026-11-12）
> ECS 区分 task execution role (任务执行角色) 和 task role (任务角色)。task definition (任务定义) 引用 Secrets Manager 中的 Secret ARN，不写密钥值；execution role 授予 ECS agent 在启动任务时读取指定 ARN 的 `secretsmanager:GetSecretValue`（用客户自管 KMS key 时还要 `kms:Decrypt`），用来取值并注入，不直接提供给应用代码。task role 只控制应用运行期的 AWS API 动作。Linux Fargate 在 task 之间提供隔离边界，但同一个 task 里的多个容器共享该 task 的权限，互不信任的应用不要放进同一个 task；ECS on EC2 上并置 task 与宿主机的访问边界不同，ECS 文档明确说明容器本身不是安全边界。

### 注入的密钥要替换任务才会更新

SDK 可以自动更新工作负载的临时凭据。下面的轮换针对另一种输入，即平台在任务启动时一次性注入的密钥值。要让进程取得更新后的值，必须启动新任务，前面的探针和排空正是安全替换的条件。

几条做法：

- **一次读取拿到一致的一组值。** 若把 keyId 和 key 分成两个值分别注入，两次读取之间当前版本可能恰好移动，结果新 key 配上旧 keyId；把它们放在同一个 JSON 值里注入就避免了这种错配。
- **轮换靠替换任务。** 跟随“当前版本”标签时，移动标签后要强制滚动部署；固定版本号时，先发布引用新版本的任务定义修订，再替换任务。删除 Secret 的值也清不掉进程里已注入的副本，同样要替换任务。
- **环境变量会被读到。** 容器内的应用、日志和调试工具都可能读环境变量：不要 dump 环境，不要在异常里回显配置，也不要把密钥放进镜像层、版本库、命令参数、前端 bundle、请求日志或模型的 prompt 与检查点。
- **轮换顺序由协议决定。** 共享密钥的正常轮换是“接收端先同时接受新旧键 → 发送端切到新键 → 等旧签名在每个接收端都已过期且在途验证结束 → 接收端移除旧键”；密钥泄漏时不留新旧双接受窗口。完整序列与等待时长的推导在 [webhook 支线](#42.%20%E6%94%B6%E5%88%B0%20webhook%20%E6%97%B6%EF%BC%8C%E6%80%8E%E6%A0%B7%E9%AA%8C%E8%AF%81%E6%9D%A5%E6%BA%90%E3%80%81%E8%AF%86%E5%88%AB%E9%87%8D%E5%A4%8D%E6%8A%95%E9%80%92%E5%B9%B6%E5%8F%AF%E9%9D%A0%E5%8F%97%E7%90%86%EF%BC%9F)，本章只负责“每一步都要替换对应的任务”。

> [!info]- 实例：ECS 注入 Secrets Manager 密钥与审计（核对于 2026-11-12）
> ECS `valueFrom` 可以引用完整 secret、其中的 JSON key、version-stage 或 VersionId；不指定 stage 或 VersionId 时默认读取 `AWSCURRENT`，两种版本选择不能同时指定。Linux Fargate 注入特定 JSON key 或版本要求平台版本 1.4.0 或更高，注入完整 secret 至少要 1.3.0。Secret 在 task 启动时注入，移动 staging label 不会更新运行中任务的环境变量，必须启动新 task 或强制服务滚动部署。
>
> 把 Secret 读取与业务 API 调用分开审计。`GetSecretValue` 会产生 CloudTrail 事件，可以查哪个授权主体请求了哪个 Secret ARN，但不能假设事件里带 taskArn 或 API 响应中的 VersionId；API 响应本身含 VersionId，SecretString/SecretBinary 不进入 CloudTrail。要证明每个运行中的 task 实际解析了哪个版本，就固定 VersionId，或使用平台确实提供的非敏感解析版本证据；只凭任务定义修订和标签移动时间线，断言不了竞态期间每个 task 读到哪一版。应用用 task role 调用 AWS API 的 CloudTrail 会话可带 taskArn，但这条业务调用审计替代不了 Secret 注入审计；审计轨迹也不能单独证明 IAM 策略和对象前缀已经最小化。

### 预签名下载 URL 是持有者凭据

API 可以在每次下载时重新授权，从存储读取文件再流给浏览器。文件大或下载时间长时，API 要为每个下载保留连接并转发全部字节。预签名 URL 保留首次授权，把文件传输交给对象存储。只有任务结果和对象引用已持久、API 已按当前用户授权，才签发短期 URL。这样省掉 API 转发，但同一 URL 有效期间可被重复使用。若要求每次下载都实时检查用户权限，继续通过应用代理即可。

图的上半部分用于找 API 在哪一步核对用户身份和报表授权。下半部分从签发 URL 接上，沿浏览器的第二次 HTTPS 请求找文件实际由谁返回。

![应用请求经可选 CDN 与负载均衡器到达私有 API；签名下载是另一条 HTTPS 路径，浏览器直达对象存储端点，端点可达与对象策略放行都要成立。](../../engineering-foundations/practice/resources/runtime-network-and-identities.svg)

这个 URL 是 bearer token (持有者令牌)：谁拿到谁就能用，不能当成可以公开缓存的普通地址。它有三个容易被误解的性质：

- **它按签发者的权限授权，而不是按用户。** 应用撤销用户的业务权限，不会撤销已经签发的 URL。所以有效期要短，签发前的授权检查不能省。
- **它在有效期内可以重复使用。** 实际有效期还不超过签发所用临时凭据的到期时间；这些凭据被撤销、删除或停用，URL 也随之失效。
- **“对象私有”不等于“浏览器连不上”。** 浏览器必须能到达被签名的对象存储端点，资源策略也要允许这个请求上下文；若策略只允许来自指定 VPC endpoint 的请求，没经过该端点的浏览器即使签名正确也会被拒绝。

浏览器网络不能直达对象存储时，可以经应用代理或配置私有源站的 CDN 提供下载。CDN 还需要单独设置签名访问、私有源站和缓存策略，保证用户不能绕过 CDN 直接访问源对象；不能照搬公共静态文件的缓存规则，CDN 签名 URL 与对象存储签名 URL 的签名方式也不是一回事。

> [!info] 实例：Amazon S3 与 CloudFront（核对于 2026-11-12）
> 本例的对象存储是 Amazon S3。worker 的 task role 只需写指定的报表对象前缀，IAM 策略还应限定目标 bucket、前缀和动作；签发下载 URL 的 API task role 需要对目标对象有 `GetObject` 权限。经 CloudFront 分发私有对象时，用其 signed URL 或 signed cookie，并限制直达源站的路径。

### 组件信号只说明组件

下面把需要发现的故障与信号对应起来。用户说导出迟迟没有结果时，这些信号能帮助值班人判断卡在发布、排队、执行还是下载。

| 组件 | 要发现的故障 | 观察信号 | 成本与限制 |
|---|---|---|---|
| 负载均衡 / 网络 | 错路由、无健康目标、出站受阻、证书过期 | 请求错误、连接失败、健康目标数 | 请求与字节、网络地址转换、数据传输 |
| 计算服务 | 启动失败、崩溃循环、CPU 或内存饱和、扩容慢 | 就绪实例、CPU/内存、重启次数、请求排队 | 最低副本与运行时间；扩容不是瞬时容量 |
| 数据库 | 连接耗尽、锁等待、I/O 或存储、故障切换 | 连接池等待、连接数、查询时延、锁 | 计算、存储、I/O、备份保留 |
| 对象存储 | 权限错误、路由故障、对象意外公开、无限保留 | API 错误、对象增长、下载量 | 存储、请求、生命周期、复制、出站流量 |
| outbox relay | relay 停摆、确认缺失、待发意图反复重试 | 最老待发意图的年龄、认领过期数、发布确认失败 | relay 运行时间、数据库扫描与发布请求 |
| 队列 / worker | 重复或延迟投递、毒消息、积压上升、执行槽耗尽、过期租约被接管 | 最老消息年龄、队列深度、未确认数、死信队列、执行槽占用、过期租约与恢复结果 | 消息保留、worker 计算、积压排空与孤儿对象清理 |

这些信号只反映平台和组件的状态。CPU 不高不证明报表 42 能被正确读取；队列有消费者不代表报表已经生成；relay 停摆时，broker 队列深度看起来反而“正常”，所以要盯最老待发意图的年龄。组件信号要连到用户结果上才有意义。

### 交给下一步的是什么

到这里，`d-new` 的每个角色都有了明确的运行形态、探针、停止顺序、网络身份和凭据，平台能启动、探测和替换它们。但平台说“就绪”、组件信号全绿，都还没有回答用户关心的事：`user-17` 能否在 400 ms 内读到报表，导出能否按时完成。下一章先把这些用户结果定义成可计数的 SLI，再决定还能不能放量：见 [SLI、SLO 与错误预算](#59.%20%E6%80%8E%E6%A0%B7%E7%94%A8%E7%94%A8%E6%88%B7%E7%BB%93%E6%9E%9C%E8%A1%A1%E9%87%8F%E4%B8%80%E4%B8%AA%E6%9C%8D%E5%8A%A1%EF%BC%8C%E5%B9%B6%E5%86%B3%E5%AE%9A%E8%BF%98%E8%83%BD%E4%B8%8D%E8%83%BD%E6%94%BE%E9%87%8F%EF%BC%9F)。

> [!info]- 来源
> - **Lambda 的单次调用与持久执行时限**：[AWS Compute Blog, Announcing 30-minute timeout for on-demand AWS Lambda Event Functions](https://aws.amazon.com/blogs/compute/announcing-30-minute-timeout-for-on-demand-aws-lambda-event-functions/)，2026-11-19，Table 1 和 Kafka 映射例外；[Configure Lambda Event Function timeout](https://docs.aws.amazon.com/lambda/latest/dg/configuration-timeout.html) 说明调用方等待期限及其他映射限制；环境复用见 [Lambda execution environment lifecycle](https://docs.aws.amazon.com/lambda/latest/dg/lambda-runtime-environment.html) 的 “Invoke phase”。核对于 2026-12-02。
> - **探针语义与 EndpointSlice 条件**（“平台怎样判断进程可以接流量”）：Kubernetes v1.37 文档，[Liveness, Readiness, and Startup Probes](https://kubernetes.io/docs/concepts/workloads/pods/probes/)、[EndpointSlice conditions](https://kubernetes.io/docs/concepts/services-networking/endpoint-slices/#conditions)、[Deployment API](https://kubernetes.io/docs/reference/kubernetes-api/apps/deployment-v1/)，核对于 2026-11-12。探针文档正文说 EndpointSlice 控制器“移除”Pod IP；v1.37.1 控制器的 [`podToEndpoint`](https://github.com/kubernetes/kubernetes/blob/v1.37.1/staging/src/k8s.io/endpointslice/utils.go#L33-L53) 实际保留地址并写入 `ready: false`，本章按 API 对象行为描述。
> - **Pod 终止与摘流并发**（Kubernetes 停止顺序实例）：Kubernetes v1.37，[Pod Lifecycle](https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/)、[EndpointSlice conditions](https://kubernetes.io/docs/concepts/services-networking/endpoint-slices/#conditions)，核对于 2026-11-12；删除 Pod 时 EndpointSlice 更新与 kubelet 本地终止同时开始，全部端点终止时可路由到 `serving && terminating` 端点。
> - **ECS 停止顺序与超时**（ECS 停止顺序实例）：AWS，[ECS task lifecycle](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/task-lifecycle-explanation.html)（配置目标组时 DEACTIVATING 先注销）、[ContainerDefinition API](https://docs.aws.amazon.com/AmazonECS/latest/APIReference/API_ContainerDefinition.html)（`stopTimeout`；Fargate 默认 30 秒、最大 120 秒；EC2 上 agent 默认），核对于 2026-11-12。
> - **PM2 信号与截止时间**（PM2 实例 callout）：PM2，[Cluster Mode](https://pm2.keymetrics.io/docs/usage/cluster-mode/)（reload 失败回退 restart）、[Graceful Start/Shutdown](https://pm2.keymetrics.io/docs/usage/signals-clean-restart/)（默认 `SIGINT`，`kill_timeout` 1.6 秒后 `SIGKILL`）、[Environment Variables](https://pm2.keymetrics.io/docs/usage/environment/)（`PM2_KILL_SIGNAL`），核对于 2026-11-12。
> - **工作负载角色、Secret 注入与任务隔离**（“每个运行角色拿着哪种凭据”“注入的密钥要替换任务才会更新”及 ECS 实例）：AWS，[ECS task IAM role](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/task-iam-roles.html)、[Task execution IAM role](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/task_execution_IAM_role.html)、[IAM roles best practices](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/security-iam-roles.html)、[Pass Secrets Manager secrets through environment variables](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/secrets-envvar-secrets-manager.html)（版本引用规则、平台版本要求、需强制新部署），核对于 2026-11-12；AWS SDK，[Standardized credential providers](https://docs.aws.amazon.com/sdkref/latest/guide/standardized-credentials.html)、[Container credential provider](https://docs.aws.amazon.com/sdkref/latest/guide/feature-container-credentials.html)，核对于 2026-11-12。
> - **Secret 读取审计**（ECS 注入与审计实例）：AWS，[GetSecretValue API](https://docs.aws.amazon.com/secretsmanager/latest/apireference/API_GetSecretValue.html)（响应含 VersionId，Secret 值不写入 CloudTrail，客户自管 KMS key 需 `kms:Decrypt`）、[CloudTrail entries for Secrets Manager](https://docs.aws.amazon.com/secretsmanager/latest/userguide/cloudtrail_log_entries.html)，核对于 2026-11-12；API 响应字段不等于 CloudTrail 事件字段。
> - **HMAC 是共享密钥构造**（凭据一节）：IETF，[RFC 2104](https://www.rfc-editor.org/rfc/rfc2104.html) §2；签名与验证依赖同一密钥，RFC 不规定 webhook 的 keyId、请求字段或时间期限。
> - **预签名 URL、VPC endpoint 策略与私有 CDN 内容**（“预签名下载 URL 是持有者凭据”）：Amazon S3，[Download and upload objects with presigned URLs](https://docs.aws.amazon.com/AmazonS3/latest/userguide/using-presigned-url.html)、[Controlling access from VPC endpoints with bucket policies](https://docs.aws.amazon.com/AmazonS3/latest/userguide/example-bucket-policies-vpc-endpoint.html)；Amazon CloudFront，[Serve private content with signed URLs and signed cookies](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/PrivateContent.html)、[Restrict access to files](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/private-content-overview.html)，核对于 2026-11-12。
> - **队列取消与归还**（停止一节中 worker 的预取投递）：RabbitMQ 4.4，[Consumers: Cancelling a consumer](https://www.rabbitmq.com/docs/consumers#cancelling-a-consumer-unsubscribing)、[Negative Acknowledgement and Requeuing](https://www.rabbitmq.com/docs/confirms#consumer-nacks-requeue)，核对于 2026-11-12；细节在队列确认章。
## 59. 怎样用用户结果衡量一个服务，并决定还能不能放量？

沿用主线五的案例。`d-new` 已在生产启动，[运行时章](#58.%20%E6%9C%8D%E5%8A%A1%E8%AF%A5%E8%B7%91%E5%9C%A8%E5%93%AA%E7%A7%8D%E8%BF%90%E8%A1%8C%E6%97%B6%E4%B8%8A%EF%BC%8C%E5%B9%B3%E5%8F%B0%E6%80%8E%E6%A0%B7%E5%90%AF%E5%8A%A8%E3%80%81%E6%8E%A2%E6%B5%8B%E5%92%8C%E5%81%9C%E6%AD%A2%E5%AE%83%EF%BC%9F)的就绪探针让它有资格接请求。决定给它多少流量，还要知道 `user-17` 能否及时读到报表 42、`user-29` 能否得到正确的拒绝，以及导出能否按时生成和下载。本章把这些用户结果写成可计数的 service level indicator (服务等级指标，SLI)，交给下一章判断是否加流。

一次读取在同一个请求里出结果，导出则先受理，再由 worker 完成，最后由用户下载。先给这些动作选对计数单位和时间边界，再从结果判断长期可靠性和当前这一轮发布。全章用合成数据演算阈值与门禁。

### 先决定数什么：request、job、attempt

假设 `user-17` 发起导出，首次受理已提交，客户端没收到响应，于是用同一个幂等键重试。API 看到了两次 request (请求)，数据库只创建了一个 job (任务)。若 worker 先后成功领取了两次，才有两个 attempt (执行尝试)。选哪个单位作分母，取决于是在问接口是否可靠、用户有没有拿到导出，还是执行为什么变慢。

| 单位 | 怎样计数 | 用来判断什么 |
|---|---|---|
| request | 每次到达已定义服务边界且符合条件的 API 调用，含重试和无响应 | 按该 API 的用户结果判好坏 |
| job | 每个唯一的 job ID 一次，受理事务提交时计入，即使 `202` 响应丢了 | 到自己的完成期限时判定成功、失败或仍未完成 |
| attempt | worker 每次在数据库里成功领取一次 | 诊断执行耗时、重试和资源占用 |

本例每个 job 最多 3 次 attempt（首次也算一次）。只有数据库里的领取事务提交了，才开始一轮 attempt；broker 的重复投递只是唤醒 worker 的线索，不算新的 attempt。这三种单位来自主线四：job 和 attempt 的定义在[条件领取与栅栏章](#43.%20%E6%80%8E%E6%A0%B7%E9%A2%86%E5%8F%96%E4%BB%BB%E5%8A%A1%EF%BC%8C%E5%B9%B6%E9%98%B2%E6%AD%A2%E6%97%A7%20worker%20%E6%94%B9%E5%86%99%E6%8C%81%E4%B9%85%E7%8A%B6%E6%80%81%EF%BC%9F)，同一请求重放为什么指向同一个 job 在[未知结果与重试章](#40.%20%E5%86%99%E8%AF%B7%E6%B1%82%E8%B6%85%E6%97%B6%E5%90%8E%EF%BC%8C%E6%80%8E%E6%A0%B7%E6%9F%A5%E6%B8%85%E7%BB%93%E6%9E%9C%E5%B9%B6%E5%AE%89%E5%85%A8%E9%87%8D%E8%AF%95%EF%BC%9F)。

### SLI、SLO、SLA 各是什么

- **SLI** 测量一项明确的用户结果，例如“读请求在 400 ms 内得到与授权关系一致的结果的比例”。
- **service level objective (服务等级目标，SLO)** 是团队给某个 SLI 定的内部目标值，例如“30 天内 99.5%”。
- **service level agreement (服务等级协议，SLA)** 是带对外承诺和违约后果的约定。把内部阈值换个名字，并不会变成 SLA。

一个 SLI 不能只写“成功率”。它至少要规定五样东西：测量边界（在哪一层观察）、分母（哪些事件入选）、好事件（什么算好）、时间窗口、数据延迟（多久之后的数才算齐）。另外，按请求加权的汇总值不能证明每个 region (区域) 或用户群的体验一致，必要时按稳定、取值有限的维度（如区域）分开查看。

### 读取 SLI：按授权关系判好坏

**分母**：每次进入 API 的 `GET /v1/accounts/{account_id}/reports/{report_id}`，前提是可信的身份层已确认调用主体、报表 ID 格式有效。身份服务在确认主体之前的失败，另计入入口认证 SLI。

**好事件**：API 在 400 ms 内给出与授权关系一致的结果。`user-17` 是 acct-17 成员，读报表 42 应得到 `200` 和预期报表；`user-29` 属于另一个账户 acct-29，无论经哪个账户路径请求 42，都应得到与不存在的报表 43 相同的通用 `404`。所以 `404` 是好是坏，取决于主体和资源的关系，不能只按状态码分类。

未满足好事件条件的合格请求都计为**坏事件**。例如无响应、超过 400 ms 才返回，或无权读取却得到 `200`。最后一种正是本主线修复的缺陷。只按全局主键取数时，`user-29` 经 `GET /v1/accounts/acct-29/reports/42` 读到 acct-17 的报表 42，得到 `200`。

入口保留每次合格请求的时间、路由模板、区域和是否响应。能把请求与实际处理实例关联时，再记录对应的镜像摘要。无响应算坏事件，摘要未知的事件也留在整体分母里。

下文的算例假设每条响应的授权和内容判定都已知。真实系统通常先从入口获得状态码和耗时，把它们作为代理信号，再用 `user-17`、`user-29` 两个受控身份和已知报表标记检验正文与授权。若要用精确的读取 SLI 给每条真实响应判好坏，就需要同样可信的逐条判定证据。这里的计时止于 API 响应发出。

### 受理 SLI：请求与 job 分开数

导出的受理用主线四的例子：`POST /v1/accounts/acct-17/reports`，`Idempotency-Key: export-demo-415`，受理后返回 `202` 和 `Location: /v1/jobs/job-demo-731`。

**请求分母**：每次进入导出 API 的调用，前提是身份已确认、调用主体对 acct-17 有 `report:export`、请求格式有效。同一幂等键的每次重试各算一次请求。

**job 分母**：首次有效请求在同一个数据库事务里提交 job、outbox 待发意图和一个等待槽，才产生一个 accepted job（202 承诺的内容见[持久受理章](#41.%20%E8%80%97%E6%97%B6%E4%BB%BB%E5%8A%A1%E6%80%8E%E6%A0%B7%E6%8C%81%E4%B9%85%E5%8F%97%E7%90%86%EF%BC%8C%E5%94%A4%E9%86%92%E6%B6%88%E6%81%AF%E6%80%8E%E6%A0%B7%E8%A1%A5%E6%8A%95%EF%BC%9F)；本例要求 `202` 之前已持久化，比 HTTP 规范对 `202 Accepted` 的通用语义更严格）。job 是否存在以数据库提交为准，与响应是否送达无关；正常返回的 `202` 只是服务看到提交成功后发给客户端的证据。

接着看刚才的重试。`export-demo-415` 最终指向 `job-demo-731`，只要首次受理已经提交，完成率以后就要数这个任务。两次 HTTP 往返怎样算，要分别看服务边界内的结果。这里的请求指纹用于确认重试提交了与原请求相同的内容。

- 同一幂等键、同一请求指纹的重放，正确行为是指向原 job 并返回其当前状态：算一条好请求，不增加 job 数，也不占新的等待槽。
- 明确返回 `429`（速率限制）或 `503`（等待槽满）：算坏请求，但按约定不创建 job。
- 在本 SLI 的服务边界内观察到超时或无响应：坏请求。服务已经返回、之后才发生的客户端网络断开，不计入这个 SLI。
- 同一幂等键却带不同正文：客户端违反约定，单独计数，不进可靠性分母。

没收到 `202` 不能推断任务未受理；客户端该怎样用原键原正文重放、取回同一个 job，在[未知结果与重试章](#40.%20%E5%86%99%E8%AF%B7%E6%B1%82%E8%B6%85%E6%97%B6%E5%90%8E%EF%BC%8C%E6%80%8E%E6%A0%B7%E6%9F%A5%E6%B8%85%E7%BB%93%E6%9E%9C%E5%B9%B6%E5%AE%89%E5%85%A8%E9%87%8D%E8%AF%95%EF%BC%9F)。

### 完成 SLI：测的是提交确认时刻

**分母是 job**：每个已提交的唯一 job 只计一次，投递、重试和 attempt 都不增加分母。任务成功指 `succeeded`、结果对象引用和 `report.ready` outbox 在同一事务中原子提交。本例的业务目标是受理后 2 分钟内生成并提交结果。

业务目标从受理事务实际提交算到成功事务实际提交。应用可直接观察的是 `COMMIT` 成功响应，为了给两次观察取同一个时钟上的时间，本例在各自收到响应后向同一数据库查询 `clock_timestamp()`。两次取值分别记为 `accepted_commit_confirmed_at` 和 `succeeded_commit_confirmed_at`。完成 SLI 用受理确认的取值作为起点，成功确认的取值作为终点，限时 2 分钟。

把受理实际提交当作第 0 秒。若成功在第 121 秒提交，受理确认在第 10 秒采到，成功确认在第 122 秒采到，观测间隔就是 `122 − 10 = 112` 秒。业务实际超过 120 秒，这个观测结果仍会计好。两边的延迟关系反过来时，观测也可能高估。极端情况下采集次序颠倒，算出的负值只反映确认的采集顺序，按本例的“成功确认已在期限内出现”仍满足条件。要考核实际提交间隔，需要另外取得权威的提交时刻。

> [!info] 实例：PostgreSQL 里哪个时间是提交时刻（PostgreSQL 18，核对于 2026-11-12）
> 事务内还可能在记下 `accepted_at` 或 `succeeded_at` 后等锁。`now()` 记的是事务开始时间，`clock_timestamp()` 记的是取值那一刻。若要按库内记录计量，可开启 `track_commit_timestamp`，按事务 ID 用 `pg_xact_commit_timestamp` 查询提交记录的时间。这个时间在 WAL 刷盘前取得。设置默认关闭，启用后的历史也会被清理，因此需要及时采集并关联事务 ID。若目标衡量调用方何时收到确认，就继续用确认口径。

### 成熟窗口：只数已经到期的 job

只统计已经成功或失败的任务，会漏掉仍在排队的任务。队列越堵，分母反而越小。这里给每个 job 一个观测期限 `due = accepted_commit_confirmed_at + 2 min`，到期后才判好坏。结束于 `T`、长度为 `W` 的窗口按 **due** 收任务，左开右闭，也就是 `T−W < due ≤ T`。下图的窗口是 `(11:50, 12:00]`。先看每个任务的竖线 `due` 落不落在蓝色窗口内，再看成功确认的红点有没有越过自己的竖线。

![12:00 结束的十分钟窗口左开右闭：11:57:00 受理的任务 due 11:59:00 在窗口内，11:59:01 才成功，计坏；11:58:00 受理的任务 due 12:00:00 落在右闭端，12:00:01 成功，计坏；11:59:30 受理的任务虽在窗口内受理，due 12:01:30 在窗口外，不进分母。](../../engineering-foundations/practice/resources/sli-mature-window.svg)

- 好事件：`succeeded_commit_confirmed_at ≤ due`。坏事件：`failed`、`cancelled`、到期仍为 `queued` 或 `running`，以及过了期限才成功。本例把受理后的取消也算未完成；若要排除用户主动取消，要另行定义可审计的取消来源和分母规则。
- 期限未到的任务暂不进分母，但要同时观察其中最老任务已经等了多久。
- 图中的“坏”只针对确认口径的 SLI：用时 121 秒推不出物理提交也晚了 1 秒；即使第二个任务事务内的 `succeeded_at` 写的是 11:59:59，也不改变本口径。

第 2 个任务在 12:00 到期，所以属于这个窗口。即使它在 12:00:01 成功，也已经超过自己的期限。实际结算时还要考虑采集延迟。时钟到达 `T` 时，早于 `T` 的确认可能还在路上。本例等 watermark (事件时间完整水位) 确认已收齐截至 `T` 的事件，再同数据库到期任务逐一核对。确认和任务都在同一份权威数据中时，可以在窗口关闭后用一致查询结算。缺受理确认时期限未知，门禁保持当前流量。确认到期且已收齐数据仍找不到按时成功记录，才按这个窗口计坏。

### 下载与通知各需要自己的 SLI

完成 SLI 只说明按时观察到了成功提交，不说明用户拿到了文件：

- **下载**：分母是通过身份与资源授权的下载旅程。本例先经 `GET /v1/jobs/job-demo-731/result` 获取 URL，再由浏览器访问对象存储。好事件要求在约定时间内收到结果引用对应的文件。因此要取得能关联到首次下载请求的文件传输证据，或用走完整路径的受控客户端测量。若只观察到 URL 签发，能计量的是签发成功率。文件大小差别大时按大小分组设时限。路径见[预签名下载](#%E9%A2%84%E7%AD%BE%E5%90%8D%E4%B8%8B%E8%BD%BD%20URL%20%E6%98%AF%E6%8C%81%E6%9C%89%E8%80%85%E5%87%AD%E6%8D%AE)。
- **通知**：`report.ready` 还在等 relay 发布，并不撤销已提交的成功。若产品承诺通知必达，就另设通知投递 SLI。broker 确认或消费者 ACK 只说明消息交接到了哪一步（见[队列确认章](#44.%20%E5%8F%91%E5%B8%83%E7%A1%AE%E8%AE%A4%E3%80%81%E6%B6%88%E8%B4%B9%E8%80%85%E7%A1%AE%E8%AE%A4%E5%92%8C%E4%B8%9A%E5%8A%A1%E5%AE%8C%E6%88%90%E5%90%84%E8%AF%81%E6%98%8E%E4%BB%80%E4%B9%88%EF%BC%9F)）。

若报表包含模型生成的内容，HTTP 可用性和任务完成率只衡量服务有没有交付；内容质量要单独评估，不混进同一个 SLI，见 AI 部分的[生产 trace 与指标分母](../../ai-engineering/evaluation-and-release/production-traces-and-metric-denominators.md)。

### 错误预算：长期目标允许多少坏事件

SLO 再进一步，就能算出 error budget (错误预算)。本例读取 SLO 是 30 天 99.5%。若窗口内有 10,000 个合格读请求，其中 9,940 个在 400 ms 内给出了正确结果：

- SLI 为 `9,940 ÷ 10,000 = 99.4%`。
- 允许的坏请求数是 `(1 − 0.995) × 10,000 = 50`。
- 实际坏请求 60 个，超预算 10 个，即用掉了 `60 ÷ 50 = 120%` 的预算。

直接对坏事件率设阈值，适合只看一条固定口径的路径。跨目标比较时，同样的 0.6% 对 99% 的 SLO 尚在预算内，对本例 99.5% 的 SLO 却会超支。burn rate (错误预算消耗率) 用各自容许的坏事件率做分母。这里 `0.6% ÷ 0.5% = 1.2`。若请求量平稳且坏事件率维持在 0.6%，预计 30 天的预算会在第 `30 ÷ 1.2 = 25` 天用完。

短窗口里，一小阵错误就能抬高比率，累计损失却可能很少。长窗口里，故障已修复，旧错误还可能继续触发告警。Google SRE Workbook 把两者组合起来，例如一小时和五分钟的消耗率都超过同一阈值才告警。长窗判断累计消耗，短窗恢复后就能复位。代价是维护两组窗口和样本条件。若单窗的触发与复位已经满足值班需要，可以继续用单窗。

### 金丝雀门禁用分钟级窗口

30 天的目标用来跟踪长期预算；金丝雀决策要在分钟级做出，等不到 30 天结束。本例的发布门禁：

- **统计对象**：按目标摘要、路由模板和区域分别统计。
- **样本条件**：滚动 10 分钟窗口内至少有 100 个合格读请求。
- **止损条件**：满足样本条件时，好事件比例低于 99%，并**持续 5 分钟**。“持续 5 分钟”定义为每分钟评价一次，从 `t` 到 `t+5` 的六个评价点都满足样本数和比例条件。

相邻的 10 分钟窗口会重叠，同一条坏请求可以影响多个评价点。只观察到一个 `98/100` 时先保持当前流量，继续观察到第六个评价点才可能满足持续止损。看到 `99/100`，也只是达到比例门槛，仍须通过身份和正文检查。[金丝雀章](#60.%20%E6%96%B0%E7%89%88%E6%9C%AC%E6%80%8E%E6%A0%B7%E9%80%90%E6%AD%A5%E6%94%BE%E9%87%8F%EF%BC%8C%E5%87%BA%E9%97%AE%E9%A2%98%E6%97%B6%E8%83%BD%E6%92%A4%E5%9B%9E%E4%BB%80%E4%B9%88%EF%BC%9F)把这两个判断接到当轮的放量动作。

告警要附上好与坏事件数、分母、窗口、摘要、路由与区域，以及指标和追踪的查询链接，让值班人能核对门槛是否基于同一个 SLI。导出完成率另按成熟 job 窗口计数，同时看未成熟 job 中最老任务的等待时长，以免“完成率还没变差”掩盖排队正在变长。

告警里的分母、窗口和摘要也是[用 Codex 调查读取异常](#%E5%91%8A%E8%AD%A6%E8%A7%A6%E5%8F%91%E5%90%8E%EF%BC%8CCodex%20%E8%83%BD%E6%8A%8A%E8%B0%83%E6%9F%A5%E6%8E%A8%E8%BF%9B%E5%88%B0%E5%93%AA%E4%B8%80%E6%AD%A5%EF%BC%9F)的输入。值班人据此复核报告中的影响与止损建议。

### 金丝雀不能和稳定版合在一起评估

新版本只承担一小部分流量，合并统计会把它的问题平均掉。设同一路由、同一区域、同一窗口里，`d-new` 是 `98/100`，稳定版 `d-old` 是 `900/900`：

- `d-new` 自身是 98%，低于 99% 的门槛；
- 合并后是 `998/1,000 = 99.8%`，看起来完全健康。

`d-old` 的 900/900 来自[已开启入口隔离](#%E5%B0%B1%E7%BB%AA%E4%B9%8B%E5%90%8E%E3%80%81%E5%BC%80%E6%B5%81%E4%B9%8B%E5%89%8D%EF%BC%9A%E7%94%9F%E4%BA%A7%E5%86%92%E7%83%9F%E6%A3%80%E6%9F%A5)后实际交给它处理的合格请求。预检直接拦下的请求由入口记录和核验。这样可以分别查稳定版处理得怎样，以及隔离是否真的挡住了越权读取。

所以门禁只统计能归因到目标摘要的请求（多平台发布还要归到实际运行的平台子摘要）。归不到摘要的无响应请求仍留在总分母里，但它们不能当作目标版本的健康样本，发布判断应保持不放量。判断恢复时也用同样的口径：看变更后实际运行的摘要，用新的时间窗口。

### 交给下一步的是什么

本章产出了一组可以下结论的度量：读取、受理、完成、下载各自的分母和好事件，按成熟窗口判定的完成率，30 天错误预算，以及按摘要分开统计的分钟级门禁。下一章用它们回答：`d-new` 开放首轮小流量之前要做什么检查，每一轮怎样在加流、保持和止损之间判定，出问题时又能撤回什么，见[金丝雀放量与回退](#60.%20%E6%96%B0%E7%89%88%E6%9C%AC%E6%80%8E%E6%A0%B7%E9%80%90%E6%AD%A5%E6%94%BE%E9%87%8F%EF%BC%8C%E5%87%BA%E9%97%AE%E9%A2%98%E6%97%B6%E8%83%BD%E6%92%A4%E5%9B%9E%E4%BB%80%E4%B9%88%EF%BC%9F)。

> [!info]- 来源
> - **用户结果型 SLI、错误预算与 burn rate 告警**（“SLI、SLO、SLA 各是什么”“错误预算：长期目标允许多少坏事件”“金丝雀门禁用分钟级窗口”）：Google SRE Workbook，[Implementing SLOs](https://sre.google/workbook/implementing-slos/)、[Alerting on SLOs](https://sre.google/workbook/alerting-on-slos/)（burn rate 定义与多窗口告警），核对于 2026-11-12。本章的 30 天、400 ms、99.5%、2 分钟与 10 分钟/100 个/99%/5 分钟是合成教学数字，不是该书的统一建议。
> - **`202 Accepted` 的通用语义**（“受理 SLI：请求与 job 分开数”）：IETF，[RFC 9110](https://www.rfc-editor.org/rfc/rfc9110.html#section-15.3.3) §15.3.3，核对于 2026-11-12；通用语义不承诺操作最终成功，“提交后才回 202”是本例更强的应用合同。
> - **事务时间与提交时间**（PostgreSQL 实例）：[Current Date/Time](https://www.postgresql.org/docs/18/functions-datetime.html#FUNCTIONS-DATETIME-CURRENT)、[System Information Functions](https://www.postgresql.org/docs/18/functions-info.html)。PostgreSQL 18 的 `RecordTransactionCommit` 先取时间、生成提交 WAL，再按配置决定何时刷盘，见 [xact.c](https://github.com/postgres/postgres/blob/REL_18_STABLE/src/backend/access/transam/xact.c)。
> - **job、outbox 与等待槽的受理合同、成功提交的原子性**（受理与完成 SLI 的计数依据）：本领域主线四的持久受理、条件领取与队列确认三章；数据库是任务状态的权威。
## 60. 新版本怎样逐步放量，出问题时能撤回什么？

沿用主线五的案例。`d-new` 已在生产以获批的摘要启动并通过就绪探针，常规读取仍走稳定路径。[运行时章](#58.%20%E6%9C%8D%E5%8A%A1%E8%AF%A5%E8%B7%91%E5%9C%A8%E5%93%AA%E7%A7%8D%E8%BF%90%E8%A1%8C%E6%97%B6%E4%B8%8A%EF%BC%8C%E5%B9%B3%E5%8F%B0%E6%80%8E%E6%A0%B7%E5%90%AF%E5%8A%A8%E3%80%81%E6%8E%A2%E6%B5%8B%E5%92%8C%E5%81%9C%E6%AD%A2%E5%AE%83%EF%BC%9F)交来能接请求的实例，[SLI 章](#%E9%87%91%E4%B8%9D%E9%9B%80%E9%97%A8%E7%A6%81%E7%94%A8%E5%88%86%E9%92%9F%E7%BA%A7%E7%AA%97%E5%8F%A3)交来用户结果的判据。现在要确认生产里的修复确实有效，先给少量真实流量，再用每一轮的结果决定加流、保持还是止损。在开流前还要知道出了问题能往哪退。

### 就绪之后、开流之前：生产冒烟检查

**先处理稳定版。** 一发现 `d-old` 的越权缺陷，就先隔离受影响的路径。首轮即使把 10% 的 HTTP 流量给了 `d-new`，还有 90% 走稳定路径，仍需要这道保护。开流前要复验隔离和候选实际走的两条路径。

- **稳定路径。** 本例为交给 `d-old` 的读取加临时归属预检。在正常认证和成员检查后，若报表不属于路径里的账户，入口直接返回与报表 43 相同的通用 `404`。用 `user-29` 验证入口已拒绝这条请求，并在追踪中确认拒绝发生在旧版取数之前。在无法覆盖所有受影响路径时，先停用相关功能。
- **候选路径。** 把测试请求定向到 `d-new`，由候选自身的授权和取数逻辑处理，才能核实代码修复。

开放真实流量前，先做一次 production smoke test (生产冒烟检查)。经生产入口用两个受控身份测试。`user-17` 经 acct-17 读报表 42，应得到 `200` 和预期内容。`user-29` 经 acct-29 读 42 和不存在的 43，应得到相同的通用 `404`。从追踪确认两种身份都经正常认证、授权并命中了 `d-new`。

判断规则：

- 任一身份的结果错误：不开放流量，先定位业务错误。
- 追踪、版本或摘要证据缺失，或平台无法保证两条请求都命中 `d-new`：同样不开放，先补齐证据。
- 多平台发布：还要确认实例实际运行的平台子摘要等于该平台验收过的子摘要（见[晋级章](#%E5%A4%9A%E5%B9%B3%E5%8F%B0%E9%95%9C%E5%83%8F%E9%AA%8C%E6%94%B6%E7%9A%84%E6%98%AF%E5%93%AA%E4%B8%AA%E5%B9%B3%E5%8F%B0)）。
- 两条都通过，且上面的隔离已确认生效：才开放本例的首轮 10% 真实 HTTP 流量。10% 只是示意起点，不是通用比例。

三种检查各回答一个问题：readiness 说明平台可以发流量；冒烟检查验证目标版本的关键业务路径；之后的用户 SLI 按版本统计，说明真实用户经过它时结果如何。

兼容迁移从影子比较走到首轮金丝雀时，先用[独立验收证据](#%E6%8B%BF%E5%88%B0%E4%BB%80%E4%B9%88%E8%AF%81%E6%8D%AE%E6%89%8D%E4%BA%A4%E6%8E%A5%E7%94%9F%E4%BA%A7%E8%81%8C%E8%B4%A3%EF%BC%9F)确认关键契约，再按本节完成生产冒烟和隔离检查，才把少量真实请求及相应业务写入交给候选。

### 每一轮怎样判定：加流、保持、止损

版本通过预发布和生产冒烟后，可以一次切换所有实例。若实际流量才暴露连接池问题，所有用户都会同时碰到它。金丝雀保留稳定版，让一小部分真实请求先经过新版本，例如本例的 10%，再按同一口径对照。两版要暂时共存、保留足够的稳定版容量，并把结果归到实际处理它的摘要。可立即安全切回、影响有限的小改动，且测试已覆盖目标环境时，可以选择更短的发布路径。

确认新比例已经生效后，用这个比例下的窗口收集当轮证据。先用冒烟检查重验两个身份，确认追踪里的实际摘要，再看该摘要的合格请求、错误、耗时及依赖容量。worker 的消息年龄、未确认数和任务结果要按实际消费者另外核对。摘要或采样范围缺失时，保留当前比例继续取证。

先检查是否有明确的授权失败或其他止损信号，再看是否拿到了足以加流的证据。这样，即使汇总比例很高，发现跨账户泄露也会直接执行止损。

| 观察结果 | 动作 | 为什么 |
|---|---|---|
| 样本达到窗口要求、遥测完整、SLI 达到加流门槛、两个身份都命中新摘要并通过、依赖与任务信号在门槛内 | **加流**：按预定小步提高比例，每次都用目标版本的新窗口复核；到 100% 后检查最终窗口，全部门禁仍达标才结束放量 | 只有可归因到本轮版本、达到门槛的代表性结果，才能支持更多用户经过它 |
| 样本不足、身份测试未确认命中、业务测试未执行、遥测缺失或聚合延迟；或 SLI 低于加流门槛但未越过止损线 | **保持**当前比例，调查指标，补齐身份测试或版本遥测，拿到完整窗口再判 | 未达加流门槛就不能加流；没触发止损也不等于必须回退。不确定不记作成功 |
| 授权契约失败，或错误、延迟、依赖饱和、任务结果越过预定的止损线 | **止损**：停止加流，限制或移除问题版本的流量，检查安全候选，执行回退、隔离或前向修复 | 已确认的用户伤害不能靠尚未触发的告警门槛抵消 |

套用 [SLI 章的 10 分钟门禁](#%E9%87%91%E4%B8%9D%E9%9B%80%E9%97%A8%E7%A6%81%E7%94%A8%E5%88%86%E9%92%9F%E7%BA%A7%E7%AA%97%E5%8F%A3)，若只是第一次看到 `d-new` 为 `98/100`，先**保持**并调查。从这个点到 5 分钟后，若六个评价点都有至少 100 个合格请求且比例持续低于 99%，就进入止损。

![逐轮判定只用可归因到本轮摘要的证据：达标加流，未达标但未越线保持，越线或授权失败止损；回退或前向修复后都要复验摘要、配置、两个身份的结果和 worker。](../../engineering-foundations/practice/resources/application-deployment-decision.svg)

**低流量怎么办。** 10% 的流量在一个窗口内未必凑得够 100 个合格的 `d-new` 请求。若要把合成请求计入分母，就在度量定义里事先写明并单独标记，不能把反复运行的测试身份伪装成真实用户流量。低流量服务可以结合冒烟检查、依赖与任务信号，或改用更长但同样事先定义好的窗口。无论哪种，样本不足时都保持当前比例。

### HTTP 入口放量管不到 worker

上面的 10% 分的是 HTTP 新请求。某条导出请求即使由 `d-new` 受理，也可能由旧 worker 领取。发布 worker 时需要单独分配任务或切换消费者，再看哪一个摘要实际完成了任务。暂停旧消费者时，按[运行时章](#%E5%81%9C%E6%AD%A2%E6%97%B6%E5%90%84%E8%A7%92%E8%89%B2%E6%80%8E%E6%A0%B7%E5%85%B3%E9%97%A8)决定在途任务是排空还是交还，用队列年龄、确认和任务结果核对切换。

还有一条兼容性约束：发布期间，API、relay 和 worker 对数据库结构和消息字段的兼容期，必须覆盖所有已经受理的任务。队列里可能还有旧版本 API 受理、旧格式的消息，outbox 里可能还有尚未发布的旧意图；升级不能假定队列里只剩新版本消息。

### 回退前先确认目标当前安全、数据兼容、有容量

止损时，“回到上一个版本”并不总是安全。每次发布前要记下：当前稳定的镜像摘要、配置版本、入口路由比例、worker 部署状态、数据库结构版本和候选回退摘要；secret 只记版本或引用，不复制值；数据库变化和远端副作用要列出兼容条件。

回退目标要同时满足三个条件：

1. **当前安全。** 判断的对象是候选摘要和实际送流的路径。优先选择经过验证的安全版本。若要临时切回本例的 `d-old`，须先确认已验证的归属预检覆盖切流后所有受影响的读取，并在使用旧版期间持续有效。若没有可用的安全路径，就停用受影响的功能或消费，直到前向修复可用。
2. **与当前数据兼容。** 旧代码要能读写新版本运行期间写下的数据，见下一节。
3. **有容量。** 候选版本已运行、就绪且容量足够时，入口可以直接把新请求切回它、把问题版本的权重降到零；候选已下线或容量不足，就先按记录恢复准确的摘要和兼容配置、补足容量，等它就绪后再切流。

切流后先核对实际承接新请求的摘要和配置，再用两个身份复测。从追踪确认 `user-17` 的 `200` 由目标摘要返回。若回到受保护的 `d-old`，确认 `user-29` 的 `404` 来自入口预检且全量覆盖仍有效。若改用已修复的版本，则核对它自己的 `404`。任务结果、ACK 和队列年龄另按实际消费者复验。样本或遥测不足时维持当前的低风险状态，直到取得完整的恢复证据。

### 数据库结构怎样迁移才能回退：expand/contract

另看一次表结构改名，理解为什么回退还需要数据兼容。能安排停机时，可以让所有进程停止读写，一次改完表再换代码。滚动发布中直接把 `report_name_old` 改名为 `report_name`，旧进程就会失去原来的列。expand/contract (扩展/收缩) 先让两列共存，确认旧版退回时仍能读到最新值，再移除旧列。读下图时追踪每一步以哪一列为准，以及怎么让另一列追上。

![expand/contract 五个阶段：扩展时旧列是权威；先启用旧到新捕获再回填；新版同事务写两列，异步捕获时按暂停旧侧新写、排空、记水位、追平核对的顺序把权威切到新列；可回退窗口内新列的写入同步回旧列；所有进程和获准恢复的旧版本都不再用旧列后才删除旧列。](../../engineering-foundations/practice/resources/schema-expand-contract.svg)

跟着一行报表名走一遍。开始时只有旧列有值 `Service health`，扩展先加空的新列，此时旧列仍是读取和修改的依据。

- **捕获并回填。** 开始记录旧列的变更，再用旧值填新列。若回填早先读到 `Service health`，随后旧版把它改成 `Service status`，就要以版本判断或有序重放确保较新的值最后留在新列。否则一次慢回填就会覆盖后来写入。
- **切换权威。** 两列一次核对相同后，旧侧仍可能再有写入。若靠异步捕获，先暂停旧侧新写，等在途事务结束，记下最后一次提交在变更记录里的位置。捕获追平到这个位置，再核对数据并让新版以新列为准。图中的同事务方案可在事务边界切换，前提是所有写入都经过这一边界。
- **保留回退窗口。** 以新列为准后，继续把新列更新同步回旧列。要切回时，先排空并确认旧列追上，再把读写权威切回旧列。恢复旧侧写入之前，让旧到新的同步再次生效。
- **收缩。** 只有现行进程、未完成的任务和获准恢复的版本都已能使用新列，才能停同步并移除旧列。

捕获、回填、双写和反向同步的具体实现取决于数据库和业务写入模型；异步捕获必须定义提交顺序、水位和重放与重复处理的语义。独立迁移任务和锁只防止并发执行，不保证任务恰好执行一次；任务还需要版本记录、幂等批次、检查点和可恢复的步骤，重试前先核实部分批次的真实数据库状态。

### 平台自动回退与外部副作用

值班人可以看到新任务连续失败后手动停下部署。若这种失败经常表现为同样的启动或健康检查问题，平台可以按部署状态自动止损，减少等待人工确认的时间。自动动作的代价是预先确定可回退目标，并接受探针只覆盖平台可见的故障。风险主要在业务行为、或上次完成的版本已不能安全使用时，仍按本章前面的证据人工判定。

> [!info] 实例：Amazon ECS 部署断路器（核对于 2026-11-12）
> 在 ECS rolling deployment (滚动部署) 中，开启断路器后，任务持续无法进入 steady state (稳定状态) 并达到失败阈值时，平台判定部署失败、停止启动新任务。配置 rollback 且存在最近一个 `COMPLETED` 部署时，可以自动回到它。这里采用的是 ECS 滚动更新的接口约定；业务授权和 worker 结果仍用前面的入口与任务复验。

无论应用是否回退，都不会自动撤销已经提交的 job、已被引用的对象、已发出的邮件或已完成的支付。要恢复的外部效果必须有对应的补偿、幂等和审计边界；从数据库备份恢复可能丢掉备份之后的写入，是一个单独的数据恢复决策。发布版本、安全状态、数据兼容和外部效果要一起复核，才能确认止损完成。回退只撤回平台管理的那部分。AI 系统的发布单元是模型、提示词、工具等组成的版本组合，同一套判定在那里的应用见[AI 部署、放量与回滚](../../ai-engineering/evaluation-and-release/deployment-rollout-and-rollback.md)。

### 微前端：独立部署的前端怎样共存与回退？

这里回到[页面编辑器](#51.%20%E9%A1%B5%E9%9D%A2%E7%BC%96%E8%BE%91%E5%99%A8%E6%80%8E%E6%A0%B7%E5%BB%BA%E6%A8%A1%E6%96%87%E6%A1%A3%E3%80%81%E7%BC%96%E8%BE%91%E4%BC%9A%E8%AF%9D%E5%92%8C%E5%8F%91%E5%B8%83%E5%BF%AB%E7%85%A7%EF%BC%9F)看同一个兼容问题。新版可能保存旧版从未见过的节点属性，但旧版在回退之后还要打开并编辑同一份文档。这里 URL 中的 42 是编辑器的资产编号。

#### 先判断是否值得拆

micro-frontend (微前端) 把前端的一部分按业务或团队边界独立开发、集成和发布，集成方式可以是构建时组合、运行时加载，也可以是 iframe 或 Web Components。它是组织与部署边界，不是“把组件拆成多个项目”的同义词。

只有组件库、页面编辑器和资产管理分属不同团队、确实有各自的发布节奏、集成契约也稳定时，拆分才可能减少发布协调。若画布、检查器和资产面板由同一个团队一起发布，一个模块化应用通常更直接；若当前的问题是两处各存一份节点副本，拆成微前端只会把同步问题推给跨应用通信。运行时集成还会新增路由、深链、身份传递、样式隔离、依赖版本、可访问性、故障处理和监控等方面的契约，这些成本要由独立发布的收益抵消。

#### 外壳持有路由，按 cohort 分流

设编辑器入口要从 `/editor/assets/42?panel=inspector&node=heading-1` 逐步迁到 `/assets/42/edit?panel=inspector&node=heading-1`，由新版 `EditorV2` 接替旧版 `EditorV1`。shell (应用外壳) 持有顶级路由、公共导航和错误边界；新旧地址先并存，避免旧书签和历史项没有去向：

| 地址 | 外壳的选择 |
|---|---|
| 旧地址 | 迁移窗口内继续交给 V1 |
| 新地址，用户不在 cohort (灰度分组) 中 | 交给 V1，不显示空白占位页 |
| 新地址，用户在 cohort 中 | 加载 V2，显示加载或失败状态 |

这是一种契约选择；也可以让子应用共享同一个路由器，或在构建时组合，但不能让两个互不知情的路由器同时争抢浏览器历史。几条配套规则：

- **路由格式是跨应用契约。** 改路径或参数时，要更新所有链接来源和消费者；子应用通过明确的 `navigate()` 或同源链接请求跨边界导航。
- **服务端配合。** 对这些前端深链地址都返回外壳的 HTML，由前端路由接手；`/api/` 下的请求仍交给 API 服务。
- **URL 参数只是界面状态。** `node=heading-1` 是可恢复的选择，不是文档内容；文档加载后再与该修订的稳定节点 ID 对照，节点不存在就清除选择并照常显示，不把参数当成任意资源的读取入口。

深链里的 fragment 定位、`pushState`/`replaceState` 与 `popstate` 的细节，见前端的[导航历史与 URL 状态](../../frontend/browser/navigation-history-and-url-state.md)。子应用之间怎样传递身份、为什么同页加载的远程脚本不构成隔离，见[会话与浏览器边界章](#35.%20%E8%AF%B7%E6%B1%82%E6%80%8E%E6%A0%B7%E5%B8%A6%E4%B8%8A%E5%8F%AF%E4%BF%A1%E7%9A%84%E8%BA%AB%E4%BB%BD%EF%BC%8C%E6%B5%8F%E8%A7%88%E5%99%A8%E5%8F%88%E6%9B%BF%E6%9C%8D%E5%8A%A1%E5%AE%88%E4%BD%8F%E5%93%AA%E4%BA%9B%E8%BE%B9%E7%95%8C%EF%BC%9F)；这里只需记住，客户端“能显示这个路由”不代替服务端的逐次授权，授权拒绝也不能被误判成代码加载失败而静默切换版本。

#### 新旧版本并存时的数据兼容与回退

这与上面的 expand/contract 是同一个问题，只是数据在文档格式里：

- **新字段。** 假设 V2 给标题节点加了一个可选的样式字段。用 V1 打开同一份文档，改标题再保存，检查该样式是否还存在。若 V1 保存时只重建自己认识的字段，就得先让 V1 保留未知字段，或让这种文档继续交给 V2。
- **删除或改语义。** 要等旧版不再负责读写这些文档。
- **加载失败的回退。** V1 能兼容当前文档、用户还未开始编辑时，可以把新地址映射回 V1。已有未保存的草稿时，先转换并交接草稿，或保留在当前编辑器并提示错误。

上线按路由逐步更换处理者：先验证外壳能加载两版并保持同一输入契约；再把新地址的一小组 cohort 交给 V2；检查直接深链与刷新、Back/Forward、未授权请求、V2 代码块加载失败、V1/V2 文档兼容与草稿保留，再扩大分流。V2 错误率越过预设门槛，就把新地址重新交给 V1。有效回退还要求 V1 的代码仍可加载、且兼容当前数据格式；只把流量开关拨回去，却没有旧代码或兼容格式，并不能恢复服务。构建资源的版本并存与缓存见[前端构建产物](../../frontend/delivery/build-pipeline-and-bundling.md)。

### 交给下一步的是什么

主线停在 `d-new` 进入金丝雀后的决策点，接下来[事故诊断与恢复](#62.%20%E5%8F%91%E5%B8%83%E5%90%8E%E7%94%A8%E6%88%B7%E7%BB%93%E6%9E%9C%E5%8F%98%E5%9D%8F%EF%BC%8C%E6%80%8E%E6%A0%B7%E4%BB%8E%E4%BF%A1%E5%8F%B7%E8%B5%B0%E5%88%B0%E6%A0%B9%E5%9B%A0%E5%B9%B6%E7%A1%AE%E8%AE%A4%E6%81%A2%E5%A4%8D%EF%BC%9F)会用指标走过一次实际止损。中间的[兼容迁移支线](#61.%20Agent%20%E6%89%BF%E6%8B%85%E5%A4%A7%E9%83%A8%E5%88%86%E7%BC%96%E7%A0%81%E5%90%8E%EF%BC%8C%E6%80%8E%E6%A0%B7%E7%BB%84%E7%BB%87%E4%B8%80%E6%AC%A1%E5%A4%A7%E8%A7%84%E6%A8%A1%E5%85%BC%E5%AE%B9%E8%BF%81%E7%A7%BB%EF%BC%9F)先假定原修复已经稳定，另外做一次导出迁移，看看正式放量之前怎样比较两版并收集独立验收证据。

> [!info]- 来源
> - **放量信号的窗口与门槛**（“每一轮怎样判定”）：本领域 [SLI 章](#59.%20%E6%80%8E%E6%A0%B7%E7%94%A8%E7%94%A8%E6%88%B7%E7%BB%93%E6%9E%9C%E8%A1%A1%E9%87%8F%E4%B8%80%E4%B8%AA%E6%9C%8D%E5%8A%A1%EF%BC%8C%E5%B9%B6%E5%86%B3%E5%AE%9A%E8%BF%98%E8%83%BD%E4%B8%8D%E8%83%BD%E6%94%BE%E9%87%8F%EF%BC%9F)的门禁定义；10 分钟、100 个与 99% 是合成教学值。
> - **全量切换与小流量金丝雀的影响面和评估代价**（“每一轮怎样判定”）：Google SRE Workbook，[Canarying Releases](https://sre.google/workbook/canarying-releases/)，Canarying、Release Engineering Principles。
> - **ECS 滚动部署断路器**（ECS 实例 callout）：AWS，[How the deployment circuit breaker detects failures](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/deployment-circuit-breaker.html)、[DeploymentCircuitBreaker API](https://docs.aws.amazon.com/AmazonECS/latest/APIReference/API_DeploymentCircuitBreaker.html)，失败阈值、停止启动任务和回退到 `COMPLETED` 部署。
> - **结构变更与代码变更解耦**（“数据库结构怎样迁移才能回退”）：AWS Whitepaper，[Blue/Green Deployments on AWS](https://docs.aws.amazon.com/pdfs/whitepapers/latest/blue-green-deployments/blue-green-deployments.pdf) §“Decoupling schema changes from code changes”、[Best practices for managing data synchronization and schema changes](https://docs.aws.amazon.com/whitepapers/latest/blue-green-deployments/best-practices-for-managing-data-synchronization-and-schema-changes.html)，核对于 2026-11-12。捕获变更、回填防覆盖、水位与反向同步的具体安排是按本例推导的通用做法，实际机制须匹配所选数据库与写入模型。
> - **微前端的收益、集成方式与成本；路由作为跨应用契约**（“先判断是否值得拆”“外壳持有路由，按 cohort 分流”）：Cam Jackson，[Micro Frontends](https://martinfowler.com/articles/micro-frontends.html)，2019-06-19，§Benefits、§Integration approaches、§Downsides、§[Cross-application communication via routing](https://martinfowler.com/articles/micro-frontends.html#Crossapplicationcommunicationviarouting)。
> - **客户端检查不代替服务端授权**（cohort 一节的授权提醒）：OWASP，[Micro Frontend Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Micro_Frontend_Security_Cheat_Sheet.html) §“Authorize Every Request on the Server”、[Input Validation Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Input_Validation_Cheat_Sheet.html) §“Client-only checks”，核对于 2026-11-12。
## 61. Agent 承担大部分编码后，怎样组织一次大规模兼容迁移？

工程师可以逐段移植代码，用现有测试、评审和小流量放量验收。能独立切换的小改动适合这样做。若要移植大量调用点，同时还在给旧版加功能，逐段迁移就要更久地维护两份实现。把紧密相连的步骤一起迁，又会增加一次验收的范围。

可以让 Agent (智能体) 承担移植和差异修复。工程师仍要确定兼容契约、评审和放量，还要为两版回放及差异裁决留出资源。Agent 能否节省时间，要看可验收的补丁产出与返工成本。

**案例。** 这条支线另设一次导出迁移，假定跨账户读取的修复版 `d-new` 已经稳定。它是对照版，迁移候选有自己的镜像摘要。团队希望降低导出的 CPU 开销，又要维持原来的用户结果。演练复用前面的用户和任务编号。`user-17` 导出 `acct-17` 的报表 42，API 持久受理后，幂等键 `export-demo-415` 对应任务 `job-demo-731`。worker (工作进程) 领取任务，把 CSV (逗号分隔值) 压缩成可下载的 gzip 文件。以下数据与计数用于演算。

### 换哪一段，调用方的哪些承诺要保住？

先用同一批任务比较原实现和局部替换的 CPU 开销。如果只换 CSV 编码器，新旧运行时可能每处理一行就要传一次数据，抵消编码本身变快的收益。可以改成按页传递，也可以把转换边界移到更上游。本例假定逐行交接的代价太高，于是在任务领取后把整段处理交给候选，包括复查授权、分页读取、编码和压缩。新边界的输入是已领取的任务，输出是待提交的文件和任务结果。API 受理、任务领取与正式提交继续使用既有协议。

负责人先写下要保留的行为和允许的例外。

- **调用方依赖的结果。** 相同的合法任务导出相同的列值与行序。失败或取消时，任务状态和可下载结果仍符合原契约。迁移前先列清调用方依赖的前置条件、结果和不变量。见[替换实现时的行为契约](#%E6%9B%BF%E6%8D%A2%E5%AE%9E%E7%8E%B0%E6%97%B6%EF%BC%8C%E5%AD%90%E7%B1%BB%E5%9E%8B%E4%B8%8D%E8%83%BD%E6%94%B9%E5%8F%98%E8%B0%83%E7%94%A8%E8%80%85%E4%BE%9D%E8%B5%96%E7%9A%84%E8%A1%8C%E4%B8%BA)。
- **直接按规格验收的行为。** worker 在读取前[重验当前导出权限](#%E6%97%81%E8%B7%AF%E4%BA%8C%EF%BC%9A%E5%AF%BC%E5%87%BA%E4%BB%BB%E5%8A%A1%E5%9C%A8%E5%8F%97%E7%90%86%E5%92%8C%E6%89%A7%E8%A1%8C%E6%97%B6%E5%90%84%E6%8E%88%E6%9D%83%E4%B8%80%E6%AC%A1)。原键原请求重放仍指向同一任务，重复投递时仍由[条件领取与提交协议](#43.%20%E6%80%8E%E6%A0%B7%E9%A2%86%E5%8F%96%E4%BB%BB%E5%8A%A1%EF%BC%8C%E5%B9%B6%E9%98%B2%E6%AD%A2%E6%97%A7%20worker%20%E6%94%B9%E5%86%99%E6%8C%81%E4%B9%85%E7%8A%B6%E6%80%81%EF%BC%9F)裁定哪一次 attempt (执行尝试) 可以提交正式结果。
- **允许的差异。** 本例约定客户端按 CSV 内容消费，gzip 的压缩字节可以不同。若下游按压缩文件的原始字节验签，就要保留字节契约。有意改动的行为也要写清适用条件、预期结果和审批人，随候选一起验收。

### 线上差异怎样变成一条能重跑的证据？

先用固定输入做[差分测试](#%E5%B7%AE%E5%88%86%E6%AF%94%E8%BE%83%E9%9C%80%E8%A6%81%E7%8B%AC%E7%AB%8B%E5%88%A4%E6%8D%AE)。若测试用的 CSV 字段里没有换行，候选丢掉字段内换行的缺陷就测不出来。能在独立环境取得有代表性的输入时，可以在那里回放。还缺少真实输入时，可以抽取线上任务做 shadow traffic (影子流量) 比较。它多了线上副本的资源预算，也要保存可比输入和差异记录。

稳定版照常执行一次生产任务，在读取前检查当时的权限。它把文件写到这次 attempt 的私有位置，再提交结果引用、任务状态和用于通知的 `report.ready` outbox (发件箱) 记录，用户这时才可下载。

为了让比较有意义，影子 worker 收到同一份任务参数和稳定版读取时对应的授权与数据快照，在隔离环境中回放。它可以读取受控数据和写临时文件，正式结果、消息确认和通知由稳定版负责。分给影子执行单独的资源限额。缺少对应快照的任务另记为无法比较。

先比较两版读取的范围和行序，再对照解压后的 CSV 和它们各自打算提交的任务状态。若外部依赖的返回值每次可能不同，可以先核对两边拟发出的请求参数，再把一次实际调用的结果给两版回放，区分差异是出在调用前还是处理返回值时。关键权限承诺依然按[独立判据](#%E5%B7%AE%E5%88%86%E6%AF%94%E8%BE%83%E9%9C%80%E8%A6%81%E7%8B%AC%E7%AB%8B%E5%88%A4%E6%8D%AE)验收。下一张时序图从任务复制处开始，沿两条并行路径看哪些产物送给比较器、哪一路把结果交给生产存储。

~~~mermaid
---
config:
  theme: neutral
  sequence:
    width: 112
    height: 40
    actorMargin: 48
    messageMargin: 28
    mirrorActors: false
    actorFontSize: 16
    messageFontSize: 16
    noteFontSize: 16
---
sequenceDiagram
    accTitle: 同一次导出的影子比较
    accDescr: 稳定版领取任务并提交正式结果。候选回放任务副本，两版用同一快照，比较器记录首处差异。
    participant S as 稳定版 d-new
    participant C as 影子 worker
    participant D as 比较器
    participant P as 生产存储
    Note over S: 已领取 job-demo-731<br/>attempt 1
    S--)C: 复制已领取的任务
    Note over S,C: 同一时点的授权与数据快照
    par 稳定版执行
        S--)D: 读取范围、行序
        S--)D: 解压后 CSV、拟提交状态
        S->>P: 写 attempt 私有结果文件
        S->>P: 原子提交引用、状态与 outbox
    and 候选隔离执行
        C--)D: 读取范围、行序
        C--)D: 解压后 CSV、拟提交状态
    end
    Note over D: 记录首个差异
~~~

`job-demo-731` 的 attempt 1 中，两版编码器都接到同一个 `value` 字段，分成 `A\n` 和 `B` 两片，`\n` 表示换行。解压后用同一个 CSV 解析器读回字段就看到了首处差异。稳定版得到 `A\nB`，候选得到 `AB`。按 UTF-8 编码，字段分别长 3 和 2 字节，第 2 字节一个是换行，一个是 `B`。记录保留两版的构建摘要与配置版本，并用阶段、字段、首处差异的字节位置和长度差等特征组成 fingerprint (指纹)，供后续归组。真实内容留在受控的比较路径内，修复者用这些线索合成复现输入。

抽到的 520 个任务里，有 20 个缺少快照，记为未比较。余下 500 个具备条件，字段内无换行的匹配 `480/480`，含换行的匹配 `15/20`。具备条件后候选即使崩溃或超时，也算不匹配。两组合计 `(480 + 15) / (480 + 20) = 99%`，但含换行的一组只有 `15/20 = 75%`，维护者可以从这 5 条差异找是否有共同根因。越权读取或重复写入按各自的契约单独判定。

### 多个 Agent 怎样同时修，负责人怎样复核？

先用 fingerprint 归拢相似现象，再按可能的原因分派。字段位置变了，同一缺陷也可能留下不同 fingerprint。修掉首处差异后重新比较，才知道后面还有什么问题。给能独立修复和验收的问题安排修复者。多个问题都要改同一个编码接口时，由接口负责人合并处理，合入后重跑受影响的契约。交给 Agent 的任务包含两版的构建与配置引用、差异记录、可写范围和[需要交回的证据](../../ai-engineering/actions/multi-stage-orchestration.md#%E4%BA%A4%E7%BB%99%E5%B7%A5%E4%BD%9C%E8%80%85%E7%9A%84%E4%BB%BB%E5%8A%A1%E8%A6%81%E5%86%99%E6%B8%85%E8%8C%83%E5%9B%B4%E5%92%8C%E5%9B%9E%E4%BC%A0)。

1. **在沙箱里复现。** Agent 用 `A\n` 和 `B` 重现差异，定位到候选在拼接前删掉了每片末尾的换行。补丁保留原文本，编码时用双引号包住含换行的字段。保留一条固定断言，要求解析后读回 `A\nB`，用同一份输入证明候选修前失败、修后通过。见[怎样留下可复放的本地证据](../../ai-engineering/actions/coding-agent-harness.md#%E4%B8%80%E6%AC%A1%E6%9C%AC%E5%9C%B0%E4%BF%AE%E5%A4%8D%E6%80%8E%E6%A0%B7%E7%95%99%E4%B8%8B%E5%8F%AF%E5%A4%8D%E6%94%BE%E7%9A%84%E8%AF%81%E6%8D%AE%EF%BC%9F)。
2. **由工程师裁决。** 工程师确认差异是缺陷还是获准的变化，再检查补丁的依赖和长期维护成本。在本例中，字段内换行属于用户数据。若补丁改成让比较器忽略字段内的换行，就退回修复。审查结论要能回到[对应版本、执行路径和反例](#%E4%B8%80%E6%9D%A1%E5%AE%A1%E6%9F%A5%E6%84%8F%E8%A7%81%E8%A6%81%E5%B8%A6%E4%BB%80%E4%B9%88%E8%AF%81%E6%8D%AE)。
3. **回到同类线上样本复验。** 评审通过的构建重回影子路径。以可比较且含换行的同类任务为分母，比较修复前后的差异比例，核对未比较数，同时检查是否有新的 fingerprint。异常仍出现就补复现材料。观察窗口内相关样本充足，复查仍未重现，才关闭记录。复发时带新版本证据重开。

下图从换行差异出发。关闭记录要经过两次复验，先用沙箱断言验证修复，再用修复后的构建回到影子路径验证同类线上输入。

~~~mermaid
---
config:
  theme: neutral
  themeVariables:
    fontSize: 16px
  flowchart:
    padding: 12
    wrappingWidth: 240
    rankSpacing: 32
---
flowchart TB
    accTitle: 报表导出的差异怎样修复并复验
    accDescr: 先按指纹归组，再把独立问题分给修复者。沙箱修复经过工程师审查，再用同类线上样本复验。仍出现或复发时继续修复，经常出现的审查意见写入检查。
    A["CSV 字段 value 少了换行"] --> B["按指纹归组<br/>为独立问题分派修复者"]
    B --> C["用合成输入复现和修复<br/>同一断言修前失败、修后通过"]
    C --> D["工程师审查契约与补丁"]
    D -->|批准| E["按同类线上样本复验"]
    D -->|退回| C
    E -->|仍出现| C
    E -->|样本充足且未复现| F["关闭差异记录"]
    F -->|复发| B
    D -.->|反复纠正| G["补测试、lint 或合并检查"]
~~~

稳定版仍可发布新功能。每次比较都要记录当时的新旧构建、配置与比较规则。若基线行为变了，负责人确认变更意图，让候选同步或记录获准的例外，再重跑受影响的路径。保存差异的负责人、复现输入与裁决依据，Agent 接到新记录时就可以判断是否已有任务在处理。反复出现的问题可以写成测试、lint (静态代码检查) 或合并检查。

只有当 token (词元) 和执行资源足够、Agent 能持续交出可运行且附有复现证据的补丁，并且交付速度超过团队复验与裁决的速度，瓶颈才会从编码转到验证与裁决。比如换行补丁在沙箱里很快就能验过，线上复验却要等一批含换行的可比任务，工程师也要有足够的时间裁定哪些差异可以保留。按每个阶段单位时间能处理多少条差异、各等了多久，决定同时开工多少。若大部分候选连构建或核心契约都过不了，即使有测试可跑，产出合格实现仍可能是最慢的一步。

### 拿到什么证据才交接生产职责？

已知的换行差异消失后，还要判断固定的候选对新输入怎样表现。准备放量时冻结候选摘要、对照版本、配置、比较规则和放行门槛，再取一批未参与修补、选版或定门槛的样本做[独立验收](../../ai-engineering/evaluation-and-release/holdout-acceptance-and-paired-statistics.md#%E5%BC%80%E5%8F%91%E8%AF%81%E6%8D%AE%E4%B8%8E%E7%8B%AC%E7%AB%8B%E9%AA%8C%E6%94%B6)。验收人需要各类任务的样本数与差异、未比较的范围、关键契约的检查结果，以及获准例外。重要的低频路径可以用单独计数的受控用例补足。

影子比较只走到拟提交的结果，交接生产职责还要让候选完成一次实际写入。先用受控的生产冒烟任务核对受理、领取、提交和下载。取消和重复投递另用覆盖真实写入边界的测试验证。首轮 canary (金丝雀) 再把少量真实任务在领取前分给候选 worker，由它提交正式结果。每个任务仍由领取与提交协议裁定哪次 attempt 有效。

看任务能否按时完成和下载，也按相近的任务规模复核每次导出的 CPU 开销。结果要能归到实际处理它的 worker 摘要。[worker 的切换单独控制](#HTTP%20%E5%85%A5%E5%8F%A3%E6%94%BE%E9%87%8F%E7%AE%A1%E4%B8%8D%E5%88%B0%20worker)，加流、保持和止损沿用[各轮放量的判定](#%E6%AF%8F%E4%B8%80%E8%BD%AE%E6%80%8E%E6%A0%B7%E5%88%A4%E5%AE%9A%EF%BC%9A%E5%8A%A0%E6%B5%81%E3%80%81%E4%BF%9D%E6%8C%81%E3%80%81%E6%AD%A2%E6%8D%9F)。若还要改变写入权威或持久数据格式，读结果一致只提供读路径的证据。写入路径须按[结构变更的交接条件](#%E6%95%B0%E6%8D%AE%E5%BA%93%E7%BB%93%E6%9E%84%E6%80%8E%E6%A0%B7%E8%BF%81%E7%A7%BB%E6%89%8D%E8%83%BD%E5%9B%9E%E9%80%80%EF%BC%9Aexpand/contract)安排两版在兼容期内的读写。

全量后，在约定的回退窗口内保留[当前安全、兼容且有容量的回退目标](#%E5%9B%9E%E9%80%80%E5%89%8D%E5%85%88%E7%A1%AE%E8%AE%A4%E7%9B%AE%E6%A0%87%E5%BD%93%E5%89%8D%E5%AE%89%E5%85%A8%E3%80%81%E6%95%B0%E6%8D%AE%E5%85%BC%E5%AE%B9%E3%80%81%E6%9C%89%E5%AE%B9%E9%87%8F)。全量窗口达标、旧 worker 的在途任务已处理完或交接、获准回退的版本也无需依赖待清理的数据和接口时，才退役对应资源。把处理任务的实际摘要与配置、观察时间窗、按版本的用户指标、代表性任务与回退条件留给值班人。一旦用户结果变坏，可以沿这些记录[定位事故并复验恢复](#62.%20%E5%8F%91%E5%B8%83%E5%90%8E%E7%94%A8%E6%88%B7%E7%BB%93%E6%9E%9C%E5%8F%98%E5%9D%8F%EF%BC%8C%E6%80%8E%E6%A0%B7%E4%BB%8E%E4%BF%A1%E5%8F%B7%E8%B5%B0%E5%88%B0%E6%A0%B9%E5%9B%A0%E5%B9%B6%E7%A1%AE%E8%AE%A4%E6%81%A2%E5%A4%8D%EF%BC%9F)。

### Anthropic 的 Messages API 迁移实例（2026-11-25）

上面的导出例子有两项可带到真实迁移中核对：改变运行时的边界是否值得，以及测试通过率能否解释生产流量上的兼容差异。

原有 Messages API 用 Python 在模型调用前后处理请求和输出。流量增长时，这层处理本身开始占用大量 CPU。2026 年 3 月，Anthropic 先把输出解析器换成 Rust，保留 Python 的其余路径，便于逐段验证和上线。团队报告 API CPU 用量下降约 8%–10%，但每个输出 token 要跨 Python 和 Rust 三次。团队认为这点收益抵不过新增的复杂度。随后，团队把模型调用前的请求处理与调用后的输出处理都迁到 Rust，图 2 的入口仍有一次 Python 到 Rust 的交接。Claude 大约一周写出了核心请求路径的首版，完整验证与切流用了数月。

原有约 700 条集成测试在进程内运行 Python API 和计费等替身，随实现一起移植后，审计找出逾 100 条被削弱的断言。4 月，Rust 的测试约 98% 通过，影子请求中最初只有约四分之一的输入匹配。前者按测试用例计数，后者按请求计数，一个常见差异就能影响大量请求。例如，Python 会把工具调用 JSON 里的 emoji 写成转义序列，Rust 保留原字符。解析 JSON 得到的值相同，拼入提示词的字节却不同。

团队逐步比较请求是否受理、设置、提示词等中间产物。模型只调用一次，两版处理同一份输出，限额和计费也只计一次。图 6 末尾标注的 `99.6%` 是当时参与比较的请求中输入匹配的比例，输出另行比较。样本从自有流量扩展到了更广的范围。图中的点按日计算，曲线用 7 日中位数，原文说明省略了六天数据。

团队给修复者差异位置、片段编号和长度等信息，客户请求和回复正文留在比较流程内。脚本每 10–30 分钟归组，由协调 Agent 分派新类型。修复者合成请求或模型回复，在沙箱里复现。输入检查无需调用模型，比较耗时不到一秒。工程师审查 pull request (拉取请求，PR) 后，再按模型和功能对照修复前后构建的 fingerprint 出现频率。

候选一度缺少搜索工具的说明。Agent 把说明复制进文件后通过了本地比较，工程师拒绝合入，因为 Rust 上线后需要从提供说明的服务取当前内容。团队记下这次裁决，后续出现不同 fingerprint 也能归到同一问题。重复出现的问题后来写成了测试、lint 和合并检查。例如改 Python 时，要同步改 Rust 或申请例外。

4 月开始用影子流量调试，9 月公开流量陆续迁到 Rust。团队称服务持续在线，功能开发也继续进行。图 15 比较了切换期间的观测值。一个区域的每请求 CPU 用量约降 70%，整个生产环境的每请求内存用量降逾 80%。较短窗口内，客户 Claude Code 请求等到首个输出 token 的耗时中位数约降 20%。在几乎所有这类请求仍由 Python 处理时，延迟就已出现过下降，图中的约 20% 指随后标出的两点之间。

团队把验证视为这次迁移的瓶颈。文章提到的「逾 80%」是到 2026 年 5 月时全公司合入代码中 Claude 编写的占比。图 15 来自生产切流期间的观测，缺少负载和配置匹配的对照，无法单独估计改写成 Rust 的收益。原文也没有公布本次迁移的编码分工、token 用量、人时和各轮放量门槛，缺少同范围的人工迁移对照。

### 对照实例：Bun 用同一套测试检查两版（2026）

Bun 的对照点是测试能否保持独立。语言实现换了，测试仍从外部调用相同的接口，所以可以把移植实现的错误与重写测试的风险分开看。

Bun 原先用代码审查、测试和 AddressSanitizer (内存错误检测工具) 排查 Zig 实现。维护者仍遇到释放后访问、重复释放和错误分支漏释放。迁移希望用安全 Rust 的编译期检查和自动清理来减少这类错误。原有 TypeScript 测试可以直接检查两版，移植后的语言行为和发布构建仍需验收。

六个平台的 CI (持续集成) 测试全过后，移植于 5 月 14 日合并。7 月的工程报告记载，合并前的 Agent 工作历时 11 天，token 用量按 API 价格折算约 16.5 万美元。报告称有 19 个已知回归，均已修复。其中一个回归来自发布构建去掉了 `debug_assert!` 里的表达式，导致热重载依赖图漏更新。这条回归的验收条件因此要包含发布构建。首个正式发布的 Rust 版本是 8 月 20 日的 Bun 1.4。作者对人工移植投入的估计没有同条件实测；这份报告能说明该团队的移植投入和已知回归。若现有实现的缺陷可逐个修复、迁移验证成本又高，继续维护原实现仍是可行的选择。

支线在候选怎样接手生产职责处结束。[下一章](#62.%20%E5%8F%91%E5%B8%83%E5%90%8E%E7%94%A8%E6%88%B7%E7%BB%93%E6%9E%9C%E5%8F%98%E5%9D%8F%EF%BC%8C%E6%80%8E%E6%A0%B7%E4%BB%8E%E4%BF%A1%E5%8F%B7%E8%B5%B0%E5%88%B0%E6%A0%B9%E5%9B%A0%E5%B9%B6%E7%A1%AE%E8%AE%A4%E6%81%A2%E5%A4%8D%EF%BC%9F)回到原来那次跨账户读取修复，当时 `d-new` 还承担首轮 10% 流量。

> [!info]- 来源
> - **Messages API 的边界成本、测试与影子比较的分母、单次模型调用、差异修复与切流观测**。Lance Martin 等，Anthropic Engineering，2026-11-25 网页版，2026-12-01 核对。见 [§01 图 2 与全公司编码占比](https://www.anthropic.com/research/migrating-api-to-rust#incremental-or-all-at-once)、[§02 图 4–9](https://www.anthropic.com/research/migrating-api-to-rust#how-we-verified-the-migration)、[§03 图 10–14](https://www.anthropic.com/research/migrating-api-to-rust#verification-loops)、[§04 图 15–16](https://www.anthropic.com/research/migrating-api-to-rust#lessons-learned)。
> - **影子副本与生产结果的分工**（“线上差异怎样变成一条能重跑的证据？”）。Istio 1.32 *Mirroring* §Mirroring traffic to httpbin-v2，2026-12-01 核对。GitHub Engineering *Scientist: Measure Twice, Cut Once* §Caveats，2016-02-03 发布、2020-12-03 更新，生产使用限于读操作。[Istio](https://istio.io/latest/docs/tasks/traffic-management/mirroring/#mirroring-traffic-to-httpbin-v2)、[GitHub](https://github.blog/developer-skills/application-development/scientist/#caveats)
> - **含换行的 CSV 字段用双引号包住**（换行差异的修复）。IETF，[RFC 4180 §2 第 6 条](https://www.rfc-editor.org/rfc/rfc4180.html#section-2)。
> - **有可执行测试时，代码生成仍可能卡住迁移**（“多个 Agent 怎样同时修，负责人怎样复核？”）。RepoTransBench 的最佳受测配置中，32.8% 的仓库级翻译任务通过全部测试。表 IV 对照的是模型和翻译方法，不能据此估算人工移植时间或这两个生产项目的成功率。Wang 等，arXiv v2，2025-12-16，§V-C、§VI-A 表 IV。[RepoTransBench](https://arxiv.org/html/2412.17744v2)
> - **读一致以后再逐步改变写入路径并移除旧存储**（“拿到什么证据才交接生产职责？”）。Stripe Engineering，2017-02-02，Part 2–4。[Online migrations at scale](https://stripe.com/blog/online-migrations)
> - **Bun 的 Zig 维护背景、独立测试、合并前投入、已修复回归和正式发版**。Jarred Sumner，2026-07-08，[Why Rust?](https://bun.com/blog/bun-in-rust#why-rust)、[CI 与合并](https://bun.com/blog/bun-in-rust#get-the-test-suite-passing-in-ci)、[Stats](https://bun.com/blog/bun-in-rust#stats)、[Porting mistakes](https://bun.com/blog/bun-in-rust#porting-mistakes)。[合并 PR](https://github.com/oven-sh/bun/pull/30412)（2026-05-14）、[Bun 1.4](https://bun.com/blog/bun-v1.4#we-rewrote-bun-in-rust)（2026-08-20）。
## 62. 发布后用户结果变坏，怎样从信号走到根因并确认恢复？

回到报表读取修复的首轮金丝雀。`d-new` 承担 10% 的 HTTP 流量。12:10 起，读取报表变慢或报 `5xx`，同一时段已有导出返回 `202 Accepted`，用户却还拿不到结果。[SLI 章](#59.%20%E6%80%8E%E6%A0%B7%E7%94%A8%E7%94%A8%E6%88%B7%E7%BB%93%E6%9E%9C%E8%A1%A1%E9%87%8F%E4%B8%80%E4%B8%AA%E6%9C%8D%E5%8A%A1%EF%BC%8C%E5%B9%B6%E5%86%B3%E5%AE%9A%E8%BF%98%E8%83%BD%E4%B8%8D%E8%83%BD%E6%94%BE%E9%87%8F%EF%BC%9F)给出了读取与完成的判据，[金丝雀章](#60.%20%E6%96%B0%E7%89%88%E6%9C%AC%E6%80%8E%E6%A0%B7%E9%80%90%E6%AD%A5%E6%94%BE%E9%87%8F%EF%BC%8C%E5%87%BA%E9%97%AE%E9%A2%98%E6%97%B6%E8%83%BD%E6%92%A4%E5%9B%9E%E4%BB%80%E4%B9%88%EF%BC%9F)给出了止损与回退条件。现在要用这些判据确认影响、找出两条路径分别卡在哪里，再确定可以止损和宣布恢复的条件。时间、计数和日志都是教学构造。

读图时先找每一步给下一步什么。沿用发布前定好的用户结果和分母，先圈出出问题的时间与版本，再去查有代表性的请求和任务。采取措施后，回到同一个用户结果复验。

![从用户结果到事故复验的四步：定义用户结果，固定分母与时间边界，聚合定位再核对事件，缓解后复验用户路径。](../../engineering-foundations/practice/resources/observability-diagnosis-flow.svg)

### 指标、追踪和日志各回答什么

metrics (指标) 先回答哪段时间、哪个版本出了问题。用这个范围找到代表性请求的 trace (追踪)，可以查到时间耗在哪个阶段。再用这次操作的标识找到对应的 log (日志)，看它究竟返回了什么错误。

#### 指标：影响何时出现、范围多大

指标把大量事件聚合成按时间窗的计数、比率、分布或当前积压，回答影响何时出现、范围多大、是否集中在某个摘要或依赖上。先用取值有限的标签定位到 `d-new`：路由模板、响应类别、区域、服务角色、依赖名和受控的版本标签。然后看：

- 计数器的分母、延迟分布与分位数；
- 连接池等待、数据库饱和度；
- 最老的 outbox 意图、`queued` job 和 broker 消息各等了多久；
- 实际占用的 worker 执行槽、重试和容量失败；支持的 broker 还要看未确认消息数和转入 dead-letter queue (死信队列) 的消息。

两个常见误读：broker 队列很短，不证明数据库里的 outbox 或 `queued` job 没有积压，每个交接点要分段观测（见[队列确认章](#44.%20%E5%8F%91%E5%B8%83%E7%A1%AE%E8%AE%A4%E3%80%81%E6%B6%88%E8%B4%B9%E8%80%85%E7%A1%AE%E8%AE%A4%E5%92%8C%E4%B8%9A%E5%8A%A1%E5%AE%8C%E6%88%90%E5%90%84%E8%AF%81%E6%98%8E%E4%BB%80%E4%B9%88%EF%BC%9F)）；租约到期只让恢复器有资格竞争接管，既不表示接管已提交，也不表示旧 attempt 已停止，所以租约到期、接管提交、已被栅栏挡住却仍占资源的 attempt 要分别观察（原理见[条件领取与栅栏章](#43.%20%E6%80%8E%E6%A0%B7%E9%A2%86%E5%8F%96%E4%BB%BB%E5%8A%A1%EF%BC%8C%E5%B9%B6%E9%98%B2%E6%AD%A2%E6%97%A7%20worker%20%E6%94%B9%E5%86%99%E6%8C%81%E4%B9%85%E7%8A%B6%E6%80%81%EF%BC%9F)）。

#### 追踪：哪个阶段慢或失败

一条 trace 把一次操作拆成有起止时间的 span (操作区间)。通过 context propagation (上下文传播)，入口会把关联信息传给授权、数据库等后续调用。例如一段授权和读取的 span 可以包含等待池连接与执行查询的子 span。算总延迟时看端到端的墙钟时间，再在其中查各阶段占了多久。

异步导出的链路在受理请求结束之后才继续，需要专门接起来：

- relay 用已提交 outbox 中保存的 trace context 创建发布 span，并把上下文附在 broker 消息上；
- worker 每次成功领取后创建一个独立的 attempt span，再用 span link (跨度链接) 指向消息里的创建上下文，接回因果链；
- 受控的 `jobId` 用来跨多次 attempt 查询持久状态。

不要让 HTTP span 一直挂到整个任务完成；每次 attempt 的执行阶段应能单独定位。trace 有采样时，要检查采样率、时间戳、导出是否正常和覆盖范围；找不到样本，不能证明请求或故障不存在。

> [!info] 实例：OpenTelemetry 的消息语义约定（semconv 1.45.0，核对于 2026-11-12）
> 一批消息若有多个创建上下文，消费 span 只能有一个 parent (父 span)。OpenTelemetry 的消息语义约定默认用 link 把消费 span 连到各消息的创建上下文，以保留多条因果关系。查询工具也要能沿 link 回查。处理单条消息且不处于另一个活跃调用中时，可以用消息的创建上下文作父 span。

#### 日志：这一次操作的具体结果

在结构化日志里放入 trace ID、span ID，以及受控的 `jobId`、`attempt`、状态转换和有限的错误码，就能从一个有代表性的 span 找到实际错误，再对照发布摘要和事件时间。

### 案例：12:10–12:20 的两个症状

下图把两条证据链放在同一条时间轴上。上面先看 12:20 为什么要切流，以及切回后读取何时有完整窗口。下面用两个导出任务分别检查到期时有没有结果、缓解后新任务能不能按时完成。

![12:00–12:35 时间线：隔离预检全程覆盖交给 d-old 的读取；d-new 12:10 起变慢，12:15–12:20 六个评价点满足持续止损，12:20 切回 d-old，12:30 复验窗口 1,000/1,000；job-demo-731 12:00 受理、12:02 到期、12:16 仍 queued、12:26 才成功仍计坏；job-demo-732 12:31 受理、12:32 成功。](../../engineering-foundations/practice/resources/incident-timeline.svg)

#### 读取变慢：先确认缺口真实，再下钻

在 `(12:10, 12:20]` 里，同一路由、同一区域实际交给 `d-new` 的 100 次合格读请求中，98 次在 400 ms 内给出了符合授权的结果。入口隔离生效时，实际交给 `d-old` 的是 900/900。预检直接拒绝的请求留在入口的检查记录里。按[门禁归因规则](#%E9%87%91%E4%B8%9D%E9%9B%80%E4%B8%8D%E8%83%BD%E5%92%8C%E7%A8%B3%E5%AE%9A%E7%89%88%E5%90%88%E5%9C%A8%E4%B8%80%E8%B5%B7%E8%AF%84%E4%BC%B0)，这一轮看 `d-new` 的 98/100。

从图中的 12:00 起，`d-new` 每分钟都有 10 次合格读取，每个完整的 10 分钟窗口就是 100 次。两次坏事件分别在 12:10:30 和 12:14:30。以 12:14 为右端的窗口只含第一次坏事件，所以是 `99/100`。从 `(12:05, 12:15]` 到 `(12:10, 12:20]`，六个窗口都包含这两次坏事件。本例设每个评价点的数据已收齐，六次 `98/100` 持续了五分钟，满足止损条件。

值班人复核告警查询的分类规则，确认符合授权且按时返回的通用 `404` 计为好事件。开流前的冒烟检查核对的是业务响应：钉到 `d-new` 的 `user-17` 得到了 `200` 和已知标记，`user-29` 经 acct-29 读 42 得到了与报表 43 相同的 `404`。

在这个指标窗口内打开 12:10:30 那条慢读取的 trace，总耗时是 900 ms。

- 其中授权与报表读取阶段（去掉重叠后的墙钟时间）720 ms；
- 这 720 ms 里，从数据库连接池 checkout (签出连接) 等了 600 ms，SQL 执行约 120 ms；
- 其余约 180 ms 在其他阶段。

把不重叠的三段相加，`600 + 120 + 180 = 900` ms。连接等待占了大半时间，下一步要用同期的旧版请求和数据库记录查等待的原因。

#### 导出不来：从权威状态查起

导出症状要从数据库里的权威状态查起，而不是从队列深度猜。12:16 按 `job-demo-731` 查询 job 行、attempt 和 outbox：

- 受理提交确认在 12:00，所以完成 SLI 的期限是 12:02；
- 到 12:16 状态仍是 `queued`、`attempt=0`；
- outbox 已发布，broker 也有唤醒记录，却没有成功领取，也没有结果对象引用、`succeeded` 或 `report.ready`。

完成时限已过，`attempt=0` 表示连第一次领取都没有成功。执行 span 在领取成功后才创建，因此这时用 `jobId` 查 worker 日志。日志里的取连接失败，与数据库仍为 `queued` 和代理已有投递的记录一起，把这次失败定位在领取之前。

#### 相关不等于根因

两条路径都停在取得数据库连接附近，API 和 worker 各有自己的池。先比较同一窗口中两版 API 的同类请求。如果等待集中在 `d-new`，就查它的连接配置和占用连接的时间。若 API 与 worker 两个池同时出现等待，再查同期数据库连接数、查询时长和饱和度。如果怀疑它们都被同一个连接上限挡住，就要找数据库达到上限的记录，并核对它是否早于两个池的异常。降载后还可以看两处等待是否随容量释放而缓解。

本例手上的两条事件还缺这些对照，所以共享数据库压力留作待验证假设。已确认的读取影响足以按门禁先止损。

### 按证据缓解与复验的六步

定位到阶段之后，处置沿着“用户结果 → SLI → 依赖阶段 → 可逆动作 → 用同一用户路径复验”推进，每一步都把操作和判断依据分开记录：

1. **确认用户影响与信号质量。** 确定事件起止时间、受影响的接口和区域、API 与 worker 各自运行的摘要，以及读取 SLI 的分子和分母。检查遥测是否新鲜、采样和导出是否正常；无响应的请求仍是坏事件，不能因为没有 span 就移出分母。

2. **核对任务停在哪个持久边界。** 对超时的导出 `POST`，按 `(account_id, principal_id, idempotency_key)` 查询 `export-demo-415` 的幂等记录，结果不明的先标为待定；受理事务一旦提交就算一个 accepted job，即使客户端没收到 `202`，而明确返回 `429`/`503` 的请求按约定没有创建 job。再分别看 outbox 发布、broker 投递与确认、worker 领取、attempt、数据库终态和结果读取；ACK 只说明当前这条消息交接完成。已到期仍为 `queued`/`running` 的任务在完成 SLI 中算坏，未到期的暂不进分母，但保留其等待时长作为证据。

3. **用多条证据定位。** 按摘要和路由对照金丝雀与基线的同期窗口，挑有代表性的慢或失败 trace，再用 span ID 和 job/attempt 等受控键查日志。交叉检查 API 与 worker 的连接池等待、数据库连接数与查询耗时、最老的 outbox/job/消息、对象存储错误码。单条 trace、进程健康探针或 broker 队列深度都不能直接当根因。

4. **先降低影响，再选安全路径。**
   - **止损。** `d-new` 已满足持续止损条件，停止为它加流。
   - **回退目标。** 值班人按[三个回退条件](#%E5%9B%9E%E9%80%80%E5%89%8D%E5%85%88%E7%A1%AE%E8%AE%A4%E7%9B%AE%E6%A0%87%E5%BD%93%E5%89%8D%E5%AE%89%E5%85%A8%E3%80%81%E6%95%B0%E6%8D%AE%E5%85%BC%E5%AE%B9%E3%80%81%E6%9C%89%E5%AE%B9%E9%87%8F)核验临时方案。确认旧版与数据兼容、有容量，且预检覆盖切回后所有经过 `d-old` 的受影响读取，才在 12:20 把那 10% 流量切回受保护的稳定路径。隔离维持到验证过的修复版重新承担读取。
   - **依赖。** 连接池等待还不能证明 API 和 worker 出自同一故障源，所以先比较两者的连接预算与数据库活动，再按证据限流或降载，不要只是调大每个进程的连接池（连接预算怎样算，见[连接池章](#28.%20ORM%20%E4%BC%9A%E8%AF%9D%E6%80%8E%E6%A0%B7%E5%80%9F%E7%94%A8%E8%BF%9E%E6%8E%A5%EF%BC%8C%E8%BF%9E%E6%8E%A5%E6%B1%A0%E4%B8%BA%E4%BB%80%E4%B9%88%E4%BC%9A%E8%80%97%E5%B0%BD%EF%BC%9F)）。
   - **新导出。** 对尚未受理的新导出请求，可以按准入约定在 `202` 之前返回 `429`/`503`；已经受理的任务要保持可查询、可恢复，不能把拒绝新请求伪装成 job 失败。

5. **用同一用户结果复验，再考虑放量。**
   - **读取。** 用切换后第一个完整窗口 `(12:20, 12:30]` 的同口径数据复验，入口保护下实际交给 `d-old` 的合格读取是 `1,000/1,000`。再从生产入口用 `user-17` 核对 `200` 和已知内容，用 `user-29` 确认读 42、43 得到相同的 `404`，并且读 42 在预检处被拒。两种证据合起来支持了“带隔离的读取路径恢复”，旧版仍依赖预检。
   - **旧任务。** `job-demo-731` 在 12:26 观察到成功确认时，距 12:00 受理确认已过 26 分钟。核对后用户可以下载文件，原先的到期窗口仍计坏。API 切流与 worker 分开控制，若要判断这次导出为什么恢复，还要查实际消费者及其依赖。
   - **新请求的完整路径。** 用新的幂等键 `export-demo-416` 创建 `job-demo-732`。12:31 确认受理已提交，API 返回 `202`。12:32 观察到成功确认，确认间隔 60 秒，符合 2 分钟的完成 SLI。再经 API 获取下载地址，访问对象存储并核对文件，验证新任务从受理到用户拿到结果的整条路径。
   - **不能当作恢复证据的。** 告警没有持续触发满 5 分钟，可能只是尚未触发或刚刚解除；队列 ACK 不代表用户拿到了文件；通知是否送达要按独立的通知 SLI 复验。30 天的长期错误预算继续单独跟踪。

6. **记录可执行的事后改进。** 记下用户受影响的时间窗、各 SLI 的分子与分母、摘要和阶段证据、采取的缓解措施（含切回 `d-old` 依赖的那道隔离何时生效、何时撤除）、前向修复的计划、相关测试，以及现有门禁为什么没有更早发现问题。只写“服务已恢复”，没有用户路径和时间窗，就无法判断是否真正止损。

### 遥测既要可诊断，又不能爆炸或泄露

上面的定位依赖标签和关联 ID，它们也可能让时序数量爆炸或泄露数据。

**指标标签取自有限集合**：规范化的路由模板 `/v1/accounts/{account_id}/reports/{report_id}`、响应类别、区域、`service_role=api|worker`、依赖名和受控的 release channel (发布通道)。每种标签组合都会成为一条独立的 time series (时间序列)，所以 cardinality (基数，即不同取值的数量) 必须有上限。不要把 `request_id`、trace ID、job ID、用户或账户 ID、原始 URL、报表标题、提示词、结果内容或任意错误文本作为指标维度。镜像摘要适合短期的发布对比，但要限制保留时长和组合数量，避免每次构建都让时序无限增长。

**追踪和日志只记必要字段。** 在有访问控制和保留期限的前提下，它们可以包含用于关联的操作 ID，但不得记录 access token、cookie、授权请求头、报表正文或原始用户内容。优先用有界的事件分类，例如 `authorization=allow|deny`、`db_error=timeout|unavailable`、`job_state=queued|running|succeeded|failed|cancelled`、`error_code=capacity_exhausted|attempts_exhausted`。跨账户授权错误要靠独立的安全审计和回归测试排查，不能靠在指标里暴露账户 ID。

### 告警触发后，Codex 能把调查推进到哪一步？

值班人按手册从告警查询打开慢请求的追踪，再查部署、任务状态和 worker 日志。只有一个慢阶段时，这条路径很短。本例同一窗口既有慢读，导出也一直没被领取，要在几个系统里核对时间窗、版本和关联 ID，才知道两边缺什么证据。

值班人可以先把固定的告警查询附在手册里。若慢读和未领取任务需要跨来源对照，可以让 Codex 用受限的工具整理证据。输入是 `d-new` 的告警链接、时间窗、路由模板、区域和摘要，交回的是能回查的影响范围、待验证的原因与处置建议。值班人按原有门禁判断并授权处置。

本例中，Codex 用只读工具查报表服务的指标、按 ID 查 trace 与任务状态、取限量日志、查看部署记录和对应提交的源码。服务端按值班人的资源权限与连接器所用 service account (服务账号) 的授权共同限制查询，返回前滤掉敏感字段。日志里出现的命令按事件文本分析。见[沙箱、审批和服务端授权](../../ai-engineering/actions/coding-agent-harness.md#%E6%B2%99%E7%AE%B1%E5%92%8C%E5%AE%A1%E6%89%B9%E4%B8%BA%E4%BB%80%E4%B9%88%E6%98%AF%E4%B8%A4%E6%9D%A1%E7%8B%AC%E7%AB%8B%E7%9A%84%E8%BD%B4%EF%BC%9F)。

每条观察都附能回查的位置。指标附查询链接、窗口和筛选条件，trace 附 `trace_id` 和 `span_id`，日志附事件链接，源码固定到提交和文件行号。数据库活动查询如果被拒，报告就写明缺了这条证据，把共享数据库压力保留为待查假设。数据未收齐和查完无记录也分别标明。

下图重点看两个交接。Codex 交给值班人的是调查报告，发布系统交回实际切换时刻，复验才能从这个时刻开始取新窗口。

~~~mermaid
---
config:
  sequence:
    width: 105
    height: 42
    actorMargin: 46
    messageAlign: left
    messageMargin: 27
    mirrorActors: false
---
sequenceDiagram
    accTitle: d-new 读取告警的调查与交接
    accDescr: Codex 只读查询并交回报告。值班人核对回退条件后授权发布系统切流，再根据读取和导出证据判定恢复。
    participant S as 告警与证据源
    participant A as Codex
    participant O as 值班人
    participant R as 发布系统
    S-->>O: 读取告警、窗口和摘要
    O->>A: 指定调查范围
    A->>S: 按授权只读查询
    S-->>A: 证据及引用位置
    A-->>O: 报告含证据、假设与建议
    opt 证据不足
        O->>A: 指定获准的补查来源
        A->>S: 补查缺失的证据
        S-->>A: 补查结果
        A-->>O: 更新报告或标明缺口
    end
    Note over O,R: 核对门禁、隔离与回退条件
    O->>R: 授权切回 d-old
    R-->>O: 返回实际切换时刻
    O->>A: 给出实际切换时刻
    A->>S: 查询切换后完整窗口
    S-->>A: 同口径读取 SLI
    A-->>O: 读取复验证据
    Note over O,R: 经生产入口复验新导出
    alt 恢复信号达标
        Note over O: 记录恢复结论
    else 复验未通过
        O->>A: 附复验证据继续调查
    end
~~~

> [!example] `d-new` 告警的调查报告摘录
> 本章以案例记录代替实际的查询链接和事件 ID。
>
> - **读取影响。** 告警所指路由和区域，12:10–12:20 窗口内 `d-new` 的读取 SLI 为 98/100。复核时只看这个摘要，并按[读取 SLI](#%E8%AF%BB%E5%8F%96%20SLI%EF%BC%9A%E6%8C%89%E6%8E%88%E6%9D%83%E5%85%B3%E7%B3%BB%E5%88%A4%E5%A5%BD%E5%9D%8F)检查通用 `404` 的分类。见[读取记录与评价点](#%E8%AF%BB%E5%8F%96%E5%8F%98%E6%85%A2%EF%BC%9A%E5%85%88%E7%A1%AE%E8%AE%A4%E7%BC%BA%E5%8F%A3%E7%9C%9F%E5%AE%9E%EF%BC%8C%E5%86%8D%E4%B8%8B%E9%92%BB)。
> - **问题阶段与待查原因。** [慢读 trace](#%E8%AF%BB%E5%8F%96%E5%8F%98%E6%85%A2%EF%BC%9A%E5%85%88%E7%A1%AE%E8%AE%A4%E7%BC%BA%E5%8F%A3%E7%9C%9F%E5%AE%9E%EF%BC%8C%E5%86%8D%E4%B8%8B%E9%92%BB)指向 API 等连接，[任务状态与 worker 日志](#%E5%AF%BC%E5%87%BA%E4%B8%8D%E6%9D%A5%EF%BC%9A%E4%BB%8E%E6%9D%83%E5%A8%81%E7%8A%B6%E6%80%81%E6%9F%A5%E8%B5%B7)指向领取前取连接失败。先比较同一窗口两版同类读取的连接等待。若等待集中在 `d-new`，查该版的连接使用。若 API 与 worker 两个池的等待同时上升，核对同期数据库活动，检验[共享数据库压力的假设](#%E7%9B%B8%E5%85%B3%E4%B8%8D%E7%AD%89%E4%BA%8E%E6%A0%B9%E5%9B%A0)。
> - **处置建议。** 暂缓加流，复核六个评价点的分母和比例。持续止损条件成立后，按[第 4 步](#%E6%8C%89%E8%AF%81%E6%8D%AE%E7%BC%93%E8%A7%A3%E4%B8%8E%E5%A4%8D%E9%AA%8C%E7%9A%84%E5%85%AD%E6%AD%A5)核对回退条件，尤其是临时归属预检能否覆盖全部将交给 `d-old` 的相关读取。

值班人复核报告并授权发布系统切流。Codex 仍用原有读取权限，查得切换后第一个完整窗口里的读取结果为 1,000/1,000。值班人再用 `job-demo-732` 核对按时完成和授权下载，按[第 5 步](#%E6%8C%89%E8%AF%81%E6%8D%AE%E7%BC%93%E8%A7%A3%E4%B8%8E%E5%A4%8D%E9%AA%8C%E7%9A%84%E5%85%AD%E6%AD%A5)记录恢复结论。根因是否查明单独记录。

如果报告漏用或误读了证据，查调查助手这次运行的 trace，核对它实际收到的工具结果和所用版本。见 [build 73 怎样追查一次误诊](../../ai-engineering/evaluation-and-release/production-traces-and-metric-denominators.md#build%2073%20%E7%9A%84%20trace%EF%BC%9A%E6%8A%8A%E8%AF%AF%E8%AF%8A%E5%AE%9A%E4%BD%8D%E5%88%B0%E8%A7%A3%E9%87%8A%E5%B1%82)。

> [!info] Codex 接入生产监控实例（OpenAI Developers，2026-11-24）
> 教程用 Grafana、Kubernetes 和 Codex Security 演示从只读取证到提出修复建议。处置方案可写成报告或 pull request (拉取请求)，由具名审批人授权后执行，再回查约定的恢复信号。教程没有提供同条件下与人工调查对照的用时或根因判断准确率。
>
> 作者建议先用旧事故演练，流程成熟后可把运行手册写进 [Skill](../../ai-engineering/actions/coding-agent-harness.md#Skill%20%E6%80%8E%E6%A0%B7%E6%89%BF%E8%BD%BD%E4%B8%9A%E5%8A%A1%E8%A7%84%E5%88%99%EF%BC%9F)。

### 这次事故留下了什么

本例确认受保护的读取路径恢复，新导出通过了一次从受理到下载的复验。共享数据库压力还需利用两版 API、worker 和数据库的同期数据继续核对。现在可以把已验证的失败条件写回[能区分对错的测试](#53.%20%E4%B8%80%E6%AC%A1%E6%94%B9%E5%8A%A8%E8%AF%A5%E5%9C%A8%E5%93%AA%E4%B8%80%E5%B1%82%E6%B5%8B%E8%AF%95%EF%BC%8C%E6%80%8E%E6%A0%B7%E8%AF%81%E6%98%8E%E6%B5%8B%E8%AF%95%E8%83%BD%E5%8C%BA%E5%88%86%E5%AF%B9%E9%94%99%EF%BC%9F)，再用事故窗口回查[放量门禁](#60.%20%E6%96%B0%E7%89%88%E6%9C%AC%E6%80%8E%E6%A0%B7%E9%80%90%E6%AD%A5%E6%94%BE%E9%87%8F%EF%BC%8C%E5%87%BA%E9%97%AE%E9%A2%98%E6%97%B6%E8%83%BD%E6%92%A4%E5%9B%9E%E4%BB%80%E4%B9%88%EF%BC%9F)能否及时发现它。

> [!info]- 来源
> - **用可检验的假设解释症状，先止损再继续查原因**（“相关不等于根因”与六步中的第 4 步）。Chris Jones，Google SRE Book 第 12 章 [Effective Troubleshooting](https://sre.google/sre-book/effective-troubleshooting/)，Theory 与实践中的假设检验。
> - **指标、追踪、日志的模型与上下文传播**（“指标、追踪和日志各回答什么”）：OpenTelemetry，[Signals](https://opentelemetry.io/docs/concepts/signals/)、[Traces](https://opentelemetry.io/docs/concepts/signals/traces/)、[Metrics](https://opentelemetry.io/docs/concepts/signals/metrics/)、[Logs](https://opentelemetry.io/docs/concepts/signals/logs/)、[Context propagation](https://opentelemetry.io/docs/concepts/context-propagation/)，核对于 2026-11-12。
> - **异步消息的 span link**（追踪一节与 OpenTelemetry 实例）：OpenTelemetry，[Messaging spans: consumer spans](https://opentelemetry.io/docs/specs/semconv/messaging/messaging-spans/#consumer-spans)，semconv 1.45.0，核对于 2026-11-12；默认以 link 关联生产与消费，单条消息等情形才用创建上下文作 parent。采样与敏感字段约束是本例的应用边界。
> - **标签与基数**（“遥测既要可诊断，又不能爆炸或泄露”）：Prometheus，[Metric and label naming](https://prometheus.io/docs/practices/naming/)，核对于 2026-11-12；标签组合形成时序、高基数标签有风险。这是实践建议，不是所有遥测系统的强制规范。
> - **按用户结果定义 SLI、长短窗口告警**（案例中的门禁与复验口径）：Google SRE Workbook，[Implementing SLOs](https://sre.google/workbook/implementing-slos/)、[Alerting on SLOs](https://sre.google/workbook/alerting-on-slos/)，核对于 2026-11-12；本章的窗口与阈值沿用 SLI 章的合成教学值。
> - **job 受理、成功提交的原子性与 attempt 归属**（“导出不来：从权威状态查起”与六步中的第 2 步）：本领域主线四的持久受理、条件领取与队列确认三章；数据库是任务状态的权威。
> - **Codex 实例的告警入口、只读取证、处置提案、人工审批、复验与演练**。Anke Hao、Tony Loehr、Tony Alaniz，OpenAI Developers，2026-11-24。流程和角色见 [Production monitoring with Codex · Incorporating Codex](https://developers.openai.com/blog/production-monitoring-with-codex#incorporating-codex)、[Give it the right access](https://developers.openai.com/blog/production-monitoring-with-codex#give-it-the-right-access)。提案与回查见 [Proposing a fix](https://developers.openai.com/blog/production-monitoring-with-codex#proposing-a-fix)、[Reviewing and verifying recovery](https://developers.openai.com/blog/production-monitoring-with-codex#reviewing-and-verifying-recovery)。演练与手册见 [Creating a repeatable workflow](https://developers.openai.com/blog/production-monitoring-with-codex#creating-a-repeatable-workflow)。
