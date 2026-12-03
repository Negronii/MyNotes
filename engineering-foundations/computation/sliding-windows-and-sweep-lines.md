# 边界向前推进时，怎样维护一个有效窗口或活动区间？

前面的双指针让边界移动一步，就能缩小后续要检查的范围。现在要连续回答一系列相邻范围的问题，相邻两次的输入只差几项，可以把上次的和或计数留下来继续用。下文用三组独立数据，分别演示要更新哪一部分。

1. 连续 k 条事件的净变化最大是多少？（固定宽度的 sliding window (滑动窗口)）
2. 处理耗时累计达到阈值的连续事件段，最短是哪一段？（可变宽度的滑动窗口）
3. 一批预约区间里，同一时刻最多有几个任务占用资源？（sweep line (扫描线)）

沿用半开区间 `[start, end)`，起点计入，终点留给下一段。详见[有序查找章的区间约定](ordered-search-and-two-pointers.md#边界查找：lower_bound%20与%20upper_bound)。

## 三种方法各依赖什么输入保证

选窗口时，先确定“连续”是指原始到达顺序。固定长度只需更新移入和移出的一项。允许缩短时，还要知道移除一项会让和往哪个方向变。预约问的是时间上的共同占用，可以先按发生时刻重排端点。

| 方法 | 能否重排输入 | 正确性来自 | 输入前提 |
|---|---|---|---|
| 固定窗口 | 不能，“连续”指到达顺序 | 每步一进一出，窗口宽度不变 | 任意整数，可正可负 |
| 变长窗口 | 不能 | 移除一项时，窗口和只能持平或减小 | 值必须非负 |
| 扫描线 | 先排序端点 | 同一时刻的端点按规则整组处理 | 每个区间 `start < end`，同一业务时刻用相同的数值表示 |

示例均在已有数组上计算，可以读回离开窗口的旧值。数值采用 JavaScript 安全整数，窗口的和及中间加减结果也要在安全范围内。业务数据若已有确定的精度，可以统一成整数单位，例如用整数毫秒表示耗时。参见[首章的数值口径](invariants-and-cost-models.md#数值表示：安全整数与位数成本)。

## 固定宽度窗口：移出一项，再加入一项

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

## 变长窗口：两种移动都要能证明不漏解

最大净变化的窗口有固定宽度。现在换成一组非负耗时，要找总耗时至少为 5 ms 的最短连续区间，起点和终点都由结果决定。可以从每个起点向右累加，最多考察 n(n + 1)/2 段，小输入上容易核对。用双指针省掉这些检查，需要为两种移动各给出一个理由。

- **为什么第一次不达标就停止收缩。** 固定右端后，每移出左侧一项，窗口更短，和也只会保持或变小，因为移出的是非负值。当前都不达标，更短的后缀也不会达标。
- **为什么换右端时左端不用回退。** 一个起点被移出前，已经用当时的右端记录过一个达标窗口。再用同一个起点配更晚的右端，窗口只会更长。

用 `[2, 1, 3, 2]`、`target = 5` 走一遍。每轮加入 `values[right]`，当前窗口是 `[left, right + 1)`。只要和达标，就记录候选，再从左边移出一项，直到不再达标。

| 操作 | 窗口 | 和 | 决定 |
|---|---|---:|---|
| 加入下标 0 | `[0, 1)` | 2 | 未达标，继续扩展 |
| 加入下标 1 | `[0, 2)` | 3 | 未达标，继续扩展 |
| 加入下标 2 | `[0, 3)` | 6 | 达标，记录长度 3；移出下标 0 |
| 移出下标 0 | `[1, 3)` | 4 | 不达标，停止收缩 |
| 加入下标 3 | `[1, 4)` | 6 | 达标，长度 3 不短于已有候选，保留先前值；移出下标 1 |
| 移出下标 1 | `[2, 4)` | 5 | 仍达标，记录长度 2；移出下标 2 |
| 移出下标 2 | `[3, 4)` | 2 | 不达标，停止收缩 |

结果是 `[2, 4)`，即耗时 3 和 2，长度 2。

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

## 扫描线：先排序端点，同一时刻整组处理

第三个问题的输入不是有序的事件流，而是一批不按开始时间排列的预约。三个合成任务：A = `[1, 4)`、B = `[2, 4)`、C = `[4, 6)`，传给函数时故意打乱成 C、A、B。区间半开：任务在开始时刻已占用资源，在结束时刻已释放，所以另一个任务可以恰好在这一刻开始，两者不算重叠。

可以在每个端点重新数覆盖它的预约。三条预约总共只有四个端点时刻，直接核对很方便，大输入上却可能做 O(n²) 次覆盖检查。扫描线沿这些端点前进，依次用开始和结束的数量更新之前的计数。把同一时刻 t 的端点合成一组，`active` 减去结束数、加上开始数，得到从 t 到下一个端点之前的活动数，这时才更新峰值。

图里的实心点表示从该时刻起占用，空心点表示到该时刻已经释放。看时刻 4 左右，前一段同时有 A、B，后一段只剩 C。

![A、B、C 三个半开预约区间在时间轴上的位置，以及各端点间的活动任务数](resources/range-scans-and-active-sets-timeline.svg)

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

## 成本，以及三者和双指针的关系

| 方法 | 时间 | 额外空间 | 主导项 |
|---|---|---|---|
| 固定窗口 | O(n) | O(1) | 一次扫描 |
| 变长窗口 | O(n) | O(1) | 每项进出各一次 |
| 扫描线 | O(n log n) | 端点数组 O(n)，排序辅助空间另计 | 2n 个端点的排序 |

扫描线生成端点和分组扫描各是 O(n)，总时间由排序决定。表中的额外空间包括存 2n 个端点，排序按常用比较排序模型计，使用库实现时按[首章的口径](invariants-and-cost-models.md#规范保证与实现模型)核对它的额外空间。

固定窗口会比较每一个位置，移一步只更新一进一出。变长窗口还会跳过候选，需要证明某个起点已经无须再试。扫描线按时间处理全部端点组，复用的是上一个时段的活动数。

## 从一条序列到一张图

两个窗口和排好端点后的扫描线，都能用下一个下标决定余下工作。如果一个站点可以分叉去多个站点，几条路线还会汇合，就要维护一组待访问的状态，并判断同一站再次出现时是否还要处理。下一章沿一张路网看看[不同搜索怎样标记状态](graph-search-and-backtracking.md)。

> [!info]- 来源
> - 固定与变长窗口的双指针推进、每个元素有限次进入和离开：[Antti Laaksonen, *Competitive Programmer’s Handbook*, 2018 draft, §8.1 “Two pointers method”、§8.3 “Sliding window minimum”](https://cses.fi/book/book.pdf)。本页的求和窗口按各自前提推导；负值失效例与三张状态表按本页代码复算。
> - 端点排序后维护活动集合的扫描线：[Sedgewick 与 Wayne, *Algorithms*, 4th ed. 配套网站, “Geometric Intersections”](https://algs4.cs.princeton.edu/93intersection/)，作者实现 [IntervalIntersection.java](https://algs4.cs.princeton.edu/93intersection/IntervalIntersection.java.html)。本页据此按半开预约区间分组端点，只统计活动数量。
> - `Array.prototype.sort` 的比较器约定与实现定义的比较序列，规范未规定 O(n log n)：[ECMAScript 2026, §23.1.3.30](https://tc39.es/ecma262/2026/multipage/indexed-collections.html#sec-array.prototype.sort)。
