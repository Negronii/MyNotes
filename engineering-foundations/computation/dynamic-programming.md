# 动态规划怎样定义状态并安排更新顺序？

路网的依赖例里，T 要等 A 和 B 都完成。把任务换成计算，T 就要读取已经算出的 A、B。如果下一个任务也读 A，可以直接复用那个值。dynamic programming (动态规划，DP) 先给每个子问题一个状态键，再写出用哪些旧结果计算这个状态、从哪些初值开始。本章的依赖边从所需状态指向读它的状态，计算顺序可以沿用[图搜索章的拓扑顺序](graph-search-and-backtracking.md#拓扑排序：入度归零才可执行)。

本章用三个独立的小例子递进：Fibonacci 数列说明状态怎样消除重复计算；爬楼梯计数说明循环顺序怎样决定“算的是什么”；0/1 背包说明一维数组为什么要倒序更新，以及初值怎样切换问题的语义。

## 重叠子问题：记忆化或自底向上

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

这里的 O(n) 数的是加法次数。按固定宽度数值模型，时间 O(n)，额外空间 O(1)。这个 Number 示例只接受 0 到 78，F(79) 已越过安全整数上限。用 BigInt 可以算更大的精确值，同时要计逐渐增长的位数成本。数值和计算方法见[首章的数值口径](invariants-and-cost-models.md#数值表示：安全整数与位数成本)。

## 计数：循环嵌套决定计的是什么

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

## 0/1 背包：一维数组为什么要倒序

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

例：容量 W = 4，两件物品的（重量, 价值）为 (2, 3)、(3, 4)。每格允许不装满：

| 已处理物品 | c=0 | c=1 | c=2 | c=3 | c=4 |
|---|---:|---:|---:|---:|---:|
| 无（初值） | 0 | 0 | 0 | 0 | 0 |
| (2, 3) | 0 | 0 | 3 | 3 | 3 |
| (2, 3)、(3, 4) | 0 | 0 | 3 | 4 | 4 |

最优价值是 4，两件合重 5 装不下。看第一件处理到 c = 4 时的读写就能检查当前轮次。倒序时还没写 `best[2]`，所以 c = 4 读到 0，只能算出 0 + 3 = 3。升序时 c = 2 已写入 3，c = 4 再读会算出 3 + 3 = 6，相当于用了两次第一件物品。

## O(nW) 为什么叫伪多项式

n 件物品、整数容量 W 时，时间上界为 O((n + 1)(W + 1))，一维数组占 W + 1 个槽。W 是容量的数值，若用 b 位二进制表示，最大可达 2ᵇ − 1，表格的最坏大小随编码位数指数增长。这类对数值有多项式界的复杂度叫 pseudo-polynomial (伪多项式)。比如只有 10 件物品，容量却达到十亿，可以枚举 2¹⁰ = 1,024 个子集并核对各自的重量和价值，省掉按容量分配的数组。

## 初值和顺序决定问题的语义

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

## 转移次数之外的成本

背包把这一轮要写的格子排成确定的顺序，复杂度数的是转移次数。若表是连续存储的，倒序扫描时还能预先知道下一次要访问的地址；换成沿节点指针走，访问次数可以相同，搬数据的代价却会变。下一章用一次具体的求和比较[连续扫描与链表遍历](memory-hierarchy-and-locality.md)。

> [!info]- 来源
> - 计数递推、有限容量背包的表格转移与状态定义。[Antti Laaksonen, *Competitive Programmer’s Handbook*, ch. 7 “Dynamic programming”, §7.1 “Coin problem”、§7.4 “Knapsack problems”](https://cses.fi/book/book.pdf)
> - Fibonacci 的递归分支、楼梯循环互换的结果、背包装满、零重量与升序更新的例子，以及计数和价值越过安全整数时的结果，按 Node.js v26.13.1 复算。
> - 背包时间随容量 W 的数值增长、按输入位数不是多项式：同上 §7.4 的 O(nW) 分析；伪多项式的定义按 W 的编码长度推出。
> - F(78) 与 F(79) 相对 `Number.MAX_SAFE_INTEGER` = 2⁵³−1 = 9,007,199,254,740,991 的位置：[ECMAScript 2026 `Number.MAX_SAFE_INTEGER`](https://tc39.es/ecma262/2026/multipage/numbers-and-dates.html#sec-number.max_safe_integer)，数值由 BigInt 复算。
